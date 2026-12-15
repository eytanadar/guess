"""The node-copying story: each step shows the nodes (or the tab, or the γ) it describes, and the claims
fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-node-copying-story")


def shown(a):
    return sum(1 for v in a.s.graph.nodes if v.visible)


def test_steps_set_their_state(a):
    N, c, end = a["N"], a["C0"], a["END"]
    assert len(story_of(a)._children) == 8
    for title, k in (("copy", 10), ("lists", 60), ("why", end)):
        enter(a, title)
        assert a["mode"] == "Copy links" and a["st"].k == k and a["st"].copy == 0.5
        assert a["st"].indeg == a.ev(f"indeg_at({k})") and shown(a) == k + c + 1
    enter(a, "copy")                                                    # scrolling back hides nodes ...
    assert a["st"].k == 10 and shown(a) == 14
    last = a["st"].last                                                 # ... and highlights the step's node
    assert (last["new"], last["src"], last["copied"], last["random"]) == (a["NEW1"], a["SRC1"], a["KEPT1"], a["RAND1"])
    enter(a, "distribution")
    assert a["mode"] == "Distribution" and shown(a) == N and not a["sim"]["indeg"]
    assert a.ev("dist_chart()") is not None
    enter(a, "bigger")
    assert a["sim"]["indeg"] == a["BIG"] and a["sim"]["n"] == 20000
    enter(a, "vary")
    assert a["mode"] == "Vary copying" and a["sweep"]["rows"] == a["SWEEP"] and a.ev("sweep_chart()") is not None
    enter(a, "more")
    assert a["st"].copy == 0.8 and a["st"].final == a["FIN1"] and shown(a) == N
    enter(a, "lists")                                                   # back to γ = 0.5
    assert a["st"].copy == 0.5 and a["st"].final == a["FIN0"] and a["st"].k == 60
    a.set("slider", "c, links per node", 2)                             # the reader changes c ...
    assert a["st"].c == 2
    enter(a, "copy")                                                    # ... and the story puts it back
    assert (a["st"].c, a["st"].copy, a["st"].seed) == (3, 0.5, 1) and a["st"].k == 10
    enter(a, "yours")
    assert a["mode"] == "Copy links" and a["st"].k == 0


def test_simulations_match_the_explainers(a):
    """BIG and SWEEP are what the explainer's own buttons would grow."""
    a.call("simulate_big()")
    a.tick(20)
    assert a["sim"]["indeg"] == a["BIG"]
    a.call("simulate_sweep()")
    a.tick(20)
    assert a["sweep"]["rows"] == a["SWEEP"]


def test_claims_match_the_numbers(a):
    ev = a.ev
    N = a["N"]
    # copy: the newest node kept some links and made some at random
    assert a["KEPT1"] and a["RAND1"] and len(a["KEPT1"]) + len(a["RAND1"]) == a["C0"]
    # lists: the leader "gains most of its links by being copied"
    assert a["COPIED2"] > a["FIRST2"] + a["RANDOM2"]
    # why: a = c(1 − γ)/γ, and the hubs gained about as many times more as the rule says
    assert a["A0"] == pytest.approx(3) and a["ALPHA0"] == pytest.approx(2 + a["A0"] / 3)
    pred, seen = (a["KH"] + a["A0"]) / a["A0"], a["GAINH"] / a["GAIN0"]
    assert seen > 3 and abs(seen - pred) / pred < 0.3
    # distribution: "consistent with" theory but "only a rough estimate"
    al, sg = a["FIT0"][:2]
    assert abs(al - a["ALPHA0"]) < 2 * sg and sg > 0.1
    # bigger: "the points follow the dashed line"; never-linked share right; the fit "short of" theory
    cited = [v for v in a["BIG"] if v > 0]
    p1 = ev("exact_ccdf(1, C0, A0)")
    for k in (3, 10, 30, 100):
        share = sum(1 for v in cited if v >= k) / len(cited)
        assert share == pytest.approx(ev(f"exact_ccdf({k}, C0, A0)") / p1, rel=0.25)
    assert abs(a["BIG_NEVER"] - a["NEVER_THEORY"]) < 0.015
    assert a["BIG_FIT"][0] < a["ALPHA0"] - 3 * a["BIG_FIT"][1]
    # vary: the models agree closely; both short at every γ, by most at the smallest γ
    assert a["SWEEP_GAP"] < 0.15
    short = a["SHORT"]
    assert all(x > 0 and y > 0 for x, y in short)
    assert short[0][0] == max(x for x, _ in short) and short[0][1] == max(y for _, y in short)
    # more: more copying, bigger hubs and more nodes with no links
    assert a["TOP1"][0] > 1.5 * a["TOP0"][0] and a["ZERO1"] > a["ZERO0"]
    assert 0 < a["ZERO0"] < N / 2
