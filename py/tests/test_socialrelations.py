"""socialRelations: estimator unbiasedness by simulation, exact decomposition,
and the command's fields, weights, edge subsets and covariates."""
import numpy as np
import pytest

from guess import socialrelations
from guess.socialrelations import srm
from tests.test_twomode import _edges, _s, val

KEYS = ("sender", "receiver", "relationship", "sender_receiver", "dyadic")


def simulate(rng, n, mu=3.0):
    ab = rng.multivariate_normal([0, 0], [[2, .6], [.6, 1]], n)
    g = rng.multivariate_normal([0, 0], [[1.5, .9], [.9, 1.5]], (n, n))
    G = np.triu(g[..., 0], 1) + np.triu(g[..., 1], 1).T
    return mu + ab[:, :1] + ab[:, 1] + G


def test_estimators_recover_known_components():
    rng = np.random.default_rng(1)
    est = np.mean([[srm(simulate(rng, 10))[4][k] for k in KEYS] for _ in range(1500)], 0)
    assert est == pytest.approx([2, 1, 1.5, .6, .9], abs=0.08)


def test_effects_decompose_exactly():
    rng = np.random.default_rng(2)
    Y = simulate(rng, 8)
    mu, a, b, G, _ = srm(Y)
    off = ~np.eye(8, dtype=bool)
    assert (mu + a[:, None] + b[None] + G)[off] == pytest.approx(Y[off])
    assert a.sum() == pytest.approx(0, abs=1e-9) and b.sum() == pytest.approx(0, abs=1e-9)
    assert G.sum(0) == pytest.approx(0, abs=1e-9) and G.sum(1) == pytest.approx(0, abs=1e-9)


def test_pure_sender_network():
    # y_ij = 1 + s_i: all variation is sender; no receiver or relationship part
    s = np.array([0., 1, 2, 3, 4])
    mu, a, b, G, v = srm(1 + np.repeat(s[:, None], 5, 1))
    assert a == pytest.approx(s - 2) and b == pytest.approx(0, abs=1e-12)
    assert v["sender"] == pytest.approx(2.5) and v["relationship"] == pytest.approx(0, abs=1e-12)


def _graph(Y, field="w"):
    s = _s()
    socialrelations.install(s)
    n = len(Y)
    for i in range(n):
        s.run(f"addNode('n{i}')")
    s.run(f"addEdgeField({field!r}, DOUBLE, 0.0)")
    for i in range(n):
        for j in range(n):
            if i != j and Y[i, j]:
                s.run(f"e = addDirectedEdge(n{i}, n{j}); e.{field} = {float(Y[i, j])!r}")
    return s


def test_command_weighted_fields_and_subset():
    rng = np.random.default_rng(3)
    Y = np.round(simulate(rng, 9), 3)
    s = _graph(Y)
    r = val(s, "socialRelations(weight=w)")
    mu, a, b, _, v = srm(Y)
    assert r["mean"] == pytest.approx(mu)
    assert r["variance"]["sender"] == pytest.approx(v["sender"])
    assert val(s, "n4.srm_sender") == pytest.approx(a[4])
    assert val(s, "n4.srm_receiver") == pytest.approx(b[4])
    # unweighted: every edge is 1, absent edges 0
    B = (Y != 0).astype(float)
    assert val(s, "socialRelations()")["variance"]["relationship"] == pytest.approx(srm(B)[4]["relationship"])
    # edges=: only edges out of n0 count
    sub = val(s, "socialRelations(weight=w, edges=n0.getOutEdges())")
    Z = np.zeros_like(Y)
    Z[0] = Y[0]
    Z[0, 0] = 0
    assert sub["sender"][s.graph._nodes["n0"]] == pytest.approx(srm(Z)[1][0])


def test_covariates_remove_sender_term():
    rng = np.random.default_rng(4)
    n = 30
    age = rng.normal(0, 1, n)
    Y = simulate(rng, n) + 5 * age[:, None]
    s = _graph(np.where(np.eye(n, dtype=bool), 0, Y))
    s.run("addNodeField('age', DOUBLE, 0.0)")
    for i in range(n):
        s.run(f"n{i}.age = {float(age[i])!r}")
    plain = val(s, "socialRelations(weight=w)")
    r = val(s, "socialRelations(weight=w, covariates=[age])")
    assert r["coef"]["sender.age"] == pytest.approx(5, abs=0.6)
    assert r["variance"]["sender"] < plain["variance"]["sender"] / 5


def test_unweighted_parallel_edges_count_once():
    s = _s()
    socialrelations.install(s)
    _edges(s, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a"), ("a", "c")], True)
    before = val(s, "socialRelations()")["mean"]
    s.run("addDirectedEdge(a, b); addEdge(b, d); addDirectedEdge(d, b)")
    B = np.zeros((4, 4))
    for i, j in [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3), (3, 1)]:
        B[i, j] = 1
    assert before == pytest.approx(5 / 12)
    assert val(s, "socialRelations()")["mean"] == pytest.approx(srm(B)[0])
