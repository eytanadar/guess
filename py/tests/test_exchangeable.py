import math

import numpy as np
import pytest

from guess.exchangeable import fit_hollywood, hollywood_loglik, hollywood_sequence
from tests.test_small_batch import _s, ev


def test_likelihood_matches_book_example_9_1():
    """Crane (2018) Example 9.1: (1,2), (3,1), (2,1), (2,4), step by step by eq. 9.12."""
    for a, t in [(0.3, 1.5), (0.5, 0.2), (0.0, 2.0), (0.4, -0.2)]:
        p = (1 * (t + a) / (t + 1)) * ((t + 2 * a) / (t + 2) * (1 - a) / (t + 3)) \
            * ((1 - a) / (t + 4) * (2 - a) / (t + 5)) * ((2 - a) / (t + 6) * (t + 3 * a) / (t + 7))
        # 4 vertices, 4 edges, degrees 3, 3, 1, 1
        assert hollywood_loglik(a, t, 4, 4, {1: 2, 3: 2}) == pytest.approx(math.log(p), rel=1e-12)


def test_fit_recovers_alpha():
    seq = hollywood_sequence(20000, 0.6, 2.0, seed=3)
    deg = {}
    for s, t in seq:
        deg[s] = deg.get(s, 0) + 1
        deg[t] = deg.get(t, 0) + 1
    counts = {}
    for k in deg.values():
        counts[k] = counts.get(k, 0) + 1
    fit = fit_hollywood(len(deg), len(seq), counts)
    assert fit["alpha"] == pytest.approx(0.6, abs=0.03)
    assert fit["exponent"] == pytest.approx(1 + fit["alpha"])
    # one more edge: the chance of a new vertex, as in Crane section 9.7.4
    a, t, n, v = fit["alpha"], fit["theta"], len(seq), len(deg)
    p_old = (2 * n - v * a) / (t + 2 * n) * (2 * n + 1 - v * a) / (t + 2 * n + 1)
    p_new_s = (t + v * a) / (t + 2 * n)
    assert fit.predictNew(1) > p_new_s and fit.predictNew(1) < 2 * (1 - p_old) + 1e-9


def test_make_and_fit_hollywood_commands():
    s = _s()
    ev(s, "makeHollywood(300, alpha=0.5, theta=1, layout=false)")
    es = s.graph._edges_list()
    assert len(es) == 300 and all(e._directed for e in es)
    assert sorted(e.arrival for e in es) == list(range(1, 301))
    fit = ev(s, "fitHollywood()")
    assert 0 <= fit["alpha"] < 1 and fit["edges"] == 300
    assert ev(s, "fitHollywood(arrival <= 100)")["edges"] == 100
    assert not s.run("makeHollywood(10, alpha=1.2)")
    assert not s.run("makeHollywood(10, alpha=0.5, theta=-0.6)")


def test_graphon_step_matrix_densities():
    s = _s()
    ev(s, "makeGraphon(400, [[0.5, 0.05], [0.05, 0.2]], layout=false)")
    g = s.graph
    u = {v: v.latent_u for v in g._nodes_list()}
    tally = np.zeros((2, 2))
    for e in g._edges_list():
        a, b = sorted([int(u[e._n1] >= 0.5), int(u[e._n2] >= 0.5)])
        tally[a, b] += 1
    n0 = sum(1 for x in u.values() if x < 0.5)
    n1 = len(u) - n0
    assert tally[0, 0] / (n0 * (n0 - 1) / 2) == pytest.approx(0.5, abs=0.03)
    assert tally[0, 1] / (n0 * n1) == pytest.approx(0.05, abs=0.01)
    assert tally[1, 1] / (n1 * (n1 - 1) / 2) == pytest.approx(0.2, abs=0.03)


def test_estimate_graphon_on_two_block_sbm():
    s = _s()
    # the dense block has the higher degrees, so it sorts last
    ev(s, "makeBlockModel([100, 100], [[0.1, 0.05], [0.05, 0.6]], layout=false)")
    W = ev(s, "estimateGraphon(k=2)")
    assert W[0][0] == pytest.approx(0.1, abs=0.03)
    assert W[0][1] == W[1][0] == pytest.approx(0.05, abs=0.02)
    assert W[1][1] == pytest.approx(0.6, abs=0.05)
    g = s.graph
    assert all(v.graphon_block == v.block for v in g._nodes_list())
    assert len(ev(s, "estimateGraphon(show=false)")) == 7          # round(sqrt(200) / 2)


def _directed10(s):
    rng = np.random.default_rng(4)
    code = ["g.clear()"] + [f"addNode('v{i}')" for i in range(10)]
    code += [f"addDirectedEdge('v{i}', 'v{j}')" for i in range(10) for j in range(10)
             if i != j and rng.random() < 0.45]
    assert s.run("\n".join(code)), s.rec.of("error")


def test_p1_terms():
    s = _s()
    _directed10(s)
    f = ev(s, 'ergm("edges + sender + receiver + mutual", estimate="MPLE")')
    names = list(f.coef)
    assert names[0] == "edges" and names[-1] == "mutual"
    assert names[1:10] == [f"sender.v{i}" for i in range(1, 10)]
    assert names[10:19] == [f"receiver.v{i}" for i in range(1, 10)]
    f = ev(s, 'ergm("edges + sender + receiver + mutual", samples=100, burnin=2000, interval=50)')
    assert "MCMC" in f.method and len(f.coef) == 20


def test_p1_terms_need_a_directed_graph():
    s = _s()
    s.run("makeBlockModel([5, 5], 0.5, 0.1, layout=false)")
    s.rec.clear()
    assert not s.run('ergm("edges + sender")')
    assert "directed" in str(s.rec.of("error"))
