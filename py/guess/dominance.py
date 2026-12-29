"""Rankings every centrality index agrees on: neighbourhood inclusion.

    dominance()        which nodes dominate which; fields dominates, dominated_by
    rankIntervals()    the best, worst and expected rank each node can have
    rankProbabilities() the chance of each rank

u is dominated by v when every neighbour of u (other than v) is also a
neighbour of v: N(u) is a subset of N[v], v's neighbourhood including v.
Degree, closeness, betweenness, eigenvector, PageRank on undirected graphs and
many more never rank u above v then, so the relation is the part of a ranking
that doesn't depend on which index you pick. It is a partial order (with ties
for nodes whose neighbourhoods match); it is total exactly for threshold graphs.

Written from Schoch and Brandes, "Re-conceptualizing centrality in social
networks" (European Journal of Applied Mathematics 2016); Schoch, Valente and
Brandes, "Correlations among centrality indices and a class of uniquely ranked
graphs" (Social Networks 2017); Brandes, "Network positions" (Methodological
Innovations 2016). Expected ranks sample rankings with the adjacent-swap Markov
chain of Karzanov and Khachiyan (1991) / Bubley and Dyer (1999).
"""
import numpy as np

from .model import DOUBLE, INT, GuessError

EXACT = 16    # up to this many nodes expected ranks are counted exactly, not sampled


def inclusion(gr):
    """(nodes, D) with D[u, v] True when u is dominated by v (u != v): N(u) within N[v].
    Uses n x n matrices: fine for a few thousand nodes."""
    nodes = gr._nodes_list()
    if any(e._directed for e in gr._edges_list()):
        raise GuessError("dominance compares neighbourhoods of undirected graphs; this one has directed edges "
                         "(make an undirected copy first)")
    n = len(nodes)
    if n < 2:
        raise GuessError("dominance needs at least 2 nodes")
    idx = {x: i for i, x in enumerate(nodes)}
    A = np.zeros((n, n), np.float32)
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            A[a, b] = A[b, a] = 1
    outside = 1 - A - np.eye(n, dtype=np.float32)    # not in N[v]
    D = (A @ outside.T) == 0                         # |N(u) \ N[v]| == 0
    np.fill_diagonal(D, False)
    return nodes, D


def exact_ranks(S, size=None, dist=False):
    """Mean position (1 = top) of each node over all linear extensions of the strict
    order S, counted over the sets of nodes that can fill the top places: 2^n states.
    With size, node v stands for a block of size[v] tied nodes and the result is
    the mean position of its block's first place. dist=True also returns P[v, k], the
    share of extensions where v's block starts at place k + 1."""
    n = len(S)
    size = [1] * n if size is None else [int(x) for x in size]
    above = [sum(1 << w for w in np.nonzero(S[v])[0].tolist()) for v in range(n)]
    full = (1 << n) - 1
    wt = [0] * (full + 1)                            # places the set m fills
    for m in range(1, full + 1):
        wt[m] = wt[m & (m - 1)] + size[(m & -m).bit_length() - 1]
    top = [0] * (full + 1)                           # ways to rank the set S in the top |S| places
    top[0] = 1
    for m in range(full + 1):
        if top[m]:
            for v in range(n):
                if not m >> v & 1 and above[v] & m == above[v]:
                    top[m | 1 << v] += top[m]
    rest = [0] * (full + 1)                          # ways to rank everything outside S below it
    rest[full] = 1
    start = [[0] * wt[full] for _ in range(n)]       # extensions with v's block at place k + 1
    for m in range(full - 1, -1, -1):
        if top[m]:
            for v in range(n):
                if not m >> v & 1 and above[v] & m == above[v]:
                    rest[m] += rest[m | 1 << v]
                    start[v][wt[m]] += top[m] * rest[m | 1 << v]
    P = np.array([[x / rest[0] for x in row] for row in start])
    mean = P @ np.arange(1, wt[full] + 1)
    return (mean, P) if dist else mean


def sample_ranks(S, samples, seed, thin=10, size=None, dist=False):
    """Mean position (1 = top) of each node over linear extensions of the strict
    order S (S[u, v]: u below v), from a lazy adjacent-swap chain: one sample every
    `thin` sweeps of n proposed swaps, after `samples` // 10 such rounds of burn-in.
    size and dist as in exact_ranks."""
    n = len(S)
    size = np.ones(n) if size is None else np.asarray(size, float)
    rng = np.random.default_rng(seed)
    above = S.sum(1)
    order = list(np.lexsort((rng.random(n), above)))  # fewer nodes above first: a valid ranking
    total = np.zeros(n)
    hist = np.zeros((n, int(size.sum())))
    burn = max(1, samples // 10)
    for sweep in range(burn + samples):
        for i, flip in zip(rng.integers(0, n - 1, n * thin).tolist(), (rng.random(n * thin) < 0.5).tolist()):
            a, b = order[i], order[i + 1]
            if flip and not S[b, a]:                 # b may move above a unless it is below a
                order[i], order[i + 1] = b, a
        if sweep >= burn:
            ahead = np.cumsum(size[order]) - size[order]     # places taken by the blocks above
            total[order] += ahead
            hist[order, ahead.astype(int)] += 1
    return (total / samples + 1, hist / samples) if dist else total / samples + 1


def class_ranks(D, S, samples, seed):
    """(mean rank, P[v, r] = chance of rank r + 1) per node. Tied nodes score alike under
    every such index: rank their classes, each a block of places, with a member equally
    likely at any place of its block (so it gets the block's middle on average)."""
    eq = D & D.T
    np.fill_diagonal(eq, True)
    cls = np.argmax(eq, 1)                                   # first node of each class
    reps, of, size = np.unique(cls, return_inverse=True, return_counts=True)
    Sq = S[np.ix_(reps, reps)]
    mq, Pq = (exact_ranks(Sq, size, dist=True) if len(reps) <= EXACT
              else sample_ranks(Sq, int(samples), seed, size=size, dist=True))
    n = len(D)
    P = np.zeros((n, n))
    for v in range(n):
        s = size[of[v]]
        for k in np.nonzero(Pq[of[v]])[0]:
            P[v, k:k + s] += Pq[of[v], k] / s
    return mq[of] + (size[of] - 1) / 2, P


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def relation():
        gr = session.graph
        nodes, D = inclusion(gr)
        S = D & ~D.T
        return gr, nodes, D, S

    @cmd
    def dominance():
        """dominance() finds what every centrality index agrees on. v
        dominates u when all of u's neighbours (other than v) are also v's
        neighbours; then degree, closeness, betweenness, eigenvector and
        most other indices never rank u above v. Stores `dominates` (how
        many nodes it strictly dominates) and `dominated_by` (how many
        strictly dominate it); nodes with the same neighbours are tied and
        count for neither. Prints the share of pairs that are ordered this
        way (1 only for a threshold graph, where every index gives the same
        ranking) and returns a table of the nodes nobody dominates: every
        such index puts one of them first. Undirected graphs only.
        Example: dominance(), then colorize(dominates)."""
        gr, nodes, D, S = relation()
        n = len(nodes)
        down, up = S.sum(0), S.sum(1)
        fd = gr.addNodeField("dominates", INT, None)
        fu = gr.addNodeField("dominated_by", INT, None)
        for k, x in enumerate(nodes):
            fd.set(x, int(down[k]))
            fu.set(x, int(up[k]))
        pairs = n * (n - 1) // 2
        comparable = int(np.triu(D | D.T, 1).sum())
        eq = D & D.T
        np.fill_diagonal(eq, True)
        groups = int((np.argmax(eq, 1) == np.arange(n)).sum())    # nodes first in their tie class
        ties = eq.sum(1) - 1
        share = comparable / pairs
        print(f"{comparable} of {pairs} pairs ({share:.1%}) are ordered by neighbourhood inclusion; "
              f"{groups} distinct positions among {n} nodes"
              + ("; a threshold graph: every such index gives the same ranking" if comparable == pairs else ""))
        top = sorted((k for k in range(n) if up[k] == 0), key=lambda k: (-down[k], nodes[k]._name))
        return table([{"node": nodes[k], "dominates": int(down[k]), "ties": int(ties[k])} for k in top])

    @cmd
    def rankIntervals(expected=True, samples=1000, seed=0, count=10):
        """Gives each node the best and worst rank (1 = most central) it can have
        under any centrality index that respects neighbourhood inclusion (see
        dominance()): rank_best is 1 + the number of nodes that dominate it,
        rank_worst is the number of nodes minus the number it dominates; tied
        nodes share an interval. Prints how many nodes have a fixed rank and
        returns a table of nodes by expected rank (by best rank with
        expected=False).

        Arguments:
            expected  True also stores rank_expected, the average rank over all
                      rankings consistent with the order (tied nodes stay side by
                      side and get the middle of their places): counted exactly up
                      to 16 positions, estimated above that from a random-swap
                      Markov chain. The estimate is rough: on a few dozen nodes it
                      is typically within half a rank, and on thousands of nodes
                      the chain mixes slowly, so read it as a coarse ordering
            samples   how many draws of the Markov chain the estimate uses
                      (default 1000)
            seed      random seed, for repeatable numbers
            count     how many nodes the returned table shows (default 10)

        Example: rankIntervals(samples=2000)"""
        gr, nodes, D, S = relation()
        n = len(nodes)
        best, worst = 1 + S.sum(1), n - S.sum(0)
        fb = gr.addNodeField("rank_best", INT, None)
        fw = gr.addNodeField("rank_worst", INT, None)
        for k, x in enumerate(nodes):
            fb.set(x, int(best[k]))
            fw.set(x, int(worst[k]))
        mean = None
        if expected:
            if int(samples) < 1:
                raise GuessError("samples should be at least 1")
            mean = class_ranks(D, S, samples, seed)[0]
            fe = gr.addNodeField("rank_expected", DOUBLE, None)
            for k, x in enumerate(nodes):
                fe.set(x, round(float(mean[k]), 2))
        fixed = int((best == worst).sum())
        print(f"{fixed} of {n} nodes have a fixed rank; the average interval spans "
              f"{float((worst - best).mean()) + 1:.1f} ranks; fields rank_best, rank_worst"
              + (", rank_expected" if expected else "") + " added")
        order = sorted(range(n), key=lambda k: (mean[k] if mean is not None else 0, best[k], worst[k]))[:max(1, int(count))]
        return table([{"node": nodes[k], "best": int(best[k]), "worst": int(worst[k]),
                       **({"expected": round(float(mean[k]), 2)} if mean is not None else {})} for k in order])

    @cmd
    def rankProbabilities(count=10):
        """The chance of each rank (1 = most central) for every node, over all
        rankings consistent with neighbourhood inclusion (see dominance(),
        rankIntervals()), each equally likely: netrankr's exact_rank_prob
        (Schoch and Brandes 2016; De Loof, De Meyer and De Baets 2006).
        Stores `rank_top`, the chance of being ranked first, and
        `rank_expected`, and returns a table of the nodes by expected rank
        with a column per rank. Counted exactly up to 16 distinct positions;
        above that estimated from rankIntervals' Markov chain (1000 draws,
        seed 0).

        Arguments:
            count  how many nodes the returned table shows (default 10)

        Example: rankProbabilities(), then colorize(rank_top)"""
        gr, nodes, D, S = relation()
        n = len(nodes)
        if n > 200:
            raise GuessError(f"rankProbabilities gives a row of {n} chances per node; it takes up to 200 nodes")
        mean, P = class_ranks(D, S, 1000, 0)
        ft = gr.addNodeField("rank_top", DOUBLE, None)
        fe = gr.addNodeField("rank_expected", DOUBLE, None)
        for k, x in enumerate(nodes):
            ft.set(x, round(float(P[k, 0]), 4))
            fe.set(x, round(float(mean[k]), 2))
        order = sorted(range(n), key=lambda k: (mean[k], nodes[k]._name))[:max(1, int(count))]
        return table([{"node": nodes[k], "expected": round(float(mean[k]), 2),
                       **{str(r + 1): round(float(P[k, r]), 3) for r in range(n)}} for k in order])
