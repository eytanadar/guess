"""The 'Percolation, computed fast' story: each step sets the mode, order and point in the run it
describes, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch15-percolation-algorithms-story")


def visible(a):
    return sum(1 for v in a.s.graph.nodes if v.visible), sum(1 for e in a.s.graph.edges if e.visible)


def test_steps_set_their_state(a):
    NN, M = a["NN"], a["M"]
    SITE, BONDS, RAND, HUBS = a["SITE"], a["BONDS"], a["RANDOM_ORDER"], a["HUBS_LAST"]
    assert len(story_of(a)._children) == 10
    steps = (("nothing", 0, SITE, RAND), ("first", a["FIRST"], SITE, RAND), ("roots", a["ROOTS"], SITE, RAND),
             ("jump", a["JK"], SITE, RAND), ("find", a["HK"], SITE, RAND), ("whole", NN, SITE, RAND),
             ("bonds", a["LOOP"], BONDS, RAND), ("reversed", NN // 2, SITE, HUBS), ("bigger", NN, SITE, RAND),
             ("roots", a["ROOTS"], SITE, RAND), ("yours", 0, SITE, RAND))   # roots again: scrolling back
    for title, k, mode, order in steps:
        enter(a, title)
        run = a["run"]
        assert (run["k"], run["mode"], run["order"], run["oseed"]) == (k, mode, order, 1), title
        assert a["mode_dd"].value == mode and a["order_dd"].value == order
        nodes, edges = visible(a)
        if mode == SITE:
            assert nodes == k, title                          # exactly the first k nodes are back
            ev = a["EV"] if order == RAND else a["HUBS"]
            assert run["events"] == ev
        else:
            assert nodes == NN and edges == k
            assert run["events"] == a["BOND"]
    enter(a, "roots")                                         # the newcomer and its root are marked
    R = a["R_EV"]
    assert a.node(a.ev(f"nm({R['item']})")).label == "new" and a.node(a.ev(f"nm({R['root']})")).label == "root"
    enter(a, "jump")
    assert a.ev("step_chart()") is not None
    enter(a, "bigger")
    assert a.ev("big_chart()") is not None and len(a["big"]["rows"]) == 4


def test_claims_match_the_numbers(a):
    ev = a.ev
    NN, M, EV = a["NN"], a["M"], a["EV"]
    # nothing: "a mean degree of 3"
    assert round(2 * M / NN) == 3 == a["MEAN_DEG"]
    # first: the first ones came back with "no neighbour present"; the FIRSTth has "a neighbour", one, and they make 2
    F = a["FIRST"]
    assert all(not e["links"] for e in EV[:F - 1]) and len(EV[F - 1]["links"]) == 1 and EV[F - 1]["size"] == 2
    # roots: "next to ... nodes in two different clusters", three pieces become one, the largest (in red); not its own root
    R = ev("pieces(ROOTS)")
    RE = a["R_EV"]
    assert len(R) == 3 and sum(R) == RE["size"] == RE["biggest"] and RE["root"] != RE["item"]
    # jump: the biggest jump; "a little later" than φ_c = 1/3
    JK = a["JK"]
    assert sum(ev("pieces(JK)")) == ev("largest(EV, JK)") and 1 / 3 < JK / NN < 0.5
    # find: walks "stay short"; FEW_HOPS of the steps need "one pointer step or none"; recomputing "about N times as many"
    assert a["MAXH"] <= 10 and a["FEW_HOPS"] > NN / 2 and a["TOTAL_HOPS"] < 2 * NN
    assert a["REDO"] / a["ONE_PASS"] > 10
    # whole: everything outside the largest cluster "has no edges at all"
    assert NN - ev("largest(EV, NN)") == a["ALONE"]
    # bonds: up to LOOP - 1 every edge merged; the LOOPth "nothing changes"; merges turn NN clusters into the final count
    B = a["BOND"]
    assert all(e["merged"] for e in B[:a["LOOP"] - 1]) and not B[a["LOOP"] - 1]["merged"]
    assert len({tuple(e["links"][0]) for e in B}) == M and NN - (M - a["LOOPS"]) == 1 + a["ALONE"]
    # reversed: with hubs last, the largest cluster at half is much smaller than in the random order
    assert ev("largest(HUBS, HALF)") * 3 < ev("largest(EV, HALF)")
    # bigger: below the threshold the largest cluster "shrinks as the network grows"; above it "settles on the theory"
    sizes = a["SIZES"]
    below = [ev(f"big_at({n}, 0.25)") for n in sizes]
    assert all(x > y for x, y in zip(below, below[1:]))
    assert abs(ev(f"big_at({sizes[-1]}, 0.5)") - a["TH"][0.5]) < 0.02
