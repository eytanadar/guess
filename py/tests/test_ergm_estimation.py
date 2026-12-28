"""statnet plan step 2: ERGM estimation features (constraints, offsets, missing ties,
MCMC diagnostics, curved terms, starting points and targets, bridge-sampled
log-likelihoods). Numbers from R (ergm 4.12, scripts in the session's scratch folder);
MCMC estimates are compared within about two standard errors."""

import numpy as np
import pytest

from guess.ergm import Problem, parse, simulate
from tests.test_ergm import FAMILIES, florentine
from tests.test_small_batch import _s, ev

# 40 nodes, 212 ties, simulated by statnet from edges + gwesp(0.6, fixed=TRUE), coef (-3.6, 1.1), seed 7
CUR = ("0-2 0-3 0-7 0-12 0-29 0-34 0-35 0-36 0-39 1-4 1-5 1-9 1-13 1-17 1-19 1-23 1-27 1-32 1-36 1-39 2-4 2-6 2-10 "
       "0-2 0-3 0-7 0-12 0-29 0-34 0-35 0-36 0-39 1-4 1-5 1-9 1-13 1-17 1-19 1-23 1-27 1-32 1-36 1-39 2-4 2-6 "
       "2-10 2-15 2-20 2-29 2-33 3-6 3-11 3-13 3-16 3-19 3-21 3-23 3-25 3-29 3-31 3-36 3-37 4-5 4-12 4-15 4-20 "
       "4-22 4-23 4-24 4-26 4-30 4-31 5-6 5-8 5-15 5-20 5-23 5-25 5-28 5-32 5-33 5-34 5-35 5-36 5-39 6-8 6-13 "
       "6-16 6-17 6-20 6-24 6-31 6-33 6-34 6-35 6-39 7-12 7-17 7-22 7-29 7-37 8-16 8-28 8-30 8-32 8-35 8-39 "
       "9-11 9-12 9-13 9-15 9-19 9-23 9-29 9-33 9-39 11-14 11-17 11-22 11-23 11-24 11-29 11-35 12-14 12-15 "
       "12-18 12-21 12-22 12-23 12-24 12-29 12-35 12-37 13-20 13-22 13-30 13-36 13-39 14-15 14-18 14-19 14-23 "
       "14-29 14-36 15-21 15-23 15-24 15-31 15-32 15-33 16-17 16-19 16-23 16-25 16-27 16-28 16-30 16-31 16-34 "
       "17-19 17-20 17-22 17-24 17-28 17-29 17-33 17-34 17-35 17-38 18-19 18-24 18-26 18-29 18-36 18-39 19-28 "
       "19-32 19-33 19-38 20-22 20-26 20-37 20-38 21-23 21-26 21-27 21-30 21-36 21-37 22-23 22-25 22-26 22-27 "
       "22-28 22-34 22-37 22-39 23-24 23-25 23-31 23-33 23-35 23-37 24-29 24-31 24-33 25-27 25-37 26-29 26-30 "
       "26-35 26-36 27-31 27-39 28-30 28-34 29-33 29-35 29-36 29-37 29-39 30-31 30-32 30-35 30-39 31-32 31-33 "
       "31-39 32-34 33-35 33-39 34-35 34-39 36-37 36-39")


def cur(s):
    code = ["g.clear()", "addNodeField('c', INTEGER, 0)", "addNodeField('ego', BOOLEAN, False)"]
    code += [f"addNode('v{i}', c={i % 3}, ego={i % 5 == 0})" for i in range(40)]
    code += [f"addEdge(v{a}, v{b})" for a, b in (p.split("-") for p in CUR.split())]
    assert s.run("\n".join(code)), s.rec.of("error")


def near(fit, want):
    """Each coefficient within two standard errors (R's) of R's estimate."""
    for name, (est, se) in want.items():
        assert abs(fit.coef[name] - est) < 2 * se, (name, fit.coef[name], est, se)


def _fam(i):
    return FAMILIES[i - 1][0]


# ---- 1. constraints ------------------------------------------------------------------

def test_dyad_masks_match_statnet(tmp_path):
    """Dyad-independent model, dyad-independent constraints: the MPLE over the free dyads
    is the MLE, so the numbers match statnet's exactly."""
    s = _s()
    cur(s)
    M = [[1 if (i + j) % 3 == 0 and i != j else 0 for j in range(40)] for i in range(40)]
    (tmp_path / "m.txt").write_text("\n".join(" ".join(map(str, r)) for r in M))
    assert s.run(f"free3 = readMatrix({str(tmp_path / 'm.txt')!r})"), s.rec.of("error")
    for cons, want in [("blocks(c, levels2=[[0, 1]])", (-0.7741, -0.0785)),
                       ("Dyads(fix=nodematch(c))", (-1.0096, -0.0414)),
                       ("Dyads(vary=~nodematch(c))", (-0.7241, -0.0261)),
                       ("egocentric(ego)", (-0.6599, -0.1441)),
                       ("fixallbut(free3)", (-0.6118, -0.1974))]:
        f = ev(s, f'ergm("edges + nodecov(c)", constraints={cons!r})')
        assert [f.coef["edges"], f.coef["nodecov.c"]] == pytest.approx(want, abs=1e-4), cons
        assert "constraints: " + cons in f.title
    assert not s.run('ergm("edges", constraints="blockdiag(c)")')
    assert "join different c" in s.rec.of("error")[-1]["text"]
    assert not s.run('ergm("edges", constraints="wombat")') and "unknown constraint" in s.rec.of("error")[-1]["text"]


def test_fixed_edges_and_degrees_match_statnet():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + triangle", constraints="edges", seed=1)')
    # statnet: the constraint holds edges constant (reported 0); triangle 0.3365 (0.6041)
    assert f.coef["edges"] == 0 and "hold this statistic constant" in f.notes[0]
    near(f, {"triangle": (0.3365, 0.6041)})
    assert f.loglik is None                              # no likelihood on a constrained space
    assert s.run('fd = ergm("edges + gwesp(0.5, fixed=true) + nodecov(wealth)", constraints="degrees", seed=1)')
    f = ev(s, "fd")
    assert f.coef["edges"] == 0 and f.coef["nodecov.wealth"] == 0     # functions of the degrees
    near(f, {"gwesp.fixed.0.5": (0.0760, 0.3544)})
    before = ev(s, "sorted(n.degree for n in g.nodes)")
    assert s.run("simulateERGM(fd, seed=2)"), s.rec.of("error")
    assert ev(s, "sorted(n.degree for n in g.nodes)") == before


@pytest.mark.parametrize("directed", [False, True])
def test_swap_proposals_keep_counts_and_degrees(directed):
    rng = np.random.default_rng(3)
    n = 15
    A = (rng.random((n, n)) < 0.2).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1)
        A = A + A.T
    terms = parse("edges + triangle", None, list(range(n)), directed)
    for kind in ("edges", "degrees"):
        p = Problem(A, np.ones_like(A, bool), terms, directed, kind)
        B, delta, _ = simulate(p, np.array([0.0, 0.3]), 3000, np.random.default_rng(1))
        assert B.sum() == A.sum() and np.abs(B - A).sum() > 0
        if kind == "degrees":
            assert (B.sum(0) == A.sum(0)).all() and (B.sum(1) == A.sum(1)).all()
        assert np.allclose(p.stats(B) - p.stats(A), delta)


def test_degree_bounds_match_statnet():
    s = _s()
    cur(s)
    f = ev(s, 'ergm("edges + gwesp(0.6)", constraints="bd(maxout=18)", seed=1, loglik=false)')
    near(f, {"edges": (-3.2841, 0.4698), "gwesp.fixed.0.6": (0.9946, 0.2203)})
    p = f.parts[0][1]
    B, _, _ = simulate(p, f.eta, 20000, np.random.default_rng(0))
    assert B.sum(1).max() <= 18
    assert not s.run('ergm("edges", constraints="bd(maxout=5)")') and "bounds" in s.rec.of("error")[-1]["text"]


# ---- 2. offsets ----------------------------------------------------------------------

def test_offsets_match_statnet():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + offset(nodecov(wealth))", offsetCoef=0.01)')
    assert f.coef == pytest.approx({"edges": -2.5398, "offset(nodecov.wealth)": 0.01}, abs=1e-4)
    assert f.se["offset(nodecov.wealth)"] is None and "fixed" in repr(f)
    assert f.loglik == pytest.approx(-51.56111, abs=1e-3) and f.aic == pytest.approx(105.1222, abs=1e-3)
    f = ev(s, 'ergm("offset(edges) + triangle", offsetCoef=[-1.5], seed=1)')
    assert f.coef["offset(edges)"] == -1.5
    near(f, {"triangle": (-0.037, 0.3351)})
    assert f.loglik == pytest.approx(-54.17293, abs=0.4)
    for bad, says in [('ergm("offset(edges) + triangle")', "offsetCoef"),
                      ('ergm("edges", offsetCoef=1)', "has none"),
                      ('ergm("edges + offset(triangle)", offsetCoef="-inf")', "probability 0")]:
        assert not s.run(bad) and says in s.rec.of("error")[-1]["text"], bad


def test_minus_infinity_offset_forbids_a_structure():
    rng = np.random.default_rng(11)                      # a triangle-free network (ties only odd to even)
    n = 24
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if (i - j) % 2 and rng.random() < 0.25]
    s = _s()
    code = ["g.clear()"] + [f"addNode('v{i}')" for i in range(n)] + [f"addEdge(v{a}, v{b})" for a, b in edges]
    assert s.run("\n".join(code)), s.rec.of("error")
    f = ev(s, 'ergm("edges + kstar(2) + offset(triangle)", offsetCoef="-inf", seed=1)')
    near(f, {"edges": (0.5069, 1.4190), "kstar2": (-0.1538, 0.1854)})
    assert f.coef["offset(triangle)"] == -np.inf
    B, _, _ = simulate(f.parts[0][1], f.eta, 20000, np.random.default_rng(0))
    assert np.trace(B @ B @ B) == 0


# ---- 3. missing ties -----------------------------------------------------------------

def _with_missing(s):
    florentine(s)
    code = ["addEdgeField('na', BOOLEAN, False)"]
    for a, b in [(9, 14), (9, 16), (5, 11), (13, 15), (2, 9)]:      # ties set to NA in R
        code.append(f"[e for e in g.edges if {{e.node1.name, e.node2.name}} == {{{_fam(a)!r}, {_fam(b)!r}}}][0].na = True")
    for a, b in [(1, 2), (3, 4)]:                                   # non-ties set to NA
        code.append(f"addEdge({_fam(a)!r}, {_fam(b)!r}).na = True")
    assert s.run("\n".join(code)), s.rec.of("error")


def test_missing_ties_match_statnet():
    s = _s()
    _with_missing(s)
    f = ev(s, 'ergm("edges + nodecov(wealth)", missing=na)')
    assert [f.coef["edges"], f.coef["nodecov.wealth"]] == pytest.approx([-2.5852, 0.0078], abs=1e-4)
    assert f.loglik == pytest.approx(-43.14715, abs=1e-3) and "7 dyads missing" in f.title
    f = ev(s, 'ergm("edges + triangle", missing="na", seed=1)')
    assert "conditional on the observed ties" in f.method
    near(f, {"edges": (-1.8834, 0.3706), "triangle": (-0.0231, 0.8589)})
    f = ev(s, 'ergm("edges + gwesp(0.5)", missing=na, seed=1)')
    near(f, {"edges": (-1.9183, 0.3649), "gwesp.fixed.0.5": (0.0290, 0.3376)})
    # "observed" keeps the missing dyads empty; nodes as the missing ones (non-respondents)
    f = ev(s, 'ergm("edges + nodecov(wealth)", missing=na, constraints="observed")')
    assert f.coef["edges"] == pytest.approx(-2.5852, abs=1e-4)
    f = ev(s, f'ergm("edges + nodecov(wealth)", missing=[v for v in g.nodes if v.name == {_fam(9)!r}])')
    assert "15 dyads missing" in f.title


# ---- 4. diagnostics and GOF ----------------------------------------------------------

def test_mcmc_diagnostics_and_gof_model_rows():
    s = _s()
    florentine(s)
    assert s.run('ft = ergm("edges + triangle", seed=1, samples=300)'), s.rec.of("error")
    f = ev(s, "ft")
    assert f.samples.shape == (1200, 2) and f.statnames == ["edges", "triangle"]   # the last iteration samples 4x
    assert abs(f.samples[:, 0].mean() - 20) < 3          # the sample centres on the observed
    s.rec.clear()
    assert s.run("d = ergmDiagnostics(ft)"), s.rec.of("error")
    rows = ev(s, "d.value if hasattr(d, 'value') else d")
    assert [r["statistic"] for r in rows] == ["edges", "triangle"] and rows[0]["observed"] == 20
    assert all(0 < r["ess"] <= 1200 for r in rows)
    titles = {c["title"] for c in s.rec.of("chart")}
    assert {"MCMC trace: edges", "MCMC density: triangle"} <= titles
    assert s.run("t = ergmGOF(ft, samples=20)"), s.rec.of("error")
    gof = ev(s, "t.value if hasattr(t, 'value') else t")
    assert gof[0]["statistic"] == "model edges" and gof[0]["observed"] == 20
    m = ev(s, 'ergm("edges + nodecov(wealth)")')
    assert m.samples is None
    assert not s.run("ergmDiagnostics(__r)") and "no MCMC sample" in s.rec.of("error")[-1]["text"]


# ---- 5. curved terms -----------------------------------------------------------------

def test_curved_gwesp_matches_statnet():
    s = _s()
    cur(s)
    f = ev(s, 'ergm("edges + gwesp(0.5, fixed=false)", seed=1)')
    assert list(f.coef) == ["edges", "gwesp", "gwesp.decay"] and f.statnames[1] == "esp#1"
    near(f, {"edges": (-3.3367, 0.6693), "gwesp": (1.0474, 0.4926), "gwesp.decay": (0.5673, 0.1900)})
    assert len(f.statnames) == 1 + 30                    # esp#1 .. esp#30 (the cutoff), as statnet


def test_curved_term_options():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + gwesp(0.25, fixed=true) + triangles", estimate="MPLE")')
    assert list(f.coef) == ["edges", "gwesp.fixed.0.25", "triangle"]
    f = ev(s, 'ergm("edges + gwdegree(fixed=false, cutoff=5)", estimate="MPLE")')
    assert list(f.coef) == ["edges", "gwdegree", "gwdegree.decay"] and f.coef["gwdegree.decay"] == 0.5
    assert f.parts[0][1].k == 6
    assert not s.run('ergm("edges + offset(gwesp(fixed=false))", offsetCoef=1)')
    assert "fixed=true" in s.rec.of("error")[-1]["text"]


# ---- 6. starting points, targets, progress -------------------------------------------

def test_init_target_cd_and_verbose():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + triangle", target=[25, 4], seed=1)')
    near(f, {"edges": (-1.1846, 0.3660), "triangle": (-0.2520, 0.5735)})
    assert f.loglik == pytest.approx(-61.26905, abs=0.5)      # statnet: the likelihood of the target
    s.rec.clear()
    f = ev(s, 'ergm("edges + triangle", init="CD", seed=1, verbose=true)')
    assert "contrastive divergence" in f.method
    near(f, {"edges": (-1.6913, 0.3219), "triangle": (0.1808, 0.5567)})
    said = " ".join(str(m) for m in s.rec.msgs)
    assert "iteration 1: distance" in said and "contrastive divergence 1" in said
    f = ev(s, 'ergm("edges + triangle", init={"edges": -1.5, "triangle": 0.1}, seed=1)')
    near(f, {"edges": (-1.6913, 0.3219), "triangle": (0.1808, 0.5567)})
    assert not s.run('ergm("edges + triangle", init=[1])') and "2 values" in s.rec.of("error")[-1]["text"]


# ---- 7. log-likelihood by bridge sampling --------------------------------------------

def test_bridge_sampled_loglik_matches_statnet():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + triangle", seed=1)')
    assert f.loglik == pytest.approx(-54.03204, abs=0.3)
    assert f.aic == pytest.approx(112.0641, abs=0.6) and f.bic == pytest.approx(117.6391, abs=0.6)
    assert "BIC" in repr(f)
    s = _s()
    cur(s)
    f = ev(s, 'ergm("edges + gwesp(0.6)", seed=1)')
    assert f.loglik == pytest.approx(-442.5644, abs=0.6)
    assert ev(s, 'ergm("edges + gwesp(0.6)", seed=1, loglik=false)').loglik is None


def test_sampler_defaults_follow_statnet():
    # 50 toggles between draws on Lazega gave lag-1 autocorrelation 0.98 and a gof far from the fit (SAND 6.11)
    s = _s()
    florentine(s)
    assert s.run('f1 = ergm("edges + triangle", seed=1)'), s.rec.of("error")
    got = ev(s, "f1").mcmc
    assert got == (500, 1024, 16384)


def test_gof_distances_count_pairs_once_and_anova():
    import math
    s = _s()
    florentine(s)
    assert s.run('fe = ergm("edges + triangle", seed=1)\nt = ergmGOF(fe, samples=20)'), s.rec.of("error")
    rows = ev(s, "t.value if hasattr(t, 'value') else t")
    dist = {r["statistic"]: r["observed"] for r in rows if r["statistic"].startswith("distance")}
    assert dist["distance 1"] == 20 and sum(dist.values()) == 16 * 15 // 2      # each undirected pair once
    # anova of a dyad-independent fit: exact, so its deviance is the Bernoulli one in closed form
    assert s.run('m0 = ergm("edges")\na = anova(m0)'), s.rec.of("error")
    a = list(ev(s, "a"))
    null, ll = 120 * math.log(2), 20 * math.log(20 / 120) + 100 * math.log(100 / 120)
    assert a[0]["resid_deviance"] == pytest.approx(2 * null, abs=0.01) and a[0]["resid_df"] == 120
    assert a[1]["df"] == 1 and a[1]["resid_deviance"] == pytest.approx(-2 * ll, abs=0.01)
    assert a[1]["deviance"] == pytest.approx(2 * null + 2 * ll, abs=0.01) and a[1]["p"] < 1e-10
    assert s.run("b = anova(m0, fe)"), s.rec.of("error")
    assert [r["model"] for r in ev(s, "b")] == ["NULL", "model 1", "model 2"]
