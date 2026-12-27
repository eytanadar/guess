"""Exchangeable network models (Crane, Probabilistic Foundations of Statistical
Network Analysis, 2018):

    makeHollywood(edges, alpha, theta)   grow a network edge by edge (edge exchangeable, chapter 9.7)
    fitHollywood()                       maximum-likelihood alpha, theta for the current edges
    makeGraphon(n, W)                    a W-random graph (vertex exchangeable, chapter 6)
    estimateGraphon(k)                   sort-and-smooth block estimate of W (Chan & Airoldi 2014)
"""
import math
import random as _r

import numpy as np

from .model import DOUBLE, INT, Edge, GuessError, scatter_position, note


# ---- Hollywood model ------------------------------------------------------------

def _check_hollywood(alpha, theta):
    alpha, theta = float(alpha), float(theta)
    if not 0 <= alpha < 1:
        raise GuessError("Hollywood: alpha should be at least 0 and below 1 "
                         "(the finite-population regime alpha < 0 isn't supported)")
    if theta <= -alpha:
        raise GuessError("Hollywood: theta should be greater than -alpha")
    return alpha, theta


def hollywood_sequence(n, alpha, theta, seed=0):
    """n edges (s, t) of vertices 0, 1, ... in order of arrival, by the
    Hollywood process (Crane 2018, eq. 9.12)."""
    rnd = _r.Random(seed)
    v, d = 0, 0                  # vertices seen, endpoints drawn so far
    repeats = []                 # every endpoint but each vertex's first: picks i with weight degree_i - 1

    def draw():
        nonlocal v, d
        # existing i has weight degree_i - alpha = (degree_i - 1) + (1 - alpha); new has theta + alpha v
        if d == 0 or rnd.random() * (theta + d) < theta + alpha * v:
            i = v
            v += 1
        else:
            x = rnd.random() * (d - alpha * v)
            i = repeats[int(x)] if x < d - v else rnd.randrange(v)
            repeats.append(i)
        d += 1
        return i
    return [(draw(), draw()) for _ in range(int(n))]


def hollywood_loglik(alpha, theta, v, n, counts):
    """log Pr(Y_n = y; alpha, theta) by Crane (2018, eq. 9.13): v vertices, n
    edges, counts = {degree k: number of vertices N_k}. The theta factors that
    start both rising factorials cancel, so theta in (-alpha, 0] works too."""
    if v == 0:
        return 0.0
    if alpha * 1e8 > theta + 1:                    # sum_{j=1}^{v-1} log(theta + j alpha) by lgamma
        ll = (v - 1) * math.log(alpha) + math.lgamma(theta / alpha + v) - math.lgamma(theta / alpha + 1)
    else:                                          # alpha ~ 0: sum directly
        with np.errstate(divide="ignore"):
            ll = float(np.log(theta + alpha * np.arange(1, v)).sum())
    ll -= math.lgamma(theta + 2 * n) - math.lgamma(theta + 1)
    ll += sum(c * (math.lgamma(k - alpha) - math.lgamma(1 - alpha)) for k, c in counts.items())
    return ll


def _maximize(f, lo, hi, grid=25, iters=40):
    """argmax of f on [lo, hi]: a grid, then golden-section search around the best point."""
    xs = np.linspace(lo, hi, grid)
    ys = [f(x) for x in xs]
    b = int(np.nanargmax(ys))
    a, c = xs[max(b - 1, 0)], xs[min(b + 1, grid - 1)]
    g = (math.sqrt(5) - 1) / 2
    x1, x2 = c - g * (c - a), a + g * (c - a)
    f1, f2 = f(x1), f(x2)
    for _ in range(iters):
        if f1 >= f2:
            c, x2, f2 = x2, x1, f1
            x1 = c - g * (c - a)
            f1 = f(x1)
        else:
            a, x1, f1 = x1, x2, f2
            x2 = a + g * (c - a)
            f2 = f(x2)
    best = max([(ys[b], xs[b]), (f1, x1), (f2, x2)])
    return best[1], best[0]


class HollywoodFit(dict):
    """fitHollywood's result: alpha, theta, loglik, vertices, edges, exponent."""

    def predictNew(self, m):
        """The expected number of new vertices in the next m edges, from the
        fitted model and the current state (exact: the chance that an endpoint
        is new, (theta + alpha v) / (theta + d), is linear in v)."""
        a, t = self["alpha"], self["theta"]
        d, ev = 2 * self["edges"], float(self["vertices"])
        for _ in range(2 * int(m)):
            ev += (t + a * ev) / (t + d) if t + d > 0 else 1.0
            d += 1
        return ev - self["vertices"]


def fit_hollywood(v, n, counts):
    if n < 1:
        raise GuessError("fitHollywood: no edges to fit")

    def ll(a, s):
        return hollywood_loglik(a, math.exp(s) - a, v, n, counts)
    # theta = exp(s) - alpha keeps theta > -alpha; s spans theta + alpha from 1e-6 to 1e7
    lo, hi = math.log(1e-6), math.log(1e7)
    alpha, best = _maximize(lambda a: _maximize(lambda s: ll(a, s), lo, hi)[1], 0.0, 1 - 1e-6)
    s, best = _maximize(lambda s: ll(alpha, s), lo, hi)
    return HollywoodFit(alpha=float(alpha), theta=float(math.exp(s) - alpha), loglik=float(best),
                        vertices=v, edges=n, exponent=1 + float(alpha))


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def build(n, edges, directed, node_fields, edge_fields, label, layout):
        """Replace the graph: n nodes nd0.., edges (a, b), and fields {name: (type, values)}."""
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

    @cmd
    def makeHollywood(edges, alpha=0.5, theta=1.0, seed=0, layout=True):
        """Replaces the graph with a network grown one edge (one interaction: a
        call, an email, a film) at a time by the Hollywood process (Crane &
        Dempsey 2018; Crane 2018, section 9.7). Each end of a new edge, sender
        then receiver, is an existing node i with probability proportional to
        degree_i - alpha, or a new node with probability proportional to theta +
        alpha * (nodes so far). Edges point from sender to receiver; repeated
        pairs stay as parallel edges and a node may meet itself. The edge field
        `arrival` (1, 2, ...) is each edge's place in the sequence, so it can be
        replayed. fitHollywood() estimates alpha and theta back. (The book's
        finite-population regime, alpha < 0, isn't supported.)

        Arguments:
            edges   how many edges (interactions) to generate, at least 1
            alpha   0 <= alpha < 1 (default 0.5): sets the power-law degree tail,
                    exponent 1 + alpha (sparse when alpha > 1/2)
            theta   more than -alpha (default 1): larger makes new nodes more
                    common early on
            seed    seed for the random generator (default 0)
            layout  true (default) lays out the new graph; false skips it

        Example: makeHollywood(500, alpha=0.5, theta=1)"""
        alpha, theta = _check_hollywood(alpha, theta)
        if int(edges) < 1:
            raise GuessError("makeHollywood: edges should be at least 1")
        seq = hollywood_sequence(int(edges), alpha, theta, seed)
        n = 1 + max(max(p) for p in seq)
        build(n, seq, True, {}, {"arrival": (INT, list(range(1, len(seq) + 1)))},
              f"makeHollywood (alpha={alpha:g}, theta={theta:g})", layout)

    @cmd
    def fitHollywood(edges=None):
        """Estimates the Hollywood model's alpha and theta by maximum likelihood
        (Crane 2018, eq. 9.13), treating the graph's edges as a sequence of
        interactions: every edge counts once, parallel edges included, a
        self-loop adds 2 to its node's degree, and only nodes with an edge
        count. The likelihood depends only on the number of nodes, of edges and
        of nodes of each degree. Returns a result with alpha, theta, loglik,
        vertices, edges and exponent (1 + alpha, the implied power-law degree
        exponent); fit.predictNew(m) gives the expected number of new nodes in
        the next m edges.

        Arguments:
            edges  fit only these edges (default: all edges)

        Example: fitHollywood(arrival <= 100)"""
        es = session.graph._edges_list() if edges is None else [e for e in edges if isinstance(e, Edge)]
        deg = {}
        for e in es:
            deg[e._n1] = deg.get(e._n1, 0) + 1
            deg[e._n2] = deg.get(e._n2, 0) + 1
        counts = {}
        for k in deg.values():
            counts[k] = counts.get(k, 0) + 1
        fit = fit_hollywood(len(deg), len(es), counts)
        print(f"Hollywood fit: alpha = {fit['alpha']:.4f}, theta = {fit['theta']:.4g} "
              f"(degree exponent {fit['exponent']:.3f}), log-likelihood {fit['loglik']:.2f}, "
              f"{fit['vertices']} nodes, {fit['edges']} edges")
        return fit

    # ---- graphons -----------------------------------------------------------------

    @cmd
    def makeGraphon(n, W, seed=0, layout=True):
        """Replaces the graph with a W-random graph (Crane 2018, chapter 6): each
        node i gets a latent u_i drawn uniformly from (0, 1), kept in the node
        field `latent_u`, and each pair i < j is joined with probability W(u_i,
        u_j). Undirected, no self-loops. Graphon models give dense graphs (edges
        grow like n^2). estimateGraphon() estimates W back.

        Arguments:
            n       number of nodes, at least 1
            W       the graphon: a function of two numbers (e.g. lambda x, y:
                    x * y); a k x k matrix of probabilities, a step function on k
                    equal blocks of (0, 1); or "ranked" (W = u v)
            seed    seed for the random generator (default 0)
            layout  true (default) lays out the new graph; false skips it

        Example: makeGraphon(200, lambda x, y: x * y)"""
        n = int(n)
        if n < 1:
            raise GuessError("makeGraphon: n should be at least 1")
        rng = np.random.default_rng(seed)
        u = rng.random(n)
        if isinstance(W, str):
            if W != "ranked":
                raise GuessError('makeGraphon: the preset is "ranked" (W = u v)')
            P = np.outer(u, u)
        elif callable(W):
            try:
                P = np.broadcast_to(np.asarray(W(u[:, None], u[None, :]), float), (n, n))
            except Exception:
                P = np.array([[W(float(a), float(b)) for b in u] for a in u], float)
        else:
            M = np.asarray(W, float)
            if M.ndim != 2 or M.shape[0] != M.shape[1]:
                raise GuessError("makeGraphon: W should be a function, a square matrix or \"ranked\"")
            b = np.minimum((u * len(M)).astype(int), len(M) - 1)
            P = M[b[:, None], b[None, :]]
        if np.any(~((P >= 0) & (P <= 1))):
            raise GuessError("makeGraphon: W's values are probabilities, between 0 and 1")
        hit = np.triu(rng.random((n, n)) < P, 1)
        build(n, list(zip(*[x.tolist() for x in np.nonzero(hit)])), False,
              {"latent_u": (DOUBLE, u.tolist())}, {}, "makeGraphon", layout)

    @cmd
    def estimateGraphon(k=None, show=True):
        """Estimates the graphon behind the graph by a simplified sort-and-smooth
        (Chan & Airoldi 2014): the nodes are put in order of degree (lowest
        first), the ordered adjacency matrix is cut into k x k equal blocks, and
        each block's density estimates W there. That works when nodes with
        different u have different expected degrees (W's row averages differ),
        the method's assumption. Returns the k x k matrix and stores each node's
        block in the node field `graphon_block`. As Crane (2018, chapter 6)
        stresses, graphon models imply dense graphs (a positive share of all
        pairs tied), which real large networks rarely are: use it for dense
        networks or for teaching. Edge direction, weights and repeats are
        ignored.

        Arguments:
            k     number of blocks per side (default: sqrt(n)/2, at least 2)
            show  true (default) draws the estimate as a matrix chart"""
        g = session.graph
        nodes = g._nodes_list()
        n = len(nodes)
        if n < 2:
            raise GuessError("estimateGraphon needs at least 2 nodes")
        k = max(2, round(math.sqrt(n) / 2)) if k is None else int(k)
        if not 1 <= k <= n:
            raise GuessError(f"estimateGraphon: k should be between 1 and {n}")
        idx = {v: i for i, v in enumerate(nodes)}
        A = np.zeros((n, n))
        for e in g._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                A[a, b] = A[b, a] = 1
        order = np.argsort(A.sum(1), kind="stable")
        block = np.empty(n, int)
        block[order] = np.arange(n) * k // n
        S = np.zeros((k, k))
        np.add.at(S, (block[:, None], block[None, :]), A)
        size = np.bincount(block, minlength=k).astype(float)
        pairs = np.outer(size, size) - np.diag(size)
        D = np.divide(S, pairs, out=np.zeros((k, k)), where=pairs > 0)
        f = g.addNodeField("graphon_block", INT, 0)
        for v, b in zip(nodes, block.tolist()):
            f.set(v, b)
        out = [[round(float(x), 4) for x in row] for row in D]
        if show:
            title = f"Graphon estimate ({k} x {k} blocks by degree)"
            session.chart_out({"type": "chart", "id": f"chart:matrix:{title}", "kind": "matrix", "title": title,
                               "xlabel": "", "ylabel": "", "items": [], "labels": [str(i) for i in range(k)],
                               "ids": [], "weighted": True, "numbers": k <= 12,
                               "cells": [[r, c, out[r][c], None] for r in range(k) for c in range(k) if out[r][c]]})
        return out
