"""The igraph / numpy paths of docs/archive/NX_SPEEDUP_PLAN.md agree with the networkx code they replace."""
import math
import random

import pytest

from guess import igr
from guess.session import Session
from tests.test_gython import Recorder


@pytest.fixture(scope="module")
def session():
    return Session(Recorder())


def networkx_too(f, *args):
    """f(*args) with igraph on, then off."""
    old = igr.ENABLED[0]
    try:
        igr.ENABLED[0] = True
        fast = f(*args)
        igr.ENABLED[0] = False
        return fast, f(*args)
    finally:
        igr.ENABLED[0] = old


def build(s, seed, directed=False, weights=(1.0,), extras=True, p=None):
    """A random graph with (extras) isolates, self-loops and parallel edges."""
    r = random.Random(seed)
    g = s.graph
    for e in list(g._edges_list()):
        g.removeEdge(e)
    for v in list(g._nodes_list()):
        g.removeNode(v)
    n = r.randint(3, 30)
    nodes = [g.addNode(f"v{i}") for i in range(n)]
    p = r.random() * .4 if p is None else p
    for i in range(n):
        for j in range(n):
            if (i < j or directed) and i != j and r.random() < p:
                g.addEdge(nodes[i], nodes[j], directed, weight=r.choice(weights))
    if extras:
        for _ in range(3):
            a, b = r.choice(nodes), r.choice(nodes)
            g.addEdge(a, b, directed and r.random() < .5, weight=r.choice(weights))   # maybe a loop or parallel
        g.addNode("isolate")
    return g


def close(a, b):
    assert a.keys() == b.keys()
    for v in a:
        x, y = a[v], b[v]
        if x is None or y is None or (isinstance(x, float) and math.isnan(x)):
            assert (x is None and y is None) or (math.isnan(x) and math.isnan(y)), (v, x, y)
        else:
            assert abs(x - y) < 1e-9 * max(1, abs(y)), (v, x, y)


def test_burt_fields_match_networkx(session):
    from guess.egostats import _efficiency, _hierarchy
    from guess.structure import _constraint, _effsize
    for seed in range(12):
        for weights in ((1.0,), (1.0, 2.0, 3.5), (0.0, 1.0, 2.0)):
            g = build(session, seed, directed=seed % 2 == 1, weights=weights)
            for f in (_constraint, _effsize, _efficiency, _hierarchy):
                close(*networkx_too(f, g))


def test_bowtie_matches_per_node_searches(session):
    import networkx as nx
    seen = set()
    for seed in range(30):
        g = build(session, seed, directed=True, p=0.06)
        part = session.ns["bowTie"]()
        G = session.ns["toNetworkX"](directed=True)
        core = max(nx.strongly_connected_components(G), key=len)
        v0 = next(iter(core))
        in_, out_ = nx.ancestors(G, v0) - core, nx.descendants(G, v0) - core
        from_in = set().union(*(nx.descendants(G, v) for v in in_))
        to_out = set().union(*(nx.ancestors(G, v) for v in out_))
        for v in g._nodes_list():
            seen.add(part.get(v))
            if part.get(v) in ("tube", "tendril"):
                assert (part.get(v) == "tube") == (v.name in from_in and v.name in to_out), seed
    assert {"tube", "tendril"} <= seen


def test_clique_percolation_matches_networkx(session):
    import networkx as nx
    from guess.moreclusters import _clique_percolation
    names = lambda groups: [[v.name for v in c] for c in groups]
    for seed in range(12):
        build(session, seed, p=0.35)
        for k in (2, 3, 4):
            fast, slow = networkx_too(lambda: names(session.ns["cliquePercolationClusters"](k)))
            assert fast == slow, (seed, k)
        G = nx.gnp_random_graph(40, .3, seed=seed)
        cliques = [c for c in nx.find_cliques(G) if len(c) >= 4]
        want = sorted(sorted(c) for c in nx.community.k_clique_communities(G, 4))
        for most in (0, 10 ** 9):                                    # with and without the fallback
            assert sorted(sorted(c) for c in _clique_percolation(igr.module(), cliques, 4, most)) == want, seed


def test_wcloseness_matches_networkx(session):
    from guess.analysis import _wcloseness
    for seed in range(12):
        for directed in (False, True):
            g = build(session, seed, directed=directed, weights=(0.5, 1.0, 2.0, 0.0, -1.0), p=0.15)
            close(*networkx_too(_wcloseness, g))


def test_clustering_and_transitivity_match_networkx(session):
    import networkx as nx
    for seed in range(12):
        G = nx.gnp_random_graph(random.Random(seed).randint(1, 30), .25, seed=seed)
        G.add_edges_from([(0, 0)])                                   # a self-loop
        G.add_nodes_from(["isolate"])
        assert abs(igr.average_clustering(G) - nx.average_clustering(G)) < 1e-12, seed
        assert abs(igr.transitivity(G) - nx.transitivity(G)) < 1e-12, seed
        for directed in (False, True):
            build(session, seed, directed=directed)
            for cmd in ("averageClustering", "transitivity"):
                fast, slow = networkx_too(lambda: session.ns[cmd]())
                assert abs(fast - slow) < 1e-12, (seed, cmd)


def test_wclustering_matches_networkx(session):
    from guess.measures import _wclustering
    for seed in range(12):
        g = build(session, seed, weights=(0.5, 1.0, 2.0, 0.0, -1.0, math.nan), p=0.4)
        close(*networkx_too(_wclustering, g))


def test_cliques_and_clique_motifs_match_networkx(session):
    names = lambda groups: [[v.name for v in c] for c in groups]
    for seed in range(12):
        build(session, seed, p=0.4)
        fast, slow = networkx_too(lambda: names(session.ns["cliques"](2)))
        assert fast == slow and fast, seed
        fast, slow = networkx_too(lambda: names(session.ns["findMotifs"]("clique", show=False)))
        assert fast == slow, seed


def edge_set(s):
    return sorted((e._n1._name, e._n2._name) for e in s.graph._edges_list())


GENERATORS = ["makeSimpleRandom(60, 150, seed={})", "makeSimpleDirectedRandom(60, 150, seed={})",
              "makeErdosRenyiRandom(60, 0.08, seed={})", "makeBarabasiAlbertRandom(3, 2, 57, seed={})",
              "makeGeometricRandom(60, 0.2, seed={})", "makeRandomRegular(60, 4, seed={}, layout=false)",
              "makeRandomRegular(12, 8, seed={}, layout=false)"]


@pytest.mark.parametrize("on", [True, False])
def test_generators_repeat_per_seed_and_leave_random_alone(session, on):
    old = igr.ENABLED[0]
    try:
        igr.ENABLED[0] = on
        for cmd in GENERATORS:
            random.seed(99)
            assert session.run(cmd.format(1)), cmd
            a = edge_set(session)
            assert random.random() == random.Random(99).random(), cmd     # the caller's random state is kept
            assert session.run(cmd.format(1)) and edge_set(session) == a, cmd
            assert session.run(cmd.format(2)) and edge_set(session) != a, cmd
    finally:
        igr.ENABLED[0] = old


@pytest.mark.parametrize("on", [True, False])
def test_generators_keep_their_rules(session, on):
    old = igr.ENABLED[0]
    try:
        igr.ENABLED[0] = on
        g = session.graph

        def made(cmd, n):
            assert session.run(cmd), cmd
            assert [v._name for v in g._nodes_list()] == [f"nd{i}" for i in range(n)]
            pairs = [(e._n1, e._n2) for e in g._edges_list()]
            assert all(a is not b for a, b in pairs)
            return pairs

        for directed in (False, True):
            pairs = made(f"make{'SimpleDirected' if directed else 'Simple'}Random(50, 200, seed=3)", 50)
            keys = {(a._name, b._name) if directed else frozenset((a._name, b._name)) for a, b in pairs}
            assert len(pairs) == len(keys) == 200
            assert all(e._directed == directed for e in g._edges_list())
        for n, k in ((40, 3), (10, 7), (9, 8), (5, 0)):
            made(f"makeRandomRegular({n}, {k}, seed=1, layout=false)", n)
            assert all(v.degree == k for v in g._nodes_list()) and len(g._edges) == n * k // 2
        pairs = made("makeGeometricRandom(80, 0.2, seed=4)", 80)
        pos = {v: ((v.x - 50) / 900, (v.y - 50) / 900) for v in g._nodes_list()}
        near = lambda a, b: math.dist(pos[a], pos[b]) < 0.2 + 1e-9  # noqa: E731
        linked = {frozenset(p) for p in pairs}
        nodes = g._nodes_list()
        assert linked == {frozenset((a, b)) for i, a in enumerate(nodes) for b in nodes[i + 1:] if near(a, b)}
        pairs = made("makeBarabasiAlbertRandom(3, 2, 20, seed=5)", 23)
        assert len({frozenset(p) for p in pairs}) == len(pairs) == 2 * 20
        assert [v.born for v in g._nodes_list()] == [0, 0, 0] + list(range(1, 21))
        assert all(e.born == max(e._n1.born, e._n2.born) for e in g._edges_list())
    finally:
        igr.ENABLED[0] = old


@pytest.mark.parametrize("directed", [False, True])
def test_cug_statistics_match_networkx(session, directed):
    from guess.inference import CUG_MEASURES
    session.run(f"makeRMat(120, 300, seed=2, directed={directed}, layout=false)")
    session.run('addNodeField("grp", INTEGER, 0)')
    session.run('addNodeField("lab", VARCHAR, "a")')
    for i, v in enumerate(session.graph._nodes_list()):
        v.grp, v.lab = i % 3, "abc"[i % 5 % 3]
    cug = session.ns["cugTest"]
    for m in CUG_MEASURES:
        for field in (("grp", "lab") if m in ("eiIndex", "assortativity") else (None,)):
            f = session.ns[field] if field else None
            fast, slow = networkx_too(lambda: cug(m, field=f, samples=40).value)
            for a, b in zip(fast, slow):
                assert a["observed"] == b["observed"], (m, field)
                assert abs(a["nullMean"] - b["nullMean"]) < 0.1 * max(1, abs(b["nullMean"])), (m, field, a, b)


def test_bridges_cutnodes_spanning_tree_assortativity_match_networkx(session):
    ns = session.ns
    ids = lambda s: [x._id for x in s]  # noqa: E731
    session.run('addEdgeField("km", DOUBLE, 1.0)')
    for seed in range(24):
        for weights in ((1.0,), (1.0, 2.0, 3.5), (-1.0, 0.0, 2.0)):
            g = build(session, seed, directed=seed % 2 == 1, weights=weights, p=0.1 + 0.02 * (seed % 5))
            r = random.Random(seed)
            for e in g._edges_list():
                e.km = r.choice((1.0, 2.0, 5.0))
            for f in (lambda: ns["bridges"](), lambda: ns["cutNodes"](),
                      lambda: ns["spanningTree"](), lambda: ns["spanningTree"](maximum=True),
                      lambda: ns["spanningTree"](weight=None), lambda: ns["spanningTree"](True, "km")):
                fast, slow = networkx_too(lambda: ids(f()))
                assert fast == slow, seed
            if any(e._n1 is not e._n2 for e in g._edges_list()):
                close(*networkx_too(lambda: {0: ns["assortativity"]()}))


def test_two_mode_centrality_matches_networkx(session):
    for seed in range(12):
        g = build(session, seed, p=0.3)
        if "side" not in g.node_schema:
            session.run('addNodeField("side", INTEGER, 0)')
        for i, v in enumerate(g._nodes_list()):
            v.side = i % 2
        for e in list(g._edges_list()):
            if e._n1.side == e._n2.side and e._n1 is not e._n2:
                g.removeEdge(e)
        for m in ("closeness", "betweenness"):
            fast, slow = networkx_too(lambda: dict(zip(g._nodes_list(), session.ns["twoModeCentrality"]("side", m).values())))
            close({v: round(x * 1e5) for v, x in fast.items()}, {v: round(x * 1e5) for v, x in slow.items()})


def test_rich_club_matches_networkx(session):
    import networkx as nx
    import numpy as np
    from guess.structure import rewired_graph
    for seed in range(10):
        g = build(session, seed, p=0.3)
        G = nx.Graph()
        G.add_nodes_from(x._id for x in g._nodes_list())
        G.add_edges_from((e._n1._id, e._n2._id) for e in g._edges_list() if e._n1 is not e._n2)
        raw = nx.rich_club_coefficient(G, normalized=False)
        assert session.ns["richClub"](normalized=False, show=False) == raw, seed
        rng, acc = random.Random(seed), dict.fromkeys(raw, 0.0)
        for _ in range(3):
            rr = nx.rich_club_coefficient(rewired_graph(G, seed=rng.randint(0, 10 ** 9)), normalized=False)
            for k in acc:
                acc[k] += rr.get(k, 0.0)
        want = {k: raw[k] / (acc[k] / 3) if acc[k] else float("nan") for k in raw}
        got = session.ns["richClub"](trials=3, seed=seed, show=False)
        assert got.keys() == want.keys() and np.allclose(list(got.values()), list(want.values()), rtol=0, atol=0,
                                                         equal_nan=True), seed
