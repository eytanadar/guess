"""The 'Communities as codes' story: each step shows the walk or division it describes, leaving a step
mid-animation is safe, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-infomap-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 10
    a.tick(300)                                        # at load the first step's walk plays without an onEnter
    assert a["st"]["steps"] == a["W_N"] and a["st"]["part"] == a["TRUTH"]
    for title, part, net in (("walker", "TRUTH", "PLANTED"), ("one", "ONE", "PLANTED"), ("books", "TRUTH", "PLANTED"),
                             ("wrong", "RAND", "PLANTED"), ("stuck", "STUCK", "PLANTED"),
                             ("found", "FOUND", "PLANTED"), ("karate", "K_FOUND", "KARATE"),
                             ("mixing", "TRUTH", "PLANTED"), ("one", "ONE", "PLANTED")):      # and back up
        enter(a, title, ticks=300)
        assert a["st"]["part"] == ev(f"renumber({part})"), title
        assert a["st"]["net"] == a[net] and a["netpick"].value == a[net], title
    for title in ("walker", "one", "books"):
        enter(a, title, ticks=300)
        assert a["st"]["steps"] == a["W_N"] and a["mode"].tab == "Random walk"
    enter(a, "books", ticks=300)
    assert a["st"]["bits"] == a["W_BITS"] and a["st"]["bits1"] == a["W_BITS1"]
    enter(a, "long", ticks=300)
    assert a["st"]["steps"] == a["LONG_N"] and a["st"]["hist"] == a["LONG_HIST"] and ev("walk_chart()") is not None
    enter(a, "karate", ticks=300)
    assert a["mode"].tab == "Compare partitions" and ev("compare_chart()") is not None
    enter(a, "mixing", ticks=300)
    assert a["st"]["sim"]["res"] == a["SIM"] and ev("sim_chart()") is not None
    enter(a, "walker", ticks=300)
    assert a["st"]["sim"] is None and a["mode"].tab == "Random walk"
    enter(a, "yours", ticks=300)
    assert a["st"]["part"] == a["TRUTH"] and a["partpick"].value == a["REAL"] and a["st"]["steps"] == 0


def test_leaving_a_step_mid_animation(a):
    """Scrolling on while a walk or glide is still playing, even onto another network, is safe."""
    enter(a, "long", ticks=2)
    assert 0 < a["st"]["steps"] < a["LONG_N"]
    enter(a, "karate", ticks=2)                       # switches network while the walk would still run
    enter(a, "mixing", ticks=2)
    enter(a, "wrong", ticks=300)
    assert a["st"]["part"] == a["RAND"] and a["st"]["steps"] == 0


def test_claims_match_the_numbers(a):
    ev = a.ev
    enter(a, "walker", ticks=300)                      # the planted network
    n, m, cross = a["P_N"], a["P_M"], a["CROSS"]
    # walker: three groups of 12; "only" a fifth of edges lead out; it stays "several steps"
    assert n == 36 and sorted(a["TRUTH"].values()).count(0) == 12 and a["LEAVE"] < 0.25
    assert a["W_MOVES"] >= 1 and a["W_N"] / a["W_MOVES"] >= 5
    # one: the busiest node gets "one of the shortest" words; the quietest nodes get the longest
    codes = a["ONE_CODES"]
    assert len(codes[a["BUSY"]]) == min(len(c) for c in codes.values())
    assert max(len(codes[v]) for v in a["st"]["names"] if a["st"]["deg"][v] == a["QUIET"]) == a["LONGEST"]
    assert abs(a["L_ONE"] - ev("-sum(plogp(k / (2 * P_M)) for k in st['deg'].values())")) < 1e-9   # the entropy
    # books: each book is 12 nodes plus an exit word; group changes "are rare"; fewer bits than one book
    assert a["BOOK_WORDS"] == [13, 13, 13] and a["W_MOVES"] / a["W_N"] < 0.25 and a["W_BITS"] < a["W_BITS1"]
    # "group changes are expensive": the cheapest change costs more than the dearest step inside a group
    words = [len(c) for b in a["BOOKS"].values() for v, c in b.items() if v != "exit"]
    assert min(a["EXIT_LENS"]) + min(a["INDEX_LENS"]) + min(words) > max(words)
    # long: the walk's average is close to L; "a little spent on naming groups saves much more"
    assert abs(a["LONG_BITS"] - a["L_REAL"]) < 0.05 and abs(a["LONG_BITS1"] - a["L_ONE"]) < 0.1
    assert abs(a["IDX_TERM"] + a["MOD_TERM"] - a["L_REAL"]) < 1e-9
    assert a["L_ONE"] - a["MOD_TERM"] > 2 * a["IDX_TERM"]
    assert abs(a["Q"] - cross / m) < 1e-9
    # wrong: "most steps now cross"; random and six-way divisions are "worse even than no communities"
    rand = a["RAND"]
    assert ev("sum(1 for x, y in st['edges'] if RAND[x] != RAND[y])") > m / 2
    assert a["L_RAND"] > a["L_ONE"] and a["L_SIX"] > a["L_ONE"] and a["SIX_WORD"] == "also worse than no communities"
    assert a["L_ALONE"] > a["L_RAND"] and len(set(rand.values())) == 3
    # stuck: a local minimum, above the planted groups
    assert a["L_STUCK"] > a["L_REAL"] and len(a["STUCK_SIZES"]) > 1
    assert abs(ev("best_partition(st['edges'], st['deg'], STUCK)[1]") - a["L_STUCK"]) < 1e-12
    assert a["STUCK_TEXT"].startswith("No single move or merger lowers L from here, yet")
    # found: exactly the planted groups, "the lowest L of any division of this network in the story";
    # Louvain's division is already the best, so the measures "agree"
    assert a["FOUND_IS_TRUTH"] and a["FOUND"] != a["STUCK"] and "lowest L" in a["FOUND_TEXT"]
    assert a["FOUND"] == a["LOUV"] and a["AGREE_TEXT"].startswith("No move or merger improves")
    assert a["L_FOUND"] <= min(a[k] for k in ("L_ONE", "L_RAND", "L_SIX", "L_ALONE", "L_STUCK", "L_REAL")) + 1e-12
    # karate: the two measures "part company"; Louvain "almost as short" and has the highest Q; node 0 is
    # the instructor, and the smallest module's members are mostly his friends
    one, real, louv, mp = a["K_ROWS"]
    assert mp[1] != louv[1] and mp[2] <= louv[2] < mp[2] + 0.01 and real[2] > louv[2]
    assert louv[3] == max(r[3] for r in a["K_ROWS"])
    enter(a, "karate", ticks=300)
    assert ev("g.getNodeByName(K_HI).club") == "Mr. Hi"
    assert a["K_SMALL_HI"] > len(a["K_SMALL"]) / 2
    # mixing: planted groups found while clear; from NONE_AT on a single module, which costs less
    assert a["SIM_CLEAR"] and a["NONE_AT"] is not None and a["NONE_AT"] > a["SIM_CLEAR"][-1]
    assert ev("avg(NONE_AT, 1)") > ev("avg(NONE_AT, 0)")
