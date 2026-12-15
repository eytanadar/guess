"""The 'Maximum flow' story: each step plays the algorithm to the phase it describes, and the claims
fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-maxflow-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 10
    small, cancel = a["SMALL"]["caps"], a["CANCEL"]["caps"]
    for title, caps, k, mode, value in (("pipes", small, 0, "flow", 0), ("first", small, 2, "flow", 9),
                                        ("residual", small, 9, "residual", 25), ("done", small, 11, "flow", 28),
                                        ("stuck", cancel, 2, "flow", 5), ("back", cancel, 3, "residual", 5),
                                        ("cancelled", cancel, 4, "flow", 10)):
        enter(a, title)
        assert ev("graphNames()[0]") == "network" and not ev("view.split") and ev("view.mode") == mode
        assert ev("NETS['flow']['caps']") == caps and ev("cur['k']") == k and ev("NETS['flow']['value']") == value
    assert ev("NETS['flow']['cancel']") == [("A", "B")]                  # drawn purple, dashed
    enter(a, "residual")                                                  # scrolling back replays to the step
    assert ev("NETS['flow']['phase']") == "push" and ev("NETS['flow']['path']") == a["P5"]["path"]
    enter(a, "done")
    assert ev("NETS['flow']['phase']") == "done"
    enter(a, "which")
    assert ev("graphNames()[0]") == "network" and ev("sim_chart()") is not None
    enter(a, "split")
    assert ev("view.split") and ev("graphNames()[0]") == "split"
    assert ev("NETS['split']['phase']") == "done" and ev("NETS['split']['value']") == 3
    enter(a, "yours")
    assert not ev("view.split") and ev("cur['k']") == 0 and ev("NETS['flow']['caps']") == small


def test_claims_match_the_numbers(a):
    ev = a.ev
    small = a["SMALL"]["caps"]
    # pipes: the pipes out of S and into T could each carry more than gets through
    assert a["OUT_S"] == a["IN_T"] > a["DONE"]["value"]
    # first: the path's tightest edge sets what it carries
    assert a["P1"]["neck"] == small[a["P1_TIGHT"]] == min(small[e] for e in a["P1"]["path"])
    # residual: "Three more paths follow"; "no path of three edges has room left"; the fifth path is "longer"
    assert len(a["STEPS"]) == 5 and len(a["P5"]["path"]) == 5
    assert ev("len(shortest_path(P5, residual(P5))[0])") > 3
    # done: the cut's pipes are all full, and their capacities add up to the flow
    done = a["DONE"]
    assert all(done["flow"][e] == small[e] for e in a["CUT"])
    assert sum(small[e] for e in a["CUT"]) == done["value"]
    # stuck: "five pipes, each with capacity 5"; "no path ... along pipes with room to spare"; 10 possible
    cancel = a["CANCEL"]["caps"]
    assert len(cancel) == 5 and set(cancel.values()) == {5} and a["C_STUCK"]
    assert a["C1"]["value"] == 5 and a["CANCEL_MAX"] == 10 == a["C3"]["value"]
    # back: the path's middle edge goes backwards, against the flow on A→B
    assert a["C2"]["path"][1] == a["C_BACK"] == ("B", "A") and a["C1"]["flow"][("A", "B")] == 5
    # cancelled: A→B "now carries 0"; "5 along the top and 5 along the bottom"
    f = a["C3"]["flow"]
    assert f[("A", "B")] == 0 and f[("S", "A")] == f[("A", "T")] == f[("S", "B")] == f[("B", "T")] == 5
    # which: "more than twice as many" at the largest size; "the same" at the smallest
    assert a["D1"] > 2 * a["B1"] and a["D0"] == a["B0"]
    # split: three paths sharing no nodes; the cut nodes are v0's neighbours; networkx agrees
    paths = a["SP_PATHS"]
    inner = [x for p in paths for x in p[:-1]]
    assert len(paths) == 3 and len(inner) == len(set(inner)) and all(p[-1] == "9" for p in paths)
    assert a["SP_CUT"] == a["V0_NBRS"] == ["1", "2", "3"] and ev("nx.node_connectivity(BASE, 'v0', 'v9')") == 3
