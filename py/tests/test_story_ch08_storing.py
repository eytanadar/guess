"""The 'Storing a network' story: each step puts the ten nodes back as they started, then lights up, scans,
adds or removes one thing, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch08-storing-story")


def pairs(a):
    return sorted(tuple(sorted((a.ev("num")(e.node1), a.ev("num")(e.node2)))) for e in a.ev("list(g.edges)"))


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "matrix")
    assert pairs(a) == a["sg_EDGES"] and a.ev("matrix_chart()") is not None
    enter(a, "list")
    assert a["st"].a is None and a.ev("adj") == a["sg_ADJ"]
    enter(a, "neighbours")
    assert a.ev(f"nd({a['sg_low']}).color") == "250,200,60"
    enter(a, "is there an edge")
    assert (a["st"].a, a["st"].b) == (a["sg_hub"], a["sg_far"])
    assert a["st"].found is True and a["st"].pos == a["sg_hub_k"]
    enter(a, "adding")
    assert pairs(a) == sorted(a["sg_EDGES"] + [a["sg_add"]]) and a["oplog"][0][0].startswith("add")
    enter(a, "removing")                                   # the edge added a step ago is gone again
    assert pairs(a) == [e for e in a["sg_EDGES"] if e != a["sg_rm"]]
    assert a["oplog"][0][2].startswith(f"{a['sg_rm_reads']} reads")
    enter(a, "memory")
    assert pairs(a) == a["sg_EDGES"] and a.ev("adj") == a["sg_ADJ"] and a.ev("memory_chart()") is not None
    enter(a, "hybrids")
    enter(a, "bigger")
    assert a["sim"].rows == a["sg_rows"] and a.ev("sim_chart()") is not None
    enter(a, "adding")                                     # scrolling back: the lists as they started, plus one
    assert a.ev(f"adj[{a['sg_add'][0]}][-1]") == a["sg_add"][1]
    enter(a, "yours")
    assert pairs(a) == a["sg_EDGES"]
    a.click("n03")
    a.click("n04")
    a.tick(20)
    assert a["st"].found is True


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave the scan and the simulation part-way; nothing carries on."""
    enter(a, "is there an edge", ticks=2)
    assert 0 < a["st"].pos < a["sg_hub_k"]
    enter(a, "bigger", ticks=2)
    assert a["st"].a is None and 0 < len(a["sim"].rows) < len(a["sg_rows"])
    enter(a, "removing", ticks=0)
    assert not a.s.gui.timers and pairs(a) == [e for e in a["sg_EDGES"] if e != a["sg_rm"]]
    enter(a, "matrix", ticks=50)
    assert not a.s.gui.timers and pairs(a) == a["sg_EDGES"]


def test_claims_match_the_numbers(a):
    adj = a["sg_ADJ"]
    assert a["sg_n"] == 10 and a["sg_entries"] == 2 * a["sg_m"]
    assert a["sg_hub_k"] == max(len(l) for l in adj.values()) and adj[a["sg_hub"]][-1] == a["sg_far"]
    assert len(adj[a["sg_far"]]) < a["sg_hub_k"] and a["sg_back"] < a["sg_hub_k"]      # "the shorter list"
    assert a["sg_add"] not in a["sg_EDGES"]
    assert a["sg_mem"][:2] == ("125 GB", "20 MB")
    even, hubs = a["sg_even"], a["sg_hubs"]
    assert max(even) - min(even) < 0.5                                                # "whatever the size"
    assert all(h > e for h, e in zip(hubs, even)) and a["sg_rise"] == "rises"           # "higher", "rises"
    for md in a.markdown().split("\n"):                                                # rule 8 and rule 14
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("sg_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
