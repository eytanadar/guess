"""The console's progress ring (docs/archive/PROGRESS_PLAN.md): progress() throttling and spans,
the compiler's __at__ line markers, and that the markers leave line numbers, errors,
history() and saved code as they were."""
import ast
import time

import pytest

from guess import compiler, model
from tests.test_gython import s  # noqa: F401  (fixture)
from tests.test_saom import W, sampson


@pytest.fixture
def sent():
    out = []
    model.progress_start(out.append)
    yield out
    model.progress_start(None)


def cell(sess, code, n=1):
    sess.current_cell = n
    sess.rec.clear()
    ok = sess.run(code)
    return ok, sess.rec


def fracs(rec):
    return [m["frac"] for m in rec.of("progress")]


def test_throttled_before_any_message(sent):
    t0 = time.monotonic()
    for i in range(200_000):
        model.progress(i, 200_000)
    secs = time.monotonic() - t0
    assert 1 <= len(sent) <= secs / model.PROGRESS_EVERY + 2


def test_silent_without_a_console_cell():
    model.progress_start(None)
    model.progress(1, 2)
    model.at_line(3)           # nothing to send to: returns quietly


def test_nested_spans_stay_monotone(sent, monkeypatch):
    monkeypatch.setattr(model, "PROGRESS_EVERY", 0.0)
    for k in range(4):
        with model.progress_span(k / 4, (k + 1) / 4):
            for i in model.progress_range(10):
                with model.progress_span(i / 10, (i + 1) / 10):
                    model.progress(1, 2)
    f = [m["frac"] for m in sent]
    assert f == sorted(f) and f[0] == 0 and f[-1] > 0.95


def marked(src):
    tree = compiler.transform(src)
    compiler.add_markers(tree, lambda name: name in ("frLayout", "print"))
    return tree


def markers(tree):
    return sorted((n.value.args[0].value, len(n.value.args), n.lineno) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
            and getattr(n.value.func, "id", "") == "__at__")


def test_markers_at_top_level_and_in_top_level_loops():
    src = ("x = 1\n"
           "for i in range(3):\n"
           "    y = abs(i)\n"
           "    print(i)\n"
           "for i in range(10):\n"
           "    x = i\n"
           "def f():\n"
           "    a = len([])\n"
           "    return a\n"
           "if x:\n"
           "    print(x)\n"
           "    print(x)\n")
    # (line, 1 = top-level / 2 = inside a loop, the marker's own line number)
    assert markers(marked(src)) == [(1, 1, 1), (2, 1, 2), (4, 2, 4), (5, 1, 5), (7, 1, 7), (10, 1, 10)]


def test_markers_keep_future_imports_first():
    tree = marked("from __future__ import annotations\nx = 1")
    assert isinstance(tree.body[0], ast.ImportFrom)
    compile(tree, "<console>", "exec")


def test_lines_are_sent_as_the_cell_runs(s):
    ok, rec = cell(s, "a = 1\nb = 2\n\nc = 3")
    assert ok and [m["line"] for m in rec.of("at")] == [1, 2, 4]
    start = rec.of("cellStart")[0]
    assert start["n"] == len(s.graph._nodes) and start["m"] == len(s.graph._edges)


def test_no_markers_outside_console_cells(s):
    s.rec.clear()
    s.current_cell = None
    assert s.run("a = 1\nb = 2")
    assert not s.rec.of("at") and not s.rec.of("cellStart")


def test_errors_history_and_saved_code_unchanged(s, tmp_path):
    code = "a = 1\nfor i in range(2):\n    b = i\n    c = len([i])\nd = nosuch + 1"
    ok, rec = cell(s, code)
    err = rec.of("error")[0]
    assert not ok and err["line"] == 5 and "__at__" not in err["text"]
    code = "def f():\n    return 1 / 0\n\nf()"
    ok, rec = cell(s, code, 2)
    err = rec.of("error")[0]
    assert err["line"] == 2 and "line 4, in <module>" in err["text"] and "line 2, in f" in err["text"]
    assert "__at__" not in err["text"]
    ok, rec = cell(s, "p = 2\nq = p * 3", 3)
    assert ok and s.executed[-1] == "p = 2\nq = p * 3"
    f = tmp_path / "h.py"
    assert s.run(f"saveHistory({str(f)!r})")
    assert "__at__" not in f.read_text()
    s.rec.clear()
    s.run("history()")
    assert "__at__" not in "".join(m["text"] for m in s.rec.of("text"))
    before = s.ns["bob"].size
    assert cell(s, "bob.size = 99\nbob.size = 98", 4)[0] and s.ns["bob"].size == 98
    assert cell(s, "undo()", 5)[0] and s.ns["bob"].size == before     # one undo step for the cell


def test_loop_lines_follow_the_slow_line(s, monkeypatch):
    monkeypatch.setattr(model, "AT_EVERY", 0.02)
    s.ns["nap"] = time.sleep
    s.system["nap"] = (time.sleep, "command")      # as GUESS's own commands are
    ok, rec = cell(s, "for i in range(6):\n    a = len([i])\n    nap(0.05)")
    lines = [m["line"] for m in rec.of("at")]
    assert ok and lines[0] == 1 and lines[-1] == 3


def test_layout_reports_progress(s, monkeypatch):
    monkeypatch.setattr(model, "PROGRESS_EVERY", 0.0)
    ok, rec = cell(s, "forceAtlas2Layout(iterations=50)")
    f = fracs(rec)
    assert ok and f == sorted(f) and f[-1] > 0.9
    assert rec.of("progress")[-1]["label"] == "iterations"


def test_saom_reports_its_phases(monkeypatch):
    monkeypatch.setattr(model, "PROGRESS_EVERY", 0.0)
    s = sampson()
    ok, rec = cell(s, f"f = saom(outdegree + recip, {W}, seed=1, phase3=100)")
    f = fracs(rec)
    assert ok, rec.of("error")
    assert f == sorted(f) and f[-1] > 0.9
    assert any("subphase" in (m["label"] or "") for m in rec.of("progress"))


WIRED = ["f = ergm(edges + mutual)",
         "ergmGOF(f, samples=20)",
         "simulateERGM(f, count=20)",
         "bergm(edges, iterations=40, burnin=10, aux=100)",
         "btergm(edges + mutual, states=['w1', 'w2', 'w3'], R=30)",
         "ergmm(edges, samples=1000, burnin=200, interval=1)",
         "cugTest('transitivity', samples=30)",
         "qapCorrelation(like1, like2, permutations=30)",
         "outbreaks(30, show=False)",
         "richClub(trials=5, show=False)",
         "clusterSignificance(samples=5)",
         "motifCensus(trials=5)",
         f"saomGOF(saom(outdegree + recip, {W}, seed=1, phase3=50), samples=200)",
         f"saom(outdegree + recip, {W}, seed=1, phase3=50, method='ml')",
         f"saom(outdegree + recip, {W}, seed=1, phase3=50, method='bayes')"]


@pytest.fixture(scope="module")
def monks():
    s = sampson()
    s.rec.clear()
    return s


@pytest.mark.parametrize("code", WIRED)
def test_long_commands_report_progress(monks, code, monkeypatch):
    monkeypatch.setattr(model, "PROGRESS_EVERY", 0.0)
    if "f," in code and "f" not in monks.ns:
        assert cell(monks, WIRED[0])[0]
    ok, rec = cell(monks, code)
    f = fracs(rec)
    assert ok, rec.of("error")
    assert f and max(f) >= 0.75
