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


if __name__ == "__main__":
    pytest.main([__file__])
