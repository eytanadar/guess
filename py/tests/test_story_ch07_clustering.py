"""The 'Transitivity and clustering' story: each step sets the graph and state it describes, and the
claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-clustering-story")


def c(a):
    return a.ev("global_c(live['G'])")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "network")
    assert a.ev("cl_edges()") == a["cl_orig"] and a["view"].picked is None
    enter(a, "tight")
    assert a["view"].picked == "Enjolras" and a.ev("g.getNodeByName('Enjolras').size") == 34
    enter(a, "hub")
    assert a["view"].picked == a["cl_hub"] == "Valjean"
    enter(a, "degree")
    assert a.ev("degree_chart()") is not None and a.ev("g.getNodeByName('Valjean').labelvisible")
    enter(a, "swaps")
    assert a["cl_cur"]["k"] == a["cl_few"] and a["rw"].swaps == a["cl_few"]
    assert c(a) == pytest.approx(a["cl_at_few"]) and a["rw"].hist == a["cl_trace"][:a["cl_few"] + 1]
    enter(a, "shuffled")                                             # carries on from the few swaps
    assert a["cl_cur"]["k"] == a["cl_full"] and c(a) == pytest.approx(a["cl_at_full"])
    assert len(a.ev("list(g.edges)")) == a["cl_m"] and a.ev("rewire_chart()") is not None
    assert not [e for e in a.ev("list(g.edges)") if e.width > 3]     # flashes cleared once settled
    enter(a, "chance")
    assert a.ev("cl_edges()") == a["cl_orig"] and a["rw"].sims == a["cl_sims"] and a.ev("sim_chart()") is not None
    enter(a, "swaps")                                                # scrolling back: from the real network again
    assert a["cl_cur"]["k"] == a["cl_few"] and c(a) == pytest.approx(a["cl_at_few"])
    enter(a, "yours")
    assert a.ev("cl_edges()") == a["cl_orig"] and a["rw"].swaps == 0
    a.press("Rewire, keeping degrees")                               # the reader's own shuffle…
    a.tick(20)
    assert a.ev("cl_edges()") != a["cl_orig"]
    enter(a, "network")                                              # …is undone, and stopped, by the next step
    assert a.ev("cl_edges()") == a["cl_orig"] and not a.s.gui.timers
    assert a["rewire_btn"].text == "Rewire, keeping degrees"


def test_leaving_a_replay_part_way(a):
    """Rule 10: leave the shuffle part-way for a step on the real network; nothing of it carries on there."""
    enter(a, "network")
    a.s.dispatch(story_of(a)._id, "change", "shuffled")
    a.tick(2)
    assert 0 < a["cl_cur"]["k"] < a["cl_full"]
    a.s.dispatch(story_of(a)._id, "change", "tight")
    a.tick(30)
    assert a.ev("cl_edges()") == a["cl_orig"] and not a.s.gui.timers and a["view"].picked == "Enjolras"
    assert c(a) == pytest.approx(a["cl_c0"]) and len(a.ev("list(g.edges)")) == a["cl_m"]
    enter(a, "shuffled")                                             # and the replay starts again, to the end
    assert a["cl_cur"]["k"] == a["cl_full"] and c(a) == pytest.approx(a["cl_at_full"])


def test_claims_match_the_numbers(a):
    c0 = a["cl_c0"]
    # triples: C as printed; "about half of the friends of friends are friends"
    assert c0 == pytest.approx(3 * a["cl_tri"] / a["cl_triples"]) and 0.45 < c0 < 0.55
    # tight: "most of the people Enjolras meets also meet one another"
    assert a["cl_tc"] > 0.5 and a["cl_tp"] <= 150                     # its open pairs are drawn
    # hub: the most neighbours, too many pairs to draw, "just" a low clustering
    assert a["cl_hp"] > 150 and a["cl_hc"] < 0.2 < a["cl_tc"]
    # degree: big characters lower than small ones; C = 1 only for minor characters
    assert a["cl_big_c"] < a["cl_small_c"] and a["cl_ones_k"] < 12
    # swaps: "ten swaps already cut C" (by a fifth, or the share chosen in code)
    assert a["cl_at_few"] < c0 - 0.05
    # shuffled: two swaps per edge, "come down to about" the formula's level
    assert a["cl_full"] == 2 * a["cl_m"] and abs(a["cl_at_full"] - a["cl_exp"]) < 0.05
    assert a["cl_half"] < a["cl_m"] / 2
    # chance: 20 copies, all far below the real network
    sims = a["cl_sims"]
    assert len(sims) == 20 and a["cl_hi"] < c0 / 1.5 and a["cl_ratio"] > 2
    # no source line starts with a whole number and a full stop (rule 8)
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    # rule 14: no story global is a node name
    names = {nm for nm in a.s.ns if nm.startswith("cl_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
