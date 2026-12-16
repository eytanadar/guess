"""The 'networks from records' story: each step shows its network (Florence, with or without a family, or
a week of email), and the claims fixed in its text hold for the data."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-florentine-and-email-story")


def press(a, text):
    """The story's own button (the explainer's buttons, made first, have the same words)."""
    w = [w for w in a.s.gui.widgets.values() if w.kind == "button" and w._state.get("text") == text][-1]
    a.s.dispatch(w._id, "click")
    assert not a.errors(), a.errors()


def shown(a):
    return (a.ev("graphNames()[0]"), len(a.s.graph.nodes), len([e for e in a.s.graph.edges if e.visible]))


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "families")
    assert shown(a) == ("Florence", 15, 20) and a.node("Medici").color == a["fl_PLAIN"]
    enter(a, "medici")
    assert a.node("Medici").color == a["fl_YELLOW"]
    assert len([e for e in a.s.graph.edges if e.color == a["fl_AMBER"]]) == 6
    enter(a, "between")
    assert a.node("Medici").size > 2 * a.node("Strozzi").size
    enter(a, "without")
    assert shown(a) == ("Florence", 14, 14)
    assert {n.name for n in a.s.graph.nodes if n.color == a["fl_CYAN"]} == set(a["fl_CUT"])
    enter(a, "strozzi")
    assert shown(a) == ("Florence", 14, 16) and a.s.graph.getNodeByName("Medici") is not None
    enter(a, "email")
    assert shown(a) == ("email", 24, a["fl_WK"][0]["emails"])
    amber = {frozenset((e.node1.name, e.node2.name)) for e in a.s.graph.edges if e.color == a["fl_AMBER"]}
    assert len(amber) == a["fl_WK"][0]["cross"]
    enter(a, "week1")
    assert shown(a)[2] == a["fl_WK"][1]["emails"] and a["week_pick"].value == 1
    enter(a, "week3")
    assert shown(a)[2] == a["fl_WK"][3]["emails"]
    enter(a, "weeks")                                         # the weeks play through to week 4
    assert a["week_pick"].value == 4 and a["fl_view"]["step"] == "week 4"
    enter(a, "weeks", ticks=1)                                # leave mid-play for Florence (rule 10)
    enter(a, "without", ticks=0)
    a.tick(50)
    assert shown(a) == ("Florence", 14, 14) and a["fl_view"]["step"] == "without the Medici"
    enter(a, "yours")
    assert shown(a) == ("Florence", 15, 20)
    press(a, "Remove the Medici")
    assert shown(a)[1] == 14 and "3" in a.ev("fl_live()")
    a.set("slider", "email: week", 3)
    assert shown(a) == ("email", 24, a["fl_WK"][3]["emails"])
    press(a, "Restore")
    assert shown(a) == ("Florence", 15, 20)


def test_claims_match_the_numbers(a):
    bc = a["BC"]
    # the Medici: most ties; "about half" of the shortest chains; next family far behind
    assert a["fl_BY_DEG"][0] == "Medici" and a["fl_NEXT_DEG"] < a["fl_DEG"]["Medici"]
    assert a["fl_HALF"] and bc[a["fl_BC_NEXT"]] < bc["Medici"] / 2
    # without the Medici: pieces; the largest "still holds most of the families"
    assert len(a["fl_NO_MED"]) == 3 and len(a["fl_NO_MED"][0]) > 14 / 2
    # the Strozzi: "as many as any family but the Medici", and the network holds
    assert a["fl_DEG"]["Strozzi"] == a["fl_NEXT_DEG"] and len(a["fl_NO_STR"]) == 1
    wk = a["fl_WK"]
    # week 1 and week 4 stay within teams; week 3 is mostly across; week 4 is the quietest
    assert wk[1]["cross"] == 0 and wk[4]["cross"] == 0 and wk[3]["cross"] > wk[3]["pairs"] / 2
    assert wk[4]["emails"] == min(wk[k]["emails"] for k in (1, 2, 3, 4))
    assert wk[2]["cross"] > 0


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
