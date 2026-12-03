"""RolX roles (rolxRoles): planted hubs, leaves and clique members come apart."""
import time

from guess import Session, rolx
from tests.test_gython import Recorder
from tests.test_small_batch import _s, ev


def _planted(stars=8, leaves=10, cliques=8, size=6):
    """Stars (hub + leaves), each hub tied to one node of a ring of cliques."""
    s = Session(Recorder())
    rolx.install(s)
    g = s.graph
    add = lambda name: g.addNode(name)
    for c in range(cliques):
        ms = [add(f"c{c}_{i}") for i in range(size)]
        for i in range(size):
            for j in range(i + 1, size):
                g.addUndirectedEdge(ms[i], ms[j])
    for c in range(cliques):
        g.addUndirectedEdge(s.ns[f"c{c}_0"], s.ns[f"c{(c + 1) % cliques}_1"])
    for h in range(stars):
        hub = add(f"h{h}")
        for i in range(leaves):
            g.addUndirectedEdge(hub, add(f"h{h}l{i}"))
        g.addUndirectedEdge(hub, s.ns[f"c{h % cliques}_2"])
    return s


def _main(s, names):
    return {s.ns[n].rolx for n in names}


def test_planted_roles_are_found_and_explained():
    s = _planted()
    assert s.run("__r = rolxRoles()")
    r = s.ns["__r"]
    hubs = _main(s, [f"h{h}" for h in range(8)])
    leaves = _main(s, [f"h{h}l{i}" for h in range(8) for i in range(10)])
    inner = _main(s, [f"c{c}_{i}" for c in range(8) for i in (3, 4, 5)])
    assert len(hubs) == len(leaves) == len(inner) == 1
    assert len(hubs | leaves | inner) == 3
    hub = hubs.pop()
    assert "degree" in r.explain[hub].split(";")[0] and r.explain[hub].startswith("high")
    assert r.labels[hub] == "hub" and r.labels[inner.pop()] == "clique member"
    assert len(r) == len(r.explain) >= 3 and sum(r.sizes) == len(s.graph.nodes)
    for x in s.graph.nodes:
        shares = [getattr(x, f"rolx{k}") for k in range(len(r))]
        assert abs(sum(shares) - 1) < 1e-3 and all(0 <= v <= 1 for v in shares)
        assert max(range(len(r)), key=shares.__getitem__) == x.rolx
    assert s.graph.node_schema["rolx"].categorical
    assert "RolX" in repr(r) and r.__guess_segment__()["g"][1]["tbl"]["rows"]


def test_given_count_and_seed_are_deterministic():
    a, b = _planted(), _planted()
    ra, rb = (x.ns["__r"] for x in (a, b) if x.run("__r = rolxRoles(4, seed=3)"))
    assert len(ra) == 4 and ra.sizes == rb.sizes and ra.explain == rb.explain
    assert [n.rolx0 for n in a.graph.nodes] == [n.rolx0 for n in b.graph.nodes]


def test_sample_graph_runs_quickly():
    s = _s()
    rolx.install(s)
    t = time.time()
    r = ev(s, "rolxRoles()")
    assert time.time() - t < 5
    assert 2 <= len(r) <= rolx.MAX_ROLES and sum(r.sizes) == len(s.graph.nodes)
    assert s.run("pieChart([rolx0, rolx1])"), s.rec.of("error")
    assert not s.run("rolxRoles(1)")
