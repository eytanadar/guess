"""Forest fire model, graph sampling and network inference (snapgen)."""
import heapq
import math
import random

from guess import snapgen
from tests.test_small_batch import _s, ev


def _ss():
    s = _s()
    snapgen.install(s)
    return s


def test_forest_fire_heavy_tail_and_densifies():
    s = _ss()
    assert s.run("makeForestFire(1500, layout=false)"), s.rec.of("error")
    g = s.graph
    assert len(g.nodes) == 1500 and "makeForestFire" in g.source["command"]
    born = {v._name: v.born for v in g.nodes}
    assert sorted(born.values()) == list(range(1500))
    assert all(e.born == born[e._n1._name] > born[e._n2._name] for e in g.edges)   # new -> old
    deg = sorted((len(v._inc) for v in g.nodes), reverse=True)
    assert deg[0] > 8 * sum(deg) / len(deg)                    # hubs far above the mean
    # densification: edges among the first k nodes grow faster than k
    def m(k):
        return sum(1 for e in g.edges if e.born < k)
    assert math.log(m(1500) / m(150)) / math.log(10) > 1.05


def test_sample_graph_methods_open_new_tabs():
    for method in ("forestfire", "randomwalk", "nodes", "edges"):
        s = _ss()
        s.run("Node.tag = 'x'")
        table = ev(s, f"sampleGraph(60, method={method!r})")
        assert s.workspaces["current"] == "main sample", method
        assert 60 <= len(s.graph.nodes) <= 61, (method, len(s.graph.nodes))
        assert "dept" in s.graph.node_schema and "tag" in s.graph.node_schema
        rows = {r["measure"]: r for r in table.value}
        assert rows["nodes"]["original"] == 402 and rows["nodes"]["sample"] == len(s.graph.nodes)
        assert "main" in s.workspaces["stored"]
    assert not s.run("sampleGraph(5000)")


def simulate(edges, n, count, rnd, beta=0.6, window=6.0):
    """Continuous-time independent cascades with exponential (rate 1) delays."""
    out = {}
    for a, b in edges:
        out.setdefault(a, []).append(b)
    cascades = []
    for _ in range(count):
        src = rnd.randrange(n)
        t, heap = {}, [(0.0, src)]
        while heap:
            tm, v = heapq.heappop(heap)
            if v in t or tm > window:
                continue
            t[v] = tm
            for u in out.get(v, []):
                if u not in t and rnd.random() < beta:
                    heapq.heappush(heap, (tm + rnd.expovariate(1.0), u))
        if len(t) > 1:
            cascades.append({f"nd{v}": x for v, x in t.items()})
    return cascades


def _truth(s, n=40):
    assert s.run(f"makeForestFire({n}, forward=0.2, backward=0.1, seed=3, layout=false)")
    idx = lambda v: int(v._name[2:])
    return [(idx(e._n2), idx(e._n1)) for e in s.graph.edges]   # infection flows old -> new


def _score(s, true):
    got = {(int(e._n1._name[2:]), int(e._n2._name[2:])) for e in s.graph.edges}
    hit = len(got & set(true))
    return hit / len(got), hit / len(true)


def test_netinf_recovers_known_network():
    s = _ss()
    true = _truth(s)
    s.ns["casc"] = simulate(true, 40, 400, random.Random(1))
    assert s.run(f"inferNetwork(casc, edges={len(true)})"), s.rec.of("error")
    assert s.workspaces["current"] == "inferred" and len(s.graph.nodes) == 40
    p, r = _score(s, true)
    chance = len(true) / (40 * 39)
    assert p > 0.7 and r > 0.7 and p > 10 * chance, (p, r)
    assert all(e.weight > 0 for e in s.graph.edges) and min(e.rank for e in s.graph.edges) == 1
    assert "precision" in "".join(x.get("text", "") for x in s.rec.of("text"))


def test_netrate_and_other_inputs(tmp_path):
    s = _ss()
    true = _truth(s)
    casc = simulate(true, 40, 400, random.Random(2))
    s.ns["ev"] = [(c, v, t) for c, d in enumerate(casc) for v, t in d.items()]
    assert s.run(f"inferNetwork(ev, model='netrate', horizon=6, edges={len(true)})"), s.rec.of("error")
    p, r = _score(s, true)
    assert p > 0.7 and r > 0.7, (p, r)
    # a single cascade from a node field, and a CSV of events
    s.run("use('main')")
    s.run("spread([nd0], model='SI', beta=0.5, steps=20, show=false)")
    assert s.run("inferNetwork(infected_at, name='one')"), s.rec.of("error")
    assert s.workspaces["current"] == "one"
    path = tmp_path / "events.csv"
    path.write_text("cascade,node,time\n1,a,0\n1,b,1\n2,a,0\n2,b,2\n2,c,3\n")
    assert s.run(f"inferNetwork({str(path)!r}, name='csv')"), s.rec.of("error")
    assert {v._name for v in s.graph.nodes} >= {"a", "b", "c"}
    assert ("a", "b") in {(e._n1._name, e._n2._name) for e in s.graph.edges}
    assert not s.run("inferNetwork(infected_at, model='bogus')")
