"""Networked experiments (SAND chapter 10; Aronow and Samii 2017): exposure classes,
exposure probabilities by simulation, Horvitz-Thompson and Hájek effects."""
import math

import numpy as np

from guess import Session
from guess import experiments as X
from tests.test_gython import Recorder


def _karate():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run("makeSample('karate')"), rec.of("error")
    return s


# R (igraph 2.x), exact chances under complete randomization of m = 5 of n = 34 by degree d:
#   a <- choose(n-1-d, m-1)/choose(n-1, m-1); b <- choose(n-1-d, m)/choose(n-1, m)
#   cbind(m/n*(1-a), m/n*a, (1-m/n)*(1-b), (1-m/n)*b)
EXACT = {1: (0.017825, 0.129234, 0.129234, 0.723708), 4: (0.061702, 0.085357, 0.426158, 0.426783),
         9: (0.108871, 0.038188, 0.700190, 0.152751), 17: (0.140518, 0.006541, 0.837243, 0.015698)}


def test_probabilities_match_the_exact_chances():
    s = _karate()
    assert s.run("p = exposureProbabilities(5, samples=200000, seed=1)"), s.rec.of("error")
    p = s.ns["p"]
    deg = np.array([n.degree for n in s.graph.nodes])
    for d, ref in EXACT.items():
        got = p.P[deg == d].mean(0)
        se = np.sqrt(np.array(ref) * (1 - np.array(ref)) / 200000 / (deg == d).sum())
        assert np.all(np.abs(got - ref) < 5 * se + 1e-5), (d, got, ref)
    assert abs(s.graph.nodes[0].p_c11 - 0.138506) < 0.003            # n0 has degree 16
    # Bernoulli(0.2): R p*(1-(1-p)^d), p*(1-p)^d, (1-p)*(1-(1-p)^d), (1-p)^(d+1); d = 1: .04 .16 .16 .64
    assert s.run("q = exposureProbabilities(0.2, samples=50000, seed=2)")
    got = s.ns["q"].P[deg == 1].mean(0)
    assert np.allclose(got, [0.04, 0.16, 0.16, 0.64], atol=0.01)
    assert not s.run("exposureProbabilities(50)") and not s.run("exposureProbabilities(2.5)")


def test_effects_match_r_with_exact_chances():
    # R: z[c(1,10,20,30,34)] <- 1; r <- as.numeric(z %*% A > 0); y <- degree + 3*z + 2*r, with the exact P above:
    #   ht <- colSums(I*y/P)/n; hj <- colSums(I*y/P)/colSums(I/P)  ->  ht 23.816736 -0.440908 11.520830;
    #   hajek 7.533095 NaN 2.440362; classes 5 0 26 3
    s = _karate()
    assert s.run("tr = [g.getNodeByName('n%d' % i) for i in (0, 9, 19, 29, 33)]\n"
                 "cl = exposureClasses(tr)\n"
                 "for v in g.nodes: v.y = v.degree + 3 * (v in tr) + 2 * (v.exposure in ('c11', 'c01'))\n"
                 "p = exposureProbabilities(5, samples=200000, seed=3)\n"
                 "r = exposureEffects(y, tr, p)"), s.rec.of("error")
    assert [len(s.ns["cl"][c]) for c in X.CLASSES] == [5, 0, 26, 3]
    r = s.ns["r"]
    assert [x["contrast"] for x in r] == ["c11 - c00", "c10 - c00", "c01 - c00"]
    for x, ht, hj in zip(r, (23.816736, -0.440908, 11.520830), (7.533095, math.nan, 2.440362)):
        assert abs(x["ht"] - ht) < 0.03 * abs(ht) + 0.01, (x, ht)
        assert (math.isnan(x["hajek"]) and math.isnan(hj)) or abs(x["hajek"] - hj) < 0.01 * abs(hj), (x, hj)
    assert r[0]["ht_se"] > 0 and r[2]["hajek_se"] > 0


def test_estimates_are_unbiased_and_their_variances_conservative():
    s = _karate()
    assert s.run("p = exposureProbabilities(5, samples=100000, seed=4)"), s.rec.of("error")
    p = s.ns["p"]
    ptr, idx, deg, nodes = X.neighbors_csr(s.graph)
    rng = np.random.default_rng(0)
    base, eff = rng.normal(5, 2, 34), np.array([3.0, 1.0, 2.0, 0.0])
    est, var = [], []
    for _ in range(1500):
        z = np.zeros(34, bool)
        z[rng.choice(34, 5, replace=False)] = True
        cls = X.classes(z[None], ptr, idx, deg, 0)[0]
        rows = X.estimates(p, cls, base + eff[cls])
        est.append([r[1] for r in rows])
        var.append([r[2] ** 2 for r in rows])
    est, var = np.array(est), np.array(var)
    assert np.all(np.abs(est.mean(0) - eff[:3]) < 4 * est.std(0) / np.sqrt(1500))
    assert np.all(np.nanmean(var, 0) > 0.9 * est.var(0))
