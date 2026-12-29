"""Structural roles and whole-graph comparison, ported from karateclub (MIT) to numpy.

- GraphWave (Donnat, Zitnik, Hallac and Leskovec, KDD 2018): each node's heat
  wavelet (how heat placed on it spreads over the graph), summarized by its
  empirical characteristic function, so nodes that sit in the same kind of
  place (hubs of different clusters, bridges, leaves) get similar signatures
  even when far apart.
- NetLSD (Tsitsulin et al., KDD 2018): the heat trace of the normalized
  Laplacian over a range of time scales, a signature of the whole graph;
  graphs that look alike at every scale have close signatures.
"""
import numpy as np

from .model import DOUBLE, INT, GuessError, note

MAX_NODES = 2000          # both need a full eigendecomposition (n^2 memory, n^3 time)
WAVE_POINTS = np.linspace(0, 100, 25)       # GraphWave reference code's sample points
LSD_TIMES = np.logspace(-2, 2, 250)         # NetLSD's time scales


def _adjacency(nodes, pairs):
    idx = {n: i for i, n in enumerate(nodes)}
    A = np.zeros((len(nodes), len(nodes)))
    for a, b in pairs:
        i, j = idx.get(a), idx.get(b)
        if i is not None and j is not None and i != j:
            A[i, j] = A[j, i] = 1.0
    return A


def _graph_adjacency(graph):
    return _adjacency(graph._nodes_list(), ((e._n1, e._n2) for e in graph._edges_list()))


def _check_size(n, what):
    if n > MAX_NODES:
        # shortcut: exact eigendecomposition only; add Chebyshev/Lanczos approximations if bigger graphs need it
        raise GuessError(f"{what} handles up to {MAX_NODES} nodes (this graph has {n})")


def graphwave(A):
    """n x 100 structural signatures: two heat scales chosen as GraphWave's
    reference code does, 25 sample points, real and imaginary parts."""
    n = len(A)
    _check_size(n, "role detection")
    L = np.diag(A.sum(1)) - A
    lam, U = np.linalg.eigh(L)
    lam = np.clip(lam, 0, None)
    pos = lam[lam > 1e-8]
    l1 = pos[0] if len(pos) else 1.0          # the smallest non-zero eigenvalue (Fiedler value)
    smax, smin = -np.log(0.85) * np.sqrt(0.5 / l1), -np.log(0.95) * np.sqrt(0.5 / l1)
    parts = []
    for s in (smin, smax):
        W = (U * np.exp(-s * lam)) @ U.T      # column i: heat from node i after time s
        for t in WAVE_POINTS:
            parts.append(np.cos(t * W).mean(0))
            parts.append(np.sin(t * W).mean(0))
    return np.stack(parts, 1)


def heat_trace(A):
    """NetLSD signature: the normalized Laplacian's heat trace / n at 250 time scales."""
    n = len(A)
    _check_size(n, "compareGraphs")
    if n == 0:
        return np.zeros(len(LSD_TIMES))
    d = A.sum(1)
    inv = np.where(d > 0, 1 / np.sqrt(np.where(d > 0, d, 1)), 0.0)
    L = np.diag((d > 0).astype(float)) - inv[:, None] * A * inv[None, :]
    lam = np.linalg.eigvalsh(L)
    return np.exp(-np.outer(LSD_TIMES, lam)).sum(1) / n


def _kmeans(X, k, seed):
    """Lloyd's k-means from k-means++ seeds; labels 0..k-1."""
    rng = np.random.default_rng(seed)
    C = X[[rng.integers(len(X))]]
    while len(C) < k:
        d = ((X[:, None, :] - C[None]) ** 2).sum(2).min(1)
        C = np.vstack([C, X[rng.choice(len(X), p=d / d.sum()) if d.sum() > 0 else rng.integers(len(X))]])
    lab = np.zeros(len(X), np.intp)
    for _ in range(100):
        lab = ((X[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        new = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        if np.allclose(new, C):
            break
        C = new
    return lab


def kmeans_best(X, count, seed, starts=10):
    """k-means, the best of several starts (least spread within clusters); labels 0..count-1."""
    best = None
    for s in range(starts):
        lab = _kmeans(X, count, None if seed is None else seed + s)
        cost = sum(((X[lab == c] - X[lab == c].mean(0)) ** 2).sum() for c in set(lab.tolist()))
        if best is None or cost < best[0] - 1e-12:
            best = (cost, lab)
    return best[1]


def role_similarity(graph, node):
    """(nodes, similarity of every node to `node`, 1 / (1 + distance between signatures))."""
    nodes = graph._nodes_list()
    X = graphwave(_graph_adjacency(graph))
    d = np.linalg.norm(X - X[nodes.index(node)], axis=1)
    return nodes, 1 / (1 + d)


def install(session):
    def g():
        return session.graph

    def roleEmbed(dims=8, name="role"):
        """Gives every node coordinates that describe its position in the graph's
        structure rather than where it is: nodes playing the same part (the hubs
        of different clusters, bridges, leaves on the periphery) get close
        coordinates even when they are far apart. GraphWave (Donnat et al.
        2018): how heat placed on a node spreads over the graph, summarized and
        reduced to principal components. embed() instead puts nodes that are
        near each other close together. Up to 2000 nodes; direction and weights
        are ignored. Returns the fields.

        Arguments:
            dims  how many coordinates (principal components) to keep (default 8)
            name  prefix for the fields: role0, role1, ... (default "role")"""
        gr = g()
        nodes = gr._nodes_list()
        if len(nodes) < 3:
            raise GuessError("roleEmbed needs at least three nodes")
        X = graphwave(_graph_adjacency(gr))
        X = X - X.mean(0)
        U, S, _ = np.linalg.svd(X, full_matrices=False)
        k = min(int(dims), len(S))
        Y = U[:, :k] * S[:k]
        fields = []
        for c in range(k):
            f = gr.addNodeField(f"{name}{c}", DOUBLE, 0.0)
            for i, x in enumerate(nodes):
                f.set(x, float(Y[i, c]))
            fields.append(f)
        print(f"role coordinates for {len(nodes)} nodes in {k} dimensions: fields {name}0 ... {name}{k - 1}")
        return fields

    def roleClusters(count=4, seed=0, name="role_class"):
        """Groups nodes by the part they play in the graph's structure (GraphWave
        signatures, as roleEmbed, grouped by k-means): hubs with hubs, bridges
        with bridges, peripheral nodes with each other, wherever they are.
        Unlike communities, a role's nodes need not be connected. Returns the
        roles, largest first; colorize(role_class) shows them.
        similarTo(v, method="role") ranks the nodes most like one node.

        Arguments:
            count  how many roles (default 4; at least 2, at most the number of
                   nodes)
            seed   seed for k-means (default 0)
            name   node field to store each node's role in, 0 = the largest
                   (default "role_class")"""
        from .moreclusters import _ranked, _result
        gr = g()
        nodes = gr._nodes_list()
        k = int(count)
        if not 2 <= k <= len(nodes):
            raise GuessError("roleClusters needs 2 <= count <= the number of nodes")
        X = graphwave(_graph_adjacency(gr))
        X = (X - X.mean(0)) / np.where(X.std(0) > 1e-12, X.std(0), 1)
        lab = _kmeans(X, k, seed)
        ranked = _ranked([[nodes[i] for i in np.flatnonzero(lab == j)] for j in range(k)])
        f = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True
        for r, members in enumerate(ranked):
            for x in members:
                f.set(x, r)
        note(f"{len(ranked)} roles ({name}): sizes {', '.join(str(len(c)) for c in ranked)}")
        return _result(ranked, "role")

    def compareGraphs(*states, models=True, seed=0):
        """Says how alike whole graphs are, by NetLSD (Tsitsulin et al. 2018): how
        heat spreads over each graph at 250 time scales, from within a
        neighborhood to the whole graph, compared as a distance (0 =
        indistinguishable; only the order and relative size of distances mean
        anything). It compares the current graph with saved states (saveState):
        name some as the first arguments, or all are used. The nearest model
        hints at what kind of network this is. Returns a table, nearest first.
        Up to 2000 nodes; direction is ignored.

        Arguments:
            models  true (default) also compares with random graphs of the same
                    size: "random" (same nodes and edges), "same degrees" (edges
                    rewired, degrees kept), "scale-free" (Barabasi-Albert) and
                    "small-world" (Watts-Strogatz); false compares states only
            seed    seed for the random graphs (default 0)"""
        gr = g()
        nodes = gr._nodes_list()
        n, m = len(nodes), sum(1 for e in gr._edges_list() if e._n1 is not e._n2)
        if n < 3:
            raise GuessError("compareGraphs needs at least three nodes")
        mine = heat_trace(_graph_adjacency(gr))
        rows = []

        def add(label, A, state=None):
            edges = int(np.triu(A, 1).sum())
            rows.append({"graph": label, "nodes": len(A), "edges": edges,
                         "distance": round(float(np.linalg.norm(heat_trace(A) - mine)), 4),
                         **({"_run": {"graph": f"morph({state!r})\ncenter()"}} if state is not None else {})})

        for s in (states or list(gr.states)):
            snap = gr.state_lookup(s)
            add(f"state {s!r}", _adjacency(snap.shown_nodes(), ((e._n1, e._n2) for e in snap.shown_edges())), state=s)
        if models:
            from .algorithms import _nx
            nx = _nx()
            degs = [int(d) for d in _graph_adjacency(gr).sum(1)]
            k = max(2, 2 * round(m / n))
            nulls = {"random": nx.gnm_random_graph(n, m, seed=seed),
                     "same degrees": nx.Graph(nx.configuration_model(degs, seed=seed)),
                     "scale-free": nx.barabasi_albert_graph(n, max(1, min(n - 1, round(m / n))), seed=seed),
                     "small-world": nx.watts_strogatz_graph(n, min(k, n - 1), 0.1, seed=seed)}
            for label, G in nulls.items():
                G.remove_edges_from(list(nx.selfloop_edges(G)))
                add(label, nx.to_numpy_array(G, nodelist=range(n)))
        if not rows:
            raise GuessError("nothing to compare: saveState() some states, or use models=true")
        rows.sort(key=lambda r: r["distance"])
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    for fn in (roleEmbed, roleClusters, compareGraphs):
        session.register_command(fn.__name__, fn)
