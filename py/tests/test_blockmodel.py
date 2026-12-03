import itertools

import numpy as np
import pytest

from guess import blockmodel
from guess.blockmodel import _State, fit, parse_model
from tests.test_small_batch import _s, ev


def _graph(s, n, ties, directed):
    code = ["g.clear()"] + [f"addNode('n{i}')" for i in range(n)]
    add = "addDirectedEdge" if directed else "addEdge"
    code += [f"{add}('n{a}', 'n{b}')" for a, b in ties]
    assert s.run("\n".join(code)), s.rec.of("error")
    blockmodel.install(s)


def _planted(sizes, image, rng=None, flips=0):
    labels = np.repeat(np.arange(len(sizes)), sizes)
    n = len(labels)
    A = np.array([[float(i != j and image[labels[i]][labels[j]] == "com") for j in range(n)] for i in range(n)])
    if flips:
        for _ in range(flips):
            i, j = rng.choice(n, 2, replace=False)
            A[i, j] = 1 - A[i, j]
    return labels, A


def test_recovers_planted_structural_blocks_directed():
    image = [["com", "nul", "com"], ["nul", "com", "nul"], ["com", "com", "nul"]]
    labels, A = _planted([6, 5, 4], image)
    s = _s()
    _graph(s, len(labels), [(i, j) for i, j in zip(*np.nonzero(A))], True)
    r = ev(s, "blockmodel(3, 'structural', restarts=10)")
    assert r.error == 0 and r.directed and r.sizes == [6, 5, 4]
    got = [{int(x.name[1:]) for x in c} for c in r.clusters]
    assert got == [set(range(6)), set(range(6, 11)), set(range(11, 15))]
    assert r.image == image
    f = s.graph.node_schema["block"]
    assert f.categorical and f.type == "INTEGER"
    assert "error 0" in repr(r) and "com" in repr(r)


def test_noisy_structure_has_small_error():
    image = [["com", "nul", "com"], ["nul", "com", "nul"], ["com", "com", "nul"]]
    labels, A = _planted([8, 7, 6], image, np.random.default_rng(1), flips=4)
    k, allowed, _ = parse_model("structural", 3)
    err, got, img = fit(A, k, allowed, restarts=10, seed=0)
    assert err <= 4
    # the planted partition, up to relabelling
    assert len({(a, b) for a, b in zip(labels, got)}) == 3


def test_regular_star_of_stars():
    ties = [(0, h) for h in (1, 2, 3)]
    leaf = 4
    for h, m in ((1, 2), (2, 3), (3, 5)):
        for _ in range(m):
            ties.append((h, leaf))
            leaf += 1
    s = _s()
    _graph(s, leaf, ties, True)           # boss -> managers -> workers
    r = ev(s, "blockmodel(3, 'regular', restarts=50)")
    assert r.error == 0 and r.directed
    assert {frozenset(int(x.name[1:]) for x in c) for c in r.clusters} == \
        {frozenset([0]), frozenset([1, 2, 3]), frozenset(range(4, leaf))}
    # structural equivalence can't fit it: leaves of different hubs differ
    assert ev(s, "blockmodel(3, 'structural', restarts=20)").error > 0


def test_user_model_core_periphery():
    core = range(5)
    ties = [(a, b) for a, b in itertools.combinations(core, 2)]
    ties += [(p, p % 5) for p in range(5, 15)] + [(p, (p + 2) % 5) for p in range(5, 15, 3)]
    s = _s()
    _graph(s, 15, ties, False)
    r = ev(s, "blockmodel(model=[['com', 'dnc'], ['dnc', 'nul']], restarts=10, name='cp')")
    assert r.error == 0 and r.image == [["com", "dnc"], ["dnc", "nul"]]
    assert {int(x.name[1:]) for x in r.clusters[0]} == set(core)      # row 0 of the model is the core
    assert all(x.cp == (0 if int(x.name[1:]) < 5 else 1) for x in s.graph._nodes_list())
    # a list of allowed types per cell
    r = ev(s, "blockmodel(model=[[['com', 'den'], 'dnc'], ['dnc', 'nul']], restarts=10)")
    assert r.error == 0


def test_relocation_reaches_the_brute_force_optimum():
    rng = np.random.default_rng(3)
    for model in ("structural", "regular", [["rre", "cdo"], ["rdo", ["cre", "nul"]]], [["den", "dnc"], ["com", "reg"]]):
        A = (rng.random((8, 8)) < 0.35).astype(float)
        np.fill_diagonal(A, 0)
        k, allowed, _ = parse_model(model, 2)
        best = min(_State(A, np.array(lab), k, allowed, 0.5).total()
                   for lab in itertools.product(range(k), repeat=8) if len(set(lab)) == k)
        err, labels, _ = fit(A, k, allowed, restarts=30, seed=0)
        assert err == best
        # incremental counts match a fresh computation
        st = _State(A, np.zeros(8, int) + np.arange(8) % 2, k, allowed, 0.5)
        for v, b in ((0, 1), (3, 0), (5, 1)):
            st.move(v, b)
        assert st.total() == _State(A, st.labels, k, allowed, 0.5).total()


def test_bad_models_explain_themselves():
    s = _s()
    blockmodel.install(s)
    for code, msg in (("blockmodel(model=[['com', 'nul']])", "square"),
                      ("blockmodel(model=[['com', 'xyz'], ['nul', 'nul']])", "unknown block type 'xyz'"),
                      ("blockmodel(3, model=[['com', 'nul'], ['nul', 'nul']])", "doesn't match"),
                      ("blockmodel(model='equivalence')", "structural"),
                      ("blockmodel(model=[['com', []], ['nul', 'nul']])", "allows no block type"),
                      ("blockmodel(0)", "count")):
        assert not s.run(code), code
        assert msg in s.rec.of("error")[-1]["summary"], (code, s.rec.of("error")[-1]["summary"])
