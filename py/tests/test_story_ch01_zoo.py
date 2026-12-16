"""The 'what is a network?' story: each step loads its network and marks its node, and the claims fixed
in its text hold for the data."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch01-zoo-story")


def yellow(a):
    return sorted(n.name for n in a.s.graph.nodes if n.color == a["zo_YELLOW"])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 6
    enter(a, "small")
    assert (a["current"], yellow(a), a.node("H").color) == (a["zo_TOY"], ["D"], a["zo_CYAN"])
    enter(a, "airports")
    assert a["current"] == a["zo_AIR"] and yellow(a) == ["ATL"]
    assert len([e for e in a.s.graph.edges if e.color == a["zo_AMBER"]]) == 153
    enter(a, "papers")
    assert a["current"] == a["zo_PAP"] and yellow(a) == [a["zo_P"]["cited"]]
    enter(a, "karate")
    assert a["current"] == a["zo_KAR"] and {n.name for n in a.s.graph.nodes if n.strokecolor == a["zo_YELLOW"]} == {"n0", "n33"}
    enter(a, "food")
    assert a["current"] == a["zo_FOOD"] and yellow(a) == [a["zo_FTOP"]]
    assert sum(1 for n in a.s.graph.nodes if n.color == a["zo_CYAN"]) == len(a["zo_BASAL"])
    enter(a, "yours")
    assert a["current"] == a["zo_TOY"] and yellow(a) == []
    enter(a, "small")                                  # back from "your turn" on the same network: marked again
    assert yellow(a) == ["D"]
    enter(a, "yours")
    a.set("dropdown", "Network", a["zo_KAR"])
    assert a["current"] == a["zo_KAR"] and len(a.s.graph.nodes) == 34


def test_claims_match_the_numbers(a):
    A, P, K, F = a["zo_A"], a["zo_P"], a["zo_K"], a["zo_F"]
    assert a["zo_LONE"] == ["H"] and a["zo_HUB_NB"] == ["B", "C", "E", "F"]
    # airports: "a few hubs and many small airports"
    assert a["zo_HUNDRED"] < 0.05 * A["n"] and a["zo_FEW"] > A["n"] / 2
    # papers: directed; "most papers are cited far less"; in pieces
    assert P["directed"] and P["in"][P["cited"]] > 10 * P["m"] / P["n"] and P["pieces"] > 1
    # karate: the two best-connected are the instructor and the officer, on opposite sides
    assert a["zo_KTOP"] == ["n33", "n0"] and a["zo_KTOP_SIDES"] == ["Officer", "Mr. Hi"]
    # food web: basal species eat nothing
    assert F["directed"] and all(a["zo_FG"].in_degree(v) == 0 for v in a["zo_BASAL"])
    assert not K["directed"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
