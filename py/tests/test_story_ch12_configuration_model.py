"""The configuration model story: each step pairs the stubs it describes (or opens the tab it describes),
and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-configuration-model-story")


def test_steps_set_their_state(a):
    M = a["M"]
    assert len(story_of(a)._children) == 9
    enter(a, "stubs")
    assert a["mode"] == "Pair the stubs" and a["st"]["step"] == 0 and a["st"]["seed"] == a["SEED"]
    enter(a, "first")
    assert a["st"]["step"] == a["FIRST"] and a.ev("counts(FIRST)") == (a["LOOPS10"], a["PAR10"])
    enter(a, "all")
    assert a["st"]["step"] == M and a["st"]["chart"] == "progress"
    enter(a, "first")                                                    # scrolling back unpairs
    assert a["st"]["step"] == a["FIRST"]
    enter(a, "average")
    assert a["st"]["step"] == M and a["st"]["chart"] == "sim" and a["st"]["sim"]["loops"] == a["SIM"]["loops"]
    enter(a, "simple")
    assert a["st"]["simple"]["removed"] == a["GONE"]
    assert sorted(a["st"]["nodes"].index(n) for n in a["st"]["simple"]["short"]) == a["SHORT"]
    enter(a, "chance")
    assert a["mode"] == "Edge probability" and a["prob"]["pick"] == 0 and a["prob"]["runs"] == 2000
    assert abs(a.ev("measured(0, 1)") - a["M01"]) < 1e-12 and a.ev("prob_chart()") is not None
    enter(a, "expected")
    assert a["mode"] == "Expected degree" and a["cl"]["draw"] == 1
    assert sorted(tuple(sorted((a["st"]["nodes"].index(e.node1), a["st"]["nodes"].index(e.node2))))
                  for e in a.s.graph.edges if e.visible) == sorted(a["CL"])   # the draw the text quotes
    enter(a, "bigger")
    assert a["mode"] == "Bigger networks" and a["grow"]["rows"] == a["ROWS"]
    enter(a, "all")                                                      # back from the other tabs: the matching again
    assert a["mode"] == "Pair the stubs" and a["st"]["step"] == M
    assert all(e.visible for e in a.s.graph.edges) and len(a.s.graph.edges) == M
    a.call("new_shuffle()")                                              # Your turn's controls, then scroll back
    enter(a, "first")
    assert a["st"]["seed"] == a["SEED"] and a["st"]["step"] == a["FIRST"]
    enter(a, "yours")
    assert a["st"]["step"] == 0


def test_claims_match_the_numbers(a):
    KS, M = a["KS"], a["M"]
    # stubs: one node has KS[0], "a few" between KS[4] and KS[1]
    assert KS[0] > KS[1] >= KS[4] and sum(1 for k in KS if KS[4] <= k <= KS[1]) <= 5
    # first: a self-loop at the hub, and a repeat, both within the first ten pairs
    assert a["LOOP_T"] <= a["FIRST"] and a["REP_T"] <= a["FIRST"] and a["LOOP_K"] == KS[0]
    assert a["LOOPS10"] >= 1 and a["PAR10"] >= 1
    # all: "about one fewer of each than average"
    assert abs(a["E_LOOPS"] - a["LOOPS"] - 1) < 0.25 and abs(a["E_PAR"] - a["PAR"] - 1) < 0.25
    # average: simulation matches the formulas; problems are "the usual thing"; the hub accounts for "about half"
    assert abs(a["SIM"]["loops"] - a["E_LOOPS"]) < 0.15 and abs(a["SIM"]["repeats"] - a["E_PAR"]) < 0.15
    assert a["NO_LOOP"] < 0.2 and a["NO_REP"] < 0.2
    assert 0.4 < a["P00"] / a["E_LOOPS"] < 0.6
    # simple: the nodes touched have fewer links than asked
    assert a["GONE"] >= 1 and all(a["GOT"][i] < KS[i] for i in a["SHORT"])
    # chance: hub-with-second "more than one"; dots "on the line"
    assert a["P01"] > 1 and a["GAP"] < 0.05 and a["P11"] < 0.02
    # expected: "only" a few exact; the hub's shortfall is "mostly" the self term, "a little" the cap,
    # and only the node with KS[1] links is capped
    assert a["CL_EXACT"] < a["N"] / 3 and a["CL_DEG"][0] < KS[0]
    assert a["SELF"] > 2 * a["CAP"] > 0 and abs(KS[0] - a["SELF"] - a["CAP"] - a["CL_TOP"]) < 0.3
    assert [k for k in KS[1:] if KS[0] * k > sum(KS)] == [KS[1]]
    # bigger: Poisson counts "about the same", share falls "roughly as 1/n"; power law "much more slowly", "jumps about"
    r50, r1600, r3200 = a["ROWS"][0], a["ROWS"][-2], a["ROWS"][-1]
    c50, c3200 = (sum(r["poisson"][2:]) for r in (r50, r3200))
    assert 0.5 < c3200 / c50 < 2
    assert 30 < r50["poisson"][0] / r3200["poisson"][0] < 100
    assert r3200["hubs"][0] > 10 * r3200["poisson"][0] and r50["hubs"][0] / r3200["hubs"][0] < 5
    assert r1600["hubs"][0] < r3200["hubs"][0]
