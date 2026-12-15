"""The 'Graph Laplacian' story: each step shows the state it describes, and the claims fixed in its text
hold for the numbers of that step."""
import numpy as np
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

AMBER = "250,190,60"


@pytest.fixture(scope="module")
def a():
    return App("ch06-laplacian-story")


def amber(a):
    return [e for e in a.ev("list(g.edges)") if e.color == AMBER and e.width == 3]


def dashed(a):
    return [e for e in a.ev("list(g.edges)") if e.linestyle == "dashed"]


def at(a, name):
    n = a.node(name)
    return n.x, n.y


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "matrix")
    assert len(amber(a)) == len(a["BETWEEN"]) == 10 and a.ev("len(g.edges)") == a["M"] == 70
    enter(a, "spectrum")
    assert a.ev("spectrum()[1]") == pytest.approx(a["VALS"][1])
    enter(a, "cut", ticks=400)
    assert a.ev("len(g.edges)") == 60 and a.ev("sum(1 for x in spectrum() if x == 0)") == a["ZEROS"]
    enter(a, "cut size")
    assert a.ev("len(g.edges)") == 70 and len(dashed(a)) == a["RAND_CUT"]
    enter(a, "fiedler")
    assert len(dashed(a)) == a["FIED_CUT"]
    enter(a, "random drawing")
    assert at(a, "v5") == pytest.approx(a["RAND_POS"]["v5"])
    enter(a, "spectral drawing")
    assert at(a, "v5") == pytest.approx(a["SPEC_POS"]["v5"])
    enter(a, "walk", ticks=400)
    assert a["walk"].steps == a["WALK_STEPS"] and a.ev("walk_chart()") is not None
    assert {v: k / a["WALK_STEPS"] for v, k in a["walk"].visits.items()} == a["SHARE"]   # the run the text quotes
    enter(a, "resistors")
    assert at(a, "v5") == pytest.approx(a["ORIG"]["v5"])                                  # back to the opening drawing
    V = a["volt"].V
    assert V[a["LO_S"]] - V[a["LO_T"]] == pytest.approx(a["R_LO"])
    enter(a, "yours")
    assert a["view_mode"].mode == "Resistors"
    a.click("v3")
    a.click("v20")
    assert a["volt"].V is not None


def test_claims_match_the_numbers(a):
    vals, L0 = a["VALS"], a["L0"]
    # matrix: "each row adds up to zero"
    assert np.allclose(L0.sum(axis=1), 0)
    # spectrum: "never negative, the smallest always zero", "just one" component, λ₂ small
    assert min(vals) >= 0 and vals[0] == 0 and vals[1] > 0 and vals[1] < 1
    # cut: λ₂ falls as the links go, to zero with the last; two zeros, two components
    lam = a["LAM2"]
    assert lam[0] > lam[a["HALF_CUT"]] > lam[-2] > 0 and abs(lam[-1]) < 1e-9
    assert a["ZEROS"] == a["PIECES"] == 2
    # cut size: two groups of 14, ¼ sᵀLs equals the count
    assert sorted(list(a["RAND_S"].values()).count(s) for s in (1, -1)) == [14, 14]
    assert a["RAND_CUT"] == a["RAND_Q"] and a["FIED_CUT"] == a["FIED_Q"] < a["RAND_CUT"]
    # drawing: the spectral drawing reaches λ₂ + λ₃; no drawing beats 2λ₂ (the opening one can beat λ₂ + λ₃,
    # as it does in the browser, where the text says so)
    assert a["S_SPEC"] == pytest.approx(vals[1] + vals[2]) and a["S_SPEC"] < a["S_RAND"] and a["S_ORIG"] < a["S_RAND"]
    assert a["S_ORIG"] >= 2 * vals[1] - 1e-9
    assert ("It beats" in a["_vs_orig"]) == (a["S_SPEC"] < a["S_ORIG"])
    # walk: every node within a percent of kᵢ/2m
    assert a["WORST"] < 0.01
    # resistors: same distance, more paths, less resistance
    assert a["PATHS_LO"] > a["PATHS_HI"] and a["R_LO"] < a["R_HI"]


def test_leaving_a_step_mid_glide():
    """Scrolling on while links are still being cut stops the cutting: the next step has every edge."""
    a = App("ch06-laplacian-story")
    enter(a, "cut", ticks=2)
    assert 60 < a.ev("len(g.edges)") < 70
    enter(a, "cut size", ticks=400)
    assert a.ev("len(g.edges)") == 70 and len(dashed(a)) == a["RAND_CUT"]
    enter(a, "walk", ticks=3)
    enter(a, "resistors", ticks=400)
    assert a["walk"].steps < a["WALK_STEPS"]
