"""Batch BC of docs/archive/PHYS7332_PLAN.md: ergm(target=) from the targets (exact when dyad-independent,
any start graph, directed=), edgecov matrices with names, mutual(by=), b1nodematch/b2nodematch(beta=),
gwb1nsp/gwb2nsp, cugTest's "size" model and reciprocity method=, two-mode graphs as statnet (rows
are the first mode; nodemix cells), and tergm on waves loaded as separate graphs."""
import itertools
import math

import networkx as nx
import numpy as np
import pytest

from tests.test_cnet5052_aa import _s, ev, text


def err(s):
    return "".join(m.get("text", "") for m in s.rec.of("error"))


def _logit(p):
    return math.log(p / (1 - p))


def _two_groups(s, n1=20, n2=10):
    s.run("addNodeField('loc', 'VARCHAR', 'city')")
    for i in range(n1 + n2):
        s.run(f"addNode('v{i}')")
        if i >= n1:
            s.run(f"v{i}.loc = 'sub'")


def test_target_fit_is_exact_and_ignores_the_graph():
    # three dyad classes, three statistics: the MLE solves logit(p_class) exactly
    n1, n2, E, F, M = 20, 10, 40, 30, 28
    cs = E - M
    ss = (F - cs) / 2
    cc = M - ss
    l_cc, l_ss, l_cs = _logit(cc / math.comb(n1, 2)), _logit(ss / math.comb(n2, 2)), _logit(cs / (n1 * n2))
    th1 = (l_ss - l_cc) / 2
    want = {"edges": l_cs - th1, "nodefactor.loc.sub": th1, "nodematch.loc": l_cc - l_cs + th1}
    s = _s()
    _two_groups(s, n1, n2)
    model = '"edges + nodefactor(loc) + nodematch(loc)", target=[%d, %d, %d]' % (E, F, M)
    f = ev(s, f"ergm({model})")
    assert f.coef == pytest.approx(want, abs=1e-6)
    assert "exact" in f.method
    s.run("addEdge('v0', 'v1')")                   # the observed network doesn't matter
    assert ev(s, f"ergm({model})").coef == pytest.approx(want, abs=1e-6)
    # directed= on an edgeless graph: twice the dyads
    f = ev(s, 'ergm("edges + nodematch(loc)", target=[40, 28], directed=true)')
    same = n1 * (n1 - 1) + n2 * (n2 - 1)
    assert f.coef["edges"] == pytest.approx(_logit(12 / (870 - same)), abs=1e-6)
    assert f.coef["edges"] + f.coef["nodematch.loc"] == pytest.approx(_logit(28 / same), abs=1e-6)
    assert not s.run('ergm("edges", target=[1000])') and "can only be from 0 to 435" in err(s)


def test_target_at_a_bound_and_with_a_dependent_term():
    s = _s()
    _two_groups(s, 12, 8)
    f = ev(s, 'ergm("edges + nodematch(loc)", target=[30, 0])')             # no tie within a group
    assert f.coef["nodematch.loc"] == -math.inf
    assert f.coef["edges"] == pytest.approx(_logit(30 / 96), abs=1e-6)
    f = ev(s, 'ergm("edges + nodematch(loc) + mutual", target=[60, 40, 15], directed=true, samples=200, seed=1)')
    assert all(math.isfinite(v) for v in f.coef.values()) and f.coef["mutual"] > 0


def test_edgecov_matrix_with_names():
    s = _s()
    s.run("makeSample('florentine')")
    names = ev(s, "[v.name for v in g.nodes]")
    rng = np.random.default_rng(1)
    X = rng.random((len(names), len(names)))
    X = X + X.T
    s.ns["X"] = X
    s.ns["D"] = {a: {b: X[i, j] for j, b in enumerate(names)} for i, a in reversed(list(enumerate(names)))}

    class Frame:                                   # what edgecov reads of a pandas DataFrame
        def __init__(self, order):
            self.index = self.columns = [names[k] for k in order]
            self.M = X[np.ix_(order, order)]

        def to_numpy(self):
            return self.M
    s.ns["F"] = Frame(rng.permutation(len(names)))
    want = ev(s, 'ergmStats("edgecov(X)")')["edgecov.X"]
    assert ev(s, 'ergmStats("edgecov(D)")')["edgecov.D"] == pytest.approx(want)
    assert ev(s, 'ergmStats("edgecov(F)")')["edgecov.F"] == pytest.approx(want)
    s.ns["B"] = {"nobody": {names[0]: 1}}
    assert not s.run('ergmStats("edgecov(B)")') and "no node named 'nobody'" in err(s)


def test_mutual_by_counts_each_node_of_a_mutual_pair():
    s = _s()
    G = nx.gnp_random_graph(30, 0.15, seed=3, directed=True)
    s.run("addNodeField('sex', 'INTEGER', 0)")
    for v in G:
        s.run(f"addNode('n{v}'); n{v}.sex = {v % 2 + 1}")
    for a, b in G.edges():
        s.run(f"addDirectedEdge(n{a}, n{b})")
    mut = [(a, b) for a, b in G.edges() if a < b and G.has_edge(b, a)]
    want = {f"mutual.by.sex.{k}": sum((a % 2 + 1 == k) + (b % 2 + 1 == k) for a, b in mut) for k in (1, 2)}
    assert ev(s, 'ergmStats("mutual(by=sex) + mutual")') == {**want, "mutual": len(mut)}


def _davis(s):
    s.run("makeSample('davis')")
    s.run("addNodeField('grp', 'VARCHAR', None)")
    s.run("for v in g.nodes: v.grp = 'AB'[len(v.name) % 2] if v.bipartite == 0 else 'xyz'[len(v.name) % 3]")
    B = nx.davis_southern_women_graph()
    grp = {v: ("AB"[len(v) % 2] if d["bipartite"] == 0 else "xyz"[len(v) % 3]) for v, d in B.nodes(data=True)}
    return B, grp, [v for v, d in B.nodes(data=True) if d["bipartite"] == 0]


def test_two_mode_nodematch_with_beta_and_gwb_nsp():
    s = _s()
    B, grp, women = _davis(s)
    events = [v for v in B if v not in women]

    def bmatch(mode, beta):        # half the sum over the other mode's k and k's neighbours i of
        out = 0.0                  # (k's other neighbours with i's value)^beta
        for k in (events if mode is women else women):
            nb = list(B[k])
            out += sum(sum(grp[j] == grp[i] for j in nb if j != i) ** beta for i in nb)
        return out / 2

    def gwnsp(mode, a):
        sp = [len(set(B[x]) & set(B[y])) for x, y in itertools.combinations(mode, 2)]
        return math.exp(a) * sum(1 - (1 - math.exp(-a)) ** k for k in sp)
    st = ev(s, 'ergmStats("b1nodematch(grp) + b2nodematch(grp, beta=0.25) + gwb1nsp(0.5) + gwb2nsp(0.3)", '
               'bipartite=bipartite)')
    assert list(st.values()) == pytest.approx([bmatch(women, 1), bmatch(events, 0.25), gwnsp(women, 0.5),
                                               gwnsp(events, 0.3)], abs=1e-5)
    assert st["b1nodematch.grp"] == sum(len(set(B[x]) & set(B[y])) for x, y in itertools.combinations(women, 2)
                                        if grp[x] == grp[y])
    # the change statistics agree with the statistics (the MPLE runs on them)
    f = ev(s, 'ergm("edges + b1nodematch(grp, beta=0.5) + gwb2nsp(0.5)", bipartite=bipartite, estimate="MPLE")')
    p = f.parts[0][1]
    A = p.y.copy()
    D = p.change_all(A)
    i, j = np.argwhere(p.free & (A == 0))[0]
    B1 = A.copy()
    B1[i, j] = B1[j, i] = 1
    assert p.stats(B1) - p.stats(A) == pytest.approx(D[i, j])
    assert not s.run('ergmStats("b1nodematch(grp, beta=2)", bipartite=bipartite)') and "beta" in err(s)


def test_two_mode_follows_statnet_rows_first(tmp_path):
    (tmp_path / "inc.csv").write_text(",E1,E2,E3\nAnn,1,1,0\nBea,0,1,1\nCat,1,0,0\nDot,0,0,1\n")
    s = _s()
    assert s.run(f"makeFromCSV({str(tmp_path / 'inc.csv')!r})")
    assert ev(s, "kind.distinct") == ["row", "column"]
    assert ev(s, "[v.name for v in g.nodes][:4]") == ["Ann", "Bea", "Cat", "Dot"]
    assert ev(s, "twoModeStats(kind)")["U"] == 4                    # rows are the first side
    st = ev(s, 'ergmStats("b1star(2) + b2star(2)", bipartite=kind)')
    assert st == {"b1star2": 2, "b2star2": 3}                       # Ann and Bea have 2 ties; E1, E2, E3 do
    # nodemix on a two-mode network: a first-mode value by a second-mode value, column by column
    s.run("addNodeField('m', 'VARCHAR', None)")
    s.run("Ann.m = Cat.m = 'A'; Bea.m = Dot.m = 'B'; E1.m = E2.m = 'x'; E3.m = 'y'")
    assert ev(s, 'ergmStats("nodemix(m, levels2=true)", bipartite=kind)') == \
        {"mix.m.A.x": 3, "mix.m.B.x": 1, "mix.m.A.y": 0, "mix.m.B.y": 2}
    # b1factor's levels are the first mode's values only
    assert list(ev(s, 'ergmStats("b1factor(m)", bipartite=kind)')) == ["b1factor.m.B"]


def test_cug_size_model_and_reciprocity_method():
    s = _s()
    G = nx.gnp_random_graph(25, 0.1, seed=2, directed=True)
    for v in G:
        s.run(f"addNode('n{v}')")
    for a, b in G.edges():
        s.run(f"addDirectedEdge(n{a}, n{b})")
    obs = ev(s, "reciprocity(method='dyadic.nonnull')")
    t = ev(s, "cugTest('reciprocity', models=['density', 'size'], method='dyadic.nonnull', samples=300)")
    assert t[0]["observed"] == pytest.approx(obs, abs=1e-4)
    assert t[1]["nullMean"] == pytest.approx(1 / 3, abs=0.02)        # p = 1/2: M / (M + A) = .25 / .75
    assert "reciprocity (dyadic.nonnull)" in text(s)
    assert not s.run("cugTest('transitivity', method='dyadic')") and 'for "reciprocity"' in err(s)


def test_tergm_reads_waves_loaded_as_separate_graphs(tmp_path):
    rng = np.random.default_rng(4)
    n = 15
    W = [rng.random((n, n)) < 0.2]
    W.append(np.where(W[0], rng.random((n, n)) < 0.6, rng.random((n, n)) < 0.1))
    for k, Y in enumerate(W):
        rows = ["source,target"] + [f"p{i},p{j}" for i, j in zip(*np.nonzero(Y)) if i != j]
        (tmp_path / f"w{k}.csv").write_text("\n".join(rows) + "\n")
    s = _s()
    for k in range(2):
        assert s.run(f"makeFromCSV({str(tmp_path / f'w{k}.csv')!r}, directed=true); saveState('w{k}')")
    Y0, Y1 = (np.where(np.eye(n, dtype=bool), False, Y) for Y in W)
    # only nodes in both waves count
    keep = (Y0.any(0) | Y0.any(1)) & (Y1.any(0) | Y1.any(1))
    y0, y1 = Y0[np.ix_(keep, keep)], Y1[np.ix_(keep, keep)]
    off = ~np.eye(keep.sum(), dtype=bool)
    formed = (y1 & ~y0 & off).sum() / (~y0 & off).sum()
    kept = (y1 & y0).sum() / y0.sum()
    f = ev(s, 'tergm("Form(edges) + Persist(edges)", states=["w0", "w1"])')
    assert list(f.coef.values()) == pytest.approx([_logit(formed), _logit(kept)], abs=1e-6)


def test_directed_transitivity_by_matrices_equals_the_loop():
    from guess.inference import _directed_triangles
    for n, p, s in [(60, .1, 1), (200, .5, 2)]:
        G = nx.gnp_random_graph(n, p, seed=s, directed=True)
        G.add_edge(1, 1)
        paths = [(i, k) for j in G for i in G.pred[j] for k in G.succ[j] if k != i]
        assert _directed_triangles(G, "transitivity") == sum(G.has_edge(i, k) for i, k in paths) / len(paths)
