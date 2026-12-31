"""Every text writer takes bom=true, and the matching reader reads the file back
the same, byte-order mark and all."""
import pytest

from tests.test_small_batch import _s

PAIRS = [("exportPajek", "makeFromPajek", ".net"), ("exportGEXF", "makeFromGEXF", ".gexf"),
         ("exportCSV", "makeFromCSV", ".csv"), ("exportGML", "makeFromGML", ".gml"),
         ("exportDOT", "makeFromDOT", ".dot"), ("exportMermaid", "makeFromMermaid", ".mmd"),
         ("exportGraphML", "makeFromGraphML", ".graphml"), ("exportGDF", "makeFromGDF", ".gdf"),
         ("exportCYJS", "makeFromCYJS", ".cyjs"), ("exportTGF", "makeFromTGF", ".tgf"),
         ("exportSIF", "makeFromSIF", ".sif"), ("exportNNF", "makeFromNNF", ".nnf"),
         ("exportXGMML", "makeFromXGMML", ".xgmml"), ("exportDL", "makeFromDL", ".dl"),
         ("exportVNA", "makeFromVNA", ".vna"), ("exportTLP", "makeFromTLP", ".tlp"),
         ("exportRDF", "makeFromRDF", ".nt"), ("saveSession", "makeFromSession", ".guess"),
         ("exportJSON", "makeFromJSON", ".json")]


def _read_back(tmp_path, write, read, ext, bom):
    s = _s()
    assert s.run("makeSample('florentine')"), s.rec.of("error")
    path = str(tmp_path / f"g{bom}{ext}")
    assert s.run(f"{write}({path!r}, bom={'true' if bom else 'false'})"), s.rec.of("error")
    raw = open(path, "rb").read()
    assert raw.startswith(b"\xef\xbb\xbf") == bom and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf")
    assert s.run(f"{read}({path!r})"), s.rec.of("error")
    g = s.graph
    return len(g._nodes), len(g._edges), sorted(g._nodes), sorted(str(n.label) for n in g.nodes)


@pytest.mark.parametrize("write,read,ext", PAIRS, ids=[p[0] for p in PAIRS])
def test_a_written_bom_reads_back(tmp_path, write, read, ext):
    # some formats don't round-trip exactly (Pajek renames, DL doubles edges): the BOM mustn't change anything
    assert _read_back(tmp_path, write, read, ext, True) == _read_back(tmp_path, write, read, ext, False)


def test_node_value_files_and_runs_read_back_with_a_bom(tmp_path):
    s = _s()
    assert s.run("makeSample('florentine')\ng.addNodeField('grp', INT, 0)\nfor i, n in enumerate(g.nodes): n.grp = i % 3")
    for write, read, ext in (("exportPartition", "readPartition", ".clu"), ("exportVector", "readVector", ".vec"),
                             ("exportPermutation", "readPermutation", ".per")):
        path = str(tmp_path / f"grp{ext}")
        assert s.run(f"{write}(grp, {path!r}, bom=true)"), s.rec.of("error")
        assert open(path, "rb").read().startswith(b"\xef\xbb\xbf")
        assert s.run(f"{read}({path!r}, name='back{ext[1:]}')"), s.rec.of("error")
    path = str(tmp_path / "c.cls")
    assert s.run(f"exportCluster(g.nodes[:4], {path!r}, bom=true)\nreadCluster({path!r}, name='cl')"), s.rec.of("error")


def test_without_bom_nothing_changes(tmp_path):
    s = _s()
    assert s.run("makeSample('florentine')")
    path = str(tmp_path / "e.csv")
    assert s.run(f"exportCSV({path!r})")
    assert not open(path, "rb").read().startswith(b"\xef\xbb\xbf")
