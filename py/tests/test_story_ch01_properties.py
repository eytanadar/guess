"""The 'three things to measure' story: each step sets its look and layout on the karate club, and the
claims fixed in its text hold for the data."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch01-properties-story")


def colour_of(a, member):
    return a.node(f"m{member}").color


def yellow_edges(a):
    return [e for e in a.s.graph.edges if e.color == a["kp_YELLOW"]]


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "club")
    assert a["kp_view"]["step"] == "the club" and not yellow_edges(a)
    enter(a, "hubs")
    assert {n.name for n in a.s.graph.nodes if n.color == a["kp_YELLOW"]} == {"m1", "m34"}
    assert len([e for e in a.s.graph.edges if e.color == a["kp_AMBER"]]) == 17 + 16
    enter(a, "chain")
    assert len(yellow_edges(a)) == a["kp_QLEN"]
    x0 = a.node("m5").x
    enter(a, "rings")                                       # glides into rings around member 1 ...
    assert a["kp_view"]["radial"] and a.node("m5").x != x0
    assert colour_of(a, 1) == a["kp_YELLOW"] and colour_of(a, 2) == a["kp_AMBER"] and colour_of(a, 34) == a["kp_CYAN"]
    enter(a, "far")                                         # ... and back
    assert not a["kp_view"]["radial"] and a.node("m5").x == pytest.approx(x0)
    assert len(yellow_edges(a)) == a["kp_DIAM"]
    enter(a, "communities")
    assert len({n.louvain_class for n in a.s.graph.nodes}) == a["kp_NG"]
    enter(a, "split")
    assert a["real"].checked and {n.style for n in a.s.graph.nodes} != {"circle"}
    enter(a, "rings")                                       # jumping back up
    assert a["kp_view"]["radial"] and colour_of(a, 34) == a["kp_CYAN"]
    enter(a, "yours")
    assert not a["kp_view"]["radial"] and a["mode"] == "Small world"
    a.click("m12")
    a.click("m17")
    assert "From member 12 to member 17" in a.ev("path_text()")


def test_claims_match_the_numbers(a):
    num = a["kp_num"]
    # hubs: "member 1 was the instructor and member 34 one of its officers"; they lead the two sides
    assert (num[a["kp_H1"]], num[a["kp_H2"]]) == ("34", "1")
    assert a["kp_side"]["m1"] == "Mr Hi" and a["kp_side"]["m34"] == "Officer"
    assert a["kp_HUBS_APART"]
    # "stand far above the rest", "nearly the whole club"
    assert a["kp_THIRD"] <= 0.75 * a["kp_deg"][a["kp_H2"]]
    assert len(a["kp_REACH"]) >= 0.9 * a["kp_N"]
    # rings: "a step or two to reach most of the club"
    assert a["kp_RINGS"][1] + a["kp_RINGS"][2] > (a["kp_N"] - 1) / 2
    # communities: "foretold the split closely", NMI lower than one exception suggests
    assert len(a["kp_ODD"]) == 1 and a["kp_WHOLE"] == a["kp_NG"] - 1 and a["kp_NG"] > 2
    assert a["kp_NMI"] < 0.8
    # small world
    assert a["kp_AVG"] < 2.5 and a["kp_NEAR"] > 0.8


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
