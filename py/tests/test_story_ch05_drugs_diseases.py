"""The 'drug, target and protein networks' story: each step shows its view and marks what it talks about,
and the claims fixed in its text hold for the drug list and the ubiquitin structure."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-drugs-diseases-story")


def shown(a):
    return a.ev("(graphNames()[0], len(g.nodes), len(g.edges))")


def coloured(a, c):
    return sorted({n for e in a.s.graph.edges if e.color == c for n in (e.node1.name, e.node2.name)})


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "drugs")
    assert shown(a) == ("drugs", 38, a["DD_LINKS"])
    enter(a, "painkillers")
    assert coloured(a, a["DD_YELLOW"]) == sorted(a["DD_COX_BOTH"] + a["DD_COX2"] + ["PTGS1", "PTGS2"])
    enter(a, "kinases")
    assert coloured(a, a["DD_CYAN"]) == sorted(a["DD_CANCER"] + a["DD_KINASES"])
    assert not coloured(a, a["DD_YELLOW"])
    enter(a, "drug-pairs")
    assert shown(a) == ("projection", 21, a["DD_P_EDGES"]) and max(e.width for e in a.s.graph.edges) == 4.5
    enter(a, "opposite")
    assert coloured(a, a["DD_YELLOW"]) == sorted([a["DD_BETA"]] + a["DD_BETA_NB"])
    enter(a, "targets")
    assert shown(a) == ("projection", 17, a["DD_T_EDGES"]) and coloured(a, a["DD_CYAN"]) == a["DD_BLOCK"]
    enter(a, "protein")
    assert a["cut"].value == a["DD_MID"] and a.ev("len(dd_contacts())") == a["DD_C8"]
    assert not any(e.color == a["DD_AMBER"] for e in a.s.graph.edges)
    enter(a, "far")
    assert sum(1 for e in a.s.graph.edges if e.color == a["DD_AMBER"]) == a["DD_FAR"]
    enter(a, "cutoff")
    assert a["cut"].value == a["DD_HI"] and a.ev("len(dd_contacts())") == a["DD_C12"]
    a.s.dispatch(story_of(a)._id, "change", "far")              # leave mid-glide, for a step on the drugs
    a.tick(2)
    enter(a, "painkillers")
    assert shown(a)[0] == "drugs" and coloured(a, a["DD_YELLOW"])
    enter(a, "far")                                              # back down from wherever the glide stopped
    assert a["cut"].value == a["DD_MID"] and sum(1 for e in a.s.graph.edges if e.color == a["DD_AMBER"]) == a["DD_FAR"]
    enter(a, "yours")
    assert shown(a)[0] == "drugs" and all(e.width == a["DD_WIDTH"] for e in a.s.graph.edges)
    a.set("dropdown", "Show", a["VIEWS"][2])
    assert shown(a)[:2] == ("projection", 17)


def test_claims_match_the_numbers(a):
    assert a["DD_COX_BOTH"] == ["aspirin", "ibuprofen", "naproxen"] and a["DD_COX2"] == ["celecoxib"]
    assert a["DD_MOST"] == "sorafenib" and a["DD_ONE"] > len(a["DD_DRUGS"]) / 2           # "most ... a single target"
    assert a["DD_HEAVY"] == (["sorafenib", "sunitinib"], 3)
    assert a["DD_BETA_NB"] == ["metoprolol", "salbutamol"] and a["DD_BETA_APART"]
    assert a["DD_BLOCK"] == a["DD_KINASES"]                                               # "exactly the kinases"
    assert a["DD_FAR_STRAND"] / a["DD_FAR"] > a["DD_STRANDS"] / a["DD_RES"]               # strands over-represented
    assert a["DD_C6"] < a["DD_C8"] < a["DD_C12"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
