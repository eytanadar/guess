"""rewired_arcs samples uniformly among the graphs with the same degrees (in- and out-degrees
when directed), as sequential edge swapping does."""
import itertools
from collections import Counter

import networkx as nx
import numpy as np
import pytest

from guess.snapgenerators import rmat_edges
from guess.structure import rewired_arcs


def same_degrees(n, A, directed):
    """Every simple graph (as a sorted tuple of arcs / sorted pairs) with A's degrees."""
    if directed:
        pairs = [(a, b) for a in range(n) for b in range(n) if a != b]
        cols = (A[:, 0], A[:, 1])
    else:
        pairs = list(itertools.combinations(range(n), 2))
        cols = (A.ravel(),)
    want = [np.bincount(c, minlength=n) for c in cols]
    out = []
    for s in itertools.combinations(pairs, len(A)):
        S = np.array(s)
        got = [np.bincount(S[:, 0], minlength=n), np.bincount(S[:, 1], minlength=n)] if directed \
            else [np.bincount(S.ravel(), minlength=n)]
        if all((g == w).all() for g, w in zip(got, want)):
            out.append(s)
    return out


@pytest.mark.parametrize("n, E, directed, draws, limit", [
    (6, [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (3, 5)], False, 3000, 26.1),     # chi2 df 8, p 0.001
    (5, [(0, 1), (1, 2), (2, 0), (0, 3), (3, 4), (4, 0), (1, 3)], True, 8000, 90.6),  # df 52
])
def test_uniform_over_graphs_with_the_degrees(n, E, directed, draws, limit):
    A = np.array(E, np.int64)
    target = same_degrees(n, A, directed)
    rng = np.random.default_rng(1)
    seen = Counter()
    for _ in range(draws):
        B = rewired_arcs(n, A, rng, rounds=20, undirected=not directed)
        seen[tuple(sorted(map(tuple, (B if directed else np.sort(B, 1)).tolist())))] += 1
    assert set(seen) <= set(target)
    f = np.array([seen[t] for t in target], float)
    expect = draws / len(target)
    assert ((f - expect) ** 2 / expect).sum() < limit


@pytest.mark.parametrize("directed", [False, True])
def test_degrees_kept_no_loops_or_repeats(directed):
    n = 200
    A = np.array(rmat_edges(n, 800, [0.57, 0.19, 0.19, 0.05], directed, np.random.default_rng(0)), np.int64)
    B = rewired_arcs(n, A, np.random.default_rng(3), undirected=not directed)
    if directed:
        assert (np.bincount(B[:, 0], minlength=n) == np.bincount(A[:, 0], minlength=n)).all()
        assert (np.bincount(B[:, 1], minlength=n) == np.bincount(A[:, 1], minlength=n)).all()
        keys = B[:, 0] * n + B[:, 1]
    else:
        assert (np.bincount(B.ravel(), minlength=n) == np.bincount(A.ravel(), minlength=n)).all()
        keys = np.minimum(B[:, 0], B[:, 1]) * n + np.maximum(B[:, 0], B[:, 1])
    assert not (B[:, 0] == B[:, 1]).any() and len(np.unique(keys)) == len(B)
    assert (B != A).any()


def test_assortativity_matches_double_edge_swap():
    n = 150
    E = rmat_edges(n, 450, [0.57, 0.19, 0.19, 0.05], False, np.random.default_rng(0))
    A = np.array(E, np.int64)

    def r(edges):
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(edges)
        return nx.degree_assortativity_coefficient(G)
    ours = [r(rewired_arcs(n, A, np.random.default_rng(t), undirected=True).tolist()) for t in range(30)]
    ref = []
    for t in range(30):
        G = nx.Graph(E)
        nx.double_edge_swap(G, nswap=10 * len(E), max_tries=10 ** 7, seed=t)
        ref.append(nx.degree_assortativity_coefficient(G))
    assert abs(np.mean(ours) - np.mean(ref)) < 3 * np.hypot(np.std(ours), np.std(ref)) / np.sqrt(30)
