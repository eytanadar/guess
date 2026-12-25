"""Egocentric ERGMs (STATNET_PLAN step 6, STATNET_WORKSHOPS gap G4): egoSample, egoData,
egoDegrees, egoMixing, ergmEgo (Krivitsky & Morris 2017) and its GOF and simulation. R numbers:
ergm.ego 1.1.4, egor, ergm 4.12 on cookbooks/data/highschool-SIMULATED.gdf (as.egor of the whole
network; the 80-ego sample is egoSample(80, seed=1)'s egos, picked in R with subset())."""
import csv
import math
from pathlib import Path

import numpy as np
import pytest

from guess import Session
from guess.ergmego import ego_stats
from tests.test_gython import Recorder

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"
INDEP = "edges + nodefactor(sex) + nodematch(race) + absdiff(grade)"


@pytest.fixture(scope="module")
def s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    run(s, f"makeFromGDF({str(DATA / 'highschool-SIMULATED.gdf')!r})\ne = egoSample()\ne80 = egoSample(80, seed=1)")
    return s


def run(s, code):
    assert s.run(code), s.rec.of("error")


def val(s, expr):
    run(s, f"__v = {expr}")
    return s.ns["__v"]


def test_census_shares_add_up_to_the_whole_networks_statistics(s):
    f = ("edges + nodecov(grade) + nodefactor(race) + nodematch(sex) + nodemix(sex) + absdiff(grade) + "
         "absdiffcat(grade) + degree([0, 1, 2]) + degrange(1, 3) + concurrent + isolates + kstar(2) + "
         "gwdegree(0.5) + triangle + esp([0, 1, 2]) + gwesp(0.5) + transitiveties + degree(1, by=sex) + "
         "nodematch(race, diff=true)")
    whole = val(s, f"ergmStats({f!r})")
    names, H = ego_stats(s.ns["e"], f)
    assert names == list(whole)
    assert np.allclose(H.sum(0), [whole[nm] for nm in names])


def test_descriptives_match_egor(s):
    e = s.ns["e"]
    assert (len(e), sum(len(a) for a in e.alters), sum(len(t) for t in e.ties)) == (200, 632, 309)  # R: 618 directed
    mix = val(s, "egoMixing(e, 'race', show=false)")
    assert mix["White"] == {"White": 276, "Asian": 37, "Black": 33, "Hispanic": 39, "Other": 3}
    assert mix["Other"] == {"White": 3, "Black": 1}
    assert val(s, "egoMixing(e, 'race', rowprob=true, show=false)")["Black"]["White"] == 0.5238
    rows = val(s, "egoDegrees(e, by='sex')").value
    # degreedist(e, by="sex", prob=FALSE)
    assert [r["F"] for r in rows] == [13, 16, 14, 12, 11, 9, 5, 0, 1, 1, 1, 0, 1, 0, 0, 0]
    assert [r["M"] for r in rows][:10] == [17, 16, 19, 12, 18, 10, 8, 5, 7, 2]
    assert val(s, "egoDegrees(e, prob=true)").value[2]["count"] == 0.165
    assert val(s, "egoDegrees(e, scaleto=1000)").value[0]["count"] == 150


def test_census_fit_is_the_whole_network_fit(s):
    ego = val(s, f"ergmEgo(e, {INDEP})")
    whole = val(s, f"ergm({INDEP})")
    assert ego.coef["offset(netsize.adj)"] == pytest.approx(-math.log(200))
    assert ego.coef["edges"] - math.log(200) == pytest.approx(whole.coef["edges"], abs=1e-6)
    for nm in ("nodefactor.sex.M", "nodematch.race", "absdiff.grade"):
        assert ego.coef[nm] == pytest.approx(whole.coef[nm], abs=1e-6)


def test_matches_ergm_ego(s):
    # ergm.ego(e ~ edges): 1.1663 (0.0579) by MCMC; exact: logit(316/19900) + log(200), the variance
    # of mean degree / 2 scaled to N' (R's v: 341.4271) over sum p(1-p)
    f = val(s, "ergmEgo(e, edges)")
    assert f.coef["edges"] == pytest.approx(math.log(316 / 19584) + math.log(200), abs=1e-6)
    assert f.coef["edges"] == pytest.approx(1.1663, abs=0.01)
    assert f.statCov[1, 1] == pytest.approx(341.4271, abs=1e-3)
    assert f.se["edges"] == pytest.approx(math.sqrt(341.4271) / (316 * (1 - 316 / 19900)), abs=1e-4)
    # popsize=1000: -5.7548; ppopsize=1000: netsize.adj -log(1000), edges 1.1537
    assert val(s, "ergmEgo(e, edges, popsize=1000)").coef["edges"] == pytest.approx(-5.7548, abs=0.01)
    f = val(s, "ergmEgo(e, edges, ppopsize=1000)")
    assert f.coef["offset(netsize.adj)"] == pytest.approx(-6.9078, abs=1e-4)
    assert f.coef["edges"] == pytest.approx(1.1537, abs=0.01)


R80_COEF = {"edges": (1.7640, 0.3507), "nodefactor.sex.M": (0.4790, 0.2457), "nodematch.race": (1.0066, 0.1865),
            "absdiff.grade": (-1.7638, 0.2111)}
R80_V = [[140.09810, 166.37025, 88.96835, 16.27848], [166.37025, 363.66772, 113.23418, 48.58228],
         [88.96835, 113.23418, 78.97468, 16.25316], [16.27848, 48.58228, 16.25316, 58.02532]]
R80_DTDE = [[100.97034, 107.91700, 59.50826, 42.83977], [107.91700, 168.68806, 61.49155, 44.78598],
            [59.50826, 61.49155, 61.45726, 28.94702], [42.83977, 44.78598, 28.94702, 58.22110]]


def test_sampled_egos_match_ergm_ego(s):
    f = val(s, f"ergmEgo(e80, {INDEP})")
    assert f.ppopsize == 80 and f.coef["offset(netsize.adj)"] == pytest.approx(-4.3820, abs=1e-4)
    for nm, (b, se) in R80_COEF.items():                  # R fits by MCMC; this fit is exact
        assert f.coef[nm] == pytest.approx(b, abs=0.03) and f.se[nm] == pytest.approx(se, rel=0.05)
    assert np.allclose(f.statCov[1:, 1:], R80_V, atol=1e-3)
    # R's standard errors from its (simulated) Jacobian and the same statistics' covariance (R adds
    # a little MCMC error)
    J = np.linalg.inv(R80_DTDE)
    assert np.allclose(np.sqrt(np.diag(J @ f.statCov[1:, 1:] @ J)), [se for _b, se in R80_COEF.values()], atol=1e-3)


def test_degree_model_by_mcmc_matches_ergm_ego(s):
    # ergm.ego(e80 ~ edges + degree(0) + nodematch("race")): 1.1694 (0.1609), 1.9367 (0.4590), 0.6767 (0.1363)
    run(s, "fd = ergmEgo(e80, edges + degree(0) + nodematch(race))")
    f = s.ns["fd"]
    for nm, b, se in (("edges", 1.1694, 0.1609), ("degree0", 1.9367, 0.4590), ("nodematch.race", 0.6767, 0.1363)):
        assert f.coef[nm] == pytest.approx(b, abs=se / 2) and f.se[nm] == pytest.approx(se, rel=0.2)
    assert f.m["degree0"] == pytest.approx(13) and "MCMC" in f.method
    run(s, "ergmDiagnostics(fd, chart=false)")
    rows = val(s, "ergmGOF(fd, samples=30)").value
    by = {r["statistic"]: r for r in rows}
    assert by["model edges"]["observed"] == pytest.approx(128.5) and by["degree 0"]["observed"] == 13
    assert by["model edges"]["p"] > 0.05 and by["model degree0"]["p"] > 0.05
    sims = val(s, "simulateERGM(fd, count=4, popsize=160)").value
    assert len(sims) == 4 and set(sims[0]) == {"draw", "edges", "degree0", "nodematch.race"}
    assert 150 < np.mean([r["edges"] for r in sims]) < 380       # mean degree kept: about 257 ties


def test_coefficients_settle_as_the_pseudo_population_grows(s):
    # as N' grows (Krivitsky & Morris 2017); at N' = 80 the few egos of a rare race leave few same-race
    # pairs, so nodematch moves (R too: ppopsize=800 gives 1.7412, 0.3689, 0.7605, -1.5680)
    a, b = val(s, f"ergmEgo(e80, {INDEP}, ppopsize=400)"), val(s, f"ergmEgo(e80, {INDEP}, ppopsize=800)")
    assert b.ppopsize == 800 and b.coef["offset(netsize.adj)"] == pytest.approx(-math.log(800))
    for nm, r in zip(R80_COEF, (1.7412, 0.3689, 0.7605, -1.5680)):
        assert b.coef[nm] == pytest.approx(r, abs=0.03)
        assert abs(a.coef[nm] - b.coef[nm]) < 0.15 * a.se[nm]
        assert a.se[nm] == pytest.approx(b.se[nm], rel=0.03)


def test_ego_sample_recovers_the_whole_network_fit(s):
    whole = val(s, f"ergm({INDEP})")
    for seed in (1, 2, 3):
        f = val(s, f"ergmEgo(egoSample(100, seed={seed}), {INDEP}, popsize=200)")
        for nm in R80_COEF:
            assert abs(f.coef[nm] - whole.coef[nm]) < 3 * f.se[nm], (seed, nm)


def test_ego_data_from_tables(s, tmp_path):
    e = s.ns["e80"]
    with open(tmp_path / "egos.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["egoID", "grade", "sex", "race"])
        w.writerows([[i, d["grade"], d["sex"], d["race"]] for i, d in zip(e.ids, e.egos)])
    with open(tmp_path / "alters.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["egoID", "alterID", "grade", "sex", "race"])
        w.writerows([[i, k, d["grade"], d["sex"], d["race"]] for i, al in zip(e.ids, e.alters) for k, d in enumerate(al)])
    with open(tmp_path / "aaties.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["egoID", "Source", "Target"])
        w.writerows([[i, a, b] for i, tt in zip(e.ids, e.ties) for a, b in tt])
    d = str(tmp_path)
    run(s, f"t = egoData({d + '/egos.csv'!r}, {d + '/alters.csv'!r}, {d + '/aaties.csv'!r})")
    f = "edges + nodematch(race) + absdiff(grade) + degree(1) + gwesp(0.5) + triangle"
    assert np.allclose(ego_stats(s.ns["t"], f)[1], ego_stats(e, f)[1])
    assert "80 egos, 257 alters" in repr(s.ns["t"])
    assert not s.run(f"egoData({d + '/egos.csv'!r}, {d + '/alters.csv'!r}, egoID='id')")
    assert "no column 'id'" in s.rec.of("error")[-1]["text"]


def test_refusals(s):
    for code, msg in (("ergmEgo(e, edges + cycle(4))", "can't be counted from ego data"),
                      ("ergmEgo(egoData([{'egoID': 1}, {'egoID': 2}], []), edges + esp(1))", "aaties="),
                      ("simulateERGM(ergmEgo(e, edges), save=true)", "save="),
                      ("egoSample(500)", "n: from 1 to 200")):
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["text"], s.rec.of("error")[-1]["text"]


def test_census_standard_errors_match_the_whole_network_fit(s):
    # on a census ergm.ego's s.e. are about the ERGM's own (magnolia: Sex.M 0.029 vs 0.033); GUESS's ran
    # 2.5 times larger when the ERGM covariance came from the fit's last short sample
    fe = val(s, "ergmEgo(e, edges + degree(0) + nodematch(race))")
    f = val(s, "ergm('edges + degree(0) + nodematch(race)')")
    for nm in ("degree0", "nodematch.race"):
        assert fe.se[nm] == pytest.approx(f.se[nm], rel=0.3)
