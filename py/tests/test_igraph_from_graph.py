"""igr.from_graph builds the same igraph graph as _from_nx(to_networkx(...)),
and the callers that use it give the same communities as before."""
import random

import networkx as nx
import pytest

from guess import Session, igr
from guess.algorithms import to_networkx
from guess.analysis import _positive_weights
from guess.model import Graph
from tests.test_gython import Recorder

pytest.importorskip("igraph")


def make(seed, n=60, m=200, directed=0.0, weighted=True):
    """Random graph with duplicate edges, self-loops, isolated nodes, odd weights."""
    rnd = random.Random(seed)
    g = Graph()
    nodes = [g.addNode(f"v{i}") for i in range(n)]
    for _ in range(m):
        a, b = rnd.choice(nodes[: n - 5]), rnd.choice(nodes[: n - 5])     # last 5 isolated
        if rnd.random() < 0.05:
            b = a
        e = g.addEdge(a, b, rnd.random() < directed)
        if weighted:
            e.weight = rnd.choice([0.5, 2.0, 3.0, 0.0, -1.0, 1.0])
    for e in list(g._edges_list())[:20]:          # duplicates, some reversed
        g.addEdge(e._n2, e._n1, e._directed, weight=2.5)
    return g


GRAPHS = [(s, d, w) for s in (1, 2) for d in (0.0, 0.5, 1.0) for w in (True, False)]


@pytest.mark.parametrize("seed,directed,weighted", GRAPHS)
@pytest.mark.parametrize("as_directed", [None, False, True])
@pytest.mark.parametrize("weight", [None, "weight"])
def test_from_graph_matches_from_nx(seed, directed, weighted, as_directed, weight):
    g = make(seed, directed=directed, weighted=weighted)
    _ig, H0, nodes0, pairs, w0 = igr._from_nx(to_networkx(g, directed=as_directed), weight)
    _ig, H1, nodes1, edges, w1 = igr.from_graph(g, weight, directed=as_directed)
    assert nodes1 == nodes0
    assert H1.is_directed() == H0.is_directed()
    assert H1.get_edgelist() == H0.get_edgelist()
    assert w1 == w0
    assert edges == [d["edge"] for _a, _b, d in pairs]


def old_louvain(g, resolution, seed, levels=False):
    G = to_networkx(g, directed=False)
    _positive_weights(G)
    return G, igr.louvain(G, weight="weight", resolution=resolution, seed=seed, levels=levels)


@pytest.mark.parametrize("seed,directed,weighted", GRAPHS)
def test_seeded_louvain_unchanged(monkeypatch, seed, directed, weighted):
    monkeypatch.setattr(igr, "LOUVAIN_IGRAPH_EDGES", 0)
    g = make(seed, n=300, m=1200, directed=directed, weighted=weighted)
    for res, s in ((1.0, 0), (0.5, 3), (2.0, 7)):
        G, old = old_louvain(g, res, s)
        new, modularity = igr.louvain_graph(g, res, s)
        assert new == old
        assert modularity(new) == pytest.approx(
            nx.community.modularity(G, new, weight="weight", resolution=res), abs=1e-12)
        assert igr.louvain_graph(g, res, s, levels=True)[0] == old_louvain(g, res, s, levels=True)[1]


def test_small_graphs_keep_networkx():
    g = make(1)
    assert igr.louvain_graph(g) is None


def canon(parts):
    return sorted(map(frozenset, parts), key=lambda c: min(n._id for n in c))


def test_louvain_clusters_on_rmat_unchanged():
    rec = Recorder()
    s = Session(rec)
    assert s.run("makeRMat(3000, 9000, seed=1, directed=False, layout=False)")
    assert igr.louvain_graph(s.graph) is not None          # big enough for igraph
    _G, old = old_louvain(s.graph, 1.0, 0)
    assert s.run("cs = louvainClusters()\nlv = louvainLevels()"), rec.of("error")
    got = {}
    for n in s.graph._nodes_list():
        got.setdefault(n._vals["louvain_class"], set()).add(n)
    assert canon(got.values()) == canon(old)
    _G, lv = old_louvain(s.graph, 1.0, 0, levels=True)
    coarse = {}
    for n in s.graph._nodes_list():
        coarse.setdefault(n._vals["louvain_level1"], set()).add(n)
    assert canon(coarse.values()) == canon(lv[-1])
