"""Bugs found checking the CNET 5052 course: g.nodes lookups, shortestPath over
parallel edges, quoted space-separated tables, src/dst headers, binary files and
folders in makeFromFile, and the signed Laplacian."""
import time

from guess import Session
from tests.test_gython import Recorder


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def run(s, code):
    s.rec.msgs.clear()
    assert s.run(code), s.rec.of("error")


def fails(s, code):
    s.rec.msgs.clear()
    assert not s.run(code)
    return str(s.rec.of("error"))


def test_g_nodes_is_shared_until_the_graph_changes():
    s = _s()
    run(s, "makeSimpleRandom(20000, 20000)")
    g = s.graph
    last = list(g._nodes)[-1]
    t = time.perf_counter()
    for _ in range(500):
        g.nodes[last]
    assert time.perf_counter() - t < 0.1                 # was ~130 us per lookup
    a = g.nodes
    assert a is g.nodes and g.edges is g.edges
    run(s, 'addNode("zz")')
    assert g.nodes is not a and g.nodes["zz"]._name == "zz" and len(g.nodes) == 20001
    b = g.nodes
    b.sort(key=lambda n: -n._id)                          # changing it in place detaches it
    assert g.nodes is not b and g.nodes[0]._name != "zz"
    g.nodes.grouplabel = "core"
    assert g.nodes.grouplabel is None
    run(s, 'remove(g.nodes["zz"])')
    assert len(g.nodes) == 20000 and "no node called" in fails(s, 'g.nodes["zz"]')


def test_shortest_path_takes_the_shortest_parallel_edge():
    s = _s()
    run(s, """for nm in 'abc': addNode(nm)
addEdgeField('km', DOUBLE, 1.0)
for p, q, k in [(a, b, 1.0), (a, b, 0.2), (b, c, 2.0), (a, c, 2.3)]:
    e = addEdge(p, q); e.km = k
p = shortestPath(a, c, weight=km)""")
    p = s.ns["p"]
    assert [x._name for x in p[::2]] == ["a", "b", "c"] and [e.km for e in p[1::2]] == [0.2, 2.0]


def test_quoted_space_table_and_src_dst_header(tmp_path):
    s = _s()
    f = tmp_path / "airports.txt"
    f.write_text('"Airport ID" "Name" "Country"\n1 "Goroka" "Papua New Guinea"\n3 "Mount Hagen" "Papua New Guinea"\n')
    run(s, f'makeFromCSV("{f}", id="Airport ID")')
    n = s.graph._nodes["3"]
    assert (n.Name, n.Country) == ("Mount Hagen", "Papua New Guinea")
    e = tmp_path / "e.csv"
    e.write_text("src,dst,weight\na,b,1.0\nb,c,2.5\n")
    run(s, f'makeFromCSV("{e}")')
    assert sorted(s.graph._nodes) == ["a", "b", "c"] and sorted(x.weight for x in s.graph.edges) == [1.0, 2.5]


def test_make_from_file_refuses_binary_files_and_folders(tmp_path):
    s = _s()
    shp = tmp_path / "tracts.shp"
    shp.write_bytes(b"\x00\x00\x27\x0a" + bytes(range(256)) * 4)
    assert "shapefile" in fails(s, f'makeFromFile("{shp}")')
    assert "is a folder" in fails(s, f'makeFromFile("{tmp_path}")')


def test_signed_laplacian_is_zero_on_a_balanced_network():
    s = _s()
    run(s, """for nm in 'abcd': addNode(nm)
addEdgeField('sign', INT, 1)
for p, q, sg in [(a, b, 1), (c, d, 1), (a, c, -1), (b, d, -1), (a, d, -1)]:
    e = addEdge(p, q); e.sign = sg
bal = spectrum(weight=sign)[0]
e = addEdge(b, c); e.sign = 1
unbal = spectrum(weight=sign)[0]""")
    assert s.ns["bal"] == 0.0 and s.ns["unbal"] > 0.5
