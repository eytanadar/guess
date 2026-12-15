"""The 'Synchronization' story: each step plays its own network and coupling to the end of its run, and
the claims fixed in its text hold for the numbers of that run."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch17-synchronization-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    ev = a.ev
    for title, net, K, t in (("clocks", "random", 0.0, 0.0), ("alone", "random", 0.0, 40.0),
                             ("pull", "random", 0.25, 40.0), ("weak", "random", 0.08, 40.0),
                             ("cluster", "random", 0.16, 40.0), ("hubs", "powerlaw", 0.1, 40.0),
                             ("ring", "ring", 0.3, 40.0), ("sweep", "random", 0.4, 40.0),
                             ("shortcuts", "smallworld", 0.3, 40.0), ("yours", "random", 0.25, 0.0)):
        enter(a, title)
        assert a["osc"]["net"] == net and a["k_sl"].value == K and a["osc"]["t"] == t, title
    # the step's run on screen is the run its text quotes
    enter(a, "cluster")
    assert ev("np.allclose(osc['theta'], CLUSTER['th'])")
    enter(a, "pull")                     # scrolling back starts again from the same phases
    assert ev("np.allclose(osc['theta'], PULL['th'])")
    assert ev("abs(osc['rs'][-1][1] - PULL['rs'][-1][1])") < 1e-9


def test_claims_match_the_numbers(a):
    ev = a.ev
    # alone: r "stays low", about 1/sqrt(N)
    assert ev("ALONE['r']") < 0.15 and ev("R0") < 0.2
    # pull: "one colour spreads"
    assert ev("PULL['r']") > 0.7
    # weak: below the threshold, "no better than with no coupling"
    assert ev("0.08 < KR") and abs(ev("WEAK['r'] - ALONE['r']")) < 0.05
    # cluster: just above the threshold, "splits in two"; stragglers are the clocks with extreme rates
    assert ev("KR < 0.16") and 0.3 < ev("CLUSTER['r']") < 0.7
    assert 0.25 * a["N"] < ev("N_LOCKED") < 0.75 * a["N"]
    assert ev("W_OUT") > 1.5 * ev("W_IN")
    # hubs: "a few more links"; K = 0.1 is "between the two thresholds"; hubs more in step than the rest
    assert 1 < ev("AS['powerlaw'].sum() / AS['random'].sum()") < 1.2
    assert ev("KP < 0.1 < KR") and ev("HUBS['r']") > ev("HUBS_R['r']")
    assert ev("R_HUBS") > 2 * ev("R_REST")
    # ring: K_c "about the same as for the random network"; K = 0.3 "more than twice that"; r low;
    # neighbours agree; the far side is N // 6 steps away (three neighbours each side)
    assert abs(ev("KG - KR")) < 0.03 and ev("0.3 > 2 * KG") and ev("RING['r']") < 0.3
    assert ev("local(RING['th'], 'ring')") > 0.7
    assert ev("deg('ring').max()") == ev("deg('ring').min()") == 6
    # sweep: hubs pass 0.5 first, then random, both above K_c; the ring never does
    hub, rnd = ev("first_half('powerlaw')"), ev("first_half('random')")
    assert hub < rnd and ev("first_half('ring')") is None
    assert hub > ev("k_crit(osc['sweepA']['powerlaw'])") and rnd > ev("k_crit(osc['sweepA']['random'])")
    # shortcuts: same mean degree, the formula "hardly changes", r much higher; λ₂ up, ratio down
    assert ev("deg('smallworld').mean()") == 6 and abs(ev("k_crit(AS['smallworld']) - KG")) < 0.01
    assert ev("SMALL['r']") > 2 * ev("RING['r']")
    assert ev("LAP_SW[0]") > 5 * ev("LAP_RING[0]")
    assert ev("LAP_SW[1] / LAP_SW[0]") < ev("LAP_RING[1] / LAP_RING[0]") / 5

