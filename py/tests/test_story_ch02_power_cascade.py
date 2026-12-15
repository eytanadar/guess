"""The 'Cascading failures' story: each step shows the cascade it describes, stopped at the round it
describes, and the claims fixed in its text hold for those cascades."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch02-power-cascade-story")


def shows(a, key, k):
    """The map shows round k of cascade `key` (None: the intact grid)."""
    st, H = a["state"], a["H"]
    if key is None:
        return st.alive == set(a["G0"]) and not st.new and a["alpha"].value == a["ALPHA"]
    alive, new, _load = H[key][k]
    return st.alive == alive and st.new == new and st.round == k and a["alpha"].value == key[1]


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    B, S, R, C = a["B"], a["S"], a["R"], (a["CHANCE"], a["ALPHA"])
    last = lambda key: len(a["H"][key]) - 1
    enter(a, "grid")
    assert shows(a, None, 0) and a["NODE"][a["BUSIEST"]].label == "busiest" and a["NODE"][a["BUSIEST"]].labelvisible
    seen = {a.ev("story_status()")}
    for title, key, k in (("chance", C, last(C)), ("first", B, 1), ("cascade", B, last(B)), ("small", S, last(S)),
                          ("spare", R, last(R)), ("first", B, 1), ("chance", C, last(C))):   # and back up again
        enter(a, title)
        assert shows(a, key, k), title
        assert a["NODE"][key[0]].labelvisible and sum(1 for n in a["g"].nodes if n.labelvisible) == 1
        seen.add(a.ev("story_status()"))
    assert len(seen) >= 6                                   # the status line changes from step to step
    enter(a, "sizes", ticks=40)                             # the explainer's 12 random failures run to the end
    assert shows(a, None, 0) and len(a["outages"]) == 12 and a["batch"].timer is None
    a.call("outage_chart()")
    enter(a, "yours")
    assert shows(a, None, 0) and a.ev("status()").startswith("*Click")


def test_leaving_mid_glide(a):
    B, R = a["B"], a["R"]
    enter(a, "grid")
    enter(a, "cascade", ticks=1)                             # the busiest station's cascade starts playing...
    enter(a, "spare", ticks=1)                               # ...and the reader moves on before it ends
    a.tick(100)
    assert shows(a, R, len(a["H"][R]) - 1) and a.ev("getTimer('story')") is None
    enter(a, "sizes", ticks=1)                               # random failures start, then the reader scrolls up
    enter(a, "first")
    a.tick(100)
    assert shows(a, B, 1) and a["batch"].timer is None
    a.click(a["CHANCE"])                                     # a cascade the reader starts is stopped too
    enter(a, "cascade")
    assert shows(a, B, len(a["H"][B]) - 1) and a["state"].running is None


def test_claims_match_the_numbers(a):
    ev, N = a.ev, a["N"]
    # grid: loads "very uneven"; idle stations mostly at the end of a line
    assert a["L0"][a["BUSIEST"]] > 10 * a["MEAN"] and a["IDLE_ENDS"] > len(a["IDLE"]) / 2
    # chance: "nothing more happens", "no load to pass on"
    assert a["C_LOST"] == 1 and a["L0"][a["CHANCE"]] == 0
    # first: the failures run "right across the grid": the farthest is as far as most stations are
    d = ev("nx.single_source_shortest_path_length(G0, BUSIEST)")
    assert a["FAR"] >= sorted(d.values())[len(d) // 2]
    # cascade: "the grid is now in pieces": the largest part is under half of what is left
    assert len(a["ROUNDS"]) >= 2 and a["PART"] < (N - a["LOST"]) / 2
    # small: "about half as many as the busiest"
    assert 0.4 < a["S_LOST"] / a["LOST"] < 0.6 and len(a["S_ROUNDS"]) >= 3
    # spare: "starts more slowly", "does not stop there", "hardly helps", and α = 0.75 loses more than α = 0.25
    assert a["R_ROUNDS"][0] < a["FIRST"] and len(a["R_ROUNDS"]) >= 2 and 0.75 < a["R_LOST"] / a["LOST"] < 1
    assert ev("N - len(cascade_of(BUSIEST, 0.75)[-1][0])") > a["LOST"]
    # chance and sizes: "most failures cost only the station itself", and the second station chosen
    # by lot has the largest cascade of the twelve
    a["alpha"].value = a["ALPHA"]
    out = [round(N * ev(f"cascade_size({v!r})")) for v in a["PICKS"]]       # stations lost
    assert sum(1 for s in out if s == 1) > len(out) / 2 and max(out) == a["S_LOST"] == out[10]


def test_no_line_reads_as_a_numbered_list(a):
    import re
    for text in a.markdown():                                 # rule 8: "85. Worse..." would become a list
        for line in text.split("\n"):
            assert not re.match(r"\s*\d+\. ", line), line
