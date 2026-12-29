import math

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


def test_centralization_conventions_of_igraph_and_sna():
    from pathlib import Path
    s = _s()
    assert s.run(f"makeFromGraphML({str(Path(__file__).parent / 'data' / 'igraph-zachary.graphml')!r})\ng.edges.weight = 1")
    # R on make_graph("Zachary"): centr_degree()$centralization 0.3761141, centr_eigen() 0.6458497;
    # sna::centralization(adj, degree, mode="graph") 0.3996212, (adj, evcent, mode="graph") 0.3410188
    expect = {("degree", "igraph"): 0.3761141, ("eigenvector", "igraph"): 0.6458497,
              ("degree", "sna"): 0.3996212, ("eigenvector", "sna"): 0.3410188, ("degree", "freeman"): 0.3996212}
    for (f, how), v in expect.items():
        assert val(s, f"centralization({f}, normalize={how!r})") == pytest.approx(v, abs=1e-4), (f, how)
    # a mutual directed star: in + out degree 2(n-1) at the centre, still 1 (it was 2)
    s = _graph(STAR + [(b, a) for a, b in STAR], directed=True)
    assert val(s, "centralization(degree)") == pytest.approx(1.0)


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


@pytest.fixture(params=[True, False], ids=["igraph", "no-igraph"])
def both(request):
    from guess import igr
    old = igr.ENABLED[0]
    igr.ENABLED[0] = request.param
    yield request.param
    igr.ENABLED[0] = old


def _random_graph(n=300, m=900, seed=3, directed=False):
    import random
    s = _graph([])
    r, gr = random.Random(seed), s.graph
    for i in range(n):
        gr.addNode(f"n{i}")
    for _ in range(m):
        a, b = r.sample(range(n), 2)
        gr.addEdge(f"n{a}", f"n{b}", directed=directed)
    return s


@pytest.mark.parametrize("directed", [False, True])
def test_approx_betweenness_with_every_source_is_exact(both, directed):
    s = _random_graph(60, 150, directed=directed)
    nodes = s.graph._nodes_list()
    s.run("approxBetweenness(60)")
    assert [n.approx_betweenness for n in nodes] == pytest.approx([n.betweenness for n in nodes])
    s.run("approxBetweenness(None, edges=true)")
    edges = s.graph._edges_list()
    assert [e.approx_betweenness for e in edges] == pytest.approx([e.betweenness for e in edges])


def test_approx_betweenness_estimates_and_repeats(both):
    import numpy as np
    s = _random_graph()
    nodes = s.graph._nodes_list()
    s.run("approxBetweenness(100, seed=7)")
    est = [n.approx_betweenness for n in nodes]
    exact = [n.betweenness for n in nodes]
    assert np.corrcoef(est, exact)[0, 1] > 0.9     # 0.93: ER betweenness is fairly flat
    assert sum(est) == pytest.approx(sum(exact), rel=0.15)        # unbiased: same scale as exact
    s.run("approxBetweenness(100, seed=7)")
    assert [n.approx_betweenness for n in nodes] == est
    s.run("approxBetweenness(100, seed=8)")
    assert [n.approx_betweenness for n in nodes] != est


def test_approx_betweenness_cutoff_is_k_betweenness():
    s = _random_graph(80, 200)
    s.run("approxBetweenness(None, cutoff=2)\nkBetweenness(2)")
    nodes = s.graph._nodes_list()
    assert [n.approx_betweenness for n in nodes] == pytest.approx([n.kbetweenness for n in nodes])
    assert not s.run("approxBetweenness(cutoff=0)")


def test_exact_betweenness_hints_on_big_graphs(monkeypatch, capsys):
    from guess import algorithms
    s = _random_graph(40, 80)
    s.graph._nodes_list()[0].betweenness
    assert "approxBetweenness" not in capsys.readouterr().out
    s = _random_graph(40, 80)
    monkeypatch.setattr(algorithms, "BETWEENNESS_HINT", 100)
    s.graph._nodes_list()[0].betweenness
    assert "approxBetweenness(500)" in capsys.readouterr().out


def test_ego_networks_from_survey_data():
    # egor: ego_density, comp_ply and alts_diversity_entropy (base e) on the same three egos
    s = _graph([("a", "b")])
    egos = [{"egoID": 1, "sex": "f"}, {"egoID": 2, "sex": "m"}, {"egoID": 3, "sex": "m"}]
    alters = [{"egoID": 1, "alterID": k, "sex": x} for k, x in ((1, "f"), (2, "m"), (3, "m"))] + \
             [{"egoID": 2, "alterID": 1, "sex": "f"}]
    s.run(f"e = egoData({egos}, {alters}, [{{'egoID': 1, 'Source': 1, 'Target': 2}}])\nmakeFromEgoData(e)")
    g = s.graph
    assert len(g._nodes) == 7 and len(g._edges) == 5                   # 4 ego-alter ties + 1 alter-alter tie
    rows = {r["node"]._name: r for r in val(s, 'egoStats(sex, nodes=(role == "ego"))').value}
    assert rows["ego_1"]["density"] == pytest.approx(1 / 3) and rows["ego_3"]["size"] == 0
    assert rows["ego_1"]["diversity"] == pytest.approx(-(1 / 3 * math.log(1 / 3) + 2 / 3 * math.log(2 / 3)))
    assert rows["ego_2"]["diversity"] == 0 and rows["ego_3"]["diversity"] is None
    assert val(s, "ego_1_2.ego") == "1" and val(s, "ego_1_2.role") == "alter"
