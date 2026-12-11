"""clusterView, showMotifs(panel=true) and sideBySide."""
import pytest

from tests.test_small_batch import _s


def _tiles(s):
    return [m for m in s.rec.msgs if m.get("type") == "tiles"]


def test_cluster_view_tiles_order_columns_live():
    s = _s()
    assert s.run("louvainClusters(seed=1)\nclusterView()"), s.rec.of("error")
    t = _tiles(s)[-1]
    sizes = [len(x["nodes"]) // 4 for x in t["tiles"]]
    assert sizes == sorted(sizes, reverse=True) and t["canLive"] and not t["live"]
    first = t["tiles"][0]
    assert all(k == "n" or k == "e" for k, _ in first["ids"]) and first["q"].startswith("louvain_class ==")
    assert all(a < sizes[0] and b < sizes[0] for a, b in zip(first["edges"][::2], first["edges"][1::2]))
    assert s.run("clusterView(order='-size', columns=1, live=true, relayout=true)")
    t = _tiles(s)[-1]
    assert [len(x["nodes"]) // 4 for x in t["tiles"]] == sorted(sizes)[:len(t["tiles"])]
    assert t["columns"] == 1 and t["live"]
    n = len(_tiles(s))
    assert s.run("v1.color = red")                     # live: redrawn after a change
    assert len(_tiles(s)) > n
    assert s.run("clusterView(order='value')")
    labels = [x["label"] for x in _tiles(s)[-1]["tiles"]]
    assert labels[:11] == [str(i) for i in range(11)]  # numbers in number order
    assert not s.run("clusterView(order='nope')")
    assert not s.run("clusterView(weight)")            # an edge field


def test_motifs_in_the_panel_leave_the_graph_alone():
    s = _s()
    before = len(s.graph._nodes_list())
    assert s.run("showMotifs(3, panel=true)"), s.rec.of("error")
    t = _tiles(s)[-1]
    assert [x["label"] for x in t["tiles"]] == ["open triad (path)", "triangle"]
    assert len(s.graph._nodes_list()) == before


def test_side_by_side_sends_a_state_with_live_ids():
    s = _s()
    assert not s.run("sideBySide()")                   # nothing saved yet
    assert s.run("v1.color = red\nsaveState('before')\nv1.color = blue\nsideBySide()")
    assert [m for m in s.rec.msgs if m.get("type") == "split"][-1] == {"type": "split", "right": "before", "left": None}
    sc = s.state_scene(s.graph.states["before"])
    v1 = s.graph._nodes["v1"]
    rec = next(r for r in sc["nodes"] if r["i"] == v1._id)
    assert rec["c"] == 0xFF0000 and v1.color == "blue"        # the state's colour; the live node untouched
    assert len(sc["edges"]) == len(s.graph._edges_list())
    assert s.run("sideBySide(false)")
    assert [m for m in s.rec.msgs if m.get("type") == "split"][-1]["right"] is None
    with pytest.raises(Exception):
        s.graph.state_lookup("nope")
