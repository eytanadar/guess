"""Kronecker graphs and MAG models (snapmodels): generation and fitting."""
import numpy as np

from guess import snapmodels as sm
from tests.test_small_batch import _s, ev

TRUE = np.array([[0.9, 0.5], [0.5, 0.1]])


def _session():
    s = _s()
    sm.install(s)
    return s


def _edges(s):
    return sorted((e._n1._name, e._n2._name) for e in s.graph._edges_list())


def test_kron_sample_places_sum_to_the_k_edges():
    N, src, dst = sm.kron_sample(TRUE, 8, True, np.random.default_rng(0))
    assert N == 256 and len(src) == round(2.0 ** 8) and len(set(zip(src, dst))) == len(src)
    assert not (src == dst).any()
    N, src, dst = sm.kron_sample(TRUE, 8, False, np.random.default_rng(0))
    assert len(src) == 128 and (src < dst).all()
    # high-probability cell 0 gets the most edges: node 0 is the hub
    N, src, dst = sm.kron_sample(TRUE, 10, True, np.random.default_rng(1))
    deg = np.bincount(np.concatenate([src, dst]), minlength=N)
    assert deg.argmax() == 0


def test_kronfit_recovers_a_known_initiator():
    N, src, dst = sm.kron_sample(TRUE, 10, True, np.random.default_rng(3))
    theta, k, ll, hist = sm.kron_fit(N, src, dst, True, 2, 50, 20, None, 0)
    assert k == 10
    err = min(np.abs(theta - TRUE).max(), np.abs(theta.T - TRUE).max())
    assert err < 0.06, theta
    assert hist[-1] > hist[0]
    N, src, dst = sm.kron_sample(TRUE, 12, False, np.random.default_rng(0))
    theta = sm.kron_fit(N, src, dst, False, 2, 50, 20, None, 0)[0]
    assert np.allclose(theta, theta.T) and np.abs(theta - TRUE).max() < 0.05, theta


def test_kronfit_and_makekronecker_commands():
    s = _session()
    fit = ev(s, "kronFit(iterations=20)")
    assert isinstance(fit, sm.KroneckerFit) and fit.k == 9 and not fit.directed
    assert len(fit.initiator) == 2 and fit.theta[0, 0] >= fit.theta[1, 1]
    text = repr(fit)
    assert "initiator" in text and "clustering" in text and "log-likelihood" in text
    s.ns["kf"] = fit
    assert s.run("makeKronecker(kf, seed=2)"), s.rec.of("error")
    a = _edges(s)
    assert len(s.graph.nodes) == 512 and all(not e._directed for e in s.graph._edges_list())
    assert s.run("makeKronecker(kf, seed=2)") and _edges(s) == a          # deterministic
    assert s.run("makeKronecker(kf, seed=3)") and _edges(s) != a
    assert s.run("makeKronecker(kf, isolates=false)")
    assert all(x.degree > 0 for x in s.graph.nodes)
    assert s.run("makeKronecker([[0.9, 0.5], [0.5, 0.1]], 6)")
    assert len(s.graph.nodes) == 64 and len(s.graph._edges_list()) == 64
    assert all(e._directed for e in s.graph._edges_list())
    assert s.run("undo()") and len(s.graph.nodes) != 64
    for bad, msg in (("makeKronecker([[0.9, 0.5]], 3)", "square"),
                     ("makeKronecker([[0.9, 0.5], [0.5, 0.1]])", "levels"),
                     ("makeKronecker([[1, 1], [1, 1]], 6)", "too dense"),
                     ("makeKronecker([[0.9, 1.5], [0.5, 0.1]], 3)", "between 0 and 1")):
        assert not s.run(bad), bad
        assert msg in s.rec.of("error")[-1]["summary"]


MU = [0.4, 0.3, 0.5]
THETAS = [[[0.6, 0.2], [0.2, 0.05]], [[0.7, 0.1], [0.1, 0.7]], [[0.5, 0.3], [0.3, 0.2]]]


def test_mag_sample_is_exact():
    T = np.array(THETAS[:2])
    rng = np.random.default_rng(1)
    A = (rng.random((40, 2)) < MU[:2]).astype(int)
    P = np.ones((40, 40))
    for l in range(2):
        P *= T[l][A[:, l][:, None], A[:, l][None, :]]
    np.fill_diagonal(P, 0)
    C = np.zeros((40, 40))
    for r in range(800):
        _, s, d = sm.mag_sample(40, MU[:2], T, True, np.random.default_rng(r), attrs=A)
        C[s, d] += 1
    assert np.abs(C / 800 - P).mean() < 0.01
    # a nearly complete group is listed rather than drawn by rejection
    a, s, d = sm.mag_sample(200, [0.5], [[[1, 1], [1, 0.5]]], False, np.random.default_rng(0))
    k = a.sum()
    assert abs(len(s) - (200 * 199 / 2 - k * (k - 1) / 4)) < 200 and len(set(zip(s, d))) == len(s)


def test_magfit_improves_and_reproduces_the_graph():
    n = 500
    attrs, src, dst = sm.mag_sample(n, MU, THETAS, False, np.random.default_rng(2))
    mu, T, phi, ll, hist = sm.mag_fit(n, src, dst, False, 3, 20, 3, 0)
    assert hist[-1] > hist[0] + 0.1 * abs(hist[0])
    assert all(b >= a - 0.01 * abs(a) for a, b in zip(hist, hist[1:]))   # (nearly) monotone
    # the homophily attribute (theta diagonal 0.7) is found: one fitted attribute tracks it
    corr = np.corrcoef(np.hstack([phi, attrs]).T)[:3, 3:]
    assert np.abs(corr[:, 1]).max() > 0.9
    counts = [len(sm.mag_sample(n, mu, T, False, np.random.default_rng(r))[1]) for r in range(5)]
    assert abs(np.mean(counts) - len(src)) < 0.15 * len(src)
    deg = np.bincount(np.concatenate([src, dst]), minlength=n)
    _, s2, d2 = sm.mag_sample(n, mu, T, False, np.random.default_rng(0))
    deg2 = np.bincount(np.concatenate([s2, d2]), minlength=n)
    assert 0.6 < deg2.std() / deg.std() < 1.5


def test_magfit_and_makemag_commands():
    s = _session()
    fit = ev(s, "magFit(attributes=3, iterations=10)")
    assert isinstance(fit, sm.MAGFit) and len(fit.mu) == 3 and np.array(fit.thetas).shape == (3, 2, 2)
    assert "mu" in repr(fit) and "edges" in repr(fit)
    s.ns["mf"] = fit
    assert s.run("makeMAG(mf, seed=4)"), s.rec.of("error")
    a = _edges(s)
    assert len(s.graph.nodes) == 402 and {"mag0", "mag1", "mag2"} <= set(s.graph.node_schema)
    assert s.run("makeMAG(mf, seed=4)") and _edges(s) == a
    assert s.run("makeMAG(mf, 100)") and len(s.graph.nodes) == 100
    assert s.run(f"makeMAG(300, {MU}, {THETAS}, seed=1)"), s.rec.of("error")
    assert len(s.graph.nodes) == 300 and ev(s, "nd0.mag1") in (0, 1)
    assert not s.run("makeMAG(10, [0.5], [[0.5, 0.5]])")
    assert "2x2" in s.rec.of("error")[-1]["summary"]
    assert not s.run("magFit(attributes=0)")


def test_unique_pairs_int32_indices_past_46k_nodes():
    # Pyodide's intp is int32, so src * n + dst wrapped once n > ~46,340
    n = 100_000
    src = np.array([99_999, 5, 70_000, 99_999], np.int32)
    dst = np.array([99_998, 99_999, 99_999, 99_998], np.int32)
    a, b = sm._unique_pairs(n, src, dst, directed=True)
    assert list(zip(a.tolist(), b.tolist())) == [(5, 99_999), (70_000, 99_999), (99_999, 99_998)]
