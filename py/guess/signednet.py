"""Signed networks beyond the triad census (signnet's measures), written from the
papers and the package's documentation: balance by triangles, closed walks
(Estrada & Benzi 2014) and the frustration index (Aref & Wilson 2018); signed
degree; eigenvector centrality with negative ties (Bonacich & Lloyd 2004); the
PN index (Everett & Borgatti 2014); the generalized signed blockmodel (Doreian &
Mrvar 2009); random islands joined by negative ties; the signed clustering
coefficient (Kunegis et al. 2009, per node as Costantini & Perugini 2014); status
consistency and sign prediction (Leskovec, Huttenlocher & Kleinberg 2010);
correlation clustering (pivot, Ailon, Charikar & Newman 2008) and SPONGE
(Cucuringu et al. 2019).
"""
import math

import numpy as np

from .model import INT, GuessError, note, scatter_position
from .snapmisc import sign_of

MODES = ["all", "in", "out"]


def pair_signs(gr, field, unsigned_ok=False):
    """(nodes, i, j, s): each linked pair once, direction ignored; a pair with both a
    positive and a negative tie counts as negative (as signedTriads). unsigned_ok
    skips ties with no sign (0 or empty: unknown, as predictSigns reads them)."""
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
        try:
            s = sign_of(e, field)
        except GuessError:
            if unsigned_ok:
                continue
            raise
        sg[key] = min(sg.get(key, s), s)
    i, j = (np.array(x, int) for x in zip(*sg)) if sg else (np.zeros(0, int), np.zeros(0, int))
    return nodes, i, j, np.array(list(sg.values()), int)


class Score(float):
    """A number that carries more results as attributes (.index, .z, ...)."""


def triangles(n, i, j, s):
    """Each triangle once, as (a, b, c, product of its three signs)."""
    nb = [dict() for _ in range(n)]
    for a, b, x in zip(i.tolist(), j.tolist(), s.tolist()):
        nb[a][b] = nb[b][a] = x
    for a in range(n):
        for b in nb[a]:
            if b > a:
                for c in nb[a].keys() & nb[b].keys():
                    if c > b:
                        yield a, b, c, nb[a][b] * nb[b][c] * nb[a][c]


def null_signs(i, j, s, how, rng, trials):
    """trials random copies for balanceScore's null: "shuffle" permutes the signs
    over the same pairs; "rewire" swaps ties within each sign (degree-preserving),
    never onto a linked pair, so each node keeps its positive and negative degrees.
    Rewired copies form one chain: 10 swaps per tie to mix, then 1 per tie
    between copies (consecutive copies are slightly correlated; 10x faster)."""
    if how == "shuffle":
        for _ in range(trials):
            yield i, j, rng.permutation(s)
        return
    pairs = list(zip(i.tolist(), j.tolist()))
    layers = {sg: [p for p, x in zip(pairs, s.tolist()) if x == sg] for sg in (1, -1)}
    taken = set(pairs)
    for t in range(trials):
        for E in layers.values():
            _swaps(E, taken, rng, 10 if t == 0 else 1)
        out = [(a, b, sg) for sg, E in layers.items() for a, b in E]
        yield tuple(np.array(x, int) for x in zip(*out))


def _swaps(E, taken, rng, per):
    """About per x len(E) degree-preserving swaps in place on tie list E, never
    onto a pair in taken (kept up to date)."""
    m = len(E)
    if m < 2:
        return
    k = per * m
    for x, y, flip in zip(rng.integers(m, size=k).tolist(), rng.integers(m, size=k).tolist(), (rng.random(k) < 0.5).tolist()):
        (a, b), (c, d) = E[x], E[y]
        if flip:
            c, d = d, c
        if len({a, b, c, d}) < 4:
            continue
        p, q = (min(a, d), max(a, d)), (min(c, b), max(c, b))
        if p in taken or q in taken:
            continue
        taken -= {E[x], E[y]}
        taken |= {p, q}
        E[x], E[y] = p, q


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
    def balanceScore(method="triangles", sign="sign", rounds=1000, seed=0, trials=0, null="shuffle"):
        """How balanced a signed network is, from 0 to 1 (1: perfectly
        balanced), as signnet's balance_score. Direction is ignored.
          triangles    the share s of triangles with an even number of
                       negative ties (+++ and +--); .index holds 2s - 1,
                       tr(A^3) / tr(|A|^3), which runs from -1 to 1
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
        printed. With trials, the score is compared with random copies of the
        network: null="shuffle" shuffles the signs over the same ties,
        "rewire" rewires the positive and the negative ties separately,
        keeping each node's positive and negative degree. The copies' mean
        and sd, z and the share p of copies at least as balanced (counting
        the network itself) are printed and kept as .null (the scores), .z
        and .p. signedTriads() lists the triangles; structuralBalance() the
        camps of a spanning tree.

        Arguments:
            method  "triangles", "walk" or "frustration"
            sign    the edge field of signs: +1/-1, or "+"/"-"
            rounds  for frustration: how many starts and perturbations to try
            seed    random seed for frustration's search and the null copies
            trials  how many random copies to compare with (0: none)
            null    "shuffle" (signs permuted over the same ties) or "rewire"
                    (ties swapped within each sign, keeping each node's
                    positive and negative degree; one chain, 1 swap per tie
                    between copies after 10 to start)

        Example: balanceScore(trials=100, null="rewire")"""
        method, how = str(method), str(null)
        if method not in ("triangles", "walk", "frustration"):
            raise GuessError('method should be "triangles", "walk" or "frustration"')
        if how not in ("shuffle", "rewire"):
            raise GuessError('null should be "shuffle" or "rewire"')
        nodes, i, j, s = pair_signs(g(), fname(sign))
        n = len(nodes)
        if not len(s):
            raise GuessError("the network has no ties")
        if method == "walk":
            dense(n, "balanceScore(\"walk\")")
        rng = np.random.default_rng(seed)

        def score(i, j, s, say):
            if method == "triangles":
                tri = [x for *_abc, x in triangles(n, i, j, s)]
                if not tri:
                    if not say:
                        return math.nan                  # a copy without triangles: left out
                    raise GuessError("the network has no triangles")
                share = sum(x > 0 for x in tri) / len(tri)
                if say:
                    print(f"{sum(x > 0 for x in tri)} of {len(tri)} triangles balanced; index 2s - 1 = {2 * share - 1:.4g}")
                return share
            if method == "walk":
                lam = np.linalg.eigvalsh(signed_matrix(n, i, j, s))
                mu = np.linalg.eigvalsh(signed_matrix(n, i, j, np.abs(s)))
                top = max(lam.max(), mu.max())               # scale both sums alike: no overflow
                return float(np.exp(lam - top).sum() / np.exp(mu - top).sum())
            L = frustration(n, i, j, s, int(rounds), rng)
            if say:
                print(f"frustration index {L} of {len(s)} linked pairs (an upper bound: a search, not a proof)")
            return 1 - 2 * L / len(s)

        out = Score(score(i, j, s, True))
        if method == "triangles":
            out.index = 2 * out - 1
        if int(trials) > 0:
            sims = np.array([score(*c, False) for c in null_signs(i, j, s, how, rng, int(trials))])
            sims = sims[~np.isnan(sims)]
            mu, sd = float(sims.mean()), float(sims.std(ddof=1)) if len(sims) > 1 else 0.0
            sd = sd if sd > 1e-9 * max(1.0, abs(mu)) else 0.0     # identical copies: rounding, not spread
            out.null, out.z = sims.tolist(), (out - mu) / sd if sd > 0 else None
            out.p = (1 + int((sims >= out - 1e-12).sum())) / (len(sims) + 1)
            print(f"{how} null, {len(sims)} copies: mean {mu:.4g}, sd {sd:.4g}, "
                  f"z {'—' if out.z is None else format(out.z, '.3g')}, p {out.p:.3g}")
        return out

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

    @cmd
    def signedClustering(sign="sign", name="signed_clustering"):
        """The signed clustering coefficient of each node (Kunegis et al.
        2009; per node as Costantini & Perugini 2014): over every pair of
        its neighbors, +1 if the pair is linked and the triangle balanced
        (an even number of negative ties), -1 if linked and unbalanced, 0 if
        not linked, divided by the number of pairs. It runs from -1 to 1;
        its size is the ordinary clustering coefficient. Nodes with fewer
        than two neighbors get none. Direction is ignored. Returns the
        field.

        Arguments:
            sign  the edge field of signs: +1/-1, or "+"/"-"
            name  the node field to store the scores in

        Example: signedClustering() >> color"""
        nodes, i, j, s = pair_signs(g(), fname(sign))
        n = len(nodes)
        tot = np.zeros(n)
        for a, b, c, x in triangles(n, i, j, s):
            tot[[a, b, c]] += x
        k = np.bincount(np.concatenate([i, j]), minlength=n)
        return session.ns["setField"]({v: float(2 * tot[q] / (k[q] * (k[q] - 1)))
                                       for q, v in enumerate(nodes) if k[q] > 1}, fname(name))

    @cmd
    def statusConsistency(sign="sign", method="degree", name="status"):
        """How well a directed signed network fits status theory (Leskovec,
        Huttenlocher & Kleinberg 2010): A -> B positive says B is above A,
        negative that B is below. Each negative tie is reversed, so every
        tie points up; each node gets a status score, and the share of ties
        that point from lower to higher score is returned (1: a perfect
        ranking; ties between equal scores count half).
          degree    status = ties in - ties out, after reversing
          pagerank  status = PageRank (damping 0.85) of the reversed network
        signedTriads(test="status") tests the theory triangle by triangle.

        Arguments:
            sign    the edge field of signs: +1/-1, or "+"/"-"
            method  "degree" or "pagerank": how each node's status is scored
            name    the node field to store the scores in

        Example: statusConsistency(method="pagerank")"""
        gr = g()
        field = fname(sign)
        if field not in gr.edge_schema:
            raise GuessError(f"there's no edge field {field!r}")
        if method not in ("degree", "pagerank"):
            raise GuessError('method should be "degree" or "pagerank"')
        es = [e for e in gr._edges_list() if e._n1 is not e._n2]
        if not es or not all(e._directed for e in es):
            raise GuessError("statusConsistency needs directed ties: status has a direction")
        nodes = gr._nodes_list()
        idx = {v: k for k, v in enumerate(nodes)}
        up = sorted({(idx[e._n1], idx[e._n2]) if sign_of(e, field) > 0 else (idx[e._n2], idx[e._n1]) for e in es})
        if method == "degree":
            a, b = np.array(up).T
            x = np.bincount(b, minlength=len(nodes)) - np.bincount(a, minlength=len(nodes))
        else:
            # PageRank (damping 0.85) by power iteration, as analysis._pagerank; igraph is optional
            n, (src, dst) = len(nodes), np.array(up).T
            out = np.bincount(src, minlength=n).astype(float)
            x = np.full(n, 1.0 / n)
            for _ in range(1000):
                y = 0.85 * np.bincount(dst, x[src] / out[src], n) + (0.85 * x[out == 0].sum() + 0.15) / n
                done = np.abs(y - x).sum() < n * 1e-12
                x = y
                if done:
                    break
        out = Score(sum(1.0 if x[a] < x[b] else 0.5 if x[a] == x[b] else 0.0 for a, b in up) / len(up))
        out.field = session.ns["setField"]({v: float(x[k]) for k, v in enumerate(nodes)}, fname(name))
        print(f"{out:.3f} of {len(up)} ties point up the {method} ranking ({fname(name)})")
        return out

    @cmd
    def predictSigns(sign="sign", folds=10, seed=0, name="sign_prob"):
        """Predict the sign of each tie from the ties around it (Leskovec,
        Huttenlocher & Kleinberg 2010): a logistic regression on how the
        two ends link to each common neighbor (directed: 16 kinds, by the
        direction and sign of both ties; undirected: ++, +- and --) and on
        their positive and negative degrees, leaving the tie itself out.
        Ties whose sign is empty or 0 are predicted from a fit to the rest;
        the others are scored by cross-validation (each fold fitted without
        it), so their held-out accuracy and AUC are printed against always
        guessing the commoner sign. The edge field `name` gets each tie's
        chance of being positive; returns the coefficients of the full fit
        (on features scaled to sd 1).

        Arguments:
            sign   the edge field of signs: +1/-1, or "+"/"-"
            folds  how many cross-validation folds
            seed   random seed for the folds
            name   the edge field for each tie's chance of being positive

        Example: predictSigns() >> color"""
        from .imputeties import _logit_fit
        from .outformats import Formatted, to_format
        gr = g()
        field = fname(sign)
        if field not in gr.edge_schema:
            raise GuessError(f"there's no edge field {field!r}")
        default = gr.edge_schema[field].default
        es = [e for e in gr._edges_list() if e._n1 is not e._n2]
        sg = [None if e._vals.get(field, default) in (None, 0, "") else sign_of(e, field) for e in es]
        directed = any(e._directed for e in es)
        ties = {}                                  # node -> {other: [(1 if it points out, sign)]}
        deg = {}                                   # (node, points out, sign) -> count
        for e, x in zip(es, sg):
            if x is None:
                continue
            a, b = e._n1, e._n2
            for u, w, d in ((a, b, 1), (b, a, 0 if directed else 1)):
                ties.setdefault(u, {}).setdefault(w, []).append((d, x))
                deg[u, d, x] = deg.get((u, d, x), 0) + 1
        if directed:
            cols = [f"{'u->w' if d1 else 'w->u'}{'+' if s1 > 0 else '-'} {'w->v' if d2 == 0 else 'v->w'}{'+' if s2 > 0 else '-'}"
                    for d1 in (1, 0) for s1 in (1, -1) for d2 in (0, 1) for s2 in (1, -1)]
            cols += ["u out+", "u out-", "v in+", "v in-"]
        else:
            cols = ["++", "+-", "--", "pos degree", "neg degree"]
        X = np.zeros((len(es), len(cols)))
        for r, (e, x) in enumerate(zip(es, sg)):
            u, v = e._n1, e._n2
            tu, tv = ties.get(u, {}), ties.get(v, {})
            for w in tu.keys() & tv.keys():
                if w is u or w is v:
                    continue
                for d1, s1 in tu[w]:
                    for d2, s2 in tv[w]:            # d2 = 1: v points out to w
                        if directed:
                            X[r, (1 - d1) * 8 + (s1 < 0) * 4 + d2 * 2 + (s2 < 0)] += 1
                        else:
                            X[r, (s1 < 0) + (s2 < 0)] += 1
            own = [0, 0] if x is None else [x > 0, x < 0]
            if directed:
                X[r, 16:] = [deg.get((u, 1, 1), 0) - own[0], deg.get((u, 1, -1), 0) - own[1],
                             deg.get((v, 0, 1), 0) - own[0], deg.get((v, 0, -1), 0) - own[1]]
            else:
                X[r, 3:] = [deg.get((u, 1, 1), 0) + deg.get((v, 1, 1), 0) - 2 * own[0],
                            deg.get((u, 1, -1), 0) + deg.get((v, 1, -1), 0) - 2 * own[1]]
        sd = X.std(0)
        X = np.column_stack([np.ones(len(es)), (X - X.mean(0)) / np.where(sd > 0, sd, 1)])
        known = np.array([x is not None for x in sg])
        y = np.array([x is not None and x > 0 for x in sg], float)
        if known.sum() < 2 or y[known].min() == y[known].max():
            raise GuessError("predictSigns needs ties of both signs")
        prob = lambda b, Z: 1 / (1 + np.exp(-np.clip(Z @ b, -30, 30)))
        b = _logit_fit(X[known], y[known])
        p = prob(b, X)
        kk = np.flatnonzero(known)
        nf = min(max(2, int(folds)), len(kk))
        fold = np.random.default_rng(seed).permutation(len(kk)) % nf
        for f in range(nf):
            tr, te = kk[fold != f], kk[fold == f]
            if y[tr].min() < y[tr].max():
                p[te] = prob(_logit_fit(X[tr], y[tr]), X[te])
        yk, pk = y[known], p[known]
        acc = float(((pk >= 0.5) == (yk > 0)).mean())
        ranks = np.argsort(np.argsort(pk)) + 1.0
        for v in np.unique(pk):                      # average ranks over ties
            ranks[pk == v] = ranks[pk == v].mean()
        npos = yk.sum()
        auc = float((ranks[yk > 0].sum() - npos * (npos + 1) / 2) / (npos * (len(yk) - npos)))
        base = max(yk.mean(), 1 - yk.mean())
        session.ns["setField"]({e: float(q) for e, q in zip(es, p)}, fname(name))
        print(f"{len(kk)} signed ties: held-out accuracy {acc:.3f}, AUC {auc:.3f} ({nf}-fold; the commoner sign "
              f"alone gets {base:.3f}); {len(es) - len(kk)} unsigned ties predicted; P(positive) in {fname(name)}")
        rows = [{"feature": c, "coefficient": float(x)} for c, x in zip(["intercept"] + cols, b)]
        out = Formatted(rows, to_format(session, "table"))
        out.accuracy, out.auc = acc, auc
        return out

    @cmd
    def correlationClusters(sign="sign", restarts=50, seed=0, name="cc_class"):
        """Correlation clustering: groups chosen for the fewest disagreements
        (negative ties inside a group plus positive ties between groups),
        with no count given: as many groups as fit. Each start is a pivot
        pass (Ailon, Charikar & Newman 2008: a random node and its positive
        neighbors form a group, and so on), followed by moving single nodes
        to the group, or a new one, that cuts their disagreements. Keeps
        the best start. signedClusters(count) fixes the count. Stores each
        node's group (0 = the biggest) and returns the groups; the
        disagreements are printed and kept as .error. Direction is ignored.

        Arguments:
            sign      the edge field of signs: +1/-1, or "+"/"-"
            restarts  how many starts to try
            seed      random seed, for repeatable results
            name      the node field for each node's group

        Example: correlationClusters() >> color"""
        from .model import GSet
        from .moreclusters import _result
        nodes, i, j, s = pair_signs(g(), fname(sign), unsigned_ok=True)
        n = len(nodes)
        if not n:
            raise GuessError("the graph has no nodes")
        nb = [dict() for _ in range(n)]
        for a, b, x in zip(i.tolist(), j.tolist(), s.tolist()):
            nb[a][b] = nb[b][a] = x
        pos = [sum(x > 0 for x in d.values()) for d in nb]
        rng = np.random.default_rng(seed)
        best, best_err = None, math.inf
        for _ in range(max(1, int(restarts))):
            lab, k = [-1] * n, 0
            for v in rng.permutation(n).tolist():
                if lab[v] < 0:
                    lab[v] = k
                    for w, x in nb[v].items():
                        if x > 0 and lab[w] < 0:
                            lab[w] = k
                    k += 1
            size = np.bincount(lab, minlength=n).tolist()
            moved = True
            while moved:
                moved = False
                for v in rng.permutation(n).tolist():
                    P, N = {}, {}
                    for w, x in nb[v].items():
                        D = P if x > 0 else N
                        D[lab[w]] = D.get(lab[w], 0) + 1
                    cost = lambda c: N.get(c, 0) + pos[v] - P.get(c, 0)     # v's disagreements in group c
                    c = lab[v]
                    t = min(set(P) | {c}, key=cost)
                    if pos[v] < cost(t):
                        t = size.index(0)                                 # alone in a new group
                    if cost(t) < cost(c):
                        size[c] -= 1
                        size[t] += 1
                        lab[v] = t
                        moved = True
            err = sum((x < 0) == (lab[a] == lab[b]) for a, b, x in zip(i.tolist(), j.tolist(), s.tolist()))
            if err < best_err:
                best, best_err = list(lab), err
        groups = sorted(({c for c in best}), key=lambda c: (-best.count(c), c))
        rank = {c: r for r, c in enumerate(groups)}
        f = g().addNodeField(fname(name), INT, 0)
        f.categorical = True
        for v, c in zip(nodes, best):
            f.set(v, rank[c])
        out = _result([GSet([v for v, c in zip(nodes, best) if c == gc], f"group {r}") for r, gc in enumerate(groups)], "group")
        object.__setattr__(out, "error", best_err)
        print(f"{len(groups)} groups ({fname(name)}); {best_err} disagreements of {len(s)} linked pairs")
        return out

    @cmd
    def spongeClusters(count=2, sign="sign", tau=1.0, seed=0, name="sponge_class"):
        """Spectral clustering of a signed network by SPONGE (Cucuringu et al.
        2019): groups with few positive ties leaving them and few negative
        ties inside, from the generalized eigenproblem (L+ + tau D-) x =
        lambda (L- + tau D+) x, where L+ and L- are the Laplacians of the
        positive and negative ties and D+ and D- their degrees. The k - 1
        eigenvectors of smallest lambda, each divided by its lambda (as the
        authors' SigNet), place the nodes; k-means groups them.
        Fast, but no search: signedClusters(count) minimizes the errors
        directly. Stores each node's group and returns the groups. Direction
        is ignored.

        Arguments:
            count  how many groups (k)
            sign   the edge field of signs: +1/-1, or "+"/"-"
            tau    regularization: how much the degrees count against the
                   Laplacians (the paper's tau+ = tau- = 1)
            seed   random seed for k-means
            name   the node field for each node's group

        Example: spongeClusters(3) >> color"""
        from .model import GSet
        from .moreclusters import _result
        from .roles import _kmeans
        k = int(count)
        nodes, i, j, s = pair_signs(g(), fname(sign), unsigned_ok=True)
        n = len(nodes)
        if not 2 <= k <= n:
            raise GuessError(f"count should be from 2 to the number of nodes ({n})")
        dense(n, "spongeClusters")
        Ap, An = signed_matrix(n, i, j, s > 0), signed_matrix(n, i, j, s < 0)
        Dp, Dn = np.diag(Ap.sum(1)), np.diag(An.sum(1))
        tau = float(tau)
        M = Dp - Ap + tau * Dn
        B = Dn - An + tau * Dp + 1e-9 * np.eye(n)        # a node with no ties would make B singular
        C = np.linalg.cholesky(B)
        Ci = np.linalg.inv(C)
        lam, Y = np.linalg.eigh(Ci @ M @ Ci.T)
        X = Ci.T @ Y[:, :k - 1] / np.maximum(lam[:k - 1], 1e-12)
        best, best_in = None, math.inf
        for r in range(10):                             # k-means from several seeds: keep the tightest
            lab = _kmeans(X, k, int(seed) + r)
            inertia = sum(((X[lab == c] - X[lab == c].mean(0)) ** 2).sum() for c in range(k) if (lab == c).any())
            if inertia < best_in:
                best, best_in = lab, inertia
        f = g().addNodeField(fname(name), INT, 0)
        f.categorical = True
        for v, c in zip(nodes, best.tolist()):
            f.set(v, c)
        print(f"{k} groups ({fname(name)})")
        return _result([GSet([nodes[v] for v in np.flatnonzero(best == c)], f"group {c}") for c in range(k)], "group")
