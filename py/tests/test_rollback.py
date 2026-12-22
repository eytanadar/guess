"""A console cell that fails is undone, as if it never ran; one that is stopped keeps its work."""
from tests.test_small_batch import SAMPLE, _s as _plain, ev

OTHER = SAMPLE.parent / "adamic-glance.gdf"


def _s():
    s = _plain()
    s.cell = lambda code: (setattr(s, "current_cell", 1), s.run(code))[1]
    return s


def test_a_failed_command_leaves_no_trace():
    s = _s()
    n0, c0, undo0 = len(s.graph.nodes), s.graph.nodes[0].color, len(s.undo_stack)
    s.run("k = 1")
    ok = s.cell("g.nodes.color = red\naddNode('zz')\nk = 5\ndef f(): pass\n"
               "addNodeField('span', INTEGER, 0)\nsaveState('s1')\ncurvedEdges(true)\nnosuchCommand()")
    assert not ok and "nosuchCommand" in s.rec.of("error")[-1]["text"]
    assert len(s.graph.nodes) == n0 and s.graph.nodes[0].color == c0
    assert "span" not in s.graph.node_schema and "s1" not in s.graph.states and s.view.curvature == 0
    assert ev(s, "k") == 1 and "f" not in s.ns and "zz" not in s.ns
    assert len(s.undo_stack) == undo0 + 0          # k = 1 changed nothing undo keeps; the failure added nothing
    assert "nosuchCommand" not in "\n".join(s.executed)


def test_a_failed_command_that_loads_a_graph_keeps_the_old_one():
    s = _s()
    n0 = len(s.graph.nodes)
    assert OTHER.exists() and n0 != 40
    assert not s.cell(f"makeFromGDF({str(OTHER)!r})\nnosuchCommand()")
    assert len(s.graph.nodes) == n0


def test_a_stopped_command_keeps_what_it_did():
    s = _s()
    c0 = s.graph.nodes[0].color
    assert not s.cell("g.nodes.color = red\nraise KeyboardInterrupt")
    assert s.graph.nodes[0].color != c0
    assert s.run("undo()") and s.graph.nodes[0].color == c0


def test_a_failed_script_outside_the_console_keeps_what_ran():
    s = _s()
    c0 = s.graph.nodes[0].color
    assert not s.run("g.nodes.color = red\nnosuchCommand()")
    assert s.graph.nodes[0].color != c0


def test_a_failed_cell_takes_down_the_panels_charts_timers_and_events_it_set_up():
    s = _s()
    s.cell("plotHistogram(degree)")             # one from before stays
    kept = [m["id"] for m in s.rec.of("chart")]
    s.rec.clear()
    ok = s.cell('plotHistogram(degree)\nplotHistogram(betweenness)\nsummary = Label("")\n'
                'ui.dock(Panel("P", summary, position="bottom"))\n'
                'graphevents.clickNode = lambda n: None\nevery(5, lambda: None)\n'
                'g.nodes.color = "215,asf215,215"')
    assert not ok
    opened = [m["id"] for m in s.rec.of("chart") if m["id"] not in kept]   # degree's was up already: it stays
    closed = [m["id"] for m in s.rec.of("ui") if m.get("op") == "close"]
    assert opened and set(opened) <= set(closed) and not set(kept) & set(closed)
    assert not s.gui.docked and not s.gui.timers and s.gui.events.clickNode is None
    assert len(closed) == len(opened) + 1        # the charts and the panel
