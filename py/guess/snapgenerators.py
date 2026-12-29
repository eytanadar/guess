"""More network generators, ported from SNAP's ggen.

    makeRMat(n, m)                 R-MAT recursive matrix (Chakrabarti, Zhan &
                                   Faloutsos, "R-MAT: a recursive model for graph
                                   mining", SDM 2004)
    makeGeoPrefAttach(n, m, r)     geometric preferential attachment (Flaxman,
                                   Frieze & Vera, "A geometric preferential
                                   attachment model of networks", Internet
                                   Mathematics 2006)
    makeRandomBipartite(n1, n2)    random two-mode graph (SNAP's GenRndBipart)
    makeHierarchical(levels)       deterministic hierarchical network (Ravasz &
                                   Barabasi, "Hierarchical organization in complex
                                   networks", Phys. Rev. E 2003)
    makeRandomRegular(n, k)        every node with degree k (SNAP's GenRndDegK)
    makeActivityDriven(n, steps)   a temporal network of contacts (Perra et al.,
                                   "Activity driven modeling of time varying
                                   networks", Sci. Rep. 2012)
    makeThredgeCorr(n, c)          thresholded correlated edge weights (Cantwell,
                                   St-Onge & Young, "Thresholding normally
                                   distributed data creates complex networks",
                                   Phys. Rev. E 2020)

SNAP's GenCopyModel (Kleinberg et al.'s copying model) is makeCopyingModel(n,
c=1, copy=1-beta), and GenSmallWorld is makeWattsStrogatz, so they aren't here.

Ported from SNAP (snap-core/ggen.h, snap-core/ggen.cpp), BSD-3-Clause,
Copyright (c) 2007-2019 Jure Leskovec.
"""
import math
import random

import numpy as np

from . import igr
from .model import DOUBLE, INT, GuessError, scatter_position, note


def rmat_edges(n, m, probs, directed, rng):
    """[(src, dst), ...]: m distinct non-loop R-MAT edges among n nodes. The 2^scale matrix is
    recursed with SNAP's per-level noise; draws that land outside n are rejected."""
    scale = max(1, math.ceil(math.log2(n)))
    levels = []
    for _ in range(scale):                         # SNAP: each quadrant probability x (U + 0.5), renormalized
        p = np.asarray(probs) * (rng.random(4) + 0.5)
        levels.append(p / p.sum())
    seen, out, stuck = set(), [], 0
    while len(out) < m:
        B = max(1024, 2 * (m - len(out)))
        src = np.zeros(B, np.intp)
        dst = np.zeros(B, np.intp)
        for p in levels:
            q = rng.choice(4, size=B, p=p)         # 0 a (top-left), 1 b (top-right), 2 c, 3 d
            src = 2 * src + (q >= 2)
            dst = 2 * dst + (q & 1)
        ok = (src < n) & (dst < n) & (src != dst)
        before = len(out)
        for a, b in zip(src[ok].tolist(), dst[ok].tolist()):
            key = (a, b) if directed else (min(a, b), max(a, b))
            if key not in seen:
                seen.add(key)
                out.append(key)
                if len(out) == m:
                    break
        stuck = stuck + 1 if len(out) == before else 0
        if stuck > 20:
            raise GuessError(f"makeRMat: could only place {len(out)} distinct edges; ask for fewer")
    return out


def geo_pref_attach(n, m, radius, rng):
    """(points, edges): n points in the unit square; node t links to up to m earlier nodes within
    radius, chosen without replacement with probability proportional to degree + 1 (SNAP)."""
    pts = rng.random((n, 2))
    deg = np.zeros(n)
    edges = []
    for t in range(1, n):
        near = np.flatnonzero(((pts[:t] - pts[t]) ** 2).sum(1) < radius * radius)
        if not len(near):
            continue
        w = deg[near] + 1
        for u in rng.choice(near, size=min(m, len(near)), replace=False, p=w / w.sum()).tolist():
            edges.append((t, u))
            deg[t] += 1
            deg[u] += 1
    return pts, edges


def hierarchical(levels):
    """SNAP's GenBaraHierar with 5^levels nodes: [(u, v), ...] undirected edges."""
    edges = [(1, 2), (2, 3), (3, 4), (4, 1), (1, 0), (3, 0), (2, 0), (4, 0)]
    N = 5
    for lev in range(1, levels):
        base = list(edges)
        for d in range(1, 5):                      # four copies of everything so far
            edges += [(a + N * d, b + N * d) for a, b in base]
        for v in range(N, 5 * N):                  # nodes peripheral at every level link to the hub
            if all((v // 5 ** p) % 5 for p in range(lev + 1)):
                edges.append((v, 0))
        N *= 5
    return edges


def hierarchical_xy(i, levels):
    """Fractal drawing: digit k of i (base 5) offsets the node 3^k toward a square's corner."""
    x = y = 0.0
    for k in range(levels):
        d = (i // 5 ** k) % 5
        if d:
            a = math.pi / 4 + math.pi / 2 * (d - 1)
            x += 3 ** k * math.cos(a)
            y += 3 ** k * math.sin(a)
    return x, y


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def build(label, names, edges, directed, node_fields=None, edge_fields=None, xy=None, layout=False):
        """Replace the graph: nodes `names`, edges (a, b) by index, fields {name: values} (integers),
        positions xy in [0, 1] (else scattered, then frLayout if layout and small enough)."""
        gr = session.graph
        gr.clear()
        node_fields, edge_fields = node_fields or {}, edge_fields or {}
        nfs = {k: gr.addNodeField(k, INT, 0) for k in node_fields}
        efs = {k: gr.addEdgeField(k, INT, 0) for k in edge_fields}
        nodes = []
        for i, name in enumerate(names):
            v = gr.addNode(name)
            v.label = name
            v.x, v.y = (50 + 900 * xy[i][0], 50 + 900 * xy[i][1]) if xy is not None else scatter_position(name)
            for k, vals in node_fields.items():
                nfs[k].set(v, int(vals[i]))
            nodes.append(v)
        for j, (a, b) in enumerate(edges):
            e = gr.addEdge(nodes[a], nodes[b], bool(directed))
            for k, vals in edge_fields.items():
                efs[k].set(e, int(vals[j]))
        session.scene()
        if layout and xy is None and names:
            session.lay_out_generated(len(names))
        note(f"generated {label}: {len(names)} nodes, {len(edges)} edges")

    def whole(name, **vals):
        out = []
        for k, v in vals.items():
            if isinstance(v, bool) or float(v) != int(v):
                raise GuessError(f"{name}: {k} should be a whole number")
            out.append(int(v))
        return out

    @cmd
    def makeRMat(n, m, a=0.57, b=0.19, c=0.19, d=0.05, seed=0, directed=True, layout=True):
        """Makes an R-MAT graph (Chakrabarti, Zhan & Faloutsos 2004; ported from
        SNAP): each edge is placed by splitting the adjacency matrix into four
        quarters again and again, going into the top-left with probability a,
        top-right b, bottom-left c and bottom-right d, until one cell is left.
        Uneven a, b, c, d give heavy-tailed degrees, communities within
        communities and a small diameter, like the web or social networks; a = b
        = c = d = 0.25 is an ordinary random graph, and a larger a makes the hubs
        bigger. The defaults are the paper's. a, b, c, d are rescaled to add up
        to 1. As in SNAP, each level's probabilities get a little random noise
        (smoothing the degree distribution). The matrix is 2^k wide for the
        smallest 2^k >= n; draws outside the n nodes, self-loops and repeats are
        thrown away and redrawn, so you get exactly n nodes and m distinct edges.
        Up to about a million edges in a few seconds.

        Arguments:
            n         how many nodes
            m         how many edges
            a         the chance of the top-left quarter (default 0.57)
            b         the chance of the top-right quarter (default 0.19)
            c         the chance of the bottom-left quarter (default 0.19)
            d         the chance of the bottom-right quarter (default 0.05)
            seed      random seed
            directed  true makes directed edges, false undirected
            layout    true lays the result out when it is small enough

        Example: makeRMat(1000, 5000)"""
        n, m = whole("makeRMat", n=n, m=m)
        P = [float(x) for x in (a, b, c, d)]
        if n < 2:
            raise GuessError("makeRMat: n should be at least 2")
        if min(P) < 0 or sum(P) <= 0:
            raise GuessError("makeRMat: a, b, c and d are probabilities (0 or more, not all 0)")
        most = n * (n - 1) // (1 if directed else 2)
        if not 0 <= m <= most // 2:
            raise GuessError(f"makeRMat: m should be between 0 and {most // 2} (half of all possible edges "
                             f"among {n} nodes; R-MAT is for sparse graphs)")
        edges = rmat_edges(n, m, np.array(P) / sum(P), bool(directed), np.random.default_rng(seed))
        build("makeRMat", [f"nd{i}" for i in range(n)], edges, directed, layout=layout)

    @cmd
    def makeGeoPrefAttach(n, m, radius, seed=0):
        """Grows a network in space by geometric preferential attachment (Flaxman,
        Frieze & Vera 2006; ported from SNAP): nodes arrive one at a time at
        random places in the unit square, and each links to m of the earlier
        nodes within distance radius, picked with probability proportional to
        their degree + 1 (fewer if fewer are that close; a node with none nearby
        stays alone). You get hubs, like preferential attachment, but only local
        ones: degrees are heavy-tailed while every edge is short, as in road,
        wireless or neighborhood networks. Nodes are drawn where they landed (x,
        y), so the picture shows the geometry. (SNAP puts the points on a sphere
        to avoid edge effects; nodes near the square's border here have fewer
        neighbors.) `born` gives each node's and edge's arrival step, so
        revealUpTo(step) replays the growth. Each step compares the new node with
        all earlier ones: 10,000 nodes take a few seconds.

        Arguments:
            n       how many nodes
            m       how many earlier nodes each new node links to
            radius  how far away, in the unit square, a node may link
            seed    random seed

        Example: makeGeoPrefAttach(500, 2, 0.1)"""
        n, m = whole("makeGeoPrefAttach", n=n, m=m)
        radius = float(radius)
        if n < 1 or m < 1:
            raise GuessError("makeGeoPrefAttach: n and m should be at least 1")
        if not 0 < radius:
            raise GuessError("makeGeoPrefAttach: radius should be above 0 (the square is 1 wide)")
        pts, edges = geo_pref_attach(n, m, radius, np.random.default_rng(seed))
        build("makeGeoPrefAttach", [f"nd{i}" for i in range(n)], edges, False,
              {"born": range(n)}, {"born": [t for t, _u in edges]}, xy=pts)

    @cmd
    def makeRandomBipartite(n1, n2, m=None, p=None, seed=0, layout=True):
        """Makes a random two-mode network (SNAP's GenRndBipart): nodes a0, a1, ...
        on one side and b0, b1, ... on the other. Nodes get `kind` (1 for the
        a's, 2 for the b's, as makeFromPajek does for two-mode files), ready for
        bipartiteLayout(kind), project(kind, 1) or nestedness(kind): a null model
        for affiliation networks such as the Southern Women (makeSample("davis")).

        Arguments:
            n1      how many a nodes
            n2      how many b nodes
            m       how many distinct edges, each joining an a to a b chosen
                    uniformly at random
            p       instead of m: join every a-b pair independently with this
                    probability
            seed    random seed
            layout  true draws the two sides in two rows

        Example: makeRandomBipartite(20, 30, 60)"""
        n1, n2 = whole("makeRandomBipartite", n1=n1, n2=n2)
        if n1 < 1 or n2 < 1:
            raise GuessError("makeRandomBipartite: n1 and n2 should be at least 1")
        if (m is None) == (p is None):
            raise GuessError("makeRandomBipartite(n1, n2, m) or makeRandomBipartite(n1, n2, p=0.1): "
                             "give the number of edges or a probability, not both")
        if m is not None:
            (m,) = whole("makeRandomBipartite", m=m)
            if not 0 <= m <= n1 * n2:
                raise GuessError(f"makeRandomBipartite: m should be between 0 and {n1 * n2} (= n1 x n2)")
            cells = sorted(random.Random(seed).sample(range(n1 * n2), m))
        else:
            p = float(p)
            if not 0 <= p <= 1:
                raise GuessError("makeRandomBipartite: p is a probability between 0 and 1")
            cells = np.flatnonzero(np.random.default_rng(seed).random(n1 * n2) < p).tolist()
        edges = [(i // n2, n1 + i % n2) for i in cells]
        build("makeRandomBipartite", [f"a{i}" for i in range(n1)] + [f"b{j}" for j in range(n2)], edges, False,
              {"kind": [1] * n1 + [2] * n2})
        if layout:
            session.ns["bipartiteLayout"](session.graph.node_schema["kind"])

    @cmd
    def makeHierarchical(levels=3):
        """Builds the Ravasz-Barabasi deterministic hierarchical network (Ravasz &
        Barabasi 2003; ported from SNAP's GenBaraHierar), with 5^levels nodes:
        start from a module of 5 (a hub joined to a ring of 4), make 4 copies of
        it and link the outer nodes of the copies to the original hub; make 4
        copies of those 25, link the nodes that are outer at every level to the
        main hub; and so on. Degrees follow a power law, yet clustering stays
        high, and the clustering of a node falls with its degree as C(k) ~ 1/k:
        hubs join modules that aren't otherwise linked. Try plotScatter(degree,
        clustering). Fields: `module` (which 5-node module, 0, 1, ...) and
        `level` (0 for outer nodes, 1 for a module's hub, 2 for the hub of 25,
        ..., levels for the main hub nd0). Drawn as the paper's nested squares.

        Arguments:
            levels  how many levels, from 1 to 6 (15,625 nodes; default 3)"""
        (levels,) = whole("makeHierarchical", levels=levels)
        if not 1 <= levels <= 6:
            raise GuessError("makeHierarchical: levels should be between 1 and 6 (5^levels nodes)")
        N = 5 ** levels
        lev = []
        for i in range(N):
            k = 0
            while k < levels and (i // 5 ** k) % 5 == 0:
                k += 1
            lev.append(k)
        P = np.array([hierarchical_xy(i, levels) for i in range(N)])
        P = (P - P.min(0)) / (np.ptp(P, 0).max() or 1)
        build("makeHierarchical", [f"nd{i}" for i in range(N)], hierarchical(levels), False,
              {"module": [i // 5 for i in range(N)], "level": lev}, xy=P)

    @cmd
    def makeRandomRegular(n, k, seed=0, layout=True):
        """Makes a random network in which every node has exactly k neighbors (no
        self-loops or repeated edges), chosen at random among all such networks
        (SNAP's GenRndDegK; igraph's K_Regular). The null model with
        no degree variation at all: compare clustering or path lengths against
        it.

        Arguments:
            n       how many nodes
            k       how many neighbors each node has; n x k must be even
            seed    random seed
            layout  true lays the result out when it is small enough

        Example: makeRandomRegular(100, 4)"""
        n, k = whole("makeRandomRegular", n=n, k=k)
        if not 0 <= k < n:
            raise GuessError("makeRandomRegular: k should be between 0 and n - 1")
        if n * k % 2:
            raise GuessError(f"makeRandomRegular: n x k = {n * k} is odd; every edge has two ends, so it must be even")
        ig = igr.module()
        if ig is None:
            import networkx as nx
            edges = list(nx.random_regular_graph(k, n, seed=seed).edges())
        else:
            with igr._Seeded(seed):
                if 2 * k > n - 1:     # igraph's heuristic stalls on dense graphs: complement a sparse one
                    edges = ig.Graph.K_Regular(n, n - 1 - k).complementer(loops=False).get_edgelist()
                else:
                    edges = ig.Graph.K_Regular(n, k).get_edgelist()
        build("makeRandomRegular", [f"nd{i}" for i in range(n)], edges, False, layout=layout)

    @cmd
    def makeActivityDriven(n=100, steps=50, m=3, activity=(0.1, 0.5), seed=0, layout=True):
        """Makes a temporal network by the activity-driven model (Perra et
        al. 2012): every node has an activity a, drawn at random. At each
        step each node is active with probability a, and an active node
        makes contacts with m other nodes picked at random; contacts last
        one step. Each contact is an edge with its step in the field `time`
        (repeated contacts are parallel edges: simplify("sum") gives the
        aggregate network, slidingWindow(time, 1) the snapshots); the field
        `activity` holds each node's activity.

        Arguments:
            n         how many nodes
            steps     how many steps
            m         how many contacts an active node makes per step
            activity  the activities: (low, high) draws them uniformly in
                      that range, or a list gives one per node
            seed      random seed
            layout    true lays the result out when it is small enough

        Example: makeActivityDriven(100, 50, 3)"""
        n, steps, m = whole("makeActivityDriven", n=n, steps=steps, m=m)
        if not 0 <= m < n:
            raise GuessError("makeActivityDriven: m should be between 0 and n - 1")
        rnd = random.Random(seed)
        act = list(activity)
        if len(act) == 2 and n != 2:
            act = [rnd.uniform(float(act[0]), float(act[1])) for _ in range(n)]
        if len(act) != n or any(not 0 <= float(a) <= 1 for a in act):
            raise GuessError("makeActivityDriven: activity should be (low, high) or one number from 0 to 1 per node")
        edges, times = [], []
        for t in range(steps):
            for i in range(n):
                if rnd.random() < act[i]:
                    for j in rnd.sample(range(n - 1), m):
                        edges.append((i, j + (j >= i)))       # any node but i
                        times.append(t)
        build("makeActivityDriven", [f"nd{i}" for i in range(n)], edges, False, edge_fields={"time": times},
              layout=layout)
        f = session.graph.addNodeField("activity", DOUBLE, 0.0)
        for v, a in zip(session.graph._nodes_list(), act):
            f.set(v, float(a))

    @cmd
    def makeThredgeCorr(n, covariance=0.0, degree=8, seed=0, layout=True):
        """Makes a thresholded edge-correlation network, ThredgeCorr
        (Cantwell, St-Onge and Young 2020): every pair of nodes gets a
        standard normal weight a y + b (z_i + z_j), y fresh for the pair and
        z one per node, a = sqrt(1 - 2c), b = sqrt(c), so two pairs sharing
        a node have weights correlated by c; pairs above the cut giving
        mean degree `degree` become edges. c = 0 is an Erdos-Renyi graph;
        larger c gives more triangles and more varied degrees (and, near
        1/2, a dense core with many isolated nodes).

        Arguments:
            n           how many nodes
            covariance  c, from 0 to 0.5: the correlation of two pairs'
                        weights when they share a node
            degree      the mean degree the cut aims for
            seed        random seed
            layout      true lays the result out when it is small enough

        Example: makeThredgeCorr(250, covariance=0.25, degree=10)"""
        from .varnets import norm_ppf
        n, = whole("makeThredgeCorr", n=n)
        c = float(covariance)
        if not 0 <= c <= 0.5:
            raise GuessError("makeThredgeCorr: covariance should be from 0 to 0.5")
        if n < 2 or not 0 < float(degree) < n - 1:
            raise GuessError("makeThredgeCorr: degree should be above 0 and below n - 1")
        cut = float(norm_ppf(1 - float(degree) / (n - 1)))
        rng = np.random.default_rng(seed)
        z = rng.normal(size=n)
        a, b = math.sqrt(1 - 2 * c), math.sqrt(c)
        edges = []
        for i in range(n - 1):                     # row by row, so memory stays O(n)
            w = a * rng.normal(size=n - 1 - i) + b * (z[i] + z[i + 1:])
            edges.extend((i, int(j)) for j in i + 1 + np.nonzero(w > cut)[0])
        build("makeThredgeCorr", [f"nd{i}" for i in range(n)], edges, False, layout=layout)

    @cmd
    def makeUMAN(n, mutual=0.25, asymmetric=0.5, null=0.25, exact=False, seed=0, layout=True):
        """Makes a random directed network uniform given its dyad census, U|MAN
        (Holland & Leinhardt 1976; sna's rguman): each pair of nodes is tied
        both ways (mutual), one way (asymmetric, either way equally likely) or
        not at all (null). The null model for size, density and reciprocity
        together: compare with dyadCensus().

        Arguments:
            n         how many nodes
            mutual    the probability that a pair is mutual or, with
                      exact=true, how many mutual pairs (the three counts add
                      up to n (n - 1) / 2)
            asymmetric  the same for one-way pairs
            null      the same for untied pairs
            exact     true fixes the counts exactly
            seed      random seed
            layout    true lays the result out when it is small enough

        Example: makeUMAN(30, 0.1, 0.2, 0.7)"""
        from .snaextra import uman_edges
        n, = whole("makeUMAN", n=n)
        edges = uman_edges(n, mutual, asymmetric, null, bool(exact), np.random.default_rng(seed))
        build("makeUMAN", [f"nd{i}" for i in range(n)], edges, True, layout=layout)
