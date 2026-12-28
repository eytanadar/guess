"""Statistical tests for network data, as in UCINET's Tools > Testing
Hypotheses. Ties and the nodes they join aren't independent observations, so
every p-value here comes from permutations of the data rather than from
textbook distributions.

    qapCorrelation(x, y)              correlation of two relations, QAP p (Krackhardt 1988)
    qapRegression(y, [x1, x2, ...])   MR-QAP regression by double semi-partialling
                                      (Dekker, Krackhardt and Snijders 2007);
                                      logistic=true for 0/1 ties
    permutationTest(measure, field)   eiIndex, assortativity or modularity
                                      against random relabelings of the nodes
    cugTest(measure)                  a statistic against random networks of the same
                                      density or the same degrees (CUG test)
    nodeTTest(y, group), nodeAnova(y, group), nodeRegression(y, [x1, ...])
                                      node-level tests, p by permuting y
    autocorrelation(field)            Moran's I (1950) and Geary's C (1954) over the ties
    joinCounts(field)                 ties between each pair of values with expected
                                      counts (Cliff and Ord 1981)
    blockDensity(field)               density within and between groups, and a test
                                      that ties stay within groups

A relation (dyadic variable) is "edges" (the ties), an edge field, the name
of another graph of the session (matched by node name), or a node field made
dyadic: (dept, "same"), (age, "difference"), (age, "sender"),
(age, "receiver"). Written from the papers; numpy only.
"""
import math

import numpy as np

from . import igr
from .model import EDGE, NODE, Field, GuessError, as_field, progress, progress_range

KINDS = ("same", "difference", "sender", "receiver")


def _numeric(f, nodes):
    try:
        x = np.array([float(f.get(n)) for n in nodes])
    except (TypeError, ValueError):
        raise GuessError(f"{f.name} needs a number for every node") from None
    return x


def _is_numeric(f):
    return f.type in ("INTEGER", "DOUBLE") and not getattr(f, "categorical", False)


def _result(key, obs, null, perms, greater=False):
    """Observed value, null mean, 95% range and p: the upper tail, or
    two-sided (twice the smaller tail). The observed labeling counts as one
    of the permutations, so p is never 0."""
    null = np.asarray(null, float)
    tail = lambda hits: (1 + hits.sum()) / (len(null) + 1)  # noqa: E731
    p = tail(null >= obs - 1e-12)
    if not greater:
        p = min(1.0, 2 * min(p, tail(null <= obs + 1e-12)))
    lo, hi = np.percentile(null, [2.5, 97.5])
    r = lambda v: round(float(v), 4)  # noqa: E731
    return {key: r(obs), "nullMean": r(null.mean()), "range95": [r(lo), r(hi)], "p": r(p), "permutations": perms}


CUG_MEASURES = ("transitivity", "clustering", "reciprocity", "degreeAssortativity", "averagePathLength",
                "diameter", "components", "centralization", "eiIndex", "assortativity")


def _directed_triangles(G, kind):
    """Directed "transitivity" (the share of two-step paths i -> j -> k, i != k, closed by i -> k, as
    transitivity(directed=true)) or "clustering" (Fagiolo's mean, as averageClustering(directed=true))
    of a simple networkx DiGraph."""
    import networkx as nx
    if kind == "clustering":
        return nx.average_clustering(G) if len(G) else 0.0
    total = closed = 0
    for j in G:
        for i in G.pred[j]:
            for k in G.succ[j]:
                if k != i:
                    total += 1
                    closed += G.has_edge(i, k)
    return closed / total if total else 0.0


def _cug_measure(nx, measure, val, directed):
    """The statistic cugTest compares, as a function of a networkx graph."""
    if callable(measure):
        return lambda G: float(measure(G))
    m = str(measure)
    if m not in CUG_MEASURES:
        raise GuessError(f"measure should be a function or one of {', '.join(CUG_MEASURES)}")
    if m in ("eiIndex", "assortativity") and val is None:
        raise GuessError(f'cugTest("{m}") needs field=, e.g. cugTest("{m}", field=dept)')
    und = (lambda G: G.to_undirected(as_view=True)) if directed else (lambda G: G)

    def paths(G):
        d = [x for _, row in nx.all_pairs_shortest_path_length(G) for t, x in row.items() if x > 0]
        return d

    def ei(G):
        same = sum(val[a] == val[b] for a, b in G.edges())
        return (G.number_of_edges() - 2 * same) / G.number_of_edges() if G.number_of_edges() else None

    def assort(G):
        vals = [val[n] for n in G]
        numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)
        H = G.copy()
        nx.set_node_attributes(H, val, "_v")
        return (nx.numeric_assortativity_coefficient if numeric else nx.attribute_assortativity_coefficient)(H, "_v")

    def centralization(G):
        d = np.array([x for _, x in und(G).degree()], float)
        n = len(d)
        return float((d.max() - d).sum() / ((n - 1) * (n - 2))) if n > 2 else None

    def components(G):
        return (nx.number_weakly_connected_components if directed else nx.number_connected_components)(G)

    def avg(G):
        d = paths(G)
        return float(np.mean(d)) if d else None

    def diam(G):
        d = paths(G)
        return float(max(d)) if d else None

    def tri(G, kind):
        if not directed:
            return (igr.transitivity if kind == "transitivity" else igr.average_clustering)(G)
        return _directed_triangles(G, kind)

    fns = {"transitivity": lambda G: tri(G, "transitivity"),
           "clustering": lambda G: tri(G, "clustering"),
           "reciprocity": lambda G: nx.overall_reciprocity(G) if directed else 1.0,
           "degreeAssortativity": lambda G: nx.degree_assortativity_coefficient(G),
           "averagePathLength": avg, "diameter": diam, "components": components,
           "centralization": centralization, "eiIndex": ei, "assortativity": assort}
    return fns[m]


def _cug_igraph(m, vals, directed):
    """_cug_measure's built-in statistic m as a function of a simple igraph graph;
    vals: the field's value per vertex, or None."""
    und = (lambda H: H.as_undirected()) if directed else (lambda H: H)
    code = {}
    c = np.array([code.setdefault(v, len(code)) for v in vals]) if vals is not None else None
    finite = lambda x: None if x is None or math.isnan(x) else float(x)  # noqa: E731

    def ei(H):
        e = np.array(H.get_edgelist(), np.int64).reshape(-1, 2)
        return (len(e) - 2 * (c[e[:, 0]] == c[e[:, 1]]).sum()) / len(e) if len(e) else None

    def assort(H):
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
            return H.assortativity(types1=[float(v) for v in vals], directed=directed)
        return H.assortativity_nominal(types=c.tolist(), directed=directed)

    def centralization(H):
        d = np.array(und(H).degree(), float)
        n = len(d)
        return float((d.max() - d).sum() / ((n - 1) * (n - 2))) if n > 2 else None

    def digraph(H):
        G = __import__("networkx").DiGraph()
        G.add_nodes_from(range(H.vcount()))
        G.add_edges_from(H.get_edgelist())
        return G

    def transitivity(H):
        if directed:
            return _directed_triangles(digraph(H), "transitivity")
        t = H.transitivity_undirected()
        return 0.0 if math.isnan(t) else t      # networkx: 0 without triangles

    def clustering(H):
        if directed:
            return _directed_triangles(digraph(H), "clustering")
        return H.transitivity_avglocal_undirected(mode="zero")

    fns = {"transitivity": transitivity, "clustering": clustering,
           "reciprocity": lambda H: H.reciprocity() if directed else 1.0,
           "degreeAssortativity": lambda H: H.assortativity_degree(directed=directed),
           "averagePathLength": lambda H: H.average_path_length(directed=directed, unconn=True) if H.ecount() else None,
           "diameter": lambda H: H.diameter(directed=directed, unconn=True) if H.ecount() else None,
           "components": lambda H: len(H.connected_components(mode="weak")),
           "centralization": centralization, "eiIndex": ei, "assortativity": assort}
    return lambda H: finite(fns[m](H))


def _ols(X, y):
    """(coefficients, t-values, R²)."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ b
    dof = len(y) - X.shape[1]
    s2 = res @ res / dof if dof > 0 else 0.0
    se = np.sqrt(np.maximum(np.diag(np.linalg.pinv(X.T @ X)) * s2, 0))
    t = np.divide(b, se, out=np.zeros_like(b), where=se > 0)
    tss = ((y - y.mean()) ** 2).sum()
    return b, t, (1 - res @ res / tss if tss > 0 else 0.0)


def _logit_fit(X, y):
    """Logistic regression by Newton's method (maximum likelihood): dict of
    b, se, z, ll, ll0 (intercept only), r2 (McFadden's) and separated (true
    when fitted probabilities hit 0 or 1, so the estimates run off to
    infinity and their standard errors mean nothing)."""
    b = np.zeros(X.shape[1])
    H = np.eye(X.shape[1])
    converged = False
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        H = (X * (p * (1 - p))[:, None]).T @ X + 1e-9 * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - p))
        b += step
        if np.abs(step).max() < 1e-8:
            converged = True
            break
    eta = X @ b
    p = np.clip(1 / (1 + np.exp(-np.clip(eta, -30, 30))), 1e-12, 1 - 1e-12)
    se = np.sqrt(np.maximum(np.diag(np.linalg.inv(H)), 0))
    z = np.divide(b, se, out=np.zeros_like(b), where=se > 0)
    q = min(max(y.mean(), 1e-12), 1 - 1e-12)
    ll0 = len(y) * (q * math.log(q) + (1 - q) * math.log(1 - q))
    ll = float((y * np.log(p) + (1 - y) * np.log(1 - p)).sum())
    return {"b": b, "se": se, "z": z, "ll": ll, "ll0": ll0, "r2": (1 - ll / ll0 if ll0 < 0 else 0.0),
            "separated": not converged or np.abs(eta).max() > 25}


def _logit(X, y):
    """Logistic regression: (coefficients, z-values, McFadden's pseudo-R²)."""
    f = _logit_fit(X, y)
    return f["b"], f["z"], f["r2"]



def is_plain_matrix(x):
    """A numpy array, or a list of rows (lists/arrays): a relation given as a plain matrix."""
    return isinstance(x, np.ndarray) or (isinstance(x, list) and bool(x) and
                                         all(isinstance(r, (list, tuple, np.ndarray)) for r in x))

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def count(permutations):
        k = int(permutations)
        if k < 1:
            raise GuessError("permutations should be at least 1")
        return k

    def perms(n, k, seed):
        rng = np.random.default_rng(seed)
        return [rng.permutation(n) for _ in range(k)]

    def node_field(f, what):
        return as_field(g(), f, what, (NODE,))

    def directed():
        return any(e._directed for e in g()._edges_list())

    # ---- relations as n x n matrices -------------------------------------------
    def relation(x, nodes, what):
        """(matrix, label, asymmetric by construction) for one relation."""
        gr = g()
        idx = {n: i for i, n in enumerate(nodes)}
        M = np.zeros((len(nodes), len(nodes)))
        kind = None
        if is_plain_matrix(x):                   # numpy array or list of rows, in g.nodes order
            M = np.asarray(x, float)
            if M.shape != (len(nodes), len(nodes)):
                raise GuessError(f"{what}: a matrix should be {len(nodes)} x {len(nodes)}, rows and columns "
                                 f"in g.nodes order; this one is {' x '.join(map(str, M.shape))}")
            return np.nan_to_num(M, nan=0.0, posinf=0.0, neginf=0.0), "matrix", False
        if isinstance(x, (tuple, list)):
            if len(x) != 2:
                raise GuessError(f'{what}: a node field made dyadic is (field, kind), e.g. (dept, "same")')
            x, kind = x[0], str(x[1]).lower()
            if kind not in KINDS:
                raise GuessError(f"{what}: the kind should be one of {', '.join(map(repr, KINDS))}")
        if hasattr(x, "values") and hasattr(x, "nodes") and hasattr(x, "label"):   # a node matrix (communication, readMatrix)
            pos = {v: i for i, v in enumerate(x.nodes)}
            if any(v not in pos for v in nodes):
                raise GuessError(f"{what}: the matrix {x.label!r} lacks some of the graph's nodes")
            ix = [pos[v] for v in nodes]
            M = np.nan_to_num(np.asarray(x.values, float)[np.ix_(ix, ix)], nan=0.0, posinf=0.0, neginf=0.0)
            return M, x.label, False
        if isinstance(x, str) and x == "edges":
            for e in gr._edges_list():
                a, b = idx[e._n1], idx[e._n2]
                M[a, b] += 1
                if not e._directed:
                    M[b, a] += 1 if a != b else 0
            return M, "edges", False
        ws = getattr(session, "workspaces", None)
        if isinstance(x, str) and x not in gr.node_schema and x not in gr.edge_schema \
                and ws and x in ws["stored"] and x != ws["current"]:
            data = ws["stored"][x]
            names = {n._name: i for n, i in idx.items()}
            for e in data["edges"]:
                s, t = data["nodes"][e["s"]], data["nodes"][e["t"]]
                if e.get("alive", True) and s.get("alive", True) and t.get("alive", True) \
                        and s["name"] in names and t["name"] in names:
                    a, b = names[s["name"]], names[t["name"]]
                    M[a, b] += 1
                    if not e["d"]:
                        M[b, a] += 1 if a != b else 0
            return M, f"graph {x}", False
        f = as_field(gr, x, what, (EDGE, NODE))
        if f.kind == EDGE:
            if kind is not None:
                raise GuessError(f"{what}: {f.name} is an edge field; it is used as it is, without a kind")
            for e in gr._edges_list():
                v = f.get(e)
                if v is None:
                    continue
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    raise GuessError(f"{what}: {f.name} has values that aren't numbers") from None
                a, b = idx[e._n1], idx[e._n2]
                M[a, b] += v
                if not e._directed and a != b:
                    M[b, a] += v
            return M, f.name, False
        kind = kind or ("difference" if _is_numeric(f) else "same")
        if kind == "same":
            v = [f.get(n) for n in nodes]
            M = np.array([[float(a is not None and a == b) for b in v] for a in v])
            return M, f"same {f.name}", False
        x = _numeric(f, nodes)
        if kind == "difference":
            return np.abs(x[:, None] - x[None, :]), f"{f.name} difference", False
        M = np.repeat(x[:, None], len(x), 1) if kind == "sender" else np.repeat(x[None, :], len(x), 0)
        return M, f"{kind} {f.name}", True

    def relations(specs, what):
        """The matrices, their labels and the cells to use (all ordered pairs
        if the ties are directed, else each pair once)."""
        nodes = g()._nodes_list()
        if len(nodes) < 3:
            raise GuessError(f"{what} needs at least 3 nodes")
        out = [relation(x, nodes, what) for x in specs]
        d = directed() or any(not np.allclose(M, M.T) for M, _l, asym in out if not asym)
        if not d and any(asym for _M, _l, asym in out):
            raise GuessError(f'{what}: "sender" and "receiver" need directed ties')
        ii, jj = np.nonzero(~np.eye(len(nodes), dtype=bool) if d else np.triu(np.ones((len(nodes),) * 2, bool), 1))
        return [M for M, _l, _a in out], [lab for _M, lab, _a in out], ii, jj, d

    session.dyadic_relation = relation          # ergm's edgecov reads relations the same way

    # ---- QAP -----------------------------------------------------------------
    @cmd
    def qapCorrelation(x, y, permutations=1000, seed=0):
        """The correlation between two relations over all pairs of nodes, e.g.
        qapCorrelation(freq, (dept, "same")): do frequent ties join people of
        the same department? The p-value comes from relabeling the nodes of y
        at random (QAP, Krackhardt 1988), which keeps each relation's
        structure intact. Returns {"r", "nullMean", "range95", "p",
        "permutations"}.

        Arguments:
            x             a relation: "edges", an edge field, another graph's
                          name, a matrix (communication(...),
                          readMatrix(...)), or a node field made dyadic:
                          (field, "same"), (field, "difference"), (field,
                          "sender") or (field, "receiver")
            y             the other relation, in the same forms
            permutations  how many random relabelings for the p-value
            seed          random seed, for repeatable results"""
        k = count(permutations)
        (X, Y), (lx, ly), ii, jj, _d = relations([x, y], "qapCorrelation")
        a = X[ii, jj]
        if a.std() == 0 or Y[ii, jj].std() == 0:
            raise GuessError("qapCorrelation: a relation with the same value for every pair has no correlation")
        corr = lambda b: float(np.corrcoef(a, b)[0, 1]) if b.std() > 0 else 0.0  # noqa: E731
        null = [corr(Y[p][:, p][ii, jj]) for _, p in zip(progress_range(k, "permutations"), perms(len(X), k, seed))]
        out = _result("r", corr(Y[ii, jj]), null, k)
        print(f"QAP correlation of {lx} and {ly}: r = {out['r']}, p = {out['p']} "
              f"(null mean {out['nullMean']}, 95% {out['range95'][0]} to {out['range95'][1]}; {k} permutations)")
        return out

    @cmd
    def qapRegression(y, predictors, permutations=1000, seed=0, method="dsp", logistic=False):
        """Regress one relation on others over all pairs of nodes (MR-QAP),
        with p-values from node permutations. Prints and returns the
        coefficients, standardized coefficients (odds ratios when logistic),
        p-values and R² (McFadden's when logistic).

        Arguments:
            y             the relation to explain, given as in qapCorrelation
            predictors    a list of relations, given as in qapCorrelation
            permutations  how many node permutations for the p-values
            seed          random seed, for repeatable results
            method        "dsp" permutes each predictor's part that the others
                          don't explain (double semi-partialling, Dekker,
                          Krackhardt and Snijders 2007), which stays reliable
                          when predictors are correlated; "y" permutes y
                          (Krackhardt 1988)
            logistic      true fits a logistic regression, for 0/1 ties (y
                          counts as 1 where it is above 0)

        Example: qapRegression("edges", [freq, (dept, "same")])"""
        k = count(permutations)
        method = str(method).lower()
        if method not in ("dsp", "y"):
            raise GuessError('method should be "dsp" or "y"')
        if isinstance(predictors, (Field, str)) or (isinstance(predictors, tuple) and len(predictors) == 2
                                                    and isinstance(predictors[1], str)):
            predictors = [predictors]
        mats, labels, ii, jj, d = relations([y] + list(predictors), "qapRegression")
        Ym, Xm = mats[0], mats[1:]
        if logistic:
            Ym = (Ym > 0).astype(float)
        fit = _logit if logistic else _ols
        yv = Ym[ii, jj]
        X = np.column_stack([np.ones(len(ii))] + [M[ii, jj] for M in Xm])
        if np.linalg.matrix_rank(X) < X.shape[1]:
            raise GuessError("qapRegression: a predictor is constant or a combination of the others")
        b, t, r2 = fit(X, yv)
        P = perms(len(Ym), k, seed)
        hits = np.zeros(len(b))
        if method == "y":
            for i, p in enumerate(P):
                progress(i, k, "permutations")
                hits += np.abs(fit(X, Ym[p][:, p][ii, jj])[1]) >= np.abs(t) - 1e-9
        else:
            for c in range(1, X.shape[1]):
                others = np.delete(X, c, 1)
                E = np.zeros_like(Ym)
                E[ii, jj] = X[:, c] - others @ np.linalg.lstsq(others, X[:, c], rcond=None)[0]
                if not d:
                    E[jj, ii] = E[ii, jj]
                for i, p in enumerate(P):
                    progress((c - 1) * k + i, (X.shape[1] - 1) * k, "permutations")
                    hits[c] += abs(fit(np.column_stack([others, E[p][:, p][ii, jj]]), yv)[1][-1]) >= abs(t[c]) - 1e-9
        r = lambda v: round(float(v), 4)  # noqa: E731
        sd = X.std(0)
        scale = np.exp(b) if logistic else b * sd / (yv.std() or 1)
        coefs = {}
        for c, name in enumerate(["intercept"] + labels[1:]):
            coefs[name] = {"coef": r(b[c]), ("oddsRatio" if logistic else "std"): None if c == 0 else r(scale[c]),
                           "p": None if c == 0 else r((1 + hits[c]) / (k + 1))}
        out = {"coefficients": coefs, "r2": r(r2), "dyads": len(yv), "permutations": k}
        session.say_table(["term", "coef", "odds ratio" if logistic else "std coef", "p"],
                          [[n, v["coef"], "" if c == 0 else list(v.values())[1], "" if c == 0 else v["p"]]
                           for c, (n, v) in enumerate(coefs.items())],
                          f"{'logistic ' if logistic else ''}MR-QAP of {labels[0]} ({method}, {k} permutations): "
                          f"{'pseudo-' if logistic else ''}R² {out['r2']}, {len(yv)} dyads")
        return out

    # ---- permutation tests of existing measures -------------------------------------
    @cmd
    def cugTest(measure, models=("density", "degrees"), field=None, samples=200, seed=0):
        """A conditional uniform graph (CUG) test: is a statistic of this
        network unusual for random networks that share some of its features?
        Returns a table, a row per model: observed, nullMean, range95 (middle
        95% of the random networks), pGreater and pLess (shares at least / at
        most as extreme, counting the observed network). Direction is kept;
        parallel edges count once.

        Arguments:
            measure  "transitivity", "clustering" (average local; both
                     follow direction in a directed network, as
                     transitivity(directed=true) and averageClustering(
                     directed=true)), "centralization" (Freeman's, of
                     degree, direction ignored),
                     "reciprocity", "degreeAssortativity", "averagePathLength"
                     and "diameter" (over pairs that can reach each other),
                     "components", or
                     with field: "eiIndex" and "assortativity" (the nodes keep
                     their values, the edges move). A function works too: it
                     gets a networkx graph and returns a number
            models   which random networks to compare with, each on the same
                     nodes: "density" (the same number of edges, placed at
                     random, G(n, m)) and/or "degrees" (every node keeps its
                     degree, edges rewired by swaps)
            field    the node field for "eiIndex" and "assortativity"
            samples  random networks drawn per model
            seed     random seed, for repeatable results

        Example: cugTest("transitivity")"""
        nx = __import__("networkx")
        k = count(samples)
        gr = g()
        dirn = directed()
        G = nx.DiGraph() if dirn else nx.Graph()
        G.add_nodes_from(n._name for n in gr._nodes_list())
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                G.add_edge(e._n1._name, e._n2._name)
                if dirn and not e._directed:
                    G.add_edge(e._n2._name, e._n1._name)
        val = None
        if field is not None:
            f = node_field(field, "cugTest")
            val = {n._name: f.get(n) for n in gr._nodes_list()}
        stat = _cug_measure(nx, measure, val, dirn)
        if isinstance(models, str):
            models = (models,)
        rng = np.random.default_rng(int(seed))
        m, nodes = G.number_of_edges(), list(G)
        ig = igr.module() if not callable(measure) else None
        if ig is not None:      # numpy null graphs straight into igraph's statistics
            stat = _cug_igraph(str(measure), None if val is None else [val[v] for v in nodes], dirn)
            idx = {v: i for i, v in enumerate(nodes)}
            A = np.array([(idx[a], idx[b]) for a, b in G.edges()], np.int64).reshape(-1, 2)
            G = ig.Graph(n=len(nodes), edges=A.tolist(), directed=dirn)
        obs = stat(G)
        rows = []
        for mi, model in enumerate(models):
            if model not in ("density", "degrees"):
                raise GuessError('models are "density" and "degrees"')
            null = []
            for i in range(k):
                progress(mi * k + i, len(models) * k, "random networks")
                s = int(rng.integers(2 ** 31))
                if ig is not None and model == "density":
                    with igr._Seeded(s):
                        R = ig.Graph.Erdos_Renyi(len(nodes), m=m, directed=dirn)
                elif ig is not None:
                    R = G.copy()
                    with igr._Seeded(s):
                        R.rewire(n=4 * m)      # trials, rejected ones included; networkx made 2m swaps
                elif model == "density":
                    R = nx.relabel_nodes(nx.gnm_random_graph(len(nodes), m, seed=s, directed=dirn),
                                         dict(enumerate(nodes)))
                else:
                    R = G.copy()
                    swap = nx.directed_edge_swap if dirn else nx.double_edge_swap
                    try:
                        swap(R, nswap=2 * m, max_tries=200 * m + 100, seed=s)
                    except Exception:      # too few edges to swap them all: keep the swaps made
                        pass
                null.append(stat(R))
            null = np.array([x for x in null if x is not None and np.isfinite(x)], float)
            if not len(null):
                raise GuessError(f"{measure} isn't defined on the {model} model's random networks")
            r = lambda v: round(float(v), 4)  # noqa: E731
            lo, hi = np.percentile(null, [2.5, 97.5])
            rows.append({"model": model, "observed": r(obs), "nullMean": r(null.mean()), "range95": [r(lo), r(hi)],
                         "pGreater": r((1 + (null >= obs - 1e-12).sum()) / (len(null) + 1)),
                         "pLess": r((1 + (null <= obs + 1e-12).sum()) / (len(null) + 1))})
        name = getattr(measure, "__name__", measure)
        print(f"CUG test of {name}: observed {rows[0]['observed']}; "
              + "; ".join(f"{x['model']} model mean {x['nullMean']} (p greater {x['pGreater']}, less {x['pLess']})"
                          for x in rows))
        return table(rows)

    @cmd
    def permutationTest(measure, field, permutations=1000, seed=0):
        """Compare a grouping measure with its values when the field's values
        are shuffled among the nodes, the ties staying where they are: is the
        grouping really tied to the network? Returns {"observed", "nullMean",
        "range95", "p", "permutations"}.

        Arguments:
            measure       "eiIndex", "assortativity" or "modularity" (as the
                          commands of those names)
            field         the node field the measure is taken over
            permutations  how many shuffles for the p-value
            seed          random seed, for repeatable results

        Example: permutationTest("eiIndex", dept)"""
        k = count(permutations)
        m = str(measure)
        if m not in ("eiIndex", "assortativity", "modularity"):
            raise GuessError('measure should be "eiIndex", "assortativity" or "modularity"')
        f = node_field(field, "permutationTest")
        gr = g()
        nodes = gr._nodes_list()
        vals = [f.get(n) for n in nodes]
        idx = {n: i for i, n in enumerate(nodes)}
        if m == "assortativity":
            keep = [i for i, v in enumerate(vals) if v is not None]
            pos = {i: j for j, i in enumerate(keep)}
            pairs = {(min(pos[idx[e._n1]], pos[idx[e._n2]]), max(pos[idx[e._n1]], pos[idx[e._n2]]))
                     for e in gr._edges_list() if e._n1 is not e._n2
                     and idx[e._n1] in pos and idx[e._n2] in pos}
            if not pairs:
                raise GuessError(f"no edges between nodes with a value of {f.name}")
            a, b = np.array(sorted(pairs)).T
            src, dst = np.concatenate([a, b]), np.concatenate([b, a])
            if f.type in ("INTEGER", "DOUBLE"):
                lab = np.array([float(vals[i]) for i in keep])

                def stat(L):
                    x, y = L[src], L[dst]
                    return float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 else 0.0
            else:
                ids = {v: c for c, v in enumerate(dict.fromkeys(vals[i] for i in keep))}
                lab = np.array([ids[vals[i]] for i in keep])

                def stat(L):
                    e = np.zeros((len(ids), len(ids)))
                    np.add.at(e, (L[src], L[dst]), 1)
                    e /= e.sum()
                    s = float((e.sum(0) * e.sum(1)).sum())
                    return (float(np.trace(e)) - s) / (1 - s) if s < 1 else 0.0
        else:
            ids = {v: c for c, v in enumerate(dict.fromkeys(vals))}
            lab = np.array([ids[v] for v in vals])
            if m == "eiIndex":
                es = [(idx[e._n1], idx[e._n2]) for e in gr._edges_list() if e._n1 is not e._n2]
                if not es:
                    raise GuessError("eiIndex needs some edges")
                a, b = np.array(es).T

                def stat(L):
                    inside = (L[a] == L[b]).mean()
                    return float(1 - 2 * inside)
            else:
                w = {}
                for e in gr._edges_list():        # as modularity(): repeated edges keep the last weight
                    x = e._vals.get("weight", 1.0)
                    w[frozenset((idx[e._n1], idx[e._n2]))] = x if isinstance(x, (int, float)) and x > 0 else 1e-9
                if not w:
                    raise GuessError("modularity needs some edges")
                pr = [tuple(p) * (2 if len(p) == 1 else 1) for p in w]
                a, b = np.array(pr).T
                wt = np.array(list(w.values()), float)
                deg = np.zeros(len(nodes))
                np.add.at(deg, a, wt)
                np.add.at(deg, b, wt)
                tot = wt.sum()

                def stat(L):
                    dc = np.bincount(L, deg, len(ids))
                    return float(wt[L[a] == L[b]].sum() / tot - ((dc / (2 * tot)) ** 2).sum())
        null = [stat(lab[p]) for p in perms(len(lab), k, seed)]
        out = _result("observed", stat(lab), null, k)
        print(f"{m}({f.name}) = {out['observed']}: null mean {out['nullMean']}, 95% "
              f"{out['range95'][0]} to {out['range95'][1]}, p = {out['p']} ({k} permutations)")
        return out

    # ---- node-level tests ----------------------------------------------------
    def node_data(fields, what):
        """Numeric arrays for the fields over the nodes having all of them."""
        fs = [node_field(f, what) for f in fields]
        nodes = [n for n in g()._nodes_list() if all(f.get(n) is not None for f in fs)]
        if len(nodes) < 3:
            raise GuessError(f"{what} needs at least 3 nodes with values")
        return fs, nodes

    def groups_of(y, group, what):
        fs, nodes = node_data([y, group], what)
        yv = _numeric(fs[0], nodes)
        keys = sorted({fs[1].get(n) for n in nodes}, key=lambda v: (str(type(v)), v))
        lab = np.array([keys.index(fs[1].get(n)) for n in nodes])
        return fs, yv, keys, lab

    @cmd
    def nodeTTest(y, group, permutations=1000, seed=0):
        """Compare the mean of a numeric node field between two groups. Nodes
        in a network aren't independent, so the p-value comes from shuffling
        y among the nodes (as UCINET's node-level t-test). Returns the two
        means and {"difference" (first minus second), "nullMean", "range95",
        "p", "permutations"}.

        Arguments:
            y             the numeric node field to compare
            group         a node field with exactly two values
            permutations  how many shuffles for the p-value
            seed          random seed, for repeatable results

        Example: nodeTTest(degree, gender)"""
        k = count(permutations)
        fs, yv, keys, lab = groups_of(y, group, "nodeTTest")
        if len(keys) != 2:
            raise GuessError(f"nodeTTest needs a field with two values; {fs[1].name} has {len(keys)} "
                             "(nodeAnova compares more)")
        one = lab == 0
        stat = lambda v: float(v[one].mean() - v[~one].mean())  # noqa: E731
        out = {"means": {keys[0]: round(float(yv[one].mean()), 4), keys[1]: round(float(yv[~one].mean()), 4)}}
        out.update(_result("difference", stat(yv), [stat(yv[p]) for p in perms(len(yv), k, seed)], k))
        print(f"{fs[0].name}: mean {out['means'][keys[0]]} for {keys[0]!r}, {out['means'][keys[1]]} for "
              f"{keys[1]!r}; difference {out['difference']}, p = {out['p']} ({k} permutations)")
        return out

    @cmd
    def nodeAnova(y, group, permutations=1000, seed=0):
        """Ask whether a numeric node field differs between groups (one-way
        analysis of variance). The F statistic's p-value comes from shuffling
        y among the nodes. Returns the group means, the share of variance the
        groups explain (r2, also as eta2, the name in sport and psychology
        papers) and {"F", "nullMean", "range95", "p", "permutations"}.

        Arguments:
            y             the numeric node field to compare
            group         the node field whose values are the groups
            permutations  how many shuffles for the p-value
            seed          random seed, for repeatable results

        Example: nodeAnova(betweenness, dept)"""
        k = count(permutations)
        fs, yv, keys, lab = groups_of(y, group, "nodeAnova")
        G, n = len(keys), len(yv)
        if G < 2 or G >= n:
            raise GuessError(f"nodeAnova needs between 2 groups and fewer groups than nodes ({fs[1].name} has {G})")
        sizes = np.bincount(lab, minlength=G)

        def stat(v):
            means = np.bincount(lab, v, G) / sizes
            ssb = (sizes * (means - v.mean()) ** 2).sum()
            ssw = ((v - means[lab]) ** 2).sum()
            return float(ssb / (G - 1) / (ssw / (n - G))) if ssw > 0 else float("inf")
        means = np.bincount(lab, yv, G) / sizes
        tss = ((yv - yv.mean()) ** 2).sum()
        out = {"means": {kk: round(float(m), 4) for kk, m in zip(keys, means)},
               "r2": round(float((sizes * (means - yv.mean()) ** 2).sum() / tss) if tss else 0.0, 4)}
        out["eta2"] = out["r2"]
        out.update(_result("F", stat(yv), [stat(yv[p]) for p in perms(n, k, seed)], k, greater=True))
        print(f"{fs[0].name} by {fs[1].name}: F = {out['F']}, r2 = {out['r2']}, p = {out['p']} ({k} permutations)")
        return out

    @cmd
    def nodeRegression(y, predictors, permutations=1000, seed=0, logistic=False):
        """Regress a numeric node field on others (ordinary least squares).
        p-values come from shuffling y among the nodes, as UCINET's
        node-level regression does. Nodes missing a value are left out.
        Prints and returns the coefficients, standardized coefficients,
        p-values and R².

        With logistic=true, y is a 0/1 outcome and the model is a logistic
        regression fitted by maximum likelihood, reported as SAS PROC
        LOGISTIC and R's glm do: coefficients with standard errors, Wald z
        and p, odds ratios, log-likelihood, AIC and McFadden's R². Those
        p-values come from the normal distribution, not from shuffles, so
        permutations and seed are not used. When a predictor separates the
        0s from the 1s perfectly the estimates have no finite value; the
        result then carries a "note" and no standard errors or p-values.

        Arguments:
            y             the numeric node field to explain (0/1 or
                          true/false when logistic)
            predictors    a list of numeric node fields
            permutations  how many shuffles for the p-values
            seed          random seed, for repeatable results
            logistic      true fits a logistic regression for a 0/1 y

        Example: nodeRegression(betweenness, [degree, age]),
        nodeRegression(fights, [female, grade], logistic=true)"""
        k = None if logistic else count(permutations)
        preds = [predictors] if isinstance(predictors, (Field, str)) else list(predictors)
        fs, nodes = node_data([y] + preds, "nodeRegression")
        yv = _numeric(fs[0], nodes)
        X = np.column_stack([np.ones(len(nodes))] + [_numeric(f, nodes) for f in fs[1:]])
        if np.linalg.matrix_rank(X) < X.shape[1]:
            raise GuessError("nodeRegression: a predictor is constant or a combination of the others")
        r = float                         # full precision in the result; the printed table rounds
        d = lambda v: "" if v is None else round(v, 4)  # noqa: E731
        names = ["intercept"] + [f.name for f in fs[1:]]
        if logistic:
            if not set(np.unique(yv)) <= {0.0, 1.0}:
                raise GuessError(f"nodeRegression with logistic=true needs {fs[0].name} to be 0/1 or true/false")
            if len(np.unique(yv)) < 2:
                raise GuessError(f"nodeRegression: {fs[0].name} is the same for every node; nothing to explain")
            f = _logit_fit(X, yv)
            sep = f["separated"]
            p = [math.erfc(abs(z) / math.sqrt(2)) for z in f["z"]]
            coefs = {name: {"coef": r(f["b"][c]), "se": None if sep else r(f["se"][c]),
                            "z": None if sep else r(f["z"][c]), "p": None if sep else r(p[c]),
                            "oddsRatio": None if c == 0 or sep else r(math.exp(f["b"][c]))}
                     for c, name in enumerate(names)}
            out = {"coefficients": coefs, "r2": r(f["r2"]), "logLik": r(f["ll"]),
                   "aic": r(-2 * f["ll"] + 2 * X.shape[1]), "nodes": len(nodes), "logistic": True}
            title = (f"logistic regression of {fs[0].name}: log-likelihood {d(out['logLik'])}, AIC {d(out['aic'])}, "
                     f"McFadden R² {d(out['r2'])}, {len(nodes)} nodes")
            if sep:
                out["note"] = ("perfect separation: some predictors split the 0s from the 1s exactly, so the "
                               "maximum-likelihood estimates are infinite; drop or merge those predictors")
                title += f" ({out['note']})"
            session.say_table(["term", "coef", "se", "z", "p", "odds ratio"],
                              [[n, d(v["coef"])] + [d(v[c]) for c in ("se", "z", "p", "oddsRatio")]
                               for n, v in coefs.items()], title)
            return out
        b, t, r2 = _ols(X, yv)
        hits = np.zeros(len(b))
        for p in perms(len(yv), k, seed):
            hits += np.abs(_ols(X, yv[p])[1]) >= np.abs(t) - 1e-9
        std = b * X.std(0) / (yv.std() or 1)
        coefs = {name: {"coef": r(b[c]), "std": None if c == 0 else r(std[c]),
                        "p": None if c == 0 else r((1 + hits[c]) / (k + 1))}
                 for c, name in enumerate(names)}
        out = {"coefficients": coefs, "r2": r(r2), "nodes": len(nodes), "permutations": k}
        session.say_table(["term", "coef", "std coef", "p"],
                          [[n, d(v["coef"]), d(v["std"]), d(v["p"])]
                           for n, v in coefs.items()],
                          f"regression of {fs[0].name} ({k} permutations): R² {d(out['r2'])}, {len(nodes)} nodes")
        return out

    # ---- autocorrelation and mixing ------------------------------------------------
    def ties_by(field, what):
        """(field, nodes with a value, 0/1 tie matrix among them, directed)."""
        f = node_field(field, what)
        gr = g()
        nodes = [n for n in gr._nodes_list() if f.get(n) is not None]
        idx = {n: i for i, n in enumerate(nodes)}
        W = np.zeros((len(nodes), len(nodes)))
        for e in gr._edges_list():
            a, b = idx.get(e._n1), idx.get(e._n2)
            if a is not None and b is not None and a != b:
                W[a, b] = 1
                if not e._directed:
                    W[b, a] = 1
        if W.sum() == 0 or len(nodes) < 3:
            raise GuessError(f"{what} needs ties between at least 3 nodes with a value of {f.name}")
        return f, nodes, W, directed()

    @cmd
    def autocorrelation(field, permutations=1000, seed=0):
        """Measure whether tied nodes have similar values of a numeric node
        field: Moran's I (like a correlation across the ties: above its
        expected value -1/(n-1) when neighbors are alike) and Geary's C (from
        squared differences across the ties: below 1 when neighbors are
        alike). p-values from shuffling the values among the nodes. Returns
        {"moran": {...}, "geary": {...}}, each with observed, expected,
        nullMean, range95 and p.

        Arguments:
            field         the numeric node field
            permutations  how many shuffles for the p-values
            seed          random seed, for repeatable results"""
        k = count(permutations)
        f, nodes, W, _d = ties_by(field, "autocorrelation")
        x = _numeric(f, nodes)
        n, S0 = len(x), W.sum()
        if x.std() == 0:
            raise GuessError(f"{f.name} has the same value for every node")
        ii, jj = np.nonzero(W)

        def stats(v):
            z = v - v.mean()
            zz = (z * z).sum()
            return (n / S0 * (z[ii] * z[jj]).sum() / zz,
                    (n - 1) * ((v[ii] - v[jj]) ** 2).sum() / (2 * S0 * zz))
        null = np.array([stats(x[p]) for p in perms(n, k, seed)])
        obs = stats(x)
        out = {"moran": {"expected": round(-1 / (n - 1), 4), **_result("observed", obs[0], null[:, 0], k)},
               "geary": {"expected": 1.0, **_result("observed", obs[1], null[:, 1], k)}}
        session.say_table(["statistic", "observed", "expected", "null mean", "p"],
                          [[name, v["observed"], v["expected"], v["nullMean"], v["p"]]
                           for name, v in (("Moran's I", out["moran"]), ("Geary's C", out["geary"]))],
                          f"autocorrelation of {f.name} over {int(S0 if _d else S0 / 2)} ties ({k} permutations)")
        return out

    def onehot(f, nodes):
        keys = sorted({f.get(n) for n in nodes}, key=lambda v: (str(type(v)), v))
        lab = np.array([keys.index(f.get(n)) for n in nodes])
        return keys, lab

    def block_counts(W, lab, K):
        H = np.zeros((len(lab), K))
        H[np.arange(len(lab)), lab] = 1
        return H.T @ W @ H

    @cmd
    def joinCounts(field, permutations=1000, seed=0):
        """Count the ties between each pair of values of a node field (join
        counts, Cliff and Ord 1981) next to the count expected if the values
        were spread at random over the nodes, their ratio (above 1: more ties
        than chance) and a p-value from shuffling the values among the nodes.
        It is mixingMatrix(field) with expected counts. Direction counts when
        the ties are directed. Returns the table.

        Arguments:
            field         the categorical node field
            permutations  how many shuffles for the p-values
            seed          random seed, for repeatable results"""
        k = count(permutations)
        f, nodes, W, d = ties_by(field, "joinCounts")
        keys, lab = onehot(f, nodes)
        K, n = len(keys), len(nodes)
        sizes = np.bincount(lab, minlength=K)
        T = W.sum() if d else W.sum() / 2
        pairs = [(a, b) for a in range(K) for b in range(K) if d or a <= b]

        def stat(L):
            C = block_counts(W, L, K)
            return np.array([C[a, b] / (1 if d or a != b else 2) for a, b in pairs])

        def expected(a, b):
            e = T * sizes[a] * (sizes[b] - (a == b)) / (n * (n - 1))
            return e * (2 if not d and a != b else 1)
        obs = stat(lab)
        null = np.array([stat(lab[p]) for p in perms(n, k, seed)])
        rows = []
        for c, (a, b) in enumerate(pairs):
            res = _result("observed", obs[c], null[:, c], k)
            e = expected(a, b)
            rows.append({"value1": keys[a], "value2": keys[b], "observed": int(obs[c]), "expected": round(float(e), 3),
                         "ratio": round(float(obs[c] / e), 3) if e else None, "p": res["p"]})
        return table(rows)

    @cmd
    def blockDensity(field, permutations=1000, seed=0):
        """Print the density of ties within and between the groups of a node
        field (the share of possible ties present; the diagonal is within each
        group) with the expected density, that of the whole network. It tests
        whether ties stay within groups: the difference between the density
        within groups and between them, against shuffling the field's values
        among the nodes. Returns {"density": {value: {value: d}}, "expected",
        "within", "between", "difference", "nullMean", "range95", "p",
        "permutations"}.

        Arguments:
            field         the node field whose values are the groups
            permutations  how many shuffles for the p-value
            seed          random seed, for repeatable results"""
        k = count(permutations)
        f, nodes, W, d = ties_by(field, "blockDensity")
        keys, lab = onehot(f, nodes)
        K, n = len(keys), len(nodes)
        sizes = np.bincount(lab, minlength=K)
        possible = np.outer(sizes, sizes) - np.diag(sizes)
        same = np.eye(K, dtype=bool)
        if not possible[same].sum() or not possible[~same].sum():
            raise GuessError(f"blockDensity needs groups with two or more nodes and at least two groups")

        def parts(L):
            C = block_counts(W, L, K)
            return C[same].sum() / possible[same].sum(), C[~same].sum() / possible[~same].sum()
        C = block_counts(W, lab, K)
        dens = np.divide(C, possible, out=np.full(C.shape, np.nan), where=possible > 0)
        within, between = parts(lab)
        null = [a - b for a, b in (parts(lab[p]) for p in perms(n, k, seed))]
        expected = W.sum() / (n * (n - 1))
        out = {"density": {a: {b: None if np.isnan(dens[i, j]) else round(float(dens[i, j]), 4)
                               for j, b in enumerate(keys)} for i, a in enumerate(keys)},
               "expected": round(float(expected), 4), "within": round(float(within), 4),
               "between": round(float(between), 4)}
        out.update(_result("difference", within - between, null, k))
        session.say_table([f.name] + [str(b) for b in keys],
                          [[str(a)] + ["" if v is None else v for v in out["density"][a].values()] for a in keys],
                          f"tie density by {f.name}; expected {out['expected']}")
        print(f"within {out['within']}, between {out['between']}: difference {out['difference']}, "
              f"p = {out['p']} ({k} permutations)")
        return out
