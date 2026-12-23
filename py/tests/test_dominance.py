"""dominance, rankIntervals: neighbourhood inclusion and the rankings it allows."""
import itertools
import random

import numpy as np
import pytest

from guess.dominance import exact_ranks, inclusion, sample_ranks
from tests.test_twomode import _edges, _s, val


def _graph(pairs, extra=()):
    s = _s()
    for n in extra:
        s.run(f"addNode({n!r})")
    _edges(s, pairs)
    return s


def _f(s, field):
    return {n._name: getattr(n, field) for n in s.graph._nodes_list()}


def test_star():
    s = _graph([("c", x) for x in "abde"])
    rows = val(s, "dominance()").value
    assert [(r["node"]._name, r["dominates"], r["ties"]) for r in rows] == [("c", 4, 0)]
    assert _f(s, "dominates") == {"c": 4, "a": 0, "b": 0, "d": 0, "e": 0}
    assert _f(s, "dominated_by") == {"c": 0, "a": 1, "b": 1, "d": 1, "e": 1}
    s.run("rankIntervals()")
    assert _f(s, "rank_best")["a"] == 2 and _f(s, "rank_worst")["a"] == 5 and _f(s, "rank_worst")["c"] == 1
    assert _f(s, "rank_expected")["a"] == pytest.approx(3.5, abs=0.15)   # leaves are tied: 2..5 evenly


def test_path_and_threshold():
    s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    s.run("dominance()")
    # a < b, c and e < c, d (a leaf's one neighbour is in their closed neighbourhoods); b, c, d incomparable
    assert _f(s, "dominates") == {"a": 0, "b": 1, "c": 2, "d": 1, "e": 0}
    # threshold graph: add dominating vertices one by one (x isolated, y dominating, z isolated, w dominating)
    t = _graph([("y", "x"), ("w", "x"), ("w", "y"), ("w", "z")])
    t.run("dominance()")
    assert any("threshold graph" in m.get("text", "") for m in t.emit.msgs)
    _, D = inclusion(t.graph)
    assert np.triu(D | D.T, 1).sum() == 6                      # every pair ordered
    t.run("rankIntervals(expected=False)")
    # x and y have the same neighbours: tied, so either can be 2nd
    assert _f(t, "rank_best") == {"w": 1, "y": 2, "x": 2, "z": 4}
    assert _f(t, "rank_worst") == {"w": 1, "y": 3, "x": 3, "z": 4}


def test_directed_rejected():
    s = _graph([])
    _edges(s, [("a", "b")], directed=True)
    assert not s.run("dominance()")


def test_expected_ranks_match_enumeration():
    s = _graph([("a", "b"), ("b", "c"), ("c", "d"), ("b", "e"), ("e", "f")])
    _, D = inclusion(s.graph)
    S = D & ~D.T
    n = len(S)
    exts = [p for p in itertools.permutations(range(n))
            if all(not S[p[i], p[j]] for i in range(n) for j in range(i + 1, n))]  # no node above one it is below
    exact = np.zeros(n)
    for p in exts:
        for r, k in enumerate(p):
            exact[k] += r + 1
    exact /= len(exts)
    assert exact_ranks(S) == pytest.approx(exact)
    assert sample_ranks(S, 4000, 1) == pytest.approx(exact, abs=0.15)


@pytest.mark.parametrize("seed", range(5))
def test_indices_respect_inclusion(seed):
    rnd = random.Random(seed)
    names = [f"n{i}" for i in range(25)]
    pairs = {tuple(sorted(p)) for p in itertools.combinations(names, 2) if rnd.random() < 0.12}
    pairs |= {(names[i], names[i + 1]) for i in range(24) if rnd.random() < 0.5}
    s = _graph(sorted(pairs), extra=names)
    nodes, D = inclusion(s.graph)
    assert D.sum() > 0
    for measure in ("degree", "closeness", "betweenness"):
        v = [getattr(x, measure) or 0 for x in nodes]
        for u, w in zip(*np.nonzero(D)):
            assert v[u] <= v[w] + 1e-9, (measure, nodes[u]._name, nodes[w]._name)


def test_expected_ranks_keep_ties_together():
    # x, y share neighbours, so every index scores them alike: nothing ranks between
    # them (netrankr's exact_rank_prob works on these classes too)
    s = _graph([("h", "x"), ("h", "y"), ("h", "w"), ("w", "z"), ("z", "v"), ("v", "u")])
    nodes, D = inclusion(s.graph)
    S, eq = D & ~D.T, D & D.T
    n = len(nodes)
    total, count = np.zeros(n), 0
    for p in itertools.permutations(range(n)):
        pos = {k: r for r, k in enumerate(p)}
        if any(S[p[i], p[j]] for i in range(n) for j in range(i + 1, n)):
            continue
        if any(eq[a, b] and abs(pos[a] - pos[b]) > 1 for a in range(n) for b in range(n)):   # classes of 2 here
            continue
        total += [pos[k] + 1 for k in range(n)]
        count += 1
    s.run("rankIntervals()")
    got = [x.rank_expected for x in nodes]
    assert got == pytest.approx(total / count, abs=0.006)
    import guess.dominance as dm
    old, dm.EXACT = dm.EXACT, 0                                   # force the sampler
    try:
        s.run("rankIntervals(samples=4000, seed=1)")
    finally:
        dm.EXACT = old
    assert [x.rank_expected for x in nodes] == pytest.approx(total / count, abs=0.2)
