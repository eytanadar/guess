"""Shared-item groups (bipartite cores) and signed triads (guess.snapmisc)."""
import random
from pathlib import Path

from guess import snapmisc
from guess.snapmisc import find_cores
from tests.test_small_batch import _s, ev

CLAIMS = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "claims-SIMULATED.gdf"


def _m(code=""):
    s = _s()
    snapmisc.install(s)
    if code:
        assert s.run(code), s.rec.of("error")
    return s


def _names(ns):
    return sorted(n._name for n in ns)


def _two_mode(s, planted, noise_people=40, noise_items=30, seed=3):
    """people p*, items i*; `planted` = [(people, items)] complete cores; plus random sparse links."""
    s.run("newGraph('b')\nNode.kind = ''")
    g = s.graph
    rng = random.Random(seed)
    nodes = {}

    def node(nm, kind):
        if nm not in nodes:
            nodes[nm] = g.addNode(nm)
            nodes[nm].kind = kind
        return nodes[nm]
    for ppl, its in planted:
        for p in ppl:
            for i in its:
                g.addEdge(node(p, "person"), node(i, "item"), False)
    for k in range(noise_people):
        for i in rng.sample(range(noise_items), 2):      # two random items each
            g.addEdge(node(f"q{k}", "person"), node(f"j{i}", "item"), False)
    s.rec.clear()
    return g


def test_planted_core_found_exactly_and_maximal():
    s = _m()
    ppl, its = ["p1", "p2", "p3", "p4"], ["i1", "i2", "i3"]
    _two_mode(s, [(ppl, its)], noise_people=20, noise_items=60)
    rows = ev(s, "sharedItemGroups(kind, 'person')").value
    assert len(rows) == 1
    r = rows[0]
    assert (_names(r["who"]), _names(r["shared"])) == (ppl, its)
    assert (r["members"], r["items"]) == (4, 3)
    assert ev(s, "p1.shared_group") == 0 and ev(s, "i2.shared_group_role") == "item"
    assert ev(s, "q0.shared_group") == -1
    assert len(r["_links"]["group"]) == 4 + 3 + 12       # nodes and the core's edges


def test_only_maximal_cores_and_overlaps():
    # a K(5,3) contains many K(3,2)s: only the K(5,3) is reported; plus a K(3,4) sharing p1
    core = {f"p{k}": {"a", "b", "c"} for k in range(5)}
    core["p0"] |= {"x", "y", "z", "w"}
    core.update({"r1": {"x", "y", "z", "w"}, "r2": {"x", "y", "z", "w"}})
    cores = find_cores(core, 3, 2)
    got = {(tuple(sorted(L)), tuple(sorted(R))) for L, R in cores}
    assert got == {(("p0", "p1", "p2", "p3", "p4"), ("a", "b", "c")), (("p0", "r1", "r2"), ("w", "x", "y", "z"))}
    # one member is enough when minMembers=1: p0 alone has the most items
    cores2 = find_cores(core, 1, 5)
    assert [(sorted(L), sorted(R)) for L, R in cores2] == [(["p0"], ["a", "b", "c", "w", "x", "y", "z"])]


def test_brute_force_agrees_on_random_bipartite():
    import itertools
    rng = random.Random(7)
    fans = {f"m{k}": {f"t{i}" for i in range(8) if rng.random() < 0.5} for k in range(9)}
    got = {(frozenset(L), frozenset(R)) for L, R in find_cores(fans, 2, 2)}
    want = set()
    for k in range(2, 10):
        for L in itertools.combinations(fans, k):
            R = frozenset.intersection(*(frozenset(fans[a]) for a in L))
            if len(R) >= 2:
                Lc = frozenset(a for a in fans if R <= fans[a])        # closure: everyone sharing R
                want.add((Lc, R))
    assert got == want


def test_two_mode_field_items_filter_and_directed_trawling():
    s = _m()
    _two_mode(s, [(["p1", "p2", "p3"], ["i1", "i2"])], noise_people=0)
    g = s.graph
    g.addNode("d1").kind = "doctor"
    for p in ("p1", "p2", "p3"):
        g.addEdge(ev(s, p), ev(s, "d1"), False)
    rows = ev(s, "sharedItemGroups(kind, 'person')").value
    assert _names(rows[0]["shared"]) == ["d1", "i1", "i2"]
    rows = ev(s, "sharedItemGroups(kind, 'person', items='item')").value
    assert _names(rows[0]["shared"]) == ["i1", "i2"]
    assert not s.run("sharedItemGroups(kind)")           # three kinds: must say which are members
    # directed, no field: fans -> centres
    s.run("newGraph('w')")
    g = s.graph
    fans = [g.addNode(f"f{k}") for k in range(4)]
    centres = [g.addNode(f"c{k}") for k in range(3)]
    for f in fans:
        for c in centres:
            g.addEdge(f, c, True)
    g.addEdge(centres[0], fans[0], True)                 # a back link does not make c0 a member of anything
    rows = ev(s, "sharedItemGroups(minMembers=4, minItems=3)").value
    assert len(rows) == 1 and _names(rows[0]["who"]) == ["f0", "f1", "f2", "f3"]


def test_claims_rings():
    s = _m(f"makeFromGDF({str(CLAIMS)!r})")
    import time
    t = time.time()
    rows = ev(s, "sharedItemGroups(kind, 'person', ['phone', 'address'], minMembers=3, minItems=2)").value
    took = time.time() - t
    assert took < 5
    # four groups, every member from a planted ring, all three rings found; no innocent people
    assert [(r["members"], r["items"]) for r in rows] == [(5, 2), (4, 2), (4, 2), (3, 2)]
    assert {n.ring for r in rows for n in r["who"]} == {"ring 1", "ring 2", "ring 3"}
    s.rec.clear()
    assert s.run("sharedItemGroups(kind, 'person', ['phone', 'address'])"), s.rec.of("error")
    tbl = [seg["tbl"] for m in s.rec.of("out") for seg in m["segs"] if isinstance(seg, dict) and "tbl" in seg]
    assert tbl and tbl[0]["cols"] == ["group", "members", "items", "who", "shared"] and len(tbl[0]["rows"]) == 4


def _signed(s, edges, directed=False):
    s.run("newGraph('sg')\nEdge.sign = " + ("''" if isinstance(edges[0][2], str) else "0"))
    g = s.graph
    nodes = {}
    for a, b, sg in edges:
        for x in (a, b):
            if x not in nodes:
                nodes[x] = g.addNode(str(x))
        g.addEdge(nodes[a], nodes[b], directed, sign=sg)
    s.rec.clear()
    return g


def test_balanced_network_has_no_unbalanced_triads():
    rng = random.Random(2)
    camp = {k: k % 2 for k in range(30)}
    edges = [(a, b, 1 if camp[a] == camp[b] else -1)
             for a in range(30) for b in range(a + 1, 30) if rng.random() < 0.4]
    s = _m()
    _signed(s, edges)
    rows = {r["triad"]: r for r in ev(s, "signedTriads()").value}
    assert rows["++-"]["count"] == 0 and rows["---"]["count"] == 0
    assert rows["+++"]["surprise"] > 2 and rows["+--"]["surprise"] > 2
    assert rows["++-"]["surprise"] < 0 and rows["---"]["surprise"] < 0
    shuf = {r["triad"]: r for r in ev(s, "signedTriads(trials=50, seed=1)").value}
    assert shuf["+++"]["surprise"] > 2 and shuf["++-"]["surprise"] < -2
    assert shuf["+--"]["count"] == rows["+--"]["count"]
    # string signs work and a triangle links to its edges
    s2 = _m()
    _signed(s2, [("a", "b", "+"), ("b", "c", "+"), ("a", "c", "-")])
    r = {r["triad"]: r for r in ev(s2, "signedTriads()").value}
    assert r["++-"]["count"] == 1 and len(r["++-"]["_links"]["count"]) == 3


def test_status_on_planted_hierarchy():
    rng = random.Random(5)
    n = 60
    status = list(range(n))
    rng.shuffle(status)
    edges = []
    for a in range(n):
        for b in rng.sample(range(n), 8):
            if a != b:
                edges.append((a, b, 1 if status[b] > status[a] else -1))   # + to those above, - to those below
    s = _m()
    _signed(s, edges, directed=True)
    rows = ev(s, "signedTriads()").value
    assert len(rows) == 16
    big = [r for r in rows if r["count"] >= 30]
    assert len(big) >= 12
    # A +> X +> B: B is above X; generative surprise should be positive
    up = next(r for r in rows if (r["A-X"], r["X-B"]) == ("A +> X", "X +> B"))
    assert up["positive"] == 1 and up["generative"] > 2 and up["receptive"] > 0 and up["status"]
    down = next(r for r in rows if (r["A-X"], r["X-B"]) == ("A -> X", "X -> B"))
    assert down["generative"] < -2 and down["status"]
    assert all(r["status"] for r in big)
    s.rec.clear()
    assert s.run("signedTriads()\nsignedTriads(test='balance', trials=20)"), s.rec.of("error")
    assert len([m for m in s.rec.of("out") if any(isinstance(x, dict) and "tbl" in x for x in m["segs"])]) == 2
    assert not s.run("signedTriads(test='nope')")
