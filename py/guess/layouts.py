"""Graph layouts: ports of GUESS's com/hp/hpl/guess/layout package and of the
JUNG layouts GUESS exposed (FR, KK, Spring, ISOM, DAG, Circle).

Every layout works on a numpy snapshot of the graph (``_Snapshot``) and
writes the result back through ordinary attribute assignment (``node.x = ...``)
so change tracking and patches work as usual.  Node ``x``/``y`` are used as
the algorithms' coordinates exactly as the original did.  Nodes whose
``fixed`` field is true are never written; incremental force layouts also pin
them in the simulation so they keep exerting forces from where they are.

Iterative layouts are generators that yield a fresh position array per
iteration; ``_Layouts.run`` drives them, calls ``session.tick()`` every
iteration, publishes positions about 30 times a second and, on
KeyboardInterrupt (the Stop button), writes the last finite positions before
re-raising.
"""
import heapq
import math
import time
from collections import deque
from functools import cached_property

import numpy as np

from .model import DOUBLE, INT, NODE, Edge, Field, GSet, GuessError, Node, elements_of, progress, progress_range

BOX = 1000.0          # GUESS initialized every layout with Dimension(1000, 1000)


def auto_box(snap, room=8.0):
    """The side of a square with room for the graph, from its node sizes: each node
    gets about `room` times its diameter (mean of the larger side) each way, so the
    side grows with sqrt(n) and with node size. room=8 makes frLayout's ideal edge
    length (0.46 x side / sqrt(n)) about 3.7 node diameters at any graph size."""
    if not snap.n:
        return BOX
    d = max(float(snap.size.max(axis=1).mean()), 1.0)
    return round(room * d * max(snap.n, 2) ** 0.5)
_EXACT_N = 1200       # above this, pairwise repulsion uses the grid approximation (without the C kernel)
_BH_N = 300           # above this, the C kernel's Barnes-Hut sum (forceatlasg.repulsion) when it is there
_BLOCK = 2_000_000    # max elements in one temporary pairwise block
_KK_FAST = 1000       # Kamada-Kawai on larger components uses sampled stress majorization


# --------------------------------------------------------------------------
# Graph snapshot
# --------------------------------------------------------------------------

def _num(v, default):
    if v is None or isinstance(v, bool):
        return float(default) if v is None else float(v)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return float(default)
    return f if math.isfinite(f) else float(default)


class _Snapshot:
    """Positions, sizes, fixed flags and edge arrays of the current graph."""

    def __init__(self, graph):
        self.graph = graph
        nodes = graph._nodes_list()
        self.nodes = nodes
        n = self.n = len(nodes)
        self.index = {nd._id: i for i, nd in enumerate(nodes)}
        sch = graph.node_schema
        dx, dy, dw, dh = (sch[k].default for k in ("x", "y", "width", "height"))
        pos = np.empty((n, 2))
        size = np.empty((n, 2))
        fixed = np.zeros(n, bool)
        for i, nd in enumerate(nodes):
            v = nd._vals
            pos[i, 0] = _num(v.get("x"), dx)
            pos[i, 1] = _num(v.get("y"), dy)
            size[i, 0] = _num(v.get("width"), dw)
            size[i, 1] = _num(v.get("height"), dh)
            fixed[i] = bool(v.get("fixed", False))
        self.pos = pos
        self.size = size
        self.fixed = fixed
        self.written = pos.copy()
        edges = graph._edges_list()
        self.edges = edges
        m = len(edges)
        idx = self.index
        self.src = np.fromiter((idx[e._n1._id] for e in edges), np.intp, m)
        self.dst = np.fromiter((idx[e._n2._id] for e in edges), np.intp, m)
        self.directed = np.fromiter((e._directed for e in edges), bool, m)
        wdef = graph.edge_schema["weight"].default
        self.weight = np.fromiter((_num(e._vals.get("weight"), wdef) for e in edges), float, m)

    # -- structure -----------------------------------------------------------
    @cached_property
    def pairs(self):
        """Unique undirected neighbor pairs (i < j), self-loops dropped."""
        a, b = self.src, self.dst
        keep = a != b
        lo = np.minimum(a[keep], b[keep])
        hi = np.maximum(a[keep], b[keep])
        if not len(lo):
            return np.zeros((0, 2), np.intp)
        key = np.unique(lo.astype(np.int64) * self.n + hi)   # int64: intp is int32 under Pyodide
        return np.stack([key // self.n, key % self.n], 1)

    @cached_property
    def csr(self):
        """Undirected neighbor sets as (indptr, indices)."""
        p = self.pairs
        a = np.concatenate([p[:, 0], p[:, 1]])
        b = np.concatenate([p[:, 1], p[:, 0]])
        order = np.lexsort((b, a))
        a, b = a[order], b[order]
        indptr = np.zeros(self.n + 1, np.intp)
        np.cumsum(np.bincount(a, minlength=self.n), out=indptr[1:])
        return indptr, b

    def neighbors(self, i):
        indptr, ind = self.csr
        return ind[indptr[i]:indptr[i + 1]]

    @cached_property
    def degree(self):
        return np.diff(self.csr[0])

    @cached_property
    def components(self):
        """Weakly connected components as lists of indices, largest first."""
        indptr, ind = self.csr
        comp = np.full(self.n, -1, np.intp)
        out = []
        for s in range(self.n):
            if comp[s] >= 0:
                continue
            c = len(out)
            comp[s] = c
            members = [s]
            frontier = np.array([s])
            while len(frontier):
                nb = _expand(indptr, ind, frontier)[1]
                nb = np.unique(nb[comp[nb] < 0])
                comp[nb] = c
                members.extend(nb.tolist())
                frontier = nb
            out.append(members)
        out.sort(key=len, reverse=True)
        return out

    # -- output --------------------------------------------------------------
    def write(self, pos):
        """Assign x/y of every non-fixed node whose position changed."""
        pos = np.asarray(pos, float)
        ok = np.isfinite(pos).all(1) & ~self.fixed
        changed = ok & (pos != self.written).any(1)
        nodes = self.nodes
        for i in np.flatnonzero(changed).tolist():
            nd = nodes[i]
            nd.x = float(pos[i, 0])
            nd.y = float(pos[i, 1])
        self.written[changed] = pos[changed]


def _expand(indptr, ind, frontier):
    """CSR neighbors of every node in ``frontier``: (position in frontier, neighbor)."""
    cnt = indptr[frontier + 1] - indptr[frontier]
    tot = int(cnt.sum())
    if tot == 0:
        return np.zeros(0, np.intp), np.zeros(0, np.intp)
    rep = np.repeat(np.arange(len(frontier)), cnt)
    offs = np.arange(tot) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    return rep, ind[indptr[frontier][rep] + offs]


def _bfs_hops(indptr, ind, n, sources, maxdepth=None):
    """Hop distances (int16, -1 = unreachable) from each source to all nodes."""
    sources = np.asarray(sources, np.intp)
    out = np.full((len(sources), n), -1, np.int16)
    batch = max(1, min(len(sources), 4_000_000 // max(n, 1)))
    for b0 in range(0, len(sources), batch):
        src = sources[b0:b0 + batch]
        D = out[b0:b0 + batch]
        rows = np.arange(len(src))
        D[rows, src] = 0
        flatD = D.reshape(-1)
        stamp = np.empty(D.size, np.intp)   # dedupes (row, node) pairs without sorting
        fr_r, fr_v = rows, src
        d = 0
        while len(fr_v):
            d += 1
            if maxdepth is not None and d > maxdepth:
                break
            rep, nb = _expand(indptr, ind, fr_v)
            flat = fr_r[rep] * n + nb
            flat = flat[flatD[flat] < 0]
            if not len(flat):
                break
            k = np.arange(len(flat))
            stamp[flat] = k
            flat = flat[stamp[flat] == k]
            flatD[flat] = d
            fr_r, fr_v = flat // n, flat % n
    return out


def _dijkstra_all(snap, nodes_idx):
    """Weighted shortest-path lengths (edge weight = length) between nodes_idx."""
    n = snap.n
    adj = [dict() for _ in range(n)]
    for a, b, w in zip(snap.src.tolist(), snap.dst.tolist(), snap.weight.tolist()):
        if a == b:
            continue
        w = max(abs(w), 1e-9)
        if w < adj[a].get(b, math.inf):
            adj[a][b] = w
            adj[b][a] = w
    pos = {v: k for k, v in enumerate(nodes_idx)}
    k = len(nodes_idx)
    D = np.full((k, k), np.inf)
    for si, s in enumerate(nodes_idx):
        dist = {s: 0.0}
        heap = [(0.0, s)]
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist.get(u, math.inf):
                continue
            j = pos.get(u)
            if j is not None:
                D[si, j] = d
            for v, w in adj[u].items():
                nd = d + w
                if nd < dist.get(v, math.inf):
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
    return D


# --------------------------------------------------------------------------
# Pairwise repulsion: F_i = sum_j (p_i - p_j) / |p_i - p_j|**power
# --------------------------------------------------------------------------

def _kernel(d2, power, cut2=None):
    w = np.zeros_like(d2)
    m = d2 > 0
    if cut2 is not None:
        m &= d2 < cut2
    if power == 2:
        np.divide(1.0, d2, out=w, where=m)
    elif power == 4:
        np.divide(1.0, d2 * d2, out=w, where=m)
    else:
        w[m] = d2[m] ** (-power / 2.0)
    return w


def _rep_block(Pi, Pj, power, cut2, mass=None):
    dx = Pi[:, 0, None] - Pj[None, :, 0]
    dy = Pi[:, 1, None] - Pj[None, :, 1]
    d2 = dx * dx
    d2 += dy * dy
    w = _kernel(d2, power, cut2)
    if mass is not None:
        w *= mass[None, :]
    return np.stack([(dx * w).sum(1), (dy * w).sum(1)], 1)


def _rep_dense(Pi, Pj, power, cut2=None, mass=None):
    out = np.zeros((len(Pi), 2))
    if not len(Pj):
        return out
    step = max(1, _BLOCK // len(Pj))
    for s in range(0, len(Pi), step):
        out[s:s + step] = _rep_block(Pi[s:s + step], Pj, power, cut2, mass)
    return out


def _grid_keys(P, lo, h):
    cx = np.floor((P[:, 0] - lo[0]) / h).astype(np.intp)
    cy = np.floor((P[:, 1] - lo[1]) / h).astype(np.intp) + 1
    M = int(cy.max()) + 2
    return cx * M + cy, M


def _choose_grid(P, lo, span, cutoff):
    """Pick the cell size minimizing near-field pairs + far-field node x cell work."""
    n = len(P)
    cands = []
    if cutoff is not None:
        cands.append((float(cutoff), False))
    h = span / 2.0
    while h > span / 8192:
        if cutoff is None or h <= cutoff / 4:   # coarse cells blur the cutoff
            cands.append((h, True))
        h /= 2
    best = None
    for h, far in cands:
        key, M = _grid_keys(P, lo, h)
        uk, cnt = np.unique(key, return_counts=True)
        pairs = 0
        for ox in (-1, 0, 1):
            nk = uk + ox * M
            for oy in (-1, 0, 1):
                k2 = nk + oy
                loc = np.minimum(np.searchsorted(uk, k2), len(uk) - 1)
                hit = uk[loc] == k2
                pairs += int((cnt[hit] * cnt[loc[hit]]).sum())
        cost = 2 * pairs + (n * len(uk) if far else 0)
        if best is None or cost < best[0]:
            best = (cost, h, far, key, M)
    return best[1:]


def _repulsion(P, power=2, cutoff=None, coincident=False, mass=None):
    """Sum over other nodes of (p_i - p_j)/d**power, ignoring pairs with d >= cutoff
    (each term weighted by mass[j] when masses are given).

    Exact for small graphs; for larger ones a Barnes-Hut sum in the C kernel, or
    without it a uniform grid: exact for nodes in the 3x3 neighboring cells,
    cell-centroid monopoles beyond (when there is no cutoff or the cutoff spans
    more than one cell).  With
    ``coincident=True`` also returns a mask of nodes sharing a position.
    """
    n = len(P)
    cut2 = None if cutoff is None else float(cutoff) ** 2
    F = np.zeros((n, 2))
    if n < 2:
        return (F, np.zeros(n, bool)) if coincident else F
    co = None
    if coincident:
        key = np.unique(P, axis=0, return_inverse=True, return_counts=True)
        co = key[2][key[1].ravel()] > 1
    if n > _BH_N and power in (1, 2, 3, 4):
        from .forceatlasg import repulsion
        F = repulsion(P, power, cutoff, mass)
        if F is not None:
            return (F, co) if coincident else F
    if n <= _EXACT_N:
        F = _rep_dense(P, P, power, cut2, mass)
        return (F, co) if coincident else F
    lo = P.min(0)
    ext = P.max(0) - lo
    span = float(ext.max())
    if span == 0:
        return (F, co) if coincident else F
    _h, far, key, M = _choose_grid(P, lo, span, cutoff)
    order = np.argsort(key, kind="stable")
    ukeys, ustart, ucount = np.unique(key[order], return_index=True, return_counts=True)
    allidx = np.arange(n)
    X, Y = P[:, 0].copy(), P[:, 1].copy()
    Fx = np.zeros(n)
    Fy = np.zeros(n)
    if far:
        cell_of = np.searchsorted(ukeys, key)
        mw = np.ones(n) if mass is None else mass
        cmass = np.bincount(cell_of, mw, len(ukeys))
        cent = np.stack([np.bincount(cell_of, X * mw, len(ukeys)),
                         np.bincount(cell_of, Y * mw, len(ukeys))], 1) / cmass[:, None]
        F = _rep_dense(P, cent, power, cut2, cmass)
        Fx += F[:, 0]
        Fy += F[:, 1]
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            nk = key + ox * M + oy
            loc = np.minimum(np.searchsorted(ukeys, nk), len(ukeys) - 1)
            hit = ukeys[loc] == nk
            if not hit.any():
                continue
            if far:  # remove the monopole approximation of this near cell
                ii = allidx[hit]
                c = loc[hit]
                dx = X[ii] - cent[c, 0]
                dy = Y[ii] - cent[c, 1]
                w = _kernel(dx * dx + dy * dy, power, cut2) * cmass[c]
                Fx[ii] -= dx * w
                Fy[ii] -= dy * w
            # exact pairs, each unordered pair once: own cell (i < j) + 4 forward cells
            if (ox, oy) not in ((0, 0), (1, -1), (1, 0), (1, 1), (0, 1)):
                continue
            cnt = np.where(hit, ucount[loc], 0)
            st = np.where(hit, ustart[loc], 0)
            cum = np.cumsum(cnt)
            a = 0
            while a < n:
                base = cum[a - 1] if a else 0
                b = int(np.searchsorted(cum, base + _BLOCK, side="right"))
                b = min(max(b, a + 1), n)
                cc = cnt[a:b]
                tot = int(cc.sum())
                if tot:
                    ii = np.repeat(allidx[a:b], cc)
                    first = np.repeat(st[a:b] - (np.cumsum(cc) - cc), cc)
                    jj = order[first + np.arange(tot)]
                    if ox == 0 and oy == 0:
                        keep = ii < jj
                        ii, jj = ii[keep], jj[keep]
                    dx = X[ii] - X[jj]
                    dy = Y[ii] - Y[jj]
                    w = _kernel(dx * dx + dy * dy, power, cut2)
                    dx *= w
                    dy *= w
                    if mass is None:
                        Fx += np.bincount(ii, dx, n) - np.bincount(jj, dx, n)
                        Fy += np.bincount(ii, dy, n) - np.bincount(jj, dy, n)
                    else:
                        mi, mj = mass[ii], mass[jj]
                        Fx += np.bincount(ii, dx * mj, n) - np.bincount(jj, dx * mi, n)
                        Fy += np.bincount(ii, dy * mj, n) - np.bincount(jj, dy * mi, n)
                a = b
    F = np.stack([Fx, Fy], 1)
    return (F, co) if coincident else F


def _mean_move(step, mov):
    """Mean absolute per-axis step of the movable nodes."""
    s = step[mov]
    return float(np.abs(s).mean()) if s.size else 0.0


def _accumulate(n, a, b, f):
    """Add f to rows a and subtract it from rows b (edge forces)."""
    out = np.empty((n, 2))
    out[:, 0] = np.bincount(a, f[:, 0], minlength=n) - np.bincount(b, f[:, 0], minlength=n)
    out[:, 1] = np.bincount(a, f[:, 1], minlength=n) - np.bincount(b, f[:, 1], minlength=n)
    return out


def _jitter_coincident(P, rng, scale=1.0, movable=None):
    """Nudge nodes that share a position so force layouts can separate them."""
    if len(P) < 2:
        return P
    _, inv, cnt = np.unique(P, axis=0, return_inverse=True, return_counts=True)
    dup = cnt[inv.ravel()] > 1
    if movable is not None:
        dup &= movable
    if dup.any():
        P = P.copy()
        P[dup] += (rng.random((int(dup.sum()), 2)) - 0.5) * scale
    return P


def _bbox_rescale(P, width, height):
    """Map the bounding box of P onto [0,width] x [0,height] (GUESS Rescale)."""
    if len(P) < 2:
        return P.copy()
    lo, hi = P.min(0), P.max(0)
    ext = hi - lo
    out = np.zeros_like(P)
    for k, size in ((0, width), (1, height)):
        if ext[k] > 0:
            out[:, k] = (P[:, k] - lo[k]) / ext[k] * size
    return out


# --------------------------------------------------------------------------
# Iteration driver
# --------------------------------------------------------------------------

class _Layouts:
    def __init__(self, session):
        self.session = session
        self.graph = session.graph
        self.center_after = True
        self.pull = True                    # pull drifting components back in (pullComponents)

    # the continuous layout, if one is running (see loop); kept on the session so
    # the other _Layouts (Graphviz, ELK, igraph) stop it too when they start
    @property
    def looping(self):
        return getattr(self.session, "_layout_loop", None)

    @looping.setter
    def looping(self, state):
        self.session._layout_loop = state

    def loop(self, label, make):
        """Run a layout continuously, between cells: make(snapshot) gives its
        generator, which a timer steps ~30 times a second (25 ms each), so the
        console stays free and the layout keeps its state (FA2's speeds, ...).
        Anything else that changes the graph (a drag, a cell, adding nodes)
        restarts it from where the nodes are; a layout that settles waits for
        that. Not recorded for undo: timer handlers run outside a cell."""
        self.snap()                         # stops a running loop, clears old routes
        state = {"make": make, "gen": None, "snap": None, "graph": None, "rev": None}

        def tick():
            s = self.session
            if self.looping is not state:
                return
            changed = s.graph is not state["graph"] or s.revision != state["rev"]
            held = getattr(s, "layout_hold", None) or {}
            if changed or held:
                # nodes being dragged are fixed where the pointer has them; the
                # layout begins again around them each tick until they're let go
                snap = _Snapshot(s.graph)
                for nid, xy in held.items():
                    i = snap.index.get(nid)
                    if i is not None:
                        snap.pos[i] = xy
                        snap.fixed[i] = True
                state["snap"] = snap
                state["graph"] = s.graph
                state["gen"] = make(snap) if snap.n else None
            if state["gen"] is not None:
                end = time.monotonic() + 0.025
                P = None
                for P in state["gen"]:
                    if time.monotonic() > end:
                        break
                else:
                    state["gen"] = None          # settled: wait for the next outside change
                if P is not None and np.isfinite(P).all():
                    state["snap"].write(P)
                s.flush()
            state["rev"] = s.revision

        state["timer"] = self.session.gui.add_timer(tick, 1 / 30, True)
        self.looping = state
        self.session.emit({"type": "ui", "op": "layoutLoop", "on": True, "label": label})

    def stop_loop(self):
        state, self.looping = self.looping, None
        if state is not None:
            state["timer"].stop()
            self.session.emit({"type": "ui", "op": "layoutLoop", "on": False, "label": ""})
        return state is not None

    def snap(self):
        self.stop_loop()                    # starting any layout ends a continuous one
        # a new layout invalidates edge routes computed by an earlier one,
        # and the drag constraints (ring, scatter axes) of the previous layout
        self.graph.clear_bends()
        self.session.view.routing = None      # routeEdges(live=true) ends
        drag = getattr(self.session.view, "drag", None)
        if drag and (drag.pop("ring", None) is not None) | (drag.pop("axes", None) is not None):
            self.session.view.changed()
        if getattr(self.session.view, "guides", None):
            self.session.view.guides = []      # hive plot axes belong to that layout
            self.session.view.changed()
        return _Snapshot(self.graph)

    def finish(self):
        s = self.session
        s.flush()
        if self.center_after:
            if s.display_paused:
                s._center_pending = True         # fit the view when the display is resumed
            else:
                s.emit({"type": "center", "nodes": [], "edges": []})

    def apply(self, snap, pos, pull=False):
        if pull and self.pull:
            pos = _pull_components(snap, pos)
        snap.write(pos)
        self.finish()

    def run(self, snap, gen, pull=True):
        """Drive a layout generator; see module docstring. pull: afterward, move
        components that drifted away back toward the largest (pullComponents)."""
        s = self.session
        best = snap.pos
        interval = 1 / 30
        last_write = -1e9
        cost = 0.0
        try:
            for P in gen:
                if np.isfinite(P).all():
                    best = np.array(P, float, copy=True)
                now = time.monotonic()
                # publish when the session is due to flush, but never spend more
                # than ~20% of the time writing positions and building patches
                if (now - last_write >= max(interval, 4 * cost)
                        and s.tick_due()):
                    snap.write(best)
                    s.tick()
                    cost = time.monotonic() - now
                    last_write = now
                else:
                    s.tick()
        finally:
            snap.write(best)
        if pull and self.pull:
            snap.write(_pull_components(snap, best))
        self.finish()


_FOREVER = 10 ** 9    # the iteration count of a continuous layout: it runs until stopped


def _run_or_loop(lay, name, go, continuous, pull=True):
    """Run a layout once, or keep it running (continuous=true). go(snapshot)
    gives the generator; it's called once up front either way, so bad
    arguments fail here and not later in a timer. pull: as for run()."""
    if continuous:
        go(_Snapshot(lay.session.graph))
        lay.loop(name, go)
    else:
        s = lay.snap()
        lay.run(s, go(s), pull)


def _iters(max_iter, default):
    if max_iter is None:
        return default
    try:
        k = int(max_iter)
    except (TypeError, ValueError):
        raise GuessError(f"iteration count must be a number, got {max_iter!r}") from None
    if k < 0:
        raise GuessError("iteration count must be >= 0")
    return k


def _scaled(base, n):
    """Default iteration count for layouts that originally ran until stopped:
    ``base`` up to 1000 nodes, then fewer so big graphs finish in seconds."""
    return base if n <= 1000 else max(base // 10, int(base * 1000 / n))


def _node_arg(graph, x, what="node"):
    if isinstance(x, Node):
        return graph._resolve(x)
    if isinstance(x, str):
        n = graph.getNodeByName(x)
        if n is not None:
            return n
    raise GuessError(f"expected a {what}, got {x!r}")


def _field_arg(graph, f):
    from .model import as_field
    return as_field(graph, f)


# --------------------------------------------------------------------------
# Simple layouts
# --------------------------------------------------------------------------

def _is_int(field):
    return field.type == INT


def _random_positions(snap, width, height, rng):
    P = snap.pos.copy()
    n = snap.n
    P[:, 0] = rng.integers(0, max(1, int(width) - 4), n)   # RandomGraphLayout pad = 4
    P[:, 1] = rng.integers(0, max(1, int(height)), n)
    return P


def _circle_positions(snap):
    """JUNG CircleLayout in the 1000x1000 layout area: radius 0.45 * 1000."""
    n = snap.n
    P = snap.pos.copy()
    if n:
        r = 0.45 * BOX
        a = 2 * math.pi * np.arange(n) / n
        P[:, 0] = np.cos(a) * r + BOX / 2
        P[:, 1] = np.sin(a) * r + BOX / 2
    return P


def _group_circle_positions(snap, values):
    """One circle per value: each circle's size follows its group, packed in rows."""
    P = snap.pos.copy()
    groups = {}
    for i, v in enumerate(values):
        groups.setdefault(v, []).append(i)
    order = sorted(groups.values(), key=len, reverse=True)
    step = 16.0                                       # space between neighbors on a ring
    radii = [max(step, step * len(m) / (2 * math.pi)) if len(m) > 1 else 0.0 for m in order]
    gap = 3 * step
    width = max(max(radii) * 2, math.sqrt(sum((2 * r + gap) ** 2 for r in radii)) * 1.3)
    x = y = row_h = 0.0
    for members, r in zip(order, radii):
        if x > 0 and x + 2 * r > width:
            x, y, row_h = 0.0, y + row_h + gap, 0.0
        cx, cy = x + r, y + r
        a = 2 * math.pi * np.arange(len(members)) / len(members) - math.pi / 2
        P[members, 0] = cx + np.cos(a) * r
        P[members, 1] = cy + np.sin(a) * r
        x += 2 * r + gap
        row_h = max(row_h, 2 * r)
    return P


def _chord_positions(snap, values):
    """Nodes on one ring, each group of values in its own arc (largest group first,
    the best-connected nodes first within it), with a gap between arcs. Spacing
    follows the node sizes, so the ring grows with the graph."""
    P = snap.pos.copy()
    n = snap.n
    if not n:
        return P
    deg = np.bincount(np.concatenate([snap.src, snap.dst]), minlength=n) if len(snap.src) else np.zeros(n)
    groups = {}
    for i, v in enumerate(values):
        groups.setdefault(v, []).append(i)
    order = [sorted(m, key=lambda i: (-deg[i], snap.nodes[i]._name))
             for m in sorted(groups.values(), key=lambda m: (-len(m), str(values[m[0]])))]
    span = snap.size.max(axis=1) * 1.8                # room for each node along the ring
    gap = 3 * float(span.mean()) if len(order) > 1 else 0.0
    circ = float(span.sum()) + gap * len(order)
    r = max(circ / (2 * math.pi), 3 * float(span.mean()))
    t = 0.0
    for members in order:
        for i in members:
            a = 2 * math.pi * (t + span[i] / 2) / circ - math.pi / 2
            P[i] = (r + r * math.cos(a), r + r * math.sin(a))
            t += span[i]
        t += gap
    return P


def _chord_bundle(graph, snap, C, values, beta=0.85, hub=0.55):
    """Hierarchical edge bundling on a chord ring (Holten 2006, as chord diagrams
    draw networks): each edge leaves its node, passes a control point inside its
    group's arc (hub x the ring radius from the center, at the arc's middle),
    crosses to the other group's control point and lands, smoothed as a
    B-spline. Edges between the same two groups merge into one arc; beta 0..1
    straightens them (0 = straight lines)."""
    from .glyphs import _bspline
    if not snap.n:
        return
    mid = (C.min(axis=0) + C.max(axis=0)) / 2         # the ring's center
    R = float(np.hypot(*(C - mid).T).mean())
    hubs = {}
    for v in set(values):
        idx = [i for i, x in enumerate(values) if x == v]
        d = (C[idx] - mid).mean(axis=0)               # toward the arc's middle
        norm = float(np.hypot(*d)) or 1.0
        hubs[v] = mid + d / norm * R * hub
    for e, a, b in zip(snap.edges, snap.src, snap.dst):
        if not beta or a == b:
            graph.set_bends(e, None)
            continue
        ga, gb = hubs[values[a]], hubs[values[b]]
        ctrl = [C[a], ga, C[b]] if values[a] == values[b] else [C[a], ga, gb, C[b]]
        last = len(ctrl) - 1
        # straighten by (1 - beta) toward the chord (Holten's bundling strength)
        ctrl = [beta * np.asarray(p) + (1 - beta) * (C[a] + (C[b] - C[a]) * k / last) for k, p in enumerate(ctrl)]
        graph.set_bends(e, [tuple(map(float, p)) for p in _bspline([tuple(p) for p in ctrl], 16)[1:-1]])


def _circular_constrained(snap, graph, center, field, ox, oy):
    """Port of CircularConstrained: center's neighbors on a circle, radius by field."""
    maxradius, minradius, maxangle = 500.0, 30.0, 2 * math.pi
    P = snap.pos.copy()
    ci = snap.index[center._id]
    P[ci] = (ox, oy)
    numeric = field.type in (INT, DOUBLE)
    items = []  # (value, node index)
    if field.kind == NODE:
        for nb in center.getNeighbors():
            if nb is center:
                continue
            v = _num(field.get(nb), 0.0) if numeric else 1.0
            items.append((v, snap.index[nb._id]))
    else:
        for e in center.getIncidentEdges():
            if e._n1 is e._n2:
                continue
            v = _num(field.get(e), 0.0) if numeric else 1.0
            other = e._n2 if e._n1 is center else e._n1
            items.append((v, snap.index[other._id]))
    if not items:
        print("No neighbors")
        return P
    vals = np.array([v for v, _ in items])
    lo, hi = float(vals.min()), float(vals.max())
    items.sort(key=lambda t: t[0])
    step = maxangle / len(items)
    for k, (v, i) in enumerate(items):
        if not numeric or hi == lo:
            radius = (maxradius - minradius) / 2
        elif lo >= 0 and hi > 0:
            radius = minradius + (maxradius - minradius) * v / hi
        else:
            radius = minradius + (maxradius - minradius) * (v - lo) / (hi - lo)
        a = k * step
        P[i] = (ox + radius * math.cos(a), oy + radius * math.sin(a))
    return P


def _radial_positions(snap, graph, center, valid_edges=None, direction="out"):
    """Port of Radial (Eades, "Drawing Free Trees"): BFS tree around center."""
    P = snap.pos.copy()
    sizes = snap.size
    layer = max(10.0, float(sizes[:, 0].max(initial=0)) * 5, float(sizes[:, 1].max(initial=0)) * 5)
    idx = snap.index
    root = center
    children = {root._id: []}
    seen = {root._id}
    frontier = [root]
    while frontier:
        nxt = []
        for v in frontier:
            kids = children.setdefault(v._id, [])
            for e in v._inc.values():
                if e._directed and direction != "both" and (e._n1 is v) != (direction == "out"):
                    continue  # getOutEdges (direction="in": incoming edges)
                if valid_edges is not None and e._id not in valid_edges:
                    continue
                o = e.opposite(v)
                if o is v or o._id in seen:
                    continue
                seen.add(o._id)
                kids.append(o)
                children[o._id] = []
                nxt.append(o)
        frontier = nxt
    # subtree widths (leaves = 1), post-order without recursion
    width = {}
    order = []
    stack = [root]
    while stack:
        v = stack.pop()
        order.append(v)
        stack.extend(children[v._id])
    for v in reversed(order):
        kids = children[v._id]
        width[v._id] = sum(width[k._id] for k in kids) if kids else 1
    P[idx[root._id]] = (0.0, 0.0)
    total = width[root._id]
    work = []
    a1 = 0.0
    for k in children[root._id]:
        a2 = a1 + 2 * math.pi * width[k._id] / total
        work.append((k, layer, a1, a2))
        a1 = a2
    while work:
        v, rho, a1, a2 = work.pop()
        mid = (a1 + a2) / 2
        P[idx[v._id]] = (rho * math.cos(mid), rho * math.sin(mid))
        w = width[v._id]
        tau = 2 * math.acos(rho / (rho + layer))
        if tau < a2 - a1:
            alpha = (a1 + a2 - tau) / 2.0
            s = tau / w
        else:
            alpha = a1
            s = (a2 - a1) / w
        for k in children[v._id]:
            nxt = alpha + s * width[k._id]
            work.append((k, rho + layer, alpha, nxt))
            alpha = nxt
    return P


# --------------------------------------------------------------------------
# Force-directed layouts (GUESS)
# --------------------------------------------------------------------------

def _spring_gen(snap, iters, rng, lengths=None, tol=0.05):
    """Spring.java / WeightedSpring.java (springs of natural length 30 or by weight)."""
    P = _jitter_coincident(snap.pos, rng, 1.0, ~snap.fixed)
    n = snap.n
    mov = ~snap.fixed
    keep = snap.src != snap.dst
    a, b = snap.src[keep], snap.dst[keep]
    L = 30.0 if lengths is None else lengths[keep]
    W = H = 10000.0
    disp = np.zeros((n, 2))
    calm = 0
    for _ in progress_range(iters, "iterations"):
        v = P[b] - P[a]
        ln = np.hypot(v[:, 0], v[:, 1])
        f = ((ln - L) / 150.0)[:, None] * v
        disp += _accumulate(n, a, b, f)
        R, co = _repulsion(P, 2, cutoff=100.0, coincident=True)
        R *= 2.0
        if co.any():
            R[co] += rng.random((int(co.sum()), 2))
        x, y = P[:, 0], P[:, 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            R[:, 1] += np.where(y > 0, 2.0 / np.where(y > 0, y, 1), 2.0)
            R[:, 1] -= np.where(y < H, 2.0 / np.where(y < H, H - y, 1), 2.0)
            R[:, 0] += np.where(x > 0, 2.0 / np.where(x > 0, x, 1), 2.0)
            R[:, 0] -= np.where(x < W, 2.0 / np.where(x < W, W - x, 1), 2.0)
        rl = np.hypot(R[:, 0], R[:, 1])
        ok = rl > 0
        R[ok] *= (10.0 / rl[ok])[:, None]
        disp += R
        step = np.clip(disp, -5.0, 5.0)
        step[~mov] = 0
        P = P + step
        disp *= 0.5
        yield P
        # the original ran until stopped; we stop once the average move is tiny
        calm = calm + 1 if _mean_move(step, mov) < tol else 0
        if calm >= 20:
            break


def _physics_gen(snap, iters, rng):
    """Physics.java, a port of graphopt: Coulomb repulsion + zero-length springs."""
    mass, charge, k_spring, max_move = 30.0, 0.001, 1.0, 5.0
    coulomb = 8987500000.0 * charge * charge
    n = snap.n
    mov = ~snap.fixed
    P = snap.pos.copy()
    # seperateNodes: shift coincident nodes by random integers until distinct
    for _ in range(100):
        _, inv, cnt = np.unique(P, axis=0, return_inverse=True, return_counts=True)
        inv = inv.ravel()
        dup = cnt[inv] > 1
        if not dup.any():
            break
        first = np.zeros(len(cnt), bool)
        keepers = np.zeros(n, bool)
        for i in np.flatnonzero(dup):   # leave one node of each group in place
            if not first[inv[i]]:
                first[inv[i]] = True
                keepers[i] = True
        moving = dup & ~keepers & mov
        if not moving.any():
            break
        P[moving] += rng.integers(0, 20, (int(moving.sum()), 2))
    pr = snap.pairs
    a, b = pr[:, 0], pr[:, 1]
    for _ in progress_range(iters, "iterations"):
        F = coulomb * _repulsion(P, 3, cutoff=500.0)
        F += _accumulate(n, a, b, 0.5 * k_spring * (P[b] - P[a]))
        step = np.clip(F / mass, -max_move, max_move)
        step[~mov] = 0
        P = P + step
        yield P


def _fr_gen(snap, width, height, rng):
    """FruchGraphLayout.java (Fruchterman-Reingold as in Pajek/RePast), grid-snapped."""
    n = snap.n
    width, height = float(width), float(height)
    pad = 20
    mov = ~snap.fixed
    P = _jitter_coincident(snap.pos, rng, 1.0, mov)
    if n == 0:
        return
    opt = 0.46 * math.sqrt(width * height / (n + 1))
    k4 = opt ** 4
    temp = width / 10
    maxw = max(10.0, float(snap.size[:, 0].max()) * 1.5)
    maxh = max(10.0, float(snap.size[:, 1].max()) * 1.5)
    gx, gy = float(np.rint(maxw)), float(np.rint(maxh))
    keep = snap.src != snap.dst
    a, b = snap.src[keep], snap.dst[keep]

    def snapto(v, mod):
        r = np.rint(v)
        return r - np.fmod(r, mod)

    passes = 0
    while temp > 1 and passes < 500:
        progress(passes, 500, "passes")
        if temp < min(gx, gy) and passes > 30:
            break  # every step now rounds to zero
        D = k4 * _repulsion(P, 2)
        d = P[a] - P[b]
        ln = np.hypot(d[:, 0], d[:, 1])
        ln[ln == 0] = 0.001
        f = d * (ln / opt)[:, None]           # (d/len) * len^2/opt
        D -= _accumulate(n, a, b, f)
        dl = np.hypot(D[:, 0], D[:, 1])
        big = dl > temp
        D[big] *= (temp / dl[big])[:, None]
        step = np.stack([snapto(D[:, 0], gx), snapto(D[:, 1], gy)], 1)
        step[~mov] = 0
        P = P + step
        yield P
        if passes > 30:
            temp /= 1.1
        passes += 1
    # rescale into the box, snapped to the node grid
    lo, hi = P.min(0), P.max(0)
    ext = hi - lo
    Q = np.zeros_like(P)
    for k, size, g in ((0, width, gx), (1, height, gy)):
        if ext[k] > 0:
            Q[:, k] = snapto((P[:, k] - lo[k]) / ext[k] * (size - pad), g)
    # spread nodes that landed in the same grid cell
    ncx = int(width) // int(gx) + 10
    ncy = int(height) // int(gy) + 10
    cells = np.zeros((ncx, ncy), bool)
    overlapping = 0
    for i in range(n):
        ci = min(max(int(Q[i, 0]) // int(gx), 0), ncx - 1)
        cj = min(max(int(Q[i, 1]) // int(gy), 0), ncy - 1)
        if cells[ci, cj]:
            found = False
            for t in range(1, 5):
                for s in range(t + 1):
                    ci = min(max(0, ci + t), ncx - 1)
                    cj = min(max(0, cj + s), ncy - 1)
                    if not cells[ci, cj]:
                        found = True
                        break
                    ci = min(max(0, ci - t), ncx - 1)
                    cj = min(max(0, cj - s), ncy - 1)
                    if not cells[ci, cj]:
                        found = True
                        break
                if found:
                    break
        Q[i] = (ci * gx, cj * gy)
        if cells[ci, cj]:
            overlapping += 1
            Q[i, 0] += rng.integers(0, int(maxw))
            Q[i, 1] += rng.integers(0, int(maxh))
        cells[ci, cj] = True
    if overlapping:
        print(f"\tThere are {overlapping} overlapping nodes, "
              "(you may want to increase the height/width)")
    yield Q


GEM_BATCH_INSERT = 1000   # above this many nodes, insert breadth-first layers at once


def _gem_batch_insert(snap, rng, pos, elen):
    """Fast GEM insertion for large graphs: place each BFS layer at once, every
    node at the mean of its already-placed neighbors plus jitter (new
    components start at random spots). The arrangement phase then refines."""
    n = snap.n
    placed = np.zeros(n, bool)
    spread = elen * math.sqrt(n)
    order = np.argsort(-snap.degree, kind="stable")
    for root in order:
        if placed[root]:
            continue
        pos[root] = rng.uniform(-spread, spread, 2) if placed.any() else 0.0
        placed[root] = True
        frontier = np.array([root])
        while len(frontier):
            nbrs = np.unique(np.concatenate([snap.neighbors(int(v)) for v in frontier]))
            new = nbrs[~placed[nbrs]]
            if not len(new):
                break
            for v in new.tolist():
                nb = snap.neighbors(v)
                nb = nb[placed[nb]]
                pos[v] = pos[nb].mean(0)
            pos[new] += rng.uniform(-elen, elen, (len(new), 2))
            placed[new] = True
            frontier = new
            yield (pos - pos.min(0)) * 0.25


_SGD_MAX = 3000   # all-pairs distances are k x k; larger components need the sparse variant


def _round_robin(k):
    """Every pair of 0..k-1 exactly once, as k-1 (or k) rounds of disjoint pairs
    (the circle method). Returns two (rounds, k//2) index arrays; a dummy -1
    pads an odd k."""
    m = k + (k % 2)
    ids = np.arange(m)
    ids[ids == k] = -1
    rest = ids[1:]
    A, B = [], []
    for r in range(m - 1):
        row = np.concatenate([[ids[0]], np.roll(rest, r)])
        A.append(row[: m // 2])
        B.append(row[::-1][: m // 2])
    return np.array(A), np.array(B)


def _sgd2_gen(snap, comps, dists, rng, iters, eps, unit):
    """Stress layout by stochastic gradient descent: Zheng, Pawar & Goodman,
    "Graph Drawing by Stochastic Gradient Descent" (IEEE TVCG 2019), after
    s_gd2's layout.cpp. Each pair (i, j) at graph distance d moves both nodes
    toward being d apart, by a step mu = min(eta / d^2, 1); eta anneals
    exponentially from d_max^2 down to eps. Each epoch visits every pair once,
    in shuffled rounds of disjoint pairs, so a round is applied at once and
    still matches the one-pair-at-a-time update exactly. Random start; yields
    after each epoch, with the components packed side by side."""
    jobs = []
    for comp, D in zip(comps, dists):
        k = len(comp)
        X = rng.random((k, 2)) * max(float(D[np.isfinite(D)].max()), 1.0)
        A = B = etas = None
        if k > 1:
            A, B = _round_robin(k)
            off = D[np.triu_indices(k, 1)]
            off = off[np.isfinite(off) & (off > 0)]
            w_min, w_max = 1.0 / off.max() ** 2, 1.0 / off.min() ** 2
            lam = math.log((1.0 / w_min) / (eps / w_max)) / max(iters - 1, 1)
            etas = (1.0 / w_min) * np.exp(-lam * np.arange(iters))
        jobs.append((np.asarray(comp), X, D, A, B, etas, snap.fixed[comp]))
    P = snap.pos.copy()

    def place():
        for comp, X, *_ in jobs:
            P[comp] = X * unit - snap.size[comp] / 2
        if len(jobs) == 1:
            return P.copy()
        keep, snap.pos = snap.pos, P
        try:
            return _binpack_positions(snap, False)
        finally:
            snap.pos = keep

    for t in progress_range(iters, "epochs"):
        for comp, X, D, A, B, etas, fixed in jobs:
            if A is None:
                continue
            perm = rng.permutation(len(comp))   # who meets whom in each round
            for r in rng.permutation(len(A)):
                pa, pb = A[r], B[r]
                ok = (pa >= 0) & (pb >= 0)
                i, j = perm[pa[ok]], perm[pb[ok]]
                d = D[i, j].astype(float)
                live = np.isfinite(d) & (d > 0)
                i, j, d = i[live], j[live], d[live]
                mu = np.minimum(etas[t] / (d * d), 1.0)
                diff = X[i] - X[j]
                mag = np.maximum(np.hypot(diff[:, 0], diff[:, 1]), 1e-9)
                step = (mu * (mag - d) / (2 * mag))[:, None] * diff
                # a pinned node stays put and its partner takes the whole step
                fi, fj = fixed[i][:, None], fixed[j][:, None]
                X[i] -= np.where(fi, 0.0, np.where(fj, 2.0, 1.0) * step)
                X[j] += np.where(fj, 0.0, np.where(fi, 2.0, 1.0) * step)
        yield place()


def _fcose_spectral(hops, k, sep, samples, rng):
    """fCoSE's spectral draft (spectral.js): greedy max-min pivots, the squared
    pivot distances C (n x s), a regularized inverse of their s x s
    intersection, and the top two eigenvectors of Gamma C INV C^T Gamma
    (Gamma centers), solved through the small s x s problem."""
    s = min(samples, k)
    piv = [int(rng.integers(k))]
    rows = [hops(piv[0])]
    mind = rows[0].copy()
    for _ in range(s - 1):
        nxt = int(np.argmax(mind))
        piv.append(nxt)
        rows.append(hops(nxt))
        mind = np.minimum(mind, rows[-1])
    C = (np.stack(rows, 1) * sep) ** 2
    PHI = C[piv, :].T
    U, S, Vt = np.linalg.svd(PHI)
    max_s = S[0] ** 3
    sig = np.where(S > 0, S / (S * S + max_s / np.maximum(S * S, 1e-300)), 0.0)
    INV = Vt.T @ np.diag(sig) @ U.T
    A = C - C.mean(0)                        # Gamma C
    B = INV @ A.T                            # INV C^T Gamma
    vals, vecs = np.linalg.eig(B @ A)
    order = np.argsort(-np.abs(vals))[:2]
    X = np.zeros((k, 2))
    for c, o in enumerate(order):
        v = np.real(A @ vecs[:, o])
        nv = np.linalg.norm(v)
        if nv > 0:
            X[:, c] = v / nv * math.sqrt(abs(np.real(vals[o])))
    return X


_FCOSE_PAIRS = 3_000_000     # nearby node pairs per spring step: ~10 arrays of this length are made each step
_FCOSE_BATCH = 20_000        # nodes laid out together in one spring run


def _fcose_gen(snap, comps, rng, opts):
    """fCoSE (Balci & Dogrusoz, IEEE TVCG 2022), after cytoscape.js-fcose 2.2 and
    cose-base 2.2 / layout-base 2.0: a spectral draft per component, then CoSE's spring embedder run
    incrementally from it -- clipped edge springs toward the ideal length,
    repulsion between nodes closer than 2 x ideal length (found with a grid
    rebuilt every 10 steps), overlap separation, gravity toward the center for
    nodes outside 3.8 x the graph's estimated size, and the cooling schedule
    of CoSELayout.tick. Components are packed side by side."""
    L = opts["ideal"]
    jobs = []
    indptr, ind = snap.csr
    for comp in comps:
        comp = np.asarray(comp)
        k = len(comp)
        hops = lambda i, comp=comp: _bfs_hops(indptr, ind, snap.n, [comp[i]])[0, comp].astype(float)
        X = _fcose_spectral(hops, k, opts["sep"], opts["samples"], rng) if k > 2 else \
            np.array([[0.0, 0.0], [snap.size[comp[0], 0] / 2 + snap.size[comp[-1], 0] / 2 + L, 0.0]])[:k]
        fixed = snap.fixed[comp]
        if fixed.any():                     # line the draft up with the pinned nodes
            X += (snap.pos[comp][fixed] + snap.size[comp][fixed] / 2).mean(0) - X[fixed].mean(0)
            X[fixed] = snap.pos[comp][fixed] + snap.size[comp][fixed] / 2
        jobs.append((comp, X))
    P = snap.pos.copy()
    pinned = snap.fixed.any()

    def place():
        for comp, X in jobs:
            P[comp] = X - snap.size[comp] / 2
        if len(jobs) == 1 or pinned:
            return P.copy()
        keep, snap.pos = snap.pos, P
        try:
            return _binpack_positions(snap, False)
        finally:
            snap.pos = keep

    yield place()
    if opts["quality"] == "draft":
        return
    shown = time.monotonic()
    # components with the same schedule (step count, starting temperature) run together, up to
    # _FCOSE_BATCH nodes at a time: dic28's ~4,500 small pieces one by one took minutes of overhead
    groups = {}
    for job in jobs:
        k = len(job[0])
        if k >= 2:
            init = opts["energy"]
            if k > 1000:
                init = max(init * 0.33, init - (k - 1000) / 4000 * init * (1 - 0.33))
            groups.setdefault((max(k * 5, opts["iterations"]), init), []).append(job)
    for (max_it, cool0), members in groups.items():
        batch, size = [], 0
        for job in members + [None]:
            if job is not None and (not batch or size + len(job[0]) <= _FCOSE_BATCH):
                batch.append(job)
                size += len(job[0])
                continue
            for P_ in _fcose_springs(snap, batch, opts, max_it, cool0):
                if time.monotonic() - shown > 0.2:   # place() packs every component: not each step
                    shown = time.monotonic()
                    yield place()
            batch, size = ([job], len(job[0])) if job is not None else ([], 0)
    yield place()


def _fcose_springs(snap, batch, opts, max_it, cool):
    """CoSE's spring embedder on several components at once (same schedule): nodes carry their
    component's number, so the grid, gravity and the stopping test stay per component and nodes
    of different components never meet. Writes each job's X in place; yields every 10 steps."""
    L = opts["ideal"]
    comps = [np.asarray(c) for c, _ in batch]
    nodes = np.concatenate(comps)
    sizes = np.array([len(c) for c in comps])
    m = len(comps)
    cid = np.repeat(np.arange(m), sizes)
    offs = np.concatenate([[0], np.cumsum(sizes)])
    X = np.concatenate([x for _, x in batch]).astype(float)
    loc = np.full(snap.n, -1, np.intp)
    loc[nodes] = np.arange(len(nodes))
    src, dst = snap.src, snap.dst
    keep_e = (loc[src] >= 0) & (loc[dst] >= 0) & (src != dst)
    ea, eb = loc[src[keep_e]], loc[dst[keep_e]]
    same = cid[ea] == cid[eb]
    ea, eb = ea[same], eb[same]
    half = snap.size[nodes] / 2
    free = ~snap.fixed[nodes]
    est = np.bincount(cid, half.sum(1), m) / np.sqrt(sizes)    # sum of (w + h) / 2, over sqrt(n), per component
    rng_rep = 2 * L
    init, final, max_disp = opts["energy"], 0.04, 100.0
    max_cycle = max_it / 100
    threshold = (3.0 * L / 100) * sizes
    old_total = np.zeros(m)
    total_now = np.zeros(m)
    live = np.ones(m, bool)
    cycle = 0
    pa = pb = None

    def write_back():
        for i, (_, x) in enumerate(batch):
            x[:] = X[offs[i]:offs[i + 1]]

    def per_comp(fn, v):                 # per-component min/max of node values (components are contiguous)
        return fn.reduceat(v, offs[:-1], axis=0)

    def add(idx, f):                     # F[idx] += f with repeats; ufunc.at is many times slower
        F[:, 0] += np.bincount(idx, f[:, 0], len(F))
        F[:, 1] += np.bincount(idx, f[:, 1], len(F))

    for it in range(1, max_it + 1):
        progress(it, max_it, "iterations")
        if it % 100 == 0:
            osc = it > max_it / 3 and np.abs(total_now - old_total) < 2
            live &= ~((total_now < threshold) | osc)
            if not live.any():
                break
            old_total = total_now
            cycle += 1
            adj = cycle if opts["quality"] != "proof" else 1
            cool = max(init - cycle ** (math.log(100 * max(init - final, 1e-9)) / math.log(max(max_cycle, 1.0001))) / 100 * adj, final)
        if pa is None or it % 10 == 1:          # neighbor grid, as in FDLayout.updateGrid
            cell = np.floor((X - per_comp(np.minimum, X)[cid]) / rng_rep).astype(np.int64)
            key = cid.astype(np.int64) * 10 ** 13 + cell[:, 0] * 1_000_003 + cell[:, 1]   # int64: the browser's intp is 32-bit
            buckets = {}
            for i, kk in enumerate(key.tolist()):
                buckets.setdefault(kk, []).append(i)
            near = np.zeros(m, np.int64)
            for kk, mem in buckets.items():
                near[kk // 10 ** 13] += len(mem) * (len(mem) - 1) // 2 + sum(
                    len(mem) * len(buckets.get(kk + dx * 1_000_003 + dy, ()))
                    for dx, dy in ((1, -1), (1, 0), (1, 1), (0, 1)))
            crowded = live & (near > _FCOSE_PAIRS)       # a crowded draft (dic28's 26k-node piece: ~80M pairs, GBs)
            for i in np.flatnonzero(crowded):
                print(f"fcoseLayout: a component of {sizes[i]:,} nodes is too crowded for the spring step "
                      f"({near[i]:,} nearby pairs); it keeps the spectral draft")
            live &= ~crowded
            if not live.any():
                break
            A, B = [], []
            for kk, mem in buckets.items():
                if not live[kk // 10 ** 13]:
                    continue
                for dx, dy in ((0, 0), (1, -1), (1, 0), (1, 1), (0, 1)):
                    other = buckets.get(kk + dx * 1_000_003 + dy)
                    if other is None:
                        continue
                    if (dx, dy) == (0, 0):
                        mm = np.array(mem)
                        ii, jj = np.triu_indices(len(mm), 1)
                        A.append(mm[ii]); B.append(mm[jj])
                    else:
                        mm, o = np.array(mem), np.array(other)
                        A.append(np.repeat(mm, len(o))); B.append(np.tile(o, len(mm)))
            pa = np.concatenate(A) if A else np.zeros(0, np.intp)
            pb = np.concatenate(B) if B else np.zeros(0, np.intp)
        F = np.zeros((len(X), 2))
        # springs, between the node borders (edge.updateLength's clipping points)
        if len(ea):
            d = X[eb] - X[ea]
            ln = np.hypot(d[:, 0], d[:, 1])
            ok = ln > 0
            u = d[ok] / ln[ok, None]
            clip = _rect_clip(half[ea[ok]], u) + _rect_clip(half[eb[ok]], u)
            length = ln[ok] - clip
            stretched = length > 0                  # overlapping ends: no spring
            f = (opts["elastic"] * (length - L))[:, None] * u
            f[~stretched] = 0
            add(ea[ok], f)
            add(eb[ok], -f)
        # repulsion between neighbors in the grid
        if len(pa):
            d = X[pb] - X[pa]
            ox = half[pa, 0] + half[pb, 0] - np.abs(d[:, 0])
            oy = half[pa, 1] + half[pb, 1] - np.abs(d[:, 1])
            over = (ox > 0) & (oy > 0)
            gapx, gapy = np.maximum(-ox, 0), np.maximum(-oy, 0)
            close = over | ((gapx <= rng_rep) & (gapy <= rng_rep))
            f = np.zeros_like(d)
            if over.any():
                f[over] = _separation(X[pa[over]], X[pb[over]], half[pa[over]], half[pb[over]], L / 2)
            # apart: inverse-square on the clipped distance, at least MIN_REPULSION_DIST per axis
            ap = close & ~over
            dd = d[ap]
            ln = np.maximum(np.hypot(dd[:, 0], dd[:, 1]), 1e-9)
            u = dd / ln[:, None]
            cl = ln - _rect_clip(half[pa[ap]], u) - _rect_clip(half[pb[ap]], u)
            vx = u[:, 0] * cl
            vy = u[:, 1] * cl
            mn = L / 10
            vx = np.where(np.abs(vx) < mn, np.where(vx >= 0, 1, -1) * mn, vx)
            vy = np.where(np.abs(vy) < mn, np.where(vy >= 0, 1, -1) * mn, vy)
            d2 = vx * vx + vy * vy
            mag = opts["repulsion"] / d2
            dn = np.sqrt(d2)
            f[ap, 0] = mag * vx / dn
            f[ap, 1] = mag * vy / dn
            add(pa, -f)
            add(pb, f)
        # gravity toward the center of each component's bounding box, beyond the gravity range
        c = ((per_comp(np.minimum, X - half) + per_comp(np.maximum, X + half)) / 2)[cid]
        dc = X - c
        reach = (est * opts["gravity_range"])[cid]
        out = ((np.abs(dc[:, 0]) + half[:, 0]) > reach) | ((np.abs(dc[:, 1]) + half[:, 1]) > reach)
        F[out] -= opts["gravity"] * dc[out]
        disp = np.clip(cool * F, -cool * max_disp, cool * max_disp)
        disp[~free | ~live[cid]] = 0
        X += disp
        total_now = np.bincount(cid, np.abs(disp).sum(1), m)
        if it % 10 == 0:
            write_back()
            yield
    write_back()


def _separation(ca, cb, ha, hb, buffer):
    """IGeometry.calcSeparationAmount for overlapping rectangles (centers ca, cb,
    half sizes ha, hb), as the repulsion force on b (a gets the opposite):
    2 x the amount, times childrenConstant 1/2 for simple nodes."""
    la, ra, lb, rb = ca - ha, ca + ha, cb - hb, cb + hb
    ov = np.minimum(ra, rb) - np.maximum(la, lb)
    a_in = (la <= lb) & (ra >= rb)                     # b inside a along that axis
    b_in = ~a_in & (lb <= la) & (rb >= ra)
    ov = ov + np.where(a_in, np.minimum(lb - la, ra - rb), 0.0) + np.where(b_in, np.minimum(la - lb, rb - ra), 0.0)
    d = cb - ca
    same = (d[:, 0] == 0) & (d[:, 1] == 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = np.where(same, 1.0, np.abs(d[:, 1] / d[:, 0]))
        move_y = slope * ov[:, 0]
        move_x = ov[:, 1] / slope
    x_first = ov[:, 0] < move_x
    move_x = np.where(x_first, ov[:, 0], move_x)
    move_y = np.where(x_first, move_y, ov[:, 1])
    direction = np.where(ca < cb, -1.0, 1.0)            # decideDirectionsForOverlappingNodes
    amount = -direction * (np.stack([move_x, move_y], 1) / 2 + buffer)
    return amount


def _rect_clip(half, u):
    """Distance from a rectangle's center to its border along unit vectors u."""
    with np.errstate(divide="ignore"):
        tx = np.where(np.abs(u[:, 0]) > 1e-12, half[:, 0] / np.abs(u[:, 0]), np.inf)
        ty = np.where(np.abs(u[:, 1]) > 1e-12, half[:, 1] / np.abs(u[:, 1]), np.inf)
    return np.minimum(tx, ty)


def _gem_gen(snap, rng):
    """GEM.java (Frick, Ludwig, Mehldau): insertion + arrangement phases.

    The arrangement phase updates all nodes simultaneously per round (the
    original moved one random node at a time) so it vectorizes.
    """
    n = snap.n
    if n == 0:
        return
    ELEN = 128.0
    ELENSQR = ELEN * ELEN
    MAXATTRACT = 1048576.0
    outdeg = (np.bincount(snap.src, minlength=n)
              + np.bincount(snap.dst[~snap.directed], minlength=n)).astype(float)
    pr = snap.pairs
    a, b = pr[:, 0], pr[:, 1]
    pos = np.zeros((n, 2))
    heat = np.zeros(n)
    pimp = np.zeros((n, 2))
    rot_dir = np.zeros(n)
    mass = outdeg.copy()
    st = {"temperature": 0.0, "center": np.zeros(2), "osc": 0.0, "rot": 0.0, "maxtemp": 0.0}

    def init(starttemp):
        heat[:] = np.trunc(starttemp * ELEN)
        st["temperature"] = float((heat ** 2).sum())
        pimp[:] = 0
        rot_dir[:] = 0
        mass[:] = 1 + mass / 3
        st["center"] = pos.sum(0)

    def displace(idx, imp):
        nz = (imp != 0).any(1)
        idx, imp = idx[nz], imp[nz]
        if not len(idx):
            return
        big = np.abs(imp).max(1) / 16384
        imp[big > 1] /= np.floor(big[big > 1])[:, None]
        t = np.floor(heat[idx])
        imp = imp * (t / np.hypot(imp[:, 0], imp[:, 1]))[:, None]
        pos[idx] += imp
        st["center"] = st["center"] + imp.sum(0)
        prev = pimp[idx]
        nrm = t * np.floor(np.hypot(prev[:, 0], prev[:, 1]))
        m = nrm > 0
        if m.any():
            i2, t0, im, pv, nr = idx[m], t[m], imp[m], prev[m], nrm[m]
            # GEM keeps heats as integers (Java int arithmetic truncates)
            t1 = np.trunc(t0 + t0 * st["osc"] * (im * pv).sum(1) / nr)
            t1 = np.minimum(t1, st["maxtemp"])
            rot_dir[i2] += st["rot"] * (im[:, 0] * pv[:, 1] - im[:, 1] * pv[:, 0]) / nr
            t1 = np.trunc(t1 - t1 * np.abs(rot_dir[i2]) / n)
            t1 = np.maximum(t1, 2)
            st["temperature"] += float((t1 * t1).sum() - (t0 * t0).sum())
            heat[i2] = t1
        pimp[idx] = imp

    def view():
        lo = pos.min(0)
        return (pos - lo) * 0.25   # Rescale.rescalePositions(.25, pad 0)

    def _gem_insert_each():
        inval = np.zeros(n, np.intp)
        deg = snap.degree
        v = int(np.argmax(deg))   # start at a well-connected node
        inval[v] = -1
        shake = int(0.2 * ELEN)
        for i in range(n):
            if inval.min() < 0:
                v = int(np.argmin(inval))
            else:
                v = int(np.argmax(inval == 0))
            inval[v] = 1
            nb = snap.neighbors(v)
            inval[nb[inval[nb] <= 0]] -= 1
            pos[v] = 0
            if i == 0:
                continue
            ins_nb = nb[inval[nb] > 0]
            if len(ins_nb):
                pos[v] = pos[ins_nb].sum(0)
                if len(ins_nb) > 1:
                    pos[v] = np.trunc(pos[v] / len(ins_nb))
            inserted = inval > 0
            for _ in range(10):
                if heat[v] <= 0.05 * ELEN:
                    break
                p = pos[v]
                imp = rng.integers(-shake, shake + 1, 2).astype(float)
                imp += (st["center"] / n - p) * mass[v] * 0.05
                d = p - pos[inserted]
                d2 = (d * d).sum(1)
                ok = d2 > 0
                imp += (d[ok] * (ELENSQR / d2[ok])[:, None]).sum(0)
                d = p - pos[ins_nb]
                w = np.minimum((d * d).sum(1) / mass[v], MAXATTRACT)
                imp -= (d * (w / ELENSQR)[:, None]).sum(0)
                displace(np.array([v]), imp[None, :])
            if i % 64 == 0:
                yield view()

    # ---- insert phase ----
    init(0.3)
    st["osc"], st["rot"], st["maxtemp"] = 0.4, 0.5, 1.0 * ELEN
    if n > GEM_BATCH_INSERT:
        yield from _gem_batch_insert(snap, rng, pos, ELEN)
        st["center"] = pos.sum(0)
    else:
        yield from _gem_insert_each()
    # ---- arrange phase ----
    init(1.0)
    st["osc"], st["rot"], st["maxtemp"] = 0.4, 0.9, 1.5 * ELEN
    stop_temp = 0.02 * 0.02 * ELENSQR * n
    stop_iter = 3 * n * n
    iteration = 0
    allidx = np.arange(n)
    shake = int(0.3 * ELEN)
    rounds = 0
    max_rounds = min(3 * n, 1000)   # stop_iteration is 3n^2 single-node moves
    while st["temperature"] > stop_temp and iteration < stop_iter and rounds < max_rounds:
        imp = rng.integers(-shake, shake + 1, (n, 2)).astype(float)
        imp += (st["center"] / n - pos) * (mass * 0.1)[:, None]
        imp += ELENSQR * _repulsion(pos, 2)
        if len(a):
            d = pos[a] - pos[b]
            d2 = (d * d).sum(1)
            wa = np.minimum(d2 / mass[a], MAXATTRACT) / ELENSQR
            wb = np.minimum(d2 / mass[b], MAXATTRACT) / ELENSQR
            imp[:, 0] -= np.bincount(a, d[:, 0] * wa, minlength=n) - np.bincount(b, d[:, 0] * wb, minlength=n)
            imp[:, 1] -= np.bincount(a, d[:, 1] * wa, minlength=n) - np.bincount(b, d[:, 1] * wb, minlength=n)
        displace(allidx, imp)
        iteration += n
        rounds += 1
        yield view()
    yield view()


# --------------------------------------------------------------------------
# JUNG layouts
# --------------------------------------------------------------------------

def _jung_start(snap, rng):
    """JUNG layouts start from random positions in the 1000x1000 area
    (fixed nodes stay where they are)."""
    P = rng.random((snap.n, 2)) * BOX
    P[snap.fixed] = snap.pos[snap.fixed]
    return P


def _jfr_gen(snap, rng, max_iter=700):
    """JUNG FRLayout: attraction d^2/k, repulsion k^2/d, cooling temperature."""
    n = snap.n
    if n == 0:
        return
    W = H = BOX
    mov = ~snap.fixed
    P = _jung_start(snap, rng)
    fc = math.sqrt(W * H / n)
    ac, rc = 0.75 * fc, 0.75 * fc
    temp = W / 10
    eps = 1e-6
    a, b = snap.src, snap.dst
    border = W / 50
    it = 0
    while it < max_iter and temp >= 1.0 / max(W, H):
        it += 1
        D = rc * rc * _repulsion(P, 2)
        d = P[a] - P[b]
        ln = np.maximum(np.hypot(d[:, 0], d[:, 1]), eps)
        f = d * (ln / ac)[:, None]
        D -= _accumulate(n, a, b, f)
        dl = np.maximum(np.hypot(D[:, 0], D[:, 1]), eps)
        step = D / dl[:, None] * np.minimum(dl, temp)[:, None]
        step[~mov] = 0
        P = P + step
        for k, size in ((0, W), (1, H)):
            lo = P[:, k] < border
            hi = P[:, k] > size - border
            lo &= mov
            hi &= mov
            P[lo, k] = border + rng.random(int(lo.sum())) * border * 2
            P[hi, k] = size - border - rng.random(int(hi.sum())) * border * 2
        temp *= 1.0 - it / max_iter
        yield P


def _jspring_gen(snap, iters, rng, P=None, ylock=None, tol=0.05):
    """JUNG SpringLayout (stretch 0.7, repulsion range 100, length 30)."""
    n = snap.n
    W = H = BOX
    mov = ~snap.fixed
    if P is None:
        P = _jung_start(snap, rng)
    a, b = snap.src, snap.dst
    deg = (np.bincount(a, minlength=n) + np.bincount(b, minlength=n)).astype(float)
    stretch = 0.70 ** np.maximum(deg[a] + deg[b] - 2, 0)
    vel = np.zeros((n, 2))
    calm = 0
    for _ in progress_range(iters, "iterations"):
        vel /= 4
        d = P[a] - P[b]
        ln = np.hypot(d[:, 0], d[:, 1])
        ln[ln == 0] = 0.0001
        f = (1 / 3) * (30.0 - ln) / ln * stretch
        edge = _accumulate(n, a, b, d * f[:, None])
        R, co = _repulsion(P, 4, cutoff=100.0, coincident=True)
        if co.any():
            R[co] += rng.random((int(co.sum()), 2))
        rl = np.hypot(R[:, 0], R[:, 1])
        ok = rl > 0
        R[ok] *= (2.0 / rl[ok])[:, None]
        vel += R + edge
        step = np.clip(vel, -5, 5)
        step[~mov] = 0
        if ylock is not None:
            step[:, 1] = 0
        P = P + step
        P[mov] = np.clip(P[mov], 0, [W, H])
        yield P
        calm = calm + 1 if _mean_move(step, mov) < tol else 0
        if calm >= 20:
            break


def _isom_gen(snap, rng, max_epoch=2000):
    """JUNG ISOMLayout (Meyer's self-organizing map)."""
    n = snap.n
    if n == 0:
        return
    W = H = BOX
    mov = ~snap.fixed
    P = _jung_start(snap, rng)
    indptr, ind = snap.csr
    radius, min_radius, rct = 5, 1, 100
    adaption = initial = 0.9
    for epoch in progress_range(max_epoch, "epochs"):
        t = rng.random(2) * (W, H)
        d = P - t
        win = int(np.argmin((d * d).sum(1)))
        dist = np.full(n, -1, np.intp)
        dist[win] = 0
        frontier = np.array([win])
        level = 0
        reached = [frontier]
        while level < radius and len(frontier):
            level += 1
            nb = _expand(indptr, ind, frontier)[1]
            nb = np.unique(nb[dist[nb] < 0])
            dist[nb] = level
            frontier = nb
            reached.append(nb)
        idx = np.concatenate(reached)
        idx = idx[mov[idx]]
        if len(idx):
            f = adaption / (2.0 ** dist[idx])
            P = P.copy()
            P[idx] += f[:, None] * (t - P[idx])
        e = epoch + 1
        adaption = max(0.0, math.exp(-2.0 * e / max_epoch) * initial)
        if radius > min_radius and e % rct == 0:
            radius -= 1
        yield P


class _KK:
    """Kamada-Kawai energy with incrementally maintained gradients.

    D holds graph distances (any dtype, > 0 off the diagonal); spring length
    is unit * D and stiffness 1/D^2.
    """

    def __init__(self, P, D, unit):
        self.P = np.array(P, float)
        self.D = D
        self.unit = float(unit)
        k = len(P)
        self.G = np.zeros((k, 2))
        step = max(1, _BLOCK // max(k, 1))
        for s in range(0, k, step):
            rows = slice(s, s + step)
            Dr = D[rows].astype(float)
            dx = self.P[rows, 0, None] - self.P[None, :, 0]
            dy = self.P[rows, 1, None] - self.P[None, :, 1]
            dist = np.maximum(np.hypot(dx, dy), 1e-9)
            with np.errstate(divide="ignore", invalid="ignore"):
                c = np.where(Dr > 0, (1 - self.unit * Dr / dist) / (Dr * Dr), 0.0)
            self.G[rows, 0] = (c * dx).sum(1)
            self.G[rows, 1] = (c * dy).sum(1)

    def _col(self, m):
        d = self.D[:, m].astype(float)
        ok = d > 0
        kk = np.zeros_like(d)
        kk[ok] = 1.0 / (d[ok] * d[ok])
        return kk, self.unit * d

    def energy(self):
        k = len(self.P)
        e = 0.0
        step = max(1, _BLOCK // max(k, 1))
        for s in range(0, k, step):
            Dr = self.D[s:s + step].astype(float)
            dx = self.P[s:s + step, 0, None] - self.P[None, :, 0]
            dy = self.P[s:s + step, 1, None] - self.P[None, :, 1]
            d2 = dx * dx + dy * dy
            ok = Dr > 0
            l = self.unit * Dr
            with np.errstate(divide="ignore", invalid="ignore"):
                t = np.where(ok, 0.5 / (Dr * Dr) * (d2 + l * l - 2 * l * np.sqrt(d2)), 0.0)
            e += float(t.sum())
        return e / 2

    def delta(self, m):
        return float(np.hypot(*self.G[m]))

    def newton(self, m):
        kk, l = self._col(m)
        d = self.P[m] - self.P
        dx, dy = d[:, 0], d[:, 1]
        dist = np.maximum(np.hypot(dx, dy), 1e-9)
        d3 = dist ** 3
        gx, gy = self.G[m]
        hxx = (kk * (1 - l * dy * dy / d3)).sum()
        hxy = (kk * l * dx * dy / d3).sum()
        hyy = (kk * (1 - l * dx * dx / d3)).sum()
        den = hxx * hyy - hxy * hxy
        if not den or not math.isfinite(den):
            return 0.0, 0.0
        sx = (hxy * gy - hyy * gx) / den
        sy = (hxy * gx - hxx * gy) / den
        if not (math.isfinite(sx) and math.isfinite(sy)):
            return 0.0, 0.0
        return sx, sy

    def move(self, m, new):
        kk, l = self._col(m)
        P = self.P

        def contrib(pm):
            d = P - pm
            dist = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
            c = kk * (1 - l / dist)
            return d * c[:, None]

        self.G -= contrib(P[m].copy())
        P[m] = new
        self.G += contrib(P[m])
        d = P[m] - P
        dist = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
        c = kk * (1 - l / dist)
        self.G[m] = (d * c[:, None]).sum(0)


def _pmds_embed(D, rng, pivots=100):
    """PivotMDS (Brandes & Pich): a classical-MDS embedding from a few BFS
    columns, scaled to fit the pivot distances. D: k x k graph distances."""
    k = len(D)
    p = min(pivots, k)
    piv = [int(rng.integers(k))]
    mind = D[piv[0]].astype(float)
    for _ in range(p - 1):                       # max-min pivot selection
        nxt = int(np.argmax(mind))
        piv.append(nxt)
        mind = np.minimum(mind, D[nxt])
    C = D[piv].T.astype(float) ** 2
    C = -0.5 * (C - C.mean(0) - C.mean(1)[:, None] + C.mean())
    _, V = np.linalg.eigh(C.T @ C)
    X = C @ V[:, -2:][:, ::-1]
    Dp = D[piv].T.astype(float)
    ok = Dp > 0
    dd = np.hypot(X[:, None, 0] - X[None, piv, 0], X[:, None, 1] - X[None, piv, 1])
    r = dd[ok] / Dp[ok]
    scale = r.sum() / max((r * r).sum(), 1e-12)
    return X * scale


def _stress_fast_gen(X, D, ei, ej, fixed, rng, iters=60, samples=48):
    """Kamada-Kawai energy (stress with weights 1/d^2) minimized by Jacobi
    stress-majorization steps over every edge plus a fresh random sample of
    other nodes per iteration (weights rescaled so the sample stands for all
    pairs). Linear per iteration; within a few percent of exact KK energy.

    X: k x 2 start (in distance units), D: k x k distances, (ei, ej): edges in
    both directions as local indices. Yields X after each iteration."""
    k = len(X)
    X = np.array(X, float)
    s = min(samples, k - 1)
    rows = np.arange(k)
    de = D[ei, ej].astype(float)
    ok = de > 0
    ei, ej, de = ei[ok], ej[ok], de[ok]
    we = 1.0 / (de * de)
    free = ~np.asarray(fixed, bool)
    for _ in progress_range(iters, "iterations"):
        J = rng.integers(0, k - 1, size=(k, s))
        J += J >= rows[:, None]                  # never sample yourself
        dj = D[rows[:, None], J].astype(float)
        with np.errstate(divide="ignore"):
            wj = np.where(dj > 0, (k - 1) / s / (dj * dj), 0.0)
        I = np.concatenate([np.repeat(rows, s), ei])
        Jall = np.concatenate([J.ravel(), ej])
        d = np.concatenate([dj.ravel(), de])
        w = np.concatenate([wj.ravel(), we])
        diff = X[I] - X[Jall]
        dist = np.maximum(np.hypot(diff[:, 0], diff[:, 1]), 1e-9)
        tx = X[Jall] + (d / dist)[:, None] * diff
        den = np.bincount(I, w, k)
        num = np.stack([np.bincount(I, w * tx[:, 0], k), np.bincount(I, w * tx[:, 1], k)], 1)
        upd = free & (den > 0)
        X[upd] = num[upd] / den[upd, None]
        yield X


def _local_edges(snap, comp):
    """Edges inside comp (both directions) as indices into comp."""
    loc = np.full(snap.n, -1, np.intp)
    loc[comp] = np.arange(len(comp))
    p = snap.pairs
    a, b = loc[p[:, 0]], loc[p[:, 1]]
    keep = (a >= 0) & (b >= 0)
    a, b = a[keep], b[keep]
    return np.concatenate([a, b]), np.concatenate([b, a])


def _guess_kk_gen(snap, width, height, budget_per_node=4):
    """KamadaGraphLayout.java: circle start, KK per component, rescale to box."""
    n = snap.n
    width, height = float(width), float(height)
    pad = 20
    P = snap.pos.copy()
    if n == 0:
        return
    r = min(width, height) / 2 - pad * 2
    ang = 2 * math.pi * np.arange(n) / n
    P[:, 0] = r * np.cos(ang) + width / 2
    P[:, 1] = r * np.sin(ang) + height / 2
    P[snap.fixed] = snap.pos[snap.fixed]
    yield P
    indptr, ind = snap.csr
    for comp in snap.components:
        if len(comp) < 2:
            continue
        comp = np.array(sorted(comp))
        D = _bfs_hops(indptr, ind, n, comp)[:, comp]
        diam = max(int(D.max()), 1)
        fixed = snap.fixed[comp]
        k = len(comp)
        if k > _KK_FAST:
            unit = min(width, height) / diam
            centre = np.array([width / 2, height / 2])
            rng = np.random.default_rng(0)
            X0 = (P[comp] - centre) / unit if fixed.any() else _pmds_embed(D, rng)
            for X in _stress_fast_gen(X0, D, *_local_edges(snap, comp), fixed, rng):
                Q = P.copy()
                Q[comp] = np.where(fixed[:, None], P[comp], X * unit + centre)
                yield Q
            P = Q
            continue
        kk = _KK(P[comp], D, min(width, height) / diam)
        eps = kk.energy() / k
        budget = max(5000, budget_per_node * k)
        sub = 0

        def maxdelta(kk=kk, fixed=fixed):
            dm = np.hypot(kk.G[:, 0], kk.G[:, 1])
            dm[fixed] = -1
            m = int(np.argmax(dm))
            return m, float(dm[m])

        m, dmax = maxdelta()
        while eps > 1 and sub < budget:
            rounds = 0
            while dmax > eps and sub < budget and rounds < 4 * k:
                rounds += 1
                cur = best = dmax
                stalled = 0
                for _ in range(50):
                    if cur <= eps or sub >= budget:
                        break
                    sx, sy = kk.newton(m)
                    if abs(sx) + abs(sy) < 1e-3:
                        break
                    kk.move(m, kk.P[m] + (sx, sy))
                    cur = kk.delta(m)
                    sub += 1
                    Q = P.copy()
                    Q[comp] = kk.P
                    yield Q
                    if cur < best * 0.99:
                        best, stalled = cur, 0
                    else:
                        stalled += 1
                        if stalled >= 3:
                            break
                last_m, last_d = m, dmax
                m, dmax = maxdelta()
                if dmax <= 0 or (m == last_m and dmax >= last_d * 0.99):
                    break   # the worst node cannot be improved at this epsilon
            eps -= eps / 4
        P = P.copy()
        P[comp] = kk.P
        yield P
    Q = _bbox_rescale(P, width, height)
    yield Q


def _jung_kk_gen(snap, rng, D, max_iter, exchange=True):
    """JUNG KKLayout / WeightedKK: move the worst node per iteration."""
    n = snap.n
    if n == 0:
        return
    W = H = BOX
    fixed = snap.fixed
    P = _jung_start(snap, rng)
    finite = np.isfinite(D) & (D >= 0) if D.dtype.kind == "f" else D >= 0
    diameter = float(D[finite].max()) if finite.any() else 0.0
    diameter = max(diameter, 1.0)
    Dm = np.where(finite, D, diameter + 1).astype(np.float32 if D.dtype.kind == "f" else np.int16)
    np.fill_diagonal(Dm, 0)
    Dm = np.where((Dm <= 0) & ~np.eye(n, dtype=bool), 1e-3, Dm) if Dm.dtype.kind == "f" else Dm
    unit = min(W, H) / diameter * 0.9
    if n > _KK_FAST:
        centre = np.array([W / 2, H / 2])
        X0 = (P - centre) / unit if fixed.any() else _pmds_embed(Dm, rng)
        p = snap.pairs
        ei = np.concatenate([p[:, 0], p[:, 1]])
        ej = np.concatenate([p[:, 1], p[:, 0]])
        for X in _stress_fast_gen(X0, Dm, ei, ej, fixed, rng):
            yield np.where(fixed[:, None], P, X * unit + centre)
        return
    kk = _KK(P, Dm, unit)
    EPS = 0.1
    gravity = not fixed.any()
    for _ in progress_range(max_iter, "iterations"):
        dm = np.hypot(kk.G[:, 0], kk.G[:, 1])
        dm[fixed] = 0
        pm = int(np.argmax(dm))
        maxd = float(dm[pm])
        if maxd <= 0:
            break
        best, stalled = maxd, 0
        for _ in range(100):
            sx, sy = kk.newton(pm)
            if abs(sx) + abs(sy) < 1e-3:
                break
            kk.move(pm, kk.P[pm] + (sx, sy))
            cur = kk.delta(pm)
            if cur < EPS:
                break
            # Newton can orbit without converging; JUNG then spent all 100 steps
            if cur < best * 0.99:
                best, stalled = cur, 0
            else:
                stalled += 1
                if stalled >= 3:
                    break
        if gravity:
            kk.P += np.array([W / 2, H / 2]) - kk.P.mean(0)
        if exchange and maxd < EPS and n <= 150:
            _kk_try_exchange(kk, fixed)
        yield kk.P.copy()


def _kk_try_exchange(kk, fixed):
    """Swap the first pair of vertices whose exchange lowers the energy."""
    P, D, unit = kk.P, kk.D.astype(float), kk.unit
    k = len(P)
    with np.errstate(divide="ignore", invalid="ignore"):
        K = np.where(D > 0, 1.0 / (D * D), 0.0)
    L = unit * D
    dist = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1])

    def f(Krow, Lrow, d):
        return 0.5 * Krow * (d * d + Lrow * Lrow - 2 * Lrow * d)

    for p in range(k - 1):
        if fixed[p]:
            continue
        base_p = f(K[p], L[p], dist[p])            # energy terms of p at its place
        for q in range(p + 1, k):
            if fixed[q]:
                continue
            mask = np.ones(k, bool)
            mask[[p, q]] = False
            old = base_p[mask].sum() + f(K[q], L[q], dist[q])[mask].sum()
            new = f(K[p], L[p], dist[q])[mask].sum() + f(K[q], L[q], dist[p])[mask].sum()
            if new < old:
                a, b = P[p].copy(), P[q].copy()
                kk.move(p, b)
                kk.move(q, a)
                return True
    return False


# --------------------------------------------------------------------------
# Layered layouts
# --------------------------------------------------------------------------

def _eades_dag(snap):
    """EadesGreedyDAG: orient every edge so the graph is acyclic.

    Undirected edges count in both directions (DirectionTransformer); arcs
    pointing backwards in the Eades ordering are reversed.  Returns unique
    arcs (u, v) as two int arrays, self-loops dropped.
    """
    n = snap.n
    s, t, dr = snap.src, snap.dst, snap.directed
    keep = s != t
    a = np.concatenate([s[keep], t[keep & ~dr]])
    b = np.concatenate([t[keep], s[keep & ~dr]])
    if len(a):
        key = np.unique(a.astype(np.int64) * n + b)
        a, b = key // n, key % n
    out_adj = [[] for _ in range(n)]
    in_adj = [[] for _ in range(n)]
    for u, v in zip(a.tolist(), b.tolist()):
        out_adj[u].append(v)
        in_adj[v].append(u)
    outd = [len(x) for x in out_adj]
    ind = [len(x) for x in in_adj]
    removed = [False] * n
    sinks = deque(i for i in range(n) if outd[i] == 0)
    sources = deque(i for i in range(n) if ind[i] == 0)
    heap = [(-(outd[i] - ind[i]), i) for i in range(n)]
    heapq.heapify(heap)
    s1, s2 = [], deque()
    left = n

    def remove(v):
        removed[v] = True
        for u in in_adj[v]:
            if not removed[u]:
                outd[u] -= 1
                if outd[u] == 0:
                    sinks.append(u)
                heapq.heappush(heap, (-(outd[u] - ind[u]), u))
        for w in out_adj[v]:
            if not removed[w]:
                ind[w] -= 1
                if ind[w] == 0:
                    sources.append(w)
                heapq.heappush(heap, (-(outd[w] - ind[w]), w))

    while left:
        while sinks:
            v = sinks.popleft()
            if removed[v] or outd[v] != 0:
                continue
            s2.appendleft(v)
            remove(v)
            left -= 1
        while sources:
            v = sources.popleft()
            if removed[v] or ind[v] != 0:
                continue
            s1.append(v)
            remove(v)
            left -= 1
        while left and heap:
            negd, v = heapq.heappop(heap)
            if removed[v] or -negd != outd[v] - ind[v]:
                continue
            s1.append(v)
            remove(v)
            left -= 1
            break
    order = s1 + list(s2)
    rank = np.empty(n, np.intp)
    rank[np.array(order, np.intp)] = np.arange(n)
    fwd = rank[a] < rank[b] if len(a) else np.zeros(0, bool)
    u = np.where(fwd, a, b)
    v = np.where(fwd, b, a)
    if len(u):
        key = np.unique(u.astype(np.int64) * n + v)
        u, v = key // n, key % n
    return u, v, order


def _longest_path_levels(n, u, v, order):
    """Level = longest path from a source; every arc goes to a higher level."""
    level = np.zeros(n, np.intp)
    preds = [[] for _ in range(n)]
    for x, y in zip(u.tolist(), v.tolist()):
        preds[y].append(x)
    for y in order:   # order is topological for the oriented arcs
        if preds[y]:
            level[y] = max(level[x] for x in preds[y]) + 1
    return level


def _dfs_level_lists(n, u, v, level, nlevels):
    """Nodes of each level in DFS preorder from the roots (GUESS fillLevels order)."""
    succ = [[] for _ in range(n)]
    indeg = np.zeros(n, np.intp)
    for x, y in zip(u.tolist(), v.tolist()):
        succ[x].append(y)
        indeg[y] += 1
    levels = [[] for _ in range(nlevels)]
    seen = np.zeros(n, bool)
    starts = [i for i in range(n) if indeg[i] == 0] + list(range(n))
    for r in starts:
        if seen[r]:
            continue
        stack = [r]
        while stack:
            x = stack.pop()
            if seen[x]:
                continue
            seen[x] = True
            levels[level[x]].append(x)
            stack.extend(reversed(succ[x]))
    return levels, succ


def _sugiyama_positions(snap, bends=False, bend_out=None):
    """Port of SugiyamaLayout (JGraph's Sugiyama as adapted by GUESS).

    With bends, arcs spanning several levels are routed through dummy
    vertices; if bend_out is a dict it receives {(u, v): [(x, y), ...]} with the
    dummies' center points, u/v being node indices of the (acyclic) arc."""
    n = snap.n
    P = snap.pos.copy()
    if n == 0:
        return P
    u, v, order = _eades_dag(snap)
    level = _longest_path_levels(n, u, v, order)
    L = int(level.max()) + 1
    total = n
    chains = {}
    if bends:   # chains of dummy vertices for arcs spanning several levels
        nu, nv = [], []
        lev = level.tolist()
        for x, y in zip(u.tolist(), v.tolist()):
            prev = x
            for lv in range(lev[x] + 1, lev[y]):
                lev.append(lv)
                nu.append(prev)
                nv.append(total)
                chains.setdefault((x, y), []).append(total)
                prev = total
                total += 1
            nu.append(prev)
            nv.append(y)
        u = np.array(nu, np.intp)
        v = np.array(nv, np.intp)
        level = np.array(lev, np.intp)
    levels, succ = _dfs_level_lists(total, u, v, level, L)
    # --- solveEdgeCrosses: running-average indicators, sorted per level ---
    ind_sum = np.zeros(total)
    ind_cnt = np.ones(total)
    for lv in levels:
        for k, x in enumerate(lv):
            ind_sum[x] = k
    for _ in range(100):
        moves = 0
        sweep = [(i, True) for i in range(L - 1)] + [(i, False) for i in range(L - 1, 0, -1)]
        for i, down in sweep:
            lv = levels[i]
            before = [ind_sum[x] / ind_cnt[x] for x in lv]
            lv.sort(key=lambda x: -(ind_sum[x] / ind_cnt[x]))
            moves += sum(1 for x, bv in zip(lv, before) if ind_sum[x] / ind_cnt[x] != bv)
            for x in reversed(lv):
                val = ind_sum[x] / ind_cnt[x]
                for y in succ[x]:
                    if (level[y] > i) if down else (level[y] < i):
                        ind_sum[y] += val
                        ind_cnt[y] += 1
        if moves == 0:
            break
    # --- moveToBarycenter with priorities ---
    prio = np.array([len(succ[x]) for x in range(total)])
    grid = np.zeros(total, np.intp)
    for lv in levels:
        for k, x in enumerate(lv):
            grid[x] = k
    area = max(len(lv) for lv in levels)

    def move(lv, idx, right, pr):
        st = 1 if right else -1
        chain = [idx]
        j = idx
        while True:
            if not (0 <= grid[lv[j]] + st < area):
                return False
            k = j + st
            if k < 0 or k >= len(lv):
                break
            if grid[lv[k]] != grid[lv[j]] + st:
                break
            if prio[lv[k]] >= pr:
                return False
            chain.append(k)
            j = k
        for c in chain:
            grid[lv[c]] += st
        return True

    for _ in range(100):
        moves = 0
        for i in list(range(1, L)) + list(range(L - 1, -1, -1)):
            lv = levels[i]
            for idx, x in enumerate(lv):
                nb = [y for y in succ[x] if level[y] != i]
                if not nb:
                    continue
                target = math.floor(sum(grid[y] for y in nb) / len(nb) + 0.5)
                right = target > grid[x]
                while target != grid[x] and move(lv, idx, right, prio[x]):
                    moves += 1
        if moves == 0:
            break
    # --- drawGraph on a 250 x 150 grid from the current top-left corner ---
    minx = math.floor(float(P[:, 0].min()))
    miny = math.floor(float(P[:, 1].min()))
    X = minx + 250.0 * grid
    Y = miny + 150.0 * level
    # --- shiftLayers: slide each layer (5px steps) to shorten its edges ---
    na = np.concatenate([u, v])
    nb_ = np.concatenate([v, u])
    layer_pairs = [(na[level[na] == i], nb_[level[na] == i]) for i in range(L)]

    def tension(i):
        pa, pb = layer_pairs[i]
        if not len(pa):
            return 0.0
        return float(np.hypot(X[pa] - X[pb], Y[pa] - Y[pb]).mean())

    members = [np.array(lv, np.intp) for lv in levels]

    def optimise(i):
        prev = tension(i)
        X[members[i]] += 5
        amt = 5.0
        right = tension(i)
        X[members[i]] -= 10
        amt -= 10
        left = tension(i)
        sign = -1.0 if left < right else 1.0
        for _ in range(100000):
            X[members[i]] += sign * 5
            amt += sign * 5
            cur = tension(i)
            if cur > prev:
                X[members[i]] -= sign * 5
                amt -= sign * 5
                break
            prev = cur
        return amt

    for i in range(L):
        amt = optimise(i)
        for j in range(i - 1, -1, -1):
            X[members[j]] += amt
    for i in range(L - 1, 0, -1):
        amt = optimise(i)
        for j in range(i + 1, L):
            X[members[j]] += amt
    P[:, 0] = X[:n]
    P[:, 1] = Y[:n]
    if bend_out is not None and chains:
        hw, hh = (np.median(snap.size, axis=0) / 2).tolist()
        for arc, ds in chains.items():
            bend_out[arc] = [(float(X[d]) + hw, float(Y[d]) + hh) for d in ds]
    return P


def _sugiyama2_positions(snap):
    """Port of Sugiyama2: tiers 200px apart, nodes spread by child counts."""
    n = snap.n
    P = snap.pos.copy()
    if n == 0:
        return P
    u, v, order = _eades_dag(snap)
    level = _longest_path_levels(n, u, v, order)
    L = int(level.max()) + 1
    levels, _ = _dfs_level_lists(n, u, v, level, L)
    # original used a fixed 200px width per tier; widen it so big tiers don't pile up
    comp_w = max(200.0, 2.0 * float(snap.size[:, 0].max()) * max(len(t) for t in levels))
    child_of = {}   # parent -> set of nodes it has an edge to (directed out or undirected)
    for s, t, dr in zip(snap.src.tolist(), snap.dst.tolist(), snap.directed.tolist()):
        child_of.setdefault(s, set()).add(t)
        if not dr:
            child_of.setdefault(t, set()).add(s)
    widths = snap.size[:, 0]
    major = 0.0
    for i in range(L):
        tier = levels[i]
        children = levels[i + 1] if i + 1 < L else None
        if children is not None:
            cset = set(children)
            counts = [len(child_of.get(p, set()) & cset) for p in tier]
            childless = sum(1 for c in counts if c == 0)
            prev = 0.0
            for p, c in zip(tier, counts):
                if childless == 0:
                    nsw = c / len(children) * comp_w
                else:
                    nsw = comp_w / (childless + len(children))
                minor = prev + nsw / 2
                P[p] = (minor - widths[p] / 2, major)
                prev += nsw
        else:
            for k, p in enumerate(tier):
                P[p] = ((k + 1) / (len(tier) + 1) * comp_w, major)
        major += 200
    return P


def _dag_gen(snap, rng, iters):
    """JUNG DAGLayout: spring layout with each node held on its level's line."""
    n = snap.n
    if n == 0:
        return
    u, v, order = _eades_dag(snap)
    level = _longest_path_levels(n, u, v, order)
    height = max(int(level.max()), 1)
    P = _jung_start(snap, rng)
    ys = level * BOX / (height * 1.3)
    mov = ~snap.fixed
    P[mov, 1] = ys[mov]
    yield P
    yield from _jspring_gen(snap, iters, rng, P=P, ylock=True)


# --------------------------------------------------------------------------
# MDS
# --------------------------------------------------------------------------

def _top_eigs(matvec, n, k, rng, steps=None):
    """Largest-algebraic eigenpairs of a symmetric operator (Lanczos, full reorth)."""
    m = min(n, steps or max(4 * k + 20, 60))
    Q = np.zeros((n, m + 1))
    alpha = np.zeros(m)
    beta = np.zeros(m)
    q = rng.standard_normal(n)
    q /= np.linalg.norm(q)
    Q[:, 0] = q
    used = m
    for j in range(m):
        w = matvec(Q[:, j])
        alpha[j] = Q[:, j] @ w
        w -= Q[:, :j + 1] @ (Q[:, :j + 1].T @ w)
        w -= Q[:, :j + 1] @ (Q[:, :j + 1].T @ w)
        nb = np.linalg.norm(w)
        if nb < 1e-10:
            used = j + 1
            break
        beta[j] = nb
        Q[:, j + 1] = w / nb
    T = np.diag(alpha[:used]) + np.diag(beta[:used - 1], 1) + np.diag(beta[:used - 1], -1)
    vals, vecs = np.linalg.eigh(T)
    order = np.argsort(vals)[::-1][:k]
    return vals[order], Q[:, :used] @ vecs[:, order]


def _mds_positions(snap, rng):
    """Port of SMDS: classical MDS of a matrix that is 1 everywhere except
    edge weights on edges; nodes without edges keep their positions."""
    n = snap.n
    P = snap.pos.copy()
    keep = snap.src != snap.dst
    a, b, w = snap.src[keep], snap.dst[keep], snap.weight[keep]
    if n < 2 or not len(a):
        return P, False
    # S = D^2 - 1 (non-zero only on edge pairs; last edge wins like dp[i][j] = w)
    key = np.minimum(a, b).astype(np.int64) * n + np.maximum(a, b)
    _, last = np.unique(key[::-1], return_index=True)
    sel = len(key) - 1 - last
    i, j, s = np.minimum(a, b)[sel], np.maximum(a, b)[sel], w[sel] ** 2 - 1.0
    present = np.zeros(n, bool)
    present[a] = True
    present[b] = True

    def center(x):
        return x - x.mean()

    if n <= 400:
        S = np.zeros((n, n))
        S[i, j] = s
        S[j, i] = s
        J = np.eye(n) - 1.0 / n
        B = -0.5 * J @ S @ J
        vals, vecs = np.linalg.eigh(B)
        order = np.argsort(vals)[::-1][:2]
        vals, vecs = vals[order], vecs[:, order]
    else:
        ii = np.concatenate([i, j])
        jj = np.concatenate([j, i])
        ss = np.concatenate([s, s])

        def matvec(x):
            y = center(x)
            return -0.5 * center(np.bincount(ii, ss * y[jj], minlength=n))

        vals, vecs = _top_eigs(matvec, n, 2, rng)
    if vals[0] < 1e-5:
        return P, True   # no structure: all weights equal
    vals = np.sqrt(np.where(vals < 1e-5, 0.0, vals))
    X = vecs * vals[None, :] * 1000.0
    P[present] = X[present]
    return P, False


def _pivot_mds(snap, rng, pivots=50):
    """Fallback for mdsLayout when every weight is equal: pivot MDS on hop counts."""
    n = snap.n
    indptr, ind = snap.csr
    k = min(n, pivots)
    piv = [int(np.argmax(snap.degree))]
    mind = None
    for _ in range(k - 1):
        d = _bfs_hops(indptr, ind, n, [piv[-1]])[0].astype(float)
        d[d < 0] = np.inf
        mind = d if mind is None else np.minimum(mind, d)
        cand = np.where(np.isfinite(mind), mind, -1)
        nxt = int(np.argmax(cand))
        if cand[nxt] <= 0:
            unreached = np.flatnonzero(~np.isfinite(mind))
            if not len(unreached):
                break
            nxt = int(unreached[0])
        piv.append(nxt)
    D = _bfs_hops(indptr, ind, n, piv).astype(float).T
    D[D < 0] = D.max() + 1
    C = D * D
    C = -0.5 * (C - C.mean(0) - C.mean(1)[:, None] + C.mean())
    U, S, _ = np.linalg.svd(C, full_matrices=False)
    X = U[:, :2] * S[:2]
    if len(snap.pairs):
        el = np.hypot(*(X[snap.pairs[:, 0]] - X[snap.pairs[:, 1]]).T)
        # nodes with the same hops to every pivot (a near-clique's) share a spot up to rounding:
        # their 1e-16 "edges" are not lengths, and scaling by them sent the rest to 1e18
        real = el > 1e-9 * max(float(np.ptp(X, 0).max()), 1e-300)
        med = float(np.median(el[real])) if real.any() else 1.0
        X *= 50.0 / med
    return X


# --------------------------------------------------------------------------
# Bin packing
# --------------------------------------------------------------------------

class _Rect:
    __slots__ = ("x", "y", "w", "h", "nodes", "ox", "oy")

    def __init__(self, x, y, w, h, nodes=None):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.nodes = nodes
        self.ox, self.oy = x, y

    @property
    def size(self):
        return self.w * self.h


_BINPACK_EXACT = 1000


def _binpack_positions(snap, rescale=True):
    """Port of BinPack: pack the bounding boxes of the weak components."""
    P = snap.pos.copy()
    comps = snap.components
    if len(comps) <= 1:
        return P
    sz = snap.size
    rects = []
    maxd = -math.inf
    for c in comps:
        c = np.array(c)
        lo = P[c].min(0) - 15
        hi = (P[c] + sz[c]).max(0) + 15
        r = _Rect(lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1], c)
        rects.append(r)
        maxd = max(maxd, (r.w - 30) * (r.h - 30) / len(c))
    rects.sort(key=lambda r: r.size)
    if rescale:
        seen = {}
        for r in reversed(rects):
            test = maxd * len(r.nodes) / r.size if r.size else 0
            if len(r.nodes) > 1 and test != 1 and test > 0 and math.isfinite(test):
                f = seen.setdefault(len(r.nodes), max(0.1, 1 + math.log(test)))
                P[r.nodes] = (r.x, r.y) + (P[r.nodes] - (r.x, r.y)) * f
                # the original scaled the box too, which could clip node boxes when
                # shrinking; re-measure so packed components never overlap
                c = r.nodes
                lo = P[c].min(0) - 15
                hi = (P[c] + sz[c]).max(0) + 15
                r.x, r.y, r.w, r.h = lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1]
                r.ox, r.oy = r.x, r.y
        rects.sort(key=lambda r: r.size)
    # shortcut: past _BINPACK_EXACT components the smaller ones go on shelves below (the exact packer is quadratic)
    order = rects[::-1]
    big, rest = order[:_BINPACK_EXACT], order[_BINPACK_EXACT:]
    avail = [_Rect(0.0, 0.0, sum(r.w for r in rects), sum(r.h for r in rects))]
    xc = yc = 0.0
    bottom = 0.0
    for k, tf in enumerate(big):
        best, bd = -1, math.inf
        for i in range(len(avail) - 1, -1, -1):
            t = avail[i]
            if tf.w <= t.w and tf.h <= t.h:
                d = math.hypot(xc - (t.x + tf.w / 2), yc - (t.y + tf.h / 2))
                if d < bd:
                    bd, best = d, i
        if best < 0:   # no room left (cannot happen in the original's tests); stack below
            tf.x, tf.y = 0.0, bottom
        else:
            bf = avail.pop(best)
            tf.x, tf.y = bf.x, bf.y
            avail.append(_Rect(bf.x + tf.w, bf.y, bf.w - tf.w, tf.h))
            avail.append(_Rect(bf.x, bf.y + tf.h, bf.w, bf.h - tf.h))
            avail.sort(key=lambda r: r.size)
        bottom = max(bottom, tf.y + tf.h)
        if k == 0:
            xc, yc = tf.w / 2, tf.h / 2
    if rest:
        width = max(max(r.x + r.w for r in big), math.sqrt(sum(r.size for r in rest)))
        x = shelf = 0.0
        for r in sorted(rest, key=lambda r: -r.h):   # tallest first, rows left to right
            if x > 0 and x + r.w > width:
                bottom, x, shelf = bottom + shelf, 0.0, 0.0
            r.x, r.y = x, bottom
            x += r.w
            shelf = max(shelf, r.h)
    for r in rects:
        P[r.nodes] += (r.x - r.ox, r.y - r.oy)
    return P


def _pull_components(snap, P):
    """Slide each smaller component straight toward the center of the largest,
    nearest first, until one more step would bring one of its nodes within a gap
    of a node already in place (the largest component's, or one moved before it).
    Collisions are checked on a grid of cells about a gap wide. Components with a
    fixed node stay; a component only ever moves closer."""
    comps = snap.components
    if len(comps) <= 1:
        return P
    P = np.array(P, float, copy=True)
    sz = snap.size
    cell = max(10.0, 2 * float(np.median(sz.max(1)))) + float(sz.max())
    C = P + sz / 2                                            # node centers
    occupied = set()

    def keys(Q):
        ij = np.floor(Q / cell).astype(np.int64)
        return (ij[..., 0] * 1000003 + ij[..., 1]).ravel().tolist()

    def occupy(c):
        ij = np.floor(C[c] / cell).astype(np.int64)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                occupied.update(((ij[:, 0] + dx) * 1000003 + ij[:, 1] + dy).tolist())
    comps = [np.asarray(c) for c in comps]
    centre = C[comps[0]].mean(0)
    occupy(comps[0])
    rest = []
    for c in comps[1:]:
        if snap.fixed[c].any():
            occupy(c)
        else:
            rest.append((float(np.hypot(*(C[c].mean(0) - centre))), c))
    rest.sort(key=lambda t: t[0])
    for d0, c in rest:
        if d0 > cell:
            u = (C[c].mean(0) - centre) / d0
            t = np.linspace(d0, 0.0, min(2000, int(d0 / (cell / 2)) + 2))   # outward to inward
            shift = (t[:, None] - d0) * u                                    # (K, 2)
            Q = C[c][None, :, :] + shift[:, None, :]                         # (K, |c|, 2)
            hit = np.fromiter((k in occupied for k in keys(Q)), bool, Q.shape[0] * Q.shape[1])
            hit = hit.reshape(Q.shape[0], Q.shape[1]).any(1)
            stop = int(np.argmax(hit)) if hit.any() else len(t)              # first collision going in
            if stop > 1:
                P[c] += shift[stop - 1]
                C[c] += shift[stop - 1]
        occupy(c)
    return P


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Gephi layouts: ForceAtlas2 and Noverlap
# --------------------------------------------------------------------------

def _close_pairs(C, reach):
    """Index pairs (i < j) whose centers are closer than reach[i] + reach[j]."""
    n = len(C)
    empty = (np.zeros(0, np.intp), np.zeros(0, np.intp))
    if n < 2:
        return empty
    cell = 2 * float(reach.max())
    if cell <= 0:
        return empty
    lo = C.min(0)
    key, M = _grid_keys(C, lo, cell)
    order = np.argsort(key, kind="stable")
    ukeys, ustart, ucount = np.unique(key[order], return_index=True, return_counts=True)
    allidx = np.arange(n)
    out_i, out_j = [], []
    for ox, oy in ((0, 0), (1, -1), (1, 0), (1, 1), (0, 1)):
        nk = key + ox * M + oy
        loc = np.minimum(np.searchsorted(ukeys, nk), len(ukeys) - 1)
        hit = ukeys[loc] == nk
        cnt = np.where(hit, ucount[loc], 0)
        st = np.where(hit, ustart[loc], 0)
        tot = int(cnt.sum())
        if not tot:
            continue
        ii = np.repeat(allidx, cnt)
        jj = order[np.repeat(st - (np.cumsum(cnt) - cnt), cnt) + np.arange(tot)]
        if ox == 0 and oy == 0:
            keep = ii < jj
            ii, jj = ii[keep], jj[keep]
        d = C[ii] - C[jj]
        close = np.hypot(d[:, 0], d[:, 1]) < reach[ii] + reach[jj]
        out_i.append(ii[close])
        out_j.append(jj[close])
    if not out_i:
        return empty
    return np.concatenate(out_i), np.concatenate(out_j)


def _fa2_gen(snap, iters, rng, scaling=None, gravity=1.0, strong=False, linlog=False,
             dissuade=False, overlap=False, weight_influence=1.0, jitter=None, lock=None, anchors=None):
    """ForceAtlas2 (Jacomy et al. 2014; Gephi's ForceAtlas2.java): degree+1 masses,
    repulsion k_r m_i m_j / d, linear (or lin-log) attraction, gravity toward the
    center, and Gephi's adaptive global/local speed. Repulsion beyond the
    nearest cells uses the grid approximation (the role of Barnes-Hut).
    lock (0 = x, 1 = y): that axis never moves (orderedLayout). anchors: for
    each node the index of the node its gravity pulls toward, or -1 for the
    center (MultiGravity ForceAtlas2's several gravity sources)."""
    n = snap.n
    if n == 0:
        return
    half = snap.size / 2
    mov = ~snap.fixed
    C = _jitter_coincident(snap.pos + half, rng, 1.0, mov)
    origin = C.mean(0)
    C = C - origin
    keep = snap.src != snap.dst
    a, b = snap.src[keep], snap.dst[keep]
    w = np.abs(snap.weight[keep])
    if weight_influence == 0:
        w = np.ones_like(w)
    elif weight_influence != 1:
        w = w ** float(weight_influence)
    mass = 1.0 + np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    radius = snap.size.max(1) / 2
    kr = float(scaling) if scaling is not None else (2.0 if n >= 100 else 10.0)
    g = float(gravity)
    jt = float(jitter) if jitter is not None else (10.0 if n >= 50000 else 1.0)
    coef = float(mass.mean()) if dissuade else 1.0
    speed, efficiency = 1.0, 1.0
    Fold = np.zeros((n, 2))
    for _ in progress_range(iters, "iterations"):
        F = kr * mass[:, None] * _repulsion(C, 2, mass=mass)
        if overlap:
            ii, jj = _close_pairs(C, radius)
            if len(ii):
                d = C[ii] - C[jj]
                f = (100 * kr * mass[ii] * mass[jj])[:, None] * d
                F += _accumulate(n, ii, jj, f)
        # gravity toward the center (or each node's anchor)
        if g:
            G = C if anchors is None else C - np.where((anchors >= 0)[:, None], C[np.maximum(anchors, 0)], 0.0)
            if lock is not None:
                G = G.copy()
                G[:, lock] = 0          # only the free axis feels gravity
            if strong:
                F -= (mass * g)[:, None] * G
            else:
                dist = np.hypot(G[:, 0], G[:, 1])
                F -= ((mass * g) / np.where(dist > 0, dist, 1))[:, None] * G
        # attraction along edges
        if len(a):
            d = C[a] - C[b]
            dist = np.hypot(d[:, 0], d[:, 1])
            if overlap:
                dist = dist - radius[a] - radius[b]
            if linlog:
                fac = -coef * w * np.log1p(np.maximum(dist, 0)) / np.where(dist > 0, dist, 1)
                if not overlap:
                    fac = np.where(dist > 0, fac, 0.0)
            else:
                fac = -coef * w
            if overlap:
                fac = np.where(dist > 0, fac, 0.0)
            if dissuade:
                fac = fac / mass[a]
            F += _accumulate(n, a, b, d * fac[:, None])
        F[~mov] = 0
        if lock is not None:
            F[:, lock] = 0
        # adaptive speed (ForceAtlas2.java)
        swing = mass * np.hypot(*(F - Fold).T)
        traction = 0.5 * mass * np.hypot(*(F + Fold).T)
        total_swing = float(swing[mov].sum())
        total_traction = float(traction[mov].sum()) or 1e-9
        est = 0.05 * math.sqrt(n)
        jitter_tol = jt * max(math.sqrt(est), min(10.0, est * total_traction / (n * n)))
        if total_swing / total_traction > 2.0:
            if efficiency > 0.05:
                efficiency *= 0.5
            jitter_tol = max(jitter_tol, jt)
        target = jitter_tol * efficiency * total_traction / max(total_swing, 1e-9)
        if total_swing > jitter_tol * total_traction:
            if efficiency > 0.05:
                efficiency *= 0.7
        elif speed < 1000:
            efficiency *= 1.3
        speed += min(target - speed, 0.5 * speed)
        if overlap:
            fac = 0.1 * speed / (1 + np.sqrt(speed * swing))
            df = np.hypot(F[:, 0], F[:, 1])
            fac = np.where(df > 0, np.minimum(fac * df, 10.0) / np.where(df > 0, df, 1), 0.0)
        else:
            fac = speed / (1 + np.sqrt(speed * swing))
        C = C + F * fac[:, None]
        Fold = F
        yield C + origin - half


_JS_FA2_MIN = 1000   # in the browser, ForceAtlas2 on larger graphs runs in JS (Barnes-Hut)


def _js_fa2():
    """The JS ForceAtlas2 class when running in Pyodide's worker, else None."""
    try:
        import js
        from pyodide.ffi import to_js
    except ImportError:
        return None
    cls = getattr(js, "GuessFA2", None)
    return (cls, to_js) if cls is not None else None


def _fa2_js_gen(snap, iters, rng, scaling=None, gravity=1.0, strong=False, linlog=False,
                dissuade=False, overlap=False, weight_influence=1.0, jitter=None, engine=None):
    """ForceAtlas2 with Barnes-Hut repulsion in JS (web/src/fa2.ts), stepped a few
    iterations per call so the display animates and Stop works between calls."""
    import json
    cls, to_js = engine
    n = snap.n
    half = snap.size / 2
    mov = ~snap.fixed
    C = _jitter_coincident(snap.pos + half, rng, 1.0, mov)
    origin = C.mean(0)
    C = C - origin
    keep = snap.src != snap.dst
    a, b = snap.src[keep], snap.dst[keep]
    w = np.abs(snap.weight[keep])
    if weight_influence == 0:
        w = np.ones_like(w)
    elif weight_influence != 1:
        w = w ** float(weight_influence)
    mass = 1.0 + np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    opts = {"scaling": float(scaling) if scaling is not None else (2.0 if n >= 100 else 10.0),
            "gravity": float(gravity), "strong": bool(strong), "linlog": bool(linlog),
            "dissuade": bool(dissuade), "overlap": bool(overlap), "theta": 1.2,
            "jitter": float(jitter) if jitter is not None else (10.0 if n >= 50000 else 1.0)}
    sim = cls.new(to_js(C.ravel().tolist()), to_js(mass.tolist()), to_js((snap.size.max(1) / 2).tolist()),
                  to_js(snap.fixed.astype(int).tolist()), to_js(a.tolist()), to_js(b.tolist()),
                  to_js(w.tolist()), json.dumps(opts))
    done, chunk = 0, 1
    while done < iters:
        k = min(chunk, iters - done)
        t0 = time.monotonic()
        out = sim.step(k)
        P = np.frombuffer(out.to_py(), dtype=np.float64).reshape(-1, 2).copy()
        done += k
        progress(done, iters, "iterations")
        dt = time.monotonic() - t0
        chunk = max(1, min(50, int(k * 0.06 / max(dt, 1e-4))))   # about 60 ms per call
        yield P + origin - half


def _noverlap_gen(snap, rng, margin=5.0, ratio=1.2, max_iter=1000):
    """Gephi's Noverlap: push overlapping nodes apart (nodes as circles of
    ratio * size / 2 plus margin) until no two overlap. Fixed nodes stay put."""
    n = snap.n
    if n < 2:
        return
    half = snap.size / 2
    mov = ~snap.fixed
    C = _jitter_coincident(snap.pos + half, rng, 1.0, mov)
    reach = ratio * snap.size.max(1) / 2 + margin / 2
    for _ in progress_range(max_iter, "iterations"):
        ii, jj = _close_pairs(C, reach)
        if not len(ii):
            break
        d = C[ii] - C[jj]
        dist = np.hypot(d[:, 0], d[:, 1])
        # pushed pairs end up exactly touching, which _close_pairs still reports: stop when
        # none sinks in by 0.1% (dic28 ran all 1,000 steps after its last overlap at ~250)
        if (dist > (reach[ii] + reach[jj]) * .999).all():
            break
        zero = dist == 0
        if zero.any():
            ang = rng.random(int(zero.sum())) * 2 * math.pi
            d[zero] = np.stack([np.cos(ang), np.sin(ang)], 1)
            dist[zero] = 1.0
        push = (reach[ii] + reach[jj] - dist) * 1.01 / dist
        share_i = np.where(mov[ii], np.where(mov[jj], 0.5, 1.0), 0.0)
        share_j = np.where(mov[jj], np.where(mov[ii], 0.5, 1.0), 0.0)
        step = d * push[:, None]
        D = np.zeros((n, 2))
        for k in (0, 1):
            D[:, k] = (np.bincount(ii, step[:, k] * share_i, n) - np.bincount(jj, step[:, k] * share_j, n))
        cnt = np.bincount(ii, minlength=n) + np.bincount(jj, minlength=n)
        C = C + D / np.maximum(1.0, np.sqrt(cnt))[:, None]
        yield C - half


def _tree_positions(snap, roots, horizontal=False, gap=None):
    """Tidy tree drawing of a BFS spanning tree per component: leaves get
    consecutive slots, parents sit over the middle of their children, depth
    gives the level; components side by side."""
    n = snap.n
    P = snap.pos.copy()
    if n == 0:
        return P
    indptr, ind = snap.csr
    size = snap.size.max(1)
    unit = float(gap) if gap else max(30.0, float(np.median(size)) * 2.5)
    parent = np.full(n, -1)
    depth = np.zeros(n, int)
    seen = np.zeros(n, bool)
    children = [[] for _ in range(n)]
    order_roots = []
    comps = snap.components
    root_of = {}
    for r in roots:
        if r is not None:
            root_of[r] = True
    for comp in comps:
        cand = [v for v in comp if v in root_of]
        r = cand[0] if cand else max(comp, key=lambda v: (snap.degree[v], -v))
        order_roots.append(r)
        seen[r] = True
        q = deque([r])
        while q:
            u = q.popleft()
            for v in ind[indptr[u]:indptr[u + 1]].tolist():
                if not seen[v]:
                    seen[v] = True
                    parent[v] = u
                    depth[v] = depth[u] + 1
                    children[u].append(v)
                    q.append(v)
    slot = np.zeros(n)
    nxt = [0.0]

    def place(r):
        stack = [(r, False)]
        while stack:
            u, done = stack.pop()
            if done:
                ch = children[u]
                slot[u] = (slot[ch[0]] + slot[ch[-1]]) / 2 if ch else nxt[0]
                if not ch:
                    nxt[0] += 1
                continue
            stack.append((u, True))
            for v in reversed(children[u]):
                stack.append((v, False))

    for r in order_roots:
        place(r)
        nxt[0] += 1          # a gap between components
    a = slot * unit
    b = depth * unit * 1.6
    C = np.stack([b, a], 1) if horizontal else np.stack([a, b], 1)
    return C - snap.size / 2


def _label_boxes(snap):
    """Half-extents and center offsets of node + visible label rectangles."""
    w, h = snap.size[:, 0].copy(), snap.size[:, 1].copy()
    off = np.zeros((snap.n, 2))
    for i, nd in enumerate(snap.nodes):
        v = nd._vals
        lab = v.get("label")
        if lab is None:
            lab = nd._name
        if v.get("labelvisible") and lab:
            lw = 5.8 * len(str(lab)) + 2       # BitmapText at 10 world units, about 0.58 em per char
            off[i, 0] = lw / 2                 # the box grows to the right of the node
            w[i] += lw
            h[i] = max(h[i], 12.0)
    return np.stack([w / 2, h / 2], 1), off


def _label_adjust_gen(snap, rng, margin=2.0, max_iter=600):
    """Gephi's Label Adjust: push nodes apart until node+label rectangles don't
    overlap (minimum-overlap axis), fixed nodes stay put."""
    n = snap.n
    if n < 2:
        return
    half, off = _label_boxes(snap)
    half = half + margin / 2
    mov = ~snap.fixed
    C = _jitter_coincident(snap.pos + snap.size / 2, rng, 1.0, mov)
    reach = np.hypot(half[:, 0], half[:, 1])
    for _ in progress_range(max_iter, "iterations"):
        B = C + off
        ii, jj = _close_pairs(B, reach)
        if not len(ii):
            break
        d = B[ii] - B[jj]
        ox = half[ii, 0] + half[jj, 0] - np.abs(d[:, 0])
        oy = half[ii, 1] + half[jj, 1] - np.abs(d[:, 1])
        hit = (ox > 0) & (oy > 0)
        if not hit.any():
            break
        ii, jj, d, ox, oy = ii[hit], jj[hit], d[hit], ox[hit], oy[hit]
        sx = np.where(d[:, 0] == 0, rng.choice([-1.0, 1.0], len(d)), np.sign(d[:, 0]))
        sy = np.where(d[:, 1] == 0, rng.choice([-1.0, 1.0], len(d)), np.sign(d[:, 1]))
        along_x = ox < oy
        step = np.zeros((len(d), 2))
        step[along_x, 0] = sx[along_x] * ox[along_x] * 0.51
        step[~along_x, 1] = sy[~along_x] * oy[~along_x] * 0.51
        share_i = np.where(mov[ii], np.where(mov[jj], 1.0, 2.0), 0.0)
        share_j = np.where(mov[jj], np.where(mov[ii], 1.0, 2.0), 0.0)
        D = np.zeros((n, 2))
        for k in (0, 1):
            D[:, k] = np.bincount(ii, step[:, k] * share_i, n) - np.bincount(jj, step[:, k] * share_j, n)
        cnt = np.bincount(ii, minlength=n) + np.bincount(jj, minlength=n)
        C = C + D / np.maximum(1.0, np.sqrt(cnt))[:, None]
        yield C - snap.size / 2


def _fit_in_place(g, free, ids, box):
    """Scale `free` (laid out on their own) uniformly so the edges among ids are as long as the
    rest of the graph's (median), no larger than box, and center them in box."""
    def length(e):
        return math.hypot(_num(e._n1.x, 0) - _num(e._n2.x, 0), _num(e._n1.y, 0) - _num(e._n2.y, 0))
    inner = [length(e) for e in g._edges_list() if e._n1._id in ids and e._n2._id in ids and e._n1 is not e._n2]
    rest = [length(e) for e in g._edges_list() if e._n1._id not in ids and e._n2._id not in ids and e._n1 is not e._n2]
    xs, ys = [_num(n.x, 0) for n in free], [_num(n.y, 0) for n in free]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    bw, bh = box[2] - box[0], box[3] - box[1]
    ks = []
    if inner and rest and float(np.median(inner)) > 0:
        ks.append(float(np.median(rest)) / float(np.median(inner)))
    if bw > 0 and bh > 0 and w > 0 and h > 0:
        ks.append(min(bw / w, bh / h))
    k = min(ks) if ks else 1.0
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    for n, x, y in zip(free, xs, ys):
        n.x, n.y = bx + (x - cx) * k, by + (y - cy) * k


def _smoothed(snap, pos, rounds, w, h):
    """Move each node halfway to the average of its neighbors, `rounds` times, rescaling
    to the w x h box after each round so the drawing doesn't shrink to a point (a few
    rounds of a Laplacian smoothing: edges get much shorter for one pass over the edges
    each). Isolated nodes keep their random place; pinned nodes aren't moved."""
    n = snap.n
    a, b = snap.pairs[:, 0], snap.pairs[:, 1]           # neighbor pairs, self-loops dropped
    deg = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    has = (deg > 0) & ~snap.fixed
    P = np.array(pos, float)
    P[snap.fixed] = snap.pos[snap.fixed]                 # pinned nodes pull from where they are
    lo0, span0 = P.min(0), np.maximum(np.ptp(P, 0), 1e-9)
    for _ in range(max(0, rounds)):
        avg = np.empty_like(P)
        for k in (0, 1):
            avg[:, k] = (np.bincount(a, P[b, k], n) + np.bincount(b, P[a, k], n)) / np.maximum(deg, 1)
        P[has] = 0.5 * P[has] + 0.5 * avg[has]
        lo, span = P.min(0), np.maximum(np.ptp(P, 0), 1e-9)
        P = lo0 + (P - lo) / span * span0                # back to the box it started in
    P[snap.fixed] = snap.pos[snap.fixed]
    return P


def install(session):
    lay = _Layouts(session)
    session._layouts = lay          # shared with morelayouts (centerAfterLayout applies to all)
    g = session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def rng(seed=None):
        # seeded by default, so the same graph and starting positions always give the same
        # layout (in the browser and natively alike); each call still starts where the nodes are
        return np.random.default_rng(0 if seed is None else seed)

    @cmd
    def centerAfterLayout(state):
        """Whether the view re-centers after each layout (on by default). Turn it
        off to control the view yourself.

        Arguments:
            state  true re-centers the view after every layout, false leaves it alone"""
        lay.center_after = bool(state)

    @cmd
    def pullComponents(state=True):
        """Whether force-directed layouts (frLayout, forceAtlas2Layout,
        springLayout, kkLayout, …) pull small components back toward the
        largest one when they finish. When on (the default), each drifts
        straight back toward its center until it nearly touches something, so
        no big empty space is left.

        Arguments:
            state  true (the default) pulls components in; false leaves them
                   where the layout put them"""
        lay.pull = bool(state)
        session.emit({"type": "ui", "op": "pullComponents", "on": lay.pull})

    @cmd
    def randomLayout(width=None, height=None, smooth=0):
        """Places nodes at random. With no size given the area is a square sized
        for the graph (side about 8 x node size x sqrt(nodes): 10 nodes of size
        10, 253).

        Arguments:
            width   width of the area (give with height; default: sized for the
                    graph)
            height  height of the area (give with width)
            smooth  how many rounds of moving each node halfway to its neighbors'
                    average (default 0). smooth=3 is still quick on huge graphs
                    (about 50 ms more for 50,000 nodes) and makes edges about 6
                    times shorter; more rounds shorten them further but pile
                    leaves onto hubs"""
        if (width is None) != (height is None):
            raise TypeError("randomLayout() or randomLayout(width, height)")
        s = lay.snap()
        w, h = (auto_box(s),) * 2 if width is None else (width, height)
        pos = _random_positions(s, w, h, rng())
        if smooth:
            pos = _smoothed(s, pos, int(smooth), w, h)
        lay.apply(s, pos)

    @cmd
    def circleLayout(field=None, node=None, x=None, y=None):
        """Places nodes on circles. With no arguments, all nodes go evenly on one
        circle (radius 450 around 500,500).

        With only `field`, it makes one circle per value of that node field
        (bigger groups get bigger circles, the biggest first), packed in rows.

        circleLayout(field, node) puts node at (500, 500) (or at x, y) and its
        neighbors on a circle around it, ordered by `field`, at a radius
        proportional to `field`. Other nodes are left alone.

        Arguments:
            field  a node field: one circle per value; or, with node, the field
                   (of the neighbors, or of the connecting edges) that orders and
                   spaces the neighbors
            node   the node to put at the center, with its neighbors around it
            x      x position of the center node (give with y; default 500)
            y      y position of the center node (default 500)"""
        if field is None and node is None and x is None and y is None:
            s = lay.snap()
            lay.apply(s, _circle_positions(s))
            # dragging a node now slides it around the ring (declarative dragging)
            session.view.drag["ring"] = {"cx": BOX / 2, "cy": BOX / 2, "r": 0.45 * BOX,
                                         "ids": [nd._id for nd in s.nodes]}
            session.view.changed()
            return
        if field is not None and node is None and x is None and y is None:
            f = _field_arg(g, field)
            if f.kind != NODE:
                raise GuessError("circleLayout(field) needs a node field, e.g. circleLayout(dept)")
            s = lay.snap()
            lay.apply(s, _group_circle_positions(s, [f.get(nd) for nd in s.nodes]))
            return
        if field is None or node is None or ((x is None) != (y is None)):
            raise TypeError("circleLayout(), circleLayout(field) (a circle per value), "
                            "circleLayout(field, node) or circleLayout(field, node, x, y)")
        f = _field_arg(g, field)
        c = _node_arg(g, node, "node")
        ox, oy = (500.0, 500.0) if x is None else (float(x), float(y))
        s = lay.snap()
        lay.apply(s, _circular_constrained(s, g, c, f, ox, oy))

    @cmd
    def chordLayout(field, bundle=True):
        """Draws the network as a chord diagram: every node on one ring, each group
        of a node field in its own arc (largest group first, best-connected
        nodes first), with the edges bundled as chord diagrams draw them
        (hierarchical edge bundling: through a point inside each group's arc),
        so the links between two groups merge into one arc. The ring's size
        follows the node sizes. plotChord(field) is the same picture as a chart,
        one arc per group.

        Arguments:
            field   the node field whose values make the arcs
            bundle  true (default) bundles edges with strength 0.85; a number from
                    0 to 1 sets how strongly (0.5 bundles less); false keeps edges
                    straight"""
        f = _field_arg(g, field)
        if f.kind != NODE:
            raise GuessError("chordLayout(field) needs a node field, e.g. chordLayout(dept)")
        s = lay.snap()
        P = _chord_positions(s, [f.get(nd) for nd in s.nodes])
        lay.apply(s, P)
        C = P + s.size / 2                                # node centers
        _chord_bundle(g, s, C, values=[f.get(nd) for nd in s.nodes],
                      beta=0.85 if bundle is True else min(max(float(bundle or 0), 0.0), 1.0))

    @cmd
    def radialLayout(node, edges=None, direction="out"):
        """Lays the graph out as a radial tree around a node (placed at 0,0),
        following a breadth-first spanning tree (Eades' radial drawing). Nodes
        not reachable from it stay put.

        Arguments:
            node       the node at the center
            edges      only build the tree from these edges (default: all edges)
            direction  for directed edges: "out" (default) follows them outwards,
                       "in" follows them backwards (everything that leads to node),
                       "both" ignores direction"""
        if direction not in ("out", "in", "both"):
            raise GuessError('radialLayout: direction is "out", "in" or "both"')
        c = _node_arg(g, node, "node")
        valid = None
        if edges is not None:
            valid = {e._id for e in elements_of(edges) if isinstance(e, Edge)}
        s = lay.snap()
        lay.apply(s, _radial_positions(s, g, c, valid, direction))

    @cmd
    def frLayout(width=None, height=None, continuous=False):
        """Runs Fruchterman-Rheingold (as in Pajek) starting from the current
        positions and fits the result into a square grid with cells the size of
        the largest node.

        Arguments:
            width       width of the area (give with height; default: a square
                        with side about 8 x node size x sqrt(nodes))
            height      height of the area (give with width)
            continuous  true keeps it running between cells (stopLayout() or Esc
                        ends it): drag nodes or change the graph and it carries on
                        from there"""
        if (width is None) != (height is None):
            raise TypeError("frLayout() or frLayout(width, height)")
        w, h = (auto_box(lay.snap()),) * 2 if width is None else (width, height)
        # already fitted to its grid in the box: pulling components in would move them off it
        _run_or_loop(lay, "frLayout", lambda s: _fr_gen(s, w, h, rng()), continuous, pull=False)

    @cmd
    def jfrLayout():
        """jfrLayout() runs the JUNG Fruchterman-Rheingold layout (random start in
        a 1000 x 1000 area, up to 700 cooling iterations)."""
        s = lay.snap()
        lay.run(s, _jfr_gen(s, rng()))

    @cmd
    def kkLayout(width=None, height=None):
        """Runs Kamada-Kawai on each connected component, starting from a circle,
        then fits the result into a box.

        Arguments:
            width   width of the box (give with height; default: a square with
                    side about 8 x node size x sqrt(nodes))
            height  height of the box (give with width)"""
        if (width is None) != (height is None):
            raise TypeError("kkLayout() or kkLayout(width, height)")
        s = lay.snap()
        w, h = (auto_box(s),) * 2 if width is None else (width, height)
        lay.run(s, _guess_kk_gen(s, w, h))

    def _hop_matrix(s):
        indptr, ind = s.csr
        return _bfs_hops(indptr, ind, s.n, np.arange(s.n))

    @cmd
    def jkkLayout():
        """jkkLayout() runs the JUNG Kamada-Kawai layout: unweighted graph
        distances, random start, 2000 iterations each moving the worst-placed
        node. (kkLayout is GUESS's own Kamada-Kawai: a circle start, each
        component separately, fitted to a box.)"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        lay.run(s, _jung_kk_gen(s, rng(), _hop_matrix(s), 2000))

    @cmd
    def weightedKKLayout():
        """weightedKKLayout() runs the JUNG Kamada-Kawai layout using shortest
        paths where each edge's `weight` is its length."""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        keep = s.src != s.dst
        w = np.abs(s.weight[keep])
        if len(w) and w.max() == w.min() and w[0] > 0:
            H = _hop_matrix(s).astype(np.float32)
            D = np.where(H >= 0, H * np.float32(w[0]), np.inf).astype(np.float32)
        else:
            D = _dijkstra_all(s, list(range(s.n))).astype(np.float32)
        lay.run(s, _jung_kk_gen(s, rng(), D, 2000))

    @cmd
    def springLayout(iterations=None, continuous=False):
        """Runs the GUESS spring layout from the current positions. Stop it early
        with the Stop button.

        Arguments:
            iterations  run exactly this many steps (default: until it settles, or
                        1000 steps; on graphs over 1000 nodes 1000 * 1000 / nodes,
                        at least 100)
            continuous  true keeps it running between cells (stopLayout() or Esc
                        ends it): drag nodes or change the graph and it carries on
                        from there"""
        def go(s):
            n = _iters(iterations, _FOREVER if continuous else _scaled(1000, s.n))
            return _spring_gen(s, n, rng(), tol=0.05 if iterations is None else -1)
        _run_or_loop(lay, "springLayout", go, continuous)

    @cmd
    def jSpringLayout(iterations=None):
        """Runs the JUNG spring layout from random positions.

        Arguments:
            iterations  run exactly this many steps (default: until it settles, or
                        500 steps, fewer on graphs over 1000 nodes)"""
        s = lay.snap()
        n = _iters(iterations, _scaled(500, s.n))
        lay.run(s, _jspring_gen(s, n, rng(), tol=0.05 if iterations is None else -1))

    @cmd
    def weightedSpringLayout(minLength, maxLength, iterations=None, continuous=False):
        """springLayout with each edge's natural length set by its `weight`,
        mapped linearly from the lowest weight to the highest.

        Arguments:
            minLength   natural length of the lowest-weight edges
            maxLength   natural length of the highest-weight edges
            iterations  how many steps to run (default: scaled to the graph's
                        size, as for springLayout)
            continuous  true keeps it running between cells (stopLayout() or
                        Esc ends it): drag nodes or change the graph and it
                        carries on from there

        Example: weightedSpringLayout(10, 100)"""
        lo, hi = float(minLength), float(maxLength)

        def go(s):
            n = _iters(iterations, _FOREVER if continuous else _scaled(1000, s.n))
            w = s.weight
            if len(w) and w.max() > w.min():
                lengths = lo + (w - w.min()) / (w.max() - w.min()) * (hi - lo)
            else:
                lengths = np.full(len(w), lo)
            return _spring_gen(s, n, rng(), lengths, tol=0.05 if iterations is None else -1)
        _run_or_loop(lay, "weightedSpringLayout", go, continuous)

    @cmd
    def gemLayout(seed=0):
        """Runs the GEM force-directed layout (Frick et al.).

        Arguments:
            seed  seed for the random generator (default 0); change it for a
                  different result"""
        s = lay.snap()
        lay.run(s, _gem_gen(s, rng(None if seed is None else int(seed))))

    @cmd
    def isomLayout(iterations=None):
        """Runs the JUNG ISOM (self-organizing map) layout.

        Arguments:
            iterations  number of epochs (default 2000)"""
        s = lay.snap()
        lay.run(s, _isom_gen(s, rng(), _iters(iterations, 2000)))

    @cmd
    def physicsLayout(iterations=None, continuous=False):
        """Runs the graphopt physics layout (charged nodes, springs) from the
        current positions.

        Arguments:
            iterations  number of steps (default 500, fewer on graphs over 1000
                        nodes)
            continuous  true keeps it running between cells (stopLayout() or Esc
                        ends it): drag nodes or change the graph and it carries on
                        from there"""
        _run_or_loop(lay, "physicsLayout", lambda s: _physics_gen(
            s, _iters(iterations, _FOREVER if continuous else _scaled(500, s.n)), rng()), continuous)

    @cmd
    def stopLayout():
        """stopLayout() stops a layout started with continuous=true."""
        if not lay.stop_loop():
            print("no layout is running continuously")

    @cmd
    def mdsLayout():
        """mdsLayout() places nodes by classical multidimensional scaling of the
        edge weights (an edge's weight is the distance between its endpoints,
        every other pair is at distance 1). Nodes without edges are not moved."""
        s = lay.snap()
        P, flat = _mds_positions(s, rng(0))
        if flat:
            print("mdsLayout: all edge weights are equal, using graph distances instead")
            P = _pivot_mds(s, rng(0))
        lay.apply(s, P)

    @cmd
    def sgdLayout(iterations=30, weight=None, seed=0, eps=0.01, length=40):
        """Draws the graph by minimizing stress with stochastic gradient descent
        (Zheng, Pawar & Goodman 2019, the s_gd2 method): every pair of nodes
        moves toward being as far apart as their graph distance. It starts from
        random positions and is fast and reliable, often better than
        Kamada-Kawai. Each connected component is laid out on its own, then
        packed; components of more than 3,000 nodes are refused (use
        pivotMDSLayout or drlLayout).

        Arguments:
            iterations  number of passes (default 30)
            weight      an edge field used as edge lengths (default: every edge
                        counts as one hop)
            seed        seed for the random start (default 0)
            eps         how small the last steps get (default 0.01)
            length      pixels per hop of graph distance (default 40)"""
        s = lay.snap()
        n_iter = _iters(iterations, 30)
        if n_iter < 1:
            return
        comps = [sorted(c) for c in s.components]
        if max((len(c) for c in comps), default=0) > _SGD_MAX:
            # shortcut: full all-pairs version only; add s_gd2's sparse (pivot) variant for bigger graphs
            raise GuessError(f"sgdLayout handles components up to {_SGD_MAX} nodes; "
                             "try forceAtlas2Layout() or sfdpLayout() for larger graphs")
        if weight is not None:
            f = _field_arg(g, weight)
            if f.kind == NODE:
                raise GuessError(f"sgdLayout(weight=...) needs an edge field, got the node field {f.name}")
            s.weight = np.fromiter((_num(e._vals.get(f.name), 1.0) for e in s.edges), float, len(s.edges))
            dists = [_dijkstra_all(s, c) for c in comps]
        else:
            indptr, ind = s.csr
            dists = [_bfs_hops(indptr, ind, s.n, c)[:, c].astype(float) for c in comps]
        lay.run(s, _sgd2_gen(s, comps, dists, rng(seed), n_iter, float(eps), float(length)))

    @cmd
    def fcoseLayout(quality="default", seed=0, idealEdgeLength=50, nodeRepulsion=4500,
                    edgeElasticity=0.45, gravity=0.25, gravityRange=3.8, nodeSeparation=75,
                    sampleSize=25, iterations=2500):
        """Runs fCoSE (Balci & Dogrusoz 2022, as in Cytoscape.js): a fast spectral
        draft, then the CoSE spring embedder to tidy it. Good all-round quality
        up to a few thousand nodes; for larger graphs use forceAtlasGLayout(). Pinned (fixed) nodes stay where they are.
        Components are packed side by side.

        Arguments:
            quality           "default"; "draft" stops after the spectral step;
                              "proof" cools more slowly for a tidier result
            seed              seed for the random generator (default 0)
            idealEdgeLength   the length springs pull edges toward (default 50)
            nodeRepulsion     how strongly nodes push each other apart (default 4500)
            edgeElasticity    spring stiffness (default 0.45)
            gravity           pull toward the center (default 0.25)
            gravityRange      how far gravity reaches (default 3.8)
            nodeSeparation    spacing in the spectral step (default 75)
            sampleSize        nodes sampled in the spectral step (default 25)
            iterations        most spring steps to run (default 2500)"""
        if quality not in ("draft", "default", "proof"):
            raise GuessError('fcoseLayout quality is "draft", "default" or "proof"')
        s = lay.snap()
        if s.n == 0:
            return
        opts = dict(quality=quality, ideal=float(idealEdgeLength), repulsion=float(nodeRepulsion),
                    elastic=float(edgeElasticity), gravity=float(gravity),
                    gravity_range=float(gravityRange), sep=float(nodeSeparation),
                    samples=max(2, int(sampleSize)), iterations=_iters(iterations, 2500), energy=0.3)
        comps = [sorted(c) for c in s.components]
        lay.run(s, _fcose_gen(s, comps, rng(seed), opts))

    @cmd
    def sugiyamaLayout(bends=False):
        """Draws the graph in layers (Sugiyama): edges are made acyclic, nodes put
        on levels so every edge points down, crossings reduced by barycentres,
        on a 250 x 150 grid.

        Arguments:
            bends  true also routes long edges through dummy positions (default
                   false: straight edges)"""
        s = lay.snap()
        routes = {} if bends else None
        pos = _sugiyama_positions(s, bool(bends), routes)
        s.write(pos)
        if routes:
            # map acyclic arcs back to edges (an arc may run against the edge)
            for e, a, b in zip(s.edges, s.src.tolist(), s.dst.tolist()):
                if (a, b) in routes:
                    lay.graph.set_bends(e, routes[(a, b)])
                elif (b, a) in routes:
                    lay.graph.set_bends(e, routes[(b, a)][::-1])
        lay.finish()

    @cmd
    def sugiyamaLayout2():
        """sugiyamaLayout2() is a simpler layered layout: levels 200 apart, each
        node given horizontal room in proportion to its children."""
        s = lay.snap()
        lay.apply(s, _sugiyama2_positions(s))

    @cmd
    def dagLayout():
        """dagLayout() lays out a directed acyclic graph with a spring layout,
        keeping each node on a horizontal line for its level (sources at the
        top), for 500 iterations (fewer on graphs over 1000 nodes). Cycles are
        broken first."""
        s = lay.snap()
        lay.run(s, _dag_gen(s, rng(), _scaled(500, s.n)))

    @cmd
    def forceAtlas2Layout(iterations=None, scaling=None, gravity=1.0, strongGravity=False,
                          linLog=False, dissuadeHubs=False, preventOverlap=False,
                          edgeWeightInfluence=1.0, gravitySources=None, continuous=False):
        """Runs Gephi's ForceAtlas2 from the current positions (animated; Stop ends
        it early).

        Arguments:
            iterations           steps to run (default 500, fewer on big graphs)
            scaling              repulsion strength (default 2, or 10 under 100 nodes)
            gravity              pull toward the center (default 1)
            strongGravity        true makes gravity grow with distance (keeps
                                 components close)
            linLog               true uses LinLog mode: tighter, more separated
                                 clusters
            dissuadeHubs         true pushes hubs to the periphery (authorities
                                 central)
            preventOverlap       true keeps node discs apart (best run after a first
                                 pass)
            edgeWeightInfluence  0 ignores weights, 1 (default) uses them, more than
                                 1 exaggerates them
            gravitySources       nodes that act as extra centers of gravity: every
                                 node is pulled toward the nearest of them (in hops)
                                 instead of the center, so the graph forms a cluster
                                 around each (MultiGravity ForceAtlas2)
            continuous           true keeps it running between cells (stopLayout()
                                 or Esc ends it): drag nodes or change the graph and
                                 it carries on from there

        Example: forceAtlas2Layout(linLog=true, preventOverlap=true)"""
        big = _FOREVER if continuous else None

        def go(s):
            anchors = None
            if gravitySources is not None:
                srcs = [x for x in elements_of(gravitySources) if isinstance(x, Node)] \
                    if not isinstance(gravitySources, (Node, str)) else [gravitySources]
                idx = []
                for x in srcs:
                    nd = _node_arg(g, x, "gravity source")
                    if nd._id in s.index and s.index[nd._id] not in idx:
                        idx.append(s.index[nd._id])
                if not idx:
                    raise GuessError("gravitySources should be one or more nodes, e.g. gravitySources=[v1, v2]")
                if s.n:
                    indptr, ind = s.csr
                    D = _bfs_hops(indptr, ind, s.n, idx).astype(float)
                    D[D < 0] = np.inf
                    near = np.argmin(D, 0)
                    anchors = np.where(np.isfinite(D.min(0)), np.array(idx)[near], -1)
                    anchors[idx] = -1                 # the sources themselves feel the usual gravity
            js = _js_fa2() if s.n >= _JS_FA2_MIN and anchors is None else None
            if js:
                # Barnes-Hut in JS is ~20x faster than the numpy version at this size
                k = _iters(iterations, big or _scaled(500, s.n) * 3)
                return _fa2_js_gen(s, k, rng(0), scaling, float(gravity), bool(strongGravity), bool(linLog),
                                       bool(dissuadeHubs), bool(preventOverlap), float(edgeWeightInfluence), engine=js)
            k = _iters(iterations, big or _scaled(500, s.n))
            return _fa2_gen(s, k, rng(0), scaling, float(gravity), bool(strongGravity), bool(linLog),
                                bool(dissuadeHubs), bool(preventOverlap), float(edgeWeightInfluence), anchors=anchors)

        _run_or_loop(lay, "forceAtlas2Layout", go, continuous)

    # layouts that place the free nodes against pinned ones (the rest arrange them on their own)
    PINNED_AWARE = {"forceAtlas2Layout"}

    @cmd
    def layoutOnly(nodes, layout=None, *args, **options):
        """Lays out just some nodes, leaving every other node where it is. With
        forceAtlas2Layout (the default) they settle against their neighbors.
        With another layout the nodes are laid out by themselves, then sized so
        their edges are as long as the graph's usual edge, but never larger than
        the box they took up, and centered in it. Nodes pinned (n.fixed = true)
        stay pinned. Then they are nudged apart from each other (tidy=false
        skips it). Any further arguments go to the layout. Returns the nodes.

        Arguments:
            nodes   the nodes to lay out (at least two)
            layout  the layout to use, as a function or its name (default:
                    forceAtlas2Layout)

        Example: layoutOnly(sel, circleLayout)"""
        tidy = bool(options.pop("tidy", True))
        layout = layout if layout is not None else session.ns["forceAtlas2Layout"]
        if isinstance(layout, str):
            name = layout.removesuffix("()")
            layout = session.ns.get(name)
        if not callable(layout) or not getattr(layout, "__name__", "").endswith("Layout"):
            raise GuessError("layoutOnly needs a layout, e.g. layoutOnly(sel, circleLayout)")
        targets = [n for n in elements_of(nodes) if isinstance(n, Node) and session.graph._alive(n)]
        if len(targets) < 2:
            raise GuessError("layoutOnly needs at least two nodes")
        g = session.graph
        ids = {n._id for n in targets}
        pos = lambda n: (_num(n.x, 0), _num(n.y, 0))
        x0, y0 = min(pos(n)[0] for n in targets), min(pos(n)[1] for n in targets)
        x1, y1 = max(pos(n)[0] for n in targets), max(pos(n)[1] for n in targets)
        pinned = {n._id: bool(n.fixed) for n in g.nodes}
        try:
            for n in g.nodes:
                if n._id not in ids:
                    n.fixed = True
            layout(*args, **options)
            free = [n for n in targets if not pinned[n._id]]
            if layout.__name__ not in PINNED_AWARE and free:
                _fit_in_place(g, free, ids, (x0, y0, x1, y1))
            if tidy:
                noverlapLayout()
        finally:
            for n in g.nodes:
                if bool(n.fixed) != pinned[n._id]:
                    n.fixed = pinned[n._id]
        return GSet(targets, f"laid out with {layout.__name__}")

    @cmd
    def noverlapLayout(margin=5, ratio=1.2):
        """Nudges nodes apart until none overlap (Gephi's Noverlap).

        Arguments:
            margin  extra space kept around each node (default 5)
            ratio   each node counts as a disc this many times its size
                    (default 1.2)"""
        s = lay.snap()
        lay.run(s, _noverlap_gen(s, rng(0), float(margin), float(ratio)), pull=False)

    @cmd
    def treeLayout(root=None, horizontal=False, spacing=None):
        """Draws each connected component as a tidy tree (a breadth-first spanning
        tree), parents centered over their children.

        Arguments:
            root        the root node, or a list of roots (default: each
                        component's best-connected node)
            horizontal  true grows the tree left to right (default: top to bottom)
            spacing     distance between neighboring leaves (default: set from
                        the node sizes)"""
        s = lay.snap()
        roots = []
        if root is not None:
            for r in (root if isinstance(root, (list, tuple)) or hasattr(root, "__iter__") and not isinstance(root, (str, Node)) else [root]):
                nd = _node_arg(g, r, "root")
                roots.append(s.index[nd._id])
        lay.apply(s, _tree_positions(s, roots, bool(horizontal), spacing))

    @cmd
    def labelAdjustLayout(margin=2):
        """Moves nodes just enough that nodes and their visible labels stop
        overlapping (Gephi's Label Adjust).

        Arguments:
            margin  extra space kept around each node and label (default 2)"""
        s = lay.snap()
        lay.run(s, _label_adjust_gen(s, rng(0), float(margin)), pull=False)

    @cmd
    def ringMove(node, index):
        """Moves a node to a new place around the circle made by circleLayout()
        and re-spaces the ring (what dragging a node around the circle does).

        Arguments:
            node   the node to move
            index  its new position around the ring (0 is first)"""
        ring = session.view.drag.get("ring")
        if not ring:
            raise GuessError("ringMove works after circleLayout()")
        nd = _node_arg(g, node)
        ids = [i for i in ring["ids"] if i != nd._id and g.node_by_id(i) is not None]
        k = max(0, min(int(index), len(ids)))
        ids.insert(k, nd._id)
        n = len(ids)
        for j, i in enumerate(ids):
            a = 2 * math.pi * j / n
            m = g.node_by_id(i)
            m.x = ring["cx"] + ring["r"] * math.cos(a)
            m.y = ring["cy"] + ring["r"] * math.sin(a)
        ring["ids"] = ids
        session.view.changed()

    @cmd
    def scatterLayout(x, y, width=1000, height=1000):
        """Places nodes by two numeric fields, as a scatter plot. Dragging a node
        then edits those two values.

        Arguments:
            x       numeric field for the horizontal position (grows to the right)
            y       numeric field for the vertical position (grows upwards)
            width   width of the area (default 1000)
            height  height of the area (default 1000)"""
        fx, fy = _field_arg(g, x), _field_arg(g, y)
        s = lay.snap()
        P = s.pos.copy()
        vx = np.array([_num(fx.get(nd), np.nan) for nd in s.nodes])
        vy = np.array([_num(fy.get(nd), np.nan) for nd in s.nodes])
        ok = np.isfinite(vx) & np.isfinite(vy)
        if not ok.any():
            raise GuessError("no nodes have numbers in both fields")
        x0, x1 = float(vx[ok].min()), float(vx[ok].max())
        y0, y1 = float(vy[ok].min()), float(vy[ok].max())
        sx = float(width) / ((x1 - x0) or 1)
        sy = float(height) / ((y1 - y0) or 1)
        P[ok, 0] = (vx[ok] - x0) * sx
        P[ok, 1] = float(height) - (vy[ok] - y0) * sy
        lay.apply(s, P)
        session.view.drag["axes"] = {"x": fx.name, "y": fy.name, "x0": x0, "sx": sx, "y0": y0, "sy": sy,
                                     "h": float(height), "xint": _is_int(fx), "yint": _is_int(fy),
                                     "xedit": not fx.readonly and fx.compute is None,
                                     "yedit": not fy.readonly and fy.compute is None}
        session.view.changed()

    @cmd
    def hiveLayout(axis=None, position=None, transform="rank", axes=None, inner=60, length=440, curved=True):
        """Draws a hive plot (Krzywinski et al.): nodes on radial axes, placed
        along them by a number, with edges drawn as curves between axes. The
        axes are drawn with their labels; any later layout removes them.

        Arguments:
            axis       node field: one axis per value (the most common values,
                       the rest merged into "other"). Default: for directed graphs
                       the classic source / hub / sink axes (only outgoing, both,
                       only incoming edges), otherwise leaves / connectors / hubs
                       by degree
            position   numeric node field that places each node along its axis
                       (default: totaldegree)
            transform  how positions are spread: "rank" (default; evenly spaced),
                       "linear" or "log"
            axes       the most axes to draw (default 6)
            inner      distance from the center to where the axes start (default 60)
            length     length of each axis (default 440)
            curved     true (default) draws edges as curves; false leaves them
                       straight

        Example: hiveLayout(dept, pagerank) or hiveLayout(louvain_class, axes=5)"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        nodes = s.nodes
        # 1. which axis each node is on
        if axis is not None:
            f = _field_arg(g, axis)
            vals = [f.get(nd) for nd in nodes]
            counts = {}
            for v in vals:
                counts[v] = counts.get(v, 0) + 1
            limit = int(axes) if axes else 6
            order = sorted(counts, key=lambda v: (-counts[v], str(v)))
            keep = order[:limit] if len(order) <= limit else order[:limit - 1]
            names = [f"{f.name} = {v}" for v in keep] + (["other"] if len(order) > len(keep) else [])
            idx = {v: k for k, v in enumerate(keep)}
            ax = np.array([idx.get(v, len(keep)) for v in vals])
        else:
            outd = np.bincount(s.src[s.directed], minlength=s.n)
            ind = np.bincount(s.dst[s.directed], minlength=s.n)
            if s.directed.any():
                names = ["sources", "hubs", "sinks"]
                ax = np.where((outd > 0) & (ind == 0), 0, np.where((ind > 0) & (outd == 0), 2, 1))
            else:
                deg = s.degree
                cut = np.quantile(deg, 0.9) if s.n > 10 else deg.max()
                names = ["leaves", "connectors", "hubs"]
                ax = np.where(deg <= 1, 0, np.where(deg >= max(cut, 2), 2, 1))
        k = len(names)
        # 2. where along the axis
        if position is None:
            pv = np.array([float(len(nd._inc)) for nd in nodes])
            pname = "totaldegree"
        else:
            pf = _field_arg(g, position)
            pv = np.array([_num(pf.get(nd), np.nan) for nd in nodes])
            pv = np.where(np.isfinite(pv), pv, np.nanmin(pv) if np.isfinite(pv).any() else 0.0)
            pname = pf.name
        transform = str(transform).lower()
        t = np.zeros(s.n)
        for a in range(k):
            m = ax == a
            if not m.any():
                continue
            v = pv[m]
            if transform == "rank":
                # ties share a rank; spread evenly along the axis
                order = np.argsort(np.argsort(v, kind="stable"), kind="stable")
                t[m] = order / max(m.sum() - 1, 1)
            else:
                if transform == "log":
                    v = np.log1p(v - v.min())
                elif transform != "linear":
                    raise GuessError('transform is "rank", "linear" or "log"')
                lo, hi = v.min(), v.max()
                t[m] = (v - lo) / (hi - lo) if hi > lo else 0.5
        ang = -math.pi / 2 + 2 * math.pi * np.arange(k) / k
        r = float(inner) + t * float(length)
        cx = cy = BOX / 2
        C = np.stack([cx + r * np.cos(ang[ax]), cy + r * np.sin(ang[ax])], 1)
        lay.apply(s, C - s.size / 2)
        # 3. edges as curves between axes (control points on the bisector)
        if curved:
            span = 2 * math.pi / k
            for e in s.edges:
                i, j = s.index[e._n1._id], s.index[e._n2._id]
                if i == j:
                    continue
                ai, aj = ang[ax[i]], ang[ax[j]]
                if ax[i] == ax[j]:
                    mid = ai + span * 0.12         # same axis: a narrow loop out to the side
                else:
                    d = (aj - ai + math.pi) % (2 * math.pi) - math.pi
                    mid = ai + d / 2
                p0, p3 = C[i], C[j]
                p1 = (cx + r[i] * math.cos(mid), cy + r[i] * math.sin(mid))
                p2 = (cx + r[j] * math.cos(mid), cy + r[j] * math.sin(mid))
                pts = []
                for q in range(1, 14):
                    u = q / 14
                    b0, b1, b2, b3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
                    pts.append((b0 * p0[0] + b1 * p1[0] + b2 * p2[0] + b3 * p3[0],
                                b0 * p0[1] + b1 * p1[1] + b2 * p2[1] + b3 * p3[1]))
                g.set_bends(e, pts)
        # 4. the axes, labeled
        session.view.guides = [
            {"x1": cx + inner * 0.6 * math.cos(a), "y1": cy + inner * 0.6 * math.sin(a),
             "x2": cx + (inner + length + 25) * math.cos(a), "y2": cy + (inner + length + 25) * math.sin(a),
             "label": f"{name} ({int((ax == q).sum())})"}
            for q, (a, name) in enumerate(zip(ang, names))]
        session.view.guides_note = f"position: {pname} ({transform})"
        session.view.changed()
        session.flush()

    @cmd
    def rotateLayout(degrees=90):
        """Turns the layout clockwise about its center.

        Arguments:
            degrees  how far to turn, in degrees (default 90)"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        C = s.pos + s.size / 2
        mid = (C.min(0) + C.max(0)) / 2
        t = math.radians(float(degrees))
        R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
        lay.apply(s, (C - mid) @ R.T + mid - s.size / 2)

    @cmd
    def mirrorLayout(horizontal=True):
        """Flips the layout.

        Arguments:
            horizontal  true (default) flips it left-right; false flips it upside
                        down"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        C = s.pos + s.size / 2
        k = 0 if horizontal else 1
        lo, hi = C[:, k].min(), C[:, k].max()
        C[:, k] = lo + hi - C[:, k]
        lay.apply(s, C - s.size / 2)

    @cmd
    def binPackLayout(rescale=True):
        """Packs the connected components next to each other.

        Arguments:
            rescale  true (default) first rescales the components to similar
                     densities; false packs them as they are"""
        s = lay.snap()
        lay.apply(s, _binpack_positions(s, bool(rescale)))

    @cmd
    def rescaleLayout(*d):
        """rescaleLayout(percent) scales the layout by percent (0.5 = half size)
        about its top-left corner; rescaleLayout(xpercent, ypercent) scales each
        axis separately; rescaleLayout(width, height) with integers fits the
        layout into a width x height box at the origin. rescaleLayout(nodes,
        percent) or rescaleLayout(nodes, xpercent, ypercent) spreads out (or
        draws together) just those nodes about their center, leaving the rest
        where they are (Gephi's Scale layout)."""
        if d and not isinstance(d[0], (int, float)) or d and isinstance(d[0], bool):
            part = [x for x in elements_of(d[0]) if isinstance(x, Node)]
            rest = d[1:]
            if len(rest) not in (1, 2):
                raise TypeError("rescaleLayout(nodes, percent) or rescaleLayout(nodes, xpercent, ypercent)")
            fx, fy = float(rest[0]), float(rest[-1])
            s = lay.snap()
            sel = np.array([s.index[n._id] for n in part if n._id in s.index], np.intp)
            if len(sel) < 2:
                return lay.finish()
            C = s.pos[sel] + s.size[sel] / 2
            mid = (C.min(0) + C.max(0)) / 2
            P = s.pos.copy()
            P[sel] = mid + (C - mid) * (fx, fy) - s.size[sel] / 2
            lay.apply(s, P)
            return
        s = lay.snap()
        if s.n < 2:
            return lay.finish()
        P = s.pos
        lo = P.min(0)
        if len(d) == 1:
            fx = fy = float(d[0])
        elif len(d) == 2:
            if all(isinstance(v, int) and not isinstance(v, bool) for v in d):
                lay.apply(s, _bbox_rescale(P, d[0], d[1]))
                return
            fx, fy = float(d[0]), float(d[1])
        else:
            raise TypeError("rescaleLayout(percent), rescaleLayout(xpercent, ypercent) "
                            "or rescaleLayout(width, height)")
        lay.apply(s, lo + (P - lo) * (fx, fy))

    @cmd
    def translateLayout(dx, dy):
        """Moves every node by the same amount.

        Arguments:
            dx  distance to move right (negative moves left)
            dy  distance to move down (negative moves up)"""
        s = lay.snap()
        lay.apply(s, s.pos + (float(dx), float(dy)))

    @cmd
    def moveLayout(x, y):
        """Moves the layout so its top-left corner is at (x, y).

        Arguments:
            x  new left edge
            y  new top edge"""
        s = lay.snap()
        if s.n == 0:
            return lay.finish()
        lay.apply(s, s.pos - s.pos.min(0) + (float(x), float(y)))

    return lay
