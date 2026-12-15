"""The SIR-and-SIS-in-time story (ch16-sir-sis-in-time-story): each step shows its own network, model,
rates and point in its seeded run, and the phrases fixed in its text hold for the numbers it quotes."""
import re

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch16-sir-sis-in-time-story")


def state(a):
    run = a["run"]
    return run["net"], run["model"], round(a["beta_sl"].value, 3), round(a["gamma_sl"].value, 3)


def shows_run(a, net, model, b, c, seed, k=None):
    """The run on screen is sim()'s seeded run, up to step k (None: its end)."""
    curve = a["sim"](net, model, b, c, seed)[0]
    end = len(curve) - 1 if k is None else k
    assert state(a) == (net, model, b, c)
    assert a["run"]["t"] == end and a["run"]["curve"] == curve[:end + 1]


def test_steps_set_their_state(a):
    B0, C0, BT, CT = a["B0"], a["C0"], a["BT"], a["CT"]
    assert len(story_of(a)._children) == 10
    enter(a, "classes")
    shows_run(a, "poisson", "SIR", B0, C0, a["P_SEED"], 0)
    enter(a, "early")
    shows_run(a, "poisson", "SIR", B0, C0, a["P_SEED"], a["EARLY"])
    enter(a, "curve")
    shows_run(a, "poisson", "SIR", B0, C0, a["P_SEED"])
    assert a.ev("time_chart()") is not None
    enter(a, "heavy")
    shows_run(a, "powerlaw", "SIR", B0, C0, a["H_SEED"])
    enter(a, "endemic")
    shows_run(a, "poisson", "SIS", B0, C0, a["S_SEED"])
    enter(a, "hubs")
    assert state(a) == ("powerlaw", "SIS", B0, C0) and a["cur"]["view"] == "long"
    assert a.ev("prevalence_chart()") is not None and "share of 400 steps" in a.ev("status()")
    ringed = {v.name for v in a.ev("g.nodes") if v.strokecolor == "255,220,60"}
    labelled = {v.name for v in a.ev("g.nodes") if v.labelvisible}
    assert ringed == labelled == set(a["TOP5"])
    enter(a, "dies")
    shows_run(a, "poisson", "SIS", BT, CT, a["T_SEED"])
    assert a["run"]["curve"][-1][1] == 0                              # gone
    assert not any(v.labelvisible for v in a.ev("g.nodes"))           # the hub labels went with the view
    enter(a, "persists")
    shows_run(a, "powerlaw", "SIS", BT, CT, a["T_SEED"])
    enter(a, "threshold")
    shows_run(a, "powerlaw", "SIS", BT, CT, a["T_SEED"])
    assert a.ev("sweep_chart()") is not None and a["run"]["sweep"] == a["SWEEP"]
    enter(a, "early")                                                  # scrolling back replays from the start
    shows_run(a, "poisson", "SIR", B0, C0, a["P_SEED"], a["EARLY"])
    enter(a, "yours")
    assert state(a) == ("poisson", "SIR", B0, C0) and a["run"]["t"] == 0


def test_leaving_mid_glide_is_safe(a):
    """A replay still running when the next step switches networks must stop, not step the new graph."""
    enter(a, "curve", ticks=2)
    assert 0 < a["run"]["t"] < a["P_END"]                               # still going
    enter(a, "hubs", ticks=50)
    assert state(a)[0] == "powerlaw" and a["run"]["t"] == 0 and not a["run"]["curve"]
    enter(a, "endemic", ticks=2)
    enter(a, "persists", ticks=400)
    shows_run(a, "powerlaw", "SIS", a["BT"], a["CT"], a["T_SEED"])


def test_claims_match_the_numbers(a):
    ev = a.ev
    pk = a["peak"]
    # early: the first cases are "chosen at random" with about the mean; those infected since have more,
    # close to <k^2>/<k>
    assert abs(ev("mean_deg_of('poisson', FIRSTS)") - a["KP"]) < 0.5
    caught = ev("mean_deg_of('poisson', CAUGHT)")
    assert caught > a["KP"] + 0.8 and abs(caught - a["K2K_P"]) < 0.5
    # curve: "a typical one"; the approximation "predicts more cases than that in total"
    assert abs(a["P_CURVE"][-1][2] - a["P_AVG"]) < 0.02
    assert a["P_TH"][-1][2] > a["P_AVG"] + 0.03
    # heavy: "about the same mean"; "faster but smaller"; low-degree people "hard to reach"; "a few more"
    assert abs(a["KH"] - a["KP"]) < 0.3
    assert pk(a["H_TH"])[0] < pk(a["P_TH"])[0] and a["H_PEAK"] < a["P_PEAK"] - 2
    assert a["H_AVG"] < a["P_AVG"] - 0.03 and a["H_TH"][-1][2] < a["P_TH"][-1][2]
    low_missed = a["MISSED_LOW"] / a["LOW_H"]
    reached = {w for nw in a["H_NEW"] for w in nw}
    high = [v for v, k in a["degs"]["powerlaw"].items() if k > 2]
    assert low_missed > 2 * sum(1 for v in high if v not in reached) / len(high)
    assert 0 < a["H_TH"][-1][2] - a["H_AVG"] < 0.08
    # endemic: "never dies out"; the approximation per degree, low for the least connected, high for hubs
    assert min(x for _t, x, _r in a["S_CURVE"][1:]) > 0 and len(a["S_CURVE"]) - 1 == a["MAX_T"]["SIS"]
    assert a["SX"][a["S_LOWK"]] < 0.35 < 0.7 < a["SX"][-1]
    # hubs: the differences "are larger"; the top quarter more than the bottom; the hub "nearly always" ill
    assert a["HI_Q"] - a["LO_Q"] > 0.2 and a["HUB_SIM"] > 0.75 and abs(a["HUB_SIM"] - a["HX"][-1]) < 0.05
    assert a["HX"][-1] - a["HX"][0] > a["SX"][-1] - a["SX"][a["S_LOWK"]]
    # dies: 0.05 "below" the random network's threshold; "never more than" DIE_MAX ill, which is more than
    # the first cases (else "outpace" would be trivially true from the start)
    assert a["BT"] < a["BC_P"] and a["BT"] > a["BC_H"]
    assert a["DIE_MAX"] >= a["K0"] and a["DIE_CASES"] > 0
    caught = [w for nw in a["DIE_NEW"][1:] for w in nw]                # "some of them" had it before
    assert len(set(caught) | set(a["DIE_NEW"][0])) < len(caught) + len(a["DIE_NEW"][0])
    # persists: still there at the end; dying out by chance is common on 250 nodes
    assert a["LIVE_CURVE"][-1][1] > 0 and len(a["LIVE_CURVE"]) - 1 == a["MAX_T"]["SIS"]
    assert 0 < len(a["GOING"]["powerlaw"]) < 10 and len(a["GOING"]["poisson"]) < len(a["GOING"]["powerlaw"])
    # threshold: the larger <k^2>, the lower the threshold; the random network "died out" up to P_DEAD
    bp, bh = a["BIG_BC"]["poisson"][1], a["BIG_BC"]["powerlaw"][1]
    assert bh > 2 * bp
    assert all(r[1] == 0 for r in a["SWEEP"] if r[0] <= a["P_DEAD"]) and a["P_DEAD"] >= 0.04
    assert a["H_AT"] > 0.05
    # no line of rendered text that Markdown would read as a numbered list
    assert not re.search(r"(?m)^\d+\.\s", a.markdown())
