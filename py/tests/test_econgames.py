"""pairwiseStability, myersonValue, publicGoodsEquilibrium, diffusionCentrality
(econgames.py), keyPlayers' intercentrality and opinionInfluence's DeGroot weights."""
import itertools

import numpy as np
import pytest

from guess.econgames import efficient, utility
from tests.test_egostats import _graph
from tests.test_twomode import val

STAR = [("a", "b"), ("a", "c"), ("a", "d"), ("a", "e")]
PATH3 = [("a", "b"), ("b", "c")]
KITE = [("a", "b"), ("a", "c"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("d", "f"), ("f", "h")]


@pytest.mark.parametrize("model,delta,cost", [("connections", 0.5, 0.1), ("connections", 0.5, 0.4),
                                              ("connections", 0.8, 1.5), ("connections", 0.5, 2.0),
                                              ("coauthor", 0.5, 0.0), ("coauthor", 0.5, 0.8),
                                              ("coauthor", 0.5, 4.0)])
@pytest.mark.parametrize("n", [3, 4, 5])
def test_efficient_matches_brute_force(model, delta, cost, n):
    pairs = list(itertools.combinations(range(n), 2))
    best = -1e9
    for bits in range(1 << len(pairs)):
        adj = [set() for _ in range(n)]
        for k, (i, j) in enumerate(pairs):
            if bits >> k & 1:
                adj[i].add(j), adj[j].add(i)
        best = max(best, sum(utility(model, adj, i, delta, cost) for i in range(n)))
    assert efficient(model, n, delta, cost)[0] == pytest.approx(best)


def test_pairwise_stability_star_and_dynamics():
    s = _graph(STAR)
    # delta - delta^2 = 0.25 < cost 0.3 < delta: the star is stable and efficient
    r = val(s, "pairwiseStability(delta=0.5, cost=0.3, show=false)")
    assert r.stable and not r.add and not r.cut and r.efficientShape == "star"
    assert r.value == pytest.approx(r.efficient) and r.priceOfAnarchy == pytest.approx(1)
    assert s.graph._nodes["a"].utility == pytest.approx(4 * 0.5 - 4 * 0.3)
    # cheap links: leaves want to link up
    r = val(s, "pairwiseStability(delta=0.5, cost=0.1, show=false)")
    assert not r.stable and len(r.add) == 6 and r.efficientShape == "complete"
    r = val(s, "pairwiseStability(delta=0.5, cost=0.1, steps=50, seed=1, show=false)")
    assert r.stable and r.steps == 6 and len(s.graph._edges_list()) == 10
    assert "stable" in repr(r)
    s.run("undo()")
    assert len(s.graph._edges_list()) == 4
    # costly links: the centre would cut
    r = val(s, "pairwiseStability(delta=0.5, cost=0.6, show=false)")
    assert not r.stable and {x[0]._name for x in r.cut} == {"a"}


def test_myerson_path_and_star():
    s = _graph(PATH3)
    m = val(s, "myersonValue()")
    # v = connected pairs; a's marginals over the 6 orders: 0, 0, 1 (after b), 0 (after c), 2, 2
    assert m.exact and m[s.graph._nodes["a"]] == pytest.approx(5 / 6)
    assert m[s.graph._nodes["b"]] == pytest.approx(4 / 3) and sum(m.values()) == pytest.approx(3)
    s = _graph(STAR)
    m = val(s, "myersonValue('size')")
    assert next(iter(m))._name == "a" and sum(m.values()) == pytest.approx(m.total) and m.total == 25
    est = val(s, "myersonValue('size', samples=4000, seed=3)")
    assert not est.exact and est[s.graph._nodes["a"]] == pytest.approx(m[s.graph._nodes["a"]], rel=0.05)
    f = val(s, "myersonValue(lambda c: len(c) ** 2)")
    assert f[s.graph._nodes["a"]] == pytest.approx(m[s.graph._nodes["a"]])


def test_public_goods_equilibria():
    s = _graph(KITE)

    def nash(delta, name="invests"):
        nodes = s.graph._nodes_list()
        x = {v: getattr(v, name) for v in nodes}
        return all(abs(x[v] - max(0, 1 - delta * sum(x[w] for w in v.neighbors()))) < 1e-8 for v in nodes)
    r = val(s, "publicGoodsEquilibrium()")
    assert r.nash and nash(1) and r.investing + round(r.freeRiding * r.n) == r.n
    s = _graph(STAR)                                 # the centre alone, or the four leaves
    r = val(s, "publicGoodsEquilibrium(order='random', trials=50, seed=2)")
    assert r.distinct == 2 and r.effortRange == (1, 4)
    s = _graph(KITE)
    r = val(s, "publicGoodsEquilibrium('dynamics', delta=0.5)")
    assert r.converged and r.nash and nash(0.5)


def test_diffusion_centrality():
    s = _graph(KITE)
    nodes = s.graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    A = np.zeros((len(nodes), len(nodes)))
    for e in s.graph._edges_list():
        A[idx[e._n1], idx[e._n2]] = A[idx[e._n2], idx[e._n1]] = 1
    d = val(s, "diffusionCentrality(p=0.3, T=4)")
    want = sum(np.linalg.matrix_power(0.3 * A, t) @ np.ones(len(nodes)) for t in range(1, 5))
    assert [d[v] for v in nodes] == pytest.approx(list(want))
    lam, vecs = np.linalg.eigh(A)
    ev = np.abs(vecs[:, -1])
    d = val(s, f"diffusionCentrality(p={1.5 / lam[-1]}, T=200)")
    got = np.array([d[v] for v in nodes])
    assert got / got.sum() == pytest.approx(ev / ev.sum(), rel=1e-6)
    d = val(s, "diffusionCentrality()")              # p = 1/lambda1, T = diameter (4)
    assert d is not None and s.graph._nodes["c"].diffusion > s.graph._nodes["h"].diffusion
    s = _graph([("a", "b"), ("b", "c")], directed=True)
    d = val(s, "diffusionCentrality(p=1, T=5)")
    assert [d[s.graph._nodes[x]] for x in "abc"] == [2, 1, 0]


def test_key_player_intercentrality_is_bonacich_drop():
    s = _graph(KITE)
    nodes = s.graph._nodes_list()
    n = len(nodes)
    idx = {v: i for i, v in enumerate(nodes)}
    A = np.zeros((n, n))
    for e in s.graph._edges_list():
        A[idx[e._n1], idx[e._n2]] = A[idx[e._n2], idx[e._n1]] = 1
    beta = 0.5 / np.linalg.eigvalsh(A)[-1]

    def total(keep):
        return np.linalg.inv(np.eye(len(keep)) - beta * A[np.ix_(keep, keep)]).sum()
    drop = [total(list(range(n))) - total([j for j in range(n) if j != i]) for i in range(n)]
    M = np.linalg.inv(np.eye(n) - beta * A)
    assert list(M.sum(1) ** 2 / np.diag(M)) == pytest.approx(drop)
    got = val(s, "keyPlayers(1, goal='intercentrality')")
    assert [x._name for x in got] == [nodes[int(np.argmax(drop))]._name]
    assert len(val(s, "keyPlayers(2, goal='intercentrality', beta=0.1)")) == 2
    assert not s.run("keyPlayers(1, goal='intercentrality', beta=1)")


def test_degroot_influence_weights():
    s = _graph([("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "a")], directed=True)
    s.run("addNodeField('op', DOUBLE, 0.0)\na.op = 1\nb.op = 5\nc.op = 2\nd.op = 7")
    f = val(s, "opinionInfluence(op, 1)")
    x0 = {"a": 1, "b": 5, "c": 2, "d": 7}
    assert sum(f.weights.values()) == pytest.approx(1)
    assert f.consensus == pytest.approx(sum(w * x0[v._name] for v, w in f.weights.items()))
    assert all(f.get(v) == pytest.approx(f.consensus, abs=1e-6) for v in s.graph._nodes_list())
    s = _graph([("a", "b"), ("b", "c"), ("c", "d")])    # bipartite path: periodic
    s.run("addNodeField('op', DOUBLE, 0.0)\na.op = 1")
    f = val(s, "opinionInfluence(op, 1)")
    assert f.weights is None and "periodic" in f.note
    assert val(s, "opinionInfluence(op, 0.5)").weights is None


def _empty(names):
    s = _graph([])
    for x in names:
        s.run(f"addNode({x!r})")
    return s


def test_rnd_collaboration():
    k5 = [(a, b) for i, a in enumerate("abcde") for b in "abcde"[i + 1:]]
    s = _graph(k5)
    r = val(s, "pairwiseStability('rnd', cost=0, show=false)")
    assert r.stable and r.shape == "complete" and r.efficient is not None
    r = val(s, "pairwiseStability('rnd', cost=30, show=false)")
    assert not r.stable and r.cut
    s = _graph([("a", "b"), ("b", "c")])           # free links: everyone wants more
    r = val(s, "pairwiseStability('rnd', cost=0, show=false)")
    assert not r.stable and len(r.add) == 1
    r = val(s, "pairwiseStability('rnd', cost=0, steps=10, show=false)")
    assert r.stable and r.shape == "complete"
    assert not s.run("pairwiseStability('rnd', alpha=1)")


@pytest.mark.parametrize("flow,shape", [("two-way", "center-sponsored star"), ("one-way", "wheel")])
def test_one_sided_links_converge(flow, shape):
    s = _empty("abcdef")
    r = val(s, f"oneSidedLinks({flow!r}, cost=0.5, steps=500, seed=1, show=false)")
    assert r.nash and r.strict and r.exact and r.shape == shape
    assert len(s.graph._edges_list()) == (5 if shape.endswith("star") else 6)
    s.run("undo()")
    assert not s.graph._edges_list()


def test_one_sided_nash_check():
    wheel = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "a")]
    r = val(_graph(wheel, directed=True), "oneSidedLinks('one-way', steps=0, show=false)")
    assert r.nash and r.strict and r.shape == "wheel"
    r = val(_graph(wheel, directed=True), "oneSidedLinks('two-way', steps=0, show=false)")
    assert not r.nash                               # two-way: anyone could drop their link and still hear all
    star = [("a", x) for x in "bcde"]
    s = _graph(star, directed=True)
    r = val(s, "oneSidedLinks(steps=0, show=false)")
    assert r.nash and r.strict and r.shape == "center-sponsored star"
    assert s.graph._nodes["a"].payoff == pytest.approx(4 - 4 * 0.5) and s.graph._nodes["b"].payoff == 4
    r = val(_graph([(x, "a") for x in "bcde"], directed=True), "oneSidedLinks(steps=0, show=false)")
    assert r.nash and not r.strict and r.shape == "periphery-sponsored star"
    assert not val(_graph(star, directed=True), "oneSidedLinks(cost=5, steps=0, show=false)").nash


def test_nash_equilibria_of_two_by_two_games_and_a_graphical_game():
    # the course's class 10 cell 95: PD (D, D); stag hunt (C, C), (D, D); snowdrift (C, D), (D, C)
    s = _graph([("a", "b")])
    for game, want in [([[1, -1], [2, 0]], ["DD"]), ([[2, 0], [1, 1.5]], ["CC", "DD"]),
                       ([[1, 1.5], [2, 0]], ["CD", "DC"])]:
        eqs = s.ns["nashEquilibria"](game)
        assert sorted(eq[s.graph._nodes["a"]] + eq[s.graph._nodes["b"]] for eq in eqs) == want
    # a graphical game with random payoff tables (the course's cell 141) on a ring of 8: the search
    # matches brute force over all 2^8 profiles
    s = _graph([(f"v{i}", f"v{(i + 1) % 8}") for i in range(8)])
    nodes = s.graph._nodes_list()
    rng = np.random.default_rng(1)
    table = {v: {(a, nb): rng.normal() for a in "CD" for nb in itertools.product("CD", repeat=2)} for v in nodes}
    nbrs = {v: sorted(v.getNeighbors(), key=lambda m: m._name) for v in nodes}

    def pay(v, a, around):
        return table[v][a, tuple(around[m] for m in nbrs[v])]
    brute = []
    for acts in itertools.product("CD", repeat=8):
        p = dict(zip(nodes, acts))
        if all(pay(v, p[v], p) >= pay(v, "CD"[p[v] == "C"], p) - 1e-12 for v in nodes):
            brute.append(p)
    eqs = s.ns["nashEquilibria"](pay)
    assert eqs and sorted(map(sorted_items, eqs)) == sorted(map(sorted_items, brute))


def sorted_items(eq):
    return tuple(sorted((v._name, a) for v, a in eq.items()))


def test_evolve_game_schedules_and_fermi():
    s = _graph([("a", "b")])
    anti = [[0, 1], [1, 0]]
    # the course's appendix A: synchronous best response oscillates, asynchronous settles
    h = s.ns["evolveGame"](anti, "best", start=1, sync=True, steps=6, show=False)
    assert [set(st.values()) for st in h] == [{"C"}, {"D"}] * 3 + [{"C"}] and not h.stopped
    h = s.ns["evolveGame"](anti, "best", start=1, sync=False, steps=6, show=False)
    assert h.stopped and sorted(h[-1].values()) == ["C", "D"]
    assert s.graph.node_schema["strategy"].get(s.graph._nodes["a"]) in ("C", "D")
    # Fermi imitation, weak PD b = 1.1, beta 5, 30 sweeps on a 20 x 20 Moore torus, 30 runs: a numpy
    # reference written from the course's formulas (N random picks a sweep) gives 0.3068 cooperating
    assert s.run("makeLattice([20, 20], circular=true, neighbors=8)"), s.rec.of("error")
    c = [s.ns["evolveGame"]([[1, 0], [1.1, 0]], beta=5, steps=30, seed=k, show=False).counts()["C"] / 400
         for k in range(30)]
    assert abs(np.mean(c) - 0.3068) < 0.03                 # standard error about 0.007
    h = s.ns["evolveGame"]([[1, 0], [1.1, 0]], "imitate", sync=True, show=False)
    assert h.stopped and not s.run('evolveGame([[1, 0], [2, 0]], "copy")')
