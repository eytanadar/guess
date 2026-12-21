"""ORA organization-design measures (orgdesign): hand-computed values on a tiny
meta-network, sanity on makeSample("org"), free class names, keyEntities."""
import math

import numpy as np
import pytest

from tests.test_metanet import _s, val

E1 = math.exp(-1)


def tiny(classes=("agent", "task", "knowledge"), contact=True):
    """a1-a2; a1-t1, a2-t2; a1-k1, a2-k1; t1-k1, t2-k2; t1-t2."""
    a, t, k = classes
    s = _s("addNodeField('nodeclass', VARCHAR, None)")
    for n, c in [("a1", a), ("a2", a), ("t1", t), ("t2", t), ("k1", k), ("k2", k)]:
        assert s.run(f"addNode({n!r}).nodeclass = {c!r}")
    for x, y in [("a1", "a2")] * contact + [("a1", "t1"), ("a2", "t2"), ("a1", "k1"), ("a2", "k1"),
                                            ("t1", "k1"), ("t2", "k2"), ("t1", "t2")]:
        assert s.run(f"addEdge({x}, {y})")
    return s


def field(s, name, nodes):
    return [val(s, f"{n}.{name}") for n in nodes]


def test_congruence_by_hand():
    s = tiny()
    c = val(s, "congruence()")
    # a1 needs k1 (has it), a2 needs k2 (lacks it, and holds k1 for nothing)
    assert field(s, "knowledge_needs", ["a1", "a2", "t1", "t2"]) == [0, 1, 0, 1]
    assert field(s, "knowledge_waste", ["a1", "a2", "t1", "t2"]) == [0, 1, 0, 1]
    for k in ("agent knowledge needs", "agent knowledge waste", "task knowledge needs", "task knowledge waste",
              "strict knowledge congruence"):
        assert c[k] == pytest.approx(0.5), k
    assert c["communication congruence"] == 1 and c["social technical congruence"] == 1
    assert field(s, "agent_communication", ["a1", "a2"]) == [1, 1]
    assert field(s, "individual_congruence", ["a1", "a2"]) == [1, 1]
    s2 = tiny(contact=False)                         # the handoff t1 -> t2 is no longer covered
    c2 = val(s2, "congruence()")
    assert c2["communication congruence"] == 0 and c2["social technical congruence"] == 0
    assert field(s2, "individual_congruence", ["a1"]) == [0]


def test_workload_by_hand():
    s = tiny()
    assert s.run("workload()")
    assert field(s, "knowledge_workload", ["a1", "a2"]) == [0.5, 0]
    assert field(s, "actual_workload", ["a1", "a2"]) == [0.5, 0]        # no resources: the same
    assert field(s, "potential_workload", ["a1", "a2"]) == [0.5, 0.5]
    assert field(s, "personnel_cost", ["a1", "a2"]) == [pytest.approx(0.6)] * 2   # (1+1+1) / (1+2+2)
    # terms x1, x2, x3, x5, x7, x9, x10 (no resources): a1 1,.5,0,.5,.25,0,.25; a2 the same but x9 = 1
    assert field(s, "cognitive_demand", ["a1", "a2"]) == [pytest.approx(2.5 / 7), pytest.approx(3.5 / 7)]


def test_exclusivity_by_hand():
    s = tiny()
    assert s.run("exclusivity()")
    assert field(s, "knowledge_exclusivity", ["a1", "a2"]) == [pytest.approx(E1)] * 2
    assert field(s, "task_exclusivity", ["a1", "a2"]) == [1, 1]
    assert field(s, "knowledge_access", ["a1", "a2"]) == [0, 0]
    assert s.run("addEdge(a1, k2)\nexclusivity()")                  # a1 alone knows k2 and has one contact
    assert field(s, "knowledge_exclusivity", ["a1"]) == [pytest.approx(E1 + 1)]
    assert field(s, "knowledge_access", ["a1", "a2"]) == [1, 1]


def test_task_completion_by_hand():
    s = tiny()
    t = val(s, "taskCompletion()")
    assert t == {"knowledge task completion": 0.5, "knowledge negotiation": 0.5, "knowledge under supply": 0.5,
                 "overall task completion": 0.5}


def test_situation_awareness_and_potential_errors_by_hand():
    s = tiny()
    w = val(s, "situationAwareness()")
    assert w["dyad"][0, 1] == pytest.approx(1.5) and w["network"] == pytest.approx(1)  # e.e = .5, mutual tie 1
    assert val(s, "potentialErrors()") == []
    s2 = tiny(contact=False)
    p = val(s2, "potentialErrors()")
    assert len(p) == 1 and p[0]["shared tasks"] == 0 and p[0]["knowledge similarity"] == 1
    assert p[0]["expertise"] == (0, 0)


def test_sample_ranges():
    s = _s("makeSample('org')")
    c = val(s, "congruence()")
    assert len(c) == 12 and all(0 <= v <= 1 for v in c.values())
    assert s.run("workload()\nexclusivity()")
    for f in ("cognitive_demand", "actual_workload", "potential_workload", "personnel_cost", "knowledge_needs",
              "knowledge_waste", "resource_needs", "agent_communication", "individual_congruence"):
        xs = val(s, f"[v.{f} for v in g.nodes]")
        assert all(0 <= x <= 1 for x in xs), f
    assert val(s, "len([v for v in g.nodes if v.cognitive_demand > 0])") == 12
    t = val(s, "taskCompletion()")
    assert 0 <= t["overall task completion"] <= 1
    w = val(s, "situationAwareness()")
    assert w["dyad"].shape == (12, 12) and 0 < w["network"] <= 1
    assert val(s, "max(v.awareness for v in g.nodes)") == 1


def test_free_class_names():
    s = tiny(("person", "job", "skill"))
    with pytest.raises(Exception):
        s.ns["congruence"]()
    c = val(s, "congruence(agent='person', task='job', knowledge='skill')")
    assert c["strict knowledge congruence"] == pytest.approx(0.5)
    assert val(s, "a2.knowledge_needs") == 1


def test_key_entities_and_state_comparison():
    s = _s("makeSample('org')")
    k = val(s, "keyEntities(count=3)")
    assert set(k) == {"agent", "task", "knowledge", "resource"}
    assert {"degree", "betweenness", "eigenvector", "cognitive demand", "workload", "knowledge exclusivity"} <= set(k["agent"])
    top = k["agent"]["cognitive demand"]
    assert len(top) == 3 and top[0]["value"] >= top[1]["value"] and top[0]["before"] is None
    assert any(e["high"] for e in top)
    assert s.run("saveState('before')\nremoveNode(Ann)")
    k2 = val(s, "keyEntities(compare='before')")
    assert val(s, "len(g.nodes)") == 30                               # the current graph is back
    e = k2["agent"]["degree"][0]
    assert e["change"] == pytest.approx(e["value"] - e["before"])
    with pytest.raises(Exception):
        s.ns["keyEntities"](compare="nope")
