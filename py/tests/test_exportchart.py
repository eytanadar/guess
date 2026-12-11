"""exportChart / chart.save: which chart, which format."""
from tests.test_small_batch import _s


def _ex(s):
    return [m for m in s.rec.msgs if m.get("type") == "exportChart"]


def test_export_chart_picks_the_chart_and_format():
    s = _s()
    assert not s.run("exportChart()")                                  # nothing to save yet
    assert s.run('c = plotHistogram(degree)\nplotSizes(dept)\nc.save("d.pdf")'), s.rec.of("error")
    assert _ex(s)[-1] == {"type": "exportChart", "id": "chart:bar:Histogram of degree", "format": "pdf", "name": "d.pdf"}
    assert s.run('exportChart(None, "x/new.SVG")')                     # the newest; path dropped
    m = _ex(s)[-1]
    assert m["id"] != "chart:bar:Histogram of degree" and m["format"] == "svg" and m["name"] == "new.SVG"
    assert s.run('exportChart("Histogram of degree", "t.png")') and _ex(s)[-1]["id"] == "chart:bar:Histogram of degree"   # by title
    assert not s.run('exportChart("nope", "t.png")') and "no chart called" in str(s.rec.of("error"))
    assert not s.run('exportChart(c, "t.jpg")') and ".svg, .png, .pdf or .json" in str(s.rec.of("error"))
