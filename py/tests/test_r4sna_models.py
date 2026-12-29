"""docs/R4SNA_PLAN.md batch O: directed G(n,p), cugTest's gnp/man models and count measures,
ergmDiagnostics' Geweke and mean tests, plotHistogram(mark=), Poisson and ordinal
nodeRegression. Reference numbers from R (coda, MASS::polr, glm), computed once and copied."""
import numpy as np
import pytest

from guess import Session
from tests.test_gython import Recorder


def _s(code=None):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    if code:
        assert s.run(code), rec.of("error")
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.rec.of("error")
    return s.ns["__v"]


def test_directed_erdos_renyi():
    s = _s("makeErdosRenyiRandom(200, 0.05, directed=true)")
    assert all(e._directed for e in s.graph._edges_list())
    # networkx: nx.gnp_random_graph(200, 0.05, directed=True) has 0.05 * 200 * 199 = 1990 edges on average
    assert abs(len(s.graph._edges) - 1990) < 4 * (1990 * 0.95) ** 0.5
    assert not any(e._directed for e in _s("makeErdosRenyiRandom(50, 0.1)").graph._edges_list())


def _directed(s):
    assert s.run("makeErdosRenyiRandom(30, 0.12, directed=true, seed=3)\naddNodeField('grp', VARCHAR, 'a')\n"
                 "for v in g.nodes[:15]: v.grp = 'b'")


@pytest.mark.parametrize("igraph", [True, False])
def test_cug_counts_and_models(monkeypatch, igraph):
    from guess import igr
    if not igraph:
        monkeypatch.setattr(igr, "module", lambda: None)
    s = _s()
    _directed(s)
    mut = val(s, "dyadCensus()['mutual']")
    t = val(s, "cugTest('mutual', models=['gnp', 'man', 'density'], samples=300, seed=1)")
    rows = {r["model"]: r for r in t.value}
    assert rows["man"]["observed"] == mut and set(t.draws["man"]) == {mut}       # U|MAN keeps the dyad census
    m, n = len(s.graph._edges), 30
    p = m / (n * (n - 1))
    assert abs(rows["gnp"]["nullMean"] - p * p * n * (n - 1) / 2) < 0.6          # E[mutual] under G(n, p)
    assert len(t.draws["gnp"]) == 300
    import networkx as nx
    G = nx.DiGraph([(e._n1._name, e._n2._name) for e in s.graph._edges_list()])
    G.add_nodes_from(v._name for v in s.graph._nodes_list())
    assert val(s, "cugTest('030T', models='man', samples=20)").value[0]["observed"] == nx.triadic_census(G)["030T"]
    nm = val(s, "ergmStats(nodematch(grp))")["nodematch.grp"]
    r = val(s, "cugTest('nodematch(grp)', models='density', samples=300, seed=2)").value[0]
    assert r["observed"] == nm and abs(r["nullMean"] - m * (2 * 15 * 14) / (30 * 29)) < 1.0
    assert not s.run("cugTest('triadcensus')") and "one statistic" in s.rec.of("error")[-1]["text"]
    assert not s.run("cugTest('transitivty')") and "ergm term" in s.rec.of("error")[-1]["text"]


def test_cug_chart_and_centralization():
    s = _s()
    _directed(s)
    assert s.run("cugTest('mutual', models='gnp', samples=50, chart=true)")
    c = s.rec.of("chart")[-1]
    assert c["kind"] == "bar" and 0 <= c["mark"]["at"] <= 20
    # directed degree centralization as centralization(degree): in + out against 2(n-1)(n-2)
    d = np.array([v.indegree + v.outdegree for v in s.graph._nodes_list()], float)
    want = (d.max() - d).sum() / (2 * 29 * 28)
    assert val(s, "cugTest('centralization', models='density', samples=5)").value[0]["observed"] == pytest.approx(want, abs=1e-4)
    assert not s.run("makeErdosRenyiRandom(10, 0.3)\ncugTest('mutual', models='man')")


def test_histogram_mark():
    s = _s()
    assert s.run("c = plotHistogram([1, 2, 2, 3, 3, 3, 4], 4, mark=8)")
    c = s.rec.of("chart")[-1]
    assert c["mark"] == {"at": 4.0, "label": "8"} and val(s, "c.bins")[-1] == 8     # the bins stretch to the mark
    assert s.run("plotHistogram([1, 2, 3, 5], 4, mark=2)") and s.rec.of("chart")[-1]["mark"]["at"] == pytest.approx(1.0)
    assert not s.run("plotHistogram([1, 2, 3], mark='x')")


def test_geweke_matches_coda():
    from guess.ergm import _acf, _geweke, _spectrum0
    rng = np.random.default_rng(5)
    n = 400
    X = np.zeros((n, 2))
    for i in range(1, n):
        X[i, 0] = 0.7 * X[i - 1, 0] + rng.normal()
        X[i, 1] = 0.4 * X[i - 1, 1] + 0.5 * X[i, 0] + rng.normal()
    X[:, 0] += np.linspace(0, 1.5, n)
    # R: coda::geweke.diag(mcmc(X))$z, spectrum0.ar(X[, j])$spec, autocorr.diag(lags=c(5, 10, 50))
    z, chi, df, p = _geweke(X)
    assert z == pytest.approx([-1.545686936, -1.073744295], abs=1e-6)
    assert [_spectrum0(X[:, 0]), _spectrum0(X[:, 1])] == pytest.approx([19.43007807, 10.45631072], abs=1e-6)
    assert [_acf(X[:, 0], k) for k in (5, 10, 50)] == pytest.approx([0.39826173, 0.17108978, 0.04836864], abs=1e-6)
    assert df == 2 and 0 < p < 1


def test_ergm_diagnostics_tests():
    s = _s("makeSample('florentine')")
    d = val(s, "ergmDiagnostics(ergm(edges + kstar(2) + triangle, seed=1), chart=false)")
    row = d.value[0]
    assert {"lag5", "lag10", "lag50", "gewekeZ", "gewekeP", "diffZ", "diffP"} <= set(row)
    assert d.geweke["df"] == 3 and 0 <= d.geweke["p"] <= 1 and 0 <= d.meanTest["p"] <= 1
    assert d.crosscorr["edges"]["edges"] == 1 and d.crosscorr["edges"]["kstar2"] > 0.5


def _regression_data():
    rng = np.random.default_rng(11)
    n = 60
    x1 = np.round(rng.normal(size=n), 3)
    grp = rng.choice(["a", "b", "c"], n)
    eta = 0.3 + 0.6 * x1 + np.where(grp == "b", 0.5, 0) + np.where(grp == "c", -0.4, 0)
    cnt = rng.poisson(np.exp(eta))
    lat = 0.9 * x1 + np.where(grp == "b", 0.7, 0) + rng.logistic(size=n)
    lvl = np.digitize(lat, [-1, 0.3, 1.5]) + 1
    s = _s("addNodeField('x1', DOUBLE, None)\naddNodeField('grp', VARCHAR, None)\n"
           "addNodeField('cnt', INTEGER, None)\naddNodeField('lvl', INTEGER, None)")
    lines = [f"v = addNode('n{i}')\nv.x1 = {a}\nv.grp = {str(b)!r}\nv.cnt = {c}\nv.lvl = {o}"
             for i, (a, b, c, o) in enumerate(zip(x1, grp, cnt, lvl))]
    assert s.run("\n".join(lines))
    return s


def test_poisson_and_ordinal_regression():
    s = _regression_data()
    # R: glm(cnt ~ x1 + grp, family=poisson)
    r = val(s, "nodeRegression(cnt, [x1, grp], family='poisson', predict='mu')")
    c = r["coefficients"]
    assert [c[k]["coef"] for k in ("intercept", "x1", "grpb", "grpc")] == pytest.approx(
        [0.33626693, 0.53658334, 0.32469305, -0.35425291], abs=1e-6)
    assert [c[k]["se"] for k in ("intercept", "x1", "grpb", "grpc")] == pytest.approx(
        [0.18116800, 0.13889708, 0.24677954, 0.27176271], abs=1e-6)
    assert (r["deviance"], r["nullDeviance"], r["aic"]) == pytest.approx((51.72037, 72.43004, 172.9878), abs=1e-4)
    assert [round(v.mu, 5) for v in s.graph._nodes_list()[:3]] == pytest.approx([1.97231, 2.90380, 2.70089], abs=1e-5)
    # R: MASS::polr(factor(lvl, ordered=TRUE) ~ x1 + grp, Hess=TRUE)
    r = val(s, "nodeRegression(lvl, [x1, grp], family='ordinal', predict='pred')")
    c = r["coefficients"]
    assert [c[k]["coef"] for k in ("x1", "grpb", "grpc", "1|2", "2|3", "3|4")] == pytest.approx(
        [0.74641826, -0.48429793, 0.24847695, -1.53565478, -0.12944438, 1.52536236], abs=1e-5)
    assert [c[k]["se"] for k in ("x1", "grpb", "grpc", "1|2", "2|3", "3|4")] == pytest.approx(
        [0.28242047, 0.58423472, 0.56789337, 0.44377686, 0.38989049, 0.45260911], abs=1e-4)
    assert r["deviance"] == pytest.approx(153.9899, abs=1e-4) and r["aic"] == pytest.approx(165.9899, abs=1e-4)
    assert [v.pred for v in s.graph._nodes_list()[:6]] == [2, 3, 3, 3, 3, 1]         # R: predict(fit)
    # a text predictor enters as dummies in least squares too; a node missing y still gets a prediction
    assert s.run("addNode('extra')\nextra.x1 = 0.5\nextra.grp = 'b'")
    r = val(s, "nodeRegression(x1, [grp], permutations=10, predict='xhat')")
    assert set(r["coefficients"]) == {"intercept", "grpb", "grpc"} and val(s, "extra.xhat") is not None
    assert not s.run("nodeRegression(x1, [grp], family='probit')")


def test_joint_geweke_holds_for_a_stationary_correlated_chain():
    # 7 statistics correlated ~0.9, AR(1) 0.6, 2000 draws (an ERGM sample's shape): a stationary chain
    # should pass the joint test about 99% of the time. The old least-squares VAR overfitted the 10%
    # window and rejected nearly always (the law-firm ERGM in the statistics cookbook).
    import numpy as np
    from guess.ergm import _geweke
    k, n, low = 7, 2000, 0
    L = np.linalg.cholesky(0.9 * np.ones((k, k)) + 0.1 * np.eye(k))
    for seed in range(20):
        rng = np.random.default_rng(seed)
        e = rng.standard_normal((n, k)) @ L.T
        X = np.zeros((n, k))
        for t in range(1, n):
            X[t] = 0.6 * X[t - 1] + e[t]
        low += _geweke(X)[3] < 0.01
    assert low <= 2
