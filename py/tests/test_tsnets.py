"""Time-series networks: recover a planted VAR, lags never cross a night."""
import csv
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from guess import tsnets
from tests.test_twomode import _s, val

spec = importlib.util.spec_from_file_location(
    "make_esm", Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "make_esm.py")
esm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(esm)
ITEMS = esm.ITEMS
TEMPORAL = {(ITEMS[a], ITEMS[b]): esm.BETA[a, b] for a, b in zip(*np.nonzero(esm.BETA)) if a != b}
CONTEMP = {frozenset((ITEMS[a], ITEMS[b])): v for (a, b), v in esm.CONTEMP.items()}
BETWEEN = {frozenset((ITEMS[a], ITEMS[b])): v for (a, b), v in esm.BETWEEN.items()}


def write(path, header, rows):
    with open(path, "w", newline="") as fh:
        csv.writer(fh).writerows([header] + rows)
    return str(path)


def run(path, **kw):
    s = _s()
    tsnets.install(s)
    args = ", ".join(f"{k}={v!r}" for k, v in kw.items())
    assert s.run(f"makeFromTimeSeries({str(path)!r}, day='day', beep='beep', {args})")
    return s


def edges(s, graph, field):
    s.run(f"use({graph!r})")
    return {(e.node1.name, e.node2.name): getattr(e, field) for e in s.graph._edges_list()}


def test_lag_pairs_never_cross_days_people_or_gaps():
    ids = ["a"] * 6 + ["b"] * 3
    days = [1, 1, 1, 2, 2, 2, 1, 1, 1]
    beeps = [1, 2, 4, 1, 2, 3, 1, 2, 3]
    ok = np.array([True, True, True, True, False, True, True, True, True])
    prev, cur = tsnets.lag_pairs(ids, days, beeps, ok)
    # 0->1 yes; 1->2 skips beep 3; 2->3 is overnight; 3->4 and 4->5 touch a blank;
    # 5->6 is another person; 6->7, 7->8 yes
    assert list(zip(prev, cur)) == [(0, 1), (6, 7), (7, 8)]
    # without beep numbers, adjacent rows of the same day follow on
    prev, cur = tsnets.lag_pairs(ids, days, None, np.ones(9, bool))
    assert list(zip(prev, cur)) == [(0, 1), (1, 2), (3, 4), (4, 5), (6, 7), (7, 8)]


def test_overnight_step_is_not_a_lag(tmp_path):
    # the morning's y is twice last night's x; within days x and y are unrelated noise
    rng = np.random.default_rng(1)
    rows, last = [], 0.0
    for d in range(1, 61):
        x, y = rng.normal(size=3), rng.normal(size=3)
        y[0], last = 2 * last, x[-1]
        rows += [[d, b + 1, x[b], y[b]] for b in range(3)]
    path = write(tmp_path / "n.csv", ["day", "beep", "x", "y"], rows)
    assert ("x", "y") not in edges(run(path), "temporal", "beta")
    s = _s()
    tsnets.install(s)
    assert s.run(f"makeFromTimeSeries({path!r}, columns=['x', 'y'])")    # nights ignored
    assert edges(s, "temporal", "beta")[("x", "y")] > 0.3


def test_graphical_var_recovers_planted_networks(tmp_path):
    rows = esm.simulate(np.random.default_rng(7), esm.BETA, np.full(6, 50.0), days=60, beeps=8)
    s = run(write(tmp_path / "p.csv", ["day", "beep"] + ITEMS, rows))
    assert val(s, "graphNames()")[:2] == ["temporal", "contemporaneous"]
    t = edges(s, "temporal", "beta")
    for k, v in TEMPORAL.items():
        assert np.sign(t.get(k, 0)) == np.sign(v), k
    assert all(abs(v) < 0.1 for k, v in t.items() if k not in TEMPORAL)
    s.run("use('temporal')")
    assert all(n.autoregression > 0.15 for n in s.graph._nodes_list())
    c = {frozenset(k): v for k, v in edges(s, "contemporaneous", "pcor").items()}
    top = sorted(c, key=lambda k: -abs(c[k]))[:len(CONTEMP)]
    assert set(top) == set(CONTEMP)
    assert all(np.sign(c[k]) == np.sign(v) for k, v in CONTEMP.items())
    assert all(abs(v) < 0.1 for k, v in c.items() if k not in CONTEMP)


def test_graphical_var_matches_r():
    # R graphicalVAR 0.4.1, graphicalVAR(esm-person, gamma=0.5, nLambda=50): its EBIC
    # uses the unpenalized likelihood and log(2p); ours once used the lasso fit and log p
    path = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "esm-person-SIMULATED.csv"
    s = run(path)
    assert edges(s, "temporal", "beta") == pytest.approx(
        {("sad", "cheerful"): -0.144, ("stressed", "relaxed"): -0.110, ("stressed", "anxious"): 0.082}, abs=0.005)
    c = {frozenset(k): v for k, v in edges(s, "contemporaneous", "pcor").items()}
    assert c == pytest.approx({frozenset(("anxious", "stressed")): 0.237, frozenset(("sad", "tired")): 0.129,
                               frozenset(("relaxed", "stressed")): -0.097,
                               frozenset(("cheerful", "relaxed")): 0.011}, abs=0.005)


def test_ebic_gamma_sparser():
    rng = np.random.default_rng(3)
    rows = np.array(esm.simulate(rng, esm.BETA, np.full(6, 50.0), days=20, beeps=6), dtype=object)
    D = np.array([[float(v) if v != "" else np.nan for v in r[2:]] for r in rows])
    ok = ~np.isnan(D).any(1)
    prev, cur = tsnets.lag_pairs([None] * len(D), list(rows[:, 0]), list(rows[:, 1].astype(float)), ok)
    Z = (D - D[ok].mean(0)) / D[ok].std(0)
    X, Y = Z[prev] - Z[prev].mean(0), Z[cur] - Z[cur].mean(0)
    sizes = []
    for g in (0.0, 0.5, 1.0):
        B, K = tsnets.graphical_var(X, Y, g)
        sizes.append(int((B != 0).sum() + (np.triu(K, 1) != 0).sum()))
    assert sizes[0] >= sizes[1] >= sizes[2] and sizes[0] > sizes[2]


def test_mlvar_recovers_fixed_contemporaneous_and_between():
    path = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "esm-panel-SIMULATED.csv"
    s = run(path, id="id", method="mlVAR")
    assert val(s, "graphNames()")[:3] == ["temporal", "contemporaneous", "between"]
    t = edges(s, "temporal", "beta")
    for k, v in TEMPORAL.items():
        assert np.sign(t.get(k, 0)) == np.sign(v) and abs(t[k] - v) < 0.1, k
    assert all(abs(v) < 0.1 for k, v in t.items() if k not in TEMPORAL)
    c = {frozenset(k): v for k, v in edges(s, "contemporaneous", "pcor").items()}
    assert set(sorted(c, key=lambda k: -abs(c[k]))[:len(CONTEMP)]) == set(CONTEMP)
    assert all(abs(v) < 0.05 for k, v in c.items() if k not in CONTEMP)
    b = {frozenset(k): v for k, v in edges(s, "between", "pcor").items()}
    assert set(b) <= set(BETWEEN) and len(b) >= 2
    assert all(np.sign(b[k]) == np.sign(BETWEEN[k]) for k in b)


def test_graphical_var_needs_one_person(tmp_path):
    path = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "esm-panel-SIMULATED.csv"
    s = _s()
    tsnets.install(s)
    assert not s.run(f"makeFromTimeSeries({str(path)!r}, id='id', day='day', beep='beep')")
    assert s.run(f"makeFromTimeSeries({str(path)!r}, id='id', day='day', beep='beep', person='p03')")


def _voter(T=3000, noise=0.1, seed=4):
    """Noisy voter model on two 5-cliques joined by the bridge 4-5 (the class 21 simulator)."""
    rng = np.random.default_rng(seed)
    A = np.zeros((10, 10))
    for c in (range(5), range(5, 10)):
        for i in c:
            for j in c:
                A[i, j] = i != j
    A[4, 5] = A[5, 4] = 1
    nb = [np.nonzero(A[i])[0] for i in range(10)]
    X = np.zeros((T, 10), int)
    X[0] = rng.choice([-1, 1], 10)
    for t in range(1, T):
        for i in range(10):
            X[t, i] = rng.choice([-1, 1]) if rng.random() < noise else X[t - 1, rng.choice(nb[i])]
    return A, X


def test_granger_te_and_kinetic_ising_find_the_bridge(tmp_path):
    A, X = _voter()
    names = [f"n{i}" for i in range(10)]
    f = write(tmp_path / "v.csv", names, X.tolist())
    # granger by hand for 4 -> 5: log ratio of residual sds of two least-squares fits
    y, own, other = X[1:, 5], X[:-1, 5], X[:-1, 4]
    sd = [np.std(y - D @ np.linalg.lstsq(D, y, rcond=None)[0])
          for D in (np.column_stack([np.ones(len(y)), own]), np.column_stack([np.ones(len(y)), own, other]))]
    assert tsnets.granger(X[:-1].astype(float), X[1:].astype(float))[4, 5] == pytest.approx(np.log(sd[0] / sd[1]))
    real = {frozenset((names[i], names[j])) for i, j in zip(*np.nonzero(np.triu(A)))}
    for method in ("granger", "te", "mle", "tap"):
        s = _s()
        tsnets.install(s)
        assert s.run(f"makeFromTimeSeries({f!r}, method={method!r})")
        best = {}
        for e in s.graph._edges_list():
            k = frozenset((e.node1.name, e.node2.name))
            best[k] = max(best.get(k, 0), e.weight)
        top = set(sorted(best, key=best.get, reverse=True)[:len(real)])
        assert top == real, method
    s = _s()
    tsnets.install(s)
    assert not s.run(f"makeFromTimeSeries({write(tmp_path / 'b.csv', ['a', 'b'], [[0, 2]] * 30)!r}, method='mle')")


def test_voter_likelihood_prefers_the_real_network(tmp_path):
    A, X = _voter()
    f = write(tmp_path / "v.csv", [f"n{i}" for i in range(10)], X.tolist())

    def ll(A):
        # the class 21 notebook's voter_log_likelihood
        f_up = (A @ (X[:-1].T == 1)) / A.sum(1, keepdims=True)
        p_up = 0.9 * f_up + 0.05
        return np.log(np.where(X[1:].T == 1, p_up, 1 - p_up)).sum()
    B = A.copy()                                    # the bridge moved to 0-9
    B[4, 5] = B[5, 4] = 0
    B[0, 9] = B[9, 0] = 1
    for M in (A, B):
        e = write(tmp_path / "e.csv", ["source", "target"], [[f"n{i}", f"n{j}"] for i, j in zip(*np.nonzero(np.triu(M)))])
        s = _s()
        tsnets.install(s)
        assert s.run(f"makeFromCSV({e!r})")
        assert val(s, f"voterLikelihood({f!r}, noise=0.1)") == pytest.approx(ll(M))
    assert ll(B) < ll(A)
