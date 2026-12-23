"""significanceClusters and surpriseClusters: the qualities by hand, the optimizer
against every partition of a small graph, and no resolution limit on a ring of cliques."""
import math

import numpy as np
import pytest

from guess.qualityclusters import asymptotic_surprise, exact_surprise, kl, optimize, pairs, significance
from tests.test_clustercompare import planted, run, s  # noqa: F401
from tests.test_gython import ev


def partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for p in partitions(rest):
        for i in range(len(p)):
            yield p[:i] + [[first] + p[i]] + p[i + 1:]
        yield [[first]] + p


def score(lab, pr, n, quality):
    lab = np.asarray(lab)
    sizes = np.bincount(lab)
    la, lb = lab[pr[:, 0]], lab[pr[:, 1]]
    inner = np.bincount(la[la == lb], minlength=len(sizes))
    if quality == "significance":
        return significance(sizes, inner, len(pr) / pairs(n))
    return asymptotic_surprise(sum(pairs(x) for x in sizes), inner.sum(), pairs(n), len(pr))


def test_qualities_by_hand():
    assert kl(0.5, 0.5) == 0 and kl(1, 0.25) == pytest.approx(math.log(4))
    # two triangles in 6 nodes, 6 edges of 15 pairs: each triangle has p_c = 1
    assert significance([3, 3], [3, 3], 6 / 15) == pytest.approx(2 * 3 * math.log(15 / 6))
    assert asymptotic_surprise(6, 6, 15, 6) == pytest.approx(6 * math.log(15 / 6))
    M, Mi, m, mi = 20, 6, 5, 3
    p = sum(math.comb(Mi, i) * math.comb(M - Mi, m - i) for i in range(mi, 6)) / math.comb(M, m)
    assert exact_surprise(Mi, mi, M, m) == pytest.approx(-math.log10(p))


@pytest.mark.parametrize("quality", ["significance", "surprise"])
def test_optimizer_finds_the_best_partition_of_a_small_graph(quality):
    # a 4-clique and a triangle joined by one edge, plus a pendant node
    pr = np.array([(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (4, 6), (5, 6), (6, 7)])
    n = 8
    best = max(score([next(i for i, b in enumerate(p) if v in b) for v in range(n)], pr, n, quality)
               for p in partitions(list(range(n))))
    found = score(optimize(n, pr, quality, seed=0), pr, n, quality)
    assert found == pytest.approx(best)


def test_ring_of_cliques_and_planted_groups(s):  # noqa: F811
    run(s, "for c in range(30):\n    for a in range(5): addNode('c%d_%d' % (c, a))")
    code = "\n".join(f"for a in range(5):\n    for b in range(a + 1, 5): addEdge('c{c}_%d' % a, 'c{c}_%d' % b)\n"
                     f"addEdge('c{c}_4', 'c{(c + 1) % 30}_0')" for c in range(30))
    run(s, code)
    for cmd, field in (("significanceClusters()", "significance_class"), ("surpriseClusters()", "surprise_class")):
        run(s, cmd)
        groups = ev(s, f"len(set(n.{field} for n in g.nodes))")
        same = ev(s, f"all(len(set(n.{field} for n in g.nodes if n.name.startswith('c%d_' % c))) == 1 for c in range(30))")
        assert groups == 30 and same
    run(s, "louvainClusters()")
    assert ev(s, "len(set(n.louvain_class for n in g.nodes))") < 30      # modularity's resolution limit


def test_planted_and_errors(s):  # noqa: F811
    planted(s)
    run(s, "significanceClusters()\nsurpriseClusters()")
    assert ev(s, "len(set(n.significance_class for n in g.nodes))") >= 4      # dense pieces of the groups
    assert ev(s, "compareClusters(surprise_class, truth)") > 0.8
    run(s, "remove(g.nodes)\nfor a in 'abcd': addNode(a)\nfor a in 'abcd':\n    for b in 'abcd':\n        if a < b: addEdge(a, b)")
    s.rec.clear()
    assert not s.run("significanceClusters()")
    assert "every pair of nodes is linked" in str(s.rec.of("error"))
