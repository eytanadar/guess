"""Dates on the timeline (showTime, the timeline panel) and groupEdges."""
import pytest

from tests.test_linked_output import _s


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def test_to_time_reads_dates_and_not_numbers():
    from guess.timeline import is_dates, to_time
    assert to_time("1970-01-02") == 86400
    assert to_time("1970/1/2") == to_time("1970-01-02 00:00") == to_time("1970-01-02T00:00:00Z") == 86400
    assert to_time("1970-01-02T02:00+02:00") == 86400
    assert to_time("1970-02") == 31 * 86400
    assert to_time("1995") is None and to_time(1995) is None and to_time("2021-13-01") is None
    assert is_dates(["2021-03-04", None, "2021-03-05 10:00"]) and not is_dates(["2021-03-04", "5"])


def _dated(s):
    ok(s, "remove(list(g.nodes))\nEdge.when = ''\n"
          "for a, b, when_ in [('a','b','2021-03-01'), ('b','c','2021-03-04'), ('c','d','2021-03-10'), ('d','a','2021-04-01')]:\n"
          "    addEdge(addNode(a), addNode(b), when=when_)")


def test_show_time_with_a_date_field_and_windows():
    s = _s()
    _dated(s)
    shown = lambda: sorted(e.when for e in s.graph._edges_list() if e.visible)   # noqa: E731
    ok(s, "showTime('2021-03-05', when)")
    assert shown() == ["2021-03-01", "2021-03-04"]
    ok(s, "showTime('2021-03-10', when, window=7)")
    assert shown() == ["2021-03-04", "2021-03-10"]
    ok(s, "showTime('2021-03-10 12:00', when, window='13h')")
    assert shown() == ["2021-03-10"]
    assert not s.run("showTime('2021-03-10', when, window='3 days')")
    assert not s.run("showTime(5, weight) if False else showTime('2021-03-10')")
    assert not s.run("showTime('nope', when)")


def test_timeline_info_and_field_info_know_dates():
    from guess import styles, timeline
    s = _s()
    _dated(s)
    info = timeline.info(s.graph, "when")
    assert info["date"] and info["labels"][0] == "2021-03-01" and info["labels"][-1] == "2021-04-01"
    assert len(info["steps"]) == 32 and info["counts"][-1] == 4 and info["counts"][3] == 2   # daily, cumulative
    assert any(f["name"] == "when" and f.get("date") for f in styles.field_info(s.graph, "e"))


def test_group_edges_sums_counts_and_keeps_kinds_apart():
    s = _s()
    ok(s, "remove(list(g.nodes))\nEdge.kind = ''\nEdge.amount = 0.0\nEdge.day = ''\n"
          "a = addNode('a')\nb = addNode('b')\n"
          "for k, m, d in [('wire', 10, '2021-03-02'), ('wire', 5, '2021-03-01'), ('cash', 7, '2021-03-05')]:\n"
          "    addEdge(a, b, kind=k, amount=m, day=d)\n"
          "addEdge(b, a, kind='wire', amount=1, day='2021-01-01')\n"
          "n = groupEdges(by=kind, amount='sum', day='min')")
    es = s.graph._edges_list()
    assert s.ns["n"] == 2 and len(es) == 2
    (cash,) = [e for e in es if e.kind == "cash"]
    (wire,) = [e for e in es if e.kind == "wire"]
    assert wire.amount == 16 and wire.day == "2021-01-01" and wire.count == 3 and cash.count == 1
    ok(s, "groupEdges(kind='unique', amount='mean')")
    (e,) = s.graph._edges_list()
    assert e.count == 4 and e.kind == "wire, cash" and e.amount == pytest.approx(11.5)
    ok(s, "undo()")
    assert len(s.graph._edges_list()) == 2
    assert not s.run("groupEdges(kind='sum')")
    assert not s.run("groupEdges(by=nothing_here)")
    assert not s.run("groupEdges(amount='median')")
