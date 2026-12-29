"""Reconstruction from dynamics (docs/archive/CNET5052_PLAN.md batch AE): lagged
correlation, conditional Granger and lasso in makeFromTimeSeries, quantile
bins for mutual information, degroot and saveRuns, per-node thresholds in
spread, makeThredgeCorr. References: the CNET 5052 class 08 notebook's code."""
import csv
from collections import Counter

import networkx as nx
import numpy as np
import pytest

from guess import Session, tsnets, varnets
from tests.test_gython import Recorder


def _s(cmd="makeSample('karate')"):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run(cmd), rec.of("error")
    return s


def _var(T=400, seed=1):
    """A VAR(1) where 0 drives 1 and 2, which both drive 3."""
    rng = np.random.default_rng(seed)
    A = np.zeros((5, 5))
    A[0, 1] = A[0, 2] = A[1, 3] = A[2, 3] = A[3, 4] = 0.4
    X = np.zeros((T, 5))
    for t in range(1, T):
        X[t] = 0.3 * X[t - 1] + X[t - 1] @ A + rng.normal(size=5)
    return X


def test_conditional_granger_and_lagged_correlation_match_the_notebook():
    X = _var()
    P, N = X[:-1], X[1:]

    def rv(y, Z):                       # the notebook's residual_variance: OLS with an intercept, 1/T
        Z1 = np.column_stack([np.ones(len(y)), Z])
        return np.mean((y - Z1 @ np.linalg.lstsq(Z1, y, rcond=None)[0]) ** 2)
    want = np.zeros((5, 5))
    for i in range(5):
        for j in range(5):
            if i != j:
                want[j, i] = 0.5 * np.log(rv(N[:, i], np.delete(P, j, 1)) / rv(N[:, i], P))
    S = tsnets.conditional_granger(P, N)
    assert np.allclose(S, want, atol=1e-12)
    top = {(int(j), int(i)) for j, i in zip(*np.unravel_index(np.argsort(-S, axis=None)[:5], S.shape))}
    assert top == {(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)}            # 0 -> 3 is explained away
    C = np.corrcoef(P, N, rowvar=False)[:5, 5:]
    np.fill_diagonal(C, 0)
    assert np.allclose(tsnets.lagged_correlation(P, N), C)


def test_degroot_runs_saved_and_read_back(tmp_path):
    s = _s()
    f = str(tmp_path / "runs.csv")
    assert s.run(f"runs = [degroot(seed=k, show=False) for k in range(5)]; saveRuns(runs, {f!r})"), s.rec.of("error")
    rows = list(csv.DictReader(open(f)))
    assert len(rows) == 5 * 201 and list(rows[0])[:2] == ["run", "step"] and len(rows[0]) == 36
    h = s.ns["runs"][0]
    v1 = s.graph.getNodeByName("n1")
    assert float(rows[3]["n1"]) == pytest.approx(h[3][v1])
    real = {frozenset((e.node1.name, e.node2.name)) for e in s.graph._edges_list()}
    for method, least in (("lasso", 0.75), ("lagged", 0.5), ("cgranger", 0.75)):
        assert s.run(f"makeFromTimeSeries({f!r}, day='run', beep='step', method={method!r})"), s.rec.of("error")
        best = {}
        for e in s.graph._edges_list():
            k = frozenset((e.node1.name, e.node2.name))
            best[k] = max(best.get(k, 0), e.weight)
        top = sorted(best, key=best.get, reverse=True)[:len(real)]
        assert len(real & set(top)) / len(real) >= least, method


def test_saved_states_spread_and_voter(tmp_path):
    s = _s("makeLattice([1, 3])")
    a, b, c = s.graph._nodes_list()
    s.run(f"Node.phi = 0.5; {c._name}.phi = 1.1")
    counts = s.ns["spread"]([a], model="threshold", threshold="phi", show=False)
    assert [b.infected_at, c.infected_at] == [1, -1]                # c's own threshold can't be met
    assert counts.infected == [{a}, {a, b}, {a, b}]
    f = str(tmp_path / "s.csv")
    s.ns["saveRuns"]([counts, counts], f)
    rows = list(csv.reader(open(f)))
    assert rows[0] == ["run", "step", a._name, b._name, c._name] and rows[-1] == ["1", "2", "1", "1", "0"]
    s.ns["saveRuns"](s.ns["voter"](2, steps=3, show=False), f)
    vals = {r[k] for r in list(csv.reader(open(f)))[1:] for k in (2, 3, 4)}
    assert vals <= {"0", "1"}


def test_quantile_bins_for_mutual_information():
    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    X = np.column_stack([x, x ** 2 + rng.normal(size=500), rng.integers(0, 2, 500)])
    cuts = np.unique(np.quantile(x, np.linspace(0, 1, 7)))           # the notebook's scores_mutual_information
    assert (varnets.quantile_binned(x, 6) == np.digitize(x, cuts[1:-1])).all()
    M = varnets.mi_matrix(X, 6, "quantile")
    a, b = varnets.quantile_binned(X[:, 0], 6), varnets.quantile_binned(X[:, 1], 6)
    pa, pb, pab = Counter(a), Counter(b), Counter(zip(a, b))
    want = sum(k / 500 * np.log(k * 500 / (pa[u] * pb[v])) for (u, v), k in pab.items())   # plug-in MI, nats
    assert M[0, 1] == pytest.approx(want)
    assert set(np.unique(varnets.mi_matrix(X[:, [0, 2]], 6, "quantile"))) != {0.0}  # 0/1 column keeps its states


def test_thredgecorr_matches_the_notebook():
    # the class 08 notebook's sample_thredgecorr_adjacency(250, covariance=0.25, mean_degree=10, rng_seed=260):
    # avg degree 11.016, clustering (networkx average_clustering) 0.243753, largest component 220
    s = _s("makeThredgeCorr(250, covariance=0.25, degree=10, seed=260, layout=False)")
    G = nx.Graph()
    G.add_nodes_from(n._name for n in s.graph._nodes_list())
    G.add_edges_from((e.node1.name, e.node2.name) for e in s.graph._edges_list())
    assert 2 * G.number_of_edges() / 250 == pytest.approx(11.016)
    assert nx.average_clustering(G) == pytest.approx(0.243753, abs=1e-6)
    assert max(len(x) for x in nx.connected_components(G)) == 220
    assert not s.run("makeThredgeCorr(20, covariance=0.6)")
