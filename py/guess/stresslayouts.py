"""Stress-majorization layouts ported from graphlayouts (David Schoch, MIT
license; R/layout_stress.R, R/layout_backbone.R, src/stress.cpp,
src/constrained_stress.cpp, src/reweight.cpp):

- focusLayout(node): rings by graph distance from a node (Brandes & Pich 2011)
- centralityLayout(field): distance from the center by a centrality score (ditto)
- both with group=: each group kept in its own angular sector
- constrainedStressLayout(x= or y=): one axis fixed to a field, the other by stress
- backboneLayout(): the layout of the most embedded edges, which shows hidden
  groups in hairballs (Nocaj, Ortmann & Brandes 2015)
- ricciLayout(): stress on the edge lengths Ricci flow gives (Ni et al. 2019;
  the flow is in netstats), which pulls communities apart
- multilevelLayout(field): one stress-laid plane per level, stacked by
  isometricLayout (graphlayouts' layout_as_multilevel, its separate, fix1 and
  fix2 modes; "all" is a joint 2D stress layout, not its 3D constrained one)

Also the shared stress solver (stress_major), all-pairs hop distances and
classical MDS, used by netHOPs too.

Where this differs from graphlayouts: the radial (centrality) step adds the
radius term once per node, as in Brandes & Pich, where the C++ adds it once per
other node; the backbone's prefix Jaccard uses every top-k prefix, where the
C++ indexing skips each node's top neighbor; disconnected graphs are laid
out whole (unreachable pairs one hop beyond the longest distance) where
graphlayouts refuses them or packs components."""
import math

import numpy as np

from .model import BOOL, DOUBLE, NODE, GuessError

MAX_NODES = 4000       # dense all-pairs distances


# ---- shared building blocks ------------------------------------------------------------
def apsp(n, src, dst):
    """All-pairs hop distances of an undirected graph (inf when unreachable),
    by a breadth-first search from every node at once."""
    A = np.zeros((n, n), dtype=np.float32)
    A[src, dst] = 1
    A[dst, src] = 1
    np.fill_diagonal(A, 0)
    D = np.full((n, n), np.inf)
    np.fill_diagonal(D, 0)
    seen = np.eye(n, dtype=bool)
    frontier = np.eye(n, dtype=np.float32)
    for k in range(1, n):
        nxt = (frontier @ A > 0) & ~seen
        if not nxt.any():
            break
        D[nxt] = k
        seen |= nxt
        frontier = nxt.astype(np.float32)
    return D


def fill_unreachable(D):
    """Unreachable pairs one hop beyond the longest distance (keeps stress finite)."""
    finite = D[np.isfinite(D)]
    return np.where(np.isfinite(D), D, (finite.max() if finite.size else 0) + 1)


def classical(D):
    """Classical MDS (2 dimensions)."""
    k = len(D)
    if k < 3:
        return np.column_stack([np.arange(k, dtype=float), np.zeros(k)])
    J = np.eye(k) - 1.0 / k
    B = -0.5 * J @ (D * D) @ J
    w, V = np.linalg.eigh(B)
    idx = np.argsort(w)[::-1][:2]
    return V[:, idx] * np.sqrt(np.maximum(w[idx], 1e-9))


def inverse_square(D):
    with np.errstate(divide="ignore"):
        W = np.where(D > 0, 1.0 / (D * D), 0.0)
    np.fill_diagonal(W, 0.0)
    return W


def start(D, seed=42):
    """graphlayouts' start: classical MDS plus a little uniform jitter."""
    return classical(D) + np.random.default_rng(seed).uniform(-0.1, 0.1, (len(D), 2))


def _stress(X, W, D):
    diff = X[:, None, :] - X[None, :, :]
    dist = np.hypot(diff[..., 0], diff[..., 1])
    return float(np.triu(W * (dist - D) ** 2, 1).sum()), dist


def _sweep(X, W, D, dist, wsum):
    """One Jacobi stress-majorization step (graphlayouts' stress_major body)."""
    with np.errstate(divide="ignore"):
        inv = np.where(dist > 1e-5, 1.0 / dist, 0.0)          # coincident points are skipped
    Wm = np.where(inv > 0, W, 0.0)
    B = Wm * D * inv
    np.fill_diagonal(B, 0.0)
    return (Wm @ X + B.sum(1)[:, None] * X - B @ X) / wsum[:, None]


def stress_major(X0, W, D, iters=500, tol=1e-4):
    """graphlayouts' stress_major: sweeps until stress improves by tol of itself or less."""
    X = np.array(X0, dtype=float)
    if len(D) < 2:
        return X
    W = W.copy()
    np.fill_diagonal(W, 0.0)
    wsum = W.sum(1)
    wsum[wsum == 0] = 1.0
    old, dist = _stress(X, W, D)
    for _ in range(int(iters)):
        X = _sweep(X, W, D, dist, wsum)
        new, dist = _stress(X, W, D)
        if old <= 0 or (old - new) / old <= tol:
            break
        old = new
    return X


def stress_focus(X0, W, D, Z, tseq, iters=500, tol=1e-4):
    """graphlayouts' stress_focus: (1 - t) * stress + t * stress on the focus
    node's pairs only (Z), t rising through tseq, so the others end on rings at
    their distance from it."""
    X = np.array(X0, dtype=float)
    old, dist = _stress(X, W, D)
    for t in tseq:
        Wt = (1 - t) * W + t * Z
        wsum = Wt.sum(1)
        wsum[wsum == 0] = 1.0
        for _ in range(int(iters)):
            X = _sweep(X, Wt, D, dist, wsum)
            sw, dist = _stress(X, W, D)
            sz, _d = _stress(X, Z, D)
            new = (1 - t) * sw + t * sz
            if old <= 0 or (old - new) / old <= tol:
                break
            old = new
    return X


def stress_radii(X0, W, D, r, tseq):
    """Brandes & Pich's radial step: (1 - t) * stress + t * sum (|x_i| - r_i)^2 / r_i^2,
    one sweep per t."""
    X = np.array(X0, dtype=float)
    wsum = W.sum(1)
    with np.errstate(divide="ignore"):
        rp = np.where(r > 0, 1.0 / (r * r), 0.0)
    for t in tseq:
        diff = X[:, None, :] - X[None, :, :]
        dist = np.hypot(diff[..., 0], diff[..., 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = np.where(dist > 1e-10, 1.0 / dist, 0.0)
            norm = np.hypot(X[:, 0], X[:, 1])
            radial = np.where(norm[:, None] > 1e-10, X * (r / np.maximum(norm, 1e-10))[:, None], 0.0)
        Wm = np.where(inv > 0, W, 0.0)
        B = Wm * D * inv
        np.fill_diagonal(B, 0.0)
        num = (1 - t) * (Wm @ X + B.sum(1)[:, None] * X - B @ X) + t * rp[:, None] * radial
        den = (1 - t) * wsum + t * rp
        den[den == 0] = 1.0
        X = num / den[:, None]
    return X


def constrained_stress_major(X0, dim, W, D, iters=500, tol=1e-4):
    """graphlayouts' constrained_stress_major: axis `dim` stays as given, the other moves."""
    X = np.array(X0, dtype=float)
    wsum = W.sum(1)
    wsum[wsum == 0] = 1.0
    old, dist = _stress(X, W, D)
    for _ in range(int(iters)):
        Xn = _sweep(X, W, D, dist, wsum)
        Xn[:, dim] = X0[:, dim]
        new, dist_n = _stress(Xn, W, D)
        if old <= 0 or (old - new) / old <= tol:
            break
        X, dist, old = Xn, dist_n, new
    return X


def map_to_angle_range(xy, lo, hi):
    """graphlayouts' map_to_angle_range: spread a group's angles over [lo, hi]
    degrees, keeping their order and each node's radius."""
    ang = np.degrees(np.arctan2(xy[:, 1], xy[:, 0]))
    ang = np.where(ang < 0, np.abs(ang) + 180, ang)
    rad = np.hypot(xy[:, 0], xy[:, 1])
    a0, a1 = ang.min(), ang.max()
    ang = np.full(len(ang), (lo + hi) / 2) if a1 - a0 < 1e-12 else lo + (ang - a0) / (a1 - a0) * (hi - lo)
    ang = np.radians(ang)
    return np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])


def group_sectors(xy, groups, shrink):
    """Each group in its own angular sector (focus_group / centrality_group)."""
    out = xy.copy()
    values = sorted(set(groups), key=lambda v: (str(type(v)), v))
    edges = np.linspace(0, 360, len(values) + 1)
    for i, v in enumerate(values):
        idx = np.array([k for k, gv in enumerate(groups) if gv == v])
        if len(idx):
            out[idx] = map_to_angle_range(xy[idx], edges[i] + shrink, edges[i + 1] - shrink)
    return out


# ---- the backbone (Nocaj, Ortmann & Brandes 2015) ------------------------------------------------
def quadrangle_weights(n, pairs):
    """Each edge's 4-cycle (quadrangle) count, normalized by its ends' totals."""
    A = np.zeros((n, n))
    A[pairs[:, 0], pairs[:, 1]] = A[pairs[:, 1], pairs[:, 0]] = 1
    deg = A.sum(1)
    A3 = A @ A @ A
    u, v = pairs[:, 0], pairs[:, 1]
    q = np.maximum(A3[u, v] - deg[u] - deg[v] + 1, 0)       # paths u-a-b-v through two other nodes
    tot = np.zeros(n)
    np.add.at(tot, u, q)
    np.add.at(tot, v, q)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = q / np.sqrt(tot[u] * tot[v])
    return np.where(np.isfinite(w), w, 0.0)


def prefix_jaccard(n, pairs, w):
    """max over k of the Jaccard similarity of the two ends' top-k neighbors (by w)."""
    nbrs = [[] for _ in range(n)]
    for e, (a, b) in enumerate(pairs):
        nbrs[a].append((w[e], b))
        nbrs[b].append((w[e], a))
    ranked = [[x for _w, x in sorted(lst, key=lambda t: (-t[0], t[1]))] for lst in nbrs]
    out = np.zeros(len(pairs))
    for e, (a, b) in enumerate(pairs):
        ra, rb = ranked[a], ranked[b]
        sa, sb = set(), set()
        inter, best = 0, 0.0
        for k in range(max(len(ra), len(rb))):
            if k < len(ra):
                x = ra[k]
                sa.add(x)
                inter += x in sb
            if k < len(rb):
                y = rb[k]
                sb.add(y)
                inter += y in sa
            union = len(sa) + len(sb) - inter
            if union:
                best = max(best, inter / union)
        out[e] = best
    return out


def union_of_max_spanning_trees(n, pairs, w):
    """Every edge that is in some maximum spanning tree (Kruskal by weight classes)."""
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    keep = np.zeros(len(pairs), bool)
    order = np.argsort(-w, kind="stable")
    k = 0
    while k < len(order):
        j = k
        while j < len(order) and w[order[j]] == w[order[k]]:
            j += 1
        cls = order[k:j]
        joins = [e for e in cls if find(pairs[e, 0]) != find(pairs[e, 1])]   # judged at the class's start
        for e in joins:
            keep[e] = True
        for e in joins:
            ra, rb = find(pairs[e, 0]), find(pairs[e, 1])
            if ra != rb:
                parent[rb] = ra
        k = j
    return keep


def backbone(n, pairs, keep=0.2):
    """Which edges (of the simple undirected pairs) are in the backbone."""
    if not len(pairs):
        return np.zeros(0, bool)
    w = prefix_jaccard(n, pairs, quadrangle_weights(n, pairs))
    cut = np.sort(w)[::-1][max(0, math.ceil(len(w) * float(keep)) - 1)]
    return union_of_max_spanning_trees(n, pairs, w) | (w >= cut)


# ---- the commands ------------------------------------------------------------------------------
def install(session):
    from .layouts import _Layouts, _field_arg, _node_arg

    lay = _Layouts(session)
    g = lambda: session.graph       # noqa: E731 - the graph can be replaced

    def distances(s):
        if s.n > MAX_NODES:
            raise GuessError(f"this layout keeps all-pairs distances: up to {MAX_NODES} nodes "
                             "(try sgdLayout or forceAtlas2Layout for larger graphs)")
        keep = s.src != s.dst
        return apsp(s.n, s.src[keep], s.dst[keep])

    def place(s, P):
        lay.run(s, iter([P]))

    def node_values(s, field, what):
        f = _field_arg(g(), field)
        if f.kind != NODE:
            raise GuessError(f"{what} needs a node field")
        vals = [f.get(nd) for nd in s.nodes]
        return f, vals

    def numbers(s, field, what):
        f, vals = node_values(s, field, what)
        try:
            x = np.array([np.nan if v in (None, "") else float(v) for v in vals])
        except (TypeError, ValueError):
            raise GuessError(f"{what}: {f.name} isn't numeric") from None
        if np.isnan(x).all():
            raise GuessError(f"{what}: {f.name} has no values")
        return np.where(np.isnan(x), np.nanmin(x), x)

    def groups_of(s, group):
        return None if group is None else node_values(s, group, "group=")[1]

    def focusLayout(node, group=None, shrink=10, length=50, rings=False):
        """Puts a node in the center and every other node on a ring at its distance
        (in hops) from it, arranging each ring by stress so the whole graph stays
        readable, not just a spanning tree (Brandes & Pich 2011, graphlayouts'
        layout_with_focus). The rings are spread further when needed so every
        ring has room for its nodes. Nodes not connected to the focus stay where
        they are.

        Arguments:
            node    the node at the center
            group   a node field: each group keeps its own angular sector
                    (default: no sectors)
            shrink  degrees of gap between sectors (default 10)
            length  the least pixels per hop (default 50)
            rings   true draws a circle at each distance (the next layout
                    clears them)

        Example: focusLayout(v1, rings=true)"""
        s = lay.snap()
        v = s.index[_node_arg(g(), node)._id]
        D = distances(s)
        comp = np.flatnonzero(np.isfinite(D[v]))
        if len(comp) < 2:
            return
        sub = D[np.ix_(comp, comp)]
        W = inverse_square(sub)
        vi = int(np.flatnonzero(comp == v)[0])
        Z = np.zeros_like(W)
        Z[vi, :] = Z[:, vi] = 1
        Z *= W
        X = stress_focus(start(sub), W, sub, Z, np.linspace(0, 1, 11))
        X -= X[vi]
        grp = groups_of(s, group)
        hops = sub[vi].astype(int)
        if grp is not None:
            labels = [grp[i] for i in comp]
            X = group_sectors(X, labels, float(shrink))
            ngroups = len(set(labels))
            share = max(0.02, (360 / ngroups - 2 * float(shrink)) / 360)     # each group's sector
        else:
            labels, share = [None] * len(comp), 1.0
        # rings far enough apart that the fullest ring (within a sector) has room for its nodes
        size = float(np.max(s.size[comp])) * 1.6
        crowd = {}
        for h, lab in zip(hops.tolist(), labels):
            if h > 0:
                crowd[(h, lab)] = crowd.get((h, lab), 0) + 1
        unit = max([float(length)] + [c * size / (2 * math.pi * h * share) for (h, _l), c in crowd.items()])
        P = s.pos.copy()
        P[comp] = X * unit + s.pos[v]
        place(s, P)
        if rings:
            from .morelayouts import _circle_guides
            cx, cy = s.pos[v] + s.size[v] / 2
            view = session.view
            view.guides = [x for h in range(1, int(hops.max()) + 1) for x in _circle_guides(cx, cy, h * unit, 72)]
            view.guides_note = f"hops from {s.nodes[v]._name}"
            view.changed()

    def centralityLayout(field="degree", group=None, shrink=10, length=50):
        """Puts the node with the highest value of a numeric field in the center
        and every other node at a distance that grows as its value falls, then
        arranges the angles by stress so linked nodes stay near each other
        (Brandes & Pich 2011, graphlayouts' layout_with_centrality). Unlike
        concentricLayout, the radius follows the value exactly instead of a few
        rings.

        Arguments:
            field   the numeric node field (degree, pagerank, betweenness, ...)
            group   a node field: each group keeps its own angular sector
                    (default: no sectors)
            shrink  degrees of gap between sectors (default 10)
            length  pixels per hop, which sets the overall size (default 50)

        Example: centralityLayout(pagerank)"""
        s = lay.snap()
        if s.n < 2:
            return
        cent = numbers(s, field, "centralityLayout")
        D = fill_unreachable(distances(s))
        W = inverse_square(D)
        diam = float(D.max())
        lo, hi = cent.min(), cent.max()
        r = diam / 2 * (1 - (cent - lo) / (hi - lo + 1))
        X = stress_radii(stress_major(start(D), W, D), W, D, r, np.linspace(0, 1, 6))
        X -= X[int(np.argmax(cent))]
        ang = np.arctan2(X[:, 1], X[:, 0])
        frac = (cent - lo) / (hi - lo) if hi > lo else np.zeros(s.n)
        rad = (1 - frac) * max(diam / 2, 1.0)
        X = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
        grp = groups_of(s, group)
        if grp is not None:
            X = group_sectors(X, grp, float(shrink))
        place(s, X * float(length))

    def constrainedStressLayout(x=None, y=None, length=50):
        """Puts every node at its value of a numeric field along one axis and
        arranges the other axis by stress, so it reads as a timeline or a
        ranking and still as a network (graphlayouts'
        layout_with_constrained_stress). The field's range is spread over as many
        hops as the graph is wide. Give one of x or y.

        Arguments:
            x       a numeric node field placed left to right
            y       a numeric node field placed upwards
            length  pixels per hop (default 50)

        Example: constrainedStressLayout(x=year)"""
        if (x is None) == (y is None):
            raise GuessError("constrainedStressLayout needs one of x= or y= (a numeric node field)")
        s = lay.snap()
        if s.n < 2:
            return
        dim = 0 if x is not None else 1
        vals = numbers(s, x if x is not None else y, "constrainedStressLayout")
        D = fill_unreachable(distances(s))
        W = inverse_square(D)
        span = max(float(D.max()), 1.0)
        lo, hi = vals.min(), vals.max()
        coord = (vals - lo) / (hi - lo) * span if hi > lo else np.zeros(s.n)
        X0 = start(D)
        X0[:, dim] = coord if dim == 0 else -coord          # y upwards on screen
        X = constrained_stress_major(X0, dim, W, D)
        place(s, X * float(length))

    def backboneLayout(keep=0.2, length=50):
        """Lays the graph out by its backbone, the edges most embedded in dense
        groups (quadrilateral Simmelian backbone, Nocaj, Ortmann & Brandes 2015;
        graphlayouts' layout_as_backbone): edges are weighted by the quadrangles
        they're in, re-weighted by how much their ends' strongest neighbors
        overlap, and the strongest share plus every maximum spanning tree is laid
        out by stress. Hidden groups in a hairball come apart. Every edge stays
        drawn; the edge field backbone says which ones shaped the layout, e.g.
        (backbone == false).color = '200,200,200,60'.

        Arguments:
            keep    the share of the strongest edges kept (default 0.2)
            length  pixels per hop (default 50)"""
        s = lay.snap()
        if s.n < 2:
            return
        und = {}
        for e, (a, b) in enumerate(zip(s.src.tolist(), s.dst.tolist())):
            if a != b:
                und.setdefault((min(a, b), max(a, b)), []).append(e)
        pairs = np.array(sorted(und), dtype=np.intp).reshape(-1, 2)
        bone = backbone(s.n, pairs, keep)
        gr = g()
        if "backbone" not in gr.edge_schema:
            gr.addEdgeField("backbone", BOOL, False)
        flag = np.zeros(len(s.edges), bool)
        for (key, b) in zip(map(tuple, pairs.tolist()), bone):
            for e in und[key]:
                flag[e] = b
        for e, b in zip(s.edges, flag.tolist()):
            e.backbone = b
        kept = pairs[bone]
        D = fill_unreachable(apsp(s.n, kept[:, 0], kept[:, 1]) if len(kept) else apsp(s.n, [], []))
        place(s, stress_major(start(D), inverse_square(D), D) * float(length))
        session.say(f"backboneLayout: {int(bone.sum())} of {len(pairs)} edges in the backbone (edge field backbone)")

    def ricciLayout(iterations=10, length=50):
        """Lays the graph out by Ricci flow (Ni et al. 2019): each round, every
        edge's length changes by its Ollivier-Ricci curvature (see the ricci
        field), so bridges between groups stretch and edges inside groups shrink;
        then the lengths are laid out by stress. Communities come apart, joined
        by long ties. The final lengths go in the edge field ricciflow (average
        1), e.g. (ricciflow > 2).color = red marks the stretched bridges.
        Direction and weights are ignored; it solves one small transport problem
        per edge per round, so it suits graphs up to a few thousand edges.

        Arguments:
            iterations  how many rounds of flow (default 10)
            length      pixels per unit of length (default 50)"""
        from .netstats import ricci_flow
        s = lay.snap()
        if s.n < 2:
            return
        und = {}
        for e, (a, b) in enumerate(zip(s.src.tolist(), s.dst.tolist())):
            if a != b:
                und.setdefault((min(a, b), max(a, b)), []).append(e)
        pairs = np.array(sorted(und), dtype=np.intp).reshape(-1, 2)
        w, D = ricci_flow(s.n, pairs, iterations)
        gr = g()
        f = gr.addEdgeField("ricciflow", DOUBLE, None)
        for key, v in zip(map(tuple, pairs.tolist()), w.tolist()):
            for e in und[key]:
                f.set(s.edges[e], v)
        D = fill_unreachable(D)
        place(s, stress_major(start(D), inverse_square(D), D) * float(length))
        session.say(f"ricciLayout: {int(iterations)} rounds of Ricci flow; "
                    f"edge lengths {w.min():.2f} to {w.max():.2f} (edge field ricciflow)")

    def multilevelLayout(field, mode="separate", length=50, angle=30):
        """Lays out a multilevel network (people and organisations, say) as
        planes one above the other, one per value of a node field, with the
        ties between levels running between the planes (graphlayouts'
        layout_as_multilevel, then isometricLayout). Each plane is laid out
        by stress.

        Arguments:
            field   the node field giving each node's level
            mode    how the planes are laid out:
                      "separate"  each level by its own ties, each plane then
                                  turned so ties between levels are short
                      "all"       the whole graph at once, so every plane
                                  keeps its place in the joint layout
                      "fix1"      the first level by its own ties, every
                                  other node at the middle of its neighbours
                                  on that level
                      "fix2"      the same with the second level
            length  pixels per hop (default 50)
            angle   the planes' tilt in degrees (see isometricLayout)

        Example: multilevelLayout(lvl, "fix1")"""
        from .morelayouts import _sort_key
        mode = str(mode).lower()
        if mode not in ("separate", "all", "fix1", "fix2"):
            raise GuessError('mode should be "separate", "all", "fix1" or "fix2"')
        s = lay.snap()
        if s.n < 2:
            return
        f, vals = node_values(s, field, "multilevelLayout")
        levels = sorted({_sort_key(v) for v in vals})
        lv = np.array([levels.index(_sort_key(v)) for v in vals])
        if mode == "fix2" and len(levels) < 2:
            raise GuessError(f"multilevelLayout: {f.name} has one level, so there's no second to fix")
        keep = s.src != s.dst
        src, dst = s.src[keep], s.dst[keep]
        P = np.zeros((s.n, 2))
        if mode == "all":
            D = fill_unreachable(distances(s))
            P = stress_major(start(D), inverse_square(D), D)
        own = {"separate": range(len(levels)), "all": [], "fix1": [0], "fix2": [1]}[mode]
        placed = np.zeros(s.n, bool) if mode != "all" else np.ones(s.n, bool)
        for k in own:
            idx = np.flatnonzero(lv == k)
            inside = (lv[src] == k) & (lv[dst] == k)
            local = np.full(s.n, -1)
            local[idx] = np.arange(len(idx))
            D = fill_unreachable(apsp(len(idx), local[src[inside]], local[dst[inside]]))
            X = stress_major(start(D), inverse_square(D), D)
            P[idx] = X - X.mean(0)
            # graphlayouts leaves a level's isolates out, then puts them by their ties to other levels
            tied = np.zeros(s.n, bool)
            tied[src[inside]] = tied[dst[inside]] = True
            placed[idx[tied[idx]]] = True
            if mode == "separate" and k > 0 and inside.any():
                # turn the plane so ties to the levels below are shortest
                cross = (lv[src] < k) & (lv[dst] == k) | (lv[dst] < k) & (lv[src] == k)
                a = np.where(lv[src[cross]] == k, src[cross], dst[cross])
                b = np.where(lv[src[cross]] == k, dst[cross], src[cross])
                if len(a):
                    def spread(t):
                        c, sn = math.cos(t), math.sin(t)
                        Q = P[a] @ np.array([[c, sn], [-sn, c]])
                        return float(((Q - P[b]) ** 2).sum())
                    t = min(np.radians(np.arange(0, 360, 5)), key=spread)
                    c, sn = math.cos(t), math.sin(t)
                    P[idx] = P[idx] @ np.array([[c, sn], [-sn, c]])
        if not placed.all():
            # the rest: the middle of their placed neighbours, else a random spot on the layout's rim
            nb = [[] for _ in range(s.n)]
            for a, b in zip(src.tolist(), dst.tolist()):
                nb[a].append(b)
                nb[b].append(a)
            done = P[placed]
            mid = done.mean(0) if len(done) else np.zeros(2)
            r = float(np.hypot(*(done - mid).T).max()) if len(done) else 1.0
            rng = np.random.default_rng(42)
            for i in np.flatnonzero(~placed):
                near = [j for j in nb[i] if placed[j]]
                t = rng.uniform(0, 2 * math.pi)
                P[i] = P[near].mean(0) if near else mid + max(r, 1.0) * np.array([math.cos(t), math.sin(t)])
        place(s, P * float(length))
        session.ns["isometricLayout"](f, layers=len(levels), angle=angle)

    for f in (focusLayout, centralityLayout, constrainedStressLayout, backboneLayout, ricciLayout, multilevelLayout):
        session.register_command(f.__name__, f)
