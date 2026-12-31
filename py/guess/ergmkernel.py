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

from .model import progress

SRC = Path(__file__).parent / "kernel" / "ergm_kernel.c"
SRCS = [SRC, SRC.with_name("latent_kernel.c"), SRC.with_name("paths_kernel.c"),
        SRC.with_name("stats_kernel.c"), SRC.with_name("openord_kernel.c"),
        SRC.with_name("fa2g_kernel.c")]   # one library (and one .wasm)
CACHE_DIR = None          # the shared library's folder (None: the user's cache); tests may set it
CHUNK = 100_000           # toggles per call: the time limit and interrupts are checked between calls
_BACKEND = [None]         # the loaded backend, or False once CPython couldn't build one

# term_t types, as in ergm_kernel.c
T_EDGES, T_DYAD, T_MUTUAL, T_ASYM, T_TRIANGLE, T_TTRIPLE, T_CTRIPLE, T_TWOPATH, T_DEGREE, T_SP, T_NET, T_SUM = range(12)
T_VDYAD, T_VMUTUAL, T_VTRANS, T_VCOVAR, T_VBIN, T_RDEF, T_RNONC, T_RINCON, T_RCOV, T_DYADR = range(12, 22)
T_PSP, T_BNM = 22, 23
PROPOSALS = {"tnt": 0, "edges": 1, "degrees": 2}
FKINDS = {"pow": 0, "nonzero": 1, "atleast": 2, "atmost": 3, "greaterthan": 4, "equalto": 5, "ininterval": 6,
          "lgamma": 7}
NONCONFORMITY = {"all": 0, "local1": 1, "local2": 2, "localAND": 2, "thresholds": 3, "geometric": 4}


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
        P, I, U, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_double
        sig = {"kalloc": (P, [ctypes.c_size_t]), "kfree": (None, [P]),
               "ergm_new": (P, [I, I, I, P, P, I, P, I, P, P, P, P, U, U]),
               "ergm_run": (I, [P, I, I, P, I]), "ergm_delta": (None, [P, P]), "ergm_ties": (I, [P, P]),
               "ergm_change": (None, [P, I, I, P]), "ergm_free": (None, [P]),
               "ergm_mple": (I, [P, I, P, P, P]), "ergm_constrain": (None, [P, I, P]),
               "vergm_new": (P, [I, I, P, I, P, I, P, P, P, P, I, D, D, D, I, P, P, P, P, U, U]),
               "vergm_run": (I, [P, I, I, P]), "vergm_delta": (None, [P, P]), "vergm_values": (None, [P, P]),
               "vergm_change": (None, [P, I, I, D, P]), "vergm_free": (None, [P]),
               "saom_period": (I, [P, P, P, P, P, P, I, P, P, P, P, P, I, I, U, U, P, P, P, P, D]),
               "saom_change": (I, [P, P, P, P, I, P]),
               "saom_ml": (I, [P, P, P, P, P, P, P, P, P, P, I, P, P, P, I, I, I, U, U, P])}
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
    """The shared library built from SRCS (once per version of the source), or None without a compiler."""
    folder = Path(folder) if folder is not None else _cache_dir()
    ext = {"darwin": ".dylib", "win32": ".dll"}.get(sys.platform, ".so")
    digest = hashlib.sha1(b"".join(f.read_bytes() for f in SRCS)).hexdigest()[:12]
    lib = folder / f"ergm_kernel-{digest}{ext}"
    if lib.exists():
        return lib
    # Windows: MinGW's gcc / clang, or cl.exe from a Visual Studio developer prompt
    # shortcut: untested on Windows (written from the compilers' docs), try it there when someone can
    cc = os.environ.get("CC") or next(filter(None, map(shutil.which, ("cc", "clang", "gcc", "cl"))), None)
    if not cc:
        return None
    win = sys.platform == "win32"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(suffix=ext, dir=folder)
        os.close(fd)
        if Path(cc).stem.lower() == "cl":
            cmd = [cc, "/nologo", "/O2", "/LD", *map(str, SRCS), f"/Fe{tmp}", f"/Fo{tmp}.obj"]
        else:   # -static-libgcc: no libgcc DLL beside it; -lm: sqrt
            cmd = [cc, "-O2", "-shared", *(["-static-libgcc"] if win else ["-fPIC", "-pthread"]), "-o", tmp,
                   *map(str, SRCS), *([] if win else ["-lm"])]
        r = subprocess.run(cmd, capture_output=True, timeout=120, cwd=folder)
        for junk in (".obj", ".lib", ".exp"):             # cl's by-products
            Path(tmp).with_suffix(junk).unlink(missing_ok=True)
            Path(tmp + junk).unlink(missing_ok=True)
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
    if type(p0) is E.Summed:
        return E.Summed(p0.names, [_merge([p.bases[x] for p in ps], nets, n) for x in range(len(p0.bases))], p0.W)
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


def _put(out, kind, k, a=0, b=0, d=(), i=()):
    entries, idata, data = out
    doff, ioff = sum(len(x) for x in data), sum(len(x) for x in idata)
    entries.append([kind, k, a, b, doff, ioff])
    data.append(np.asarray(d, float).ravel())
    idata.append(np.asarray(i, np.int32).ravel())


def _add(t, n, directed, out):
    """Appends term t's kernel entries to out = (entries, idata list, data list)."""
    from . import ergm as E
    entries = out[0]
    ty = type(t)
    if ty is E.Op and t.y0 is None:               # separable tergm fits: the operator counts its term as it is
        k = len(t.names)                          # (Diss: minus it)
        return _add(t.base if t.kind != "Diss" else E.Summed(t.names, [t.base], -np.eye(k)), n, directed, out)

    def put(*a, **kw):
        _put(out, *a, **kw)
    simple = {E.Edges: T_EDGES, E.Mutual: T_MUTUAL, E.Asymmetric: T_ASYM, E.Triangle: T_TRIANGLE,
              E.TTriple: T_TTRIPLE, E.CTriple: T_CTRIPLE}
    if ty in simple:
        put(simple[ty], 1)
    elif ty is E.Dyadic:
        codes, R, C, tab = _codes(t)
        put(T_DYAD, tab.shape[-1], R, C, tab, codes)
    elif ty is E.DyadCov:                             # its change by whether j->i is there: two Dyadic tables
        d = getattr(t, "_kernel_dyadic", None)
        if d is None:
            up = np.triu(np.ones(t.U.shape), 1)
            U = t.U[..., None] * np.stack([np.zeros_like(up), up.T, up, np.ones_like(up), -up, -up.T], -1)
            d = t._kernel_dyadic = E.Dyadic(t.names * 2, U)
        codes, R, C, tab = _codes(d)
        put(T_DYADR, 3, R, C, tab, codes)
    elif ty is E.Reciprocated:                        # 0 without j->i, W with it
        d = getattr(t, "_kernel_dyadic", None)
        if d is None:
            d = t._kernel_dyadic = E.Dyadic(t.names * 2, np.concatenate([np.zeros_like(t.W), t.W], -1))
        codes, R, C, tab = _codes(d)
        put(T_DYADR, len(t.names), R, C, tab, codes)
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
    elif ty in (E.PairSP, E.BNodeMatch) and directed:
        raise Unsupported(f"{t.names[0]} on a directed network")
    elif ty is E.PairSP:                              # P is the set's pairs (ergm.py's gwb1nsp / gwb2nsp)
        on = t.P.any(1)
        if not np.array_equal(t.P, np.outer(on, on) * (1 - np.eye(n))):
            raise Unsupported(f"{t.names[0]} over pairs that aren't one node set's")
        F = np.atleast_2d(np.asarray(t.f(np.arange(n + 2, dtype=float)), float).T).T
        put(T_PSP, F.shape[1], 0, 0, np.concatenate([F.ravel(), (F[1:] - F[:-1]).ravel(), on]))
    elif ty is E.BNodeMatch:                          # a value's code: its first node (S's first match, or itself)
        code = np.where(t.S.any(1), np.minimum(t.S.argmax(1), np.arange(n)), -1)
        put(T_BNM, 1, 0, 0, t._f(np.arange(n + 1, dtype=float)), np.concatenate([t.member, code]))
    elif ty is E.ClosedTies:                          # as its fast(): esp with f(s) = [s > 0]
        _add(E.SharedPartners(t.names, "esp", lambda s: (np.asarray(s) > 0)[..., None] * 1.0,
                              "ITP" if t.cyclical and directed else "OTP"), n, directed, out)
    elif ty is E.Curved:                              # the counts; Python turns the coefficients into eta
        _add(t.base, n, directed, out)
    elif ty is E.Stacked:
        for p in t.parts:
            _add(p, n, directed, out)
    elif ty is E.Summed:                              # W times its bases' statistics
        at = len(entries)
        put(T_SUM, len(t.names), t.W.shape[1], 0, t.W)
        for p in t.bases:
            _add(p, n, directed, out)
        entries[at][3] = len(entries) - at - 1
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


def _f(kind):
    """A VDyadic kind as the kernel's f: its code and 4 parameters."""
    if kind is None:
        raise Unsupported("a valued term without a compiled version")
    return FKINDS[kind[0]], (list(map(float, kind[1:])) + [0.0] * 4)[:4]


def _vadd(t, n, directed, out, binary):
    """Appends valued (or rank) term t's kernel entries to out; B()'s binary terms go to binary
    = [their test's kind, entries as out, their statistic count]."""
    from . import ergm as E
    from . import ergmrank as R
    ty = type(t)
    if ty is E.VDyadic:
        f, par = _f(t.kind)
        if t.M is None:
            _put(out, T_VDYAD, 1, f, 0, par)
        else:
            codes, _, C, tab = _codes(t)
            _put(out, T_VDYAD, tab.shape[-1], f, C, np.concatenate([par, tab.ravel()]), codes)
    elif ty is E.VMutual:
        _put(out, T_VMUTUAL, 1, list(E._MUTUAL).index(t.form))
    elif ty is E.VTransitive:
        _put(out, T_VTRANS, 1, (t.tp is not np.minimum) | (t.aff is not np.minimum) << 1 | (t.comb == "sum") << 2
             | int(t.cyc) << 3)
    elif ty is E.VCovar:
        _put(out, T_VCOVAR, 1, int(t.which == "in"), int(t.center) | int(t.sqrt) << 1)
    elif ty is E.VBinary:
        if binary[0] not in (None, t.kind):
            raise Unsupported("B() terms with different forms")
        _f(t.kind)
        binary[0] = t.kind
        _put(out, T_VBIN, len(t.names), binary[2])
        _add(t.base, n, directed, binary[1])
        binary[2] += len(t.names)
    elif ty is R.Deference:
        _put(out, T_RDEF, 1)
    elif ty is R.Nonconformity:
        _put(out, T_RNONC, len(t.names), NONCONFORMITY[t.to], 0, np.atleast_1d(np.asarray(t.par or 0, float)))
    elif ty is R.Inconsistency:
        _put(out, T_RINCON, 1, 0, 0, np.concatenate([np.ravel(t.W), np.ravel(t.Xc)]))
    elif ty is R.Covariate:
        _put(out, T_RCOV, 1, 0, 0, t.D[:, :, 0])       # D[a, j, k] = X[a, j] - X[a, k]: X up to a row constant
    else:
        raise Unsupported(f"{t.names[0] if t.names else ty.__name__} has no compiled version")


def unsupported(problem, theta):
    """Why the kernel can't run this chain (a phrase), or None if it can."""
    from . import ergm as E
    if type(problem) is E.ValuedProblem:
        return _vterms(problem)
    if type(problem) is not E.Problem:
        return f"{type(problem).__name__} models run in Python"
    return _terms(problem)


def _arrays(out):
    return (np.array(out[0], np.int32).reshape(-1, 6), np.concatenate(out[1] or [np.zeros(0, np.int32)]),
            np.concatenate(out[2] or [np.zeros(0)]))


def _vterms(problem):
    """_terms for a valued or rank model: problem._kernel = (terms, idata, data, B()'s terms,
    idata, data, its test)."""
    from . import ergmrank as R
    kt = getattr(problem, "_kernel", None)
    if kt is None:
        n = len(problem.y)
        rank = problem.reference.name == "CompleteOrder"
        out, binary = ([], [], []), [None, ([], [], []), 0]
        try:
            for t in problem.terms:
                if isinstance(t, R.RankTerm) != rank:
                    raise Unsupported("rank terms with other valued terms")
                _vadd(t, n, problem.directed, out, binary)
            f, par = _f(binary[0] or ("nonzero",))
            kt = (*_arrays(out), *_arrays(binary[1]), np.array([f, *par], float))
        except Unsupported as e:
            kt = str(e)
        problem._kernel = kt
    return kt if isinstance(kt, str) else None


def _terms(problem):
    """Why the kernel lacks problem's terms (a phrase), or None; encodes them on first call."""
    if problem.y.shape[0] < 2:
        return "a network of one node"
    kt = getattr(problem, "_kernel", None)
    if kt is None:
        n = len(problem.y)
        out = ([], [], [])
        try:
            for t in problem.terms:
                _add(t, n, problem.directed, out)
            kt = _arrays(out)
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


def _ties(A, directed):
    """A's ties as keys a * n + b (undirected: a < b), without n x n temporaries."""
    k = np.flatnonzero(A)
    return (k if directed else k[k // len(A) < k % len(A)]).astype(np.int32)


def simulate(problem, theta, steps, rng, start=None, every=0, cap=None):
    """ergm.simulate's result from the kernel, or None if there's no kernel here."""
    from . import ergm as E
    b = backend()
    if b is None:
        return None
    if type(problem) is E.ValuedProblem:
        return _vsimulate(b, problem, theta, steps, rng, start, every)
    A = problem.y if start is None else start
    n, directed, k = len(A), problem.directed, problem.k
    N = int(problem.free.sum())
    if N == 0:
        return A, np.zeros(k), [np.zeros(k)] * (steps // every if every else 0)
    seed = int(rng.integers(2 ** 63))
    spec, idata, data, freeb, keys = b.statics(problem, lambda: _statics(problem))
    all_free = N == (n * (n - 1) if directed else n * (n - 1) // 2)
    ties = _ties(A, directed)
    st = 0
    try:
        p_edges, p_eta = b.put(ties), b.put(np.asarray(theta, float))
        st = b.call("ergm_new", n, int(directed), len(ties), p_edges, 0 if all_free else freeb, N,
                    0 if all_free else keys, len(problem._kernel[0]), spec, idata, data, p_eta,
                    seed & 0xFFFFFFFF, seed >> 32)
        if not st:
            raise MemoryError("the ERGM kernel ran out of memory")
        bd = problem.bounds
        b.call("ergm_constrain", st, PROPOSALS[problem.proposal], 0 if bd is None else b.put(np.concatenate(bd)))
        per = min(steps, CHUNK) // every + 1 if every else 0
        p_out = b.put(np.zeros(per * k)) if per else 0
        rows, done = [], 0
        while done < steps:
            E.check_time()
            E.progress(done, steps, "MCMC steps")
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
    if all_free:
        A = np.zeros_like(A)
    else:
        A = A.copy()
        A[problem.free if directed else problem.free | problem.free.T] = 0
    i, j = np.divmod(got.astype(np.int64), n)
    A[i, j] = 1
    if not directed:
        A[j, i] = 1
    return A, delta, list(np.concatenate(rows)) if rows else []


def _vchain(b, problem, Y, theta, seed):
    """A valued chain from values Y (the problem's arrays in kernel memory); 0 if memory ran out."""
    ref = problem.reference
    kinds = {"Poisson": 0, "Binomial": 1, "Geometric": 2, "DiscUnif": 3, "CompleteOrder": 4}
    spec, idata, data, bspec, bidata, bdata, test, keys = b.statics(
        problem, lambda: (*problem._kernel, np.flatnonzero(problem.free).astype(np.int32)))
    return b.call("vergm_new", len(Y), int(problem.directed), b.put(Y), int(problem.free.sum()), keys, len(problem._kernel[0]), spec, idata, data, b.put(np.asarray(theta, float)),
                  kinds[ref.name.split("(")[0]], float(ref.lo), float(ref.hi), float(ref.hi), len(problem._kernel[3]),
                  bspec, bidata, bdata, test, seed & 0xFFFFFFFF, seed >> 32)


def _vsimulate(b, problem, theta, steps, rng, start, every):
    """simulate() for a valued or rank model."""
    from . import ergm as E
    Y = np.ascontiguousarray(problem.y if start is None else start, float)
    k = problem.k
    if not problem.free.any():
        return Y.copy(), np.zeros(k), [np.zeros(k)] * (steps // every if every else 0)
    st = 0
    try:
        st = _vchain(b, problem, Y, theta, int(rng.integers(2 ** 63)))
        if not st:
            raise MemoryError("the ERGM kernel ran out of memory")
        per = min(steps, CHUNK) // every + 1 if every else 0
        p_out = b.put(np.zeros(per * k)) if per else 0
        rows, done = [], 0
        while done < steps:
            E.check_time()
            E.progress(done, steps, "MCMC steps")
            m = min(CHUNK, steps - done)
            got = b.call("vergm_run", st, m, every, p_out)
            if got < 0:
                raise MemoryError("the ERGM kernel ran out of memory")
            if got:
                rows.append(b.read(p_out, float, got * k).reshape(got, k))
            done += m
        p_d, p_y = b.put(np.zeros(k)), b.put(np.zeros(Y.size))
        b.call("vergm_delta", st, p_d)
        b.call("vergm_values", st, p_y)
        delta, Y = b.read(p_d, float, k), b.read(p_y, float, Y.size).reshape(Y.shape)
    finally:
        if st:
            b.call("vergm_free", st)
        b.release(b.static[2])
    return Y, delta, list(np.concatenate(rows)) if rows else []


def mple(problem):
    """Problem.mple_rows as distinct rows (X, y, counts) from the kernel, or None (no kernel,
    or a term without a C version)."""
    from . import ergm as E
    b = backend()
    if b is None or type(problem) is not E.Problem or _terms(problem):
        return None
    n, directed, k = len(problem.y), problem.directed, problem.k
    keys = np.flatnonzero(problem.free & ~problem.missing).astype(np.int32)
    A = problem.y
    ties = _ties(A, directed)
    spec, idata, data, _, _ = b.statics(problem, lambda: _statics(problem))
    out, st = [], 0
    try:
        st = b.call("ergm_new", n, int(directed), len(ties), b.put(ties), 0, 0, 0, len(problem._kernel[0]),
                    spec, idata, data, b.put(np.zeros(k)), 1, 0)
        if not st:
            raise MemoryError("the ERGM kernel ran out of memory")
        m = b.mark()
        for at in range(0, len(keys), CHUNK):
            E.check_time()
            part = keys[at:at + CHUNK]
            p_rows, p_cnt = b.put(np.zeros(len(part) * (k + 1))), b.put(np.zeros(len(part)))
            u = b.call("ergm_mple", st, len(part), b.put(part), p_rows, p_cnt)
            if u < 0:
                raise MemoryError("the ERGM kernel ran out of memory")
            out.append((b.read(p_rows, float, u * (k + 1)).reshape(u, k + 1), b.read(p_cnt, float, u)))
            b.release(m)
    finally:
        if st:
            b.call("ergm_free", st)
        b.release(b.static[2])
    R = np.concatenate([r for r, _ in out]) if out else np.zeros((0, k + 1))
    return R[:, :k], R[:, k], np.concatenate([c for _, c in out]) if out else np.zeros(0)


def change(problem, A, i, j, v=None):
    """The kernel's change statistics for adding i->j to A (valued: i, j taking value v; rank:
    ego i's alters j and v swapping) for tests, or None without a kernel."""
    b = backend()
    if b is None or unsupported(problem, np.zeros(problem.k)):
        return None
    if v is not None:
        st = 0
        try:
            st = _vchain(b, problem, np.ascontiguousarray(A, float), np.zeros(problem.k), 1)
            p = b.put(np.zeros(problem.k))
            b.call("vergm_change", st, i, j, float(v), p)
            return b.read(p, float, problem.k)
        finally:
            if st:
                b.call("vergm_free", st)
            b.release(b.static[2])
    n, directed, k = len(A), problem.directed, problem.k
    spec, idata, data, freeb, keys = b.statics(problem, lambda: _statics(problem))
    ties = _ties(A, directed)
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


# ---- SAOM ministeps (saom.py's simulate) -------------------------------------------------
SAOM_SLOTS = ["outdegree", "recip", "transTrip", "transTies", "cycle3", "gwespFF", "inPop", "inPopSqrt", "outPop",
              "outPopSqrt", "inAct", "inActSqrt", "outAct", "outActSqrt", "table", "egoX", "altX", "simX", "sameX",
              "egoXaltX", "inter", "cycle4", "crprod", "crprodRecip", "crprodMutual", "outActIntn", "inPopIntn",
              "fromW", "to", "closure"]
SAOM_BEH = ["linear", "quad", "avSim", "totSim", "avAlt", "indeg", "outdeg", "effFrom", "feedback", "intercept",
            "avXAlt", "totXAlt", "inter"]


class _SaomSpec:
    """A SAOM's effects as the kernel's int32 spec and double data (saom_period's), or why not."""

    def __init__(self, data, effs):
        from . import saom as S
        n, behs = data.n, data.behs
        K, nb = 1 + len(data.nets), len(behs)
        slots, made = [], {}
        tables = [np.concatenate([[b.mean, b.r, b.sbar, b.lo, b.hi] for b in behs]) if behs else np.zeros(5)]
        at = [len(tables[0])]

        def put(kind, a=0, c=0, d=()):
            d = np.asarray(d, float).ravel()
            slots.append([SAOM_SLOTS.index(kind), a, c, at[0] if len(d) else 0])
            tables.append(d)
            at[0] += len(d)
            return len(slots) - 1

        def slot(e):
            if id(e) in made:
                return made[id(e)]
            if e.pair:
                s = put("inter", slot(e.pair[0]), slot(e.pair[1]))
            else:
                term = e.dummy[2] if e.dummy else e.term      # timeDummy: its effect's slot (saom_period scales)
                name, args = term.name, term.args
                bk = S._bk(data, args[0]) if name in S.COVARIATE and name != "X" else None
                if bk is not None:
                    s = put(name, bk)                # follows that behaviour's current values
                elif name in S.COVARIATE:
                    s = put("table", d=S._contrib(e, np.zeros((1, n, n)))[0])
                elif name in ("outActIntn", "inPopIntn"):    # less the root of the other network's mean degree
                    s = put(name, 0, e.wk, d=[S._wbar(data, name, e.wk)])
                elif name in S.CROSS:
                    s = put(name, 0, e.wk)
                elif name == "gwespFF":
                    s = put(name, d=S._gw((float(args[0]) if args else 69.0) / 100, n))
                elif name in SAOM_SLOTS:
                    s = put(name)
                else:
                    raise Unsupported(f"{name} has no compiled version")
            made[id(e)] = s
            return s

        kind = {"eval": 0, "creation": 1, "maintenance": 2}
        rows, hidden = [], []
        kzp = sum(e.bk is not None for e in effs)

        def brow(e, b):      # a behaviour row: type, data offset, behaviour, behaviour read (-1: table), kind, a, b
            if e.pair:
                parts = []
                for x in e.pair:
                    hidden.append(None)
                    h = len(hidden) - 1
                    hidden[h] = brow(x, b)
                    parts.append(kzp + h)
                return [SAOM_BEH.index("inter"), 0, b, -1, kind[e.kind], *parts]
            name, args = e.term.name, e.term.args
            if name not in SAOM_BEH:
                raise Unsupported(f"{name} has no compiled version")
            src, d = -1, ()
            if name in ("effFrom", "avXAlt", "totXAlt"):
                src = S._bk(data, args[0])
                if src is None:
                    src, d = -1, data.centered(args[0], alt=name != "effFrom" and S._tm(data), m=data.m)[0]
            r = [SAOM_BEH.index(name), at[0] if len(d) else 0, b, src, kind[e.kind], 0, 0]
            tables.append(np.asarray(d, float))
            at[0] += len(d)
            return r
        try:
            maxdeg = getattr(data, "maxdeg", None)
            if maxdeg == 0:                         # the kernel's 0 means no limit
                raise Unsupported("maxDegree=0")
            if K - 1 + nb > 64:
                raise Unsupported("more than 64 networks and behaviours")
            pars, sb, pb, zb = [], [0], [0], [0]
            for k in range(K):
                pars += [[slot(e), kind[e.kind]] for e in effs if e.beh is None and e.net == k]
                sb.append(len(slots))
                pb.append(len(pars))
            for b in range(nb):
                rows += [brow(e, b) for e in effs if e.bk == b]
                zb.append(len(rows))
            rows += hidden
            bmask = 0
            if behs and data.mode1 is not None:     # two-mode: only the actors have the behaviour
                bmask = at[0]
                tables.append(data.mode1.astype(float))
                at[0] += n
            self.why = None
            self.spec = np.array([n, len(slots), len(pars), len(rows), *np.ravel(slots), *np.ravel(pars),
                                  *np.ravel(rows), K, *sb, *pb, nb, *zb, bmask, maxdeg or 0], np.int32)
            self.data = np.concatenate(tables)
        except Unsupported as ex:
            self.why = str(ex)


def _saom_spec(data, effs, m=0):
    """The spec of period m: changing covariates (saom(changing=)) give each period its own tables
    (the same layout; only the data differ), the kernel's per-period covariate values."""
    k = getattr(data, "_kernel", None)
    if k is None or k[0] is not effs:
        k = data._kernel = (effs, {})
    m = m if data.changing else 0
    if m not in k[1]:
        data.m = m
        k[1][m] = _SaomSpec(data, effs)
    return k[1][m]


def saom_unsupported(data, effs):
    """Why the kernel can't run this SAOM's effects (a phrase), or None if it can."""
    return _saom_spec(data, effs).why


def saom_period(data, effs, theta, P, m, B, score, rng, tau=0.0):
    """B runs of period m in the kernel, at the effects' parameters theta and the rates P
    (saom.py's _rates_at); returns what saom._period does (the networks and behaviours
    reached, per network and per behaviour its opportunities per actor, rates integrated and
    degree rate effects' score functions), then the score functions (B, effects; zero unless
    score) and a continuous behaviour's tau score (B,; tau > 0: its time scale), or None if
    there's no kernel here."""
    from . import ergm as E
    b = backend()
    if b is None:
        return None
    sp = _saom_spec(data, effs, m)
    nd, bhs, (netP, behP) = [data] + data.nets, data.behs, P
    n, p, K, nb = data.n, len(theta), len(nd), len(data.behs)
    lam = np.concatenate([lm for lm, _d in netP])
    lz = np.concatenate([np.full(n, lz_ / n) if f is None else lz_ / n * f for lz_, f, _d in behP]) if nb else np.zeros(1)
    deg = lambda dr: [sum(a for a, k in dr if k == "out"), sum(a for a, k in dr if k == "in")]   # noqa: E731
    rp = np.array(sum((deg(dr) for _l, dr in netP), []) + sum((deg(dr) + [bh.only[m]] for (_l, _f, dr), bh in
                                                                zip(behP, bhs)), []), float)
    fx = [d.fixed[m] if d.fixed else None for d in nd]
    fixed = None if all(f is None for f in fx) else np.concatenate([np.zeros((n, n)) if f is None else f for f in fx])
    act0, events = data.act0[m] if data.act0 else None, data.events[m] if data.events else ()
    CN = 2 * n + 7 + (K - 1) * (2 * n + 2) + nb * (2 * n + 4)
    # timeDummy: its effect's row times ((m == period) - 1 / periods), so that factor goes on its weight and score
    dum = np.array([1.0 if e.dummy is None else (m == e.dummy[0]) - 1 / e.dummy[1] for e in effs])
    theta = np.asarray(theta, float) * dum
    E.check_time()
    seed = int(rng.integers(2 ** 63))
    spec, dat = b.statics(sp, lambda: (sp.spec, sp.data))
    try:
        p_x, p_z, p_c, p_j = (b.put(np.zeros(B * K * n * n, np.uint8)), b.put(np.zeros(B * max(nb, 1) * n)),
                              b.put(np.zeros(B * CN)), b.put(np.zeros(B * p if score else 1)))
        r = b.call("saom_period", spec, dat, b.put(np.asarray(theta, float)), b.put(lam), b.put(lz), b.put(rp), B,
                   b.put(np.concatenate([d.Y[m] for d in nd]).astype(np.uint8)),
                   b.put(np.concatenate([bh.waves[m] for bh in bhs])) if nb else 0,
                   0 if fixed is None else b.put(np.asarray(fixed, np.uint8)),
                   0 if act0 is None else b.put(np.asarray(act0, np.uint8)),
                   b.put(np.asarray(events, float).reshape(-1)) if len(events) else 0, len(events), int(score),
                   seed & 0xFFFFFFFF, seed >> 32, p_x, p_z, p_c, p_j, float(tau))
        if r == -1:
            raise E.GuessError("saom: the rates grew without bound (the model may be degenerate); try fixing an effect")
        if r < 0:
            raise MemoryError("the ERGM kernel ran out of memory")
        X = b.read(p_x, np.uint8, B * K * n * n).reshape(B, K, n, n).astype(float)
        Z = b.read(p_z, float, B * nb * n).reshape(B, nb, n)
        C = b.read(p_c, float, B * CN).reshape(B, CN)
        J = b.read(p_j, float, B * p).reshape(B, p) * dum if score else np.zeros((B, p))
    finally:
        b.release(b.static[2])
    dcol = lambda o, dr: C[:, [o + (k == "in") for _a, k in dr]]     # noqa: E731
    nets = [(C[:, 2:n + 2], C[:, n + 2:2 * n + 2], dcol(2 * n + 3, netP[0][1]))]
    for k in range(1, K):
        o = 2 * n + 7 + (k - 1) * (2 * n + 2)
        nets.append((C[:, o:o + n], C[:, o + n:o + 2 * n], dcol(o + 2 * n, netP[k][1])))
    behs = []
    for z in range(nb):
        o = 2 * n + 7 + (K - 1) * (2 * n + 2) + z * (2 * n + 4)
        behs.append((C[:, o:o + n], C[:, o + n:o + 2 * n], dcol(o + 2 * n, behP[z][2]), C[:, o + 2 * n + 3]))
    return [X[:, k] for k in range(K)], [Z[:, z] for z in range(nb)], nets, behs, J, C[:, 2 * n + 2]


def saom_ml(data, effs, beta, lam, x0, I, J, steps, rng, lmax, z0=None, lz=None, fixed=None, act=None, free=()):
    """saomml._mh in the kernel: steps Metropolis-Hastings proposals on a period's chain of
    ministeps (I, J; J = n + 1 + d: a behaviour step by d) from network x0 and behaviour z0
    (raw, or None) at the effects' weights beta (network, then behaviour) and the actors'
    rates lam (network; a number: all alike) and lz (behaviour, n, or None); fixed (n x n bool,
    or None): ties that can't change; act (n bool, or None): actors present; free: the chain
    ministeps [(i, j)] whose end is free (missing at the period's end). Then the chain's score
    functions and information. Returns (I, J, score (k,), information (k, k), accepted (5,),
    tried (5,), the chain's log-probability of its choices), or None if there's no kernel here."""
    from . import ergm as E
    b = backend()
    if b is None:
        return None
    sp = _saom_spec(data, effs)
    k, R, n = len(beta), len(I), data.n
    cap = 2 * R + 2 * steps + 64
    E.check_time()
    seed = int(rng.integers(2 ** 63))
    spec, dat = b.statics(sp, lambda: (sp.spec, sp.data))
    opt = lambda a, t: 0 if a is None else b.put(np.asarray(a, t).reshape(-1))     # noqa: E731
    try:
        pad = np.zeros(cap - R, np.int32)
        p_i, p_j = b.put(np.concatenate([np.asarray(I, np.int32), pad])), b.put(np.concatenate([np.asarray(J, np.int32), pad]))
        p_n, p_o = b.put(np.array([R], np.int32)), b.put(np.zeros(k + k * k + 11))
        r = b.call("saom_ml", spec, dat, b.put(np.asarray(beta, float)), b.put(np.broadcast_to(np.asarray(lam, float), n).copy()),
                   opt(lz, float), b.put(np.asarray(x0, np.uint8)), opt(z0, float), opt(fixed, np.uint8), opt(act, np.uint8),
                   opt(free if len(free) else None, np.int32), len(free), p_i, p_j, p_n, cap, int(steps), int(lmax),
                   seed & 0xFFFFFFFF, seed >> 32, p_o)
        if r < 0:
            raise MemoryError("the ERGM kernel ran out of memory")
        R = int(b.read(p_n, np.int32, 1)[0])
        I, J = b.read(p_i, np.int32, R), b.read(p_j, np.int32, R)
        out = b.read(p_o, float, k + k * k + 11)
    finally:
        b.release(b.static[2])
    return (I, J, out[:k], out[k:k + k * k].reshape(k, k), out[k + k * k:k + k * k + 5], out[k + k * k + 5:-1],
            float(out[-1]))


def saom_change(data, effs, x, z, i, w=None, m=0):
    """For tests: the kernel's rows (slots x n) of actor i at network x, the other networks w (an
    n x n matrix for a second one, or a list; their slots deciding on them), behaviours z (raw;
    a list with several), and the behaviour statistics (effects x 3: one down, now, one up), in
    period m, or None without a kernel."""
    b = backend()
    sp = _saom_spec(data, effs, m)
    if b is None or sp.why:
        return None
    n = data.n
    ns, kz = int(sp.spec[1]), sum(e.bk is not None for e in effs)
    ws = [] if w is None else [w] if np.ndim(w) == 2 else list(w)
    zs = [] if z is None else [z] if np.ndim(z) == 1 else list(z)
    spec, dat = b.statics(sp, lambda: (sp.spec, sp.data))
    try:
        p = b.put(np.zeros(ns * n + 3 * kz + 1))
        b.call("saom_change", spec, dat, b.put(np.concatenate([x] + ws).astype(np.uint8)),
               b.put(np.concatenate(zs).astype(float)) if zs else 0, int(i), p)
        out = b.read(p, float, ns * n + 3 * kz)
    finally:
        b.release(b.static[2])
    return out[:ns * n].reshape(ns, n), out[ns * n:].reshape(kz, 3)


# ---- ergmm's latent space sampler (kernel/latent_kernel.c) --------------------------------
# Separate from the ERGM and SAOM code above: ergmm.sample hands its iterations here.
LATENT_KINDS = {"sender": 0, "receiver": 1, "sociality": 2}
LATENT_FAMILIES = {"Bernoulli": 0, "binomial": 1, "Poisson": 2, "normal": 3}


def latent_backend():
    """The kernel if it has latent_run (a page's older .wasm may not), else None."""
    b = backend()
    if b is None:
        return None
    if isinstance(b, _Native):
        f = b.lib.latent_run
        if not f.argtypes:
            P = ctypes.c_void_p
            f.restype, f.argtypes = ctypes.c_int, [P, P, P, P, P, ctypes.c_int, ctypes.c_int, P, P,
                                                   ctypes.c_uint32, ctypes.c_uint32]
        return b
    return b if hasattr(b.ex, "latent_run") else None


def latent_run(spec, prior, Y, X, state, iters, every, rng):
    """`iters` iterations of ergmm's sampler from `state` (updated in place; layout in
    latent_run's comment in latent_kernel.c): with every = 0 the pilot history (iters x
    gdim), else a draw row each `every` iterations."""
    b = latent_backend()
    n, p, d, G, nre = spec[:5]
    Gc = max(G, 1)
    gdim = p + (1 if d else 0) + nre
    W = p + n * d + n + Gc * d + 2 * Gc + 2 + nre * n + nre
    rows = iters * gdim if not every else (iters // every) * W
    seed = int(rng.integers(2 ** 63))
    mark = b.mark()
    try:
        p_st, p_out = b.put(state), b.put(np.zeros(max(rows, 1)))
        r = b.call("latent_run", b.put(np.asarray(spec, np.int32)), b.put(prior), b.put(Y), b.put(X), p_st,
                   int(iters), int(every), p_out, p_out, seed & 0xFFFFFFFF, seed >> 32)
        if r < 0:
            raise MemoryError("the ERGM kernel ran out of memory")
        state[:] = b.read(p_st, float, len(state))
        out = b.read(p_out, float, rows)
    finally:
        b.release(mark)
    return out.reshape(-1, gdim if not every else W)


# ---- all-sources shortest paths (kernel/paths_kernel.c) -----------------------------------
# For the path-based node fields (stress, prestige, radiality, wcloseness, groupCentrality).
PATHS_WORK = 20_000_000   # arcs scanned per call: interrupts are seen between calls


def paths_backend():
    """The kernel if it has paths_sweep (a page's older .wasm may not), else None."""
    b = backend()
    if b is None:
        return None
    if isinstance(b, _Native):
        P, I = ctypes.c_void_p, ctypes.c_int
        for name, args in (("paths_sweep", [I, P, P, P, I, I, P, P, P, P]), ("paths_group", [I, P, P, P, I, I, P])):
            f = getattr(b.lib, name)
            f.restype, f.argtypes = I, args
        return b
    return b if hasattr(b.ex, "paths_sweep") else None


def graph_arcs(graph, mode="out"):
    """(nodes, tails, heads) of a GUESS graph's arcs as node indices: "out" follows directed edges
    forwards and undirected ones both ways, "in" the reverse, "both" ignores direction.
    Self-loops dropped; parallel arcs stay (paths_sweep merges them)."""
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    edges = [e for e in graph._edges_list() if e._n1 is not e._n2]
    a = np.fromiter((idx[e._n1] for e in edges), np.int64, len(edges))
    b = np.fromiter((idx[e._n2] for e in edges), np.int64, len(edges))
    back = np.ones(len(edges), bool) if mode == "both" else \
        ~np.fromiter((e._directed for e in edges), bool, len(edges))
    a, b = np.concatenate([a, b[back]]), np.concatenate([b, a[back]])
    return (nodes, b, a) if mode == "in" else (nodes, a, b)


def _csr(n, a, b, w=None):
    """CSR of arcs a -> b (int64 node indices), self-loops dropped; without weights parallel
    arcs merge, with weights the caller has merged them."""
    a, b = np.asarray(a, np.int64), np.asarray(b, np.int64)
    keep = a != b
    a, b = a[keep], b[keep]
    if w is None:
        key = np.unique(a * n + b)
        a, b = key // max(n, 1), key % max(n, 1)
    else:
        w = np.asarray(w, float)[keep]
        o = np.lexsort((b, a))
        a, b, w = a[o], b[o], w[o]
    off = np.zeros(n + 1, np.int32)
    np.cumsum(np.bincount(a, minlength=n), out=off[1:])
    return off, b.astype(np.int32), w


def paths_sweep(n, a, b, w=None, stress=False):
    """A BFS (Dijkstra with arc lengths w) from every node over arcs a -> b: arrays reach (nodes
    reached, itself excluded), dsum (their summed distance), dmax (the farthest), and with
    stress=True the shortest paths through each node (doubles). None without the kernel."""
    k = paths_backend()
    if k is None:
        return None
    off, adj, w = _csr(n, a, b, w)
    step = max(1, PATHS_WORK // max(len(adj), 1))
    mark = k.mark()
    try:
        po, pa = k.put(off), k.put(adj)
        pw = k.put(w) if w is not None else 0
        outs = [k.put(np.zeros(max(n, 1))) for _ in range(4 if stress else 3)]
        for s0 in range(0, n, step):
            progress(s0, n, "sources")
            if k.call("paths_sweep", n, po, pa, pw, s0, min(n, s0 + step), *outs[:3],
                      outs[3] if stress else 0) < 0:
                raise MemoryError("the paths kernel ran out of memory")
        res = [k.read(p, float, n) for p in outs]
    finally:
        k.release(mark)
    return tuple(res) + (() if stress else (None,))


def paths_group(n, a, b, group):
    """Sum over ordered pairs (s, t) outside `group` (a bool array), t reachable from s, of the
    share of shortest s-t paths through a member. None without the kernel."""
    k = paths_backend()
    if k is None:
        return None
    off, adj, _ = _csr(n, a, b)
    step = max(1, PATHS_WORK // (2 * max(len(adj), 1)))
    mark = k.mark()
    try:
        po, pa, pg = k.put(off), k.put(adj), k.put(np.asarray(group, np.uint8))
        out = k.put(np.zeros(1))
        for s0 in range(0, n, step):
            progress(s0, n, "sources")
            if k.call("paths_group", n, po, pa, pg, s0, min(n, s0 + step), out) < 0:
                raise MemoryError("the paths kernel ran out of memory")
        return float(k.read(out, float, 1)[0])
    finally:
        k.release(mark)


# ---- the SAND loops (kernel/stats_kernel.c) ------------------------------------------------
# varnets.mb_path's lasso, autoreg._autologistic_draw's Gibbs sweeps and sbmClusters' Kernighan-Lin pass;
# each keeps its numpy code.

def stats_backend():
    """The kernel if it has mb_lasso, autologistic and sbm_kl_pass (a page's older .wasm may not), else None."""
    b = backend()
    if b is None:
        return None
    if isinstance(b, _Native):
        P, I, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
        for name, res, args in (("mb_lasso", I, [I, I, P, P, D, I, D]),
                                ("autologistic", None, [I, P, P, P, P, D, P, P, I, P]),
                                ("sbm_kl_pass", I, [I, I, P, P, P, I, P])):
            f = getattr(b.lib, name)
            f.restype, f.argtypes = res, args
        return b
    return b if hasattr(b.ex, "sbm_kl_pass") else None


def mb_lasso(k, S, B, lams, iters, tol):
    """varnets.mb_path's loop over lams with kernel k: S and B are (R, p, p); yields after each lam
    with B (updated in place) holding its coefficients."""
    R, p = S.shape[0], S.shape[-1]
    mark = k.mark()
    try:
        pS, pB = k.put(np.asarray(S, float)), k.put(B)
        for lam in lams:
            if k.call("mb_lasso", R, p, pS, pB, float(lam), int(iters), float(tol)) < 0:
                raise MemoryError("the kernel ran out of memory")
            B[...] = k.read(pB, float, B.size).reshape(B.shape)
            yield lam
    finally:
        k.release(mark)


def autologistic(k, A, base, eta, order, y, U):
    """Gibbs sweeps with kernel k, one per row of U (uniforms, one per node): node order[t] in turn
    redrawn given its neighbours. A: (off, adj, w), the CSR of the weights (autologistic_csr).
    y (0.0 / 1.0) updated in place."""
    n = len(y)
    mark = k.mark()
    try:
        py = k.put(np.asarray(y, float))
        k.call("autologistic", n, *map(k.put, A), k.put(np.asarray(base, float)), float(eta),
               k.put(np.asarray(order, np.int32)), k.put(np.asarray(U, float)), len(U), py)
        y[:] = k.read(py, float, n)
    finally:
        k.release(mark)


def autologistic_csr(A):
    """(off, adj, w) of a dense weight matrix, as autologistic wants it."""
    r, c = np.nonzero(A)
    off = np.zeros(len(A) + 1, np.int32)
    np.cumsum(np.bincount(r, minlength=len(A)), out=off[1:])
    return off, c.astype(np.int32), np.asarray(A[r, c], float)


def sbm_kl_pass(k, nbrs, deg, groups, dc, grp):
    """sbmClusters' Kernighan-Lin pass with kernel k from grp (int array, updated in place to the
    best state seen): nbrs the neighbour lists (no self-loops), deg their lengths."""
    n = len(nbrs)
    off = np.zeros(n + 1, np.int32)
    np.cumsum([len(x) for x in nbrs], out=off[1:])
    adj = np.fromiter((j for x in nbrs for j in x), np.int32, int(off[-1]))
    mark = k.mark()
    try:
        pg = k.put(np.asarray(grp, np.int32))
        if k.call("sbm_kl_pass", n, int(groups), k.put(off), k.put(adj), k.put(np.asarray(deg, float)), int(dc), pg) < 0:
            raise MemoryError("the kernel ran out of memory")
        grp[:] = k.read(pg, np.int32, n)
    finally:
        k.release(mark)
