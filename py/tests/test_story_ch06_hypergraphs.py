"""The 'Hypergraphs and projections' story: each step draws the groups its way, the people gliding there,
lights up what it talks about, and the claims fixed in its text hold for the groups."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-hypergraphs-story")


def lit(a, colour="hg_AMBER"):
    return sorted(v.name for v in a.ev("list(g.nodes)") if v.color == a[colour])


def edges(a):
    return {tuple(sorted((e.node1.name, e.node2.name))): e for e in a.ev("list(g.edges)")}


def test_steps_set_their_state(a):
    hyper, bip, proj = a["VIEWS"]
    assert len(story_of(a)._children) == 8
    enter(a, "groups")
    assert a["st"].view == hyper and not a["st"].big and lit(a) == [] and len(edges(a)) == 0
    enter(a, "one person")
    assert a["st"].view == hyper and lit(a) == [a["hg_star"]]
    enter(a, "bipartite")
    assert a["st"].view == bip and len(edges(a)) == a["hg_ends"] and a.ev("matrix_view()") is not None
    people = {p: (a.node(p).x, a.node(p).y) for p in a["PEOPLE"]}
    assert len({y for _, y in people.values()}) == 1                # glided all the way to the row
    enter(a, "projection")
    assert a["st"].view == proj and len(edges(a)) == len(a["hg_P"]) and lit(a) == []
    assert {k: e.weight for k, e in edges(a).items()} == a["hg_P"]
    enter(a, "what is lost")
    assert lit(a) == sorted(a["hg_pair"]) and edges(a)[a["hg_pair"]].color == a["hg_AMBER"]
    enter(a, "P = BᵀB")
    assert lit(a) == [a["hg_star"]] and not a["st"].big
    enter(a, "a fifth group")
    assert a["st"].big and len(edges(a)) == len(a["hg_P5"])
    assert sum(1 for e in edges(a).values() if e.color == a["hg_CYAN"]) == a["hg_k5"] * (a["hg_k5"] - 1) // 2
    enter(a, "bipartite")                                         # scrolling back: four groups again
    assert not a["st"].big and len(edges(a)) == a["hg_ends"]
    enter(a, "yours")
    assert a["st"].view == hyper and not a["st"].big
    a.set("dropdown", "Draw as", proj)
    assert "| **Cat** |" in a.markdown()


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave a glide part-way for another drawing; nothing carries on, nobody is left half-way."""
    enter(a, "groups")
    enter(a, "bipartite", ticks=4)
    assert a.s.gui.timers
    enter(a, "groups", ticks=0)
    enter(a, "projection", ticks=50)
    assert not a.s.gui.timers
    assert all((a.node(p).x, a.node(p).y) == a["POS"][p] for p in a["PEOPLE"])


def test_claims_match_the_groups(a):
    ins = a["hg_in"]
    star = a["hg_star"]
    assert all(len(ins[p]) < len(ins[star]) for p in a["PEOPLE"] if p != star)       # "more than anyone else"
    assert a["hg_ends"] == sum(len(m) for m in a["GROUPS"].values())
    assert sum(1 for m in a["GROUPS"].values() if len(m) == a["hg_big_k"]) == 1          # "the biggest"
    assert a["hg_pair"] is not None and a["hg_P"][a["hg_pair"]] == 2                    # "labelled 2 instead of 1"
    assert len(a["hg_P5"]) - len(a["hg_P"]) == a["hg_k5"] * (a["hg_k5"] - 1) // 2 - len(a["hg_old_pairs"])
    assert 100 * 99 // 2 == 4950                                                       # "nearly five thousand"
    for md in a.markdown().split("\n"):                                                 # rule 8 and rule 14
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("hg_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
