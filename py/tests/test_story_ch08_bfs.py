"""The breadth-first search story: each step plays the search to its own point (or draws the paths it
describes), and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-bfs-story")


def test_steps_set_their_state(a):
    st, cur, Q, NAIVE, N = a["st"], a["cur"], a["Q"], a["NAIVE"], a["N"]
    assert len(story_of(a)._children) == 10
    enter(a, "start")
    assert st.impl == Q and st.src == "v0" and st.dist == {"v0": 0} and st.read == 0
    enter(a, "first")
    assert st.read == 1 and sorted(st.dist) == sorted(["v0"] + a["NBRS"]["v0"])
    enter(a, "queue")
    assert st.read == a["K3"] and st.dist == a["S3"]["dist"]
    enter(a, "second")                                          # scrolling back restarts the search
    assert st.read == a["K2"] and st.dist == a["S2"]["dist"] and a["view"].mode == "Search"
    enter(a, "done")
    assert st.done and len(st.dist) == N and st.ops == a["SD"]["ops"] and a.ev("search_chart()") is not None
    enter(a, "naive")
    assert st.impl == NAIVE and st.done and st.ops == a["SN"]["ops"]
    assert len(st.hist[Q]) > 1 and len(st.hist[NAIVE]) > 1           # the chart shows both
    enter(a, "cost")
    assert st.impl == Q and st.done and NAIVE not in st.hist and a.ev("rt_chart()") is not None
    enter(a, "tree")
    assert a["view"].mode == "Shortest paths" and not a["sp"].all and a["sp"].target == a["TARGET"]
    assert sum(1 for e in a.s.graph.edges if e.overlay) == N - 1     # a tree: one arrow per node but the source
    enter(a, "all")
    assert a["sp"].all and a.node(a["TARGET"]).label == str(a["SIGMA"][a["TARGET"]])
    enter(a, "yours")
    assert a["view"].mode == "Search" and st.read == 0 and not any(e.overlay for e in a.s.graph.edges)


def test_claims_match_the_numbers(a):
    N, M = a["N"], a["M"]
    s2, s3, sd, sn = a["S2"], a["S3"], a["SD"], a["SN"]
    layers = a["LAYERS"]
    # second: the distance-2 nodes found "are exactly the nodes in the queue"
    assert sorted(s2["queue"][s2["read"]:]) == sorted(v for v, d in s2["dist"].items() if d == 2)
    # queue: distance 2 "in front", distance 3 "behind them"; "at most two layers"
    wait = [s3["dist"][v] for v in s3["queue"][s3["read"]:]]
    assert wait == sorted(wait) and set(wait) == {2, 3} and a["W3"][3] > 0
    # done: "most of the network is two or three steps" away; n + 2m operations
    assert layers[2] + layers[3] > N / 2 and sum(layers) == N
    assert sd["ops"] == N + 2 * M
    # naive: "the last finding nothing"; "twice as much"
    assert a["ROUNDS"] == a["FAR"] + 2 and sn["ops"] == N * a["ROUNDS"] + 2 * M
    assert sn["ops"] == 2 * sd["ops"]
    # cost: queue grows "in proportion to n"; ring's naive cost grows like n² and far faster than the small world's
    g = a["RGROW"]
    assert a["RSW1"][0] / a["RSW0"][0] == g
    assert a["RRING1"][1] / a["RRING0"][1] > g * g / 2 > a["RSW1"][1] / a["RSW0"][1] > g
    # tree: the target is "one of the farthest nodes"; the path has its distance in steps
    t = a["TARGET"]
    assert a["DIST"][t] == a["FAR"] and len(a["ONE"]) == a["FAR"] + 1
    # all: "That path is not the only one"
    assert a["SIGMA"][t] > 1 and a["MULTI"] > 1
