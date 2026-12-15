"""The 'Properties of power laws' story: each step shows the values (or the ASes) it describes, and the
claims fixed in its text hold for the numbers of that step."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch10-power-law-properties-story")


def shown(a):
    return sum(1 for v in a.s.graph.nodes if v.visible)


def test_steps_set_their_state(a):
    N = a["N_DRAW"]
    assert len(story_of(a)._children) == 9
    for title, alpha, n in (("ten", 2.5, 10), ("record", 2.5, a["BIG_AT"]), ("all", 2.5, N),
                            ("steep", 3.5, N), ("shallow", 1.8, N), ("long", 2.5, N)):
        enter(a, title)
        assert a["mode"] == "Moments" and a["exponent"].value == alpha and a["smp"]["seed"] == 1
        assert a["smp"]["shown"] == n and shown(a) == n
        assert a["smp"]["vals"] == a.ev(f"draw_values({alpha}, N_DRAW, 1)")
    assert a["smp"]["sim"] is a["SIM_RUNS"] and a.ev("sim_chart()") is not None
    enter(a, "record")                                                   # back up: the record is the newest, ringed red
    big = a.node(f"x{a['BIG_AT'] - 1}")
    assert a["smp"]["shown"] == a["BIG_AT"] and big.strokecolor == "220,30,30" and big.labelvisible
    assert a["smp"]["sim"] is None
    enter(a, "top")
    assert a["mode"] == "Top-heavy" and a["share"].value == 20 and len(a.s.graph.nodes) == len(a["AS_DEGREES"])
    orange = [v for v in a.s.graph.nodes if v.color == "245,130,40"]
    assert len(orange) == round(0.2 * len(a["AS_DEGREES"])) and a.ev("top_chart()") is not None
    enter(a, "few")
    assert a["share"].value == 5 and sum(1 for v in a.s.graph.nodes if v.color == "245,130,40") == 15
    a.set("slider", "exponent α", 3.0)                                   # the reader changes things ...
    a.press("New sample")
    enter(a, "all")                                                      # ... and the story puts them back
    assert a["mode"] == "Moments" and a["exponent"].value == 2.5 and a["smp"]["seed"] == 1
    assert a["smp"]["shown"] == N and len(a.s.graph.nodes) == N
    enter(a, "yours")
    assert a["mode"] == "Moments" and a["smp"]["shown"] == 0


def test_leaving_a_step_mid_glide():
    """A glide still revealing values must not run on into a step on the Internet sample."""
    a = App("ch10-power-law-properties-story")
    enter(a, "ten")
    a.s.dispatch(story_of(a)._id, "change", "all")                       # scroll on, and away before it finishes
    a.tick(2)
    assert 10 < a["smp"]["shown"] < a["N_DRAW"]
    enter(a, "top")
    assert a["mode"] == "Top-heavy" and not a.errors()
    assert a.ev("getTimer('story')") is None


def test_claims_match_the_numbers(a):
    ev = a.ev
    N = a["N_DRAW"]
    vals = a["VALS_BASE"]
    # ten: "nothing looks strange", most values are small
    assert a["TEN"][2] < 5 and a["TEN_SMALL"] > 5
    # record: the largest value of all, a new record that moves every average
    big = vals[a["BIG_AT"] - 1]
    assert big == max(vals) and a["BIG_AT"] in a["RECORD_AT"]
    assert a["AFTER"][0] > a["BEFORE"][0] and a["AFTER"][1] / a["BEFORE"][1] > 3
    # all: the mean "near its limit"; the mean square has none, and moves about
    assert abs(a["ALL"][N][0] - ev("limit(2.5, 1)")) < 0.15 * ev("limit(2.5, 1)") and ev("limit(2.5, 2)") is None
    assert a["ALL"][200][1] < a["AFTER"][1] and a["ALL"][N][1] > a["ALL"][200][1]
    # steep: both have limits; the largest is "only" small; "too small to move the averages much"; below its limit
    assert ev("limit(3.5, 2)") is not None and a["STEEP"][N][2] < 10
    assert abs(a["STEEP"][N][0] - ev("limit(3.5, 1)")) < 0.05
    assert abs(a["STEEP"][N][1] - a["STEEP"][100][1]) < 0.2 < ev("limit(3.5, 2)") - a["STEEP"][N][1]
    # shallow: no limit for the mean; one value is a large share of the total
    assert ev("limit(1.8, 1)") is None and a["SHALLOW_TOP_SHARE"] > 0.1
    # long: below 3 the mean square keeps climbing; at 3.5 it "creeps up towards" its limit
    for alpha in (2.2, 2.5, 2.6):
        assert ev(f"sim_at({alpha}, 100000)") > 2 * ev(f"sim_at({alpha}, 1000)")
    assert ev("sim_at(3.5, 1000)") < ev("sim_at(3.5, 100000)") < ev("limit(3.5, 2)")
    # top: the Internet and blogs "hold about as much" as the sample; the grid is "far less top-heavy"
    here = ev("w_of_p(AS_DEGREES, 0.2)")
    for name in ("INTERNET", "BLOGS"):
        assert abs(a[name][1][0.2] - here) < 0.06
    assert a["GRID"][1][0.2] < here - 0.25
    # few: "just" a few percent of the Internet's ASes hold half; the grid needs far more
    assert a["HALF_INTERNET"] < 0.05 and a["HALF_GRID"] > 5 * a["HALF_INTERNET"]


def test_no_line_reads_as_a_numbered_list(a):
    for title in [s._state["title"] for s in story_of(a)._children]:
        step = next(s for s in story_of(a)._children if s._state["title"] == title)
        for w in step._children:
            if w.kind == "markdown":
                text = str(w._state.get("text", ""))
                assert not [ln for ln in text.splitlines() if re.match(r"^\s*\d+\.\s", ln)], title
