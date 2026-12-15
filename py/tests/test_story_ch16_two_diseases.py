"""The two-diseases story (ch16-two-diseases-story): each step shows its own mode, sliders and point in the
explainer's run, and the phrases fixed in its text hold for the numbers it quotes."""
import re

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch16-two-diseases-story")


def state(a):
    two = a["two"]
    return two["mode"], round(a["phi1"].value, 2), round(a["phi2"].value, 2), two["phase"]


def test_steps_set_their_state(a):
    P1, P2, HI, LO = a["P1"], a["P2"], a["P1_HI"], a["P2_LO"]
    A = a["A"]
    assert len(story_of(a)._children) == 9
    enter(a, "network")
    assert state(a) == ("cross", P1, P2, "idle")
    enter(a, "first")
    assert state(a) == ("cross", P1, P2, "d1") and len(a["two"]["inf1"]) == A["n1"] and a.ev("d1_done()")
    enter(a, "residual")
    assert state(a) == ("cross", P1, P2, "between") and not a["two"]["inf2"]
    enter(a, "second")
    assert state(a) == ("cross", P1, P2, "done") and len(a["two"]["inf2"]) == A["n2"]
    enter(a, "starved")
    assert state(a) == ("cross", HI, P2, "done") and len(a["two"]["inf2"]) == a["HI"]["n2"]
    enter(a, "thresholds")
    assert state(a) == ("cross", HI, P2, "done") and a["cur"]["view"] == "sweep"
    assert a["two"]["sweep"] == a["SW"] and a.ev("sweep_chart()") is not None
    enter(a, "coinfection")
    assert state(a) == ("coinfection", P1, P2, "done") and len(a["two"]["inf2"]) == a["CO"]["n2"]
    assert a["two"]["inf2"] <= a["two"]["inf1"]                     # only people who had disease 1
    enter(a, "needs")
    assert state(a) == ("coinfection", P1, LO, "done") and a["cur"]["view"] == "csweep"
    assert a["two"]["csweep"] == a["CSW"] and a.ev("coinf_chart()") is not None
    enter(a, "first")                                               # scrolling back replays from the start
    assert state(a) == ("cross", P1, P2, "d1") and a["cur"]["view"] == "run"
    enter(a, "yours")
    assert state(a) == ("cross", P1, P2, "idle") and "ready" in a.ev("status()")


def test_leaving_mid_glide_is_safe(a):
    """Disease 1 still spreading when the next step starts from its end must stop, not run on into disease 2."""
    enter(a, "first", ticks=2)
    assert a["two"]["phase"] == "d1" and not a.ev("d1_done()")       # still going
    enter(a, "residual", ticks=100)
    assert state(a)[3] == "between" and not a["two"]["inf2"]
    enter(a, "second", ticks=2)
    enter(a, "coinfection", ticks=200)
    assert state(a) == ("coinfection", a["P1"], a["P2"], "done") and len(a["two"]["inf2"]) == a["CO"]["n2"]


def test_claims_match_the_numbers(a):
    A, HI = a["A"], a["HI"]
    # network: phi1 = 0.45 is above 1/c
    assert a["P1"] > a["TH1"]
    # residual: "Disease 1 took the hubs"; the simulated residual mean degree is near c(1 - S1)
    assert A["k_in"] > A["k_rest"] + 1 and A["top"] > 5
    assert abs(A["k_res"] - a["C"] * (1 - a["T1"])) < 0.2
    # second: 0.8 "is above" the residual threshold; alone it would reach far more
    assert a["NEED2"] < a["P2"] and a.ev("giant(C, P2)") > a["T2"] + 0.3 and A["n2"] > 0.2 * a["N"]
    # starved: past the coexistence threshold; residual mean degree "less than 1"; "a small cluster";
    # the threshold for disease 2 "more than 1"
    assert a["P1_HI"] > a["COEX"] and HI["k_res"] < 1 and HI["n2"] < 0.05 * a["N"] and a["NEED2_HI"] > 1
    # thresholds: disease 2 alone large; shrinking at 0.45; gone near the coexistence threshold
    AT = a["AT"]
    assert AT[0.0][1] > 0.8 and 0 < AT[0.45][1] < AT[0.3][1]
    assert abs(a["GONE"] - a["SIM_COEX"]) <= 0.05
    assert all(b == 0 for p, _a, b in a["ROWS"] if p >= a["GONE"])
    # coinfection: "the same" disease 1; disease 2 only within it
    assert a["CO"]["n1"] == A["n1"] and 0 < a["CO"]["n2"] <= a["CO"]["n1"]
    # needs: a second threshold above 1/c with phi2 = 0.5; "nearly close up" with 0.8
    assert a["ON_LO"] - 1 / a["SIM_C"] > 0.05 and a["ON_HI"] - 1 / a["SIM_C"] < 0.03 and a["ON_HI"] < a["ON_LO"]
    # no line of rendered text that Markdown would read as a numbered list
    assert not re.search(r"(?m)^\d+\.\s", a.markdown())
