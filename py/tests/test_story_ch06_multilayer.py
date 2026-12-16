"""The 'Multilayer and temporal networks' story: each step switches to the graph it describes and sets it
up, and the claims fixed in its text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-multilayer-story")


def gname(a):
    return a.ev("graphNames()[0]")


def lit(a):
    return {frozenset((e.node1.label, e.node2.label)) for e in a.s.graph.edges if e.width == 5}


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "layers")
    assert gname(a) == "transport" and a["trip"] == [] and not any(e.width == 5 for e in a.s.graph.edges)
    enter(a, "trip")
    p = a["ml_p1"]
    assert lit(a) == {frozenset(s) for s in zip(p, p[1:])}
    assert f"**{a['ml_min1']} minutes**" in a.ev("trip_text()")
    enter(a, "change")
    p = a["ml_p2"]
    assert lit(a) == {frozenset(s) for s in zip(p, p[1:])}
    enter(a, "people")
    assert gname(a) == "people" and len(a.s.graph.nodes) == 10
    enter(a, "stacked")
    assert gname(a) == "layers" and len(a.s.graph.nodes) == a["ml_copies"]
    enter(a, "contacts")
    assert gname(a) == "contacts" and all(e.labelvisible and e.width == 1.5 for e in a.s.graph.edges)
    enter(a, "spread")
    red = {n.name for n in a.s.graph.nodes if n.size == 26}
    assert red == set(a["ml_ill"]) and a["ml_cur"]["view"] == "day 5"
    enter(a, "missed")
    who = a.node(a["ml_who"])
    assert who.size == 30 and len([e for e in a.s.graph.edges if e.width == 3.5 and who in e]) == len(
        [c for c in a["CONTACTS"] if a["ml_who"] in c[:2]])
    enter(a, "spread")                                     # scrolling back: the yellow ring is gone
    assert a.node(a["ml_who"]).size == 18
    enter(a, "yours")
    assert gname(a) == "transport" and a["trip"] == []
    a.click("University")
    a.click("East")
    assert "**31 minutes**" in a.ev("trip_text()")


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave the spread or a trip part-way for another graph; nothing carries on."""
    enter(a, "spread", ticks=2)
    assert a["ml_cur"]["view"] in ("day 2", "day 3")
    enter(a, "layers", ticks=20)
    assert gname(a) == "transport" and not a.s.gui.timers and a["ml_cur"]["view"] == "three layers"
    enter(a, "trip", ticks=1)
    enter(a, "contacts", ticks=20)
    assert not a.s.gui.timers and not any(e.width == 5 for e in a.s.graph.edges)
    enter(a, "layers")
    assert not any(e.width == 5 for e in a.s.graph.edges)


def test_claims_match_the_numbers(a):
    # trip: rides and changes, and the bus layer cannot reach the air layer without changes
    G = a["ml_G"]
    rides = G.edge_subgraph([(u, v) for u, v, k in G.edges(data="kind") if k == "ride"])
    assert not nx.has_path(rides, "Old Town", "Faraway")
    assert a["ml_min1"] == 121 and len(a["ml_ch1"]) == 2
    # change: changing at once beats changing later; the trip needs both layers
    assert a["ml_min2"] < a["ml_min3"] and a["ml_where2"] == "Old Town" and a["ml_where3"] == "Central bus"
    # people: the example pair has more than one kind of tie; all three or two layers each
    assert len(a["ml_kinds"][frozenset(a["ml_ex"])]) > 1
    assert a["ml_one"] == [] and a["ml_copies"] == 3 * len(a["ml_all3"]) + 2 * (10 - len(a["ml_all3"]))
    # contacts: undated, everyone is reachable from Ana
    assert len(a["ml_static"]) == 10 and a["ml_reach"] == "all ten"
    # missed: one person, every meeting before the other person fell ill
    assert a["ml_missed"] == [a["ml_who"]]
    ill = a["ml_ill"]
    for u, w, d in a["CONTACTS"]:
        if a["ml_who"] in (u, w):
            other = w if u == a["ml_who"] else u
            assert d < ill[other] and d < a["ml_met_ill"][0]
    # rule 8 and rule 14
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("ml_")}
    for gr in ("transport", "people", "contacts", "layers"):
        a.call(f"use({gr!r})")
        assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
