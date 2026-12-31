"""forceAtlasGLayout: multilevel ForceAtlas2 in the compiled kernel (py/guess/kernel/fa2g_kernel.c),
with a forceAtlas2Layout fallback."""
import time

import numpy as np
import pytest

from guess import ergmkernel as K
from guess import forceatlasg as F
from tests.test_linked_output import _s

needs_kernel = pytest.mark.skipif(F.backend() is None, reason="no C compiler for the kernel")


def _graph(s, edges, n):
    code = (f"remove(g.nodes)\nfor i in range({n}):\n    addNode('n%d' % i)\n"
            f"for a, b in {edges!r}:\n    addEdge(g.nodes[a], g.nodes[b])")
    assert s.run(code), s.rec.of("error")


def _clique(nodes):
    return [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:]]


def _pos(s):
    return np.array([[n.x, n.y] for n in s.ns["g"].nodes])


@needs_kernel
def test_native_kernel_and_a_seed_repeats():
    assert isinstance(F.backend(), K._Native)
    s = _s()
    assert s.run('makeSample("lesmis")')
    assert s.run("forceAtlasGLayout(seed=3)"), s.rec.of("error")
    first = _pos(s)
    assert np.isfinite(first).all()
    assert s.run("randomLayout()\nforceAtlasGLayout(seed=3)")
    assert np.array_equal(_pos(s), first)
    assert s.run("forceAtlasGLayout(seed=4)")
    assert not np.array_equal(_pos(s), first)


@needs_kernel
def test_threads_give_the_same_layout(monkeypatch):
    rng = np.random.default_rng(0)
    n = 5000                                   # past the kernel's 4096-node threading threshold
    a, b = rng.integers(0, n, 15000), rng.integers(0, n, 15000)
    keep = a != b
    key = np.unique(np.minimum(a, b)[keep] * n + np.maximum(a, b)[keep])
    pairs = np.stack([key // n, key % n], 1)
    w, mass, xy = np.ones(len(pairs)), 1.0 + np.bincount(pairs.reshape(-1), minlength=n), rng.random((n, 2)) * 100
    opt = {"scaling": 2.0, "gravity": 1.0, "strong": 0.0, "linlog": 1.0, "jitter": 1.0, "iterations": 20, "dissuade": 0.0}
    out = []
    for t in (1, 4):
        monkeypatch.setattr(F, "THREADS", t)
        out.append(F.force(F.backend(), n, pairs, w, mass, xy, F._params(opt), 0))
    assert np.array_equal(*out)


@needs_kernel
@pytest.mark.parametrize("multilevel", [False, True])
def test_two_dense_clusters_end_up_apart(multilevel):
    s = _s()
    edges = _clique(list(range(15))) + _clique(list(range(15, 30))) + [(0, 15)]
    _graph(s, edges, 30)
    assert s.run(f"forceAtlasGLayout(multilevel={multilevel})"), s.rec.of("error")
    P = _pos(s)
    a, b = P[:15], P[15:]
    spread = max(np.linalg.norm(a - a.mean(0), axis=1).mean(), np.linalg.norm(b - b.mean(0), axis=1).mean())
    assert np.linalg.norm(a.mean(0) - b.mean(0)) > 2 * spread


@needs_kernel
def test_components_do_not_overlap():
    s = _s()
    edges = _clique([0, 1, 2, 3, 4]) + [(5, 6), (6, 7), (7, 8)] + _clique([9, 10, 11])
    _graph(s, edges, 14)                         # 12 and 13 have no edges
    assert s.run("forceAtlasGLayout()"), s.rec.of("error")
    g = s.ns["g"]
    boxes = []
    for comp in ([0, 1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11], [12], [13]):
        nodes = [g.nodes[i] for i in comp]
        boxes.append((min(n.x for n in nodes), min(n.y for n in nodes),
                      max(n.x + n.width for n in nodes), max(n.y + n.height for n in nodes)))
    for i, p in enumerate(boxes):
        for q in boxes[i + 1:]:
            assert p[2] <= q[0] or q[2] <= p[0] or p[3] <= q[1] or q[3] <= p[1], (p, q)


@needs_kernel
def test_pinned_nodes_stay():
    s = _s()
    assert s.run('makeSample("karate")')
    g = s.ns["g"]
    a, b = g.nodes[0], g.nodes[33]
    a.x, a.y, a.fixed = 0, 0, True
    b.x, b.y, b.fixed = 1000, 1000, True
    assert s.run("forceAtlasGLayout(stress=1)"), s.rec.of("error")
    assert (a.x, a.y, b.x, b.y) == (0, 0, 1000, 1000)
    assert np.isfinite(_pos(s)).all()


@needs_kernel
def test_coarsening_merges_a_star_and_sums():
    # a star of 6 leaves: the hub and one leaf pick each other, the other leaves join them
    pairs = np.array([[0, i] for i in range(1, 7)] + [[7, 8]])
    w = np.ones(len(pairs))
    mass = 1.0 + np.bincount(pairs.reshape(-1), minlength=9)
    g = F.match(9, pairs, w, mass, np.random.default_rng(0))
    assert len(set(g[:7])) == 1 and g[7] == g[8] and g[0] != g[7]
    cp, cw, cm = F.coarsen(g, pairs, w, mass)
    assert len(cp) == 0 and cm.sum() == mass.sum()


@needs_kernel
def test_a_mid_size_graph_is_quick():
    s = _s()
    rng = np.random.default_rng(1)
    n = 3000
    edges = sorted({(int(a), int(b)) for a, b in rng.integers(0, n, (6000, 2)) if a != b})
    _graph(s, edges, n)
    t = time.perf_counter()
    assert s.run("forceAtlasGLayout()"), s.rec.of("error")
    assert time.perf_counter() - t < 20
    P = _pos(s)
    assert np.isfinite(P).all() and np.ptp(P, 0).min() > 100


@needs_kernel
def test_dissuade_hubs_moves_the_hub_out():
    # a hub tied to two cliques: with dissuadeHubs it feels less pull, so sits further from the middle
    s = _s()
    edges = _clique(list(range(1, 9))) + _clique(list(range(9, 17))) + [(0, i) for i in range(1, 17)]
    _graph(s, edges, 17)
    out = []
    for d in ("false", "true"):
        assert s.run(f"forceAtlasGLayout(dissuadeHubs={d}, preventOverlap=false)"), s.rec.of("error")
        P = _pos(s)
        out.append(np.linalg.norm(P[0] - P.mean(0)) / np.linalg.norm(P - P.mean(0), axis=1).mean())
    assert out[1] > out[0]


@needs_kernel
def test_edge_weight_influence():
    # a path whose middle edge is heavy: weights pull its ends together, influence 0 ignores them
    s = _s()
    _graph(s, [(0, 1), (1, 2), (2, 3)], 4)
    assert s.run("g.edges[1].weight = 50")
    d = []
    for infl in (0, 1, 2):
        assert s.run(f"forceAtlasGLayout(edgeWeightInfluence={infl}, preventOverlap=false)"), s.rec.of("error")
        P = _pos(s)
        d.append(np.linalg.norm(P[1] - P[2]) / np.linalg.norm(P[0] - P[1]))
    assert d[0] > 1.5 * max(d[1], d[2])


@needs_kernel
def test_gravity_sources_gather_their_nodes():
    s = _s()
    assert s.run('makeSample("karate")')
    assert s.run("forceAtlasGLayout(gravitySources=[g.nodes[0], g.nodes[33]], gravity=5)"), s.rec.of("error")
    P = _pos(s)
    assert np.isfinite(P).all()
    assert not s.run("forceAtlasGLayout(gravitySources=[])")


@needs_kernel
def test_continuous_runs_between_cells_and_stops():
    s = _s()
    assert s.run('makeSample("karate")')
    assert s.run("forceAtlasGLayout(continuous=true)"), s.rec.of("error")
    tid = s._layouts.looping["timer"]._id
    before = _pos(s)
    for _ in range(3):
        assert s.dispatch(tid, "fire")
    assert not np.array_equal(_pos(s), before)
    assert s.run("g.nodes[0].fixed = true\ng.nodes[0].x = 3000")
    s.dispatch(tid, "fire")
    assert s.ns["g"].nodes[0].x == 3000                  # pinned: the loop starts again around it
    assert s.run("stopLayout()") and s._layouts.looping is None
    assert not s.run("forceAtlasGLayout(gravitySources=[], continuous=true)")   # fails up front
    assert s._layouts.looping is None


def test_falls_back_to_forceatlas2_without_the_kernel(monkeypatch):
    monkeypatch.setattr(F, "backend", lambda: None)
    s = _s()
    assert s.run('makeSample("karate")\nrandomLayout()')
    before = _pos(s)
    assert s.run("forceAtlasGLayout(iterations=50)"), s.rec.of("error")
    assert not np.array_equal(_pos(s), before)
    assert "forceAtlas2Layout" in str(s.rec.of("text"))


@pytest.mark.parametrize("bad", ["gravity=-1", "scaling=0", "stress='lots'", "iterations=0", "seed='x'",
                                 "edgeWeightInfluence=-1", "gravitySources=[]"])
def test_bad_arguments(bad):
    s = _s()
    assert s.run('makeSample("karate")')
    assert not s.run(f"forceAtlasGLayout({bad})")
    assert "forceAtlasGLayout" in str(s.rec.of("error")[-1])
