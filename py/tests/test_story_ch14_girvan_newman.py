"""The Girvan-Newman story: each step removes the right number of edges from the right network, and
the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch14-girvan-newman-story")


def state(a):
    return a["gn"]["net"], a["gn"]["step"], len(a["gn"]["comp_at"][a["gn"]["step"]])


def test_steps_set_their_state(a):
    K, P, KARATE, PLANTED = a["K"], a["P"], a["KARATE"], a["PLANTED"]
    enter(a, "busy")
    assert state(a) == (KARATE, 0, 1)
    enter(a, "recompute")
    assert state(a) == (KARATE, K["split"] - 1, 1)                 # "still in one piece"
    enter(a, "split")
    assert state(a) == (KARATE, K["split"], 2)                     # "falls in two"
    enter(a, "apart")
    assert state(a) == (KARATE, K["m"], K["n"])                    # "every member is on their own"
    enter(a, "tree")
    assert state(a) == (KARATE, K["best"], len(K["groups"]))
    enter(a, "planted")
    assert state(a) == (PLANTED, P["best"], 3)
    enter(a, "blur", 400)
    assert a["gn"]["net"] == PLANTED and len(a["gn"]["simrows"]) == 10     # the simulation ran
    enter(a, "split")                                                    # scrolling back reloads the club
    assert state(a) == (KARATE, K["split"], 2)
    enter(a, "yours")
    assert state(a) == (KARATE, 0, 1)


def test_fixed_claims_match_the_numbers(a):
    K, P, gn = a["K"], a["P"], a["gn"]
    assert (K["n"], K["m"]) == (34, 78)
    assert K["top"] == max(a.ev("gn['seq'][0]['btw'].values()"))          # "the busiest edge"
    assert K["top"] > 3 * K["median"]
    # "exactly 15 × 19 ... the last edge left between" the two groups: a bridge carries every crossing pair once
    assert round(K["bridge_then"], 6) == K["small"] * K["big"]
    assert K["bridge_then"] > K["top"] and K["bridge_rank"] > K["m"] / 2   # it was quiet at the start
    hi, off = a.ev("side_counts(K['pieces'][1])")
    assert off == 0                                                      # "All 15 in the smaller piece"
    assert len(K["wrong"]) == 2                                          # "the other two"
    assert K["friends"][2][0] > K["friends"][2][1]                       # member 2: "a plain mistake"
    assert K["friends"][8][1] > K["friends"][8][0]                       # member 8: "arguably the better one"
    # Q: "zero while the network is in one piece", highest at the best step, "ending below zero"
    assert all(q == pytest.approx(0) for q in gn["q_at"][:K["split"]])
    assert K["qbest"] == max(gn["q_at"]) and gn["q_at"][-1] < 0
    # the tree: "only a little" higher Q, yet less like the club's split; "every group lies within a faction"
    assert 0 < K["qbest"] - K["q2"] < 0.05 and K["nmibest"] < K["nmi2"]
    assert sorted(a.ev("[num(x) for x in K['wrong_best']]")) == [2, 8] and K["alone"] == [9]
    # the planted groups: "three groups of 12", "only one node is in the wrong group"
    assert P["n"] == 36 and len(P["groups"]) == 3 and P["wrong"] == 1


def test_every_step_reads_cleanly(a):
    banned = ("—", "crucial", "remarkabl", "fascinat", "incredibl", "truly", "delve", "In summary", "Overall")
    for t in story_of(a)._children:
        for w in t._children:
            if w.kind == "markdown":
                fn = a.s.gui.bound.get(w._id)
                text = a.s.gui.evaluate(fn) if fn else w._state["text"]
                assert not any(b in text for b in banned), (t._state["title"], text)
