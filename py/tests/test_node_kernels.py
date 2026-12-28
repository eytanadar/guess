"""Graph kernels and kernel SVM node classification (kernelMatrix, classifyNodes)
against R's kernlab::ksvm on karate's factions."""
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
