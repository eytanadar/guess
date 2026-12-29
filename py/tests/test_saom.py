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
    # non-dyadic effects weigh each tie by its own term of s_i = sum_j x_ij w_ij (as RSiena's targets):
    # transTrip w_ij = two-paths i -> h -> j (end for ties made, start for ties dropped); outAct w_ij = outdeg_i (start)
    _r, effs = S.effects("creation(transTrip + outAct) + maintenance(transTrip + outAct)", data)
    z = S.statistics(effs, x0[None], x1[None])[0]
    assert list(z) == pytest.approx([(made * (x1 @ x1)).sum(), (made * x0.sum(1)[:, None]).sum(),
                                     -(lost * (x0 @ x0)).sum(), -(lost * x0.sum(1)[:, None]).sum()])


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
                      (f"saom(outdegree + rate(recip), {W})", "rate effects are rate(egoX(field))"),
                          (f"saom(outRate + recip, {W})", "write rate(outRate)"),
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


# ---- step 2: a behaviour co-evolving with the network -----------------------------------------

def behaviour_toy(n=8, seed=0):
    """A network and a behaviour z (1 to 4) in two waves, and a covariate v."""
    rng = np.random.default_rng(seed)
    x = (rng.random((n, n)) < 0.35).astype(float)
    np.fill_diagonal(x, 0)
    zw = [rng.integers(1, 5, n).astype(float) for _ in range(2)]
    v = rng.integers(0, 3, n).astype(float)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"], waves=lambda nm: zw)
    return x, zw, v, data


def brute_behaviour(name, x, i, z, v, mean, r, sbar):
    """Actor i's behaviour statistic (the manual's section 13.2), z raw."""
    n = len(x)
    zc, vc = z - mean, v - v.mean()
    J = [j for j in range(n) if j != i and x[i, j]]
    sims = [1 - abs(z[i] - z[j]) / r - sbar for j in J]
    return {"linear": zc[i], "quad": zc[i] ** 2, "totSim": sum(sims), "avSim": sum(sims) / len(J) if J else 0,
            "avAlt": zc[i] * sum(zc[j] for j in J) / len(J) if J else 0, "indeg": zc[i] * x[:, i].sum(),
            "outdeg": zc[i] * x[i].sum(), "effFrom(v)": zc[i] * vc[i]}[name]


BEH = ["linear", "quad", "avSim", "totSim", "avAlt", "indeg", "outdeg", "effFrom(v)"]


@pytest.mark.parametrize("seed", [0, 1])
def test_behaviour_changes_match_brute_force(seed):
    x, zw, v, data = behaviour_toy(seed=seed)
    n = len(x)
    _r, effs = S.effects(f"outdegree + Behaviour(z, {' + '.join(BEH)})", data)
    b = data.beh
    both = np.concatenate(zw)
    assert b.mean == pytest.approx(np.mean([w.mean() for w in zw])) and b.r == both.max() - both.min()
    off = ~np.eye(n, dtype=bool)
    assert b.sbar == pytest.approx((1 - np.abs(zw[0][:, None] - zw[0][None, :]) / b.r)[off].mean())
    z = zw[1]
    for e, name in zip(effs[1:], BEH):
        assert e.key == f"z: {name}"
        for i in range(n):
            for d in (-1, 1):
                y = z.copy()
                y[i] += d
                got = e.beh(x[i][None], x[:, i][None], (z - b.mean)[None], np.array([y[i] - b.mean]), np.array([i]))[0]
                assert got == pytest.approx(brute_behaviour(name, x, i, y, v, b.mean, b.r, b.sbar)), (name, i, d)
        total = S.statistics([e], x[None], x[None], zw[0] - b.mean, (z - b.mean)[None])[0, 0]
        assert total == pytest.approx(sum(brute_behaviour(name, x, i, z, v, b.mean, b.r, b.sbar) for i in range(n)))


def test_network_effects_follow_the_behaviour():
    """egoX(z), altX(z), simX(z), sameX(z) read z as it is now (a ministep) and at the period's start
    (the statistics); the behaviour's statistics read the network at the start."""
    x, zw, v, data = behaviour_toy(seed=3)
    n = len(x)
    names = ["egoX(z)", "altX(z)", "simX(z)", "sameX(z)", "egoXaltX(z)"]
    _r, effs = S.effects(" + ".join(names) + " + Behaviour(z, outdeg)", data)
    b = data.beh
    zc = [w - b.mean for w in zw]
    sim = 1 - np.abs(zw[1][:, None] - zw[1][None, :]) / b.r - b.sbar
    want = {"egoX(z)": lambda i, j: zc[1][i], "altX(z)": lambda i, j: zc[1][j], "simX(z)": lambda i, j: sim[i, j],
            "sameX(z)": lambda i, j: float(zw[1][i] == zw[1][j]), "egoXaltX(z)": lambda i, j: zc[1][i] * zc[1][j]}
    for e, name in zip(effs, names):
        for i in range(n):
            row = e.row(S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None], zc[1][None]))[0]
            assert [row[j] for j in range(n) if j != i] == pytest.approx([want[name](i, j) for j in range(n) if j != i])
    x1 = x.copy()
    x1[0, 1] = 1 - x1[0, 1]
    z0 = S.statistics(effs, x[None], x1[None], zc[0], zc[1][None])[0]
    assert z0[0] == pytest.approx((x1.sum(1) * zc[0]).sum())            # egoX: the new network, the old behaviour
    assert z0[-1] == pytest.approx((x.sum(1) * zc[1]).sum())            # outdeg: the old network, the new behaviour


def test_simulated_behaviour_recovers_its_effects():
    """A panel simulated with known behaviour effects (network effects held at their values)."""
    n, rng = 24, np.random.default_rng(1)
    x = (rng.random((n, n)) < 0.15).astype(float)
    np.fill_diagonal(x, 0)
    zw = [rng.integers(1, 6, n).astype(float)]
    zw.append(np.clip(zw[0] + 1, 1, 5))
    zw.append(zw[0])
    data = S.Data([str(k) for k in range(n)], [x, x, x], None, None, ["a", "b", "c"], waves=lambda nm: zw)
    form = "outdegree + recip + Behaviour(z, linear + avSim)"
    rates, effs = S.effects(form, data)
    data.beh.only = [0, 0]                      # z only rises in the made-up first period: let it move both ways
    truth = np.array([1.0, 1.0, 3.0, 3.0, -1.5, 1.5, 0.3, 4.0])
    waves, zs = [x], [zw[0]]
    for _ in range(2):                          # chained: each wave from the one before
        data.Y, data.beh.waves = [waves[-1]] * 3, [zs[-1]] * 3
        ends, zends = S.simulate(data, rates, effs, truth, 1, rng, keep=True)[2:]
        waves.append(ends[0][0])
        zs.append(zends[0][0])
    zw[:] = zs
    data.Y = waves
    rates, effs = S.effects(form, data)
    zc = [w - data.beh.mean for w in zs]
    data.z = np.concatenate([[np.abs(waves[m + 1] - waves[m]).sum() for m in range(2)],
                             [np.abs(zs[m + 1] - zs[m]).sum() for m in range(2)],
                             sum(S.statistics(effs, waves[m][None], waves[m + 1][None], zc[m], zc[m + 1][None])[0]
                                 for m in range(2))])
    theta0 = np.where(np.arange(8) < 6, truth, 0.0)
    theta0[2:4] = 2.0
    free = np.array([False, False, True, True, False, False, True, True])
    theta, cov, _D, t, overall, _n = S.estimate(data, rates, effs, theta0, free, np.random.default_rng(1), n3=200)
    se = np.sqrt(np.diag(cov))
    assert overall < 0.3 and (np.abs(t[free]) < 0.2).all()
    assert (np.abs(theta - truth)[free] < 2.5 * se[free]).all(), (theta, se)


def behaviour_sampson():
    """Sampson's waves with a made-up behaviour (1 to 3) that moves a step in some monks."""
    s = sampson()
    code = ("for k in [1, 2, 3]:\n    loadState('w%d' % k)\n"
            "    for c, v in enumerate(g.nodes):\n"
            "        v.z = min(3, max(1, 1 + c % 3 + (k - 1) * [0, 1, -1, 0][c % 4]))\n"
            "    saveState('w%d' % k)")
    assert s.run("Node.z = 0\n" + code), s.rec.of("error")
    return s


def test_behaviour_fit_dsl_and_simulation():
    s = behaviour_sampson()
    f = ev(s, f"saom(outdegree + recip + egoX(z) + Behaviour(z, linear + fix(quad, -0.5)), {W}, seed=1, phase3=50)")
    assert list(f.coef) == ["rate 1", "rate 2", "rate z 1", "rate z 2", "outdegree", "recip", "egoX(z)", "z: linear",
                            "z: fix(quad, -0.5)"]
    assert f.coef["z: fix(quad, -0.5)"] == -0.5 and f.se["z: fix(quad, -0.5)"] is None
    assert repr(f.model) == "outdegree + recip + egoX(z) + Behaviour(z, linear + fix(quad, -0.5))"
    text = repr(f)
    assert "z rate period 1" in text and "eval z: linear shape" in text
    _r, effs = S.effects(repr(f.model), f._sim[0])           # the string form is the same model
    assert [e.key for e in effs] == list(f.coef)[4:]
    assert s.run("names = simulateSAOM(__r, seed=2)"), s.rec.of("error")
    assert "steps in the data" in "".join(m["text"] for m in s.rec.of("text"))
    assert s.run("loadState('sim3')\nzs = [v.z for v in g.nodes]"), s.rec.of("error")
    assert set(s.ns["zs"]) <= {1, 2, 3} and all(isinstance(a, int) for a in s.ns["zs"])
    comp = s.completions("saom(outdegree + Behaviour(z, avS")
    assert comp["items"][0] == "avSim"
    assert {"z", "cloisterville"} <= set(s.completions("saom(outdegree + Behaviour(")["items"])


def test_behaviour_dsl_errors():
    s = behaviour_sampson()
    assert s.run("Node.half = 0.5\nfor k in [1, 2, 3]:\n    loadState('w%d' % k)\n    saveState('w%d' % k)")
    for code, msg in [(f"saom(outdegree + linear, {W})", "linear is a behaviour effect: write it inside Behaviour"),
                      (f"saom(outdegree + Behaviour(z, recip), {W})", "recip is a network effect; inside Behaviour"),
                      (f"saom(outdegree + Behaviour(z), {W})", "Behaviour takes a node field and its effects"),
                      (f"saom(outdegree + Behaviour(z, quad:avSim), {W})", "needs one of its effects to be z times"),
                      (f"saom(outdegree + Behaviour(half, linear), {W})", "integer values"),
                      (f"saom(outdegree + Behaviour(z, avSim(friends)), {W})", "avSim takes no arguments"),
                      (f"saom(outdegree + Behaviour(z, rate(egoX(z))), {W})", "of a covariate"),
                      (f"saom(outdegree + rate(egoX(z)) + Behaviour(z, linear), {W})", "of a covariate"),
                      (f"saom(outdegree + Behaviour(z, linaer), {W})", "did you mean linear")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


# ---- the compiled ministeps (docs/archive/WASM_PLAN.md's SAOM phase) -------------------------------------

def kernel():
    from guess import ergmkernel
    if ergmkernel.backend() is None:
        pytest.skip("no C compiler for the compiled kernel")
    return ergmkernel


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_kernel_changes_match_python(seed):
    """Every effect's row (network) and statistic (behaviour) from C equals Python's on random states."""
    K = kernel()
    n = 9
    x, zw, v, data = behaviour_toy(n, seed)
    data._edges = lambda nm: np.random.default_rng(seed).random((n, n))
    data._values = lambda nm: list(v)
    names = NAMES + ["egoX(z)", "altX(z)", "simX(z)", "sameX(z)", "egoXaltX(z)", "gwespFF(30)", "simX(z):inPop"]
    form = " + ".join(names) + " + creation(recip) + maintenance(outAct) + Behaviour(z, " + " + ".join(BEH) + ")"
    _r, effs = S.effects(form, data)
    net = [e for e in effs if e.beh is None]
    b = data.beh
    sp = K._saom_spec(data, effs)
    assert sp.why is None
    ns, kn = int(sp.spec[1]), int(sp.spec[2])
    slot_of = sp.spec[4 + 4 * ns:4 + 4 * ns + 2 * kn:2]
    rng = np.random.default_rng(seed)
    for _ in range(4):
        X = (rng.random((n, n)) < rng.uniform(0.1, 0.6)).astype(float)
        np.fill_diagonal(X, 0)
        z = rng.integers(b.lo, b.hi + 1, n).astype(float)
        zc = z - b.mean
        for i in range(n):
            rows, bst = K.saom_change(data, effs, X, z, i)
            R = S._Row(X[None], np.array([i]), X.sum(0)[None], X.sum(1)[None], zc[None])
            off = np.arange(n) != i
            for e, s in zip(net, slot_of):
                want = e.row(R)[0]
                assert np.allclose(rows[s][off], want[off], rtol=1e-12, atol=1e-12), (e.key, i)
            for e, got in zip([e for e in effs if e.beh is not None], bst):
                want = [e.beh(X[i][None], X[:, i][None], zc[None], np.array([zc[i] + d]), np.array([i]))[0]
                        for d in (-1, 0, 1)]
                assert np.allclose(got, want, rtol=1e-12, atol=1e-12), (e.key, i)


def test_simulated_panels_recover_their_effects_in_python():
    """The recovery tests above use the compiled kernel when there is one; here numpy's ministeps."""
    from guess.ergm import use_engine
    with use_engine("python"):
        test_simulated_panel_recovers_its_effects()
        test_simulated_behaviour_recovers_its_effects()


def test_engines_agree_on_sampson():
    """The two engines' fits (different random numbers) agree within a fraction of a standard error."""
    kernel()
    s = behaviour_sampson()
    fits = {}
    for eng in ("kernel", "python"):
        fits[eng] = ev(s, f"saom(outdegree + recip + transTrip + egoX(z) + Behaviour(z, linear + avSim), {W}, "
                          f"seed=1, phase3=300, engine={eng!r})")
        assert fits[eng].engine == eng
        assert ("compiled sampler" if eng == "kernel" else "Python sampler") in repr(fits[eng])
    k, p = fits["kernel"], fits["python"]
    for key in k.coef:
        assert abs(k.coef[key] - p.coef[key]) < 0.25 * max(k.se[key], p.se[key]), (key, k.coef[key], p.coef[key])
    assert s.run("simulateSAOM(__r, seed=2, engine='kernel')"), s.rec.of("error")


# ---- step 3: Wald and score-type tests, goodness of fit ------------------------------------------

def test_wald_arithmetic_and_chi2():
    for x, df in [(3.841459, 1), (5.991465, 2), (7.814728, 3), (9.487729, 4)]:
        assert S.chi2_p(x, df) == pytest.approx(0.05, abs=1e-6)
    theta, cov = np.array([5.0, 1.0, -0.5]), np.array([[9.0, 0, 0], [0, 0.25, 0.1], [0, 0.1, 0.16]])
    assert S.wald(theta, cov, [1])[0] == pytest.approx(4.0)
    chi, df, p = S.wald(theta, cov, [1, 2])
    want = theta[1:] @ np.linalg.inv(cov[1:, 1:]) @ theta[1:]
    assert (chi, df) == (pytest.approx(want), 2) and p == pytest.approx(math.exp(-want / 2))


def panel(seed=3):
    """Three waves made by outdegree + recip + altX(v) with known effects (transTrip 0)."""
    n, rng = 16, np.random.default_rng(seed)
    x = (rng.random((n, n)) < 0.2).astype(float)
    np.fill_diagonal(x, 0)
    v = rng.integers(0, 2, n).astype(float)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"])
    rates, effs = S.effects("outdegree + recip + altX(v)", data)
    waves = [x]
    for _ in range(2):
        data.Y = [waves[-1], waves[-1]]
        waves.append(S.simulate(data, rates, effs, np.array([4.0, -1.4, 1.5, 0.8]), 1, rng, keep=True)[2][0][0])
    data.Y = waves
    return data


def score_p(data, form, theta0):
    rates, effs = S.effects(form, data)
    data.z = np.concatenate([[np.abs(data.Y[m + 1] - data.Y[m]).sum() for m in range(2)],
                             sum(S.statistics(effs, data.Y[m][None], data.Y[m + 1][None])[0] for m in range(2))])
    free = np.array([e.fixed is None for e in effs])
    free = np.concatenate([[True, True], free])
    ph3 = {}
    _th, _cov, D, _t, _o, _n = S.estimate(data, rates, effs, np.array(theta0), free, np.random.default_rng(1),
                                          n3=300, phase3=ph3)
    tested = [2 + k for k, e in enumerate(effs) if e.tested]
    return S.score_test(D, ph3["S"], ph3["dev"], free, tested)


def test_score_test_finds_omitted_effects():
    data = panel()
    _chi, _df, p, _z = score_p(data, "outdegree + recip + altX(v) + test(transTrip)", [4.0, 4.0, -1.4, 1.5, 0.8, 0])
    assert p > 0.05                                    # transTrip really is 0
    _chi, _df, p, z = score_p(data, "outdegree + altX(v) + test(recip)", [4.0, 4.0, -1.0, 0.8, 0])
    assert p < 0.001 and z > 0                         # recip is 1.5: its statistic is above the model's


def test_saom_test_commands():
    s = sampson()
    f = ev(s, f"saom(outdegree + recip + test(transTrip) + test(cycle3), {W}, seed=1, phase3=200)")
    assert [r["effect"] for r in f.tests] == ["test(transTrip)", "test(cycle3)", "joint"]
    assert f.coef["test(transTrip)"] == 0 and f.se["test(transTrip)"] is None and "Score-type tests" in repr(f)
    # held effects' t-ratios read misfit, not convergence: only estimated ones may trigger the note
    assert abs(f.tratio["test(transTrip)"]) > 0.1 and ("t-ratio is above" in repr(f)) == any(
        abs(t) > 0.1 for k, t, fx in zip(f.keys, f.tratio.values(), f.fixed) if not fx)
    assert [r["effect"] for r in ev(s, "saomTest(__r)")] == ["test(transTrip)", "test(cycle3)", "joint"]
    # one-step estimates: one Newton step from phase 3 (RSiena's, checked on s50 in docs/SAOM_PLAN.md)
    step = f.theta - np.linalg.solve(f.D, f._ph3[0].sum(1).mean(0) - f._sim[0].z)
    assert f.onestep == pytest.approx(dict(zip(f.keys, step)))
    assert f.tests[0]["one-step"] == pytest.approx(step[f.keys.index("test(transTrip)")], abs=1e-4)
    assert f.tests[2]["one-step"] is None and "One-step estimates" in repr(f)
    assert s.run(f"f = saom(outdegree + recip + transTrip, {W}, seed=1, phase3=100)"), s.rec.of("error")
    f = s.ns["f"]
    rows = ev(s, "saomTest(f, recip + transTrip)")
    i, j = f.keys.index("recip"), f.keys.index("transTrip")
    assert rows[0]["chi-squared"] == pytest.approx((f.coef["recip"] / f.se["recip"]) ** 2, rel=1e-3)
    assert rows[2]["effect"] == "joint" and rows[2]["df"] == 2
    assert rows[2]["chi-squared"] == pytest.approx(S.wald(f.theta, f.cov, [i, j])[0], rel=1e-4)
    assert ev(s, "saomTest(f, 'transTrip')")[0]["effect"] == "transTrip"
    for code, msg in [("saomTest(f, cycle3)", "cycle3 isn't in the fit"), ("saomTest(f)", "no test(...) effects"),
                      ("saomGOF(f, 'esp')", "no statistic 'esp'")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


def test_saom_gof_counts_what_it_says():
    s = behaviour_sampson()
    assert s.run(f"f = saom(outdegree + recip + Behaviour(z, linear), {W}, seed=1, phase3=50)"), s.rec.of("error")
    s.rec.clear()
    rows = ev(s, "saomGOF(f, samples=30, chart=true)")
    assert s.rec.of("vega") and "joint p (Mahalanobis distance)" in "".join(m["text"] for m in s.rec.of("text"))
    data = s.ns["f"]._sim[0]
    obs = {r["statistic"]: r["observed"] for r in rows}
    assert {r["statistic"].split()[0] for r in rows} == {"indegree", "outdegree", "distance", "triads", "z"}
    assert all(0 <= r["joint p"] <= 1 and r["low"] <= r["simulated"] <= r["high"] for r in rows)
    want = {}
    for Y, z in zip(data.Y[1:], data.beh.waves[1:]):           # brute force, summed over the periods' ends
        n = len(Y)
        for k in range(9):
            want[f"indegree <={k}"] = want.get(f"indegree <={k}", 0) + sum(Y[:, i].sum() <= k for i in range(n))
            want[f"outdegree <={k}"] = want.get(f"outdegree <={k}", 0) + sum(Y[i].sum() <= k for i in range(n))
        for lev in (1, 2, 3):
            want[f"z <={lev}"] = want.get(f"z <={lev}", 0) + sum(a <= lev for a in z)
        G = np.where(Y > 0, 1.0, np.inf)                        # Floyd-Warshall
        np.fill_diagonal(G, 0)
        for h in range(n):
            G = np.minimum(G, G[:, [h]] + G[[h], :])
        off = ~np.eye(n, dtype=bool)
        for k in range(1, 6):
            want[f"distance <={k}"] = want.get(f"distance <={k}", 0) + (G[off] <= k).sum()
        want["distance inf"] = want.get("distance inf", 0) + np.isinf(G[off]).sum()
        from guess.ergm import TRIAD_TYPES, _triad_type
        for a in range(n):
            for b in range(a + 1, n):
                for c in range(b + 1, n):
                    code = sum(int(Y[p, q]) << bit for bit, (p, q) in
                               enumerate([(a, b), (b, a), (a, c), (c, a), (b, c), (c, b)]))
                    key = f"triads {TRIAD_TYPES[_triad_type(code)]}"
                    want[key] = want.get(key, 0) + 1
    for key, val in obs.items():
        assert val == want[key], key
    assert {r["statistic"] for r in ev(s, "saomGOF(f, 'indegree', samples=20)")} <= {f"indegree <={k}" for k in range(9)}


def test_saom_gof_per_period_two_tailed_and_missing():
    """join=false: a row per period and statistic, each period's observed counts its own wave;
    twoTailed doubles the nearer tail; missing ties (either end) and absent actors count as 0 /
    missing in observed and simulated alike (sienaGOF's rule; checked against RSiena on s50)."""
    s = behaviour_sampson()
    assert s.run(f"f = saom(outdegree + recip + Behaviour(z, linear), {W}, seed=1, phase3=50)"), s.rec.of("error")
    data = s.ns["f"]._sim[0]
    rows = ev(s, "saomGOF(f, ['indegree', 'behaviour'], samples=40, join=false)")
    assert {r["period"] for r in rows} == {1, 2}
    for m in (0, 1):
        got = {r["statistic"]: r["observed"] for r in rows if r["period"] == m + 1}
        assert got["indegree <=2"] == (data.Y[m + 1].sum(0) <= 2).sum() and got["z <=1"] == (data.beh.waves[m + 1] <= 1).sum()
    one = ev(s, "saomGOF(f, 'indegree', samples=40, seed=3)")[0]["joint p"]
    two = ev(s, "saomGOF(f, 'indegree', samples=40, seed=3, twoTailed=true)")[0]["joint p"]
    assert 2 * min(one, 1 - one) - 0.002 <= two <= min(1, 2 * one) + 0.002
    nm = data.names[2]
    assert s.run(f"loadState('w2')\ng.nodes[{data.names.index(data.names[5])}].z = None\nsaveState('w2')\n"
                 f"f = saom(outdegree + recip + Behaviour(z, linear), {W}, seed=1, phase3=50, missing=[None, [{nm!r}], None])"), \
        s.rec.of("error")
    data = s.ns["f"]._sim[0]
    rows = ev(s, "saomGOF(f, ['indegree', 'behaviour'], samples=20, join=false)")
    for m in (0, 1):
        got = {r["statistic"]: r["observed"] for r in rows if r["period"] == m + 1}
        Y = data.Y[m + 1] * data.obs[m]                  # row 2 of wave 2 is missing: out of periods 1 and 2
        assert data.obs[m][2, 3:].sum() == 0 and got["indegree <=1"] == (Y.sum(0) <= 1).sum()
        assert got["z <=3"] == data.beh.obs[m].sum() == 17       # actor 5's value is missing in wave 2


# ---- step 4: missing data, structural values, composition change, rate effects, time test --------

def _zero_mean(J):
    """Score functions have mean 0 at any parameters: |mean| within 4.5 standard errors."""
    return np.abs(J.mean(0)) <= 4.5 * J.std(0) / math.sqrt(len(J)) + 1e-9


def _engines(data, rates, effs, theta, B=1500, seed=1):
    """simulate on both engines (keep=True): their statistics agree within noise and their score
    functions have mean 0; {engine: (Z, J, ends, zends)}."""
    from guess.ergm import use_engine
    kernel()
    out = {}
    for eng in ("kernel", "python"):
        with use_engine(eng):
            out[eng] = S.simulate(data, rates, effs, theta, B, np.random.default_rng(seed), keep=True)
        assert _zero_mean(out[eng][1]).all(), (eng, out[eng][1].mean(0))
    (a, sa), (b, sb) = ((Z.mean(0), Z.std(0) / math.sqrt(len(Z))) for Z in (out["kernel"][0], out["python"][0]))
    assert (np.abs(a - b) <= 4.5 * np.hypot(sa, sb)).all(), (a, b)
    return out


def test_missing_ties_and_structural_values():
    """Missing ties are imputed (wave 1: 0, then the last observed value) and left out of the
    statistics on both sides; structural values never change in a period, and values fixed only
    at a period's end are set there (RSiena's rules); both engines agree."""
    x0, v, _w, data = toy(seed=4)
    x1, x2 = x0.copy(), x0.copy()
    x1[0, 3], x1[4, 5] = 1 - x0[0, 3], 1 - x0[4, 5]
    x2[6, 7] = 1 - x0[6, 7]
    Y = [x0.copy(), x1.copy(), x2.copy()]
    Y[1][2] = np.nan                                      # actor 2 didn't answer in wave 2
    Y[0][5, 6] = np.nan
    c0 = np.zeros((8, 8))
    c0[1, 2], c0[3, 4] = 10, 11
    c1 = c0.copy()
    c1[6, 0] = 11                                         # fixed from wave 2 on
    data.constrain(Y, codes=[c0, c1, None])
    assert data.Y[0][5, 6] == 0 and (data.Y[1][2] == data.Y[0][2]).all()
    assert data.Y[0][1, 2] == 0 and data.Y[1][3, 4] == 1 and data.Y[1][6, 0] == 1
    gone = 1 - np.eye(8)[2]                               # the diagonal never counts
    assert (data.obs[0][2] != gone).all() and (data.obs[1][2] != gone).all() and data.obs[0][5, 6] == 0 \
        and data.obs[1][5, 6] == 1
    assert data.post[0][0][6, 0] and not data.post[0][0][3, 4] and data.post[1] is None
    rates, effs = S.effects("outdegree + recip", data)
    zp = [S._stats(data, rates, effs, m, data.Yend[m][None], None)[0] for m in range(2)]
    o = data.obs[0]
    # the distance leaves out ties fixed only at the period's end (RSiena's targets, composition option 4 on s50)
    assert zp[0][0] == (np.abs(data.Yend[0] - data.Y[0]) * o * ~data.post[0][0]).sum() and zp[0][2] == (data.Yend[0] * o).sum()
    for eng, (_Z, _J, ends, _z) in _engines(data, rates, effs, np.array([6.0, 6.0, -0.8, 0.5])).items():
        for m, X in enumerate(ends):
            assert (X[:, 1, 2] == 0).all() and (X[:, 3, 4] == 1).all() and (X[:, 6, 0] == 1).all(), (eng, m)


def test_composition_change():
    """Huisman & Snijders' joiners and leavers: no ties before joining, a leaver's ties carried
    forward, and absent actors neither act nor get ties made or dropped; both engines agree."""
    x0, v, _w, data = toy(seed=5)
    rng = np.random.default_rng(5)
    Y = [x0] + [np.where(rng.random((8, 8)) < 0.15, 1 - x0, x0) * (1 - np.eye(8)) for _ in range(2)]
    spells = {0: [(0.5, 2)], 1: [(0, 1)], 2: [(1, 2)], 3: [(0, 1.5)]}     # closed, in waves from 0
    data.constrain(Y, spells)
    assert list(data.act0[0][:4]) == [False, True, False, True] and list(data.act0[1][:4]) == [True, False, True, True]
    assert data.events == [[(0.5, 0, True)], [(0.5, 3, False)]]
    assert not data.Y[0][[0, 2]].any() and not data.Y[0][:, [0, 2]].any()   # joiners: 0 before
    assert (data.Y[2][1] == data.Y[1][1]).all() and (data.Y[2][:, 3] == data.Y[1][:, 3]).all()  # leavers: carried
    rates, effs = S.effects("outdegree + recip + rate(egoX(v)) + rate(outRate)", data)
    theta = np.array([5.0, 5.0, 0.3, 0.15, -0.8, 0.6])
    for eng, (_Z, _J, ends, _z) in _engines(data, rates, effs, theta, seed=2).items():
        assert not ends[0][:, 2].any() and not ends[0][:, :, 2].any(), eng          # actor 2 joins at wave 2
        assert (ends[1][:, 1] == data.Y[1][1]).all() and (ends[1][:, :, 1] == data.Y[1][:, 1]).all(), eng  # 1 left
        assert ends[0][:, 0].any() and ends[1][:, 3].any(), eng                     # the mid-period joiner gets ties


def test_composition_options():
    """RSiena's composition options (targets checked against RSiena 1.6.6 on s50): 2 leaves a
    leaver's ties after leaving out of the moments, 3 every absent actor's, 4 keeps everybody
    in with the absent actors' ties structural zeros (and RSiena's distance leaves out ties
    fixed only at a period's end)."""
    x0, _v, _w, data = toy(seed=5)
    rng = np.random.default_rng(5)
    Y = [x0] + [np.where(rng.random((8, 8)) < 0.15, 1 - x0, x0) * (1 - np.eye(8)) for _ in range(2)]
    spells = {0: [(0.5, 2)], 1: [(0, 1)], 2: [(1, 2)], 3: [(0, 1.5)]}
    out = {}
    for opt in (1, 2, 3, 4):
        d = S.Data(data.names, Y, data._values, data._edges, ["a", "b", "c"])
        d.constrain(Y, spells, option=opt)
        out[opt] = d
    assert out[1].obs is None
    miss2 = 1 - out[2].obs[1]                       # period 2: 1 left at wave 1, 3 mid-period (absent at wave 2)
    assert miss2[1].sum() == miss2[:, 3].sum() == 7 and not miss2[0, 2] and out[2].obs[0][1, 2] and out[2].obs[0][0, 2]
    assert not out[3].obs[0][0, 2] and not out[3].obs[0][2, 4] and out[3].obs[0][1, 4]     # joiners too
    d4 = out[4]
    assert d4.act0 is None and d4.events is None and d4.fixed[0][0].sum() == 7 and d4.fixed[1][3].sum() == 0
    assert d4.post[1][0][3].sum() == 7 and not d4.Y[2][3].any()             # 3 absent at wave 2: fixed there
    rates, effs = S.effects("outdegree + recip", d4)
    z = S._stats(d4, rates, effs, 1, [d4.Yend[1][None]], None)[0]
    keep = ~d4.post[1][0]
    assert z[1] == (np.abs(d4.Yend[1] - d4.Y[1]) * keep).sum() < np.abs(d4.Yend[1] - d4.Y[1]).sum()


def test_missing_covariate_values():
    """A covariate's missing values: the mean (or impute='s field) in the dynamics, left out of the
    statistics, simX centered over the observed pairs (RSiena's targets on s50, with and without
    imputationValues)."""
    x, v, _w, _d = toy(seed=3)
    vm = [None if k in (1, 4) else float(a) for k, a in enumerate(v)]
    guess = [float(a) for a in v]
    vals = lambda nm: vm if nm == "v" else guess          # noqa: E731
    ok = np.array([a is not None for a in vm])
    off = ~np.eye(8, dtype=bool)
    pairs = ok[:, None] & ok[None, :] & off
    for imp in ({}, {"v": "g"}):
        data = S.Data([str(k) for k in range(8)], [x, x], vals, None, ["a", "b"])
        data.impute = imp
        vi = np.where(ok, v, v[ok].mean() if not imp else v)
        _r, effs = S.effects("egoX(v) + altX(v) + simX(v)", data)
        c = vi - v[ok].mean()
        sim = 1 - np.abs(vi[:, None] - vi[None, :]) / np.ptp(v[ok])
        sim = sim - sim[pairs].mean()
        got = S.statistics(effs, x[None], x[None])[0]
        assert got == pytest.approx([(x.sum(1) * c * ok).sum(), (x * (c * ok)[None, :]).sum(), (x * sim * pairs).sum()])
        R = S._Row(x[None], np.array([0]), x.sum(0)[None], x.sum(1)[None])
        assert effs[1].row(R)[0] == pytest.approx(c) and effs[2].row(R)[0] == pytest.approx(sim[0])   # dynamics: imputed
        _r, effs = S.effects("creation(simX(v)) + maintenance(altX(v))", data)     # ties made / dropped: observed only
        e0 = np.zeros_like(x)
        assert S.statistics(effs, e0[None], x[None])[0, 0] == pytest.approx((x * sim * pairs).sum())
        assert S.statistics(effs, x[None], e0[None])[0, 1] == pytest.approx(-(x * (c * ok)[None, :]).sum())


def test_changing_covariate():
    """saom(changing=): period m reads wave m's values, centered over the periods' waves (not the
    last), as RSiena's varCovar (its mean and simMean attributes); the kernel's per-period tables
    equal Python's rows, and a behaviour's effFrom follows the period too."""
    x, zw, _v, _d = behaviour_toy(seed=5)
    n, rng = len(x), np.random.default_rng(5)
    vw = [rng.integers(1, 5, n).astype(float), rng.integers(1, 5, n).astype(float), np.full(n, 9.0)]
    data = S.Data([str(k) for k in range(n)], [x, x, x], lambda nm: list(vw[0]), None, ["a", "b", "c"],
                  waves=lambda nm: [list(a) for a in vw] if nm == "v" else zw + [zw[1]])
    data.changing = {"v"}
    _r, effs = S.effects("egoX(v) + altX(v) + simX(v) + sameX(v) + recip:egoX(v) + Behaviour(z, linear + effFrom(v))", data)
    both, off = np.concatenate(vw[:2]), ~np.eye(n, dtype=bool)
    sims = [1 - np.abs(a[:, None] - a[None, :]) / np.ptp(both) for a in vw[:2]]
    sbar = np.concatenate([sm[off] for sm in sims]).mean()
    assert data.means == pytest.approx({"v": both.mean(), "v similarity": sbar})
    net = effs[:5]
    K = None
    try:
        K = kernel()
    except pytest.skip.Exception:
        pass
    for m in range(2):
        data.m = m
        c = vw[m] - both.mean()
        got = S.statistics(net, x[None], x[None])[0]
        assert got == pytest.approx([(x.sum(1) * c).sum(), (x * c[None, :]).sum(), (x * (sims[m] - sbar)).sum(),
                                     (x * (vw[m][:, None] == vw[m][None, :])).sum(), (x * x.T * c[:, None]).sum()])
        z = zw[0]
        zc = z - data.beh.mean
        ef = effs[-1].beh(x[2][None], x[:, 2][None], zc[None], np.array([zc[2]]), np.array([2]))[0]
        assert ef == pytest.approx(zc[2] * c[2])
        if K is None:
            continue
        sp = K._saom_spec(data, effs, m)
        ns, kn = int(sp.spec[1]), int(sp.spec[2])
        slot_of = sp.spec[4 + 4 * ns:4 + 4 * ns + 2 * kn:2]
        for i in range(n):
            rows, bst = K.saom_change(data, effs, x, z, i, m=m)
            R = S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None], zc[None])
            for e, sl in zip(net, slot_of):
                assert np.allclose(rows[sl][np.arange(n) != i], e.row(R)[0][np.arange(n) != i]), (e.key, m, i)
            want = [effs[-1].beh(x[i][None], x[:, i][None], zc[None], np.array([zc[i] + d]), np.array([i]))[0]
                    for d in (-1, 0, 1)]
            assert np.allclose(bst[-1], want), (m, i)


def test_changing_covariate_fit():
    """saom(changing=) in a session: the fit notes the means it centers on and prints a one-line
    summary when assigned; changing= refuses behaviours and rate effects."""
    s = sampson()
    assert s.run("for k in [1, 2, 3]:\n    loadState('w%d' % k)\n    addNodeField('v', DOUBLE, 0)\n"
                 "    for nd in g.nodes: nd.v = (len(nd.name) + k) % 3\n    saveState('w%d' % k)"), s.rec.of("error")
    s.rec.clear()
    assert s.run(f"f = saom(outdegree + recip + egoX(v) + altX(v), {W}, seed=1, phase3=50, changing=['v'])"), s.rec.of("error")
    said = "".join(m.get("text", "") for m in s.rec.of("text"))
    assert "saom: 6 parameters, overall maximum convergence ratio" in said
    f = s.ns["f"]
    assert set(f.means) == {"v"} and "Covariates centered on their means: v " in repr(f) and "(changing)" in repr(f)
    for bad, msg in [("saom(outdegree + rate(egoX(v)), %s, changing=['v'])", "doesn't change"),
                     ("saom(outdegree + Behaviour(v, linear), %s, changing=['v'])", "is a Behaviour")]:
        assert not s.run(bad % W) and msg in str(s.rec.of("error")[-1])


def test_behaviour_similarity_weights_with_missing_values():
    """creation/maintenance(simX(z)) of a behaviour with missing values count only pairs observed
    at the period's start, as RSiena's targets (checked on s50 with missing alcohol)."""
    x, zw, _v, data = behaviour_toy(seed=4)
    zw[0][[1, 5]] = np.nan
    _r, effs = S.effects("creation(simX(z)) + maintenance(simX(z)) + Behaviour(z, linear)", data)
    b = data.beh
    ok0 = b.seen[0]
    z0 = (b.waves[0] - b.mean) * ok0
    pairs = ok0[:, None] * ok0[None, :]
    sim = b.sim(z0[:, None], z0[None, :])
    e0 = np.zeros_like(x)
    got = S.statistics(effs[:1], e0[None], x[None], z0, None, ok0)[0, 0]
    assert got == pytest.approx((x * sim * pairs).sum()) and got != pytest.approx((x * sim).sum())
    assert S.statistics(effs[1:2], x[None], e0[None], z0, None, ok0)[0, 0] == pytest.approx(-got)


def test_behaviour_with_absent_actors():
    """A Behaviour with actors absent at the start or leaving within the period: they neither
    act nor change; both engines agree."""
    x, zw, _v, data = behaviour_toy(seed=7)
    x1 = np.where(np.random.default_rng(7).random(x.shape) < 0.2, 1 - x, x) * (1 - np.eye(8))
    data.constrain([x, x1], {2: [(1, 1)], 5: [(0, 0.5)]})
    rates, effs = S.effects("outdegree + recip + simX(z) + Behaviour(z, linear + avSim) + rate(inRate)", data)
    assert not data.act0[0][2] and data.events == [[(0.5, 5, False)]]
    theta = np.array([4.0, 3.0, 0.2, -0.9, 0.7, 0.8, 0.1, 1.5])
    for eng, (_Z, _J, _e, zends) in _engines(data, rates, effs, theta, seed=3).items():
        assert (zends[0][:, 2] == zw[0][2]).all(), eng                  # absent all period: unchanged
        assert np.ptp(zends[0][:, 5]) > 0, eng                          # present until halfway: it moves


def test_waves_with_absent_actors():
    """Saved states that lack an actor: present over its runs of waves; the fit runs (compiled)."""
    s = sampson()
    a, b = ev(s, "[v.name for v in g.nodes]")[:2]
    assert s.run(f"loadState('w1')\nremove([v for v in g.nodes if v.name == {a!r}])\nsaveState('w1')\n"
                 f"loadState('w3')\nremove([v for v in g.nodes if v.name == {b!r}])\nsaveState('w3')"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + recip, {W}, seed=1, phase3=50)")
    data = f._sim[0]
    a, b = data.names.index(a), data.names.index(b)
    assert not data.act0[0][a] and data.act0[1][a] and data.act0[0][b] and not data.act0[1][b]
    assert not data.Y[0][a].any() and (data.Y[2][b] == data.Y[1][b]).all() and not data.events[0]


def test_degree_rate_effects():
    """rate(outRate)'s statistic weighs each actor's changes by its outdegree at the period's start
    (RSiena's target); the rate follows the outdegree as it changes."""
    x0, v, _w, data = toy(seed=6)
    x1 = x0.copy()
    x1[0, 1], x1[2, 3], x1[2, 4] = 1 - x0[0, 1], 1 - x0[2, 3], 1 - x0[2, 4]
    data.Y = [x0, x1]
    rates, effs = S.effects("outdegree + rate(outRate) + rate(inRate)", data)
    z = S._stats(data, rates, effs, 0, x1[None], None)[0]
    ch = np.abs(x1 - x0).sum(1)
    assert z[1] == ch @ x0.sum(1) and z[2] == ch @ x0.sum(0)
    _engines(data, rates, effs, np.array([3.0, 0.4, -0.2, -0.5]), seed=3)       # the scores have mean 0


def test_derivatives_leave_out_cross_period_terms():
    rng = np.random.default_rng(0)
    Zp, Jp = rng.normal(size=(50, 2, 3)), rng.normal(size=(50, 2, 3))
    want = S._cov(Zp[:, 0], Jp[:, 0]) + S._cov(Zp[:, 1], Jp[:, 1])
    assert np.allclose(S._deriv(Zp, Jp), want) and not np.allclose(want, S._cov(Zp.sum(1), Jp.sum(1)))


def test_time_heterogeneity_test():
    """A panel whose density changes between periods fails Lospinoso's test; a steady one passes."""
    def fit(shift):
        n, rng = 20, np.random.default_rng(7)
        x = (rng.random((n, n)) < 0.15).astype(float)
        np.fill_diagonal(x, 0)
        data = S.Data([str(k) for k in range(n)], [x, x], None, None, ["a", "b"])
        rates, effs = S.effects("outdegree + recip", data)
        waves = [x]
        for out in (-1.2, -1.2 + shift):
            data.Y = [waves[-1], waves[-1]]
            waves.append(S.simulate(data, rates, effs, np.array([4.0, out, 1.0]), 1, rng, keep=True)[2][0][0])
        data = S.Data([str(k) for k in range(n)], waves, None, None, ["a", "b", "c"])
        rates, effs = S.effects("outdegree + recip", data)
        data.zp = np.array([S._stats(data, rates, effs, m, data.Y[m + 1][None], None)[0] for m in range(2)])
        data.z = data.zp.sum(0)
        ph3, free = {}, np.ones(4, bool)
        S.estimate(data, rates, effs, np.array([4.0, 4.0, -1.0, 0.5]), free, np.random.default_rng(1), n3=400,
                   phase3=ph3)
        return S.time_test(ph3["Zp"], ph3["Jp"], data.zp, free, [2, 3])
    rows = fit(-1.2)
    assert [(k, m) for k, m, *_ in rows] == [(2, 1), (3, 1), (None, None)]
    assert rows[-1][4] < 0.01 and rows[0][5] < 0            # the outdegree fell in period 2
    assert fit(0.0)[-1][4] > 0.01


# ---- step 5: groups, meta-analysis, two networks ----------------------------------------------------

def test_groups_share_effects_with_rates_per_group():
    """Sampson's periods as two groups: one set of effects, a rate per group, and the same targets."""
    s = sampson()
    f = ev(s, "saom(outdegree + recip, waves=[['w1', 'w2'], ['w2', 'w3']], seed=1, phase3=200)")
    assert f.keys == ["rate g1 1", "rate g2 1", "outdegree", "recip"] and "2 groups" in repr(f)
    whole = ev(s, f"saom(outdegree + recip, {W}, seed=1, phase3=200)")
    assert np.allclose(f._sim[0].z, whole._sim[0].z)
    for k in ("outdegree", "recip"):
        assert abs(f.coef[k] - whole.coef[k]) < 0.5 * whole.se[k], (k, f.coef[k], whole.coef[k])
    # group= splits one set of waves by a node field; covariates are centered over all groups (sienaGroupCreate)
    assert s.run("Node.half = 'a'\nfor st in ['w1', 'w2', 'w3']:\n    loadState(st)\n    g.nodes.half = 'a'\n"
                 "    for v in g.nodes[9:]:\n        v.half = 'b'\n    saveState(st)"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + recip + egoX(cloisterville), {W}, group=half, seed=1, phase3=50)")
    d1, d2 = (d for d, _r, _e in f._sim[0].parts)
    assert (d1.n, d2.n) == (9, 9) and f.keys[:4] == ["rate a 1", "rate a 2", "rate b 1", "rate b 2"]
    v = np.concatenate([d1.centered("cloisterville")[0], d2.centered("cloisterville")[0]])
    assert abs(v.mean()) < 1e-12 and abs(d1.centered("cloisterville")[0].mean()) > 0.01
    s.ns["f"] = f
    # simulateSAOM: group=field groups share the saved states, with no ties between groups
    assert ev(s, "simulateSAOM(f)") == ["sim2", "sim3"]
    s.run("loadState('sim2')")
    assert s.graph._edges_list() and all(e._n1.half == e._n2.half for e in s.graph._edges_list())
    # saomGOF: each group on its own, joint p combined over the groups (Fisher)
    rows = ev(s, "saomGOF(f, 'indegree', samples=40)")
    assert {r["group"] for r in rows} == {"a", "b"}
    for gl, d in (("a", d1), ("b", d2)):
        obs = {r["statistic"]: r["observed"] for r in rows if r["group"] == gl}
        for k in range(9):
            want = sum((Y.sum(0) <= k).sum() for Y in d.Y[1:])
            assert obs.get(f"indegree <={k}", want) == want, (gl, k)
    ps = sorted({(r["group"], r["joint p"]) for r in rows})
    assert rows[0]["combined p"] == round(S.combine_p([p for _g, p in ps], 40)[0], 3)
    assert {r["group"] for r in ev(s, "saomGOF(f, 'indegree', samples=20, group='b')")} == {"b"}
    # missing= and structural=: one entry per group, each as for one group
    st = np.zeros((9, 9))
    st[0, 1] = 10
    s.ns["ST"] = [st, None]
    g = ev(s, f"saom(outdegree + recip, {W}, group=half, missing=[None, [None, ['Romauld'], None]], structural=ST, "
              "seed=1, phase3=20)")
    a, b = (d for d, _r, _e in g._sim[0].parts)
    assert a.fixed and a.fixed[0][0, 1] and b.fixed is None and a.obs is None and b.obs[0].sum() == 81 - 8
    for code, msg in [(f"saom(outdegree, {W}, group=half, missing=[None, None, None])", "one entry per group"),
                      ("saomGOF(f, group='c')", "names one of the fit's groups")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"]


def test_meta_analysis_matches_siena08():
    """siena08's ML estimates, T^2, Q and Fisher combinations for six fits' estimates (RSiena 1.6.6)."""
    est = np.array([0.218545, 0.112555, 0.557693, 0.758138, 0.548768, 0.368775])
    se = np.array([0.170982, 0.171466, 0.109034, 0.198418, 0.291524, 0.26062])
    r = S.meta(est, se)
    assert r["mean"] == pytest.approx(0.4232374, abs=2e-5) and r["std.error"] == pytest.approx(0.09486757, abs=2e-5)
    assert r["sd"] == pytest.approx(0.1392052, abs=2e-4)
    assert r["T2"] == pytest.approx(48.3716, abs=1e-3) and r["Q"] == pytest.approx(9.273, abs=1e-3)
    assert r["p Q"] == pytest.approx(0.09865818, abs=1e-5)
    assert r["Fisher right"] == pytest.approx(70.00069, abs=1e-3) and r["Fisher left"] == pytest.approx(1.027271, abs=1e-4)
    assert r["p left"] == pytest.approx(0.9999835, abs=1e-6)
    # siena08's printed p (t, 5 df), profile-likelihood intervals and IWLS estimates
    assert r["p"] == pytest.approx(2 * 0.003316, abs=2e-5)
    assert [r["mean lo"], r["mean hi"], r["sd lo"], r["sd hi"]] == pytest.approx([0.1993741, 0.6444437, 0, 0.4238414], abs=1e-4)
    assert [r["IWLS mean"], r["IWLS std.error"], r["IWLS sd"]] == pytest.approx([0.422319, 0.101168, 0.2478101], abs=1e-6)
    r = S.meta(np.array([4.39236212, 3.19283499, 4.41199480, 4.09735641, 7.05318038, 4.94335808]),
               np.array([2.85420872, 1.59098575, 1.91175833, 1.18309563, 1.22986791, 1.89225749]))
    assert [r["IWLS mean"], r["IWLS std.error"]] == pytest.approx([4.895162, 0.6420526], abs=1e-6)   # stops as siena08's
    r = S.meta_scores([0.1330973, -0.6054189, -0.7424104])          # siena08's scoreplus, scoreminus and their p
    assert [r["score right"], r["score left"], r["p score right"], r["p score left"]] == pytest.approx(
        [2.766204, 6.734374, 0.8375665, 0.3461122], abs=1e-5)
    s = sampson()
    assert s.run(f"a = saom(outdegree + recip, waves=['w1', 'w2'], seed=1, phase3=100)\n"
                 f"b = saom(outdegree + recip, waves=['w2', 'w3'], seed=1, phase3=100)"), s.rec.of("error")
    rows = ev(s, "saomMeta([a, b])")
    assert [r["effect"] for r in rows] == ["rate 1", "outdegree", "recip"] and rows[0]["groups"] == 2
    assert s.run(f"a = saom(outdegree + recip + test(cycle3), waves=['w1', 'w2'], seed=1, phase3=100)\n"
                 f"b = saom(outdegree + recip + test(cycle3), waves=['w2', 'w3'], seed=1, phase3=100)"), s.rec.of("error")
    rows = ev(s, "saomMeta([a, b])")
    zs = [s.ns[f].tests[0]["z"] for f in "ab"]
    assert rows[-1]["effect"] == "test(cycle3)" and rows[-1]["score right"] == pytest.approx(
        S.meta_scores(zs)["score right"], abs=1e-4)


def two_networks(n=12, seed=0):
    rng = np.random.default_rng(seed)
    x, w = ((rng.random((2, n, n)) < 0.3)).astype(float)
    np.fill_diagonal(x, 0)
    np.fill_diagonal(w, 0)
    data = S.Data([str(k) for k in range(n)], [x, x], None, None, ["a", "b"])
    data.net2 = S.Net2("advice", [w, w])
    return x, w, data


@pytest.mark.parametrize("on2", [False, True])
def test_cross_network_changes_match_statistics(on2):
    """Each cross-network effect's change for the deciding actor is the change in its statistic."""
    x, w, data = two_networks()
    if on2:
        x, w = w, x
    cross = " + ".join(S.CROSS)
    _r, effs = S.effects(f"outdegree + {'' if on2 else cross + ' + '}Network(advice, outdegree{' + ' + cross if on2 else ''})",
                         data)
    effs = [e for e in effs if e.term.name in S.CROSS]
    assert len(effs) == len(S.CROSS) and all(e.on2 == on2 for e in effs)
    n = len(x)
    for i in (0, 3):
        R = S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None], None, w[None])
        for e in effs:
            row = e.row(R)[0]
            for j in range(n):
                if j == i:
                    continue
                a, b = x.copy(), x.copy()
                a[i, j], b[i, j] = 1, 0
                st = lambda X: e.stat(S._Whole(X[None], W=w[None]))[0, i]     # noqa: E731
                assert row[j] == pytest.approx(st(a) - st(b)), (e.key, i, j)
    # crprod's statistic: ties here that are also ties in the other network
    _r, effs = S.effects("crprod + Network(advice, outdegree)", data)
    assert S.statistics(effs[:1], x[None], x[None], W=w[None])[0, 0] == (x * w).sum()


def test_two_networks_sampler_scores_have_mean_zero():
    """Python's sampler with a second network: every score function (both rates, both networks'
    effects) averages 0 over simulations at any parameters, as a score must."""
    x, w, data = two_networks(n=10, seed=4)
    data.Y, data.net2.Y = [x, x, x], [w, w, w]
    rates, effs = S.effects("outdegree + recip + crprod + Network(advice, outdegree + to + crprodRecip)", data)
    theta = np.array([3.0, 2.0, 2.5, 1.5, -1.0, 1.0, 0.8, -1.2, 0.3, 0.6])
    Z, J = S.simulate(data, rates, effs, theta, 600, np.random.default_rng(2))
    assert (J.std(0) > 0).all() and (np.abs(J.mean(0)) < 4 * J.std(0) / math.sqrt(len(J))).all(), J.mean(0)
    assert Z[:, 2].mean() > 0 and Z[:, 3].mean() > 0               # the second network's ties change


CROSS_BOTH = " + ".join(S.CROSS)
CROSS_FORM = f"outdegree + recip + transTrip + {CROSS_BOTH} + Network(advice, outdegree + recip + {CROSS_BOTH})"


def test_kernel_cross_network_rows_match_python():
    """The kernel's row of every cross-network effect, on either network, equals Python's."""
    K = kernel()
    x, w, data = two_networks(n=70, seed=1)            # past 64 actors: two words per bit row
    _r, effs = S.effects(CROSS_FORM, data)
    sp = K._saom_spec(data, effs)
    assert sp.why is None
    ns, kn = int(sp.spec[1]), int(sp.spec[2])
    slot_of = sp.spec[4 + 4 * ns:4 + 4 * ns + 2 * kn:2]
    for i in (0, 5, 69):
        rows, _b = K.saom_change(data, effs, x, None, i, w=w)
        off = np.arange(len(x)) != i
        for e, s in zip([e for e in effs if e.beh is None], slot_of):
            X, W = (w, x) if e.on2 else (x, w)
            want = e.row(S._Row(X[None], np.array([i]), X.sum(0)[None], X.sum(1)[None], None, W[None]))[0]
            assert np.allclose(rows[s][off], want[off], rtol=1e-12, atol=1e-12), (e.key, i)


def test_engines_agree_on_two_networks():
    """Two co-evolving networks with every cross-network effect on both: the compiled and the Python
    sampler agree (statistics within noise, scores of mean 0), the networks reached included."""
    x, w, data = two_networks(n=10, seed=4)
    rng = np.random.default_rng(4)
    flip = lambda a: np.where(rng.random(a.shape) < 0.15, 1 - a, a) * (1 - np.eye(len(a)))   # noqa: E731
    data.Y, data.net2.Y = [x, flip(x), flip(x)], [w, flip(w), flip(w)]
    rates, effs = S.effects(CROSS_FORM, data)
    theta = np.array([3.0, 2.0, 2.5, 1.5, -1.2, 1.0, 0.2, 0.6, 0.4, 0.3, 0.2, -0.2, 0.1, -0.1, 0.2,
                      -1.0, 0.8, 0.5, 0.3, 0.4, 0.2, -0.2, 0.1, -0.1, 0.2])
    assert len(theta) == 4 + len(effs)
    out = _engines(data, rates, effs, theta, seed=5)
    assert out["kernel"][0][:, 2].mean() > 0                          # the second network's ties change


def test_engines_agree_on_two_networks_and_a_behaviour():
    """A behaviour co-evolving with two networks (it reads the first) runs compiled too."""
    x, zw, v, data = behaviour_toy(n=10, seed=6)
    w = (np.random.default_rng(6).random((10, 10)) < 0.3) * (1 - np.eye(10))
    data.Y = [x, x]
    data.net2 = S.Net2("advice", [w, w])
    rates, effs = S.effects("outdegree + recip + crprod + simX(z) + Network(advice, outdegree + to + altX(z)) "
                            "+ Behaviour(z, linear + avSim)", data)
    from guess import ergmkernel
    assert ergmkernel.saom_unsupported(data, effs) is None
    theta = np.array([3.0, 2.5, 1.5, -1.0, 0.8, 0.5, 0.7, -1.2, 0.3, 0.4, 0.1, 1.0])
    _engines(data, rates, effs, theta, seed=7)


def test_three_networks_with_composition_and_missing_per_network(monkeypatch):
    """Three networks told apart by relation: cross effects name the network they read, missing= is
    given per network, an actor absent from a wave is absent from every network, and both engines agree."""
    monkeypatch.setattr(S, "estimate", lambda data, rates, effs, theta, free, rng, D=None, n3=1000, phase3=None: (
        phase3.update(S=np.eye(len(theta)), dev=np.zeros(len(theta)), Zp=np.zeros((1, 1, len(theta))), Jp=None)
        or (theta, np.eye(len(theta)), np.eye(len(theta)), np.zeros(len(theta)), 0.0, 0)))
    s = sampson()
    assert s.run("Edge.relation = 'like'\n"
                 "for st in ['w1', 'w2', 'w3']:\n    loadState(st)\n"
                 "    for e in list(g.edges):\n        if e.nominations > 1:\n"
                 "            a = addDirectedEdge(e.node2, e.node1)\n            a.relation = 'esteem'\n"
                 "        if e.nominations == 3 or e.node1.name < e.node2.name:\n"
                 "            b = addDirectedEdge(e.node1, e.node2)\n            b.relation = 'advice'\n"
                 "    if st == 'w2':\n        remove([g.nodes[0]])\n"
                 "    saveState(st)"), s.rec.of("error")
    form = ("outdegree + recip + crprod(esteem) + Network(esteem, outdegree + crprodRecip(like)) "
            "+ Network(advice, outdegree + crprod(like) + to(esteem))")
    f = ev(s, f"saom({form}, {W}, net='like', missing={{'advice': [[], ['Peter'], []]}}, seed=1)")
    assert f.keys[:6] == ["rate 1", "rate 2", "rate esteem 1", "rate esteem 2", "rate advice 1", "rate advice 2"]
    assert f.keys[6:] == ["outdegree", "recip", "crprod(esteem)", "esteem: outdegree", "esteem: crprodRecip(like)",
                          "advice: outdegree", "advice: crprod(like)", "advice: to(esteem)"]
    data, rates, effs = f._sim
    a = data.names.index("John Bosco")
    assert [x.name for x in data.nets] == ["esteem", "advice"]
    assert not data.pres[1][a] and not data.act0[0][a] and not data.act0[1][a]    # absent at wave 2
    assert data.obs is None and data.nets[0].obs is None and data.nets[1].obs is not None
    r = data.names.index("Peter")
    rest = [j for j in range(data.n) if j not in (a, r)]     # (ties with the absent actor carry over: observed)
    assert data.nets[1].obs[0][r, rest].sum() == 0 and data.nets[1].obs[1][r, rest].sum() == 0
    theta = np.array([3.0, 2.5, 1.5, 1.2, 1.0, 1.4, -1.0, 0.8, 0.5, -1.0, 0.6, -1.2, 0.7, 0.4])
    out = _engines(data, rates, effs, theta, B=800, seed=3)
    for eng in out:
        ends = out[eng][2]
        assert isinstance(ends[0], tuple) and len(ends[0]) == 3
        for k, d in enumerate([data] + data.nets):         # the absent actor's ties stay as they were, in every network
            assert (ends[0][k][:, a] == d.Y[0][a]).all() and (ends[0][k][:, :, a] == d.Y[0][:, a]).all()
    for code, msg in [(f"saom({form}, {W})", "name the first network with saom(..., net=name)"),
                      (f"saom({form}, {W}, net='like', missing={{'help': [None, None, None]}})", "not one of the networks")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


def two_behaviours(n=10, seed=3, up=False):
    """A network in two waves and behaviours z and y (1 to 4; up: z only rises), and a covariate v."""
    rng = np.random.default_rng(seed)
    x0 = (rng.random((n, n)) < 0.3).astype(float)
    np.fill_diagonal(x0, 0)
    x1 = np.where(rng.random((n, n)) < 0.15, 1 - x0, x0) * (1 - np.eye(n))
    z0 = rng.integers(1, 4, n).astype(float)
    W = {"z": [z0, np.minimum(z0 + (rng.random(n) < 0.4), 4) if up else rng.integers(1, 5, n).astype(float)],
         "y": [rng.integers(1, 5, n).astype(float) for _ in range(2)]}
    v = rng.integers(0, 3, n).astype(float)
    return S.Data([str(k) for k in range(n)], [x0, x1], lambda nm: list(v), None, ["a", "b"], waves=lambda nm: W[nm]), v


def test_two_behaviours_statistics_and_engines():
    """Two behaviours with effects of each other (effFrom, avXAlt, totXAlt: the other at the period's
    start, as RSiena's targets), behaviour rate effects, creation and maintenance, and an interaction:
    the statistics are the manual's (brute force) and both engines agree."""
    data, v = two_behaviours()
    form = ("outdegree + recip + simX(z) + egoX(y) + Behaviour(z, linear + quad + avSim + effFrom(y) + avXAlt(y) + "
            "rate(outRate) + creation(avAlt) + maintenance(linear) + indeg:effFrom(v)) + "
            "Behaviour(y, linear + totXAlt(z) + rate(egoX(v)) + rate(inRate))")
    rates, effs = S.effects(form, data)
    assert [b.name for b in data.behs] == ["z", "y"] and [r[3] for r in rates] == [-1, -2, -2]
    z, y = data.behs
    x0, x1 = data.Y
    zc0, zc1, yc0, yc1 = z.waves[0] - z.mean, z.waves[1] - z.mean, y.waves[0] - y.mean, y.waves[1] - y.mean
    out = S._stats(data, rates, effs, 0, [x1[None]], [z.waves[1][None], y.waves[1][None]])[0]
    got = dict(zip([r[0] for r in rates] + [e.key for e in effs], out[S._nrates(data):]))
    deg = np.maximum(x0.sum(1), 1)
    up, down = z.waves[1] > z.waves[0], z.waves[1] < z.waves[0]
    assert got["z: effFrom(y)"] == pytest.approx((zc1 * yc0).sum())
    assert got["z: avXAlt(y)"] == pytest.approx((zc1 * (x0 @ yc0) / deg).sum())
    assert got["y: totXAlt(z)"] == pytest.approx((yc1 * (x0 @ zc0)).sum())
    assert got["z: creation(avAlt)"] == pytest.approx(((zc1 - zc0) * (x0 @ zc1) / deg)[up].sum())
    assert got["z: maintenance(linear)"] == pytest.approx((zc0 - zc1)[down].sum())
    vc = v - v.mean()
    assert got["z: indeg:effFrom(v)"] == pytest.approx((zc1 * x0.sum(0) * vc).sum())
    assert got["z: rate(outRate)"] == np.abs(z.waves[1] - z.waves[0]) @ x0.sum(1)
    assert got["y: rate(egoX(v))"] == pytest.approx(np.abs(y.waves[1] - y.waves[0]) @ vc)
    theta = np.array([3.0, 2.0, 1.5, 0.3, 0.2, -0.1, -1.0, 0.8, 0.4, 0.2, 0.3, -0.2, 1.0, 0.3, 0.2, 0.4, -0.3, 0.2,
                      -0.1, 0.4])
    assert len(theta) == S._nrates(data) + len(rates) + len(effs)
    from guess import ergmkernel
    assert ergmkernel.saom_unsupported(data, effs) is None
    _engines(data, rates, effs, theta, B=800, seed=2)


def test_up_only_behaviour():
    """A behaviour that only rose in a period can't go down there (RSiena's upOnly); if it only
    rose in every period its linear effect isn't identified (saom says so)."""
    data, _v = two_behaviours(up=True)
    rates, effs = S.effects("outdegree + Behaviour(z, linear + avAlt)", data)
    assert data.beh.only == [1]
    out = _engines(data, rates, effs, np.array([2.0, 2.0, -1.0, 0.5, 0.5]), B=400, seed=1)
    for eng in out:
        assert (out[eng][3][0] >= data.beh.waves[0]).all()
    s = sampson()
    assert s.run("Node.z = 1\nfor k, w in enumerate(['w1', 'w2', 'w3']):\n    loadState(w)\n"
                 "    for v in list(g.nodes)[:4 * k]:\n        v.z = 1 + k\n    saveState(w)")
    assert not s.run("saom(outdegree + Behaviour(z, linear), waves=['w1', 'w2', 'w3'])")
    assert "only rises in every period" in s.rec.of("error")[-1]["summary"], s.rec.of("error")[-1]["summary"]


def _quick(monkeypatch):
    """saom without estimation (the targets and data only)."""
    monkeypatch.setattr(S, "estimate", lambda data, rates, effs, theta, free, rng, D=None, n3=1000, phase3=None: (
        phase3.update(S=np.eye(len(theta)), dev=np.zeros(len(theta)), Zp=np.zeros((1, 1, len(theta))), Jp=None)
        or (theta, np.eye(len(theta)), np.eye(len(theta)), np.zeros(len(theta)), 0.0, 0)))


def test_one_mode_and_two_mode_networks(monkeypatch):
    """Sampson's liking (one-mode, among the monks) co-evolving with a made-up two-mode network of
    the monks' activities: the mixed cross effects (fromW on the one-mode network, to and outActIntn
    on the two-mode one) are the manual's, the activities never act or get liking ties, both
    engines agree, and saomGOF checks either network (the one-mode one over the monks)."""
    s = sampson()
    assert s.run("Node.side = 'monk'\nEdge.relation = 'like'\nNode.size2 = 0.0\n"
                 "for k, st in enumerate(['w1', 'w2', 'w3']):\n    loadState(st)\n"
                 "    monks = list(g.nodes)\n    acts = [addNode('act%d' % a) for a in range(3)]\n"
                 "    for a, v in enumerate(acts):\n        v.side = 'act'\n        v.size2 = a * a\n"
                 "    for c, v in enumerate(monks):\n        addDirectedEdge(v, acts[(c + k * (c % 2)) % 3]).relation = 'act'\n"
                 "        if c % 3 == 0:\n            addDirectedEdge(v, acts[(c * k + 1) % 3]).relation = 'act'\n"
                 "    saveState(st)"), s.rec.of("error")
    _quick(monkeypatch)
    form = ("outdegree + recip + fromW(act) + outActIntn(act) + Network(act, outdegree + inPopSqrt + to(like) + "
            "outActIntn(like))")
    f = ev(s, f"saom({form}, {W}, net='like', bipartite='side', seed=1)")
    data, rates, effs = f._sim
    assert data.twomode == [False, True] and list(data.mode1).count(False) == 3
    m1 = data.mode1
    z = dict(zip(f.keys, data.z))
    X, A = data.Y, data.nets[0].Y
    assert z["fromW(act)"] == sum((X[m + 1] * (A[m] @ A[m].T)).sum() for m in range(2))
    assert z["act: to(like)"] == sum((A[m + 1] * (X[m] @ A[m + 1])).sum() for m in range(2))
    for k, F in enumerate([data] + data.nets):         # the activities: structural zeros, never acting
        fx = F.fixed[0] | np.eye(data.n, dtype=bool)
        assert fx[~m1].all() and (fx[:, ~m1].all() if k == 0 else not fx[m1][:, ~m1].any())
    theta = np.array([3.0, 2.0, 1.0, 1.0, -1.5, 1.0, 0.3, 0.2, -1.0, 0.2, 0.3, -0.2])
    out = _engines(data, rates, effs, theta, B=600, seed=4)
    for eng in out:
        like, act = out[eng][2][0]
        assert not like[:, ~m1].any() and not like[:, :, ~m1].any() and not act[:, ~m1].any()
    for code, msg in [(f"saom(outdegree + crprod(act) + Network(act, outdegree), {W}, net='like', bipartite='side')",
                       "doesn't fit a one-mode network read with a two-mode act"),
                      (f"saom(outdegree + Network(act, outdegree + recip), {W}, net='like', bipartite='side')",
                       "isn't for two-mode networks")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])
    s.ns["f"] = f
    rows = ev(s, "saomGOF(f, 'triads', samples=10)")
    assert sum(r["observed"] for r in rows) == 2 * math.comb(int(m1.sum()), 3)      # the monks' triads only
    assert {r["statistic"].split(" <=")[0] for r in ev(s, "saomGOF(f, samples=10, network='act')")} == {
        "indegree", "outdegree"}


def test_continuous_behaviour_with_two_networks_joiners_missing_values_and_groups(monkeypatch):
    """A continuous behaviour beside a second network, with a missing value, and with an actor
    joining at wave 2: the targets leave the missing and absent out, both engines agree, and with
    groups the behaviour is centered by the mean over all groups (RSiena takes it as one scale)."""
    s = sampson()
    assert s.run("Edge.relation = 'like'\nNode.z = 0.0\nNode.half = 'a'\n"
                 "for k, st in enumerate(['w1', 'w2', 'w3']):\n    loadState(st)\n"
                 "    for c, v in enumerate(g.nodes):\n        v.z = ((c * 7 + k * 3) % 10) / 4.0 + k * 0.3\n"
                 "        v.half = 'a' if c < 9 else 'b'\n"
                 "    for e in list(g.edges):\n        if e.nominations > 1:\n"
                 "            addDirectedEdge(e.node2, e.node1).relation = 'esteem'\n"
                 "    if k == 1:\n        g.nodes[3].z = None\n"
                 "    saveState(st)"), s.rec.of("error")
    _quick(monkeypatch)
    f = ev(s, f"saom(outdegree + recip + Network(esteem, outdegree + crprod) + Behaviour(z, avAlt, continuous=true), "
              f"{W}, net='like', seed=1)")
    data, rates, effs = f._sim
    b, h = data.beh, data.names.index("Peter")
    assert b.obs[0][h] == 0 and b.obs[1][h] == 0 and b.obs[0].sum() == data.n - 1
    assert dict(zip(f.keys, data.z))["scale z 1"] == pytest.approx((((b.waves[1] - b.waves[0]) * b.obs[0]) ** 2).sum())
    theta = np.array([2.0, 1.5, 1.0, 1.0, 0.8, 0.8, -1.0, 1.0, -1.2, 0.5, -0.5, 0.1, 0.3])
    assert len(theta) == len(f.keys)
    _engines(data, rates, effs, theta, B=400, seed=6)
    # a joiner at wave 2 (no values before): no moves until it's there, its first period left out of the targets
    zw = [w.copy() for w in b.waves]
    zw[0][0] = np.nan
    one = S.Data(data.names, None, None, None, data.labels, waves=lambda nm: zw)
    one.constrain([y.copy() for y in data.Y], spells={0: [(1, 2)]})
    rates, effs = S.effects("outdegree + recip + Behaviour(z, avAlt, continuous=true)", one)
    assert not one.act0[0][0] and one.act0[1][0] and one.beh.obs[0][0] == 0
    out = _engines(one, rates, effs, np.array([2.0, 1.5, 0.8, 0.8, -1.0, 1.0, -1.0, 0.1, 0.3]), B=400, seed=7)
    for eng in out:
        assert (out[eng][3][0][:, 0] == one.beh.waves[0][0]).all()
    g = ev(s, f"saom(outdegree + recip + Behaviour(z, avAlt, continuous=true), {W}, group='half', seed=1)")
    parts = g._sim[0].parts
    assert parts[0][0].beh.mean == parts[1][0].beh.mean and "scale z b 2" in g.keys


def test_two_networks_read_from_relation(monkeypatch):
    """A friendship network and an esteem network told apart by the edge field relation: the waves,
    the keys and the targets (the fit itself is checked against RSiena in docs/SAOM_PLAN.md)."""
    def quick(data, rates, effs, theta, free, rng, D=None, n3=1000, phase3=None):
        phase3.update(S=np.eye(len(theta)), dev=np.zeros(len(theta)), Zp=np.zeros((1, 1, len(theta))), Jp=None)
        return theta, np.eye(len(theta)), np.eye(len(theta)), np.zeros(len(theta)), 0.0, 0
    monkeypatch.setattr(S, "estimate", quick)
    s = sampson()
    assert s.run("Edge.relation = 'like'\n"
                 "for st in ['w1', 'w2', 'w3']:\n    loadState(st)\n"
                 "    for e in list(g.edges):\n        if e.nominations > 1:\n"
                 "            a = addDirectedEdge(e.node2, e.node1)\n            a.relation = 'esteem'\n"
                 "    saveState(st)"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + recip + crprod + Network(esteem, outdegree + crprodRecip), {W}, seed=1)")
    assert f.keys == ["rate 1", "rate 2", "rate esteem 1", "rate esteem 2", "outdegree", "recip", "crprod",
                      "esteem: outdegree", "esteem: crprodRecip"]
    d = f._sim[0]
    for m in range(3):
        assert (d.net2.Y[m] <= d.Y[m].T).all() and d.net2.Y[m].sum() > 0     # every esteem tie reverses a like tie
    z = d.z
    want_cp = sum((d.Y[m + 1] * d.net2.Y[m]).sum() for m in range(2))          # the other network at the start
    want_cr = sum((d.net2.Y[m + 1] * d.Y[m].T).sum() for m in range(2))
    assert z[6] == want_cp and z[8] == want_cr and z[2] == np.abs(d.net2.Y[1] - d.net2.Y[0]).sum()
    named = ev(s, f"saom(outdegree + Network(esteem, outdegree + crprod(like)), {W}, net='like', seed=1)")
    assert "esteem: like" in repr(named)
    s.ns["f"] = f
    # simulateSAOM saves both networks, each tie marked by relation; saomGOF checks the one named
    assert ev(s, "simulateSAOM(f)") == ["sim2", "sim3"]
    s.run("loadState('sim2')")
    rel = [e.relation for e in s.graph._edges_list()]
    assert rel.count("esteem") > 0 and rel.count("like") > 0 and set(rel) == {"like", "esteem"}
    rows = ev(s, "saomGOF(f, 'outdegree', samples=20, network='esteem')")
    for k in range(9):
        want = sum((Y.sum(1) <= k).sum() for Y in d.net2.Y[1:])
        assert {r["statistic"]: r["observed"] for r in rows}.get(f"outdegree <={k}", want) == want
    for code, msg in [(f"saom(outdegree + crprod, {W})", "needs a second network"),
                      (f"saom(outdegree + Network(esteem, outdegree + crprod(like)), {W})", "takes no argument"),
                      ("saomGOF(f, network='advice')", "names one of the fit's two networks")]:
        s.ns["f"] = f
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


def test_cycle4_matches_the_manual_and_the_kernel():
    """Two-mode four-cycles: the statistic counts actor i's four-cycles (twice the manual's 1/4 sum over
    j, k, h all different, as RSiena's ministeps), the row its change, and the kernel's row the same."""
    n1, n2, rng = 7, 5, np.random.default_rng(1)
    n = n1 + n2
    x = np.zeros((n, n))
    x[:n1, n1:] = rng.random((n1, n2)) < 0.5
    v = rng.integers(1, 5, n).astype(float)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"])
    data.mode1 = np.arange(n) < n1
    _r, effs = S.effects("outdegree + cycle4 + inPopSqrt + outActSqrt + egoX(v) + altX(v)", data)
    cyc = effs[1]

    def brute(X, i):
        return sum(X[i, j] * X[i, k] * X[h, j] * X[h, k] for j in range(n) for k in range(n) for h in range(n)
                   if len({i, j, k, h}) == 4) / 2
    assert np.allclose(cyc.stat(S._Whole(x[None]))[0], [brute(x, i) for i in range(n)])
    assert np.allclose((x * cyc.tie(S._Whole(x[None]))[0]).sum(1), [brute(x, i) for i in range(n)])
    for i in range(n1):
        row = cyc.row(S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None]))[0]
        for j in range(n1, n):
            a, b = x.copy(), x.copy()
            a[i, j], b[i, j] = 1, 0
            assert row[j] == pytest.approx(brute(a, i) - brute(b, i)), (i, j)
    # covariates centered over their own mode: egoX over the actors, altX over the second mode
    assert effs[4].row(S._Row(x[None], np.array([0]), x.sum(0)[None], x.sum(1)[None]))[0, 0] == pytest.approx(
        v[0] - v[:n1].mean())
    assert effs[5].stat(S._Whole(x[None]))[0, 0] == pytest.approx((x[0] * (v - v[n1:].mean())).sum())
    K = kernel()
    sp = K._saom_spec(data, effs)
    assert sp.why is None
    ns = int(sp.spec[1])
    for i in range(n1):
        rows, _b = K.saom_change(data, effs, x, None, i)
        R = S._Row(x[None], np.array([i]), x.sum(0)[None], x.sum(1)[None])
        for e, s in zip(effs, sp.spec[4 + 4 * ns::2]):
            assert np.allclose(rows[s][n1:], e.row(R)[0][n1:]), (e.key, i)
    for form, msg in [("outdegree + recip", "isn't for two-mode"), ("outdegree + simX(v)", "isn't for two-mode")]:
        with pytest.raises(GuessError, match=msg):
            S.effects(form, data)
    data.mode1 = None
    with pytest.raises(GuessError, match="is for two-mode"):
        S.effects("outdegree + cycle4", data)


def test_two_mode_fit_from_a_bipartite_field():
    """People and clubs (an undirected two-mode network, as GUESS draws one): actors' rates only,
    ties oriented from the actors, the targets of the manual's effects."""
    s = _s()
    rng = np.random.default_rng(5)
    ties = [[(a, c) for a in range(12) for c in range(4) if rng.random() < 0.3 + 0.1 * c] for _w in range(3)]
    s.ns["TIES"] = ties
    assert s.run("remove(list(g.nodes))\nNode.kind = 'person'\nfor k in range(12):\n    addNode('p%d' % k)\n"
                 "for k in range(4):\n    v = addNode('c%d' % k)\n    v.kind = 'club'\n"
                 "for k in range(3):\n    remove(list(g.edges))\n    for a, c in TIES[k]:\n"
                 "        addUndirectedEdge(g.nodes[12 + c], g.nodes[a])\n    saveState('w%d' % (k + 1))"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + cycle4 + inPopSqrt, {W}, bipartite=kind, seed=1, phase3=100)")
    d = f._sim[0]
    assert d.mode1.sum() == 12 and d.Y[0][:12, 12:].sum() == len(ties[0]) and d.Y[0][12:].sum() == 0
    from guess import ergmkernel
    assert f.engine == ("kernel" if ergmkernel.backend() else "python") and "12 actors x 4" in repr(f)
    assert d.z[0] == len(set(ties[0]) ^ set(ties[1]))
    assert (S._rates_at(d, [], f.theta, 0)[0][0][0][12:] == 0).all()
    s.ns["f"] = f
    assert ev(s, "simulateSAOM(f)") == ["sim2", "sim3"]
    s.run("loadState('sim2')")
    es = s.graph._edges_list()
    assert es and all(not e._directed and e._n1.kind != e._n2.kind for e in es)
    rows = ev(s, "saomGOF(f, samples=20)")         # the actors' outdegrees, the clubs' indegrees
    assert {r["statistic"].split()[0] for r in rows} == {"indegree", "outdegree"}
    obs = {r["statistic"]: r["observed"] for r in rows}
    for k in range(9):
        for key, want in [("indegree", sum((Y[:, 12:].sum(0) <= k).sum() for Y in d.Y[1:])),
                          ("outdegree", sum((Y[:12].sum(1) <= k).sum() for Y in d.Y[1:]))]:
            assert obs.get(f"{key} <={k}", want) == want, (key, k)
    for code, msg in [("saomGOF(f, 'triads')", "no statistic"),
                      (f"saom(outdegree + recip, {W}, bipartite=kind)", "isn't for two-mode")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"]


def test_behaviour_with_a_two_mode_network():
    """A behaviour of the actors of a two-mode network: the second mode has none (it never moves and
    isn't counted), both engines agree, and effects that need alters' behaviour are refused."""
    n1, n2 = 10, 4
    n = n1 + n2
    rng = np.random.default_rng(2)
    x = np.zeros((n, n))
    x[:n1, n1:] = rng.random((n1, n2)) < 0.4
    zw = [rng.integers(1, 5, n).astype(float) for _ in range(2)]
    v = rng.random(n)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"], waves=lambda nm: zw)
    data.mode1 = np.arange(n) < n1
    data.constrain(data.Y, None, [np.where(data.mode1[:, None] & ~data.mode1[None, :], 0.0, 10.0)] * 2)
    rates, effs = S.effects("outdegree + inPopSqrt + egoX(z) + Behaviour(z, linear + quad + outdeg + effFrom(v))", data)
    bh = data.beh
    assert bh.mean == pytest.approx(np.mean([w[:n1].mean() for w in zw])) and (bh.obs[0] == data.mode1).all()
    theta = np.array([3.0, 2.0, -1.0, 0.5, 0.3, 0.2, -0.3, 0.4, 0.5])
    for eng, (_Z, _J, _e, zends) in _engines(data, rates, effs, theta, seed=3).items():
        assert (zends[0][:, n1:] == bh.waves[0][n1:]).all() and np.ptp(zends[0][:, :n1]) > 0, eng
    for form, msg in [("outdegree + Behaviour(z, linear + avSim)", "isn't for a behaviour with a two-mode"),
                      ("outdegree + altX(z) + Behaviour(z, linear)", "use egoX")]:
        with pytest.raises(GuessError, match=msg):
            S.effects(form, data)


def test_second_network_missing_and_structural_values():
    """missing= and structural= hold for both networks: the second's fixed ties never change (both
    engines) and its missing ties are left out of its statistics."""
    x, w, data = two_networks(n=10, seed=4)
    rng = np.random.default_rng(4)
    flip = lambda a: np.where(rng.random(a.shape) < 0.15, 1 - a, a) * (1 - np.eye(len(a)))   # noqa: E731
    W1 = flip(w)
    data.Y, data.net2.Y = [x, flip(x)], [w, W1]
    code = np.zeros((10, 10))
    code[1, 2], code[3, 4] = 10, 11
    d2 = S.Data(data.names, None, None, None, ["a", "b"])
    Wm = [w.copy(), W1.copy()]
    Wm[1][5] = np.nan                                      # actor 5's ties in the second wave are missing
    d2.constrain(Wm, None, [code, code])
    data.net2 = S.Net2("advice", d2.Y)
    data.net2.obs, data.net2.fixed, data.net2.post, data.net2.Yend = d2.obs, d2.fixed, d2.post, d2.Yend
    rates, effs = S.effects("outdegree + recip + crprod + Network(advice, outdegree + recip + to)", data)
    zp = S._stats(data, rates, effs, 0, data.Y[1][None], None, data.net2.Yend[0][None])[0]
    o = d2.obs[0]
    assert zp[1] == (np.abs(d2.Y[1] - d2.Y[0]) * o).sum() and zp[5] == (d2.Y[1] * o).sum() and o[5].sum() == 1
    theta = np.array([3.0, 2.5, -1.2, 0.8, 0.5, -1.0, 0.6, 0.3])
    out = _engines(data, rates, effs, theta, seed=5)
    for eng, (_Z, _J, ends, _z) in out.items():
        W = ends[0][1]
        assert (W[:, 1, 2] == 0).all() and (W[:, 3, 4] == 1).all() and np.ptp(W.sum((1, 2))) > 0, eng


def test_second_network_rate_effects():
    """rate(egoX(v)), rate(outRate) and rate(inRate) inside Network(...): on the second network's
    rates and its own degrees; both engines agree and every score has mean 0; the targets weigh
    the second network's changes."""
    x, w, data = two_networks(n=10, seed=4)
    rng = np.random.default_rng(8)
    v = rng.random(10)
    data._values = lambda nm: list(v)
    flip = lambda a: np.where(rng.random(a.shape) < 0.15, 1 - a, a) * (1 - np.eye(len(a)))   # noqa: E731
    data.Y, data.net2.Y = [x, flip(x)], [w, flip(w)]
    data.net2.Yend = data.net2.Y[1:]
    rates, effs = S.effects("outdegree + recip + rate(outRate) + Network(advice, outdegree + crprod + rate(egoX(v)) + "
                            "rate(outRate) + rate(inRate))", data)
    assert [r[0] for r in rates] == ["rate(outRate)", "advice: rate(egoX(v))", "advice: rate(outRate)",
                                     "advice: rate(inRate)"] and [r[3] for r in rates] == [False, True, True, True]
    zp = S._stats(data, rates, effs, 0, data.Y[1][None], None, data.net2.Y[1][None])[0]
    dW = np.abs(data.net2.Y[1] - w)
    vc = v - v.mean()
    assert zp[3] == pytest.approx((dW.sum(1) * vc).sum()) and zp[4] == (dW.sum(1) * w.sum(1)).sum() \
        and zp[5] == (dW.sum(1) * w.sum(0)).sum() and zp[2] == (np.abs(data.Y[1] - x).sum(1) * x.sum(1)).sum()
    theta = np.array([3.0, 2.5, 0.1, 0.8, 0.15, -0.1, -1.2, 0.8, -1.0, 0.6])
    _engines(data, rates, effs, theta, seed=9)


# ---- maximum likelihood (method="ml") ----------------------------------------------------------

def _exact_loglik(effs, theta, x0, x1):
    """log P(x1 at time 1 | x0 at 0) of a tiny network: the matrix exponential of the generator
    over all its networks (Taylor series after scaling, then squaring)."""
    import itertools
    n = len(x0)
    dy = [(i, j) for i in range(n) for j in range(n) if i != j]
    states = list(itertools.product([0, 1], repeat=len(dy)))
    Q = np.zeros((len(states), len(states)))
    for a, st in enumerate(states):
        X = np.zeros((n, n))
        X[tuple(np.array(dy).T)] = st
        for i in range(n):
            R = S._Row(X[None], np.array([i]), X.sum(0)[None], X.sum(1)[None])
            d = 1 - 2 * R.xi
            d[0, i] = 0
            U = sum(b * e.row(R)[0] * d[0] for b, e in zip(theta[1:], effs))
            P = np.exp(U - U.max())
            P /= P.sum()
            for j in range(n):
                if j != i:
                    t = list(st)
                    t[dy.index((i, j))] ^= 1
                    Q[a, states.index(tuple(t))] += theta[0] * P[j]
        Q[a, a] = -Q[a].sum()
    s = 8
    B, E, T = Q / 2 ** s, np.eye(len(Q)), np.eye(len(Q))
    for k in range(1, 20):
        T = T @ B / k
        E = E + T
    for _ in range(s):
        E = E @ E
    key = lambda x: states.index(tuple(int(x[i, j]) for i, j in dy))     # noqa: E731
    return math.log(E[key(x0), key(x1)])


@pytest.mark.parametrize("engine", ["python", "kernel"])
def test_ml_chains_give_the_exact_score_and_information(engine):
    """The Metropolis-Hastings chains between two waves of 3 actors: their mean complete-data
    score is the gradient of the exact log-likelihood (Fisher's identity), and the mean information
    less the scores' covariance is its negative Hessian (Louis), both by finite differences."""
    from guess import saomml as ML
    from guess.ergm import use_engine
    if engine == "kernel":
        kernel()
    x0 = np.array([[0, 1, 0], [0, 0, 0], [1, 0, 0]], float)
    x1 = np.array([[0, 1, 1], [1, 0, 0], [0, 0, 0]], float)
    data = S.Data(["a", "b", "c"], [x0, x1], None, None, ["w1", "w2"])
    data.constrain([x0, x1])
    _r, effs = S.effects("outdegree + recip", data)
    theta, h, E3 = np.array([1.5, -0.5, 0.8]), 1e-4, np.eye(3) * 1e-4
    f = lambda th: _exact_loglik(effs, th, x0, x1)     # noqa: E731
    grad = np.array([(f(theta + e) - f(theta - e)) / (2 * h) for e in E3])
    hess = np.array([[(f(theta + a + b) - f(theta + a - b) - f(theta - a + b) + f(theta - a - b)) / (4 * h * h)
                      for b in E3] for a in E3])
    rng = np.random.default_rng(1)
    with use_engine(engine):
        ch = ML.Chains(data, rng, 5)
        ch.steps = [20]
        for _ in range(100):
            ML.draw(data, effs, theta, ch, rng)
        Ss, Hs = map(np.array, zip(*[ML.draw(data, effs, theta, ch, rng) for _ in range(3000)]))
    assert np.allclose(Ss.mean(0), grad, atol=0.1), (Ss.mean(0), grad)
    assert np.allclose(Hs.mean(0) - np.cov(Ss.T, bias=True), -hess, atol=0.15), (Hs.mean(0) - np.cov(Ss.T), -hess)


def _exact_beh(data, effs, theta, x0, z0, ends, V, fix):
    """As _exact_loglik with a behaviour (its statistics from the kernel's saom_change), actors'
    rates lam exp(theta[2] V) (V centered), structural ties fix that can't change, and the
    end's probability summed over ends (the completions of values missing there)."""
    import itertools
    K = kernel()
    n, bh = len(x0), data.beh
    dy = [(i, j) for i in range(n) for j in range(n) if i != j]
    zs = list(itertools.product(range(int(bh.lo), int(bh.hi) + 1), repeat=n))
    states = [(st, zz) for st in itertools.product([0, 1], repeat=len(dy)) for zz in zs]
    idx = {s_: a for a, s_ in enumerate(states)}
    lam, lz, ne = theta[0] * np.exp(theta[2] * V), theta[1], sum(e.beh is None for e in effs)
    beta, gam = theta[3:3 + ne], theta[3 + ne:]
    Q = np.zeros((len(states), len(states)))
    for a, (st, zz) in enumerate(states):
        X = np.zeros((n, n))
        X[tuple(np.array(dy).T)] = st
        z = np.array(zz, float)
        for i in range(n):
            rows, bst = K.saom_change(data, effs, X, z, i)
            d = 1 - 2 * X[i]
            d[i] = 0
            U = np.where(fix[i], -np.inf, beta @ (rows[:ne] * d))
            U[i] = 0
            P = np.exp(U - U.max())
            P /= P.sum()
            Uz = gam @ (bst - bst[:, 1:2])
            Uz[[z[i] <= bh.lo, False, z[i] >= bh.hi]] = -np.inf
            Pz = np.exp(Uz - Uz.max())
            Pz /= Pz.sum()
            for j in range(n):
                if j != i and P[j] > 0:
                    t = list(st)
                    t[dy.index((i, j))] ^= 1
                    Q[a, idx[(tuple(t), zz)]] += lam[i] * P[j]
            for dz in (-1, 1):
                if Pz[dz + 1] > 0:
                    z2 = list(zz)
                    z2[i] += dz
                    Q[a, idx[(st, tuple(z2))]] += lz * Pz[dz + 1]
        Q[a, a] = -Q[a].sum()
    sc = 10
    B, E, T = Q / 2 ** sc, np.eye(len(Q)), np.eye(len(Q))
    for k in range(1, 25):
        T = T @ B / k
        E = E + T
    for _ in range(sc):
        E = E @ E
    key = lambda x, z: idx[(tuple(int(x[i, j]) for i, j in dy), tuple(int(v) for v in z))]     # noqa: E731
    return math.log(sum(E[key(x0, z0), key(x1, z1)] for x1, z1 in ends))


def test_ml_chains_with_a_behaviour_and_missing_values_give_the_exact_score():
    """The kernel's mixed chains of network and behaviour ministeps (range limits, a rate effect, a
    structural zero, a tie and a behaviour value missing at the end, free there): their mean
    complete-data score is the gradient of the exact log-likelihood, and their observed information's
    diagonal its curvature."""
    from guess import saomml as ML
    from guess.ergm import use_engine
    kernel()
    x0 = np.array([[0, 1, 0], [0, 0, 0], [1, 0, 0]], float)
    x1 = np.array([[0, 1, np.nan], [1, 0, 0], [0, 0, 0]])
    V = np.array([0.5, -1.0, 0.8])
    data = S.Data(["a", "b", "c"], [x0, x1], lambda nm: list(V), None, ["w1", "w2"],
                  lambda nm: [[0.0, 1.0, 0.0], [1.0, None, 0.0]])
    c = np.zeros((3, 3))
    c[1, 2] = 10
    data.constrain([x0, x1], codes=[c, c])
    rates, effs = S.effects("rate(egoX(v)) + outdegree + recip + egoX(z) + Behaviour(z, avSim)", data)
    fix = c == 10
    ends = [(np.where(np.isnan(x1), a, x1), np.array([1.0, b, 0.0])) for a in (0, 1) for b in (0, 1)]
    theta = np.array([1.5, 0.9, 0.4, -0.5, 0.8, 0.4, 0.7])
    f = lambda th: _exact_beh(data, effs, th, x0, np.array([0.0, 1.0, 0.0]), ends, V - V.mean(), fix)     # noqa: E731
    h, E7 = 1e-4, np.eye(7) * 1e-4
    f0 = f(theta)
    fp, fm = np.array([f(theta + e) for e in E7]), np.array([f(theta - e) for e in E7])
    grad, curv = (fp - fm) / (2 * h), (fp - 2 * f0 + fm) / h ** 2
    rng = np.random.default_rng(1)
    with use_engine("kernel"):
        ch = ML.Chains(data, rng, 5)
        ch.steps = [30]
        for _ in range(200):
            ML.draw(data, effs, theta, ch, rng, rates=rates)
        Ss, Hs = map(np.array, zip(*[ML.draw(data, effs, theta, ch, rng, rates=rates) for _ in range(5000)]))
    assert np.allclose(Ss.mean(0), grad, atol=0.12), (Ss.mean(0), grad)
    assert np.allclose(np.diag(Hs.mean(0) - np.cov(Ss.T, bias=True)), -curv, atol=0.15)


def test_ml_kernel_matches_python_step_probabilities():
    """The kernel's chain (score functions and information) against path_eval's on the same chain."""
    from guess import saomml as ML
    k = kernel()
    x, v, _w, data = toy(n=9, seed=2)
    x1 = np.where(np.random.default_rng(3).random(x.shape) < 0.2, 1 - x, x) * (1 - np.eye(9))
    data.constrain([x, x1])
    _r, effs = S.effects("outdegree + recip + transTrip + creation(inPop) + maintenance(transTies) + egoX(v) + "
                         "gwespFF + recip:egoX(v)", data)
    beta = np.array([-1.0, 1.2, 0.3, -0.2, 0.4, 0.3, 0.2, -0.5])
    ch = ML.Chains(data, np.random.default_rng(0), 5)
    I, J, s, H, _a, tried, ll = k.saom_ml(data, effs, beta, 2.0, x, *ch.paths[0], 300, np.random.default_rng(4), 10)
    assert tried.sum() == 300 and (ML._state(x, I, J, len(I)) == x1).all()
    lp, s2, H2 = ML.path_eval(effs, beta, x, I, J, info=True)
    assert np.allclose(s, s2) and np.allclose(H, H2) and ll == pytest.approx(lp.sum())


def test_ml_fit_recovers_a_simulated_panels_effects():
    kernel()
    n, rng = 16, np.random.default_rng(3)
    x = (rng.random((n, n)) < 0.2).astype(float)
    np.fill_diagonal(x, 0)
    v = rng.integers(0, 2, n).astype(float)
    data = S.Data([str(k) for k in range(n)], [x, x], lambda nm: list(v), None, ["a", "b"])
    rates, effs = S.effects("outdegree + recip + altX(v)", data)
    truth = np.array([4.0, -1.4, 1.5, 0.8])
    waves = [x]
    for _ in range(2):
        data.Y = [waves[-1], waves[-1]]
        waves.append(S.simulate(data, rates, effs, truth, 1, rng, keep=True)[2][0][0])
    data.constrain(waves)
    from guess import saomml as ML
    theta, cov, info, t, overall, _n, notes = ML.estimate_ml(data, effs, np.array([4.0, 4.0, -1.0, 0.0, 0.0]),
                                                             np.ones(5, bool), np.random.default_rng(1), n3=300)
    se = np.sqrt(np.diag(cov))
    assert overall < 0.35 and (np.abs(t) < 0.25).all(), (overall, t)
    assert (np.abs(theta[2:] - truth[1:]) < 2.5 * se[2:]).all(), (theta, se)
    assert np.allclose(cov @ info, np.eye(5), atol=1e-8) and "Metropolis-Hastings" in notes[-1]


def test_ml_fit_in_the_session():
    kernel()
    s = sampson()
    f = ev(s, f"saom(outdegree + recip + fix(transTrip, 0.2), {W}, seed=1, method='ml', phase3=200)")
    assert f.method == "ml" and "maximum likelihood" in repr(f) and f.se["fix(transTrip, 0.2)"] is None
    assert f.coef["recip"] > 0 and f.coef["outdegree"] < 0 and all(e > 0 for k, e in f.se.items() if "fix" not in k)
    assert s.run("simulateSAOM(__r, seed=2)"), s.rec.of("error")
    g = ev(s, f"saom(outdegree + recip + fix(transTrip, 0.2), {W}, seed=2, method='ml', phase3=100, start=__r)")
    assert abs(g.coef["recip"] - f.coef["recip"]) < f.se["recip"]
    for code, msg in [(f"saom(outdegree + recip, {W}, method='mle')", 'method= is "mom"'),
                      (f"saom(outdegree + recip + rate(outRate), {W}, method='ml')", "doesn't handle degree rate effects"),
                      (f"saom(outdegree + test(recip), {W}, method='ml')", "test()"),
                      ("saomTest(f, time=true)", "method-of-moments")]:
        s.ns["f"] = f
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


def test_ml_and_bayes_with_a_behaviour_groups_and_missing_ties_in_the_session():
    kernel()
    s = behaviour_sampson()
    f = ev(s, f"saom(outdegree + recip + egoX(z) + Behaviour(z, linear), {W}, seed=1, method='ml', phase3=100)")
    assert f.keys[:4] == ["rate 1", "rate 2", "rate z 1", "rate z 2"] and f.engine == "kernel"
    assert all(e > 0 for e in f.se.values()) and f.maxratio < 0.5
    g = ev(s, f"saom(outdegree + recip, waves=[['w1', 'w2'], ['w2', 'w3']], seed=1, method='ml', phase3=100, "
              "missing=[[None, ['Ambrose']], None])")
    assert len(g.keys) == 4 and all(e > 0 for e in g.se.values())
    b = ev(s, "saom(outdegree + recip, waves=[['w1', 'w2'], ['w2', 'w3'], ['w1', 'w3']], seed=1, method='bayes', "
              "phase3=100, random=['recip'], prior={'outdegree': [-1, 2]})")
    text = repr(b)
    assert b.random["recip"].shape == (100, 3) and "between-group s.d." in text and "recip: s.d." in text
    for code, msg in [(f"saom(outdegree + recip, {W}, method='bayes', random=['recip'])", "several groups"),
                      ("saom(outdegree + recip, waves=[['w1', 'w2'], ['w2', 'w3']], method='bayes', random=['nope'])",
                       "the model's free effects (outdegree, recip), not nope"),
                      (f"saom(outdegree + recip, {W}, method='bayes', prior={{'nope': 1}})", "prior= names 'nope'")]:
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


# ---- continuous behaviour (Behaviour(..., continuous=true)) ---------------------------------------

def test_continuous_behaviour_targets_scores_and_engines():
    """RSiena's targets for a continuous behaviour (checked on s50's alcohol: 37, 45, 86.79, 11.67
    and 53.91 there): its squared change per period (the time scales), next times last value
    (feedback), the next values (intercept) and the next value times the effect's statistic per
    unit of z (avAlt: the mean of the alters' next values, ties at the start). Both engines agree and
    every score function has mean 0."""
    x0, v, _w, data = toy(n=10, seed=5)
    rng = np.random.default_rng(2)
    x1 = np.where(rng.random(x0.shape) < 0.15, 1 - x0, x0) * (1 - np.eye(10))
    zs = [rng.normal(0, 1, 10) for _ in range(2)]
    data = S.Data(data.names, [x0, x1], data._values, None, ["a", "b"], lambda nm: [list(z) for z in zs])
    data.constrain([x0, x1])
    rates, effs = S.effects("outdegree + recip + egoX(z) + Behaviour(z, avAlt + indeg, continuous=true)", data)
    assert [e.key for e in effs][3:] == ["z: feedback", "z: intercept", "z: avAlt", "z: indeg"]
    mean = np.mean([z.mean() for z in zs])
    a, b = zs[0] - mean, zs[1] - mean
    zp = S._stats(data, rates, effs, 0, x1[None], zs[1][None])[0]
    av = (x0 @ b) / np.maximum(x0.sum(1), 1)
    assert np.allclose(zp[[1, 5, 6, 7, 8]], [((b - a) ** 2).sum(), (b * a).sum(), b.sum(), (b * av).sum(),
                                            (b * x0.sum(0)).sum()])
    _engines(data, rates, effs, np.array([3.0, 0.8, -1.0, 1.0, 0.3, -0.6, 0.2, 0.5, 0.1]), B=2000, seed=3)


def test_continuous_behaviour_fit_in_the_session():
    kernel()
    s = behaviour_sampson()
    assert s.run("addNodeField('q', DOUBLE, 0.0)\nfor k in [1, 2, 3]:\n    loadState('w%d' % k)\n"
                 "    for i, v in enumerate(g.nodes):\n        v.q = v.z + 0.37 * ((i * k) % 5) - 0.1 * k\n"
                 "    saveState('w%d' % k)"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + recip + egoX(q) + Behaviour(q, avAlt, continuous=true), {W}, seed=1, phase3=200)")
    assert f.keys[2:4] == ["scale q 1", "scale q 2"] and "q: feedback" in f.keys and f.engine == "kernel"
    assert f.coef["q: feedback"] < 0 and f.maxratio < 0.3 and all(e > 0 for e in f.se.values())
    assert "q scale period 1" in repr(f)
    gof = ev(s, "saomGOF(__r, 'behaviour', samples=50)")
    assert len(gof) == 9
    for code, msg in [(f"saom(outdegree + Behaviour(q, quad, continuous=true), {W})", "isn't for a continuous behaviour"),
                      (f"saom(outdegree + Behaviour(z, feedback), {W})", "is for a continuous behaviour"),
                      (f"saom(outdegree + Behaviour(q, avAlt, continuous=true), {W}, method='ml')", "a continuous behaviour"),
                      (f"saom(outdegree + Behaviour(q, avAlt), {W})", "integer values"),
                      ("saomPath(f)", "continuous behaviour has none")]:
        s.ns["f"] = f
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])


# ---- Bayesian estimation (method="bayes") ------------------------------------------------------

def test_bayes_posterior_agrees_with_ml_on_a_simulated_panel():
    """With a vague prior the posterior mean is near the maximum likelihood estimate and the
    posterior s.d. near its standard error."""
    from guess import saomml as ML
    kernel()
    n, rng = 16, np.random.default_rng(3)
    x = (rng.random((n, n)) < 0.2).astype(float)
    np.fill_diagonal(x, 0)
    data = S.Data([str(k) for k in range(n)], [x, x], None, None, ["a", "b"])
    rates, effs = S.effects("outdegree + recip", data)
    waves = [x]
    for _ in range(2):
        data.Y = [waves[-1], waves[-1]]
        waves.append(S.simulate(data, rates, effs, np.array([4.0, -1.4, 1.5]), 1, rng, keep=True)[2][0][0])
    data.constrain(waves)
    start, free = np.array([4.0, 4.0, -1.0, 0.0]), np.ones(4, bool)
    ml, cov, *_x = ML.estimate_ml(data, effs, start, free, np.random.default_rng(1), n3=300)
    mean, pcov, draws, notes, _x = ML.estimate_bayes(data, effs, start, free, np.random.default_rng(2), n3=1500)
    se, sd = np.sqrt(np.diag(cov)), np.sqrt(np.diag(pcov))
    assert draws.shape == (1500, 4) and "Posterior from 1500 draws" in notes[0]
    assert (np.abs(mean[2:] - ml[2:]) < 0.6 * se[2:]).all(), (mean, ml, se)
    assert (np.abs(sd[2:] / se[2:] - 1) < 0.4).all(), (sd, se)


def test_bayes_fit_in_the_session():
    kernel()
    s = sampson()
    f = ev(s, f"saom(outdegree + recip, {W}, seed=1, method='bayes', phase3=200, prior=5)")
    text = repr(f)
    assert f.method == "bayes" and "Bayesian" in text and "Posterior means" in text and "Convergence" not in text
    assert f.draws.shape == (200, 4) and "recip: 95% interval" in text and "N(0, 5^2)" in text
    assert f.coef["recip"] > 0 and all(e > 0 for e in f.se.values())
    assert not s.run(f"saom(outdegree + recip + rate(outRate), {W}, method='bayes')")
    assert 'method="bayes" doesn\'t handle degree rate effects' in s.rec.of("error")[-1]["summary"]


def test_max_degree_matches_rsiena():
    s = sampson()
    # RSiena 1.6.6, siena07 on these waves with MaxDegree = c(net = 4), seed 1, n3 2000: outdegree -1.293,
    # recip 1.388, transTrip 0.489 (without MaxDegree: -1.482, 1.279, 0.271)
    fit = ev(s, f"saom(outdegree + recip + transTrip, {W}, seed=1, phase3=200, maxDegree=4)")
    est = {r["effect"]: r["estimate"] for r in fit.rows()}
    assert abs(est["outdegree"] + 1.293) < 0.12 and abs(est["transTrip"] - 0.489) < 0.1, est
    assert not s.run(f"saom(outdegree + recip, {W}, maxDegree=3)")         # the waves have 4 ties out


def test_influence_table():
    s = behaviour_sampson()
    f = ev(s, f"saom(outdegree + recip + Behaviour(z, linear + quad + avAlt + avSim), {W}, seed=1, phase3=50)")
    b = f._sim[0].behs[0]
    c = {k: f.coef[f"z: {k}"] for k in ("linear", "quad", "avAlt", "avSim")}
    # RSiena's influenceTable (checked against RSiena 1.6.6 on s50 at its estimates, to 5 decimals): rows the
    # alters' value a, columns ego's z, each linear (z - m) + quad (z - m)^2 + avAlt (z - m)(a - m)
    # + avSim (1 - |z - a| / range - mean similarity)
    rows = s.ns["saomInfluence"](f).value
    assert [r["alter"] for r in rows] == [1, 2, 3]
    for r in rows:
        for z in (1, 2, 3):
            a, zc = r["alter"] - b.mean, z - b.mean
            want = (c["linear"] * zc + c["quad"] * zc ** 2 + c["avAlt"] * zc * a
                    + c["avSim"] * (1 - abs(z - r["alter"]) / b.r - b.sbar))
            assert abs(r[f"ego {z}"] - want) < 1e-4
    assert not s.run("saomInfluence(__r, behaviour='nope')")


def test_time_dummy_matches_rsiena():
    s = sampson()
    # RSiena 1.6.6, includeTimeDummy(eff, recip, timeDummy = "2") on these waves, seed 1, n3 2000: outdegree
    # -1.499, recip 1.282 (se .269), transTrip 0.278, dummy x recip -0.168 (se .439)
    fit = ev(s, f"saom(outdegree + recip + transTrip + timeDummy(recip, 2), {W}, seed=1, phase3=200)")
    est = {r["effect"]: r["estimate"] for r in fit.rows()}
    assert abs(est["recip"] - 1.282) < 0.12 and abs(est["timeDummy(recip, 2)"] + 0.168) < 0.15, est
    assert fit.engine == ("kernel" if __import__("guess.ergmkernel").ergmkernel.backend() else "python")
    assert not s.run(f"saom(outdegree + timeDummy(recip, 3), {W})")       # two periods
    assert not s.run(f"saom(outdegree + recip + transTrip + timeDummy(recip, 2), {W}, method='ml')")


def test_max_degree_and_time_dummy_in_the_kernel():
    """maxDegree: both engines agree and no run passes the limit. timeDummy: the kernel's period m
    draws exactly what the model without the dummy draws with recip + dummy x ((m == 1) - 1/2)."""
    K = kernel()
    s = sampson()
    f = ev(s, f"saom(outdegree + recip + transTrip, {W}, seed=1, phase3=50, maxDegree=4)")
    data, rates, effs = f._sim
    assert K.saom_unsupported(data, effs) is None
    out = _engines(data, rates, effs, f.theta, B=800)
    assert max(X.sum(-1).max() for X in out["kernel"][2]) <= 4
    f = ev(s, f"saom(outdegree + recip + transTrip + timeDummy(recip, 2), {W}, seed=1, phase3=50)")
    data, rates, effs = f._sim
    _r, base = S.effects("outdegree + recip + transTrip", data)
    th = np.array(f.theta)
    for m in (0, 1):
        tb = th[:-1].copy()
        tb[3] += th[-1] * ((m == 1) - 1 / 2)                 # rates 1, 2, outdegree, recip, transTrip, dummy
        P = S._rates_at(data, rates, th, m)
        a = K.saom_period(data, effs, th[2:], P, m, 50, True, np.random.default_rng(3))
        b = K.saom_period(data, base, tb[2:], P, m, 50, True, np.random.default_rng(3))
        assert np.array_equal(a[0][0], b[0][0])
        assert np.allclose(a[4][:, :3], b[4]) and np.allclose(a[4][:, 3], b[4][:, 1] * ((m == 1) - 1 / 2))
