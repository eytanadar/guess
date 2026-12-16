"""The 'Computing degrees and clustering' story: each step loads the network it talks about and runs its own
animation, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-degrees-clustering-story")


def which(a):
    return a["net"].name


def test_steps_set_their_state(a):
    hubs, even = a["ds_NAMES"]
    assert len(story_of(a)._children) == 7
    enter(a, "degrees")
    assert which(a) == hubs and a["one"].node is None and a["allpass"].done == []
    assert a.node(a["ds_hub"]).label == str(a["ds_hk"])
    enter(a, "hub")
    one = a["one"]
    assert one.node == a["ds_hub"] and one.i == a["ds_hp"] and len(one.closed) == a["ds_ht"]
    assert a.ev("one_chart()") is not None
    enter(a, "every")
    assert which(a) == hubs and a["one"].node is None and len(a["allpass"].done) == 40
    assert a["allpass"].checks == a["ds_h"]["checks"] and a["allpass"].tri // 3 == a["ds_h"]["tri"]
    enter(a, "even")
    assert which(a) == even and a["allpass"].checks == a["ds_e"]["checks"] == 240
    enter(a, "why")
    assert which(a) == hubs and a["allpass"].done == [] and a["sim"].rows == []
    enter(a, "bigger")
    assert a["sim"].rows == a["ds_rows"] and a.ev("sim_chart()") is not None
    enter(a, "hub")                                          # scrolling back: the hub's pairs again
    assert a["sim"].rows == [] and a["one"].i == a["ds_hp"]
    enter(a, "yours")
    assert which(a) == hubs and a["one"].node is None
    a.click("p5")
    a.press("All pairs at once")
    assert a["one"].node == "p5" and a["one"].i == len(a["one"].pairs)


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave an animation part-way for the other network; nothing carries on."""
    enter(a, "every", ticks=3)
    assert 0 < len(a["allpass"].done) < 40
    enter(a, "even", ticks=2)
    assert which(a) == a["ds_NAMES"][1] and len(a["allpass"].done) <= 3
    enter(a, "hub", ticks=3)
    assert which(a) == a["ds_NAMES"][0] and 0 < a["one"].i < a["ds_hp"]
    enter(a, "degrees", ticks=50)
    assert not a.s.gui.timers and a["one"].node is None and a["allpass"].done == []


def test_claims_match_the_numbers(a):
    h, e = a["ds_h"], a["ds_e"]
    # degrees: preferential attachment, a few hubs
    assert h["ks"][0] >= 3 * h["k1"]
    # hub: the most neighbours; a degree-2 node needs one check
    assert a["ds_hk"] == h["ks"][0] and a["ds_hp"] == a["ds_hk"] * (a["ds_hk"] - 1) // 2
    # every: the biggest four take "almost two thirds"; triangles three times over
    assert a["ds_top_words"] == "almost two thirds" and 0.6 <= a["ds_top_share"] < 2 / 3
    assert h["checks"] == sum(k * (k - 1) // 2 for k in h["ks"]) and h["ks"].count(2) == a["ds_twos"]
    # even: fewer checks, more edges
    assert e["checks"] < h["checks"] and e["m"] > h["m"] and e["ks"] == [4] * 40
    # why: mean degrees close, mean squares far apart; the hub's k² beats ds_sq degree-2 nodes
    assert abs(h["k1"] - e["k1"]) < 0.25 and h["k2"] > 1.3 * e["k2"]
    assert a["ds_hk"] ** 2 > 4 * a["ds_sq"]
    # bigger: even exactly in step, preferential attachment faster than n, the power law faster still
    assert a["ds_e1"] // a["ds_e0"] == a["ds_f"] == 64
    assert a["ds_f"] < a["ds_b1"] / a["ds_b0"] < a["ds_x1"] / a["ds_x0"] and a["ds_slope_x"] > 1.4
    # rule 8 and rule 14
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("ds_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
