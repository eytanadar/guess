"""multiEdges(): how several edges between two nodes are drawn."""
import json

from tests.test_linked_output import _s


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def overlay(s):
    return s.rec.of("overlay")[-1]["multi"]


def _pair(s):
    ok(s, "remove(list(g.nodes))\nEdge.kind = ''\nEdge.when = ''\na = addNode('a')\nb = addNode('b')\n"
          "for k, w in [('work', '2021-03-05'), ('home', '2021-03-01'), ('work', '2021-03-03')]:\n"
          "    addEdge(a, b, kind=k, when=w)\n"
          "lone = addEdge(a, addNode('c'), kind='home', when='2021-01-01')")


def test_default_sends_nothing_and_styles_are_checked():
    s = _s()
    ok(s, "multiEdges()")
    assert overlay(s) is None
    ok(s, "multiEdges('merge', expand='click')")
    assert overlay(s) == {"style": "merge", "maxSpread": 0.4, "expand": "click"}
    for bad in ("multiEdges('spaghetti')", "multiEdges('fan', expand='click')", "multiEdges('merge', expand='tap')",
                "multiEdges('lanes', at=freq)", "multiEdges('fan', maxSpread=0)", "multiEdges('fan', maxSpread=2)",
                "multiEdges('lanes', order=nothing)", "multiEdges('lanes', order=dept)"):
        assert not s.run(bad), bad


def test_order_ranks_and_tick_positions_cover_only_twins():
    s = _s()
    _pair(s)
    ok(s, "multiEdges('lanes', order=kind)")
    m = overlay(s)
    edges = s.graph._edges_list()
    twins = {e._id: e.kind for e in edges if e.node2.name == "b"}
    assert {i: m["order"][i] for i in twins} == {i: (0 if k == "home" else 1) for i, k in twins.items()}
    assert s.ns["lone"]._id not in m["order"]
    ok(s, "multiEdges('ticks', at=when)")
    m = overlay(s)
    at = {s.graph._edges[i].when: t for i, t in m["at"].items()}
    assert at == {"2021-03-01": 0.0, "2021-03-03": 0.5, "2021-03-05": 1.0}


def test_ranks_follow_changes_to_the_edges():
    s = _s()
    _pair(s)
    ok(s, "multiEdges('lanes', order=kind)")
    n = len(s.rec.of("overlay"))
    ok(s, "g.edges[0].kind = 'zzz'")
    assert len(s.rec.of("overlay")) > n                    # resent: the ranks depend on kind
    assert max(overlay(s)["order"].values()) == 2
    ok(s, "multiEdges('merge')")
    n = len(s.rec.of("overlay"))
    ok(s, "g.edges[0].kind = 'other'")
    assert len(s.rec.of("overlay")) == n                   # plain styles don't need the values


def test_undo_and_sessions_keep_the_setting(tmp_path):
    s = _s()
    ok(s, "multiEdges('badge')")
    ok(s, "multiEdges('stripes')")
    ok(s, "undo()")
    assert overlay(s)["style"] == "badge"
    path = tmp_path / "m.guess"
    ok(s, f"saveSession({str(path)!r})")
    assert json.loads(path.read_text())["view"]["multi"]["style"] == "badge"
    ok(s, f"multiEdges()\nmakeFromSession({str(path)!r})")
    assert overlay(s)["style"] == "badge"
