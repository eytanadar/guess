"""btergm: TERGMs by pooled MPLE with bootstrapped time steps (Leifeld, Cranmer & Desmarais 2018).
R numbers: btergm 1.11.1 on the three waves of Sampson's liking ties (cookbooks/data/sampson.gdf)."""
from pathlib import Path

import numpy as np
import pytest

from tests.test_small_batch import _s, ev

SAMPSON = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "sampson.gdf"
W = "states=['w1', 'w2', 'w3']"


@pytest.fixture(scope="module")
def s():
    s = _s()
    assert s.run(f"makeFromGDF({str(SAMPSON)!r})\nsaveState('all')\n"
                 "for k in [1, 2, 3]:\n    loadState('all')\n    remove(eval('like%d' % k) == false)\n"
                 "    saveState('w%d' % k)"), s.rec.of("error")
    return s


@pytest.mark.parametrize("model, want", [
    ("edges + mutual + memory(type='stability') + delrecip", [-1.51810, 1.12708, 1.33967, 0.80420]),
    ("edges + mutual + ttriple + timecov", [-2.44354, 2.15747, 0.21328, -0.01518]),
    ("edges + mutual + memory(type='autoregression') + delrecip(mutuality=true) + nodematch(group)",
     [-3.18885, 0.44127, 2.41816, 0.29052, 1.91226]),
    ("edges + memory(type='loss') + timecov(transform='t^2')", [-2.40368, -3.20614, -0.01462]),
    ("edges + gwesp(0.5) + memory(type='innovation') + timecov(minimum=3, transform='1')",
     [0.16343, 0.37296, -3.06133, -0.06749]),
])
def test_pooled_mple_matches_r(s, model, want):
    fit = ev(s, f"btergm({model}, {W}, R=50)")
    assert list(fit.coef.values()) == pytest.approx(want, abs=2e-5)


def test_bootstrap_intervals(s):
    fit = ev(s, f"btergm(edges + mutual + memory(type='stability') + delrecip, {W})")
    assert fit.draws.shape == (500, 4) and fit.steps == ["w2", "w3"]
    # two steps to resample: the intervals run between the one-wave fits, as R's (2.5% and 97.5%)
    lo = [r["2.5%"] for r in fit.table]
    hi = [r["97.5%"] for r in fit.table]
    assert lo == pytest.approx([-1.6005, 0.8963, 1.1395, 0.1402], abs=1e-3)
    assert hi == pytest.approx([-1.4466, 1.6010, 1.5880, 1.2604], abs=1e-3)
    assert "97.5%" in repr(fit) and fit.model is not None
    # a resample of one wave can't tell timecov from edges: R leaves it NA and out of the interval
    t = ev(s, f"btergm(edges + timecov, {W}, R=200)")
    assert np.isnan(t.draws[:, 1]).any() and not np.isnan(t.draws[:, 0]).any() and "collinear" in repr(t)


def test_gof_per_wave(s):
    fit = ev(s, f"btergm(edges + mutual + memory, {W})")
    rows = ev(s, "ergmGOF(__r, samples=5)").value
    names = [r["statistic"] for r in rows]
    assert "w2.model memory.stability" in names and any(n.startswith("w3.indegree") for n in names)
    assert fit.engine is None


@pytest.mark.parametrize("code, says", [
    (f"btergm(edges + memory(type='autoregression') + memory(type='innovation'), {W})", "collinear"),
    ("btergm(edges + memory(lag=3), states=['w1', 'w2', 'w3'])", "needs more than 3 states"),
    (f"btergm(edges + memory(type='x'), {W})", "type is one of"),
    (f"btergm(offset(edges) + mutual, {W})", "no offset"),
    ("btergm(edges, states=['w1'])", "at least two"),
])
def test_errors(s, code, says):
    assert not s.run(code)
    assert says in s.rec.of("error")[-1]["text"]


def test_waves_loaded_one_by_one():
    """Waves loaded as separate graphs (statnet's samplk1-3) hold different node objects: matched by name,
    the lagged terms give the same fit as waves saved from one graph."""
    s = _s()
    assert s.run(f"makeFromGDF({str(SAMPSON)!r})\nsaveState('all')\npairs = {{}}\n"
                 "for k in [1, 2, 3]:\n    loadState('all')\n"
                 "    pairs[k] = [(e.node1.name, e.node2.name) for e in g.edges if getattr(e, 'like%d' % k)]\n"
                 "for k in [1, 2, 3]:\n    makeFromEdgeList(pairs[k], directed=true)\n    saveState('v%d' % k)"), s.rec.of("error")
    fit = ev(s, "btergm(edges + mutual + memory(type='stability') + delrecip, states=['v1', 'v2', 'v3'], R=50)")
    assert np.allclose(list(fit.coef.values()), [-1.51810, 1.12708, 1.33967, 0.80420], atol=1e-4)
