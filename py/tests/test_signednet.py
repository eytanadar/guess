"""Signed-network measures (guess.signednet) against R's signnet 1.0."""
import itertools

import numpy as np
import pytest

from tests.test_small_batch import _s, ev

# R: el <- matrix(c(1,2, 1,3, 2,3, 3,4, 4,5, 4,6, 5,6, 6,7, 7,8, 5,8, 1,8, 2,7, 3,6, 2,5), ncol=2, byrow=TRUE)
#    g <- make_graph(t(el), directed=FALSE); E(g)$sign <- c(1,1,1,-1,1,1,1,-1,1,-1,-1,1,-1,1)
EDGES = [(1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (4, 6), (5, 6), (6, 7), (7, 8), (5, 8), (1, 8), (2, 7), (3, 6), (2, 5)]
SIGNS = [1, 1, 1, -1, 1, 1, 1, -1, 1, -1, -1, 1, -1, 1]


def _g(directed=False):
    s = _s()
    assert s.run("newGraph('signed')\nEdge.sign = 0"), s.rec.of("error")
    g = s.graph
    nodes = [g.addNode(c) for c in "abcdefgh"]
    for (a, b), x in zip(EDGES, SIGNS):
        g.addEdge(nodes[a - 1], nodes[b - 1], directed, sign=x)
    return s


def _vals(s, f):
    return [f.get(v) for v in s.graph._nodes_list()]


def test_balance_scores_match_signnet():
    s = _g()
    assert ev(s, 'balanceScore("triangles")') == 1.0                  # balance_score(g, "triangles")
    assert ev(s, 'balanceScore("walk")') == pytest.approx(0.8050945, abs=1e-7)
    best = min(sum(1 for (a, b), x in zip(EDGES, SIGNS) if c[a - 1] * c[b - 1] * x < 0)
               for c in itertools.product((1, -1), repeat=8))          # the exact frustration index
    assert ev(s, 'balanceScore("frustration")') == pytest.approx(1 - 2 * best / len(EDGES))
    assert not s.run('balanceScore("nope")')


def test_signed_centralities_match_signnet():
    s = _g()
    eig = _vals(s, ev(s, "signedEigenvector()"))
    r = [-0.371451, -0.443397, -0.912008, 0.850557, 0.573802, 1.0, -0.586201, -0.269815]   # eigen_centrality_signed(g)
    assert [-x for x in eig] == pytest.approx(r, abs=1e-6)     # R's sign is LAPACK's; GUESS turns the sum >= 0
    assert sum(eig) >= 0
    pn = _vals(s, ev(s, "pnIndex()"))
    assert pn == pytest.approx([1.047227, 1.291685, 0.896653, 1.014531, 1.118387, 0.878354, 1.021325, 0.763578], abs=1e-6)
    t = ev(s, "signedDegree(write=true)").value
    assert [row["net"] for row in t] == [1, 4, 0, 1, 2, 0, 1, -1]          # degree_signed(g, type="net")
    assert t[0]["pos"] == 2 and t[0]["neg"] == 1 and t[0]["ratio"] == pytest.approx(2 / 3)
    assert s.graph.node_schema["signed_net"].get(s.graph._nodes["b"]) == 4


def test_directed_modes():
    s = _g(directed=True)
    t = ev(s, 'signedDegree(mode="in")').value
    assert t[-1]["pos"] == 1 and t[-1]["neg"] == 2                          # h receives g+, e-, a-
    assert ev(s, 'signedDegree(mode="out")').value[-1]["pos"] == 0
    assert _vals(s, ev(s, 'pnIndex(mode="out")'))[-1] == pytest.approx(1.0)   # h sends nothing


def test_generalized_blockmodel():
    s = _g()
    r = ev(s, "signedBlockmodel([[1, -1], [-1, 1]])")
    assert r.error == 1.0                                    # signnet's criterion 2 counts each tie twice
    # three planted blocks: two friendly to each other, one hostile to both and inside
    s2 = _s()
    assert s2.run("newGraph('b')\nEdge.sign = 0")
    g = s2.graph
    nodes = [g.addNode(f"v{k}") for k in range(12)]
    B = [[1, 1, -1], [1, -1, -1], [-1, -1, 1]]
    for a, b in itertools.combinations(range(12), 2):
        g.addEdge(nodes[a], nodes[b], False, sign=B[a // 4][b // 4])
    r = ev(s2, f"signedBlockmodel({B})")
    assert r.error == 0 and [[v._name for v in x] for x in r] == [[f"v{k}" for k in range(4 * c, 4 * c + 4)]
                                                                        for c in range(3)]
    assert not s2.run("signedBlockmodel([[1, -1], [1, 1]])")              # not symmetric


def test_signed_islands():
    s = _s()
    assert s.run("makeSignedIslands(3, 10, 0.5, 2, seed=1)"), s.rec.of("error")
    g = s.graph
    neg = [e for e in g._edges_list() if e.sign < 0]
    assert len(g._nodes) == 30 and len(neg) == 6
    assert all(e._n1.island != e._n2.island for e in neg)
    assert all(e._n1.island == e._n2.island for e in g._edges_list() if e.sign > 0)
    assert ev(s, "balanceScore()") == 1.0


def _course(edges, directed=False):
    s = _s()
    assert s.run("newGraph('t')\nEdge.sign = 0"), s.rec.of("error")
    g = s.graph
    nd = {}
    for a, b, x in edges:
        for v in (a, b):
            nd.setdefault(v, g.addNode(f"n{v}"))
        g.addEdge(nd[a], nd[b], directed, sign=x)
    return s


TOY = [(0, 1, 1), (1, 2, 1), (2, 0, 1), (2, 3, -1), (3, 4, 1), (2, 4, 1), (4, 5, -1)]


def _signed_sbm(sizes, p_in, p_out, seed):
    # numpy only; the same draws as the CNET 5052 notebook's make_signed_sbm (p_in/p_out: (positive, negative))
    rng = np.random.default_rng(seed)
    lab = [c for c, k in enumerate(sizes) for _ in range(k)]
    out = []
    for i, j in itertools.combinations(range(len(lab)), 2):
        pp, pn = p_in if lab[i] == lab[j] else p_out
        r = rng.random()
        if r < pp + pn:
            out.append((i, j, 1 if r < pp else -1))
    return out, lab


def test_signed_katz_and_clustering():
    s = _course(TOY)
    # A = nx.to_numpy_array(G, weight="sign"); np.linalg.solve(np.eye(6) - 0.2853 * A, np.ones(6))
    k = _vals(s, ev(s, "katzCentrality(alpha=0.2853, weight=sign)"))
    assert [round(x, 3) for x in k] == [2.493, 2.493, 2.740, 0.749, 1.862, 0.469]
    # sum over linked neighbor pairs of the triangle's sign / C(k, 2)
    assert _vals(s, ev(s, "signedClustering()")) == pytest.approx([1, 1, 0, -1, -1 / 3, None])
    r = ev(s, "balanceScore()")
    assert r == 0.5 and r.index == 0.0                       # one +++ and one +-+ triangle


def test_balance_nulls():
    edges, _lab = _signed_sbm([20, 20], (0.25, 0.03), (0.03, 0.22), 7)
    s = _course(edges)
    r = ev(s, "balanceScore(trials=200)")
    p = sum(x > 0 for *_ab, x in edges) / len(edges)
    assert np.mean(r.null) == pytest.approx(p ** 3 + 3 * p * (1 - p) ** 2, abs=0.03)   # random signs
    assert r.z > 3 and r.p < 0.01
    deg = lambda: sorted((e._n1._name, e._n2._name, e.sign) for e in s.graph._edges_list())
    before = deg()
    r2 = ev(s, 'balanceScore(trials=30, null="rewire")')
    assert r2 == r and r2.z > 3 and deg() == before          # the graph itself is untouched
    assert not s.run('balanceScore(null="nope")')


def test_status_consistency():
    s = _course([("a", "b", 1), ("b", "c", 1), ("a", "c", -1), ("d", "b", -1), ("d", "c", 1)], directed=True)
    assert ev(s, "statusConsistency()") == pytest.approx(0.6)     # in - out after reversing negatives
    assert ev(s, 'statusConsistency(method="pagerank")') == pytest.approx(0.4)   # nx.pagerank ordering
    assert not _course(TOY).run("statusConsistency()")              # undirected: refused


def test_predict_signs():
    edges, _lab = _signed_sbm([24, 24], (0.24, 0.03), (0.03, 0.22), 5053)
    s = _course(edges)
    r = ev(s, "predictSigns()")
    assert r.auc > 0.75 and len(r.value) == 6
    assert all(0 <= e.sign_prob <= 1 for e in s.graph._edges_list())
    # directed, with a hidden sign: a status order, each tie up is positive
    rng = np.random.default_rng(1)
    d = [(a, b, 1 if a < b else -1) for a, b in rng.integers(30, size=(200, 2)).tolist() if a != b]
    s2 = _course(d, directed=True)
    e = s2.graph._edges_list()[0]
    e.sign = 0
    r2 = ev(s2, "predictSigns()")
    assert len(r2.value) == 21 and r2.auc > 0.7


def test_correlation_and_sponge_clusters():
    edges, lab = _signed_sbm([12, 12, 12], (0.24, 0.02), (0.02, 0.18), 5054)
    s = _course(edges)
    r = ev(s, "correlationClusters()")
    planted = sum((x < 0) == (lab[a] == lab[b]) for a, b, x in edges)
    assert r.error <= planted                                  # no worse than the planted groups
    assert len(ev(s, "spongeClusters(3)")) == 3
    got = {v._name: v.sponge_class for v in s.graph._nodes_list()}
    rand = np.mean([(lab[a] == lab[b]) == (got[f"n{a}"] == got[f"n{b}"])
                    for a, b in itertools.combinations(range(36), 2)])
    assert rand > 0.85                                         # ARI 0.754 vs the planted groups


def test_rewired_copies_keep_signed_degrees_and_stay_simple():
    from collections import Counter

    import numpy as np

    from guess.signednet import null_signs
    rng = np.random.default_rng(0)
    pairs = sorted({tuple(sorted(p)) for p in rng.integers(60, size=(400, 2)).tolist() if p[0] != p[1]})
    i, j = (np.array(x) for x in zip(*pairs))
    s = np.where(rng.random(len(pairs)) < 0.6, 1, -1)

    def degrees(i, j, s):
        return Counter((a, x) for a, b, x in zip(i.tolist(), j.tolist(), s.tolist()) for a in (a, b))
    seen = []
    for I, J, S in null_signs(i, j, s, "rewire", np.random.default_rng(1), 5):
        got = list(zip(I.tolist(), J.tolist()))
        assert degrees(I, J, S) == degrees(i, j, s) and len(set(got)) == len(pairs) and all(a != b for a, b in got)
        seen.append(set(got))
    assert seen[0] != set(pairs) and seen[1] != seen[0]       # the chain moves between copies
