"""Centrality and ego networks as UCINET reports them, written from the
published methods:

    centralization(field)           Freeman (1979) whole-graph centralization of degree, closeness, ...
    reachCentrality(k)              share of nodes within k steps; distance-weighted reach (Borgatti 2006)
    kBetweenness(k)                 betweenness counting only paths of length <= k (Borgatti & Everett 2006)
    approxBetweenness(samples)      betweenness from sampled sources (Brandes & Pich 2007), for big graphs
    powerCentrality(beta)           Bonacich (1987) power centrality, beta may be negative
    groupCentrality(nodes)          group degree, closeness, betweenness of a set (Everett & Borgatti 1999)
    egoStats(field)                 ego-network composition per node (Burt 1984; Marsden 1987; UCINET Ego Networks)

Node fields computed on first use (next to constraint and effsize):

    information     Stephenson & Zelen (1989) information centrality, per connected component
    efficiency      Burt's efficiency: effsize / number of contacts
    burt_hierarchy  Burt (1992) hierarchy: how much of the constraint comes from one contact

networkx (BSD) is used for its group_* centralities (Everett & Borgatti) and
Burt's local constraint; the rest is written from the papers.
"""
import math
from collections import Counter, deque

import numpy as np

from .algorithms import _nx
from .model import DOUBLE, INT, NODE, GuessError, Node, as_field, elements_of, note
from .structure import _burt, _effsize, _undirected

MODES = ("both", "out", "in")


# ---- adjacency --------------------------------------------------------------

def _adj(graph, mode="out"):
    """{node: set of neighbors}: "out" follows directed edges forwards, "in"
    backwards, "both" either way (undirected edges count both ways)."""
    if mode not in MODES:
        raise GuessError('mode should be "both", "out" or "in"')
    nb = {v: set() for v in graph._nodes_list()}
    for e in graph._edges_list():
        a, b = e._n1, e._n2
        if a is b:
            continue
        if not e._directed or mode in ("out", "both"):
            nb[a].add(b)
        if not e._directed or mode in ("in", "both"):
            nb[b].add(a)
    return nb


def _hops(nb, s, k=None):
    """{node: distance} from s, out to k steps (all if k is None)."""
    dist, q = {s: 0}, deque([s])
    while q:
        v = q.popleft()
        if k is not None and dist[v] >= k:
            continue
        for w in nb[v]:
            if w not in dist:
                dist[w] = dist[v] + 1
                q.append(w)
    return dist


# ---- computed node fields ---------------------------------------------------

def _information(graph):
    """Stephenson & Zelen: with C = (L + J)^-1 on a component of k nodes,
    I_i = 1 / (C_ii + (trace C - 2 sum_j C_ij) / k), i.e. k / sum_j resistance(i, j)."""
    nx = _nx()
    G = _undirected(graph)
    out = {}
    for comp in nx.connected_components(G):
        comp = list(comp)
        k = len(comp)
        if k == 1:
            out[comp[0]] = 0.0
            continue
        if k > 3000:
            raise GuessError("information inverts an n x n matrix; this component has more than 3000 nodes")
        pos = {v: i for i, v in enumerate(comp)}
        L = np.zeros((k, k))
        for a, b in G.subgraph(comp).edges():
            i, j = pos[a], pos[b]
            L[i, j] -= 1
            L[j, i] -= 1
            L[i, i] += 1
            L[j, j] += 1
        C = np.linalg.inv(L + 1.0)
        info = 1.0 / (np.diag(C) + (np.trace(C) - 2 * C.sum(1)) / k)
        out.update({v: float(info[i]) for v, i in pos.items()})
    return out


def _efficiency(graph):
    burt = _burt(graph)
    if burt:
        nodes, _src, deg, _lc, eff = burt
        eff = np.where(np.isnan(eff), 0.0, eff).tolist()          # as _effsize
        return {v: (x / d if d else None) for v, x, d in zip(nodes, eff, deg.tolist())}
    G = _undirected(graph)
    eff = _effsize(graph)
    return {v: (eff[v] / G.degree(v) if G.degree(v) else None) for v in graph._nodes_list()}


def _hierarchy(graph):
    """Burt: sum_j r_j ln r_j / (N ln N), r_j = c_ij / (C / N), over the N contacts."""
    burt = _burt(graph)
    if burt:
        nodes, src, deg, lc, _eff = burt
        n = len(nodes)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = lc / (np.bincount(src, lc, n) / np.maximum(deg, 1))[src]
            terms = np.where(r > 0, r * np.log(np.where(r > 0, r, 1)), 0.0)
            h = np.bincount(src, terms, n) / (deg * np.log(np.maximum(deg, 1)))
        return {v: (float(x) if d >= 2 else None) for v, x, d in zip(nodes, h.tolist(), deg.tolist())}
    nx = _nx()
    G = _undirected(graph)
    out = {}
    for v in graph._nodes_list():
        alters = list(G[v])
        N = len(alters)
        if N < 2:
            out[v] = None                  # undefined with fewer than two contacts
            continue
        c = np.array([nx.local_constraint(G, v, j, weight="weight") for j in alters])
        r = c / (c.sum() / N)
        out[v] = float(np.sum(np.where(r > 0, r * np.log(np.where(r > 0, r, 1)), 0.0)) / (N * math.log(N)))
    return out


LAZY = {"information": _information, "efficiency": _efficiency, "burt_hierarchy": _hierarchy}


# ---- commands ---------------------------------------------------------------

def install(session):
    for name, fn in LAZY.items():
        session.graph.lazy_fields[(NODE, name)] = fn

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def store(values, name, ftype=DOUBLE):
        f = g().addNodeField(str(getattr(name, "name", name)), ftype, 0 if ftype == INT else 0.0)
        for v, x in values.items():
            f.set(v, x)
        return f

    def node_list(nodes, what):
        gr = g()
        if isinstance(nodes, str) and nodes in gr._nodes:
            return [gr._nodes[nodes]]
        out = [x for x in elements_of(nodes) if isinstance(x, Node)]
        if not out:
            raise GuessError(f"{what} needs some nodes, e.g. {what}([v1, v2]) or {what}(dept == 'x')")
        return list(dict.fromkeys(out))

    @cmd
    def centralization(field="degree", normalize="freeman"):
        """Freeman's (1979) centralization of the whole graph: how far the most
        central node stands above all the others, sum(max - value) over the nodes,
        divided by the largest that sum can be on any graph of this size (reached
        by a star). 1: a star, everything through one node; 0: every node equally
        central (a cycle).
            centralization(degree)
            centralization(betweenness)
            centralization(closeness)
            centralization(eigenvector)
        indegree and outdegree use the directed maximum (n-1)^2, degree on a
        directed graph (in + out) 2(n-1)(n-2). Weighted degree is
        measured against the same total weight T on a star: instrength and
        outstrength against (n-1) x T (one node receives, or sends, everything;
        (n-2) x T as for strength when no edge is directed), strength against
        (n-2) x T. For any other numeric field there is no known maximum, so it
        divides by (n - 1) x (max - min), the observed range (says so when it
        does).

        Arguments:
            field      the numeric node field to measure, e.g. degree,
                       betweenness, closeness, eigenvector, indegree, strength
            normalize  which maximum degree and eigenvector are divided by
                       (betweenness and closeness are the same in all three):
                         "freeman"  the default: the largest value a graph of
                                    this size can reach (degree as sna and
                                    igraph's centr_degree(loops=FALSE);
                                    eigenvector of unit length against a star)
                         "igraph"   igraph's defaults: degree counts a self
                                    loop on every node (centr_degree, n(n-1));
                                    eigenvector scaled to max 1, against n-2
                                    (n-1 directed) (centr_eigen)
                         "sna"      sna's centralization(): degree as
                                    "freeman"; eigenvector of unit length
                                    against (n-2)/sqrt(2) (n-1 directed)

        Example:  centralization(eigenvector, normalize="igraph")"""
        gr = g()
        f = as_field(gr, field, "centralization", (NODE,))
        normalize = str(normalize).lower()
        if normalize not in ("freeman", "igraph", "sna"):
            raise GuessError('normalize should be "freeman", "igraph" or "sna"')
        nodes = gr._nodes_list()
        n = len(nodes)
        if n < 3:
            raise GuessError("centralization needs at least 3 nodes")
        x = np.array([float(f.get(v) or 0.0) for v in nodes])
        directed = any(e._directed for e in gr._edges_list())
        if f.name in ("eigenvector", "weigenvector"):
            x = x / ((x.max() if normalize == "igraph" else np.linalg.norm(x)) or 1.0)
        loops = normalize == "igraph"
        one_way = n * (n - 1) if loops else (n - 1) ** 2 if directed else (n - 1) * (n - 2)
        both = (2 * (n - 1) ** 2 if loops else 2 * (n - 1) * (n - 2)) if directed else \
            n * (n - 1) if loops else (n - 1) * (n - 2)
        eigen = {"freeman": (n - 1 - math.sqrt(n - 1)) / math.sqrt(2),
                 "igraph": n - 1 if directed else n - 2,
                 "sna": n - 1 if directed else (n - 2) / math.sqrt(2)}[normalize]
        star = {"degree": both, "totaldegree": both, "indegree": one_way, "outdegree": one_way,
                # raw betweenness: the star center lies on all (n-1)(n-2)/2 pairs (twice that directed)
                "betweenness": (n - 1) ** 2 * (n - 2) / (1 if directed else 2),
                "closeness": (n - 1) * (n - 2) / (2 * n - 3),
                "eigenvector": eigen, "weigenvector": eigen,
                # T = total edge weight: sum(x) for in/out strength, sum(x)/2 for strength (each edge counts twice)
                "instrength": (n - 1 if directed else (n - 2) / 2) * x.sum(),
                "outstrength": (n - 1 if directed else (n - 2) / 2) * x.sum(),
                "strength": (n - 2) / 2 * x.sum()}.get(f.name)
        spread = float((x.max() - x).sum())
        if star is None:
            rng = float(x.max() - x.min())
            print(f"{f.name} has no known maximum: divided by (n - 1) x its observed range")
            return spread / ((n - 1) * rng) if rng > 0 else 0.0
        return spread / star if star else 0.0

    @cmd
    def reachCentrality(k=2, mode="out", name="reach"):
        """Stores each node's share of the other nodes it reaches within k steps
        (Borgatti 2006: who spreads something furthest in a few steps), and in
        "dw" + name the distance-weighted reach, the mean over the other nodes of
        1/distance (0 for unreachable), so a node 1 step away counts 1, 2 steps
        1/2, ... Returns the reach field.
            reachCentrality(2)
            highest(reach, 5)

        Arguments:
            k     most steps away a node can be and still count (1 or more)
            mode  "out" follows directed edges forwards (spreading), "in"
                  backwards, "both" either way
            name  node field for the reach (the distance-weighted reach goes in
                  "dw" + name)"""
        gr = g()
        k = int(k)
        if k < 1:
            raise GuessError("k should be at least 1")
        nb = _adj(gr, mode)
        n1 = max(len(nb) - 1, 1)
        reach, dw = {}, {}
        from . import igr
        ig = igr.module()
        if ig is not None and len(nb) > 1:              # in C: arcs along which v reaches w
            order = list(nb)
            at = {v: i for i, v in enumerate(order)}
            H = ig.Graph(n=len(order), edges=[(at[v], at[w]) for v in order for w in nb[v]], directed=True)
            within = H.neighborhood_size(order=k, mode="out")
            harm = H.harmonic_centrality(mode="out", normalized=False)
            for i, v in enumerate(order):
                reach[v] = (within[i] - 1) / n1
                dw[v] = harm[i] / n1
        else:
            for v in nb:
                d = _hops(nb, v)
                reach[v] = sum(1 for x in d.values() if 0 < x <= k) / n1
                dw[v] = sum(1.0 / x for x in d.values() if x > 0) / n1
        name = str(getattr(name, "name", name))
        store(dw, "dw" + name)
        return store(reach, name)

    @cmd
    def kBetweenness(k=2, name="kbetweenness"):
        """Betweenness counting only shortest paths of at most k steps (Borgatti &
        Everett 2006: brokerage that matters locally, since long chains rarely
        carry anything). Like betweenness it counts each pair once in an
        undirected graph; directed edges are followed forwards. With k as large as
        the diameter it equals betweenness. Written as Brandes' algorithm with the
        search cut off at k steps. Stored and returned.
            kBetweenness(2)
            sortBy(kbetweenness)[-5:]

        Arguments:
            k     longest path, in steps, that counts (1 or more)
            name  node field to store it in"""
        gr = g()
        k = int(k)
        if k < 1:
            raise GuessError("k should be at least 1")
        nb = _adj(gr, "out")
        directed = any(e._directed for e in gr._edges_list())
        bc = dict.fromkeys(nb, 0.0)
        for s in nb:
            dist, sigma, preds, order = {s: 0}, {s: 1.0}, {s: []}, []
            q = deque([s])
            while q:
                v = q.popleft()
                order.append(v)
                if dist[v] >= k:
                    continue
                for w in nb[v]:
                    if w not in dist:
                        dist[w], sigma[w], preds[w] = dist[v] + 1, 0.0, []
                        q.append(w)
                    if dist[w] == dist[v] + 1:
                        sigma[w] += sigma[v]
                        preds[w].append(v)
            delta = dict.fromkeys(order, 0.0)
            for w in reversed(order):
                for v in preds[w]:
                    delta[v] += sigma[v] / sigma[w] * (1 + delta[w])
                if w is not s:
                    bc[w] += delta[w]
        if not directed:
            bc = {v: x / 2 for v, x in bc.items()}
        return store(bc, name)

    @cmd
    def approxBetweenness(samples=500, seed=0, cutoff=None, edges=False, name="approx_betweenness", normalized=False):
        """Betweenness estimated from shortest paths out of a random sample of
        source nodes (Brandes & Pich 2007), scaled up so that on average it equals
        the exact value (same scale as betweenness, not normalised). Seconds where
        the exact betweenness field takes minutes on 100k nodes; the top nodes come
        out the same, small values are noisier. The betweenness field itself stays
        exact. Stored (in a field of its own) and returned.
            approxBetweenness(500)
            approxBetweenness(500, cutoff=3)
            approxBetweenness(edges=true)
            approxBetweenness(None, normalized=true)

        Arguments:
            samples     how many source nodes (more: closer to exact; none or
                        the number of nodes: exact)
            seed        the same seed picks the same sources
            cutoff      count only paths of at most this many steps (needs
                        igraph)
            edges       true: edge betweenness, in an edge field
            name        field to store it in
            normalized  true divides by the number of pairs, as networkx's
                        betweenness_centrality does: (n-1)(n-2)/2 for nodes,
                        n(n-1)/2 for edges (not halved when edges are
                        directed); with samples=None it is networkx's exact
                        value. Default: raw counts, like the betweenness field"""
        from .algorithms import _betweenness_sampled
        if cutoff is not None and int(cutoff) < 1:
            raise GuessError("cutoff should be at least 1")
        vals = _betweenness_sampled(g(), samples, int(seed), None if cutoff is None else int(cutoff), bool(edges))
        n = len(g()._nodes)
        pairs = (n * (n - 1) if edges else (n - 1) * (n - 2)) / (1 if any(e._directed for e in g()._edges_list()) else 2)
        if normalized and pairs > 0:
            vals = {k: x / pairs for k, x in vals.items()}
        if not edges:
            return store(vals, name)
        f = g().addEdgeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for e, x in vals.items():
            f.set(e, x)
        return f

    @cmd
    def powerCentrality(beta, name="power"):
        """Bonacich's (1987) power centrality, c = alpha (I - beta A)^-1 A 1, scaled
        (alpha) so the squares of the values add up to the number of nodes.
        Directed edges count for the sender. Stored and returned, with .beta and
        .limit.
            powerCentrality(0.1)
            powerCentrality(-0.2)

        Arguments:
            beta  above 0: being tied to well-connected nodes makes you central
                  (like eigenvector centrality as beta nears 1/lambda); below 0:
                  being tied to nodes with few other options gives you power
                  (exchange networks); 0: degree. |beta| must be below 1/lambda,
                  the adjacency matrix's largest eigenvalue (returned as .limit)
            name  node field to store it in"""
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if n == 0:
            raise GuessError("the graph has no nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        A = np.zeros((n, n))
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                A[idx[e._n1], idx[e._n2]] = 1.0
                if not e._directed:
                    A[idx[e._n2], idx[e._n1]] = 1.0
        lam = float(max(abs(np.linalg.eigvals(A))))
        limit = 1.0 / lam if lam > 1e-12 else float("inf")
        b = float(beta)
        if abs(b) >= limit:
            raise GuessError(f"beta must be between -{limit:.4g} and {limit:.4g} (1/lambda)")
        c = np.linalg.solve(np.eye(n) - b * A, A.sum(1))
        norm = float(np.sqrt((c ** 2).sum()))
        c = c * math.sqrt(n) / norm if norm > 0 else c
        f = store({v: float(c[i]) for i, v in enumerate(nodes)}, name)
        f.beta, f.limit = b, limit
        return f

    @cmd
    def groupCentrality(nodes):
        """How central a set of nodes is as a group (Everett & Borgatti 1999), e.g. a
        team or the nodes keyPlayers picks:
          degree       share of the nodes outside the group tied to a member
          closeness    nodes outside / total distance from the group (nearest member)
          betweenness  share of pairs outside the group whose shortest paths go
                       through a member (counted fractionally)
        Direction and weights are ignored. Degree and closeness from networkx's
        group_* functions; betweenness from the compiled path kernel when it is
        there (on disconnected graphs networkx's value depends on the group's order).
        Returns {"degree": ..., "closeness": ..., "betweenness": ...}.
            groupCentrality([v1, v2, v3])
            groupCentrality(dept == "Sales")

        Arguments:
            nodes  the group: a list or set of nodes (it must leave some nodes
                   outside)"""
        nx = _nx()
        S = node_list(nodes, "groupCentrality")
        G = _undirected(g())
        if len(S) >= len(G):
            raise GuessError("the group should leave some nodes outside it")
        # networkx's group betweenness goes wrong when two group members' hashes collide in a
        # set (nodes hash by address, so at random): small integers never collide
        idx = {v: i for i, v in enumerate(G)}
        G, S = nx.relabel_nodes(G, idx), [idx[v] for v in S]
        from . import ergmkernel
        ab = np.array(list(G.edges()), np.int64).reshape(-1, 2)
        grp = np.zeros(len(G), bool)
        grp[S] = True
        # the kernel's count over ordered pairs outside the group, normalised as networkx does
        k = ergmkernel.paths_group(len(G), np.concatenate([ab[:, 0], ab[:, 1]]), np.concatenate([ab[:, 1], ab[:, 0]]), grp)
        out = len(G) - int(grp.sum())
        return {"degree": float(nx.group_degree_centrality(G, S)),
                "closeness": float(nx.group_closeness_centrality(G, S)),
                "betweenness": float(nx.group_betweenness_centrality(G, S)) if k is None
                else k / (out * (out - 1)) if out > 1 else 0.0}

    @cmd
    def egoStats(field=None, nodes=None, mode="both", write=False, name="ego"):
        """Describes every node's ego network (the node, its alters = neighbors, and
        the ties among them), one row per ego, as UCINET's Ego Networks does (Burt
        1984; Marsden 1987):
          size        number of alters
          ties        pairs of alters tied to each other (either direction)
          pairs       pairs of alters, size (size - 1) / 2
          density     ties / pairs
          broker      pairs of alters not tied (holes ego bridges); nbroker = broker / pairs
          reach2      share of the other nodes within two steps of ego
          reach_eff   nodes within two steps / size (new contacts per direct one)
        With a field, the alters' composition: a count per value (n:value) and
        share (p:value), heterogeneity (Blau 1 - sum p^2), iqv (Blau scaled to
        0..1 by the field's number of values), diversity (Shannon's -sum p ln p,
        as egor's alts_diversity_entropy), same (share of alters with ego's
        value) and ei (E-I for ego: (different - same) / size). For a numeric
        field instead: alter_mean and absdiff (mean |ego - alter|). Returns the
        table.
            egoStats()
            egoStats(dept, nodes=[v1, v2])
            egoStats(dept, write=true)        # also store the numbers in ego_size, ego_density, ...

        Arguments:
            field  node field whose values among the alters to describe (default:
                   none, structure only)
            nodes  the egos to describe (default: all nodes)
            mode   for directed graphs: "both", "out" (whom ego names) or "in" (who
                   names ego)
            write  true also stores each column as a node field
            name   prefix for those fields: name + "_" + column"""
        gr = g()
        nb = _adj(gr, mode)
        egos = gr._nodes_list() if nodes is None else node_list(nodes, "egoStats")
        both = _adj(gr, "both") if mode != "both" else nb
        f = None if field is None else as_field(gr, field, "egoStats", (NODE,))
        numeric = f is not None and f.type in (INT, DOUBLE) and not getattr(f, "categorical", False)
        values = [] if f is None or numeric else sorted((v for v in f.distinct if v is not None), key=str)
        n1 = max(len(nb) - 1, 1)
        rows = []
        for ego in egos:
            alters = list(nb[ego])
            size = len(alters)
            ties = sum(1 for i, a in enumerate(alters) for b in alters[i + 1:] if b in both[a])
            pairs = size * (size - 1) // 2
            within2 = len(_hops(nb, ego, 2)) - 1
            row = {"node": ego, "size": size, "ties": ties, "pairs": pairs,
                   "density": ties / pairs if pairs else None, "broker": pairs - ties,
                   "nbroker": (pairs - ties) / pairs if pairs else None,
                   "reach2": within2 / n1, "reach_eff": within2 / size if size else None}
            if numeric:
                ev = f.get(ego)
                av = [float(f.get(a)) for a in alters if f.get(a) is not None]
                row["alter_mean"] = sum(av) / len(av) if av else None
                row["absdiff"] = (sum(abs(float(ev) - x) for x in av) / len(av)) if av and ev is not None else None
            elif f is not None:
                cnt = Counter(f.get(a) for a in alters if f.get(a) is not None)
                known = sum(cnt.values())
                for v in values:
                    row[f"n:{v}"] = cnt.get(v, 0)
                for v in values:
                    row[f"p:{v}"] = cnt.get(v, 0) / known if known else None
                blau = 1 - sum((c / known) ** 2 for c in cnt.values()) if known else None
                row["heterogeneity"] = blau
                row["iqv"] = blau / (1 - 1 / len(values)) if blau is not None and len(values) > 1 else None
                row["diversity"] = abs(sum(c / known * math.log(c / known) for c in cnt.values())) if known else None   # abs: no -0.0
                same = cnt.get(f.get(ego), 0)
                row["same"] = same / known if known else None
                row["ei"] = (known - 2 * same) / known if known else None
            rows.append(row)
        if write:
            prefix = str(getattr(name, "name", name))
            for col in rows[0] if rows else []:
                if col == "node" or ":" in col:
                    continue
                typ = INT if col in ("size", "ties", "pairs", "broker") else DOUBLE
                fw = gr.addNodeField(f"{prefix}_{col}", typ, 0 if typ == INT else 0.0)
                for r in rows:
                    fw.set(r["node"], r[col])
            note(f"stored {prefix}_size, {prefix}_density, ... for {len(rows)} egos")
        return table(rows)
