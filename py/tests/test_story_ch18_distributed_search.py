"""The 'Searching distributed databases' story: each step runs the search it describes, for its own pair of
peers, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch18-distributed-search-story")


def finished(a, strat, knows, pair):
    """The search on screen is the one the step's text quotes, run to its end."""
    st, run = a["st"], a["RUNS"][(pair, strat, knows)]
    assert st["strat"] == strat and st["index"] == knows and st["pair"] == pair
    assert st["found"] and st["steps"] == run["steps"] and st["msgs"] == run["msgs"]
    assert len(st["visited"]) == run["reached"]


def test_steps_set_their_state(a):
    F, W, H = a["STRATS"]
    p0, typ = a["PAIR0"], a["TYPICAL"]
    assert len(story_of(a)._children) == 9
    enter(a, "peers")
    assert a["st"]["steps"] == 0 and (a["st"]["src"], a["st"]["target"]) == (a["SRC0"], a["DST0"])
    for title, strat, knows, pair in (("flood", F, False, p0), ("walk", W, False, p0), ("hubs", H, False, p0),
                                      ("know", H, True, p0), ("compare", F, True, p0), ("typical", H, True, typ)):
        enter(a, title, ticks=400)
        finished(a, strat, knows, pair)
        assert a["mode"].tab == "Search" and a.ev("search_chart()") is not None
    assert set(a["st"]["done"]) == {a.ev(f"label_of({H!r}, True)")}
    assert (a["st"]["src"], a["st"]["target"]) == (a["TYP_SRC"], a["TYP_DST"])
    enter(a, "compare", ticks=400)                    # its chart holds all three searches with the lists
    assert set(a["st"]["done"]) == {a.ev(f"label_of({s!r}, True)") for s in (F, W, H)}
    enter(a, "grow", ticks=600)
    assert a["mode"].tab == "How costs grow" and len(a["st"]["simrows"]) == len(a["SIZES"])
    assert a.ev("sim_chart()") is not None
    a.call("new_pair()")
    enter(a, "yours")
    assert a["st"]["pair"] == p0 and (a["st"]["src"], a["st"]["target"]) == (a["SRC0"], a["DST0"])
    assert a["st"]["steps"] == 0 and a["strat_dd"].value == H and a["st"]["index"]


def test_leaving_a_step_mid_search():
    """Scrolling on while a long walk is still playing stops it: the next step shows only its own search."""
    a = App("ch18-distributed-search-story")
    F, W, H = a["STRATS"]
    enter(a, "walk", ticks=3)
    assert not a["st"]["found"]
    enter(a, "know", ticks=400)
    finished(a, H, True, a["PAIR0"])
    enter(a, "walk", ticks=2)
    enter(a, "typical", ticks=400)
    finished(a, H, True, a["TYPICAL"])
    enter(a, "hubs", ticks=2)
    enter(a, "grow", ticks=600)
    assert a["st"]["steps"] == 0 and a["mode"].tab == "How costs grow"


def test_claims_match_the_numbers(a):
    F, W, H = a["STRATS"]
    r, n, m = a["r"], len(a["NODES"]), len(a["EDGES"])
    f0, w0, h0, f1, w1, h1 = r(F, False), r(W, False), r(H, False), r(F, True), r(W, True), r(H, True)
    # peers: "most peers are modest", "a few are hubs"
    assert a["LOW"] > n / 2 and a["DEGS"][0] > 8 * m * 2 / n
    # flood: "as fast as any search can be" (fewest rounds of all), messages "close to one for each of the links"
    assert f0["steps"] <= min(w0["steps"], h0["steps"]) and 0.8 < f0["msgs"] / m < 1.2
    # walk: "many of them more than once"; "more than flooding's"
    assert w0["steps"] > 2 * w0["reached"] and w0["msgs"] > f0["msgs"]
    # hubs: an improvement on the random walk; the green peer has few links
    assert h0["msgs"] < w0["msgs"] and len(a["ADJ0"][a["DST0"]]) <= 3
    # know: the second hop is to the biggest hub; "no big hub is next to it"
    assert a["HPATH"][2] == a["TOP_PEER"] and h1["msgs"] < h0["msgs"] / 5
    assert max(a["DST_NBRS"]) < a["DEGS"][4]
    assert a.ev("seen_by(1)") > n / 5 and a.ev("seen_by(5)") > n / 2
    # compare: flooding "can stop one round earlier"
    assert f1["steps"] == f0["steps"] - 1 and f1["msgs"] < f0["msgs"]
    # typical: "that pair was an awkward one"; "means are much larger than the medians"
    med = a["MED"]
    assert h1["msgs"] > 2 * med[(H, True)][0]
    for s in (F, W, H):
        assert med[(s, True)][1] > 2 * med[(s, True)][0] and med[(s, True)][0] < med[(s, False)][0]
    assert r(H, True, a["TYPICAL"])["msgs"] == round(med[(H, True)][0])
