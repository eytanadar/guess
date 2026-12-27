"""ergmm: Bayesian latent space models (latentnet). R numbers: latentnet 2.12.0, ergmm(...,
control=control.ergmm(sample.size=8000, burnin=20000, interval=10)) on Sampson's monks
(cookbooks/data/sampson.gdf: samplike, nominations the waves 0-3) and Zachary's karate club
(cookbooks/data/karate.gdf, weight the contexts); the karate numbers average two seeds, as do the
normal family's, the MKL estimates and the dyad-dependent fit (seeds 1 and 2). gof(fit) used nsim=100."""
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


def test_normal_family_matches_latentnet():
    # R: family="normal", fam.par=list(prior.var=1, prior.var.df=2) (and 4, 3), seeds 1 and 2 averaged
    s = _s("karate.gdf")
    fit = val(s, 'ergmm(euclidean(d=2), response=weight, family="normal", priorVar=1, priorVarDf=2, '
                 'samples=500, burnin=3000, interval=4)')
    close(fit.draws["beta"][:, 0], 1.5743, 0.1001)
    close(fit.draws["dispersion"], 1.0642, 0.0684)
    assert "dispersion (variance)" in repr(fit)
    fit = val(s, 'ergmm(euclidean(d=2) + rsociality, response=weight, family="normal", priorVar=4, priorVarDf=3, '
                 'samples=500, burnin=3000, interval=4)')
    close(fit.draws["beta"][:, 0], 2.2351, 0.3291)
    close(fit.draws["dispersion"], 0.6011, 0.0411)
    close(fit.draws["sociality.var"], 0.8138, 0.2394)
    assert not s.run("ergmGOF(__v)") and "normal" in str(s.rec.of("error"))


def test_gof_matches_latentnet():
    # R: gof(fit) for euclidean(d=2, G=3) + rreceiver, nsim=100: observed and simulated mean counts
    s = _s("sampson.gdf")
    val(s, f"ergmm(euclidean(d=2, G=3) + rreceiver, {FAST})")
    rows = {r["statistic"]: r for r in val(s, "ergmGOF(__v, samples=200)").value}
    assert [rows[f"distance {k}"]["observed"] for k in (1, 2, 3, 4)] == [88, 136, 77, 5]
    assert rows["indegree 3"]["observed"] == 5 and rows["outdegree 5"]["observed"] == 7 and "esp 2" in rows
    for key, r_mean, tol in [("distance 1", 86.99, 4), ("distance 2", 122.71, 8), ("distance 4", 16.48, 5),
                             ("outdegree 5", 3.97, 0.8), ("indegree 2", 2.18, 0.6)]:
        assert rows[key]["simulated"] == pytest.approx(r_mean, abs=tol), key


def test_mkl_matches_latentnet():
    # R's summary(fit)$mkl: intercept 1.173 and 1.152 (two seeds); with receivers 1.144, 1.145
    s = _s("sampson.gdf")
    fit = val(s, "ergmm(euclidean(d=2), samples=1000, burnin=4000, interval=4)")
    assert fit.mkl["coef"]["(Intercept)"] == pytest.approx(1.162, abs=0.08)
    assert fit.mkl["coef"]["(Intercept)"] < fit.coef["(Intercept)"] - 0.7    # MKL spreads the positions out
    assert "minimum Kullback-Leibler" in repr(fit)
    fit = val(s, f"ergmm(euclidean(d=2, G=3) + rreceiver, {FAST})")
    r_recv = [1.214, 1.220, -0.106, 0.133, 0.728, -0.776, 0.208, -0.098, -0.386, -0.944, -0.528, 0.489, 0.530,
              0.149, -0.669, -0.678, -0.374, -0.113]               # R's MKL receivers, two seeds averaged
    got = np.array([fit.mkl["receiver"][v] for v in fit.nodes]) + fit.mkl["coef"]["(Intercept)"] - 1.1444
    assert np.abs(got - r_recv).max() < 0.25
    Z = np.array([fit.mkl["positions"][v] for v in fit.nodes])
    assert np.sqrt(((Z[0] - Z) ** 2).sum(1))[[1, 2, 6]] == pytest.approx([0.68, 2.71, 0.65], abs=0.2)  # R seeds differ by 0.4 here


def test_dyad_dependent_terms_as_latentnet():
    # latentnet: change statistics in the observed network (pseudo-likelihood); R seeds 1 and 2 averaged
    s = _s("sampson.gdf")
    fit = val(s, f"ergmm(euclidean(d=2) + mutual, {FAST})")
    assert fit.names == ["(Intercept)", "mutual"]
    close(fit.draws["beta"][:, 0], 0.2820, 0.5514)
    close(fit.draws["beta"][:, 1], 1.7672, 0.4006)
    assert "pseudo-likelihood" in str(s.rec.of("text"))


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
    ("ergmm(euclidean(2), family='gaussian')", "family is"),
    ("ergmm(euclidean(2), response=nominations, family='normal')", "priorVar="),
    ("ergmm(euclidean(d=2, k=3))", "no option k="),
    ("ergm(edges + rreceiver)", "unknown term"),
])
def test_errors(call, msg):
    s = _s("sampson.gdf")
    assert not s.run(f"__v = {call}")
    assert msg in str(s.rec.of("error"))


def _agree(k, p):
    """Two engines' draws of one quantity agree within Monte Carlo error (and in spread)."""
    ek, ep = _autocorr(k)[1], _autocorr(p)[1]
    se = math.hypot(k.std() / math.sqrt(ek), p.std() / math.sqrt(ep))
    assert abs(k.mean() - p.mean()) < 4 * se, (k.mean(), p.mean(), se)
    assert abs(math.log(k.std() / p.std())) < 4 * math.sqrt(0.5 / ek + 0.5 / ep), (k.std(), p.std(), ek, ep)


@pytest.mark.parametrize("gdf,call,keys", [
    ("sampson.gdf", f"ergmm(euclidean(d=2, G=3) + rreceiver, {FAST}", ["receiver.var"]),
    ("karate.gdf", 'ergmm(euclidean(d=2), response=weight, family="normal", priorVar=1, priorVarDf=2, '
                   'samples=500, burnin=3000, interval=4', ["dispersion"]),
    ("sampson.gdf", f'ergmm(euclidean(d=2, G=3), response=nominations, family="binomial", trials=3, {FAST}', []),
])
def test_kernel_and_python_samplers_agree(gdf, call, keys):
    # the compiled sampler (kernel/latent_kernel.c) draws its own random numbers: the posteriors agree, not the chains
    from guess import ergmkernel
    if ergmkernel.latent_backend() is None:
        pytest.skip("no compiled kernel")
    s = _s(gdf)
    k, p = val(s, f"{call}, engine='kernel')"), val(s, f"{call}, engine='python')")
    assert (k.engine, p.engine) == ("kernel", "python")
    assert "compiled sampler" in repr(k) and "Python sampler" in repr(p)
    for c in range(len(k.names)):
        _agree(k.draws["beta"][:, c], p.draws["beta"][:, c])
    for key in keys + ["lpY"]:
        _agree(k.draws[key], p.draws[key])
    if k.G > 1:
        assert partition(k.groups) == partition(p.groups) == MONKS
    assert not s.run(f"{call}, engine='fast')") and "engine" in str(s.rec.of("error"))
