import json

import pytest

from tests.test_small_batch import _s, ev


@pytest.fixture
def s():
    s = _s()
    assert s.run("makeSample('lesmis')\nNode.fruit = []\nValjean.fruit = ['plum', 'apple']\n"
                 "Myriel.fruit = ['apple']\nFantine.fruit = 'plum, kiwi'"), s.rec.of("error")
    return s


def names(s, q):
    return sorted(ev(s, f"[n.name for n in {q}]"))


def test_list_queries(s):
    assert ev(s, "Fantine.fruit") == ["plum", "kiwi"]                        # text splits at commas
    assert names(s, "fruit == 'plum'") == ["Fantine", "Valjean"]              # has plum
    assert names(s, "fruit == ['apple', 'plum']") == ["Valjean"]              # exactly these, any order
    assert len(ev(s, "list(fruit != 'plum')")) == len(s.graph.nodes) - 2
    assert names(s, "fruit.hasAny('plum', 'apple')") == ["Fantine", "Myriel", "Valjean"]
    assert names(s, "fruit.hasAll('plum', 'apple')") == ["Valjean"]
    assert names(s, "fruit in ('kiwi', 'apple')") == ["Fantine", "Myriel", "Valjean"]
    assert names(s, "(fruit == 'plum') & (fruit == 'apple')") == ["Valjean"]
    assert names(s, "fruit like 'ki%'") == ["Fantine"]
    assert not s.run("fruit > 2")
    assert not s.run("name.hasAny('x')")                                       # only list fields have items


def test_values_cant_change_in_place_and_undo(s):
    assert not s.run("Valjean.fruit.append('fig')")
    assert s.run("Valjean.fruit = Valjean.fruit + ['fig']")
    assert ev(s, "Valjean.fruit") == ["plum", "apple", "fig"]
    assert s.run("undo()") and ev(s, "Valjean.fruit") == ["plum", "apple"]
    assert not s.run("Valjean.fruit = [Myriel]")                               # items: text, numbers, true/false
    assert not s.run("Valjean.colour = ['x']")                                 # still needs Node.colour = [] first
    assert "Node.colour = []" in s.rec.of("error")[-1]["text"]


def test_printed_lists_link_each_item_and_the_whole(s):
    assert s.run("print(Valjean.fruit)")
    seg = s.rec.of("out")[-1]["segs"][0]
    assert seg["q"] == "fruit == ['plum', 'apple']" and len(seg["x"]) == 1
    items = [x for x in seg["g"] if isinstance(x, dict)]
    assert [x["q"] for x in items] == ["fruit == 'plum'", "fruit == 'apple'"]
    assert len(items[0]["x"]) == 2 and len(items[1]["x"]) == 2              # Valjean, Fantine / Valjean, Myriel


def test_list_fields_save_and_load(s):
    from tests.test_persist import roundtrip
    t = roundtrip(s)
    assert t.graph.node_schema["fruit"].type == "LIST"
    assert sorted(n.name for n in (t.graph.node_schema["fruit"] == "plum")) == ["Fantine", "Valjean"]
    assert s.run("addEdgeField('tags', LIST, [])")
    assert s.graph.edge_schema["tags"].type == "LIST"
