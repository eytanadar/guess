"""The small-components story: each step shows the network and the round of the iteration it describes,
and the claims fixed in its text hold for the numbers of that step."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-small-component-sizes-story")


def state(a):
    return a["dist"], a["cs"].value, a["mode"], a["it"]["t"]


def ringed(a):
    return {v.name for v in a["g"].nodes if v.strokecolor == a["RING"]}


def test_steps_set_their_state(a):
    P, E, ITER = a["POIS"], a["EXPO"], a["ITER"]
    assert len(story_of(a)._children) == 10
    enter(a, "pieces")
    assert state(a) == (P, 15, ITER, 0) and not ringed(a)
    enter(a, "follow")
    assert ringed(a) == set(a["FOLLOW"]) and a.ev("g.getNodeByName(FOLLOW_NAME).labelvisible")
    enter(a, "one")
    assert state(a) == (P, 15, ITER, 1)
    assert len(ringed(a)) == a["CNT15"][1]                               # the isolated nodes, ringed
    enter(a, "three")
    assert state(a) == (P, 15, ITER, 3) and len(ringed(a)) == a["CNT15"].get(3, 0)
    enter(a, "one")                                                      # scrolling back starts again
    assert state(a) == (P, 15, ITER, 1)
    enter(a, "series")
    assert state(a) == (P, 15, ITER, 30) and a.ev("iter_chart()") is not None
    enter(a, "simulated")
    assert a["mode"] == a["SIM"] and a["sim"]["runs"] == 20 and a.ev("sim_chart()") is not None
    enter(a, "below")
    assert state(a)[:3] == (P, 8, a["MEAN"]) and a["shown"]["giant"] is None
    assert a.ev("mean_chart()") is not None and a["sweep"]["pts"] == a["SWEEP"]
    enter(a, "transition")
    assert state(a)[:2] == (P, 10) and a["sweep"]["pts"] == a["SWEEP"]
    assert len(a["shown"]["comps"][0]) == a["P10"]["largest"]
    enter(a, "exponential")
    assert state(a) == (E, 10, ITER, 1) and len(a["shown"]["comps"][0]) == a["E10"]["giant"]
    enter(a, "transition")                                               # back from the other degrees
    assert state(a)[:2] == (P, 10) and a["sweep"]["pts"] == a["SWEEP"]
    enter(a, "yours")
    assert state(a) == (P, 15, ITER, 0) and a["degrees"].value == P


def test_leaving_a_step_mid_glide(a):
    enter(a, "pieces")
    enter(a, "series", ticks=3)                                          # still iterating
    assert 0 < a["it"]["t"] < 30
    enter(a, "exponential")                                              # a new network: the glide must stop
    assert state(a) == (a["EXPO"], 10, a["ITER"], 1)
    a.tick(50)
    assert a["it"]["t"] == 1 and not a.errors()


def test_claims_match_the_numbers(a):
    N, P15, P8, P10, E10 = a["N"], a["P15"], a["P8"], a["P10"], a["E10"]
    pi = [float(x) for x in a["PI15"]]
    S = a["TH15"]["S"]
    # pieces: a giant component "above ⟨k⟩ = 1", close to S n; small ones trees
    assert P15["giant"] == P15["largest"] and abs(P15["giant"] - S * N) < 0.05 * N and P15["loops"] == 0
    # one: π₁ = p₀ = e^(−⟨k⟩)
    assert abs(pi[1] - math.exp(-a["C15"])) < 1e-9
    # series: components of up to 30 hold "nearly all" of 1 − S
    assert a["SUM30"] > 0.98 * (1 - S)
    # simulated: pooled shares close to theory; "the scatter ... has averaged out"
    assert abs(a["SIM_SMALL"] - (1 - S)) < 0.01
    for s in (1, 2, 3):
        assert abs(a["SIM_PI"][s] - pi[s]) < 0.1 * pi[s]
    # below: no giant, ⟨s⟩ = 1 + c/(1 − c), loops "only" a few
    assert P8["giant"] == 0 and P8["small_nodes"] == N
    assert abs(P8["th"]["mean_s"] - (1 + 0.8 / 0.2)) < 1e-6 and P8["loops"] < 0.02 * P8["small"]
    # transition: infinite in theory; the simulated peak at ⟨k⟩ = 1, finite; falls back towards 1 above it
    assert math.isinf(P10["th"]["mean_s"]) and P10["mean_here"] > 2 * P8["mean_here"]
    assert abs(a["PEAK_C"] - 1.0) < 0.21 and math.isfinite(a["PEAK"])
    sw = dict(a["SWEEP"])
    assert sw[3.0] < sw[2.0] < sw[1.2] < a["PEAK"] and sw[3.0] < 1.3
    # exponential: g₁′(1) = 2 at ⟨k⟩ = 1, transition at ½, "half" have no edges, "about half" of the rest in pairs
    assert round(E10["th"]["slope1"]) == 2 and abs(a["TH_E_HALF"]["slope1"] - 1) < 1e-6
    assert abs(E10["giant"] - E10["th"]["S"] * N) < 0.05 * N
    epi = [float(x) for x in E10["pi"]]
    assert abs(epi[1] - 0.5) < 0.005
    assert 0.4 < epi[2] / (1 - E10["th"]["S"] - epi[1]) < 0.6


def test_tiny_S_below_the_transition_is_no_giant(a):
    """In the browser S = 1 − g₀(1) comes out as a tiny positive number below ⟨k⟩ = 1; the story rounds it to 0,
    so the largest small component isn't taken for a giant one."""
    a.call("_real = _theory")
    a.call("_theory = lambda c, which=None: dict(_real(c, which), S=2e-6 if c <= 1 else _real(c, which)['S'])")
    a.call("cache.clear()")
    try:
        for step in ("below", "transition"):
            enter(a, step)
            assert a["shown"]["giant"] is None and a.ev("theory(cs.value / 10)['S']") == 0.0
    finally:
        a.call("_theory = _real")
        a.call("cache.clear()")
