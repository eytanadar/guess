"""Dynamics, walks, temporal measures, backbones and sampling added after the
NETS/PHYS 7052 check (docs/NETS7052_PLAN.md batch V). Reference numbers come
from networkx or the course's own code, quoted in comments."""
import math

from guess import Session
from tests.test_gython import Recorder


def _s(cmd='makeSample("karate")'):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run(cmd), rec.of("error")
    return s


def test_random_walks():
    s = _s()
    walk = s.ns["randomWalk"]
    p = walk(steps=500, seed=1)
    assert len(p) == 501 and all(b in a.getNeighbors() for a, b in zip(p, p[1:]))
    q = walk(p[0], steps=500, method="metropolis", seed=1)
    assert q[0] is p[0] and len(q) == 501 and any(a is b for a, b in zip(q, q[1:]))   # rejected moves stay
    # nx: {n: d / (2 * G.number_of_edges()) for n, d in nx.karate_club_graph().degree()}; max 0.108974
    f = s.ns["stationaryDistribution"]()
    vals = [f.get(n) for n in s.graph._nodes_list()]
    assert abs(sum(vals) - 1) < 1e-12 and round(max(vals), 6) == 0.108974
    s.run("makeComplete(5)")
    assert abs(s.ns["coverTime"](runs=4000) - 4 * (1 + 1 / 2 + 1 / 3 + 1 / 4)) < 0.4      # (n - 1) H(n - 1)
    s.run("addNode('alone')")
    assert not s.run("coverTime()")


def test_mean_field_matches_the_course_equations():
    c = _s("x1 = 1").ns["meanFieldEpidemic"]("SIR", beta=0.3, gamma=0.1, steps=2, population=100, infected=10,
                                             show=False)
    # S' = S - b S I / N, I' = I + b S I / N - g I: S 90 -> 87.3 -> 84.2358; I 10 -> 11.7 -> 13.5942
    assert [round(x, 4) for x in c["S"]] == [90, 87.3, 84.2358]
    assert [round(x, 4) for x in c["I"]] == [10, 11.7, 13.5942] and set(c) == {"S", "I", "R"}
    seir = _s("x1 = 1").ns["meanFieldEpidemic"]("SEIR", steps=300, show=False)
    assert abs(sum(seir[k][-1] for k in "SEIR") - 1000) < 1e-6
    # E0 = 40: S' = 1000 - .3*1000*40/1080, E' = 40 + 11.11 - .5*40, I' = 40 + 20 - 4
    c = _s("x1 = 1").ns["meanFieldEpidemic"]("SEIR", steps=1, population=1080, infected=40, exposed=40, show=False)
    assert [round(c[k][1], 4) for k in "SEIR"] == [988.8889, 31.1111, 56.0, 4.0]


def test_stochastic_well_mixed():
    # The course's binomial SIS (N 1020, I0 20, beta .02, mu .009) in plain numpy, 400 runs: I[499] mean 495.3,
    # sd 36.5 (S_out ~ Bin(S, beta I / N), I_out ~ Bin(I, mu))
    f = _s("x1 = 1").ns["meanFieldEpidemic"]
    ends = [f("SIS", beta=.02, gamma=.009, steps=499, population=1020, infected=20, stochastic=True, seed=i,
              show=False)["I"][-1] for i in range(200)]
    assert abs(sum(ends) / 200 - 495.3) < 8 and all(isinstance(x, int) for x in ends)
    c = f("SEIR", steps=50, population=1080, infected=40, exposed=40, stochastic=True, show=False)
    assert all(sum(c[k][t] for k in "SEIR") == 1080 for t in range(51))


def test_voter_one_listener_and_noise():
    s = _s()
    # The course's voter_step (one random listener with replacement), 4 opinions, 1000 listeners
    # (29 sweeps), 400 runs: consensus in 75% of runs
    runs = [s.ns["voter"](4, sync="random", steps=29, seed=i, show=False) for i in range(200)]
    assert 0.65 < sum(h.stopped for h in runs) / 200 < 0.85
    h = s.ns["voter"](2, noise=0.05, steps=40, show=False)
    assert h.steps == 40 and not h.stopped
    assert not s.run('voter(2, sync="sometimes")')


def test_ising_and_schelling():
    s = _s("makeComplete(30)")
    h = s.ns["ising"](2.0, steps=30, show=False)              # strong coupling: everyone ends aligned
    assert h.steps == 30 and abs(sum(h[-1].values())) == 30
    h = s.ns["ising"](0.0, steps=200, seed=3, show=False)     # no coupling: coin flips
    assert abs(sum(sum(st.values()) for st in h[1:]) / (200 * 30)) < 0.05
    s.run("makeLattice([20, 20])")
    h = s.ns["schelling"](2, empty=0.2, tolerance=0.5, steps=200, show=False)
    assert h.stopped and h[0].values() and sorted(h[0].values()) == sorted(h[-1].values())
    assert s.graph.node_schema["group"].get(s.graph._nodes_list()[0]) in (0, 1, 2)


def test_inter_event_times_and_burstiness():
    s = _s("e = addEdge(addNode('a'), addNode('b')); f = addEdge(a, addNode('c'))")
    s.run("Edge.t = 0; e.t = 0")
    s.run("addEdge(a, b).t = 10; addEdge(a, c).t = 30; f.t = 31")
    gaps = s.ns["interEventTimes"]("t")
    assert sorted(gaps) == [1, 1, 10, 10, 20]            # a: 0 10 30 31; b: 0 10; c: 30 31
    assert sorted(s.ns["interEventTimes"]("t", minimum=5)) == [10, 10, 20]
    assert s.ns["burstiness"]([10] * 5) == -1
    mu = sum(gaps) / 5
    sd = math.sqrt(sum((x - mu) ** 2 for x in gaps) / 5)
    assert abs(s.ns["burstiness"]("t") - (sd - mu) / (sd + mu)) < 1e-12


def test_activity_driven_and_random_rewiring():
    s = _s("makeActivityDriven(50, 20, 2, seed=1)")
    gr = s.graph
    t = [e.time for e in gr._edges_list()]
    assert len(gr._nodes_list()) == 50 and min(t) >= 0 and max(t) <= 19 and len(t) % 2 == 0
    a = [n.activity for n in gr._nodes_list()]
    assert all(0.1 <= x <= 0.5 for x in a)
    # each active node makes m = 2 contacts: about 50 x 20 x 0.3 x 2 = 600
    assert 450 < len(t) < 750
    s.run("makeBarabasiAlbert(300, 2, seed=1)")
    before = sorted(n.degree for n in s.graph._nodes_list())
    m = len(s.graph._edges_list())
    s.run("rewire(2000, degrees=false)")
    assert len(s.graph._edges_list()) == m and sorted(n.degree for n in s.graph._nodes_list()) != before


def test_backbones_at_a_significance_level():
    s = _s()
    # The course's disparity_filter and marginal_likelihood_filter (binomial tail by math.comb) on
    # nx.karate_club_graph() (the same weights): disparity at .05 / .2 / .5 keeps 0 / 4 / 61 edges,
    # the marginal likelihood filter at .001 / .01 / .05 / .1 / .3 / .7 keeps 8 / 19 / 39 / 46 / 69 / 77
    got = []
    for a in (0.05, 0.2, 0.5):
        s.ns["bestBackbone"]("disparity", alpha=a, apply=False)
        got.append(sum(1 for e in s.graph._edges_list() if e.backbone_disparity))
    assert got == [0, 4, 61]
    got = []
    for a in (0.001, 0.01, 0.05, 0.1, 0.3, 0.7):
        s.ns["bestBackbone"]("marginal", alpha=a, apply=False)
        got.append(sum(1 for e in s.graph._edges_list() if e.backbone_marginal))
    assert got == [8, 19, 39, 46, 69, 77]
    assert sum(1 for e in s.graph._edges_list() if e.pvalue_marginal <= 0.05) == 39
    from guess.best import binomial_upper
    # sum(math.comb(40, x) * .1 ** x * .9 ** (40 - x) for x in range(7, 41)) = 0.2059...
    exact = sum(math.comb(40, x) * 0.1 ** x * 0.9 ** (40 - x) for x in range(7, 41))
    assert abs(binomial_upper(7, 40, 0.1) - exact) < 1e-12


def test_sample_without_a_tab_and_inclusion_probabilities():
    s = _s("makeBarabasiAlbert(200, 3, seed=2)")
    tabs = list(s.workspaces["stored"])
    sample = s.ns["sampleGraph"]
    vs, es = sample(method="edges", edges=50, seed=1, tab=False)
    assert list(s.workspaces["stored"]) == tabs and len(es) == 50
    M = len(s.graph._edges_list())
    v = vs[0]
    k = sum(1 for e in s.graph._edges_list() if v in (e._n1, e._n2))
    # the course: pi_i = 1 - C(M - k_i, n) / C(M, n), pi_e = n / M
    assert abs(v.inclusion - (1 - math.comb(M - k, 50) / math.comb(M, 50))) < 1e-9 and es[0].inclusion == 50 / M
    vs, es = sample(method="star", seeds=5, seed=1, tab=False)
    assert all(e._n1 in vs and e._n2 in vs for e in es)
    assert abs(es[0].inclusion - (1 - 195 * 194 / (200 * 199))) < 1e-12        # 1 - C(N-2, n) / C(N, n)
    waves = [len(sample(method="snowball", seeds=3, waves=w, seed=4, tab=False)[0]) for w in range(3)]
    assert waves[0] == 3 and waves[0] < waves[1] < waves[2]
    vs, es = sample(method="traceroute", seeds=2, targets=10, seed=1, tab=False)
    assert len(vs) >= 12 and len(es) >= 10
    vi, ei = sample(method="induced", edges=30, seed=1, tab=False)
    assert len(ei) >= 30 and all(e._n1 in vi and e._n2 in vi for e in ei)
    assert len(sample(40, method="metropolis", flyback=0, seed=1, tab=False)[0]) == 40
    assert s.run('sampleGraph(30, "nodes")')                 # the default still opens a tab
    assert s.graph.node_schema["inclusion"].get(s.graph._nodes_list()[0]) == 30 / 200


def test_walk_sample_jumps_after_idle_steps():
    import statistics as st
    s = _s("makeBarabasiAlbert(2000, 3, seed=2)")
    # The class 22 Metropolis-Hastings walk (jump to a random node after more than 10 steps finding no new node
    # or edge, no fly-back), re-run in numpy on these edges, 100 samples of 600: mean original degree 7.584
    # (se .026). Without jump= GUESS gives 7.73.
    means = [st.mean(v.degree for v in s.ns["sampleGraph"](600, "metropolis", flyback=0, jump=10, seed=i,
                                                            tab=False)[0]) for i in range(100)]
    assert abs(st.mean(means) - 7.584) < 0.1


def test_metric_ultrametric_pmfg_noise_and_doubly_stochastic_backbones():
    s = _s('makeSample("lesmis")')
    # nx-backbone 1.0.0 (BSD) on the same 254 weighted edges: metric_backbone keeps 163, ultrametric_backbone
    # 118, planar_maximally_filtered_graph 162, and noise_corrected_filter's nc_pvalue is below .05 for 126
    s.ns["bestBackbone"](["metric", "ultrametric", "pmfg"], apply=False)
    count = lambda f: sum(1 for e in s.graph._edges_list() if getattr(e, f))
    assert [count("backbone_" + m) for m in ("metric", "ultrametric", "pmfg")] == [163, 118, 162]
    s.run('pathfinder(r=1, name="pf1")')
    assert all(bool(e.pf1) == bool(e.backbone_metric) for e in s.graph._edges_list())
    s.ns["bestBackbone"]("noise", alpha=0.05, apply=False)
    assert count("backbone_noise") == 126 == sum(1 for e in s.graph._edges_list() if e.pvalue_noise < 0.05)
    rows = s.ns["bestBackbone"]("doubly_stochastic", apply=False).value   # two leaves on one node: no scaling
    assert "can't be scaled" in rows[0]["error"]
    # doubly_stochastic_filter on K6 with these weights keeps (0,1) (0,3) (1,4) (2,5) (4,5)
    s = _s('makeFromEdgeList([(str(i), str(j)) for i in range(6) for j in range(i + 1, 6)])')
    s.run('for e in g.edges: e.weight = 1 + (int(e.node1.name) * 7 + int(e.node2.name) * 3) % 5')
    s.ns["bestBackbone"]("doubly_stochastic", apply=False)
    assert sorted(tuple(sorted((int(e._n1._name), int(e._n2._name)))) for e in s.graph._edges_list()
                  if e.backbone_doubly_stochastic) == [(0, 1), (0, 3), (1, 4), (2, 5), (4, 5)]


def test_lans_ecm_polya_fdr_and_local_sparsifiers():
    import numpy as np
    from guess.best import _undirected, end_rank_score, edge_jaccard
    s = _s('makeSample("lesmis")')
    # nx-backbone 1.0.0 on the same graph: lans_filter, ecm_filter and polya_filter (a fitted: 0.3397)
    # give p < .05 for 109, 72 and 12 edges
    got = []
    for m in ("lans", "ecm", "polya"):
        s.ns["bestBackbone"](m, alpha=0.05, apply=False)
        got.append(sum(1 for e in s.graph._edges_list() if getattr(e, "backbone_" + m)))
    assert got == [109, 72, 12]
    s.ns["bestBackbone"]("lans", alpha=0.05, fdr=True, apply=False)
    assert sum(1 for e in s.graph._edges_list() if e.backbone_lans) < 109
    assert all(e.pvalue_lans >= 0 for e in s.graph._edges_list())
    # nx-backbone's local_degree(s=0.3) keeps 34 karate edges and lspar(s=0.5) keeps 61
    s = _s()
    nodes, pairs, _w, _m = _undirected(s.graph, None)
    n = len(nodes)
    k = np.bincount(pairs.ravel(), minlength=n).astype(float)
    assert (end_rank_score(n, pairs, k[pairs[:, 1]], k[pairs[:, 0]], floor=True) <= 0.3).sum() == 34
    j = edge_jaccard(n, pairs)
    assert (end_rank_score(n, pairs, j, j) < 0.5).sum() == 61
    rows = s.ns["bestBackbone"](["local_degree", "lspar", "spanning", "disparity"], apply=False).value
    assert {"local_degree", "lspar"} <= {r["method"] for r in rows if "error" not in r}
    assert all(0 <= r["reachability"] <= 1 and 0 <= r["degree_ks"] <= 1 for r in rows if "error" not in r)


def test_highlight_only_fades_the_rest_and_show_all_ends_it():
    s = _s()
    s.run("showOnly(g.nodes[:3])")
    s.ns["bestBackbone"]("spanning", apply=True)
    view = s.view
    kept = {e._id for e in s.graph._edges_list() if e.backbone}
    assert set(view.emphasis["edges"]) == kept and all(e.visible for e in s.graph._edges_list())
    assert s.run("highlightOnly(g.nodes[:2], dim=0.3)") and view.emphasis["dim"] == 0.3
    assert len(view.emphasis["nodes"]) == 2
    s.run("showAll()")
    assert view.emphasis is None
    s.run("highlightOnly(g.nodes[:2])")
    s.run('makeSample("karate")')                  # a new graph: the old ids mean nothing
    assert view.emphasis is None
