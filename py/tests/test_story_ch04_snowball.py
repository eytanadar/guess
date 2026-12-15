"""The 'sampling hidden populations' story: each step draws the sample (or the many samples) it describes,
and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-snowball-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    last, view = a["last"], a["view"]
    enter(a, "hidden")
    assert view["mode"] == "trait" and last.sample == [] and a["interviews"].value == 80
    some = next(v for v in a["G"] if a["HAS_TRAIT"][v])
    assert a["NODE"][some].color == a["AMBER"]
    enter(a, "waves")
    assert last.method == "snowball" and last.sample == a["S20"]
    start = a["NODE"][a["S20"][0]]
    assert start.label == "start" and start.labelvisible and start.color == "250,250,250"   # visible on dark
    enter(a, "snowball")
    assert last.sample == a["S80"] and set(a["curves"]) == {"snowball"}
    enter(a, "often")
    assert view["mode"] == "snowheat" and last.sample == [] and not start.labelvisible
    enter(a, "walk")
    assert last.method == "walk" and last.sample == a["WALK"]
    enter(a, "weights")
    assert last.sample == a["WALK"] and set(a["curves"]) == {"snowball", "walk"}
    a.call("chart()")                                                   # the chart draws for this state
    enter(a, "unbiased")
    assert view["mode"] == "walkheat"
    enter(a, "waves")                                                   # scrolling back draws its own sample
    assert last.sample == a["S20"] and a["interviews"].value == 20
    a.press("Random-walk sample")
    enter(a, "yours")
    assert view["mode"] == "trait" and last.sample == [] and a["curves"] == {} and a["interviews"].value == 80


def test_leaving_mid_glide(a):
    enter(a, "snowball", ticks=0)                                       # referrals still travelling
    enter(a, "walk", ticks=1)
    assert a["last"].sample == a["WALK"] and a["last"].method == "walk"
    enter(a, "often", ticks=0)
    enter(a, "hidden")
    assert a["view"]["mode"] == "trait" and a["last"].sample == []


def test_claims_match_the_numbers(a):
    ev, tk, tp = a.ev, a["TRUE_K"], a["TRUE_P"]
    # hidden: the trait is "commoner among the well connected"
    assert ev("trait_of(TOP)") > 2 * ev("trait_of(LOW)")
    # waves: the first 20 overestimate degree and trait
    assert a["K20"] > 1.5 * tk and a["P20"] > 1.5 * tp
    # snowball: "the bias stays"; hubs over-represented ("about twice" chosen in code)
    assert ev("verdict(K80)") == "too high" and a["P80"] > tp
    # often: the people found most often "are the hubs"; "the bias does not average away"
    assert ev("sum(G.degree(v) for v in FOUND_MOST) / 10") > 4 * tk
    assert a["SNOW_K"] > 1.3 * tk and a["SNOW_P"] > tp
    # walk: "even more biased than the snowball"; one person interviewed several times
    assert a["KW"] > a["K80"] and a["KW"] > 2 * tk and ev("WALK.count(REPEAT)") >= 3
    # weights: degree "about right", trait "well above", the estimate "swings"
    assert ev("verdict(KWW)") == "about right" and a["PWW"] > 1.2 * tp
    assert a["SWING"][1] - a["SWING"][0] > 0.1
    # unbiased: visits "in proportion" to degree; the weighted average is right; single walks "scatter"
    assert abs(a["PER_LOW"] / a["PER_HUB"] - 1) < 0.1
    assert abs(a["WALK_K"] - tk) < 0.1 and abs(a["WALK_P"] - tp) < 0.01
    assert a["WALK_SPREAD"][0] < tp - 0.05 and a["WALK_SPREAD"][1] > tp + 0.05


def test_no_line_reads_as_a_numbered_list(a):
    import re
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
