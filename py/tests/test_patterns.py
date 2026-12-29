import pytest

from guess import Session
from guess.patterns import parse
from tests.test_gython import Recorder


def _s(edges=(), directed=False, code=None):
    s = Session(Recorder())
    for a, b in edges:
        for n in (a, b):
            if n not in s.graph._nodes:
                s.run(f"addNode({n!r})")
        s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")
    if code:
        assert s.run(code)
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}")
    return s.ns["__v"]


def names(seq):
    return sorted(x.name for x in seq if hasattr(x, "getNeighbors"))


def test_parse_ascii_patterns():
    assert parse("(a)-(b)") == (["a", "b"], [("a", "b", "any", "_e1")])
    assert parse("(a)-[r]->(b)<-(c)") == (["a", "b", "c"], [("a", "b", "out", "r"), ("b", "c", "in", "_e1")])
    n, r = parse("(a)--(), (a)-(c)")
    assert n == ["a", "_n1", "c"] and [x[:3] for x in r] == [("a", "_n1", "any"), ("a", "c", "any")]
    for bad in ("a-b", "(a)-", "(a)=(b)", ""):
        with pytest.raises(Exception):
            parse(bad)


SQUARE_AND_TAIL = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a"), ("a", "c"), ("d", "e")]


def test_neighbors_hops_via_and_direction():
    s = _s([("a", "b"), ("b", "c"), ("c", "d")])
    s.run("addEdgeField('w', INTEGER, 1); (c - d).w = 9")
    assert names(val(s, "a.neighbors()")) == ["b"]
    assert names(val(s, "a.neighbors(hops=2)")) == ["b", "c"]
    assert names(val(s, "a.neighbors(hops=None)")) == ["b", "c", "d"]
    assert names(val(s, "b.neighbors(hops=None, via=w > 5)")) == []
    assert names(val(s, "c.neighbors(hops=None, via=w > 5)")) == ["d"]
    assert names(val(s, "(a - b).neighbors(keep=true)")) == ["a", "b", "c"]     # from an edge's ends
    d = _s([("p", "q"), ("q", "r")], directed=True)
    assert names(val(d, "q.neighbors(direction='out')")) == ["r"]
    assert names(val(d, "q.neighbors(direction='in')")) == ["p"]
    assert not s.run("a.neighbors(hops=0)")


def test_match_triangles_roles_and_without():
    s = _s(SQUARE_AND_TAIL)
    assert len(val(s, "match('(a)-(b)-(c)-(a)')")) == 2              # abc and acd, each once
    m = val(s, "match('(x)-[r]-(y)', x=a)")
    assert names(m.y) == ["b", "c", "d"] and len(m.r) == 3
    assert m[0].x.name == "a"
    # open triads: paths x-y-z with no x-z edge
    o = val(s, "match('(x)-(y)-(z)', without='(x)-(z)')")
    assert all(not any({e.node1, e.node2} == {r.x, r.z} for e in s.graph._edges_list()) for r in o)
    assert len(o) == 4      # 10 two-step paths, 6 of them closed by the two triangles
    assert not s.run("match('(x)-(y)', nope=a)")
    assert not s.run("match('(x)-(y)', without='(x)-(q)')")


def test_match_conditions_on_nodes_and_edges():
    s = _s(SQUARE_AND_TAIL, code="addNodeField('kind', VARCHAR, 'p'); e.kind = 'q'; "
                                 "addEdgeField('w', INTEGER, 1); (d - e).w = 5")
    m = val(s, "match('(x)-[r]-(y)', y=kind == 'q', r=w > 3)")
    assert len(m) == 1 and m[0].x.name == "d" and m[0].r.w == 5
    assert len(val(s, "match('(x)-[r]-(y)', y=kind == 'q', r=w > 9)")) == 0
    s.run("m = match('(x)-(y)', x=e)")
    s.run("m.y.color = red")
    assert val(s, "d.color") == "red"


def test_match_direction():
    s = _s([("a", "b"), ("b", "c")], directed=True)
    assert [(r.x.name, r.y.name) for r in val(s, "match('(x)->(y)')")] == [("a", "b"), ("b", "c")]
    assert [(r.x.name, r.y.name) for r in val(s, "match('(x)<-(y)', x=b)")] == [("b", "a")]
    assert len(val(s, "match('(x)->(y)->(z)')")) == 1


def test_count_pattern():
    s = _s(SQUARE_AND_TAIL)
    s.run("countPattern('(n)-(a)-(b)-(n)', name='tri')")
    assert {n: val(s, f"{n}.tri") for n in "abcde"} == {"a": 2, "b": 1, "c": 2, "d": 1, "e": 0}
    s.run("countPattern('(n)-(m)', m=(a, c))")
    assert val(s, "b.pattern_count") == 2 and val(s, "e.pattern_count") == 0


def test_paths_shortest_length_k_via_avoid():
    s = _s(SQUARE_AND_TAIL)
    ps = val(s, "paths(b, e)")
    assert sorted(tuple(x.name for x in p if hasattr(x, "getNeighbors")) for p in ps) == [("b", "a", "d", "e"),
                                                                                       ("b", "c", "d", "e")]
    assert [p.length for p in ps] == [3, 3]
    assert [p.length for p in val(s, "paths(b, e, avoid=a)")] == [3]
    three = val(s, "paths(b, e, length=(3, 4))")
    assert sorted(p.length for p in three) == [3, 3, 4, 4]
    assert [p.length for p in val(s, "paths(b, e, k=3)")] == [3, 3, 4]
    s.run("addEdgeField('w', INTEGER, 1); (a - d).w = 10")
    assert [p.cost for p in val(s, "paths(b, e, weight=w)")] == [3.0]
    assert len(val(s, "paths(b, e, via=w < 5)")) == 1
    assert len(val(s, "paths(b, length=1)")) == 2
    s.run("paths(b, e).color = red")
    assert val(s, "e.color") == "red"
    assert val(s, "paths(b, e).shortest()")[0].length == 3
    assert not s.run("paths(b)")
    assert len(val(_s([("a", "b"), ("c", "d")]), "paths(a, d)")) == 0


def test_paths_direction():
    s = _s([("a", "b"), ("c", "b")], directed=True)
    assert len(val(s, "paths(a, c)")) == 0          # follows the arrows, as networkx
    assert len(val(s, "paths(a, c, direction='both')")) == 1
