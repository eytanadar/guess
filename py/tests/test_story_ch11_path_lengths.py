"""The 'Path lengths' story: each step shows the graph and rings it describes, leaving a step mid-glide
does not leak into the next, and the claims fixed in its text hold for the numbers of that step."""
import math
import re

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch11-path-lengths-story")


def ring_state(a):
    return a.ev("(ring['centre'], ring['layer'], float(cnow.value), len(g.nodes), len(g.edges))")


def test_steps_set_their_state(a):
    F4, F2, F8, start = a["F4"], a["F2"], a["F8"], a["START"]
    assert len(story_of(a)._children) == 10
    enter(a, "graph")
    assert a["mode"] == "Rings" and ring_state(a) == (None, 0, 4.0, 400, F4["m"])
    enter(a, "first")
    assert ring_state(a) == (start, 1, 4.0, 400, F4["m"])
    assert a.node(start).color.startswith("250,230,80")                  # "drawn large and yellow"
    assert sum(1 for v in a.s.graph.nodes if v.color.startswith("250,150,50")) == F4["rings"][1]
    enter(a, "multiply")
    assert ring_state(a)[:2] == (start, 3)
    enter(a, "ball")
    assert ring_state(a)[:2] == (start, F4["far"])
    enter(a, "sparse")
    assert ring_state(a) == (F2["start"], F2["far"], 2.0, 400, F2["m"])
    enter(a, "dense")
    assert ring_state(a) == (F8["start"], F8["far"], 8.0, 400, F8["m"])
    enter(a, "grows")
    assert ring_state(a) == (start, F4["far"], 4.0, 400, F4["m"])
    assert len(a.ev("grow['rows']")) == 14 and a.ev("grow_chart()") is not None
    enter(a, "clustering")
    assert a["mode"] == "What's missing" and a.ev("cmp_state['view']") == "The real network"
    assert len(a.s.graph.nodes) == a["LM"]["n"] and a.node("Valjean") is not None
    enter(a, "hubs")
    assert a.ev("cmp_state['view']") == "Its random twin"
    assert all(v.name.startswith("r") for v in a.s.graph.nodes)          # the twin, not the real network
    assert a.ev("max(v.degree for v in g.nodes)") == a["TWIN_KMAX"]
    enter(a, "multiply")                                                   # scrolling back rebuilds the rings
    assert ring_state(a) == (start, 3, 4.0, 400, F4["m"])
    enter(a, "yours")
    assert ring_state(a)[0] is None and a["mode"] == "Rings"


def test_leaving_mid_glide(a):
    enter(a, "graph")
    enter(a, "ball", ticks=1)                                             # the rings are still growing
    assert a.ev("ring['layer']") < a["F4"]["far"]
    enter(a, "clustering")                                                # another network: the glide must stop
    a.tick(50)
    assert not a.errors() and len(a.s.graph.nodes) == a["LM"]["n"]
    enter(a, "first", ticks=1)
    enter(a, "dense")                                                     # a rebuild mid-glide
    assert ring_state(a)[:2] == (a["F8"]["start"], a["F8"]["far"])


def test_claims_match_the_numbers(a):
    F4, F2, F8, AVG, N = a["F4"], a["F2"], a["F8"], a["AVG"], a["N"]
    # first: the start has exactly c neighbours
    assert F4["rings"][1] == 4 and F2["rings"][1] == 2 and F8["rings"][1] == 8
    # multiply: averaged rings are about c, c², and the third "already a little short of 64"
    assert abs(AVG[1] - 4) < 0.5 and abs(AVG[2] - 16) < 2 and 48 < AVG[3] < 64
    # ball: "should hold 256" but far fewer; "the fifth is no bigger, and after that the rings shrink"
    assert AVG[4] < 256 / 1.5 and AVG[5] <= AVG[4] * 1.02
    assert all(x > y for x, y in zip(AVG[5:], AVG[6:]))
    assert a["CLOSE"] == (abs(F4["ell"] - F4["est"]) < 0.2) and F4["far"] <= 2 * F4["est"]
    # sparse: rings "each about twice the last"; the formula "can be out by a step or so"; small pieces remain
    avg2 = a.ev("average_rings(F2['G'])")
    assert all(1.6 < y / x < 2.4 for x, y in zip(avg2[1:4], avg2[2:5]))
    assert 0.3 < abs(F2["ell"] - F2["est"]) < 1.5 and F2["giant"] < N
    # dense: quadrupling c cuts the distance by much less than four times
    assert a["WITHIN3"] == sum(F8["rings"][1:4]) and 1.5 < F2["ell"] / F8["ell"] < 4
    # grows: "about four steps" from n = 50 to 3,200 at c = 3; within OFF_UP of the formula; bigger c, shorter paths
    rows = a["ROWS"]
    assert 3.5 < rows[(3200, 3.0)] - rows[(50, 3.0)] < 4.5
    assert a["OFF"] <= a["OFF_UP"] < 1
    assert all(rows[(n, 6.0)] < rows[(n, 3.0)] for n in a["SIZES"])
    # clustering: distances "agree"; real C "about half"; random C "close to c/(n − 1)", far smaller
    lm, tw = a["LM"], a["LM_TWIN"]
    assert abs(lm["ell"] - tw["ell"]) < 0.5
    assert 0.45 < lm["C"] < 0.55
    assert abs(tw["C"] - 2 * lm["m"] / lm["n"] / (lm["n"] - 1)) < 0.01 and a["C_RATIO"] > 4
    # hubs: the real network has hubs the twin lacks; it mixes by degree, the twins don't
    assert lm["kmax"] > 2 * max(a["TWIN_KMAX"], tw["kmax"]) and a["HUB"] == "Valjean"
    assert lm["r"] < -0.1 and abs(tw["r"]) < 0.1
    # rule 8: no source line that Markdown would read as a numbered list
    assert not any(re.match(r"\d+\. ", line) for line in "\n".join(a.markdown()).splitlines())
    assert math.isclose(a["F4"]["est"], math.log(400) / math.log(4))
