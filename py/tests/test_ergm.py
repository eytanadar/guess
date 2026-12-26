import math

import numpy as np
import pytest

from guess.ergm import Problem, esp, mple, parse
from tests.test_small_batch import _s, ev

# Padgett's Florentine marriage network (16 families, wealth in thousands of lira)
FAMILIES = [("Acciaiuoli", 10), ("Albizzi", 36), ("Barbadori", 55), ("Bischeri", 44), ("Castellani", 20),
            ("Ginori", 32), ("Guadagni", 8), ("Lamberteschi", 42), ("Medici", 103), ("Pazzi", 48),
            ("Peruzzi", 49), ("Pucci", 3), ("Ridolfi", 27), ("Salviati", 10), ("Strozzi", 146), ("Tornabuoni", 48)]
MARRIAGES = [(1, 9), (2, 6), (2, 7), (2, 9), (3, 5), (3, 9), (4, 7), (4, 11), (4, 15), (5, 11), (5, 15), (7, 8),
             (7, 16), (9, 13), (9, 14), (9, 16), (10, 14), (11, 15), (13, 15), (13, 16)]


def florentine(s):
    code = ["g.clear()", "addNodeField('wealth', INTEGER, 0)"]
    code += [f"addNode({nm!r}, wealth={w})" for nm, w in FAMILIES]
    code += [f"addEdge({FAMILIES[a - 1][0]!r}, {FAMILIES[b - 1][0]!r})" for a, b in MARRIAGES]
    assert s.run("\n".join(code)), s.rec.of("error")


class _F:
    def __init__(self, vals):
        self.vals = vals

    def get(self, n):
        return self.vals[n]


class _G:
    def __init__(self, n, rng):
        self.node_schema = {"x": _F(dict(enumerate(rng.normal(size=n)))),
                            "c": _F(dict(enumerate(rng.integers(3, size=n).tolist())))}


@pytest.mark.parametrize("directed", [False, True])
def test_every_term_agrees_with_itself(directed):
    """The vectorized change statistics (MPLE) equal the one-dyad ones (simulation),
    and the statistics are the sum of the changes."""
    rng = np.random.default_rng(1)
    n = 14
    A = (rng.random((n, n)) < 0.25).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1)
        A = A + A.T
    common = "edges + nodematch(c) + nodecov(x) + absdiff(x) + nodefactor(c) + triangle"
    extra = (" + mutual + ttriple + ctriple + istar(2) + ostar(3) + gwidegree(0.7) + gwodegree(0.3)"
             " + nodeicov(x) + nodeocov(x) + sender + receiver") if directed else \
        " + kstar(2) + kstar(3) + gwesp(0.5) + gwesp(1.2) + gwdegree(0.4) + degree(2) + isolates"
    p = Problem(A, np.ones_like(A, bool), parse(common + extra, _G(n, rng), list(range(n)), directed), directed)
    D = p.change_all(A)
    for i in range(n):
        for j in range(n):
            if not p.free[i, j]:
                continue
            B = A.copy()
            B[i, j] = 0
            if not directed:
                B[j, i] = 0
            assert np.allclose(D[i, j], p.change_one(B, i, j)), (i, j)


def test_statistics_and_mple_match_statnet():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + nodecov(wealth)")')              # dyad-independent: MPLE = MLE
    assert f.coef == pytest.approx({"edges": -2.594929, "nodecov.wealth": 0.010546}, abs=1e-6)
    assert f.aic is not None and "maximum likelihood" in f.method
    g = s.graph
    nodes = g._nodes_list()
    from guess.ergm import _adjacency
    A = _adjacency(nodes, [(e._n1, e._n2, False) for e in g._edges_list()], False)
    p = Problem(A, np.ones_like(A, bool), parse("edges + triangle + gwesp(0.25)", g, nodes, False), False)
    st = p.stats()
    assert st[:2].tolist() == [20, 3]
    a, r = 0.25, 1 - math.exp(-0.25)                          # GWESP from its definition
    assert st[2] == pytest.approx(math.exp(a) * sum(1 - r ** k for k in esp(A)))
    th, *_ = mple([p])
    assert np.all(np.isfinite(th))


def test_mcmc_mle_reaches_the_observed_statistics():
    s = _s()
    florentine(s)
    f = ev(s, 'ergm("edges + triangle", seed=1)')
    assert "MCMC" in f.method and not f.notes
    # statnet's tutorial: edges about -1.68, triangle about 0.16 (MCMC error ~0.05)
    assert f.coef["edges"] == pytest.approx(-1.68, abs=0.15)
    assert f.coef["triangle"] == pytest.approx(0.16, abs=0.3)
    assert f.se["edges"] == pytest.approx(0.36, abs=0.08)
    mp = ev(s, 'ergm("edges + triangle", estimate="MPLE")')
    assert "MPLE" in mp.method and mp.notes


def test_gof_and_simulate():
    s = _s()
    florentine(s)
    assert s.run('f = ergm("edges + nodecov(wealth)")\nt = ergmGOF(f, samples=20)'), s.rec.of("error")
    rows = ev(s, "t.value if hasattr(t, 'value') else t")
    assert any(r["statistic"].startswith("degree") for r in rows) and any(r["statistic"].startswith("esp") for r in rows)
    before = ev(s, "sorted((e.node1.name, e.node2.name) for e in g.edges)")
    assert s.run("simulateERGM(f, seed=3)"), s.rec.of("error")
    assert ev(s, "sorted((e.node1.name, e.node2.name) for e in g.edges)") != before
    assert s.run("undo()") and ev(s, "sorted((e.node1.name, e.node2.name) for e in g.edges)") == before


def test_tergm_matches_the_closed_form():
    """With edges only, formation and persistence are logits of simple shares
    (as in tergm's own tests)."""
    s = _s()
    rng = np.random.default_rng(4)
    n = 12
    waves = []
    A = np.triu((rng.random((n, n)) < 0.2).astype(int), 1)
    for _ in range(3):
        waves.append({(i, j) for i, j in zip(*np.nonzero(A))})
        keep = rng.random((n, n)) < 0.7
        new = np.triu(rng.random((n, n)) < 0.1, 1)
        A = np.triu(np.where(A == 1, keep, new).astype(int), 1)
    code = ["g.clear()", f"ns = [addNode('m' + str(i)) for i in range({n})]"]
    for k, w in enumerate(waves):
        code.append("remove(list(g.edges))")
        code += [f"addEdge(ns[{i}], ns[{j}])" for i, j in sorted(w)]
        code.append(f"saveState('w{k}')")
    assert s.run("\n".join(code)), s.rec.of("error")
    assert s.run('f = tergm("edges", "edges", ["w0", "w1", "w2"])'), s.rec.of("error")
    f = ev(s, "f")
    dy = n * (n - 1) // 2
    new = len(waves[1] - waves[0]) + len(waves[2] - waves[1])
    kept = len(waves[0] & waves[1]) + len(waves[1] & waves[2])
    logit = lambda q: math.log(q / (1 - q))               # noqa: E731
    assert f.coef["Form~edges"] == pytest.approx(logit(new / (2 * dy - len(waves[0]) - len(waves[1]))), abs=1e-6)
    assert f.coef["Persist~edges"] == pytest.approx(logit(kept / (len(waves[0]) + len(waves[1]))), abs=1e-6)
    assert s.run("loadState('w2')\nsimulateERGM(f)"), s.rec.of("error")


def test_bad_formulas_explain_themselves():
    s = _s()
    florentine(s)
    for bad, says in [("edges + wombat", "unknown term"), ("edges - triangle", "joined with +"),
                      ("mutual", "directed networks"), ("nodecov(nosuch)", "no node field"),
                      ("gwesp(0)", "above 0"), ("", "formula")]:
        assert not s.run(f"ergm({bad!r})")
        assert says in s.rec.of("error")[-1]["text"], (bad, s.rec.of("error")[-1]["text"])


def test_gof_distances_igraph_matches_numpy(monkeypatch):
    from guess import ergm, igr
    rng = np.random.default_rng(3)
    nets = [(rng.random((n, n)) < p).astype(float) * (1 - np.eye(n)) for n, p in [(0, 0), (1, 0), (12, .15), (25, .06)]]
    nets += [np.maximum(A, A.T) for A in nets]
    fast = [ergm.distances(A) for A in nets]
    monkeypatch.setattr(igr, "ENABLED", [False])
    assert fast == [ergm.distances(A) for A in nets]
