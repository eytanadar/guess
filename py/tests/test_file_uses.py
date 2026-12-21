"""Pajek permutations and clusters, NetDraw VNA, Tulip TLP, and what a dropped
file could be for (fileuses: the page's drop handler asks it)."""
from guess.fileuses import uses
from tests.test_linked_output import _s


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def val(s, expr):
    ok(s, f"__v = {expr}")
    return s.ns["__v"]


TRI = '*Vertices 3\n1 "a"\n2 "b"\n3 "c"\n*Edges\n1 2\n2 3\n'


def tri(s, tmp_path):
    (tmp_path / "tri.net").write_text(TRI)
    ok(s, f"makeFromPajek({str(tmp_path / 'tri.net')!r})")


def test_permutation_and_cluster(tmp_path):
    s = _s()
    tri(s, tmp_path)
    (tmp_path / "order.per").write_text("*Vertices 3\n3\n1\n2\n")
    (tmp_path / "core.cls").write_text("2\n3\n")
    ok(s, f"readPermutation({str(tmp_path / 'order.per')!r})\nc = readCluster({str(tmp_path / 'core.cls')!r})")
    assert val(s, "[n.order for n in sortBy(g.nodes, Node.name)]") == [3, 1, 2]
    assert val(s, "sorted(n.label for n in c)") == ["b", "c"]
    assert val(s, "[n.core for n in sortBy(g.nodes, Node.name)]") == [False, True, True]
    (tmp_path / "g2.clu").write_text("*Vertices 3\n1\n1\n2\n")
    ok(s, f"makeFromFile({str(tmp_path / 'g2.clu')!r})")             # typed: the same as a drop
    assert val(s, "[n.g2 for n in sortBy(g.nodes, Node.name)]") == [1, 1, 2]
    (tmp_path / "bad.per").write_text("1\n1\n2\n")
    assert not s.run(f"readPermutation({str(tmp_path / 'bad.per')!r})")


def test_project_reads_permutations_and_clusters(tmp_path):
    s = _s()
    (tmp_path / "p.paj").write_text("*Network tri\n" + TRI + "*Permutation order.per\n*Vertices 3\n2\n3\n1\n"
                                    "*Cluster hub.cls\n*Vertices 1\n2\n")
    ok(s, f"makeFromPajek({str(tmp_path / 'p.paj')!r})")
    assert val(s, "[(n.order, n.hub) for n in sortBy(g.nodes, Node.name)]") == [(2, False), (3, True), (1, False)]


def test_vna(tmp_path):
    s = _s()
    (tmp_path / "n.vna").write_text(
        "*Node data\nID gender age\nann F 30\nbob M 41\ncal \"F\" 25\n"
        "*Node properties\nID x y color shape size shortlabel active\nann 10 20 255 1 7 Ann TRUE\n"
        "*Tie data\nfrom to friend advice\nann bob 1 0\nbob cal 0 0\ncal ann 2 1\n")
    ok(s, f"makeFromVNA({str(tmp_path / 'n.vna')!r})")
    assert val(s, "len(g.nodes), len(g.edges)") == (3, 2)                 # bob -> cal: no relation, no tie
    assert val(s, "ann.age, ann.gender, ann.label, ann.x, ann.y") == (30, "F", "Ann", 10.0, 20.0)
    assert val(s, "ann.color") in ("255,0,0", "255,0,0,255", (255, 0, 0, 255))   # 255 is red in BGR
    assert val(s, "[(e.friend, e.advice) for e in g.edges if e.node1.name == 'cal']") == [(2, 1)]


def test_tlp(tmp_path):
    s = _s()
    (tmp_path / "g.tlp").write_text('''(tlp "2.3"
(date "21-12-2026")
(nb_nodes 3)
;(nodes 0..2)
(nodes 0..2)
(edge 0 0 1)
(edge 1 1 2)
(cluster 1 "left"
 (nodes 0 1)
 (edges 0)
)
(property 0 string "viewLabel"
 (default "" "")
 (node 0 "zero")
 (node 2 "two \\"quoted\\"")
)
(property 0 layout "viewLayout"
 (default "(0,0,0)" "()")
 (node 1 "(2,3,0)")
)
(property 0 color "viewColor"
 (default "(255,95,95,255)" "(180,180,180,255)")
 (node 2 "(0,0,255,255)")
)
(property 0 double "score"
 (default "0" "0")
 (node 1 "1.5")
)
(property 0 int "viewShape"
 (default "18" "0")
)
)''')
    ok(s, f"makeFromTLP({str(tmp_path / 'g.tlp')!r})")
    assert val(s, "len(g.nodes), len(g.edges)") == (3, 2)
    assert val(s, "[n.label for n in sortBy(g.nodes, Node.name)]") == ["zero", "1", 'two "quoted"']
    assert val(s, "n1.x, n1.y, n1.score, n0.subgraph, n2.subgraph") == (100.0, -150.0, 1.5, "left", None)
    assert val(s, "'viewShape' in g.node_schema") is False
    (tmp_path / "cut.tlp").write_text('(tlp "2.3" (nodes 0..2)')
    assert not s.run(f"makeFromTLP({str(tmp_path / 'cut.tlp')!r})")


def test_what_a_dropped_file_could_be(tmp_path):
    s = _s()                                          # sample.gdf: nodes v1, v2, ...
    def w(name, text):
        (tmp_path / name).write_text(text)
        return str(tmp_path / name)

    def code(opts):                                   # each option's command
        return [c.split("(")[0].split("= ")[-1] for _label, c in opts]
    n = len(s.graph._nodes)
    assert code(uses(s, w("a.clu", "*Vertices 2\n1\n2\n"))) == ["readPartition"]
    assert code(uses(s, w("a.vec", "1\n2.5\n"))) == ["readVector"]
    assert code(uses(s, w("v.txt", "*Vertices 3\n0.5\n1\n2\n"))) == ["readVector"]
    assert code(uses(s, w("p.txt", "*Vertices 3\n2\n3\n1\n"))) == ["readPartition", "readPermutation", "readCluster"]
    assert code(uses(s, w("q.txt", f"*Vertices {n}\n" + "1\n" * n))) == ["readPartition"]
    assert uses(s, w("words.vec", "2 3\ncat 0.1 0.2 0.3\n")) == []           # fastText: not Pajek
    assert code(uses(s, w("go.csv", "gene,term\nv1,GO:1\nv2,GO:2\nv3,GO:1\n"))) == ["makeFromFile", "readSets"]
    assert code(uses(s, w("keep.txt", "v1\nv2\nv3\n"))) == ["makeFromFile", "readNames"]
    assert code(uses(s, w("m.csv", ",v1,v2\nv1,0,1\nv2,1,0\n"))) == ["makeFromFile", "readMatrix"]
    assert uses(s, w("el.csv", "a,b\nv1,v2\nv2,v3\n")) == []                # an edge list of this graph's nodes
    assert uses(s, w("other.csv", "gene,term\nx1,GO:1\nx2,GO:2\n")) == []    # names this graph doesn't have
    s.run("g.clear()")
    assert uses(s, w("go2.csv", "gene,term\nv1,GO:1\nv2,GO:2\n")) == []      # nothing to add to


def test_ucinet_dl_named_dat_opens_as_dl(tmp_path):
    s = _s()
    (tmp_path / "a.dat").write_text("dl n=3\nformat = edgelist1\ndata:\n1 2\n2 3\n")
    ok(s, f"makeFromFile({str(tmp_path / 'a.dat')!r})")
    assert val(s, "len(g.nodes), len(g.edges)") == (3, 2)
