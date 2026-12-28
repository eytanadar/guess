"""Network autocorrelation models: regression of a node field when the nodes
influence each other through their ties, so ordinary regression's independent
errors don't hold.

    networkRegression(y, [x1, ...], model="lag")   network effects (lag) model
        y = rho W y + X b + e: each node's y leans towards its neighbours' y
    networkRegression(y, [x1, ...], model="error") network disturbances model
        y = X b + u, u = lambda W u + e: the unexplained parts are shared
    networkRegression(y, [x1, ...], model="both", errors=W2)  both terms, the
        error term on its own ties (sna::lnam's W1 and W2)

W is the adjacency among the nodes, row-normalised by default (so W y is the
mean of a node's neighbours). Fitted by maximum likelihood with the
concentrated likelihood and log|I - rho W| from the eigenvalues of W, as in
Ord, "Estimation methods for models of spatial interaction" (JASA 1975);
Doreian, "Estimating linear models with spatially distributed data"
(Sociological Methodology 1981); Anselin, Spatial Econometrics (1988);
Leenders, "Modeling social influence through network autocorrelation"
(Social Networks 2002). Written from the papers; numpy only.

    autologistic(y, [x1, ...])          a 0/1 node field whose chance leans
        towards the neighbours' values: logit P(y_i = 1 | rest) = x_i b +
        eta sum_j A_ij (y_j - mu_j), mu_j = expit(x_j b) when centred
        (Caragea and Kaiser, JABES 2009), mu_j = 0 when not (Besag, JRSS-B
        1974/1975). Fitted by maximum pseudolikelihood (Besag 1975).
    simulateAutologistic(fit, runs)     draws from a fitted model by Gibbs
        sampling
"""
import math

import numpy as np

from .inference import _numeric
from .model import EDGE, NODE, Field, GuessError, as_field

MODELS = ("lag", "error", "both")


def _p_normal(z):
    return math.erfc(abs(z) / math.sqrt(2))


def _p_chi2(x, df):
    x = max(x, 0.0)
    return math.erfc(math.sqrt(x / 2)) if df == 1 else math.exp(-x / 2)   # df 1 or 2 only


def _maximize(f, lo, hi):
    """Maximum of f on (lo, hi): a coarse grid, then golden section around the best."""
    grid = np.linspace(lo, hi, 41)[1:-1]
    vals = [f(x) for x in grid]
    i = int(np.argmax(vals))
    a, b = (grid[i - 1] if i else lo), (grid[i + 1] if i + 1 < len(grid) else hi)
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = f(c), f(d)
    while b - a > 1e-7:
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = f(d)
    x = (a + b) / 2
    return x, f(x)


def _range(W):
    """(eigenvalues, the open interval of p where I - p W stays invertible)."""
    eig = np.linalg.eigvals(W)
    if np.abs(eig.imag).max() < 1e-9:
        lo_e, hi_e = eig.real.min(), eig.real.max()
        lo, hi = (1 / lo_e if lo_e < -1e-12 else -1e3), (1 / hi_e if hi_e > 1e-12 else 1e3)
    else:
        r = np.abs(eig).max()
        lo, hi = -1 / r, 1 / r
    return eig, (lo + 1e-6 * abs(lo), hi - 1e-6 * abs(hi))


def fit(y, X, W, model, W2=None):
    """Maximum-likelihood fit: dict of b, rho, lam, s2, ll, cov (covariance of
    (b..., rho?, lam?, s2) from the numeric Hessian), ols_ll. W carries the
    lag term, W2 (default W) the error term."""
    n, k = X.shape
    W2 = W if W2 is None else W2
    eig, (lo, hi) = _range(W)
    eig2, (lo2, hi2) = (eig, (lo, hi)) if W2 is W else _range(W2)

    def logdet(p, e):
        return float(np.log(np.abs(1 - p * e)).sum())

    Wy, W2y, WWy, WX = W @ y, W2 @ y, W2 @ (W @ y), W2 @ X

    def resid_parts(rho, lam):
        ys = y - rho * Wy - lam * W2y + rho * lam * WWy   # (I - lam W2)(I - rho W) y
        return ys, X - lam * WX                           # (I - lam W2) X

    def conc(rho, lam):
        ys, Xs = resid_parts(rho, lam)
        b = np.linalg.lstsq(Xs, ys, rcond=None)[0]
        e = ys - Xs @ b
        s2 = e @ e / n
        return logdet(rho, eig) + logdet(lam, eig2) - n / 2 * (math.log(2 * math.pi * s2) + 1), b, s2

    rho = lam = 0.0
    if model == "lag":
        rho, _ = _maximize(lambda p: conc(p, 0.0)[0], lo, hi)
    elif model == "error":
        lam, _ = _maximize(lambda p: conc(0.0, p)[0], lo2, hi2)
    else:
        best = lambda p: _maximize(lambda q: conc(p, q)[0], lo2, hi2)   # noqa: E731
        rho, _ = _maximize(lambda p: best(p)[1], lo, hi)
        lam = best(rho)[0]
    ll, b, s2 = conc(rho, lam)
    ols_ll = conc(0.0, 0.0)[0]

    has_r, has_l = model in ("lag", "both"), model in ("error", "both")

    def full(theta):
        bb = theta[:k]
        i = k
        r_ = theta[i] if has_r else 0.0
        i += has_r
        l_ = theta[i] if has_l else 0.0
        i += has_l
        v = theta[i]
        if v <= 0:
            return -np.inf
        ys, Xs = resid_parts(r_, l_)
        e = ys - Xs @ bb
        return logdet(r_, eig) + logdet(l_, eig2) - n / 2 * math.log(2 * math.pi * v) - e @ e / (2 * v)

    theta = np.concatenate([b, [rho] * has_r, [lam] * has_l, [s2]])
    m = len(theta)
    h = 1e-4 * np.maximum(np.abs(theta), 1e-2)
    H = np.zeros((m, m))
    for i in range(m):
        for j in range(i, m):
            ei, ej = np.eye(m)[i] * h[i], np.eye(m)[j] * h[j]
            H[i, j] = H[j, i] = (full(theta + ei + ej) - full(theta + ei - ej)
                                 - full(theta - ei + ej) + full(theta - ei - ej)) / (4 * h[i] * h[j])
    cov = np.linalg.pinv(-H)
    return {"b": b, "rho": rho, "lam": lam, "s2": s2, "ll": ll, "ols_ll": ols_ll, "cov": cov,
            "params": m, "extra": has_r + has_l}


def _weights(session, nodes, spec, what):
    """n x n tie strengths among nodes, W[i, j] for the tie from i to j: the
    graph's edges (spec None or "edges"), an edge field as strengths, another
    graph of the session by name, or a node matrix."""
    gr = session.graph
    idx = {v: i for i, v in enumerate(nodes)}
    W = np.zeros((len(nodes), len(nodes)))
    ws = getattr(session, "workspaces", None)
    if hasattr(spec, "values") and hasattr(spec, "nodes") and hasattr(spec, "label"):   # communication, readMatrix
        pos = {v: i for i, v in enumerate(spec.nodes)}
        if any(v not in pos for v in nodes):
            raise GuessError(f"{what}: the matrix {spec.label!r} lacks some of the nodes")
        ix = [pos[v] for v in nodes]
        W = np.nan_to_num(np.asarray(spec.values, float)[np.ix_(ix, ix)], nan=0.0, posinf=0.0, neginf=0.0)
    elif isinstance(spec, str) and spec != "edges" and spec not in gr.edge_schema \
            and ws and spec in ws["stored"] and spec != ws["current"]:
        data = ws["stored"][spec]
        names = {v._name: i for v, i in idx.items()}
        for e in data["edges"]:
            s, t = data["nodes"][e["s"]], data["nodes"][e["t"]]
            if e.get("alive", True) and s.get("alive", True) and t.get("alive", True) \
                    and s["name"] in names and t["name"] in names:
                a, b = names[s["name"]], names[t["name"]]
                W[a, b] += 1
                if not e["d"]:
                    W[b, a] += 1
    else:
        wf = None if spec in (None, "edges") else as_field(gr, spec, what, (EDGE,))
        for e in gr._edges_list():
            a, b = idx.get(e._n1), idx.get(e._n2)
            if a is None or b is None:
                continue
            w = 1.0 if wf is None else float(wf.get(e) or 0)
            W[a, b] += w
            if not e._directed:
                W[b, a] += w
    np.fill_diagonal(W, 0)
    if not W.any():
        raise GuessError(f"{what}: no ties among the nodes with values")
    return W


def _autologistic_pl(y, X, A, centered):
    """Maximum pseudolikelihood fit: (b, eta, log pseudolikelihood, fitted
    conditional probabilities)."""
    from .latentspace import lbfgs
    k = X.shape[1]

    def parts(th):
        b, eta = th[:k], th[k]
        mu = 1 / (1 + np.exp(-(X @ b))) if centered else np.zeros(len(y))
        s = A @ (y - mu)
        return b, eta, mu, s, X @ b + eta * s

    def f(th):
        b, eta, mu, s, lin = parts(th)
        r = y - 1 / (1 + np.exp(-lin))
        gb = X.T @ r - (eta * X.T @ (mu * (1 - mu) * (A.T @ r)) if centered else 0)
        return -float((y * lin - np.logaddexp(0, lin)).sum()), -np.append(gb, r @ s)

    th, nlpl = lbfgs(f, np.zeros(k + 1), iters=2000, tol=1e-13)
    b, eta, _mu, _s, lin = parts(th)
    return b, float(eta), -nlpl, 1 / (1 + np.exp(-lin))


def _autologistic_draw(b, eta, X, A, centered, rng, sweeps=None):
    """One draw. eta >= 0 (neighbours attract): exact, by coupling from the
    past (Propp and Wilson 1996) with the all-0 and all-1 chains, which
    sandwich every other start because the update is monotone. Otherwise, or
    when sweeps is given: the state after that many Gibbs sweeps (default
    1000) from independent draws."""
    n = len(X)
    mu = 1 / (1 + np.exp(-(X @ b)))
    base = X @ b - eta * (A @ mu if centered else 0)
    color = np.full(n, -1)
    for i in range(n):                         # greedy colouring: nodes of one colour are updated together
        used, c = set(color[A[i] != 0].tolist()), 0
        while c in used:
            c += 1
        color[i] = c
    groups = [np.flatnonzero(color == c) for c in range(color.max() + 1)]

    from . import ergmkernel
    k = ergmkernel.stats_backend()
    order = np.concatenate(groups)
    csr = ergmkernel.autologistic_csr(A) if k is not None else None

    def run(y, U):                         # one sweep per row of uniforms U
        if k is not None:                      # the same sweeps compiled (kernel/stats_kernel.c), same uniforms
            ergmkernel.autologistic(k, csr, base, eta, order, y, U)
            return
        for u in U:
            for ix in groups:
                y[ix] = u[ix] < 1 / (1 + np.exp(-(base[ix] + eta * (A[ix] @ y))))

    if sweeps is not None or eta < 0 or (A < 0).any():
        y = (rng.random(n) < mu).astype(float)
        left = 1000 if sweeps is None else int(sweeps)
        while left > 0:                        # rng.random((m, n)) is the same stream as m rng.random(n)
            m = min(left, 1000)
            run(y, rng.random((m, n)))
            left -= m
        return y
    us = [rng.random(n)]                       # us[t]: the uniforms of the sweep t + 1 steps before time 0
    while True:
        lo, hi = np.zeros(n), np.ones(n)
        U = np.array(us[::-1])
        run(lo, U)
        run(hi, U)
        if (lo == hi).all():
            return lo
        if len(us) >= 1 << 16:                 # strong attraction: coupling can take astronomically long
            raise GuessError("exact draws did not couple within 65536 sweeps (eta is large); "
                             "pass sweeps= for Gibbs draws instead, e.g. sweeps=1000")
        us += [rng.random(n) for _ in range(len(us))]


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def networkRegression(y, predictors, model="lag", weight=None, normalize=True, errors=None):
        """Regress a node field on other numeric node fields while letting
        nodes influence their neighbours (a network autocorrelation model).
        W[i, j] is the tie from i to j: on directed graphs a node is
        influenced by those it points to. Nodes missing a value are left out,
        with their ties. Fitted by maximum likelihood; prints and returns
        coefficients with standard errors, z and p, rho/lambda, sigma²,
        log-likelihood, AIC and a likelihood-ratio test against ordinary
        regression.

        Arguments:
            y           the numeric node field to explain
            predictors  a list of numeric node fields to explain it with
            model       "lag" (network effects): y = rho W y + X b + e, where
                        W y is the average of a node's neighbours' y; rho > 0
                        means nodes resemble those they are tied to beyond
                        what the predictors explain. "error" (network
                        disturbances): the errors are correlated through the
                        ties instead (lambda). "both" fits both terms, which
                        are hard to tell apart with one W, so give the
                        error term its own ties with errors= (the model R's
                        sna::lnam fits with W1 and W2)
            weight      edge field to use as tie strengths (default: every
                        tie 1)
            normalize   false keeps raw sums of neighbours instead of
                        averages (rows of nodes with no ties stay zero)
            errors      the ties that carry the error term ("error" and
                        "both" models; default: the same as the lag term):
                        "edges", an edge field (as tie strengths), the name
                        of another graph of the session (nodes matched by
                        name) or a matrix (communication(...),
                        readMatrix(...)); normalize applies to it too

        Example: networkRegression(wealth, [degree], model="lag"),
        networkRegression(wealth, [degree], model="both", errors="friends")"""
        if model not in MODELS:
            raise GuessError('model should be "lag", "error" or "both"')
        if errors is not None and model == "lag":
            raise GuessError('networkRegression: errors= is for the "error" and "both" models')
        gr = session.graph
        preds = [predictors] if isinstance(predictors, (Field, str)) else list(predictors)
        fs = [as_field(gr, f, "networkRegression", (NODE,)) for f in [y] + preds]
        nodes = [v for v in gr._nodes_list() if all(f.get(v) is not None for f in fs)]
        if len(nodes) < len(fs) + 3:
            raise GuessError("networkRegression needs more nodes with values than terms")
        yv = _numeric(fs[0], nodes)
        X = np.column_stack([np.ones(len(nodes))] + [_numeric(f, nodes) for f in fs[1:]])
        if np.linalg.matrix_rank(X) < X.shape[1]:
            raise GuessError("networkRegression: a predictor is constant or a combination of the others")
        e = yv - X @ np.linalg.lstsq(X, yv, rcond=None)[0]
        if e @ e <= 1e-12 * max(yv @ yv, 1):
            raise GuessError(f"networkRegression: the predictors fit {fs[0].name} exactly; nothing left to model")
        W = _weights(session, nodes, weight, "networkRegression")
        W2 = None if errors is None else _weights(session, nodes, errors, "networkRegression: errors")
        if normalize:
            rows = lambda M: np.divide(M, M.sum(1, keepdims=True), out=np.zeros_like(M),  # noqa: E731
                                       where=M.sum(1, keepdims=True) != 0)
            W, W2 = rows(W), (None if W2 is None else rows(W2))
        res = fit(yv, X, W, model, W2)

        r = lambda v: round(float(v), 4)  # noqa: E731
        se = np.sqrt(np.maximum(np.diag(res["cov"]), 0))

        def term(est, s):
            z = est / s if s > 0 else 0.0
            return {"coef": r(est), "se": r(s), "z": r(z), "p": r(_p_normal(z))}
        names = ["intercept"] + [f.name for f in fs[1:]]
        k = len(names)
        coefs = {nm: term(res["b"][c], se[c]) for c, nm in enumerate(names)}
        out: dict = {"coefficients": coefs}
        i = k
        if model in ("lag", "both"):
            out["rho"] = term(res["rho"], se[i])
            i += 1
        if model in ("error", "both"):
            out["lambda"] = term(res["lam"], se[i])
        lr = 2 * (res["ll"] - res["ols_ll"])
        out.update({"sigma2": r(res["s2"]), "logLik": r(res["ll"]), "aic": r(-2 * res["ll"] + 2 * res["params"]),
                    "lr": r(lr), "lrP": r(_p_chi2(lr, res["extra"])), "nodes": len(nodes), "model": model})
        rows = [[nm, v["coef"], v["se"], v["z"], v["p"]] for nm, v in coefs.items()]
        rows += [[nm, out[nm]["coef"], out[nm]["se"], out[nm]["z"], out[nm]["p"]]
                 for nm in ("rho", "lambda") if nm in out]
        session.say_table(["term", "coef", "se", "z", "p"], rows,
                          f"network {model} model of {fs[0].name}, {len(nodes)} nodes: log-likelihood "
                          f"{out['logLik']}, AIC {out['aic']}, sigma² {out['sigma2']}; "
                          f"vs ordinary regression LR {out['lr']}, p = {out['lrP']}")
        return out

    def autologistic_data(y, preds, what):
        gr = session.graph
        fs = [as_field(gr, f, what, (NODE,)) for f in [y] + preds]
        nodes = [v for v in gr._nodes_list() if all(f.get(v) is not None for f in fs)]
        if len(nodes) < len(preds) + 3:
            raise GuessError(f"{what} needs more nodes with values than terms")
        X = np.column_stack([np.ones(len(nodes))] + [_numeric(f, nodes) for f in fs[len(fs) - len(preds):]])
        W = _weights(session, nodes, None, what)
        return fs, nodes, X, np.maximum(W, W.T)

    @cmd
    def autologistic(y, predictors=None, centered=True, name="autologistic_p"):
        """Fit an autologistic model to a 0/1 node field: a logistic
        regression in which each node's chance of a 1 also leans towards its
        neighbours' values, logit P(y_i = 1 | the rest) = intercept + x_i b
        + eta sum_j (y_j - mu_j) over i's neighbours. Centred (the default,
        Caragea and Kaiser 2009; R's ngspatial::autologistic), mu_j is node
        j's chance with no neighbour effect, so b keeps its plain logistic
        meaning; not centred (Besag 1975), mu_j = 0 and eta counts the
        neighbours with a 1. Fitted by maximum pseudolikelihood; ties count
        in both directions; nodes missing a value are left out with their
        ties. Stores each node's fitted chance given its neighbours in a
        node field and returns the coefficients (eta among them), the log
        pseudolikelihood and the training error (share of nodes on the wrong
        side of 0.5). No standard errors: pseudolikelihood ones are too
        small; simulate from the fit with simulateAutologistic to judge.

        Arguments:
            y           the 0/1 (or true/false) node field
            predictors  a list of numeric node fields (default: none, only
                        an intercept)
            centered    false fits Besag's uncentred model
            name        the node field that gets the fitted chances

        Example: autologistic(ICSC), autologistic(ICSC, [degree], centered=false)"""
        preds = [] if predictors is None else [predictors] if isinstance(predictors, (Field, str)) else list(predictors)
        fs, nodes, X, A = autologistic_data(y, preds, "autologistic")
        yv = _numeric(fs[0], nodes)
        if not set(np.unique(yv)) <= {0.0, 1.0} or len(np.unique(yv)) < 2:
            raise GuessError(f"autologistic needs {fs[0].name} to be 0/1 with both values present")
        b, eta, lpl, p = _autologistic_pl(yv, X, A, bool(centered))
        fld = session.graph.addNodeField(name, "DOUBLE", None)
        for v, x in zip(nodes, p):
            fld.set(v, float(x))
        names = ["intercept"] + [f.name for f in fs[1:]]
        out = {"coefficients": {**{nm: float(x) for nm, x in zip(names, b)}, "eta": eta},
               "logPL": float(lpl), "error": float(np.mean((p > 0.5) != (yv == 1))),
               "nodes": len(nodes), "centered": bool(centered), "field": fs[0].name, "predictors": names[1:]}
        if np.abs(np.append(b, eta)).max() > 15:
            out["note"] = "very large coefficients: a predictor nearly separates the 0s from the 1s"
        session.say_table(["term", "coef"], [[nm, round(v, 6)] for nm, v in out["coefficients"].items()],
                          f"{'centred' if centered else 'uncentred'} autologistic model of {fs[0].name}, "
                          f"{len(nodes)} nodes: log pseudolikelihood {lpl:.4f}, training error {out['error']:.4f}"
                          + (f" ({out['note']})" if "note" in out else ""))
        return out

    @cmd
    def simulateAutologistic(fit, runs=1, sweeps=None, seed=0):
        """Draw 0/1 node values from a fitted autologistic model by Gibbs
        sampling, in which each sweep redraws every node given its
        neighbours. When eta >= 0 (alike neighbours) each draw is exact, by
        coupling from the past (Propp and Wilson 1996), as R's
        ngspatial::rautologistic draws; when eta < 0 each run starts from
        independent draws and keeps the state after 1000 sweeps. Uses the graph's current ties and the fit's
        predictor fields, over the nodes the fit used. Returns a list with one {node: 0 or 1} per run; put
        one in a field with setField(draw, "sim").

        Arguments:
            fit     the result of autologistic
            runs    how many draws
            sweeps  Gibbs sweeps per draw instead of exact draws (the
                    default for eta < 0 is 1000)
            seed    random seed

        Example: sims = simulateAutologistic(autologistic(ICSC), runs=100)"""
        if not isinstance(fit, dict) or "centered" not in fit or "predictors" not in fit:
            raise GuessError("simulateAutologistic needs the result of autologistic(...)")
        _f, nodes, X, A = autologistic_data(fit["field"], list(fit["predictors"]), "simulateAutologistic")
        c = fit["coefficients"]
        b = np.array([c["intercept"]] + [c[p] for p in fit["predictors"]])
        rng = np.random.default_rng(seed)
        return [dict(zip(nodes, map(int, _autologistic_draw(b, c["eta"], X, A, fit["centered"], rng, sweeps))))
                for _ in range(int(runs))]
