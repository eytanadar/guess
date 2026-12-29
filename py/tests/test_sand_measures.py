"""SAND chapters 2-5 measures and generators against R's igraph (batch C of docs/archive/SAND_PLAN.md).

R numbers come from the repo's own samples, exported as edge lists:
    rd <- function(f, nf, dir=FALSE) graph_from_data_frame(read.csv(f), directed=dir, vertices=read.csv(nf))
    k <- rd("karate.csv", "karate_nodes.csv")      # makeSample("karate"): from, to, weight
"""
import pytest

from tests.test_small_batch import _s, ev


def karate():
    s = _s()
    assert s.run('makeSample("karate")'), s.rec.of("error")
    return s


# eb <- edge_betweenness(k, weights=1/E(k)$weight); sort(eb, decreasing=TRUE)[1:3]; sum(eb)
#   n0-n2 130, n2-n8 89, n8-n33 74; sum 1492
def test_edge_wbetweenness_matches_igraph_with_inverse_weights():
    s = karate()
    top = ev(s, "[(e.node1.name, e.node2.name, e.wbetweenness) for e in sorted(g.edges, key=lambda e: -e.wbetweenness)[:3]]")
    assert [(a, b) for a, b, _ in top] == [("n0", "n2"), ("n2", "n8"), ("n8", "n33")]
    assert [x for _, _, x in top] == pytest.approx([130, 89, 74])
    assert ev(s, "sum(e.wbetweenness for e in g.edges)") == pytest.approx(1492)


# L <- as.matrix(laplacian_matrix(k)); ev <- eigen(L); rev(ev$values)[1:3]; ev$vectors[1:3, ncol(L)-1]
#   0 1.1871 2.3943; Fiedler -0.1233 -0.0580 -0.0137
def test_weighted_spectrum_and_fiedler_vector():
    s = karate()
    vals = ev(s, "spectrum(weight=weight)")
    assert vals[:3] == pytest.approx([0, 1.1871, 2.3943], abs=1e-4)
    assert vals[-1] == pytest.approx(52.0653, abs=1e-4)
    sides = ev(s, "spectralBisection(weight)")
    assert ev(s, "[n.fiedler for n in g.nodes][:3]") == pytest.approx([-0.1233, -0.0580, -0.0137], abs=1e-4)
    assert sorted(len(c) for c in sides) == [16, 18]
    vals2, vecs = ev(s, "spectrum(weight=weight, vectors=true)")
    assert vals2 == vals and abs(ev(s, "g.nodes[0].fiedler")) == pytest.approx(abs(vecs[1][s.graph._nodes_list()[0]]))


# mean_distance(k, weights=NA) 2.408200; mean_distance(k, weights=E(k)$weight) 5.754011
# diameter(k, weights=NA) 5; diameter(k, weights=E(k)$weight) 13
# distances(k, "n0", "n33", weights=NA) 2; distances(k, "n0", "n33") 3
# distances(k, "n0", weights=NA)[1:10] 0 1 1 1 1 1 1 1 1 2
# vertex_connectivity(k) 1; edge_connectivity(k) 1
# round(degree_distribution(k), 5)[1:7] 0 0.02941 0.32353 0.17647 0.17647 0.08824 0.05882
def test_paths_connectivity_and_degree_distribution():
    s = karate()
    assert ev(s, "averagePathLength()") == pytest.approx(2.408200, abs=1e-6)
    assert ev(s, "averagePathLength(weight=weight)") == pytest.approx(5.754011, abs=1e-6)
    assert ev(s, "diameter()") == 5 and ev(s, "diameter(weight=weight)") == 13
    assert ev(s, "distances(g.nodes[0], g.nodes[33])") == 2
    assert ev(s, "distances(g.nodes[0], g.nodes[33], weight=weight)") == 3
    ev(s, "distances(g.nodes[0])")
    assert ev(s, "[n.geodesic for n in g.nodes][:10]") == [0, 1, 1, 1, 1, 1, 1, 1, 1, 2]
    assert ev(s, "distances().at(g.nodes[0], g.nodes[33])") == 2
    assert ev(s, "nodeConnectivity()") == 1 and ev(s, "edgeConnectivity()") == 1
    assert ev(s, "degreeDistribution()[:7]") == pytest.approx([0, .02941, .32353, .17647, .17647, .08824, .05882], abs=1e-5)
    assert ev(s, "degreeDistribution(cumulative=true)[:2]") == pytest.approx([1, 1])
    ev(s, "neighborMean(degree)")
    assert ev(s, "[n.neighbor_degree for n in g.nodes]") == pytest.approx(ev(s, "[n.knn for n in g.nodes]"))


# d <- graph_from_data_frame(<the edges of makeSimpleDirectedRandom(30, 70, seed=3)>, directed=TRUE)
# mean_distance(d, weights=NA) 3.545872; diameter(d, weights=NA) 8; is_connected(d, mode="strong") FALSE
# mean(clust_coef_dir(d)) with NaN as 0: 0.06298942 (the book's chapter 5 function)
def test_directed_paths_clustering_and_strong_connectivity():
    s = _s()
    assert s.run("makeSimpleDirectedRandom(30, 70, seed=3)"), s.rec.of("error")
    assert ev(s, "averagePathLength(directed=true)") == pytest.approx(3.545872, abs=1e-6)
    assert ev(s, "diameter(directed=true)") == 8
    assert ev(s, "averageClustering(directed=true)") == pytest.approx(0.06298942, abs=1e-7)
    assert ev(s, "isConnected()") is True and ev(s, "isConnected(mode='strong')") is False


# vertex_connectivity(make_full_graph(7)) 6; make_lattice(c(5,5,5)): 125 nodes, 300 edges, diameter 12;
# ecount(make_lattice(c(4,3), circular=TRUE)) 24
def test_generators_and_isomorphism():
    s = _s()
    assert s.run("makeComplete(7)"), s.rec.of("error")
    assert ev(s, "len(g.edges)") == 21 and ev(s, "nodeConnectivity()") == 6
    assert s.run("makeStar(7)"), s.rec.of("error")
    assert ev(s, "g.nodes[0].degree") == 6 and ev(s, "len(g.edges)") == 6
    assert s.run("makeLattice([5, 5, 5])"), s.rec.of("error")
    assert (ev(s, "len(g.nodes)"), ev(s, "len(g.edges)"), ev(s, "diameter()")) == (125, 300, 12)
    assert s.run("makeLattice([4, 3], circular=true)"), s.rec.of("error")
    assert ev(s, "len(g.edges)") == 24
    assert s.run("makeConfigurationModel([2,2,2,2,3,3,3,3], method='connected', seed=1)"), s.rec.of("error")
    assert ev(s, "isConnected()") and ev(s, "isSimple()") and ev(s, "len(g.edges)") == 10
    assert s.run("makeStar(5)\nnewGraph('other')\nmakeStar(5)"), s.rec.of("error")
    other = ev(s, "graphNames()")[1]
    assert ev(s, f"isIsomorphic({other!r})") is True
    assert s.run("makeLattice([5])"), s.rec.of("error")
    assert ev(s, f"isIsomorphic({other!r})") is False
    # Moore neighbourhood: networkx grid_2d_graph(3, 4) plus the two diagonals of each square, 29 edges
    assert s.run("makeLattice([3, 4], neighbors=8)"), s.rec.of("error")
    assert ev(s, "len(g.edges)") == 29 and ev(s, "(nd6.grid_row, nd6.grid_col, nd6.degree)") == (1, 2, 8)
    assert s.run("makeLattice([5, 5], circular=true, neighbors=8)") and ev(s, "set(degree)") == {8}
    assert s.run("makeLattice([3, 3, 3], neighbors=26)") and ev(s, "len(g.edges)") == 158   # (7^3 - 27) / 2
    assert ev(s, "(nd13.grid_dim0, nd13.grid_dim1, nd13.grid_dim2, nd13.degree)") == (1, 1, 1, 26)
    assert not s.run("makeLattice([3, 3], neighbors=6)")


def test_watts_strogatz_endpoints_follows_igraph():
    s = _s()
    assert s.run("makeWattsStrogatz(100, 10, 0, endpoints=true)"), s.rec.of("error")
    assert ev(s, "transitivity()") == pytest.approx(2 / 3)       # sample_smallworld(1, 100, 5, 0)
    assert not s.run("makeWattsStrogatz(100, 9, 0.1, endpoints=true)")


def test_edge_betweenness_weight_as_length():
    # R: d <- karate edges with weight; k <- graph_from_data_frame(d, directed=FALSE)
    #    head(sort(edge_betweenness(k, weights=d$w), TRUE), 3)  142.5667 110.5333 62.5333
    #    head(sort(edge_betweenness(k, weights=NA), TRUE), 1)   71.3929
    s = _s()
    assert s.run('makeSample("karate")\nedgeBetweenness(weight=weight)'), s.rec.of("error")
    top = sorted((e.edge_betweenness for e in s.ns["g"].edges), reverse=True)
    assert [round(v, 4) for v in top[:3]] == [142.5667, 110.5333, 62.5333]
    assert s.run("edgeBetweenness()"), s.rec.of("error")
    assert round(max(e.edge_betweenness for e in s.ns["g"].edges), 4) == 71.3929


def test_configuration_model_simple_is_quick_with_hubs():
    import time
    s = _s()
    assert s.run("makeSample('karate')\nk0 = sorted(n.degree for n in g.nodes)"), s.rec.of("error")
    t = time.time()
    assert s.run("makeConfigurationModel(degree, method='simple', layout=false)"), s.rec.of("error")
    assert time.time() - t < 2                       # rejection alone took about 14 s
    assert ev(s, "isSimple()") and ev(s, "sorted(n.degree for n in g.nodes)") == ev(s, "k0")
    assert s.run("makeConfigurationModel([2, 2, 2, 2, 1, 1], method='simple', seed=2)"), s.rec.of("error")
    assert ev(s, "isSimple()") and ev(s, "sorted(n.degree for n in g.nodes)") == [1, 1, 2, 2, 2, 2]
