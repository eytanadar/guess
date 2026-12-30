"""Network statistics, communities, structural filters and path tools — the
Gephi "Statistics" and "Filters" panels as Gython commands and fields.

Node fields computed on first use (like betweenness; ``recompute(...)`` after
editing the graph):

    pagerank, hub, authority, eigenvector     link analysis (numpy; no scipy), edge weights ignored
    wpagerank, whub, wauthority, weigenvector the same reading the weight field
    closeness, harmonic, eccentricity         hop distances, ignoring direction
    incloseness, outcloseness                 directed closeness over the nodes reached (igraph's scale)
    clustering, triangles, coreness           local structure
    strength, instrength, outstrength         weighted degree (sum of weights; in/out follow direction)
    wbetweenness, wcloseness                  betweenness, closeness with length 1/weight (strong ties short)
    hub, authority                            HITS; sum to 1, self-loops left out (R's hub_score: max 1, loops kept)
    stress                                    shortest paths through the node (Shimbel)
    subgraph_centrality                       Estrada: closed walks through the node
    laplacian_centrality                      Laplacian centrality (Qi et al.): energy lost without it
    component, strongcomponent                component index (0 = largest)

Commands: louvainClusters, modularity, diameter, radius, averagePathLength,
averageClustering, graphStats, recompute; kCore, egoNetwork, giantComponent,
intraEdges, interEdges, mutualEdges, groupsOfSize, showOnly, showAll;
shortestPath, heatMap, paint.
"""
import math

import numpy as np

from . import colors, igr
from .algorithms import _betweenness_edges, _betweenness_nodes, _nx, to_networkx
from .provenance import describe, sparkline
from .model import EDGE, INT, NODE, Edge, Field, GSet, GuessError, Node, degree_of, density_of, elements_of, note

# --------------------------------------------------------------------------
# arrays
# --------------------------------------------------------------------------



def _plural(word):
    """community -> communities, cluster -> clusters."""
    return word[:-1] + "ies" if word.endswith("y") and word[-2:-1] not in "aeiou" else word + "s"

def _arrays(graph, directed=None, weighted=True):
    """(nodes, src, dst, weight, directed?) with undirected edges doubled when
    the graph is treated as directed; self-loops dropped; weights all 1 unless weighted."""
    nodes = graph._nodes_list()
    idx = {n._id: i for i, n in enumerate(nodes)}
    edges = [e for e in graph._edges_list() if e._n1 is not e._n2]
    if directed is None:
        directed = any(e._directed for e in edges)
    s, t, w = [], [], []
    for e in edges:
        a, b = idx[e._n1._id], idx[e._n2._id]
        wt = _weight(e) if weighted else 1.0
        s.append(a); t.append(b); w.append(wt)
        if not directed or not e._directed:
            s.append(b); t.append(a); w.append(wt)
    return (nodes, np.array(s, np.intp), np.array(t, np.intp), np.array(w, float), directed)


def _weight(e):
    v = e._vals.get("weight", 1.0)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    return v if math.isfinite(v) else 1.0


def _power(step, n, tol=1e-10, max_iter=1000):
    x = np.full(n, 1.0 / n)
    for _ in range(max_iter):
        nx_ = step(x)
        if np.abs(nx_ - x).sum() < n * tol:
            return nx_
        x = nx_
    return x


def _pagerank(graph, alpha=0.85, weighted=False):
    nodes, s, t, w, _d = _arrays(graph, weighted=weighted)
    n = len(nodes)
    if n == 0:
        return {}
    w = np.abs(w)
    out = np.bincount(s, w, n)
    dangling = out == 0
    share = np.divide(w, out[s], out=np.zeros_like(w), where=out[s] > 0)

    def step(x):
        y = alpha * np.bincount(t, x[s] * share, n)
        y += (alpha * x[dangling].sum() + 1 - alpha) / n
        return y
    return dict(zip(nodes, _power(step, n).tolist()))


def _hits(graph, weighted=False):
    nodes, s, t, w, _d = _arrays(graph, weighted=weighted)
    n = len(nodes)
    if n == 0:
        return {}, {}
    w = np.abs(w)
    h = np.full(n, 1.0 / n)
    for _ in range(1000):
        a = np.bincount(t, w * h[s], n)
        a /= a.sum() or 1
        h2 = np.bincount(s, w * a[t], n)
        h2 /= h2.sum() or 1
        if np.abs(h2 - h).sum() < n * 1e-10:
            h = h2
            break
        h = h2
    a = np.bincount(t, w * h[s], n)
    a /= a.sum() or 1
    return dict(zip(nodes, h.tolist())), dict(zip(nodes, a.tolist()))


def _eigenvector(graph, weighted=False):
    """Eigenvector centrality (in-links for directed graphs), as networkx's
    eigenvector_centrality: power iteration on A^T + I, unit length."""
    nodes, s, t, w, _d = _arrays(graph, weighted=weighted)
    n = len(nodes)
    if n == 0:
        return {}
    w = np.abs(w)
    x = np.full(n, 1.0 / n)
    for _ in range(1000):
        y = x + np.bincount(t, w * x[s], n)
        y /= np.linalg.norm(y) or 1
        if np.abs(y - x).sum() < n * 1e-8:
            x = y
            break
        x = y
    return dict(zip(nodes, x.tolist()))


# --------------------------------------------------------------------------
# hop distances (undirected), in blocks of sources
# --------------------------------------------------------------------------

def _csr(graph):
    from .layouts import _Snapshot
    snap = _Snapshot(graph)
    return snap


def _distance_stats(graph):
    """Per node: eccentricity, reachable count, sum of distances, harmonic sum."""
    if igr.module():
        return igr.distance_stats(graph)
    from .layouts import _bfs_hops
    snap = _csr(graph)
    n = snap.n
    indptr, ind = snap.csr
    ecc = np.zeros(n, np.int64)
    reach = np.zeros(n, np.int64)
    total = np.zeros(n, np.int64)
    harm = np.zeros(n)
    block = max(1, 4_000_000 // max(n, 1))
    for b0 in range(0, n, block):
        src = np.arange(b0, min(n, b0 + block))
        D = _bfs_hops(indptr, ind, n, src).astype(np.int64)
        ok = D > 0
        ecc[src] = np.where(ok, D, 0).max(1)
        reach[src] = ok.sum(1)
        total[src] = np.where(ok, D, 0).sum(1)
        harm[src] = np.where(ok, 1.0 / np.where(ok, D, 1), 0).sum(1)
    return snap.nodes, ecc, reach, total, harm


def _closeness(graph):
    nodes, _ecc, reach, total, _h = _distance_stats(graph)
    n = len(nodes)
    out = {}
    for i, nd in enumerate(nodes):
        r, tot = int(reach[i]), int(total[i])
        # networkx's closeness_centrality (Wasserman-Faust scaling for disconnected graphs)
        out[nd] = 0.0 if tot == 0 or n < 2 else (r / tot) * (r / (n - 1))
    return out


def _dir_closeness(graph, mode):
    """igraph's closeness(mode=, normalized=True): the nodes reached (out) or
    reaching it (in), over their total distance; 0 when there are none."""
    if igr.module():
        I = igr.IG(graph, directed=None)
        return I.node_values([0.0 if x != x else float(x) for x in I.G.closeness(mode=mode, normalized=True)])
    nx = _nx()
    G = to_networkx(graph)
    # networkx measures distances to the node (in); wf_improved=False keeps reachable nodes only
    return dict(nx.closeness_centrality(G if mode == "in" or not G.is_directed() else G.reverse(),
                                        wf_improved=False))


def _harmonic(graph):
    nodes, _e, _r, _t, harm = _distance_stats(graph)
    return dict(zip(nodes, harm.tolist()))


def _eccentricity(graph):
    nodes, ecc, *_ = _distance_stats(graph)
    return dict(zip(nodes, ecc.tolist())), INT


def _clustering(graph):
    if igr.module():
        return igr.clustering(graph)
    nx = _nx()
    return dict(nx.clustering(to_networkx(graph, directed=False)))


def _triangles(graph):
    if igr.module():
        return igr.triangles(graph), INT
    nx = _nx()
    return dict(nx.triangles(to_networkx(graph, directed=False))), INT


def _coreness(graph):
    if igr.module():
        return igr.coreness(graph), INT
    nx = _nx()
    G = to_networkx(graph, directed=False)
    G.remove_edges_from(list(nx.selfloop_edges(G)))
    return dict(nx.core_number(G)), INT


def _strength(graph):
    out = {n: 0.0 for n in graph._nodes_list()}
    for e in graph._edges_list():
        w = _weight(e)
        out[e._n1] += w
        out[e._n2] += w
    return out


def _dir_strength(graph, incoming):
    """In- or out-strength: weights of the edges arriving at / leaving each
    node; an undirected edge counts both ways (as getInEdges/getOutEdges)."""
    out = {n: 0.0 for n in graph._nodes_list()}
    for e in graph._edges_list():
        w = _weight(e)
        out[e._n2 if incoming else e._n1] += w
        if not e._directed and e._n1 is not e._n2:
            out[e._n1 if incoming else e._n2] += w
    return out


def _distance_graph(graph):
    """networkx graph whose edge attribute dist is 1/weight, so strong ties are
    short (passing and communication networks). Parallel edges add up; edges
    with weight <= 0 are no tie."""
    nx = _nx()
    edges = graph._edges_list()
    directed = any(e._directed for e in edges)
    G = nx.DiGraph() if directed else nx.Graph()
    G.add_nodes_from(graph._nodes_list())
    for e in edges:
        w = _weight(e)
        if w <= 0 or e._n1 is e._n2:
            continue
        for a, b in [(e._n1, e._n2)] + ([(e._n2, e._n1)] if directed and not e._directed else []):
            G.add_edge(a, b, w=G.get_edge_data(a, b, {}).get("w", 0.0) + w)
    for _a, _b, d in G.edges(data=True):
        d["dist"] = 1.0 / d["w"]
    return G


def _wbetweenness(graph):
    return igr.nx_betweenness(_distance_graph(graph), weight="dist", normalized=True)


def _wbetweenness_edges(graph):
    """Edge betweenness with length 1/weight, raw counts like the edge field betweenness;
    an undirected edge in a directed graph adds both of its arcs."""
    G = _distance_graph(graph)
    vals = igr.nx_betweenness(G, weight="dist", edges=True)
    out = {}
    for e in graph._edges_list():
        a, b = e._n1, e._n2
        if not G.is_directed():
            out[e] = vals.get((a, b)) or vals.get((b, a)) or 0.0
        else:
            out[e] = vals.get((a, b), 0.0) + (0.0 if e._directed else vals.get((b, a), 0.0))
    return out


def _wcloseness(graph):
    from . import ergmkernel
    ig = igr.module()
    if ig is None and ergmkernel.paths_backend() is None:
        return _nx().closeness_centrality(_distance_graph(graph), distance="dist")
    # _distance_graph from arrays: weights <= 0 and self-loops dropped, parallel arcs summed
    nodes = graph._nodes_list()
    n = len(nodes)
    idx = {v._id: i for i, v in enumerate(nodes)}
    edges = graph._edges_list()
    directed = any(e._directed for e in edges)
    edges = [e for e in edges if e._n1 is not e._n2 and _weight(e) > 0]
    w = np.array([_weight(e) for e in edges])
    a = np.fromiter((idx[e._n1._id] for e in edges), np.int64, len(edges))
    b = np.fromiter((idx[e._n2._id] for e in edges), np.int64, len(edges))
    if directed:
        back = ~np.fromiter((e._directed for e in edges), bool, len(edges))
        a, b, w = np.concatenate([a, b[back]]), np.concatenate([b, a[back]]), np.concatenate([w, w[back]])
    else:
        a, b = np.minimum(a, b), np.maximum(a, b)
    keys, inv = np.unique(a * n + b, return_inverse=True)
    dist = 1.0 / np.bincount(inv, w)
    ka, kb = keys // max(n, 1), keys % max(n, 1)
    # Dijkstra towards each node: arcs reversed (undirected: both ways)
    r = ergmkernel.paths_sweep(n, kb, ka, dist) if directed else \
        ergmkernel.paths_sweep(n, np.concatenate([kb, ka]), np.concatenate([ka, kb]), np.concatenate([dist, dist]))
    if r is not None:
        reach, tot = r[0], r[1]
        val = np.where(reach > 0, reach / np.where(tot > 0, tot, 1.0) * reach / max(n - 1, 1), 0.0)
        return dict(zip(nodes, val.tolist()))
    H = ig.Graph(n=n, edges=np.stack([ka, kb], 1).tolist(), directed=directed)
    clo = np.array(H.closeness(mode="in", weights=dist.tolist(), normalized=False), float)
    if directed:
        reach = np.array(H.neighborhood_size(order=n, mode="in"), float) - 1
    else:
        comp = H.connected_components()
        reach = np.array(comp.sizes(), float)[np.array(comp.membership, np.int64)] - 1 if n else np.zeros(0)
    # networkx (wf_improved): (reach / total distance) * reach / (n - 1); 0 when nothing is reached
    val = np.where(reach > 0, np.nan_to_num(clo) * reach ** 2 / max(n - 1, 1), 0.0)
    return dict(zip(nodes, val.tolist()))


def _stress(graph):
    """Shimbel's stress: how many shortest paths (hops, following direction)
    between other nodes pass through each node; each unordered pair counted
    once in an undirected graph. The compiled kernel counts in doubles: exact
    below 2^53 (9e15), relative error ~1e-15 above, where Python's ints stay exact."""
    from . import ergmkernel
    nodes, a, b = ergmkernel.graph_arcs(graph)
    r = ergmkernel.paths_sweep(len(nodes), a, b, stress=True)
    if r is None:
        return _stress_py(graph)
    half = 1 if any(e._directed for e in graph._edges_list()) else 2
    return {v: int(x) // half for v, x in zip(nodes, r[3].tolist())}, INT


def _stress_py(graph):
    G = to_networkx(graph)
    stress = dict.fromkeys(G, 0)
    for s in G:
        sigma, dist, order, preds = {s: 1}, {s: 0}, [s], {s: []}
        for v in order:                      # BFS; order grows while we walk it
            for w in G.successors(v) if G.is_directed() else G.neighbors(v):
                if w not in dist:
                    dist[w], sigma[w], preds[w] = dist[v] + 1, 0, []
                    order.append(w)
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    preds[w].append(v)
        below = dict.fromkeys(order, 0)      # shortest paths from v to the nodes after it
        for w in reversed(order):
            for v in preds[w]:
                below[v] += 1 + below[w]
            if w is not s:
                stress[w] += sigma[w] * below[w]
    half = 1 if G.is_directed() else 2
    return {v: x // half for v, x in stress.items()}, INT


def _subgraph_centrality(graph):
    nx = _nx()
    G = to_networkx(graph, directed=False)
    G.remove_edges_from(list(nx.selfloop_edges(G)))
    return nx.subgraph_centrality(G)


def _laplacian(graph):
    """Laplacian centrality (Qi et al. 2012): the share of the graph's
    Laplacian energy, sum of d_i^2 + sum over ordered pairs of w_ij^2, lost
    when the node is removed. Weighted (parallel edges add up), direction
    ignored. numpy only, as networkx's version needs scipy."""
    nodes = graph._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    W = np.zeros((len(nodes), len(nodes)))
    for e in graph._edges_list():
        if e._n1 is not e._n2:
            a, b = idx[e._n1], idx[e._n2]
            W[a, b] += _weight(e)
            W[b, a] = W[a, b]
    d, W2 = W.sum(1), W ** 2
    energy = (d ** 2).sum() + W2.sum()
    # energy without node v: its neighbors lose w_iv from their degree, and its pairs vanish
    rest = (d ** 2).sum() - 2 * (W @ d) + W2.sum(0) - d ** 2 + W2.sum() - 2 * W2.sum(0)
    drop = (energy - rest) / energy if energy else np.zeros(len(nodes))
    return dict(zip(nodes, drop.tolist()))


def _components(graph, strong=False):
    if igr.module():
        return igr.components(graph, strong), INT
    nx = _nx()
    if strong:
        comps = nx.strongly_connected_components(to_networkx(graph, directed=True))
    else:
        comps = nx.connected_components(to_networkx(graph, directed=False))
    comps = sorted(comps, key=lambda c: (-len(c), min(n._id for n in c)))
    return {n: i for i, c in enumerate(comps) for n in c}, INT


def _degrank(graph):
    """Degree rank (JUNG DegreeDistributionRanker): each node's share of all
    edge ends, so the values sum to 1."""
    deg = {n: degree_of(n) for n in graph._nodes_list()}
    total = sum(deg.values()) or 1
    return {n: d / total for n, d in deg.items()}


def _rwbetweenness(graph):
    """Random-walk (current-flow) betweenness, Newman 2005: the expected number
    of times a random walk between two nodes passes through each node, averaged
    over pairs, per connected component (direction and weights ignored)."""
    snap = _csr(graph)
    out = {n: 0.0 for n in snap.nodes}
    pairs = snap.pairs
    for comp in snap.components:
        k = len(comp)
        if k < 3:
            continue
        if k > 3000:
            raise GuessError("rwbetweenness inverts an n x n matrix; this component has more than 3000 nodes")
        pos = {v: i for i, v in enumerate(comp)}
        inside = [(pos[a], pos[b]) for a, b in pairs.tolist() if a in pos and b in pos]
        L = np.zeros((k, k))
        for a, b in inside:
            L[a, b] -= 1
            L[b, a] -= 1
            L[a, a] += 1
            L[b, b] += 1
        V = np.zeros((k, k))
        V[:-1, :-1] = np.linalg.inv(L[:-1, :-1])     # potentials; the last node is ground
        contrib = np.zeros(k)
        for a, b in inside:
            d = V[a] - V[b]                           # current on edge (a, b) for pair (s, t) = |d_s - d_t|
            srt = np.sort(d)
            total = float((srt * (2 * np.arange(k) - (k - 1))).sum())   # sum over all pairs s < t
            for i in (a, b):
                # pairs where i is an endpoint count separately (as 1)
                contrib[i] += 0.5 * (total - float(np.abs(d[i] - d).sum()))
        b = (contrib + (k - 1)) / (k * (k - 1) / 2)
        for v, i in pos.items():
            out[snap.nodes[v]] = float(b[i])
    return out


LAZY = {
    "pagerank": _pagerank,
    "hub": lambda g: _hits(g)[0],
    "authority": lambda g: _hits(g)[1],
    "eigenvector": _eigenvector,
    "wpagerank": lambda g: _pagerank(g, weighted=True),
    "whub": lambda g: _hits(g, weighted=True)[0],
    "wauthority": lambda g: _hits(g, weighted=True)[1],
    "weigenvector": lambda g: _eigenvector(g, weighted=True),
    "closeness": _closeness,
    "harmonic": _harmonic,
    "incloseness": lambda g: _dir_closeness(g, "in"),
    "outcloseness": lambda g: _dir_closeness(g, "out"),
    "eccentricity": _eccentricity,
    "clustering": _clustering,
    "triangles": _triangles,
    "coreness": _coreness,
    "strength": _strength,
    "instrength": lambda g: _dir_strength(g, True),
    "outstrength": lambda g: _dir_strength(g, False),
    "wbetweenness": _wbetweenness,
    "wcloseness": _wcloseness,
    "stress": _stress,
    "subgraph_centrality": _subgraph_centrality,
    "laplacian_centrality": _laplacian,
    "component": _components,
    "strongcomponent": lambda g: _components(g, strong=True),
    "betweenness": _betweenness_nodes,
    # the 2006 manual's names
    "degrank": _degrank,
    "hits": lambda g: _hits(g)[1],             # JUNG's HITS ranker: authority scores
    "rwbetweenness": _rwbetweenness,
    "knn": lambda g: igr.knn(g),
}


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def install(session):
    g = session.graph
    for name, fn in LAZY.items():
        g.lazy_fields[(NODE, name)] = fn
    g.lazy_fields[(EDGE, "betweenness")] = _betweenness_edges
    g.lazy_fields[(EDGE, "wbetweenness")] = _wbetweenness_edges

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def _node(x, what="node"):
        if isinstance(x, Node):
            return x
        if isinstance(x, str) and x in g._nodes:
            return g._nodes[x]
        raise GuessError(f"{what} should be a node, got {x!r}")

    def partition(groups, label):
        groups = sorted((list(c) for c in groups), key=lambda c: (-len(c), min(n._id for n in c)))
        return GSet((GSet(sorted(c, key=lambda n: n._id), f"{label} {i}") for i, c in enumerate(groups)),
                    f"{len(groups)} {_plural(label)}")

    @cmd
    def recompute(*fields):
        """Computed fields (betweenness, pagerank, component, ...) recalculate
        themselves when read after the graph has changed, so this is rarely
        needed: recompute(pagerank, ...) forces it now (e.g. for a field you
        had overwritten, which then follows the graph again); recompute() redoes
        every computed field that has been used so far."""
        names = [f.name if isinstance(f, Field) else str(f) for f in fields]
        if not names:
            names = [name for (kind, name) in g.lazy_fields
                     if name in (g.node_schema if kind == NODE else g.edge_schema)]
        for name in names:
            done = False
            for kind, schema in ((NODE, g.node_schema), (EDGE, g.edge_schema)):
                fn = g.lazy_fields.get((kind, name))
                if fn is None:
                    continue
                done = True
                if name in schema:
                    values = fn(g)
                    if isinstance(values, tuple):
                        values = values[0]
                    f = schema[name]
                    for elem in (g._nodes_list() if kind == NODE else g._edges_list()):
                        f.set(elem, values.get(elem, f.default))
                    f.lazy_at = g._version          # follows the graph again
                else:
                    g._lazy_field(kind, name)
            if not done:
                raise GuessError(f"'{name}' is not a computed field")

    # ---- communities ------------------------------------------------------
    @cmd
    def louvainClusters(resolution=1.0, seed=0, name="louvain_class", directed=False, weight=None):
        """Find communities by Louvain modularity optimization (Gephi's
        Modularity statistic), store each node's community
        in a field (0 = largest) and return the communities.
        louvainClusters() >> color colors by them.

        Arguments:
            resolution  above 1 gives more, smaller communities; below 1 fewer,
                        larger ones
            seed        random seed; None varies the result between runs
            name        the node field that gets each node's community number
            directed    true optimizes directed modularity (Leicht and Newman
                        2008, Dugue and Perez's Louvain, as networkx's
                        louvain_communities on a directed graph): a tie
                        from a node with many out-ties to one with many
                        in-ties is expected, so counts less
            weight      an edge field of tie strengths (default: unweighted,
                        every edge 1)"""
        if not g._nodes:
            return GSet(annotation="no communities")
        wname = igr.weight_name(g, weight, "louvainClusters")
        fast = None if directed else igr.louvain_graph(g, float(resolution), seed, weight=wname)  # igraph straight from the graph
        if fast:
            comms, modularity = fast
        else:
            nx = _nx()
            G = _weighted_nx(g, bool(directed), wname)
            comms = igr.louvain(G, weight=wname and "weight", resolution=float(resolution), seed=seed)
            modularity = lambda parts: nx.community.modularity(G, parts, weight=wname and "weight",
                                                               resolution=float(resolution))
        out = partition(comms, "community")
        f = g.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True          # group ids, not quantities
        for i, c in enumerate(out):
            for n in c:
                f.set(n, i)
        q = modularity([set(c) for c in out])
        note(f"modularity {q:.4f} ({igr.weight_note(wname)}): {len(out)} communities")
        return out

    def _groups(parts, who):
        """A list of groups of nodes (nodes or names) as sets of nodes."""
        return [{_node(x if isinstance(x, Node) else str(x), f"{who}: a group's member") for x in c} for c in parts]

    def _covers(sets):
        return sum(map(len, sets)) == len(set().union(*sets)) == len(g._nodes)

    @cmd
    def isPartition(groups):
        """Whether groups of nodes split the graph: every node in exactly one
        group (networkx's is_partition). A node field always does.

        Arguments:
            groups  a list of groups of nodes (nodes or names), e.g. what a
                    *Clusters command returns

        Example: isPartition([{"a", "b"}, {"c"}])"""
        try:
            return _covers(_groups(groups, "isPartition"))
        except (GuessError, TypeError):
            return False

    @cmd
    def modularity(field, resolution=1.0, twoMode=None, weight=None, directed=False):
        """The modularity Q of the partition given by a node field, e.g.
        modularity(dept), modularity(louvain_class), or by a list of groups
        of nodes that holds every node once.

        Arguments:
            field       the node field whose values define the groups, or a
                        list of groups of nodes (nodes or names)
            resolution  weighs the expected edges as in louvainClusters: above
                        1 favors smaller communities
            twoMode     a node field marking the two sides of a two-mode
                        network; gives Barber's bipartite modularity Q_B
                        instead (only links across the sides are expected;
                        weighted by the weight= field). Default: ordinary
                        modularity
            weight      an edge field of tie strengths (default: unweighted,
                        every edge 1)
            directed    true gives Leicht and Newman's directed modularity
                        (networkx's on a directed graph): the expected ties
                        from i to j are out-degree(i) in-degree(j) / m.
                        Undirected edges count both ways. Default: direction
                        ignored

        Example: modularity([{"a", "b"}, {"c", "d"}])"""
        nx = _nx()
        wname = igr.weight_name(g, weight, "modularity")
        if isinstance(field, (list, tuple)) and not isinstance(field, Field):
            sets = _groups(field, "modularity")
            if not _covers(sets):
                raise GuessError("modularity: the groups should hold every node exactly once (see isPartition)")
        elif not isinstance(field, Field) or field.kind != NODE:
            raise GuessError("modularity needs a node field, e.g. modularity(dept), or a list of groups of nodes")
        else:
            sets = None
        if twoMode is not None:
            if sets is not None:
                raise GuessError("modularity: twoMode= needs a node field")
            from .twomode import barber_q, two_mode
            R, C, M, _f, _s = two_mode(g, twoMode, None, wname, "modularity")
            return barber_q(M, [field.get(n) for n in R], [field.get(n) for n in C])
        G = _weighted_nx(g, bool(directed), wname)
        if sets is None:
            groups = {}
            for n in g._nodes_list():
                groups.setdefault(field.get(n), set()).add(n)
            sets = list(groups.values())
        if G.number_of_edges() == 0:
            return 0.0
        return nx.community.modularity(G, sets, weight=wname and "weight", resolution=float(resolution))

    # ---- whole-graph statistics -------------------------------------------
    def dist():
        nodes, ecc, reach, total, _h = _distance_stats(g)
        return nodes, ecc, reach, total

    def path_graph(directed, weight, who):
        """(igraph Graph, edge lengths or None) for the directed= and weight= options."""
        from .model import as_field
        I = igr.IG(g, directed=None if directed else False)
        if weight is None:
            return I, None
        wf = as_field(g, weight, f"{who}'s weight=", (EDGE,))
        lengths = []
        for es in I.pairs:
            try:
                x = min(float(wf.get(e)) for e in es)       # parallel edges: the shortest
            except (TypeError, ValueError):
                raise GuessError(f"{who}: {wf.name} has values that aren't numbers") from None
            if not x >= 0:
                raise GuessError(f"{who}: weight= lengths should be 0 or more, got {x}")
            lengths.append(x)
        return I, lengths

    @cmd
    def diameter(directed=False, weight=None):
        """The longest shortest path between any two connected nodes.
        Hidden nodes and edges count too, as in every measure: after
        showTime(...), run it inside with shownOnly(): ... to measure what is
        shown.

        Arguments:
            directed  true follows edge direction (R's diameter() does by
                      default); default: ignore it
            weight    an edge field read as each edge's length (R's weights=);
                      default: hops"""
        if directed or weight is not None:
            I, w = path_graph(directed, weight, "diameter")
            if not I.G.ecount():
                return 0
            d = I.G.diameter(directed=bool(directed), unconn=True, weights=w)
            return int(d) if w is None else float(d)
        _n, ecc, _r, _t = dist()
        return int(ecc.max()) if len(ecc) else 0

    @cmd
    def radius(directed=False):
        """The smallest eccentricity among nodes with at least one neighbor.

        Arguments:
            directed  true uses each node's out-eccentricity (outEccentricity,
                      networkx's radius of a directed graph); default: ignore
                      direction"""
        ecc = np.array(list(outEccentricity(None).values()), np.int64) if directed else dist()[1]
        ecc = ecc[ecc > 0]
        return int(ecc.min()) if len(ecc) else 0

    @cmd
    def outEccentricity(name="out_eccentricity"):
        """Each node's out-eccentricity: the most hops it takes to reach a node
        it can reach, following edge direction (networkx's eccentricity of a
        directed graph; the eccentricity field ignores direction). Undirected
        edges go both ways; unreachable nodes are left out, so take it on a
        strongly connected graph to match networkx. Stored in a node field
        and returned.

        Arguments:
            name  the node field to store it in (None: return a dict, store
                  nothing)

        Example: outEccentricity() >> color"""
        I = igr.IG(g, directed=None)
        vals = dict(zip(I.nodes, (int(x) for x in I.G.eccentricity(mode="out"))))
        if name is None:
            return vals
        f = g.addNodeField(str(getattr(name, "name", name)), INT, 0)
        for v, x in vals.items():
            f.set(v, x)
        return f

    @cmd
    def averagePathLength(directed=False, weight=None, samples=None, seed=0, approx=False):
        """Mean shortest-path length over all connected pairs (R's
        mean_distance). Hidden nodes and edges count too, as in every measure: after
        showTime(...), run it inside with shownOnly(): ... to measure what is
        shown.

        Arguments:
            directed  true follows edge direction, over ordered pairs (R's
                      mean_distance() does by default); default: ignore it
            weight    an edge field read as each edge's length (R's weights=);
                      default: hops
            samples   estimate it from the paths out of this many random
                      nodes (for graphs too big for every pair); default:
                      every node, exact
            seed      the same seed picks the same nodes (or hash, with approx)
            approx    true estimates it from every node with HyperANF (Boldi,
                      Rosa, Vigna 2011): ~1% error, seconds at 100,000
                      nodes; hops only

        Example: averagePathLength(samples=300)"""
        if approx:
            if weight is not None:
                raise GuessError("averagePathLength: approx=true counts hops; leave out weight=")
            from .snaptime import hyperanf
            I, _w = path_graph(directed, None, "averagePathLength")
            a = np.asarray(I.G.get_edgelist(), np.int64).reshape(-1, 2)
            src, dst = (a[:, 0], a[:, 1]) if I.directed else (np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 0]])
            c = np.asarray(hyperanf(len(I.nodes), src, dst, seed=int(seed)))
            return float(np.arange(1, len(c)) @ c[1:] / c[1:].sum()) if c[1:].sum() else 0.0
        if samples is not None and int(samples) < len(g._nodes):
            if int(samples) < 1:
                raise GuessError("averagePathLength: samples should be at least 1")
            I, w = path_graph(directed, weight, "averagePathLength")
            import random
            src = random.Random(seed).sample(range(len(I.nodes)), int(samples))
            D = np.array(I.G.distances(source=src, weights=w, mode="out" if directed else "all"), float)
            D[np.arange(len(src)), src] = np.inf             # a node's distance to itself isn't a pair
            D = D[np.isfinite(D)]
            return float(D.mean()) if len(D) else 0.0
        if directed or weight is not None:
            I, w = path_graph(directed, weight, "averagePathLength")
            if not I.G.ecount():
                return 0.0
            return float(I.G.average_path_length(directed=bool(directed), unconn=True, weights=w))
        _n, _e, reach, total = dist()
        pairs = int(reach.sum())
        return float(total.sum()) / pairs if pairs else 0.0

    @cmd
    def distances(source=None, target=None, directed=False, weight=None, name="geodesic"):
        """Shortest-path lengths (R's distances(g, v=, to=)): between two
        nodes, a number (None when there is no path); from one node to every
        node (or from every node to one), stored in a node field and returned;
        with no nodes, every pair, as a matrix (m.at(a, b), m.row(v),
        m.show()). Unreachable pairs have no value. For the straight-line
        distance on screen, see distance().

        Arguments:
            source    the node to start from (default: every node)
            target    the node to end at (default: every node)
            directed  true follows edge direction (out from source); default:
                      ignore it, as R's distances() does
            weight    an edge field read as each edge's length; default: hops
            name      the node field for one node's distances

        Example: distances(v1) >> color"""
        I, w = path_graph(directed, weight, "distances")
        src = None if source is None else [I.vid(_node(source, "source"))]
        dst = None if target is None else [I.vid(_node(target, "target"))]
        D = np.array(I.G.distances(source=src, target=dst, weights=w, mode="out"), float)
        if src is not None and dst is not None:
            d = D[0, 0]
            return None if not math.isfinite(d) else (int(d) if w is None else float(d))
        if src is None and dst is None:
            from .communication import NodeMatrix
            return NodeMatrix(session, I.nodes, D, "shortest-path distances" if w is not None else "hop distances")
        vec = D[0] if src is not None else D[:, 0]
        f = g.addNodeField(str(getattr(name, "name", name)), "DOUBLE" if w is not None else INT, None)
        for v, d in zip(I.nodes, vec.tolist()):
            f.set(v, (d if w is not None else int(d)) if math.isfinite(d) else None)
        return f

    @cmd
    def hasPath(source, target, directed=False):
        """Whether a path joins two nodes (networkx's has_path).

        Arguments:
            source    the node to start from (a node or its name)
            target    the node to reach
            directed  true follows edge direction; default: ignore it

        Example: hasPath(v1, v5)"""
        return distances(source, target, directed=directed) is not None

    @cmd
    def degreeHeterogeneity(field="degree"):
        """The degree heterogeneity <k^2>/<k>^2: 1 when every node has the same
        degree, large for hubs (scale-free networks); the epidemic threshold
        and the friendship paradox scale with it.

        Arguments:
            field  a numeric node field: degree, indegree, outdegree, strength
                   or your own

        Example: degreeHeterogeneity()"""
        from .model import as_field
        f = as_field(g, field, "degreeHeterogeneity", (NODE,))
        try:
            ks = np.array([float(f.get(n)) for n in g._nodes_list()])
        except (TypeError, ValueError):
            raise GuessError(f"degreeHeterogeneity: {f.name} has values that aren't numbers") from None
        if not len(ks) or not ks.mean():
            raise GuessError(f"degreeHeterogeneity: {f.name} is 0 everywhere")
        return float((ks ** 2).mean() / ks.mean() ** 2)

    @cmd
    def edgeBetweenness(directed=False, weight=None, name="edge_betweenness", normalized=False):
        """How many shortest paths run through each edge (R's
        edge_betweenness), stored in an edge field and returned. weight= is
        read as each edge's length, as R does; the edge field wbetweenness
        instead reads weight as strength (length 1/weight). Repeated edges
        between two nodes count as one, the shortest, and each gets its
        pair's value.

        Arguments:
            directed    true follows edge direction; default: ignore it
            weight      an edge field read as each edge's length; default: hops
            name        the edge field to store the counts in
            normalized  true divides by the number of node pairs, n(n-1)/2
                        (n(n-1) directed), as networkx's
                        edge_betweenness_centrality does; default: raw counts

        Example: edgeBetweenness(weight=weight) >> width"""
        I, w = path_graph(directed, weight, "edgeBetweenness")
        vals = I.G.edge_betweenness(directed=bool(directed), weights=w)
        n = len(I.nodes)
        if normalized and n > 1:
            vals = [v / (n * (n - 1) / (1 if directed else 2)) for v in vals]
        f = g.addEdgeField(str(getattr(name, "name", name)), "DOUBLE", None)
        for es, v in zip(I.pairs, vals):
            for e in es:
                f.set(e, float(v))
        return f

    @cmd
    def degreeDistribution(field="degree", cumulative=False, bins=None, linear=False):
        """The share of nodes with each degree, as a list: p[k] for k = 0 up
        to the largest degree (R's degree_distribution; plotFrequency draws
        it). A self-loop adds 2 to the degree, as in R.

        Arguments:
            field       a node field of whole numbers: degree, indegree,
                        outdegree or your own
            cumulative  true gives the share with at least k instead
            bins        a number of log-spaced bins from 1 to the largest
                        degree + 1: returns {"bins": their edges, "mids":
                        their midpoints (to plot against), "density": the
                        density in each}, as numpy.histogram(k,
                        numpy.logspace(0, log10(kmax + 1), bins + 1),
                        density=True) gives them (degree 0 is left out)
            linear      true makes the bins evenly spaced from 0 to the
                        largest degree + 1 instead (numpy.linspace; degree 0
                        is in)

        Example: degreeDistribution(bins=15)["density"]"""
        from .model import as_field
        f = as_field(g, field, "degreeDistribution", (NODE,))
        ks = [f.get(n) for n in g._nodes_list()]
        if not ks:
            return []
        if any(not isinstance(k, (int, float)) or isinstance(k, bool) or k < 0 or k != int(k) for k in ks):
            raise GuessError(f"degreeDistribution: {f.name} should hold whole numbers of at least 0")
        if bins is not None:
            if cumulative:
                raise GuessError("degreeDistribution: bins= gives densities, not a cumulative share")
            if int(bins) < 1:
                raise GuessError("degreeDistribution: bins should be 1 or more")
            edges = (np.linspace(0, max(ks) + 1, int(bins) + 1) if linear else
                     np.logspace(0, np.log10(max(ks) + 1), int(bins) + 1))
            dens = np.histogram(ks, edges, density=True)[0]
            return {"bins": edges.tolist(), "mids": (edges[1:] - np.diff(edges) / 2).tolist(),
                    "density": np.nan_to_num(dens).tolist()}
        p = np.bincount(np.array(ks, np.int64)) / len(ks)
        return (p[::-1].cumsum()[::-1] if cumulative else p).tolist()

    @cmd
    def neighborMean(field, name=None):
        """Each node's mean of a node field over its neighbors (direction
        ignored, each neighbor once, missing values skipped), stored in a
        node field and returned; None for nodes with no neighbor values. The
        field knn is this for degree.

        Arguments:
            field  a numeric node field, e.g. age
            name   the node field to store it in (default: neighbor_<field>)

        Example: neighborMean(age) >> color"""
        from .model import as_field
        f = as_field(g, field, "neighborMean", (NODE,))
        out = g.addNodeField(str(getattr(name, "name", name)) if name is not None else f"neighbor_{f.name}",
                             "DOUBLE", None)
        vals = {}
        for v in g._nodes_list():
            xs = [f.get(u) for u in {e.opposite(v) for e in v._inc.values()} - {v}]
            try:
                xs = [float(x) for x in xs if x is not None]
            except (TypeError, ValueError):
                raise GuessError(f"neighborMean: {f.name} has values that aren't numbers") from None
            vals[v] = sum(xs) / len(xs) if xs else None
        for v, x in vals.items():
            out.set(v, x)
        return out

    @cmd
    def averageClustering(directed=False):
        """The mean local clustering coefficient (nodes with fewer than two
        neighbors count as 0).

        Arguments:
            directed  true: Fagiolo's (2007) directed clustering, which counts
                      every directed triangle a node is in (the SAND book's
                      clust_coef_dir); default: direction ignored"""
        if directed:
            nx = _nx()
            G = to_networkx(g, directed=True)
            G.remove_edges_from(list(nx.selfloop_edges(G)))
            return nx.average_clustering(G) if G.number_of_nodes() else 0.0
        if igr.module():
            return igr.simple_undirected(g).transitivity_avglocal_undirected(mode="zero") if g._nodes else 0.0
        nx = _nx()
        G = to_networkx(g, directed=False)
        return nx.average_clustering(G) if G.number_of_nodes() else 0.0

    @cmd
    def graphStats():
        """Print a summary: size, density, degree, components, diameter, average
        path length, clustering, transitivity, degree assortativity, reciprocity
        (directed edges) and (if computed) modularity."""
        nn, ne = len(g._nodes), len(g._edges)
        directed = sum(e._directed for e in g._edges_list())
        comps = _components(g)[0]
        ncomp = len(set(comps.values()))
        giant = max((list(comps.values()).count(c) for c in set(comps.values())), default=0)
        nodes, ecc, reach, total = dist()
        lines = [
            f"nodes            {nn}",
            f"edges            {ne}" + (f" ({directed} directed)" if directed else ""),
            f"density          {density_of(g._edges_list(), nn):.4f}",
            f"average degree   {(2 * ne / nn if nn else 0):.3f}",
            f"degrees          {sparkline([degree_of(n) for n in g._nodes_list()])} (0 to {max((degree_of(n) for n in g._nodes_list()), default=0)})",
            f"components       {ncomp} (largest {giant} nodes)",
            f"diameter         {int(ecc.max()) if nn else 0}",
            f"avg path length  {(float(total.sum()) / reach.sum() if reach.sum() else 0):.3f}",
            f"avg clustering   {averageClustering():.4f}",
        ]
        if "louvain_class" in g.node_schema:
            lines.append(f"modularity       {modularity(g.node_schema['louvain_class']):.4f}")
        if ne:
            ns = session.ns
            lines.append(f"transitivity     {ns['transitivity']():.4f}")
            try:
                lines.append(f"degree assort.   {ns['assortativity']():+.4f}")
            except (GuessError, ValueError, ZeroDivisionError):
                pass
            if directed:
                lines.append(f"reciprocity      {ns['reciprocity']():.4f}")
        lines.append(f"source           {describe(g.source)}")
        # the components line points at the largest component
        big = max(set(comps.values()), key=lambda c: list(comps.values()).count(c), default=None)
        giant_nodes = [n for n, c in comps.items() if c == big] if big is not None else []
        for line in lines:
            if line.startswith("components") and giant_nodes:
                head, _, rest = line.partition("(largest ")
                session.say(head, "(", (f"largest {rest[:-1]}", giant_nodes), ")")
            else:
                print(line)

    # ---- structural filters ----------------------------------------------
    @cmd
    def kCore(k):
        """The nodes of the k-core: the largest subgraph in which every node
        has at least k neighbors.

        Arguments:
            k  the least number of neighbors each node keeps

        Example: showOnly(kCore(3))"""
        core = _coreness(g)[0]
        return GSet((n for n in g._nodes_list() if core.get(n, 0) >= int(k)), f"{int(k)}-core")

    @cmd
    def egoNetwork(node, depth=1):
        """The node and everything within a few hops of it (ignoring direction).

        Arguments:
            node   the center node
            depth  how many hops out to go"""
        c = _node(node, "egoNetwork's node")
        seen = {c}
        frontier = [c]
        for _ in range(int(depth)):
            nxt = []
            for v in frontier:
                for e in v._inc.values():
                    w = e.opposite(v)
                    if w not in seen:
                        seen.add(w)
                        nxt.append(w)
            frontier = nxt
        return GSet(sorted(seen, key=lambda n: n._id), f"{c._name} ego network")

    @cmd
    def giantComponent():
        """The nodes of the largest connected component (ignoring direction)."""
        comp = _components(g)[0]
        return GSet((n for n in g._nodes_list() if comp.get(n) == 0), "giant component")

    def _edge_split(field, same):
        if not isinstance(field, Field) or field.kind != NODE:
            raise GuessError("needs a node field, e.g. intraEdges(dept)")
        return GSet((e for e in g._edges_list()
                     if (field.get(e._n1) == field.get(e._n2)) == same),
                    f"{'within' if same else 'between'} {field.name}")

    @cmd
    def intraEdges(field):
        """Edges whose two endpoints share the field's value (e.g. edges inside
        each community).

        Arguments:
            field  a node field, e.g. dept or louvain_class"""
        return _edge_split(field, True)

    @cmd
    def interEdges(field):
        """Edges joining nodes with different values of the field.

        Arguments:
            field  a node field, e.g. dept or louvain_class"""
        return _edge_split(field, False)

    @cmd
    def mutualEdges():
        """Directed edges whose reverse edge also exists."""
        pairs = {(e._n1._id, e._n2._id) for e in g._edges_list() if e._directed}
        return GSet((e for e in g._edges_list()
                     if e._directed and (e._n2._id, e._n1._id) in pairs), "mutual edges")

    @cmd
    def groupsOfSize(field, smallest, largest=None):
        """The nodes (or edges) whose value of a field is shared by a group of
        a given size, e.g. drop tiny communities with
        showOnly(groupsOfSize(louvain_class, 5)).

        Arguments:
            field     a node or edge field whose values define the groups
            smallest  the fewest members a group may have
            largest   the most members a group may have (default: no limit)"""
        if not isinstance(field, Field):
            raise GuessError("groupsOfSize needs a field")
        groups = {}
        for x in field.elements():
            groups.setdefault(field.get(x), []).append(x)
        hi = math.inf if largest is None else int(largest)
        return GSet((x for grp in groups.values() if int(smallest) <= len(grp) <= hi for x in grp),
                    f"{field.name} groups of size {smallest}+")

    @cmd
    def showOnly(seq, induced=False):
        """Hide every node and edge not in seq. Undo with showAll(). As
        subgraph does.

        Arguments:
            seq      the nodes and edges to keep: a set of nodes keeps the
                     edges among them; a set with edges keeps just those edges
                     and their endpoints, plus any nodes listed
                     (showOnly(shortestPath(a, b)) shows the path and nothing
                     else)
            induced  true keeps every edge among the shown nodes, even when
                     seq lists edges"""
        keep_n, keep_e = set(), set()
        for x in elements_of(seq):
            if isinstance(x, Node):
                keep_n.add(x)
            elif isinstance(x, Edge):
                keep_e.add(x)
                keep_n.update((x._n1, x._n2))
        exact = bool(keep_e) and not induced
        for n in g._nodes_list():
            n.visible = n in keep_n
        for e in g._edges_list():
            e.visible = e in keep_e if exact else (e in keep_e or (e._n1 in keep_n and e._n2 in keep_n))

    @cmd
    def showAll():
        """Make every node and edge visible again, and end highlightOnly."""
        for n in g._nodes_list():
            n.visible = True
        for e in g._edges_list():
            e.visible = True
        highlightOnly(None)

    @cmd
    def highlightOnly(seq, dim=0.15):
        """Show everything, but draw only seq at full strength and the rest
        faded, so it stands out against the whole graph (display only: no
        colors or fields change). highlightOnly(None) or showAll() ends it.

        Arguments:
            seq  the nodes and edges to highlight, as in showOnly: a set of
                 nodes keeps the edges among them; a set with edges keeps
                 just those edges and their endpoints
            dim  the opacity, 0-1, of everything else"""
        view = session.view
        if seq is None:
            if view.emphasis is not None:
                view.emphasis = None
                view.changed()
            return
        d = float(dim)
        if not 0 <= d <= 1:
            raise GuessError("highlightOnly: dim is an opacity, from 0 (hidden) to 1 (no fading)")
        keep_n, keep_e = set(), set()
        for x in elements_of(seq):
            if isinstance(x, Node):
                keep_n.add(x)
            elif isinstance(x, Edge):
                keep_e.add(x)
                keep_n.update((x._n1, x._n2))
        if not keep_e:
            keep_e = {e for e in g._edges_list() if e._n1 in keep_n and e._n2 in keep_n}
        for n in g._nodes_list():
            n.visible = True
        for e in g._edges_list():
            e.visible = True
        v = (view.emphasis or {}).get("v", 0) + 1
        view.emphasis = {"nodes": sorted(n._id for n in keep_n), "edges": sorted(e._id for e in keep_e), "dim": d, "v": v}
        view.changed()

    @cmd
    def revealUpTo(step, field="born"):
        """Play back a network's growth: nodes whose field value is at most
        step are shown and the rest hidden, and an edge is shown once both its
        ends are (and, if edges have the field too, once its own value is at
        most step). Edges with a `died` field (as makeGrowingNetwork's removed
        edges have) disappear again from that step on. Returns the nodes and
        edges that arrive at exactly this step (to highlight them).

        Arguments:
            step   the step to show the network at (a number)
            field  the node (and optionally edge) field holding the step each
                   element arrives at

        The way to animate a growing network: build the final network first,
        give every node (and edge) the step it arrives at, lay it out once,
        center(g.nodes) to fit the final picture, then call revealUpTo(0),
        revealUpTo(1), ... from a timer, so nodes appear where they will stay."""
        fname = getattr(field, "name", field)
        has_e = fname in g.edge_schema
        if fname not in g.node_schema:
            raise GuessError(f"no node field {fname!r}: give each node the step it arrives at")
        def born(x):
            v = getattr(x, fname, None)
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        new = []
        for n in g._nodes_list():
            b = born(n)
            n.visible = b is not None and b <= step
            if b == step:
                new.append(n)
        has_died = "died" in g.edge_schema
        for e in g._edges_list():
            b = born(e) if has_e else None
            ok = e._n1.visible and e._n2.visible and (not has_e or (b is not None and b <= step))
            if ok and has_died:                      # removed by then (field died = the step it went; -1 never)
                d = getattr(e, "died", None)
                if isinstance(d, (int, float)) and not isinstance(d, bool) and 0 <= d <= step:
                    ok = False
            e.visible = ok
            if ok and (b == step if has_e else (born(e._n1) == step or born(e._n2) == step)):
                new.append(e)
        return GSet(new, f"arriving at {fname} = {step}")

    # ---- paths -------------------------------------------------------------
    @cmd
    def shortestPath(source, target, weight=None):
        """The nodes and edges of a shortest path from source to target
        (following edge direction), or an empty set if there is none. Its
        .hops is the number of edges on the path (None if there is none).

        Arguments:
            source  the start node
            target  the end node
            weight  an edge field read as each edge's length (weight="weight",
                    weight=km); None counts hops

        Example: shortestPath(v1, v9).color = red"""
        nx = _nx()
        a, b = _node(source, "source"), _node(target, "target")
        G = to_networkx(g)
        wf = None
        if weight is not None:
            wf = weight if isinstance(weight, Field) else g.edge_schema.get(str(weight))
            if wf is None or wf.kind != EDGE:
                raise GuessError(f"weight= should be an edge field, got {weight!r}")

        def one(e):
            try:
                return abs(float(wf.get(e))) or 1e-9
            except (TypeError, ValueError):
                return 1.0

        def length(u, v, d):      # parallel edges: the shortest, as distances() does
            return one(_best_edge(u, v, G.is_directed(), one))
        try:
            path = nx.shortest_path(G, a, b, weight=length if wf is not None else None)
        except nx.NetworkXNoPath:
            session.say("no path from ", a, " to ", b)
            out = GSet(annotation="no path")
            object.__setattr__(out, "hops", None)
            return out
        out = GSet(annotation=f"path {a._name} to {b._name}")
        object.__setattr__(out, "hops", len(path) - 1)
        for i, v in enumerate(path):
            out.append(v)
            if i + 1 < len(path):
                out.append(_best_edge(v, path[i + 1], G.is_directed(), one if wf is not None else _weight))
        return out

    @cmd
    def heatMap(node, start="#d7191c", end="#2c7bb6", middle="#8e5fbf", unreachable="#bdbdbd",
                spread=True, palette=None, name="hops"):
        """Color every node by its distance (hops, ignoring direction) from a
        node: red at the node, through violet, to blue for the farthest, gray
        if unreachable. The distance is stored in a node field (-1 if
        unreachable), which is returned. Gephi's heat map tool. (To draw a
        matrix as a chart, use the output format: x >> heatmap.)

        Arguments:
            node         the node to measure from
            start        color of the node itself
            end          color of the farthest nodes
            middle       color halfway; None blends straight from start to end
            unreachable  color of nodes with no path to node
            spread       true spaces the colors by how many nodes are at each
                         distance, so every band is visible; false spaces
                         them by distance alone
            palette      a color scale to use instead of start/middle/end,
                         e.g. "magma_r" (see palettes)
            name         the node field that gets the distances

        Example: heatMap(v1, palette="magma_r")"""
        from . import scales
        scale = None if palette is None else scales.get(palette)
        if isinstance(node, (list, tuple, dict)) or hasattr(node, "shape"):
            raise GuessError("heatMap colors nodes by distance from a node; to draw a matrix, use x >> heatmap")
        c = _node(node, "heatMap's node")
        hops = {c: 0}
        frontier = [c]
        d = 0
        while frontier:
            d += 1
            nxt = []
            for v in frontier:
                for e in v._inc.values():
                    w = e.opposite(v)
                    if w not in hops:
                        hops[w] = d
                        nxt.append(w)
            frontier = nxt
        f = g.addNodeField(str(getattr(name, "name", name)), INT, -1)
        top = max(hops.values()) or 1
        if scale is not None:
            stops = scale.stops
        else:
            stops = [colors.parse(start, (215, 25, 28, 255))]
            if middle is not None:
                stops.append(colors.parse(middle, (245, 184, 65, 255)))
            stops.append(colors.parse(end, (44, 123, 182, 255)))
        if spread:
            # each distance's position in the cumulative share of reachable nodes
            from collections import Counter
            count = Counter(hops.values())
            total, below, t_of = len(hops), 0, {}
            for h in sorted(count):
                t_of[h] = (below + count[h] / 2) / total
                below += count[h]
            lo, hi = t_of[0], t_of[max(count)]
            t_of = {h: (t - lo) / ((hi - lo) or 1) for h, t in t_of.items()}
        else:
            t_of = {h: h / top for h in set(hops.values())}
        for n in g._nodes_list():
            h = hops.get(n, -1)
            f.set(n, h)
            n.color = colors.mix_stops(stops, t_of[h]) if h >= 0 else colors.normalize(unreachable)
        return f

    @cmd
    def paint(node, color, depth=0):
        """Color a node and, optionally, everything near it (Gephi's brush).

        Arguments:
            node   the node to color
            color  the color to give it
            depth  also color everything within this many hops of it"""
        for n in egoNetwork(node, depth):
            n.color = color

    def _has(x, field):
        return field in (g.node_schema if isinstance(x, Node) else g.edge_schema)

    @cmd
    def setStyle(items, **fields):
        """Set fields, given as keywords, on every node and edge in items that
        has them: size sets a node's width and height, width an edge's width (a
        node's width is its size), and an edge skips node-only fields such as
        style. The Edit bar's Brush runs it.

        Arguments:
            items  the nodes and edges to change

        Example: setStyle(items, color=red, size=20, style="diamond", width=3)"""
        for x in elements_of(items):
            for k, v in fields.items():
                if k == "size":
                    if isinstance(x, Node):
                        x.width = x.height = v
                elif k == "width" and isinstance(x, Node):
                    continue
                elif _has(x, k):
                    setattr(x, k, v)

    _LOOK = {NODE: ("color", "strokecolor", "strokewidth", "style", "width", "height", "labelcolor",
                    "labelvisible", "labelpos", "labelrotation", "labelsize"),
             EDGE: ("color", "width", "linestyle", "arrowhead", "labelcolor", "labelvisible", "labelsize")}

    @cmd
    def styleLike(items, source):
        """Give nodes (or edges) the look of another one: color, outline, shape,
        size and label style (an edge's color, width, line, arrowhead and label
        style). Names, labels and other fields stay. New nodes and edges drawn
        in Edit mode take the look of the last one edited.

        Arguments:
            items   the nodes or edges to restyle (only those of the same kind
                    as source change)
            source  the node or edge to copy the look from"""
        kind = NODE if isinstance(source, Node) else EDGE
        for x in elements_of(items):
            if isinstance(x, Node) == (kind == NODE):
                for f in _LOOK[kind]:
                    setattr(x, f, getattr(source, f))


def _weighted_nx(graph, directed, wname):
    """to_networkx with edge field wname as positive "weight" (None: unweighted)."""
    G = to_networkx(graph, directed=directed)
    if wname:
        for _a, _b, d in G.edges(data=True):
            d["weight"] = d["edge"]._vals.get(wname, 1.0)
        _positive_weights(G)
    return G


def _positive_weights(G):
    """Louvain/modularity need non-negative weights; zero or negative become tiny."""
    for _a, _b, d in G.edges(data=True):
        w = d.get("weight", 1.0)
        d["weight"] = w if isinstance(w, (int, float)) and w > 0 else 1e-9


def _best_edge(u, v, directed, key=None):
    key = key or _weight
    best = None
    for e in u._inc.values():
        if e.opposite(u) is not v:
            continue
        if directed and e._directed and e._n1 is not u:
            continue
        if best is None or key(e) < key(best):
            best = e
    return best
