"""The 'searching a peer-to-peer network' story: each step builds its network and runs its own search from
the same peer, and the claims fixed in its text hold for the numbers of that step."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch03-p2p-search-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    s = lambda: a["search"]
    enter(a, "peers")
    assert a["mode"] == "flat" and s().trace == [] and a["results"] == []
    enter(a, "ask")
    assert s().hop == 1 and s().messages == a["MSG1"] and s().found is None
    assert a.node(a["ORIGIN"]).color == a["CYAN"]
    enter(a, "spread")
    assert s().hop == a["HOPS"] and s().messages == a["MSGF"] and s().found == a["FOUND_F"]
    enter(a, "flood")
    assert s().messages == a["MSGA"] and len(s().reached) == a["REACHA"]
    enter(a, "odds")
    assert a["mode"] == "flat" and s().trace == []
    enter(a, "two")
    assert a["mode"] == "two" and s().messages == a["MSGT"] and s().found == a["FOUND_T"]
    assert a.node(a["ORIGIN"]).color == a["CYAN"]
    a.call("search_chart()")
    enter(a, "compare")
    assert a["mode"] == "two" and s().trace == []
    a.call("found_chart(); cost_chart()")
    enter(a, "ask")                                                # scrolling back rebuilds the flat network
    assert a["mode"] == "flat" and s().hop == 1
    enter(a, "yours")
    assert s().trace == [] and a["results"] == []
    a.click(a["ORIGIN"])
    a.tick(50)
    assert a.node(a["ORIGIN"]).color == a["CYAN"] and len(a["results"]) == 1


def test_leaving_mid_search(a):
    enter(a, "flood", ticks=1)                                     # messages still travelling
    enter(a, "two", ticks=0)
    enter(a, "peers")
    assert a["mode"] == "flat" and a["search"].trace == []


def test_claims_match_the_numbers(a):
    ev = a.ev
    N, E = a["N"], a["E"]
    # peers: "a few hubs have many"
    assert a["hub_word"] == "hubs" and a["TWO_LINKS"] > N / 3
    # ask: none of the neighbours has it; the file is three hops away
    assert a["HOPS"] == 3 and a["MSG1"] == ev("DEGS[ORIGIN]")
    # spread: found at the last hop; some peers reached before it are well connected
    assert a["FOUND_F"][1] == a["HOPS"]
    a.call("searched('flat', ORIGIN, HOPS)")
    early = [v for v, h in a["search"].reached.items() if h < a["HOPS"]]
    assert max(ev("DEGS")[v] for v in early) >= 3 * 2 * E / N
    # flood: everyone reached, more messages than links, the tree links once and the rest both ways
    assert a["REACHA"] == N and a["MSGA"] == a["EVERY"] > E
    # odds: more hops find more, and cost more
    fl = a["FL"]
    assert fl[1][0] < fl[2][0] < fl[3][0] < 100 and all(fl[t][1] <= fl[t + 1][1] for t in range(1, 6))
    # two: fewer messages than the flat search with the same hop limit; its own supernode doesn't know
    assert a["MSGT"] < a["MSGF"] / 2 and a["FOUND_T"] and a["FOUND_T"][0] != a["MY_SUPER"]
    # compare: both find it every time at ALL_T; the two-tier network sends far fewer
    su, t = a["SU"], a["ALL_T"]
    assert su[t][0] == fl[t][0] == 100 and fl[t][1] / su[t][1] > 4
    assert su[6][1] < fl[6][1] / 5


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
