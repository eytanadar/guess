import math

from tests.test_small_batch import _s, ev

ANGLE = ("[(lambda t: min(t, 180 - t))(math.degrees(math.atan2("
         "abs((e.node2.x-e.node1.x)*(f.node2.y-f.node1.y)-(e.node2.y-e.node1.y)*(f.node2.x-f.node1.x)), "
         "(e.node2.x-e.node1.x)*(f.node2.x-f.node1.x)+(e.node2.y-e.node1.y)*(f.node2.y-f.node1.y)))) "
         "for e, f in edgeCrossings(pairs=true)]")


def test_bigangle_opens_crossings_and_spreads_edges():
    s = _s()
    assert s.run("import math\nmakeSample('karate')\n"
                 "import random\nrandom.seed(1)\nfor n in g.nodes:\n    n.x = random.uniform(0, 500); n.y = random.uniform(0, 500)\n"
                 "saveState('start')"), s.rec.of("error")
    out = {}
    for name, args in (("spring", "cosine=0, sine=0"), ("cos", "sine=0"), ("sin", "cosine=0")):
        assert s.run(f"loadState('start')\nbigAngleLayout({args})"), s.rec.of("error")
        angles = ev(s, ANGLE)
        out[name] = (sum(angles) / len(angles), ev(s, "layoutStats()['angularResolution']"))
        assert all(math.isfinite(v) for v in ev(s, "[n.x + n.y for n in g.nodes]"))
    assert out["cos"][0] > out["spring"][0]            # crossings nearer right angles
    assert out["sin"][1] > out["spring"][1]            # edges spread more evenly around nodes
    assert s.run("p = list(g.nodes)[0]\np.fixed = true\nx0 = p.x\nbigAngleLayout(iterations=20)") and ev(s, "p.x == x0")
    assert not s.run("bigAngleLayout(length=0)")
