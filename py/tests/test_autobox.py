"""Layouts with a width and height default to a square sized from the nodes (auto_box)."""
import pytest

from tests.test_small_batch import _s


def _extent(s):
    xs = [n.x for n in s.graph._nodes_list()]
    ys = [n.y for n in s.graph._nodes_list()]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def _path(s, n, size=None):
    code = f"remove(g.nodes)\nfor i in range({n}):\n    addNode('n%d' % i)\nfor i in range({n - 1}):\n    addEdge(g.nodes[i], g.nodes[i + 1])"
    if size:
        code += f"\ng.nodes.width = {size}\ng.nodes.height = {size}"
    assert s.run(code)


@pytest.mark.parametrize("layout", ["randomLayout", "frLayout", "kkLayout"])
def test_area_follows_node_count_and_size(layout):
    slack = 60                                      # frLayout pads and rounds to its grid (cells 1.5 x node size)
    s = _s()
    sizes = {}
    for n, size in [(10, None), (400, None), (400, 20)]:
        _path(s, n, size)
        assert s.run(f"{layout}()")
        sizes[n, size] = _extent(s)
        assert sizes[n, size] <= 8 * (size or 10) * n ** 0.5 + slack
    assert sizes[10, None] < 300                    # a small graph is small, not 1000 wide
    assert sizes[10, None] < sizes[400, None] < sizes[400, 20]   # more nodes, bigger nodes: more room
    assert s.run(f"{layout}(500, 500)")             # an explicit size still wins
    assert _extent(s) <= 500 + slack
