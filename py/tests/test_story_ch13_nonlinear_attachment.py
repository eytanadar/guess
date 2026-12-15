"""The 'Non-linear preferential attachment' story: each step grows the network it describes, with its γ
and up to its step, and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-nonlinear-attachment-story")


def test_steps_set_their_state(a):
    end = a["END"]
    assert len(story_of(a)._children) == 9
    for title, gm, k, mode in (("kernel", 1.0, end, "Grow it"), ("weaker", 0.5, end, "Grow it"),
                               ("stronger", 1.5, end, "Grow it"), ("race", 1.5, a["SETTLE"], "Grow it"),
                               ("share", 1.5, end, "Grow it"), ("tails", 1.2, end, "Degree distributions"),
                               ("stretched", 0.8, end, "Degree distributions"),
                               ("kernel", 1.0, end, "Grow it")):          # scrolling back regrows γ = 1
        enter(a, title)
        st = a["st"]
        assert (st.gamma, st.k, a["mode"], a["gamma_slider"].value) == (gm, k, mode, gm), title
        if gm in a["NETS"]:                                    # the drawn network is the one the text counts
            assert a.ev("degrees_at(st.k)") == a.ev(f"degs({gm}, st.k)"), title
    enter(a, "tails")
    assert a["st"].axes == "log–log" and a.ev("dist_chart()") is not None
    enter(a, "stretched")
    assert a["st"].axes == "log-linear"
    enter(a, "condensation")
    assert a["mode"] == "Condensation" and len(a["st"].sim) == len(a["SIM_N"])   # the simulation ran
    assert "| n |" in a.ev("sim_live()")
    enter(a, "race")
    assert a.ev("grow_chart()") is not None
    enter(a, "yours")
    assert (a["st"].gamma, a["st"].k) == (1.0, end)


def test_claims_match_the_numbers(a):
    t1, t05, t15 = a["TOP1"], a["TOP05"], a["TOP15"]
    n, c, m = a["N_DRAWN"], a["C"], a["M"]
    # weaker: the largest is well below γ = 1's, and the top five are "close together", "no node stands out"
    assert t05[0] < 0.7 * t1[0] and t05[0] - t05[4] <= 6
    # stronger: the leader is far ahead, many nodes were never chosen, the top three won most edges
    assert t15[0] > 2.5 * t1[0] and t15[0] > 1.5 * t15[1]
    assert a["LOW15"] > n / 2 and a["TOP3_GOT"] > 0.5
    # race: starting nodes traded the lead, and the settled leader stays ahead to the end
    rivals, lead = a["RIVALS"], a["LEAD15"]
    assert len(rivals) >= 2 and all(i <= c for i in rivals) and len(a["SWAPS"]) >= 2
    assert all(x == lead[-1] for x in lead[a["SETTLE"]:]) and a["SETTLE"] < 0.2 * a["END"]
    # share: at γ = 1.5 it "hardly changes"; at γ = 1 it falls step by step
    s15, s1 = a["S"][1.5], a["S"][1.0]
    assert max(s15) - min(s15) < 0.05
    assert s1[0] > s1[1] > s1[2] and s1[2] < s1[0] / 2
    # tails: the largest degree grows with γ; the γ = 1.2 leader holds a large share
    d = a["DMAX"]
    assert d[0.8] < d[1.0] < d[1.2] and a["D12_SHARE"] > 0.05
    # stretched: μ = 2c at γ = 1
    assert round(a["MU1"]) == 2 * c and a["MU08"] < a["MU1"]
    # condensation: the share falls for γ = 0.8 and 1, and rises for γ = 1.5
    a.call("st.sim = []\nwhile sim_step():\n    pass")
    sim = a["st"].sim
    assert sim[-1][0.8] < sim[0][0.8] and sim[-1][1.0] < sim[0][1.0] and sim[-1][1.5] > sim[0][1.5]
