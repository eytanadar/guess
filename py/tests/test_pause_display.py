"""pauseDisplay(): nothing goes to the page while paused; resuming sends it all once."""
from tests.test_small_batch import _s, ev


def test_paused_layouts_send_nothing_until_resumed():
    s = _s()
    assert s.run("pauseDisplay()"), s.rec.of("error")
    n0 = len(s.rec.msgs)
    assert s.run("frLayout()\ncolorize(degree)\ng.nodes.size = 9\ncenter()"), s.rec.of("error")
    kinds = {m["type"] for m in s.rec.msgs[n0:]}
    assert not kinds & {"patch", "scene", "center"}, kinds                # the page heard nothing
    x = ev(s, "g.nodes[0].x")
    assert s.run("pauseDisplay(false)"), s.rec.of("error")
    after = s.rec.msgs[n0:]
    scenes = [m for m in after if m["type"] == "scene"]
    assert len(scenes) == 1                                               # everything, in one go
    rec = next(r for r in scenes[0]["nodes"] if r["name"] == "v1")
    assert rec["x"] == x and rec["w"] == 9
    assert after[-1]["type"] == "center"                                  # the fit the layout asked for
    assert [m["on"] for m in after if m["type"] == "displayPaused"] == [False]


def test_a_graph_loaded_while_paused_arrives_on_resume():
    s = _s()
    assert s.run("pauseDisplay()\nmakeSample('karate')"), s.rec.of("error")
    n0 = len(s.rec.msgs)
    assert s.run("pauseDisplay(false)")
    scene = [m for m in s.rec.msgs[n0:] if m["type"] == "scene"]
    assert scene and len(scene[0]["nodes"]) == 34
