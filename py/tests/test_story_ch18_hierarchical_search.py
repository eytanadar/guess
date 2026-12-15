"""The 'hierarchical model for messages' story: each step builds the network for its α and number of hierarchies
and passes the letter as far as it says, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch18-hierarchical-search-story")


STEPS = (("groups", 1.0, 1, 0.0, None), ("friends", 1.0, 1, 0.0, None), ("one", 1.0, 1, 0.0, "P11"),
         ("stuck", 2.0, 1, 0.0, "stuck"), ("two", 2.0, 2, 0.0, "P22"), ("random", 0.0, 2, 0.0, "P02"),
         ("drop", 1.0, 2, 0.25, "PD"), ("one", 1.0, 1, 0.0, "P11"))


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    msg, net = a["msg"], a["net"]
    for title, al, H, p, path in STEPS:
        enter(a, title, ticks=400)
        assert (net["alpha"], net["H"], net["seed"]) == (al, H, 1)
        assert (a["aslider"].value, a["hslider"].value, a["drop"].p, a["pslider"].value) == (al, H, p, p)
        assert a.ev("model(net['alpha'], net['H'])") == (net["leaf"], net["adj"])    # the network the text quotes
        assert (msg["src"], msg["dst"]) == (a["SRC"], a["DST"])
        want = [a["SRC"]] if path is None else a["P21"][:a["STUCK"] + 1] if path == "stuck" else a[path]
        assert msg["path"] == want
        assert (msg["state"] == "dropped") == (title == "drop")   # only there does a holder give up
    enter(a, "searchable", ticks=600)
    assert a["sim"]["i"] == len(a["SIM_ALPHAS"]) and a.ev("success_chart()") is not None
    a.call("new_network()")
    enter(a, "yours")
    assert a["net"]["seed"] == 1 and msg["path"] == [a["SRC"]] and a["drop"].p == 0.25


def test_leaving_mid_glide_is_safe(a):
    """A glide still running must not hop on the next step's network (scrolling fast)."""
    enter(a, "stuck", ticks=2)
    assert 0 < len(a["msg"]["path"]) - 1 < a["STUCK"]
    enter(a, "two", ticks=400)
    assert a["msg"]["path"] == a["P22"] and a["net"]["H"] == 2
    a.call("sim.update(rows={}, len={}, i=0)")                           # as if the simulation never ran
    enter(a, "searchable", ticks=3)                                       # leave it half-way
    assert 0 < a["sim"]["i"] < len(a["SIM_ALPHAS"])
    enter(a, "one", ticks=400)
    assert a["sim"]["timer"] is None and a["sim"]["i"] == 0 and a["msg"]["path"] == a["P11"]
    enter(a, "searchable", ticks=600)                                     # coming back runs it from the start
    assert a["sim"]["i"] == len(a["SIM_ALPHAS"]) and a["drop"].p == 0.25


def test_claims_match_the_numbers(a):
    # groups: the target is "at the other end", the top of the tree
    assert a["D11"][0] == a["D_DRAWN"] + 1
    # friends: at α = 1 most friendships stay close; stuck: at α = 2 "almost all the rest" within distance 2
    assert a["SAME1"] > a["M1"] / 2 and a["NEAR2"] > 0.9 * a["M2"] and a["SAME2"] > a["SAME1"]
    # one: arrives, distance falls without rising
    assert a["OK11"] and a["D11"] == sorted(a["D11"], reverse=True)
    # stuck: never arrives, never closer than where it started, all in the left half
    assert not a["OK21"] and set(a["D21"]) == {a["D21"][0]} and a["HALF21"] and len(a["P21"]) - 1 == 60
    # two: closer start, much faster, and shortcuts come from hierarchy 2
    assert a["OK22"] and a["D22"][0] < a["D11"][0] and len(a["P22"]) < len(a["P11"]) / 2 and 2 in a["V22"]
    # random: the distance "goes up as well as down", slower than with homophily
    assert a["OK02"] and a["UP02"] >= 1 and len(a["P02"]) > len(a["P22"])
    # drop: the chain that survives "only" rarely; this letter is dropped
    assert a["OK12"] and a["LIVE"] < 0.25 and not a["OKD"] and a["PD"] == a["P12"][:len(a["PD"])]


def test_simulation_matches_its_text():
    a = App("ch18-hierarchical-search-story")
    a.call("drop.p = 0.25\nsim.update(rows={}, len={}, i=0)\nwhile sim_step(): pass")
    r = {k: dict(v) for k, v in a["sim"]["rows"].items()}
    one, two, three = r["1 hierarchy"], r["2 hierarchies"], r["3 hierarchies"]
    # "with no homophily, one hierarchy does best"
    assert one[0.0] > two[0.0] > three[0.0]
    # "with one hierarchy, the more homophily the fewer letters arrive"
    assert one[2.0] < 0.1 < 0.4 < one[0.0] and one[2.0] < one[1.0] < one[0.0]
    # "with two or three, homophily helps, and even strong homophily still works"
    for h in (two, three):
        assert max(h.values()) > h[0.0] + 0.2 and h[2.0] > 0.4 and h[2.0] > 10 * one[2.0]
    # "under five hops on average"
    assert all(t < 5 for pts in a["sim"]["len"].values() for _a, t in pts)
    assert "rising to" in a.ev("sim_story()")
