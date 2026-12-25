"""Fixes from rerunning the statnet workshops (third round): N()'s levels over every network,
statnet's triad-focused proposal (SPDyad) and density guard, maxit=, -inf terms in EGPs,
statistics at their bounds fixed at -Inf, duplicate statistic names, participation shifts
with group events, simulateERGM(constraints=), layers= as 0/1 fields, makeSnapshots(prefix=),
tables that work as lists."""
import itertools
import math
from pathlib import Path

import numpy as np
import pytest

from tests.test_twomode import _s

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


def val(s, expr):
    msgs = []
    s.emit = msgs.append
    assert s.run(f"__v = {expr}"), [m.get("text") for m in msgs if m.get("type") == "error"]
    return s.ns["__v"]


def _graph(n, edges, directed=False, fields=None):
    s = _s()
    for k in fields or {}:
        assert s.run(f"addNodeField({k!r}, VARCHAR, None)")
    for i in range(n):
        assert s.run(f"nd = addNode('v{i}')")
        for k, v in (fields or {}).items():
            assert s.run(f"nd.{k} = {v[i]!r}")
    for a, b in edges:
        assert s.run(f"add{'Directed' if directed else ''}Edge(v{a}, v{b})")
    return s


def test_n_levels_come_from_every_network():
    # network a has roles C, F; network b has C, M only
    s = _graph(6, [(0, 1), (0, 2), (3, 4), (3, 5)], fields={
        "net": ["a", "a", "a", "b", "b", "b"], "role": ["C", "F", "F", "C", "M", "M"]})
    st = val(s, 'ergmStats(\'N(mm(role, levels=["C", "F", "M"], levels2=[2, 4]))\', networks=net)')
    assert st == {"N(1)~mm[role=C,role=F]": 2, "N(1)~mm[role=C,role=M]": 2}
    assert val(s, "ergmStats('N(nodefactor(role))', networks=net)") == {
        "N(1)~nodefactor.role.F": 2, "N(1)~nodefactor.role.M": 2}


def _exact(n, directed, stat, theta):
    """E[g] under the ERGM by enumerating every network on n nodes."""
    pairs = list(itertools.permutations(range(n), 2) if directed else itertools.combinations(range(n), 2))
    tot, mean = 0.0, 0.0
    for bits in itertools.product((0, 1), repeat=len(pairs)):
        A = np.zeros((n, n))
        for b, (i, j) in zip(bits, pairs):
            if b:
                A[i, j] = 1
                if not directed:
                    A[j, i] = 1
        g = stat(A)
        w = math.exp(theta @ g)
        tot, mean = tot + w, mean + w * g
    return mean / tot


def test_triad_proposal_keeps_the_ergm_distribution():
    s = _graph(5, [(0, 1), (1, 2)])
    rows = val(s, "simulateERGM('edges + triangle', coef=[-0.4, 0.6], count=4000, seed=3)")
    got = np.mean([[r["edges"], r["triangle"]] for r in rows], 0)
    want = _exact(5, False, lambda A: np.array([A.sum() / 2, np.trace(A @ A @ A) / 6]), np.array([-0.4, 0.6]))
    assert np.allclose(got, want, atol=0.15), (got, want)
    s = _graph(4, [(0, 1), (1, 2)], directed=True)
    rows = val(s, "simulateERGM('edges + ttriple', coef=[-0.5, 0.5], count=4000, seed=3)")
    got = np.mean([[r["edges"], r["ttriple"]] for r in rows], 0)
    want = _exact(4, True, lambda A: np.array([A.sum(), np.sum((A @ A) * A)]), np.array([-0.5, 0.5]))
    assert np.allclose(got, want, atol=0.2), (got, want)


def test_triad_proposal_finds_degeneracy_and_maxit_caps_the_fit():
    # separate triangles: at these coefficients the chain runs off toward the complete network
    n = 60
    ties = [(k, k + 1) for k in range(0, n - 1, 3)] + [(k + 1, k + 2) for k in range(0, n - 2, 3)] + \
        [(k, k + 2) for k in range(0, n - 2, 3)]
    s = _graph(n, ties)
    rows = val(s, "simulateERGM('edges + triangle', coef=[-3.6, 2], count=2, seed=1)")
    assert rows[-1]["edges"] > 20 * len(ties)
    msgs = []
    s.emit = msgs.append
    assert not s.run("f = ergm('edges + triangle', init=[-3.6, 2], maxit=1)")
    assert "degenerate" in msgs[-1]["text"]
    s = _graph(12, [(k, (k * 5 + 1) % 12) for k in range(12)] + [(0, 3), (3, 6), (0, 6)])
    f = val(s, "ergm('edges + triangle', maxit=1, loglik=false)")
    assert "(1 iterations" in f.method and "Hummel" not in f.method


def test_minus_inf_coefficients_constrain_an_egp():
    s = _graph(8, [(0, 1), (2, 3), (4, 0), (0, 2), (1, 3), (6, 1)], fields={"c": list("aabbccdd")})
    f = s.ns["f"] = val(s, "ergm('edges + nodematch(c, diff=true)')")
    assert f.coef["nodematch.c.c"] == -math.inf and f.coef["nodematch.c.d"] == -math.inf
    rows = val(s, "simulateEGP(f, duration=2, time=5, save=true)")
    assert rows[-1]["events"] > 0
    assert rows[-1]["nodematch.c.c"] == 0 and rows[-1]["nodematch.c.d"] == 0


def test_statistics_at_their_bounds_are_fixed_at_minus_inf():
    edges = [(0, 1), (3, 4), (0, 3), (1, 3), (1, 6), (2, 9), (4, 7), (5, 10), (8, 11), (6, 9), (7, 10)]
    s = _graph(12, edges, fields={"c": list("aaabbbxxxyyy")})
    f = val(s, "ergm('edges + nodematch(c, diff=true)')")
    # x-x and y-y pairs exist but have no ties; a-a and b-b do
    assert f.coef["nodematch.c.x"] == -math.inf and f.coef["nodematch.c.y"] == -math.inf
    assert np.isfinite(f.coef["nodematch.c.a"]) and "-Inf" in repr(f) and "smallest attainable" in repr(f)
    k = 3                                               # edges, a, b
    assert math.isclose(f.aic, -2 * f.loglik + 2 * k)
    g = s.ns["g2"] = val(s, "ergm('edges + nodematch(c, diff=true) + triangle', loglik=false)")   # by MCMC
    assert g.coef["nodematch.c.x"] == -math.inf and np.isfinite(g.coef["triangle"])
    r = val(s, "simulateERGM(g2, count=3)")
    assert all(row["nodematch.c.x"] == 0 for row in r)


def test_duplicate_statistic_names_are_kept():
    s = _graph(4, [(0, 1), (1, 2), (2, 3)])
    st = val(s, "ergmStats('edges + edges + Sum([edges, triangle], \"x\") + Sum([edges], \"x\")')")
    assert list(st) == ["edges", "edges.1", "Sum~x", "Sum~x.1"] and st["Sum~x.1"] == 3
    f = val(s, "ergm('edges + kstar(2) + kstar(2)', estimate='MPLE')")
    assert list(f.coef) == ["edges", "kstar2", "kstar2.1"] and len(f.table) == 3


def test_participation_shifts_with_group_events():
    s = _s()
    s.emit = lambda m: None
    # a talks to b and c at once (to the group), then b to a, then a to c, then c to everyone at once
    seq = [("a", "b", 1), ("a", "c", 1), ("b", "a", 2), ("a", "c", 3), ("c", "a", 4), ("c", "b", 4), ("d", "a", 5)]
    s.ns["seq"] = seq
    out = val(s, "pShiftCount(seq)")
    assert (out["A0-XA"], out["AB-BY"], out["AB-B0"], out["A0-XY"], sum(out.values())) == (1, 1, 1, 1, 4)
    s.ns["seq4"] = [(a, b, t, t + (1 if b == "b" else 2)) for a, b, t in seq]   # different ends: no group
    out = val(s, "pShiftCount(seq4)")
    assert (out["AB-AY"], out["AB-XA"], out["AB-BY"], out["AB-XB"], sum(out.values())) == (2, 1, 2, 1, 6)


def test_simulate_with_constraints():
    s = _graph(10, [(0, 1), (1, 2), (2, 3), (3, 4), (5, 6)])
    rows = val(s, "simulateERGM('edges', coef=[1], count=5, constraints='edges')")
    assert {r["edges"] for r in rows} == {5}
    s.run("simulateERGM('edges', coef=[1], constraints=edges)")
    assert len(s.graph._edges_list()) == 5


def test_layers_as_a_list_of_fields():
    s = _s()
    s.emit = lambda m: None
    assert s.run(f"makeFromGDF({str(DATA / 'org-hightech.gdf')!r})")
    s.run("Edge.adv = 0\nEdge.fr = 0\nEdge.rep = 0")
    for e in s.graph._edges_list():
        rel = e._vals.get("relation")
        for f, r in (("adv", "advice"), ("fr", "friends"), ("rep", "reports")):
            s.graph.edge_schema[f].set(e, int(rel == r))
    one = val(s, "ergmStats('L(edges, advice) + L(edges, advice | friends) + CMBL()', layers=relation)")
    many = val(s, "ergmStats('L(edges, adv) + L(edges, adv | fr) + CMBL()', layers=[adv, fr, rep])")
    assert list(one.values()) == list(many.values())


def test_snapshots_prefix_and_tables_as_lists():
    s = _graph(4, [])
    s.run("Edge.t = 0")
    for k, (a, b) in enumerate([(0, 1), (1, 2), (2, 3)]):
        s.run(f"e = addEdge(v{a}, v{b}); e.t = {k}")
    assert val(s, "makeSnapshots(t, step=1, prefix='a')") == ["a0", "a1", "a2"]
    assert val(s, "makeSnapshots(t, step=1, window=1, prefix='w')") == ["w0", "w1", "w2"]
    assert {"a0", "a2", "w1"} <= set(s.graph.states)
    t = val(s, "ergmStats('edges', states=['a2', 'w2'])")
    assert [r["edges"] for r in t] == [3, 1] and t[0]["state"] == "a2" and len(t) == 2
    rows = val(s, "statsOverTime(states=['a0', 'a1', 'a2'], measures=['edges'], show=false)")
    assert [r["edges"] for r in rows] == [1, 2, 3]
