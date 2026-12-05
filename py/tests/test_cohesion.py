import pytest

from guess import Session
from tests.test_gython import Recorder


def _s(pairs=(), directed=False):
    s = Session(Recorder())
    for a, b in pairs:
        for n in (a, b):
            if n not in s.graph._nodes:
                assert s.run(f"addNode({n!r})")
        assert s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.ns.get("__err")
    return s.ns["__v"]


def names(groups):
    return sorted(sorted(n.name for n in grp) for grp in groups)


def test_path_n_cliques_and_clans():
    s = _s([("a", "b"), ("b", "c"), ("c", "d")])
    assert names(val(s, "nCliques(2)")) == [["a", "b", "c"], ["b", "c", "d"]]
    assert names(val(s, "nCliques(3, smallest=4)")) == [["a", "b", "c", "d"]]
    assert names(val(s, "nClans(2)")) == [["a", "b", "c"], ["b", "c", "d"]]


def test_n_clan_drops_a_clique_that_leans_on_outsiders():
    # hexagon a..f: {a, b, c, d, e}... 2-clique {b, d, f} needs a, c, e to be close
    s = _s([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "a")])
    assert ["b", "d", "f"] in names(val(s, "nCliques(2)"))
    assert ["b", "d", "f"] not in names(val(s, "nClans(2)"))


def test_k_plex():
    # K4 minus one edge (a-d) is a 2-plex of 4, not a clique; e hangs off d
    s = _s([("a", "b"), ("a", "c"), ("b", "c"), ("b", "d"), ("c", "d"), ("d", "e")])
    assert names(val(s, "kPlexes(2, smallest=4)")) == [["a", "b", "c", "d"]]
    assert names(val(s, "kPlexes(1)")) == [["a", "b", "c"], ["b", "c", "d"]]


def test_lambda_sets():
    # two triangles joined by one edge: each triangle is a lambda set at k=2
    s = _s([("a", "b"), ("b", "c"), ("a", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("d", "f")])
    assert names(val(s, "lambdaSets(2)")) == [["a", "b", "c"], ["d", "e", "f"]]


def test_simmelian_ties():
    pairs = [("a", "b"), ("b", "a"), ("b", "c"), ("c", "b"), ("a", "c"), ("c", "a"),   # reciprocated triangle
             ("c", "d"), ("d", "c"), ("d", "e")]
    s = _s(pairs, directed=True)
    got = val(s, "simmelianTies()")
    assert {frozenset((e.node1.name, e.node2.name)) for e in got} == {frozenset("ab"), frozenset("bc"),
                                                                       frozenset("ac")}
    assert len(got) == 6


def test_local_bridges():
    s = _s([("a", "b"), ("b", "c"), ("a", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "c")])
    # c-d sits in the square c-d-e-f: span 3; triangle edges span 2
    got = val(s, "localBridges(3)")
    assert sorted(sorted((e.node1.name, e.node2.name)) for e in got) == [["c", "d"], ["c", "f"], ["d", "e"],
                                                                          ["e", "f"]]
    assert val(s, "localBridges(4)") == []
    assert {e.bridge_span for e in s.graph._edges_list() if "a" in (e.node1.name, e.node2.name)} == {2}


def test_krackhardt_pure_hierarchy_and_cycle():
    s = _s([("r", "a"), ("r", "b"), ("a", "c"), ("a", "d"), ("b", "e")], directed=True)
    assert val(s, "krackhardt()") == {"connectedness": 1.0, "hierarchy": 1.0, "efficiency": 1.0, "lubness": 1.0}
    assert val(s, "transitivity(directed=true)") == 0.0
    assert val(s, "cyclicity()") == 0.0
    c = _s([("a", "b"), ("b", "c"), ("c", "a")], directed=True)
    assert val(c, "krackhardt()")["hierarchy"] == 0.0
    assert val(c, "cyclicity()") == 1.0


def test_directed_transitivity_and_reciprocity():
    s = _s([("a", "b"), ("b", "c"), ("a", "c"), ("c", "a")], directed=True)
    # 2-paths: a>b>c (closed by a>c), b>c>a (not: no b>a), c>a>b (closed: c>b? no), a>c>... none
    assert val(s, "transitivity(directed=true)") == pytest.approx(1 / 3)
    assert val(s, "reciprocity()") == 0.5
    assert val(s, "reciprocity(method='dyad')") == pytest.approx(1 / 3)
    assert s.run("reciprocity(method='node')")
    assert {n.name: n.reciprocated for n in s.graph._nodes_list()} == {"a": 0.5, "b": 0.0, "c": 0.5}
    assert s.run("addNodeField('side', VARCHAR, 'x')") and s.run("b.side = 'y'")
    assert val(s, "reciprocity(by=side)") == {"x": 1.0}


def test_concor_splits_two_blocks():
    s = _s([(a, b) for a in ("l1", "l2", "l3") for b in ("r1", "r2", "r3")])
    assert names(val(s, "concor()")) == [["l1", "l2", "l3"], ["r1", "r2", "r3"]]


def test_rege_regularly_equivalent_nodes():
    s = _s([("r", "a"), ("r", "b"), ("a", "x"), ("a", "y"), ("b", "z")], directed=True)
    M = val(s, "rege()")
    i = {n.name: k for k, n in enumerate(s.graph._nodes_list())}
    assert M[i["a"]][i["b"]] == 1.0
    assert M[i["x"]][i["y"]] == M[i["x"]][i["z"]] == 1.0
    assert M[i["r"]][i["a"]] < 1.0
    got = names(val(s, "hierarchicalClusters('rege', 'average', 3)"))
    assert got == [["a", "b"], ["r"], ["x", "y", "z"]]
    assert s.run("showDendrogram()") and s.run("showMatrix(order='dendrogram')")


def test_hierarchical_linkages():
    s = _s([("a", "b"), ("b", "c"), ("d", "e")])
    for how in ("single", "complete", "average"):
        assert names(val(s, f"hierarchicalClusters('hops', '{how}', 2)")) == [["a", "b", "c"], ["d", "e"]]


def test_line_graph_and_closure():
    s = _s([("a", "b"), ("b", "c"), ("c", "d")])
    assert s.run("lineGraph()")
    assert (len(s.graph._nodes_list()), len(s.graph._edges_list())) == (3, 2)
    t = _s([("a", "b"), ("b", "c"), ("c", "d")], directed=True)
    assert t.run("transitiveClosure()")
    assert len(t.graph._edges_list()) == 6
    assert sorted((e.node1.name, e.node2.name) for e in t.graph._edges_list() if e.implied) == \
        [("a", "c"), ("a", "d"), ("b", "d")]


def test_sliding_window_and_tie_change():
    s = _s([("a", "b"), ("a", "b"), ("b", "c"), ("c", "d")])
    assert s.run("addEdgeField('year', INTEGER, 0)")
    for e, y in zip(s.graph._edges_list(), (1990, 1991, 1993, 1996)):
        e.year = y
    w = val(s, "slidingWindow(year, 3)")
    assert [len(x) for x in w] == [2, 1, 1]          # 1990-92, 1993-95, 1996-98
    ch = val(s, "tieChange(1990, 1993, year, width=3)")
    assert [len(ch[k]) for k in ("formed", "dissolved", "kept")] == [1, 1, 0]
    assert s.run("slidingWindow(year, 3, start=1990)")
    es = s.graph._edges_list()
    assert len(es) == 1 and es[0].weight == 2.0 and len(s.graph._nodes_list()) == 4
