"""Measures and analyses as CMU CASOS's ORA offers them (Carley et al., ORA
User's Guide), written from the published definitions:

    opinionInfluence(opinion, susceptibility)   Friedkin & Johnsen (1999) opinion dynamics
    changePoints(series)                        CUSUM / Shewhart control chart (ORA's change detection; Page 1954)
    correspondenceAnalysis(side)                correspondence analysis of a two-mode network (Greenacre 1984)
    kCloseness(k)                               closeness counting only the nodes within k steps
    immediateImpact(nodes)                      network measures before and after removing nodes
    fitDistribution(field)                      power law vs lognormal vs exponential (Clauset, Shalizi & Newman 2009)
    ksTest(field, other)                        two-sample Kolmogorov-Smirnov test
    modularityVitality(field)                   change in modularity without each node (Magelinski et al. 2021)
    boundarySpanners(field)                     nodes that are their group's only tie to another group
    superFriends(min)                           strong reciprocated ties per node
    oraStats(level)                             span of control, speeds, levels; reciprocal/pooled/sequential/skip/lateral link shares

Node fields computed on first use:

    radiality, integration   Valente & Foreman (1998), from out- and in-distances
    is_interlocker, is_radial  ORA: triangle count above mean + 1 sd / below mean - 1 sd

networkx (BSD) is used for betweenness and clustering; the rest is numpy.
"""
import math
import random

import numpy as np

from . import igr
from .algorithms import _nx
from .egostats import _adj, _hops
from .model import DOUBLE, INT, NODE, GuessError, Node, as_field, elements_of
from .structure import _undirected
from .twomode import two_mode, weight_of


# ---- computed node fields ---------------------------------------------------

def _rd(graph, mode):
    """Valente & Foreman: sum over the reachable others of (diameter + 1 - d), / (n - 1)."""
    from . import ergmkernel
    nodes, a, b = ergmkernel.graph_arcs(graph, mode)
    r = ergmkernel.paths_sweep(len(nodes), a, b)
    if r is not None:
        reach, tot, far, _ = r
        diam = int(far.max()) if len(nodes) else 0
        n1 = max(len(nodes) - 1, 1)
        return {v: int(k * (diam + 1) - t) / n1 for v, k, t in zip(nodes, reach.tolist(), tot.tolist())}
    nb = _adj(graph, mode)
    dist = {v: _hops(nb, v) for v in nb}
    diam = max((max(d.values()) for d in dist.values()), default=0)
    n1 = max(len(nb) - 1, 1)
    return {v: sum(diam + 1 - x for x in d.values() if x > 0) / n1 for v, d in dist.items()}


def _triad_roles(graph):
    from .analysis import _triangles
    t = _triangles(graph)[0]
    x = np.array(list(t.values()), float)
    mu, sd = (float(x.mean()), float(x.std())) if len(x) else (0.0, 0.0)
    return ({v: int(c > mu + sd) for v, c in t.items()}, INT), ({v: int(c < mu - sd) for v, c in t.items()}, INT)


LAZY = {"radiality": lambda g: _rd(g, "out"), "integration": lambda g: _rd(g, "in"),
        # is_: plain "radial" is too common a name (scripts define radial() functions)
        "is_interlocker": lambda g: _triad_roles(g)[0], "is_radial": lambda g: _triad_roles(g)[1]}


# ---- helpers ----------------------------------------------------------------

def _numbers(xs, what):
    out = [float(v) for v in xs if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
    if not out:
        raise GuessError(f"{what}: no numbers")
    return out


def _net(G):
    """Whole-network measures of a networkx graph (undirected)."""
    nx = _nx()
    n, m = G.number_of_nodes(), G.number_of_edges()
    comps = list(nx.connected_components(G)) if n else []
    D = igr.distance_matrix(G) if n else np.zeros((0, 0))
    hop = D[np.isfinite(D) & (D > 0)]
    tot, cnt, diam = float(hop.sum()), int(hop.size), (int(hop.max()) if hop.size else 0)
    degs = [d for _, d in G.degree()]
    bc = list(igr.nx_betweenness(G, normalized=True).values()) if n else []
    return {"nodes": n, "edges": m, "density": 2 * m / (n * (n - 1)) if n > 1 else 0.0,
            "components": len(comps), "largest share": max(map(len, comps)) / n if n else 0.0,
            "average distance": tot / cnt if cnt else None, "diameter": diam,
            "clustering": igr.average_clustering(G) if n else 0.0,
            # Freeman: sum(max - x) over its value on a star
            "degree centralization": sum(max(degs) - d for d in degs) / ((n - 1) * (n - 2)) if n > 2 else 0.0,
            "betweenness centralization": sum(max(bc) - b for b in bc) / (n - 1) if n > 2 else 0.0}


def _lognormal_fit(x, x0):
    """Lognormal truncated at x0, by Nelder-Mead on (mu, log sigma)."""
    lx = np.log(x)

    def nll(p):
        mu, s = p[0], math.exp(p[1])
        tail = 0.5 * math.erfc((math.log(x0) - mu) / (s * math.sqrt(2)))
        if tail <= 1e-300:
            return 1e300
        return float(np.sum(lx + math.log(s) + 0.5 * math.log(2 * math.pi) + (lx - mu) ** 2 / (2 * s * s))
                     + len(x) * math.log(tail))
    pts = [np.array([lx.mean(), math.log(lx.std() or 1.0)])]
    pts += [pts[0] + d for d in (np.array([0.5, 0.0]), np.array([0.0, 0.5]))]
    for _ in range(400):
        pts.sort(key=nll)
        best, worst = pts[0], pts[-1]
        c = (pts[0] + pts[1]) / 2
        r = c + (c - worst)
        if nll(r) < nll(best):
            e = c + 2 * (c - worst)
            pts[-1] = e if nll(e) < nll(r) else r
        elif nll(r) < nll(pts[1]):
            pts[-1] = r
        else:
            k = c + 0.5 * (worst - c)
            if nll(k) < nll(worst):
                pts[-1] = k
            else:
                pts = [best] + [best + 0.5 * (p - best) for p in pts[1:]]
        if max(abs(nll(p) - nll(best)) for p in pts) < 1e-10:
            break
    mu, s = pts[0][0], math.exp(pts[0][1])
    tail = 0.5 * math.erfc((math.log(x0) - mu) / (s * math.sqrt(2)))
    per = -lx - math.log(s) - 0.5 * math.log(2 * math.pi) - (lx - mu) ** 2 / (2 * s * s) - math.log(tail)
    return float(mu), float(s), per


def _ks_p(d, n, m):
    """Asymptotic p-value of the two-sample KS statistic (Numerical Recipes 14.3)."""
    en = math.sqrt(n * m / (n + m))
    lam = (en + 0.12 + 0.11 / en) * d
    if lam < 1e-3:
        return 1.0
    p = 2 * sum((-1) ** (j - 1) * math.exp(-2 * j * j * lam * lam) for j in range(1, 101))
    return min(max(p, 0.0), 1.0)


# ---- commands ---------------------------------------------------------------

def _influence_weights(W):
    """DeGroot influence weights: the left unit eigenvector of row-stochastic
    W (pi W = pi, sum 1), or (None, why) unless W's graph is strongly connected
    and aperiodic (then every opinion converges to pi . x0)."""
    n = len(W)
    out = [np.flatnonzero(W[i] > 0) for i in range(n)]
    level = [-1] * n
    level[0], queue = 0, [0]
    for v in queue:
        for w in out[v]:
            if level[w] < 0:
                level[w] = level[v] + 1
                queue.append(w)
    if len(queue) < n or not _reaches_all(W.T > 0):
        return None, "the listening graph is not strongly connected"
    period = 0
    for v in range(n):
        for w in out[v]:
            period = math.gcd(period, level[v] + 1 - level[w])
    if period != 1:
        return None, f"the listening graph is periodic (period {period}): opinions oscillate"
    M = W.T - np.eye(n)
    M[-1] = 1.0
    rhs = np.zeros(n)
    rhs[-1] = 1.0
    return np.linalg.solve(M, rhs), None


def _reaches_all(R):
    seen, queue = {0}, [0]
    for v in queue:
        for w in np.flatnonzero(R[v]):
            if w not in seen:
                seen.add(int(w))
                queue.append(int(w))
    return len(seen) == len(R)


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

    def node_values(field, nodes, what):
        f = as_field(g(), field, what, (NODE,))
        return f, {v: f.get(v) for v in nodes}

    @cmd
    def opinionInfluence(opinion, susceptibility=0.5, mode="in", weight=None, steps=None, name=None, show=True):
        """Settles opinions by Friedkin & Johnsen's (1999) model, as ORA's belief
        propagation: each round every node takes a mix of its neighbors' current
        opinions and its own starting one, x = A W x + (1 - A) x0. W averages the
        neighbors (row-normalized, by weight if given); A is the susceptibility.
        Nodes with no one to listen to keep their opinion. Runs to convergence,
        or exactly `steps` rounds (then .trajectory has each round's values).
        Returns the settled opinions, with .rounds and .converged. With
        susceptibility 1 everywhere (DeGroot) the result also has .weights,
        each node's influence on the consensus (the left unit eigenvector of
        W, summing to 1), and .consensus, the weighted sum of the starting
        opinions everyone ends at; these need the listening graph to be
        strongly connected and aperiodic, else they are None and .note says
        why.
            opinionInfluence(score, 0.8)
            opinionInfluence(score, stubborn, mode="both")
            opinionInfluence(score, 0.9, steps=10)     # ten rounds, plotted

        Arguments:
            opinion         the numeric node field of starting opinions
            susceptibility  a number from 0 (never moves: keeps x0) to 1 (only
                            listens: plain averaging, DeGroot), or a node field of
                            such numbers (default 0.5)
            mode            whom a node listens to: "in", those with ties to it
                            (undirected ties count both ways); "out", those it
                            points to; "both"
            weight          an edge field weighting the neighbors (default: equal)
            steps           run exactly this many rounds (default: until the
                            opinions settle)
            name            the node field for the result (default: the opinion
                            field's name + "_settled")
            show            with steps, true plots each round for up to 30 nodes"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("the graph has no nodes")
        f, vals = node_values(opinion, nodes, "opinionInfluence")
        if any(not isinstance(x, (int, float)) or isinstance(x, bool) for x in vals.values()):
            raise GuessError(f"opinionInfluence: every node needs a number in {f.name}")
        idx = {v: i for i, v in enumerate(nodes)}
        n = len(nodes)
        if isinstance(susceptibility, (int, float)) and not isinstance(susceptibility, bool):
            a = np.full(n, float(susceptibility))
        else:
            fs, sv = node_values(susceptibility, nodes, "opinionInfluence")
            a = np.array([float(sv[v]) if isinstance(sv[v], (int, float)) else 0.0 for v in nodes])
        if (a < 0).any() or (a > 1).any():
            raise GuessError("susceptibility should be between 0 and 1")
        _adj(gr, mode)                        # validates mode
        w = weight_of(gr, weight)
        W = np.zeros((n, n))
        for e in gr._edges_list():
            s, t = idx[e._n1], idx[e._n2]
            if s == t:
                continue
            if not e._directed or mode in ("in", "both"):
                W[t, s] += w(e)                # t listens to s
            if not e._directed or mode in ("out", "both"):
                W[s, t] += w(e)
        rs = W.sum(1)
        for i in np.flatnonzero(rs <= 0):
            W[i, i], rs[i] = 1.0, 1.0
        W /= rs[:, None]
        x0 = np.array([float(vals[v]) for v in nodes])
        x, traj, converged, r = x0.copy(), [x0.copy()], False, 0
        limit = int(steps) if steps is not None else 10000
        for r in range(1, limit + 1):
            nxt = a * (W @ x) + (1 - a) * x0
            done = float(np.max(np.abs(nxt - x))) < 1e-10
            x = nxt
            if steps is not None:
                traj.append(x.copy())
            elif done:
                converged = True
                break
        if steps is None and not converged:
            print("opinionInfluence: opinions did not settle (they oscillate; try a susceptibility below 1)")
        out = store({v: float(x[i]) for v, i in idx.items()}, name or f"{f.name}_settled")
        out.rounds, out.converged = r, converged
        out.weights = out.consensus = out.note = None
        if (a == 1).all():
            pi, out.note = _influence_weights(W)
            if pi is not None:
                out.weights = {v: float(pi[i]) for v, i in idx.items()}
                out.consensus = float(pi @ x0)
            else:
                print(f"opinionInfluence: no influence weights: {out.note}")
        if steps is not None:
            out.trajectory = [{v: float(t[i]) for v, i in idx.items()} for t in traj]
            if show and n <= 30:
                session.ns["plotLine"]({v._name: [(k, float(t[idx[v]])) for k, t in enumerate(traj)] for v in nodes},
                                       title="Opinions", xlabel="round", ylabel=f.name)
        return out

    @cmd
    def changePoints(series, column=None, baseline=None, k=0.5, h=None, method="cusum", show=True):
        """Finds when a measure over time changed, as ORA's change detection does:
        it takes the mean and standard deviation of the first `baseline` values
        and flags the points that stray from them. Plots the series with the
        flagged points marked and returns {"change": x of the first flagged point
        (None: no change), "index", "flags": every flagged x, "mean", "sd"}.
            changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
            changePoints(statsOverTime(year, show=false), "density")
            changePoints(values, method="shewhart", baseline=10)

        Arguments:
            series    a list of numbers, of (x, y) pairs, or a table such as
                      statsOverTime's
            column    for a table: the column to watch
            baseline  how many of the first values set the mean and standard
                      deviation (default: a third of them, at least 3)
            k         for "cusum": the standardized deviation ignored as noise
                      (default 0.5)
            h         the threshold: for "cusum" the sum that flags a point
                      (default 4), for "shewhart" the standard deviations from the
                      mean (default 3)
            method    "cusum" (Page 1954) adds up standardized deviations beyond
                      k in each direction and flags a point when either sum
                      passes h: small lasting shifts show up; "shewhart" flags a
                      single value more than h standard deviations from the mean:
                      sudden jumps
            show      true plots the series"""
        rows = getattr(series, "value", series)
        rows = list(rows)
        if rows and isinstance(rows[0], dict):
            if column is None or str(getattr(column, "name", column)) not in rows[0]:
                cols = [c for c in rows[0] if not c.startswith("_")]
                raise GuessError(f"changePoints: name the column to watch, one of {', '.join(cols)}")
            col, first = str(getattr(column, "name", column)), next(iter(rows[0]))
            pts = [(r[first], r[col]) for r in rows]
        elif rows and isinstance(rows[0], (list, tuple)):
            pts = [(p[0], p[1]) for p in rows]
        else:
            pts = list(enumerate(rows))
        ys = np.array(_numbers([p[1] for p in pts], "changePoints"))
        if len(ys) != len(pts):
            raise GuessError("changePoints: every value should be a number")
        b = int(baseline) if baseline is not None else max(3, len(ys) // 3)
        if b < 2 or b > len(ys):
            raise GuessError(f"baseline should be between 2 and {len(ys)} values")
        mu, sd = float(ys[:b].mean()), float(ys[:b].std(ddof=1))
        if sd == 0:
            print("changePoints: the baseline does not vary; using sd = 1")
        z = (ys - mu) / (sd or 1.0)
        method = str(method).lower()
        if method == "cusum":
            h = 4.0 if h is None else float(h)
            hi = lo = 0.0
            flags = []
            for i, zi in enumerate(z):
                hi, lo = max(0.0, hi + zi - float(k)), max(0.0, lo - zi - float(k))
                flags.append(hi > h or lo > h)
        elif method == "shewhart":
            h = 3.0 if h is None else float(h)
            flags = list(np.abs(z) > h)
        else:
            raise GuessError('method should be "cusum" or "shewhart"')
        hit = [i for i, f in enumerate(flags) if f]
        xs = [pts[i][0] for i in hit]
        if show:
            num = all(isinstance(p[0], (int, float)) for p in pts)
            xy = [(p[0] if num else i, y) for i, (p, y) in enumerate(zip(pts, ys))]
            data = {"value": xy}
            if hit:
                data["flagged"] = [xy[i] for i in hit]
            session.ns["plotLine"](data, title="Change detection", xlabel="time", ylabel="value",
                                   dots=True, highlight=["flagged"])
            print(f"{method}: first change at {xs[0]!r} ({len(hit)} points flagged)" if hit else
                  f"{method}: no change from the baseline mean {mu:.4g}")
        return {"change": xs[0] if hit else None, "index": hit[0] if hit else None, "flags": xs,
                "mean": mu, "sd": sd}

    @cmd
    def correspondenceAnalysis(field, rows=None, weight=None, name="ca", layout=False, dims=2, details=False):
        """Places both sides of a two-mode network on the same map (Greenacre 1984;
        ORA's Correspondence Analysis): rows and columns (the other side) that
        share ties sit close together, and the first axis is the strongest
        pattern in who goes with what. It is the SVD of the standardized
        residuals of the row x column table. Coordinates (principal) go in
        <name>1, <name>2, ... (nodes with no ties get none). Prints each axis's
        share of the inertia (how much of the pattern it shows) and returns the
        fields; with details=true returns a dict as R's ca package reports it.
            correspondenceAnalysis(kind)
            correspondenceAnalysis(kind, layout=true)    # also draw it
            correspondenceAnalysis(kind, dims=4, details=true)

        Arguments:
            field    the node field saying which side each node is on
            rows     the value of field that marks the row side (default: its
                     first value)
            weight   an edge field that counts ties by weight (default: each tie 1)
            name     the prefix of the coordinate fields (default ca: ca1, ca2)
            layout   true also places the nodes at their coordinates (the first two)
            dims     how many axes to keep (default 2)
            details  true returns {"fields", "eigenvalues" (every axis's
                     principal inertia), "shares", "inertia" (their total),
                     "chisq" (the table's chi-square, total x inertia), "df",
                     "mass" ({node: share of the ties}), "contributions"
                     ({node: [share of each kept axis's inertia]}), "cos2"
                     ({node: [share of the node's inertia on each kept axis]})}"""
        gr = g()
        R, C, M, f, side = two_mode(gr, field, rows, weight, "correspondenceAnalysis")
        rk, ck = M.sum(1) > 0, M.sum(0) > 0
        R, C, M = [v for v, ok in zip(R, rk) if ok], [v for v, ok in zip(C, ck) if ok], M[rk][:, ck]
        if len(R) < 2 or len(C) < 2:
            raise GuessError("correspondenceAnalysis needs at least two tied nodes on each side")
        dims = int(dims)
        if dims < 1:
            raise GuessError("correspondenceAnalysis: dims should be at least 1")
        P = M / M.sum()
        r, c = P.sum(1), P.sum(0)
        S = (P - np.outer(r, c)) / np.sqrt(np.outer(r, c))
        U, s, Vt = np.linalg.svd(S, full_matrices=False)
        s = s[:min(len(R), len(C)) - 1]                       # the last singular value is 0 by construction
        U, Vt = U[:, :len(s)], Vt[:len(s)]
        Fall = U * s / np.sqrt(r)[:, None]                    # principal coordinates on every axis
        Gall = Vt.T * s / np.sqrt(c)[:, None]
        F = np.zeros((len(R), dims))
        G = np.zeros((len(C), dims))
        k = min(dims, len(s))
        F[:, :k], G[:, :k] = Fall[:, :k], Gall[:, :k]
        out = []
        for d in range(dims):
            fd = gr.addNodeField(f"{name}{d + 1}", DOUBLE, None)
            for v, x in list(zip(R, F[:, d])) + list(zip(C, G[:, d])):
                fd.set(v, float(x))
            out.append(fd)
        eig = s ** 2
        inertia = float(eig.sum()) or 1.0
        print(", ".join(f"{name}{d + 1}: {100 * (eig[d] if d < len(eig) else 0) / inertia:.0f}%" for d in range(dims)) +
              f" of the inertia ({f.name} = {side!r} are the rows)")
        if layout:
            session.ns["scatterLayout"](out[0], out[min(1, dims - 1)])
        if not details:
            return out
        nodes = R + C
        mass = np.concatenate([r, c])
        X, Xall = np.vstack([F, G]), np.vstack([Fall, Gall])
        lam = np.concatenate([eig, np.zeros(max(0, dims - len(eig)))])[:dims]
        with np.errstate(invalid="ignore", divide="ignore"):
            ctr = np.where(lam > 0, mass[:, None] * X ** 2 / lam, 0.0)
            dist2 = (Xall ** 2).sum(1)
            cos2 = np.where(dist2[:, None] > 0, X ** 2 / dist2[:, None], 0.0)
        return {"fields": out, "eigenvalues": eig.tolist(), "shares": (eig / inertia).tolist(),
                "inertia": float(eig.sum()), "chisq": float(M.sum() * eig.sum()),
                "df": (len(R) - 1) * (len(C) - 1),
                "mass": dict(zip(nodes, mass.tolist())),
                "contributions": {v: x.tolist() for v, x in zip(nodes, ctr)},
                "cos2": {v: x.tolist() for v, x in zip(nodes, cos2)}}

    @cmd
    def kCloseness(k=2, mode="out", name="kcloseness"):
        """Closeness counting only the nodes within k steps (radius-limited
        closeness): with r of the n - 1 other nodes within k steps at total
        distance s, it is (r / (n - 1)) x (r / s), so a node close to many nodes
        nearby scores high, and the graph beyond k steps does not matter. Stored
        and returned.
            kCloseness(2)
            highest(kcloseness, 5)

        Arguments:
            k     how many steps out to count (default 2)
            mode  "out" follows directed edges forwards, "in" backwards, "both"
                  either way (as reachCentrality)
            name  the node field to store it in (default kcloseness)"""
        k = int(k)
        if k < 1:
            raise GuessError("k should be at least 1")
        nb = _adj(g(), mode)
        n1 = max(len(nb) - 1, 1)
        out = {}
        for v in nb:
            d = [x for x in _hops(nb, v, k).values() if x > 0]
            out[v] = (len(d) / n1) * (len(d) / sum(d)) if d else 0.0
        return store(out, name)

    @cmd
    def immediateImpact(nodes, trials=20, seed=0, perNode=False):
        """Measures the whole network with and without the given nodes (ORA's
        immediate impact: what is lost if they leave), on a copy; the graph is
        not changed. Measures: nodes, edges, density, components, largest share
        (of the nodes left), average distance (between connected pairs),
        diameter, clustering, and Freeman's degree and betweenness
        centralization. Direction is ignored. Returns a table: measure, before,
        after, change.
            immediateImpact([v1])
            immediateImpact(dept == "IT")
            immediateImpact(3, trials=50)      # 3 random nodes, averaged over 50 draws

        Arguments:
            nodes    the nodes to remove, or a number to remove that many random
                     nodes, giving the mean after and its spread (sd), to compare
                     a chosen set with chance
            trials   for a number: how many random draws (default 20)
            seed     for a number: random seed
            perNode  true also stores, per remaining node, the change in degree
                     and betweenness in impact_degree and impact_betweenness"""
        nx = _nx()
        G = _undirected(g())
        before = _net(G)
        if isinstance(nodes, int) and not isinstance(nodes, bool):
            if not 0 < nodes < len(G):
                raise GuessError(f"remove between 1 and {len(G) - 1} random nodes")
            rng = random.Random(seed)
            pool = list(G.nodes())
            runs = []
            for _ in range(max(1, int(trials))):
                H = G.copy()
                H.remove_nodes_from(rng.sample(pool, nodes))
                runs.append(_net(H))
            gone = None
        else:
            gone = node_list(nodes, "immediateImpact")
            H = G.copy()
            H.remove_nodes_from(gone)
            runs = [_net(H)]
        rows = []
        for key, b in before.items():
            vals = [r[key] for r in runs if r[key] is not None]
            a = float(np.mean(vals)) if vals else None
            row = {"measure": key, "before": b, "after": a,
                   "change": (a - b) if a is not None and b is not None else None}
            if gone is None:
                row["sd"] = float(np.std(vals)) if vals else None
            rows.append(row)
        if perNode and gone is not None:
            b0, b1 = igr.nx_betweenness(G), igr.nx_betweenness(H)
            store({v: (H.degree(v) - G.degree(v)) if v in H else None for v in G}, "impact_degree", INT)
            store({v: (b1[v] - b0[v]) if v in H else None for v in G}, "impact_betweenness")
        return table(rows)

    @cmd
    def fitDistribution(field="degree", xmin=None):
        """Fits a power law, a lognormal and an exponential to some values from xmin
        up, by maximum likelihood, and compares each pair by Vuong's
        log-likelihood ratio test, as Clauset, Shalizi & Newman (2009)
        recommend: R > 0 favors the first, and p says whether the difference
        could be chance (p > 0.1: the data can't tell them apart). Whole numbers
        are fitted as continuous values from xmin - 1/2 (their approximation).
        Returns {"xmin", "n", "powerlaw": {"alpha", "loglik"}, "lognormal":
        {"mu", "sigma", "loglik"}, "exponential": {"rate", "loglik"}, "compare":
        [{"pair", "R", "p", "favors"}, ...]}.
            fitDistribution(degree)
            fitDistribution(strength, xmin=2)

        Arguments:
            field  a numeric node field, or a list of numbers (default degree)
            xmin   the smallest value fitted (default: chosen as fitPowerLaw does)"""
        if isinstance(field, (list, tuple)):
            raw, fname = list(field), "values"
        else:
            f = as_field(g(), field, "fitDistribution", (NODE,))
            raw, fname = [f.get(v) for v in g()._nodes_list()], f.name
        vals = np.array([v for v in _numbers(raw, "fitDistribution") if v > 0])
        if xmin is None:
            xmin = session.ns["fitPowerLaw"](list(vals))["kmin"]
        xmin = float(xmin)
        x = vals[vals >= xmin]
        if len(x) < 5:
            raise GuessError(f"{fname}: fewer than 5 values at or above xmin = {xmin:g}")
        x0 = xmin - 0.5 if all(float(v).is_integer() for v in x) and xmin >= 1 else xmin
        if x0 <= 0:
            raise GuessError("xmin should be above 0")
        n = len(x)
        alpha = 1 + n / float(np.log(x / x0).sum())
        pl = math.log(alpha - 1) - math.log(x0) - alpha * np.log(x / x0)
        rate = 1 / float((x - x0).mean())
        ex = math.log(rate) - rate * (x - x0)
        mu, sigma, ln = _lognormal_fit(x, x0)
        per = {"powerlaw": pl, "lognormal": ln, "exponential": ex}
        out = {"xmin": xmin, "n": n,
               "powerlaw": {"alpha": alpha, "loglik": float(pl.sum())},
               "lognormal": {"mu": mu, "sigma": sigma, "loglik": float(ln.sum())},
               "exponential": {"rate": rate, "loglik": float(ex.sum())}, "compare": []}
        for a, b in (("powerlaw", "lognormal"), ("powerlaw", "exponential"), ("lognormal", "exponential")):
            d = per[a] - per[b]
            R, s = float(d.sum()), float(d.std())
            p = math.erfc(abs(R) / (s * math.sqrt(2 * n))) if s > 0 else 1.0
            out["compare"].append({"pair": f"{a} vs {b}", "R": R, "p": p,
                                   "favors": (a if R > 0 else b) if p < 0.1 else "neither"})
        for c in out["compare"]:
            print(f"{c['pair']}: R = {c['R']:.3g}, p = {c['p']:.3g} -> {c['favors']}")
        return out

    @cmd
    def ksTest(field, other, nodes=None):
        """Asks whether a node field has the same distribution in two samples, by
        the two-sample Kolmogorov-Smirnov test: D is the largest gap between
        their cumulative distributions, p (asymptotic) how often two samples from
        one distribution differ that much. Returns {"D", "p", "n1", "n2"}.
            ksTest(degree, "other graph")
            ksTest(degree, dept == "B", nodes=dept == "A")
            ksTest([1, 2, 3, 4], [2, 3, 4, 5])

        Arguments:
            field  the node field (or a list of numbers) for the first sample
            other  the second sample: the name of another graph of the session
                   (same field there; degree, indegree and outdegree are counted
                   from its edges), a set of nodes, or a list of numbers
            nodes  limits the first sample to these nodes, so two groups can be
                   compared (default: all nodes)"""
        gr = g()
        if isinstance(field, (list, tuple)) and all(isinstance(v, (int, float)) for v in field):
            a, fname = list(field), None
        else:
            f = as_field(gr, field, "ksTest", (NODE,))
            fname = f.name
            a = [f.get(v) for v in (gr._nodes_list() if nodes is None else node_list(nodes, "ksTest"))]
        ws = getattr(session, "workspaces", None)
        if isinstance(other, str) and other not in gr._nodes:
            if ws is None or other not in ws["stored"]:
                names = list(ws["stored"]) if ws else []
                raise GuessError(f"no other graph {other!r} (graphs: {', '.join(map(repr, names)) or 'only this one'})")
            if fname is None:
                raise GuessError("ksTest: name a node field to compare with another graph")
            data = ws["stored"][other]
            alive = [x for x in data["nodes"] if x.get("alive", True)]
            if fname in ("degree", "indegree", "outdegree", "totaldegree"):
                deg = {i: [0, 0] for i, x in enumerate(data["nodes"])}
                for e in data["edges"]:
                    if e.get("alive", True):
                        deg[e["s"]][0] += 1
                        deg[e["t"]][1] += 1
                pick = {"indegree": lambda d: d[1], "outdegree": lambda d: d[0]}.get(fname, sum)
                b = [pick(deg[i]) for i, x in enumerate(data["nodes"]) if x.get("alive", True)]
            else:
                b = [(x.get("vals") or {}).get(fname) for x in alive]
        elif isinstance(other, (list, tuple)) and all(isinstance(v, (int, float)) for v in other):
            b = list(other)
        else:
            if fname is None:
                raise GuessError("ksTest: name a node field to compare node sets")
            b = [f.get(v) for v in node_list(other, "ksTest")]
        x, y = np.sort(_numbers(a, "ksTest")), np.sort(_numbers(b, "ksTest"))
        grid = np.concatenate([x, y])
        D = float(np.max(np.abs(np.searchsorted(x, grid, "right") / len(x) -
                                np.searchsorted(y, grid, "right") / len(y))))
        return {"D": D, "p": _ks_p(D, len(x), len(y)), "n1": len(x), "n2": len(y)}

    @cmd
    def modularityVitality(field, weight=None, name="vitality"):
        """How much each node adds to the modularity of a grouping (Magelinski,
        Bartulovic & Carley 2021, ORA's hub and bridge modularity vitality):
        modularity with the node minus modularity without it (and its ties), the
        grouping unchanged. Positive: a hub that holds its group together;
        negative: a bridge whose ties cross groups (removing it makes the groups
        clearer). Direction is ignored. Stored and returned, with .modularity.
            modularityVitality(dept)
            lowest(vitality, 5)        # the strongest bridges

        Arguments:
            field   the node field of groups
            weight  an edge field of tie weights (default: each tie 1)
            name    the node field to store it in (default vitality)"""
        gr = g()
        f = as_field(gr, field, "modularityVitality", (NODE,))
        w = weight_of(gr, weight)
        nodes = gr._nodes_list()
        grp = {v: f.get(v) for v in nodes}
        strength = dict.fromkeys(nodes, 0.0)
        into = {v: {} for v in nodes}           # weight from v into each group
        L, D = {}, {}
        m = 0.0
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is b:
                continue
            x = w(e)
            m += x
            strength[a] += x
            strength[b] += x
            into[a][grp[b]] = into[a].get(grp[b], 0.0) + x
            into[b][grp[a]] = into[b].get(grp[a], 0.0) + x
            if grp[a] == grp[b]:
                L[grp[a]] = L.get(grp[a], 0.0) + x
        for v in nodes:
            D[grp[v]] = D.get(grp[v], 0.0) + strength[v]
        if m <= 0:
            raise GuessError("modularityVitality needs some edges")

        def q(L, D, m):
            return sum(L.get(c, 0.0) / m - (D[c] / (2 * m)) ** 2 for c in D) if m > 0 else 0.0
        Q = q(L, D, m)
        out = {}
        for v in nodes:
            c = grp[v]
            L2, D2 = dict(L), dict(D)
            L2[c] = L.get(c, 0.0) - into[v].get(c, 0.0)
            D2[c] = D[c] - strength[v] - into[v].get(c, 0.0)
            for c2, x in into[v].items():
                if c2 != c:
                    D2[c2] -= x
            out[v] = Q - q(L2, D2, m - strength[v])
        res = store(out, name)
        res.modularity = Q
        return res

    @cmd
    def boundarySpanners(field, name="spanner"):
        """Finds ORA's boundary spanners: nodes that are their group's only tie to
        some other group, so the two groups lose touch without them. Stores the
        number of groups each node alone connects its group to (0 for most
        nodes) and returns the spanners. Direction is ignored.
            boundarySpanners(dept)
            spanner >> color

        Arguments:
            field  the node field of groups
            name   the node field to store the count in (default spanner)"""
        gr = g()
        f = as_field(gr, field, "boundarySpanners", (NODE,))
        links = {}                               # (own group, other group) -> members of own group with such a tie
        for v, nbrs in _adj(gr, "both").items():
            for w in nbrs:
                if f.get(v) != f.get(w):
                    links.setdefault((f.get(v), f.get(w)), set()).add(v)
        count = dict.fromkeys(gr._nodes_list(), 0)
        for members in links.values():
            if len(members) == 1:
                count[next(iter(members))] += 1
        store(count, name, INT)
        from .model import GSet
        return GSet([v for v, c in count.items() if c], "boundary spanners")

    @cmd
    def superFriends(min=1, weight=None, name="superfriends"):
        """Counts each node's super friends (ORA): others it has strong ties with in
        both directions. An undirected edge counts both ways. Stored and
        returned.
            superFriends()                 # reciprocated ties
            superFriends(5, weight=freq)   # at least 5 messages each way

        Arguments:
            min     how much each way must weigh (default 1)
            weight  an edge field of tie strengths (default: the number of edges)
            name    the node field to store the count in (default superfriends)"""
        gr = g()
        w = weight_of(gr, weight)
        tie = {}
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is b:
                continue
            tie[(a, b)] = tie.get((a, b), 0.0) + w(e)
            if not e._directed:
                tie[(b, a)] = tie.get((b, a), 0.0) + w(e)
        lo = float(min)
        count = dict.fromkeys(gr._nodes_list(), 0)
        for (a, b), x in tie.items():
            if x >= lo and tie.get((b, a), 0.0) >= lo:
                count[a] += 1
        return store(count, name, INT)

    @cmd
    def oraStats(level=None):
        """Gives ORA's measures of organizational architecture (Carley 2002, as
        defined in the ORA User's Guide). Ties are read as a binary matrix: an
        undirected edge is a tie each way.
          span of control   mean out-degree of the nodes with out-ties
          average speed     mean over ordered pairs of 1 / distance (0 if unreachable)
          network levels    the longest shortest path; minimum speed = 1 / it
          reciprocal links  share of ties (i, j) whose (j, i) is also a tie
          pooled links      share of ties (i, j) whose j has another incoming tie
          sequential links  share of ties that are neither reciprocal nor pooled
          skip links        share of ties (i, j) where j stays reachable from i
                            without that tie: the shortcuts in a chain of command
          interlockers, radials   nodes with many / few triangles (fields is_interlocker, is_radial)
        Distances follow directed edges. Returns a dict.
            oraStats()
            oraStats(dag_level)

        Arguments:
            level  a numeric node field (dagLevel() makes one) or a root node
                   (levels = distance from it): also gives lateral links, the
                   share of ties between two nodes on the same level (default:
                   none)"""
        gr = g()
        nb = _adj(gr, "out")
        n = len(nb)
        if n < 2:
            raise GuessError("oraStats needs at least two nodes")
        speed, far = 0.0, 0
        for v in nb:
            for x in _hops(nb, v).values():
                if x:
                    speed += 1.0 / x
                    far = max(far, x)
        ties = [(a, b) for a, s in nb.items() for b in s if a is not b]
        indeg = dict.fromkeys(nb, 0)
        for _a, b in ties:
            indeg[b] += 1
        recip = {(a, b) for a, b in ties if a in nb.get(b, ())}
        pooled = {(a, b) for a, b in ties if indeg[b] > 1}

        def skips(a, b):
            # shortcut: one search per tie, O(ties x size); fine for organizations, slow past ~10,000 ties
            seen, todo = {a}, [a]
            while todo:
                v = todo.pop()
                for w in nb[v]:
                    if (v, w) == (a, b) or w in seen:
                        continue
                    if w is b:
                        return True
                    seen.add(w)
                    todo.append(w)
            return False
        m = len(ties) or 1
        outs = [len(s) for s in nb.values() if s]
        res = {"span of control": sum(outs) / len(outs) if outs else 0.0,
               "average speed": speed / (n * (n - 1)), "network levels": far,
               "minimum speed": 1.0 / far if far else 0.0,
               "reciprocal links": len(recip) / m, "pooled links": len(pooled) / m,
               "sequential links": sum((t not in recip and t not in pooled) for t in ties) / m,
               "skip links": sum(skips(a, b) for a, b in ties) / m,
               **dict(zip(("interlockers", "radials"), (sum(r[0].values()) for r in _triad_roles(gr))))}
        if level is not None:
            if isinstance(level, Node):
                lv = _hops(nb, level)
                get = lv.get
            else:
                get = as_field(gr, level, "oraStats", (NODE,)).get
            same = [get(a) == get(b) for a, b in ties if get(a) is not None and get(b) is not None]
            res["lateral links"] = sum(same) / (len(same) or 1)
        return res
