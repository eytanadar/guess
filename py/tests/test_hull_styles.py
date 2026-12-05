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


def test_a_hull_label_reaches_the_renderer_and_survives_undo_and_saving():
    s = _s()
    assert s.run("h = encircle(dept == 'dept1', label='Sales', labelpos='bottom', labelshape='box', "
                 "labelsize=1.5, labelcolor=red, labeloutline=false)")
    r = s.ns["h"].record()
    assert (r["lb"], r["lp"], r["lsh"], r["lz"], r["lc"], r["lo"]) == ("Sales", "bottom", "box", 1.5, 0xFF0000, False)
    assert repr(s.ns["h"]) == "<turned ellipse %d 'Sales': %d nodes>" % (s.ns["h"]._id, len(s.ns["h"]._nodes))
    assert s.run("h.labelvisible = false")
    assert "lb" not in s.ns["h"].record()                     # hidden: nothing to draw
    assert s.run("undo()") and s.ns["h"].record()["lb"] == "Sales"
    (h2,) = roundtrip(s).view.hulls.values()
    assert (h2.label, h2.labelpos, h2.labelshape, h2.labelsize) == ("Sales", "bottom", "box", 1.5)
    for bad in ("h.labelpos = 'sideways'", "h.labelshape = 'star'", "h.labelsize = 0"):
        assert not s.run(bad)
    # a default label is drawn above the shape, with a halo and no background
    assert s.run("h2 = encircle(dept == 'dept2', label='Ops')")
    r2 = s.ns["h2"].record()
    assert r2["lb"] == "Ops" and not {"lp", "lsh", "lz", "lc", "lo"} & set(r2)


def test_encircle_by_names_each_shape_after_its_group():
    s = _s()
    assert s.run("hs = encircleBy(dept, label=true)")
    assert all(h.label == h._nodes[0].dept for h in s.ns["hs"])
    assert s.run("hs = encircleBy(dept, label='Dept {}')")             # the same shapes, relabelled
    assert all(h.label == "Dept " + h._nodes[0].dept for h in s.ns["hs"])


def test_a_hull_by_its_number_as_the_right_click_menu_uses():
    s = _s()
    assert s.run("h = encircle(dept == 'dept1')")
    n = s.ns["h"]._id
    assert s.run(f"getConvexHull({n}).label = 'Ops'") and s.ns["h"].label == "Ops"
    assert s.run(f"getConvexHull({n}).label = None") and "lb" not in s.ns["h"].record()
    assert s.run(f"removeConvexHull({n})") and not s.view.hulls
    assert s.run("undo()") and n in s.view.hulls
    assert not s.run("removeConvexHull(999)") and not s.run("getConvexHull(999)")


def test_setting_on_a_list_of_shapes_sets_each():
    s = _s()
    assert s.run("hs = encircleBy(dept, label=true)\nhs.labelsize = 10\ngetConvexHulls().padding = 12")
    hs = s.ns["hs"]
    assert hs and all(h.labelsize == 10 and h.padding == 12 for h in hs)
    assert not s.run("hs.nosuch = 1")


def test_one_undo_reverses_a_setting_on_every_shape():
    s = _s()
    assert s.run("hs = encircleBy(dept)")
    assert s.run("hs.labelsize = 1.5")
    assert s.run("undo()")
    assert all(h.labelsize == 1 for h in s.ns["hs"])


def test_encircleBy_follows_its_field():
    s = _s()
    assert s.run("hs = encircleBy(dept, label=true)")
    n = len(s.view.hulls)
    assert s.run("g.nodes[0].dept = 'fresh'\ng.nodes[1].dept = 'fresh'")       # a new group gets a shape
    assert len(s.view.hulls) == n + 1 and "fresh" in [h.label for h in s.view.hulls.values()]
    assert s.run("g.nodes[1].dept = g.nodes[2].dept")                          # too small now: its shape goes
    assert len(s.view.hulls) == n
    assert s.run("removeConvexHull(getConvexHulls()[0])\nnoop = 1")            # a removed one stays removed
    assert s.run("noop = 2") and len(s.view.hulls) == n - 1
    t = roundtrip(s)
    assert len(t.view.hulls) == n - 1 and t.view.hull_groups[0]["field"] == "dept"
    assert s.run("removeConvexHulls()") and not s.view.hull_groups


def test_a_dragged_label_is_pinned_until_a_side_is_chosen():
    s = _s()
    assert s.run("h = encircle(dept == 'dept1', label='One')\nh.labelat = (10, -20)")
    assert s.ns["h"].record()["la"] == [10.0, -20.0]
    t = roundtrip(s)
    assert next(iter(t.view.hulls.values())).labelat == (10.0, -20.0)
    assert s.run("h.labelpos = 'top'") and s.ns["h"].labelat is None and "la" not in s.ns["h"].record()


def test_drawings_pin_to_nodes_and_can_be_changed():
    s = _s()
    assert s.run("a = g.nodes[0]\nd = drawText(a, 'hub')\nd.text = 'HUB'\nd.color = red\nd.size = 20\nd.move(1, 2)")
    d = s.ns["d"]
    rec = d._rec()
    assert rec["on"] == ["n", s.ns["a"]._id] and rec["t"] == "HUB" and rec["s"] == 20 and rec["x"] == 1
    assert repr(d).startswith("<drawing") and "on node" in repr(d)
    assert s.run(f"getDrawing({d._id}).text = 'x'") and d.text == "x"
    assert not s.run("d.fill = red")                                          # not a setting text has
    assert "no setting 'fill'" in s.rec.of("error")[-1]["summary"]
    assert s.run("e = drawLine(0, 0, 10, 0, arrow=true, on=encircle(dept == 'dept1'))")
    t = roundtrip(s)
    ons = [x.get("on") for x in t.view.drawings]
    assert ons[0][0] == "n" and t.graph._node_ids[ons[0][1]].name == s.ns["a"].name
    assert ons[1][0] == "h" and ons[1][1] in t.view.hulls
    assert not s.run("getDrawing(9999)")


def test_a_note_on_an_edge_is_pinned_to_it():
    s = _s()
    assert s.run("ed = g.edges[0]\nd = drawText(ed, 'busy link')")
    rec = s.ns["d"]._rec()
    assert rec["on"] == ["e", s.ns["ed"]._id] and rec["y"] < 0 and "on edge" in repr(s.ns["d"])
    t = roundtrip(s)
    (on,) = [x["on"] for x in t.view.drawings]
    e = t.graph._edges[on[1]]
    assert on[0] == "e" and {e._n1._name, e._n2._name} == {s.ns["ed"]._n1._name, s.ns["ed"]._n2._name}
