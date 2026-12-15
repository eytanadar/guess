"""The excess-degree story: each step shows the state it describes, and the claims fixed in its text
hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-excess-degree-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "nodes")
    assert a["mode"] == "Follow an edge" and a["walk"]["total"] == 0 and a["net"]["choice"] == a["LESMIS"]
    enter(a, "edge")
    assert a["walk"]["total"] == a["FEW"]
    assert [a["net"]["names"][e] for e, c in a["walk"]["counts"].items() for _ in range(c)].count(a["TOP"]) >= 1
    enter(a, "many")
    assert a["walk"]["total"] == a["MANY"] and a["walk"]["counts"][a.ev("by(TOP).name")] == a["TOP_HITS"]
    assert a.ev("walk_chart()") is not None
    enter(a, "edge")                                                     # scrolling back starts over
    assert a["walk"]["total"] == a["FEW"]
    enter(a, "paradox")
    assert a["mode"] == "Friendship paradox" and a["picked"] == a["LEAF"].name and a.ev("paradox_chart()") is not None
    assert a.ev("by(LEAF_NAME).strokewidth") == 4                       # the live node is ringed, not a stale one
    enter(a, "everywhere")
    assert a["compare"]["rows"] == a["ROWS"]                             # the comparison ran, as quoted
    enter(a, "second")
    assert a["mode"] == "Second neighbours" and a["picked"] == a["EGO_V"].name and not a["net"]["random"]
    assert a.ev("by(EGO).color") == "255,215,40"                         # the live node is highlighted
    assert a.ev("sum(1 for v in g.nodes if v.color == '110,200,110')") == a["EGO_2"]
    enter(a, "rewired")
    assert a["net"]["random"] and a.ev("nx.transitivity(nx.Graph(net['G']))") == a["R_C"]
    assert a.ev("len(g.edges)") == a["R_DRAWN"] == a["R_LOOPS"] + a["R_ALL"]     # the text's "links drawn"
    assert a["R_LOOPS"] > 0 and a["R_ALL"] > a["R_M"]
    enter(a, "bigger")
    assert not a["net"]["random"] and a["sim"]["rows"] == a["SIM"] and a.ev("sim_chart()") is not None
    enter(a, "yours")
    assert a["mode"] == "Follow an edge" and a["walk"]["total"] == 0


def test_yours_then_back(a):
    enter(a, "yours")
    a.set("dropdown", "Network", "Karate club (friendships)")
    assert a["net"]["choice"].startswith("Karate")
    enter(a, "paradox")                                                  # the story's network comes back
    assert a["net"]["choice"] == a["LESMIS"] and a["picked"] == a["LEAF"].name


def test_claims_match_the_numbers(a):
    ev, mean, N = a.ev, a["MEAN"], a["N"]
    # nodes: "half of them have MEDIAN or fewer"; "a few have many more"
    assert sum(1 for k in a["net"]["k"].values() if k <= a["MEDIAN"]) >= N / 2 and a["TOP_K"] > 4 * mean
    # edge: the top hub "turned up among them"; mean well above ⟨k⟩
    assert a["TOP"] in a["FIRST"] and sum(a["FIRST_K"]) / a["FEW"] > 1.5 * mean
    # many: hub reached "about" k/2m of the time; ⟨k²⟩/⟨k⟩ "almost twice ⟨k⟩"; reached mean matches it
    expect = a["TOP_K"] / (2 * a["M"]) * a["MANY"]
    assert abs(a["TOP_HITS"] - expect) < 0.15 * expect
    assert 1.7 < a["FRIEND"] / mean < 2 and abs(a["REACHED"] - a["FRIEND"]) < 0.05 * a["FRIEND"]
    # paradox: the leaf's one friend is the top hub; blue are exceptions; the hub's friends have fewer; "most dots above"
    assert ev("[net['names'][u] for u in net['G'][LEAF.name]]") == [a["TOP"]]
    assert a["BLUE"] < 0.2 * N and a["BLUE_MIN"] > mean and a["TOP_NBR"] < a["TOP_K"] and a["RED"] > 0.5
    # everywhere: the airports have both the highest share and the highest ratio; most grid stations have 2 or 3
    rows = a["ROWS"]
    air, grid = rows["US airports (routes)"], rows["Power grid region (400 stations)"]
    assert air[3] == max(r[3] for r in rows.values()) and air[2] / air[1] == max(r[2] / r[1] for r in rows.values())
    assert ev("sum(1 for k in GK if k in (2, 3)) / len(GK)") > 0.5 and grid[2] / grid[1] < 1.6
    # second: Les Mis "well short"; triangles present; the power grid is "close"
    assert a["C2"] < 0.5 * a["PRED"] and a["EGO_TRI"] > 1
    assert abs(a["G_C2"] - (a["G_K2"] - a["G_MEAN"])) < 0.2 * (a["G_K2"] - a["G_MEAN"])
    # rewired: C falls; the formula is "not small"; the hub joined to "almost half"
    assert a["R_C"] < 0.5 * a["REAL_C"] and a["FORMULA_C"] > 0.1 and 0.4 < a["TOP_K"] / (N - 1) < 0.5
    # bigger: below the formula at the smallest size, close at the largest
    small, big = a["SIM"][0], a["SIM"][-1]
    assert small[1] < small[2] and abs(big[1] - big[2]) < 0.1 * big[2]
