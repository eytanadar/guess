"""Model formulas as objects (docs/MODEL_DSL_PLAN.md): strings and objects give the
same Formula; the compiler scopes term names inside model calls; ergm.<term> works
anywhere; commands take formulas; errors name the term; the editor offers terms."""
import pytest

from guess import compiler
from guess.ergm import read_formula
from guess.formula import Formula, Term
from tests.test_ergm import florentine
from tests.test_small_batch import _s, ev


@pytest.fixture
def s():
    s = _s()
    florentine(s)
    assert s.run("addNodeField('rich', BOOLEAN, false)\n(wealth > 50).rich = true"), s.rec.of("error")
    s.rec.clear()
    return s


@pytest.mark.parametrize("text", [
    "edges", "edges + nodematch(rich) + gwesp(0.5)", "nodematch(rich, diff=true) + esp([0, 1])",
    'gwesp(0.5, type="OSP") + degree(1) + density', "offset(edges) + triangle",
    "sum + nonzero + B(edges + mutual, form=\"nonzero\")", "degrange(1, inf) + gwesp(fixed=false)",
    'nodefactor(dept, levels=["a", "b"])', "edgecov(other, \"weight\")", "nodecov(wealth) - nodecov(wealth) + edges"])
def test_strings_round_trip(text):
    f = read_formula(text)
    assert isinstance(f, Formula) and read_formula(repr(f)) == f


def test_objects_equal_strings_and_print_back(s):
    obj = ev(s, 'model(edges + nodematch(rich, diff=true) + gwesp(0.5, type="OSP") + degree(1) + offset(triangle))')
    text = 'edges + nodematch(rich, diff=true) + gwesp(0.5, type="OSP") + degree(1) + offset(triangle)'
    assert obj == read_formula(text) and repr(obj) == text
    assert ev(s, f"model({text!r})") == obj
    assert ev(s, "ergm.edges + ergm.nodematch(rich) + ergm.gwesp(0.5)") == read_formula("edges + nodematch(rich) + gwesp(0.5)")


def test_term_position_and_argument_position(s):
    py = compiler.to_python("ergm(edges + nodecov(degree) + degree(1) + density)")
    assert "__gterm__('terms', 'degree', lambda: degree, 'degree(1)', 1)" in py
    assert "__garg__('degree', lambda: degree)" in py               # the argument is the field
    assert "__gterm__('terms', 'density', lambda: density, None)" in py
    # arithmetic inside a term's parentheses stays code; outside model calls nothing changes
    assert "__garg__" not in compiler.to_python("ergm(nodecov(age / 10))") and "age / 10" in compiler.to_python("ergm(nodecov(age / 10))")
    assert compiler.to_python("x = degree + density()") == "x = degree + density()"
    f = ev(s, "model(edges + nodecov(degree) + degree(1) + density)")
    assert repr(f) == "edges + nodecov(degree) + degree(1) + density"
    assert ev(s, "type(degree).__name__") == "Field" and callable(ev(s, "density"))


def test_shadowing_notes_once_and_formula_variables_win(s):
    from guess import formula
    formula._NOTED.clear()
    s.run("model(degree(1) + density + degree(2))")
    notes = [m["text"] for m in s.rec.of("text") if "note:" in m["text"]]
    assert len(notes) == 2 and "the field degree" in notes[0] and "the command density()" in notes[1]
    s.rec.clear()
    s.run("model(degree(3))")
    assert not [m for m in s.rec.of("text") if "note:" in m["text"]]
    assert s.run("base = model(edges + triangle)\ntriangle = model(edges + mutual)"), s.rec.of("error")
    assert repr(ev(s, "model(base + kstar(2))")) == "edges + triangle + kstar(2)"
    assert repr(ev(s, "model(triangle + kstar(2))")) == "edges + mutual + kstar(2)"     # a formula variable
    assert s.run("isolates = 5")
    assert repr(ev(s, "model(edges + isolates)")) == "edges + isolates"                 # shadowed by the term


def test_update_by_plus_and_minus(s):
    assert s.run("f = ergm(edges + nodematch(rich))"), s.rec.of("error")
    assert repr(ev(s, "f.model")) == "edges + nodematch(rich)"
    assert repr(ev(s, "model(f.model + nodecov(wealth))")) == "edges + nodematch(rich) + nodecov(wealth)"
    assert repr(ev(s, "model(f.model - nodematch(rich))")) == "edges"
    f2 = ev(s, "ergm(f.model + nodecov(wealth))")
    assert list(f2.coef) == ["edges", "nodematch.rich", "nodecov.wealth"]


def test_fits_match_the_string_path(s):
    a = ev(s, 'ergm("edges + nodematch(rich) + nodecov(wealth)")')
    b = ev(s, "ergm(edges + nodematch(rich) + nodecov(wealth))")
    assert a.coef == b.coef and a.se == b.se
    c = ev(s, 'ergm("edges + triangle", constraints="bd(maxout=6) + edges", estimate="MPLE")')
    d = ev(s, "ergm(edges + triangle, constraints=bd(maxout=6) + edges, estimate='MPLE')")
    assert c.coef == d.coef
    e = ev(s, "ergm(offset(edges) + nodecov(wealth), offsetCoef=[-1.5])")
    assert e.coef["offset(edges)"] == -1.5 and e.coef == ev(s, 'ergm("offset(edges) + nodecov(wealth)", offsetCoef=[-1.5])').coef
    g = ev(s, "ergm(edges + nodematch(rich), constraints=Dyads(vary=nodematch(rich)))")
    assert g.coef == ev(s, 'ergm("edges + nodematch(rich)", constraints="Dyads(vary=nodematch(rich))")').coef


def test_ergm_stats(s):
    assert ev(s, "ergmStats(edges + triangle + kstar(2))") == {"edges": 20, "triangle": 3, "kstar2": 47}
    assert ev(s, "ergmStats(edges + triangle + kstar(2))") == ev(s, 'ergmStats("edges + triangle + kstar(2)")')
    assert s.run("Edge.n = 2\nsaveState('a')\nremove(g.edges[:5])\nsaveState('b')"), s.rec.of("error")
    rows = ev(s, "ergmStats(edges + triangle, states=['a', 'b'])").value
    assert [r["state"] for r in rows] == ["a", "b"] and rows[0]["edges"] == 20 and rows[1]["edges"] == 15
    assert ev(s, "ergmStats(sum + nonzero, response=n)") == {"sum": 30, "nonzero": 15}


def test_simulate_and_gof_from_a_formula(s):
    assert s.run("simulateERGM(edges + triangle, coef=[-2, 0.2], seed=1)"), s.rec.of("error")
    assert s.run("ergmGOF(edges, coef={'edges': -2}, samples=5)"), s.rec.of("error")
    assert not s.run("simulateERGM(edges)")
    assert "needs the coefficients" in s.rec.of("error")[-1]["text"]


def test_tergm_takes_formulas():
    s = _s()
    florentine(s)
    assert s.run("saveState('w0')\nremove(g.edges[:3])\nsaveState('w1')"), s.rec.of("error")
    a = ev(s, 'tergm("edges", "edges", ["w0", "w1"])')
    b = ev(s, "tergm(edges, edges, ['w0', 'w1'])")
    assert a.coef == b.coef


@pytest.mark.parametrize("code, says", [
    ("ergm(edges + nodmatch(rich))", "unknown term 'nodmatch'; did you mean nodematch?"),
    ("ergm(\"edges + nodmatch(rich)\")", "unknown term 'nodmatch'; did you mean nodematch?"),
    ("model(edgez)", "unknown term 'edgez'"),
    ("ergm(edges + nodematch(clb))", "nodematch(clb): no node field 'clb'"),
    ("ergm(edges + nodematch(rich, dif=true))", "nodematch has no option dif="),
    ("ergm(edges, constraints=bd(maxot=3))", "bd has no option maxot="),
    ("ergm(edges, constraints=bdd(maxout=3))", "unknown constraint 'bdd'"),
    ("ergm.edges(1)(2)", "already has its arguments"),
])
def test_errors_name_the_term(s, code, says):
    assert not s.run(code)
    assert says in s.rec.of("error")[-1]["text"], s.rec.of("error")[-1]["text"]


def test_option_errors_are_found_when_compiling(s):
    with pytest.raises(SyntaxError) as e:
        compiler.to_python("x = 1\nergm(edges + gwesp(0.5, typ='OSP'))")
    assert e.value.lineno == 2 and e.value.offset == 25 and "gwesp has no option typ=" in str(e.value)


def test_strings_keep_working_through_saved_histories(s):
    assert s.run('f = ergm("edges + nodematch(rich)")\nprint(f.model)'), s.rec.of("error")
    assert isinstance(ev(s, "f.model"), Formula) and isinstance(ev(s, "ergm.gwesp"), Term)


def test_completions_offer_terms_then_fields(s):
    assert s.completions("ergm(edges + nodem")["items"][:2] == ["nodematch", "nodemix"]
    assert s.completions("ergm(edges + offset(tri")["items"][0] == "triangle"
    assert s.completions("ergm(edges, constraints=b")["items"][:3] == ["bd", "blockdiag", "blocks"]
    items = s.completions("ergm(edges + nodematch(")["items"]
    assert "wealth" in items and "rich" in items and "nodematch" not in items[:5]
    assert s.completions("ergm(edges + nodematch(rich, di")["items"][0] == "diff="
    assert s.completions("x = degr")["items"][0] != "degrange"         # outside model calls: as before


def test_docs_have_the_terms(s):
    docs = s.command_docs()
    assert docs["ergm.gwesp"].startswith("gwesp(decay)") and "ERGM term" in docs["ergm.gwesp"]
    assert "ergm" in docs["__formula_commands__"].split() and "model" in docs
    assert "geometrically weighted" in ev(s, "ergm.gwesp.__doc__")


def test_every_term_name_is_documented():
    import re
    from guess import ergm
    listed = {t.split("(")[0].strip() for t in re.split(r",(?![^()]*\))", ergm.TERMS)} | set(ergm.VTERM_NAMES) | {"triangles", "offset", "B"} | set(ergm.TERGM_OPS) | set(ergm.OPERATORS[:-1]) | set(ergm.MULTI_TERMS)
    assert listed == set(ergm.TERM_DOCS)
