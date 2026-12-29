"""Batch BB of docs/archive/PHYS7332_PLAN.md: small bugs and awkward calls."""
import math

import networkx as nx

from guess import Session
from tests.test_gython import Recorder


def _s(code=None):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    if code:
        assert s.run(code), rec.of("error")
    return s


def ev(s, code):
    assert s.run(f"__r = {code}"), s.rec.of("error")
    return s.ns["__r"]


def texts(s, code):
    s.rec.msgs.clear()
    assert s.run(code), s.rec.of("error")
    return "".join(m.get("text", "") for m in s.rec.msgs if m.get("type") == "text")


def fails(s, code):
    s.rec.msgs.clear()
    assert not s.run(code)
    return s.rec.of("error")[-1]["text"]


def test_calendar_years_and_months():
    s = _s("addEdge('a', 'b')\naddEdge('b', 'c')\naddEdge('c', 'd')\naddEdge('d', 'e')\n"
           "Edge.t = ''\n"
           "edgeBetween('a', 'b').t = '2014-01-01'\nedgeBetween('b', 'c').t = '2015-01-01 03:00'\n"
           "edgeBetween('c', 'd').t = '2016-12-31 23:00'\nedgeBetween('d', 'e').t = '2016-03-01 12:00'")
    w = ev(s, "slidingWindow(t, '1y')")
    assert [len(x) for x in w] == [1, 1, 2]          # 2014, 2015, 2016: calendar years
    assert "1 ties from 1 edges in 2014-01-01 .. 2015-01-01" in texts(s, "slidingWindow(t, '1y', start='2014-01-01')")
    s.run("use('main')")
    ch = ev(s, "tieChange('2016-02-01', '2016-03-01', time=t, width='1mo')")
    assert (len(ch["formed"]), len(ch["kept"])) == (1, 0)      # February ends on 1 March, not 2 March 10:33
    from guess.timeline import shift, to_time
    assert shift(to_time("2016-01-31"), "1mo") == to_time("2016-02-29")
    assert shift(to_time("2016-01-31"), "1mo", 2) == to_time("2016-03-31")
    assert shift(to_time("2015-01-01"), "1y") == to_time("2016-01-01")


def test_remove_edge_by_set_or_two_nodes():
    s = _s("addEdge('a', 'b')\naddEdge('a', 'c')\naddEdge('b', 'c')")
    s.run("removeEdge(edgeBetween('a', 'b'))")
    s.run("removeEdge('a', 'c')")
    assert ev(s, "len(g.edges)") == 1
    assert "no edge joins a and c" in fails(s, "removeEdge('a', 'c')")
    assert "remove() takes nodes" in fails(s, "removeEdge([a])")


def test_states_hint_and_empty_reciprocity():
    s = _s("addDirectedEdge('a', 'b')\naddRange(g.nodes, '1990-1995')")
    assert "makeSnapshots() first" in fails(s, "statsOverTime(states=true)")
    s = _s("addNode('a')\naddNode('b')")
    assert "no edges" in fails(s, "cugTest('reciprocity', samples=10)")


def test_plain_numbers_and_palette_dict():
    s = _s("addDirectedEdge('a', 'b')\naddDirectedEdge('b', 'c')\naddDirectedEdge('a', 'c')")
    assert type(ev(s, "transitivity(measure='weak')")) is float
    s.run("Node.k = ''\na.k = 'x'\nb.k = 'y'")
    assert s.run("colorize(k, palette={'x': red, 'y': blue})"), s.rec.of("error")
    assert ev(s, "a.color") != ev(s, "b.color")


def test_distance_matrix_row():
    s = _s("addEdge('a', 'b', weight=2)\naddEdge('b', 'c', weight=1)")
    f = ev(s, "distances(weight='weight').row(a)")
    assert f.name == "shortest_path"


def test_nodemix_levels2_past_the_end():
    s = _s('makeSample("karate")\nNode.k = ""\nfor v in g.nodes: v.k = "ab"[v.degree % 2]')
    assert "past the last" in fails(s, "ergm('edges + nodemix(k, levels2=[2, 16])')")


def test_roc_k_clamped():
    s = _s()
    r = ev(s, "roc([0.9, 0.8, 0.1], [true, false, true], k=50)")
    assert r["precision"][50] == 2 / 3


def test_predict_links_full_precision_and_pa_pairs():
    s = _s('makeSample("karate")')
    G = nx.Graph([(e.node1.name, e.node2.name) for e in s.graph._edges_list()])
    out = ev(s, "predictLinks(pairs=[(g.nodes['n1'], g.nodes['n30'])], show=false)")
    ref = next(nx.adamic_adar_index(G, [("n1", "n30")]))[2]   # networkx, not rounded
    assert out[0][2] == ref
    from guess import measures
    old, measures.PA_LIMIT = measures.PA_LIMIT, 5          # pairs= doesn't score every pair
    try:
        out = ev(s, "predictLinks(pairs=[(g.nodes['n1'], g.nodes['n33'])], method='pa', show=false)")
    finally:
        measures.PA_LIMIT = old
    assert out[0][2] == G.degree("n1") * G.degree("n33")


def test_rewire_in_a_loop_keeps_one_copy():
    s = _s('makeSample("karate")')
    assert s.run("for k in range(4):\n    use('main')\n    rewire(seed=k, name='r', times=20);"), s.rec.of("error")
    assert sorted(ev(s, "graphNames()")) == ["main", "r"]
    assert s.run("rewire(seed=9, times=20)\nrewire(seed=8, times=20)"), s.rec.of("error")
    assert sorted(ev(s, "graphNames()")) == ["main", "r", "rewired"]


def test_names_in_nodes_and_new_fields():
    s = _s("addEdge('1', '2')")
    assert ev(s, "'1' in g.nodes") and not ev(s, "'3' in g.nodes")
    s.run("v = g.nodes['1']\nv.score = 3\ng.edges[0].kind = 'x'")
    assert ev(s, "(g.nodes['1'].score, g.nodes['2'].score, g.edges[0].kind)") == (3, None, "x")
    assert "did you mean 'score'" in fails(s, "v.scroe = 4")


def test_components_split_in_girvan_newman_levels():
    s = _s("addEdge('a', 'b')\naddEdge('b', 'c')\naddEdge('a', 'c')\naddEdge('d', 'e')")
    levels = ev(s, "edgeBetweennessClusters(levels=true)")
    assert len(levels[0]) == 2                     # the two components, as igraph's cut lists it


def test_community_line_is_a_note():
    s = _s('makeSample("karate")')
    assert texts(s, "louvainClusters();") == ""
    out = texts(s, "for k in range(6):\n    edgeBetweennessClusters()")
    assert out.count("modularity") == 3 and "more notes like that hidden" in out


def test_morph_and_loadState_take_a_layout_command():
    from guess.session import Session
    s = Session(lambda m: None)
    assert s.run('makeSample("karate")')
    assert s.run('bestLayout([kkLayout, "forceAtlas2Layout(linLog=true)", "forceAtlas2Layout()"], apply=false)')
    assert s.run("morph(kkLayout)") and s.run("loadState(kkLayout)")
    assert not s.run("morph(forceAtlas2Layout)")        # saved twice: the name is needed
    assert not s.run("morph(circleLayout)")             # never tried


def test_a_widget_that_loads_a_graph_lays_it_out():
    """An app's button that loads a graph without positions (statnet data in the ERGM workbench) gets the
    console's automatic layout, not every node at the origin."""
    from guess.session import Session
    s = Session(lambda m: None)
    assert s.run("b = Button('Load', onClick=lambda: makeFromEdgeList([(0, 1), (1, 2), (2, 3), (3, 0), (0, 2)]))")
    wid = next(k for k, w in s.gui.widgets.items() if getattr(w, "text", None) == "Load")
    assert s.dispatch(wid, "click")
    pos = {(round(n.x, 6), round(n.y, 6)) for n in s.graph.nodes}
    assert len(s.graph.nodes) == 4 and len(pos) == 4


def test_r_data_loads_unplaced():
    """makeFromRData put every node at (500, 500), so the automatic layout never ran (statnet data in the ERGM workbench)."""
    from guess.model import unplaced
    from guess.session import Session
    from test_rdata import RDA
    s = Session(lambda m: None)
    assert s.run(f"makeFromRData({str(RDA)!r})")
    assert unplaced(s.graph)
