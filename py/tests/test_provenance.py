import hashlib

from guess.provenance import sparkline
from tests.test_small_batch import _s, ev


def test_graphs_remember_where_they_came_from(tmp_path):
    s = _s()
    src = ev(s, "g.source")                                    # the sample, loaded by the fixture
    assert src["file"] == "sample.gdf" and src["command"].startswith("makeFromGDF(")
    data = open(src["command"][len("makeFromGDF('"):-2], "rb").read()
    assert src["sha256"] == hashlib.sha256(data).hexdigest() and src["bytes"] == len(data)
    assert s.run("makeErdosRenyiRandom(20, 0.1)")
    assert ev(s, "g.source['command']") == "makeErdosRenyiRandom(20, 0.1)" and "file" not in ev(s, "g.source")
    path = tmp_path / "s.guess"
    assert s.run(f"saveSession({str(path)!r})\nmakeSample('karate')"), s.rec.of("error")
    assert ev(s, "g.source['command']") == "makeSample('karate')"
    assert s.run(f"makeFromSession({str(path)!r})"), s.rec.of("error")
    assert ev(s, "g.source['command']") == "makeErdosRenyiRandom(20, 0.1)"   # the saved source, not the session file
    assert s.run("graphStats()") and "makeErdosRenyiRandom(20, 0.1)" in s.rec.of("text")[-2]["text"]
    assert s.run("report()") and "Source: makeErdosRenyiRandom" in "".join(m["text"] for m in s.rec.of("text"))


def test_sparkline():
    assert sparkline([]) == ""
    assert sparkline([0, 1, 1, 1, 3]) == "▃█ ▃"
