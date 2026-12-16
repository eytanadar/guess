"""The citations story: each step shows its own network (the citations, or the cocitation or coupling
network built from them) and highlights, and the claims fixed in its text hold for the papers."""
import re

import networkx as nx
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch03-citations-story")


def graph(a):
    return a.ev("(len(g.nodes), len(g.edges))")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    whole = (a["NP"], a["NE"])
    enter(a, "papers")
    assert graph(a) == whole and a["pick"] is None
    enter(a, "loops")
    assert a.ev("sum(1 for e in g.edges if e.color == '230,40,40')") > 0
    enter(a, "uneven")
    assert a.ev("NODE[TOP_PAPER].labelvisible") and a.ev("NODE[TOP_PAPER].strokecolor") == a["AMBER"]
    enter(a, "cocited")
    assert a["pick"].name == a["PAPER"]
    assert a.ev("sum(1 for n in g.nodes if n.color == '240,140,30')") == len(a["CO"])
    enter(a, "coupled")
    both = len(a["BOTH"])
    assert a.ev("sum(1 for n in g.nodes if n.color == '200,60,140')") == both
    assert a.ev("sum(1 for n in g.nodes if n.color == '150,100,240')") == len(a["CP"]) - both
    for kind, rec in (("cocitation", "COC"), ("coupling", "COU"), ("cocitation", "COC")):
        enter(a, kind)
        assert graph(a) == (len(a[rec][0]), a[rec][1]), kind
        assert {n.name for n in a.s.graph.nodes} == a[rec][0]
    enter(a, "mainpath")
    assert graph(a) == whole
    assert a.ev("sum(1 for n in g.nodes if n.color == AMBER)") == len(a["MP"])
    enter(a, "coupling")
    enter(a, "cocited")                                  # back from another graph: nodes looked up again
    assert graph(a) == whole and a.ev("NODE[PAPER].color") == "250,60,60"
    enter(a, "yours")
    assert graph(a) == whole and a["pick"] is None


def test_claims_match_the_numbers(a):
    G, NODE = a["G"], a["NODE"]
    # papers: very nearly acyclic
    assert not nx.is_directed_acyclic_graph(G) and a["FORWARD"] / a["NE"] < 0.05
    # loops: forward citations mostly reach only a year ahead
    assert a["GAP1"] > a["FORWARD"] / 2
    # uneven: "most papers are rarely cited"; half the papers below the median
    assert a["RARE"] / a["NP"] > 0.5 and a["NEVER"] < a["RARE"]
    cites = a["CITES"]
    assert sum(1 for c in cites if c < a["MEDIAN"]) <= len(cites) / 2 <= sum(1 for c in cites if c <= a["MEDIAN"])
    # cocited / coupled: the counts and the top partners
    co, cp = a["CO"], a["CP"]
    assert a["CO1"][1] == max(co.values()) and a["CP1"][1] == max(cp.values())
    assert a["CO1"][1] >= 2 and a["CP1"][1] >= 2
    # cocitation: leans towards older papers; coupling younger, and older papers cite fewer
    assert a.ev("share_in(OLD, COC[0])") > a.ev("share_in(NEW, COC[0])")
    assert a.ev("mean_year(COU[0])") > a.ev("mean_year(COC[0])")
    old, new = a["OLD"], a["NEW"]
    assert sum(G.out_degree(v) for v in new) / len(new) > sum(G.out_degree(v) for v in old) / len(old)
    # mainpath: from recent to old, passing the most cited paper
    mp = a["MP"]
    assert a["MP_YEARS"][0] == max(a["MP_YEARS"]) and a["MP_YEARS"][-1] == min(a["MP_YEARS"])
    assert a["TOP_PAPER"] in mp


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
