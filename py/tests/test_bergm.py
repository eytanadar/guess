"""bergm: Bayesian ERGMs by the exchange algorithm (Caimo & Friel 2011). R numbers: Bergm 6.0.0
(ergm 4.12) on the Florentine marriages without Pucci (cookbooks/data/florentine.gdf), burn.in=200,
main.iters=4000, aux.iters=1000, the average of five seeds."""
import math

import numpy as np
import pytest

import guess.bergm as B
from guess.ergm import _autocorr
from tests.test_ergmgp import _s, run, val


def exact_posterior(ties=20, dyads=105, sd=10.0):
    """Mean and sd of the edges-only posterior by numerical integration."""
    t = np.linspace(-6, 3, 20001)
    lp = ties * t - dyads * np.logaddexp(0, t) - t ** 2 / (2 * sd ** 2)
    w = np.exp(lp - lp.max())
    w /= w.sum()
    m = float((w * t).sum())
    return m, math.sqrt(float((w * (t - m) ** 2).sum()))


def test_exchange_with_exact_draws_is_the_posterior(monkeypatch):
    # with auxiliary networks drawn exactly, the exchange algorithm samples the posterior itself
    def exact(prob, th, steps, rng, start=None, every=0):
        return None, np.array([rng.binomial(105, 1 / (1 + math.exp(-th[0]))) - 20.0]), []
    monkeypatch.setattr(B, "simulate", exact)
    rng = np.random.default_rng(0)
    d, acc, _g = B.exchange(None, -1.4 + rng.normal(0, .1, (4, 1)), np.zeros(1), np.full(1, 10.), 20000, 500, 0,
                            0.5, rng)
    m, sd = exact_posterior()
    x = d.ravel()
    se = sd / math.sqrt(sum(_autocorr(d[:, h, 0])[1] for h in range(4)))
    assert abs(x.mean() - m) < 4 * se
    assert x.std() == pytest.approx(sd, rel=0.05)
    assert 0.1 < acc.mean() < 0.5


def test_edges_only_matches_the_exact_posterior():
    s = _s()
    fit = val(s, "bergm(edges, iterations=600, aux=200, seed=1)")
    m, sd = exact_posterior()
    r = fit.table[0]
    assert abs(r["mean"] - m) < 4 * r["ts.se"]
    assert r["sd"] == pytest.approx(sd, rel=0.2)
    assert fit.coef["edges"] == pytest.approx(r["mean"], abs=1e-4) and fit.se["edges"] == pytest.approx(r["sd"], abs=1e-4)


# R: posterior mean, its Monte Carlo sd over five runs, posterior sd
R_KSTAR = {"edges": (-0.410, 0.074, 1.094), "kstar2": (-0.227, 0.014, 0.223)}


def test_kstar_posterior_matches_bergm():
    s = _s()
    fit = val(s, "bergm(edges + kstar(2), iterations=500, aux=300, seed=3)")
    assert fit.draws.shape == (500, 4, 2)
    for r in fit.table:
        mean, mc, sd = R_KSTAR[r["term"]]
        assert abs(r["mean"] - mean) < 4 * math.hypot(r["ts.se"], mc), r
        assert r["sd"] == pytest.approx(sd, rel=0.3), r
    assert "Bayesian ERGM: edges + kstar(2)" in repr(fit) and "acceptance rate" in repr(fit)


def test_priors_gof_and_diagnostics():
    s = _s()
    # a tight prior pulls the posterior to it
    fit = val(s, 'bergm(edges, priorMean={"edges": 0}, priorSD=0.05, iterations=150, aux=100, chains=3)')
    assert abs(fit.coef["edges"]) < 0.15
    fit = val(s, "bergm(edges + triangle, iterations=60, burnin=20, aux=100)")
    run(s, "__g = ergmGOF(__b, samples=8)".replace("__b", "bergm(edges, iterations=40, burnin=10, aux=100)"))
    rows = s.ns["__g"].value
    assert rows[0]["statistic"] == "model edges" and any(r["statistic"].startswith("degree") for r in rows)
    d = val(s, "ergmDiagnostics(bergm(edges, iterations=40, burnin=10, aux=100), chart=false)").value
    assert d[0]["statistic"] == "edges" and d[0]["ess"] > 0
    assert len(fit.names) == 2


@pytest.mark.parametrize("call,msg", [
    ("bergm(edges + gwesp(0.5, fixed=false))", "curved"),
    ("bergm(edges + offset(nodecov(wealth)), iterations=5)", "offset"),
    ("bergm(edges, chains=2)", "3 chains"),
    ("bergm(edges, priorSD=[1, 2])", "1 values"),
])
def test_errors(call, msg):
    s = _s()
    assert not s.run(f"__v = {call}")
    assert msg in str(s.rec.of("error"))
