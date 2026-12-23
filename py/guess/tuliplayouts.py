"""Layouts after plugins of the Tulip graph tool, written from the published methods:
PivotMDS (Brandes and Pich 2006), Tutte's barycentric embedding (Tutte 1963),
polyomino packing of components (Freivalds, Dancey, Kobourov and Petit 2001), and
align / distribute for a set of nodes.
"""
from types import SimpleNamespace

import numpy as np

from .layouts import _binpack_positions, _expand, _pivot_mds
from .model import GuessError, Node, elements_of
from .walks import harmonic


def _sub(snap, comp, loc):
    """Just enough of a snapshot (n, csr, degree, pairs) for one component."""
    indptr, ind = snap.csr
    rep, nb = _expand(indptr, ind, comp)
    cnt = np.bincount(rep, minlength=len(comp))
    sub_ptr = np.concatenate([[0], np.cumsum(cnt)])
    a, b = rep, loc[nb]
    keep = a < b
    return SimpleNamespace(n=len(comp), csr=(sub_ptr, b), degree=cnt,
                           pairs=np.stack([a[keep], b[keep]], 1))


def _packed(snap, P):
    """P with the components packed side by side (binPackLayout, no rescaling)."""
    keep, snap.pos = snap.pos, P
    try:
        return _binpack_positions(snap, False)
    finally:
        snap.pos = keep


def _pivot_positions(snap, pivots):
    P = snap.pos.copy()
    loc = np.zeros(snap.n, np.intp)
    for comp in snap.components:
        comp = np.array(comp, np.intp)
        loc[comp] = np.arange(len(comp))
        if len(comp) <= 2:
            X = np.array([[0.0, 0.0], [50.0, 0.0]])[:len(comp)]
        else:
            X = _pivot_mds(_sub(snap, comp, loc), None, pivots)
        P[comp] = X - snap.size[comp] / 2
    return _packed(snap, P)


def _long_cycle(snap, comp):
    """A long cycle by depth-first search from the best-connected node: the longest
    closed by a single back edge, preferring one that avoids that start node.
    None if the component is a tree."""
    indptr, ind = snap.csr
    root = comp[int(np.argmax(snap.degree[comp]))]
    depth, parent = {root: 0}, {root: -1}
    best, best_len = None, (0, 0)
    stack = [(root, 0)]
    while stack:
        u, k = stack.pop()
        nbrs = ind[indptr[u]:indptr[u + 1]]
        if k < len(nbrs):
            stack.append((u, k + 1))
            w = int(nbrs[k])
            if w not in depth:
                depth[w], parent[w] = depth[u] + 1, u
                stack.append((w, 0))
            elif depth[w] < depth[u] - 1:           # back edge to an ancestor
                score = (w != root, depth[u] - depth[w] + 1)
                if score > best_len:
                    best_len, best = score, (u, w)
    if best is None:
        return None
    u, w = best
    cyc = [u]
    while cyc[-1] != w:
        cyc.append(parent[cyc[-1]])
    return cyc


def _planar_face(snap, comp):
    """The largest face of a planar embedding of the component, as a node cycle (None if
    the component isn't planar): pinning a face, not any cycle, is what keeps Tutte's
    drawing free of crossings."""
    import networkx as nx
    members = set(comp)
    G = nx.Graph()
    G.add_edges_from((int(a), int(b)) for a, b in snap.pairs if a in members and b in members and a != b)
    if G.number_of_nodes() < 3:
        return None
    planar, emb = nx.check_planarity(G)
    if not planar:
        return None
    seen, best = set(), None
    for u, v in emb.edges():
        if (u, v) in seen:
            continue
        face = emb.traverse_face(u, v, mark_half_edges=seen)
        if len(face) >= 3 and len(set(face)) == len(face) and (best is None or len(face) > len(best)):
            best = face
    return best


def _tutte_positions(snap, outer):
    P = snap.pos.copy()
    fixed = {}
    trees = 0
    comps = snap.components
    for comp in comps:
        members = set(comp)
        cyc = [i for i in outer if i in members] if outer else []
        if len(cyc) < 3:
            cyc = _planar_face(snap, comp) or _long_cycle(snap, comp)
        if cyc is None:
            trees += 1
            continue
        r = 40.0 * np.sqrt(len(comp))
        t = 2 * np.pi * np.arange(len(cyc)) / len(cyc)
        for i, a in zip(cyc, t):
            fixed[i] = (r * np.cos(a), r * np.sin(a))
    if fixed:
        p = snap.pairs
        I, J = np.concatenate([p[:, 0], p[:, 1]]), np.concatenate([p[:, 1], p[:, 0]])
        W = np.ones(len(I))
        C = np.stack([harmonic(snap.n, I, J, W, {i: xy[k] for i, xy in fixed.items()})
                      for k in (0, 1)], 1)
        ok = np.isfinite(C).all(1)
        P[ok] = C[ok] - snap.size[ok] / 2
    if trees:
        print(f"tutteLayout: {trees} component(s) without a cycle left as they were")
    return _packed(snap, P) if len(comps) > 1 else P


def _polyomino_positions(snap, spacing):
    P = snap.pos.copy()
    comps = snap.components
    if len(comps) <= 1:
        return P
    sz = snap.size
    cid = np.empty(snap.n, np.intp)
    for c, comp in enumerate(comps):
        cid[comp] = c
    lo = np.array([P[c].min(0) for c in comps])
    hi = np.array([(P[c] + sz[c]).max(0) for c in comps])
    ext = hi - lo + spacing
    # cells about a node (with its gap) wide, but never more than ~100 across the
    # biggest component, so the grid stays small
    h = max(float(np.median(sz.max(1))) + spacing, ext.max() / 100, 1e-9)
    # node boxes grown by spacing/2 on every side: components whose cells never
    # overlap are at least spacing apart
    a = np.floor((P - spacing / 2) / h).astype(np.intp)
    b = np.floor((P + sz + spacing / 2) / h).astype(np.intp)
    cnt = b - a + 1
    tot = cnt[:, 0] * cnt[:, 1]
    rep = np.repeat(np.arange(snap.n), tot)
    k = np.arange(tot.sum()) - np.repeat(np.cumsum(tot) - tot, tot)
    cx = a[rep, 0] + k % cnt[rep, 0]
    cy = a[rep, 1] + k // cnt[rep, 0]
    owner = cid[rep]
    # edges: sample every half cell between the endpoints' centers
    s, d = snap.src, snap.dst
    if len(s):
        A, B = P[s] + sz[s] / 2, P[d] + sz[d] / 2
        ns = np.ceil(np.hypot(*(B - A).T) / (h / 2)).astype(np.intp) + 1
        e = np.repeat(np.arange(len(s)), ns)
        f = (np.arange(ns.sum()) - np.repeat(np.cumsum(ns) - ns, ns)) / np.maximum(ns - 1, 1)[e]
        Q = np.floor((A[e] + (B[e] - A[e]) * f[:, None]) / h).astype(np.intp)
        cx, cy, owner = np.concatenate([cx, Q[:, 0]]), np.concatenate([cy, Q[:, 1]]), np.concatenate([owner, cid[s[e]]])
    order = np.lexsort((cy, cx, owner))
    cx, cy, owner = cx[order], cy[order], owner[order]
    first = np.ones(len(cx), bool)
    first[1:] = (owner[1:] != owner[:-1]) | (cx[1:] != cx[:-1]) | (cy[1:] != cy[:-1])
    cx, cy, owner = cx[first], cy[first], owner[first]
    starts = np.searchsorted(owner, np.arange(len(comps) + 1))
    polys = []
    for c in range(len(comps)):
        X = np.stack([cx[starts[c]:starts[c + 1]], cy[starts[c]:starts[c + 1]]], 1)
        mid = (X.min(0) + X.max(0)) // 2
        polys.append((X - mid, mid))
    M = 64
    occ = np.zeros((2 * M + 1, 2 * M + 1), bool)
    # shortcut: each placement scans a square of the grid, ~1 s for 3000 compact components but
    # ~25 s when long edges (e.g. after randomLayout) make sparse polyominoes; lay components out first
    last = 2
    for c in sorted(range(len(comps)), key=lambda c: -len(polys[c][0])):
        X, mid = polys[c]
        reach = int(np.abs(X).max())
        # search the square out to where the last one went (it holds every nearer spot), wider if it is full
        R, done = last + reach, -1
        X = X[np.random.default_rng(0).permutation(len(X))]
        while True:
            while R + reach >= M:                       # grow the grid around the origin
                occ = np.pad(occ, M)
                M *= 2
            ax, ay = X[0] + M
            cand = np.argwhere(~occ[ax - R:ax + R + 1, ay - R:ay + R + 1]) - R + M
            cand = cand[np.abs(cand - M).max(1) > done]           # the inner square failed already
            for dx, dy in X[1:8]:                       # a few scattered cells rule out most misfits
                cand = cand[~occ[cand[:, 0] + dx, cand[:, 1] + dy]]
            cand = cand[np.argsort(np.abs(cand - M).max(1) * 4 * M * M + ((cand - M) ** 2).sum(1))]
            ok = None
            for i in range(0, len(cand), 64):           # the rest: in spiral order (ring, then nearest)
                C = cand[i:i + 64]
                ok = ~occ[C[:, None, 0] + X[None, :, 0], C[:, None, 1] + X[None, :, 1]].any(1)
                if ok.any():
                    break
            if ok is not None and ok.any():
                t = C[int(np.argmax(ok))] - M
                break
            R, done = R * 2, R
        occ[X[:, 0] + t[0] + M, X[:, 1] + t[1] + M] = True
        last = int(np.abs(t).max()) + 1
        P[comps[c]] += (t - mid) * h
    return P


def _node_set(graph, session, nodes):
    if nodes is None:
        part = [x for x in (session.ns.get("sel") or []) if isinstance(x, Node)]
        part = part or graph._nodes_list()
    else:
        part = [x for x in elements_of(nodes) if isinstance(x, Node)]
        if not part:
            raise GuessError("no nodes given")
    return part


_SIDES = {"left": (0, 0.0, min), "right": (0, 1.0, max), "center": (0, 0.5, None),
          "top": (1, 0.0, min), "bottom": (1, 1.0, max), "middle": (1, 0.5, None)}


def install(session):
    lay = session._layouts

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def pivotMDSLayout(pivots=50):
        """Places nodes by PivotMDS (Brandes and Pich 2006): classical scaling of
        the hop distances to a set of well-spread pivot nodes, fast on large
        graphs. Each connected component is laid out on its own and the
        components are packed side by side.

        Arguments:
            pivots  how many pivot nodes to use (default 50, at least 2)"""
        try:
            k = int(pivots)
        except (TypeError, ValueError):
            raise GuessError(f"pivots must be a number, got {pivots!r}") from None
        if k < 2:
            raise GuessError("pivots must be at least 2")
        s = lay.snap()
        lay.apply(s, _pivot_positions(s, k))

    @cmd
    def tutteLayout(outer=None):
        """Draws each connected component as a Tutte barycentric embedding: an
        outer cycle is pinned evenly on a circle and every other node sits at
        the average of its neighbors (planar, 3-connected graphs come out with
        no crossings). Components without a cycle (trees) keep their layout.

        Arguments:
            outer  nodes to pin on the circle, in that order (at least 3).
                   Default: the largest face of a planar embedding when the
                   component is planar, else a long cycle found by depth-first
                   search from the best-connected node"""
        s = lay.snap()
        cyc = None
        if outer is not None:
            cyc = [s.index[x._id] for x in elements_of(outer) if isinstance(x, Node)]
            if len(cyc) < 3:
                raise GuessError("outer needs at least 3 nodes")
        lay.apply(s, _tutte_positions(s, cyc))

    @cmd
    def alignNodes(side="left", nodes=None):
        """Lines up nodes along one side, like the align buttons of a drawing
        program.

        Arguments:
            side   "left" (default), "right" or "center" give them the same x;
                   "top", "bottom" or "middle" the same y. left lines them up on
                   the leftmost left edge (and so on); center and middle use the
                   middle of the nodes' bounding box
            nodes  the nodes to align (default: the selected nodes, or all nodes
                   if none are selected)"""
        if side not in _SIDES:
            raise GuessError(f"side must be one of {', '.join(_SIDES)}, got {side!r}")
        k, f, pick = _SIDES[side]
        part = _node_set(session.graph, session, nodes)
        s = lay.snap()
        idx = np.array([s.index[x._id] for x in part], np.intp)
        edge = s.pos[idx, k] + f * s.size[idx, k]
        if pick is None:
            lo, hi = s.pos[idx, k].min(), (s.pos[idx, k] + s.size[idx, k]).max()
            v = (lo + hi) / 2
        else:
            v = pick(edge)
        P = s.pos.copy()
        P[idx, k] = v - f * s.size[idx, k]
        lay.apply(s, P)

    @cmd
    def distributeNodes(axis="x", nodes=None):
        """Spreads nodes so their centers are evenly spaced between the two
        outermost ones, keeping their order.

        Arguments:
            axis   "x" (default) spreads them horizontally, "y" vertically
            nodes  the nodes to spread (default: the selected nodes, or all nodes
                   if none are selected)"""
        if axis not in ("x", "y"):
            raise GuessError(f"axis must be 'x' or 'y', got {axis!r}")
        k = 0 if axis == "x" else 1
        part = _node_set(session.graph, session, nodes)
        s = lay.snap()
        idx = np.array([s.index[x._id] for x in part], np.intp)
        c = s.pos[idx, k] + s.size[idx, k] / 2
        o = np.argsort(c, kind="stable")
        P = s.pos.copy()
        P[idx[o], k] = np.linspace(c[o[0]], c[o[-1]], len(idx)) - s.size[idx[o], k] / 2
        lay.apply(s, P)

    @cmd
    def polyominoLayout(spacing=None):
        """Packs the connected components tightly around the largest (Freivalds et
        al. 2001): each component's nodes and edges are drawn onto a grid of
        cells and, biggest first, it goes to the place nearest the center where
        its cells meet no others, so small components fill the gaps of larger
        ones. Components keep their own layout and are only moved.

        Arguments:
            spacing  the least gap between components (default: the typical node
                     size)"""
        s = lay.snap()
        if spacing is None:
            gap = float(np.median(s.size.max(1))) if s.n else 0.0
        else:
            try:
                gap = float(spacing)
            except (TypeError, ValueError):
                raise GuessError(f"spacing must be a number, got {spacing!r}") from None
            if not gap >= 0:
                raise GuessError("spacing must be >= 0")
        lay.apply(s, _polyomino_positions(s, gap))
