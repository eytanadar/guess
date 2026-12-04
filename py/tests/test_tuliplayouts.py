import numpy as np
import pytest

from tests.test_netops import graph, node
from tests.test_small_batch import _s


def xy(s, nm):
    return np.array([node(s, nm, "x"), node(s, nm, "y")])


def centre(s, nm):
    return xy(s, nm) + [node(s, nm, "width") / 2, node(s, nm, "height") / 2]


def test_pivot_mds_on_a_disconnected_graph():
    s = _s()
    graph(s, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a"), ("p", "q"), ("x", "y"), ("y", "z")])
    assert s.run("addNode('lone')\npivotMDSLayout(pivots=3)"), s.rec.of("error")
    P = {nm: xy(s, nm) for nm in "abcdpqxyz"}
    assert all(np.isfinite(v).all() for v in P.values())
    assert np.linalg.norm(P["a"] - P["c"]) > np.linalg.norm(P["a"] - P["b"]) > 1   # a square
    assert not s.run("pivotMDSLayout(1)")


def test_tutte_puts_the_hub_of_a_wheel_in_the_middle():
    s = _s()
    rim = "abcdef"
    graph(s, [(rim[i], rim[(i + 1) % 6]) for i in range(6)] + [("h", r) for r in rim] + [("t1", "t2")])
    assert s.run("tutteLayout()"), s.rec.of("error")
    mid = np.mean([centre(s, r) for r in rim], 0)
    assert centre(s, "h") == pytest.approx(mid, abs=1e-6)
    rad = [np.linalg.norm(centre(s, r) - mid) for r in rim]
    assert max(rad) == pytest.approx(min(rad))
    assert s.run("tutteLayout(outer=[a, b, h])"), s.rec.of("error")
    assert not s.run("tutteLayout(outer=[a, b])")


def test_align_and_distribute():
    s = _s()
    graph(s, [("a", "b"), ("b", "c"), ("c", "d")])
    assert s.run("a.x, a.y = 0, 0\nb.x, b.y = 30, 100\nc.x, c.y = 7, 40\nd.x, d.y = 50, 90"), s.rec.of("error")
    assert s.run("alignNodes('left', [a, b, c])"), s.rec.of("error")
    assert [node(s, n, "x") for n in "abc"] == [0, 0, 0] and node(s, "d", "x") == 50
    assert s.run("undo()")
    assert node(s, "b", "x") == 30
    assert s.run("sel = [b, d]\nalignNodes('bottom')"), s.rec.of("error")   # the selection
    assert node(s, "b", "y") == node(s, "d", "y") == 100
    assert s.run("distributeNodes('y', [a, b, c, d])"), s.rec.of("error")
    ys = sorted(centre(s, n)[1] for n in "abcd")
    assert np.diff(ys) == pytest.approx([ys[1] - ys[0]] * 3)
    assert not s.run("alignNodes('diagonal')")
    assert not s.run("distributeNodes('z')")


def test_polyomino_packs_components_without_overlaps():
    s = _s()
    edges = []
    for k in range(12):                       # 12 small paths of varying length, far apart
        names = [f"n{k}_{i}" for i in range(1 + k % 4)]
        edges += list(zip(names, names[1:])) or [(names[0], names[0])]
    graph(s, edges)
    code = []
    for k in range(12):
        for i in range(1 + k % 4):
            code.append(f"[n for n in g.nodes if n.name == 'n{k}_{i}'][0].x = {k * 1000 + i * 40}")
            code.append(f"[n for n in g.nodes if n.name == 'n{k}_{i}'][0].y = {(k % 3) * 900}")
    assert s.run("\n".join(code)), s.rec.of("error")

    def boxes():
        return {nm: (xy(s, nm), xy(s, nm) + [node(s, nm, "width"), node(s, nm, "height")])
                for nm in {x for e in edges for x in e}}
    before = boxes()
    assert s.run("polyominoLayout(spacing=5)"), s.rec.of("error")
    after = boxes()
    for nm in before:     # each component only moved
        k, i = nm[1:].split("_")
        ref = f"n{k}_0"
        assert after[nm][0] - after[ref][0] == pytest.approx(before[nm][0] - before[ref][0])
    names = sorted(after)
    for p in names:
        for q in names:
            if p.split("_")[0] != q.split("_")[0]:
                (a0, a1), (b0, b1) = after[p], after[q]
                assert (a1 <= b0).any() or (b1 <= a0).any(), (p, q)
    def area(B):
        lo = np.min([b[0] for b in B.values()], 0)
        hi = np.max([b[1] for b in B.values()], 0)
        return np.prod(hi - lo)
    assert area(after) < area(before) / 10
    assert not s.run("polyominoLayout(spacing=-1)")
