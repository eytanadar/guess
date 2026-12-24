"""makeHybridGrowth/fitHybridGrowth, greedyRoute, financialContagion (econmodels)."""
import pytest

from guess.model import DOUBLE
from tests.test_twomode import _s, val


def _claims(s, nodes, claims, values):
    """claims: {(u, v): w} meaning u holds a claim w on v (edge u -> v)."""
    gr = s.graph
    vf, wf = gr.addNodeField("value", DOUBLE, 0.0), gr.addEdgeField("weight", DOUBLE, 1.0)
    made = {}
    for name, x in zip(nodes, values):
        made[name] = gr.addNode(name)
        vf.set(made[name], x)
    for (u, v), w in claims.items():
        wf.set(gr.addEdge(made[u], made[v], True), w)
    return made


def _waves(r):
    return [sorted(v._name for v in w) for w in r.failed]


def test_hybrid_growth_and_fit():
    s = _s()
    shares = []
    for share in (0.3, 0.8):
        assert s.run(f"makeHybridGrowth(3000, m=4, randomShare={share}, seed=0, layout=false)")
        gr = s.graph
        assert len(gr._nodes) == 3000 and len(gr._edges) == 5 * 4 + 2995 * 4
        assert all(e._directed for e in gr._edges_list())
        assert gr._nodes["nd2999"].born == 2995
        shares.append(val(s, "fitHybridGrowth(show=false)")["randomShare"])
    assert 0.15 < shares[0] < 0.4 and 0.6 < shares[1] < 0.9, shares


def test_greedy_route_on_kleinberg_lattice():
    s = _s("makeKleinbergRandom(20, 2)")
    r = val(s, "greedyRoute(pairs=100, show=false)")
    assert r["delivered"] == 1.0
    assert r["meanSteps"] >= r["meanShortest"] > 0
    path = val(s, "greedyRoute(nd0, nd399, show=false)")
    short = val(s, "shortestPath(nd0, nd399)")
    nodes = [x for x in path if hasattr(x, "_inc")]
    assert nodes[0]._name == "nd0" and nodes[-1]._name == "nd399"
    assert len(nodes) >= len([x for x in short if hasattr(x, "_inc")])
    assert len(path) == 2 * len(nodes) - 1                       # an edge between each step


def test_egj_two_nodes_by_hand():
    # a owns half of b: A = [[1, .5], [0, .5]]; v before = [1.5, .5], thresholds (0.9) [1.35, .45].
    # b's value drops to .8: v = [1.4, .4], b fails; its cost .225 brings a to 1 + .5 (.575) = 1.2875 < 1.35
    s = _s()
    m = _claims(s, "ab", {("a", "b"): 0.5}, [1, 1])
    r = val(s, "financialContagion('egj', value='value', shock={b: 0.8}, show=false)")
    assert _waves(r) == [["b"], ["a"]]
    assert r.after[m["a"]] == pytest.approx(1 - 0.675 + 0.5 * 0.575)   # after its own failure cost too
    assert m["a"].failed_wave == 1 and m["b"].failed_wave == 0


def test_egj_six_countries():
    # Elliott, Golub & Jackson (2014): BIS cross-holdings; raw[i][j] = claims on i by j
    raw = [[0, 174862, 1960, 40311, 6679, 27015], [198304, 0, 2663, 227813, 2271, 54178],
           [39458, 32977, 0, 2302, 8077, 1001], [329550, 133954, 444, 0, 2108, 29938],
           [21817, 30208, 51, 3188, 0, 78005], [115162, 146096, 292, 26939, 21620, 0]]
    names = ["France", "Germany", "Greece", "Italy", "Portugal", "Spain"]
    gdp08, gdp11 = [2865, 3651, 351, 2307, 253, 1601], [2776, 3557, 303, 2199, 239, 1494]
    s = _s()
    _claims(s, names, {(names[j], names[i]): raw[i][j] for i in range(6) for j in range(6) if raw[i][j]}, gdp08)
    s.ns["gdp11"] = dict(zip(names, gdp11))
    r = val(s, "financialContagion('egj', value='value', shock=gdp11, integration=0.33, threshold=0.935, show=false)")
    assert _waves(r) == [["Greece"], ["Portugal"], ["Spain"], ["France"], ["Germany", "Italy"]]
    r = val(s, "financialContagion('egj', value='value', shock=gdp11, integration=0.33, threshold=0.93, show=false)")
    assert _waves(r) == [["Greece"]]


def test_eisenberg_noe_by_hand():
    # a owes b 10, b owes c 10 (edges: creditor -> debtor); outside assets a 5, b 2, c 0.
    # a pays 5 (round 0); b then has 7 for its 10 (round 1)
    s = _s()
    m = _claims(s, "abc", {("b", "a"): 10, ("c", "b"): 10}, [5, 2, 0])
    r = val(s, "financialContagion('eisenberg-noe', value='value', show=false)")
    assert _waves(r) == [["a"], ["b"]]
    assert r.paid[m["a"]] == pytest.approx(0.5) and r.paid[m["b"]] == pytest.approx(0.7)
    assert r.shortfall == pytest.approx(8)
    assert m["c"].paid == 1 and m["c"].failed_wave == -1


def test_debtrank_by_hand():
    # equity a 100, b 20, c 10; a's claim on b 50 (W .5), b's on c 30 (W capped at 1).
    # c fails: b's distress 1, then a's .5. DebtRank = (.5 * 100 + 20) / 130
    s = _s()
    m = _claims(s, "abc", {("a", "b"): 50, ("b", "c"): 30}, [100, 20, 10])
    r = val(s, "financialContagion('debtrank', value='value', shock=[c], show=false)")
    assert r.debtRank == pytest.approx(70 / 130)
    assert r.distress[m["a"]] == pytest.approx(0.5)
    assert _waves(r) == [["c"], ["b"]] and m["a"].failed_wave == -1 and m["a"].distress == pytest.approx(0.5)
    assert "DebtRank" in repr(r)
