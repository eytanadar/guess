"""Two-mode (bipartite) networks: tests, measures and methods surveyed in
Pavlopoulos et al., "Bipartite graphs in systems biology and medicine",
GigaScience 7 (2018).

    isBipartite(), oddCycle(), twoColor()     is it two-mode? which side is each node on?
    bipartivity(), bipartize()                how close to two-mode; what to remove to make it so
    twoModeStats(kind), twoModeCentrality()   ecological indices, measures normalized per side
    twoModeClusters(kind), bicluster(kind)    Barber modularity (BRIM, LPAwb+), spectral co-clustering
    internalLinks(kind, side)                 links the projection doesn't need (Allali et al. 2013)
    stableMatching(kind), driverNodes()       Gale-Shapley; driver nodes (Liu et al. 2011)
    maxBiclique(kind), powerGraph()           bicliques; power graph compression (Royer et al. 2008)
    girth(), cycleCounts()                    shortest cycle; cycles of each length
    rankFromPreferences(prefs)                ranking from pairwise preferences, smoothed on the graph

Also: nestedness(..., method="temperature"|"wnodf"|"spectral", nulls=),
project(..., backbone="hypergeometric"|"fdsm"|"sdsm"), predictLinks(twoMode=),
modularity(field, twoMode=) and percolation(bond=true, alpha=).

networkx's bipartite module (BSD) is used for its centralities, clustering
coefficients and Hopcroft-Karp matching; the rest is written from the papers.
"""
import math
import random
import heapq
from collections import defaultdict, deque

import numpy as np

from . import igr
from .model import DOUBLE, INT, NODE, Edge, Field, GSet, GuessError, Node, note


# ---- shared helpers (also used by ecology, workspaces, analysis, igr) --------

def side_field(gr, field, cmd):
    f = field if isinstance(field, Field) else gr.node_schema.get(str(getattr(field, "name", field)))
    if f is None or f.kind != NODE:
        raise GuessError(f"{cmd} needs the node field saying which side each node is on, e.g. {cmd}(kind) "
                         "(twoColor() makes one)")
    vals = [v for v in f.distinct if v is not None]
    if len(vals) != 2:
        raise GuessError(f"{f.name} should have two values (it has {len(vals)}); twoColor() makes such a field")
    return f, vals


def weight_of(gr, weight):
    """A function edge -> number for weight= (None: every edge counts 1)."""
    if weight is None:
        return lambda e: 1.0
    name = str(getattr(weight, "name", weight))
    if name not in gr.edge_schema:
        raise GuessError(f"no edge field {name!r} to use as weight")
    f = gr.edge_schema[name]
    return lambda e: float(f.get(e) or 0.0)


def two_mode(gr, field, rows=None, weight=None, cmd="this"):
    """(row nodes, column nodes, matrix, field, row value): the biadjacency matrix
    of a two-mode network, rows = nodes whose field is `rows` (default: its first value)."""
    f, vals = side_field(gr, field, cmd)
    side = vals[0] if rows is None else rows
    if side not in vals:
        raise GuessError(f"rows should be one of {', '.join(map(repr, vals))}")
    nodes = gr._nodes_list()
    R = [n for n in nodes if f.get(n) == side]
    C = [n for n in nodes if f.get(n) is not None and f.get(n) != side]
    ri, ci = {n: i for i, n in enumerate(R)}, {n: j for j, n in enumerate(C)}
    w = weight_of(gr, weight)
    M = np.zeros((len(R), len(C)))
    for e in gr._edges_list():
        a, b = e._n1, e._n2
        if a in ri and b in ci:
            M[ri[a], ci[b]] += w(e)
        elif b in ri and a in ci:
            M[ri[b], ci[a]] += w(e)
    return R, C, M, f, side


def _two_mode_paths(R, C, M, measure):
    """networkx's bipartite closeness or betweenness of the two-mode network
    (Borgatti and Everett's normalisation), by igraph: {node: value}."""
    n, m = len(R), len(C)
    i, j = np.nonzero(M)
    H = igr.module().Graph(n=n + m, edges=np.stack([i, j + n], 1).tolist())
    nodes = list(R) + list(C)
    if measure == "betweenness":
        s, t = divmod(n - 1, m)
        top = ((m ** 2) * ((s + 1) ** 2) + (m * (s + 1) * (2 * t - s - 1)) - (t * ((2 * s) - t + 3))) / 2.0
        p, r = divmod(m - 1, n)
        bot = ((n ** 2) * ((p + 1) ** 2) + (n * (p + 1) * (2 * r - p - 1)) - (r * ((2 * p) - r + 3))) / 2.0
        return {v: b / (top if k < n else bot) for k, (v, b) in enumerate(zip(nodes, H.betweenness(directed=False)))}
    comp = H.connected_components()
    size = np.array(comp.sizes())[comp.membership]
    out = {}
    for k, (v, c) in enumerate(zip(nodes, H.closeness(normalized=False))):
        total = round(1 / c) if c == c and c > 0 else 0       # igraph: 1 / sum of distances in the component
        if total > 0 and n + m > 1:
            out[v] = ((m + 2 * (n - 1)) if k < n else (n + 2 * (m - 1))) / total
            out[v] *= (int(size[k]) - 1) / (n + m - 1)
        else:
            out[v] = 0.0
    return out


def _wedges(nb, middle):
    """Every wedge a - m - b (a < b) through the nodes `middle`: arrays (m, a, b)."""
    ms, as_, bs = [], [], []
    for m in middle:
        nbr = np.fromiter(sorted(nb[m]), np.int64, len(nb[m]))
        if len(nbr) < 2:
            continue
        i, j = np.triu_indices(len(nbr), 1)
        ms.append(np.full(len(i), m, np.int64))
        as_.append(nbr[i])
        bs.append(nbr[j])
    if not ms:
        z = np.zeros(0, np.int64)
        return z, z, z
    return np.concatenate(ms), np.concatenate(as_), np.concatenate(bs)


def _middle(nb, sides):
    """The side to put in the middle of wedges: the one with fewer of them (sum of d^2)."""
    a, b = sides
    return a if sum(len(nb[v]) ** 2 for v in a) <= sum(len(nb[v]) ** 2 for v in b) else b


def butterfly_counts(nb, sides):
    """Butterflies (2x2 bicliques, 4-cycles) of a two-mode network with neighbor sets nb
    and sides (two lists of node indexes): (total, per node array, {(u, v): per edge}). Wedges
    through the cheaper side; a pair of end nodes sharing c middle nodes makes C(c, 2)
    butterflies (Sanei-Mehri et al., ExactBFC)."""
    n = len(nb)
    m, a, b = _wedges(nb, _middle(nb, sides))
    node = np.zeros(n, np.int64)
    if not len(m):
        return 0, node, {}
    keys, inv, c = np.unique(a * n + b, return_inverse=True, return_counts=True)
    pa, pb = keys // n, keys % n
    bf = c * (c - 1) // 2
    np.add.at(node, pa, bf)
    np.add.at(node, pb, bf)
    per_wedge = c[inv] - 1                       # butterflies through this wedge's middle node
    np.add.at(node, m, per_wedge)
    edge = defaultdict(int)
    for k, (x, y) in enumerate(((m, a), (m, b))):
        lo, hi = np.minimum(x, y), np.maximum(x, y)
        ek, s = np.unique(lo * n + hi, return_inverse=True)
        tot = np.bincount(s, weights=per_wedge, minlength=len(ek))
        for key, t in zip(ek.tolist(), tot.tolist()):
            edge[divmod(key, n)] += int(t)
    return int(bf.sum()), node, dict(edge)


def bitriangle_count(nb, sides):
    """Bitriangles (6-cycles) of a two-mode network: each triangle x, y, z of one side's
    projection, with a, b, c middle nodes shared by its pairs and t shared by all three,
    closes abc - t(a + b + c) + 2t of them (inclusion-exclusion over the middle nodes)."""
    n = len(nb)
    m, a, b = _wedges(nb, _middle(nb, sides))
    if not len(m):
        return 0
    keys, c = np.unique(a * n + b, return_counts=True)
    share = dict(zip(keys.tolist(), c.tolist()))
    proj = defaultdict(set)
    for key in share:
        x, y = divmod(key, n)
        proj[x].add(y)
        proj[y].add(x)
    rank = {v: (len(proj[v]), v) for v in proj}
    total = 0
    for x in proj:
        up = {y for y in proj[x] if rank[y] > rank[x]}
        for y in up:
            for z in up & proj[y]:
                if rank[z] > rank[y]:
                    p, q, r = sorted((x, y, z))
                    ab, bc, ac = share[p * n + q], share[q * n + r], share[p * n + r]
                    t = len(nb[p] & nb[q] & nb[r])
                    total += ab * bc * ac - t * (ab + bc + ac) + 2 * t
    return total


def curveball(M, rng, swaps=None):
    """A random 0/1 matrix with the same row and column sums (Strona et al. 2014)."""
    rows = [set(np.flatnonzero(r).tolist()) for r in M]
    n = len(rows)
    if n >= 2:
        for _ in range(swaps or 5 * n):
            a, b = rng.sample(range(n), 2)
            A, B = rows[a], rows[b]
            only_a, only_b = A - B, B - A
            if not only_a or not only_b:
                continue
            pool = list(only_a | only_b)
            rng.shuffle(pool)
            common = A & B
            rows[a] = common | set(pool[:len(only_a)])
            rows[b] = common | set(pool[len(only_a):])
    out = np.zeros(M.shape, bool)
    for i, r in enumerate(rows):
        out[i, list(r)] = True
    return out


def hypergeom_sf(k, N, K, n):
    """P(X >= k) for X ~ Hypergeometric(population N, K successes, n draws)."""
    total = math.comb(N, n)
    return sum(math.comb(K, x) * math.comb(N - K, n - x) for x in range(int(k), min(K, n) + 1)) / total


def bicm(r, c, iters=2000):
    """Link probabilities of the bipartite configuration model (Saracco et al. 2015):
    each row and column keeps its degree on average."""
    r, c = np.asarray(r, float), np.asarray(c, float)
    L = r.sum() or 1.0
    x, y = r / math.sqrt(L), c / math.sqrt(L)
    for _ in range(iters):
        xy = np.outer(x, y)
        nx_ = r / np.maximum((y / (1 + xy)).sum(1), 1e-300)
        ny_ = c / np.maximum((x[:, None] / (1 + xy)).sum(0), 1e-300)
        nx_, ny_ = np.minimum(nx_, 1e12), np.minimum(ny_, 1e12)
        done = np.allclose(nx_, x, rtol=1e-9, atol=1e-12) and np.allclose(ny_, y, rtol=1e-9, atol=1e-12)
        x, y = 0.5 * (x + nx_), 0.5 * (y + ny_)
        if done:
            break
    xy = np.outer(x, y)
    return xy / (1 + xy)


def poibin_sf(P, ia, ib, k):
    """P(X >= k[i]) for X the number of columns two rows ia[i], ib[i] of P both hit, a sum of
    independent Bernoulli(P[ia[i]] * P[ib[i]]). The exact Poisson-binomial tail, by dynamic
    programming over the columns for all pairs at once: pairs go in batches of similar k, and
    each batch's top state collects every count >= its largest k."""
    P = np.asarray(P, float)
    ia, ib, k = np.asarray(ia, int), np.asarray(ib, int), np.asarray(k, int)
    out = np.ones(len(k))
    order = np.argsort(k, kind="stable")
    start = np.searchsorted(k[order], 1)            # k <= 0: P(X >= k) = 1
    while start < len(order):
        top = max(int(k[order[start]] * 1.25), int(k[order[start]]) + 4)
        stop = np.searchsorted(k[order], top, side="right")
        stop = min(stop, start + max(1, (1 << 22) // (top + 1)))      # keep a batch to ~32 MB
        idx = order[start:stop]
        a, b, kk = ia[idx], ib[idx], k[idx]
        dp = np.zeros((len(idx), top + 1))
        dp[:, 0] = 1.0
        for j in range(P.shape[1]):
            p = (P[a, j] * P[b, j])[:, None]
            dp[:, top] += dp[:, top - 1] * p[:, 0]          # top + 1 or more stays at top
            dp[:, 1:top] = dp[:, 1:top] * (1 - p) + dp[:, :top - 1] * p
            dp[:, 0] *= 1 - p[:, 0]
        cs = np.cumsum(dp[:, ::-1], axis=1)[:, ::-1]        # cs[:, c] = P(X >= c)
        out[idx] = cs[np.arange(len(idx)), kk]
        start = stop
    return out


def barber_q(M, gr_, gc_):
    """Barber's bipartite modularity of row labels gr_ and column labels gc_."""
    m = M.sum()
    if m == 0:
        return 0.0
    B = M - np.outer(M.sum(1), M.sum(0)) / m
    return float((B * (np.asarray(gr_)[:, None] == np.asarray(gc_)[None, :])).sum() / m)


def _onehot(labels, ids):
    pos = {v: i for i, v in enumerate(ids)}
    H = np.zeros((len(labels), len(ids)))
    H[np.arange(len(labels)), [pos[v] for v in labels]] = 1
    return H


def _ascend(M, gr_, gc_=None):
    """Alternate the two sides, each node taking the module that adds most to
    Barber's Q given the other side; Q never falls (BRIM's step)."""
    m = M.sum()
    B = M - np.outer(M.sum(1), M.sum(0)) / m
    gr_ = np.asarray(gr_)
    q = -np.inf
    while True:
        ids = np.unique(gr_)
        gc_ = ids[np.argmax(B.T @ _onehot(gr_, ids), axis=1)]
        ids = np.unique(gc_)
        gr_ = ids[np.argmax(B @ _onehot(gc_, ids), axis=1)]
        q2 = barber_q(M, gr_, gc_)
        if q2 <= q + 1e-12:
            return gr_, gc_, q2
        q = q2


def _lpawb(M):
    """LPAwb+ (Beckett 2016): propagate from one module per row, then merge the
    pair of modules that raises Q most and propagate again, while Q rises."""
    m = M.sum()
    B = M - np.outer(M.sum(1), M.sum(0)) / m
    gr_, gc_, q = _ascend(M, np.arange(M.shape[0]))
    while True:
        ids = np.unique(np.concatenate([gr_, gc_]))
        E = _onehot(gr_, ids).T @ B @ _onehot(gc_, ids) / m
        gain = E + E.T
        np.fill_diagonal(gain, -np.inf)
        a, b = np.unravel_index(np.argmax(gain), gain.shape)
        if len(ids) < 2 or gain[a, b] <= 1e-12:
            return gr_, gc_, q
        keep, drop = ids[min(a, b)], ids[max(a, b)]
        gr2, gc2, q2 = _ascend(M, np.where(gr_ == drop, keep, gr_))
        if q2 <= q + 1e-12:
            return gr_, gc_, q
        gr_, gc_, q = gr2, gc2, q2


def _brim(M, seed, tries=5):
    """BRIM (Barber 2007): from random starts with c modules, for growing c,
    keeping the best Q; stops when three larger c in a row don't help."""
    rng = np.random.default_rng(seed)
    best, worse = None, 0
    for c in range(2, min(M.shape) + 1):
        improved = False
        for _ in range(tries):
            res = _ascend(M, rng.integers(0, c, M.shape[0]))
            if best is None or res[2] > best[2] + 1e-12:
                best, improved = res, True
        worse = 0 if improved else worse + 1
        if worse >= 3:
            break
    return best


def _kmeans(X, k, rng, iters=100):
    cent = [X[rng.integers(len(X))]]
    for _ in range(k - 1):
        d2 = ((X[:, None, :] - np.array(cent)[None]) ** 2).sum(-1).min(1)
        cent.append(X[rng.choice(len(X), p=d2 / d2.sum())] if d2.sum() > 0 else X[rng.integers(len(X))])
    cent = np.array(cent)
    lab = None
    for _ in range(iters):
        new = ((X[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
        if lab is not None and (new == lab).all():
            break
        lab = new
        for j in range(k):
            if (lab == j).any():
                cent[j] = X[lab == j].mean(0)
    return lab


def _horn_mean(P):
    """Mean Horn overlap between the rows of P (each row's interactions as shares)."""
    s = P.sum(1)
    P = P[s > 0] / s[s > 0, None]
    if len(P) < 2:
        return float("nan")
    xlx = lambda a: np.where(a > 0, a * np.log(np.where(a > 0, a, 1)), 0.0)  # noqa: E731
    own = xlx(P).sum(1)
    vals = [(xlx(P[i] + P[j]).sum() - own[i] - own[j]) / (2 * math.log(2))
            for i in range(len(P)) for j in range(i + 1, len(P))]
    return float(np.mean(vals))


def _h2prime(W):
    """Blüthgen et al. (2006) H2': 0 = no specialization, 1 = complete."""
    m = W.sum()
    ent = lambda p: float(-(p[p > 0] * np.log(p[p > 0])).sum())  # noqa: E731
    h2 = ent(W / m)
    r, c = W.sum(1), W.sum(0)
    hmax = ent(np.outer(r, c).ravel() / m ** 2)
    # shortcut: H2max from the independence table and H2min by greedy filling
    # (bipartite's H2fun searches integer tables); close for webs with many interactions.
    rr, cc, cells = r.astype(float).copy(), c.astype(float).copy(), []
    while rr.sum() > 1e-9 * m:
        i, j = int(rr.argmax()), int(cc.argmax())
        a = min(rr[i], cc[j])
        cells.append(a)
        rr[i] -= a
        cc[j] -= a
    hmin = ent(np.array(cells) / m)
    return float(min(1.0, max(0.0, (hmax - h2) / (hmax - hmin)))) if hmax > hmin else 0.0


def temperature(M):
    """Nestedness temperature (Atmar & Patterson 1993): 0 = perfectly nested,
    100 = no nestedness. The matrix is packed by row and column totals and the
    isocline is the curve x^p + y^p = 1 enclosing the matrix's fill."""
    M = M > 0
    M = M[M.sum(1) > 0][:, M.sum(0) > 0]
    if M.size == 0 or M.all():
        return 0.0
    M = M[np.argsort(-M.sum(1), kind="stable")][:, np.argsort(-M.sum(0), kind="stable")]
    R, C = M.shape
    phi = M.mean()
    grid = (np.arange(4000) + 0.5) / 4000

    def iso(x, p):
        return np.clip(1 - np.clip(x, 0, 1) ** p, 0, 1) ** (1 / p)
    lo, hi = -6.0, 6.0                       # log p: area grows from 0 to 1 with p
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if iso(grid, math.exp(mid)).mean() < phi else (lo, mid)
    p = math.exp((lo + hi) / 2)
    ys, xs = np.mgrid[0:R, 0:C]
    x, y = ((xs + 0.5) / C).ravel(), ((ys + 0.5) / R).ravel()
    inside = y < iso(x, p)
    pres = M.ravel()
    odd = (pres & ~inside) | (~pres & inside)
    x, y = x[odd], y[odd]
    if len(x) == 0:
        return 0.0
    tmin, tmax = -np.minimum(x, y), 1 - np.maximum(x, y)
    a, b = tmin.copy(), tmax.copy()
    for _ in range(50):                      # where the diagonal through the cell meets the isocline
        t = (a + b) / 2
        up = (y + t) - iso(x + t, p) < 0
        a, b = np.where(up, t, a), np.where(up, b, t)
    d = np.abs((a + b) / 2) / np.maximum(tmax - tmin, 1e-12)
    U = (d ** 2).sum() / (R * C)
    return float(min(100.0, 100 * U / 0.04145))


def wnodf(W):
    """Weighted NODF (Almeida-Neto & Ulrich 2011), 0..100."""
    def paired(A):
        fill = (A > 0).sum(1)
        total, pairs = 0.0, 0
        for i in range(len(A)):
            for j in range(i + 1, len(A)):
                a, b = (i, j) if fill[i] >= fill[j] else (j, i)
                pairs += 1
                if fill[a] > fill[b] > 0:
                    sel = A[b] > 0
                    total += (A[a][sel] > A[b][sel]).sum() / fill[b]
        return total, pairs
    tr, pr = paired(W)
    tc, pc = paired(W.T)
    return 100 * (tr + tc) / (pr + pc) if pr + pc else 0.0


def opsahl_clustering(M):
    """Opsahl's two-mode clustering (Social Networks 35, 2013) of the row nodes of the 0/1
    matrix M: (global, 0 without 4-paths; local per row, nan for a row centring none). A 4-path
    i-a-j-b-k joins three rows through two different columns; it is closed when i
    and k also share a third column c (a 6-cycle). For a centre j and ends i, k with
    s shared columns between i and k and t columns shared by all three, a path with
    p of its two columns among those t is closed when s > p."""
    # shortcut: rows x rows per centre (time rows^3 x columns); fine for a few hundred rows
    B = (np.asarray(M) > 0).astype(float)
    S = B @ B.T
    closed, paths = np.zeros(len(B)), np.zeros(len(B))
    for j in range(len(B)):
        a = S[j]
        T = (B * B[j]) @ B.T                      # columns shared by i, j and k
        A_, C_ = a[:, None], a[None, :]
        n11, n1 = T * (T - 1), T * (A_ - T) + (C_ - T) * T
        n00 = (A_ - T) * (C_ - T)
        tot = n00 + n1 + n11
        cl = n00 * (S > 0) + n1 * (S > 1) + n11 * (S > 2)
        for X in (tot, cl):                       # i, j and k all different
            np.fill_diagonal(X, 0)
            X[j], X[:, j] = 0, 0
        paths[j], closed[j] = tot.sum(), cl.sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        local = closed / paths
    return (float(closed.sum() / paths.sum()) if paths.sum() else 0.0), local


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def simple():
        """(nodes, index, neighbor sets) of the graph, ignoring direction, loops and repeats."""
        nodes = g()._nodes_list()
        idx = {n: i for i, n in enumerate(nodes)}
        nb = [set() for _ in nodes]
        for e in g()._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                nb[a].add(b)
                nb[b].add(a)
        return nodes, idx, nb

    def edges_between(nodes_a, nodes_b=None):
        sa = set(nodes_a)
        sb = sa if nodes_b is None else set(nodes_b)
        return [e for e in g()._edges_list()
                if (e._n1 in sa and e._n2 in sb) or (e._n2 in sa and e._n1 in sb)]

    def coloring(nodes, nb):
        """BFS two-coloring: (color list, None) or (None, odd cycle as node indexes)."""
        col, par, depth = [-1] * len(nodes), [-1] * len(nodes), [0] * len(nodes)
        for s in range(len(nodes)):
            if col[s] >= 0:
                continue
            col[s] = 0
            q = deque([s])
            while q:
                v = q.popleft()
                for w in nb[v]:
                    if col[w] < 0:
                        col[w], par[w], depth[w] = 1 - col[v], v, depth[v] + 1
                        q.append(w)
                    elif col[w] == col[v]:
                        a, b, left, right = v, w, [v], [w]
                        while a != b:                    # climb to the common ancestor
                            if depth[a] >= depth[b]:
                                a = par[a]
                                left.append(a)
                            else:
                                b = par[b]
                                right.append(b)
                        return None, left + right[-2::-1]
        return col, None

    def cycle_set(nodes, cyc, label):
        ns = [nodes[i] for i in cyc]
        es = []
        for a, b in zip(ns, ns[1:] + ns[:1]):
            e = next((e for e in a._inc.values() if {e._n1, e._n2} == {a, b}), None)
            if e is not None:
                es.append(e)
        return GSet(ns + es, label)

    def node_field(name, typ, default):
        return g().addNodeField(str(getattr(name, "name", name)), typ, default)

    def groups_out(labels_by_node, label, name):
        f = node_field(name, INT, -1)
        f.categorical = True
        groups = {}
        for n, v in labels_by_node.items():
            groups.setdefault(v, []).append(n)
        out = sorted(groups.values(), key=lambda c: (-len(c), min(n._id for n in c)))
        for i, c in enumerate(out):
            for n in c:
                f.set(n, i)
        return GSet((GSet(sorted(c, key=lambda n: n._id), f"{label} {i}") for i, c in enumerate(out)),
                    f"{len(out)} {label}s")

    # ---- is it two-mode? ---------------------------------------------------
    @cmd
    def isBipartite():
        """isBipartite() is true when the nodes can be split in two so that every
        edge joins the two sides (no cycle of odd length), ignoring direction
        and self-loops. When false it prints an odd cycle (oddCycle() returns it)."""
        nodes, _i, nb = simple()
        col, cyc = coloring(nodes, nb)
        if cyc is not None:
            session.say("not two-mode: ", (f"an odd cycle of {len(cyc)} nodes", cycle_set(nodes, cyc, "odd cycle")))
        return cyc is None

    @cmd
    def oddCycle():
        """oddCycle(): the nodes and edges of a short cycle of odd length, the
        proof that the graph isn't two-mode (an empty set if it is)."""
        nodes, _i, nb = simple()
        _col, cyc = coloring(nodes, nb)
        return GSet(annotation="no odd cycle: two-mode") if cyc is None else \
            cycle_set(nodes, cyc, f"odd cycle of {len(cyc)}")

    @cmd
    def twoColor(name="side"):
        """Splits a two-mode network into its two sides: each node gets 1 or 2, so
        every edge joins a 1 to a 2. Each connected piece is split on its own, its
        larger side getting 1. For bipartiteLayout(side), project(side, 1),
        twoModeStats(side) and the rest. Fails, showing an odd cycle, if the graph
        isn't two-mode (see bipartize()).

        Arguments:
            name  node field to store each node's side in"""
        nodes, _i, nb = simple()
        col, cyc = coloring(nodes, nb)
        if cyc is not None:
            raise GuessError(f"not two-mode: there is an odd cycle of {len(cyc)} nodes (oddCycle() shows it; "
                             "bipartize() finds what to remove)")
        seen, out = [False] * len(nodes), [0] * len(nodes)
        for s in range(len(nodes)):           # per piece, larger color -> 1
            if seen[s]:
                continue
            comp, q = [s], deque([s])
            seen[s] = True
            while q:
                v = q.popleft()
                for w in nb[v]:
                    if not seen[w]:
                        seen[w] = True
                        comp.append(w)
                        q.append(w)
            big = 0 if sum(col[v] == 0 for v in comp) >= len(comp) / 2 else 1
            for v in comp:
                out[v] = 1 if col[v] == big else 2
        f = node_field(name, INT, 0)
        f.categorical = True
        for n, v in zip(nodes, out):
            f.set(n, v)
        print(f"{out.count(1)} nodes on side 1, {out.count(2)} on side 2 (field {f.name})")
        return f

    def frustrated(nodes, nb, seed, tries=3):
        """A two-coloring with few edges inside a color (Holme et al.'s
        annealing), started from the BFS coloring: (colors, frustrated pairs)."""
        rng = random.Random(seed)
        n = len(nodes)
        start = [False] * n
        seen = [False] * n
        for s0 in range(n):                      # BFS coloring, ignoring conflicts
            if seen[s0]:
                continue
            seen[s0] = True
            q = deque([s0])
            while q:
                v = q.popleft()
                for w in nb[v]:
                    if not seen[w]:
                        seen[w], start[w] = True, not start[v]
                        q.append(w)
        nbl = [list(x) for x in nb]
        steps = min(2_000_000, 200 * n)
        best = None
        for t in range(tries):
            col = start[:] if t == 0 else [rng.random() < 0.5 for _ in range(n)]
            for k in range(steps):
                v = rng.randrange(n)
                same = sum(col[w] == col[v] for w in nbl[v])
                delta = len(nbl[v]) - 2 * same       # change in frustrated edges if v flips
                temp = 1.0 * (1 - k / steps) + 1e-3
                if delta <= 0 or rng.random() < math.exp(-delta / temp):
                    col[v] = not col[v]
            moved = True
            while moved:                             # finish greedily
                moved = False
                for v in range(n):
                    if 2 * sum(col[w] == col[v] for w in nbl[v]) > len(nbl[v]):
                        col[v] = not col[v]
                        moved = True
            bad = [(a, b) for a in range(n) for b in nb[a] if a < b and col[a] == col[b]]
            if best is None or len(bad) < len(best[1]):
                best = (col, bad)
            if not bad:
                break
        return best

    @cmd
    def bipartivity(method="spectral", seed=0, name="bipartivity_beta"):
        """Measures how close the network is to two-mode (1 = it is; ignoring
        direction, weights and loops). Returns the value. Methods:
          "spectral"     Estrada and Rodriguez-Velazquez's beta (2005): the share
                         of closed walks of even length; also stores each node's
                         own beta
          "frustration"  Holme et al. (2003): 1 - the share of edges inside a
                         side, for the best split found by annealing
          "szeged"       Pisanski and Randic's Sz/Sz* (2008), from the Szeged
                         index and its revised form, within each connected piece
                         (all-pairs distances; up to about 3,000 nodes)

        Arguments:
            method  "spectral", "frustration" or "szeged"
            seed    random seed for "frustration"'s annealing
            name    node field for each node's beta ("spectral" only; default
                    bipartivity_beta)"""
        nodes, _i, nb = simple()
        n = len(nodes)
        if n == 0 or not any(nb):
            raise GuessError("bipartivity needs edges")
        m = str(method).lower()
        if m == "spectral":
            if n > 4000:
                raise GuessError("bipartivity('spectral') needs an eigen-decomposition; too slow beyond 4,000 nodes")
            A = np.zeros((n, n))
            for a in range(n):
                A[a, list(nb[a])] = 1
            lam, V = np.linalg.eigh(A)
            shift = lam.max()                     # exp(lam - shift) avoids overflow; the ratio is unchanged
            ch, ex = 0.5 * (np.exp(lam - shift) + np.exp(-lam - shift)), np.exp(lam - shift)
            f = node_field(name, DOUBLE, None)
            per = (V ** 2) @ ch / ((V ** 2) @ ex)
            for v, b in zip(nodes, per):
                f.set(v, round(float(b), 6))
            return round(float(ch.sum() / ex.sum()), 6)
        if m == "frustration":
            _col, bad = frustrated(nodes, nb, seed)
            return round(1 - len(bad) / (sum(map(len, nb)) / 2), 6)
        if m == "szeged":
            if n > 3000:
                raise GuessError("bipartivity('szeged') needs all-pairs distances; too slow beyond 3,000 nodes")
            D = np.full((n, n), -1)
            for s in range(n):
                D[s, s] = 0
                q = deque([s])
                while q:
                    v = q.popleft()
                    for w in nb[v]:
                        if D[s, w] < 0:
                            D[s, w] = D[s, v] + 1
                            q.append(w)
            sz = szs = 0.0
            for a in range(n):
                for b in nb[a]:
                    if a < b:                        # count only the nodes in a and b's component
                        da, db = D[a][D[a] >= 0], D[b][D[a] >= 0]
                        nu, nv = (da < db).sum(), (db < da).sum()
                        n0 = len(da) - nu - nv
                        sz += nu * nv
                        szs += (nu + n0 / 2) * (nv + n0 / 2)
            return round(float(sz / szs), 6) if szs else 1.0
        raise GuessError('method should be "spectral", "frustration" or "szeged"')

    @cmd
    def bipartize(edges=False, seed=0):
        """Finds nodes whose removal leaves a two-mode network (the odd cycle
        transversal problem), or edges (edge bipartization). Both are
        NP-complete, so these are heuristics: for edges, those inside a side of
        the best two-way split found by annealing; for nodes, the best-connected
        node of each odd cycle, keeping only those still needed. Returns the set.

        Arguments:
            edges  false finds nodes; true finds edges instead
            seed   random seed for the annealing (edges only)

        Example: bipartize().color = red, or remove(bipartize(true))"""
        nodes, _i, nb = simple()
        if edges:
            _col, bad = frustrated(nodes, nb, seed)
            out = []
            for a, b in bad:
                out += edges_between([nodes[a]], [nodes[b]])
            return GSet(out, f"{len(out)} edges to remove")

        def without(gone):
            return [set() if v in gone else nb[v] - gone for v in range(len(nodes))]
        cover = set()
        while True:                    # break each odd cycle at its best-connected node
            _col, cyc = coloring(nodes, without(cover))
            if cyc is None:
                break
            cover.add(max(cyc, key=lambda v: (len(nb[v] - cover), -v)))
        for v in sorted(cover):        # then put back any node that isn't needed
            if coloring(nodes, without(cover - {v}))[1] is None:
                cover.discard(v)
        cover = [nodes[v] for v in cover]
        return GSet(sorted(cover, key=lambda n: n._id), f"{len(cover)} nodes to remove")

    # ---- measures ----------------------------------------------------------
    def nx_two_mode(R, C, M):
        from .algorithms import _nx
        nx = _nx()
        G = nx.Graph()
        G.add_nodes_from(R, bipartite=0)
        G.add_nodes_from(C, bipartite=1)
        for i, j in zip(*np.nonzero(M)):
            G.add_edge(R[i], C[j], weight=float(M[i, j]))
        return nx, G

    @cmd
    def twoModeStats(field, rows=None, weight=None):
        """Prints and returns the standard measures of a two-mode network (Dormann et
        al. 2009):
          connectance          links / (|U| |V|)
          linkDensity          links / (|U| + |V|)
          generality           links / |U| (mean partners of a U node)
          vulnerability        links / |V|
          webAsymmetry         (|V| - |U|) / (|U| + |V|)
          clusteringLatapy     mean Latapy et al. clustering (shared partners)
          clusteringRA         Robins-Alexander: 4 x 4-cycles / 3-paths
          clusteringOpsahlU/V  Opsahl (2013): the share of 4-paths through
                               three U (V) nodes that close into 6-cycles
          nodf                 nestedness (see nestedness())
          spectralRadius       largest eigenvalue, also a nestedness measure
          nicheOverlapU/V      mean Horn overlap of partners within a side
        and, with weight, interactionDiversity (Shannon H of the links),
        interactionEvenness (H / ln(|U| |V|)) and H2' (specialization, 0..1).

        Arguments:
            field   node field with two values saying which side each node is on,
                    e.g. kind
            rows    the value of field whose side is counted as U (default: the
                    field's first value)
            weight  edge field for the weighted measures (default: none)

        Example: twoModeStats(kind)"""
        R, C, W, f, side = two_mode(g(), field, rows, weight, "twoModeStats")
        M = W > 0
        L, u, v = int(M.sum()), len(R), len(C)
        nx, G = nx_two_mode(R, C, M.astype(float))
        out = {"U": u, "V": v, "links": L,
               "connectance": L / (u * v) if u * v else 0.0,
               "linkDensity": L / (u + v),
               "generality": L / u if u else 0.0,
               "vulnerability": L / v if v else 0.0,
               "webAsymmetry": (v - u) / (u + v),
               "clusteringLatapy": nx.bipartite.average_clustering(G) if L else 0.0,
               "clusteringRA": nx.bipartite.robins_alexander_clustering(G) if L else 0.0,
               "clusteringOpsahlU": opsahl_clustering(M)[0], "clusteringOpsahlV": opsahl_clustering(M.T)[0],
               "nodf": session.ns["nestedness"](f, rows=side, show=False)[0],
               "spectralRadius": float(np.linalg.svd(M.astype(float), compute_uv=False)[0]) if L else 0.0,
               "nicheOverlapU": _horn_mean(W), "nicheOverlapV": _horn_mean(W.T)}
        if weight is not None and W.sum() > 0:
            p = W[W > 0] / W.sum()
            h = float(-(p * np.log(p)).sum())
            out.update({"interactionDiversity": h,
                        "interactionEvenness": h / math.log(u * v) if u * v > 1 else 0.0,
                        "H2'": _h2prime(W)})
        out = {k: (round(x, 4) if isinstance(x, float) else x) for k, x in out.items()}
        session.say_table(["measure", "value"], [[k, x] for k, x in out.items()],
                          f"U = {f.name} == {side!r}")
        return out

    @cmd
    def twoModeCentrality(field, measure="degree", mode="dot", name=None):
        """Stores a centrality normalized for a two-mode network, where a node can
        only reach the other side directly (Borgatti and Everett 1997), and
        returns the field.

        Arguments:
            field    node field with two values saying which side each node is on,
                     e.g. kind
            measure  "degree" (partners / size of the other side), "closeness",
                     "betweenness", "clustering" (Latapy et al. 2008: how much
                     a node's partners are shared with nodes like it), or
                     "opsahl" (Opsahl 2013, tnet's clustering_local_tm: the
                     share of the node's 4-paths, through two different
                     partners to two nodes like it, whose ends share a third
                     partner; empty when there are none)
            mode     for "clustering", how two nodes' overlap is measured: "dot",
                     "min" or "max"
            name     node field to store it in (default: bi_<measure>)

        Example: twoModeCentrality(kind, "closeness")"""
        R, C, M, f, _side = two_mode(g(), field, None, None, "twoModeCentrality")
        nx, G = nx_two_mode(R, C, M)
        ms = str(measure).lower()
        if ms in ("closeness", "betweenness") and igr.module() is not None:
            vals = _two_mode_paths(R, C, M, ms)
        elif ms == "degree":
            vals = nx.bipartite.degree_centrality(G, R)
        elif ms == "closeness":
            vals = nx.bipartite.closeness_centrality(G, R)
        elif ms == "betweenness":
            vals = nx.bipartite.betweenness_centrality(G, R)
        elif ms == "clustering":
            if mode not in ("dot", "min", "max"):
                raise GuessError('mode should be "dot", "min" or "max"')
            vals = nx.bipartite.clustering(G, mode=mode)
        elif ms == "opsahl":
            vals = {}
            for side, X in ((R, M), (C, M.T)):
                vals.update((n, x) for n, x in zip(side, opsahl_clustering(X)[1]) if np.isfinite(x))
        else:
            raise GuessError('measure should be "degree", "closeness", "betweenness", "clustering" or "opsahl"')
        fo = node_field(name or f"bi_{ms}", DOUBLE, None)
        for n, x in vals.items():
            fo.set(n, round(float(x), 6))
        return fo

    # ---- communities -------------------------------------------------------
    @cmd
    def twoModeClusters(field, method="lpawb", weight=None, seed=0, name="twomode_class"):
        """Finds communities in a two-mode network by Barber's bipartite modularity
        Q_B (2007), which only expects links across the two sides. Each module
        holds nodes of both sides. Prints Q_B and returns the modules.

        Arguments:
            field   node field with two values saying which side each node is on,
                    e.g. kind
            method  "lpawb" (LPAwb+, Beckett 2016: label propagation, then merging
                    modules while Q_B rises) or "brim" (Barber's BRIM from random
                    starts)
            weight  edge field of link weights (default: none, all 1)
            seed    random seed for "brim"
            name    node field to store each node's module in

        Example: twoModeClusters(kind)"""
        R, C, M, _f, _side = two_mode(g(), field, None, weight, "twoModeClusters")
        if M.sum() == 0:
            raise GuessError("twoModeClusters needs links between the two sides")
        ms = str(method).lower()
        if ms == "lpawb":
            gr_, gc_, q = _lpawb(M)
        elif ms == "brim":
            gr_, gc_, q = _brim(M, seed)
        else:
            raise GuessError('method should be "lpawb" or "brim"')
        labels = {n: int(x) for n, x in zip(R, gr_)}
        labels.update({n: int(x) for n, x in zip(C, gc_)})
        out = groups_out(labels, "module", name)
        note(f"Q_B {q:.4f}: {len(out)} modules")
        return out

    @cmd
    def bicluster(field, k=2, weight=None, seed=0, name="bicluster_class"):
        """Groups both sides at once into blocks whose rows and columns link mostly
        to each other (spectral co-clustering, Dhillon 2001), as biclustering does
        for genes and conditions. Nodes without links get -1. Returns the blocks;
        showMatrix(order=bicluster_class) shows them.

        Arguments:
            field   node field with two values saying which side each node is on,
                    e.g. kind
            k       how many blocks
            weight  edge field of link weights (default: none, all 1)
            seed    random seed
            name    node field to store each node's block in

        Example: bicluster(kind, 3)"""
        R, C, M, _f, _side = two_mode(g(), field, None, weight, "bicluster")
        k = int(k)
        r, c = M.sum(1), M.sum(0)
        R2, C2 = [n for n, x in zip(R, r) if x > 0], [n for n, x in zip(C, c) if x > 0]
        M2 = M[r > 0][:, c > 0]
        if k < 2 or k > min(M2.shape, default=0):
            raise GuessError(f"k should be between 2 and {min(M2.shape, default=0)} (the smaller side with links)")
        d1, d2 = 1 / np.sqrt(M2.sum(1)), 1 / np.sqrt(M2.sum(0))
        U, _s, Vt = np.linalg.svd(d1[:, None] * M2 * d2[None, :], full_matrices=False)
        ell = min(max(1, math.ceil(math.log2(k))), U.shape[1] - 1)
        Z = np.vstack([d1[:, None] * U[:, 1:ell + 1], d2[:, None] * Vt.T[:, 1:ell + 1]])
        lab = _kmeans(Z, k, np.random.default_rng(seed))
        labels = {n: int(x) for n, x in zip(R2 + C2, lab)}
        out = groups_out(labels, "block", name)
        f = g().node_schema[str(getattr(name, "name", name))]
        for n in R + C:
            if n not in labels:
                f.set(n, -1)
        return out

    # ---- projections ---------------------------------------------------------
    @cmd
    def internalLinks(field, side, name="internal"):
        """Marks the links that the projection onto one side doesn't need (Allali,
        Magnien and Latapy 2013): removing an internal link leaves project(kind,
        side) unchanged, because every pair it joins also shares another partner.
        Sets the edge field (true/false) and each side node's internal_degree,
        prints how many links are internal and how many absent links are internal
        pairs (adding one wouldn't change the projection either), and returns the
        internal links.

        Arguments:
            field  node field with two values saying which side each node is on,
                   e.g. kind
            side   the value of field whose projection to keep unchanged
            name   edge field marking internal links

        Example: internalLinks(kind, "person")"""
        R, C, M, f, _s = two_mode(g(), field, side, None, "internalLinks")
        A = (M > 0).astype(int)
        S = A @ A.T                              # shared partners between side nodes
        np.fill_diagonal(S, 0)
        ef = g().addEdgeField(str(getattr(name, "name", name)), "BOOLEAN", False)
        df = node_field("internal_degree", INT, 0)
        ri, ci = {n: i for i, n in enumerate(R)}, {n: j for j, n in enumerate(C)}
        out = []
        for e in g()._edges_list():
            a, b = (e._n1, e._n2) if e._n1 in ri else (e._n2, e._n1)
            if a not in ri or b not in ci:
                continue
            i, j = ri[a], ci[b]
            others = [x for x in np.flatnonzero(A[:, j]) if x != i]
            inside = all(S[i, x] >= 2 for x in others)
            ef.set(e, inside)
            if inside:
                out.append(e)
                df.set(a, (df.get(a) or 0) + 1)
        pairs = 0
        for j in range(len(C)):
            col = np.flatnonzero(A[:, j])
            for i in np.flatnonzero(A[:, j] == 0):
                if all(S[i, x] >= 1 for x in col):
                    pairs += 1
        session.say((f"{len(out)} internal links", out), f" of {int(A.sum())}; {pairs} internal pairs "
                    f"(absent links whose addition wouldn't change the {side!r} projection)")
        return GSet(out, f"{len(out)} internal links")

    # ---- matching, control, bicliques -------------------------------------------
    @cmd
    def stableMatching(field, prefer="weight", preferBack=None, proposers=None, highest=True):
        """Pairs the two sides so that no two nodes would both rather be with each
        other than with their partners (Gale and Shapley 1962; the stable marriage
        problem). Each node ranks its partners in the network by an edge field.
        The result is the best stable matching for the proposing side. Returns the
        matched edges.

        Arguments:
            field       node field with two values saying which side each node is on,
                        e.g. kind
            prefer      edge field each node ranks its partners by
            preferBack  edge field the other side ranks by (default: prefer)
            proposers   the value of field whose side proposes (default: the
                        field's first value)
            highest     true: higher values are preferred; false: lower first
                        (for ranks)

        Example: stableMatching(kind)"""
        gr = g()
        f, vals = side_field(gr, field, "stableMatching")
        pside = vals[0] if proposers is None else proposers
        if pside not in vals:
            raise GuessError(f"proposers should be one of {', '.join(map(repr, vals))}")

        def scorer(fld):
            name = str(getattr(fld, "name", fld)) if fld is not None else None
            if name is None or name not in gr.edge_schema:
                if fld not in (None, "weight"):
                    raise GuessError(f"no edge field {name!r}")
                return lambda e: 1.0
            ef = gr.edge_schema[name]
            return lambda e: float(ef.get(e) or 0.0) * (1 if highest else -1)
        sp, sr = scorer(prefer), scorer(preferBack if preferBack is not None else prefer)
        best_edge, prefs = {}, {}
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if f.get(a) == f.get(b) or None in (f.get(a), f.get(b)):
                continue
            p, r = (a, b) if f.get(a) == pside else (b, a)
            if (p, r) not in best_edge or sp(e) > sp(best_edge[(p, r)]):
                best_edge[(p, r)] = e
        for (p, r), e in best_edge.items():
            prefs.setdefault(p, []).append((-sp(e), r._name, r))
            prefs.setdefault(r, []).append((-sr(e), p._name, p))
        order = {v: [x[2] for x in sorted(lst, key=lambda t: t[:2])] for v, lst in prefs.items()}
        rank = {v: {o: i for i, o in enumerate(lst)} for v, lst in order.items()}
        free = deque(sorted((v for v in order if f.get(v) == pside), key=lambda n: n._id))
        nxt, held = {v: 0 for v in free}, {}
        while free:
            p = free.popleft()
            if nxt[p] >= len(order[p]):
                continue
            r = order[p][nxt[p]]
            nxt[p] += 1
            cur = held.get(r)
            if cur is None:
                held[r] = p
            elif rank[r][p] < rank[r][cur]:
                held[r] = p
                free.append(cur)
            else:
                free.append(p)
        out = sorted((best_edge[(p, r)] for r, p in held.items()), key=lambda e: e._id)
        return GSet(out, f"{len(out)} stable pairs")

    @cmd
    def driverNodes(name="driver"):
        """Finds a smallest set of nodes from which a linear dynamic system on the
        network can be steered to any state (structural controllability, Liu,
        Slotine and Barabasi 2011): the nodes left unmatched by a maximum matching
        of the edges' heads to their tails. Edges should be directed (an
        undirected edge counts both ways). Marks them, prints their share n_D and
        returns them.

        Arguments:
            name  node field marking the driver nodes"""
        from .algorithms import _nx
        nx = _nx()
        nodes = g()._nodes_list()
        if not nodes:
            raise GuessError("the graph has no nodes")
        H = nx.Graph()
        tops = [("o", n._id) for n in nodes]
        H.add_nodes_from(tops)
        H.add_nodes_from(("i", n._id) for n in nodes)
        for e in g()._edges_list():
            H.add_edge(("o", e._n1._id), ("i", e._n2._id))
            if not e._directed:
                H.add_edge(("o", e._n2._id), ("i", e._n1._id))
        match = nx.bipartite.hopcroft_karp_matching(H, top_nodes=tops)
        drivers = [n for n in nodes if ("i", n._id) not in match] or nodes[:1]
        f = node_field(name, "BOOLEAN", False)
        for n in drivers:
            f.set(n, True)
        session.say((f"{len(drivers)} driver nodes", drivers), f" (n_D = {len(drivers) / len(nodes):.3f})")
        return GSet(drivers, f"{len(drivers)} driver nodes")

    @cmd
    def maxBiclique(field, by="nodes"):
        """Finds a largest biclique: nodes from each side such that every one is
        linked to every one on the other side (both sides non-empty). Returns its
        nodes and edges.

        Arguments:
            field  node field with two values saying which side each node is on,
                   e.g. kind
            by     "nodes" maximizes the number of nodes, exactly (Konig's
                   theorem, one matching per edge); "edges" maximizes the number
                   of links, by a heuristic over the common partners of pairs of
                   nodes (the exact problem is NP-complete)

        Example: maxBiclique(kind)"""
        R, C, M, _f, _s = two_mode(g(), field, None, None, "maxBiclique")
        A = M > 0
        rn = [set(np.flatnonzero(r).tolist()) for r in A]
        cn = [set(np.flatnonzero(c).tolist()) for c in A.T]
        best, size = None, 0
        if str(by) == "nodes":
            from .algorithms import _nx
            nx = _nx()
            for i, j in sorted(zip(*np.nonzero(A)), key=lambda p: -(len(cn[p[1]]) + len(rn[p[0]]))):
                S0, T0 = sorted(cn[j]), sorted(rn[i])      # rows linked to column j, columns linked to row i
                if len(S0) + len(T0) <= size:
                    continue
                H = nx.Graph()                              # what's missing between them
                H.add_nodes_from(("r", s) for s in S0)
                H.add_nodes_from(("c", t) for t in T0)
                H.add_edges_from((("r", s), ("c", t)) for s in S0 for t in T0 if not A[s, t])
                tops = [("r", s) for s in S0]
                mt = nx.bipartite.hopcroft_karp_matching(H, top_nodes=tops)
                cover = nx.bipartite.to_vertex_cover(H, mt, top_nodes=tops)
                keep = [x for x in H if x not in cover]
                if len(keep) > size:
                    size = len(keep)
                    best = ([s for t, s in keep if t == "r"], [s for t, s in keep if t == "c"])
        elif str(by) == "edges":
            seen = set()
            for i in range(len(R)):
                for x in range(len(R)):
                    T = frozenset(rn[i] & rn[x])
                    if not T or T in seen:
                        continue
                    seen.add(T)
                    S = [y for y in range(len(R)) if T <= rn[y]]
                    if len(S) * len(T) > size:
                        size, best = len(S) * len(T), (S, sorted(T))
        else:
            raise GuessError('by should be "nodes" or "edges"')
        if best is None:
            return GSet(annotation="no biclique (no links between the sides)")
        S, T = [R[i] for i in best[0]], [C[j] for j in best[1]]
        es = edges_between(S, T)
        return GSet(S + T + es, f"biclique {len(S)} x {len(T)}")

    @cmd
    def powerGraph(minEdges=4, show=True, name="powernode"):
        """Compresses the network into power nodes (sets of nodes) and power edges
        (Royer et al. 2008): a power edge between two power nodes stands for all
        the links between them (a biclique, or a star when one side is a single
        node), and a power node joined to itself for a clique. Candidates are each
        node's neighbors and the common neighbors of pairs; the power edge
        covering most links not yet covered is taken, while it covers enough.
        Prints the edge reduction, numbers the power nodes (a node keeps its
        first) and returns one set per power edge: its nodes and the links it
        covers.

        Arguments:
            minEdges  fewest links a power edge must cover to be taken
            show      true draws the power nodes
            name      node field to number each node's power node in"""
        nodes, _i, nb = simple()
        cands = {frozenset(s) for s in nb if len(s) >= 2}
        for a in range(len(nodes)):
            # only pairs two steps apart can share neighbors
            for b in sorted({y for x in nb[a] for y in nb[x] if y > a}):
                c = nb[a] & nb[b]
                if len(c) >= 2:
                    cands.add(frozenset(c))
        options = []
        for A in cands:
            common = set.intersection(*(nb[x] for x in A)) - A
            if common:
                options.append((A, frozenset(common)))
            if len(A) >= 3 and all(nb[x] >= A - {x} for x in A):
                options.append((A, A))
        covered, chosen = set(), []

        def links(A, B):
            return {(min(a, b), max(a, b)) for a in A for b in B if a != b}
        # lazy greedy: a score only falls as links get covered, so only the top of the heap is
        # re-scored; the pick is still the largest (score, index), as a full re-scan would give
        heap = [(-len(links(A, B)), -k) for k, (A, B) in enumerate(options)]
        heapq.heapify(heap)
        while heap:
            s0, k = heapq.heappop(heap)
            A, B = options[-k]
            s = len(links(A, B) - covered)
            if s < -s0:
                heapq.heappush(heap, (-s, k))
                continue
            if s < int(minEdges):
                break
            covered |= links(A, B)
            chosen.append((A, B))
        total = sum(map(len, nb)) // 2
        left = total - len(covered)
        reduction = (total - len(chosen) - left) / total if total else 0.0
        print(f"{len(chosen)} power edges cover {len(covered)} of {total} links; "
              f"{left} links stay single; edge reduction {reduction:.0%}")
        f = node_field(name, INT, -1)
        f.categorical = True
        out, k = [], 0
        powernodes = []
        for A, B in chosen:
            for P in (A, B) if A != B else (A,):
                if P not in powernodes:
                    powernodes.append(P)
                    for x in P:
                        if f.get(nodes[x]) in (None, -1):
                            f.set(nodes[x], k)
                    k += 1
            sa, sb = [nodes[x] for x in sorted(A)], [nodes[x] for x in sorted(B)]
            es = edges_between(sa) if A == B else edges_between(sa, sb)
            label = f"clique of {len(A)}" if A == B else f"{len(A)} x {len(B)}"
            out.append(GSet(sorted(set(sa + sb), key=lambda n: n._id) + es, label))
        if show and powernodes:
            # shortcut: only the 12 biggest power nodes get an outline, so the drawing stays legible
            for P in sorted(powernodes, key=len, reverse=True)[:12]:
                session.ns["encircle"](GSet([nodes[x] for x in P]))
        return GSet(out, f"{len(out)} power edges")

    # ---- cycles ----------------------------------------------------------------
    @cmd
    def girth():
        """girth(): the length of the shortest cycle (0 if there is none),
        ignoring direction, self-loops and repeated edges; prints the cycle.
        In a two-mode network it is even."""
        nodes, _i, nb = simple()
        best, cyc = 0, None
        for s in range(len(nodes)):
            dist, par = {s: 0}, {s: -1}
            q = deque([s])
            while q:
                v = q.popleft()
                if best and 2 * dist[v] + 1 >= best:
                    break
                for w in nb[v]:
                    if w not in dist:
                        dist[w], par[w] = dist[v] + 1, v
                        q.append(w)
                    elif par[v] != w:
                        L = dist[v] + dist[w] + 1
                        if not best or L < best:
                            a, b, left, right = v, w, [v], [w]
                            while a != b and (a != -1 and b != -1):
                                if dist.get(a, 0) >= dist.get(b, 0):
                                    a = par[a]
                                    left.append(a)
                                else:
                                    b = par[b]
                                    right.append(b)
                            path = left + right[-2::-1]
                            if len(path) == L:            # a simple cycle through s's BFS tree
                                best, cyc = L, path
        if cyc:
            session.say("girth ", str(best), ": ", ("the cycle", cycle_set(nodes, cyc, f"cycle of {best}")))
        return best

    def two_sides(field, what):
        """(nodes, neighbor sets, the two sides as index lists) from a side field, or by
        two-coloring the graph when field is None."""
        nodes, idx, nb = simple()
        if field is None:
            col, cyc = coloring(nodes, nb)
            if cyc is not None:
                raise GuessError(f"{what}: not two-mode, there is an odd cycle of {len(cyc)} nodes "
                                 "(oddCycle() shows it); give the side field, e.g. " + what + "(kind)")
            return nodes, nb, ([i for i, c in enumerate(col) if c == 0], [i for i, c in enumerate(col) if c == 1])
        f, vals = side_field(g(), field, what)
        sv = [f.get(n) for n in nodes]
        for i in range(len(nodes)):
            for j in nb[i]:
                if sv[i] is not None and sv[i] == sv[j]:
                    raise GuessError(f"{what}: {nodes[i].name} and {nodes[j].name} are both {f.name} == {sv[i]!r} "
                                     "but linked; a two-mode network links only across the sides")
        return nodes, nb, ([i for i, v in enumerate(sv) if v == vals[0]], [i for i, v in enumerate(sv) if v == vals[1]])

    @cmd
    def butterflies(field=None, name="butterfly_count"):
        """Counts the butterflies of a two-mode network: two nodes on one side both
        linked to the same two on the other (a 2x2 biclique, the smallest cycle a
        two-mode network can have; Robins-Alexander clustering is built on them).
        Each node and edge gets the number of butterflies it is in. Counted
        through wedges, from whichever side has fewer (Sanei-Mehri et al. 2018):
        fast on large sparse networks. Returns the total.

        Arguments:
            field  node field with two values saying which side each node is on,
                   e.g. kind (default: found by two-coloring the
                   graph)
            name   node and edge field to store the counts in"""
        nodes, nb, sides = two_sides(field, "butterflies")
        total, per_node, per_edge = butterfly_counts(nb, sides)
        f = node_field(name, INT, 0)
        for v, c in zip(nodes, per_node.tolist()):
            f.set(v, int(c))
        idx = {v: i for i, v in enumerate(nodes)}
        ef = g().addEdgeField(str(getattr(name, "name", name)), INT, 0)
        for e in g()._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            ef.set(e, per_edge.get((min(a, b), max(a, b)), 0))
        print(f"{total:,} butterflies (2x2 bicliques); each node's and edge's count is in {f.name}")
        return total

    @cmd
    def bitriangles(field=None):
        """Counts the bitriangles of a two-mode network: cycles of six, three nodes
        from each side (Opsahl 2013's two-mode analog of a triangle). Counted from
        the triangles of one side's projection, with the nodes each pair shares
        (inclusion-exclusion; no exhaustive search, unlike cycleCounts(6)).

        Arguments:
            field  node field with two values saying which side each node is on,
                   e.g. kind (default: found by two-coloring the
                   graph)"""
        _nodes, nb, sides = two_sides(field, "bitriangles")
        total = bitriangle_count(nb, sides)
        print(f"{total:,} bitriangles (6-cycles across the two sides)")
        return total

    @cmd
    def cycleCounts(maxLength=6, limit=5_000_000):
        """Counts the simple cycles of each length from 3 up, ignoring direction:
        {length: count}. In a two-mode network only even lengths occur. The search
        is exhaustive.

        Arguments:
            maxLength  longest cycle to count
            limit      most search steps before it stops with an error (then try
                       a smaller maxLength)"""
        nodes, _i, nb = simple()
        K = int(maxLength)
        counts = {k: 0 for k in range(3, K + 1)}
        steps = 0
        for s in range(len(nodes)):
            stack = [(s, [s])]
            while stack:
                v, path = stack.pop()
                steps += 1
                if steps > limit:
                    raise GuessError(f"cycleCounts stopped after {limit:,} steps; try a smaller maxLength")
                for w in nb[v]:
                    if w == s and len(path) >= 3:
                        counts[len(path)] += 1
                    elif w > s and w not in path and len(path) < K:
                        stack.append((w, path + [w]))
        return {k: c // 2 for k, c in counts.items()}

    # ---- ranking -----------------------------------------------------------------
    @cmd
    def rankFromPreferences(prefs, smooth=1.0, weight=None, name="rank"):
        """Scores every node so that preferred nodes score higher, and nodes linked
        in the network score alike (ranking on graph data, Agarwal 2006): it
        minimizes the squared misses sum w (f(a) - f(b) - 1)^2 over the
        preferences plus smooth x sum over edges of weight x (f(u) - f(v))^2.
        Nodes without preferences get scores from their neighbors. Prints how many
        preferences it keeps, and returns the field.

        Arguments:
            prefs   a set of directed edges (each from the preferred node; edges
                    of another graph work by name) or a list of (better, worse) or
                    (better, worse, weight) pairs of nodes or names
            smooth  how strongly linked nodes are pulled to score alike
            weight  edge field of network edge weights (default: none, all 1)
            name    node field to store the score in"""
        gr = g()
        nodes = gr._nodes_list()
        idx = {n: i for i, n in enumerate(nodes)}

        def node(x):
            if isinstance(x, Node):
                x = x._name
            n = gr._nodes.get(str(x))
            if n is None:
                raise GuessError(f"no node {x!r}")
            return idx[n]
        pairs = []
        for p in prefs:
            if isinstance(p, Edge):
                pairs.append((node(p._n1), node(p._n2), 1.0))
            elif isinstance(p, (tuple, list)) and len(p) in (2, 3):
                pairs.append((node(p[0]), node(p[1]), float(p[2]) if len(p) == 3 else 1.0))
            else:
                raise GuessError("each preference should be an edge or a (better, worse[, weight]) pair")
        if not pairs:
            raise GuessError("rankFromPreferences needs at least one preference")
        n = len(nodes)
        P, r = np.zeros((n, n)), np.zeros(n)
        for a, b, w in pairs:
            P[a, a] += w
            P[b, b] += w
            P[a, b] -= w
            P[b, a] -= w
            r[a] += w
            r[b] -= w
        L = np.zeros((n, n))
        w_of = weight_of(gr, weight)
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                w = w_of(e)
                L[a, a] += w
                L[b, b] += w
                L[a, b] -= w
                L[b, a] -= w
        f = np.linalg.solve(P + float(smooth) * L + 1e-6 * np.eye(n), r)
        f -= f.min()
        fo = node_field(name, DOUBLE, None)
        for v, x in zip(nodes, f):
            fo.set(v, round(float(x), 6))
        kept = sum(f[a] > f[b] for a, b, _w in pairs)
        print(f"{kept} of {len(pairs)} preferences kept (field {fo.name})")
        return fo
