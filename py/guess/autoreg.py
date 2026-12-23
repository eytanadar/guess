"""Network autocorrelation models: regression of a node field when the nodes
influence each other through their ties, so ordinary regression's independent
errors don't hold.

    networkRegression(y, [x1, ...], model="lag")   network effects (lag) model
        y = rho W y + X b + e: each node's y leans towards its neighbours' y
    networkRegression(y, [x1, ...], model="error") network disturbances model
        y = X b + u, u = lambda W u + e: the unexplained parts are shared
    networkRegression(y, [x1, ...], model="both")  both terms

W is the adjacency among the nodes, row-normalised by default (so W y is the
mean of a node's neighbours). Fitted by maximum likelihood with the
concentrated likelihood and log|I - rho W| from the eigenvalues of W, as in
Ord, "Estimation methods for models of spatial interaction" (JASA 1975);
Doreian, "Estimating linear models with spatially distributed data"
(Sociological Methodology 1981); Anselin, Spatial Econometrics (1988);
Leenders, "Modeling social influence through network autocorrelation"
(Social Networks 2002). Written from the papers; numpy only.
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


def fit(y, X, W, model):
    """Maximum-likelihood fit: dict of b, rho, lam, s2, ll, cov (covariance of
    (b..., rho?, lam?, s2) from the numeric Hessian), ols_ll."""
    n, k = X.shape
    eig = np.linalg.eigvals(W)
    if np.abs(eig.imag).max() < 1e-9:
        lo_e, hi_e = eig.real.min(), eig.real.max()
        lo, hi = (1 / lo_e if lo_e < -1e-12 else -1e3), (1 / hi_e if hi_e > 1e-12 else 1e3)
    else:
        r = np.abs(eig).max()
        lo, hi = -1 / r, 1 / r
    lo, hi = lo + 1e-6 * abs(lo), hi - 1e-6 * abs(hi)

    def logdet(p):
        return float(np.log(np.abs(1 - p * eig)).sum())

    Wy, WWy, WX = W @ y, W @ (W @ y), W @ X

    def resid_parts(rho, lam):
        ys = y - (rho + lam) * Wy + rho * lam * WWy      # (I - lam W)(I - rho W) y
        return ys, X - lam * WX                           # (I - lam W) X

    def conc(rho, lam):
        ys, Xs = resid_parts(rho, lam)
        b = np.linalg.lstsq(Xs, ys, rcond=None)[0]
        e = ys - Xs @ b
        s2 = e @ e / n
        return logdet(rho) + logdet(lam) - n / 2 * (math.log(2 * math.pi * s2) + 1), b, s2

    rho = lam = 0.0
    if model == "lag":
        rho, _ = _maximize(lambda p: conc(p, 0.0)[0], lo, hi)
    elif model == "error":
        lam, _ = _maximize(lambda p: conc(0.0, p)[0], lo, hi)
    else:
        best = lambda p: _maximize(lambda q: conc(p, q)[0], lo, hi)   # noqa: E731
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
        return logdet(r_) + logdet(l_) - n / 2 * math.log(2 * math.pi * v) - e @ e / (2 * v)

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


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def networkRegression(y, predictors, model="lag", weight=None, normalize=True):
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
                        are hard to tell apart with one W, so treat it with
                        care
            weight      edge field to use as tie strengths (default: every
                        tie 1)
            normalize   false keeps raw sums of neighbours instead of
                        averages (rows of nodes with no ties stay zero)

        Example: networkRegression(wealth, [degree], model="lag")"""
        if model not in MODELS:
            raise GuessError('model should be "lag", "error" or "both"')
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
        wf = None if weight is None else as_field(gr, weight, "networkRegression", (EDGE,))
        idx = {v: i for i, v in enumerate(nodes)}
        W = np.zeros((len(nodes), len(nodes)))
        for e in gr._edges_list():
            a, b = idx.get(e._n1), idx.get(e._n2)
            if a is None or b is None or a == b:
                continue
            w = 1.0 if wf is None else float(wf.get(e) or 0)
            W[a, b] += w
            if not e._directed:
                W[b, a] += w
        if not W.any():
            raise GuessError("networkRegression needs ties among the nodes with values")
        if normalize:
            rs = W.sum(1, keepdims=True)
            W = np.divide(W, rs, out=np.zeros_like(W), where=rs != 0)
        res = fit(yv, X, W, model)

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
