"""The railway story: each step shows its own network (stops, trains or bipartite) and trip, and the
claims fixed in its text hold for the invented railway."""
import re

import networkx as nx
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch02-rail-spaces-story")


def lit(a):
    return sorted(n.name for n in a["ends"])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    for title, view, trip in (("stops", "stop", None), ("trip", "stop", "TRIP"), ("trains", "train", "TRIP"),
                              ("compare", "train", "OTHER"), ("bipartite", "member", "TRIP"),
                              ("projection", "train", None), ("trip", "stop", "TRIP"), ("yours", "stop", None)):
        enter(a, title)
        assert a["view"] == view, title
        assert lit(a) == (sorted(a[trip]) if trip else []), title
        kinds = ("stop", "train") if view == "train" else (view,)
        assert all(e.visible == (e.kind in kinds) for e in a.s.graph.edges), title
        if trip:
            path = [e for e in a.s.graph.edges if e.visible and e.width == 6]
            assert path and all(e.color == a["YELLOW"] for e in path), title
            assert all(a.node(v).color == a["YELLOW"] for v in a[trip])
    enter(a, "projection")
    assert a.node(a["T_CHANGE"][0]).color == a["YELLOW"]


def test_claims_match_the_numbers(a):
    STOPS, TRAINS, BIP, LINES = a["STOPS"], a["TRAINS"], a["BIP"], a["LINES"]
    DS, DT = a["DS"], a["DT"]
    # stops: some stations on two lines, one on three
    served = {}
    for ln, cells in LINES.items():
        for c in cells:
            served[a["station"][c]] = served.get(a["station"][c], 0) + 1
    assert sorted(served.values())[-2:] == [2, 3] and len(a["VALE_LINES"]) == 3
    # trip: no other trip is longer by stops; two trains
    assert DS[a["TRIP"]] == max(DS.values()) and a["T_TRAINS"] == 2 and len(a["T_CHANGE"]) == 1
    # trains: every line a clique
    for cells in LINES.values():
        names = [a["station"][c] for c in cells]
        assert all(TRAINS.has_edge(u, v) for u in names for v in names if u != v)
    # compare: fewer stops but more trains
    assert a["O_STOPS"] < a["T_STOPS"] and a["O_TRAINS"] > a["T_TRAINS"]
    assert a["MEAN_T"] < a["MEAN_S"] and a["ONE_TRAIN"] == TRAINS.number_of_edges()
    # bipartite: half the edges lead to a line; it projects onto the trains network
    assert a["T_BIP"] == 2 * a["T_TRAINS"] and nx.is_bipartite(BIP)
    proj = nx.bipartite.projected_graph(BIP, list(STOPS))
    assert set(map(frozenset, proj.edges)) == set(map(frozenset, TRAINS.edges))
    # projection: the changing station's neighbours come from three lines
    v = a["T_CHANGE"][0]
    assert len({TRAINS.edges[v, w]["route"] for w in TRAINS[v]}) == 3


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
