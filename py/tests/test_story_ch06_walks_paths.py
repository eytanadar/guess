"""The walks story: each step picks its own source and target and steps the walk length to its own r, and
the claims fixed in its text hold for the numbers of that step."""
import re

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch06-walks-paths-story")


def r(a):
    return int(a["power"].value)


def test_steps_set_their_state(a):
    pick, SRC, DST = a["pick"], a["SRC"], a["DST"]
    assert len(story_of(a)._children) == 7
    enter(a, "walk")
    assert (pick.i, pick.j, r(a)) == (SRC, None, 1)
    enter(a, "spread")
    assert (pick.i, pick.j, r(a)) == (SRC, None, a["ALL"])
    enter(a, "square")                                          # scrolling back steps r down
    assert r(a) == 2 and a.node(SRC).label == f"{SRC[1:]}·{a['DEG']}"
    enter(a, "distance")
    assert (pick.i, pick.j, r(a)) == (SRC, DST, a["DIAM"])
    on = {frozenset(p) for path in nx.all_shortest_paths(a["G0"], SRC, DST) for p in zip(path, path[1:])}
    assert sum(1 for e in a.s.graph.edges if e.width == 4) == len(on)       # the shortest paths, in red
    enter(a, "longer")
    assert (pick.i, pick.j, r(a)) == (SRC, DST, a["LONG"])
    enter(a, "loops")
    assert pick.i is None and r(a) == 3
    assert sum(1 for e in a.s.graph.edges if e.width == 4) == len(a["TRI_EDGES"])
    enter(a, "yours")
    assert pick.i is None and r(a) == 1 and not any(e.width == 4 for e in a.s.graph.edges)


def test_leaving_mid_glide_is_safe(a):
    """A glide still stepping r when the reader moves on must stop, not run on into the next step."""
    enter(a, "yours")
    enter(a, "longer", ticks=2)
    assert r(a) < a["LONG"]
    enter(a, "yours", ticks=50)                                  # starts no glide of its own
    assert r(a) == 1 and a["pick"].i is None
    enter(a, "longer", ticks=2)
    enter(a, "loops", ticks=400)
    assert r(a) == 3 and a["pick"].i is None


def test_claims_match_the_numbers(a):
    G0, Ar, IDX, SRC, DST = a["G0"], a["Ar"], a["IDX"], a["SRC"], a["DST"]
    d = a["DIAM"]
    # walk: "each is reached by one walk"
    assert a["REACH"][1] == a["DEG"] and a["BUSY"][1] == 1
    # square: the source itself is reached deg times
    assert int(Ar(2)[IDX[SRC], IDX[SRC]]) == a["DEG"]
    # spread: walks of length ALL reach every node; "the counts grow fast"
    assert a["REACH"][a["ALL"]] == len(G0) and a["ALL"] <= 6
    assert all(a["BUSY"][k + 1] > 2 * a["BUSY"][k] for k in range(1, 4))
    # distance: the first non-zero count is at the distance, and the walks there are the shortest paths
    assert nx.shortest_path_length(G0, SRC, DST) == d
    assert a["COUNTS"][: d - 1] == [0] * (d - 1) and a["COUNTS"][d - 1] == a["NPATHS"] > 1
    # longer: the step fits on the slider; the walks two steps beyond the distance are not all paths
    assert a["LONG"] <= 6 and a["COUNTS"][a["LONG"]] > a["PATHS"][a["LONG"] + 1]
    # loops: Tr A = 0, Tr A² = 2m, Tr A³ = 6 × triangles
    t = a["TRACE"]
    assert t[0] == 0 and t[1] == 2 * a["M"] and t[2] == 6 * a["TRIS"] and a["TRIS"] > 0
    assert len(a["TRI_EDGES"]) >= 3


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
