"""Time analyses: statsOverTime, hopPlot / effectiveDiameter, temporalMotifs,
trackCommunities (guess.snaptime)."""
import itertools
import random

import pytest

from guess import igr, snaptime
from guess.snaptime import eff_diameter, motif_counts, track
from tests.test_small_batch import _s, ev


def _t(code=""):
    s = _s()
    snaptime.install(s)
    if code:
        assert s.run(code), s.rec.of("error")
    return s


# ---- brute force motif classification (independent of SNAP's fast counters)

TRI = {("ij", "kj", "ik"): (0, 2), ("ij", "kj", "ki"): (0, 3), ("ij", "jk", "ik"): (1, 2), ("ij", "jk", "ki"): (1, 3),
       ("ij", "ki", "jk"): (2, 4), ("ij", "ki", "kj"): (2, 5), ("ij", "ik", "jk"): (3, 4), ("ij", "ik", "kj"): (3, 5)}
STAR = {("mid", 1, 1, 1): (0, 0), ("mid", 1, 1, 0): (0, 1), ("pos", 1, 1, 0): (0, 4), ("pos", 1, 1, 1): (0, 5),
        ("mid", 1, 0, 1): (1, 0), ("mid", 1, 0, 0): (1, 1), ("pos", 1, 0, 0): (1, 4), ("pos", 1, 0, 1): (1, 5),
        ("mid", 0, 1, 0): (2, 0), ("mid", 0, 1, 1): (2, 1), ("pos", 0, 1, 0): (2, 2), ("pos", 0, 1, 1): (2, 3),
        ("mid", 0, 0, 0): (3, 0), ("mid", 0, 0, 1): (3, 1), ("pos", 0, 0, 0): (3, 2), ("pos", 0, 0, 1): (3, 3),
        ("pre", 0, 1, 0): (4, 2), ("pre", 0, 1, 1): (4, 3), ("pre", 1, 0, 0): (4, 4), ("pre", 1, 0, 1): (4, 5),
        ("pre", 0, 0, 0): (5, 2), ("pre", 0, 0, 1): (5, 3), ("pre", 1, 1, 0): (5, 4), ("pre", 1, 1, 1): (5, 5)}


def brute(events, delta):
    evs = sorted((t, k, a, b) for k, (t, a, b) in enumerate(events) if a != b)
    grid = [[0] * 6 for _ in range(6)]
    for x, y, z in itertools.combinations(evs, 3):
        if z[0] - x[0] > delta:
            continue
        es = [(e[2], e[3]) for e in (x, y, z)]
        nodes = {v for e in es for v in e}
        if len(nodes) == 2:
            same = [e == es[0] for e in es]
            cell = {(True, False, True): (4, 0), (True, False, False): (4, 1),
                    (True, True, True): (5, 0), (True, True, False): (5, 1)}[tuple(same)]
        elif len(nodes) == 3:
            pairs = [frozenset(e) for e in es]
            if len(set(pairs)) == 3:
                i, j = es[0]
                k = (nodes - {i, j}).pop()
                name = {i: "i", j: "j", k: "k"}
                cell = TRI[tuple(name[a] + name[b] for a, b in es)]
            else:
                c = set(es[0]) & set(es[1]) & set(es[2])
                c = c.pop()
                dirs = [0 if a == c else 1 for a, _ in es]
                kind = "pre" if pairs[0] == pairs[1] else "pos" if pairs[1] == pairs[2] else "mid"
                cell = STAR[(kind, *dirs)]
        else:
            continue
        grid[cell[0]][cell[1]] += 1
    return grid


def test_ping_pong_is_the_two_node_motif():
    g = motif_counts([(1, 0, 1), (2, 1, 0), (3, 0, 1)], 5)
    assert g[4][0] == 1 and sum(map(sum, g)) == 1
    assert sum(map(sum, motif_counts([(1, 0, 1), (2, 1, 0), (30, 0, 1)], 5))) == 0     # outside delta
    g = motif_counts([(1, 0, 1), (2, 1, 2), (3, 2, 0)], 5)                             # i->j, j->k, k->i: cycle
    assert g[1][3] == 1 and sum(map(sum, g)) == 1


@pytest.mark.parametrize("seed", range(6))
def test_fast_counts_match_brute_force(seed):
    rng = random.Random(seed)
    n = rng.choice([3, 4, 6])
    events = [(rng.randint(0, 30), rng.randrange(n), rng.randrange(n)) for _ in range(40)]
    for delta in (0, 3, 10):
        assert motif_counts(events, delta) == brute(events, delta)


def test_temporal_motifs_command_on_a_graph():
    s = _t("newGraph('t')\nEdge.t = 0\nfor nm in 'abc': addNode(nm)\n"
           "addDirectedEdge(a, b).t = 1\naddDirectedEdge(b, a).t = 2\naddDirectedEdge(a, b).t = 3\n"
           "addDirectedEdge(b, c).t = 50")
    s.rec.clear()
    grid = ev(s, "temporalMotifs(t, 5)")
    assert grid[4][0] == 1 and sum(map(sum, grid)) == 1
    assert s.rec.of("out")                               # the grid is printed
    assert not s.run("temporalMotifs(t, -1)")


def test_effective_diameter_and_hop_plot():
    assert abs(eff_diameter([3, 4, 2]) - 1.55) < 1e-9     # path a-b-c, as SNAP interpolates
    s = _t("newGraph('p')\nfor i in range(4): addNode('n%d' % i)\n"
           "addEdge(n0, n1); addEdge(n1, n2); addEdge(n2, n3)")
    d = ev(s, "effectiveDiameter()")
    pts = ev(s, "hopPlot()")
    assert pts[-1] == (3, 1.0) and pts[0] == (0, 0.25)
    old = igr.ENABLED[0]
    try:                                                  # pure-Python BFS agrees with igraph
        igr.ENABLED[0] = False
        assert ev(s, "effectiveDiameter()") == d and ev(s, "hopPlot()") == pts
        s2 = _t()
        full = ev(s2, "effectiveDiameter()")
        igr.ENABLED[0] = old
        assert ev(s2, "effectiveDiameter()") == full
        assert abs(ev(s2, "effectiveDiameter(samples=100)") - full) < 1.0
    finally:
        igr.ENABLED[0] = old


def test_stats_over_time_densifies():
    s = _t()
    s.run("newGraph('pa')\nEdge.year = 0")
    g = s.graph
    rng = random.Random(1)
    nodes = [g.addNode("v0"), g.addNode("v1")]
    g.addEdge(nodes[0], nodes[1], False, year=0)
    ends = [nodes[0], nodes[1]]
    for t in range(1, 600):                 # forest-fire-ish: each new node links to more as time goes on
        v = g.addNode(f"v{len(nodes)}")
        k = 1 + int(t ** 0.5 / 4)
        for u in {rng.choice(ends) for _ in range(k)}:
            g.addEdge(v, u, False, year=t)
            ends += [u, v]
        nodes.append(v)
    s.rec.clear()
    rows = ev(s, "statsOverTime(year, steps=8)").value
    assert len(rows) == 8 and rows[-1]["nodes"] == 601 and rows[-1]["giant"] == 1.0
    a, _ = snaptime.densification(rows)
    assert a > 1.05
    texts = " ".join(m.get("text", "") for m in s.rec.of("text"))
    assert "densification" in texts
    assert {m["title"] for m in s.rec.msgs if m.get("type") == "chart"} >= {"Densification", "Growth over time"}


def test_stats_over_time_states_and_node_field():
    s = _t()
    s.run("saveState(1)\nremove(v1)\nsaveState(2)")
    rows = ev(s, "statsOverTime(states=true, measures=['nodes', 'edges', 'giant'])").value
    assert [r["state"] for r in rows] == [1, 2] and rows[0]["nodes"] == rows[1]["nodes"] + 1
    rows = ev(s, "statsOverTime(freq, steps=4, measures='edges')").value
    assert rows[-1]["edges"] == len(s.graph.edges)
    assert not s.run("statsOverTime(freq, measures='bogus')")


def test_track_communities_merge_and_split():
    A = {"x": {1, 2, 3, 4}, "y": {5, 6, 7, 8}, "z": {9, 10}}
    B = {"m": {1, 2, 3, 4, 5, 6, 7, 8}, "n": {11, 12}}           # x+y merge, z dies, n born
    C = {"p": {1, 2, 3, 4}, "q": {5, 6, 7, 8, 13}, "n": {11}}    # split again; n shrinks
    ids, rows = track([A, B, C])
    ev_ = {(r["step"], r["community"]): r["event"] for r in rows}
    merged = ids[1]["m"]
    assert merged in (ids[0]["x"], ids[0]["y"])
    assert ev_[(1, merged)] == "merge" and ev_[(1, ids[0]["z"])] == "death" and ev_[(1, ids[1]["n"])] == "birth"
    assert ev_[(2, ids[2]["p"])] == "split" and ev_[(2, ids[2]["q"])] == "split"
    assert merged in (ids[2]["p"], ids[2]["q"]) and ids[2]["p"] != ids[2]["q"]
    assert ev_[(2, ids[2]["n"])] == "shrink" and ids[2]["n"] == ids[1]["n"]


def test_track_communities_command_stores_ids():
    s = _t("newGraph('c')\nNode.grp = 0\nfor i in range(12): addNode('n%d' % i)")
    for k, layout in enumerate([[0] * 6 + [1] * 6, [0] * 12, [0] * 6 + [2] * 6]):
        code = "\n".join(f"n{i}.grp = {v}" for i, v in enumerate(layout))
        assert s.run(code + f"\nsaveState({k})"), s.rec.of("error")
    s.rec.clear()
    out = ev(s, "trackCommunities(grp)")
    events = [(r["from_state"], r["event"]) for r in out]
    assert (0, "merge") in events and (1, "split") in events
    assert ev(s, "n0.community_track") == ev(s, "n0[0].community_track")    # stored in every state
    assert s.rec.of("out")
    assert not s.run("trackCommunities(grp, states=[0])")


def test_timings_for_realistic_sizes():
    import time
    rng = random.Random(0)
    n = 2000
    events = [(rng.random() * 1e5, rng.randrange(n), rng.randrange(n)) for _ in range(30000)]
    t0 = time.time()
    grid = motif_counts(events, 1000)
    assert sum(map(sum, grid)) > 0 and time.time() - t0 < 30


def test_stats_over_time_density_is_density():
    # directed: ordered pairs over n(n-1), as density(); it used to count undirected pairs over n(n-1)/2
    import os
    data = os.path.join(os.path.dirname(__file__), "..", "..", "cookbooks", "data", "mcfarland-classroom.gdf")
    s = _s()
    assert s.run(f"makeFromGDF({data!r})\nmakeSnapshots(minute, step=10, window=10, start=0, end=50)"), \
        s.rec.of("error")
    rows = ev(s, "statsOverTime(states=true, measures=['density'], show=false)")
    assert s.run("showTime(10, minute, window=10)\nwith shownOnly():\n    d10 = density()"), s.rec.of("error")
    assert rows[0]["state"] == 10 and rows[0]["density"] == round(ev(s, "d10"), 6) == 0.223684


def test_hyperanf_matches_exact():
    """approx=true (HyperANF) within a few percent of the exact numbers; seeded, so repeatable."""
    import numpy as np
    from guess.snaptime import hyperanf
    assert np.allclose(hyperanf(3, [0, 1], [1, 2]), [3, 2, 1], rtol=0.05)   # a -> b -> c: pairs at 0, 1, 2 hops
    s = _t("makeSimpleRandom(400, 1200)")
    for c in ("averagePathLength()", "effectiveDiameter()"):
        e, a = ev(s, c), ev(s, c[:-1] + "approx=true)")
        assert abs(a / e - 1) < 0.05, (c, e, a)
    assert ev(s, "averagePathLength(approx=true, seed=1)") != ev(s, "averagePathLength(approx=true)")
    pts = ev(s, "hopPlot(approx=true, show=false)")
    assert abs(pts[-1][1] - ev(s, "hopPlot(show=false)")[-1][1]) < 0.05
    assert not s.run("averagePathLength(approx=true, weight=weight)")
    s = _t("newGraph('p')\nfor i in range(3): addNode('n%d' % i)\naddDirectedEdge(n0, n1); addDirectedEdge(n1, n2)")
    assert abs(ev(s, "averagePathLength(directed=true, approx=true)") - 4 / 3) < 0.05
