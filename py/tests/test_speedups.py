"""The fast paths of docs/archive/SPEEDUP_PLAN.md agree with the networkx / pure-Python code they replace."""
import math
import random

import networkx as nx
import numpy as np
import pytest

from guess import igr
from guess.cohesion import local_bridge_spans
from guess.graphtests import _biconnected, _triconnected
from guess.structure import rewired_graph


@pytest.fixture(params=[True, False], ids=["igraph", "no-igraph"])
def both(request):
    old = igr.ENABLED[0]
    igr.ENABLED[0] = request.param
    yield request.param
    igr.ENABLED[0] = old


def graphs(count, directed=False, weights=False):
    for seed in range(count):
        r = random.Random(seed)
        G = nx.gnp_random_graph(r.randint(3, 40), r.random() * .3, seed=seed, directed=directed)
        if weights:
            for a, b in G.edges():
                G[a][b]["dist"] = r.choice([0.25, 0.5, 1.0, 2.0, 3.0])     # sums are exact: no float near-ties
        yield seed, G


def test_local_bridge_spans_match_networkx():
    for seed, G in graphs(30):
        want = {frozenset((a, b)): (-1 if math.isinf(s) else int(s)) for a, b, s in nx.local_bridges(G, with_span=True)}
        assert {frozenset(k): v for k, v in local_bridge_spans(G).items()} == want, seed


def test_betweenness_matches_networkx(both):
    for seed, G in graphs(20, weights=True):
        for directed in (False, True):
            H = G.to_directed() if directed else G
            for w in (None, "dist"):
                for norm in (False, True):
                    got, want = igr.nx_betweenness(H, w, norm), nx.betweenness_centrality(H, weight=w, normalized=norm)
                    assert all(abs(got[v] - want[v]) < 1e-9 * max(1, want[v]) for v in want), (seed, directed, w, norm)
                    got = igr.nx_betweenness(H, w, norm, edges=True)
                    want = nx.edge_betweenness_centrality(H, weight=w, normalized=norm)
                    assert all(abs(got[e] - want[e]) < 1e-9 * max(1, want[e]) for e in want), (seed, directed, w, norm)



def test_distance_matrix_matches_networkx(both):
    for seed, G in graphs(15, weights=True):
        for H in (G, G.to_directed()):
            nodes = list(H)[::-1]                                   # any order
            for w in (None, "dist"):
                D = igr.distance_matrix(H, weight=w, nodes=nodes)
                paths = dict(nx.all_pairs_dijkstra_path_length(H, weight=w) if w else nx.all_pairs_shortest_path_length(H))
                for i, a in enumerate(nodes):
                    for j, b in enumerate(nodes):
                        assert D[i, j] == paths[a].get(b, math.inf), (seed, w)


def test_maximal_cliques_match_networkx(both):
    for seed, G in graphs(15):
        want = sorted(sorted(c) for c in nx.find_cliques(G) if len(c) >= 3)
        assert sorted(sorted(c) for c in igr.maximal_cliques(G, 3)) == want, seed


def test_louvain_small_graphs_keep_networkx_results_and_big_ones_repeat(both):
    G = nx.karate_club_graph()
    assert igr.louvain(G, seed=3) == nx.community.louvain_communities(G, weight="weight", seed=3)
    B = nx.powerlaw_cluster_graph(3000, 4, .3, seed=1)            # 12k edges: igraph when loaded
    a, b = igr.louvain(B, seed=1), igr.louvain(B, seed=1)
    assert a == b and sorted(set().union(*a)) == sorted(B)
    q = nx.community.modularity(B, a)
    assert q > 0.97 * nx.community.modularity(B, nx.community.louvain_communities(B, seed=1))
    levels = igr.louvain(B, seed=1, levels=True)
    assert len(levels) >= 2 and len(levels[0]) >= len(levels[-1])     # finest first


def test_rewired_graph_keeps_degrees():
    G = nx.powerlaw_cluster_graph(300, 3, .3, seed=2)
    R = rewired_graph(G, seed=5)
    assert dict(R.degree()) == dict(G.degree()) and nx.number_of_selfloops(R) == 0
    assert len(set(map(frozenset, R.edges())) & set(map(frozenset, G.edges()))) < 0.5 * G.number_of_edges()


def test_triconnected_igraph_agrees(both):
    for seed in range(40):
        r = random.Random(seed)
        G = nx.gnp_random_graph(r.randint(4, 14), r.uniform(.3, .9), seed=seed)
        adj = [sorted(G[v]) for v in G]
        want = len(G) >= 4 and nx.is_connected(G) and nx.node_connectivity(G) >= 3
        assert _triconnected(adj) == want, seed
    assert _biconnected([[1, 2], [0, 2], [0, 1]])


def _power_edges_reference(nb, min_edges=4):
    """powerGraph's choice as first written: every candidate re-scored each round."""
    n = len(nb)
    cands = {frozenset(s) for s in nb if len(s) >= 2}
    for a in range(n):
        for b in range(a + 1, n):
            if len(nb[a] & nb[b]) >= 2:
                cands.add(frozenset(nb[a] & nb[b]))
    options = []
    for A in cands:
        common = set.intersection(*(nb[x] for x in A)) - A
        if common:
            options.append((A, frozenset(common)))
        if len(A) >= 3 and all(nb[x] >= A - {x} for x in A):
            options.append((A, A))
    covered, chosen = set(), []

    def links(A, B):
        return {(min(a, b), max(a, b)) for a in A for b in B if a != b}
    while options:
        s, k = max((len(links(A, B) - covered), k) for k, (A, B) in enumerate(options))
        if s < min_edges:
            break
        A, B = options.pop(k)
        covered |= links(A, B)
        chosen.append((A, B))
    return chosen


def test_power_graph_picks_what_the_full_rescan_picked():
    from guess.session import Session
    from tests.test_gython import Recorder
    for seed in range(12):
        r = random.Random(seed)
        G = nx.gnp_random_graph(r.randint(8, 30), r.uniform(.15, .5), seed=seed)
        s = Session(Recorder())
        s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
        for v in G:
            s.run(f"addNode('v{v}')")
        for a, b in G.edges():
            s.run(f"addEdge(v{a}, v{b})")
        assert s.run("__p = powerGraph(show=false)")
        nodes = s.graph._nodes_list()
        got = [sorted(n.name for n in grp if hasattr(n, "name") and not hasattr(n, "node1")) for grp in s.ns["__p"]]
        ix = {int(n.name[1:]): i for i, n in enumerate(nodes)}
        nb = [set() for _ in nodes]
        for a, b in G.edges():
            nb[ix[a]].add(ix[b]); nb[ix[b]].add(ix[a])
        want = [sorted(nodes[x].name for x in (A | B)) for A, B in _power_edges_reference(nb)]
        assert got == want, seed


def test_n_clans_same_with_and_without_igraph():
    from guess.session import Session
    from tests.test_gython import Recorder
    results = []
    for on in (True, False):
        old = igr.ENABLED[0]
        igr.ENABLED[0] = on
        try:
            got = []
            for seed in range(6):
                G = nx.gnp_random_graph(25, .15, seed=seed)
                s = Session(Recorder())
                s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
                for v in G:
                    s.run(f"addNode('v{v}')")
                for a, b in G.edges():
                    s.run(f"addEdge(v{a}, v{b})")
                assert s.run("__c = nClans(2)")
                got.append(sorted(sorted(n.name for n in grp if not hasattr(n, "node1")) for grp in s.ns["__c"]))
            results.append(got)
        finally:
            igr.ENABLED[0] = old
    assert results[0] == results[1] and any(results[0])
