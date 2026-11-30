"""Layer comparison, edge curvature and centrality ranges."""
import pytest

from tests.test_linked_output import _s


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def test_layer_stats_on_a_two_layer_multiplex():
    s = _s()
    ok(s, "remove(list(g.nodes))\nEdge.kind = ''\nfor a, b, k in [('a','b','work'), ('b','c','work'), ('a','b','home'), ('c','d','home')]:\n"
          "    addEdge(addNode(a), addNode(b), kind=k)\n"
          "r = layerStats(kind)")
    r = s.ns["r"]
    assert r["layers"]["work"]["edges"] == 2 and r["layers"]["home"]["nodes"] == 4
    assert r["overlap"][("home", "work")] == pytest.approx(1 / 3)       # a-b in both of 3 pairs
    nodes = {n.name: n for n in s.graph._nodes_list()}
    # b: 2 work edges, 1 home edge -> 2 * (1 - (4/9 + 1/9)) = 8/9; d: only home -> 0
    assert nodes["b"].participation == pytest.approx(8 / 9) and nodes["d"].participation == 0
    assert nodes["b"].layercount == 2 and nodes["d"].layercount == 1
    assert sorted(e.multiplexity for e in s.graph._edges_list()) == [1, 1, 2, 2]
    assert not s.run("layerStats(degree)")


def test_curvature_is_positive_in_groups_and_negative_on_bridges():
    s = _s()
    ok(s, "remove(list(g.nodes))\nfor a, b in [(1,2),(1,3),(2,3),(1,4),(2,4),(3,4),(5,6),(5,7),(6,7),(5,8),(6,8),(7,8),(1,5)]:\n"
          "    addEdge(addNode(str(a)), addNode(str(b)))\n"
          "bridge = edgeBetween('1', '5')[0]\ninner = edgeBetween('2', '3')[0]")
    b, i = s.ns["bridge"], s.ns["inner"]
    assert b.forman == 4 - 4 - 4 and i.forman == 4 - 3 - 3 + 3 * 2
    assert b.ricci < 0 < i.ricci


def test_ricci_matches_a_worked_example():
    # path a - b - c: m_a = {a: .5, b: .5}, m_b = {b: .5, a: .25, c: .25}; moving costs 0.5
    s = _s()
    ok(s, "remove(list(g.nodes))\ne = addEdge(addNode('a'), addNode('b'))\naddEdge('b', addNode('c'))")
    assert s.ns["e"].ricci == pytest.approx(0.5)


def test_ricci_agrees_with_a_linear_program():
    scipy = pytest.importorskip("scipy")
    import networkx as nx
    from scipy.optimize import linprog
    s = _s()
    gr = s.graph
    nb = {n: {e.opposite(n) for e in n._inc.values()} - {n} for n in gr._nodes_list()}
    G = nx.Graph([(a, b) for a in nb for b in nb[a]])
    dist = dict(nx.all_pairs_shortest_path_length(G))
    for e in gr._edges_list()[:15]:
        a, b = e._n1, e._n2
        src = {a: 0.5, **{x: 0.5 / len(nb[a]) for x in nb[a]}}
        dst = {b: 0.5, **{y: 0.5 / len(nb[b]) for y in nb[b]}}
        xs, ys = list(src), list(dst)
        cost = [dist[x][y] for x in xs for y in ys]
        A = [[1.0 if i == r else 0.0 for i in range(len(xs)) for _ in ys] for r in range(len(xs))]
        A += [[1.0 if j == c else 0.0 for _ in xs for j in range(len(ys))] for c in range(len(ys))]
        w = linprog(cost, A_eq=A, b_eq=[src[x] for x in xs] + [dst[y] for y in ys]).fun
        assert e.ricci == pytest.approx(1 - w, abs=1e-9)
    assert scipy


def test_centrality_range_gives_ranges_and_top_shares():
    s = _s()
    ok(s, "r = centralityRange(betweenness, trials=12, top=3)")
    r = s.ns["r"]
    nodes = s.graph._nodes_list()
    assert len(r) == len(nodes)
    assert all(lo <= hi for lo, hi in r.values())
    assert all(0 <= n.betweenness_top <= 1 for n in nodes)
    assert sum(n.betweenness_top for n in nodes) == pytest.approx(3)        # 3 places per trial
    edges = len(s.graph._edges_list())
    ok(s, "r2 = centralityRange(pagerank, trials=5, show=False)")
    assert len(s.graph._edges_list()) == edges                               # the graph isn't changed
    assert not s.run("centralityRange(dept)")
    assert not s.run("centralityRange(betweenness, drop=1.5)")


def test_ricci_layout_stretches_the_bridge_and_parts_the_groups():
    s = _s()
    ok(s, "remove(list(g.nodes))\nfor a, b in [(1,2),(1,3),(2,3),(1,4),(2,4),(3,4),(5,6),(5,7),(6,7),(5,8),(6,8),(7,8),(1,5)]:\n"
          "    addEdge(addNode(str(a)), addNode(str(b)))\n"
          "ricciLayout()\nbridge = edgeBetween('1', '5')[0]\ninner = edgeBetween('2', '3')[0]")
    b, i = s.ns["bridge"], s.ns["inner"]
    assert b.ricciflow > 1 > i.ricciflow
    nodes = {n.name: n for n in s.graph._nodes_list()}
    d = lambda u, v: ((nodes[u].x - nodes[v].x) ** 2 + (nodes[u].y - nodes[v].y) ** 2) ** 0.5   # noqa: E731
    assert d("1", "5") > 2 * d("2", "3")                                     # the tie between groups is long


def test_ricci_flow_with_equal_lengths_matches_ricci():
    import numpy as np
    from guess.netstats import ricci_flow
    s = _s()
    gr = s.graph
    idx = {n: k for k, n in enumerate(gr._nodes_list())}
    pairs = sorted({tuple(sorted((idx[e._n1], idx[e._n2]))) for e in gr._edges_list() if e._n1 is not e._n2})
    w, _ = ricci_flow(len(idx), np.array(pairs), iterations=1)
    k = {tuple(sorted((idx[e._n1], idx[e._n2]))): e.ricci for e in gr._edges_list() if e._n1 is not e._n2}
    expect = np.array([1 - k[pr] for pr in pairs])                    # one round from lengths 1
    expect = np.maximum(expect, 1e-3)
    assert np.allclose(w, expect * len(w) / expect.sum())
