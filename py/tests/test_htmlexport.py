"""exportHTML(): one self-contained page with the graph inlined."""
import json
import re

from tests.test_gython import s  # noqa: F401  (fixture)


def _data(text):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', text, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_export_html_is_standalone(s, tmp_path):
    assert s.run("bob.color = red\nbob.style = polygon(5)\naddNodeField('note', VARCHAR, '')\nbob.note = '</script><b>x'")
    f = tmp_path / "g.html"
    assert s.run(f"exportHTML({str(f)!r}, title='Small <graph>')")
    text = f.read_text()
    assert text.startswith("<!doctype html>") and "Small &lt;graph&gt;" in text
    assert "http://" not in text and "https://" not in text          # nothing to fetch
    d = _data(text)
    bob = next(n for n in d["nodes"] if n["name"] == "bob")
    assert bob["c"] == 0xFF0000 and bob["s"] == 105 and bob["f"]["note"] == "</script><b>x"
    assert "x" not in bob["f"] and len(d["edges"]) == len(list(s.graph._edges_list()))
    download = s.rec.of("download")[-1]
    assert download["name"] == "g.html"


def test_export_html_hidden_and_fields(s, tmp_path):
    assert s.run("bob.visible = false")
    f = tmp_path / "g.html"
    assert s.run(f"exportHTML({str(f)!r}, fields=false)")
    d = _data(f.read_text())
    assert all(n["name"] != "bob" for n in d["nodes"]) and all(not n["f"] for n in d["nodes"])
    assert s.run(f"exportHTML({str(f)!r}, hidden=true)")
    assert any(n["name"] == "bob" for n in _data(f.read_text())["nodes"])


def test_export_html_states_and_sliders(s, tmp_path):
    assert s.run("saveState('a')\nbob.x = bob.x + 100\nbob.color = red\nbob.visible = false\nsaveState('b')\nloadState('a')")
    f = tmp_path / "g.html"
    assert s.run(f"exportHTML({str(f)!r}, states=['a', 'b'], sliders=['degree'], fields=false)")
    text = f.read_text()
    assert "customElements.define(\"guess-graph\"" in text
    d = _data(text)
    i = next(k for k, n in enumerate(d["nodes"]) if n["name"] == "bob")
    a, b = (st["n"][i] for st in d["states"])
    assert [st["name"] for st in d["states"]] == ["a", "b"]
    assert b[0] == a[0] + 100 and b[4] == 0xFF0000 and a[6] == 1 and b[6] == 0
    assert len(d["states"][0]["e"]) == len(d["edges"])
    sl = d["sliders"][0]
    assert sl["field"] == "degree" and sl["kind"] == "n" and sl["int"] and sl["min"] <= sl["max"]
    assert all(set(n["f"]) == {"degree"} for n in d["nodes"])      # fields=false keeps only slider fields
    assert not s.run(f"exportHTML({str(f)!r}, sliders=['name'])")      # not a number field
    assert not s.run(f"exportHTML({str(f)!r}, states=['nope'])")


def test_export_embed_writes_data_and_script(s, tmp_path):
    f = tmp_path / "org.json"
    assert s.run(f"exportEmbed({str(f)!r}, title='Org')")
    d = json.loads(f.read_text())
    assert d["title"] == "Org" and d["nodes"]
    assert (tmp_path / "guess-view.js").read_text().startswith("/* guess-view.js")
    assert [m["name"] for m in s.rec.of("download")[-2:]] == ["org.json", "guess-view.js"]


def test_viewer_script_is_ascii():
    # pages without <meta charset> would garble it
    from guess.htmlexport import SCRIPT
    assert SCRIPT.isascii()


def test_export_html_hulls_and_arcs(s, tmp_path):
    assert s.run("h = encircle([bob, alice], 'hull', lavender.alpha(90))\nh.label = 'pair'\ng.edges[0].arc = 30")
    f = tmp_path / "g.html"
    assert s.run(f"exportHTML({str(f)!r})")
    d = _data(f.read_text())
    ids = {n["name"]: n["i"] for n in d["nodes"]}
    assert d["hulls"][0]["nodes"] == [ids["bob"], ids["alice"]] and d["hulls"][0]["lb"] == "pair"
    assert any(abs(e.get("k", 0)) > 0.5 for e in d["edges"])
    assert "strokewidth" not in d["nodes"][0]["f"]                     # drawing plumbing stays out of the tooltip


def test_group_shape_outlines_are_the_apps_and_up_to_date():
    import pathlib
    import shutil
    import subprocess
    import pytest
    from guess.htmlexport import SCRIPT
    assert "const GuessOutlines" in SCRIPT and SCRIPT.startswith("/* guess-view.js")
    if not shutil.which("node"):
        pytest.skip("no node to compile web/src/outlines.ts with")
    root = pathlib.Path(__file__).resolve().parents[2]
    r = subprocess.run(["node", str(root / "web/scripts/outlines-js.mjs"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
