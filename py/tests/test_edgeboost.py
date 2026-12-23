"""edgeBoostClusters (Burgess, Adar & Cafarella 2016): link scores, the threshold
search and stray-node assignment by hand, then recovery of planted groups."""
import numpy as np
import pytest

from guess.clustercompare import edgeboost_partition, link_candidates, stability
from tests.test_clustercompare import planted, run, s  # noqa: F401
from tests.test_gython import ev


def test_link_candidates_by_hand():
    # path 0-1-2-3 plus 1-3: unlinked pairs with a shared neighbour are (0,2), (0,3)
    pairs = np.array([[0, 1], [1, 2], [2, 3], [1, 3]])
    cand, sc = link_candidates(4, pairs, "common")
    assert [tuple(c) for c in cand] == [(0, 2), (0, 3)] and list(sc) == [1, 1]
    _, jac = link_candidates(4, pairs, "jaccard")
    assert jac == pytest.approx([1 / 2, 1 / 2])        # {1} / {1, 3} and {1} / {1, 2}
    _, aa = link_candidates(4, pairs, "adamic_adar")
    assert aa == pytest.approx([1 / np.log(3)] * 2)    # the shared neighbour 1 has degree 3


def test_threshold_search_and_strays():
    # 10 runs: {0,1,2} always together, {3,4,5} together 9 times, node 6 sides with 3-5 in 6 runs
    C = np.zeros((7, 7))
    C[np.ix_([0, 1, 2], [0, 1, 2])] = 10
    C[np.ix_([3, 4, 5], [3, 4, 5])] = 9
    C[6, [3, 4, 5]] = C[[3, 4, 5], 6] = 6
    C[6, [0, 1, 2]] = C[[0, 1, 2], 6] = 1
    np.fill_diagonal(C, 10)
    # thresholds 2-6 give {0,1,2} {3,4,5,6}: 3/7 * 1 + 4/7 * 0.75 beats 7-9's 3/7 + 3/7 * 0.9 + 0
    assert stability(np.array([0, 0, 0, 1, 1, 1, 1]), C, 10) == pytest.approx(3 / 7 + 4 / 7 * 0.75)
    assert stability(np.array([0, 0, 0, 1, 1, 1, 2]), C, 10) == pytest.approx(3 / 7 + 3 / 7 * 0.9)
    lab, t = edgeboost_partition(C, 10)
    assert t == 2 and lab[0] == lab[1] == lab[2] != lab[3] == lab[4] == lab[5] == lab[6]
    lab, t = edgeboost_partition(C, 10, threshold=8)     # 6 is a stray; it co-occurs most with 3-5
    assert t == 8 and lab[0] == lab[1] == lab[2] != lab[3] == lab[4] == lab[5] == lab[6]
    lab, _ = edgeboost_partition(C, 10, threshold=1)
    assert len(set(lab)) == 1


def test_recovers_planted_groups_and_checks_options(s):  # noqa: F811
    planted(s)
    for link in ("common", "jaccard", "adamic_adar", "local_path"):
        run(s, f"edgeBoostClusters(link='{link}', runs=12, seed=3)")
        assert ev(s, "compareClusters(edgeboost_class, truth)") > 0.9
    run(s, "edgeBoostClusters(method='leiden', share=0.1, threshold=0.8, runs=10, name='eb2')")
    assert ev(s, "compareClusters(eb2, truth)") > 0.9
    s.rec.clear()
    assert not s.run("edgeBoostClusters(link='nope')")
    assert "link should be one of" in str(s.rec.of("error"))
