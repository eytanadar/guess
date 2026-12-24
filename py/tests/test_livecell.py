from pathlib import Path

import pytest

from guess import livecell
from guess.session import Session

SAMPLE = Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf"


@pytest.fixture
def s():
    s = Session(lambda m: None)
    assert s.run(f'makeFromGDF("{SAMPLE}")')
    return s


def kinds(s, code):
    return [(code[p["from"]:p["to"]], p["kind"]) for p in livecell.spots(s, code) if p["kind"] != "more"]


def test_spots_by_context(s):
    assert kinds(s, "(dept == 'dept4').color = red") == [("==", "op"), ("'dept4'", "choice"), ("red", "color")]
    lo, size = livecell.spots(s, "(freq < 100).size = 3")[1:]
    freqs = [e.freq for e in s.graph._edges_list()]
    assert (lo["min"], lo["max"], lo["integer"]) == (min(freqs), max(freqs), True)
    assert (size["min"], size["max"]) == (1, 50)
    style = livecell.spots(s, "multiEdges(style='fan')")[0]
    assert "'lanes'" in style["options"]
    assert kinds(s, "v1 <-> v2 ; v1 <- v2 ; v1 -> v2") == [("<->", "op"), ("<-", "op"), ("->", "op")]
    assert kinds(s, "v267-v303 ; (dept == 'dept1') - v2") == [("-", "op"), ("==", "op"), ("'dept1'", "choice"), ("-", "op")]
    assert kinds(s, "k1 = 5 - 3") == [("5", "number"), ("3", "number")]
    assert kinds(s, "sortBy(freq, descending=true)") == [("freq", "choice"), ("true", "bool")]
    assert kinds(s, "x = (freq >= -5)") == [(">=", "op"), ("-5", "number")]
    assert kinds(s, "g.nodes.color = '#ff0000'") == [("'#ff0000'", "color")]
    assert kinds(s, "print(f'{freq}')") == []
    ops = lambda code: livecell.spots(s, code)[0]["options"]   # noqa: E731
    assert ops("dept == 'dept4'") == ["==", "!="] and ops("freq == 100")[0] == "<"


def test_replace_last_undoes_and_reruns_in_place(s):
    v = next(n for n in s.graph._nodes_list() if n.dept == "dept4")
    before, steps = v.color, len(s.undo_stack)
    s.current_cell = 5
    s.run("(dept == 'dept4').color = red\nkeep = 1")
    assert s.live_spots(5, "(dept == 'dept4').color = red") is not None
    assert s.replace_last(5, "(dept == 'dept4').color = blue")
    assert v.color == "blue" and "keep" not in s.ns and len(s.undo_stack) == steps + 1
    s.run("undo()")
    assert v.color == before


def test_only_the_last_replayable_cell_is_live(s):
    s.current_cell = 1
    s.run("a1 = 3")
    s.current_cell = 2
    s.run("(freq > 1).size = 4")
    assert s.live_spots(1, "a1 = 3") is None and not s.replace_last(1, "a1 = 4")
    assert s.ns["a1"] == 3
    s.current_cell = 3
    s.run("x1 = 1")
    assert s.live_spots(3, "saveSession('x.guess')") is None


def test_a_comment_does_not_hide_later_arguments(s):
    # a # on an earlier line used to end the scan of the whole cell, so no later argument was live
    code = "len([1])   # one\nresize(freq)\nsortBy(freq, descending=true)  # (with a paren"
    assert ("freq", "choice") in kinds(s, code)
    assert kinds(s, code).count(("freq", "choice")) == 2


def test_a_number_compared_with_a_field_carries_its_values_for_the_scented_slider(s):
    freqs = sorted(e.freq for e in s.graph._edges_list())
    n = [p for p in livecell.spots(s, "freq <= 35") if p["kind"] == "number"][0]
    assert n["dist"] == {"values": freqs, "op": "<="}
    n = [p for p in livecell.spots(s, "35 > freq") if p["kind"] == "number"][0]
    assert n["dist"]["op"] == "<"                                  # written field-first
    n = [p for p in livecell.spots(s, "(freq < 100).size = 3") if p["kind"] == "number"][1]
    assert "dist" not in n                                         # not a comparison


def test_a_palette_name_passed_positionally_offers_the_palettes():
    from guess.livecell import spots
    from guess.session import Session
    from tests.test_gython import Recorder
    s = Session(Recorder())
    for code in ('colorize(dept, "pajek")', 'colorize(dept, "Set2")', "colorize(dept, palette='viridis')"):
        (spot,) = [x for x in spots(s, code) if x.get("kind") == "choice" and x["text"].strip("'\"").lower() in
                   ("pajek", "set2", "viridis")]
        opts = [o.strip("'\"") for o in spot["options"]]
        assert "pajek" in opts and "Set2" in opts and "viridis" in opts, code
    # a color stays a color, not a palette
    assert not [x for x in spots(s, 'colorize(dept, "red", "blue")') if x.get("kind") == "choice"]


def more(s, code):
    sp = [p for p in livecell.spots(s, code) if p["kind"] == "more"]
    return dict(zip(sp[0]["labels"], sp[0]["options"])) if sp else None


def test_hidden_arguments(s):
    m = more(s, "leidenClusters()")
    assert m["resolution = 1.0"] == "resolution=1.0"
    assert m['objective = "modularity"'] == 'objective="modularity"'
    assert m["all of them"].startswith("resolution=1.0, objective=")
    # given ones are left out; new ones follow them; hide defaults drops keywords at their default
    m = more(s, "leidenClusters(0.5, seed=0)")
    assert "resolution = 1.0" not in m and "seed = 0" not in m
    assert m["iterations = -1"] == "0.5, seed=0, iterations=-1"
    assert m["hide defaults"] == "0.5"
    # every option runs, and inserting a default changes nothing
    for opt in m.values():
        assert s.run(f"leidenClusters({opt})")
    # the spot covers what is between the parentheses
    code = "x = leidenClusters(2.0)"
    p = next(p for p in livecell.spots(s, code) if p["kind"] == "more")
    assert code[p["from"]:p["to"]] == "2.0"
    # not for plain Python, methods, or *args
    assert more(s, "print(len(g.nodes))") is None
    assert more(s, "g.nodes.sort()") is None
    assert more(s, "leidenClusters(*[1.0])") is None


def test_hidden_channel_options(s):
    code = "leidenClusters(iterations=4) >> color()"
    sp = [p for p in livecell.spots(s, code) if p["kind"] == "more"]
    assert [code[p["from"]:p["to"]] for p in sp] == ["iterations=4", ""]
    m = dict(zip(sp[1]["labels"], sp[1]["options"]))
    assert m['palette = "plasma_mid"'] == 'palette="plasma_mid"' and "legend = false" in m
    assert not any(k.startswith("binning") for k in m)          # binning= only with bins=
    # given ones are left out (color(white, red) gives start and end)
    m = dict(zip(*[[p for p in livecell.spots(s, "degree >> color(white, red, bins=3)") if p["kind"] == "more"][0][k]
                   for k in ("labels", "options")]))
    assert "start = white" not in m and "end = red" not in m and "bins = 5" not in m
    assert m['binning = "quantile"'] == 'white, red, bins=3, binning="quantile"'
    # every option runs, on each kind of channel
    for code in ("degree >> color()", "degree >> size()", "degree >> labelsize()", "degree >> labelzoom()",
                 "louvainClusters() >> shape()", "dept >> Node.color()", "dept >> border()"):
        sp = [p for p in livecell.spots(s, code) if p["kind"] == "more"]
        assert sp, code
        for opt in sp[-1]["options"]:
            new = code[:sp[-1]["from"]] + opt + code[sp[-1]["to"]:]
            assert s.run(new) is not None, new


def test_text_box_for_other_strings(s):
    code = 'leidenClusters(name="leiden_class") >> color(palette="lightorange", title="Legend")'
    sp = {code[p["from"]:p["to"]]: p for p in livecell.spots(s, code)}
    assert sp['"leiden_class"']["kind"] == "text" and sp['"leiden_class"']["string"] == "leiden_class"
    assert sp['"Legend"']["kind"] == "text"
    assert sp['"lightorange"']["kind"] == "choice"            # palettes keep their list
    assert all(p["kind"] != "text" for p in livecell.spots(s, 'x = """a\nb"""'))


def test_edge_fields_named_like_node_fields(s):
    # freq is an edge field; betweenness exists for nodes and edges (computed on first read):
    # the list must offer the edge one as Edge.betweenness, which the bare name doesn't reach
    code = "colorBy(freq, red, blue)"
    sp = next(p for p in livecell.spots(s, code) if code[p["from"]:p["to"]] == "freq")
    assert "Edge.betweenness" in sp["options"] and "betweenness" not in sp["options"]
    new = "colorBy(Edge.betweenness, red, blue)"
    assert s.run(new)
    # written that way it stays live, as one value, offering the edge fields
    sp = next(p for p in livecell.spots(s, new) if p["kind"] == "choice")
    assert new[sp["from"]:sp["to"]] == "Edge.betweenness" and "freq" in sp["options"]
    # a user's own collision: a node field and an edge field both called w
    from guess.model import DOUBLE
    s.graph.addNodeField("w", DOUBLE, 1.0)
    s.graph.addEdgeField("w", DOUBLE, 2.0)
    sp = next(p for p in livecell.spots(s, code) if code[p["from"]:p["to"]] == "freq")
    assert "Edge.w" in sp["options"] and "w" not in sp["options"]


def test_field_ref():
    from guess.model import EDGE, NODE, Graph, field_ref
    g = Graph()
    assert field_ref(g, NODE, "x") == "x"
    g.lazy_fields[(NODE, "betweenness")] = lambda gr: {}
    assert field_ref(g, EDGE, "betweenness") == "Edge.betweenness"
    assert field_ref(g, EDGE, "freq") == "freq"


def test_panels_get_the_reference(s):
    # the style and filter panels write what field_info's ref says
    from guess.styles import field_info
    s.run("Edge.betweenness")                         # computed, so the edge field exists
    refs = {f["name"]: f["ref"] for f in field_info(s.graph, "e")}
    assert refs["betweenness"] == "Edge.betweenness" and refs["freq"] == "freq"


def test_set_arg_adds_changes_removes(s):
    from guess.livecell import set_arg
    code = 'degree >> color(palette="Blues", legend=true)'
    at = code.index("(") + 1
    assert set_arg(s, code, at, "palette", None) == "degree >> color(legend=true)"
    assert set_arg(s, code, at, "legend", None) == 'degree >> color(palette="Blues")'
    assert set_arg(s, code, at, "palette", '"Reds"') == 'degree >> color(palette="Reds", legend=true)'
    assert set_arg(s, code, at, "start", "white") == 'degree >> color(palette="Blues", legend=true, start=white)'
    assert set_arg(s, "x >> color(legend=true)", 11, "legend", None) == "x >> color()"
    assert set_arg(s, "leidenClusters(0.5)", 15, "seed", "3") == "leidenClusters(0.5, seed=3)"


def test_panel_rows_say_what_is_in_the_call(s):
    sp = [p for p in livecell.spots(s, 'degree >> color(palette="Blues")') if p["kind"] == "more"][-1]
    rows = {r["name"]: r for r in sp["args"]}
    assert rows["palette"]["given"] and rows["palette"]["text"] == '"Blues"'
    assert not rows["start"]["given"] and sp["pairs"]["start"] == ["end"]


def test_a_failed_replacement_can_be_fixed_in_place(s):
    s.current_cell = 9
    assert s.run("degree >> color(palette='Blues')")
    assert not s.replace_last(9, "degree >> color(start=nosuchcolor)")
    assert s.live_spots(9, "degree >> color(start=white, end=red)") is not None
    assert s.replace_last(9, "degree >> color(start=white, end=red)")
