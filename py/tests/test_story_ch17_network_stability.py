"""The 'Stability of dynamics on networks' story: each step plays its own network, sign, model and coupling
to the end of its run, and the claims fixed in its text hold for the numbers of that run."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

STEPS = (("kick", 0, 1, 1, 0.15, "KICK"), ("slower", 0, 1, 1, 0.19, "SLOW"), ("grows", 0, 1, 1, 0.24, "GROW"),
         ("inhibit", 0, -1, 1, 0.24, "INHIB"), ("alternate", 0, -1, 1, 0.35, "ALT"),
         ("hubs", 1, 1, 1, 0.195, "HUB"), ("two", 0, 1, 2, 0.35, "TWO"))


@pytest.fixture(scope="module")
def a():
    return App("ch17-network-stability-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    ev = a.ev
    for title, net, sign, nvars, b, run in STEPS:
        enter(a, title, ticks=400)
        assert ev("st['net']") == ev(f"NETWORKS[{net}]") and ev("st['sign']") == sign, title
        assert ev("st['vars']") == nvars and a["coupling"].value == b, title
        # the run on screen is the one the text quotes: same kicked node, same end time, same final state
        assert ev("st['kicked']") == ev(f"{run}['kicked']") == ev("busiest()"), title
        assert ev(f"abs(st['t'] - {run}['t'])") < 1e-9 and ev(f"np.allclose(st['x'], {run}['x'])"), title
    enter(a, "modes")
    assert ev("st['kicked'] is None and st['net'] == RANDOM and coupling.value == 0.24")
    assert ev("np.allclose(np.abs(st['x']), VEC / VEC.max())")                    # the eigenvector is drawn
    enter(a, "kick", ticks=400)                                                     # scrolling back
    assert ev("np.allclose(st['x'], KICK['x'])")
    enter(a, "yours")
    assert ev("st['kicked'] is None and st['sign'] == 1 and st['vars'] == 1 and coupling.value == 0.15")
    assert ev("net_dd.value == RANDOM and vars_dd.value.startswith('One')")


def test_claims_match_the_numbers(a):
    ev = a.ev
    # kick: below the threshold the kick "has died away"; slower: still there at t = 60, all above zero
    assert ev("0.15 < 0.19 < GROW['th'] < 0.24") and ev("died(KICK)") and ev("KICK['t'] < 30")
    assert ev("not died(SLOW)") and ev("SLOW['positive']") == ev("N") and ev("SLOW['rate'] < 0 < GROW['rate']")
    # grows: settles, "all nodes above zero", the kicked node "of order 1"; the network is connected
    assert ev("GROW['positive']") == ev("N") and 0.5 < ev("GROW['mine'][-1]") < 1.5
    assert ev("abs(GROW['hist'][-1][1] - GROW['hist'][-10][1])") < 1e-3
    # modes: peak "rather than at the busiest node"; one mode grows; final state "matches closely"
    assert ev("PEAK != KICK['kicked']") and ev("PEAK_DEG < KICK['deg']")
    assert ev("GROWING") == 1 and ev("GROW['corr']") > 0.95
    # inhibit: "higher threshold"; same b dies away "if slowly"; a pattern of reds and blues
    assert ev("GROW['th'] < 0.24 < INHIB['th']") and ev("INHIB['rate'] < 0") and ev("not died(INHIB)")
    assert 0.6 < ev("INHIB['opposite']") < 1
    # alternate: grows; most links but "not all of them" join opposite signs; triangles exist; |κₙ| < κ₁
    assert ev("ALT['rate'] > 0") and ev("ALT['size'] > 1") and 0.6 < ev("ALT['opposite']") < 1
    assert ev("TRIANGLES") > 0 and ev("abs(KN) < K1")
    # hubs: "about the same" mean degree; hubs' threshold lower; b between them; grows there, dies on the random one
    assert abs(ev("SPECTRA[HUBS][0] - SPECTRA[RANDOM][0]")) < 0.2
    assert ev("HUB['th'] < 0.195 < GROW['th']") and ev("HUB['rate'] > 0") and ev("R195['rate'] < 0")
    assert ev("HUB['size'] > 1") and ev("R195['size'] < 0.01") and ev("K1_HUBS ** 2 >= HUB['deg']")
    # two: threshold (a + 1)/κ₁; one variable would grow at 0.35; dies away; turns, dipping below zero
    assert abs(ev("TWO['th'] - 2 / K1")) < 1e-9 and ev("0.35 > GROW['th']") and ev("died(TWO)")
    assert ev("DIPS") >= 2 and 8 < ev("PERIOD") < 16
