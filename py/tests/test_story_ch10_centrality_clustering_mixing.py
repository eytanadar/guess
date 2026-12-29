"""The 'Centralities, clustering and mixing compared' story: each step paints one measure on one network, or
lights up one character, and the claims fixed in its text hold for the numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch10-centrality-clustering-mixing-story")


def ringed(a, colour):
    return sorted(n.name for n in a.ev("list(g.nodes)") if str(n.strokecolor) == a[colour])


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    for title, measure, top in (("degree", "degree", "cm_deg"), ("eigenvector", "eigenvector", "cm_eig"),
                                ("betweenness", "betweenness", "cm_bet")):
        enter(a, title)
        assert a["shown"].name == a["cm_LESMIS"] and a["mode"] == "Centralities" and a["measure"] == measure
        assert ringed(a, "cm_CYAN") == sorted(a[top]["top"])
        assert a.ev("centrality_chart()") is not None
    enter(a, "triangles")
    assert a["mode"] == "Clustering" and a["picked"].node is None and ringed(a, "cm_CYAN") == []
    enter(a, "a hub")
    assert a["picked"].node == a["cm_top"] and ringed(a, "cm_YELLOW") == [a["cm_top"]]
    enter(a, "by degree")
    assert a["picked"].node is None and a.ev("clustering_chart()") is not None
    enter(a, "eleven networks")
    assert a["mode"] == "Compare" and a.ev("real_vs_random_chart()") is not None
    enter(a, "hubs and small nodes")
    assert a["shown"].name == a["cm_KARATE"] and a["mode"] == "Mixing" and a["mix"].sim is None
    enter(a, "hubs with hubs")
    assert a["shown"].name == a["cm_YEAST"] and a.ev("mixing_scatter()") is not None
    enter(a, "a hub")                                     # scrolling back: Les Misérables again, Valjean picked
    assert a["shown"].name == a["cm_LESMIS"] and ringed(a, "cm_YELLOW") == [a["cm_top"]]
    enter(a, "yours")
    assert a["mode"] == "Clustering" and a["picked"].node is None
    a.click(a["cm_broker"])
    assert ringed(a, "cm_YELLOW") == [a["cm_broker"]] and "local clustering" in a.markdown()
    a.set("dropdown", "Network", "Dolphins")
    assert a["shown"].name == "Dolphins"


def test_no_timers_left(a):
    """Rule 10: the background table is filled at load, and no step leaves a timer running."""
    assert len(a["stats_by_net"]) == len(a["NETS"]) and a["todo"] == []
    for title in ("hubs with hubs", "degree", "eleven networks"):
        enter(a, title, ticks=0)
        assert not a.s.gui.timers


def test_claims_match_the_numbers(a):
    deg, eig, bet = a["cm_deg"], a["cm_eig"], a["cm_bet"]
    assert deg["top"][0] == bet["top"][0] == a["cm_top"]
    assert eig["top"][0] == "Gavroche" and a["cm_top"] in eig["top"]                 # "now comes first, ahead of"
    assert deg["share"] < eig["share"] < bet["share"]                                 # "stronger", "most skewed"
    assert a["cm_quiet"] in eig["top"] and a["cm_quiet"] not in deg["top"] and a["cm_quiet_nbrs"]
    assert bet["zeros"] > a["cm_n"] / 2
    assert a["cm_broker_only"] and a.ev(f"g.getNodeByName({a['cm_broker']!r}).degree") < 15  # "only ... edges"
    assert a["cm_times_words"] == "about twice"
    assert a["cm_hub_c"] < 0.2 and a["cm_low"] > a["cm_high"]                           # "low", "falls"
    ratio = a["cm_ratio"]
    assert ratio["US airports"] < 1                                                  # "says more than the real value"
    kar, yst = a["cm_kar"], a["cm_yst"]
    assert kar["hh"] < kar["exp"] and kar["r"] < -0.05 and not a.ev("cm_inside(cm_kar)")
    assert kar["r"] < min(kar["sim"][1])                                              # "below even that"
    assert yst["hh"] > 2 * yst["exp"] and yst["r"] > 0.5 and a["cm_yst_mean"] < 0      # "strongly", "other way"
    assert a["cm_r_soc"] < 0.05 and a["cm_r_rest"] < 0.05                               # "don't show the split"
    for md in a.markdown().split("\n"):                                                # rule 8 and rule 14
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    names = {nm for nm in a.s.ns if nm.startswith("cm_")}
    assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
