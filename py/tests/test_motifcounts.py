"""cliqueCensus, typedMotifs, butterflies, bitriangles: checked against networkx and brute force."""
import itertools
import random

import networkx as nx

from guess.motifcounts import clique_counts, wedges_and_triangles
from guess.session import Session
from guess.twomode import bitriangle_count, butterfly_counts
from tests.test_gython import Recorder


def _session(edges, labels=None, directed=False):
    rec = Recorder()
    s = Session(rec)
    s.run("for e in list(g.edges): removeEdge(e)\nfor v in list(g.nodes): removeNode(v)")
    names = sorted({x for e in edges for x in e} | set(labels or {}))
    for v in names:
        s.run(f"addNode('{v}')")
    if labels is not None:
        s.graph.addNodeField("kind", "STRING", None)
        for v, t in labels.items():
            if t is not None:
                s.graph._nodes[v].kind = t
    for a, b in edges:
        s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")
    return s, rec


def test_clique_counts_match_networkx():
    for seed in range(20):
        r = random.Random(seed)
        G = nx.gnp_random_graph(r.randint(5, 30), r.random() * .6, seed=seed)
        counts, per = clique_counts([set(G[v]) for v in G])
        want, pern = {}, {}
        for c in nx.enumerate_all_cliques(G):
            want[len(c)] = want.get(len(c), 0) + 1
            for v in c:
                pern[len(c), v] = pern.get((len(c), v), 0) + 1
        assert counts == want, seed
        assert all(per[k][v] == pern.get((k, v), 0) for k in per for v in G), seed


def test_clique_census_command():
    # K5 plus a pendant: C(5,3)=10 triangles, 5 four-cliques, 1 five-clique
    edges = [(a, b) for a, b in itertools.combinations("abcde", 2)] + [("e", "f")]
    s, rec = _session(edges, directed=True)          # direction is ignored
    assert s.run("__c = cliqueCensus()") and s.ns["__c"] == {3: 10, 4: 5, 5: 1}
    assert s.run("__c = cliqueCensus(4, perNode=true)") and s.ns["__c"] == {3: 10, 4: 5}
    assert s.graph._nodes["a"].cliques3 == 6 and s.graph._nodes["a"].cliques4 == 4 and s.graph._nodes["f"].cliques3 == 0
    assert not s.run("cliqueCensus(2)")
    assert not s.run("cliqueCensus(limit=3)")             # too many: an error, not a hang


def test_typed_motifs_count_by_type_like_brute_force():
    for seed in range(8):
        r = random.Random(seed)
        n = r.randint(6, 16)
        G = nx.gnp_random_graph(n, .35, seed=seed)
        lab = {f"v{i}": r.choice("ABC") if r.random() > .1 else None for i in range(n)}
        s, _rec = _session([(f"v{a}", f"v{b}") for a, b in G.edges()], lab)
        assert s.run("__r = typedMotifs(kind, trials=0)")
        def norm(motif, ts):      # a path is (end, center, end): its two ends in any order
            return (motif, tuple(sorted(ts))) if motif == "triangle" else (motif, ts[1], tuple(sorted((ts[0], ts[2]))))
        got = {norm(row["motif"], list(row["types"])): row["count"] for row in s.ns["__r"]}
        want = {}
        for x, y, z in itertools.combinations(range(n), 3):
            ts = [lab[f"v{i}"] for i in (x, y, z)]
            if None in ts:
                continue
            k = sum(G.has_edge(p, q) for p, q in ((x, y), (y, z), (x, z)))
            if k == 3:
                key = norm("triangle", ts)
            elif k == 2:
                c = next(v for v in (x, y, z) if all(G.has_edge(v, w) for w in (x, y, z) if w != v))
                ends = sorted(lab[f"v{w}"] for w in (x, y, z) if w != c)
                key = norm("path", [ends[0], lab[f"v{c}"], ends[1]])
            else:
                continue
            want[key] = want.get(key, 0) + 1
        assert got == want, seed


def test_typed_motifs_shuffle_finds_homophily_and_draws_a_panel():
    # two dense blocks of different types, joined by one edge: same-type triangles far above shuffles
    A, B = [f"a{i}" for i in range(8)], [f"b{i}" for i in range(8)]
    edges = [e for grp in (A, B) for e in itertools.combinations(grp, 2)] + [("a0", "b0")]
    s, rec = _session(edges, {**{v: "A" for v in A}, **{v: "B" for v in B}})
    assert s.run("__r = typedMotifs(kind, trials=20, seed=1, panel=true)")
    rows = {(r["motif"], tuple(r["types"])): r for r in s.ns["__r"]}
    assert rows["triangle", ("A", "A", "A")]["count"] == 56 and rows["triangle", ("A", "A", "A")]["z"] > 3
    assert rows["triangle", ("A", "A", "B")]["count"] == 0 and rows["triangle", ("A", "A", "B")]["z"] < -3
    tiles = rec.of("tiles")[-1]["tiles"]
    assert tiles and all(len(t["nodes"]) == 12 for t in tiles)
    aaa = next(t for t in tiles if t["label"] == "A · A · A")
    assert len({t for t in aaa["nodes"][3::4]}) == 1 and len(aaa["ids"]) == 8       # one color; the A block
    assert not s.run("typedMotifs(kind, trials=1)") and not s.run("typedMotifs('nosuch')")


def test_butterflies_and_bitriangles_match_brute_force():
    for seed in range(20):
        r = random.Random(seed)
        U, V = r.randint(2, 8), r.randint(2, 8)
        G = nx.bipartite.random_graph(U, V, r.random() * .8, seed=seed)
        n = G.number_of_nodes()
        nb = [set(G[v]) for v in range(n)]
        sides = (list(range(U)), list(range(U, n)))
        total, node, edge = butterfly_counts(nb, sides)
        bfl = [q for q in ((a, b, x, y) for a, b in itertools.combinations(sides[0], 2)
                           for x, y in itertools.combinations(sides[1], 2))
               if all(G.has_edge(*e) for e in ((q[0], q[2]), (q[0], q[3]), (q[1], q[2]), (q[1], q[3])))]
        assert total == len(bfl)
        assert all(node[v] == sum(v in q for q in bfl) for v in range(n))
        assert all(edge.get((min(u, v), max(u, v)), 0) == sum({u, v} <= set(q) for q in bfl) for u, v in G.edges())
        cyc6 = sum(1 for c in nx.simple_cycles(G, length_bound=6) if len(c) == 6)
        assert bitriangle_count(nb, sides) == cyc6, seed


def test_butterflies_and_bitriangles_commands():
    # K(2,3): C(3,2) = 3 butterflies, no 6-cycle; K(3,3): 9 butterflies, 6 bitriangles
    s, _rec = _session([(a, b) for a in "pq" for b in "xyz"])
    assert s.run("__b = butterflies()\n__t = bitriangles()") and s.ns["__b"] == 3 and s.ns["__t"] == 0
    assert s.graph._nodes["p"].butterfly_count == 3 and s.graph._nodes["x"].butterfly_count == 2
    assert all(e.butterfly_count == 2 for e in s.graph._edges_list())
    s, _rec = _session([(a, b) for a in "pqr" for b in "xyz"], {**dict.fromkeys("pqr", "U"), **dict.fromkeys("xyz", "V")})
    assert s.run("__b = butterflies(kind)\n__t = bitriangles(kind)") and (s.ns["__b"], s.ns["__t"]) == (9, 6)
    assert s.run("__c = cycleCounts(6)") and s.ns["__c"][6] == 6
    s, _rec = _session([("a", "b"), ("b", "c"), ("c", "a")])
    assert not s.run("butterflies()")                    # a triangle isn't two-mode


def test_wedges_and_triangles_split_every_connected_triple():
    G = nx.karate_club_graph()
    (pc, _pa, _pb), T = wedges_and_triangles([set(G[v]) for v in G])
    assert len(T) == 45 and len(pc) == sum(d * (d - 1) // 2 for _v, d in G.degree()) - 3 * 45
