"""GML and Graphviz DOT import (and GML export)."""
import networkx as nx
import pytest

from tests.test_gython import Recorder
from guess import Session


def load(tmp_path, name, text, cmd):
    rec = Recorder()
    s = Session(rec)
    p = tmp_path / name
    p.write_text(text)
    assert s.run(f"{cmd}({str(p)!r})"), rec.of("error")
    s.rec = rec
    return s


def test_gml_from_networkx(tmp_path):
    G = nx.karate_club_graph()
    for n in G:
        G.nodes[n]["score"] = n * 0.5
    text = "\n".join(nx.generate_gml(G))
    s = load(tmp_path, "karate.gml", text, "makeFromGML")
    g = s.graph
    assert len(g.nodes) == 34 and len(g.edges) == 78
    # networkx writes label = the node key; names are those labels ("0".."33")
    n0 = g.getNodeByName("0")
    assert n0.club == "Mr. Hi" and n0.score == 0.0 and g.getNodeByName("3").score == 1.5
    assert {round(e.weight) for e in g.edges} - {1} and not any(e._directed for e in g.edges)


def test_gml_graphics_ids_and_odd_input(tmp_path):
    text = """Creator "yEd" # a comment
    graph [
      directed 1
      node [ id 10 graphics [ x 100. y -20 w 30 h 30 fill "#FF0000" type "rectangle" ] kind "a" ]
      node [ id 11 graphics [ x 0 y 0 ] kind "b" value 2 ]
      node [ id 12 ]
      edge [ source 10 target 11 label "x &amp; y" value 1.5 graphics [ fill "#0000ff" width 3 ] ]
      edge [ source 10 target 11 ]
      edge [ source 11 target 99 ]
    ]"""
    s = load(tmp_path, "y.gml", text, "makeFromGML")
    g = s.graph
    a, b = g.getNodeByName("n10"), g.getNodeByName("n11")            # no labels: n<id>
    assert (a.x, a.y, a.width, a.style) == (100.0, -20.0, 30.0, 1) and a.color.lower() in ("#ff0000", "255,0,0", "red")
    assert a.kind == "a" and b.value == 2
    es = sorted(g.edges, key=lambda e: e.width, reverse=True)
    assert len(es) == 2 and es[0]._directed and es[0].label == "x & y" and es[0].value == 1.5 and es[0].width == 3.0


def test_gml_roundtrip_and_graphml_compat(tmp_path):
    s = load(tmp_path, "y.gml", 'graph [ node [ id 1 label "p" w 2 ] node [ id 2 label "q" w 5 ] edge [ source 1 target 2 weight 4 ] ]', "makeFromGML")
    out = tmp_path / "out.gml"
    assert s.run(f"exportGML({str(out)!r})")
    t = load(tmp_path, "back.gml", out.read_text(), "makeFromGML")
    assert sorted(n._name for n in t.graph.nodes) == ["p", "q"] and t.graph.getNodeByName("q").w == 5
    assert [e.weight for e in t.graph.edges] == [4.0]
    assert nx.parse_gml(out.read_text()).number_of_edges() == 1      # networkx reads what we write
    # GUESS 2006 called GraphML "GML": makeFromGML still opens GraphML
    xml = '<graphml xmlns="http://graphml.graphdrawing.org/xmlns"><graph edgedefault="undirected"><node id="a"/><node id="b"/><edge source="a" target="b"/></graph></graphml>'
    u = load(tmp_path, "old.xml", xml, "makeFromGML")
    assert len(u.graph.nodes) == 2 and len(u.graph.edges) == 1


def test_dot(tmp_path):
    text = r'''/* example */ strict digraph "G" {
      graph [rankdir=LR]; node [shape=box, color="0.000 1.000 1.000"];
      a [pos="72,144", width=1, rank=3];
      a -> b -> c [color=blue, penwidth=2.5, weight=4, kind=link];
      {a; b} -> d   // two edges
      e:p1:ne -> f
      subgraph cluster_left { label="Left"; g [label=<<b>Gee</b>>, fillcolor="#00ff0080", style=filled]; h }
      "multi" + "part" [fixed=1]
      # preprocessor line
    }'''
    s = load(tmp_path, "g.dot", text, "makeFromDOT")
    g = s.graph
    names = sorted(n._name for n in g.nodes)
    assert names == ["a", "b", "c", "d", "e", "f", "g", "h", "multipart"]
    a = g.getNodeByName("a")
    # pos is the center in points (1 unit = 3 points), y up; x, y are the top-left corner
    assert (a.x + a.width / 2, a.y + a.height / 2) == (24.0, -48.0)
    assert a.style == 1 and a.rank == 3 and a.width == 24.0
    assert g.getNodeByName("g").label == "Gee" and g.getNodeByName("g").cluster == "left"
    assert g.getNodeByName("h").cluster == "left" and g.getNodeByName("c").cluster in ("", None)
    assert g.getNodeByName("multipart").dot_fixed == 1
    assert len(g.edges) == 5 and all(e._directed for e in g.edges)
    ab = [e for e in g.edges if e._n1._name == "a" and e._n2._name == "b"][0]
    assert ab.width == 2.5 and ab.weight == 4.0 and ab.kind == "link"


def test_dot_undirected_and_errors(tmp_path):
    s = load(tmp_path, "u.gv", "graph { x -- y -- z; z -- x }", "makeFromDOT")
    assert len(s.graph.edges) == 3 and not any(e._directed for e in s.graph.edges)
    rec = Recorder()
    t = Session(rec)
    p = tmp_path / "bad.dot"
    p.write_text("digraph { a -> }")
    assert not t.run(f"makeFromDOT({str(p)!r})")


def test_dot_reader_maps_more_attributes(tmp_path):
    text = r'''digraph {
      a [fillcolor=yellow, color=red, style=filled, fontcolor=blue, pos="10,20!"];
      b [xlabel="Bee", style=invis];
      r [shape=record, label="<p0> left | {mid | right}"];
      a -> b [fontcolor=green, style=dashed];
      b -> r [dir=back];
      r -> a [dir=none, style=invis];
      subgraph cluster_x { label="Group X"; c; d }
    }'''
    s = load(tmp_path, "m.dot", text, "makeFromDOT")
    g = s.graph
    a, b, r = (g.getNodeByName(k) for k in "abr")
    assert a.color.lower() in ("yellow", "#ffff00", "255,255,0") and a.strokecolor.lower() in ("red", "#ff0000", "255,0,0")
    assert a.labelcolor.lower() in ("blue", "#0000ff", "0,0,255") and a.fixed
    assert (a.x + a.width / 2, a.y + a.height / 2) == pytest.approx((10 / 3, -20 / 3))
    assert b.label == "Bee" and not b.visible and r.label == "left mid right"
    es = {(e._n1._name, e._n2._name): e for e in g.edges}
    assert es[("a", "b")].labelcolor.lower() in ("green", "#008000", "0,128,0") and es[("a", "b")].linestyle == "dashed"
    assert ("r", "b") in es and es[("r", "b")]._directed            # dir=back reverses
    assert not es[("r", "a")]._directed and not es[("r", "a")].visible
    assert g.getNodeByName("c").cluster == "x" and g.getNodeByName("c").clusterlabel == "Group X"


def test_netzschleuder_pos_is_the_layout(tmp_path):
    # graph-tool writes a vector property as one string: _pos "x, y"
    gml = 'graph [ node [ id 0 _pos "1.5, -2" ] node [ id 1 _pos "3, 4" ] edge [ source 0 target 1 ] ]'
    g = load(tmp_path, "nz.gml", gml, "makeFromGML").graph
    assert (g.getNodeByName("n0").x, g.getNodeByName("n0").y) == (0, 0) and g.getNodeByName("n1").y == 1000  # scaled to fit 1000
    assert "_pos" not in g.node_schema
    # a node without one: no layout from the file, the text stays a field
    g = load(tmp_path, "half.gml", gml.replace(' _pos "3, 4"', ""), "makeFromGML").graph
    assert "_pos" in g.node_schema and g.getNodeByName("n0").x != 1.5
    # GraphML, as Netzschleuder also ships it
    gml = """<graphml><key id="k0" for="node" attr.name="_pos" attr.type="string"/><graph edgedefault="undirected">
      <node id="a"><data key="k0">1.5, -2</data></node><node id="b"><data key="k0">3, 4</data></node>
      <edge source="a" target="b"/></graph></graphml>"""
    g = load(tmp_path, "nz.graphml", gml, "makeFromGraphML").graph
    assert (g.getNodeByName("b").x, g.getNodeByName("b").y) == (250, 1000) and "_pos" not in g.node_schema


def test_names_from_a_name_field_work_in_the_console(tmp_path):
    gml = ('graph [ node [ id 0 name "Richard Alba" ] node [ id 1 name "Jean-Paul" ] node [ id 2 name "Jean Paul" ] '
           'edge [ source 0 target 1 ] ]')
    s = load(tmp_path, "nz.gml", gml, "makeFromGML")
    g = s.graph
    assert sorted(n._name for n in g._nodes_list()) == ["Jean_Paul", "Jean_Paul_2", "Richard_Alba"]
    alba = g.getNodeByName("Richard Alba")                 # the text still finds it
    assert alba is s.ns["Richard_Alba"] and alba.label == "Richard Alba" and "name_" not in g.node_schema
    # id= picks the field; GDF keeps names as written
    s = load(tmp_path, "nz.gml", gml.replace("name", "who"), "makeFromGML")
    assert s.graph.getNodeByName("n0").label is None
    p = tmp_path / "nz.gml"
    assert s.run(f"makeFromGML({str(p)!r}, id='who')") and s.graph.getNodeByName("Richard_Alba").label == "Richard Alba"
    (tmp_path / "x.gdf").write_text("nodedef>name VARCHAR\n'a b'\nedgedef>node1 VARCHAR,node2 VARCHAR\n")
    assert s.run(f"makeFromGDF({str(tmp_path / 'x.gdf')!r})") and [n._name for n in s.graph._nodes_list()] == ["a b"]


def test_a_height_attribute_is_data_not_node_size(tmp_path):
    # Netzschleuder's pokemon have a height; GML sizes nodes with graphics [ w h ], GUESS's GraphML with n_height
    g = load(tmp_path, "p.gml", 'graph [ node [ id 0 height 7 ] node [ id 1 height 70 ] ]', "makeFromGML").graph
    assert g.getNodeByName("n1").height_ == 70 and g.getNodeByName("n1").height == 10
    xml = """<graphml><key id="key0" for="node" attr.name="height" attr.type="double"/><graph>
      <node id="a"><data key="key0">70</data></node></graph></graphml>"""
    g = load(tmp_path, "p.graphml", xml, "makeFromGraphML").graph
    assert g.getNodeByName("a").height_ == 70 and g.getNodeByName("a").height == 10
    g = load(tmp_path, "q.graphml", xml.replace("key0", "n_height"), "makeFromGraphML").graph
    assert g.getNodeByName("a").height == 70
