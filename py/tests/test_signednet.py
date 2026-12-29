"""Signed-network measures (guess.signednet) against R's signnet 1.0."""
import itertools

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
