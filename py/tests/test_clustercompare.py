"""clustercompare.py and the community additions: AMI, z-Rand, overlapping NMI,
omega, matching, agreement, consensus, significance, resolution sweeps, SBM by
description length, non-backtracking spectra, SLPA, plotFlow across methods."""
import random

import numpy as np
import pytest

from guess import Session
from guess.clustercompare import agreement, coclassification, omega, onmi
from guess.structure import _contingency, compare_partitions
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


def planted(s):
    """Four groups of 25, dense inside, sparse between; truth holds the groups."""
    run(s, "import networkx as nx\nG = nx.planted_partition_graph(4, 25, 0.3, 0.02, seed=1)\n"
           "for i in G.nodes(): addNode('p%d' % i)\nfor a, b in G.edges(): addEdge('p%d' % a, 'p%d' % b)\n"
           "addNodeField('truth', INT, 0)\nfor n in g.nodes: n.truth = int(n.name[1:]) // 25")


# ---- measures ----------------------------------------------------------------------

def test_ami_matches_scikit_learn_and_corrects_for_chance():
    a, b = [0, 0, 0, 1, 1, 1, 2, 2, 2, 2], [0, 0, 1, 1, 1, 2, 2, 2, 0, 0]
    assert compare_partitions(a, b, "ami") == pytest.approx(0.17152423540072834)   # sklearn's value
    assert compare_partitions(a, a, "ami") == pytest.approx(1.0)
    r = random.Random(0)
    many = [compare_partitions([r.randrange(8) for _ in range(40)], [r.randrange(8) for _ in range(40)], m)
            for m in ("nmi", "ami") for _ in range(30)]
    assert np.mean(many[:30]) > 0.2 and abs(np.mean(many[30:])) < 0.05     # NMI inflated, AMI near 0


def test_zrand_matches_permutations():
    r = random.Random(1)
    a, b = [r.randrange(4) for _ in range(40)], [r.randrange(3) for _ in range(40)]
    comb = lambda x: x * (x - 1) / 2  # noqa: E731
    ws = []
    for _ in range(4000):
        bb = b[:]
        r.shuffle(bb)
        ws.append(comb(_contingency(a, bb)).sum())
    w = comb(_contingency(a, b)).sum()
    assert compare_partitions(a, b, "zrand") == pytest.approx((w - np.mean(ws)) / np.std(ws), abs=0.1)
    assert compare_partitions(a, b, "nvi") == pytest.approx(compare_partitions(a, b, "vi") / np.log(40))


def test_overlapping_measures():
    X = np.array([[1, 0], [1, 0], [1, 1], [0, 1], [0, 1], [0, 0]], bool)
    assert onmi(X, X) == pytest.approx(1.0) and omega(X, X) == pytest.approx(1.0)
    Y = np.array([[1, 0], [1, 0], [1, 0], [0, 1], [0, 1], [0, 0]], bool)
    assert 0 < onmi(X, Y) < 1 and 0 < omega(X, Y) < 1
    # omega by hand: 15 pairs, X shares 6 and Y 4; they differ only on (2, 3) and (2, 4);
    # chance: (9/15)(11/15) + (6/15)(4/15) = 123/225
    assert omega(X, Y) == pytest.approx((13 / 15 - 123 / 225) / (1 - 123 / 225))


def test_agreement_is_the_coclassification_ratio():
    a, b = np.array([0, 0, 0, 1, 1, 1]), np.array([0, 0, 1, 1, 1, 1])
    D = coclassification([a, b])
    np.fill_diagonal(D, 0)
    assert agreement([a, b]) == pytest.approx((D ** 2).sum(1) / D.sum(1))
    assert agreement([a, a]) == pytest.approx(np.ones(6))


# ---- commands ----------------------------------------------------------------------

def test_compare_many_and_overlapping_fields(s):
    run(s, "makeSample('karate')\nlouvainClusters()\nleidenClusters()\nfastGreedyClusters()")
    rows = ev(s, "compareClusters([louvain_class, leiden_class, fastgreedy_class, club], method='vi')").value
    assert len(rows) == 4 and rows[0]["louvain_class"] == 0 and rows[0]["club"] > 0
    assert s.rec.of("chart")                                          # the MDS map
    assert ev(s, "compareClusters(louvain_class, club, 'zrand')") > 5
    run(s, "cliquePercolationClusters(3)\nslpaClusters()")
    assert 0 < ev(s, "compareClusters(cpm_classes, slpa_classes, 'onmi')") <= 1
    assert ev(s, "compareClusters(louvain_class, louvain_class, 'omega')") == pytest.approx(1.0)
    assert "method should be" in str(s.run("compareClusters(louvain_class, club, 'magic')") or s.rec.of("error"))


def test_match_clusters(s):
    run(s, "makeSample('karate')\nfastGreedyClusters()")
    rows = ev(s, "matchClusters(fastgreedy_class, club)").value
    assert sum(r["size"] for r in rows) == 34
    assert all(0 < r["jaccard"] <= 1 and r["pieces"] >= 1 for r in rows)
    cross = ev(s, "matchClusters(fastgreedy_class, club, contingency=true)").value
    assert sum(v for r in cross for k, v in r.items() if k != "fastgreedy_class") == 34


def test_consensus_agreement_and_significance_on_planted_groups(s):
    planted(s)
    run(s, "consensusClusters()")
    assert ev(s, "compareClusters(consensus_class, truth)") == pytest.approx(1.0)
    assert ev(s, "min(n.agreement for n in g.nodes)") > 0.5
    run(s, "louvainClusters()\nfastGreedyClusters()")
    assert 0.5 < ev(s, "clusterAgreement([louvain_class, fastgreedy_class, truth])") <= 1
    r = ev(s, "clusterSignificance(samples=5)")
    assert r["modularity"] > r["random"] and r["p"] == pytest.approx(1 / 6, abs=1e-4)
    rows = ev(s, "resolutionSweep([0.5, 1, 2], runs=2, chart=false)").value
    assert [x["resolution"] for x in rows] == [0.5, 1, 2] and rows[0]["change"] is None


def test_sbm_count_nonbacktracking_and_slpa_find_planted_groups(s):
    planted(s)
    run(s, "sbmClusters(count=None)")
    assert ev(s, "len(set(n.sbm_class for n in g.nodes))") == 4
    assert ev(s, "compareClusters(sbm_class, truth)") == pytest.approx(1.0)
    run(s, "nonBacktrackingClusters()")
    assert ev(s, "compareClusters(nb_class, truth)") == pytest.approx(1.0)
    run(s, "slpaClusters()")
    assert ev(s, "compareClusters(slpa_class, truth)") > 0.6


def test_plot_flow_across_methods(s):
    run(s, "makeSample('karate')\nlouvainClusters()\nplotFlow([louvain_class, club])")
    chart = s.rec.of("chart")[-1]
    assert chart["kind"] == "flow" and [c["label"] for c in chart["columns"]] == ["louvain_class", "club"]
    assert sum(f["size"] for f in chart["flows"]) == 34
