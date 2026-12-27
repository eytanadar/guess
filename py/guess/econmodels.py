"""Economic network models, written from the papers:

    makeHybridGrowth(n)      Jackson & Rogers (2007), "Meeting strangers and
                             friends of friends": newcomers link to nodes met at
                             random and to the neighbours of those
    fitHybridGrowth()        their estimate of the random/network share from an
                             in-degree distribution
    greedyRoute()            Kleinberg (2000) decentralised search: pass the
                             message to the neighbour closest to the target
    financialContagion()     cascades of failures: Elliott, Golub & Jackson
                             (2014) cross-holdings, Eisenberg & Noe (2001)
                             clearing payments, Battiston et al. (2012) DebtRank

Edge convention for financialContagion: an edge u -> v with weight w means u
holds a claim of w on v (v owes u w).
"""
import math
import random as _random

import numpy as np

from .model import DOUBLE, INT, Field, GSet, GuessError, Node, NODE, as_field, elements_of, scatter_position, note

MODELS = ("egj", "eisenberg-noe", "debtrank")


class EconResult(dict):
    """A dict whose keys are also attributes, with a one-line summary."""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k) from None

    def __repr__(self):
        return f"<{self['summary']}>"


def hybrid_edges(n, m, share, rnd):
    """Jackson-Rogers growth: (edges newcomer -> found, birth step of each node)."""
    seed = m + 1
    out = [[j for j in range(seed) if j != i] for i in range(seed)]
    edges = [(i, j) for i in range(seed) for j in out[i]]
    mr_mean = share * m
    for new in range(seed, n):
        mr = int(mr_mean) + (1 if rnd.random() < mr_mean - int(mr_mean) else 0)
        mn = m - mr
        # with mr = 0 the newcomer still meets one node at random to search from, without linking to it
        met = rnd.sample(range(new), max(mr, 1))
        found = set(met[:mr])
        pool = sorted({w for u in met for w in out[u]} - found)
        found.update(rnd.sample(pool, min(mn, len(pool))))
        while len(found) < min(m, new):              # a short pool (rare): top up at random
            found.add(rnd.randrange(new))
        out.append(sorted(found))
        edges += [(new, t) for t in out[new]]
    return edges


def hybrid_fit(deg):
    """Jackson & Rogers's fit of r = m_r / m_n: the r whose curve
    log(1 - F(d)) = (1 + r) (log(d0 + r m) - log(d + r m)), m the mean degree
    and d0 the smallest, is closest (least squares) to the data's log share of
    degrees >= d. Returns (r, R^2, points [(d, P(D >= d))], m, d0)."""
    deg = np.sort(np.asarray(deg, float))
    m = float(deg.mean())
    if m <= 0 or len(set(deg)) < 3:
        raise GuessError("fitHybridGrowth needs degrees with at least three different values")
    d = np.unique(deg)
    y = np.log(1 - np.searchsorted(deg, d, "left") / len(deg))      # log P(D >= d)
    d0 = float(d[0])

    def sse(lr):
        r = math.exp(lr)
        return float(((y - (1 + r) * (np.log(d0 + r * m) - np.log(d + r * m))) ** 2).sum())

    # shortcut: regressing on log(d + r m) and solving slope = -(1 + r), as the paper does, has a
    # spurious root near r = 0 when d0 = 0; the curve itself has no free intercept, so fit it directly
    grid = np.linspace(math.log(1e-3), math.log(1e3), 300)
    k = int(np.argmin([sse(x) for x in grid]))
    lo, hi = grid[max(k - 1, 0)], grid[min(k + 1, len(grid) - 1)]
    for _ in range(60):                              # golden section around the grid's best
        a, b = hi - 0.618 * (hi - lo), lo + 0.618 * (hi - lo)
        if sse(a) < sse(b):
            hi = b
        else:
            lo = a
    lr = (lo + hi) / 2
    r2 = 1 - sse(lr) / float(((y - y.mean()) ** 2).sum())
    return math.exp(lr), r2, list(zip(d.tolist(), np.exp(y).tolist())), m, d0


def egj_cascade(C, p_before, p_after, theta, cost_share, integration):
    """Elliott-Golub-Jackson: C[i, j] share of j held by i. Returns (waves of
    indices, values before, threshold values, final values)."""
    n = len(p_before)
    if integration is not None:
        tot = C.sum(0)
        C = np.divide(C, tot, out=np.zeros_like(C), where=tot > 0) * float(integration)
    outside = 1 - C.sum(0)
    if (outside <= 0).any():
        raise GuessError("financialContagion: the shares held of a node add up to 1 or more; "
                         "give integration= (e.g. 0.33) to scale the exposures into shares")
    A = np.diag(outside) @ np.linalg.inv(np.eye(n) - C)
    v0 = A @ p_before
    thr = theta * v0
    beta = cost_share * thr                         # EGJ's example: failure costs half the threshold value
    failed = np.zeros(n, bool)
    waves = []
    while True:
        v = A @ (p_after - beta * failed)
        new = (v < thr - 1e-12) & ~failed
        if not new.any():
            return waves, v0, thr, v
        waves.append(np.nonzero(new)[0].tolist())
        failed |= new


def eisenberg_noe(L, e):
    """Clearing payments by the fictitious default algorithm. L[i, j]: i owes j.
    Returns (payments, total owed, round each node defaulted in, -1 none)."""
    n = len(e)
    pbar = L.sum(1)
    Pi = np.divide(L, pbar[:, None], out=np.zeros_like(L), where=pbar[:, None] > 0)
    e = np.maximum(e, 0)
    p = pbar.copy()
    when = np.full(n, -1)
    rnd = 0
    while True:
        D = (e + Pi.T @ p < pbar - 1e-9)
        new = D & (when < 0)
        if not new.any():
            return p, pbar, when
        when[new] = rnd
        N = ~D
        p = pbar.copy()
        # defaulters pay what they have: p_D = e_D + Pi_DD' p_D + Pi_ND' pbar_N
        M = np.eye(D.sum()) - Pi[np.ix_(D, D)].T
        p[D] = np.linalg.solve(M, e[D] + Pi[np.ix_(N, D)].T @ pbar[N])
        p = np.clip(p, 0, pbar)
        rnd += 1


def debtrank(W, h0, value):
    """Battiston et al. 2012, each node propagating once. W[i, j]: impact on i of
    j's distress (i's claim on j over i's equity, at most 1). Returns (h,
    step each node reached h = 1 (-1 never), DebtRank)."""
    n = len(h0)
    h = np.minimum(1.0, h0.astype(float))
    state = np.where(h > 0, 1, 0)                   # 0 undistressed, 1 distressed, 2 inactive
    vrel = value / value.sum() if value.sum() > 0 else np.full(n, 1 / n)
    full = np.where(h >= 1, 0, -1)
    step = 0
    while (state == 1).any():
        step += 1
        D = state == 1
        h_new = np.minimum(1.0, h + W[:, D] @ h[D])
        state = np.where(D, 2, np.where((state == 0) & (h_new > 0), 1, state))
        full[(h_new >= 1) & (full < 0)] = step
        h = h_new
    return h, full, float(h @ vrel - np.minimum(1.0, h0) @ vrel)


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def node_of(x):
        if isinstance(x, Node):
            return x
        if isinstance(x, str) and x in g()._nodes:
            return g()._nodes[x]
        raise GuessError(f"{x!r} isn't a node of this graph")

    @cmd
    def makeHybridGrowth(n, m=4, randomShare=0.5, seed=0, layout=True):
        """Replaces the graph with a directed network grown as in Jackson &
        Rogers (2007), "Meeting strangers and friends of friends": nodes arrive
        one at a time, and each newcomer meets m_r = randomShare x m existing
        nodes uniformly at random and m - m_r more among the nodes those link
        to (friends of friends), and links to all of them. randomShare = 1 gives
        near-exponential in-degrees; towards 0, meeting through links favours
        the well linked and the in-degrees approach a power law (preferential
        attachment). A fractional m_r is rounded up or down at random so it
        averages right; with m_r = 0 the newcomer still meets one node at random
        to search from, without linking to it. Growth starts from m + 1 nodes
        all linked to each other. The field `born` gives each node's and
        edge's arrival step, so revealUpTo(step) replays the growth.
            makeHybridGrowth(2000, m=4, randomShare=0.3)
            fitHybridGrowth()

        Arguments:
            n            how many nodes
            m            links each newcomer makes
            randomShare  the share of those made with nodes met at random (0 to
                         1); the rest go to their neighbours
            seed         random seed
            layout       false skips laying out the new network"""
        n, m, share = int(n), int(m), float(randomShare)
        if m < 1 or n <= m + 1:
            raise GuessError("makeHybridGrowth: need m >= 1 and n > m + 1")
        if not 0 <= share <= 1:
            raise GuessError("makeHybridGrowth: randomShare is between 0 and 1")
        edges = hybrid_edges(n, m, share, _random.Random(seed))
        born = [max(0, i - m) for i in range(n)]     # the seed nodes are step 0
        gr = g()
        gr.clear()
        nb, eb = gr.addNodeField("born", INT, 0), gr.addEdgeField("born", INT, 0)
        nodes = []
        for i in range(n):
            v = gr.addNode(f"nd{i}")
            v.label = f"nd{i}"
            v.x, v.y = scatter_position(v._name)
            nb.set(v, born[i])
            nodes.append(v)
        for a, b in edges:
            eb.set(gr.addEdge(nodes[a], nodes[b], True), born[a])
        session.scene()
        if layout:
            session.lay_out_generated(n)
        note(f"generated makeHybridGrowth: {n} nodes, {len(edges)} edges")

    @cmd
    def fitHybridGrowth(degree=None, show=True):
        """Estimates how a network grew in Jackson & Rogers's model
        (makeHybridGrowth): r, the ratio of links made at random to links made
        through neighbours, from the in-degree distribution, by their method.
        The model's distribution is F(d) = 1 - ((d0 + r m)/(d + r m))^(1 + r),
        m the mean degree and d0 the smallest; for each trial r, 1 - F(d) is
        compared with the data's share of nodes with in-degree at least d (on
        a log scale), and the r with the least squared error is kept (the
        paper solves for r by regression, which can also settle on a spurious
        r near 0). Returns {"r", "randomShare" (r / (1 + r)), "R2", "m",
        "d0"}. The formula is a mean-field approximation, so the estimate is
        rough: on simulated networks of 3000 nodes it ranks the shares
        correctly, reads a true share of 0 as about 0.1, 0.3 as 0.25, 0.5 as
        0.4, 0.8 as 0.75 and 1 as 0.95.
            fitHybridGrowth()
            fitHybridGrowth(indegree, show=false)

        Arguments:
            degree  the degrees: a node field or a list of numbers (default the
                    in-degree, or the degree of an undirected graph)
            show    true charts the data's and the fit's share of nodes with
                    in-degree at least d"""
        if isinstance(degree, (list, tuple)):
            vals = [float(x) for x in degree]
        else:
            gr = g()
            if degree is None:
                degree = "indegree" if any(e._directed for e in gr._edges_list()) else "degree"
            f = as_field(gr, degree, "fitHybridGrowth", (NODE,))
            vals = [float(f.get(v) or 0) for v in gr._nodes_list()]
        r, r2, pts, m, d0 = hybrid_fit(vals)
        share = r / (1 + r)
        if show:
            fit = [(d, ((d0 + r * m) / (d + r * m)) ** (1 + r)) for d, _ in pts]
            session.ns["plotLine"]({"data": pts, "fit": fit}, title="Hybrid growth fit", xlabel="in-degree d",
                                   ylabel="share with in-degree at least d", log=True, dashed=["fit"])
            print(f"r = {r:.3g}: random share {share:.2f}, R2 = {r2:.3f}")
        return {"r": r, "randomShare": share, "R2": r2, "m": m, "d0": d0}

    @cmd
    def greedyRoute(source=None, target=None, pairs=200, by=None, seed=0, show=True):
        """Passes a message as in Kleinberg's decentralised search (2000): each
        holder hands it to the neighbour closest to the target, judging
        closeness only by where the nodes are, not by the network's paths. It
        stops at the target, or fails when no neighbour is closer than the
        holder (a dead end). Directed edges are followed forward. Closeness is
        lattice distance (Manhattan, on the grid fields gx and gy that
        makeKleinbergRandom stores) when the graph has them, otherwise straight
        distance between the nodes' positions. With source and target it
        returns the path (nodes and edges, empty if it failed); without, it
        routes `pairs` random pairs and returns {"pairs", "delivered" (share),
        "meanSteps", "medianSteps", "meanShortest", "stretch"}, the step counts
        of delivered messages and the shortest-path lengths of the same pairs.
            makeKleinbergRandom(30, 2)
            greedyRoute()
            greedyRoute(nd0, nd899).color = red

        Arguments:
            source  the node the message starts at (with target)
            target  the node it is meant for
            pairs   how many random pairs to route when no source is given
            by      node fields of coordinates, e.g. ["gx", "gy"], compared by
                    Manhattan distance (default: gx and gy if present, else
                    positions)
            seed    random seed for the pairs
            show    true prints the outcome"""
        gr = g()
        nodes = gr._nodes_list()
        if len(nodes) < 2:
            raise GuessError("greedyRoute needs at least two nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        out = [set() for _ in nodes]
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                out[a].add(b)
                if not e._directed:
                    out[b].add(a)
        out = [sorted(s) for s in out]
        if by is None and "gx" in gr.node_schema and "gy" in gr.node_schema:
            by = ["gx", "gy"]
        if by is None:
            P = np.array([[v.x, v.y] for v in nodes], float)
            dist = lambda a, t: float(np.hypot(*(P[a] - P[t])))  # noqa: E731
        else:
            fs = [as_field(gr, b, "greedyRoute", (NODE,)) for b in ([by] if isinstance(by, (str, Field)) else by)]
            P = np.array([[float(f.get(v) or 0) for f in fs] for v in nodes])
            dist = lambda a, t: float(np.abs(P[a] - P[t]).sum())  # noqa: E731

        def route(s, t):
            path = [s]
            while path[-1] != t and len(path) <= len(nodes):
                h = path[-1]
                best = min(out[h], key=lambda w: (dist(w, t), w), default=None)
                if best is None or dist(best, t) >= dist(h, t):
                    return path, False
                path.append(best)
            return path, path[-1] == t

        if source is not None or target is not None:
            if source is None or target is None:
                raise GuessError("greedyRoute: give both source and target, or neither")
            s, t = idx[node_of(source)], idx[node_of(target)]
            path, ok = route(s, t)
            if not ok:
                if show:
                    session.say("dead end at ", nodes[path[-1]], f" after {len(path) - 1} steps")
                return GSet(annotation="not delivered")
            res = GSet(annotation=f"greedy route {nodes[s]._name} to {nodes[t]._name}")
            for a, b in zip(path, path[1:]):
                res.append(nodes[a])
                e = next((x for x in nodes[a]._inc.values() if x.opposite(nodes[a]) is nodes[b]
                          and (not x._directed or x._n1 is nodes[a])), None)
                if e is not None:
                    res.append(e)
            res.append(nodes[t])
            if show:
                session.say((f"delivered in {len(path) - 1} steps", res))
            return res
        rnd = _random.Random(seed)
        steps, short = [], []
        k = int(pairs)
        for _ in range(k):
            s, t = rnd.sample(range(len(nodes)), 2)
            path, ok = route(s, t)
            if ok:
                steps.append(len(path) - 1)
                short.append(bfs_hops(out, s, t))
        res = {"pairs": k, "delivered": len(steps) / k if k else 0.0,
               "meanSteps": float(np.mean(steps)) if steps else None,
               "medianSteps": float(np.median(steps)) if steps else None,
               "meanShortest": float(np.mean(short)) if short else None}
        res["stretch"] = res["meanSteps"] / res["meanShortest"] if steps and res["meanShortest"] else None
        if show:
            print(f"{len(steps)} of {k} delivered ({res['delivered']:.0%})"
                  + (f": {res['meanSteps']:.1f} steps on average (median {res['medianSteps']:g}),"
                     f" shortest paths {res['meanShortest']:.1f}" if steps else ""))
        return res

    @cmd
    def financialContagion(model="egj", exposure="weight", value=None, shock=None, threshold=0.9, integration=None,
                           failureCost=0.5, name="failed_wave", show=True):
        """Follows a cascade of failures through a network of financial claims.
        An edge u -> v with weight w means u holds a claim of w on v: v owes u
        w, or u owns that much of v (an undirected edge is a claim each way).
        The shock lowers some nodes' value; the nodes it pushes over the edge
        fail in wave 0, their losses hit the nodes with claims on them, and so
        on until no more fail. The wave each node failed in is stored in a node
        field (-1 for none). Returns a result with .failed (the nodes failing in
        each wave) and the model's numbers.
            financialContagion("egj", value=gdp, shock={greece: 303}, integration=0.33, threshold=0.93)
            financialContagion("eisenberg-noe", value=cash, shock=[bank1])
            financialContagion("debtrank", value=equity, shock=[bank1])

        Arguments:
            model        which model, one of:
                           "egj"            Elliott, Golub & Jackson (2014): the
                                            weights are the shares C[u, v] of v
                                            held by u (or, with integration, are
                                            scaled into them); each node's value
                                            is v = A (p - failure costs), A =
                                            diag(1 - shares of it held by others)
                                            (I - C)^-1, p the value field after
                                            the shock. A node fails when v drops
                                            below threshold x its value before
                                            the shock, and then loses
                                            failureCost x that threshold value
                                            (the paper's example: half). Result:
                                            .after, .before, .thresholds
                           "eisenberg-noe"  Eisenberg & Noe (2001): the weights
                                            are debts, value the outside assets;
                                            each node pays what it owes, or all
                                            it has if that is less, by the
                                            fictitious default algorithm (waves
                                            are its rounds). Stores the share of
                                            its debts each node pays in the
                                            field paid. Result: .paid, .shortfall
                           "debtrank"       Battiston et al. (2012): value is
                                            equity; a claim of w on a distressed
                                            node costs w / equity of the
                                            holder's distress per unit of the
                                            debtor's (at most 1). Each node
                                            passes its distress on once. Failing
                                            is distress 1; distress is stored in
                                            the field distress. Result:
                                            .debtRank (the share of total equity
                                            lost beyond the initial shock),
                                            .distress
                         Default: egj
            exposure     the edge field of claim sizes (default weight; each edge
                         1 if the graph has no such field)
            value        the node field of each node's own assets (egj: e.g. GDP;
                         eisenberg-noe: outside assets; debtrank: equity); default
                         1 for every node
            shock        {node: new value}, or a node or list of nodes whose value
                         drops to 0
            threshold    egj: the share of its pre-shock value below which a node
                         fails (default 0.9)
            integration  egj: c, the share of each node held by the others: the
                         exposures into each node are scaled to add up to c (the
                         rest held by outsiders). Default: the weights are the
                         shares themselves
            failureCost  egj: the loss when a node fails, as a share of its
                         threshold value (default 0.5)
            name         the node field for the wave each node failed in
            show         true prints each wave"""
        if model not in MODELS:
            raise GuessError(f"financialContagion: model is one of {', '.join(MODELS)}")
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if n < 2:
            raise GuessError("financialContagion needs at least two nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        ef = gr.edge_schema.get(str(getattr(exposure, "name", exposure))) if exposure is not None else None
        W = np.zeros((n, n))                       # W[u, v]: u's claim on v
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a == b:
                continue
            w = float(ef.get(e) or 0) if ef is not None else 1.0
            W[a, b] += w
            if not e._directed:
                W[b, a] += w
        if value is None:
            p0 = np.ones(n)
        else:
            vf = as_field(gr, value, "financialContagion", (NODE,))
            p0 = np.array([float(vf.get(v) or 0) for v in nodes])
        p1 = p0.copy()
        if isinstance(shock, dict):
            for k, x in shock.items():
                p1[idx[node_of(k)]] = float(x)
        elif shock is not None:
            hit = [x for x in elements_of(shock) if isinstance(x, Node)] or [node_of(x) for x in
                                                                              (shock if isinstance(shock, (list, tuple)) else [shock])]
            for v in hit:
                p1[idx[v]] = 0.0
        res = EconResult(model=model)
        if model == "egj":
            waves, v0, thr, v = egj_cascade(W.copy(), p0, p1, float(threshold), float(failureCost), integration)
            res.update(after={u: float(x) for u, x in zip(nodes, v)}, before={u: float(x) for u, x in zip(nodes, v0)},
                       thresholds={u: float(x) for u, x in zip(nodes, thr)})
        elif model == "eisenberg-noe":
            p, pbar, when = eisenberg_noe(W.T.copy(), p1)
            paid = np.divide(p, pbar, out=np.ones(n), where=pbar > 0)
            pf = gr.addNodeField("paid", DOUBLE, 1.0)
            for u, x in zip(nodes, paid):
                pf.set(u, float(x))
            waves = [np.nonzero(when == k)[0].tolist() for k in range(when.max() + 1)]
            res.update(paid={u: float(x) for u, x in zip(nodes, paid)}, shortfall=float((pbar - p).sum()))
        else:
            if (p0 <= 0).any():
                raise GuessError("financialContagion: debtrank needs every node's equity (value) above 0")
            h0 = 1 - p1 / p0
            Wd = np.minimum(1.0, W / p0[:, None])
            h, full, dr = debtrank(Wd, np.clip(h0, 0, 1), p0)
            df = gr.addNodeField("distress", DOUBLE, 0.0)
            for u, x in zip(nodes, h):
                df.set(u, float(x))
            waves = [np.nonzero(full == k)[0].tolist() for k in range(full.max() + 1)]
            res.update(debtRank=dr, distress={u: float(x) for u, x in zip(nodes, h)})
        f = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        for v in nodes:
            f.set(v, -1)
        for k, wave in enumerate(waves):
            for i in wave:
                f.set(nodes[i], k)
        res["failed"] = [[nodes[i] for i in wave] for wave in waves]
        count = sum(len(w) for w in waves)
        res["summary"] = (f"{model}: {count} of {n} failed in {len(waves)} waves"
                          + (f", DebtRank {res['debtRank']:.3g}" if model == "debtrank" else ""))
        if show:
            for k, wave in enumerate(res["failed"]):
                session.say(f"wave {k}: ", (", ".join(v._name for v in wave), GSet(wave, f"wave {k}")))
            print(res["summary"])
        return res


def bfs_hops(out, s, t):
    seen, frontier, d = {s}, [s], 0
    while frontier:
        if t in seen:
            return d
        d += 1
        nxt = []
        for a in frontier:
            for b in out[a]:
                if b not in seen:
                    seen.add(b)
                    nxt.append(b)
        frontier = nxt
    return d if t in seen else None
