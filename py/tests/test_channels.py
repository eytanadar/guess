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
    fails(s, "degree >> width", "node sizes are degree >> size")
    fails(s, "degree >> Edge.width", "needs an edge field")
    fails(s, "freq >> shape", "edges have no shapes")
    fails(s, "degree >> x", "isn't a channel")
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
    s.out = []
    s2 = Session(lambda m: s.out.append(m))
    assert s2.run(f"makeFromGDF({str(SAMPLE)!r})\ndept >> color({{'dept1': red}})")
    assert any("warning: 20 values of dept not in the mapping, left unchanged" in m.get("text", "") for m in s.out)
    fails(s, 'dept >> color({"dept1": "notacolor"})', "invalid color")


def test_palettes_of_your_own():
    s = session()
    colors = lambda: {n.color for n in s.graph._nodes_list()}
    ok(s, 'addColorScale("test-many", distinctColors(30))\ndept >> color(palette="test-many")')
    assert colors() <= set(s.ns["distinctColors"](30)) and len(colors()) == 21
    ok(s, "colorize(dept, 'test-many')")
    assert len(colors()) == 21
    ok(s, "dept >> color(palette=distinctColors(30))")              # a list works directly
    assert len(colors()) == 21
    ok(s, "dept >> color(palette=[red, blue])")                     # fewer colors than values: they repeat
    assert len(colors()) == 2
    ok(s, "addColorScale('test-ramp', [white, red], kind='sequential')\nfreq >> color(palette='test-ramp')")
    fails(s, "addColorScale('viridis', [red])", "built-in color scale")
    fails(s, "addColorScale('test-bad', [1, 2, 3])", "list of colors")
    fails(s, "addColorScale('test-bad', [red], kind='odd')", "kind is one of")
