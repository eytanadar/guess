"""The 'small-world experiment' story: each step sends the round of letters it describes, and the claims
fixed in its text hold for the numbers of that round."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-milgram-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    runs, lose = a["runs"], a["lose"]
    enter(a, "society")
    assert runs == [] and a.ev("status()").endswith("no letters sent")
    enter(a, "one")
    assert runs == [([a["LETTER"]], [a["ONE"]])] and lose.value == 0
    assert a["NODE"][a["ONE"]].label == "start"
    for title, loss in (("all", 0), ("lost", 0.25), ("funnel", 0.25), ("sweep", 0.5), ("all", 0)):
        enter(a, title)
        assert lose.value == loss and runs[-1] == a.ev(f"round_of({loss})")   # the round the text quotes
    enter(a, "funnel")
    for p, c in a["TOP3"]:
        assert a["NODE"][p].label == f"{c} letters" and a["NODE"][p].labelvisible
    enter(a, "lost")                                             # scrolling back hides the funnel labels
    assert not any(a["NODE"][p].labelvisible for p, _c in a["TOP3"])
    a.call("length_chart(); sweep_charts()")                         # both charts draw for this state
    a.press("Send 96 letters")
    enter(a, "yours")
    assert runs == [] and lose.value == 0.25


def test_claims_match_the_numbers(a):
    ev = a.ev
    # one: uses all three kinds; "only the last two steps ... neighbour to neighbour"
    hops = a["HOPS"]
    assert set(hops) == {"neighbour", "colleague", "far"} and hops[-3] != "neighbour"
    assert hops[-2:] == ["neighbour", "neighbour"] and len(hops) > a["TRUE_DIST"][a["ONE"]]
    # all: every letter arrives; "about twice as many steps as they need"
    assert a["ALL"] == 96 and 1.7 < a["ALL_MEAN"] / a["ALL_SHORT"] < 2.4
    # lost: close to Milgram's 18 of 96 and 5.9 steps; survivors shorter than the same letters without losses
    assert ev("round_of(0)[1] == round_of(0.25)[1]")                     # "the same 96 letters as before"
    assert abs(a["LOST"] - 18) <= 3 and abs(a["LOST_MEAN"] - 5.9) < 1 and a["LOST_MEAN"] < a["ALL_MEAN"] - 1
    # funnel: most arrivals through "just three" of the target's acquaintances; all 96 through a few
    assert sum(c for _p, c in a["TOP3"]) >= 0.8 * a["LOST"] and a["TOP3"][0][1] >= a["LOST"] / 2
    assert len(a["LAST0"]) <= ev("G.degree(TARGET)") // 2
    # sweep: arrivals and lengths both fall from 0 to 0.5
    r0, r5 = ev("row(0)"), ev("row(0.5)")
    assert r0[1] == 100 and r5[1] < 5 and r5[2] < r0[2] - 2
    assert a["HALF"] < 10 and a["HALF_MEAN"] < a["LOST_MEAN"]
