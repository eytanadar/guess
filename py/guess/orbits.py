"""Graphlet orbits: how often each node sits in each position (orbit) of the
small connected shapes (graphlets) with 2 to 4 nodes, a fingerprint of its
neighborhood finer than degree or triangle counts.

    graphletOrbits()             orbit0 .. orbit14 on every node, and a summary table
    graphletSimilar(node, count)   nodes whose orbit counts (signature) are most like node's
    graphletAgreement("other")   how alike two graphs' orbit distributions are (GDD agreement)

Orbits, in Przulj's numbering:
    0  edge: either end (degree)
    1  path of 3: end            2  path of 3: middle
    3  triangle
    4  path of 4: end            5  path of 4: inner
    6  star of 3 leaves: leaf    7  star: center
    8  square (4-cycle)
    9  paw (triangle with a tail): tail end
    10 paw: triangle node of degree 2   11 paw: the node the tail hangs on
    12 diamond (square with one diagonal): node off the diagonal
    13 diamond: node on the diagonal
    14 clique of 4
Graphlets are induced: four nodes count as a square only if neither diagonal
is an edge. Direction, repeated edges and self-loops are ignored.

Written from Przulj, Corneil and Jurisica, "Modeling interactome: scale-free
or geometric?" (Bioinformatics 2004); Przulj, "Biological network comparison
using graphlet degree distribution" (Bioinformatics 2007); Milenkovic and
Przulj, "Uncovering biological network function via graphlet degree
signatures" (Cancer Informatics 2008); and, for counting by equations rather
than by enumerating every subgraph, Hocevar and Demsar, "A combinatorial
approach to graphlet counting" (Bioinformatics 2014).
"""
import math

import numpy as np

from .model import DOUBLE, INT, GuessError, Node

ORBITS = [("edge", "end"), ("path of 3", "end"), ("path of 3", "middle"), ("triangle", "any"),
          ("path of 4", "end"), ("path of 4", "inner"), ("star", "leaf"), ("star", "center"),
          ("square", "any"), ("paw", "tail end"), ("paw", "triangle, degree 2"),
          ("paw", "where the tail hangs"), ("diamond", "off the diagonal"),
          ("diamond", "on the diagonal"), ("4-clique", "any")]
# orbits each orbit's count already implies (its own included), from the
# sub-shapes on the node's subsets: the o_i of Milenkovic and Przulj's weights
AFFECTED = [1, 2, 2, 2, 3, 4, 3, 3, 4, 3, 4, 4, 4, 4, 3]


def orbit_counts(n, pairs):
    """An (n, 15) array of orbit counts for nodes 0..n-1 joined by pairs (i, j).

    First count subgraph copies that need not be induced (N below) from
    degrees, triangles per edge and common neighbors, then subtract what the
    denser graphlets on the same four nodes contribute to each."""
    nb = [set() for _ in range(n)]
    for a, b in pairs:
        if a != b:
            nb[a].add(b)
            nb[b].add(a)
    d = np.array([len(s) for s in nb], dtype=np.int64)
    S = np.array([sum(d[y] for y in s) for s in nb], dtype=np.int64)     # neighbors' degrees
    t = np.zeros(n, np.int64)          # triangles at the node
    N4, N5, N6, N8, N9, N10, N12, N13, N14 = (np.zeros(n, np.int64) for _ in range(9))
    tri = {}                           # (a, b), a < b -> common neighbors
    for a in range(n):
        for b in nb[a]:
            if a < b:
                tri[a, b] = nb[a] & nb[b]
    for (a, b), c in tri.items():
        k = len(c)
        t[a] += k
        t[b] += k
        N13[a] += k * (k - 1) // 2
        N13[b] += k * (k - 1) // 2
        N10[a] += k * (d[b] - 2)
        N10[b] += k * (d[a] - 2)
        for x in c:
            N12[x] += k - 1
            if x > b:                  # triangle a < b < x: 4-cliques with a fourth node above x
                for w in c & nb[x]:
                    if w > x:
                        for y in (a, b, x, w):
                            N14[y] += 1
    t //= 2
    for x in range(n):
        two = {}                       # walks of length 2 from x, by end node
        for y in nb[x]:
            N4[x] += S[y] - d[y]
            N6[x] += (d[y] - 1) * (d[y] - 2) // 2
            N9[x] += t[y]
            for z in nb[y]:
                if z != x:
                    two[z] = two.get(z, 0) + 1
        N8[x] = sum(c * (c - 1) // 2 for c in two.values())
        N9[x] -= sum(len(tri[min(x, y), max(x, y)]) for y in nb[x])
    N4 -= d * (d - 1) + 2 * t
    N5 = (d - 1) * (S - d) - 2 * t
    N7 = d * (d - 1) * (d - 2) // 6
    N11 = t * (d - 2)
    o = np.zeros((n, 15), np.int64)
    o[:, 0] = d
    o[:, 1] = S - d - 2 * t
    o[:, 2] = d * (d - 1) // 2 - t
    o[:, 3] = t
    o[:, 14] = N14
    o[:, 13] = N13 - 3 * N14
    o[:, 12] = N12 - 3 * N14
    o[:, 11] = N11 - 2 * o[:, 13] - 3 * N14
    o[:, 10] = N10 - 2 * o[:, 12] - 2 * o[:, 13] - 6 * N14
    o[:, 9] = N9 - 2 * o[:, 12] - 3 * N14
    o[:, 8] = N8 - o[:, 12] - o[:, 13] - 3 * N14
    o[:, 7] = N7 - o[:, 11] - o[:, 13] - N14
    o[:, 6] = N6 - o[:, 9] - o[:, 10] - 2 * o[:, 12] - o[:, 13] - 3 * N14
    o[:, 5] = N5 - 2 * o[:, 8] - o[:, 10] - 2 * o[:, 11] - 2 * o[:, 12] - 4 * o[:, 13] - 6 * N14
    o[:, 4] = N4 - 2 * o[:, 8] - 2 * o[:, 9] - o[:, 10] - 4 * o[:, 12] - 2 * o[:, 13] - 6 * N14
    return o


def signature_distance(o, i):
    """Milenkovic and Przulj's signature distance from node i to every node (0 = same counts)."""
    w = 1 - np.log(AFFECTED) / math.log(len(AFFECTED))
    a, b = np.log1p(o[i]), np.log1p(o)
    D = w * np.abs(a - b) / np.log(np.maximum(o[i], o) + 2)
    return D.sum(1) / w.sum()


def gdd_agreement(o1, o2):
    """Per-orbit agreement of two graphs' graphlet degree distributions (Przulj 2007):
    each distribution counts the nodes touching the orbit k times (k >= 1), divided by k
    and scaled to sum 1; agreement is 1 minus their Euclidean distance over sqrt(2)."""
    out = []
    for j in range(15):
        top = int(max(o1[:, j].max(initial=0), o2[:, j].max(initial=0)))
        k = np.arange(1, top + 1)
        dist = []
        for o in (o1, o2):
            s = np.bincount(o[:, j], minlength=top + 1)[1:] / k
            dist.append(s / s.sum() if s.sum() else s)
        out.append(1 - float(np.linalg.norm(dist[0] - dist[1])) / math.sqrt(2))
    return out


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def counts():
        gr = session.graph
        nodes = gr._nodes_list()
        idx = {x: i for i, x in enumerate(nodes)}
        return gr, nodes, orbit_counts(len(nodes), [(idx[e._n1], idx[e._n2]) for e in gr._edges_list()])

    @cmd
    def graphletOrbits():
        """graphletOrbits() counts, for every node, how many times it touches
        each of the 15 orbits of the connected shapes with 2 to 4 nodes
        (Przulj 2004): orbit0 is the degree, orbit3 the triangles, orbit7 how
        often it is the center of a 3-leaf star, orbit14 its 4-cliques, and so
        on (help(graphletOrbits) lists them all). Shapes are induced (a square
        is a square only without diagonals); direction, repeated edges and
        self-loops are ignored. Stores orbit0 .. orbit14 on every node and
        returns a table: each orbit, its shape, total count and how many
        nodes touch it. Example: graphletOrbits(); (orbit13 > 100).color = red"""
        from .outformats import Formatted, to_format
        gr, nodes, o = counts()
        for j in range(15):
            f = gr.addNodeField(f"orbit{j}", INT, None)
            for i, x in enumerate(nodes):
                f.set(x, int(o[i, j]))
        rows = [{"orbit": j, "graphlet": g, "position": p, "total": int(o[:, j].sum()),
                 "nodes": int((o[:, j] > 0).sum())} for j, (g, p) in enumerate(ORBITS)]
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def graphletSimilar(node, count=10):
        """Finds the nodes whose graphlet orbit counts (their graphlet degree
        signature) are most like the given node's, by Milenkovic and Przulj's
        (2008) signature similarity: 1 means the same counts in every orbit;
        orbits that other orbits don't already imply weigh more, and counts are
        compared on a log scale so hubs aren't all alike. Stores gdv_similarity
        on every node and returns the most similar (not the node itself). Nodes
        in the same position in the wiring tend to score high even when far
        apart.

        Arguments:
            node   the node to compare with
            count  how many similar nodes to return (default 10)

        Example: graphletSimilar(v1, count=5)"""
        from .outformats import Formatted, to_format
        gr, nodes, o = counts()
        if not isinstance(node, Node) or node not in nodes:
            raise GuessError("graphletSimilar needs a node of this graph, e.g. graphletSimilar(v1)")
        i = nodes.index(node)
        sim = 1 - signature_distance(o, i)
        f = gr.addNodeField("gdv_similarity", DOUBLE, None)
        for x, s in zip(nodes, sim):
            f.set(x, round(float(s), 4))
        order = [k for k in np.argsort(-sim, kind="stable") if k != i][:int(count)]
        return Formatted([{"node": nodes[k], "similarity": round(float(sim[k]), 4)} for k in order],
                         to_format(session, "table"))

    @cmd
    def graphletAgreement(other):
        """Compares this graph with another open graph by graphlet degree
        distribution agreement (Przulj 2007): for each of the 15 orbits, how
        alike the two distributions of "how many nodes touch the orbit k times"
        are (1 = identical, 0 = nothing in common), then their arithmetic and
        geometric means. Networks of the same kind (two protein networks, say)
        agree more than a network and a random graph of the same size. An orbit
        no node touches in either graph counts as agreeing fully. Returns
        {"arithmetic", "geometric", "orbits": the 15 agreements}.

        Arguments:
            other  the other graph's name (see graphNames())

        Example: graphletAgreement("main")"""
        ws = getattr(session, "workspaces", None) or {"current": None, "stored": {}}
        other = str(other)
        if other not in ws["stored"]:
            names = ", ".join(repr(x) for x in ws["stored"]) or "none"
            raise GuessError(f"graphletAgreement: no other graph called {other!r} (other graphs: {names})")
        data = ws["stored"][other]
        alive = [i for i, x in enumerate(data["nodes"]) if x.get("alive", True)]
        pos = {i: k for k, i in enumerate(alive)}
        o2 = orbit_counts(len(alive), [(pos[e["s"]], pos[e["t"]]) for e in data["edges"]
                                       if e.get("alive", True) and e["s"] in pos and e["t"] in pos])
        _gr, _nodes, o1 = counts()
        per = gdd_agreement(o1, o2)
        out = {"arithmetic": round(float(np.mean(per)), 4),
               "geometric": round(float(np.prod(np.maximum(per, 0)) ** (1 / 15)), 4),
               "orbits": [round(a, 4) for a in per]}
        print(f"GDD agreement with {other!r}: arithmetic {out['arithmetic']}, geometric {out['geometric']}")
        return out
