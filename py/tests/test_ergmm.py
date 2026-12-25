"""ergmm: Bayesian latent space models (latentnet). R numbers: latentnet 2.12.0, ergmm(...,
control=control.ergmm(sample.size=8000, burnin=20000, interval=10)) on Sampson's monks
(cookbooks/data/sampson.gdf: samplike, nominations the waves 0-3) and Zachary's karate club
(cookbooks/data/karate.gdf, weight the contexts); the karate numbers average two seeds."""
import math
from pathlib import Path

import numpy as np
import pytest

from guess import Session
from guess.ergm import _autocorr
from guess.ergmm import default_prior, relabel
from tests.test_gython import Recorder

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"
FAST = "samples=500, burnin=3000, interval=2"


def _s(name):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run(f"makeFromGDF({str(DATA / name)!r})"), rec.of("error")
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.rec.of("error")
    return s.ns["__v"]


def close(x, mean, sd):
    """x (draws) has posterior mean `mean` within Monte Carlo error (R's runs: about sd / 40)."""
    se = x.std() / math.sqrt(_autocorr(x)[1])
    assert abs(x.mean() - mean) < 4 * math.hypot(se, sd / 40), (x.mean(), mean, se)
    assert x.std() == pytest.approx(sd, rel=0.35)


def partition(groups):
    out = {}
    for v, g in groups.items():
        out.setdefault(g, set()).add(v.name)
    return sorted(map(sorted, out.values()))


MONKS = [["Albert", "Boniface", "Gregory", "Hugh", "John Bosco", "Mark", "Winfrid"],
         ["Amand", "Basil", "Elias", "Simplicius"],
         ["Ambrose", "Berthold", "Bonaventure", "Louis", "Peter", "Romauld", "Victor"]]


def test_default_priors_match_latentnet():
    # fit$prior in R: (n, d, G) -> Z.var, Z.mean.var, Z.var.df (= Z.pK)
    for n, d, G, zv, zm, df in [(18, 2, 0, 2.25, 4.5, 4.243), (18, 2, 3, 0.75, 4.5, 2.449),
                                (18, 3, 0, 0.8585, 1.717, 4.243), (18, 1, 2, 10.12, 81, 3),
                                (34, 2, 2, 2.125, 8.5, 4.123), (34, 3, 2, 0.8264, 2.624, 4.123)]:
        p = default_prior(n, d, G, ["receiver"], np.ones((1, n, n)), ~np.eye(n, dtype=bool), ["(Intercept)"])
        assert (p["Z.var"], p["Z.mean.var"], p["Z.var.df"], p["Z.pK"]) == pytest.approx((zv, zm, df, df), rel=1e-3)
        assert (p["receiver.var"], p["receiver.var.df"], p["beta.var"][0]) == (1, 3, 9)
    # nodematch("group", diff=TRUE): 9 over the mean square of each covariate
    s = _s("sampson.gdf")
    fit = val(s, "ergmm(nodematch(group, diff=true), samples=20, burnin=40, interval=1)")
    assert list(fit.prior["beta.var"]) == pytest.approx([9, 65.571, 229.5, 65.571], rel=1e-4)


def test_clusters_and_receiver_effects_match_latentnet():
    s = _s("sampson.gdf")
    fit = val(s, f"ergmm(euclidean(d=2, G=3) + rreceiver, {FAST})")
    close(fit.draws["beta"][:, 0], 2.0648, 0.4393)
    close(fit.draws["receiver.var"], 1.0318, 0.5340)
    assert partition(fit.groups) == MONKS                      # R's most likely clusters
    assert np.allclose(fit.draws["pZK"].sum(1), 1)
    assert sorted(fit.draws["pK"].mean(0)) == pytest.approx([0.262, 0.364, 0.374], abs=0.05)
    g = s.graph
    v = g._nodes_list()[0]
    assert {"latent0", "latent1", "latent_group", "latent_p0", "latent_p2"} <= set(g.node_schema)
    assert g.node_schema["latent_group"].get(v) == fit.groups[v]
    assert "(Intercept)" in repr(fit) and "receiver variance" in repr(fit)
    d = val(s, "ergmDiagnostics(__v, chart=false)").value
    assert [r["statistic"] for r in d] == ["lpY", "(Intercept)", "receiver.var"]


def test_covariates_match_latentnet():
    s = _s("sampson.gdf")
    fit = val(s, f"ergmm(euclidean(d=2) + nodematch(group), {FAST})")
    assert fit.names == ["(Intercept)", "nodematch.group"]
    close(fit.draws["beta"][:, 0], -0.3363, 0.3739)
    close(fit.draws["beta"][:, 1], 3.1523, 0.3953)
    assert fit.groups is None


def test_binomial_matches_latentnet():
    s = _s("sampson.gdf")
    fit = val(s, f'ergmm(euclidean(d=2, G=3), response=nominations, family="binomial", trials=3, {FAST})')
    close(fit.draws["beta"][:, 0], 1.7151, 0.3043)
    assert partition(fit.groups) == MONKS


def test_poisson_and_sociality_match_latentnet():
    s = _s("karate.gdf")
    fit = val(s, 'ergmm(euclidean(d=2, G=2) + nodefactor(role), response=weight, family="Poisson", '
                 'samples=500, burnin=3000, interval=4)')
    assert fit.names == ["(Intercept)", "nodefactor.role.member", "nodefactor.role.president"]
    for c, (m, sd) in enumerate([(5.2935, 0.7283), (-1.8677, 0.3593), (-0.4988, 0.4498)]):
        close(fit.draws["beta"][:, c], m, sd)
    fit = val(s, "ergmm(euclidean(d=2) + rsociality, samples=500, burnin=3000, interval=4)")
    close(fit.draws["beta"][:, 0], 1.8911, 0.8676)
    close(fit.draws["sociality.var"], 2.8320, 1.2946)
    assert not s.run('__v = ergmm(euclidean(2) + rsender)') and "directed" in str(s.rec.of("error"))


def test_relabel_undoes_label_switching():
    rng = np.random.default_rng(0)
    base = rng.dirichlet(np.ones(3) * 0.3, size=10)
    perms = [rng.permutation(3) for _ in range(40)]
    P = np.array([base[:, p] for p in perms])
    out = relabel(P)
    fixed = np.array([P[t][:, out[t]] for t in range(40)])
    assert all(np.allclose(fixed[t], fixed[0]) for t in range(40))


@pytest.mark.parametrize("call,msg", [
    ('ergmm(euclidean(2), response=nominations, family="binomial")', "trials="),
    ("ergmm(euclidean(2) + triangle)", "dyad-independent"),
    ("ergmm(euclidean(2), family='normal')", "family is"),
    ("ergmm(euclidean(d=2, k=3))", "no option k="),
    ("ergm(edges + rreceiver)", "unknown term"),
])
def test_errors(call, msg):
    s = _s("sampson.gdf")
    assert not s.run(f"__v = {call}")
    assert msg in str(s.rec.of("error"))
