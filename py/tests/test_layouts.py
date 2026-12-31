"""Tests for guess.layouts (ports of the GUESS / JUNG layouts)."""
import json
import math
import pathlib

import numpy as np
import pytest

from guess import Session, layouts

SAMPLE = pathlib.Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf"

# every command with arguments valid on sample.gdf (v1 exists there)
SAMPLE_COMMANDS = [
    "randomLayout()", "randomLayout(400, 300)",
    "circleLayout()", "circleLayout(freq, v1)", "circleLayout(dept, v1, 100, 100)",
    "frLayout()", "frLayout(800, 600)", "jfrLayout()",
    "kkLayout()", "kkLayout(800, 600)", "jkkLayout()", "weightedKKLayout()",
    "springLayout()", "springLayout(30)", "jSpringLayout()", "jSpringLayout(30)",
    "weightedSpringLayout(10, 100)", "weightedSpringLayout(10, 100, 30)",
    "gemLayout()", "gemLayout(3)", "isomLayout()", "isomLayout(300)",
    "physicsLayout()", "physicsLayout(40)", "radialLayout(v1)", "mdsLayout()",
    "sugiyamaLayout()", "sugiyamaLayout(true)", "sugiyamaLayout2()", "dagLayout()",
    "binPackLayout()", "binPackLayout(false)",
    "rescaleLayout(0.5)", "rescaleLayout(0.5, 2.0)", "rescaleLayout(500, 400)",
    "translateLayout(25, -10)", "moveLayout(0, 0)",
]

ALL_NAMES = [
    "randomLayout", "circleLayout", "frLayout", "jfrLayout", "kkLayout", "jkkLayout",
    "weightedKKLayout", "springLayout", "jSpringLayout", "weightedSpringLayout",
    "gemLayout", "isomLayout", "physicsLayout", "radialLayout", "mdsLayout", "sugiyamaLayout",
    "sugiyamaLayout2", "dagLayout", "binPackLayout", "rescaleLayout", "translateLayout",
    "moveLayout", "centerAfterLayout",
]


class Recorder:
    def __init__(self):
        self.msgs = []

    def __call__(self, msg):
        json.dumps(msg)
        self.msgs.append(msg)

    def of(self, kind):
        return [m for m in self.msgs if m["type"] == kind]


def make_session():
    rec = Recorder()
    sess = Session(rec)
    layouts.install(sess)
    sess.rec = rec
    return sess


def run(sess, src):
    sess.rec.msgs.clear()
    ok = sess.run(src)
    assert ok, sess.rec.of("error")


def positions(sess):
    return np.array([[n.x, n.y] for n in sess.graph._nodes_list()], float)


def pos_of(sess, name):
    n = sess.graph.getNodeByName(name)
    return np.array([n.x, n.y])


@pytest.fixture(scope="module")
def sample_text():
    if not SAMPLE.exists():
        pytest.skip("sample.gdf missing")
    return SAMPLE


def sample_session():
    sess = make_session()
    run(sess, f"makeFromGDF({str(SAMPLE)!r})")
    return sess


# ---------------------------------------------------------------------------
# every command on sample.gdf
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("cmd", SAMPLE_COMMANDS)
def test_command_on_sample(sample_text, cmd):
    sess = sample_session()
    g = sess.graph
    pinned = ["v2", "v10", "v123", "v298"]
    for name in pinned:
        g.getNodeByName(name).fixed = True
    before = {name: pos_of(sess, name) for name in pinned}
    start = positions(sess)
    run(sess, cmd)
    P = positions(sess)
    assert np.isfinite(P).all()
    for name in pinned:
        assert np.array_equal(pos_of(sess, name), before[name]), (cmd, name)
    moved = (P != start).any(1)
    assert moved.any(), f"{cmd} moved nothing"
    # moves go through attribute assignment, so they show up as patches
    patched = {r["i"] for m in sess.rec.of("patch") for r in m["nodes"]}
    patched |= {i for m in sess.rec.of("patch") for i in m.get("pos", [])[::3]}
    ids = [n._id for n in g._nodes_list()]
    assert {ids[i] for i in np.flatnonzero(moved)} <= patched
    assert sess.rec.of("center"), "view should re-center after a layout"


def test_all_commands_registered_with_help():
    sess = make_session()
    for name in ALL_NAMES:
        fn = sess.ns[name]
        assert fn.__doc__ and fn.__doc__.strip(), name
        assert sess.is_protected(name)
    sess.rec.msgs.clear()
    run(sess, "help(circleLayout)")
    text = "".join(m["text"] for m in sess.rec.of("text"))
    assert "circleLayout(field=None, node=None, x=None, y=None)" in text
    assert "circleLayout(field, node)" in text


def test_wrong_argument_counts_are_errors():
    sess = make_session()
    run(sess, "addNode('a'); addNode('b'); addEdge(a, b)")
    for bad in ("randomLayout(5)", "circleLayout(1)", "circleLayout(x, a, 5)",
                "frLayout(5)", "kkLayout(5)", "rescaleLayout()", "rescaleLayout(1, 2, 3)"):
        assert not sess.run(bad), bad


# ---------------------------------------------------------------------------
# edge cases
# ---------------------------------------------------------------------------

def build(sess, nodes, edges=(), directed=False, same_pos=False):
    g = sess.graph
    for i, name in enumerate(nodes):
        n = g.addNode(name)
        if same_pos:
            n.x, n.y = 500.0, 500.0
        else:
            n.x, n.y = 37.0 * i % 300, 91.0 * i % 280
    for a, b in edges:
        g.addEdge(a, b, directed)


EDGE_CASES = {
    "empty": dict(nodes=[]),
    "single": dict(nodes=["a"]),
    "single_selfloop": dict(nodes=["a"], edges=[("a", "a"), ("a", "a")]),
    "two_isolated": dict(nodes=["a", "b"]),
    "pair": dict(nodes=["a", "b"], edges=[("a", "b")]),
    "multi_and_loops": dict(nodes=["a", "b", "c"],
                            edges=[("a", "b"), ("a", "b"), ("b", "a"), ("b", "b"), ("c", "c")]),
    "disconnected": dict(nodes=list("abcdefg"),
                         edges=[("a", "b"), ("b", "c"), ("c", "a"), ("d", "e")]),
    "coincident": dict(nodes=list("abcdef"),
                       edges=[("a", "b"), ("b", "c"), ("d", "e")], same_pos=True),
    "directed_cycle": dict(nodes=list("abcd"),
                           edges=[("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "d")],
                           directed=True),
}

EDGE_CASE_COMMANDS = [
    "randomLayout()", "circleLayout()", "frLayout()", "jfrLayout()", "kkLayout()",
    "jkkLayout()", "weightedKKLayout()", "springLayout(40)", "springLayout()",
    "jSpringLayout(40)", "weightedSpringLayout(10, 50, 40)", "gemLayout(1)", "isomLayout(200)",
    "physicsLayout(40)", "mdsLayout()", "sugiyamaLayout()", "sugiyamaLayout(true)",
    "sugiyamaLayout2()", "dagLayout()", "binPackLayout()", "rescaleLayout(0.5)",
    "rescaleLayout(100, 100)", "translateLayout(5, 5)", "moveLayout(10, 10)",
]
CENTERED = ["circleLayout(Node.x, a)", "circleLayout(Edge.weight, a, 0, 0)", "radialLayout(a)"]


@pytest.mark.parametrize("case", list(EDGE_CASES))
def test_edge_case_graphs(case):
    spec = EDGE_CASES[case]
    cmds = EDGE_CASE_COMMANDS + (CENTERED if spec["nodes"] else [])
    for cmd in cmds:
        sess = make_session()
        build(sess, **spec)
        if len(spec["nodes"]) > 1:
            sess.graph._nodes_list()[-1].fixed = True
        fixed_before = [(n.x, n.y) for n in sess.graph._nodes_list() if n.fixed]
        run(sess, cmd)
        P = positions(sess)
        assert np.isfinite(P).all(), (case, cmd)
        assert [(n.x, n.y) for n in sess.graph._nodes_list() if n.fixed] == fixed_before, (case, cmd)


def test_coincident_nodes_get_separated():
    sess = make_session()
    build(sess, list("abcdef"), [("a", "b"), ("b", "c"), ("d", "e")], same_pos=True)
    run(sess, "springLayout(50)")
    P = positions(sess)
    assert len(np.unique(P, axis=0)) == len(P)


# ---------------------------------------------------------------------------
# algorithm-specific properties
# ---------------------------------------------------------------------------

def test_circle_layout_equidistant(sample_text):
    sess = sample_session()
    run(sess, "circleLayout()")
    P = positions(sess)
    r = np.hypot(P[:, 0] - 500, P[:, 1] - 500)
    assert np.allclose(r, 450)
    ang = np.sort(np.arctan2(P[:, 1] - 500, P[:, 0] - 500))
    gaps = np.diff(ang)
    assert np.allclose(gaps, 2 * math.pi / len(P))



def test_circle_layout_one_circle_per_group(sample_text):
    sess = sample_session()
    run(sess, "circleLayout(dept)")
    by = {}
    for n in sess.graph._nodes_list():
        by.setdefault(n.dept, []).append((n.x, n.y))
    centres = {}
    for d, pts in by.items():
        P = np.array(pts)
        c = P.mean(0)
        r = np.hypot(*(P - c).T)
        if len(P) > 1:
            assert np.allclose(r, r[0], atol=1e-6)          # all on one ring
        centres[d] = (c, r.max())
    ds = list(centres)
    for i, a in enumerate(ds):                               # the rings don't overlap
        for b in ds[i + 1:]:
            (ca, ra), (cb, rb) = centres[a], centres[b]
            assert np.hypot(*(ca - cb)) > ra + rb

def test_circle_layout_constrained():
    sess = make_session()
    build(sess, ["c", "n1", "n2", "n3", "far"], [("c", "n1"), ("c", "n2"), ("c", "n3")])
    g = sess.graph
    g.addNodeField("score", "DOUBLE", 0)
    for name, v in (("n1", 1.0), ("n2", 2.0), ("n3", 4.0)):
        g.getNodeByName(name).score = v
    far = pos_of(sess, "far")
    run(sess, "circleLayout(score, c, 100, 200)")
    assert np.allclose(pos_of(sess, "c"), (100, 200))
    radius = {k: np.hypot(*(pos_of(sess, k) - (100, 200))) for k in ("n1", "n2", "n3")}
    # radius = 30 + 470 * value / max  (CircularConstrained)
    assert radius["n1"] == pytest.approx(30 + 470 * 1 / 4)
    assert radius["n2"] == pytest.approx(30 + 470 * 2 / 4)
    assert radius["n3"] == pytest.approx(500)
    assert np.array_equal(pos_of(sess, "far"), far)  # non-neighbors untouched
    run(sess, "circleLayout(Node.label, c)")  # non-numeric field: all on one circle
    r = [np.hypot(*(pos_of(sess, k) - (500, 500))) for k in ("n1", "n2", "n3")]
    assert np.allclose(r, r[0])


DAG = [("r", "a"), ("r", "b"), ("a", "c"), ("b", "c"), ("c", "d"), ("a", "d"),
       ("r", "d"), ("e", "d"), ("d", "f"), ("b", "f")]


@pytest.mark.parametrize("cmd", ["sugiyamaLayout()", "sugiyamaLayout(true)",
                                 "sugiyamaLayout2()", "dagLayout()"])
def test_layered_layouts_point_edges_down(cmd):
    sess = make_session()
    build(sess, list("rabcdef"), DAG, directed=True)
    run(sess, cmd)
    ys = {n.name: n.y for n in sess.graph._nodes_list()}
    levels = sorted(set(ys.values()))
    layer = {k: levels.index(y) for k, y in ys.items()}
    for a, b in DAG:
        assert layer[a] < layer[b], (cmd, a, b, layer)


def test_sugiyama_breaks_cycles_and_orients_undirected():
    sess = make_session()
    build(sess, list("abcd"), [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")], directed=True)
    sess.graph.addEdge("d", "a")  # undirected
    run(sess, "sugiyamaLayout()")
    ys = [n.y for n in sess.graph._nodes_list()]
    assert len(set(ys)) >= 2
    assert np.isfinite(positions(sess)).all()


def test_radial_layout_root_at_centre():
    sess = make_session()
    build(sess, ["root", "a", "b", "c", "a1", "a2", "lonely"],
          [("root", "a"), ("root", "b"), ("root", "c"), ("a", "a1"), ("a", "a2"), ("a1", "a2")])
    lonely = pos_of(sess, "lonely")
    run(sess, "radialLayout(root)")
    assert np.allclose(pos_of(sess, "root"), (0, 0))
    layer = 50.0  # max(10, 5 * node width)
    for k in ("a", "b", "c"):
        assert np.hypot(*pos_of(sess, k)) == pytest.approx(layer)
    for k in ("a1", "a2"):
        assert np.hypot(*pos_of(sess, k)) == pytest.approx(2 * layer)
    assert np.array_equal(pos_of(sess, "lonely"), lonely)


def test_rescale_translate_move(sample_text):
    sess = sample_session()
    P0 = positions(sess)
    run(sess, "rescaleLayout(500, 400)")
    P = positions(sess)
    assert np.allclose(P.min(0), 0) and np.allclose(P.max(0), (500, 400))
    run(sess, "rescaleLayout(0.5)")
    assert np.allclose(np.ptp(positions(sess), 0), (250, 200))
    run(sess, "translateLayout(10, -20)")
    assert np.allclose(positions(sess).min(0), (10, -20))
    run(sess, "moveLayout(100, 100)")
    assert np.allclose(positions(sess).min(0), (100, 100))
    assert np.allclose(np.ptp(positions(sess), 0), (250, 200))
    assert not np.allclose(P0, positions(sess))


def test_binpack_separates_components():
    sess = make_session()
    build(sess, list("abcdefghij"),
          [("a", "b"), ("b", "c"), ("d", "e"), ("e", "f"), ("f", "d"), ("g", "h")])
    for n in sess.graph._nodes_list():   # pile every component on top of each other
        n.x, n.y = 100 + 10 * (ord(n.name) % 3), 100 + 10 * (ord(n.name) % 2)
    run(sess, "binPackLayout()")
    comps = [list("abc"), list("def"), list("gh"), ["i"], ["j"]]
    boxes = []
    for c in comps:
        P = np.array([pos_of(sess, k) for k in c])
        boxes.append((P.min(0), P.max(0) + 10))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (alo, ahi), (blo, bhi) = boxes[i], boxes[j]
            overlap = (alo < bhi).all() and (blo < ahi).all()
            assert not overlap, (comps[i], comps[j])


def test_binpack_many_components_shelf_without_overlap(monkeypatch):
    monkeypatch.setattr(layouts, "_BINPACK_EXACT", 20)     # the shelf fast path past 20 components
    sess = make_session()
    names = [f"n{i}" for i in range(400)]
    build(sess, names, [(names[i], names[i + 1]) for i in range(0, 120, 2)], same_pos=True)
    run(sess, "binPackLayout()")
    B = np.array([[n.x, n.y, n.x + n.width, n.y + n.height] for n in sess.graph._nodes_list()])
    lo, hi = B[:, None, :2], B[None, :, 2:]
    overlap = ((lo < hi) & (B[None, :, :2] < B[:, None, 2:])).all(2)
    comp = np.array([i // 2 if i < 120 else i for i in range(400)])
    overlap &= comp[:, None] != comp[None, :]                 # pairs start on one spot: only across components
    assert not overlap.any()
    assert np.ptp(B[:, 0]) < 10 * np.ptp(B[:, 1]) and np.ptp(B[:, 1]) < 10 * np.ptp(B[:, 0])   # roughly square


def test_gem_seed_is_repeatable(sample_text):
    a = sample_session()
    b = sample_session()
    run(a, "gemLayout(42)")
    run(b, "gemLayout(42)")
    assert np.array_equal(positions(a), positions(b))


def test_force_layouts_shorten_edges(sample_text):
    """After a force layout, connected nodes are closer than random pairs."""
    for cmd in ("frLayout()", "jfrLayout()", "kkLayout()", "jkkLayout()", "gemLayout(1)",
                "springLayout()", "jSpringLayout()", "physicsLayout()", "isomLayout()"):
        sess = sample_session()
        run(sess, "randomLayout()")
        run(sess, cmd)
        P = positions(sess)
        g = sess.graph
        idx = {n._id: i for i, n in enumerate(g._nodes_list())}
        e = np.array([[idx[x._n1._id], idx[x._n2._id]] for x in g._edges_list()
                      if x._n1 is not x._n2])
        edge_len = np.median(np.hypot(*(P[e[:, 0]] - P[e[:, 1]]).T))
        rng = np.random.default_rng(0)
        r = rng.integers(0, len(P), (2000, 2))
        rand_len = np.median(np.hypot(*(P[r[:, 0]] - P[r[:, 1]]).T))
        assert edge_len < 0.6 * rand_len, (cmd, edge_len, rand_len)


def _smds_reference(n, edges):
    """Classical MDS of SMDS's matrix: 1 everywhere, edge weight on edges."""
    D = np.ones((n, n))
    for i, j, w in edges:
        D[i, j] = D[j, i] = w
    J = np.eye(n) - 1.0 / n
    B = -0.5 * J @ (D * D) @ J
    vals, vecs = np.linalg.eigh(B)
    top = np.argsort(vals)[::-1][:2]
    X = vecs[:, top] * np.sqrt(np.maximum(vals[top], 0)) * 1000
    return np.hypot(*(X[:, None, :] - X[None, :, :]).transpose(2, 0, 1))


@pytest.mark.parametrize("n", [12, 450])   # dense eigensolver / Lanczos path
def test_mds_matches_classical_mds(n):
    sess = make_session()
    rng = np.random.default_rng(n)
    names = [f"n{i}" for i in range(n)]
    pairs = {(i, (i + 1) % n) for i in range(n)} | {
        tuple(sorted(rng.choice(n, 2, replace=False))) for _ in range(n)}
    pairs = sorted((a, b) for a, b in pairs if a != b)
    build(sess, names, [(names[a], names[b]) for a, b in pairs])
    weights = rng.uniform(1, 5, len(pairs))
    for e, w in zip(sess.graph._edges_list(), weights):
        e.weight = float(w)
    run(sess, "mdsLayout()")
    P = positions(sess)
    got = np.hypot(*(P[:, None, :] - P[None, :, :]).transpose(2, 0, 1))
    ref = _smds_reference(n, [(a, b, w) for (a, b), w in zip(pairs, weights)])
    assert np.corrcoef(got.ravel(), ref.ravel())[0, 1] > 0.999


def test_mds_equal_weights_falls_back_to_graph_distance():
    sess = make_session()
    build(sess, list("abcde"), [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    run(sess, "mdsLayout()")
    assert any("graph distances" in m["text"] for m in sess.rec.of("text"))
    P = positions(sess)
    assert np.hypot(*(P[0] - P[4])) > np.hypot(*(P[0] - P[1])) * 2


def test_weighted_spring_lengths_follow_weights():
    sess = make_session()
    build(sess, list("abcd"), [("a", "b"), ("c", "d")])
    g = sess.graph
    g._edges_list()[0].weight = 1.0
    g._edges_list()[1].weight = 10.0
    run(sess, "weightedSpringLayout(20, 200, 400)")
    assert np.hypot(*(pos_of(sess, "c") - pos_of(sess, "d"))) > \
        np.hypot(*(pos_of(sess, "a") - pos_of(sess, "b")))


# ---------------------------------------------------------------------------
# iteration driver: ticks and interrupts
# ---------------------------------------------------------------------------

def test_iterative_layout_ticks_every_iteration(sample_text):
    sess = sample_session()
    calls = []
    orig = sess.tick
    sess.tick = lambda force=False: (calls.append(1), orig(force))
    run(sess, "springLayout(25)")
    assert len(calls) >= 25


@pytest.mark.parametrize("cmd", ["springLayout()", "frLayout()", "gemLayout()", "kkLayout()",
                                 "jkkLayout()", "physicsLayout()", "isomLayout()",
                                 "jfrLayout()", "dagLayout()"])
def test_interrupt_leaves_valid_positions(sample_text, cmd):
    sess = sample_session()
    g = sess.graph
    g.getNodeByName("v5").fixed = True
    fixed = pos_of(sess, "v5")
    start = positions(sess)
    count = [0]

    def tick(force=False):
        count[0] += 1
        if count[0] == 8:
            raise KeyboardInterrupt

    sess.tick = tick
    sess.rec.msgs.clear()
    assert not sess.run(cmd)
    assert sess.rec.of("error")[-1]["text"] == "Interrupted"
    P = positions(sess)
    assert np.isfinite(P).all()
    assert np.array_equal(pos_of(sess, "v5"), fixed)
    assert (P != start).any(), "partial progress should be kept"


def test_center_after_layout_can_be_disabled(sample_text):
    sess = sample_session()
    run(sess, "centerAfterLayout(false)")
    run(sess, "circleLayout()")
    assert not sess.rec.of("center")
    run(sess, "centerAfterLayout(true)")
    run(sess, "circleLayout()")
    assert sess.rec.of("center")


# ---------------------------------------------------------------------------
# Kamada-Kawai fast path (sampled stress majorization for large components)
# ---------------------------------------------------------------------------

KK_CMDS = ["kkLayout()", "jkkLayout()", "weightedKKLayout()"]


def _kk_energy(P, D):
    iu = np.triu_indices(len(P), 1)
    t = D[iu].astype(float)
    ok = t > 0
    d = np.hypot(*(P[iu[0]] - P[iu[1]]).T)
    # scale-free: best uniform scale, as both layouts are rescaled afterward
    r = d[ok] / t[ok]
    s = r.sum() / (r * r).sum()
    return float(((s * d[ok] - t[ok]) ** 2 / t[ok] ** 2).sum())


def _sample_hops(sess):
    g = sess.graph
    nodes = g._nodes_list()
    idx = {n._id: i for i, n in enumerate(nodes)}
    import networkx as nx
    G = nx.Graph()
    G.add_nodes_from(range(len(nodes)))
    G.add_edges_from((idx[e._n1._id], idx[e._n2._id]) for e in g._edges_list())
    comp = max(nx.connected_components(G), key=len)
    comp = sorted(comp)
    D = np.array([[dict(nx.single_source_shortest_path_length(G, i)).get(j, 0) for j in comp] for i in comp])
    return comp, D


@pytest.mark.parametrize("cmd", KK_CMDS)
def test_kk_fast_path_matches_exact_energy(sample_text, monkeypatch, cmd):
    exact = sample_session()
    run(exact, "randomLayout()")
    run(exact, cmd)
    monkeypatch.setattr(layouts, "_KK_FAST", 50)
    fast = sample_session()
    run(fast, "randomLayout()")
    run(fast, cmd)
    comp, D = _sample_hops(exact)
    e_exact = _kk_energy(positions(exact)[comp], D)
    e_fast = _kk_energy(positions(fast)[comp], D)
    # the JUNG variants start the exact solver from an unseeded random layout, so
    # its own energy varies by about +-12% between runs; kkLayout is deterministic
    slack = 1.15 if cmd == "kkLayout()" else 1.3
    assert e_fast < slack * e_exact, (cmd, e_fast, e_exact)


@pytest.mark.parametrize("case", list(EDGE_CASES))
def test_kk_fast_path_edge_cases(monkeypatch, case):
    monkeypatch.setattr(layouts, "_KK_FAST", 1)
    spec = EDGE_CASES[case]
    for cmd in KK_CMDS:
        sess = make_session()
        build(sess, **spec)
        if len(spec["nodes"]) > 1:
            sess.graph._nodes_list()[-1].fixed = True
        fixed_before = [(n.x, n.y) for n in sess.graph._nodes_list() if n.fixed]
        run(sess, cmd)
        assert np.isfinite(positions(sess)).all(), (case, cmd)
        assert [(n.x, n.y) for n in sess.graph._nodes_list() if n.fixed] == fixed_before, (case, cmd)


def test_legend_for_tells_categories_from_gradients():
    """legendFor on a numeric field: categories after colorize (e.g. 44
    communities), a ramp after colorBy (any scale, with or without a middle)."""
    s = make_session()
    run(s, f"makeFromGDF({str(SAMPLE)!r})")
    run(s, "louvainClusters()\ncolorize(louvain_class)\nlg = legendFor(louvain_class)")
    lg = s.ns["lg"]
    groups = len({n.louvain_class for n in s.graph.nodes})
    assert groups > 16 and lg._ramp is None
    allrows = lg.record()["entries"]
    rows = [r for r in allrows if not r.get("hid")]          # what shows before expanding
    assert len(rows) == 13 and rows[-1]["k"] == "x" and rows[-1]["t"].startswith(f"… {groups - 12} more")
    assert len({r["c"] for r in rows[:-1]}) == 12            # each community its own color
    assert len(allrows) == groups + 1 and rows[-1]["more"]   # expanding shows every community
    assert sorted(i for r in allrows[12:-1] for i in r["ids"]) == sorted(rows[-1]["ids"])
    for scale, middle in (("linear", None), ("log", None), ("rank", "white")):
        extra = ", middle=white" if middle else ""
        run(s, f"colorBy(totaldegree, yellow, red, transform='{scale}'{extra})\nlg = legendFor(totaldegree)")
        assert s.ns["lg"]._ramp, scale
    run(s, "colorize(totaldegree, palette='tableau20')\nlg = legendFor(totaldegree)")   # one color per value
    assert s.ns["lg"]._ramp is None


def test_legend_order_suits_the_encoding_and_can_be_set():
    """Color scales list in value order (text naturally: dept2 before dept10),
    category colors by count; order= and reverse= override; encoding= makes
    size, width and shape legends that follow the graph."""
    s = make_session()
    run(s, f"makeFromGDF({str(SAMPLE)!r})")
    texts = lambda name: [e["t"] for e in s.ns[name]._entries if e["k"] != "x"]   # noqa: E731
    run(s, "colorize(dept, palette='Blues')\nlg = legendFor(dept)")
    assert texts("lg")[:4] == ["dept0", "dept1", "dept2", "dept3"]
    run(s, "colorize(dept)\nlg = legendFor(dept)")
    sizes = [len(e["ids"]) for e in s.ns["lg"]._entries if e["k"] != "x"]
    assert sizes == sorted(sizes, reverse=True)
    run(s, "lg = legendFor(dept, order='value', reverse=true)")
    assert texts("lg")[:2] == ["dept20", "dept19"]
    run(s, "resize(totaldegree, 5, 40)\nls = legendFor(totaldegree, encoding='size')")
    rows = s.ns["ls"]._entries
    assert [r["z"] for r in rows] == sorted(r["z"] for r in rows) and rows[0]["z"] == 5 and rows[-1]["z"] == 40
    assert sum(len(r["ids"]) for r in rows) == len(s.graph.nodes)
    run(s, "resize(totaldegree, 10, 60)")                       # follows the sizes
    assert s.ns["ls"]._entries[-1]["z"] == 60 and len(s.view.legends) == 2   # one per field and encoding
    run(s, "polygonBy(dept)\nlsh = legendFor(dept, encoding='shape')")
    assert all(isinstance(e["s"], int) and e["s"] > 100 for e in s.ns["lsh"]._entries)
    run(s, "lw = legendFor(freq, encoding='width')")
    assert s.ns["lw"]._entries[0]["k"] == "e" and "z" in s.ns["lw"]._entries[0]
    for bad in ("legendFor(dept, encoding='bogus')", "legendFor(freq, encoding='shape')", "legendFor(dept, order='x')"):
        assert not s.run(bad)


def test_legend_for_explains_what_the_field_drives():
    """legendFor(field) with no encoding= explains what the last command that used
    the field set up: sizes after resize, colors after colorize, shapes after
    shapeBy; a field driving color and size shows each size in its color."""
    s = make_session()
    run(s, f"makeFromGDF({str(SAMPLE)!r})")
    run(s, "colorize(dept)\nld = legendFor(dept)\nresize(betweenness)\nlb = legendFor(betweenness)")
    ld, lb = s.ns["ld"], s.ns["lb"]
    assert lb._ramp is None and all("z" in e for e in lb._entries)                  # sizes, not colors
    assert len({e["c"] for e in lb._entries}) == 1                                  # one color: dept owns color
    assert ld._entries[0].get("z") is None and len({e["c"] for e in ld._entries}) > 1
    run(s, "shapeBy(dept)\nls = legendFor(dept)")
    assert s.ns["ls"]._auto.get("enc") == "shape"
    run(s, "colorBy(degree, white, red)\nresize(degree)\nlg = legendFor(degree)")
    rows = s.ns["lg"]._entries
    assert all("z" in e for e in rows) and len({e["c"] for e in rows}) > 1          # sized, each in its color
    run(s, "lc = legendFor(degree, encoding='color')")                              # asking still wins
    assert s.ns["lc"]._ramp is not None
    run(s, "lf = legendFor(freq)")                                                  # nothing used it: colors
    assert s.ns["lf"]._auto.get("enc") is None


def test_legend_for_follows_the_colours():
    """A legendFor legend rebuilds when the colors change (colorize again,
    colorBy, undo, save/load), and stops once edited by hand."""
    s = make_session()
    run(s, f"makeFromGDF({str(SAMPLE)!r})")
    run(s, "colorize(dept)\nlg = legendFor(dept)")
    lg = s.ns["lg"]
    first = [e["c"] for e in lg.record()["entries"]]
    run(s, "colorize(dept, yellow, blue)")                       # same legend object, new colors
    second = [e["c"] for e in lg.record()["entries"]]
    assert second != first and s.view.legends[lg._id] is lg
    from guess.colors import to_rgba_int
    swatches = [e["c"] for e in lg.record()["entries"] if e["k"] != "x"]
    assert set(swatches) <= {to_rgba_int(n.color)[0] for n in s.graph.nodes}
    run(s, "undo()")
    assert [e["c"] for e in lg.record()["entries"]] == first
    run(s, "colorBy(totaldegree, white, red)\nl2 = legendFor(totaldegree)")
    assert s.ns["l2"]._ramp and s.ns["l2"]._ramp["to"] == 0xFF0000
    run(s, "colorize(totaldegree, palette='tableau20')")        # ramp → categories
    assert s.ns["l2"]._ramp is None and s.ns["l2"].record()["entries"]
    run(s, "lg.add(red, 'mine')\ncolorize(dept)")                # edited: frozen
    assert lg._auto is None and lg.record()["entries"][-1]["t"] == "mine"


def test_legend_for_still_follows_after_save_and_load(tmp_path):
    s = make_session()
    run(s, f"makeFromGDF({str(SAMPLE)!r})")
    path = tmp_path / "w.guess"
    run(s, f"colorize(dept)\nlegendFor(dept)\nsaveSession({str(path)!r})")
    t = make_session()
    run(t, f"makeFromSession({str(path)!r})")
    (lg,) = t.view.legends.values()
    before = [e["c"] for e in lg.record()["entries"]]
    run(t, "colorize(dept, yellow, blue)")
    assert lg._auto and [e["c"] for e in lg.record()["entries"]] != before


def test_shape_by_numbers_gives_polygons_of_more_sides():
    s = sample_session()
    run(s, "shapeBy(degree)")
    deg = {n: n.degree for n in s.graph._nodes_list()}
    sides = {n: style_sides(n.style) for n in s.graph._nodes_list()}
    assert sorted(set(sides.values())) == [3, 4, 5, 6, 7, 8]          # six steps: triangle to octagon
    lo, hi = min(deg, key=deg.get), max(deg, key=deg.get)
    assert sides[lo] == 3 and sides[hi] == 8
    assert all(sides[a] <= sides[b] for a in deg for b in deg if deg[a] < deg[b])   # more is never fewer sides
    run(s, "lg = legendFor(degree, encoding='shape')")
    rows = s.ns["lg"]._entries
    assert [e["s"] for e in rows] == [103, 104, 105, 106, 107, 108] and rows[0]["t"].startswith("0")
    assert sum(len(e["ids"]) for e in rows) == len(s.graph.nodes)
    run(s, "shapeBy(pagerank, levels=4, transform='rank')")            # equal counts
    counts = {}
    for n in s.graph._nodes_list():
        counts[n.style] = counts.get(n.style, 0) + 1
    assert len(counts) == 4 and max(counts.values()) - min(counts.values()) < 20
    run(s, "shapeBy(dept)")                                            # categories: distinct shapes
    big = max(set(n.dept for n in s.graph._nodes_list()),
              key=lambda d: sum(1 for n in s.graph._nodes_list() if n.dept == d))
    assert next(n.style for n in s.graph._nodes_list() if n.dept == big) == "circle"
    for bad in ("shapeBy(dept, ordered=true)", "shapeBy(degree, levels=1)", "shapeBy(degree, transform='x')"):
        assert not s.run(bad)


def style_sides(style):
    from guess.model import style_number
    v = style_number(style)
    return v - 100 if v > 100 else {11: 3, 12: 4, 13: 6, 14: 8}.get(v, 0)


def test_shape_by_order():
    s = sample_session()
    run(s, "shapeBy(dept, order='value')")
    first = {n.dept: n.style for n in s.graph._nodes_list()}
    assert first["dept0"] == "circle" and first["dept1"] == "triangle"
    run(s, "shapeBy(dept, order=['dept7', 'dept3'])")
    first = {n.dept: n.style for n in s.graph._nodes_list()}
    assert first["dept7"] == "circle" and first["dept3"] == "triangle"
    assert not s.run("shapeBy(dept, order=['nope'])")
    assert not s.run("shapeBy(dept, order='sideways')")


def test_legend_with_a_field_takes_the_legend_for_options():
    s = sample_session()
    run(s, "shapeBy(dept, order='value')\na = Legend(dept, encoding='shape', order='value')\n"
           "b = legendFor(dept, encoding='shape', order='value')")
    rows = lambda lg: [(e["t"], e.get("s")) for e in lg._entries]   # noqa: E731
    assert rows(s.ns["a"]) == rows(s.ns["b"]) and rows(s.ns["a"])[0] == ("dept0", 2)
    assert not s.run("Legend(encoding='shape')")                       # options need a field
    run(s, "c = Legend()\nc.add(v1, 'one person')")                    # the hand-made legend is unchanged
    assert [e["t"] for e in s.ns["c"]._entries] == ["one person"]


def test_radial_layout_follows_directed_edges_backwards_into_a_sink():
    sess = make_session()
    build(sess, ["owner", "a", "b", "c"], [])
    for u, v in [("a", "owner"), ("b", "owner"), ("c", "a")]:   # sales into the collector
        sess.graph.addDirectedEdge(u, v)
    a0 = pos_of(sess, "a")
    run(sess, "radialLayout(owner)")                # outward: nothing leaves the sink
    assert np.array_equal(pos_of(sess, "a"), a0)
    run(sess, 'radialLayout(owner, direction="in")')
    layer = 50.0
    assert np.hypot(*pos_of(sess, "a")) == pytest.approx(layer)
    assert np.hypot(*pos_of(sess, "c")) == pytest.approx(2 * layer)


def test_snapshot_pairs_int32_indices_past_46k_nodes():
    # Pyodide's intp is int32, so lo * n + hi wrapped once n > ~46,340
    s = object.__new__(layouts._Snapshot)
    s.n = 100_000
    s.src = np.array([99_999, 5, 70_000, 99_998], np.int32)
    s.dst = np.array([99_998, 99_999, 99_999, 99_999], np.int32)
    assert s.pairs.tolist() == [[5, 99_999], [70_000, 99_999], [99_998, 99_999]]


def test_pivot_mds_keeps_a_near_clique_in_view():
    from types import SimpleNamespace
    from guess.layouts import _pivot_mds
    from guess.forceatlasg import _csr
    n = 20
    pairs = np.array([(i, j) for i in range(n) for j in range(i + 1, n)])[1:]   # K20 less one edge
    snap = SimpleNamespace(n=n, pairs=pairs, degree=np.bincount(pairs.reshape(-1), minlength=n))
    off, adj = _csr(n, pairs, np.zeros(len(pairs)))[:2]
    snap.csr = off.astype(np.intp), adj.astype(np.intp)
    assert np.abs(_pivot_mds(snap, None)).max() < 1e4    # was 1e18
