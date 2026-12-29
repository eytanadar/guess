"""CNET 5052 batch AD: block models. mixingMatrix counts like networkx (e_rs), makeBlockModel(edges=),
sbmScore, the "sbm"/"dcsbm" models of cugTest (posterior predictive checks) and directed modularity."""
from math import lgamma, log

import networkx as nx
import numpy as np
import pytest

from guess import Session, sbminfer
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


def fails(s, code, text):
    s.rec.clear()
    assert not s.run(code) and text in s.rec.of("error")[-1]["text"]


def load(s, G, tmp_path, directed=False):
    p = tmp_path / "e.csv"
    p.write_text("source,target\n" + "".join(f"n{a},n{b}\n" for a, b in G.edges()))
    run(s, f"makeFromCSV({str(p)!r}, directed={str(directed).lower()})")


def test_mixing_matrix_is_networkx_attribute_mixing_matrix(s):
    run(s, "makeSample('karate')")
    K = nx.karate_club_graph()
    # nx.attribute_mixing_dict(K, "club") == {'Mr. Hi': {'Mr. Hi': 70, 'Officer': 11}, 'Officer': {...: 11, ...: 64}}
    assert ev(s, "mixingMatrix(club, show=false)") == nx.attribute_mixing_dict(K, "club")
    e = ev(s, "mixingMatrix(club, show=false, normalized=true)")
    ref = nx.attribute_mixing_matrix(K, "club", mapping={"Mr. Hi": 0, "Officer": 1})
    assert [e[a][b] for a in ("Mr. Hi", "Officer") for b in ("Mr. Hi", "Officer")] == pytest.approx(ref.ravel().tolist())
    run(s, "mixingMatrix(club, normalized=true)")          # the table prints fractions


def test_microcanonical_block_model_has_exactly_the_block_edge_counts(s):
    E = [[40, 7, 0], [7, 12, 3], [0, 3, 2]]
    run(s, f"makeBlockModel([10, 6, 3], edges={E}, layout=false)\n__m = mixingMatrix(block, show=false)")
    m = s.ns["__m"]
    assert [[m.get(r, {}).get(c, 0) for c in range(3)] for r in range(3)] == E
    assert ev(s, "len(g.edges)") == 20 + 7 + 6 + 3 + 1
    assert ev(s, "len({frozenset((e.node1, e.node2)) for e in g.edges})") == 37      # simple: no repeats
    assert ev(s, "len([e for e in g.edges if e.node1 == e.node2])") == 0
    run(s, "makeBlockModel([3, 3], edges=[[6, 9], [9, 6]], layout=false)")         # every pair: complete
    assert ev(s, "len(g.edges)") == 15
    run(s, "makeBlockModel([10, 6, 3], edges=__m, layout=false)")                   # mixingMatrix's dict
    assert ev(s, "len(g.edges)") == 37
    fails(s, "makeBlockModel([3, 3], edges=[[5, 1], [1, 0]])", "even counts on the diagonal")
    fails(s, "makeBlockModel([3, 3], edges=[[2, 1], [0, 0]])", "symmetric")
    fails(s, "makeBlockModel([3, 3], edges=[[8, 0], [0, 0]])", "don't fit")
    fails(s, "makeBlockModel([3, 3], 0.1, edges=[[2, 0], [0, 0]])", "not both")
    fails(s, "makeBlockModel([3, 3])", "give p_out")


def course_scores(G, b):
    """The CNET 5052 notebook's (class 05, cell 215) plug-in log-likelihood and Beta(1, 1) log
    marginal of a canonical SBM, written out with lgamma."""
    B = max(b) + 1
    N = np.bincount(b, minlength=B)
    m = np.zeros((B, B))
    for u, v in G.edges():
        r, c = sorted((b[u], b[v]))
        m[r, c] += 1
    ll = lm = 0.0
    for r in range(B):
        for c in range(r, B):
            n = N[r] * (N[r] - 1) / 2 if r == c else N[r] * N[c]
            k = m[r, c]
            lm += lgamma(k + 1) + lgamma(n - k + 1) - lgamma(n + 2)
            if 0 < k < n:
                ll += k * log(k / n) + (n - k) * log(1 - k / n)
    return ll, lm


def test_sbm_score_of_given_partitions(s, tmp_path):
    # the course's graph (networkx 3.1: 229 edges) gives -583.68 / -579.11 and -593.94 / -608.23, as
    # sbmScore does on it; networkx's current generator draws a different graph, so recompute here
    G = nx.stochastic_block_model([30, 30], [[.25, .02], [.02, .25]], seed=1)
    load(s, G, tmp_path)
    run(s, "addNodeField('two', INTEGER, 0)\naddNodeField('four', INTEGER, 0)\n"
           "for v in g.nodes:\n    v.two = int(v.name[1:]) // 30\n    v.four = int(v.name[1:]) // 15")
    for f, size in (("two", 30), ("four", 15)):
        r = ev(s, f"sbmScore({f}, degreeCorrected=false)")
        ll, lm = course_scores(G, [i // size for i in range(60)])
        assert r["groups"] == 60 // size
        assert r["loglik"] == pytest.approx(ll, abs=1e-3) and r["marginal"] == pytest.approx(lm, abs=1e-3)
    two, four = ev(s, "sbmScore(two, degreeCorrected=false)"), ev(s, "sbmScore(four, degreeCorrected=false)")
    assert four["loglik"] > two["loglik"] and four["marginal"] < two["marginal"] and four["dl"] > two["dl"]

    run(s, "makeSample('karate')\naddNodeField('one', INTEGER, 0)")
    assert ev(s, "sbmScore(one)")["dl"] == pytest.approx(222.8901, abs=1e-4)             # graph-tool, B = 1
    K = nx.karate_club_graph()
    b = [int(K.nodes[v]["club"] == "Officer") for v in K]
    adj = [{u: 1 for u in K[v] if u != v} for v in K]
    for dc in (True, False):
        st = sbminfer.State(adj, b, "dc" if dc else "ndc")
        assert ev(s, f"sbmScore(club, degreeCorrected={str(dc).lower()})")["dl"] == pytest.approx(st.entropy(), abs=1e-4)
    fails(s, "addNodeField('some', INTEGER, None)\nsbmScore(some)", "needs a value")


def test_block_model_replicates_keep_block_edge_counts_and_degrees():
    G = nx.karate_club_graph()
    lab = [int(G.nodes[v]["club"] == "Officer") for v in G]
    E = list(G.edges())
    deg = np.bincount(np.array(E).ravel(), minlength=34)
    rng = np.random.default_rng(1)

    def counts(edges):
        M = np.zeros((2, 2), int)
        for a, b in edges:
            M[lab[a], lab[b]] += 1
            M[lab[b], lab[a]] += 1
        return M

    M0 = counts(E)
    for dc in (True, False):
        losses = []
        for _ in range(20):
            R = sbminfer.replicate_edges(E, lab, dc, rng)
            assert all(a != b for a, b in R) and len({tuple(x) for x in R}) == len(R)
            assert (counts(R) <= M0).all()                    # at most e_rs: only repeats and loops go
            if dc:
                assert (np.bincount(np.array(R).ravel(), minlength=34) <= deg).all()
            losses.append(len(E) - len(R))
        assert np.mean(losses) < 0.3 * len(E)               # karate's hubs: about 16 of 78 repeat


def test_cug_test_against_fitted_block_models(s, tmp_path):
    run(s, "makeSample('karate')")
    t = ev(s, 'cugTest("transitivity", models=["sbm", "dcsbm"], field=club, samples=30)')
    rows = {r["model"]: r for r in t.value}
    assert set(rows) == {"sbm", "dcsbm"} and 0 < rows["dcsbm"]["pGreater"] <= 1
    assert rows["sbm"]["nullMean"] < rows["sbm"]["observed"]          # two blocks don't make triangles
    fails(s, 'cugTest("transitivity", models="sbm")', "needs field=")
    load(s, nx.DiGraph([(0, 1), (1, 2)]), tmp_path, directed=True)
    run(s, "addNodeField('grp', INTEGER, 0)")
    fails(s, 'cugTest("transitivity", models="dcsbm", field=grp)', "undirected networks")


def test_directed_modularity_is_leicht_newman(s, tmp_path):
    D = nx.DiGraph([(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (0, 3), (4, 1), (6, 0), (6, 1), (2, 6)])
    load(s, D, tmp_path, directed=True)
    run(s, "addNodeField('side', INTEGER, 0)\nfor v in g.nodes: v.side = 1 if v.name in ('n3', 'n4', 'n5') else 0")
    parts = [{0, 1, 2, 6}, {3, 4, 5}]
    assert ev(s, "modularity(side, directed=true)") == pytest.approx(nx.community.modularity(D, parts))
    assert ev(s, "modularity(side)") == pytest.approx(nx.community.modularity(D.to_undirected(), parts))
    run(s, "louvainClusters(directed=true)")
    assert ev(s, "modularity(louvain_class, directed=true)") >= nx.community.modularity(D, parts) - 1e-9


def test_replicates_keep_every_edge_even_in_dense_groups():
    """Dropping clashes after stub matching lost a third of yeast's edges; replicates now keep
    e_rs exactly (and, degree-corrected, every degree) and stay simple."""
    from collections import Counter

    import numpy as np

    from guess.sbminfer import _distinct_pairs, replicate_edges
    for n in (2, 3, 7):                              # the pair index formula, every pair once
        got = _distinct_pairs(np.arange(10, 10 + n), None, True, n * (n - 1) // 2, np.random.default_rng(0))
        assert sorted(got) == [(10 + i, 10 + j) for i in range(n) for j in range(i + 1, n)]
    rng = np.random.default_rng(1)
    lab = [0] * 12 + [1] * 12                         # two near-complete groups and a few ties between
    E = sorted({(i, j) for i in range(24) for j in range(i + 1, 24)
                if (lab[i] == lab[j] and rng.random() < 0.9) or (lab[i] != lab[j] and rng.random() < 0.1)})
    deg = Counter(x for e in E for x in e)
    ers = Counter((lab[a], lab[b]) for a, b in E)
    for dc in (True, False):
        R = replicate_edges(E, lab, dc, np.random.default_rng(2))
        assert len(R) == len(E) and len(set(R)) == len(R) and all(a < b for a, b in R)
        assert Counter((lab[a], lab[b]) for a, b in R) == ers
        if dc:
            assert Counter(x for e in R for x in e) == deg
        assert set(R) != set(E)
