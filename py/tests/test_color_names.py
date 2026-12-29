"""colorNames("r") / colorNames("default"): R's colors() names as a mode."""
import json

import pytest

from guess import colors, gdf, persist
from guess.session import _color_name
from tests.test_small_batch import _s, ev


@pytest.fixture
def s():
    s = _s()
    yield s
    s.set_color_names("default")          # the names are process-wide: leave them as found


def test_loads_and_drops_r_names(s):
    assert not s.run('g.nodes[0].color = "grey66"')               # not a GUESS name
    assert s.run('colorNames("r")'), s.rec.of("error")
    assert s.rec.of("colorNames")[-1]["colors"]["firebrick3"] == "#cd2626"   # the console's swatches
    # R: col2rgb("grey66") 168 168 168, col2rgb("firebrick3") 205 38 38
    assert colors.parse("grey66") == (168, 168, 168, 255)
    assert s.run('n = g.nodes[0]; n.color = grey66; g.nodes[1].color = "FireBrick3"'), s.rec.of("error")
    assert ev(s, "n.color") == "168,168,168"                       # stored resolved
    assert ev(s, "g.nodes[1].color") == "205,38,38"
    assert ev(s, "firebrick3.darker(0)") == "205,38,38"
    assert _color_name((168, 168, 168, 255)) in ("gray66", "grey66")   # the reverse lookup saw the new names
    assert s.run('colorNames("default")')
    assert colors.parse("grey66") is None and "grey66" not in s.ns
    assert _color_name((168, 168, 168, 255)) is None
    assert ev(s, "n.color") == "168,168,168"
    assert not s.run('colorNames("cmyk")')


def test_shared_names_follow_the_mode(s):
    guess_gray = colors.parse("gray")
    assert guess_gray == (128, 128, 128, 255) and _color_name(guess_gray) == "gray"
    assert s.run("v = g.nodes[0]; v.color = gray"), s.rec.of("error")
    assert ev(s, "v.color") == "gray"                               # kept as the name
    s.rec.clear()
    assert s.run('colorNames("r")')
    # R: col2rgb("gray") 190 190 190, col2rgb("orange") 255 165 0
    assert colors.parse("gray") == (190, 190, 190, 255) and colors.parse(ev(s, "gray")) == (190, 190, 190, 255)
    assert colors.parse("orange") == (255, 165, 0, 255)
    assert _color_name((190, 190, 190, 255)) == "gray"
    rec = next(r for r in s.rec.of("scene")[-1]["nodes"] if r["name"] == s.ns["v"]._name)
    assert rec["c"] == 0xBEBEBE                                     # the display is sent again, re-colored
    assert colors.to_rgba_int(ev(s, "v.color"))[0] == 0xBEBEBE
    assert s.run('colorNames("default")')
    assert colors.parse("gray") == guess_gray and _color_name(guess_gray) == "gray"
    assert colors.to_rgba_int(ev(s, "v.color"))[0] == 0x808080
    rec = next(r for r in s.rec.of("scene")[-1]["nodes"] if r["name"] == s.ns["v"]._name)
    assert rec["c"] == 0x808080


def test_bare_names_do_not_shadow(s):
    assert s.run("grey50 = 3"), s.rec.of("error")
    assert s.run('colorNames("r")')
    assert ev(s, "grey50") == 3 and ev(s, "grey51") == "grey51"
    assert s.run('colorNames("R")')                               # again, any case: still the variable
    assert ev(s, "grey50") == 3
    assert s.run('colorNames("default")')
    assert ev(s, "grey50") == 3                                    # dropping doesn't take the variable


def test_exports_write_resolved_colors(s, tmp_path):
    f = tmp_path / "r.gdf"
    f.write_text("nodedef> name,color VARCHAR\na,grey66\nb,firebrick3\nedgedef> node1,node2\na,b\n")
    assert s.run('colorNames("r")')
    assert s.run(f"makeFromGDF({str(f)!r})"), s.rec.of("error")
    out = gdf.write(s.graph)
    assert "168,168,168" in out and "205,38,38" in out and "grey66" not in out


def test_exports_write_shared_names_in_the_current_mode(s, tmp_path):
    assert s.run('colorNames("r")')
    assert s.run("g.nodes[0].color = gray"), s.rec.of("error")
    f = tmp_path / "gray.gdf"
    f.write_text(gdf.write(s.graph))
    assert s.run('colorNames("default")')
    assert s.run(f"makeFromGDF({str(f)!r})"), s.rec.of("error")
    assert colors.parse(s.graph._nodes_list()[0].color) == (190, 190, 190, 255)   # R's gray, read back in default mode
    assert s.run("g.nodes[0].color = gray")
    assert "128,128,128" in gdf.write(s.graph)                     # GUESS's gray in default mode
    assert "dandelion" in gdf.write(s.graph)                       # names with one meaning stay names


def test_saved_session_records_the_mode(s):
    assert s.run('colorNames("r")')
    s.graph._nodes_list()[0]._vals["color"] = "grey66"           # as a reader might store it
    data = json.loads(json.dumps(persist.serialize(s)))
    assert data["colorNames"] == "r"
    assert s.run('colorNames("default")')
    assert "colorNames" not in persist.serialize(s)
    persist.load(s, data)
    assert s.color_mode == "r" and "grey66" in s.ns
    assert colors.to_rgba_int(s.graph._nodes_list()[0].color)[0] == 0xA8A8A8
