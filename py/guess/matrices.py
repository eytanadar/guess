"""The graph as a matrix and as a whole: the adjacency matrix and walk counts, the
complement graph, distances between two graphs (edge Jaccard, the Jensen-Shannon
divergence of degree distributions, the D-measure of Schieber et al. 2017, NetSimile,
portrait divergence, Hamming-Ipsen-Mikhailov and DeltaCon, as netrd computes them), and Euler paths and circuits with eulerize (networkx's).
"""
import math

import numpy as np

from . import igr
from .algorithms import _nx
from .communication import NodeMatrix
from .model import GSet, GuessError


def js_divergence(P, Q):
    """Jensen-Shannon divergence in bits of two histograms (each scaled to sum 1), as
    netrd's utilities.entropy.js_divergence."""
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    P, Q = P / P.sum(), Q / Q.sum()
    M = (P + Q) / 2

    def kl(X):
        on = X > 0
        return float((X[on] * np.log2(X[on] / M[on])).sum())
    jsd = (kl(P) + kl(Q)) / 2
    return 0.0 if math.isclose(jsd, 0.0, abs_tol=1e-8) else jsd


def _pad(P, Q, front=False):
    m = max(len(P), len(Q))
    return [np.pad(np.asarray(X, float), (m - len(X), 0) if front else (0, m - len(X))) for X in (P, Q)]


def _dispersion(n, pairs):
    """(network node dispersion, mean node-distance distribution) of netrd's DMeasure."""
    ig = igr.need("graphDistance")
    D = np.array(ig.Graph(n=n, edges=[p for p in pairs if p[0] != p[1]]).distances(), float)
    if not np.isfinite(D).all():
        raise GuessError("graphDistance: the D-measure needs connected graphs")
    nd = np.zeros((n, n))
    for i in range(n):
        nd[i] = np.bincount(D[i].astype(np.int64), minlength=n + 1)[1:n + 1]
    nd /= n - 1
    pdfm = nd.mean(0)
    p = pdfm[pdfm > 0] / pdfm.sum()
    on = nd > 0
    entr = -(nd[on] * np.log(nd[on])).sum()
    return max(0.0, float(-(p * np.log(p)).sum()) - entr / n) / math.log(D.max() + 1), pdfm


def _alpha_prob(A, niter=50):
    """netrd's alpha_centrality_prob: alpha centralities (alpha = 1/N) as a distribution."""
    n = len(A)
    s = A.sum(1)
    cr = s.copy()
    for _ in range(niter):
        cr = s + A @ cr / n
    r = np.sort(cr / (n - 1) / n ** 2)
    return np.append(r, max(0.0, 1 - r.sum()))


def d_measure(n1, pairs1, n2, pairs2, w=(0.45, 0.45, 0.10)):
    """netrd's DMeasure (Schieber et al. 2017) of two undirected graphs given as node
    counts and lists of index pairs."""
    nnd1, pdf1 = _dispersion(n1, pairs1)
    nnd2, pdf2 = _dispersion(n2, pairs2)
    first = math.sqrt(js_divergence(*_pad(pdf1, pdf2)))
    second = abs(math.sqrt(nnd1) - math.sqrt(nnd2))

    def adj(n, pairs):
        A = np.zeros((n, n))
        for a, b in pairs:
            A[a, b] = A[b, a] = 1
        return A
    A1, A2 = adj(n1, pairs1), adj(n2, pairs2)
    C1, C2 = 1 - A1 - np.eye(n1), 1 - A2 - np.eye(n2)            # complements, no self-loops
    np.fill_diagonal(C1, 0)
    np.fill_diagonal(C2, 0)
    third = 0.5 * (math.sqrt(js_divergence(*_pad(_alpha_prob(A1), _alpha_prob(A2), True)))
                   + math.sqrt(js_divergence(*_pad(_alpha_prob(C1), _alpha_prob(C2), True))))
    return w[0] * first + w[1] * second + w[2] * third


def _moments(X):
    """Mean, median, std, skewness and excess kurtosis of each column (biased, as
    scipy.stats.skew and kurtosis; nan for a constant column)."""
    m = X.mean(0)
    d = X - m
    m2 = (d ** 2).mean(0)
    flat = m2 <= (np.finfo(float).eps * m) ** 2
    with np.errstate(all="ignore"):
        sk = np.where(flat, np.nan, (d ** 3).mean(0) / m2 ** 1.5)
        ku = np.where(flat, np.nan, (d ** 4).mean(0) / m2 ** 2 - 3)
    return np.stack([m, np.median(X, 0), np.sqrt(m2), sk, ku], 1).ravel()


def _netsimile_signature(n, pairs):
    """netrd's NetSimile signature: 5 moments of 7 node features (degree, clustering,
    neighbours' mean degree and clustering, edges in and out of the ego network,
    nodes two steps away)."""
    adj = [set() for _ in range(n)]
    for a, b in pairs:
        adj[a].add(b)
        adj[b].add(a)
    k = np.array([len(x) for x in adj], float)
    tri = np.array([sum(len(adj[v] & adj[u]) for u in adj[v]) / 2 for v in range(n)])
    with np.errstate(all="ignore"):
        cl = np.nan_to_num(tri / (k * (k - 1) / 2))
    rows = []
    for v in range(n):
        nb = list(adj[v])
        ego = adj[v] | {v}
        inside = sum(len(adj[u] & ego) for u in ego) / 2
        two = set().union(*(adj[u] for u in nb)) - ego
        rows.append([k[v], cl[v], k[nb].mean() if nb else 0, cl[nb].mean() if nb else 0,
                     inside, sum(len(adj[u] - ego) for u in ego), len(two)])
    return _moments(np.array(rows, float))


def netsimile(n1, pairs1, n2, pairs2):
    """netrd's NetSimile (Berlingerio et al. 2012): the Canberra distance of the two
    signatures; terms that are 0/0 or nan are skipped, as in scipy's canberra."""
    u, v = _netsimile_signature(n1, pairs1), _netsimile_signature(n2, pairs2)
    with np.errstate(all="ignore"):
        return float(np.nansum(np.abs(u - v) / (np.abs(u) + np.abs(v))))


def portrait_divergence(n1, pairs1, n2, pairs2):
    """netrd's PortraitDivergence (Bagrow and Bollt 2019): B[l, k] counts the nodes
    with k nodes at distance l, with netrd's 101 percentile bin edges over the
    distances that occur; the Jensen-Shannon divergence (bits) of P(k|l) P(l)."""
    ig = igr.need("graphDistance")
    Ds = [np.array(ig.Graph(n=n, edges=list(p)).distances(), float) for n, p in ((n1, pairs1), (n2, pairs2))]
    edges = np.percentile(np.unique(np.concatenate([D[np.isfinite(D)] for D in Ds])), np.arange(101))
    Ps = []
    for D in Ds:
        n = len(D)
        B = np.zeros((100, max(n1, n2) + 1))
        for row in D:
            h, _ = np.histogram(row[np.isfinite(row)], edges)
            B[np.arange(100), h] += 1
        f = B @ np.arange(B.shape[1])
        Ps.append((B / n * (f / f.sum())[:, None]).ravel())
    return js_divergence(*Ps)


def deltacon(A1, A2):
    """netrd's DeltaCon (Koutra et al. 2013), exact: the root euclidean (Matusita)
    distance of the affinity matrices inv(I + e^2 D - e A), e = 1 / (1 + max degree)."""
    def affinity(A):
        D = np.diag(A.sum(1))
        e = 1 / (1 + D.max())
        return np.linalg.inv(np.eye(len(A)) + e * e * D - e * A)
    return float(np.sqrt(((np.sqrt(affinity(A1)) - np.sqrt(affinity(A2))) ** 2).sum()))


def _half_line(p, q):
    """The integral over w from 0 to infinity of 1 / ((w - p)(w - q)), p and q off the real line."""
    with np.errstate(all="ignore"):
        J = (np.log(-q) - np.log(-p)) / (p - q)
    return np.where(np.isclose(p, q, rtol=1e-8, atol=0), -1 / p, J)


def _lorentz_l2(c, w, g):
    """The integral over w >= 0 of (sum c_i g / ((w - w_i)^2 + g^2))^2, in closed form
    (netrd integrates numerically)."""
    z = w + 1j * g
    total = 0.0
    for s in range(0, len(z), 512):                 # blocks keep the pair matrix small
        p = z[s:s + 512, None]
        total += c[s:s + 512] @ (_half_line(p, z.conj()) - _half_line(p, z)).real @ c / 2
    return float(total)


def _ipsen_mikhailov(A1, A2, g):
    """netrd's Ipsen-Mikhailov distance: the L2 distance of the Lorentzian-smoothed
    spectral densities (Laplacian frequencies, the zero mode dropped) on w >= 0."""
    n = len(A1)
    ws = [np.sqrt(np.abs(np.linalg.eigvalsh(np.diag(A.sum(1)) - A)[1:])) for A in (A1, A2)]
    norms = [(n - 1) * np.pi / 2 + np.arctan(w / g).sum() for w in ws]
    c = np.concatenate([np.full(n - 1, 1 / norms[0]), np.full(n - 1, -1 / norms[1])])
    return math.sqrt(max(0.0, _lorentz_l2(c, np.concatenate(ws), g)))


def _him_hwhm(n):
    """The Lorentzian half-width that puts the empty and the complete graph on n nodes
    at Ipsen-Mikhailov distance 1 (netrd's _get_hwhm_undirected)."""
    def im(g):
        c = np.array([1 / (np.pi / 2), -1 / (np.pi / 2 + math.atan(math.sqrt(n) / g))])
        return _lorentz_l2(c, np.array([0.0, math.sqrt(n)]), g)
    lo, hi = 1e-4, 1e4                              # im falls from far above 1 to near 0
    for _ in range(100):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if im(mid) > 1 else (lo, mid)
    return math.sqrt(lo * hi)


def hamming_ipsen_mikhailov(A1, A2, xi=1.0):
    """netrd's HammingIpsenMikhailov (Jurman et al. 2015), undirected:
    sqrt(H^2 + xi IM^2) / sqrt(1 + xi)."""
    n = len(A1)
    H = np.abs(A1 - A2).sum() / (n * (n - 1))
    IM = _ipsen_mikhailov(A1, A2, _him_hwhm(n))
    return float(math.sqrt(H * H + xi * IM * IM) / math.sqrt(1 + xi))


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    @cmd
    def adjacencyMatrix(order=None, weight=None, power=1):
        """The adjacency matrix (networkx's to_numpy_array): row a, column b
        counts the edges from a to b (undirected edges both ways, a self-loop
        once, parallel edges added up). .values is the numpy array, .nodes
        the order of its rows; .at(a, b), .row(v) and .show() as for
        distances(). power=k gives A^k, whose entries count the walks of k
        steps (the diagonal of A^3 is twice each node's triangles).
        makeFromMatrix turns a matrix back into a graph.

        Arguments:
            order   the nodes, in the order of the rows (default: every node,
                    in the graph's order); a subset gives that part only
            weight  an edge field to add up instead of counting edges
            power   multiply the matrix by itself this many times

        Example: adjacencyMatrix(power=3).at(v1, v1)"""
        gr = g()
        nodes = gr._nodes_list() if order is None else [gr._resolve(x) for x in order]
        idx = {v: i for i, v in enumerate(nodes)}
        if len(idx) != len(nodes):
            raise GuessError("adjacencyMatrix: order lists a node twice")
        power = int(power)
        if power < 1:
            raise GuessError("adjacencyMatrix: power should be 1 or more")
        wname = None if weight is None else str(getattr(weight, "name", weight))
        if wname is not None and wname not in gr.edge_schema:
            raise GuessError(f"adjacencyMatrix: there's no edge field {wname!r}")
        A = np.zeros((len(nodes), len(nodes)))
        for e in gr._edges_list():
            a, b = idx.get(e._n1), idx.get(e._n2)
            if a is None or b is None:
                continue
            try:
                w = 1.0 if wname is None else float(e._vals.get(wname, gr.edge_schema[wname].default))
            except (TypeError, ValueError):
                raise GuessError(f"adjacencyMatrix: {wname} has values that aren't numbers") from None
            A[a, b] += w
            if not e._directed and a != b:
                A[b, a] += w
        M = np.linalg.matrix_power(A, power)
        return NodeMatrix(session, nodes, M, "adjacency matrix" if power == 1 else f"walks of {power} steps")

    @cmd
    def complementGraph(name=None):
        """Opens the complement in a new tab: the same nodes, linked exactly
        where this graph has no edge (networkx's complement; no self-loops).
        Directed if any edge is. use() goes back.

        Arguments:
            name  the new tab's name (default: "complement")

        Example: complementGraph()"""
        gr = g()
        nodes = gr._nodes_list()
        directed = any(e._directed for e in gr._edges_list())
        have = set()
        for e in gr._edges_list():
            have.add((e._n1._name, e._n2._name))
            if not directed or not e._directed:
                have.add((e._n2._name, e._n1._name))
        names = [v._name for v in nodes]
        new = [(a, b) for i, a in enumerate(names) for b in (names if directed else names[i + 1:])
               if a != b and (a, b) not in have]
        session.ns["subgraph"](nodes, str(name) if name else "complement")
        g2 = g()
        g2.remove(g2._edges_list(), keep=False)
        for a, b in new:
            g2.addEdge(g2._nodes[a], g2._nodes[b], directed)
        session.scene()
        print(f"{len(new)} edges in the complement")

    def tab(name):
        """(node names, unordered name pairs) of a graph of the session, direction ignored."""
        ws = getattr(session, "workspaces", None)
        name = str(name)
        if ws is not None and name == ws["current"]:
            gr = g()
            return ([v._name for v in gr._nodes_list()],
                    [(e._n1._name, e._n2._name) for e in gr._edges_list()])
        if ws is None or name not in ws["stored"]:
            names = list(ws["stored"]) if ws else []
            raise GuessError(f"no other graph {name!r} (graphs: {', '.join(map(repr, names)) or 'only this one'})")
        data = ws["stored"][name]
        alive = [x.get("alive", True) for x in data["nodes"]]
        names = [x["name"] for x in data["nodes"]]
        return ([nm for nm, ok in zip(names, alive) if ok],
                [(names[x["s"]], names[x["t"]]) for x in data["edges"]
                 if x.get("alive", True) and alive[x["s"]] and alive[x["t"]]])

    @cmd
    def graphDistance(other, method="jaccard"):
        """How different this graph is from another graph of the session (a
        tab; see graphNames()), as netrd's distances do. Direction is
        ignored and parallel edges count once.

        Arguments:
            other   the name of the other graph
            method  "jaccard"  1 - shared edges / edges in either, nodes
                               matched by name (0: the same edges, 1: none
                               shared)
                    "degree"   the Jensen-Shannon divergence (bits) of the
                               two degree distributions
                    "dmeasure" the D-measure (Schieber et al. 2017): node
                               distance distributions, their dispersion and
                               alpha centralities of the graphs and their
                               complements (0..1; connected graphs)
                    "netsimile" NetSimile (Berlingerio et al. 2012): the
                               Canberra distance of 5 moments of 7 node
                               features (degree, clustering, ego network)
                    "portrait" the portrait divergence (Bagrow and Bollt
                               2019): Jensen-Shannon (bits, 0..1) of how many
                               nodes each node has at each distance
                    "him"      Hamming-Ipsen-Mikhailov (Jurman et al. 2015),
                               xi=1: edge differences and Laplacian spectra
                               (0..1; nodes matched by name)
                    "deltacon" DeltaCon (Koutra et al. 2013), exact, the root
                               euclidean distance of the node affinities
                               (nodes matched by name)
                    The last four ignore self-loops.

        Example: graphDistance("rewired", "dmeasure")"""
        m = str(method).lower()
        kinds = ("jaccard", "degree", "dmeasure", "netsimile", "portrait", "him", "deltacon")
        if m not in kinds:
            raise GuessError("graphDistance: method should be " + ", ".join(f'"{k}"' for k in kinds))
        gr = g()
        mine = ([v._name for v in gr._nodes_list()], [(e._n1._name, e._n2._name) for e in gr._edges_list()])
        graphs = [mine, tab(other)]
        sets = [{(min(a, b), max(a, b)) for a, b in es} for _ns, es in graphs]
        if m == "jaccard":
            union = sets[0] | sets[1]
            return 1 - len(sets[0] & sets[1]) / len(union) if union else 0.0
        if m == "degree":
            hists = []
            for (names, _es), pairs in zip(graphs, sets):
                k = dict.fromkeys(names, 0)
                for a, b in pairs:
                    k[a] += 1
                    k[b] += 1                       # a self-loop adds 2, as in networkx
                hists.append(np.bincount(list(k.values())) if k else np.zeros(1))
            return js_divergence(*_pad(*hists))
        if m in ("him", "deltacon"):
            order = list(dict.fromkeys(graphs[0][0] + graphs[1][0]))    # every name of either graph
            if len(order) < 2:
                raise GuessError(f'graphDistance: "{m}" needs at least 2 nodes')
            ix = {nm: i for i, nm in enumerate(order)}
            As = []
            for pairs in sets:
                A = np.zeros((len(order), len(order)))
                for a, b in pairs:
                    if a != b:
                        A[ix[a], ix[b]] = A[ix[b], ix[a]] = 1
                As.append(A)
            return hamming_ipsen_mikhailov(*As) if m == "him" else deltacon(*As)
        args = []
        for (names, _es), pairs in zip(graphs, sets):
            if len(names) < 2:
                raise GuessError(f'graphDistance: "{m}" needs at least 2 nodes in each graph')
            ix = {nm: i for i, nm in enumerate(names)}
            args += [len(names), [(ix[a], ix[b]) for a, b in pairs if a != b or m == "dmeasure"]]
        return float({"dmeasure": d_measure, "netsimile": netsimile, "portrait": portrait_divergence}[m](*args))

    def multigraph(who):
        """networkx MultiGraph or MultiDiGraph of the edges, keyed by GUESS edge; isolated
        nodes are left out."""
        nx = _nx()
        es = g()._edges_list()
        kinds = {e._directed for e in es}
        if len(kinds) > 1:
            raise GuessError(f"{who}: the graph mixes directed and undirected edges; "
                             "toUndirected() or toDirected() first")
        G = nx.MultiDiGraph() if kinds == {True} else nx.MultiGraph()
        G.add_nodes_from(v for v in g()._nodes_list() if v._inc)       # the graph's order, as networkx's would be
        for e in es:
            G.add_edge(e._n1, e._n2, key=e)
        return G

    @cmd
    def eulerPath(source=None, circuit=False):
        """An Euler path: a walk that uses every edge exactly once
        (networkx's eulerian_path), as the edges in walking order, or None
        (with the reason) when there is none. It exists when the edges are
        connected and zero or two nodes have an odd degree (a self-loop
        counts 2); in a directed graph, when every node has as many edges in
        as out, but for the start and the end. eulerize() adds the edges
        that make one exist. Isolated nodes are ignored.

        Arguments:
            source   the node to start from (default: any that works)
            circuit  true asks for a circuit, which ends where it starts
                     (every degree even)

        Example: len(eulerPath(circuit=true))"""
        nx = _nx()
        G = multigraph("eulerPath")
        if not G.number_of_edges():
            raise GuessError("eulerPath: the graph has no edges")
        src = None if source is None else g()._resolve(source)
        if src is not None and src not in G:
            raise GuessError(f"eulerPath: {src._name} has no edges")
        directed = G.is_directed()
        odd = ([v for v in G if G.out_degree(v) != G.in_degree(v)] if directed
               else [v for v, d in G.degree() if d % 2])
        if not (nx.is_weakly_connected(G) if directed else nx.is_connected(G)):
            print("no Euler path: the edges are in more than one piece")
            return None
        ok = nx.is_eulerian(G) if circuit else nx.has_eulerian_path(G, src)
        if not ok:
            print(f"no Euler {'circuit' if circuit else 'path'}"
                  + (f" from {src._name}" if src is not None and odd else "")
                  + f": {len(odd)} nodes have {'unequal in- and out-degree' if directed else 'an odd degree'}")
            return None
        walk = nx.eulerian_circuit(G, src, keys=True) if circuit else nx.eulerian_path(G, src, keys=True)
        edges = [k for _a, _b, k in walk]
        print(f"an Euler {'circuit' if circuit else 'path'} of {len(edges)} steps")
        return GSet(edges, "Euler circuit" if circuit else "Euler path")

    @cmd
    def eulerize():
        """Adds copies of edges until every node has an even degree, so that an
        Euler circuit exists (networkx's eulerize, the Chinese postman): the
        odd nodes are paired up so the copies run along as few edges as
        possible. Copies keep the fields of the edge they copy (a street's
        length). Returns the copies; undo() takes them away. Undirected,
        connected graphs.

        Example: eulerize(); eulerPath(circuit=true)"""
        nx = _nx()
        G = multigraph("eulerize")
        if G.is_directed():
            raise GuessError("eulerize: works on undirected graphs (toUndirected() first)")
        if not G.number_of_edges() or not nx.is_connected(G):
            raise GuessError("eulerize: the edges should form one connected piece")
        gr = g()
        added = []
        for a, b, k in nx.eulerize(G).edges(keys=True):
            if not isinstance(k, int):
                continue                                 # an original edge (keyed by itself)
            e = next(iter(G.get_edge_data(a, b)))       # the first edge it copies
            new = gr.addEdge(a, b, False)
            new._vals.update({f: v for f, v in e._vals.items() if f not in ("node1", "node2", "directed")})
            gr._mark(new)
            added.append(new)
        print(f"added {len(added)} copies of edges; every node now has an even degree")
        return GSet(added, "eulerize copies")
