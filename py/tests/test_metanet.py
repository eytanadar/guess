import numpy as np

from guess import Session
from tests.test_gython import Recorder
from tests.test_persist import roundtrip


def _s(code=""):
    s = Session(Recorder())
    if code:
        assert s.run(code), s.ns.get("__err")
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.ns.get("__err")
    return s.ns["__v"]


def tiny():
    """Agents a1, a2; tasks t1, t2; knowledge k1. a1-t1, a1-t2, a2-t2; t1-k1, t2-k1."""
    s = _s("addNodeField('nodeclass', VARCHAR, None)")
    for n, c in [("a1", "agent"), ("a2", "agent"), ("t1", "task"), ("t2", "task"), ("k1", "knowledge")]:
        assert s.run(f"addNode({n!r}).nodeclass = {c!r}")
    for a, b in [("a1", "t1"), ("a1", "t2"), ("a2", "t2"), ("t1", "k1"), ("t2", "k1")]:
        assert s.run(f"addEdge({a}, {b})")
    return s


def test_overview_of_the_sample():
    s = _s("makeSample('org')")
    ov = val(s, "metaNetwork()")
    assert ov["classes"] == {"agent": 12, "knowledge": 8, "resource": 5, "task": 6}
    got = {(b["rows"], b["cols"]): (b["ties"], b["density"]) for b in ov["blocks"]}
    assert got[("agent", "agent")] == (18, round(18 / 66, 4))
    assert got[("agent", "task")] == (15, round(15 / 72, 4))
    assert got[("agent", "knowledge")] == (24, 0.25)
    assert got[("agent", "resource")] == (6, 0.1)
    assert got[("knowledge", "task")] == (12, 0.25)
    assert got[("resource", "task")] == (6, 0.2)
    assert got[("task", "task")] == (5, round(5 / 15, 4))


def test_meta_matrix_shapes_and_values():
    s = _s("makeSample('org')")
    M, A, T = val(s, "metaMatrix('agent', 'task')")
    assert M.shape == (12, 6) and len(A) == 12 and len(T) == 6
    assert M.sum() == 15 and (M.sum(axis=1) >= 1).all()
    assert M[[a.name for a in A].index("Ann"), [t.name for t in T].index("plan")] == 1
    MT, T2, A2 = val(s, "metaMatrix('task', 'agent')")
    assert np.array_equal(MT, M.T)                                   # undirected ties count both ways
    AA, _, _ = val(s, "metaMatrix('agent', 'agent')")
    assert np.array_equal(AA, AA.T) and AA.sum() == 36
    from guess.metanet import blocks
    B, N = blocks(s)
    assert B["AT"].shape == (12, 6) and B["TK"].shape == (6, 8) and B["AR"].sum() == 6 and len(N["K"]) == 8


def test_compose_products_rerun_and_undo():
    s = tiny()
    edges = val(s, "composeNetworks('agent', 'task', 'knowledge')")
    w = {(e.node1.name, e.node2.name): e.weight for e in edges}
    assert w == {("a1", "k1"): 2.0, ("a2", "k1"): 1.0}                # a1 reaches k1 through two tasks
    assert edges[0].relation == "derived:agent-task-knowledge"
    n = len(s.graph._edges)
    val(s, "composeNetworks('agent', 'task', 'knowledge', weight='binary')")
    assert len(s.graph._edges) == n                                  # replaced, not duplicated
    assert {e.weight for e in s.graph._edges_list() if e.relation} == {1.0}
    # derived ties don't feed later blocks
    assert val(s, "metaMatrix('agent', 'knowledge')")[0].sum() == 0
    assert val(s, "metaMatrix('agent', 'knowledge', relation='derived:agent-task-knowledge')")[0].sum() == 2
    s.undo()
    s.undo()
    assert len(s.graph._edges) == 5
    shared = val(s, "composeNetworks('agent', 'task', 'agent')")
    assert [(e.node1.name, e.node2.name, e.weight) for e in shared] == [("a1", "a2", 1.0)]


def test_compose_in_a_new_tab():
    s = tiny()
    val(s, "composeNetworks('agent', 'task', 'knowledge', tab=true, name='ak')")
    assert s.workspaces["current"] == "ak"
    assert sorted(s.graph._nodes) == ["a1", "a2", "k1"] and len(s.graph._edges) == 2
    assert "main" in s.workspaces["stored"]


def test_add_two_mode_merges(tmp_path):
    s = tiny()
    csv = tmp_path / "know.csv"
    csv.write_text("who,skill\na1,k1\na2,python\nnewbie,python\n")
    assert s.run(f"addTwoMode({str(csv)!r}, 'who', 'skill', classes=('agent', 'knowledge'), relation='knows')")
    g = s.graph
    assert len(g._nodes) == 7 and g._nodes["python"].nodeclass == "knowledge" and g._nodes["newbie"].nodeclass == "agent"
    M, A, K = val(s, "metaMatrix('agent', 'knowledge', relation='knows')")
    assert M.shape == (3, 2) and M.sum() == 3
    assert M[[a.name for a in A].index("a1"), [k.name for k in K].index("k1")] == 1


def test_free_class_values_and_persistence():
    s = _s("addNodeField('kind2', VARCHAR, None)")
    for n, c in [("x", "squad"), ("y", "squad"), ("z", "mission")]:
        assert s.run(f"addNode({n!r}).kind2 = {c!r}")
    assert s.run("addEdge(x, z)\naddEdge(y, z)\naddEdge(x, y)")
    ov = val(s, "metaNetwork(kind2)")
    assert ov["classes"] == {"mission": 1, "squad": 2}
    assert val(s, "metaMatrix('squad', 'mission')")[0].tolist() == [[1.0], [1.0]]
    assert s.run("metaStyle()\nmetaLayout()")
    t = roundtrip(s)
    assert t.view.meta == "kind2"
    assert val(t, "metaMatrix('squad', 'squad')")[0].sum() == 2
    s.undo(); s.undo()                       # back past metaNetwork(kind2)
    assert s.view.meta is None
