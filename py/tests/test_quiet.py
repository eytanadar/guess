"""A trailing `;` silences a statement's routine notes (model.note), not its warnings,
errors or print(); and console output says which top-level line made it."""
from guess import compiler, model
from tests.test_gython import s  # noqa: F401  (fixture)

UMAN = "makeUMAN(18, 30, 40, 83, exact=true, seed={k}, layout=false)"


def cell(sess, code):
    sess.current_cell = 1
    sess.rec.clear()
    ok = sess.run(code)
    return ok, "".join(m["text"] for m in sess.rec.of("text"))


def test_note_prints_unless_quiet(capsys):
    model.note("made 3 nodes")
    with model._Quiet():
        model.note("hidden")
        with model._Quiet():
            model.note("hidden too")
        model.note("still hidden")
    model.note("shown")
    assert capsys.readouterr().out == "made 3 nodes\nshown\n" and model.QUIET[0] == 0


def test_semicolon_silences_notes(s):
    ok, out = cell(s, UMAN.format(k=1))
    assert ok and "generated makeUMAN" in out
    ok, out = cell(s, UMAN.format(k=1) + ";")
    assert ok and "generated makeUMAN" not in out


def test_nested_in_a_loop(s):
    code = f"for k in range(5):\n    {UMAN.format(k='k')};\n    print('round', k)\n"
    ok, out = cell(s, code)
    assert ok and "generated" not in out and out.count("round") == 5
    ok, out = cell(s, code.replace(");\n", ")\n"))
    assert ok and out.count("generated makeUMAN") == 3 and out.count("more notes like that hidden") == 1


def test_warnings_errors_and_print_still_show(s):
    def noisy():
        model.note("routine")
        print("note: something the user should know")
        print("warning: a warning")
    s.ns["noisy"] = noisy
    ok, out = cell(s, "noisy(); print('mine');")
    assert ok and out == "note: something the user should know\nwarning: a warning\nmine\n"
    ok, _ = cell(s, "makeUMAN(18, 1, 1, 1, exact=true);")
    assert not ok and s.rec.of("error")
    assert model.QUIET[0] == 0           # an error inside the statement doesn't leave it quiet


def test_only_simple_statements_on_quiet_rows_are_wrapped():
    src = "for k in range(3):\n    f(k);\n    g(k)\nh()\nx = 1;\n"
    py = compiler.to_python(src)
    assert py.count("__quiet__") == 1 and "with __quiet__():\n        f(k)" in py


def test_output_names_its_line(s):
    s.current_cell = 1
    s.rec.clear()
    assert s.run("print('a')\nv = 2\nprint('b')\nfor k in range(2):\n    print(k)")
    lines = [(m["text"], m.get("at")) for m in s.rec.of("text") if m["text"] != "\n"]
    assert lines == [("a", 1), ("b", 3), ("0", 4), ("1", 4)]
