"""The pollinators story: each step builds its network and shows the losses it talks about, and the claims in
its text hold for the generated networks."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-mutualism-story")


def shown(a):
    """(pollinators shown, plants with a shown pollinator)"""
    return a.ev("(sum(1 for n in g.nodes if n.side == 'pollinator' and n.visible), "
                "sum(1 for n in g.nodes if n.side == 'plant' and any(m.visible for m in n.neighbors())))")


def test_steps_set_their_state(a):
    P, N, H = a["PLANTS"], a["ANIMALS"], a["HALF"]
    assert len(story_of(a)._children) == 8
    enter(a, "pollinators")
    assert a["order_"].value == 0.85 and shown(a) == (N, P)
    enter(a, "generalists")
    assert a.node(a["GEN"]).color == a["YELLOW"] and a.node(a["SPEC"]).color == a["CYAN"]
    enter(a, "nested")
    assert a["order_"].value == 1.0 and a["cur"]["nodf"] == a["NESTED_NODF"]
    a.call("showMatrix(order=rank)")
    enter(a, "random")
    assert a["order_"].value == 0.0 and a["cur"]["nodf"] == a["RANDOM_NODF"]
    enter(a, "specialists lost")
    assert shown(a) == (N - H, a["KEEP_SPEC"]) and "generalists lost first" not in a["curves"]
    a.call("chart()")
    enter(a, "generalists lost")
    assert shown(a) == (N - H, a["KEEP_GEN"]) and len(a["curves"]) == 3
    assert sum(1 for n in a.s.graph.nodes if n.color == a["RED"]) == P - a["KEEP_GEN"]
    enter(a, "random network")
    assert a["order_"].value == 0.0 and shown(a) == (N - H, a["R_KEEP_GEN"])
    enter(a, "pollinators")                                     # scrolling back brings every pollinator back
    assert shown(a) == (N, P) and not a["curves"]
    enter(a, "yours")
    a.press("Simulate losses")
    a.press("Another network")
    enter(a, "generalists")
    assert a["seed"][0] == 1 and a.node(a["GEN"]).color == a["YELLOW"]


def test_claims_match_the_numbers(a):
    P = a["PLANTS"]
    # generalists: "visits almost everything"; the specialist's plant is on the generalist's list
    assert a["GEN_K"] >= P - 2 and a["SPEC_K"] == 1 and a["INSIDE"]
    assert a["SUBSET_SHARE"] > 10 * a["R_SUBSET_SHARE"]
    # nested and random: same links, NODF near 100, the first network in between, random well above 0
    assert a["RANDOM_LINKS"] == a["LINKS"]
    assert a["NESTED_NODF"] > 95 and a["RANDOM_NODF"] < a["USUAL_NODF"] < a["NESTED_NODF"] and a["RANDOM_NODF"] > 20
    # losses: none specialists first, some generalists first
    assert a["KEEP_SPEC"] == P and a["KEEP_GEN"] < P
    # random network: generalists first hurts less; specialists first differs "only near the end"
    assert a["R_KEEP_GEN"] > a["KEEP_GEN"] and a["R_KEEP_SPEC"] == a["KEEP_SPEC"] == P
    assert a["R_KEEP_LATE"] < a["KEEP_LATE"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
