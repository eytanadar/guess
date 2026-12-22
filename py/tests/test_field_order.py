"""dept.order: the order of a field's values, followed by colors, distinct, legends and shapes."""
import json

from guess import persist
from guess.session import Session
from tests.test_gython import Recorder


def _s():
    s = Session(Recorder())
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    s.graph.addNodeField("dept", "STRING", None)
    for i, d in enumerate(["d10"] * 3 + ["d2"] * 2 + ["d1"]):
        s.run(f"addNode('n{i}')")
        s.graph._nodes[f"n{i}"].dept = d
    return s


def colors(s):
    return {n.dept: n.color for n in s.graph._nodes_list()}


def test_orders_set_colors_and_distinct():
    s = _s()
    pal = [str(c) for c in __import__("guess.scales", fromlist=["x"]).get("pajek").colors(3)]
    assert s.run("dept >> color(palette='pajek')") and [colors(s)[d] for d in ("d10", "d2", "d1")] == pal   # largest first
    for spec, want in (("'value'", ["d1", "d2", "d10"]), ("'text'", ["d1", "d10", "d2"]), ("['d2']", ["d2", "d1", "d10"])):
        assert s.run(f"dept.order = {spec}\n__d = list(dept.distinct)\ndept >> color(palette='pajek')"), spec
        assert s.ns["__d"] == want and [colors(s)[d] for d in want] == pal, spec
    assert s.run("dept >> color(palette='pajek', order='count')") and colors(s)["d10"] == pal[0]   # this call only
    assert s.run("__o = dept.order") and s.ns["__o"] == ["d2"]
    assert s.run("dept.order = 'count'\n__o = dept.order") and s.ns["__o"] is None
    assert not s.run("dept.order = ['nope']") and not s.run("dept.order = 'size'")


def test_shapes_and_legends_follow_the_order():
    s = _s()
    assert s.run("dept.order = ['d1', 'd2']\nshapeBy(dept)")
    first = {n.dept: n.style for n in s.graph._nodes_list()}
    assert s.run("shapeBy(dept, order='count')") and first["d1"] == {n.dept: n.style for n in s.graph._nodes_list()}["d10"]
    assert s.run("colorize(dept)\n__l = legendFor(dept)")


def test_order_survives_saving_and_bins_stay_gradients():
    s = _s()
    s.run("dept.order = 'text'")
    t = Session(Recorder())
    persist.load(t, json.loads(json.dumps(persist.serialize(s))))
    f = t.graph.node_schema["dept"]
    assert f.order == "text" and not f.ranked
    s.run("dept.order = ['d2']")
    t = Session(Recorder())
    persist.load(t, json.loads(json.dumps(persist.serialize(s))))
    assert t.graph.node_schema["dept"].order == ["d2"] and not t.graph.node_schema["dept"].ranked
    s.run("addNodeField('v', INTEGER, 0)\nfor i, n in enumerate(g.nodes): n.v = i\nv.bin(3)")
    s.run("__b = v_bin.ranked")
    t = Session(Recorder())
    persist.load(t, json.loads(json.dumps(persist.serialize(s))))
    assert s.ns["__b"] and t.graph.node_schema["v_bin"].ranked
