"""The 'PageRank, hubs and authorities' story: each step sets the surfer, α and view it describes, and
the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-pagerank-hits-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    enter(a, "web")
    assert a["view"].tab == "Random surfer" and a["surf"].steps == 0 and a["damp"].value == 85
    enter(a, "surfer")
    W = a["W"]
    assert a["surf"].steps == a["WALK"] and a["surf"].at == W["at"] and a["surf"].visits == W["visits"]
    enter(a, "long")
    assert a["surf"].steps == a["LONG"] and a["surf"].visits == a["L"]["visits"]
    assert a.ev("surf_chart()") is not None
    enter(a, "rank")
    assert a["view"].tab == "PageRank" and a["damp"].value == 85 and a["prs"].sweep is None
    assert a.node("wiki").prval == pytest.approx(a["PR85"]["wiki"])
    enter(a, "damping")
    assert a["damp"].value == 15 and a["prs"].sweep is not None                 # glided down, sweep ran
    assert a.node("wiki").prval == pytest.approx(a.ev("pr(0.15)['wiki']"))
    enter(a, "loops")                                                           # scrolling back puts α back
    assert a["damp"].value == 85 and a["prs"].sweep is None
    enter(a, "authorities")
    assert a["view"].tab == "Hubs and authorities" and a["view"].hits == "Authorities"
    enter(a, "hubs")
    assert a["view"].hits == "Hubs"
    enter(a, "surfer")                                                          # the same walk again
    assert a["surf"].visits == a["W"]["visits"]
    enter(a, "yours")
    assert a["view"].tab == "Random surfer" and a["surf"].steps == 0 and a["damp"].value == 85


def test_claims_match_the_numbers(a):
    ev, NP, PR = a.ev, a["NP"], a["PR85"]
    # web: two dangling pages; the directory has no links in and links to five pages
    assert len(a["DANGLING"]) == 2 and "directory" in a["NOBODY"] and len(a["OUTL"]["directory"]) == 5
    # surfer: starts at the portal; the walk is "uneven"
    W = a["W"]
    assert W["visits"][a["W_TOP"][0]] >= 3 * a["WALK"] / NP
    # long: the dots lie "close" to the line, and "more steps ... closer still"
    assert a["GAP"] < 0.02
    assert ev("walk(20000)") and ev("max(abs(walk(20000)['visits'][v] / 20000 - PR85[v]) for v in PAGES)") < a["GAP"]
    # rank: the wiki is top; "second is the farm ... third is spam1, with just 1"; news has more links in but comes lower
    assert a["BY_PR"][:3] == ["wiki", "farm", "spam1"] and a["INDEG"]["spam1"] == 1
    assert a["INDEG"]["news"] > a["INDEG"]["farm"] and ev("place(PR85, 'news')") > 3
    assert a["OUTL"]["farm"] == ["spam1"]
    # loops: the two loops exist; the farm holds more than its share, more at 0.95, its fair share at 0.15
    links = set(a["LINKS"])
    assert {("farm", "spam1"), ("spam1", "farm"), ("shop", "deals"), ("deals", "shop")} <= links
    f = a["FARM_AT"]
    assert abs(f[0.15] - 4 / NP) < 0.005 and f[0.15] < f[0.85] < f[0.95]
    # damping: "shrink towards one size"; at 0.05 "close to 1/n"; at 0.95 a wider spread than at 0.85
    S = a["SPREAD"]
    assert S[0.15][1] / S[0.15][0] < 2 and S[0.05][1] - S[0.05][0] < 0.015
    assert S[0.95][1] - S[0.95][0] > S[0.85][1] - S[0.85][0]
    # authorities: the top three are pointed to by both the portal and the directory; the farm scores low
    for p in a["AUTHS"][:3]:
        assert p in a["OUTL"]["portal"] and p in a["OUTL"]["directory"]
    assert float(a["AUTH"][a["IX"]["farm"]]) < 0.05
    assert all(float(a["HUB"][a["IX"][s]]) < 0.1 for s in ("spam1", "spam2", "spam3"))      # "poor hubs"
    # hubs: portal and directory, each pointing to "all four of the top authorities"
    assert a["HUBS"][:2] == ["portal", "directory"]
    for h in ("portal", "directory"):
        assert set(a["AUTHS"][:4]) <= set(a["OUTL"][h])
    # the directory "shares last place", with "the least a page can have"
    assert PR["directory"] == pytest.approx(min(PR.values())) and ev("place(PR85, 'portal')") > NP / 2
    assert sum(1 for v in PR.values() if v == pytest.approx(PR["directory"])) > 1
