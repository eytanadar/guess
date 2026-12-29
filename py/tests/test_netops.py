import numpy as np

from tests.test_small_batch import _s, ev


def graph(s, edges, directed=False, field=None, weights=None):
    """A fresh graph from (a, b) pairs; field = {node: value} for the text field grp."""
    code = ["g.clear()", "addNodeField('grp', VARCHAR, '')", "addEdgeField('weight', DOUBLE, 1.0)"]
    names = sorted({x for e in edges for x in e} | set(field or {}))
    code += [f"addNode({nm!r})" for nm in names]
    for k, (a, b) in enumerate(edges):
        w = weights[k] if weights else 1.0
        code.append(f"{'addDirectedEdge' if directed else 'addUndirectedEdge'}({a!r}, {b!r}, weight={w})")
    for nm, v in (field or {}).items():
        code.append(f"[n for n in g.nodes if n.name == {nm!r}][0].grp = {v!r}")
    assert s.run("\n".join(code)), s.rec.of("error")


def node(s, nm, f):
    return ev(s, f"[n for n in g.nodes if n.name == {nm!r}][0].{f}")


def test_brokerage_roles_and_ei():
    s = _s()
    # a -> b -> c with groups deciding b's role; x -> b -> y: b liaises x (X) to y (Y)
    graph(s, [("a", "b"), ("b", "c"), ("d", "b"), ("b", "e"), ("x", "b"), ("b", "y"), ("a", "c")], directed=True,
          field={"a": "B", "b": "B", "c": "B", "d": "D", "e": "D", "x": "X", "y": "Y"})
    assert s.run("brokerage(grp)"), s.rec.of("error")
    # paths through b (excluding a->c, which is tied directly): a->e rep, d->c gate, d->e itin,
    # x->c gate, x->e liaison, x->y liaison, a->y rep, d->y liaison
    assert node(s, "b", "brokerage_coordinator") == 0
    assert node(s, "b", "brokerage_itinerant") == 1          # d -> b -> e
    assert node(s, "b", "brokerage_representative") == 2     # a -> b -> e, a -> b -> y
    assert node(s, "b", "brokerage_gatekeeper") == 2         # d -> b -> c, x -> b -> c
    assert node(s, "b", "brokerage_liaison") == 3            # x->e, x->y, d->y
    assert node(s, "b", "brokerage_total") == 8
    out = ev(s, "eiIndex(grp)")
    assert out["overall"] == round((4 - 3) / 7, 4)          # a-b, b-c, a-c inside; four ties cross groups
    assert -1 <= node(s, "a", "ei") <= 1


def test_islands_line_and_vertex():
    s = _s()
    edges = [("a", "b"), ("b", "c"), ("a", "c"), ("d", "e"), ("e", "f"), ("d", "f"), ("c", "d")]
    graph(s, edges, weights=[5, 5, 4, 6, 6, 5, 1])
    assert s.run("isl = islands(weight, smallest=2, largest=3)"), s.rec.of("error")
    groups = sorted(sorted(n.name for n in c) for c in ev(s, "isl"))
    assert groups == [["a", "b", "c"], ["d", "e", "f"]]
    assert s.run("addNodeField('v', DOUBLE, 0.0)\nfor n in g.nodes: n.v = {'a': 9, 'b': 8, 'c': 1, 'd': 7, 'e': 6, 'f': 0}[n.name]")
    assert s.run("vi = islands(v, smallest=2, largest=2)"), s.rec.of("error")
    assert sorted(sorted(n.name for n in c) for c in ev(s, "vi")) == [["a", "b"], ["d", "e"]]


def test_pathfinder_fast_path_agrees_with_floyd():
    s = _s()
    graph(s, [("a", "b"), ("b", "c"), ("a", "c")], weights=[10, 10, 1])
    kept = ev(s, "sorted(e.node1.name + e.node2.name for e in pathfinder(weight))")
    assert kept == ["ab", "bc"]                               # a-c is weaker than the path through b
    rng = np.random.default_rng(3)
    edges = [(f"n{i}", f"n{j}") for i in range(25) for j in range(i + 1, 25) if rng.random() < 0.2]
    graph(s, edges, weights=[int(w) for w in rng.integers(1, 5, len(edges))])
    fast = ev(s, "sorted((e.node1.name, e.node2.name) for e in pathfinder(weight))")
    full = ev(s, "sorted((e.node1.name, e.node2.name) for e in pathfinder(weight, q=24))")   # the general algorithm
    assert fast == full
    assert len(ev(s, "pathfinder(weight, r=1)")) >= len(fast)        # summed paths are longer: fewer edges pruned


def test_generalized_cores():
    s = _s()
    assert s.run("generalizedCore()"), s.rec.of("error")
    assert ev(s, "all(n.gcore == n.coreness for n in g.nodes)")      # degree cores are k-cores
    graph(s, [("a", "b"), ("b", "c"), ("a", "c"), ("c", "d")], weights=[2, 2, 2, 9])
    assert s.run("generalizedCore('sum', weight=weight)\ngeneralizedCore('max', weight=weight, name='gmax')")
    assert node(s, "a", "gcore") == 4 and node(s, "d", "gcore") == 9   # d's only tie weighs 9
    assert node(s, "d", "gmax") == 9 and node(s, "a", "gmax") == 2


def test_two_mode_core():
    s = _s()
    graph(s, [("p1", "e1"), ("p1", "e2"), ("p2", "e1"), ("p2", "e2"), ("p3", "e1")],
          field={"p1": "person", "p2": "person", "p3": "person", "e1": "event", "e2": "event"})
    core = ev(s, "sorted(n.name for n in twoModeCore(grp, 2, 2))")    # events first (sorted), then people
    assert core == ["e1", "e2", "p1", "p2"]


def test_combine_graphs():
    s = _s()
    graph(s, [("a", "b"), ("b", "c")], weights=[1, 2])
    assert s.run("renameGraph('one')\nnewGraph('two')\naddEdgeField('weight', DOUBLE, 1.0)\n"
                 "addEdge(addNode('b'), addNode('c'), weight=5)\naddEdge(g.nodes[0], addNode('d'), weight=1)"), s.rec.of("error")
    assert s.run("use('one')\ncombineGraphs('two', 'union', name='u')"), s.rec.of("error")
    assert ev(s, "sorted((e.node1.name + e.node2.name, e.weight) for e in g.edges)") == \
        [("ab", 1.0), ("bc", 7.0), ("bd", 1.0)]
    assert s.run("use('one')\ncombineGraphs('two', 'intersection', name='i')")
    assert ev(s, "[(e.node1.name + e.node2.name, e.weight) for e in g.edges]") == [("bc", 2.0)]
    assert s.run("use('one')\ncombineGraphs('two', 'difference', name='d')")
    assert ev(s, "[e.node1.name + e.node2.name for e in g.edges]") == ["ab"]
    assert s.run("use('one')\ncombineGraphs('two', 'multiply', name='m')"), s.rec.of("error")
    # one: a-b(1), b-c(2); two: b-c(5), b-d(1): (a,c) via b = 1*5, (a,d) via b = 1*1, (b,b) dropped, ...
    prod = dict(ev(s, "[(e.node1.name + e.node2.name, e.weight) for e in g.edges]"))
    assert prod["ac"] == 5.0 and prod["ad"] == 1.0
    assert not s.run("combineGraphs('nowhere')")


def test_combine_graphs_keeps_edge_fields():
    s = _s()
    graph(s, [("a", "b"), ("b", "c")])
    assert s.run("renameGraph('one')\naddEdgeField('relation', VARCHAR, 'marriage')\nnewGraph('two')\n"
                 "addEdgeField('relation', VARCHAR, 'business')\naddEdge(addNode('b'), addNode('c'))\n"
                 "addEdge(g.nodes[0], addNode('d'))"), s.rec.of("error")
    assert s.run("use('one')\ncombineGraphs('two', 'union', name='u')"), s.rec.of("error")
    assert ev(s, "sorted((e.node1.name + e.node2.name, e.relation) for e in g.edges)") == \
        [("ab", "marriage"), ("bc", "marriage"), ("bd", "business")]

def test_join_graphs():
    s = _s()
    graph(s, [("a", "b"), ("b", "c")], weights=[1, 2])
    assert s.run("renameGraph('one')\naddEdgeField('rel', VARCHAR, 'm')\nnewGraph('two')\n"
                 "addEdgeField('weight', DOUBLE, 1.0)\naddEdgeField('rel', VARCHAR, 'b')\naddNodeField('w', INT, 7)\n"
                 "addEdge(addNode('b'), addNode('c'), weight=5)\naddEdge(g.nodes[0], addNode('d'), weight=1)\n"
                 "newGraph('three')\naddEdgeField('weight', DOUBLE, 1.0)\naddEdge(addNode('a'), addNode('b'), weight=4)"), \
        s.rec.of("error")
    edges = "sorted((e.node1.name, e.node2.name, e.weight, e.rel) for e in g.edges)"
    # tidygraph's graph_join keeps both graphs' ties: b-c twice, each with its own fields and a tag
    assert s.run("use('one')\njoinGraphs('two', tag='layer')"), s.rec.of("error")
    assert ev(s, "sorted((e.node1.name, e.node2.name, e.weight, e.rel, e.layer) for e in g.edges)") == \
        [("a", "b", 1.0, "m", "one"), ("b", "c", 2.0, "m", "one"), ("b", "c", 5.0, "b", "two"), ("b", "d", 1.0, "b", "two")]
    assert ev(s, "sorted((n.name, n.w) for n in g.nodes)") == [("a", 7), ("b", 7), ("c", 7), ("d", 7)]
    # bind_graphs: side by side, names that clash get the graph's name
    assert s.run("use('one')\njoinGraphs('two', 'disjoint')"), s.rec.of("error")
    assert ev(s, "sorted((n.name, n.graph) for n in g.nodes)") == \
        [("a", "one"), ("b", "one"), ("b (two)", "two"), ("c", "one"), ("c (two)", "two"), ("d", "two")]
    assert ev(s, "len(g.edges)") == 4
    # many at once, weights added
    assert s.run("use('one')\njoinGraphs(['two', 'three'], 'sum')"), s.rec.of("error")
    assert ev(s, edges) == [("a", "b", 5.0, "m"), ("b", "c", 7.0, "m"), ("b", "d", 1.0, "b")]
    assert not s.run("joinGraphs('nowhere')") and not s.run("use('one')\njoinGraphs('two', 'nope')")


def test_edge_direction_transforms():
    s = _s()
    graph(s, [("a", "b"), ("b", "a"), ("b", "c")], directed=True, weights=[1, 3, 2])
    assert s.run("reverseEdges()"), s.rec.of("error")
    assert sorted(ev(s, "[(e.node1.name, e.node2.name, e.weight) for e in g.edges]")) == \
        [("a", "b", 3.0), ("b", "a", 1.0), ("c", "b", 2.0)]
    assert s.run("toUndirected('max')"), s.rec.of("error")
    assert sorted(ev(s, "[(e.node1.name + e.node2.name, e.directed, e.weight) for e in g.edges]")) == \
        [("ab", False, 3.0), ("bc", False, 2.0)]
    assert s.run("toDirected()") and ev(s, "len(g.edges), all(e.directed for e in g.edges)") == (4, True)
    assert s.run("undo()") and ev(s, "len(g.edges)") == 2
    graph(s, [("a", "b"), ("b", "c")], directed=True, weights=[5, 2])
    assert s.run("setDirected(g.edges[0], false)"), s.rec.of("error")      # one edge, fields kept
    assert sorted(ev(s, "[(e.node1.name + e.node2.name, e.directed, e.weight) for e in g.edges]")) == \
        [("ab", False, 5.0), ("bc", True, 2.0)]
    assert s.run("setDirected(g.edges)") and ev(s, "all(e.directed for e in g.edges)")
    assert s.run("undo()") and ev(s, "sorted(e.directed for e in g.edges)") == [False, True]
    graph(s, [("h", "a"), ("h", "b"), ("h", "c"), ("a", "b")], weights=[3, 2, 1, 1])
    assert s.run("keepStrongest(1)"), s.rec.of("error")
    # each node keeps its strongest: h-a (h, a), h-b (b), h-c (c); a-b goes
    assert sorted(ev(s, "[e.node1.name + e.node2.name for e in g.edges]")) == ["ha", "hb", "hc"]


def test_spectral_layout_and_matrix_orders():
    s = _s()
    assert s.run("spectralLayout()"), s.rec.of("error")
    assert ev(s, "all(math.isfinite(n.x) and math.isfinite(n.y) for n in g.nodes)") if s.run("import math") else False
    for how in ("rcm", "seriation"):
        assert s.run(f"showMatrix(order={how!r})"), s.rec.of("error")


def test_signed_clusters_find_a_planted_split():
    s = _s()
    rng = np.random.default_rng(2)
    groups = {f"n{i}": i % 3 for i in range(15)}
    edges, signs = [], []
    for a in groups:
        for b in groups:
            if a < b and rng.random() < 0.5:
                edges.append((a, b))
                signs.append(1 if groups[a] == groups[b] else -1)
    graph(s, edges)
    code = ["addEdgeField('sign', INTEGER, 1)"]
    code += [f"[e for e in g.edges if e.node1.name == {a!r} and e.node2.name == {b!r}][0].sign = {v}"
             for (a, b), v in zip(edges, signs)]
    assert s.run("\n".join(code)), s.rec.of("error")
    assert s.run("cl = signedClusters(3)"), s.rec.of("error")
    assert ev(s, "cl.error") == 0
    found = {nm: node(s, nm, "signed_class") for nm in groups}
    assert len({(groups[nm], found[nm]) for nm in groups}) == 3       # the same split, relabeled


def test_signed_clusters_default_search_finds_the_optimum():
    # two camps of 50 with a third of the ties' signs flipped: single moves alone stop at
    # different local optima from seed to seed; the default search should not
    s = _s()
    rng = np.random.default_rng(3)
    code = ["g.clear()", "addEdgeField('sign', INTEGER, 1)"] + [f"addNode('n{i}')" for i in range(100)]
    for a in range(100):
        for b in range(a + 1, 100):
            if rng.random() < 0.08:
                v = (1 if (a < 50) == (b < 50) else -1) * (-1 if rng.random() < 0.33 else 1)
                code.append(f"addUndirectedEdge('n{a}', 'n{b}', sign={v})")
    assert s.run("\n".join(code)), s.rec.of("error")
    best = ev(s, "signedClusters(2, restarts=500).error")
    assert [ev(s, f"signedClusters(2, seed={sd}).error") for sd in range(5)] == [best] * 5


def test_main_path_variants():
    s = _s()
    # a small citation DAG: two routes from the sources s1, s2 to the sink t
    graph(s, [("s1", "m1"), ("s2", "m1"), ("m1", "m2"), ("m1", "m3"), ("m2", "t"), ("m3", "t"), ("s2", "m3")],
          directed=True)
    assert s.run("p = mainPath()"), s.rec.of("error")
    assert 0 < ev(s, "max(e.spc for e in g.edges)") <= 1                # a share of the source-to-sink paths
    for w in ("splc", "spnp"):
        assert s.run(f"mainPath(weights={w!r})"), s.rec.of("error")
        assert ev(s, f"max(e.{w} for e in g.edges)") == 1.0
    assert s.run("gp = mainPath(method='global')\nkr = mainPath(routes=3)"), s.rec.of("error")
    assert ev(s, "len([x for x in kr if hasattr(x, 'node1')])") >= ev(s, "len([x for x in p if hasattr(x, 'node1')])")
    assert not s.run("mainPath(weights='nope')")
