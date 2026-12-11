"""Edges as they are drawn, for measuring: straight, routed through bends, or
Gephi-style arcs (curvedEdges), each as a polyline of centre coordinates."""
import math

CURVE_SAMPLES = 12   # as the renderer's arcs


def _arc(ax, ay, bx, by, k):
    """The renderer's arcPoints: a circular arc of radius length / k from a to b."""
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return [(ax, ay), (bx, by)]
    r = L / k
    b = math.sqrt(max(r * r - L * L / 4, 0.0))
    cx, cy = (ax + bx) / 2 - b * dy / L, (ay + by) / 2 + b * dx / L
    a1 = math.atan2(ay - cy, ax - cx)
    sweep = math.atan2(by - cy, bx - cx) - a1
    while sweep <= -math.pi:
        sweep += 2 * math.pi
    while sweep > math.pi:
        sweep -= 2 * math.pi
    return [(ax, ay)] + [(cx + r * math.cos(a1 + sweep * i / CURVE_SAMPLES), cy + r * math.sin(a1 + sweep * i / CURVE_SAMPLES))
                         for i in range(1, CURVE_SAMPLES)] + [(bx, by)]


def edge_path(graph, e, curvature=0.0):
    """The polyline an edge is drawn along.
    shortcut: an undirected curved edge bends to the side the renderer falls back to
    (left end to right end); the renderer may flip some to cross less, so counts can differ slightly."""
    a, b = e.node1, e.node2
    ax, ay, bx, by = a.x + a.width / 2, a.y + a.height / 2, b.x + b.width / 2, b.y + b.height / 2
    bends = graph.bends.get(e)
    if bends:
        return [(ax, ay), *bends, (bx, by)]
    if curvature and curvature > 0:
        if e._directed:
            return _arc(ax, ay, bx, by, curvature)
        if ax > bx or (ax == bx and ay > by):          # drawn from its right end: reversed
            return _arc(bx, by, ax, ay, curvature)[::-1]
        return _arc(ax, ay, bx, by, curvature)
    return [(ax, ay), (bx, by)]


def geometry_key(graph, view):
    """Changes whenever the edges' drawing does (curvature, bends), for caches of measurements."""
    return (round(float(getattr(view, "curvature", 0.0) or 0.0), 6),
            hash(tuple(sorted((e._id, tuple(p)) for e, p in graph.bends.items()))))
