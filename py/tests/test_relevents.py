"""relationalEvents against a closed-form fit and a simulation with known effects."""
import math

import numpy as np

from guess import relevents
from guess.relevents import STATS
from tests.test_twomode import _s, val


def _session(groups=None):
    s = _s()
    relevents.install(s)
    if groups:
        s.run("addNodeField('team', VARCHAR, None)")
        for name, team in groups.items():
            s.run(f"addNode({name!r}); {name}.team = {team!r}")
    return s


def test_same_team_matches_closed_form():
    # 4 nodes, 2 teams: 4 of the 12 ordered pairs are same-team. With one term,
    # P(same) = 4e^b / (4e^b + 8), so the MLE is b = log(2 s / (E - s)).
    s = _session({"a": "x", "b": "x", "c": "y", "d": "y"})
    ev = [("a", "b", 1), ("b", "a", 2), ("c", "d", 3), ("a", "c", 4), ("d", "c", 5), ("b", "d", 6), ("c", "d", 7)]
    s.ns["ev"] = ev
    out = val(s, 'relationalEvents(ev, stats=[], covariates=["team"])')
    same = sum(1 for a, b, _ in ev if (a < "c") == (b < "c"))
    want = math.log(2 * same / (len(ev) - same))
    assert abs(out["coefficients"]["same team"]["coef"] - want) < 1e-3
    assert abs(out["nullLogLik"] - len(ev) * -math.log(12)) < 1e-3


def test_statistics_by_hand():
    names = ["a", "b", "c"]
    idx = {x: i for i, x in enumerate(names)}
    ev = [("a", "b", 1), ("b", "c", 1), ("b", "c", 2), ("c", "a", 3)]
    got = {e: S.copy() for e, S in relevents.endogenous(ev, idx, list(STATS))}
    assert not got[0].any() and not got[1].any()          # same-time events don't see each other
    S = np.rint(np.expm1(got[3]))                                # back to counts, before c -> a
    a, b, c = 0, 1, 2
    assert S[b, c, 0] == 2 and S[c, b, 1] == 2            # inertia b->c, reciprocity for c->b
    assert S[b, a, 2] == 2 and S[a, c, 3] == 2            # b sent 2; c received 2
    assert S[a, c, 4] == 1 and S[c, a, 4] == 0            # a -> b -> c


def _simulate(beta, n=10, E=700, seed=3):
    rng = np.random.default_rng(seed)
    C = np.zeros((n, n))
    off = ~np.eye(n, dtype=bool)
    ev = []
    for t in range(E):
        B = (C > 0).astype(float)
        T = B @ B
        np.fill_diagonal(T, 0)
        S = np.log1p(np.stack([C, C.T, np.broadcast_to(C.sum(1)[:, None], (n, n)),
                               np.broadcast_to(C.sum(0)[None, :], (n, n)), T], -1))
        u = S[off] @ beta
        p = np.exp(u - u.max())
        k = rng.choice(len(p), p=p / p.sum())
        i, j = np.argwhere(off)[k]
        C[i, j] += 1
        ev.append((f"n{i}", f"n{j}", t))
    return ev


def test_recovers_simulated_effects_full_and_sampled():
    beta = np.array([1.0, 0.8, -0.4, 0.3, 0.4])
    s = _session()
    s.ns["ev"] = _simulate(beta)
    full = val(s, "relationalEvents(ev)")["coefficients"]
    samp = val(s, "relationalEvents(ev, controls=20)")["coefficients"]
    for out in (full, samp):
        for name, b in zip(STATS, beta):
            c = out[name]
            assert abs(c["coef"] - b) < 3.5 * c["se"] + 0.05, (name, c, b)
    assert all(samp[t]["se"] >= 0.9 * full[t]["se"] for t in STATS)


def test_edge_field_and_errors():
    s = _session()
    s.run("addNode('a'); addNode('b'); addNode('c'); addEdgeField('time', DOUBLE, None)")
    for x, y, t in [("a", "b", 1), ("b", "a", 2), ("a", "c", 3), ("c", "a", 4), ("b", "c", 5), ("a", "b", 6)]:
        s.run(f"e = addDirectedEdge({x}, {y}); e.time = {t}")
    out = val(s, 'relationalEvents(time, stats=["inertia", "reciprocity"])')
    assert set(out["coefficients"]) == {"inertia", "reciprocity"} and out["events"] == 6
    assert not s.run('relationalEvents(time, stats="bogus")')
