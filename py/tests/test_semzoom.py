"""Semantic zoom: labelzoom / minzoom / maxzoom fields, zoomGroups and louvainLevels
(the page decides what to draw; these check what Python sends and keeps)."""
from guess import persist
from tests.test_grouprep import karate
from tests.test_small_batch import _s, ev


def zg(s):
    return s.view.record()["zoomGroups"]


def test_zoom_limits_are_fields_and_go_in_the_records():
    s = _s()
    assert s.run("g.nodes.labelzoom = 3\n(degree > 8).labelzoom = 0\nv1.minzoom = 2\nv1.maxzoom = 6\n"
                 "g.edges.minzoom = 1.5"), s.rec.of("error")
    r = s.node_record(ev(s, "v1"))
    assert r["zn"] == 2 and r["zx"] == 6
    hub = ev(s, "[n for n in g.nodes if n.degree > 8][0]")
    assert "lz" not in s.node_record(hub)                      # 0: no limit, left out
    assert s.node_record(ev(s, "[n for n in g.nodes if n.degree <= 8][0]"))["lz"] == 3
    assert s.edge_record(ev(s, "g.edges[0]"))["zn"] == 1.5
    assert s.run("undo()") and "zn" not in s.edge_record(ev(s, "g.edges[0]"))


def test_zoom_limit_pipes():
    s = _s()
    assert s.run("degree >> labelzoom(4, 0)"), s.rec.of("error")
    lz = s.graph.node_schema["labelzoom"]
    nodes = sorted(s.graph._nodes_list(), key=lambda n: n.degree)
    assert lz.get(nodes[0]) == 4 and lz.get(nodes[-1]) == 0
    assert s.run("freq >> minzoom(2, 0)"), s.rec.of("error")
    assert not s.run("dept >> labelzoom")                        # needs numbers
    assert not s.run("zoomLimitBy(degree, limit='x')")


def test_zoom_groups_record_members_sizes_and_looks():
    s = karate()
    assert s.run("zoomGroups(louvain_class)"), s.rec.of("error")
    rec = zg(s)
    names = [g["name"] for g in rec["groups"]]
    assert names == sorted(names, key=lambda x: int(x.rsplit("_", 1)[1]))      # natural order
    assert sum(len(g["n"]) for g in rec["groups"]) == 34
    assert all("p" not in g and g["w"] > 12 and "gl" not in g for g in rec["groups"])
    # a representation: every group a pie; the graph is unchanged (no meta-nodes)
    assert s.run("zoomGroups(louvain_class, show='pie', by=half)"), s.rec.of("error")
    assert all(g["gl"]["m"] for g in zg(s)["groups"]) and len(s.graph._nodes) == 34
    assert s.run("louvainClusters() >> zoomGroups(at=2)"), s.rec.of("error")
    assert zg(s)["at"] == 2.0
    assert s.run("zoomGroups(None)") and zg(s) is None


def test_zoom_groups_follow_the_field_and_are_saved_and_undone():
    s = karate()
    assert s.run("zoomGroups(half, smallest=1)"), s.rec.of("error")
    s.flush()
    before = {g["name"]: len(g["n"]) for g in zg(s)["groups"]}
    s.rec.clear()
    assert s.run("v = g.nodes[0]\nv.half = 'b' if v.half == 'a' else 'a'"), s.rec.of("error")
    assert s.rec.of("overlay")                                   # the overlay went out again ...
    after = {g["name"]: len(g["n"]) for g in zg(s)["groups"]}
    assert after != before                                       # ... with the new members
    data = persist.serialize(s)
    t = _s()
    persist.load(t, data)
    assert {g["name"] for g in zg(t)["groups"]} == set(after)
    assert s.run("zoomGroups(None)") and s.run("undo()") and zg(s) is not None


def test_nested_levels_from_louvain():
    s = karate()
    assert s.run("fs = louvainLevels()\nzoomGroups(fs, smallest=1)"), s.rec.of("error")
    fs = ev(s, "fs")
    rec = zg(s)["groups"]
    if len(fs) > 1:                                              # karate: usually two levels
        kids = [g for g in rec if "p" in g]
        assert kids and all(set(g["n"]) <= set(rec[g["p"]]["n"]) for g in kids)
    assert ev(s, "fs[0].name") == "louvain_level1"


def test_zoom_groups_mistakes():
    s = karate()
    assert not s.run("zoomGroups(3)")
    assert not s.run("zoomGroups(louvain_class, show='matrix')")
    assert not s.run("zoomGroups(louvain_class, by=half)")       # by= needs show=
    assert not s.run("zoomGroups(louvain_class, at=0)")
    assert not s.run("zoomGroups(g.edges.weight)") if "weight" in s.graph.edge_schema else True


def test_hull_groups():
    s = karate()
    assert s.run("zoomGroups(louvain_class, show='hull')"), s.rec.of("error")
    rec = zg(s)
    assert rec["hull"] is True and all("gl" not in g for g in rec["groups"])
    assert not s.run("zoomGroups(louvain_class, show='hull', by=half)")
    assert s.run("zoomGroups(louvain_class)") and "hull" not in zg(s)


def test_transition_fades_hulls_and_spreads_the_rest():
    s = karate()
    assert s.run("zoomGroups(louvain_class, show='hull')") and zg(s).get("fade") is True
    assert s.run("zoomGroups(louvain_class)") and "fade" not in zg(s)
    assert s.run("zoomGroups(louvain_class, transition='fade')") and zg(s)["fade"] is True
    assert s.run("zoomGroups(louvain_class, show='hull', transition='spread')") and "fade" not in zg(s)
    assert not s.run("zoomGroups(louvain_class, transition='zoom')")
    # collapsing to a hull, and expanding it, fade too
    s.rec.clear()
    assert s.run("grp = collapse(louvain_class == 0, show='hull')\nexpand(grp)\ngrp2 = collapse(louvain_class == 1)"), s.rec.of("error")
    moves = s.rec.of("groupMotion")
    assert [m.get("fade", False) for m in moves] == [True, True, False]
    assert [m["opening"] for m in moves] == [False, True, False]

