"""The 'Directed and acyclic networks' story: each step shows the state it describes, and the claims in its
text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-acyclic-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 6
    enter(a, "arrows")
    assert a["st"].number == {} and not a["st"].loop and a.ev("len(g.edges)") == len(a["EDGES"])
    assert a.ev("len(sinks())") == a["SINKS"][0]
    enter(a, "peel")
    assert [v for v, k in sorted(a["st"].number.items(), key=lambda p: p[1])] == a["ORDER"][:3]
    enter(a, "acyclic")
    assert len(a["st"].number) == a["N"] and not a["st"].stuck
    enter(a, "peel")                                   # scrolling back up starts again
    assert len(a["st"].number) == 3
    enter(a, "triangular")
    assert len(a["st"].number) == a["N"] and a.ev("showMatrix(order=number)") is not None
    enter(a, "a loop")
    assert a["st"].stuck and a["st"].loop and len(a["st"].number) == a["LOOP_DONE"]
    assert a.ev("len(remaining())") == a["LOOP_LEFT"]
    red = {n.name for n in a.ev("list(g.nodes)") if n.color == "230,40,40"}
    assert red == set(a["CYC"])
    enter(a, "yours")
    assert not a["st"].loop and a["st"].number == {}
    a.press("Run")
    a.tick(40)
    assert len(a["st"].number) == a["N"]


def test_claims_match_the_numbers(a):
    st = a["st"]
    G = nx.DiGraph(a["EDGES"])
    assert nx.is_directed_acyclic_graph(G)
    # arrows: just one node without outgoing edges at the start
    assert a["SINKS"][0] == 1 == sum(1 for v in G if G.out_degree(v) == 0)
    # peel: the order is not forced ("up to ... at once"); the wording is chosen from SINKS
    assert ("not unique" in a["_choice"]) == (max(a["SINKS"]) > 1)
    # triangular: every edge from a later number to an earlier one
    assert a["BELOW"] == len(a["EDGES"])
    # a loop: stuck with nodes left, only some on the one cycle, the rest leading into it
    H = nx.DiGraph(a["EDGES"] + [a["BAD"]])
    cyc = list(nx.simple_cycles(H))
    assert len(cyc) == 1 == a["N_CYCLES"] and sorted(cyc[0]) == a["CYC"]
    assert a["LOOP_LEFT"] > len(a["CYC"]) and a["_feed"] > 0
    left = set(H) - set(a["ORDER"][:a["LOOP_DONE"]])
    assert all(v in a["CYC"] or nx.has_path(H, v, a["CYC"][0]) for v in left)


def test_leaving_a_step_mid_peel():
    a = App("ch06-acyclic-story")
    enter(a, "acyclic", ticks=2)
    assert 0 < len(a["st"].number) < a["N"]
    enter(a, "a loop", ticks=200)
    assert a["st"].stuck and len(a["st"].number) == a["LOOP_DONE"]
