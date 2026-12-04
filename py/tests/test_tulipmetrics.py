import itertools

import pytest

from tests.test_netops import ev, graph, node
from tests.test_small_batch import _s


def binary_tree(depth):
    return [(f"t{i}", f"t{2 * i + c}") for i in range(1, 2 ** depth) for c in (0, 1)]


def two_cliques():
    a = [(f"a{i}", f"a{j}") for i, j in itertools.combinations(range(5), 2)]
    b = [(f"b{i}", f"b{j}") for i, j in itertools.combinations(range(5), 2)]
    return a + b + [("a0", "b0")]


@pytest.mark.parametrize("directed", [False, True])
def test_strahler_binary_tree(directed):
    s = _s()
    graph(s, binary_tree(3), directed=directed)
    assert s.run("strahler()"), s.rec.of("error")
    assert node(s, "t1", "strahler_number") == 4
    assert node(s, "t2", "strahler_number") == 3
    assert node(s, "t8", "strahler_number") == 1


def test_strahler_unequal_children_and_root():
    s = _s()
    # r has a leaf child and a branching child: max is unique, so r keeps 2
    graph(s, [("r", "x"), ("r", "y"), ("y", "p"), ("y", "q"), ("p", "q")])
    assert s.run("strahler(root=r)"), s.rec.of("error")     # cyclic: BFS tree from r
    assert node(s, "r", "strahler_number") == 2
    assert node(s, "y", "strahler_number") == 2
    assert node(s, "p", "strahler_number") == 1
    assert not s.run("strahler(root=12)")


def test_dag_level_diamond():
    s = _s()
    graph(s, [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("a", "d"), ("d", "e")], directed=True)
    assert s.run("dagLevel()"), s.rec.of("error")
    assert [node(s, x, "dag_level") for x in "abcde"] == [0, 1, 1, 2, 3]
    assert s.run("addDirectedEdge(e, a)")
    assert not s.run("dagLevel()")                          # now cyclic
    graph(s, [("a", "b")])
    assert not s.run("dagLevel()")                          # undirected


def test_second_order_star():
    s = _s()
    graph(s, [("c", f"l{i}") for i in range(5)] + [("x", "y")])
    assert s.run("addNode('z')\nsecondOrderCentrality()"), s.rec.of("error")
    assert node(s, "c", "second_order") < node(s, "l0", "second_order")
    assert node(s, "z", "second_order") == 0
    assert node(s, "x", "second_order") == pytest.approx(node(s, "y", "second_order"))


def test_second_order_matches_networkx():
    nx = pytest.importorskip("networkx")
    edges = [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "d"), ("b", "g")]
    s = _s()
    graph(s, edges)
    assert s.run("secondOrderCentrality()"), s.rec.of("error")
    want = nx.second_order_centrality(nx.Graph(edges))
    for k, v in want.items():
        assert node(s, k, "second_order") == pytest.approx(v, rel=1e-5)


def test_edge_strength_and_clusters():
    s = _s()
    graph(s, two_cliques())
    assert s.run("edgeStrength()"), s.rec.of("error")
    inside = ev(s, "[e for e in g.edges if {e.node1.name, e.node2.name} == {'a1', 'a2'}][0].edge_strength")
    across = ev(s, "[e for e in g.edges if {e.node1.name, e.node2.name} == {'a0', 'b0'}][0].edge_strength")
    assert across == 0 and inside > 0.5
    assert s.run("strengthClusters()"), s.rec.of("error")
    cls = [node(s, f"{p}{i}", "strength_class") for p in "ab" for i in range(5)]
    assert len(set(cls[:5])) == 1 and len(set(cls[5:])) == 1 and cls[0] != cls[5]


def test_convolution_clusters_bimodal():
    s = _s()
    vals = [1.0, 1.2, 0.9, 1.1, 1.0, 9.0, 9.2, 8.8, 9.1]
    graph(s, [(f"n{i}", f"n{i + 1}") for i in range(len(vals) - 1)])
    code = ["addNodeField('v', DOUBLE, None)"]
    code += [f"[n for n in g.nodes if n.name == 'n{i}'][0].v = {v}" for i, v in enumerate(vals)]
    assert s.run("\n".join(code) + "\naddNode('z')\nconvolutionClusters(v)"), s.rec.of("error")
    cls = [node(s, f"n{i}", "convolution_class") for i in range(len(vals))]
    assert cls[:5] == [0] * 5 and cls[5:] == [1] * 4
    assert node(s, "z", "convolution_class") == -1
    assert s.run("convolutionClusters(v, width=100, name='wide')")
    assert {node(s, f"n{i}", "wide") for i in range(len(vals))} == {0}
