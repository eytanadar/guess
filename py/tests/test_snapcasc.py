"""cascadesFromEvents (SNAP casc) and fitEpidemic (SNAP sir)."""
import numpy as np

from guess import snapcasc, snapgen
from guess.snapcasc import predict
from tests.test_small_batch import _s, ev


def _graph():
    """The sample graph plus two chains x0-x1-x2-x3 and y0-y1-y2, joined x3-y0, and a loner z."""
    s = _s()
    snapcasc.install(s)
    snapgen.install(s)
    g = s.graph
    for k in ["x0", "x1", "x2", "x3", "y0", "y1", "y2", "z"]:
        g.addNode(k)
    for a, b in [("x0", "x1"), ("x1", "x2"), ("x2", "x3"), ("x3", "y0"), ("y0", "y1"), ("y1", "y2")]:
        g.addEdge(g.getNodeByName(a), g.getNodeByName(b), False)
    return s


EVENTS = [("x0", 0), ("x1", 1), ("x2", 2.5), ("x3", 3), ("y0", 20), ("y1", 21), ("y2", 22), ("z", 1)]


def test_cascades_found_with_depth_edges_and_fields():
    s = _graph()
    s.ns["EV"] = EVENTS
    c = ev(s, "cascadesFromEvents(EV, 2)")
    assert len(c) == 2                                  # z alone is below minSize; 17 days split x from y
    names = [sorted(x._name for x in grp if hasattr(x, "_name")) for grp in c]
    assert names == [["x0", "x1", "x2", "x3"], ["y0", "y1", "y2"]]
    assert [r["depth"] for r in c.table] == [3, 2] and c.table[0]["duration"] == 3
    assert c.table[0]["start"] == "x0" and c.table[1]["start_time"] == 20
    assert c.times[0] == {"x0": 0, "x1": 1, "x2": 2.5, "x3": 3}
    g = s.graph
    assert [g.getNodeByName(k).cascade for k in ("x0", "y2", "z")] == [0, 1, -1]
    marked = sorted((e._n1._name, e._n2._name) for e in g._edges_list() if e.cascade_edge >= 0)
    assert marked == [("x0", "x1"), ("x1", "x2"), ("x2", "x3"), ("y0", "y1"), ("y1", "y2")]
    # a wider window joins them through x3 - y0; a rerun clears the old ids
    c2 = ev(s, "cascadesFromEvents(EV, 20)")
    assert len(c2) == 1 and c2.table[0]["size"] == 7 and g.getNodeByName("y2").cascade == 0
    # the output feeds inferNetwork
    assert s.run("c = cascadesFromEvents(EV, 2, show=false)\ninferNetwork(c.times)"), s.rec.of("error")
    assert s.workspaces["current"].startswith("inferred") and len(s.graph._edges_list()) >= 1


def test_items_sources_fields_and_csv():
    s = _graph()
    # the same chain for two items at overlapping times stays two cascades
    s.ns["EV"] = [("a", "x0", 0), ("a", "x1", 1), ("b", "x2", 0.5), ("b", "x3", 1)]
    c = ev(s, "cascadesFromEvents(EV, 2)")
    assert sorted(r["size"] for r in c.table) == [2, 2] and {r["item"] for r in c.table} == {"a", "b"}
    # an explicit source links without a graph edge
    s.ns["EV"] = [("m", "x0", 0, None), ("m", "z", 1, "x0"), ("m", "y2", 2, "z")]
    c = ev(s, "cascadesFromEvents(EV, 5)")
    assert len(c) == 1 and c.table[0]["size"] == 3 and c.table[0]["depth"] == 2
    # a node field of times (one event each; -1 = none)
    assert s.run("Node.t = -1")
    for k, t in EVENTS:
        s.graph.getNodeByName(k).t = t
    assert len(ev(s, "cascadesFromEvents(t, 2)")) == 2
    # a CSV file
    import os
    import tempfile
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w") as fh:
        fh.write("node,time\n" + "".join(f"{k},{t}\n" for k, t in EVENTS))
    try:
        assert len(ev(s, f"cascadesFromEvents({path!r}, 2)")) == 2
    finally:
        os.remove(path)
    assert not s.run("cascadesFromEvents(EV, 0)")


TRUE = {"beta": 0.5, "gamma": 0.2, "I0": 3, "N": 1000}


def test_fit_recovers_noiseless_sir_and_forms():
    s = _graph()
    y = [float(v) for v in predict("sir", "incidence", TRUE, 60)]
    s.ns["Y"] = y
    f = ev(s, "fitEpidemic(Y, population=1000)")
    assert abs(f.beta - 0.5) < 0.01 and abs(f.gamma - 0.2) < 0.01 and abs(f.R0 - 2.5) < 0.05
    assert abs(f.I0 - 3) < 0.1 and f.rmse < 0.01
    f = ev(s, "fitEpidemic(Y, show=false)")             # population estimated too
    assert abs(f.R0 - 2.5) < 0.1 and abs(f.N - 1000) < 50
    s.ns["D"] = {d + 10: v for d, v in enumerate(y)}
    f = ev(s, "fitEpidemic(D, population=1000, show=false)")
    assert f.days[0] == 10 and abs(f.R0 - 2.5) < 0.05
    prev = [float(v) for v in predict("sir", "prevalence", TRUE, 60)]
    s.ns["P"] = prev
    f = ev(s, "fitEpidemic(P, population=1000, kind='prevalence', show=false)")
    assert abs(f.gamma - 0.2) < 0.01
    assert not s.run("fitEpidemic(Y, model='SIS')") and not s.run("fitEpidemic(Y, population=10)")


def test_fit_noisy_counts_and_seir():
    s = _graph()
    y = np.random.default_rng(1).poisson(np.maximum(predict("sir", "incidence", TRUE, 60), 0))
    s.ns["Y"] = [int(v) for v in y]
    f = ev(s, "fitEpidemic(Y, population=1000, show=false)")
    assert abs(f.R0 - 2.5) < 0.3 and abs(f.gamma - 0.2) < 0.04
    ys = [float(v) for v in predict("seir", "incidence", {"beta": 0.6, "gamma": 0.2, "sigma": 0.3, "I0": 2, "N": 500}, 90)]
    s.ns["Y"] = ys
    f = ev(s, "fitEpidemic(Y, model='SEIR', population=500, show=false)")
    assert abs(f.R0 - 3) < 0.1 and abs(f.sigma - 0.3) < 0.03


def test_fit_from_onset_field_and_spread():
    s = _graph()
    assert s.run("Node.onset = -1")
    for k, t in [("x0", 0), ("x1", 1), ("x2", 1), ("x3", 2), ("y0", 2), ("y1", 3), ("y2", 5), ("z", 4)]:
        s.graph.getNodeByName(k).onset = t
    f = ev(s, "fitEpidemic(onset, show=false)")
    assert f.N == len(s.graph._nodes_list()) and f.observed == [1, 2, 2, 1, 1, 1]
    assert s.run("spread(g.nodes[:2], beta=0.3, gamma=0.2, seed=1, show=false)"), s.rec.of("error")
    f = ev(s, "fitEpidemic()")
    assert f.R0 > 0 and len(f.fitted) == len(f.observed) == len(f.days)
