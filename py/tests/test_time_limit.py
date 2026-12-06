"""setTimeLimit() and timeLimit(): long runs stop cleanly, layouts keep positions."""
import time

from guess import Session


def _s():
    msgs = []
    s = Session(msgs.append)
    s.msgs = msgs
    return s


def test_time_limit_block_stops_a_layout_and_carries_on():
    s = _s()
    assert s.run("makeSimpleRandom(400, 1200)\nrandomLayout()")
    before = [(n.x, n.y) for n in s.graph._nodes_list()]
    t0 = time.monotonic()
    assert s.run("with timeLimit(0.3):\n    springLayout(100000)\nkept_going = 1")
    assert time.monotonic() - t0 < 5
    assert s.ns["kept_going"] == 1                                   # the script carried on
    assert [(n.x, n.y) for n in s.graph._nodes_list()] != before  # the layout kept what it reached
    assert any("stopped after 0.3 s" in m.get("text", "") for m in s.msgs if m.get("type") == "text")


def test_set_time_limit_stops_console_runs_and_reports_it():
    s = _s()
    assert s.run("setTimeLimit(0.3)")
    assert any(m.get("type") == "timeLimit" and m["seconds"] == 0.3 for m in s.msgs)
    assert s.run("makeSimpleRandom(400, 1200)")
    t0 = time.monotonic()
    assert not s.run("springLayout(100000)")
    assert time.monotonic() - t0 < 5
    err = [m for m in s.msgs if m.get("type") == "error"][-1]
    assert "time limit of 0.3 s" in err["text"]
    assert s.run("setTimeLimit(0)\nx_ok = 1")                    # removing it works, and runs are unlimited again
    from guess.model import DEADLINE
    assert DEADLINE[0] is None
