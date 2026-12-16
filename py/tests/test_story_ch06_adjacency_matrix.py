"""The adjacency-matrix story: each step rebuilds the six-node network with its one change, and the claims in
its text hold for the matrix."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-adjacency-matrix-story")


def size(a):
    return a.ev("(len(g.nodes), len(g.edges))")


def lit(a):
    return sum(1 for e in a.s.graph.edges if e.color == a["AMBER"])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 7
    enter(a, "matrix")
    assert size(a) == (6, 7) and a["state"].first is None and lit(a) == 0
    a.call("matrix()")
    enter(a, "row")
    assert a["state"].first.name == a["FOCUS"] and lit(a) == len(a["FOCUS_NB"])
    enter(a, "symmetric")
    assert size(a) == (6, 7) and lit(a) == 1
    enter(a, "multiedge")
    assert size(a) == (6, 8) and lit(a) == 2 and a.ev("cells()[PAIR]") == 2
    enter(a, "self-edge")
    assert size(a) == (6, 8) and lit(a) == 1 and a.ev("cells()[(LOOP, LOOP)]") == 2
    enter(a, "weights")
    assert a["state"].weighted and a.ev("row(cells(), FOCUS)") == pytest.approx(a["STRENGTH"])
    enter(a, "symmetric")                                     # scrolling back takes the weights away
    assert not a["state"].weighted and size(a) == (6, 7)
    enter(a, "yours")
    a.click("n1")
    a.click("n6")
    a.press("Add a self-edge")
    a.set("checkbox", "weighted edges", True)
    enter(a, "multiedge")
    assert size(a) == (6, 8) and not a["state"].weighted


def test_claims_match_the_numbers(a):
    N, M = a["N"], a["M"]
    # matrix: the count of 1s is 2m, and none of the plain network's cells is above 1
    assert a["ONES"] == 2 * M and max(a["A0"].values()) == 1
    # row: the busiest node, uniquely so ("the most in this network")
    degs = sorted((a.ev(f"row(A0, 'n{i}')") for i in range(1, N + 1)), reverse=True)
    assert degs[0] == a.ev("row(A0, FOCUS)") > degs[1]
    assert [j for j, v in zip(sorted(f"n{i}" for i in range(1, N + 1)), a["FOCUS_ROW"]) if v] == a["FOCUS_NB"]
    # symmetric, and the cells add up to 2m, with a multiedge and with a self-edge
    assert a["SYMMETRIC"] and a["TOTAL0"] == 2 * M and a["TOTAL2"] == 2 * a["M2"] == 2 * (M + 1)
    assert a.ev("sum(AL.values())") == 2 * (M + 1) and a["LOOP_ROW"] - a["LOOP_BEFORE"] == 2
    # weights: between 0.5 and 3; the row is the sum of the listed weights
    a.call("setup('weights')")
    assert all(0.5 <= e.weight <= 3 for e in a.s.graph.edges)
    assert a["STRENGTH"] == pytest.approx(sum(w for w, _ in a["FOCUS_W"]))
    assert a["TOTALW"] == pytest.approx(2 * a["WSUM"])


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
