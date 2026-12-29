"""+> <+ <+> add edges, /> </ </> remove what -> <- <-> find (docs/EDGE_OPERATORS_PLAN.md)."""
import pytest

from guess import Session, livecell
from guess.compiler import edits_graph, to_python
from guess.model import Edge, GSet

GDF = """\
nodedef> name,dept VARCHAR(32)
a,x
b,x
c,y
d,y
edgedef> node1,node2,directed BOOLEAN
a,b,false
a,c,true
"""


@pytest.fixture
def s(tmp_path):
    msgs = []
    sess = Session(msgs.append)
    p = tmp_path / "g.gdf"
    p.write_text(GDF)
    assert sess.run(f"makeFromGDF({str(p)!r})")
    sess.msgs = msgs
    return sess


def ok(s, code):
    s.msgs.clear()
    assert s.run(code), [m for m in s.msgs if m["type"] == "error"]
    return "".join(m.get("text", "") for m in s.msgs if m["type"] == "text")


def m(s):
    return len(s.graph.edges)


def test_parsing():
    assert "add_dir" in to_python("a +> b") and "add_rdir" in to_python("a <+ b") and "add_bi" in to_python("a <+> b")
    assert "rm_dir" in to_python("a /> b") and "rm_rdir" in to_python("a </ b") and "rm_bi" in to_python("a </> b")
    assert "__gop__" not in to_python("x <+ 1") and "x < +1" in to_python("x <+ 1")      # a comparison
    with pytest.raises(SyntaxError):
        to_python("x</2")                                                                 # as before
    assert "__gop__" not in to_python("t = 'a +> b </> c'  # a </ b")                     # strings, comments
    assert "add_dir" in to_python("[e.weight for e in (a +> b)]")
    assert to_python("x = (a +> b) | (a </> c)").count("__gop__") == 2
    assert edits_graph("a <+> b") and edits_graph("(dept == 'x') /> c") and not edits_graph("a <-> b")
    assert not edits_graph("x <+ 1") and not edits_graph("'a +> b'")


def test_add_nodes_directed_and_undirected(s):
    n = m(s)
    ok(s, "e1 = a +> d\ne2 = a <+ d\ne3 = a <+> d")
    e1, e2, e3 = (s.ns[k] for k in ("e1", "e2", "e3"))
    assert isinstance(e1, Edge) and (e1.node1.name, e1.node2.name, e1.directed) == ("a", "d", True)
    assert (e2.node1.name, e2.node2.name, e2.directed) == ("d", "a", True)
    assert not e3.directed and m(s) == n + 3
    assert s.run("assert (a -> d) is e1 and (a <- d) is e2 and (a <-> d) is e3")
    ok(s, "(a +> d).weight = 3")                          # repeated adds: parallel edges
    ok(s, "r = a -> d")
    assert m(s) == n + 4 and len(s.ns["r"]) == 2


def test_sets_every_pair_with_count_note(s):
    n = m(s)
    out = ok(s, "new = (dept == 'x') +> (dept == 'y')")
    assert "added 4 edges" in out and m(s) == n + 4
    new = s.ns["new"]
    assert isinstance(new, GSet) and all(e.directed for e in new)
    out = ok(s, "both = (dept == 'x') <+> g.nodes")     # no self-loops, one edge per pair
    assert "added 5 edges" in out
    out = ok(s, "gone = (dept == 'x') /> (dept == 'y')")
    assert "removed 5 edges" in out and len(s.ns["gone"]) == 5    # a->c was there before
    ok(s, "add(gone)")
    assert m(s) == n + 4 + 5


def test_remove_matches_the_query(s):
    ok(s, "e = a </> b")
    assert isinstance(s.ns["e"], Edge) and m(s) == 1
    ok(s, "r = a </> c")                        # a->c is directed: <-> doesn't find it
    assert s.ns["r"] == [] and m(s) == 1
    ok(s, "r = c </ a")                         # c <- a is the edge a->c
    assert m(s) == 0


def test_one_undo_step(s):
    n = m(s)
    ok(s, "(dept == 'x') <+> (dept == 'y')\nb </> a")
    assert m(s) == n + 4 - 1
    ok(s, "undo()")
    assert m(s) == n and s.run("assert (a <-> b)")


def test_not_nodes(s):
    s.msgs.clear()
    s.ns["k"] = 2
    assert not s.run("a <+ k")
    assert "x < +y" in " ".join(m.get("text", "") for m in s.msgs if m["type"] == "error")


def test_hover_and_peek_never_run_them(s):
    n = m(s)
    for expr in ["a <+> b", "a +> b", "a <+ b", "(a </> b)", "a /> c", "c </ a", "[a <+> b]"]:
        assert s.peek(expr) is None
        assert s._plain_eval(expr) == (False, None)
        r = s.table_query(expr, "e", full=True)
        assert r is None or "error" in r
    assert m(s) == n
    assert s.peek("c <- a") is not None                        # queries still peek


def test_live_spots_skip_their_angle_brackets(s):
    for code in ["x = a <+> b", "x = a </ b", "x = a +> b", "x = a /> b"]:
        assert not [p for p in livecell.spots(s, code) if p.get("kind") == "op"], code
    assert [p for p in livecell.spots(s, "x = degree < 2")]


def test_set_several_fields(s):
    n = m(s)
    ok(s, "Edge.cited = false")
    ok(s, "e = (a +> d).set(cited=true, weight=2.5, color=red)")
    e = s.ns["e"]
    assert isinstance(e, Edge) and e.cited is True and e.weight == 2.5 and e.color == "red"
    ok(s, "(dept == 'x').set(color=blue, size=3)")
    assert all(x.color == "blue" and x.width == 3 for x in s.graph.nodes if x.dept == "x")
    assert not s.run("a.set(colr=1)")                       # a near-typo of a field is refused; a new name makes a field
    assert not s.run("a.set(color='not a color at all')")
    ok(s, "undo()")
    ok(s, "undo()")                                         # the add and its .set were one step
    assert m(s) == n and s.run("assert not (a -> d)")


def test_a_field_called_set_is_noted(s):
    out = ok(s, "Node.set = 0")
    assert "hidden by the method .set()" in out
