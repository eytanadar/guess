from guess import attacks
from tests.test_small_batch import _s, ev


def scale_free():
    s = _s()
    assert s.run("makePowerlawCluster(300, 2, 0.3)"), s.rec.of("error")
    return s


def test_curves_track_the_two_largest_pieces():
    # a path 0-1-2-3-4: removing the middle leaves two pieces of 2
    adj = [[1], [0, 2], [1, 3], [2, 4], [3]]
    big, second = attacks.curves(5, adj, [2, 0, 1, 3, 4])
    assert big == [5, 2, 2, 2, 1, 0] and second[1] == 2 and second[2] == 1


def test_ci_and_corehd_on_small_graphs():
    # star with 3 leaves plus a tail: CI at l=1 is (k-1) * sum over neighbours of (k-1)
    adj = [[1, 2, 3], [0], [0], [0, 4], [3]]
    assert attacks.ci_scores(5, adj, [True] * 5, 1) == [2, 0, 0, 2, 0]
    # a 6-cycle: CoreHD takes one node from the core, then cuts the path left at its middle
    cyc = [[(i - 1) % 6, (i + 1) % 6] for i in range(6)]
    order = attacks.attack_order("corehd", 6, cyc, stop=2)
    big, _ = attacks.curves(6, cyc, attacks.complete(order, 6))
    assert len(order) == 2 and big[2] <= 2


def test_dismantle_finds_the_hub_and_leaves_the_graph_alone():
    s = _s()
    s.run("remove(g.nodes)")
    for i in range(9):
        s.run(f"addEdge(addNode('hub'), addNode('leaf{i}'))")
    r = ev(s, "dismantle('degree', show=false)")
    assert r["removed"] == 1 and r["nodes"][0].name == "hub" and r["curve"] == [(0.0, 1.0), (0.1, 0.1)]
    assert ev(s, "hub.attack_order") == 1 and ev(s, "leaf0.attack_order") is None
    assert ev(s, "len(g.edges)") == 9
    assert not s.run("dismantle('magic')") and not s.run("dismantle(target=2)")


def test_attacks_beat_failures_and_reinsertion_helps():
    s = scale_free()
    rand = ev(s, "dismantle('random', show=false)")["removed"]
    for m in ("degree", "adaptive degree", "adaptive betweenness", "adaptive pagerank", "ci", "corehd"):
        r = ev(s, f"dismantle({m!r}, show=false)")
        again = ev(s, f"dismantle({m!r}, reinsert=true, show=false)")
        assert r["removed"] < rand / 2 and again["removed"] <= r["removed"], m
        assert again["curve"][-1][1] <= 0.1
    rows = ev(s, "bestAttack(['dismantle(\"degree\")', 'dismantle(\"random\")', 'nope()'])").value
    assert rows[0]["method"] == "dismantle(\"degree\")" and rows[0]["score"] == 1
    assert rows[0]["_run"]["method"] == "colorize(attack_1)" and "error" in rows[-1]


def test_robustness_extras():
    s = scale_free()
    r = ev(s, "robustness(['degree'], second=true, show=false)")
    assert r["degree"][0] == (0.0, 1.0)
    r = ev(s, "robustness(['random', 'betweenness'], edges=true, trials=2)")
    m = ev(s, "len(g.edges)")
    assert len(r["betweenness"]) == m + 1 and r["betweenness"][-1][1] == 1 / 300
    e = ev(s, "robustness(['degree', 'random'], measure='efficiency', trials=1, show=false)")
    assert e["degree"][0][1] == 1 and e["degree"][4][1] < e["random"][4][1]


def test_percolation_theory_core_and_product_rule():
    s = _s()
    assert s.run("makeSimpleRandom(400, 1200, seed=1)")
    sim = ev(s, "percolation(theory=true)")
    out = "".join(m["text"] for m in s.rec.of("text"))
    mr = float(out.split("Molloy-Reed ")[1][:5])
    assert 0.12 < mr < 0.2                           # about 1/<k> = 1/6 on a random graph
    theory = attacks.message_passing(*(lambda a: (len(a[1]), a[1]))(attacks.adjacency(s.graph)), [1.0])
    assert abs(theory[0][1] - sim[-1][1]) < 0.05
    core = ev(s, "percolation(core=3, trials=2, show=false)")
    assert core[0] == (0.0, 0.0) and core[-1][1] > 0.8
    prod = ev(s, "percolation(order='product', bond=true, trials=2, show=false)")
    plain = ev(s, "percolation(bond=true, trials=2, show=false)")
    assert len(prod) == 1201 and prod[300][1] < plain[300][1]   # the giant piece arrives late
    assert not s.run("percolation(order='product')")


def test_bootstrap_overload_and_harden():
    s = _s()
    assert s.run("makeSimpleRandom(100, 300, seed=2)")
    b = ev(s, "bootstrapPercolation(1, trials=2, show=false)")
    assert b[0] == (0.0, 0.0) and b[1][1] > 0.9      # k=1: one seed lights its whole piece
    o = ev(s, "overloadCascade(1, 100, show=false)")
    assert o["failed"] == 1 and ev(s, "len([v for v in g.nodes if v.failed == 0])") == 1
    s = scale_free()
    deg = sorted(v.degree for v in s.graph.nodes)
    h = ev(s, "harden(300, show=false)")
    assert h["after"] > h["before"] and sorted(v.degree for v in s.graph.nodes) == deg
    assert s.run("undo()") and ev(s, "robustness(['degree'], show=false)")["degree"][1][1] > 0
