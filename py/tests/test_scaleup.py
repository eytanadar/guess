"""scaleUp: Killworth's scale-up estimates, checked by hand and on simulated surveys."""
import numpy as np
import pytest

from guess import scaleup
from tests.test_twomode import _s, val

N = 1_000_000
KNOWN = {"michael": 4800, "nurses": 9500, "postal": 2200, "twins": 21000}


def _session():
    s = _s()
    scaleup.install(s)
    return s


def _tiny(tmp_path, rows):
    p = tmp_path / "tiny.csv"
    p.write_text("id,a,b,h\n" + "".join(f"{r}\n" for r in rows))
    return str(p)


def test_basic_estimator_by_hand(tmp_path):
    s = _session()
    f = _tiny(tmp_path, ["r1,1,3,1", "r2,2,2,0", "r3,4,8,5"])
    rows = val(s, f"scaleUp({f!r}, known={{'a': 100, 'b': 300}}, hidden='h', N=10000, samples=50, seed=0)").value
    # d = 10000 * (a + b) / 400: 100, 100, 300
    assert [val(s, f"{r}.netsize") for r in ("r1", "r2", "r3")] == [100, 100, 300]
    h, a, b = rows
    assert (h["group"], h["kind"], h["size"]) == ("h", "hidden", None)
    assert h["estimate"] == 120                       # 10000 * 6 / 500
    assert a["estimate"] == round(10000 * 7 / (10000 * 13 / 300))   # a from b alone: 162
    assert b["estimate"] == round(10000 * 13 / (10000 * 7 / 100))   # 1857
    assert h["low"] <= h["estimate"] <= h["high"]
    mean = val(s, "scaleUp(known={'a': 100, 'b': 300}, hidden='h', N=10000, method='mean', samples=0)").value
    assert mean[0]["estimate"] == round(10000 * (1 / 100 + 0 + 5 / 300) / 3)   # 89
    vis = val(s, "scaleUp(known={'a': 100, 'b': 300}, hidden='h', N=10000, visibility=0.5, samples=0)").value
    assert vis[0]["estimate"] == 240


def test_missing_answers_and_errors(tmp_path):
    s = _session()
    f = _tiny(tmp_path, ["r1,1,3,1", "r2,,2,0", "r3,4,8,"])
    rows = val(s, f"scaleUp({f!r}, known={{'a': 100, 'b': 300}}, hidden='h', N=10000, samples=0)").value
    assert val(s, "r2.netsize") is None
    assert rows[0]["estimate"] == 100                 # only r1 counts: 10000 * 1 / 100
    assert not s.run("scaleUp(known={'a': 100}, hidden='h')")            # no N
    assert not s.run("scaleUp(known={'zz': 100}, hidden='h', N=10)")     # no such field
    assert not s.run("scaleUp(known={'a': 100}, hidden='h', N=10000, method='odd')")


def _simulate(tmp_path, n, hidden_size, seed, clustered=False):
    rng = np.random.default_rng(seed)
    d = np.exp(rng.normal(np.log(550), 0.6, n))
    cols = {g: rng.poisson(d * k / N) for g, k in KNOWN.items()}
    lam = d * hidden_size / N
    cols["hid"] = rng.poisson(lam * rng.gamma(1.0, 1.0, n) if clustered else lam)
    p = tmp_path / "sim.csv"
    p.write_text("id," + ",".join(cols) + "\n" + "".join(
        f"p{i}," + ",".join(str(cols[g][i]) for g in cols) + "\n" for i in range(n)))
    return str(p), d


def test_recovers_simulated_sizes(tmp_path):
    s = _session()
    f, d = _simulate(tmp_path, 1500, 6000, seed=3)
    rows = val(s, f"scaleUp({f!r}, known={KNOWN!r}, hidden='hid', N={N}, samples=300, seed=1)").value
    hid = rows[0]
    assert hid["estimate"] == pytest.approx(6000, rel=0.08)
    assert hid["low"] < 6000 < hid["high"]
    for r in rows[1:]:
        assert r["estimate"] == pytest.approx(KNOWN[r["group"]], rel=0.1)
        assert r["overdispersion"] == pytest.approx(1, abs=0.3)      # Poisson answers
    est = np.array([val(s, f"p{i}.netsize") for i in range(1500)])
    assert np.corrcoef(est, d)[0, 1] > 0.85
    assert est.mean() == pytest.approx(d.mean(), rel=0.05)
    again = val(s, f"scaleUp(known={KNOWN!r}, hidden='hid', N={N}, samples=300, seed=1)").value
    assert again == rows                              # same seed, same intervals


def test_overdispersion_flags_clustered_group(tmp_path):
    s = _session()
    f, _ = _simulate(tmp_path, 800, 6000, seed=5, clustered=True)
    rows = val(s, f"scaleUp({f!r}, known={KNOWN!r}, hidden='hid', N={N}, samples=0)").value
    assert rows[0]["overdispersion"] > 2
    assert max(r["overdispersion"] for r in rows[1:]) < 1.5
