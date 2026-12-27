"""Multilayer and multi-network ERGMs (STATNET_PLAN step 5, ergm.multi): layers= an edge
field's values (L, layer logic, CMBL, mutualL, twostarL), networks= a node field (N with
network covariates, gofN-style GOF). R numbers: ergm 4.12 / ergm.multi 0.3.0 on the
same repo files (Layer() of one network per relation value; Networks() of emon's 7)."""
from pathlib import Path

import pytest

from tests.test_small_batch import _s, ev

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


def _load(name):
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / name)!r})"), s.rec.of("error")
    return s


@pytest.fixture(scope="module")
def ht():
    return _load("org-hightech.gdf")


@pytest.fixture(scope="module")
def emon():
    return _load("emon.gdf")


def test_layer_statistics_match_r_and_hand_counts(ht):
    st = ev(ht, 'ergmStats("L(edges, advice) + L(edges, ~advice|friends) + L(edges, advice & friends) '
                '+ L(~edges, ~advice&!friends) + L(edges, xor(advice, friends)) + L(edges, t(advice) & friends) '
                '+ L(edges, (advice + friends + reports) > 1) + L(edges, c(~advice, ~friends)) + L(edges, ~.) '
                '+ L(mutual, friends) + L(triangle, advice) + L(gwesp(0.5), advice | friends) + CMBL() '
                '+ CMBL([advice, friends]) + mutualL([advice, friends]) + mutual '
                '+ twostarL([advice, friends], \\"out\\") + twostarL([advice, friends], \\"in\\") '
                '+ twostarL([advice, friends], \\"path\\", distinct=false) + L(edges, \\"3\\")", layers=relation)')
    assert list(st)[:4] == ["L(advice)~edges", "L(advice|friends)~edges", "L(advice&friends)~edges",
                            "L(advice&!friends)~edges"]
    assert "twostarL(advice<>friends,distinct)" in st and "L((advice,friends))~edges" in st
    assert list(st.values()) == pytest.approx([190, 232, 60, 130, 172, 51, 69, 292, 312, 23, 1174, 373.827076,
                                               -242.793316, -119.221315, 51, 68, 807, 918, 881, 20])
    ties = {}
    for e in ht.graph._edges_list():                  # by hand: the dyads of each relation
        ties.setdefault(e.relation, set()).add((e._n1._name, e._n2._name))
    a, f = ties["advice"], ties["friends"]
    assert (len(a), len(a | f), len(a & f), len(a - f)) == (190, 232, 60, 130)
    assert len({(j, i) for i, j in a} & f) == 51 == st["L(advice,friends)~mutual"]


def test_layer_errors(ht):
    for code, msg in (("ergmStats(L(edges, friends))", "layers=field"), ("ergmStats(N(edges))", "networks=field"),
                      ("ergmStats(L(edges, nope), layers=relation)", "no layer 'nope'"),
                      ("ergmStats(mutualL([advice]), layers=relation)", "2 layers")):
        assert not ht.run(code) and msg in ht.rec.of("error")[-1]["summary"]


def test_multilayer_fits_match_r(ht):
    lf = _load("org-lawfirm.gdf")
    f = ev(lf, 'ergm("L(edges, advice) + L(edges, cowork) + L(edges, friends) '
               '+ L(nodematch(practice), [advice, cowork, friends])", layers=relation)')
    assert "maximum likelihood" in f.method                # dyad-independent: exact, as R
    assert list(f.coef.values()) == pytest.approx([-2.1751, -1.8963, -2.7067, 1.1051], abs=1e-4)
    assert list(f.se.values()) == pytest.approx([0.0497, 0.0470, 0.0562, 0.0477], abs=1e-4)
    f = ev(ht, 'ergm("L(edges, advice) + L(edges, friends) + L(edges, reports) + CMBL()", layers=relation, '
               'loglik=false, seed=2)')
    r = [0.5233, -0.7136, -2.9402, 0.9316]            # R (MCMC); its SEs 0.17, 0.14, 0.24, 0.16
    assert list(f.coef.values()) == pytest.approx(r, abs=0.3)


def test_one_layer_or_one_network_is_the_single_network_fit(ht):
    s = _load("org-hightech.gdf")
    assert s.run("Node.net = 'all'\nEdge.one = 'x'"), s.rec.of("error")
    kw = "samples=100, seed=3, loglik=false, engine='python'"     # one sampler: L() has no compiled version
    single = ev(s, f'ergm("edges + mutual", {kw})')
    pooled = ev(s, f'ergm("N(edges + mutual)", networks=net, {kw})')
    layered = ev(s, f'ergm("L(edges + mutual)", layers=one, {kw})')
    assert list(pooled.coef) == ["N(1)~edges", "N(1)~mutual"] and list(layered.coef) == ["L(.)~edges", "L(.)~mutual"]
    assert list(pooled.coef.values()) == pytest.approx(list(single.coef.values()), abs=1e-9)
    assert list(layered.coef.values()) == pytest.approx(list(single.coef.values()), abs=1e-9)


def test_network_statistics_and_fit_match_r(emon):
    assert emon.run("Node.region = ''\nfor v in g.nodes: v.region = 'plains' if v.network in "
                    "('Cheyenne', 'Texas', 'Wichita') else 'other'"), emon.rec.of("error")
    st = ev(emon, 'ergmStats("N(edges) + N(edges, ~log(n)) + N(edges, ~I(n<=20)+I(n>=25)) + N(mutual, ~0+factor(network)) '
                  '+ N(edges+mutual, ~region) + N(triangle) + N(nodematch(sponsorship)) + N(density)", networks=network)')
    # a name R repeats (each N's intercept) gets .1, .2, ... as R's make.unique
    assert list(st)[:6] == ["N(1)~edges", "N(1)~edges.1", "N(log(n))~edges", "N(1)~edges.2", "N(I(n <= 20)TRUE)~edges",
                            "N(I(n >= 25)TRUE)~edges"]
    assert "N(factor(network)Texas)~mutual" in st and "N(regionplains)~mutual" in st
    assert list(st.values()) == pytest.approx([840, 840, 2556.770058, 840, 413, 309, 24, 38, 42, 13, 28, 57, 42, 840,
                                               418, 244, 123, 4235, 223, 2.215327])
    f = ev(emon, 'ergm("N(edges, ~log(n)) + N(nodematch(sponsorship))", networks=network)')
    assert list(f.coef.values()) == pytest.approx([2.3998, -1.0818, 0.2597], abs=1e-4)
    # the formula form: ~ means the model's n even when the session has an n of its own
    assert emon.run("for n in g.nodes: pass"), emon.rec.of("error")
    f2 = ev(emon, "ergm(N(edges, ~log(n)) + N(nodematch(sponsorship)), networks=network)")
    assert list(f2.coef.values()) == pytest.approx(list(f.coef.values()), abs=1e-12)
    assert list(f.se.values()) == pytest.approx([0.5802, 0.1893, 0.0957], abs=1e-4)
    emon.ns["fe"] = f
    g = ev(emon, "ergmGOF(fe, samples=20)").value
    rows = {r["statistic"]: r for r in g}
    assert rows["Cheyenne edges"]["observed"] == 83 and rows["Cheyenne edges"]["pearson"] is not None
    assert "Wichita nodematch.sponsorship" in rows
    g = ev(emon, "ergmGOF(fe, samples=10, GOF=triangle)").value
    assert [r["statistic"] for r in g if r["statistic"].endswith("triangle")][:1] == ["Cheyenne triangle"]
    assert not emon.run("ergm(N(edges), networks=sponsorship)")     # ties cross its values
    assert "different networks" in emon.rec.of("error")[-1]["summary"]


def test_simulate_a_multilayer_fit_writes_the_layers(ht):
    s = _load("org-hightech.gdf")
    f = ev(s, 'ergm("L(edges, advice) + L(edges, friends) + L(edges, reports)", layers=relation)')
    s.ns["fl"] = f
    rows = ev(s, "simulateERGM(fl, count=2)").value
    assert list(rows[0])[1:] == ["L(advice)~edges", "L(friends)~edges", "L(reports)~edges"]
    assert s.run("simulateERGM(fl, seed=4)"), s.rec.of("error")
    after = ev(s, 'ergmStats("L(edges, advice) + L(edges, friends) + L(edges, reports)", layers=relation)')
    assert after != {"L(advice)~edges": 190, "L(friends)~edges": 102, "L(reports)~edges": 20}
    assert sum(after.values()) == len(s.graph._edges_list())
    assert {e.relation for e in s.graph._edges_list()} == {"advice", "friends", "reports"}


def test_network_gof_rows_link_to_their_network(emon):
    emon.ns["fl"] = ev(emon, 'ergm("N(edges)", networks=network)')
    rows = {r["statistic"]: r for r in ev(emon, "ergmGOF(fl, samples=5)").value}
    linked = rows["Cheyenne edges"]["_links"]["observed"]
    nodes = [x for x in linked if type(x).__name__ == "Node"]
    assert nodes and all(v.network == "Cheyenne" for v in nodes)
    assert len(linked) - len(nodes) == rows["Cheyenne edges"]["observed"]       # and its ties
    assert emon.run("print(ergmGOF(fl, samples=5))"), emon.rec.of("error")     # the table renders
