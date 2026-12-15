"""The 'Hierarchical clustering' story: each step shows the merges or cut it describes, and the claims fixed
in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-hierarchical-clustering-story")


def state(a):
    return (a.ev("hc['net']"), a.ev("hc['link']"), a.ev("mode.tab"))


def test_steps_set_their_state(a):
    K, P = a["KARATE"], a["PLANTED"]
    AVG, SINGLE, COMPLETE = a["AVG"], a["SINGLE"], a["COMPLETE"]
    M, C, L = a["MERGE"], a["CUT"], a["LINKAGE"]
    assert len(story_of(a)._children) == 10
    for title, want, t, k in (
            ("alone", (K, AVG, M), 0, None), ("first", (K, AVG, M), a["T_FIRST"], None),
            ("tree", (K, AVG, M), a["T_TREE"], None), ("two", (K, AVG, C), None, 2),
            ("best", (K, AVG, C), None, a["BEST"]), ("single", (K, SINGLE, C), None, 2),
            ("complete", (K, COMPLETE, C), None, 2), ("planted", (P, AVG, C), None, a["P_BEST"]),
            ("harder", (P, SINGLE, L), None, a["PS_BEST"]),
            ("first", (K, AVG, M), a["T_FIRST"], None)):                  # scrolling back
        enter(a, title, ticks=300)
        assert state(a) == want, title
        assert a["netpick"].value == want[0] and a["linkpick"].value == want[1], title
        if t is not None:
            assert a.ev("hc['t']") == t, title
        else:
            assert a.ev("int(kslider.value)") == k, title
    enter(a, "two", ticks=300)                                             # the odd member is ringed, in amber
    assert all(a.ev(f"g.getNodeByName(hc['names'][{x}]).strokewidth") == 5 for x in a["WRONG"])
    enter(a, "single", ticks=300)
    assert all(a.ev(f"g.getNodeByName(hc['names'][{x}]).strokewidth") == 5 for x in a["S_STRAY"])
    enter(a, "harder", ticks=300)
    assert a.ev("sim_chart()") is not None and a.ev("tree_now()") is not None
    enter(a, "yours", ticks=300)
    assert state(a) == (K, AVG, M) and a.ev("hc['t']") == 0


def test_leaving_a_step_mid_glide(a):
    """Scrolling on before a step's animation ends (here onto another network) must not let it run on."""
    enter(a, "alone", ticks=300)
    enter(a, "tree", ticks=2)                                              # still merging
    assert a.ev("hc['t']") < a["T_TREE"]
    enter(a, "planted", ticks=300)
    assert state(a) == (a["PLANTED"], a["AVG"], a["CUT"]) and a.ev("int(kslider.value)") == a["P_BEST"]
    enter(a, "harder", ticks=1)                                            # still cutting
    k = a.ev("int(kslider.value)")
    assert k != a["PS_BEST"]
    enter(a, "alone", ticks=300)                                           # a jump back: no glide of its own
    assert state(a) == (a["KARATE"], a["AVG"], a["MERGE"]) and a.ev("hc['t']") == 0
    assert a.ev("int(kslider.value)") == k                                 # the cut glide did not run on


def test_claims_match_the_numbers(a):
    ev = a.ev
    # alone: the first join is "the highest of any pair", and the overlap arithmetic is right
    assert abs(a["OVERLAP"] / ((a["KA"] + 1) * (a["KB"] + 1)) ** 0.5 - a["SIM1"]) < 1e-9
    assert a["JOINS"] >= 1                                                  # "some of these join a member to a group"
    # tree: 10 groups after N - 10 joins; the last join of all is between "the two halves"
    assert sum(a["TEN"]) == a["N"] and len(a["TEN"]) == 10 and a["SIM_TOP"] < a["SIM_TREE"]
    # two: "the two factions ... apart from member 8"
    assert len(a["WRONG"]) == 1 and a["NMI2"] > 0.8
    # best: more groups than two, higher Q, each "within one faction" apart from the same member
    assert a["BEST"] > 2 and a["QB"] > a["Q2"] and a["MIXED"] == a["WRONG"] and a["NMIB"] < a["NMI2"]
    # single: one lone member with one friend; "everyone else ... one group"
    assert [len(x) for x in a["S_TWO"]] == [33, 1] and a["S_DEG"] == [1] and a["S_NMI2"] < 0.1
    # complete: the last joins are ties at similarity 0, so the cut into two is arbitrary
    assert a["Z"] >= 2 and a["C_TWO"] == [29, 5] and len(a["C_SMALL"]) == 5
    # the table's "usually the safest": average linkage has the best NMI at two groups
    rows = a["ROWS"]
    assert rows[a["AVG"]]["nmi2"] == max(r["nmi2"] for r in rows.values())
    # planted: the cut into two lumps two planted groups together; the best cut is the planted groups
    assert a["P_LUMPED"]                                                    # "two of the planted groups lumped together"
    assert a["P_BEST"] == 3 and a["P_NMI"] > 0.999
    # harder: single linkage "does worse" and leaves strays; the strays' degrees are not low
    assert a["PS_NMI"] < a["P_NMI"] and len(a["PS_STRAY"]) >= 1
    assert min(a["PS_DEG"]) >= a["PS_MEAN"] - 2
    # the sweep: average perfect down to some difference, at least as good from 2 up; "none ... finds much" at 0
    assert a["PERFECT"] and min(a["PERFECT"]) <= 4 and a["AVG_BEST"]
    assert "down to a difference of" in a["PERFECT_TEXT"]
    assert all(a["SIM"][r][0.0] < 0.5 for r in a["LINKS"])
