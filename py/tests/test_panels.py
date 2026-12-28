"""Help index, panel data, styles, table(), structured errors."""
from tests.test_gython import ev, s  # noqa: F401  (fixture)


def errors(sess):
    return [m for m in sess.rec.of("error")]


def test_help_index_and_examples_run(s):
    h = s.help_index()
    names = {c["name"] for c in h["commands"]}
    assert {"colorize", "forceAtlas2Layout", "undo", "labelBy", "table"} <= names
    assert all(c["group"] in h["groups"] for c in h["commands"])
    assert len(h["examples"]) > 40


def test_curated_examples_compile(s):
    from guess import compiler
    from guess.helpdata import examples
    for e in examples():
        compiler.compile_gython(e["code"], is_protected=s.is_protected)   # no syntax errors


def test_errors_have_summary_line_and_suggestion(s):
    s.rec.clear()
    s.run("a1 = 1\ncolorize(dpet)")
    (e,) = errors(s)
    assert e["line"] == 2 and "did you mean 'dept'" in e["summary"]
    s.rec.clear()
    s.run("bob.colr")
    assert "did you mean 'color'" in errors(s)[0]["summary"]
    s.rec.clear()
    s.run("for n in g.nodes\n    pass")
    e = errors(s)[0]
    assert e["line"] == 1 and e["summary"].startswith("Syntax error")


def test_errors_in_plain_words(s):
    cases = {"foo + 1": "Unknown name 'foo'", "showLegend(dept)": "Unknown name 'showLegend' — did you mean 'legendFor'?",
             "addLegend": "did you mean 'legendFor'", "1/0": "division by zero", "{}['a']": "No key 'a'",
             "int('x')": "invalid literal"}
    for code, says in cases.items():
        s.rec.clear()
        s.run(code)
        (e,) = errors(s)
        assert says in e["summary"] and "Error" not in e["summary"], e["summary"]
        assert "Error" in e["text"]          # the type and traceback stay behind "details"


def test_describe_marks_defaults_and_shows_booleans(s):
    d = s.describe("n", s.graph.nodes[0]._id)
    rows = dict(d["rows"])
    assert rows["visible"] == "true" and rows["fixed"] == "false"
    assert "fixed" in d["same"] and "x" not in d["same"]


def test_table_and_field_data(s):
    t = s.panel_data("table", "n")
    names = [f["name"] for f in t["fields"]]
    assert "dept" in names and "indegree" in names
    assert {r[1] for r in t["rows"]} == {"bob", "alice", "jane", "al_x"}
    assert not next(f for f in t["fields"] if f["name"] == "indegree")["editable"]
    e = s.panel_data("table", "e", [ev(s, "g.edges")[0]._id])
    assert len(e["rows"]) == 1
    info = {f["name"]: f for f in s.panel_data("fields", "e")}
    assert info["freq"]["numeric"] and info["freq"]["max"] == 30 and sum(info["freq"]["hist"]) == 4
    dept = next(f for f in s.panel_data("fields", "n") if f["name"] == "dept")
    assert not dept["numeric"] and dept["values"] == [["IT", 2], ["Sales", 2]]


def test_label_shape_legend_and_styles(s, tmp_path):
    assert s.run("labelBy(dept)")
    assert ev(s, "(bob.label, bob.labelvisible)") == ("IT", True)
    assert s.run("shapeBy(dept)")
    assert {ev(s, "bob.style"), ev(s, "jane.style")} == {2, 11}      # circle, then triangle
    s.rec.clear()
    assert s.run("colorize(dept); legendFor(dept)")
    assert [e["t"] for e in s.view.legends[max(s.view.legends)]._entries] == ["IT", "Sales"]
    assert s.run("colorBy(freq, white, red); legendFor(freq)")
    assert s.run("defineStyle('red', ['g.nodes.color = red', 'labelBy(jobfunc)'])")
    assert s.run("g.nodes.color = blue")
    assert s.run("applyStyle('red')")
    assert ev(s, "bob.color") == "red" and ev(s, "bob.label") == "Manager"
    s.run("undo()")
    assert ev(s, "bob.color") == "blue"
    assert s.view.record()["styles"] == ["red"]
    from tests.test_persist import roundtrip
    assert roundtrip(s).view.styles == {"red": ["g.nodes.color = red", "labelBy(jobfunc)"]}
    assert not s.run("applyStyle('nope')")
    assert s.run("removeStyle('red')") and s.view.styles == {}


def test_table_command_and_help_message(s):
    s.rec.clear()
    s.run("table(dept == 'IT')")
    assert s.rec.of("table")[-1] == {"type": "table", "kind": "n", "ids": [ev(s, "bob")._id, ev(s, "alice")._id]}
    s.rec.clear()
    s.run("table(g.edges)")
    assert s.rec.of("table")[-1]["kind"] == "e" and s.rec.of("table")[-1]["ids"] is None
    s.rec.clear()
    s.run("help(colorize)")
    assert s.rec.of("help")[-1]["topic"] == "colorize"
    s.rec.clear()
    s.run('help("makeWattsStrogatz")')                               # a quoted name: the command, not str
    assert s.rec.of("help")[-1]["topic"] == "makeWattsStrogatz"
    assert not s.run('help("noSuchCommand")')


def test_field_value_output_links_elements_with_that_value(s):
    s.rec.clear()
    assert s.run("bob.dept")
    (out,) = s.rec.of("out")
    (seg,) = out["segs"]
    assert seg["g"] == ["'IT'"] and seg["q"] == "dept == 'IT'"
    assert {i for _k, i in seg["x"]} == set(ev(s, "[n._id for n in (dept == 'IT')]"))
    assert s.ns["_"] == "IT"
    s.rec.clear()
    assert s.run("g.nodes.dept")                                     # many elements: plain display
    assert "q" not in s.rec.of("out")[0]["segs"][0]
    s.rec.clear()
    assert s.run("bob.dept.lower()")                                 # a call: plain
    assert s.rec.of("out")[0]["segs"] == ["'it'"]


def test_legend_and_gradient_legend_take_a_field(s):
    assert s.run("colorize(dept); lg = Legend(dept)")
    lg = s.ns["lg"]
    assert lg._auto["field"] == "dept" and [e["t"] for e in lg._entries] == ["IT", "Sales"]
    assert s.run("colorBy(freq, white, red); gl = GradientLegend(freq)")
    gl = s.ns["gl"]
    assert gl._ramp and gl._ramp["title"] == "freq" and not gl._entries
    vals = ev(s, "g.edges.freq")
    assert (gl._ramp["min"], gl._ramp["max"]) == (min(vals), max(vals))
    assert s.run("colorBy(freq, white, blue)")                      # follows the colors
    assert s.ns["gl"]._ramp["to"] == 0x0000FF
    assert s.run("GradientLegend(freq, 'Frequency')")
    assert max(s.view.legends.values(), key=lambda x: x._id)._ramp["title"] == "Frequency"
    assert not s.run("GradientLegend(dept)")                        # not numeric
    assert s.run("GradientLegend(white, red, 0, 10)")               # the old form still works


def test_node_styles_by_name(s):
    assert s.run("bob.style = 'triangle'")
    assert ev(s, "bob.style") == 11 and ev(s, "bob.style == 'triangle'")
    assert repr(ev(s, "bob.style")) == "'triangle'" and str(ev(s, "bob.style")) == "triangle"
    assert s.run("g.nodes.style = 'Polygon 7'") and ev(s, "bob.style") == 107
    assert repr(ev(s, "bob.style")) == "'heptagon'"
    assert s.run("bob.style = 12") and ev(s, "len(style == 'diamond')") == 1
    assert s.run("jane.style = 5") and repr(ev(s, "jane.style")) == "5"     # unnamed numbers print as numbers
    s.rec.clear()
    assert not s.run("bob.style = 'trianlge'")
    assert "did you mean 'triangle'" in s.rec.of("error")[0]["summary"]


def test_describe_shows_one_degree_for_undirected_graphs():
    from tests.test_linked_output import _s
    s = _s()
    n = s.graph._nodes_list()[0]
    names = [r[0] for r in s.describe("n", n._id)["rows"]]
    assert "degree" in names and not {"indegree", "outdegree", "totaldegree"} & set(names)
    assert s.run("addDirectedEdge(g.nodes[0], g.nodes[1])")
    names = [r[0] for r in s.describe("n", n._id)["rows"]]
    assert {"indegree", "outdegree", "degree"} <= set(names) and "totaldegree" not in names   # degree is totaldegree


def test_describe_lists_data_then_calculated_then_look():
    from tests.test_linked_output import _s
    from tests.test_persist import roundtrip
    s = _s()
    assert s.run("louvainClusters()\nn0 = g.nodes[0]\nn0.betweenness\naddNodeField('note', str, '')")
    n = s.ns["n0"]
    names = [r[0] for r in s.describe("n", n._id)["rows"]]
    at = names.index
    assert at("dept") < at("note") < at("degree") and at("louvain_class") < at("color")
    assert at("dept") < at("louvain_class") and at("betweenness") < at("color")
    t = roundtrip(s)
    assert t.graph.node_schema["louvain_class"].derived and not t.graph.node_schema["note"].derived


def test_the_directed_edge_count_follows_every_change():
    from tests.test_linked_output import _s
    from tests.test_persist import roundtrip
    s = _s()
    g = s.graph
    count = lambda gr: sum(e._directed for e in gr._edges.values())      # noqa: E731
    assert s.run("e1 = addDirectedEdge(g.nodes[0], g.nodes[1])\ne2 = addDirectedEdge(g.nodes[2], g.nodes[3])")
    assert g._n_directed == count(g) == 2
    assert s.run("remove(e1)") and g._n_directed == count(g) == 1
    assert s.run("undo()") and g._n_directed == count(g) == 2          # restored
    assert s.run("remove(g.nodes[0])") and g._n_directed == count(g)    # with a node's edges
    assert s.run("undo()\nundo()") and g._n_directed == count(g) == 0
    assert s.run("addDirectedEdge(g.nodes[0], g.nodes[1])")
    t = roundtrip(s)
    assert t.graph._n_directed == count(t.graph) == 1
    assert s.run("newGraph('empty')") and s.graph._n_directed == count(s.graph) == 0
