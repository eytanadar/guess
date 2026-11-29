"""sendMessage: routes along edges, settings, undo, saving and the play controls."""
from tests.test_linked_output import _s
from tests.test_persist import roundtrip


def _route(m):
    return [n._name for n in m._nodes], len(m._edges)


def test_routes_follow_edges_or_a_shortest_path():
    s = _s()
    g = s.ns["g"]
    a = s.ns["v1"]
    nb = a.getNeighbors()[0]
    assert s.run(f"m = sendMessage(v1, {nb._name})")                       # neighbours: one hop
    assert _route(s.ns["m"]) == (["v1", nb._name], 1)
    assert s.run("p = sendMessage(v1, v9)")                                # not neighbours: a shortest path
    nodes, hops = _route(s.ns["p"])
    assert nodes[0] == "v1" and nodes[-1] == "v9" and hops == len(nodes) - 1 >= 2
    assert all(e.opposite(x) is y for e, x, y in zip(s.ns["p"]._edges, s.ns["p"]._nodes, s.ns["p"]._nodes[1:]))
    assert s.run("q = sendMessage(shortestPath(v1, v9))")                  # a path as given
    assert _route(s.ns["q"]) == _route(s.ns["p"])
    assert s.run(f"r = sendMessage(g.edges[0])") and s.ns["r"]._edges == [list(g.edges)[0]]
    assert s.run("k = sendMessage(p.edges)")                               # edges joined end to end
    assert _route(s.ns["k"]) == _route(s.ns["p"])
    assert not s.run("sendMessage(v1)")
    assert "somewhere to go" in s.rec.of("error")[-1]["summary"]


def test_settings_undo_saving_and_controls():
    s = _s()
    assert s.run("m = sendMessage(v1, v9, at=2, duration=0.5, color=red, size=6)")
    m = s.ns["m"]
    r = m.record()
    assert (r["t"], r["d"], r["c"], r["s"]) == (2.0, 0.5, 0xFF0000, 6.0)
    assert m.end == 2 + 0.5 * len(m._edges)
    assert s.run("m.duration = 2") and m.record()["d"] == 2
    assert not s.run("m.duration = 0")
    assert s.run("undo()") and m.duration == 0.5
    t = roundtrip(s)
    (m2,) = t.view.messages.values()
    assert [n._name for n in m2._nodes] == [n._name for n in m._nodes] and m2.color == "red"
    s.rec.clear()
    assert s.run("playMessages(speed=2, loop=true)\npauseMessages()\nmessageTime(1.5)")
    assert [x["do"] for x in s.rec.of("messages")] == ["play", "pause", "seek"]
    assert s.rec.of("messages")[0]["speed"] == 2 and s.rec.of("messages")[2]["t"] == 1.5
    assert s.run("clearMessages()") and not s.view.record()["messages"]


def test_a_deleted_edge_drops_its_messages_until_undone():
    s = _s()
    assert s.run("m = sendMessage(v1, v9)")
    assert s.run("remove(m.edges[0])")
    assert not s.view.record()["messages"]
    assert s.run("undo()") and s.view.record()["messages"]


def test_remove_takes_one_several_or_a_list():
    s = _s()
    assert s.run("a = sendMessage(v1, v9)\nb = sendMessage(v2, v9, at=3)\nc = sendMessage(v3, v9)")
    assert s.run("removeMessage(a)") and len(s.view.messages) == 2
    assert s.run("removeMessage([m for m in getMessages() if m.start > 2])") and list(s.view.messages.values()) == [s.ns["c"]]
    assert s.run("sendMessage(v1, v9)\nremoveMessage(getMessages())") and not s.view.messages
    assert not s.run("removeMessage(v1)")
    assert "takes messages" in s.rec.of("error")[-1]["summary"]


def test_a_cycle_goes_all_the_way_round():
    s = _s()
    assert s.run("c = findCycles()[0]\nm = sendMessage(c)")
    m, c = s.ns["m"], s.ns["c"]
    loop = [x for x in c if isinstance(x, type(m._nodes[0]))]
    assert m._nodes[0] is m._nodes[-1] and len(m._edges) == len(loop)
