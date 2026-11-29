"""Hull styles (stroke, connected blobs), undo and saving them, and hull linking."""
from guess.session import segment
from tests.test_linked_output import _s
from tests.test_persist import roundtrip


def test_stroke_and_connect_reach_the_renderer_and_survive_undo_and_saving():
    s = _s()
    assert s.run("h = encircle(dept == 'dept1', 'blob', connect=true, strokecolor=red, strokewidth=3)")
    r = s.ns["h"].record()
    assert r["sh"] == "blob" and r["join"] and r["sw"] == 3 and r["sc"] == 0xFF0000
    assert repr(s.ns["h"]).startswith("<connected blob")
    assert s.run("h.strokewidth = 0\nh.connect = false")
    assert s.ns["h"].record().get("sw") == 0 and "join" not in s.ns["h"].record()
    assert s.run("undo()")                                   # back to the styled blob
    assert s.ns["h"].strokewidth == 3 and s.ns["h"].connect
    t = roundtrip(s)
    (h2,) = t.view.hulls.values()
    assert (h2.shape, h2.connect, h2.strokewidth, h2.strokecolor) == ("blob", True, 3.0, "red")
    assert not s.run("h.thickness = 2")
    assert "strokewidth" in s.rec.of("error")[-1]["summary"]


def test_a_hull_links_to_itself_and_its_nodes():
    s = _s()
    assert s.run("h = encircle(dept == 'dept1')\nhs = encircleBy(dept)")
    h = s.ns["h"]
    seg = segment(h)
    assert seg["x"][0] == ["h", h._id] and {k for k, _ in seg["x"][1:]} == {"n"}
    assert len(seg["x"]) == 1 + len(h._nodes)
    p = s.peek("h")
    assert p["items"][0] == ["h", h._id] and len(p["items"]) == 1 + len(h._nodes)
    p = s.peek("hs")                                        # a list of hulls: every one of them
    assert sum(k == "h" for k, _ in p["items"]) == len(s.ns["hs"])


def test_a_set_encircles_itself_and_again_changes_that_shape():
    s = _s()
    assert s.run("h = (dept == 'dept3').encircle('blob')")
    h = s.ns["h"]
    assert h.shape == "blob" and h.rotate and h.padding == 10        # a new shape's defaults
    assert s.run("h2 = (dept == 'dept3').encircle(strokecolor=red)")
    assert s.ns["h2"] is h and len(s.view.hulls) == 1
    assert h.strokecolor == "red" and h.shape == "blob"              # only what was given changed
    assert s.run("(dept == 'dept3').encircle(visible=false)")
    assert not any(r["i"] == h._id for r in s.view.record()["hulls"])
    assert "hidden" in repr(h)
    assert s.run("h.visible = true")
    assert any(r["i"] == h._id for r in s.view.record()["hulls"])


def test_a_live_shape_follows_its_query():
    s = _s()
    assert s.run("h = encircle(\"dept == 'dept3'\", 'blob')")
    h = s.ns["h"]
    n0 = len(h._nodes)
    assert n0 == len([n for n in s.graph.nodes if n.dept == "dept3"])
    s.rec.clear()
    assert s.run("(dept == 'dept4').dept = 'dept3'")                # more nodes match now
    rec = next(r for r in s.rec.of("overlay")[-1]["hulls"] if r["i"] == h._id)   # sent to the page
    assert len(rec["nodes"]) > n0
    assert s.run("encircle(\"dept == 'dept3'\", strokewidth=4)") and len(s.view.hulls) == 1
    t = roundtrip(s)
    (h2,) = t.view.hulls.values()
    assert h2.query == "dept == 'dept3'" and h2.strokewidth == 4
    assert not s.run("encircle('highest(degree, 3)')")              # a call isn't live-able
    assert "plain query" in s.rec.of("error")[-1]["summary"]


def test_default_colours_let_the_page_pick_their_opacity():
    s = _s()
    assert s.run("a = encircle(dept == 'dept1')\nb = encircle(dept == 'dept2', color='255,0,0,40')")
    assert s.ns["a"].record().get("auto") and "auto" not in s.ns["b"].record()
    assert s.run("c = encircleBy(dept)")
    assert all(h.record().get("auto") for h in s.ns["c"])
    assert s.run("a.color = blue")                       # the user's colour: used as given
    assert "auto" not in s.ns["a"].record()
    assert s.run("undo()") and s.ns["a"].record().get("auto")
