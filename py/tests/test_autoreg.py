"""networkRegression: network autocorrelation (lag / error) models by maximum likelihood."""
import numpy as np
import pytest

from tests.test_twomode import _s, val


def _sim(rho=0.0, lam=0.0, n=300, seed=1):
    """A random graph whose y follows the model with the given rho / lambda."""
    rng = np.random.default_rng(seed)
    A = np.triu(rng.random((n, n)) < 6 / n, 1)
    A = A | A.T
    W = A / np.maximum(A.sum(1, keepdims=True), 1)
    x = rng.normal(size=n)
    I = np.eye(n)
    u = np.linalg.solve(I - lam * W, rng.normal(size=n))
    y = np.linalg.solve(I - rho * W, 1 + 2 * x + u)
    s = _s("addNodeField('x', DOUBLE, None); addNodeField('y', DOUBLE, None)")
    lines = [f"v = addNode('n{i}'); v.x = {float(x[i])!r}; v.y = {float(y[i])!r}" for i in range(n)]
    lines += [f"addEdge(n{i}, n{j})" for i, j in zip(*np.nonzero(np.triu(A)))]
    assert s.run("\n".join(lines))
    return s, x, y


def test_lag_recovers_rho():
    s, _, _ = _sim(rho=0.5)
    out = val(s, "networkRegression(y, [x])")
    assert abs(out["rho"]["coef"] - 0.5) < 0.1
    assert abs(out["coefficients"]["x"]["coef"] - 2) < 0.15
    assert out["rho"]["p"] < 0.001 and out["lrP"] < 0.001 and 0 < out["rho"]["se"] < 0.1


def test_error_recovers_lambda():
    s, _, _ = _sim(lam=0.6, seed=2)
    out = val(s, "networkRegression(y, [x], model='error')")
    assert abs(out["lambda"]["coef"] - 0.6) < 0.15
    assert abs(out["coefficients"]["x"]["coef"] - 2) < 0.15


def test_no_influence_matches_ols():
    s, x, y = _sim(rho=0.0, seed=3)
    out = val(s, "networkRegression(y, [x])")
    b = np.linalg.lstsq(np.column_stack([np.ones_like(x), x]), y, rcond=None)[0]
    assert abs(out["rho"]["coef"]) < 0.15 and out["rho"]["p"] > 0.01
    assert abs(out["coefficients"]["x"]["coef"] - b[1]) < 0.05
    both = val(s, "networkRegression(y, [x], model='both')")
    assert "rho" in both and "lambda" in both and both["logLik"] >= out["logLik"] - 1e-6


def test_bad_input():
    s, _, _ = _sim(n=20)
    assert not s.run("networkRegression(y, [x], model='spatial')")
    assert not s.run("networkRegression(y, [y])")


def _karate():
    s = _s("makeSample('karate')\naddNodeField('officer', INTEGER, 0)\naddNodeField('hub', INTEGER, 0)\n"
           "for v in g.nodes:\n    v.officer = int(v.club == 'Officer')\n    v.hub = int(v.degree > 3)")
    return s


# R (ngspatial 1.2-2), karate exported from makeSample('karate') (nodes n0..n33, edges as listed):
#   A <- as_adjacency_matrix(g, sparse=FALSE); y <- as.numeric(club == "Officer")
#   autologistic(y ~ 1, A=A, control=list(confint="none"))$coefficients     # 0.240462724 4.114517083
#   h <- as.numeric(degree > 3); x <- as.numeric(club == "Officer")
#   m <- autologistic(h ~ x, A=A, control=list(confint="none"))             # -7.6295285 -0.8366488 2.9616973
#   mean((m$fitted.values > 0.5) != h)                                       # 0.1176471
#   coef(glm(h ~ x + I(A %*% h), family=binomial))                           # -7.593858 -0.8302998 2.9451771
def test_autologistic_matches_ngspatial():
    s = _karate()
    r = val(s, "autologistic(officer)")
    assert np.allclose([r["coefficients"]["intercept"], r["coefficients"]["eta"]], [0.240462724, 4.114517083], atol=1e-4)
    r = val(s, "autologistic(hub, [officer])")
    c = r["coefficients"]
    assert np.allclose([c["intercept"], c["officer"], c["eta"]], [-7.6295285, -0.8366488, 2.9616973], atol=1e-3)
    assert abs(r["error"] - 0.1176471) < 1e-6 and val(s, "g.nodes[0].autologistic_p") > 0.99
    c = val(s, "autologistic(hub, [officer], centered=false)")["coefficients"]
    assert np.allclose([c["intercept"], c["officer"], c["eta"]], [-7.593858, -0.8302998, 2.9451771], atol=1e-3)


def test_simulate_autologistic_exact():
    # a 6-node path plus a chord: the exact chance of each node being 1, by enumerating all 64 states
    import itertools
    s = _s("for i in range(6):\n    addNode(f'v{i}')\n"
           "for a, b in [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 3)]:\n    addEdge(f'v{a}', f'v{b}')\n"
           "addNodeField('y', INTEGER, 0)\nfor i, v in enumerate(g.nodes):\n    v.y = [1, 1, 0, 1, 0, 0][i]")
    fit = val(s, "autologistic(y)")
    fit["coefficients"] = {"intercept": -0.3, "eta": 0.8}
    A = np.zeros((6, 6))
    for a, b in [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 3)]:
        A[a, b] = A[b, a] = 1
    mu = 1 / (1 + np.exp(0.3))
    Z = np.array(list(itertools.product([0, 1], repeat=6)), float)
    w = np.exp(Z.sum(1) * -0.3 - 0.8 * Z @ (A @ np.full(6, mu)) + 0.4 * np.einsum("si,ij,sj->s", Z, A, Z))
    exact = (w / w.sum()) @ Z
    s.ns["_fit"] = fit
    for sweeps in ("None", "50"):
        sims = val(s, f"simulateAutologistic(_fit, runs=4000, sweeps={sweeps}, seed=1)")
        freq = np.array([np.mean([d[v] for d in sims]) for v in s.graph._nodes_list()])
        assert np.abs(freq - exact).max() < 0.03, (sweeps, freq, exact)


if __name__ == "__main__":
    pytest.main([__file__])
