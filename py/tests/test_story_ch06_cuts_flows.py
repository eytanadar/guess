"""The 'Independent paths, cuts and flows' story: each step shows the state it describes, and the claims in
its text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

RED = "230,50,40"


@pytest.fixture(scope="module")
def a():
    return App("ch06-cuts-flows-story")


def edges(a):
    return a.ev("list(g.edges)")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    src, dst = a["SRC"], a["DST"]
    enter(a, "two groups")
    assert (a["ends"]["A"], a["ends"]["B"]) == (src, dst)
    assert sum(1 for e in edges(a) if e.color == a["AMBER"]) == len(a["LINKS"]) == 4
    enter(a, "edge-independent paths", ticks=20)
    flows = {e.color for e in edges(a) if e.linestyle == "flow"}
    assert len(flows) == len(a["EPATHS"]) == 4
    enter(a, "edge cut")
    cut = {frozenset((e.node1.name, e.node2.name)) for e in edges(a) if e.linestyle == "dashed"}
    assert cut == a["LINKSET"]
    enter(a, "node-independent")
    ringed = sorted(n.name for n in a.ev("list(g.nodes)") if n.strokecolor == "230,40,40")
    assert ringed == a["NCUT"]
    enter(a, "bottleneck")
    assert a["ends"]["B"] == a["OLD_B"]
    assert sum(1 for e in edges(a) if e.linestyle == "dashed") == len(a["OLD_CUT"])
    enter(a, "capacities")
    assert a["view"].weighted and a["ends"]["B"] == dst
    cut = {tuple(sorted((e.node1.name, e.node2.name))) for e in edges(a) if e.linestyle == "dashed"}
    assert cut == set(a["CROSS"])
    enter(a, "yours")
    assert not a["view"].weighted
    a.click("a3")
    a.click("b4")
    assert (a["ends"]["A"], a["ends"]["B"]) == ("a3", "b4")


def test_claims_match_the_numbers(a):
    G0 = a["G0"]
    src, dst = a["SRC"], a["DST"]
    # two groups joined by four links; the two ends in different groups, not adjacent
    assert len(a["LINKS"]) == 4 and src[0] != dst[0] and not G0.has_edge(src, dst)
    # paths: exactly as many as the links ("here there are exactly four")
    assert len(a["EPATHS"]) == len(a["LINKS"]) == nx.edge_connectivity(G0, src, dst)
    assert "exactly" in a["_bound"]
    # node-independent: fewer, because two links meet at one node
    assert len(a["NPATHS"]) == len(a["NCUT"]) == 3 < 4 and len(a["SHARED"]) == 1
    assert sum(1 for p in a["LINKS"] if a["SHARED"][0] in p) == 2
    # bottleneck: the cut is every edge at the far end
    assert a["OLD_AT_END"] and a["OLD_K"] == G0.degree(a["OLD_B"]) == 3
    # capacities: max flow = min cut, and the links tie with the cut networkx draws
    assert a["FLOW"] == a["CUT_VALUE"] == sum(G0.edges[u, v]["cap"] for u, v in a["CROSS"])
    assert ("also add up" in a["_links"]) == (a["LINK_CAP"] == a["CUT_VALUE"] and set(map(frozenset, a["CROSS"])) != a["LINKSET"])


def test_leaving_a_step_mid_glide():
    a = App("ch06-cuts-flows-story")
    enter(a, "edge-independent paths", ticks=1)
    enter(a, "capacities", ticks=0)
    assert a.ev("getTimer('story')") is None
    a.tick(20)
    cut = {tuple(sorted((e.node1.name, e.node2.name))) for e in edges(a) if e.linestyle == "dashed"}
    assert cut == set(a["CROSS"])
