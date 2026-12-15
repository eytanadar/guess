"""The SIS/SIRS story (ch16-sis-sirs-story): each step replays its own seeded outbreak to the step it
describes, and the phrases fixed in its text hold for that outbreak."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch16-sis-sirs-story")


def state(a):
    ep = a["ep"]
    return ep["model"], ep["t"], a["beta_sl"].value, a["gamma_sl"].value


def test_steps_set_their_own_outbreak(a):
    N = a["N"]
    assert len(story_of(a)._children) == 10
    enter(a, "again")
    assert state(a) == ("SIS", 0, 0.6, 0.2) and a.ev("tally()")["I"] == 3
    enter(a, "rise", ticks=400)
    assert state(a)[:2] == ("SIS", 20) and a.ev("tally()")["I"] == a["SIS"]["i"][20]
    enter(a, "endemic", ticks=400)
    assert state(a)[:2] == ("SIS", a["SIS"]["t"]) and a["ep"]["rows"][-1][3] * N == pytest.approx(a["SIS"]["i"][-1])
    enter(a, "below", ticks=400)
    assert state(a) == ("SIS", a["LOW"]["t"], 0.15, 0.2) and a.ev("tally()")["I"] == 0
    enter(a, "threshold", ticks=400)
    assert a["ep"]["t"] == 0 and a["sweep"]["pts"] == a["SWEEP"]          # the sweep drew the runs the text quotes
    enter(a, "sirs", ticks=400)
    assert state(a)[:2] == ("SIRS", a["TROUGH_T"]) and a.ev("tally()")["I"] == a["TROUGH"]
    enter(a, "waves", ticks=400)
    assert state(a)[:2] == ("SIRS", a["SIRS"]["t"])
    enter(a, "spiral", ticks=400)
    assert state(a)[:2] == ("SIRS", a["SIRS"]["t"]) and a.ev("phase_chart()") is not None
    enter(a, "latent", ticks=400)
    assert state(a)[:2] == ("SEIR", a["SEIR"]["t"]) and a["sigma_sl"].value == 0.2
    assert a.ev("tally()")["R"] == a["SEIR"]["r"][-1]
    enter(a, "rise", ticks=400)                                           # scrolling back replays from the start
    assert state(a)[:2] == ("SIS", 20) and a.ev("tally()")["I"] == a["SIS"]["i"][20]
    enter(a, "yours")
    assert state(a) == ("SIS", 0, 0.6, 0.2)


def test_claims_match_the_numbers(a):
    N = a["N"]
    sis = a["SIS"]
    # rise: "roughly exponentially" at first, then levelling off
    assert sis["i"][10] > 8 * sis["i"][0] and sis["i"][20] < 2 * sis["i"][10]
    # endemic: the run "wanders around this level"
    assert abs(a["SIS_MEAN"] - a["X_SIS"] * N) < 5
    assert min(a["SIS_TAIL"]) < a["X_SIS"] * N < max(a["SIS_TAIL"])
    # below: "never got beyond the people it started with", R0 is "three quarters"
    assert max(a["LOW"]["i"]) == 3 and a["LOW_B"] / a["G"] == pytest.approx(0.75)
    # threshold: "every run died out" below 1; above, close to the curve
    assert a["SW_BELOW"] == 0 and a["SW_OFF"] < 0.05
    assert all(0 < v < 0.3 for v in a["SW_NEAR"])                       # "the level is small" just above
    # sirs: the first wave "fell as the susceptible were used up"; the equations "miss the slow start"
    assert a["TROUGH"] < a["WAVE1"] / 4 and a["TH_PEAKS"][0][0] < a["WAVE1_T"]
    # waves: in the equations the waves "shrink fast"; the run "doesn't settle"
    peaks = a["TH_PEAKS"]
    assert peaks[1][1] < peaks[0][1] / 2 and a["SETTLED"] < 100
    assert min(a["LATE"]) < 0.75 * a["X_SIRS"] * N and max(a["LATE"]) > 1.75 * a["X_SIRS"] * N
    assert abs(a["LATE_MEAN"] - a["X_SIRS"] * N) < 5
    # latent: "slows everything down", same final size; the run peaked "earlier than the equations by chance"
    lat, quick = a["LATENT"], a["QUICK"]
    assert lat[0] > quick[0] and lat[1] < quick[1] and round(100 * lat[2]) == round(100 * quick[2])
    assert a["SEIR_PEAK_T"] < lat[0]
