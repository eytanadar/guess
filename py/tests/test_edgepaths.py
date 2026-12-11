"""Crossings follow edges as drawn (curves, bends), and bestLayout's cache knows it."""
from tests.test_small_batch import _s


def _square(s):
    # a-b and c-d cross as straight lines (an X)
    assert s.run("newGraph('square')\nfor nm in 'abcd': addNode(nm)\n"
                 "a.x, a.y = 0, 0\nb.x, b.y = 100, 100\nc.x, c.y = 100, 0\nd.x, d.y = 0, 100\n"
                 "addEdge(a, b)\naddEdge(c, d)"), s.rec.of("error")


def test_bends_and_curves_change_the_count():
    s = _s()
    _square(s)
    assert s.ns["edgeCrossings"]() == 1
    g = s.graph
    e = next(e for e in g.edges if e.node1.name == "a")
    g.set_bends(e, [(105, -50), (160, 50)])         # routed around the outside: no crossing
    assert s.ns["edgeCrossings"]() == 0
    g.clear_bends()
    assert s.run("curvedEdges(true)")
    assert s.ns["edgeCrossings"]() == s.ns["layoutStats"]()["crossings"]


def test_best_layout_cache_keyed_by_edge_drawing_and_restores_bends():
    s = _s()
    assert s.run("colorize(dept)\nr1 = bestLayout(['chordLayout(dept)'], apply=false)"), s.rec.of("error")
    memo = s.__dict__["_layout_cache"]
    n = len(memo)
    assert s.run("r2 = bestLayout(['chordLayout(dept)'], apply=false)")
    assert len(memo) == n                            # the same drawing: reused
    assert s.run("curvedEdges(true)\nr3 = bestLayout(['chordLayout(dept)'], apply=false)")
    assert len(memo) == n + 1                        # edges drawn differently: run again
    assert s.run("curvedEdges(false)\nstraightenEdges()\nbestLayout(['chordLayout(dept)'])")
    assert s.graph.bends                             # the cached run's bundles came back with it
