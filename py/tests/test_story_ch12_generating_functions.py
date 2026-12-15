"""The generating-functions story: each step shows the network, tab and seeded run it describes, and the
claims fixed in its text hold for the numbers of that step."""
import math
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-generating-functions-story")


def state(a):
    return a["net"]["choice"], a["mode"]


def test_steps_set_their_state(a):
    P, POW, LM = a["POIS"], a["POWER"], a["LESMIS"]
    G0, PAIRS, EXC, SEC = a["G0"], a["PAIRS"], a["EXCESS"], a["SECOND"]
    assert len(story_of(a)._children) == 10
    enter(a, "packed")
    assert state(a) == (P, G0) and a["passing"]["tested"] == 0 and a.ev("pk_chart()") is not None
    enter(a, "slope")
    assert state(a) == (P, G0) and a.ev("g0_chart()") is not None
    enter(a, "passing", ticks=400)
    assert a["passing"]["tested"] == a["one_n"] and a["passing"]["ok"] == a["one_ok"]   # the run the text quotes
    enter(a, "curve")
    assert dict(a["passing"]["results"]) == a["curve"] and a["passing"]["z"] == a["Z_ALL"][-1]
    enter(a, "pairs")
    assert state(a) == (P, PAIRS) and a["pairs"]["total"] == 2000
    assert sum(s * c for s, c in a["pairs"]["sums"].items()) / 2000 == a["pair_mean"]    # the shown picks leave it
    enter(a, "excess")
    assert state(a) == (POW, EXC) and a["walk"]["total"] == 3000 and a["walk"]["last"] == a["power"]["last"]
    came, there, exc = a["power"]["last"]
    assert came != there and a.node(there).labelvisible                                 # not a self-loop, labelled
    enter(a, "second")
    assert state(a) == (P, SEC) and a["second"]["at"] == a["focus"] and not a["second"]["all"]
    assert a.node(a["focus"]).color == "250,230,60"
    enter(a, "shape")
    assert state(a) == (P, SEC) and a["second"]["at"] is None and a["second"]["all"]
    enter(a, "real")
    assert state(a) == (LM, SEC) and sum(a["second"]["all"].values()) == a["real_net"]["n"]
    enter(a, "passing", ticks=400)                                                     # back to the Poisson network
    assert state(a) == (P, G0) and a["passing"]["ok"] == a["one_ok"] and len(a["g"].nodes) == a["pois"]["n"]
    a.set("dropdown", "Degrees", a["EXPO"])                                            # the reader's own network
    enter(a, "yours")
    assert state(a) == (P, G0) and a["zs"].value == 60 and a["degrees"].value == P and a["passing"]["tested"] == 0


def test_leaving_a_step_mid_glide(a):
    enter(a, "slope")
    enter(a, "passing", ticks=3)                                                       # still testing nodes
    tested = a["passing"]["tested"]
    assert 0 < tested < a["one_n"]
    enter(a, "pairs")                                                                  # the same network: only the stop protects it
    a.tick(100)
    assert a["passing"]["tested"] == 0 and not a["passing"]["results"] and a["mode"] == a["PAIRS"] and not a.errors()
    enter(a, "excess", ticks=3)                                                        # still following edges
    enter(a, "real")                                                                   # another network
    a.tick(100)
    assert a["walk"]["last"] is None and a["net"]["choice"] == a["LESMIS"] and not a.errors()


def test_claims_match_the_numbers(a):
    pois, power, curve = a["pois"], a["power"], a["curve"]
    pk = a["pk_pois"]
    g0 = lambda z: sum(p * z ** k for k, p in enumerate(pk))
    # packed: "p₂ = p₃"; zero-degree nodes close to p₀ n
    assert abs(pk[2] - pk[3]) < 1e-9 and abs(pois["zero"] - pois["n"] * pk[0]) < 0.5 * pois["n"] * pk[0]
    # slope: the mean is 3, the drawn network close
    assert abs(pois["mean"] - 3) < 1e-6 and abs(pois["here"] - 3) < 0.1
    # passing and curve: the tests follow g₀(z); at small z only nodes with few edges pass
    assert abs(a["one_ok"] / a["one_n"] - g0(a["Z_ONE"])) < 0.04
    for z, share in curve.items():
        assert abs(share - g0(z)) < 0.04
    assert curve[0.2] > pk[0] and curve[0.2] < curve[0.4] < curve[0.6] < curve[0.8]
    # pairs: the mean total is close to 2⟨k⟩
    assert abs(a["pair_mean"] - 2 * pois["mean"]) < 0.15
    # excess: "more likely to lead to a node with many edges"; the own-degree formula predicts the walk;
    # the drawn network "has more large degrees than the average one"; the last edge reaches a busy node
    assert power["walk"] > 3 * power["here"] and abs(power["walk"] - power["own"]) < 0.05 * power["own"]
    assert power["own"] > power["exc"] and power["here"] > power["mean"]
    assert power["ones"] > power["n"] / 2 and power["last"][2] >= 5
    # second: "two of the paths meet again" (one fewer neighbour than paths); short loops are rare
    assert a["focus_paths"] - a["focus_two"] == 1 and a["same_reach"] > 0.75 * pois["n"]
    # shape: the mean equals Σ k(k−1)/n exactly; close to the formula; the shapes fit
    ps = a["pois_second"]
    assert abs(ps["mean"] - ps["own"]) < 1e-9 and abs(ps["mean"] - ps["formula"]) < 0.6 and ps["gap"] < 0.06
    # real: "equal, as they must be"; "fits less well"
    rs = a["real_second"]
    assert abs(rs["mean"] - rs["formula"]) < 1e-9 and rs["gap"] > 2 * ps["gap"]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)                                # rule 8
