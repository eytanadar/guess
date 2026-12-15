"""The 'Closeness and betweenness' story: each step sets the centre, pair, sources or removal it
describes, a step left mid-glide doesn't run on, and the claims fixed in its text hold."""
import re

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-closeness-betweenness-story")


def test_steps_set_their_state(a):
    N = a["N"]
    assert len(story_of(a)._children) == 10
    enter(a, "closeness")
    assert a["view"].mode == "Closeness" and a["view"].centre == a["HUB"] and len(a.ev("g.nodes")) == N
    enter(a, "edge")
    assert a["view"].centre == a["EDGE_V"]
    enter(a, "split")
    assert (a["pair"].a, a["pair"].b) == a["SPLIT_PAIR"]
    assert a.node("Cosette").color == a.node("Gavroche").color == "255,255,255"   # visible on the dark canvas
    enter(a, "bridge")
    assert (a["pair"].a, a["pair"].b) == a["BRIDGE_PAIR"]
    enter(a, "adding")
    assert a["acc"].i == a["K_SRC"] and a["acc"].total == pytest.approx(a["T_K"])
    enter(a, "total")
    assert a["acc"].i == N
    enter(a, "adding")                                           # scrolling back starts the sums again
    assert a["acc"].i == a["K_SRC"]
    enter(a, "removed")
    assert a["removed"] == [a["BY_BTW"][0]] and len(a.ev("g.nodes")) == N - 1
    enter(a, "harmonic")
    assert a["removed"] == [a["BY_BTW"][0]]
    assert a.node(a["BY_HARM"][0]).size > a.node(a["ALONE"][0]).size
    enter(a, "brokers")                                          # scrolling back puts the character back
    assert not a["removed"] and len(a.ev("g.nodes")) == N
    enter(a, "yours")
    assert a["view"].mode == "Closeness" and a["view"].centre == a["HUB"]


def test_leaving_mid_glide_stops_it():
    """Scrolling on while the sums are still being added stops them: a step that starts no glide of its own
    (brokers) must stop the one still running, or the sizes keep changing under it."""
    a = App("ch07-closeness-betweenness-story")
    enter(a, "total", ticks=2)
    i = a["acc"].i
    assert a["K_SRC"] < i < a["N"]
    enter(a, "brokers", ticks=400)
    assert a["acc"].i == i and a["view"].mode == "Brokers"
    enter(a, "adding", ticks=2)                                  # and into a removal, which changes the graph
    enter(a, "removed", ticks=400)
    assert a["acc"].i < a["K_SRC"] + 1 and a["removed"] == [a["BY_BTW"][0]]


def test_claims_match_the_numbers(a):
    G, N, ev = a["G0"], a["N"], a.ev
    # closeness: "no one is more than three hops from him"; "the highest of any character"
    assert len(a["HUB_RINGS"]) == 3 and nx.eccentricity(G, a["HUB"]) == 3
    assert a["HUB"] == max(G, key=lambda v: a["CLOSE"][v])
    # edge: "whose only link"; "the lowest"; "a factor of" about 2.5, a narrow range
    assert G.degree(a["EDGE_V"]) == 1 and a["EDGE_V"] == min(G, key=lambda v: a["CLOSE"][v])
    assert a["HI"] / a["LO"] < 3
    # split: several paths, each character on exactly one, so they share equally
    assert len(a["SPLIT_PATHS"]) > 1 and set(a["SPLIT_SH"].values()) == {1 / len(a["SPLIT_PATHS"])}
    # bridge: "only one shortest path"; "only link is to" the first character on it; "the whole credit of 1"
    assert len(a["BRIDGE_PATHS"]) == 1 and set(a["BRIDGE_SH"].values()) == {1.0}
    assert list(G[a["BRIDGE_PAIR"][0]]) == [a["BRIDGE_MID"][0]]
    # adding: the first source is the one named, the rest alphabetical
    assert a["ORDER"][1:] == sorted(a["ORDER"][1:])
    # total: halving gives networkx exactly; "very uneven": more than half are zero
    assert a["EXACT"] and a["ZERO"] > N / 2
    # brokers: the top broker has few links but the second-highest betweenness
    assert ev("rank_of(DEG_ORDER, TOP_BROKER)") > 10 and ev("rank_of(BY_BTW, TOP_BROKER)") == 2
    # removed: "falls into" pieces; the top broker's piece meets the rest "only through" the top character
    assert len(a["PIECES"]) > 2 and a["TOP_BROKER"] not in a["PIECES"][0]
    assert all(set(G[v]) <= a["TOP_BROKER_PIECE"] | {a["BY_BTW"][0]} for v in a["TOP_BROKER_PIECE"])
    # harmonic: "on their own score exactly 0"; the leader is not the removed character
    assert all(a["HARM_CUT"][v] == 0 for v in a["ALONE"]) and a["BY_HARM"][0] != a["BY_BTW"][0]


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
