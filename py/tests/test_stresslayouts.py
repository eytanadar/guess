"""Stress layouts ported from graphlayouts: focus, centrality, constrained stress, backbone."""
import itertools
import math

import numpy as np

from guess.stresslayouts import backbone, quadrangle_weights, union_of_max_spanning_trees
from tests.test_linked_output import _s

from pathlib import Path

KARATE = f"makeFromGDF({str(Path(__file__).resolve().parents[2] / 'cookbooks' / 'data' / 'karate.gdf')!r})"


def _hops(g, src):
    import networkx as nx
    G = nx.Graph([(e.node1.name, e.node2.name) for e in g.edges])
    return nx.single_source_shortest_path_length(G, src)


def test_focus_puts_every_node_on_the_ring_of_its_distance():
    s = _s()
    assert s.run(KARATE)
    assert s.run("focusLayout(m1)")
    g = s.graph
    c = (s.ns["m1"].x, s.ns["m1"].y)
    d = _hops(g, "m1")
    radii = {}
    for n in g.nodes:
        radii.setdefault(d[n.name], []).append(math.hypot(n.x - c[0], n.y - c[1]))
    unit = np.mean(radii[1])
    for k, rs in radii.items():
        assert max(abs(r - k * unit) for r in rs) < 0.05 * unit, k       # rings, k hops out
    ring1 = sorted(math.atan2(n.y - c[1], n.x - c[0]) for n in g.nodes if d[n.name] == 1)
    gaps = np.diff(ring1 + [ring1[0] + 2 * math.pi])
    assert unit * gaps.min() > 0.5 * s.ns["m1"].width                   # room for the nodes on the ring
    # groups: each club in its own angular sector
    assert s.run("focusLayout(m1, group=club)")
    by = {}
    for n in g.nodes:
        if n is not s.ns["m1"]:
            by.setdefault(n.club, []).append(math.degrees(math.atan2(n.y - c[1], n.x - c[0])) % 360)
    spans = sorted((min(a), max(a)) for a in by.values())
    assert spans[0][1] < spans[1][0]                                     # the sectors don't overlap
    assert not s.view.guides
    assert s.run("focusLayout(m1, rings=true)")                          # a circle through each ring
    m1 = s.ns["m1"]
    cx, cy = m1.x + m1.width / 2, m1.y + m1.height / 2
    radii = sorted({round(math.hypot(q["x1"] - cx, q["y1"] - cy), 3) for q in s.view.guides})
    assert len(radii) == max(d.values()) and abs(radii[0] - unit) < 0.05 * unit


def test_centrality_radius_follows_the_value_and_constrained_axis_follows_the_field():
    s = _s()
    assert s.run(KARATE)
    g = s.graph
    assert s.run("centralityLayout(degree)")
    top = max(g.nodes, key=lambda n: n.degree)
    r = sorted((n.degree, math.hypot(n.x - top.x, n.y - top.y)) for n in g.nodes)
    assert all(a[1] >= b[1] - 1e-6 for a, b in zip(r, r[1:]))
    assert s.run("constrainedStressLayout(x=degree)")
    xs = sorted((n.degree, n.x) for n in g.nodes)
    assert all(a[1] <= b[1] + 1e-6 for a, b in zip(xs, xs[1:]))
    assert s.run("constrainedStressLayout(y=degree)")
    ys = sorted((n.degree, -n.y) for n in g.nodes)                       # upwards
    assert all(a[1] <= b[1] + 1e-6 for a, b in zip(ys, ys[1:]))
    assert not s.run("constrainedStressLayout()")
    assert "one of x= or y=" in s.rec.of("error")[-1]["summary"]


def test_backbone_marks_edges_and_keeps_the_graph_connected():
    s = _s()
    assert s.run(KARATE)
    assert s.run("backboneLayout(keep=0.3)")
    g = s.graph
    bone = [e for e in g.edges if e.backbone]
    assert len(g.nodes) - 1 <= len(bone) < len(g.edges)               # every spanning tree, plus the top 30%
    import networkx as nx
    assert nx.is_connected(nx.Graph([(e.node1.name, e.node2.name) for e in bone]))


def test_backbone_building_blocks():
    # quadrangles through each edge, against a brute-force count
    rng = np.random.default_rng(3)
    pairs = np.array([p for p in itertools.combinations(range(9), 2) if rng.random() < 0.45])
    A = np.zeros((9, 9))
    A[pairs[:, 0], pairs[:, 1]] = A[pairs[:, 1], pairs[:, 0]] = 1
    brute = [sum(1 for x in range(9) for y in range(9) if len({a, b, x, y}) == 4 and A[b, x] and A[x, y] and A[y, a])
             for a, b in pairs]
    tot = np.zeros(9)
    for (a, b), c in zip(pairs, brute):
        tot[a] += c
        tot[b] += c
    expect = [c / math.sqrt(tot[a] * tot[b]) if tot[a] * tot[b] else 0 for (a, b), c in zip(pairs, brute)]
    assert np.allclose(quadrangle_weights(9, pairs), expect)
    # the union of maximum spanning trees: ties keep every tree's edges
    sq = np.array([[0, 1], [1, 2], [2, 3], [3, 0]])
    assert union_of_max_spanning_trees(4, sq, np.array([1.0, 1, 1, 1])).all()
    assert list(union_of_max_spanning_trees(4, sq, np.array([3.0, 2, 1, 2]))) == [True, True, False, True]
    # two dense groups joined by one edge: both groups' edges are backbone
    two = [(a, b) for grp in (range(5), range(5, 10)) for a, b in itertools.combinations(grp, 2)] + [(0, 5)]
    assert backbone(10, np.array(two), keep=0.2).sum() >= 9


def test_multilevel_layout_stacks_levels():
    s = _s()
    assert s.run(KARATE)
    assert s.run("addNodeField('lvl', INT, 1)\nfor n in g.nodes: n.lvl = 1 if n.degree > 3 else 2"), s.rec.of("error")
    for mode in ("separate", "all", "fix2"):
        assert s.run(f"multilevelLayout(lvl, {mode!r})"), s.rec.of("error")
        assert {n.zlayer for n in s.graph.nodes} == {0, 1} and s.view.guides
    assert s.run("multilevelLayout(lvl, 'fix1')"), s.rec.of("error")
    cx = {n.name: n.x + n.width / 2 for n in s.graph.nodes}
    # the planes are a linear map, so a level-2 node sits over the middle of its level-1 neighbours
    for n in s.graph.nodes:
        up = [m.name for e in n.edges for m in (e.node1, e.node2) if m is not n and m.lvl == 1]
        if n.lvl == 2 and up:
            assert abs(cx[n.name] - sum(cx[m] for m in up) / len(up)) < 1e-6
    assert not s.run("multilevelLayout(lvl, 'nope')")
