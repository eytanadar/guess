"""The 'Reciprocity and structural balance' story: each step sets the network and state it describes, and
the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-reciprocity-balance-story")


def signs(a):
    return dict(a["SIGN"])


def test_steps_set_their_state(a):
    n_st, people = a["N_ST"], a["PEOPLE"]
    assert len(story_of(a)._children) == 10
    enter(a, "names")
    assert len(a.ev("g.nodes")) == n_st and sorted(a["noms"].edges) == a["REAL"] and a["noms"].picked is None
    assert {e.color for e in a.ev("list(g.edges)")} == {"150,150,150"}              # no green yet
    enter(a, "returned")
    assert "40,150,80" in {e.color for e in a.ev("list(g.edges)")}
    enter(a, "one")
    assert a["noms"].picked == a["STAR"] and a.node(a["STAR"]).size == 38
    enter(a, "chance")
    assert sorted(a["noms"].edges) == sorted(a["SHUF"]) and len(a.ev("g.edges")) == a["M"]
    assert a["noms"].sims == a["SIMS"] and a.ev("noms_chart()") is not None
    enter(a, "signs")
    assert len(a.ev("g.nodes")) == len(people) and signs(a) == a["START"]
    assert a["view"].mode == "Structural balance"
    enter(a, "triangles")
    for v in a["ONE_BAD"]:
        assert a.node(v).strokecolor == "250,200,0"
    enter(a, "settle")
    assert signs(a) == a["FINAL"] and a["bal"].steps == a["STEPS"] and not a.ev("unbalanced()")
    assert len(a["bal"].hist) == a["STEPS"] + 1 and a.ev("balance_chart()") is not None
    assert {n.camp for n in a.ev("list(g.nodes)")} == {0, 1}
    enter(a, "flip")
    assert len(a.ev("unbalanced()")) == a["AFTER_FLIP"] and a["bal"].flipped == a["CROSS"]
    enter(a, "runs")
    assert signs(a) == a["FINAL"] and a["bal"].sims == a["RUNS"] and a.ev("sim_chart()") is not None
    enter(a, "returned")                                    # back to the nominations, real ones
    assert len(a.ev("g.nodes")) == n_st and sorted(a["noms"].edges) == a["REAL"] and not a["noms"].sims
    enter(a, "yours")
    assert signs(a) == a["START"] and not a["bal"].sims and a["bal"].steps == 0


def test_leaving_a_replay_part_way(a):
    """Rule 10: leave the settling replay after a tick, jump to the nominations, and nothing of it is left."""
    a.s.dispatch(story_of(a)._id, "change", "signs")
    a.tick(5)
    a.s.dispatch(story_of(a)._id, "change", "settle")
    a.tick(2)                                               # part-way through the replay
    assert 0 < a["cur"]["i"] < a["STEPS"]
    enter(a, "chance")                                      # switches graph; the replay must not carry on
    assert len(a.ev("g.nodes")) == a["N_ST"] and not a.s.gui.timers
    enter(a, "settle")                                      # and the replay starts again, to the end
    assert signs(a) == a["FINAL"] and a["cur"]["i"] == a["STEPS"]


def test_claims_match_the_numbers(a):
    out, real, rs = a["OUT"], a["REAL"], set(a["REAL"])
    # names: three classes of eight; each names "between LOW and HIGH"; "most of them" in the same class
    assert a["N_ST"] == 24 and min(out.values()) == a["LOW"] and max(out.values()) == a["HIGH"]
    assert a["IN_CLASS"] > a["M"] / 2
    # returned: MUTUAL/2 pairs; "about two-thirds"
    assert a["MUTUAL"] % 2 == 0 and 0.62 < a["R_REAL"] < 0.71
    # one: STAR is named "more often than anyone else", or "as often as anyone" when tied (the explainer's
    # nominations depend on a set's order, so they vary with the hash seed); their returns are counted right
    star = a["STAR"]
    assert all(a["IN"][s] <= a["IN"][star] for s in a["STUDENTS"])
    assert a["ALONE_TOP"] == all(a["IN"][s] < a["IN"][star] for s in a["STUDENTS"] if s != star)
    assert a["STAR_BACK"] == sum(1 for v in a["STAR_NAMED"] if (v, star) in rs)
    # chance: the real value is "more than four times the average and well above every shuffle"
    sims = a["SIMS"]
    assert a["R_REAL"] > 4 * sum(sims) / len(sims) and a["R_REAL"] > max(sims) + 0.2
    assert all(len(es) == len(real) for es in a["SHUFFLES"])                       # each student names as many
    # signs: "more than half" of the triangles unbalanced
    assert len(a.ev("unbalanced_of(START)")) > len(a["TRIS"]) / 2
    # triangles: the ringed one has exactly one hostile edge, between HOSTILE, and FRIEND is friends with both
    start, key = a["START"], a["key"]
    h0, h1 = a["HOSTILE"]
    f = a["FRIEND"]
    assert start[key(h0, h1)] < 0 and start[key(f, h0)] > 0 and start[key(f, h1)] > 0
    assert sum(a["KINDS"]) == len(a["TRIS"]) and a["KINDS"][1] + a["KINDS"][3] == len(a.ev("unbalanced_of(START)"))
    # settle: falls to 0, "never going up", FLAT steps level; two camps, friendly inside, hostile between
    bad = [t[3] for t in a["TRAJ"]]
    assert bad[-1] == 0 and all(x >= y for x, y in zip(bad, bad[1:]))
    camps, final = a["CAMPS"], a["FINAL"]
    assert len(camps) == 2
    for k, s in final.items():
        u, v = tuple(k)
        same = any(u in c and v in c for c in camps)
        assert (s > 0) == same
    # flip: one change unbalances "every triangle containing that edge", n − 2 of them
    assert a["AFTER_FLIP"] == len(a["PEOPLE"]) - 2
    # runs: the text's ending is chosen in code; the runs are the explainer's dynamics to balance
    assert all(0 < big <= len(a["PEOPLE"]) for big in a["BIG"]) and a["MAX_STEPS"] < 500
    # no source line starts with a whole number and a full stop (rule 8)
    for md in a.markdown():
        for line in md.splitlines():
            assert not line.split(" ")[0].rstrip(".").isdigit() or not line.split(" ")[0].endswith("."), line
