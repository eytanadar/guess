"""ERGM generating processes (STATNET_WORKSHOPS gap 9): simulateEGP and egpHazard (Butts 2023),
and tergm(..., estimate="EGMME") (Krivitsky & Handcock 2014). R numbers: ergmgp 1.0, ergm 4.12
and tergm 4.2.2 on the Florentine marriages without Pucci (cookbooks/data/florentine.gdf)."""
import math
from pathlib import Path

import numpy as np
import pytest

from guess import Session
from tests.test_gython import Recorder

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


def _s(edges=True):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    run(s, f"makeFromGDF({str(DATA / 'florentine.gdf')!r})" + ("" if edges else "\nremove(g.edges);"))
    return s


def run(s, code):
    assert s.run(code), s.rec.of("error")


def val(s, expr):
    run(s, f"__v = {expr}")
    return s.ns["__v"]


def spells(s, end):
    """Durations of the spells that start and end inside (0, end): not censored."""
    return np.array([b - a for e in s.graph._edges_list() for a, b in s.graph.ranges.get(e, []) if a > 0 and b < end])


# EGPHazard(net ~ edges + esp(0), coef=c(-1.5, 0.3), process=...): total rate, largest and smallest log rate
R_HAZARDS = [
    ("process='LERGM'", 32.2351, -0.065044, -2.486836),
    ("process='CRSAOM'", 4.23054e-10, -23.7, -28.8),
    ("process='CI'", 40.1112, 0.0, -2.4),
    ("process='DS'", 2.91994e+11, 21.74604, 21.74604),
    ("process='CTERGM'", 123.529, 2.7, -2.4),
    ("duration=2", 20.0556, -0.693147, -3.093147),   # CDCSTERGM: formation coef c(-1.5 - log 2, 0.3), dissolution -log 2
]


@pytest.mark.parametrize("opt,total,top,low", R_HAZARDS)
def test_hazards_match_ergmgp(opt, total, top, low):
    h = [r["logHazard"] for r in val(_s(), f"egpHazard(edges + esp(0), coef=[-1.5, 0.3], {opt})").value]
    assert len(h) == 105 and h == sorted(h, reverse=True)
    assert sum(math.exp(x) for x in h) == pytest.approx(total, rel=1e-5)
    assert (h[0], h[-1]) == pytest.approx((top, low), abs=1e-6)


def test_cstergm_hazards_and_toggles():
    s = _s()
    rows = val(s, "egpHazard(Form(edges + esp(0)) + Persist(edges + kstar(2)), coef=[-1.5, 0.3, 1, -0.2])").value
    # R: list(formation = ~edges + esp(0), dissolution = ~edges + kstar(2)), process = "CSTERGM"
    assert sum(math.exp(r["logHazard"]) for r in rows) == pytest.approx(39.8245, rel=1e-5)
    pair = {frozenset((r["from"].name, r["to"].name)): r for r in rows}
    assert pair[frozenset(("Albizzi", "Medici"))]["logHazard"] == pytest.approx(0.4)
    assert pair[frozenset(("Ginori", "Strozzi"))]["logHazard"] == pytest.approx(-1.2)
    ends = val(s, "egpHazard(edges, coef=[-1], process='CTERGM', toggles='edges')").value
    assert len(ends) == 20 and not any(r["formation"] for r in ends)
    assert {r["logHazard"] for r in ends} == {1.0}


def test_exponential_durations():
    # CDCSTERGM: every tie ends at rate 1 / duration, so durations are exponential with that mean
    s = _s(edges=False)
    tab = val(s, "simulateEGP(edges, coef=[-2], duration=2, time=300, checkpoints=300, ranges=true, save=false, seed=1)")
    d = spells(s, 300)
    assert len(d) > 1000
    assert d.mean() == pytest.approx(2, rel=0.08)
    assert (d > 2).mean() == pytest.approx(math.exp(-1), abs=0.04)            # memoryless: P(D > mean) = 1/e
    assert np.mean([r["edges"] for r in tab.value[50:]]) == pytest.approx(105 / (1 + math.exp(2)), rel=0.1)
    # CTERGM, edges coefficient t: ties form at rate e^t and end at e^-t (mean e^t); equilibrium logit 2t
    s = _s(edges=False)
    tab = val(s, "simulateEGP(edges, coef=[0.5], process='CTERGM', time=60, checkpoints=120, ranges=true, save=false, seed=2)")
    assert spells(s, 60).mean() == pytest.approx(math.exp(0.5), rel=0.08)
    assert np.mean([r["edges"] for r in tab.value[20:]]) == pytest.approx(105 / (1 + math.exp(-1)), rel=0.05)


def test_equilibrium_matches_the_ergm():
    s = _s()

    def mean(call, skip=0):
        rows = val(s, call).value[skip:]
        return np.mean([r["edges"] for r in rows]), np.mean([r["triangle"] for r in rows])
    # R: simulate(~edges + triangle, coef) means 22.57, 6.06 (LERGM, CI) and 5.12, 0.094 (CTERGM: 2 coef);
    # ergmgp's simEGPTraj over 2000 time units: LERGM 22.61, 5.99; CI 22.53, 6.01; CTERGM 5.22, 0.10
    ergm = mean("simulateERGM(edges + triangle, coef=[-1.5, 0.3], count=1000)")
    assert ergm == pytest.approx((22.57, 6.06), rel=0.05)
    lergm = mean("simulateEGP(edges + triangle, coef=[-1.5, 0.3], time=1000, checkpoints=500, save=false, seed=3)", 25)
    assert lergm == pytest.approx(ergm, rel=0.08)
    ct = mean("simulateEGP(edges + triangle, coef=[-1.5, 0.3], process='CTERGM', time=1000, checkpoints=500, "
              "save=false, seed=4)", 25)
    assert ct[0] == pytest.approx(5.12, rel=0.08)
    # a CDCSTERGM made from an ergm fit has that fit's ERGM as its equilibrium
    run(s, "fit = ergm(edges + nodecov(wealth))")
    cdc = val(s, "simulateEGP(fit, duration=3, time=2000, checkpoints=400, save=false, seed=5)").value[20:]
    ref = val(s, "simulateERGM(fit, count=800)").value
    assert np.mean([r["edges"] for r in cdc]) == pytest.approx(np.mean([r["edges"] for r in ref]), rel=0.06)


def test_history_as_spells_and_states():
    s = _s()
    tab = val(s, "simulateEGP(edges + esp(0), coef=[-1.5, 0.3], time=20, checkpoints=4, monitor=triangle, "
                 "ranges=true, seed=6)").value
    assert [r["time"] for r in tab] == [0, 5, 10, 15, 20] and tab[0]["edges"] == 20 and "triangle" in tab[0]
    g = s.graph
    for k, r in enumerate(tab[1:], 1):
        t = min(r["time"], 20 - 1e-9)                                  # spells are [onset, terminus): end at 20
        on = sum(any(a <= t < b for a, b in g.ranges.get(e, [])) for e in g._edges_list())
        assert on == r["edges"] == len(g.state_lookup(f"sim{k}").shown_edges())
    assert all(g.ranges[v] == [(0.0, 20.0)] for v in g._nodes_list())
    assert len(val(s, "spellDurations('spells', show=false)")) == sum(len(g.ranges.get(e, [])) for e in g._edges_list())
    assert len(val(s, "makeSnapshots(step=5, start=0, end=20)")) == 4
    many = val(s, "simulateEGP(edges, coef=[-2], events=50, checkpoints=5, runs=3, save=false, seed=7)").value
    assert [r["run"] for r in many] == [1] * 6 + [2] * 6 + [3] * 6
    assert [r["events"] for r in many[:6]] == [0, 10, 20, 30, 40, 50]
    logt = val(s, "simulateEGP(edges, coef=[-2], time=100, checkpoints=5, logSpaced=true, save=false)").value
    assert [r["time"] for r in logt] == pytest.approx([0, 1.51689, 5.334736, 14.943836, 39.128887, 100], abs=1e-5)


@pytest.mark.parametrize("call,msg", [
    ("simulateEGP(edges, coef=[-2])", "give time="),
    ("simulateEGP(edges, coef=[-2], time=5, process='CSTERGM')", "process is one of"),
    ("simulateEGP(Form(edges) + Cross(edges), coef=[-2, 1], time=5)", "no duration=, Cross or Change"),
    ("simulateEGP(edges, time=5)", "needs the coefficients"),
    ("tergm(Form(edges) + Persist(offset(edges)), estimate='EGMME', offsetCoef=[2])", "fits one network"),
    ("tergm(Form(edges) + Persist(edges), estimate='EGMME', targets=edges)", "at least as many targets"),
])
def test_errors(call, msg):
    s = _s()
    assert not s.run(call)
    assert msg in s.rec.of("error")[-1]["text"]


def test_egmme_recovers_known_coefficients():
    """Form(edges) + Persist(edges) has a known long run: a non-tie forms with chance pf =
    logistic(Form), a tie lasts with pp = logistic(Persist), so the density is pf / (pf + 1 - pp)."""
    s = _s()
    pp = 0.9
    pi = 20 / 105
    pf = pi * (1 - pp) / (1 - pi)
    fit = val(s, "tergm(Form(edges) + Persist(offset(edges)), estimate='EGMME', targets=edges, "
                 "offsetCoef=[2.1972245773], burnin=200, seed=1)")
    assert fit.coef["Form~edges"] == pytest.approx(math.log(pf / (1 - pf)), abs=0.15)   # -3.726
    assert len(fit.trace) == 40 and fit.samples.shape == (200, 1) and fit.engine is not None
    # both free: the targets edges and Persist(edges) (ties lasting a step: 20 * 0.9)
    run(s, "fit = tergm(Form(edges) + Persist(edges), estimate='EGMME', targets=edges + Persist(edges), "
           "target=[20, 18], burnin=200, seed=2)")
    fit = s.ns["fit"]
    assert fit.coef["Form~edges"] == pytest.approx(math.log(pf / (1 - pf)), abs=0.3)
    assert fit.coef["Persist~edges"] == pytest.approx(math.log(9), abs=0.3)
    tab = val(s, "simulateTERGM(fit, steps=5, save=false)").value
    assert len(tab) == 5
    assert not s.run("ergmGOF(fit)") and "no observed transitions" in s.rec.of("error")[-1]["text"]
