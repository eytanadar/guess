import csv

import numpy as np
import pytest

from guess import varnets
from tests.test_egostats import _s
from tests.test_twomode import val


def _chain_data(n=2000, p=6, seed=1):
    """Gaussian data whose precision matrix is a chain: only neighbours are partially correlated."""
    K = np.eye(p) + np.diag([-0.4] * (p - 1), 1) + np.diag([-0.4] * (p - 1), -1)
    return np.random.default_rng(seed).multivariate_normal(np.zeros(p), np.linalg.inv(K), n)


def test_glasso_meets_its_optimality_conditions():
    S = np.corrcoef(_chain_data(300), rowvar=False)
    lam = 0.1
    K, _ = varnets.glasso(S, lam)
    G = np.linalg.inv(K) - S
    off = ~np.eye(len(S), dtype=bool)
    nz, z = (K != 0) & off, (K == 0) & off
    assert np.abs(G[nz] - lam * np.sign(K[nz])).max() < 1e-3
    assert z.any() and np.abs(G[z]).max() <= lam + 1e-3
    assert np.abs(np.diag(G)).max() < 1e-3          # the diagonal is not penalized


def test_ebic_glasso_recovers_a_chain():
    X = _chain_data()
    P, _ = varnets.ebic_glasso(np.corrcoef(X, rowvar=False), len(X))
    p = len(P)
    chain = {(i, i + 1) for i in range(p - 1)}
    found = {(i, j) for i in range(p) for j in range(i + 1, p) if P[i, j] != 0}
    assert chain <= found and all(P[i, j] > 0.3 for i, j in chain)
    assert all(abs(P[i, j]) < 0.05 for i, j in found - chain)       # the lasso lets in only tiny extras


def _write(path, header, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return str(path)


def test_partial_correlation_network_and_stability(tmp_path):
    X = _chain_data(400)
    f = _write(tmp_path / "items.csv", ["id"] + [f"q{i}" for i in range(6)],
               [[k] + [round(x, 3) for x in row] for k, row in enumerate(X)])
    s = _s()
    assert s.run(f"makeFromPartialCorrelations({f!r})")
    gr = s.graph
    assert sorted(n._name for n in gr._nodes_list()) == [f"q{i}" for i in range(6)]
    e = gr.getEdge("q2", "q3") if hasattr(gr, "getEdge") else next(
        x for x in gr._edges_list() if {x._n1._name, x._n2._name} == {"q2", "q3"})
    assert e.pcor > 0.2 and e.weight == pytest.approx(abs(e.pcor))
    cs = val(s, "networkStability(boots=40)")
    assert set(cs) == {"strength", "expected influence"} and all(0 <= v <= 0.75 for v in cs.values())
    assert e.low <= e.pcor <= e.high and e.kept == 1.0
    assert not s.run(f"makeFromPartialCorrelations({f!r}, method='nope')")


def _modules_data(seed=2, samples=24, per=30, noise=30):
    """Three planted modules (each follows its own driver plus noise) and pure-noise genes."""
    rng = np.random.default_rng(seed)
    drivers = rng.normal(size=(3, samples))
    rows, truth = [], []
    for m in range(3):
        for _ in range(per):
            rows.append(drivers[m] * rng.uniform(0.8, 1.2) + rng.normal(0, 0.5, samples))
            truth.append(m)
    for _ in range(noise):
        rows.append(rng.normal(size=samples))
        truth.append(-1)
    return np.array(rows), truth, drivers


def test_coexpression_recovers_planted_modules(tmp_path):
    X, truth, drivers = _modules_data()
    f = _write(tmp_path / "expr.csv", ["gene"] + [f"s{j}" for j in range(X.shape[1])],
               [[f"g{i}"] + [round(x, 4) for x in row] for i, row in enumerate(X)])
    s = _s()
    mods = val(s, f"makeFromCoexpression({f!r})")
    assert len(mods) == 3
    got = {n._name: n.module for n in s.graph._nodes_list()}
    for m in range(3):
        labels = [got[f"g{i}"] for i, t in enumerate(truth) if t == m]
        assert labels.count(max(set(labels), key=labels.count)) >= 27     # nearly all together
    noise = [got[f"g{i}"] for i, t in enumerate(truth) if t == -1]
    assert noise.count(-1) >= 25                                           # noise stays out
    assert all(n.kME >= 0.7 for n in s.graph._nodes_list() if n.module >= 0)
    eig = val(s, "eigengenes()")
    assert len(eig) == 3 and all(len(v) == X.shape[1] for v in eig.values())
    table = val(s, f"eigengenes({{'d0': {drivers[0].tolist()}}})")
    assert max(abs(r) for r, _ in table.values()) > 0.95


def test_scale_free_fit_prefers_hubs():
    rng = np.random.default_rng(0)
    assert varnets.scale_free_fit(rng.pareto(1.5, 2000) + 1) > 0.7
    assert varnets.scale_free_fit(rng.normal(50, 1, 2000)) < 0.5


def test_normal_helpers_and_polychoric():
    assert varnets.norm_ppf(np.array([0.025, 0.5, 0.975, 0.999])) == pytest.approx([-1.96, 0, 1.96, 3.0902], abs=1e-3)
    assert varnets.norm_cdf(np.array([-1.96, 1.0])) == pytest.approx([0.025, 0.8413], abs=1e-4)
    rng = np.random.default_rng(0)
    Z = rng.multivariate_normal([0, 0], [[1, 0.6], [0.6, 1]], 20000)
    cut = [0.8, 1.6, 2.3]                                          # skewed, like symptom ratings
    x, y = (np.searchsorted(cut, Z[:, k]).astype(float) for k in (0, 1))
    assert varnets.polychoric(x, y) == pytest.approx(0.6, abs=0.03)
    assert varnets.polyserial(Z[:, 0], y) == pytest.approx(0.6, abs=0.03)
    assert np.corrcoef(x, y)[0, 1] < 0.5                           # what polychoric corrects


def test_refit_and_ggmmodselect():
    X = _chain_data()
    S = np.corrcoef(X, rowvar=False)
    p = len(S)
    sup = np.eye(p, dtype=bool) | (np.abs(np.subtract.outer(range(p), range(p))) == 1)
    K, _ = varnets.refit_ggm(S, sup)
    assert np.all(K[~sup] == 0)
    assert np.abs((np.linalg.inv(K) - S)[sup]).max() < 1e-3      # fits the data exactly where free
    P = varnets.ggm_modselect(S, len(X))
    found = {(i, j) for i in range(p) for j in range(i + 1, p) if P[i, j] != 0}
    assert found == {(i, i + 1) for i in range(p - 1)}
    Pt, _ = varnets.ebic_glasso(S, len(X), threshold=True)
    assert {(i, j) for i in range(p) for j in range(i + 1, p) if Pt[i, j] != 0} == found


def _ising_chain(n=3000, p=5, J=1.2, seed=3):
    """Gibbs samples from a chain Ising model on 0/1 variables."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 2, (n, p)).astype(float)
    for _ in range(60):
        for j in range(p):
            field = -0.6 + J * ((X[:, j - 1] if j > 0 else 0) + (X[:, j + 1] if j < p - 1 else 0))
            X[:, j] = rng.random(n) < 1 / (1 + np.exp(-field))
    return X


def test_ising_and_mixed_find_the_chain():
    X = _ising_chain()
    p = X.shape[1]
    W = varnets.nodewise_network(X, 0.25, ["binomial"] * p)
    found = {(i, j) for i in range(p) for j in range(i + 1, p) if W[i, j] != 0}
    chain = {(i, i + 1) for i in range(p - 1)}
    assert chain <= found and all(W[i, j] > 0.6 for i, j in chain)
    assert all(abs(W[i, j]) < 0.3 for i, j in found - chain)
    G = _chain_data(2000, 4)
    M = np.column_stack([X[:2000, :2], G])                         # two binary, four continuous columns
    W = varnets.nodewise_network(M, 0.25, ["binomial"] * 2 + ["gaussian"] * 4)
    assert W[0, 1] > 0 and all(W[k, k + 1] > 0.2 for k in range(2, 5)) and W[0, 3] == 0


def test_difference_test_simulator_and_bridges(tmp_path):
    X = _chain_data(400)
    f = _write(tmp_path / "items.csv", [f"q{i}" for i in range(6)], [[round(x, 3) for x in row] for row in X])
    s = _s()
    assert s.run(f"makeFromPartialCorrelations({f!r})")
    assert not s.run("differenceTest(q2, q0)")                     # needs the resamples first
    val(s, "networkStability(boots=30)")
    r = val(s, "differenceTest(q2, q0)")                           # middle of the chain vs its end
    assert r["difference"] > 0 and r["significant"]
    assert len(val(s, "differenceTest(measure='expected influence')")) == 15
    rows = val(s, "netSimulator(sizes=[50, 2000], reps=3)")
    assert rows[1]["sensitivity"] >= rows[0]["sensitivity"] and rows[1]["correlation"] > 0.9
    s.run("addNodeField('side', INT, 0)\nfor n in g.nodes: n.side = 0 if n.name in ('q0', 'q1', 'q2') else 1")
    top = val(s, "bridgeCentrality(side)")
    assert {top[0].name, top[1].name} == {"q2", "q3"}             # the chain crosses between them
    assert top[0].bridge_betweenness > 0 and s.graph._nodes["q0"].bridge_strength == 0


def test_batched_fits_equal_one_at_a_time():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(300, 6))
    X[:, 1] += X[:, 0]
    X[:, 2] += X[:, 1]
    rows = [rng.integers(0, 300, 300) for _ in range(4)] + [rng.choice(300, 150, replace=False) for _ in range(3)]
    for th, rf in ((False, False), (True, True)):
        opts = {"method": "glasso", "gamma": 0.5, "correlation": "pearson", "threshold": th, "refit": rf}
        many = varnets.fit_many(X, rows, opts)
        one = np.array([varnets.fit_network(X[r], opts, False) for r in rows])
        assert np.allclose(many, one, atol=1e-12) and ((many == 0) == (one == 0)).all()


def test_mutual_information_and_fixed_penalty_glasso(tmp_path):
    X = np.where(_ising_chain(2000, 4) > 0, 1.0, -1.0)
    x, y = X[:, 0], X[:, 1]
    # the class 21 notebook's formula: sum p(a,b) log p(a,b) / (p(a) p(b)) over the four states
    hand = sum(np.mean((x == a) & (y == b)) * np.log(np.mean((x == a) & (y == b)) / (np.mean(x == a) * np.mean(y == b)))
               for a in (-1, 1) for b in (-1, 1))
    M = varnets.mi_matrix(X)
    assert M[0, 1] == pytest.approx(hand) and M[0, 1] > M[0, 3]
    f = _write(tmp_path / "s.csv", [f"n{i}" for i in range(4)], X.astype(int).tolist())
    s = _s()
    assert s.run(f"makeFromPartialCorrelations({f!r}, method='mi')")
    assert len(s.graph._edges_list()) == 6
    # fixed penalty: sklearn GraphicalLasso(alpha=0.2).fit(standardized X) has the same zeros
    assert s.run(f"makeFromPartialCorrelations({f!r}, penalty=0.2)")
    P = varnets.to_pcor(varnets.glasso(np.corrcoef(X, rowvar=False), 0.2)[0])
    assert len(s.graph._edges_list()) == int((np.triu(P, 1) != 0).sum()) < 6
