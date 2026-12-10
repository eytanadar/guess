"""graphology / sigma.js JSON: exportJSON and makeFromJSON."""
import json

from tests.test_small_batch import _s


def _round_trip(tmp_path, fmt):
    s = _s()
    assert s.run("addNodeField('note', VARCHAR, '')\nv1.note = 'hi'\nv1.color = red\nv1.size = 30\nv2.visible = false\n"
                 "e = addDirectedEdge(v1, v3)\ne.weight = 4.5\ne.label = 'x'")
    f = tmp_path / "g.json"
    assert s.run(f"exportJSON({str(f)!r}, format={fmt!r})")
    before = {n._name: (n.x, n.y, n.width, n.color, n.visible) for n in s.graph._nodes_list()}
    t = _s()
    assert t.run(f"makeFromJSON({str(f)!r})"), t.rec.of("error")
    nodes = {n._name: n for n in t.graph._nodes_list()}
    assert set(nodes) == set(before) and len(t.graph._edges_list()) == len(s.graph._edges_list())
    v1 = nodes["v1"]
    assert abs(v1.x - before["v1"][0]) < 1e-6 and abs(v1.y - before["v1"][1]) < 1e-6
    assert v1.width == 30 and v1.color == "255,0,0" and v1.note == "hi"
    assert not nodes["v2"].visible
    e = next(e for e in t.graph._edges_list() if e._n1._name == "v1" and e._n2._name == "v3" and e.label == "x")
    assert e._directed and e.weight == 4.5


def test_graphology_round_trip(tmp_path):
    _round_trip(tmp_path, "graphology")


def test_old_sigma_round_trip(tmp_path):
    _round_trip(tmp_path, "sigma")


def test_gephi_sigma_export_and_detection(tmp_path):
    from guess import connectors
    doc = {"nodes": [{"id": "a", "label": "Alpha", "x": 0, "y": 10, "size": 5, "color": "rgb(10,20,30)",
                      "attributes": {"Modularity Class": "1"}},
                     {"id": "b", "label": "Beta", "x": 10, "y": 0, "size": 2, "color": "#ff0000"}],
           "edges": [{"id": "0", "source": "a", "target": "b", "size": 1, "color": "rgb(0,0,0)"}]}
    text = json.dumps(doc)
    assert connectors.detect_format(text, ".json") == ".json"
    f = tmp_path / "gephi.json"
    f.write_text(text)
    s = _s()
    assert s.run(f"makeFromFile({str(f)!r})"), s.rec.of("error")
    a = s.graph._nodes["a"]
    assert a.label == "Alpha" and a.y == -10 and a.color == "10,20,30" and not s.graph._edges_list()[0]._directed
    assert any("odularity" in k for k in s.graph.node_schema)
