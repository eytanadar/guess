"""makeFromCSV column choice (as Cytoscape's table import)."""
from tests.test_gython import s  # noqa: F401  (fixture)


def test_choose_columns(s, tmp_path):
    f = tmp_path / "ppi.tsv"
    f.write_text("gene_a\tgene_b\ttype\tscore\tSource\nTP53\tMDM2\tbinds\t0.9\tlab1\nTP53\tATM\tphospho\t0.7\tlab2\n")
    assert s.run(f"makeFromCSV({str(f)!r}, source='gene_a', target='GENE_B', interaction='type', weight='score')"), s.rec.of("error")
    g = s.graph
    assert sorted(g._nodes) == ["ATM", "MDM2", "TP53"]
    e = next(e for e in g._edges_list() if e._n2._name == "MDM2")
    assert e.interaction == "binds" and e.weight == 0.9 and e.Source_ == "lab1"
    assert not s.run(f"makeFromCSV({str(f)!r}, source='gene_x', target='gene_b')")
    assert "no column 'gene_x'" in s.rec.of("error")[-1]["summary"]


def test_no_header_and_numbers(s, tmp_path):
    f = tmp_path / "pairs.csv"
    f.write_text("a,b,3\nb,c,4\n")
    assert s.run(f"makeFromCSV({str(f)!r}, header=false, source=0, target=1, weight=2)"), s.rec.of("error")
    assert len(s.graph._edges) == 2 and sorted(s.graph._nodes) == ["a", "b", "c"]
    assert not s.run(f"makeFromCSV({str(f)!r}, header=false, source=0, target=9)")


def test_node_table_keyed_by_another_column_joins_sanitised_names(s, tmp_path):
    f = tmp_path / "sites.csv"
    f.write_text("Site,Region,Lat,Long\nTri-R Pueblo,Mesa,34.1,-108.2\n5 Acre Ruin,Zuni,35.0,-108.9\n")
    s.graph.clear()
    s.graph.addNode("Tri_R_Pueblo")
    s.graph.addNode("_5_Acre_Ruin")
    assert s.run(f"makeFromCSV({str(f)!r}, id='Site')"), s.rec.of("error")
    assert len(s.graph._nodes) == 2
    assert s.graph._nodes["Tri_R_Pueblo"].Region == "Mesa"
    assert s.run("geoLayout()"), s.rec.of("error")   # Lat/Long in any case
    assert not s.run(f"makeFromCSV({str(f)!r}, id='Nope')")


def test_name_column_becomes_the_label(s, tmp_path):
    e, n = tmp_path / "e.csv", tmp_path / "n.csv"
    e.write_text("Source,Target\n1,2\n")
    n.write_text("Id,name\n1,Bracara\n2,Asturica\n")
    assert s.run(f"makeFromCSV({str(e)!r}, {str(n)!r})"), s.rec.of("error")
    assert s.graph._nodes["1"].label == "Bracara"


def test_text_edge_lists_split_by_spaces(tmp_path, monkeypatch):
    # Moody's workshop files and SNAP: "a b" or "a b weight" per line, split by spaces
    from guess.session import Session
    monkeypatch.chdir(tmp_path)
    errs = []
    s = Session(lambda m: errs.append(m) if m["type"] == "error" else None)
    (tmp_path / "w.txt").write_text("1 2 1\n1 22 1\n2 22 3\n")       # weighted: not SIF, not an adjacency list
    assert s.run('makeFromFile("w.txt")')
    assert (len(s.graph._nodes), len(s.graph._edges)) == (3, 3)
    assert sorted(e.weight for e in s.graph._edges_list()) == [1.0, 1.0, 3.0]
    (tmp_path / "e.txt").write_text("# a SNAP comment\n1 2\n2 3\n3 1\n")
    assert s.run('makeFromFile("e.txt")') and (len(s.graph._nodes), len(s.graph._edges)) == (3, 3)
    (tmp_path / "n.txt").write_text("John Smith\nJane Doe\n")            # names with spaces stay names
    assert s.run('makeFromFile("n.txt")') and len(s.graph._edges) == 0
    (tmp_path / "s.txt").write_text("a pp b\nb pd c\n")                  # SIF still SIF
    assert s.run('makeFromFile("s.txt")') and {e.interaction for e in s.graph._edges_list()} == {"pp", "pd"}
    assert not errs


def test_node_table_keyed_by_row(tmp_path, monkeypatch):
    # edges that number the node table's rows (Moody's SAS files): id="row"
    from guess.session import Session
    monkeypatch.chdir(tmp_path)
    s = Session(lambda m: None)
    (tmp_path / "e.csv").write_text("N1,N2\n1,2\n2,3\n")
    (tmp_path / "n.csv").write_text("NID,female\n10,1\n20,0\n30,1\n40,0\n")
    assert s.run('makeFromCSV("e.csv", source="N1", target="N2")')
    assert s.run('makeFromCSV("n.csv", id="row")')
    nodes = {n.name: n for n in s.graph._nodes_list()}
    assert sorted(nodes) == ["1", "2", "3", "4"]                  # row 4 has no ties: an isolate
    assert (nodes["2"].NID, nodes["2"].female) == (20, 0)


def test_r_write_csv_edge_list_and_node_table(s, tmp_path):
    # R: el <- as_edgelist(g); write.csv(el, "e.csv", row.names=FALSE) writes "V1","V2";
    # write.csv(data.frame(Name=..., Age=c(64, NA, 40)), "n.csv", row.names=FALSE) writes NA unquoted
    e, n = tmp_path / "e.csv", tmp_path / "n.csv"
    e.write_text('"V1","V2"\n"a","b"\n"b","c"\n')
    n.write_text('"Name","Age"\n"a",64\n"b",NA\n"c",40\n"d",31\n')
    assert s.run(f"makeFromCSV({str(e)!r}, nodes={str(n)!r})"), s.rec.of("error")
    g = s.graph
    assert sorted(g._nodes) == ["a", "b", "c", "d"] and len(g._edges) == 2     # the header isn't an edge
    assert g._nodes["a"].Age == 64 and g._nodes["b"].Age is None


def test_r_write_csv_row_names_are_skipped(s, tmp_path):
    # R's default write.csv(df) adds a first column headed "" with the row numbers
    e, n, m = tmp_path / "e.csv", tmp_path / "n.csv", tmp_path / "m.csv"
    e.write_text('"","from","to","w"\n"1","a","b",2\n"2","b","c",3\n')
    n.write_text('"","name","age"\n"1","a",30\n"2","b",40\n"3","c",50\n')
    assert s.run(f"makeFromCSV({str(e)!r}, {str(n)!r})"), s.rec.of("error")
    g = s.graph
    assert sorted(g._nodes) == ["a", "b", "c"] and [ed.w for ed in g._edges_list()] == [2, 3]
    assert g._nodes["c"].age == 50 and "" not in g.node_schema and "" not in g.edge_schema
    # an adjacency matrix whose nodes are named 1, 2: the first column is its row names, kept
    m.write_text('"","1","2"\n"1",0,1\n"2",1,0\n')
    assert s.run(f"makeFromCSV({str(m)!r})"), s.rec.of("error")
    assert sorted(s.graph._nodes) == ["1", "2"] and len(s.graph._edges) == 1
