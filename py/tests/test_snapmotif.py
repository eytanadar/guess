"""motifClusters and ncpPlot (snapmotif.py)."""
import itertools
import random
import time

from guess import Session, snapmotif
from tests.test_gython import Recorder
from tests.test_small_batch import _s, ev


def _g(edges, n, directed=False):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    snapmotif.install(s)
    for i in range(n):
        s.graph.addNode(f"n{i}")
    for a, b in edges:
        s.graph.addEdge(f"n{a}", f"n{b}", directed)
    return s


def _clique(nodes):
    return list(itertools.combinations(nodes, 2))


def _sets(groups):
    return [{x._name for x in c} for c in groups]


def test_motif_instances_match_the_paper():
    def count(edges, motif, n=4):
        return len(snapmotif.motif_instances(_g(edges, n, True).graph, motif)[1])
    assert count([(0, 1), (1, 2), (2, 0)], "M1") == 1
    assert count([(0, 1), (1, 2), (0, 2)], "M5") == 1 and count([(0, 1), (1, 2), (0, 2)], "M1") == 0
    assert count([(0, 1), (1, 0), (1, 2), (2, 1), (0, 2), (2, 0)], "M4") == 1
    assert count([(0, 1), (0, 2)], "M8") == 1 and count([(1, 0), (2, 0)], "M10") == 1
    assert count([(0, 2), (0, 3), (1, 2), (1, 3)], "bifan") == 1


def test_triangle_motif_separates_groups_that_edges_mix():
    # A = clique A2 (0-7) + A1 (8-13), each A1 node tied to two A2 nodes; B likewise (14-27).
    # A1 and B1 form a complete bipartite block: 36 edges across but no triangles across.
    A2, A1, B2, B1 = range(0, 8), range(8, 14), range(14, 22), range(22, 28)
    edges = _clique(A2) + _clique(B2) + [(a, b) for a in A1 for b in B1]
    edges += [(a, A2[i % 8]) for i, a in enumerate(A1)] + [(a, A2[(i + 1) % 8]) for i, a in enumerate(A1)]
    edges += [(b, B2[i % 8]) for i, b in enumerate(B1)] + [(b, B2[(i + 1) % 8]) for i, b in enumerate(B1)]
    edges += [(0, 14), (0, 15)]           # one triangle across
    A = {f"n{i}" for i in [*A2, *A1]}
    B = {f"n{i}" for i in [*B2, *B1]}
    s = _g(edges, 28)
    tri = _sets(ev(s, 'motifClusters("triangle")'))
    assert sorted(tri, key=min) == sorted([A, B], key=min)
    assert ev(s, "len(motif_class == 0)") == 14 and s.graph.node_schema["motif_class"].categorical
    edge = _sets(ev(s, 'motifClusters("edge", name="ec")'))
    assert A not in edge and B not in edge           # edge cuts mix A with B


def test_feed_forward_motif_finds_planted_block():
    rng = random.Random(1)
    block = list(range(10))                           # transitive tournament: every triad is an FFL
    edges = [(a, b) for a, b in _clique(block)]
    rest = range(10, 40)
    edges += [(a, b) for a in rest for b in rest if a != b and rng.random() < 0.12]
    edges += [(rng.choice(block), rng.choice(list(rest))) for _ in range(15)]
    s = _g(edges, 40, directed=True)
    got = _sets(ev(s, 'motifClusters("M5")'))
    planted = {f"n{i}" for i in block}
    assert any(len(c & planted) >= 9 and len(c - planted) <= 2 for c in got), got
    assert len(ev(s, 'motifClusters("M1", count=3)')) == 3


def test_ncp_minimum_at_clique_size():
    edges = _clique(range(12)) + _clique(range(12, 24)) + [(0, 12)]
    s = _g(edges, 24)
    rows = ev(s, "ncpPlot(seeds=10)")
    best = min(rows, key=lambda r: r["conductance"])
    assert best["size"] == 12 and best["nodes"] is not None and len(best["nodes"]) == 12
    assert "Network community profile" in str(s.rec.msgs)


def test_errors_and_sample_graph_timing():
    s = _s()
    snapmotif.install(s)
    assert not s.run('motifClusters("M99")') and "motif should be" in s.rec.of("error")[-1]["summary"]
    t = time.time()
    got = ev(s, 'motifClusters("triangle", count=4)')
    t1 = time.time() - t
    t = time.time()
    rows = ev(s, "ncpPlot(seeds=50)")
    t2 = time.time() - t
    print(f"\nsample graph: motifClusters {t1:.2f}s, ncpPlot(seeds=50) {t2:.2f}s")
    assert len(got) == 4 and rows and t1 < 10 and t2 < 20


def test_three_clusters_on_the_karate_club():
    from tests.test_small_batch import _s, ev
    from guess import snapmotif
    s = _s()
    snapmotif.install(s)
    assert s.run("makeSample('karate')\nc = motifClusters('triangle', count=3)"), s.rec.of("error")
    assert ev(s, "len(c)") == 3
