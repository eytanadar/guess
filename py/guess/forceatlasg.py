"""forceAtlasGLayout: ForceAtlas2 for large graphs ("ForceAtlas for GUESS"). The forces and
adaptive speeds are the published ForceAtlas2's (Jacomy et al., PLOS ONE 2014), run in C
(py/guess/kernel/fa2g_kernel.c, in the same library and .wasm as the ERGM kernel) with
Barnes-Hut repulsion. Around it, in Python: each connected piece is laid out on its own (and
the pieces packed side by side, so gravity doesn't squeeze them together), coarsened by
matching heavy edges down to a few hundred nodes, laid out from a pivot-MDS draft rather than
at random, then spread back out level by level with a short refinement at each.

Without the kernel (CPython with no C compiler, or a page whose .wasm hasn't loaded) the
command falls back to forceAtlas2Layout with a note."""
import os
import random
from types import SimpleNamespace

import numpy as np

from . import ergmkernel as K
from .model import GuessError, progress
from .openord import _csr

COARSEST = 300         # stop coarsening at this many nodes
LENGTH = 40.0          # pixels for the median edge, as openOrdLayout and sgdLayout
PIVOTS = 100           # pivots for the stress term
WORK = 2_000_000       # nodes + arcs updated per kernel call: progress and interrupts between calls
THETA = 1.2            # Barnes-Hut: a cell this many times smaller than its distance counts as one body
BH_THETA = 0.5         # the same, for the spring layouts' repulsion (they were exact: keep it close)
REFINE = 5             # levels after the coarsest get this fraction of the steps
TOL = .002             # settled: nodes move under this many edge lengths a step for 10 steps
THREADS = min(8, os.cpu_count() or 1)   # native only: the same layout with any number
OVERLAP_ITERS = 200    # most steps of the preventOverlap pass
SPACING = 1.5          # preventOverlap: scale so the median gap to the nearest node is this many node widths
MARGIN = 1.2           # preventOverlap keeps nodes this many radii apart


def backend():
    """The kernel if it has this layout (a page's older .wasm may not), else None."""
    b = K.backend()
    if b is None:
        return None
    if isinstance(b, K._Native):
        import ctypes
        P, I, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
        for name, res, args in (("fg_new", P, [I, P, P, P, P, P, P, P, ctypes.c_uint32, I, P, P, P, P]),
                                ("fg_run", I, [P, I]), ("fg_get", None, [P, P]), ("fg_free", None, [P]),
                                ("fg_repulsion", I, [I, P, P, I, D, D, I, P])):
            f = getattr(b.lib, name)
            f.restype, f.argtypes = res, args
        return b
    return b if hasattr(b.ex, "fg_new") else None


def steps(k, n, pairs, w, mass, xy, params, seed, fixed=None, piv=None, hops=None, radius=None, anchor=None,
          label="iterations", chunk=WORK):
    """ForceAtlas2 in the kernel from positions xy (n x 2), a chunk of nodes + arcs updated at a
    time: yields None after each chunk, then the final positions; with label=None, yields the
    positions after every chunk (continuous=true). params: scaling, gravity, strong, linlog,
    theta, jitter, iterations, tolerance, stress, threads, dissuade (fa2g_kernel.c's P_*).
    radius: per node, to keep nodes from overlapping; anchor: per node, the node its gravity
    pulls toward (-1: the center)."""
    off, adj, aw, _ = _csr(n, pairs, w)
    iters = int(params[6])
    step = max(1, chunk // max(n + len(adj), 1))
    mark = k.mark()
    st = None
    try:
        ptrs = [k.put(x) for x in (off, adj, aw, np.asarray(mass, float), np.asarray(xy, float).reshape(-1))]
        pin = k.put(np.asarray(fixed, np.uint8)) if fixed is not None and np.any(fixed) else 0
        npiv = 0 if piv is None else len(piv)
        pp = k.put(np.asarray(piv, np.int32)) if npiv else 0
        ph = k.put(np.asarray(hops, np.float32)) if npiv else 0
        rad = k.put(np.asarray(radius, float)) if radius is not None else 0
        anc = k.put(np.asarray(anchor, np.int32)) if anchor is not None and np.any(anchor >= 0) else 0
        st = k.call("fg_new", n, *ptrs, pin, k.put(np.asarray(params, float)), int(seed) & 0xFFFFFFFF,
                    npiv, pp, ph, rad, anc)
        st = int(st or 0) & 0xFFFFFFFF if not isinstance(k, K._Native) else st
        if not st:
            raise MemoryError("forceAtlasGLayout: the kernel ran out of memory")
        out = k.put(np.zeros(2 * n, float))
        get = lambda: (k.call("fg_get", st, out), k.read(out, float, 2 * n).reshape(n, 2))[1]
        done = 0
        while (more := k.call("fg_run", st, step)) == 1:
            done += step
            if label is None:
                yield get()
            else:
                progress(done, iters, label)
                yield None
        if more < 0:
            raise MemoryError("forceAtlasGLayout: the kernel ran out of memory")
        yield get()
    finally:
        if st:
            k.call("fg_free", st)
        k.release(mark)


def repulsion(P, power, cutoff=None, mass=None, theta=None):
    """sum_j mass_j (p_i - p_j) / d^power by Barnes-Hut in the kernel (n x 2), or None without
    it (or with an older .wasm)."""
    k = backend()
    if k is None or (not isinstance(k, K._Native) and not hasattr(k.ex, "fg_repulsion")):
        return None
    n = len(P)
    mark = k.mark()
    try:
        out = k.put(np.zeros(2 * n, float))
        m = k.put(np.asarray(mass, float)) if mass is not None else 0
        ok = k.call("fg_repulsion", n, k.put(np.asarray(P, float).reshape(-1)), m, int(power),
                    float(cutoff) if cutoff is not None else 0.0, float(BH_THETA if theta is None else theta),
                    THREADS, out)
        return k.read(out, float, 2 * n).reshape(n, 2) if ok else None
    finally:
        k.release(mark)


def force(*args, **kw):
    """steps()' final positions."""
    for P in steps(*args, **kw):
        pass
    return P


def match(n, pairs, w, mass, rng):
    """One coarsening step: a group per node (0 .. k-1). Each node picks the neighbour with the
    heaviest edge for their masses; pairs that pick each other merge, and so do nodes whose pick
    is in such a pair (a star merges in one step, where plain matching takes a leaf at a time).
    Ties go by a random key per edge, the same both ways: by node number, a mesh's picks would
    rarely be mutual."""
    a = np.concatenate([pairs[:, 0], pairs[:, 1]])
    b = np.concatenate([pairs[:, 1], pairs[:, 0]])
    score = np.concatenate([w, w]) / (mass[a] * mass[b])
    tie = np.tile(rng.random(len(pairs)), 2)
    o = np.lexsort((tie, -score, a))
    first = np.ones(len(o), bool)
    first[1:] = a[o][1:] != a[o][:-1]
    pick = np.arange(n)
    pick[a[o][first]] = b[o][first]
    mutual = (pick[pick] == np.arange(n)) & (pick != np.arange(n))
    root = np.where(mutual, np.minimum(np.arange(n), pick), np.arange(n))
    join = ~mutual & mutual[pick]
    root[join] = root[pick[join]]
    return np.unique(root, return_inverse=True)[1]


def coarsen(group, pairs, w, mass):
    """The graph of groups: its pairs and summed weights, and each group's summed mass."""
    k = int(group.max()) + 1
    a, b = group[pairs[:, 0]], group[pairs[:, 1]]
    keep = a != b
    key = np.minimum(a, b)[keep].astype(np.int64) * k + np.maximum(a, b)[keep]
    uk, inv = np.unique(key, return_inverse=True)
    return np.stack([uk // k, uk % k], 1).astype(np.intp), np.bincount(inv, w[keep], len(uk)), np.bincount(group, mass, k)


def _hops(n, pairs, sources):
    from .layouts import _bfs_hops
    off, adj = _csr(n, pairs, np.zeros(len(pairs)))[:2]
    return _bfs_hops(off.astype(np.intp), adj.astype(np.intp), n, sources)


def draft(n, pairs, rng):
    """Pivot MDS on hop counts (pivotMDSLayout's), mean edge 1, jittered: nodes with the same
    hops to every pivot (a clique's) would otherwise share a spot."""
    from .layouts import _pivot_mds
    snap = SimpleNamespace(n=n, pairs=pairs, degree=np.bincount(pairs.reshape(-1), minlength=n))
    off, adj = _csr(n, pairs, np.zeros(len(pairs)))[:2]
    snap.csr = off.astype(np.intp), adj.astype(np.intp)
    X = _pivot_mds(snap, None)
    X = X - X.mean(0)
    el = float(np.hypot(*(X[pairs[:, 0]] - X[pairs[:, 1]]).T).mean()) if len(pairs) else 0.0
    X = X / el if el > 1e-9 * (np.abs(X).max() + 1e-300) and np.isfinite(X).all() else np.zeros((n, 2))
    return X + rng.uniform(-.1, .1, (n, 2))


def pivots(n, pairs, count=PIVOTS):
    """count pivots spread by max-min hops (the first the best connected), and their hops."""
    from .layouts import _bfs_hops
    off, adj = _csr(n, pairs, np.zeros(len(pairs)))[:2]
    off, adj = off.astype(np.intp), adj.astype(np.intp)
    piv = [int(np.argmax(np.diff(off)))]
    rows = [_bfs_hops(off, adj, n, piv)[0]]
    near = rows[0].astype(float)
    for _ in range(min(count, n) - 1):
        nxt = int(np.argmax(near))
        if near[nxt] <= 0:
            break
        piv.append(nxt)
        rows.append(_bfs_hops(off, adj, n, [nxt])[0])
        near = np.minimum(near, rows[-1])
    return np.array(piv, np.int32), np.maximum(np.array(rows, np.float32), 0)


def spacing(P, k=12):
    """Each point's distance to its nearest neighbour among the k before and after it in x and in
    y order: an upper bound on the true nearest distance, close for k ~ 12 (no scipy here)."""
    best = np.full(len(P), np.inf)
    for ax in (0, 1):
        o = np.argsort(P[:, ax], kind="stable")
        Q, b = P[o], np.full(len(P), np.inf)
        for j in range(1, min(k, len(P) - 1) + 1):
            d = np.hypot(*(Q[j:] - Q[:-j]).T)
            b[j:] = np.minimum(b[j:], d)
            b[:-j] = np.minimum(b[:-j], d)
        best[o] = np.minimum(best[o], b)
    return best


def _params(opt, iterations=None, stress=0.0):
    return [opt["scaling"], opt["gravity"], opt["strong"], opt["linlog"], THETA, opt["jitter"],
            iterations or opt["iterations"], TOL, stress, THREADS, opt["dissuade"]]


def component(k, n, pairs, w, opt, seed, rng, multilevel=True, anchor=None):
    """One connected piece's positions (n x 2, in ForceAtlas2's units). anchor: as for steps(),
    on the full graph only (coarser levels pull toward the center)."""
    if n == 1:
        return np.zeros((1, 2))
    mass = 1.0 + np.bincount(pairs.reshape(-1), minlength=n)
    levels = [(n, pairs, w, mass)]
    groups = []
    while multilevel and levels[-1][0] > COARSEST:
        m, p, ww, ms = levels[-1]
        g = match(m, p, ww, ms, rng)
        if g.max() + 1 > .85 * m:        # matching stalls (as on a big star of stars): lay out here
            break
        groups.append(g)
        levels.append((int(g.max()) + 1, *coarsen(g, p, ww, ms)))
    params = _params(opt)
    m, p, ww, ms = levels[-1]
    xy = draft(m, p, rng)
    for L in range(len(levels) - 1, -1, -1):
        m, p, ww, ms = levels[L]
        if L < len(levels) - 1:
            el = np.hypot(*(xy[levels[L + 1][1][:, 0]] - xy[levels[L + 1][1][:, 1]]).T)
            r = .1 * float(np.median(el)) if len(el) else 1.0
            xy = xy[groups[L]] + rng.uniform(-r, r, (m, 2))
        stress = opt["stress"] if L == 0 else 0.0
        piv, hops = pivots(m, p) if stress else (None, None)
        params[6] = opt["iterations"] if L == len(levels) - 1 else max(30, opt["iterations"] // REFINE)
        params[8] = stress
        xy = force(k, m, p, ww, ms, xy - xy.mean(0), params, seed + L, piv=piv, hops=hops,
                   anchor=anchor if L == 0 else None,
                   label=f"level {L + 1} of {len(levels)}" if len(levels) > 1 else "iterations")
    return xy


def install(session):
    from .layouts import _FOREVER, _binpack_positions, _bfs_hops, _noverlap_gen, _Layouts, _node_arg, _run_or_loop
    from .model import Node, elements_of

    lay = _Layouts(session)

    def forceAtlasGLayout(linLog=False, scaling=None, gravity=1.0, strongGravity=False, iterations=None,
                          multilevel=True, stress=0.0, preventOverlap=True, dissuadeHubs=False,
                          edgeWeightInfluence=1.0, gravitySources=None, continuous=False, seed=0):
        """ForceAtlas for GUESS: ForceAtlas2's forces on a multilevel scheme,
        for large graphs (tens of thousands of nodes in seconds). Each
        connected piece is laid out on its own, starting from a pivot-MDS
        sketch of a coarsened graph, and the pieces are packed side by side.

        Arguments:
            linLog               true draws clusters tighter and further apart
                                 (fewer crossings, less even spacing); default false
            scaling              repulsion strength (default 2, or 10 under 100 nodes)
            gravity              pull toward each piece's center (default 1)
            strongGravity        true makes gravity grow with distance
            iterations           most steps at each level (default 500); it stops
                                 sooner once nodes settle
            multilevel           false lays out the whole graph at once from the
                                 pivot-MDS sketch (slower on large graphs)
            stress               above 0 also pulls nodes toward distances in hops
                                 from 100 spread-out nodes, evening out edge
                                 lengths (try 1)
            preventOverlap       true (default) ends with a pass that pushes
                                 overlapping nodes apart (ForceAtlas2's adjust sizes),
                                 then nudges any still overlapping (Noverlap)
            dissuadeHubs         true pulls hubs less toward their neighbors, so
                                 they go to the periphery (authorities central)
            edgeWeightInfluence  0 ignores weights, 1 (default) uses them, more than
                                 1 exaggerates them
            gravitySources       nodes that act as extra centers of gravity: every
                                 node is pulled toward the nearest of them (in hops)
                                 instead of the center (MultiGravity ForceAtlas2)
            continuous           true keeps it running between cells from where the
                                 nodes are, in one level (stopLayout() or Esc ends
                                 it): drag nodes or change the graph and it carries
                                 on from there
            seed                 any number repeats the layout; None varies it

        Pinned nodes (fixed = true) stay where they are and the others are laid
        out around them from where they are, in one level; the layout then keeps
        your coordinates (no packing of pieces).

        Example: forceAtlasGLayout(linLog=true, stress=1)
        Example: forceAtlasGLayout(gravitySources=[v1, v2], dissuadeHubs=true)"""
        def num(name, v, lo=0.0):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not v >= lo:
                raise GuessError(f"forceAtlasGLayout: {name} should be a number >= {lo:g}, got {v!r}")
            return float(v)

        gravity, stress, infl = num("gravity", gravity), num("stress", stress), num("edgeWeightInfluence", edgeWeightInfluence)
        if scaling is not None:
            scaling = num("scaling", scaling)
            if scaling <= 0:
                raise GuessError("forceAtlasGLayout: scaling should be above 0")
        iters = 500 if iterations is None else int(num("iterations", iterations, 1))
        try:
            seed = int(seed) if seed is not None else random.randrange(2 ** 32)
        except (TypeError, ValueError):
            raise GuessError(f"forceAtlasGLayout: seed should be a number, got {seed!r}") from None
        sources = None
        if gravitySources is not None:
            srcs = [x for x in elements_of(gravitySources) if isinstance(x, Node)] \
                if not isinstance(gravitySources, (Node, str)) else [gravitySources]
            sources = list(dict.fromkeys(_node_arg(session.graph, x, "gravity source")._id for x in srcs))
            if not sources:
                raise GuessError("forceAtlasGLayout: gravitySources should be one or more nodes, e.g. gravitySources=[v1, v2]")
        k = backend()
        if k is None:
            print("forceAtlasGLayout: the compiled kernel isn't available here, so forceAtlas2Layout lays the graph out instead")
            return session.ns["forceAtlas2Layout"](
                iterations=iterations, scaling=scaling, gravity=gravity, strongGravity=bool(strongGravity),
                linLog=bool(linLog), dissuadeHubs=bool(dissuadeHubs), edgeWeightInfluence=infl,
                gravitySources=gravitySources, continuous=bool(continuous))

        def prep(s):
            """The snapshot's pairs (i < j), their summed weights, masses, each node's gravity anchor
            (or None) and the kernel's settings."""
            keep = s.src != s.dst
            a, b = np.minimum(s.src, s.dst)[keep], np.maximum(s.src, s.dst)[keep]
            key, inv = np.unique(a.astype(np.int64) * s.n + b, return_inverse=True)
            ew = np.abs(s.weight[keep])
            ew = np.ones_like(ew) if infl == 0 else ew ** infl
            w = np.bincount(inv, ew, len(key))
            w = np.where(w > 0, w, 1e-9)
            pairs = np.stack([key // s.n, key % s.n], 1).astype(np.intp)
            mass = 1.0 + np.bincount(pairs.reshape(-1), minlength=s.n)
            anchor = None
            idx = [s.index[x] for x in sources or () if x in s.index]
            if idx:
                indptr, ind = s.csr
                D = _bfs_hops(indptr, ind, s.n, idx).astype(float)
                D[D < 0] = np.inf
                anchor = np.where(np.isfinite(D.min(0)), np.array(idx)[np.argmin(D, 0)], -1)
                anchor[idx] = -1                  # the sources themselves feel the usual gravity
            opt = {"scaling": scaling if scaling is not None else (2.0 if s.n >= 100 else 10.0), "gravity": gravity,
                   "strong": float(bool(strongGravity)), "linlog": float(bool(linLog)), "iterations": iters,
                   "jitter": 10.0 if s.n >= 50000 else 1.0, "stress": stress,
                   "dissuade": float(mass.mean()) if dissuadeHubs and s.n else 0.0}
            return pairs, w, mass, anchor, opt

        def live(s, forever):
            """From where the nodes are, in one level, in ForceAtlas2's units (a pixel is
            1 / LENGTH) around the pinned nodes' center (or all nodes'): positions after each
            chunk of steps (forever) or once at the end; then the preventOverlap pass."""
            pairs, w, mass, anchor, opt = prep(s)
            half = s.size / 2
            C = s.pos + half
            c = C[s.fixed].mean(0) if s.fixed.any() else C.mean(0)
            f = 1.0 / LENGTH
            label, chunk = (None, 100_000) if forever else ("iterations", WORK)
            P = (C - c) * f
            phases = [(_params(opt, _FOREVER if forever else None), None)]
            if preventOverlap:
                phases.append((_params(opt, _FOREVER if forever else OVERLAP_ITERS), half.max(1) * MARGIN * f))
            for params, radius in phases:
                for X in steps(k, s.n, pairs, w, mass, P, params, seed, fixed=s.fixed, radius=radius,
                               anchor=anchor, label=label, chunk=chunk):
                    if X is not None:
                        P = X
                        if forever:
                            yield P / f + c - half
            if not forever:
                Q = P / f + c - half
                Q[s.fixed] = s.pos[s.fixed]
                yield Q

        if continuous:
            return _run_or_loop(lay, "forceAtlasGLayout", lambda s: live(s, True), True)
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        if s.fixed.any():
            return lay.apply(s, next(live(s, False)))
        pairs, w, mass, anchor, opt = prep(s)
        rng = np.random.default_rng(seed)
        P = np.zeros((s.n, 2))
        comps = [np.asarray(c, np.intp) for c in s.components]
        label, local = np.empty(s.n, np.intp), np.empty(s.n, np.intp)
        for ci, c in enumerate(comps):
            label[c], local[c] = ci, np.arange(len(c))
        o = np.argsort(label[pairs[:, 0]], kind="stable")
        cut = np.searchsorted(label[pairs[o, 0]], np.arange(len(comps) + 1))
        sub = lambda ci: (local[pairs[o[cut[ci]:cut[ci + 1]]]], w[o[cut[ci]:cut[ci + 1]]])
        anc = lambda c: None if anchor is None else np.where(anchor[c] >= 0, local[np.maximum(anchor[c], 0)], -1)
        for ci, c in enumerate(comps):
            if len(c) > 1:
                P[c] = component(k, len(c), *sub(ci), opt, seed + 7919 * ci, rng, bool(multilevel), anc(c))
        med = float(np.median(np.hypot(*(P[pairs[:, 0]] - P[pairs[:, 1]]).T))) if len(pairs) else 0.0
        f = LENGTH / med if med > 0 else 1.0
        if preventOverlap:
            big = comps[0]           # the largest piece: the others aren't packed yet, so would overlap it
            gap = float(np.median(spacing(P[big]))) if len(big) > 2 else 0.0
            if gap > 0:
                f = max(f, SPACING * float(np.median(s.size[big].max(1))) / gap)
            for ci, c in enumerate(comps):
                if len(c) > 1:
                    p, ww = sub(ci)
                    P[c] = force(k, len(c), p, ww, mass[c], P[c], _params(opt, OVERLAP_ITERS), seed + 7919 * ci,
                                 radius=s.size[c].max(1) / 2 * MARGIN / f, anchor=anc(c), label="overlaps")
        P = P * f - s.size / 2
        keep_pos, s.pos = s.pos, P
        try:
            P = _binpack_positions(s, False)
            if preventOverlap:       # the force pass leaves a dense core's last overlaps (2,242 on dic28)
                s.pos = P
                for P in _noverlap_gen(s, rng, 0.0, 1.0):
                    pass
        finally:
            s.pos = keep_pos
        lay.apply(s, P)

    session.register_command("forceAtlasGLayout", forceAtlasGLayout)
