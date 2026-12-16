"""The 'Trees and planar networks' story: each step switches to the graph it describes and sets it up, and
the claims fixed in its text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-trees-planar-story")


def gname(a):
    return a.ev("graphNames()[0]")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 11
    enter(a, "tree")
    assert gname(a) == "tree" and a["view"].root == "t0" and not a["extra_edge"] and len(a.s.graph.edges) == 24
    enter(a, "path")
    thick = {frozenset((e.node1.name, e.node2.name)) for e in a.s.graph.edges if e.width == 5}
    p = a["tp_path"]
    assert thick == {frozenset(x) for x in zip(p, p[1:])} and len(thick) == a["tp_diam"]
    enter(a, "root")
    assert a["view"].root == a["tp_c"] and not any(e.width == 5 for e in a.s.graph.edges)
    enter(a, "loop")
    e = a["extra_edge"][0]
    assert {e.node1.name, e.node2.name} == {a["tp_a"], a["tp_b"]} and len(a.s.graph.edges) == 25
    assert len([x for x in a.s.graph.edges if x.width == 4]) == a["tp_ab"] + 1          # the red loop
    enter(a, "tangled")
    assert gname(a) == "planar" and a.ev("edgeCrossings()") == a["tp_cross0"]
    enter(a, "untangled")
    assert a.ev("edgeCrossings()") == 0 and a["tp_cur"]["view"] == "untangled"
    enter(a, "K5")
    assert a.ev("sorted(n.name for n in g.nodes)") == [f"k{i}" for i in range(5)] and a.ev("edgeCrossings()") == 5
    enter(a, "K33")
    assert len(a.s.graph.nodes) == 6 and a.ev("edgeCrossings()") == a["tp_k33_cross"]
    enter(a, "map")
    assert gname(a) == "map" and a["col"].done == {} and a.ev("edgeCrossings()") == 0
    enter(a, "colour")
    assert a["col"].done == a["tp_done"] and len(set(a["col"].done.values())) == a["tp_used"]
    enter(a, "loop")                                        # scrolling back: the tree again, with its loop
    assert gname(a) == "tree" and len(a["extra_edge"]) == 1
    enter(a, "yours")
    assert gname(a) == "planar" and len(a.s.graph.nodes) == a["tp_pn"]
    a.press("Untangle")
    assert "**0** crossings" in a.ev("planar_text()")


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave the untangling or the colouring part-way for another graph; nothing carries on."""
    enter(a, "untangled", ticks=3)
    assert a["tp_cur"]["view"] == "untangling"
    enter(a, "tree", ticks=30)
    assert gname(a) == "tree" and not a.s.gui.timers and a["tp_cur"]["view"] == "rooted at t0"
    enter(a, "colour", ticks=5)
    assert 0 < len(a["col"].done) < 48
    enter(a, "K5", ticks=60)
    assert not a.s.gui.timers and a.ev("edgeCrossings()") == 5
    enter(a, "map")
    assert a["col"].done == {}


def test_claims_match_the_numbers(a):
    T = a["tp_T"]
    # tree: n − 1 edges, connected, no loops
    assert nx.is_tree(T) and a["tp_m"] == a["tp_n"] - 1 == 24
    # path: as far apart as any; the middle node is on that path and makes the tree shallower
    assert nx.diameter(T) == a["tp_diam"] == len(a["tp_path"]) - 1
    assert a["tp_c"] in a["tp_path"] and a["tp_dc"] < a["tp_d0"]
    assert (len(nx.center(T)) == 2) == (a["tp_mid_words"] == "one of the two middle nodes")
    # tangled is planar, untangled has none, K5 and K3,3 are not planar
    assert a["tp_cross0"] > 0 and a["tp_cross1"] == 0
    assert not nx.check_planarity(nx.complete_graph(5))[0] and not nx.check_planarity(nx.complete_bipartite_graph(3, 3))[0]
    assert a["tp_k5_cross"] > 1 and a["tp_k33_cross"] > 1
    # map: 48 contiguous states, planar, none of the drawn edges cross
    M = a["tp_M"]
    assert a["tp_ns"] == 48 and nx.check_planarity(M)[0] and a["tp_cross_words"] == "none do"
    # colour: a proper colouring; starts at the most-bordered state; Nevada's neighbours are a ring of five
    done = a["tp_done"]
    assert all(done[u] != done[v] for u, v in M.edges()) and a["tp_used"] == 4
    assert a["tp_first_k"] == max(d for _, d in M.degree()) and len(a["tp_fourth"]) <= 5
    assert a["tp_nv_ring"] and len(a["tp_nv"]) == 5
    # rule 8 and rule 14
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("tp_")}
    for gr in ("tree", "map", "planar"):
        a.call(f"use({gr!r})")
        assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
