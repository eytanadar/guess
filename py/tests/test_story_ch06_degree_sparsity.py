"""The 'Degree, density and sparsity' story: each step loads its network and lights up what it talks about,
or grows a network under one rule, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-degree-sparsity-story")


def amber(a):
    return sorted(v.name for v in a.ev("list(g.nodes)") if v.color == a["sp_AMBER"])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    enter(a, "degrees")
    assert a["view"].current == a["sp_KARATE"] and a.ev("graphNames()[0]") == "main"
    assert all(v.label == str(v.degree) and v.labelvisible for v in a.ev("list(g.nodes)"))
    enter(a, "two ends")
    assert amber(a) == [a["sp_hub"]]
    assert a.ev(f"len([e for e in g.edges if e.color == sp_AMBER])") == a["sp_hub_k"]
    enter(a, "density")
    assert amber(a) == [] and a.ev("plotFrequency(degree)") is not None
    enter(a, "sparse")
    assert a["view"].current == a["sp_POWER"] and len(a.ev("list(g.nodes)")) == a["sp_p"]["n"]
    enter(a, "directed")
    assert a["view"].current == a["sp_WORM"] and len(amber(a)) == 1
    assert a.ev("len([v for v in g.nodes if v.color == sp_CYAN])") == 1
    enter(a, "fixed friends")
    assert a.ev("graphNames()[0]") == "growing" and a["grow"].rule == a["RULES"][0]
    assert a["grow"].n == a["GROW_N"] and len(a.ev("list(g.edges)")) == a["sp_fixed"][1]["m"]
    enter(a, "a share")
    assert a["grow"].rule == a["RULES"][1] and len(a.ev("list(g.edges)")) == a["sp_few"][1]["m"]
    enter(a, "two ends")                                    # scrolling back: the karate club again
    assert a.ev("graphNames()[0]") == "main" and amber(a) == [a["sp_hub"]]
    enter(a, "yours")
    a.set("dropdown", "Network", a["sp_NAMES"][1])
    assert "add up to **318** = 2m" in a.markdown()


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave a growth part-way for another network; nothing carries on."""
    enter(a, "fixed friends", ticks=5)
    assert 0 < a["grow"].n < a["GROW_N"]
    enter(a, "directed", ticks=0)
    assert not a.s.gui.timers and a.ev("graphNames()[0]") == "main" and a["view"].current == a["sp_WORM"]
    enter(a, "a share", ticks=3)
    enter(a, "degrees", ticks=50)
    assert not a.s.gui.timers and a["view"].current == a["sp_KARATE"]


def test_claims_match_the_numbers(a):
    k, p, w = a["sp_k"], a["sp_p"], a["sp_worm"]
    assert sum(k["ks"]) == 2 * k["m"] == 156 and max(k["ks"]) == a["sp_hub_k"]
    assert a["sp_below"] > k["n"] / 2                                   # "a few ... pull the mean up"
    assert p["c"] < k["c"] and p["rho"] < k["rho"] / 10                  # "lower", "only"
    assert all(x["rho"] < a["sp_cap"] / 100 for x in a["sp_und"] if x["n"] > 100)
    assert a["sp_in_sum"] == a["sp_out_sum"] == w["m"]
    assert a["sp_in"][0] > 2 * a["sp_in"][1]                             # "need not balance at all"
    f0, f1 = a["sp_fixed"]
    assert abs(f1["c"] - 6) < 0.5 and abs(f1["c"] - f0["c"]) < 0.5        # "close to 6", "hardly moves"
    assert a["sp_drop_words"] == "about a quarter"
    s0, s1 = a["sp_few"]
    assert s1["c"] > 3 * s0["c"] and all(abs(x["rho"] - 0.1) < 0.02 for x in (s0, s1))   # "near 0.1"
    for md in a.markdown().split("\n"):                                  # rule 8 and rule 14
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("sp_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
