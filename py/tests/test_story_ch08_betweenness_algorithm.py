"""The 'Computing betweenness' story: each step plays the passes to its own point (or adds up every
source), and the claims fixed in its text hold for the numbers of that step."""
from itertools import combinations

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-betweenness-algorithm-story")


def through(G, s, v):
    """Shortest paths from s to every other node that pass through v, shared out as the δ of the text."""
    total = 0.0
    for t in G:
        if t in (s, v):
            continue
        paths = list(nx.all_shortest_paths(G, s, t))
        total += sum(1 for p in paths if v in p[1:-1]) / len(paths)
    return total


def test_steps_set_their_state(a):
    st, view = a["st"], a["view"]
    assert len(story_of(a)._children) == 9
    enter(a, "between")
    assert view.mode == "Network"
    enter(a, "count")
    assert view.mode == "One source" and st.src == "n1" and st.phase == "counted" and st.sigma == a["F"]["sigma"]
    enter(a, "farthest")
    assert st.phase == "backward" and st.cur == "n11" and st.delta == a["SF"]["delta"]
    enter(a, "seven")
    assert st.cur == "n7" and st.delta == a["S7"]["delta"]
    enter(a, "done")
    assert st.phase == "done" and st.delta == a["D1"] and a.ev("one_chart()") is not None
    enter(a, "farthest")                                         # scrolling back replays to the earlier point
    assert st.cur == "n11" and st.delta == a["SF"]["delta"]
    enter(a, "other")
    assert st.src == "n12" and st.phase == "done" and st.delta == a["D12"]
    enter(a, "sum", ticks=400)
    acc = a["acc"]
    assert view.mode == "Every source" and acc.i == a["N"] and a.ev("acc_chart()") is not None
    assert all(abs(acc.total[v] / 2 - a["TRUE_BTW"][v]) < 1e-9 for v in a["NAMES"])
    enter(a, "cost")
    assert view.mode == "Cost" and a["cost"].rows == a["ROWS"] and a.ev("cost_chart()") is not None
    enter(a, "yours")
    assert view.mode == "One source" and st.src == "n1" and st.phase == "ready"


def test_claims_match_the_numbers(a):
    G, F = a["G0"], a["F"]
    sig, dist = F["sigma"], F["dist"]
    # between: the 7–8 edge is the only way from 8..12 to the rest
    H = G.copy()
    H.remove_edge("n7", "n8")
    assert sorted(nx.node_connected_component(H, "n8")) == sorted(["n8", "n9", "n10", "n11", "n12"])
    assert a["PAIRS"] == 120
    # count: 4 through 2 or 3; 7 through 5 and 6; 11 and 12 the farthest
    assert sorted(a.ev("brandes('n1')[1]['n4']")) == ["n2", "n3"]
    assert sig["n4"] == 2 and sig["n7"] == sig["n5"] + sig["n6"]
    assert sorted(a["FAR"]) == ["n11", "n12"] and dist["n11"] == dist["n12"] == max(dist.values())
    # farthest: half of 12's paths through 9, half through 10; 12 first, then 11 (red ring)
    assert sig["n9"] == sig["n10"] == sig["n12"] / 2 and a["FAR"] == ["n12", "n11"]
    assert a["SF"]["delta"]["n9"] == a["SF"]["delta"]["n10"] == 1
    # seven: 7 holds the paths to 8..12; half of 1 + δ to each of 5 and 6
    s7 = a["S7"]
    assert s7["delta"]["n7"] == 5 and s7["delta"]["n8"] == 4
    assert a["SHARE7"] == {"n5": 3.0, "n6": 3.0} and s7["sigma"]["n5"] * 2 == s7["sigma"]["n7"]
    # done: δ is the shared count of paths through v; 4 is on every path to 5, 6, 7 and 8..12
    d1 = a["D1"]
    assert all(abs(d1[v] - through(G, "n1", v)) < 1e-9 for v in G if v != "n1")
    assert a["TOP1"] == "n4" and d1["n4"] == 8
    for t in ["n5", "n6", "n7", "n8", "n9", "n10", "n11", "n12"]:
        assert all("n4" in p for p in nx.all_shortest_paths(G, "n1", t))
    assert d1["n2"] == d1["n3"] == 9 / 2 + 2
    # other: 8 on the paths to all 11 nodes beyond the bridge; 7 one fewer; 4 "only" a few
    d12 = a["D12"]
    assert d12["n8"] == 11 and d12["n7"] == 10 and d12["n4"] < d1["n4"] / 2
    # sum: 7 first, 8 second, 11 and 12 last with 1/3 from the three paths between 9 and 10
    rank = a["RANK"]
    assert rank[:2] == ["n7", "n8"] and set(rank[-2:]) == {"n11", "n12"}
    assert len(list(nx.all_shortest_paths(G, "n9", "n10"))) == 3
    btw = a["TRUE_BTW"]
    assert abs(btw["n11"] - 1 / 3) < 1e-9
    on11 = [{s, t} for s, t in combinations(G, 2) if "n11" not in (s, t)
            and any("n11" in p for p in nx.all_shortest_paths(G, s, t))]
    assert on11 == [{"n9", "n10"}]                                 # "and on nothing else"
    # cost: slopes about 2 and 3; "the gap widens in proportion to n"
    assert 1.9 < a["SLOPE_B"] < 2.1 and 2.7 < a["SLOPE_C"] < 3.1
    ratios = [c / b for _n, b, c in a["ROWS"]]
    assert all(r1 > r0 for r0, r1 in zip(ratios, ratios[1:]))
