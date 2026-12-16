"""The 'Components, weak and strong' story: each step shows the state it describes, and the claims in its
text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-components-story")


def graph(a):
    return a.ev("graphNames()[0]")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    enter(a, "pieces")
    assert graph(a) == "undirected" and a.ev("len(g.nodes)") == a["UND_NODES"] == 22
    enter(a, "random order")
    assert graph(a) == "undirected" and a.ev("und_matrix('shuffled', 'x')()") is not None
    enter(a, "block diagonal")
    assert a["view"].ordered
    enter(a, "in and out")
    assert graph(a) == "directed" and a["view"].picked.name == a["PICK"]
    purple = sorted(n.name for n in a.ev("list(g.nodes)") if n.color == "150,80,200")
    assert purple == a["OVERLAP"]
    enter(a, "weak")                                  # scrolling back up clears the pick
    assert a["view"].show == "weak" and a["view"].picked is None
    assert not any(e.linestyle == "flow" for e in a.ev("list(g.edges)"))
    assert len({str(n.color) for n in a.ev("list(g.nodes)")}) == len(a["WEAK"])
    enter(a, "strong")
    assert a["view"].show == "strong"
    assert len({str(n.color) for n in a.ev("list(g.nodes)")}) == len(a["STRONG"])
    enter(a, "pieces")                                # and back to the undirected network
    assert graph(a) == "undirected"
    enter(a, "yours")
    assert graph(a) == "directed"
    a.click("D")
    assert a["view"].picked.name == "D"
    assert "Node **D**" in a.ev("dir_text()")


def test_claims_match_the_numbers(a):
    # pieces: five components, one a lone node; block diagonal: no edge between components
    assert a["SIZES"] == [9, 6, 4, 2, 1] and a["ACROSS"] == 0
    DG = a["DG"]
    # weak and strong counts, and "only three have more than one node"
    assert len(a["WEAK"]) == nx.number_weakly_connected_components(DG) == 2
    assert len(a["STRONG"]) == nx.number_strongly_connected_components(DG) == 9 and len(a["BIG_STRONG"]) == 3
    # every big strong component holds a cycle
    for c in a["BIG_STRONG"]:
        assert any(set(cyc) <= set(c) for cyc in nx.simple_cycles(DG.subgraph(c)))
    # in and out: the overlap is the node's strong component
    p = a["PICK"]
    assert next(c for c in a["STRONG"] if p in c) == a["OVERLAP"]
    assert len(a["OUTS"][p]) == len(nx.descendants(DG, p)) + 1 and len(a["INS"][p]) == len(nx.ancestors(DG, p)) + 1
