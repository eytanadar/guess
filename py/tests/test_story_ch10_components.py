"""The 'Components and the bow tie' story: each step sets the explainer's mode, graph and look for what it
says, and the claims fixed in its text hold for the numbers."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch10-components-story")


def gname(a):
    return a.ev("graphNames()[0]")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "blogs")
    assert gname(a) == "pieces" and a["mode"] == "Many networks" and a["cmp_"]["shown"] == a["cc_BLOGS"]
    assert len(a.s.graph.nodes) == 600
    enter(a, "citations")
    assert a["cmp_"]["shown"] == a["cc_CITES"] and a.ev("sizes_chart()") is not None
    enter(a, "compare")
    assert a["cmp_"]["shown"] == "US airports" and a["cmp_"]["rows"] == a["cc_rows"]
    assert "C. elegans" in a.ev("compare_table()")
    enter(a, "bowtie")
    assert gname(a) == "blogs" and a["mode"] == "Bow tie" and a["colour_by"] == "Part of the bow tie"
    enter(a, "path")
    assert a["tie"]["path"] == a["cc_path"] and a["tie"]["i"] == len(a["cc_path"])
    ringed = {n.name for n in a.s.graph.nodes if n.strokewidth == 4}
    assert ringed == set(a["cc_path"])
    enter(a, "leaning")
    assert a["colour_by"] == "Political leaning" and a["tie"]["path"] == []
    assert not any(n.strokewidth == 4 for n in a.s.graph.nodes)
    enter(a, "reach core")
    r = a["reach"]
    assert a["mode"] == "Reach" and r["src"] == a["cc_hub"]
    assert len(r["outset"]) == a["cc_hub_out"] and len(r["inset"]) == a["cc_hub_in"]
    assert len(r["outset"] & r["inset"]) == a["cc_core"] and a.ev("reach_chart()") is not None
    enter(a, "reach out")
    r = a["reach"]
    assert r["src"] == a["cc_dead"] and len(r["outset"]) == a["cc_dead_out"] + 1
    enter(a, "blogs")                                         # scrolling back: the pieces again
    assert gname(a) == "pieces" and a["mode"] == "Many networks" and not a.s.gui.timers
    enter(a, "yours")
    assert gname(a) == "blogs" and a["mode"] == "Reach" and a["reach"]["src"] is None
    a.click(a["cc_hub"])
    a.tick(100)
    assert len(a["reach"]["outset"]) == a["cc_hub_out"]


def test_leaving_mid_glide_is_safe(a):
    """Rule 10: leave the table, a path or a reach part-way for another graph; nothing carries on."""
    enter(a, "compare", ticks=2)
    assert len(a["cmp_"]["rows"]) < len(a["cc_rows"])
    enter(a, "reach core", ticks=2)
    assert a["reach"]["src"] == a["cc_hub"] and a["cmp_"]["timer"] is None
    enter(a, "citations", ticks=40)
    assert gname(a) == "pieces" and not a.s.gui.timers and a["mode"] == "Many networks"
    enter(a, "compare")                                        # the table fills in again, to the end
    assert a["cmp_"]["rows"] == a["cc_rows"]
    enter(a, "path", ticks=1)
    enter(a, "bowtie", ticks=20)
    assert not a.s.gui.timers and not any(n.strokewidth == 4 for n in a.s.graph.nodes)


def test_claims_match_the_numbers(a):
    rows, B, part = a["cc_rows"], a["B"], a["PART"]
    # blogs: the rest are all single blogs, none linked
    b = rows[a["cc_BLOGS"]]
    assert b["count"] - 1 == b["isolated"] and a["cc_b_rest"].startswith("Every")
    # citations: the largest is "far bigger than the rest"
    c = rows[a["cc_CITES"]]
    assert c["sizes"][0] > 5 * c["sizes"][1] and c["isolated"] > c["count"] / 2
    # compare: every largest component at least the quoted share; airports' other pieces
    assert a["cc_min_share"] >= 0.6 and len(a["cc_one_piece"]) == 8 and len(a["cc_sampled"]) == 3
    assert rows["US airports"]["sizes"] == [541, 4, 4]
    # bowtie: the unlinked blogs are the ones outside; the core is a bigger share than the Web's
    sizes = a["SIZES"]
    assert sizes["other"] == b["isolated"] and sizes["core"] / len(B) > a["cc_web_core"] / 100
    assert sizes["core"] == max(len(s) for s in nx.strongly_connected_components(B))
    # path: in to out through the core, and no way back
    p = a["cc_path"]
    assert part[p[0]] == "in" and part[p[-1]] == "out" and all(part[v] == "core" for v in p[1:-1]) and not a["cc_back"]
    # leaning: most links join the same side
    assert a["cc_same"] > 0.9
    # reach: a core blog reaches exactly core and out, is reached by core and in
    assert a["cc_hub_out"] == sizes["core"] + sizes["out"] and a["cc_hub_in"] == sizes["core"] + sizes["in"]
    # dead end: reaches few, most of the out-component links nowhere
    assert a["cc_dead_out"] <= 3 < a["cc_dead_in"] and a["cc_sinks"] > sizes["out"] / 2
    anc = nx.ancestors(B, a["cc_dead"])
    assert all(v in anc for v in B if part[v] in ("core", "in"))
    # rule 8 and rule 14
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("cc_")}
    assert not names & set(B)
