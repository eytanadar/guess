"""Scrollytelling versions of explainers (<id>-story/: the explainer's main.gy, then
story.gy): each step, entered as scrolling would, sets the graph up for what it says."""
import json

import pytest

from tests.test_explainers import CROWDS, EXPL, App, folder

STORIES = sorted(p.name for d in (EXPL, CROWDS) if d.exists() for p in d.iterdir() if (p / "story.gy").exists())


def story_of(a):
    return next(w for w in a.s.gui.widgets.values() if w.kind == "story")


def enter(a, title, ticks=200):
    """Scroll to a step (the browser sends its title) and let its animation finish."""
    a.s.dispatch(story_of(a)._id, "change", title)
    assert not a.errors(), a.errors()
    a.tick(ticks)


@pytest.mark.parametrize("name", STORIES)
def test_every_story_runs_each_step(name):
    d = folder(name)
    m = json.loads((d / name / "manifest.json").read_text())
    assert m["script"][-1] == "story.gy" and (d / name / m["script"][0]).exists()
    assert f'"{name}"' in (d / "index.html").read_text()
    a = App(name)
    steps = [t._state["title"] for t in story_of(a)._children]
    assert len(steps) >= 5
    for title in steps:
        enter(a, title)
        assert a.markdown()                       # every step's text evaluates


def test_giant_component_story_follows_the_mean_degree():
    a = App("ch11-giant-component-story")
    big = {}
    for title, c in (("start", 0.0), ("trees", 0.8), ("giant", 1.5), ("most", 3.0)):
        enter(a, title)
        assert a["st"]["c"] == pytest.approx(c)
        big[title] = a.ev("largest(st['c'])[0]")
    assert big["start"] == 1 and big["trees"] < 40 < big["giant"] < big["most"]
    outside = a["N"] - big["most"]
    assert a.ev("loners(3.0)") > outside / 2                     # "of the ... left outside, ... know nobody"
    enter(a, "why")
    assert a["mode"] == "Solving for S" and len(a["st"]["cob"]) > 5          # the staircase ran
    enter(a, "giant")                                                        # scrolling back up glides back
    assert a["st"]["c"] == pytest.approx(1.5) and a["mode"] == "Phase transition"


def test_small_world_story_adds_shortcuts_step_by_step():
    a = App("ch12-small-world-model-story")
    enter(a, "far")
    assert a.ev("len(rewired())") == 0 and a["st"].focus == 0
    ring = a.ev("far(0)")
    enter(a, "five")
    assert a.ev("len(rewired())") == 5 and a.ev("far(5)") < ring
    enter(a, "ten")
    C, L = a.ev("measures()")
    assert a.ev("len(rewired())") == 10
    assert 0.45 < L / a["L0"] < 0.6 and 0.7 < C / a["C0"] < 0.8      # the step: "about half", "about three quarters"
    enter(a, "random")
    assert a.ev("len(rewired())") == a["TOTAL"]
    enter(a, "one")                                                  # scrolling back takes shortcuts away
    assert a.ev("len(rewired())") == 1
