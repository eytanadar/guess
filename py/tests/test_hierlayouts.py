import math

import numpy as np

from tests.test_netops import graph
from tests.test_small_batch import _s, ev


def _layout(s):
    """{name: (cx, cy, w, h)} of every node."""
    return {nm: (x + w / 2, y + h / 2, w, h) for nm, x, y, w, h in
            ev(s, "[(n.name, n.x, n.y, n.width, n.height) for n in g.nodes]")}


def _star_of_stars(s):
    edges = [("r", c) for c in "abc"] + [(c, c + str(k)) for c in "abc" for k in range(3)]
    graph(s, edges)


def test_forbid_removes_overlaps_and_keeps_the_shape():
    s = _s()
    rnd = np.random.default_rng(1)
    pts = rnd.random((60, 2)) * 120             # 60 nodes of size ~10 crowded together
    graph(s, [(f"n{i}", f"n{i + 1}") for i in range(59)])
    code = [f"[n for n in g.nodes if n.name == 'n{i}'][0].x = {x}\n"
            f"[n for n in g.nodes if n.name == 'n{i}'][0].y = {y}" for i, (x, y) in enumerate(pts)]
    assert s.run("\n".join(code)), s.rec.of("error")
    before = _layout(s)
    names = sorted(before)

    def check(cmd):
        assert s.run(f"{cmd}(margin=2)"), s.rec.of("error")
        L = _layout(s)
        C = np.array([L[k][:2] for k in names])
        r = np.array([max(L[k][2:]) / 2 for k in names])
        for i in range(len(C)):
            for j in range(i + 1, len(C)):
                assert math.dist(C[i], C[j]) >= r[i] + r[j] + 2 - 1e-6
        # displacement after removing translation and scale (normalised Procrustes)
        A = np.array([before[k][:2] for k in names])
        A, B = A - A.mean(0), C - C.mean(0)
        B *= (A * B).sum() / (B * B).sum()
        return np.linalg.norm(A - B) / np.linalg.norm(A)

    forbid = check("forbidLayout")
    for k in names:                               # back to the crowded start
        assert s.run(f"[n for n in g.nodes if n.name == {k!r}][0].x = {before[k][0] - before[k][2] / 2}\n"
                     f"[n for n in g.nodes if n.name == {k!r}][0].y = {before[k][1] - before[k][3] / 2}")
    nover = check("noverlapLayout")
    assert forbid < nover


def test_treemap_tiles_the_leaves():
    s = _s()
    _star_of_stars(s)
    assert s.run("addNodeField('w', DOUBLE, 1.0)\n"
                 "[n for n in g.nodes if n.name == 'a0'][0].w = 3\n"
                 "treemapLayout(w, root=[n for n in g.nodes if n.name == 'r'][0])"), s.rec.of("error")
    L = _layout(s)
    assert ev(s, "set(int(n.style) for n in g.nodes)") == {1}
    leaves = [k for k in L if len(k) == 2]
    area = {k: L[k][2] * L[k][3] for k in leaves}
    assert area["a0"] > 2 * area["b0"]
    assert L["r"][3] < 15 and L["a"][3] < 15 < L["a0"][3]     # inner nodes are header bars
    assert L["r"][2] > L["a"][2]                               # r's bar spans the whole map

    def box(k):
        cx, cy, w, h = L[k]
        return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    keys = sorted(L)
    for i, p in enumerate(keys):                   # no two rectangles overlap
        for q in keys[i + 1:]:
            a, b = box(p), box(q)
            assert a[2] <= b[0] + 1e-6 or b[2] <= a[0] + 1e-6 or a[3] <= b[1] + 1e-6 or b[3] <= a[1] + 1e-6
    a = box("a")                                   # a's children sit below its header, inside its column
    for k in ("a0", "a1", "a2"):
        assert a[0] <= box(k)[0] and box(k)[2] <= a[2] and box(k)[1] >= a[3]


def test_bubble_tree_keeps_subtrees_in_their_bubbles():
    s = _s()
    _star_of_stars(s)
    assert s.run("addNode('lone')\nbubbleTreeLayout()"), s.rec.of("error")
    L = _layout(s)
    C = {k: np.array(v[:2]) for k, v in L.items()}
    # children of a are closer to a than to any other child bubble's centre
    for c in "abc":
        d = [math.dist(C[c], C[c + str(k)]) for k in range(3)]
        assert max(d) - min(d) < 1e-6                # on one ring around their parent
        for o in "abc":
            if o != c:
                assert all(math.dist(C[o], C[c + str(k)]) > max(d) for k in range(3))
    keys = sorted(C)
    for i, p in enumerate(keys):
        for q in keys[i + 1:]:
            assert math.dist(C[p], C[q]) >= (max(L[p][2:]) + max(L[q][2:])) / 2
    assert s.view.guides                           # the bubbles are outlined
