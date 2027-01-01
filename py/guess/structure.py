"""Structure: weak points, backbones, directed hierarchies, mixing, and how
two partitions agree.

    bridges(); cutNodes()                    edges / nodes whose removal disconnects the graph
    spanningTree(maximum=False)              the backbone (minimum or maximum spanning forest)
    ancestors(node); descendants(node)       upstream / downstream along directed edges
    transitiveReduction(); feedbackEdges()   implied edges of a DAG; edges that make cycles
    assortativity(dept); mixingMatrix(dept)  do similar nodes link?
    triadCensus(); reciprocity(); transitivity()
    compareClusters(louvain_class, dept)  how well two partitions agree (NMI, AMI, ARI, VI, z-Rand,
                                          overlapping NMI, omega); a list compares every pair

Node fields computed on first use: constraint and effsize (Burt's structural
holes: low constraint = a broker), generation (step in a directed hierarchy).
"""
import math
from collections import Counter, defaultdict

import numpy as np

from . import igr
from .algorithms import _nx
from .model import BOOL, DOUBLE, INT, NODE, Field, GSet, GuessError, Node


# ---- graphs for the algorithms (node keys are GUESS nodes) -----------------

def _undirected(graph, prefer=None):
    """A simple undirected networkx graph; parallel edges merge, keeping (as
    `edge`) the lightest (prefer="min") or heaviest ("max") or last one, and
    `count` records how many GUESS edges join the pair. Self-loops are dropped."""
    nx = _nx()
    G = nx.Graph()
    G.add_nodes_from(graph._nodes_list())
    for e in graph._edges_list():
        a, b = e._n1, e._n2
        if a is b:
            continue
        w = e._vals.get("weight", 1.0)
        w = 1.0 if w is None else float(w)
        if G.has_edge(a, b):
            d = G.edges[a, b]
            d["count"] += 1
            if (prefer == "min" and w < d["weight"]) or (prefer == "max" and w > d["weight"]):
                d["weight"], d["edge"] = w, e
        else:
            G.add_edge(a, b, weight=w, edge=e, count=1)
    return G


def _multi_undirected(graph):
    """(igraph multigraph of the non-loop edges, direction ignored, nodes, edges):
    vertex i = nodes[i], igraph edge k = edges[k]."""
    nodes = graph._nodes_list()
    idx = {v._id: i for i, v in enumerate(nodes)}
    edges = [e for e in graph._edges_list() if e._n1 is not e._n2]
    H = igr.module().Graph(n=len(nodes), edges=[(idx[e._n1._id], idx[e._n2._id]) for e in edges])
    return H, nodes, edges


def _spanning_edges(graph, maximum, wname):
    """The GUESS edges networkx's Kruskal picks on _undirected(graph, prefer=...), by
    igraph; None if a weight is NaN (networkx's error). Ranks in Kruskal's stable order
    make the weights distinct, so the tree is unique and the same as networkx's."""
    nodes = graph._nodes_list()
    n = len(nodes)
    idx = {v._id: i for i, v in enumerate(nodes)}
    es = [e for e in graph._edges_list() if e._n1 is not e._n2]
    a = np.fromiter((idx[e._n1._id] for e in es), np.int64, len(es))
    b = np.fromiter((idx[e._n2._id] for e in es), np.int64, len(es))
    w = np.array([1.0 if (x := e._vals.get("weight", 1.0)) is None else float(x) for e in es])
    sign = -1.0 if maximum else 1.0
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo * n + hi
    if np.isnan(w).any():
        return None
    # _undirected keeps each pair's lightest (heaviest) edge, the first on ties, at the
    # pair's first appearance; networkx lists edges node by node in that order
    pick = np.lexsort((np.arange(len(es)), sign * w, key))
    pick = pick[np.r_[True, key[pick][1:] != key[pick][:-1]]] if len(es) else pick
    _, first = np.unique(key, return_index=True)
    pick = pick[np.lexsort((first, lo[first]))]
    chosen = [es[i] for i in pick.tolist()]
    if wname == "weight":
        kw = w[pick]
    else:
        kw = np.ones(len(chosen))
        for i, e in enumerate(chosen if wname is not None else ()):
            try:
                kw[i] = float(e._vals.get(wname, 1.0))
            except (TypeError, ValueError):
                pass
        if np.isnan(kw).any():
            return None
    rank = np.empty(len(kw), np.int64)
    rank[np.argsort(sign * kw, kind="stable")] = np.arange(len(kw))
    H = igr.module().Graph(n=n, edges=np.stack([lo[pick], hi[pick]], 1).tolist())
    return [chosen[k] for k in H.spanning_tree(weights=rank.tolist(), return_tree=False)]


TRIAD_TYPES = ("003", "012", "102", "021D", "021U", "021C", "111D", "111U",
               "030T", "030C", "201", "120D", "120U", "120C", "210", "300")
UNDIRECTED_TRIADS = ("003", "102", "201", "300")     # all an undirected graph can have
UNDIRECTED_MEANING = {"102": "one edge", "201": "open triad", "300": "triangle"}
# Batagelj & Mrvar (2001), Table 1: Tricode(v, u, w) -> triad type (1-based, as TRIAD_TYPES)
_TRICODE_TYPE = np.array([
    1, 2, 2, 3, 2, 4, 6, 8, 2, 6, 5, 7, 3, 8, 7, 11,
    2, 6, 4, 8, 5, 9, 9, 13, 6, 10, 9, 14, 7, 14, 12, 15,
    2, 5, 6, 7, 6, 9, 10, 14, 4, 9, 9, 12, 8, 13, 14, 15,
    3, 7, 8, 11, 7, 12, 14, 15, 8, 14, 13, 15, 11, 15, 15, 16]) - 1


def triad_census(graph, members=False, chunk=4_000_000):
    """The directed triad census of Batagelj & Mrvar, "A subquadratic triad census algorithm
    for large sparse networks with small maximum degree" (Social Networks 23, 2001), with numpy:
    each pair of tied nodes counts as 012/102 against every node tied to neither; each connected
    triad is found once from a pair of a node's neighbors (a triangle only from its lowest
    node) and typed by its Tricode; 003 is what is left of n choose 3. Undirected edges count
    both ways; self-loops and repeated edges don't count. Returns ({type: count}, and with
    members=True {type: set of node indices} for the connected types)."""
    n, A = _arcs(graph)
    return census_of_arcs(n, A, members, chunk)


def _arcs(graph):
    """(n, the graph's arcs as an (m, 2) int64 array of node indices, sorted, no self-loops or
    repeats); an undirected edge is two arcs."""
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    arcs = set()
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            arcs.add((a, b))
            if not e._directed:
                arcs.add((b, a))
    return len(nodes), np.array(sorted(arcs), dtype=np.int64).reshape(-1, 2)


def _in_sorted(x, keys):
    """np.isin(x, keys) for sorted keys, without sorting them again."""
    pos = np.minimum(np.searchsorted(keys, x), len(keys) - 1)
    return keys[pos] == x


def rewired_arcs(n, A, rng, rounds=20, undirected=False):
    """A random graph with every node's in- and out-degree kept: rounds of arc swaps
    (a->b, c->d becomes a->d, c->b), half the arcs paired up at random each round, a swap
    skipped if it would make a self-loop or an arc already there (about 10 tries per arc,
    as motifCensus's rewiring). Mutual pairs aren't kept. undirected=True: A holds each
    edge once and degrees are kept (edges are turned at random before each round, so
    a-b, c-d can become a-d, c-b or a-c, b-d)."""
    A = A.copy()
    m = len(A)

    def key(x, y):
        return np.minimum(x, y) * n + np.maximum(x, y) if undirected else x * n + y
    for _ in range(rounds if m >= 2 else 0):
        if undirected:
            flip = rng.random(m) < 0.5
            A[flip] = A[flip, ::-1]
        keys = np.sort(key(A[:, 0], A[:, 1]))
        perm = rng.permutation(m)
        i, j = perm[0:m - 1:2], perm[1::2]
        k1, k2 = key(A[i, 0], A[j, 1]), key(A[j, 0], A[i, 1])
        # A pair sharing an old or new arc with another pair is skipped, so the swaps kept
        # don't interact and a round is a symmetric move (uniform stationary distribution);
        # judging them against each other's outcomes instead biased the result.
        K = np.sort(np.stack([key(A[i, 0], A[i, 1]), key(A[j, 0], A[j, 1]), k1, k2], 1), 1)
        K[:, 1:][K[:, 1:] == K[:, :-1]] = -1                 # an arc repeated within a pair counts once
        flat = K.ravel()
        order = np.argsort(flat)
        dup = np.diff(flat[order]) == 0
        many = np.zeros(len(flat), bool)
        many[order[1:][dup]] = many[order[:-1][dup]] = True
        shared = (many.reshape(K.shape) & (K >= 0)).any(1)
        ok = ~shared & (A[i, 0] != A[j, 1]) & (A[j, 0] != A[i, 1]) & ~_in_sorted(k1, keys) & ~_in_sorted(k2, keys)
        i, j = i[ok], j[ok]
        A[i, 1], A[j, 1] = A[j, 1].copy(), A[i, 1].copy()
    return A[np.argsort(key(A[:, 0], A[:, 1]))]



def rewired_graph(G, seed=0, rounds=20):
    """A copy of undirected simple networkx graph G with every degree kept and the
    edges swapped at random (rewired_arcs, numpy): the null of double_edge_swap."""
    import networkx as nx
    nodes = list(G)
    idx = {v: i for i, v in enumerate(nodes)}
    A = np.array([(idx[a], idx[b]) for a, b in G.edges() if a != b], np.int64).reshape(-1, 2)
    R = nx.Graph()
    R.add_nodes_from(nodes)
    if len(A) >= 2:
        A = rewired_arcs(len(nodes), A, np.random.default_rng(seed), rounds=rounds, undirected=True)
    R.add_edges_from((nodes[a], nodes[b]) for a, b in A.tolist())
    return R

def man_arcs(n, A, rng):
    """A random graph with the same numbers of mutual, one-way (and so empty) pairs as A (the
    U|MAN null of Holland & Leinhardt): the pairs at random, each one-way pair a random way."""
    keys = A[:, 0] * n + A[:, 1]
    mutual = np.isin(A[:, 1] * n + A[:, 0], keys)
    return _dyad_arcs(n, int(mutual.sum()) // 2, int((~mutual).sum()), rng)


def man_moments(n, M, A):
    """Exact mean and covariance of the 16 triad counts under U|MAN (n nodes, M mutual and A
    one-way pairs placed at random, each one-way pair a random way; Holland & Leinhardt 1975).
    Each triad's three pairs, and each pair of triads' five or six pairs, are a draw without
    replacement from the pairs, so the sums run over Tricodes with falling factorials (exact
    fractions: the covariance is a small difference of huge numbers). Returns (E, C) as floats
    in TRIAD_TYPES order."""
    from fractions import Fraction
    D, N = n * (n - 1) // 2, n * (n - 1) // 2 - M - A

    def ff(x, k):
        out = 1
        for i in range(k):
            out *= x - i
        return out

    def states(code, pairs):                   # dyad states: 0 empty, 1 and 2 one-way, 3 mutual
        return [(code >> (2 * i)) & 3 for i in range(pairs)]

    def prob(st):                              # chance these distinct pairs are in these states
        km, ka = st.count(3), st.count(1) + st.count(2)
        k = len(st)
        den = ff(D, k)
        return Fraction(ff(M, km) * ff(A, ka) * ff(N, k - km - ka), den * 2 ** ka) if den else Fraction(0)

    T = _TRICODE_TYPE
    P = [Fraction(0)] * 16
    for c in range(64):
        P[T[c]] += prob(states(c, 3))
    Q2 = [[Fraction(0)] * 16 for _ in range(16)]       # two triads sharing the pair (0, 1)
    for c in range(64):
        for rest in range(16):
            Q2[T[c]][T[(c & 3) | (rest << 2)]] += prob(states(c | (rest << 6), 5))
    by_mix = defaultdict(lambda: [Fraction(0)] * 16)   # (mutual, one-way, empty) -> chance weights
    for c in range(64):
        st = states(c, 3)
        by_mix[(st.count(3), st.count(1) + st.count(2))][T[c]] += Fraction(1, 2 ** (st.count(1) + st.count(2)))
    Q6 = [[Fraction(0)] * 16 for _ in range(16)]       # two triads with no pair in common
    den = ff(D, 6)
    if den:
        for (m1, a1), w1 in by_mix.items():
            for (m2, a2), w2 in by_mix.items():
                p = Fraction(ff(M, m1 + m2) * ff(A, a1 + a2) * ff(N, 6 - m1 - m2 - a1 - a2), den)
                for i in range(16):
                    if w1[i]:
                        for j in range(16):
                            Q6[i][j] += p * w1[i] * w2[j]
    t3 = math.comb(n, 3)
    share2, apart = t3 * 3 * max(n - 3, 0), t3 * (3 * math.comb(max(n - 3, 0), 2) + math.comb(max(n - 3, 0), 3))
    E = [t3 * p for p in P]
    C = [[(t3 * P[i] if i == j else 0) + share2 * Q2[i][j] + apart * Q6[i][j] - E[i] * E[j]
          for j in range(16)] for i in range(16)]
    return np.array([float(x) for x in E]), np.array([[float(x) for x in r] for r in C])


def _triad_position_counts(n, A, code_pos):
    """Each node's count of the 36 triad positions, from its neighbours outward: triads with
    a tie to v are listed (both others next to v; one next to v and the third tied to it);
    the rest are counted, since their code depends only on the ties v has or the other two
    share. A position ignores which of the other two is which, so pairs go in either order."""
    counts = np.zeros((n, 36), np.int64)
    if n < 3:
        return counts
    keys = A[:, 0] * n + A[:, 1]                    # sorted, as _arcs gives them

    def arc(x, y):
        return _in_sorted(x * n + y, keys).astype(np.int64)
    U = np.unique(np.concatenate([A, A[:, ::-1]]), axis=0) if len(A) else np.zeros((0, 2), np.int64)
    ptr = np.searchsorted(U[:, 0], np.arange(n + 1))
    nbr = U[:, 1]
    pu = U[U[:, 0] < U[:, 1]]                       # every tied pair once
    pt = arc(pu[:, 0], pu[:, 1]) + 2 * arc(pu[:, 1], pu[:, 0])
    t_mut, t_asym = int((pt == 3).sum()), int((pt < 3).sum())
    for v in range(n):
        N = nbr[ptr[v]:ptr[v + 1]]
        d = len(N)
        vv = np.full(d, v)
        vu = arc(vv, N) + 2 * arc(N, vv)            # v's ties with each neighbour
        codes, weights = [], []
        # both others next to v
        i, j = np.triu_indices(d, 1)
        a, b = N[i], N[j]
        ab = arc(a, b) + 2 * arc(b, a)
        codes.append(vu[i] + 4 * vu[j] + 16 * ab)
        weights.append(np.ones(len(a), np.int64))
        # one next to v (u), the third (w) tied to u but not to v
        deg = ptr[N + 1] - ptr[N]
        uu = np.repeat(np.arange(d), deg)
        w = nbr[np.concatenate([np.arange(ptr[x], ptr[x + 1]) for x in N])] if d else np.zeros(0, np.int64)
        away = (w != v) & ~_in_sorted(w, N)
        uu, w = uu[away], w[away]
        uw = arc(N[uu], w) + 2 * arc(w, N[uu])
        codes.append(vu[uu] + 16 * uw)
        weights.append(np.ones(len(w), np.int64))
        # one next to v, the third tied to neither
        codes.append(vu)
        weights.append(n - 1 - d - np.bincount(uu, minlength=d))
        # neither next to v: the pair's own tie (null, one-way, mutual)
        seen = np.concatenate([ab, uw])
        mut = t_mut - int((vu == 3).sum()) - int((seen == 3).sum())
        asym = t_asym - int((vu < 3).sum()) - int(((seen == 1) | (seen == 2)).sum())
        rest = n - 1 - d
        codes.append(np.array([0, 16, 48]))
        weights.append(np.array([rest * (rest - 1) // 2 - mut - asym, asym, mut]))
        c, wt = np.concatenate(codes), np.concatenate(weights)
        counts[v] = np.bincount(code_pos[c], weights=wt, minlength=36).astype(np.int64)
    return counts


def triad_positions():
    """(position of node 0 for each of the 64 Tricodes, the 36 positions as (type, ties out,
    ties in)); a position is a Tricode up to swapping nodes 1 and 2, and (type, out, in) tells
    the 36 apart."""
    def swap(c):
        return ((c >> 2) & 3) | ((c & 3) << 2) | (((c >> 5) & 1) << 4) | (((c >> 4) & 1) << 5)
    lab = [(TRIAD_TYPES[_TRICODE_TYPE[c]], (c & 1) + ((c >> 2) & 1), ((c >> 1) & 1) + ((c >> 3) & 1))
           for c in range(64)]
    labels = sorted(set(lab), key=lambda x: (TRIAD_TYPES.index(x[0]), -x[1], -x[2]))
    assert len(labels) == 36 and all(lab[c] == lab[swap(c)] for c in range(64))
    index = {x: i for i, x in enumerate(labels)}
    return np.array([index[x] for x in lab]), labels


def gnp_arcs(n, A, rng, undirected=False):
    """G(n, p) with p the density of A: each pair (undirected) or each ordered pair tied by chance,
    so the edge count varies (nx.gnp_random_graph); as M and one-way counts drawn by the multinomial."""
    N = n * (n - 1) // 2
    if undirected:
        return _dyad_arcs(n, int(rng.binomial(N, len(A) / 2 / N)) if N else 0, 0, rng)
    p = len(A) / (2 * N) if N else 0.0
    M, one, _ = rng.multinomial(N, [p * p, 2 * p * (1 - p), (1 - p) ** 2])
    return _dyad_arcs(n, int(M), int(one), rng)


def _dyad_arcs(n, M, one, rng):
    """Arcs of M mutual and `one` one-way pairs at random, each one-way pair a random way."""
    pairs = np.zeros(0, np.int64)
    while len(pairs) < M + one:
        a, b = rng.integers(0, n, 2 * (M + one) + 16), rng.integers(0, n, 2 * (M + one) + 16)
        k = np.concatenate([pairs, (np.minimum(a, b) * n + np.maximum(a, b))[a != b]])
        u, first = np.unique(k, return_index=True)
        pairs = u[np.argsort(first)]                     # distinct, in the order drawn
    pairs = pairs[:M + one]
    lo, hi = pairs // n, pairs % n
    flip = rng.random(one) < 0.5
    src = np.concatenate([lo[:M], hi[:M], np.where(flip, hi[M:], lo[M:])])
    dst = np.concatenate([hi[:M], lo[:M], np.where(flip, lo[M:], hi[M:])])
    B = np.stack([src, dst], 1).astype(np.int64)
    return B[np.argsort(B[:, 0] * n + B[:, 1])]


def census_of_arcs(n, A, members=False, chunk=4_000_000):
    """triad_census on n nodes and the arcs A (as _arcs gives them, sorted and unique)."""
    census = dict.fromkeys(TRIAD_TYPES, 0)
    found = {t: set() for t in TRIAD_TYPES} if members else None
    arc_keys = A[:, 0] * n + A[:, 1]                     # sorted: membership by searchsorted

    def link(x, y):
        k = x * n + y
        pos = np.searchsorted(arc_keys, k)
        return (pos < len(arc_keys)) & (arc_keys[np.minimum(pos, len(arc_keys) - 1)] == k)

    # undirected neighbor lists (CSR, sorted within each row)
    lo, hi = np.minimum(A[:, 0], A[:, 1]), np.maximum(A[:, 0], A[:, 1])
    pairs = np.unique(lo * n + hi) if len(A) else np.zeros(0, np.int64)
    pa, pb = pairs // n, pairs % n
    src = np.concatenate([pa, pb]); dst = np.concatenate([pb, pa])
    order = np.lexsort((dst, src))
    src, dst = src[order], dst[order]
    deg = np.bincount(src, minlength=n)
    start = np.concatenate([[0], np.cumsum(deg)])
    common = np.zeros(len(pairs), np.int64)               # shared neighbors of each tied pair

    # wedges: center c with neighbors a < b, centers in chunks of about `chunk` wedges
    later = deg[src] - 1 - (np.arange(len(src)) - start[src])   # neighbors after this one in its row
    cum = np.cumsum(later)
    p0 = 0
    while p0 < len(src):
        p1 = int(np.searchsorted(cum, (cum[p0 - 1] if p0 else 0) + chunk, side="right"))
        p1 = max(p1, p0 + 1)
        cnt = later[p0:p1]
        tot = int(cnt.sum())
        if tot:
            first = np.repeat(np.arange(p0, p1), cnt)
            off = np.arange(tot) - np.repeat(np.cumsum(cnt) - cnt, cnt)
            c, a, b = src[first], dst[first], dst[first + 1 + off]
            closed = link(a, b) | link(b, a)
            if closed.any():                              # the pair (a, b) shares neighbor c
                np.add.at(common, np.searchsorted(pairs, a[closed] * n + b[closed]), 1)
            keep = ~closed | (c < a)                       # a triangle counts once, from its lowest node
            c, a, b = c[keep], a[keep], b[keep]
            code = (link(c, a) + 2 * link(a, c) + 4 * link(c, b) + 8 * link(b, c)
                    + 16 * link(a, b) + 32 * link(b, a))
            kinds = _TRICODE_TYPE[code]
            for t, k in zip(*np.unique(kinds, return_counts=True)):
                census[TRIAD_TYPES[t]] += int(k)
                if members:
                    m = kinds == t
                    found[TRIAD_TYPES[t]].update(np.unique(np.concatenate([c[m], a[m], b[m]])).tolist())
        p0 = p1

    # dyadic triads: each tied pair with every node tied to neither
    if len(pairs):
        others = n - 2 - (deg[pa] - 1 + deg[pb] - 1 - common)
        mutual = link(pa, pb) & link(pb, pa)
        census["102"] = int(others[mutual].sum())
        census["012"] = int(others[~mutual].sum())
    census["003"] = n * (n - 1) * (n - 2) // 6 - sum(census.values())   # Python ints: no overflow
    return (census, found) if members else census


def _directed(graph, only_directed=False):
    """A simple DiGraph: directed edges one way, undirected edges both ways
    (unless only_directed). `edges` on each arc lists the GUESS edges."""
    nx = _nx()
    G = nx.DiGraph()
    G.add_nodes_from(graph._nodes_list())
    for e in graph._edges_list():
        if only_directed and not e._directed:
            continue
        arcs = [(e._n1, e._n2)] if e._directed else [(e._n1, e._n2), (e._n2, e._n1)]
        for a, b in arcs:
            if G.has_edge(a, b):
                G.edges[a, b]["edges"].append(e)
            else:
                G.add_edge(a, b, edges=[e])
    return G


# ---- computed node fields ----------------------------------------------------

def _clean(values):
    return {k: (None if isinstance(v, float) and math.isnan(v) else float(v)) for k, v in values.items()}


def _burt(graph):
    """Burt's measures over _undirected(graph) (its weights: the first of
    parallel edges) from igraph's triangles: (nodes, src, degree, local
    constraint of each arc src -> its other end, effective size), or None
    without igraph."""
    ig = igr.module()
    if ig is None:
        return None
    nodes = graph._nodes_list()
    n = len(nodes)
    idx = {v._id: i for i, v in enumerate(nodes)}
    edges = [e for e in graph._edges_list() if e._n1 is not e._n2]
    w = np.array([float(x if (x := e._vals.get("weight", 1.0)) is not None else 1.0) for e in edges])
    a = np.fromiter((idx[e._n1._id] for e in edges), np.int64, len(edges))
    b = np.fromiter((idx[e._n2._id] for e in edges), np.int64, len(edges))
    a, b = np.minimum(a, b), np.maximum(a, b)
    first = np.unique(a * n + b, return_index=True)[1]
    a, b, w = a[first], b[first], w[first]
    src, dst, ww = np.concatenate([a, b]), np.concatenate([b, a]), np.concatenate([w, w])
    s = np.bincount(src, ww, n)
    mx = np.full(n, -np.inf)
    np.maximum.at(mx, src, ww)
    with np.errstate(divide="ignore", invalid="ignore"):     # networkx: 0 where the norm is 0
        p = np.where(s[src] != 0, ww / s[src], 0.0)
        m = np.where(mx[src] != 0, ww / mx[src], 0.0)
    key = src * n + dst
    order = np.argsort(key)
    skey = key[order]

    def arc(u, v):
        return order[np.searchsorted(skey, u * n + v)]
    T = np.array(ig.Graph(n=n, edges=np.stack([a, b], 1).tolist()).list_triangles(), np.int64).reshape(-1, 3)
    ind, red = np.zeros(len(src)), np.zeros(n)
    for x, y, z in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
        u, v, c = T[:, x], T[:, y], T[:, z]                  # arc u -> v, common neighbour c
        puc = p[arc(u, c)]
        ind += np.bincount(arc(u, v), puc * p[arc(c, v)], len(src))
        red += np.bincount(u, puc * m[arc(v, c)], n)
    deg = np.bincount(src, minlength=n)
    return nodes, src, deg, (p + ind) ** 2, deg - red


def _constraint(graph):
    burt = _burt(graph)
    if burt:
        nodes, src, deg, lc, _eff = burt
        con = np.where(deg > 0, np.bincount(src, lc, len(nodes)), np.nan)
        return _clean(dict(zip(nodes, con.tolist())))
    nx = _nx()
    G = _undirected(graph)
    G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])
    vals = _clean(nx.constraint(G, weight="weight")) if len(G) else {}
    return {n: vals.get(n) for n in graph._nodes_list()}


def _effsize(graph):
    burt = _burt(graph)
    if burt:
        nodes, _src, deg, _lc, eff = burt
        vals = _clean(dict(zip(nodes, np.where(deg > 0, eff, np.nan).tolist())))
        return {v: (x if x is not None else 0.0) for v, x in vals.items()}
    nx = _nx()
    G = _undirected(graph)
    vals = _clean(nx.effective_size(G, weight="weight")) if len(G) else {}
    return {n: (vals.get(n) if vals.get(n) is not None else 0.0) for n in graph._nodes_list()}


def _generation(graph):
    """0 for nodes nothing points to, then 1, 2, ... along directed edges; a
    strongly connected group (a cycle) shares one generation."""
    nx = _nx()
    G = _directed(graph, only_directed=True)
    C = nx.condensation(G)
    gen = {}
    for i, layer in enumerate(nx.topological_generations(C)):
        for c in layer:
            for n in C.nodes[c]["members"]:
                gen[n] = i
    return gen, INT


LAZY = {"constraint": _constraint, "effsize": _effsize, "generation": _generation}


# ---- partition comparison ----------------------------------------------------

def _contingency(a, b):
    la, ia = np.unique(np.asarray(a, dtype=object).astype(str), return_inverse=True)
    lb, ib = np.unique(np.asarray(b, dtype=object).astype(str), return_inverse=True)
    m = np.zeros((len(la), len(lb)))
    np.add.at(m, (ia, ib), 1)
    return m


def _entropy(p):
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


def _expected_mi(m):
    """Expected mutual information of two partitions with these group sizes under the
    hypergeometric (permutation) model (Vinh, Epps & Bailey 2009)."""
    n = int(m.sum())
    ra, rb = m.sum(1).astype(int), m.sum(0).astype(int)
    lf = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, n + 1)))])      # log k!
    emi = 0.0
    for x in ra:
        for y in rb:
            k = np.arange(max(1, x + y - n), min(x, y) + 1)
            if not len(k):
                continue
            logp = (lf[x] + lf[y] + lf[n - x] + lf[n - y] - lf[n] - lf[k] - lf[x - k] - lf[y - k]
                    - lf[n - x - y + k])
            emi += float((k / n * np.log(n * k / (x * y)) * np.exp(logp)).sum())
    return emi


def _zrand(m):
    """Traud, Kelsic, Mucha & Porter (2011), eqs. 2.1-2.3: how many standard deviations
    the pairs grouped together in both partitions lie above chance."""
    n = float(m.sum())
    if n < 4:
        raise GuessError("z-Rand needs at least 4 elements")
    comb = lambda x: x * (x - 1) / 2  # noqa: E731
    M, M1, M2 = comb(n), comb(m.sum(1)).sum(), comb(m.sum(0)).sum()
    w = comb(m).sum()
    C1 = n * (n * n - 3 * n - 2) - 8 * (n + 1) * M1 + 4 * (m.sum(1) ** 3).sum()
    C2 = n * (n * n - 3 * n - 2) - 8 * (n + 1) * M2 + 4 * (m.sum(0) ** 3).sum()
    a, b = (4 * M1 - 2 * M) ** 2, (4 * M2 - 2 * M) ** 2
    var = (M / 16 - a * b / (256 * M * M) + C1 * C2 / (16 * n * (n - 1) * (n - 2))
           + (a - 4 * C1 - 4 * M) * (b - 4 * C2 - 4 * M) / (64 * n * (n - 1) * (n - 2) * (n - 3)))
    if var <= 0:
        return 0.0                     # one partition is a single group or all singletons: nothing to test
    return float((w - M1 * M2 / M) / math.sqrt(var))


def _jackknife_assortativity(pairs, categorical):
    """(r, jackknife error) over the edges' end values, each edge counted both ways, as
    graph-tool's assortativity does: r again without each edge, error = sqrt(sum (r - r_e)^2)."""
    if categorical:
        cats = {v: i for i, v in enumerate(dict.fromkeys(v for p in pairs for v in p))}
        x = np.array([cats[a] for a, _b in pairs])
        y = np.array([cats[b] for _a, b in pairs])
        a = np.bincount(np.concatenate([x, y]), minlength=len(cats)).astype(float)    # ends per value
        m, same, s2 = 2.0 * len(x), 2.0 * (x == y).sum(), (a ** 2).sum()

        def r(m, same, s2):
            t2 = s2 / m ** 2
            with np.errstate(divide="ignore", invalid="ignore"):
                return (same / m - t2) / (1 - t2)
        s2_less = np.where(x == y, s2 - 4 * a[x] + 4, s2 - 2 * a[x] + 1 - 2 * a[y] + 1)
        r0, rl = r(m, same, s2), r(m - 2, same - 2 * (x == y), s2_less)
    else:
        x, y = np.array(pairs, float).T

        def r(m, s1, s11, s12):
            mu = s1 / m
            with np.errstate(divide="ignore", invalid="ignore"):
                return (s12 / m - mu ** 2) / (s11 / m - mu ** 2)
        m, s1, s11, s12 = 2.0 * len(x), (x + y).sum(), (x ** 2 + y ** 2).sum(), 2 * (x * y).sum()
        r0, rl = r(m, s1, s11, s12), r(m - 2, s1 - x - y, s11 - x ** 2 - y ** 2, s12 - 2 * x * y)
    return float(r0), float(np.sqrt(np.nansum((r0 - rl) ** 2)))


PARTITION_METHODS = ("nmi", "ami", "ari", "rand", "vi", "nvi", "zrand", "overlap")


def compare_partitions(a, b, method="nmi"):
    m = _contingency(a, b)
    n = m.sum()
    if n == 0:
        raise GuessError("no elements have both values")
    method = str(method).lower()
    if method == "zrand":
        return _zrand(m)
    if method == "overlap":
        # graph-tool's partition_overlap: the share of elements in the same group once the
        # groups are paired up to agree the most (a maximum-weight matching of the contingency table)
        import networkx as nx
        B = nx.Graph()
        B.add_weighted_edges_from((("a", i), ("b", j), int(m[i, j])) for i, j in zip(*np.nonzero(m)))
        return float(sum(B.edges[x, y]["weight"] for x, y in nx.max_weight_matching(B)) / n)
    pa, pb, pab = m.sum(1) / n, m.sum(0) / n, m / n
    ha, hb = _entropy(pa), _entropy(pb)
    nz = pab > 0
    mi = float((pab[nz] * np.log(pab[nz] / np.outer(pa, pb)[nz])).sum())
    if method == "nmi":
        return 1.0 if ha + hb == 0 else 2 * mi / (ha + hb)
    if method == "ami":
        emi = _expected_mi(m)
        top = (ha + hb) / 2 - emi
        return 1.0 if abs(top) < 1e-12 else (mi - emi) / top
    if method == "vi":
        return ha + hb - 2 * mi
    if method == "nvi":
        return 0.0 if n < 2 else (ha + hb - 2 * mi) / math.log(n)
    comb = lambda x: x * (x - 1) / 2  # noqa: E731
    sum_ij = comb(m).sum()
    sum_a, sum_b = comb(m.sum(1)).sum(), comb(m.sum(0)).sum()
    total = comb(n)
    if method == "rand":
        return 1.0 if total == 0 else float((total + 2 * sum_ij - sum_a - sum_b) / total)
    if method in ("ari", "adjusted_rand"):
        expected = sum_a * sum_b / total if total else 0
        top = (sum_a + sum_b) / 2 - expected
        return 1.0 if top == 0 else float((sum_ij - expected) / top)
    raise GuessError("method should be " + ", ".join(repr(x) for x in PARTITION_METHODS)
                     + ", or for overlapping communities 'onmi' or 'omega'")


# ---- commands ----------------------------------------------------------------

def install(session):
    for name, fn in LAZY.items():
        session.graph.lazy_fields[(NODE, name)] = fn

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def node(x):
        return _node_of(x)

    def _node_of(x):
        if isinstance(x, Node):
            return x
        if isinstance(x, str) and x in g()._nodes:
            return g()._nodes[x]
        raise GuessError(f"expected a node, got {x!r}")

    def field(f, what):
        if isinstance(f, Field):
            return f
        if isinstance(f, str):
            for schema in (g().node_schema, g().edge_schema):
                if f in schema:
                    return schema[f]
        raise GuessError(f"{what} needs a field, e.g. {what}(dept)")

    # ---- weak points and backbones -------------------------------------------
    @cmd
    def bridges():
        """bridges(): the edges whose removal would split a connected part of the
        graph in two (direction ignored; a pair joined by parallel edges is never
        a bridge). bridges().color = red shows the weak ties."""
        if igr.module() is not None:
            H, _nodes, edges = _multi_undirected(g())
            return GSet(sorted((edges[k] for k in H.bridges()), key=lambda e: e._id), "bridges")
        nx = _nx()
        G = _undirected(g())
        out = [G.edges[a, b]["edge"] for a, b in nx.bridges(G) if G.edges[a, b]["count"] == 1]
        return GSet(sorted(out, key=lambda e: e._id), "bridges")

    @cmd
    def cutNodes():
        """cutNodes(): the nodes whose removal would split a connected part of the
        graph (articulation points; direction ignored)."""
        if igr.module() is not None:
            H, nodes, _edges = _multi_undirected(g())
            return GSet(sorted((nodes[v] for v in H.articulation_points()), key=lambda n: n._id), "cut nodes")
        nx = _nx()
        G = _undirected(g())
        return GSet(sorted(nx.articulation_points(G), key=lambda n: n._id), "cut nodes")

    @cmd
    def spanningTree(maximum=False, weight="weight"):
        """Returns the edges of a minimum spanning tree (a forest if the graph is
        in pieces) by edge weight: the cheapest backbone that keeps everything
        connected.

        Arguments:
            maximum  true keeps the strongest ties instead, a good backbone when
                     weight means strength
            weight   the edge field to use (e.g. km); None counts every edge
                     the same

        Example: showOnly(spanningTree(maximum=True))"""
        wname = None if weight is None else str(getattr(weight, "name", weight))
        if wname is not None and wname != "weight" and wname not in g().edge_schema:
            raise GuessError(f"weight= should be an edge field, got {weight!r}")
        out = _spanning_edges(g(), maximum, wname) if igr.module() is not None else None
        if out is not None:
            return GSet(sorted(out, key=lambda e: e._id), "maximum spanning tree" if maximum else "spanning tree")
        nx = _nx()
        G = _undirected(g(), prefer="max" if maximum else "min")
        if wname != "weight":
            for _a, _b, d in G.edges(data=True):
                v = 1.0 if wname is None else d["edge"]._vals.get(wname, 1.0)
                try:
                    d["weight"] = float(v)
                except (TypeError, ValueError):
                    d["weight"] = 1.0
        fn = nx.maximum_spanning_edges if maximum else nx.minimum_spanning_edges
        out = [d["edge"] for _a, _b, d in fn(G, weight="weight", data=True)]
        return GSet(sorted(out, key=lambda e: e._id), "maximum spanning tree" if maximum else "spanning tree")

    # ---- directed structure --------------------------------------------------
    @cmd
    def ancestors(node):
        """Every node with a directed path to a node (upstream: what it depends
        on or cites, transitively). Undirected edges count both ways.

        Arguments:
            node  the node to start from"""
        nx = _nx()
        node = _node_of(node)
        return GSet(sorted(nx.ancestors(_directed(g()), node), key=lambda m: m._id), f"ancestors of {node._name}")

    @cmd
    def descendants(node):
        """Every node reachable from a node along directed edges (downstream:
        what depends on it, or what it leads to).

        Arguments:
            node  the node to start from"""
        nx = _nx()
        node = _node_of(node)
        return GSet(sorted(nx.descendants(_directed(g()), node), key=lambda m: m._id), f"descendants of {node._name}")

    @cmd
    def feedbackEdges():
        """feedbackEdges(): directed edges that close cycles (back edges of a
        depth-first search, plus self-loops); removing or reversing them leaves
        the directed part acyclic. A small set, not necessarily the smallest."""
        G = _directed(g(), only_directed=True)
        state, back = {}, []
        for root in sorted(G, key=lambda n: n._id):
            if root in state:
                continue
            stack = [(root, iter(sorted(G.successors(root), key=lambda n: n._id)))]
            state[root] = 1
            while stack:
                v, it = stack[-1]
                for w in it:
                    if state.get(w) == 1:
                        back += G.edges[v, w]["edges"]
                    elif w not in state:
                        state[w] = 1
                        stack.append((w, iter(sorted(G.successors(w), key=lambda n: n._id))))
                        break
                else:
                    state[v] = 2
                    stack.pop()
        uniq = {e._id: e for e in back}
        return GSet(sorted(uniq.values(), key=lambda e: e._id), "feedback edges")

    @cmd
    def mainPath(name=None, weights="spc", method="local", routes=1):
        """Finds the main path of a citation (or other flow) network: the chain
        of directed edges that the most source-to-sink paths run through
        (Hummon and Doreian's main path analysis; Batagelj 2003). Each directed
        edge gets its traversal weight in an edge field. Edges closing cycles
        (feedbackEdges()) are ignored. Returns the path's nodes and edges. In a
        citation network with edges citing -> cited, it runs from recent work
        back to the field's foundations.

        Arguments:
            name     the edge field for the traversal weights (default: named
                     after weights)
            weights  how edges are weighted (splc and spnp are scaled so the
                     largest is 1):
                       "spc"   search path count: source-to-sink paths through
                               the edge, as a share of all of them (0..1)
                       "splc"  search path link count: paths from any node to
                               a sink
                       "spnp"  search path node pair: paths from any node to
                               any node
            method   "local" starts at the strongest edge and extends both ways
                     along the strongest edge, to a source and a sink (the
                     key-route path); "global" finds the source-to-sink path
                     with the largest total weight
            routes   with method="local", start from this many strongest edges
                     and join their paths"""
        wt = str(weights).lower()
        how = str(method).lower()
        if wt not in ("spc", "splc", "spnp") or how not in ("local", "global"):
            raise GuessError('weights should be "spc", "splc" or "spnp"; method "local" or "global"')
        if int(routes) < 1:
            raise GuessError("routes should be 1 or more")
        name = wt if name is None else name
        gr = g()
        back = {e._id for e in feedbackEdges()}
        edges = [e for e in gr._edges_list() if e._directed and e._id not in back and e._n1 is not e._n2]
        if not edges:
            raise GuessError("mainPath needs directed edges (e.g. citing -> cited)")
        out, inc = defaultdict(list), defaultdict(list)
        nodes = set()
        for e in edges:
            out[e._n1].append(e)
            inc[e._n2].append(e)
            nodes.update((e._n1, e._n2))
        # topological order (Kahn) of the acyclic part
        indeg = {n: len(inc[n]) for n in nodes}
        order = []
        ready = sorted((n for n in nodes if indeg[n] == 0), key=lambda n: n._id)
        while ready:
            n = ready.pop()
            order.append(n)
            for e in out[n]:
                indeg[e._n2] -= 1
                if indeg[e._n2] == 0:
                    ready.append(e._n2)
        # paths reaching n: from sources only (spc), or starting anywhere (splc, spnp)
        anywhere_in = wt != "spc"
        before = {}
        for n in order:
            before[n] = (1 if anywhere_in or not inc[n] else 0) + sum(before[e._n1] for e in inc[n])
        after = {}           # paths leaving n: to sinks (spc, splc), or ending anywhere (spnp)
        for n in reversed(order):
            after[n] = (1 if wt == "spnp" or not out[n] else 0) + sum(after[e._n2] for e in out[n])
        spc = {e._id: before[e._n1] * after[e._n2] for e in edges}
        total = (sum(before[n] for n in nodes if not out[n]) if wt == "spc" else max(spc.values())) or 1
        f = gr.addEdgeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for e in edges:
            f.set(e, spc[e._id] / total)
        if how == "global":
            # the source-to-sink path with the largest total weight (longest path in a DAG)
            gain, via = {}, {}
            for n in order:
                best_in = max(inc[n], key=lambda e: (gain[e._n1] + spc[e._id], -e._id), default=None)
                gain[n] = 0 if best_in is None else gain[best_in._n1] + spc[best_in._id]
                via[n] = best_in
            n = max((x for x in nodes if not out[x]), key=lambda x: (gain[x], -x._id))
            path = []
            while via[n] is not None:
                path.insert(0, via[n])
                n = via[n]._n1
            members = [path[0]._n1] + [e._n2 for e in path]
            print(f"global main path ({wt}): {len(members)} nodes, total weight {gain[members[-1]] / total:.3g}")
            return GSet(members + path, "main path")
        picked = []
        for best in sorted(edges, key=lambda e: (-spc[e._id], e._id))[:int(routes)]:
            path = [best]
            n = best._n2
            while out[n]:
                e = max(out[n], key=lambda x: (spc[x._id], -x._id))
                path.append(e)
                n = e._n2
            n = best._n1
            while inc[n]:
                e = max(inc[n], key=lambda x: (spc[x._id], -x._id))
                path.insert(0, e)
                n = e._n1
            picked += [e for e in path if e not in picked]
        members = list(dict.fromkeys(x for e in picked for x in (e._n1, e._n2)))
        top = max(spc.values()) / total
        if wt == "spc":
            print(f"main path: {len(members)} nodes; its strongest link carries {top:.0%} of all source-to-sink paths"
                  + (f" ({routes} key routes)" if int(routes) > 1 else ""))
        else:
            print(f"main path ({wt}): {len(members)} nodes" + (f" ({routes} key routes)" if int(routes) > 1 else ""))
        return GSet(members + picked, "main path")

    @cmd
    def transitiveReduction(name="redundant"):
        """In a directed acyclic graph, finds the edges implied by longer paths
        (a -> c when a -> b -> c exists, and repeated edges), marks them in an
        edge field and returns them, so transitiveReduction().visible = false
        shows the backbone of a citation or dependency graph. Only directed
        edges count; cycles are an error (see feedbackEdges).

        Arguments:
            name  the true/false edge field that marks redundant edges"""
        nx = _nx()
        G = _directed(g(), only_directed=True)
        if not nx.is_directed_acyclic_graph(G):
            raise GuessError("the directed edges form cycles: feedbackEdges() lists edges to break them")
        keep = set(nx.transitive_reduction(G).edges())
        redundant = []
        for a, b, d in G.edges(data=True):
            es = sorted(d["edges"], key=lambda e: e._id)
            redundant += es if (a, b) not in keep else es[1:]
        gr = g()
        fname = str(getattr(name, "name", name))
        f = gr.edge_schema.get(fname) or gr.addEdgeField(fname, BOOL, False)
        ids = {e._id for e in redundant}
        for e in gr._edges_list():
            f.set(e, e._id in ids if e._directed else False)
        return GSet(sorted(redundant, key=lambda e: e._id), "redundant edges")

    # ---- mixing --------------------------------------------------------------
    @cmd
    def assortativity(field=None, categorical=None, error=False):
        """Degree assortativity of the graph (positive when hubs link to hubs,
        negative when hubs link to small nodes), or homophily by a node field
        (near 1 = ties stay within the same value, 0 = random mixing, negative =
        ties cross values). Numeric fields use the correlation of values across
        edges.

        Arguments:
            field        a node field (e.g. dept); default: measure by degree
            categorical  true treats a numeric field (a grade, a class number)
                         as categories; false treats a text field's values as
                         numbers (default: decided by the field's type)
            error        true returns (value, standard error), the error by
                         a jackknife over edges, as graph-tool's
                         assortativity gives it

        Example: assortativity(dept, error=true)"""
        if categorical is not None and not isinstance(categorical, (bool, int)):
            name = getattr(categorical, "name", categorical)
            raise GuessError(f"categorical= is true or false; the field goes first: assortativity({name}, categorical=true)")
        if field is None and igr.module() is not None and not error:
            H = igr.simple_undirected(g())
            if H.ecount() == 0:
                raise GuessError("no edges")
            return float(H.assortativity_degree(directed=False))
        nx = _nx()
        G = _undirected(g())
        if field is None:
            if G.number_of_edges() == 0:
                raise GuessError("no edges")
            if error:
                return _jackknife_assortativity([(G.degree(a), G.degree(b)) for a, b in G.edges()], False)
            return float(nx.degree_assortativity_coefficient(G))
        f = _node_field(field, "assortativity")
        vals = {n: f.get(n) for n in G}
        G.remove_nodes_from([n for n, v in vals.items() if v is None])
        if G.number_of_edges() == 0:
            raise GuessError(f"no edges between nodes with a value of {f.name}")
        nx.set_node_attributes(G, {n: vals[n] for n in G}, "v")
        numeric = f.type in ("INTEGER", "DOUBLE") if categorical is None else not categorical
        if numeric:
            try:
                nx.set_node_attributes(G, {n: float(vals[n]) for n in G}, "v")
            except (TypeError, ValueError):
                raise GuessError(f"{f.name} has values that aren't numbers; use categorical=true") from None
            if error:
                return _jackknife_assortativity([(float(vals[a]), float(vals[b])) for a, b in G.edges()], False)
            return float(nx.numeric_assortativity_coefficient(G, "v"))
        if error:
            return _jackknife_assortativity([(vals[a], vals[b]) for a, b in G.edges()], True)
        return float(nx.attribute_assortativity_coefficient(G, "v"))

    def _node_field(f, cmd_name):
        f = field(f, cmd_name)
        if f.kind != NODE:
            raise GuessError(f"{cmd_name} needs a node field")
        return f

    @cmd
    def mixingMatrix(field, show=True, normalized=False):
        """Counts the edges between each pair of values of a node field
        (dept1-dept1, dept1-dept2, ...), returned as {value: {value: count}}. A
        directed edge counts once, in its source's row and its target's column
        (advice up vs. down). An undirected edge counts both ways, so one
        inside a value counts twice on the diagonal and the counts add up to
        twice the edges: the block edge counts e_rs of a block model, as
        networkx's attribute_mixing_matrix and graph-tool count them.

        Arguments:
            field       the node field (e.g. dept)
            show        true prints the counts as a table (with many values,
                        only the 20 most common)
            normalized  true divides by the total, giving Newman's e_rs, the
                        share of edge ends from value r to value s: modularity
                        is the sum over r of e_rr - (sum over s of e_rs)^2

        Example: mixingMatrix(dept, normalized=true)"""
        f = _node_field(field, "mixingMatrix")
        counts = defaultdict(Counter)
        between = defaultdict(list)                   # (a, b) -> the edges counted in that cell
        for e in g()._edges_list():
            a, b = f.get(e._n1), f.get(e._n2)
            if a is None or b is None:
                continue
            counts[a][b] += 1
            between[a, b].append(e)
            if not e._directed:
                counts[b][a] += 1
                if a != b:
                    between[b, a].append(e)
        if normalized:
            total = sum(sum(row.values()) for row in counts.values())
            counts = {a: {b: c / total for b, c in row.items()} for a, row in counts.items()}
        out = {a: dict(row) for a, row in counts.items()}
        if show and out:
            size = Counter({a: sum(row.values()) for a, row in out.items()})
            keys = [k for k, _c in size.most_common(20)]
            keys.sort(key=lambda k: (str(type(k)), k))
            members = defaultdict(list)
            for n in g()._nodes_list():
                members[f.get(n)].append(n)
            fmt = (lambda x: f"{x:.4g}") if normalized else str
            # pointing at a value shows its nodes; at a count, the edges it counts
            session.say_table([f.name] + [str(k) for k in keys],
                              [[(str(a), members[a])] + [(fmt(out.get(a, {}).get(b, 0)), between[a, b]) for b in keys]
                               for a in keys],
                              ann=f"edges between values of {f.name}")
            if len(size) > len(keys):
                print(f"({len(size) - len(keys)} more values not shown)")
        return out

    # ---- directed / social summaries ---------------------------------------
    TRIADS = {
        "003": "empty", "012": "one edge", "102": "one mutual pair", "021D": "out-star",
        "021U": "in-star", "021C": "path", "111D": "mutual + in", "111U": "mutual + out",
        "030T": "transitive", "030C": "cycle", "201": "two mutual pairs", "120D": "mutual + out-star",
        "120U": "mutual + in-star", "120C": "mutual + path", "210": "almost complete", "300": "complete",
    }

    @cmd
    def triadCensus(show=True, method="batagelj", panel=False, side="right", trials=0, null="degree", seed=0, by=None):
        """Counts the 16 kinds of directed triads (Holland and Leinhardt): how
        often three nodes form a cycle, a transitive triple, a star and so on.
        Undirected edges count as mutual. Returns {type: count}, or with trials
        {type: {"count", "random", "sd", "z"}}. In a graph with no directed
        edges only 003, 102 (one edge), 201 (open triad) and 300 (triangle) can
        occur: just those are shown and returned, edges are drawn without
        arrows, and null="degree" swaps undirected edges.

        Arguments:
            show    true prints the types that occur
            method  "batagelj" is Batagelj and Mrvar's algorithm (2001) in
                    numpy: fast on large sparse graphs, slower only when some
                    nodes have very many neighbors; "networkx" counts with
                    networkx's version of the same algorithm (a check)
            panel   true also draws the 16 types in a gallery panel beside the
                    network, each with its count; clicking one selects the
                    nodes in triads of that type (003, 012 and 102 have none to
                    select)
            side    where the panel goes: "right", or "bottom" (in a row under
                    the network)
            trials  0, or how many random graphs to compare each count with
                    (at least 2): z = (count - random mean) / random sd, red in
                    the panel when far commoner than chance, blue when far
                    rarer
            null    the random graphs: "degree" keeps every node's in- and
                    out-degree (arc swaps, as motifCensus), so hubs alone don't
                    make out- and in-stars stand out, but it breaks mutual
                    pairs, so in a graph with many of them every type with one
                    looks common; "man" keeps the numbers of mutual, one-way
                    and empty pairs instead (U|MAN), but not degrees (in
                    an undirected graph: the edge count, G(n, m)); "gnp" ties
                    each pair (each ordered pair if directed) with the
                    density as its chance, G(n, p), so the edge count varies
                    and the spread is wider than U|MAN's
            seed    random seed for the random graphs
            by      a node field (e.g. dept): splits each type by the values
                    of its three nodes, as netUtils' triad_census_attr:
                    returns {"T021D-112": count, ...} with every possible
                    class, the values listed by the nodes' places in the
                    triad (for 021D the sender, then the two receivers);
                    show prints the classes that occur. Not with panel or
                    trials. Time grows with the sum of squared degrees"""
        if by is not None:
            if panel or trials:
                raise GuessError("triadCensus(by=...) doesn't take panel or trials")
            from .cohesion import triad_census_by
            by = _node_field(by, "triadCensus")
            out = triad_census_by(g(), by)
            if show:
                session.say_table(["class", "count"], [[k, v] for k, v in out.items() if v],
                                  ann=f"triad census by {by.name}")
            return out
        method, null = str(method).lower(), str(null).lower()
        if method not in ("batagelj", "networkx"):
            raise GuessError('triadCensus: method should be "batagelj" or "networkx"')
        if null not in ("degree", "man", "gnp"):
            raise GuessError('triadCensus: null should be "degree" (keep degrees), "man" (keep mutual/one-way pair '
                             'counts) or "gnp" (each pair tied with the density as its chance)')
        trials = int(trials)
        if trials < 0 or trials == 1:
            raise GuessError("triadCensus: trials should be 0 (no comparison) or at least 2")
        # undirected: every edge is a mutual pair, so only 4 types can occur
        undirected = not any(e._directed for e in g()._edges_list())
        kinds = UNDIRECTED_TRIADS if undirected else TRIAD_TYPES
        meaning = {**TRIADS, **UNDIRECTED_MEANING} if undirected else TRIADS
        if method == "networkx":
            census, members = dict(_nx().triadic_census(_directed(g()))), {}
        else:
            census, members = triad_census(g(), members=True) if show or panel else (triad_census(g()), {})
        stats = {}
        if trials:
            n, A = _arcs(g())
            rng = np.random.default_rng(seed)
            if null == "man":
                def make():
                    return man_arcs(n, A, rng)
            elif null == "gnp":
                def make():
                    return gnp_arcs(n, A, rng, undirected)
            elif undirected:
                def make():
                    B = rewired_arcs(n, A[A[:, 0] < A[:, 1]], rng, undirected=True)
                    B = np.concatenate([B, B[:, ::-1]])
                    return B[np.argsort(B[:, 0] * n + B[:, 1])]
            else:
                def make():
                    return rewired_arcs(n, A, rng)
            runs = [census_of_arcs(n, make()) for _ in range(trials)]
            for k in kinds:
                vals = np.array([r[k] for r in runs], float)
                mean, sd = float(vals.mean()), float(vals.std())
                stats[k] = {"count": census[k], "random": mean, "sd": sd,
                            "z": (census[k] - mean) / sd if sd > 0 else None}

        def zs(k):
            z = stats[k]["z"] if stats else None
            return "" if z is None else f"{z:+.1f}"
        if show:
            # pointing at a count of a connected type shows its nodes (the one-tie types involve
            # nearly everyone: not linked)
            nodes = g()._nodes_list()
            head = ["type", "count"] + (["random", "z"] if stats else []) + ["meaning"]

            def row(k, v):
                cell = (str(v), [nodes[i] for i in sorted(members[k])]) if members.get(k) else v
                extra = [f"{stats[k]['random']:,.1f}", zs(k)] if stats else []
                return [k, cell] + extra + [meaning[k]]
            session.say_table(head, [row(k, census[k]) for k in kinds if (census[k] or stats) and k != "003"]
                              + [row("003", census["003"])],
                              ann="triad census" + (f" against {trials} random graphs ({ {'degree': 'same degrees', 'man': 'U|MAN', 'gnp': 'G(n, p)'}[null]})" if stats else ""))
        if panel:
            from .clusterview import emit_tiles, z_color
            if method == "networkx":
                members = triad_census(g(), members=True)[1]
            nodes = g()._nodes_list()
            pts = [(0.0, -1.0), (0.87, 0.5), (-0.87, 0.5)]      # v on top, u right, w left
            tiles = []
            for kind in kinds:
                code = int(np.flatnonzero(_TRICODE_TYPE == TRIAD_TYPES.index(kind))[0])   # one Tricode of it
                bits = [(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1)]   # Tricode's bit order
                if stats:
                    color = z_color(stats[kind]["z"]) if stats[kind]["z"] is not None else 0xB0B0B0
                else:
                    color = 0x4E79A7 if census[kind] and kind != "003" else 0xB0B0B0
                c = census[kind]
                short = f"{c:,}" if c < 100_000 else f"{c / 1e6:.1f}M" if c < 1e9 else f"{c:.2g}"
                tip = [f"{c:,} {meaning[kind]}"]
                if stats:
                    st = stats[kind]
                    tip.append(f"random graphs: {st['random']:,.1f} ± {st['sd']:,.1f}"
                               + (f", z {zs(kind)}" if zs(kind) else ", no z (no spread)"))
                tiles.append({"label": kind, "tip": tip,
                              "caption": short + (f"  z {zs(kind)}" if zs(kind) else f"  {meaning[kind]}"),
                              "nodes": [c for x, y in pts for c in (x, y, 1.0, color)],
                              # undirected: each tied pair once, as a plain line
                              "edges": [c for k, (a, b) in enumerate(bits)
                                        if code >> k & 1 and not (undirected and a > b) for c in (a, b)],
                              "directed": not undirected,
                              "ids": [["n", nodes[i]._id] for i in sorted(members.get(kind, ()))]})
            emit_tiles(session, "triads", f"triad census ({len(nodes):,} nodes)", tiles, side=side)
        if undirected:
            census = {k: census[k] for k in kinds}
        return stats or census

    @cmd
    def triadTest(weights=None, show=True):
        """Compares the triad census with its exact expectation under U|MAN
        (Holland and Leinhardt 1975): random graphs with the same numbers of
        mutual, one-way and empty pairs. No simulation: the mean and the
        covariance of the 16 counts come from formulas, so the z-scores are
        exact where triadCensus(trials=, null="man") estimates them. With
        weights, Wasserman and Faust's tau tests a model of which triads should
        be common: tau = (w'T - w'E) / sqrt(w' C w) for counts T, expectation E
        and covariance C; a large positive tau (above 1.65 or so) supports the
        model. Undirected edges count as mutual pairs. Returns {"count",
        "expected", "sd", "z"} (each {type: value}), "covariance" (16 x 16 as
        {type: {type: value}}) and, with weights, "tau".
            triadTest()
            triadTest({"030T": 1, "120U": 1, "120D": 1, "300": 1, "021C": -1, "030C": -1})

        Arguments:
            weights  {type: weight} (other types weigh 0) or 16 numbers in
                     TRIAD_TYPES order (003, 012, 102, 021D, ...)
            show     true prints the table (and tau)"""
        n, A = _arcs(g())
        keys = A[:, 0] * n + A[:, 1]
        mutual = int(np.isin(A[:, 1] * n + A[:, 0], keys).sum())
        E, C = man_moments(n, mutual // 2, len(A) - mutual)
        census = triad_census(g())
        T = np.array([census[k] for k in TRIAD_TYPES], float)
        sd = np.sqrt(np.maximum(np.diag(C), 0))
        z = [(T[i] - E[i]) / sd[i] if sd[i] > 1e-9 else None for i in range(16)]
        out = {"count": dict(zip(TRIAD_TYPES, T.astype(int).tolist())), "expected": dict(zip(TRIAD_TYPES, E.tolist())),
               "sd": dict(zip(TRIAD_TYPES, sd.tolist())), "z": dict(zip(TRIAD_TYPES, z)),
               "covariance": {a: dict(zip(TRIAD_TYPES, C[i].tolist())) for i, a in enumerate(TRIAD_TYPES)}}
        if weights is not None:
            if isinstance(weights, dict):
                bad = [k for k in weights if str(k) not in TRIAD_TYPES]
                if bad:
                    raise GuessError(f"triadTest: no triad type {bad[0]!r} (types: {', '.join(TRIAD_TYPES)})")
                w = np.array([float(weights.get(k, 0)) for k in TRIAD_TYPES])
            else:
                w = np.array([float(x) for x in weights])
                if len(w) != 16:
                    raise GuessError("triadTest: weights should be a {type: weight} dict or 16 numbers")
            var = float(w @ C @ w)
            out["tau"] = float(w @ (T - E)) / math.sqrt(var) if var > 1e-12 else None
        if show:
            kinds = UNDIRECTED_TRIADS if not any(e._directed for e in g()._edges_list()) else TRIAD_TYPES
            session.say_table(["type", "count", "expected", "sd", "z"],
                              [[k, int(T[i]), f"{E[i]:,.2f}", f"{sd[i]:,.2f}", "" if z[i] is None else f"{z[i]:+.2f}"]
                               for i, k in enumerate(TRIAD_TYPES) if k in kinds],
                              ann="triad census against U|MAN (exact)")
            if "tau" in out:
                print("tau " + ("undefined (no variance)" if out["tau"] is None else f"{out['tau']:.3f}"))
        return out

    @cmd
    def triadPositions(name="triadpos"):
        """Burt's (1990) triad position census: for every node, how many of the
        triads it belongs to put it in each of the 36 positions of the 16
        directed triad types (the sender of an out-star, the middle of a
        transitive triple, the node left out of a one-edge triad, ...). Nodes
        with alike counts play alike roles: give the fields to
        hierarchicalClusters, kmeansClusters or concor(fields=). Undirected
        edges count as mutual.
        Stores <name>1 .. <name>36 and returns a table of the positions:
        number, triad type, the node's ties out and in within the triad, the
        total. Each node's counts add up to (n - 1)(n - 2) / 2.

        Arguments:
            name  the start of the 36 field names (default triadpos)"""
        from .outformats import Formatted, to_format
        n, A = _arcs(g())
        code_pos, labels = triad_positions()
        counts = _triad_position_counts(n, A, code_pos)
        nodes, gr = g()._nodes_list(), g()
        for j in range(36):
            f = gr.addNodeField(f"{name}{j + 1}", INT, None)
            for i, x in enumerate(nodes):
                f.set(x, int(counts[i, j]))
        rows = [{"position": j + 1, "triad": t, "out": o, "in": i, "total": int(counts[:, j].sum())}
                for j, (t, o, i) in enumerate(labels)]
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def percolation(order="random", bond=False, trials=10, seed=0, show=True, alpha=None, theory=False, core=None):
        """Gives the size of the largest connected piece for every share of
        nodes present, in one pass (the Newman-Ziff algorithm, Newman,
        Networks, section 15.5): nodes are added back one at a time, in an
        order, and the pieces they join are merged with union-find. Returns
        [(phi, S)]: phi the share of nodes present (occupation probability),
        S the largest piece as a share of all nodes. The graph isn't changed.
        Direction is ignored.

        Arguments:
            order   "random" (failures; averaged over trials random orders),
                    "degree" (the hubs are the last to come back, i.e. the
                    first removed by an attack), a node field (highest removed
                    first), or with bond=true "product": explosive percolation,
                    where of two random candidate edges the one joining the
                    smaller pieces goes in first (Achlioptas et al. 2009), so
                    the giant piece appears late and suddenly
            bond    true occupies edges instead of nodes: phi is then the share
                    of edges present
            trials  how many random orders to average over
            seed    random seed for the orders
            show    true charts the curve
            alpha   with bond=true, makes edges between hubs fail first: an
                    edge joining nodes of degrees k and q stays with a chance
                    proportional to (k q)^-alpha (Hooyberghs et al. 2010,
                    studied on two-mode networks); default: no preference
            theory  true (random order only) adds the curve message passing
                    predicts (Karrer, Newman and Zdeborova 2014), dashed, and
                    prints the critical point two ways: Molloy-Reed
                    <k>/(<k^2>-<k>) and 1/lambda of the non-backtracking matrix
                    (better on real networks)
            core    k measures the k-core instead of the largest piece (k-core
                    percolation, a sudden collapse for k >= 3; not with
                    bond=true); default: the largest piece"""
        from . import attacks
        import random as _random
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if n == 0:
            raise GuessError("the graph has no nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        pairs = [(idx[e._n1], idx[e._n2]) for e in gr._edges_list() if e._n1 is not e._n2]
        nbrs = [[] for _ in range(n)]
        for a, b in pairs:
            nbrs[a].append(b)
            nbrs[b].append(a)
        o = order if isinstance(order, str) else getattr(order, "name", order)
        rnd = _random.Random(seed)

        def find(par, x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x

        def one(sequence):
            par = list(range(n))
            size = [1] * n
            present = [bool(bond)] * n                   # bond: every node is there from the start
            biggest = 1 if bond else 0
            out = [(0.0, (1 / n) if bond else 0.0)]
            total = len(sequence)
            for k, item in enumerate(sequence, 1):
                links = [item] if bond else [(item, j) for j in nbrs[item] if present[j]]
                if not bond:
                    present[item] = True
                    biggest = max(biggest, 1)
                for a, b in links:
                    ra, rb = find(par, a), find(par, b)
                    if ra != rb:
                        if size[ra] < size[rb]:
                            ra, rb = rb, ra
                        par[rb] = ra
                        size[ra] += size[rb]
                        biggest = max(biggest, size[ra])
                out.append((k / total, biggest / n))
            return out

        if bond:
            items = list(pairs)
            if not items:
                raise GuessError("percolation(bond=true) needs edges")
        else:
            items = list(range(n))
        if core is not None and bond:
            raise GuessError("core= works with site percolation (bond=false)")
        adj = [sorted(set(x)) for x in nbrs] if (core is not None or theory) else None

        def kcore(seq):     # seq: occupation order; the k-core share as nodes come back
            share = attacks.kcore_sweep(n, adj, seq[::-1], int(core))
            return [(1 - r / n, s_) for r, s_ in enumerate(share)][::-1]
        if core is not None:
            one = kcore     # noqa: F811 - same shape of curve, the k-core instead of the largest piece
        if o == "product":
            if not bond:
                raise GuessError('order="product" (explosive percolation) needs bond=true')
            runs = [attacks.explosive(n, items, rnd) for _ in range(max(1, int(trials)))]
            m = len(items)
            curve = [(k / m, sum(r[k] for r in runs) / len(runs)) for k in range(m + 1)]
            label = f"product rule ({len(runs)} orders)"
        elif o == "random":
            runs = []
            if alpha is not None and not bond:
                raise GuessError("alpha= works with bond=true")
            for _ in range(max(1, int(trials))):
                seq = items[:]
                if alpha is None:
                    rnd.shuffle(seq)
                else:   # weighted order (Efraimidis-Spirakis keys): the first k edges are a weighted sample
                    w = {p_: (len(nbrs[p_[0]]) * len(nbrs[p_[1]])) ** -float(alpha) for p_ in seq}
                    seq.sort(key=lambda p_: -rnd.random() ** (1 / w[p_]))
                runs.append(one(seq))
            curve = [(runs[0][k][0], sum(r[k][1] for r in runs) / len(runs)) for k in range(len(runs[0]))]
            label = f"random ({len(runs)} orders)" if alpha is None else f"(kq)^-{alpha} ({len(runs)} orders)"
        else:
            if bond:
                raise GuessError('percolation(bond=true) takes order="random"')
            if o == "degree":
                key = [len(nbrs[i]) for i in range(n)]
            else:
                f = gr.node_schema.get(str(o))
                if f is None:
                    raise GuessError(f'order should be "random", "degree" or a node field, not {order!r}')
                key = [(float(f.get(v)) if isinstance(f.get(v), (int, float)) else 0.0) for v in nodes]
            seq = sorted(items, key=lambda i: (key[i], -i))  # lowest first: the highest are removed first
            curve = one(seq)
            label = f"{o} (highest removed first)"
        curve = [(round(p, 6), round(s_, 6)) for p, s_ in curve]
        series = {label: curve}
        if theory:
            if o != "random" or alpha is not None or core is not None:
                raise GuessError("theory=true predicts random, uncorrelated percolation: order=\"random\", no alpha or core")
            series["theory (message passing)"] = [(round(p, 6), round(s_, 6)) for p, s_ in
                                                  attacks.message_passing(n, adj, [j / 40 for j in range(41)], bond)]
            mr, nb = attacks.molloy_reed(adj), attacks.nonbacktracking_threshold(adj)
            print(f"critical point: Molloy-Reed {mr:.3f}" if mr else "critical point: Molloy-Reed none",
                  f"; non-backtracking {nb:.3f}" if nb else "; non-backtracking none", sep="")
        if show:
            session.ns["plotLine"](series, title=f"{'Bond' if bond else 'Site'} percolation" + (f" ({int(core)}-core)" if core is not None else ""),
                                   xlabel="share of edges present" if bond else "share of nodes present",
                                   ylabel=f"{int(core)}-core / n" if core is not None else "largest piece / n",
                                   dashed=["theory (message passing)"] if theory else None)
        return curve

    @cmd
    def reciprocity(method="arc", by=None, name="reciprocated"):
        """The share of directed edges whose reverse edge also exists (1 = every
        tie returned). Undirected edges are left out.

        Arguments:
            method  "arc" counts edges; "dyad" counts pairs instead: mutual
                    pairs / pairs with any tie (a -> b, b -> a is one mutual
                    pair, where by edges it is two returned edges); "node"
                    stores each node's share of its partners with whom ties go
                    both ways in a node field; or sna's grecip measures
                    (undirected edges count as mutual pairs): "dyadic" (pairs
                    tied both ways or not at all / all pairs, sna's default),
                    "dyadic.nonnull" (as "dyad"), "edgewise" (as "arc"),
                    "edgewise.lrr" (log of edgewise / density),
                    "correlation" (of i -> j with j -> i over ordered pairs)
            by      a node field (e.g. dept): returns a dict of the reciprocity
                    inside each group (method "arc" or "dyad")
            name    the node field method="node" writes"""
        if method != "arc" or by is not None:
            from .cohesion import reciprocity_by
            return reciprocity_by(g(), method, by, name)
        nx = _nx()
        G = _directed(g(), only_directed=True)
        if G.number_of_edges() == 0:
            raise GuessError("no directed edges")
        return float(nx.reciprocity(G))

    @cmd
    def dyadCensus(by=None):
        """Counts the pairs of nodes tied both ways (mutual), one way
        (asymmetric) and not at all (null), as sna's dyad.census; an
        undirected edge counts as a mutual pair. Returns {"mutual",
        "asymmetric", "null"}.

        Arguments:
            by  a node field (e.g. dept): counts per pair of its values
                instead, as netUtils' dyad_census_attr: a table with a row
                per pair from <= to, holding asym_ab (one-way ties from ->
                to), asym_ba (to -> from; empty within a group), sym
                (mutual pairs) and null

        Example: dyadCensus(by=dept)"""
        from .cohesion import dyad_census, dyad_census_by
        if by is not None:
            from .outformats import Formatted, to_format
            return Formatted(dyad_census_by(g(), _node_field(by, "dyadCensus")), to_format(session, "table"))
        m, a, n = dyad_census(g())
        return {"mutual": m, "asymmetric": a, "null": n}

    @cmd
    def transitivity(directed=False, measure=None, error=False):
        """The share of connected triples that close into triangles (global
        clustering coefficient; direction ignored).

        Arguments:
            directed  true gives the share of two-step paths i -> j -> k (i and
                      k different) with a direct i -> k as well; undirected
                      edges count both ways (cyclicity() is the share closed
                      by k -> i)
            measure   one of sna's gtrans measures over ordered triples
                      (undirected edges both ways): "weak" (as directed=true),
                      "weakcensus" (the count of closed two-step paths),
                      "strong" / "strongcensus" (share / count of triples where
                      i -> j -> k holds exactly when i -> k does), "rank" (two-
                      step paths whose i -> k weight is at least the smaller of
                      the two), "correlation" (Dekker's: of the weights W
                      with W squared, off the diagonal)
            error     true returns (value, standard error), the error by a
                      jackknife over nodes, as graph-tool's global_clustering
                      gives it (direction ignored)

        Example: transitivity(error=true)"""
        if error:
            if directed or measure is not None:
                raise GuessError("transitivity: error= is for the undirected measure")
            H = igr.simple_undirected(g())
            t = np.zeros(H.vcount())
            np.add.at(t, np.array(H.list_triangles(), np.int64).ravel(), 1)
            k = np.array(H.degree(), float)
            pairs = k * (k - 1) / 2
            if not pairs.sum():
                raise GuessError("no connected triples")
            c = t.sum() / pairs.sum()
            # graph-tool's jackknife: drop each node's own triangles and triples
            with np.errstate(divide="ignore", invalid="ignore"):
                left = (t.sum() - t) / (pairs.sum() - pairs)
            return float(c), float(np.sqrt(np.nansum((c - left) ** 2)))
        if measure is not None:
            from .snaextra import adjacency, gtrans
            return gtrans(adjacency(g(), weighted=True)[1], str(measure))
        if directed:
            from .cohesion import two_paths
            total, trans, _c = two_paths(g())
            if not total:
                raise GuessError("no two-step paths")
            return trans / total
        if igr.module():
            t = igr.simple_undirected(g()).transitivity_undirected()
            return 0.0 if math.isnan(t) else t       # networkx: 0 without triangles
        nx = _nx()
        return float(nx.transitivity(_undirected(g())))

    @cmd
    def blockModelClusters(count=4, show=True, name="blockmodel_class"):
        """Groups the nodes into positions of structurally equivalent nodes: nodes tied to the same others (in the same
        directions), whether or not they're tied to each other, which is a
        role (teacher, broker, follower), not a community. Profiles are
        compared by correlation and merged by average-linkage clustering.
        Stores each node's position in a node field (0 = largest) and returns
        the positions, with the image matrix (the density of ties from each
        position to each other; a dense diagonal means cohesive positions,
        dense off-diagonals mean roles that serve each other) in .image. Try
        colorize(blockmodel_class), then collapseBy(blockmodel_class) for the
        reduced graph. Fine up to a couple of thousand nodes.

        Arguments:
            count  how many positions
            show   true prints the image matrix
            name   the node field for each node's position"""
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        count = int(count)
        if n < 2 or not 1 <= count <= n:
            raise GuessError(f"blockModelClusters needs 1 <= count <= the number of nodes ({n})")
        idx = {x._id: i for i, x in enumerate(nodes)}
        A = np.zeros((n, n))
        for e in gr._edges_list():
            a, b = idx[e._n1._id], idx[e._n2._id]
            if a == b:
                continue
            A[a, b] = 1
            if not e._directed:
                A[b, a] = 1
        # each node's profile: its row and its column (out- and in-ties). For
        # a pair i, j the entries about i and j themselves are left out (they
        # can't match: i isn't tied to itself); exact up to 400 nodes, then the
        # whole-profile correlation, which is close on larger graphs
        P = np.hstack([A, A.T])
        if n <= 400:
            C = np.empty((n, n))
            for i in range(n):
                for j in range(i, n):
                    m = np.ones(2 * n, bool)
                    m[[i, j, n + i, n + j]] = False
                    x, y = P[i, m], P[j, m]
                    sx, sy = x.std(), y.std()
                    if sx == 0 or sy == 0:
                        c = 1.0 if np.array_equal(x, y) else 0.0
                    else:
                        c = float(np.mean((x - x.mean()) * (y - y.mean())) / (sx * sy))
                    C[i, j] = C[j, i] = c
        else:
            with np.errstate(invalid="ignore", divide="ignore"):
                C = np.nan_to_num(np.corrcoef(P))
        # average-linkage agglomeration down to k clusters
        D = 1 - C
        np.fill_diagonal(D, np.inf)
        size = np.ones(n)
        members = {i: [i] for i in range(n)}
        for _ in range(n - count):
            a, b = np.unravel_index(np.argmin(D), D.shape)
            a, b = min(a, b), max(a, b)
            merged = (size[a] * D[a] + size[b] * D[b]) / (size[a] + size[b])
            D[a, :] = merged
            D[:, a] = merged
            D[a, a] = np.inf
            D[b, :] = np.inf
            D[:, b] = np.inf
            size[a] += size[b]
            members[a] += members.pop(b)
        clusters = members
        groups = sorted(clusters.values(), key=lambda c: (-len(c), min(c)))
        f = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True          # group ids, not quantities
        pos = np.empty(n, int)
        for p, members in enumerate(groups):
            for i in members:
                f.set(nodes[i], p)
                pos[i] = p
        image = np.zeros((count, count))
        for p in range(count):
            for q in range(count):
                rows, cols = pos == p, pos == q
                block = A[np.ix_(rows, cols)]
                cells = rows.sum() * cols.sum() - (rows.sum() if p == q else 0)
                image[p, q] = block.sum() / cells if cells else 0.0
        if show:
            block_edges = defaultdict(list)
            idx = {x: i for i, x in enumerate(nodes)}
            for e in gr._edges_list():
                i, j = idx.get(e._n1), idx.get(e._n2)
                if i is not None and j is not None:
                    block_edges[pos[i], pos[j]].append(e)
                    if not e._directed and pos[i] != pos[j]:
                        block_edges[pos[j], pos[i]].append(e)
            print("tie density from each position (row) to each other (column)")
            session.say_table(["position", "size"] + [str(q) for q in range(count)],
                              [[(str(p), [nodes[i] for i in groups[p]]), len(groups[p])]
                               + [(f"{image[p, q]:.2f}", block_edges[p, q]) for q in range(count)]
                               for p in range(count)], ann="image matrix")
        out = GSet([GSet([nodes[i] for i in sorted(grp, key=lambda i: nodes[i]._id)], f"position {p}")
                    for p, grp in enumerate(groups)], f"{count} positions")
        object.__setattr__(out, "image", [[round(float(image[p, q]), 4) for q in range(count)]
                                          for p in range(count)])
        return out

    @cmd
    def compareClusters(field1, field2=None, method="nmi", map=True):  # noqa: A002 - map is the user's word
        """Says how well two partitions of the nodes agree, over the nodes that
        have both values, or compares every pair in a list of them, as a table.
        Two fields work for edge fields too.

        Arguments:
            field1  a field (e.g. louvain_class), or a list of fields to compare
                    every pair of
            field2  the field to compare field1 with (leave out when field1 is
                    a list)
            method  how to score agreement:
                      "nmi"    normalized mutual information (0..1); rises with
                               the number of groups even by chance
                      "ami"    adjusted mutual information: NMI corrected for
                               chance (0 = chance, 1 = identical; Vinh et al.
                               2009), better when groups are small or many
                      "ari"    adjusted Rand (0 = chance, 1 = identical);
                               "rand" unadjusted
                      "vi"     variation of information (0 = identical; a true
                               distance, Meila 2007); "nvi" divided by log(n),
                               so 0..1
                      "zrand"  z-Rand (Traud et al. 2011): standard deviations
                               above chance of the pairs grouped together in
                               both; best for a partition against node
                               attributes, or very different partitions
                      "overlap"  the share of nodes in the same group once
                               the groups are paired up to agree the most
                               (graph-tool's partition_overlap; 0..1)
                    and for overlapping communities (bigclam_classes,
                    cpm_classes, ...; a partition field works too): "onmi"
                    (overlapping NMI, McDaid et al. 2011) or "omega" (the omega
                    index, an adjusted Rand for overlaps)
            map     with a list of 3 or more, true plots a map where results
                    that agree sit close together (classical MDS of the
                    distances; not with "zrand")

        Example: compareClusters(louvain_class, dept)"""
        from .clustercompare import classical_mds, cover_matrix, omega, onmi
        m = str(method).lower()
        if m not in PARTITION_METHODS + ("onmi", "omega"):
            raise GuessError("method should be " + ", ".join(repr(x) for x in PARTITION_METHODS + ("onmi", "omega")))

        def pair(f1, f2):
            if m in ("onmi", "omega"):
                if NODE not in (f1.kind, f2.kind) or f1.kind != f2.kind:
                    raise GuessError(f"method {m!r} compares node fields")
                nodes = g()._nodes_list()
                X, Y = cover_matrix(g(), f1, nodes), cover_matrix(g(), f2, nodes)
                return onmi(X, Y) if m == "onmi" else omega(X, Y)
            if f1.kind != f2.kind:
                raise GuessError("both fields should be node fields (or both edge fields)")
            elems = g()._nodes_list() if f1.kind == NODE else g()._edges_list()
            pairs = [(f1.get(x), f2.get(x)) for x in elems]
            pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
            if not pairs:
                raise GuessError("no element has both values")
            a, b = zip(*pairs)
            return float(compare_partitions(a, b, m))

        if field2 is not None:
            return pair(field(field1, "compareClusters"), field(field2, "compareClusters"))
        if not isinstance(field1, (list, tuple, GSet)) or len(field1) < 2:
            raise GuessError("compareClusters needs two fields, or a list of them: "
                             "compareClusters([louvain_class, infomap_class, sbm_class])")
        fs = [field(f, "compareClusters") for f in field1]
        k = len(fs)
        V = np.ones((k, k)) if m not in ("vi", "nvi") else np.zeros((k, k))
        for i in range(k):
            for j in range(i + 1, k):
                V[i, j] = V[j, i] = pair(fs[i], fs[j])
            if m == "zrand":
                V[i, i] = float("nan")
        if map and k >= 3 and m != "zrand":
            # distances: VI is one already; the similarities (1 = identical) become 1 - s
            P = classical_mds(V if m in ("vi", "nvi") else 1 - V)
            session.ns["plotScatter"]({f.name: [(round(float(x), 4), round(float(y), 4))] for f, (x, y) in zip(fs, P)},
                                      title=f"Community results by {m}", xlabel="map 1", ylabel="map 2")
        from .outformats import Formatted, to_format
        rows = [{"": f.name, **{h.name: (None if math.isnan(V[i, j]) else round(float(V[i, j]), 4))
                                for j, h in enumerate(fs)}} for i, f in enumerate(fs)]
        return Formatted(rows, to_format(session, "table"))

