"""The compiled ERGM sampler (py/guess/kernel/ergm_kernel.c): ergm.simulate hands a chain
here when every term has a C version. In the page (Pyodide, web and desktop) the worker
loads web/public/kernel/ergm_kernel.wasm and puts its exports at js.guessErgmKernel; in
CPython the same C is built with the system compiler on first use into a cache folder and
loaded with ctypes. Neither available: ergm's Python sampler runs, as it always could."""
import ctypes
import hashlib
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SRC = Path(__file__).parent / "kernel" / "ergm_kernel.c"
CACHE_DIR = None          # the shared library's folder (None: the user's cache); tests may set it
CHUNK = 100_000           # toggles per call: the time limit and interrupts are checked between calls
_BACKEND = [None]         # the loaded backend, or False once CPython couldn't build one

# term_t types, as in ergm_kernel.c
T_EDGES, T_DYAD, T_MUTUAL, T_ASYM, T_TRIANGLE, T_TTRIPLE, T_CTRIPLE, T_TWOPATH, T_DEGREE, T_SP, T_NET = range(11)


class _Mem:
    """Kernel memory: put numpy arrays in, read them out, and free by marks. The model's
    arrays (terms, free dyads) stay put while the same problem runs chain after chain."""

    def __init__(self):
        self.base = self.mark()
        self.static = (None, None, None)          # (problem, its arrays' pointers, the mark after them)

    def statics(self, problem, make):
        if self.static[0] is not problem:
            self.release(self.base)
            self.static = (None, None, None)
            ptrs = [self.put(a) for a in make()]
            self.static = (problem, ptrs, self.mark())
        else:
            self.release(self.static[2])
        return self.static[1]


class _Native(_Mem):
    def __init__(self, lib):
        self.lib, self.allocs = lib, []
        P, I, U = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32
        sig = {"kalloc": (P, [ctypes.c_size_t]), "kfree": (None, [P]),
               "ergm_new": (P, [I, I, I, P, P, I, P, I, P, P, P, P, U, U]),
               "ergm_run": (I, [P, I, I, P, I]), "ergm_delta": (None, [P, P]), "ergm_ties": (I, [P, P]),
               "ergm_change": (None, [P, I, I, P]), "ergm_free": (None, [P])}
        for name, (res, args) in sig.items():
            f = getattr(lib, name)
            f.restype, f.argtypes = res, args
        super().__init__()

    def call(self, name, *args):
        return getattr(self.lib, name)(*args)

    def mark(self):
        return len(self.allocs)

    def release(self, mark):
        for p in self.allocs[mark:]:
            self.lib.kfree(p)
        del self.allocs[mark:]

    def put(self, a):
        a = np.ascontiguousarray(a)
        p = self.lib.kalloc(a.nbytes)
        if not p:
            raise MemoryError("the ERGM kernel ran out of memory")
        self.allocs.append(p)
        ctypes.memmove(p, a.ctypes.data, a.nbytes)
        return p

    def read(self, p, dtype, count):
        out = np.empty(count, dtype)
        ctypes.memmove(out.ctypes.data, p, out.nbytes)
        return out


class _Wasm(_Mem):
    def __init__(self, exports):
        from js import Uint8Array
        self.ex, self.U8 = exports, Uint8Array
        super().__init__()

    def call(self, name, *args):
        return getattr(self.ex, name)(*args)

    def mark(self):
        return int(self.ex.kmark())

    def release(self, mark):
        self.ex.krelease(mark)

    def _view(self, p, nbytes):                    # fresh each time: growing memory detaches old views
        return self.U8.new(self.ex.memory.buffer, p, nbytes)

    def put(self, a):
        a = np.ascontiguousarray(a).reshape(-1)
        p = int(self.ex.kalloc(a.nbytes)) & 0xFFFFFFFF      # i32 returns: past 2 GB they read negative
        if not p:
            raise MemoryError("the ERGM kernel ran out of memory")
        if a.nbytes:
            self._view(p, a.nbytes).assign(a.view(np.uint8))
        return p

    def read(self, p, dtype, count):
        out = np.empty(count, dtype)
        if out.nbytes:
            self._view(p, out.nbytes).assign_to(out.view(np.uint8))
        return out


def _cache_dir():
    if CACHE_DIR is not None:
        return Path(CACHE_DIR)
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "guess" / "cache"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "guess"


def build(folder=None):
    """The shared library built from SRC (once per version of the source), or None without a compiler."""
    folder = Path(folder) if folder is not None else _cache_dir()
    ext = {"darwin": ".dylib", "win32": ".dll"}.get(sys.platform, ".so")
    lib = folder / f"ergm_kernel-{hashlib.sha1(SRC.read_bytes()).hexdigest()[:12]}{ext}"
    if lib.exists():
        return lib
    cc = os.environ.get("CC") or shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        return None
    try:
        folder.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(suffix=ext, dir=folder)
        os.close(fd)
        r = subprocess.run([cc, "-O2", "-shared", "-fPIC", "-o", tmp, str(SRC)], capture_output=True, timeout=120)
        if r.returncode != 0:
            os.unlink(tmp)
            return None
        os.replace(tmp, lib)                      # whole or not at all, if two processes build at once
    except (OSError, subprocess.SubprocessError):
        return None
    return lib


def backend():
    """The kernel, or None: Python's sampler then runs. In the page it appears once the worker
    has loaded it (a few seconds after start-up), so absence isn't remembered there."""
    if _BACKEND[0] is not None:
        return _BACKEND[0] or None
    if sys.platform == "emscripten":
        try:
            from js import guessErgmKernel
            ok = guessErgmKernel is not None and hasattr(guessErgmKernel, "ergm_run")
        except ImportError:
            ok = False
        if ok:
            _BACKEND[0] = _Wasm(guessErgmKernel)
        return _BACKEND[0]
    lib = build()
    try:
        _BACKEND[0] = _Native(ctypes.CDLL(str(lib))) if lib else False
    except OSError:
        _BACKEND[0] = False
    return _BACKEND[0] or None


# ---- the model as kernel terms ----------------------------------------------------------

class Unsupported(Exception):
    pass


def _codes(t):
    """A Dyadic term's n x n x k matrix as row codes, column codes and the table of distinct
    (row, column) values: node-field terms shrink to a few codes, edgecov stays n x n."""
    c = getattr(t, "_kernel_codes", None)
    if c is None:
        M = np.asarray(t.M, float)
        n = len(M)
        _, ri, rinv = np.unique(M.reshape(n, -1), axis=0, return_index=True, return_inverse=True)
        _, ci, cinv = np.unique(M.transpose(1, 0, 2).reshape(n, -1), axis=0, return_index=True, return_inverse=True)
        c = t._kernel_codes = (np.concatenate([rinv.ravel(), cinv.ravel()]), len(ri), len(ci), M[np.ix_(ri, ci)])
    return c


def _merge(ps, nets, n):
    """N()'s terms on each network as one term on the whole node set (no ties join networks,
    so structural terms count the same): per-network matrices and masks go in their blocks."""
    from . import ergm as E
    p0 = ps[0]
    if type(p0) is E.Dyadic:
        # shortcut: a dense n x n x k matrix over every network; fine at households' size, store blocks if N() grows
        M = np.zeros((n, n, p0.M.shape[-1]))
        for p, idx in zip(ps, nets):
            M[np.ix_(idx, idx)] = p.M
        return E.Dyadic(p0.names, M)
    if type(p0) is E.Stacked:
        return E.Stacked([_merge([p.parts[x] for p in ps], nets, n) for x in range(len(p0.parts))])
    if isinstance(p0, E.NodeTerm) and p0.mask is not None:
        w = np.zeros(n)
        for p, idx in zip(ps, nets):
            w[idx] = p.mask
        q = object.__new__(type(p0))
        q.__dict__.update(p0.__dict__, mask=w)
        return q
    return p0


def _add(t, n, directed, out):
    """Appends term t's kernel entries to out = (entries, idata list, data list)."""
    from . import ergm as E
    entries, idata, data = out
    ty = type(t)

    def put(kind, k, a=0, b=0, d=(), i=()):
        doff, ioff = sum(len(x) for x in data), sum(len(x) for x in idata)
        entries.append([kind, k, a, b, doff, ioff])
        data.append(np.asarray(d, float).ravel())
        idata.append(np.asarray(i, np.int32).ravel())
    simple = {E.Edges: T_EDGES, E.Mutual: T_MUTUAL, E.Asymmetric: T_ASYM, E.Triangle: T_TRIANGLE,
              E.TTriple: T_TTRIPLE, E.CTriple: T_CTRIPLE}
    if ty in simple:
        put(simple[ty], 1)
    elif ty is E.Dyadic:
        codes, R, C, tab = _codes(t)
        put(T_DYAD, tab.shape[-1], R, C, tab, codes)
    elif ty is E.TwoPaths:
        put(T_TWOPATH, 1, -1 if t.closed is None else int(t.closed))
    elif ty in (E.KStar, E.GWDegree, E.Degree):
        T = np.asarray(t.f(np.arange(n + 1)), float).reshape(n + 1, -1)
        w = () if t.mask is None else np.asarray(t.mask, float)
        put(T_DEGREE, T.shape[1], {"both": 0, "in": 1, "out": 2}[t.which], int(t.mask is not None),
            np.concatenate([T.ravel(), np.ravel(w)]))
    elif ty is E.SharedPartners:
        F = np.atleast_2d(np.asarray(t.f(np.arange(n + 2, dtype=float)), float).T).T
        put(T_SP, F.shape[1], t._self, E.SP_TYPES.index(t.kind), np.concatenate([F.ravel(), (F[1:] - F[:-1]).ravel()]))
    elif ty is E.ClosedTies:                          # as its fast(): esp with f(s) = [s > 0]
        _add(E.SharedPartners(t.names, "esp", lambda s: (np.asarray(s) > 0)[..., None] * 1.0,
                              "ITP" if t.cyclical and directed else "OTP"), n, directed, out)
    elif ty is E.Curved:                              # the counts; Python turns the coefficients into eta
        _add(t.base, n, directed, out)
    elif ty is E.Stacked:
        for p in t.parts:
            _add(p, n, directed, out)
    elif ty is E.PerNetwork:
        at = len(entries)
        put(T_NET, len(t.names), t.X.shape[1], 0, t.X, t.net_of)
        merged = getattr(t, "_kernel_merged", None)
        if merged is None:
            merged = t._kernel_merged = [_merge([ts[s] for ts in t.parts], t.nets, n) for s in range(len(t.parts[0]))]
        for p in merged:
            _add(p, n, directed, out)
        entries[at][3] = len(entries) - at - 1
        if any(e[0] == T_NET for e in entries[at + 1:]):
            raise Unsupported("N() inside N()")
    else:
        raise Unsupported(f"{t.names[0] if t.names else ty.__name__} has no compiled version")


def unsupported(problem, theta):
    """Why the kernel can't run this chain (a phrase), or None if it can."""
    from . import ergm as E
    if type(problem) is not E.Problem:
        return "valued models run in Python"
    if problem.proposal != "tnt":
        return f'constraints="{problem.proposal}" runs in Python'
    if problem.bounds is not None:
        return "degree bounds (bd) run in Python"
    if problem.y.shape[0] < 2:
        return "a network of one node"
    kt = getattr(problem, "_kernel", None)
    if kt is None:
        n = len(problem.y)
        out = ([], [], [])
        try:
            for t in problem.terms:
                _add(t, n, problem.directed, out)
            kt = (np.array(out[0], np.int32).reshape(-1, 6), np.concatenate(out[1] or [np.zeros(0, np.int32)]),
                  np.concatenate(out[2] or [np.zeros(0)]))
        except Unsupported as e:
            kt = str(e)
        problem._kernel = kt
    return kt if isinstance(kt, str) else None


def _statics(problem):
    """The problem's kernel arrays: terms, idata, data, free dyads' bit rows and keys."""
    spec, idata, data = problem._kernel
    n, directed = len(problem.y), problem.directed
    keys = np.flatnonzero(problem.free).astype(np.int32)
    if len(keys) == (n * (n - 1) if directed else n * (n - 1) // 2):
        return spec, idata, data, np.zeros(0, np.uint64), np.zeros(0, np.int32)
    F = problem.free if directed else problem.free | problem.free.T
    W = (n + 63) // 64
    bits = np.zeros((n, W * 8), np.uint8)
    bits[:, :(n + 7) // 8] = np.packbits(F, axis=1, bitorder="little")
    return spec, idata, data, bits.view("<u8").ravel(), keys


def simulate(problem, theta, steps, rng, start=None, every=0, cap=None):
    """ergm.simulate's result from the kernel, or None if there's no kernel here."""
    from . import ergm as E
    b = backend()
    if b is None:
        return None
    A = (problem.y if start is None else start).copy()
    n, directed, k = len(A), problem.directed, problem.k
    N = int(problem.free.sum())
    if N == 0:
        return A, np.zeros(k), [np.zeros(k)] * (steps // every if every else 0)
    seed = int(rng.integers(2 ** 63))
    spec, idata, data, freeb, keys = b.statics(problem, lambda: _statics(problem))
    all_free = N == (n * (n - 1) if directed else n * (n - 1) // 2)
    ties = np.flatnonzero(A if directed else np.triu(A, 1)).astype(np.int32)
    st = 0
    try:
        p_edges, p_eta = b.put(ties), b.put(np.asarray(theta, float))
        st = b.call("ergm_new", n, int(directed), len(ties), p_edges, 0 if all_free else freeb, N,
                    0 if all_free else keys, len(problem._kernel[0]), spec, idata, data, p_eta,
                    seed & 0xFFFFFFFF, seed >> 32)
        if not st:
            raise MemoryError("the ERGM kernel ran out of memory")
        per = min(steps, CHUNK) // every + 1 if every else 0
        p_out = b.put(np.zeros(per * k)) if per else 0
        rows, done = [], 0
        while done < steps:
            E.check_time()
            m = min(CHUNK, steps - done)
            got = b.call("ergm_run", st, m, every, p_out, -1 if cap is None else int(math.floor(cap)))
            if got == -1:
                raise E.GuessError(E.DEGENERATE.format("complete"))
            if got < 0:
                raise MemoryError("the ERGM kernel ran out of memory")
            if got:
                rows.append(b.read(p_out, float, got * k).reshape(got, k))
            done += m
        p_d = b.put(np.zeros(k))
        b.call("ergm_delta", st, p_d)
        delta = b.read(p_d, float, k)
        count = b.call("ergm_ties", st, 0)
        p_t = b.put(np.zeros(count, np.int32))
        b.call("ergm_ties", st, p_t)
        got = b.read(p_t, np.int32, count)
    finally:
        if st:
            b.call("ergm_free", st)
        b.release(b.static[2])
    F = problem.free if directed else problem.free | problem.free.T
    A[F] = 0
    i, j = np.divmod(got.astype(np.int64), n)
    A[i, j] = 1
    if not directed:
        A[j, i] = 1
    return A, delta, list(np.concatenate(rows)) if rows else []


def change(problem, A, i, j):
    """The kernel's change statistics for adding i->j to A (for tests), or None without a kernel."""
    b = backend()
    if b is None or unsupported(problem, np.zeros(problem.k)):
        return None
    n, directed, k = len(A), problem.directed, problem.k
    spec, idata, data, freeb, keys = b.statics(problem, lambda: _statics(problem))
    ties = np.flatnonzero(A if directed else np.triu(A, 1)).astype(np.int32)
    st = 0
    try:
        st = b.call("ergm_new", n, int(directed), len(ties), b.put(ties), 0, 0, 0, len(problem._kernel[0]),
                    spec, idata, data, b.put(np.zeros(k)), 1, 0)
        p = b.put(np.zeros(k))
        b.call("ergm_change", st, i, j, p)
        return b.read(p, float, k)
    finally:
        if st:
            b.call("ergm_free", st)
        b.release(b.static[2])
