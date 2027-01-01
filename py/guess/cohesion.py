"""UCINET-style cohesive subgroups, directed structure, positions, transforms
and change over time.

    nCliques(n), nClans(n)          groups within n steps of each other (Alba 1973; Mokken 1979)
    kPlexes(k)                      groups where each misses at most k-1 others (Seidman & Foster 1978)
    lambdaSets(k)                   groups no cut of fewer than k edges separates (Borgatti, Everett & Shirey 1990)
    simmelianTies(), localBridges() ties inside a reciprocated triad (Krackhardt 1999); Granovetter's local bridges
    cyclicity(), krackhardt()       2-paths that close back; Krackhardt's (1994) dimensions of hierarchy
    concor(), rege()                CONCOR (Breiger, Boorman & Arabie 1975); REGE (White & Reitz 1983)
    hierarchicalClusters()          single / complete / average linkage of any similarity, for showDendrogram
    lineGraph(), transitiveClosure()   new graphs (networkx)
    slidingWindow(time, width), tieChange(a, b)   ties in moving windows; ties formed, dissolved, kept

Also: transitivity(directed=true), reciprocity(method="dyad"|"node", by=field)
and showMatrix(order="dendrogram").

networkx (BSD) supplies k_edge_components, local_bridges, line_graph,
transitive_closure and find_cliques; the rest is written from the papers.
"""
import math

import numpy as np

from . import igr
from .model import BOOL, DOUBLE, EDGE, INT, GSet, GuessError, Node, note

MAX_STEPS = 500000          # k-plex search budget


# ---- shared helpers ------------------------------------------------------------

def _adj(gr):
    """Undirected neighbor sets (self-loops dropped)."""
    adj = {n: set() for n in gr._nodes_list()}
    for e in gr._edges_list():
        if e._n1 is not e._n2:
            adj[e._n1].add(e._n2)
            adj[e._n2].add(e._n1)
    return adj


def _out(gr):
    """Directed successor sets: undirected edges count both ways."""
    out = {n: set() for n in gr._nodes_list()}
    for e in gr._edges_list():
        if e._n1 is not e._n2:
            out[e._n1].add(e._n2)
            if not e._directed:
                out[e._n2].add(e._n1)
    return out


def _sorted(c):
    return sorted(c, key=lambda n: n._id)


def _groups(found, limit, what, smallest):
    found = [_sorted(c) for c in found]
    found.sort(key=lambda c: (-len(c), c[0]._id))
    more = len(found) > int(limit)
    found = found[:int(limit)]
    note = f"{len(found)} {what} of {int(smallest)}+ nodes" + (" (limit reached)" if more else "")
    return GSet((GSet(c, f"{what[:-2] if what.endswith('xes') else what[:-1]} {i} ({len(c)})") for i, c in enumerate(found)), note)


def _matrix(gr, nodes, weight=None, edges=None):
    """Arc counts: X[i, j] = number of edges from i to j (undirected both ways); with weight
    (an edge field name), the sum of their values. edges: only these."""
    idx = {n: i for i, n in enumerate(nodes)}
    X = np.zeros((len(nodes), len(nodes)))
    for e in gr._edges_list() if edges is None else edges:
        a, b = idx.get(e._n1), idx.get(e._n2)
        if a is not None and b is not None and a != b:
            x = igr._weight(e, weight) if weight else 1
            X[a, b] += x
            if not e._directed:
                X[b, a] += x
    return X


def field_table(gr, fields, what):
    """(nodes with a number in every field, their values as rows, the fields)."""
    from .model import NODE, Field, as_field
    fs = [as_field(gr, f, what, (NODE,)) for f in ([fields] if isinstance(fields, (str, Field)) else list(fields))]
    if not fs:
        raise GuessError(f"{what} needs at least one numeric node field")
    nodes, rows = [], []
    for v in gr._nodes_list():
        x = [f.get(v) for f in fs]
        if all(isinstance(a, (int, float)) and not isinstance(a, bool) and math.isfinite(a) for a in x):
            nodes.append(v)
            rows.append(x)
    if len(nodes) < 2:
        raise GuessError(f"{what}: fewer than two nodes have a number in every one of {', '.join(f.name for f in fs)}")
    return nodes, np.array(rows, float), fs


def euclidean(X):
    """Euclidean distances between the rows of X."""
    sq = (X ** 2).sum(1)
    return np.sqrt(np.maximum(sq[:, None] + sq[None, :] - 2 * X @ X.T, 0))


def structural_distance(gr, nodes, relation=None, weight=None):
    """Euclidean distances between the nodes' tie profiles over every relation (the values
    of the edge field relation; one relation without it), each relation's matrix
    standardized over all its n x n cells first, with incoming ties as columns too when the
    relation has directed edges (sna's sedist with stacked, standardized relations)."""
    from .model import EDGE, as_field
    edges = gr._edges_list()
    if relation is None:
        groups = {None: edges}
    else:
        rf = as_field(gr, relation, "structuralDistance's relation=", (EDGE,))
        groups = {}
        for e in edges:
            if rf.get(e) is not None:
                groups.setdefault(rf.get(e), []).append(e)
    wname = igr.weight_name(gr, weight, "structuralDistance")
    cols = []
    for es in groups.values():
        X = _matrix(gr, nodes, wname, es)
        sd = X.std(ddof=1)
        X = (X - X.mean()) / sd if sd > 0 else X * 0
        cols.append(X)
        if any(e._directed for e in es):
            cols.append(X.T)
    return euclidean(np.hstack(cols)) if cols else np.zeros((len(nodes), len(nodes)))


def _corr(P):
    with np.errstate(invalid="ignore", divide="ignore"):
        C = np.nan_to_num(np.corrcoef(P)) if len(P) > 1 else np.ones((1, 1))
    return np.atleast_2d(C)


def profile_correlation(X):
    """Structural equivalence: correlation of each node's row and column."""
    return _corr(np.hstack([X, X.T]))


def rege_matrix(X, iterations=3):
    """REGE (White & Reitz 1983, as given in Wasserman & Faust 1994, 12.4): every
    tie of i (to or from k) is matched with j's best tie (to or from m), weighted
    by the k-m score of the last round; score = matched / maximal tie values,
    both ways round. Starts from all ones."""
    n = len(X)
    M = np.ones((n, n))
    nb = [np.flatnonzero(X[i] + X[:, i]) for i in range(n)]
    for _ in range(int(iterations)):
        new = np.ones((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                num = den = 0.0
                for a, b in ((i, j), (j, i)):
                    ks = nb[a]
                    if not len(ks):
                        continue
                    o, t = X[a, ks], X[ks, a]
                    match = np.minimum.outer(o, X[b]) + np.minimum.outer(t, X[:, b])
                    most = np.maximum.outer(o, X[b]) + np.maximum.outer(t, X[:, b])
                    val = M[ks] * match
                    best = val.max(1)
                    num += best.sum()
                    den += np.where(val >= best[:, None] - 1e-12, most, np.inf).min(1).sum()
                new[i, j] = new[j, i] = num / den if den else 1.0
        M = new
    return M


AGGLOMERATE_EXACT = 1000   # up to here the closest pair is found afresh each merge (n^3); past it the chain


def _lance_williams(D, a, b, size, method):
    if method == "single":
        return np.minimum(D[a], D[b])
    if method == "complete":
        return np.maximum(D[a], D[b])
    if method == "ward":
        return ((size[a] + size) * D[a] + (size[b] + size) * D[b] - size * D[a, b]) / (size[a] + size[b] + size)
    return (size[a] * D[a] + size[b] * D[b]) / (size[a] + size[b])


def _nn_chain(D, method):
    """The same clustering by the nearest-neighbor chain (Murtagh 1983; n^2 time, valid for
    these four linkages): follow nearest neighbors until two are each other's, merge them, go
    on from the rest of the chain. Merges come out of height order, so they are sorted and
    renumbered (union-find on the leaves) into the usual convention. Ties may pair up
    differently from the exact scan."""
    n = len(D)
    size = np.ones(n)
    raw = []                                  # (height, leaf in a, leaf in b): slots keep their first leaf
    chain = []
    alive = np.ones(n, bool)
    while len(raw) < n - 1:
        if not chain:
            chain.append(int(np.flatnonzero(alive)[0]))
        a = chain[-1]
        row = D[a]
        b = int(np.argmin(row))
        if len(chain) > 1 and row[chain[-2]] <= row[b]:
            b = chain[-2]                     # ties go back down the chain, so it can't cycle
        if not np.isfinite(row[b]):
            break
        if len(chain) > 1 and b == chain[-2]:
            chain.pop(); chain.pop()
            h = float(row[b])
            raw.append((math.sqrt(h) if method == "ward" else h, min(a, b), max(a, b)))
            keep, dead = min(a, b), max(a, b)
            new = _lance_williams(D, keep, dead, size, method)
            D[keep, :] = D[:, keep] = new
            D[dead, :] = D[:, dead] = np.inf
            D[keep, keep] = np.inf
            size[keep] += size[dead]
            alive[dead] = False
        else:
            chain.append(b)
    raw.sort(key=lambda x: x[0])
    parent = list(range(n))
    label = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    merges, heights = [], []
    for step, (h, x, y) in enumerate(raw):
        rx, ry = find(x), find(y)
        merges.append((min(label[rx], label[ry]), max(label[rx], label[ry])))
        heights.append(h)
        parent[ry] = rx
        label[rx] = n + step
    return merges, heights


def agglomerate(S, method="average"):
    """Agglomerative clustering of a similarity matrix (Lance-Williams updates on
    max(S) - S): merges in igraph's/scipy's convention and their heights."""
    n = len(S)
    D = S.max() - S
    D = (D + D.T) / 2
    if method == "ward":                       # Lance-Williams on squared distances (R's ward.D2)
        D = D ** 2
    np.fill_diagonal(D, np.inf)
    if n > AGGLOMERATE_EXACT:
        return _nn_chain(D, method)
    ids, size = list(range(n)), np.ones(n)
    merges, heights = [], []
    for step in range(n - 1):
        a, b = sorted(np.unravel_index(np.argmin(D), D.shape))
        if not np.isfinite(D[a, b]):
            break
        merges.append((ids[a], ids[b]))
        heights.append(float(math.sqrt(D[a, b]) if method == "ward" else D[a, b]))
        if method == "single":
            new = np.minimum(D[a], D[b])
        elif method == "complete":
            new = np.maximum(D[a], D[b])
        elif method == "ward":
            new = ((size[a] + size) * D[a] + (size[b] + size) * D[b] - size * D[a, b]) / (size[a] + size[b] + size)
        else:
            new = (size[a] * D[a] + size[b] * D[b]) / (size[a] + size[b])
        D[a, :] = D[:, a] = new
        D[b, :] = D[:, b] = np.inf
        D[a, a] = np.inf
        ids[a], size[a] = n + step, size[a] + size[b]
    return merges, heights


def leaf_order(n, merges):
    """Leaves 0..n-1 left to right as a dendrogram draws them."""
    kids = {n + i: m for i, m in enumerate(merges)}
    parented = {c for m in merges for c in m}
    out = []
    for r in [c for c in list(range(n)) + list(kids) if c not in parented]:
        stack = [r]
        while stack:
            x = stack.pop()
            if x < n:
                out.append(x)
            else:
                stack += [kids[x][1], kids[x][0]]
    return out


def two_paths(gr):
    """(2-paths i -> j -> k with i != k, closed by i -> k, closed back by k -> i)."""
    out = _out(gr)
    inn = {n: set() for n in out}
    for a, bs in out.items():
        for b in bs:
            inn[b].add(a)
    total = trans = cyc = 0
    for j in out:
        for i in inn[j]:
            for k in out[j]:
                if k is not i:
                    total += 1
                    trans += k in out[i]
                    cyc += i in out[k]
    return total, trans, cyc


GRECIP = ("dyadic", "dyadic.nonnull", "edgewise", "edgewise.lrr", "correlation")


def _arc_set(gr):
    arcs = set()
    for e in gr._edges_list():
        if e._n1 is not e._n2:
            arcs.add((e._n1, e._n2))
            if not e._directed:
                arcs.add((e._n2, e._n1))
    return arcs


def dyad_census(gr):
    """(mutual, asymmetric, null) pairs of distinct nodes; an undirected edge is mutual."""
    arcs = _arc_set(gr)
    mutual = sum((b, a) in arcs for a, b in arcs) // 2
    asym = len(arcs) - 2 * mutual
    n = len(gr._nodes)
    return mutual, asym, n * (n - 1) // 2 - mutual - asym


def _value_groups(gr, f):
    """(values in order, node -> group index, group sizes); nodes without a value are an error."""
    nodes = gr._nodes_list()
    if any(f.get(v) is None for v in nodes):
        raise GuessError(f"every node needs a value of {f.name} for a census by it")
    vals = sorted({f.get(v) for v in nodes}, key=lambda x: (str(type(x)), x))
    pos = {x: i for i, x in enumerate(vals)}
    grp = {v: pos[f.get(v)] for v in nodes}
    return vals, grp, [sum(1 for v in nodes if grp[v] == i) for i in range(len(vals))]


def dyad_census_by(gr, f):
    """netUtils' dyad_census_attr: per pair of groups a <= b, the a -> b and b -> a one-way
    pairs, mutual pairs and empty pairs (rows of dicts; asym_ba is None within a group)."""
    vals, grp, ns = _value_groups(gr, f)
    arcs = _arc_set(gr)
    k = len(vals)
    asym, mut = np.zeros((k, k), int), np.zeros((k, k), int)
    for a, b in arcs:
        if (b, a) in arcs:
            if a._id < b._id:
                x, y = sorted((grp[a], grp[b]))
                mut[x, y] += 1
        else:
            asym[grp[a], grp[b]] += 1
    rows = []
    for x in range(k):
        for y in range(x, k):
            total = ns[x] * (ns[x] - 1) // 2 if x == y else ns[x] * ns[y]
            ba = None if x == y else int(asym[y, x])
            rows.append({"from": vals[x], "to": vals[y], "asym_ab": int(asym[x, y]), "asym_ba": ba,
                         "sym": int(mut[x, y]), "null": int(total - asym[x, y] - (ba or 0) - mut[x, y])})
    return rows


# where each node of a triad type stands, in netUtils' label order: (mutual, out-only, in-only) ties
_ROLE_ORDER = {
    "003": ["000"], "012": ["000", "010", "001"], "102": ["000", "100"], "021D": ["020", "001"],
    "021U": ["002", "010"], "021C": ["011", "010", "001"], "111D": ["010", "101", "100"],
    "111U": ["001", "110", "100"], "030T": ["002", "020", "011"], "030C": ["011"],
    "201": ["100", "200"], "120D": ["020", "101"], "120U": ["002", "110"],
    "120C": ["011", "110", "101"], "210": ["110", "200", "101"], "300": ["200"]}
_PAIRS = [(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1)]      # Tricode's bit order


def _triad_class(A, cols):
    """(type, colour label) of the triad with arc set A over positions 0..2 coloured cols (ints)."""
    from .structure import TRIAD_TYPES, _TRICODE_TYPE
    t = TRIAD_TYPES[_TRICODE_TYPE[sum(1 << k for k, p in enumerate(_PAIRS) if p in A)]]
    role = []
    for v in range(3):
        o = [u for u in range(3) if u != v]
        role.append(f"{sum((v, u) in A and (u, v) in A for u in o)}{sum((v, u) in A and (u, v) not in A for u in o)}"
                    f"{sum((u, v) in A and (v, u) not in A for u in o)}")
    order = sorted(range(3), key=lambda v: (_ROLE_ORDER[t].index(role[v]), cols[v]))
    lab = [cols[v] for v in order]
    if t == "030C" and len(set(cols)) == 3:      # a cycle of three colours: read it the way it turns
        lo = min(range(3), key=lambda v: cols[v])
        nxt = next(u for u in range(3) if (lo, u) in A)
        if cols[nxt] != sorted(cols)[1]:
            lab.reverse()
    return t, tuple(lab)


def triad_census_by(gr, f):
    """netUtils' triad_census_attr: the 16 triad types split by the groups of their three
    nodes, {"T<type>-<groups>": count} with every possible class (zeros too). Connected
    triads are found from tied pairs (each from its first tied pair); one tie plus a third
    node is counted per tied pair; empty triads are what is left per colour multiset."""
    from math import comb
    from itertools import product
    from collections import Counter
    from .structure import TRIAD_TYPES
    vals, grp, ns = _value_groups(gr, f)
    k = len(vals)
    arcs = _arc_set(gr)
    nb = {v: set() for v in gr._nodes_list()}
    for a, b in arcs:
        nb[a].add(b)
        nb[b].add(a)
    rank = {v: i for i, v in enumerate(gr._nodes_list())}
    count = Counter()
    sub = lambda X, ps: {(ps.index(a), ps.index(b)) for a, b in X}      # noqa: E731
    for u in nb:
        for v in nb[u]:
            if rank[u] > rank[v]:
                continue
            pair = {(a, b) for a, b in ((u, v), (v, u)) if (a, b) in arcs}
            seen = Counter()
            for w in (nb[u] | nb[v]) - {u, v}:
                seen[grp[w]] += 1
                tied = sorted(tuple(sorted((rank[x], rank[y]))) for x, y in ((u, v), (u, w), (v, w))
                              if y in nb[x])
                if tied[0] != (rank[u], rank[v]):
                    continue                              # counted from its first tied pair
                ps = [u, v, w]
                A = sub({(a, b) for a in ps for b in ps if (a, b) in arcs}, ps)
                count[_triad_class(A, [grp[x] for x in ps])] += 1
            A = sub(pair, [u, v, None])
            for c in range(k):                           # u, v and a node tied to neither
                rest = ns[c] - seen[c] - (grp[u] == c) - (grp[v] == c)
                if rest:
                    count[_triad_class(A, [grp[u], grp[v], c])] += rest
    rep = {}                                            # one arc set per type, to list every class
    for code in range(64):
        A = {p for kk, p in enumerate(_PAIRS) if code >> kk & 1}
        rep.setdefault(_triad_class(A, [0, 0, 0])[0], A)
    names = [str(int(x)) if isinstance(x, float) and x.is_integer() else str(x) for x in vals]
    sep = "" if all(len(x) == 1 for x in names) else "."
    out = {}
    for t in TRIAD_TYPES:
        for lab in sorted({_triad_class(rep[t], list(cs))[1] for cs in product(range(k), repeat=3)}):
            n_ = count[t, lab]
            if t == "003":                               # what is left of this colour mix
                m = Counter(lab)
                n_ = math.prod(comb(ns[c], x) for c, x in m.items()) - sum(
                    c_ for (t2, l2), c_ in count.items() if sorted(l2) == sorted(lab))
            out[f"T{t}-" + sep.join(names[c] for c in lab)] = int(n_)
    return out


def grecip(gr, method):
    """sna's grecip measures (Butts, sna docs): dyadic (M + N) / all pairs, dyadic.nonnull
    M / (M + A), edgewise 2M / (2M + A), edgewise.lrr log(edgewise / density), correlation
    of y_ij with y_ji over ordered pairs."""
    return grecip_counts(*dyad_census(gr), method)


def grecip_counts(m, a, nul, method):
    """grecip from the dyad census (mutual, asymmetric, null)."""
    pairs = m + a + nul
    if not pairs:
        raise GuessError("reciprocity needs at least two nodes")
    if method == "dyadic":
        return (m + nul) / pairs
    if not m + a:
        raise GuessError("no edges")
    if method == "dyadic.nonnull":
        return m / (m + a)
    edgewise = 2 * m / (2 * m + a)
    if method == "edgewise":
        return edgewise
    if method == "edgewise.lrr":
        return math.log(edgewise / ((2 * m + a) / (2 * pairs))) if m else float("-inf")
    # correlation over the 2 * pairs ordered pairs: (1, 1) twice per mutual, (1, 0) and (0, 1) per asymmetric
    p = (2 * m + a) / (2 * pairs)
    var = p * (1 - p)
    return (2 * m / (2 * pairs) - p * p) / var if var else float("nan")


def reciprocity_by(gr, method, by, name):
    """reciprocity(method=, by=): see structure.reciprocity."""
    if method in GRECIP and by is None:
        return grecip(gr, method)
    if method not in ("arc", "dyad", "node"):
        raise GuessError('method should be "arc", "dyad", "node", or one of sna\'s: ' + ", ".join(map(repr, GRECIP))
                         + " (these take no by=)")
    arcs = {(e._n1, e._n2) for e in gr._edges_list() if e._directed and e._n1 is not e._n2}
    if not arcs:
        raise GuessError("no directed edges")

    def score(arcs):
        mutual = sum((b, a) in arcs for a, b in arcs) // 2
        pairs = len(arcs) - mutual
        if not arcs:
            return None
        return 2 * mutual / len(arcs) if method == "arc" else mutual / pairs

    if method == "node":
        if by is not None:
            raise GuessError('by= takes method "arc" or "dyad"')
        partners = {}
        for a, b in arcs:
            partners.setdefault(a, set()).add(b)
            partners.setdefault(b, set()).add(a)
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for n in gr._nodes_list():
            p = partners.get(n)
            f.set(n, sum((n, m) in arcs and (m, n) in arcs for m in p) / len(p) if p else None)
        return f
    if by is None:
        return score(arcs)
    f = gr.node_schema.get(str(getattr(by, "name", by)))
    if f is None:
        raise GuessError("by= needs a node field, e.g. reciprocity(by=dept)")
    out = {}
    for v in f.distinct:
        inside = {(a, b) for a, b in arcs if f.get(a) == v and f.get(b) == v}
        if inside:
            out[v] = score(inside)
    return out


# ---- commands ------------------------------------------------------------------


def local_bridge_spans(G):
    """{(a, b): span} for each edge of networkx graph G whose ends share no
    neighbor: the length of the shortest other path between them, -1 when
    there is none (as networkx's local_bridges, which searches whole
    components). Bridges need no search; for the rest a two-sided BFS stops
    at the level where the sides meet."""
    import networkx as nx
    nb = {v: set(G[v]) - {v} for v in G}
    cut = {frozenset(e) for e in nx.bridges(G)}
    out = {}
    for a, b in G.edges():
        if a == b or nb[a] & nb[b]:
            continue
        if frozenset((a, b)) in cut:
            out[a, b] = -1
            continue
        da, db, fa, fb, best = {a: 0}, {b: 0}, [a], [b], None
        while fa and fb and best is None:
            if len(fa) > len(fb):                          # grow the smaller side by a level
                fa, fb, da, db = fb, fa, db, da
            nxt = []
            for u in fa:
                for w in nb[u]:
                    if w in da or (u == a and w == b) or (u == b and w == a):
                        continue
                    da[w] = da[u] + 1
                    if w in db:
                        best = da[w] + db[w] if best is None else min(best, da[w] + db[w])
                    nxt.append(w)
            fa = nxt
        out[a, b] = -1 if best is None else best
    return out

def install(session):
    from .algorithms import store_partition, _nx
    from .structure import _directed, _undirected

    def g():
        return session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def _n_cliques(n, smallest, limit, clans):
        nx = _nx()
        n = int(n)
        if n < 1:
            raise GuessError("n is at least 1 (1 gives ordinary cliques)")
        G = _undirected(g())
        if len(G) > 3000:
            raise GuessError(f"{'nClans' if clans else 'nCliques'} compares every pair of nodes; "
                             f"{len(G)} is too many (3000 at most)")
        nodes = list(G)
        D = igr.distance_matrix(G, nodes=nodes)
        P = nx.Graph()
        P.add_nodes_from(nodes)
        ii, jj = np.nonzero(np.triu((D <= n) & (D > 0), 1))
        P.add_edges_from((nodes[i], nodes[j]) for i, j in zip(ii.tolist(), jj.tolist()))
        found = igr.maximal_cliques(P, int(smallest))
        if clans:          # an n-clan: an n-clique whose own subgraph has diameter n or less
            if igr.module() is not None:
                _ig, H, order, _p, _w = igr._from_nx(G)
                at = {v: i for i, v in enumerate(order)}

                def tight(c):
                    sub = H.induced_subgraph([at[v] for v in c])
                    return sub.is_connected() and sub.diameter() <= n
            else:
                def tight(c):
                    return nx.is_connected(G.subgraph(c)) and nx.diameter(G.subgraph(c)) <= n
            found = [c for c in found if tight(c)]
        return _groups(found, limit, f"{n}-{'clans' if clans else 'cliques'}", smallest)

    @cmd
    def nCliques(n=2, smallest=3, limit=1000):
        """Find the n-cliques (Alba 1973): the largest groups whose members are
        all within n steps of each other, counting paths through nodes outside
        the group too. Returned largest first. A path a-b-c-d has the
        2-cliques {a,b,c} and {b,c,d}. Direction is ignored. nClans(n) keeps
        only those that are close on their own.

        Arguments:
            n         the most steps apart members may be (1 gives ordinary
                      cliques)
            smallest  leave out groups with fewer members than this
            limit     the most groups to return"""
        return _n_cliques(n, smallest, limit, False)

    @cmd
    def nClans(n=2, smallest=3, limit=1000):
        """Find the n-clans (Mokken 1979): n-cliques whose members are still
        within n steps of each other using only paths inside the group, so the
        group doesn't lean on outsiders to be close. Returned largest first.
        Direction is ignored.

        Arguments:
            n         the most steps apart members may be
            smallest  leave out groups with fewer members than this
            limit     the most groups to return"""
        return _n_cliques(n, smallest, limit, True)

    @cmd
    def kPlexes(k=2, smallest=None, limit=1000):
        """Find the k-plexes (Seidman and Foster 1978): the largest groups in
        which every member is tied to all but at most k-1 of the others, so
        one or two missing ties don't break a group up. Returned largest
        first. Direction is ignored. The search grows quickly with k and with
        dense graphs: raise smallest if it says it stopped early.

        Arguments:
            k         each member may miss ties to at most k-1 others (k=1:
                      cliques)
            smallest  the least group size kept (default: 2k-1 and at least
                      3, so every pair in a group is at most two steps apart)
            limit     the most groups to return

        Example: kPlexes(2, smallest=4)"""
        nx = _nx()
        k = int(k)
        if k < 1:
            raise GuessError("k is at least 1")
        smallest = max(3, 2 * k - 1) if smallest is None else int(smallest)
        if smallest <= k:
            raise GuessError(f"smallest should be more than k ({k}): any {k} nodes form a {k}-plex")
        adj = _adj(g())
        core = set(nx.k_core(nx.Graph([(a, b) for a, bs in adj.items() for b in bs]), smallest - k)) \
            if any(adj.values()) else set()
        adj = {v: adj[v] & core for v in core}       # a member needs smallest - k ties inside
        order = {v: i for i, v in enumerate(_sorted(core))}
        found, steps = [], [0]

        def grow(P, C, X, din):
            # din: each member's ties inside P, kept as P grows (a check is then two set operations)
            steps[0] += 1
            if steps[0] > MAX_STEPS:
                return
            if not C:
                if not X and len(P) >= smallest:
                    found.append(P)
                return
            if len(P) + len(C) < smallest:
                return
            for i, v in enumerate(C):
                P2 = P | {v}
                din2 = {w: d + (w in adj[v]) for w, d in din.items()}
                din2[v] = len(adj[v] & P)
                need = len(P2) + 1 - k               # ties into P2 that a newcomer and every member need
                # u fits if it has `need` ties into P2 and is tied to every member that can't lose another
                tight = [w for w, d in din2.items() if d < need]
                if tight:
                    near = set.intersection(*(adj[w] for w in tight))     # tied to all of them
                    C2 = [u for u in C[i + 1:] if u in near and len(adj[u] & P2) >= need]
                    X2 = [u for u in X if u in near and len(adj[u] & P2) >= need]
                else:
                    C2 = [u for u in C[i + 1:] if len(adj[u] & P2) >= need]
                    X2 = [u for u in X if len(adj[u] & P2) >= need]
                grow(P2, C2, X2, din2)
                X = X + [v]

        for v in _sorted(core):
            near = set(adj[v]).union(*(adj[u] for u in adj[v])) - {v}   # a k-plex this big has diameter <= 2
            grow({v}, [u for u in _sorted(near) if order[u] > order[v]],
                 [u for u in _sorted(near) if order[u] < order[v]], {v: 0})
        out = _groups(found, limit, f"{k}-plexes", smallest)
        if steps[0] > MAX_STEPS:
            print("stopped early (search too large): raise smallest= or lower k")
        return out

    @cmd
    def lambdaSets(k=2, name="lambda_class"):
        """Find the lambda sets (Borgatti, Everett and Shirey 1990): groups of
        nodes that no cut of fewer than k edges (anywhere in the graph) can
        separate, so ties between members are hard to break even if the group
        has few ties inside. Returns the sets, largest first. Direction is
        ignored and parallel edges count once. Uses networkx's
        k_edge_components.

        Arguments:
            k     the level: the fewest edges a cut needs to separate members
            name  the node field that gets each node's set (-1 for none)"""
        nx = _nx()
        if int(k) < 1:
            raise GuessError("k is at least 1")
        G = _undirected(g())
        groups = [c for c in nx.k_edge_components(G, int(k)) if len(c) > 1]
        return store_partition(g(), groups, name, f"lambda set (k={int(k)})")

    @cmd
    def simmelianTies(name="simmelian"):
        """Mark the Simmelian ties (Krackhardt 1999): ties that are returned
        both ways and whose two ends also share a third person with whom both
        have returned ties, i.e. ties inside a reciprocated triangle, which
        are held to be the strongest and most stable. Undirected edges count
        as returned. Returns those edges.

        Arguments:
            name  the edge field set true on Simmelian ties

        Example: simmelianTies().color = red"""
        gr = g()
        out = _out(gr)
        mutual = {v: {u for u in out[v] if v in out[u]} for v in out}
        f = gr.edge_schema.get(str(name)) or gr.addEdgeField(str(name), BOOL, False)
        hit = []
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            yes = a is not b and b in mutual[a] and bool(mutual[a] & mutual[b])
            f.set(e, yes)
            if yes:
                hit.append(e)
        return GSet(_sorted(hit), "Simmelian ties")

    @cmd
    def localBridges(k=3, name="bridge_span"):
        """Return the local bridges (Granovetter 1973): ties whose two ends
        have no other path between them shorter than k steps, the weak ties
        that carry news between circles (bridges(), which have no other path
        at all, are among them). Direction is ignored.

        Arguments:
            k     the least span a tie needs to count as a local bridge
            name  the edge field that gets every edge's span: the length of
                  the shortest other path between its ends (2 when the ends
                  share a neighbor, 1 for a parallel edge, -1 when there is
                  none)"""
        gr = g()
        G = _undirected(gr)
        span = {frozenset(e): s for e, s in local_bridge_spans(G).items()}
        f = gr.edge_schema.get(str(name)) or gr.addEdgeField(str(name), INT, 2)
        out = []
        for e in gr._edges_list():
            key = frozenset((e._n1, e._n2))
            if e._n1 is e._n2 or G.edges[e._n1, e._n2]["count"] > 1:
                f.set(e, 1 if e._n1 is not e._n2 else 0)
                continue
            s = span.get(key, 2)
            f.set(e, s)
            if s == -1 or s >= int(k):
                out.append(e)
        return GSet(_sorted(out), f"local bridges (span {int(k)}+)")

    @cmd
    def cyclicity():
        """cyclicity(): the share of two-step paths i -> j -> k (i and k
        different) that lead back, k -> i: high when ties go round in cycles,
        0 in a pure hierarchy. Undirected edges count both ways. Compare
        transitivity(directed=true), the share closed forwards by i -> k."""
        total, _t, cyc = two_paths(g())
        if not total:
            raise GuessError("no two-step paths")
        return cyc / total

    @cmd
    def krackhardt():
        """krackhardt() scores how close the directed graph is to a pure
        hierarchy (an out-tree, edges pointing from boss to subordinate) on
        Krackhardt's (1994) four dimensions, each 1 for an out-tree:
          connectedness  share of pairs joined at all (direction ignored)
          hierarchy      1 - share of pairs reaching each other both ways
                         among pairs where one reaches the other
          efficiency     1 - ties beyond the n - 1 needed to stay
                         connected, out of the most there could be
          lubness        share of pairs with a least upper bound: a common
                         boss that every other common boss reaches
        Undirected edges count both ways. Returns a dict (None where a score
        has nothing to measure). Up to 2000 nodes."""
        nx = _nx()
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if n < 2:
            raise GuessError("krackhardt needs at least two nodes")
        if n > 2000:
            raise GuessError(f"krackhardt checks every pair of nodes; {n} is too many (2000 at most)")
        G = _directed(gr)
        idx = {v: i for i, v in enumerate(nodes)}
        R = np.eye(n, dtype=bool)                    # R[a, b]: a reaches b (itself included)
        ig = igr.module()
        if ig is not None:
            H = ig.Graph(n=n, edges=[(idx[a], idx[b]) for a, b in G.edges()], directed=True)
            for lo in range(0, n, 512):
                R[lo:lo + 512] = np.isfinite(np.array(H.distances(source=range(lo, min(n, lo + 512)), mode="out"), float))
        else:
            for v in nodes:
                R[idx[v], [idx[u] for u in nx.descendants(G, v)]] = True
        comps = [sorted(idx[v] for v in c) for c in nx.weakly_connected_components(G)]
        joined = sum(len(c) * (len(c) - 1) // 2 for c in comps)
        iu = np.triu_indices(n, 1)
        either = (R | R.T)[iu].sum()
        both = (R & R.T)[iu].sum()
        U = G.to_undirected()
        most = sum((len(c) - 1) * (len(c) - 2) / 2 for c in comps)
        extra = sum(U.subgraph([nodes[i] for i in c]).number_of_edges() - (len(c) - 1) for c in comps)
        # u is a least upper bound of i, j exactly when u's own bosses are all the
        # common bosses of i and j (they always include them), so compare counts
        ac = R.sum(0)
        nolub = 0
        for c in comps:
            for x, i in enumerate(c[:-1]):
                js = c[x + 1:]
                Cm = R[:, [i]] & R[:, js]
                lub = (Cm & (ac[:, None] == Cm.sum(0)[None, :])).any(0)
                nolub += int((~lub).sum())
        res = {"connectedness": joined / (n * (n - 1) / 2),
               "hierarchy": float(1 - both / either) if either else None,
               "efficiency": 1 - extra / most if most else None,
               "lubness": 1 - nolub / most if most else None}
        for k, v in res.items():
            print(f"{k:>14}: {'-' if v is None else f'{v:.3f}'}")
        return res

    @cmd
    def concor(splits=1, iterations=50, name="concor_class", fields=None):
        """Split the nodes into positions by CONCOR (Breiger, Boorman and
        Arabie 1975): correlate the nodes' tie profiles (whom each sends to
        and receives from), then correlate the correlations again and again
        until every entry is +1 or -1, which splits the nodes in two. Returns
        the positions; showMatrix(order=concor_class) shows the blocks. Nodes
        with identical profiles always end up together.

        Arguments:
            splits      how many times to split: 1 gives 2 positions, 2 splits
                        each half again (4 positions), and so on
            iterations  the most rounds of correlating per split
            name        the node field that gets each node's position (0 =
                        largest)
            fields      node fields to correlate instead of the tie profiles
                        (a node-by-feature table, such as triadPositions()'s
                        counts); nodes without a number in each are left out"""
        gr = g()
        if fields is not None:
            nodes, P, _f = field_table(gr, fields, "concor")
        else:
            nodes = gr._nodes_list()
            if len(nodes) < 2:
                raise GuessError("concor needs at least two nodes")
            X = _matrix(gr, nodes)
            P = np.hstack([X, X.T])

        def split(ix):
            if len(ix) < 2:
                return [ix]
            C = _corr(P[ix])
            for _ in range(int(iterations)):
                C2 = _corr(C)
                if np.abs(C2 - C).max() < 1e-10:
                    break
                C = C2
            ref = next((r for r in range(len(ix)) if np.abs(C[r]).sum() > 0), 0)
            side = C[ref] >= 0
            if side.all() or not side.any():
                return [ix]
            return [[i for i, s in zip(ix, side) if s], [i for i, s in zip(ix, side) if not s]]

        blocks = [list(range(len(nodes)))]
        for _ in range(int(splits)):
            blocks = [b for blk in blocks for b in split(blk)]
        return store_partition(gr, [[nodes[i] for i in b] for b in blocks], name, "position")

    @cmd
    def factions(count=4, restarts=10, seed=0, name="faction"):
        """Split the nodes into a given number of groups that are as close as
        possible to the ideal of factions, every group fully tied inside and
        no ties between groups, as UCINET's FACTIONS does. The fit is the
        correlation between the ties and that ideal pattern over all pairs of
        nodes (1 = perfect factions); a tabu search moves one node at a time
        to the group that raises it most, and the best of several random
        starts is kept. Prints the fit and the errors (missing ties inside
        groups plus ties between them). Ties count as present or absent;
        on a directed graph each direction is its own pair. Returns the
        groups; showMatrix(order=faction) shows the blocks.

        Arguments:
            count     how many groups
            restarts  how many random starts (the best is kept)
            seed      random seed, for repeatable results
            name      the node field that gets each node's group (0 = largest)"""
        gr = g()
        nodes = gr._nodes_list()
        n, k = len(nodes), int(count)
        if not 2 <= k <= n:
            raise GuessError(f"factions: count is from 2 to the number of nodes ({n}), not {count!r}")
        A = (_matrix(gr, nodes) > 0).astype(float)
        np.fill_diagonal(A, 0)
        directed = any(e.directed for e in gr._edges_list())
        if not directed:
            A = np.maximum(A, A.T)
        S = A + A.T if directed else A             # ties between a node and each other node, both ways
        f = 2 if directed else 1                   # pairs per pair of nodes
        N = f * n * (n - 1) / 2                    # pairs
        T = A.sum() if directed else A.sum() / 2   # ties

        def fit(W, P):
            den = T * (N - T) * P * (N - P)
            return (N * W - T * P) / math.sqrt(den) if den > 0 else -1.0

        rng = np.random.default_rng(int(seed))
        best = None
        for _ in range(max(1, int(restarts))):
            part = rng.permutation(np.arange(n) % k)                  # every group starts nonempty
            H = np.zeros((n, k))
            H[np.arange(n), part] = 1
            C = S @ H                                                  # C[v, h]: ties between v and group h
            size = H.sum(0)
            W = (C * H).sum() / 2                                      # ties inside groups
            P = f * (size * (size - 1) / 2).sum()                      # pairs inside groups
            cur = fit(W, P)
            here = (cur, part.copy())
            tabu = np.zeros(n, int)
            tenure = max(2, min(7, n // 4))
            stale, it = 0, 0
            while stale < 2 * n and it < 50 * n:
                it += 1
                own = C[np.arange(n), part]
                dW = C - own[:, None]                                  # move v to h: ties gained minus lost
                dP = f * (size[None, :] - (size[part] - 1)[:, None])
                cand = np.full((n, k), -np.inf)
                ok = (tabu <= it) & (size[part] > 1)                   # no group left empty
                for h in range(k):
                    m = ok & (part != h)
                    if m.any():
                        Wn, Pn = W + dW[m, h], P + dP[m, h]
                        den = T * (N - T) * Pn * (N - Pn)
                        cand[m, h] = np.where(den > 0, (N * Wn - T * Pn) / np.sqrt(np.where(den > 0, den, 1)), -1.0)
                if not np.isfinite(cand).any():
                    break
                v, h = np.unravel_index(np.argmax(cand), cand.shape)
                old = part[v]
                W += dW[v, h]
                P += dP[v, h]
                C[:, h] += S[:, v]
                C[:, old] -= S[:, v]
                size[h] += 1
                size[old] -= 1
                part[v] = h
                tabu[v] = it + tenure                                  # it can't move straight back
                cur = cand[v, h]
                if cur > here[0] + 1e-12:
                    here, stale = (cur, part.copy()), 0
                else:
                    stale += 1
            if best is None or here[0] > best[0]:
                best = here
        r, part = best
        same = part[:, None] == part[None, :]
        np.fill_diagonal(same, False)
        if directed:
            inside, between = int(((1 - A) * same).sum()), int((A * ~same).sum())
        else:
            up = np.triu(np.ones((n, n), bool), 1)
            inside, between = int(((1 - A) * same * up).sum()), int((A * ~same * up).sum())
        print(f"factions: {k} groups, fit {r:.3f} (correlation with the ideal), {inside + between} errors: "
              f"{inside} missing ties inside groups, {between} ties between groups")
        return store_partition(gr, [[nodes[i] for i in np.nonzero(part == c)[0]] for c in range(k)], name, "faction")

    @cmd
    def crowds(seed=0, name="crowd"):
        """Find dense peer groups the way Moody's CROWDS does (Moody 2001,
        "Peer influence groups: identifying dense clusters in large
        networks"), without being told how many. First every node gets random
        positions that are averaged with its neighbours' a few times
        (recursive neighbourhood means), so tightly tied nodes end up close
        together, and nearby nodes form starting groups. Then nodes move to a
        neighbouring group, and groups merge, whenever that raises the
        modularity, until nothing does. Directions and weights are ignored.
        Prints the number of groups and the modularity. Returns the groups.

        Arguments:
            seed  random seed, for repeatable results
            name  the node field that gets each node's group (0 = largest)"""
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        A = (_matrix(gr, nodes) > 0).astype(float)
        np.fill_diagonal(A, 0)
        A = np.maximum(A, A.T)
        deg = A.sum(1)
        m = deg.sum() / 2
        if m == 0:
            raise GuessError("crowds needs ties")
        rng = np.random.default_rng(int(seed))
        # recursive neighbourhood means: each node's value becomes the mean of its own and its neighbours'
        X = rng.random((n, 10))
        M = (A + np.eye(n)) / (deg + 1)[:, None]
        for _ in range(5):
            X = M @ X
        X = (X - X.mean(0)) / (X.std(0) + 1e-12)
        # starting groups: k-means on those positions, small ones (merging joins them; nothing splits them)
        k = max(2, min(n, n // 3, int(round(3 * math.sqrt(n)))))
        cent = X[rng.choice(n, k, replace=False)]
        for _ in range(30):
            lab = ((X[:, None, :] - cent[None]) ** 2).sum(2).argmin(1)
            cent = np.array([X[lab == c].mean(0) if (lab == c).any() else cent[c] for c in range(k)])
        part = lab.copy()

        def climb(part):
            # node moves and group merges that raise modularity, until none does
            while True:
                moved = False
                tot = np.bincount(part, weights=deg, minlength=part.max() + 1).astype(float)
                for v in rng.permutation(n):
                    nb = np.nonzero(A[v])[0]
                    if not len(nb):
                        continue
                    links = np.bincount(part[nb], minlength=len(tot)).astype(float)
                    c = part[v]
                    tot[c] -= deg[v]
                    gain = links - tot * deg[v] / (2 * m)          # joining each group (up to a constant)
                    cands = np.unique(part[nb])
                    to = cands[np.argmax(gain[cands])]
                    if gain[to] > gain[c] + 1e-12:
                        part[v], moved = to, True
                        c = to
                    tot[c] += deg[v]
                while True:                                         # merge the best pair while that helps
                    ids = np.unique(part)
                    H = (part[:, None] == ids[None, :]).astype(float)
                    L = H.T @ A @ H                                 # L[a, b]: ties between groups a and b
                    d = H.T @ deg
                    G = L / m - np.outer(d, d) / (2 * m * m)        # gain of merging a and b
                    np.fill_diagonal(G, -np.inf)
                    a, b = np.unravel_index(np.argmax(G), G.shape)
                    if G[a, b] <= 1e-12:
                        break
                    part[part == ids[b]] = ids[a]
                    moved = True
                if not moved:
                    return part

        part = climb(part)
        _, part = np.unique(part, return_inverse=True)
        H = (part[:, None] == np.arange(part.max() + 1)[None, :]).astype(float)
        q = float(np.trace(H.T @ A @ H) / (2 * m) - ((H.T @ deg) ** 2).sum() / (4 * m * m))
        note(f"crowds: {part.max() + 1} groups, modularity {q:.3f}")
        return store_partition(gr, [[nodes[i] for i in np.nonzero(part == c)[0]] for c in range(part.max() + 1)],
                               name, "crowd")

    @cmd
    def rege(node=None, iterations=3, name="rege_score"):
        """Score how regularly equivalent each pair of nodes is (REGE, White
        and Reitz 1983): two nodes are alike when they have ties of the same
        kinds (in, out, of the same value) to nodes that are themselves
        alike, e.g. two managers with different staff. Parallel edges add to
        a tie's value, undirected edges count both ways.
        hierarchicalClusters("rege") groups the nodes by it. Up to 300 nodes.

        Arguments:
            node        a node to compare with: rege(v1) stores each node's
                        score with v1 in a field and returns the nodes most
                        like v1. Default: return the matrix of scores (0..1)
                        in the order of g.nodes
            iterations  rounds of refinement from all pairs alike (3 is usual)
            name        the node field that gets the scores when node is given
                        (default rege_score)"""
        gr = g()
        nodes = gr._nodes_list()
        if len(nodes) > 300:
            raise GuessError(f"rege compares every pair of ties; {len(nodes)} nodes is too many (300 at most)")
        M = rege_matrix(_matrix(gr, nodes), iterations)
        if node is None:
            return [[round(float(v), 4) for v in row] for row in M]
        me = node if isinstance(node, Node) else gr._nodes.get(str(node))
        if me not in nodes:
            raise GuessError(f"no node {node!r}")
        i = nodes.index(me)
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for j, x in enumerate(nodes):
            f.set(x, float(M[i, j]))
        ranked = sorted((x for x in nodes if x is not me), key=lambda x: (-M[i, nodes.index(x)], x._id))
        return GSet(ranked[:10], f"most regularly equivalent to {me._name}")

    @cmd
    def hierarchicalClusters(similarity="structural", linkage="average", count=4, name="hclust_class", weight=None):
        """Group nodes by agglomerative clustering: start with each node alone
        and keep merging the two most similar groups. Returns the groups;
        showDendrogram() then draws the tree and showMatrix(order="dendrogram")
        the matrix in its leaf order.

        Arguments:
            similarity  "structural" (correlation of tie profiles), "rege"
                        (regular equivalence, as rege()), "hops" (fewer steps
                        apart is more similar), any square matrix of
                        similarities in the order of g.nodes (for distances,
                        pass their negatives), a node matrix of distances
                        (structuralDistance(), distances()), or a list of
                        numeric node fields: Euclidean distances between the
                        nodes' values (nodes without a number in each are
                        left out, in group -1)
            linkage     "average" (mean similarity between the groups),
                        "single" (most similar pair: long chains),
                        "complete" (least similar pair: tight groups) or
                        "ward" (the merge that adds least to the spread
                        within groups; for Euclidean distances, R's ward.D2)
            count       how many groups to cut the tree into
            name        the node field that gets each node's group (0 =
                        largest)
            weight      for "structural": an edge field of tie values, so
                        profiles compare values, not just ties

        Example: hierarchicalClusters("rege", "complete", 3)"""
        from .communication import NodeMatrix
        gr = g()
        nodes = gr._nodes_list()
        if isinstance(similarity, (list, tuple)) and similarity and not isinstance(similarity[0], (list, tuple)):
            nodes, X, _f = field_table(gr, similarity, "hierarchicalClusters")
            similarity = -euclidean(X)
        elif isinstance(similarity, NodeMatrix):
            at = [similarity._index.get(v) for v in nodes]
            if None in at:
                raise GuessError("hierarchicalClusters: the matrix doesn't cover every node of the graph")
            D = similarity.values[np.ix_(at, at)].copy()
            D[~np.isfinite(D)] = (D[np.isfinite(D)].max() if np.isfinite(D).any() else 0) + 1
            similarity = -D
        n = len(nodes)
        if linkage not in ("average", "single", "complete", "ward"):
            raise GuessError('linkage should be "average", "single", "complete" or "ward"')
        if n < 2:
            raise GuessError("hierarchicalClusters needs at least two nodes")
        if n > 5000:
            raise GuessError(f"hierarchicalClusters holds every pair; {n} nodes is too many (5000 at most)")
        if isinstance(similarity, str):
            if similarity == "structural":
                S = profile_correlation(_matrix(gr, nodes, igr.weight_name(gr, weight, "hierarchicalClusters")))
            elif similarity == "rege":
                if n > 300:
                    raise GuessError("rege handles up to 300 nodes")
                S = rege_matrix(_matrix(gr, nodes))
            elif similarity == "hops":
                D = igr.distance_matrix(_undirected(gr), nodes=nodes)
                D[~np.isfinite(D)] = (D[np.isfinite(D)].max() if np.isfinite(D).any() else 0) + 1
                S = -D
            else:
                raise GuessError('similarity should be "structural", "rege", "hops" or a matrix')
        else:
            S = np.asarray(similarity, float)
            if S.shape != (n, n):
                raise GuessError(f"the similarity matrix should be {n} x {n}, one row and column per node")
        merges, heights = agglomerate(S, linkage)
        session.last_dendrogram = {"nodes": list(nodes), "merges": merges, "heights": heights,
                                   "title": f"{linkage} linkage ({similarity if isinstance(similarity, str) else 'matrix'})"}
        count = max(1, min(int(count), n))
        parent = list(range(2 * n))

        def root(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for i, (a, b) in enumerate(merges[:n - count]):
            parent[a] = parent[b] = n + i
        groups = {}
        for i in range(n):
            groups.setdefault(root(i), []).append(nodes[i])
        return store_partition(gr, list(groups.values()), name, "cluster")

    def distance_data(data, what):
        """(nodes, distances between them) from node fields (Euclidean) or a node matrix."""
        from .communication import NodeMatrix
        if isinstance(data, NodeMatrix):
            live = set(g()._nodes_list())
            nodes = [v for v in data.nodes if v in live]
            at = [data._index[v] for v in nodes]
            return nodes, data.values[np.ix_(at, at)]
        nodes, X, _f = field_table(g(), data, what)
        return nodes, euclidean(X)

    @cmd
    def structuralDistance(relation=None, weight=None):
        """How differently two nodes are tied to everyone else, over one or
        several relations (structural equivalence as a distance, sna's
        sedist): each relation's tie matrix is standardized (minus its mean,
        over its standard deviation, across all cells), the nodes' rows (ties
        sent) and, for a relation with directed edges, columns (ties received)
        are laid side by side, and the distance is Euclidean. 0 means the same
        ties to the same people. Returns a node matrix: give it to
        hierarchicalClusters, mds(matrix=) or clusterQuality.
            D = structuralDistance(relation=kind, weight=weight)
            hierarchicalClusters(D, "complete", 4)

        Arguments:
            relation  an edge field whose values are the relations (friend,
                      task, ...); default: all edges are one relation
            weight    an edge field of tie values; default: each tie 1"""
        from .communication import NodeMatrix
        gr = g()
        nodes = gr._nodes_list()
        if len(nodes) > 3000:
            raise GuessError(f"structuralDistance compares every pair; {len(nodes)} nodes is too many (3000 at most)")
        return NodeMatrix(session, nodes, structural_distance(gr, nodes, relation, weight),
                          "structural distances")

    @cmd
    def clusterQuality(field, data):
        """How well a partition separates the nodes in some data, to choose
        the number of groups: the mean silhouette (for each node, how much
        nearer it is to its own group than to the next nearest, -1 to 1;
        Rousseeuw 1987; a node alone in its group scores 0) and the
        Calinski-Harabasz index (spread between groups over spread within,
        each per degree of freedom; higher is better). Both read the distances
        between nodes, so they suit Euclidean data. Nodes with no group (-1)
        are left out. Returns {"silhouette", "calinskiHarabasz", "groups"}.
            for k in range(2, 7):
                hierarchicalClusters([ca1, ca2], "ward", k)
                print(k, clusterQuality(hclust_class, [ca1, ca2]))

        Arguments:
            field  the node field holding each node's group
            data   numeric node fields (Euclidean distances between their
                   values) or a node matrix of distances (structuralDistance())"""
        from .model import NODE, as_field
        f = as_field(g(), field, "clusterQuality", (NODE,))
        nodes, D = distance_data(data, "clusterQuality")
        keep = [i for i, v in enumerate(nodes) if f.get(v) not in (None, -1)]
        D = D[np.ix_(keep, keep)]
        lab = [f.get(nodes[i]) for i in keep]
        keys = sorted(set(lab), key=lambda x: (str(type(x)), x))
        L = np.array([keys.index(x) for x in lab])
        n, k = len(L), len(keys)
        if k < 2 or k >= n:
            raise GuessError(f"clusterQuality needs between 2 and {n - 1} groups (there are {k})")
        H = np.zeros((n, k))
        H[np.arange(n), L] = 1
        size = H.sum(0)
        mean_to = (D @ H) / size                  # mean distance from each node to each group
        own = size[L]
        a = np.where(own > 1, mean_to[np.arange(n), L] * own / np.maximum(own - 1, 1), 0)   # leave the node out
        other = mean_to.copy()
        other[np.arange(n), L] = np.inf
        b = other.min(1)
        sil = np.where((own > 1) & (np.maximum(a, b) > 0), (b - a) / np.maximum(np.maximum(a, b), 1e-300), 0)
        D2 = D ** 2
        total = D2.sum() / 2 / n
        within = sum(D2[np.ix_(L == c, L == c)].sum() / 2 / size[c] for c in range(k))
        ch = ((total - within) / (k - 1)) / (within / (n - k)) if within > 0 else None
        return {"silhouette": float(sil.mean()), "calinskiHarabasz": None if ch is None else float(ch), "groups": k}

    @cmd
    def lineGraph(name=None):
        """Open the line graph in a new tab: a node for each edge, linked when
        the two edges share an end (in a directed graph, when one edge ends
        where the other starts). Edge fields become node fields and each node
        sits midway along its edge, so betweenness() there ranks the edges.
        Parallel edges merge. use() goes back. Uses networkx's line_graph.

        Arguments:
            name  the new tab's name (default: "line graph")"""
        nx = _nx()
        from .ai import _VISUAL
        gr = g()
        if not gr._edges_list():
            raise GuessError("the graph has no edges")
        directed = any(e._directed for e in gr._edges_list())
        G = _directed(gr) if directed else _undirected(gr)
        keep = [k for k in gr.edge_schema if k not in _VISUAL and k not in ("name", "node1", "node2", "directed")]
        L = nx.line_graph(G)
        sep = "->" if directed else "-"

        def label(ab):
            return f"{ab[0]._name}{sep}{ab[1]._name}"
        H = nx.DiGraph() if directed else nx.Graph()
        for a, b in L.nodes():
            d = G.edges[a, b]
            e = d["edges"][0] if "edges" in d else d["edge"]
            attrs = {k: e._vals.get(k) for k in keep if e._vals.get(k) is not None}
            H.add_node(label((a, b)), x=(a.x + b.x) / 2, y=(a.y + b.y) / 2, **attrs)
        H.add_edges_from((label(p), label(q)) for p, q in L.edges())
        session.ns["fromNetworkX"](H, str(name) if name else "line graph")

    @cmd
    def transitiveClosure(name=None):
        """Open a copy of the graph in a new tab with an edge added from every
        node to every node it can reach (in an undirected graph, between every
        pair in the same piece), marked implied = true; the original edges
        stay. use(name) goes back (the message names the original). Uses
        networkx's transitive_closure.

        Arguments:
            name  the new tab's name (default: "closure")"""
        nx = _nx()
        gr = g()
        directed = any(e._directed for e in gr._edges_list())
        G = _directed(gr) if directed else _undirected(gr)
        new = [(a._name, b._name) for a, b in nx.transitive_closure(G, reflexive=False).edges()
               if a is not b and not G.has_edge(a, b)]
        session.ns["subgraph"](gr._nodes_list(), str(name) if name else "closure")
        g2 = g()
        f = g2.addEdgeField("implied", BOOL, False)
        for a, b in new:
            f.set(g2.addEdge(g2._nodes[a], g2._nodes[b], directed), True)
        session.scene()
        print(f"{len(new)} edges added")

    # ---- over time -------------------------------------------------------------
    def _timing(time, cmdname):
        """(edge -> list of (lo, hi) or None for always, dates?)."""
        from .snaptime import _field, _reader
        gr = g()
        edges = gr._edges_list()
        if time is None:
            if not gr.ranges:
                raise GuessError(f"{cmdname} needs an edge field of times, e.g. {cmdname}(year, ...), "
                                 "or ranges (addRange)")
            return {e: gr.ranges.get(e) for e in edges}, False
        f = _field(gr, time, cmdname)
        if f.kind != EDGE:
            raise GuessError(f"{cmdname} needs an edge field of times ({f.name} is a node field)")
        read, dates = _reader(f, edges)
        out = {}
        for e in edges:
            t = read(f.get(e))
            out[e] = [(t, t)] if t is not None else []
        return out, dates

    def _in(iv, lo, hi):
        return True if iv is None else any(a < hi and b >= lo for a, b in iv)

    def _key(e):
        a, b = e._n1._name, e._n2._name
        return (a, b) if e._directed or a <= b else (b, a)

    @cmd
    def slidingWindow(time=None, width=1, start=None, step=None, name=None):
        """Look at the ties in a window of time. With start, open a new graph
        (all the nodes, same places) of the ties in the window: slidingWindow(year,
        5, start=1990) keeps ties with 1990 <= year < 1995, and parallel ties
        merge into one edge whose weight is the sum of theirs (their number,
        unweighted). With no start, slide the window from the first time to
        the last and return each window's edges as a set.

        Arguments:
            time   an edge field of times (numbers or dates). Default: the
                   existence ranges (addRange): a tie is in a window it
                   overlaps
            width  the window's length: a number, or for dates days or a
                   duration such as "2w", "3mo", "1y"
            start  where the one window starts (default: slide over all times)
            step   how far apart the sliding windows start (default: width)
            name   the new graph's name when start is given (default:
                   "window <start>")

        Example:
            w = slidingWindow(year, 5)
            showOnly(w[2])"""
        from .timeline import duration, fmt_time, shift, to_time
        gr = g()
        when, dates = _timing(time, "slidingWindow")
        w = duration(width) if dates else float(width)
        if w <= 0:
            raise GuessError("width should be more than 0")

        def end(s):
            return shift(s, width) if dates else s + w

        def label(t):
            return fmt_time(t, bool(t % 86400)) if dates else f"{t:g}"
        if start is not None:
            s = to_time(start) if dates and isinstance(start, str) else float(start)
            picked = [e for e in gr._edges_list() if _in(when[e], s, end(s))]
            agg = {}
            for e in picked:
                k = _key(e)
                if k not in agg:
                    agg[k] = [e._directed, 0.0]
                wt = e._vals.get("weight")
                agg[k][1] += 1.0 if wt is None else float(wt)
            session.ns["subgraph"](gr._nodes_list(), str(name) if name else f"window {label(s)}")
            g2 = g()
            g2.remove(list(g2._edges_list()))
            if "weight" not in g2.edge_schema:
                g2.addEdgeField("weight", DOUBLE, 1.0)
            for (a, b), (d, wt) in agg.items():
                g2.addEdge(g2._nodes[a], g2._nodes[b], d).weight = wt
            session.scene()
            print(f"{len(agg)} ties from {len(picked)} edges in {label(s)} .. {label(end(s))}")
            return
        times = [t for iv in when.values() if iv for p in iv for t in p if math.isfinite(t)]
        if not times:
            raise GuessError("no times to slide over")
        lo, hi = min(times), max(times)
        dt = w if step is None else (duration(step) if dates else float(step))
        if dt <= 0 or (hi - lo) / dt > 500:
            raise GuessError("step should be more than 0 and give at most 500 windows")
        out, s = [], lo
        while s <= hi:
            out.append(GSet(_sorted(e for e, iv in when.items() if _in(iv, s, end(s))),
                            f"window {label(s)} .. {label(end(s))}"))
            s = shift(lo, width if step is None else step, len(out)) if dates else s + dt
        return GSet(out, f"{len(out)} windows")

    @cmd
    def tieChange(before, after, time=None, width=None):
        """Compare the ties at two moments and return {"formed": ...,
        "dissolved": ..., "kept": ...}, each a set of edges (a tie is a pair
        of nodes, ordered for directed edges). Dissolved edges may be from a
        saved state and no longer in the graph.

        Arguments:
            before  the first moment: a saved state's name (when both moments
                    are states and time is not given) or a time
            after   the second moment, as before
            time    an edge field of times: takes the ties up to each time.
                    Default: what exists at each time (ranges, addRange)
            width   take only ties in [t, t + width) at each moment (a
                    number, or a duration such as "1y" for dates)

        Example:
            ch = tieChange(1999, 2000)
            ch["formed"].color = green"""
        from .timeline import _inside, duration, shift, to_time
        gr = g()
        states = getattr(gr, "states", None) or {}
        by_text = {str(k): k for k in states}      # makeSnapshots names states 0, 1, ...: "0" means the same
        if time is None and str(before) in by_text and str(after) in by_text:
            sides = [gr.state_lookup(by_text[str(s)]).shown_edges() for s in (before, after)]
        else:
            when, dates = _timing(time, "tieChange")
            w = None if width is None else (duration(width) if dates else float(width))

            def at(t):
                t = to_time(t) if dates and isinstance(t, str) else float(t)
                if w is not None:
                    return [e for e, iv in when.items() if _in(iv, t, shift(t, width) if dates else t + w)]
                if time is None:
                    return [e for e, iv in when.items() if iv is None or _inside(iv, t)]
                return [e for e, iv in when.items() if iv and iv[0][0] <= t]
            sides = [at(before), at(after)]
        ka, kb = ({_key(e): e for e in side} for side in sides)
        res = {"formed": GSet(_sorted(kb[k] for k in kb if k not in ka), "ties formed"),
               "dissolved": GSet(_sorted(ka[k] for k in ka if k not in kb), "ties dissolved"),
               "kept": GSet(_sorted(kb[k] for k in kb if k in ka), "ties kept")}
        print(", ".join(f"{len(v)} {k}" for k, v in res.items()))
        return res
