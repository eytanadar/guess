"""statnet plan step 3: valued ERGMs (counts; Krivitsky 2012). Statistics from R
(ergm 4.12, ergm.count 4.1.3, scripts in the session's scratch folder); MCMC
estimates are compared within about two standard errors."""

import math
from pathlib import Path

import numpy as np
import pytest

from guess.ergm import ValuedProblem, parse, read_reference, simulate
from guess.model import GuessError
from tests.test_small_batch import _s, ev

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"   # absolute: other tests change the directory

VD = """0 0 2 0 1 1 0
2 0 2 0 2 3 1
1 1 0 0 1 0 1
1 1 2 0 1 1 0
1 1 3 2 0 0 0
1 1 0 1 1 0 0
0 1 0 3 0 2 0"""
VU = """0 1 0 2 0 3 0
1 0 2 2 2 2 1
0 2 0 3 2 0 2
2 2 3 0 2 1 2
0 2 2 2 0 1 0
3 2 0 1 1 0 1
0 1 2 2 0 1 0"""
G = ["a", "b", "a", "c", "b", "a", "c"]
X = [1.5, 2, 0, 3, 1, 2.5, 4]
NODES = [f"n{i}" for i in range(1, 8)]
EDGECOV = np.array([[(i + 7 * j + 1) % 3 for j in range(7)] for i in range(7)], float)   # R: matrix(1:49 %% 3, 7)


def _mat(text):
    return np.array([[float(x) for x in row.split()] for row in text.splitlines()])


def _terms(formula, directed):
    def values(name, numeric):
        return np.array(X) if numeric else list(G)
    return parse(formula, None, NODES, directed, values=values, relation=lambda x, attr: EDGECOV, valued=True)


def _stats(formula, directed):
    Y = _mat(VD if directed else VU)
    return dict(zip([n for t in _terms(formula, directed) for n in t.names],
                    np.concatenate([t.stat(Y, directed) for t in _terms(formula, directed)])))


DIRECTED = ("sum + nonzero + atleast(2) + atmost(1) + greaterthan(1) + equalto(2) + equalto(2, tolerance=1) + "
            "ininterval(1, 3) + ininterval(1, 3, open=[false, true]) + CMP + sum(pow=0.5) + mutual + "
            "mutual(form='nabsdiff') + mutual(form='product') + mutual(form='geometric') + transitiveweights + "
            "transitiveweights('geomean', 'sum', 'geomean') + cyclicalweights + nodeocovar + nodeicovar + "
            "nodematch(g) + nodematch(g, form='nonzero') + nodematch(g, diff=true) + nodefactor(g) + "
            "nodeofactor(g, form='nonzero') + nodecov(x) + absdiff(x) + nodemix(g) + B(edges + mutual) + "
            "edgecov(m) + edgecov(m, form='nonzero') + nodeicov(x) + sender + receiver(form='nonzero')")
R_DIRECTED = {
    "sum": 41, "nonzero": 28, "atleast.2": 10, "atmost.1": 32, "greaterthan.1": 10, "equalto.2.pm.0": 7,
    "equalto.2.pm.1": 28, "ininterval(1,3)": 7, "ininterval[1,3)": 25, "CMP": 10.22731, "sum0.5": 33.09565,
    "mutual.min": 10, "mutual.nabsdiff": -21, "mutual.product": 18, "mutual.geom.mean": 13.12096,
    "transitiveweights.min.max.min": 28, "transitiveweights.geomean.sum.geomean": 53.45756,
    "cyclicalweights.min.max.min": 26, "nodeocovar": 39.2, "nodeicovar": 38.8, "nodematch.sum.g": 11,
    "nodematch.nonzero.g": 7, "nodematch.sum.g.a": 5, "nodematch.sum.g.b": 3, "nodematch.sum.g.c": 3,
    "nodefactor.sum.g.b": 28, "nodefactor.sum.g.c": 20, "nodeofactor.nonzero.g.b": 9,
    "nodeofactor.nonzero.g.c": 8, "nodecov.sum.x": 153.5, "absdiff.sum.x": 54.5, "mix.g.b.a": 11, "mix.g.c.a": 6,
    "mix.g.a.b": 5, "mix.g.b.b": 3, "mix.g.c.b": 3, "mix.g.a.c": 2, "mix.g.b.c": 3, "mix.g.c.c": 3,
    "B(nonzero)~edges": 28, "B(nonzero)~mutual": 10, "edgecov.sum.m": 36, "edgecov.nonzero.m": 25,
    "nodeicov.sum.x": 68.5, **{f"sender.sum{n}": v for n, v in zip(NODES[1:], [10, 4, 6, 7, 4, 6])},
    **{f"receiver.nonzero{n}": v for n, v in zip(NODES[1:], [5, 4, 3, 5, 4, 2])}}
UNDIRECTED = ("sum + nonzero + atleast(2) + CMP + transitiveweights + transitiveweights('geomean', 'sum', 'geomean') "
              "+ transitiveweights('min', 'sum', 'min') + nodecovar + nodematch(g) + nodefactor(g) + nodecov(x) + "
              "B(edges + triangle)")
R_UNDIRECTED = {
    "sum": 29, "nonzero": 16, "atleast.2": 11, "CMP": 9.821844, "transitiveweights.min.max.min": 24,
    "transitiveweights.geomean.sum.geomean": 46.730241, "transitiveweights.min.sum.min": 28, "nodecovar": 39.2,
    "nodematch.sum.g": 7, "nodefactor.sum.g.b": 17, "nodefactor.sum.g.c": 18, "nodecov.sum.x": 116,
    "B(nonzero)~edges": 16, "B(nonzero)~triangle": 15}


@pytest.mark.parametrize("formula,directed,want", [(DIRECTED, True, R_DIRECTED), (UNDIRECTED, False, R_UNDIRECTED)])
def test_statistics_match_statnet(formula, directed, want):
    got = _stats(formula, directed)
    assert set(got) == set(want)
    for k, v in want.items():
        assert got[k] == pytest.approx(v, abs=1e-4), k


def test_covar_options_match_statnet():
    got = [v for f in ("nodeocovar(center=true, transform='sqrt')", "nodeocovar(center=true)",
                       "nodeocovar(transform='sqrt')", "nodeicovar(center=true)") for v in _stats(f, True).values()]
    assert got == pytest.approx([-1.2206064, -0.8238095, 24.8584859, -1.2238095], abs=1e-6)
    got = [v for f in ("nodecovar(center=true, transform='sqrt')", "nodecovar(center=true)",
                       "nodecovar(transform='sqrt')") for v in _stats(f, False).values()]
    assert got == pytest.approx([-0.1392885, -0.8476190, 21.2465147], abs=1e-6)


@pytest.mark.parametrize("formula,directed", [
    (DIRECTED + " + nodeocovar(center=true, transform='sqrt') + nodeicovar(center=true)", True),
    (UNDIRECTED + " + nodecovar(center=true, transform='sqrt') + transitiveweights('min', 'sum', 'geomean')", False)])
def test_change_statistics_match_brute_force(formula, directed):
    rng = np.random.default_rng(1)
    terms = _terms(formula, directed)
    Y = _mat(VD if directed else VU)
    full = lambda Z: np.concatenate([t.stat(Z, directed) for t in terms])   # noqa: E731
    for _ in range(60):
        i, j = rng.choice(7, 2, replace=False)
        v = float(rng.integers(0, 5))
        ch = np.concatenate([t.change(Y, i, j, v, directed) for t in terms])
        Z = Y.copy()
        Z[i, j] = v
        if not directed:
            Z[j, i] = v
        assert ch == pytest.approx(full(Z) - full(Y), abs=1e-9)
        Y = Z


@pytest.mark.parametrize("ref,theta,mean,var", [("Poisson", math.log(2), 2, 2), ("Binomial(3)", 0.0, 1.5, 0.75),
                                                ("Geometric", math.log(0.5), 1, 2), ("DiscUnif(1, 4)", 0.0, 2.5, 1.25)])
def test_sampler_draws_the_reference_distribution(ref, theta, mean, var):
    """With sum alone each dyad's value is the reference tilted by e^(theta y)."""
    n = 12
    terms = _terms("sum", True)
    r = read_reference(ref)
    Y = np.full((n, n), float(r.lo))
    np.fill_diagonal(Y, 0)
    p = ValuedProblem(Y, np.ones((n, n), bool), terms, True, r)
    rng = np.random.default_rng(0)
    A, _, _ = simulate(p, [theta], 5000, rng)
    vals = []
    for _ in range(300):
        A, _, _ = simulate(p, [theta], 300, rng, start=A)
        vals.append(A[~np.eye(n, dtype=bool)])
    vals = np.concatenate(vals)
    assert vals.mean() == pytest.approx(mean, abs=0.08)
    assert vals.var() == pytest.approx(var, rel=0.1)


def karate(s):
    assert s.run(f"makeFromGDF({str(DATA / 'karate.gdf')!r})"), s.rec.of("error")


def test_poisson_sum_recovers_log_mean():
    s = _s()
    karate(s)
    fit = ev(s, 'ergm("sum", response="weight", seed=1, samples=200, loglik=false)')
    exact = math.log(231 / 561)                   # 231 contexts over 561 pairs of the 34 members
    assert abs(fit.coef["sum"] - exact) < 2 * fit.se["sum"]
    assert fit.se["sum"] == pytest.approx(1 / math.sqrt(231), rel=0.3)
    assert "Poisson reference" in fit.method


def test_fit_matches_statnet_on_karate():
    """R: ergm(zach-like ~ sum + nonzero + nodematch("club"), response="w", reference=~Poisson):
    0.3471 (0.1653), -4.1624 (0.2516), 0.7640 (0.1415); log-likelihood 388.4 (relative to theta = 0)."""
    s = _s()
    karate(s)
    fit = ev(s, 'ergm("sum + nonzero + nodematch(club)", response="weight", seed=1)')
    for name, (est, se) in {"sum": (0.3471, 0.1653), "nonzero": (-4.1624, 0.2516),
                            "nodematch.sum.club": (0.7640, 0.1415)}.items():
        assert abs(fit.coef[name] - est) < 2 * se, (name, fit.coef[name])
        assert fit.se[name] == pytest.approx(se, rel=0.35)
    assert fit.loglik == pytest.approx(388.4, abs=15)


def test_binomial_fit_matches_statnet_on_sampson():
    """R: ergm(samplike ~ sum + nodematch("group", diff=TRUE, form="sum"), response="nominations",
    reference=~Binomial(3)): -2.6904 (0.1667), 2.2433 (0.2634), 2.9435 (0.3773), 2.5584 (0.2362);
    log-likelihood 293.6."""
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'sampson.gdf')!r})"), s.rec.of("error")
    fit = ev(s, 'ergm("sum + nodematch(group, diff=true, form=\'sum\')", response="nominations", '
                'reference="Binomial(3)", seed=1)')
    for name, (est, se) in {"sum": (-2.6904, 0.1667), "nodematch.sum.group.Loyal": (2.2433, 0.2634),
                            "nodematch.sum.group.Outcasts": (2.9435, 0.3773),
                            "nodematch.sum.group.Turks": (2.5584, 0.2362)}.items():
        assert abs(fit.coef[name] - est) < 2 * se, (name, fit.coef[name])
    assert fit.loglik == pytest.approx(293.6, abs=15)


def test_fit_recovers_simulated_parameters_and_gof_simulate_run():
    n, true = 24, [0.2, -1.5, 0.8]
    grp = [i % 2 for i in range(n)]
    terms = parse("sum + nonzero + nodematch(grp)", None, list(range(n)), False,
                  values=lambda name, numeric: list(grp), valued=True)
    p = ValuedProblem(np.zeros((n, n)), np.ones((n, n), bool), terms, False, read_reference("Poisson"))
    Y, _, _ = simulate(p, true, 60000, np.random.default_rng(5))
    s = _s()
    code = ["g.clear()", "addNodeField('grp', INTEGER, 0)", "addEdgeField('w', INTEGER, 0)"]
    code += [f"addNode('v{i}', grp={grp[i]})" for i in range(n)]
    code += [f"addEdge(v{i}, v{j}, w={int(Y[i, j])})" for i in range(n) for j in range(i + 1, n) if Y[i, j]]
    assert s.run("\n".join(code)), s.rec.of("error")
    fit = ev(s, 'ergm("sum + nonzero + nodematch(grp)", response="w", seed=2, loglik=false)')
    for name, t in zip(fit.names, true):
        assert abs(fit.coef[name] - t) < 3 * fit.se[name], (name, fit.coef[name], fit.se[name])
    assert s.run("__f = __r\n__t = ergmGOF(__f, samples=20)"), s.rec.of("error")
    stats = [r["statistic"] for r in s.ns["__t"].value]
    assert "model sum" in stats and "model nonzero" in stats and any(x.startswith("degree") for x in stats)
    assert s.run("simulateERGM(__f, seed=3)"), s.rec.of("error")
    vals = [e.w for e in s.graph._edges_list()]
    assert all(v > 0 for v in vals) and abs(sum(vals) - Y.sum() / 2) < 0.5 * Y.sum() / 2


def test_valued_errors_and_binary_unchanged():
    s = _s()
    karate(s)
    for code, msg in [('ergm("sum + triangle", response="weight")', "B(triangle)"),
                      ('ergm("sum")', "response="),
                      ('ergm("edges", reference="Poisson")', "valued models"),
                      ('ergm("sum", response="weight", reference="Binomial(3)")', "whole numbers from 0 to 3"),
                      ('ergm("sum", response="weight", reference="Normal")', "reference should be"),
                      ('ergm("sum", response="weight", estimate="MPLE")', "pseudo-likelihood"),
                      ('ergm("sum", response="weight", constraints="edges")', "fix dyads"),
                      ('ergm("B(edges)")', "valued models")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["text"], (code, s.rec.of("error")[-1])
    with pytest.raises(GuessError):
        read_reference("Binomial(0)")


def test_poisson_with_linear_terms_is_a_glm():
    # counts in the hundreds of thousands used to be tabulated value by value (4 GB on the SAND call data);
    # R: glm(y ~ I(xi + xj), family = poisson) on the same dyads
    s = _s()
    assert s.run('makeSample("lesmis")\nNode.x1 = 0.0\nfor n in g.nodes: n.x1 = len(n.getNeighbors()) / 10.0\n'
                 'Edge.big = 0\nfor e in g.edges: e.big = int(e.weight * 20000)\n'
                 'fit = ergm("sum + nodecov(x1)", response="big", reference="Poisson")')
    f = s.ns["fit"]
    assert f.coef["sum"] == pytest.approx(6.691220427, abs=1e-8)
    assert f.coef["nodecov.sum.x1"] == pytest.approx(1.025112301, abs=1e-8)
    assert f.se["sum"] == pytest.approx(0.00052118, rel=1e-4)
    assert f.deviance == pytest.approx(65179940, rel=1e-7)
    assert "AIC 65183131" in f.notes[0]
    first = f.fitted[0]
    assert len(f.fitted) == 77 * 76 // 2 and first["fitted"] == pytest.approx(2487.029, abs=1e-3)
    assert first["residual"] == pytest.approx(219.9086, abs=1e-3)
    # R: m$null.deviance, m$df.null, m$df.residual, logLik(m), AIC(m); anova(m): NULL 2925 93379801, x 1 28199861
    assert f.null_deviance == pytest.approx(93379800.5743, rel=1e-9) and (f.df_null, f.df_residual) == (2925, 2924)
    assert f.glm_loglik == pytest.approx(-32591563.7104, rel=1e-9) and f.glm_aic == pytest.approx(65183131.4207, rel=1e-9)
    null, model = list(s.ns["anova"](f))
    assert (null["resid_df"], null["resid_deviance"]) == (2925, pytest.approx(93379800.57))
    assert (model["df"], model["deviance"], model["resid_deviance"]) == (1, pytest.approx(28199860.63), pytest.approx(65179939.95))
