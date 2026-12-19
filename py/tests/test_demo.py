"""demo(): every step of the tour runs, in order, on the sample graph."""
from pathlib import Path

import pytest

from guess import Session
from guess.demo import LEVELS, STEPS
from tests.test_gython import Recorder

SAMPLE = Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf"


def test_every_step_runs_in_order(tmp_path, monkeypatch):
    pytest.importorskip("altair")                    # the Altair step
    (tmp_path / "sample.gdf").write_bytes(SAMPLE.read_bytes())
    monkeypatch.chdir(tmp_path)
    rec = Recorder()
    s = Session(rec)
    assert s.run("demo()") and rec.of("demo")[-1]["at"] is None      # resumes where the browser left it
    assert len(s.graph.nodes) == 402
    for i, step in enumerate(STEPS):
        assert s.run("tourReset()"), (i, rec.of("error")[-1:])         # the tour runs this before each step
        assert len(s.graph.nodes) == 402                               # the removed department is back
        assert s.run(step["code"]), (i + 1, step["title"], rec.of("error")[-1:])
        if step.get("task"):
            assert not s.tour_check(i), step["task"]                    # the step itself doesn't do the task
            assert s.run(step["task"]["answer"]) and s.tour_check(i), step["task"]
    assert s.run("tourReset()") and s.graph.getNodeByName("v73").color == s.graph.getNodeByName("v2").color


def test_tour_leaves_your_own_graph_alone(tmp_path, monkeypatch):
    (tmp_path / "sample.gdf").write_bytes(SAMPLE.read_bytes())
    monkeypatch.chdir(tmp_path)
    s = Session(Recorder())
    assert s.run("addNode('mine')") and s.run("demo()")
    assert len(s.graph.nodes) == 402 and len(s.ns["graphNames"]()) == 2


def test_steps_go_from_basic_to_advanced_and_demo_jumps(tmp_path, monkeypatch):
    (tmp_path / "sample.gdf").write_bytes(SAMPLE.read_bytes())
    monkeypatch.chdir(tmp_path)
    levels = [s["level"] for s in STEPS]
    assert levels == sorted(levels, key=LEVELS.index) and set(levels) == set(LEVELS)
    for s in STEPS:
        assert s["title"] and s["text"] and s["code"] and s["notice"]
    rec = Recorder()
    s = Session(rec)
    assert s.run("demo(1)") and rec.of("demo")[-1]["at"] == 0
    assert s.run("demo('advanced')") and STEPS[rec.of("demo")[-1]["at"]]["level"] == "Advanced"
    assert s.run("demo(9)") and rec.of("demo")[-1]["at"] == 8
    assert not s.run("demo(99)") and not s.run("demo('expert')")
