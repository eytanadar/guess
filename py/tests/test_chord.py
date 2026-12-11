"""chordLayout and plotChord."""
import math

from tests.test_small_batch import _s


def _chart(s):
    return [m for m in s.rec.msgs if m.get("type") == "chart"][-1]


def test_plot_chord_counts_flows_between_groups():
    s = _s()
    assert s.run("remove(g.nodes)\nfor nm in 'abcd':\n    addNode(nm)\naddNodeField('team', VARCHAR, 'x')\n"
                 "a.team = 'A'\nb.team = 'A'\nc.team = 'B'\nd.team = 'C'\n"
                 "addEdge(a, b)\naddDirectedEdge(a, c)\naddEdge(b, d)\ne = addEdge(c, d)\ne.weight = 5")
    assert s.run("plotChord(team)"), s.rec.of("error")
    ch = _chart(s)
    label = [it["label"] for it in ch["items"]]
    m = {(label[c["a"]], label[c["b"]]): (c["ab"], c["ba"]) for c in ch["chords"]}
    assert m[("A", "A")] == (1, 1)                   # inside A
    assert m[("A", "B")] == (1, 0)                   # directed a -> c: one way only
    assert m[("A", "C")] == (1, 1)                   # undirected: both ways
    assert s.run("plotChord(team, weight=weight)")
    ch = _chart(s)
    label = [it["label"] for it in ch["items"]]
    m = {(label[c["a"]], label[c["b"]]): (c["ab"], c["ba"]) for c in ch["chords"]}
    assert m[("B", "C")] == (5, 5)
    assert not s.run("plotChord(weight)")            # an edge field is refused


def test_chord_layout_puts_groups_in_arcs_on_a_ring():
    s = _s()
    assert s.run("chordLayout(dept)"), s.rec.of("error")
    nodes = s.graph._nodes_list()
    c = {n: (n.x + n.width / 2, n.y + n.height / 2) for n in nodes}
    cx = (min(p[0] for p in c.values()) + max(p[0] for p in c.values())) / 2
    cy = (min(p[1] for p in c.values()) + max(p[1] for p in c.values())) / 2
    radii = [math.hypot(c[n][0] - cx, c[n][1] - cy) for n in nodes]
    assert max(radii) - min(radii) < 0.05 * max(radii)          # one ring
    # each group's nodes are consecutive around the ring
    order = sorted(nodes, key=lambda n: math.atan2(c[n][1] - cy, c[n][0] - cx))
    runs = sum(1 for p, q in zip(order, order[1:] + order[:1]) if p.dept != q.dept)
    assert runs == len({n.dept for n in nodes})
    assert s.graph.bends                                          # curved edges
    assert s.run("chordLayout(dept, bundle=false)") and not s.graph.bends
