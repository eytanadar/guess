"""The circuit-switching story: each step sets up its own call, or plays its own seeded run of calls, and
the claims fixed in its text hold for the numbers of that run."""
import re

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch02-telephone-story")


def trunk_load(a):
    return {k: v for k, v in a["load"].items() if a["E"][k].trunk and v}


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    enter(a, "tiers")
    assert not a["calls"] and a["clock"].steps == 0
    enter(a, "local")
    assert len(a["calls"]) == 1 and not trunk_load(a)
    enter(a, "long")
    assert len(a["calls"]) == 1 and len(trunk_load(a)) == a["LONG_TRUNKS"] == 3
    for key in ("easy", "thin", "local-calls", "easy"):
        enter(a, key, ticks=400)
        k = "local" if key == "local-calls" else key
        assert a["clock"].steps == a["STEPS"] and (a["capacity"].value, a["local"].value) == a["SCEN"][k]
        assert dict(a["stats"], calls=len(a["calls"]), tried=a["stats"]["connected"] + a["stats"]["blocked"]) == a["RES"][k], key
    enter(a, "simulate")
    assert not a["calls"] and a["clock"].steps == 0 and len(a["SIM"].rows["30% local"]) == 6
    enter(a, "yours")
    assert not a["calls"] and a["capacity"].value == 3


def test_leaving_mid_glide_is_safe(a):
    enter(a, "tiers")
    enter(a, "thin", ticks=2)
    assert 0 < a["clock"].steps < a["STEPS"]
    enter(a, "long", ticks=50)
    assert a["clock"].steps == 0 and len(a["calls"]) == 1
    enter(a, "easy", ticks=3)
    enter(a, "thin", ticks=400)
    assert a["clock"].steps == a["STEPS"] and a["stats"]["blocked"] == a["RES"]["thin"]["blocked"]


def test_claims_match_the_numbers(a):
    E_, T_, L_ = a["RES"]["easy"], a["RES"]["thin"], a["RES"]["local"]
    # local: no trunk; long: through the tiers
    assert a.ev("trunks_on(LOCAL_PATH)") == 0 and len(a["LOCAL_PATH"]) == 3
    assert [a["G"].nodes[v]["kind"] for v in a["LONG_PATH"]] == [
        "subscriber", "local exchange", "long-distance office", "long-distance office", "local exchange", "subscriber"]
    # easy: placed = connected + blocked + busy
    assert E_["placed"] == E_["connected"] + E_["blocked"] + E_["busy"]
    # thin: blocked calls all long-distance, and a sizeable share
    assert T_["blocked"] > 0 and T_["long_blocked"] == T_["blocked"] and T_["blocked"] / T_["tried"] > 0.25
    # local-calls: thin trunks, few or no calls blocked
    assert L_["blocked"] < T_["blocked"] / 4
    # simulate: blocking falls with capacity; none from NONE_FROM on; more local, less blocking
    B = a["BLOCK"]
    for k in B:
        vals = [B[k][c] for c in range(1, 7)]
        assert vals == sorted(vals, reverse=True), k
        assert all(B[k][c] == 0 for c in range(a["NONE_FROM"], 7))
    assert B["30% local"][1] > B["60% local"][1] > B["90% local"][1]


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
