"""The 'five ways to draw a metabolic network' story: each step draws its view and lights up what its text
talks about, and the claims in its text hold for the glycolysis data."""
import re

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

Y = "250,220,40"


@pytest.fixture(scope="module")
def a():
    return App("ch05-metabolism-story")


def lit(a):
    return sorted(n.label for n in a.s.graph.nodes if n.color == Y)


def lit_edges(a):
    return sum(1 for e in a.s.graph.edges if e.color.startswith(Y))


def test_steps_set_their_state(a):
    V = a["VIEWS"]
    assert len(story_of(a)._children) == 9
    enter(a, "glycolysis")
    assert a["state"].view == V[0] and a["state"].currency and lit(a) == ["glucose", "pyruvate"]
    enter(a, "reaction")
    assert len(lit(a)) == 6 and lit_edges(a) == 5
    enter(a, "enzymes")
    assert a["state"].view == V[1] and "GAPDH" in lit(a)
    enter(a, "projection")
    assert a["state"].view == V[2] and lit_edges(a) == 10
    enter(a, "wall chart")
    assert a["state"].view == V[3] and lit_edges(a) == 6
    enter(a, "false hubs")
    assert lit(a) == ["ADP", "ATP"]
    enter(a, "without currency")
    assert a["state"].view == V[2] and not a["state"].currency
    assert (len(a.s.graph.nodes), len(a.s.graph.edges)) == a["BARE"]
    enter(a, "reactions only")
    assert a["state"].view == V[4] and len(lit(a)) == 2
    enter(a, "glycolysis")                                        # scrolling back redraws the first view
    assert a["state"].view == V[0] and a["state"].currency
    enter(a, "yours")
    a.set("dropdown", "Draw as", V[3])
    a.set("checkbox", "include currency metabolites", False)
    assert (len(a.s.graph.nodes), len(a.s.graph.edges)) == (11, 11)
    enter(a, "false hubs")
    assert a["state"].currency and lit(a) == ["ADP", "ATP"]


def test_claims_match_the_numbers(a):
    R = a["REACTIONS"]
    # glycolysis: ten reactions, glucose in at the start and pyruvate out at the end
    assert len(R) == 10 and "glucose" in R[0][1] and "pyruvate" in R[-1][2]
    assert a["BIP"] == (a["NMET"] + 10, sum(len(s) + len(p) for _, s, p in R))
    # reaction: GAPDH, three in and two out
    assert a["GAP_ENZ"] == "GAPDH" and len(a["GAP_S"]) == 3 and len(a["GAP_P"]) == 2
    # enzymes: "each reaction has its own enzyme"
    assert len({e for e, _, _ in R}) == 10
    # wall chart: an arrow from Pi to NADH
    a.call("drawn(VIEWS[3], True)")
    assert a.ev("any(e.node1.label == 'Pi' and e.node2.label == 'NADH' for e in g.edges)")
    # false hubs: the best connected are currency metabolites, ahead of everything on the main chain
    assert set(a["CUR_HUBS"]) <= set(a["CURRENCY"]) and a["UND_TOP"][0][0] > a["MAIN_MAX"]
    # without currency: a chain with a single triangle, at fructose-1,6-bisP's split
    a.call("drawn(VIEWS[2], False)")
    G = a.ev("toNetworkX()")
    cycles = nx.cycle_basis(G)
    assert nx.is_connected(G) and len(cycles) == 1 and len(cycles[0]) == 3
    assert {G.nodes[v]["label"] for v in cycles[0]} == {"fructose-1,6-bisP", "DHAP", "glyceraldehyde-3-P"}
    # reactions only: the hubs are the two kinases, which "both use ATP and ADP", and lose links without them
    hubs = a["RX_HUBS"]
    assert sorted(h.split(": ")[1] for h in hubs) == ["phosphofructokinase", "phosphoglycerate kinase"]
    for h in hubs:
        i = int(h.split(":")[0]) - 1
        assert {"ATP", "ADP"} <= set(R[i][1] + R[i][2])
        assert a["RX_HUB_BARE"][h] < a["RX_TOP"][0][0]
    assert a["RX_BARE"][1] < a["RX"][1]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
