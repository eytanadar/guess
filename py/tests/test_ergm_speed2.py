"""The sampler's fast paths: change statistics from bit rows (Term.fast) equal one() on random
networks; the tie / no-tie proposal with the shared-partner focus has the model as its
stationary distribution (exact enumeration on 4 nodes); transitiveweights' running state
(_TransChain) equals recounting."""
import itertools

import numpy as np
import pytest

from guess import ergm as E


def _terms(directed):
    ts = [E.Edges(["edges"]), E.Mutual(["mutual"]), E.Triangle(["triangle"]),
          E.KStar(["k2", "k3"], [2, 3], "both"), E.GWDegree(["gwd"], 0.5, "both"),
          E.Degree(["d0", "d1"], [(0, 1), (1, 2)]), E.ClosedTies(["tt"], False), E.ClosedTies(["ct"], True),
          E.Stacked([E.Edges(["e2"]), E.Triangle(["t2"])])]
    for kind in ("OTP", "ITP", "OSP", "ISP"):
        for items in ("esp", "dsp", "nsp"):
            ts.append(E.SharedPartners([f"{items}1", f"{items}2"], items, E._sp_counts([1, 2]), kind))
        ts.append(E.GWESP(["gwesp"], 0.7, kind))
    if directed:
        ts += [E.TTriple(["tt3"]), E.CTriple(["ct3"]), E.TwoPaths(["m2"]), E.TwoPaths(["tr"], True),
               E.TwoPaths(["intr"], False), E.KStar(["is2"], [2], "in"), E.KStar(["os2"], [2], "out")]
    else:
        ts.append(E.KStar(["b1"], [2], "both", np.arange(12) < 5))
    return ts


@pytest.mark.parametrize("directed", [False, True])
def test_fast_changes_equal_one(directed):
    rng = np.random.default_rng(1)
    n = 12
    for density in (0.15, 0.4):
        A = (rng.random((n, n)) < density).astype(float)
        np.fill_diagonal(A, 0)
        if not directed:
            A = np.triu(A, 1)
            A = A + A.T
        G = E.Bits(A, directed)
        for t in _terms(directed):
            f = t.fast(G)
            assert f is not None, t
            for _ in range(40):
                i, j = (int(x) for x in rng.choice(n, 2, replace=False))
                if not directed and i > j:
                    i, j = j, i
                on = A[i, j] == 1
                if on:                                 # one() and fast() see the network without i, j
                    A[i, j] = 0
                    if not directed:
                        A[j, i] = 0
                    G.flip(i, j)
                assert np.allclose(f(i, j), t.one(A, i, j, directed)), (t, t.names, i, j)
                if on:
                    A[i, j] = 1
                    if not directed:
                        A[j, i] = 1
                    G.flip(i, j)


@pytest.mark.parametrize("directed", [False, True])
def test_sampler_matches_exact_distribution(directed):
    """Every network on 4 nodes (3 directed), weighted by exp(theta . s): the chain's mean
    statistics equal the exact ones (the shared-partner focus and TNT ratios are right)."""
    n = 3 if directed else 4
    terms = ([E.Edges(["edges"]), E.Mutual(["mutual"]), E.TTriple(["ttriple"])] if directed else
             [E.Edges(["edges"]), E.Triangle(["triangle"]), E.GWESP(["gwesp"], 0.5)])
    theta = np.array([-0.4, 0.6, 0.3]) if directed else np.array([-0.3, 0.5, 0.4])
    p = E.Problem(np.zeros((n, n)), np.ones((n, n), bool), terms, directed)
    dyads = list(zip(*np.nonzero(p.free)))
    stats, w = [], []
    for bits in itertools.product((0, 1), repeat=len(dyads)):
        y = np.zeros((n, n))
        for (i, j), b in zip(dyads, bits):
            y[i, j] = b
            if not directed:
                y[j, i] = b
        s = p.stats(y)
        stats.append(s)
        w.append(np.exp(theta @ s))
    w = np.array(w) / sum(w)
    exact = w @ np.array(stats)
    with E.use_engine("python"):                       # the reference; test_ergm_kernel checks the kernel
        _, _, rows = E.simulate(p, theta, 200000, np.random.default_rng(3), every=10)
    got = np.mean(rows, 0)
    assert np.allclose(got, exact, atol=0.03), (got, exact)


@pytest.mark.parametrize("directed", [False, True])
@pytest.mark.parametrize("cyc", [False, True])
def test_transitiveweights_running_state(directed, cyc):
    rng = np.random.default_rng(0)
    n = 9
    for tp, comb, aff in itertools.product(("min", "geomean"), ("max", "sum"), ("min", "geomean")):
        Y = rng.poisson(0.6, (n, n)).astype(float) * (rng.random((n, n)) < 0.5)
        np.fill_diagonal(Y, 0)
        if not directed:
            Y = np.triu(Y, 1)
            Y = Y + Y.T
        t = E.VTransitive(["x"], tp, comb, aff, cyc)
        c = t.chain(Y, np.ones(1), directed)
        assert isinstance(c, E._TransChain)
        s0 = t.stat(Y, directed)[0]
        for _ in range(150):
            i, j = (int(x) for x in rng.choice(n, 2, replace=False))
            if not directed and i > j:
                i, j = j, i
            old, new = Y[i, j], float(rng.poisson(1.0))
            assert c.score(Y, i, j, old, new) == pytest.approx(t.change(Y, i, j, new, directed)[0], abs=1e-9)
            if rng.random() < 0.6:
                c.accept(i, j, old, new)
                Y[i, j] = new
                if not directed:
                    Y[j, i] = new
        assert c.moved(Y)[0] == pytest.approx(t.stat(Y, directed)[0] - s0, abs=1e-8)
