"""Networks estimated from measured variables, written from the published methods:

    makeFromPartialCorrelations(file)   Gaussian graphical model: EBIC-selected graphical lasso
                                        (Friedman, Hastie & Tibshirani 2008; Foygel & Drton 2010;
                                        Epskamp & Fried 2018), as psychological networks use
    networkStability()                  bootstrapped edge intervals and the correlation-stability
                                        coefficient of centrality (Epskamp, Borsboom & Fried 2018)
                                        ggmModSelect, Ising (van Borkulo et al. 2014) and mixed
                                        (Haslbeck & Waldorp 2020) models by L1 node-wise regression;
                                        polychoric correlations (Olsson 1979), as qgraph's cor_auto
    differenceTest(a, b)                bootstrapped difference test of centralities or edges
    netSimulator()                      sensitivity and specificity by sample size, simulated
    bridgeCentrality(field)             bridge strength, expected influence, closeness, betweenness
                                        (Jones, Ma & McNally 2019)
    makeFromCoexpression(file)          weighted gene co-expression modules: soft threshold by
                                        scale-free fit, topological overlap, tree cut, eigengene
                                        merging (Zhang & Horvath 2005; Langfelder & Horvath 2008)
    eigengenes(traits)                  module eigengenes and their correlation with sample traits
    makeFromPartialCorrelations(file, method="mb" | "correlation" | "partial1", select="stars" | "ric")
                                        more variables than rows, as huge: Meinshausen & Bühlmann
                                        2006, StARS (Liu, Roeder & Wasserman 2010); correlation tests
                                        with Fisher z and Benjamini-Hochberg (Kolaczyk & Csárdi ch. 7)

numpy only. The graphical lasso is solved by ADMM (Boyd et al. 2011).
"""
import csv
import math

import numpy as np

from .algorithms import store_partition
from .model import DOUBLE, NODE, GSet, GuessError, as_field


# ---- reading a numeric table ------------------------------------------------

def read_table(filename, id=None, columns=None):  # noqa: A002
    """Rows of a CSV/TSV: (header, rows as dicts, numeric column names). A
    column named id (or id=...) and text columns are not numeric data."""
    with open(filename, encoding="utf-8-sig", errors="replace", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        delim = "\t" if sample.count("\t") > sample.count(",") else ","
        rows = list(csv.DictReader(fh, delimiter=delim))
    if not rows:
        raise GuessError(f"{filename} has no rows")
    cols = list(rows[0])
    if id is not None and id not in cols:
        raise GuessError(f"no column {id!r} (columns: {', '.join(cols)})")

    def numeric(c):
        try:
            [float(r[c]) for r in rows if r[c] not in ("", None, "NA")]
            return any(r[c] not in ("", None, "NA") for r in rows)
        except ValueError:
            return False
    skip = {id} if id else {c for c in cols if c.lower() == "id"}
    use = [c for c in (columns or cols) if c not in skip]
    bad = [c for c in use if c not in cols or not numeric(c)]
    if columns and bad:
        raise GuessError(f"not numeric columns: {', '.join(bad)}")
    use = [c for c in use if c not in bad]
    if len(use) < 2:
        raise GuessError("need at least two numeric columns")
    return cols, rows, use


def matrix(rows, use):
    """The numeric columns as a float matrix; blanks are NaN."""
    return np.array([[float(r[c]) if r[c] not in ("", None, "NA") else np.nan for c in use] for r in rows])


def ranks(X):
    """Column ranks with ties averaged (for Spearman correlations)."""
    out = np.empty_like(X)
    for j in range(X.shape[1]):
        _, inv, cnt = np.unique(X[:, j], return_inverse=True, return_counts=True)
        out[:, j] = (np.cumsum(cnt) - (cnt - 1) / 2)[inv]
    return out


# ---- normal distribution helpers (no scipy) --------------------------------

def norm_cdf(x):
    """Standard normal CDF; Abramowitz & Stegun 7.1.26 for erf (error < 1.5e-7)."""
    x = np.asarray(x, float)
    z = np.abs(x) / math.sqrt(2)
    t = 1 / (1 + 0.3275911 * z)
    erf = 1 - t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * np.exp(-z * z)
    return 0.5 * (1 + np.sign(x) * erf)


def norm_pdf(x):
    return np.exp(-0.5 * np.asarray(x, float) ** 2) / math.sqrt(2 * math.pi)


def norm_ppf(p):
    """Inverse standard normal CDF (Acklam's rational approximation, ~1e-9)."""
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12)
    q = np.minimum(p, 1 - p)
    r = np.sqrt(-2 * np.log(q))
    tail = (((((c[0] * r + c[1]) * r + c[2]) * r + c[3]) * r + c[4]) * r + c[5]) / \
        ((((d[0] * r + d[1]) * r + d[2]) * r + d[3]) * r + 1)
    u = p - 0.5
    v = u * u
    mid = (((((a[0] * v + a[1]) * v + a[2]) * v + a[3]) * v + a[4]) * v + a[5]) * u / \
        (((((b[0] * v + b[1]) * v + b[2]) * v + b[3]) * v + b[4]) * v + 1)
    return np.where(q < 0.02425, np.where(p < 0.5, tail, -tail), mid)


# ---- polychoric and polyserial correlations ---------------------------------

_GL = np.polynomial.legendre.leggauss(40)


def thresholds(x):
    """The normal cut points that give an ordinal column its observed shares."""
    _, cnt = np.unique(x, return_counts=True)
    return norm_ppf(np.cumsum(cnt)[:-1] / cnt.sum())


def polychoric(x, y):
    """Polychoric correlation of two ordinal columns: the correlation of two
    normal variables cut at thresholds (from the marginal shares) that best
    reproduces their table of counts (maximum likelihood, two-step)."""
    _, xi = np.unique(x, return_inverse=True)
    _, yi = np.unique(y, return_inverse=True)
    T = np.zeros((xi.max() + 1, yi.max() + 1))
    np.add.at(T, (xi, yi), 1)
    if T.shape[0] < 2 or T.shape[1] < 2:
        return 0.0
    A = np.concatenate([[-8.0], thresholds(x), [8.0]])
    B = np.concatenate([[-8.0], thresholds(y), [8.0]])
    nodes, weights = _GL

    def loglik(r):
        s = math.sqrt(1 - r * r)
        # F[i, j] = P(X < A_i, Y < B_j), integrating over x from -8 to A_i
        half = (A + 8) / 2
        xs = -8 + half[:, None] * (nodes[None, :] + 1)                  # (a, k)
        inner = norm_cdf((B[None, None, :] - r * xs[:, :, None]) / s)   # (a, k, b)
        F = ((weights[None, :, None] * norm_pdf(xs)[:, :, None] * inner).sum(1)) * half[:, None]
        cell = np.diff(np.diff(F, axis=0), axis=1)
        return float((T * np.log(np.maximum(cell, 1e-300))).sum())
    lo, hi = -0.999, 0.999
    g = (math.sqrt(5) - 1) / 2
    c, d = hi - g * (hi - lo), lo + g * (hi - lo)
    fc, fd = loglik(c), loglik(d)
    for _ in range(40):
        if fc > fd:
            hi, d, fd = d, c, fc
            c = hi - g * (hi - lo)
            fc = loglik(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + g * (hi - lo)
            fd = loglik(d)
    return (lo + hi) / 2


def polyserial(x, y):
    """Polyserial correlation of a continuous x and an ordinal y (Olsson,
    Drasgow & Dorans' two-step estimate: r * sd(y) / sum of normal densities
    at y's thresholds)."""
    _, yi = np.unique(y, return_inverse=True)
    dens = norm_pdf(thresholds(y)).sum()
    if dens == 0 or x.std() == 0 or yi.std() == 0:
        return 0.0
    r = np.corrcoef(x, yi)[0, 1] * yi.std() / dens
    return float(np.clip(r, -0.999, 0.999))


def ordinal(col, most=7):
    v = np.unique(col)
    return len(v) <= most and np.allclose(v, np.round(v))


def near_pd(C):
    """The nearest correlation matrix with positive eigenvalues (clip and rescale)."""
    w, Q = np.linalg.eigh(C)
    if w.min() > 1e-8:
        return C
    C = (Q * np.maximum(w, 1e-6)) @ Q.T
    d = np.sqrt(np.diag(C))
    return C / np.outer(d, d)


def correlations(X, method, strict=True):
    """method: "pearson", "spearman" (ranks), "polychoric" (every column
    ordinal) or "auto" (as qgraph's cor_auto: polychoric between columns
    with at most 7 levels, polyserial between one of those and a
    continuous column, Pearson otherwise). strict=False (for resamples)
    treats a column that happens to be constant as uncorrelated."""
    if method not in ("pearson", "spearman", "polychoric", "auto"):
        raise GuessError('correlation should be "pearson", "spearman", "polychoric" or "auto"')
    const = X.std(0) == 0
    if const.any() and strict:
        raise GuessError("a column has no variation; drop it with columns=[...]")
    if method in ("pearson", "spearman"):
        with np.errstate(invalid="ignore", divide="ignore"):
            C = np.corrcoef(ranks(X) if method == "spearman" else X, rowvar=False)
    else:
        p = X.shape[1]
        kind = [ordinal(X[:, j]) for j in range(p)]
        if method == "polychoric" and not all(kind):
            raise GuessError('correlation="polychoric" needs ordinal columns (at most 7 whole-number levels); try "auto"')
        C = np.eye(p)
        for i in range(p):
            for j in range(i + 1, p):
                if const[i] or const[j]:
                    r = 0.0
                elif kind[i] and kind[j]:
                    r = polychoric(X[:, i], X[:, j])
                elif kind[i] or kind[j]:
                    r = polyserial(X[:, j], X[:, i]) if kind[i] else polyserial(X[:, i], X[:, j])
                else:
                    r = np.corrcoef(X[:, i], X[:, j])[0, 1]
                C[i, j] = C[j, i] = r
        C = near_pd(C)
    C = np.nan_to_num(C)
    np.fill_diagonal(C, 1)
    return C


# ---- Gaussian graphical models ----------------------------------------------

def glasso(S, lam, start=None, rho=1.0, iters=2000, tol=1e-5, diagonal=False):
    """Graphical lasso by ADMM: the precision matrix K minimizing
    -log det K + tr(SK) + sum lam_ij |K_ij| over i != j. lam is a number or
    a matrix (np.inf forces a zero: refitting a fixed structure). start =
    (Z, U) from a nearby fit warm-starts. Returns (K, (Z, U)).
    S may be a stack (..., p, p), with lam broadcasting against it: every
    matrix is solved at once (one eigh per step for all of them) and each
    stops changing when it converges. diagonal=True penalizes the diagonal
    too (as huge does)."""
    p = S.shape[-1]
    single = S.ndim == 2
    S = S[None] if single else S
    Z, U = start if start is not None else (np.eye(p), np.zeros((p, p)))
    Z, U = np.broadcast_to(Z, S.shape).copy(), np.broadcast_to(U, S.shape).copy()
    L = np.broadcast_to(np.where(diagonal | ~np.eye(p, dtype=bool), lam, 0.0) / rho, S.shape)
    on = np.arange(len(S))                       # the matrices still converging
    for _ in range(iters):
        z, u = Z[on], U[on]
        w, Q = np.linalg.eigh(rho * (z - u) - S[on])
        X = (Q * ((w + np.sqrt(w * w + 4 * rho)) / (2 * rho))[:, None, :]) @ np.swapaxes(Q, -1, -2)
        V = X + u
        zn = np.sign(V) * np.maximum(np.abs(V) - L[on], 0)
        U[on], Z[on] = u + X - zn, zn
        done = (np.abs(X - zn).max(axis=(1, 2)) < tol) & (np.abs(zn - z).max(axis=(1, 2)) < tol)
        on = on[~done]
        if not len(on):
            break
    return (Z[0], (Z[0], U[0])) if single else (Z, (Z, U))


def refit_ggm(S, support, start=None):
    """The unregularized maximum-likelihood precision matrix with zeros
    wherever support (a boolean matrix) is False."""
    return glasso(S, np.where(support, 0.0, np.inf), start)


def ebic_many(S, K, n, gamma):
    """Extended BIC of each precision matrix in a stack (n per matrix); inf
    where K isn't positive definite."""
    sign, logdet = np.linalg.slogdet(K)
    p = S.shape[-1]
    edges = (np.abs(np.triu(K, 1)) > 0).sum(axis=(-2, -1))
    e = -n * (logdet - np.trace(S @ K, axis1=-2, axis2=-1)) + edges * np.log(n) + 4 * gamma * edges * math.log(p)
    return np.where(sign > 0, e, np.inf)


def ebic(S, K, n, gamma):
    e = float(ebic_many(S, K, n, gamma))
    return None if e == np.inf else e


def to_pcor(K):
    d = np.sqrt(np.abs(np.diagonal(K, axis1=-2, axis2=-1)))
    with np.errstate(divide="ignore", invalid="ignore"):
        P = -K / (d[..., :, None] * d[..., None, :])
    P = np.where(np.eye(K.shape[-1], dtype=bool) | ~np.isfinite(P) | (np.abs(P) < 1e-10), 0.0, P)
    return P


def glasso_path(S, nlambda=100, ratio=0.01):
    """Graphical lasso fits over qgraph's path: nlambda log-spaced values from
    the largest correlation (no edges) down to ratio of it."""
    top = np.abs(S - np.diag(np.diag(S))).max()
    start = None
    for lam in np.exp(np.linspace(math.log(top), math.log(top * ratio), nlambda)) if top > 0 else []:
        K, start = glasso(S, lam, start)
        yield lam, K


def ebic_glasso(S, n, gamma=0.5, threshold=False, refit=False, nlambda=100, ratio=0.01):
    """qgraph's EBICglasso: the path fit with the lowest extended BIC.
    threshold=True first zeroes precision entries below
    log(p(p-1)/2)/sqrt(n) (Jankova & van de Geer 2018); refit=True refits
    the chosen structure without the lasso. Returns (partial correlations, lam).
    S may be a stack of correlation matrices (n a number or one per matrix):
    all are fitted together, returning a stack and an array of lams."""
    single = S.ndim == 2
    S = S[None] if single else S
    B, p = len(S), S.shape[-1]
    eye = np.eye(p, dtype=bool)
    n = np.broadcast_to(np.asarray(n, dtype=float), (B,))
    cut = math.log(p * (p - 1) / 2) / np.sqrt(n) if threshold else np.zeros(B)
    top = np.abs(np.where(eye, 0.0, S)).max(axis=(-2, -1))
    empty = top <= 0                    # no correlations: no path, no edges
    top = np.where(empty, 1.0, top)
    best_e, best_K, best_lam = np.full(B, np.inf), np.zeros_like(S), np.zeros(B)
    start = None
    for lam in np.exp(np.linspace(np.log(top), np.log(top * ratio), nlambda)):
        K, start = glasso(S, lam[:, None, None], start)
        K = np.where(eye | (np.abs(K) >= cut[:, None, None]), K, 0.0)
        e = ebic_many(S, K, n, gamma)
        better = e < best_e
        best_e[better], best_K[better], best_lam[better] = e[better], K[better], lam[better]
    found = np.isfinite(best_e) & ~empty
    K = best_K
    if refit:
        K = glasso(S, np.where(K != 0, 0.0, np.inf))[0]
    P = np.where(found[:, None, None], to_pcor(K), 0.0)
    lams = np.where(found, best_lam, 0.0)
    return (P[0], float(lams[0])) if single else (P, lams)


def ggm_modselect(S, n, gamma=0.0, stepwise=True):
    """qgraph's ggmModSelect: refit every distinct structure on the glasso
    path without regularization, keep the one with the lowest EBIC, then
    add or remove single edges while that lowers the EBIC."""
    p = len(S)
    eye = np.eye(p, dtype=bool)
    best, seen = None, set()
    for _, K in glasso_path(S):
        sup = (K != 0) | eye
        key = sup.tobytes()
        if key in seen:
            continue
        seen.add(key)
        R, st = refit_ggm(S, sup)
        e = ebic(S, R, n, gamma)
        if e is not None and (best is None or e < best[0]):
            best = (e, sup, R, st)
    if best is None:
        return np.zeros((p, p))
    e0, sup, K, st = best
    iu = list(zip(*np.triu_indices(p, 1)))
    while stepwise:
        step = None
        for i, j in iu:
            t = sup.copy()
            t[i, j] = t[j, i] = not t[i, j]
            R, st2 = refit_ggm(S, t, st)
            e = ebic(S, R, n, gamma)
            if e is not None and e < e0 - 1e-9 and (step is None or e < step[0]):
                step = (e, t, R, st2)
        if step is None:
            break
        e0, sup, K, st = step
    return to_pcor(np.where(sup, K, 0.0))


# ---- Ising and mixed graphical models: L1 node-wise regressions ------------

def l1_regression(X, y, family, gamma, nlambda=50, ratio=0.001, iters=400, tol=1e-6):
    """L1-penalized regression of y on X (gaussian or binomial), over a
    log-spaced lambda path, choosing by EBIC with 2 * gamma * k * log(p)
    as IsingFit and mgm do. Predictors are standardized inside and the
    coefficients returned on X's scale."""
    n, p = X.shape
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    L = np.linalg.norm(Z, 2) ** 2 / n * (0.25 if family == "binomial" else 1.0)
    lam_max = np.abs(Z.T @ (y - y.mean())).max() / n
    if lam_max == 0:
        return np.zeros(p)
    ybar = min(max(y.mean(), 1e-6), 1 - 1e-6)
    b0 = math.log(ybar / (1 - ybar)) if family == "binomial" else y.mean()
    b = np.zeros(p)
    best = None
    for lam in np.exp(np.linspace(math.log(lam_max), math.log(lam_max * ratio), nlambda)):
        v, v0, t = b.copy(), b0, 1.0                    # FISTA, warm-started
        for _ in range(iters):
            eta = v0 + Z @ v
            r = (1 / (1 + np.exp(-eta)) if family == "binomial" else eta) - y
            gv, g0 = Z.T @ r / n, r.mean()
            bn = v - gv / L
            bn = np.sign(bn) * np.maximum(np.abs(bn) - lam / L, 0)
            b0n = v0 - g0 / L
            tn = (1 + math.sqrt(1 + 4 * t * t)) / 2
            v = bn + (t - 1) / tn * (bn - b)
            v0 = b0n + (t - 1) / tn * (b0n - b0)
            moved = np.abs(bn - b).max() + abs(b0n - b0)
            b, b0, t = bn, b0n, tn
            if moved < tol:
                break
        eta = b0 + Z @ b
        if family == "binomial":
            ll = float((y * eta - np.logaddexp(0, eta)).sum())
        else:
            ll = -n / 2 * math.log(max(((y - eta) ** 2).mean(), 1e-12))
        k = int((b != 0).sum())
        e = -2 * ll + k * math.log(n) + 2 * gamma * k * math.log(max(p, 2))
        if best is None or e < best[0]:
            best = (e, b.copy())
    return best[1] / sd


def nodewise_network(X, gamma, kinds):
    """Each variable regressed on all the others (logistic for binary
    columns, linear for the rest, which are standardized first); an edge
    where both regressions keep the other (AND rule), weighted by the mean of
    the two coefficients."""
    n, p = X.shape
    X = X.astype(float).copy()
    for j in range(p):
        if kinds[j] == "gaussian":
            sd = X[:, j].std()
            X[:, j] = (X[:, j] - X[:, j].mean()) / (sd if sd > 0 else 1)
    B = np.zeros((p, p))
    for j in range(p):
        others = [k for k in range(p) if k != j]
        if X[:, j].std() == 0:
            continue
        B[j, others] = l1_regression(X[:, others], X[:, j], kinds[j], gamma)
    W = np.where((B != 0) & (B.T != 0), (B + B.T) / 2, 0.0)
    np.fill_diagonal(W, 0)
    return W


# ---- high-dimensional GGMs (more variables than rows), as huge ---------------

NLAMBDA = 10


def huge_lambdas(S, nlambda=NLAMBDA, ratio=0.1):
    """huge's path: nlambda log-spaced values from the largest off-diagonal
    correlation (an empty graph) down to ratio of it."""
    top = np.abs(S - np.diag(np.diag(S))).max()
    return np.exp(np.linspace(math.log(top), math.log(top * ratio), nlambda))


def mb_path(S, lams, iters=500, tol=1e-4):
    """Meinshausen & Bühlmann's neighbourhood selection: every variable
    lasso-regressed on the others, (1/2n)|y - Xb|^2 + lam |b|_1 on
    standardized data, by coordinate descent on the correlation matrix S
    with active sets (Friedman, Hastie & Tibshirani 2010), warm-started along
    lams. S may be a stack (..., p, p): all are solved together. Yields
    (lam, B) with B[k, j] the coefficient of k in j's regression."""
    single = S.ndim == 2
    S = S[None] if single else S
    p = S.shape[-1]
    B = np.zeros(S.shape)
    from . import ergmkernel
    k = ergmkernel.stats_backend()
    if k is not None:                                   # the same loop compiled (kernel/stats_kernel.c)
        for lam in ergmkernel.mb_lasso(k, S, B, lams, iters, tol):
            yield lam, (B[0] if single else B).copy()
        return

    def sweep(rows, lam):
        moved = 0.0
        for k in rows:
            r = S[:, k, :] - np.matmul(S[:, k, None, :], B)[:, 0] + B[:, k, :]
            new = np.sign(r) * np.maximum(np.abs(r) - lam, 0)
            new[:, k] = 0
            moved = max(moved, float(np.abs(new - B[:, k, :]).max()))
            B[:, k, :] = new
        return moved
    for lam in lams:
        for _ in range(iters):
            if sweep(range(p), lam) < tol:              # a full pass, then only the rows in use
                break
            active = np.nonzero(np.abs(B).max(axis=(0, 2)) > 0)[0]
            for _ in range(iters):
                if sweep(active, lam) < tol:
                    break
        yield lam, (B[0] if single else B).copy()


def huge_path(S, method, lams):
    """Yields (lam, weights) along lams: for "mb" the mean of the two
    regression coefficients where either regression keeps the edge (huge's
    sym="or"); for "glasso" partial correlations from the graphical lasso."""
    if method == "mb":
        for lam, B in mb_path(S, lams):
            yield lam, np.where((B != 0) | (np.swapaxes(B, -1, -2) != 0), (B + np.swapaxes(B, -1, -2)) / 2, 0.0)
    else:
        start = None
        for lam in lams:
            K, start = glasso(S, lam, start, diagonal=True)
            yield lam, to_pcor(K)


def stars(X, method, lams, correlation="pearson", reps=20, beta=0.1, seed=0):
    """Liu, Roeder & Wasserman's StARS: refit on reps subsamples (0.8 n rows,
    or 10 sqrt(n) when n > 144) and keep the smallest lam before the edges'
    average instability first exceeds beta. Returns the index into lams and
    the instabilities."""
    n, p = X.shape
    b = int(10 * math.sqrt(n)) if n > 144 else int(0.8 * n)
    rng = np.random.default_rng(seed)
    S = np.array([correlations(X[rng.choice(n, b, replace=False)], correlation, False) for _ in range(reps)])
    iu = np.triu_indices(p, 1)
    # 4 theta (1 - theta), twice the paper's 2 theta (1 - theta): huge's scale, which beta=0.1 is tuned to
    D = np.array([(4 * th * (1 - th)).mean() for th in
                  ((W != 0).mean(0)[iu] for _, W in huge_path(S, method, lams))])
    over = np.nonzero(D > beta)[0]
    return max(int(over[0]) - 1, 0) if len(over) else len(lams) - 1, D


def ric(X, reps=20, seed=0):
    """A rotation information criterion (after Lysen 2009): shuffle each
    column's rows to break every dependence, find for each variable the
    smallest lam that keeps all the shuffled others out of its regression
    (its largest correlation with them), and take the largest over variables
    of the median over reps."""
    # shortcut: approximates huge's RIC. Lysen 2009 (ch. 3-4) gives the idea: the lam where the first unrelated
    # (permuted or rotated) variable enters. huge's rotations look like cyclic row shifts (sd with n-1: one shift
    # reproduces its 0.4712 on the test data), but how it combines reps isn't documented. Upgrade if a description turns up.
    n, p = X.shape
    rng = np.random.default_rng(seed)
    Z = (X - X.mean(0)) / X.std(0)
    M = []
    for _ in range(reps):
        P = np.array([rng.permutation(Z[:, j]) for j in range(p)]).T
        C = np.abs(Z.T @ P) / n
        np.fill_diagonal(C, 0)
        M.append(C.max(1))
    return float(np.median(M, 0).max())


def tested_network(C, n, order, fdr):
    """Correlation (order 0) or first-order partial correlation (order 1, the
    largest p-value over every single conditioning variable, as Kolaczyk &
    Csárdi's chapter 7) networks: Fisher z tests, edges where the
    Benjamini-Hochberg q < fdr. Returns (weights, p-values, q-values)."""
    from .stattests import p_adjust
    p = len(C)
    if order == 0:
        R, df = C, n - 3
    else:
        R, df = np.zeros((p, p)), n - 4
        idx = np.arange(p)
        for i in range(p):
            with np.errstate(divide="ignore", invalid="ignore"):
                part = (C[i][:, None] - C[i][None, :] * C) / np.sqrt((1 - C[i] ** 2)[None, :] * (1 - C ** 2))
            part[:, i] = np.inf                        # k = i
            part[idx, idx] = np.inf                    # k = j
            part = np.nan_to_num(part, nan=np.inf)
            R[i] = part[idx, np.abs(part).argmin(1)]
        R = np.where(np.isfinite(R), R, 0.0)
    if df < 1:
        raise GuessError(f"{n} rows is too few for these tests")
    iu = np.triu_indices(p, 1)
    z = np.arctanh(np.clip(np.abs(R[iu]), 0, 1 - 1e-16)) * math.sqrt(df)
    pv = np.array([math.erfc(v / math.sqrt(2)) for v in z])
    q = p_adjust(pv, "BH")
    P, PV, Q = np.zeros((p, p)), np.ones((p, p)), np.ones((p, p))
    PV[iu], Q[iu] = pv, q
    P[iu] = np.where(q < fdr, R[iu], 0.0)
    return P + P.T, np.minimum(PV, PV.T), np.minimum(Q, Q.T)


def binary(col):
    return set(np.unique(col)) <= {0.0, 1.0}


METHODS = ("glasso", "pcor", "ggmModSelect", "ising", "mgm", "mb", "correlation", "partial1", "mi")
GAMMA = {"glasso": 0.5, "pcor": 0.0, "ggmModSelect": 0.0, "ising": 0.25, "mgm": 0.25}
SELECT = ("ebic", "stars", "ric")
WIDE = ("glasso", "mb", "correlation", "partial1")      # fine with more variables than rows


def binned(x, bins):
    """Equal-width bin numbers 0..bins-1 over x's range (np.histogram's bins)."""
    lo, hi = x.min(), x.max()
    return np.zeros(len(x), int) if hi == lo else np.minimum(((x - lo) / (hi - lo) * bins).astype(int), bins - 1)


def entropy(*codes):
    """Plug-in joint entropy (nats) of columns of small non-negative ints."""
    key = np.zeros(len(codes[0]), dtype=np.int64)
    for c in codes:
        key = key * (int(c.max()) + 1) + c
    p = np.bincount(key) / len(key)
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


def quantile_binned(x, bins):
    """Bin numbers by the column's quantiles (about the same count in each;
    tied cut points merge), as the CNET 5052 notebook's binning."""
    cuts = np.unique(np.quantile(x, np.linspace(0, 1, bins + 1)))
    return np.zeros(len(x), int) if len(cuts) <= 2 else np.digitize(x, cuts[1:-1])


def mi_matrix(X, bins=10, binning="equal"):
    """Mutual information (nats) between columns, each cut into `bins`
    equal-width or quantile bins (two-state data keeps its two states)."""
    cut = quantile_binned if binning == "quantile" else binned
    C = [binned(X[:, j], 2) if len(np.unique(X[:, j])) <= 2 else cut(X[:, j], bins) for j in range(X.shape[1])]
    H = [entropy(c) for c in C]
    M = np.zeros((len(C), len(C)))
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            M[i, j] = M[j, i] = H[i] + H[j] - entropy(C[i], C[j])
    return M


def fit_network(X, opts, strict=True):
    """The network for data X under opts: method, correlation, gamma,
    threshold, refit. Returns a symmetric weight matrix."""
    method, gamma = opts["method"], opts["gamma"]
    if method == "ising":
        if strict and not all(binary(X[:, j]) for j in range(X.shape[1])):
            raise GuessError('method="ising" needs 0/1 columns; binarize=k makes values above k 1')
        return nodewise_network(X, gamma, ["binomial"] * X.shape[1])
    if method == "mgm":
        return nodewise_network(X, gamma, ["binomial" if binary(X[:, j]) else "gaussian" for j in range(X.shape[1])])
    if method == "mi":
        return mi_matrix(X, opts["bins"], opts["binning"])
    S = correlations(X, opts["correlation"], strict)
    if method in ("correlation", "partial1"):
        return tested_network(S, len(X), int(method == "partial1"), opts["fdr"])[0]
    if method == "mb" or opts.get("select") in ("stars", "ric"):
        lams = huge_lambdas(S)
        if opts["select"] == "stars":
            k = stars(X, method, lams, opts["correlation"], seed=opts["seed"])[0]
            lam = lams[k]
        else:
            k, lam = None, ric(X, seed=opts["seed"])
        if strict:                              # the network itself, not a resample: report the choice
            opts["lambda"], opts["index"] = float(lam), k
        return next(huge_path(S, method, [lam]))[1]
    if method == "glasso" and opts.get("penalty") is not None:
        return to_pcor(glasso(S, opts["penalty"])[0])
    if method == "glasso":
        return ebic_glasso(S, len(X), gamma, opts["threshold"], opts["refit"])[0]
    if method == "ggmModSelect":
        return ggm_modselect(S, len(X), gamma)
    if method == "pcor":
        return to_pcor(np.linalg.pinv(S))
    raise GuessError(f"method should be one of {', '.join(METHODS)}")


def fit_many(X, rows, opts):
    """fit_network on X[r] for each index array in rows, without failing on a
    constant column. EBICglasso fits are solved together (much faster than
    one by one); the other methods go one at a time. Returns a stack."""
    if opts["method"] != "glasso" or opts.get("select", "ebic") != "ebic" or opts.get("penalty") is not None:
        return np.array([fit_network(X[r], opts, False) for r in rows])
    S = np.array([correlations(X[r], opts["correlation"], False) for r in rows])
    return ebic_glasso(S, [len(r) for r in rows], opts["gamma"], opts["threshold"], opts["refit"])[0]


def centralities(P):
    return {"strength": np.abs(P).sum(1), "expected influence": P.sum(1)}


def cs_coefficient(X, opts, original, boots, rng, drops=np.linspace(0.05, 0.75, 10)):
    """Epskamp et al.'s correlation-stability coefficient per centrality: the
    largest share of people that can be dropped while, in 95% of subsamples,
    the centralities still correlate at least 0.7 with the full data's.
    `boots` subsamples are spread over the drop levels, as bootnet does."""
    n = len(X)
    out = {k: 0.0 for k in original}
    boots = max(1, boots // len(drops))
    keeps = [rng.choice(n, int(round(n * (1 - drop))), replace=False) for drop in drops for _ in range(boots)]
    fits = iter(fit_many(X, keeps, opts))
    for drop in drops:
        ok = {k: 0 for k in original}
        for _ in range(boots):
            c = centralities(next(fits))
            for k, v in c.items():
                r = np.corrcoef(original[k], v)[0, 1] if v.std() > 0 and original[k].std() > 0 else 0.0
                ok[k] += r >= 0.7
        for k in original:
            if ok[k] >= 0.95 * boots:
                out[k] = float(round(drop, 3))
    return out


# ---- weighted gene co-expression --------------------------------------------

POWERS = list(range(1, 11)) + list(range(12, 21, 2))


def scale_free_fit(k, bins=10):
    """WGCNA's signed R^2 of log10 p(k) on log10 k over `bins` equal-width
    bins of connectivity (negative slopes count as positive fit)."""
    counts, edges = np.histogram(k, bins=bins)
    mids = (edges[:-1] + edges[1:]) / 2
    ok = (counts > 0) & (mids > 0)
    if ok.sum() < 3:
        return 0.0
    x, y = np.log10(mids[ok]), np.log10(counts[ok] / counts.sum())
    slope, icept = np.polyfit(x, y, 1)
    r2 = 1 - ((y - (slope * x + icept)) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12)
    return float(-np.sign(slope) * r2)


def adjacency(C, power, signed):
    A = ((1 + C) / 2) ** power if signed else np.abs(C) ** power
    np.fill_diagonal(A, 0)
    return A


def tom(A):
    """Topological overlap: (shared weighted neighbours + own tie) / (min(k_i, k_j) + 1 - a_ij)."""
    k = A.sum(1)
    T = (A @ A + A) / (np.minimum.outer(k, k) + 1 - A)
    np.fill_diagonal(T, 1)
    return T


def tree_cut(n, merges, min_size):
    """Cut a dendrogram top-down, splitting a branch while both halves keep
    at least min_size leaves; smaller branches that hang off a big one are
    left out. This over-splits on purpose: merge_modules joins pieces with
    the same eigengene and reassign() takes back stray genes. Returns lists
    of leaf indices."""
    kids = {n + i: m for i, m in enumerate(merges)}
    size = {i: 1 for i in range(n)}
    for i, (a, b) in enumerate(merges):
        size[n + i] = size[a] + size[b]

    def leaves(x):
        out, stack = [], [x]
        while stack:
            y = stack.pop()
            if y < n:
                out.append(y)
            else:
                stack += kids[y]
        return out
    modules, stack = [], [n + len(merges) - 1]
    while stack:
        x = stack.pop()
        if x < n or size[x] < min_size:
            continue
        big = [c for c in kids[x] if size[c] >= min_size]
        if big and (len(big) == 2 or size[big[0]] > size[x] - size[big[0]]):
            stack += big
        else:
            modules.append(leaves(x))
    return modules


def reassign(Z, modules, threshold=0.7):
    """Genes in no module join the one whose eigengene they follow best, if
    that correlation (kME) is at least threshold."""
    E = np.array([eigengene(Z[m]) for m in modules])
    placed = {i for m in modules for i in m}
    out = [list(m) for m in modules]
    for i in range(len(Z)):
        if i not in placed:
            r = np.array([np.corrcoef(Z[i], e)[0, 1] for e in E])
            if r.max() >= threshold:
                out[int(r.argmax())].append(i)
    return out


def eigengene(Z):
    """First principal component over samples of standardized genes (rows),
    signed to follow the module's average profile."""
    vt = np.linalg.svd(Z, full_matrices=False)[2]
    e = vt[0]
    if np.corrcoef(e, Z.mean(0))[0, 1] < 0:
        e = -e
    return e


def standardize(X):
    sd = X.std(1, keepdims=True)
    sd[sd == 0] = 1
    return (X - X.mean(1, keepdims=True)) / sd


def merge_modules(Z, modules, cut):
    """Merge modules whose eigengenes correlate above 1 - cut (average linkage
    on 1 - r), until none do."""
    from .cohesion import agglomerate
    while len(modules) > 1:
        E = np.array([eigengene(Z[m]) for m in modules])
        R = np.corrcoef(E)
        merges, heights = agglomerate(R, "average")
        if not heights or heights[0] > cut:
            break
        # one pass of the static cut at `cut`: union branches merged below it
        k = len(modules)
        parent = list(range(2 * k))

        def root(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for i, ((a, b), h) in enumerate(zip(merges, heights)):
            if h <= cut:
                parent[a] = parent[b] = k + i
        groups = {}
        for i, m in enumerate(modules):
            groups.setdefault(root(i), []).extend(m)
        modules = list(groups.values())
    return modules


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def new_graph():
        gr = g()
        gr.clear()
        for f in ("weight", "pcor", "low", "high", "kept"):
            if f not in gr.edge_schema:
                gr.addEdgeField(f, DOUBLE, 1.0 if f == "weight" else 0.0)
        return gr

    @cmd
    def makeFromPartialCorrelations(filename, columns=None, method="glasso", gamma=None, correlation="pearson",
                                    threshold=False, refit=False, binarize=None, id=None, select=None,  # noqa: A002
                                    fdr=0.05, seed=0, penalty=None, bins=10, binning="equal"):
        """Builds the network psychologists draw between questionnaire items or
        symptoms: one node per numeric column, one row per person, and an edge
        where two variables are still related after every other variable is held
        fixed (a partial correlation). Text columns and rows with a blank are left
        out. Edges get `pcor` (signed weight; the correlation itself for
        "correlation") and `weight` (its size); nodes get `mean`, `strength` and
        `expected_influence` (negative edges subtract). Genes work the same way:
        one column per gene, one row per sample.
        networkStability() then tests how far to trust it. Methods:
          "glasso"        shrinks small partial correlations to zero with the
                          graphical lasso and picks the amount by the extended BIC,
                          as qgraph's EBICglasso
          "ggmModSelect"  refits each candidate structure without shrinking and
                          then adds or drops single edges while the BIC improves:
                          better than glasso with many people
          "pcor"          keeps every partial correlation
          "ising"         for yes/no answers (0/1 columns): each item is predicted
                          from the rest by L1 logistic regression (IsingFit)
          "mgm"           mixes the two: logistic for 0/1 columns, linear for the
                          rest (a mixed graphical model)
          "mb"            regresses each variable on the rest with the lasso and
                          links it to those kept (Meinshausen and Bühlmann; huge's
                          default); fine with more variables than rows
          "correlation"   links pairs whose correlation is significant (Fisher z
                          test, Benjamini-Hochberg q below fdr); edges get
                          `pvalue` and `qvalue`
          "partial1"      the same for first-order partial correlations: a pair is
                          linked when no single other variable explains it away
                          (the largest p-value over them is still significant)
          "mi"            keeps every pair, weighted by its mutual information
                          (nats; each column cut into bins, two-state data
                          keeping its states): sees relations that are not
                          straight lines

        Arguments:
            filename     the data table (CSV), one row per person
            columns      the columns to use as variables (default: every numeric
                         column)
            method       one of the methods above
            gamma        the extended BIC's tuning: 0 keeps more edges, 1 fewer
                         (default: 0.5 for glasso, 0 for ggmModSelect and pcor, 0.25
                         for ising and mgm)
            correlation  "pearson", "spearman" (ranks), "polychoric" (answers on
                         short scales as cut-up normal variables) or "auto"
                         (qgraph's cor_auto: polychoric for columns of at most 7
                         levels)
            threshold    glasso: true also drops entries below a theoretical bound
                         (fewer false edges)
            refit        glasso: true refits the chosen edges without shrinking
            binarize     for ising: values above this number become 1, the rest 0
                         (default: the columns are already 0/1)
            id           a column naming each row, left out of the data (default:
                         a column named id, if any)
            select       glasso and mb: how much to shrink. "ebic" (glasso's
                         default, as qgraph), "stars" (the amount at which edges
                         stay stable over subsamples; Liu, Roeder and Wasserman
                         2010) or "ric" (mb's default: the amount that keeps
                         shuffled, unrelated data empty); "stars" and "ric" use
                         huge's path, with more variables than rows allowed,
                         and print the chosen lambda (stars: its place on the
                         path, as huge's opt.index)
            fdr          correlation and partial1: the false discovery rate an
                         edge must beat
            seed         random seed for stars' subsamples and ric's shuffles
            penalty      glasso: a fixed lasso penalty on the correlation matrix
                         instead of choosing one (scikit-learn's GraphicalLasso
                         alpha on standardized data)
            bins         mi: how many bins to cut each column into
            binning      mi: "equal" (equal-width bins) or "quantile" (about
                         as many rows in each)

        Example: makeFromPartialCorrelations("survey.csv")"""
        if method not in METHODS:
            raise GuessError(f"method should be one of {', '.join(METHODS)}")
        select = select or ("ric" if method == "mb" else "ebic")
        if select not in SELECT or (method == "mb" and select == "ebic"):
            raise GuessError('select should be "stars" or "ric" for mb, "ebic", "stars" or "ric" for glasso')
        _, rows, use = read_table(filename, id, columns)
        X = matrix(rows, use)
        X = X[~np.isnan(X).any(1)]
        if binarize is not None:
            X = (X > float(binarize)).astype(float)
        if len(X) < (5 if method in WIDE and select != "ebic" or method in ("correlation", "partial1", "mi") else len(use) + 2):
            raise GuessError(f"{len(X)} complete rows is too few for {len(use)} variables"
                             + ('; try method="mb" or select="stars"' if len(X) >= 5 else ""))
        flat = [c for c, sd in zip(use, X.std(0)) if sd == 0]
        if flat and method not in ("ising", "mgm", "mi"):
            raise GuessError(f"no variation in {', '.join(flat)}; drop it with columns=[...]")
        opts = {"method": method, "correlation": correlation, "threshold": bool(threshold), "refit": bool(refit),
                "gamma": GAMMA.get(method, 0.0) if gamma is None else float(gamma), "select": select,
                "fdr": float(fdr), "seed": seed, "penalty": None if penalty is None else float(penalty),
                "bins": int(bins), "binning": binning}
        if binning not in ("equal", "quantile"):
            raise GuessError('binning should be "equal" or "quantile"')
        P = fit_network(X, opts)
        gr = new_graph()
        tested = method in ("correlation", "partial1")
        if tested:
            _, PV, Q = tested_network(correlations(X, correlation), len(X), int(method == "partial1"), opts["fdr"])
            for f in ("pvalue", "qvalue"):
                if f not in gr.edge_schema:
                    gr.addEdgeField(f, DOUBLE, 1.0)
        gr.addNodeField("mean", DOUBLE, 0.0)
        gr.addNodeField("expected_influence", DOUBLE, 0.0)
        names = []
        from .builders import _ident
        for j, c in enumerate(use):
            nd = gr.addNode(_ident(c))
            nd.label = c
            nd.mean = float(X[:, j].mean())
            nd.expected_influence = float(P[j].sum())
            names.append(nd._name)
        a, b = np.nonzero(np.triu(P != 0, 1))
        for i, j in zip(a, b):
            extra = {"pvalue": float(PV[i, j]), "qvalue": float(Q[i, j])} if tested else {}
            gr.addUndirectedEdge(names[i], names[j], weight=float(abs(P[i, j])), pcor=float(P[i, j]), **extra)
        session.variable_data = {"X": X, "names": names, "fit": lambda D: fit_network(D, opts, False),
                                 "P": P, "opts": opts}
        session.ns["frLayout"]()
        session.scene()
        how = (f", penalty {penalty}" if opts["penalty"] is not None and method == "glasso"
               else f", BH q < {fdr}" if tested else f", {select}" if method == "mb" or select != "ebic"
               else f", gamma {opts['gamma']}" if method not in ("pcor", "mi") else "")
        if "lambda" in opts:
            how += f" lambda {opts['lambda']:.4g}" + (f", {opts['index'] + 1} of {NLAMBDA} on the path"
                                                       if opts["index"] is not None else "")
        print(f"{len(use)} variables, {len(X)} rows, {len(a)} edges ({method}{how}; "
              f"{int((P[a, b] < 0).sum())} negative)")

    def variable_data():
        data = getattr(session, "variable_data", None)
        if data is None or [n._name for n in g()._nodes_list()] != data["names"]:
            raise GuessError("run makeFromPartialCorrelations first")
        return data

    @cmd
    def networkStability(boots=200, seed=0):
        """Asks how far the last makeFromPartialCorrelations network can be trusted,
        by redoing it on resampled people (Epskamp, Borsboom & Fried 2018). Each
        edge gets `low` and `high`, the middle 95% of its pcor over the resamples
        with replacement, and `kept`, the share of resamples in which it appears.
        Then as many subsamples drop 5% to 75% of the people, and the
        correlation-stability (CS) coefficient of strength and expected influence
        is the largest share that can go while, in 95% of the subsamples at that
        share, the centralities still correlate at least 0.7 with the full
        network's. Read CS above 0.5 as stable and below 0.25 as not to be
        interpreted. Returns {"strength": cs, "expected influence": cs};
        differenceTest() then uses the resamples. It refits the network 2 x boots
        times: seconds for ten variables with glasso, longer for many variables,
        polychoric correlations, ising or mgm.

        Arguments:
            boots  how many resamples (and as many subsamples)
            seed   random seed"""
        data = variable_data()
        X, P, opts = data["X"], data["P"], data["opts"]
        rng = np.random.default_rng(seed)
        boots = max(10, int(boots))
        samples = fit_many(X, [rng.integers(0, len(X), len(X)) for _ in range(boots)], opts)
        data["samples"] = samples
        idx = {nm: i for i, nm in enumerate(data["names"])}
        for e in g()._edges_list():
            i, j = idx[e._n1._name], idx[e._n2._name]
            e.low, e.high = (float(v) for v in np.percentile(samples[:, i, j], [2.5, 97.5]))
            e.kept = float((samples[:, i, j] != 0).mean())
        cs = cs_coefficient(X, opts, centralities(P), boots, rng)
        print(f"CS: strength {cs['strength']:.2f}, expected influence {cs['expected influence']:.2f} "
              f"(above 0.5 stable, below 0.25 not interpretable)")
        return cs

    @cmd
    def differenceTest(a=None, b=None, measure="strength"):
        """Asks whether node a's strength (or another measure) really differs from
        node b's, from networkStability()'s resamples (bootnet's bootstrapped
        difference test): the middle 95% of the resampled differences, significant
        when it leaves out 0. Returns {"difference", "low", "high", "significant"}
        (a list of them for all pairs).

        Arguments:
            a        a node, or an edge for measure="edge" (default: with b
                     omitted too, prints every significantly different pair)
            b        the node (or edge) to compare it with
            measure  "strength", "expected influence", or "edge" to compare two
                     edges' weights"""
        data = variable_data()
        if "samples" not in data:
            raise GuessError("run networkStability() first")
        S, P, names = data["samples"], data["P"], data["names"]
        idx = {nm: i for i, nm in enumerate(names)}

        def key(x):
            nm = getattr(x, "_name", x)
            if nm not in idx:
                raise GuessError(f"no node {x!r}")
            return idx[nm]

        def result(orig, diffs, label):
            lo, hi = (float(v) for v in np.percentile(diffs, [2.5, 97.5]))
            return {"pair": label, "difference": round(float(orig), 4), "low": round(lo, 4), "high": round(hi, 4),
                    "significant": bool(lo > 0 or hi < 0)}
        if measure == "edge":
            if a is None or b is None:
                raise GuessError('measure="edge" needs two edges')
            (i, j), (k, m) = [(key(e._n1._name), key(e._n2._name)) for e in (a, b)]
            out = result(P[i, j] - P[k, m], S[:, i, j] - S[:, k, m], f"{names[i]}-{names[j]} vs {names[k]}-{names[m]}")
            print(out)
            return out
        if measure not in ("strength", "expected influence"):
            raise GuessError('measure should be "strength", "expected influence" or "edge"')
        orig = centralities(P)[measure]
        boot = np.array([centralities(x)[measure] for x in S])
        if a is not None:
            i, j = key(a), key(b)
            out = result(orig[i] - orig[j], boot[:, i] - boot[:, j], f"{names[i]} vs {names[j]}")
            print(out)
            return out
        rows = [result(orig[i] - orig[j], boot[:, i] - boot[:, j], f"{names[i]} vs {names[j]}")
                for i in range(len(names)) for j in range(i + 1, len(names))]
        sig = [r for r in rows if r["significant"]]
        print(f"{len(sig)} of {len(rows)} pairs differ in {measure}: " + "; ".join(r["pair"] for r in sig))
        return rows

    @cmd
    def netSimulator(sizes=(100, 250, 500, 1000), reps=20, seed=0):
        """Asks how many people the last makeFromPartialCorrelations network needs
        (bootnet's netSimulator): it treats that network as the truth, draws data
        sets of each size from it (normal data, cut at the observed thresholds
        when the columns are ordinal) and re-estimates them the same way. Prints
        and returns, per size, the mean sensitivity (true edges found),
        specificity (absent edges left out) and correlation of estimated with true
        edge weights. Gaussian methods only.

        Arguments:
            sizes  the numbers of people to try
            reps   how many data sets to draw at each size
            seed   random seed"""
        data = variable_data()
        opts, P, X = data["opts"], data["P"], data["X"]
        if opts["method"] in ("ising", "mgm"):
            raise GuessError("netSimulator simulates Gaussian graphical models; use glasso, ggmModSelect or pcor")
        K = np.eye(len(P)) - P
        while np.linalg.eigvalsh(K).min() <= 1e-6:      # keep the truth a valid model
            K = np.eye(len(P)) - 0.9 * (np.eye(len(P)) - K)
        C = np.linalg.inv(K)
        d = np.sqrt(np.diag(C))
        C = C / np.outer(d, d)
        cuts = [thresholds(X[:, j]) if ordinal(X[:, j]) else None for j in range(X.shape[1])]
        rng = np.random.default_rng(seed)
        iu = np.triu_indices(len(P), 1)
        true = P[iu]
        rows = []
        for n in sizes:
            sens, spec, cor = [], [], []
            for _ in range(int(reps)):
                Y = rng.multivariate_normal(np.zeros(len(P)), C, int(n))
                for j, c in enumerate(cuts):
                    if c is not None:
                        Y[:, j] = np.searchsorted(c, Y[:, j])
                est = fit_network(Y, opts, False)[iu]
                if (true != 0).any():
                    sens.append(float(((est != 0) & (true != 0)).sum() / (true != 0).sum()))
                if (true == 0).any():
                    spec.append(float(((est == 0) & (true == 0)).sum() / (true == 0).sum()))
                if est.std() > 0 and true.std() > 0:
                    cor.append(float(np.corrcoef(est, true)[0, 1]))
            mean = (lambda v: round(sum(v) / len(v), 3) if v else None)
            rows.append({"n": int(n), "sensitivity": mean(sens), "specificity": mean(spec), "correlation": mean(cor)})
            print(f"n = {n}: sensitivity {rows[-1]['sensitivity']}, specificity {rows[-1]['specificity']}, "
                  f"correlation {rows[-1]['correlation']}")
        return rows

    @cmd
    def nodePredictability():
        """nodePredictability() asks how well each variable of the last
        makeFromPartialCorrelations network is predicted by its neighbours
        (Haslbeck & Fried 2017; Haslbeck & Waldorp 2018): the ceiling on how
        much the network can explain about a node. Each node is predicted
        from the data of the others with the model's own edge weights (for a
        Gaussian network the regression weights pcor_jk * d_k / d_j, d from
        the precision matrix implied with unit variances; for ising and mgm
        the edge weights as logistic or linear coefficients, refitting only
        the intercept). Continuous nodes get R^2, the share of their
        variance explained; 0/1 nodes of ising and mgm get the accuracy,
        the marginal accuracy (always guessing the commoner answer) and the
        normalized accuracy nCC = (accuracy - marginal) / (1 - marginal),
        the gain beyond the marginal. Stores `predictability` (R^2 or nCC),
        prints the nodes and returns rows (node, kind, predictability,
        accuracy, marginal) for >> table. In-sample, so somewhat
        optimistic."""
        data = variable_data()
        X, P, method = data["X"], data["P"], data["opts"]["method"]
        p = len(P)
        bins = [method in ("ising", "mgm") and binary(X[:, j]) for j in range(p)]
        Z = X.astype(float).copy()
        for j in range(p):
            sd = Z[:, j].std()
            if not bins[j]:
                Z[:, j] = (Z[:, j] - Z[:, j].mean()) / (sd if sd > 0 else 1)
        if method in ("ising", "mgm"):
            B = P
        else:
            d = np.sqrt(np.diag(np.linalg.inv(np.eye(p) - P)))
            B = P * d[None, :] / d[:, None]
        nodes = {n._name: n for n in g()._nodes_list()}
        gr = g()
        gr.addNodeField("predictability", DOUBLE, 0.0)
        rows = []
        for j, nm in enumerate(data["names"]):
            eta = Z @ B[j]
            y = Z[:, j]
            if not bins[j]:
                r2 = 1 - (y - eta).var() / y.var() if y.var() > 0 else 0.0
                rows.append((nodes[nm], "R2", round(float(r2), 4), None, None))
                nodes[nm].predictability = float(r2)
                continue
            b0 = 0.0
            for _ in range(50):                         # Newton on the intercept, slopes fixed
                q = 1 / (1 + np.exp(-(b0 + eta)))
                step = (y - q).sum() / max((q * (1 - q)).sum(), 1e-12)
                b0 += step
                if abs(step) < 1e-10:
                    break
            acc = float(((b0 + eta > 0) == (y == 1)).mean())
            marg = float(max(y.mean(), 1 - y.mean()))
            ncc = (acc - marg) / (1 - marg) if marg < 1 else 0.0
            rows.append((nodes[nm], "nCC", round(ncc, 4), round(acc, 4), round(marg, 4)))
            nodes[nm].predictability = float(ncc)
        rows.sort(key=lambda r: -r[2])
        print("; ".join(f"{r[0]._name} {r[1]} {r[2]:.2f}" for r in rows))
        return rows

    @cmd
    def bridgeCentrality(field, weight=None):
        """Finds the nodes that tie one group to another (Jones, Ma & McNally 2019),
        for symptoms that link two disorders or people who link two teams. It
        stores bridge_strength (total size of a node's edges into other groups),
        bridge_ei (their signed sum: one-step expected influence),
        bridge_closeness (1 / average distance to the nodes of other groups, edges
        as long as 1/size) and bridge_betweenness (shortest paths between other
        groups that pass through it). Returns the nodes by bridge strength.

        Arguments:
            field   node field giving each node's group, e.g. community
            weight  edge field of edge weights (default: pcor if there is one,
                    else weight, else 1)

        Example: bridgeCentrality(community)"""
        gr = g()
        f = as_field(gr, field, "bridgeCentrality", (NODE,))
        nodes = gr._nodes_list()
        grp = {v: f.get(v) for v in nodes}
        wname = weight if weight is not None else ("pcor" if "pcor" in gr.edge_schema else
                                                   "weight" if "weight" in gr.edge_schema else None)
        wname = getattr(wname, "name", wname)

        def w(e):
            return float(getattr(e, wname)) if wname else 1.0
        st = {v: 0.0 for v in nodes}
        ei = {v: 0.0 for v in nodes}
        import networkx as nx
        G = nx.Graph()
        G.add_nodes_from(nodes)
        for e in gr._edges_list():
            x = w(e)
            if x != 0:
                G.add_edge(e._n1, e._n2, d=1 / abs(x))
            if grp[e._n1] != grp[e._n2]:
                for v in (e._n1, e._n2):
                    st[v] += abs(x)
                    ei[v] += x
        dist = dict(nx.all_pairs_dijkstra_path_length(G, weight="d"))
        clo = {}
        for v in nodes:
            ds = [dist[v][u] for u in nodes if grp[u] != grp[v] and u in dist[v]]
            clo[v] = len(ds) / sum(ds) if ds and sum(ds) > 0 else 0.0
        btw = {v: 0.0 for v in nodes}
        for s_ in nodes:
            for t_ in nodes:
                if s_._id < t_._id and grp[s_] != grp[t_] and t_ in dist[s_]:
                    paths = list(nx.all_shortest_paths(G, s_, t_, weight="d"))
                    for path in paths:
                        for v in path[1:-1]:
                            btw[v] += 1 / len(paths)
        for name, vals in (("bridge_strength", st), ("bridge_ei", ei), ("bridge_closeness", clo),
                           ("bridge_betweenness", btw)):
            fld = gr.addNodeField(name, DOUBLE, 0.0)
            for v, x in vals.items():
                fld.set(v, float(x))
        return GSet(sorted(nodes, key=lambda v: (-st[v], v._id)), "nodes by bridge strength")

    @cmd
    def makeFromCoexpression(filename, power=None, minSize=20, mergeCut=0.25, signed=False, count=5,
                             id=None, columns=None):  # noqa: A002
        """Finds co-expression modules as WGCNA does (Zhang & Horvath 2005): one row
        per gene, one numeric column per sample. Genes are correlated across
        samples and the correlations raised to a power that makes connectivity
        roughly scale-free. Topological overlap (how many strong partners two
        genes share) is clustered by average linkage and the tree cut top-down;
        modules whose eigengenes (first principal component) correlate closely
        are merged. Nodes get `module` (0 = largest; -1 = in no module, WGCNA's
        grey) and `kME` (correlation with their module's eigengene: hubs are near
        1); edges carry weight = overlap. eigengenes() then relates modules to
        sample traits. Up to 3000 genes: keep the most variable ones. Returns the
        modules.

        Arguments:
            filename  the expression table (CSV), one row per gene
            power     the power correlations are raised to (default: the smallest
                      of 1-10, 12, ..., 20 whose scale-free fit R^2 reaches 0.8)
            minSize   the tree is cut while both halves keep at least this many
                      genes
            mergeCut  modules whose eigengenes correlate above 1 - mergeCut are
                      merged
            signed    true keeps only positive co-expression
            count     each gene is linked to this many highest-overlap partners
            id        the column naming each gene (default: the first column)
            columns   the sample columns to use (default: every numeric column)

        Example: makeFromCoexpression("expression.csv")"""
        cols, rows, use = read_table(filename, None, columns)
        idc = id or cols[0]
        if idc not in cols:
            raise GuessError(f"no column {idc!r} (columns: {', '.join(cols)})")
        use = [c for c in use if c != idc]
        X = matrix(rows, use)
        ok = ~np.isnan(X).any(1) & (np.nanstd(X, 1) > 0)
        X, genes = X[ok], [rows[i][idc] for i in np.nonzero(ok)[0]]
        n = len(genes)
        if n > 3000:
            raise GuessError(f"{n} genes is too many (3000 at most): keep the most variable ones")
        if n < 2 * minSize:
            raise GuessError(f"{n} complete genes is too few for modules of {minSize}")
        if len(use) < 4:
            raise GuessError("need at least four samples")
        C = np.corrcoef(X)
        if power is None:
            fits = [(p, scale_free_fit(adjacency(C, p, signed).sum(1))) for p in POWERS]
            reached = [p for p, r in fits if r >= 0.8]
            # WGCNA's FAQ fallback for few samples when no power fits
            power = reached[0] if reached else (18 if signed else 9) if len(use) < 20 else (16 if signed else 8)
            r2 = dict(fits).get(power, scale_free_fit(adjacency(C, power, signed).sum(1)))
            note = "" if reached else " (no power reached fit 0.8; WGCNA's default for this many samples)"
        else:
            r2, note = scale_free_fit(adjacency(C, power, signed).sum(1)), ""
        A = adjacency(C, power, signed)
        T = tom(A)
        from .cohesion import agglomerate
        merges, heights = agglomerate(T, "average")
        Z = standardize(X)
        modules = merge_modules(Z, tree_cut(n, merges, int(minSize)), float(mergeCut))
        if modules:
            modules = reassign(Z, modules)
        gr = new_graph()
        from .builders import _ident
        names = []
        for i, gname in enumerate(genes):
            nm = _ident(gname) if _ident(gname) not in gr._nodes else f"{_ident(gname)}_{i}"
            nd = gr.addNode(nm)
            nd.label = gname
            names.append(nm)
        nodes = gr._nodes_list()
        session.last_dendrogram = {"nodes": list(nodes), "merges": merges, "heights": heights,
                                   "title": f"topological overlap, power {power}"}
        result = store_partition(gr, [[nodes[i] for i in m] for m in modules], "module", "module")
        kme = gr.addNodeField("kME", DOUBLE, 0.0)
        eig = {}
        for k, mod in enumerate(result):
            idx = [names.index(x._name) for x in mod]
            e = eigengene(Z[idx])
            eig[k] = e
            for i, x in zip(idx, mod):
                kme.set(x, float(np.corrcoef(Z[i], e)[0, 1]))
        T2 = T.copy()
        np.fill_diagonal(T2, -1)
        top = np.argsort(-T2, axis=1)[:, :max(1, int(count))]
        seen = set()
        for i in range(n):
            for j in top[i]:
                a, b = min(i, int(j)), max(i, int(j))
                if (a, b) not in seen:
                    seen.add((a, b))
                    gr.addUndirectedEdge(names[a], names[b], weight=float(T[a, b]))
        session.coexpression = {"samples": use, "eigengenes": eig}
        session.ns["frLayout"]()
        session.scene()
        grey = sum(1 for x in nodes if x.module == -1)
        print(f"{n} genes, {len(use)} samples: power {power} (scale-free fit {r2:.2f}){note}; "
              f"{len(result)} modules, {grey} genes in none")
        return result

    @cmd
    def eigengenes(traits=None):
        """Each module's eigengene from the last makeFromCoexpression: {module: [one
        value per sample]}, the module's main up-and-down pattern. With traits it
        instead prints and returns the correlation of every module with every
        trait and its p-value (Fisher z), WGCNA's module-trait table.

        Arguments:
            traits  a dict {name: [one number per sample]} (default: none, return
                    the eigengenes)"""
        data = getattr(session, "coexpression", None)
        if data is None:
            raise GuessError("run makeFromCoexpression first")
        eig = data["eigengenes"]
        if traits is None:
            return {k: [round(float(v), 4) for v in e] for k, e in eig.items()}
        m = len(data["samples"])
        out = {}
        for name, vals in dict(traits).items():
            t = np.asarray(vals, float)
            if t.shape != (m,):
                raise GuessError(f"trait {name!r} needs {m} values, one per sample")
            for k, e in eig.items():
                r = float(np.corrcoef(e, t)[0, 1])
                p = math.erfc(abs(math.atanh(min(abs(r), 0.999999))) * math.sqrt(max(m - 3, 1)) / math.sqrt(2))
                out[(k, name)] = (round(r, 3), float(f"{p:.2g}"))
        for (k, name), (r, p) in out.items():
            print(f"module {k}  {name}: r = {r:+.2f}, p = {p:.2g}")
        return out
