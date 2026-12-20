"""Edge marks: the edgemark field and its settings, edgeMarkBy, kind >> edgemark,
legends and the exports (the page draws them; these check what Python sends)."""
from guess import persist
from tests.test_small_batch import _s, ev


def rec(s, expr="g.edges[0]"):
    return s.edge_record(ev(s, expr))


def test_fields_go_in_the_record_only_when_set():
    s = _s()
    assert "mk" not in rec(s)
    assert s.run("g.edges[0].edgemark = 'ticks2'"), s.rec.of("error")
    assert rec(s)["mk"] == "ticks2" and "mt" not in rec(s) and "mc" not in rec(s)
    assert s.run("e = g.edges[0]\ne.markat = 0.8\ne.marksize = 2\ne.markcolor = red"), s.rec.of("error")
    r = rec(s)
    assert r["mt"] == 0.8 and r["mz"] == 2 and r["mc"] > 0
    assert not s.run("g.edges[0].edgemark = 'star'")            # not a mark
    assert s.run("undo()\nundo()") and "mt" not in rec(s)


def test_edge_mark_by_and_the_pipe():
    s = _s()
    assert s.run("addEdgeField('kind', 'STRING', 'bond')\nfor i, e in enumerate(g.edges): e.kind = ['bond', 'spring', 'rope'][i % 3]\n"
                 "edgeMarkBy(kind)"), s.rec.of("error")
    marks = {e.edgemark for e in s.graph._edges_list()}
    assert marks == {"dot", "square", "diamond"}                   # three values, no order: shapes
    assert s.run("freq.bin(3) >> edgemark"), s.rec.of("error")     # ordered: ticks, low to high
    assert {e.edgemark for e in s.graph._edges_list()} <= {"tick", "ticks2", "ticks3"}
    assert s.run("kind >> edgemark({'rope': 'arrow'})"), s.rec.of("error")
    assert all(e.edgemark == "arrow" for e in s.graph._edges_list() if e.kind == "rope")
    assert s.run("edgeMarkBy(kind, marks=['cross'])") and {e.edgemark for e in s.graph._edges_list()} == {"cross"}
    assert not s.run("edgeMarkBy(kind, marks=['star'])")
    assert not s.run("dept >> edgemark")                          # a node field


def test_legend_rows_carry_the_mark_and_save_load_keeps_it():
    s = _s()
    assert s.run("addEdgeField('kind', 'STRING', 'bond')\nfor i, e in enumerate(g.edges): e.kind = ['bond', 'spring'][i % 2]\n"
                 "kind >> edgemark\nkind >> color\nlg = legendFor(kind)"), s.rec.of("error")
    rows = [r for r in s.view.record()["legends"][0]["entries"] if r["k"] == "e"]
    assert len(rows) == 2 and {r["mk"] for r in rows} == {"dot", "square"}
    data = persist.serialize(s)
    t = _s()
    persist.load(t, data)
    assert {e.edgemark for e in t.graph._edges_list()} == {e.edgemark for e in s.graph._edges_list()}


def test_exports_draw_the_marks():
    s = _s()
    assert s.run("g.edges.edgemark = 'arrow'\ng.edges[0].edgemark = 'circle'"), s.rec.of("error")
    from guess import htmlexport, tikz
    data = htmlexport.page_data(s)
    assert set(data["marks"]) == {"arrow", "circle"} and data["edges"][0]["mk"]
    tex = tikz.write_tikz(s.graph, session=s)
    assert "decorations.markings" in tex and "mark=at position 0.5 with" in tex and "circle (" in tex
