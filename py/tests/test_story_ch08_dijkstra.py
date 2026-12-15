"""The 'Shortest paths with lengths' story: each step sets the algorithm (or the route race) to the
point it describes, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-dijkstra-story")


def test_steps_set_their_state(a):
    N = a["N"]
    assert len(story_of(a)._children) == 10
    for title, k in (("map", 0), ("start", 1), ("closest", 3), ("update", 4), ("queue", 7), ("tree", N)):
        enter(a, title)
        assert a.ev("view.mode") == "Dijkstra" and a.ev("dk.src") == "Ashby" and a.ev("len(dk.settled)") == k
    assert a.ev("dict(dk.dist)") == a["END"][0]
    enter(a, "update")                                                    # scrolling back replays to the step
    assert a.ev("len(dk.settled)") == 4 and a.ev("dk.cur") == "Elling" and a.ev("dk.dist['Dunmore']") == 35
    enter(a, "fewer")
    assert a.ev("view.mode") == "Fewest roads or fewest km" and a.ev("(dk.src, route.to)") == ("Ashby", a["FAR_T"])
    enter(a, "surprise")
    assert a.ev("(dk.src, route.to)") == (a["SS"], a["ST"])
    enter(a, "tree")                                                      # a different start: replay from Ashby
    assert a.ev("dk.src") == "Ashby" and a.ev("len(dk.settled)") == N
    enter(a, "cost", ticks=400)
    assert a.ev("view.mode") == "Cost" and a.ev("cost.rows") == a["ROWS"] and a.ev("cost_chart()") is not None
    enter(a, "yours")
    assert a.ev("view.mode") == "Dijkstra" and a.ev("len(dk.settled)") == 0


def test_claims_match_the_numbers(a):
    ev = a.ev
    km = lambda u, v: ev(f"ROADS.edges[{u!r}, {v!r}]['km']")
    # map: two winding roads, "direct, but long"; start: Ashby's only roads go to Pellow and Irwell
    assert len(a["WINDING"]) == 2 and {"Dunmore", "Irwell"} in [set(p) for p in a["WINDING"]]
    assert sorted(ev("list(ROADS['Ashby'])")) == ["Irwell", "Pellow"] and km("Ashby", "Pellow") < km("Ashby", "Irwell")
    # closest: Pellow then Irwell are settled; Dunmore reached "by the long winding road"
    d3, settled3 = a["S3"][0], a["S3"][1]
    assert settled3 == ["Ashby", "Pellow", "Irwell"] and d3["Dunmore"] == d3["Irwell"] + km("Irwell", "Dunmore")
    assert ev("min(ROADS.edges[e]['km'] for e in ROADS.edges)") > 0       # "no road has negative length"
    # update: Elling is settled 4th; Dunmore's first route "used 2 roads", the new one "3 roads" and is shorter
    d4, settled4, cur4 = a["S4"][:3]
    assert settled4[-1] == cur4 == "Elling" and a["OLD4"] == d3["Dunmore"] > d4["Dunmore"]
    assert ev("nx.shortest_path_length(ROADS, 'Ashby', 'Dunmore')") == 2
    assert ev("nx.shortest_path(ROADS, 'Ashby', 'Dunmore', weight='km')") == ["Ashby", "Irwell", "Elling", "Dunmore"]
    # queue: "Not every relaxation helps"
    assert any(not b for _w, _n, b, _o in a["S7"][3]) and any(b for _w, _n, b, _o in a["S7"][3])
    # tree: distances "never go down"; a tree of n - 1 roads; "neither of the winding roads" in it
    assert a["ORDER"] == sorted(a["ORDER"]) and len(a["TREE"]) == a["N"] - 1 and a["WIND_USED"] == 0
    # fewer: Calder is "one of those where the two differ most", and its short route has more roads
    gap = lambda t: ev(f"km_of(routes('Ashby', {t!r})[0]) - km_of(routes('Ashby', {t!r})[1])")
    assert gap(a["FAR_T"]) == max(gap(t) for t in a["DIFFER"]) and len(a["SHORT"]) > len(a["HOP"])
    # surprise: "two extra roads" for a saving that is "just" small; the route goes "by way of Ashby"
    assert len(a["SSHORT"]) - len(a["SHOP"]) == 2 and 0 < ev("km_of(SHOP) - km_of(SSHORT)") <= 3
    assert "Ashby" in a["SSHORT"]
    # cost: heap "a little faster than n", the list near n², "the gap widens"
    assert 1 < a["SLOPE_B"] < 1.3 and 1.7 < a["SLOPE_A"] < 2.1
    ratios = [x / y for _n, x, y in a["ROWS"]]
    assert ratios == sorted(ratios)
