"""Random-walk scores from Mihalcea and Radev, Graph-Based Natural Language
Processing and Information Retrieval (2011), written from the published methods:
harmonic functions for learning from a few labeled nodes (Zhu, Ghahramani and
Lafferty 2003) and the electrical view of random walks (Doyle and Snell 1984):
effective resistance and commute time. Also simple random walks: a walk's
path (plain or Metropolis-Hastings), cover time and the stationary
distribution.
"""
import random

import numpy as np

from .model import DOUBLE, GuessError, Node, elements_of
from .netops import _num, _val

# shortcut: walkDistance inverts a dense matrix, so its cost grows with the cube
# of the component's size; use a sparse solver if bigger graphs are needed.
MAX_DENSE = 5000


def _edges(gr, weight):
    """Node list, index, and symmetric (i, j, w) arrays of the positive-weight edges
    (direction ignored, self-loops dropped)."""
    nodes = gr._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    wname = str(getattr(weight, "name", weight)) if weight is not None else None
    I, J, W = [], [], []
    for e in gr._edges_list():
        if e._n1 is e._n2:
            continue
        w = _num(_val(e, wname, 1.0)) if wname else 1.0
        if w > 0:
            I.append(idx[e._n1])
            J.append(idx[e._n2])
            W.append(w)
    I, J, W = np.array(I, dtype=np.intp), np.array(J, dtype=np.intp), np.array(W, dtype=float)
    return nodes, idx, np.concatenate([I, J]), np.concatenate([J, I]), np.concatenate([W, W])


def _components(n, I, J):
    lab = np.arange(n)

    def find(x):
        while lab[x] != x:
            lab[x] = lab[lab[x]]
            x = lab[x]
        return x
    for a, b in zip(I.tolist(), J.tolist()):
        ra, rb = find(a), find(b)
        if ra != rb:
            lab[ra] = rb
    return np.array([find(x) for x in range(n)])


def harmonic(n, I, J, W, fixed):
    """Harmonic function: fixed {index: value}; every other node in a component with
    a fixed node gets the weighted average of its neighbors. Returns an array
    (nan where no fixed node can be reached). Conjugate gradients on the
    unlabeled block of the Laplacian (positive definite there)."""
    deg = np.bincount(I, W, n)
    comp = _components(n, I, J)
    seeded = np.isin(comp, [comp[i] for i in fixed])
    known = np.zeros(n, dtype=bool)
    known[list(fixed)] = True
    f = np.full(n, np.nan)
    for i, v in fixed.items():
        f[i] = v
    U = np.flatnonzero(seeded & ~known)
    if len(U):
        fl = np.where(known, np.nan_to_num(f), 0.0)
        b = np.bincount(I, W * fl[J], n)[U]

        def A(x):
            z = np.zeros(n)
            z[U] = x
            return (deg * z - np.bincount(I, W * z[J], n))[U]
        x = np.zeros(len(U))
        r = b - A(x)
        p = r.copy()
        rr = r @ r
        tol = 1e-20 * max(b @ b, 1e-300)
        for _ in range(max(1000, 3 * len(U))):
            if rr <= tol:
                break
            Ap = A(p)
            alpha = rr / (p @ Ap)
            x += alpha * p
            r -= alpha * Ap
            rr, rr_old = r @ r, rr
            p = r + (rr / rr_old) * p
        f[U] = x
    return f


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def nodes_of(x, what):
        out = [v for v in elements_of(x) if isinstance(v, Node)]
        if not out:
            raise GuessError(f"{what} needs at least one node")
        return out

    @cmd
    def harmonicScores(positive, negative, weight="weight", name="hscore"):
        """Learns from a few labeled nodes (Zhu, Ghahramani and Lafferty
        2003): the positive nodes are held at 1, the negative ones at 0, and
        every other node gets the weighted average of its neighbors. A node's
        score is the chance that a random walk from it reaches a positive node
        before a negative one, so it says how far each node leans to each
        side; e.g. seed words "good" and "bad" in a word network give every
        other word a sentiment. Directions are ignored. Nodes in parts of the
        graph with no seed get no score (None). Returns the field.

        Arguments:
            positive  the seed node or nodes held at 1 (a node, list or set)
            negative  the seed node or nodes held at 0; none may also be
                      positive
            weight    edge field used as the edge weights; edges with weight
                      0 or less are left out (None: every edge counts 1)
            name      node field the scores are stored in"""
        pos, neg = nodes_of(positive, "positive"), nodes_of(negative, "negative")
        if set(pos) & set(neg):
            raise GuessError("a node can't be both positive and negative")
        nodes, idx, I, J, W = _edges(g(), weight)
        fixed = {idx[v]: 1.0 for v in pos}
        fixed.update({idx[v]: 0.0 for v in neg})
        f = harmonic(len(nodes), I, J, W, fixed)
        fld = g().addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for n, v in zip(nodes, f):
            fld.set(n, None if np.isnan(v) else round(float(np.clip(v, 0, 1)), 6))
        empty = int(np.isnan(f).sum())
        print(f"{fld.name}: 1 = sure to reach a positive seed first, 0 = a negative one"
              + (f"; {empty} nodes can't reach any seed (no score)" if empty else ""))
        return fld

    @cmd
    def diffuseValues(field, steps=3, damping=0.5, weight="weight", name="diffused"):
        """Spreads known values to their neighbors for a few steps, as heat
        spreads (scikit-network's Diffusion). Nodes with a value in the field
        start with it; the others start at the average of the known values.
        At each step every node, known ones included, moves part of the way
        toward the weighted average of its neighbors. Unlike
        harmonicScores, the known values drift too and nothing is solved to
        the end: few steps keep values local, many smooth them out to one
        average per connected part. Directions are ignored. Returns the field.

        Arguments:
            field    node field with the known values (None: unknown)
            steps    how many steps of spreading
            damping  how far each step moves a node toward its neighbors'
                     average (0: not at all, 1: all the way)
            weight   edge field used as the edge weights; edges with weight
                     0 or less are left out (None: every edge counts 1)
            name     node field the spread values are stored in

        Example: diffuseValues(score, steps=5)"""
        fname = str(getattr(field, "name", field))
        if fname not in g().node_schema:
            raise GuessError(f"no node field {fname!r}")
        nodes, _idx, I, J, W = _edges(g(), weight)
        x = np.array([_num(_val(n, fname, None), np.nan) for n in nodes], dtype=float)
        if np.isnan(x).all():
            raise GuessError(f"no node has a number in {fname}")
        x[np.isnan(x)] = np.nanmean(x)
        deg = np.bincount(I, W, len(nodes))
        a = float(damping)
        for _ in range(int(steps)):
            avg = np.where(deg > 0, np.bincount(I, W * x[J], len(nodes)) / np.where(deg > 0, deg, 1), x)
            x = (1 - a) * x + a * avg
        fld = g().addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for n, v in zip(nodes, x):
            fld.set(n, round(float(v), 6))
        return fld

    @cmd
    def walkDistance(source, method="commute", weight="weight", name=None):
        """Measures how far every node is from the source for a random
        walker, counting every route rather than only the shortest (the
        electrical view of random walks, Doyle and Snell 1984). Two nodes
        joined by many routes are close even when no single path is short,
        which makes it a semantic distance in word networks. Directions are
        ignored. Nodes the walker can't reach get None. Returns the field.

        Arguments:
            source  the node to measure from (if given a set, its first node)
            method  "commute" (the expected number of steps to walk from the
                    source to the node and back) or "resistance" (the
                    effective resistance between them, treating each edge as
                    a resistor of 1/weight; commute time is this times twice
                    the total weight)
            weight  edge field used as the edge weights; edges with weight 0
                    or less are left out (None: every edge counts 1)
            name    node field the distances are stored in (default: named
                    after the method)

        Example: walkDistance(v, "resistance")"""
        if method not in ("commute", "resistance"):
            raise GuessError('method should be "commute" or "resistance"')
        src = nodes_of(source, "walkDistance")[0]
        nodes, idx, I, J, W = _edges(g(), weight)
        n = len(nodes)
        comp = _components(n, I, J)
        s = idx[src]
        members = np.flatnonzero(comp == comp[s])
        if len(members) > MAX_DENSE:
            raise GuessError(f"walkDistance handles up to {MAX_DENSE} connected nodes "
                             f"(this part has {len(members)}); try it on a subgraph")
        pos = {int(m): k for k, m in enumerate(members)}
        L = np.zeros((len(members), len(members)))
        for i, j, w in zip(I.tolist(), J.tolist(), W.tolist()):
            if i in pos:
                L[pos[i], pos[j]] -= w
                L[pos[i], pos[i]] += w
        keep = [k for k in range(len(members)) if k != pos[s]]
        R = np.zeros(len(members))
        if keep:
            # grounding the source: R(s, v) is the v-th diagonal entry of the inverse
            R[keep] = np.diag(np.linalg.inv(L[np.ix_(keep, keep)]))
        if method == "commute":
            R = R * L.diagonal().sum()
        fld = g().addNodeField(str(getattr(name, "name", name) or method), DOUBLE, None)
        for nd in nodes:
            fld.set(nd, None)
        for m, v in zip(members.tolist(), R.tolist()):
            fld.set(nodes[m], round(float(v), 6))
        return fld

    def walk_lists(gr):
        """nodes, and each node's neighbor indices (directions ignored, self-loops
        dropped, a neighbor repeated once per parallel edge)."""
        nodes, _idx, I, J, _W = _edges(gr, None)
        nb = [[] for _ in nodes]
        for i, j in zip(I.tolist(), J.tolist()):
            nb[i].append(j)
        return nodes, nb

    def start_of(gr, nodes, start, rng, what):
        if start is None:
            return rng.randrange(len(nodes))
        return nodes.index(nodes_of(start, what)[0])

    @cmd
    def randomWalk(start=None, steps=100, method="plain", seed=0):
        """Walks at random from a node: at each step the walker moves to a
        neighbor picked at random. Directions are ignored; a parallel edge is
        one more way to go. Returns the path, a list of steps + 1 nodes
        (shorter if the walker reaches a node with no neighbors), so
        Counter(path) counts the visits. The plain walk visits a node in
        proportion to its degree in the long run (stationaryDistribution());
        the Metropolis-Hastings walk visits every node equally often.

        Arguments:
            start   the node to start from (default: a random node)
            steps   how many steps to take
            method  "plain", or "metropolis": the walker at a node of degree k
                    moves to the picked neighbor (degree k') only with
                    probability min(1, k / k'), and otherwise stays put for that
                    step
            seed    random seed

        Example: path = randomWalk(v1, 1000)"""
        if method not in ("plain", "metropolis"):
            raise GuessError('randomWalk: method should be "plain" or "metropolis"')
        gr = g()
        nodes, nb = walk_lists(gr)
        if not nodes:
            raise GuessError("randomWalk needs a graph with nodes")
        rng = random.Random(seed)
        v = start_of(gr, nodes, start, rng, "randomWalk")
        path = [v]
        for _ in range(int(steps)):
            if not nb[v]:
                break
            u = nb[v][int(rng.random() * len(nb[v]))]
            if method == "plain" or rng.random() * len(nb[u]) < len(nb[v]):
                v = u
            path.append(v)
        return [nodes[i] for i in path]

    @cmd
    def coverTime(start=None, runs=1, seed=0):
        """How many steps a random walker takes to visit every node (the
        cover time), averaged over runs, each starting from `start` or a new
        random node. Directions are ignored; the graph must be connected.

        Arguments:
            start  the node to start from (default: a random node each run)
            runs   how many walks to average over
            seed   random seed

        Example: coverTime(runs=30)"""
        gr = g()
        nodes, nb = walk_lists(gr)
        n = len(nodes)
        if n == 0:
            raise GuessError("coverTime needs a graph with nodes")
        _n, _idx, I, J, _W = _edges(gr, None)
        if len(set(_components(n, I, J).tolist())) > 1:
            raise GuessError("coverTime: the graph isn't connected, so no walk visits every node")
        rng = random.Random(seed)
        total = 0
        for _ in range(int(runs)):
            v = start_of(gr, nodes, start, rng, "coverTime")
            seen, left, t = bytearray(n), n - 1, 0
            seen[v] = 1
            while left:
                v = nb[v][int(rng.random() * len(nb[v]))]
                t += 1
                if not seen[v]:
                    seen[v] = 1
                    left -= 1
            total += t
        return total / int(runs)

    @cmd
    def stationaryDistribution(name="stationary"):
        """The share of its time a long random walk spends at each node: its
        degree over twice the number of edges (k / 2M), the same from any
        start on a connected graph. Directions are ignored, so on a directed
        graph pagerank is the walk that follows them; self-loops are left
        out. Returns the field.

        Arguments:
            name  node field the shares are stored in

        Example: stationaryDistribution()"""
        gr = g()
        nodes, _idx, I, _J, W = _edges(gr, None)
        if not len(I):
            raise GuessError("stationaryDistribution needs a graph with edges")
        pi = np.bincount(I, W, len(nodes)) / W.sum()
        fld = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for nd, v in zip(nodes, pi.tolist()):
            fld.set(nd, v)
        return fld
