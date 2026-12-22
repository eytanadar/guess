"""triadCensus(): Batagelj & Mrvar (2001) in numpy, checked against networkx and brute force."""
import itertools
import math
import random

import networkx as nx
from networkx.algorithms.triads import TRICODES

import guess.structure as st
from guess.structure import _directed, triad_census
from tests.test_twomode import _s


def _random_graph(s, seed):
    r = random.Random(seed)
    n = r.randint(3, 30)
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    for i in range(n):
        s.run(f"addNode('n{i}')")
    for _ in range(r.randint(0, 3 * n)):
        a, b = r.randrange(n), r.randrange(n)
        s.run(f"add{'Directed' if r.random() < .7 else ''}Edge(n{a}, n{b})")      # self-loops too


def test_table_1_is_networkx_tricode_table():
    assert list(st._TRICODE_TYPE + 1) == list(TRICODES)


def test_counts_and_members_match_networkx_and_brute_force():
    s = _s()
    for seed in range(15):
        _random_graph(s, seed)
        G = _directed(s.graph)
        for chunk in (4_000_000, 2):                     # chunking must not change anything
            census, members = triad_census(s.graph, members=True, chunk=chunk)
            assert census == dict(nx.triadic_census(G)), seed
        nodes = s.graph._nodes_list()
        want = {t: set() for t in st.TRIAD_TYPES}
        for tri in itertools.combinations(range(len(nodes)), 3):
            H = nx.DiGraph(G.subgraph([nodes[i] for i in tri]))
            H.remove_edges_from(nx.selfloop_edges(H))
            if H.to_undirected().number_of_edges() >= 2:  # connected triads list their nodes
                want[nx.triad_type(H)].update(tri)
        assert {t: m for t, m in members.items() if m} == {t: m for t, m in want.items() if m}, seed


def test_command_methods_agree_and_count_a_known_graph():
    s = _s()
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    for v in "abcd":
        s.run(f"addNode('{v}')")
    s.run("addDirectedEdge(a, b)\naddDirectedEdge(b, c)\naddDirectedEdge(c, a)\naddEdge(c, d)")
    assert s.run("__a = triadCensus(False)\n__b = triadCensus(False, method='networkx')")
    a = s.ns["__a"]
    assert a == s.ns["__b"]
    # abc is a cycle; abd has one arc (a->b); acd and bcd hang off the mutual pair c-d
    assert a["030C"] == 1 and a["012"] == 1 and sum(a.values()) == 4
    assert not s.run("triadCensus(method='moody')")


def test_panel_draws_the_16_types_with_their_nodes():
    from guess.session import Session
    from tests.test_gython import Recorder
    rec = Recorder()
    s = Session(rec)
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    for v in "abcd":
        s.run(f"addNode('{v}')")
    s.run("addDirectedEdge(a, b)\naddDirectedEdge(b, c)\naddDirectedEdge(c, a)\naddEdge(c, d)")
    assert s.run("triadCensus(False, panel=true)")
    (chart,) = rec.of("tiles")
    tiles = {t["label"]: t for t in chart["tiles"]}
    assert list(tiles) == list(st.TRIAD_TYPES)
    # each tile's drawing is its own type: arcs among nodes 0, 1, 2
    for kind, t in tiles.items():
        H = nx.DiGraph()
        H.add_nodes_from(range(3))
        H.add_edges_from(zip(t["edges"][::2], t["edges"][1::2]))
        assert nx.triad_type(H) == kind
    g = s.graph._nodes
    assert sorted(i for _k, i in tiles["030C"]["ids"]) == sorted(g[v]._id for v in "abc")
    assert tiles["030C"]["caption"].startswith("1 ") and tiles["003"]["ids"] == []
    assert tiles["030C"]["tip"] == ["1 cycle"]
    assert s.run("triadCensus(False, panel=true, trials=4)")
    tip = {t["label"]: t for t in rec.of("tiles")[-1]["tiles"]}["021C"]["tip"]
    assert tip[1].startswith("random graphs: ") and "±" in tip[1]


def test_trials_give_z_scores_under_both_nulls():
    s = _s()
    # a graph full of transitive triples: far more 030T than either null gives
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    for i in range(40):
        s.run(f"addNode('n{i}')")
    for i in range(40):
        for d in (1, 2):
            if i + d < 40:
                s.run(f"addDirectedEdge(n{i}, n{i + d})")
    for null in ("degree", "man"):
        assert s.run(f"__r = triadCensus(False, trials=10, null='{null}', seed=1)")
        r = s.ns["__r"]
        assert set(r) == set(st.TRIAD_TYPES) and r["030T"]["count"] == 38
        assert r["030T"]["z"] > 3, (null, r["030T"])
        assert sum(x["random"] for x in r.values()) == math.comb(40, 3)
    assert s.run("__a = triadCensus(False, trials=5, seed=3)\n__b = triadCensus(False, trials=5, seed=3)")
    assert s.ns["__a"] == s.ns["__b"]                       # seeded
    assert not s.run("triadCensus(trials=1)") and not s.run("triadCensus(trials=5, null='erdos')")


def test_an_undirected_graph_gets_the_four_undirected_types():
    import numpy as np
    from guess.session import Session
    from guess.structure import _arcs, rewired_arcs
    from tests.test_gython import Recorder
    rec = Recorder()
    s = Session(rec)
    assert s.run("makeSample('karate')\n__c = triadCensus(False, panel=true)")
    c = s.ns["__c"]
    assert list(c) == ["003", "102", "201", "300"] and sum(c.values()) == math.comb(34, 3)
    G = nx.karate_club_graph()
    wedges = sum(d * (d - 1) // 2 for _v, d in G.degree())
    assert c["300"] == 45 and c["201"] == wedges - 3 * 45
    tiles = rec.of("tiles")[-1]["tiles"]
    assert [t["label"] for t in tiles] == list(c) and not any(t["directed"] for t in tiles)
    assert [len(t["edges"]) // 2 for t in tiles] == [0, 1, 2, 3]       # each edge drawn once
    # undirected rewiring keeps every degree and stays a simple graph
    n, A = _arcs(s.graph)
    E = A[A[:, 0] < A[:, 1]]
    B = rewired_arcs(n, E, np.random.default_rng(0), undirected=True)
    deg = lambda X: np.bincount(X.ravel(), minlength=n)
    assert (deg(B) == deg(E)).all() and (B[:, 0] != B[:, 1]).all()
    assert len({(min(a, b), max(a, b)) for a, b in B.tolist()}) == len(B)
    assert s.run("__r = triadCensus(False, trials=10)")
    r = s.ns["__r"]
    assert list(r) == list(c) and r["300"]["z"] > 1         # karate has more triangles than its degrees give
