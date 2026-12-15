"""The 'Outbreaks as percolation' story: each step sets the network, tab and T it describes, and the
claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch16-outbreak-percolation-story")


def state(a):
    return a["net"]["kind"], a["mode"].tab, round(a["tslider"].value, 2)


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    first = a["FIRST"]["poisson"]
    enter(a, "coins")
    assert state(a) == ("poisson", "Coins and clusters", 0.05) and a["cases"]["first"] == first
    a.click(a["g"].nodes[0])                          # the reader picks another first case …
    enter(a, "below")
    assert state(a) == ("poisson", "Coins and clusters", 0.15) and a["cases"]["first"] == first   # … the step puts it back
    enter(a, "giant")
    assert state(a)[2] == 0.35 and len(a["cases"]["cluster"]) == a["M"][0.35][0]
    enter(a, "outbreak")
    assert state(a) == ("poisson", "Coins and clusters", 0.45)
    c = a["cases"]
    assert c["t"] == a["OB"]["t"] and set(c["when"]) == c["cluster"]       # the outbreak ran to its end, over the cluster
    enter(a, "small")
    assert state(a) == ("poisson", "Outbreak sizes", 0.15) and a["hist"]["T"] == 0.15 and a.ev("sizes_chart()") is not None
    enter(a, "two")
    assert a["hist"]["T"] == 0.45 and a["hist"]["large"] == a["HIST"][0.45]["large"]
    enter(a, "theory")
    assert state(a) == ("poisson", "Size against T", 0.45) and a.ev("sweep_chart()") is not None
    assert len(a["sweep"]["rows"]["poisson"]) == len(a["T_VALUES"])
    enter(a, "hubs")
    assert state(a) == ("powerlaw", "Size against T", 0.3) and a["cases"]["first"] == a["FIRST"]["powerlaw"]
    assert a["net_dd"].value == "Heavy tail (power law)"
    adj = a["net"]["adj"]                             # "the first case at its best-connected person"
    assert len(adj[a["cases"]["first"]]) == max(len(v) for v in adj.values()) == a["HUB"][0]
    assert len(a["cases"]["cluster"]) == a["HUB"][1] > 1
    enter(a, "coins")                                 # scrolling back rebuilds the first network
    assert state(a) == ("poisson", "Coins and clusters", 0.05) and not a["cases"]["when"]
    enter(a, "yours")
    assert state(a) == ("poisson", "Coins and clusters", 0.45) and not a["cases"]["when"]


def test_claims_match_the_numbers(a):
    M, N, TC = a["M"], a["N"], a["TC"]
    # coins: none of the solid edges touch the first case; the largest cluster is tiny
    assert M[0.05][0] == 1 and M[0.05][1] <= 5
    # below: T = 0.15 is below the threshold and the clusters stay small
    assert 0.15 < TC < 0.25 and M[0.15][1] < 0.1 * N
    assert abs(TC - a["MEAN"] / (a["MEAN2"] - a["MEAN"])) < 1e-12
    # giant: above T_c a giant forms, but the first case is outside it ("fizzle out")
    assert M[0.25][1] < M[0.35][1] and M[0.35][1] > 0.4 * N and M[0.35][0] < 10
    # outbreak: the first case is in the giant at 0.45, and the outbreak infects exactly its cluster
    assert M[0.45][0] == M[0.45][1] and a["OB"]["same"] and a["OB"]["ill"] == M[0.45][0]
    # small: "all small"; two: "most ... are large", "most of the rest are tiny", few "in between"
    s15, s45, h45 = a["SIZES"][0.15], a["SIZES"][0.45], a["HIST"][0.45]
    assert a["HIST"][0.15]["large"] == 0 and s15["top"] < 0.1 * N and s15["ones"] > 150
    assert h45["large"] > 0.5 and s45["ones"] > 0.5 * (1 - h45["large"]) * 300 and s45["between"] <= 6
    # percolation predicts both: the share of large outbreaks and their size are both close to S
    assert abs(h45["large"] - a["S45"]) < 0.1 and abs(h45["meanlarge"] / N - a["S45"]) < 0.1
    # theory: "the two agree" at T = 0.5 (Poisson)
    assert abs(a["SIM"]["poisson"][0.5] - a.ev("theory_S(BIG['poisson'][0], 0.5)")) < 0.05
    # hubs: T_c "half the Poisson value"; far ahead at T = 0.2; "modest" and behind at T = 0.5
    tc = a["BIG_TC"]
    assert 0.4 < tc["powerlaw"] / tc["poisson"] < 0.6
    sim = a["SIM"]
    assert sim["powerlaw"][0.2] > 3 * sim["poisson"][0.2] and sim["poisson"][0.5] > 1.8 * sim["powerlaw"][0.5]
    assert a.ev("sum(1 for k in BIG['powerlaw'][0] if k == 1) / len(BIG['powerlaw'][0])") > 0.4   # "many ... with only one"
    assert 0.2 < a["CROSS"] < 0.5 and a.ev("gen_funcs(BIG['powerlaw'][0])[3]") < a.ev("gen_funcs(BIG['poisson'][0])[3]")
