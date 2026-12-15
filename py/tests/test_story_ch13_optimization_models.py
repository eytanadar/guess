"""The 'Networks designed for a purpose' story: each step replays the run it describes, and the claims
fixed in its text hold for the numbers of that run."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-optimization-models-story")


def edges(a):
    return len(a.s.graph.edges)


def test_steps_set_their_state(a):
    net, N = a["net"], a["N"]
    assert len(story_of(a)._children) == 10
    enter(a, "purpose")
    assert net.kind == "hops" and net.tried == 0 and net.lam == pytest.approx(10 ** -1.5) and edges(a) == a["M0"]
    enter(a, "first")
    assert net.tried == a["FIRST"] and net.last == a["F12"][2]
    enter(a, "star")
    assert net.tried == a["S_TRIED"] and edges(a) == N - 1 and int(net.A.sum(axis=1).max()) == N - 1
    enter(a, "stuck")
    assert net.lam == pytest.approx(10 ** -0.5) and edges(a) == a["T_M"] and int(net.A.sum(axis=1).max()) == a["T_HUB"]
    enter(a, "cheap")
    assert edges(a) == N * (N - 1) // 2
    enter(a, "between")
    assert net.lam == pytest.approx(0.01) and edges(a) == a["M_M"]
    enter(a, "sweep")
    assert edges(a) == a["M_M"] and len(a["sweep_h"]["rows"]) == len(a["LAMS"])   # the sweep ran
    enter(a, "roads")
    assert net.kind == "map" and a["dslider"].value == 0 and len(a.s.graph.nodes) == a["N_TOWNS"]
    assert edges(a) == a["R_M"] and not a["sweep_h"]["rows"]
    enter(a, "airlines")
    assert a["dslider"].value == 1 and edges(a) == a["A_M"] and a.ev("legs(AIR)") == a["A_LEGS"]
    enter(a, "purpose")                                                 # back to the 25 nodes, at the start
    assert net.kind == "hops" and len(a.s.graph.nodes) == N and net.tried == 0 and edges(a) == a["M0"]
    enter(a, "yours")
    assert net.tried == 0 and a["lslider"].value == -1.5 and a["mode"] == "Edges or hops"
    a.press("Finish now")                                               # the reader's own run ...
    assert edges(a) == N - 1
    enter(a, "first")                                                   # ... leaves the record alone
    assert net.tried == a["FIRST"] and net.last == a["F12"][2]


def test_leaving_a_step_mid_replay(a):
    """Scrolling on while a replay is running: the next step (on another network) must win."""
    enter(a, "purpose")
    story = story_of(a)
    a.s.dispatch(story._id, "change", "star")
    a.tick(2)                                                           # the star's replay is under way
    a.s.dispatch(story._id, "change", "roads")
    assert not a.errors(), a.errors()
    a.tick(200)
    assert a["net"].kind == "map" and edges(a) == a["R_M"] and a["net"].tried == a["R_TRIED"]


def test_claims_match_the_numbers(a):
    ev, N = a.ev, a["N"]
    star_E = a["star_E"]
    # purpose: more edges than a tree needs
    assert a["M0"] > N - 1
    # first: "none added one", the rest removals and rejections
    K = a["K"]
    assert K["add"] == 0 and K["remove"] > 0 and K["remove"] + K["rejected"] == a["FIRST"]
    # star: stopped by 600 failures in a row; "no single change helps"; it is the star, and the best here
    assert a["S_TRIED"] < 3000 and a["S_HUB"] == a["S_M"] == N - 1 and ev("helpful(STAR)") == 0
    assert a["S_E"] == pytest.approx(star_E(a["LAM0"])) and a["LAM0"] > a["LAM_C"]
    # stuck: "ten times dearer"; a tree with a hub of "only" a few; worse than the star; a local minimum
    assert a["LAM_T"] == pytest.approx(10 * a["LAM0"])
    assert a["T_M"] == N - 1 and a["T_HUB"] <= 8 and a["T_E"] > star_E(a["LAM_T"]) and ev("helpful(STUCK)") == 0
    # cheap: below the cut-off; complete; "every addition helps" (λ below the saving of one direct link)
    lam = a["LAM_CH"]
    assert lam < a["LAM_C"] and a["C_M"] == N * (N - 1) // 2 and a["C_L"] == 1 and a["C_E"] < star_E(lam)
    assert lam < (1 - lam) * 2 / (N * (N - 1))
    # between: neither star nor complete; used all its tries; "almost to a stop", "only" a few changes left
    assert a["M_TRIED"] == 3000 and a["M_HUB"] < N - 1 and a["M_M"] < N * (N - 1) // 2
    assert a["M_E"] > star_E(a["LAM_M"]) and a["M_REJ"] > 400 and 0 < a["M_HELP"] <= 10 and a["M_BIG"] >= 3
    # sweep: "almost every pair" below the cut-off; the star from 0.01 to 0.03; trees and half-size hubs above
    a.call("simulate_hops()")
    a.tick(20)
    rows = a["sweep_h"]["rows"]
    for lam, m, _l, hub in rows:
        if lam < a["LAM_C"]:
            assert m >= N * (N - 1) // 2 - 3
        elif lam < 0.04:
            assert hub == N - 1 and m == N - 1
        else:
            assert m <= N + 1 and hub <= (N - 1) // 2
    assert any(lam == pytest.approx(0.01) for lam, *_ in rows)
    # roads: longer than the shortest network; most routes to near neighbours; a smaller hub than the airline's
    assert a["MST_LEN"] < a["R_LEN"] and a["R_NEAR"] > a["R_M"] / 2 and a["R_HUB"] < a["A_HUB"]
    # airlines: one hub on every route; fewer legs; longer routes, "only" a few to near neighbours
    assert a["A_HUB"] == a["A_M"] == a["N_TOWNS"] - 1
    assert a["A_LEGS"] < 2 < a["R_LEGS"] and a["A_LEN"] > a["R_LEN"] and a["A_NEAR"] < a["R_NEAR"] / 3
