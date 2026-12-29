import math
import random

import pytest

from guess import Session
from tests.test_gython import Recorder
from tests.test_linked_output import SAMPLE


def _s(code=None):
    s = Session(Recorder())
    if code:
        assert s.run(code)
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}")
    return s.ns["__v"]


def _graph(s, pairs, values=None, field="val", directed=False):
    names = sorted({n for p in pairs for n in p} | set(values or {}))
    for n in names:
        s.run(f"addNode({n!r})")
    for a, b in pairs:
        s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")
    if values:
        typ = "DOUBLE" if isinstance(next(iter(values.values())), float) else "VARCHAR"
        s.run(f"addNodeField({field!r}, {typ}, None)")
        for n, v in values.items():
            s.run(f"{n}.{field} = {v!r}")


def _grouped(seed=1, n=30):
    """A graph whose ties fall mostly within two groups g."""
    rng = random.Random(seed)
    s = _s()
    grp = {f"n{i}": "a" if i < n // 2 else "b" for i in range(n)}
    pairs = [(a, b) for i, a in enumerate(grp) for b in list(grp)[i + 1:]
             if rng.random() < (0.4 if grp[a] == grp[b] else 0.05)]
    _graph(s, pairs, grp, "team")
    return s


def test_qap_correlation_identical_and_independent():
    s = _s(f"makeFromGDF({str(SAMPLE)!r})")
    out = val(s, "qapCorrelation(freq, freq, permutations=99)")
    assert out["r"] == 1.0 and out["p"] == 0.02 and out["permutations"] == 99
    rng = random.Random(3)                    # a random grouping has nothing to do with the ties
    f = s.graph.addNodeField("noise", "VARCHAR", None)
    for n in s.graph._nodes_list():
        f.set(n, rng.choice("abc"))
    out = val(s, "qapCorrelation(freq, (noise, 'same'), permutations=200)")
    assert out["p"] > 0.05
    # the same seed gives the same p
    assert val(s, "qapCorrelation(freq, (noise, 'same'), permutations=200)") == out


def test_qap_regression_matches_group_means_and_odds():
    s = _grouped()
    out = val(s, "qapRegression('edges', [(team, 'same')], permutations=200)")
    nodes = s.graph._nodes_list()
    tied = {frozenset((e._n1, e._n2)) for e in s.graph._edges_list()}
    within, across = [], []
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            (within if a.team == b.team else across).append(frozenset((a, b)) in tied)
    p1, p0 = sum(within) / len(within), sum(across) / len(across)
    c = out["coefficients"]["same team"]
    assert c["coef"] == pytest.approx(p1 - p0, abs=1e-4)
    assert c["p"] < 0.01 and out["dyads"] == len(within) + len(across)
    lg = val(s, "qapRegression('edges', [(team, 'same')], permutations=50, logistic=true)")
    odds = (p1 / (1 - p1)) / (p0 / (1 - p0))
    assert lg["coefficients"]["same team"]["coef"] == pytest.approx(math.log(odds), abs=1e-3)
    assert lg["coefficients"]["same team"]["oddsRatio"] == pytest.approx(odds, rel=1e-3)
    y = val(s, "qapRegression('edges', [(team, 'same')], permutations=50, method='y')")
    assert y["coefficients"]["same team"]["coef"] == c["coef"]


def test_qap_errors():
    s = _grouped()
    assert not s.run("qapRegression('edges', [(team, 'sender')])")       # undirected ties
    assert not s.run("qapCorrelation('edges', (team, 'nearby'))")
    assert not s.run("qapRegression('edges', [(team, 'same'), (team, 'same')])")


def test_permutation_test_matches_measures():
    s = _s(f"makeFromGDF({str(SAMPLE)!r})")
    for m, expr in (("eiIndex", "eiIndex(dept)['overall']"), ("assortativity", "assortativity(dept)"),
                    ("modularity", "modularity(dept)")):
        out = val(s, f"permutationTest({m!r}, dept, permutations=99)")
        assert out["observed"] == pytest.approx(val(s, expr), abs=1e-4)
        assert out["p"] == 0.02
        lo, hi = out["range95"]
        assert lo <= out["nullMean"] <= hi
    assert not s.run("permutationTest('density', dept)")


def test_node_level_tests():
    s = _s()
    vals = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 11.0, "e": 12.0, "f": 13.0}
    _graph(s, [("a", "b"), ("d", "e")], vals, "score")
    s.run("addNodeField('grp', VARCHAR, None)")
    for n in "abc":
        s.run(f"{n}.grp = 'lo'")
    for n in "def":
        s.run(f"{n}.grp = 'hi'")
    t = val(s, "nodeTTest(score, grp)")
    assert t["means"] == {"hi": 12.0, "lo": 2.0} and t["difference"] == 10.0
    assert t["p"] == pytest.approx(0.1, abs=0.04)          # 2 of the 20 splits are this extreme
    a = val(s, "nodeAnova(score, grp)")
    assert a["F"] == pytest.approx(150.0) and a["r2"] == pytest.approx(150 / 154, abs=1e-4)
    r = val(s, "nodeRegression(score, [degree])")
    assert set(r["coefficients"]) == {"intercept", "degree"}
    assert not s.run("nodeAnova(score, name)")                   # as many groups as nodes


def test_morans_i_and_gearys_c_by_hand():
    s = _s()
    _graph(s, [("a", "b"), ("c", "d")], {"a": 1.0, "b": 1.0, "c": 3.0, "d": 3.0})
    out = val(s, "autocorrelation(val, permutations=50)")
    assert out["moran"]["observed"] == 1.0 and out["geary"]["observed"] == 0.0
    assert out["moran"]["expected"] == pytest.approx(-1 / 3, abs=1e-4)
    s = _s()
    _graph(s, [("a", "b"), ("b", "c"), ("c", "d")], {"a": 1.0, "b": 3.0, "c": 1.0, "d": 3.0})
    out = val(s, "autocorrelation(val, permutations=50)")
    assert out["moran"]["observed"] == -1.0 and out["geary"]["observed"] == 1.5


def test_join_counts_and_block_density():
    s = _s()
    _graph(s, [("a", "b"), ("c", "d"), ("a", "c")], {"a": "r", "b": "r", "c": "s", "d": "s"})
    rows = {(r["value1"], r["value2"]): r for r in val(s, "joinCounts(val, permutations=50)").value}
    # 3 ties over 6 pairs: 1 of 6 pairs is r-r, 1 is s-s, 4 are r-s
    assert rows["r", "r"]["observed"] == 1 and rows["r", "r"]["expected"] == 0.5
    assert rows["r", "s"]["observed"] == 1 and rows["r", "s"]["expected"] == 2.0
    out = val(s, "blockDensity(val, permutations=50)")
    assert out["density"]["r"]["r"] == 1.0 and out["density"]["r"]["s"] == 0.25
    assert out["within"] == 1.0 and out["between"] == 0.25 and out["expected"] == 0.5
    assert out["difference"] == 0.75
    assert val(s, "blockDensity(val, permutations=50)") == out


# sklearn LogisticRegression(tol=1e-12, max_iter=10000).fit(X, y) with X the 0/1 tags a, b, c:
# coef_ rows x, y, z: [0.851818, -0.146153, -0.705666], [-0.705666, 0.851818, -0.146153], ...; intercepts 0.
# With S = D^-1 (A + I) of nx.path_graph(9), fit(S @ X, y): intercepts [-0.070428, 0.021944, 0.048485],
# coef_ row x [0.697759, 0.035391, -0.651314]; predict -> x x y y z z x z y
def test_multinomial_regression_on_a_list_field():
    s = _s()
    tags = [["a"], ["a", "b"], ["b"], ["b", "c"], ["c"], ["c", "a"], ["a"], ["b"], ["c"]]
    _graph(s, [(f"p{i}", f"p{i + 1}") for i in range(8)], {f"p{i}": v for i, v in enumerate("xxyyzzxyz")}, "kind")
    assert s.run("addNodeField('tag', 'LIST', None)")
    for i, t in enumerate(tags):
        assert s.run(f"p{i}.tag = {t!r}")
    r = val(s, "nodeRegression(kind, [tag], family='multinomial')")
    assert [r["coefficients"]["x"][t] for t in ("taga", "tagb", "tagc")] == pytest.approx([0.851818, -0.146153, -0.705666], abs=1e-5)
    assert r["coefficients"]["z"]["intercept"] == pytest.approx(0, abs=1e-5) and r["levels"] == ["x", "y", "z"]
    r = val(s, "nodeRegression(kind, [tag], family='multinomial', smooth=1, predict='guess')")
    assert [r["coefficients"][k]["intercept"] for k in "xyz"] == pytest.approx([-0.070428, 0.021944, 0.048485], abs=1e-5)
    assert [r["coefficients"]["x"][t] for t in ("taga", "tagb", "tagc")] == pytest.approx([0.697759, 0.035391, -0.651314], abs=1e-5)
    assert "".join(val(s, f"p{i}.guess") for i in range(9)) == "xxyyzzxzy"
    assert r["accuracy"] == pytest.approx(7 / 9)
