import numpy as np

from guess import Session
from guess.layouts import _pull_components, _Snapshot


def _graph(s, far=5000.0, fixed=False):
    code = ["g.clear()"]
    for i in range(6):                                  # a ring around (0, 0)
        code.append(f"addNode('r{i}', x={100 * np.cos(i):.3f}, y={100 * np.sin(i):.3f})")
    code += [f"addUndirectedEdge('r{i}', 'r{(i + 1) % 6}')" for i in range(6)]
    code += [f"addNode('a', x={far}, y=0, fixed={fixed})", f"addNode('b', x={far + 30}, y=0)",
             "addUndirectedEdge('a', 'b')"]
    assert s.run("\n".join(code))


def test_far_component_comes_back_along_the_line_without_overlap():
    s = Session(lambda m: None)
    _graph(s)
    snap = _Snapshot(s.graph)
    P = _pull_components(snap, snap.pos)
    a = snap.index[s.graph.getNodeByName("a")._id]
    b = snap.index[s.graph.getNodeByName("b")._id]
    assert P[a, 0] < 400                                 # was 5000
    centre = snap.pos[:6].mean(0)                        # sizes are equal, so centres shift alike
    before, after = snap.pos[[a, b]].mean(0) - centre, P[[a, b]].mean(0) - centre
    assert abs(before[0] * after[1] - before[1] * after[0]) < 1e-6 * np.hypot(*before) * np.hypot(*after)
    assert before @ after > 0                            # along the line between the centres, same side
    assert P[b, 0] - P[a, 0] == 30                       # the component keeps its shape
    ring = P[:6]
    assert np.hypot(*(ring - P[a]).T).min() > 20         # and doesn't land on the ring


def test_fixed_components_stay_and_pulling_can_be_turned_off():
    s = Session(lambda m: None)
    _graph(s, fixed=True)
    snap = _Snapshot(s.graph)
    assert np.array_equal(_pull_components(snap, snap.pos), snap.pos)
    _graph(s)
    assert s.run("pullComponents(False)\nforceAtlas2Layout()\nwide = max(n.x for n in g.nodes) - min(n.x for n in g.nodes)")
    assert s.run("pullComponents()\nforceAtlas2Layout()\nnarrow = max(n.x for n in g.nodes) - min(n.x for n in g.nodes)")
    assert s.ns["narrow"] < s.ns["wide"]
