"""R-MAT, geometric preferential attachment, random bipartite, hierarchical, random regular (snapgenerators)."""
import math

import networkx as nx
import numpy as np

from guess import snapgenerators
from tests.test_small_batch import _s, ev


def _ss():
    s = _s()
    snapgenerators.install(s)
    return s


def _edges(s):
    return sorted((e._n1._name, e._n2._name) for e in s.graph.edges)


def _nx(s):
    G = nx.Graph()
    G.add_nodes_from(v._name for v in s.graph.nodes)
    G.add_edges_from((e._n1._name, e._n2._name) for e in s.graph.edges)
    return G


def test_rmat_sizes_skew_and_seed():
    s = _ss()
    assert s.run("makeRMat(1000, 5000, layout=false)"), s.rec.of("error")
    g = s.graph
    assert len(g.nodes) == 1000 and len(g.edges) == 5000 and "makeRMat" in g.source["command"]
    pairs = [(e._n1._name, e._n2._name) for e in g.edges]
    assert len(set(pairs)) == 5000 and all(a != b and e._directed for (a, b), e in zip(pairs, g.edges))

    def top_share(a):
        s.run(f"makeRMat(1024, 4000, a={a}, b=0.2, c=0.2, d={0.6 - a}, layout=false)")
        deg = sorted((len(v._inc) for v in s.graph.nodes), reverse=True)
        return sum(deg[:20]) / sum(deg)
    shares = [top_share(a) for a in (0.25, 0.45, 0.55)]
    assert shares[0] < shares[1] < shares[2], shares          # bigger a, bigger hubs

    s.run("makeRMat(300, 900, seed=3, directed=false, layout=false)")
    first = _edges(s)
    assert not any(e._directed for e in s.graph.edges)
    s.run("makeRMat(300, 900, seed=3, directed=false, layout=false)")
    assert _edges(s) == first
    s.run("makeRMat(300, 900, seed=4, directed=false, layout=false)")
    assert _edges(s) != first
    assert not s.run("makeRMat(10, 80)") and "between 0 and 45" in s.rec.of("error")[-1]["summary"]


def test_geo_pref_attach_edges_within_radius():
    s = _ss()
    assert s.run("makeGeoPrefAttach(600, 3, 0.12, seed=1)"), s.rec.of("error")
    g = s.graph
    assert len(g.nodes) == 600 and 0 < len(g.edges) <= 3 * 599
    for e in g.edges:                                  # positions are 50 + 900 * coordinate
        assert math.hypot(e._n1.x - e._n2.x, e._n1.y - e._n2.y) < 0.12 * 900 + 1e-6
        assert e.born == max(e._n1.born, e._n2.born)
    deg = [len(v._inc) for v in g.nodes]
    assert max(deg) > 3 * np.mean(deg)                 # preferential: local hubs
    first = _edges(s)
    s.run("makeGeoPrefAttach(600, 3, 0.12, seed=1)")
    assert _edges(s) == first
    assert not s.run("makeGeoPrefAttach(10, 2, 0)")


def test_random_bipartite_and_project():
    s = _ss()
    assert s.run("makeRandomBipartite(20, 8, 50)"), s.rec.of("error")
    g = s.graph
    assert len(g.nodes) == 28 and len(g.edges) == 50 and len(set(_edges(s))) == 50
    assert all(e._n1.kind != e._n2.kind for e in g.edges)
    assert sum(v.kind == 1 for v in g.nodes) == 20
    assert s.run("project(kind, 1)"), s.rec.of("error")
    assert len(s.graph.nodes) == 20 and len(s.graph.edges) > 0
    s = _ss()
    s.run("makeRandomBipartite(30, 30, p=0.1, seed=2)")
    k = len(s.graph.edges)
    assert 50 < k < 130 and all(e._n1.kind != e._n2.kind for e in s.graph.edges)
    s.run("makeRandomBipartite(30, 30, p=0.1, seed=2)")
    assert len(s.graph.edges) == k
    assert not s.run("makeRandomBipartite(3, 3, 10)")
    assert not s.run("makeRandomBipartite(3, 3)")


def test_hierarchical_size_and_clustering_falls_with_degree():
    s = _ss()
    for L, edges in ((1, 8), (2, 56)):
        s.run(f"makeHierarchical({L})")
        assert len(s.graph.nodes) == 5 ** L and len(s.graph.edges) == edges
    assert s.run("makeHierarchical(4)"), s.rec.of("error")
    assert len(s.graph.nodes) == 625
    G = _nx(s)
    assert nx.is_connected(G) and nx.number_of_selfloops(G) == 0
    C = nx.clustering(G)
    by_k = {}
    for v, k in G.degree():
        by_k.setdefault(k, []).append(C[v])
    ks = sorted(by_k)
    cs = [np.mean(by_k[k]) for k in ks]
    slope = np.polyfit(np.log(ks), np.log(np.maximum(cs, 1e-9)), 1)[0]
    assert slope < -0.7, slope                          # C(k) ~ 1/k
    hub = s.graph.getNodeByName("nd0")
    assert hub.level == 4 and len(hub._inc) == max(d for _v, d in G.degree())
    assert {v.module for v in s.graph.nodes} == set(range(125))
    assert not s.run("makeHierarchical(0)")


def test_random_regular():
    s = _ss()
    assert s.run("makeRandomRegular(50, 4, layout=false)"), s.rec.of("error")
    assert len(s.graph.nodes) == 50 and all(len(v._inc) == 4 for v in s.graph.nodes)
    assert not s.run("makeRandomRegular(5, 3)") and "odd" in s.rec.of("error")[-1]["summary"]


def test_provenance_and_ev():
    s = _ss()
    s.run("makeHierarchical(2)")
    assert "makeHierarchical" in s.graph.source["command"]
    assert ev(s, "len(level == 0)") == 20
