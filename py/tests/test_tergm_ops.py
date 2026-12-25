"""tergm's operators (STATNET_PLAN step 4): Form, Persist, Diss, Cross and Change in
formula form, offsets, simulateTERGM, ergmGOF of a tergm fit and simulateERGM(count=).
R numbers: tergm 4.2.2 on the same three waves of Sampson's liking ties."""
import math
from pathlib import Path

import numpy as np
import pytest

from guess import ergm as E
from tests.test_small_batch import _s, ev

SAMPSON = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "sampson.gdf"
W = "['w1', 'w2', 'w3']"


@pytest.fixture(scope="module")
def s():
    s = _s()
    assert s.run(f"makeFromGDF({str(SAMPSON)!r})\nsaveState('all')\n"
                 "for k in [1, 2, 3]:\n    loadState('all')\n    remove(eval('like%d' % k) == false)\n"
                 "    saveState('w%d' % k)"), s.rec.of("error")
    return s


def coef(s, call):
    return ev(s, call).coef


def rows(x):
    return x.value if hasattr(x, "value") else x


def test_old_call_unchanged_and_the_same_as_the_formula(s):
    old = ev(s, f"tergm('edges + mutual', 'edges', {W})")
    new = ev(s, f"tergm(Form(edges + mutual) + Persist(edges), {W})")
    # the numbers the two-formula call gave before the operators came (same seeds, same path)
    # R tergm CMLE (Form edges -3.08, matched in the recipe); MCMC, so a tolerance rather than pinned digits
    assert old.coef == pytest.approx({"Form~edges": -3.10, "Form~mutual": 2.05, "Persist~edges": 0.7066}, abs=0.03)
    assert new.coef == old.coef and new.se == old.se and new.loglik == old.loglik
    assert repr(new.model) == "Form(edges + mutual) + Persist(edges)" and new.model == old.model
    assert ev(s, f"tergm(Form(edges) + Persist(edges), states={W})").coef == \
        ev(s, f"tergm(edges, edges, {W})").coef


def test_diss_is_persist_negated(s):
    p = ev(s, f"tergm(Form(edges + mutual) + Persist(edges), {W})")
    d = ev(s, f"tergm(Form(edges + mutual) + Diss(edges), {W})")
    assert d.coef["Diss~edges"] == pytest.approx(-p.coef["Persist~edges"], abs=1e-9)
    assert d.se["Diss~edges"] == pytest.approx(p.se["Persist~edges"])
    assert d.coef["Form~mutual"] == p.coef["Form~mutual"]


def test_closed_forms_and_one_sided_fits(s):
    w = [{(e._n1._name, e._n2._name) for e in s.graph.state_lookup(k).shown_edges()} for k in ("w1", "w2", "w3")]
    dy = 18 * 17
    logit = lambda q: math.log(q / (1 - q))               # noqa: E731
    f = coef(s, f"tergm(Form(edges), {W})")["Form~edges"]
    p = coef(s, f"tergm(Persist(edges), {W})")["Persist~edges"]
    c = coef(s, f"tergm(Cross(edges), {W})")["Cross~edges"]
    ch = coef(s, f"tergm(Change(edges), {W})")["Change~edges"]
    assert f == pytest.approx(logit((len(w[1] - w[0]) + len(w[2] - w[1])) / (2 * dy - len(w[0]) - len(w[1]))))
    assert p == pytest.approx(logit((len(w[0] & w[1]) + len(w[1] & w[2])) / (len(w[0]) + len(w[1]))))
    assert c == pytest.approx(logit((len(w[1]) + len(w[2])) / (2 * dy)))          # pooled waves 2 and 3
    assert ch == pytest.approx(logit((len(w[0] ^ w[1]) + len(w[1] ^ w[2])) / (2 * dy)))
    assert ch == pytest.approx(-1.9685, abs=1e-4)                                  # R
    # the dyads a one-sided model leaves out change with chance 1/2, as in R's log-likelihoods
    lf, lp = ev(s, f"tergm(Form(edges), {W})").loglik, ev(s, f"tergm(Persist(edges), {W})").loglik
    assert (lf, lp) == pytest.approx((-212.0773, -417.6299), abs=1e-3)
    both = ev(s, f"tergm(Form(edges) + Persist(edges), {W})").loglik
    assert lf + lp == pytest.approx(both + 2 * dy * math.log(0.5))


def test_cross_on_two_waves_is_ergm_on_the_second(s):
    t = coef(s, "tergm(Cross(edges + mutual), ['w1', 'w2'], estimate='MPLE')")
    assert s.run("loadState('w2')")
    e = coef(s, "ergm(edges + mutual, estimate='MPLE')")
    assert s.run("loadState('w3')")
    assert t["Cross~edges"] == pytest.approx(e["edges"]) and t["Cross~mutual"] == pytest.approx(e["mutual"])


@pytest.mark.parametrize("model, want", [
    ("Cross(edges + mutual) + Change(edges)", [-1.38673, 1.53156, -1.40088]),
    ("Form(edges + mutual) + Persist(edges + mutual)", [-3.05698, 1.94097, 0.50310, 0.56474]),
    ("Cross(edges + mutual + ttriple) + Change(edges + mutual)", [-1.90097, 1.51955, 0.25123, -1.23570, -0.43922]),
    ("Form(edges + mutual + ttriple) + Diss(edges + mutual) + Cross(ctriple)",
     [-3.78735, 1.92918, 0.26733, -0.61009, -0.67510, -0.24893]),
])
def test_mple_matches_r(s, model, want):
    """R's CMPLE: the operators' change statistics, joint and separable."""
    assert list(coef(s, f"tergm({model}, {W}, estimate='MPLE')").values()) == pytest.approx(want, abs=2e-5)


def test_joint_mle_near_r(s):
    # R (MCMC sample 10000): -1.431, 1.737, -1.444; SEs 0.175, 0.364, 0.129
    c = coef(s, f"tergm(Cross(edges + mutual) + Change(edges), {W})")
    assert list(c.values()) == pytest.approx([-1.431, 1.737, -1.444], abs=0.15)


def test_joint_path_matches_the_separable_one_undirected():
    """The joint sampler's operator terms (y0 given) give the separable fit's MPLE."""
    rng = np.random.default_rng(2)
    n = 14
    y0 = np.triu((rng.random((n, n)) < 0.25).astype(float), 1)
    y1 = np.where(y0 == 1, rng.random((n, n)) < 0.7, np.triu(rng.random((n, n)) < 0.1, 1)).astype(float)
    y0, y1 = y0 + y0.T, np.triu(y1, 1) + np.triu(y1, 1).T
    base = [E.Edges(["edges"]), E.Triangle(["triangle"])]
    joint = E.Problem(y1, np.ones_like(y1, bool), [E.op_term(k, b, y0) for k in ("Form", "Persist") for b in base], False)
    sep = E.mple([E.Problem(np.maximum(y0, y1), y0 == 0, [E.op_term("Form", b) for b in base], False)])[0]
    sep2 = E.mple([E.Problem(np.minimum(y0, y1), y0 == 1, [E.op_term("Persist", b) for b in base], False)])[0]
    assert E.mple([joint])[0] == pytest.approx(np.concatenate([sep, sep2]), abs=1e-6)
    # statistics: Change counts the xor network; adding a tie y0 has takes one away
    ch = E.Problem(y1, np.ones_like(y1, bool), [E.op_term("Change", b, y0) for b in base], False)
    flip = np.abs(y1 - y0)
    want = E.Problem(flip, np.ones_like(flip, bool), base, False).stats() - E.Problem(y0, np.ones_like(y0, bool), base, False).stats()
    assert ch.stats() == pytest.approx(want)


def test_offsets(s):
    free = ev(s, f"tergm(Form(edges + mutual) + Persist(edges), {W})")
    off = ev(s, f"tergm(Form(edges + mutual) + Persist(offset(edges)), {W}, offsetCoef=[0.7066])")
    assert off.coef["Form~mutual"] == free.coef["Form~mutual"] and off.se["offset(Persist~edges)"] is None
    assert off.coef["offset(Persist~edges)"] == 0.7066
    j = ev(s, f"tergm(Cross(edges + mutual) + Change(offset(edges)), {W}, offsetCoef=-1.44, estimate='MPLE')")
    assert j.coef["offset(Change~edges)"] == -1.44 and abs(j.coef["Cross~mutual"]) < 5
    assert not s.run(f"tergm(Form(edges) + Persist(offset(edges)), {W})")
    assert "offsetCoef" in s.rec.of("error")[-1]["text"]


@pytest.mark.parametrize("code, says", [
    (f"tergm(edges + Form(edges), {W})", "joins operators"),
    ("ergm(Form(edges))", "tergm operator"),
    ("simulateTERGM(edges + mutual)", "takes a tergm(...) fit"),
])
def test_errors(s, code, says):
    assert not s.run(code)
    assert says in s.rec.of("error")[-1]["text"]


def test_simulate_tergm(s):
    assert s.run("loadState('w3')")
    before = ev(s, "len(g.edges)")
    t = rows(ev(s, "simulateTERGM(Form(edges) + Persist(edges), coef=[-2.498, 0.7066], steps=300, "
                   "monitor=edges + mutual, save='sim', seed=1)"))
    assert len(t) == 300 and list(t[0]) == ["step", "Form~edges", "Persist~edges", "edges", "mutual"]
    # dyad-independent: each dyad is a two-state chain; edges settle at 306 pf / (pf + 1 - pp)
    pf, pp = 1 / (1 + math.exp(2.498)), 1 / (1 + math.exp(-0.7066))
    assert np.mean([r["edges"] for r in t[50:]]) == pytest.approx(306 * pf / (pf + 1 - pp), rel=0.06)
    assert ev(s, "len(g.edges)") == before                      # the graph stays; the steps are states
    assert s.run("loadState('sim300')") and ev(s, "len(g.edges)") == t[-1]["edges"]
    assert s.run("loadState('w3')")
    # Diss with the sign flipped draws the same networks
    d = rows(ev(s, "simulateTERGM(Form(edges) + Diss(edges), coef=[-2.498, -0.7066], steps=20, monitor=edges, "
                   "save=false, seed=1)"))
    assert [r["edges"] for r in d] == [r["edges"] for r in t[:20]]
    assert [r["Diss~edges"] for r in d] == [-r["Persist~edges"] for r in t[:20]]


def test_simulate_from_a_fit_and_dynamic_gof(s):
    assert s.run(f"f = tergm(Cross(edges + mutual) + Change(edges), {W}, estimate='MPLE')\nloadState('w3')")
    t = rows(ev(s, "simulateTERGM(f, steps=3, save=false)"))
    assert [list(r) for r in t[:1]] == [["step", "Cross~edges", "Cross~mutual", "Change~edges"]]
    assert s.run(f"f = tergm(Form(edges + mutual) + Persist(edges), {W}, estimate='MPLE')")
    g = rows(ev(s, "ergmGOF(f, samples=20)"))
    obs = {r["statistic"]: r["observed"] for r in g}
    # tergm's summary() of each transition in R
    assert obs == {"w2 Form~edges": 77, "w2 Form~mutual": 24, "w2 Persist~edges": 35,
                   "w3 Form~edges": 73, "w3 Form~mutual": 22, "w3 Persist~edges": 40}


def test_simulate_ergm_count(s):
    assert s.run("loadState('w1')")
    before = ev(s, "sorted((e.node1.name, e.node2.name) for e in g.edges)")
    t = rows(ev(s, "simulateERGM(edges + mutual, coef=[-2.5, 2], count=4, save='d')"))
    assert [r["draw"] for r in t] == [1, 2, 3, 4] and set(t[0]) == {"draw", "edges", "mutual"}
    assert ev(s, "sorted((e.node1.name, e.node2.name) for e in g.edges)") == before
    assert s.run("loadState('d3')") and ev(s, "len(g.edges)") == t[2]["edges"]
    assert s.run("loadState('w3')")
    assert not s.run(f"simulateERGM(tergm(Form(edges) + Persist(edges), {W}), count=3)")
    assert "simulateTERGM" in s.rec.of("error")[-1]["text"]
