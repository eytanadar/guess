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
