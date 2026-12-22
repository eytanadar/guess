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
    return [(code[p["from"]:p["to"]], p["kind"]) for p in livecell.spots(s, code)]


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
