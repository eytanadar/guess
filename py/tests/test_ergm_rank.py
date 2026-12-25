"""statnet plan step 3b: rank-order ERGMs (ergm.rank; Krivitsky & Butts 2017) on
Newcomb's fraternity. Statistics from R (ergm 4.12, ergm.rank 4.1.2: summary() on
newcomb[[2]] with response="descrank"); the fit is compared with R's within its
standard errors."""

from pathlib import Path

import numpy as np

from guess import ergmrank as R
from tests.test_small_batch import _s, ev

NEWCOMB = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "newcomb.gdf"


def _newcomb():
    s = _s()
    # newcomb.gdf has R's "rank" (1 = first choice); the terms read higher values as preferred (R's "descrank")
    assert s.run(f"makeFromGDF({str(NEWCOMB)!r})\nEdge.desc0 = 0\nEdge.desc1 = 0\nNode.idx = 0\n"
                 "for e in g.edges:\n    e.desc0 = 17 - e.rank0\n    e.desc1 = 17 - e.rank1\n"
                 "for v in g.nodes:\n    v.idx = int(v.name[1:])\n"), s.rec.of("error")
    return s


def test_statistics_match_r():
    s = _newcomb()
    got = ev(s, 'ergmStats(rank.deference + rank.nonconformity + rank.nonconformity("localAND") + '
                'rank.nonconformity("local1") + rank.nonconformity("local2") + rank.nonconformity("thresholds", [4, 12]) + '
                'rank.nonconformity("thresholds", 8) + rank.nonconformity("geometric", 0.5) + rank.inconsistency(desc0) + '
                'rank.edgecov(desc0) + rank.nodeicov(idx), response=desc1)')
    assert got == {"deference": 806, "nonconformity": 12516, "nonconformity.localAND": 4120,
                   "nonconformity.local1": 8029, "nonconformity.local2": 4120, "nonconformity.over.12": 7380,
                   "nonconformity.over.4": 12680, "nonconformity.over.8": 13540,
                   "nonconformity.gw..0.5": 2822.87854, "inconsistency.desc0": 1008,
                   "edgecov.rank.desc0": 7470, "nodeicov.rank.idx": 856}
    # R: weights=function(i, j, k) i + j * k, by node number; and centred on their mean
    assert s.run("def w(i, j, k):\n    return i.idx + j.idx * k.idx\n"), s.rec.of("error")
    assert ev(s, "ergmStats(rank.inconsistency(desc0, weights=w), response=desc1)") == {"inconsistency.desc0": 96366}
    assert ev(s, "ergmStats(rank.inconsistency(desc0, weights=w, wtcenter=true), response=desc1)") == \
        {"inconsistency.desc0:wc": 7158}


def test_swap_changes_are_statistic_differences():
    rng = np.random.default_rng(3)
    n = 7
    Y = np.zeros((n, n))
    for i in range(n):
        Y[i, [j for j in range(n) if j != i]] = rng.permutation(n - 1) + 1
    X = rng.integers(1, 4, (n, n)).astype(float)
    terms = [R.Deference(["d"]), R.Covariate(["e"], X), R.Inconsistency(["i"], X, rng.random((n, n, n)))]
    terms += [R.Nonconformity(["n"], to, None) for to in ("all", "localAND", "local1", "local2")]
    terms += [R.Nonconformity(["a", "b"], "thresholds", [5, 2]), R.Nonconformity(["g"], "geometric", 0.4)]

    def stats(Y):
        return np.concatenate([t.stat(Y, True) for t in terms])
    o = R.Order(Y.copy())
    for _ in range(40):
        i = int(rng.integers(n))
        j, k = rng.choice([x for x in range(n) if x != i], 2, replace=False)
        before, s0 = [np.atleast_1d(t.part(o, i)) for t in terms], stats(o.Y)
        o.Y[i, j], o.Y[i, k] = o.Y[i, k], o.Y[i, j]
        o.set_row(i)
        ch = np.concatenate([np.atleast_1d(t.part(o, i)) - b for t, b in zip(terms, before)])
        assert np.allclose(ch, stats(o.Y) - s0)
        assert np.array_equal(o.I, R.comparisons(o.Y)) and np.array_equal(o.S, o.I.sum(0))


def test_fit_matches_r():
    s = _newcomb()
    assert s.run('fit = ergm(rank.deference + rank.nonconformity("localAND"), response=desc0, '
                 'reference="CompleteOrder", seed=3, samples=100, loglik=false)'), s.rec.of("error")
    fit = s.ns["fit"]
    # R: ergm(newcomb[[1]] ~ rank.deference + rank.nonconformity("localAND"), response="descrank",
    #         reference=~CompleteOrder): -0.160513 (0.038544), -0.020184 (0.005919)
    for name, want, se in (("deference", -0.160513, 0.038544), ("nonconformity.localAND", -0.020184, 0.005919)):
        assert abs(fit.coef[name] - want) < se, (name, fit.coef[name])
    assert fit.reference == "CompleteOrder"
    assert s.run("simulateERGM(fit)"), s.rec.of("error")
    rows = {}
    for e in s.graph._edges_list():
        rows.setdefault(e._n1, []).append(e.desc0)
    assert all(sorted(v) == list(range(1, 17)) for v in rows.values())       # still complete orders


def test_errors():
    s = _newcomb()
    assert s.run("Edge.tie = 1")
    assert not s.run('ergm(rank.deference, response=tie, reference="CompleteOrder", samples=10)')
    assert "no ties" in s.rec.of("error")[-1]["summary"]
    assert not s.run("ergm(rank.deference)")
    assert "valued" in s.rec.of("error")[-1]["summary"]
    assert not s.run('ergmStats(rank.nonconformity("local3"), response=desc0)')
    assert "to should be one of" in s.rec.of("error")[-1]["summary"]
