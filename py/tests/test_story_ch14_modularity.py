"""The 'Dividing networks and modularity' story: each step shows the division it describes, and the
claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-modularity-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 10
    for title, name, net, tab in (("together", "TOGETHER", "KARATE", "By hand"), ("alone", "ALONE", "KARATE", "By hand"),
                                  ("random", "RANDOM", "KARATE", "By hand"), ("real", "TRUTH", "KARATE", "By hand"),
                                  ("odd", "MOVED_ONE", "KARATE", "By hand"), ("halves", "HALVES", "PLANTED", "Equal halves or free?"),
                                  ("free", "P_BEST", "PLANTED", "Equal halves or free?"), ("real", "TRUTH", "KARATE", "By hand")):
        enter(a, title)
        assert a["st"]["side"] == a[name], title
        assert a["st"]["net"] == a[net] and a["mode"].tab == tab and a["netpick"].value == a[net]
    enter(a, "odd")
    assert a["st"]["moved"] == a["ODD"]
    enter(a, "optimise")
    assert a["mode"].tab == "Optimise" and a["st"]["side"] == a["OPT_FINAL"] and a["st"]["hist"] == a["OPT_HIST"]
    assert ev("opt_chart()") is not None
    enter(a, "starts")
    assert len(a["st"]["starts"]) == 20 and ev("starts_chart()") is not None
    enter(a, "together")                                   # scrolling back clears the optimizer's state
    assert a["st"]["hist"] == [] and a["st"]["starts"] == [] and ev("opt_chart()") is None
    enter(a, "yours")
    assert a["st"]["side"] == a["TRUTH"] and a["mode"].tab == "By hand"


def test_claims_match_the_numbers(a):
    N, M, ev = a["N"], a["M"], a.ev
    assert (N, M) == (34, 78)
    # together: Q = 0; alone: "a little below zero"
    assert abs(ev("q_of(TOGETHER)")) < 1e-12 and -0.1 < a["Q_ALONE"] < 0
    # random: "about half" the edges cut, about what chance gives; Q "close to zero"
    assert 0.4 < a["CUT_RANDOM"] / M < 0.6 and abs(a["CUT_RANDOM"] - a["EXPECT_CUT"]) < 5 and abs(a["Q_RANDOM"]) < 0.05
    # real: values "around 0.3 or more"; "only" a few edges cut
    assert 0.3 < a["QTRUE"] < 0.45 and a["CUT_TRUE"] < 0.2 * M
    assert abs(sum(x - y for x, y in (a["HI"], a["OFF"])) - a["QTRUE"]) < 1e-9
    # odd: most of its friendships are on the other side; moving it raises Q; "any other single member lowers Q"
    gain, odd = a["GAIN"], a["ODD"]
    assert a["ODD_OTHER"] > a["ODD_OWN"] and gain[odd] > 0
    assert all(g < 0 for nm, g in gain.items() if nm != odd)
    # optimize: climbs in round one "then falls"; ends with most members as the club split, the odd one among those that differ
    hist = a["OPT_HIST"]
    assert a["OPT_ROUNDS"] >= 2 and hist[N][1] < a["OPT_PEAK1"] - 0.1
    assert a["Q_OPT"] >= a["QTRUE"] and a["OPT_AGREE"] >= N - 3 and odd in a["OFF_NODES"]
    assert len(a["OFF_NODES"]) == N - a["OPT_AGREE"]
    # starts: "the starting point hardly matters"
    assert a["S_HITS"] >= 15 and a["S_BEST"] - a["S_WORST"] < 0.05
    # halves: equal halves cut more than the planted groups and can't match them; free finds them
    half, free = a["HALF"], a["FREE"]
    assert half["sizes"] == [18, 18] and half["cut"] > a["P_TRUECUT"] and half["agree"] < a["P_N"]
    assert free["sizes"] == ev("sizes_of(P_TRUTH)") and free["q"] > half["q"] and free["cut"] <= a["P_TRUECUT"]
