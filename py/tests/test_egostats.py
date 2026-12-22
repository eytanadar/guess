import pytest

from tests.test_twomode import _edges, _s, val


def _graph(pairs, directed=False):
    s = _s()
    s.run("for e in list(g.edges): removeEdge(e)\nfor n in list(g.nodes): removeNode(n)")
    _edges(s, pairs, directed)
    return s


STAR = [("a", "b"), ("a", "c"), ("a", "d"), ("a", "e")]
CYCLE = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "a")]


def test_centralization_star_and_cycle():
    s = _graph(STAR)
    for f in ("degree", "betweenness", "closeness", "eigenvector"):
        assert val(s, f"centralization({f})") == pytest.approx(1.0, abs=1e-6), f
    s = _graph(CYCLE)
    for f in ("degree", "betweenness", "closeness", "eigenvector"):
        assert val(s, f"centralization({f})") == pytest.approx(0.0, abs=1e-6), f


def test_power_beta_zero_is_scaled_degree_and_limit():
    s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("b", "d")])
    f = val(s, "powerCentrality(0)")
    nodes = s.graph._nodes_list()
    ratio = {n.name: f.get(n) / n.degree for n in nodes}
    assert max(ratio.values()) == pytest.approx(min(ratio.values()))
    assert sum(f.get(n) ** 2 for n in nodes) == pytest.approx(len(nodes))
    assert val(s, "powerCentrality(-0.3)") is not None
    assert not s.run("powerCentrality(1)")                    # beyond 1/lambda


def test_reach_and_kbetweenness_on_a_path():
    s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    s.run("reachCentrality(2)")
    assert val(s, "a.reach") == pytest.approx(2 / 4)
    assert val(s, "c.reach") == pytest.approx(1.0)
    assert val(s, "a.dwreach") == pytest.approx((1 + 1 / 2 + 1 / 3 + 1 / 4) / 4)
    s.run("kBetweenness(2)")
    assert val(s, "c.kbetweenness") == pytest.approx(1.0)      # only b-d is within 2 steps through c
    s.run("kBetweenness(10)")
    assert all(n.kbetweenness == pytest.approx(n.betweenness) for n in s.graph._nodes_list())


def test_information_burt_and_group_centrality():
    s = _graph([("a", "b"), ("b", "c")])
    assert val(s, "a.information") == pytest.approx(1.0)       # 3 / (0 + 1 + 2)
    assert val(s, "b.information") == pytest.approx(1.5)       # 3 / (1 + 0 + 1)
    s = _graph(STAR)
    assert val(s, "a.efficiency") == pytest.approx(1.0)
    assert val(s, "a.burt_hierarchy") == pytest.approx(0.0)         # equal constraint from each contact
    assert val(s, "b.burt_hierarchy") is None
    s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    r = val(s, "groupCentrality([b, c])")
    assert r["degree"] == pytest.approx(2 / 3)
    assert r["closeness"] == pytest.approx(3 / 4)
    assert r["betweenness"] == pytest.approx(2 / 3)            # a-d, a-e go through; d-e does not


def test_ego_stats_by_hand():
    # a's alters b, c, d; only b-c tied; e hangs off d
    s = _graph([("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("d", "e")])
    s.run("addNodeField('team', VARCHAR, 'x')\nd.team = 'y'\ne.team = 'y'\naddNodeField('age', DOUBLE, 30)\nb.age = 40")
    row = val(s, "egoStats(team, nodes=[a])").value[0]
    assert (row["size"], row["ties"], row["pairs"], row["broker"]) == (3, 1, 3, 2)
    assert row["density"] == pytest.approx(1 / 3)
    assert row["reach2"] == pytest.approx(1.0) and row["reach_eff"] == pytest.approx(4 / 3)
    assert (row["n:x"], row["n:y"]) == (2, 1)
    assert row["heterogeneity"] == pytest.approx(1 - (4 / 9 + 1 / 9))
    assert row["iqv"] == pytest.approx((4 / 9) / 0.5)
    assert row["same"] == pytest.approx(2 / 3) and row["ei"] == pytest.approx(-1 / 3)
    row = val(s, "egoStats(age, nodes=[a])").value[0]
    assert row["alter_mean"] == pytest.approx(100 / 3) and row["absdiff"] == pytest.approx(10 / 3)
    s.run("egoStats(write=true)")
    assert val(s, "a.ego_size") == 3 and val(s, "e.ego_density") is None


def test_ego_stats_directed_modes():
    s = _graph([("a", "b"), ("c", "a")], directed=True)
    assert val(s, "egoStats(nodes=[a], mode='out')").value[0]["size"] == 1
    assert val(s, "egoStats(nodes=[a], mode='in')").value[0]["size"] == 1
    assert val(s, "egoStats(nodes=[a])").value[0]["size"] == 2


def test_group_betweenness_does_not_depend_on_node_hashes():
    # networkx gets it wrong when group members' hashes collide; nodes hash by address
    for _ in range(60):
        s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
        assert val(s, "groupCentrality([b, c])")["betweenness"] == pytest.approx(2 / 3)
