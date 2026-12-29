"""Signed networks beyond the triad census (signnet's measures), written from the
papers and the package's documentation: balance by triangles, closed walks
(Estrada & Benzi 2014) and the frustration index (Aref & Wilson 2018); signed
degree; eigenvector centrality with negative ties (Bonacich & Lloyd 2004); the
PN index (Everett & Borgatti 2014); the generalized signed blockmodel (Doreian &
Mrvar 2009); and random islands joined by negative ties.
"""
import math

import numpy as np

from .model import INT, GuessError, note, scatter_position
from .snapmisc import sign_of, triad_census

MODES = ["all", "in", "out"]


def pair_signs(gr, field):
    """(nodes, i, j, s): each linked pair once, direction ignored; a pair with both a
    positive and a negative tie counts as negative (as signedTriads)."""
    if field not in gr.edge_schema:
        raise GuessError(f"there's no edge field {field!r}; signs go in an edge field of +1/-1 or \"+\"/\"-\"")
    nodes = gr._nodes_list()
    idx = {v: k for k, v in enumerate(nodes)}
    sg = {}
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a == b:
            continue
        key = (min(a, b), max(a, b))
        s = sign_of(e, field)
        sg[key] = min(sg.get(key, s), s)
    i, j = (np.array(x, int) for x in zip(*sg)) if sg else (np.zeros(0, int), np.zeros(0, int))
    return nodes, i, j, np.array(list(sg.values()), int)


def signed_matrix(n, i, j, s):
    A = np.zeros((n, n))
    A[i, j] = A[j, i] = s
    return A


# shortcut: pure-Python rounds cost O(rounds x ties); move to the C kernel if 10^5-tie signed graphs need it
def frustration(n, i, j, s, rounds, rng):
    """The fewest ties whose removal leaves two camps (positive inside, negative
    between), searched for: single-node moves while they help, from fresh starts
    alternating with perturbed copies of the best split (a fifth of the nodes flipped)."""
    ties = list(zip(i.tolist(), j.tolist(), s.tolist()))
    nb = [[] for _ in range(n)]
    for a, b, x in ties:
        nb[a].append((b, x))
        nb[b].append((a, x))

    def descend(c):
        h = [sum(x * c[b] for b, x in nb[a]) for a in range(n)]    # c[a] * h[a] < 0: moving a helps
        moved = True
        while moved:
            moved = False
            for a in range(n):
                if c[a] * h[a] < 0:
                    c[a] = -c[a]
                    for b, x in nb[a]:
                        h[b] += 2 * x * c[a]
                    moved = True
        return sum(1 for a, b, x in ties if c[a] * c[b] * x < 0)

    best = [1] * n
    best_f = descend(best)
    flip = max(1, n // 5)
    for r in range(rounds):
        c = list(best) if r % 2 else [int(v) for v in rng.choice([-1, 1], n)]    # alternate perturbations with fresh starts
        if r % 2:
            for a in rng.choice(n, flip, replace=False).tolist():
                c[a] = -c[a]
        f = descend(c)
        if f < best_f:
            best, best_f = c, f
    return best_f


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def fname(f):
        return str(getattr(f, "name", f))

    def dense(n, what):
        if n > 5000:
            raise GuessError(f"{what} handles up to 5000 nodes (this graph has {n})")

    @cmd
    def balanceScore(method="triangles", sign="sign", rounds=1000, seed=0):
        """How balanced a signed network is, from 0 to 1 (1: perfectly
        balanced), as signnet's balance_score. Direction is ignored.
          triangles    the share of triangles with an even number of
                       negative ties (+++ and +--)
          walk         sum exp(eigenvalues of the signed adjacency matrix) /
                       the same for the unsigned one: closed walks of every
                       length, balanced ones counting +1 and unbalanced ones -1,
                       shorter walks weighing more (Estrada & Benzi 2014)
          frustration  1 - 2 L / m, where L, the frustration index, is the
                       fewest ties whose removal leaves two camps with
                       positive ties inside and negative ties between (Aref &
                       Wilson 2018), and m the number of linked pairs
        The frustration index is NP-hard: GUESS searches for it (local moves
        from many starts), so it is an upper bound, as signnet's; the count is
        printed. signedTriads() lists the triangles; structuralBalance() the
        camps of a spanning tree.

        Arguments:
            method  "triangles", "walk" or "frustration"
            sign    the edge field of signs: +1/-1, or "+"/"-"
            rounds  for frustration: how many starts and perturbations to try
            seed    random seed for frustration's search

        Example: balanceScore("walk")"""
        gr = g()
        method = str(method)
        field = fname(sign)
        if method == "triangles":
            tri, _p, _sg = triad_census(gr, field)
            n = sum(len(v) for v in tri.values())
            if not n:
                raise GuessError("the network has no triangles")
            return (len(tri["+++"]) + len(tri["+--"])) / n
        nodes, i, j, s = pair_signs(gr, field)
        if not len(s):
            raise GuessError("the network has no ties")
        if method == "walk":
            dense(len(nodes), "balanceScore(\"walk\")")
            lam = np.linalg.eigvalsh(signed_matrix(len(nodes), i, j, s))
            mu = np.linalg.eigvalsh(signed_matrix(len(nodes), i, j, np.abs(s)))
            top = max(lam.max(), mu.max())               # scale both sums alike: no overflow
            return float(np.exp(lam - top).sum() / np.exp(mu - top).sum())
        if method == "frustration":
            L = frustration(len(nodes), i, j, s, int(rounds), np.random.default_rng(seed))
            print(f"frustration index {L} of {len(s)} linked pairs (an upper bound: a search, not a proof)")
            return 1 - 2 * L / len(s)
        raise GuessError('method should be "triangles", "walk" or "frustration"')

    @cmd
    def signedDegree(sign="sign", mode="all", write=False, name="signed"):
        """Each node's positive and negative ties, as signnet's degree_signed:
        pos, neg, ratio (pos / (pos + neg)) and net (pos - neg). Returns a
        table, a row per node.

        Arguments:
            sign   the edge field of signs: +1/-1, or "+"/"-"
            mode   "all" (every tie), "out" (ties a node sends) or "in" (ties
                   it receives); undirected ties count for both
            write  true also stores the columns as node fields
            name   prefix for those fields: name + "_pos", ...

        Example: signedDegree(write=true)"""
        gr = g()
        field = fname(sign)
        if field not in gr.edge_schema:
            raise GuessError(f"there's no edge field {field!r}")
        if mode not in MODES:
            raise GuessError('mode should be "all", "in" or "out"')
        nodes = gr._nodes_list()
        pos, neg = {v: 0 for v in nodes}, {v: 0 for v in nodes}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            c = pos if sign_of(e, field) > 0 else neg
            for v, other in ((e._n1, "in"), (e._n2, "out")):     # e._n1 sends, so it doesn't count for "in"
                if mode != other or not e._directed:
                    c[v] += 1
        rows = [{"node": v, "pos": pos[v], "neg": neg[v],
                 "ratio": pos[v] / (pos[v] + neg[v]) if pos[v] + neg[v] else None,
                 "net": pos[v] - neg[v]} for v in nodes]
        if write:
            for col in ("pos", "neg", "ratio", "net"):
                session.ns["setField"]({r["node"]: r[col] for r in rows if r[col] is not None}, f"{fname(name)}_{col}")
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def signedEigenvector(sign="sign", name="signed_eigenvector"):
        """Eigenvector centrality with negative ties (Bonacich & Lloyd 2004;
        signnet's eigen_centrality_signed): the eigenvector of the signed
        adjacency matrix for its eigenvalue largest in size, scaled so the
        largest score in size is 1 or -1. Nodes on the negative side are
        disliked by those the positive side holds central. An eigenvector's
        sign is arbitrary: GUESS turns it so the scores sum to zero or more.
        If two eigenvalues tie in size there is no dominant one and it stops.
        Direction is ignored. Returns the field.

        Arguments:
            sign  the edge field of signs: +1/-1, or "+"/"-"
            name  the node field to store the scores in

        Example: signedEigenvector() >> color"""
        nodes, i, j, s = pair_signs(g(), fname(sign))
        dense(len(nodes), "signedEigenvector")
        lam, vec = np.linalg.eigh(signed_matrix(len(nodes), i, j, s))
        order = np.argsort(-np.abs(lam))
        if len(lam) > 1 and abs(abs(lam[order[0]]) - abs(lam[order[1]])) < 1e-8 * max(1.0, abs(lam[order[0]])):
            raise GuessError("no dominant eigenvalue: two eigenvalues are equally large, so the scores are not unique")
        x = vec[:, order[0]]
        x = x / np.abs(x).max()
        if x.sum() < 0:
            x = -x
        return session.ns["setField"]({v: float(x[k]) for k, v in enumerate(nodes)}, fname(name))

    @cmd
    def pnIndex(sign="sign", mode="all", name="pn"):
        """The PN index (Everett & Borgatti 2014; signnet's pn_index): a
        centrality for signed networks where positive ties add and negative
        ones subtract twice as much, over walks of every length damped by
        1 / (2n - 2): PN = (I - A / (2n - 2))^-1 1 with A = P - 2N. Scores
        above 1 are net positive. Returns the field.

        Arguments:
            sign  the edge field of signs: +1/-1, or "+"/"-"
            mode  for directed graphs: "out" (ties a node sends), "in" (ties
                  it receives) or "all" (direction ignored)
            name  the node field to store the scores in

        Example: pnIndex() >> size"""
        gr = g()
        field = fname(sign)
        if field not in gr.edge_schema:
            raise GuessError(f"there's no edge field {field!r}")
        if mode not in MODES:
            raise GuessError('mode should be "all", "in" or "out"')
        nodes = gr._nodes_list()
        n = len(nodes)
        dense(n, "pnIndex")
        if n < 2:
            raise GuessError("pnIndex needs two nodes or more")
        idx = {v: k for k, v in enumerate(nodes)}
        P, N = np.zeros((n, n)), np.zeros((n, n))
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a == b:
                continue
            M = P if sign_of(e, field) > 0 else N
            M[a, b] = 1
            if not e._directed or mode == "all":
                M[b, a] = 1
        A = P - 2 * N
        if mode == "in":
            A = A.T
        x = np.linalg.solve(np.eye(n) - A / (2 * n - 2), np.ones(n))
        return session.ns["setField"]({v: float(x[k]) for k, v in enumerate(nodes)}, fname(name))

    @cmd
    def signedBlockmodel(blocks, sign="sign", alpha=0.5, restarts=100, seed=0, name="signed_block"):
        """Fits a signed network to a pattern of positive and negative blocks
        (the generalized blockmodel of Doreian & Mrvar 2009; signnet's
        signed_blockmodel_general): blocks[a][b] = 1 says ties between groups
        a and b should be positive, -1 negative. It minimizes alpha x
        (negative ties in positive blocks) + (1 - alpha) x (positive ties in
        negative blocks) by moving nodes between groups from several random
        starts and from shaken copies of the best split. Each linked pair counts once (signnet counts both directions
        of an undirected tie, so its criterion is twice GUESS's error).
        signedClusters(count) is the case of positive groups that are all
        hostile to each other. Stores each node's group (its row of blocks,
        from 0) and returns the groups; the error is printed and kept as
        .error. Direction is ignored.

        Arguments:
            blocks    a square, symmetric list of lists of 1 and -1
            sign      the edge field of signs: +1/-1, or "+"/"-"
            alpha     0..1: the weight of negative ties in positive blocks
                      against positive ties in negative blocks
            restarts  how many starts to try
            seed      random seed, for repeatable results
            name      the node field for each node's group

        Example: signedBlockmodel([[1, -1, -1], [-1, 1, 1], [-1, 1, -1]])"""
        from .model import GSet
        from .moreclusters import _result
        try:
            B = np.array([[float(x) for x in row] for row in blocks])
        except (TypeError, ValueError):
            raise GuessError("blocks should be a list of lists of 1 and -1") from None
        k = len(B)
        a = float(alpha)
        if B.shape != (k, k) or k < 1 or not np.isin(B, (1, -1)).all() or (B != B.T).any():
            raise GuessError("blocks should be square and symmetric, holding only 1 and -1")
        if not 0 <= a <= 1:
            raise GuessError("alpha should be between 0 and 1")
        nodes, i, j, s = pair_signs(g(), fname(sign))
        n = len(nodes)
        dense(n, "signedBlockmodel")
        Pm, Nm = signed_matrix(n, i, j, s > 0), signed_matrix(n, i, j, s < 0)
        cost_n, cost_p = a * (B > 0).T, (1 - a) * (B < 0).T         # per tie into group d, for a node in group c
        rng = np.random.default_rng(seed)
        best, best_err = None, math.inf
        for r in range(max(1, int(restarts))):
            lab = rng.integers(k, size=n)
            if r % 2 and best is not None:                     # alternate fresh starts with shaking the best
                lab = np.where(rng.random(n) < 0.1, lab, best)
            H = np.eye(k)[lab]
            SP, SN = Pm @ H, Nm @ H
            improved = True
            while improved:
                improved = False
                for v in rng.permutation(n):
                    cost = SN[v] @ cost_n + SP[v] @ cost_p          # node v's error in each group
                    c, t = lab[v], int(np.argmin(cost))
                    if cost[t] < cost[c] - 1e-12:
                        SP[:, c] -= Pm[:, v]
                        SN[:, c] -= Nm[:, v]
                        SP[:, t] += Pm[:, v]
                        SN[:, t] += Nm[:, v]
                        lab[v] = t
                        improved = True
            err = sum(float(SN[v] @ cost_n[:, lab[v]] + SP[v] @ cost_p[:, lab[v]]) for v in range(n)) / 2
            if err < best_err - 1e-12:
                best, best_err = lab.copy(), err
        f = g().addNodeField(fname(name), INT, 0)
        f.categorical = True
        for v, c in zip(nodes, best.tolist()):
            f.set(v, c)
        out = _result([GSet([nodes[v] for v in np.flatnonzero(best == c)], f"block {c}") for c in range(k)], "block")
        object.__setattr__(out, "error", best_err)
        print(f"{k} blocks ({fname(name)}); error {best_err:g} "
              f"(alpha {a:g}: negative ties in positive blocks + positive ties in negative blocks)")
        return out

    @cmd
    def makeSignedIslands(islands, size, p, between, seed=0):
        """Replace the graph with random islands joined by negative ties
        (signnet's sample_islands_signed): each island is a random graph whose
        pairs are tied (positively) with probability p, and each two islands
        are joined by `between` negative ties between random pairs. The edge
        field sign holds +1/-1, the node field island each node's island.

        Arguments:
            islands  how many islands
            size     nodes per island
            p        the chance of a (positive) tie inside an island
            between  negative ties between each two islands
            seed     random seed (the same seed gives the same graph)

        Example: makeSignedIslands(2, 10, 0.8, 5)"""
        k, m, p, nb = int(islands), int(size), float(p), int(between)
        if k < 1 or m < 1 or not 0 <= p <= 1 or nb < 0 or nb > m * m:
            raise GuessError("islands and size are 1 or more, p between 0 and 1, between from 0 to size^2")
        rng = np.random.default_rng(seed)
        gr = g()
        gr.clear()
        gr.addNodeField("island", INT, 0)
        gr.addEdgeField("sign", INT, 1)
        nodes = []
        for c in range(k):
            for _ in range(m):
                v = gr.addNode(f"nd{len(nodes)}")
                v.label, v.island = v._name, c
                v.x, v.y = scatter_position(v._name)
                nodes.append(v)
        for c in range(k):
            for a in range(m):
                for b in np.flatnonzero(rng.random(m - a - 1) < p).tolist():
                    gr.addEdge(nodes[c * m + a], nodes[c * m + a + 1 + b], False, sign=1)
        for c in range(k):
            for d in range(c + 1, k):
                for x in rng.choice(m * m, nb, replace=False).tolist():
                    gr.addEdge(nodes[c * m + x // m], nodes[d * m + x % m], False, sign=-1)
        session.scene()
        note(f"generated makeSignedIslands: {len(gr._nodes)} nodes, {len(gr._edges)} edges")
