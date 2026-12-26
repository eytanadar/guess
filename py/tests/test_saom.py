"""saom (docs/SAOM_PLAN.md step 1): each effect's change for the deciding actor against
brute-force recomputation of the manual's definitions, recovery of known effects from a
simulated panel, Sampson's three waves, the DSL's scoping and errors, the convergence flag."""
import math
from pathlib import Path

import numpy as np
import pytest

from guess import saom as S
from guess.formula import Term
from guess.model import GuessError
from tests.test_small_batch import _s, ev

SAMPSON = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "sampson.gdf"
W = "waves=['w1', 'w2', 'w3']"


def sampson():
    s = _s()
    assert s.run(f"makeFromGDF({str(SAMPSON)!r})\nsaveState('all')\n"
                 "for k in [1, 2, 3]:\n    loadState('all')\n    remove(eval('like%d' % k) == false)\n"
                 "    saveState('w%d' % k)"), s.rec.of("error")
    s.rec.clear()
    return s


# ---- brute force: the manual's definitions, written as loops -------------------------------

def brute(name, x, i, v, w):
    n = len(x)
    ind, outd = x.sum(0), x.sum(1)
    J = [j for j in range(n) if j != i]
    vc = v - v.mean()
    sim = 1 - np.abs(v[:, None] - v[None, :]) / (v.max() - v.min())
    off = ~np.eye(n, dtype=bool)
    a = 0.69
    return {
        "outdegree": outd[i], "recip": sum(x[i, j] * x[j, i] for j in J),
        "transTrip": sum(x[i, j] * x[i, h] * x[h, j] for j in J for h in J if h != j),
        "transTies": sum(x[i, j] * max([x[i, h] * x[h, j] for h in J if h != j] or [0]) for j in J),
        "cycle3": sum(x[i, j] * x[j, h] * x[h, i] for j in J for h in J if h != j),
        "gwespFF": sum(x[i, j] * math.exp(a) * (1 - (1 - math.exp(-a)) ** sum(x[i, h] * x[h, j] for h in J if h != j))
                       for j in J),
        "inPop": sum(x[i, j] * ind[j] for j in J), "inPopSqrt": sum(x[i, j] * math.sqrt(ind[j]) for j in J),
        "outPop": sum(x[i, j] * outd[j] for j in J), "outPopSqrt": sum(x[i, j] * math.sqrt(outd[j]) for j in J),
        "inAct": outd[i] * ind[i], "inActSqrt": outd[i] * math.sqrt(ind[i]),
        "outAct": outd[i] ** 2, "outActSqrt": outd[i] ** 1.5,
        "egoX(v)": sum(x[i, j] * vc[i] for j in J), "altX(v)": sum(x[i, j] * vc[j] for j in J),
        "simX(v)": sum(x[i, j] * (sim[i, j] - sim[off].mean()) for j in J),
        "sameX(v)": sum(x[i, j] * (v[i] == v[j]) for j in J),
        "egoXaltX(v)": sum(x[i, j] * vc[i] * vc[j] for j in J),
        "X(w)": sum(x[i, j] * (w[i, j] - w[off].mean()) for j in J),
        "recip:egoX(v)": sum(x[i, j] * x[j, i] * vc[i] for j in J),
        "transTrip:egoX(v)": vc[i] * sum(x[i, j] * x[i, h] * x[h, j] for j in J for h in J if h != j),
        "inPop:altX(v)": sum(x[i, j] * ind[j] * vc[j] for j in J),
    }[name]


NAMES = ["outdegree", "recip", "transTrip", "transTies", "cycle3", "gwespFF", "inPop", "inPopSqrt", "outPop",
         "outPopSqrt", "inAct", "inActSqrt", "outAct", "outActSqrt", "egoX(v)", "altX(v)", "simX(v)", "sameX(v)",
         "egoXaltX(v)", "X(w)", "recip:egoX(v)", "transTrip:egoX(v)", "inPop:altX(v)"]


def toy(n=8, seed=0):
    rng = np.random.default_rng(seed)
    x = (rng.random((n, n)) < 0.35).astype(float)
    np.fill_diagonal(x, 0)
    v = rng.integers(1, 5, n).astype(float)
    w = rng.random((n, n))
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), lambda nm: w, ["a", "b"])
    return x, v, w, data


@pytest.mark.parametrize("seed", [0, 1])
def test_changes_match_brute_force(seed):
    x, v, w, data = toy(seed=seed)
    n = len(x)
    _rates, effs = S.effects(" + ".join(NAMES), data)
    for e, name in zip(effs, NAMES):
        W_ = S._Whole(x[None])
        stat = e.stat(W_)[0] if e.stat is not None else None
        for i in range(n):
            base = brute(name, x, i, v, w)
            if stat is not None:
                assert stat[i] == pytest.approx(base), (name, i)
            row = e.row(S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None]))[0]
            for j in range(n):
                if j == i:
                    continue
                y = x.copy()
                y[i, j] = 1 - y[i, j]
                assert (1 - 2 * x[i, j]) * row[j] == pytest.approx(brute(name, y, i, v, w) - base), (name, i, j)
        total = S.statistics([e], x[None], x[None])[0, 0]
        assert total == pytest.approx(sum(brute(name, x, i, v, w) for i in range(n))), name


def test_creation_and_maintenance_statistics():
    x0, v, w, data = toy(seed=2)
    x1 = x0.copy()
    x1[0, 1], x1[2, 3], x1[1, 0] = 1 - x1[0, 1], 1 - x1[2, 3], 1 - x1[1, 0]
    _r, (ev_, cr, mt) = S.effects("recip + creation(recip) + maintenance(recip)", data)
    z = S.statistics([ev_, cr, mt], x0[None], x1[None])[0]
    made = (1 - x0) * x1
    lost = x0 * (1 - x1)
    assert z[1] == (made * x1.T).sum() and z[2] == -(lost * x0.T).sum()


def test_simulated_panel_recovers_its_effects():
    n, rng = 16, np.random.default_rng(3)
    x = (rng.random((n, n)) < 0.2).astype(float)
    np.fill_diagonal(x, 0)
    v = rng.integers(0, 2, n).astype(float)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"])
    rates, effs = S.effects("outdegree + recip + altX(v)", data)
    truth = np.array([4.0, -1.4, 1.5, 0.8])
    waves = [x]
    for _ in range(2):                          # chained: each wave from the one before
        data.Y = [waves[-1], waves[-1]]
        waves.append(S.simulate(data, rates, effs, truth, 1, rng, keep=True)[2][0][0])
    data.Y = waves
    data.z = np.concatenate([[np.abs(waves[m + 1] - waves[m]).sum() for m in range(2)],
                             sum(S.statistics(effs, waves[m][None], waves[m + 1][None])[0] for m in range(2))])
    theta0 = np.array([4.0, 4.0, -1.0, 0.0, 0.0])
    theta, cov, _D, t, overall, _n = S.estimate(data, rates, effs, theta0, np.ones(5, bool),
                                                np.random.default_rng(1), n3=200)
    se = np.sqrt(np.diag(cov))
    assert overall < 0.3 and (np.abs(t) < 0.2).all()
    assert (np.abs(theta[2:] - truth[1:]) < 2.5 * se[2:]).all(), (theta, se)


def test_sampson_fit_converges_and_prints():
    s = sampson()
    f = ev(s, f"saom(outdegree + recip + transTrip + fix(cycle3, 0.3), {W}, seed=1, phase3=300)")
    assert f.converged and f.maxratio <= 0.25
    assert list(f.coef) == ["rate 1", "rate 2", "outdegree", "recip", "transTrip", "fix(cycle3, 0.3)"]
    assert f.coef["recip"] > 0 and f.coef["outdegree"] < 0 and f.coef["fix(cycle3, 0.3)"] == 0.3
    assert f.se["fix(cycle3, 0.3)"] is None and all(e > 0 for k, e in f.se.items() if not k.startswith("fix"))
    text = repr(f)
    assert "Rate parameters:" in text and "eval reciprocity" in text and "Overall maximum convergence ratio" in text
    assert repr(f.model) == "outdegree + recip + transTrip + fix(cycle3, 0.3)"
    assert s.run("names = simulateSAOM(__r, seed=2)"), s.rec.of("error")
    assert s.ns["names"] == ["sim2", "sim3"] and "sim3" in s.graph.states


def test_string_formula_and_wrappers():
    _x, _v, _w, data = toy()
    _r, effs = S.effects("outdegree + creation(recip) + maintenance(recip + transTrip) + fix(transTies, 0) + "
                         "recip:egoX(v)", data)
    assert [e.key for e in effs] == ["outdegree", "creation(recip)", "maintenance(recip)", "maintenance(transTrip)",
                                     "fix(transTies, 0)", "recip:egoX(v)"]
    assert [e.kind for e in effs][1:4] == ["creation", "maintenance", "maintenance"] and effs[4].fixed == 0


def test_dsl_scoping_and_errors():
    s = sampson()
    m = ev(s, "model(edges)")                           # the ERGM's model(): unchanged
    assert repr(m) == "edges"
    assert repr(ev(s, "saom.recip + saom.egoX(cloisterville)")) == "recip + egoX(cloisterville)"
    assert isinstance(ev(s, "saom.gwespFF(50)"), Term)
    for code, msg in [(f"saom(outdegree + mutual, {W})", "mutual is an ERGM term; in a SAOM use recip"),
                      (f"saom(edges, {W})", "in a SAOM use outdegree"),
                      ("ergm(edges + recip)", "recip is a SAOM effect (saom(...)); in an ERGM use mutual"),
                      (f"saom(outdegree + recipp, {W})", "did you mean recip"),
                      (f"saom('outdegree + mutual', {W})", "in a SAOM use recip"),
                      (f"saom(outdegree + transTrip:transTies, {W})", "an interaction needs"),
                      (f"saom(outdegree + rate(outdegree), {W})", "rate effects are rate(egoX(field))"),
                      ("saom(outdegree + recip, waves=['w1'])", "at least two waves"),
                      ("saom(outdegree + recip, waves=['w1', 'w1'])", "same network")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])
    comp = s.completions("saom(outdegree + tra")
    assert {"transTrip", "transTies"} <= set(comp["items"])
    assert "saom.recip" in s.command_docs()


def test_convergence_flag():
    f = S.SaomFit("t", ["rate 1", "outdegree"], ["rate period 1", "outdegree (density)"], ["", "eval"],
                  np.array([3.0, -1.0]), np.eye(2) * 0.01, np.array([False, False]), np.array([0.0, 0.3]), 0.31, [], 1)
    assert not f.converged and "Not converged" in repr(f)


def test_rsiena_data_in_the_loader_table(monkeypatch, tmp_path):
    from guess import connectors, statnetdata
    monkeypatch.setenv("HOME", str(tmp_path))
    urls = []
    monkeypatch.setattr(connectors, "http", lambda url, **kw: urls.append(url) or b"not it")
    assert statnetdata.find("s502") == ("RSiena", "RSiena.rda") and "s50a" in statnetdata.names()
    with pytest.raises(GuessError, match="sha256"):              # the pinned checksum guards the file
        statnetdata.fetch(None, "s501")
    assert urls == ["https://raw.githubusercontent.com/stocnet/rsiena/"
                    "1ce44728a0f997048cbeb32cbc1cef65b2a62446/data/RSiena.rda"]
