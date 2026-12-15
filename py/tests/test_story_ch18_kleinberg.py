"""The 'Navigable small worlds' story: each step draws the contacts for its α and passes the message as far
as it says, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch18-kleinberg-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    msg, net = a["msg"], a["net"]
    for title, al, route in (("grid", 2.0, None), ("greedy", 2.0, "R2"), ("random", 0.0, "R0"),
                             ("near", 3.0, "R3"), ("greedy", 2.0, "R2"), ("scales", 2.0, None)):
        enter(a, title)
        assert net["alpha"] == al and net["seed"] == 1 and a["aslider"].value == al
        assert a.ev("contacts_at(net['alpha'])") == net["contact"]          # the grid drawn is the one the text quotes
        assert msg["src"] == a["SRC"] and msg["dst"] == a["DST"]
        assert msg["path"] == (a[route] if route else [a["SRC"]])
    enter(a, "best", ticks=400)
    assert a["sweep"]["i"] == len(a["ALPHAS"]) and a.ev("sweep_chart()") is not None
    enter(a, "grows", ticks=400)
    assert a["scale"]["i"] == len(a["SCALE_L"]) and a.ev("scale_chart()") is not None
    a.call("new_contacts()")
    enter(a, "yours")
    assert net["seed"] == 1 and msg["path"] == [a["SRC"]]                  # back to the story's contacts


def test_claims_match_the_numbers(a):
    ev = a.ev
    d0 = a["D0"]
    # greedy: much faster than the grid alone, with several shortcuts and one big jump
    assert len(a["R2"]) - 1 < 0.7 * d0 and a["S2"] >= 2
    assert a["D2"][a["JUMP"] - 1] - a["D2"][a["JUMP"]] >= 4
    # random: "most contacts land far away", "only ... next door", "faster than at α = 2"
    assert a["F0"] > a["N"] / 2 and a["N0"] < 10 and len(a["R0"]) < len(a["R2"])
    # near: "mostly near", the route "nearly all of them along the grid"
    assert a["N3"] > a["N"] / 2 and a["F3"] < 0.1 * a["N"]
    assert a["S3"] <= 3 and len(a["R3"]) > len(a["R2"])
    # scales: at α = 2 "every band gets about the same share"; α = 0 far, α = 3 near
    s2 = [ev(f"share(2.0, {lo}, {hi})") for lo, hi in a["BANDS"]]
    assert max(s2) - min(s2) < 0.1
    assert ev("share(0.0, 100, 999)") > 0.95 and ev("share(3.0, 1, 9)") > 0.9


def test_simulations_match_their_text():
    a = App("ch18-kleinberg-story")
    a.call("while sweep_step(): pass")
    a.call("while scale_step(): pass")
    rows = a["sweep"]["rows"]
    big = dict(rows[a["BIG"]])
    best = min(big, key=big.get)
    # best: on the largest grid the fastest α is "a little below 2"; the dip "deepens" and moves "towards 2"
    assert 1.5 <= best < 2 and big[2.0] < 1.2 * big[best] < big[0.0] / 3
    bests = [min(pts, key=lambda p: p[1])[0] for pts in rows.values()]
    assert bests == sorted(bests)
    # grows: α = 0 "a little faster" on small grids; α = 2 "overtakes it at around a hundred thousand"
    r = {al: dict(p) for al, p in a["scale"]["rows"].items()}
    assert r[0.0][100] < r[2.0][100] and r[0.0][10000] < r[2.0][10000]
    assert r[2.0][90000] < r[0.0][90000] and r[2.0][10 ** 8] < r[0.0][10 ** 8] / 3
    assert all(r[3.0][n] > r[2.0][n] for n in r[2.0])
    assert a.ev("best_text()") and a.ev("grows_text()")
