"""The 'Louvain and the resolution limit' story: each step replays Louvain (or builds the ring) to the
state it describes, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-louvain-resolution-story")


def state(a):
    return a.ev("snap()")


def test_steps_set_their_state(a):
    SNAP = a["SNAP"]
    assert len(story_of(a)._children) == 10
    for title, at in (("start", 0), ("first", a["PASS1"]), ("level", a["LEVEL0"]), ("done", a["DONE"])):
        enter(a, title)
        assert a["mode"].tab == "Louvain" and a.ev("graphNames()[0]") == "louvain"
        assert a["cur"]["calls"] == at and state(a) == SNAP[at], title
    enter(a, "merged")
    assert a.ev("graphNames()[0]") == "collapsed" and a["lv"]["level"] == 1
    assert len(a.ev("g.nodes")) == SNAP[a["MERGE"]]["hn"]
    enter(a, "first")                                     # scrolling back replays to the earlier state
    assert a.ev("graphNames()[0]") == "louvain" and state(a) == SNAP[a["PASS1"]]
    for title, nc, res in (("ring", 24, 1), ("why", 16, 1), ("resolution", 24, 1.5), ("curve", 24, 1)):
        enter(a, title, ticks=400)
        assert a["mode"].tab == "Resolution limit" and a.ev("graphNames()[0]") == "ring"
        assert (a["ncl"].value, a["ksl"].value, a["rsl"].value) == (nc, 5, res), title
        assert len(a["ring"]["found"]) == a.ev(f"ring_stats({nc}, {res})[0]")
    assert a["ring"]["rows"] == a["ROWS"]                 # the curve step ran the simulation
    enter(a, "yours")
    assert a["ncl"].value == 24 and a["rsl"].value == 1


def test_claims_match_the_numbers(a):
    S, N = a["SNAP"], a["N"]
    # start: four planted groups; everyone alone scores below zero
    assert len(a["SIZES"]) == 4 and S[0]["comms"] == N and S[0]["q"] < 0
    # level: "more than the four planted groups"; Q "levelling off" below the planted value
    assert S[a["LEVEL0"]]["comms"] > 4 and S[a["LEVEL0"]]["q"] < a["PLANTED_Q"]
    assert S[a["PASS1"]]["q"] < S[a["LEVEL0"]]["q"] and a["PASSES0"] > 1
    # done: "Four communities", "the four planted groups, with one exception", "a little higher"
    assert S[a["LEVEL1"]]["comms"] == 4 and S[a["DONE"]]["comms"] == 4
    misplaced = [v for m in a["FINAL"].values() for v in m
                 if [a["G0"].nodes[u]["group"] for u in m].count(a["G0"].nodes[v]["group"]) == 1]
    assert misplaced == [a["STRAY"]]
    assert a["STRAY_K"] == 1 and a["G0"].nodes[next(iter(a["G0"][a["STRAY"]]))]["group"] == a["TO"]  # "its one link"
    assert 0 < S[a["DONE"]]["q"] - a["PLANTED_Q"] < 0.02
    # ring: pairs score higher; Louvain merges, never more than two cliques in one
    big, small, raised = a["BIG"], a["SMALL"], a["RAISED"]
    assert big[4] > big[3] and big[0] < 24 and big[1] > 0 and big[2] == 2
    assert big[0] + big[1] == 24                          # 10 pairs and 4 singles, say
    # why: 24 > the limit > 16, and below it Louvain finds every clique
    assert 16 < a["LIMIT"] < 24 and small[3] > small[4] and small[:3] == (16, 0, 1)
    # curve: one clique per community up to the limit, more above; "now and then three cliques"
    rows = a["ROWS"]
    assert all(r == 1 for n, r in rows if n <= a["LIMIT"]) and min(a["ABOVE"]) > 1.4
    assert max(a["ABOVE"]) > 2 and min(a["ABOVE"]) < 2          # some triples, some singles
    # resolution: back to one community per clique at γ = 1.5
    assert raised[:3] == (24, 0, 1) and 24 < 1.5 * a["LIMIT"]
