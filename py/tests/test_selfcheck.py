"""selfCheck() passes here: a change to a seeded generator, layout, clustering or estimator must
update selfcheck.EXPECTED in the same commit (the browser gives the same values: e2e/selfcheck.spec.ts)."""
from guess import Session
from tests.test_gython import Recorder

SAMPLE = __import__("pathlib").Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf"


def test_selfcheck_passes_and_puts_the_graph_back(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rec = Recorder()
    s = Session(rec)
    assert s.run(f"makeFromGDF({str(SAMPLE)!r})\nselfCheck()"), rec.of("error")
    text = "".join(m.get("text", "") for m in rec.of("text"))
    assert "0 failed" in text, text
    log = next(tmp_path.glob("guess-selfcheck-*.log")).read_text(encoding="utf-8")
    assert "[ ] Double-clicking a .guess file" in log
    assert [ln for ln in log.splitlines() if ln.startswith("FAIL")] == []
    assert s.ns["graphNames"]() == ["main"] and len(s.graph._nodes) == 402
