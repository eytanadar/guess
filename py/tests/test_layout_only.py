"""layoutOnly: lay out some nodes, the rest stay put."""
import math

from tests.test_small_batch import _s, ev


def _edge(e):
    return math.dist((e.getNode1().x, e.getNode1().y), (e.getNode2().x, e.getNode2().y))


def _med(v):
    return sorted(v)[len(v) // 2]


def _setup():
    s = _s()
    assert s.run("forceAtlas2Layout()")
    s.run("v1.fixed = true")                       # a pin of the user's own, kept
    team = [n for n in s.graph.nodes if n.dept == "dept1"]
    others = {n._id: (n.x, n.y) for n in s.graph.nodes if n.dept != "dept1"}
    return s, team, others


def test_the_others_stay_put_and_pins_come_back():
    for lay in ("", ", circleLayout", ", 'treeLayout'", ", kkLayout"):
        s, team, others = _setup()
        assert s.run(f"layoutOnly(dept == 'dept1'{lay})"), s.rec.of("error")
        g = s.graph
        assert all((n.x, n.y) == others[n._id] for n in g.nodes if n._id in others), lay
        assert [n._name for n in g.nodes if n.fixed] == ["v1"], lay


def test_a_layout_of_its_own_is_sized_like_the_graph_and_kept_in_its_box():
    s, team, _ = _setup()
    ids = {n._id for n in team}
    xs, ys = [n.x for n in team], [n.y for n in team]
    box = (min(xs), min(ys), max(xs), max(ys))
    assert s.run("layoutOnly(dept == 'dept1', circleLayout, tidy=false)"), s.rec.of("error")
    g = s.graph
    inner = [_edge(e) for e in g.edges if e.getNode1()._id in ids and e.getNode2()._id in ids]
    rest = [_edge(e) for e in g.edges if e.getNode1()._id not in ids and e.getNode2()._id not in ids]
    assert 0.5 * _med(rest) < _med(inner) <= 1.05 * _med(rest)    # no longer than usual (the box can cap it)
    assert all(box[0] - 1e-6 <= n.x <= box[2] + 1e-6 and box[1] - 1e-6 <= n.y <= box[3] + 1e-6 for n in team)


def test_one_undo_step_and_bad_arguments():
    s, team, _ = _setup()
    before = {n._id: (n.x, n.y) for n in s.graph.nodes}
    assert s.run("layoutOnly(dept == 'dept1')")
    assert s.run("undo()") and {n._id: (n.x, n.y) for n in s.graph.nodes} == before
    assert not s.run("layoutOnly(dept == 'dept1', center)")
    assert not s.run("layoutOnly([v1])")


def test_random_layout_smooth_shortens_edges_and_stays_in_its_box():
    import numpy as np
    s = _s()
    lens = {}
    for k in (0, 3):
        assert s.run(f"randomLayout(500, 500, smooth={k})"), s.rec.of("error")
        g = s.graph
        lens[k] = np.median([_edge(e) for e in g.edges])
        assert all(-1 <= n.x <= 500 and -1 <= n.y <= 500 for n in g.nodes)
    assert lens[3] < lens[0] / 2
    s.run("v1.fixed = true\nv1.x, v1.y = 7, 9")
    assert s.run("randomLayout(smooth=2)") and (s.graph._nodes["v1"].x, s.graph._nodes["v1"].y) == (7, 9)


def test_big_generated_graphs_are_pulled_toward_neighbors_not_scattered():
    from guess.model import scatter_position
    from guess.session import Session
    from tests.test_gython import Recorder
    s = Session(Recorder())
    assert s.run("makeRMat(5000, 15000, seed=1)"), s.rec if hasattr(s, "rec") else None
    g = s.graph

    def rel():      # median edge, as a share of the drawing's diagonal
        xs, ys = [n.x for n in g.nodes], [n.y for n in g.nodes]
        return _med([_edge(e) for e in g.edges]) / math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    smoothed = rel()
    for n in g.nodes:
        n.x, n.y = scatter_position(n._name)
    assert smoothed < rel() / 3


def test_a_big_new_graph_in_the_console_is_smoothed_and_offers_a_layout():
    from guess.session import Session
    from tests.test_gython import Recorder
    r = Recorder()
    s = Session(r)
    s.current_cell = 1
    assert s.run("makeSimpleRandom(2000, 4000)")
    said = " ".join(str(m) for m in r.msgs)
    assert "pulled toward neighbors" in said and "forceAtlasGLayout()" in said
