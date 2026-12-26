"""The compiled ERGM sampler (guess/ergmkernel.py over guess/kernel/ergm_kernel.c) against
GUESS's Python sampler, the reference: every C change statistic equals Term.one(); the
kernel's chains have the model as their stationary distribution (exact enumeration); kernel
and Python chains and fits agree on the Florentine marriages; dispatch, time limits,
interrupts and the density guard. Skipped without a C compiler."""
import itertools
import time

import numpy as np
import pytest

from guess import ergm as E
from guess import ergmkernel as K
from guess.model import GuessError
from tests.test_ergm_speed2 import _terms
from tests.test_ergmgp import _s, run, val


@pytest.fixture(scope="module", autouse=True)
def kernel(tmp_path_factory):
    old = K.CACHE_DIR, K._BACKEND[0]
    K.CACHE_DIR, K._BACKEND[0] = tmp_path_factory.mktemp("kernel"), None
    if K.backend() is None:
        pytest.skip("no C compiler")
    yield
    K.CACHE_DIR, K._BACKEND[0] = old


def _net(n, density, directed, rng):
    A = (rng.random((n, n)) < density).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1)
        A = A + A.T
    return A


def _all_terms(n, directed, rng):
    """One of every term with a C version (_terms covers the structural ones)."""
    ts = [t for t in _terms(directed) if getattr(t, "mask", None) is None]
    codes = rng.integers(0, 3, n)
    ts += [E.Asymmetric(["asym"]), E.Dyadic(["cov1", "cov2"], rng.random((n, n, 2))),
           E.Dyadic(["match"], (codes[:, None] == codes[None, :])[..., None] * 1.0),
           E.Stacked([E.Degree([f"deg1.{c}"], [(1, 2)], "both", (codes == c) * 1.0) for c in range(3)]),
           E.Curved("gwesp", E.SharedPartners(["esp#1", "esp#2"], "esp", E._sp_counts([1, 2])), 0.5),
           E.KStar(["b1star2"], [2], "in" if directed else "both", (np.arange(n) < n // 2) * 1.0)]
    half = [np.arange(n // 2), np.arange(n // 2, n)]
    parts = [[E.Edges(["edges"]), E.Triangle(["triangle"]),
              E.Dyadic(["m"], (codes[idx][:, None] == codes[idx][None, :])[..., None] * 1.0)] for idx in half]
    ts.append(E.PerNetwork([f"N({c})~{s}" for s in ("edges", "triangle", "m") for c in ("1", "x")], parts,
                           np.array([[1.0, 2.0], [1.0, -0.5]]), half, n))
    return ts


@pytest.mark.parametrize("directed", [False, True])
@pytest.mark.parametrize("n", [12, 70])                  # 70: rows of two 64-bit words
def test_change_statistics_equal_one(directed, n):
    rng = np.random.default_rng(1)
    for density in (0.1, 0.35):
        A = _net(n, density, directed, rng)
        for t in _all_terms(n, directed, rng):
            B = A
            if isinstance(t, E.PerNetwork):                 # no ties between its networks
                side = np.arange(n) < n // 2
                B = A * (side[:, None] == side[None, :])
            p = E.Problem(B, np.ones((n, n), bool), [t], directed)
            assert K.unsupported(p, np.zeros(p.k)) is None, t.names
            for _ in range(25):
                i, j = (int(x) for x in rng.choice(n // 2 if isinstance(t, E.PerNetwork) else n, 2, replace=False))
                if not directed and i > j:
                    i, j = j, i
                B0 = B.copy()
                B0[i, j] = 0
                if not directed:
                    B0[j, i] = 0
                assert np.allclose(K.change(p, B, i, j), t.one(B0, i, j, directed)), (t.names, i, j)


def _exact(p, theta):
    dyads = list(zip(*np.nonzero(p.free)))
    n, s0 = len(p.y), p.stats()
    stats, w = [], []
    for bits in itertools.product((0, 1), repeat=len(dyads)):
        y = p.y.copy()
        for (i, j), b in zip(dyads, bits):
            y[i, j] = b
            if not p.directed:
                y[j, i] = b
        s = p.stats(y) - s0
        stats.append(s)
        w.append(np.exp(theta @ s))
    w = np.array(w) / sum(w)
    return w @ np.array(stats)


def _families(directed, n):
    codes = np.array([0, 0, 1, 1, 0][:n])
    yield "dyad", [E.Edges(["edges"]), E.Dyadic(["match"], (codes[:, None] == codes[None, :])[..., None] * 1.0),
                   E.Dyadic(["cov"], np.random.default_rng(2).random((n, n, 1)))], [-0.4, 0.5, 0.6]
    if directed:
        yield "mutual", [E.Edges(["edges"]), E.Mutual(["mutual"]), E.Asymmetric(["asym"])], [-0.3, 0.8, 0.2]
        yield "degree", [E.Edges(["edges"]), E.KStar(["i2"], [2], "in"), E.GWDegree(["gwo"], 0.5, "out"),
                         E.Degree(["id1"], [(1, 2)], "in")], [-0.5, 0.3, 0.4, 0.3]
        yield "triad", [E.Edges(["edges"]), E.TTriple(["tt"]), E.CTriple(["ct"]), E.TwoPaths(["intr"], False),
                        E.GWESP(["gwesp"], 0.5, "ITP"), E.SharedPartners(["dsp1"], "dsp", E._sp_counts([1]), "OSP"),
                        E.ClosedTies(["cyc"], True)], [-0.5, 0.2, 0.3, -0.1, 0.3, 0.2, 0.2]
    else:
        yield "degree", [E.Edges(["edges"]), E.KStar(["k2"], [2], "both"), E.GWDegree(["gwd"], 0.5, "both"),
                         E.Degree(["d1"], [(1, 2)])], [-0.5, 0.2, 0.4, 0.3]
        yield "triad", [E.Edges(["edges"]), E.Triangle(["triangle"]), E.GWESP(["gwesp"], 0.5),
                        E.SharedPartners(["nsp1"], "nsp", E._sp_counts([1])), E.ClosedTies(["tt"], False)], \
            [-0.4, 0.3, 0.3, 0.2, 0.2]


@pytest.mark.parametrize("directed", [False, True])
def test_kernel_chains_match_exact_distribution(directed):
    """Every network on 5 nodes (4 directed), weighted by exp(theta . s), for each term family;
    the triad family also with some dyads fixed (the free-dyad mask)."""
    n = 4 if directed else 5
    rng = np.random.default_rng(5)
    for name, terms, theta in _families(directed, n):
        y = _net(n, 0.4, directed, rng)
        free = np.ones((n, n), bool)
        if name == "triad":
            free[0, 1] = free[1, 0] = free[2, 3] = free[3, 2] = False
        p = E.Problem(y, free, terms, directed)
        theta = np.array(theta)
        exact = _exact(p, theta)
        with E.use_engine("kernel"):
            _, _, rows = E.simulate(p, theta, 400_000, np.random.default_rng(3), every=10)
        rows = np.array(rows)
        means = np.array([b.mean(0) for b in np.array_split(rows, 40)])
        se = means.std(0, ddof=1) / np.sqrt(40) + 1e-9
        z = (rows.mean(0) - exact) / se
        assert np.all(np.abs(z) < 4.5), (name, z)


MODELS = ["edges + gwesp(0.5)", "edges + nodecov(wealth) + gwdegree(0.8) + gwesp(0.3, fixed=false)",
          "edges + kstar(2) + triangle + degree(1)"]


@pytest.mark.parametrize("model", MODELS)
def test_kernel_and_python_sample_the_same_means(model):
    s = _s()
    run(s, f"f = ergm({model!r}, engine='kernel')")
    f = val(s, "f")
    p, e = f.parts[0][1], f.eta
    rng = np.random.default_rng(0)

    def chains(engine, count, samples):
        with E.use_engine(engine):
            return np.array([E.sample_stats([p], e, samples, 50, 2000, rng).mean(0) for _ in range(count)])
    C, P = chains("kernel", 40, 500), chains("python", 8, 400)
    se = np.hypot(C.std(0, ddof=1) / np.sqrt(40), P.std(0, ddof=1) / np.sqrt(8)) + 1e-9   # some counts never move
    z = (C.mean(0) - P.mean(0)) / se
    assert np.all(np.abs(z) < 4), (model, z)


def test_fits_agree_within_mc_error():
    s = _s()
    run(s, "k = ergm('edges + gwesp(0.5)')\np = ergm('edges + gwesp(0.5)', engine='python')")
    k, p = val(s, "k"), val(s, "p")
    assert (k.engine, p.engine) == ("kernel", "python")
    assert "compiled sampler" in repr(k) and "Python sampler" in repr(p)
    for nm in k.names:
        assert abs(k.coef[nm] - p.coef[nm]) < 0.3 * p.se[nm], nm


def test_dispatch():
    s = _s()
    run(s, "a = ergm('edges + triangle + triadcensus')\nb = ergm('edges + nodecov(wealth)')")
    assert val(s, "a").engine == "python"          # triadcensus has no C version: the whole chain is Python
    assert val(s, "b").engine is None              # MPLE: no MCMC
    assert not s.run("ergm('edges + triangle + triadcensus', engine='kernel')")
    err = s.rec.of("error")[-1]["text"]
    assert 'engine="kernel"' in err and "triadcensus" in err
    assert not s.run("ergm('edges + triangle', engine='fast')")
    run(s, "ergmGOF(ergm('edges + gwesp(0.5)'), samples=10, engine='python')")
    run(s, "simulateERGM('edges + triangle', coef=[-2, 0.2], engine='kernel')")


def test_time_limit_interrupt_and_guard(monkeypatch):
    s = _s()
    run(s, "f = ergm('edges + gwesp(0.5)')")
    f = val(s, "f")
    p, b = f.parts[0][1], K.backend()
    t0 = time.monotonic()
    with pytest.raises(GuessError, match="timeout"), E.deadline(0.05):
        E.simulate(p, f.eta, 10 ** 9, np.random.default_rng(1))
    assert time.monotonic() - t0 < 2
    calls = []

    def stop():
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt
    monkeypatch.setattr(E, "check_time", stop)
    with pytest.raises(KeyboardInterrupt):
        E.simulate(p, f.eta, 10 * K.CHUNK, np.random.default_rng(1))
    assert b.mark() == b.static[2]                 # the chain's memory went back
    monkeypatch.undo()
    with pytest.raises(GuessError, match="degenerate"):
        E.sample_stats([p], np.array([5.0, 0.0]), 100, 50, 2000, np.random.default_rng(1), guard=True)
