"""localCommunity, motifCensus and keyPlayers (snapcommunity.py)."""
import time

from guess import Session, snapcommunity
from tests.test_gython import Recorder
from tests.test_small_batch import _s, ev


def _g(edges, n):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    snapcommunity.install(s)
    for i in range(n):
        s.graph.addNode(f"n{i}")
    for a, b in edges:
        s.graph.addEdge(f"n{a}", f"n{b}")
    return s


def _clique(nodes):
    return [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:]]


def _names(xs):
    return {x._name for x in xs}


def test_local_community_finds_the_seeds_clique():
    s = _g(_clique(range(6)) + _clique(range(6, 12)) + [(5, 6)], 12)
    got = ev(s, "localCommunity(n0)")
    assert _names(got) == {f"n{i}" for i in range(6)}
    assert ev(s, "len(local == true)") == 6
    got = ev(s, "localCommunity([n7, n8], motif='triangle', name='tri')")
    assert _names(got) == {f"n{i}" for i in range(6, 12)}
    # isolated seed is kept as it is, another seed drives the walk
    s.graph.addNode("lone")
    assert "lone" in _names(ev(s, "localCommunity([n0, lone])"))


def test_motif_census_triangles_stand_out():
    # cliques of 4 chained by single edges: far more triangles than a rewiring gives
    edges = []
    for c in range(10):
        base = 4 * c
        edges += _clique(range(base, base + 4)) + ([(base + 3, base + 4)] if c < 9 else [])
    s = _g(edges, 40)
    rows = ev(s, "motifCensus(trials=10)")
    tri = next(r for r in rows if r["name"] == "triangle")
    assert tri["count"] == 40 and tri["z"] > 2
    assert len(tri["_links"]["count"]) == 40
    rows4 = ev(s, "motifCensus(size=4, trials=5)")
    assert next(r for r in rows4 if r["name"] == "clique")["count"] == 10


def test_key_players():
    star = _g([(0, i) for i in range(1, 8)] + [(1, 2)], 8)
    assert _names(ev(star, "keyPlayers(1)")) == {"n0"}
    assert ev(star, "len(key == true)") == 1
    # two 5-cliques joined through node 10: removing it splits the network
    bar = _g(_clique(range(5)) + _clique(range(5, 10)) + [(4, 10), (10, 5)], 11)
    assert [x._name for x in ev(bar, "keyPlayers(1, goal='fragment')")] == ["n10"]
    path = _g([(i, i + 1) for i in range(6)], 7)
    assert [x._name for x in ev(path, "keyPlayers(1, goal='closeness')")] == ["n3"]
    assert len(ev(bar, "keyPlayers(2, goal='reach')")) == 2


def test_sample_graph_timings():
    s = _s()
    snapcommunity.install(s)
    times = {}
    for expr in ("localCommunity(v1)", "localCommunity(v73, motif='triangle')", "motifCensus()",
                 "motifCensus(size=4)", "keyPlayers(5)", "keyPlayers(5, goal='fragment')",
                 "keyPlayers(5, goal='closeness')"):
        t = time.perf_counter()
        r = ev(s, expr)
        times[expr] = time.perf_counter() - t
        assert r
    print(times)
    assert max(times.values()) < 20
