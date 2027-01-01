"""Measures from Newman, Networks, ch. 7 that GUESS's other modules lack:
Katz centrality with a chosen alpha and beta, structural balance of signed
networks, k-components, and regular-equivalence similarity."""
import math

import numpy as np

from .algorithms import store_partition
from .model import scatter_position, INT as INTEGER, GSet, GuessError, note


def regular_similarity(graph, alpha=0.9):
    """sigma = sum_m (a A)^m = (I - a A)^-1 with a = alpha / lambda_1 (Leicht, Holme
    and Newman): two nodes are similar if their neighbors are similar, counting
    paths of every length. Scaled so each node is 1 with itself. Returns
    (nodes, matrix)."""
    import numpy as np
    nodes = graph._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    n = len(nodes)
    A = np.zeros((n, n))
    for e in graph._edges_list():
        if e._n1 is not e._n2:
            A[idx[e._n1], idx[e._n2]] = A[idx[e._n2], idx[e._n1]] = 1.0
    if n == 0:
        return nodes, A
    lam = float(max(abs(np.linalg.eigvals(A)))) or 1.0
    S = np.linalg.inv(np.eye(n) - (float(alpha) / lam) * A)
    d = np.sqrt(np.clip(np.diag(S), 1e-12, None))
    return nodes, S / np.outer(d, d)


KATZ_DENSE = 1000      # past this many nodes an undirected, unsigned graph's Katz runs on its edges


def install(session):
    reg = session.register_command

    def g():
        return session.graph

    def katzCentrality(alpha=None, beta=1.0, name="katz", weight=None):
        """Give each node x = alpha A x + beta: the importance its in-neighbors
        pass on (scaled by alpha) plus a free amount beta, so even nodes no
        one points to count. Edges follow their direction (undirected ones
        both ways). Returns the field, with .alpha (the alpha used) and .limit
        (1/kappa1, kappa1 being the largest eigenvalue of A).

        Arguments:
            alpha  how much importance passes along each edge; must be below
                   1/kappa1 for the sum to converge. Small alpha ranks nodes
                   almost by degree, alpha near 1/kappa1 almost like
                   eigenvector centrality (default: 0.85/kappa1)
            beta   the free amount every node gets
            name   the node field that gets the values
            weight  an edge field scaling what each edge passes on; signs
                    (+1/-1 or "+"/"-") give signed Katz, where a negative
                    tie passes on the opposite (default: every edge 1)

        Example: katzCentrality(alpha=0.1, weight=sign)"""
        import numpy as np
        gr = g()
        nodes = gr._nodes_list()
        idx = {v: i for i, v in enumerate(nodes)}
        n = len(nodes)
        if n == 0:
            raise GuessError("the graph has no nodes")
        w = None if weight is None else str(getattr(weight, "name", weight))
        if w is not None and w not in gr.edge_schema:
            raise GuessError(f"there's no edge field {w!r}")
        src, dst, val = [], [], []                      # arcs j -> i with what they pass on: A_ij
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            v = 1.0 if w is None else getattr(e, w, None)
            v = _sign(e, w) if isinstance(v, str) else float(v or 0)
            src.append(idx[e._n1]); dst.append(idx[e._n2]); val.append(v)
            if not e._directed:
                src.append(idx[e._n2]); dst.append(idx[e._n1]); val.append(v)
        src, dst, val = np.array(src, np.intp), np.array(dst, np.intp), np.array(val, float)
        # shortcut: directed and signed graphs keep the dense eigenvalues (power iteration needn't converge there)
        sparse = n > KATZ_DENSE and not (val < 0).any() and not any(e._directed for e in gr._edges_list())
        if sparse:
            kappa = _perron_root(n, src, dst, val)
        else:
            A = np.zeros((n, n))
            np.add.at(A, (dst, src), val)
            kappa = float(max(abs(np.linalg.eigvals(A))))
        limit = 1.0 / kappa if kappa > 1e-12 else float("inf")
        a = 0.85 * limit if alpha is None else float(alpha)
        if a < 0 or a >= limit:
            raise GuessError(f"alpha must be at least 0 and below 1/kappa1 = {limit:.4g}")
        if sparse:                                      # x = beta + a A x, iterated: converges as (a kappa1)^k
            x = np.full(n, float(beta))
            for _ in range(200_000):
                nxt = float(beta) + a * np.bincount(dst, val * x[src], n)
                done = np.abs(nxt - x).max() <= 1e-12 * max(np.abs(nxt).max(), 1e-300)
                x = nxt
                if done:
                    break
        else:
            x = np.linalg.solve(np.eye(n) - a * A, np.full(n, float(beta)))
        f = session.ns["setField"]({v: float(x[i]) for i, v in enumerate(nodes)}, str(name))
        f.alpha, f.limit = a, limit
        return f

    def _perron_root(n, src, dst, val):
        """The largest eigenvalue of a symmetric non-negative A (its spectral radius), by power
        iteration on A + I: the shift keeps a bipartite graph's -kappa1 from matching kappa1."""
        x = np.ones(n) / math.sqrt(n)
        lam = 0.0
        for _ in range(100_000):
            y = x + np.bincount(dst, val * x[src], n)
            nrm = float(np.linalg.norm(y))
            if nrm == 0:
                return 0.0
            y /= nrm
            new = float(y @ (y + np.bincount(dst, val * y[src], n))) / float(y @ y)   # Rayleigh-style estimate of kappa1 + 1
            if abs(new - lam) <= 1e-13 * max(new, 1.0) and np.abs(y - x).max() < 1e-9:
                lam = new
                break
            lam, x = new, y
        return max(lam - 1.0, 0.0)

    def _sign(e, field):
        v = getattr(e, field, None)
        if isinstance(v, str):
            s = v.strip().lower()
            if s in ("+", "positive", "pos", "friend", "1", "+1"):
                return 1
            if s in ("-", "negative", "neg", "enemy", "-1", "−"):
                return -1
            raise GuessError(f"edge {e!r}: don't know the sign {v!r}")
        if v is None or v == 0:
            raise GuessError(f"edge {e!r} has no sign (field {field!r})")
        return 1 if v > 0 else -1

    def structuralBalance(sign="sign", name="camp"):
        """Test a signed network for structural balance: every cycle has an
        even number of negative edges, so no triangle has exactly one or
        three. Harary's theorem says a balanced network splits into (at most)
        two camps with positive edges inside and negative edges between.
        Returns {"balanced": ..., "unbalanced": [(a, b, c), ...] (triangles
        with an odd number of negative edges), "frustrated": [edges that
        disagree with the camps]}. Direction is ignored.

        Arguments:
            sign  the edge field of signs: +1/-1, or "+"/"-"
            name  the node field that gets each node's camp (0 or 1): the
                  balanced split, or for an unbalanced network one that
                  follows a spanning tree"""
        gr = g()
        field = getattr(sign, "name", sign)
        nbr = {v: [] for v in gr._nodes_list()}
        sg = {}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            s = _sign(e, field)
            nbr[e._n1].append((e._n2, s))
            nbr[e._n2].append((e._n1, s))
            key = frozenset((e._n1, e._n2))
            sg[key] = s if key not in sg else min(sg[key], s)   # a negative tie wins over a positive one
        camp = {}
        for start in gr._nodes_list():
            if start in camp:
                continue
            camp[start] = 0
            todo = [start]
            while todo:
                u = todo.pop()
                for v, s in nbr[u]:
                    if v not in camp:
                        camp[v] = camp[u] if s > 0 else 1 - camp[u]
                        todo.append(v)
        f = gr.addNodeField(str(name), INTEGER, 0)
        for v, c in camp.items():
            f.set(v, c)
        frustrated = [e for e in gr._edges_list() if e._n1 is not e._n2
                      and (camp[e._n1] == camp[e._n2]) != (_sign(e, field) > 0)]
        nodes = gr._nodes_list()
        order = {v: i for i, v in enumerate(nodes)}
        adj = {v: {w for w, _ in nbr[v]} for v in nodes}
        bad = []
        for u in nodes:
            for v in adj[u]:
                if order[v] <= order[u]:
                    continue
                for w in adj[u] & adj[v]:
                    if order[w] <= order[v]:
                        continue
                    if sg[frozenset((u, v))] * sg[frozenset((v, w))] * sg[frozenset((u, w))] < 0:
                        bad.append((u, v, w))
        return {"balanced": not frustrated, "unbalanced": bad, "frustrated": GSet(frustrated, "frustrated edges")}

    def kComponents(k=2, name="kcomponent_class"):
        """Find the k-components: the largest groups of nodes in which every
        pair is joined by at least k node-independent paths. Unlike k-cores
        they need the paths, not just the degrees. Returns them as groups,
        largest first. Direction is ignored. Exact for k <= 2; for k >= 3 uses
        networkx's k_components (Moody and White), which can be slow on big
        graphs.

        Arguments:
            k     the number of independent paths (1: components; 2:
                  bicomponents; 3: tricomponents)
            name  the node field that gets each node's group (-1 for none).
                  A node can belong to more than one, e.g. a cut node shared
                  by two bicomponents: the field holds the largest"""
        import networkx as nx
        k = int(k)
        if k < 1:
            raise GuessError("k is at least 1")
        G = session.ns["toNetworkX"](directed=False)
        G.remove_edges_from(list(nx.selfloop_edges(G)))
        if k == 1:
            comps = [set(c) for c in nx.connected_components(G) if len(c) > 1]
        elif k == 2:
            comps = [set(c) for c in nx.biconnected_components(G) if len(c) > 2]
        else:
            comps = [set(c) for c in nx.k_components(G).get(k, [])]
        gr = g()
        groups = [[gr._nodes[str(v)] for v in c if str(v) in gr._nodes] for c in comps]
        return store_partition(gr, groups, name, f"{k}-component")

    def bowTie(name="bowtie"):
        """bowTie() splits a directed network the way the Web was described in
        2000: the largest strongly connected component ("core"), the nodes that
        can reach it but not be reached from it ("in"), those reached from it
        that can't reach back ("out"), "tube" nodes on paths from in to out that
        bypass the core, "tendril" nodes hanging off in or out, and "other"
        for nodes outside the core's weakly connected component. Returns the
        field, with the part sizes in .sizes, e.g. {"core": 224, "in": 89,
        ...}. Undirected edges count both ways.

        Arguments:
            name  the node field that gets each node's part"""
        import networkx as nx
        G = session.ns["toNetworkX"](directed=True)
        if len(G) == 0:
            raise GuessError("the graph has no nodes")
        core = max(nx.strongly_connected_components(G), key=len)
        seed = next(iter(core))
        out_ = nx.descendants(G, seed) - core
        in_ = nx.ancestors(G, seed) - core
        weak = next(c for c in nx.weakly_connected_components(G) if seed in c)
        rest = weak - core - out_ - in_

        def reached(start, step):         # one search from all of start (start's own nodes are never in rest)
            seen, todo = set(start), list(start)
            while todo:
                for w in step(todo.pop()):
                    if w not in seen:
                        seen.add(w)
                        todo.append(w)
            return seen
        from_in, to_out = reached(in_, G.successors), reached(out_, G.predecessors)
        part = {}
        for v in G:
            if v in core:
                part[v] = "core"
            elif v in in_:
                part[v] = "in"
            elif v in out_:
                part[v] = "out"
            elif v in rest:
                part[v] = "tube" if (v in from_in and v in to_out) else "tendril"
            else:
                part[v] = "other"
        f = session.ns["setField"](part, str(name))
        sizes = {k: 0 for k in ("core", "in", "out", "tube", "tendril", "other")}
        for k in part.values():
            sizes[k] += 1
        f.sizes = sizes
        return f

    def _tail_fit(vals, kmin):
        import math
        tail = [v for v in vals if v >= kmin]
        n = len(tail)
        sl = sum(math.log(v / (kmin - 0.5)) for v in tail)
        if n < 2 or sl <= 0:
            return None
        alpha = 1 + n / sl
        return alpha, (alpha - 1) / math.sqrt(n), n

    def fitPowerLaw(field="degree", kmin=None, shift=0):
        """Fit a power law p(k) ~ k^-alpha to some values from kmin up, by
        maximum likelihood (Newman, Networks, eq. 10.9, with the -1/2
        correction for whole numbers), not by drawing a line through a log-log
        plot. Returns {"alpha", "sigma" (its standard error), "kmin", "n"
        (values in the tail), "ks"}. plotFrequency(degree, cumulative=true,
        log=true, fit=true) draws the fit.

        Arguments:
            field  a numeric node field, or a list of numbers
            kmin   the smallest value in the tail that is fitted (default: the
                   value that makes the fitted distribution closest to the
                   data, the smallest Kolmogorov-Smirnov distance; Clauset,
                   Shalizi and Newman 2009)
            shift  a: fit a power law in k + a rather than k, as Price's model
                   gives (p_k ~ (k + a)^-alpha); kmin and the returned kmin
                   stay in units of k

        Example: fitPowerLaw(degree)"""
        from .model import as_field
        if isinstance(field, (list, tuple)):                 # plain numbers (a degree sequence)
            fname = "values"
            raw = list(field)
        else:
            f = as_field(session.graph, field)
            fname = f.name
            raw = [f.get(e) for e in f.elements()]
        shift = float(shift)
        vals = sorted(float(v) + shift for v in raw
                      if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) + shift > 0)
        if len(vals) < 5:
            raise GuessError(f"{fname}: too few values above 0 to fit")

        def ks(kmin, alpha):
            tail = [v for v in vals if v >= kmin]
            n = len(tail)
            worst = 0.0
            for i, v in enumerate(tail):            # empirical P(K >= v) against the fit's, at each distinct value
                if i and tail[i - 1] == v:
                    continue
                emp = (n - i) / n
                fit = ((v - 0.5) / (kmin - 0.5)) ** (1 - alpha)
                worst = max(worst, abs(emp - fit))
            return worst

        if kmin is None:
            best = None
            for k in sorted(set(vals)):
                if sum(1 for v in vals if v >= k) < 10:
                    break
                r = _tail_fit(vals, k)
                if r is None:
                    continue
                d = ks(k, r[0])
                if best is None or d < best[0]:
                    best = (d, k, r)
            if best is None:
                raise GuessError(f"{fname}: not enough values to choose kmin")
            d, k, (alpha, sigma, n) = best
        else:
            k = float(kmin) + shift
            if k <= 0.5:
                raise GuessError("kmin must be at least 1")
            r = _tail_fit(vals, k)
            if r is None:
                raise GuessError(f"{fname}: too few values at or above kmin = {k:g}")
            alpha, sigma, n = r
            d = ks(k, alpha)
        k = int(k) if float(k).is_integer() else k
        if shift:
            k = k - shift
            k = int(k) if float(k).is_integer() else round(k, 6)
        return {"alpha": round(alpha, 4), "sigma": round(sigma, 4), "kmin": k, "n": n, "ks": round(d, 4)}

    def _degrees_arg(degrees, what):
        """A list of numbers, or a node field of the current graph (copied before it is replaced)."""
        if isinstance(degrees, (list, tuple)):
            vals = list(degrees)
        else:
            from .model import as_field
            f = as_field(session.graph, degrees)
            vals = [f.get(n) for n in session.graph._nodes_list()]
        out = []
        for v in vals:
            if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
                raise GuessError(f"{what}: values must be numbers of at least 0, got {v!r}")
            out.append(v)
        if not out:
            raise GuessError(f"{what}: no values")
        return out

    def _replace_graph(n, edges, field, values, label, layout=True, report_loops=True):
        import random as _r
        gr = session.graph
        gr.clear()
        nodes = []
        for i in range(n):
            v = gr.addNode(f"nd{i}")
            v.label = f"nd{i}"
            v.x, v.y = scatter_position(v._name)
            nodes.append(v)
        for a, b in edges:
            gr.addEdge(nodes[a], nodes[b], False)
        floats = any(not float(x).is_integer() for x in values)
        f = gr.addNodeField(field, "DOUBLE" if floats else INTEGER, 0.0 if floats else 0)
        for v, x in zip(nodes, values):
            f.set(v, float(x) if floats else int(x))
        session.scene()
        if layout and n > 0:
            session.lay_out_generated(n)
        loops = sum(1 for a, b in edges if a == b)
        pairs = {}
        for a, b in edges:
            if a != b:
                key = (min(a, b), max(a, b))
                pairs[key] = pairs.get(key, 0) + 1
        multi = sum(c - 1 for c in pairs.values())
        note(f"generated {label}: {n} nodes, {len(edges)} edges"
              + (f" ({loops} self-loops, {multi} repeated edges)" if report_loops else ""))
        return {"selfloops": loops, "multiedges": multi}

    def makeConfigurationModel(degrees, simple=False, seed=0, layout=True, method="stubs"):
        """Replace the graph with a random network with exactly the given
        degrees: each node gets that many "stubs" (half-edges) and the stubs
        are paired up uniformly at random (Newman, Networks, section 12.1).
        Some pairs make self-loops or join nodes already joined. The node
        field `stubs` keeps each node's intended degree. Returns the counts of
        self-loops and repeated edges. (A self-loop adds 2 to the degree, so
        degree equals `stubs`.)

        Arguments:
            degrees  a list of degrees, one per node, adding up to an even
                     number; or a node field of the current graph, e.g.
                     makeConfigurationModel(degree), which randomizes a
                     network keeping its degrees
            simple   true deletes self-loops and repeated edges afterward (so
                     some degrees come out lower)
            seed     random seed
            layout   false skips laying out the new network (for when you lay
                     it out yourself)
            method   "stubs" (default) as above; "simple" keeps every degree
                     with no self-loop or repeated edge, uniform over such
                     graphs: it draws again until a draw is simple (R's
                     sample_degseq method "configuration.simple"), or, when
                     that would take more than about 10^5 draws (hubs, as on
                     the karate club), randomizes a graph with these degrees
                     by 10m random edge swaps (igraph's
                     "edge_switching_simple"; close to uniform); "connected"
                     gives a simple
                     connected graph by random edge swaps (Viger & Latapy
                     2005; R's method "vl"). Both need igraph

        Example: makeConfigurationModel([3, 2, 2, 1], method="connected")"""
        import math
        import random as _r
        ks = [int(round(k)) for k in _degrees_arg(degrees, "makeConfigurationModel")]
        if sum(ks) % 2:
            raise GuessError(f"makeConfigurationModel: the degrees add up to {sum(ks)}, an odd number; "
                             "every edge has two ends, so the total must be even")
        m = str(method).lower()
        if m in ("simple", "connected"):
            from . import igr
            ig = igr.need(f'makeConfigurationModel(method="{m}")')
            try:
                how = "vl"
                if m == "simple":
                    # chance a stub pairing is simple is about exp(-l/2 - l^2/4), l = <k(k-1)>/<k>
                    # (Newman, Networks, 12.1); below 1e-5 rejection takes seconds, so swap edges instead
                    lam = sum(k * (k - 1) for k in ks) / max(sum(ks), 1)
                    how = "configuration_simple" if lam / 2 + lam * lam / 4 < math.log(1e5) \
                        else "edge_switching_simple"
                with igr._Seeded(seed):
                    H = ig.Graph.Degree_Sequence(ks, method=how)
            except ig.InternalError:
                raise GuessError(f"makeConfigurationModel: no {m} graph has these degrees") from None
            return _replace_graph(len(ks), H.get_edgelist(), "stubs", ks, f"makeConfigurationModel ({m})", layout)
        if m != "stubs":
            raise GuessError('makeConfigurationModel: method is "stubs", "simple" or "connected"')
        stubs = [i for i, k in enumerate(ks) for _ in range(k)]
        _r.Random(seed).shuffle(stubs)
        edges = [(stubs[i], stubs[i + 1]) for i in range(0, len(stubs), 2)]
        counts = None
        if simple:
            seen, kept = set(), []
            for a, b in edges:
                key = (min(a, b), max(a, b))
                if a != b and key not in seen:
                    seen.add(key)
                    kept.append((a, b))
            counts = {"selfloops": sum(1 for a, b in edges if a == b),
                      "multiedges": len(edges) - len(kept) - sum(1 for a, b in edges if a == b)}
            edges = kept
        label = "makeConfigurationModel" + (f" (simple: removed {counts['selfloops']} self-loops and "
                                            f"{counts['multiedges']} repeated edges)" if counts is not None else "")
        made = _replace_graph(len(ks), edges, "stubs", ks, label, layout, report_loops=counts is None)
        if counts is not None:
            return {**counts, "removed": True}
        return made

    def makeExpectedDegree(weights, seed=0, layout=True):
        """Replace the graph with a random network in which each pair i, j is
        joined independently with probability w_i w_j / sum(w) (at most 1),
        so node i's expected degree is about w_i: the Chung-Lu model, the
        configuration model's cousin with independent edges (Newman, Networks,
        section 12.1.2). No self-loops or repeated edges. The node field
        `expected` keeps w.

        Arguments:
            weights  each node's expected degree w: a list, or a node field of
                     the current graph
            seed     random seed
            layout   false skips laying out the new network

        Example: makeExpectedDegree([5.5, 3, 1.2])"""
        import random as _r
        w = [float(x) for x in _degrees_arg(weights, "makeExpectedDegree")]
        total = sum(w)
        if total <= 0:
            raise GuessError("makeExpectedDegree: the weights add up to 0")
        rnd = _r.Random(seed)
        edges = []
        for i in range(len(w)):
            for j in range(i + 1, len(w)):
                if rnd.random() < min(1.0, w[i] * w[j] / total):
                    edges.append((i, j))
        return _replace_graph(len(w), edges, "expected", w, "makeExpectedDegree", layout)

    def _build(n, edges, directed, node_fields, edge_fields, label, layout):
        """Replace the graph: n nodes nd0.., edges (a, b), and fields {name: (type, values)}."""
        import random as _r
        gr = session.graph
        gr.clear()
        nfs = {name: gr.addNodeField(name, t, 0) for name, (t, _v) in node_fields.items()}
        efs = {name: gr.addEdgeField(name, t, 0) for name, (t, _v) in edge_fields.items()}
        nodes = []
        for i in range(n):
            v = gr.addNode(f"nd{i}")
            v.label = f"nd{i}"
            v.x, v.y = scatter_position(v._name)
            for name, (_t, vals) in node_fields.items():
                nfs[name].set(v, vals[i])
            nodes.append(v)
        for k, (a, b) in enumerate(edges):
            e = gr.addEdge(nodes[a], nodes[b], directed)
            for name, (_t, vals) in edge_fields.items():
                efs[name].set(e, vals[k])
        session.scene()
        if layout and n > 0:
            session.lay_out_generated(n)
        note(f"generated {label}: {n} nodes, {len(edges)} edges")

    def makePriceModel(n, c=3, a=1.0, seed=0, layout=True):
        """Replace the graph with a citation network grown by Price's model
        (Newman, Networks, section 13.1): papers arrive one at a time, and
        each cites earlier papers chosen with probability proportional to
        in-degree + a, so the much-cited get cited more (cumulative
        advantage). The in-degrees end up with a power-law tail of exponent
        2 + a/c. Uses Newman's fast method: with probability c/(c + a) copy a
        citation made by a random earlier paper, otherwise pick a paper
        uniformly. Edges point from citing to cited. The field `born` gives
        each node's and edge's arrival step (paper k arrives at step k), so
        revealUpTo(step) replays the growth. This is directed preferential
        attachment: R's sample_pa(n, m) is makePriceModel(n, c=m, a=1).

        Arguments:
            n       how many papers (nodes)
            c       citations per paper (on average, when not a whole number)
            a       the head start every paper gets: higher a weakens the
                    rich-get-richer effect
            seed    random seed
            layout  false skips laying out the new network"""
        import random as _r
        n, c, a = int(n), float(c), float(a)
        if n < 2:
            raise GuessError("makePriceModel: n should be at least 2")
        if c <= 0 or a <= 0:
            raise GuessError("makePriceModel: c and a should be greater than 0")
        rnd = _r.Random(seed)
        edges, targets = [], []                      # targets: the cited end of every edge so far
        for new in range(1, n):
            want = int(c) + (1 if rnd.random() < c - int(c) else 0)
            want = min(want, new)
            cited = set()
            while len(cited) < want:
                if targets and rnd.random() < c / (c + a):
                    cited.add(rnd.choice(targets))   # in proportion to in-degree
                else:
                    cited.add(rnd.randrange(new))    # uniformly: the "+ a"
            for t in sorted(cited):
                edges.append((new, t))
                targets.append(t)
        _build(n, edges, True, {"born": (INTEGER, list(range(n)))},
               {"born": (INTEGER, [s_ for s_, _t in edges])}, "makePriceModel", layout)

    def makeBlockModel(sizes, p_in=None, p_out=None, seed=0, layout=True, edges=None):
        """Replace the graph with a stochastic block model: nodes in groups,
        each pair joined with a probability set by the two nodes' groups, so
        the network has community structure (Newman, Networks, section
        12.11.6). With edges= instead, the microcanonical model: exactly the
        given number of edges between each two groups, placed uniformly at
        random on distinct pairs (a simple graph; Peixoto's fixed e_rs). The
        node field `block` gives each node's group (0, 1, ...).

        Arguments:
            sizes   the number of nodes in each group, a list (a group may
                    be empty, as in a draw of the sizes)
            p_in    the probability of a tie inside a group; or a matrix of
                    probabilities between every pair of groups
            p_out   the probability of a tie between groups (needed unless
                    p_in is a matrix)
            seed    random seed
            layout  false skips laying out the new network
            edges   a symmetric matrix of block edge counts e_rs, as
                    mixingMatrix gives them: the edges between groups r and
                    s, and on the diagonal twice the edges inside a group
                    (mixingMatrix(block, show=false) gives it back, and
                    is taken here too, its groups in its order: sizes
                    follow the same order)

        Example: makeBlockModel([30, 30, 40], 0.3, 0.02)"""
        import random as _r
        sizes = [int(x) for x in sizes]
        if not sizes or min(sizes) < 0 or sum(sizes) < 1:
            raise GuessError("makeBlockModel: sizes are group sizes, 0 or more, with at least 1 node in all")
        k = len(sizes)
        block = [b for b, sz in enumerate(sizes) for _ in range(sz)]
        n = len(block)
        rnd = _r.Random(seed)
        if edges is not None:
            if p_in is not None or p_out is not None:
                raise GuessError("makeBlockModel: give probabilities or edges=, not both")
            from math import isqrt
            if isinstance(edges, dict):          # mixingMatrix's {r: {s: count}}, groups in its order
                keys = list(range(k)) if set(edges) <= set(range(k)) else list(edges)
                if len(keys) != k:
                    raise GuessError(f"makeBlockModel: edges= names {len(keys)} groups, sizes {k}")
                edges = [[edges.get(r, {}).get(s, 0) for s in keys] for r in keys]
            E = [[int(x) for x in row] for row in edges]
            if len(E) != k or any(len(r) != k for r in E):
                raise GuessError(f"makeBlockModel: edges= should be {k} x {k}")
            first = [sum(sizes[:r]) for r in range(k)]
            out = []
            for r in range(k):
                for s in range(r, k):
                    m = E[r][s] // 2 if r == s else E[r][s]
                    pairs = sizes[r] * (sizes[r] - 1) // 2 if r == s else sizes[r] * sizes[s]
                    if E[r][s] != E[s][r] or E[r][s] < 0 or (r == s and E[r][r] % 2):
                        raise GuessError("makeBlockModel: edges= is symmetric, 0 or more, with even counts on "
                                         "the diagonal (twice the edges inside a group)")
                    if m > pairs:
                        raise GuessError(f"makeBlockModel: {m} edges don't fit between groups {r} and {s} "
                                         f"({pairs} pairs)")
                    for t in rnd.sample(range(pairs), m):
                        if r == s:              # t-th pair (i, j), j < i, of the group, row by row
                            i = (1 + isqrt(1 + 8 * t)) // 2
                            out.append((first[r] + i, first[r] + t - i * (i - 1) // 2))
                        else:
                            out.append((first[r] + t // sizes[s], first[s] + t % sizes[s]))
            _build(n, out, False, {"block": (INTEGER, block)}, {}, "makeBlockModel", layout)
            return
        if isinstance(p_in, (list, tuple)):
            P = [[float(x) for x in row] for row in p_in]
            if len(P) != k or any(len(r) != k for r in P):
                raise GuessError(f"makeBlockModel: the matrix should be {k} x {k}")
        else:
            if p_in is None or p_out is None:
                raise GuessError("makeBlockModel(sizes, p_in, p_out): give p_out, or a matrix as p_in, or edges=")
            P = [[float(p_in) if i == j else float(p_out) for j in range(k)] for i in range(k)]
        if any(not 0 <= x <= 1 for r in P for x in r):
            raise GuessError("makeBlockModel: probabilities are between 0 and 1")
        edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rnd.random() < P[block[i]][block[j]]]
        _build(n, edges, False, {"block": (INTEGER, block)}, {}, "makeBlockModel", layout)

    def makeIslands(islands, size, p_in, between, seed=0, layout=True):
        """Replace the graph with islands: equal groups, each a random graph
        with tie probability p_in, and between every two islands exactly
        `between` ties joining random members (R's sample_islands). The node
        field `island` gives each node's island (0, 1, ...). makeBlockModel
        is the version with a tie probability between groups instead.

        Arguments:
            islands  how many islands
            size     nodes per island
            p_in     the probability of a tie inside an island
            between  ties between each pair of islands
            seed     random seed
            layout   false skips laying out the new network

        Example: makeIslands(4, 12, 0.8, 4)"""
        import numpy as np
        k, sz, between = int(islands), int(size), int(between)
        if k < 1 or sz < 1:
            raise GuessError("makeIslands: need at least 1 island of at least 1 node")
        if not 0 <= float(p_in) <= 1:
            raise GuessError("makeIslands: p_in is a probability, between 0 and 1")
        if not 0 <= between <= sz * sz:
            raise GuessError(f"makeIslands: between should be 0 to {sz * sz} (size x size)")
        rng = np.random.default_rng(seed)
        iu, ju = np.triu_indices(sz, 1)
        edges = []
        for a in range(k):
            keep = rng.random(len(iu)) < float(p_in)
            edges += [(a * sz + i, a * sz + j) for i, j in zip(iu[keep].tolist(), ju[keep].tolist())]
            for b in range(a + 1, k):
                for c in rng.choice(sz * sz, between, replace=False).tolist():
                    edges.append((a * sz + c // sz, b * sz + c % sz))
        _build(k * sz, edges, False, {"island": (INTEGER, [i // sz for i in range(k * sz)])}, {},
               "makeIslands", layout)

    def makeGrowingNetwork(n, m=2, gamma=1.0, a=1.0, extra=0.0, remove=0.0, seed=0, layout=True):
        """Replace the graph with an undirected network grown one node at a
        time (Newman, Networks, sections 13.2 and 13.4). Each new node links
        to existing nodes chosen with probability proportional to (degree +
        a)^gamma. Every node and edge has a `born` step; removed edges stay in
        the graph, hidden, with the step they were removed in `died` (-1 for
        edges still there), so revealUpTo(step) replays additions and
        removals.

        Arguments:
            n       how many nodes
            m       links each new node makes
            gamma   the attachment exponent: 1 is linear preferential
                    attachment (a power law), below 1 gives a stretched
                    exponential, above 1 "condensation" where one node gets a
                    finite share of all edges, and 0 is uniform attachment
            a       the head start added to every node's degree
            extra   edges added per step (on average) between existing nodes,
                    both ends chosen the same way
            remove  random edges deleted per step (on average)
            seed    random seed
            layout  false skips laying out the new network"""
        import numpy as np
        n, m = int(n), int(m)
        gamma, a, extra, remove = float(gamma), float(a), float(extra), float(remove)
        if m < 1 or n <= m:
            raise GuessError("makeGrowingNetwork: need m >= 1 and n > m")
        if a <= 0 and gamma != 0:
            raise GuessError("makeGrowingNetwork: a should be greater than 0, since new nodes have degree 0 "
                             "(for the book's pure k^gamma kernel use a tiny a, e.g. 0.01)")
        rng = np.random.default_rng(seed)
        deg = np.zeros(n)
        edges, born, died, alive, have = [], [], [], [], set()

        def add_edge(u, v, step):
            key = (min(u, v), max(u, v))
            if u == v or key in have:
                return False
            have.add(key)
            edges.append((u, v)); born.append(step); died.append(-1); alive.append(len(edges) - 1)
            deg[u] += 1; deg[v] += 1
            return True

        def weights(k):
            w = (deg[:k] + a) ** gamma if gamma != 0 else np.ones(k)
            return w / w.sum()

        for u in range(m + 1):                         # a small starting clique: step 0
            for v in range(u + 1, m + 1):
                add_edge(u, v, 0)
        node_born = [0] * (m + 1)
        for new in range(m + 1, n):
            step = new - m
            node_born.append(step)
            for t in rng.choice(new, size=m, replace=False, p=weights(new)):
                add_edge(new, int(t), step)
            for _ in range(rng.poisson(extra) if extra > 0 else 0):
                u, v = rng.choice(new, size=2, p=weights(new))     # between nodes already there, not the newcomer
                add_edge(int(u), int(v), step)
            for _ in range(rng.poisson(remove) if remove > 0 else 0):
                if not alive:
                    break
                j = alive.pop(int(rng.integers(len(alive))))
                died[j] = step
                u, v = edges[j]
                deg[u] -= 1; deg[v] -= 1
                have.discard((min(u, v), max(u, v)))
        _build(n, edges, False, {"born": (INTEGER, node_born)},
               {"born": (INTEGER, born), "died": (INTEGER, died)}, "makeGrowingNetwork", layout)
        for e in session.graph._edges_list():
            if e.died >= 0:
                e.visible = False
        if remove > 0:
            print(f"  {sum(1 for d in died if d >= 0)} edges were removed along the way (hidden; field died)")

    def makeCopyingModel(n, c=3, copy=0.5, seed=0, layout=True):
        """Replace the graph with a directed network grown by node copying
        (Newman, Networks, section 13.5, after Kleinberg et al.): each new
        node picks an existing node at random and goes through its out-links;
        each one is copied or else replaced by a link to a node chosen
        uniformly at random. Without any preference this gives a power-law
        in-degree distribution with exponent 1 + 1/copy (it is Price's model
        with a = c(1 - copy)/copy). Starts from c + 1 nodes each linking to
        all the others. Fields: `born` (arrival step, on nodes and edges) and
        `copied` (the index of the node copied, -1 for the first nodes).

        Arguments:
            n       how many nodes
            c       out-links per node
            copy    the probability (0 to 1) that each link is copied rather
                    than made at random
            seed    random seed
            layout  false skips laying out the new network"""
        import random as _r
        n, c, copy = int(n), int(c), float(copy)
        if c < 1 or n <= c + 1:
            raise GuessError("makeCopyingModel: need c >= 1 and n > c + 1")
        if not 0 <= copy <= 1:
            raise GuessError("makeCopyingModel: copy is a probability between 0 and 1")
        rnd = _r.Random(seed)
        outs = [[v for v in range(c + 1) if v != u] for u in range(c + 1)]
        node_born, copied = [0] * (c + 1), [-1] * (c + 1)
        edges, born = [(u, v) for u in range(c + 1) for v in outs[u]], [0] * ((c + 1) * c)
        for new in range(c + 1, n):
            src = rnd.randrange(new)
            mine = []
            for target in outs[src]:
                t = target if rnd.random() < copy else rnd.randrange(new)
                tries = 0
                while t in mine and tries < 20:          # keep the bibliography free of repeats
                    t, tries = rnd.randrange(new), tries + 1
                if t not in mine:
                    mine.append(t)
            outs.append(mine)
            step = new - c
            node_born.append(step)
            copied.append(src)
            for t in mine:
                edges.append((new, t))
                born.append(step)
        _build(n, edges, True, {"born": (INTEGER, node_born), "copied": (INTEGER, copied)},
               {"born": (INTEGER, born)}, "makeCopyingModel", layout)

    def _adjacency_lists():
        gr = g()
        nodes = gr._nodes_list()
        idx = {v: i for i, v in enumerate(nodes)}
        nbrs = [[] for _ in nodes]
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            nbrs[a].append(b)
            if a != b:
                nbrs[b].append(a)
        return nodes, nbrs

    def _sbm_terms(M, S, bern):
        """Each group pair's share of the log-likelihood, from the edge counts M (each counted from
        both ends) and the group sizes S (node counts, or degree totals when degree-corrected) along
        the last axis: m log(m / (S_r S_s)) (Karrer and Newman), or with bern the Bernoulli
        m log p + (N - m) log(1 - p), p = m / N, N = S_r S_s less S_r on the diagonal."""
        import numpy as np
        den = S[..., :, None] * S[..., None, :]
        if bern:
            den = den - np.eye(S.shape[-1]) * S[..., :, None]
        ok = (M > 0) & (den > 0)
        p = M / np.where(ok, den, 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(ok, M * np.log(np.where(ok, p, 1)), 0.0)
            if bern:
                t = t + np.where(ok & (p < 1), (den - M) * np.log1p(-np.where(ok & (p < 1), p, 0)), 0.0)
        return t

    def _sbm_loglik(M, nr, kr, dc):
        """Karrer and Newman's profile log-likelihood with degree correction (sum over group pairs
        r, s of m_rs log(m_rs / (k_r k_s)), m_rr counting each inside edge twice); without it, the
        Bernoulli block model's profile log-likelihood, as R's blockmodels reports it."""
        return float(_sbm_terms(M, kr if dc else nr, not dc).sum() / (1 if dc else 2))

    def _log_partitions(m, n):
        """ln q(m, n), the number of partitions of m into at most n parts: the coefficient of x^m in
        prod_{j<=n} 1/(1 - x^j), each factor a running sum along the residues mod j (floats, rescaled)."""
        import math
        import numpy as np
        m, n = int(round(m)), min(int(round(n)), int(round(m)))
        if m <= 0:
            return 0.0
        c = np.zeros(m + 1)
        c[0], scale = 1.0, 0.0
        for j in range(1, n + 1):
            p = np.zeros(-(-(m + 1) // j) * j)
            p[:m + 1] = c
            c = p.reshape(-1, j).cumsum(0).ravel()[:m + 1]
            if c[m] > 1e250:                   # c grows with the index, so c[m] is the largest
                scale += math.log(c[m])
                c /= c[m]
        return math.log(c[m]) + scale

    def _sbm_dl(grp, nbrs, deg, dc):
        """Peixoto's microcanonical description length in nats (Phys. Rev. E 95, 012317, 2017) of a
        simple graph's partition: -ln P(A | e, b[, k]) - ln P(k | e, b) - ln P(e) - ln P(b), with the
        uniform partition and edge-count priors and, degree-corrected, the degree prior through the
        degree histograms ("distributed"). Lower is better, and plain and degree-corrected fits compare."""
        import numpy as np
        from math import lgamma, log
        lf = lambda x: lgamma(x + 1)                          # noqa: E731
        lb = lambda a, b: lf(a) - lf(b) - lf(a - b)           # noqa: E731
        _labels, grp = np.unique(grp, return_inverse=True)
        B, N = int(grp.max()) + 1, len(grp)
        M, nr, kr = _counts(grp, nbrs, deg, B)               # M[r, s] = e_rs; M[r, r] = e_rr = 2 m_rr
        E = deg.sum() / 2
        S = lf(N) - sum(lf(x) for x in nr) + lb(N - 1, B - 1) + log(N)       # the partition
        S += lb(B * (B + 1) / 2 + E - 1, E)                                    # the edge counts
        S -= sum(lf(x) for x in M[np.triu_indices(B, 1)])
        S -= sum(x * log(2) + lf(x) for x in np.diag(M) / 2)                  # e_rr!! = 2^m_rr m_rr!
        if not dc:
            return S + float(sum(e * log(x) for e, x in zip(kr, nr) if e))
        S += sum(lf(x) for x in kr) - sum(lf(x) for x in deg)
        for r in range(B):
            _v, eta = np.unique(deg[grp == r], return_counts=True)
            S += _log_partitions(kr[r], nr[r]) + lf(nr[r]) - sum(lf(c) for c in eta)
        return S

    def _sbm_vem(A, grp, k, iters=200):
        """Variational EM for the Bernoulli block model (Daudin, Picard and Robin 2008) from the
        partition grp: (membership probabilities tau, group shares alpha, block probabilities Pi,
        ICL)."""
        import numpy as np
        n = len(A)
        off = 1 - np.eye(n)
        floor = 1 / (10 * n - 1)
        tau = np.full((n, k), 1e-6)
        tau[np.arange(n), grp] = 1
        tau /= tau.sum(1, keepdims=True)
        prev = None
        for _ in range(iters):
            alpha = np.maximum(tau.mean(0), 1e-12)
            Pi = np.clip((tau.T @ A @ tau) / np.maximum(tau.T @ off @ tau, 1e-300), 1e-10, 1 - 1e-10)
            if prev is not None and np.abs(Pi - prev).max() < 1e-9:
                break
            prev = Pi
            lP, lQ = np.log(Pi), np.log1p(-Pi)
            for _f in range(50):                       # the fixed point for tau given alpha, Pi
                S = A @ tau @ (lP - lQ).T + off @ tau @ lQ.T + np.log(alpha)
                new = np.exp(S - S.max(1, keepdims=True))
                new /= new.sum(1, keepdims=True)
                new = np.maximum(new, floor)           # as R's blockmodels: no membership below about 1/(10n)
                new /= new.sum(1, keepdims=True)
                done = np.abs(new - tau).max() < 1e-10
                tau = new
                if done:
                    break
        # ICL as R's blockmodels: the expected complete log-likelihood under the memberships tau,
        # less (Q(Q+1)/2) log(n(n-1)/2) / 2 for Pi and (Q-1) log(n) / 2 for alpha
        TA, TO = tau.T @ A @ tau, tau.T @ off @ tau
        comp = float(np.sum(TA * np.log(Pi) + (TO - TA) * np.log1p(-Pi)) / 2 + np.sum(tau @ np.log(alpha)))
        icl = comp - k * (k + 1) / 4 * np.log(n * (n - 1) / 2) - (k - 1) / 2 * np.log(n)
        return tau, alpha, Pi, icl

    def sbmClusters(count=None, degreeCorrected=True, restarts=5, seed=0, name="sbm_class"):
        """Divide the nodes into groups by fitting a stochastic block model by
        maximum likelihood (Newman, Networks, section 14.4; Karrer and Newman
        2011): the groups that make the observed edges most probable. Uses
        Kernighan-Lin passes of single-node moves from random starts and
        keeps the best. Returns the groups, with the fit's log-likelihood in
        .loglik, each group's share of the nodes in .sizes and the density
        of ties within and between groups in .pi (largest group first, as
        makeBlockModel takes them). For the plain model (degreeCorrected=
        false, the Bernoulli block model of R's blockmodels) the search ends
        with variational EM (Daudin, Picard and Robin 2008), which also gives
        each node's probability of belonging to each group in .memberships
        ({node: [p0, p1, ...]}), the largest of them in the node field
        <name>_p, and the integrated classification likelihood in .icl
        (higher is better when comparing counts). Edge direction and
        self-loops are ignored (a pair tied both ways is one tie). Meant for
        networks of up to a few hundred
        nodes.

        Arguments:
            count            how many groups; None (the default) chooses the
                             number too, by minimum description length (Peixoto 2017, the
                             microcanonical model, in nats as graph-tool's
                             state.entropy()): the fit plus the cost of
                             describing the model, so more groups must earn
                             their place. Peixoto's merge search (2014): from
                             every node alone, merge groups and move nodes,
                             halving the count while that helps, then home in;
                             it prints the description length of each count
                             tried (lower is better; plain and degree-corrected
                             compare, and the result's .dl holds it)
            degreeCorrected  true allows hubs and small nodes in the same
                             group; the plain model (false) tends to put hubs
                             in one group and everyone else in another, as on
                             the karate club
            restarts         how many random starts (with count=None, how many
                             merge searches)
            seed             random seed
            name             the node field that gets each node's group (0 =
                             largest)"""
        import numpy as np
        nodes, nbrs = _adjacency_lists()
        # a pair is one tie: i->j and j->i (or parallel edges) would count twice in the block
        # counts but once in A, so the likelihood and ICL would disagree
        nbrs = [sorted({j for j in ns if j != i}) for i, ns in enumerate(nbrs)]
        n = len(nodes)
        if count is not None and not 1 <= int(count) <= n:
            raise GuessError("sbmClusters: count should be between 1 and the number of nodes")
        deg = np.array([len(x) for x in nbrs], float)
        dc = bool(degreeCorrected)
        rng = np.random.default_rng(seed)
        from . import ergmkernel
        kern = ergmkernel.stats_backend()

        def kl_pass(grp):
            if kern is not None:          # the same pass compiled, each try scored from the 4k pairs it changes
                ergmkernel.sbm_kl_pass(kern, nbrs, deg, k, dc, grp)
                return grp, _sbm_loglik(*_counts(grp, nbrs, deg, k), dc)
            # a move of node i from r to t changes only the rows and columns r and t, so each try
            # costs O(k) in plain Python, not a whole likelihood; neighbor counts update as nodes move
            M, nr, kr = _counts(grp, nbrs, deg, k)
            L = _sbm_loglik(M, nr, kr, dc)
            cnt = np.zeros((n, k))
            for i in range(n):
                for j in nbrs[i]:
                    cnt[i, grp[j]] += 1
            moved = np.zeros(n, bool)
            best_state, best_L = grp.copy(), L
            for _step in range(n):
                cand = np.flatnonzero(~moved)
                if not len(cand):
                    break
                m, ar = len(cand), np.arange(len(cand))
                rs, C = grp[cand], cnt[cand]
                D = deg[cand] if dc else np.ones(m)
                size = kr if dc else nr
                Ls = np.full((m, k), -np.inf)
                for t in range(k):                     # every unmoved node tried in group t at once
                    Mn = np.broadcast_to(M, (m, k, k)).copy()
                    Mn[ar, rs, :] -= C
                    Mn[ar, :, rs] -= C
                    Mn[:, t, :] += C
                    Mn[:, :, t] += C
                    S = np.broadcast_to(size, (m, k)).copy()
                    S[ar, rs] -= D
                    S[:, t] += D
                    Ls[:, t] = np.where(rs == t, -np.inf, _sbm_terms(Mn, S, not dc).sum((1, 2)))
                best_ix = int(np.argmax(Ls))                # the first best, in node then group order
                choice = None if not np.isfinite(Ls.flat[best_ix]) else (Ls.flat[best_ix], int(cand[best_ix // k]), best_ix % k)
                if choice is None:
                    break
                _, i, t = choice
                r = int(grp[i])
                _move(M, cnt[i], r, t)
                nr[r] -= 1; nr[t] += 1
                kr[r] -= deg[i]; kr[t] += deg[i]
                for j in nbrs[i]:
                    cnt[j, r] -= 1; cnt[j, t] += 1
                grp[i] = t
                moved[i] = True
                L = _sbm_loglik(M, nr, kr, dc)
                if L > best_L + 1e-9:
                    best_state, best_L = grp.copy(), L
            return best_state, best_L

        def spectral(k):
            """A start from k-means on the leading eigenvectors of the normalized adjacency."""
            from .roles import _kmeans
            A = np.zeros((n, n))
            for i, ns in enumerate(nbrs):
                A[i, ns] = 1
            d = np.where(deg > 0, 1 / np.sqrt(np.maximum(deg, 1)), 0)
            _w, V = np.linalg.eigh(d[:, None] * A * d[None, :])
            X = V[:, -k:]
            X = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
            return _kmeans(X, k, seed)

        def fit(k, starts=()):
            best = None
            for start in list(starts) + [None] * max(1, int(restarts)):
                grp = rng.integers(k, size=n) if start is None else np.array(start)
                L = _sbm_loglik(*_counts(grp, nbrs, deg, k), dc)
                while True:                                   # passes until one no longer helps
                    new_grp, new_L = kl_pass(grp.copy())
                    if new_L <= L + 1e-9:
                        break
                    grp, L = new_grp, new_L
                if best is None or L > best[0]:
                    best = (L, grp.copy())
            return best

        A = np.zeros((n, n))
        for i, ns in enumerate(nbrs):
            A[i, ns] = 1

        def polish(k, L, grp):
            """The plain model: variational EM from the partition, keeping its most likely groups
            when they fit better; returns (L, grp, tau, ICL)."""
            if dc:
                return L, grp, None, None
            tau, _a, _p, icl = _sbm_vem(A, grp, k)
            lab = tau.argmax(1)
            L2 = _sbm_loglik(*_counts(lab, nbrs, deg, k), False)
            return (L2, lab, tau, icl) if L2 > L + 1e-9 else (L, grp, tau, icl)

        if count is None:
            import random as _random
            from .sbminfer import minimize
            adj = [dict.fromkeys(ns, 1) for ns in nbrs]
            runs = [minimize(adj, "dc" if dc else "ndc", _random.Random(int(seed) + j))
                    for j in range(max(1, int(restarts)))]
            best, tried = min(runs, key=lambda run: run[1][run[0].B][0])
            k, grp = best.B, np.array(best.compact())
            L = _sbm_loglik(*_counts(grp, nbrs, deg, k), dc)
            _L, _g, tau, icl = polish(k, L, grp)          # memberships and ICL only: the groups are the DL's
            note(f"sbmClusters: {k} group{'s' * (k != 1)} by minimum description length (" +
                  ", ".join(f"{B}: {v[0]:.1f}" for B, v in sorted(tried.items())) + ")")
        else:
            k = int(count)
            L, grp, tau, icl = polish(k, *fit(k, [spectral(k)] if k > 1 else ()))
        members = [[nodes[i] for i in range(n) if grp[i] == r] for r in range(k)]
        out = store_partition(g(), members, name, "group")
        fld = g().node_schema[str(getattr(name, "name", name))]
        keep = [r for r in range(k) if members[r]]
        keep.sort(key=lambda r: fld.get(members[r][0]))          # in the stored order: 0 = largest
        H = np.eye(k)[grp][:, keep]
        nr = H.sum(0)
        E = H.T @ A @ H
        object.__setattr__(out, "loglik", round(L, 4))
        object.__setattr__(out, "dl", round(_sbm_dl(grp, nbrs, deg, dc), 4))
        object.__setattr__(out, "sizes", (nr / n).tolist())
        object.__setattr__(out, "pi", (E / np.maximum(np.outer(nr, nr) - np.diag(nr), 1)).tolist())
        object.__setattr__(out, "memberships", None)
        object.__setattr__(out, "icl", None)
        if tau is not None:
            tau = tau[:, keep] / tau[:, keep].sum(1, keepdims=True)
            fp = g().addNodeField(f"{fld.name}_p", "DOUBLE", None)
            for i, v in enumerate(nodes):
                fp.set(v, float(tau[i].max()))
            object.__setattr__(out, "memberships", {v: tau[i].tolist() for i, v in enumerate(nodes)})
            object.__setattr__(out, "icl", round(float(icl), 4))
        return out

    def sbmScore(field, degreeCorrected=True):
        """Scores a given partition of the nodes as a stochastic block model,
        without fitting one: compare the groups of a node field (a known
        attribute, or a clustering) with each other or with sbmClusters' fit.
        Returns {"groups", "dl", "loglik", "marginal"}: the number of groups;
        Peixoto's description length in nats (graph-tool's
        BlockState(g, b=...).entropy(); lower is better); the profile
        log-likelihood (degree-corrected: Karrer and Newman's; plain: the
        Bernoulli block model's, with each block density at its estimate
        m_rs/n_rs), which always rises with more groups; and the plain
        model's log marginal likelihood with a uniform prior on each block
        density (the sum over group pairs of ln B(m_rs + 1, n_rs - m_rs + 1)),
        which, like the description length, charges for extra groups. Edge
        direction and self-loops are ignored (a pair tied both ways is one
        tie), as in sbmClusters.

        Arguments:
            field            the node field holding each node's group
            degreeCorrected  as in sbmClusters: the model of dl and loglik

        Example: sbmScore(dept, degreeCorrected=false)"""
        import numpy as np
        from math import lgamma
        from .model import as_field
        f = as_field(g(), field, "sbmScore", ("node",))
        nodes, nbrs = _adjacency_lists()
        nbrs = [sorted({j for j in ns if j != i}) for i, ns in enumerate(nbrs)]
        vals = [f.get(v) for v in nodes]
        if not nodes or None in vals:
            raise GuessError(f"sbmScore: every node needs a value of {f.name}")
        ids = {}
        grp = np.array([ids.setdefault(x, len(ids)) for x in vals])
        B, dc = len(ids), bool(degreeCorrected)
        deg = np.array([len(x) for x in nbrs], float)
        M, nr, kr = _counts(grp, nbrs, deg, B)
        pairs = np.outer(nr, nr) - np.diag(nr)               # n_rs, on the diagonal twice C(n_r, 2)
        lbeta = lambda a, b: lgamma(a) + lgamma(b) - lgamma(a + b)   # noqa: E731
        iu = np.triu_indices(B)
        k = np.where(iu[0] == iu[1], 2, 1)                   # M and pairs count inside a group twice
        marginal = sum(lbeta(m / d + 1, (p - m) / d + 1) for m, p, d in zip(M[iu], pairs[iu], k))
        return {"groups": B, "dl": round(float(_sbm_dl(grp, nbrs, deg, dc)), 4),
                "loglik": round(_sbm_loglik(M, nr, kr, dc), 4), "marginal": round(float(marginal), 4)}

    def _move(M, cnt, r, t):
        """Update the group-pair counts m (each edge counted from both ends) when a node with
        cnt[u] neighbors in each group u moves from group r to group t."""
        for u in range(len(cnt)):
            c = cnt[u]
            if c:
                M[r, u] -= c; M[u, r] -= c
                M[t, u] += c; M[u, t] += c

    def _counts(grp, nbrs, deg, k):
        import numpy as np
        M = np.zeros((k, k))
        for i, ns in enumerate(nbrs):
            for j in ns:
                M[grp[i], grp[j]] += 1
        return M, np.bincount(grp, minlength=k).astype(float), np.bincount(grp, weights=deg, minlength=k)

    def makeLFR(n=250, tau1=2.5, tau2=1.5, mu=0.1, degree=10, maxDegree=None, minCommunity=20, seed=0, layout=True):
        """Replace the graph with a Lancichinetti-Fortunato-Radicchi benchmark
        network: power-law degrees and community sizes, with a share of each
        node's edges leaving its community (Newman, Networks, section
        14.6.2). The node field `community` holds the planted groups (0 =
        largest), to compare with what an algorithm finds:
        compareClusters(louvain_class, community).

        Arguments:
            n             how many nodes
            tau1          the exponent of the power-law degrees
            tau2          the exponent of the power-law community sizes
            mu            the share of each node's edges leaving its
                          community: near 0 gives obvious communities; past
                          about 0.5 they stop being communities at all
            degree        the mean degree
            maxDegree     the largest degree (default: no cap set)
            minCommunity  the smallest community size
            seed          random seed. The construction fails for some seeds,
                          so up to ten seeds from this one are tried, the same
                          ones every time; if all fail, try larger
                          communities or a lower mu
            layout        false skips laying out the new network"""
        nx = __import__("networkx")
        seed = 0 if seed is None else seed
        G, last = None, None
        # networkx derives the minimum degree from the mean by a slow pure-Python search, the
        # same on every retry: do it once and pass it on (its own code path, so the same graphs)
        target = dict(average_degree=float(degree))
        try:
            from networkx.generators.community import _generate_min_degree
            target = dict(min_degree=_generate_min_degree(float(tau1), float(degree),
                                                         int(maxDegree) if maxDegree else int(n), 1.0e-7, 500))
        except ImportError:
            pass                                      # a networkx without it: let each try derive it
        except Exception as ex:  # noqa: BLE001      # no such degree: every try would fail the same way
            last, target = ex, None
        for tries in range(10 if target else 0):      # networkx gives up on some seeds: try the next few
            try:
                G = nx.LFR_benchmark_graph(int(n), float(tau1), float(tau2), float(mu), **target,
                                           max_degree=int(maxDegree) if maxDegree else None,
                                           min_community=int(minCommunity), seed=int(seed) + tries, max_iters=500)
                break
            except Exception as ex:  # noqa: BLE001
                last = ex
        if G is None:
            raise GuessError(f"makeLFR couldn't build that network ({type(last).__name__}: {last}); "
                             "try a larger minCommunity, a larger n or a lower mu") from None
        if tries:
            print(f"  (seed {int(seed)} didn't work out; used seed {int(seed) + tries})")
        comms = []
        for v in G:
            c = frozenset(G.nodes[v]["community"])
            if c not in comms:
                comms.append(c)
        comms.sort(key=lambda c: (-len(c), min(c)))
        cid = {v: i for i, c in enumerate(comms) for v in c}
        G.remove_edges_from(list(nx.selfloop_edges(G)))
        order = sorted(G)
        index = {v: i for i, v in enumerate(order)}
        _build(len(order), [(index[a], index[b]) for a, b in G.edges()], False,
               {"community": (INTEGER, [cid[v] for v in order])}, {}, "makeLFR", layout)
        print(f"  {len(comms)} planted communities (field community), mixing mu = {float(mu):g}")

    def corePeriphery(name="core", method="flip"):
        """corePeriphery() splits the nodes into a densely connected core and a
        periphery that links to the core but hardly to itself (Newman, Networks,
        section 14.7.3; Borgatti and Everett's discrete model): the split that
        best matches the ideal pattern where every pair involving a core node
        is linked and no pair of peripheral nodes is. Returns the field, with
        .size (the core's size) and .fit (the correlation with the ideal
        pattern). Direction is ignored.

        Arguments:
            name    the node field set to 1 in the core, 0 outside
            method  "flip" (the pattern above: start from the top nodes by
                    degree, then flip single nodes while the fit improves).
                    The others use netUtils' pattern, where core-periphery
                    pairs don't count either way, only that the core is
                    complete and the periphery empty: "degree" (rk1_dc) and
                    "eigenvector" (rk1_ec) try every cut of the nodes by
                    degree or eigenvector centrality and keep the best;
                    "search" starts from the better of those two and flips
                    single nodes while the fit improves (in place of
                    netUtils' genetic algorithm, GA)

        Example: corePeriphery(method="search").fit"""
        import numpy as np
        nodes, nbrs = _adjacency_lists()
        n = len(nodes)
        if n < 3:
            raise GuessError("corePeriphery needs at least 3 nodes")
        A = np.zeros((n, n))
        for i, ns in enumerate(nbrs):
            for j in ns:
                if i != j:
                    A[i, j] = A[j, i] = 1.0
        iu = np.triu_indices(n, 1)
        a = A[iu]
        method = str(method).lower()
        if method not in ("flip", "degree", "eigenvector", "search"):
            raise GuessError('corePeriphery method should be "flip", "degree", "eigenvector" or "search"')

        def fit(core):
            if method == "flip":
                ideal = (core[:, None] | core[None, :]).astype(float)[iu]
                x = a
            else:                                      # netUtils: core-periphery pairs left out
                c = core[iu[0]]
                keep = c == core[iu[1]]
                ideal, x = c[keep].astype(float), a[keep]
            if ideal.std() == 0 or x.std() == 0:
                return -1.0
            return float(np.corrcoef(x, ideal)[0, 1])

        def cuts(score):                               # every threshold, first-seen order, as netUtils
            best_core, best = None, -2.0
            for t in dict.fromkeys(score.tolist()):
                core = score >= t
                f = fit(core) if core.sum() > 1 else -2.0
                if f > best:
                    best, best_core = f, core
            return best_core, best
        deg = A.sum(1)
        if method == "flip":
            best_core, best = None, -2.0
            for size in range(1, n):                   # start from the top nodes by degree, then refine
                core = np.zeros(n, bool)
                core[np.argsort(-deg)[:size]] = True
                f = fit(core)
                if f > best:
                    best, best_core = f, core
        else:
            vals, vecs = np.linalg.eigh(A)
            ev = np.abs(vecs[:, -1])
            ev = np.round(ev / ev.max(), 8) if ev.max() > 0 else ev
            best_core, best = max([cuts(deg)] * (method != "eigenvector") + [cuts(ev)] * (method != "degree"),
                                  key=lambda r: r[1])
            if best_core is None:
                raise GuessError("corePeriphery found no split with a core of two or more nodes")
        core = best_core.copy()
        improved = method in ("flip", "search")
        while improved:                                # single-node flips while they help
            improved = False
            for i in np.argsort(-deg):
                core[i] = not core[i]
                f = fit(core)
                if f > best + 1e-12:
                    best, improved = f, True
                else:
                    core[i] = not core[i]
        f = session.ns["setField"]({nodes[i]: int(core[i]) for i in range(n)}, str(name))
        f.size, f.fit = int(core.sum()), round(best, 4)
        return f

    def rankNodes(name="rank", alpha=0.0, endorsements=False):
        """rankNodes() places the nodes of a directed network on a ladder so that
        edges mostly point the same way (Newman, Networks, section 14.7.4): the
        SpringRank method (De Bacco, Larremore and Moore 2018), where each edge
        i -> j is a spring pulling i one unit above j, as in dominance networks
        (i beat j) or who-hires-whose-graduates (j hired from i). Returns the
        field, with .agreement: the share of edges that agree with the ladder.

        Arguments:
            name          the node field that gets each node's rank (higher =
                          above)
            alpha         above 0 pulls ranks toward 0 (useful when the
                          network is in pieces)
            endorsements  true reads each edge the other way, j above i, for
                          links, citations or votes, where pointing to someone
                          ranks them up"""
        import numpy as np
        gr = g()
        nodes = gr._nodes_list()
        idx = {v: i for i, v in enumerate(nodes)}
        n = len(nodes)
        A = np.zeros((n, n))
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                A[idx[e._n1], idx[e._n2]] += 1.0
                if not e._directed:
                    A[idx[e._n2], idx[e._n1]] += 1.0
        if endorsements:
            A = A.T                                    # i -> j endorses j: j goes up
        dout, din = A.sum(1), A.sum(0)
        L = np.diag(dout + din) - (A + A.T) + float(alpha) * np.eye(n)
        b = dout - din
        rank = np.linalg.lstsq(L, b, rcond=None)[0]
        rank -= rank.min()
        f = session.ns["setField"]({nodes[i]: float(rank[i]) for i in range(n)}, str(name))
        down = sum(A[i, j] for i in range(n) for j in range(n) if A[i, j] and rank[i] > rank[j])
        total = A.sum()
        f.agreement = round(float(down / total), 4) if total else 1.0
        return f

    for fn in (katzCentrality, structuralBalance, kComponents, bowTie, fitPowerLaw, makeConfigurationModel,
               makeExpectedDegree, makePriceModel, makeBlockModel, makeIslands, makeGrowingNetwork, makeCopyingModel,
               sbmClusters, sbmScore, makeLFR, corePeriphery, rankNodes):
        reg(fn.__name__, fn)
