"""The 'Protein interactions and noisy experiments' story: each step shows the state it describes, and the
claims in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch05-ppi-errors-story")


def shown(a):
    return {frozenset((e.node1.name, e.node2.name)) for e in a.ev("list(g.edges)")}


def visible(a):
    return sum(1 for n in a.ev("list(g.nodes)") if n.visible)


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    for key in ("truth", "misses", "false positives", "worse", "misses"):    # last: scrolling back up
        enter(a, key)
        assert (a["miss"].value, a["fake"].value) == a["RATES"][key]
        at = a["AT"][key]
        assert len(shown(a)) == at["reported"] and len(shown(a) & a["TRUE"]) == at["found"]
        assert a.ev("compareClusters(louvain_class, module)") == pytest.approx(at["nmi"])
        assert visible(a) == len(a["NAMES"])
    enter(a, "pull-down")
    assert a["pulled"].module == a["LOOSE"] and a["model_pick"].value.startswith("Spoke")
    assert visible(a) == a["SIZE"][a["LOOSE"]] and len(shown(a)) == a["PULL"][(a["LOOSE"], a["SPOKE"])]["edges"]
    enter(a, "matrix")
    assert a["model_pick"].value.startswith("Matrix") and len(shown(a)) == a["PULL"][(a["LOOSE"], a["MATRIX"])]["edges"]
    enter(a, "tight complex")
    assert a["pulled"].module == a["TIGHT"] and shown(a) <= a["TRUE"]
    enter(a, "worse")                                    # back from a pull-down to the whole network
    assert visible(a) == len(a["NAMES"]) and len(shown(a)) == a["AT"]["worse"]["reported"]
    enter(a, "yours")
    assert a["pulled"].module is None and a.ev("screen_text()")
    a.set("dropdown", "Complex", "proteasome")
    assert a["pulled"].module == "proteasome"
    a.s.dispatch(a["miss"]._id, "change", 0.1)
    assert visible(a) == len(a["NAMES"]) and a["pulled"].module is None


def test_claims_match_the_numbers(a):
    AT, RATES = a["AT"], a["RATES"]
    # truth: Louvain finds the seven groups exactly
    assert len(a["MODULES"]) == 7 and AT["truth"]["nmi"] > 0.995 and AT["truth"]["groups"] == 7
    assert "exactly" in a["_truth"]
    # misses: 30% missed; communities "barely notice"; hubs fall
    assert AT["misses"]["found"] == AT["misses"]["reported"] == pytest.approx(0.7 * len(a["TRUE"]), rel=0.05)
    assert AT["misses"]["nmi"] > 0.9 and "barely" in a["_miss_comm"]
    assert ("fare worse" in a["_miss_hubs"]) == (AT["misses"]["hubs"] < 10)
    # false positives: half the reported are false; communities "hold up less well"
    f = AT["false positives"]
    assert f["wrong"] == f["found"] == f["reported"] // 2
    assert f["nmi"] < AT["misses"]["nmi"] - 0.02 and "less well" in a["_fp_comm"]
    # worse: "just", "only", "little survives"
    # (Louvain on the noisiest network varies with set order, so the wording is chosen from the number)
    assert AT["worse"]["nmi"] < 0.6 and AT["worse"]["hubs"] < 10
    assert ("Little" in a["_worse"]) == (AT["worse"]["nmi"] < 0.5)
    assert AT["worse"]["wrong"] > AT["worse"]["found"]
    # pull-downs: spoke all real but leaves most out; matrix misses none but invents some; the tight complex is exact
    ls, lm, tm = a["LS"], a["LM"], a["TM"]
    assert ls["hit"] == ls["edges"] and ls["real"] - ls["hit"] > ls["real"] / 2
    assert lm["hit"] == lm["real"] and lm["edges"] > lm["hit"]
    assert tm["hit"] == tm["edges"] == a["SIZE"][a["TIGHT"]] * (a["SIZE"][a["TIGHT"]] - 1) // 2
    assert a["SIZE"][a["TIGHT"]] > 20                    # "tightly packed": the biggest exact one is big


def test_leaving_a_step_mid_glide():
    a = App("ch05-ppi-errors-story")
    enter(a, "worse", ticks=2)
    assert a["miss"].value < 0.5
    enter(a, "pull-down", ticks=50)
    assert a["pulled"].module == a["LOOSE"] and visible(a) == a["SIZE"][a["LOOSE"]]
