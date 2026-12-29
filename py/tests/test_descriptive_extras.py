"""R4SNA descriptive extras: rank probabilities, census by attribute, core-periphery
methods, blockmodel size limits, Opsahl's two-mode clustering, pca. Reference numbers
from R (netrankr, netUtils, tnet, blockmodeling) where noted."""
import itertools
import random
from collections import Counter

import numpy as np
import pytest

from guess.dominance import inclusion
from tests.test_twomode import _edges, _s, val


def test_rank_probabilities():
    # R: g <- make_graph(~a-b-c-d, a-c, e-a); exact_rank_prob(neighborhood_inclusion(g))$rank.prob
    # (rank 5 = top there): a, c 0.5/0.5 at the top two places, b fixed third, d, e the bottom two
    s = _s()
    _edges(s, [("a", "b"), ("b", "c"), ("c", "d"), ("a", "c"), ("e", "a")])
    t = val(s, "rankProbabilities()")
    P = {r["node"]._name: [r[str(k)] for k in range(1, 6)] for r in t.value}
    assert P == {"a": [.5, .5, 0, 0, 0], "c": [.5, .5, 0, 0, 0], "b": [0, 0, 1, 0, 0],
                 "d": [0, 0, 0, .5, .5], "e": [0, 0, 0, .5, .5]}
    assert val(s, "a.rank_top") == 0.5 and val(s, "b.rank_expected") == 3


def test_rank_probabilities_with_ties_match_enumeration():
    s = _s()
    _edges(s, [("h", "x"), ("h", "y"), ("h", "w"), ("w", "z"), ("z", "v"), ("v", "u")])
    nodes, D = inclusion(s.graph)
    S, eq = D & ~D.T, D & D.T
    n = len(nodes)
    P, count = np.zeros((n, n)), 0
    for p in itertools.permutations(range(n)):            # p[0] is the top
        pos = {k: r for r, k in enumerate(p)}
        if any(S[p[i], p[j]] for i in range(n) for j in range(i + 1, n)):
            continue
        if any(eq[a, b] and abs(pos[a] - pos[b]) > 1 for a in range(n) for b in range(n)):
            continue
        for k in range(n):
            P[k, pos[k]] += 1
        count += 1
    rows = {r["node"]: r for r in val(s, "rankProbabilities()").value}
    for k, x in enumerate(nodes):
        assert [rows[x][str(r + 1)] for r in range(n)] == pytest.approx(P[k] / count, abs=0.001)


def test_dyad_census_by():
    s = _s()
    _edges(s, [("a", "b"), ("b", "a"), ("a", "c"), ("c", "d"), ("d", "c"), ("d", "e")], directed=True)
    s.run("addNodeField('grp', INT, 1)")
    s.run("d.grp = 2; e.grp = 2")
    rows = val(s, "dyadCensus(by=grp)").value
    assert rows == [{"from": 1, "to": 1, "asym_ab": 1, "asym_ba": None, "sym": 1, "null": 1},
                    {"from": 1, "to": 2, "asym_ab": 0, "asym_ba": 0, "sym": 1, "null": 5},
                    {"from": 2, "to": 2, "asym_ab": 1, "asym_ba": None, "sym": 0, "null": 0}]


def test_triad_census_by_adds_up():
    rnd = random.Random(3)
    s = _s()
    names = [f"v{i}" for i in range(14)]
    for x in names:
        s.run(f"addNode({x!r})")
    _edges(s, [(a, b) for a in names for b in names if a != b and rnd.random() < 0.2], directed=True)
    s.run("addNodeField('grp', INT, 1)")
    for x in names[::3]:
        s.run(f"{x}.grp = 2")
    by = val(s, "triadCensus(by=grp, show=False)")
    plain = val(s, "triadCensus(show=False)")
    per = Counter()
    for k, v in by.items():
        per[k[1:].split("-")[0]] += v
    assert dict(per) == plain
    assert len(by) == 104                                  # every class of two groups, as netUtils lists
    # one out-star from a group-2 node to two group-1 nodes: sender first
    t = _s()
    _edges(t, [("a", "b"), ("a", "c")], directed=True)
    t.run("addNodeField('grp', INT, 1)")
    t.run("a.grp = 2")
    got = {k: v for k, v in val(t, "triadCensus(by=grp, show=False)").items() if v}
    assert got == {"T021D-211": 1}


def test_core_periphery_methods():
    # R netUtils on make_graph("Zachary"): rk1_dc 0.5363 (10 core), rk1_ec 0.5432 (9), GA 0.5432 (9)
    s = _s("makeSample('karate')")
    assert (val(s, "corePeriphery(method='degree').size"), val(s, "core.fit")) == (10, 0.5363)
    assert (val(s, "corePeriphery(method='eigenvector').size"), val(s, "core.fit")) == (9, 0.5432)
    assert (val(s, "corePeriphery(method='search').size"), val(s, "core.fit")) == (9, 0.5432)
    assert sorted(n._id for n in s.graph._nodes_list() if n.core) == [0, 1, 2, 3, 8, 13, 31, 32, 33]


def test_blockmodel_size_limits():
    s = _s()
    groups = [[f"a{i}" for i in range(5)], [f"b{i}" for i in range(5)], ["c0", "c1"]]
    _edges(s, [(x, y) for grp in groups for x, y in itertools.combinations(grp, 2)] + [("a0", "c0")])
    nodes = s.graph._nodes_list()
    idx = {x: i for i, x in enumerate(nodes)}
    A = np.zeros((12, 12))
    for e in s.graph._edges_list():
        A[idx[e._n1], idx[e._n2]] = A[idx[e._n2], idx[e._n1]] = 1

    def err(part):                                        # structural: each block nul or com
        tot = 0
        for p in part:
            for q in part:
                ties = A[np.ix_(p, q)].sum()
                cells = len(p) * len(q) - (len(p) if p is q else 0)
                tot += min(ties, cells - ties)
        return tot / 2
    best = min(err([list(c), [i for i in range(12) if i not in c]]) for c in itertools.combinations(range(12), 6))
    b = val(s, "blockmodel(2, minSize=6, maxSize=6, restarts=20)")
    assert b.sizes == [6, 6] and b.error == best
    b = val(s, "blockmodel(3, minSize=3, restarts=10)")
    assert min(b.sizes) >= 3
    assert not s.run("blockmodel(3, minSize=5)")


def test_opsahl_two_mode_clustering():
    # R tnet on southern_women: clustering_tm 0.7718968 (women), 0.8187362 (events);
    # clustering_local_tm EVELYN 0.7667, CHARLOTTE 1, DOROTHY 0.5407; event 3/2 0.9487
    s = _s("makeSample('davis')")
    st = val(s, "twoModeStats(bipartite)")
    assert (st["clusteringOpsahlU"], st["clusteringOpsahlV"]) == (0.7719, 0.8187)
    s.run("twoModeCentrality(bipartite, 'opsahl')")
    loc = {n._name.split()[0]: n.bi_opsahl for n in s.graph._nodes_list()}
    assert loc["Evelyn"] == pytest.approx(0.7667, abs=1e-4) and loc["Charlotte"] == 1
    assert loc["Dorothy"] == pytest.approx(0.5407, abs=1e-4)


def test_pca():
    s = _s()
    rows = [[1, 2, 0], [2, 4, 1], [3, 6, 0], [4, 8, 1]]
    r = val(s, f"pca({rows}, center=False)")
    assert r["d"] == pytest.approx(np.linalg.svd(np.array(rows, float), compute_uv=False), abs=1e-6)
    r = val(s, "pca({'x': {'a': 1, 'b': 2}, 'y': {'a': 2, 'b': 4}, 'z': {'a': 3, 'b': 6}}, dims=1)")
    assert r["explained"][0] == pytest.approx(1) and set(r["scores"]) == {"x", "y", "z"}
    assert r["loadings"]["b"][0] == pytest.approx(2 / 5 ** .5, abs=1e-6)
    s.run("makeSample('karate')")
    r = val(s, "pca([degree, betweenness], scale=True)")
    assert r["explained"][0] > 0.9 and val(s, "n0.pc1") > 0       # the hub scores high on both
