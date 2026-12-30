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
    # hub is GUESS's HITS measure, so the true/false partition loads as hub_
    assert val(s, "[(n.order, n.hub_) for n in sortBy(g.nodes, Node.name)]") == [(2, False), (3, True), (1, False)]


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
    assert val(s, "n1.x, n1.y, n1.score, n0.tlp_subgraph, n2.tlp_subgraph") == (100.0, -150.0, 1.5, "left", None)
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



def _gephi(tmp_path):
    """A tiny Gephi project, written the way Gephi's graphstore writes one."""
    import struct
    import zipfile

    def pk(n):
        out = b""
        while True:
            out += bytes([(n & 0x7F) | (0x80 if n > 0x7F else 0)])
            n >>= 7
            if not n:
                return out

    def st(t):
        return bytes([103]) + pk(len(t)) + b"".join(pk(ord(c)) for c in t)

    def i(n):
        return bytes([16]) + pk(n)

    def cls(name):
        return bytes([126]) + st(name)

    def col(cid, title, sid, typ):
        return st(cid) + st(title) + bytes([203]) + st("DATA") + i(sid) + cls(typ) + b"\0\3\3\0"

    def table(kind, cols):
        return bytes([204]) + cls(kind) + i(len(cols)) + b"".join(cols) + bytes([58]) + pk(0)

    def obj(vals):
        return bytes([73]) + pk(len(vals)) + b"".join(vals)

    def node(nid, sid, attrs, x, y, rgba):
        props = (bytes([214, 46]) + struct.pack(">f", x) + bytes([46]) + struct.pack(">f", y) + bytes([42])
                 + bytes([15 if rgba < 0 else 16]) + pk(abs(rgba)) + bytes([46]) + struct.pack(">f", 12.0) + b"\3\0")
        return bytes([200]) + st(nid) + i(sid) + obj(attrs) + props

    sv = bytes([224, 53]) + pk(2) + struct.pack(">2d", 1920.0, 1925.0)        # an IntervalSet
    body = (bytes([46]) + struct.pack(">f", 0.5)
            + bytes([205]) + cls("java.lang.String") * 3 + cls("java.lang.Double") + bytes([212]) + pk(8)
            + b"".join(pk(ord(c)) for c in "INTERVAL") + b"\2"
            + bytes([206, 211]) + b"\2\2\2\2" + bytes([213]) + i(1) + i(1)
            + bytes([202]) + i(2) + bytes([58]) + pk(2) + struct.pack(">2h", 0, 1) + obj([b"\0", st("friend")])
            + bytes([58]) + pk(0)
            + table("org.gephi.graph.api.Node", [col("id", "Id", 0, "java.lang.String"),
                                                 col("label", "Label", 1, "java.lang.String"),
                                                 col("timeset", "Interval", 2, "org.gephi.graph.api.types.IntervalSet"),
                                                 col("degree", "Degree", 3, "java.lang.Integer")])
            + table("org.gephi.graph.api.Edge", [col("id", "Id", 0, "java.lang.String"),
                                                 col("weight", "Weight", 3, "java.lang.Double")])
            + bytes([222, 219]) + cls("org.gephi.graph.api.Node") + b"\5" + bytes([53, 0, 63, 0, 63, 0, 63, 0])
            + bytes([219]) + cls("org.gephi.graph.api.Edge") + b"\5" + bytes([53, 0, 63, 0, 63, 0, 63, 0])
            + bytes([207]) + i(2) + i(1) + bytes([218]) + b"\5" + bytes([221]) + st("DOUBLE")
            + bytes([227]) + st("UTC") + i(3)
            + node("a", 0, [st("a"), st("Alice"), sv, i(4)], 10.0, 20.0, -65536)       # opaque red
            + node("b", 1, [st("b"), b"\0", b"\0", b"\7"], -10.0, 5.0, -16776961)     # opaque blue
            + bytes([201]) + st("e1") + i(0) + i(1) + i(1) + bytes([49]) + b"\2"
            + obj([st("e1"), b"\0", b"\0", bytes([52]) + struct.pack(">d", 2.5)]) + b"\0")
    path = tmp_path / "p.gephi"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Project_xml", "<projectFile/>")
        z.writestr("Workspace_1_graphstore_bytes", body)
    return path


def test_a_gephi_project_opens_with_its_columns_looks_and_time(tmp_path):
    s = _s()
    assert s.run(f"makeFromFile({str(_gephi(tmp_path))!r})")
    g = s.graph
    a, b = (next(n for n in g._nodes_list() if n._name == k) for k in "ab")
    assert (a.label, b.label, a.Degree, b.Degree) == ("Alice", "b", 4, 2)
    assert (a.color, b.color, a.size) == ("255,0,0", "0,0,255", 12.0)
    assert a.x + a.width / 2 == 10 and a.y + a.height / 2 == -20          # Gephi's y points up
    assert g.ranges[a] == [(1920.0, 1925.0)] and b not in g.ranges
    (e,) = g._edges_list() if hasattr(g, "_edges_list") else list(g.edges)
    assert (e.weight, e.relation, e.directed) == (2.5, "friend", True)


def test_a_damaged_gephi_project_says_so(tmp_path):
    s = _s()
    (tmp_path / "bad.gephi").write_bytes(b"not a zip")
    assert not s.run(f"makeFromGephi({str(tmp_path / 'bad.gephi')!r})")
    assert "not a zip" in str(s.rec.of("error")[-1])


def test_a_gephi_project_with_several_workspaces_reads_the_open_one(tmp_path, capsys):
    import zipfile
    from guess.gephi import read_gephi
    from guess.model import Graph
    body = zipfile.ZipFile(_gephi(tmp_path)).read("Workspace_1_graphstore_bytes")
    p = tmp_path / "two.gephi"
    with zipfile.ZipFile(p, "w") as z:
        for k, status in ((1, "closed"), (2, "open")):
            z.writestr(f"Workspace_{k}_xml", f'<workspace name="Ws {k}" id="{k}" status="{status}"></workspace>')
            z.writestr(f"Workspace_{k}_graphstore_bytes", body)
    assert read_gephi(Graph(), p.read_bytes()) == (2, 1)
    assert "reading 'Ws 2'" in capsys.readouterr().out


def test_compressed_graph_files_open(tmp_path):
    import bz2
    import gzip
    import lzma
    import zipfile
    gml = b"graph [ node [ id 1 label \"a\" ] node [ id 2 label \"b\" ] edge [ source 1 target 2 ] ]\n"
    edges = b"Source,Target\na,b\nb,c\n"
    (tmp_path / "g.gml.gz").write_bytes(gzip.compress(gml))
    (tmp_path / "g.gml.bz2").write_bytes(bz2.compress(gml))
    (tmp_path / "e.csv.xz").write_bytes(lzma.compress(edges))
    from compression import zstd
    (tmp_path / "g.gml.zst").write_bytes(zstd.compress(gml))
    with zipfile.ZipFile(tmp_path / "one.zip", "w") as z:
        z.writestr("data/e.csv", edges)
        z.writestr("__MACOSX/data/._e.csv", b"junk")
        z.writestr("README.md", b"about")
    with zipfile.ZipFile(tmp_path / "two.zip", "w") as z:
        z.writestr("e.csv", edges)
        z.writestr("g.gml", gml)
    s = _s()
    for name, n in (("g.gml.gz", 2), ("g.gml.bz2", 2), ("e.csv.xz", 3), ("g.gml.zst", 2), ("one.zip", 3)):
        assert s.run(f"makeFromFile({str(tmp_path / name)!r})"), name
        assert len(s.graph._nodes) == n, name
    two = str(tmp_path / "two.zip")
    assert not s.run(f"makeFromFile({two!r})")
    assert "makeFromFile('two.zip', 'g.gml')" in str(s.rec.of("error")[-1])
    assert s.run(f"makeFromFile({two!r}, 'g.gml')") and len(s.graph._nodes) == 2
    assert [label for label, _ in uses(s, two)] == ["e.csv", "g.gml"]
    assert uses(s, two)[1][1] == f'makeFromFile("{two}", "g.gml")'
    (tmp_path / "bad.gz").write_bytes(b"not gzip")
    assert not s.run(f"makeFromFile({str(tmp_path / 'bad.gz')!r})")
    assert "isn't a valid .gz file" in str(s.rec.of("error")[-1])
