import pytest

from guess import Session
from tests.test_gython import Recorder


def _s(code=None):
    s = Session(Recorder())
    if code:
        assert s.run(code)
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}")
    return s.ns["__v"]


def _edges(s, pairs, directed=False):
    for a, b in pairs:
        for n in (a, b):
            if n not in s.graph._nodes:
                s.run(f"addNode({n!r})")
        s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")


def _kind(s, sides):
    s.run("addNodeField('kind', VARCHAR, None)")
    for side, names in sides.items():
        for n in names:
            s.run(f"{n}.kind = {side!r}")


def test_is_bipartite_two_color_and_odd_cycle():
    s = _s("makeSample('davis')")
    assert val(s, "isBipartite()") is True
    assert s.run("twoColor()")
    assert sorted(val(s, "side.distinct")) == [1, 2]
    assert len(val(s, "side == 1")) == 18
    assert all(e.node1.side != e.node2.side for e in s.graph._edges_list())
    t = _s()
    _edges(t, [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")])
    assert val(t, "isBipartite()") is False
    assert len([x for x in val(t, "oddCycle()") if hasattr(x, "getNeighbors")]) == 3
    assert not t.run("twoColor()")


def test_bipartivity_measures():
    sq = _s()
    _edges(sq, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")])
    for m in ("spectral", "frustration", "szeged"):
        assert val(sq, f"bipartivity({m!r})") == pytest.approx(1.0)
    k4 = _s()
    _edges(k4, [("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("b", "d"), ("c", "d")])
    assert val(k4, "bipartivity('frustration')") == pytest.approx(1 - 2 / 6, abs=1e-4)
    assert 0.5 < val(k4, "bipartivity()") < 1
    assert val(k4, "bipartivity('szeged')") < 1


def test_bipartize_leaves_a_two_mode_network():
    s = _s()
    _edges(s, [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "e"), ("e", "c")])
    nodes = val(s, "bipartize()")
    assert len(nodes) == 1 and nodes[0].name == "c"          # one node breaks both triangles
    cut = val(s, "bipartize(edges=true)")
    assert len(cut) == 2
    assert s.run("remove(bipartize(edges=true))")
    assert val(s, "isBipartite()") is True


def test_two_mode_stats_on_davis():
    s = _s("makeSample('davis'); twoColor()")
    st = val(s, "twoModeStats(side)")
    assert (st["U"], st["V"], st["links"]) == (18, 14, 89)
    assert st["connectance"] == pytest.approx(89 / (18 * 14), abs=1e-4)
    assert st["generality"] == pytest.approx(89 / 18, abs=1e-4)
    assert 0 < st["clusteringRA"] < 1 and 0 < st["nicheOverlapU"] < 1


def test_weighted_stats_and_h2():
    s = _s()
    _edges(s, [("p1", "a1"), ("p2", "a2"), ("p1", "a2")])
    _kind(s, {"plant": ["p1", "p2"], "animal": ["a1", "a2"]})
    s.run("addEdgeField('w', DOUBLE, 1.0)")
    st = val(s, "twoModeStats(kind, rows='plant', weight=w)")
    assert 0 <= st["H2'"] <= 1 and st["interactionDiversity"] > 0


def _nested(s):
    _kind(s, {"plant": [], "animal": []})
    for i in (1, 2, 3):
        s.run(f"addNode('p{i}').kind = 'plant'")
        s.run(f"addNode('a{i}').kind = 'animal'")
    for p, animals in (("p1", (1, 2, 3)), ("p2", (1, 2)), ("p3", (1,))):
        for a in animals:
            s.run(f"addEdge({p}, a{a})")


def test_nestedness_methods():
    s = _s()
    _nested(s)
    assert val(s, "nestedness(kind, rows='plant', method='temperature')") < 5
    assert val(s, "nestedness(kind, rows='plant', method='spectral')") == pytest.approx(2.247, abs=1e-3)
    s.run("addEdgeField('w', DOUBLE, 1.0)")
    s.run("(p1 - a1).w = 9; (p1 - a2).w = 5; (p2 - a1).w = 4")
    assert val(s, "nestedness(kind, rows='plant', method='wnodf', weight=w)") > 0
    res = val(s, "nestedness(kind, rows='plant', nulls=20)")
    assert set(res) == {"value", "null", "z", "p"} and res["value"] == 100.0
    assert not s.run("nestedness(kind, method='wnodf')")      # needs weight=


def test_project_backbone_keeps_the_surprising_pair():
    s = _s()
    _kind(s, {})
    for i in range(20):
        s.run(f"addNode('e{i}').kind = 'event'")
    for p in ("x", "y", "z1", "z2", "z3"):
        s.run(f"addNode({p!r}).kind = 'person'")
    for i in range(5):
        s.run(f"addEdge(x, e{i}); addEdge(y, e{i})")      # x and y share 5 of 20 events
    for p, i in (("z1", 0), ("z2", 10), ("z3", 11)):
        s.run(f"addEdge({p}, e{i})")
    s.run("addEdge(z2, e11)")
    assert s.run("project(kind, 'person', backbone='hypergeometric')")
    kept = {frozenset((e.node1.name, e.node2.name)) for e in s.graph._edges_list()}
    assert frozenset(("x", "y")) in kept
    assert all(e.p < 0.05 for e in s.graph._edges_list())
    assert s.run("use('main'); project(kind, 'person', backbone='fdsm', samples=30)")
    assert s.run("use('main'); project(kind, 'person', backbone='sdsm')")
    assert not s.run("use('main'); project(kind, 'person', backbone='nope')")


def test_internal_links():
    s = _s()
    _edges(s, [("u1", "v1"), ("u2", "v1"), ("u3", "v1"), ("u1", "v2"), ("u2", "v2"), ("u3", "v3")])
    _kind(s, {"u": ["u1", "u2", "u3"], "v": ["v1", "v2", "v3"]})
    links = val(s, "internalLinks(kind, 'u')")
    assert {(e.node1.name, e.node2.name) for e in links} == {("u1", "v2"), ("u2", "v2"), ("u3", "v3")}
    assert val(s, "u1.internal_degree") == 1


def _two_blocks(s):
    _edges(s, [("a1", "b1"), ("a1", "b2"), ("a2", "b1"), ("a2", "b2"),
               ("a3", "b3"), ("a3", "b4"), ("a4", "b3"), ("a4", "b4"), ("a2", "b3")])
    _kind(s, {"a": ["a1", "a2", "a3", "a4"], "b": ["b1", "b2", "b3", "b4"]})


@pytest.mark.parametrize("method", ["lpawb", "brim"])
def test_two_mode_clusters_find_the_blocks(method):
    s = _s()
    _two_blocks(s)
    mods = val(s, f"twoModeClusters(kind, {method!r})")
    assert sorted(sorted(n.name for n in m) for m in mods) == [["a1", "a2", "b1", "b2"], ["a3", "a4", "b3", "b4"]]
    q = val(s, "modularity(twomode_class, twoMode=kind)")
    assert 0.3 < q < 0.5


def test_bicluster_finds_the_blocks():
    s = _s()
    _two_blocks(s)
    blocks = val(s, "bicluster(kind, 2)")
    assert sorted(sorted(n.name for n in b) for b in blocks) == [["a1", "a2", "b1", "b2"], ["a3", "a4", "b3", "b4"]]
    assert not s.run("bicluster(kind, 9)")


def test_predict_links_two_mode_only_crosses_sides():
    s = _s("makeSample('davis'); twoColor()")
    for method in ("l3", "sinh"):
        out = val(s, f"predictLinks(10, {method!r}, show=false, twoMode=side)")
        assert len(out) == 10
        for a, b, score in out:
            assert a.side != b.side and score > 0
            assert not any({e.node1, e.node2} == {a, b} for e in s.graph._edges_list())


def test_stable_matching():
    s = _s()
    _edges(s, [("m1", "w1"), ("m1", "w2"), ("m2", "w1"), ("m2", "w2")])
    _kind(s, {"man": ["m1", "m2"], "woman": ["w1", "w2"]})
    s.run("addEdgeField('mpref', DOUBLE, 1.0); addEdgeField('wpref', DOUBLE, 1.0)")
    s.run("(m1 - w1).mpref = 2; (m2 - w1).mpref = 2")           # both men prefer w1
    s.run("(m2 - w1).wpref = 2; (m1 - w2).wpref = 2")           # w1 prefers m2
    pairs = val(s, "stableMatching(kind, 'mpref', 'wpref', proposers='man')")
    assert sorted(sorted((e.node1.name, e.node2.name)) for e in pairs) == [["m1", "w2"], ["m2", "w1"]]


def test_driver_nodes():
    s = _s()
    _edges(s, [("a", "b"), ("b", "c")], directed=True)
    assert [n.name for n in val(s, "driverNodes()")] == ["a"]
    t = _s()
    _edges(t, [("a", "b"), ("a", "c")], directed=True)
    assert len(val(t, "driverNodes()")) == 2


def test_max_biclique():
    s = _s()
    _edges(s, [(u, v) for u in ("u1", "u2") for v in ("v1", "v2", "v3")] + [("u3", "v1"), ("u3", "v4")])
    _kind(s, {"u": ["u1", "u2", "u3"], "v": ["v1", "v2", "v3", "v4"]})
    bc = val(s, "maxBiclique(kind)")
    assert sorted(n.name for n in bc if hasattr(n, "getNeighbors")) == ["u1", "u2", "v1", "v2", "v3"]
    assert len([x for x in val(s, "maxBiclique(kind, 'edges')") if not hasattr(x, "getNeighbors")]) == 6


def test_power_graph_compresses_a_biclique():
    s = _s()
    _edges(s, [(u, v) for u in ("u1", "u2", "u3") for v in ("v1", "v2", "v3")])
    out = val(s, "powerGraph(show=false)")
    assert len(out) == 1 and len([x for x in out[0] if not hasattr(x, "getNeighbors")]) == 9


def test_girth_and_cycle_counts():
    s = _s()
    _edges(s, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "a")])
    assert val(s, "girth()") == 5
    k4 = _s()
    _edges(k4, [("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("b", "d"), ("c", "d")])
    assert val(k4, "cycleCounts(4)") == {3: 4, 4: 3}
    assert val(_s("addNode('x')"), "girth()") == 0


def test_percolation_hub_edges_fail_first():
    s = _s("makeSample('davis')")
    curve = val(s, "percolation(bond=true, alpha=1, trials=2, show=false)")
    assert curve[-1] == (1.0, 1.0)
    assert not s.run("percolation(alpha=1)")


def test_rank_from_preferences():
    s = _s()
    _edges(s, [("a", "b"), ("b", "c"), ("c", "d")])
    s.run("rankFromPreferences([(a, b), (b, c)])")
    r = {n: val(s, f"{n}.rank") for n in "abcd"}
    assert r["a"] > r["b"] > r["c"]
    assert not s.run("rankFromPreferences([])")
