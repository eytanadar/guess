"""The 'Cliques, cores and k-components' story: each step sets the graph and look it describes, and the
claims fixed in its text hold for the dolphins' numbers."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-groups-story")


def gname(a):
    return a.ev("graphNames()[0]")


def big(a, size):
    return {n.name for n in a.s.graph.nodes if n.size == size}


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "dolphins")
    assert gname(a) == "main" and big(a, 18) == set(a["G0"])
    enter(a, "clique")
    assert big(a, 30) == set(a["CLIQUES"][0]) and a["clq"].i == 0
    enter(a, "overlap")
    assert big(a, 30) == set().union(*map(set, a["gr_bigs"])) and a["clq"].i == -2
    enter(a, "peel")
    assert a["peel"].done and a["peel"].gone == a["gr_gone"] and big(a, 24) == set(a["G0"]) - set(a["gr_gone"])
    assert a.ev("peel_chart()") is not None
    enter(a, "cores")
    assert a["peel"].gone == [] and a.node("Grin").size == 12 + 6 * a["CORE"]["Grin"]
    enter(a, "bicomponents")
    ringed = {n.name for n in a.s.graph.nodes if str(n.strokecolor) == "200,0,0"}
    assert a["kc"].k == 2 and ringed == set(a["gr_cuts"])
    enter(a, "tricomponents")
    assert a["kc"].k == 3 and big(a, 29) == set(a["gr_tri"])
    enter(a, "rings core")
    assert gname(a) == "rings" and a["rings"].show == "core"
    enter(a, "rings components")
    assert a["rings"].show == "comps" and a.ev("list(edgeBetween('a0', 'b0').linestyle)") == ["dashed"]
    enter(a, "clique")                                       # scrolling back: the dolphins, one clique
    assert gname(a) == "main" and big(a, 30) == set(a["CLIQUES"][0])
    enter(a, "yours")
    assert a["peel"].gone == [] and int(a["kslider"].value) == 3
    a.press("All at once")
    assert "**45** remain" in a.ev("peel_text()")


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave the peeling part-way for the rings; the peeling stops and doesn't touch the rings."""
    enter(a, "peel", ticks=4)
    assert 0 < len(a["peel"].gone) < len(a["gr_gone"])
    enter(a, "rings core", ticks=40)
    assert gname(a) == "rings" and not a.s.gui.timers and a["peel"].gone == []
    assert all(str(n.color) == "90,180,110" for n in a.s.graph.nodes)
    enter(a, "dolphins")
    assert gname(a) == "main" and big(a, 18) == set(a["G0"])


def test_claims_match_the_numbers(a):
    G0 = a["G0"]
    # clique: no bigger clique exists
    assert max(len(c) for c in nx.find_cliques(G0)) == a["gr_big"] == 5
    # overlap: two five-cliques share four members; the other two were never seen together
    assert a["gr_six"]
    # peel: the leaves go first, then a cascade of dolphins that started with k or more links
    gone, leaves = a["gr_gone"], a["gr_leaves"]
    assert set(gone[:len(leaves)]) == set(leaves) and a["gr_cascade"]
    assert a["gr_left"] == len(nx.k_core(G0, 3)) == 45
    # cores: nested sizes, no 5-core, more than half in the deepest
    assert a["gr_core"] == {1: 62, 2: 53, 3: 45, 4: 36} and len(nx.k_core(G0, 5)) == 0 and a["gr_deep"] > 31
    # bicomponents: one component; the ones left out are the leaves, each on a cut node
    assert a["gr_comp1"] == [62] and a["gr_out"] == leaves and a["gr_hang"]
    # tricomponents: they agree with the cores here
    assert a["gr_same2"] and a["gr_same3"] and a["gr_ntri"] == 1
    # rings: one 2-core, two 2-components
    R = a["S0"]
    assert len(nx.k_core(R, 2)) == 10 and len([c for c in nx.biconnected_components(R) if len(c) > 2]) == 2
    # rule 8 and rule 14
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("gr_")}
    assert not names & set(G0) and not names & set(R)
