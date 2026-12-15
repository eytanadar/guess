"""The 'Beyond communities' story: each step shows the structure it describes, leaving a step mid-glide
doesn't let the glide run on, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-other-structure-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 10
    for title, tab, n in (("circles", "Overlapping", 29), ("one-each", "Overlapping", 29),
                          ("link", "Overlapping", 29), ("cliques", "Overlapping", 29),
                          ("core", "Core and periphery", 60), ("club", "Core and periphery", 34),
                          ("ladder", "Ranking", 30), ("scrambled", "Ranking", 30), ("space", "Latent space", 70),
                          ("link", "Overlapping", 29)):                       # scrolling back
        enter(a, title, ticks=300)
        assert ev("mode.tab") == tab and ev("len(g.nodes)") == n, title
    enter(a, "circles", ticks=300)
    assert all(ev(f"g.getNodeByName({v!r}).strokewidth") == 5 for v in a["SHARED"])
    enter(a, "one-each", ticks=300)
    assert ev("ov['view']") == "louvain"
    enter(a, "link", ticks=300)
    assert ev("ov['view']") == "link" and ev("ov['found']") == len(a["L_FOUND"])
    enter(a, "cliques", ticks=300)
    assert ev("ov['view']") == "cpm"
    enter(a, "core", ticks=300)
    assert ev("cp['net']") == a["PLANTED_NET"] and ev("core_matrix()") is not None
    assert ev("sum(1 for v in g.nodes if v.core == 1)") == a["PL"]["cn"]
    enter(a, "club", ticks=300)
    assert ev("cp['net']") == a["KARATE_NET"] and ev("cp['sbm']") is not None
    enter(a, "ladder", ticks=300)
    assert not ev("RK['scrambled']") and ev("RK['share']") == a["R_SHARE"]
    enter(a, "scrambled", ticks=300)
    assert ev("RK['scrambled']") and ev("RK['share']") == a["S_SHARE"] and ev("rank_chart()") is not None
    enter(a, "space", ticks=300)                                           # the glide ends on the layout
    assert abs(ev("likeness(where())") - a["R_KK"]) < 1e-6
    enter(a, "yours", ticks=300)
    assert ev("mode.tab") == "Overlapping" and ev("yours_tabs.selected") == "Overlapping"


def test_leaving_a_step_mid_glide(a):
    """A glide still moving the animals onto the ladder must not run on into the hidden-space network."""
    enter(a, "ladder", ticks=2)
    enter(a, "space", ticks=1)
    enter(a, "core", ticks=2)                                              # and again, onto the planted core
    enter(a, "circles", ticks=300)
    assert a.ev("mode.tab") == "Overlapping"


def test_claims_match_the_numbers(a):
    # circles: three people in two circles each
    assert a["SHARED"] == ["Ana", "Ben", "Cai"] and a["OV_N"] == 29
    # one-each: Louvain finds the three circles, each shared person counted once, the team keeps neither
    assert a["LV_CLEAN"] and a["LV_K"] == 3 and a["LEFT_OUT"] == ["Team"]
    # link and cliques: "exactly the three circles", the same people in two
    assert a["L_SAME"] and a["C_SAME"] and a["L_MULTI"] == a["C_MULTI"] == a["SHARED"]
    # core: exactly the planted 12; the fit is "far from 1"; densities "fall step by step"
    pl = a["PL"]
    assert a["PL_EXACT"] and pl["cn"] == 12 and pl["fit"] < 0.6 and pl["dcc"] > pl["dcp"] > pl["dpp"]
    # club: the core is the best-connected; the plain block model "finds exactly this split"
    kc = a["KC"]
    assert a["KC_TOP"] and a["KC_NMI"] > 0.99 and kc["dcc"] > kc["dcp"] > kc["dpp"]
    # ladder: ranks "match the hidden strengths closely"
    assert a["R_SHARE"] > 0.8 and a["R_RHO"] > 0.85 and a["R_UPS"] > 0
    # scrambled: still mostly downhill, "no longer matches strength"; the sweep rises
    assert 0.5 < a["S_SHARE"] < a["R_SHARE"] and abs(a["S_RHO"]) < 0.3
    assert a["COIN_DOWN"] > 0.5 and a["STEEP_DOWN"] > a["COIN_DOWN"] and a["STEEP_RHO"] > a["COIN_RHO"] + 0.5
    # space: scattered, the drawing says nothing; from the edges, "smooth gradients"
    assert abs(a["R_SCATTER"]) < 0.2 and a["R_KK"] > 0.7
