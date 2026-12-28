"""latentSpace: Hoff, Raftery & Handcock's latent space model by maximum likelihood."""
import numpy as np

from guess.latentspace import auc, fit
from tests.test_twomode import _s, val


def _sim(n, alpha, sd, seed, beta=None, directed=False):
    r = np.random.default_rng(seed)
    Z = r.normal(0, sd, (n, 2))
    D = np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1))
    X = np.zeros((0, n, n))
    eta = alpha - D
    if beta is not None:
        grp = r.integers(0, 2, n)
        X = (grp[:, None] == grp[None]).astype(float)[None]
        eta = eta + beta * X[0]
    Y = (r.random((n, n)) < 1 / (1 + np.exp(-eta))).astype(float)
    if not directed:
        Y = np.triu(Y, 1)
        Y = Y + Y.T
    np.fill_diagonal(Y, 0)
    return Y, X, D


def _dcorr(D, Z):
    Dh = np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1))
    iu = np.triu_indices(len(Z), 1)
    return np.corrcoef(D[iu], Dh[iu])[0, 1]


def test_recovers_positions_and_alpha():
    for directed in (False, True):
        Y, X, D = _sim(60, 4.0, 3.0, seed=1, directed=directed)
        a, b, Z, P, ll = fit(Y, X, 2, directed, np.random.default_rng(0))
        assert _dcorr(D, Z) > 0.9
        assert abs(a - 4.0) < 0.7
        assert np.allclose(Z.mean(0), 0, atol=1e-9)


def test_recovers_covariate():
    Y, X, D = _sim(60, 3.0, 2.5, seed=3, beta=1.5)
    a, b, Z, P, ll = fit(Y, X, 2, False, np.random.default_rng(0))
    assert abs(b[0] - 1.5) < 0.5


def test_auc():
    assert auc(np.array([0.1, 0.2, 0.8, 0.9]), np.array([0, 0, 1, 1])) == 1.0
    assert auc(np.array([0.5, 0.5]), np.array([0, 1])) == 0.5


def test_command():
    s = _s()
    # two cliques of 5 joined by one tie; a text and a number field
    s.run("addNodeField('team', VARCHAR, None); addNodeField('age', INTEGER, 0)")
    for i in range(10):
        s.run(f"n = addNode('p{i}'); n.team = {'ab'[i // 5]!r}; n.age = {20 + i}")
    for i in range(10):
        for j in range(i + 1, 10):
            if i // 5 == j // 5:
                s.run(f"addEdge(p{i}, p{j})")
    s.run("addEdge(p0, p5)")
    r = val(s, "latentSpace(groups=2)")
    assert set(r["coef"]) == {"alpha"} and r["auc"] > 0.9
    assert val(s, "p3.latent0") is not None and val(s, "p3.latent1") is not None
    grp = val(s, "[n.latent_group for n in g.nodes]")
    assert len(set(grp[:5])) == 1 and len(set(grp[5:])) == 1 and grp[0] != grp[5]
    assert val(s, "len(set((n.x, n.y) for n in g.nodes))") == 10   # moved into place
    a, b, p = r["top"][0]
    assert a.team != b.team and 0 <= p < 1                          # only cross-team ties are absent
    r = val(s, "latentSpace(dims=1, covariates=[team, 'age'], layout=false)")
    assert set(r["coef"]) == {"alpha", "same.team", "absdiff.age"} and r["coef"]["same.team"] > 0


def test_eigenmodel_finds_negative_dimension():
    # a bipartite-like network: ties mostly between the two halves, which a distance model can't
    # express; the eigenmodel's one dimension comes out negative
    from guess.latentspace import fit_eigen
    r = np.random.default_rng(4)
    n = 40
    side = np.repeat([1.0, -1.0], n // 2)
    eta = -1.5 - 1.5 * np.outer(side, side)
    Y = np.triu((r.random((n, n)) < 1 / (1 + np.exp(-eta))).astype(float), 1)
    Y = Y + Y.T
    a, b, U, L, P, ll = fit_eigen(Y, np.zeros((0, n, n)), 1, 1 - np.eye(n), np.random.default_rng(0))
    iu = np.triu_indices(n, 1)
    assert L[0] < 0 and auc(P[iu], Y[iu]) > auc(eta[iu], Y[iu]) - 0.01       # as good as the truth
    assert abs(np.corrcoef(U[:, 0], side)[0, 1]) > 0.95 and np.allclose(U.T @ U, 1)


def test_eigen_command_and_missing_dyads():
    s = _s("makeSample('karate')")
    r = val(s, "latentSpace(model='eigen', layout=false)")
    assert len(r["eigenvalues"]) == 2 and r["auc"] > 0.9 and r["missing"] == []
    held = [("n0", "n1"), ("n5", "n20"), ("n32", "n33")]           # two ties, one non-tie
    for model in ("eigen", "distance"):
        r2 = val(s, f"latentSpace(model={model!r}, missing={held!r}, layout=false)")
        got = [(a.name, b.name) for a, b, _p in r2["missing"]]
        assert got == held and all(0 < p < 1 for *_x, p in r2["missing"])
        assert not any({a.name, b.name} in [set(h) for h in held] for a, b, _p in r2["top"])
    assert r2["loglik"] > r["loglik"] - 400                         # a fit over fewer dyads, still sane
    assert not s.run("latentSpace(model='eigen', missing=[('n0', 'nobody')])")
    assert not s.run("latentSpace(model='spline')")
    d = _s("addNode('a'); addNode('b'); addNode('c'); addDirectedEdge(a, b); addDirectedEdge(b, c)")
    assert not d.run("latentSpace(model='eigen')")


def test_cross_validated_auc():
    s = _s("makeSample('karate')")
    r = val(s, "latentSpace(model='eigen', folds=5, seed=1, layout=false)")
    cv = r["cv"]
    assert cv["folds"] == 5 and len(cv["heldout"]) == 34 * 33 // 2           # every dyad held out once
    assert len({frozenset((a, b)) for a, b, _t, _p in cv["heldout"]}) == 561
    assert sum(t for *_x, t, _p in cv["heldout"]) == 78                       # karate's ties
    assert 0.6 < cv["auc"] < r["auc"]                                         # worse than in-sample, better than chance
    assert val(s, "latentSpace(model='eigen', folds=5, seed=1, layout=false)")["cv"]["auc"] == cv["auc"]
    assert val(s, "latentSpace(model='eigen', seed=1, layout=false)")["coef"] == r["coef"]   # folds leave the fit alone
    assert not s.run("latentSpace(folds=1)")
