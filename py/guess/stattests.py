"""Statistics toolkit for scores and tests, written from the published methods:

    roc(scores, labels)         ROC curve and exact AUC (Mann-Whitney, ties count half)
    adjustP(pvalues, method)    multiple-testing correction, as R's p.adjust: Bonferroni,
                                Holm (1979), Hochberg (1988), Benjamini & Hochberg (1995),
                                Benjamini & Yekutieli (2001)
    localFDR(values, statistic) tail-area and local false discovery rates with an
                                empirical null (Strimmer 2008, after Efron 2004)
    rankValues(values)          ranks with ties averaged, as R's rank

numpy only.
"""
import math

import numpy as np

from .model import NODE, Field, GuessError, elements_of
from .varnets import _GL, ranks


def rank_avg(x):
    """Ranks 1..n of a 1-d array, ties averaged."""
    return ranks(np.asarray(x, float)[:, None])[:, 0]


def auc(scores, labels):
    """Exact area under the ROC curve: the chance a positive outscores a
    negative, ties counting half (the Mann-Whitney statistic)."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    npos, nneg = int(y.sum()), int((~y).sum())
    if not npos or not nneg:
        raise GuessError("roc needs both positive and negative labels")
    return float((rank_avg(s)[y].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def roc_curve(scores, labels):
    """(false positive rates, true positive rates, thresholds), from the
    highest threshold down; tied scores make one step."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    last = np.r_[np.nonzero(np.diff(s))[0], len(s) - 1]
    tp, fp = np.cumsum(y)[last], np.cumsum(~y)[last]
    return (np.r_[0.0, fp / max(fp[-1], 1)], np.r_[0.0, tp / max(tp[-1], 1)], np.r_[np.inf, s[last]])


def average_precision(scores, labels):
    """Area under the precision-recall curve as scikit-learn's
    average_precision_score: the sum over thresholds of precision times the
    rise in recall; tied scores make one step."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    last = np.r_[np.nonzero(np.diff(s))[0], len(s) - 1]
    tp = np.cumsum(y)[last]
    return float((np.diff(np.r_[0, tp]) * tp / (last + 1)).sum() / max(tp[-1], 1))


def precision_at(scores, labels, k):
    """The share of positives among the k top scores, ties at the cut broken
    at random (its expected value)."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    k = min(int(k), len(s))         # k past the end: all of them
    if k < 1:
        raise GuessError("k should be at least 1, with at least one score")
    t = np.sort(s)[::-1][k - 1]
    above, tied = s > t, s == t
    return float((y[above].sum() + (k - above.sum()) * y[tied].mean()) / k)


P_METHODS = ("BH", "bonferroni", "holm", "hochberg", "BY", "none")


def p_adjust(p, method="BH"):
    """Adjusted p-values in the input order, as R's p.adjust (NaN stays NaN
    and doesn't count as a test)."""
    p = np.asarray(p, float)
    out = np.full(p.shape, np.nan)
    ok = ~np.isnan(p)
    q, m = p[ok], int(ok.sum())
    if m == 0 or method == "none":
        out[ok] = q
        return out
    i = np.arange(1, m + 1)
    if method == "bonferroni":
        r = np.minimum(1, m * q)
    elif method in ("holm",):
        o = np.argsort(q, kind="stable")
        r = np.empty(m)
        r[o] = np.minimum(1, np.maximum.accumulate((m - i + 1) * q[o]))
    elif method in ("hochberg", "BH", "BY"):
        o = np.argsort(q, kind="stable")[::-1]          # largest first
        k = np.arange(m, 0, -1)
        factor = {"hochberg": m - k + 1, "BH": m / k, "BY": m / k * (1 / i).sum()}[method]
        r = np.empty(m)
        r[o] = np.minimum(1, np.minimum.accumulate(factor * q[o]))
    else:
        raise GuessError(f"method should be one of {', '.join(P_METHODS)}")
    out[ok] = r
    return out


# ---- local FDR (Strimmer 2008) ------------------------------------------------

FDR_STATS = ("normal", "correlation", "pvalue")
_NODES, _WEIGHTS = _GL


def cor0_cdf(y, kappa):
    """P(|r| <= y) for a sample correlation with no true correlation and
    kappa degrees of freedom (r^2 ~ Beta(1/2, (kappa-1)/2)); Gauss-Legendre
    on [0, y]."""
    y = np.asarray(y, float)
    a = (kappa - 3) / 2
    lognorm = math.lgamma(kappa / 2) - math.lgamma(0.5) - math.lgamma((kappa - 1) / 2)
    t = y[..., None] * (_NODES + 1) / 2
    dens = 2 * np.exp(lognorm + a * np.log1p(-np.minimum(t * t, 1 - 1e-15)))
    return np.clip((dens * _WEIGHTS).sum(-1) * y / 2, 0, 1)


def cor0_logpdf(y, kappa):
    lognorm = math.lgamma(kappa / 2) - math.lgamma(0.5) - math.lgamma((kappa - 1) / 2)
    return math.log(2) + lognorm + (kappa - 3) / 2 * np.log1p(-np.minimum(y * y, 1 - 1e-15))


_erf = np.frompyfunc(math.erf, 1, 1)


def null_model(statistic):
    """(cdf(y, theta), logpdf(y, theta)) of the null for y = |statistic|."""
    if statistic == "normal":
        return (lambda y, s: np.asarray(_erf(np.asarray(y, float) / (s * math.sqrt(2))), float),
                lambda y, s: math.log(2 / math.pi) / 2 - 0.5 * (y / s) ** 2 - math.log(s))
    return cor0_cdf, cor0_logpdf


def golden(f, lo, hi, iters=60):
    """The maximizer of a unimodal f on [lo, hi]."""
    g = (math.sqrt(5) - 1) / 2
    c, d = hi - g * (hi - lo), lo + g * (hi - lo)
    fc, fd = f(c), f(d)
    for _ in range(iters):
        if fc > fd:
            hi, d, fd = d, c, fc
            c = hi - g * (hi - lo)
            fc = f(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + g * (hi - lo)
            fd = f(d)
    return (lo + hi) / 2


def censored_fit(y, cutoff, statistic):
    """Truncated maximum likelihood of the null's scale from the values below
    the cutoff, and eta0 = m_t / (m F0(cutoff)), at most 1. Returns (eta0, theta)."""
    m = len(y)
    if statistic == "pvalue":                          # y is the p-value; null = uniform above the cutoff
        return min(1.0, float((y >= cutoff).sum()) / (m * (1 - cutoff))), None
    cdf, logpdf = null_model(statistic)
    yt = y[y < cutoff]
    if len(yt) < 2:
        raise GuessError("localFDR: too few values below the cutoff to fit the null")

    def loglik(lt):
        t = math.exp(lt)
        return float(logpdf(yt, t).sum() - len(yt) * math.log(max(float(cdf(cutoff, t)), 1e-300)))
    lo, hi = (math.log(1e-3 * cutoff), math.log(10 * cutoff)) if statistic == "normal" else (math.log(3.01), math.log(1e6))
    theta = math.exp(golden(loglik, lo, hi))
    return min(1.0, len(yt) / (m * float(cdf(cutoff, theta)))), theta


def pvalues_of(y, statistic, theta):
    if statistic == "normal":                          # erfc keeps tiny p-values exact
        return np.asarray(np.frompyfunc(math.erfc, 1, 1)(y / (theta * math.sqrt(2))), float)
    return y if statistic == "pvalue" else 1 - cor0_cdf(y, theta)


def grenander(p, eta0):
    """Strimmer's modified Grenander estimate at each p (in input order): the
    least concave majorant of the p-values' ECDF, kept within
    eta0 p <= F(p) <= 1 - eta0 (1 - p). Returns (F, f)."""
    m = len(p)
    o = np.argsort(p, kind="stable")
    x = p[o]
    F = np.arange(1, m + 1) / m
    F = np.clip(F, eta0 * x, 1 - eta0 * (1 - x))
    xs, Fs = np.r_[0.0, x, 1.0], np.r_[0.0, F, 1.0]
    hull = []                                          # upper hull, left to right
    for i in range(len(xs)):
        while len(hull) >= 2:
            a, b = hull[-2], hull[-1]
            if (Fs[b] - Fs[a]) * (xs[i] - xs[a]) <= (Fs[i] - Fs[a]) * (xs[b] - xs[a]):
                hull.pop()
            else:
                break
        hull.append(i)
    hx, hF = xs[hull], Fs[hull]
    keep = np.r_[True, np.diff(hx) > 0]
    hx, hF = hx[keep], hF[keep]
    slope = np.diff(hF) / np.diff(hx)
    seg = np.clip(np.searchsorted(hx, x, side="right") - 1, 0, len(slope) - 1)
    Fo, fo = np.empty(m), np.empty(m)
    Fo[o], fo[o] = np.interp(x, hx, hF), slope[seg]
    return Fo, fo


def local_fdr(x, statistic="normal", cutoff=None):
    """fdrtool's computation (Strimmer 2008): {"pvalue", "qvalue" (tail-area
    Fdr), "lfdr" (local fdr), "eta0", "cutoff", "sd" or "kappa"}."""
    if statistic not in FDR_STATS:
        raise GuessError(f"statistic should be one of {', '.join(FDR_STATS)}")
    x = np.asarray(x, float)
    if np.isnan(x).any() or len(x) < 10:
        raise GuessError("localFDR needs at least 10 values and no blanks")
    if statistic == "pvalue" and (x.min() < 0 or x.max() > 1):
        raise GuessError('statistic="pvalue" needs values between 0 and 1')
    if statistic == "correlation" and np.abs(x).max() >= 1:
        raise GuessError('statistic="correlation" needs values between -1 and 1')
    y = x if statistic == "pvalue" else np.abs(x)
    # fdrtool's cutoff.method="pct0": its default "fndr" rule isn't published in enough detail to reproduce
    c = float(np.quantile(y, 0.25 if statistic == "pvalue" else 0.75)) if cutoff is None else float(cutoff)
    eta0, theta = censored_fit(y, c, statistic)
    p = pvalues_of(y, statistic, theta)
    F, f = grenander(p, eta0)
    with np.errstate(divide="ignore", invalid="ignore"):
        q = np.where(F > 0, np.minimum(1, eta0 * p / F), 1.0)
        lfdr = np.where(f > 0, np.minimum(1, eta0 / f), 1.0)
    out = {"pvalue": p, "qvalue": q, "lfdr": lfdr, "eta0": eta0, "cutoff": c}
    if theta is not None:
        out["sd" if statistic == "normal" else "kappa"] = theta
    return out


# ---- commands -----------------------------------------------------------------

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def elements(f):
        gr = session.graph
        return gr._nodes_list() if f.kind == NODE else gr._edges_list()

    def series(x, what):
        """(numbers, elements or None) from a field, a dict or a list."""
        if isinstance(x, Field):
            els = elements(x)
            return [x.get(e) for e in els], els
        if isinstance(x, dict):
            return list(x.values()), list(x)
        if isinstance(x, (str, bytes)) or not hasattr(x, "__iter__"):
            raise GuessError(f"{what} should be a field or a list of numbers")
        return list(x), None

    def numbers(vals, what):
        try:
            return np.array([np.nan if v is None else float(v) for v in vals])
        except (TypeError, ValueError):
            raise GuessError(f"{what} should be numbers") from None

    def keyed(out, els):
        return dict(zip(els, out)) if els is not None else list(out)

    @cmd
    def roc(scores, labels, plot=False, show=True, k=None):
        """How well a score separates two kinds of things: the ROC curve and
        its area (AUC, the chance that a positive scores above a negative;
        ties count half; 0.5 is chance). Use it for link prediction (a score
        per pair, 1 where there is an edge), a classifier, or a centrality
        against a known group. Returns {"auc", "averagePrecision" (as
        scikit-learn's average_precision_score), "fpr", "tpr", "thresholds"},
        and "precision" ({k: the share of positives among the k top scores})
        when k is given; ties at the k-th score count as broken at random.

        Arguments:
            scores  a numeric field, or a list of numbers
            labels  what is positive: a field (true or nonzero is positive),
                    a set of nodes or edges (members are positive) when scores
                    is a field, or a list of 0/1 in the order of scores
            plot    true draws the curve
            show    true prints the AUC
            k       a number or a list of numbers for precision at k

        Example: roc(betweenness, dept == 'dept1', k=[5, 10])"""
        s, els = series(scores, "scores")
        members = [] if isinstance(labels, Field) else list(elements_of(labels))
        if isinstance(labels, Field) or members:
            if els is None:
                raise GuessError("labels given as a field or a set need scores as a field")
            members = set(members)
            y = [bool(labels.get(e)) if isinstance(labels, Field) else e in members for e in els]
        else:
            y = [bool(v) for v in series(labels, "labels")[0]]
        s = numbers(s, "scores")
        if len(y) != len(s):
            raise GuessError(f"{len(s)} scores but {len(y)} labels")
        keep = ~np.isnan(s)
        s, y = s[keep], np.asarray(y, bool)[keep]
        a = auc(s, y)
        fpr, tpr, th = roc_curve(s, y)
        ap = average_precision(s, y)
        ks = [] if k is None else [k] if isinstance(k, (int, float)) else list(k)
        prec = {int(x): precision_at(s, y, x) for x in ks}
        if show:
            at = "".join(f", precision@{x} {v:.4f}" for x, v in prec.items())
            print(f"AUC {a:.4f}, average precision {ap:.4f}{at} ({int(y.sum())} positive, {int((~y).sum())} negative)")
        if plot:
            session.ns["plotLine"]({"ROC": list(zip(fpr.tolist(), tpr.tolist())),
                                    "chance": [(0, 0), (1, 1)]}, title="ROC curve",
                                   xlabel="false positive rate", ylabel="true positive rate", dashed=["chance"])
        out = {"auc": a, "averagePrecision": ap, "fpr": fpr.tolist(), "tpr": tpr.tolist(), "thresholds": th.tolist()}
        return {**out, "precision": prec} if ks else out

    @cmd
    def adjustP(pvalues, method="BH"):
        """Adjusts p-values for testing many things at once, as R's p.adjust.
        Returns the adjusted values in the same order (a dict for a field);
        keep the ones below 0.05.

        Arguments:
            pvalues  a list of p-values, or a numeric field
            method   "BH" (Benjamini-Hochberg: the false discovery rate),
                     "BY" (Benjamini-Yekutieli: the same under any dependence),
                     "bonferroni", "holm" or "hochberg" (the chance of any false
                     positive), or "none"

        Example: adjustP([0.01, 0.04, 0.03])"""
        vals, els = series(pvalues, "pvalues")
        p = numbers(vals, "pvalues")
        if (p[~np.isnan(p)] < 0).any() or (p[~np.isnan(p)] > 1).any():
            raise GuessError("p-values should be between 0 and 1")
        return keyed(p_adjust(p, method).tolist(), els)

    @cmd
    def localFDR(values, statistic="normal", cutoff=None, show=True):
        """False discovery rates for many test statistics at once, with the
        null distribution estimated from the data (an empirical null, as
        fdrtool; Strimmer 2008). For each value it gives the p-value, the
        q-value (tail-area false discovery rate: keep q < 0.05) and the local
        fdr (the chance this one is null). Returns {"pvalue", "qvalue",
        "lfdr", "eta0" (the share of nulls), "cutoff", and "sd" or "kappa"
        (the null's width)}; lists in the input order, or dicts for a field.

        Arguments:
            values     the statistics: a list or a numeric field
            statistic  "normal" (z-scores; the null is normal with a fitted
                       spread), "correlation" (correlations; the null has
                       fitted degrees of freedom kappa) or "pvalue"
            cutoff     where the null is fitted: values of |statistic| below it
                       (p-values above it) are taken as mostly null; default:
                       the 75% quantile of |values| (the 25% quantile of
                       p-values), as fdrtool's cutoff.method="pct0"
            show       true prints a summary

        Example: localFDR(zscores)"""
        vals, els = series(values, "values")
        out = local_fdr(numbers(vals, "values"), statistic, cutoff)
        if show:
            scale = f", sd {out['sd']:.4g}" if "sd" in out else f", kappa {out['kappa']:.4g}" if "kappa" in out else ""
            print(f"eta0 {out['eta0']:.4f}{scale}, cutoff {out['cutoff']:.4g}; "
                  f"{int((out['qvalue'] < 0.05).sum())} with q < 0.05, {int((out['lfdr'] < 0.2).sum())} with lfdr < 0.2")
        return {k: keyed(v.tolist(), els) if isinstance(v, np.ndarray) else v for k, v in out.items()}

    @cmd
    def rankValues(values, descending=False):
        """Ranks numbers from 1 (the smallest), ties sharing their average
        rank, as R's rank. Returns a list in the input order, or {element:
        rank} for a field.

        Arguments:
            values     a list of numbers or a numeric field
            descending  true ranks the largest first

        Example: rankValues(betweenness, descending=true)"""
        vals, els = series(values, "values")
        x = numbers(vals, "values")
        return keyed(rank_avg(-x if descending else x).tolist(), els)
