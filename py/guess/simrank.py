"""Similarity and ranking by recursive definitions.

    simRank(node)       how alike every node is to node: alike nodes have alike neighbours
    simRank()           the most alike pairs in the network
    biRank(kind)        rank both sides of a two-mode network together

SimRank is from Jeh and Widom, "SimRank: a measure of structural-context
similarity" (KDD 2002); BiRank from He, Gao, Kan and Wang, "BiRank: towards
ranking on bipartite graphs" (IEEE TKDE 2017).
"""
import numpy as np

from .model import DOUBLE, GuessError, Node, elements_of

MAX_SIMRANK = 5000          # n x n similarities: 5000 nodes is 200 MB per matrix


def simrank_matrix(gr, decay=0.8, iterations=10):
    """(nodes, S): SimRank of every pair. Directed edges give in-neighbours,
    undirected edges count both ways; self-loops are ignored."""
    nodes = gr._nodes_list()
    n = len(nodes)
    if n > MAX_SIMRANK:
        raise GuessError(f"simRank keeps an n x n table, so it stops at {MAX_SIMRANK} nodes (this graph has {n}); "
                         "try it on a subgraph")
    if not 0 < float(decay) < 1:
        raise GuessError("decay should be between 0 and 1 (e.g. 0.8)")
    idx = {x: i for i, x in enumerate(nodes)}
    A = np.zeros((n, n))                  # A[i, j] = 1: i is an in-neighbour of j
    for e in gr._edges_list():
        if e._n1 is e._n2:
            continue
        a, b = idx[e._n1], idx[e._n2]
        A[a, b] = 1.0
        if not e._directed:
            A[b, a] = 1.0
    indeg = A.sum(0)
    W = A / np.where(indeg > 0, indeg, 1.0)          # columns sum to 1 (or 0: no in-neighbours)
    S = np.eye(n)
    for _ in range(int(iterations)):
        S = float(decay) * (W.T @ S @ W)
        np.fill_diagonal(S, 1.0)
    return nodes, S


def birank_scores(M, alpha=0.85, beta=0.85, u0=None, p0=None, tol=1e-12, most=10000):
    """BiRank of rows u and columns p of the biadjacency matrix M:
    u = alpha S p + (1 - alpha) u0,  p = beta S'u + (1 - beta) p0,  S = Du^-1/2 M Dp^-1/2.
    u0, p0 default to uniform (each summing to 1)."""
    r, c = M.shape
    du, dp = M.sum(1), M.sum(0)
    S = M * np.where(du > 0, du, np.inf)[:, None] ** -0.5 * np.where(dp > 0, dp, np.inf)[None, :] ** -0.5
    u0 = np.full(r, 1.0 / r) if u0 is None else u0
    p0 = np.full(c, 1.0 / c) if p0 is None else p0
    u, p = u0.copy(), p0.copy()
    for _ in range(most):
        p_new = beta * (S.T @ u) + (1 - beta) * p0
        u_new = alpha * (S @ p_new) + (1 - alpha) * u0
        done = max(np.abs(u_new - u).max(), np.abs(p_new - p).max()) < tol
        u, p = u_new, p_new
        if done:
            break
    return u, p


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def simRank(node=None, count=10, decay=0.8, iterations=10, name="simrank"):
        """Scores how alike nodes are by SimRank (Jeh and Widom 2002): two nodes
        are alike when their neighbours are alike, so two papers cited by
        similar papers match even if no paper cites both. A node is 1 alike with
        itself. Directed edges use in-neighbours (who points at the node, e.g.
        who cites a paper); undirected edges use all neighbours. Up to 5000
        nodes (it keeps every pair's score).

        Arguments:
            node        the node to compare every other node with; stores each
                        node's score against it (0 for the node itself) and
                        returns the most alike nodes. Default: return the most
                        alike pairs instead
            count       how many rows the table shows (default 10)
            decay       how much each step away multiplies the score by (default
                        0.8)
            iterations  how many times to repeat the update (default 10: the
                        scores are then within decay^11, about 0.09 at 0.8, of
                        their limit, and the order settles sooner)
            name        node field for the scores, when node is given (default
                        "simrank")"""
        gr = g()
        if node is not None and not isinstance(node, Node):
            node = gr.getNodeByName(str(node))
            if node is None:
                raise GuessError("simRank's node should be a node, e.g. simRank(v1)")
        nodes, S = simrank_matrix(gr, decay, iterations)
        k = int(count)
        if node is None:
            n = len(nodes)
            i, j = np.triu_indices(n, 1)
            v = S[i, j]
            top = np.argsort(-v, kind="stable")[:k]
            return table([{"node1": nodes[i[t]], "node2": nodes[j[t]], "simrank": round(float(v[t]), 4)}
                          for t in top if v[t] > 0])
        me = nodes.index(node)
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for j, x in enumerate(nodes):
            f.set(x, 0.0 if j == me else float(S[me, j]))
        order = [j for j in np.argsort(-S[me], kind="stable") if j != me and S[me, j] > 0][:k]
        return table([{"node": nodes[j], f.name: round(float(S[me, j]), 4)} for j in order])

    @cmd
    def biRank(field, alpha=0.85, beta=0.85, weight=None, query=None, count=5, name="birank"):
        """Ranks both sides of a two-mode network together (BiRank, He et al.
        2017): a woman ranks high when she goes to high-ranked events, and an
        event when high-ranked women go. Each tie's push is divided by the
        square root of both ends' degrees, so a busy node can't win on activity
        alone. Returns a table of the top nodes of each kind.

        Arguments:
            field   the node field that says which kind each node is
            alpha   how much the first kind's scores (the field's first value)
                    come from their ties rather than from the prior, 0 to below 1
                    (default 0.85)
            beta    the same for the other kind (default 0.85)
            weight  an edge field to use as tie strength (default: every tie
                    counts 1)
            query   a node or set of nodes to personalise the ranking to: each
                    side's query nodes share its prior, and a side with none in
                    the query gets none (default: a uniform prior)
            count   how many top nodes of each kind the table shows (default 5)
            name    node field for the scores; with the uniform prior the scores
                    of each kind sum to about 1 (default "birank")"""
        from .twomode import two_mode
        gr = g()
        R, C, M, f, _side = two_mode(gr, field, weight=weight, cmd="biRank")
        if not (0 <= float(alpha) < 1 and 0 <= float(beta) < 1):
            raise GuessError("alpha and beta should be at least 0 and below 1 (e.g. 0.85)")
        if not M.any():
            raise GuessError("biRank needs ties between the two kinds")
        u0 = p0 = None
        if query is not None:
            q = {x for x in elements_of(query) if isinstance(x, Node)}
            if not q:
                raise GuessError("query should be a node or a set of nodes")
            u0 = np.array([float(x in q) for x in R])
            p0 = np.array([float(x in q) for x in C])
            u0, p0 = u0 / max(u0.sum(), 1.0), p0 / max(p0.sum(), 1.0)
        u, p = birank_scores(M, float(alpha), float(beta), u0, p0)
        fb = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for x in gr._nodes_list():
            fb.set(x, None)
        rows = []
        for side, v in ((R, u), (C, p)):
            for x, s in zip(side, v):
                fb.set(x, float(s))
            for t in np.argsort(-v, kind="stable")[:int(count)]:
                rows.append({f.name: f.get(side[t]), "node": side[t], fb.name: round(float(v[t]), 4)})
        return table(rows)
