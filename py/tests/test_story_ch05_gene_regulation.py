"""The 'Switching genes on and off' story: each step plays the run its text describes, and the claims in its
text hold for that run."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-gene-regulation-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 6
    enter(a, "edges")
    assert a["sim"].circuit.startswith("Toggle") and a["sim"].t == 0 and a["sim"].on == {"A": True, "B": False}
    for key in ("memory", "clock", "delay", "pathway", "memory"):      # last: scrolling back up replays
        enter(a, key)
        circuit, script = a["SCRIPTS"][key]
        log = a["LOG"][key]
        assert a["sim"].circuit == circuit and a["sim"].t == log[-1][1]
        assert a["sim"].on == log[-1][2]                              # the same run as at load
        assert a["sim"].held == ({"STE2"} if key == "pathway" else set())   # every other hold is let go
    enter(a, "pathway")
    assert a["sim"].held == {"STE2"}
    enter(a, "yours")
    assert a["sim"].circuit.startswith("Toggle") and a["sim"].t == 0
    a.click("B")
    a.press("Step")
    assert a["sim"].on == {"A": False, "B": True}


def test_claims_match_the_numbers(a):
    # memory: steady before, A goes off at once, B stays on after letting go
    assert a["BEFORE"] and a["A_OFF"] == 1 and a["STAYS"]
    # clock: no state lasts more than one step; each gene comes on several times
    assert a["LONGEST"] == 1 and min(a["TURNS"].values()) >= 3
    # delay: Y before Z; Z drops within a step of letting go
    assert 1 <= a["Y_ON"] < a["Z_ON"] and a["Z_OFF"] == 1
    # pathway: STE12 reached, the cell cycle stopped, GPA1 then STE4 off, STE12 comes on in pulses
    assert a["RESP"] > 1 and a["ARREST"] > 0 and a["GPA_ON"] > a["RESP"] and a["STE4_OFF"] >= a["GPA_ON"]
    assert a["PULSES"] > 1 and "pulses" in a["_pulses"]
    p = a["LOG"]["pathway"]
    assert any(s["FUS1"] for _, _, s in p) and any(s["SST2"] and s["MSG5"] for _, _, s in p)


def test_a_one_step_flicker_reaches_z_only_sometimes(a):
    """'gets through to Z only if Y happens to be updated before Z'"""
    reached = set()
    for seed in range(12):
        a.call(f'load(FFL)\nrnd.seed({seed})\ntoggle(g.getNodeByName("X"))\nstep()\n'
               f'__z = sim.on["Z"]\ntoggle(g.getNodeByName("X"))\nstep()')
        reached.add(a["__z"])
        assert not a["sim"].on["Z"]
    assert reached == {True, False}


def test_leaving_a_step_mid_run():
    a = App("ch05-gene-regulation-story")
    enter(a, "pathway", ticks=3)
    enter(a, "clock", ticks=100)
    assert a["sim"].on == a["LOG"]["clock"][-1][2] and a["sim"].held == set()
