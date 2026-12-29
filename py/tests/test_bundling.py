"""MINGLE and FDEB edge bundling."""
from pathlib import Path

import numpy as np
import pytest

from guess import Session, bundling
from tests.test_gython import Recorder, ev


def flow(n=200, seed=1):
    """Two clusters with many long edges between them: what bundling is for."""
    rng = np.random.default_rng(seed)
    L = np.c_[rng.normal(100, 40, 40), rng.normal(300, 120, 40)]
    R = np.c_[rng.normal(900, 40, 40), rng.normal(300, 120, 40)]
    return np.array([[*L[a], *R[b]] for a, b in zip(rng.integers(0, 40, n), rng.integers(0, 40, n))])


def ink(paths):
    """Total drawn length, counting shared segments once."""
    segs = set()
    for p in paths:
        for a, b in zip(p, p[1:]):
            segs.add((tuple(np.round(a, 3)), tuple(np.round(b, 3))))
    return sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)


def test_mingle_saves_ink_and_keeps_ends():
    E = flow()
    paths = bundling.mingle(E)
    assert len(paths) == len(E)
    for e, p in zip(E, paths):
        assert p[0] == pytest.approx(tuple(e[:2])) and p[-1] == pytest.approx(tuple(e[2:]))
    straight = np.hypot(E[:, 2] - E[:, 0], E[:, 3] - E[:, 1]).sum()
    assert ink(paths) < 0.6 * straight
    assert max(len(p) for p in paths) >= 6                    # several levels of bundles


def test_fdeb_pulls_compatible_edges_together():
    E = flow()
    paths = bundling.fdeb(E)
    mids = np.array([p[len(p) // 2] for p in paths])
    straight = (E[:, 1] + E[:, 3]) / 2
    assert mids[:, 1].std() < 0.3 * straight.std()
    for e, p in zip(E, paths):
        assert p[0] == pytest.approx(tuple(e[:2])) and p[-1] == pytest.approx(tuple(e[2:]))
    # perpendicular edges are not compatible: they stay straight
    X = np.array([[0, 0, 100, 0], [50, -50, 50, 50]], float)
    for e, p in zip(X, bundling.fdeb(X)):
        assert np.allclose(np.array(p)[:, 1 if e[1] == e[3] else 0], e[1] if e[1] == e[3] else e[0])


def test_bundle_edges_command_sets_and_clears_bends():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    E = flow(120)
    code = ["newGraph('flow')"]
    for i in range(40):
        code.append(f"addNode('l{i}', x={E[i % len(E), 0]}, y={E[i % len(E), 1]})")
        code.append(f"addNode('r{i}', x={E[i % len(E), 2]}, y={E[i % len(E), 3]})")
    rng = np.random.default_rng(3)
    for a, b in zip(rng.integers(0, 40, 150), rng.integers(0, 40, 150)):
        code.append(f"addEdge(l{a}, r{b})")
    assert s.run("\n".join(code)), rec.of("error")
    for cmd in ("bundleEdges()", "bundleEdges(method='fdeb')", "bundleEdges(method='fdeb', strength=0.5)"):
        assert s.run(cmd), rec.of("error")
        assert len(s.graph.bends) > 100, cmd
    assert s.run("removeBundles()") and not s.graph.bends
    assert not s.run("bundleEdges(method='nope')")
    # bundling by groups still works as before
    assert s.run("addNodeField('side', VARCHAR, 'l')\nfor n in g.nodes: n.side = n.name[0]\nbundleEdges(side)")
    assert len(s.graph.bends) > 100
    assert ev(s, "len(g.edges)") > 0



KARATE = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "karate.gdf"


def test_moved_nodes_carry_their_bends_and_bundles_follow_a_drag():
    rec = Recorder()
    s = Session(rec)
    assert s.run(f'makeFromGDF("{KARATE}")\ncircleLayout()\nbundleEdges()'), rec.of("error")
    g = s.graph
    e = next(e for e in g._edges_list() if len(g.bends.get(e) or ()) > 2)
    a = e._n1
    # a move carries the bends: those nearest the moved node move most, the far ones hardly at all
    pts = list(g.bends[e])
    s.view.routing = None                      # no re-bundle, to see the carry alone
    a.x = a.x + 100.0
    shift = [m[0] - p[0] for m, p in zip(g.bends[e], pts)]
    assert 100 > shift[0] > shift[-1] > 0 and all(m[1] == p[1] for m, p in zip(g.bends[e], pts))
    # after bundleEdges(), a drag bundles again: the same as bundleEdges() from the new positions
    assert s.run("bundleEdges()")
    assert s.run(f"v = [n for n in g.nodes if n.name == {a._name!r}][0]\nv.x = v.x - 60"), rec.of("error")
    assert s.view.routing["method"] == "bundle"
    after = {x: list(p) for x, p in g.bends.items()}
    assert s.run("bundleEdges()")
    assert {x: list(p) for x, p in g.bends.items()} == after


def test_edge_path_bundling_matches_ggraph():
    xy = [(0, 0), (1, 0.2), (2, 0.1), (3, 0), (1.5, 1)]
    pairs = [(0, 1), (1, 2), (2, 3), (0, 3), (0, 2), (1, 4), (3, 4), (0, 4)]
    # R: ggraph:::path_bundle(g, data.frame(x, y), from, to, directed=NULL) on the same graph
    # (make_graph(c(1,2, 2,3, 3,4, 1,4, 1,3, 2,5, 5,4, 1,5), directed=FALSE)), node numbers less 1
    want = [None, None, None, [0, 1, 2, 3], [0, 1, 2], None, [3, 2, 1, 4], [0, 1, 4]]
    assert bundling.edge_paths(xy, pairs) == want
    rec = Recorder()
    s = Session(rec)
    code = ["newGraph('p')"] + [f"addNode('v{i}', x={x * 100}, y={y * 100})" for i, (x, y) in enumerate(xy)]
    code += [f"addEdge(v{a}, v{b})" for a, b in pairs]
    assert s.run("\n".join(code) + "\nbundleEdges(method='path')"), rec.of("error")
    assert len(s.graph.bends) == 4
