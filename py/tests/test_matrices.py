"""NETS 7052 batch T: matrices, graph distances, Euler paths, jackknife errors and the
other measures, against networkx (references computed in the tests or noted)."""
import itertools
from collections import Counter

import networkx as nx
import numpy as np
import pytest

from guess import Session
from tests.test_gython import Recorder, ev


@pytest.fixture
def s():
    rec = Recorder()
    sess = Session(rec)
    sess.rec = rec
    return sess


def run(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")
    return " ".join(m["text"] for m in s.rec.of("text"))


def load(s, G, name="g"):
    s.ns["fromNetworkX"](G, name)


def test_directed_radius_and_out_eccentricity(s):
    G = nx.DiGraph([(0, 1), (1, 2), (2, 0), (2, 3), (3, 2), (3, 4), (4, 3)])
    load(s, G)
    assert ev(s, "radius(directed=true)") == nx.radius(G) == 2
    assert ev(s, "radius()") == nx.radius(G.to_undirected()) == 1 + 1
    ecc = nx.eccentricity(G)
    run(s, "outEccentricity()")
    assert {int(v.name[1:]): v.out_eccentricity for v in s.graph._nodes_list()} == ecc


def test_adjacency_matrix_walks_and_back(s):
    G = nx.karate_club_graph()
    load(s, G)
    A = nx.to_numpy_array(G, weight=None)
    m = ev(s, "adjacencyMatrix()")
    assert np.array_equal(m.values, A)
    assert np.allclose(ev(s, "adjacencyMatrix(weight=weight)").values, nx.to_numpy_array(G))
    A3 = ev(s, "adjacencyMatrix(power=3)").values
    assert np.trace(A3) / 6 == 45 and np.allclose(np.diag(A3) / 2, list(nx.triangles(G).values()))
    sub = ev(s, "adjacencyMatrix(order=[g.nodes[2], g.nodes[0], g.nodes[1]])")
    assert [v.name for v in sub.nodes] == ["n2", "n0", "n1"] and sub.at(s.graph._nodes["n2"], s.graph._nodes["n0"]) == 1
    run(s, "makeFromMatrix(adjacencyMatrix(weight=weight))")
    assert len(s.graph._edges) == 78 and ev(s, "sum(g.edges.weight)") == G.size(weight="weight")
    assert "n0" in s.graph._nodes                       # node names come along
    run(s, "makeFromMatrix([[0, 1, 0], [0, 0, 2], [0, 0, 0]])")
    assert sorted((e._n1._name, e._n2._name, e._directed, e.weight) for e in s.graph._edges_list()) == \
        [("0", "1", True, 1.0), ("1", "2", True, 2.0)]


def test_barrat_clustering(s):
    G = nx.karate_club_graph()
    load(s, G)
    A, W = nx.to_numpy_array(G, weight=None), nx.to_numpy_array(G)
    st, k = W.sum(1), A.sum(1)
    want = [sum((W[i, j] + W[i, h]) / 2 * A[i, j] * A[i, h] * A[j, h] for j in range(34) for h in range(34))
            / (st[i] * (k[i] - 1)) if k[i] > 1 else 0 for i in range(34)]
    got = [ev(s, f"g.nodes[{i}].bclustering") for i in range(34)]
    assert got == pytest.approx(want) and np.mean(got) == pytest.approx(0.5816568820)


def test_complement_and_graph_distances(s):
    G = nx.gnp_random_graph(40, 0.1, seed=1)
    load(s, G, "er")
    out = run(s, "complementGraph()")
    assert len(s.graph._edges) == nx.complement(G).number_of_edges()
    assert ev(s, 'graphDistance("er")') == 1.0
    # nx.watts_strogatz_graph(100, 4, 0.1, seed=1) vs (100, 4, 0.2, seed=2): the course's Jaccard 0.40637;
    # degree JSD and the D-measure from netrd's formulas run on networkx (shortest_path_length, diameter,
    # to_numpy_array, complement), as the course's netrd calls give them
    load(s, nx.watts_strogatz_graph(100, 4, 0.1, seed=1), "w1")
    load(s, nx.watts_strogatz_graph(100, 4, 0.2, seed=2), "w2")
    assert ev(s, 'graphDistance("w1", "jaccard")') == pytest.approx(0.40637450199)
    assert ev(s, 'graphDistance("w1", "degree")') == pytest.approx(0.06209980837)
    assert ev(s, 'graphDistance("w1", "dmeasure")') == pytest.approx(0.15282867926)
    assert ev(s, 'graphDistance("w2", "dmeasure")') == 0
    assert "complement" in out


def test_more_graph_distances(s):
    # references: netrd's NetSimile, PortraitDivergence, HammingIpsenMikhailov and DeltaCon rewritten
    # from its source with scipy (canberra, stats.skew/kurtosis, quad, fsolve) on unweighted networkx graphs
    load(s, nx.watts_strogatz_graph(100, 4, 0.1, seed=1), "w1")
    load(s, nx.watts_strogatz_graph(100, 4, 0.2, seed=2), "w2")
    assert ev(s, 'graphDistance("w1", "netsimile")') == pytest.approx(11.293194222398695)
    assert ev(s, 'graphDistance("w1", "portrait")') == pytest.approx(0.5405229766781086)
    assert ev(s, 'graphDistance("w1", "him")') == pytest.approx(0.025184264824881557)
    assert ev(s, 'graphDistance("w1", "deltacon")') == pytest.approx(6.454270469223986)
    for m in ("netsimile", "portrait", "him", "deltacon"):
        assert ev(s, f'graphDistance("w2", "{m}")') == pytest.approx(0, abs=1e-12)
    load(s, nx.Graph(nx.karate_club_graph().edges()), "k")      # unweighted: netrd would use karate's weights
    load(s, nx.krackhardt_kite_graph(), "kite")
    assert ev(s, 'graphDistance("k", "netsimile")') == pytest.approx(19.68424503434725)
    assert ev(s, 'graphDistance("k", "portrait")') == pytest.approx(0.608582031242757)
    load(s, nx.path_graph(5), "p5")
    load(s, nx.cycle_graph(5), "c5")
    assert ev(s, 'graphDistance("p5", "him")') == pytest.approx(0.1148226861239641)
    assert ev(s, 'graphDistance("p5", "deltacon")') == pytest.approx(0.7411834404511669)
    # the half-width puts the empty and the complete graph at IM distance 1 (H is 1 too), the root
    # of netrd's closed form
    load(s, nx.empty_graph(6), "e6")
    load(s, nx.complete_graph(6), "k6")
    assert ev(s, 'graphDistance("e6", "him")') == pytest.approx(1)
    from guess.matrices import _him_hwhm
    g, N = _him_hwhm(100), 100
    v = np.arctan(10 / g)
    assert (-1 + 1 / (np.pi * g) + (np.pi / 2 + g * 10 / (g * g + N) + v) / (2 * g * (np.pi / 2 + v) ** 2)
            - 4 * g * (np.pi - g * np.log(g * g / (g * g + N)) / 10 + v) / ((np.pi / 2 + v) * np.pi * (4 * g * g + N))
            ) == pytest.approx(0, abs=1e-9)


def test_euler_paths_and_eulerize(s):
    # Koenigsberg's bridges: every node odd
    G = nx.MultiGraph([("A", "B"), ("A", "B"), ("A", "C"), ("A", "C"), ("A", "D"), ("B", "D"), ("C", "D")])
    load(s, G)
    assert ev(s, "eulerPath()") is None
    assert "4 nodes have an odd degree" in printed_of(s)
    run(s, "addEdge('B', 'D')")
    p = ev(s, "eulerPath()")
    assert len(p) == 8 and nx.has_eulerian_path(nx.MultiGraph([(e._n1._name, e._n2._name) for e in p]))
    run(s, "removeEdge(g.edges[-1])")
    run(s, "eulerize()")
    assert len(s.graph._edges) == nx.eulerize(G).number_of_edges() == 9
    walk = ev(s, "eulerPath(circuit=true)")
    assert len(walk) == 9 and len(set(walk)) == 9
    ends = [(e._n1._name, e._n2._name) for e in walk]
    for (a, b), (c, d) in zip(ends, ends[1:]):
        assert {a, b} & {c, d}


def printed_of(s):
    return " ".join(m["text"] for m in s.rec.of("text"))


def test_jackknife_errors(s):
    G = nx.karate_club_graph()
    load(s, G)
    # graph-tool's global_clustering(karate) prints (0.2556818181818182, 0.06314746595079679)
    c, err = ev(s, "transitivity(error=true)")
    assert (c, err) == (pytest.approx(0.25568181818), pytest.approx(0.06314746595))
    deg = dict(G.degree())
    es = list(G.edges())

    def r_deg(es):
        x = [deg[a] for a, b in es] + [deg[b] for a, b in es]
        return np.corrcoef(x, x[len(es):] + x[:len(es)])[0, 1]

    def r_club(es):
        H = nx.Graph(es)
        nx.set_node_attributes(H, {v: G.nodes[v]["club"] for v in H}, "club")
        return nx.attribute_assortativity_coefficient(H, "club")
    for code, r in (("assortativity(error=true)", r_deg), ("assortativity(club, error=true)", r_club)):
        r0 = r(es)
        want = np.sqrt(sum((r0 - r(es[:i] + es[i + 1:])) ** 2 for i in range(len(es))))
        assert ev(s, code) == (pytest.approx(r0), pytest.approx(want))


def test_partition_overlap(s):
    G = nx.karate_club_graph()
    load(s, G)
    rng = np.random.default_rng(1)
    a = [int(x) for x in rng.integers(0, 3, 34)]
    b = [(x + 1) % 3 if rng.random() < 0.8 else int(rng.integers(0, 4)) for x in a]
    run(s, "addNodeField('pa', INTEGER, 0)\naddNodeField('pb', INTEGER, 0)")
    for v, x, y in zip(s.graph._nodes_list(), a, b):
        v.pa, v.pb = x, y
    c = Counter(zip(a, b))
    best = max(sum(c[(i, p[i])] for i in range(3)) for p in itertools.permutations(range(4), 3))
    assert ev(s, "compareClusters(pa, pb, method='overlap')") == pytest.approx(best / 34)


def test_duplication_divergence_and_log_bins(s):
    run(s, "makeDuplicationDivergence(200, 0.4, seed=3)")
    H = nx.duplication_divergence_graph(200, 0.4, seed=3)
    assert (len(s.graph._nodes), len(s.graph._edges)) == (200, H.number_of_edges())
    k = [d for _v, d in H.degree()]
    edges = np.logspace(0, np.log10(max(k) + 1), 16)
    got = ev(s, "degreeDistribution(bins=15)")
    assert np.allclose(got["bins"], edges) and np.allclose(got["density"], np.histogram(k, edges, density=True)[0])
    # the course's linear binning: numpy.linspace(0, kmax + 1, bins + 1), plotted at the midpoints
    lin = np.linspace(0, max(k) + 1, 51)
    got = ev(s, "degreeDistribution(bins=50, linear=true)")
    assert np.allclose(got["density"], np.histogram(k, lin, density=True)[0])
    assert np.allclose(got["mids"], lin[1:] - np.diff(lin) / 2)


def test_to_undirected_pairs_keeps_parallel_streets(s):
    # two streets between a and b, one two-way (two arcs) and one one-way; and a two-way b-c
    run(s, "addNode('a'); addNode('b'); addNode('c')\naddEdgeField('street', VARCHAR, '')\n"
           "addDirectedEdge('a', 'b', street='x'); addDirectedEdge('b', 'a', street='y')\n"
           "addDirectedEdge('b', 'a', street='x'); addDirectedEdge('b', 'c', street='z')\n"
           "addDirectedEdge('c', 'b', street='z')")
    run(s, "toUndirected(pairs=true)")
    assert sorted(e.street for e in s.graph._edges_list()) == ["x", "y", "z"]
    assert not any(e._directed for e in s.graph._edges_list())
    run(s, "undo()\ntoUndirected()")
    assert len(s.graph._edges) == 2
