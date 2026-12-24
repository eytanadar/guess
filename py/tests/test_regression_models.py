"""nodeRegression(logistic=true) and networkRegression(model="both", errors=W2),
checked against R's glm(family=binomial) and sna::lnam(W1, W2) on the same data
(reference numbers computed once in R and copied here)."""
import numpy as np
import pytest

from tests.test_twomode import _s, val


def _data(n=60, seed=7):
    """y (0/1 and continuous), x1, x2, and two random tie sets on n nodes."""
    rng = np.random.default_rng(seed)
    x1, x2 = rng.normal(size=n), rng.integers(0, 2, n)
    yb = (rng.random(n) < 1 / (1 + np.exp(-(-0.3 + 1.2 * x1 - 0.8 * x2)))).astype(int)
    A1 = rng.random((n, n)) < 4 / n
    A2 = rng.random((n, n)) < 3 / n
    np.fill_diagonal(A1, False)
    np.fill_diagonal(A2, False)
    W = A1 / np.maximum(A1.sum(1, keepdims=True), 1)
    yc = np.linalg.solve(np.eye(n) - 0.4 * W, 1 + 2 * x1 - x2 + rng.normal(size=n))
    return x1, x2, yb, yc, A1, A2


def _session():
    x1, x2, yb, yc, A1, A2 = _data()
    n = len(x1)
    s = _s("newGraph('ties2')")
    lines = [f"addNode('n{i}')" for i in range(n)]
    lines += [f"addDirectedEdge(n{i}, n{j})" for i, j in zip(*np.nonzero(A2))]
    assert s.run("\n".join(lines))
    assert s.run("newGraph('main')\naddNodeField('x1', DOUBLE, None); addNodeField('x2', INTEGER, None)\n"
                 "addNodeField('yb', INTEGER, None); addNodeField('yc', DOUBLE, None)")
    lines = [f"v = addNode('n{i}'); v.x1 = {float(x1[i])!r}; v.x2 = {int(x2[i])}; v.yb = {int(yb[i])}; "
             f"v.yc = {float(yc[i])!r}" for i in range(n)]
    lines += [f"addDirectedEdge(n{i}, n{j})" for i, j in zip(*np.nonzero(A1))]
    assert s.run("\n".join(lines))
    return s


def test_logistic_matches_glm():
    s = _session()
    out = val(s, "nodeRegression(yb, [x1, x2], logistic=true)")
    c = out["coefficients"]
    for name, coef, se in (("intercept", 0.0076, 0.4682), ("x1", 2.0830, 0.6034), ("x2", -2.3853, 0.8668)):
        assert c[name]["coef"] == pytest.approx(coef, abs=1e-3)
        assert c[name]["se"] == pytest.approx(se, abs=1e-3)
    assert c["x1"]["oddsRatio"] == pytest.approx(np.exp(c["x1"]["coef"]), abs=1e-3)
    assert c["x1"]["p"] < 0.01 and "permutations" not in out and "note" not in out
    assert out["logLik"] == pytest.approx(-21.9462, abs=1e-3)
    assert out["aic"] == pytest.approx(49.8924, abs=1e-3)
    assert out["r2"] == pytest.approx(0.3864, abs=1e-3)


def test_logistic_outcome_checks():
    s = _session()
    assert not s.run("nodeRegression(yc, [x1], logistic=true)")      # not 0/1
    assert s.run("addNodeField('yt', BOOLEAN, False)\nfor v in g.nodes: v.yt = v.yb == 1")
    assert val(s, "nodeRegression(yt, [x1, x2], logistic=true)")["logLik"] == pytest.approx(-21.9462, abs=1e-3)
    # x1 splits the 0s from the 1s exactly: no finite estimate
    assert s.run("addNodeField('sep', INTEGER, 0)\nfor v in g.nodes: v.sep = 1 if v.x1 > 0 else 0")
    out = val(s, "nodeRegression(sep, [x1, x2], logistic=true)")
    assert "separation" in out["note"] and out["coefficients"]["x1"]["se"] is None


def test_both_with_second_relation_matches_lnam():
    s = _session()
    out = val(s, "networkRegression(yc, [x1, x2], model='both', errors='ties2')")
    c = out["coefficients"]
    for name, coef, se in (("intercept", 0.5138, 0.1677), ("x1", 1.8486, 0.1234), ("x2", -0.8698, 0.2146)):
        assert c[name]["coef"] == pytest.approx(coef, abs=1e-3)
        assert c[name]["se"] == pytest.approx(se, abs=1e-3)
    assert (out["rho"]["coef"], out["rho"]["se"]) == pytest.approx((0.1227, 0.1080), abs=1e-3)
    assert (out["lambda"]["coef"], out["lambda"]["se"]) == pytest.approx((0.0647, 0.1930), abs=1e-3)
    assert out["sigma2"] == pytest.approx(0.6542, abs=1e-3)
    assert out["logLik"] == pytest.approx(-72.4234, abs=1e-3)


def test_errors_as_matrix_or_edge_field():
    s = _session()
    ref = val(s, "networkRegression(yc, [x1, x2], model='error', errors='ties2')")

    class M:   # the shape of communication(...) / readMatrix(...)
        label = "ties2"
    _x1, _x2, _yb, _yc, _A1, A2 = _data()
    M.nodes = s.graph._nodes_list()
    M.values = A2.astype(float)
    s.ns["m2"] = M
    out = val(s, "networkRegression(yc, [x1, x2], model='error', errors=m2)")
    assert out["lambda"]["coef"] == pytest.approx(ref["lambda"]["coef"], abs=1e-4)
    assert s.run("addEdgeField('w', DOUBLE, 1.0)")
    same = val(s, "networkRegression(yc, [x1, x2], model='both', errors=w)")
    assert same["logLik"] == pytest.approx(val(s, "networkRegression(yc, [x1, x2], model='both')")["logLik"], abs=1e-6)


def test_errors_needs_an_error_term():
    s = _session()
    assert not s.run("networkRegression(yc, [x1], model='lag', errors='ties2')")
    assert not s.run("networkRegression(yc, [x1], model='both', errors='nosuchthing')")


if __name__ == "__main__":
    pytest.main([__file__])
