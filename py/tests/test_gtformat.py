"""graph-tool .gt files, built here byte by byte from the published format description."""
import struct

import pytest

from tests.test_gml_dot import load
from guess.model import Graph, GuessError
from guess.gtformat import read_gt


def gt(order="<"):
    u64 = lambda v: struct.pack(order + "Q", v)
    s = lambda t: u64(len(t.encode())) + t.encode()
    out = b"\xe2\x9b\xbe gt" + bytes([3, 0 if order == "<" else 1]) + s("made by hand")
    out += b"\x01" + u64(3)                                   # directed, 3 vertices (1-byte indices)
    out += u64(2) + bytes([1, 2]) + u64(0) + u64(1) + bytes([0])   # 0->1, 0->2, 2->0
    maps = [(1, "name", 6, b"".join(s(t) for t in ("Richard Alba", "b", "c"))),
            (1, "_pos", 11, b"".join(u64(2) + struct.pack(order + "2d", x, y) for x, y in ((0, 0), (2, 1), (1, 4)))),
            (1, "height", 2, struct.pack(order + "3i", 7, 70, 700)),
            (1, "pickled", 14, b"".join(u64(3) + b"abc" for _ in range(3))),
            (1, "tags", 13, b"".join(u64(2) + s("x") + s("y") for _ in range(3))),
            (2, "weight", 4, struct.pack(order + "3d", 1.5, 2.5, 3.5)),
            (0, "description", 6, s("a graph"))]
    out += u64(len(maps))
    for key, name, vt, vals in maps:
        out += bytes([key]) + s(name) + bytes([vt]) + vals
    return out


@pytest.mark.parametrize("order", ["<", ">"])
def test_read_gt(order, capsys):
    g = Graph()
    assert read_gt(g, gt(order)) == (3, 3)
    a, b, c = (g.getNodeByName(n) for n in ("Richard Alba", "b", "c"))
    assert a.label == "Richard Alba" and (b.x, b.y) == (500, 250) and (c.x, c.y) == (250, 1000)   # fitted to 1000
    assert b.height_ == 70 and b.height == 10 and a.tags == "x, y" and "pickled" not in g.node_schema
    assert sorted((e._n1._name, e._n2._name, e.weight) for e in g._edges_list()) == \
        [("Richard Alba", "b", 1.5), ("Richard Alba", "c", 2.5), ("c", "Richard Alba", 3.5)]
    assert all(e._directed for e in g._edges_list()) and "pickled" in capsys.readouterr().out


def test_gt_errors_and_loading(tmp_path):
    with pytest.raises(GuessError, match="not a graph-tool"):
        read_gt(Graph(), b"graph [ ]")
    with pytest.raises(GuessError, match="ends early"):
        read_gt(Graph(), gt()[:60])
    from compression import zstd
    (tmp_path / "n.gt.zst").write_bytes(zstd.compress(gt()))
    s = load(tmp_path, "x.gml", "graph [ ]", "print")          # just a session
    assert s.run(f"makeFromFile({str(tmp_path / 'n.gt.zst')!r})")
    assert s.ns["Richard_Alba"].label == "Richard Alba"
