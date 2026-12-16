"""The 'sociograms' story: each step shows its kind of tie in its layout, and the claims fixed in its text
hold for the invented class."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-sociograms-story")


def shown(a):
    return sorted({e.tie for e in a.s.graph.edges if e.visible}), sum(1 for e in a.s.graph.edges if e.visible)


def seated(a):
    return all((n.x, n.y) == (a["seat"][n.name][0] * 120, a["seat"][n.name][1] * 110) for n in a.s.graph.nodes)


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    enter(a, "sociogram")
    assert shown(a) == (["best friends"], len(a["friends"])) and not seated(a)
    assert all(e.color == "215,215,215" for e in a.s.graph.edges if e.visible)       # light on a dark background
    enter(a, "crossing")
    yellow = [e for e in a.s.graph.edges if e.color == a["SO_YELLOW"]]
    assert len(yellow) == len(a["SO_CROSS"]) == 1
    enter(a, "seats")
    assert shown(a) == (["seat neighbours"], len(a["near"])) and seated(a)
    enter(a, "friends-seated")
    assert shown(a)[0] == ["best friends"] and seated(a)
    enter(a, "recess")
    assert shown(a) == (["recess playmates"], len(a["play"])) and not seated(a)
    enter(a, "crossing")                                     # scrolling back: the yellow edge again, nothing else
    assert sum(1 for e in a.s.graph.edges if e.color == a["SO_YELLOW"]) == 1
    enter(a, "all")
    assert shown(a)[1] == a["SO_ALL"] and not any(e.color == a["SO_YELLOW"] for e in a.s.graph.edges)
    enter(a, "yours")
    a.set("dropdown", "Show ties", "seat neighbours")
    a.set("dropdown", "Place children", "Seats in the classroom")
    assert shown(a)[0] == ["seat neighbours"] and seated(a)
    assert "seat neighbours" in a.ev("so_status()")


def test_claims_match_the_numbers(a):
    bb, gg, bg, r = a["SO_F"]
    assert bg == 1 and r > 0.9                              # crossing: "just one", "about as high as it can be"
    assert abs(a["SO_S"][3]) < 0.15                         # seats: "close to zero"
    assert a["SO_S"][2] > len(a["near"]) / 3
    assert a["SO_FRIENDS_NEAR"] < len(a["friends"]) / 3     # friends-seated: "only ... the rest stretch across"
    assert a["SO_S"][3] < a["SO_P"][3] < a["SO_F"][3]       # recess: "between the friendships and the seats"
    assert 0 < a["SO_P"][2] < len(a["play"]) / 4             # recess: "mostly ... but not always"
    assert a["SO_TWICE"] > 0 and min(a["SO_S"][3], a["SO_P"][3]) < a["SO_A"][3] < a["SO_F"][3]   # all: a blend


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
