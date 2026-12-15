"""The Price's model story: each step shows the papers (or the tab) it describes, and the claims fixed in
its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-price-model-story")


def test_steps_set_their_state(a):
    N = a["N"]
    assert len(story_of(a)._children) == 9
    for title, k in (("papers", 20), ("advantage", 60), ("head start", 120), ("leaders", N - 1)):
        enter(a, title)
        assert a["mode"] == "Grow it" and a["st"].k == k
        assert a["st"].indeg == a.ev(f"indeg_at({k})")
        assert sum(1 for v in a.s.graph.nodes if v.visible) == k + 1
    assert a.ev("growth_chart()") is not None
    enter(a, "papers")                                                  # scrolling back hides papers
    assert a["st"].k == 20 and sum(1 for v in a.s.graph.nodes if v.visible) == 21
    enter(a, "distribution")
    assert a["mode"] == "Distribution" and not a["sim"]["indeg"] and a.ev("dist_chart()") is not None
    enter(a, "bigger")
    assert a["sim"]["indeg"] == a["BIG"] and a["sim"]["n"] == 20000
    enter(a, "distribution")
    assert not a["sim"]["indeg"]                                        # back to the small network
    enter(a, "vary a")
    assert a["mode"] == "Vary a" and len(a["sweep"]["rows"]) == len(a["A_VALUES"])
    assert a.ev("sweep_chart()") is not None
    enter(a, "real")
    assert a["mode"] == "Real citations" and a.ev("real_chart()") is not None
    a.set("slider", "a, the head start", 3)                             # the reader changes a ...
    assert a["st"].a == 3
    enter(a, "papers")                                                  # ... and the story puts it back
    assert (a["st"].c, a["st"].a, a["st"].seed) == (3, 1, 1) and a["st"].k == 20
    enter(a, "yours")
    assert a["mode"] == "Grow it" and a["st"].k == 0


def test_simulations_match_the_explainers(a):
    """BIG and SWEEP are what the explainer's own buttons would grow."""
    a.call("simulate_big()")
    a.tick(20)
    assert a["sim"]["indeg"] == a["BIG"]
    a.call("simulate_sweep()")
    a.tick(20)
    assert a["sweep"]["rows"] == a["SWEEP"]


def test_claims_match_the_numbers(a):
    ev = a.ev
    N = a["N"]
    # papers: "very unevenly": one paper has a quarter of the citations, about half have none
    assert a["D1"] > a["M1"] / 4 and 0.4 < a["U1"] / a["P1"] < 0.6
    # advantage: the uncited paper's share is (D + a)/a times less
    assert a["S2"] / a["US2"] == pytest.approx(a["D2"] + 1)
    # leaders: the first papers win; most papers are never cited
    assert a["OLDEST"] < 20 and a["NEVER"] > N / 2
    assert a["EARLY"] > a["M2"] / 3
    # distribution: "only a rough estimate" from 250 papers
    assert abs(a["FIT"][0] - a["ALPHA"]) < 3 * a["FIT"][1] and a["FIT"][1] > 0.05
    # bigger: the fit is close; the points "follow the exact line closely"; uncited share right; k alone reads low
    big, al, sg = a["BIG"], *a["BIG_FIT"][:2]
    assert abs(al - a["ALPHA"]) < 0.1 and sg < 0.05
    cited = [v for v in big if v > 0]
    p1 = ev("exact_ccdf(1, C0, A0)")
    for k, tol in ((1, 0.15), (3, 0.15), (10, 0.15), (30, 0.15), (100, 0.3)):   # "some scatter far out"
        seen = sum(1 for v in cited if v >= k) / len(cited)
        assert seen == pytest.approx(ev(f"exact_ccdf({k}, C0, A0)") / p1, rel=tol)
    assert round(100 * a["BIG_NEVER"]) == round(100 * a["NEVER_THEORY"])
    assert a["BIG_PLAIN"] < al
    # vary a: short of theory at every a, by most at the largest a
    gaps = a["GAPS"]
    assert all(g > 0 for g in gaps) and gaps[-1] == max(gaps)
    assert a["SWEEP"][0][1] < 2.1                                      # small a: alpha near 2
    # real: close to Price's ~3; a Price network with a = 1 has a heavier tail; a must be about c
    assert abs(a["RFIT"]["alpha"] - 3) < 0.2 and a["RPRICE"][0] < a["RFIT"]["alpha"] - 0.5
    assert abs(a["A_FOR_3"] - a["RC"]) < 0.5
