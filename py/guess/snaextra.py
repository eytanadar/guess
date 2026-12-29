"""The rest of sna (Butts), written from its reference manual and the papers:

    gilSchmidt()                Gil & Schmidt (1996) power index
    prestige(measure)           in-degree, eigenvector and domain prestige variants
    flowBetweenness()           maximum-flow betweenness (Freeman, Borgatti & White 1991)
    loadCentrality()            load (Goh, Kahng & Kim 2001; Brandes 2008)
    structureStatistics()       share of the graph within each distance (Fararo 1981)
    consensus(by, method)       one network from several informants' reports
    bbnam(by, model)            Butts' (2003) Bayesian network accuracy model

transitivity(measure=...) has sna's gtrans measures and makeUMAN its rguman.
"""
import math
from collections import deque

import numpy as np

from .model import DOUBLE, GuessError, as_field

PRESTIGE = ("indegree", "indegree.rownorm", "eigenvector", "eigenvector.rownorm",
            "eigenvector.colnorm", "domain", "domain.proximity")
CONSENSUS = ("central.graph", "single.reweight", "PCA.reweight", "LAS.intersection",
             "LAS.union", "OR.row", "OR.col")


def adjacency(gr, weighted=False):
    """(nodes, A, directed): A[i, j] for i -> j (undirected edges both ways, no
    loops; weights when asked, else 0/1); directed is false when no edge is."""
    from .analysis import _weight
    nodes = gr._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    A = np.zeros((len(nodes), len(nodes)))
    directed = False
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a == b:
            continue
        w = _weight(e) if weighted else 1.0
        A[a, b] = w
        if e._directed:
            directed = True
        else:
            A[b, a] = w
    return nodes, A, directed


def distances(A):
    """Hop distances d[i, j] from i to j (inf when unreachable), by BFS."""
    n = len(A)
    out = [np.flatnonzero(A[i]) for i in range(n)]
    D = np.full((n, n), np.inf)
    for s in range(n):
        D[s, s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in out[v]:
                if D[s, w] == np.inf:
                    D[s, w] = D[s, v] + 1
                    q.append(w)
    return D


def gil_schmidt(A, normalize=True):
    D = distances(A)
    np.fill_diagonal(D, np.inf)
    inv = np.where(np.isfinite(D), 1.0 / np.where(np.isfinite(D), D, 1), 0.0)
    s = inv.sum(1)
    if not normalize:
        return s
    r = np.isfinite(D).sum(1)
    return np.where(r > 0, s / np.maximum(r, 1), 0.0)


def _leading(M):
    """The eigenvector of M's largest real eigenvalue, nonnegative, unit length."""
    vals, vecs = np.linalg.eig(M)
    x = np.abs(np.real(vecs[:, int(np.argmax(np.real(vals)))]))
    return x / (np.linalg.norm(x) or 1.0)


def prestige_scores(A, measure):
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.nan_to_num(A / A.sum(1, keepdims=True))
        C = np.nan_to_num(A / A.sum(0, keepdims=True))
    if measure == "indegree":
        return A.sum(0)
    if measure == "indegree.rownorm":
        return R.sum(0)
    if measure == "eigenvector":
        return _leading(A.T)
    if measure == "eigenvector.rownorm":
        return _leading(R.T)
    if measure == "eigenvector.colnorm":
        return _leading(C.T)
    D = distances(A)
    np.fill_diagonal(D, np.inf)
    reach = np.isfinite(D)
    k = reach.sum(0)                       # how many can reach each node
    if measure == "domain":
        return k.astype(float)
    # Lin (1976): (share of others reaching j) / (their mean distance to j)
    n = len(A)
    tot = np.where(reach, D, 0).sum(0)
    return np.where(k > 0, (k / max(n - 1, 1)) / np.where(k > 0, tot / np.maximum(k, 1), 1), 0.0)


def load_scores(A):
    """Each node sends a unit to every node it reaches (itself included); at each
    step the flow splits evenly among the neighbors one step closer to the
    target. A node's load is all the flow that starts at, passes or ends at it."""
    n = len(A)
    D = distances(A)
    out = [np.flatnonzero(A[i]) for i in range(n)]
    L = np.zeros(n)
    for t in range(n):
        d = D[:, t]
        fl = np.isfinite(d).astype(float)
        for v in sorted(np.flatnonzero(fl), key=lambda v: -d[v]):
            L[v] += fl[v]
            if v != t:
                nxt = [w for w in out[v] if d[w] == d[v] - 1]
                for w in nxt:
                    fl[w] += fl[v] / len(nxt)
    return L


def flow_scores(A, directed, measure, ig):
    n = len(A)
    E = [(i, j) for i, j in zip(*np.nonzero(A)) if directed or i < j]
    g = ig.Graph(n=n, edges=E, directed=directed)
    pairs = [(i, j) for i in range(n) for j in range(n) if i != j and (directed or i < j)]
    f = {p: g.maxflow_value(*p) for p in pairs}
    out = np.zeros(n)
    for v in range(n):
        h = g.copy()
        h.delete_edges(h.incident(v, mode="all"))
        lost = tot = 0.0
        for i, j in pairs:
            if v in (i, j):
                continue
            drop = f[i, j] - h.maxflow_value(i, j)
            tot += f[i, j]
            lost += drop / f[i, j] if measure == "frac" and f[i, j] else drop
        out[v] = lost / tot if measure == "norm" and tot else lost
    return out


def structure_statistics(A):
    n = len(A)
    D = distances(A)
    return [float((D <= i).sum() / n ** 2) for i in range(n)]


def gtrans(W, measure):
    """sna's gtrans measures over ordered triples i, j, k of distinct nodes."""
    A = W != 0
    n = len(A)
    off = ~np.eye(n, dtype=bool)
    if measure == "correlation":
        W2 = W @ W
        return float(np.corrcoef(W[off], W2[off])[0, 1])
    I = A.astype(int)
    P = (I @ I) * off                      # P[i, k]: 2-paths i -> j -> k, i != k
    if measure in ("weak", "weakcensus"):
        hits = int((P * I).sum())
        return hits if measure == "weakcensus" else hits / int(P.sum()) if P.sum() else float("nan")
    if measure in ("strong", "strongcensus"):
        # (i -> j -> k) <=> (i -> k) for every triple: count the ones that agree
        two = A[:, :, None] & A[None, :, :]                    # [i, j, k]
        ok = two == A[:, None, :]
        trip = off[:, :, None] & off[None, :, :] & off[:, None, :]
        hits = int((ok & trip).sum())
        return hits if measure == "strongcensus" else hits / (n * (n - 1) * (n - 2))
    if measure == "rank":
        two = A[:, :, None] & A[None, :, :]
        trip = two & off[:, None, :]
        ok = W[:, None, :] >= np.minimum(W[:, :, None], W[None, :, :])
        tot = int(trip.sum())
        return int((trip & ok).sum()) / tot if tot else float("nan")
    raise GuessError('measure should be "weak", "strong", "weakcensus", "strongcensus", "rank" or "correlation"')


def uman_edges(n, mutual, asymmetric, null, exact, rng):
    """Directed (a, b) index pairs of a U|MAN graph (Holland & Leinhardt 1976)."""
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    if exact:
        counts = [int(mutual), int(asymmetric), int(null)]
        if sum(counts) != len(pairs) or min(counts) < 0:
            raise GuessError(f"makeUMAN: with exact=true mutual + asymmetric + null must be {len(pairs)}, the pairs of {n} nodes")
        kinds = np.repeat([0, 1, 2], counts)
        rng.shuffle(kinds)
    else:
        p = np.array([mutual, asymmetric, null], float)
        if (p < 0).any() or p.sum() <= 0:
            raise GuessError("makeUMAN: the probabilities must be nonnegative and not all 0")
        kinds = rng.choice(3, size=len(pairs), p=p / p.sum())
    flip = rng.random(len(pairs)) < 0.5
    edges = []
    for (i, j), k, f in zip(pairs, kinds, flip):
        if k == 0:
            edges += [(i, j), (j, i)]
        elif k == 1:
            edges.append((j, i) if f else (i, j))
    return edges


# ---- several informants -------------------------------------------------------

def reports(gr, by, observers, rounds=None):
    """(nodes, observers, X, directed): X[k, i, j] = 1 when observer k reported i -> j. With
    rounds, by holds each edge's count of reports out of that many rounds, the observers unnamed."""
    f = as_field(gr, by, "consensus")
    if f.kind == "node":
        raise GuessError("needs an edge field naming who reported each edge, e.g. consensus(reporter)")
    nodes = gr._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    vals = [f.get(e) for e in gr._edges_list()]
    if rounds is not None:
        try:
            counts = [int(v or 0) for v in vals]
        except (TypeError, ValueError):
            raise GuessError(f"with rounds=, {f.name} should hold each edge's number of reports") from None
        if min(counts, default=0) < 0 or max(counts, default=0) > int(rounds):
            raise GuessError(f"{f.name} should count reports from 0 to rounds ({int(rounds)})")
        vals = [list(range(c)) for c in counts]          # report k of an edge comes from round k
        observers = range(int(rounds))
    obs = list(observers) if observers is not None else sorted({v for v in vals if v is not None}, key=str)
    if not obs:
        raise GuessError(f"no edges have a value of {f.name}")
    oi = {str(o): k for k, o in enumerate(obs)}
    X = np.zeros((len(obs), len(nodes), len(nodes)))
    directed = False
    for e, v in zip(gr._edges_list(), vals):
        a, b = idx[e._n1], idx[e._n2]
        ks = [k for k in (v if rounds is not None else [oi.get(str(v))]) if k is not None]
        if not ks or a == b:
            continue
        directed |= e._directed
        for k in ks:
            X[k, a, b] = 1
            if not e._directed:
                X[k, b, a] = 1
    return nodes, obs, X, directed


def gcor(X):
    """Correlations between the observers' reports over the off-diagonal cells."""
    n = X.shape[1]
    off = ~np.eye(n, dtype=bool)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.nan_to_num(np.corrcoef(X[:, off]))


def consensus_matrix(X, method, actors):
    """(matrix, weights or None). actors[k]: the node index of observer k (LAS/OR)."""
    if method == "central.graph":
        return (X.mean(0) >= 0.5).astype(float), None
    if method in ("single.reweight", "PCA.reweight"):
        G = np.atleast_2d(gcor(X))
        w = G.mean(1) / G.mean(1).sum() if method == "single.reweight" else _leading(G)
        return np.tensordot(w, X, 1), w
    n = X.shape[1]
    S = np.zeros((n, n), dtype=bool)        # S[i, j] = i's own report of i -> j
    O = np.zeros((n, n), dtype=bool)        # O[i, j] = j's report of i -> j
    for k, a in enumerate(actors):
        S[a, :] = X[k, a, :] > 0
        O[:, a] = X[k, :, a] > 0
    M = {"LAS.intersection": S & O, "LAS.union": S | O, "OR.row": S, "OR.col": O}[method]
    return M.astype(float), None


def bbnam_fit(X, model, nprior, em, ep, emprior, epprior, draws, burnin, chains, directed, rng):
    """Posterior P(tie) per cell and posterior means of the error rates. X: m x n x n."""
    m, n, _ = X.shape
    cells = np.nonzero(~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), dtype=bool), 1))
    Y = X[:, cells[0], cells[1]]                      # m x cells
    prior = np.broadcast_to(np.asarray(nprior, float), (n, n))[cells]
    lp = np.log(prior) - np.log1p(-prior)

    def logodds(emk, epk):
        emk, epk = emk[:, None], epk[:, None]
        return lp + (Y * np.log((1 - emk) / epk) + (1 - Y) * np.log(emk / (1 - epk))).sum(0)

    def probs(lo):
        return 1 / (1 + np.exp(-lo))

    P = np.zeros((n, n))
    if model == "fixed":
        p = probs(logodds(np.broadcast_to(np.asarray(em, float), m).copy(), np.broadcast_to(np.asarray(ep, float), m).copy()))
        P[cells] = p
        if not directed:
            P.T[cells] = p
        return P, None, None
    am = np.broadcast_to(np.asarray(emprior, float), (m, 2))
    ap = np.broadcast_to(np.asarray(epprior, float), (m, 2))
    pooled = model == "pooled"
    each = max(1, int(draws) // int(chains))
    psum = np.zeros(Y.shape[1])
    esum, fsum = np.zeros(m), np.zeros(m)
    means = []                  # each chain's mean error rates, to spot chains in different modes
    for _c in range(int(chains)):
        e0, f0 = esum.copy(), fsum.copy()
        emk, epk = rng.beta(am[:, 0], am[:, 1]), rng.beta(ap[:, 0], ap[:, 1])
        if pooled:
            emk[:], epk[:] = emk[0], epk[0]
        for it in range(int(burnin) + each):
            p = probs(logodds(emk, epk))
            T = (rng.random(p.size) < p).astype(float)
            tp, fn = Y @ T, (1 - Y) @ T
            fp, tn = Y @ (1 - T), (1 - Y) @ (1 - T)
            if pooled:
                emk[:] = rng.beta(am[0, 0] + fn.sum(), am[0, 1] + tp.sum())
                epk[:] = rng.beta(ap[0, 0] + fp.sum(), ap[0, 1] + tn.sum())
            else:
                emk, epk = rng.beta(am[:, 0] + fn, am[:, 1] + tp), rng.beta(ap[:, 0] + fp, ap[:, 1] + tn)
            if it >= int(burnin):
                psum += p
                esum += emk
                fsum += epk
        means.append(np.concatenate([esum - e0, fsum - f0]) / each)
    spread = np.ptp(means, 0).max() if len(means) > 1 else 0.0
    if spread > 0.25:
        print(f"warning: bbnam's chains disagree (an error rate differs by {spread:.2f} between chains): they "
              "found different modes, such as mirror images where ties and non-ties swap, and the results "
              "average them; use the default priors emprior=(1, 11), epprior=(1, 11) or stronger ones")
    k = each * int(chains)
    P[cells] = psum / k
    if not directed:
        P.T[cells] = psum / k
    return P, esum / k, fsum / k


def install(session):
    from . import igr

    def g():
        return session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def store(nodes, x, name):
        f = g().addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for v, val in zip(nodes, x):
            f.set(v, float(val))
        return f

    def new_tab(nodes, M, directed, name, field):
        """Open a tab with the nodes (same places) and an edge per nonzero cell of M."""
        import networkx as nx
        sym = not directed and np.allclose(M, M.T)
        H = nx.Graph() if sym else nx.DiGraph()
        for v in nodes:
            H.add_node(v._name, x=v.x, y=v.y, label=v.label or v._name)
        for i, j in zip(*np.nonzero(M)):
            if i != j and (not sym or i < j):
                H.add_edge(nodes[i]._name, nodes[j]._name, **{field: float(M[i, j])})
        session.ns["fromNetworkX"](H, str(name))

    @cmd
    def gilSchmidt(normalize=True, name="gilschmidt", mode="out"):
        """Gil and Schmidt's (1996) power index (sna's gilschmidt): the mean of 1 /
        distance from a node to each node it can reach, so 1 when it points at
        all of them directly and near 0 when they are all far away; 0 for a node
        that reaches no one. A closeness that copes with unreachable nodes.
        Directed edges are followed forwards; mode="in" measures the distances
        from the others to the node instead. normalize=false is the harmonic
        closeness (out or in). Stored and returned.

        Arguments:
            normalize  false gives the sum of 1 / distance instead of the mean
            name       node field to store it in
            mode       "out" (distances from the node) or "in" (to it)"""
        if mode not in ("out", "in"):
            raise GuessError('gilSchmidt: mode should be "out" or "in"')
        nodes, A, _d = adjacency(g())
        return store(nodes, gil_schmidt(A.T if mode == "in" else A, bool(normalize)), name)

    @cmd
    def prestige(measure="indegree", name=None):
        """Prestige: how much a node is chosen by others (sna's prestige). Directed
        edges count for the receiver; undirected ones both ways. Stored and
        returned.

        Arguments:
            measure  "indegree" (edges in), "indegree.rownorm" (each sender's
                     out-edges count 1 / its out-degree), "eigenvector" (being
                     chosen by those who are chosen; unit length),
                     "eigenvector.rownorm", "eigenvector.colnorm" (the same on
                     the row- or column-normalized matrix), "domain" (how many
                     nodes can reach it), "domain.proximity" (Lin's: the share
                     of others that reach it over their mean distance to it)
            name     node field (default "prestige_" + measure, dots as _)"""
        m = str(measure)
        if m not in PRESTIGE:
            raise GuessError("measure should be one of " + ", ".join(map(repr, PRESTIGE)))
        nodes, A, _d = adjacency(g())
        return store(nodes, prestige_scores(A, m), name or "prestige_" + m.replace(".", "_"))

    @cmd
    def flowBetweenness(measure="raw", name="flowbet"):
        """Flow betweenness (Freeman, Borgatti and White 1991; sna's flowbet): for
        each pair of other nodes, how much of the most that can flow between
        them (each edge carrying 1) is lost when the node is taken out. In a
        directed graph every ordered pair counts, in an undirected one each
        pair once. Checks every pair with and without each node, so up to 100
        nodes. Stored and returned.

        Arguments:
            measure  "raw" (the sum), "norm" (over the total flow between the
                     other pairs) or "frac" (each pair's lost share, summed)
            name     node field to store it in"""
        if measure not in ("raw", "norm", "frac"):
            raise GuessError('measure should be "raw", "norm" or "frac"')
        nodes, A, directed = adjacency(g())
        if len(nodes) > 100:
            raise GuessError(f"flowBetweenness runs n^3 maximum flows; {len(nodes)} nodes is too many (100 at most)")
        return store(nodes, flow_scores(A, directed, measure, igr.need("flowBetweenness")), name)

    @cmd
    def loadCentrality(name="load"):
        """Load (Goh, Kahng and Kim 2001, as Brandes 2008 puts it; sna's loadcent):
        every node sends one unit to each node it can reach, and at each step
        the flow splits evenly among the neighbors one step nearer the target.
        A node's load is all the flow that starts, passes or ends there (its
        own unit to itself included, as sna). Close to betweenness, but split
        by neighbor rather than by path. Directed edges are followed forwards.
        Stored and returned.

        Arguments:
            name  node field to store it in"""
        nodes, A, _d = adjacency(g())
        return store(nodes, load_scores(A), name)

    @cmd
    def structureStatistics():
        """sna's structure statistics (Fararo 1981): a list whose i-th entry is the
        share of ordered pairs of nodes (a node with itself included) within i
        steps, i = 0 .. n - 1, i.e. how much of the graph a random node reaches
        in i steps on average. Directed edges are followed forwards."""
        _n, A, _d = adjacency(g())
        if not len(A):
            raise GuessError("the graph has no nodes")
        return structure_statistics(A)

    @cmd
    def consensus(by, method="central.graph", observers=None, name="consensus"):
        """One network from several informants' reports of the same network
        (cognitive social structures, Krackhardt 1987; sna's consensus). Each
        edge is one report, its observer named in the edge field by. Opens the
        result in a new tab, its edges carrying the value in the field
        agreement; use() goes back. Returns the observers' weights for the
        reweighting methods (else None).

        Arguments:
            by         edge field naming the observer of each edge
            method     "central.graph" (ties at least half report), "single.reweight"
                       (reports weighted by each observer's mean correlation
                       with all), "PCA.reweight" (weighted by the first
                       principal component of those correlations), and, when
                       the observers are the nodes (by holds node names),
                       "LAS.intersection" / "LAS.union" (i -> j when both / either
                       i and j report it), "OR.row" / "OR.col" (i -> j as i /
                       j reports it)
            observers  the list of observers (default: by's values); name
                       those who reported nothing
            name       the new tab's name"""
        if method not in CONSENSUS:
            raise GuessError("method should be one of " + ", ".join(map(repr, CONSENSUS)))
        gr = g()
        nodes, obs, X, directed = reports(gr, by, observers)
        actors = None
        if method.startswith(("LAS", "OR")):
            names = {v._name: i for i, v in enumerate(nodes)}
            if observers is None:
                obs = [v._name for v in nodes]
                nodes, obs, X, directed = reports(gr, by, obs)
            missing = [o for o in obs if str(o) not in names]
            if missing:
                raise GuessError(f"{method} needs observers that are nodes; not nodes: {missing[:5]}")
            actors = [names[str(o)] for o in obs]
        M, w = consensus_matrix(X, method, actors)
        new_tab(nodes, M, directed, name, "agreement")
        return None if w is None else {o: float(x) for o, x in zip(obs, w)}

    @cmd
    def bbnam(by, model="actor", observers=None, nprior=0.5, em=0.25, ep=0.25, emprior=(1, 11),
              epprior=(1, 11), draws=1500, burnin=500, chains=5, seed=0, threshold=0.5, name="bbnam",
              rounds=None):
        """Butts' (2003) Bayesian network accuracy model (sna's bbnam): several
        observers report the same network, each missing true ties (false
        negatives, rate em) and inventing others (false positives, rate ep);
        the true network is unknown, with prior tie probability nprior. Gives
        each tie's posterior probability and each observer's error rates.
        Each edge is one report, its observer named in the edge field by.
        Opens a tab with the ties whose probability is at least threshold
        (edge field probability); use() goes back. Returns {"em": {observer:
        posterior mean}, "ep": {...}} (None for the fixed model).

        Arguments:
            by         edge field naming the observer of each edge
            model      "actor" (error rates per observer), "pooled" (one pair
                       for all) or "fixed" (em and ep known: exact posterior)
            observers  the list of observers (default: by's values)
            nprior     prior probability of each tie
            em         the fixed model's false-negative rate: a number, or one
                       per observer
            ep         its false-positive rate, the same way
            emprior    (a, b) of the Beta prior of the false-negative rates; the
                       default (1, 11) makes worse-than-chance observers very
                       unlikely
            epprior    the same for the false-positive rates
            draws      posterior draws over all chains
            burnin     draws dropped at the start of each chain
            chains     independent Gibbs chains
            seed       random seed
            threshold  the smallest probability drawn as a tie
            name       the new tab's name
            rounds     count data: by holds each edge's number of reports
                       out of rounds anonymous rounds (a pair never
                       reported needs no edge); for model "pooled" or
                       "fixed"

        Warns when the chains settle on different error rates (flat
        priors let them find mirror-image modes, which the means then
        average)."""
        if model not in ("actor", "pooled", "fixed"):
            raise GuessError('model should be "actor", "pooled" or "fixed"')
        if rounds is not None and model == "actor":
            raise GuessError('with rounds= the observers are unnamed: use model="pooled" or "fixed"')
        nodes, obs, X, directed = reports(g(), by, observers, rounds)
        P, e_m, e_p = bbnam_fit(X, model, nprior, em, ep, emprior, epprior, draws, burnin, chains,
                                directed, np.random.default_rng(seed))
        new_tab(nodes, np.where(P >= float(threshold), P, 0.0), directed, name, "probability")
        if e_m is None:
            return None
        if model == "pooled":
            return {"em": float(e_m[0]), "ep": float(e_p[0])}
        return {"em": {o: float(x) for o, x in zip(obs, e_m)}, "ep": {o: float(x) for o, x in zip(obs, e_p)}}
