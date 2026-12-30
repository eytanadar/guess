"""Pajek networks, projects (.paj), partitions (.clu) and vectors (.vec)."""
import pytest

from tests.test_phase1 import session_with
from tests.test_small_batch import _s, ev

PROJECT = """% a Pajek project
*Network first
*Vertices 3
1 "a" 0.1 0.2 0.5 [5-10,12-14]
2 "b" [1-3,7]
3 "e" 0.3 0.4 0.0 [4-*]
*Arcs :1 "friend"
1 2 2
*Arcs :2 "boss"
2 3
3: 1 3 4
*Edges
1 3 1 [6-8]
*Network second
*Vertices 2
*Edges
1 2
*Partition groups.clu
*Vertices 3
1
0
2
*Vector size
*Vertices 3
0.5
1.5
2
*Partition wrong
*Vertices 2
1
1
"""


def test_project_partitions_vectors_relations_time(tmp_path):
    s = session_with(tmp_path, "p.paj", PROJECT, "makeFromPajek")
    assert ev(s, "len(g.nodes)") == 3 and ev(s, "pajek1.label") == "a"
    assert [ev(s, f"pajek{i}.groups") for i in (1, 2, 3)] == [1, 0, 2]
    assert s.graph.node_schema["groups"].type == "INTEGER"
    assert [ev(s, f"pajek{i}.size") for i in (1, 2, 3)] == [0.5, 1.5, 2.0]
    assert "wrong" not in s.graph.node_schema               # 2 values for 3 vertices
    assert ev(s, "(pajek1->pajek2).relation") == "friend" and ev(s, "(pajek1->pajek2).weight") == 2
    assert ev(s, "(pajek2->pajek3).relation") == "boss"
    assert ev(s, "(pajek1->pajek3).relation") == "3" and ev(s, "(pajek1->pajek3).weight") == 4
    assert ev(s, "getRange(pajek1)") == "5-10,12-14" and ev(s, "getRange(pajek3)") == "4-inf"
    assert ev(s, "getRange(pajek1<->pajek3)") == "6-8"
    assert s.run("showTime(2)") and not ev(s, "pajek1.visible") and ev(s, "pajek2.visible")
    assert ev(s, "pajek1.x") == pytest.approx(100)


def test_project_network_choice(tmp_path):
    s = session_with(tmp_path, "p.paj", PROJECT, "makeFromPajek")
    assert s.run(f"makeFromPajek({str(tmp_path / 'p.paj')!r}, network='second')")
    assert ev(s, "len(g.nodes)") == 2 and ev(s, "len(g.edges)") == 1
    assert "groups" not in s.graph.node_schema
    assert s.run(f"makeFromPajek({str(tmp_path / 'p.paj')!r}, network=2)") and ev(s, "len(g.nodes)") == 2
    assert not s.run(f"makeFromPajek({str(tmp_path / 'p.paj')!r}, network=5)")


def test_two_mode_lists_and_matrix(tmp_path):
    two = "*Vertices 5 2\n*Edgeslist\n1 3 4\n2 4 5\n"
    s = session_with(tmp_path, "t.net", two, "makeFromPajek")
    assert [ev(s, f"pajek{i}.kind") for i in range(1, 6)] == [1, 1, 2, 2, 2]
    assert ev(s, "len(g.edges)") == 4 and ev(s, "pajek1<->pajek3") is not None
    assert s.run("project(kind, 1)") and ev(s, "len(g.nodes)") == 2
    mat = "*Vertices 3\n*Matrix\n0 1 0\n0 0 2.5\n1 0 0\n"
    s = session_with(tmp_path, "m.net", mat, "makeFromPajek")
    assert ev(s, "len(g.edges)") == 3 and ev(s, "(pajek2->pajek3).weight") == 2.5
    s = session_with(tmp_path, "b.net", "*Vertices 3 1\n*Matrix\n1 0\n", "makeFromPajek")
    assert ev(s, "len(g.edges)") == 1 and ev(s, "pajek1<->pajek2") is not None
    s = session_with(tmp_path, "a.net", "*Vertices 3\n*Arcslist :1 likes\n1 2 3\n", "makeFromPajek")
    assert ev(s, "(pajek1->pajek3).relation") == "likes"


def test_roundtrip(tmp_path):
    s = _s()
    assert s.run("addEdge(v1, v2).weight = 3.5\naddRange(v1, '2-4')"), s.rec.of("error")
    before = {(e._n1.label or e._n1._name, e._n2.label or e._n2._name, e._directed, e.weight)
              for e in s.graph._edges_list()}
    out = tmp_path / "g.net"
    assert s.run(f"exportPajek({str(out)!r})"), s.rec.of("error")
    assert s.rec.of("download")[-1]["name"] == "g.net"
    n = ev(s, "len(g.nodes)")
    s.run(f"makeFromPajek({str(out)!r})")
    assert ev(s, "len(g.nodes)") == n
    after = {(e._n1.label, e._n2.label, e._directed, e.weight) for e in s.graph._edges_list()}
    assert after == before
    assert ev(s, "getRange(pajek1)") == "2-4"


def test_project_and_value_files_roundtrip(tmp_path):
    s = _s()
    assert s.run("Node.rank = 0.0\nfor n in g.nodes: n.rank = n.x / 10"), s.rec.of("error")
    depts = {n.label or n._name: n.dept for n in s.graph._nodes_list()}
    out = tmp_path / "g.paj"
    assert s.run(f"exportPajek({str(out)!r}, partitions=dept, vectors=[rank])"), s.rec.of("error")
    assert s.run(f"exportPartition(dept, {str(tmp_path / 'd.clu')!r})")
    assert s.run(f"exportVector('rank', {str(tmp_path / 'r.vec')!r})")
    assert not s.run("exportVector(dept)")                   # text isn't a vector
    s.run(f"makeFromPajek({str(out)!r})")
    codes = {d: i for i, d in enumerate(sorted(set(depts.values())), 1)}
    assert all(n.dept == codes[depts[n.label]] for n in s.graph._nodes_list())
    assert s.run(f"readPartition({str(tmp_path / 'd.clu')!r}, 'dept2')\nreadVector({str(tmp_path / 'r.vec')!r})")
    assert all(n.dept2 == n.dept and n.r == pytest.approx(n.rank, abs=1e-3) for n in s.graph._nodes_list())
    (tmp_path / "short.clu").write_text("*Vertices 2\n1\n2\n")
    assert not s.run(f"readPartition({str(tmp_path / 'short.clu')!r})")


def test_partitions_color_as_classes_and_stay_so_after_reload(tmp_path):
    from tests.test_persist import roundtrip
    from tests.test_gython import Recorder
    from guess import Session
    (tmp_path / "p.paj").write_text("*Vertices 4\n*Edges\n1 2\n3 4\n*Partition frag\n*Vertices 4\n1\n2\n3\n4\n")
    (tmp_path / "q.clu").write_text("*Vertices 4\n4\n3\n2\n1\n")
    s = Session(Recorder())
    assert s.run(f"makeFromPajek({str(tmp_path / 'p.paj')!r})\nreadPartition({str(tmp_path / 'q.clu')!r})")
    distinct = set(s.ns["distinctColors"](4))
    colors = lambda: {n.color for n in s.graph._nodes_list()}
    for f in ("frag", "q"):
        assert s.run(f"{f} >> color") and colors() == distinct
    # any numeric field, on request
    assert s.run("addNodeField('score', INTEGER, 0)\nfor i, n in enumerate(g.nodes): n.score = i * 10\nscore >> color")
    assert colors() != distinct
    assert s.run("score >> color(palette='distinct')") and colors() == distinct
    assert s.run("colorize(score, 'distinct')") and colors() == distinct
    assert s.graph.node_schema["frag"].categorical and not getattr(s.graph.node_schema.get("vec", None), "categorical", False)
    t = roundtrip(s)
    assert t.graph.node_schema["frag"].categorical and t.graph.node_schema["q"].categorical
    assert t.run("addNodeField('partition', INTEGER, 0)\nfor i, n in enumerate(g.nodes): n.partition = i\npartition >> color")
    assert "gradient" not in str(t.rec.of("text")[-2:])


def test_pajek_file_with_a_byte_order_mark(tmp_path):
    # a BOM before *Vertices hid the vertex section: no labels, no coordinates, isolates lost
    p = tmp_path / "bom.net"
    p.write_text('\ufeff*Vertices 3\n 1 AAAS 0.1 0.3\n 2 abbe 0.5 0.2\n 3 lone 0.9 0.9\n*Edgeslist\n 1 2\n', encoding="utf-8")
    s = _s()
    s.run(f'makeFromPajek({str(p)!r})')
    assert ev(s, "len(g.nodes)") == 3
    assert ev(s, "sorted(n.label for n in g.nodes)") == ["AAAS", "abbe", "lone"]


def test_fresh_start_needs_execute_true():
    out = []
    from guess.session import Session
    s = Session(out.append)
    s.run("freshStart()")
    s.run("freshStart(execute=1)")
    assert not any(m.get("type") == "freshStart" for m in out)
    s.run("freshStart(execute=true)")
    assert any(m.get("type") == "freshStart" for m in out)


def test_free_memory_offered_after_replacing_a_big_graph_and_forgets_undo():
    from guess.session import Session
    out = []
    s = Session(out.append)
    s.FREE_OFFER_ELEMENTS = 50          # karate: 34 nodes + 78 edges
    s.current_cell = 1
    s.run('makeSample("karate")')
    s.current_cell = 2
    s.run('makeSample("florentine")')
    said = " ".join(str(m) for m in out)
    assert "undo is keeping the graph before this one (34 nodes, 78 edges)" in said and "freeMemory()" in said
    assert s.undo_stack
    s.run("freeMemory()")
    assert not s.undo_stack and not s.redo_stack
    assert ev(s, "len(g.nodes)") == 15
