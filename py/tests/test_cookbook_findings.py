"""Gaps the Organizations and Social Media cookbooks ran into: a CSV `type`
column of data, cascades along given sources, showTime on an edge field,
relation= by block, mixingMatrix direction, and field[element or set]."""
from tests.test_linked_output import SAMPLE, _s as session


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def test_a_type_column_of_data_is_kept_and_one_of_directions_still_directs(tmp_path):
    s, p = session(), tmp_path / "e.csv"
    p.write_text("source,target,type\na,b,reply\nb,c,repost\n")
    ok(s, f"makeFromCSV({str(p)!r})\n__t = sorted(e.type for e in g.edges)")
    assert s.ns["__t"] == ["reply", "repost"]
    p.write_text("source,target,type\na,b,directed\nb,c,undirected\n")
    ok(s, f"makeFromCSV({str(p)!r})\n__d = sorted(e._directed for e in g.edges)")
    assert s.ns["__d"] == [False, True]


def test_cascades_along_given_sources_mark_their_edges(tmp_path):
    s, p = session(), tmp_path / "e.csv"
    p.write_text("Source,Target\nb,a\nc,b\nd,a\n")          # reposter -> author: against the spread
    ok(s, f"makeFromCSV({str(p)!r}, directed=true)\n"
          "cs = cascadesFromEvents([('m', a, 0, None), ('m', b, 1, a), ('m', c, 2, b), ('m', d, 3, a)], 10, show=False)\n"
          "__e = sorted((e.node1.name, e.node2.name) for e in g.edges if e.cascade_edge == 0)")
    assert s.ns["__e"] == [("b", "a"), ("c", "b"), ("d", "a")]
    assert len(s.ns["cs"][0]) == 7                          # 4 nodes and the 3 edges it traveled


def test_show_time_on_an_edge_field_shows_only_nodes_with_an_edge_shown():
    s = session()
    ok(s, f"makeFromGDF({str(SAMPLE)!r})\naddEdgeField('day', INTEGER, 9)\n"
          "for e in v1.edges: e.day = 1\nshowTime(1, day)\n"
          "__v = sorted(n.name for n in g.nodes if n.visible)")
    assert "v1" in s.ns["__v"] and len(s.ns["__v"]) == len(s.ns["v1"].getNeighbors()) + 1


def test_relation_by_block_filters_only_the_blocks_named():
    s = session()
    ok(s, 'makeSample("org")\naddEdgeField("relation", VARCHAR, "work")\n'
          'for e in g.edges:\n'
          '    if e.node1.nodeclass == "agent" and e.node2.nodeclass == "agent":\n'
          '        e.relation = "advice" if e.node1.name < "F" else "friends"\n'
          '__all = len(potentialErrors())\n__one = len(potentialErrors(relation="advice") or [])\n'
          '__aa = len(potentialErrors(relation={"AA": "advice"}))')
    assert s.ns["__one"] == 0                    # "advice" everywhere drops the task ties too
    assert s.ns["__aa"] > s.ns["__all"]          # advice only between agents: more pairs unlinked
    assert not s.run('potentialErrors(relation={"XX": "a"})') and "by block" in str(s.rec.of("error")[-1])


def test_mixing_matrix_counts_directed_edges_from_source_to_target(tmp_path):
    s, p = session(), tmp_path / "e.csv"
    p.write_text("Source,Target\na,b\na,c\n")
    ok(s, f"makeFromCSV({str(p)!r}, directed=true)\naddNodeField('lvl', VARCHAR, 'low')\na.lvl = 'high'\n"
          "__m = mixingMatrix(lvl, show=false)")
    assert s.ns["__m"] == {"high": {"low": 2}}


def test_a_field_indexed_by_an_element_or_a_set_gives_its_values():
    s = session()
    ok(s, f"makeFromGDF({str(SAMPLE)!r})\n__a = degree[v1]\n__b = degree[dept == 'dept1']\n"
          "__c = [n.degree for n in (dept == 'dept1')]")
    assert s.ns["__a"] == s.ns["v1"].degree
    assert s.ns["__b"] == s.ns["__c"] and len(s.ns["__b"]) > 1
