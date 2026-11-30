"""densityMap(): settings, weights, undo; labelFont()."""
from tests.test_linked_output import _s


def _ov(s):
    return s.view.record()


def test_density_map_record_and_removal():
    s = _s()
    assert s.run("densityMap()"), s.rec.of("error")
    d = _ov(s)["density"]
    assert d["w"] is None and d["heat"] and d["lines"]
    assert d["levels"] == [0.2, 0.4, 0.6, 0.8] and len(d["colors"]) == 32
    assert s.run("removeDensityMap()") and _ov(s)["density"] is None
    assert s.run("undo()") and _ov(s)["density"] is not None


def test_density_map_weights_follow_the_field():
    s = _s()
    assert s.run("addNodeField('sales', DOUBLE, 0)\nfor n in g.nodes: n.sales = 2\ndensityMap(sales, levels=[0.5], heat=false)"), s.rec.of("error")
    d = _ov(s)["density"]
    assert set(d["w"].values()) == {2.0} and d["levels"] == [0.5] and not d["heat"]
    s.run("v = g.nodes[0]\nv.sales = -3")
    assert _ov(s)["density"]["w"][s.ns["v"]._id] == 0.0          # read when the view is sent


def test_density_map_rejects_bad_arguments():
    s = _s()
    for bad in ("densityMap(name)", "densityMap(radius=0)", "densityMap(levels=[1.5])",
                "densityMap(heat=false, lines=false)", "densityMap(palette='nope')"):
        assert not s.run(bad), bad


def test_label_font():
    s = _s()
    assert s.run('labelFont("Georgia, serif", weight="bold")'), s.rec.of("error")
    lab = _ov(s)["labels"]
    assert lab["font"] == "Georgia, serif" and lab["weight"] == "bold"
    assert s.run("labelFont()") and _ov(s)["labels"]["font"] is None
    assert not s.run('labelFont("x;y")') and not s.run('labelFont("Arial", weight="heavy")')
