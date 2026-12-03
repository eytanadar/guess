from tests.test_small_batch import _s, ev


def test_layout_stats_measure_the_drawing():
    s = _s()
    # a square with both diagonals: one crossing, no overlaps
    assert s.run("remove(g.nodes)\n"
                 "a = addNode('a', x=0, y=0)\nb = addNode('b', x=100, y=0)\n"
                 "c = addNode('c', x=100, y=100)\nd = addNode('d', x=0, y=100)\n"
                 "for p, q in ((a, b), (b, c), (c, d), (d, a), (a, c), (b, d)): addEdge(p, q)"), s.rec.of("error")
    st = ev(s, "layoutStats()")
    assert st["crossings"] == 1 and st["overlaps"] == 0
    assert 0 < st["angularResolution"] <= 1 and st["edgeLengthCV"] > 0
    assert s.run("b.x = 0; b.y = 0")
    assert ev(s, "layoutStats()['overlaps']") == 1


def test_best_layout_picks_the_top_score_and_applies_it():
    s = _s()
    assert s.run("makeSample('karate')")
    start = ev(s, "[(n.x, n.y) for n in g.nodes]")
    rows = ev(s, "bestLayout(['circleLayout()', 'kkLayout()', 'nope()'], weights='crossings')").value
    assert [r["layout"] for r in rows][:2] == ["kkLayout()", "circleLayout()"]
    assert rows[0]["score"] == 1 and "error" in rows[-1]
    assert ev(s, "layoutStats()['crossings']") == rows[0]["crossings"]          # the best one is on screen
    before = ev(s, "[(n.x, n.y) for n in g.nodes]")
    assert s.run("bestLayout(['circleLayout()'], apply=false)")
    assert ev(s, "[(n.x, n.y) for n in g.nodes]") == before                     # compare only
    assert s.run("undo()") and s.run("undo()")                                 # the search was one step
    assert ev(s, "[(n.x, n.y) for n in g.nodes]") == start
    assert not s.run("bestLayout(weights={'beauty': 1})")


def test_more_layout_measures():
    s = _s()
    # a path a -> b -> c down a vertical line, with a node x sitting on the a-b edge
    assert s.run("remove(g.nodes)\n"
                 "a = addNode('a', x=0, y=0)\nb = addNode('b', x=0, y=200)\nc = addNode('c', x=0, y=400)\n"
                 "m = addNode('m', x=0, y=100)\n"
                 "addDirectedEdge(a, b)\naddDirectedEdge(b, c)"), s.rec.of("error")
    st = ev(s, "layoutStats()")
    assert st["nodeEdgeOverlaps"] == 1 and st["edgeOrthogonality"] == 1 and st["flow"] == 1
    assert st["aspectRatio"] == 0 and st["edgeLengthCV"] == 0
    assert st["nodeSpreadCV"] > 0                                    # c is twice as far from its nearest
    assert s.run("c.x = 400; c.y = 200")
    st = ev(s, "layoutStats()")
    assert st["flow"] == 0.5 and st["edgeOrthogonality"] == 1
    assert s.run("makeSample('karate')")
    assert "flow" not in ev(s, "layoutStats()")                       # undirected: no flow


def test_weights_adjust_the_defaults():
    from guess.layoutquality import score
    rows = [{"layout": "a", "crossings": 0, "stress": 1.0}, {"layout": "b", "crossings": 10, "stress": 0.0}]
    score(rows, {"crossings": 3, "stress": 1})
    assert rows[0]["score"] == 0.75 and rows[1]["score"] == 0.25


def test_crossing_angle_neighbourhood_displacement_tries_and_states():
    from guess.layoutquality import _displacement
    import numpy as np
    s = _s()
    assert s.run("remove(g.nodes)\n"
                 "a = addNode('a', x=0, y=0)\nb = addNode('b', x=100, y=100)\n"
                 "c = addNode('c', x=100, y=0)\nd = addNode('d', x=0, y=100)\n"
                 "addEdge(a, b)\naddEdge(c, d)"), s.rec.of("error")
    st = ev(s, "layoutStats()")
    assert st["crossings"] == 1 and st["crossingAngle"] == 90
    assert st["neighborhoodPreservation"] == 0            # each node's nearest is not its neighbour
    assert s.run("b.x = 100; b.y = 5")
    assert ev(s, "layoutStats()['crossingAngle']") < 90
    P = np.array([[0, 0], [1, 0], [0, 2], [3, 1]], float)
    R = np.array([[0, -1], [1, 0]])
    assert _displacement(P, 5 * P @ R + 7) < 1e-9          # same shape, moved, scaled and turned
    assert _displacement(P, P[::-1]) > 0.1
    assert s.run("makeSample('karate')")
    rows = ev(s, "bestLayout(['circleLayout()', 'kkLayout()'], tries=3)").value
    assert {r["try"] for r in rows} <= {1, 2, 3} and all(r["time"] >= 0 and "displacement" in r for r in rows)
    assert all(0 <= r["score"] <= 1 for r in rows) and rows[0]["score"] > rows[1]["score"]
    assert ev(s, "sorted(k for k in getStates() if 'Layout' in str(k))") == ["circleLayout()", "kkLayout()"]
