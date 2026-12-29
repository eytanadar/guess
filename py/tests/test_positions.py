"""Positions, roles and multivariate tools (docs/archive/PHYS7332_PLAN.md batch BD). Reference
numbers come from networkx, numpy, or R (igraph, sna, cluster) on the small graphs here."""
import itertools
import math

import networkx as nx
import numpy as np
import pytest

from guess import Session
from guess.model import STRING
from guess.structure import TRIAD_TYPES, _dyad_arcs, census_of_arcs, man_moments
from tests.test_gython import Recorder
from tests.test_snaextra import D, close, field, graph, val

# set.seed(7) in R: an 8-node valued digraph F (values 1-3) and an undirected task graph T
F = [(1, 0, 2), (7, 0, 2), (7, 1, 3), (1, 2, 3), (4, 2, 1), (0, 3, 3), (7, 3, 3), (1, 4, 3), (5, 4, 3), (0, 5, 2),
     (1, 5, 2), (2, 5, 3), (0, 6, 3), (2, 6, 2), (1, 7, 2), (5, 7, 2)]
T = [(1, 2), (0, 4), (1, 4), (2, 4), (3, 4), (0, 6), (1, 6), (3, 6), (0, 7), (1, 7), (3, 7), (4, 7), (5, 7)]


def multiplex():
    s = Session(Recorder())
    gr = s.graph
    nodes = [gr.addNode(str(i)) for i in range(8)]
    kind = gr.addEdgeField("kind", STRING, None)
    for a, b, w in F:
        e = gr.addEdge(nodes[a], nodes[b], True)
        e.weight = w
        kind.set(e, "friend")
    for a, b in T:
        kind.set(gr.addEdge(nodes[a], nodes[b], False), "task")
    return s


def same_partition(a, b):
    return len(set(zip(a, b))) == len(set(a)) == len(set(b))


def test_directed_closeness_and_in_gilschmidt():
    s = graph(D, 9)
    G = nx.DiGraph(D)
    # igraph closeness(mode=, normalized=TRUE) = networkx's without wf_improved (in: distances to the node)
    close(field(s, "incloseness"), [nx.closeness_centrality(G, wf_improved=False)[i] for i in range(9)])
    close(field(s, "outcloseness"), [nx.closeness_centrality(G.reverse(), wf_improved=False)[i] for i in range(9)])
    val(s, "gilSchmidt(normalize=false, mode='in', name='gi')")
    close(field(s, "gi"), [nx.harmonic_centrality(G)[i] for i in range(9)])


def test_local_node_connectivity():
    s = graph(D, 9)
    G = nx.DiGraph(D)
    for a, b in [(8, 2), (3, 2), (0, 5)]:
        assert val(s, f"nodeConnectivity('{a}', '{b}')") == nx.node_connectivity(G, a, b)
    k4 = graph(list(itertools.combinations(range(4), 2)), 4, directed=False)
    assert val(k4, "nodeConnectivity('0', '1')") == 3          # the direct edge counts as a path


def test_man_moments_match_enumeration():
    # every graph on 4 nodes with 1 mutual, 2 one-way and 3 empty pairs, equally likely
    n, pairs = 4, list(itertools.combinations(range(4), 2))
    runs = []
    for m in pairs:
        rest = [p for p in pairs if p != m]
        for one in itertools.combinations(rest, 2):
            for flips in itertools.product((0, 1), repeat=2):
                arcs = [m, m[::-1]] + [p[::-1] if f else p for p, f in zip(one, flips)]
                A = np.array(sorted(arcs), np.int64)
                c = census_of_arcs(n, A)
                runs.append([c[k] for k in TRIAD_TYPES])
    runs = np.array(runs, float)
    E, C = man_moments(n, 1, 2)
    close(E, runs.mean(0), 1e-9)
    close(C, np.cov(runs, rowvar=False, bias=True), 1e-9)


def test_man_moments_near_simulation():
    rng = np.random.default_rng(1)
    E, C = man_moments(10, 5, 12)
    runs = []
    for _ in range(4000):
        c = census_of_arcs(10, _dyad_arcs(10, 5, 12, rng))
        runs.append([c[k] for k in TRIAD_TYPES])
    runs = np.array(runs, float)
    assert np.abs(runs.mean(0) - E).max() < 0.3
    assert np.abs(np.cov(runs, rowvar=False) - C).max() < 2


def test_triad_test_tau():
    s = graph(D, 9)
    r = val(s, "triadTest(show=false)")
    assert sum(r["expected"].values()) == pytest.approx(math.comb(9, 3))
    assert r["count"] == {k: v for k, v in nx.triadic_census(nx.DiGraph(D)).items()}
    w = {"030T": 1, "120U": 1, "300": 1, "030C": -1}
    r = val(s, f"triadTest({w}, show=false)")
    wv = np.array([w.get(k, 0) for k in TRIAD_TYPES], float)
    Cm = np.array([[r["covariance"][a][b] for b in TRIAD_TYPES] for a in TRIAD_TYPES])
    Tv = np.array([r["count"][k] for k in TRIAD_TYPES], float)
    Ev = np.array([r["expected"][k] for k in TRIAD_TYPES])
    assert r["tau"] == pytest.approx(wv @ (Tv - Ev) / math.sqrt(wv @ Cm @ wv))


def test_triad_positions_brute_force():
    s = graph(D, 9)
    rows = val(s, "triadPositions()").value
    labels = [(r["triad"], r["out"], r["in"]) for r in rows]
    assert len(set(labels)) == 36
    G = nx.DiGraph(D)
    G.add_nodes_from(range(9))
    want = np.zeros((9, 36), int)
    for tri in itertools.combinations(range(9), 3):
        t = nx.triad_type(G.subgraph(tri))
        H = G.subgraph(tri)
        for v in tri:
            want[v, labels.index((t, H.out_degree(v), H.in_degree(v)))] += 1
    got = np.array([[getattr(v, f"triadpos{j + 1}") for j in range(36)] for v in s.graph._nodes_list()])
    assert (got == want).all()
    assert (got.sum(1) == 28).all()


def test_impute_symmetric_and_probabilistic():
    # 0, 1 answered; 2, 3 didn't. 0 -> 2, 1 -> 2, 1 -> 3, and 0 <-> 1
    s = graph([(0, 2), (1, 2), (1, 3), (0, 1), (1, 0)], 4)
    s.run("addNodeField('respondent', 'BOOLEAN', True)")
    for v in s.graph._nodes_list():
        v.respondent = v._name in ("0", "1")
    new = val(s, "imputeTies(method='symmetric')")
    assert sorted((e._n1._name, e._n2._name) for e in new) == [("2", "0"), ("2", "1"), ("3", "1")]
    s.run("remove(imputed > 0)")
    assert val(s, "imputeTies(method='probabilistic', chance=0)") == []     # nothing kept
    assert len(val(s, "imputeTies(method='probabilistic')")) == 3         # respondents' reciprocity is 1


def test_field_correlations():
    s = graph(D, 9)
    r = val(s, "fieldCorrelations([indegree, outdegree, betweenness])")
    X = np.array([[v.indegree, v.outdegree, v.betweenness] for v in s.graph._nodes_list()], float)
    R = np.corrcoef(X, rowvar=False)
    assert r["indegree"]["betweenness"] == pytest.approx(R[0, 2])
    assert r["outdegree"]["outdegree"] == pytest.approx(1)


def test_structural_distance_against_r():
    s = multiplex()
    Dm = val(s, "structuralDistance(relation=kind, weight=weight)")
    close(Dm.values[0, 1:4], [6.6370340592, 5.1097746956, 5.4189632640])     # R: dist(cbind(st(F), t(st(F)), st(T)))
    s.ns["Dm"] = Dm
    val(s, "hierarchicalClusters(Dm, 'complete', 3)")
    assert same_partition(field(s, "hclust_class"), [1, 2, 1, 2, 1, 3, 3, 1])
    val(s, "hierarchicalClusters(Dm, 'ward', 3)")
    assert same_partition(field(s, "hclust_class"), [1, 1, 1, 1, 2, 3, 3, 2])
    close(sorted(s.last_dendrogram["heights"]), [5.1097746956, 5.6411139889, 5.9910960117, 6.0594026806,
                                                 7.5567110183, 7.8220747295, 9.2560465784])
    val(s, "mds(matrix=Dm)")                                  # R's cmdscale, up to sign
    close(np.abs(field(s, "mds1")), [1.7704942910, 4.1469748476, 0.5745242957, 2.3960025255, 2.7302540918,
                                     0.9525584588, 2.1291580900, 3.8320936454])
    q = val(s, "clusterQuality(hclust_class, Dm)")            # cluster::silhouette; CH by hand in R
    assert q["silhouette"] == pytest.approx(0.1022328653)
    assert q["calinskiHarabasz"] == pytest.approx(1.9566056705)


def test_weighted_block_density_against_sna():
    s = multiplex()
    s.run("addNodeField('pos', 'INT', 0)")
    for v, c in zip(s.graph._nodes_list(), [1, 1, 1, 1, 2, 3, 3, 2]):
        v.pos = c
    s.run("remove(kind == 'task')")
    d = val(s, "blockDensity(pos, permutations=0, weight=weight)")["density"]
    # sna::blockmodel(F, ec=...)$block.model
    want = [[0.6666666667, 0.625, 1.5], [1.125, 0, 0], [0, 1.25, 0]]
    close([[d[a][b] for b in (1, 2, 3)] for a in (1, 2, 3)], want, 1e-4)


def test_weighted_structural_similarity():
    s = multiplex()
    s.run("remove(kind == 'task')")
    val(s, "hierarchicalClusters('structural', 'average', 3, weight=weight)")
    X = np.zeros((8, 8))
    for a, b, w in F:
        X[a, b] = w
    from guess.cohesion import agglomerate
    merges, _h = agglomerate(np.corrcoef(np.hstack([X, X.T])), "average")
    assert merges == s.last_dendrogram["merges"]


def test_kmeans_concor_and_ward_on_fields():
    s = graph([], 9, directed=False)
    pts = [(0, 0), (0.2, 0.1), (0.1, 0.3), (5, 5), (5.2, 5.1), (4.9, 5.3), (0, 5), (0.1, 5.2), (0.3, 4.9)]
    for v, (x, y) in zip(s.graph._nodes_list(), pts):
        v.x, v.y = x, y
    val(s, "kmeansClusters([x, y], 3)")
    assert same_partition(field(s, "kmeans_class"), [0, 0, 0, 1, 1, 1, 2, 2, 2])
    val(s, "hierarchicalClusters([x, y], 'ward', 3)")
    assert same_partition(field(s, "hclust_class"), [0, 0, 0, 1, 1, 1, 2, 2, 2])
    q = val(s, "clusterQuality(hclust_class, [x, y])")
    assert q["silhouette"] > 0.9
    s.run("addNodeField('f1', 'DOUBLE', 0); addNodeField('f2', 'DOUBLE', 0); addNodeField('f3', 'DOUBLE', 0)")
    for i, v in enumerate(s.graph._nodes_list()[:6]):          # two kinds of profile, a little noise
        v.f1, v.f2, v.f3 = (1 + i / 50, 0, 1) if i < 3 else (0, 1, i / 50)
    val(s, "concor(fields=[f1, f2, f3])")
    assert same_partition(field(s, "concor_class")[:6], [0, 0, 0, 1, 1, 1])


def test_correspondence_details():
    s = Session(Recorder())
    gr = s.graph
    kind = gr.addNodeField("kind", STRING, None)
    M = np.array([[5, 1, 0, 2], [1, 4, 2, 0], [0, 2, 6, 1]], float)
    rows = [gr.addNode(f"r{i}") for i in range(3)]
    cols = [gr.addNode(f"c{j}") for j in range(4)]
    for v in rows:
        kind.set(v, "row")
    for v in cols:
        kind.set(v, "col")
    for i, j in zip(*np.nonzero(M)):
        gr.addEdge(rows[i], cols[j], False).weight = M[i, j]
    r = val(s, "correspondenceAnalysis(kind, rows='row', weight=weight, dims=2, details=true)")
    E = np.outer(M.sum(1), M.sum(0)) / M.sum()
    assert r["chisq"] == pytest.approx(((M - E) ** 2 / E).sum())
    assert r["df"] == 6 and len(r["eigenvalues"]) == 2
    ctr = np.array([r["contributions"][v] for v in rows])
    close(ctr.sum(0), [1, 1])
    close([sum(r["cos2"][v]) for v in rows], [1, 1, 1])      # two axes hold all of a 3-row table


def test_ego_homophily_and_wide_file(tmp_path):
    egos = [{"id": 1, "sex": "f"}, {"id": 2, "sex": "f"}, {"id": 3, "sex": "m"}, {"id": 4, "sex": "m"}]
    alters = [{"id": 1, "alterID": 1, "sex": "f"}, {"id": 1, "alterID": 2, "sex": "f"},
              {"id": 2, "alterID": 1, "sex": "m"}, {"id": 3, "alterID": 1, "sex": "m"},
              {"id": 3, "alterID": 2, "sex": "m"}, {"id": 4, "alterID": 1, "sex": "f"}]
    ties = [{"id": 1, "Source": 1, "Target": 2}, {"id": 3, "Source": 1, "Target": 2}]
    s = graph([], 1)
    s.ns.update(E=egos, A=alters, AA=ties)
    e = val(s, "egoData(E, A, AA, egoID='id')")
    r = val(s, "egoHomophily(egoData(E, A, AA, egoID='id'), 'sex')")
    # 4 of 6 pairs match (odds 2); random pairs: 4 of 12 match (odds 1/2)
    assert r["oddsRatio"] == pytest.approx(4) and r["observed"] == pytest.approx(4 / 6)
    p = tmp_path / "wide.csv"
    p.write_text("id,sex,sex1,sex2,close12\n1,f,f,f,1\n2,f,m,,\n3,m,m,m,1\n4,m,f,,0\n")
    w = val(s, f"egoData({str(p)!r}, 2, aaties='close', egoID='id')")
    assert [len(a) for a in w.alters] == [len(a) for a in e.alters] and w.ties == e.ties
    assert [[d["sex"] for d in a] for a in w.alters] == [[d["sex"] for d in a] for a in e.alters]
