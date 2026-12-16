"""The rivers story: each step sets its own threshold, route, loop or lines, and the claims fixed in its
text hold for the basin."""
import math
import re

import networkx as nx
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch02-river-trees-story")


def net(a):
    return a.ev("current_net()")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    for title, t in (("basin", 4), ("every", 1), ("rivers", 40), ("basin", 4), ("rivers", 40), ("every", 1)):
        enter(a, title)
        assert a["threshold"].value == t and a["picked"] is None and not a["extra"], title
        assert a.ev("sum(1 for e in g.edges if e.visible)") == a.ev(f"visible_at({t})")
    enter(a, "loop")
    assert len(a["extra"]) == 1 and a["picked"].name == a["START"].name and a["threshold"].value == 4
    assert len(list(nx.all_simple_paths(net(a), a["START"].name, a["OUT"].name))) == a["LOOP_ROUTES"]
    enter(a, "one")
    assert not a["extra"] and a["picked"].name == a["START"].name and nx.is_tree(net(a))
    enter(a, "loop")
    enter(a, "rivers")                                   # leaving the loop step takes the loop away
    assert not a["extra"] and nx.is_tree(net(a)) and a["picked"] is None
    enter(a, "lines")
    assert set(a["lines"].results) == {0} and a["lines"].angle == 0
    enter(a, "directions", ticks=400)
    assert set(a["lines"].results) == {0, 45, 90, 135}
    enter(a, "basin")
    assert not a["lines"].results
    enter(a, "yours")
    assert a["threshold"].value == 4 and not a["extra"] and a["picked"] is None


def test_leaving_mid_glide_is_safe(a):
    enter(a, "basin")
    enter(a, "rivers", ticks=2)
    assert a["threshold"].value < 40
    enter(a, "loop", ticks=50)
    assert a["threshold"].value == 4 and len(a["extra"]) == 1
    enter(a, "directions", ticks=1)
    enter(a, "every", ticks=200)
    assert a["threshold"].value == 1 and not a["lines"].results and not a["extra"]


def test_claims_match_the_numbers(a):
    # basin and every: a tree, one fewer edge than points; the outlet drains everything
    assert a["NSEG"] == a["NPTS"] - 1 and a["area"][a["OUTLET"]] == a["NPTS"]
    # every: "about half" drain fewer than 4 cells
    assert a["SMALL_WORDS"] == "about half" and 0.45 <= a["SMALL"] <= 0.55
    # rivers: "only" the trunks are left
    assert a.ev("visible_at(40)") < a.ev("visible_at(4)") / 2
    # one: exactly one route; loop: more than one
    assert a["LOOP_ROUTES"] >= 2
    # lines: horizontal lines underestimate; directions: the average is "much closer"
    true, e0, eall = a["TRUE4"], a["EST0"], a["EST_ALL"]
    assert e0 < true
    assert abs(eall - true) < abs(e0 - true) / 2
    assert a["EST_ALL"] == pytest.approx(math.pi * a["SPACING"] * sum(a["CROSS"].values()) / 8)


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
