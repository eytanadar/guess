"""graphletOrbits, graphletSimilar, graphletAgreement: graphlet orbit counts."""
import itertools
import random

import numpy as np

from guess.orbits import gdd_agreement, orbit_counts
from tests.test_twomode import _s, val

# sorted degrees within four connected nodes -> {degree in it: orbit}
SHAPES = {(1, 1, 2, 2): {1: 4, 2: 5}, (1, 1, 1, 3): {1: 6, 3: 7}, (2, 2, 2, 2): {2: 8},
          (1, 2, 2, 3): {1: 9, 2: 10, 3: 11}, (2, 2, 3, 3): {2: 12, 3: 13}, (3, 3, 3, 3): {3: 14}}


def brute(n, edges):
    """Every node's orbit counts by looking at every set of 2, 3 and 4 nodes."""
    E = {frozenset(e) for e in edges if e[0] != e[1]}
    o = np.zeros((n, 15), int)
    for k in (2, 3, 4):
        for sub in itertools.combinations(range(n), k):
            deg = {x: sum(frozenset((x, y)) in E for y in sub if y != x) for x in sub}
            m = sum(deg.values()) // 2
            if min(deg.values()) == 0 or m < k - 1:
                continue                     # not connected
            for x in sub:
                if k == 2:
                    o[x, 0] += 1
                elif k == 3:
                    o[x, 3 if m == 3 else 2 if deg[x] == 2 else 1] += 1
                else:
                    o[x, SHAPES[tuple(sorted(deg.values()))][deg[x]]] += 1
    return o


def test_matches_brute_force_on_random_graphs():
    rnd = random.Random(1)
    for trial in range(12):
        n = rnd.randint(4, 11)
        p = rnd.choice([0.2, 0.4, 0.6, 0.85])
        edges = [(a, b) for a, b in itertools.combinations(range(n), 2) if rnd.random() < p]
        edges += edges[:2] + [(0, 0)]        # repeats and a self-loop are ignored
        assert (orbit_counts(n, edges) == brute(n, edges)).all(), trial


def test_command_fields_table_and_similarity():
    s = _s()
    # a 4-clique a-b-c-d with a tail d-e and a pendant f on e
    for a, b in [("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("b", "d"), ("c", "d"), ("d", "e"), ("e", "f")]:
        for x in (a, b):
            if x not in s.graph._nodes:
                s.run(f"addNode({x!r})")
        s.run(f"addEdge({a}, {b})")
    s.run("addDirectedEdge(e, d)")           # a second, directed copy: still one edge
    rows = val(s, "graphletOrbits().value")
    assert [n for n in ("orbit0", "orbit3", "orbit14") if val(s, n) is None] == []
    assert val(s, "[n.orbit0 for n in g.nodes]") == val(s, "[len(set(n.getNeighbors())) for n in g.nodes]")
    assert val(s, "(a.orbit3, d.orbit3, e.orbit3, a.orbit14, f.orbit14)") == (3, 3, 0, 1, 0)
    assert val(s, "(f.orbit4, f.orbit1, e.orbit2)") == (3, 1, 1)   # f ends paths f-e-d-x (3) and f-e-d
    by = {r["orbit"]: r for r in rows}
    assert by[14]["total"] == 4 and by[14]["nodes"] == 4 and by[0]["total"] == 16
    top = val(s, "[r['node'].name for r in graphletSimilar(a, count=2).value]")
    assert top == ["b", "c"]
    assert val(s, "b.gdv_similarity") == 1.0
    assert not s.run("graphletSimilar(3)")


def test_agreement():
    rnd = random.Random(2)
    edges = [(a, b) for a, b in itertools.combinations(range(30), 2) if rnd.random() < 0.15]
    o = orbit_counts(30, edges)
    assert gdd_agreement(o, o) == [1.0] * 15
    s = _s()
    s.run("addNode('p'); addNode('q'); addNode('r'); addEdge(p, q); addEdge(q, r)")
    s.run("subgraph([p, q], name='pair')")
    res = val(s, "graphletAgreement('main')")
    assert 0 <= res["geometric"] <= res["arithmetic"] < 1
    assert val(s, "graphletAgreement('main')")["orbits"][0] < 1    # degrees 1 only vs 1,1,2
    assert not s.run("graphletAgreement('nope')")
