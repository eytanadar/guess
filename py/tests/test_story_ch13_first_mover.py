"""The first-mover story: each step shows the network (and the followed node) it describes, and the
claims fixed in its text hold for the numbers of that step."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-first-mover-story")


def shown(a):
    return sum(1 for v in a.s.graph.nodes if v.visible)


def test_steps_set_their_state(a):
    N, END, st = a["N"], a["END"], a["st"]
    assert len(story_of(a)._children) == 9
    enter(a, "grown")
    assert a["mode"] == "Oldest win" and st.k == END and shown(a) == N
    enter(a, "thirty")
    assert st.k == a["K30"] and shown(a) == 30
    for title, node in (("first", 0), ("luck", a["LUCKY"]), ("late", a["LATE"])):
        enter(a, title)
        assert a["mode"] == "Follow a node" and st.follow == node and st.k == END
        yellow = a.ev(f"g.getNodeByName('p{node}')")                # looked up by name, on the live graph
        assert yellow.color == "255,225,60" and yellow.visible
        assert a.ev("follow_chart()") is not None
    enter(a, "odds")
    assert a["mode"] == "Oldest win" and st.k == END and a.ev("oldest_chart()") is not None
    enter(a, "average")
    assert st.sim is a["SIM"] and a.ev("sim_chart()") is not None
    enter(a, "grown")
    enter(a, "thirty", ticks=1)                                         # leave while its glide is still running
    enter(a, "real")
    assert a.ev("graphNames()[0]") == "papers" and a.ev("papers_chart()") is not None
    enter(a, "thirty")                                                  # back from the papers, back in time
    assert a.ev("graphNames()[0]") == "model" and st.k == a["K30"] and shown(a) == 30 and st.sim is None
    enter(a, "yours")
    assert a["mode"] == "Follow a node" and st.follow == 120 and st.k == END


def test_claims_match_the_numbers(a):
    N, M, DEG = a["N"], a["M"], a["DEG"]
    # grown: the five hubs are all early; the first tenth has several times the last half's degree
    assert max(a["TOP"]) < 10 and a["EARLY10"] > 4 * a["LATE_HALF"]
    # thirty: "the same five nodes", "in nearly the same order" (the leader is the same)
    assert set(a["TOP30"]) == set(a["TOP"]) and a["TOP30"][0] == a["TOP"][0]
    # first: "each time the network grew fourfold, its degree roughly doubled"; close to the formula
    f = [d for _t, d in a["FIRST"]]
    assert all(1.5 <= f[i + 1] / f[i] <= 2.5 for i in range(2))
    assert abs(DEG[0] - a["EXPECT0"]) <= 0.15 * a["EXPECT0"]
    # luck: same arrival, far more links; ahead already at 30 nodes; the ratio roughly kept
    L = a["LUCKY"]
    assert a.ev(f"arrival_of({L})") == a.ev("arrival_of(0)") and DEG[L] > 2 * a["EXPECT0"]
    r30, rend = a["D30"][L] / a["D30"][0], DEG[L] / DEG[0]
    assert r30 > 1.5 and abs(rend - r30) / r30 < 0.3
    # late: "rarely chosen"; most of the second half never chosen
    assert a["LATE_K"] <= M + 1 and a["NEVER"] > (N - N // 2) / 2
    # odds: "only" a small share overturned; ties "mostly late pairs that both still have m"
    assert a["BEATS"] < 0.15
    ties = [(i, j) for i in range(N) for j in range(i + 1, N) if DEG[i] == DEG[j]]
    assert sum(1 for i, j in ties if DEG[i] == M) > len(ties) / 2
    assert a["IN_CLIQUE"] > 50 and a["LATEST_TOP"] < 20
    # average: "within" a few per cent from about the 13th node on; the first few do better
    assert a["LATER_OFF"] < 0.07 and a["EARLY_OVER"] > 1.3
    assert all(r > 1 for t, r in a["RATIO"] if t < 10)
    # real: the early papers are cited far more; the most cited is old
    assert a["P_OLD"] > 5 * a["P_NEW"] and a["P_RHO"] < -0.3 and a["P_TOP_YEAR"] < 1995
    assert math.isclose(a["LATE_EXPECT"], M * math.sqrt(N / 201))
