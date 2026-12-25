"""Time-varying values on one node or edge (networkDynamic's TEAs): addTimed,
getTimed, showTime and makeSnapshots(rule=). The values match networkDynamic 0.12's
get.vertex.attribute.active on the same spells."""
import json

from guess import persist
from guess.session import Session
from tests.test_gython import Recorder
from tests.test_small_batch import _s, ev

SPELLS = ('addRange(v1, (0, 10))\naddTimed(v1, "status", "a", (0, 3))\naddTimed(v1, "status", "b", (3, 6))\n'
          'addTimed(v1, "status", "c", (5, 8))\naddTimed(v1, "status", "z", 9)')


def test_values_at_times_and_over_windows():
    s = _s()
    assert s.run(SPELLS), s.rec.of("error")
    # a later value replaces an earlier one over its time: b is cut to [3, 5)
    assert ev(s, 'getTimed(v1, "status")') == [(0, 3, "a"), (3, 5, "b"), (5, 8, "c"), (9, 9, "z")]
    # R: at=3, 5.5, 8 (spells are half-open), 9 (an instant)
    assert [ev(s, f'getTimed(v1, "status", {t})') for t in (3, 5.5, 8, 9)] == ["b", "c", None, "z"]
    assert s.run("showTime(5.5)") and ev(s, "v1.status") == "c" and ev(s, "v2.status") is None
    # R: onset=2, terminus=6 with rule any (earliest, with a warning), all, earliest, latest
    for rule, want in (("any", "a"), ("all", None), ("earliest", "a"), ("latest", "c")):
        assert s.run(f'makeSnapshots(step=4, window=4, rule="{rule}", start=2, end=3)'), s.rec.of("error")
        assert ev(s, "v1.status") == want, rule
    assert s.run('makeSnapshots(step=2, window=2, rule="all", start=3, end=4)') and ev(s, "v1.status") == "b"


def test_saved_with_the_graph():
    s = _s()
    assert s.run(SPELLS + '\naddTimed(g.edges[0], "w", 2.5, "1-4")'), s.rec.of("error")
    t = Session(Recorder())
    persist.load(t, json.loads(json.dumps(persist.serialize(s))))
    v1, e = t.graph._nodes["v1"], t.graph._edges_list()[0]
    assert t.graph.timed[v1]["status"] == [(0, 3, "a"), (3, 5, "b"), (5, 8, "c"), (9, 9, "z")]
    assert t.graph.timed[e]["w"] == [(1, 4, 2.5)]
