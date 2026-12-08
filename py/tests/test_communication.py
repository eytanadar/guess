from tests.test_small_batch import _s, ev


def path3():
    s = _s()
    s.run("remove(g.nodes)")
    assert s.run("a = addNode('a'); b = addNode('b'); c = addNode('c'); addEdge(a, b); addEdge(b, c)"), s.rec.of("error")
    s.run("a.x, a.y = 0, 0; b.x, b.y = 1, 0; c.x, c.y = 2, 0")
    return s


def test_routing_and_diffusion_on_a_path():
    s = path3()
    assert ev(s, "communication('spl', show=false).at(a, c)") == 2
    assert ev(s, "communication('hops', show=false).at(c, a)") == 2
    assert ev(s, "communication('spe', show=false).at(a, c)") == 0.5
    # a walker at a always steps to b; from b it picks c half the time: 1 bit
    assert abs(ev(s, "communication('search', show=false).at(a, c)") - 1) < 1e-9
    m = ev(s, "communication('mfpt', show=false)")
    assert abs(m.at(s.ns["a"], s.ns["c"]) - 4) < 1e-9 and abs(m.at(s.ns["b"], s.ns["c"]) - 3) < 1e-9
    cm = ev(s, "communication('communicability', show=false)")
    assert cm.at(s.ns["a"], s.ns["b"]) > cm.at(s.ns["a"], s.ns["c"]) > 0
    assert ev(s, "communication('navigation', position=[x, y], show=false).at(a, c)") == 2
    assert 0 < ev(s, "communication('transitivity', show=false).at(a, c)") <= 1
    assert not s.run("communication('telepathy')")


def test_navigation_fails_where_greedy_routing_gets_stuck():
    s = path3()
    # d sits right next to c in space but hangs off a: from b, greedy routing to d goes to c and stalls
    s.run("d = addNode('d'); addEdge(a, d); d.x, d.y = 2.1, 0")
    m = ev(s, "communication('navigation', position=[x, y])")
    assert m.at(s.ns["b"], s.ns["d"]) is None and m.at(s.ns["a"], s.ns["d"]) == 1
    assert "navigation reaches" in "".join(x["text"] for x in s.rec.of("text"))


def test_matrix_fields_drawing_reading_and_qap(tmp_path):
    s = path3()
    m = ev(s, "communication('spl', show=false)")
    assert s.run("m = communication('spl', show=false); m.row(a, 'from_a')") and ev(s, "c.from_a") == 2
    assert ev(s, "a.from_a") is None
    assert s.run("m.show()")
    cells = [x for x in s.rec.msgs if x.get("type") == "chart"][-1]["cells"]
    assert len(cells) == 6 and {c[2] for c in cells} == {1, 2}
    f = tmp_path / "fc.csv"
    f.write_text(",c,b,a\nc,1,0.5,0.1\nb,0.5,1,0.6\na,0.1,0.6,1\n")
    fc = ev(s, f"readMatrix({str(f)!r})")
    assert fc.at(s.ns["a"], s.ns["c"]) == 0.1
    r = ev(s, f"qapCorrelation(m, readMatrix({str(f)!r}), permutations=20)")
    assert r["r"] < -0.9                                  # far apart, weakly coupled
    assert m.mean() == 4 / 3


def test_best_communication_lesion_roles_and_small_world():
    s = _s()
    assert s.run("makeWattsStrogatz(60, 6, 0.05, seed=3)"), s.rec.of("error")
    rows = ev(s, "bestCommunication(communication('spe', show=false), measures=['spe', 'communicability', 'hops'])").value
    assert rows[0]["measure"] == "spe" and rows[0]["r"] == 1
    out = ev(s, "lesion([v for v in g.nodes][:5], measure='spe')")
    assert ev(s, "min(v.lesion_effect for v in g.nodes if v.lesion_effect is not None)") < 0
    assert len(out.nodes) == 55
    assert not s.run("lesion(g.nodes[0], measure='mfpt')")
    sw = ev(s, "smallWorld(trials=2)")
    assert sw["sigma"] > 1.5 and sw["C"] > sw["C_random"]
    s.run("remove(g.nodes)")
    # two 5-cliques joined by one edge: the two ends of the bridge are the connectors
    s.run("ns = [addNode('n%d' % i) for i in range(10)]")
    s.run("Node.grp = ''")
    s.run("for i in range(10):\n    ns[i].grp = 'A' if i < 5 else 'B'")
    s.run("for i in range(5):\n    for j in range(i + 1, 5):\n        addEdge(ns[i], ns[j]); addEdge(ns[i + 5], ns[j + 5])")
    s.run("addEdge(ns[0], ns[5])")
    counts = ev(s, "moduleRoles(grp)")
    assert sum(counts.values()) == 10
    assert ev(s, "n0.module_participation") > 0 and ev(s, "n1.module_participation") == 0
    assert ev(s, "n0.module_z") == 0                  # z counts links at home: 4, like its module-mates
