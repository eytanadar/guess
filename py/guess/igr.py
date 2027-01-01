"""igraph as GUESS's engine for heavy computations, plus what only igraph has.

igraph (C core) ships with Pyodide; the page loads it in the background after
start-up. When it is there, these existing statistics use it (same results,
much faster on graphs of 10k+ nodes): betweenness (nodes and edges),
closeness, harmonic, eccentricity, diameter, radius, averagePathLength,
clustering, triangles, coreness, component, strongcomponent. Until then, or
after useIgraph(on=false), the networkx / numpy versions run.

New commands (igraph only):
    leidenClusters, infomapClusters, walktrapClusters, fastGreedyClusters,
    labelPropagationClusters, eigenvectorClusters, fluidClusters,
    voronoiClusters, spinglassClusters, optimalClusters, cutDendrogram,
    cohesiveBlocks
    drlLayout, lglLayout, umapLayout, dhLayout, bipartiteLayout
    similarTo, predictLinks, findPattern, minCut, maxFlow,
    personalizedPagerank, dominatorTree, largestCliques, maxMatching
and the node field knn (average degree of the neighbors).
Pure-Python helpers here too: simplify, rewire.
"""
import sys
import math
import random

import numpy as np

from .model import DOUBLE, EDGE, INT, STRING, Field, GSet, GuessError, Node, elements_of, note

ENABLED = [True]



def _plural(word):
    """community -> communities, cluster -> clusters."""
    return word[:-1] + "ies" if word.endswith("y") and word[-2:-1] not in "aeiou" else word + "s"

def module():
    """The igraph module if it is loaded and enabled, else None."""
    if not ENABLED[0]:
        return None
    try:
        import igraph
    except ImportError:
        import importlib
        importlib.invalidate_caches()        # the page may have just installed it
        try:
            import igraph
        except ImportError:
            return None
    return igraph


def need(what):
    ig = module()
    if ig is None:
        if not ENABLED[0]:
            raise GuessError(f"{what} needs igraph; useIgraph(true) turns it back on")
        if sys.platform != "emscripten":     # a Python kernel (Jupyter), not the browser
            raise GuessError(f"{what} needs igraph: pip install igraph")
        raise GuessError(f"{what} needs igraph, which loads in the background a few seconds "
                         "after GUESS starts; try again in a moment")
    return ig


def _weight(e, name="weight"):
    v = e._vals.get(name, 1.0)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    return v if math.isfinite(v) else 1.0


def weight_name(graph, weight, who):
    """The edge field name weight= gives (a field or its name), or None:
    community commands are unweighted unless weight= names a field."""
    if weight is None:
        return None
    from .model import as_field
    return as_field(graph, weight, f"{who}'s weight=", (EDGE,)).name


def weight_note(wname):
    """How a community command's printed note says which weight it used."""
    return f"weighted by {wname}" if wname else "unweighted"


class IG:
    """The GUESS graph as an igraph Graph on the same nodes (vertex i =
    nodes[i]). Parallel edges merge into one (weights summed) and self-loops
    are dropped, as networkx's simple graphs do; `pairs[k]` lists the GUESS
    edges behind igraph edge k. directed=None follows the graph (directed if
    any edge is); undirected edges then go both ways. weight: the edge field
    read as weights; None counts every edge as 1."""

    def __init__(self, graph, directed=False, nodes=None, weight="weight"):
        ig = need("this command")
        self.graph = graph
        self.nodes = list(nodes) if nodes is not None else graph._nodes_list()
        self.index = {n._id: i for i, n in enumerate(self.nodes)}
        edges = [e for e in graph._edges_list()
                 if e._n1._id in self.index and e._n2._id in self.index and e._n1 is not e._n2]
        if directed is None:
            directed = any(e._directed for e in edges)
        self.directed = directed
        self.weight = weight
        merged = {}
        for e in edges:
            a, b = self.index[e._n1._id], self.index[e._n2._id]
            arcs = [(a, b)] if (not directed or e._directed) else [(a, b), (b, a)]
            for x, y in arcs:
                key = (x, y) if directed else (min(x, y), max(x, y))
                slot = merged.setdefault(key, [0.0, []])
                slot[0] += _weight(e, weight) if weight else 1.0
                slot[1].append(e)
        keys = list(merged)
        self.pairs = [merged[k][1] for k in keys]
        self.G = ig.Graph(n=len(self.nodes), edges=keys, directed=directed)
        self.G.es["weight"] = [merged[k][0] for k in keys]

    def node_values(self, values):
        return {n: v for n, v in zip(self.nodes, values)}

    def edge_values(self, values):
        out = {}
        for es, v in zip(self.pairs, values):
            for e in es:
                out[e] = max(v, out.get(e, v))
        return out

    def vid(self, n):
        return self.index[n._id]

    def positive_weights(self):
        """Weights for algorithms that need them positive (communities)."""
        w = self.G.es["weight"]
        return [x if x > 0 else 1e-9 for x in w] if w else None


# ---- faster versions of existing statistics ---------------------------------

# These take a networkx graph, so call sites keep their networkx code as the
# fallback for when igraph isn't loaded (the browser loads it in the background).

LOUVAIN_IGRAPH_EDGES = 5000     # below this networkx is quick, and examples keep their published results


def _from_nx(G, weight=None):
    ig = module()
    nodes = list(G)
    idx = {v: i for i, v in enumerate(nodes)}
    pairs = list(G.edges(data=True))
    H = ig.Graph(n=len(nodes), edges=[(idx[a], idx[b]) for a, b, _d in pairs], directed=G.is_directed())
    w = [float(d.get(weight, 1.0)) for _a, _b, d in pairs] if weight else None
    return ig, H, nodes, pairs, w


def from_graph(graph, weight=None, directed=None):
    """What _from_nx(to_networkx(graph, directed), weight) returns, built
    straight from the GUESS graph: (igraph, H, nodes, edges, w), with the same
    vertex and edge order, and edges[k] the GUESS edge to_networkx keeps
    behind igraph edge k (the last of parallel ones). weight: an edge field
    name (as _from_nx reads it) or a function of the GUESS edge."""
    ig = module()
    nodes = graph._nodes_list()
    gedges = graph._edges_list()
    n, m = len(nodes), len(gedges)
    if directed is None:
        directed = any(e._directed for e in gedges)
    idx = {v._id: i for i, v in enumerate(nodes)}
    a = np.fromiter((idx[e._n1._id] for e in gedges), np.int64, m)
    b = np.fromiter((idx[e._n2._id] for e in gedges), np.int64, m)
    eid = np.arange(m)
    if directed:      # undirected edges go both ways, the reverse arc right after
        back = ~np.fromiter((e._directed for e in gedges), bool, m)
        a, b = np.stack([a, b], 1).ravel(), np.stack([b, a], 1).ravel()
        keep = np.stack([np.ones(m, bool), back], 1).ravel()
        a, b, eid = a[keep], b[keep], np.repeat(eid, 2)[keep]
    else:
        a, b = np.minimum(a, b), np.maximum(a, b)
    # networkx keeps the first-seen order of each node's neighbors and the
    # attributes of the last edge added; its edge list goes node by node
    key = a * max(n, 1) + b
    first = np.unique(key, return_index=True)[1]
    last = len(key) - 1 - np.unique(key[::-1], return_index=True)[1]
    order = np.lexsort((first, a[first]))
    first, last = first[order], last[order]
    H = ig.Graph(n=n, edges=np.stack([a[first], b[first]], 1).tolist(), directed=directed)
    edges = [gedges[i] for i in eid[last].tolist()]
    if weight is None:
        w = None
    elif callable(weight):
        w = [weight(e) for e in edges]
    else:
        w = [float(e._vals.get(weight, 1.0)) for e in edges]
    return ig, H, nodes, edges, w


def multilevel(ig, H, nodes, w, resolution=1.0, seed=0, levels=False):
    """igraph Louvain on H as node sets; louvain() for the arguments."""
    ig.set_random_number_generator(random.Random(seed))
    try:
        res = H.community_multilevel(weights=w, resolution=float(resolution), return_levels=levels)
    finally:
        ig.set_random_number_generator(random)
    sets = lambda cl: [{nodes[i] for i in c} for c in cl if c]
    return [sets(cl) for cl in res] if levels else sets(res)


def louvain_graph(graph, resolution=1.0, seed=0, levels=False, weight="weight"):
    """louvain(to_networkx(graph, directed=False)) with Louvain's positive
    weights (of edge field weight; None: unweighted), without the networkx
    graph: (communities, modularity function of a partition), or None where
    louvain() would run networkx."""
    if module() is None:
        return None
    ig, H, nodes, _edges, w = from_graph(graph, weight=weight and (lambda e: _louvain_weight(e, weight)),
                                         directed=False)
    if H.ecount() < LOUVAIN_IGRAPH_EDGES:
        return None
    at = {v: i for i, v in enumerate(nodes)}

    def modularity(parts):
        member = [0] * len(nodes)
        for k, c in enumerate(parts):
            for v in c:
                member[at[v]] = k
        return H.modularity(member, weights=w, resolution=float(resolution))
    return multilevel(ig, H, nodes, w, resolution, seed, levels), modularity


def _louvain_weight(e, name="weight"):
    """analysis._positive_weights's value, as _from_nx reads it."""
    v = e._vals.get(name, 1.0)
    return float(v if isinstance(v, (int, float)) and v > 0 else 1e-9)


def louvain(G, weight="weight", resolution=1.0, seed=0, levels=False):
    """Louvain communities of networkx graph G as node sets (levels=True: each
    level, finest first, as louvain_partitions), by igraph on big graphs when it
    is loaded, else networkx. The same seed gives the same result."""
    import networkx as nx
    if module() is None or G.is_directed() or G.is_multigraph() or G.number_of_edges() < LOUVAIN_IGRAPH_EDGES:
        if levels:
            return [list(p) for p in nx.community.louvain_partitions(G, weight=weight, resolution=resolution, seed=seed)]
        return nx.community.louvain_communities(G, weight=weight, resolution=resolution, seed=seed)
    ig, H, nodes, _pairs, w = _from_nx(G, weight)
    return multilevel(ig, H, nodes, w, resolution, seed, levels)


def nx_betweenness(G, weight=None, normalized=False, k=None, seed=None, edges=False):
    """networkx's betweenness_centrality (edges=True: edge_betweenness_centrality)
    of networkx graph G, by igraph when it is loaded. igraph's answer is exact
    even where k= asks networkx to sample k sources: it is still the faster one.
    Weighted paths whose lengths differ only by rounding count as ties in igraph."""
    import networkx as nx
    if module() is None or G.is_multigraph():
        f = nx.edge_betweenness_centrality if edges else nx.betweenness_centrality
        return f(G, k=k, seed=seed, weight=weight, normalized=normalized)
    _ig, H, nodes, pairs, w = _from_nx(G, weight)
    n, both = len(nodes), 1 if G.is_directed() else 2
    if edges:
        vals = H.edge_betweenness(directed=G.is_directed(), weights=w)
        if normalized:
            vals = [v * both / (n * (n - 1)) if n > 1 else v for v in vals]
        return {(a, b): v for (a, b, _d), v in zip(pairs, vals)}
    vals = H.betweenness(directed=G.is_directed(), weights=w)
    if normalized:
        vals = [v * both / ((n - 1) * (n - 2)) if n > 2 else v for v in vals]
    return dict(zip(nodes, vals))


def maximal_cliques(G, smallest=1):
    """The maximal cliques of undirected networkx graph G with at least
    smallest members, as node lists: igraph when loaded, else networkx."""
    import networkx as nx
    if module() is None or G.is_multigraph() or G.is_directed():
        return [c for c in nx.find_cliques(G) if len(c) >= smallest]
    _ig, H, nodes, _pairs, _w = _from_nx(G)
    H.simplify()
    return [[nodes[i] for i in c] for c in H.maximal_cliques(min=max(int(smallest), 1))]


def simple_undirected(graph):
    """igraph Graph of a GUESS graph as networkx's simple undirected graph:
    direction ignored, parallel edges merged, self-loops dropped."""
    H = from_graph(graph, directed=False)[1]
    H.simplify()
    return H


def _nx_simple(G):
    H = _from_nx(G)[1]
    H.simplify()          # networkx's clustering ignores self-loops
    return H


def average_clustering(G):
    """nx.average_clustering of undirected networkx graph G: igraph when loaded."""
    import networkx as nx
    if module() is None or G.is_directed() or G.is_multigraph():
        return nx.average_clustering(G)
    return _nx_simple(G).transitivity_avglocal_undirected(mode="zero")


def transitivity(G):
    """nx.transitivity of undirected networkx graph G: igraph when loaded."""
    import networkx as nx
    if module() is None or G.is_directed() or G.is_multigraph():
        return nx.transitivity(G)
    t = _nx_simple(G).transitivity_undirected()
    return 0.0 if math.isnan(t) else t      # networkx: 0 without triangles


def graph_cliques(graph, smallest=1):
    """maximal_cliques of a GUESS graph, direction ignored, as lists of nodes."""
    if module() is None:
        import networkx as nx
        G = nx.Graph()
        G.add_nodes_from(graph._nodes_list())
        G.add_edges_from((e._n1, e._n2) for e in graph._edges_list() if e._n1 is not e._n2)
        return maximal_cliques(G, smallest)
    nodes = graph._nodes_list()
    return [[nodes[i] for i in c] for c in simple_undirected(graph).maximal_cliques(min=max(int(smallest), 1))]


def distance_matrix(G, weight=None, nodes=None):
    """Shortest-path lengths of networkx graph G as an n x n array (inf: no
    path), rows and columns in the order of nodes (default list(G)): igraph
    when loaded, else networkx's all-pairs search."""
    import networkx as nx
    nodes = list(G) if nodes is None else list(nodes)
    n = len(nodes)
    if module() is not None and not G.is_multigraph():
        _ig, H, order, _pairs, w = _from_nx(G, weight)
        D = np.empty((n, n))
        for lo in range(0, n, 512):           # in blocks: igraph returns Python lists
            D[lo:lo + 512] = np.array(H.distances(source=range(lo, min(n, lo + 512)), weights=w), float)
        if order != nodes:
            pos = [order.index(v) for v in nodes] if n < 50 else [{v: i for i, v in enumerate(order)}[v] for v in nodes]
            D = D[np.ix_(pos, pos)]
        return D
    idx = {v: i for i, v in enumerate(nodes)}
    D = np.full((n, n), np.inf)
    paths = nx.all_pairs_dijkstra_path_length(G, weight=weight) if weight else nx.all_pairs_shortest_path_length(G)
    for a, row in paths:
        D[idx[a], [idx[b] for b in row]] = list(row.values())
    return D


def betweenness_nodes(graph):
    I = IG(graph, directed=None)
    return I.node_values(I.G.betweenness(directed=I.directed))


def betweenness_edges(graph):
    I = IG(graph, directed=None)
    return I.edge_values(I.G.edge_betweenness(directed=I.directed))


def distance_stats(graph):
    """(nodes, eccentricity, reachable count, sum of distances, harmonic sum),
    in hops ignoring direction, as analysis._distance_stats returns."""
    I = IG(graph, directed=False)
    G, n = I.G, len(I.nodes)
    ecc = np.array(G.eccentricity(), np.int64) if n else np.zeros(0, np.int64)
    comp = G.connected_components()
    sizes = np.array(comp.sizes())
    reach = (sizes[np.array(comp.membership, np.int64)] - 1) if n else np.zeros(0, np.int64)
    clo = np.array(G.closeness(normalized=True), float) if n else np.zeros(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        total = np.where((reach > 0) & np.isfinite(clo) & (clo > 0), np.rint(reach / clo), 0).astype(np.int64)
    harm = np.array(G.harmonic_centrality(normalized=False), float) if n else np.zeros(0)
    return I.nodes, ecc, reach.astype(np.int64), total, harm


def clustering(graph):
    I = IG(graph, directed=False)
    return I.node_values(I.G.transitivity_local_undirected(mode="zero"))


def triangles(graph):
    I = IG(graph, directed=False)
    counts = [0] * len(I.nodes)
    for tri in I.G.list_triangles():
        for v in tri:
            counts[v] += 1
    return I.node_values(counts)


def coreness(graph):
    I = IG(graph, directed=False)
    return I.node_values(I.G.coreness())


def components(graph, strong=False):
    I = IG(graph, directed=True if strong else False)
    cl = I.G.connected_components(mode="strong" if strong else "weak")
    groups = [[I.nodes[v] for v in c] for c in cl]
    groups.sort(key=lambda c: (-len(c), min(n._id for n in c)))
    return {n: i for i, c in enumerate(groups) for n in c}


def knn(graph):
    """Average degree of each node's neighbors (0 for isolated nodes)."""
    ig = module()
    if ig is None:
        from .algorithms import _nx, to_networkx
        nx = _nx()
        return {n: float(v) for n, v in nx.average_neighbor_degree(to_networkx(graph, directed=False)).items()}
    I = IG(graph, directed=False)
    vals, _ = I.G.knn()
    return I.node_values([0.0 if (v is None or (isinstance(v, float) and math.isnan(v))) else float(v) for v in vals])


# ---- helpers for commands -------------------------------------------------

class _Seeded:
    """igraph's random number generator seeded for one call (seed=None: free)."""

    def __init__(self, seed):
        self.seed = seed

    def __enter__(self):
        if self.seed is not None:
            module().set_random_number_generator(random.Random(self.seed))

    def __exit__(self, *exc):
        if self.seed is not None:
            module().set_random_number_generator(random)


def nx_graph(H):
    """networkx copy of igraph graph H, nodes 0..n-1: what the generators build from."""
    import networkx as nx
    G = nx.DiGraph() if H.is_directed() else nx.Graph()
    G.add_nodes_from(range(H.vcount()))
    G.add_edges_from(H.get_edgelist())
    return G


def install(session):
    from .layouts import BOX, _Layouts, _binpack_positions
    lay = _Layouts(session)
    state = {"dendrogram": None}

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

    def field_arg(f, what):
        from .model import NODE, as_field
        return as_field(g(), f, what, (NODE,))

    @cmd
    def useIgraph(on=True):
        """Switches the statistics between igraph and networkx / numpy (to compare
        results or work around a problem). Prints which engine is active.

        Arguments:
            on  true uses igraph, false uses networkx / numpy instead

        Example: useIgraph(false)"""
        ENABLED[0] = bool(on)
        try:
            import igraph
            loaded = f"igraph {igraph.__version__} loaded"
        except ImportError:
            loaded = "igraph not loaded yet"
        print(f"engine: {'igraph' if module() else 'networkx/numpy'} ({loaded})")

    # ---- communities ----------------------------------------------------------
    def store(I, membership, fieldname, label, show=True):
        """Write a membership list as an INT field (0 = largest community) and
        return the communities as sets; print modularity and count."""
        fieldname = str(getattr(fieldname, "name", fieldname))
        groups = {}
        for v, c in enumerate(membership):
            groups.setdefault(c, []).append(I.nodes[v])
        ordered = sorted(groups.values(), key=lambda c: (-len(c), min(n._id for n in c)))
        f = g().addNodeField(fieldname, INT, -1)
        f.categorical = True          # group ids, not quantities
        renum = [0] * len(I.nodes)
        for i, c in enumerate(ordered):
            for n in c:
                f.set(n, i)
                renum[I.vid(n)] = i
        q = I.G.modularity(renum, weights=I.positive_weights()) if I.G.ecount() else 0.0
        if show:
            signed = I.G.ecount() and min(I.G.es["weight"] or [1]) < 0
            only = ", positive ties only" if signed else ""
            note(f"modularity {q:.4f} ({weight_note(I.weight)}{only}): {len(ordered)} communities in {fieldname}")
        return GSet((GSet(sorted(c, key=lambda n: n._id), f"{label} {i}") for i, c in enumerate(ordered)),
                    f"{len(ordered)} {_plural(label)}")

    def undirected(weight="weight", who=None):
        """The graph for igraph, undirected; who= (a community command) reads
        weight= as that command's option: None is unweighted."""
        I = IG(g(), directed=False, weight=weight_name(g(), weight, who) if who else weight)
        if not I.nodes:
            raise GuessError("the graph is empty")
        return I

    @cmd
    def leidenClusters(resolution=1.0, objective="modularity", iterations=-1, seed=0, name="leiden_class",
                       initial=None, weight=None):
        """Finds communities with the Leiden algorithm (better than Louvain: every
        community is internally connected) and stores them in a node field
        (0 = largest community); returns the communities.

        Arguments:
            resolution  above 1 gives more, smaller communities; with "CPM" it is
                        a density, typically 0.001-0.1
            objective   "modularity" or "CPM" (constant Potts model, which avoids
                        modularity's resolution limit: it can find small
                        communities in a big graph)
            iterations  how many passes to make; -1 runs until nothing changes
            seed        any number repeats the result; None varies it
            name        node field the communities are stored in
            initial     a node field to start from (e.g. an earlier clustering), so
                        a small change to the graph gives a similar result
                        (clusterStates does this through a sequence of states);
                        nodes with no value start alone (default: start from
                        scratch)
            weight      an edge field of tie strengths (default:
                        unweighted, every edge 1)

        Example: leidenClusters(objective="CPM", resolution=0.01)"""
        need("leidenClusters")
        I = undirected(weight, "leidenClusters")
        obj = "modularity" if str(objective).lower() == "modularity" else "CPM"
        start = None
        if initial is not None:
            from .model import as_field
            f = as_field(g(), initial)
            ids = {}
            start = [ids.setdefault(f.get(n), len(ids)) if f.get(n) is not None else None for n in I.nodes]
            start = [k if k is not None else len(ids) + i for i, k in enumerate(start)]   # no group: its own
        with _Seeded(seed):
            cl = I.G.community_leiden(objective_function=obj, weights=I.positive_weights(),
                                      resolution=float(resolution), n_iterations=int(iterations),
                                      initial_membership=start)
        return store(I, cl.membership, name, "community")

    @cmd
    def infomapClusters(trials=10, seed=0, name="infomap_class", weight=None):
        """Finds communities by Infomap (how a random walker's flow stays inside
        groups), following edge direction (and weights, with weight=); a good choice for directed
        networks such as citations or web links. Returns the communities.

        Arguments:
            trials  how many times to run it, keeping the best result
            seed    any number repeats the result; None varies it
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)"""
        need("infomapClusters")
        I = IG(g(), directed=None, weight=weight_name(g(), weight, "infomapClusters"))
        with _Seeded(seed):
            cl = I.G.community_infomap(edge_weights=I.positive_weights(), trials=int(trials))
        return store(I, cl.membership, name, "community")

    def cut(dendrogram, I, count):
        """A clustering with `count` groups; a graph in pieces can't have fewer
        groups than components, so the count is raised to that."""
        if count is None:
            return dendrogram.as_clustering()
        least = len(I.nodes) - len(dendrogram.merges)
        count = max(1, min(int(count), len(I.nodes)))
        if count < least:
            print(f"the graph has {least} separate parts, so {least} is the fewest communities")
            count = least
        return dendrogram.as_clustering(count)

    def dendro(dendrogram, I, count, fieldname, label, heights=None):
        fieldname = str(getattr(fieldname, "name", fieldname))
        state["dendrogram"] = (dendrogram, I, fieldname, label)
        session.last_dendrogram = {"nodes": list(I.nodes), "merges": [tuple(m) for m in dendrogram.merges],
                                   "heights": heights, "title": f"{fieldname.split('_')[0]} hierarchy"}
        return store(I, cut(dendrogram, I, count).membership, fieldname, label)

    @cmd
    def walktrapClusters(count=None, steps=4, name="walktrap_class", weight=None):
        """Groups nodes that short random walks tend to stay among, building a
        hierarchy, and cuts it into communities; cutDendrogram(count) re-cuts it.
        Returns the communities.

        Arguments:
            count   how many communities to cut the hierarchy into (default: where
                    modularity is highest); a graph in pieces gets at least one per
                    piece
            steps   how long the random walks are
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)

        Example: walktrapClusters(8)"""
        need("walktrapClusters")
        I = undirected(weight, "walktrapClusters")
        return dendro(I.G.community_walktrap(weights=I.positive_weights(), steps=int(steps)),
                      I, count, name, "community")

    @cmd
    def fastGreedyClusters(count=None, name="fastgreedy_class", weight=None):
        """Merges communities greedily by modularity (Clauset-Newman-Moore),
        building a hierarchy, and cuts it into communities; cutDendrogram(count)
        re-cuts it. Returns the communities.

        Arguments:
            count   how many communities to cut the hierarchy into (default: where
                    modularity is highest); a graph in pieces gets at least one per
                    piece
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)"""
        need("fastGreedyClusters")
        I = undirected(weight, "fastGreedyClusters")
        return dendro(I.G.community_fastgreedy(weights=I.positive_weights()),
                      I, count, name, "community")

    @cmd
    def parisClusters(count=None, name="paris_class", weight=None):
        """Builds a hierarchy with the Paris algorithm (Bonald et al. 2018):
        it keeps merging the two groups with the most edges between them
        relative to their degrees (distance p(a)p(b)/p(a,b)), with edge
        weights if weight= names them, and cuts it into communities; cutDendrogram(count) re-cuts it
        and showDendrogram() draws it, at the merge distances. Fast on large
        graphs. Returns the communities.

        Arguments:
            count   how many communities to cut the hierarchy into (default:
                    where modularity is highest); a graph in pieces gets at
                    least one per piece
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)

        Example: parisClusters(4)"""
        ig = need("parisClusters")
        from .paris import paris
        I = undirected(weight, "parisClusters")
        w = I.positive_weights()
        merges, heights, best = paris(len(I.nodes), I.G.get_edgelist(), w or [])
        D = ig.VertexDendrogram(I.G, merges, optimal_count=best, modularity_params={"weights": w})
        return dendro(D, I, count, name, "community", heights)

    @cmd
    def louvainHierarchy(depth=2, resolution=1.0, seed=0, name="louvain_tree_class", weight=None):
        """Runs Louvain again inside each community it finds, down to depth
        levels, giving a hierarchy of communities within communities. Stores
        the finest communities; cutDendrogram(count) cuts coarser and
        showDendrogram() draws the tree (height = level; nodes within a finest
        community join at 0). Returns the communities.

        Arguments:
            depth       how many levels of Louvain (1 = louvainClusters)
            resolution  above 1 gives more, smaller communities at each level
            seed        any number repeats the result; None varies it
            name        node field the finest communities are stored in
            weight      an edge field of tie strengths (default:
                        unweighted, every edge 1)

        Example: louvainHierarchy(3)"""
        ig = need("louvainHierarchy")
        from .paris import reorder
        I = undirected(weight, "louvainHierarchy")
        n, depth = len(I.nodes), max(1, int(depth))
        if I.G.ecount():
            I.G.es["weight"] = I.positive_weights()
        merges, heights, finest = [], [], [0]

        def join(ids, h):
            c = ids[0]
            for x in ids[1:]:
                merges.append((c, x))
                heights.append(h)
                c = n + len(merges) - 1
            return c

        def split(vs, level):                 # vs ascending, as induced_subgraph numbers them
            if level < depth and len(vs) > 1:
                with _Seeded(seed):
                    memb = I.G.induced_subgraph(vs).community_multilevel(
                        weights="weight" if I.G.ecount() else None, resolution=float(resolution)).membership
                if len(set(memb)) > 1:
                    groups = {}
                    for v, m in zip(vs, memb):
                        groups.setdefault(m, []).append(v)
                    return join([split(gr, level + 1) for gr in groups.values()], float(depth - level))
            finest[0] += 1
            return join(vs, 0.0)
        split(list(range(n)), 0)
        merges, heights, _ = reorder(n, merges, heights)
        D = ig.VertexDendrogram(I.G, merges, optimal_count=finest[0], modularity_params={"weights": I.positive_weights()})
        return dendro(D, I, None, name, "community", heights)

    @cmd
    def cutDendrogram(count=None, maxSize=None):
        """Re-cuts the hierarchy of the last walktrapClusters,
        fastGreedyClusters, parisClusters or louvainHierarchy into a different
        number of communities, in the same field, e.g. driven by a Slider to
        explore coarser and finer groupings.

        Arguments:
            count    how many communities (a graph in pieces gets at least one
                     per piece; default: where modularity is highest)
            maxSize  instead of count, a balanced cut: replay the merges,
                     skipping any that would make a community larger than
                     this (communities of similar size)

        Example: cutDendrogram(5)"""
        if state["dendrogram"] is None:
            raise GuessError("run walktrapClusters(), fastGreedyClusters() or parisClusters() first")
        dendrogram, I, fieldname, label = state["dendrogram"]
        if [n._id for n in I.nodes] != [n._id for n in g()._nodes_list()]:
            raise GuessError("the graph changed since the clustering; run it again")
        if maxSize is not None:
            if count is not None:
                raise GuessError("give count or maxSize, not both")
            from .paris import cut_balanced
            return store(I, cut_balanced(len(I.nodes), dendrogram.merges, int(maxSize)), fieldname, label)
        return store(I, cut(dendrogram, I, count).membership, fieldname, label)

    @cmd
    def dendrogramScore(measure="dasgupta"):
        """How well the last hierarchy (parisClusters(), walktrapClusters(),
        hierarchicalClusters()...) fits the graph's edges, as scikit-network
        scores it.

        Arguments:
            measure  "dasgupta": Dasgupta's score, 1 - cost / node count, 0 to
                     1, higher is better; "cost": Dasgupta's cost (2016), the
                     average size of the smallest group holding both ends of
                     an edge (lower is better); "tsd": tree sampling divergence
                     (Charpentier & Bonald 2019), how much more often edges than
                     random node pairs meet low in the tree, 0 to 1, higher is
                     better

        Example: dendrogramScore("tsd")"""
        from .paris import scores
        last = getattr(session, "last_dendrogram", None)
        if not last:
            raise GuessError("no hierarchy yet: run parisClusters() or hierarchicalClusters() first")
        if str(measure) not in ("dasgupta", "cost", "tsd"):
            raise GuessError('measure should be "dasgupta", "cost" or "tsd"')
        nodes = last["nodes"]
        if any(g()._nodes.get(x._name) is not x for x in nodes):
            raise GuessError("the graph changed since the hierarchy; run it again")
        I = IG(g(), directed=False, nodes=nodes)
        if not I.G.ecount():
            raise GuessError("dendrogramScore needs edges")
        return scores(len(nodes), I.G.get_edgelist(), I.positive_weights(), last["merges"])[str(measure)]

    @cmd
    def labelPropagationClusters(field=None, seed=0, name="lpa_class", weight=None):
        """Finds communities very fast (linear time) by letting each node adopt its
        neighbors' most common label; good for very large graphs, rougher than
        Leiden. Returns the communities.

        Arguments:
            field   a node field to start from: nodes with a value keep it and the
                    rest are filled in (semi-supervised) (default: every node starts
                    with its own label)
            seed    any number repeats the result; None varies it
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)"""
        need("labelPropagationClusters")
        I = undirected(weight, "labelPropagationClusters")
        initial = fixed = None
        if field is not None:
            f = field_arg(field, "labelPropagationClusters")
            codes = {}
            initial = []
            for n in I.nodes:
                v = f.get(n)
                initial.append(-1 if v is None or v == "" else codes.setdefault(v, len(codes)))
            fixed = [x >= 0 for x in initial]
            if not codes:
                raise GuessError(f"no node has a value of {f.name}")
        with _Seeded(seed):
            cl = I.G.community_label_propagation(weights=I.positive_weights(), initial=initial, fixed=fixed)
        return store(I, cl.membership, name, "community")

    @cmd
    def eigenvectorClusters(count=None, name="eigen_class", weight=None):
        """Splits the graph repeatedly by the leading eigenvector of the
        modularity matrix (Newman). Returns the communities.

        Arguments:
            count   the most communities to make (default: split until modularity
                    stops improving)
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)"""
        need("eigenvectorClusters")
        I = undirected(weight, "eigenvectorClusters")
        last = None
        for attempt in range(5):        # ARPACK starts from a random vector: seed it, and retry if it doesn't converge
            try:
                with _Seeded(attempt):
                    cl = I.G.community_leading_eigenvector(clusters=None if count is None else int(count),
                                                           weights=I.positive_weights())
                break
            except Exception as ex:  # noqa: BLE001 - igraph's InternalError
                last = ex
        else:
            raise GuessError(f"eigenvectorClusters: the eigenvector calculation didn't converge ({last})")
        return store(I, cl.membership, name, "community")

    @cmd
    def fluidClusters(count, seed=0, name="fluid_class"):
        """Splits a connected graph into an exact number of communities (fluid
        communities); edge weights are ignored. On a graph in pieces run it on one
        part, e.g. in subgraph(giantComponent()). Returns the communities.

        Arguments:
            count  how many communities
            seed   any number repeats the result; None varies it
            name   node field the communities are stored in

        Example: fluidClusters(4)"""
        need("fluidClusters")
        I = undirected(None)
        if not I.G.is_connected():
            raise GuessError("fluidClusters needs a connected graph: try subgraph(giantComponent()) first")
        G = I.G.copy()
        del G.es["weight"]                   # the algorithm takes no weights
        with _Seeded(seed):
            cl = G.community_fluid_communities(no_of_communities=int(count))
        return store(I, cl.membership, name, "community")

    @cmd
    def voronoiClusters(name="voronoi_class", weight=None):
        """Picks central "generator" nodes automatically and gives every other
        node to its nearest one (in hops, or with weight= at length 1/weight). Returns the communities,
        with the generator nodes in their .seeds.

        Arguments:
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default: unweighted,
                    every edge 1)"""
        need("voronoiClusters")
        I = undirected(weight, "voronoiClusters")
        w = I.positive_weights()
        lengths = [1.0 / x for x in w] if w else None
        cl = I.G.community_voronoi(lengths=lengths, weights=w)
        out = store(I, cl.membership, name, "community")
        gens = getattr(cl, "generators", None) or []
        object.__setattr__(out, "seeds", GSet(sorted((I.nodes[v] for v in gens), key=lambda n: n._id),
                                              "generator nodes"))
        return out

    @cmd
    def spinglassClusters(spins=25, gamma=1.0, seed=0, name="spinglass_class", weight=None):
        """Finds communities by simulated annealing of a spin model
        (Reichardt-Bornholdt); handles negative edge weights (signed networks,
        with weight=).
        Slow: for graphs up to about 2,000 nodes (refuses above 5,000). Needs a
        connected graph. Returns the communities.

        Arguments:
            spins   the most communities allowed
            gamma   above 1 favors smaller communities
            seed    any number repeats the result; None varies it
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default:
                    unweighted, every edge 1)"""
        need("spinglassClusters")
        I = undirected(weight, "spinglassClusters")
        if len(I.nodes) > 5000:
            raise GuessError("spinglassClusters is too slow for more than 5,000 nodes; try leidenClusters()")
        if not I.G.is_connected():
            raise GuessError("spinglassClusters needs a connected graph: try subgraph(giantComponent()) first")
        neg = any(x < 0 for x in I.G.es["weight"])
        with _Seeded(seed):
            cl = I.G.community_spinglass(weights=I.G.es["weight"], spins=int(spins), gamma=float(gamma),
                                         implementation="negative" if neg else "original")
        return store(I, cl.membership, name, "community")

    @cmd
    def optimalClusters(name="optimal_class", weight=None):
        """Finds the partition with the highest possible modularity (exact, by
        integer programming): only for small graphs (up to about 150 nodes), as a
        baseline for the other methods. Returns the communities.

        Arguments:
            name    node field the communities are stored in
            weight  an edge field of tie strengths (default: unweighted,
                    every edge 1)"""
        need("optimalClusters")
        I = undirected(weight, "optimalClusters")
        if len(I.nodes) > 150:
            raise GuessError("optimalClusters is exact and exponential: only for graphs up to about 150 nodes")
        try:
            cl = I.G.community_optimal_modularity(weights=I.positive_weights())
        except Exception as e:  # noqa: BLE001 - igraph built without GLPK
            raise GuessError(f"optimalClusters isn't available here: {e}") from None
        return store(I, cl.membership, name, "community")

    @cmd
    def cohesiveBlocks(name="cohesion"):
        """Finds nested groups that stay connected after removing any k-1 nodes
        (Moody and White's cohesive blocking): a structural view that k-cores
        miss. Returns the blocks, most cohesive last. Slow beyond a few thousand
        nodes (refuses above 5,000).

        Arguments:
            name  node field that gets each node's highest cohesion (the k of the
                  most cohesive block it is in)"""
        need("cohesiveBlocks")
        I = undirected()
        if len(I.nodes) > 5000:
            raise GuessError("cohesiveBlocks is too slow for more than 5,000 nodes")
        cb = I.G.cohesive_blocks()
        f = g().addNodeField(str(name), INT, 0)
        best = [0] * len(I.nodes)
        blocks = []
        for i, members in enumerate(cb):
            k = cb.cohesion(i)
            for v in members:
                best[v] = max(best[v], k)
            blocks.append((k, GSet(sorted((I.nodes[v] for v in members), key=lambda n: n._id), f"block {i} (cohesion {k})")))
        for v, k in enumerate(best):
            f.set(I.nodes[v], k)
        blocks.sort(key=lambda kb: (kb[0], len(kb[1])))
        print(f"{len(blocks)} blocks, highest cohesion {max(best) if best else 0}")
        return GSet((b for _k, b in blocks), f"{len(blocks)} cohesive blocks")

    # ---- layouts ----------------------------------------------------------
    def place(I, layout, s, pull=False):
        P = np.array(layout.coords, float)[:, :2] if len(I.nodes) else np.zeros((0, 2))
        if len(P):
            lo, hi = P.min(0), P.max(0)
            span = float(max(hi - lo)) or 1.0
            P = (P - lo) / span * (BOX - 100) + 50
        lay.apply(s, P, pull=pull)

    def layout_graph():
        s = lay.snap()
        return s, IG(g(), directed=False, nodes=s.nodes)

    @cmd
    def drlLayout(preset="default", seed=0):
        """A force-directed layout for large graphs (DrL / OpenOrd): tens of
        thousands of nodes in seconds, with clusters pulled well apart.

        Arguments:
            preset  "default", "coarsen" (more separated clusters), "coarsest",
                    "refine" (polish the current layout) or "final"
            seed    any number repeats the layout; None varies it

        DrL can't keep pinned nodes (fixed = true) in place, so with any pinned
        openOrdLayout() (DrL's successor) lays the graph out around them.

        Example: drlLayout("coarsen")"""
        need("drlLayout")
        s, I = layout_graph()
        options = {"default": "default", "coarsen": "coarsen", "coarsest": "coarsest",
                   "refine": "refine", "final": "final"}.get(str(preset).lower())
        if options is None:
            raise GuessError('preset should be "default", "coarsen", "coarsest", "refine" or "final"')
        if s.fixed.any():
            from . import openord
            if openord.backend() is not None:
                print("drlLayout: DrL can't keep pinned nodes in place, so OpenOrd (DrL's successor) lays "
                      "the graph out around them instead")
                return session.ns["openOrdLayout"](seed=seed)
        seed_pos = s.pos.tolist() if options in ("refine", "final") else None
        with _Seeded(seed):
            layout = I.G.layout_drl(weights=I.positive_weights(), seed=seed_pos, options=options)
        place(I, layout, s, pull=True)

    @cmd
    def lglLayout(root=None, seed=0, binpack=True):
        """The Large Graph Layout: grows the drawing outward from a root node,
        suited to big, tree-like networks.

        Arguments:
            root     the node to grow from (default: a random one; in a graph in
                     pieces, each other piece grows from a random node of its own)
            seed     any number repeats the layout; None varies it
            binpack  true lays out each piece separately and packs the pieces side
                     by side (default); false runs LGL once on the whole graph, which
                     lays out only the root's piece and leaves the rest where they were

        Example: lglLayout(v1), lglLayout(binpack=false)"""
        need("lglLayout")
        s, I = layout_graph()
        r = I.vid(node(root)) if root is not None else None
        import warnings
        with _Seeded(seed), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if not binpack or I.G.is_connected():
                if not binpack and not I.G.is_connected():
                    print("lglLayout: the graph is in pieces; LGL lays out only the root's piece "
                          "(lglLayout() lays out each piece and packs them)")
                place(I, I.G.layout_lgl(root=r), s, pull=True)
                return
            P = np.zeros((len(I.nodes), 2))
            for members in I.G.connected_components():
                if len(members) < 2:
                    continue
                sub = I.G.subgraph(members)
                sr = members.index(r) if r is not None and r in members else None
                Q = np.array(sub.layout_lgl(root=sr).coords, float)[:, :2]
                P[members] = Q - Q.min(0)
        keep, s.pos = s.pos, P
        try:
            P = _binpack_positions(s, False)
        finally:
            s.pos = keep
        lo, span = P.min(0), float(np.ptp(P, 0).max()) or 1.0
        lay.apply(s, (P - lo) / span * (BOX - 100) + 50)

    @cmd
    def umapLayout(minDist=0.01, epochs=500, seed=0):
        """Places nodes by UMAP on the graph's connections: tight, well-separated
        islands for clusters. Edge weights count as similarity.

        Arguments:
            minDist  how tightly points may pack, from 0 to 1
            epochs   how many rounds of optimization (more is more polished)
            seed     any number repeats the layout; None varies it"""
        need("umapLayout")
        s, I = layout_graph()
        w = I.G.es["weight"]
        top = max(w) if w else 1.0
        dist = [max(0.0, 1.0 - x / top) for x in w] if w and top > 0 else None
        with _Seeded(seed):
            layout = I.G.layout_umap(dist=dist, min_dist=float(minDist), epochs=int(epochs))
        place(I, layout, s, pull=True)

    @cmd
    def dhLayout(seed=0, warm=False):
        """The Davidson-Harel layout: simulated annealing that spreads nodes evenly
        and avoids edge crossings and nodes on edges. Slow but tidy: for figures
        of up to a few hundred nodes (refuses above 2,000).

        Arguments:
            seed  any number repeats the layout; None varies it
            warm  true skips the annealing and only fine-tunes the current
                  positions: about 3x faster, a polish for a force layout
                  (e.g. forceAtlasGLayout(), then dhLayout(warm=true))"""
        need("dhLayout")
        s, I = layout_graph()
        n = len(I.nodes)
        if n > 2000:
            raise GuessError("dhLayout is meant for small graphs (up to about 2,000 nodes); try drlLayout()")
        kw = {"fineiter": 3}          # igraph's default (up to 10 rounds) takes ~2x as long for no fewer crossings
        if warm and n > 1:
            P = np.asarray(s.pos, float)
            P = (P - P.mean(0)) / (float(np.ptp(P, 0).max()) or 1.0) * (math.sqrt(n) * 10)   # igraph's box
            kw.update(seed=P.tolist(), maxiter=0)
        with _Seeded(seed):
            layout = I.G.layout_davidson_harel(**kw)
        place(I, layout, s)

    @cmd
    def bipartiteLayout(field, hgap=1, vgap=1):
        """Draws a two-mode network in two rows, ordering each row to reduce edge
        crossings. Without igraph (still loading, or turned off) the rows are
        ordered by the barycenter heuristic instead.

        Arguments:
            field  a node field with exactly two values, saying which row each node
                   goes in (e.g. bipartite in makeSample("davis"))
            hgap   least horizontal gap between nodes in a row, passed to igraph
                   (the drawing is then stretched to fit, so it rarely shows)
            vgap   gap between the rows, passed to igraph (the rows are then placed
                   at fixed heights, so it has no visible effect)

        Example: bipartiteLayout(bipartite)"""
        f = field_arg(field, "bipartiteLayout")
        if module() is None:
            return _bipartite_barycenter(f)
        s, I = layout_graph()
        vals = [f.get(n) for n in I.nodes]
        kinds = sorted({v for v in vals if v is not None}, key=str)
        if len(kinds) != 2:
            raise GuessError(f"bipartiteLayout needs a field with exactly two values; {f.name} has {len(kinds)}")
        types = [v == kinds[1] for v in vals]
        layout = I.G.layout_bipartite(types=types, hgap=float(hgap), vgap=float(vgap))
        P = np.array(layout.coords, float)
        if len(P):
            P[:, 0] = (P[:, 0] - P[:, 0].min()) / (np.ptp(P[:, 0]) or 1) * (BOX - 100) + 50
            P[:, 1] = np.where(P[:, 1] > P[:, 1].min(), BOX * 0.7, BOX * 0.3)
        lay.apply(s, P)

    def _bipartite_barycenter(f):
        """Two rows; each node placed at the mean position of its neighbors in the
        other row, alternating rows for a few sweeps (Sugiyama's barycenter rule)."""
        s = lay.snap()
        nodes = list(s.nodes)
        vals = [f.get(n) for n in nodes]
        kinds = sorted({v for v in vals if v is not None}, key=str)
        if len(kinds) != 2:
            raise GuessError(f"bipartiteLayout needs a field with exactly two values; {f.name} has {len(kinds)}")
        idx = {id(n): i for i, n in enumerate(nodes)}
        nbrs = [[] for _ in nodes]
        for e in g()._edges_list():
            a, b = idx.get(id(e._n1)), idx.get(id(e._n2))
            if a is not None and b is not None and a != b:
                nbrs[a].append(b)
                nbrs[b].append(a)
        rows = [[i for i, v in enumerate(vals) if v == k] for k in kinds]
        rows = [sorted(r, key=lambda i: (-len(nbrs[i]), str(nodes[i].name))) for r in rows]
        pos = {}
        for r in rows:
            for k, i in enumerate(r):
                pos[i] = k / max(len(r) - 1, 1)
        for sweep in range(12):
            r = rows[sweep % 2]
            bary = {i: (sum(pos[j] for j in nbrs[i]) / len(nbrs[i]) if nbrs[i] else pos[i]) for i in r}
            r.sort(key=lambda i: (bary[i], pos[i]))
            for k, i in enumerate(r):
                pos[i] = k / max(len(r) - 1, 1)
        P = np.zeros((len(nodes), 2))
        for i, v in enumerate(vals):
            P[i, 0] = pos.get(i, 0.5) * (BOX - 100) + 50
            P[i, 1] = BOX * (0.3 if v == kinds[0] else 0.7 if v == kinds[1] else 0.5)
        lay.apply(s, P)

    # ---- similarity and link prediction --------------------------------------
    @cmd
    def similarTo(node, method="jaccard", count=10, alpha=0.9, name="similarity"):
        """Scores every node by how similar it is to a given node, stores the
        score in a node field and returns the most similar nodes. Direction is
        ignored.

        Arguments:
            node    the node to compare against
            method  "jaccard" (shared neighbors / all neighbors of either), "dice"
                    (2 x shared / sum of degrees), "adamic_adar" (shared neighbors,
                    rare ones counting more), "regular" (regular equivalence,
                    Leicht, Holme and Newman: nodes are similar if their neighbors
                    are similar, so nodes with the same role score high even with
                    no neighbors in common) or "role" (GraphWave signatures, as
                    roleEmbed, so nodes in the same kind of position match wherever
                    they are, scored 1 / (1 + distance); up to 2000 nodes)
            count   how many of the most similar nodes to return
            alpha   for "regular": how much longer paths count (below 1)
            name    node field the scores are stored in

        Example: similarTo(v1, "regular")"""
        gr = g()
        me = _node_of(node)
        if str(method).lower() == "role":
            from .roles import role_similarity
            nodes, S = role_similarity(gr, me)
            f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
            for j, x in enumerate(nodes):
                f.set(x, 0.0 if x is me else float(S[j]))
            ranked = sorted((x for x in nodes if x is not me), key=lambda x: (-float(S[nodes.index(x)]), x._id))
            return GSet(ranked[:int(count)], f"most similar in role to {me._name}")
        if str(method).lower() == "regular":
            from .metrics import regular_similarity
            nodes, S = regular_similarity(gr, alpha)
            i = nodes.index(me)
            f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
            for j, x in enumerate(nodes):
                f.set(x, 0.0 if x is me else float(S[i, j]))
            ranked = sorted((x for x in nodes if x is not me), key=lambda x: (-float(S[i, nodes.index(x)]), x._id))
            return GSet(ranked[:int(count)], f"most similar to {me._name}")
        nbrs = {}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            nbrs.setdefault(e._n1, set()).add(e._n2)
            nbrs.setdefault(e._n2, set()).add(e._n1)
        mine = nbrs.get(me, set())
        m = str(method).lower()
        if m not in ("jaccard", "dice", "adamic_adar", "adamicadar", "aa"):
            raise GuessError('method should be "jaccard", "dice", "adamic_adar", "regular" or "role"')
        scores = {}
        for z in mine:                                   # only nodes sharing a neighbor score > 0
            for other in nbrs.get(z, ()):
                if other is not me:
                    scores.setdefault(other, 0.0)
        for other in scores:
            theirs = nbrs.get(other, set())
            common = mine & theirs
            if m == "jaccard":
                scores[other] = len(common) / len(mine | theirs)
            elif m == "dice":
                scores[other] = 2 * len(common) / (len(mine) + len(theirs))
            else:
                scores[other] = sum(1 / math.log(len(nbrs[z])) for z in common if len(nbrs[z]) > 1)
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for x in gr._nodes_list():
            f.set(x, float(scores.get(x, 0.0)))
        ranked = sorted((x for x, v in scores.items() if v > 0), key=lambda x: (-scores[x], x._id))
        return GSet(ranked[:int(count)], f"most similar to {me._name}")

    @cmd
    def predictLinks(count=20, method="adamic_adar", show=True, add=False, name="predicted", twoMode=None,
                     fields=None, threshold=None, pairs=None):
        """Lists likely missing edges: pairs of nodes that aren't linked but share
        neighbors. Returns the pairs as (node, node, score), best first. A node's
        neighbors never include itself, so self-loops are ignored (networkx and
        igraph count a loop as 2 in degree, and differ unless loops are dropped).
        Scores are on each method's own scale (jaccard 0-1, the others grow with
        shared neighbours), so a threshold suits one method. Edges added by an
        earlier add=true count as real ties: remove(predicted != None) first for a
        fresh prediction (it warns when there are some). evaluateLinks() tests how
        well a method would have predicted.

        Arguments:
            count      how many pairs to return (None: all that pass threshold)
            method     "adamic_adar" (shared neighbors, rare ones counting more),
                       "jaccard", "common" (count of shared neighbors),
                       "resource" (resource allocation), "pa" (preferential
                       attachment: degree times degree, for every pair; up to
                       3000 nodes), "sbm" (every unlinked pair, scored by how
                       little adding the edge would lengthen a degree-corrected
                       stochastic block model's description, averaged over
                       partitions sampled from its posterior: Peixoto's link
                       prediction; scores are log probability ratios) or
                       "embedding" (node2vec vectors, pair features Hadamard,
                       cosine and L2 distance, and a logistic regression trained
                       on the edges against as many random non-edges, as Neo4j's
                       link prediction pipeline; scores are probabilities 0-1);
                       with twoMode, "l3" (paths
                       of length 3, each counted 1/sqrt(degrees of its middle
                       nodes); Kovacs et al. 2019; used when method is left at its
                       default) or "sinh" (the odd part of the exponential of the
                       normalized network, Kunegis et al. 2010)
            show       true prints the pairs
            add        true also adds them as edges with their score in an edge
                       field, so remove(predicted < 0.5) drops weak ones,
                       showOnly(predicted != None) shows them all, colorize(predicted)
                       draws their strength, and undo() takes them away
            name       edge field the scores of added edges go in
            twoMode    in a two-mode network, the node field that says which side
                       each node is on: only pairs across the sides are scored
                       (the two ends of a missing link share no neighbors there)
            fields     node field or list of fields whose shared values count as
                       shared items, as in Adamic & Adar's original Friends and
                       Neighbors (2003): with adamic_adar each shared value adds
                       1/log(how many nodes have it), so a rare value counts more;
                       pairs then need a shared neighbor or a shared value. Can't
                       be given with twoMode
            threshold  keep only pairs scoring at least this (default: no limit)
            pairs      score these pairs instead, linked or not, in the order
                       given (0 for a pair with nothing shared): a list of
                       (node, node) or a set of edges; count and threshold
                       don't apply

        Example: predictLinks(threshold=0.5, count=None, add=true),
        predictLinks(pairs=[(v1, v2), (v3, v9)], method="pa")"""
        if twoMode is not None and fields is not None:
            raise GuessError("predictLinks: give twoMode= or fields=, not both")
        if pairs is not None and (twoMode is not None or add):
            raise GuessError("predictLinks: pairs= can't be given with twoMode= or add=true")
        if add:
            warn_predicted(name)
        if twoMode is not None:
            m = "l3" if method == "adamic_adar" else str(method).lower()
            out = two_mode_scores(twoMode, m, None if count is None and threshold is not None else int(count or 0))
            return predicted_tail(keep(out, count, threshold), m, show, add, name)
        from .measures import attribute_groups, link_scores
        from .extras import link_embedding_scores
        need("predictLinks")
        I = undirected()
        G = I.G
        nbrs = [set(G.neighbors(v)) for v in range(len(I.nodes))]
        m = str(method).lower()
        groups = attribute_groups(g(), fields, I.nodes, "predictLinks") if fields is not None else ()
        if m == "embedding" and fields is not None:
            raise GuessError('predictLinks: fields= doesn\'t go with method="embedding"')
        if pairs is not None:
            if m == "pa" and not groups:        # just these pairs: no need to score every pair
                scores = None
            else:
                scores = link_embedding_scores(nbrs) if m == "embedding" else link_scores(nbrs, m, groups, linked=True)
            out = []
            for p in pairs:
                a, b = (p._n1, p._n2) if hasattr(p, "_n1") else map(node, p)
                i, j = sorted((I.index[a._id], I.index[b._id]))
                out.append((a, b, float(len(nbrs[i]) * len(nbrs[j])) if scores is None else scores.get((i, j), 0.0)))
            return predicted_tail(out, m, show, False, name)
        scores = link_embedding_scores(nbrs) if m == "embedding" else link_scores(nbrs, m, groups)
        best = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        out = [(I.nodes[a], I.nodes[b], s) for (a, b), s in best]
        return predicted_tail(keep(out, count, threshold), m, show, add, name)

    def keep(out, count, threshold):
        """The best `count` (all if None) of the scored pairs at or above threshold."""
        if count is None and threshold is None:
            raise GuessError("predictLinks: give count= or threshold= (count=None alone would add every pair)")
        if threshold is not None:
            out = [r for r in out if r[2] >= float(threshold)]
        return out if count is None else out[:int(count)]

    def warn_predicted(name):
        fname = str(getattr(name, "name", name))
        f = g().edge_schema.get(fname)
        old = [e for e in g()._edges_list() if f is not None and f.get(e) is not None]
        if old:
            print(f"warning: {len(old)} edges already have a {fname} value from an earlier predictLinks(add=true). "
                  f"They count as real ties now, so they shape these scores and can't be predicted again; "
                  f"remove({fname} != None) first for a fresh prediction, or name= keeps the two sets apart")

    def two_mode_scores(field, m, count):
        from .twomode import two_mode
        R, C, M, _f, _s = two_mode(g(), field, None, None, "predictLinks")
        A = (M > 0).astype(float)
        du, dv = A.sum(1), A.sum(0)
        iu = np.where(du > 0, 1 / np.sqrt(np.maximum(du, 1)), 0.0)
        iv = np.where(dv > 0, 1 / np.sqrt(np.maximum(dv, 1)), 0.0)
        if m == "l3":
            S = A @ (iv[:, None] * A.T) @ (iu[:, None] * A)
        elif m == "sinh":
            U, sv, Vt = np.linalg.svd(iu[:, None] * A * iv[None, :], full_matrices=False)
            S = (U * np.sinh(sv)) @ Vt
        else:
            raise GuessError('with twoMode=, method should be "l3" or "sinh"')
        S = np.where(A > 0, -np.inf, S)
        flat = np.argsort(-S, axis=None, kind="stable")[:count]          # count None: every pair
        return [(R[i], C[j], float(S[i, j]))
                for i, j in zip(*np.unravel_index(flat, S.shape)) if np.isfinite(S[i, j]) and S[i, j] > 0]

    def predicted_tail(out, m, show, add, name):
        if show:
            for a, b, s in out:
                session.say((a, ">14"), " - ", (b, "<14"), f" {round(s, 4)}")
        if add and out:
            gr = g()
            fname = str(getattr(name, "name", name))
            f = gr.edge_schema.get(fname)
            if f is not None and f.type != "DOUBLE":
                raise GuessError(f"edge field {fname} holds text (an older predictLinks stored the method name "
                                 f"there), so it can't take scores; use another field, e.g. name=\"link_score\"")
            f = gr.addEdgeField(fname, "DOUBLE", None)
            made = []
            for a, b, sc in out:
                e = gr.addEdge(a, b, False)
                f.set(e, float(sc))
                made.append(e)
            session.say("added ", (f"{len(made)} predicted edges", made), f" ({f.name} = their {m} score)")
        return out

    # ---- patterns, cuts, flows -------------------------------------------------
    def pattern_graph(pattern):
        ig = module()
        if hasattr(pattern, "nodes") and hasattr(pattern, "is_directed"):       # networkx
            keys = list(pattern.nodes)
            idx = {k: i for i, k in enumerate(keys)}
            return ig.Graph(n=len(keys), edges=[(idx[a], idx[b]) for a, b in pattern.edges()],
                            directed=pattern.is_directed())
        pairs = list(pattern)
        if not pairs or not all(isinstance(p, (tuple, list)) and len(p) == 2 for p in pairs):
            raise GuessError('findPattern needs a pattern: a list of pairs like [("a","b"), ("b","c")] '
                             "or a networkx graph such as nx.cycle_graph(4)")
        keys = []
        for a, b in pairs:
            for k in (a, b):
                if k not in keys:
                    keys.append(k)
        idx = {k: i for i, k in enumerate(keys)}
        return ig.Graph(n=len(keys), edges=[(idx[a], idx[b]) for a, b in pairs])

    @cmd
    def findPattern(pattern, induced=False, limit=100):
        """Finds every place where a small pattern occurs in the graph (subgraph
        isomorphism, LAD algorithm). Returns the matches, each a set of nodes; the
        same nodes matched in another order count once.

        Arguments:
            pattern  a list of pairs, e.g. [("a","b"), ("b","c"), ("c","a")] for
                     triangles, or a networkx graph (after import networkx as nx:
                     nx.cycle_graph(4), nx.star_graph(3))
            induced  true requires no extra edges among the matched nodes
            limit    the most matches to return

        Example: findPattern([("a","b"), ("b","c"), ("c","a")])"""
        need("findPattern")
        P = pattern_graph(pattern)
        I = IG(g(), directed=bool(P.is_directed()))
        if P.vcount() > I.G.vcount():
            return GSet(annotation="no matches")
        maps = I.G.get_subisomorphisms_lad(P, induced=bool(induced))
        seen, out = set(), []
        for mp in maps:
            key = frozenset(mp)
            if key in seen:
                continue
            seen.add(key)
            out.append(GSet(sorted((I.nodes[v] for v in mp), key=lambda n: n._id), f"match {len(out)}"))
            if len(out) >= int(limit):
                break
        session.say((f"{len(out)} match{'es' if len(out) != 1 else ''}", out),
                    " (limit reached)" if len(out) >= int(limit) else "")
        return GSet(out, f"{len(out)} matches")

    @cmd
    def minCut(source, target, capacity=None):
        """Returns the fewest edges whose removal separates two nodes (direction
        ignored). Prints the cut's size.

        Arguments:
            source    the node on one side
            target    the node on the other side (a different node)
            capacity  an edge field: find the cut of least total capacity instead
                      (default: every edge counts 1)

        Example: minCut(v1, v9, capacity=weight)"""
        need("minCut")
        I = undirected()
        va, vb = I.vid(node(source)), I.vid(node(target))
        if va == vb:
            raise GuessError("minCut needs two different nodes")
        cap = None
        if capacity is not None:
            f = capacity if isinstance(capacity, Field) else g().edge_schema.get(str(capacity))
            if f is None or f.kind != EDGE:
                raise GuessError("capacity should be an edge field, e.g. minCut(v1, v9, capacity=weight)")
            cap = [sum(float(f.get(e) or 0) for e in es) for es in I.pairs]
        cut = I.G.mincut(source=va, target=vb, capacity=cap)
        edges = [e for k in cut.cut for e in I.pairs[k]]
        session.say(f"cut value {cut.value:g}: ", (f"{len(edges)} edges", edges))
        return GSet(sorted(edges, key=lambda e: e._id), f"cut between {I.nodes[va]._name} and {I.nodes[vb]._name}")

    @cmd
    def maxFlow(source, target, capacity=None, name="flow"):
        """Computes the maximum flow from source to target, following edge
        direction when the graph has directed edges. Each edge's flow is stored in
        an edge field; returns the total.

        Arguments:
            source    the node the flow starts at
            target    the node the flow ends at
            capacity  an edge field giving each edge's capacity (default: every
                      edge carries 1, so the flow counts edge-disjoint routes)
            name      edge field each edge's flow is stored in

        Example: maxFlow(v1, v9, capacity=weight)"""
        need("maxFlow")
        I = IG(g(), directed=None)
        va, vb = I.vid(node(source)), I.vid(node(target))
        if capacity is None:
            cap = None
        else:
            f = capacity if isinstance(capacity, Field) else g().edge_schema.get(str(capacity))
            if f is None:
                raise GuessError(f"no edge field {capacity!r}")
            cap = [max(0.0, sum(float(f.get(e) or 0) for e in es)) for es in I.pairs]
        flow = I.G.maxflow(va, vb, capacity=cap)
        ff = g().addEdgeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for e in g()._edges_list():
            ff.set(e, 0.0)
        for es, x in zip(I.pairs, flow.flow):
            for e in es:
                ff.set(e, abs(float(x)) / len(es))
        print(f"maximum flow {flow.value:g}")
        return float(flow.value)

    @cmd
    def personalizedPagerank(seq, damping=0.85, name="ppr"):
        """Ranks every node by how easily a random walk restarting at the given
        nodes reaches it: relevance to a chosen set. Returns the field.

        Arguments:
            seq      the node or nodes the walk restarts at (e.g. sel or v1)
            damping  chance the walk takes another step rather than restarting
            name     node field the scores are stored in

        Example: personalizedPagerank(sel)"""
        need("personalizedPagerank")
        I = IG(g(), directed=None)
        seeds = [I.vid(x) for x in elements_of(seq) if isinstance(x, Node)]
        if not seeds:
            raise GuessError("personalizedPagerank needs some nodes")
        vals = I.G.personalized_pagerank(damping=float(damping), reset_vertices=seeds,
                                         weights=I.positive_weights(), directed=I.directed)
        f = g().addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for n, v in zip(I.nodes, vals):
            f.set(n, float(v))
        return f

    @cmd
    def dominatorTree(root, name="idom"):
        """Follows directed edges from a root and finds, for every node it reaches,
        its immediate dominator: the last node every path from the root must pass
        through (who controls access to whom). Returns the nodes the root reaches.

        Arguments:
            root  the node to start from
            name  node field each node's immediate dominator (a node name) is
                  stored in; None for the root and nodes it can't reach

        Example: dominatorTree(v1)"""
        need("dominatorTree")
        I = IG(g(), directed=True)
        r = I.vid(node(root))
        dom = I.G.dominator(r, mode="out")
        f = g().addNodeField(str(getattr(name, "name", name)), STRING, None)
        reached = []
        for v, d in enumerate(dom):
            n = I.nodes[v]
            if v == r:
                f.set(n, None)
            elif d is None or (isinstance(d, (int, float)) and d < 0) or (isinstance(d, float) and math.isnan(d)):
                f.set(n, None)
            else:
                f.set(n, I.nodes[int(d)]._name)
                reached.append(n)
        return GSet(sorted(reached, key=lambda n: n._id), f"reached from {I.nodes[r]._name}")

    @cmd
    def largestCliques():
        """largestCliques() returns the largest cliques (groups where everyone is
        linked to everyone), each a set of nodes. Exponential in the worst
        case, fast on sparse graphs."""
        need("largestCliques")
        I = undirected()
        cl = I.G.largest_cliques()
        out = [GSet(sorted((I.nodes[v] for v in c), key=lambda n: n._id), f"clique {i}") for i, c in enumerate(cl)]
        session.say((f"{len(out)} cliques", out), f" of size {len(cl[0]) if cl else 0}")
        return GSet(out, f"{len(out)} largest cliques")

    @cmd
    def maxMatching(field=None):
        """Returns a largest set of edges with no node in two of them (pairs
        everyone it can).

        Arguments:
            field  in a two-mode network, a node field with two values: matches
                   only across them, using edge weights (default: any pairs,
                   ignoring weights)"""
        need("maxMatching")
        I = undirected()
        if field is None:
            # general graphs: networkx's blossom algorithm (O(n^3), fine to a few thousand nodes)
            from .algorithms import _nx
            nx = _nx()
            if len(I.nodes) > 5000:
                raise GuessError("maxMatching() on a general graph is slow beyond 5,000 nodes")
            H = nx.Graph(I.G.get_edgelist())
            out = []
            for v, w in nx.max_weight_matching(H, maxcardinality=True, weight=None):
                out.append(I.pairs[I.G.get_eid(v, w)][0])
            return GSet(sorted(out, key=lambda e: e._id), f"{len(out)} matched pairs")
        else:
            f = field_arg(field, "maxMatching")
            vals = [f.get(n) for n in I.nodes]
            kinds = sorted({v for v in vals if v is not None}, key=str)
            if len(kinds) != 2:
                raise GuessError(f"{f.name} should have exactly two values")
            m = I.G.maximum_bipartite_matching([v == kinds[1] for v in vals], weights=I.G.es["weight"])
        out = []
        for v, w in enumerate(m.matching):
            if w is not None and w > v:
                k = I.G.get_eid(v, w)
                out.append(I.pairs[k][0])
        return GSet(sorted(out, key=lambda e: e._id), f"{len(out)} matched pairs")

    # ---- graph surgery (no igraph needed) -----------------------------------------
    @cmd
    def simplify(combine="sum", loops=True):
        """Merges parallel edges between the same two nodes (and the same
        direction) into one, whose weight combines theirs. One undo step.

        Arguments:
            combine  how the weights combine: "sum", "max", "min", "mean" or
                     "first"; "last" keeps the last of them, all its fields
                     (as networkx's Graph keeps the last line of an edge list)
            loops    true also removes self-loops

        Example: simplify("max")"""
        how = {"sum": sum, "max": max, "min": min, "mean": lambda xs: sum(xs) / len(xs),
               "first": lambda xs: xs[0], "last": "last"}.get(str(combine).lower())
        if how is None:
            raise GuessError('combine should be "sum", "max", "min", "mean", "first" or "last"')
        gr = g()
        groups = {}
        loops_out = []
        for e in gr._edges_list():
            if e._n1 is e._n2:
                if loops:
                    loops_out.append(e)
                continue
            key = (e._n1._id, e._n2._id, True) if e._directed else (min(e._n1._id, e._n2._id), max(e._n1._id, e._n2._id), False)
            groups.setdefault(key, []).append(e)
        removed = list(loops_out)
        for es in groups.values():
            if len(es) > 1 and how == "last":
                removed += es[:-1]
            elif len(es) > 1:
                es[0].weight = how([_weight(e) for e in es])
                removed += es[1:]
        if removed:
            gr.remove(removed)
        note(f"removed {len(removed)} edges ({len(loops_out)} self-loops)")

    @cmd
    def rewire(times=None, name=None, seed=0, keep=None, degrees=True):
        """Makes a randomized copy of the graph in a new tab keeping every node's
        degree (repeated swaps of edge ends): the null model for "is this
        structure more than chance?". Compare e.g. transitivity() or modularity
        here and there. Edge weights travel with the swapped ends (as in R's
        rewire), and weight-aware commands such as fastGreedyClusters use
        them; for an unweighted null like R's sample_degseq, set every
        e.weight = 1 first. With degrees=false degrees change instead: each
        step moves one end of a random edge to a random node it isn't linked
        to, so a heavy-tailed graph drifts towards a random one. The new tab
        becomes the current graph, so rewire() again (in a loop) rewires the
        last copy in place: a chain of swaps, as a Markov chain sampler draws
        them. For draws that each start from the original, go back to it with
        use(its name) before each call; each call then replaces the tab of
        the same name, so a loop leaves one copy.

        Arguments:
            times    how many swaps or moves (default: 10 x the number of edges)
            name     name of the new tab (default: "rewired"); a tab of that
                     name is replaced, or rewired again if it is the current one
            seed     any number repeats the result; None varies it
            keep     a node field: only swap ends that share its value, so the
                     edges between each pair of values stay the same in number
                     (default: any swap)
            degrees  false moves edge ends at random instead of swapping them,
                     so degrees change (keep= then doesn't apply)

        Example: rewire(keep=kind) keeps a two-mode network two-mode (plants still
        only link to pollinators)"""
        gr = g()
        keep_name = None if keep is None else (keep.name if hasattr(keep, "name") else str(keep))
        if keep_name is not None and keep_name not in gr.node_schema:
            raise GuessError(f"keep= needs a node field (no node field {keep_name!r})")
        target = str(name) if name else "rewired"
        if target != session.workspaces["current"]:
            if target in session.workspaces["stored"]:
                session.ns["closeGraph"](target)
            session.ns["subgraph"](list(gr._nodes_list()), target)
        gr = g()
        keep_f = None if keep_name is None else gr.node_schema[keep_name]
        rnd = random.Random(seed)
        edges = [e for e in gr._edges_list() if e._n1 is not e._n2]
        if len(edges) < 2:
            return
        present = {frozenset((e._n1._id, e._n2._id)) for e in edges}
        where = {e._id: i for i, e in enumerate(edges)}
        n_swaps = int(times) if times is not None else 10 * len(edges)
        if not degrees:
            nodes, moved = gr._nodes_list(), 0
            for _ in range(n_swaps * 3):
                if moved >= n_swaps:
                    break
                i = rnd.randrange(len(edges))
                e = edges[i]
                a, b = (e._n1, e._n2) if rnd.random() < 0.5 else (e._n2, e._n1)
                c = rnd.choice(nodes)
                if c is a or frozenset((a._id, c._id)) in present:
                    continue
                w = _weight(e)
                gr.remove([e])
                present.discard(frozenset((a._id, b._id)))
                edges[i] = gr.addEdge(a, c, e._directed) if a is e._n1 else gr.addEdge(c, a, e._directed)
                edges[i].weight = w
                present.add(frozenset((a._id, c._id)))
                moved += 1
            session.scene()
            print(f"{moved} edge ends moved; degrees changed")
            return
        done = 0
        for _ in range(n_swaps * 3):
            if done >= n_swaps:
                break
            e1, e2 = rnd.sample(edges, 2)
            a, b, c, d = e1._n1, e1._n2, e2._n1, e2._n2
            if rnd.random() < 0.5:
                c, d = d, c
            if len({a._id, b._id, c._id, d._id}) < 4:
                continue
            if keep_f is not None and keep_f.get(b) != keep_f.get(d):
                continue       # the two ends swapped must be of the same kind
            k1, k2 = frozenset((a._id, d._id)), frozenset((c._id, b._id))
            if k1 in present or k2 in present:
                continue
            w1, w2 = _weight(e1), _weight(e2)
            gr.remove([e1, e2])
            present -= {frozenset((a._id, b._id)), frozenset((c._id, d._id))}
            n1 = gr.addEdge(a, d, e1._directed)
            n2 = gr.addEdge(c, b, e2._directed)
            n1.weight, n2.weight = w1, w2
            present |= {k1, k2}
            i1, i2 = where.pop(e1._id), where.pop(e2._id)
            edges[i1], edges[i2] = n1, n2
            where[n1._id], where[n2._id] = i1, i2
            done += 1
        session.scene()
        note(f"{done} swaps; degrees unchanged")

