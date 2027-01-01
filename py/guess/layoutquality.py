"""Layout quality: readability metrics for the current drawing (layoutStats)
and a search over layouts that keeps the best-scoring one (bestLayout)."""
import contextlib
import copy
import io
import math
import time
from collections import deque

import numpy as np

from .layouts import _Snapshot
from .model import GuessError

# metric -> True when higher is better
METRICS = {"crossings": False, "crossingAngle": True, "overlaps": False, "nodeEdgeOverlaps": False,
           "stress": False, "neighborhoodPreservation": True, "nodeSpreadCV": False, "edgeLength": False,
           "edgeLengthCV": False, "angularResolution": True, "aspectRatio": True, "edgeOrthogonality": True,
           "flow": True, "labelClutter": False, "displacement": False}
# style (orthogonality) or context (how far from the drawing you had): measured, only scored when weighted
UNSCORED = {"edgeOrthogonality", "displacement"}
COUNTS = {"crossings", "overlaps", "nodeEdgeOverlaps", "labelClutter"}
# every layout worth comparing, by family, for Layout → Choose the best layout… (DEFAULT_LAYOUTS ticked)
LAYOUT_FAMILIES = [
    ("Force", ["forceAtlas2Layout()", "forceAtlas2Layout(linLog=true)", "frLayout()", "gemLayout()", "springLayout()",
               "physicsLayout()", "fcoseLayout()", "colaLayout()", "dhLayout()", "fdpLayout()", "isomLayout()",
               "bigAngleLayout()"]),
    ("Stress and embeddings", ["kkLayout()", "sgdLayout()", "neatoLayout()", "mdsLayout()", "pivotMDSLayout()",
                               "spectralLayout()", "umapLayout()", "ricciLayout()", "backboneLayout()"]),
    ("Large graphs", ["forceAtlasGLayout()", "openOrdLayout()", "drlLayout()", "lglLayout()", "sfdpLayout()"]),
    ("Circles and structure", ["circleLayout()", "circoLayout()", "lombardiLayout()", "tutteLayout()",
                               "motifLayout()", "hairballLayout()", "randomLayout()"]),
    ("Layers and trees", ["sugiyamaLayout()", "dotLayout()", "elkLayout()", "dagLayout()", "treeLayout()",
                          "bubbleTreeLayout()"]),
]
# one per family, each quick: picked by rank over twelve graphs of 15 to 2,000 nodes (bench-graphs/run_small.py,
# 2026-12-30): forceAtlasG ranked first (mean 2.6 of 9), frLayout 6.1
DEFAULT_LAYOUTS = ["forceAtlasGLayout()", "forceAtlas2Layout(linLog=true)", "kkLayout()", "lglLayout()", "motifLayout()"]
# bigger graphs, by mean rank over eight graphs of 5k to 53k nodes (bench-graphs/, 2026-12-30): kk and motif
# need all distances and fCoSE stalls on pieces of a few thousand nodes; ForceAtlas2 passed 10 minutes at 53k;
# DrL lost to OpenOrd on every graph
MID_LAYOUTS = ["forceAtlasGLayout()", "frLayout()", "openOrdLayout()", "openOrdLayout(multilevel=true)",
               "forceAtlas2Layout(linLog=true)"]
LARGE_LAYOUTS = MID_LAYOUTS[:4]
MID_NODES, LARGE_NODES = 2000, 20000


def default_layouts(gr):
    """What bestLayout() tries when no layouts are named: depends on the graph's size."""
    n = len(gr.nodes)
    return DEFAULT_LAYOUTS if n <= MID_NODES else MID_LAYOUTS if n <= LARGE_NODES else LARGE_LAYOUTS
STRESS_SOURCES = 100   # BFS sources sampled for stress on big graphs
# fields no layout reads: changing them keeps bestLayout's cached runs
_STYLE_ONLY = {"x", "y", "color", "strokecolor", "strokewidth", "labelcolor", "style", "image",
               "linestyle", "arrowhead"}
CACHE_SIZE = 256        # layout runs bestLayout remembers per session
CACHE_BYTES = 64 << 20  # and at most this much of positions (a browser tab has little memory)


def _data_key(graph):
    """A digest of everything a layout could read except positions: the nodes and edges,
    their sizes, flags and data fields (not colors and line styles)."""
    import hashlib
    h = hashlib.sha1()
    for group in (graph._nodes_list(), graph._edges_list()):
        for x in group:
            ends = (x._n1._id, x._n2._id, x._directed) if hasattr(x, "_n1") else ()
            vals = sorted(((k, v) for k, v in x._vals.items() if k not in _STYLE_ONLY), key=lambda kv: kv[0])
            h.update(repr((x._id, ends, vals)).encode())
        h.update(b"|")
    return h.hexdigest()


def _drawing(graph):
    """Centres and sizes of the visible nodes, the visible edges as index pairs (no
    self-loops, no repeats), and the directed ones as (source, target)."""
    nodes = [n for n in graph.nodes if n.visible]
    idx = {n._id: i for i, n in enumerate(nodes)}
    c = np.array([[n.x + n.width / 2, n.y + n.height / 2] for n in nodes], float).reshape(-1, 2)
    r = np.array([max(n.width, n.height) / 2 for n in nodes], float)
    pairs = {(min(a, b), max(a, b)) for e in graph.edges
             if e.visible and (a := idx.get(e.node1._id)) is not None
             and (b := idx.get(e.node2._id)) is not None and a != b}
    arrows = [(idx[e.node1._id], idx[e.node2._id]) for e in graph.edges
              if e._directed and e.visible and e.node1._id in idx and e.node2._id in idx and e.node1 is not e.node2]
    return c, r, np.array(sorted(pairs), np.intp).reshape(-1, 2), np.array(arrows, np.intp).reshape(-1, 2)


def _node_edge_overlaps(c, r, E):
    """(node, edge) pairs where the edge passes through a node that isn't one of its ends."""
    if not len(E):
        return 0
    scale = 1.0
    if len(E) > CROSS_EXACT:                     # every node against every edge is n * m: a sample of edges, scaled up
        scale = len(E) / CROSS_SAMPLE
        E = E[np.random.default_rng(0).choice(len(E), CROSS_SAMPLE, replace=False)]
    a, b = c[E[:, 0]], c[E[:, 1]]
    # only a node whose box meets the edge's box can touch it: join the x ranges, then check y
    nlo, nhi = c[:, 0] - r, c[:, 0] + r
    elo, ehi = np.minimum(a[:, 0], b[:, 0]), np.maximum(a[:, 0], b[:, 0])
    count = 0
    for V, W in _interval_pairs(nlo, nhi, elo, ehi):      # V nodes, W edges
        ylo, yhi = np.minimum(a[W, 1], b[W, 1]), np.maximum(a[W, 1], b[W, 1])
        ok = (c[V, 1] + r[V] >= ylo) & (c[V, 1] - r[V] <= yhi) & (E[W, 0] != V) & (E[W, 1] != V)
        V, W = V[ok], W[ok]
        ab = b[W] - a[W]
        L2 = np.maximum((ab ** 2).sum(1), 1e-12)
        p = c[V]
        t = np.clip(((p - a[W]) * ab).sum(1) / L2, 0, 1)
        d = np.hypot(*(a[W] + t[:, None] * ab - p).T)
        count += int((d < r[V] * 0.999).sum())
    return round(count * scale)


def _interval_pairs(alo, ahi, blo, bhi, chunk=4_000_000):
    """(i, j) index arrays, in chunks, of every interval i of a meeting interval j of b (closed
    ends): the pairs where b's starts within a's, then those where a's starts inside b's."""
    for (xlo, xhi, ylo), swap in (((alo, ahi, blo), False), ((blo, bhi, alo), True)):
        o = np.argsort(ylo, kind="stable")
        ys = ylo[o]
        lo = np.searchsorted(ys, xlo, "left" if not swap else "right")   # ties count once: b's start at a's goes first
        hi = np.searchsorted(ys, xhi, "right")
        cnt = np.maximum(hi - lo, 0)
        ends = np.cumsum(cnt)
        start = 0
        while start < len(cnt):
            stop = int(np.searchsorted(ends, (ends[start] - cnt[start]) + chunk, "right"))
            stop = min(max(stop, start + 1), len(cnt))
            c_ = cnt[start:stop]
            X = np.repeat(np.arange(start, stop), c_)
            Y = o[np.arange(len(X)) - np.repeat(np.cumsum(c_) - c_, c_) + np.repeat(lo[start:stop], c_)]
            yield (Y, X) if swap else (X, Y)
            start = stop


def _nearest(c):
    """Each node's distance to its nearest other node."""
    out = np.empty(len(c))
    for s in range(0, len(c), 512):
        d = np.hypot(*(c[s:s + 512, None, :] - c[None, :, :]).transpose(2, 0, 1))
        d[np.arange(len(d)), np.arange(s, s + len(d))] = np.inf
        out[s:s + 512] = d.min(1)
    return out


def _flow(c, A):
    """Share of directed edges pointing the most common way (down, up, left or right)."""
    d = c[A[:, 1]] - c[A[:, 0]]
    horiz = np.abs(d[:, 0]) > np.abs(d[:, 1])
    shares = [((~horiz) & (d[:, 1] > 0)).mean(), ((~horiz) & (d[:, 1] < 0)).mean(),
              (horiz & (d[:, 0] > 0)).mean(), (horiz & (d[:, 0] < 0)).mean()]
    return float(max(shares))


def _overlaps(c, r):
    # shortcut: O(n^2) in row chunks; a grid would scale past ~20k nodes
    count, cols = 0, np.arange(len(c))
    for s in range(0, len(c), 512):
        rows = cols[s:s + 512]
        d = np.hypot(*(c[rows, None, :] - c[None, :, :]).transpose(2, 0, 1))
        hit = (d < (r[rows, None] + r[None, :]) * 0.999) & (cols[None, :] > rows[:, None])
        count += int(hit.sum())
    return count


def _stress(c, E, n):
    """Normalized stress against hop distances, at the best uniform scale (0 = distances exact)."""
    adj = [[] for _ in range(n)]
    for a, b in E.tolist():
        adj[a].append(b)
        adj[b].append(a)
    sources = range(n) if n <= STRESS_SOURCES else np.random.default_rng(0).choice(n, STRESS_SOURCES, replace=False)
    D, d = [], []
    for s in sources:
        dist = {s: 0}
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        t = np.array([v for v in dist if v != s], np.intp)
        if len(t):
            D.append(np.array([dist[v] for v in t.tolist()], float))
            d.append(np.hypot(*(c[t] - c[s]).T))
    if not D:
        return 0.0
    D, d = np.concatenate(D), np.concatenate(d)
    w = 1 / D ** 2
    a = (w * D * d).sum() / max((w * d * d).sum(), 1e-12)    # scale that best matches the hop distances
    return float((w * (a * d - D) ** 2).sum() / len(D))


def _angular(c, E, n):
    """Mean over nodes with 2+ edges of (smallest angle between its edges) / (360/degree): 1 is evenly spread."""
    ang = [[] for _ in range(n)]
    for a, b in E.tolist():
        dx, dy = c[b] - c[a]
        ang[a].append(math.atan2(dy, dx))
        ang[b].append(math.atan2(-dy, -dx))
    vals = []
    for t in ang:
        if len(t) >= 2:
            t = np.sort(t)
            gaps = np.diff(np.append(t, t[0] + 2 * math.pi))
            vals.append(gaps.min() / (2 * math.pi / len(t)))
    return float(np.mean(vals)) if vals else 1.0


CROSS_EXACT = 20_000   # edges up to which every crossing is found; above, a sample estimates them
CROSS_SAMPLE = 5_000


def _sampled_crossings(c, E):
    """(estimated crossings, mean crossing angle) from the crossings among CROSS_SAMPLE edges
    drawn straight, scaled up to all pairs: counting them all is quadratic (ca-AstroPh's 198k
    edges have about 10^8 crossings)."""
    m = len(E)
    S = np.random.default_rng(0).choice(m, CROSS_SAMPLE, replace=False)
    a, b = E[S, 0], E[S, 1]
    p, q = c[a], c[b]
    d = q - p

    def side(i, x):                              # which side of segment i the points x are on
        v = d[i, 0] * (x[:, 1] - p[i, 1]) - d[i, 1] * (x[:, 0] - p[i, 0])
        return np.sign(np.where(np.abs(v) < 1e-9, 0, v))
    hits, angles = 0, []
    for i in range(len(S) - 1):
        j = np.arange(i + 1, len(S))
        j = j[(a[j] != a[i]) & (a[j] != b[i]) & (b[j] != a[i]) & (b[j] != b[i])]
        x = j[(side(i, p[j]) * side(i, q[j]) < 0)]
        if not len(x):
            continue
        u = d[x]
        s1 = d[x, 0] * (p[i, 1] - p[x, 1]) - d[x, 1] * (p[i, 0] - p[x, 0])
        s2 = d[x, 0] * (q[i, 1] - p[x, 1]) - d[x, 1] * (q[i, 0] - p[x, 0])
        x, u = x[s1 * s2 < 0], u[s1 * s2 < 0]
        hits += len(x)
        t = np.degrees(np.arctan2(np.abs(d[i, 0] * u[:, 1] - d[i, 1] * u[:, 0]), u @ d[i]))
        angles.append(np.minimum(t, 180 - t))
    est = round(hits * (m * (m - 1)) / (len(S) * (len(S) - 1)))
    return est, float(np.concatenate(angles).mean()) if angles else 90.0


def _crossing_angle(pairs):
    """Mean acute angle (degrees) at which crossing edges meet; 90 when nothing crosses."""
    at = {}                                    # each edge once
    ij = np.array([(at.setdefault(e, len(at)), at.setdefault(f, len(at))) for e, f in pairs], np.intp).reshape(-1, 2)
    return _crossing_angle_of(list(at), ij[:, 0], ij[:, 1])


def _crossing_angle_of(edges, I, J):
    """The same from edgeCrossings' edges and the index arrays of the crossing pairs."""
    if not len(I):
        return 90.0
    vec = np.array([(e.node2.x - e.node1.x, e.node2.y - e.node1.y) for e in edges], float)
    U, V = vec[I], vec[J]
    t = np.degrees(np.arctan2(np.abs(U[:, 0] * V[:, 1] - U[:, 1] * V[:, 0]), (U * V).sum(1)))
    return float(np.minimum(t, 180 - t).mean())


def _neighborhood(c, E, n):
    """Mean Jaccard similarity of each node's graph neighbors and its k nearest nodes on
    screen (k = its degree): 1 when every node's neighbors are the nodes drawn closest to it."""
    adj = [set() for _ in range(n)]
    for a, b in E.tolist():
        adj[a].add(b)
        adj[b].add(a)
    vals = []
    for s in range(0, n, 512):
        d = np.hypot(*(c[s:s + 512, None, :] - c[None, :, :]).transpose(2, 0, 1))
        d[np.arange(len(d)), np.arange(s, s + len(d))] = np.inf
        for i, row in enumerate(d):
            nb = adj[s + i]
            k = len(nb)
            if k and k < n - 1:
                near = set(np.argpartition(row, k - 1)[:k].tolist())
                vals.append(len(nb & near) / len(nb | near))
    return float(np.mean(vals)) if vals else 1.0


def _displacement(start, P):
    """How far nodes moved from start, after the best shift, scale and rotation (Procrustes),
    as a share of the start drawing's diagonal: 0 when the shape is the same."""
    A, B = start - start.mean(0), P - P.mean(0)
    na, nb = np.linalg.norm(A), np.linalg.norm(B)
    if na == 0 or nb == 0:
        return 0.0
    U, S, Vt = np.linalg.svd(B.T @ A)
    B = B @ (U @ Vt) * (S.sum() / nb ** 2)
    diag = float(np.hypot(*np.ptp(start, 0))) or 1.0
    return float(np.hypot(*(B - A).T).mean() / diag)


LABEL_SAMPLE = 2000    # labels checked on big graphs (the count is scaled up)
_SIDES = {"right": (1, 0, 0, .5), "left": (0, 0, 1, .5), "above": (.5, -1, .5, 1), "below": (.5, 1, .5, 0),
          "above-right": (1, -1, 0, 1), "below-right": (1, 1, 0, 0), "above-left": (0, -1, 1, 1), "below-left": (0, 1, 1, 0)}


def _label_boxes(n, x, y, side):
    """The label box of node n (top-left at x, y) at labelpos `side`, as in the renderer."""
    from .textwidth import text_size
    w, h = text_size(n.label, n.labelsize or 1.0)
    fx, fy, ax, ay = _SIDES[side]
    gap = 2 if side in ("right", "left", "above", "below") else 0
    px = x + fx * n.width + (gap if fx == 1 else -gap if fx == 0 else 0)
    py = y + (n.height / 2 if fy == 0 else n.height + gap if fy == 1 else -gap)
    return [px - ax * w, py - ay * h, px + (1 - ax) * w, py + (1 - ay) * h]


def _seg_hits(B, S):
    """(boxes x segments) bool: segment S[j] = x0, y0, x1, y1 crosses box B[i] (Liang-Barsky)."""
    x0, y0, x1, y1 = (S[:, k][None, :] for k in range(4))
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = np.zeros((len(B), len(S))), np.ones((len(B), len(S)))
    ok = np.ones((len(B), len(S)), bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        for p, q in ((-dx, x0 - B[:, 0:1]), (dx, B[:, 2:3] - x0), (-dy, y0 - B[:, 1:2]), (dy, B[:, 3:4] - y0)):
            p = np.broadcast_to(p, t0.shape)
            t = q / p
            ok &= (p != 0) | (q >= 0)
            t0 = np.where(p < 0, np.maximum(t0, t), t0)
            t1 = np.where(p > 0, np.minimum(t1, t), t1)
    return ok & (t0 <= t1)


def _label_clutter(graph, scale=1.0):
    """Visible node labels that sit on another node, an edge (their own too) or another
    label, with positions scaled by `scale` about the middle (labels keep their size).
    labelpos "outside" takes the clearest of the four sides; labels inside nodes are
    skipped. None when no label is showing."""
    nodes = [n for n in graph.nodes if n.visible]
    if not nodes:
        return None
    idx = {n._id: i for i, n in enumerate(nodes)}
    xy = np.array([[n.x, n.y] for n in nodes], float)
    wh = np.array([[n.width, n.height] for n in nodes], float)
    mid = (xy + wh / 2).mean(0)
    xy = mid + (xy + wh / 2 - mid) * scale - wh / 2
    R = np.hstack([xy, xy + wh])
    C = xy + wh / 2
    E = np.array([(idx[e.node1._id], idx[e.node2._id]) for e in graph.edges if e.visible
                  and e.node1._id in idx and e.node2._id in idx and e.node1 is not e.node2], np.intp).reshape(-1, 2)
    S = np.hstack([C[E[:, 0]], C[E[:, 1]]]) if len(E) else np.zeros((0, 4))
    lab = [i for i, n in enumerate(nodes) if n.labelvisible and n.label and not 4 <= (n.style or 0) <= 6
           and (n.labelpos or "right") != "inside"]
    if not lab:
        return None
    rng = np.random.default_rng(0)
    check = sorted(rng.choice(lab, LABEL_SAMPLE, replace=False).tolist()) if len(lab) > LABEL_SAMPLE else lab

    def hits(i, sides):
        """for each side, does node i's label there cover a node or an edge; and the boxes"""
        b = np.array([_label_boxes(nodes[i], *xy[i], s) for s in sides]) + [.5, .5, -.5, -.5]   # grazing isn't covering
        on_node = ((b[:, None, 0] < R[None, :, 2]) & (R[None, :, 0] < b[:, None, 2]) &
                   (b[:, None, 1] < R[None, :, 3]) & (R[None, :, 1] < b[:, None, 3]))
        on_node[:, i] = False
        bad = on_node.any(1)
        if len(S):
            bad |= _seg_hits(b, S).any(1)
        return bad, b

    box, bad = {}, {}
    for i in lab:
        pos = nodes[i].labelpos or "right"
        sides = ["right", "left", "above", "below"] if pos == "outside" else [pos if pos in _SIDES else "right"]
        if i in check or pos == "outside":
            h, b = hits(i, sides)
            k = int(np.argmin(h))                     # the first clear side, else the first
            box[i], bad[i] = b[k], bool(h[k])
        else:
            box[i] = np.array(_label_boxes(nodes[i], *xy[i], sides[0])) + [.5, .5, -.5, -.5]
    L = np.array([box[i] for i in lab])
    pos_of = {i: k for k, i in enumerate(lab)}
    count = 0
    for i in check:
        b = box[i]
        clash = (b[0] < L[:, 2]) & (L[:, 0] < b[2]) & (b[1] < L[:, 3]) & (L[:, 1] < b[3])
        clash[pos_of[i]] = False
        count += bad[i] or bool(clash.any())
    return round(count * len(lab) / len(check))


def layout_stats(session, label_scale=1.0):
    c, r, E, A = _drawing(session.graph)
    n = len(c)
    vec = c[E[:, 1]] - c[E[:, 0]]
    lengths = np.hypot(*vec.T) if len(E) else np.zeros(0)
    span = np.ptp(c, 0) if n else np.zeros(2)
    diag = float(np.hypot(*span)) or 1.0
    near = _nearest(c) if n > 1 else np.zeros(0)

    def cv(x):
        return round(float(x.std() / x.mean()), 4) if len(x) and x.mean() > 0 else 0.0
    # each edge's angle away from the nearest axis, 0-45 degrees
    dev = np.abs((np.degrees(np.arctan2(vec[:, 1], vec[:, 0])) + 45) % 90 - 45) if len(E) else np.zeros(0)
    if len(E) > CROSS_EXACT:
        crossings, angle = _sampled_crossings(c, E)
    else:
        edges, I, J = session.crossing_index()
        crossings, angle = len(I), _crossing_angle_of(edges, I, J)
    out = {
        "crossings": crossings,
        "crossingAngle": round(angle, 2),
        "overlaps": _overlaps(c, r) if n else 0,
        "nodeEdgeOverlaps": _node_edge_overlaps(c, r, E) if n else 0,
        "stress": round(_stress(c, E, n), 4) if n else 0.0,
        "neighborhoodPreservation": round(_neighborhood(c, E, n), 4) if n else 1.0,
        "nodeSpreadCV": cv(near),
        "edgeLength": round(float(lengths.mean()) / diag, 4) if len(lengths) else 0.0,
        "edgeLengthCV": cv(lengths),
        "angularResolution": round(_angular(c, E, n), 4),
        "aspectRatio": round(float(span.min() / span.max()), 4) if n and span.max() > 0 else 1.0,
        "edgeOrthogonality": round(float(1 - dev.mean() / 45), 4) if len(E) else 1.0,
    }
    if len(A):
        out["flow"] = round(_flow(c, A), 4)
    clutter = _label_clutter(session.graph, label_scale)
    if clutter is not None:
        out["labelClutter"] = clutter
    return out


def score(rows, weights):
    """Give each row a 0-1 'score' (1 = best on every weighted metric), min-max across the rows."""
    from .best import rank
    rank(rows, weights, METRICS, COUNTS)


def install(session):
    def layoutStats():
        """layoutStats() measures how readable the current drawing is (visible
        nodes and edges; edges as straight lines between node centers, except
        crossings, which follow edges as drawn: curved or routed through bends):
          crossings          pairs of edges that cross (lower is better)
          crossingAngle      mean angle at which edges cross, in degrees; 70-90 reads
                             well (higher)
          overlaps           pairs of nodes that overlap (lower)
          nodeEdgeOverlaps   edges passing through a node that isn't one of their ends (lower)
          stress             how far distances on screen are from the number of
                             hops between nodes, at the best scale (lower)
          neighborhoodPreservation  how many of each node's neighbors are the
                             nodes drawn nearest to it, 0-1 (higher)
          nodeSpreadCV       how unevenly nodes are spread: the spread of each node's
                             distance to its nearest neighbor, std / mean (lower)
          edgeLength         mean edge length as a share of the drawing's diagonal (lower)
          edgeLengthCV       spread of edge lengths: standard deviation / mean (lower)
          angularResolution  how evenly each node's edges spread around it, 0-1 (higher)
          aspectRatio        the drawing's short side / long side, 0-1 (higher)
          edgeOrthogonality  how close edges are to horizontal or vertical, 0-1 (higher;
                             not scored by bestLayout unless weighted)
          flow               share of directed edges pointing the same way: down, up,
                             left or right (higher; only when there are directed edges)
          labelClutter       visible node labels sitting on another node, an edge or
                             another label, so hard to read (lower; only when labels
                             show; "outside" labels take their clearest side)
        bestLayout() uses these to compare layouts, and adds displacement (how
        much each layout changed the shape you started from) and time."""
        return layout_stats(session)

    def bestLayout(layouts=None, weights=None, apply=True, tries=1, gallery=False, cache=True):
        """Tries several layouts from the current positions, measures each with
        layoutStats(), and keeps the best one, returning a table of every
        layout's statistics and score (1 = best on every measure, 0 = worst).
        Every layout tried is kept as a saved state named after it, so
        morph(kkLayout) (or clicking its name in the table) goes back to
        it. The whole search is one undo step.

        Arguments:
            layouts  a list of layouts to try: commands, e.g. [kkLayout,
                     frLayout, lglLayout], or calls with options in quotes,
                     e.g. "forceAtlas2Layout(linLog=true)", "circleLayout(dept)"
                     (the two can be mixed); default: up to 2,000 nodes, one
                     quick layout from each family: forceAtlasGLayout (spring),
                     forceAtlas2Layout(linLog=true) (energy), kkLayout (stress), lglLayout
                     (multilevel) and motifLayout (structure first); above
                     that, forceAtlasGLayout, frLayout, openOrdLayout and
                     openOrdLayout(multilevel=true), plus
                     forceAtlas2Layout(linLog=true) up to 20,000 nodes
            weights  how much each measure counts, e.g. {"crossings": 3,
                     "overlaps": 0} (the others keep their defaults: 1, and 0
                     for edgeOrthogonality), or a measure's name to rank by
                     that alone, e.g. "stress"
            apply    false only compares: the graph stays as it was
            tries    runs each layout that many times, the first from the
                     current positions and the others from random ones, and
                     keeps its best run
            gallery  true opens pictures of every layout tried, side by side,
                     best first (stateGallery); click one to go back to it
            cache    false runs everything again instead of reusing
                     remembered runs (for a layout with seed=None, say)

        When labels are showing, labelClutter (labels sitting on a node,
        edge or another label) is scored too, with every layout scaled to
        the size of the drawing you started from, so spreading nodes far
        apart doesn't win by shrinking the labels in comparison.
        Columns: time (seconds) and displacement (how far the layout moved
        nodes from where they started, after allowing for shifting, scaling
        and turning; give it a weight to prefer layouts that keep your
        drawing's shape) are reported but not scored.
        Each layout is kept as a state named after it, so you can look:
        morph(kkLayout) or loadState(kkLayout) (these restore the
        whole graph as it was during the search).
        Runs are remembered: running the same layout again from the same
        positions, on a graph whose nodes, edges and data haven't changed
        (colors don't count), reuses the result, so changing weights= or
        adding layouts to the list only runs what's new. Running bestLayout
        again on the drawing the last search left starts from where that
        search started, so the layouts are compared from the same place.
        To compare settings, give a grid: bestLayout(paramGrid(bigAngleLayout,
        cosine=[0, 1, 3], sine=[0, 1, 3])); the table gets a column per
        setting.

        Example: bestLayout(weights={"crossings": 3})"""
        cands = default_layouts(session.graph) if layouts is None else [layouts] if isinstance(layouts, str) else list(layouts)
        if not cands:
            raise GuessError("bestLayout needs at least one layout")
        from .best import weights_for
        w = weights_for("bestLayout", weights, METRICS, UNSCORED)
        tries = max(1, int(tries))
        graph = session.graph
        start = here = _Snapshot(graph).pos.copy()
        from .edgepaths import geometry_key
        data = (_data_key(graph), geometry_key(graph, session.view))   # crossings follow curves and bends
        last = getattr(session, "_last_search", None)
        if cache and last and last[0] == id(graph) and last[1] == data and last[2] == start.tobytes():
            start = last[3]                           # still as the last search left it: start where it started
        lo, span = start.min(0), np.ptp(start, 0) + 1
        diag0 = float(np.hypot(*np.ptp(start, 0))) if len(start) else 0.0
        starts = [start] + [lo + np.random.default_rng(t).random(start.shape) * span for t in range(1, tries)]
        rows, positions = [], {}
        # what a layout sets besides positions (circleLayout's ring to drag around, a hive
        # plot's axes): kept per candidate, so the winner's comes back with its positions
        view = session.view

        def extras():
            # and the edges' bends and arcs: a layout that routes edges (chordLayout) or curves them
            # (lombardiLayout) gets them back from the cache, and doesn't leave them on the next candidate
            return (copy.deepcopy(getattr(view, "drag", {})), list(getattr(view, "guides", []) or []),
                    {e: list(p) for e, p in graph.bends.items()}, [e.arc for e in graph.edges])

        def restore(look):
            drag, guides, bends, arcs = look
            view.drag, view.guides = copy.deepcopy(drag), list(guides)
            for e, a in zip(graph.edges, arcs):
                if e.arc != a:
                    e.arc = a
            if bends != graph.bends:
                graph.clear_bends()
                for e, p in bends.items():
                    graph.set_bends(e, p)
        start_extras, looks = extras(), {}
        memo = session.__dict__.setdefault("_layout_cache", {})
        reused = 0
        session.tick = lambda force=False: None       # don't animate the candidates
        session.tick_due = lambda: False
        try:
            for cmd in cands:
                label = cmd if isinstance(cmd, str) else getattr(cmd, "__name__", repr(cmd))
                for t, s0 in enumerate(starts):
                    _Snapshot(graph).write(s0)
                    restore(start_extras)             # each candidate starts from the drawing as it was
                    key = (id(graph), data, label if isinstance(cmd, str) else id(cmd), s0.tobytes())
                    try:
                        hit = memo.get(key) if cache else None
                        if hit is not None:
                            P, look, took = hit
                            _Snapshot(graph).write(P)
                            restore(look)
                            reused += 1
                        else:
                            t0 = time.perf_counter()
                            with contextlib.redirect_stdout(io.StringIO()):   # candidates' own notes would bury the table
                                if isinstance(cmd, str):
                                    eval(cmd if "(" in cmd else cmd + "()", session.ns)  # noqa: S307 - the user's own console code
                                else:
                                    cmd()
                            took = time.perf_counter() - t0
                            P = _Snapshot(graph).pos.copy()
                            memo.pop(key, None)
                            memo[key] = (P, extras(), took)
                            while len(memo) > CACHE_SIZE or (len(memo) > 1 and sum(v[0].nbytes for v in memo.values()) > CACHE_BYTES):
                                memo.pop(next(iter(memo)))   # oldest first
                        positions[label, t] = P
                        looks[label, t] = extras()
                        d = float(np.hypot(*np.ptp(P, 0))) if len(P) else 0.0
                        rows.append({"layout": label, "try": t + 1,
                                     **layout_stats(session, diag0 / d if diag0 > 0 and d > 0 else 1.0),
                                     "displacement": round(_displacement(start, P), 4), "time": round(took, 2)})
                    except Exception as e:  # noqa: BLE001 - one failing layout shouldn't stop the search
                        rows.append({"layout": label, "try": t + 1, "error": str(e).split("\n")[0]})
                        break
        finally:
            del session.tick, session.tick_due
        score(rows, w)
        # each layout's best run
        keep = {}
        for r in rows:
            k = keep.get(r["layout"])
            if k is None or r.get("score", -1) > k.get("score", -1):
                keep[r["layout"]] = r
        rows = list(keep.values())
        if tries > 1:
            score(rows, w)                            # rescore among the runs kept
        for r in rows:
            if tries == 1:
                del r["try"]
            if "score" in r:
                _Snapshot(graph).write(positions[r["layout"], r.get("try", 1) - 1])
                session.ns["saveState"](r["layout"])
        ok = [r for r in rows if "error" not in r]
        best = max(ok, key=lambda r: r["score"], default=None)
        _Snapshot(graph).write(positions[best["layout"], best.get("try", 1) - 1] if apply and best else here)
        restore(looks[best["layout"], best.get("try", 1) - 1] if apply and best else start_extras)
        session._last_search = (id(graph), (_data_key(graph), geometry_key(graph, view)), _Snapshot(graph).pos.tobytes(), start)
        view.changed()
        session.flush()
        if apply and best:
            if session.display_paused:
                session._center_pending = True
            else:
                session.emit({"type": "center", "nodes": [], "edges": []})
        rows.sort(key=lambda r: -r.get("score", -1))
        from .best import param_columns
        rows = param_columns(session, rows, "layout")
        for r in rows:
            if "score" in r:                          # each candidate was saved as a state: clicking morphs to it
                r["_run"] = {"layout": f"morph({r['layout']!r})\ncenter()"}
        if reused:
            print(f"reused {reused} of {len(cands) * tries} runs from earlier searches (same layout, starting positions "
                  "and graph; cache=false runs them again)")
        if any("_run" in r for r in rows):
            print("click a layout's name to see it again (each is saved as a state: morph(name))")
        if gallery and any("score" in r for r in rows):
            session.ns["stateGallery"]([r["layout"] for r in rows if "score" in r],
                                       captions=[f"score {r['score']}" for r in rows if "score" in r],
                                       title="Layouts tried, best first", pictures=True)
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    for fn in (layoutStats, bestLayout):
        session.register_command(fn.__name__, fn)
