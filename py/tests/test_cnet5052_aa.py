"""Batch AA of docs/archive/CNET5052_PLAN.md: small fixes and awkward calls found checking the CNET 5052
course (sbmClusters' default count, `a(); b();`, iterable cugTest, shortestPath hops,
nodeRegression without permutations, triadCensus' G(n, p) null, generator usage, named constant
columns, bbnam count data and disagreeing chains)."""
import math

import numpy as np
import pytest

from guess import Session
from tests.test_gython import Recorder


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def ev(s, code):
    s.rec.msgs.clear()
    assert s.run(f"__r = {code}"), s.rec.of("error")
    return s.ns["__r"]


def text(s):
    return "".join(m["text"] for m in s.rec.of("text"))


def test_sbm_clusters_chooses_the_count_by_default():
    s = _s()
    s.run("makeSample('karate')")
    b = ev(s, "sbmClusters()")
    assert len(b) == 1 and b.dl == pytest.approx(222.8901, abs=1e-3)        # graph-tool's karate DL
    assert "by minimum description length" in text(s)
    assert len(ev(s, "sbmClusters(2)")) == 2


def test_semicolon_hides_every_value_on_the_row():
    s = _s()
    s.rec.msgs.clear()
    assert s.run("1; 2;") and not s.rec.of("out")
    assert s.run("1; 2") and len(s.rec.of("out")) == 2


def test_cug_test_rows_iterate():
    s = _s()
    s.run("makeSample('karate')")
    c = ev(s, "cugTest('transitivity', samples=20)")
    assert [r["model"] for r in c] == ["density", "degrees"] and len(c) == 2 and c[0]["observed"] > 0
    assert set(c.draws) == {"density", "degrees"}


def test_shortest_path_hops():
    s = _s()
    s.run("makeSample('karate')")
    p = ev(s, "shortestPath(g.nodes[16], g.nodes[25])")
    # nx.shortest_path_length(nx.karate_club_graph(), 16, 25) == 4
    assert p.hops == 4 and len(p) == 9
    s.run("addNode('lonely')")
    assert ev(s, "shortestPath(g.nodes[0], lonely)").hops is None


def test_node_regression_without_permutations():
    s = _s()
    s.run("makeSample('karate')")
    r = ev(s, "nodeRegression(degree, [betweenness], permutations=0)")
    assert r["permutations"] == 0 and r["coefficients"]["betweenness"]["p"] is None and r["r2"] > 0.5
    assert r["r2"] == ev(s, "nodeRegression(degree, [betweenness], permutations=5)")["r2"]


def test_triad_census_gnp_null():
    # G(n, p) with p = m / C(n, 2): E[triangles] = C(n, 3) p^3, and the edge count varies
    s = _s()
    s.run("makeSimpleRandom(40, 120)")
    t = ev(s, "triadCensus(trials=300, null='gnp', show=false)")
    p = 120 / 780
    assert t["300"]["random"] == pytest.approx(math.comb(40, 3) * p ** 3, abs=3)
    man = ev(s, "triadCensus(trials=300, null='man', show=false)")
    assert t["300"]["sd"] > 1.3 * man["300"]["sd"]                  # G(n, m) spreads less
    # directed: each ordered pair on its own, so a pair is mutual with chance p^2
    s.run("makeSimpleDirectedRandom(30, 90)")
    t = ev(s, "triadCensus(trials=200, null='gnp', show=false)")
    p = 90 / 870
    assert t["102"]["random"] == pytest.approx(math.comb(30, 3) * 3 * p ** 2 * (1 - p) ** 4, abs=4)


def test_generator_usage_names_the_problem():
    s = _s()
    assert not s.run("makeErdosRenyiRandom(30, .1, layout=false)")
    assert "has no layout=" in str(s.rec.of("error")[-1])
    assert not s.run("makeErdosRenyiRandom(30)")
    assert "usage: makeErdosRenyiRandom(nodes, p, directed=false) (missing" in str(s.rec.of("error")[-1])


def test_partial_correlations_name_the_constant_column(tmp_path):
    rng = np.random.default_rng(0)
    f = tmp_path / "x.csv"
    f.write_text("a,b,flat\n" + "\n".join(f"{x:.3f},{y:.3f},1" for x, y in rng.normal(size=(40, 2))))
    s = _s()
    assert not s.run(f"makeFromPartialCorrelations({str(f)!r}, method='correlation')")
    assert "no variation in flat" in str(s.rec.of("error")[-1])


def _counts(s, rounds, em, ep, seed):
    """A 10-node true network; each pair reported in k of `rounds` rounds (miss em, invent ep)."""
    rng = np.random.default_rng(seed)
    s.run("makeSimpleRandom(10, 16)\nEdge.c = 0")
    true = {tuple(sorted((e._n1._id, e._n2._id))) for e in s.graph._edges_list()}
    nodes = s.graph._nodes_list()
    for e in list(s.graph._edges_list()):
        s.graph.remove([e])
    for i in range(10):
        for j in range(i + 1, 10):
            k = int(rng.binomial(rounds, 1 - em if (nodes[i]._id, nodes[j]._id) in true else ep))
            if k:
                s.graph.addEdge(nodes[i], nodes[j], False).c = k
    return true


def test_bbnam_count_data():
    s = _s()
    _counts(s, 30, 0.2, 0.2, 1)
    ks = {tuple(sorted((e._n1._name, e._n2._name))): e.c for e in s.graph._edges_list()}
    ev(s, "bbnam(c, 'fixed', rounds=30, em=0.2, ep=0.2, threshold=0)")
    # the exact posterior: log odds k log((1-em)/ep) + (N-k) log(em/(1-ep)), prior 1/2
    for e in s.graph._edges_list():
        k = ks[tuple(sorted((e._n1._name, e._n2._name)))]
        assert e.probability == pytest.approx(1 / (1 + math.exp(-(k * math.log(4) + (30 - k) * math.log(0.25)))))
    s.run("use('main')")
    assert not s.run("bbnam(c, rounds=30)")                           # the actor model needs named observers


def test_bbnam_warns_when_chains_disagree():
    s = _s()
    _counts(s, 30, 0.2, 0.2, 1)
    r = ev(s, "bbnam(c, 'pooled', rounds=30, seed=0)")
    assert r["em"] == pytest.approx(0.2, abs=0.05) and "chains disagree" not in text(s)
    s.run("use('main')")
    ev(s, "bbnam(c, 'pooled', rounds=30, emprior=(1, 1), epprior=(1, 1), seed=0)")
    assert "chains disagree" in text(s)
