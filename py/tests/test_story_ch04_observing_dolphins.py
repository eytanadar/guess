"""The 'building a network by watching' story: each step watches to its day and threshold (the same network
however it is reached), and the claims fixed in its text hold for the simulated sightings."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-observing-dolphins-story")


def state(a):
    found, false = a.ev("od_count()")
    return a["days"], a["cut"].value, found, false


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    enter(a, "truth")
    assert len(a.s.graph.edges) == a["OD_M"] and all(e.color == a["OD_REAL"] for e in a.s.graph.edges)
    enter(a, "day1")
    assert state(a) == (1, 10, *a["OD_DAY1"])
    enter(a, "day10")
    assert state(a) == (10, 10, *a["OD_DAY10"])
    real = [e for e in a.s.graph.edges if e.linestyle == "solid"]
    assert real and all(e.color == a["OD_REAL"] for e in real)                     # light on a dark background
    enter(a, "day100")
    assert state(a) == (100, 10, *a["OD_DAY100"]) and len(a["progress"]) == 100
    enter(a, "low")
    assert state(a) == (100, a["OD_LOW_PCT"], *a["OD_LOW"])
    enter(a, "high")
    assert state(a) == (100, a["OD_HIGH_PCT"], *a["OD_HIGH"])
    enter(a, "sweep")
    assert state(a) == (30, a["OD_CLEAN"], *a["OD_DAY30"]) and a["SWEEP"]
    enter(a, "day10")                                             # scrolling back up watches again from day 0
    assert state(a) == (10, 10, *a["OD_DAY10"])
    a.s.dispatch(story_of(a)._id, "change", "day100")             # leave mid-glide, for a step on the truth
    a.tick(3)
    enter(a, "truth")
    assert len(a.s.graph.edges) == a["OD_M"] and a["days"] < 100
    enter(a, "yours")
    assert state(a) == (0, 10, 0, 0)
    a.press("Watch 10 days")
    assert state(a) == (10, 10, *a["OD_DAY10"])
    a.press("Start again")
    assert a["days"] == 0


def test_claims_match_the_numbers(a):
    M = a["OD_M"]
    assert a["OD_DAY10"][0] > 0.95 * M and a["OD_DAY10"][1] > a["OD_DAY10"][0]    # "nearly all", more false than real
    assert a["OD_DAY100"][1] <= 2 and a["OD_PEAK"][0] < 30                         # false ties drain away after a peak
    assert a["OD_LOW"][0] == M and a["OD_LOW"][1] > 100                            # low: all real still there, many false
    assert a["OD_HIGH"][0] < 0.8 * M                                               # high: "many" real ties lost
    assert a["OD_TEN_FOUND"] > 95 and a["OD_CLEAN_FOUND"] < a["OD_TEN_FOUND"]
    assert a["OD_POD_RATE"] > a["OD_LOW_PCT"] > a["OD_STRANGER_RATE"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
