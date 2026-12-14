"""The SI/SIR story (ch16-si-sir-story): each step replays its own seeded outbreak to the step it
describes, and the phrases fixed in its text hold for that outbreak."""
import math

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch16-si-sir-story")


def counts(a):
    return a.ev("tally()")


def test_steps_set_their_own_outbreak(a):
    enter(a, "mixed")
    assert a["ep"]["model"] == "SI" and a["ep"]["t"] == 0 and counts(a) == (142, 2, 0)

    enter(a, "first")
    assert a["ep"]["t"] == 4 and counts(a)[1] == a["FIRST"]["ill"][-1]
    assert 0.4 <= a["FIRST"]["passed"] / a["FIRST"]["made"] <= 0.6         # "about half of the total"

    enter(a, "doubling")
    assert a["ep"]["t"] == 8
    ill = a["SI"]["ill"][0:9:2]
    assert counts(a)[1] == ill[-1]
    assert all(1.6 <= y / x <= 2.6 for x, y in zip(ill, ill[1:]))         # "roughly double every two steps"

    enter(a, "logistic")
    si = a["SI"]
    assert a["ep"]["model"] == "SI" and counts(a) == (0, 144, 0) and a["ep"]["t"] == si["t"]
    assert abs(a["HALF"] - a["HALF_TH"]) <= 2                                # run and equations agree on the midpoint
    assert 2 <= 1 / a["LAST_P"] <= 3 and a["WAIT"] >= 8                     # "two or three steps", "unusually lucky"

    enter(a, "recovery")
    slow = a["SLOW"]
    assert a["ep"]["model"] == "SIR" and a["ep"]["t"] == a["TAKEOFF"] == slow["t"]
    assert a["SIR"]["ill"][:2] == [2, 1]   # "one ... recovered at the very first step"
    assert counts(a) == (slow["s"], slow["i"], slow["r"])

    enter(a, "sir")
    sir = a["SIR"]
    assert counts(a) == (sir["s"], 0, sir["r"])
    assert a["PEAK_TH"][0] < a["PEAK_T"] and a["PEAK_TH"][2] * 144 > a["PEAK"]   # "came later ... peak was lower"
    assert abs(sir["r"] / 144 - a["FINAL"]) < 0.04                           # "almost the same place"

    enter(a, "threshold")
    low = a["LOW"]
    assert a["LOW_B"] / a["G"] == pytest.approx(2 / 3)                       # "two thirds of a case"
    assert counts(a) == (144 - low["r"], 0, low["r"]) and 3 <= low["r"] <= 12   # near the expected 6

    enter(a, "luck")
    luck = a["LUCK"]
    assert a["B"] / a["G"] > 3 and counts(a) == (144 - luck["r"], 0, luck["r"]) and luck["r"] < 10

    enter(a, "final")
    assert a["ep"]["done"] and a["sweep"]["pts"] == a["SWEEP"]              # the chart draws the outbreaks quoted
    for r0 in a["R0S"]:
        if r0 >= 2:                                                          # "close to the curve"
            assert all(abs(f - a.ev(f"final_size({r0})")) < 0.08 for f in a["SWEEP"][r0])
    assert min(a["SW_NEAR"]) < 0.05                                          # "closer to the threshold it is common"

    enter(a, "yours")
    assert a["ep"]["model"] == "SIR" and a["ep"]["t"] == 0

    enter(a, "doubling")                                                     # scrolling back replays that step
    assert a["ep"]["model"] == "SI" and a["ep"]["t"] == 8 and counts(a)[1] == a["SI"]["ill"][8]
    assert a.ev("gamma()") == 0.0


def test_dying_out_above_threshold_is_rare(a):
    """'With R0 = 3.3 ... in a few runs in a hundred the outbreak dies out like this.'"""
    small = sum(a.ev(f"outbreak('SIR', 0.5, 0.15, seed={s})")["r"] < 20 for s in range(1, 201))
    assert 0.01 <= small / 200 <= 0.07
    assert math.log(2) / math.log(1.5) == pytest.approx(a["DBL"])
