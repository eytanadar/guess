"""A circo-style layout (Six and Tollis's circular drawings, as Graphviz's circo
draws them): every biconnected block on its own circle, ordered to cut edge
crossings, and the blocks hung off each other around their shared nodes.

GUESS's own version, not Graphviz's code: the block tree comes from igraph (or
networkx), crossing reduction only recounts the moved node's chords (two chords
cross exactly when their ends alternate around the circle), and each attached
subtree is treated as a disk placed on a ring around its parent block's centre,
near the node that joins them, turned so that node's neighbours face it."""

import math

import numpy as np

CROSS_PASSES = 10


def _blocks(n, pairs):
    """Biconnected blocks of one connected piece as lists of local indices."""
    from . import igr
    ig = igr.module()
    if ig is not None:
        G = ig.Graph(n=n, edges=pairs.tolist())
        return [list(b) for b in G.biconnected_components()]
    import networkx as nx
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_edges_from(pairs.tolist())
    return [sorted(b) for b in nx.biconnected_components(G)]


def _chord_costs(T, q_u, X, Y, not_u):
    """For v placed at each of the positions T: crossings of the chords v-u (u at q_u)
    with the chords (X, Y) that touch neither v nor that u (not_u[k]: mask for u k)."""
    lo = np.minimum(T[:, None], q_u[None, :])[:, :, None]
    hi = np.maximum(T[:, None], q_u[None, :])[:, :, None]
    ix = (X > lo) & (X < hi)
    iy = (Y > lo) & (Y < hi)
    return ((ix ^ iy) & not_u[None, :, :]).sum((1, 2))


def order_circle(nodes, edges):
    """An order of `nodes` around a circle with few crossings among `edges` (pairs of
    nodes): a depth-first start from the busiest node, then passes moving each node
    next to one of its neighbours when that crosses fewer chords."""
    N = len(nodes)
    if N <= 3 or not len(edges):
        return list(nodes)
    loc = {v: i for i, v in enumerate(nodes)}
    E = np.array([(loc[a], loc[b]) for a, b in edges], np.intp)
    adj = [[] for _ in range(N)]
    for a, b in E.tolist():
        adj[a].append(b)
        adj[b].append(a)
    deg = np.array([len(x) for x in adj])
    seen = np.zeros(N, bool)
    order = []
    for s in np.argsort(-deg, kind="stable").tolist():
        if seen[s]:
            continue
        stack = [s]
        while stack:            # depth first, most connected neighbour last so it comes next
            v = stack.pop()
            if seen[v]:
                continue
            seen[v] = True
            order.append(v)
            stack.extend(sorted((u for u in adj[v] if not seen[u]), key=lambda u: deg[u]))
    pos = np.empty(N, float)
    pos[order] = np.arange(N)
    nbrs = [np.array(x, np.intp) for x in adj]
    first = None
    for _ in range(CROSS_PASSES):
        gain = 0
        for v in np.argsort(-deg, kind="stable").tolist():
            U = nbrs[v]
            if not len(U):
                continue
            keep = (E[:, 0] != v) & (E[:, 1] != v)
            Ek = E[keep]
            X, Y = pos[Ek[:, 0]], pos[Ek[:, 1]]
            not_u = (Ek[None, :, 0] != U[:, None]) & (Ek[None, :, 1] != U[:, None])
            q_u = pos[U]
            T = np.concatenate([[pos[v]], q_u - 0.5, q_u + 0.5])
            cost = np.zeros(len(T), np.int64)
            step = max(1, 2_000_000 // max(1, len(U) * len(Ek)))
            for lo in range(0, len(T), step):
                cost[lo:lo + step] = _chord_costs(T[lo:lo + step], q_u, X, Y, not_u)
            best = int(np.argmin(cost))
            if cost[best] < cost[0]:
                gain += int(cost[0] - cost[best])
                pos[v] = T[best]
                pos[np.argsort(pos, kind="stable")] = np.arange(N)     # back to ranks 0..N-1
        first = first or gain
        if gain <= 0.05 * first:        # later passes win little (3000 nodes: 2% more for 4x the time)
            break
    return [nodes[i] for i in np.argsort(pos, kind="stable")]


def _rot(P, a):
    c, s = math.cos(a), math.sin(a)
    return P @ np.array([[c, s], [-s, c]])


def circo_positions(n, pairs, size, mindist, leaf_rows=1, root_node=None, one_block=False):
    """Centres (n x 2) for one connected piece: n nodes, `pairs` its distinct undirected
    edges (local indices), `size` each node's largest side, `mindist` the gap between
    neighbours on a circle; leaf_rows > 1 staggers a node's leaves (neighbours with no
    other ties) over that many rows when it has at least twice as many. root_node: the
    middle block is the biggest one holding it; one_block: every node on one circle."""
    if n == 1:
        return np.zeros((1, 2))
    blocks = [list(range(n))] if one_block else _blocks(n, pairs)
    of = [[] for _ in range(n)]
    for b, nodes in enumerate(blocks):
        for v in nodes:
            of[v].append(b)
    pool = [b for b in range(len(blocks)) if root_node in blocks[b]] if root_node is not None else []
    root = max(pool or range(len(blocks)), key=lambda b: (len(blocks[b]), -b))
    attach = {root: None}
    owned, children, order = {}, {}, [root]
    for b in order:                                     # breadth first over the block tree
        owned[b] = [v for v in blocks[b] if v != attach[b]]
        children[b] = []
        for v in owned[b]:
            for c in of[v]:
                if c not in attach:
                    attach[c] = v
                    children[b].append((v, c))
                    order.append(c)
    nb = [set() for _ in range(n)]
    for a, b in pairs.tolist():
        nb[a].add(b)
        nb[b].add(a)
    done = {}                  # block -> (node ids, positions about its centre, radius, parent-side angle)
    for b in reversed(order):
        own = owned[b]
        mine = set(own)
        inner = [(a, c) for a in own for c in nb[a] if c in mine and a < c]
        circ = order_circle(own, inner)
        N = len(circ)
        big = max(float(size[v]) for v in circ)
        r = 0.0 if N == 1 else (mindist + big) / (2 * math.sin(math.pi / N))
        theta = 2 * math.pi * np.arange(N) / N
        P = np.stack([r * np.cos(theta), r * np.sin(theta)], 1)
        ids = list(circ)
        at = {v: k for k, v in enumerate(circ)}
        kids = {}
        for v, c in children[b]:
            kids.setdefault(v, []).append(c)
        # the side facing the parent: where this block's nodes tied to the joining node sit
        a = attach[b]
        if a is None:
            side = anchor = None
        elif N == 1:
            side, anchor = math.pi, P[0].copy()
        else:
            tied = [at[v] for v in circ if a in nb[v]]
            anchor = P[tied].mean(0)
            if np.hypot(*anchor) < 1e-9:
                anchor = P[tied[0]].copy()
            side = math.atan2(anchor[1], anchor[0])
        hosts = sorted(kids, key=lambda v: at[v])
        need = {v: sum(2 * done[c][2] + mindist for c in kids[v]) for v in hosts}
        room = {}                          # each host's wedge (lo, hi) around its own angle
        if N == 1:
            half_span = math.pi * (0.75 if side is not None else 1.0)
            room[circ[0]] = (-half_span, half_span)
        elif len(hosts) == 1:
            a0 = float(theta[at[hosts[0]]])
            half_span = math.pi * (0.5 if side is not None else 0.75)
            room[hosts[0]] = (a0 - half_span, a0 + half_span)
        else:
            # neighbouring hosts split the angle between them by how much room their children need
            ang = [float(theta[at[v]]) for v in hosts]
            cut = []
            for k, v in enumerate(hosts):
                w = hosts[(k + 1) % len(hosts)]
                gap = (ang[(k + 1) % len(hosts)] - ang[k]) % (2 * math.pi) or 2 * math.pi
                cut.append(ang[k] + gap * need[v] / (need[v] + need[w]))
            for k, v in enumerate(hosts):
                lo = cut[k - 1] if cut[k - 1] <= ang[k] else cut[k - 1] - 2 * math.pi
                room[v] = (lo, cut[k])
        parts = [P]
        for v in hosts:
            leaves = [c for c in kids[v] if len(done[c][0]) == 1] if leaf_rows > 1 else []
            if len(leaves) < 2 * leaf_rows:
                leaves = []
            cs = sorted((c for c in kids[v] if c not in leaves), key=lambda c: done[c][2])
            cs = cs[0::2][::-1] + ([None] if leaves else []) + cs[1::2]   # biggest in the middle; None: the leaves
            radii = [done[c][2] if c is not None else 0.0 for c in cs]
            base = float(theta[at[v]]) if N > 1 else 0.0
            lo, hi = room[v]
            near = [r + mindist + R for R in radii]  # each child as close as it can come
            if leaves:
                leaf = max(done[c][2] for c in leaves)
                step = 2 * leaf + mindist
                cols = -(-len(leaves) // leaf_rows)
                k = cs.index(None)
                near[k] = r + mindist + leaf

            def fan(L):
                rings = [max(d, L) for d in near]
                hw = [math.asin(min(1.0, (R + mindist / 2) / q)) for R, q in zip(radii, rings)]
                if leaves:                           # staggered rows: each row one leaf in leaf_rows
                    hw[k] = cols * step / rings[k] / 2
                return rings, hw
            L = min(near)
            rings, hw = fan(L)
            while 2 * sum(hw) > hi - lo:             # push the small ones out together until all fit
                L *= 1.05
                rings, hw = fan(L)
            total = 2 * sum(hw)
            phi = min(max(base - total / 2, lo), hi - total)
            pv = P[at[v]]          # (this block's own circle is still about its centre here)
            for c, R, h, q in zip(cs, radii, hw, rings):
                if c is None:
                    for j, lf in enumerate(leaves):
                        a_ = phi + (j + 0.5) * 2 * h / len(leaves)
                        d_ = q + (j % leaf_rows) * step
                        ids.extend(done[lf][0])
                        parts.append(np.array([[d_ * math.cos(a_), d_ * math.sin(a_)]]) + (pv if N == 1 else 0))
                        del done[lf]
                    phi += 2 * h
                    continue
                phi += h
                centre = np.array([q * math.cos(phi), q * math.sin(phi)])
                if N == 1:
                    centre += pv
                cid, cP, _, cside = done.pop(c)
                to_host = pv - centre
                turn = math.atan2(to_host[1], to_host[0]) - cside
                ids.extend(cid)
                parts.append(_rot(cP, turn) + centre)
                phi += h
        Pall = np.concatenate(parts)
        half = np.array([float(size[v]) / 2 for v in ids])[:, None]
        # the subtree's disk centres on its box, not on this block (circo "coalesces" likewise):
        # a subtree hanging off one side then sits close to its parent instead of a whole radius away
        mid = ((Pall - half).min(0) + (Pall + half).max(0)) / 2
        Pall = Pall - mid
        R = float((np.hypot(Pall[:, 0], Pall[:, 1]) + half[:, 0]).max())
        if anchor is not None:
            d = anchor - mid
            if np.hypot(*d) > 1e-9:
                side = math.atan2(d[1], d[0])
        done[b] = (ids, Pall, R, side if side is not None else 0.0)
    ids, P = done[root][:2]
    out = np.zeros((n, 2))
    out[ids] = P
    return out


def ring_positions(n, pairs, size, ranksep, root=None):
    """(ranksep: one gap, or a list of gaps ring by ring, the last repeating outward.)"""
    seps = [float(x) for x in np.atleast_1d(ranksep)]
    return _rings(n, pairs, size, seps, root)


def _rings(n, pairs, size, seps, root):
    """Centres (n x 2) for one connected piece on rings around `root` (default: the middle
    of a longest shortest path), like Graphviz's twopi: a breadth-first tree, each node
    given a wedge of angle by the leaves below it. Unlike twopi, whose rings sit a fixed
    `ranksep` apart (so crowded rings overlap), each ring is as small as it can be while
    neighbours on it stay clear of each other, and at least `ranksep` outside the last."""
    if n == 1:
        return np.zeros((1, 2))
    nb = [[] for _ in range(n)]
    for a, b in pairs.tolist():
        nb[a].append(b)
        nb[b].append(a)

    def bfs(s):
        par = np.full(n, -1, np.intp)
        dep = np.full(n, -1, np.intp)
        dep[s] = 0
        order = [s]
        for v in order:
            for u in nb[v]:
                if dep[u] < 0:
                    dep[u] = dep[v] + 1
                    par[u] = v
                    order.append(u)
        return order, par, dep
    if root is None:                     # two sweeps find a longest path; its middle is central
        order, _, dep = bfs(0)
        far = order[-1]
        order, par, dep = bfs(far)
        path = [order[-1]]
        while par[path[-1]] >= 0:
            path.append(int(par[path[-1]]))
        root = path[len(path) // 2]
    order, par, dep = bfs(root)
    leaves = np.zeros(n)
    kids = [[] for _ in range(n)]
    for v in order[1:]:
        kids[par[v]].append(v)
    for v in reversed(order):
        leaves[v] = sum(leaves[k] for k in kids[v]) if kids[v] else 1.0
    lo = np.zeros(n)
    hi = np.zeros(n)
    hi[root] = 2 * math.pi
    for v in order:                      # split each wedge among the children by their leaves
        a = lo[v]
        for k in kids[v]:
            lo[k] = a
            a += (hi[v] - lo[v]) * leaves[k] / leaves[v]
            hi[k] = a
    ang = (lo + hi) / 2
    radius = np.zeros(n)
    r = 0.0
    for d in range(1, int(dep.max()) + 1):
        ring = np.flatnonzero(dep == d)
        o = ring[np.argsort(ang[ring])]
        sep = seps[min(d, len(seps)) - 1]
        r = r + sep
        if len(o) > 1:
            gaps = np.diff(np.concatenate([ang[o], [ang[o[0]] + 2 * math.pi]]))
            need = (size[o] + np.roll(size[o], -1)) / 2 + min(seps) / 4
            ok = gaps > 1e-12
            r = max(r, float((need[ok] / (2 * np.sin(np.minimum(gaps[ok], math.pi) / 2))).max()))
        radius[ring] = r
    return np.stack([radius * np.cos(ang), radius * np.sin(ang)], 1)


def pieces(n, pairs):
    """Connected pieces (lists of indices, largest first) of n nodes joined by pairs."""
    parent = np.arange(n)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in pairs.tolist():
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    roots = np.array([find(x) for x in range(n)])
    out = [np.flatnonzero(roots == r).tolist() for r in np.unique(roots)]
    return sorted(out, key=len, reverse=True)
