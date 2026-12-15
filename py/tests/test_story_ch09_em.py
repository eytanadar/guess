"""The 'Estimating errors from repeated measurements' story: each step shows the study and estimate it
describes, and the claims fixed in its text hold for the numbers of that step."""
import numpy as np
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch09-em-story")


def state(a):
    d, e = a["data"], a["est"]
    return d["N"], d["seed"], a["truth"].checked, e["it"], e["Q"] is None


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    seed, n0 = a["SEED"], a["N0"]
    enter(a, "scans")
    assert state(a) == (n0, seed, False, 0, True) and a["scans"].value == n0
    assert np.array_equal(a["data"]["E"], a["E6"])
    enter(a, "counts")
    assert state(a) == (n0, seed, True, 0, True)
    enter(a, "guess")
    assert state(a) == (n0, seed, False, 0, False) and np.allclose(a["est"]["Q"], a["Q0"])
    enter(a, "update", ticks=300)
    assert state(a) == (n0, seed, False, 1, False)
    assert abs(a["est"]["a"] - a["A1"]) < 1e-12 and abs(a["est"]["rho"] - a["R1"]) < 1e-12
    enter(a, "converge", ticks=600)
    assert state(a) == (n0, seed, False, a["ITERS"], False) and a["est"]["done"]
    assert abs(a["est"]["a"] - a["AC"]) < 1e-9 and a.ev("param_chart()") is not None
    enter(a, "verdict")
    assert state(a) == (n0, seed, True, a["ITERS"], False) and np.allclose(a["est"]["Q"], a["QC"])
    enter(a, "two")
    assert state(a) == (2, a["TWO"]["seed"], True, len(a["TWO"]["hist"]), False)
    enter(a, "enough")
    assert state(a)[:3] == (15, a["MANY"]["seed"], True) and a.ev("sim_chart()") is not None
    enter(a, "guess")                                                # scrolling back
    assert state(a) == (n0, seed, False, 0, False)
    a.s.run("scans.value = 9; new_data()")                          # the reader's own study...
    enter(a, "yours")                                                # ...is put back on entering
    assert state(a) == (n0, seed, False, 0, True) and np.array_equal(a["data"]["E"], a["E6"])


def test_leaving_mid_glide_is_safe(a):
    """EM still iterating when the next step loads another study must stop, not run on the new one."""
    enter(a, "converge", ticks=3)
    assert 0 < a["est"]["it"] < a["ITERS"]                           # still going
    enter(a, "two", ticks=100)
    assert state(a) == (2, a["TWO"]["seed"], True, len(a["TWO"]["hist"]), False)
    assert np.allclose(a["est"]["Q"], a["TWO"]["Q"])
    enter(a, "converge", ticks=3)                                    # and onto a step that hasn't finished
    enter(a, "guess", ticks=100)
    assert state(a) == (6, a["SEED"], False, 0, False) and np.allclose(a["est"]["Q"], a["Q0"])


def test_the_simulation_is_the_explainers(a):
    """The story's rows are what the explainer's 'Simulate' button computes."""
    rows = a["SIM"]
    a.s.run('sim["rows"], sim["Ns"] = [], list(range(1, 16))\nwhile sim_one():\n    pass')
    assert not a.errors()
    assert {n: e for n, e in a["sim"]["rows"]} == rows


def test_claims_match_the_numbers(a):
    n_real, by_e, most, em6 = a["N_REAL"], a["BY_E"], a["MOST"], a["EM6"]
    # scans: thirty students in six groups; "at least once" covers most real friendships
    assert len(a["NAMES"]) == 30 and a["REAL_SEEN"] >= n_real - 2 and a["CHANCE_SEEN"] > n_real
    # counts: "both wrong": seen-once keeps many chance pairs, the majority vote loses friendships
    assert a["CHANCE_SEEN"] > 50 and most[1] > 5
    # guess: Q rises with E
    q0 = a["Q0_BY_E"]
    assert all(x < y for x, y in zip(q0, q0[1:]))
    # update: one round moves every estimate towards the truth
    assert abs(a["A1"] - 0.7) > abs(a["AC"] - 0.7) and a["B1"] < 0.3 and a["R1"] < 0.4
    # converge: "worked out how reliable the logs were": within a few points of the truth
    assert abs(a["AC"] - 0.70) < 0.03 and abs(a["BC"] - 0.05) < 0.02 and abs(a["RC"] - a["RHO_TRUE"]) < 0.02
    assert a["SETTLED"] < a["ITERS"] <= 80
    # verdict: "Q jumps" at the cut, and EM does better than the majority vote
    qc, cut = a["QC_BY_E"], a["CUT"]
    assert qc[cut - 1] < 0.3 and qc[cut] > 0.8
    assert em6[1] + em6[2] < most[1] + most[2] < a["CHANCE_SEEN"]
    # "no rule based on the counts alone could tell them apart": the lost ones share counts with chance pairs
    assert all(by_e[e][2] > 0 for e in a["LOST_E"])
    # two: β̂ "that small"; "a pair seen once counts as friends"; it is worse than at 6 days
    two = a["TWO"]
    assert two["b"] < 0.02 and a.ev("float(posterior(1, 2, TWO['a'], TWO['b'], TWO['rho']))") > 0.5
    assert sum(a["TWO_EM"][1:]) > em6[1] + em6[2]
    # enough: seen-once "gets worse the longer one looks"; the majority vote "wavers"; EM best from some N on
    sim = a["SIM"]
    first = [sim[n]["seen at least once"] for n in range(1, 16)]
    assert first[-1] > 3 * first[0] and first[-1] == max(first)
    maj = [sim[n]["seen in most measurements"] for n in range(5, 16)]
    assert any(x < y for x, y in zip(maj, maj[1:])) and any(x > y for x, y in zip(maj, maj[1:]))
    assert a["EM_BEST"] is not None and a["EM_BEST"] <= 8
    # "almost exactly": the 15-day study shown
    assert sum(a["MANY_EM"][1:]) <= 2 and a["MANY_SEEN"][2] > 100
    # no line of text that Markdown would read as a numbered list (rule 8)
    for t in story_of(a)._children:
        for w in t._children:
            if w.kind == "markdown" and isinstance(w._state.get("text"), str):
                assert not any(ln.split(". ")[0].isdigit() for ln in w._state["text"].splitlines() if ". " in ln)
