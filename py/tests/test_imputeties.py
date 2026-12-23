"""imputeTies: hand-checked small cases for each method, undo, and recovery of
hidden friendship ties in Lazega's law firm."""
from pathlib import Path

import numpy as np
import pytest

from guess import imputeties
from guess.imputeties import _logit_fit, impute_probs
from tests.test_twomode import _edges, _s, val

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"
# a is the non-respondent; b, c, d answered
PAIRS = [("b", "a"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "b")]


def _net(pairs=PAIRS):
    s = _s()
    imputeties.install(s)
    _edges(s, pairs, directed=True)
    return s


def _ties(s):
    return sorted((e.node1.name, e.node2.name, e.imputed) for e in s.graph._edges_list() if e.imputed)


def test_reconstruct_copies_incoming_ties():
    s = _net()
    assert len(val(s, "imputeTies(missing=[a])")) == 2
    assert _ties(s) == [("a", "b", 1.0), ("a", "c", 1.0)]
    assert val(s, "len(imputed == 0)") == 5


def test_reconstruct_between_nonrespondents_at_density():
    Y = np.zeros((4, 4))
    Y[2, 3] = Y[3, 0] = 1                       # respondents 2, 3: 2 ties of 6 dyads
    miss = np.array([True, True, False, False])
    P, fixed, _ = impute_probs(Y, miss, "reconstruct")
    assert P[0, 1] == P[1, 0] == pytest.approx(2 / 6)
    assert fixed[0, 3] and fixed.sum() == 1 and P[2:].sum() == 0


def test_preferential_by_indegree():
    s = _net()
    Y = np.zeros((4, 4))
    names = "abcd"
    for a, b in PAIRS:
        Y[names.index(a), names.index(b)] = 1
    P, fixed, _ = impute_probs(Y, np.array([True, False, False, False]), "preferential")
    # weights in-degree + 1 = 2, 2, 2 for b, c, d; mean respondent out-degree 5/3
    assert P[0] == pytest.approx([0, 5 / 9, 5 / 9, 5 / 9]) and not fixed.any() and P[1:].sum() == 0
    s.run("imputeTies(missing=[a], method='preferential', imputations=200, seed=1)")
    # 200 draws at 5/9: every tie is kept, with its share near 5/9
    assert [t[:2] for t in _ties(s)] == [("a", "b"), ("a", "c"), ("a", "d")]
    assert all(abs(t[2] - 5 / 9) < 0.1 for t in _ties(s))


def test_logit_fit_and_model_reciprocity():
    X = np.ones((8, 1))
    assert _logit_fit(X, np.array([1, 1, 0, 0, 0, 0, 0, 0.]))[0] == pytest.approx(np.log(1 / 3), abs=1e-3)
    # every reported tie is mutual: reciprocity is strongly positive and the
    # model reproduces reconstruction's ties
    s = _net([("b", "c"), ("c", "b"), ("c", "d"), ("d", "c"), ("b", "a"), ("e", "a"), ("e", "d"), ("d", "e")])
    s.run("imputeTies(missing=[a], method='model', imputations=21)")
    assert [t[:2] for t in _ties(s)] == [("a", "b"), ("a", "e")]
    t = _net()
    t.run("addNodeField('dept', VARCHAR, 'x')")
    t.run("a.dept = 'y'")
    assert t.run("imputeTies(missing=[a], method='model', covariates=[dept], name='guess1')")
    assert val(t, "len(guess1 >= 0)") == len(t.graph._edges_list())


def test_respondent_field_errors_and_undo():
    s = _net()
    s.run("addNodeField('respondent', BOOLEAN, True)")
    s.run("a.respondent = false")
    assert len(val(s, "imputeTies()")) == 2
    assert len(s.graph._edges_list()) == 7
    assert s.run("undo()")
    assert len(s.graph._edges_list()) == 5 and "imputed" not in s.graph.edge_schema
    assert not s.run("imputeTies(missing=[a], method='magic')")
    assert not s.run("imputeTies(missing=[a, b, c, d])")
    s.run("a.respondent = true")
    assert not s.run("imputeTies()")
    u = _s()
    imputeties.install(u)
    _edges(u, [("a", "b"), ("b", "c")])
    assert not u.run("imputeTies(missing=[a])")


@pytest.mark.parametrize("method", imputeties.METHODS)
def test_recovers_hidden_friendship_ties(method):
    s = _s()
    imputeties.install(s)
    s.run(f"makeFromGDF({str(DATA / 'org-lawfirm.gdf')!r})")
    s.run("remove(relation != 'friends')")
    g = s.graph
    nodes = g._nodes_list()
    miss = [nodes[i] for i in np.random.default_rng(1).choice(len(nodes), 14, replace=False)]
    hidden = {(e._n1, e._n2) for e in g._edges_list() if e._n1 in miss}
    g.remove([e for e in g._edges_list() if e._n1 in miss])
    density = len(g._edges_list()) / (57 * 70)
    s.ns["miss"] = miss
    got = {(e._n1, e._n2) for e in val(s, f"imputeTies(missing=miss, method={method!r})")}
    # correct guesses well above what random ties at the observed density would give
    assert len(got & hidden) > 1.5 * density * len(got)
