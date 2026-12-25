"""ERGM speed and runaway guards: exact dyad-independent valued fits, the incremental
valued sampler, the degeneracy guard and timeout=. R numbers: ergm 4.12, ergm.count 4.1.3."""

import time
from pathlib import Path

import numpy as np
import pytest

from guess.ergm import ValuedProblem, parse, read_reference, simulate
from tests.test_small_batch import _s, ev

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"   # absolute: other tests change the directory


def karate():
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'karate.gdf')!r})\naddNodeField('leader', BOOLEAN, false)\n"
                 "m1.leader = true\nm34.leader = true"), s.rec.of("error")
    return s


def test_dyad_independent_valued_fit_is_exact_and_matches_statnet():
    """R: ergm(karate ~ sum + nodefactor("leader"), response="weight", reference=~Poisson):
    -1.2201 (0.0808), 1.4308 (0.1280). The audit's fit took 60 s by MCMC."""
    s = karate()
    t = time.monotonic()
    fit = ev(s, 'ergm("sum + nodefactor(leader)", response="weight")')
    assert time.monotonic() - t < 10
    assert "exact" in fit.method and "Poisson reference" in fit.method
    for name, (est, se) in {"sum": (-1.2201, 0.0808), "nodefactor.sum.leader.True": (1.4308, 0.1280)}.items():
        assert abs(fit.coef[name] - est) < se, (name, fit.coef[name])
        assert fit.se[name] == pytest.approx(se, rel=0.1)


def test_dyad_dependent_valued_fit_matches_statnet():
    """R: sum + nodefactor("leader") + nodecovar(center=TRUE, transform="sqrt"): -1.1418 (0.0856),
    0.9134 (0.2334), 1.5202 (0.5611); log-likelihood 180.8. The old contrastive divergence
    start sent nodecovar to about 6.7, where the chain never came back."""
    s = karate()
    t = time.monotonic()
    fit = ev(s, 'ergm("sum + nodefactor(leader) + nodecovar(center=true, transform=\'sqrt\')", response="weight", '
                'seed=1)')
    assert time.monotonic() - t < 120
    for name, (est, se) in {"sum": (-1.1418, 0.0856), "nodefactor.sum.leader.True": (0.9134, 0.2334),
                            "nodecovar": (1.5202, 0.5611)}.items():
        assert abs(fit.coef[name] - est) < 2 * se, (name, fit.coef[name])
    assert fit.loglik == pytest.approx(180.8, abs=10)


def test_incremental_valued_changes_match_whole_statistics():
    rng = np.random.default_rng(0)
    n = 9
    for directed, f in [(False, "sum + nonzero + nodecovar(center=true, transform='sqrt') + nodecovar + "
                                "nodematch(g) + CMP + transitiveweights + B(edges + triangle)"),
                        (True, "sum + nodeocovar(center=true, transform='sqrt') + nodeicovar(center=true) + "
                               "mutual(form='nabsdiff') + cyclicalweights + nodematch(g)")]:
        terms = parse(f, None, list(range(n)), directed, values=lambda name, numeric: [i % 3 for i in range(n)],
                      valued=True)
        p = ValuedProblem(np.zeros((n, n)), np.ones((n, n), bool), terms, directed, read_reference("Poisson"))
        Y, delta, rows = simulate(p, rng.normal(size=p.k) * 0.05, 5000, rng, every=1000)
        assert len(rows) == 5 and Y.sum() > 0
        assert np.allclose(p.stats(Y) - p.stats(p.y), delta)
        for _ in range(30):
            i, j = rng.choice(n, 2, replace=False)
            v = float(rng.integers(0, 5))
            Z = Y.copy()
            Z[i, j] = v
            if not directed:
                Z[j, i] = v
            assert np.allclose(p.change_value(Y, i, j, v), p.stats(Z) - p.stats(Y))


def test_degenerate_model_stops_quickly_with_advice():
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'highschool-SIMULATED.gdf')!r})"), s.rec.of("error")
    t = time.monotonic()
    assert not s.run('ergm("edges + triangle", maxit=3, seed=1)')
    assert time.monotonic() - t < 60
    msg = s.rec.of("error")[-1]["text"]
    assert "degenerate" in msg and "gwesp" in msg


def test_timeout_stops_the_fit_and_is_cleared():
    s = karate()
    assert not s.run('ergm("edges + gwesp(0.5, fixed=true)", timeout=0.001)')
    assert "timeout=" in s.rec.of("error")[-1]["text"]
    assert not s.run('ergm("edges", timeout=-1)')
    assert "timeout should be" in s.rec.of("error")[-1]["text"]
    fit = ev(s, 'ergm("edges + gwesp(0.5, fixed=true)", samples=100, loglik=false, timeout=None)')
    assert "MCMC" in fit.method
