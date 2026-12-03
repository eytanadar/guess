"""Layout quality: readability metrics for the current drawing (layoutStats)
and a search over layouts that keeps the best-scoring one (bestLayout)."""
import contextlib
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
           "flow": True, "displacement": False}
# style (orthogonality) or context (how far from the drawing you had): measured, only scored when weighted
UNSCORED = {"edgeOrthogonality", "displacement"}
COUNTS = {"crossings", "overlaps", "nodeEdgeOverlaps"}
DEFAULT_LAYOUTS = ["forceAtlas2Layout()", "frLayout()", "kkLayout()", "gemLayout()",
                   "mdsLayout()", "sgdLayout()", "circleLayout()"]
STRESS_SOURCES = 100   # BFS sources sampled for stress on big graphs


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
    a, b = c[E[:, 0]], c[E[:, 1]]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-12)
    count = 0
    for s in range(0, len(c), 256):
        p = c[s:s + 256, None, :]
        t = np.clip(((p - a) * ab).sum(2) / L2, 0, 1)
        d = np.hypot(*(a + t[..., None] * ab - p).transpose(2, 0, 1))
        ids = np.arange(s, s + len(p))[:, None]
        hit = (d < r[s:s + 256, None] * 0.999) & (E[:, 0] != ids) & (E[:, 1] != ids)
        count += int(hit.sum())
    return count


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
    """Normalised stress against hop distances, at the best uniform scale (0 = distances exact)."""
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


def _crossing_angle(pairs):
    """Mean acute angle (degrees) at which crossing edges meet; 90 when nothing crosses."""
    if not pairs:
        return 90.0
    tot = 0.0
    for e, f in pairs:
        ux, uy = e.node2.x - e.node1.x, e.node2.y - e.node1.y
        vx, vy = f.node2.x - f.node1.x, f.node2.y - f.node1.y
        t = math.degrees(math.atan2(abs(ux * vy - uy * vx), ux * vx + uy * vy))
        tot += min(t, 180 - t)
    return tot / len(pairs)


def _neighborhood(c, E, n):
    """Mean Jaccard similarity of each node's graph neighbours and its k nearest nodes on
    screen (k = its degree): 1 when every node's neighbours are the nodes drawn closest to it."""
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


def layout_stats(session):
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
    pairs = session.ns["edgeCrossings"](pairs=True)
    out = {
        "crossings": len(pairs),
        "crossingAngle": round(_crossing_angle(pairs), 2),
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
    return out


def score(rows, weights):
    """Give each row a 0-1 'score' (1 = best on every weighted metric), min-max across the rows."""
    ok = [r for r in rows if "error" not in r]
    weights = {m: w for m, w in weights.items() if w and ok and all(m in x for x in ok)}
    total = sum(weights.values()) or 1
    for r in ok:
        bad = 0.0
        for m, w in weights.items():
            f = math.log1p if m in COUNTS else float      # counts: 50 vs 500 matters more than 50000 vs 50450
            vals = [f(x[m]) for x in ok]
            lo, hi = min(vals), max(vals)
            if hi > lo:
                frac = (f(r[m]) - lo) / (hi - lo)
                bad += w * (1 - frac if METRICS[m] else frac)
        r["score"] = round(1 - bad / total, 3)


def install(session):
    def layoutStats():
        """layoutStats() measures how readable the current drawing is (visible
        nodes and edges, edges as straight lines between node centres):
          crossings          pairs of edges that cross (lower is better)
          crossingAngle      mean angle at which edges cross, in degrees; 70-90 reads
                             well (higher)
          overlaps           pairs of nodes that overlap (lower)
          nodeEdgeOverlaps   edges passing through a node that isn't one of their ends (lower)
          stress             how far distances on screen are from the number of
                             hops between nodes, at the best scale (lower)
          neighborhoodPreservation  how many of each node's neighbours are the
                             nodes drawn nearest to it, 0-1 (higher)
          nodeSpreadCV       how unevenly nodes are spread: the spread of each node's
                             distance to its nearest neighbour, std / mean (lower)
          edgeLength         mean edge length as a share of the drawing's diagonal (lower)
          edgeLengthCV       spread of edge lengths: standard deviation / mean (lower)
          angularResolution  how evenly each node's edges spread around it, 0-1 (higher)
          aspectRatio        the drawing's short side / long side, 0-1 (higher)
          edgeOrthogonality  how close edges are to horizontal or vertical, 0-1 (higher;
                             not scored by bestLayout unless weighted)
          flow               share of directed edges pointing the same way: down, up,
                             left or right (higher; only when there are directed edges)
        bestLayout() uses these to compare layouts, and adds displacement (how
        much each layout changed the shape you started from) and time."""
        return layout_stats(session)

    def bestLayout(layouts=None, weights=None, apply=True, tries=1):
        """bestLayout() tries several layouts from the current positions, measures
        each with layoutStats(), and keeps the best one, returning a table of
        every layout's statistics and score (1 = best on every measure, 0 =
        worst). By default it tries forceAtlas2Layout, frLayout, kkLayout,
        gemLayout, mdsLayout, sgdLayout and circleLayout.
        layouts= your own list, as commands: bestLayout(["kkLayout()",
        "forceAtlas2Layout(linLog=true)", "circleLayout(dept)"]).
        weights= how much each measure counts (1 by default, 0 for
        edgeOrthogonality):
        weights={"crossings": 3, "overlaps": 0} (the others keep their
        defaults), or a measure's name to
        rank by that alone: weights="stress".
        apply=false only compares: the graph stays as it was. Every layout
        tried is kept as a saved state named after it, so morph("kkLayout()")
        (or clicking its name in the table) goes back to it.
        tries= runs each layout that many times, the first from the current
        positions and the others from random ones, and keeps its best run.
        Columns: time (seconds) and displacement (how far the layout moved
        nodes from where they started, after allowing for shifting, scaling
        and turning; give it a weight to prefer layouts that keep your
        drawing's shape) are reported but not scored.
        Each layout is kept as a state named after it, so you can look:
        morph("kkLayout()") or loadState("kkLayout()") (these restore the
        whole graph as it was during the search).
        The whole search is one undo step."""
        cands = DEFAULT_LAYOUTS if layouts is None else [layouts] if isinstance(layouts, str) else list(layouts)
        if not cands:
            raise GuessError("bestLayout needs at least one layout")
        if isinstance(weights, str):                  # one measure alone
            w = {m: 0 for m in METRICS} | {weights: 1}
        else:                                         # adjustments to the defaults
            w = {m: int(m not in UNSCORED) for m in METRICS} | dict(weights or {})
        bad = set(w) - set(METRICS)
        if bad:
            raise GuessError(f"bestLayout: no measure {', '.join(sorted(bad))} (measures: {', '.join(METRICS)})")
        tries = max(1, int(tries))
        graph = session.graph
        start = _Snapshot(graph).pos.copy()
        lo, span = start.min(0), np.ptp(start, 0) + 1
        starts = [start] + [lo + np.random.default_rng(t).random(start.shape) * span for t in range(1, tries)]
        rows, positions = [], {}
        session.tick = lambda force=False: None       # don't animate the candidates
        session.tick_due = lambda: False
        try:
            for cmd in cands:
                label = cmd if isinstance(cmd, str) else getattr(cmd, "__name__", repr(cmd))
                for t, s0 in enumerate(starts):
                    _Snapshot(graph).write(s0)
                    try:
                        t0 = time.perf_counter()
                        with contextlib.redirect_stdout(io.StringIO()):   # candidates' own notes would bury the table
                            if isinstance(cmd, str):
                                eval(cmd if "(" in cmd else cmd + "()", session.ns)  # noqa: S307 - the user's own console code
                            else:
                                cmd()
                        took = time.perf_counter() - t0
                        P = _Snapshot(graph).pos.copy()
                        positions[label, t] = P
                        rows.append({"layout": label, "try": t + 1, **layout_stats(session),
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
        _Snapshot(graph).write(positions[best["layout"], best.get("try", 1) - 1] if apply and best else start)
        session.flush()
        if apply and best:
            if session.display_paused:
                session._center_pending = True
            else:
                session.emit({"type": "center", "nodes": [], "edges": []})
        rows.sort(key=lambda r: -r.get("score", -1))
        rows = [{"layout": r["layout"], "score": r["score"], **r} if "score" in r else r for r in rows]
        for r in rows:
            if "score" in r:                          # each candidate was saved as a state: clicking morphs to it
                r["_run"] = {"layout": f"morph({r['layout']!r})\ncenter()"}
        if any("_run" in r for r in rows):
            print("click a layout's name to see it again (each is saved as a state: morph(name))")
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    for fn in (layoutStats, bestLayout):
        session.register_command(fn.__name__, fn)
