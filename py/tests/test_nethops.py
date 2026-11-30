"""netHOPs: sampled realizations of an uncertain graph, anchored layouts, matched communities."""
import numpy as np

from guess.nethops import _apsp, adjust_dist, isolate_thresholds, match_communities, norm_coords, stress_major
from tests.test_linked_output import _s

THREE_GROUPS = """newGraph('h')
import random
random.seed(1)
for i in range(21): addNode('m%d' % i)
addEdgeField('p', DOUBLE, 0.0)
for i in range(21):
    for j in range(i + 1, 21):
        q = random.random() * (0.9 if i // 7 == j // 7 else 0.15)
        if q > 0.05:
            e = addEdge('m%d' % i, 'm%d' % j)
            e.p = q
"""


def test_realizations_follow_the_probabilities_and_layouts_follow_alpha():
    s = _s()
    assert s.run(THREE_GROUPS)
    assert s.run("h = netHOPs(samples=80)"), s.rec.of("error")
    h = s.ns["h"]
    p = np.array([e.p for e in s.graph.edges])
    assert abs(h.kept.mean(0) - p).mean() < 0.08                   # each edge in about p of the realizations
    assert abs(np.mean([e.hops_frequency for e in s.graph.edges]) - p.mean()) < 0.02
    moved = {}
    for a in (0.0, 0.5, 1.0):
        h.alpha = a
        P = h._layout()
        moved[a] = float(abs(P[1:] - P[:-1]).mean())
    assert moved[1.0] == 0 and moved[0.5] < moved[0.0]              # anchoring holds nodes still
    shown = [e.visible for e in s.graph.edges]
    assert shown == [bool(k) for k in h.kept[h.frame]]              # the frame's edges are the ones shown


def test_matched_communities_keep_their_colour_across_frames():
    s = _s()
    assert s.run(THREE_GROUPS)
    assert s.run("h = netHOPs(samples=60, hulls='hull')")
    h = s.ns["h"]
    assert len(h.anchors) >= 3
    # in most frames each planted group of 7 is mostly one colour, and the three differ
    agree = 0
    for frame in h.colors:
        tops = [max(set(frame[g * 7:g * 7 + 7]), key=frame[g * 7:g * 7 + 7].count) for g in range(3)]
        agree += len(set(tops)) == 3
    assert agree > 0.8 * len(h.colors)
    assert len(s.view.hulls) >= 3
    assert all(0 <= n.hops_stability <= 1 for n in s.graph.nodes)


def test_timer_steps_values_and_stop_restores():
    import networkx as nx
    s = _s()
    before = [(n.x, n.y, n.color) for n in s.graph.nodes]
    assert s.run("h = netHOPs(lambda e: 0.5, samples=10, communities=false)")
    h = s.ns["h"]
    f0 = h.frame
    assert s.dispatch(h._timer._id, "fire") and h.frame == f0 + 1
    d = h.values(nx.density)
    assert len(d) == 10 and all(0 < x < 1 for x in d)
    assert s.run("h.speed = 2") and h.playing
    assert s.run("h.stop()")
    assert not h.playing and [(n.x, n.y, n.color) for n in s.graph.nodes] == before
    assert all(e.visible for e in s.graph.edges) and not s.view.drawings
    assert not s.run("netHOPs()")                                   # the sample graph has no probabilities
    assert "probability" in s.rec.of("error")[-1]["summary"]


def test_building_blocks_follow_the_r_code():
    D = _apsp(4, np.array([0, 1]), np.array([1, 2]))
    assert D[0, 2] == 2 and np.isinf(D[0, 3])
    # adjust_dist: in realization order, in place; one pair (0, 1) over five realizations
    inf = np.inf
    seq = np.zeros((5, 2, 2))
    seq[:, 0, 1] = seq[:, 1, 0] = [inf, 2, inf, inf, 4]
    out = adjust_dist(seq)[:, 0, 1]
    # k=0: next finite (2) + 1 = 3; k=2: previous (2) toward next (4, two steps on): 2.5*... = (1-1/3)*2 + 1/3*4 + 1
    assert out[0] == 3 and out[1] == 2
    assert abs(out[2] - ((1 - 1 / 3) * 2 + (1 / 3) * 4 + 1)) < 1e-12
    assert abs(out[3] - ((1 - 1 / 2) * out[2] + (1 / 2) * 4 + 1)) < 1e-12   # uses the filled value before it
    gone = np.full((3, 2, 2), inf)
    gone[:, 0, 0] = gone[:, 1, 1] = 0
    never = adjust_dist(gone)[:, 0, 1]
    # never reachable: sqrt(n) first, then each filled value + 1 (R fills in place)
    assert np.allclose(never, [np.sqrt(2), np.sqrt(2) + 1, np.sqrt(2) + 2])
    # stress majorization lays a path out straight; norm_coords fills the box per axis
    Dp = np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], float)
    X = stress_major(np.random.default_rng(0).random((3, 2)), np.where(Dp > 0, 1 / np.maximum(Dp, 1) ** 2, 0), Dp)
    assert abs(np.linalg.norm(X[0] - X[2]) - 2) < 0.05
    Y = norm_coords(X)
    assert np.allclose(Y.min(0), -0.5) and np.allclose(Y.max(0), 0.5)
    # communities: counted only where the pair is linked; relabelled communities keep their colour
    labels = np.array([[0, 0, 1, 1], [1, 1, 0, 0], [0, 0, 1, 1]])
    linked = np.zeros((3, 4, 4), bool)
    for L in linked:
        L[0, 1] = L[1, 0] = L[2, 3] = L[3, 2] = True
    T, frames, anchors = match_communities(labels, linked)
    assert list(T) == [4, 4, 4, 4] and len(anchors) == 2              # never alone within 3 realizations
    assert frames[0][0] == frames[1][0] != frames[0][2]
    assert list(isolate_thresholds(np.array([[0, 2], [2, 0]]), 5)) == [3, 3]
    # a community with no anchor takes a spare colour, not grey
    labels = np.array([[0, 0, 1, 2]])
    linked = np.zeros((1, 4, 4), bool)
    linked[0, 0, 1] = linked[0, 1, 0] = True
    T, frames, anchors = match_communities(labels, linked)
    assert anchors == [0] and len(set(frames[0])) == 3 and "190,190,190" not in frames[0]
