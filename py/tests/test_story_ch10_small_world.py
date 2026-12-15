"""The 'small-world effect' story: each step shows the network and the rings (or sources) it describes,
and the claims fixed in its text hold for that step's numbers."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch10-small-world-story")


def state(a):
    return a["net"]["choice"], a["mode"], a["rings"]["centre"]


def test_steps_set_their_state(a):
    L, Gd, A, R = a["L"], a["Gd"], a["A"], a["R"]
    assert len(story_of(a)._children) == 7
    assert state(a) == (a["LESMIS"], "Rings", L["hub"])                            # as the story opens
    assert all(str(v.color) != "215,215,215" for v in a["g"].nodes)                     # every ring drawn
    enter(a, "rings")
    assert state(a) == (a["LESMIS"], "Rings", L["hub"])
    assert sum(1 for v in a["g"].nodes if v.labelvisible) >= L["rings"][-1]        # the last ring is labelled
    enter(a, "pairs")
    assert a["net"]["choice"] == a["LESMIS"] and a["mode"] == "All pairs"
    assert a["pairs"]["counts"] == a["FORTY"]["counts"] and a["pairs"]["i"] == 40
    assert a.ev("pairs_chart()") is not None
    enter(a, "farthest")
    assert a["mode"] == "Six degrees" and (a["game"]["a"], a["game"]["b"]) == a["ENDS"] and a["game"]["shown"]
    path = a["ENDS_PATH"]
    for u, w in zip(path, path[1:]):                                                # the path is drawn in orange
        assert all(str(e.color) == "235,120,30" for e in a.ev(f"edgeBetween({u!r}, {w!r})"))
    enter(a, "grid")
    assert state(a) == (a["GRID"], "Rings", Gd["end"])
    assert a["dropdown"].value == a["GRID"]
    enter(a, "airports")
    assert state(a) == (a["AIRPORTS"], "Rings", A["far"])
    enter(a, "random")
    assert a["net"]["choice"] == "random" and a["mode"] == "Grows like log n" and a["rings"]["centre"] == R["centre"]
    assert len(a["g"].nodes) == R["n"] and a.ev("log_chart()") is not None
    enter(a, "pairs")                                                               # scrolling back reloads and replays
    assert a["net"]["choice"] == a["LESMIS"] and a["pairs"]["counts"] == a["FORTY"]["counts"]
    enter(a, "yours")
    assert state(a) == (a["LESMIS"], "Rings", None) and a["dropdown"].value == a["LESMIS"]


def test_leaving_mid_glide(a):
    """A glide still running when the next step changes network must not carry on into it."""
    enter(a, "rings")
    enter(a, "grid", ticks=2)                       # leave while the grid's rings are still spreading
    enter(a, "rings")
    assert state(a) == (a["LESMIS"], "Rings", a["L"]["hub"])
    enter(a, "pairs", ticks=1)                      # leave while the 40 sources are still running
    enter(a, "airports")
    assert state(a) == (a["AIRPORTS"], "Rings", a["A"]["far"]) and a["pairs"]["i"] < 40
    enter(a, "random", ticks=1)
    enter(a, "farthest")
    assert a["net"]["choice"] == a["LESMIS"] and a["game"]["shown"] and a["rings"]["centre"] is None


def test_claims_match_the_numbers(a):
    L, Gd, A, R, F = a["L"], a["Gd"], a["A"], a["R"], a["FORTY"]
    # rings: the hub has "more than anyone else"; the last ring is "three steps away"
    H = L["G"].subgraph(L["giant"])
    assert sorted((d for _v, d in H.degree), reverse=True)[1] < L["hub_k"]
    assert len(L["rings"]) == 4
    # pairs: "most pairs are two or three steps apart"; "40 starting points were plenty"; the estimate
    # "gets the size right" (and is lower, as for a tree)
    assert a["NEAR"] > L["pairs"] / 2
    assert abs(F["ell"] - L["ell"]) < 0.05
    assert abs(L["pred"] - L["ell"]) < 0.5
    # farthest: "only" a few pairs; "fewer than six"; the path drawn has diameter steps
    assert a["ENDS_N"] < 0.02 * L["pairs"] / 2 and L["diam"] < 6 and len(a["ENDS_PATH"]) == L["diam"] + 1
    # grid: "the rings grow slowly", the estimate "too low"; the start is "at one end of the longest shortest path"
    assert Gd["c"] < 3 and Gd["pred"] < Gd["ell"] - 1 and len(Gd["rings"]) == Gd["diam"] + 1
    assert max(Gd["rings"]) < Gd["n"] / 3
    # airports: "a single route"; the third ring is the bulk; "only ... farther apart" than Les Misérables
    assert A["G"].degree(A["far"]) == 1 and A["rings"][1] == 1
    assert A["rings"][3] > (A["n"] - 1) / 2 and A["ell"] - L["ell"] < 1 and A["n"] / L["n"] > 5
    # random: rings "each about c times the last"; the dots "close to a straight line"; doubling adds
    # about ln 2 / ln c steps; the three real networks fall where the text says against ln n / ln 4
    for k in (1, 2):
        assert 0.75 * R["c"] < R["rings"][k + 1] / R["rings"][k] < 1.25 * R["c"]
    assert R["rings"][4] / R["rings"][3] < 0.75 * R["c"] and sum(R["rings"][:5]) > R["n"] / 2   # "runs out" 
    assert a["RESID"] < 0.25 and abs(a["SLOPE"] * math.log(2) - math.log(2) / math.log(4)) < 0.05
    guide = lambda n: math.log(n) / math.log(a["C_RANDOM"])
    real = dict(zip((a["LESMIS"], a["GRID"], a["AIRPORTS"]), a["REAL"]))
    assert L["c"] > 4 and A["c"] > 4
    assert real[a["LESMIS"]][1] < guide(L["n"]) and real[a["AIRPORTS"]][1] < guide(A["n"])
    assert real[a["GRID"]][1] > guide(Gd["n"]) + 2
    # no source line starts with a number and a full stop (Markdown would read a numbered list)
    assert not any(line[:1].isdigit() and line.split(" ")[0].rstrip(".").isdigit() and line.split(" ")[0].endswith(".")
                   for line in a.markdown().splitlines())
