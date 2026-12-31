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
    assert st["neighborhoodPreservation"] == 0            # each node's nearest is not its neighbor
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


def test_every_pick_the_best_menu_item_has_a_dialog_with_its_defaults_ticked():
    """index.html's data-best items get their candidates from menu_choices; the command's defaults are among them."""
    import re
    from pathlib import Path
    from guess.best import menu_choices
    from tests.test_small_batch import _s
    s = _s()
    html = (Path(__file__).resolve().parents[2] / "web" / "index.html").read_text()
    cmds = re.findall(r'data-best="(\w+)"', html)
    assert {"bestLayout", "bestClusters", "bestBackbone", "bestModel", "bestLinks", "bestAttack",
            "bestSample", "bestSeeds", "bestEmbedding", "bestBundling", "bestSummary"} <= set(cmds)
    for cmd in cmds:
        c = menu_choices(s, cmd)
        offered = [x for _, xs in c["groups"] for x in xs]
        assert c["default"] and set(c["default"]) <= set(offered), cmd
        assert callable(s.ns[cmd]) and c["title"] and c["note"]


# layouts that run with no arguments but aren't for comparing: adjustments of the current drawing,
# a setting, ones that need particular data or change node shapes, and the old JUNG copies
NOT_COMPARED = {"bestLayout", "stopLayout", "centerAfterLayout", "binPackLayout", "polyominoLayout", "forbidLayout",
                "prismLayout", "noverlapLayout", "labelAdjustLayout", "mirrorLayout", "rotateLayout", "rescaleLayout",
                "geoLayout", "metaLayout", "treemapLayout", "graphvizLayout", "jfrLayout", "jkkLayout",
                "jSpringLayout", "twopiLayout", "constrainedStressLayout", "centralityLayout", "circlePackLayout",
                "dualCircleLayout", "hiveLayout"}


def test_the_dialog_offers_every_layout_that_runs_on_its_own():
    import inspect
    import re
    from guess.layoutquality import LAYOUT_FAMILIES
    from tests.test_small_batch import _s
    offered = {x.split("(")[0] for _, xs in LAYOUT_FAMILIES for x in xs}
    s = _s()

    def bare(f):
        return all(p.default is not p.empty or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
                   for p in inspect.signature(f).parameters.values())
    runs_alone = {n for n, v in s.ns.items() if re.search(r"[a-z]Layout$", n) and callable(v) and bare(v)}
    missing = sorted(runs_alone - offered - NOT_COMPARED)
    assert not missing, f"add to LAYOUT_FAMILIES in py/guess/layoutquality.py (or NOT_COMPARED here): {missing}"


def test_best_layout_rows_link_back_to_each_layout():
    from tests.test_small_batch import _s, ev
    s = _s()
    assert s.run("t = bestLayout(['circleLayout()', 'kkLayout()'])"), s.rec.of("error")
    rows = ev(s, "t.value if hasattr(t, 'value') else t")
    links = {r["layout"]: r["_run"]["layout"] for r in rows}
    assert links == {"circleLayout()": "morph('circleLayout()')\ncenter()", "kkLayout()": "morph('kkLayout()')\ncenter()"}
    for name, code in links.items():
        assert s.run(code), s.rec.of("error")
        saved = s.graph.state_lookup(name)
        n = s.graph._nodes_list()[0]
        assert (n.x, n.y) == (saved.nodes[n]["x"], saved.nodes[n]["y"])      # back at that layout's positions


def test_label_clutter_counts_labels_on_edges_nodes_and_labels():
    s = _s()
    assert s.run("remove(g.nodes)\n"
                 "a = addNode('a', x=0, y=0)\nb = addNode('b', x=300, y=0)\nc = addNode('c', x=0, y=200)\n"
                 "addEdge(a, b)\naddEdge(a, c)")
    assert "labelClutter" not in ev(s, "layoutStats()")                  # no labels showing
    assert s.run("g.nodes.label = 'Quasi'\ng.nodes.labelvisible = true")
    assert ev(s, "layoutStats()['labelClutter']") == 1                   # a's label lies on its edge to b
    assert s.run("a.labelpos = 'outside'")
    assert ev(s, "layoutStats()['labelClutter']") == 0                   # it has room on another side
    assert s.run("a.labelpos = 'right'\nc.x = 20; c.y = 0\nremove(g.edges)")
    assert ev(s, "layoutStats()['labelClutter']") == 2                   # a's label covers c, both labels overlap
    assert s.run("makeSample('karate')\ng.nodes.labelvisible = true")
    rows = ev(s, "bestLayout(['circleLayout()', 'kkLayout()'], weights='labelClutter', apply=false)").value
    assert all("labelClutter" in r for r in rows) and rows[0]["score"] == 1


def test_best_layout_keeps_only_the_winners_ring():
    # circleLayout runs last but loses: its ring (drag a node around the circle) must not stay
    s = _s()
    assert s.run("makeSample('karate')")
    rows = ev(s, "bestLayout(['kkLayout()', 'circleLayout()'], weights='crossings')").value
    assert rows[0]["layout"] == "kkLayout()"
    assert "ring" not in s.view.drag
    assert s.run("bestLayout(['circleLayout()'])")                  # the circle wins: its ring comes back
    assert "ring" in s.view.drag
    assert s.run("bestLayout(['kkLayout()'], apply=false)")         # compare only: as it was, ring included
    assert "ring" in s.view.drag


def test_best_layout_reuses_runs_until_the_graph_changes():
    s = _s()
    s.rec.text = lambda: "".join(m.get("text", "") for m in s.rec.msgs if m["type"] == "text")
    assert s.run("makeSample('karate')")
    cands = "['kkLayout()', 'frLayout()']"
    first = {r["layout"]: r for r in ev(s, f"bestLayout({cands}, apply=false)").value}
    assert s.run(f"bestLayout({cands}, weights='stress', apply=false)")
    assert "reused 2 of 2 runs" in s.rec.text()
    again = {r["layout"]: r for r in ev(s, f"bestLayout({cands}, apply=false)").value}
    assert all(again[k]["crossings"] == first[k]["crossings"] and again[k]["stress"] == first[k]["stress"] for k in first)
    assert s.run("g.nodes[0].color = red") and s.run(f"bestLayout({cands}, apply=false)")
    assert s.rec.text().count("reused 2 of 2 runs") == 3                    # colors don't matter
    assert s.run("addEdge(g.nodes[0], g.nodes[5])") and s.run(f"bestLayout({cands}, apply=false)")
    assert s.rec.text().count("reused") == 3                                 # an edge does
    assert s.run(f"bestLayout({cands}, apply=false, cache=false)") and s.rec.text().count("reused") == 3
    # applied: the drawing moved to the winner, and a rerun still starts where the search did
    assert s.run(f"bestLayout({cands})") and s.run(f"bestLayout({cands}, weights='crossings')")
    assert s.rec.text().count("reused 2 of 2 runs") == 5


def test_best_layout_doesnt_leave_lombardi_arcs_on_other_layouts():
    from tests.test_small_batch import _s, ev
    s = _s()
    s.run('bestLayout(["lombardiLayout()", "frLayout()"], apply=false)')   # comparing only: the edges stay straight
    assert all(a == 0 for a in ev(s, "[e.arc for e in g.edges]"))
    s.run('bestLayout(["lombardiLayout()"])')                               # lombardi winning keeps its arcs
    assert any(a != 0 for a in ev(s, "[e.arc for e in g.edges]"))


def test_default_layouts_depend_on_size():
    from guess.layoutquality import default_layouts, DEFAULT_LAYOUTS, MID_LAYOUTS, LARGE_LAYOUTS

    class G:
        def __init__(self, n):
            self.nodes = range(n)
    assert default_layouts(G(50)) == DEFAULT_LAYOUTS
    assert default_layouts(G(5000)) == MID_LAYOUTS
    assert default_layouts(G(50000)) == LARGE_LAYOUTS
    assert "kkLayout()" not in MID_LAYOUTS and "forceAtlas2Layout(linLog=true)" not in LARGE_LAYOUTS
