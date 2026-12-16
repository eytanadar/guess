"""The 'who eats whom' story: each step builds its web and picks the species it talks about, and the claims
fixed in its text hold for the niche-model webs."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-food-webs-story")


def size(a):
    return a.ev("(len(g.nodes), len(g.edges))")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    enter(a, "web")
    assert size(a) == (a["NS"], a["NL"]) and a["web"].pick is None
    enter(a, "levels")
    omni = a.node(a["OMNI"])
    assert omni.size == 28 and sum(1 for n in a.s.graph.nodes if n.size == 20) == len(a["OMNI_PREY"])
    a.call("plotHistogram(trophic, 6)")
    enter(a, "source")
    assert a["web"].mode == "source" and a["web"].pick.name == a["PLANT"]
    assert sum(1 for n in a.s.graph.nodes if n.size == 20) == a["PLANT_N"]
    enter(a, "sink")
    assert a["web"].mode == "sink" and a["web"].pick.name == a["APEX"]
    assert sum(1 for n in a.s.graph.nodes if n.size == 20) == a["APEX_N"]
    enter(a, "acyclic")
    assert size(a) == (a["NS"], a["NL"]) and "acyclic" in a["loop_note"].text
    enter(a, "loops")
    assert size(a) == (a["DN"], a["DL"]) and any(e.color == "220,40,40" for e in a.s.graph.edges)
    enter(a, "lump")
    assert size(a)[0] == a["LUMPED"]
    enter(a, "source")                                                 # scrolling back rebuilds the unlumped web
    assert size(a) == (a["NS"], a["NL"]) and a["web"].pick.name == a["PLANT"]
    enter(a, "yours")
    assert a["web"].pick is None and a["web"].mode == "source"
    a.click(a["APEX"])
    a.press("Another web")
    a.press("Lump trophic species")
    enter(a, "web")
    assert size(a) == (a["NS"], a["NL"])


def test_claims_match_the_numbers(a):
    ev = a.ev
    # levels: "many species eat at several levels"; the omnivore's level is 1 + the mean of its prey's
    assert ev("sum(1 for x in LEVELS if abs(x - round(x)) > 0.01)") > a["NS"] / 3
    prey = a["OMNI_PREY"]
    assert a["OMNI_LEVEL"] == pytest.approx(1 + sum(lv for lv, _ in prey) / len(prey), abs=0.01)
    # source: the source web goes "far beyond" the plant's direct eaters
    assert a["PLANT_N"] > 2 * a["PLANT_EATERS"]
    # sink: "most of the web below it"
    assert a["APEX_N"] > (a["NS"] - 1) / 2
    # acyclic: every link runs upward and there are no loops
    assert a["PLAIN_UP"] and a["PLAIN_CYCLES"] == 0
    # loops: "a few" loops, cannibals, and most links still point upward ("nearly acyclic")
    assert 0 < a["DC"] <= 10 and a["DSELF"] > 0 and a["DBACK"] < 0.2 * a["DL"]
    # lump: at least one set of interchangeable species
    assert a["LUMPS"] and a["LUMPED"] < a["NS"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
