"""The 'Random failure' story: each step builds its network and sets φ, and the claims fixed in its
text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch15-random-failure-story")


def test_steps_set_their_state(a):
    POIS, POW = a["MODELS"]
    assert len(story_of(a)._children) == 9
    for title, model, phi, tab in (("intact", POIS, 1.0, "Fail nodes"), ("half", POIS, 0.5, "Fail nodes"),
                                   ("gone", POIS, 0.25, "Fail nodes"), ("hubs", POW, 0.25, "Fail nodes"),
                                   ("tails", POW, 0.15, "Heavy tails"), ("fewer", POIS, 0.8, "Fail nodes"),
                                   ("theory", POIS, 0.6, "Fail nodes"), ("yours", POIS, 1.0, "Fail nodes")):
        enter(a, title)
        assert a["st"]["model"] == model and a["st"]["phi"] == phi and a["mode"].tab == tab, title
        assert a["st"]["failing"] is None and a["phislider"].value == phi and a["network"].value == model
        assert a.ev(f"big({phi}, st['model'])") == a.ev("len(pieces(present(st['phi']))[0])")
    enter(a, "theory")
    assert a.ev("fail_chart()") is not None and len(a["st"]["trace"]) >= 101       # dots at every φ
    enter(a, "tails")
    assert a.ev("tails_chart()") is not None


def test_claims_match_the_numbers(a):
    ev = a.ev
    N, P, W = a["N"], a["P"], a["NET"][a["MODELS"][1]]
    big, kept, second, count = a["big"], a["kept"], a["second"], a["count"]
    # intact: "most nodes have between two and five links"; the rest of the network "got no links at all"
    pk = P["pk"]
    assert sum(pk[2:6]) > 0.5 and P["alone"] == N - big(1.0)
    # fewer: the giant lost "little more than" the nodes that failed
    assert N - kept(0.8) <= big(1.0) - big(0.8) <= 1.2 * (N - kept(0.8))
    # half: "now the giant is shrinking faster than the network"; more pieces than at 0.8
    assert big(0.5) / kept(0.5) < big(0.8) / kept(0.8) - 0.1 and count(0.5) > count(0.8)
    # gone: "no giant component any more"; φ_c is "just above where we are now"
    assert big(0.25) < 0.15 * kept(0.25) and 0.25 < a["PC"] < 0.3
    # return: the giant "swallows the other big pieces" and "grows so much faster than the number of nodes"
    assert second(0.4) < second(0.3) and big(0.4) - big(0.3) > 1.5 * (kept(0.4) - kept(0.3))
    # theory: "agree well for large φ"; near φ_c a piece of the network "where the theory says zero"
    for phi in (0.6, 0.7, 0.8, 0.9):
        assert abs(big(phi) - ev(f"theory_n({phi})")) < 0.08 * N
    assert ev("theory_n(0.25)") < 0.5 and big(0.25) > 1
    # hubs: "about the same mean degree"; "most nodes have two or three links"; the threshold falls
    assert abs(a["Q1"] - a["K1"]) < 0.2 and W["pk"][2] + W["pk"][3] > 0.5
    assert big(0.25, a["MODELS"][1]) > 2 * big(0.25) and a["PCW"] < a["PC"] - 0.05 and a["Q2"] > a["K2"]
    # tails: grid needs the most; the Internet keeps a giant until "all but a fraction of a per cent" fail
    assert a["GRID_PC"] > a["BLOG_PC"] > a["NET_PC"] and a["NET_PC"] < 0.01
    assert ev("cut_pc(100000)") < ev("cut_pc(100)") / 10
