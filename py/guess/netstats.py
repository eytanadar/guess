"""Comparing layers, edge curvature and how sure a centrality ranking is.

    layerStats(kind)            a multiplex network's layers (told apart by the edge
                                field `kind`): size, density, how much they overlap,
                                whether hubs in one are hubs in another; adds node
                                fields participation and layercount and the edge
                                field multiplexity
    centralityRange(betweenness)  recompute a measure with a share of the edges
                                dropped, many times: a range for each node and how
                                often it stays in the top k

Edge fields computed on first use (direction and weights ignored):

    forman      Forman curvature 4 - deg(a) - deg(b) + 3 * triangles on the edge
    ricci       Ollivier-Ricci curvature (alpha = 0.5): positive inside dense
                groups, negative on bridges between them

ricciLayout() (in stresslayouts) lays out the lengths ricci_flow() gives.
"""
import random
from fractions import Fraction

import numpy as np

from .algorithms import _nx
from .model import DOUBLE, EDGE, INT, NODE, Field, Graph, GuessError


# ---- curvature ---------------------------------------------------------------

def _simple(graph):
    """{node: set of neighbors} with direction, parallels and self-loops dropped."""
    nb = {n: set() for n in graph._nodes_list()}
    for e in graph._edges_list():
        a, b = e._n1, e._n2
        if a is not b:
            nb[a].add(b)
            nb[b].add(a)
    return nb


def _per_edge(graph, value_of_pair):
    out = {}
    cache = {}
    for e in graph._edges_list():
        a, b = e._n1, e._n2
        if a is b:
            out[e] = None
            continue
        key = (a, b) if a._id < b._id else (b, a)
        if key not in cache:
            cache[key] = value_of_pair(*key)
        out[e] = cache[key]
    return out


def _forman(graph):
    nb = _simple(graph)
    return _per_edge(graph, lambda a, b: float(4 - len(nb[a]) - len(nb[b]) + 3 * len(nb[a] & nb[b])))


RICCI_BUDGET = 5_000_000     # sum over edges of (deg a + 1)(deg b + 1): transport problems solved


def _masses(alpha):
    a = Fraction(alpha).limit_denominator(1000)
    return a.numerator, a.denominator


OT_CHUNK = 2_000_000    # cost entries sent to the kernel per call


def _w1_problem(a, b, nb, p, q):
    """The transport from m_a to m_b (m_x = alpha on x and (1 - alpha)/deg(x) on each
    neighbor) in whole numbers: (sources, their masses), (sinks, their masses), and the scale
    that turns a cost back into one of unit mass."""
    da, db = len(nb[a]), len(nb[b])
    src = {a: p * da * db, **{x: (q - p) * db for x in nb[a]}}
    dst = {b: p * da * db, **{y: (q - p) * da for y in nb[b]}}
    return list(src), list(src.values()), list(dst), list(dst.values()), q * da * db


def _ot_backend():
    """The kernel if it has ot_batch (a page's older .wasm may not), else None."""
    from . import ergmkernel as K
    k = K.backend()
    if k is None:
        return None
    if isinstance(k, K._Native):
        import ctypes
        P = ctypes.c_void_p
        k.lib.ot_batch.restype, k.lib.ot_batch.argtypes = ctypes.c_int, [ctypes.c_int, P, P, P, P, P, P]
        return k
    return k if hasattr(k.ex, "ot_batch") else None


def _w1_batch(problems, costs):
    """Earth mover's distances, exact, in units of unit mass: problems from _w1_problem,
    costs(xs, ys) the whole-number cost matrix (len(xs) x len(ys)). In the C kernel when it is
    there, else networkx's network simplex one problem at a time."""
    out = np.empty(len(problems))
    k = _ot_backend()
    if k is None:
        nx = _nx()
        for i, (xs, ms, ys, md, scale) in enumerate(problems):
            C = costs(xs, ys)
            G = nx.DiGraph()
            for u, m in enumerate(ms):
                G.add_node(("s", u), demand=-m)
            for v, m in enumerate(md):
                G.add_node(("t", v), demand=m)
            for u in range(len(xs)):
                for v in range(len(ys)):
                    G.add_edge(("s", u), ("t", v), weight=int(C[u, v]))
            out[i] = nx.network_simplex(G)[0] / scale
        return out
    start = 0
    while start < len(problems):
        end, size = start, 0
        while end < len(problems) and (end == start or size + len(problems[end][0]) * len(problems[end][2]) <= OT_CHUNK):
            size += len(problems[end][0]) * len(problems[end][2])
            end += 1
        part = problems[start:end]
        ra = np.array([len(x[0]) for x in part], np.int32)
        rb = np.array([len(x[2]) for x in part], np.int32)
        sa = np.concatenate([np.asarray(x[1], np.int64) for x in part])
        sb = np.concatenate([np.asarray(x[3], np.int64) for x in part])
        c = np.concatenate([np.asarray(costs(x[0], x[2]), np.int64).reshape(-1) for x in part])
        mark = k.mark()
        try:
            res = k.put(np.zeros(len(part)))
            if k.call("ot_batch", len(part), k.put(ra), k.put(rb), k.put(sa), k.put(sb), k.put(c), res) != 0:
                raise MemoryError("ricci curvature: the kernel ran out of memory")
            out[start:end] = k.read(res, float, len(part)) / np.array([x[4] for x in part], float)
        finally:
            k.release(mark)
        start = end
    return out


def _ricci_work(nb, pairs):
    return sum((len(nb[a]) + 1) * (len(nb[b]) + 1) for a, b in pairs)


def ollivier_ricci(graph, alpha=0.5):
    """kappa(a, b) = 1 - W1(m_a, m_b) with hop distances."""
    nb = _simple(graph)
    if _ricci_work(nb, [(e._n1, e._n2) for e in graph._edges_list()]) > RICCI_BUDGET:
        raise GuessError("ricci curvature solves one transport problem per edge and this graph has "
                         "too many high-degree edges; use forman (the quick version) instead")
    p, q = _masses(alpha)
    near = {}

    def dist_from(x):           # hop distances up to 3 (the most two neighborhoods can be apart)
        if x not in near:
            d, frontier = {x: 0}, [x]
            for k in (1, 2, 3):
                nxt = []
                for v in frontier:
                    for w in nb[v]:
                        if w not in d:
                            d[w] = k
                            nxt.append(w)
                frontier = nxt
            near[x] = d
        return near[x]
    keys = list(dict.fromkeys((e._n1, e._n2) if e._n1._id < e._n2._id else (e._n2, e._n1)
                              for e in graph._edges_list() if e._n1 is not e._n2))
    w1 = _w1_batch([_w1_problem(a, b, nb, p, q) for a, b in keys],
                   lambda xs, ys: np.array([[dist_from(x)[y] for y in ys] for x in xs], np.int64))
    kappa = dict(zip(keys, (1.0 - w1).tolist()))
    return _per_edge(graph, lambda a, b: kappa[(a, b)])


def weighted_apsp(n, pairs, w):
    """All-pairs shortest path lengths (igraph's Dijkstra, or Floyd-Warshall without it); inf
    when unreachable."""
    from . import igr
    ig = igr.module()
    if ig is not None and n:
        H = ig.Graph(n=n, edges=np.asarray(pairs).tolist())
        wl = np.asarray(w, float).tolist()
        D = np.empty((n, n))
        for lo in range(0, n, 512):
            D[lo:lo + 512] = np.array(H.distances(source=range(lo, min(n, lo + 512)), weights=wl), float)
        return D
    D = np.full((n, n), np.inf)
    np.fill_diagonal(D, 0.0)
    if len(pairs):
        a, b = pairs[:, 0], pairs[:, 1]
        D[a, b] = np.minimum(D[a, b], w)
        D[b, a] = np.minimum(D[b, a], w)
    for k in range(n):
        np.minimum(D, D[:, k, None] + D[None, k, :], out=D)
    return D


FLOW_NODES = 3000           # dense all-pairs lengths, recomputed every round (about 45 s at 3000)


def ricci_flow(n, pairs, iterations=10, alpha=0.5):
    """Discrete Ricci flow (Ni et al. 2019): every round each edge length w
    becomes w - kappa * w, with kappa the Ollivier-Ricci curvature under the
    current lengths, then lengths are rescaled to average 1. Bridges
    (negative curvature) stretch, edges inside groups shrink. `pairs`: an
    (m, 2) array of distinct undirected node indices. Returns (lengths, D)
    with D the final all-pairs shortest path lengths."""
    if n > FLOW_NODES:
        raise GuessError(f"ricciLayout keeps all-pairs lengths: up to {FLOW_NODES} nodes")
    nb = [set() for _ in range(n)]
    for a, b in pairs.tolist():
        nb[a].add(b)
        nb[b].add(a)
    if _ricci_work(nb, pairs.tolist()) * max(1, int(iterations)) > 3 * RICCI_BUDGET:
        raise GuessError("ricciLayout solves one transport problem per edge per round and this graph "
                         "has too many high-degree edges; try fewer iterations= or another layout")
    p, q = _masses(alpha)
    w = np.ones(len(pairs))
    D = weighted_apsp(n, pairs, w)
    for _ in range(int(iterations)):
        cost = np.rint(np.where(np.isfinite(D), D, 0) * 1e6).astype(np.int64)    # integer costs
        w1 = _w1_batch([_w1_problem(a, b, nb, p, q) for a, b in pairs.tolist()],
                       lambda xs, ys: cost[np.ix_(xs, ys)])
        kap = 1.0 - w1 / 1e6 / D[pairs[:, 0], pairs[:, 1]]
        w = np.maximum(w - kap * w, 1e-3)
        w *= len(w) / w.sum()
        D = weighted_apsp(n, pairs, w)
    return w, D


# ---- centrality ranges ---------------------------------------------------------

def _thinned(graph, keep, rnd):
    """A scratch copy with every node and each edge kept with chance `keep`."""
    h = Graph()
    for n in graph._nodes_list():
        h.addNode(n._name)
    for e in graph._edges_list():
        if rnd.random() < keep:
            c = h.addEdge(e._n1._name, e._n2._name, e._directed)
            if "weight" in e._vals:
                c._vals["weight"] = e._vals["weight"]
    return h


def centrality_trials(graph, fn, trials, drop, seed):
    """[{node name: value}] for `trials` copies with a share `drop` of edges removed."""
    rnd = random.Random(seed)
    out = []
    for _ in range(int(trials)):
        vals = fn(_thinned(graph, 1 - drop, rnd))
        if isinstance(vals, tuple):
            vals = vals[0]
        out.append({n._name: v for n, v in vals.items()})
    return out


# ---- layers --------------------------------------------------------------------

def layer_summary(graph, f, order=None):
    """Per-layer pair sets and degrees for a multiplex network."""
    nodes = graph._nodes_list()
    pairs = {}
    for e in graph._edges_list():
        lay = f.get(e)
        if lay is None or e._n1 is e._n2:
            continue
        a, b = e._n1, e._n2
        pairs.setdefault(lay, set()).add((a, b) if a._id < b._id else (b, a))
    layers = sorted(pairs, key=str) if order is None else [x for x in order if x in pairs]
    if not layers:
        raise GuessError(f"no edges have a value of {f.name}")
    deg = {lay: dict.fromkeys(nodes, 0) for lay in layers}
    for lay in layers:
        for a, b in pairs[lay]:
            deg[lay][a] += 1
            deg[lay][b] += 1
    return layers, pairs, deg


def participation(degrees, L):
    """Multiplex participation coefficient (Battiston et al. 2014): 1 when a
    node's edges are spread evenly over all L layers, 0 when all in one."""
    o = sum(degrees)
    if o == 0 or L < 2:
        return 0.0
    return L / (L - 1) * (1 - sum((k / o) ** 2 for k in degrees))


def _pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def install(session):
    session.graph.lazy_fields[(EDGE, "forman")] = _forman
    session.graph.lazy_fields[(EDGE, "ricci")] = ollivier_ricci

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def field_of(x, kind, what, example):
        if isinstance(x, Field) and x.kind == kind:
            return x
        schema = g().node_schema if kind == NODE else g().edge_schema
        name = getattr(x, "name", x)
        if isinstance(name, str):
            if name in schema:
                return schema[name]
            if (kind, name) in g().lazy_fields:
                return g()._lazy_field(kind, name)
        raise GuessError(f"{what} needs {'a node' if kind == NODE else 'an edge'} field, e.g. {example}")

    @cmd
    def layerStats(kind, order=None, show=True):
        """Compares the layers of a multiplex network: one set of nodes, several
        kinds of edge told apart by an edge field (direction ignored). It
        prints, per layer, the nodes with an edge in it, its edges, mean degree
        and density; for each pair of layers the edge overlap (the share of pairs
        linked in either that are linked in both, Jaccard) and the degree
        correlation (do hubs in one layer have many edges in the other?). It
        adds node fields `participation` (0 = all of a node's edges in one
        layer, 1 = spread evenly over all of them) and `layercount` (layers it
        has an edge in), and the edge field `multiplexity` (in how many layers
        that pair is linked), so colorize(participation) or g.edges.width =
        multiplexity show them. Returns {"layers": {layer: {...}}, "overlap":
        {(l1, l2): share}, "correlation": {(l1, l2): r}}.

        Arguments:
            kind   the edge field whose values name the layers
            order  a list of layer values, setting their order (and leaving out
                   the others; default: sorted)
            show   true prints the comparison

        Example: layerStats(kind)"""
        gr = g()
        f = field_of(kind, EDGE, "layerStats", "layerStats(kind)")
        layers, pairs, deg = layer_summary(gr, f, order)
        nodes = gr._nodes_list()
        L = len(layers)
        stats = {}
        for lay in layers:
            active = sum(1 for n in nodes if deg[lay][n])
            m = len(pairs[lay])
            stats[lay] = {"nodes": active, "edges": m, "meanDegree": 2 * m / active if active else 0.0,
                          "density": m / (active * (active - 1) / 2) if active > 1 else 0.0}
        overlap, corr = {}, {}
        for i, a in enumerate(layers):
            for b in layers[i + 1:]:
                union = len(pairs[a] | pairs[b])
                overlap[(a, b)] = len(pairs[a] & pairs[b]) / union if union else 0.0
                corr[(a, b)] = _pearson([deg[a][n] for n in nodes], [deg[b][n] for n in nodes])
        pf = gr.addNodeField("participation", DOUBLE, 0.0)
        lc = gr.addNodeField("layercount", INT, 0)
        for n in nodes:
            ks = [deg[lay][n] for lay in layers]
            pf.set(n, participation(ks, L))
            lc.set(n, sum(1 for k in ks if k))
        count = {}
        for lay in layers:
            for pr in pairs[lay]:
                count[pr] = count.get(pr, 0) + 1
        mf = gr.addEdgeField("multiplexity", INT, 0)
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            mf.set(e, count.get((a, b) if a._id < b._id else (b, a), 0))
        if show:
            # pointing at a layer or its counts shows its nodes and edges; at an overlap, the pairs in both
            by_layer, by_pair = {}, {}
            for e in gr._edges_list():
                lay = f.get(e)
                if lay is not None and e._n1 is not e._n2:
                    by_layer.setdefault(lay, []).append(e)
                    pr = (e._n1, e._n2) if e._n1._id < e._n2._id else (e._n2, e._n1)
                    by_pair.setdefault(pr, []).append(e)
            members = {lay: [n for n in nodes if deg[lay][n]] for lay in layers}
            session.say_table(["layer", "nodes", "edges", "mean degree", "density"],
                              [[(str(lay), by_layer.get(lay, [])), (str(stats[lay]["nodes"]), members[lay]),
                                (str(stats[lay]["edges"]), by_layer.get(lay, [])), f"{stats[lay]['meanDegree']:.2f}",
                                f"{stats[lay]['density']:.3f}"] for lay in layers], ann=f"layers of {f.name}")
            if overlap:
                rows = []
                for (a, b), o in overlap.items():
                    both = [e for pr in pairs[a] & pairs[b] for e in by_pair.get(pr, [])]
                    r = corr[(a, b)]
                    rows.append([(f"{a} / {b}", by_layer.get(a, []) + by_layer.get(b, [])), (f"{o:.2f}", both),
                                 "—" if r is None else f"{r:+.2f}"])
                session.say_table(["layers", "edge overlap", "degree correlation"], rows, ann="pairs of layers")
            mean_p = sum(pf.get(n) for n in nodes) / len(nodes) if nodes else 0
            print(f"mean participation {mean_p:.2f}; fields participation, layercount, multiplexity added")
        return {"layers": stats, "overlap": overlap, "correlation": corr}

    @cmd
    def centralityRange(measure="betweenness", trials=50, drop=0.1, top=10, seed=0, show=True):
        """Asks how much a centrality ranking depends on the exact edges: it
        recomputes the measure many times, each time on a copy with a random
        share of the edges removed (as if they had been missed when the data was
        collected). Node fields <measure>_low and <measure>_high get the 5th and
        95th percentiles, <measure>_top the share of trials in which the node was
        in the top `top`. A hub whose top share is near 1 is a safe call, one
        near 0.5 could easily be another. The graph isn't changed. Returns
        {name: (low, high)}.

        Arguments:
            measure  a computed node field (betweenness, pagerank, closeness,
                     eigenvector, coreness, katz, ...)
            trials   how many times to recompute it (default 50)
            drop     the share of edges removed each time (default 0.1)
            top      how many top nodes count as "the top" (default 10)
            seed     random seed
            show     true prints the current top nodes with their ranges

        Example: centralityRange(betweenness)"""
        gr = g()
        name = getattr(measure, "name", measure)
        fn = gr.lazy_fields.get((NODE, name)) if isinstance(name, str) else None
        if fn is None:
            raise GuessError("centralityRange needs a computed node measure, e.g. centralityRange(betweenness) "
                             "or centralityRange(pagerank)")
        if not 0 < float(drop) < 1:
            raise GuessError("drop should be a share between 0 and 1, e.g. 0.1")
        if int(trials) < 2:
            raise GuessError("centralityRange needs at least 2 trials")
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("the graph is empty")
        runs = centrality_trials(gr, fn, trials, float(drop), seed)
        k = max(1, min(int(top), len(nodes)))
        in_top = dict.fromkeys((n._name for n in nodes), 0)
        for r in runs:
            best = sorted(r, key=lambda x: -(r[x] if r[x] is not None else float("-inf")))[:k]
            for x in best:
                in_top[x] += 1
        lo_f = gr.addNodeField(f"{name}_low", DOUBLE, None)
        hi_f = gr.addNodeField(f"{name}_high", DOUBLE, None)
        top_f = gr.addNodeField(f"{name}_top", DOUBLE, 0.0)
        out = {}
        for n in nodes:
            vals = [r[n._name] for r in runs if r.get(n._name) is not None]
            lo, hi = (float(np.percentile(vals, 5)), float(np.percentile(vals, 95))) if vals else (None, None)
            lo_f.set(n, lo)
            hi_f.set(n, hi)
            top_f.set(n, in_top[n._name] / len(runs))
            out[n._name] = (lo, hi)
        if show:
            cur = {n: getattr(n, name) for n in nodes}
            ranked = sorted(nodes, key=lambda n: -(cur[n] if cur[n] is not None else float("-inf")))[:k]
            print(f"{name}, {len(runs)} trials with {float(drop):.0%} of edges dropped")
            rows = []
            for n in ranked:
                lo, hi = out[n._name]
                rows.append([n, "—" if cur[n] is None else f"{cur[n]:.4g}",
                             "—" if lo is None else f"{lo:.4g} – {hi:.4g}", f"{in_top[n._name] / len(runs):.0%}"])
            session.say_table(["node", "now", "5%–95% range", f"in top {k}"], rows, ann=f"{name} ranges")
            print(f"fields {name}_low, {name}_high, {name}_top added")
        return out
