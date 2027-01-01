"""The faster paths of several layouts give what the brute-force ones did."""
import numpy as np
import pytest

from guess import bigangle, motiflayout
from guess.forceatlasg import repulsion
from guess.layouts import _rep_dense
from guess.netops import _koren


def test_koren_finds_the_exact_eigenvectors():
    rng = np.random.default_rng(1)
    n = 300
    E = {(min(i, j), max(i, j)) for i in range(1, n) for j in (int(rng.integers(0, i)), max(0, i - 1))}
    E = np.array(sorted(E))
    a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]
    M = np.zeros((n, n))
    M[a, b] = 1
    inv = 1 / np.sqrt(M.sum(1))
    _vals, V = np.linalg.eigh(np.eye(n) - inv[:, None] * M * inv[None, :])
    Q, _ = np.linalg.qr(V[:, 1:3] * inv[:, None])
    K = _koren(np.arange(n), a, b, n)
    for i in range(2):
        assert np.linalg.norm(Q.T @ (K[:, i] / np.linalg.norm(K[:, i]))) > 0.999


def test_crossing_sweep_finds_every_crossing():
    rng = np.random.default_rng(2)
    P = rng.uniform(0, 1000, (300, 2))
    E = rng.integers(0, 300, (300, 2))
    a, b = E[E[:, 0] != E[:, 1], 0], E[E[:, 0] != E[:, 1], 1]
    I, J, scale = bigangle._crossings(P, a, b)
    I2, J2 = np.triu_indices(len(a), 1)
    keep = (a[I2] != a[J2]) & (a[I2] != b[J2]) & (b[I2] != a[J2]) & (b[I2] != b[J2])
    I2, J2 = I2[keep], J2[keep]

    def o(u, v, w):
        return np.sign((v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0]))
    p, q, r, s = P[a[I2]], P[b[I2]], P[a[J2]], P[b[J2]]
    hit = (o(p, q, r) * o(p, q, s) < 0) & (o(r, s, p) * o(r, s, q) < 0)
    assert scale == 1.0
    assert {tuple(sorted(x)) for x in zip(I.tolist(), J.tolist())} == {tuple(sorted(x)) for x in zip(I2[hit].tolist(), J2[hit].tolist())}
    _I, _J, scale = bigangle._crossings(P, a, b, limit=100)      # past the limit: a sample, scaled up
    assert scale > 1


def test_overlap_sweep_finds_every_overlap():
    rng = np.random.default_rng(3)
    X = rng.uniform(0, 400, (500, 2))
    r = rng.uniform(2, 12, 500)
    r[:2] = 150
    I, J = motiflayout._overlapping(X, r, 4.0)
    d = np.hypot(*(X[:, None, :] - X[None, :, :]).transpose(2, 0, 1))
    I2, J2 = np.nonzero(np.triu(d < r[:, None] + r[None, :] + 4.0, 1))
    assert I.tolist() == I2.tolist() and J.tolist() == J2.tolist()


@pytest.mark.parametrize("power,cut", [(2, None), (3, None), (2, 100.0), (4, 60.0)])
def test_kernel_repulsion_matches_the_exact_sum(power, cut):
    rng = np.random.default_rng(4)
    P = rng.uniform(0, 400, (800, 2))
    got = repulsion(P, power, cut)
    if got is None:
        pytest.skip("no C kernel here")
    want = _rep_dense(P, P, power, None if cut is None else cut * cut)
    err = np.linalg.norm(got - want, axis=1) / np.linalg.norm(want, axis=1)
    if cut is None:
        assert np.median(err) < 0.02                              # Barnes-Hut
    else:
        assert err.max() < 1e-9                                   # with a cutoff: exact


def test_lombardi_fits_the_view_like_other_layouts():
    from guess.session import Session
    msgs = []
    s = Session(msgs.append)
    assert s.run("makeSample('karate')")
    msgs.clear()
    assert s.run("lombardiLayout(iterations=20)")
    assert any(m.get("type") == "center" for m in msgs)


def test_kernel_transport_matches_networkx():
    from guess import netstats
    if netstats._ot_backend() is None:
        pytest.skip("no C kernel here")
    rng = np.random.default_rng(6)
    probs, mats = [], {}
    for k in range(40):
        a, b = int(rng.integers(1, 9)), int(rng.integers(1, 9))
        tot = int(a * b * rng.integers(1, 4))
        sa = rng.multinomial(tot, np.ones(a) / a)
        sb = rng.multinomial(tot, np.ones(b) / b)
        xs, ys = [f"s{k}_{i}" for i in range(a)], [f"t{k}_{j}" for j in range(b)]
        mats[(xs[0], ys[0])] = rng.integers(0, 50, (a, b))
        probs.append((xs, sa.tolist(), ys, sb.tolist(), 1))
    costs = lambda xs, ys: mats[(xs[0], ys[0])]
    fast = netstats._w1_batch(probs, costs)
    keep = netstats._ot_backend
    netstats._ot_backend = lambda: None                 # networkx's network simplex
    try:
        slow = netstats._w1_batch(probs, costs)
    finally:
        netstats._ot_backend = keep
    assert fast.tolist() == slow.tolist()


def test_sparse_katz_and_igraph_reach_match_the_dense_and_python_ones():
    import guess.igr as igr
    import guess.metrics as M
    from tests.test_small_batch import _s
    res = {}
    for dense in (True, False):
        keep = M.KATZ_DENSE
        M.KATZ_DENSE = 10 ** 9 if dense else 10
        igr.ENABLED[0] = not dense
        try:
            s = _s()
            assert s.run("makeBarabasiAlbert(200, 3, seed=1)\nkatzCentrality()\nreachCentrality(2)")
            res[dense] = [(n.katz, n.reach, n.dwreach) for n in s.graph.nodes]
        finally:
            M.KATZ_DENSE = keep
            igr.ENABLED[0] = True
    for a, b in zip(res[True], res[False]):
        assert a[0] == pytest.approx(b[0], rel=1e-9) and a[1] == b[1] and a[2] == pytest.approx(b[2], rel=1e-12)
