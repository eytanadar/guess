"""temporalReach, temporalPath, temporalCentrality: journeys in time order."""
from tests.test_twomode import _s, val


def _contacts(s, events, directed=False):
    s.run("addEdgeField('t', DOUBLE, None)")
    for a, b, t in events:
        for n in (a, b):
            if n not in s.graph._nodes:
                s.run(f"addNode({n!r})")
        s.run(f"e = add{'Directed' if directed else ''}Edge({a}, {b}); e.t = {t}")


def test_order_matters():
    s = _s()
    # a-b at 1, b-c at 2: a reaches c; c-d at 0 (before c heard): d is out of reach in time
    _contacts(s, [("a", "b", 1), ("b", "c", 2), ("c", "d", 0)])
    reached = val(s, "[n.name for n in temporalReach(a, t)]")
    assert reached == ["b", "c"]
    assert val(s, "c.reached_by") == "b" and val(s, "c.arrival") == 2.0 and val(s, "d.arrival") is None
    assert val(s, "[(e.node1.name, e.node2.name) for e in temporalPath(a, c, t)]") == [("a", "b"), ("b", "c")]
    assert val(s, "len(temporalPath(a, d, t))") == 0
    # from d, everything is reachable: d-c at 0, c-b at 2, b-a at... 1 is too early
    assert val(s, "[n.name for n in temporalReach(d, t)]") == ["c", "b"]


def test_same_time_contacts_dont_chain_and_end_and_direction():
    s = _s()
    _contacts(s, [("a", "b", 5), ("b", "c", 5), ("c", "d", 9)], directed=True)
    assert val(s, "[n.name for n in temporalReach(a, t)]") == ["b"]          # b-c at the same moment
    s.run("e = addDirectedEdge(b, c); e.t = 6")
    assert val(s, "[n.name for n in temporalReach(a, t)]") == ["b", "c", "d"]
    assert val(s, "[n.name for n in temporalReach(a, t, end=8)]") == ["b", "c"]
    assert val(s, "[n.name for n in temporalReach(c, t, direction='in')]") == ["b"]   # c<-b at 5 or 6, then b<-a at 5: too early


def test_centrality():
    s = _s()
    _contacts(s, [("a", "b", 1), ("b", "c", 2), ("c", "d", 3)])
    s.run("temporalCentrality(t)")
    # b reaches a (at 1), c and d; c reaches b and d (b-a at 1 is too early); d only c
    assert val(s, "[n.temporal_reach for n in g.nodes]") == [3, 3, 2, 1]
    # a->c and a->d pass through b; a->d and b->d through c
    assert val(s, "b.temporal_betweenness") == 2 and val(s, "c.temporal_betweenness") == 2
    assert val(s, "a.temporal_closeness") > val(s, "d.temporal_closeness")
