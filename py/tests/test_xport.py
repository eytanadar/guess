"""SAS transport (XPORT v5) tables: the reader and makeFromCSV / makeFromFile on .xpt."""
import math
import struct

from guess.xport import ibm_to_float, read_xport
from tests.test_gython import s  # noqa: F401  (fixture)


def ibm(v):
    """A float as an 8-byte IBM 370 hex float; None is SAS missing '.'."""
    if v is None:
        return b"." + b"\0" * 7
    if v == 0:
        return b"\0" * 8
    m, e = math.frexp(abs(v))                 # v = m * 2**e, 0.5 <= m < 1
    e16 = -(-e // 4)                          # smallest e16 with 16**e16 >= 2**e
    mant = int(round(m * 2 ** (e - 4 * e16) * 2 ** 56))
    return bytes([(0x80 if v < 0 else 0) | (e16 + 64)]) + mant.to_bytes(7, "big")


def write_xpt(path, columns, rows, name="T", extra_member=False):
    """A minimal XPORT v5 file: numeric columns (8 bytes) and str columns (8 chars)."""
    def rec(t):
        return t.ljust(80)
    numeric = [all(isinstance(r[k], (int, float)) or r[k] is None for r in rows) for k in range(len(columns))]

    def member(nm):
        out = rec(b"HEADER RECORD*******MEMBER  HEADER RECORD!!!!!!!000000000000000001600000000140")
        out += rec(b"HEADER RECORD*******DSCRPTR HEADER RECORD!!!!!!!000000000000000000000000000000")
        out += rec(b"SAS     " + nm.encode().ljust(8) + b"SASDATA 9.1     ")
        out += rec(b"")
        out += rec(b"HEADER RECORD*******NAMESTR HEADER RECORD!!!!!!!000000%04d00000000000000000000" % len(columns))
        ns = b"".join(struct.pack(">hhhh8s40s8shhh2s8shhl52s", 1 if num else 2, 0, 8, k + 1,
                                  c.encode().ljust(8), b"".ljust(40), b"".ljust(8), 0, 0, 0, b"\0\0",
                                  b"".ljust(8), 0, 0, 8 * k, b"\0" * 52)
                      for k, (c, num) in enumerate(zip(columns, numeric)))
        out += ns.ljust(-(-len(ns) // 80) * 80, b" ")
        out += rec(b"HEADER RECORD*******OBS     HEADER RECORD!!!!!!!000000000000000000000000000000")
        body = b"".join(ibm(None if v is None else float(v)) if num else v.encode().ljust(8)
                        for r in rows for v, num in zip(r, numeric))
        return out + body.ljust(-(-len(body) // 80) * 80, b" ")
    data = rec(b"HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!000000000000000000000000000000")
    data += rec(b"SAS     SAS     SASLIB  9.1") + rec(b"")
    data += member(name) + (member("OTHER") if extra_member else b"")
    path.write_bytes(data)
    return path


def test_ibm_floats():
    for v in (0.0, 1.0, -2.5, 0.1, 1 / 3, 123456.789, 1e-30, 7e40):
        assert ibm_to_float(ibm(v)) == v
    assert ibm_to_float(b"\x41\x10") == 1.0            # a short (2-byte) number
    assert ibm_to_float(b"_" + b"\0" * 7) is None and ibm_to_float(b"Z" + b"\0" * 7) is None


def test_reader(tmp_path):
    # 3 rows of 16 bytes: the 80-byte padding holds 2 blank 16-byte "rows" that must be dropped
    f = write_xpt(tmp_path / "t.xpt", ["NID", "NAME"], [[1, "ann"], [2, "bob"], [None, ""]],
                  extra_member=True)
    cols, rows, sets = read_xport(str(f))
    assert cols == ["NID", "NAME"] and sets == ["T", "OTHER"]
    assert rows == [[1.0, "ann"], [2.0, "bob"], [None, ""]]


def test_edges_nodes_and_dyadic_tables(s, tmp_path):
    e = write_xpt(tmp_path / "edges.xpt", ["N1", "N2", "RNORM"], [[1, 2, 0.5], [2, 3, 0.25], [3, 1, 1]])
    n = write_xpt(tmp_path / "nodes.xpt", ["S3", "NID", "FEMALE"], [[9, 1, 1], [None, 2, 0], [8, 3, 1]])
    assert s.run(f"makeFromCSV({str(e)!r}, source='N1', target='N2')"), s.rec.of("error")
    assert sorted(s.graph._nodes) == ["1", "2", "3"] and len(s.graph._edges) == 3
    assert s.run(f"makeFromCSV({str(n)!r}, id='NID')"), s.rec.of("error")
    one = s.graph._nodes["1"]
    assert one.FEMALE == 1 and isinstance(one.FEMALE, int) and one.S3 == 9
    assert s.run(f"makeFromFile({str(e)!r})"), s.rec.of("error")    # N1/N2 found without source=
    assert len(s.graph._edges) == 3
    assert {round(x.RNORM, 2) for x in s.graph._edges_list()} == {0.5, 0.25, 1.0}


def test_unknown_columns_ask_for_source_and_target(s, tmp_path):
    f = write_xpt(tmp_path / "pairs.xpt", ["A", "B"], [[1, 2]])
    assert not s.run(f"makeFromFile({str(f)!r})")
    assert "source=" in s.rec.of("error")[-1]["summary"]
    assert s.run(f"makeFromCSV({str(f)!r}, source='A', target='B')"), s.rec.of("error")


def test_version8_is_refused(s, tmp_path):
    f = tmp_path / "v8.xpt"
    f.write_bytes(b"HEADER RECORD*******LIBV8   HEADER RECORD!!!!!!!".ljust(80) * 3)
    assert not s.run(f"makeFromFile({str(f)!r})")
    assert "version 8" in s.rec.of("error")[-1]["summary"]
