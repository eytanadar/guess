"""simRank and biRank against brute-force versions of the papers' definitions."""
import numpy as np
import pytest

from guess.simrank import birank_scores
from tests.test_twomode import _edges, _kind, _s, val


def naive_simrank(inn, names, C, k):
    """Jeh and Widom's pairwise iteration, written out."""
    s = {(a, b): float(a == b) for a in names for b in names}
    for _ in range(k):
        t = {}
        for a in names:
            for b in names:
                if a == b:
                    t[a, b] = 1.0
                elif inn[a] and inn[b]:
                    t[a, b] = C / (len(inn[a]) * len(inn[b])) * sum(s[i, j] for i in inn[a] for j in inn[b])
                else:
                    t[a, b] = 0.0
        s = t
    return s


def test_simrank_matches_pairwise_definition_directed():
    s = _s()
    pairs = [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("d", "a"), ("c", "e")]
    _edges(s, pairs, directed=True)
    names = ["a", "b", "c", "d", "e"]
    inn = {n: [x for x, y in pairs if y == n] for n in names}
    ref = naive_simrank(inn, names, 0.8, 10)
    rows = val(s, "simRank(b)").value
    assert [r["node"].name for r in rows][0] in ("c", "e")
    for n in names:
        want = 0.0 if n == "b" else ref["b", n]
        assert val(s, f"{n}.simrank") == pytest.approx(want, abs=1e-12)
    # b and c and e all have the single in-neighbour a: similarity is exactly C
    assert val(s, "c.simrank") == pytest.approx(0.8)
    top = val(s, "simRank(count=3)").value
    assert all(r["simrank"] == pytest.approx(round(ref[r["node1"].name, r["node2"].name], 4)) for r in top)
    assert top[0]["simrank"] == max(round(v, 4) for (a, b), v in ref.items() if a != b)


def test_simrank_undirected_and_errors():
    s = _s()
    _edges(s, [("a", "b"), ("b", "c"), ("c", "d")])
    names = ["a", "b", "c", "d"]
    inn = {"a": ["b"], "b": ["a", "c"], "c": ["b", "d"], "d": ["c"]}
    ref = naive_simrank(inn, names, 0.6, 7)
    s.run("simRank(a, decay=0.6, iterations=7, name='sr')")
    assert val(s, "c.sr") == pytest.approx(ref["a", "c"])
    assert val(s, "d.sr") == pytest.approx(ref["a", "d"])
    assert not s.run("simRank(a, decay=1.5)")


def _bipartite(s, edges):
    _edges(s, edges)
    _kind(s, {"u": sorted({a for a, _ in edges}), "p": sorted({b for _, b in edges})})


def test_birank_matches_linear_solve():
    s = _s()
    edges = [("u1", "p1"), ("u1", "p2"), ("u2", "p2"), ("u3", "p2"), ("u3", "p3"), ("u4", "p3")]
    _bipartite(s, edges)
    rows = val(s, "biRank(kind, alpha=0.7, beta=0.9)").value
    U, P = ["u1", "u2", "u3", "u4"], ["p1", "p2", "p3"]
    M = np.array([[float((a, b) in edges) for b in P] for a in U])
    S = M / np.sqrt(M.sum(1))[:, None] / np.sqrt(M.sum(0))[None, :]
    u0, p0 = np.full(4, 0.25), np.full(3, 1 / 3)
    # u = 0.7 S p + 0.3 u0;  p = 0.9 S'u + 0.1 p0
    A = np.block([[np.eye(4), -0.7 * S], [-0.9 * S.T, np.eye(3)]])
    x = np.linalg.solve(A, np.concatenate([0.3 * u0, 0.1 * p0]))
    for name, want in zip(U + P, x):
        assert val(s, f"{name}.birank") == pytest.approx(want, abs=1e-9)
    assert rows[0]["node"].name == U[int(np.argmax(x[:4]))]
    assert {r["kind"] for r in rows} == {"u", "p"}
    # personalised to u4: its own event p3 outranks p1
    s.run("biRank(kind, query=u4)")
    assert val(s, "p3.birank") > val(s, "p1.birank")


def test_birank_regular_graph_is_uniform():
    # 6 rows of degree 2, 4 columns of degree 3
    M = np.zeros((6, 4))
    for i in range(6):
        M[i, i % 4] = M[i, (i + 1 + i // 4) % 4] = 1
    assert (M.sum(1) == 2).all() and (M.sum(0) == 3).all()
    u, p = birank_scores(M)
    assert np.ptp(u) < 1e-12 and np.ptp(p) < 1e-12


def test_birank_needs_two_kinds():
    s = _s()
    _edges(s, [("a", "b")])
    assert not s.run("biRank(kind)")
