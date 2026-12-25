"""The statnet workshop datasets in cookbooks/data load, and match the numbers
from R's copies (ergm 4.x, sna, network, ergm.rank, relevent 1.2.1 and the
relevent workshop's .RData)."""
from collections import Counter
from pathlib import Path

import pytest

from tests.test_twomode import _s, val

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


def load(name):
    return _s(f"makeFromGDF({str(DATA / name)!r})")


def coefs(out):
    return {k: v["coef"] for k, v in out["coefficients"].items()}


def ergm_coefs(s, formula):
    fit = val(s, f"ergm({formula!r})")
    return dict(zip(fit.statnames, map(float, fit.theta)))


def test_florentine_business():
    s = load("florentine-business.gdf")
    g = s.graph
    assert (len(g.nodes), len(g.edges)) == (16, 15)
    assert sum(1 for n in g.nodes if not n.degree) == 5          # Pucci among them
    assert (g.getNodeByName("Pucci").wealth, g.getNodeByName("Medici").wealth) == (3, 103)
    got = ergm_coefs(s, "edges + nodecov(wealth)")              # R: -2.4760, 0.0059
    assert got["edges"] == pytest.approx(-2.4760, abs=1e-4)
    assert got["nodecov.wealth"] == pytest.approx(0.0059, abs=1e-4)


def test_coleman():
    g = load("coleman.gdf").graph
    assert (len(g.nodes), len(g.edges)) == (73, 366)
    assert sum(e.fall for e in g.edges) == 243 and sum(e.spring for e in g.edges) == 263
    assert sum(e.fall and e.spring for e in g.edges) == 140


def test_newcomb():
    g = load("newcomb.gdf").graph
    assert (len(g.nodes), len(g.edges)) == (17, 272)
    weeks = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15]
    for w in weeks:                     # each man ranks the other 16, no ties
        for n in g.nodes:
            assert sorted(getattr(e, f"rank{w}") for e in g.edges if e.node1 == n) == list(range(1, 17))
    e = {(x.node1.name, x.node2.name): x for x in g.edges}
    assert (e["m1", "m2"].rank0, e["m17", "m4"].rank15) == (7, 2)


def test_emon():
    s = load("emon.gdf")
    g = s.graph
    assert (len(g.nodes), len(g.edges)) == (140, 840)
    assert Counter(n.network for n in g.nodes) == {"Cheyenne": 14, "HurrFrederic": 21, "LakePomona": 20, "MtSi": 13,
                                                   "MtStHelens": 27, "Texas": 25, "Wichita": 20}
    assert Counter(e.node1.network for e in g.edges)["Texas"] == 186
    assert g.getNodeByName("MtSi_2").command_rank is None       # missing in the source stays missing
    assert s.run('remove(network != "Texas")')
    got = ergm_coefs(s, "edges + nodematch(location) + nodefactor(sponsorship)")
    want = {"edges": -0.8467, "nodematch.location": 0.4740, "nodefactor.sponsorship.County": -0.2460,
            "nodefactor.sponsorship.Federal": -0.4495, "nodefactor.sponsorship.Private": -0.3380,
            "nodefactor.sponsorship.State": 0.3561}
    assert got == pytest.approx(want, abs=1e-4)


def test_wtc_police_calls():
    s = load("wtc-police-calls.gdf")
    g = s.graph
    assert (len(g.nodes), len(g.edges)) == (37, 481)
    assert sum(n.icr for n in g.nodes) == 3
    # GUESS's risk set is the 35 people who make or receive a call (p7 and p13 never do); R's
    # rem.dyad on those 35 gives 2.5810 (on all 37, as in the workshop: 2.1045)
    out = val(s, 'relationalEvents(order, stats=["CovInt(icr)"])')
    assert coefs(out)["CovInt(icr)"] == pytest.approx(2.5810, abs=1e-3)
    out = val(s, 'relationalEvents(order, stats=["CovInt(icr)"], nodes="all")')      # all 37, as the workshop
    assert coefs(out)["CovInt(icr)"] == pytest.approx(2.1045, abs=1e-3)
    assert out["bic"] == pytest.approx(6200.17, abs=0.01)


def test_mcfarland_classroom():
    s = load("mcfarland-classroom.gdf")
    g = s.graph
    assert (len(g.nodes), len(g.edges)) == (20, 691)
    assert sum(n.teacher for n in g.nodes) == 2 and sum(n.female for n in g.nodes) == 8
    # the workshop's classfit6; R relevent: the same to 4 decimals
    out = val(s, 'relationalEvents(minute, stats=["intercept", "CovSnd(teacher)", "CovRec(teacher)", "RRecSnd", '
                 '"RSndSnd", "PSAB-BA", "PSAB-AY", "PSAB-BY"], ordinal=False, end=50.92)')
    want = {"intercept": -4.9839, "CovSnd(teacher)": 1.2573, "CovRec(teacher)": -0.7451, "RRecSnd": 2.4307,
            "RSndSnd": -0.9846, "PSAB-BA": 4.6237, "PSAB-AY": 2.8705, "PSAB-BY": 1.6778}
    assert coefs(out) == pytest.approx(want, abs=1e-3)


def test_highschool_simulated():
    g = load("highschool-SIMULATED.gdf").graph
    assert len(g.nodes) == 200 and 250 < len(g.edges) < 400
    assert {n.grade for n in g.nodes} == set(range(7, 13))
    same = sum(e.node1.grade == e.node2.grade for e in g.edges) / len(g.edges)
    assert same > 0.7                                            # planted grade homophily
