"""The faster paths of several layouts give what the brute-force ones did."""
import numpy as np
import pytest

from guess import bigangle, motiflayout
from guess.forceatlasg import repulsion
from guess.layouts import _rep_dense
from guess.netops import _koren


def test_koren_finds_the_exact_eigenvectors():
    rng = np.random.default_rng(1)
    n = 300
    E = {(min(i, j), max(i, j)) for i in range(1, n) for j in (int(rng.integers(0, i)), max(0, i - 1))}
    E = np.array(sorted(E))
    a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]
    M = np.zeros((n, n))
    M[a, b] = 1
    inv = 1 / np.sqrt(M.sum(1))
    _vals, V = np.linalg.eigh(np.eye(n) - inv[:, None] * M * inv[None, :])
    Q, _ = np.linalg.qr(V[:, 1:3] * inv[:, None])
    K = _koren(np.arange(n), a, b, n)
    for i in range(2):
        assert np.linalg.norm(Q.T @ (K[:, i] / np.linalg.norm(K[:, i]))) > 0.999


def test_crossing_sweep_finds_every_crossing():
    rng = np.random.default_rng(2)
    P = rng.uniform(0, 1000, (300, 2))
    E = rng.integers(0, 300, (300, 2))
    a, b = E[E[:, 0] != E[:, 1], 0], E[E[:, 0] != E[:, 1], 1]
    I, J, scale = bigangle._crossings(P, a, b)
    I2, J2 = np.triu_indices(len(a), 1)
    keep = (a[I2] != a[J2]) & (a[I2] != b[J2]) & (b[I2] != a[J2]) & (b[I2] != b[J2])
    I2, J2 = I2[keep], J2[keep]

    def o(u, v, w):
        return np.sign((v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0]))
    p, q, r, s = P[a[I2]], P[b[I2]], P[a[J2]], P[b[J2]]
    hit = (o(p, q, r) * o(p, q, s) < 0) & (o(r, s, p) * o(r, s, q) < 0)
    assert scale == 1.0
    assert {tuple(sorted(x)) for x in zip(I.tolist(), J.tolist())} == {tuple(sorted(x)) for x in zip(I2[hit].tolist(), J2[hit].tolist())}
    _I, _J, scale = bigangle._crossings(P, a, b, limit=100)      # past the limit: a sample, scaled up
    assert scale > 1


def test_overlap_sweep_finds_every_overlap():
    rng = np.random.default_rng(3)
    X = rng.uniform(0, 400, (500, 2))
    r = rng.uniform(2, 12, 500)
    r[:2] = 150
    I, J = motiflayout._overlapping(X, r, 4.0)
    d = np.hypot(*(X[:, None, :] - X[None, :, :]).transpose(2, 0, 1))
    I2, J2 = np.nonzero(np.triu(d < r[:, None] + r[None, :] + 4.0, 1))
    assert I.tolist() == I2.tolist() and J.tolist() == J2.tolist()


@pytest.mark.parametrize("power,cut", [(2, None), (3, None), (2, 100.0), (4, 60.0)])
def test_kernel_repulsion_matches_the_exact_sum(power, cut):
    rng = np.random.default_rng(4)
    P = rng.uniform(0, 400, (800, 2))
    got = repulsion(P, power, cut)
    if got is None:
        pytest.skip("no C kernel here")
    want = _rep_dense(P, P, power, None if cut is None else cut * cut)
    err = np.linalg.norm(got - want, axis=1) / np.linalg.norm(want, axis=1)
    if cut is None:
        assert np.median(err) < 0.02                              # Barnes-Hut
    else:
        assert err.max() < 1e-9                                   # with a cutoff: exact


def test_lombardi_fits_the_view_like_other_layouts():
    from guess.session import Session
    msgs = []
    s = Session(msgs.append)
    assert s.run("makeSample('karate')")
    msgs.clear()
    assert s.run("lombardiLayout(iterations=20)")
    assert any(m.get("type") == "center" for m in msgs)


def test_kernel_transport_matches_networkx():
    from guess import netstats
    if netstats._ot_backend() is None:
        pytest.skip("no C kernel here")
    rng = np.random.default_rng(6)
    probs, mats = [], {}
    for k in range(40):
        a, b = int(rng.integers(1, 9)), int(rng.integers(1, 9))
        tot = int(a * b * rng.integers(1, 4))
        sa = rng.multinomial(tot, np.ones(a) / a)
        sb = rng.multinomial(tot, np.ones(b) / b)
        xs, ys = [f"s{k}_{i}" for i in range(a)], [f"t{k}_{j}" for j in range(b)]
        mats[(xs[0], ys[0])] = rng.integers(0, 50, (a, b))
        probs.append((xs, sa.tolist(), ys, sb.tolist(), 1))
    costs = lambda xs, ys: mats[(xs[0], ys[0])]
    fast = netstats._w1_batch(probs, costs)
    keep = netstats._ot_backend
    netstats._ot_backend = lambda: None                 # networkx's network simplex
    try:
        slow = netstats._w1_batch(probs, costs)
    finally:
        netstats._ot_backend = keep
    assert fast.tolist() == slow.tolist()


def test_sparse_katz_and_igraph_reach_match_the_dense_and_python_ones():
    import guess.igr as igr
    import guess.metrics as M
    from tests.test_small_batch import _s
    res = {}
    for dense in (True, False):
        keep = M.KATZ_DENSE
        M.KATZ_DENSE = 10 ** 9 if dense else 10
        igr.ENABLED[0] = not dense
        try:
            s = _s()
            assert s.run("makeBarabasiAlbert(200, 3, seed=1)\nkatzCentrality()\nreachCentrality(2)")
            res[dense] = [(n.katz, n.reach, n.dwreach) for n in s.graph.nodes]
        finally:
            M.KATZ_DENSE = keep
            igr.ENABLED[0] = True
    for a, b in zip(res[True], res[False]):
        assert a[0] == pytest.approx(b[0], rel=1e-9) and a[1] == b[1] and a[2] == pytest.approx(b[2], rel=1e-12)


def test_circo_layout_runs_without_graphviz_and_cuts_crossings():
    import guess.circolayout as C
    from tests.test_small_batch import _s
    s = _s()
    assert s.run("makeSample('karate')\naddNode('alone')\ncircoLayout()"), s.rec.of("error")
    assert s.run("st_ = layoutStats()") and s.ns["st_"]["overlaps"] == 0
    assert s.run("makeBarabasiAlbert(200, 1, seed=1)\ncircoLayout(leafRows=2)\nst_ = layoutStats()"), s.rec.of("error")
    assert s.ns["st_"]["overlaps"] == 0 and s.ns["st_"]["crossings"] == 0      # a tree: no crossings
    # one block: every node on one circle, fewer crossings than the start order
    rng = np.random.default_rng(1)
    E = [(a, b) for a in range(40) for b in range(a + 1, 40) if rng.random() < 0.12]
    def crossings(order):
        pos = {v: k for k, v in enumerate(order)}
        ch = [tuple(sorted((pos[a], pos[b]))) for a, b in E]
        return sum(1 for a, b in ch for c, d in ch if a < c < b < d)
    keep = C.CROSS_PASSES
    C.CROSS_PASSES = 0
    start = crossings(C.order_circle(list(range(40)), E))
    C.CROSS_PASSES = keep
    assert crossings(C.order_circle(list(range(40)), E)) < start
    P = C.circo_positions(6, np.array([(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)]), np.full(6, 12.0), 12.0)
    assert np.isfinite(P).all() and len({tuple(np.round(p, 6)) for p in P}) == 6


def test_twopi_rings_stay_circles_without_overlaps_and_take_twopis_options():
    import collections
    from tests.test_small_batch import _s
    s = _s()
    assert s.run("makeRandomTree(500, seed=1)\ntwopiLayout(nd0, ranksep=[1, 3])\nst_ = layoutStats()"), s.rec.of("error")
    assert s.ns["st_"]["overlaps"] == 0
    root = s.graph.getNodeByName("nd0")
    P = {n: np.array([n.x + n.width / 2, n.y + n.height / 2]) for n in s.graph.nodes}
    hop, q = {root: 0}, collections.deque([root])
    while q:
        v = q.popleft()
        for u in v.getNeighbors():
            if u not in hop:
                hop[u] = hop[v] + 1
                q.append(u)
    ring = collections.defaultdict(list)
    for v, h in hop.items():
        ring[h].append(np.hypot(*(P[v] - P[root])))
    for h, d in ring.items():
        assert np.ptp(d) < 1e-6                              # every ring a circle around the root
    assert ring[2][0] - ring[1][0] == pytest.approx(3 * (ring[1][0] - ring[0][0]))   # ranksep ring by ring
    # weight 0 leaves an edge out of the rings: cutting a tree edge splits it into two ring sets
    assert s.run("makeRandomTree(30, seed=2)\ne_ = list(g.edges)[0]\ne_.weight = 0\ntwopiLayout()"), s.rec.of("error")
    assert s.run("circoLayout(oneBlock=true)\ncircoLayout(root=nd3, leafRows=2)"), s.rec.of("error")
    assert not s.run("twopiLayout(ranksep=0)")


def test_our_prism_and_sparse_neato_run_without_graphviz():
    import pathlib
    import guess.gv as gv
    from guess.prism import overlapping, remove_overlaps
    from tests.test_small_batch import _s
    # a crowded drawing: every overlap goes, the shape stays
    rng = np.random.default_rng(0)
    C = rng.normal(size=(400, 2)) * 20
    half = np.full((400, 2), 6.0)
    assert len(overlapping(C, half)[0]) > 100
    P = remove_overlaps(C, half)
    assert len(overlapping(P, half)[0]) == 0
    i, j = rng.integers(0, 400, 3000), rng.integers(0, 400, 3000)
    assert np.corrcoef(np.hypot(*(C[i] - C[j]).T), np.hypot(*(P[i] - P[j]).T))[0, 1] > 0.85
    s = _s()
    keep = gv._RUNNER[0]
    gv._RUNNER[0] = None                              # neither command may need Graphviz
    try:
        assert s.run("makeBarabasiAlbert(300, 2, seed=1)\nrandomLayout()\nprismLayout()\nst_ = layoutStats()"), s.rec.of("error")
        assert s.ns["st_"]["overlaps"] == 0
        # over NEATO_SPARSE nodes: sparse stress, two pieces packed, no overlaps
        assert s.run("makeBarabasiAlbert(1100, 2, seed=1)\naddNode('alone')\nneatoLayout()\nst_ = layoutStats()"), s.rec.of("error")
        assert s.ns["st_"]["overlaps"] == 0
    finally:
        gv._RUNNER[0] = keep
    # sparse stress keeps graph distances: a grid comes out as a grid
    import igraph as ig
    from guess.sparsestress import sparse_stress
    G = ig.Graph.Lattice([20, 20], circular=False)
    E = np.array(G.get_edgelist())
    X = sparse_stress(400, E[:, 0], E[:, 1], np.ones(len(E)), pivots=30)
    D = np.array(G.distances(), float)
    iu = np.triu_indices(400, 1)
    e = np.hypot(*(X[iu[0]] - X[iu[1]]).T)
    assert np.corrcoef(e, D[iu])[0, 1] > 0.95
    # Graphviz's fdp default (9:prism, slow) and overlap="prism" become overlap=true plus ours
    gv._RUNNER[0] = gv.node_runner(pathlib.Path(__file__).resolve().parents[2] / "web")
    seen = []
    real = gv._RUNNER[0]
    gv._RUNNER[0] = lambda text, engine, nop: (seen.append(text), real(text, engine, nop))[1]
    try:
        assert s.run("makeSample('karate')\ngraphvizLayout('fdp')\nsfdpLayout()\nst_ = layoutStats()"), s.rec.of("error")
        assert all('overlap="true"' in t or "overlap=true" in t for t in seen) and s.ns["st_"]["overlaps"] == 0
    finally:
        gv._RUNNER[0] = keep


def test_big_elk_stress_and_force_are_guess_own():
    import guess.elk as elk
    from tests.test_small_batch import _s
    s = _s()
    keep = elk._RUNNER[0]
    elk._RUNNER[0] = None                              # no ELK needed above ELK_OWN nodes
    try:
        for alg in ("stress", "force", "radial"):
            assert s.run(f"makeBarabasiAlbert({elk.ELK_OWN + 50}, 2, seed=1)\nelkLayout('{alg}')\nst_ = layoutStats()"), s.rec.of("error")
            assert s.ns["st_"]["overlaps"] == 0
            assert any("instead of ELK" in str(r) for r in s.rec.of("text"))
        assert not s.run("g.nodes[0].fixed = true\nelkLayout('stress')")     # pinned: ELK's own, which needs ELK
    finally:
        elk._RUNNER[0] = keep
