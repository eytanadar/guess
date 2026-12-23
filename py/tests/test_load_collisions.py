"""Loaded columns named like GUESS's own fields and commands are kept, renamed
with a trailing _, or (computed fields holding numbers) recomputed when the
graph changes."""
import os

from tests.test_twomode import _s, val


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return str(p)


def test_csv_columns_that_collide(tmp_path):
    e = _write(tmp_path, "e.csv", "source,target\na,b\nb,c\n")
    n = _write(tmp_path, "n.csv", "id,degree,name,table,pagerank,betweenness\n"
                                  "a,PhD,Ann,t1,high,0.5\nb,MSc,Bob,t2,low,0.1\nc,BA,Cy,t3,low,0.2\n")
    s = _s()
    s.run(f"makeFromCSV({e!r}, {n!r})")
    assert val(s, "a.degree") == 1 and val(s, "a.degree_") == "PhD"     # kept, not dropped
    assert val(s, "a.name") == "a" and val(s, "a.name_") == "Ann"
    assert val(s, "a.table") == "t1"                                      # hidden by table(): noted, kept
    assert val(s, "a.pagerank_") == "high"
    assert isinstance(val(s, "a.pagerank"), float)                       # the computed field is free again
    notes = " ".join(m.get("text", "") for m in s.emit.msgs)
    assert "hidden by the command table()" in notes and "pagerank -> pagerank_" in notes
    assert "betweenness came from the file" in notes


def test_exported_computed_fields_recompute_after_reload(tmp_path):
    s = _s()
    path = str(tmp_path / "g.gdf")
    s.run("for a, b in [('a', 'b'), ('b', 'c'), ('c', 'd'), ('b', 'd')]: addEdge(addNode(a), addNode(b))")
    before = val(s, "b.betweenness")
    s.run(f"exportGDF({path!r})")
    s.run(f"makeFromGDF({path!r})")
    assert val(s, "b.betweenness") == before                              # the file's value, until...
    s.run("removeNode(d)")
    assert val(s, "b.betweenness") != before                              # ...the graph changes
    assert os.path.exists(path)
