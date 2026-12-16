"""The 'affiliation networks' story: each step loads its dataset and view and marks what it talks about,
and the claims fixed in its text hold for the data."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch04-affiliation-story")


def shown(a):
    return a.ev("(graphNames()[0], current, len(g.nodes), len(g.edges))")


def test_steps_set_their_state(a):
    SW, CO = a["SW"], a["CO"]
    assert len(story_of(a)._children) == 8
    enter(a, "two-mode")
    assert shown(a) == ("two-mode", SW, 32, a["R2"]["edges"])
    enter(a, "women")
    assert shown(a) == ("projection", SW, a["WOMEN"], a["R2"]["p_edges"])
    enter(a, "cliques")
    yellow = [e for e in a.s.graph.edges if e.color == a["YELLOW"]]
    assert len(yellow) == a.ev("pairs(BIG_N)")
    enter(a, "weights")
    assert not any(e.color == a["YELLOW"] for e in a.s.graph.edges)
    assert max(e.width for e in a.s.graph.edges) > 4
    enter(a, "events")
    assert shown(a) == ("projection", SW, a["EVENTS"], a["R2"]["g_edges"])
    enter(a, "papers")
    assert shown(a)[:2] == ("two-mode", CO) and shown(a)[3] == a["R"]["edges"]
    enter(a, "coauthors")
    assert shown(a) == ("projection", CO, a["AUTHORS"], a["R"]["p_edges"])
    enter(a, "cliques")                                                # back to the women from the authors
    assert shown(a)[:2] == ("projection", SW)
    assert len([e for e in a.s.graph.edges if e.color == a["YELLOW"]]) == 91
    enter(a, "yours")
    assert shown(a)[:2] == ("two-mode", SW)
    a.call("pick_view(VIEWS[1])")
    a.call("shared(g.edges[0])")
    assert "share" in a["note2"].text


def test_claims_match_the_numbers(a):
    W = a["WOMEN"]
    # women: "just" a few pairs never met, "nearly every woman is joined to nearly every other"
    assert a["NEVER"] < 0.2 * W * (W - 1) / 2
    # cliques: "many pairs met at more than one event"
    assert a["ALL_PAIRS"] > 2 * a["R2"]["p_edges"]
    # weights: pairs in the same community share more events; Davis's circles
    assert a["W_IN"] > 1.4 * a["W_OUT"] and a["DAVIS"]
    # coauthors: sparse, against the women's near-complete projection
    assert a["DENS_CO"] < 10 and a["DENS_SW"] > 80


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
