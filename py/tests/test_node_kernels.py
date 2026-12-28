"""Graph kernels and kernel SVM node classification (kernelMatrix, classifyNodes)
against R's kernlab::ksvm on karate's factions."""
import os

import numpy as np
import pytest

from tests.test_netops import graph
from tests.test_small_batch import _s

# R (igraph, kernlab), karate exported from makeSample('karate') as an unweighted edge list, club Officer = 1:
#   L <- as.matrix(laplacian_matrix(g)); e <- eigen(L, symmetric=TRUE); n <- 34
#   kern <- function(f) e$vectors %*% diag(f) %*% t(e$vectors)
#   K1 <- kern(c(1/e$values[1:(n-1)], 0)); Kd <- kern(exp(-e$values)); Kr <- kern(1/(1+e$values))
#   s <- ksvm(as.kernelMatrix(K), y, type="C-svc", C=C); mean(fitted(s) != y); nSV(s); which(fitted(s) != y)
#   tr <- setdiff(1:n, test); s <- ksvm(as.kernelMatrix(K[tr,tr]), y[tr], type="C-svc")
#   predict(s, as.kernelMatrix(K[test, tr][, SVindex(s), drop=FALSE]), type="decision")


def karate():
    s = _s()
    s.ns["makeSample"]("karate")
    return s


def test_kernels_match_r():
    s = karate()
    K = s.ns["kernelMatrix"]()
    assert K.values[0, :3] == pytest.approx([0.0953828, 0.0277346, 0.0041851], abs=1e-7)
    assert np.trace(K.values) == pytest.approx(13.831417, abs=1e-6)
    assert s.ns["kernelMatrix"]("diffusion").values[0, :3] == pytest.approx([0.0414423, 0.0398009, 0.0311993], abs=1e-7)
    assert s.ns["kernelMatrix"]("regularized").values[0, :3] == pytest.approx([0.0976060, 0.0405362, 0.0325264],
                                                                              abs=1e-7)


@pytest.mark.parametrize("kernel,C,wrong,nsv", [("laplacian", 1, ["n8"], 33), ("laplacian", 10, [], 13),
                                                ("diffusion", 1, ["n2", "n8"], 34), ("diffusion", 10, ["n8"], 21),
                                                ("regularized", 1, ["n8"], 34)])
def test_fitted_classes_match_ksvm(kernel, C, wrong, nsv, capsys):
    s = karate()
    s.ns["classifyNodes"]("club", kernel, C=C)
    assert [n.name for n in s.graph.nodes if n.club_svm != n.club] == wrong
    out = capsys.readouterr().out
    assert f"{nsv} support vectors" in out and "every node has a value: fitted values only" in out


def test_predicts_the_unknown_nodes():
    s = karate()
    test = [3, 9, 10, 14, 20, 27, 29, 31, 32, 34]
    for i in test:
        s.graph.nodes[i - 1].club = None
    s.ns["classifyNodes"]("club")
    nodes = [s.graph.nodes[i - 1] for i in test]
    # ksvm's decision values (its tolerance is 1e-3, ours 1e-6)
    assert [n.club_svm_score for n in nodes] == pytest.approx(
        [-0.06273, 0.18042, 0.27848, -0.29810, -0.22897, 0.80976, 0.35665, 0.24352, 0.51300, 0.61968], abs=3e-4)
    assert [n.club_svm for n in nodes] == ["Mr. Hi"] + ["Officer"] * 2 + ["Mr. Hi"] * 2 + ["Officer"] * 5
    truth = [0, 0, 1, 0, 0, 1, 1, 1, 1, 1]                    # n8 sits with Mr. Hi but scores like an Officer
    assert s.ns["roc"]([n.club_svm_score for n in nodes], truth, show=False)["auc"] == 1


def test_three_classes_and_a_given_matrix():
    s = _s()
    cliques = ["abcd", "efgh", "ijkl"]
    graph(s, [(x, y) for c in cliques for x in c for y in c if x < y] + [("a", "e"), ("e", "i"), ("i", "a")])
    s.graph.addNodeField("kind", "VARCHAR", None)
    for n in s.graph.nodes:
        n.kind = next(c for c in cliques if n.name in c[1:]) if n.name not in "aei" else None
    assert s.run("K = kernelMatrix('regularized', beta=2)\nclassifyNodes(kind, K, name='guess')"), s.rec.of("error")
    assert {n.name: n.guess for n in s.graph.nodes if n.name in "aei"} == {"a": "abcd", "e": "efgh", "i": "ijkl"}
    assert not s.run("classifyNodes(kind, 'gaussian')")
    assert not s.run("classifyNodes(kind, K.values[:3, :3])")


# networkx 3.1 (with scipy), karate unweighted, seeds 0 and 5 'Mr. Hi', 24 and 33 'Officer' in node["label"]:
#   node_classification.harmonic_function(H, max_iter=5000)            wrong vs club at nodes 2, 8 (0-based)
#   node_classification.local_and_global_consistency(H, max_iter=20000) wrong at node 8 (30 iterations: the same)
#   pr = [nx.pagerank(H, personalization={i: 1 for i in seeds if seeds[i] == c}, tol=1e-14) for c in classes]
#   argmax wrong at nodes 2, 8; pr_Officer / (pr_Hi + pr_Officer) at nodes 0, 2, 8, 33 below
@pytest.mark.parametrize("method,wrong", [("diffusion", ["n2", "n8"]), ("propagation", ["n8"]),
                                          ("pagerank", ["n2", "n8"])])
def test_seeded_methods_match_networkx(method, wrong):
    s = karate()
    s.graph.addNodeField("side", "VARCHAR", None)
    for i in (0, 5):
        s.graph.nodes[i].side = "Mr. Hi"
    for i in (24, 33):
        s.graph.nodes[i].side = "Officer"
    s.ns["classifyNodes"]("side", method=method)
    assert [n.name for n in s.graph.nodes if getattr(n, f"side_{method}") != n.club] == wrong
    if method == "pagerank":
        assert [s.graph.nodes[i].side_pagerank_score for i in (0, 2, 8, 33)] == pytest.approx(
            [0.184142, 0.515091, 0.542866, 0.817134], abs=1e-6)
    if method == "diffusion":                            # the per-class harmonic function is harmonicScores
        s.ns["harmonicScores"]([s.graph.nodes[24], s.graph.nodes[33]], [s.graph.nodes[0], s.graph.nodes[5]],
                               weight=None)
        assert [n.side_diffusion_score for n in s.graph.nodes] == pytest.approx([n.hscore for n in s.graph.nodes],
                                                                               abs=1e-6)


def test_knn_and_unreachable_nodes(capsys):
    s = _s()
    graph(s, [("a", "b"), ("c", "d"), ("e", "f")])
    s.graph.addNodeField("kind", "VARCHAR", None)
    s.graph.addNodeField("x", "DOUBLE", 0.0)
    for n, k, x in zip(s.graph.nodes, ["L", None, "L", None, "R", "R"], [0, 1, 2, 8, 9, 10]):
        n.kind, n.x = k, x
    s.ns["classifyNodes"]("kind", method="knn", fields=["x"], k=1)
    # by hand: b (x=1) nearest known a or c -> L; d (8) -> e (R); a's nearest other known is c -> L; e's is f
    assert [n.kind_knn for n in s.graph.nodes] == ["L", "L", "L", "R", "R", "R"]
    s.ns["classifyNodes"]("kind", method="diffusion")
    assert [n.kind_diffusion for n in s.graph.nodes] == ["L", "L", "L", "L", "R", "R"]
    s.graph.nodes[2].kind = None                         # c-d now has no known node
    s.ns["classifyNodes"]("kind", method="propagation")
    assert [n.kind_propagation for n in s.graph.nodes] == ["L", "L", None, None, "R", "R"]
    assert "2 can't be reached" in capsys.readouterr().out
    assert not s.run("classifyNodes(kind, method='knn')")
    assert not s.run("classifyNodes(kind, method='bayes')")


def test_classification_scores_by_hand():
    s = _s()
    graph(s, [(c, c) for c in "abcdefgh"])
    s.graph.addNodeField("t", "VARCHAR", None)
    s.graph.addNodeField("p", "VARCHAR", None)
    for n, t, p in zip(s.graph.nodes, "xxxyyzz-", "xxyyzzx-"):
        n.t, n.p = (None if t == "-" else t), (None if p == "-" else p)
    r = s.ns["classificationScores"]("t", "p")
    # 7 nodes: x->x x->x x->y y->y y->z z->z z->x; diagonal 4
    assert r["n"] == 7 and r["accuracy"] == pytest.approx(4 / 7) and r["micro_f1"] == r["accuracy"]
    assert r["confusion"] == {"x": {"x": 2, "y": 1, "z": 0}, "y": {"x": 0, "y": 1, "z": 1}, "z": {"x": 1, "y": 0, "z": 1}}
    # x: tp 2, 3 true, 3 predicted -> F1 2/3; y: 1, 2, 2 -> 1/2; z: 1, 2, 2 -> 1/2
    assert [r["per_class"][c]["f1"] for c in "xyz"] == pytest.approx([2 / 3, 1 / 2, 1 / 2])
    assert r["per_class"]["x"]["precision"] == pytest.approx(2 / 3) and r["f1"] is None
    assert r["macro_f1"] == pytest.approx((2 / 3 + 1 / 2 + 1 / 2) / 3)
    assert s.ns["classificationScores"]("t", "p", positive="y")["f1"] == pytest.approx(0.5)


def test_fblog_like_leaning_from_a_tenth():
    s = _s()
    s.ns["makeFromGDF"](os.path.join(os.path.dirname(__file__), "..", "..", "cookbooks", "data", "polblogs-sample.gdf"))
    s.graph.addNodeField("side", "VARCHAR", None)
    for i, n in enumerate(s.graph.nodes):
        n.side = n.leaning if i % 10 == 0 else None
    s.ns["classifyNodes"]("side", method="diffusion")
    r = s.ns["classificationScores"]("leaning", "side_diffusion")
    assert r["n"] == 429 and r["confusion"] == {"conservative": {"conservative": 209, "liberal": 8},
                                                "liberal": {"conservative": 12, "liberal": 200}}
    assert r["f1"] == pytest.approx(2 * 200 / (212 + 208))
