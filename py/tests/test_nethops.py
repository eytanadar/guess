"""netHOPs: sampled realizations of an uncertain graph, anchored layouts, matched communities."""
import numpy as np

from guess.nethops import _apsp, _smacof, match_communities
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


def test_building_blocks():
    D = _apsp(4, np.array([0, 1]), np.array([1, 2]))
    assert D[0, 2] == 2 and np.isinf(D[0, 3])
    Dp = np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], float)
    X = _smacof(Dp, np.where(Dp > 0, 1 / np.maximum(Dp, 1) ** 2, 0), np.random.default_rng(0).random((3, 2)), iters=300)
    assert abs(np.linalg.norm(X[0] - X[2]) - 2) < 0.05            # a path lays out straight
    labels = np.array([[0, 0, 1, 1], [1, 1, 0, 0], [0, 0, 1, 1]])
    stab, frames, anchors = match_communities(labels, ["a", "b"])
    assert frames[0][0] == frames[1][0] and frames[0][0] != frames[0][2]   # same community, same colour, though relabelled
