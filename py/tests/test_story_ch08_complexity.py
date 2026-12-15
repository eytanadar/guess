"""The running-time story: each step grows the drawing to the size it talks about, the timing step runs the
explainer's simulation, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-complexity-story")


def shown(a):
    return sum(1 for v in a.s.graph.nodes if v.visible)


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    for title, n in (("start", 25), ("bigo", 50), ("sparse", 100), ("bfs", 200), ("pairs", 100)):
        enter(a, title)
        assert shown(a) == n and a["cur"]["n"] == n, title
    enter(a, "triples")
    assert shown(a) == 100 and a.node("n0").size == 22
    thick = [e for e in a.s.graph.edges if e.width == 4]       # the triangles, cyan
    assert {x for e in thick for x in (e.node1.name, e.node2.name)} == {f"n{v}" for t in a["TRIS"] for v in t}
    enter(a, "time")
    sim = a["sim"]
    assert sim.k == len(a["SIZES"]) and all(len(r) >= 2 for r in sim.rows.values()) and a.ev("time_chart()") is not None
    enter(a, "faster")
    assert shown(a) == 200 and not any(e.width == 4 for e in a.s.graph.edges)
    enter(a, "yours")
    assert shown(a) == 25 and "run the simulation first" not in a.ev("extrapolate_text()")


def test_leaving_mid_glide_is_safe(a):
    """The simulation still running when the reader scrolls on must stop, not regrow the drawing."""
    enter(a, "time", ticks=2)
    k = a["sim"].k
    assert 0 < k < len(a["SIZES"])
    enter(a, "bigo", ticks=50)
    assert a["sim"].k == k and shown(a) == 50
    enter(a, "pairs", ticks=1)                    # the story's own glide, left half way
    enter(a, "start", ticks=50)
    assert shown(a) == 25 and a["cur"]["n"] == 25


def test_claims_match_the_numbers(a):
    m, big = a["M_AT"], a["BIG"]
    # sparse: "m ≈ 2n at every size"
    assert all(1.8 < m[n] / n <= 2 for n in m)
    # bfs: most of the drawn nodes within three steps
    assert a["NEAR"] > a["SHOWN"] / 2 and a["DEEP"] > 3
    # pairs: "only" m of them joined
    assert a["LINKED"] == m[100] and a["PAIRS"] == 4950 and a["LINKED"] < a["PAIRS"] / 10
    # triples: "just" a few triangles, each counted once
    assert len(a["TRIS"]) == a.ev("every_triple(100)") and 0 < len(a["TRIS"]) < 50 and a["TRIPLES"] == 161700
    # faster: the times quoted, and a 1,000x speed-up "only lets n grow tenfold" for n³
    h = lambda ms: a.ev(f"human({ms!r})")
    assert h(1.0) == "1 ms" and h(1000 * a["NLOGN"]) == "19.9 ms"
    assert h(1e6) == "16.7 minutes" and h(1e12) == "31.7 years" and h(1e9) == "11.6 days"
    assert round(1000 ** (1 / 3)) == 10 and big == 1600
