"""saomPath (docs/SAOM_PLAN.md step 6): the recorded ministeps replay to the run's end state,
and the graph's ranges and timed values show each change in turn."""
import numpy as np

from guess.saomviz import record
from tests.test_saom import W, behaviour_sampson
from tests.test_small_batch import ev


def replay(rec, X, z):
    X, z = X.copy(), None if z is None else z.copy()
    for kind, i, j in rec:
        if kind == "net" and j != i:
            X[i, j] = 1 - X[i, j]
        elif kind == "beh":
            z[i] += j
    return X, z


def test_recorded_ministeps_replay_to_the_end_state():
    s = behaviour_sampson()
    f = ev(s, f"saom(outdegree + recip + simX(z) + Behaviour(z, linear + avSim), {W}, seed=1, phase3=50)")
    data = f._sim[0]
    for m in (0, 1):
        rec, X, z = record(f, m, np.random.default_rng(3))
        assert {k for k, _i, _j in rec} == {"net", "beh"}
        X2, z2 = replay(rec, data.Y[m], data.beh.waves[m])
        assert (X2 == X).all() and (z2 == z).all()


def test_saom_path_shows_each_change():
    s = behaviour_sampson()
    f = ev(s, f"saom(outdegree + recip + simX(z) + Behaviour(z, linear + avSim), {W}, seed=1, phase3=50)")
    data = f._sim[0]
    rec, X, z = record(f, 1, np.random.default_rng(5))
    rows = ev(s, "saomPath(__r, period=2, seed=5)")
    assert len(rows) == sum((k == "net" and i != j) or (k == "beh" and j != 0) for k, i, j in rec)
    assert sum(r["change"].startswith("z ") for r in rows) == sum(k == "beh" and j != 0 for k, i, j in rec)
    idx = {nm: k for k, nm in enumerate(data.names)}

    def shown(t):
        s.run(f"showTime({t})")
        A = np.zeros_like(X)
        for e in s.graph._edges_list():
            if e.visible:
                A[idx[e._n1._name], idx[e._n2._name]] = 1
        return A, np.array([s.graph._nodes[nm].z for nm in data.names])

    A, zs = shown(0)
    assert (A == data.Y[1]).all() and (zs == data.beh.waves[1]).all()
    A, zs = shown(len(rows))
    assert (A == X).all() and (zs == z).all()
    k = next(r["step"] for r in rows if r["change"].startswith("names"))
    a, b = rows[k - 1]["actor"], rows[k - 1]["change"].split(" ", 1)[1]        # names may have spaces
    assert not shown(k - 1)[0][idx[a], idx[b]] and shown(k)[0][idx[a], idx[b]]


def test_saom_path_on_two_networks_groups_and_two_mode():
    """network= plays the second network (the first stays as it was), group= one group's waves, and a
    two-mode network its actors' ties to the second mode, ending at the recorded run's networks."""
    from tests.test_saom import sampson
    s = sampson()
    assert s.run("Edge.relation = 'like'\n"
                 "for st in ['w1', 'w2', 'w3']:\n    loadState(st)\n"
                 "    for e in list(g.edges):\n        if e.nominations > 1:\n"
                 "            a = addDirectedEdge(e.node2, e.node1)\n            a.relation = 'esteem'\n"
                 "    saveState(st)"), s.rec.of("error")
    f = ev(s, f"saom(outdegree + recip + crprod + Network(esteem, outdegree + crprodRecip), {W}, seed=1, phase3=50)")
    data = f._sim[0]
    rec, _X, _z = record(f, 0, np.random.default_rng(4))
    W2 = data.net2.Y[0].copy()
    for k, i, j in rec:
        if k == "net2" and i != j:
            W2[i, j] = 1 - W2[i, j]
    rows = ev(s, "saomPath(__r, network='esteem', seed=4)")
    assert len(rows) == sum(k == "net2" and i != j for k, i, j in rec)
    idx = {nm: k for k, nm in enumerate(data.names)}
    s.run(f"showTime({len(rows)})")

    def shown(rel):
        A = np.zeros_like(W2)
        for e in s.graph._edges_list():
            if e.visible and e.relation == rel:
                A[idx[e._n1._name], idx[e._n2._name]] = 1
        return A
    assert (shown("esteem") == W2).all() and (shown("like") == data.Y[0]).all()
    # groups as lists of waves: the group's own saved states
    g2 = ev(s, "saom(outdegree + recip, waves=[['w1', 'w2'], ['w2', 'w3']], seed=1, phase3=50)")
    s.ns["g2"] = g2
    rows = ev(s, "saomPath(g2, group='g2')")
    assert rows and any("g2: w2 -> w3" in m["text"] for m in s.rec.of("text"))
