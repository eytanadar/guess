"""Spatial networks (proximity graphs, interaction models), Brainerd-Robinson similarity,
missingData and download: the commands the Archaeology cookbook added."""
import numpy as np

from guess.builders import similarity_matrix
from guess.spatial import _delaunay, _mst, _skeleton, _tomogravity
from tests.test_small_batch import _s, ev


def _points(n, seed=0):
    return np.random.default_rng(seed).random((n, 2)) * 100


def test_proximity_graphs_match_their_definitions_and_nest():
    P = _points(60)
    D = np.sqrt(((P[:, None] - P[None]) ** 2).sum(-1))
    n = len(P)
    others = [[k for k in range(n) if k not in (i, j)] for i in range(n) for j in range(n)]
    gab = {(i, j) for i in range(n) for j in range(i + 1, n)
           if not any(D[i, k] ** 2 + D[j, k] ** 2 < D[i, j] ** 2 for k in others[i * n + j])}
    rng = {(i, j) for i in range(n) for j in range(i + 1, n)
           if not any(max(D[i, k], D[j, k]) < D[i, j] for k in others[i * n + j])}
    assert _skeleton(P, D, 1.0) == gab and _skeleton(P, D, 2.0) == rng
    dl = _delaunay(P)
    assert _mst(D) <= rng <= _skeleton(P, D, 1.5) <= gab <= dl
    assert len(_mst(D)) == n - 1


def test_delaunay_has_the_edges_of_a_triangulation():
    def hull(P):
        pts = sorted(map(tuple, P.tolist()))

        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, up = [], []
        for seq, out in ((pts, lo), (reversed(pts), up)):
            for p in seq:
                while len(out) >= 2 and cross(out[-2], out[-1], p) <= 0:
                    out.pop()
                out.append(p)
        return len(lo) + len(up) - 2
    for seed in range(5):
        P = _points(200, seed)
        assert len(_delaunay(P)) == 3 * len(P) - 3 - hull(P)       # 3n - 3 - (points on the hull)


def test_proximity_graph_command_uses_latitude_and_longitude():
    s = _s()
    s.run("g.remove(g.nodes)\naddNodeField('lat', DOUBLE, None)\naddNodeField('lon', DOUBLE, None)")
    s.run("for i in range(3):\n    v = addNode('p%d' % i)\n    v.lat = 0\n    v.lon = i")
    assert ev(s, 'proximityGraph("gabriel")') == 2                  # three in a row: the ends aren't linked past the middle
    assert all(110 < e.length < 112.5 for e in s.graph.edges)     # one degree of longitude at the equator, km
    assert ev(s, 'proximityGraph("distance", distance=250)') == 3
    assert ev(s, 'proximityGraph("knn", k=1)') == 2


def test_brainerd_robinson_is_one_for_the_same_mix_and_zero_for_nothing_shared():
    X = np.array([[10, 0, 10], [1, 0, 1], [0, 5, 0], [5, 5, 0]], float)
    S = similarity_matrix(X, "brainerd-robinson")
    assert np.allclose(S[0, 1], 1) and np.allclose(S[0, 2], 0)
    assert np.allclose(S[0, 3], 0.5)                                # (2 - (0.5 + 0.5 + 0.5... )) / 2
    assert np.allclose(S, S.T)


def test_retail_model_finds_centres_and_gravity_is_symmetric():
    s = _s()
    s.run("g.remove(g.nodes)\naddNodeField('lat', DOUBLE, None)\naddNodeField('lon', DOUBLE, None)")
    # two clusters of places, 0.3 degrees apart
    s.run("import random as _r\n_r.seed(1)\nfor i in range(30):\n"
          "    v = addNode('p%d' % i)\n    v.lat = _r.random()\n    v.lon = _r.random()")      # places over about 110 km
    m = ev(s, 'interactionModel("retail", alpha=1.15, beta=0.05)')
    terminals = [v for v in s.graph.nodes if v.terminal]
    assert 1 <= len(terminals) < 15                                 # a few centers emerge
    W = sorted(v.W for v in s.graph.nodes)
    assert W[-1] > 3 * W[len(W) // 2]                               # and take most of the flow
    assert len(s.graph.edges) == 30 and all(e.directed for e in s.graph.edges)
    m = ev(s, 'interactionModel("gravity", beta=0.05, edges=0.1)')
    assert np.allclose(m.values, m.values.T)
    assert len(s.graph.edges) == round(0.1 * 30 * 29)
    m = ev(s, 'interactionModel("radiation")')
    assert (m.values >= 0).all() and np.allclose(np.diag(m.values), 0)


def test_missing_data_leaves_the_graph_and_falls_with_more_missing():
    s = _s()
    n0, e0 = len(s.graph.nodes), len(s.graph.edges)
    rows = ev(s, "missingData(betweenness, shares=[0.1, 0.5], trials=10, show=false)").value
    assert (len(s.graph.nodes), len(s.graph.edges)) == (n0, e0)
    assert rows[0]["rho"] > rows[1]["rho"] and rows[0]["rho"] > 0.5
    rows = ev(s, 'missingData("degree", kind="edges", shares=[0.2], trials=5, show=false)').value
    assert 0 < rows[0]["rho"] <= 1


def test_download_saves_the_file_and_returns_its_name(tmp_path, monkeypatch):
    from guess import connectors
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(connectors, "http", lambda url, **k: "Source,Target\na,b\nb,c\n")
    s = _s()
    assert s.run('makeFromCSV(download("https://example.org/data/roads.csv?raw=1"))'), s.rec.of("error")
    assert (tmp_path / "roads.csv").exists() and len(s.graph.edges) == 2


def test_genealogy_p_graph_finds_the_cousin_marriage():
    s = _s()
    # A&B have C and D; C marries X, D marries Y; their children E and F (first cousins) marry
    rows = [dict(person="C", father="A", mother="B"), dict(person="D", father="A", mother="B"),
            dict(person="E", father="C", mother="X"), dict(person="F", father="Y", mother="D"),
            dict(person="E", spouse="F"), dict(person="Z", father="Q", mother="R")]
    s.ns["rows"] = rows
    ev(s, 'makeFromGenealogy(rows, spouse="spouse")')
    lab = {n.label: n for n in s.graph.nodes}
    assert set(lab) == {"A & B", "C & X", "D & Y", "E & F", "Q & R", "Z"}
    assert len(s.graph.edges) == 5   # C, D, E, F and Z each link their parents to their own couple
    assert {k for k, n in lab.items() if n.core} == {"A & B", "C & X", "D & Y", "E & F"}


def test_tomogravity_constructed():
    # R's networkTomography isn't installable; these are cases where the answer is known.
    # 3 places, links giving each place's total sent and received (the rows of R below), as in the
    # book's bell.labs B.full: a gravity matrix comes back exactly
    n = 3
    R = np.vstack([np.kron(np.eye(n), np.ones(n)), np.kron(np.ones(n), np.eye(n))])
    xg = np.outer([1, 2, 3], [3, 2, 1]).ravel() * 1.0
    assert np.allclose(_tomogravity(R @ xg, R, 0.01), xg)
    # a non-gravity matrix with enough interior links to pin it down: recovered as lam -> 0
    x = np.array([5, 1, 0, 2, 8, 1, 0, 3, 9.0])
    A = np.vstack([R, np.eye(9)[[1, 2, 3, 5]]])
    assert np.allclose(_tomogravity(A @ x, A, 1e-5), x, atol=1e-3)
    est = _tomogravity(A @ x, A, 0.01)
    assert (est >= 0).all() and np.abs(est - x).max() < 0.1          # nonnegative, close to the truth
    # here the plain least-squares step goes negative (-0.88 for 3 -> 2); held at 0, the links still fit
    x = np.array([6, 0, 2, 4, 8, 9, 1, 0, 7.0])
    A = np.vstack([R, np.eye(9)[[4, 2]]])
    est = _tomogravity(A @ x, A, 1e-4)
    assert est[7] == 0 and (est >= 0).all() and np.allclose(A @ est, A @ x, atol=1e-3)
    # the command: one time or several; a routing matrix without the totals is refused
    s = _s()
    one = ev(s, f"tomogravity({(R @ xg).tolist()}, {R.tolist()})")
    many = ev(s, f"tomogravity([{(R @ xg).tolist()}, {(2 * R @ xg).tolist()}], {R.tolist()})")
    assert np.allclose(one, xg) and np.allclose(many[1], 2 * xg)
    assert not s.run(f"tomogravity([1, 2], {np.eye(9)[[1, 2]].tolist()})")


def test_tomogravity_routing_without_self_pairs():
    # leave/arrive links that don't count i to i: those pairs (all-zero columns) are left out, estimated 0
    n = 3
    R = np.vstack([np.kron(np.eye(n), np.ones(n)), np.kron(np.ones(n), np.eye(n))])
    self_pairs = [i * n + i for i in range(n)]
    R[:, self_pairs] = 0
    x = np.array([0, 4, 2, 3, 0, 5, 1, 6, 0.0])
    est = _tomogravity(R @ x, R, 0.01)
    assert (est[self_pairs] == 0).all() and np.allclose(R @ est, R @ x, atol=0.05)
