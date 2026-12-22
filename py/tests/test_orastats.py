import numpy as np
import pytest

from tests.test_egostats import STAR, _graph
from tests.test_twomode import _kind, val

TRIANGLE = [("a", "b"), ("b", "c"), ("c", "a")]
PATH = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")]


def _opinions(s, values):
    s.run("addNodeField('op', DOUBLE, 0.0)")
    for n, x in values.items():
        s.run(f"{n}.op = {x}")


def test_friedkin_johnsen_extremes():
    s = _graph(TRIANGLE)
    _opinions(s, {"a": 0, "b": 3, "c": 9})
    f = val(s, "opinionInfluence(op, 0)")
    assert [f.get(s.graph._nodes[n]) for n in "abc"] == [0, 3, 9]
    f = val(s, "opinionInfluence(op, 1)")
    xs = [f.get(s.graph._nodes[n]) for n in "abc"]
    assert f.converged and xs == pytest.approx([4, 4, 4], abs=1e-6)
    f = val(s, "opinionInfluence(op, 0.5, steps=3, show=false)")
    assert len(f.trajectory) == 4 and f.trajectory[0][s.graph._nodes["a"]] == 0


def test_cusum_and_shewhart_flag_a_step():
    data = [10, 11, 9, 10, 11, 9, 10, 10, 20, 20, 20, 20]
    r = val(s := _graph(TRIANGLE), f"changePoints({data}, baseline=8, show=false)")
    assert r["index"] == 8 and r["change"] == 8
    r = val(s, f"changePoints({data}, baseline=8, method='shewhart', show=false)")
    assert r["flags"] == [8, 9, 10, 11]
    rows = [{"time": 2000 + i, "density": x} for i, x in enumerate(data)]
    assert val(s, f"changePoints({rows}, 'density', baseline=8, show=false)")["change"] == 2008


def test_correspondence_analysis_separates_blocks():
    s = _graph([("r1", "c1"), ("r1", "c2"), ("r2", "c1"), ("r2", "c2"),
                ("r3", "c3"), ("r3", "c4"), ("r4", "c3"), ("r4", "c4"), ("r4", "c4b")])
    _kind(s, {"row": ["r1", "r2", "r3", "r4"], "col": ["c1", "c2", "c3", "c4", "c4b"]})
    f1 = val(s, "correspondenceAnalysis(kind, rows='row')")[0]
    x = {n: f1.get(s.graph._nodes[n]) for n in ("r1", "r2", "c1", "c2", "r3", "r4", "c3", "c4")}
    a, b = [x[n] for n in ("r1", "r2", "c1", "c2")], [x[n] for n in ("r3", "r4", "c3", "c4")]
    assert (max(a) < min(b)) or (min(a) > max(b))


def test_kcloseness_on_a_path():
    s = _graph(PATH)
    f = val(s, "kCloseness(1)")
    assert f.get(s.graph._nodes["a"]) == pytest.approx(1 / 4)
    assert f.get(s.graph._nodes["b"]) == pytest.approx(2 / 4)
    f = val(s, "kCloseness(2)")
    assert f.get(s.graph._nodes["a"]) == pytest.approx(2 / 4 * 2 / 3)


def test_immediate_impact_star_hub():
    s = _graph(STAR)
    rows = {r["measure"]: r for r in val(s, "immediateImpact([a], perNode=true)").value}
    assert rows["density"]["before"] == pytest.approx(0.4) and rows["density"]["after"] == 0
    assert rows["components"]["after"] == 4 and rows["largest share"]["after"] == 0.25
    assert rows["average distance"]["before"] == pytest.approx(1.6) and rows["average distance"]["after"] is None
    assert rows["degree centralization"]["change"] == pytest.approx(-1)
    assert rows["betweenness centralization"]["before"] == pytest.approx(1)
    assert len(s.graph._nodes) == 5 and len(s.graph._edges_list()) == 4      # graph untouched
    assert val(s, "b.impact_degree") == -1
    r = {r["measure"]: r for r in val(s, "immediateImpact(1, trials=10)").value}
    assert "sd" in r["density"]


def test_fit_distribution_recovers_exponential_rate():
    x = (1 + np.random.default_rng(1).exponential(2.0, 3000)).round(6).tolist()
    r = val(_graph(TRIANGLE), f"fitDistribution({x}, xmin=1)")
    assert r["exponential"]["rate"] == pytest.approx(0.5, rel=0.05)
    assert {c["pair"]: c["favors"] for c in r["compare"]}["powerlaw vs exponential"] == "exponential"


def test_ks_identical_and_different():
    s = _graph(STAR)
    r = val(s, "ksTest([1, 2, 3, 4], [1, 2, 3, 4])")
    assert r["D"] == 0 and r["p"] == 1
    r = val(s, "ksTest(list(range(50)), list(range(100, 150)))")
    assert r["D"] == 1 and r["p"] < 1e-6
    assert val(s, "ksTest(degree, [b, c], nodes=[d, e])")["D"] == 0


def test_radiality_by_hand():
    s = _graph([("a", "b"), ("b", "c")])
    assert val(s, "a.radiality") == pytest.approx(1.5)      # diameter 2: (2 + 1) / 2
    assert val(s, "b.radiality") == pytest.approx(2.0)
    assert val(s, "b.integration") == pytest.approx(2.0)


def test_modularity_vitality_matches_recomputing():
    import networkx as nx
    pairs = [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "d")]
    s = _graph(pairs)
    _kind(s, {"L": ["a", "b", "c"], "R": ["d", "e", "f"]})
    f = val(s, "modularityVitality(kind)")
    G = nx.Graph(pairs)
    part = [{"a", "b", "c"}, {"d", "e", "f"}]
    Q = nx.community.modularity(G, part)
    for n in "ac":
        H = G.copy()
        H.remove_node(n)
        q = nx.community.modularity(H, [p - {n} for p in part])
        assert f.get(s.graph._nodes[n]) == pytest.approx(Q - q)


def test_small_casos_measures():
    s = _graph([("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")])
    _kind(s, {"L": ["a", "b", "c"], "R": ["d"]})
    sp = val(s, "boundarySpanners(kind)")
    assert {n.name for n in sp} == {"c", "d"} and val(s, "a.spanner") == 0
    assert val(s, "superFriends()").get(s.graph._nodes["c"]) == 3
    s = _graph([("a", "b"), ("b", "c")], directed=True)
    s.run("addNodeField('lvl', INT, 0)\nb.lvl = 1\nc.lvl = 3")
    r = val(s, "oraStats(lvl)")
    assert r["span of control"] == 1 and r["minimum speed"] == 0.5
    assert r["average speed"] == pytest.approx((1 + 1 + 0.5) / 6)
    assert (r["lateral links"], r["sequential links"], r["skip links"], r["network levels"]) == (0, 1, 0, 2)
    s.run("addDirectedEdge(a, c)\naddDirectedEdge(c, b)")   # a->c, a->b skip via the other; b<->c reciprocal
    r = val(s, "oraStats(a)")
    assert r["skip links"] == 0.5 and r["reciprocal links"] == 0.5 and r["pooled links"] == 1
    assert r["sequential links"] == 0 and r["lateral links"] == 0.5
    assert val(s, "superFriends()").get(s.graph._nodes["a"]) == 0
