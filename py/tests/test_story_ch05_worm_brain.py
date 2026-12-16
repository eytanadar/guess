"""The C. elegans story: each step sets the threshold and plays the firing model from the same five neurons,
and the claims in its text hold for the network."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-worm-brain-story")


def sim(a):
    s = a["sim"]
    return a["theta"].value, s.t, len(s.firing), len(s.ever)


def test_steps_set_their_state(a):
    N = a["NN"]
    assert len(story_of(a)._children) == 8
    enter(a, "wiring")
    assert sim(a)[2:] == (0, 0)
    enter(a, "hub")
    assert a.node(a["HUB"]).color == a["CYAN"]
    enter(a, "firing")
    assert sim(a) == (a["MID"], 0, 5, 5) and all(a.node(v).size == 22 for v in a["FIVE"])
    for title, th in (("spreading", a["LOW"]), ("on the edge", a["MID"]), ("dying out", a["HIGH"])):
        enter(a, title)
        counts, ever, _ = a["RUN"][th]
        assert sim(a) == (th, len(counts) - 1, counts[-1], ever), title       # the run played to its end
        assert a["sim"].trace == list(enumerate(counts))
    enter(a, "sweep")
    assert a["sweep"] == a["SWEEP"]
    a.call("sweep_chart()")
    a.s.dispatch(story_of(a)._id, "change", "spreading")              # leave mid-run ...
    a.tick(3)
    enter(a, "hub")                                                   # ... and the run stops
    assert a.ev("getTimer('story')") is None and sim(a)[2:] == (0, 0)
    enter(a, "yours")
    a.press("Fire 5 at random")
    a.press("Step")
    a.press("Sweep the threshold")
    a.tick(3)
    enter(a, "sweep")                                                 # the explainer's sweep is stopped and replaced
    assert a["sweeping"].timer is None and a["sweep"] == a["SWEEP"]
    assert len(a["sweep"]) == 12 and N == 297


def test_claims_match_the_numbers(a):
    # hub: "nearly half the network", far ahead of the next, and sending to none
    assert 0.4 < a["HUB_IN"] / (a["NN"] - 1) < 0.5 and a["HUB_IN"] > 2 * a["NEXT_IN"] and a["HUB_OUT"] == 0
    # spreading and on the edge: activity never stops within the run; on the edge it nearly dies first
    low, mid, high = (a["RUN"][t][0] for t in (a["LOW"], a["MID"], a["HIGH"]))
    assert min(low[1:]) > 0 and min(mid[1:]) > 0 and min(mid[1:]) <= 5
    assert mid.index(min(mid[1:])) < len(mid) - 5                     # the dip comes early, then it recovers
    # dying out: "the start is much the same"
    assert high[-1] == 0 and abs(high[1] - mid[1]) < 0.25 * mid[1]
    # sweep: the falls quoted
    SW = a["SW"]
    assert SW[1] > SW[3] > SW[5] and SW[a["UNDER10"] - 1] >= 10
    assert all(SW[t] < 10 for t in SW if t >= a["UNDER10"])           # "from 9 up it is under 10%"


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
