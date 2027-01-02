"""field >> channel (py/guess/channels.py): a field shown on color, size, shape,
width or label size, with the same options everywhere."""
import pathlib

from guess import Session
from guess.colors import to_rgba_int

SAMPLE = pathlib.Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf"


def session():
    errors = []
    s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    s.errors = errors
    assert s.run(f"makeFromGDF({str(SAMPLE)!r})")
    return s


def ok(s, code):
    s.errors.clear()
    assert s.run(code), s.errors
    return s.ns.get("m")


def fails(s, code, says):
    s.errors.clear()
    assert not s.run(code), code
    assert says in s.errors[-1]["summary"], s.errors[-1]["summary"]


def test_channels_style_like_the_commands():
    s = session()
    ok(s, "m = dept >> color")
    assert repr(s.ns["m"]) == "<dept → color>"
    assert len({n.color for n in s.graph.nodes}) > 10
    ok(s, "m = betweenness >> size(5, 40)")
    sizes = [n.width for n in s.graph.nodes]
    assert min(sizes) == 5 and max(sizes) == 40
    ok(s, "m = betweenness >> size(start=2, end=20)")
    assert max(n.width for n in s.graph.nodes) == 20
    ok(s, "degree >> color(white, red)")                     # numbers: in proportion, as colorBy
    top = max(s.graph.nodes, key=lambda n: n.degree)
    assert to_rgba_int(top.color)[0] == 0xFF0000
    ok(s, "colorBy(degree, white, red)\nbefore = [n.color for n in g.nodes]\ndegree >> color(white, red)")
    assert [n.color for n in s.graph.nodes] == s.ns["before"]
    ok(s, "colorBy(degree, 'RdBu', midpoint=3)\nbefore = [n.color for n in g.nodes]\ndegree >> color(palette='RdBu', midpoint=3)")
    assert [n.color for n in s.graph.nodes] == s.ns["before"]
    ok(s, "colorize(dept, 'Set2')\nbefore = [n.color for n in g.nodes]\ndept >> color(palette='Set2')")
    assert [n.color for n in s.graph.nodes] == s.ns["before"]
    ok(s, "dept >> color(white, red)")                       # text: one color per value, in order
    assert len({n.color for n in s.graph.nodes}) > 10
    ok(s, "dept >> shape(order='value')")
    assert len({n.style for n in s.graph.nodes}) > 1
    ok(s, "m = freq >> width(1, 8)")
    assert repr(s.ns["m"]) == "<freq → width>" and max(e.width for e in s.graph.edges) == 8
    ok(s, "freq >> Edge.color")
    assert len({e.color for e in s.graph.edges}) > 1
    ok(s, "degree >> labelsize(end=2)")
    assert max(n.labelsize for n in s.graph.nodes) == 2
    ok(s, "degree >> Node.size")


def test_legends_follow_the_channel():
    s = session()
    ok(s, "dept >> color\nm = betweenness >> size(legend=true)")
    lg = s.ns["m"]._legend
    assert lg is not None and all("z" in e for e in lg._entries)
    ok(s, "m = degree >> size\nl = m.legend()")
    assert all("z" in e for e in s.ns["l"]._entries)
    ok(s, "l2 = legendFor(betweenness)")                # betweenness lost size to degree: colors
    assert s.ns["l2"]._auto.get("enc") is None


def test_mistakes_say_what_to_do():
    s = session()
    fails(s, "dept == 'dept1' >> color", "not a query")
    fails(s, "(dept == 'dept1') >> color", "set its field")
    fails(s, "degree >> Edge.width", "needs an edge field")
    fails(s, "freq >> shape", "edges have no shapes")
    fails(s, "freq >> height", "not a height")
    fails(s, "degree >> labelcolor", "isn't a channel")
    fails(s, "freq >> x", "positions are for node fields")
    fails(s, "degree >> x(gap=3)", "takes length=")
    fails(s, "degree >> size(1, 2, 3)", "smallest and largest")
    fails(s, "degree >> size(palette='Set2')", "not palette")
    fails(s, "degree >> color(red, start=blue)", "not both")
    fails(s, "dept >> color(midpoint=0)", "midpoint= is for numbers")
    fails(s, "degree >> color(red)", "two colors")
    fails(s, "size = 3\ndegree >> size", "use Node.size")
    ok(s, "degree >> Node.size")                         # the long form still works


def test_formats_still_pipe():
    s = session()
    ok(s, "louvainClusters() >> table")
    ok(s, "k = 1 | 16 >> 2\nj = 32 >> 2")                 # numbers still shift
    assert s.ns["k"] == 5 and s.ns["j"] == 8


def test_clusters_pipe_through_their_field_and_steps_chain():
    s = session()
    shown = []
    s.emit = (lambda emit: lambda m: (shown.append(m), emit(m)))(s.emit)
    ok(s, "m = louvainClusters() >> table >> color")
    assert repr(s.ns["m"]) == "<louvain_class → color>"
    assert any("tbl" in str(m.get("segs")) for m in shown if m["type"] == "out")   # the table was shown on the way
    by = {}
    for n in s.graph.nodes:
        by.setdefault(n.louvain_class, set()).add(n.color)
    assert all(len(c) == 1 for c in by.values()) and len({next(iter(c)) for c in by.values()}) > 10
    ok(s, "m = dept >> color >> shape")
    assert repr(s.ns["m"]) == "<dept → shape>" and len({n.style for n in s.graph.nodes}) > 1
    ok(s, "m = betweenness >> size >> legend")
    assert s.ns["m"]._legend is not None
    ok(s, "l = louvainClusters() >> legend('communities')")
    fails(s, "louvainClusters() >> size", "no order to size by")
    fails(s, "cliquePercolationClusters(3) >> color", "overlap")
    fails(s, "legend(dept)", "legendFor(dept)")


def test_a_dictionary_sets_chosen_values_and_leaves_the_rest():
    s = session()
    ok(s, "dept >> color")
    ok(s, 'dept >> color({"dept1": red, "dept2": "#00ff00"})')
    assert {to_rgba_int(n.color) for n in s.graph._nodes_list() if n.dept == "dept1"} == {to_rgba_int("red")}
    assert {to_rgba_int(n.color) for n in s.graph._nodes_list() if n.dept == "dept2"} == {to_rgba_int("#00ff00")}
    other = next(n for n in s.graph._nodes_list() if n.dept not in ("dept1", "dept2"))
    assert to_rgba_int(other.color) != to_rgba_int("red")          # unlisted values keep their colors
    ok(s, 'dept >> size({"dept1": 40})\ndept >> shape({"dept1": "triangle"})\ndept >> labelsize({"dept1": 2})')
    n1 = next(n for n in s.graph._nodes_list() if n.dept == "dept1")
    assert (n1.size, n1.style, n1.labelsize) == (40, "triangle", 2)
    ok(s, "freq >> width({1: 5})")                                   # edges: keys match numbers…
    assert {e.width for e in s.graph._edges.values() if e.freq == 1} == {5}
    ok(s, "addNodeField('cls', INTEGER, 0)\nv1.cls = 7\ncls >> color({'7': blue})")   # …or their text
    assert to_rgba_int(s.ns["v1"].color) == to_rgba_int("blue")
    assert s.graph.encodings[("node", "cls")] == ["color"]          # legendFor(cls) knows what it drives
    fails(s, 'dept >> color({"dept1": red}, palette="Set2")', "takes no other values or options")
    ok(s, 'dept >> colorize({"dept1": blue})\ncolorize(dept, {"dept2": yellow})')   # colorize takes the same dictionary
    assert to_rgba_int(n1.color) == to_rgba_int("blue")
    assert {to_rgba_int(n.color) for n in s.graph._nodes_list() if n.dept == "dept2"} == {to_rgba_int("yellow")}
    s.out = []
    s2 = Session(lambda m: s.out.append(m))
    assert s2.run(f"makeFromGDF({str(SAMPLE)!r})\ndept >> color({{'dept1': red}})")
    assert any("warning: 20 values of dept not in the mapping, left unchanged" in m.get("text", "") for m in s.out)
    fails(s, 'dept >> color({"dept1": "notacolor"})', "invalid color")


def test_palettes_of_your_own():
    s = session()
    colors = lambda: {n.color for n in s.graph._nodes_list()}
    ok(s, 'addPalette("test-many", distinctColors(30))\ndept >> color(palette="test-many")')
    assert colors() <= set(s.ns["distinctColors"](30)) and len(colors()) == 21
    ok(s, "colorize(dept, 'test-many')")
    assert len(colors()) == 21
    ok(s, "dept >> color(palette=distinctColors(30))")              # a list works directly
    assert len(colors()) == 21
    ok(s, "dept >> color(palette=[red, blue])")                     # fewer colors than values: they repeat
    assert len(colors()) == 2
    ok(s, "addPalette('test-ramp', [white, red], kind='sequential')\nfreq >> color(palette='test-ramp')")
    fails(s, "addColorScale('viridis', [red])", "built-in palette")   # the old name still works
    fails(s, "addColorScale('test-bad', [1, 2, 3])", "list of colors")
    fails(s, "addColorScale('test-bad', [red], kind='odd')", "kind is one of")


def test_positions():
    s = session()
    nodes = lambda: list(s.graph._nodes_list())
    ok(s, "degree >> x")                                   # numbers: x in order, y by stress
    pairs = sorted((n.degree, n.x) for n in nodes() if n.degree)   # isolated nodes are placed apart
    assert all(a[1] <= b[1] + 1e-6 for a, b in zip(pairs, pairs[1:]) if a[0] < b[0])
    ok(s, "betweenness >> y")                              # then a number on y: a scatter plot
    pairs = sorted((n.degree, n.x) for n in nodes() if n.degree)
    assert all(a[1] <= b[1] + 1e-6 for a, b in zip(pairs, pairs[1:]) if a[0] < b[0])
    pairs = sorted((n.betweenness, n.y) for n in nodes())
    assert all(a[1] <= b[1] + 1e-6 for a, b in zip(pairs, pairs[1:]) if a[0] < b[0]) or \
        all(a[1] >= b[1] - 1e-6 for a, b in zip(pairs, pairs[1:]) if a[0] < b[0])
    for code, axis in (("dept >> x", "x"), ("louvainClusters() >> y", "y")):   # values: a column or row each
        ok(s, code)
        field = "dept" if axis == "x" else "louvain_class"
        at = {}
        for n in nodes():
            at.setdefault(getattr(n, field), set()).add(round(getattr(n, axis)))
        assert len(at) > 3 and all(len(v) == 1 for v in at.values()), code


def test_width_and_height():
    s = session()
    ok(s, "Node.size = 10\ndegree >> width(5, 40)")
    ns = list(s.graph._nodes_list())
    assert {n.height for n in ns} == {10} and min(n.width for n in ns) == 5 and max(n.width for n in ns) == 40
    ok(s, "betweenness >> height(4, 20)")
    assert min(n.height for n in ns) == 4 and max(n.height for n in ns) == 20 and max(n.width for n in ns) == 40
    ok(s, "freq >> width(1, 3)")                        # an edge field: edge widths, as before
    assert max(e.width for e in s.graph._edges_list()) == 3


def test_bins_on_every_channel():
    s = session()
    for code in ("degree >> width(bins=4)", "degree >> height(bins=4)", "degree >> y(bins=4)"):
        ok(s, code)
    ok(s, "degree >> x(bins=4)")                        # one column per bin, in order
    cols = {}
    for n in s.graph._nodes_list():
        cols.setdefault(round(n.x + n.width / 2), []).append(n.degree)
    spans = [(min(v), max(v)) for _x, v in sorted(cols.items())]
    assert len(spans) == 4 and all(a[1] < b[0] for a, b in zip(spans, spans[1:]))
    ok(s, 'degree >> x(bins=8, binning="equal")')       # two-digit bins still in numeric order
    cols = {}
    for n in s.graph._nodes_list():
        cols.setdefault(round(n.x + n.width / 2), []).append(n.degree)
    spans = [(min(v), max(v)) for _x, v in sorted(cols.items())]
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:])), spans


def test_values_and_numbers_combine():
    s = session()
    ok(s, "dept >> x")
    ok(s, "degree >> y")                                   # a column per department, degree upwards
    ns = list(s.graph._nodes_list())
    cols = {}
    for n in ns:
        cols.setdefault(n.dept, set()).add(round(n.x + n.width / 2, 6))
    assert all(len(v) == 1 for v in cols.values())
    pairs = sorted((n.degree, n.y + n.height / 2) for n in ns)
    assert all(a[1] >= b[1] - 1e-6 for a, b in zip(pairs, pairs[1:]) if a[0] < b[0])
    ok(s, "gemLayout()")
    ok(s, "degree >> y")                                   # x moved since: degree on y, x by stress again
    assert len({round(n.x + n.width / 2) for n in ns}) > len(cols)


def test_label_border_linestyle_hull_bundle():
    s = session()
    g = s.graph
    ok(s, "name >> label")
    assert all(n.labelvisible and n.label == n.name for n in g._nodes_list())
    ok(s, "freq >> label")                              # an edge field labels edges
    assert all(e.label == str(e.freq) or e.label == e.freq for e in g._edges_list())
    ok(s, "dept >> border(width=4)")
    assert s.view.border_width == 4 and len({n.strokecolor for n in g._nodes_list()}) > 3
    ok(s, "freq >> linestyle")
    assert len({e.linestyle for e in g._edges_list()}) > 1
    ok(s, 'louvainClusters() >> hull("box")')           # a clustering result stands for its field
    assert s.view.hulls
    ok(s, "dept >> bundle")
    fails(s, "dept >> linestyle", "needs an edge field")
    fails(s, "freq >> hull", "needs a node field")
    fails(s, "dept >> border(legend=true)", "legendFor")


def test_field_reset_pipe_undoes_a_channel():
    from tests.test_small_batch import _s
    s = _s()
    code = ("dept >> color\nlegendFor(dept)\ndept >/> color\n"
            "freq >> width\nfreq >/> width\ndept >> hull\ndept >/> hull\ndept >> size\ndept >/> size\n"
            "n0_, n1_ = g.nodes[0], g.nodes[1]\nn0_ +> n1_\ngone_ = n0_ /> n1_\nleft_ = len(n0_ -> n1_)")
    assert s.run(code), s.rec.of("error")
    g = s.session.graph if hasattr(s, "session") else s.graph
    assert {n.color for n in g.nodes} == {g.node_schema["color"].default}
    assert not g.encodings and not s.view.legends and not s.view.hulls
    assert {e.width for e in g.edges} == {g.edge_schema["width"].default}
    assert {n.width for n in g.nodes} == {g.node_schema["width"].default}
    assert s.ns["gone_"] is not None                     # nodes on both sides: still removes edges
    assert s.ns["left_"] == 0
    assert not s.run("dept >/> x") and "positions" in s.rec.of("error")[-1]["summary"]
    assert not s.run("dept /> color") and ">/>" in s.rec.of("error")[-1]["summary"]   # the edge operator says which to use
    assert not s.run("n0_ >/> n1_") and ">/>" in s.rec.of("error")[-1]["summary"]


def test_color_pipe_takes_adjacent():
    from tests.test_small_batch import _s
    a, b = _s(), _s()
    assert a.run("dept >> color(adjacent=true)"), a.rec.of("error")
    assert b.run("colorize(dept, adjacent=true)"), b.rec.of("error")
    assert [n.color for n in a.graph.nodes] == [n.color for n in b.graph.nodes]
    assert not a.run("freq >> color(white, red, adjacent=true)")
    assert "adjacent= is for groups" in a.rec.of("error")[-1]["summary"]


def test_tilde_is_the_complement_of_a_set():
    from tests.test_small_batch import _s
    s = _s()
    assert s.run("a_ = ~(dept == 'dept1')\nb_ = not (dept == 'dept1')\nc_ = ~5\nd_ = (dept == 'dept1') & ~(dept == 'dept1')"), s.rec.of("error")
    assert s.ns["a_"] == s.ns["b_"] and len(s.ns["a_"]) > 0
    assert s.ns["c_"] == -6 and len(s.ns["d_"]) == 0


def test_pipe_choices_switch_between_show_and_reset():
    from guess import livecell
    from tests.test_small_batch import _s
    s = _s()
    ops = lambda code: [(p["text"], p["options"]) for p in livecell.spots(s.session if hasattr(s, "session") else s, code) if p["kind"] == "op"]   # noqa: E731
    assert ops("dept >> color") == [(">>", [">>", ">/>"])]
    assert ops("dept >/> color") == [(">/>", [">>", ">/>"])]          # not == / != on its >
    assert ops("dept >> table") == [] and ops("x = 8 >> 1") == []
