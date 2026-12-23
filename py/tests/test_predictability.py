import numpy as np
import pytest

from tests.test_egostats import _s
from tests.test_twomode import val
from tests.test_varnets import _write


def test_ggm_r2_matches_the_precision_matrix(tmp_path):
    p = 5
    K = np.eye(p) + np.diag([-0.45] * (p - 1), 1) + np.diag([-0.45] * (p - 1), -1)
    K[0, 4] = K[4, 0] = 0.2
    C = np.linalg.inv(K)
    X = np.random.default_rng(3).multivariate_normal(np.zeros(p), C, 20000)
    f = _write(tmp_path / "g.csv", [f"q{i}" for i in range(p)], [[round(x, 4) for x in r] for r in X])
    s = _s()
    assert s.run(f"makeFromPartialCorrelations({f!r}, method='pcor')")
    rows = val(s, "nodePredictability()")
    want = 1 - 1 / (np.diag(K) * np.diag(C))            # R^2_j = 1 - 1 / (Theta_jj sigma^2_j)
    got = {r[0]._name: r[2] for r in rows}
    assert all(r[1] == "R2" for r in rows)
    for j in range(p):
        assert got[f"q{j}"] == pytest.approx(want[j], abs=0.02)
        assert s.graph._nodes_list()[j].predictability == pytest.approx(got[s.graph._nodes_list()[j]._name], abs=1e-4)


def test_ising_accuracy_beats_the_marginal(tmp_path):
    rng = np.random.default_rng(0)
    p, n = 5, 3000
    W = np.zeros((p, p))
    for i in range(p - 1):
        W[i, i + 1] = W[i + 1, i] = 1.6
    b = np.full(p, -1.2)
    x = rng.integers(0, 2, p).astype(float)
    X = []
    for t in range(n * 5):                              # Gibbs sampler, keep every 5th sweep
        for j in range(p):
            x[j] = float(rng.random() < 1 / (1 + np.exp(-(b[j] + W[j] @ x))))
        if t % 5 == 0:
            X.append(x.astype(int).tolist())
    f = _write(tmp_path / "i.csv", [f"s{i}" for i in range(p)], X)
    s = _s()
    assert s.run(f"makeFromPartialCorrelations({f!r}, method='ising')")
    rows = val(s, "nodePredictability()")
    assert all(r[1] == "nCC" for r in rows)
    for _, _, ncc, acc, marg in rows:
        assert acc >= marg and 0 <= ncc <= 1
    assert max(r[2] for r in rows) > 0.1
