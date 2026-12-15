"""The 'giant component with any degrees' story: each step shows the network it describes, and the claims
fixed in its text hold for the numbers of that step."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-giant-component-story")


def state(a):
    return a["mode"], a["shown"]["kind"], a["p3s"].value if a["shown"]["kind"] == "13" else a["alpha_s"].value


def test_steps_set_their_state(a):
    ONE3, SOLVE, PL, DIAM = a["ONE3"], a["SOLVE"], a["PL"], a["DIAM"]
    assert len(story_of(a)._children) == 9
    enter(a, "pieces")
    assert state(a) == (ONE3, "13", 10) and a["shown"]["S"] == a["A10"]["S"]
    enter(a, "edge")
    assert state(a) == (ONE3, "13", 25) and a["shown"]["second"] == a["A25"]["second"]
    enter(a, "giant")
    assert state(a) == (ONE3, "13", 50) and a["shown"]["S"] == a["A50"]["S"]
    enter(a, "solve")
    assert state(a) == (SOLVE, "13", 50) and a["cob"]["u"] == a["ROUNDS"]       # iterated to the end
    assert a.ev("cob_chart()") is not None
    enter(a, "sweep")
    assert state(a) == (ONE3, "13", 50) and a["sweep13"]["rows"] == a["SW13"] and a.ev("chart13()") is not None
    enter(a, "hubs")
    assert state(a) == (PL, "pl", 250) and a["shown"]["S"] == a["B250"]["S"]
    enter(a, "steeper")
    assert state(a) == (PL, "pl", 360) and a["sweeppl"]["rows"] == a["SWPL"] and a.ev("pl_chart()") is not None
    enter(a, "distance")
    assert state(a) == (DIAM, "13", 60) and a["dist"]["rows"] == a["DIST"] and a.ev("dist_chart()") is not None
    hub = a.ev("g.getNodeByName(HUB)")
    assert hub.labelvisible and hub.color == "255,230,60"
    enter(a, "pieces")                                                   # scrolling back rebuilds the first network
    assert state(a) == (ONE3, "13", 10) and a["shown"]["S"] == a["A10"]["S"]
    enter(a, "yours")
    assert state(a) == (ONE3, "13", 50) and a["sweep13"]["rows"] == {}


def test_leaving_a_step_mid_glide(a):
    enter(a, "pieces")
    enter(a, "giant", ticks=2)                                           # still rebuilding on the way to p₃ = 50
    assert 10 < a["p3s"].value < 50
    enter(a, "hubs")                                                     # another kind of network: the glide must stop
    assert state(a) == (a["PL"], "pl", 250) and a["shown"]["S"] == a["B250"]["S"]
    enter(a, "solve", ticks=2)                                           # iterating u, mid-way
    enter(a, "steeper")
    a.tick(100)
    assert state(a) == (a["PL"], "pl", 360) and not a.errors()


def test_claims_match_the_numbers(a):
    A10, A25, A50, A60 = a["A10"], a["A25"], a["A50"], a["A60"]
    B250, B360 = a["B250"], a["B360"]
    # pieces: "most of the network is pairs", the biggest piece "only" small
    assert 2 * A10["pairs"] > A10["n"] / 2 and A10["big"] < 0.1 * A10["n"]
    # edge: exactly at the threshold; "bigger than before"
    assert abs(6 * 0.25 / (0.75 + 3 * 0.25) - 1) < 1e-12 and A25["big"] > A10["big"]
    # giant: the network close to the theory; the next piece "only" small
    assert abs(A50["big"] - a["S50"] * A50["n"]) < 0.05 * A50["n"] and A50["second"] < 0.05 * A50["n"]
    # solve: settles at u = 1/3; degree-3 nodes more likely in the giant
    assert abs(a["ROUNDS"][-1] - 1 / 3) < 1e-5 and a["NR"] < 24
    # sweep: "the bigger networks follow the line more closely"; "by 0.5 the two agree"
    sw = a["SW13"]
    assert sw[(3000, 0.25)] < sw[(300, 0.25)] and abs(sw[(3000, 0.3)] - a.ev("theory13(0.3)[1]")) > 0.05
    assert abs(sw[(3000, 0.5)] - a["S50"]) < 0.02
    # hubs: the condition holds, a giant component in the network
    assert B250["k2"] - 2 * B250["k1"] > 0 and B250["S"] > 0.3
    # steeper: vanishes above 3.48, the shown network has none; "roughly" below 3, "well short" just above
    # (the original's solver leaves S ~ 1e-5 above 3.48, from summing degrees only up to 4,000: no giant in practice)
    assert a.ev("theory_pl(3.5)[1]") < 1e-4 < 1e-3 < a.ev("theory_pl(3.45)[1]") and B360["S"] < 0.05
    swpl = a["SWPL"]
    for al in (2.1, 2.5, 2.9):
        assert abs(swpl[(5000, al)] - a.ev(f"theory_pl({al})[1]")) < 0.1
    assert swpl[(5000, 3.1)] < a["TH_PL"][310] / 3
    # distance: "roughly along" ln n for degrees 1 and 3, "only" slowly for the power law
    D13, DPL = a["D13"], a["DPL"]
    line = D13[100] + math.log(64) / math.log(a["C21"])
    assert abs(D13[6400] - line) < 0.15 * D13[6400]
    assert DPL[6400] - DPL[100] < (D13[6400] - D13[100]) / 3
    assert a["HUB_K"] == 3 and A60["S"] > 0.8


def test_text_has_no_accidental_lists(a):
    for st in story_of(a)._children:
        for w in st._children:
            t = w._state.get("text") if w.kind == "markdown" else None
            if isinstance(t, str):
                assert not any(line.strip()[:1].isdigit() and ". " in line.strip()[:6] for line in t.splitlines())
