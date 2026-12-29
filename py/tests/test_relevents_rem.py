"""relevent-style REM terms, the temporal likelihood, diagnostics, simulation and
pShiftCount: statistics against brute force, fits against R relevent 1.2.1."""
import math

import numpy as np
import pytest

from guess import relevents
from tests.test_relevents import _simulate
from tests.test_twomode import _s, val

# 150 events among 8 actors (sender digit, receiver digit), simulated in R from
# PSAB-BA, RRecSnd and CovSnd; times in ms, observation from 0 to 500.
PAIRS = """34 43 47 12 68 47 43 43 27 68 15 62 51 15 68 64 15 46 16 23 84 15 61 16 48 43 61 67 43 16 65 13
16 46 32 48 64 16 13 17 47 74 61 61 16 61 31 41 14 47 64 13 61 13 16 13 65 48 15 18 56 51 15 61
28 82 56 18 47 16 81 18 61 16 16 12 45 64 18 76 46 45 61 81 18 61 46 64 31 17 65 14 13 16 65 28
82 14 41 61 52 48 18 47 46 32 48 64 16 23 32 16 16 61 41 14 14 24 56 65 85 84 62 81 84 28 17 68
12 51 87 31 13 26 48 84 83 48 62 12 62 61 62 48 16 54 45 45 14 47""".split()
TIMES = [float(t) for t in """13.4 19.8 21 33.9 34.2 34.6 35.5 42.9 52.3 53 59.3 68 71.7 72.2 75.8 83.5 88.7 102.7 105.9 111
113.5 116.1 118.4 120.3 122 123.9 127.8 129.5 130.7 136.6 138.4 140.3 144.5 144.9 145.8 161.7
166 169.1 174.9 176.7 183.8 184.5 194 201.3 204.4 209.3 210.8 216 218 218.6 219.5 220.1 223.5
225.5 234.2 234.7 237.6 240.1 242.3 248.8 253.3 256 258.2 267.1 276 276.1 277.8 283.2 283.5
291.4 291.6 293.2 293.7 296.4 304.2 307.3 314.6 317.7 318.9 320.9 324.9 326.2 329.6 330.4 332.4
333.8 334.3 344.8 345.9 348.7 352.7 356 356.1 359.2 359.3 359.8 360.3 362.6 363.4 364.6 367.3
368.9 373.8 376 385.8 387.3 387.7 387.8 388.1 400.2 400.7 408.8 414.4 420.4 423.8 425 425.8
426.3 428.2 432 435 436.4 437.2 437.4 437.5 442.4 450.5 450.9 453.3 453.6 455.4 456.5 460.7
460.9 467.3 469.6 470.1 470.2 471.8 472 473 473.6 476.5 479.1 487 488.5 488.6 491.8 495.3 496.4""".split()]
EVENTS = [(f"v{p[0]}", f"v{p[1]}", t) for p, t in zip(PAIRS, TIMES)]
X = [1, 0, 0, 1, 0, 1, 0, 0]


def _session():
    s = _s()
    s.emit = lambda m: None
    s.run("addNodeField('x', DOUBLE, 0)")
    for i, x in enumerate(X):
        s.run(f"n = addNode('v{i + 1}'); n.x = {x}")
    s.ns["ev"] = EVENTS
    return s


def _brute(ev, n, name, k):
    """Term `name` for every pair before event k, from its definition."""
    past = ev[:k]
    C = np.zeros((n, n))
    for a, b in past:
        C[a, b] += 1
    out, inn, m = C.sum(1), C.sum(0), len(past)
    S = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            if name in ("RRecSnd", "RSndSnd"):      # 1 / rank by recency, latest first
                seq = [a for a, b in reversed(past) if b == i] if name == "RRecSnd" else \
                      [b for a, b in reversed(past) if a == i]
                order = list(dict.fromkeys(seq))
                S[i, j] = 1 / (order.index(j) + 1) if j in order else 0
            elif name == "NIDSnd":
                S[i, j] = inn[i] / m if m else 1 / (n - 1)
            elif name == "NTDegRec":
                S[i, j] = (inn[j] + out[j]) / (2 * m) if m else 1 / (n - 1)
            elif name == "FrPSndSnd":
                S[i, j] = C[i, j] / out[i] if out[i] else 1 / (n - 1)
            elif name == "FrRecSnd":
                S[i, j] = C[j, i] / inn[i] if inn[i] else 1 / (n - 1)
            elif name == "OTPSnd":
                S[i, j] = sum(min(C[i, h], C[h, j]) for h in range(n))
            elif name == "ISPSnd":
                S[i, j] = sum(min(C[h, i], C[h, j]) for h in range(n))
            elif name.startswith("PSAB-") and past:
                a, b = past[-1]
                who = {"A": a, "B": b}
                want = name[-2:]
                ok_i = i == who[want[0]] if want[0] in who else i not in (a, b)
                ok_j = j == who[want[1]] if want[1] in who else j not in (a, b)
                S[i, j] = ok_i and ok_j
    return S


def test_statistics_match_their_definitions():
    rng = np.random.default_rng(5)
    n = 5
    ev = [tuple(rng.choice(n, 2, replace=False)) for _ in range(40)]
    names = ["RRecSnd", "RSndSnd", "NIDSnd", "NTDegRec", "FrPSndSnd", "FrRecSnd", "OTPSnd", "ISPSnd",
             "PSAB-BA", "PSAB-BY", "PSAB-XA", "PSAB-XB", "PSAB-XY", "PSAB-AY"]
    timed = [(str(a), str(b), t) for t, (a, b) in enumerate(ev)]
    for k, S in relevents.endogenous(timed, {str(i): i for i in range(n)}, names):
        for c, name in enumerate(names):
            assert np.allclose(np.where(np.eye(n, dtype=bool), 0, S[:, :, c]), _brute(ev, n, name, k)), (name, k)


# (term, ordinal, coefficient, deviance) from R: rem.dyad(el, 8, effects=term, fit.method="MLE");
# timed rows add CovSnd = 1 (an intercept) and end observation at 500
R_SINGLE = [
    ("FrPSndSnd", True, 0.923865, 1200.8161), ("FrPSndSnd", False, 0.879510, 1862.3139),
    ("FrRecSnd", True, 2.215799, 1157.2044), ("FrRecSnd", False, 2.009399, 1822.1761),
    ("OTPSnd", True, 0.105888, 1197.5641), ("OTPSnd", False, 0.103495, 1850.4502),
    ("ITPSnd", True, 0.027156, 1207.0103), ("ITPSnd", False, 0.065411, 1862.3534),
    ("ISPSnd", True, -0.118265, 1199.5787), ("ISPSnd", False, 0.016090, 1868.3632),
    ("NIDSnd", True, 3.468060, 1200.1160), ("NIDSnd", False, 2.027295, 1863.9900),
    ("NODRec", True, 1.811458, 1198.8852), ("NODRec", False, 1.556866, 1861.2379),
    ("NTDegRec", True, 2.346473, 1202.5538), ("NTDegRec", False, 2.058578, 1864.4183),
    ("RSndSnd", True, 1.034132, 1184.6157), ("RSndSnd", False, 1.120548, 1840.0738),
    ("PSAB-XY", True, -0.481860, 1199.0513), ("PSAB-XY", False, -0.435697, 1861.7714),
    ("PSAB-XA", True, 0.070676, 1207.5316), ("PSAB-XA", False, 0.093542, 1868.6687),
    ("PSAB-XB", True, -0.145951, 1207.3244), ("PSAB-XB", False, -0.122956, 1868.5989),
]


@pytest.mark.parametrize("term,ordinal,coef,dev", R_SINGLE)
def test_single_terms_match_r(term, ordinal, coef, dev):
    s = _session()
    stats = [term] if ordinal else ["intercept", term]
    out = val(s, f"relationalEvents(ev, stats={stats!r}, ordinal={ordinal}, end=500)")
    c = out["coefficients"][term]
    assert abs(-2 * out["logLik"] - dev) < 2e-3
    assert abs(c["coef"] - coef) < 2e-4 + 0.01 * c["se"]    # R's BFGS stops early on flat likelihoods


def test_ordinal_model_and_diagnostics_match_r():
    # the WTC workshop's model 6 shape: CovInt, three P-shifts, two recency terms, NTDegRec
    s = _session()
    out = val(s, 'relationalEvents(ev, stats=["CovInt(x)", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", '
                 '"RSndSnd", "NTDegRec"])')
    want = {"NTDegRec": (-8.248331, 1.654457), "RRecSnd": (1.750569, 0.266677), "RSndSnd": (-0.007181, 0.263311),
            "CovInt(x)": (1.204605, 0.165026), "PSAB-BA": (1.048260, 0.265882), "PSAB-BY": (-0.681456, 0.430278),
            "PSAB-AY": (0.130980, 0.248658)}
    for t, (b, se) in want.items():
        c = out["coefficients"][t]
        assert abs(c["coef"] - b) < 2e-4 and abs(c["se"] - se) < 2e-4, t
    assert abs(-2 * out["logLik"] - 1023.4606) < 1e-3
    assert abs(out["aicc"] - 1038.2493) < 1e-3 and abs(out["bic"] - 1058.5350) < 1e-3
    assert out["residuals"][:3] == pytest.approx([8.0510, 9.8077, 7.1471], abs=1e-3)
    assert abs(np.mean(out["ranks"]) - 12.9667) < 1e-3
    assert out["match"] == {"sender": 0.26, "receiver": 0.26, "both": 0.16}
    assert abs(out["cov"]["PSAB-BA"]["PSAB-BA"] - 0.265882 ** 2) < 1e-4


def test_matched_flags_match_r():
    # R: rem.dyad(el, 8, effects=c("CovInt", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", "RSndSnd", "NTDegRec"),
    # covar=list(CovInt=x), fit.method="MLE")$predicted.match, each event's row as 2 sender + receiver
    want = ("10200000200003000300003300000020300031000000330032100230020210300010001303000101002032130221"
            "0020323000000003100103030003010001020000300300000000003012")
    s = _session()
    out = val(s, 'relationalEvents(ev, stats=["CovInt(x)", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", '
                 '"RSndSnd", "NTDegRec"])')
    assert "".join(str(2 * a + b) for a, b in out["matched"]) == want


def test_posterior_mode_matches_r(monkeypatch):
    # R: rem.dyad(el, 8, effects=c("CovSnd", "RRecSnd", "PSAB-BA"), covar=list(CovSnd=x), prior.scale=1)$coef
    # (RRecSnd, CovSnd, PSAB-BA; fit.method="BPM"); with the default scale 100 the mode is the MLE to R's optimizer's tolerance
    s = _session()
    q = 'relationalEvents(ev, stats=["CovSnd(x)", "RRecSnd", "PSAB-BA"], method="bpm")'
    mle = val(s, q.replace(', method="bpm"', ""))["coefficients"]
    assert all(abs(c["coef"] - mle[t]["coef"]) < 1e-3 for t, c in val(s, q)["coefficients"].items())
    prior = relevents._prior
    monkeypatch.setattr(relevents, "_prior", lambda f: prior(f, scale=1.0))
    got = val(s, q)["coefficients"]
    assert [got[t]["coef"] for t in ("RRecSnd", "CovSnd(x)", "PSAB-BA")] == pytest.approx(
        [1.7252739, 1.5660270, 1.0040812], abs=1e-3)


def test_temporal_model_matches_r():
    # the Class workshop's shape: an intercept, a sender covariate, recency, AB-BA
    s = _session()
    out = val(s, 'relationalEvents(ev, stats=["intercept", "CovSnd(x)", "RRecSnd", "PSAB-BA"], '
                 'ordinal=False, end=500)')
    want = {"intercept": (-6.907474, 0.197366), "CovSnd(x)": (1.615547, 0.189512),
            "RRecSnd": (1.793120, 0.211117), "PSAB-BA": (1.032812, 0.255178)}
    for t, (b, se) in want.items():
        c = out["coefficients"][t]
        assert abs(c["coef"] - b) < 2e-4 and abs(c["se"] - se) < 2e-4, t
    assert abs(-2 * out["logLik"] - 1659.7831) < 1e-3 and abs(-2 * out["nullLogLik"] - 1868.7973) < 1e-3
    assert abs(out["aicc"] - 1668.0589) < 1e-3 and abs(out["bic"] - 1679.8256) < 1e-3
    assert out["residuals"][:3] == pytest.approx([17.5853, 7.7554, 11.0201], abs=1e-3)
    assert abs(np.mean(out["ranks"]) - 10.5267) < 1e-3
    # without end=, the last event ends observation and isn't fitted, as relevent's rem.dyad(ordinal=FALSE)
    s.ns["last"] = EVENTS[-1][2]
    a = val(s, 'relationalEvents(ev, stats=["intercept", "CovSnd(x)"], ordinal=False, nodes="all")')
    b = val(s, 'relationalEvents(ev[:-1], stats=["intercept", "CovSnd(x)"], ordinal=False, nodes="all", end=last)')
    assert a["coefficients"] == b["coefficients"] and a["events"] == len(EVENTS) - 1


def test_fixed_coefficient_is_an_offset():
    s = _session()
    free = val(s, 'relationalEvents(ev, stats=["CovSnd(x)", "PSAB-BA"])')["coefficients"]
    b = free["PSAB-BA"]["coef"]
    out = val(s, f'relationalEvents(ev, stats=["CovSnd(x)", "PSAB-BA"], fixed={{"PSAB-BA": {b}}})')
    assert abs(out["coefficients"]["CovSnd(x)"]["coef"] - free["CovSnd(x)"]["coef"]) < 1e-3
    assert out["coefficients"]["PSAB-BA"]["fixed"] and out["coefficients"]["PSAB-BA"]["se"] is None


def test_simulation_recovers_its_coefficients():
    s = _session()
    terms = ["intercept", "CovSnd(x)", "PSAB-BA", "RRecSnd"]
    beta = {"intercept": -2.0, "CovSnd(x)": 0.7, "PSAB-BA": 2.0, "RRecSnd": 1.5}
    s.ns["sim"] = val(s, f"simulateEvents({terms!r}, coef={beta!r}, events=1500, seed=4)")
    for ordinal in (True, False):
        stats = terms if not ordinal else terms[1:]
        fit = val(s, f"relationalEvents(sim, stats={stats!r}, ordinal={ordinal})")["coefficients"]
        for t in stats:
            assert abs(fit[t]["coef"] - beta[t]) < 3.5 * fit[t]["se"], (t, fit[t], ordinal)


def test_simulation_from_a_fit_with_changes():
    s = _session()
    s.ns["fit"] = fit = val(s, 'relationalEvents(ev, stats=["CovSnd(x)", "PSAB-BA", "RRecSnd"])')
    sim = val(s, "simulateEvents(fit, seed=1)")
    assert len(sim) == fit["events"] and all(a != b for a, b, _ in sim)
    assert [t for *_, t in sim] == sorted(t for *_, t in sim)
    # knock out the answering shift: far fewer immediate replies
    reply = lambda ev: np.mean([(y, x) == (a, b) for (a, b, _), (x, y, _) in zip(ev, ev[1:])])  # noqa: E731
    sims = [val(s, f"simulateEvents(fit, events=400, seed={k})") for k in range(3)]
    knocked = [val(s, f'simulateEvents(fit, events=400, coef={{"PSAB-BA": 0}}, seed={k})') for k in range(3)]
    assert np.mean([reply(e) for e in sims]) > np.mean([reply(e) for e in knocked]) + 0.05
    # an intervention on the covariate: v2 becomes a busy sender
    s.run("v2.x = 3")
    sent = val(s, "simulateEvents(fit, events=400, seed=2)")
    assert sum(a == "v2" for a, _, _ in sent) > 0.3 * 400
    # continue the observed first half
    s.ns["first"] = EVENTS[:75]
    cont = val(s, "simulateEvents(fit, prefix=first, events=20, seed=3)")
    assert cont[:75] == EVENTS[:75] and len(cont) == 95 and cont[75][2] > EVENTS[74][2]
    until = val(s, "simulateEvents(fit, prefix=first, until=304.5, seed=3)")
    assert until[-1][2] <= 304.5 and len(until) > 76


def test_model_without_data_and_errors():
    s = _session()
    sim = val(s, 'simulateEvents(["PSAB-BA", "RRecSnd"], coef=[3, 1], events=50, seed=0)')
    assert len(sim) == 50 and {a for a, _, _ in sim} <= {f"v{i}" for i in range(1, 9)}
    assert not s.run('simulateEvents(["PSAB-BA"], events=5)')                 # coefficients needed
    assert not s.run('relationalEvents(ev, stats=["CovSnd(nofield)"])')
    assert not s.run('relationalEvents(ev, stats=["intercept"])')              # cancels in the ordinal likelihood
    assert not s.run('relationalEvents(ev, stats=["PSAB-BA"], ordinal=False, controls=5)')


def test_pshift_count():
    s = _session()
    s.ns["seq"] = [("a", "b", 1), ("b", "a", 2), ("b", "a", 3), ("a", "c", 4), ("d", "c", 5), ("c", "a", 6),
                   ("c", "b", 7), ("d", "b", 8), ("a", "c", 9)]
    out = val(s, "pShiftCount(seq)")
    assert out["AB-BA"] == 1 and out["AB-AY"] == 1 and out["AB-XB"] == 2 and out["AB-BY"] == 2
    assert out["AB-XY"] == 1 and out["AB-XA"] == 0 and sum(out.values()) == 7
    assert list(out)[:3] == ["AB-BA", "AB-B0", "AB-BY"] and out["A0-X0"] == 0


def test_older_call_gives_the_same_numbers():
    # pinned from the relationalEvents before relevent's terms were added
    s = _session()
    for i in range(8):
        s.run(f"addNode('n{i}')")
    s.run("addNodeField('g', DOUBLE, 0); addNodeField('t', VARCHAR, None)")
    for i in range(8):
        s.run(f"n{i}.g = {i % 3}; n{i}.t = {'ab'[i % 2]!r}")
    s.ns["old"] = _simulate(np.array([1.0, 0.8, -0.4, 0.3, 0.4]), n=8, E=300)
    a = val(s, "relationalEvents(old, covariates=['g', 't'])")
    assert {k: v["coef"] for k, v in a["coefficients"].items()} == {
        "inertia": 0.939, "reciprocity": 0.7877, "senderOut": -0.4854, "receiverIn": 0.064, "transitivity": 0.5719,
        "sender g": 0.0211, "receiver g": -0.7487, "same t": 0.0223}
    assert (a["logLik"], a["nullLogLik"], a["aic"]) == (-583.5653, -1207.6055, 1183.1306)
    b = val(s, "relationalEvents(old, controls=15, seed=2)")
    assert b["coefficients"]["transitivity"]["coef"] == 0.7515 and b["logLik"] == -319.0921
    assert math.isclose(b["coefficients"]["inertia"]["se"], 0.2496)
