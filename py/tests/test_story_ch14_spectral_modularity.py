"""The 'Spectral modularity' story: each step shows the network and division it describes, and the claims
fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-spectral-modularity-story")


def groups_on_screen(a):
    """The nodes' groups as drawn (v.grp), as a set of frozensets of names."""
    by = {}
    for v in a.ev("list(g.nodes)"):
        by.setdefault(v.grp, set()).add(v.name)
    return {frozenset(s) for s in by.values()}


def parts_as_names(a, parts):
    names = a["st"]["names"]
    return {frozenset(names[i] for i in p) for p in parts}


def test_steps_set_their_state(a):
    K, P, D = a["K"], a["P"], a["D"]
    assert len(story_of(a)._children) == 10
    enter(a, "club")
    assert a["st"]["net"] == a["KARATE"] and a["cur"]["view"] == "undivided"
    enter(a, "relax")
    assert a["mode"].tab == "Leading eigenvector" and a["st"]["shown"] == "vector" and a.ev("vector_chart()") is not None
    enter(a, "signs")
    assert a["st"]["shown"] == "split" and groups_on_screen(a) == {frozenset(n for n, s in K["side"].items() if s == r) for r in (0, 1)}
    enter(a, "unsure")
    assert a["st"]["shown"] == "vector" and a.ev("g.getNodeByName(ODD).strokecolor") == "220,40,40"
    assert all(a.ev(f"g.getNodeByName({nm!r}).strokecolor") == "250,200,40" for nm in a["NEAR"] if nm != a["ODD"])
    enter(a, "three")
    assert a["st"]["net"] == a["PLANTED"] and a["netpick"].value == a["PLANTED"] and a["st"]["shown"] == "split"
    enter(a, "again")
    assert a["mode"].tab == "More groups" and parts_as_names(a, a["st"]["parts"]) == parts_as_names(a, P["parts"])
    assert groups_on_screen(a) == parts_as_names(a, P["parts"]) and a.ev("splits_chart()") is not None
    enter(a, "final")
    assert a["st"]["net"] == a["KARATE"] and groups_on_screen(a) == parts_as_names(a, K["parts"])
    enter(a, "dolphins")
    assert a["st"]["net"] == a["DOLPHINS"] and groups_on_screen(a) == parts_as_names(a, D["parts"])
    enter(a, "harder", ticks=400)
    assert a["st"]["net"] == a["PLANTED"] and a["st"]["sim"] == a["SIM"] and a.ev("sim_chart()") is not None
    enter(a, "unsure")                                      # scrolling back reloads the karate club and rings by name
    assert a["st"]["net"] == a["KARATE"] and a.ev("g.getNodeByName(ODD).strokecolor") == "220,40,40"
    enter(a, "yours")
    assert a["st"]["net"] == a["KARATE"] and a["mode"].tab == "Leading eigenvector"


def test_claims_match_the_numbers(a):
    K, P, D, ev = a["K"], a["P"], a["D"], a.ev
    # club: "2³³ ... more than eight billion"
    assert (K["n"], K["m"]) == (34, 78) and 2 ** 33 > 8e9
    # signs: higher than the club's own split, nearly all members on their real side
    assert K["q1"] > K["qtrue"] and K["agree1"] == K["n"] - 1 and K["cut1"] < K["cuttrue"]
    # unsure: the one member on the wrong side is among the five least sure, with most friends on the side chosen
    assert len(a["WRONG"]) == 1 and a["ODD"] in a["NEAR"]
    assert a["ODD_K"] - a["ODD_OTHER"] > a["ODD_OTHER"]
    # three: "three planted groups of 15, with most edges inside"; one group alone, the other two together;
    # "no two-way split can match": the ceiling is below the planted Q
    sizes = sorted([P["pos"], P["n"] - P["pos"]])
    assert P["n"] == 45 and sizes == [15, 30] and P["agree1"] == 30
    assert P["ceil"] < P["qtrue"] and P["q1"] <= P["ceil"]
    enter(a, "three")
    truth = a["st"]["truth"]
    inside = sum(1 for e in a.ev("list(g.edges)") if truth[e.node1.name] == truth[e.node2.name])
    assert inside > 0.75 * P["m"]
    # again: 15 / 30, then 15 / 15, the planted groups exactly
    assert sorted(len(p) for p in P["parts"]) == [15, 15, 15] and abs(P["q"] - P["qtrue"]) < 1e-9
    # final: 4 groups; "the second being almost nothing"; Louvain higher
    gains = a["K_GAINS"]
    assert len(K["parts"]) == len(gains) + 1 and gains[1] < 0.005 < gains[2]
    assert K["lou"][1] > K["q"]
    # dolphins: "again Louvain is a little higher"; one eigenvector per group tried
    assert 0 < D["lou"][1] - D["q"] < 0.05 and len(D["frames"]) == 2 * len(D["parts"]) - 1
    # harder: Louvain perfect for longer; equal from 3 down; "about half" by 2; small at 0
    LF, SF, TG, HS, (s0, l0) = a["LOU_FIRST"], a["SP_FIRST"], a["TOGETHER"], a["HALF_SP"], a["AT0"]
    assert SF > LF and (SF, LF, TG, HS) == (7, 5, 3, 2)
    at = {d: (s, l) for d, s, l in a["SIM"]}
    assert all(0.4 < x < 0.6 for x in at[HS]) and max(s0, l0) < 0.3
