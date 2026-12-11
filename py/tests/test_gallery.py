"""Galleries: groups >> gallery, stateGallery's film strip, clusterGallery (clusterView)."""
from tests.test_small_batch import _s


def _tiles(s):
    return [m for m in s.rec.msgs if m.get("type") == "tiles"]


def test_groups_go_in_a_gallery_on_either_side():
    s = _s()
    assert s.run("groupBy(dept) >> gallery"), s.rec.of("error")
    t = _tiles(s)[-1]
    assert len(t["tiles"]) == 21 and "side" not in t
    first = t["tiles"][0]
    assert first["q"] == "dept == 'dept0'" and first["label"] == "dept0"
    assert s.run("louvainClusters(seed=1) >> gallery(side='bottom', count=5)")
    t = _tiles(s)[-1]
    assert t["side"] == "bottom" and len(t["tiles"]) == 5 and "q" not in t["tiles"][0]
    assert s.run("(dept == 'dept1') >> gallery") and len(_tiles(s)[-1]["tiles"]) == 1   # a set: one drawing
    assert not s.run("groupBy(dept) >> gallery(side='top')")


def test_state_gallery_is_a_film_strip_of_frames_that_morph():
    s = _s()
    assert s.run("saveState(1999)\nremove(dept == 'dept1')\nsaveState('later')\nstateGallery()"), s.rec.of("error")
    t = _tiles(s)[-1]
    assert t["side"] == "bottom" and [x["label"] for x in t["tiles"]] == ["1999", "later"]
    a, b = t["tiles"]
    assert a["code"] == "morph(1999)" and b["code"] == "morph('later')"
    assert len(a["nids"]) == 402 and len(b["nids"]) < 402 and len(a["nodes"]) == 4 * 402
    assert s.run("stateGallery(side='right', columns=1)") and _tiles(s)[-1].get("side") is None
    s.rec.clear()
    assert s.run("stateGallery(pictures=true)") and s.rec.of("gallery")       # the older picture gallery


def test_cluster_gallery_keeps_its_old_name():
    s = _s()
    assert s.run("clusterView(dept)") and s.run("clusterGallery(dept, side='bottom')")
    assert _tiles(s)[-1]["side"] == "bottom" and _tiles(s)[-1]["id"] == _tiles(s)[-2]["id"]
