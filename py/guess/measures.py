"""More measures, field tools and generators — what several Gephi plugins add
(Katz Centrality, Prestige, Bridging Centrality, Weighted Clustering, Clique
Detector, MdsMetric, VectorStatistics, KBrace Filter, Recast column,
FilterFromFile, Node Color Manager, Complex Generators).

Node fields computed on first use (like betweenness; recompute(...) after
editing the graph):

    katz                    Katz centrality (alpha = 0.1, or less when needed to converge)
    domain_prestige         share of the other nodes that can reach it (directed)
    proximity_prestige      Lin's proximity prestige: domain size over mean distance
    rank_prestige           Katz status: how prestigious the nodes pointing at it are
    bridging_coef           Hwang's bridging coefficient
    bridging                betweenness x bridging_coef (bridging centrality)
    wclustering             weighted clustering coefficient (edge weights)
    bclustering             Barrat's weighted clustering coefficient (edge weights)

Commands: weightedBridging, cliques, mds, geoVectors, kBrace, castField,
readNames, copyColors, makeWattsStrogatz, makeBarabasiAlbertAging,
makeGeometricRandom, makePowerlawCluster, makeDuplicationDivergence, evaluateLinks.
"""
import itertools
import math
import random
import re

import numpy as np

from . import igr
from .algorithms import _betweenness_nodes, _nx, to_networkx
from .analysis import _arrays, _weight
from .model import scatter_position, BOOL, DOUBLE, EDGE, INT, NODE, STRING, Edge, Field, GSet, GuessError, Node, as_field, elements_of, normalize_type, note

KATZ_ALPHA = 0.1


# --------------------------------------------------------------------------
# Katz and prestige
# --------------------------------------------------------------------------

def _spectral_radius(n, src, dst):
    """The largest eigenvalue of the adjacency matrix (power iteration on edge arrays)."""
    if not len(src):
        return 0.0
    x = np.ones(n) / math.sqrt(n)
    lam = 0.0
    for _ in range(500):
        # (A^T + I) has the same leading eigenvector and doesn't oscillate on bipartite graphs
        y = _apply(n, src, dst, x) + x
        norm = float(np.linalg.norm(y))
        new = norm - 1.0
        if abs(new - lam) < 1e-10 * max(1.0, abs(new)):
            return max(new, 0.0)
        lam, x = new, y / norm
    return max(lam, 0.0)


def _apply(n, src, dst, x):
    """(A^T x): each node gets the sum over its in-neighbors."""
    y = np.zeros(n)
    np.add.at(y, dst, x[src])
    return y


def katz_alpha(n, src, dst):
    """0.1 (networkx's default) unless that's too big to converge (1/lambda_max)."""
    lam = _spectral_radius(n, src, dst)
    return KATZ_ALPHA if lam * KATZ_ALPHA < 0.95 else 0.9 / lam


def _katz_core(graph, baseline):
    """x = alpha A^T x + baseline, iterated; edges follow their direction
    (undirected ones both ways). Returns (nodes, x, alpha)."""
    nodes, src, dst, _w, _d = _arrays(graph)
    n = len(nodes)
    if n == 0:
        return nodes, np.zeros(0), KATZ_ALPHA
    alpha = katz_alpha(n, src, dst)
    x = np.zeros(n)
    for _ in range(2000):
        new = alpha * _apply(n, src, dst, x) + 1.0
        if np.abs(new - x).max() < 1e-10 * max(1.0, float(np.abs(new).max())):
            x = new
            break
        x = new
    x = x - 1.0 + baseline  # baseline 1: Katz; 0: status (only what is passed on)
    return nodes, x, alpha


def _katz(graph):
    nodes, x, _alpha = _katz_core(graph, 1.0)
    norm = float(np.linalg.norm(x)) or 1.0
    return {v: float(x[i] / norm) for i, v in enumerate(nodes)}     # unit length, as networkx


def _rank_prestige(graph):
    nodes, x, _alpha = _katz_core(graph, 0.0)
    top = float(x.max()) if len(x) else 0.0
    return {v: float(x[i] / top) if top > 0 else 0.0 for i, v in enumerate(nodes)}


def _in_distances(graph):
    """For each node, {u: hops from u to it} over the nodes that can reach it
    (edges followed in their direction; undirected ones both ways)."""
    preds = {v: [] for v in graph._nodes_list()}
    for e in graph._edges_list():
        if e._n1 is e._n2:
            continue
        preds[e._n2].append(e._n1)
        if not e._directed:
            preds[e._n1].append(e._n2)
    out = {}
    for v in preds:
        dist, frontier = {v: 0}, [v]
        while frontier:
            nxt = []
            for x in frontier:
                for u in preds[x]:
                    if u not in dist:
                        dist[u] = dist[x] + 1
                        nxt.append(u)
            frontier = nxt
        del dist[v]
        out[v] = dist
    return out


def _in_sweep(graph):
    """(nodes, reach, summed distance) of the nodes that can reach each node, from the
    compiled kernel, or None without it."""
    from . import ergmkernel
    nodes, a, b = ergmkernel.graph_arcs(graph, "in")
    r = ergmkernel.paths_sweep(len(nodes), a, b)
    return None if r is None else (nodes, r[0].astype(int).tolist(), r[1].tolist())


def _domain_prestige(graph):
    n = len(graph._nodes)
    if n < 2:
        return {v: 0.0 for v in graph._nodes_list()}
    r = _in_sweep(graph)
    if r is not None:
        return {v: k / (n - 1) for v, k in zip(r[0], r[1])}
    return {v: len(d) / (n - 1) for v, d in _in_distances(graph).items()}


def _proximity_prestige(graph):
    n = len(graph._nodes)
    r = _in_sweep(graph)
    if r is not None:
        return {v: (k / (n - 1)) / (int(t) / k) if k and n >= 2 else 0.0 for v, k, t in zip(*r)}
    out = {}
    for v, d in _in_distances(graph).items():
        if not d or n < 2:
            out[v] = 0.0
            continue
        share = len(d) / (n - 1)
        mean = sum(d.values()) / len(d)
        out[v] = share / mean
    return out


# --------------------------------------------------------------------------
# bridging and weighted clustering
# --------------------------------------------------------------------------

def _neighbours(graph):
    nb = {v: set() for v in graph._nodes_list()}
    for e in graph._edges_list():
        if e._n1 is not e._n2:
            nb[e._n1].add(e._n2)
            nb[e._n2].add(e._n1)
    return nb


def _bridging_coef(graph):
    nb = _neighbours(graph)
    out = {}
    for v, ns in nb.items():
        if not ns:
            out[v] = 0.0
            continue
        denom = sum(1.0 / len(nb[u]) for u in ns)
        out[v] = (1.0 / len(ns)) / denom
    return out


def _bridging(graph):
    bc = _bridging_coef(graph)
    btw = _betweenness_nodes(graph)
    return {v: float(btw.get(v, 0.0)) * bc[v] for v in bc}


def _wclustering_weight(w):
    try:
        w = float(w)
    except (TypeError, ValueError):
        w = 1.0
    return w if math.isfinite(w) and w > 0 else 0.0


def _wclustering(graph):
    if igr.module():
        # networkx's (Onnela) formula: 2 * sum over triangles of the cube root of
        # the product of weight / max weight, over d(d-1); igraph's own is Barrat's
        _ig, H, nodes, _e, w = igr.from_graph(
            graph, weight=lambda e: _wclustering_weight(e._vals.get("weight", 1.0)), directed=False)
        n = len(nodes)
        E = np.array(H.get_edgelist(), np.int64).reshape(-1, 2)
        w = np.array(w, float)
        top = w.max() if len(w) else 1.0              # self-loops count here, as in networkx
        loop = E[:, 0] == E[:, 1]
        E, w = E[~loop], w[~loop]
        key = E[:, 0] * n + E[:, 1]                    # from_graph puts the smaller end first
        order = np.argsort(key)
        skey, sw = key[order], w[order] / top if top > 0 else np.zeros(len(w))

        def wt(u, v):
            return sw[np.searchsorted(skey, np.minimum(u, v) * n + np.maximum(u, v))]
        T = np.array(H.list_triangles(), np.int64).reshape(-1, 3)
        tri = np.cbrt(wt(T[:, 0], T[:, 1]) * wt(T[:, 1], T[:, 2]) * wt(T[:, 2], T[:, 0]))
        t = 2 * np.bincount(T.ravel(), np.repeat(tri, 3), n)
        d = np.bincount(E.ravel(), minlength=n).astype(float)
        with np.errstate(divide="ignore", invalid="ignore"):
            c = np.where(t != 0, t / (d * (d - 1)), 0.0)
        return dict(zip(nodes, c.tolist()))
    nx = _nx()
    G = to_networkx(graph, directed=False)
    for _a, _b, d in G.edges(data=True):
        d["weight"] = _wclustering_weight(d.get("weight", 1.0))
    return {v: float(c) for v, c in nx.clustering(G, weight="weight").items()}


def _bclustering(graph):
    # Barrat et al. (2004): sum over triangles at i of (w_ij + w_ih) / 2, over s_i (k_i - 1)
    I = igr.IG(graph, directed=False)
    I.G.es["weight"] = [_wclustering_weight(sum(_wclustering_weight(e._vals.get("weight", 1.0)) for e in es))
                        for es in I.pairs]
    return I.node_values(I.G.transitivity_local_undirected(mode="zero", weights="weight"))


LAZY = {
    "katz": _katz,
    "domain_prestige": _domain_prestige,
    "proximity_prestige": _proximity_prestige,
    "rank_prestige": _rank_prestige,
    "bridging_coef": _bridging_coef,
    "bridging": _bridging,
    "wclustering": _wclustering,
    "bclustering": _bclustering,
}


# --------------------------------------------------------------------------
# link prediction scores (shared with evaluateLinks)
# --------------------------------------------------------------------------

METHODS = ("adamic_adar", "jaccard", "common", "resource")        # "all": the shared-neighbour scores
PA_LIMIT = 3000                         # "pa" scores every pair of nodes


def attribute_groups(graph, fields, nodes, who):
    """Adamic & Adar's (2003) shared items beyond links: for each value of each
    node field, the set of node indices that have it (None, "" and false skipped)."""
    groups = []
    for f in (fields if isinstance(fields, (list, tuple, GSet)) else [fields]):
        f = as_field(graph, f, who, (NODE,))
        by = {}
        for i, x in enumerate(nodes):
            v = f.get(x)
            if v not in (None, "", False):
                by.setdefault(v, set()).add(i)
        groups += by.values()
    return groups


def link_scores(nbrs, method, groups=(), linked=False):
    """{(a, b): score} for unlinked pairs a < b sharing an item; nbrs is a list
    of neighbor sets indexed 0..n-1, and each neighbor is an item shared by
    the nodes it links to. groups adds more items (attribute_groups), scored
    the same way, so adamic_adar sums 1/log(how many share it) over both.
    "pa" (preferential attachment) scores every pair: degree times degree.
    linked=true scores linked pairs too."""
    m = str(method).lower()
    if m == "sbm" and not groups:
        from .sbminfer import link_scores as sbm_scores
        return sbm_scores(nbrs)
    if m not in METHODS + ("pa",):
        raise GuessError('method should be "adamic_adar", "jaccard", "common", "resource", "pa" or "sbm" (pa and sbm take no fields)')
    if m == "pa":
        if groups:
            raise GuessError('fields= doesn\'t apply to method="pa"')
        n = len(nbrs)
        # shortcut: a dict entry per pair (~150 bytes), so n is capped; count pairs from sorted degrees to lift it
        if n > PA_LIMIT:
            raise GuessError(f'method="pa" scores every pair of nodes, too many for {n} nodes (at most {PA_LIMIT})')
        d = np.array([len(ns) for ns in nbrs], float)
        a, b = np.triu_indices(n, 1)
        s = d[a] * d[b]
        keep = s > 0
        return {(i, j): v for i, j, v in zip(a[keep].tolist(), b[keep].tolist(), s[keep].tolist())
                if linked or j not in nbrs[i]}
    scores = {}
    # shortcut: an item shared by s nodes costs s*s/2 steps, slow for a common value on 10k+ nodes
    for ns in list(nbrs) + list(groups):
        d = len(ns)
        if d < 2:
            continue
        inc = {"adamic_adar": 1 / math.log(d), "resource": 1 / d}.get(m, 1.0)
        ns = sorted(ns)
        for i, a in enumerate(ns):
            for b in ns[i + 1:]:
                if linked or b not in nbrs[a]:
                    scores[(a, b)] = scores.get((a, b), 0.0) + inc
    if m == "jaccard":
        mine = [set() for _ in nbrs]
        for j, ns in enumerate(groups):
            for a in ns:
                mine[a].add(j)
        scores = {(a, b): c / (len(nbrs[a] | nbrs[b]) + len(mine[a] | mine[b])) for (a, b), c in scores.items()}
    return scores


def holdout(g, methods, hide, seed, fields=None):
    """Hide a share of g's edges, score the unlinked pairs from the rest with each
    method: ({method: {"precision", "auc", "time"}}, edges hidden, edges, the
    hidden edges as a set)."""
    import time
    from .extras import link_embedding_scores
    nodes = g._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    edge_of = {}
    for e in g._edges_list():
        if e._n1 is not e._n2:
            edge_of.setdefault((min(idx[e._n1], idx[e._n2]), max(idx[e._n1], idx[e._n2])), e)
    pairs = sorted(edge_of)
    hide = float(hide)
    if not 0 < hide < 1:
        raise GuessError("evaluateLinks: hide should be between 0 and 1, e.g. 0.1")
    k = max(1, int(round(hide * len(pairs))))
    if len(pairs) < 10 or k >= len(pairs):
        raise GuessError("evaluateLinks needs a graph with at least 10 edges")
    rng = random.Random(seed)
    hidden = set(rng.sample(pairs, k))
    nbrs = [set() for _ in nodes]
    for a, b in pairs:
        if (a, b) not in hidden:
            nbrs[a].add(b)
            nbrs[b].add(a)
    everything = set(pairs)
    groups = attribute_groups(g, fields, nodes, "evaluateLinks") if fields is not None else ()
    if groups and "embedding" in methods:
        raise GuessError('fields= doesn\'t go with method="embedding"')
    results = {}
    n = len(nodes)
    for m in methods:
        t0 = time.perf_counter()
        scores = link_embedding_scores(nbrs, seed) if m == "embedding" else link_scores(nbrs, m, groups)
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        precision = sum(1 for p, _s in ranked if p in hidden) / k
        # exact AUC: each hidden edge against every pair that was never linked (most score 0), ties half
        neg = np.sort([s for p, s in scores.items() if p not in everything])
        zeros = n * (n - 1) // 2 - len(pairs) - len(neg)
        hs = np.array([scores.get(h, 0.0) for h in hidden])
        lo, hi = np.searchsorted(neg, hs, "left"), np.searchsorted(neg, hs, "right")
        wins = float((lo + np.where(hs > 0, zeros, 0) + 0.5 * (hi - lo + np.where(hs == 0, zeros, 0))).sum())
        trials = k * (len(neg) + zeros)
        results[m] = {"precision": precision, "auc": wins / trials if trials else None,
                      "time": time.perf_counter() - t0}
    return results, k, len(pairs), GSet([edge_of[p] for p in sorted(hidden)], "hidden edges")


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def install(session):
    for name, fn in LAZY.items():
        session.graph.lazy_fields[(NODE, name)] = fn

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def gr():
        return session.graph

    def field_of(f, kinds=(NODE, EDGE), what="this"):
        from .model import as_field
        return as_field(gr(), f, what, kinds)

    # ---- bridging ------------------------------------------------------------------
    @cmd
    def weightedBridging(weight="weight", name="wbridging"):
        """Bridging centrality for weighted networks: a strong tie (big weight) counts
        as a short one (distance 1/weight), so shortest paths prefer strong ties.
        Stores weighted betweenness (raw, direction ignored) x bridging_coef.
        Edges with weight 0 or less are left out. The weighted betweenness on its
        own is the computed field `wbetweenness` (normalized, following
        direction).

        Arguments:
            weight  edge field holding the tie strengths
            name    node field to store the result in"""
        nx = _nx()
        g = gr()
        wf = None if weight == "weight" else field_of(weight, (EDGE,), "weightedBridging")
        G = nx.Graph()
        G.add_nodes_from(g._nodes_list())
        for e in g._edges_list():
            if e._n1 is e._n2:
                continue
            try:
                w = float(wf.get(e) if wf is not None else _weight(e))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(w) or w <= 0:
                continue
            d = 1.0 / w
            if G.has_edge(e._n1, e._n2):
                d = min(d, G[e._n1][e._n2]["dist"])       # parallel edges: the strongest
            G.add_edge(e._n1, e._n2, dist=d)
        btw = igr.nx_betweenness(G, weight="dist")
        bc = _bridging_coef(g)
        fw = g.addNodeField(str(name), DOUBLE, 0.0)
        for v in g._nodes_list():
            fw.set(v, float(btw.get(v, 0.0)) * bc[v])
        top = max(g._nodes_list(), key=lambda v: fw.get(v), default=None)
        if top is not None:
            session.say("highest weighted bridging centrality: ", top, f" ({fw.get(top):.4g})")
        return fw

    # ---- cliques -------------------------------------------------------------------
    @cmd
    def cliques(smallest=3, limit=1000):
        """Finds every maximal clique (a group where everyone is linked to everyone,
        that no other node could join), ignoring edge direction; largest first.
        largestCliques() gives just the biggest ones.

        Arguments:
            smallest  fewest nodes a clique needs to be listed
            limit     most cliques to return"""
        found = [sorted(c, key=lambda n: n._id) for c in igr.graph_cliques(gr(), int(smallest))]
        found.sort(key=lambda c: (-len(c), [n._id for n in c]))
        more = len(found) > int(limit)
        found = found[:int(limit)]
        note = f"{len(found)} cliques of {int(smallest)}+ nodes" + (" (limit reached)" if more else "")
        return GSet((GSet(c, f"clique {i} ({len(c)})") for i, c in enumerate(found)), note)

    # ---- MDS -----------------------------------------------------------------------
    @cmd
    def mds(dims=2, weight=None, name="mds", matrix=None):
        """Places the nodes by classical multidimensional scaling of their
        shortest-path distances (or of a matrix= of distances), storing the
        coordinates in fields mds1, mds2, ...
        and returning them as a list. Unreachable pairs count as one more than the
        longest distance. scatterLayout(mds1, mds2) draws them. (mdsLayout() is
        different: it scales edge weights, with every other pair at distance 1.)

        Arguments:
            dims    how many dimensions (coordinates per node)
            weight  edge field read as a distance (default: none, distances in
                    hops)
            name    prefix for the coordinate fields: name1, name2, ...
            matrix  distances to scale instead (R's cmdscale): a node matrix
                    such as structuralDistance(), or a square matrix in the
                    order of g.nodes"""
        from .communication import NodeMatrix
        g = gr()
        dims = int(dims)
        if dims < 1 or dims > 10:
            raise GuessError("mds needs dims between 1 and 10")
        nodes = g._nodes_list()
        n = len(nodes)
        if n < 2:
            raise GuessError("mds needs at least two nodes")
        if n > 4000:
            raise GuessError(f"mds compares every pair of nodes; {n} is too many (4000 at most)")
        if matrix is not None:
            if isinstance(matrix, NodeMatrix):
                at = [matrix._index.get(v) for v in nodes]
                if None in at:
                    raise GuessError("mds: the matrix doesn't cover every node of the graph")
                D = matrix.values[np.ix_(at, at)].copy()
            else:
                D = np.array(matrix, float)
                if D.shape != (n, n):
                    raise GuessError(f"mds: the matrix should be {n} x {n}, one row and column per node")
        else:
            G = to_networkx(g, directed=False)
            wname = None
            if weight is not None:
                wf = field_of(weight, (EDGE,), "mds")
                wname = "dist"
                for a, b, d in G.edges(data=True):
                    try:
                        v = float(wf.get(d["edge"]))
                    except (TypeError, ValueError):
                        v = 1.0
                    d["dist"] = v if math.isfinite(v) and v > 0 else 1.0
            D = igr.distance_matrix(G, weight=wname, nodes=nodes)
        idx = {v: i for i, v in enumerate(nodes)}
        finite = D[np.isfinite(D)]
        far = (finite.max() if finite.size else 0.0) + 1.0
        D[~np.isfinite(D)] = far
        J = np.eye(n) - 1.0 / n
        B = -0.5 * J @ (D ** 2) @ J
        vals, vecs = np.linalg.eigh(B)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        pos = np.clip(vals[:dims], 0, None)
        coords = vecs[:, :dims] * np.sqrt(pos)
        total = float(np.clip(vals, 0, None).sum()) or 1.0
        out = []
        for k in range(dims):
            f = g.addNodeField(f"{name}{k + 1}", DOUBLE, 0.0)
            for v, i in idx.items():
                f.set(v, float(coords[i, k]))
            out.append(f)
        share = 100 * float(pos.sum()) / total
        fields = ", ".join(f"{name}{k + 1}" for k in range(dims))
        print(f"{fields}: {share:.0f}% of the distances' variance")
        return out

    @cmd
    def pca(data, dims=2, center=True, scale=False, name="pc"):
        """Principal components (a singular value decomposition) of a numeric
        table. With node fields as the columns, stores each node's scores in
        fields pc1, pc2, ...; with your own rows (a list of lists or dicts, or
        a dict of them by row name, such as a triadCensus of many networks)
        returns the scores. Prints the share of variance (with
        center=false, of the sum of squares) each component holds. Returns a
        dict: d (singular values), explained (shares), loadings ({column:
        [weights per component]}) and scores (per row; by row name when data
        is a dict). Signs are set so each component's largest loading is
        positive.

        Arguments:
            data    a list of node fields (e.g. [degree, betweenness]), or rows
                    of numbers
            dims    how many components to keep
            center  true subtracts each column's mean first (PCA); false
                    decomposes the table as it is (R's svd())
            scale   true divides each column by its standard deviation too
                    (a PCA of correlations)
            name    prefix of the node fields: name1, name2, ...

        Example: pca([degree, betweenness, closeness])"""
        g = gr()
        if isinstance(data, (str, Field)):
            data = [data]
        keys = list(data) if isinstance(data, dict) else None
        rows = [data[k] for k in keys] if keys is not None else list(data)
        if not rows:
            raise GuessError("pca needs a table with rows")
        nodes = None
        if all(isinstance(x, (str, Field)) for x in rows):        # node fields as columns
            fs = [field_of(x, (NODE,), "pca") for x in rows]
            nodes = [v for v in g._nodes_list() if all(isinstance(f.get(v), (int, float)) for f in fs)]
            cols = [f.name for f in fs]
            X = np.array([[float(f.get(v)) for f in fs] for v in nodes])
        elif all(isinstance(r, dict) for r in rows):
            cols = list(dict.fromkeys(c for r in rows for c in r))
            X = np.array([[float(r.get(c, 0)) for c in cols] for r in rows])
        else:
            X = np.array([[float(x) for x in r] for r in rows])
            cols = [str(j + 1) for j in range(X.shape[1])]
        if X.ndim != 2 or len(X) < 2 or not np.isfinite(X).all():
            raise GuessError("pca needs at least two rows of finite numbers, all the same length"
                             + (" (nodes without a number in every field are left out)" if nodes is not None else ""))
        if center:
            X = X - X.mean(0)
        if scale:
            sd = X.std(0, ddof=1)
            if (sd == 0).any():
                raise GuessError("pca(scale=true): a column doesn't vary: " + ", ".join(np.array(cols)[sd == 0]))
            X = X / sd
        U, d, Vt = np.linalg.svd(X, full_matrices=False)
        dims = max(1, min(int(dims), len(d)))
        flip = np.sign(Vt[np.arange(len(d)), np.abs(Vt).argmax(1)])
        U, Vt = U * flip, Vt * flip[:, None]
        scores = U[:, :dims] * d[:dims]
        share = d ** 2 / (d ** 2).sum() if d.any() else d
        print(", ".join(f"{name}{k + 1} {100 * share[k]:.1f}%" for k in range(dims))
              + (" of the variance" if center else " of the sum of squares"))
        out = {"d": [round(float(x), 6) for x in d], "explained": [round(float(x), 6) for x in share],
               "loadings": {c: [round(float(Vt[k, j]), 6) for k in range(dims)] for j, c in enumerate(cols)}}
        sc = [[float(x) for x in r] for r in scores]
        if nodes is not None:
            for k in range(dims):
                f = g.addNodeField(f"{name}{k + 1}", DOUBLE, None)
                for v, r in zip(nodes, sc):
                    f.set(v, r[k])
            out["scores"] = dict(zip(nodes, sc))
        else:
            out["scores"] = dict(zip(keys, sc)) if keys is not None else sc
        return out

    # ---- geography -----------------------------------------------------------------
    @cmd
    def geoVectors(edges=None, lat=None, lon=None):
        """Stores each edge's compass bearing (degrees from north, from node1 to
        node2) in `bearing` and its great-circle length in `km`, and summarizes
        the edges: their mean length and its standard deviation, and the resultant
        vector (the edges added up as arrows, as east and north kilometres) with
        its size and bearing. Returns the summary as a dict.

        Arguments:
            edges  the edges to summarize (default: all)
            lat    node field holding latitude (default: found as geoLayout finds
                   it)
            lon    node field holding longitude (default: found as geoLayout finds
                   it)

        Example: geoVectors(lat=y, lon=x)"""
        from .geo import LAT_NAMES, LON_NAMES, find_coord
        g = gr()

        def coord(f, names, what):
            if f is not None:
                return field_of(f, (NODE,), "geoVectors")
            if find_coord(g.node_schema, names) is not None:
                return find_coord(g.node_schema, names)
            raise GuessError(f"geoVectors needs a {what} field (looked for {', '.join(names)}); "
                             "name it, e.g. geoVectors(lat=lat, lon=lon)")
        flat, flon = coord(lat, LAT_NAMES, "latitude"), coord(lon, LON_NAMES, "longitude")

        def num(v):
            try:
                v = float(v)
            except (TypeError, ValueError):
                return None
            return v if math.isfinite(v) else None
        chosen = g._edges_list() if edges is None else [e for e in elements_of(edges) if isinstance(e, Edge)]
        fb = g.addEdgeField("bearing", DOUBLE, None)
        fk = g.addEdgeField("km", DOUBLE, None)
        lengths, east, north, missing = [], 0.0, 0.0, 0
        for e in g._edges_list():
            a1, o1, a2, o2 = num(flat.get(e._n1)), num(flon.get(e._n1)), num(flat.get(e._n2)), num(flon.get(e._n2))
            if None in (a1, o1, a2, o2):
                missing += 1
                continue
            p1, p2, dl = math.radians(a1), math.radians(a2), math.radians(o2 - o1)
            c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
            km = 6371.0088 * math.acos(max(-1.0, min(1.0, c)))
            brg = (math.degrees(math.atan2(math.sin(dl) * math.cos(p2),
                                           math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))
                   + 360) % 360
            fk.set(e, km)
            fb.set(e, brg)
        for e in chosen:
            km, brg = fk.get(e), fb.get(e)
            if km is None or brg is None:
                continue
            lengths.append(km)
            east += km * math.sin(math.radians(brg))
            north += km * math.cos(math.radians(brg))
        if missing:
            print(f"{missing} edges have an end without coordinates (left empty)")
        if not lengths:
            raise GuessError("geoVectors: no edges with coordinates at both ends")
        mean = sum(lengths) / len(lengths)
        sd = math.sqrt(sum((x - mean) ** 2 for x in lengths) / len(lengths))
        size = math.hypot(east, north)
        direction = (math.degrees(math.atan2(east, north)) + 360) % 360
        out = {"edges": len(lengths), "mean_km": mean, "sd_km": sd, "east_km": east, "north_km": north,
               "resultant_km": size, "resultant_bearing": direction}
        print(f"{len(lengths)} edges: mean length {mean:.1f} km (sd {sd:.1f}); "
              f"resultant {size:.1f} km toward {direction:.0f}°")
        return out

    # ---- k-brace -------------------------------------------------------------------
    @cmd
    def kBrace(k=2):
        """The k-brace: what's left after repeatedly removing every edge whose two
        ends have fewer than k neighbors in common (an edge's embeddedness),
        ignoring direction. Weakly embedded ties go; the dense core stays. (It
        equals the (k+2)-truss: each remaining edge lies in at least k triangles.)
        Returns the edges.

        Arguments:
            k  neighbors in common each remaining edge's ends need

        Example: showOnly(kBrace(2))"""
        k = int(k)
        if k < 0:
            raise GuessError("kBrace needs k >= 0")
        g = gr()
        pairs = {}
        for e in g._edges_list():
            if e._n1 is e._n2:
                continue
            key = frozenset((e._n1, e._n2))
            pairs.setdefault(key, []).append(e)
        nb = {}
        for key in pairs:
            a, b = tuple(key)
            nb.setdefault(a, set()).add(b)
            nb.setdefault(b, set()).add(a)
        alive = set(pairs)
        todo = set(alive)
        while todo:
            key = todo.pop()
            if key not in alive:
                continue
            a, b = tuple(key)
            if len(nb[a] & nb[b]) < k:
                alive.discard(key)
                nb[a].discard(b)
                nb[b].discard(a)
                for c in nb[a] | nb[b]:          # their embeddedness may have dropped
                    for x in (a, b):
                        other = frozenset((x, c))
                        if other in alive:
                            todo.add(other)
        out = sorted((e for key in alive for e in pairs[key]), key=lambda e: e._id)
        return GSet(out, f"{k}-brace: {len(out)} edges")

    # ---- field tools ---------------------------------------------------------------
    @cmd
    def castField(field, type):  # noqa: A002
        """Changes a field's type and converts its values: "12" becomes 12, 3.7
        becomes 3, "yes" becomes true. Values that can't be converted are counted
        and left empty. One undo step.

        Arguments:
            field  the node or edge field to change
            type   the new type: INTEGER, DOUBLE, BOOLEAN or VARCHAR

        Example: castField(age, INTEGER)"""
        g = gr()
        f = field_of(field, what="castField")
        if f.builtin or f.compute is not None or f.readonly:
            raise GuessError(f"'{f.name}' is built in; castField changes fields you added")
        try:
            new_type = normalize_type(type)
        except Exception:  # noqa: BLE001
            new_type = None
        if new_type not in (INT, DOUBLE, BOOL, STRING):
            raise GuessError("castField needs a type: INTEGER, DOUBLE, BOOLEAN or VARCHAR")
        schema = g.node_schema if f.kind == NODE else g.edge_schema
        elems = g._nodes_list() if f.kind == NODE else g._edges_list()
        if new_type == f.type:
            print(f"{f.name} is already {new_type}")
            return f

        def convert(v):
            if v is None:
                return None
            if new_type == INT:
                if isinstance(v, str):
                    s = v.strip()
                    if s.lower() in ("true", "false"):
                        return int(s.lower() == "true")
                    x = float(s)
                else:
                    x = float(v)
                if not math.isfinite(x):
                    raise ValueError
                return int(x)
            if new_type == DOUBLE:
                x = float(v.strip() if isinstance(v, str) else v)
                return x
            if new_type == BOOL:
                if isinstance(v, str):
                    s = v.strip().lower()
                    if s in ("true", "1", "yes", "t", "y"):
                        return True
                    if s in ("false", "0", "no", "f", "n", ""):
                        return False
                    raise ValueError
                return bool(v)
            if isinstance(v, float) and v.is_integer() and f.type == DOUBLE:
                return str(v)
            return str(v)

        try:
            default = convert(f.default)
        except (TypeError, ValueError):
            default = None
        values, bad = {}, 0
        for x in elems:
            if f.name not in x._vals:
                continue
            try:
                values[x] = convert(x._vals[f.name])
            except (TypeError, ValueError):
                values[x] = None
                bad += 1
        new = Field(g, f.name, f.kind, new_type, default)
        j = g.journal
        del schema[f.name]
        if j is not None:
            j.ops.append(("unfield", schema, f.name, f))
        g._emit("on_field_removed", f)
        schema[f.name] = new
        if j is not None:
            j.ops.append(("field", schema, f.name, new))
        g._emit("on_field_added", new)
        for x, v in values.items():
            if j is not None:
                j.note(x, f.name)
            if v is None:
                x._vals.pop(f.name, None)
            else:
                x._vals[f.name] = v
            g._mark(x)
        msg = f"{f.name} is now {new_type}"
        if bad:
            msg += f"; {bad} value{'s' if bad != 1 else ''} couldn't be converted (left empty)"
        print(msg)
        return new

    @cmd
    def readNames(filename, field="name"):
        """The nodes whose name (or other field) appears in a text file: one per
        line, or separated by commas, semicolons, tabs or spaces. Says how many
        listed names matched no node. showOnly(readNames("keep.txt")) keeps just
        them (Gephi's FilterFromFile).

        Arguments:
            filename  the text file of names
            field     node field to match the names against"""
        g = gr()
        f = field_of(field, (NODE,), "readNames")
        try:
            with open(str(filename), encoding="utf-8-sig") as fh:
                text = fh.read()
        except OSError as ex:
            raise GuessError(f"can't read {filename}: {ex.strerror or ex}") from None
        index = {}
        for n in g._nodes_list():
            v = f.get(n)
            if v is not None:
                index.setdefault(str(v).strip(), []).append(n)
        found, unmatched = {}, 0
        for line in text.splitlines():
            for tok in re.split(r"[,;\t]+", line):
                tok = tok.strip().strip('"').strip("'")
                if not tok:
                    continue
                if tok in index:
                    for n in index[tok]:
                        found[n._id] = n
                    continue
                parts = tok.split()
                hits = [p for p in parts if p in index]
                for p in hits:
                    for n in index[p]:
                        found[n._id] = n
                unmatched += len(parts) - len(hits)
        if unmatched:
            print(f"{unmatched} listed name{'s' if unmatched != 1 else ''} matched no node")
        out = sorted(found.values(), key=lambda n: n._id)
        return GSet(out, f"{len(out)} nodes listed in {filename}")

    @cmd
    def copyColors(fromGraph, field="name"):
        """Gives each node the color of the matching node in another graph of this
        session, so the same people look the same in both (Gephi's Node Color
        Manager). Nodes with no match keep their color. One undo step.

        Arguments:
            fromGraph  name of the other graph to take colors from
            field      node field that must match between the two graphs

        Example: copyColors("other")"""
        src, f, recs = other_nodes(fromGraph, field, "copyColors", "colors")
        g = gr()
        default = g.node_schema["color"].default      # a color never set is the default
        colours = {k: v.get("color", default) for k, v in recs.items()}
        cf = g.node_schema["color"]
        done = 0
        for n in g._nodes_list():
            v = f.get(n)
            if v is not None and colours.get(str(v)) is not None:
                cf.set(n, colours[str(v)])
                done += 1
        print(f"colored {done} of {len(g._nodes)} nodes from {src!r}")

    def other_nodes(fromGraph, field, who, what):
        """(name, matching field, {key: stored values}) of another graph's live nodes."""
        ws = getattr(session, "workspaces", None)
        src = str(fromGraph)
        if ws is None or src not in ws["stored"]:
            if ws is not None and src == ws["current"]:
                raise GuessError(f"{src!r} is the graph you're in; {who} takes {what} from another one")
            names = [ws["current"], *ws["stored"]] if ws else []
            raise GuessError(f"no graph {src!r} (graphs: {', '.join(map(repr, names))})")
        f = field_of(field, (NODE,), who)
        out = {}
        for rec in ws["stored"][src].get("nodes", []):
            if not rec.get("alive", True):
                continue
            vals = rec.get("vals") or {}
            key = rec.get("name") if f.name == "name" else vals.get(f.name)
            if key is not None:
                out[str(key)] = vals
        return src, f, out

    @cmd
    def copyLayout(fromGraph, field="name"):
        """Gives each node the position of the matching node in another graph
        of this session (as sna's coord= reuse: the same people in the same
        places across two relations). Nodes with no match keep their place.
        One undo step.

        Arguments:
            fromGraph  name of the other graph to take positions from
            field      node field that must match between the two graphs

        Example: copyLayout("contiguity")"""
        src, f, recs = other_nodes(fromGraph, field, "copyLayout", "positions")
        g = gr()
        done = 0
        for n in g._nodes_list():
            v = f.get(n)
            rec = recs.get(str(v)) if v is not None else None
            if rec is not None and "x" in rec and "y" in rec:
                n.x, n.y = rec["x"], rec["y"]
                done += 1
        print(f"moved {done} of {len(g._nodes)} nodes to their places in {src!r}")

    # ---- generators ----------------------------------------------------------------
    def make_from(G, label, positions=None):
        g = gr()
        g.clear()
        born = any("born" in d for _v, d in G.nodes(data=True))
        if born:                                  # growth models: when each node and edge arrived
            g.addNodeField("born", "INTEGER", 0)
            g.addEdgeField("born", "INTEGER", 0)
        index = {}
        for i, v in enumerate(G.nodes):
            n = g.addNode(f"nd{i}")
            n.label = f"nd{i}"
            if born:
                n.born = G.nodes[v].get("born", 0)
            if positions is not None:
                x, y = positions[v]
                n.x, n.y = 50 + 900 * x, 50 + 900 * y
            else:
                n.x, n.y = scatter_position(n._name)
            index[v] = n
        for a, b in G.edges():
            e = g.addEdge(index[a], index[b], False)
            if born:
                e.born = G.edges[a, b].get("born", 0)
        session.scene()
        note(f"generated {label}: {len(g._nodes)} nodes, {len(g._edges)} edges")

    def ring(G):
        n = max(G.number_of_nodes(), 1)
        return {v: (0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * math.sin(2 * math.pi * i / n))
                for i, v in enumerate(G.nodes)}

    def positive(name, **vals):
        for k, v in vals.items():
            if v < 1:
                raise GuessError(f"{name}: {k} should be at least 1")

    @cmd
    def makeWattsStrogatz(n, k, p, seed=0, endpoints=False):
        """Replaces the graph with a Watts-Strogatz small world: nodes on a ring, each
        linked to its nearest neighbors, then each edge rewired at random. Nodes
        are drawn on the ring.

        Arguments:
            n          how many nodes
            k          how many nearest neighbors each node is linked to
            p          chance each edge is rewired (0 keeps the ring lattice; 1 is
                       close to random)
            seed       random seed (the same seed gives the same graph)
            endpoints  true: p is the chance for each end of an edge, as in
                       igraph's sample_smallworld (R), which moves about
                       1-(1-p)^2 of the edges; k must then be even (k/2 is
                       R's nei)

        Example: makeWattsStrogatz(100, 10, 0.05, endpoints=true)"""
        nx = _nx()
        n, k, p = int(n), int(k), float(p)
        positive("makeWattsStrogatz", n=n, k=k)
        if not 0 <= p <= 1:
            raise GuessError("makeWattsStrogatz: p should be between 0 and 1")
        if k >= n:
            raise GuessError("makeWattsStrogatz: k should be smaller than n")
        if endpoints:
            if k % 2:
                raise GuessError("makeWattsStrogatz: with endpoints=true, k should be even (k/2 neighbors each side)")
            ig = igr.need("makeWattsStrogatz(endpoints=true)")
            with igr._Seeded(seed):
                G = igr.nx_graph(ig.Graph.Watts_Strogatz(1, n, k // 2, p))
        else:
            G = nx.watts_strogatz_graph(n, k, p, seed=seed)
        make_from(G, "makeWattsStrogatz", ring(G))

    @cmd
    def makeComplete(n):
        """Replaces the graph with a complete graph: n nodes, each linked to
        every other (R's make_full_graph). Nodes are drawn on a ring.

        Arguments:
            n  how many nodes"""
        nx = _nx()
        positive("makeComplete", n=int(n))
        G = nx.complete_graph(int(n))
        make_from(G, "makeComplete", ring(G))

    @cmd
    def makeStar(n):
        """Replaces the graph with a star: node nd0 in the middle, linked to
        the n - 1 others around it (R's make_star(n, mode="undirected")).

        Arguments:
            n  how many nodes, the center included"""
        nx = _nx()
        positive("makeStar", n=int(n))
        G = nx.star_graph(int(n) - 1)
        pos = ring(nx.empty_graph(range(1, int(n))))
        pos[0] = (0.5, 0.5)
        make_from(G, "makeStar", pos)

    @cmd
    def makeLattice(dims, circular=False, neighbors=None):
        """Replaces the graph with a lattice of any number of dimensions (R's
        make_lattice): makeLattice([5, 5, 5]) is a 5 x 5 x 5 cube of 125
        nodes, each linked to its neighbors along each axis. One or two
        dimensions are drawn as a line or grid; more are laid out. Each node
        keeps its place in the fields grid_row and grid_col (grid_col alone
        for a line) or grid_dim0, grid_dim1, ... (three or more dimensions).

        Arguments:
            dims       the size along each dimension, a list (or one number
                       for a path)
            circular   true joins each row's ends (a ring, torus, ...)
            neighbors  how many neighbors a node inside the lattice has:
                       2 x dimensions (along the axes, the default) or
                       3^dimensions - 1 (diagonals too: 8 on a grid, the
                       Moore neighborhood, king's moves)

        Example: makeLattice([5, 5, 5])"""
        nx = _nx()
        dims = [int(d) for d in (dims if isinstance(dims, (list, tuple)) else [dims])]
        if not dims or min(dims) < 1:
            raise GuessError("makeLattice: dims should be sizes of at least 1, e.g. [5, 5]")
        G = nx.convert_node_labels_to_integers(nx.grid_graph(dim=dims[::-1], periodic=bool(circular)),
                                               ordering="sorted", label_attribute="at")
        k = len(dims)
        if neighbors is not None and int(neighbors) not in (2 * k, 3 ** k - 1):
            raise GuessError(f"makeLattice: neighbors should be {2 * k} (along the axes) or {3 ** k - 1} "
                             f"(diagonals too) for {k} dimension{'s' if k > 1 else ''}")
        at = {v: G.nodes[v]["at"] if k > 1 else (G.nodes[v]["at"],) for v in G}
        if neighbors is not None and int(neighbors) == 3 ** k - 1 and k > 1:
            where = {c: v for v, c in at.items()}
            for v, c in at.items():
                for step in itertools.product((-1, 0, 1), repeat=k):
                    d = [x + s for x, s in zip(c, step)]
                    if circular:
                        d = [x % n for x, n in zip(d, dims)]
                    w = where.get(tuple(d))
                    if w is not None and w != v:
                        G.add_edge(v, w)
        pos = None
        if len(dims) <= 2:
            span = [max(d - 1, 1) for d in dims]
            pos = {v: (at[v][-1] / span[-1], at[v][0] / span[0] if k == 2 else 0.5) for v in G}
        make_from(G, "makeLattice", pos)
        names = ["grid_row", "grid_col"][-k:] if k <= 2 else [f"grid_dim{i}" for i in range(k)]
        fields = [gr().addNodeField(f, INT, 0) for f in names]
        for i, v in enumerate(G.nodes):            # make_from names node i nd{i}
            n = gr()._nodes[f"nd{i}"]
            for f, x in zip(fields, at[v]):
                f.set(n, int(x))

    @cmd
    def makeBarabasiAlbertAging(n, m, aging=1.0, seed=0):
        """Grows a preferential-attachment network in which old nodes lose their
        appeal: each new node links to existing ones chosen with probability
        proportional to degree x age^-aging (age in steps since the node arrived;
        Dorogovtsev and Mendes' model). The field `born` records the step each
        node and edge arrived (0 for the starting clique), for revealUpTo.

        Arguments:
            n      how many nodes
            m      how many edges each new node brings
            aging  how fast appeal fades: 0 is plain Barabasi-Albert; larger
                   values favor recent nodes
            seed   random seed (the same seed gives the same graph)"""
        nx = _nx()
        n, m, aging = int(n), int(m), float(aging)
        positive("makeBarabasiAlbertAging", n=n, m=m)
        if m >= n:
            raise GuessError("makeBarabasiAlbertAging: m should be smaller than n")
        rng = np.random.default_rng(seed)
        G = nx.complete_graph(m + 1)
        nx.set_node_attributes(G, 0, "born")
        nx.set_edge_attributes(G, 0, "born")
        born = {v: 0 for v in G.nodes}
        for t in range(m + 1, n):
            olds = list(G.nodes)
            deg = np.array([G.degree(v) for v in olds], float)
            age = np.array([t - born[v] for v in olds], float)
            w = deg * age ** (-aging)
            w = w / w.sum()
            picks = rng.choice(len(olds), size=m, replace=False, p=w)
            step = t - m                         # the seed clique is step 0
            G.add_node(t, born=step)
            born[t] = t
            for i in picks:
                G.add_edge(t, olds[int(i)], born=step)
        make_from(G, "makeBarabasiAlbertAging")

    @cmd
    def makeGeometricRandom(n, radius, seed=0):
        """Scatters nodes in the unit square and links every two closer than a radius
        (a random geometric graph: sensor and contact networks). Nodes are drawn
        where they fell.

        Arguments:
            n       how many nodes
            radius  link distance, as a share of the square's side
            seed    random seed (the same seed gives the same graph)"""
        nx = _nx()
        n, radius = int(n), float(radius)
        positive("makeGeometricRandom", n=n)
        if radius <= 0:
            raise GuessError("makeGeometricRandom: radius should be positive")
        ig = igr.module()
        if ig is None:
            G = nx.random_geometric_graph(n, radius, seed=seed)
            make_from(G, "makeGeometricRandom", {v: G.nodes[v]["pos"] for v in G.nodes})
            return
        with igr._Seeded(seed):
            H = ig.Graph.GRG(n, radius)
        H = H.permute_vertices(random.Random(seed).sample(range(n), n))     # igraph numbers the points by x
        make_from(igr.nx_graph(H), "makeGeometricRandom", dict(enumerate(zip(H.vs["x"], H.vs["y"]))))

    @cmd
    def makePowerlawCluster(n, m, p, seed=0):
        """Grows a scale-free network with clustering (Holme and Kim): preferential
        attachment, with triangle-closing edges mixed in.

        Arguments:
            n     how many nodes
            m     how many edges each new node brings
            p     chance each preferential edge is followed by a triangle-closing
                  one
            seed  random seed (the same seed gives the same graph)"""
        nx = _nx()
        n, m, p = int(n), int(m), float(p)
        positive("makePowerlawCluster", n=n, m=m)
        if m >= n:
            raise GuessError("makePowerlawCluster: m should be smaller than n")
        if not 0 <= p <= 1:
            raise GuessError("makePowerlawCluster: p should be between 0 and 1")
        make_from(nx.powerlaw_cluster_graph(n, m, p, seed=seed), "makePowerlawCluster")

    @cmd
    def makeDuplicationDivergence(n, p, seed=0):
        """Grows a network by duplication and divergence (Ispolatov et al.
        2005; networkx's duplication_divergence_graph), a model of gene
        duplication in protein networks: from two linked nodes, a random node
        is copied and the copy keeps each of its links with chance p; a copy
        that keeps none is dropped. Low p gives hubs and many small degrees.

        Arguments:
            n     how many nodes
            p     the chance a copy keeps each link, above 0 and at most 1
            seed  random seed (the same seed gives the same graph)

        Example: makeDuplicationDivergence(500, 0.4)"""
        nx = _nx()
        n, p = int(n), float(p)
        if n < 2:
            raise GuessError("makeDuplicationDivergence: n should be at least 2")
        if not 0 < p <= 1:
            raise GuessError("makeDuplicationDivergence: p should be above 0 and at most 1")
        make_from(nx.duplication_divergence_graph(n, p, seed=seed), "makeDuplicationDivergence")

    # ---- link prediction evaluation --------------------------------------------------
    @cmd
    def evaluateLinks(method="adamic_adar", hide=0.1, seed=0, show=True, fields=None):
        """Tests how well predictLinks would have done: it hides a share of the
        edges, scores the unlinked pairs from what's left, and reports precision
        (of the top-scored pairs, as many as were hidden, how many are hidden
        edges) and AUC (how often a hidden edge outscores a pair that was never
        linked; 0.5 is chance). The graph isn't changed. Returns {"precision",
        "auc", "hidden"}, or one such dict per method for "all"; "hidden" is
        the set of hidden edges, for scoring the split yourself (remove them,
        then predictLinks(pairs=...)).

        Arguments:
            method  as in predictLinks: "adamic_adar", "jaccard", "common",
                    "resource", "pa", "sbm" or "embedding" (its vectors come
                    from the edges left after hiding, so the hidden ones never
                    leak in); "all" compares the first four
            hide    share of the edges to hide, 0 to 1
            seed    random seed for choosing the hidden edges
            show    true prints the results
            fields  as in predictLinks: node fields whose shared values count as
                    shared neighbors

        Example: evaluateLinks(fields=[dept]) shows whether the attributes help"""
        methods = METHODS if str(method).lower() == "all" else (str(method).lower(),)
        results, k, total, hidden = holdout(gr(), methods, hide, seed, fields)
        results = {m: {"precision": r["precision"], "auc": r["auc"], "hidden": hidden} for m, r in results.items()}
        if show:
            print(f"hid {k} of {total} edges")
            from .outformats import run_link
            for m, r in results.items():
                auc = "n/a" if r["auc"] is None else f"{r['auc']:.3f}"
                session.say(" " * (12 - len(m)), run_link(m, f"predictLinks(method={m!r})"),
                            f": precision {r['precision']:.3f}, AUC {auc}")
        return results if len(methods) > 1 else results[methods[0]]


__all__ = ["install", "LAZY", "link_scores", "attribute_groups", "METHODS", "holdout"]
