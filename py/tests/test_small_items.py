"""statnet workshop gaps 18, 20, 21, 24, 25 and relationalEvents(nodes="all"): R numbers
from ergm 4.12 summary(), sna's dyad.census/grecip and relevent's rem.dyad (the relevent
workshop's WTC fits) on the same data."""
from pathlib import Path

import numpy as np
import pytest

from guess import Session
from guess.ergm import ClosedTies
from tests.test_gython import Recorder

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"
# a made-up factor on flobusiness (alphabetical order), as given to R
GRP = ["a", "b", "a", "c", "b", "a", "a", "c", "b", "a", "a", "b", "c", "a", "b", "a"]


def load(name):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run(f"makeFromGDF({str(DATA / name)!r})"), rec.of("error")
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.rec.of("error")
    return s.ns["__v"]


@pytest.fixture(scope="module")
def monks():
    return load("sampson.gdf")


@pytest.fixture(scope="module")
def flo():
    s = load("florentine-business.gdf")
    assert s.run('addNodeField("grp", VARCHAR, "")')
    for n, v in zip(sorted(s.graph.nodes, key=lambda x: x.name), GRP):
        n.grp = v
    return s


# ---- gap 21: small terms and options -------------------------------------------------

def test_new_terms_match_r_directed(monks):
    assert val(monks, 'ergmStats("transitiveties + cyclicalties")') == {"transitiveties": 69, "cyclicalties": 62}
    mm = val(monks, 'ergmStats("mm(group)")')
    assert list(mm.items())[:2] == [("mm[group=Outcasts,group=Loyal]", 1), ("mm[group=Turks,group=Loyal]", 5)]
    assert len(mm) == 8 and mm["mm[group=Turks,group=Turks]"] == 30
    assert val(monks, 'ergmStats("mm(group, levels2=true)")')["mm[group=Loyal,group=Loyal]"] == 23
    assert list(val(monks, 'ergmStats("mm(group, levels2=[-1, -2])")'))[0] == "mm[group=Turks,group=Loyal]"
    assert val(monks, 'ergmStats("nodemix(group, levels2=true)")')["mix.group.Loyal.Loyal"] == 23
    by = val(monks, 'ergmStats("idegree([1, 2], by=group) + odegree(2, by=group)")')
    assert by["ideg2.group.Loyal"] == 2 and by["ideg2.group.Outcasts"] == 1 and by["odeg2.group.Turks"] == 0
    assert len(by) == 9


def test_new_terms_match_r_undirected(flo):
    assert val(flo, 'ergmStats("transitiveties + cyclicalties")') == {"transitiveties": 12, "cyclicalties": 12}
    assert val(flo, 'ergmStats("mm(grp)")') == {"mm[grp=a,grp=b]": 7, "mm[grp=b,grp=b]": 0, "mm[grp=a,grp=c]": 4,
                                                "mm[grp=b,grp=c]": 1, "mm[grp=c,grp=c]": 1}
    assert val(flo, 'ergmStats("nodemix(grp, levels2=true)")')["mix.grp.a.a"] == 2
    got = val(flo, 'ergmStats("absdiff(wealth, pow=2) + absdiff(wealth, pow=0.5) + absdiff(wealth)")')
    assert got == pytest.approx({"absdiff2.wealth": 27689, "absdiff0.5.wealth": 81.19437, "absdiff.wealth": 521})
    assert val(flo, 'ergmStats("degree([0, 1, 2], by=grp)")') == {
        "deg0.grp.a": 1, "deg1.grp.a": 3, "deg2.grp.a": 2, "deg0.grp.b": 3, "deg1.grp.b": 0, "deg2.grp.b": 0,
        "deg0.grp.c": 1, "deg1.grp.c": 0, "deg2.grp.c": 0}
    # R: nodefactor.g.b 8, .c 7 (-LARGEST); .a 15 (LARGEST); nodematch.g.b 0, .c 1 (diff, -LARGEST)
    assert val(flo, 'ergmStats("nodefactor(grp, levels=-LARGEST) + nodematch(grp, diff=true, levels=-LARGEST)")') == {
        "nodefactor.grp.b": 8, "nodefactor.grp.c": 7, "nodematch.grp.b": 0, "nodematch.grp.c": 1}
    assert val(flo, 'ergmStats("nodefactor(grp, levels=LARGEST)")') == {"nodefactor.grp.a": 15}
    assert val(flo, 'ergmStats("nodefactor(grp, levels=-SMALLEST)")') == {"nodefactor.grp.a": 15,
                                                                          "nodefactor.grp.b": 8}
    # the code form reads the same
    assert val(flo, "ergmStats(nodefactor(grp, levels=-LARGEST) + mm(grp, levels2=[2]))") == {
        "nodefactor.grp.b": 8, "nodefactor.grp.c": 7, "mm[grp=a,grp=b]": 7}


@pytest.mark.parametrize("directed", [True, False])
@pytest.mark.parametrize("cyclical", [False, True])
def test_closed_ties_change_statistics(directed, cyclical):
    def stat(A):
        P = A @ A
        M = A * ((P.T if cyclical and directed else P) > 0)
        return M.sum() if directed else M.sum() / 2
    rng = np.random.default_rng(3)
    t = ClosedTies(["x"], cyclical)
    for _ in range(5):
        A = (rng.random((8, 8)) < 0.35).astype(float)
        np.fill_diagonal(A, 0)
        if not directed:
            A = np.triu(A, 1) + np.triu(A, 1).T
        every = t.all(A, directed)[..., 0]
        for i in range(8):
            for j in range(8):
                if i != j:
                    on, off = A.copy(), A.copy()
                    on[i, j] = off[i, j] = 0
                    if not directed:
                        on[j, i] = off[j, i] = 0
                    on[i, j] = 1
                    if not directed:
                        on[j, i] = 1
                    want = stat(on) - stat(off)
                    assert every[i, j] == want and t.one(A, i, j, directed)[0] == want


def test_transitiveties_fit_near_r(monks):
    # R ergm 4.12 (MCMC): edges -1.894, mutual 2.513, transitiveties 0.513, cyclicalties -0.450
    f = val(monks, 'ergm("edges + mutual + transitiveties + cyclicalties")')
    want = {"edges": -1.894, "mutual": 2.513, "transitiveties": 0.513, "cyclicalties": -0.450}
    assert f.coef == pytest.approx(want, abs=0.15)


# ---- gap 20: registerTerm ----------------------------------------------------------

@pytest.fixture
def forget_terms():
    from guess import ergm
    yield
    for name in ("closedties_t", "outdeg_t"):        # the registry is per process: other tests list the terms
        ergm.USER_TERMS.pop(name, None)
        ergm.TERM_DOCS.pop(name, None)


def test_register_term(monks, forget_terms):
    s = monks
    assert s.run('''
def closed(A):
    """ties closed by a two-path"""
    return (A * ((A @ A) > 0)).sum()
registerTerm("closedties_t", closed)
registerTerm("outdeg_t", lambda A, k: (A.sum(1) >= k).sum(), lambda A, i, j, k: float(A[i].sum() + 1 == k))
'''), s.rec.of("error")
    assert val(s, 'ergmStats("closedties_t + outdeg_t(4) + outdeg_t(5)")') == {
        "closedties_t": 69, "outdeg_t.4": val(s, "ergmStats(odegrange(4))")["odeg4+"],
        "outdeg_t.5": val(s, "ergmStats(odegrange(5))")["odeg5+"]}
    assert val(s, "ergmStats(edges + closedties_t)") == {"edges": 88, "closedties_t": 69}       # code form
    mine = val(s, "ergm(edges + mutual + closedties_t, seed=1)")
    theirs = val(s, "ergm(edges + mutual + transitiveties, seed=1, engine=\"python\")")
    assert list(mine.coef.values()) == pytest.approx(list(theirs.coef.values()))
    fitted = val(s, 'ergm("edges + outdeg_t(5)", estimate="MPLE")')
    assert "outdeg_t.5" in fitted.coef
    assert s.run("simulateERGM(__v, seed=2)") and s.run("undo()"), s.rec.of("error")
    assert val(s, "ergmGOF(__v, samples=5)").value[0]["statistic"] == "model edges"
    assert not s.run('registerTerm("edges", closed)')
    assert "built-in" in s.rec.of("error")[-1]["text"]


# ---- gap 18: GOF chart --------------------------------------------------------------

def test_gof_chart(flo):
    before = len(flo.rec.of("vega"))
    rows = val(flo, 'ergmGOF(ergm("edges + degree(1)"), samples=10, chart=true)').value
    assert all("_sims" not in r for r in rows)
    msg = flo.rec.of("vega")[-1]
    assert len(flo.rec.of("vega")) == before + 1 and msg["title"] == "Goodness of fit"
    data = msg["spec"]["data"]["values"]
    assert {d["panel"] for d in data} == {"model", "degree", "esp", "distance"}
    obs = [d for d in data if "observed" in d]
    assert len(obs) == len(rows) and len(data) == len(rows) * 11
    assert [m["mark"]["type"] for m in msg["spec"]["spec"]["layer"]] == ["boxplot", "line"]
    val(flo, 'ergmGOF(ergm("edges"), samples=3)')
    assert len(flo.rec.of("vega")) == before + 1          # no chart unless asked


# ---- gap 24: dyad census, grecip, copyLayout ------------------------------------------

def test_dyad_census_and_grecip(monks, flo):
    assert val(monks, "dyadCensus()") == {"mutual": 28, "asymmetric": 32, "null": 93}
    want = {"dyadic": 0.7908497, "dyadic.nonnull": 0.4666667, "edgewise": 0.6363636, "edgewise.lrr": 0.7942632,
            "correlation": 0.4895746}
    for m, v in want.items():
        assert val(monks, f"reciprocity({m!r})") == pytest.approx(v, abs=1e-7)
    assert val(flo, "dyadCensus()") == {"mutual": 15, "asymmetric": 0, "null": 105}
    assert val(flo, 'reciprocity("dyadic")') == 1 and val(flo, 'reciprocity("correlation")') == pytest.approx(1)


def test_copy_layout():
    s = load("sampson.gdf")
    assert s.run('v = g.getNodeByName("Gregory"); v.x = 11; v.y = 22')
    assert s.run(f'newGraph("other"); makeFromGDF({str(DATA / "sampson.gdf")!r}); randomLayout()')
    assert s.run('copyLayout("main")'), s.rec.of("error")
    v = s.graph.getNodeByName("Gregory")
    assert (v.x, v.y) == (11, 22)
    assert not s.run('copyLayout("nowhere")')


# ---- gap 25: layoutStates(layout=, weight=), movie names -------------------------------

def test_layout_states_choices():
    s = load("sampson.gdf")
    assert s.run('saveState("a"); remove(g.edges[:30]); saveState("b")')
    rows = val(s, 'layoutStates(layout="circle")').value
    assert [r["state"] for r in rows] == ["a", "b"] and list(s.graph.states) == ["a", "b"]
    assert rows[1]["moved"] == 0                                 # a circle doesn't depend on the ties
    assert val(s, "layoutStates(layout=frLayout)").value[1]["moved"] > 0
    # one heavy tie: as a length it pushes its ends apart, as a similarity it pulls them together
    s = load("sampson.gdf")
    assert s.run('addEdgeField("w", DOUBLE, 1.0); e = g.edges[0]; e.w = 20; saveState("a")')
    e = s.graph.edges[0]

    def gap(**kw):
        args = ", ".join(f"{k}={v}" for k, v in kw.items())
        assert s.run(f"layoutStates(states=['a'], weight=w, {args})"), s.rec.of("error")
        p = s.graph.states["a"].nodes
        return np.hypot(p[e.node1]["x"] - p[e.node2]["x"], p[e.node1]["y"] - p[e.node2]["y"])
    assert gap(similarity="false") > 3 * gap(similarity="true")
    assert not s.run("layoutStates(layout=circleLayout, weight=w)")


def test_movie_names():
    s = load("sampson.gdf")
    for given, sent in (("a.gif", "a.gif"), ("b.mp4", "b.mp4"), ("c.avi", "c.webm")):
        assert s.run(f"startMovie(10, {given!r}); stopMovie()")
        assert [m for m in s.rec.of("movie") if m["op"] == "start"][-1]["name"] == sent


# ---- relationalEvents(nodes="all") ----------------------------------------------------

def test_relational_events_all_nodes():
    s = load("wtc-police-calls.gdf")
    one = val(s, 'relationalEvents(order, stats=["CovInt(icr)"], nodes="all")')
    assert one["nodes"] == 37
    assert one["coefficients"]["CovInt(icr)"]["coef"] == pytest.approx(2.1045, abs=1e-4)
    assert one["bic"] == pytest.approx(6200.17, abs=0.01)
    full = val(s, 'relationalEvents(order, stats=["CovInt(icr)", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", '
                  '"RSndSnd", "NTDegRec"], nodes="all")')         # the workshop's wtcfit6
    got = {k: v["coef"] for k, v in full["coefficients"].items()}
    assert got == pytest.approx({"CovInt(icr)": 0.7073, "PSAB-BA": 5.3258, "PSAB-BY": 1.8602, "PSAB-AY": 1.6481,
                                 "RRecSnd": 2.0290, "RSndSnd": 0.8712, "NTDegRec": 3.1345}, abs=1e-3)
    assert full["bic"] == pytest.approx(2319.49, abs=0.01)
    assert val(s, 'relationalEvents(order, stats=["CovInt(icr)"])')["nodes"] == 35      # default unchanged
    assert not s.run('relationalEvents(order, stats=["CovInt(icr)"], nodes=["p1", "p2"])')
