from tests.test_small_batch import _s, ev

# two identical stars (hubs h1, h2, five leaves each) joined hub to hub by a four-edge path
TWO_STARS = "\n".join([
    "g.clear()",
    "h1 = addNode('h1')", "h2 = addNode('h2')",
    "for i in range(5):",
    "    addEdge(h1, addNode('a%d' % i))",
    "    addEdge(h2, addNode('b%d' % i))",
    "p = [h1] + [addNode('p%d' % i) for i in range(3)] + [h2]",
    "for u, w in zip(p, p[1:]):",
    "    addEdge(u, w)",
])


def test_roles_match_far_apart_nodes():
    s = _s()
    assert s.run(TWO_STARS), s.rec.of("error")
    assert ev(s, "similarTo(h1, method='role', count=1)[0].name") == "h2"   # four hops away, same role
    assert ev(s, "similarTo(a0, method='role', count=1)[0].name").startswith(("a", "b"))
    assert s.run("roleClusters(3)"), s.rec.of("error")
    assert ev(s, "h1.role_class == h2.role_class and a0.role_class == b3.role_class != h1.role_class")
    assert s.run("roleEmbed(4)"), s.rec.of("error")
    assert ev(s, "abs(h1.role0 - h2.role0) < 1e-6 and abs(h1.role0 - a0.role0) > 1e-3")


def test_compare_graphs():
    s = _s()
    assert s.run("makeSample('karate')\nsaveState('before')\nremove(g.edges[:30])\nsaveState('fewer')\nloadState('before')"), s.rec.of("error")
    assert s.run("t = compareGraphs()"), s.rec.of("error")
    rows = ev(s, "list(t.value) if hasattr(t, 'value') else list(t)")
    by = {r["graph"]: r["distance"] for r in rows}
    assert by["state 'before'"] == 0
    assert by["state 'fewer'"] > 0 and {"random", "same degrees", "scale-free", "small-world"} <= set(by)
    assert s.run("compareGraphs(models=false)") and s.run("g.states.clear()") and not s.run("compareGraphs(models=false)")


def test_ego_split_overlaps():
    s = _s()
    # two triangles sharing node m: m should be in both communities
    assert s.run("\n".join([
        "g.clear()",
        "for a, b in [('x1','x2'),('x2','m'),('m','x1'),('y1','y2'),('y2','m'),('m','y1')]:",
        "    addEdge(addNode(a), addNode(b))",
        "c = egoSplitClusters()",
    ])), s.rec.of("error")
    assert ev(s, "m.ego_count") == 2 and ev(s, "x1.ego_count") == 1
    assert ev(s, "len(c)") == 2
