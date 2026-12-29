"""Small commands from the A First Course in Network Science check (docs/archive/FCNS_PLAN.md batch I).
Reference numbers are networkx's, from the snippets in the comments."""
import pytest

from guess import Session
from tests.test_gython import Recorder


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def _val(s, expr):
    s.run(f"__v = {expr}")
    return s.ns["__v"]


def _texts(s):
    return "".join(m.get("text", "") for m in s.rec.of("text"))


def test_build_and_partitions():
    # G = nx.Graph(); nx.add_cycle(G, [0, 1, 2, 3]); nx.add_cycle(G, [4, 5, 6, 7]); G.add_edge(0, 7)
    # nx.community.modularity(G, [{1, 2, 3}, {4, 5, 6}, {0, 7}]) = 0.2222; [{0..3}, {4..7}]: 0.3889
    s = _s()
    s.run('newGraph("t")\naddCycle([0, 1, 2, 3]); addCycle([4, 5, 6, 7]); addEdge("0", "7");')
    assert (len(s.graph._nodes), len(s.graph._edges)) == (8, 9)
    parts = '[{"1", "2", "3"}, {"4", "5", "6"}, {"0", "7"}]'
    assert _val(s, f"isPartition({parts})") is True
    assert _val(s, 'isPartition([{"1"}])') is False
    assert _val(s, 'isPartition([{"nope"}])') is False
    assert _val(s, f"modularity({parts})") == pytest.approx(0.222222, abs=1e-6)
    assert _val(s, 'modularity([{"0", "1", "2", "3"}, {"4", "5", "6", "7"}])') == pytest.approx(0.388889, abs=1e-6)
    assert not s.run('modularity([{"1"}])')
    # d = [k for _, k in G.degree()]; mean(d^2) / mean(d)^2 = 28/27
    assert _val(s, "degreeHeterogeneity()") == pytest.approx(28 / 27)
    assert _val(s, 'hasPath("0", "5")') is True
    s.run('addNode("lonely");')
    assert _val(s, 'hasPath("0", "lonely")') is False
    assert len(_val(s, 'addPath(["p", "q", "r"], directed=true)')) == 2


def test_karate_measures():
    s = _s()
    s.run('makeSample("karate")')
    # K = nx.karate_club_graph(); clubs as sets
    # nx.community.modularity(K, clubs, weight=None) = 0.35823; weighted ("weight"): 0.39144
    assert _val(s, "modularity(club)") == pytest.approx(0.358235, abs=1e-5)
    assert _val(s, "modularity(club, weight=weight)") == pytest.approx(0.391438, abs=1e-5)
    # max(nx.edge_betweenness_centrality(K).values()) = 0.12726; max(nx.betweenness_centrality(K).values()) = 0.43764
    s.run("edgeBetweenness(normalized=true)")
    assert max(e.edge_betweenness for e in s.graph._edges_list()) == pytest.approx(0.127260, abs=1e-5)
    s.run("approxBetweenness(None, normalized=true)")
    assert max(n.approx_betweenness for n in s.graph._nodes_list()) == pytest.approx(0.437635, abs=1e-5)
    # seq = list(nx.community.girvan_newman(K)): 33 splits; the best modularity(K, s, weight=None)
    # (0.40130) has sizes 12, 10, 6, 5, 1
    cs = _val(s, "edgeBetweennessClusters()")
    assert sorted(map(len, cs), reverse=True) == [12, 10, 6, 5, 1]
    assert "modularity 0.4013 (unweighted)" in _texts(s)
    # cut = max edge_betweenness_centrality(H, weight=lambda u, v, d: 1 / d["weight"]);
    # girvan_newman(K, cut), best nx.community.modularity(K, s): 0.41046, sizes 17, 9, 8
    cs = _val(s, "edgeBetweennessClusters(weight=weight)")
    assert sorted(map(len, cs), reverse=True) == [17, 9, 8]
    assert "modularity 0.4105 (weighted by weight)" in _texts(s)
    splits = _val(s, "edgeBetweennessClusters(levels=true)")
    assert len(splits) == 33 and len(splits[0]) == 2
    # nx.average_shortest_path_length(K) = 2.4082
    assert _val(s, "averagePathLength(samples=34)") == pytest.approx(2.408200, abs=1e-5)
    est = _val(s, "averagePathLength(samples=10)")
    assert 2.0 < est < 3.0 and est == _val(s, "averagePathLength(samples=10)")
    h = _val(s, "plotHistogram(degree, 5)")
    assert sum(h.counts) == 34 and len(h.bins) == 6 and h.bins[0] == 1 and h.bins[-1] == 17


def test_barabasi_albert_textbook():
    # the course's clique start: nx.barabasi_albert_graph(100, 3, initial_graph=nx.complete_graph(4))
    # has 294 edges and is connected (networkx's star start: 291)
    s = _s()
    s.run("makeBarabasiAlbert(100, 3)")
    assert len(s.graph._edges) == 294 and _val(s, "isConnected()")
    assert max(n.born for n in s.graph._nodes_list()) == 96
    # R's sample_pa(250, m=5, directed=FALSE): 1235 edges
    s.run("makeBarabasiAlbertRandom(1, 5, 249)")
    assert len(s.graph._edges) == 1235


def test_group_edges_counts_what_it_folds():
    s = _s()
    s.run('newGraph("m")\naddEdge("a", "b"); addEdge("a", "b"); addEdge("b", "a"); addEdge("c", "d");')
    s.rec.clear()
    assert _val(s, "groupEdges()") == 2
    assert "3 edges folded into 1" in _texts(s)
