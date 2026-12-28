"""The compiled SAND loops (guess/kernel/stats_kernel.c) against the numpy code they replace:
varnets.mb_path's lasso path and autoreg._autologistic_draw's sweeps (same uniforms, so same draws)."""
import numpy as np
import pytest

from guess import autoreg, ergmkernel, varnets

if ergmkernel.stats_backend() is None:
    pytest.skip("no C compiler for the kernel", allow_module_level=True)


def both(monkeypatch, f):
    fast = f()
    with monkeypatch.context() as m:
        m.setattr(ergmkernel, "stats_backend", lambda: None)
        return fast, f()


@pytest.mark.parametrize("seed", range(4))
def test_mb_path_matches_numpy(monkeypatch, seed):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(20, 30)) + rng.normal(size=(20, 1))
    S = np.array([np.corrcoef(X[rng.choice(20, 16, replace=False)].T) for _ in range(3)])
    lams = varnets.huge_lambdas(S[0])
    for stack in (S, S[0]):
        fast, slow = both(monkeypatch, lambda: [B for _, B in varnets.mb_path(stack, lams)])
        for a, b in zip(fast, slow):
            assert ((a != 0) == (b != 0)).all()
            assert np.abs(a - b).max() < 1e-12


@pytest.mark.parametrize("seed", range(4))
def test_autologistic_draws_match_numpy(monkeypatch, seed):
    rng = np.random.default_rng(seed)
    n = 40
    A = np.triu(rng.random((n, n)) < 0.1, 1) * rng.uniform(0.5, 1.5, (n, n))
    A = A + A.T
    X = np.column_stack([np.ones(n), rng.normal(size=n)])
    for eta, sweeps in ((0.6, None), (0.6, 30), (-0.5, None)):
        for centered in (True, False):
            fast, slow = both(monkeypatch, lambda: [
                autoreg._autologistic_draw(np.array([-0.2, 0.5]), eta, X, A, centered, r, sweeps)
                for r in [np.random.default_rng(seed)] for _ in range(5)])
            assert all((a == b).all() for a, b in zip(fast, slow))


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("dc", [True, False])
def test_sbm_clusters_as_good_as_numpy(monkeypatch, seed, dc):
    from tests.test_twomode import _s
    rng = np.random.default_rng(seed)
    n = 60
    blocks = rng.integers(3, size=n)
    P = np.where(blocks[:, None] == blocks[None, :], 0.25, 0.04)
    A = np.triu(rng.random((n, n)) < P, 1)
    lines = [f"addNode('v{i}')" for i in range(n)] + [f"addEdge('v{i}', 'v{j}')" for i, j in zip(*np.nonzero(A))]
    s = _s("\n".join(lines))
    fast, slow = both(monkeypatch, lambda: s.ns["sbmClusters"](3, degreeCorrected=dc, restarts=3, seed=seed).loglik)
    assert fast >= slow - 1e-6, (fast, slow)
