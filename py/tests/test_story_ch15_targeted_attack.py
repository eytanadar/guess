"""The 'Removing the hubs' story: each step removes the nodes it describes, and the claims fixed in its
text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch15-targeted-attack-story")


def test_steps_set_their_state(a):
    N = a["N"]
    assert len(story_of(a)._children) == 10
    enter(a, "intact")
    assert a["mode"].tab == "Attack" and a["st"]["k"] == 0
    assert a.ev("len(pieces(removed_set())[0])") == N                   # "every node is in one piece"
    enter(a, "random")
    assert a["mode"].tab == "Random vs attack" and a["st"]["imm"] == set(a["RANDOM_ORDER"][:45])
    enter(a, "hubs")
    assert a["mode"].tab == "Attack" and a["st"]["k"] == 5 and not a["st"]["imm"]
    assert a.ev("removed_set()") == set(a["st"]["order"][:5])
    enter(a, "collapse")
    assert a["st"]["k"] == 45 and a.ev("len(pieces(removed_set())[0])") == a.ev("hit(45)")
    enter(a, "theory")
    assert a["st"]["k"] == N // 5 and a.ev("attack_chart()") is not None
    enter(a, "three")
    assert a["mode"].tab == "Random vs attack" and not a["st"]["imm"]
    assert len(a["st"]["cmp"]) == 3 and a.ev("compare_chart()") is not None          # the comparison ran
    assert a.ev("half_point(st['cmp'][NETS[2]]['attack'])") == a.ev("half_point(GRID['attack'])")
    enter(a, "friends")
    assert a["mode"].tab == "Acquaintance immunisation" and len(a["st"]["imm"]) == 30
    assert a["st"]["pairs"] == a["PAIRS"][:30]
    enter(a, "strategies")
    assert len(a["st"]["imm"]) == N // 5 and len(a["st"]["strat"]["random"]) == 5   # the simulation ran
    enter(a, "hubs")                                                     # scrolling back puts nodes back
    assert a["mode"].tab == "Attack" and a["st"]["k"] == 5 and not a["st"]["imm"] and not a["st"]["pairs"]
    enter(a, "yours")
    assert a["st"]["k"] == 0 and a["share"].value == 0


def test_claims_match_the_numbers(a):
    N, E, mean = a["N"], a["EDGES"], a["MEAN"]
    ev = a.ev
    # random: "Only ... have been cut off", removed nodes have "about the network's mean"
    assert N - 45 - ev("by_chance(45)") < 10
    assert abs(ev("sum(DEG[i] for i in R45) / 45") - mean) < 0.5
    # hubs: "lost a fifth of its links and hardly noticed"
    assert 0.18 < ev("links_of(st['order'][:5])") / E < 0.23
    assert ev("hit(5)") >= 0.95 * (N - 5)
    # tenth: "the story is different"; "not many spare routes" (fewer than two links per node left)
    assert ev("hit(30)") < 0.8 * (N - 30) < ev("by_chance(30)")
    assert 2 * (E - ev("links_of(st['order'][:30])")) / (N - 30) < 2
    # collapse: "fallen into fragments"; the biggest drop came between the two steps, from a node with "just" a few links
    assert ev("hit(45)") < 0.2 * N < 0.8 * N < ev("by_chance(45)")
    assert 30 < ev("DROP[1]") <= 45 and ev("DEG[st['order'][DROP[1] - 1]]") < 2 * mean
    # theory: the giant "vanishes"; our network follows "only roughly"; random failure "nowhere near"
    assert 0.1 < ev("THRESH") < 0.25 and ev("theory_attack(PK, 0.2)") < 0.005
    assert ev("hit(N // 5)") < 0.1 * N and ev("random_at(0.2)") > 0.6
    assert 0 < ev("AT_K0[0]") <= ev("AT_K0[1]")
    # three: the grid has "no real hubs" and is "the most fragile of the three either way";
    # the Internet sample has "the most links per node" and "needs the most removed"
    cmp = [a["PL"], a["NET"], a["GRID"]]
    grid, net = a["GRID"], a["NET"]
    hp = a["half_point"]
    assert grid["kmax"] < 4 * grid["mean"] + 2 < a["PL"]["kmax"]
    for kind in ("random", "attack"):
        assert hp(grid[kind]) == min(hp(c[kind]) for c in cmp)
        assert hp(net[kind]) == max(hp(c[kind]) for c in cmp)
        assert hp(grid["attack"]) < hp(grid["random"]) / 3
    assert net["mean"] == max(c["mean"] for c in cmp)
    # friends: the people asked are "about the network's" mean; the friends named have far more
    assert abs(a["ASKED"] - mean) < 0.5 and a["NAMED"] > 1.8 * mean and a["AMONG"] > 5
    # strategies: acquaintances do "better than choosing at random and much worse than knowing the map"
    r, q, h = (ev(f"strat_at({k!r}, N // 5)") for k in ("random", "acquaintance", "hubs first"))
    assert r > q + 0.1 and q > 5 * h
