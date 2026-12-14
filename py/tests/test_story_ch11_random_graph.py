"""The random graph as a story: each step shows the edges, mode and model it describes, and the
phrases fixed in its text agree with the numbers."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


def test_random_graph_story_steps_and_claims():
    a = App("ch11-random-graph-story")
    assert len(story_of(a)._children) == 10
    M = a["M"]
    enter(a, "nodes")
    assert a.ev("st.k") == 0 and a.ev("st.model") == "G(n, p)"
    enter(a, "coin")
    assert a.ev("st.k") == a["FIRST"] == 10
    assert a.ev("abs(M - P * PAIRS) < math.sqrt(PAIRS * P * (1 - P))")          # "82 is nothing unusual"
    enter(a, "all")
    assert a.ev("st.k") == M and a.ev("len([e for e in g.edges if e.visible])") == M
    assert a.ev("pieces(M)") == [a["N0"] - a["ISO"]] + [1] * a["ISO"]          # "hang together in one piece"

    enter(a, "degrees")
    assert a["mode"] == "Degrees" and a.ev("degree_chart() is not None")
    # "even at n = 50 the two curves are hard to tell apart"
    assert a.ev("max(abs(poisson(3.0, k) - binomial(49, P, k)) for k in range(15))") < 0.01
    assert a["HUB_P"] < 10 ** -a["HUB_EXP"]                                     # "less than one in 10^HUB_EXP"
    assert a["HUB"] == "Valjean"

    enter(a, "many", ticks=300)
    sim = a.ev("st.sim")
    assert sim["graphs"] == 100
    tot = sum(sim["hist"].values())
    m1 = sum(k * v for k, v in sim["hist"].items()) / tot
    var = sum(k * k * v for k, v in sim["hist"].items()) / tot - m1 * m1
    assert m1 == pytest.approx(3, abs=0.05) and var == pytest.approx(3, abs=0.1)  # "both come out close to 3"

    enter(a, "triangles")
    assert a["mode"] == "Clustering" and a.ev("st.sim") is None
    assert a.ev("C_of() < P")                                                   # "a little below p"
    assert a.ev("sum(1 for e in g.edges if e.color.startswith('60,200,110'))") >= 3   # triangles drawn green
    enter(a, "real")
    lm = a["LM"]
    assert 0.45 < lm["C"] < 0.55                                                # "about half"
    assert abs(lm["Crand"] - lm["c"] / (lm["n"] - 1)) < 0.01                    # "close to c/(n - 1)"

    enter(a, "shrinks", ticks=50)
    pts = a.ev("st.csim")
    assert [n for n, _ in pts] == [50, 100, 200, 400, 800, 1600, 3200]
    assert all(c2 < c1 for (_, c1), (_, c2) in zip(pts, pts[1:]))               # "the clustering halves" (falls)

    enter(a, "gnm")
    assert a.ev("st.model") == "G(n, m)" and a.ev("st.k") == len(a.ev("st.edges")) == 75
    enter(a, "all")                                                             # scrolling back rebuilds G(n, p)
    assert a.ev("st.model") == "G(n, p)" and a.ev("st.edges") == a["EDGES"] and a.ev("st.k") == M
    assert a["mode"] == "Build it"
    enter(a, "coin")                                                            # and hides edges again
    assert a.ev("st.k") == 10
