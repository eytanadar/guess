"""The 'brain networks from correlations' story: each step glides the threshold to its value and marks what it
talks about, and the claims fixed in its text hold for the simulated activity."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-functional-brain-story")


def at(a):
    return round(a["cut"].value, 2), len(a.s.graph.edges)


def test_steps_set_their_state(a):
    FB = a["FB"]
    assert len(story_of(a)._children) == 9
    enter(a, "regions")
    assert len(a.s.graph.edges) == 0
    enter(a, "activity")
    assert len(a.s.graph.edges) == 0 and a["picked"] == a["FB_PICK"]
    assert {a.node(n).color for n in (a["FB_PICK"], a["FB_NEAR"], a["FB_FAR"])} == {a["FB_YELLOW"], a["FB_CYAN"], a["FB_AMBER"]}
    a.call("series_chart()")
    enter(a, "threshold")
    assert at(a) == (0.5, FB[0.5]["m"]) and a.node(a["FB_PICK"]).size == 16          # highlight cleared
    enter(a, "lower")
    assert at(a) == (0.3, FB[0.3]["m"])
    assert sum(1 for e in a.s.graph.edges if e.color == a["FB_AMBER"]) == FB[0.3]["cross"]
    enter(a, "low")
    assert at(a) == (0.1, FB[0.1]["m"]) and not any(e.color == a["FB_AMBER"] for e in a.s.graph.edges)
    a.s.dispatch(story_of(a)._id, "change", "high")             # leave mid-glide
    a.tick(3)
    enter(a, "regions")
    assert len(a.s.graph.edges) == 0
    enter(a, "high")
    assert at(a) == (0.6, FB[0.6]["m"])
    enter(a, "matrix")
    assert at(a) == (0.3, FB[0.3]["m"])
    a.call("showMatrix(order=system)")
    enter(a, "sweep")
    assert at(a) == (0.4, FB[0.4]["m"]) and len(a["sweep"]) == 19
    enter(a, "yours")
    assert at(a) == (0.5, FB[0.5]["m"])
    a.click(a["FB_FAR"])
    assert a["picked"] == a["FB_FAR"]


def test_claims_match_the_numbers(a):
    FB = a["FB"]
    assert a["regions"][a["IDX"][a["FB_NEAR"]]][1] == "visual" and a["FB_R_NEAR"] > 0.5     # same system, follows it
    assert a["FB_R_FAR"] < 0.2                                                               # "goes its own way"
    assert FB[0.5]["cross"] == 0 and FB[0.5]["groups"] == 4 and FB[0.5]["nmi"] > 0.99       # "exactly the four"
    assert FB[0.3]["ma"] > FB[0.3]["cross"] / 2                                             # most cross ties motor-auditory
    assert FB[0.1]["cross"] > FB[0.1]["m"] / 2 and FB[0.1]["pct"] > 50                      # "most of the edges"
    assert FB[0.6]["groups"] > 8 and FB[0.6]["alone"] > 5                                   # "broken into fragments"
    ex = a["FB_EXACT"]
    assert ex and ex[0] > 0 and ex[-1] < 0.9 and a["FB_SW0"] < 50                          # falls off on both sides
    assert ex == [round(ex[0] + 0.05 * k, 2) for k in range(len(ex))]                       # one unbroken range
    assert ex[0] <= a["FB_GOOD"] <= ex[-1]                                                  # "inside the good range"


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
