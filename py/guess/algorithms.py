"""Graph algorithms backed by networkx (available in Pyodide via loadPackage)."""
import inspect
import random

from .model import scatter_position, INT, GSet, GuessError, note


def _plural(word):
    return word[:-1] + "ies" if word.endswith("y") else word + "s"


def store_partition(graph, groups, name, label, annotation=None):
    """Store groups of nodes as an INT node field `name` (0 = the largest group,
    -1 = in none; a node in several groups gets the largest one) and return them
    as the usual clustering result: a GSet of GSets labeled "<label> i",
    largest first. Shared by the *Clusters commands."""
    ranked = sorted((sorted(c, key=lambda n: n._id) for c in groups if c),
                    key=lambda c: (-len(c), c[0]._id))
    f = graph.addNodeField(str(getattr(name, "name", name)), INT, -1)
    which = {}
    for i, c in enumerate(ranked):
        for n in c:
            which.setdefault(n, i)
    for n in graph._nodes_list():
        f.set(n, which.get(n, -1))
    f.categorical = True          # group ids, not quantities: colorize/resize treat them as labels
    return GSet((GSet(c, f"{label} {i}") for i, c in enumerate(ranked)),
                annotation or f"{len(ranked)} {_plural(label)}")


def _nx():
    try:
        import networkx
    except ImportError:  # pragma: no cover - depends on environment
        raise GuessError("networkx is not available") from None
    return networkx


def to_networkx(graph, directed=None):
    nx = _nx()
    edges = graph._edges_list()
    if directed is None:
        directed = any(e._directed for e in edges)
    G = nx.DiGraph() if directed else nx.Graph()
    for n in graph._nodes_list():
        G.add_node(n)
    for e in edges:
        w = e._vals.get("weight", 1.0)
        G.add_edge(e._n1, e._n2, weight=w, edge=e)
        if directed and not e._directed:
            G.add_edge(e._n2, e._n1, weight=w, edge=e)
    return G


def _edge_values(graph, G, values):
    out = {}
    for (a, b), v in values.items():
        e = G.edges[a, b]["edge"]
        out[e] = max(v, out.get(e, 0.0))
    return out


# nodes x edges above which exact betweenness gets slow: in the browser 10k nodes
# of degree 6 (3e8) take 3.4 s and 100k (3e10) over two minutes
BETWEENNESS_HINT = 1e9


def _betweenness_hint(graph):
    n, m = len(graph._nodes), len(graph._edges)
    if n * m > BETWEENNESS_HINT:
        print(f"note: exact betweenness on {n:,} nodes may take minutes; "
              f"approxBetweenness(500) gives an estimate in seconds")


def _betweenness_nodes(graph):
    from . import igr
    _betweenness_hint(graph)
    if igr.module():
        return igr.betweenness_nodes(graph)
    nx = _nx()
    return nx.betweenness_centrality(to_networkx(graph), normalized=False)


def _betweenness_edges(graph):
    from . import igr
    _betweenness_hint(graph)
    if igr.module():
        return igr.betweenness_edges(graph)
    nx = _nx()
    G = to_networkx(graph)
    return _edge_values(graph, G, nx.edge_betweenness_centrality(G, normalized=False))


def _betweenness_sampled(graph, samples=None, seed=0, cutoff=None, edges=False):
    """Betweenness from `samples` random sources (Brandes & Pich 2007), scaled by
    n / samples so its expected value is the exact (unnormalised) one; samples=None
    uses every source. cutoff: only paths of at most that many steps (igraph)."""
    from . import igr
    nodes = graph._nodes_list()
    n = len(nodes)
    k = n if samples is None else min(int(samples), n)
    if n and k < 1:
        raise GuessError("samples should be at least 1")
    # the same draw networkx's k=/seed= makes, so both backends pick the same sources
    sources = None if k == n else random.Random(seed).sample(nodes, k)
    if igr.module():
        I = igr.IG(graph, directed=None, nodes=nodes)
        src = None if sources is None else [I.vid(v) for v in sources]
        f = I.G.edge_betweenness if edges else I.G.betweenness
        vals = f(directed=I.directed, cutoff=cutoff, sources=src)
        vals = [v * n / k for v in vals] if sources is not None else vals
        return I.edge_values(vals) if edges else I.node_values(vals)
    if cutoff is not None:
        igr.need("cutoff=")
    nx = _nx()
    G = to_networkx(graph)
    kk = None if sources is None else k
    if edges:
        return _edge_values(graph, G, nx.edge_betweenness_centrality(G, k=kk, seed=seed, normalized=False))
    return nx.betweenness_centrality(G, k=kk, seed=seed, normalized=False)


def _girvan_newman_nx(graph, wname):
    """edgeBetweennessClusters' splits by networkx (when igraph isn't loaded):
    (a function yielding each split, the set of all nodes, None: GUESS's
    modularity scores the splits)."""
    from .analysis import _weighted_nx
    nx = _nx()
    G = _weighted_nx(graph, False, wname)
    cut = None
    if wname:
        def cut(H):          # networkx's default, with strengths as lengths 1/w
            b = nx.edge_betweenness_centrality(H, weight=lambda _u, _v, d: 1.0 / d["weight"])
            return max(b, key=b.get)
    def levels_of():         # the split into components first, as igraph lists it
        comps = list(nx.connected_components(G))
        if len(comps) > 1:
            yield tuple(comps)
        if G.number_of_edges():
            yield from nx.community.girvan_newman(G, cut)
    return levels_of, set(G.nodes), None


def _girvan_newman_igraph(graph, wname):
    """_girvan_newman_nx's splits by igraph, on the same graph and edge order
    (so ties mostly break alike), and a function giving a split's modularity."""
    from . import igr
    _ig, H, nodes, _e, w = igr.from_graph(
        graph, weight=wname and (lambda e: igr._louvain_weight(e, wname)), directed=False)
    at = {n: i for i, n in enumerate(nodes)}

    def modularity(split):
        member = [0] * len(nodes)
        for k, c in enumerate(split):
            for n in c:
                member[at[n]] = k
        return H.modularity(member, weights=w) if H.ecount() else 0.0

    def sets(membership):
        groups = {}
        for v, c in enumerate(membership):
            groups.setdefault(c, set()).add(nodes[v])
        return tuple(groups.values())

    def levels_of():
        loops = {k for k, (a, b) in enumerate(H.get_edgelist()) if a == b}    # girvan_newman drops them too
        K = H.copy()
        K.delete_edges(sorted(loops))
        n, c = K.vcount(), len(K.connected_components())
        if c > 1:
            yield sets(K.connected_components().membership)
        if not K.ecount():
            return
        if not w:
            D = K.community_edge_betweenness(directed=False)
            for k in range(c + 1, n + 1):
                yield sets(D.as_clustering(k).membership)
            return
        # igraph's weights= ranks edges by betweenness / weight (Newman 2004),
        # not betweenness with lengths 1/weight, so remove edges one by one here
        lengths = [1.0 / x for k, x in enumerate(w) if k not in loops]
        b = K.edge_betweenness(directed=False, weights=lengths)
        while K.ecount():
            top = max(range(len(b)), key=b.__getitem__)
            u, v = K.es[top].tuple
            K.delete_edges(top)
            del lengths[top], b[top]
            part = set(K.subcomponent(u))
            split = v not in part
            if split:
                part |= set(K.subcomponent(v))
            # only betweenness inside the piece that lost the edge changes
            fresh = K.edge_betweenness(directed=False, weights=lengths, sources=sorted(part))
            for k, (x, _y) in enumerate(K.get_edgelist()):
                if x in part:
                    b[k] = fresh[k]
            if split:
                yield sets(K.connected_components().membership)
    return levels_of, set(nodes), modularity


def install(session):
    g = session.graph   # computed fields (betweenness, pagerank, ...) live in analysis.py

    def edgeBetweennessClusters(count=None, name="edgebetweenness_class", levels=False, weight=None):
        """Splits the graph into communities with Girvan-Newman (removing the
        edges of highest betweenness), stores each node's community in a field
        (0 = largest) and returns the communities. With no count it removes
        every edge once and keeps the split of highest modularity.

        Arguments:
            count   how many communities to split into (it stops at the first
                    split with at least this many); default: the split of
                    highest modularity
            name    node field to store each node's community in
            levels  true returns every split instead, from the components
                    (or 2 communities) up to one per node (nothing is
                    stored); modularity(split) scores one
            weight  an edge field of tie strengths (default: unweighted):
                    betweenness then takes 1/weight as each edge's length,
                    and modularity weighs edges by it

        Example: edgeBetweennessClusters()"""
        from . import igr
        wname = igr.weight_name(g, weight, "edgeBetweennessClusters")
        if igr.module():
            levels_of, everyone, q = _girvan_newman_igraph(g, wname)
        else:
            levels_of, everyone, q = _girvan_newman_nx(g, wname)
        if count is None or levels:
            splits = list(levels_of())
            if levels:
                return [store_partition_sets(s) for s in splits]
            if not splits:
                return store_partition(g, [everyone], name, "community")
            q = q or (lambda s: session.ns["modularity"](list(s), weight=wname))
            scores = [q(s) for s in splits]
            best = max(range(len(splits)), key=scores.__getitem__)
            note(f"modularity {scores[best]:.4f} ({igr.weight_note(wname)}): {len(splits[best])} communities")
            return store_partition(g, splits[best], name, "community")
        comps = None
        for level in levels_of():
            comps = level
            if len(level) >= count:
                break
        comps = comps or [everyone]
        return store_partition(g, comps, name, "community")

    def store_partition_sets(groups):
        ranked = sorted((sorted(c, key=lambda n: n._id) for c in groups), key=lambda c: (-len(c), c[0]._id))
        return GSet((GSet(c, f"community {i}") for i, c in enumerate(ranked)), f"{len(ranked)} communities")

    def weakComponentClusters(name="weakcomponent_class"):
        """The connected components (ignoring edge direction), largest first;
        each node's component number is stored in a field (0 = largest).

        Arguments:
            name  node field to store each node's component in"""
        nx = _nx()
        comps = nx.connected_components(to_networkx(g, directed=False))
        return store_partition(g, comps, name, "component")

    def biComponentClusters(name="bicomponent_class"):
        """The biconnected components (ignoring edge direction), largest first.
        A cut node belongs to several; its field holds the largest one it is
        in, and -1 for nodes in none (isolated nodes).

        Arguments:
            name  node field to store each node's component in"""
        nx = _nx()
        comps = nx.biconnected_components(to_networkx(g, directed=False))
        return store_partition(g, comps, name, "bicomponent")

    session.register_command("biComponentClusters", biComponentClusters)

    # ---- generators (replace the current graph; nodes are named nd0, nd1, ...) ----
    def make_from(G, label):
        directed = G.is_directed()
        g.clear()
        add_born(G)
        index = {}
        for i, v in enumerate(G.nodes):
            n = g.addNode(f"nd{i}")
            n.label = f"nd{i}"
            if "born" in G.nodes[v]:
                n.born = G.nodes[v]["born"]
            if "gx" in G.nodes[v]:
                n.gx, n.gy = G.nodes[v]["gx"], G.nodes[v]["gy"]
            pos = G.nodes[v].get("pos")
            if pos is not None:
                n.x, n.y = 50 + 900 * pos[0], 50 + 900 * pos[1]
            else:
                n.x, n.y = scatter_position(n._name)
            index[v] = n
        for a, b in G.edges():
            e = g.addEdge(index[a], index[b], directed)
            if "born" in G.edges[a, b]:
                e.born = G.edges[a, b]["born"]
        session.scene()
        note(f"generated {label}: {len(g._nodes)} nodes, {len(g._edges)} edges")

    def add_born(G):
        """Growth models record when each node (and edge) arrived: a `born` field, for revealUpTo;
        grid models record each node's grid coordinates, gx and gy."""
        if any("born" in d for _v, d in G.nodes(data=True)):
            g.addNodeField("born", INT, 0)
            g.addEdgeField("born", INT, 0)
        if any("gx" in d for _v, d in G.nodes(data=True)):
            g.addNodeField("gx", INT, 0)
            g.addNodeField("gy", INT, 0)

    def gen(name, doc, build):
        def fn(*args, seed=0, **kw):
            # seeded by default (seed=None for a different graph each time): networkx's generators draw
            # from Python's random module, so the same arguments give the same graph everywhere
            nx = _nx()
            try:
                inspect.signature(build).bind(nx, *args, **kw)
            except TypeError as err:
                hint = ("; it has no layout= (it never lays out: the console lays out a new graph after "
                        "the line, a script leaves it unplaced)" if "layout" in kw else f" ({err})")
                raise GuessError("usage: " + doc.split(":")[0] + hint) from None
            state = random.getstate()
            if seed is not None:
                random.seed(seed)
            try:
                G = build(nx, *args, **kw)
            finally:
                if seed is not None:
                    random.setstate(state)
            make_from(G, name)
        fn.__name__ = name
        fn.__doc__ = (doc + "\n\nArguments:\n    seed  picks the random graph: the same seed gives the same"
                      "\n          graph; None gives a new one each time")
        session.register_command(name, fn)

    gen("makeSimpleRandom", "makeSimpleRandom(nodes, edges): uniform random undirected graph.",
        lambda nx, n, m: _igraph_or(lambda ig: ig.Graph.Erdos_Renyi(int(n), m=int(m)),
                                    lambda: nx.gnm_random_graph(int(n), int(m))))
    gen("makeSimpleDirectedRandom", "makeSimpleDirectedRandom(nodes, edges): uniform random directed graph.",
        lambda nx, n, m: _igraph_or(lambda ig: ig.Graph.Erdos_Renyi(int(n), m=int(m), directed=True),
                                    lambda: nx.gnm_random_graph(int(n), int(m), directed=True)))
    gen("makeErdosRenyiRandom", "makeErdosRenyiRandom(nodes, p, directed=false): each edge present with "
        "probability p, G(n, p); directed=true draws each ordered pair (a -> b) on its own, as R's "
        "sample_gnp(directed=TRUE).",
        lambda nx, n, p, directed=False: _igraph_or(
            lambda ig: ig.Graph.Erdos_Renyi(int(n), float(p), directed=bool(directed)),
            lambda: nx.gnp_random_graph(int(n), float(p), directed=bool(directed))))
    gen("makeBarabasiAlbertRandom",
        "makeBarabasiAlbertRandom(vert, edges, evolve): preferential attachment; starts from "
        "`vert` nodes and adds `evolve` nodes with `edges` edges each. The field `born` records the "
        "step each node and edge arrived (0 for the seeds), so revealUpTo(step) can replay the growth.",
        lambda nx, v, m, ev: _barabasi(nx, int(v), int(m), int(ev)))
    gen("makeBarabasiAlbert",
        "makeBarabasiAlbert(nodes, edges): the textbook Barabasi-Albert model, as A First Course in "
        "Network Science builds it: starts from a clique of edges + 1 nodes, and each new node links to "
        "`edges` different nodes chosen with probability proportional to their degree, so the graph is "
        "connected (networkx's barabasi_albert_graph starts from a star instead: `edges` * (edges - 1) / 2 "
        "fewer edges). The field `born` records the step each node and edge arrived (0 for the clique). "
        "makeBarabasiAlbertRandom is the original GUESS generator (degree + 1, from isolated seeds, as "
        "R's sample_pa with directed=FALSE). For directed preferential attachment (sample_pa's default) "
        "use makePriceModel(n, c=edges, a=1).",
        lambda nx, n, m: _born(nx.barabasi_albert_graph(int(n), int(m), initial_graph=nx.complete_graph(int(m) + 1)),
                               int(m)))
    gen("makeKleinbergRandom",
        "makeKleinbergRandom(size, clust): Kleinberg small world on a size x size grid with "
        "one long-range edge per node, chosen with probability ~ distance^-clust; the fields gx and gy "
        "give each node's grid coordinates (for greedy routing by lattice distance).",
        lambda nx, n, r: _kleinberg(nx, int(n), float(r)))
    gen("makeLattice1DRandom", "makeLattice1DRandom(nodes, toroidal): a path (or ring if toroidal).",
        lambda nx, n, tor: _with_ring_pos(nx.cycle_graph(int(n)) if tor else nx.path_graph(int(n))))
    gen("makeLattice2DRandom", "makeLattice2DRandom(size, toroidal): a size x size grid (torus if toroidal).",
        lambda nx, n, tor: _grid(nx, int(n), bool(tor)))
    gen("makeEppsteinRandom",
        "makeEppsteinRandom(nodes, edges, r): power-law graph by r rounds of degree-biased "
        "rewiring of a uniform random graph (Eppstein & Wang).",
        lambda nx, n, m, r: _eppstein(nx, int(n), int(m), int(r)))

    session.register_command("edgeBetweennessClusters", edgeBetweennessClusters)
    session.register_command("weakComponentClusters", weakComponentClusters)


def _igraph_or(fast, slow):
    """fast(igraph) as a networkx graph when igraph is loaded, else slow(). igraph draws
    from Python's random module, which gen() has seeded."""
    from . import igr
    ig = igr.module()
    return slow() if ig is None else igr.nx_graph(fast(ig))


def _barabasi(nx, v, m, evolve):
    """Preferential attachment: each new node links to m existing nodes chosen
    with probability proportional to (degree + 1), so isolated seeds can be hit.
    `pool` holds every node once plus once per incident edge end (linear time)."""
    from . import igr
    v = max(v, 1)
    ig = igr.module()
    if ig is not None:      # the same rule; igraph draws from the random module gen() seeded
        G = igr.nx_graph(ig.Graph.Barabasi(v + evolve, m, zero_appeal=1, implementation="psumtree",
                                           start_from=ig.Graph(v)))
        nx.set_node_attributes(G, {u: max(0, u - v + 1) for u in G}, "born")
        nx.set_edge_attributes(G, {(a, b): max(0, max(a, b) - v + 1) for a, b in G.edges}, "born")
        return G
    G = nx.empty_graph(v)
    nx.set_node_attributes(G, 0, "born")        # the seed nodes arrive at step 0
    pool = list(G.nodes)
    for step in range(1, evolve + 1):
        new = G.number_of_nodes()
        k = min(m, new)
        chosen = set()
        while len(chosen) < k:
            chosen.add(random.choice(pool))
        G.add_node(new, born=step)
        pool.append(new)
        for t in chosen:
            G.add_edge(new, t, born=step)
            pool += [new, t]
    return G


def _born(G, m):
    """born for networkx's barabasi_albert_graph from m + 1 nodes: those are step 0, node i arrives at step i - m."""
    for u in G:
        G.nodes[u]["born"] = max(0, u - m)
    for a, b in G.edges:
        G.edges[a, b]["born"] = max(0, max(a, b) - m)
    return G


def _kleinberg(nx, size, r):
    G = nx.navigable_small_world_graph(size, p=1, q=1, r=r, dim=2)
    H = nx.Graph()
    for (i, j) in G.nodes:
        H.add_node((i, j), pos=(i / max(size - 1, 1), j / max(size - 1, 1)), gx=i, gy=j)
    for a, b in G.edges:
        if a != b:
            H.add_edge(a, b)
    return H


def _grid(nx, size, tor):
    G = nx.grid_2d_graph(size, size, periodic=tor)
    for (i, j) in G.nodes:
        G.nodes[(i, j)]["pos"] = (i / max(size - 1, 1), j / max(size - 1, 1))
    return G


def _with_ring_pos(G):
    import math
    k = G.number_of_nodes()
    for i, v in enumerate(G.nodes):
        a = 2 * math.pi * i / max(k, 1)
        G.nodes[v]["pos"] = (0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a))
    return G


def _eppstein(nx, n, m, r):
    G = nx.gnm_random_graph(n, m)
    nodes = list(G.nodes)
    for _ in range(r):
        edges = list(G.edges)
        if not edges:
            break
        a, b = random.choice(edges)
        # pick an endpoint pair biased toward high degree
        x = random.choice(nodes)
        degs = [G.degree(v) + 1 for v in nodes]
        y = random.choices(nodes, weights=degs)[0]
        if x != y and not G.has_edge(x, y):
            G.remove_edge(a, b)
            G.add_edge(x, y)
    return G
