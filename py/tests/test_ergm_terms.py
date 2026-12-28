"""ERGM terms added for statnet workshop scripts: nodematch(field, diff=true),
edgecov(x) and directed gwesp (OTP)."""
import math

import numpy as np
import pytest

from guess.ergm import GWESP, Problem, mple, parse
from tests.test_ergm import FAMILIES, MARRIAGES, florentine
from tests.test_small_batch import _s, ev


def _gwesp_otp(A, a):
    """Directed GWESP from its definition: e^a * sum over ties i->j of 1 - r^(#k: i->k->j)."""
    r = 1 - math.exp(-a)
    return math.exp(a) * ((1 - r ** (A @ A)) * A).sum()


def test_directed_gwesp_change_statistics_are_exact():
    rng = np.random.default_rng(0)
    for _ in range(15):
        n = int(rng.integers(4, 11))
        A = (rng.random((n, n)) < rng.uniform(0.1, 0.6)).astype(float)
        np.fill_diagonal(A, 0)
        t = GWESP(["g"], 0.7)
        D = t.all(A, True)[..., 0]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                B = A.copy()
                B[i, j] = 0
                C = B.copy()
                C[i, j] = 1
                want = _gwesp_otp(C, 0.7) - _gwesp_otp(B, 0.7)
                assert D[i, j] == pytest.approx(want, abs=1e-9)
                assert t.one(B, i, j, True)[0] == pytest.approx(want, abs=1e-9)


class _F:
    def __init__(self, vals):
        self.vals = vals

    def get(self, n):
        return self.vals[n]


def test_new_terms_match_statnet():
    """Statistics and MPLE on a random directed network; the numbers are statnet's
    (ergm 4.12, gwesp(0.5, fixed=TRUE), estimate="MPLE") on the same matrices."""
    rng = np.random.default_rng(3)
    n = 40
    A = (rng.random((n, n)) < 0.08).astype(float)
    np.fill_diagonal(A, 0)
    A[(rng.random((n, n)) < 0.5) & (A.T == 1)] = 1
    np.fill_diagonal(A, 0)
    C = rng.integers(0, 3, (n, n)).astype(float)

    class G:
        node_schema = {"c": _F({i: i % 4 for i in range(n)})}
    terms = parse("edges + mutual + nodematch(c, diff=true) + edgecov(C) + gwesp(0.5)", G(), list(range(n)), True,
                  relation=lambda x, attr: C)
    assert [nm for t in terms for nm in t.names] == [
        "edges", "mutual", "nodematch.c.0", "nodematch.c.1", "nodematch.c.2", "nodematch.c.3", "edgecov.C",
        "gwesp.OTP.fixed.0.5"]
    p = Problem(A, np.ones_like(A, bool), terms, True)
    assert p.stats() == pytest.approx([184, 59, 18, 11, 8, 19, 171, 89.51425], abs=1e-4)
    theta = mple([p])[0]
    assert theta == pytest.approx([-2.9506, 3.5365, 0.4688, 0.0973, -0.1342, 0.5081, -0.0802, -0.0160], abs=1e-4)


def test_nodematch_diff_and_keywords():
    s = _s()
    florentine(s)
    assert s.run("Node.rich = 'no'\nfor n in g.nodes: n.rich = 'yes' if n.wealth > 40 else 'no'"), s.rec.of("error")
    f = ev(s, 'ergm("edges + nodematch(rich, diff=true)")')
    assert list(f.coef) == ["edges", "nodematch.rich.no", "nodematch.rich.yes"]
    one = ev(s, 'ergm("edges + nodematch(rich, diff=false)")')
    assert list(one.coef) == ["edges", "nodematch.rich"]
    assert ev(s, 'ergm("edges + nodematch(rich, diff=True)")').coef == f.coef
    for bad, says in [("nodematch(rich, dif=true)", "options: diff"), ("edges(x=1)", "takes no options"),
                      ("nodematch(rich, diff=2)", "true or false")]:
        assert not s.run(f"ergm({bad!r})")
        assert says in s.rec.of("error")[-1]["text"], (bad, s.rec.of("error")[-1]["text"])


def test_a_value_no_tie_can_match_gets_minus_infinity():
    s = _s()
    florentine(s)
    assert s.run("Node.grp = 'a'\nns = list(g.nodes)\nns[0].grp = 'solo'\nfor n in ns[1:8]: n.grp = 'b'"), \
        s.rec.of("error")
    f = ev(s, 'ergm("edges + nodematch(grp, diff=true)")')
    assert f.coef["nodematch.grp.solo"] == -math.inf and "no tie can change" in f.notes[-1]
    assert math.isfinite(f.coef["nodematch.grp.a"])
    assert s.run("simulateERGM(__r, seed=1)"), s.rec.of("error")


def test_edgecov_from_another_graph_a_field_and_a_matrix(tmp_path):
    s = _s()
    florentine(s)
    main = ev(s, "graphNames()[0]")
    # the other graph lists the families in reverse order: edgecov matches them by name
    shared = [(1, 9), (2, 6), (13, 16)]
    code = ["newGraph('kin')", "addEdgeField('w', DOUBLE, 0)"]
    code += [f"addNode({nm!r})" for nm, _w in reversed(FAMILIES)]
    code += [f"addEdge({FAMILIES[a - 1][0]!r}, {FAMILIES[b - 1][0]!r}).w = {k + 2}" for k, (a, b) in
             enumerate(shared + [(1, 2), (3, 4)])]
    code.append(f"use({main!r})")
    assert s.run("\n".join(code)), s.rec.of("error")
    f = ev(s, 'ergm("edges + edgecov(kin)", estimate="MPLE")')
    assert f.parts[0][1].stats().tolist() == [20, 3]
    f = ev(s, 'ergm("edges + edgecov(kin, \\"w\\")")')
    assert list(f.coef) == ["edges", "edgecov.w"] and f.parts[0][1].stats().tolist() == [20, 2 + 3 + 4]
    # a matrix variable, in the graph's node order
    M = np.arange(16 * 16, dtype=float).reshape(16, 16)
    M = M + M.T
    (tmp_path / "m.txt").write_text("\n".join(" ".join(str(int(v)) for v in row) for row in M))
    assert s.run(f"clubs = readMatrix({str(tmp_path / 'm.txt')!r})"), s.rec.of("error")
    f = ev(s, 'ergm("edges + edgecov(clubs)")')
    assert f.parts[0][1].stats()[1] == sum(M[a - 1, b - 1] for a, b in MARRIAGES)
    assert not s.run('ergm("edgecov(nosuch, \\"w\\")")') and "no other graph" in s.rec.of("error")[-1]["text"]


def test_edgecov_takes_a_numpy_array_or_a_list_of_rows():
    s = _s()
    florentine(s)
    M = np.arange(16 * 16, dtype=float).reshape(16, 16)
    M = M + M.T
    want = sum(M[a - 1, b - 1] for a, b in MARRIAGES)
    s.ns["M"], s.ns["L"] = M, M.tolist()
    for code in ('ergm("edges + edgecov(M)")', 'ergm("edges + edgecov(L)")', "ergm(edges + edgecov(M))",
                 "ergm(edges + edgecov(L))"):
        f = ev(s, code)
        assert f.parts[0][1].stats()[1] == want, code
    assert list(ev(s, 'ergm("edges + edgecov(M)")').coef) == ["edges", "edgecov.M"]
    s.ns["W"] = np.ones((3, 3))
    assert not s.run('ergm("edges + edgecov(W)")') and "16 x 16" in s.rec.of("error")[-1]["text"]
