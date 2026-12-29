"""makeFromFile: the reader chosen by extension, or by content for .xml/.txt/.json."""
from tests.test_gython import s  # noqa: F401  (fixture)

MITAB = ("uniprotkb:P04637\tuniprotkb:Q00987\t-\t-\tpsi-mi:p53_human(display_short)|uniprotkb:TP53(gene name)\t"
         "psi-mi:mdm2_human(display_short)|uniprotkb:MDM2(gene name)\tpsi-mi:\"MI:0018\"(two hybrid)\tSmith et al.\t"
         "pubmed:123\ttaxid:9606(human)\ttaxid:9606(human)\tpsi-mi:\"MI:0915\"(physical association)\t"
         "psi-mi:\"MI:0469\"(IntAct)\tintact:EBI-1\tintact-miscore:0.56\n")
SBML = ('<?xml version="1.0"?><sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1">'
        '<model id="m"><listOfSpecies><species id="A" compartment="c"/><species id="B" compartment="c"/></listOfSpecies>'
        '<listOfReactions><reaction id="r1" reversible="false"><listOfReactants><speciesReference species="A"/>'
        '</listOfReactants><listOfProducts><speciesReference species="B"/></listOfProducts></reaction></listOfReactions>'
        '</model></sbml>')
GRAPHML = ('<?xml version="1.0"?><graphml xmlns="http://graphml.graphdrawing.org/xmlns"><graph edgedefault="undirected">'
           '<node id="a"/><node id="b"/><edge source="a" target="b"/></graph></graphml>')
CYJS = '{"elements": {"nodes": [{"data": {"id": "1", "name": "x"}}, {"data": {"id": "2", "name": "y"}}], "edges": [{"data": {"source": "1", "target": "2"}}]}}'
SIF = "A pp B C\nB pd D\nE\n"


def test_sniffs_by_content(s, tmp_path):
    for fname, text, nodes, edges in [("i.txt", MITAB, 2, 1), ("model.xml", SBML, 3, 2), ("g.xml", GRAPHML, 2, 1),
                                      ("c.json", CYJS, 2, 1), ("net.txt", SIF, 5, 3)]:
        f = tmp_path / fname
        f.write_text(text)
        assert s.run(f"makeFromFile({str(f)!r})"), (fname, s.rec.of("error"))
        assert (len(s.graph._nodes), len(s.graph._edges)) == (nodes, edges), fname
    assert not s.run("makeFromFile('nope.xml')")


def test_every_extension_opens(s, tmp_path):
    """One small file per extension the loaders list (what File → Open and drag-and-drop hand to makeFromFile)."""
    import json
    from pathlib import Path
    from guess.bioformats import LOADERS
    from guess.connectors import _LOADERS
    from tests.test_bioformats import BIOPAX, GPML, KGML, MITAB25, PSI25, SBML2
    from tests.test_cyformats import CX1, CX2, NNF, XGMML, _cys
    from tests.test_phase1 import DL
    from tests.test_webexport import RDFXML, TURTLE, make_xlsx

    files = {}
    # GUESS's own exporters for the common formats
    assert s.run("makeSample('karate')")
    for ext, cmd in [(".gdf", "exportGDF"), (".gexf", "exportGEXF"), (".graphml", "exportGraphML"),
                     (".gml", "exportGML"), (".dot", "exportDOT"), (".net", "exportPajek"), (".cyjs", "exportCYJS"),
                     (".mmd", "exportMermaid"), (".json", "exportJSON")]:
        p = tmp_path / f"out{ext}"
        assert s.run(f"{cmd}({str(p)!r})"), (ext, s.rec.of("error"))
        files[ext] = p.read_bytes()
    files[".paj"], files[".gv"], files[".xml"] = files[".net"], files[".dot"], files[".graphml"]
    files[".mermaid"] = files[".mmd"]
    files[".csv"] = b"Source,Target\na,b\nb,c\n"
    files[".tsv"] = b"Source\tTarget\na\tb\nb\tc\n"
    files[".sif"] = SIF.encode()
    files[".nnf"], files[".xgmml"], files[".dl"] = NNF.encode(), XGMML.encode(), DL.encode()
    files[".cx"], files[".cx2"] = json.dumps(CX1).encode(), json.dumps(CX2).encode()
    files[".mitab"] = files[".psimitab"] = MITAB25.encode()
    files[".mif"] = files[".psi"] = PSI25.encode()
    files[".sbml"], files[".biopax"], files[".kgml"], files[".gpml"] = (x.encode() for x in (SBML2, BIOPAX, KGML, GPML))
    files[".ttl"] = files[".n3"] = TURTLE.encode()
    files[".rdf"] = files[".owl"] = RDFXML.encode()
    files[".nt"] = b"<http://x/a> <http://x/knows> <http://x/b> .\n<http://x/b> <http://x/knows> <http://x/c> .\n"
    files[".bib"] = b"@article{k, author = {Ada Lovelace and Charles Babbage}, title = {Notes}, year = 1843}\n"
    files[".tgf"] = b"1 a\n2 b\n#\n1 2\n"
    files[".lgl"] = b"# a\nb 2.5\n"
    files[".dimacs"] = b"p max 2 1\na 1 2 5\n"
    files[".vna"] = b"*Tie data\nfrom to friend\na b 1\n"
    files[".tlp"] = b'(tlp "2.3"\n(nodes 0..1)\n(edge 0 0 1)\n)\n'
    from tests.test_file_uses import _gephi
    files[".gephi"] = _gephi(tmp_path).read_bytes()
    pdb = (Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "1ubq.pdb").read_text()
    files[".pdb"] = pdb.encode()
    cif = ["data_1UBQ", "loop_"] + [f"_atom_site.{c}" for c in (
        "group_PDB", "id", "label_atom_id", "label_comp_id", "label_asym_id", "label_seq_id",
        "Cartn_x", "Cartn_y", "Cartn_z", "pdbx_PDB_model_num")]
    for i, ln in enumerate(l for l in pdb.splitlines() if l.startswith("ATOM")):
        cif.append(f"ATOM {i} {ln[12:16].strip()} {ln[17:20]} {ln[21]} {int(ln[22:26])} "
                   f"{ln[30:38].strip()} {ln[38:46].strip()} {ln[46:54].strip()} 1")
    files[".cif"] = ("\n".join(cif) + "\n#\n").encode()
    cys = tmp_path / "s.cys"
    cys.write_bytes(_cys())
    make_xlsx(tmp_path / "w.xlsx", {"Ties": [["Source", "Target"], ["a", "b"], ["b", "c"]]})

    skip = {".py", ".guess"}                     # scripts and sessions: execfile / makeFromSession, tested elsewhere
    want = {e for e, _ in _LOADERS + LOADERS} - skip
    assert not want - set(files), f"no sample for {sorted(want - set(files))}"
    bad = []
    for ext in sorted(want) + [".cys", ".xlsx"]:
        p = tmp_path / f"in{ext}" if ext not in (".cys", ".xlsx") else (cys if ext == ".cys" else tmp_path / "w.xlsx")
        if ext not in (".cys", ".xlsx"):
            p.write_bytes(files[ext])
        if not s.run(f"makeFromFile({str(p)!r})") or not s.graph._nodes:
            bad.append((ext, (s.rec.of("error") or [{}])[-1].get("summary")))
    assert not bad, bad
