"""influenceMax, cugTest, segregation, cocitation / bibliographicCoupling, project(method="hwi")."""
import random

from guess.epidemic import contacts
from tests.test_twomode import _edges, _kind, _s, val


def _two_cliques(s):
    """Two 5-cliques joined by one edge; group = which clique."""
    a, b = [f"a{i}" for i in range(5)], [f"b{i}" for i in range(5)]
    _edges(s, [(x, y) for grp in (a, b) for i, x in enumerate(grp) for y in grp[i + 1:]] + [("a0", "b0")])
    s.run("addNodeField('grp', VARCHAR, None)")
    for x in a + b:
        s.run(f"{x}.grp = {x[0]!r}")


def test_influence_max_matches_a_forward_simulation():
    s = _s()
    _two_cliques(s)
    seeds = val(s, "influenceMax(2, beta=0.3, samples=20000)")
    assert {n.grp for n in seeds} == {"a", "b"}            # one seed per clique, not two overlapping ones
    out, _ = contacts(s.graph, 0.3)
    rng, tot = random.Random(2), 0
    for _ in range(4000):
        act, front = set(seeds), list(seeds)
        while front:
            new = [v for u in front for v, p in out[u] if v not in act and rng.random() < p and not act.add(v)]
            front = new
        tot += len(act)
    printed = [m["text"] for m in s.emit.msgs if m.get("type") == "text" and "expected reach" in m["text"]][-1]
    est = float(printed.split("expected reach ")[1].split(" of")[0].split(", ")[-1])
    assert abs(est - tot / 4000) < 0.25
    assert val(s, "len(influencer > 0)") == 2
    assert val(s, "influenceMax(1, model='linear').grp")


def test_cug_test_models():
    s = _s()
    _two_cliques(s)
    rows = val(s, "cugTest('transitivity', samples=50)").value
    by = {r["model"]: r for r in rows}
    assert by["density"]["observed"] > by["density"]["nullMean"] and by["density"]["pGreater"] < 0.05
    cen = {r["model"]: r for r in val(s, "cugTest('centralization', models='degrees', samples=20)").value}
    assert cen["degrees"]["pGreater"] == 1 and cen["degrees"]["pLess"] == 1   # degrees fixed: always equal
    ei = val(s, "cugTest('eiIndex', field=grp, samples=50)").value[0]
    assert ei["observed"] < ei["nullMean"] and ei["pLess"] < 0.05


def test_segregation_indices():
    s = _s()
    _two_cliques(s)
    rows = {r["group"]: r for r in val(s, "segregationIndex(grp)").value}
    # 21 ties, 1 across: across share 1/21; expected 1 - 2*5*4/(10*9) = 5/9
    text = [m["text"] for m in s.emit.msgs if m.get("type") == "text" and "Freeman" in m["text"]][-1]
    assert f"{1 - (1 / 21) / (5 / 9):.3f}" in text
    # clique a: 21 tie ends from its members, 20 inside; expected 4/9
    s_, w = 20 / 21, 4 / 9
    assert abs(rows["a"]["coleman"] - (s_ - w) / (1 - w)) < 1e-3
    assert 0.9 < rows["a"]["ssi"] <= 1.0
    assert val(s, "a1.ssi") > val(s, "a0.ssi")              # a0 has the tie out


def test_cocitation_and_coupling():
    s = _s()
    # p1 and p2 both cite x and y; p3 cites x
    _edges(s, [("p1", "x"), ("p1", "y"), ("p2", "x"), ("p2", "y"), ("p3", "x")], directed=True)
    s.run("cocitation()")
    assert val(s, "[e.shared for e in g.edges if {e.node1.name, e.node2.name} == {'x', 'y'}]") == [2]
    s.run("use('main')")
    s.run("bibliographicCoupling(method='salton')")
    pairs = val(s, "{tuple(sorted((e.node1.name, e.node2.name))): (e.shared, e.weight) for e in g.edges}")
    assert pairs[("p1", "p2")] == (2, 1.0)
    assert pairs[("p1", "p3")][0] == 1 and abs(pairs[("p1", "p3")][1] - 1 / 2 ** 0.5) < 1e-9


def test_half_weight_index():
    s = _s()
    # A in groups 1-4, B in 1-2: together 2, HWI = 2*2/(4+2), SRI = 2/4
    _edges(s, [("A", "g1"), ("A", "g2"), ("A", "g3"), ("A", "g4"), ("B", "g1"), ("B", "g2")])
    _kind(s, {"animal": ["A", "B"], "group": ["g1", "g2", "g3", "g4"]})
    s.run("project(kind, 'animal', method='hwi')")
    assert abs(val(s, "g.edges[0].weight") - 4 / 6) < 1e-9
    s.run("use('main')")
    s.run("project(kind, 'animal', method='sri')")
    assert abs(val(s, "g.edges[0].weight") - 0.5) < 1e-9
