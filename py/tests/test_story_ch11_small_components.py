"""The small-components story (Section 11.6): each step draws the random graph for its own mean degree,
and the claims fixed in its text hold for the numbers of that step."""
import math
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch11-small-components-story")


def ringed(a):
    return {v.name for v in a["g"].nodes if v.strokecolor == a["RING"]}


def on_screen(a, c):
    """The graph on the left is the seed-1 graph for mean degree c, with the numbers the text quotes."""
    st = a["ST"][c]
    assert round(float(a["cnow"].value), 1) == c and a["world"]["seed"] == 1
    assert len(a["g"].nodes) == a["N"] and len(a["g"].edges) == st["m"]
    assert len(a["world"]["giant"]) == st["giant"]


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    on_screen(a, 0.5)                                                    # the story opens on its first step
    for title, c in (("trees", 0.5), ("formula", 0.5), ("growing", 0.9), ("edge", 1.0), ("giant", 1.5),
                     ("dense", 3.0)):
        enter(a, title)
        on_screen(a, c)
    enter(a, "growing")                                                  # scrolling back
    on_screen(a, 0.9)
    assert ringed(a) == set(a.ev("largest_small()")) and len(ringed(a)) == a["B"]["largest"]
    enter(a, "edge")
    assert len(ringed(a)) == a["C1"]["largest"]
    enter(a, "tail")
    on_screen(a, 1.0)
    assert a["dist"]["count"] == a["DIST"] and a.ev("dist_chart()") is not None   # the replay ends on the pooled run
    enter(a, "spike")
    on_screen(a, 1.0)
    assert a["sweep"]["rows"] == a["SWEEP"] and len(ringed(a)) == a["C1"]["largest"]
    enter(a, "yours")
    on_screen(a, 1.5)
    a.call("new_graph()")                                                # the reader draws another graph
    assert a["world"]["seed"] == 2
    enter(a, "giant")                                                    # same c: the step's own graph comes back
    on_screen(a, 1.5)
    a.call("pick(g.getNodeByName('v0'))")                                # a click's outline is cleared too
    enter(a, "yours")
    assert a["world"]["picked"] is None


def test_leaving_a_step_mid_run(a):
    enter(a, "trees")
    enter(a, "spike", ticks=3)                                           # the sweep is still running
    rows = len(a["sweep"]["rows"])
    assert 0 < rows < 29
    enter(a, "edge", ticks=50)                                           # same graph, no redraw: the step must stop it
    assert len(a["sweep"]["rows"]) == rows
    enter(a, "tail", ticks=3)
    runs = a["dist"]["runs"]
    assert 0 < runs < 40
    enter(a, "edge", ticks=50)
    assert a["dist"]["runs"] == runs and not a.errors()


def test_claims_match_the_numbers(a):
    N = a["N"]
    A, B, C1, D, E = (a["ST"][c] for c in a["CS"])
    pi = a["pi_s"]
    # trees: no giant at 0.5, every small component a tree, a loop in the biggest piece "about 2%"
    assert A["giant"] == 0 and A["loops"] == 0 and round(100 * a["SPARE"] * a["P05"]) == 2
    # formula: the rarer sizes "scatter more" than the single nodes
    err = [abs(A["cnt"].get(s, 0) - a["EXP05"][s]) / a["EXP05"][s] for s in (1, 3)]
    assert err[0] < 0.1 < err[1]
    # growing: "bigger ones", still trees, measured ⟨s⟩ "a little less than" 1/(1 − c) = 10
    assert B["largest"] > 3 * A["largest"] and B["loops"] == 0 and a.ev("near(B['mean'], 10)") == "a little less than"
    # edge: "infinite"; the largest grows, "still a tree"; the mean size up
    assert C1["giant"] == 0 and C1["loops"] == 0 and C1["largest"] > B["largest"] and C1["mean"] > 1.5 * B["mean"]
    # tail: "very big" components; "only" a sliver beyond ten at c = 0.5; πₛ ∝ s^(−3/2) at c = 1
    assert max(a["DIST"]) > 100 and a["OVER10"] > 10 * a["OVER10_05"]
    assert abs(pi(1.0, 400) * 400 ** 1.5 * math.sqrt(2 * math.pi) - 1) < 0.01
    # giant: "a little more than" theory, "not a tree", "small again", all trees, ⟨s⟩ close to the formula
    assert a.ev("near(D['giant'], S15 * N)") == "a little more than" and D["gm"] > D["giant"] - 1
    assert D["largest"] < B["largest"] and D["loops"] == 0 and abs(D["mean"] - a.ev("mean_small(1.5)")) < 0.1
    # spike: rises to a finite peak at c = 1 and falls after it; S zero up to 1
    sw = {c: m for c, m, _S in a["SWEEP"]}
    assert abs(a["PEAK_C"] - 1.0) < 0.15 and math.isfinite(a["PEAK"])
    assert sw[0.5] < sw[0.9] < a["PEAK"] and a["PEAK"] > sw[1.5] > sw[3.0]
    assert all(S == 0 for c, _m, S in a["SWEEP"] if c <= 1)
    # dense: the giant close to S n; few pieces left, "nearly everything that is not alone" in the giant
    assert abs(E["giant"] / N - a["S3"]) < 0.03 and E["small"] < 20 and E["small_nodes"] - E["cnt"].get(1, 0) <= 6
    assert abs(E["mean"] - a.ev("mean_small(3.0)")) < 0.1


def test_no_line_reads_as_a_numbered_list(a):
    enter(a, "trees")
    for line in a.markdown().splitlines():
        assert not re.match(r"^\s*\d+\. ", line), line
