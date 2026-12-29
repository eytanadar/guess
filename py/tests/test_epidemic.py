import math

from guess import Session
from guess.epidemic import nb_dispersion
from tests.test_gython import Recorder


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def _path(s, n):
    for i in range(n - 1):
        s.run(f"addEdge(addNode('p{i}'), addNode('p{i + 1}'))")


def test_spread_immune_blocks_the_path():
    s = _s()
    _path(s, 6)
    assert s.run("spread([p0], 'SI', beta=1.0, immune=[p3])"), s.rec.of("error")
    g = s.graph
    assert [g.getNodeByName(f"p{i}").infected_at for i in range(6)] == [0, 1, 2, -1, -1, -1]
    assert g.getNodeByName("p3").state == "V"


def test_spread_weight_scales_the_chance():
    s = _s()
    _path(s, 3)
    s.run("g.edges.weight = 0")
    assert s.run("spread([p0], 'SI', beta=0.9, weight=weight, steps=20)"), s.rec.of("error")
    assert s.graph.getNodeByName("p1").infected_at == -1      # weight 0: no chance at all
    s.run("g.edges.weight = 50")
    assert s.run("spread([p0], 'SI', beta=0.1, weight=weight)")
    assert s.graph.getNodeByName("p2").infected_at == 2       # 1 - 0.9**50: near certain


def test_outbreaks_sizes_and_risk():
    s = _s()
    _path(s, 5)
    assert s.run("__r = outbreaks(20, beta=1.0, gamma=0.0, model='SI', show=False)"), s.rec.of("error")
    r = s.ns["__r"]
    assert list(r) == [5] * 20 and r.mean == 5 and r.large == 1.0
    assert all(n.risk == 1.0 for n in s.graph.nodes)
    # immune node in the middle splits the path; seeds never start on it
    assert s.run("__r = outbreaks(50, beta=1.0, model='SI', immune=[p2], show=False)")
    r = s.ns["__r"]
    assert set(r) == {2}
    assert s.graph.getNodeByName("p2").risk == 0.0
    assert s.run("__r = outbreaks(5, seeds=[p0], beta=1.0, model='SI', immune=[p2], show=False)")
    assert set(s.ns["__r"]) == {2}
    assert "outbreaks:" in repr(s.ns["__r"])
    assert not s.run("outbreaks(5, model='zombie')")


def test_offspring_counts_and_dispersion():
    s = _s()
    s.run("for i in range(10): addNode(f'c{i}')")
    for t in range(1, 6):                      # c0 infects five, c1 infects one, the rest no one
        s.run(f"addDirectedEdge(c0, c{t})")
    s.run("addDirectedEdge(c1, c6)")
    assert s.run("__o = offspring(show=False)"), s.rec.of("error")
    o = s.ns["__o"]
    assert o.R == 0.6 and o.zero == 0.8
    assert o.top20 == 1.0                      # c0 and c1 caused all six
    assert s.graph.getNodeByName("c0").offspring_count == 5
    assert o.k < 1                             # very uneven
    assert s.run("__o = offspring(outdegree > 0, show=False)")
    assert s.ns["__o"].R == 3.0
    s2 = _s()
    _path(s2, 3)
    assert not s2.run("offspring()")           # undirected: not a transmission tree


def test_nb_dispersion():
    assert nb_dispersion([0, 0, 0]) == float("inf")
    assert nb_dispersion([2, 2, 2, 2]) == float("inf")           # no extra variance: Poisson-like
    assert nb_dispersion([0] * 18 + [10, 10]) < 0.3


def test_effective_distance():
    s = _s()
    s.run("addNodeField('dummy', INTEGER, 0)")
    s.run("a = addNode('a'); b = addNode('b'); c = addNode('c'); d = addNode('d')")
    s.run("e1 = addEdge(a, b); e1.weight = 3")
    s.run("e2 = addEdge(a, c); e2.weight = 1")
    s.run("e3 = addEdge(b, d); e3.weight = 1")
    assert s.run("effectiveDistance(a)"), s.rec.of("error")
    g = s.graph
    get = g.getNodeByName
    assert get("a").eff_distance == 0
    assert math.isclose(get("b").eff_distance, round(1 - math.log(0.75), 4))
    assert math.isclose(get("c").eff_distance, round(1 - math.log(0.25), 4))
    # b sends 3/4 of its traffic back to a, 1/4 to d
    assert math.isclose(get("d").eff_distance, round(1 - math.log(0.75) + 1 - math.log(0.25), 4), abs_tol=1e-3)
    assert sum(1 for e in g.edges if e.eff_tree) == 3
    s.run("addNode('lonely')")
    assert s.run("effectiveDistance(a)")
    assert get("lonely").eff_distance is None


def test_continuous_sir_on_one_edge():
    # an infected node infects its neighbor before recovering with chance beta / (beta + gamma)
    s = _s()
    _path(s, 2)
    assert s.run("__r = outbreaks(4000, seeds=[p0], beta=0.5, gamma=1.0, continuous=True, show=False)"), \
        s.rec.of("error")
    assert abs(s.ns["__r"].mean - (1 + 1 / 3)) < 0.03
    assert s.run("__c = spread([p0], 'SI', beta=2.0, continuous=True, seed=1)")
    t = s.graph.getNodeByName("p1").infected_at
    assert isinstance(t, float) and 0 < t == s.ns["__c"][-1][0]
    assert not s.run("spread([p0], 'cascade', continuous=True)")
    assert not s.run("spread([p0], duration=3, continuous=True)")


def test_continuous_sir_median_curve_matches_igraph():
    # R (igraph 2.x) on the graph makeSimpleRandom(250, 1250, seed=1) makes, its edges written out:
    #   s <- sir(g, beta=0.5, gamma=1, no.sim=2000); grid <- seq(0, 10, length.out=21)
    #   M <- t(sapply(s, function(r) r$NI[pmax(findInterval(grid, r$times), 1)])); apply(M, 2, median)
    r_median = [1, 4, 20, 65, 92, 76, 53, 34, 22, 14, 8, 5, 3, 2, 1, 0, 0, 0, 0, 0, 0]
    s = _s()
    assert s.run("makeSimpleRandom(250, 1250, seed=1)\n"
                 "__r = outbreaks(800, beta=0.5, gamma=1.0, continuous=True, curves=True, seed=3)"), s.rec.of("error")
    from guess.epidemic import infected_curves
    assert s.ns["__r"].curves["median"][0] == 1
    assert any(m.get("id") == "chart:line:outbreaks" for m in s.rec.msgs)
    assert s.run("import random\n__rng = random.Random(4); __nl = list(g.nodes)\n"
                 "__runs = [spread(__rng.choice(__nl), beta=0.5, gamma=1.0, steps=1e9, seed=i, show=False, "
                 "continuous=True) for i in range(800)]")
    got = infected_curves(s.ns["__runs"], until=10, points=21)["median"]
    for a, b in zip(got, r_median):
        assert abs(a - b) <= 0.12 * b + 3, (got, r_median)


def test_epidemic_on_a_changing_network():
    s = _s()
    assert s.run("a, b, c = [addNode(x) for x in 'abc']\nab = addEdge(a, b); addRange(ab, (1, 2))\n"
                 "bc = addEdge(b, c); addRange(bc, (1, 2)); addRange(bc, (5, 6))"), s.rec.of("error")
    g = s.graph
    at = lambda: [g.getNodeByName(x).infected_at for x in "abc"]     # noqa: E731
    assert s.run("spread([a], 'SI', beta=1.0, steps=10)") and at() == [0, 1, 2]      # ranges ignored
    # step t passes along the edges on at time t: a -> b at 1; b -> c not at 2-4 (b-c off), at 5
    assert s.run("spread([a], 'SI', beta=1.0, steps=10, ranges=true)") and at() == [0, 1, 5]
    assert s.run("spread([a], 'SI', beta=1.0, steps=4, ranges=true)") and at() == [0, 1, -1]
    assert not s.run("spread([a], 'threshold', ranges=true)")
    # EpiModel's dissolution_coefs(~offset(edges), duration = 25, d.rate = .001): crude 3.178054, adjusted 3.229321
    assert s.run("__d = dissolutionCoef(25, deathRate=0.001)")
    assert abs(s.ns["__d"]["crude"] - 3.178054) < 1e-6 and abs(s.ns["__d"]["adjusted"] - 3.229321) < 1e-6
    # a simulated temporal network (simulateTERGM's ranges), then SIS on it: each infection along an edge on then
    assert s.run('makeSample("karate")'), s.rec.of("error")
    d = s.ns["__d"]
    assert s.run(f"simulateTERGM(Form(edges) + Persist(edges), coef=[-5.0, {d['adjusted']}], steps=40, save=false, "
                 "seed=1, ranges=true)\n__c = spread(g.nodes[:3], 'SIS', beta=0.5, gamma=0.05, steps=40, ranges=true)"), \
        s.rec.of("error")
    g = s.graph
    assert sum(1 for v in g.nodes if v.infected_by) > 3
    for v in g.nodes:
        if v.infected_by:
            u, t = g.getNodeByName(v.infected_by), v.infected_at
            assert any(a <= t < b for e in g.edges if {e.node1, e.node2} == {u, v} for a, b in g.ranges.get(e, []))
