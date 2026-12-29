"""a -(freq > 100)- b: the edges between a and b that are in an edge set (MANUAL.md "Edges between sets")."""
import os

import pytest

from guess import Session
from guess.model import Edge, GSet

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gdfs", "sample.gdf")

DIRECTED = """\
nodedef> name,dept VARCHAR(32)
a,x
b,x
c,y
edgedef> node1,node2,directed BOOLEAN,freq INT
a,b,true,200
b,a,true,50
a,c,true,300
c,b,false,150
"""


def session(path):
    msgs = []
    s = Session(msgs.append)
    assert s.run(f"makeFromGDF({str(path)!r})")
    s.msgs = msgs
    return s


def val(s, code):
    s.msgs.clear()
    assert s.run(f"r__ = {code}"), [m for m in s.msgs if m["type"] == "error"]
    return s.ns["r__"]


def err(s, code):
    s.msgs.clear()
    assert not s.run(code)
    return " ".join(m.get("text", "") for m in s.msgs if m["type"] == "error")


def ids(x):
    return sorted(e._id for e in ([x] if isinstance(x, Edge) else x))


@pytest.fixture(scope="module")
def s():
    return session(SAMPLE)


def test_undirected_forms_match_and(s):
    for a, b in [("(dept == 'dept1')", "(dept == 'dept6')"), ("(dept == 'dept9')", "(dept == 'dept9')")]:
        want = ids(val(s, f"({a} - {b}) & (freq > 100)"))
        assert want and ids(val(s, f"{a} -(freq > 100)- {b}")) == want
        assert ids(val(s, f"{a} <-(freq > 100)-> {b}")) == want
        assert ids(val(s, f"{a} -(freq > 100)? {b}")) == ids(val(s, f"({a} ? {b}) & (freq > 100)"))
    assert len(val(s, "(dept == 'dept1') -(freq > 1000)- (dept == 'dept6')")) == 0


def test_single_pair_gives_an_edge(s):
    s.run("e__ = [x for x in g.edges if x.freq > 100][0]")
    e = s.ns["e__"]
    assert val(s, "e__.node1 -(freq > 100)- e__.node2") is e
    assert val(s, "e__.node1 -(freq < 100)- e__.node2") == GSet()
    assert val(s, "e__.node1 -[e__]- e__.node2") is e                 # any edge collection, not only queries


def test_directed(tmp_path):
    p = tmp_path / "d.gdf"
    p.write_text(DIRECTED)
    d = session(p)
    assert ids(val(d, "a -(freq > 100)-> b")) == ids(val(d, "a -> b"))
    assert val(d, "b -(freq > 100)-> a") == GSet()
    assert ids(val(d, "b <-(freq > 100)- a")) == ids(val(d, "b <- a"))
    assert ids(val(d, "(dept == 'x') -(freq > 100)-> (dept == 'y')")) == ids(val(d, "a -> c"))
    assert ids(val(d, "(dept == 'x') -(freq > 100)- (dept == 'y')")) == ids(val(d, "b - c"))
    assert ids(val(d, "(dept == 'x') -(freq > 100)? (dept == 'y')")) == ids(val(d, "(a -> c) | (b - c)"))


def test_errors(s):
    for code in ["v22 - (freq > 100)", "x__ = (dept == 'dept1') - (freq > 100)\nlen(x__)",
                 "(freq > 100) - (freq > 50)", "v22 -> (freq > 100)", "(freq > 100) <-> v22",
                 "v22 -(freq > 100)- (freq > 50)", "v22 +> (freq > 100)", "v22 -(freq > 100)/> v44"]:
        assert "edge" in err(s, code), code
    assert ids(val(s, "v22 - v44")) == ids(val(s, "v22 <-> v44"))        # nodes: as before
