"""Dynamic networks: film-strip changes, makeSnapshots, online layoutStates, plotFlow, polar morph/recenter."""
import math

from tests.test_small_batch import _s

TIMED = """import random
random.seed(1)
addEdgeField("t", INTEGER, 0)
for e in g.edges:
    e.t = random.randint(2000, 2009)
"""


def _tiles(s):
    return [m for m in s.rec.msgs if m.get("type") == "tiles"][-1]["tiles"]


def test_film_strip_marks_what_came_and_went():
    s = _s()
    assert s.run("saveState(1)\nremove(dept == 'dept1')\nsaveState(2)\nstateGallery()")
    a, b = _tiles(s)
    assert "added" not in a                                          # nothing before the first frame
    assert b["added"] == [] and len(b["ghosts"]) == 3 * (402 - 359) and b["caption"] == "+0 −43 nodes"
    assert s.run("stateGallery([2, 1])")
    a, b = _tiles(s)
    assert len(b["added"]) == 43 and b["addedEdges"] and b["ghosts"] == []
    assert s.run("stateGallery(changes=false)") and "added" not in _tiles(s)[1]


def test_make_snapshots_growing_and_windowed():
    s = _s()
    assert s.run(TIMED + "_g = makeSnapshots(t, step=2)\n_w = makeSnapshots(t, step=2, window=2)"), s.rec.of("error")
    assert s.ns["_g"] == [2000, 2002, 2004, 2006, 2008, 2010]
    st = s.ns["g"].states
    edges = lambda k: sum(v.get("visible", True) for v in st[k].edges.values())      # noqa: E731
    # windowed: each state has only the last two years; the growing run was overwritten, so redo it
    win = [edges(k) for k in s.ns["_w"]]
    assert s.run("makeSnapshots(t, step=2)")
    grow = [edges(k) for k in s.ns["_g"]]
    assert grow == sorted(grow) and grow[-1] == 725 and sum(win[1:]) <= 725 and max(win) < 725
    assert s.run("_n = makeSnapshots(t, steps=3)") and len(s.ns["_n"]) == 3
    assert not s.run("makeSnapshots(t, step=0)") and not s.run("makeSnapshots(nope)")


def test_online_layout_states_freezes_old_nodes_at_full_stability():
    s = _s()
    assert s.run("makeGrowingNetwork(80, m=2, seed=1)\nfor k in [20, 40, 60, 80]:\n    revealUpTo(k)\n    saveState(k)")
    moved = {}
    for st in (0, 0.5, 1):
        assert s.run(f"_r = layoutStates(stability={st}, online=true)"), s.rec.of("error")
        moved[st] = sum(r["moved"] for r in s.ns["_r"].value[1:])
    assert moved[1] < 1e-6 < moved[0.5] < moved[0]


def test_plot_flow_columns_and_bands():
    s = _s()
    assert s.run("saveState(1)\nremove(dept == 'dept1')\nsaveState(2)\n_c = plotFlow(dept)"), s.rec.of("error")
    c = [m for m in s.rec.msgs if m.get("kind") == "flow"][-1]
    a, b = c["columns"]
    assert [x["label"] for x in c["columns"]] == ["1", "2"] and len(a["groups"]) == 12   # 11 + (other)
    assert sum(x["size"] for x in a["groups"]) == 402 and sum(x["size"] for x in b["groups"]) == 359
    assert sum(f["size"] for f in c["flows"]) == 359 and all(f["from"][0] == 0 for f in c["flows"])
    assert not s.run("plotFlow(dept, states=[1])")


def test_polar_morph_and_recenter():
    s = _s()
    assert s.run("saveState('r')\ncircleLayout()\nmorph('r', path='polar', center=v1)")
    m = [x for x in s.rec.msgs if x.get("morph")][-1]["morph"]
    assert len(m["polar"]) == 2 and not s.run("morph('r', path='wiggly')")
    assert s.run("import math")
    assert s.run("_a = (v1.x + v1.width / 2, v1.y + v1.height / 2)\nrecenter(v1)\n"
                 "_b = (v1.x + v1.width / 2, v1.y + v1.height / 2)\n_n = [n for n in v1.neighbors() if n is not v1][0]\n"
                 "_d = math.atan2(v1.y - _n.y, v1.x - _n.x)\nrecenter(_n)\n_e = math.atan2(v1.y - _n.y, v1.x - _n.x)\n"
                 "_c = (_n.x + _n.width / 2, _n.y + _n.height / 2)")
    assert max(abs(p - q) for p, q in zip(s.ns["_a"], s.ns["_b"])) < 1e-6       # the first center stays put
    assert max(abs(p - q) for p, q in zip(s.ns["_c"], s.ns["_b"])) < 1e-6       # the new one takes its place
    assert abs(math.remainder(s.ns["_d"] - s.ns["_e"], 2 * math.pi)) < 1e-6      # the old center keeps its bearing


def test_layout_states_groups_keep_communities_together():
    import numpy as np
    s = _s()
    assert s.run("louvainClusters(seed=1)\nsaveState(1)\nremove(dept == 'dept1')\nlouvainClusters(seed=2)\nsaveState(2)\n"
                 "trackCommunities(louvain_class, show=false)")

    def spread():
        groups = {}
        for n, v in s.ns["g"].states[2].nodes.items():
            if v.get("visible", True):
                groups.setdefault(v.get("community_track"), []).append((v["x"], v["y"]))
        return np.mean([np.mean(np.hypot(*(np.array(p) - np.mean(p, 0)).T)) for p in groups.values() if len(p) > 2])
    assert s.run("layoutStates(stability=0.5)")
    plain = spread()
    assert s.run("layoutStates(stability=0.5, groups=community_track)")
    assert spread() < 0.8 * plain
    assert not s.run("layoutStates(groups=community_track, online=true)")


def test_plot_trajectory_follows_a_node():
    s = _s()
    assert s.run("saveState(1)\nremove(dept == 'dept1')\nsaveState(2)\nplotTrajectory(sortBy(degree)[-3:])")
    c = [m for m in s.rec.msgs if m.get("kind") == "line"][-1]
    assert len(c["series"]) == 3 and all(len(x["points"]) == 2 for x in c["series"])
    assert not s.run("plotTrajectory(v1, measure='nope')") and not s.run("plotTrajectory(v1, states=[1])")


def test_cluster_states_smooth_and_only_what_each_state_shows():
    s = _s()
    assert s.run("import random\nrandom.seed(1)\nes = list(g.edges)\nfor k in range(5):\n"
                 "    for e in random.sample(es, 30):\n        e.visible = False\n    saveState(k)")
    assert s.run("_a = clusterStates(smooth=false).value\n_b = clusterStates().value"), s.rec.of("error")
    a, b = s.ns["_a"], s.ns["_b"]
    assert a[0]["nmi"] is None and len({r["groups"] for r in a}) > 1            # hidden edges don't count
    assert sum(r["nmi"] for r in b[1:]) >= sum(r["nmi"] for r in a[1:])
    assert s.run("_x = leiden_class[3]") and set(s.ns["g"].states) == {0, 1, 2, 3, 4}


def test_shown_only_and_analyze_states():
    s = _s()
    assert s.run("(dept == 'dept2').visible = false\nwith shownOnly():\n    _n = len(g.nodes)\n_m = len(g.nodes)\n_e = len(g.edges)")
    assert s.ns["_n"] == 365 and s.ns["_m"] == 402 and s.ns["_e"] == 725
    assert s.run("(dept == 'dept2').visible = true\nsaveState(1)\n(dept == 'dept1').visible = false\nsaveState(2)\n"
                 "loadState(1)\n_p = v1.pagerank\nanalyzeStates(pagerank)"), s.rec.of("error")
    st, v1 = s.ns["g"].states, s.ns["v1"]
    assert abs(st[1].nodes[v1]["pagerank"] - s.ns["_p"]) < 1e-12              # all shown: as before
    assert abs(st[2].nodes[v1]["pagerank"] - s.ns["_p"]) > 1e-6               # dept1 hidden: counted without it
    assert set(st) == {1, 2} and not s.run("analyzeStates(42)")


def test_plot_line_links():
    s = _s()
    assert s.run("plotLine({'a': [(0, 1), (1, 2)]}, links={'a': [v1]})")
    c = [m for m in s.rec.msgs if m.get("kind") == "line"][-1]
    assert c["series"][0]["of"] == [["n", s.ns["v1"]._id]]


def test_make_snapshots_start_and_end_on_a_time_field():
    s = _s()
    assert s.run(TIMED + "_w = makeSnapshots(t, step=3, window=3, start=1999, end=2008)"), s.rec.of("error")
    assert s.ns["_w"] == [2002, 2005, 2008]          # the state at 1999 would be empty: left out
    st = s.ns["g"].states
    edges = lambda k: sum(v.get("visible", True) for v in st[k].edges.values())      # noqa: E731
    assert s.run("_late = len([e for e in g.edges if e.t == 2009])")
    assert sum(edges(k) for k in s.ns["_w"]) == 725 - s.ns["_late"]       # (1999, 2002], (2002, 2005], (2005, 2008]
    assert not s.run("makeSnapshots(t, start=2005, end=2001)")
    assert not s.run("makeSnapshots(t, rule='all')")
