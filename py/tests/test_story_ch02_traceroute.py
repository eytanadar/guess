"""The traceroute story: each step sends its route's packets to its own TTL, or builds its map from its own
sources, and the claims fixed in its text hold for the numbers of that step."""
import re

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch02-traceroute-story")


def test_steps_set_their_state(a):
    trace, sources = a["trace"], a["sources"]
    assert len(story_of(a)._children) == 8
    enter(a, "ases")
    assert not trace.path and not sources and a["mode"] == "One route"
    enter(a, "ttl")
    assert trace.ttl == 1 and trace.path == a["PATH"] and a["mode"] == "One route"
    assert a.node(a["SRC"]).color == a["WHITE"] and a.node(a["SRC"]).labelvisible
    enter(a, "route")
    assert trace.ttl == a["HOPS"]
    enter(a, "ttl")                                              # scrolling back starts the trace again
    assert trace.ttl == 1
    enter(a, "one")
    assert not trace.path and list(sources) == a["ONE"][0] and set(a["found"]) == a["ONE"][1]
    assert a["mode"] == "Build a map"
    for title, rec in (("spread", "SPREAD"), ("together", "TOGETHER"), ("many", "MANY"), ("spread", "SPREAD")):
        enter(a, title, ticks=400)
        assert list(sources) == a[rec][0] and set(a["found"]) == a[rec][1], title
    a.click(a["SRC"])                                            # the reader adds a source of their own
    enter(a, "together", ticks=400)
    assert list(sources) == a["TOGETHER"][0]
    enter(a, "yours")
    assert not sources and not trace.path and a["mode"] == "Build a map"
    enter(a, "ases")
    assert not sources and not trace.path


def test_leaving_mid_glide_is_safe(a):
    """A trace or map still building when the reader moves on must stop, not run on into the next step."""
    enter(a, "route", ticks=2)
    assert a["trace"].ttl < a["HOPS"]
    enter(a, "ases", ticks=50)                                   # starts no glide of its own
    assert a["trace"].ttl == 0 and not a["trace"].path
    enter(a, "many", ticks=2)
    assert len(a["sources"]) < 20
    enter(a, "yours", ticks=50)
    assert not a["sources"]
    enter(a, "many", ticks=2)
    enter(a, "route", ticks=400)
    assert not a["sources"] and a["trace"].ttl == a["HOPS"]


def test_claims_match_the_numbers(a):
    G0, DEG, HUB, E = a["G0"], a["DEG"], a["HUB"], a["E"]
    # ases: the hubs are "the top tenth"
    assert abs(a["NHUBS"] / len(G0) - 0.1) < 0.02
    # route: as many hops "as between any two ASes"; "most pairs are much closer"
    assert a["HOPS"] == nx.diameter(G0) and a["MEAN_D"] < a["HOPS"] / 2
    # route: climbs from small ASes at its ends to hubs in the middle and back down
    degs, top = a["DEGS"], a["TOP"]
    assert degs[: top + 1] == sorted(degs[: top + 1]) and degs[top:] == sorted(degs[top:], reverse=True)
    assert degs[0] < HUB and degs[-1] < HUB and a["HUBS_ON"] >= 1
    # one: a tree reaching every AS; hub–hub links "many", and the ones a single source sees least
    one = a["ONE"][1]
    assert len(one) == len(G0) - 1 and nx.is_tree(nx.Graph([tuple(k) for k in one]))
    hubs = [v for v in G0 if DEG[v] >= HUB]
    hh = sum(1 for u, v in G0.edges if u in hubs and v in hubs)
    assert hh / (len(hubs) * (len(hubs) - 1) / 2) > 5 * nx.density(G0)
    k1 = a["K1"]
    assert k1["hh"] < min(k1["hs"], k1["ss"])
    # spread: the fifth source "adds only" a few links
    assert a["FIFTH"] < 0.05 * len(a["SPREAD"][1])
    # together: "matters more for which links are seen than for how many"
    k5, kt = a["K5"], a["KT"]
    total = abs(len(a["TOGETHER"][1]) - len(a["SPREAD"][1])) / E * 100
    assert abs(kt["hh"] - k5["hh"]) > 2 * total and abs(kt["ss"] - k5["ss"]) > total
    assert kt["hh"] > k5["hh"] and kt["ss"] < k5["ss"]
    # many: each source adds less, on average, than those before it
    c10, c20 = a["C10"], a["C20"]
    assert c20 - c10 < c10 - a["ONE"][2][0][1]
    assert c20 < 100


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
