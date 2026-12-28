"""Graphviz layouts, run with the same WebAssembly Graphviz as the page (through
Node). Skipped when Node or web/node_modules is missing (e.g. the Python CI job)."""
import itertools
import math
import pathlib

import pytest

from guess import Session, gv
from tests.test_gython import Recorder, ev

WEB = pathlib.Path(__file__).resolve().parents[2] / "web"
RUNNER = gv.node_runner(WEB)
pytestmark = pytest.mark.skipif(RUNNER is None, reason="needs node and web/node_modules (npm install)")


@pytest.fixture
def s():
    gv._RUNNER[0] = RUNNER
    rec = Recorder()
    sess = Session(rec)
    sess.rec = rec
    yield sess
    gv._RUNNER[0] = None


def run(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")


def centres(s):
    return {n._name: (n.x + n.width / 2, n.y + n.height / 2, max(n.width, n.height) / 2)
            for n in s.graph._nodes_list()}


def overlaps(s, slack=0.98):
    c = list(centres(s).values())
    return sum(1 for (x1, y1, r1), (x2, y2, r2) in itertools.combinations(c, 2)
               if math.hypot(x1 - x2, y1 - y2) < (r1 + r2) * slack)


def test_dot_layout_layers_a_dag_and_routes_edges(s):
    run(s, "makeSimpleDirectedRandom(25, 40)\nremove(feedbackEdges())\ndotLayout()")
    c = centres(s)
    for e in s.graph._edges_list():
        assert c[e._n1._name][1] < c[e._n2._name][1], "edges point down"
    long_edges = [e for e in s.graph._edges_list() if abs(c[e._n1._name][1] - c[e._n2._name][1]) > 40]
    assert any(e in s.graph.bends for e in long_edges)
    run(s, "dotLayout(rankdir='LR', route=False)")
    c = centres(s)
    assert all(c[e._n1._name][0] < c[e._n2._name][0] for e in s.graph._edges_list())
    assert not s.graph.bends


def test_dot_clusters_keep_groups_apart(s):
    run(s, "makeSample('karate')\ndotLayout(clusters=club)")
    c = centres(s)
    boxes = {}
    for n in s.graph._nodes_list():
        x, y, r = c[n._name]
        b = boxes.setdefault(n.club, [math.inf, math.inf, -math.inf, -math.inf])
        b[0], b[1], b[2], b[3] = min(b[0], x - r), min(b[1], y - r), max(b[2], x + r), max(b[3], y + r)
    (a0, a1, a2, a3), (b0, b1, b2, b3) = boxes.values()
    assert a2 <= b0 or b2 <= a0 or a3 <= b1 or b3 <= a1, "the two clubs' boxes don't overlap"


def test_force_and_radial_engines(s):
    run(s, "makeSample('karate')")
    for cmd in ["neatoLayout()", "neatoLayout(mode='sgd')", "sfdpLayout()", "fdpLayout(clusters=club)",
                "circoLayout()", "twopiLayout(n0)", "osageLayout(club)", "graphvizLayout('neato', mode='KK')"]:
        run(s, "for n in g.nodes: n.x = 0; n.y = 0")
        run(s, cmd)
        pts = {(round(x), round(y)) for x, y, _r in centres(s).values()}
        assert len(pts) == 34, cmd
    run(s, "neatoLayout()")
    assert overlaps(s) == 0


def test_twopi_puts_the_root_in_the_middle(s):
    run(s, "makeSample('karate')\ntwopiLayout(n0)")
    c = centres(s)
    cx = sum(x for x, _y, _r in c.values()) / len(c)
    cy = sum(y for _x, y, _r in c.values()) / len(c)
    d0 = math.hypot(c["n0"][0] - cx, c["n0"][1] - cy)
    assert d0 < min(math.hypot(x - cx, y - cy) for k, (x, y, _r) in c.items() if k in ("n33", "n32"))


def test_remove_overlap_keeps_the_shape(s):
    run(s, "makeSample('karate')\nneatoLayout()")
    before = centres(s)
    run(s, "for n in g.nodes: n.x = n.x / 5; n.y = n.y / 5")         # squeeze: lots of overlaps
    assert overlaps(s) > 10
    squeezed = centres(s)
    run(s, "prismLayout()")
    assert overlaps(s) == 0
    after = centres(s)
    # left-to-right order is mostly kept
    names = list(before)
    agree = sum((squeezed[a][0] < squeezed[b][0]) == (after[a][0] < after[b][0])
                for a, b in itertools.combinations(names, 2))
    assert agree / math.comb(len(names), 2) > 0.85
    mx = sum(x for x, _y, _r in after.values()) / 34
    mx0 = sum(x for x, _y, _r in squeezed.values()) / 34
    assert abs(mx - mx0) < 1e-6                                       # stays where it was


def test_fixed_nodes_stay_and_undo(s):
    run(s, "makeSample('karate')\nn0.fixed = true\nn0.x = 500\nn0.y = 500\nneatoLayout()")
    assert ev(s, "(n0.x, n0.y)") == pytest.approx((500, 500), abs=1)
    pos = ev(s, "(n5.x, n5.y)")
    run(s, "sfdpLayout()")
    run(s, "undo()")
    assert ev(s, "(n5.x, n5.y)") == pytest.approx(pos)


def test_needs_graphviz_message(s):
    gv._RUNNER[0] = None
    run(s, "makeSample('karate')")
    assert not s.run("dotLayout()")
    assert "this session has no Graphviz" in s.rec.of("error")[-1]["text"]   # no browser page here
    assert not s.run("graphvizLayout('bogus')")


ROW = ("addNode('a'); addNode('b'); addNode('c'); addNode('d')\n"
       "a.x = 0; a.y = 0; b.x = 100; b.y = 0; c.x = 200; c.y = 0; d.x = 100; d.y = 120\n"
       "for n in g.nodes: n.width = n.height = 20\n"
       "addEdge(a, c); addEdge(a, b); addEdge(b, d)")


def ac(s):
    return [e for e in s.graph._edges_list() if {e._n1._name, e._n2._name} == {"a", "c"}][0]


def path_of(s, e):
    c = lambda n: (n.x + n.width / 2, n.y + n.height / 2)
    return [c(e._n1), *s.graph.bends.get(e, []), c(e._n2)]


def clear_of(s, path, node, slack=0.5):
    """No piece of the path comes within the node's box."""
    x0, y0, x1, y1 = node.x - slack, node.y - slack, node.x + node.width + slack, node.y + node.height + slack
    for (px, py), (qx, qy) in zip(path, path[1:]):
        for k in range(41):
            t = k / 40
            x, y = px + (qx - px) * t, py + (qy - py) * t
            if x0 < x < x1 and y0 < y < y1:
                return False
    return True


def test_route_edges_goes_around_a_node_in_the_way(s):
    run(s, ROW)
    b = ev(s, "b")
    assert not clear_of(s, path_of(s, ac(s)), b)                  # straight: through b
    run(s, "routeEdges()")
    assert clear_of(s, path_of(s, ac(s)), b)
    assert "routed 3 edges" in " ".join(m.get("text", "") for m in s.rec.msgs)
    run(s, "routeEdges('ortho')")
    p = path_of(s, ac(s))
    assert clear_of(s, p, b)
    assert all(abs(px - qx) < 0.01 or abs(py - qy) < 0.01 for (px, py), (qx, qy) in zip(p[1:-1], p[2:-1]))   # right angles
    run(s, "undo()")
    assert clear_of(s, path_of(s, ac(s)), b) and len(path_of(s, ac(s))) > 4    # back to the curve


def test_route_some_edges_pipes_live_and_layouts(s):
    run(s, ROW)
    bd = [e for e in s.graph._edges_list() if {e._n1._name, e._n2._name} == {"b", "d"}][0]
    run(s, "(name != 'd') >> routeEdges('polyline')")                   # the edges among a, b, c
    assert s.graph.bends.get(ac(s)) and not s.graph.bends.get(bd)
    run(s, "g.edges >> routeEdges")
    assert s.graph.bends.get(bd) and s.view.routing["live"] is True
    run(s, "d.x = 100; d.y = -100")                                # a drag ends: routed again, around d too
    assert clear_of(s, path_of(s, ac(s)), ev(s, "b"))
    assert s.view.routing["live"] and s.graph.bends.get(bd)
    run(s, "circleLayout()")                                        # a layout: straight, and no longer live
    assert not s.graph.bends and s.view.routing is None
    assert not s.run("routeEdges('wavy')") and not s.run("dept >> routeEdges") and not s.run("routeEdges(padding=-1)")


def test_live_reroute_touches_only_the_routes_a_move_spoils(s):
    run(s, ROW)
    run(s, "g.edges >> routeEdges")
    before = list(s.graph.bends[ac(s)])
    run(s, "d.x = d.x + 40")                                       # d is nowhere near a-c's route
    assert s.graph.bends[ac(s)] == before
    mx, my = before[1]                                             # a quarter along, clear of a and b
    run(s, f"d.x = {mx} - d.width / 2; d.y = {my} - d.height / 2")      # dropped on a-c's route
    assert s.graph.bends[ac(s)] != before and clear_of(s, path_of(s, ac(s)), ev(s, "d"))
