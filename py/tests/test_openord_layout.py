"""openOrdLayout: OpenOrd's layout, compiled (py/guess/kernel/openord_kernel.c), with a DrL fallback."""
import numpy as np
import pytest

from guess import ergmkernel as K
from guess import openord
from tests.test_linked_output import _s

needs_kernel = pytest.mark.skipif(openord.backend() is None, reason="no C compiler for the kernel")


def _graph(s, edges, n):
    code = (f"remove(g.nodes)\nfor i in range({n}):\n    addNode('n%d' % i)\n"
            f"for a, b in {edges!r}:\n    addEdge(g.nodes[a], g.nodes[b])")
    assert s.run(code), s.rec.of("error")


def _clique(nodes):
    return [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:]]


def _pos(s):
    return np.array([[n.x, n.y] for n in s.ns["g"].nodes])


@needs_kernel
def test_native_kernel_is_used_and_a_seed_repeats():
    assert isinstance(openord.backend(), K._Native)        # ctypes, no .wasm involved
    s = _s()
    assert s.run('makeSample("lesmis")')
    assert s.run("openOrdLayout(seed=3)"), s.rec.of("error")
    first = _pos(s)
    assert s.run("randomLayout()\nopenOrdLayout(seed=3)")
    assert np.array_equal(_pos(s), first)
    assert s.run("openOrdLayout(seed=4)")
    assert not np.array_equal(_pos(s), first)


@needs_kernel
@pytest.mark.parametrize("multilevel", [False, True])
def test_two_dense_clusters_end_up_apart(multilevel):
    s = _s()
    edges = _clique(list(range(15))) + _clique(list(range(15, 30))) + [(0, 15)]
    _graph(s, edges, 30)
    assert s.run(f"openOrdLayout(multilevel={multilevel})"), s.rec.of("error")
    P = _pos(s)
    a, b = P[:15], P[15:]
    spread = max(np.linalg.norm(a - a.mean(0), axis=1).mean(), np.linalg.norm(b - b.mean(0), axis=1).mean())
    assert np.linalg.norm(a.mean(0) - b.mean(0)) > 3 * spread


@needs_kernel
def test_components_do_not_overlap():
    s = _s()
    edges = _clique([0, 1, 2, 3, 4]) + [(5, 6), (6, 7), (7, 8)] + _clique([9, 10, 11])
    _graph(s, edges, 14)                         # 12 and 13 have no edges
    assert s.run("openOrdLayout()"), s.rec.of("error")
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
def test_kernel_runs_a_schedule_and_cuts_edges():
    k = openord.backend()
    rng = np.random.default_rng(1)
    n = 200
    a, b = rng.integers(0, n, 800), rng.integers(0, n, 800)
    keep = a != b
    key = np.unique(np.minimum(a, b)[keep] * n + np.maximum(a, b)[keep])
    pairs = np.stack([key // n, key % n], 1)
    w = rng.random(len(pairs)) + 0.1
    xy, kept = openord.layout(k, n, pairs, w, openord.PARMS["coarsen"], 1.0, 0)
    assert np.isfinite(xy).all() and np.ptp(xy, 0).min() > 0
    assert 0 < len(kept) < len(pairs)               # full cutting drops some edges, not all
    xy0, kept0 = openord.layout(k, n, pairs, w, openord.PARMS["coarsen"], 0.0, 0)
    assert len(kept0) == len(pairs)                  # edgeCut=0 cuts nothing
    short = openord.layout(k, n, pairs, w, openord.PARMS["coarsen"], 0.8, 0)[0]
    assert np.array_equal(short, openord.layout(k, n, pairs, w, openord.PARMS["coarsen"], 0.8, 0)[0])


def test_coarsen_and_refine():
    full = np.array([[0, 1], [1, 2], [2, 3], [3, 4], [0, 4]])
    w = np.ones(5)
    cl = np.array([0, 0, 1, 1, 2])
    cp, cw, lp, lw = openord.coarsen(cl, full, w)
    assert cp.tolist() == [[0, 1], [0, 2], [1, 2]] and cw.tolist() == [1, 1, 1]
    assert lp.tolist() == cp.tolist()                # 5+ links per cluster: all kept
    xy = openord.refine(np.array([[10.0, 0], [-20, 5], [0, 0]], np.float32), cl)
    assert np.allclose(xy[[0, 1]], [10 * 450 / 20, 0]) and np.allclose(xy[4], 0)


def test_falls_back_to_drl_without_the_kernel(monkeypatch):
    pytest.importorskip("igraph")
    monkeypatch.setattr(openord, "backend", lambda: None)
    s = _s()
    assert s.run('makeSample("karate")\nrandomLayout()')
    before = _pos(s)
    assert s.run("openOrdLayout()"), s.rec.of("error")
    assert not np.array_equal(_pos(s), before)
    assert "DrL" in str(s.rec.of("text"))


def test_bad_arguments():
    s = _s()
    assert not s.run("openOrdLayout(edgeCut=2)")
    assert not s.run("openOrdLayout(iterations={'boil': 3})")


@needs_kernel
def test_pinned_nodes_stay_and_settings_and_threads():
    s = _s()
    assert s.run('makeSample("karate")')
    g = s.ns["g"]
    a, b = g.nodes[0], g.nodes[33]
    a.x, a.y, a.fixed = 0, 0, True
    b.x, b.y, b.fixed = 1000, 1000, True
    assert s.run("openOrdLayout()"), s.rec.of("error")
    assert (a.x, a.y, b.x, b.y) == (0, 0, 1000, 1000)
    P = _pos(s)
    assert P.min() > -300 and P.max() < 1300                # the others gather around the pins
    # drlLayout can't pin (DrL never could): OpenOrd does it instead, with a note
    assert s.run("drlLayout()") and (b.x, b.y) == (1000, 1000)
    assert "pinned" in " ".join(m["text"] for m in s.rec.of("text"))
    a.fixed = b.fixed = False
    # threads > 1: batches, the same layout for any number of threads
    assert s.run("openOrdLayout(threads=2)")
    two = _pos(s)
    assert s.run("openOrdLayout(threads=4)")
    assert np.array_equal(two, _pos(s))
    # each stage's settings change the layout; bad ones are refused
    assert s.run('openOrdLayout(attraction={"liquid": 30}, temperature={"crunch": 500}, damping={"simmer": .5})')
    assert not np.array_equal(two, _pos(s))
    assert not s.run('openOrdLayout(damping={"liquid": 2})') and "from 0 to 1" in str(s.rec.of("error")[-1])
    assert not s.run('openOrdLayout(attraction=3)') and "dict of stages" in str(s.rec.of("error")[-1])
