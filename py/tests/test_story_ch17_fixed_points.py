"""The 'Fixed points and stability' story: each step picks its system and plays its trajectories from fixed
starts, and the claims fixed in its text hold for those runs."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

# (step, dimension, system index, the run its text quotes)
RUNS = (("settle", 1, 0, "LOG"), ("choice", 1, 1, "BI"), ("pendulum", 1, 2, "SIN"),
        ("winner", 2, 0, "WIN_W"), ("cycles", 2, 1, "CYCLE"), ("spiral", 2, 2, "SWING"))


@pytest.fixture(scope="module")
def a():
    return App("ch17-fixed-points-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 9
    for title, dim in (("line", 1), ("plane", 2)):
        enter(a, title)
        assert ev("ph['dim']") == dim and ev("ph['pos'] is None"), title
    for title, dim, k, run in RUNS:
        enter(a, title, ticks=400)
        sysname = ev(f"list({'ONE_D' if dim == 1 else 'TWO_D'})[{k}]")
        assert ev("ph['dim']") == dim and ev(f"ph['sys{dim}']") == sysname, title
        # the trajectory on screen is the one the text quotes: same end time and place
        assert ev("ph['done']") and abs(ev(f"ph['t'] - {run}['t']")) < 1e-9, title
        assert ev(f"np.allclose(ph['pos'], {run}['pos'])"), title
    enter(a, "winner", ticks=400)
    assert ev("len(ph['trails'])") == 2                       # both starts drawn, the first one finished
    enter(a, "line")                                          # scrolling back clears the trajectory
    assert ev("ph['dim'] == 1 and ph['pos'] is None and not ph['path']")
    enter(a, "yours")
    assert ev("ph['dim'] == 1 and ph['sys1'] == LOGISTIC and ph['pos'] is None")
    assert ev("dd1.value == LOGISTIC and dd2.value == COMPETE")


def test_leaving_a_step_mid_glide(a):
    """Scrolling on while a trajectory is still playing stops it before the next step changes system."""
    enter(a, "cycles", ticks=3)
    assert not a.ev("ph['done']")
    enter(a, "settle", ticks=400)
    assert a.ev("ph['dim'] == 1 and ph['done'] and abs(ph['t'] - LOG['t']) < 1e-9")
    enter(a, "spiral", ticks=2)
    enter(a, "plane", ticks=50)                               # a step with no trajectory stays empty
    assert a.ev("ph['dim'] == 2 and ph['sys2'] == COMPETE and ph['pos'] is None and not ph['trails']")
    enter(a, "spiral", ticks=2)
    enter(a, "pendulum", ticks=400)
    assert a.ev("ph['sys1'] == SINE and np.allclose(ph['pos'], SIN['pos'])")


def test_claims_match_the_numbers(a):
    ev = a.ev
    # line/settle: fixed points 0 and 1; "passing one half"; 0 repels (+1), 1 attracts (−1)
    assert ev("ONE_D[LOGISTIC]['fixed']") == [0.0, 1.0]
    assert 1.5 < ev("T_HALF") < 3 and abs(ev("LOG['pos']") - 1) < 1e-3
    assert round(ev("deriv_at(LOGISTIC, 0.0)")) == 1 and round(ev("deriv_at(LOGISTIC, 1.0)")) == -1
    enter(a, "settle", ticks=1)
    assert "f′(0) = +1 and f′(1) = -1" in " ".join(a.markdown().split())
    # choice: slope +1 at 0 and −2 at ±1; −0.1 ends at −1; "sooner" than the logistic population
    assert round(ev("deriv_at(BISTABLE, 0.0)")) == 1 and round(ev("deriv_at(BISTABLE, -1.0)")) == -2
    assert abs(ev("BI['pos']") + 1) < 1e-3 and ev("BI['t'] < LOG['t']")
    # pendulum: alternately +1 and −1; settles at π
    assert [round(ev(f"deriv_at(SINE, {k} * math.pi)")) for k in (-2, -1, 0, 1, 2)] == [1, -1, 1, -1, 1]
    assert abs(ev("SIN['pos']") - math.pi) < 1e-3
    # plane: a source, two stable nodes and a saddle
    kinds = ev("[k for _p, _e, k, _ev in COMP]")
    assert kinds == ["unstable node (source)", "stable node (sink)", "stable node (sink)", "saddle (unstable)"]
    # winner: u wins from (1.2, 1.0), w from (1.0, 1.2); the saddle has one eigenvalue of each sign
    assert ev("np.allclose(WIN_U['pos'], (3, 0), atol=1e-2)") and ev("np.allclose(WIN_W['pos'], (0, 2), atol=1e-2)")
    assert ev("SADDLE_EV[0] < 0 < SADDLE_EV[1]")
    # cycles: purely imaginary eigenvalues; each lap retraces the one before (every lap's highest prey alike)
    assert ev("CENTRE_EV") == "+0.00 + 1.00i, +0.00 − 1.00i"
    us = ev("[p[0] for _t, p in CYCLE['path']]")
    peaks = [us[i] for i in range(1, len(us) - 1) if us[i - 1] < us[i] >= us[i + 1]]
    assert ev("LAPS") >= 8 and len(peaks) >= 8 and max(peaks) - min(peaks) < 0.01
    # spiral: stable spiral at the bottom, saddles at the top; the distance falls with slope −0.15
    assert ev("[k for _p, _e, k, _ev in fixed_table(DAMPED)]") == ["saddle (unstable)", "stable spiral", "saddle (unstable)"]
    path = ev("[(t, math.hypot(*p)) for t, p in SWING['path']]")
    t0, d0 = path[len(path) // 4]
    t1, d1 = path[-1]
    assert abs(math.log(d1 / d0) / (t1 - t0) + 0.15) < 0.02           # "a straight line, with slope −0.15"
    assert ev("SWINGS") > 5


def test_plus_side_of_the_bistable_system(a):
    """'Start at +0.1 and it would settle at +1 instead' (run last: run() redraws the graph)."""
    r = a.ev("run(1, BISTABLE, 0.1)")
    assert abs(r["pos"] - 1) < 1e-3
