"""Overlap removal and tree layouts after Tulip's plugins, written from the papers:
FORBID (Giovannangeli, Lalanne, Auber, Giot and Bourqui, GD 2022), squarified
treemaps (Bruls, Huizing and van Wijk 2000) and Bubble Tree (Grivet, Auber,
Domenger and Melancon 2006).
"""
import math
import random
from collections import deque

import numpy as np

from .layouts import BOX, _close_pairs, _field_arg, _jitter_coincident, _Layouts, _node_arg, _num
from .model import Node
from .morelayouts import _C, _circle_guides, _pack_siblings


# --------------------------------------------------------------------------
# FORBID: stress over close pairs, inside a binary search on the layout's scale
# --------------------------------------------------------------------------

SHAPE_W = 0.005       # pull of non-overlapping pairs: more keeps the shape, less keeps it compact


def _forbid(C0, reach, mov, iters=60):
    """Centres without overlaps (discs of radius reach), as close in
    shape to C0 as possible. Pairs that overlap in the scaled start want to sit
    just apart; the others keep their (scaled) distance."""
    n = len(C0)
    if n < 2:
        return C0
    mid = C0[mov].mean(0) if mov.any() else C0.mean(0)

    def overlaps(X):
        ii, jj = _close_pairs(X, reach - 1e-6)
        return len(ii)

    def attempt(sc):
        X0 = np.where(mov[:, None], mid + (C0 - mid) * sc, C0)
        X = X0.copy()
        for k in range(iters):
            if k % 5 == 0:
                # shortcut: only pairs within ~2 discs interact, so far-apart parts
                # keep their shape through the scaling alone (FORBID uses all pairs)
                ii, jj = _close_pairs(X, 2 * reach)
                d0 = np.hypot(*(X0[ii] - X0[jj]).T)
                need = (reach[ii] + reach[jj]) * 1.02
                target = np.maximum(d0, need)
                if not len(ii):
                    break
            d = X[ii] - X[jj]
            dist = np.hypot(d[:, 0], d[:, 1])
            dist[dist == 0] = 1e-9
            if k % 5 == 4 and not overlaps(X):
                break
            # overlapping pairs push hard; the rest pull weakly toward their distance, so
            # the layout keeps its shape but a crowd can spread into the room the scaling made
            w = np.where(dist < need, 1.0, SHAPE_W)
            step = d * (w * (target - dist) / (2 * dist))[:, None]
            si = np.where(mov[ii], np.where(mov[jj], 1.0, 2.0), 0.0)
            sj = np.where(mov[jj], np.where(mov[ii], 1.0, 2.0), 0.0)
            D = np.zeros((n, 2))
            for a in (0, 1):
                D[:, a] = np.bincount(ii, step[:, a] * si, n) - np.bincount(jj, step[:, a] * sj, n)
            X = X + D / np.sqrt(np.maximum(1, np.bincount(ii, w, n) + np.bincount(jj, w, n)))[:, None]
        return X

    if not overlaps(C0):
        return C0
    ii, jj = _close_pairs(C0, reach)
    dist = np.maximum(np.hypot(*(C0[ii] - C0[jj]).T), 1e-9)
    hi = float(((reach[ii] + reach[jj]) / dist).max()) * 1.03       # scaled this much, nothing overlaps
    best = np.where(mov[:, None], mid + (C0 - mid) * hi, C0)
    X = attempt(1.0)
    if not overlaps(X):
        return X
    lo = 1.0
    for _ in range(7):
        sc = math.sqrt(lo * hi)
        X = attempt(sc)
        if overlaps(X):
            lo = sc
        else:
            best, hi = X, sc
    return best


# --------------------------------------------------------------------------
# spanning trees, squarified treemap, bubble tree
# --------------------------------------------------------------------------

def _forest(snap, roots):
    """BFS spanning tree of each component, from a given root or its
    best-connected node (as treeLayout does): (root list, children lists)."""
    indptr, ind = snap.csr
    seen = np.zeros(snap.n, bool)
    kids = [[] for _ in range(snap.n)]
    tops = []
    for comp in snap.components:
        cand = [v for v in comp if v in roots]
        r = cand[0] if cand else max(comp, key=lambda v: (snap.degree[v], -v))
        tops.append(r)
        seen[r] = True
        q = deque([r])
        while q:
            u = q.popleft()
            for v in ind[indptr[u]:indptr[u + 1]].tolist():
                if not seen[v]:
                    seen[v] = True
                    kids[u].append(v)
                    q.append(v)
    return tops, kids


def _postorder(tops, kids):
    out, stack = [], list(tops)
    while stack:
        u = stack.pop()
        out.append(u)
        stack.extend(kids[u])
    return out[::-1]


def _squarify(areas, x, y, w, h):
    """Rectangles (x, y, w, h) for areas (summing to w * h), in order: rows
    are added while they make the worst aspect ratio no worse. Sorted largest
    first gives the squarest cells; another order (groupInABoxLayout's) keeps
    neighbors in the list next to each other."""
    out, i, n = [], 0, len(areas)
    while i < n:
        short = min(w, h) or 1e-9

        def worst(s, big, small):
            return max(short * short * big / (s * s), s * s / (short * short * max(small, 1e-12)))
        row, s = [areas[i]], areas[i]
        hi = lo = areas[i]
        j = i + 1
        while j < n and worst(s + areas[j], max(hi, areas[j]), min(lo, areas[j])) <= worst(s, hi, lo):
            row.append(areas[j])
            s += areas[j]
            hi, lo = max(hi, areas[j]), min(lo, areas[j])
            j += 1
        s = s or 1e-9
        if w >= h:                       # a column down the left side
            cw, yy = s / (h or 1e-9), y
            for a in row:
                out.append((x, yy, cw, a / cw))
                yy += a / cw
            x, w = x + cw, max(0.0, w - cw)
        else:                            # a row along the top
            rh, xx = s / (w or 1e-9), x
            for a in row:
                out.append((xx, y, a / rh, rh))
                xx += a / rh
            y, h = y + rh, max(0.0, h - rh)
        i = j
    return out


def _bubble_ring(r_own, radii, gap):
    """Bubble Tree: the distance d of the ring of child bubbles (radii) around a
    node of radius r_own, and each child's half-angle asin(R / d). Children
    placed side by side by those angles cannot overlap (sin is concave)."""
    lo = r_own + gap + max(radii)
    if sum(math.asin(min(1.0, R / lo)) for R in radii) <= math.pi:
        d = lo
    else:
        a, b = lo, max(lo, sum(radii) / 2 + 1e-9)     # asin(x) <= pi x / 2, so b fits
        for _ in range(50):
            m = (a + b) / 2
            if sum(math.asin(min(1.0, R / m)) for R in radii) <= math.pi:
                b = m
            else:
                a = m
        d = b
    return d, [math.asin(min(1.0, R / d)) for R in radii]


def install(session):
    lay = getattr(session, "_layouts", None) or _Layouts(session)

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def roots_of(s, root):
        if root is None:
            return set()
        many = isinstance(root, (list, tuple, set)) or hasattr(root, "__iter__") and not isinstance(root, (str, Node))
        return {s.index[_node_arg(session.graph, r, "root")._id] for r in (root if many else [root])}

    def set_guides(guides, note=""):
        session.view.guides = guides
        session.view.guides_note = note
        session.view.changed()

    @cmd
    def forbidLayout(margin=5):
        """forbidLayout() removes node overlaps while keeping the layout's shape
        (FORBID, Giovannangeli et al. 2022): it finds the smallest enlargement of
        the layout from which a stress minimization can separate the nodes,
        moving overlapping pairs just apart and keeping the distances of the
        others. Nodes are treated as discs; fixed nodes stay put. Compared with
        noverlapLayout(), neighborhoods and relative positions change less.

        Arguments:
            margin  the gap left between nodes that overlapped"""
        s = lay.snap()
        if s.n < 2:
            return lay.finish()
        half = s.size / 2
        mov = ~s.fixed
        C = _jitter_coincident(s.pos + half, np.random.default_rng(0), 1.0, mov)
        rad = s.size.max(1) / 2 + float(margin) / 2
        lay.apply(s, _forbid(C, rad, mov) - half)

    @cmd
    def treemapLayout(size=None, root=None):
        """Draw the graph as a squarified treemap (Bruls et al. 2000) of its
        breadth-first spanning tree: every node becomes a rectangle, each leaf
        a cell and each inner node a header bar across the top of the box
        holding its subtree. Node widths, heights and shapes are changed;
        edges are left as they are (hide them for a plain treemap).

        Arguments:
            size  a numeric node field setting each leaf's area (default: 1
                  each)
            root  the node (or a list, one per component) the tree grows from
                  (default: the best-connected node of each component)"""
        g = session.graph
        fld = _field_arg(g, size) if size is not None else None
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        tops, kids = _forest(s, roots_of(s, root))
        val = np.ones(s.n)
        if fld is not None:
            val = np.array([max(0.0, _num(fld.get(nd), 0.0)) for nd in s.nodes])
            val[~np.isfinite(val)] = 0.0
            if not val.sum():
                val[:] = 1.0
        tot = np.zeros(s.n)
        for u in _postorder(tops, kids):
            tot[u] = sum(tot[v] for v in kids[u]) if kids[u] else val[u]
        tot = np.maximum(tot, tot.max() * 1e-6)          # zero-size leaves still get a sliver
        pad, head = 3.0, 14.0
        rect = np.zeros((s.n, 4))

        def fill(items, x, y, w, h):
            items = sorted(items, key=lambda v: (-tot[v], v))
            t = sum(tot[v] for v in items)
            for v, r in zip(items, _squarify([tot[v] * w * h / t for v in items], x, y, w, h)):
                rect[v] = r
        fill(tops, 0.0, 0.0, BOX, BOX)
        stack = list(tops)
        while stack:
            u = stack.pop()
            if kids[u]:
                x, y, w, h = rect[u]
                hb = min(head, h / 3)
                fill(kids[u], x + pad, y + hb, max(0.0, w - 2 * pad), max(0.0, h - hb - pad))
                rect[u, 3] = hb
                stack.extend(kids[u])
        P = rect[:, :2] + 0.5
        for i, nd in enumerate(s.nodes):
            nd.style = 1
            nd.width = max(0.0, float(rect[i, 2]) - 1)
            nd.height = max(0.0, float(rect[i, 3]) - 1)
        lay.apply(s, P)

    @cmd
    def bubbleTreeLayout(root=None):
        """Draw each component as a Bubble Tree (Grivet et al. 2006) of its
        breadth-first spanning tree: every node sits at the center of a circle
        (its bubble) holding its subtree, with its children's bubbles on a
        ring around it, leaving an opening toward its parent, so edges stay
        short and subtrees never overlap. The bubbles are outlined; any later
        layout removes them.

        Arguments:
            root  the node (or a list, one per component) the tree grows from
                  (default: the best-connected node of each component)"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        tops, kids = _forest(s, roots_of(s, root))
        top_set = set(tops)
        gap = max(4.0, float(np.median(s.size.max(1))) / 2)
        own = s.size.max(1) / 2 + gap / 2
        R = own.copy()                    # bubble radius
        off = np.zeros(s.n)               # bubble center's distance from the node, away from its parent
        ang = np.zeros(s.n)               # child direction, relative to its parent's
        ring = np.zeros(s.n)              # distance from its parent
        for u in _postorder(tops, kids):
            ch = kids[u]
            if not ch:
                continue
            ch.sort(key=lambda v: (-R[v], v))
            d, half = _bubble_ring(own[u], [R[v] for v in ch], gap)
            free = 2 * math.pi - 2 * sum(half)
            # the free arc faces the parent (angle 0, local); a root spreads it out
            sep = free / len(ch) if u in top_set else 0.0
            a = sep / 2 if u in top_set else free / 2
            for v, h in zip(ch, half):
                ang[v] = a + h
                ring[v] = d - off[v]       # the child's bubble center sits on the ring
                a += 2 * h + sep
            if u in top_set:
                R[u] = d + max(R[v] for v in ch)
                continue
            # the smallest circle around the node's own disk and its children's bubbles, centered
            # on the side away from the parent (Grivet et al.); a node at its bubble's center would
            # double the radius at every level
            pts = [(d * math.cos(ang[v]), d * math.sin(ang[v]), R[v]) for v in ch]

            def radius(t):
                return max(own[u] + t, max(math.hypot(x + t, y) + r for x, y, r in pts))
            lo_t, hi_t = 0.0, d
            for _ in range(60):
                m1, m2 = lo_t + (hi_t - lo_t) / 3, hi_t - (hi_t - lo_t) / 3
                if radius(m1) <= radius(m2):
                    hi_t = m2
                else:
                    lo_t = m1
            off[u] = (lo_t + hi_t) / 2
            R[u] = radius(off[u])
        circles = [_C(R[t] + gap) for t in tops]
        _pack_siblings(circles, random.Random(0))
        C = np.zeros((s.n, 2))
        base = np.zeros(s.n)              # absolute direction of the parent, seen from the node
        for t, c in zip(tops, circles):
            C[t] = (BOX / 2 + c.x, BOX / 2 + c.y)
            base[t] = -math.pi / 2
            stack = [t]
            while stack:
                u = stack.pop()
                for v in kids[u]:
                    th = base[u] + ang[v]
                    C[v] = C[u] + ring[v] * np.array([math.cos(th), math.sin(th)])
                    base[v] = th + math.pi
                    stack.append(v)
        lay.apply(s, C - s.size / 2)
        inner = [u for u in range(s.n) if kids[u]]
        if len(inner) <= 300:
            segs = 48 if len(inner) <= 60 else 24
            away = base + math.pi          # bubble centers lie off[u] from the node, away from its parent
            cx, cy = C[:, 0] + off * np.cos(away), C[:, 1] + off * np.sin(away)
            set_guides([gd for u in inner for gd in _circle_guides(cx[u], cy[u], R[u], segs)], "bubbles")
