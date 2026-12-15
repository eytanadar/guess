"""The 'Two diseases, and complex contagion' story: each step plays the run it describes, and the claims
fixed in its text hold for the numbers of that run."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch16-complex-contagion-story")


def red_blue_both(a):
    return a.ev("(sum(co['A'].values()), sum(co['B'].values()), sum(1 for i in co['adj'] if co['A'][i] and co['B'][i]))")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "two")
    assert a["mode"].tab == "Two diseases" and a["co"]["gen"] == 0 and not a["helping"].on
    enter(a, "alone", ticks=400)
    assert not a["helping"].on and red_blue_both(a) == a["ALONE"]          # the run on screen is the one quoted
    enter(a, "together", ticks=400)
    assert a["helping"].on and red_blue_both(a) == a["HELPED"]
    enter(a, "jump")
    assert a["mode"].tab == "Simulate the jump" and red_blue_both(a) == a["HELPED"]
    assert a.ev("co_sweep_chart()") is not None
    for title, label, m in (("ideas", "CLUSTERED", 2), ("shortcuts", "FEW", 1), ("slower", "FEW", 2),
                            ("stall", "RANDOM", 2), ("sweep", "RANDOM", 2)):
        enter(a, title, ticks=400)
        assert a["ring"]["label"] == a[label] and a["m_sl"].value == m, title
        want = a["STEPS"][a[label], m]                    # played to the end (cx_step adds a last flat
        assert a["cx"]["curve"][:len(want)] == want and a["cx"]["curve"][-1][1] == want[-1][1], title  # point if it stalls)
    assert a["mode"].tab == "Shortcuts help or hurt" and a.ev("cx_sweep_chart()") is not None
    enter(a, "together", ticks=400)                                              # scrolling back replays the run
    assert a["mode"].tab == "Two diseases" and red_blue_both(a) == a["HELPED"]
    enter(a, "yours")
    assert a["ring"]["label"] == a["CLUSTERED"] and a["m_sl"].value == 2 and a["cx"]["curve"] == [(0, 4)]


def test_claims_match_the_numbers(a):
    ev, P, N = a.ev, a["P"], a["CO_N"]
    # two: p is "a little above the threshold"
    assert 1 / a["CO_C"] < P < 1.5 / a["CO_C"]
    # alone: both take off in this run; red takes off "in only" a minority of runs
    alone, helped = a["ALONE"], a["HELPED"]
    assert alone[0] > N // 10 and alone[1] > N // 10 and a["OFF_A"] < a["TRIES"] / 2
    # together: help makes "little difference" to taking off, "a large difference" to how far
    assert helped[0] > 1.5 * alone[0] and helped[2] > 2 * alone[2]
    assert 0 <= a["OFF_H"] - a["OFF_A"] <= 10
    assert a["SIZE_H"] > 1.3 * a["SIZE_A"] and a["BOTH_H"] > 3 * a["BOTH_A"]
    # jump: alone "follows the theory roughly"; helped "jumps" from small to large where alone is small
    for p, al, *_r in a["SW"]:
        assert abs(al - ev(f"theory_alone({p})")) < 0.12, p
    assert a["H_LO"] < 0.15 and a["H_HI"] > 0.4 and a["A_HI"] < 0.15 and a["P_HI"] - a["P_LO"] <= 0.03
    assert a["HALF_A"] > a["P_HI"]
    # ideas / shortcuts: two places a step each way against three on the plain ring
    S = a["STEPS"]
    CL, FEW, RAND = a["CLUSTERED"], a["FEW"], a["RANDOM"]
    n = a["CX_N"]
    assert S[CL, 2][-1] == (math.ceil((n - 4) / 4), n) and S[CL, 1][-1] == (math.ceil((n - 4) / 6), n)
    # shortcuts: "far round the ring"; much faster with one contact
    assert 0.03 < a["SHORT"] / a["CX_EDGES"] < 0.07 and S[FEW, 1][-1][0] < S[CL, 1][-1][0] / 2
    # slower: shortcuts "help much less" with two contacts; stall: fully rewired it "stops where it began"
    assert S[FEW, 2][-1][1] == n
    assert (S[CL, 2][-1][0] - S[FEW, 2][-1][0]) / S[CL, 2][-1][0] < (S[CL, 1][-1][0] - S[FEW, 1][-1][0]) / S[CL, 1][-1][0] / 2
    assert S[RAND, 2] == [(0, 4)] and S[RAND, 1][-1][1] == n
    # sweep: simple always gets faster; two contacts reach everyone up to FULL, then fall away
    cw = a["CW"]
    assert all(t2 <= t1 for (_p, _f, t1), (_q, _g, t2) in zip(cw, cw[1:]))
    assert a["F_AT"][0.3] < 0.5 and a["F_AT"][1.0] < 0.05 and a["FULL"] < 0.3
