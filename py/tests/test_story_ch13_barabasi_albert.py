"""The Barabási–Albert story: each step reveals the grown network up to its own point, with its
own attachment rule and mode, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainer_stories import enter
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch13-barabasi-albert-story")


def shown(a):
    return sum(1 for n in a.s.graph.nodes if n.visible)


def test_steps_set_their_state(a):
    end = a["END"]
    for title, k, model, mode in (("start", 0, 0, "Grow it"), ("newcomers", 10, 0, "Grow it"),
                                  ("rich", 100, 0, "Grow it"), ("power law", end, 0, "Grow it"),
                                  ("uniform", end, 1, "Grow it"), ("big", end, 0, "Degree distributions"),
                                  ("hubs", end, 0, "Hubs")):
        enter(a, title)
        assert a["st"].k == k and shown(a) == k + 3, title
        assert a["st"].model == a["MODELS"][model] and a["mode"] == mode, title
    assert len(a["st"].sweep) == len(a["SIZES"])                           # the hub simulation ran
    enter(a, "exponential")
    assert a["st"].axes == "log-linear" and a.ev("dist_chart()") is not None
    enter(a, "newcomers")                                                  # scrolling back hides nodes again
    assert a["st"].k == 10 and shown(a) == 13 and a["st"].last is not None   # ...ending on the yellow newcomer
    # the reader changes the network in Your turn; an earlier step puts the story's network back
    enter(a, "yours")
    a.call("pick_m('3 edges per newcomer')")
    a.call("pick_model(MODELS[1])")
    enter(a, "rich")
    assert (a["st"].m, a["st"].seed, a["st"].k) == (2, 3, 100) and a["st"].model == a["MODELS"][0]
    assert a.ev("shown_degrees()") == a.ev("degs(100)")


def test_text_claims(a):
    ev = a.ev
    # "newcomers": "linked to the node with the most edges", "and to a node with only 2"
    assert ev("K1") == 10 and ev("HUB1_IS_TOP") and ev("before[low1]") == 2     # "after ten newcomers"
    # "rich": the next edge's chance at the hub is "N times" a newcomer's; the five largest arrived early
    assert ev("D2[TOP2[0]] % M0") == 0 and ev("max(TOP2)") < 20
    # "whole": "the mean creeps up towards 2m = 4"; the second hub "is the fifth newcomer" and has overtaken
    # one or more of the three nodes we started with
    assert 3.8 < ev("sum(D3) / N0") < 4
    assert ev("PREF[0][SECOND3]") == 5 and len(ev("BEATEN3")) == 2      # "fifth", "two of the three"
    assert ev("degs(20)[SECOND3]") >= 5                                   # "won several edges early on"
    # "power law": the formula gives half the nodes at degree m; ours has about that many
    assert 0.4 < ev("MIN3 / N0") < 0.6 and ev("MIN3") > 1.5 * ev("D3").count(3)     # "by far the commonest"
    # "uniform": no runaway hub, and "the oldest nodes still lead"
    assert ev("DU[ORDERU[0]]") < ev("D3[ORDER3[0]]") / 2 and ev("max(ORDERU[:3])") < 20
    # "big": k_max from the formula is "quite close" to what we see; fits from small k "come out below 3"
    big = ev("max(B['pref'])")
    assert abs(ev("KMAX_PREF") - big) / big < 0.1
    assert ev("FIT['alpha']") < 3 and abs(ev("TAIL['alpha']") - 3) < 2 * ev("TAIL['sigma']")
    # "exponential": "the same rough reckoning works here too"
    assert abs(ev("KMAX_UNIF") - ev("max(B['unif'])")) / ev("max(B['unif'])") < 0.25
