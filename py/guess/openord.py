"""openOrdLayout: OpenOrd's large-graph layout (Martin, Brown, Klavans & Boyack 2011; Sandia's
BSD-licensed C++, ported). The layout itself (five annealing stages over a density grid, with
edge cutting) is C: py/guess/kernel/openord_kernel.c, in the same library and .wasm as the ERGM
kernel. The multilevel scheme of OpenOrd's recursive_layout.sh is here: lay out with full edge
cutting, cluster by average link (average_link), merge each cluster into a node (coarsen), lay
out the coarsest graph, then place each cluster's nodes at its spot and lay out again (refine).

Without the kernel (CPython with no C compiler, or a page whose .wasm hasn't loaded) the command
falls back to igraph's DrL with a note: OpenOrd updates one node at a time against a density
grid the previous node just changed, so a numpy version would be a different algorithm or a
Python loop a thousand times slower."""
import math
import random

import numpy as np

from . import ergmkernel as K
from .model import GuessError, progress

STAGES = ("liquid", "expansion", "cooldown", "crunch", "simmer")
# OpenOrd's .parms files (examples/*.parms; layout's built-in schedule is "coarsen"): initial
# values, then each stage's iterations, temperature, attraction and damping_mult
PARMS = {
    "coarsen": [0, 2000, 10, 1, 200, 2000, 2, 1, 200, 2000, 10, 1, 200, 2000, 1, .1, 50, 250, 1, .25, 100, 250, .5, 0],
    "coarsest": [0, 2000, 10, 1, 200, 2000, 2, 1, 200, 2000, 10, 1, 200, 2000, 1, .1, 200, 250, 1, .25, 100, 250, .5, 0],
    "refine": [0, 50, .5, 0, 0, 2000, 2, 1, 50, 500, .1, .25, 50, 200, 1, .1, 50, 250, 1, .25, 0, 250, .5, 0],
    "final": [0, 50, .5, 0, 0, 2000, 2, 1, 50, 50, .1, .25, 50, 200, 1, .1, 50, 250, 1, .25, 25, 250, .5, 0],
}
# recursive_layout.sh's edge cutting: INIT_CUT / COARSE_CUT while coarsening, REFINE_CUT / FINAL_CUT after
COARSEN_CUT, REFINE_CUT = 1.0, 0.5
SCALE = 450.0          # refine -s: the coarser layout is scaled to this half-width
LENGTH = 40.0          # pixels for the median edge (OpenOrd's units are arbitrary), as sgdLayout's length
OO_EDGE = 1.0          # OpenOrd's own median edge length, to map pinned positions into its units (measured below)
WORK = 3_000_000       # nodes + arcs updated per kernel call: interrupts and progress between calls
SERIAL_BATCH = 1       # threads = 1: OpenOrd's order, each move worked out without touching the grids (1.7x faster)
BATCH = 64             # threads > 1: nodes moved together (any thread count, even 1, gives the same layout)


def backend():
    """The kernel if it has the OpenOrd layout (a page's older .wasm may not), else None."""
    b = K.backend()
    if b is None:
        return None
    if isinstance(b, K._Native):
        import ctypes
        P, I = ctypes.c_void_p, ctypes.c_int
        for name, res, args in (("oo_new", P, [I, P, P, P, P, P, ctypes.c_float, ctypes.c_uint32, P, I, I]),
                                ("oo_run", I, [P, I]), ("oo_get", None, [P, P, P]), ("oo_free", None, [P])):
            f = getattr(b.lib, name)
            f.restype, f.argtypes = res, args
        return b
    return b if hasattr(b.ex, "oo_new") else None


def _csr(n, pairs, w):
    """Arcs both ways of the undirected pairs (i < j), each row sorted: off, adj, weights, and
    each arc's pair."""
    a = np.concatenate([pairs[:, 0], pairs[:, 1]])
    b = np.concatenate([pairs[:, 1], pairs[:, 0]])
    o = np.lexsort((b, a))
    off = np.zeros(n + 1, np.int32)
    np.cumsum(np.bincount(a, minlength=n), out=off[1:])
    return off, b[o].astype(np.int32), np.concatenate([w, w])[o].astype(np.float32), np.tile(np.arange(len(pairs)), 2)[o]


def layout(k, n, pairs, w, parms, cut, seed, xy=None, label="iterations", fixed=None, threads=1):
    """One OpenOrd layout with kernel k: positions (n x 2, float32) and the pairs edge cutting
    left in at least one end's list (OpenOrd's .iedges). fixed: a bool per node that stays at
    xy; threads > 1 moves nodes in batches (see BATCH)."""
    off, adj, aw, pair = _csr(n, pairs, w)
    start = np.zeros(2 * n, np.float32) if xy is None else np.asarray(xy, np.float32).reshape(-1)
    parms = np.asarray(parms, np.float32)
    total = int(sum(parms[4::4])) + 6
    step = max(1, WORK // max(n + len(adj), 1))
    mark = k.mark()
    st = None
    try:
        ptrs = [k.put(x) for x in (off, adj, aw, start, parms)]
        pin = k.put(np.asarray(fixed, np.uint8)) if fixed is not None and np.any(fixed) else 0
        batch, nt = (BATCH, int(threads)) if threads > 1 else (SERIAL_BATCH, 1)
        st = k.call("oo_new", n, *ptrs, float(cut), int(seed) & 0xFFFFFFFF, pin, batch, nt)
        st = int(st or 0) & 0xFFFFFFFF if not isinstance(k, K._Native) else st
        if not st:
            raise MemoryError("openOrdLayout: the kernel ran out of memory")
        done = 0
        while k.call("oo_run", st, step):
            done += step
            progress(done, total, label)
        pxy, pal = k.put(np.zeros(2 * n, np.float32)), k.put(np.zeros(len(adj), np.uint8))
        k.call("oo_get", st, pxy, pal)
        xy = k.read(pxy, np.float32, 2 * n).reshape(n, 2)
        kept = np.zeros(len(pairs), bool)
        kept[pair[k.read(pal, np.uint8, len(adj)).astype(bool)]] = True
    finally:
        if st:
            k.call("oo_free", st)
        k.release(mark)
    return xy, pairs[kept]


def _dist(xy, p):
    d = xy[p[:, 0]].astype(float) - xy[p[:, 1]]
    return np.sqrt((d * d).sum(1)).astype(np.float32)


def _threshold(ms, nb=10):
    """average_link's select_threshold: walking down the sorted shortest-edge lengths, the first
    length where the normalized curve's slope drops below 1/2."""
    N, top = len(ms), (float(ms.max()) if len(ms) else 0.0)
    if top <= 0:
        return 0.0
    i = N - 1
    for _ in range(nb):
        if i <= 0:
            break
        i -= 1
    thr = None
    while i > 0:
        h = 0
        while h < nb and i < N:
            i += 1
            h += 1
        if i >= N:
            break
        up = ms[i]
        h = 0
        while h < 2 * nb and i > 0:
            i -= 1
            h += 1
        if i <= 0:
            break
        slope = N / (top * 2 * h) * (up - ms[i])
        i += nb
        if slope < .5:
            return float(ms[i]) if thr is None else thr   # OpenOrd leaves it unset when the first slope is flat
        thr = float(ms[i])
        i -= 1
    return top if thr is None else thr   # OpenOrd stops here ("automatic threshold identification failed")


def average_link(n, xy, iedges, full):
    """average_link's clusters (one shortest edge per node, automatic threshold): a cluster
    index per node, 0 .. k-1. Nodes without edges get a cluster each (OpenOrd drops them)."""
    d_full = _dist(xy, full)
    # each node's shortest full edge, the lowest-numbered neighbour on ties
    ends = np.concatenate([full[:, 0], full[:, 1]])
    other = np.concatenate([full[:, 1], full[:, 0]])
    dd = np.concatenate([d_full, d_full])
    o = np.lexsort((other, dd, ends))
    first = np.ones(len(o), bool)
    first[1:] = ends[o][1:] != ends[o][:-1]
    best = o[first]
    ms = np.zeros(n, np.float32)
    ms[ends[best]] = dd[best]
    lo, hi = np.minimum(ends[best], other[best]), np.maximum(ends[best], other[best])
    iedges = iedges.astype(np.int64)     # int64: intp is int32 under Pyodide
    pairs = np.unique(np.concatenate([iedges[:, 0] * n + iedges[:, 1], lo.astype(np.int64) * n + hi]))
    pairs = np.stack([pairs // n, pairs % n], 1)
    dist = _dist(xy, pairs)
    order = np.argsort(dist, kind="stable")
    T = _threshold(np.sort(ms))

    cluster, newc = [0] * n, [0] * n
    sumd, sumx, sumy = [0.0] * n, [0.0] * n, [0.0] * n
    npap, ncord, joinable = [0] * n, [0] * n, [0] * n
    nc = 0
    X, Y = xy[:, 0].tolist(), xy[:, 1].tolist()
    for p1, p2, d in zip(pairs[order, 0].tolist(), pairs[order, 1].tolist(), dist[order].tolist()):
        c1 = cluster[p1]
        while newc[c1]:
            c1 = newc[c1]
        cluster[p1] = c1
        c2 = cluster[p2]
        while newc[c2]:
            c2 = newc[c2]
        cluster[p2] = c2
        if c1 == 0 and c2 == 0:
            nc += 1
            cluster[p1] = cluster[p2] = nc
            sumd[nc], sumx[nc], sumy[nc] = 2 * d, X[p1] + X[p2], Y[p1] + Y[p2]
            npap[nc] = ncord[nc] = 2
            if d > T:
                joinable[nc] = 1
        elif c1 == 0 or c2 == 0:
            a, c = (p1, c2) if c1 == 0 else (p2, c1)
            cluster[a] = c
            sumd[c] += d
            sumx[c] += X[a]
            sumy[c] += Y[a]
            npap[c] += 1
            ncord[c] += 1
        elif c1 != c2 and (d <= T or joinable[c1] or joinable[c2]):
            n1, n2 = npap[c1], npap[c2]
            dc = math.hypot(sumx[c1] / n1 - sumx[c2] / n2, sumy[c1] / n1 - sumy[c2] / n2)
            a1, a2 = sumd[c1] / ncord[c1], sumd[c2] / ncord[c2]
            expected = .564 * a1 * math.sqrt(n1) + .564 * a2 * math.sqrt(n2) + (d - a1) / 2 + (d - a2) / 2
            if (dc - expected) / d < 0 or d > T:
                # OpenOrd means to keep a join of two joinable clusters joinable, but writes == for =
                nc += 1
                newc[c1] = newc[c2] = nc
                sumd[nc] = sumd[c1] + sumd[c2] + d
                sumx[nc], sumy[nc] = sumx[c1] + sumx[c2], sumy[c1] + sumy[c2]
                npap[nc] = n1 + n2
                ncord[nc] = ncord[c1] + ncord[c2] + 1
    number = {}
    for c in range(1, nc + 1):
        if not newc[c]:
            number[c] = len(number)
    out = np.empty(n, np.intp)
    extra = len(number)
    for i in range(n):
        c = cluster[i]
        if c:
            while newc[c]:
                c = newc[c]
            out[i] = number[c]
        else:
            out[i], extra = extra, extra + 1
    return out


def coarsen(cl, full, w):
    """coarsen -n: the cluster graph. Returns its full pairs with summed weights, and the pairs
    laid out: each cluster's 5 to 15 strongest links (more for bigger clusters) by weight over
    the square root of both clusters' total weights."""
    k = int(cl.max()) + 1
    denom = np.bincount(cl[full[:, 0]], w, k) + np.bincount(cl[full[:, 1]], w, k)
    a, b = cl[full[:, 0]], cl[full[:, 1]]
    keep = a != b
    key = np.minimum(a, b)[keep].astype(np.int64) * k + np.maximum(a, b)[keep]
    uk, inv = np.unique(key, return_inverse=True)
    cw = np.bincount(inv, w[keep], len(uk))
    cp = np.stack([uk // k, uk % k], 1)
    norm = cw / np.sqrt(denom[cp[:, 0]] * denom[cp[:, 1]])
    size = np.bincount(cl, minlength=k)
    lo, hi = math.log(size.min()), math.log(size.max())
    topn = np.full(k, 5) if lo == hi else (5 + 10 * (np.log(size) - lo) / (hi - lo)).astype(int)
    # each row's top links, ties to the higher-numbered cluster (OpenOrd walks its multimap backwards)
    rows = np.concatenate([cp[:, 0], cp[:, 1]])
    cols = np.concatenate([cp[:, 1], cp[:, 0]])
    vals = np.concatenate([norm, norm]).astype(np.float32)
    o = np.lexsort((-cols, -vals, rows))
    start = np.searchsorted(rows[o], rows[o], "left")
    rank = np.arange(len(o)) - start
    picked = np.zeros(len(cp), bool)
    picked[np.tile(np.arange(len(cp)), 2)[o][rank < topn[rows[o]]]] = True
    return cp, cw, cp[picked], norm[picked]


def refine(xy, cl):
    """refine -s 450: each node at its cluster's place, the coarse layout scaled so its larger
    half-width is SCALE."""
    mx, mn = max(-1.0, float(xy.max(initial=-1.0))), min(1.0, float(xy.min(initial=1.0)))
    span = max(mx, -mn)
    return xy[cl] * (SCALE / span)


SETTINGS = ("iterations", "temperature", "attraction", "damping")   # each stage's four numbers, in .parms order


def run(k, n, pairs, w, cut=0.8, seed=0, levels=0, over=None, xy=None, fixed=None, threads=1):
    """openOrdLayout's positions (n x 2) with kernel k: one layout (levels=0) or OpenOrd's
    multilevel scheme with `levels` coarsenings. over: (setting, stage) -> value, for every
    layout. xy and fixed: starting positions and pinned nodes (single level only)."""
    def parms(name):
        p = list(PARMS[name])
        for (setting, st), v in (over or {}).items():
            p[4 * (STAGES.index(st) + 1) + SETTINGS.index(setting)] = v
        return p

    # nodes without edges stay out (as in OpenOrd, which only sees nodes in its edge list): alone
    # they just drift outward through the density grid; the caller packs them
    used = np.zeros(n, bool)
    used[pairs.reshape(-1)] = True
    if not used.all():
        idx = np.flatnonzero(used)
        out = np.zeros((n, 2), np.float32) if xy is None else np.asarray(xy, np.float32).copy()
        if len(idx):
            out[idx] = run(k, len(idx), np.searchsorted(idx, pairs), w, cut, seed, levels, over,
                           None if xy is None else out[idx], None if fixed is None else fixed[idx], threads)
        return out
    if not levels:
        return layout(k, n, pairs, w, parms("coarsen"), cut, seed, xy, fixed=fixed, threads=threads)[0]
    graphs, clusters = [(n, pairs, w, pairs, w)], []
    for L in range(levels):
        m, fp, fw, ip, iw = graphs[-1]
        xy, kept = layout(k, m, ip, iw, parms("coarsen"), COARSEN_CUT, seed, label=f"level {L + 1}", threads=threads)
        cl = average_link(m, xy, kept, fp)
        clusters.append(cl)
        cp, cw, lp, lw = coarsen(cl, fp, fw)
        graphs.append((int(cl.max()) + 1, cp, cw, lp, lw))
    m, _, _, ip, iw = graphs[-1]
    xy = layout(k, m, ip, iw, parms("coarsest"), cut, seed, label=f"level {levels + 1}", threads=threads)[0]
    for L in range(levels - 1, -1, -1):
        m, _, _, ip, iw = graphs[L]
        xy = layout(k, m, ip, iw, parms("final" if L == 0 else "refine"), REFINE_CUT, seed,
                    xy=refine(xy, clusters[L]), label=f"refining level {L + 1}", threads=threads)[0]
    return xy


def install(session):
    from .layouts import _binpack_positions, _Layouts

    lay = _Layouts(session)

    def openOrdLayout(edgeCut=0.8, seed=0, multilevel=False, iterations=None, temperature=None,
                      attraction=None, damping=None, threads=1):
        """OpenOrd's layout for large graphs (DrL's successor): five rounds of
        simulated annealing over a density grid that pull clusters together and
        cut long edges so clusters separate. Tens of thousands of nodes in seconds.
        The graph's pieces are packed side by side afterward.

        Arguments:
            edgeCut     how much edge cutting, from 0 (none: one round blob) to 1
                        (most: clusters far apart); OpenOrd's default 0.8
            seed        any number repeats the layout; None varies it
            multilevel  true runs OpenOrd's multilevel scheme: lay out, merge
                        clusters into nodes, lay out that smaller graph, then
                        spread each cluster back out and polish; a number gives
                        how many times to merge (true is 1). Slower, with
                        cleaner clusters on big graphs
            iterations  a dict of stage names (liquid, expansion, cooldown, crunch,
                        simmer) to iteration counts, overriding OpenOrd's
                        200, 200, 200, 50 and 100
            temperature  a dict of stage names to how far nodes jump at random
                        when the stage starts (OpenOrd: 2000, 2000, 2000, 250,
                        250; expansion and simmer cool it as they go)
            attraction  a dict of stage names to how hard edges pull (OpenOrd:
                        10, 10, 1, 1, .5)
            damping     a dict of stage names to how far a node moves toward
                        its neighbors' center each round, 0 to 1 (OpenOrd: 1, 1,
                        .1, .25, 0)
            threads     how many threads move nodes (native Python only; the
                        browser uses one); more than 1 moves nodes in batches,
                        as OpenOrd's parallel version, which gives a slightly
                        different layout than 1, the same for any number above 1

        Pinned nodes (fixed = true) stay where they are and the others are laid
        out around them; the layout then keeps your coordinates (no packing of
        pieces), and multilevel is single-level.

        Example: openOrdLayout(edgeCut=0.95, multilevel=true)
        Example: openOrdLayout(attraction={"liquid": 20}, threads=8)"""
        try:
            cut = float(edgeCut)
        except (TypeError, ValueError):
            raise GuessError(f"openOrdLayout: edgeCut should be a number from 0 to 1, got {edgeCut!r}") from None
        if not 0 <= cut <= 1:
            raise GuessError(f"openOrdLayout: edgeCut should be from 0 to 1, got {edgeCut!r}")
        levels = int(multilevel)
        if levels < 0:
            raise GuessError("openOrdLayout: multilevel should be true, false or a number of levels")
        over = {}
        for setting, given in zip(SETTINGS, (iterations, temperature, attraction, damping)):
            if given is not None and not isinstance(given, dict):
                raise GuessError(f'openOrdLayout: {setting} should be a dict of stages, e.g. {{"liquid": 100}}')
            for st, v in dict(given or {}).items():
                if st not in STAGES:
                    raise GuessError(f"openOrdLayout: {setting} has {st!r}; the stages are {', '.join(STAGES)}")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or (setting == "damping" and v > 1):
                    raise GuessError(f"openOrdLayout: {st} {setting} should be a number "
                                     + ("from 0 to 1" if setting == "damping" else ">= 0"))
                over[setting, st] = int(v) if setting == "iterations" else float(v)
        try:
            threads = max(1, int(threads))
        except (TypeError, ValueError):
            raise GuessError(f"openOrdLayout: threads should be a number, got {threads!r}") from None
        try:
            seed = int(seed) if seed is not None else random.randrange(2 ** 32)
        except (TypeError, ValueError):
            raise GuessError(f"openOrdLayout: seed should be a number, got {seed!r}") from None
        k = backend()
        s = lay.snap()
        pinned = s.fixed.any()
        if k is None:
            if pinned:
                raise GuessError("openOrdLayout: pinned nodes need the compiled kernel, which isn't available here")
            print("openOrdLayout: the compiled kernel isn't available here, so igraph's DrL "
                  "(OpenOrd's single-level predecessor) lays the graph out instead")
            return session.ns["drlLayout"](seed=seed)
        if pinned and levels:
            print("openOrdLayout: with pinned nodes the layout is single-level (merging nodes would move them)")
            levels = 0
        if s.n == 0:
            return lay.finish()
        keep = s.src != s.dst
        a, b = np.minimum(s.src, s.dst)[keep], np.maximum(s.src, s.dst)[keep]
        key, inv = np.unique(a.astype(np.int64) * s.n + b, return_inverse=True)
        w = np.bincount(inv, s.weight[keep], len(key))
        w = np.where(w > 0, w, 1e-9)        # as drlLayout: igraph needs positive weights
        pairs = np.stack([key // s.n, key % s.n], 1).astype(np.intp)
        if pinned:
            # into OpenOrd's units and back: the pinned nodes keep their coordinates, the others start where they are
            c = s.pos[s.fixed].mean(0)
            f = OO_EDGE / LENGTH
            P = run(k, s.n, pairs, w, cut, seed, 0, over, (s.pos - c) * f, s.fixed, threads).astype(float) / f + c
            P[s.fixed] = s.pos[s.fixed]
            return lay.apply(s, P)
        P = run(k, s.n, pairs, w, cut, seed, levels, over, threads=threads).astype(float)
        med = float(np.median(_dist(P, pairs))) if len(pairs) else 0.0
        P = P * (LENGTH / med if med > 0 else 1.0) - s.size / 2
        keep_pos, s.pos = s.pos, P
        try:
            P = _binpack_positions(s, False)
        finally:
            s.pos = keep_pos
        lay.apply(s, P)

    session.register_command("openOrdLayout", openOrdLayout)
