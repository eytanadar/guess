"""The compiled all-sources shortest paths (guess/kernel/paths_kernel.c) against the Python code
they replace: stress, domain / proximity prestige, radiality, integration, wcloseness and
groupCentrality's betweenness."""
import random

import networkx as nx
import pytest

from guess import analysis, ergmkernel, igr, measures, orastats
from guess.structure import _undirected
from tests.test_nx_speedups import build, close, session  # noqa: F401 (fixture)

if ergmkernel.paths_backend() is None:
    pytest.skip("no C compiler for the kernel", allow_module_level=True)


def both(monkeypatch, f, *args):
    """f(*args) with the kernel, then without it."""
    fast = f(*args)
    with monkeypatch.context() as m:
        m.setattr(ergmkernel, "paths_backend", lambda: None)
        return fast, f(*args)


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("directed", [False, True])
def test_fields_match_python(session, monkeypatch, seed, directed):  # noqa: F811
    g = build(session, seed, directed, weights=(1.0, 2.0, 0.5, 0.0, -1.0))
    fast, slow = both(monkeypatch, analysis._stress, g)
    assert fast == slow
    for f in (measures._domain_prestige, measures._proximity_prestige,
              lambda g: orastats._rd(g, "out"), lambda g: orastats._rd(g, "in")):
        fast, slow = both(monkeypatch, f, g)
        assert fast == slow
    fast, slow = both(monkeypatch, analysis._wcloseness, g)
    close(fast, slow)
    old = igr.ENABLED[0]
    try:
        igr.ENABLED[0] = False
        with monkeypatch.context() as m:
            m.setattr(ergmkernel, "paths_backend", lambda: None)
            close(fast, analysis._wcloseness(g))          # networkx too
    finally:
        igr.ENABLED[0] = old


@pytest.mark.parametrize("seed", range(10))
def test_group_betweenness(session, monkeypatch, seed):  # noqa: F811
    g = build(session, seed, p=0.15 if seed % 2 else None)
    nodes = g._nodes_list()
    group = random.Random(seed).sample(nodes, max(1, len(nodes) // 5))
    fast, slow = both(monkeypatch, session.ns["groupCentrality"], group)
    assert fast.keys() == slow.keys()
    # networkx's answer depends on the group's order when the graph is disconnected: compare
    # with the definition, every shortest path listed
    G, C = _undirected(g), set(group)
    acc = 0.0
    for a in G:
        for b in G:
            if a is not b and a not in C and b not in C and nx.has_path(G, a, b):
                ps = list(nx.all_shortest_paths(G, a, b))
                acc += sum(1 for p in ps if C & set(p[1:-1])) / len(ps)
    out = len(G) - len(C)
    assert abs(fast["betweenness"] - acc / (out * (out - 1))) < 1e-12, (fast, acc)
    if nx.is_connected(G):
        assert abs(fast["betweenness"] - slow["betweenness"]) < 1e-12, (fast, slow)


def test_stress_huge_counts(session, monkeypatch):  # noqa: F811
    """A chain of 4-cycles: path counts double each link, past 2^63 (Python's ints are exact)."""
    g = build(session, 0, extras=False, p=0)
    for v in list(g._nodes_list()):
        g.removeNode(v)
    hubs = [g.addNode("h0")]
    for i in range(70):
        a, b, h = g.addNode(f"a{i}"), g.addNode(f"b{i}"), g.addNode(f"h{i + 1}")
        for x in (a, b):
            g.addEdge(hubs[-1], x, False)
            g.addEdge(x, h, False)
        hubs.append(h)
    fast, slow = both(monkeypatch, analysis._stress, g)
    assert max(slow[0].values()) > 2 ** 63
    for v, y in slow[0].items():
        assert abs(fast[0][v] - y) <= 1e-12 * max(y, 1), (v, fast[0][v], y)
