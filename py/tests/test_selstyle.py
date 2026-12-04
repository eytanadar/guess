from tests.test_gython import ev
from tests.test_small_batch import _s


def test_selection_style_is_display_only_undoable_and_saved():
    s = _s()
    assert s.run("selectionStyle(color=orange, width=3, dim=true, hideLabels=true)")
    st = s.rec.of("overlay")[-1]["selStyle"]
    assert st["width"] == 3 and st["dim"] == 0.15 and st["hideLabels"] is True and isinstance(st["color"], int)
    assert s.run("selectionStyle(dim=0.4)")
    assert s.view.sel_style["dim"] == 0.4 and s.view.sel_style["width"] == 3       # the rest kept
    assert not s.run("selectionStyle(dim=2)")
    from tests.test_persist import roundtrip
    assert roundtrip(s).view.sel_style["dim"] == 0.4
    assert s.run("undo()") and s.view.sel_style["dim"] == 0.15
    assert s.run("selectionStyle()") and s.view.sel_style is None


def test_on_select_runs_and_puts_back():
    s = _s()
    assert s.run("def look(sel, rest):\n    sel.color = red\n    rest.labelvisible = false\n"
                 "g.nodes.labelvisible = true\nonSelect(look)")
    colours = ev(s, "{n.name: n.color for n in g.nodes}")
    first, second = ev(s, "[n.name for n in g.nodes][:2]")
    s.set_selection([s.graph.nodes[0]._id])
    assert ev(s, f"{first}.color") == ev(s, "red") and ev(s, f"{second}.labelvisible") is False
    s.set_selection([s.graph.nodes[1]._id])                                       # the old highlight goes back
    assert ev(s, f"{first}.color") == colours[first] and ev(s, f"{first}.labelvisible") is False
    assert ev(s, f"{second}.color") == ev(s, "red") and ev(s, f"{second}.labelvisible") is True
    assert s.run(f"{second}.size = 40")                                            # untouched by the hook: kept
    s.set_selection([])
    assert ev(s, "{n.name: n.color for n in g.nodes}") == colours and all(ev(s, "[n.labelvisible for n in g.nodes]"))
    assert ev(s, f"{second}.size") == 40
    s.set_selection([s.graph.nodes[0]._id])
    assert s.run("onSelect()")                                                     # stops and puts back
    assert ev(s, "{n.name: n.color for n in g.nodes}") == colours
    assert not s.run("onSelect(3)")


def test_on_select_error_is_reported():
    s = _s()
    assert s.run("def bad(sel, rest):\n    sel.color = red\n    1 / 0\nonSelect(bad)")
    s.set_selection([s.graph.nodes[0]._id])
    assert any("onSelect: ZeroDivisionError" in e["text"] for e in s.rec.of("error"))
    s.set_selection([])
    assert ev(s, f"{s.graph.nodes[0].name}.color") != ev(s, "red")                # its part-done change undone too


def test_hover_style():
    s = _s()
    assert s.run("hoverStyle(color=yellow, dim=true, neighbors=false)")
    st = s.rec.of("overlay")[-1]["hoverStyle"]
    assert st["dim"] == 0.15 and st["neighbors"] is False and isinstance(st["color"], int)
    assert s.run("hoverStyle(width=4)") and s.view.hover_style["dim"] == 0.15
    assert not s.run("hoverStyle(dim=-1)")
    from tests.test_persist import roundtrip
    assert roundtrip(s).view.hover_style["width"] == 4
    assert s.run("hoverStyle()") and s.view.hover_style is None
