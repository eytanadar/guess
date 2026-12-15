"""The SI-in-time story (ch16-si-in-time-story): each step shows its own network, tab and point in the
seeded outbreak, and the phrases fixed in its text hold for the numbers it quotes."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch16-si-in-time-story")


def state(a):
    sim = a["sim"]
    return sim["key"], a["mode"].tab, a["beta_sl"].value, a["cases_sl"].value


def infected_now(a):
    sim = a["sim"]
    return sum(1 for t in sim["times"].values() if t <= sim["t"])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "start")
    assert state(a) == ("poisson", "Outbreak", 1.0, 6) and a["sim"]["t"] == 0
    assert a["sim"]["seeds"] == a["FIRST"] and infected_now(a) == 6
    for title, k in (("takeoff", "K10"), ("half", "K_HALF")):
        enter(a, title, ticks=400)
        assert a["sim"]["t"] == a["TS"][a[k]] and infected_now(a) == a.ev(f"infected({k})")
        assert a["sim"]["times"] == a["TIMES"]                       # the same seeded outbreak
    enter(a, "end", ticks=400)
    assert infected_now(a) == a["N"] and a["sim"]["t"] > a["T_END"]
    enter(a, "average")
    assert state(a) == ("poisson", "Theory and simulation", 1.0, 6) and not a["sim"]["times"]
    assert a.ev("averaged()[0]") == a["P6"]["curve"] and a.ev("theory_chart()") is not None
    enter(a, "single")
    assert state(a) == ("poisson", "Theory and simulation", 1.0, 1) and a.ev("averaged()[0]") == a["P1"]["curve"]
    enter(a, "loops")
    assert state(a)[:2] == ("lesmis", "Theory and simulation") and a.ev("graphNames()[0]") == "lesmis"
    enter(a, "early")
    assert state(a) == ("hubs", "Early growth", 1.0, 6) and a.ev("early_chart()") is not None
    enter(a, "first")
    assert state(a)[:2] == ("hubs", "Who is infected first")
    assert {v.name for v in a.ev("g.nodes") if v.labelvisible} == set(a["TOP5"])   # the five named
    assert {v.name for v in a.ev("g.nodes") if v.strokecolor == "255,220,60"} == set(a["TOP5"])  # and ringed
    enter(a, "half", ticks=400)                                         # scrolling back replays the outbreak
    assert state(a)[:2] == ("poisson", "Outbreak") and a["sim"]["t"] == a["TS"][a["K_HALF"]]
    enter(a, "yours")
    assert state(a) == ("poisson", "Outbreak", 1.0, 6) and not a["sim"]["times"]


def test_leaving_mid_glide_is_safe(a):
    """A glide still running when the next step switches networks must stop, not draw on the new graph."""
    enter(a, "end", ticks=3)
    assert a["sim"]["t"] < a["T_END"]                                   # still going
    enter(a, "loops", ticks=50)
    assert state(a)[:2] == ("lesmis", "Theory and simulation") and not a["sim"]["times"]


def test_claims_match_the_numbers(a):
    N, ev = a["N"], a.ev
    # start: six first cases
    assert len(a["FIRST"]) == 6 and a["N"] < 300
    # end: the last is reached "nearly twice as late" as 90%; most of the last 15 have one or two contacts
    assert 1.7 < a["T_END"] / a["TS"][a["K90"]] < 2.1 and a["FEW"] >= 10
    # average: "all four run ahead"; the pair approximation "only" a little; first-order many times as far off
    for name in a["TH_NAMES"]:
        assert ev(f"ahead(P6, {name!r})")[1] < 0.005
    assert ev("ahead(P6, 'pair approximation')")[0] < 0.02
    assert min(a["P6"]["errs"], key=a["P6"]["errs"].get) == "pair approximation" and a["RATIO"] > 10
    # single: "every theory runs further ahead"
    for name in a["TH_NAMES"]:
        assert a["P1"]["errs"][name] > a["P6"]["errs"][name] and a["P1_AT"][name] > 0.6
    # loops: pair approximation "still the closest" but worse than on the random network
    assert min(a["LM"]["errs"], key=a["LM"]["errs"].get) == "pair approximation"
    assert a["LM"]["errs"]["pair approximation"] > 2 * a["P6"]["errs"]["pair approximation"]
    # early: network rates "more than twice" fully mixed on the hubs; the random network's "vary much less"
    hr, ht = a["H_RATE"], a["H_TIME"]
    assert min(hr["first-order"], hr["degree-based"]) > 2 * hr["fully mixed"]
    assert max(ht.values()) == ht["fully mixed"] and abs(ht["pair approximation"] - ht["simulated average"]) < 0.02
    pr = a["P_RATE"]
    assert max(pr.values()) / min(pr.values()) < 1.5
    # first: negative correlations, eigenvector better than degree; the biggest hub is the most central, not top 5
    assert a["R_EIG"] < a["R_DEG"] < 0
    assert a["OVERLAP"] == 4 and a["HUB"] == a["TOP5"][0] and a["HUB_RANK"] > 5
