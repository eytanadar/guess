"""CNET 5052 batch AB (docs/archive/CNET5052_PLAN.md): spectral commands. Graphs come from networkx's
deterministic generators; reference numbers from numpy / networkx as noted."""
import networkx as nx
import numpy as np
import pytest

from guess.mathtools import lanczos
from tests.test_small_batch import _s, ev


def load(G):
    s = _s()
    s.ns["fromNetworkX"](G)
    return s


def test_lanczos_finds_repeated_eigenvalues():
    # hypercube(7): Laplacian eigenvalues 2j with multiplicity C(7, j); three cycles: three zeros
    for G, k in ((nx.hypercube_graph(7), 12), (nx.disjoint_union_all([nx.cycle_graph(40)] * 3), 7)):
        L = np.diag([d for _, d in G.degree()]) - nx.to_numpy_array(G)
        vals, V = lanczos(lambda x: -L @ x, len(L), k)
        assert -vals == pytest.approx(np.linalg.eigvalsh(L)[:k], abs=1e-9)
        assert np.abs(L @ V + V * vals).max() < 1e-8


@pytest.mark.parametrize("matrix", ["laplacian", "normalized", "adjacency", "randomwalk", "lazy", "bethe"])
def test_spectrum_k_matches_the_full_spectrum(matrix):
    s = load(nx.circulant_graph(600, [1, 7, 40]))            # 600 > DENSE_MAX: the Lanczos path; pairs repeat
    assert ev(s, f'spectrum("{matrix}", k=6)') == pytest.approx(ev(s, f'spectrum("{matrix}")')[:6], abs=1e-9)


def test_random_walk_and_lazy_matrices():
    # Petersen (3-regular): A has 3, 1 (x5), -2 (x4); P = A/3, lazy (I + P)/2
    s = load(nx.petersen_graph())
    assert ev(s, 'spectrum("randomwalk")') == pytest.approx([1] + [1 / 3] * 5 + [-2 / 3] * 4)
    assert ev(s, 'spectrum("lazy")') == pytest.approx([1] + [2 / 3] * 5 + [1 / 6] * 4)
    s = load(nx.barbell_graph(5, 1))
    P = ev(s, 'laplacianMatrix("randomwalk")').values
    assert P.sum(1) == pytest.approx(np.ones(11))
    vals, vecs = ev(s, 'spectrum("randomwalk", vectors=true)')
    nodes = s.graph._nodes_list()
    v = np.array([vecs[1][n] for n in nodes])
    assert P @ v == pytest.approx(vals[1] * v)               # right eigenvectors of P
    L = ev(s, "laplacianMatrix()").values
    assert np.diag(L).tolist() == [n.degree for n in nodes]


def test_mixing_curve_ipr_and_conductance():
    # numpy: P = D^-1 A of barbell(10, 2), lazy (I + P)/2, p_t from node 0, TV = |p_t - d/2m|/2 -> .4403 at t=40
    s = load(nx.barbell_graph(10, 2))
    tv = ev(s, "mixingCurve(g.nodes[0])")
    assert len(tv) == 41 and tv[0] == pytest.approx(1 - 9 / 186) and tv[40] == pytest.approx(0.4403302, abs=1e-6)
    assert ev(s, 'spectrum("lazy", k=2)')[1] == pytest.approx(0.9965489, abs=1e-6)
    s = load(nx.petersen_graph())
    assert ev(s, 'inverseParticipationRatio(spectrum("adjacency", vectors=true)[1][0])') == pytest.approx(0.1)
    assert ev(s, "inverseParticipationRatio({g.nodes[0]: 2})") == 1
    s = _s()
    assert s.run('makeSample("karate")'), s.rec.of("error")
    # H = nx.Graph of the sample's edges (weight=weight); S = Officer members
    # nx.conductance(H, S) = 0.146667, nx.conductance(H, S, weight="weight") = 0.111111
    assert ev(s, 'conductance(club == "Officer")') == pytest.approx(0.1466667, abs=1e-6)
    assert ev(s, 'conductance(club == "Officer", weight=weight)') == pytest.approx(0.1111111, abs=1e-6)


def test_non_backtracking_matrix():
    s = load(nx.cycle_graph(5))
    B, pairs = ev(s, "nonBacktrackingMatrix()")
    assert B.shape == (10, 10) and len(pairs) == 10 and B.sum(1).tolist() == [1] * 10
    assert np.trace(np.linalg.matrix_power(B, 5)) == 10             # one closed walk each way from each of 5 starts
    s = load(nx.balanced_tree(2, 3))
    B, _ = ev(s, "nonBacktrackingMatrix()")
    assert not np.linalg.matrix_power(B, 6).any()                   # nilpotent on a tree


def test_spectral_and_bethe_hessian_clusters():
    s = load(nx.connected_caveman_graph(4, 8))
    caves = sorted(sorted(n.name for n in c) for c in ev(s, "spectralClusters(4)"))
    assert caves == sorted(sorted(f"n{i}" for i in range(c * 8, c * 8 + 8)) for c in range(4))
    out = ev(s, "betheHessianClusters()")
    assert sorted(sorted(n.name for n in c) for c in out) == caves      # four negative eigenvalues: four groups
    assert sum(1 for v in ev(s, 'spectrum("bethe")') if v < 0) == 4
