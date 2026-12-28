import itertools
import random

import pytest

from guess import graphtests as gt
from tests.test_netops import graph
from tests.test_small_batch import _s, ev


def k(n):
    return list(itertools.combinations(range(n), 2))


def cycle(n):
    return [(i, (i + 1) % n) for i in range(n)]


def grid(w, h):
    return [((x, y), (x + 1, y)) for x in range(w - 1) for y in range(h)] + \
           [((x, y), (x, y + 1)) for x in range(w) for y in range(h - 1)]


def named(edges):
    return [(f"v{a}", f"v{b}") for a, b in edges]


K33 = [(a, b) for a in range(3) for b in range(3, 6)]
PETERSEN = cycle(5) + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
WHEEL = cycle(8) + [(8, i) for i in range(8)]


def _run_tests(s, edges, directed=False):
    graph(s, named(edges), directed=directed)
    return {t: ev(s, f"{t}()") for t in ("isSimple", "isConnected", "isAcyclic", "isTree", "isBiconnected",
                                         "isTriconnected", "isPlanar", "isOuterplanar")}


def test_planarity():
    s = _s()
    assert not _run_tests(s, k(5))["isPlanar"]
    assert not _run_tests(s, K33)["isPlanar"]
    assert not _run_tests(s, PETERSEN)["isPlanar"]
    for planar in (k(4), grid(6, 5), WHEEL):
        assert _run_tests(s, planar)["isPlanar"], planar
    rnd = random.Random(1)
    tree = [(i, rnd.randrange(i)) for i in range(1, 400)]
    r = _run_tests(s, tree)
    assert r["isPlanar"] and r["isTree"] and r["isAcyclic"] and r["isOuterplanar"]


def test_outerplanar_and_connectivity():
    s = _s()
    c = _run_tests(s, cycle(6))
    assert c["isOuterplanar"] and c["isBiconnected"] and not c["isTriconnected"] and not c["isAcyclic"]
    k4 = _run_tests(s, k(4))
    assert not k4["isOuterplanar"] and k4["isTriconnected"] and k4["isSimple"]
    p = _run_tests(s, [(0, 1), (1, 2), (2, 3)])
    assert p["isTree"] and p["isConnected"] and not p["isBiconnected"]
    two = _run_tests(s, [(0, 1), (2, 3)])
    assert not two["isConnected"] and not two["isTree"] and two["isAcyclic"]


def test_acyclic_directed_and_simple():
    s = _s()
    assert _run_tests(s, [(0, 1), (1, 2), (0, 2)], directed=True)["isAcyclic"]
    assert not _run_tests(s, [(0, 1), (1, 2), (2, 0)], directed=True)["isAcyclic"]
    assert _run_tests(s, [(0, 1), (1, 0)], directed=True)["isSimple"]
    r = _run_tests(s, [(0, 1), (0, 1)])
    assert not r["isSimple"] and not r["isAcyclic"] and not r["isTree"]
    assert not _run_tests(s, [(0, 0), (0, 1)])["isSimple"]


def test_graph_tests_table():
    s = _s()
    graph(s, named(k(5)))
    assert s.run("graphTests()"), s.rec.of("error")
    out = str(s.rec.of("out"))
    assert "planar" in out and "triconnected" in out


def _adj(n, edges):
    adj = [set() for _ in range(n)]
    for a, b in edges:
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    return adj


def test_against_networkx():
    nx = pytest.importorskip("networkx")
    rnd = random.Random(7)
    for trial in range(400):
        n = rnd.randrange(1, 25)
        if trial % 2:   # a planar triangulated grid with a few extra edges: near the boundary
            w = rnd.randrange(2, 6)
            G = nx.convert_node_labels_to_integers(nx.triangular_lattice_graph(w, w))
            G.remove_edges_from(rnd.sample(list(G.edges), len(G.edges) // 4))
            for _ in range(rnd.randrange(3)):
                G.add_edge(*rnd.sample(list(G.nodes), 2))
        else:
            G = nx.gnm_random_graph(n, rnd.randrange(0, 3 * n + 1), seed=rnd.randrange(10**6))
        n = G.number_of_nodes()
        adj = _adj(n, G.edges)
        assert gt._planar(adj) == nx.is_planar(G), list(G.edges)
        assert gt._cut_vertices(adj) == set(nx.articulation_points(G))
        conn = nx.node_connectivity(G) if n > 1 else 0
        assert gt._biconnected(adj) == (n >= 2 and conn >= 2 or (n == 2 and conn == 1))
        assert gt._triconnected(adj) == (n >= 4 and conn >= 3)
        H = G.copy()
        H.add_edges_from((n, v) for v in range(n))
        assert gt._outerplanar(adj) == nx.is_planar(H)


def test_wl_colors_match_networkx_hashes():
    import networkx as nx
    s = _s()
    assert s.run("makeSample('karate')\nwlColors(2)"), s.rec.of("error")
    # networkx >= 3.5: hashes[v][i] is the class after i rounds (i = 0: the degree)
    h = nx.weisfeiler_lehman_subgraph_hashes(nx.karate_club_graph(), iterations=3)
    for rounds in (0, 1, 2):
        assert s.run(f"wlColors({rounds})"), s.rec.of("error")
        mine, ref = {}, {}
        for n in s.graph._nodes_list():
            mine.setdefault(n.wl_class, set()).add(n.name)
            ref.setdefault(h[int(n.name[1:])][rounds], set()).add(n.name)
        assert sorted(map(sorted, mine.values())) == sorted(map(sorted, ref.values()))
