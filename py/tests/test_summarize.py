import itertools
import random

import networkx as nx

from guess.session import Session
from guess.summarize import LN, area_bits, summarize
from tests.test_gython import Recorder


def planted():
    r = random.Random(1)
    n = 300
    G = nx.gnm_random_graph(n, 300, seed=1)
    nodes = list(range(n))
    r.shuffle(nodes)
    parts = {"clique": nodes[:12], "star": nodes[12:43], "bip": nodes[43:57]}
    G.add_edges_from(itertools.combinations(parts["clique"], 2))
    G.add_edges_from((parts["star"][0], x) for x in parts["star"][1:])
    G.add_edges_from((a, b) for a in parts["bip"][:6] for b in parts["bip"][6:])
    return G, parts


def test_codes():
    assert LN(1) > 0 and LN(1000) > LN(10)
    assert area_bits(0, 10) == area_bits(10, 10) < area_bits(5, 10)


def test_finds_planted_structures():
    G, parts = planted()
    nb = [set(G[v]) for v in range(len(G))]
    chosen, empty, now = summarize(nb)
    assert now < empty
    found = {}
    for r in chosen:
        for name, P in parts.items():
            if len(set(r["nodes"]) & set(P)) >= 0.8 * len(P):
                found[name] = r["type"]
    assert found == {"clique": "clique", "star": "star", "bip": "bipartite core"}


def make(s, G):
    for v in G:
        s.run(f"addNode('n{v}')")
    for a, b in G.edges():
        assert s.run(f"addEdge(g._nodes['n{a}'], g._nodes['n{b}'])")


def test_command_field_panel_collapse():
    G, parts = planted()
    r = Recorder()
    s = Session(r)
    make(s, G)
    assert s.run("__s = structures(panel=true)"), r.of("error")
    out = s.ns["__s"]
    assert out[0]["type"] == "clique" and out[0]["size"] == 12
    assert {s.graph._nodes[f"n{v}"].structure for v in parts["clique"]} == {0}
    core = next(x for x in out if x["type"] == "bipartite core")
    assert {len(core["left"]), len(core["right"])} == {6, 8}
    assert next(x for x in out if x["type"] == "star")["hub"].name == f"n{parts['star'][0]}"
    tiles = r.of("tiles")[-1]["tiles"]
    assert len(tiles) == len(out) and len(tiles[0]["ids"]) == 12
    before = len(s.graph._nodes_list())
    assert s.run("structures(collapse=true, show=false)"), r.of("error")
    assert len(s.graph._nodes_list()) < before


def test_none_on_small_dense():
    r = Recorder()
    s = Session(r)
    make(s, nx.karate_club_graph())
    assert s.run("__s = structures()")
    assert s.ns["__s"] == [] and any("no structure" in t.get("text", "") for t in r.of("text"))


def test_ksnap_recovers_blocks():
    from guess.summarize import ksnap
    G = nx.stochastic_block_model([20, 20, 20, 20], [[0, .9, 0, 0], [.9, 0, 0, .9], [0, 0, 0, .9], [0, .9, .9, 0]], seed=2)
    nb = [set(G[v]) for v in range(len(G))]
    group, trace = ksnap(nb, [0] * 40 + [1] * 40, 10)
    assert [len(set(group[i * 20:(i + 1) * 20])) for i in range(4)] == [1, 1, 1, 1]
    assert len(set(group)) == 4 and trace[-1] == 0
    same, _ = ksnap(nb, [0] * 40 + [1] * 40, 2)   # k = number of values: the attribute grouping itself
    assert same == [0] * 40 + [1] * 40


def test_supergraph_lossless_and_cost():
    from guess.summarize import encode, rebuild, supergraph_of
    for G in (nx.karate_club_graph(), nx.powerlaw_cluster_graph(300, 3, .3, seed=1),
              nx.stochastic_block_model([20, 20, 20], [[.9, .8, .02], [.8, .05, .02], [.02, .02, .9]], seed=1)):
        nb = [set(G[v]) for v in range(len(G))]
        S = supergraph_of(nb)
        sup, add, rem = encode(S, nb)
        assert rebuild(S, sup, add, rem) == {frozenset(e) for e in G.edges()}
        assert len(sup) + len(add) + len(rem) <= G.number_of_edges()


def test_snap_and_supergraph_commands():
    r = Recorder()
    s = Session(r)
    make(s, nx.karate_club_graph())
    f = s.graph.addNodeField("club", "STRING", "a")
    for v in s.graph._nodes_list():
        f.set(v, "a" if int(v.name[1:]) < 17 else "b")
    assert s.run("snapGroups(club, k=6)"), r.of("error")
    assert len({v.snap_class for v in s.graph._nodes_list()}) == 6
    assert not s.run("snapGroups(club, k=1)")
    assert s.run("__x = supergraph()"), r.of("error")
    x = s.ns["__x"]
    assert x["supernodes"] and x["wrong"] == 0 and len(x["superedges"]) + len(x["add"]) + len(x["remove"]) < 78
    assert s.run("__y = supergraph(lossless=false, show=false)") and s.ns["__y"]["wrong"] > 0
