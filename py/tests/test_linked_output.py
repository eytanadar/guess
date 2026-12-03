"""Descriptive statistics print tables whose numbers point at what they count."""
from tests.test_small_batch import _s, ev


def tables(s):
    """The tables in the last command's output."""
    out = []

    def walk(seg):
        if isinstance(seg, dict):
            if "tbl" in seg:
                out.append(seg["tbl"])
            for c in seg.get("g", []):
                walk(c)
    for m in s.rec.of("out")[-3:]:
        for seg in m["segs"]:
            walk(seg)
    return out


def linked(cell):
    return {tuple(x) for x in cell.get("x", [])} if isinstance(cell, dict) else set()


def test_mixing_matrix_cells_point_at_their_edges():
    s = _s()
    assert s.run("mixingMatrix(dept)"), s.rec.of("error")
    t = tables(s)[-1]
    a = t["cols"][1]                                      # the first value of dept
    row = next(r for r in t["rows"] if r[0]["g"][0] == a)
    cell = row[1]                                         # edges within that department
    n = ev(s, f"len([e for e in g.edges if e.node1.dept == {a!r} and e.node2.dept == {a!r}])")
    assert int(cell["g"][0]) == n and len(linked(cell)) == min(n, 1000)
    assert all(k == "e" for k, _ in linked(cell))
    assert {k for k, _ in linked(row[0])} == {"n"}                   # the row label: that value's nodes


def test_other_descriptive_tables_are_linked():
    s = _s()
    for cmd, column in [("groupStats(dept)", 2), ("blockModelClusters(3)", 2), ("richClub(trials=1)", 2),
                        ("triadCensus()", 1)]:
        assert s.run(cmd), (cmd, s.rec.of("error"))
        t = tables(s)[-1]
        assert any(linked(r[column]) for r in t["rows"]), cmd
    assert s.run("brokerage(dept)")
    assert s.run("b = blockmodel(model=[['com', 'dnc'], ['dnc', 'nul']], restarts=1)\nb"), s.rec.of("error")
    t = tables(s)[-1]
    assert linked(t["rows"][0][0]) and linked(t["rows"][0][1])        # cluster 0 and its core block
    assert s.run("print(b)") and tables(s)


def test_gof_rows_link_and_stay_numbers():
    s = _s()
    assert s.run("makeSample('karate')\nf = ergm('edges + nodematch(club)')\nt = ergmGOF(f, samples=10)"), s.rec.of("error")
    rows = ev(s, "t.value if hasattr(t, 'value') else t")
    deg = next(r for r in rows if r["statistic"] == "degree 1")
    assert isinstance(deg["observed"], int) and len(deg["_links"]["observed"]) == deg["observed"]


def test_layer_range_enrichment_and_graphstats_link():
    s = _s()
    assert s.run("Edge.kind = ''\ng.edges.kind = lambda e: 'inside' if e.node1.dept == e.node2.dept else 'across'\n"
                 "layerStats(kind)"), s.rec.of("error")
    t = tables(s)
    layers, pairs = t[-2], t[-1]
    assert all(linked(r[0]) and linked(r[2]) for r in layers["rows"])           # each layer -> its edges
    assert {k for k, _ in linked(layers["rows"][0][1])} == {"n"}                # its node count -> nodes
    assert "edge overlap" in pairs["cols"]
    assert s.run("centralityRange(pagerank, trials=5)"), s.rec.of("error")
    assert all(isinstance(r[0], dict) and "n" in r[0] for r in tables(s)[-1]["rows"])   # nodes, linked
    assert s.run("enrichment(g.nodes[:40], {'a': g.nodes[:30], 'b': g.nodes[20:90]})"), s.rec.of("error")
    assert linked(tables(s)[-1]["rows"][0][0])
    assert s.run("graphStats()"), s.rec.of("error")
    segs = [x for m in s.rec.of("out")[-12:] for x in m["segs"]]
    giant = [x for x in segs if isinstance(x, dict) and str(x.get("g", [""])[0]).startswith("largest")]
    assert giant and len(giant[-1]["x"]) == 368                                 # the sample's largest component
