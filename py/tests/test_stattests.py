import itertools
import random

import numpy as np
import pytest

from guess import measures, varnets
from guess.stattests import auc, censored_fit, local_fdr, p_adjust, rank_avg, roc_curve
from tests.test_twomode import _s, val

P = [0.01, 0.02, 0.03, 0.04, 0.05, 0.2, 0.5, 0.0001, 0.03, np.nan]


# p <- c(0.01, 0.02, 0.03, 0.04, 0.05, 0.2, 0.5, 0.0001, 0.03, NA)
# for (m in c("BH","bonferroni","holm","hochberg","BY")) cat(m, signif(p.adjust(p, m), 7), "\n")
@pytest.mark.parametrize("method,want", [
    ("BH", [0.045, 0.054, 0.054, 0.06, 0.06428571, 0.225, 0.5, 9e-04, 0.054]),
    ("bonferroni", [0.09, 0.18, 0.27, 0.36, 0.45, 1, 1, 9e-04, 0.27]),
    ("holm", [0.08, 0.14, 0.18, 0.18, 0.18, 0.4, 0.5, 9e-04, 0.18]),
    ("hochberg", [0.08, 0.14, 0.15, 0.15, 0.15, 0.4, 0.5, 9e-04, 0.15]),
    ("BY", [0.1273036, 0.1527643, 0.1527643, 0.1697381, 0.1818622, 0.6365179, 1, 0.002546071, 0.1527643]),
])
def test_adjusted_p_values_match_p_adjust(method, want):
    got = p_adjust(P, method)
    assert np.isnan(got[-1]) and np.allclose(got[:-1], want, rtol=1e-6)


# s <- c(3,1,2,2,5,0,2,4,1,3); l <- c(1,0,1,0,1,0,0,1,0,1)
# performance(prediction(s, l), "auc")@y.values -> 0.96; rank(s); rank(-s)
def test_auc_rank_and_roc_match_r():
    s, lab = [3, 1, 2, 2, 5, 0, 2, 4, 1, 3], [1, 0, 1, 0, 1, 0, 0, 1, 0, 1]
    assert auc(s, lab) == pytest.approx(0.96)
    assert rank_avg(s).tolist() == [7.5, 2.5, 5, 5, 10, 1, 5, 9, 2.5, 7.5]
    assert rank_avg(-np.array(s)).tolist() == [3.5, 8.5, 6, 6, 1, 10, 6, 2, 8.5, 3.5]
    fpr, tpr, _ = roc_curve(s, lab)
    assert fpr.tolist() == [0, 0, 0, 0, 0.4, 0.8, 1] and tpr.tolist() == [0, 0.2, 0.4, 0.8, 1, 1, 1]
    assert np.trapezoid(tpr, fpr) == pytest.approx(0.96)


# s <- c(3,1,2,2,5,0,2,4,1,3); l <- c(1,0,1,0,1,0,0,1,0,1)
# sklearn.metrics.average_precision_score(l, s) -> 0.942857; precision at 6: (4 + 2 * 1/3) / 6 (a tie at 2)
def test_roc_average_precision_and_precision_at_k():
    s = _s()
    r = val(s, "roc([3, 1, 2, 2, 5, 0, 2, 4, 1, 3], [1, 0, 1, 0, 1, 0, 0, 1, 0, 1], show=false, k=[3, 6])")
    assert r["averagePrecision"] == pytest.approx(0.9428571)
    assert r["precision"] == {3: 1.0, 6: pytest.approx(7 / 9)}


def test_commands():
    s = _s()
    assert val(s, "roc([3, 1, 2, 2, 5, 0, 2, 4, 1, 3], [1, 0, 1, 0, 1, 0, 0, 1, 0, 1], show=false)")["auc"] == pytest.approx(0.96)
    assert s.run("makeSample('karate')")
    r = val(s, "roc(degree, club == 'Officer', show=false)")         # a field against a set of nodes
    officer = [n.degree for n in s.graph._nodes_list() if n.club == "Officer"]
    hi = [n.degree for n in s.graph._nodes_list() if n.club != "Officer"]
    assert r["auc"] == pytest.approx(auc(officer + hi, [1] * len(officer) + [0] * len(hi)))
    assert val(s, "adjustP([0.01, 0.04, 0.03])") == pytest.approx([0.03, 0.04, 0.04])
    assert val(s, "rankValues([3, 1, 3], descending=true)") == [1.5, 3, 1.5]
    ranks = val(s, "rankValues(degree)")
    assert len(ranks) == len(s.graph._nodes_list()) and min(ranks.values()) >= 1
    assert not s.run("adjustP([0.5], 'magic')")


def _fdr_data(seed=3):
    rng = np.random.default_rng(seed)
    return np.r_[rng.normal(0, 1.5, 900), rng.uniform(4, 8, 50), -rng.uniform(4, 8, 50)]


# the same values written to z.csv / p.csv, then in R (fdrtool 1.2.18):
# f <- fdrtool(z, plot=FALSE, cutoff.method="pct0"); f$param; sum(f$qval<.05); sum(f$lfdr<.2); f$qval[c(901,1)]; f$lfdr[c(901,1)]
#   cutoff 2.083699, eta0 0.8795831, sd 1.437975; 107; 102; 0.000105897 0.207319; 0.000413912 0.857802
# censored.fit(abs(z), 3, "normal"): eta0 0.8934652, sd 1.46669
# fdrtool(p, "pvalue", cutoff.method="pct0"): cutoff 0.1118054, eta0 0.8444096; 87; 86
# fdrtool(tanh(z/8), "correlation", cutoff.method="pct0"): cutoff 0.2547278, eta0 0.8834696, kappa 32.21989; 107; 95
def test_local_fdr_matches_fdrtool():
    z = _fdr_data()
    o = local_fdr(z)
    assert o["cutoff"] == pytest.approx(2.083699, rel=1e-6) and o["eta0"] == pytest.approx(0.8795831, rel=1e-5)
    assert o["sd"] == pytest.approx(1.437975, rel=1e-5)
    assert (o["qvalue"] < 0.05).sum() == 107 and (o["lfdr"] < 0.2).sum() == 102
    assert o["qvalue"][[900, 0]] == pytest.approx([0.000105897, 0.207319], rel=1e-4)
    assert o["lfdr"][[900, 0]] == pytest.approx([0.000413912, 0.857802], rel=1e-4)
    assert censored_fit(np.abs(z), 3, "normal") == pytest.approx((0.8934652, 1.46669), rel=1e-5)
    p = np.r_[np.random.default_rng(4).uniform(size=800), np.random.default_rng(5).beta(0.3, 6, 200)]
    o = local_fdr(p, "pvalue")
    assert o["eta0"] == pytest.approx(0.8444096, rel=1e-6) and (o["qvalue"] < 0.05).sum() == 87 and (o["lfdr"] < 0.2).sum() == 86
    o = local_fdr(np.tanh(z / 8), "correlation")
    assert o["eta0"] == pytest.approx(0.8834696, rel=1e-5) and o["kappa"] == pytest.approx(32.21989, rel=1e-4)
    assert (o["qvalue"] < 0.05).sum() == 107 and (o["lfdr"] < 0.2).sum() == 95


def _hub_data(n=40, p=30, seed=7):
    """n rows of p Gaussian variables: three hubs, each partially correlated with nine others."""
    K = np.eye(p)
    for h in (0, 10, 20):
        K[h, h + 1:h + 10] = K[h + 1:h + 10, h] = 0.3
    return np.random.default_rng(seed).multivariate_normal(np.zeros(p), np.linalg.inv(K), n)


# the same data written to hub.csv (full precision), then in R (huge 1.3.x):
# out <- huge(X, method="mb"); sapply(out$path, function(A) sum(A)/2)        0 14 30 42 55 76 107 151 190 223
# og <- huge(X, method="glasso"); sapply(og$path, function(A) sum(A)/2)      0 15 41 62 88 116 139 162 199 238
# set.seed(1); huge.select(out, criterion="stars")$opt.index                 3 (30 edges)
# set.seed(1); r <- huge.select(out, criterion="ric"): opt.lambda 0.3875621, 36 edges
# BH-adjusted Fisher-z tests of cor(X) (the book's 7.8-7.13): 46 below 0.05; max first-order partial p (7.16-7.18): 4
def test_high_dimensional_ggms_match_huge():
    X = _hub_data()
    S = np.corrcoef(X, rowvar=False)
    lams = varnets.huge_lambdas(S)

    def edges(W):
        return int((np.triu(W, 1) != 0).sum())
    assert [edges(W) for _, W in varnets.huge_path(S, "mb", lams)] == [0, 14, 30, 42, 55, 76, 107, 151, 190, 223]
    assert [edges(W) for _, W in varnets.huge_path(S, "glasso", lams)] == [0, 15, 41, 62, 88, 116, 139, 162, 199, 238]
    assert varnets.stars(X, "mb", lams)[0] == 2
    assert varnets.ric(X) == pytest.approx(0.3876, abs=0.03)          # huge's RIC is a different random draw
    assert edges(varnets.tested_network(S, len(X), 0, 0.05)[0]) == 46
    assert edges(varnets.tested_network(S, len(X), 1, 0.05)[0]) == 4


def test_more_variables_than_rows(tmp_path):
    X = _hub_data(n=20)
    f = tmp_path / "genes.csv"
    np.savetxt(f, X, delimiter=",", header=",".join(f"g{i}" for i in range(30)), comments="")
    s = _s()
    assert not s.run(f"makeFromPartialCorrelations({str(f)!r})")         # EBIC glasso still needs more rows
    for opts in ("method='mb'", "method='glasso', select='stars'", "method='correlation'", "method='partial1'"):
        assert s.run(f"makeFromPartialCorrelations({str(f)!r}, {opts})"), opts
    assert len(s.graph._nodes_list()) == 30
    e = s.graph._edges_list()
    assert all(x.qvalue < 0.05 and x.pvalue <= x.qvalue for x in e)


# R: out <- huge(X, method="mb"); set.seed(1); huge.select(out, criterion="stars")   opt.index 3, opt.lambda 0.430437
def test_stars_prints_the_chosen_lambda(tmp_path):
    f = tmp_path / "hub.csv"
    np.savetxt(f, _hub_data(), delimiter=",", header=",".join(f"g{i}" for i in range(30)), comments="")
    from tests.test_small_batch import _s as session
    s = session()
    assert s.run(f"makeFromPartialCorrelations({str(f)!r}, method='mb', select='stars')"), s.rec.of("error")
    assert "stars lambda 0.4304, 3 of 10 on the path" in "".join(m["text"] for m in s.rec.of("text"))


# fblog-style check of the exact AUC: the hold-out AUC no longer depends on which methods are asked for,
# and equals the AUC over every pair never linked, computed directly
def test_evaluate_links_auc_is_exact():
    s = _s()
    assert s.run("makeSample('karate')")
    g = s.graph
    both = measures.holdout(g, ["common", "adamic_adar"], 0.1, 0)[0]
    one, k = measures.holdout(g, ["adamic_adar"], 0.1, 0)[:2]
    assert both["adamic_adar"]["auc"] == one["adamic_adar"]["auc"]
    nodes = g._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    pairs = sorted({(min(idx[e._n1], idx[e._n2]), max(idx[e._n1], idx[e._n2])) for e in g._edges_list()})
    hidden = set(random.Random(0).sample(pairs, k))
    nb = [set() for _ in nodes]
    for a, b in pairs:
        if (a, b) not in hidden:
            nb[a].add(b)
            nb[b].add(a)
    sc = measures.link_scores(nb, "common")
    cand = [q for q in itertools.combinations(range(len(nodes)), 2) if q not in set(pairs) or q in hidden]
    assert both["common"]["auc"] == pytest.approx(auc([sc.get(q, 0) for q in cand], [q in hidden for q in cand]))
