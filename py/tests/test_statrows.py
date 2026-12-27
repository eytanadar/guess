"""Statistical results in one shape: fit >> table, table(fit), old column names as aliases, compareModels()."""
import pytest

from guess.statrows import Row, rows_of
from tests.test_ergmgp import _s as florentine
from tests.test_saom import W, sampson
from tests.test_small_batch import ev

LEAD = ["effect", "estimate", "se"]


def cols(s, code):
    """The columns of the table code prints."""
    s.rec.clear()
    assert s.run(code), s.rec.of("error")
    return [seg["tbl"]["cols"] for m in s.rec.of("out") for seg in m["segs"] if "tbl" in seg][-1]


def test_row_aliases():
    r = Row(effect="edges", estimate=1.0, se=0.5, lower=0.1, upper=2.0, tratio=0.01, onestep=1.2)
    assert (r["term"], r["mean"], r["std.error"], r["sd"], r["2.5%"], r["97.5%"], r["t-ratio"], r["one-step"]) == \
        ("edges", 1.0, 0.5, 0.5, 0.1, 2.0, 0.01, 1.2)
    assert r.get("std.error") == 0.5 and r.get("nope", 3) == 3 and list(r) == list(r.keys())
    assert "std.error" in r and "se" in r and "nope" not in r          # old names answer `in` too
    with pytest.raises(KeyError):
        r["nope"]
    assert Row(effect="x", sd=2)["sd"] == 2                 # a real column wins over its alias


def test_ergm_family_rows():
    s = florentine()
    assert s.run("m1 = ergm(edges)\nm2 = ergm(edges + triangle, estimate='MPLE')\n"
                 "b = bergm(edges, iterations=200, burnin=50)")
    assert cols(s, "m1 >> table") == LEAD + ["z", "p"] == cols(s, "table(m1)")
    assert "rows: fit >> table" in repr(ev(s, "m1"))
    assert cols(s, "b >> table")[:5] == LEAD + ["lower", "upper"]
    r = ev(s, "m1").table[0]
    assert r["std.error"] == r["se"] and r["term"] == "edges"


def test_compare():
    s = florentine()
    assert s.run("m1 = ergm(edges)\nm2 = ergm(edges + triangle, estimate='MPLE')")
    rows = list(ev(s, "compareModels([m1, m2], names=['a', 'b'])"))
    assert list(rows[0]) == ["effect", "a estimate", "a se", "b estimate", "b se"]
    by = {r["effect"]: r for r in rows}
    assert by["triangle"]["a estimate"] is None and by["triangle"]["b se"] is not None
    assert by["n"]["a estimate"] == 15 and by["AIC"]["a estimate"] is not None
    assert cols(s, "compareModels([m1, m2]) >> table")[1] == "m1 estimate"
    assert not s.run("compareModels([m1, 3])") and not s.run("compareModels([m1, m2], names=['x'])")


def test_saom_rows_and_tests():
    s = sampson()
    assert s.run(f"f = saom(outdegree + recip + test(transTrip), {W}, seed=1, phase3=200)"), s.rec.of("error")
    f = s.ns["f"]
    rows = f.table
    assert list(rows[-1])[:7] == LEAD + ["z", "p", "tratio", "onestep"]
    assert rows[0]["z"] is None and rows[-2]["p"] is not None     # no test of a period rate
    assert rows[-1]["t-ratio"] == rows[-1]["tratio"] and rows[-1]["std.error"] == rows[-1]["se"]
    assert cols(s, "f >> table") == list(rows[-1])
    assert cols(s, "saomTest(f)")[:3] == ["effect", "z", "p"]
    assert cols(s, "saomTest(f, recip)") == LEAD + ["p", "chi-squared", "df"]
    assert f.tests[0]["one-step"] == f.tests[0]["onestep"]


def test_saom_bayes_rows():
    s = sampson()
    f = ev(s, f"saom(outdegree + recip, {W}, seed=1, method='bayes', phase3=40)")
    r = f.rows()[-1]
    assert list(r) == LEAD + ["lower", "upper"] and r["lower"] < r["estimate"] < r["upper"]


def test_regression_dicts_pipe():
    out = {"coefficients": {"intercept": {"coef": 1.0, "std": None, "p": None},
                            "x": {"coef": 2.0, "se": 0.5, "z": 4.0, "p": 0.01, "exp": 7.4}},
           "rho": {"coef": 0.3, "se": 0.1, "z": 3.0, "p": 0.003}, "logLik": -10.0}
    rows = rows_of(out)
    assert [list(r) for r in rows] == [["effect", "estimate", "p", "std"], ["effect", "estimate", "se", "z", "p", "exp"],
                                       ["effect", "estimate", "se", "z", "p"]]
    assert rows_of({"r": 0.2}) is None and rows_of([1, 2]) is None
