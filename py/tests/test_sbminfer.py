"""sbminfer.py: Peixoto's description length and its merge search, the nested SBM, posterior
sampling of partitions (checked against exact enumeration) and SBM link prediction."""
import collections
import math
import random

import networkx as nx
import numpy as np
import pytest

from guess import Session, sbminfer as S
from tests.test_gython import Recorder, ev


@pytest.fixture
def s():
    rec = Recorder()
    sess = Session(rec)
    sess.rec = rec
    return sess


def run(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")


def adjacency(G):
    ix = {v: i for i, v in enumerate(G)}
    return [{ix[u]: 1 for u in G[v] if u != v} for v in G]


def exact_lnq(m, n):
    q = [[1] + [0] * m for _ in range(n + 1)]          # q[j][x]: partitions of x into parts of size <= j
    for j in range(1, n + 1):
        for x in range(m + 1):
            q[j][x] = q[j - 1][x] + (q[j][x - j] if x >= j else 0)
    return math.log(q[n][m])


def test_lnq_exact_table_and_szekeres_approximation():
    assert S.lnq(40, 7) == pytest.approx(exact_lnq(40, 7), abs=1e-9)
    assert S.lnq(1500, 30) == pytest.approx(exact_lnq(1500, 30), abs=0.05)      # Szekeres above 1000


@pytest.mark.parametrize("kind", ["dc", "ndc", "multi"])
def test_move_and_merge_changes_match_recomputing(kind):
    rng = random.Random(1)
    adj = adjacency(nx.karate_club_graph())
    loops = None
    if kind == "multi":                                  # a block multigraph: repeated ties, self-loops
        adj = [{j: 1 + (i + j) % 3 for j in a} for i, a in enumerate(adj)]
        loops = [i % 3 for i in range(len(adj))]
    for _ in range(20):
        b = [rng.randrange(4) for _ in adj]
        st = S.State(adj, b, kind, loops)
        S0 = st.entropy()
        i, t = rng.randrange(len(adj)), rng.randrange(5)
        cnt = st.counts(i)
        d = st.delta(i, t, cnt)
        st.move(i, t, cnt)
        assert st.entropy() - S0 == pytest.approx(d, abs=1e-6)
        assert S.State(adj, st.b, kind, loops).entropy() == pytest.approx(st.entropy(), abs=1e-6)
        r, t = rng.sample(st.groups(), 2)
        merged = S.State(adj, [t if x == r else x for x in st.b], kind, loops)
        assert merged.entropy() - st.entropy() == pytest.approx(st.merge_delta(r, t), abs=1e-6)


def test_sbm_clusters_count_none_karate_and_planted(s):
    # graph-tool: minimize_blockmodel_dl(karate, deg_corr=True) -> B = 1, entropy() 222.89
    run(s, "makeSample('karate')")
    r = ev(s, "sbmClusters(count=None)")
    assert len(r) == 1 and r.dl == pytest.approx(222.8901, abs=1e-3)
    run(s, "makeBlockModel([50, 50, 50], 0.15, 0.01, seed=1)")
    run(s, "sbmClusters(count=None, degreeCorrected=false)")
    assert ev(s, "compareClusters(sbm_class, block)") == pytest.approx(1.0)


def test_sbm_hierarchy_finds_groups_of_groups(s):
    # six groups of 50 in two super-groups (the course's graph-tool example: levels [6, 2, 1])
    run(s, "M = [[0.25 if r == c else (0.03 if r // 3 == c // 3 else 0.005) for c in range(6)] for r in range(6)]\n"
           "makeBlockModel([50] * 6, M, seed=2)")
    r = ev(s, "sbmHierarchy()")
    assert r.levels == [6, 2, 1]
    assert r.dl == pytest.approx(sum(r.dls), abs=1e-3)
    assert ev(s, "compareClusters(sbm_level0, block)") == pytest.approx(1.0)
    assert ev(s, "len(set(n.sbm_level1 for n in g.nodes))") == 2
    assert ev(s, "all((a.block // 3 == b.block // 3) == (a.sbm_level1 == b.sbm_level1) "
                 "for a in g.nodes for b in g.nodes)")


def partitions(n):
    if n == 0:
        yield []
        return
    for p in partitions(n - 1):
        for k in range(max(p, default=-1) + 2):
            yield p + [k]


def test_posterior_sampler_matches_exact_enumeration():
    G = nx.Graph([(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (4, 5), (4, 6), (4, 7), (5, 6), (5, 7), (6, 7),
                  (3, 4), (0, 5)])
    adj = adjacency(G)
    exact = collections.Counter()
    for p in partitions(len(adj)):
        exact[max(p) + 1] += math.exp(-S.State(adj, p, "ndc").entropy())
    total = sum(exact.values())
    st = S.State(adj, [0] * len(adj), "ndc")
    _M, Bs, _S = S.sample(st, random.Random(3), sweeps=6000, every=2, burnin=200)
    for B in (1, 2):
        assert Bs.count(B) / len(Bs) == pytest.approx(exact[B] / total, abs=0.02)


def test_sbm_posterior_on_karate(s):
    run(s, "makeSample('karate')")
    r = ev(s, "sbmPosterior(sweeps=600, every=10, burnin=200)")
    assert sum(r.B.values()) == pytest.approx(1.0)
    assert all(sum(p) == pytest.approx(1.0) for p in r.marginals.values())
    assert min(r.dls) >= 222.89 - 1e-3 and r.entropy >= 0
    assert ev(s, "min(n.sbm_class_p for n in g.nodes)") > 0


def test_sbm_edge_scores_match_recomputing():
    adj = adjacency(nx.karate_club_graph())
    rng = random.Random(0)
    for kind in ("dc", "ndc"):
        b = [rng.randrange(3) for _ in adj]
        st = S.State(adj, b, kind)
        sc = S.edge_scores(st)
        for u, v in [(0, 9), (4, 5), (11, 12), (16, 33), (24, 26), (9, 14)]:
            if v in adj[u]:
                continue
            more = [dict(a) for a in adj]
            more[u][v] = more[v][u] = 1
            assert -sc[u, v] == pytest.approx(S.State(more, b, kind).entropy() - st.entropy(), abs=1e-9)


def test_sbm_link_prediction(s):
    run(s, "makeSample('karate')")
    r = ev(s, "evaluateLinks(method='sbm', hide=0.2, seed=2, show=false)")
    assert r["auc"] > 0.65
    top = ev(s, "predictLinks(3, method='sbm', show=false)")
    assert len(top) == 3 and top[0][2] >= top[2][2]
    assert np.isfinite(top[0][2])
