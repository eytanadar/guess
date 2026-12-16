"""The 'ego-centered surveys' story: each step interviews its own people or picks its own person, and the
claims fixed in its text hold for the town's numbers."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-ego-networks-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    enter(a, "town")
    assert a["egos"] == [] and a["person"] is None
    enter(a, "one")
    assert a["egos"] == [a["EGO"]] and a.node(a["EGO"]).color == "220,40,40"
    enter(a, "ten")
    assert a["egos"] == a["TEN"] and a["estimates"][-1][1] == pytest.approx(a["TEN_K"])
    enter(a, "hundred")
    assert len(a["egos"]) == a["ALL_N"] and a["estimates"] == a["RUN"]
    a.call("ego_chart()")
    enter(a, "ten")                                                    # scrolling back starts over
    assert a["egos"] == a["TEN"]
    enter(a, "names")
    assert a["egos"] == [] and a["person"].name == a["WHO"] and a.node(a["WHO"]).color == a["CYAN"]
    assert sum(1 for n in a.s.graph.nodes if n.color == "220,40,40") == len(a["HITS"])
    enter(a, "lists")
    assert len(a["trials"]) == 30 and a["share"].value == 10
    enter(a, "yours")
    assert a["person"] is None and a["egos"] == [] and a["trials"] == []
    a.click("p0")
    assert a["person"].name == "p0" and a.node("p0").color == a["CYAN"]
    a.press("Interview 10 more")
    assert len(a["egos"]) == 10


def test_leaving_mid_glide(a):
    enter(a, "hundred", ticks=2)
    enter(a, "names", ticks=0)
    enter(a, "hundred")
    assert a["estimates"] == a["RUN"]


def test_claims_match_the_numbers(a):
    tk, tc = a["TRUE_K"], a["TRUE_C"]
    # one: the ego's clustering is near the town's
    assert a["EGO_T"] > 0 and abs(a["EGO_T"] / a["EGO_PAIRS"] - tc) < 0.05
    # ten: "the clustering is close and the degree some way off" (chosen in code)
    # hundred: clustering steady, degree wanders and ends low; degrees spread more than clustering
    assert a["C_HI"] - a["C_LO"] < 0.05 and a["K_HI"] - a["K_LO"] > 1.5
    assert a["K_END"] < tk and a["MISSED"] > 0 and a["CV_K"] > 1.4 * a["CV_C"]
    # lists: "right on average, but any one list is off by a good deal"; longer lists help
    sp, n = a["SPREAD"], a["TRUE_N"]
    assert abs(sp[10][0] - n) < 0.1 * n and sp[10][1] > 0.15 * n
    assert sp[2][1] > sp[10][1] > sp[30][1]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
