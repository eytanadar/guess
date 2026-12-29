"""How a network changes over time: growth statistics, hop plots, temporal
motifs and community tracking.

    statsOverTime(year)              nodes, edges, density, giant piece, effective
                                     diameter, clustering as the graph grows by year
    statsOverTime(states=true)       the same over saved states (saveState)
    hopPlot()                        share of node pairs within h hops
    effectiveDiameter()              hops within which 90% of connected pairs lie
    temporalMotifs(time, 3600)       the 36 three-event motifs within an hour
    trackCommunities(community)      communities matched across saved states

Ported from / modeled on SNAP (BSD-3, Copyright (c) 2007-2019 Jure
Leskovec): snap-core timenet.h / examples/netevol (statistics over time),
anf.cpp CalcEffDiam (effective diameter), snap-adv temporalmotifs.cpp (the
fast star, triangle and two-node temporal motif counters), cmty.h
CmtyEvolution (community evolution). Papers:
- Leskovec, Kleinberg, Faloutsos, "Graphs over time: densification laws,
  shrinking diameters and possible explanations", KDD 2005.
- Paranjape, Benson, Leskovec, "Motifs in temporal networks", WSDM 2017.
- Greene, Doyle, Cunningham, "Tracking the evolution of communities in
  dynamic social networks", ASONAM 2010 (Jaccard matching, threshold 0.3).
"""
import math
import random
from collections import Counter, defaultdict

import numpy as np

from . import colors
from .outformats import run_link

from .model import EDGE, INT, NODE, Field, GSet, GuessError, density_of
from .timeline import _num, duration, fmt_time, is_dates, to_time

MEASURES = ("nodes", "edges", "density", "giant", "diameter", "clustering")
YEAR = 31556952.0


# ---------------------------------------------------------------- helpers

def _field(gr, f, what):
    if isinstance(f, Field):
        return f
    name = str(getattr(f, "name", f))
    got = gr.edge_schema.get(name) or gr.node_schema.get(name)
    if got is None:
        raise GuessError(f"{what}: no node or edge field {name!r}")
    return got


def _reader(field, elems):
    """(value -> float or None, dates?) for a field of numbers or dates."""
    dates = is_dates(field.get(x) for x in elems)
    return (to_time if dates else _num), dates


def _sources(n, samples, cap, seed=0):
    """BFS sources: all nodes, or a seeded sample (samples=k, or `cap` when n is large)."""
    k = n if samples is None and n <= 2 * cap else (cap if samples is None else int(samples))
    if k >= n:
        return None
    return sorted(random.Random(seed).sample(range(n), max(1, k)))


def _dist_counts(n, pairs, sources):
    """counts[h] = (source, node) pairs at h hops (each source with itself at 0,
    as SNAP counts them); sources None = every node. Direction ignored."""
    from . import igr
    ig = igr.module()
    if ig is not None and n:
        G = ig.Graph(n=n, edges=pairs)
        if sources is None:
            counts = [n]
            for lo, _hi, c in G.path_length_hist(directed=False).bins():
                while len(counts) <= int(lo):
                    counts.append(0)
                counts[int(lo)] += 2 * int(c)          # igraph counts each unordered pair once
            return counts
        total = np.zeros(1, dtype=np.intp)
        for k in range(0, len(sources), 64):
            D = np.asarray(G.distances(source=sources[k:k + 64]), dtype=float)
            c = np.bincount(D[np.isfinite(D)].astype(np.intp))
            if len(c) > len(total):
                total = np.pad(total, (0, len(c) - len(total)))
            total[:len(c)] += c
        return [int(x) for x in total]
    adj = [[] for _ in range(n)]
    for a, b in pairs:
        adj[a].append(b)
        adj[b].append(a)
    counts = []
    seen = [-1] * n
    for s in (range(n) if sources is None else sources):
        seen[s] = s
        frontier, h = [s], 0
        while frontier:
            if len(counts) <= h:
                counts.append(0)
            counts[h] += len(frontier)
            nxt = []
            for u in frontier:
                for w in adj[u]:
                    if seen[w] != s:
                        seen[w] = s
                        nxt.append(w)
            frontier, h = nxt, h + 1
    return counts


def hyperanf(n, src, dst, b=7, seed=0):
    """Approximate counts[h] (as _dist_counts) by HyperANF (Boldi, Rosa, Vigna
    2011): a HyperLogLog counter of 2^b registers per node; at each step a node's
    counter absorbs those of the nodes its arcs src -> dst point to, so after h
    steps it counts the nodes within h hops. Memory n x 2^b bytes; one pass over
    the arcs per step. b=7 (128 registers): ~1% error on average path length
    and effective diameter (b=6 ~1.5% and biased low, b=8 ~0.7% at twice the time
    and memory); 22 s and under 1 GB on a 1M-node Barabasi-Albert graph."""
    m = 1 << b
    src, dst = np.asarray(src, np.int64), np.asarray(dst, np.int64)
    order = np.argsort(src, kind="stable")
    src, dst = src[order], dst[order]
    with np.errstate(over="ignore"):                       # splitmix64: uint64 wraps on purpose
        x = np.arange(n, dtype=np.uint64) + np.uint64(seed + 1) * np.uint64(0x9E3779B97F4A7C15)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    w = x >> np.uint64(b)                                   # 64-b bits; rho = leading zeros + 1
    bits = np.zeros(n, np.int64)
    for s in (32, 16, 8, 4, 2, 1):
        big = w >= (np.uint64(1) << np.uint64(s))
        bits[big] += s
        w[big] >>= np.uint64(s)
    bits += (w > 0)
    reg = np.zeros((n, m), np.uint8)
    reg[np.arange(n), (x & np.uint64(m - 1)).astype(np.int64)] = (64 - b) - bits + 1
    pow2 = 2.0 ** -np.arange(66)
    alpha = 0.7213 / (1 + 1.079 / m) if m >= 128 else {16: 0.673, 32: 0.697, 64: 0.709}[m]

    def total(r):
        out = 0.0
        for k in range(0, n, 65536):                       # rows in chunks: the float table is 8x the registers
            c = r[k:k + 65536]
            e = alpha * m * m / pow2[c].sum(axis=1)
            zeros = (c == 0).sum(axis=1)
            small = (e <= 2.5 * m) & (zeros > 0)
            e[small] = m * np.log(m / zeros[small])
            out += e.sum()
        return out
    last, counts = total(reg), []
    counts.append(last)
    chunk = max(1, (1 << 20) // m)                         # ~1 MB of gathered registers: stays in cache (4x faster than 128 MB)
    while len(src):
        new = reg.copy()
        for lo in range(0, len(src), chunk):
            s_ = src[lo:lo + chunk]
            heads = np.flatnonzero(np.r_[True, s_[1:] != s_[:-1]])
            rows = s_[heads]                               # sorted, so each row once per chunk
            new[rows] = np.maximum(new[rows], np.maximum.reduceat(reg[dst[lo:lo + chunk]], heads, axis=0))
        if np.array_equal(new, reg):
            break
        reg = new
        now = total(reg)
        counts.append(max(now - last, 0.0))
        last = max(now, last)
    return counts


def eff_diameter(counts, q=0.9):
    """Interpolated hops at which a share q of the reachable pairs lie (SNAP CalcEffDiam)."""
    cdf = np.cumsum(counts, dtype=float)
    if not len(cdf) or cdf[-1] == 0:
        return 0.0
    eff = q * cdf[-1]
    k = int(np.searchsorted(cdf, eff, side="right"))      # first h with cdf > eff
    if k >= len(cdf):
        return float(len(cdf) - 1)
    if k == 0:
        return 1.0
    d = cdf[k] - cdf[k - 1]
    return float(k) if d == 0 else float((k - 1) + (eff - cdf[k - 1]) / d)


def anf_counts(n, pairs, seed=0):
    """hyperanf over undirected pairs (both directions), scaled so the counts sum
    to the exact number of connected (ordered) pairs: the counters of a component
    all end equal, so the total is off by one counter's error (~9%) without it."""
    a = np.asarray(pairs, np.int64).reshape(-1, 2)
    c = np.asarray(hyperanf(n, np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 0]], seed=seed))
    return list(c * (sum(k * k for k in _component_sizes(n, pairs)) / c.sum()))


def _simple(pairs):
    return list({(a, b) if a < b else (b, a) for a, b in pairs if a != b})


def _avg_clustering(n, pairs):
    from . import igr
    ig = igr.module()
    if ig is not None:
        return float(ig.Graph(n=n, edges=pairs).transitivity_avglocal_undirected(mode="zero")) if n else 0.0
    adj = [set() for _ in range(n)]
    for a, b in pairs:
        adj[a].add(b)
        adj[b].add(a)
    tot = 0.0
    for v in range(n):
        d = len(adj[v])
        if d > 1:
            links = sum(len(adj[u] & adj[v]) for u in adj[v]) / 2
            tot += 2 * links / (d * (d - 1))
    return tot / n if n else 0.0


def _giant(n, pairs):
    return max(_component_sizes(n, pairs), default=0)


def _component_sizes(n, pairs):
    from . import igr
    ig = igr.module()
    if ig is not None:
        return ig.Graph(n=n, edges=pairs).connected_components().sizes()
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
    sizes = defaultdict(int)
    for v in range(n):
        sizes[find(v)] += 1
    return list(sizes.values())


def snapshot_stats(n, raw_edges, pairs, measures, samples=None, density=None):
    """Measures of one snapshot: n nodes 0..n-1, raw edge count, simple undirected pairs;
    density, when given, replaces the undirected one (as density() computes it)."""
    out = {}
    for m in measures:
        if m == "nodes":
            out[m] = n
        elif m == "edges":
            out[m] = raw_edges
        elif m == "density":
            d = density if density is not None else (2 * len(pairs) / (n * (n - 1)) if n > 1 else 0.0)
            out[m] = round(d, 6)
        elif m == "giant":
            out[m] = round(_giant(n, pairs) / n, 4) if n else 0.0
        elif m == "diameter":
            out[m] = round(eff_diameter(_dist_counts(n, pairs, _sources(n, samples, 200))), 3) if n else 0.0
        elif m == "clustering":
            out[m] = round(_avg_clustering(n, pairs), 4)
    return out


def densification(rows):
    """Exponent a of edges ~ nodes^a (least squares on logs), or None."""
    pts = [(r["nodes"], r["edges"]) for r in rows if r.get("nodes", 0) > 1 and r.get("edges", 0) > 0]
    if len({p[0] for p in pts}) < 3:
        return None
    x, y = np.log([p[0] for p in pts]), np.log([p[1] for p in pts])
    a, b = np.polyfit(x, y, 1)
    return float(a), float(b)


# ---------------------------------------------------------- temporal motifs

def _count3(seq, times, delta, size):
    """SNAP ThreeTEdgeMotifCounter: c3[i][j][k] = ordered event triples i, j, k
    (in sequence order) spanning at most delta."""
    c1 = [0] * size
    c2 = [[0] * size for _ in range(size)]
    c3 = [[[0] * size for _ in range(size)] for _ in range(size)]
    start = 0
    for end, ev in enumerate(seq):
        te = times[end]
        while times[start] + delta < te:
            e = seq[start]
            c1[e] -= 1
            row = c2[e]
            for i in range(size):
                row[i] -= c1[i]
            start += 1
        for i in range(size):
            c2i, c3i = c2[i], c3[i]
            for j in range(size):
                c3i[j][ev] += c2i[j]
        for i in range(size):
            c2[i][ev] += c1[i]
        c1[ev] += 1
    return c3


def _stars(evs, T, K, delta, pre_c, pos_c, mid_c):
    """SNAP ThreeTEdgeStarCounter at one center. evs: [(rank, nbr, dir)] sorted;
    dir 0 = out of the center. Counts flattened as i*4 + j*2 + k."""
    pre_n = [[0] * K, [0] * K]
    pos_n = [[0] * K, [0] * K]
    pre_s = [0] * 4
    pos_s = [0] * 4
    mid_s = [0] * 4
    L = len(evs)
    start = end = 0
    for j in range(L):
        tj = T[evs[j][0]]
        while start < L and T[evs[start][0]] < tj - delta:          # PopPre
            _, nb, d = evs[start]
            pre_n[d][nb] -= 1
            pre_s[d * 2] -= pre_n[0][nb]
            pre_s[d * 2 + 1] -= pre_n[1][nb]
            start += 1
        while end < L and T[evs[end][0]] <= tj + delta:             # PushPos
            _, nb, d = evs[end]
            pos_s[d] += pos_n[0][nb]
            pos_s[2 + d] += pos_n[1][nb]
            pos_n[d][nb] += 1
            end += 1
        _, nb, d = evs[j]
        pos_n[d][nb] -= 1                                            # PopPos
        pos_s[d * 2] -= pos_n[0][nb]
        pos_s[d * 2 + 1] -= pos_n[1][nb]
        mid_s[d] -= pre_n[0][nb]                                     # ProcessCurrent
        mid_s[2 + d] -= pre_n[1][nb]
        for i in (0, 1):
            for k in (0, 1):
                pre_c[i * 4 + k * 2 + d] += pre_s[i * 2 + k]
                pos_c[d * 4 + i * 2 + k] += pos_s[i * 2 + k]
                mid_c[i * 4 + d * 2 + k] += mid_s[i * 2 + k]
        mid_s[d * 2] += pos_n[0][nb]
        mid_s[d * 2 + 1] += pos_n[1][nb]
        pre_s[d] += pre_n[0][nb]                                     # PushPre
        pre_s[2 + d] += pre_n[1][nb]
        pre_n[d][nb] += 1


def _triads(evs, T, K, delta, counts):
    """SNAP ThreeTEdgeTriadCounter for one edge (u = nbr 0, v = nbr 1).
    evs: [(rank, nbr, dir, u_or_v)] sorted. Flattened as a*4 + b*2 + c."""
    pre_n = [[0] * K for _ in range(4)]          # [dir*2 + u_or_v][nbr]
    pos_n = [[0] * K for _ in range(4)]
    pre_s = [0] * 8
    pos_s = [0] * 8
    mid_s = [0] * 8
    L = len(evs)
    start = end = 0
    for j in range(L):
        tj = T[evs[j][0]]
        while start < L and T[evs[start][0]] < tj - delta:          # PopPre
            _, nb, d, uv = evs[start]
            if nb > 1:
                pre_n[d * 2 + uv][nb] -= 1
                for i in (0, 1):
                    pre_s[uv * 4 + d * 2 + i] -= pre_n[i * 2 + 1 - uv][nb]
            start += 1
        while end < L and T[evs[end][0]] <= tj + delta:             # PushPos
            _, nb, d, uv = evs[end]
            if nb > 1:
                for i in (0, 1):
                    pos_s[(1 - uv) * 4 + i * 2 + d] += pos_n[i * 2 + 1 - uv][nb]
                pos_n[d * 2 + uv][nb] += 1
            end += 1
        _, nb, d, uv = evs[j]
        if nb > 1:
            pos_n[d * 2 + uv][nb] -= 1                               # PopPos
            for i in (0, 1):
                pos_s[uv * 4 + d * 2 + i] -= pos_n[i * 2 + 1 - uv][nb]
            for i in (0, 1):                                         # ProcessCurrent
                mid_s[(1 - uv) * 4 + i * 2 + d] -= pre_n[i * 2 + 1 - uv][nb]
                mid_s[uv * 4 + d * 2 + i] += pos_n[i * 2 + 1 - uv][nb]
            for i in (0, 1):                                         # PushPre
                pre_s[(1 - uv) * 4 + i * 2 + d] += pre_n[i * 2 + 1 - uv][nb]
            pre_n[d * 2 + uv][nb] += 1
        else:
            a = 1 if (nb == 0 and d == 0) or (nb == 1 and d == 1) else 0
            b = 1 - a
            M, P, R = mid_s, pos_s, pre_s
            counts[0] += M[a * 4 + 0] + P[a * 4 + 1] + R[b * 4 + 3]
            counts[4] += M[a * 4 + 2] + P[b * 4 + 1] + R[b * 4 + 1]
            counts[2] += M[b * 4 + 0] + P[a * 4 + 3] + R[b * 4 + 2]
            counts[6] += M[b * 4 + 2] + P[b * 4 + 3] + R[b * 4 + 0]
            counts[1] += M[a * 4 + 1] + P[a * 4 + 0] + R[a * 4 + 3]
            counts[5] += M[a * 4 + 3] + P[b * 4 + 0] + R[a * 4 + 1]
            counts[3] += M[b * 4 + 1] + P[a * 4 + 2] + R[a * 4 + 2]
            counts[7] += M[b * 4 + 3] + P[b * 4 + 2] + R[a * 4 + 0]


def motif_counts(events, delta):
    """The 6 x 6 grid of 3-edge delta-temporal motifs (Paranjape et al. 2017,
    Fig. 2): events [(t, src, dst)] with int nodes; self-loops ignored; ties
    in time keep the given order. grid[i][j] is M_{i+1,j+1}."""
    delta = float(delta)
    evs = sorted((float(t), k, a, b) for k, (t, a, b) in enumerate(events) if a != b)
    T = [e[0] for e in evs]
    data = defaultdict(list)                     # (u, v) -> ranks of u -> v events
    for r, (_t, _k, a, b) in enumerate(evs):
        data[(a, b)].append(r)
    nbrs = defaultdict(set)
    for a, b in data:
        nbrs[a].add(b)
        nbrs[b].add(a)

    # two-node motifs per unordered pair; their counts are also removed from the star counts
    grid = [[0] * 6 for _ in range(6)]
    two = [0] * 4
    sub = [0] * 8
    pair_events = {}
    for a, b in data:
        if a > b and (b, a) in data:
            continue
        u, v = (a, b) if a < b else (b, a)
        seq = sorted([(r, 0) for r in data.get((u, v), ())] + [(r, 1) for r in data.get((v, u), ())])
        pair_events[(u, v)] = len(seq)
        c = _count3([s[1] for s in seq], [T[s[0]] for s in seq], delta, 2)
        two[0] += c[0][1][0] + c[1][0][1]
        two[1] += c[1][0][0] + c[0][1][1]
        two[2] += c[0][0][0] + c[1][1][1]
        two[3] += c[0][0][1] + c[1][1][0]
        for i in range(8):
            x, y, z = i >> 2, (i >> 1) & 1, i & 1
            sub[i] += c[x][y][z] + c[1 - x][1 - y][1 - z]
    grid[4][0], grid[4][1], grid[5][0], grid[5][1] = two

    pre, pos, mid = [0] * 8, [0] * 8, [0] * 8
    for c, ns in nbrs.items():
        evc = []
        for k, w in enumerate(ns):
            evc += [(r, k, 0) for r in data.get((c, w), ())]
            evc += [(r, k, 1) for r in data.get((w, c), ())]
        evc.sort()
        _stars(evc, T, len(ns), delta, pre, pos, mid)
    for i in range(8):
        pre[i] -= sub[i]
        pos[i] -= sub[i]
        mid[i] -= sub[i]
    P = lambda a, b, c: pre[a * 4 + b * 2 + c]      # noqa: E731
    Q = lambda a, b, c: pos[a * 4 + b * 2 + c]      # noqa: E731
    Mi = lambda a, b, c: mid[a * 4 + b * 2 + c]     # noqa: E731
    grid[0][0], grid[0][1], grid[0][4], grid[0][5] = Mi(1, 1, 1), Mi(1, 1, 0), Q(1, 1, 0), Q(1, 1, 1)
    grid[1][0], grid[1][1], grid[1][4], grid[1][5] = Mi(1, 0, 1), Mi(1, 0, 0), Q(1, 0, 0), Q(1, 0, 1)
    grid[2][0], grid[2][1], grid[2][2], grid[2][3] = Mi(0, 1, 0), Mi(0, 1, 1), Q(0, 1, 0), Q(0, 1, 1)
    grid[3][0], grid[3][1], grid[3][2], grid[3][3] = Mi(0, 0, 0), Mi(0, 0, 1), Q(0, 0, 0), Q(0, 0, 1)
    grid[4][2], grid[4][3], grid[4][4], grid[4][5] = P(0, 1, 0), P(0, 1, 1), P(1, 0, 0), P(1, 0, 1)
    grid[5][2], grid[5][3], grid[5][4], grid[5][5] = P(0, 0, 0), P(0, 0, 1), P(1, 1, 0), P(1, 1, 1)

    # triangles: each static triangle is counted on its busiest edge
    order = {v: i for i, v in enumerate(sorted(nbrs, key=lambda v: (len(nbrs[v]), v)))}
    assigned = defaultdict(list)
    ev = lambda x, y: pair_events[(x, y) if x < y else (y, x)]      # noqa: E731
    for u in nbrs:
        hi = [w for w in nbrs[u] if order[w] > order[u]]
        for i, v in enumerate(hi):
            nv = nbrs[v]
            for w in hi[i + 1:]:
                if w in nv:
                    cuv, cuw, cvw = ev(u, v), ev(u, w), ev(v, w)
                    if cuv >= max(cuw, cvw):
                        assigned[(min(u, v), max(u, v))].append(w)
                    elif cuw >= max(cuv, cvw):
                        assigned[(min(u, w), max(u, w))].append(v)
                    else:
                        assigned[(min(v, w), max(v, w))].append(u)
    tri = [0] * 8
    for (u, v), ws in assigned.items():
        evt = [(r, 0, 0, 1) for r in data.get((u, v), ())] + [(r, 1, 0, 0) for r in data.get((v, u), ())]
        for k, w in enumerate(ws, 2):
            evt += [(r, k, 0, 0) for r in data.get((w, u), ())]
            evt += [(r, k, 0, 1) for r in data.get((w, v), ())]
            evt += [(r, k, 1, 0) for r in data.get((u, w), ())]
            evt += [(r, k, 1, 1) for r in data.get((v, w), ())]
        evt.sort()
        _triads(evt, T, len(ws) + 2, delta, tri)
    t = lambda a, b, c: tri[a * 4 + b * 2 + c]      # noqa: E731
    grid[0][2], grid[0][3], grid[1][2], grid[1][3] = t(0, 0, 0), t(0, 0, 1), t(0, 1, 0), t(0, 1, 1)
    grid[2][4], grid[2][5], grid[3][4], grid[3][5] = t(1, 0, 0), t(1, 0, 1), t(1, 1, 0), t(1, 1, 1)
    return grid


TWO_NODE = {(4, 0), (4, 1), (5, 0), (5, 1)}
TRIANGLES = {(0, 2), (0, 3), (1, 2), (1, 3), (2, 4), (2, 5), (3, 4), (3, 5)}


# ------------------------------------------------------------- community tracking

def track(groups, threshold=0.3):
    """groups: [{value: set(nodes)}] per state. Returns (ids, rows): ids[s][value]
    = stable community id; rows of events between consecutive states."""
    nxt = 0
    ids = [{}]
    for v, _m in sorted(groups[0].items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
        ids[0][v] = nxt
        nxt += 1
    rows = []
    for s in range(1, len(groups)):
        A, B = groups[s - 1], groups[s]
        where = {x: a for a, mem in A.items() for x in mem}
        inter = defaultdict(int)
        for b, mem in B.items():
            for x in mem:
                if x in where:
                    inter[(where[x], b)] += 1
        match = sorted(((c / (len(A[a]) + len(B[b]) - c), a, b) for (a, b), c in inter.items()
                        if c / (len(A[a]) + len(B[b]) - c) >= threshold),
                       key=lambda m: (-m[0], str(m[1]), str(m[2])))
        preds, succs, best = defaultdict(list), defaultdict(list), {}
        for j, a, b in match:
            preds[b].append(a)
            succs[a].append(b)
            best[b] = max(best.get(b, 0.0), j)
        cur, used = {}, set()
        for j, a, b in match:                # the closest match keeps the id
            if b not in cur and a not in used:
                cur[b] = ids[-1][a]
                used.add(a)
        for b, _m in sorted(B.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
            if b not in cur:
                cur[b] = nxt
                nxt += 1
        ids.append(cur)
        for b, mem in sorted(B.items(), key=lambda kv: cur[kv[0]]):
            p = preds.get(b, [])
            if not p:
                ev = "birth"
            elif len(p) > 1:
                ev = "merge"
            elif len(succs[p[0]]) > 1:
                ev = "split"
            else:
                d = len(mem) - len(A[p[0]])
                ev = "growth" if d > 0 else "shrink" if d < 0 else "continue"
            rows.append({"step": s, "event": ev, "community": cur[b], "size": len(mem),
                         "from": sorted(ids[-2][a] for a in p), "jaccard": round(best.get(b, 0.0), 3),
                         "_members": mem, "_from": [x for a in p for x in A[a]]})
        for a, mem in A.items():
            if not succs.get(a):
                rows.append({"step": s, "event": "death", "community": ids[-2][a], "size": len(mem),
                             "from": [ids[-2][a]], "jaccard": 0.0, "_members": mem, "_from": mem})
    return ids, rows


# ------------------------------------------------------------------ commands

def install(session):
    def g():
        return session.graph

    def _state_names(gr, states):
        saved = list(getattr(gr, "states", {}) or {})
        if states is None or states is True or states == "all":
            return saved
        names = list(states) if isinstance(states, (list, tuple)) else [states]
        for s in names:
            gr.state_lookup(s)                   # a clear error for unknown names
        return names

    def _custom(custom, state, ns, es, names):
        """Each custom measure on what a step shows: a saved state (loaded), or the nodes
        ns and edges es (shown, the rest hidden). names collects the columns."""
        from .outformats import Formatted
        gr = g()
        if state is not False:
            session.ns["loadState"](state)
        else:
            on_n, on_e = set(ns), set(es)
            for v in gr._nodes_list():
                v.visible = v in on_n
            for e in gr._edges_list():
                e.visible = e in on_e
        out = {}
        with session.ns["shownOnly"]():
            for k, m in enumerate(custom):
                try:
                    v = m()
                except GuessError:              # undefined on this step (transitivity with no two-paths): blank
                    v = None
                name = getattr(m, "__name__", "")
                name = name if name.isidentifier() else f"measure{k + 1}"
                v = v.value if isinstance(v, Formatted) else v
                for c, x in (v.items() if isinstance(v, dict) else [(name, v)]):
                    out[str(c)] = round(x, 6) if isinstance(x, float) else x
                    names[str(c)] = True
        return out

    def _plot(data, title, xlabel, ylabel, **kw):
        session.ns["plotLine"](data, title=title, xlabel=xlabel, ylabel=ylabel, **kw)

    def statsOverTime(time=None, steps=10, measures=MEASURES, states=None, show=True):
        """Measure the graph as it grows: at several times from the first to
        the last, take everything up to then and measure it. Plots the
        measures and, when nodes and edges are both measured, prints the
        densification exponent a in edges ~ nodes^a (Leskovec et al. 2005:
        a > 1, average degree grows as graphs grow, and the effective
        diameter often shrinks). Direction is ignored. Returns the rows.

        Arguments:
            time      a numeric or date field: an edge field (an edge counts
                      from its time, a node from its first edge) or a node
                      field (a node counts from its time, an edge once both
                      ends are there). Default: existence ranges (addRange; a
                      range's start is when an element appears), or else the
                      saved states
            steps     how many times to measure at
            measures  the measures, a list or one name: "nodes", "edges",
                      "density" (as density(): ordered pairs on directed
                      graphs), "giant" (share of nodes in the largest
                      connected piece), "diameter" (effective diameter: hops
                      within which 90% of connected pairs lie; from 200
                      sampled nodes on snapshots over 400 nodes) and
                      "clustering" (average local clustering). Also any
                      command or function of no arguments giving a number
                      or {name: number} (transitivity, lambda:
                      triadCensus(show=false)), run on what each step shows
                      (shownOnly; blank where it fails), and model formulas ("edges + mutual"),
                      counted by ergmStats (tsna's tSnaStats, tErgmStats)
            states    measure saved states instead: true for every saved
                      state, or a list of names such as [1999, 2000]
            show      false prints and plots nothing (just returns the rows)

        Example: statsOverTime(year)"""
        gr = g()
        if isinstance(measures, str) or callable(measures) or not isinstance(measures, (list, tuple)):
            measures = [measures]
        from .formula import Formula, Term
        custom = [m for m in measures if not (isinstance(m, str) and m in MEASURES)]
        formulas = [m for m in custom if isinstance(m, (str, Formula, Term))]
        custom = [m for m in custom if m not in formulas]
        bad = [m for m in custom if not callable(m)]
        if bad:
            raise GuessError(f"unknown measure {bad[0]!r}: use {', '.join(MEASURES)}, a command, a function or a "
                             "model formula")
        measures = [m for m in measures if isinstance(m, str) and m in MEASURES]
        snaps = []                                # (x, label, nodes, edges as (n1, n2) objects)
        xlabel = "time"
        if states is not None or (time is None and not gr.ranges):
            names = _state_names(gr, states)
            if not names and gr.ranges:
                raise GuessError("statsOverTime(states=true): no saved states; run makeSnapshots() first, or "
                                 "leave out states= to count over the ranges")
            if not names:
                raise GuessError("statsOverTime needs a time field (statsOverTime(year)), ranges (addRange) "
                                 "or saved states (saveState)")
            numeric = all(_num(s) is not None for s in names)
            for i, s in enumerate(names):
                snap = gr.state_lookup(s)
                snaps.append((_num(s) if numeric else i + 1, s, snap.shown_nodes(), snap.shown_edges()))
            xlabel = "state"
            col = "state"
        elif formulas:
            raise GuessError(f"statsOverTime: {str(formulas[0])!r} is not one of {', '.join(MEASURES)}; model formulas "
                             "are counted on saved states: makeSnapshots(...), then statsOverTime(states=true, "
                             "measures=\"edges + mutual\")")
        else:
            nodes, edges = gr._nodes_list(), gr._edges_list()
            if time is None:
                start = {x: min(lo for lo, _ in iv) for x, iv in gr.ranges.items() if iv}
                tn = {v: start.get(v, -math.inf) for v in nodes}
                te = {e: max(start.get(e, -math.inf), tn[e._n1], tn[e._n2]) for e in edges}
                dates, pool = False, [t for t in start.values()]
            else:
                f = _field(gr, time, "statsOverTime")
                read, dates = _reader(f, f.elements())
                if f.kind == EDGE:
                    te = {e: read(f.get(e)) for e in edges}
                    tn = {}
                    for e, t in te.items():
                        if t is not None:
                            for v in (e._n1, e._n2):
                                tn[v] = t if v not in tn else min(tn[v], t)
                    pool = [t for t in te.values() if t is not None]
                else:
                    tn = {v: read(f.get(v)) for v in nodes}
                    te = {e: (max(tn[e._n1], tn[e._n2]) if tn[e._n1] is not None and tn[e._n2] is not None
                              else None) for e in edges}
                    pool = [t for t in tn.values() if t is not None]
                xlabel = f.name + (" (year)" if dates else "")
            if not pool:
                raise GuessError("no times to step through")
            distinct = sorted(set(pool))
            if len(distinct) <= int(steps):
                cuts = distinct
            else:
                lo, hi = distinct[0], distinct[-1]
                cuts = [lo + (hi - lo) * k / (int(steps) - 1) for k in range(int(steps))] if steps > 1 else [hi]
            for T in cuts:
                ns = [v for v in nodes if tn.get(v) is not None and tn[v] <= T]
                es = [e for e in edges if te.get(e) is not None and te[e] <= T]
                if dates:
                    x, label = 1970 + T / YEAR, fmt_time(T, bool(T % 86400))
                else:
                    x, label = T, (int(T) if float(T).is_integer() else round(T, 4))
                snaps.append((x, label, ns, es))
            col = "time"
        rows, xs, extra = [], [], {}
        if custom:
            session.ns["saveState"]("_statsOverTime_now")
        try:
            for x, label, ns, es in snaps:
                if col != "state" and rows and len(ns) == rows[-1].get("_n") and len(es) == rows[-1].get("_m"):
                    continue                       # growing: nothing new since the last step
                idx = {v: i for i, v in enumerate(ns)}
                inside = [e for e in es if e._n1 in idx and e._n2 in idx]
                pairs = _simple((idx[e._n1], idx[e._n2]) for e in inside)
                r = {col: label}
                r.update(snapshot_stats(len(ns), len(es), pairs, measures, density=density_of(inside, len(ns))))
                if custom:
                    r.update(_custom(custom, col == "state" and label, ns, es, extra))
                r["_n"], r["_m"] = len(ns), len(es)
                rows.append(r)
                xs.append(x)
        finally:
            if custom:
                session.ns["loadState"]("_statsOverTime_now")
                gr.states.pop("_statsOverTime_now", None)
        for m in formulas:                 # one call over all states: directed or not as the whole sequence
            for r, got in zip(rows, session.ns["ergmStats"](m, states=[r["state"] for r in rows]).value):
                got.pop("state")
                r.update(got)
                extra.update(dict.fromkeys(got, True))
        for r in rows:
            label = r[col]
            if col == "state":
                r["_run"] = {col: f"morph({label!r})\ncenter()"}
            elif time is not None:
                r["_run"] = {col: f"showTime({label!r}, {getattr(time, 'name', time)})"}
            else:
                r["_run"] = {col: f"showTime({label!r})"}
            r.pop("_n"), r.pop("_m")
        fit = densification(rows) if "nodes" in measures and "edges" in measures else None
        if show:
            if fit:
                a = fit[0]
                print(f"densification: edges ~ nodes^{a:.2f}" +
                      (" (a > 1: average degree grows; Leskovec et al. 2005)" if a > 1.05 else
                       " (about linear: average degree steady)" if a > 0.95 else ""))
            if "diameter" in measures and len(rows) > 1:
                d0, d1 = rows[0]["diameter"], rows[-1]["diameter"]
                print(f"effective diameter {d0:g} -> {d1:g}" + (" (shrinking)" if d1 < d0 else ""))
            counts = [m for m in ("nodes", "edges") if m in measures]
            if counts:
                _plot({m: [(x, r[m]) for x, r in zip(xs, rows)] for m in counts}, "Growth over time", xlabel, "count")
            if fit:
                pts = [(r["nodes"], r["edges"]) for r in rows if r["nodes"] > 1 and r["edges"] > 0]
                n0, n1 = pts[0][0], pts[-1][0]
                _plot({"edges": pts, f"fit a={fit[0]:.2f}": [(n, math.exp(fit[1]) * n ** fit[0]) for n in (n0, n1)]},
                      "Densification", "nodes", "edges", log=True, dots=True, dashed=[f"fit a={fit[0]:.2f}"])
            shares = [m for m in ("giant", "clustering", "density") if m in measures]
            if shares:
                _plot({m: [(x, r[m]) for x, r in zip(xs, rows)] for m in shares}, "Structure over time", xlabel, "share")
            if "diameter" in measures:
                _plot([(x, r["diameter"]) for x, r in zip(xs, rows)], "Effective diameter over time", xlabel,
                      "effective diameter (hops)", dots=True)
            nums = [c for c in extra if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool)
                                            for r in rows)]
            if nums:
                _plot({c: [(x, r[c]) for x, r in zip(xs, rows)] for c in nums}, "Measures over time", xlabel, "value",
                      dots=True)
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    def _graph_pairs(gr):
        nodes = gr._nodes_list()
        idx = {v: i for i, v in enumerate(nodes)}
        return len(nodes), _simple((idx[e._n1], idx[e._n2]) for e in gr._edges_list())

    def hopPlot(samples=None, show=True, approx=False):
        """Plot, for each number of hops h, the share of (node, node) pairs
        that are within h hops of each other (each node counts itself at h =
        0, as in SNAP), from a breadth-first search from every node or from a
        sample. The curve flattens at the share of pairs that are connected
        at all; the effective diameter (printed) is where it reaches 90% of
        that. Direction is ignored. Returns [(h, share), ...].

        Arguments:
            samples  search from this many random nodes (default: every node,
                     or 1000 when there are over 2000 nodes)
            show     false prints and plots nothing (just returns the points)
            approx   true estimates it from every node with HyperANF (Boldi,
                     Rosa, Vigna 2011; ~1% error, for millions of nodes)"""
        n, pairs = _graph_pairs(g())
        if n == 0:
            raise GuessError("the graph has no nodes")
        src = None if approx else _sources(n, samples, 1000)
        counts = anf_counts(n, pairs) if approx else _dist_counts(n, pairs, src)
        total = (n if src is None else len(src)) * n
        cdf = np.cumsum(counts)
        pts = [(h, round(float(c) / total, 6)) for h, c in enumerate(cdf)]
        if show:
            print(f"effective diameter {eff_diameter(counts):.2f} hops; {pts[-1][1]:.1%} of pairs connected"
                  + ("" if src is None else f" (from {len(src)} sampled nodes)"))
            _plot({"pairs within h hops": pts}, "Hop plot", "hops (h)", "share of node pairs", dots=True)
        return pts

    def effectiveDiameter(q=0.9, samples=None, approx=False):
        """The number of hops within which most of the connected pairs of
        nodes lie, interpolated between whole hops (Leskovec, Kleinberg,
        Faloutsos 2005; SNAP's definition). Less sensitive to a few long
        paths than the diameter. Direction is ignored.

        Arguments:
            q        the share of connected pairs (0 to 1)
            samples  search from this many random nodes (default: every node,
                     or 1000 when there are over 2000 nodes)
            approx   true estimates it from every node with HyperANF (Boldi,
                     Rosa, Vigna 2011; ~1% error, for millions of nodes)

        Example: effectiveDiameter(approx=true)"""
        if not 0 < float(q) <= 1:
            raise GuessError("q should be between 0 and 1")
        n, pairs = _graph_pairs(g())
        if n == 0:
            raise GuessError("the graph has no nodes")
        counts = anf_counts(n, pairs) if approx else _dist_counts(n, pairs, _sources(n, samples, 1000))
        return round(eff_diameter(counts, float(q)), 4)

    def temporalMotifs(time, delta, show=True):
        """Count the 36 kinds of three-event motifs in a temporal network
        (Paranjape, Benson, Leskovec 2017): three edges, in time order, on two
        or three nodes, all within delta of the first. Each edge is one
        timestamped event, so use parallel edges for repeated contacts.

        Arguments:
            time   a numeric or date edge field
            delta  the longest time from the first event to the third (for
                   dates in days, or "12h", "30min", "2w")
            show   false prints nothing (just returns the grid)

        Prints the paper's 6 x 6 grid: M5,1 M5,2 M6,1 M6,2 are two-node motifs (e.g. M5,1 = a->b,
        b->a, a->b ping-pong), M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6 are
        triangles, the other 24 are stars. Undirected edges count as node1 ->
        node2; self-loops and edges without a time are skipped; events at the
        same time are taken in edge order. Returns the grid as 6 lists of 6
        counts (grid[i-1][j-1] is M i,j). SNAP's fast counting algorithms:
        time grows roughly with the number of edges, plus triangles."""
        gr = g()
        f = _field(gr, time, "temporalMotifs")
        if f.kind != EDGE:
            raise GuessError("temporalMotifs needs an edge field of times")
        edges = gr._edges_list()
        read, dates = _reader(f, edges)
        d = duration(delta) if dates else _num(delta)
        if d is None or d < 0:
            raise GuessError("delta should be a number >= 0")
        idx = {v: i for i, v in enumerate(gr._nodes_list())}
        events, undirected = [], 0
        for e in edges:
            t = read(f.get(e))
            if t is not None and e._n1 is not e._n2:
                events.append((t, idx[e._n1], idx[e._n2]))
                undirected += not e._directed
        grid = motif_counts(events, d)
        if show:
            if undirected:
                print(f"{undirected} undirected edges counted as node1 -> node2")
            session.say_table(["M"] + [str(j) for j in range(1, 7)],
                              [[str(i + 1)] + grid[i] for i in range(6)],
                              ann=f"temporal motifs within {delta} ({len(events)} events)")
            print("two-node: M5,1 M5,2 M6,1 M6,2; triangles: M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6; "
                  "the rest are stars (Paranjape et al. 2017, Fig. 2)")
        return grid

    def trackCommunities(field, states=None, threshold=0.3, name="community_track", show=True):
        """Follow the groups of a node field (communities, clusters) through
        saved states. Groups of consecutive states are matched when their
        Jaccard similarity (shared nodes / all their nodes) is at least
        threshold (Greene et al. 2010). Each matched group gets an
        event: continue, growth or shrink (one to one), merge (several
        groups become one), split (one becomes several); unmatched groups
        are a birth or, in the earlier state, a death. Each community keeps a
        stable id across states: the closest match inherits it, the rest get
        new ones. colorize(community_track) colors a community the same in
        every state. Prints the events (pointing at a community shows its
        nodes), plots community sizes across states and returns the events.

        Arguments:
            field      the node field of groups, e.g. louvain_class
            states     the saved states to follow, in order (default: all
                       of them)
            threshold  the least Jaccard similarity (0 to 1) for two groups
                       to match
            name       the node field that gets the stable ids, in every
                       state (community_track[2000]; loadState/morph show
                       them) and, for the latest state, on the graph now
            show       false prints and plots nothing (just returns the
                       events)

        Example: trackCommunities(louvain_class)"""
        gr = g()
        fname = str(getattr(field, "name", field))
        f = gr.node_schema.get(fname)
        if f is None:
            raise GuessError(f"no node field {fname!r}")
        names = _state_names(gr, states)
        if len(names) < 2:
            raise GuessError("trackCommunities needs at least two saved states (saveState)")
        snaps = [gr.state_lookup(s) for s in names]
        groups = []
        for snap in snaps:
            gs = defaultdict(set)
            for v, vals in snap.nodes.items():
                val = vals.get(fname, f.default)
                if val is not None and vals.get("visible", True):
                    gs[val].add(v)
            groups.append(dict(gs))
        ids, rows = track(groups, float(threshold))
        out = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        out.categorical = True
        for snap, gs, cur in zip(snaps, groups, ids):
            for val, mem in gs.items():
                for v in mem:
                    snap.nodes[v][out.name] = cur[val]
        for val, mem in groups[-1].items():
            for v in mem:
                if gr._nodes.get(v._name) is v:
                    out.set(v, ids[-1][val])
        for r in rows:
            r["from_state"], r["to_state"] = names[r["step"] - 1], names[r["step"]]
        if show:
            alive = lambda xs: [x for x in xs if gr._nodes.get(x._name) is x]      # noqa: E731
            changes = [r for r in rows if r["event"] != "continue"]
            session.say_table(["from", "to", "event", "community", "size", "from communities", "jaccard"],
                              [[str(r["from_state"]), run_link(r["to_state"], f"morph({r['to_state']!r})\ncenter()"), r["event"],
                                (str(r["community"]), alive(r["_members"])), r["size"],
                                (", ".join(map(str, r["from"])), alive(r["_from"])), r["jaccard"]]
                               for r in changes[:200]], ann=f"{fname} across {len(names)} states")
            if len(changes) > 200:
                print(f"  … {len(changes) - 200} more events")
            numeric = all(_num(s) is not None for s in names)
            xs = [_num(s) if numeric else i + 1 for i, s in enumerate(names)]
            sizes = defaultdict(dict)
            for x, gs, cur in zip(xs, groups, ids):
                for val, mem in gs.items():
                    sizes[cur[val]][x] = len(mem)
            top = sorted(sizes, key=lambda c: (-max(sizes[c].values()), c))[:12]
            _plot({f"{out.name} {c}": sorted(sizes[c].items()) for c in sorted(top)},
                  "Community sizes across states", "state", "nodes", dots=True)
        return [{k: v for k, v in r.items() if not k.startswith("_") and k != "step"} for r in rows]

    def makeSnapshots(time=None, step=None, steps=10, window=None, rule="any", start=None, end=None, prefix=None):
        """Turn timestamped data into saved states, one per step of time, ready
        for layoutStates, stateGallery, morph and trackCommunities. Each state
        is saved under its time and shows only what is there then (the rest
        hidden); the graph is left showing the last one. Returns the state
        names (a later call with the same times replaces them: give it
        another prefix=). With no time field it slices the ranges (addRange) read as
        spells [onset, terminus), as ndtv's slice.par: the state at t shows
        what is on at t, or with window= what is on in [t, t + window).

        Arguments:
            time    an edge field (each edge happens at its time; a node is
                    there from its first edge) or a node field (an edge once
                    both its ends are). Default: the nodes' and edges'
                    ranges as spells (an edge shows when both its ends do;
                    elements without ranges always show)
            step    the time between states (a number, or for dates a number
                    of days or "12h", "2w", "3mo", "1y"). Default: even steps
                    from the first time to the last (over ranges: each time
                    something starts or ends, up to steps of them)
            steps   how many even steps, when step isn't given
            window  how long an edge stays after its time (same units as
                    step): window=step gives disjoint slices; None keeps
                    everything so far (a growing network). A node shows
                    while it has an edge in the window (or, for a node field,
                    its time is in it). Over ranges: how far each slice
                    reaches after its time (ndtv's aggregate.dur); None takes
                    the moment itself
            rule    over ranges with a window: "any" shows what is on at some
                    time in the slice, "all" only what is on throughout it;
                    timed fields (addTimed) take the earliest value in the
                    slice, with "all" only one lasting all of it, and with
                    "earliest" or "latest" (shown as "any") that value
            start   the first state's time (default: the first time; over
                    ranges, the first onset). With a time field and a
                    window, start=0, step=12, window=12 gives the slices
                    (0, 12], (12, 24], ... at 12, 24, ...; the state at 0
                    is left out when nothing has happened by then
            end     the last state's time is at most this (default: the last
                    time); over ranges: no state at or after this time
                    (default: the last terminus)
            prefix  put before each state's name (prefix="w5_" saves w5_0,
                    w5_1, ...), so the states of several calls can be kept

        Example: makeSnapshots(year); makeSnapshots(step=1, window=3, rule="all")"""
        import math
        gr = g()
        if rule not in ("any", "all", "earliest", "latest"):
            raise GuessError('makeSnapshots: rule is "any", "all", "earliest" or "latest"')
        if time is None:
            return spell_snapshots(gr, step, steps, window, rule, start, end, prefix)
        if rule != "any":
            raise GuessError("makeSnapshots: rule= is for ranges (leave out the time field)")
        f = _field(gr, time, "makeSnapshots")
        nodes, edges = gr._nodes_list(), gr._edges_list()
        read, dates = _reader(f, f.elements())
        if f.kind == EDGE:
            te = {e: read(f.get(e)) for e in edges}
            pool = [t for t in te.values() if t is not None]
        else:
            tn = {v: read(f.get(v)) for v in nodes}
            te = {e: (max(tn[e._n1], tn[e._n2]) if tn[e._n1] is not None and tn[e._n2] is not None else None)
                  for e in edges}
            pool = [t for t in tn.values() if t is not None]
        if not pool:
            raise GuessError(f"makeSnapshots: no times in {f.name}")
        first = lo = min(pool)
        hi = max(pool)
        if start is not None or end is not None:
            lo = lo if start is None else read(start)
            hi = hi if end is None else read(end)
            if lo is None or hi is None or hi < lo:
                raise GuessError("makeSnapshots: start= and end= should be times, with end not before start")
            pool = [t for t in pool if lo <= t <= hi] or [lo]
        unit = (lambda w: duration(w)) if dates else float
        if step is not None:
            d = unit(step)
            if d <= 0:
                raise GuessError("makeSnapshots: step= must be more than 0")
            cuts = [lo + k * d for k in range(int(math.floor((hi - lo) / d + 1e-9)) + 1)]
            if cuts[-1] < hi and end is None:
                cuts.append(cuts[-1] + d)
            if len(cuts) > 1 and first > cuts[0]:     # start= before the first time: that state is empty
                cuts = cuts[1:]
        else:
            k = max(1, int(steps))
            cuts = sorted(set(pool)) if len(set(pool)) <= k else [lo + (hi - lo) * i / max(k - 1, 1) for i in range(k)]
        if len(cuts) > 500:
            raise GuessError(f"makeSnapshots: {len(cuts)} states is too many; use a bigger step=")
        w = None if window is None else unit(window)
        names = []
        for T in cuts:
            inside = lambda t: t is not None and t <= T and (w is None or t > T - w)      # noqa: E731
            on = {e for e in edges if inside(te[e])}
            if f.kind == EDGE:
                shown = {v for e in on for v in (e._n1, e._n2)}
            else:
                shown = {v for v in nodes if inside(tn[v])}
                on = {e for e in on if e._n1 in shown and e._n2 in shown}
            for v in nodes:
                v.visible = v in shown
            for e in edges:
                e.visible = e in on
            name = fmt_time(T, bool(T % 86400)) if dates else (int(T) if float(T).is_integer() else round(T, 4))
            name = name if prefix is None else f"{prefix}{name}"
            session.ns["saveState"](name)
            names.append(name)
        print(f"{len(names)} states saved, {names[0]} to {names[-1]}: layoutStates() lays them out, "
              f"stateGallery() shows them")
        return names

    def spell_snapshots(gr, step, steps, window, rule, start, end, prefix=None):
        from .ranges import _alive, apply_timed, spell_on, spell_window
        lo, hi = spell_window(gr, start, end)
        if step is not None:
            d = float(step)
            if d <= 0:
                raise GuessError("makeSnapshots: step= must be more than 0")
            cuts = [lo + k * d for k in range(max(1, math.ceil((hi - lo) / d - 1e-9)))]
        else:
            pool = sorted({t for e, iv in gr.ranges.items() if _alive(gr, e) for p in iv for t in p if lo <= t < hi}
                          or {lo})
            k = max(1, int(steps))
            cuts = pool if len(pool) <= k else [lo + (hi - lo) * i / k for i in range(k)]
        if len(cuts) > 500:
            raise GuessError(f"makeSnapshots: {len(cuts)} states is too many; use a bigger step=")
        w = None if window is None else float(window)
        nodes, edges = gr._nodes_list(), gr._edges_list()
        names = []
        shown = "all" if rule == "all" else "any"
        for T in cuts:
            hi_t = None if w is None else T + w
            for v in nodes:
                v.visible = spell_on(gr.ranges.get(v), T, hi_t, shown)
            for e in edges:
                e.visible = e._n1.visible and e._n2.visible and spell_on(gr.ranges.get(e), T, hi_t, shown)
            apply_timed(gr, T, hi_t, rule)
            name = int(T) if float(T).is_integer() else round(T, 4)
            name = name if prefix is None else f"{prefix}{name}"
            session.ns["saveState"](name)
            names.append(name)
        print(f"{len(names)} states saved, {names[0]} to {names[-1]} (ranges as spells): layoutStates() lays them out, "
              f"stateGallery() shows them")
        return names

    def plotFlow(field, states=None, count=12, title=None, side="bottom"):
        """Draw how the groups of a node field (communities, departments)
        change across saved states, as an alluvial chart: a column per state
        with a bar per group, and bands for
        the nodes that go from a group in one state to a group in the next,
        so splits, merges and nodes changing sides show as bands dividing and
        joining. Best after trackCommunities(field), whose ids stay the same
        across states. Only shown nodes count. Pointing at a bar or band
        highlights its nodes.

        Arguments:
            field   the node field of groups; or a list of fields, e.g.
                    [louvain_class, infomap_class, sbm_class], to compare
                    community results instead: a column per field, in the
                    graph as it is now, so the bands show which communities
                    the methods agree on and which one splits or merges
                    another's
            states  the saved states, in order (default: all of them; not
                    with a list of fields)
            count   the most groups per column; the smallest beyond that are
                    put together as "(other)"
            title   the chart's title (default: from the field)
            side    "bottom" opens it under the graph, below the film strip;
                    "right" with the other charts

        Example: plotFlow(community_track)"""
        from .charts import Chart, _color, _label
        gr = g()
        alive = lambda xs: [["n", v._id] for v in xs if gr._nodes.get(v._name) is v]      # noqa: E731
        if isinstance(field, (list, tuple, GSet)):
            # one column per field (results of several community methods), in the graph as it is
            if states is not None:
                raise GuessError("plotFlow: give a list of fields or states=, not both")
            fs = []
            for x in field:
                fx = gr.node_schema.get(str(getattr(x, "name", x)))
                if fx is None:
                    raise GuessError(f"plotFlow: no node field {str(getattr(x, 'name', x))!r}")
                fs.append(fx)
            if len(fs) < 2:
                raise GuessError("plotFlow needs at least two fields, e.g. plotFlow([louvain_class, infomap_class])")
            shown = [v for v in gr._nodes_list() if v.visible]
            names = [fx.name for fx in fs]
            columns = [(fx.name, {v: fx.get(v) for v in shown if fx.get(v) not in (None, "", -1)}, {})
                       for fx in fs]
            fname, what = " / ".join(names), "method"
        else:
            fname = str(getattr(field, "name", field))
            f = gr.node_schema.get(fname)
            if f is None:
                raise GuessError(f"plotFlow: no node field {fname!r}")
            names = _state_names(gr, states)
            if len(names) < 2:
                raise GuessError("plotFlow needs at least two saved states (saveState, makeSnapshots)")
            columns = []
            for s in names:
                snap = gr.state_lookup(s)
                columns.append((s, {v: vals.get(fname, f.default) for v, vals in snap.nodes.items()
                                    if vals.get("visible", True) and vals.get(fname, f.default) is not None},
                                snap.nodes))
            what = "state"
        live = {}                                       # a group's color now (colorize after tracking)
        for v in gr._nodes_list():
            for fx in (fs if what == "method" else [f]):
                live.setdefault((fx.name, fx.get(v)), v.color)
        if what == "method":
            # distinct colors down the first column; a later group takes the color of the
            # first-column community most of its members came from, so matches look alike
            first = defaultdict(list)
            for v, val in columns[0][1].items():
                first[val].append(v)
            order = sorted(first, key=lambda k: -len(first[k]))
            palette = colors.distinctColors(max(1, len(order)))
            home = {v: palette[i] for i, k in enumerate(order) for v in first[k]}
            live = {}
            for name_, values, _saved in columns:
                by = defaultdict(list)
                for v, val in values.items():
                    by[val].append(home.get(v))
                for val, cs in by.items():
                    cs = [c for c in cs if c is not None]
                    live[(name_, val)] = Counter(cs).most_common(1)[0][0] if cs else None
        cols, where = [], []
        for s, values, saved in columns:
            gs = defaultdict(list)
            for v, val in values.items():
                gs[val].append(v)
            ranked = sorted(gs.items(), key=lambda kv: -len(kv[1]))
            if count and len(ranked) > int(count):
                rest = [v for _, mem in ranked[int(count) - 1:] for v in mem]
                ranked = ranked[:int(count) - 1] + [("(other)", rest)]
            ranked.sort(key=lambda kv: (kv[0] == "(other)", str(type(kv[0])), kv[0] if kv[0] != "(other)" else 0))
            at = {v: i for i, (_, mem) in enumerate(ranked) for v in mem}
            where.append(at)
            key = s if what == "method" else fname
            cols.append({"label": str(s), "groups": [
                {"label": "(other)" if val == "(other)" else _label(val), "size": len(mem),
                 "color": 0x9999AA if val == "(other)" else
                 colors.to_rgba_int(live.get((key, val), saved.get(mem[0], {}).get("color") if saved else None),
                                    (150, 150, 170, 255))[0],
                 "ids": alive(mem)} for val, mem in ranked]})
        flows = []
        for c in range(len(names) - 1):
            moves = defaultdict(list)
            for v, i in where[c].items():
                j = where[c + 1].get(v)
                if j is not None:
                    moves[(i, j)].append(v)
            flows += [{"from": [c, i], "to": [c + 1, j], "size": len(mem), "ids": alive(mem)}
                      for (i, j), mem in sorted(moves.items())]
        title = str(title or (f"{fname} across states" if what == "state" else "Communities by method"))
        cid = f"chart:flow:{title}"
        if side not in ("right", "bottom"):
            raise GuessError(f'plotFlow side= is "bottom" or "right", not {side!r}')
        session.chart_out({"type": "chart", "id": cid, "kind": "flow", "title": title, "xlabel": what,
                           "ylabel": "nodes", "items": [], "columns": cols, "flows": flows,
                           **({"side": "bottom"} if side == "bottom" else {})})
        return Chart(session, cid, title)

    def plotTrajectory(nodes, measure="degree", states=None, count=12):
        """Chart how nodes change across saved states: a line per node through
        the states. A node not shown in a state has no point there.

        Arguments:
            nodes    a node, a list or a query
            measure  "degree" (its shown edges in each state) or any numeric
                     node field as it was saved (pagerank, if you ran it
                     before each saveState)
            states   the saved states, in order (default: all of them)
            count    the most nodes to chart (the first ones)

        Example: plotTrajectory(v1)"""
        from .model import Node, elements_of
        gr = g()
        names = _state_names(gr, states)
        if len(names) < 2:
            raise GuessError("plotTrajectory needs at least two saved states (saveState, makeSnapshots)")
        vs = [x for x in elements_of(nodes) if isinstance(x, Node)][:int(count)]
        if not vs:
            raise GuessError("plotTrajectory: no nodes given")
        m = str(getattr(measure, "name", measure))
        if m != "degree" and m not in gr.node_schema:
            raise GuessError(f'plotTrajectory: measure is "degree" or a node field, not {m!r}')
        numeric = all(_num(s) is not None for s in names)
        series = {v._name: [] for v in vs}
        for i, s in enumerate(names):
            snap = gr.state_lookup(s)
            x = _num(s) if numeric else i + 1
            if m == "degree":
                deg = defaultdict(int)
                for e, vals in snap.edges.items():
                    if vals.get("visible", True):
                        deg[e._n1] += 1
                        deg[e._n2] += 1
            for v in vs:
                vals = snap.nodes.get(v)
                if vals is None or not vals.get("visible", True):
                    continue
                y = deg[v] if m == "degree" else _num(vals.get(m, gr.node_schema[m].default))
                if y is not None:
                    series[v._name].append((x, y))
        return session.ns["plotLine"](series, title=f"{m} across states", xlabel="state", ylabel=m, dots=True,
                                      links={v._name: [v] for v in vs})

    def clusterStates(states=None, resolution=1.0, smooth=True, seed=0, name="leiden_class"):
        """Find communities (Leiden) in every saved state; then
        trackCommunities(leiden_class) and plotFlow follow them. Returns a row
        per state: its groups and how much they agree with the state before
        (NMI: 1 the same, 0 unrelated).

        Arguments:
            states      the saved states, in order (default: all of them)
            resolution  above 1 gives more, smaller communities
            smooth      true starts each state from the communities of the one
                        before, so groups only change where the graph does,
                        instead of reshuffling at every step
            seed        random seed
            name        the node field each state's communities are saved into"""
        import igraph as ig
        from .outformats import Rows, to_format
        gr = g()
        names = _state_names(gr, states)
        if not names:
            raise GuessError("clusterStates: no saved states yet (saveState, makeSnapshots)")
        ns = session.ns
        ns["saveState"]("_clusterStates_now")
        rows, prev = [], None
        try:
            fld = gr.node_schema.get(name) or gr.addNodeField(name, INT, None)
            for s in names:
                ns["loadState"](s)
                with ns["scratch"]():                     # cluster what the state shows (analyses count hidden too)
                    gr.remove([e for e in gr._edges_list() if not e.visible])
                    gr.remove([v for v in gr._nodes_list() if not v.visible])
                    if smooth and prev is not None:
                        for v in gr._nodes_list():
                            fld.set(v, prev.get(v))
                    ns["leidenClusters"](resolution=resolution, seed=seed, name=name,
                                         initial=name if smooth and prev is not None else None)
                    cur = {v: fld.get(v) for v in gr._nodes_list()}
                snap = gr.state_lookup(s)
                for v, vals in snap.nodes.items():
                    vals[name] = cur.get(v)
                both = [v for v in cur if prev and v in prev and prev[v] is not None]
                nmi = None
                if len(both) > 1:
                    lab = lambda xs: {x: i for i, x in enumerate(dict.fromkeys(xs))}     # noqa: E731
                    a, b = [prev[v] for v in both], [cur[v] for v in both]
                    la, lb = lab(a), lab(b)
                    nmi = round(ig.compare_communities([la[x] for x in a], [lb[x] for x in b], method="nmi"), 3)
                rows.append({"state": s, "groups": len(set(cur.values())), "nmi": nmi})
                prev = cur
        finally:
            ns["loadState"]("_clusterStates_now")
            gr.states.pop("_clusterStates_now", None)
        return Rows(rows, to_format(session, "table"))

    for fn in (statsOverTime, hopPlot, effectiveDiameter, temporalMotifs, trackCommunities, makeSnapshots, plotFlow,
               plotTrajectory, clusterStates):
        session.register_command(fn.__name__, fn)
