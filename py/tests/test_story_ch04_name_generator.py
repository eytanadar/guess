"""The 'name generator' story: each step sets its question, glides the limit on names to its value and marks
what it talks about, and the claims fixed in its text hold for the invented survey."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-name-generator-story")


def state(a):
    return a["question"], int(a["limit"].value), len(a.s.graph.edges)


def yellow(a):
    return sorted(n.name for n in a.s.graph.nodes if n.color == a["ng_YELLOW"])


def test_steps_set_their_state(a):
    F, ADV = a["ng_FRIENDS"], a["ng_ADVICE"]
    assert len(story_of(a)._children) == 7
    enter(a, "names")
    assert state(a) == (F, 11, a["ng_FREE"]["m"]) and yellow(a) == [a["ng_ONE"]]
    assert len([e for e in a.s.graph.edges if e.color == a["ng_AMBER"]]) == a["ng_FREE"]["outs"][a["ng_ONE"]]
    enter(a, "returned")
    amber = len([e for e in a.s.graph.edges if e.color == a["ng_AMBER"]])
    assert amber == pytest.approx((1 - a["ng_FREE"]["recip"]) * a["ng_FREE"]["m"], abs=1)
    enter(a, "hubs")
    assert yellow(a) == sorted(a["ng_TOP5"])
    enter(a, "eight", ticks=1)                         # the limit glides down one name at a time
    assert 8 < int(a["limit"].value) < 11
    a.tick(200)
    assert state(a) == (F, 8, a["ng_EIGHT"]["m"]) and yellow(a) == sorted(a["ng_TOP5"])
    enter(a, "three")
    assert state(a) == (F, 3, a["ng_THREE"]["m"])
    assert max(n.outdegree for n in a.s.graph.nodes) == 3
    enter(a, "advice")
    assert state(a) == (ADV, 11, a["ng_ADV"]["m"]) and yellow(a) == [a["ng_ADV_TOP"]]
    enter(a, "eight", ticks=2)                         # leave mid-glide (rule 10) for another question
    enter(a, "names", ticks=0)
    a.tick(200)
    assert state(a) == (F, 11, a["ng_FREE"]["m"])
    enter(a, "yours")
    assert state(a) == (F, 8, a["ng_EIGHT"]["m"])
    a.set("dropdown", "Question", ADV)
    assert a["question"] == ADV and "Advice runs one way" in a.ev("survey_text()")


def test_claims_match_the_numbers(a):
    T, FR, E8, T3, ADV = a["ng_TRUE_DEG"], a["ng_FREE"], a["ng_EIGHT"], a["ng_THREE"], a["ng_ADV"]
    top5 = a["ng_TOP5"]
    # hubs: the survey records "never more" than the truth; the longest list is far above the median
    assert all(FR["outs"][s] <= T[s] for s in a["STUDENTS"])
    assert FR["out_max"] > 4 * a["ng_MEDIAN_TRUE"]
    # eight: the five all record exactly eight; in-degree "still" near its uncapped value
    assert E8["top5"] == [8] * 5 and all(T[s] > 8 for s in top5)
    assert E8["in_max"] > 8 and E8["in_max"] >= FR["in_max"] - 3
    # three: fewer returned; in-degree still spread out past the cap
    assert T3["recip"] < E8["recip"] < FR["recip"] and T3["in_max"] > 3 * 3
    # advice: one way; asked by many
    assert ADV["recip"] < 0.25 and ADV["in_max"] > 5 * ADV["out_max"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
