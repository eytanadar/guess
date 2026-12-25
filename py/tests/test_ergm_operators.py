"""ergm's operator terms (MODEL_DSL_PLAN step 6, workshop gap 10): F, S, Symmetrize,
interactions a:b and a*b, Sum, and covariate expressions nodecov(wealth^2). R numbers:
ergm 4.12 on samplike and flomarriage (the repo's florentine lacks Pucci, an isolate)."""
from pathlib import Path

import numpy as np
import pytest

from guess import compiler
from guess import ergm as E
from guess.ergm import read_formula
from tests.test_small_batch import _s, ev

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


@pytest.fixture(scope="module")
def s():
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'sampson.gdf')!r})"), s.rec.of("error")
    return s


@pytest.fixture(scope="module")
def flo():
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'florentine.gdf')!r})"), s.rec.of("error")
    return s


def test_workshop_statistics_match_r(s):
    st = ev(s, 'ergmStats(\'nodematch(group, diff=true, levels="Turks") + F(~nodematch(group), '
               '~nodefactor(group, levels="Turks")) + F(edges, nodefactor(group, levels="Turks") == 2) '
               '+ F(~edges, ~!nodefactor(~group != "Turks")) + ttriple + F(ttriple, nodefactor(cloisterville) == 0) '
               '+ Symmetrize(edges, "strong") + Symmetrize(edges, "weak") + Symmetrize(edges + triangle, "upper") '
               '+ Symmetrize(edges + triangle, "lower") + S(edges + mutual, group == "Turks") '
               '+ S(cycle(4), group != "Turks", group == "Turks") '
               '+ Symmetrize(S(cycle(4), group != "Turks", group == "Turks"), "weak") '
               '+ S(edges + mutual, cloisterville) + Sum(edges + mutual, "EdgesAndMutual")\')')
    assert list(st.values()) == [30, 30, 30, 30, 154, 12, 28, 60, 36, 9, 52, 49, 30, 11, 3, 5, 12, 5, 116]
    assert "Symmetrize(weak)~S(group != 'Turks', group == 'Turks')~cycle4" in st
    st = ev(s, 'ergmStats(nodeofactor(group):nodeifactor(group, levels=-1) '
               '+ F(gwesp(0.5), nodeofactor(group, levels="Loyal")) + F(triangle, not nodematch(group)))')
    assert list(st)[:2] == ["nodeofactor.group.Outcasts:nodeifactor.group.Outcasts",
                            "nodeofactor.group.Turks:nodeifactor.group.Outcasts"]      # a's levels vary fastest, as R
    assert list(st.values()) == pytest.approx([10, 1, 7, 30, 23.302573, 0])


def test_interactions_and_expressions_match_r(flo):
    st = ev(flo, 'ergmStats("nodecov(wealth):nodecov(wealth) + nodecov(~wealth^2) + nodefactor(wealth > 50)")')
    assert st == {"nodecov.wealth:nodecov.wealth": 284058, "nodecov.wealth ^ 2": 187814,
                  "nodefactor.wealth > 50.True": 12}
    assert ev(flo, "ergmStats(nodecov(wealth**2))") == {"nodecov.wealth ** 2": 187814}


def test_fits_match_r(s, flo):
    # dyad-independent: the MLE is a logistic regression (R: ergm 4.12)
    c = ev(flo, "ergm(edges + nodecov(wealth) + nodecov(wealth^2) + F(edges, absdiff(wealth) < 20))").coef
    assert list(c.values()) == pytest.approx([-2.0792738, 0.0214307, -0.0001156804, -2.1849496], rel=1e-5)
    c = ev(s, "ergm(edges + nodeofactor(group):nodeifactor(group, levels=-1))").coef
    assert list(c.values()) == pytest.approx([-1.3609766, 2.9704145, -1.9348603, 0.2623643, 2.2772673], rel=1e-5)
    # MPLE with dyad-dependent operators
    c = ev(s, 'ergm(edges + mutual + Symmetrize(edges, "upper") + S(edges, group != "Turks", group == "Turks"), '
              'estimate="MPLE")').coef
    assert list(c.values()) == pytest.approx([-1.4444769, 2.6845553, -1.1039699, 0.2757682], rel=1e-5)
    c = ev(s, 'ergm(edges + F(ttriple, nodefactor(cloisterville) == 0), estimate="MPLE")').coef
    assert list(c.values()) == pytest.approx([-0.8811001, -0.05982169], rel=1e-5)
    # MCMC MLE, the workshop's model (R, seed 123: -2.036, 2.419, 2.721, -2.058; se .22 .47 .79 1.13)
    c = ev(s, 'ergm(edges + mutual + S(edges + mutual, group == "Turks"))').coef
    assert list(c.values()) == pytest.approx([-2.036, 2.419, 2.721, -2.058], abs=0.25)


@pytest.mark.parametrize("directed", [True, False])
def test_change_statistics_are_differences_of_statistics(directed):
    rng = np.random.default_rng(3)
    n = 10
    A = (rng.random((n, n)) < 0.3).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1) + np.triu(A, 1).T
    g = rng.integers(0, 3, n).astype(float)
    vals = lambda name, numeric: g if numeric else list(g)      # noqa: E731
    forms = ['F(triangle + kstar(2), absdiff(x) < 1)', 'F(edges + gwesp(0.5), not nodematch(x))',
             'S(triangle + isolates, x > 0)', 'S(cycle(4) + edges, x == 0, x == 2)', 'Sum(triangle + edges, "t", weights=[2, 1])',
             'nodecov(x):nodematch(x)']
    if directed:
        forms = [f.replace("kstar(2)", "ostar(2)").replace(" + isolates", "") for f in forms] + [
            'Symmetrize(triangle + kstar(2), "weak")', 'Symmetrize(triangle, "strong")',
            'Symmetrize(kstar(2) + edges, "upper")', 'Symmetrize(gwesp(0.5), "lower")', 'S(mutual + ttriple, x > 0)']
    for f in forms:
        P = E.Problem(A, np.ones_like(A, bool), E.parse(f, None, list(range(n)), directed, values=vals), directed)
        D = P.change_all(A)
        for i in range(n):
            for j in range(n):
                if i == j or (not directed and i > j):
                    continue
                B = A.copy()
                B[i, j] = 0
                if not directed:
                    B[j, i] = 0
                B1 = B.copy()
                B1[i, j] = 1
                if not directed:
                    B1[j, i] = 1
                want = P.stats(B1) - P.stats(B)
                assert P.change_one(B, i, j) == pytest.approx(want), (f, i, j)
                assert D[i, j] == pytest.approx(want), (f, i, j)


def test_filter_is_the_term_on_the_filtered_network(s):
    # F(triangle, filter) = triangle on the ties the filter passes, by hand
    st = ev(s, "ergmStats(F(ttriple + edges, nodematch(group)))")
    assert st["F(nodematch(group))~edges"] == ev(s, "ergmStats(nodematch(group))")["nodematch.group"]
    groups = ev(s, "[n.group for n in g.nodes]")
    names = ev(s, "[n.name for n in g.nodes]")
    ix = {v: k for k, v in enumerate(names)}
    A = np.zeros((18, 18))
    for a, b in ev(s, "[(e._n1.name, e._n2.name) for e in g.edges]"):
        if groups[ix[a]] == groups[ix[b]]:
            A[ix[a], ix[b]] = 1
    assert st["F(nodematch(group))~ttriple"] == np.trace(A @ A @ A.T)


def test_strings_and_objects_are_the_same(s):
    pairs = [('F(edges, nodefactor(group, levels="Turks") == 2)', None),
             ('F(edges, not nodefactor(group != "Turks"))', 'F(~edges, ~!nodefactor(~group != "Turks"))'),
             ("nodeofactor(group):nodeifactor(group, levels=-1)", None),
             ("edges + nodeofactor(group)*nodeifactor(group)",
              "edges + nodeofactor(group) + nodeifactor(group) + nodeofactor(group):nodeifactor(group)"),
             ('S(cycle(4), group != "Turks", group == "Turks")', None),
             ("Symmetrize(absdiff(nominations), strong)", 'Symmetrize(~absdiff(nominations), strong)'),
             ('Sum(edges + mutual, "EM", weights=[1, 2])', None),
             ("offset(F(edges, absdiff(nominations) < 1)) + nodecov(nominations^2)", None)]
    for code, text in pairs:
        obj = ev(s, f"model({code})")
        assert obj == read_formula(text or code) == read_formula(repr(obj)), code
    assert "**" in compiler.to_python("ergm(nodecov(a):nodecov(b))")
    assert ev(s, "{1: 2}[1]") == 2 and ev(s, "[1, 2, 3][0:2]") == [1, 2]             # : outside models unchanged
    assert ev(s, "model(gwesp((lambda q: q / 4)(2)) + edgecov({1: [[0]]}[1]))") is not None
    assert ev(s, "model(gwesp([2, 4][0] / 4))") == read_formula("gwesp(0.5)")         # arithmetic on values is code


def test_operators_under_tergm_and_simulation():
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / 'sampson.gdf')!r})\nsaveState('all')\n"
                 "for k in [1, 2, 3]:\n    loadState('all')\n    remove(eval('like%d' % k) == false)\n"
                 "    saveState('w%d' % k)"), s.rec.of("error")
    assert ev(s, 'simulateERGM(edges + F(edges, nodematch(group)) + Symmetrize(edges, "weak"), '
                 'coef=[-2, 1, 0.5], count=3, seed=1)') is not None
    assert ev(s, 'ergmGOF(ergm(edges + S(edges, group == "Turks")), samples=5)') is not None
    fit = ev(s, "tergm(Form(edges + F(edges, nodematch(group))) + Persist(edges), ['w1', 'w2', 'w3'])")
    assert "Form~F(nodematch(group))~edges" in fit.coef


def test_errors(s):
    for f, msg in [("nodematch(group):mutual", "dyad-independent"), ("F(edges, nodefactor(group))", "one statistic"),
                   ('Symmetrize(edges, "sideways")', "rules"), ("nodematch(group) == 1", "filter"),
                   ('S(edges, group == "Turks", group != "Loyal")', "share none")]:
        s.rec.clear()
        s.run(f"ergmStats({f!r})")
        assert any(msg in e["text"] for e in s.rec.of("error")), (f, s.rec.of("error"))


def test_degree_counts_are_absolute(s):
    # R: summary(samplike ~ edges + idegree(0) + odegree(3) + idegrange(0, 2)) = 88, 0, 1, 0
    st = ev(s, 'ergmStats(edges + idegree(0) + odegree(3) + idegrange(0, 2) + S(idegree(0), group == "Turks"))')
    assert list(st.values()) == [88, 0, 1, 0, 0]
    t = _s()
    assert t.run(f"makeFromGDF({str(DATA / 'florentine.gdf')!r})\naddNode('Pucci', wealth=3);"), t.rec.of("error")
    assert ev(t, "ergmStats(edges + isolates + degree(1))") == {"edges": 20, "isolates": 1, "degree1": 4}
