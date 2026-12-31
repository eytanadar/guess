"""Each new export, read back by the matching reader."""
import os

import pytest

from tests.test_linked_output import _s

SETUP = '''
g.clear()
addNodeField("age", "INTEGER", 0); addNodeField("score", "DOUBLE", 0.0); addNodeField("team", "VARCHAR", None)
addNodeField("lead", "BOOLEAN", False); addEdgeField("kind", "VARCHAR", None)
a = addNode("ann"); b = addNode("bob"); c = addNode("cy"); d = addNode("dee")
a.label = "Ann Lee"; a.age = 31; a.score = 2.5; a.team = "red team"; a.lead = true; b.age = 40; c.age = 22
a.x, a.y = 10, 20
a.color = "255,0,0"; a.size = 20
e1 = addDirectedEdge(a, b); e1.weight = 3; e1.kind = "cites"
e2 = addUndirectedEdge(b, c); e2.weight = 1.5; e2.kind = "knows"
'''
# ext: (command, edges read back, fields come back, looks come back, weights come back)
CASES = {"tgf": ("exportTGF", 2, False, False, False), "sif": ("exportSIF", 2, False, False, False),
         "nnf": ("exportNNF", 2, False, False, False), "xgmml": ("exportXGMML", 2, True, True, True),
         "dl": ("exportDL", 3, False, False, True), "vna": ("exportVNA", 3, True, True, True),
         "tlp": ("exportTLP", 2, True, True, True), "xlsx": ("exportExcel", 2, True, True, True),
         "nt": ("exportRDF", 2, True, False, False)}


@pytest.mark.parametrize("ext", sorted(CASES))
def test_an_export_reads_back(ext, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cmd, n_edges, fields, looks, weights = CASES[ext]
    s = _s()
    assert s.run(SETUP)
    assert s.run(f'{cmd}("out.{ext}")') and s.run(f'makeFromFile("out.{ext}")'), s.rec.of("error")[-1:]
    g = s.graph
    assert (len(g._nodes), len(g._edges)) == (4, n_edges)
    ann = next(n for n in g._nodes_list() if n._name == "ann" or n.label == "Ann Lee")
    if fields:
        assert (ann.age, ann.score, ann.team, ann.lead) == (31, 2.5, "red team", True)
        assert ann.label == "Ann Lee"
    if looks:
        assert ann.color in ("255,0,0", "#ff0000", "255,0,0,255") and ann.size == 20
        assert (round(ann.x), round(ann.y)) == (10, 20)
    if weights:
        assert sorted(e.weight for e in g._edges_list())[-1] == 3


def test_pajek_permutation_and_cluster_read_back(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = _s()
    assert s.run(SETUP)
    assert s.run('exportPermutation(age, "rank.per")') and s.run('exportCluster(age > 25, "old.cls")')
    assert s.run('readPermutation("rank.per")') and s.run('readCluster("old.cls")')
    got = {n._name: (n.rank, n.old) for n in s.graph._nodes_list()}
    assert got == {"ann": (3, True), "bob": (4, True), "cy": (2, False), "dee": (1, False)}
    assert os.path.exists("old.cls")


def test_pajek_zip_holds_the_network_project_and_a_file_per_field(tmp_path, monkeypatch):
    import zipfile
    monkeypatch.chdir(tmp_path)
    s = _s()
    assert s.run(SETUP) and s.run('exportPajekZip("p.zip")')
    names = sorted(zipfile.ZipFile("p.zip").namelist())
    # team has 2 values for 4 nodes: a grouping (partition)
    assert names == sorted(f"p/{n}" for n in ("p.net", "p.paj", "age.clu", "score.vec", "lead.cls", "team.clu"))
    assert s.run('exportPajekZip("q.zip", vectors=score, permutations=[age])')
    assert sorted(zipfile.ZipFile("q.zip").namelist()) == ["q/age.per", "q/q.net", "q/q.paj", "q/score.vec"]
    # exportPajek with a .zip name writes a real zip (it used to write the .paj text under that name)
    assert s.run('exportPajek(filename="r.zip", partitions=[age], vectors=[score])')
    assert sorted(zipfile.ZipFile("r.zip").namelist()) == ["r/age.clu", "r/r.net", "r/r.paj", "r/score.vec"]
    zipfile.ZipFile("p.zip").extractall()
    assert s.run('makeFromFile("p/p.paj")') and len(s.graph._nodes) == 4
    assert sorted(n.age for n in s.graph._nodes_list()) == [0, 22, 31, 40]


def test_any_export_named_zip_is_zipped(tmp_path, monkeypatch):
    import zipfile
    monkeypatch.chdir(tmp_path)
    s = _s()
    assert s.run(SETUP)
    cases = {'exportGEXF("a.zip")': "a.gexf", 'exportCSV("b.zip")': "b.csv", 'exportGDF("c.zip")': "c.gdf",
             'exportGML("d.zip")': "d.gml", 'exportGraphML("e.zip")': "e.graphml", 'exportDOT("f.zip")': "f.dot",
             'exportTGF("g2.zip")': "g2.tgf", 'exportJSON("h.zip")': "h.json", 'exportCYJS("i.zip")': "i.cyjs",
             'exportHTML("j.zip")': "j.html", 'exportExcel("k.zip")': "k.xlsx", 'exportMermaid("l.zip")': "l.mmd",
             'saveSession("m.zip")': "m.guess", 'saveHistory("n.zip")': "n.py", 'report("o.html.zip")': "o.html",
             'exportGEXF("p.gexf.zip")': "p.gexf"}
    for cmd, inner in cases.items():
        assert s.run(cmd), cmd
        name = cmd.split('"')[1]
        with zipfile.ZipFile(name) as z:
            assert z.namelist() == [inner], cmd
            assert z.read(inner), cmd
    assert zipfile.ZipFile("o.html.zip").read("o.html").startswith(b"<!doctype html>")
    # a zipped GEXF reads back
    assert s.run('makeFromFile("a.zip")') and len(s.graph._nodes) == 4
    # names without .zip are unchanged: plain text
    assert s.run('exportGEXF("q.gexf")') and open("q.gexf").read().startswith("<?xml")


@pytest.mark.parametrize("ext", ["dl", "vna", "tlp"])
def test_an_undirected_graph_comes_back_undirected(ext, tmp_path, monkeypatch):
    # DL and VNA only have directed ties: an undirected edge is written both ways, and a fully
    # symmetric file reads back as undirected; TLP marks undirected edges and keeps the names
    monkeypatch.chdir(tmp_path)
    s = _s()
    assert s.run("makeSample('florentine')\nfor e in g.edges[:3]: e.weight = 2.5")
    want = sorted((e._n1._name, e._n2._name, e.weight) for e in s.graph.edges)
    cmd = {"dl": "exportDL", "vna": "exportVNA", "tlp": "exportTLP"}[ext]
    assert s.run(f'{cmd}("out.{ext}")') and s.run(f'makeFromFile("out.{ext}")'), s.rec.of("error")[-1:]
    g = s.graph
    assert g._n_directed == 0
    assert sorted((e._n1._name, e._n2._name, e.weight) for e in g.edges) == want


def test_a_directed_network_with_one_way_ties_stays_directed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    open("d.dl", "w").write("dl n=3 format=edgelist1\nlabels:\na,b,c\ndata:\na b 1\nb a 1\nb c 1\n")
    s = _s()
    assert s.run('makeFromFile("d.dl")'), s.rec.of("error")
    assert (len(s.graph._edges), s.graph._n_directed) == (3, 3)


def test_tlp_names_that_look_like_its_own_numbers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = _s()
    assert s.run("g.clear()\na = addNode('n1'); b = addNode('n0'); addEdge(a, b)\nexportTLP('x.tlp')\nmakeFromFile('x.tlp')")
    assert sorted(s.graph._nodes) == ["n0", "n1"] and len(s.graph._edges) == 1
