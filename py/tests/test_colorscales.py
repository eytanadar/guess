"""Built-in color scales: ColorBrewer, viridis, turbo, categorical schemes."""
import pytest
from guess import scales
from guess._colorscales import SCALES
from tests.test_linked_output import _s


def ev(s, code):
    assert s.run(f"__r = {code}"), s.rec.of("error")
    return s.ns["__r"]


def test_scales_match_d3():
    v = scales.get("viridis")
    assert v.kind == "sequential" and v.at(0) == "68,1,84" and v.at(1) == "253,231,37"
    assert v.at(0.5) == "33,145,140"                        # d3.interpolateViridis(0.5) = #21918c
    assert scales.get("Viridis_r").at(0) == "253,231,37"     # _r reverses; case doesn't matter
    # ColorBrewer's own discrete classes
    assert scales.get("Blues").colors(3) == ["222,235,247", "158,202,225", "49,130,189"]
    assert scales.get("Set2").colors(2) == ["102,194,165", "252,141,98"]
    assert scales.get("tableau10").colors(1) == ["78,121,167"]
    assert len(scales.get("category10").colors(12)) == 12   # categorical repeats
    assert scales.get("redblue").name == "RdBu" and scales.get("tab10").name == "category10"
    kinds = {k for k, _s, _h in SCALES.values()}
    assert kinds == {"sequential", "diverging", "cyclical", "categorical"} and len(SCALES) >= 70


def test_unknown_scale_suggests():
    s = _s()
    assert not s.run("colorBy(degree, 'virdis')")
    assert "did you mean 'viridis'" in s.rec.of("error")[-1]["summary"]


def test_commands_take_scales():
    s = _s()
    assert s.run("colorBy(degree, 'viridis')")
    top = max(s.graph.nodes, key=lambda n: n.degree)
    assert top.color == "253,231,37"
    assert s.run("colorBy(degree, 'RdBu', midpoint=3)")
    assert s.run("colorize(dept, 'Set2')")
    big = max(ev(s, "groupBy(dept)"), key=len)
    assert big[0].color == "102,194,165"                    # the largest group gets the first color
    assert s.run("colorize(dept, 'YlGnBu')")
    assert ev(s, "generateColors('Blues', 3)") == ["222,235,247", "158,202,225", "49,130,189"]
    assert ev(s, "palette('magma').colors(2)") == ["0,0,4", "252,253,191"]
    lg = ev(s, "GradientLegend(palette='magma', lo=0, hi=10)")
    assert lg._ramp["min"] == 0 and lg._ramp["max"] == 10 and len(lg._ramp["stops"]) == 17
    assert s.run("heatMap(v1, palette='turbo')")
    assert s.run("pieChart([degree, x], palette='Dark2')")
    assert s.run("colorBy(degree, red, blue)")              # colors still work


def test_scales_print_as_swatches():
    s = _s()
    s.rec.clear()
    assert s.run("palette('viridis')")
    seg = s.rec.of("out")[-1]["segs"][0]
    assert seg["g"][0] == "viridis " and seg["g"][1]["col"] == [68, 1, 84, 255]
    s.rec.clear()
    assert s.run("palettes('diverging')")
    rows = s.rec.of("out")[-1]["segs"][0]["tbl"]["rows"]
    assert "RdBu" in [r[0] for r in rows] and all(r[1] == "diverging" for r in rows)


def test_pajek_palette_in_pajek_order():
    p = scales.get("Pajek")
    assert p.kind == "categorical" and len(p.colors(40)) == 40
    assert p.colors(5) == ["0,255,255", "255,255,0", "127,255,0", "255,0,0", "0,0,255"]
    assert p.colors(40)[-1] == "89,89,89"
    assert p.colors() == p.colors(40) and len(scales.get("tableau10").colors()) == 10   # no n: all of them


def test_trim_a_palette():
    from guess.model import GuessError
    t = scales.get("plasma").trim(0.25, 0.75)
    assert (t._hex[0], t._hex[-1]) == ("#7e03a8", "#f89540")
    assert scales.get("plasma[0.25:0.75]") == t and t.reversed().label == "plasma[0.25:0.75]_r"
    assert scales.get("plasma[0.25:0.75]_r").stops[0][:3] == (0xf8, 0x95, 0x40)
    assert scales.get("plasma_r[0:0.5]")._hex[0] == "#f0f921"            # reversed, then the first half
    with pytest.raises(GuessError):
        scales.get("Set2[0:0.5]")


def test_pajek_palette_colors_a_partition_by_class_number():
    # as Pajek draws it: class 0 cyan, 1 yellow, 2 lime green, 3 red, whichever classes there are
    s = _s()
    s.run('addNodeField("part", INTEGER, 0)')
    nodes = s.graph._nodes_list()
    pj = scales.get("pajek").colors()
    for values in ([1, 2, 3], [0, 3, 7], [0, 1, 2]):
        for i, n in enumerate(nodes):
            n.part = values[i % len(values)]
        for cmd in ('part >> color(palette="pajek", order="value")', 'colorize(part, "pajek")'):
            assert s.run(cmd)
            assert all(n.color == pj[n.part] for n in nodes), (values, cmd)


def test_pajek_palette_in_a_listed_order():
    # a list order (in the call or on the field) gives the palette's colors in that order
    s = _s()
    s.run('addNodeField("cls", INTEGER, 7)')
    nodes = s.graph._nodes_list()
    for i, n in enumerate(nodes):
        n.cls = 7 + i % 4
    pj = scales.get("pajek").colors()
    assert s.run('cls >> color(palette="pajek", order=[7, 8, 9, 10])')
    assert all(n.color == pj[n.cls - 7] for n in nodes)
    assert s.run('cls.order = [10, 9, 8, 7]\ncls >> color(palette="pajek")')
    assert all(n.color == pj[10 - n.cls] for n in nodes)


def test_order_rank_starts_the_palette_at_the_smallest_class():
    s = _s()
    s.run('addNodeField("cls", INTEGER, 7)')
    nodes = s.graph._nodes_list()
    for i, n in enumerate(nodes):
        n.cls = 7 + i % 4
    pj = scales.get("pajek").colors()
    assert s.run('cls >> color(palette="pajek", order="rank")')
    assert all(n.color == pj[n.cls - 7] for n in nodes)
    assert s.run('cls.order = "rank"\ncls >> color(palette="pajek")') and all(n.color == pj[n.cls - 7] for n in nodes)
    assert s.run('cls.order = None\ncls >> color(palette="pajek")') and all(n.color == pj[n.cls] for n in nodes)
    assert s.run('cls >> shape(order="rank")')
