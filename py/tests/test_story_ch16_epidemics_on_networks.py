"""The 'Epidemics on networks' story: each step replays the outbreak it describes to its step, and the
claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch16-epidemics-on-networks-story")


def state(a):
    sim = a["sim"]
    return sim["net"], a["mode"].tab, a["beta_sl"].value, sim["t"]


def test_steps_set_their_state(a):
    R, H, S = a["R"], a["H"], a["S"]
    assert len(story_of(a)._children) == 8
    enter(a, "contacts")
    assert state(a) == ("random", "Outbreak", 0.1, 0) and a["sim"]["seed"] == R["start"]
    a.click(a["g"].nodes[0])                          # the reader starts elsewhere …
    enter(a, "early")                                 # … the step replays its own outbreak
    assert state(a) == ("random", "Outbreak", 0.1, a["EARLY_T"]) and a["sim"]["seed"] == R["start"]
    assert len(a["sim"]["tree"]) == a["EARLY"] - 1    # "exactly ... edges, one for each person infected"
    enter(a, "peak")
    assert a["sim"]["t"] == R["peak_t"] and a.ev("outbreak_chart()") is not None
    assert round(a["sim"]["curve"][-1][2] * R["n"]) == R["peak"]
    enter(a, "over")
    assert a["sim"]["t"] == R["end"] and not any(x == "I" for x in a["sim"]["state"].values())
    assert sum(1 for x in a["sim"]["state"].values() if x == "S") == R["missed"]
    enter(a, "hubs")
    assert state(a) == ("hubs", "Outbreak", 0.1, H["end"]) and a["sim"]["seed"] == H["start"]
    assert a["net_dd"].value == "A few hubs (power-law degrees)"
    enter(a, "first")
    assert state(a) == ("hubs", "Who catches it first", 0.1, H["end"]) and a.ev("hubs_chart()") is not None
    enter(a, "school")
    assert state(a) == ("school", "Outbreak", 0.02, S["end"]) and a["sim"]["seed"] == S["start"]
    assert abs(1 - a["sim"]["curve"][-1][1] - S["reached"]) < 1e-9
    enter(a, "early")                                 # scrolling back rebuilds the first network and replays
    assert state(a) == ("random", "Outbreak", 0.1, a["EARLY_T"])
    enter(a, "yours")
    assert state(a) == ("random", "Outbreak", 0.1, 0) and a["sim"]["seed"] is None and a["gamma_sl"].value == 0.2


def test_leaving_mid_glide(a):
    """A glide still running when the next step changes network must not carry on into it."""
    enter(a, "contacts")
    enter(a, "over", ticks=2)                         # leave while the outbreak is still being played
    enter(a, "school")
    assert state(a) == ("school", "Outbreak", 0.02, a["S"]["end"])
    enter(a, "hubs", ticks=1)
    enter(a, "peak")
    assert state(a) == ("random", "Outbreak", 0.1, a["R"]["peak_t"])


def test_claims_match_the_numbers(a):
    R, H, S, ev = a["R"], a["H"], a["S"], a.ev
    # peak: "lower and later" than fully mixed
    assert a["slower"] and R["peak"] / R["n"] < R["mix_peak"] and R["peak_t"] > R["mix_t"]
    # over: those who escaped have fewer contacts; the outbreak shown is "typical", near the theory;
    # fully mixed ends with "far more" (the end of the dashed curve)
    assert R["km"] < R["kc"] - 1
    assert abs(R["reached"] - a["TAKE"]["random"][1]) < 0.03 and a["TAKE"]["random"][0] < 1
    assert abs(R["reached"] - R["pred"]) < 0.03 and R["mixed"] > R["pred"] + 0.15
    enter(a, "peak")                                  # the dashed curve the step draws (β = 0.10) ends there
    assert abs(R["mixed"] - ev("mixed_curve('random', 400)[-1][3]")) < 1e-9
    # hubs: "about the same number of contacts"; "most people have two or three ... a few have twenty or more";
    # peaks "well before" fully mixed, yet "ends smaller"
    assert abs(ev("mean_degree('hubs')") - ev("mean_degree('random')")) < 0.5
    assert ev("sum(1 for k in deg['hubs'].values() if k in (2, 3))") > 100
    assert 0 < ev("sum(1 for k in deg['hubs'].values() if k >= 20)") <= 10
    assert a["faster"] and H["mix_t"] - H["peak_t"] >= 5
    # "doesn't end bigger": theory below the random network's, which has "slightly fewer contacts"
    assert H["pred"] < R["pred"] and H["reached"] <= R["reached"]
    assert 0 < ev("mean_degree('hubs')") - ev("mean_degree('random')") < 0.5
    # first: following a contact finds "someone with" about twice the contacts; early cases are the well connected
    assert ev("excess('hubs')") > 2 * ev("mean_degree('hubs')")
    assert H["early"] > 3 * H["late"]
    # school: "many more" contacts; at β = 0.1 nearly everyone; the large outbreaks fall "well short" of the
    # prediction; contacts are clustered, unlike the random network
    assert ev("mean_degree('school')") > 3 * ev("mean_degree('random')") and a["SCHOOL10"] > 0.95
    assert a["SCHOOL"][1] < S["pred"] - 0.05 and abs(S["reached"] - a["SCHOOL"][1]) < 0.03
    assert a["CLUST"]["school"] > 10 * a["CLUST"]["random"]
