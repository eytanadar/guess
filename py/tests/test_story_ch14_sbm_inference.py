"""The 'Fitting a block model' story: each step shows the division it describes, and the claims fixed in
its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-sbm-inference-story")


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 9
    for title, part, net, model, tab in (
            ("planted", "P_TRUTH", "PLANTED", "PLAIN", "Fit"), ("score", "P_RAND", "PLANTED", "PLAIN", "Fit"),
            ("climb", "P_STUCK", "PLANTED", "PLAIN", "Fit"), ("best", "P_BEST", "PLANTED", "PLAIN", "Fit"),
            ("matrix", "P_BEST", "PLANTED", "PLAIN", "Block matrix"), ("hubs", "K_PLAIN", "KARATE", "PLAIN", "Fit"),
            ("corrected", "K_DC", "KARATE", "DC", "Fit"), ("starts", "S_TOP", "KARATE", "DC", "Plain or degree-corrected"),
            ("score", "P_RAND", "PLANTED", "PLAIN", "Fit")):              # scrolling back
        enter(a, title, ticks=300)
        assert a["st"]["part"] == a[part], title
        assert a["st"]["net"] == a[net] and a["netpick"].value == a[net], title
        assert a["st"]["model"] == a[model] and a["modelpick"].value == a[model] and a["mode"].tab == tab, title
    enter(a, "climb", ticks=300)
    assert a["st"]["hist"] == a["P_HIST"] and ev("fit_chart()") is not None
    enter(a, "best", ticks=300)
    assert a["st"]["hist"] == a["BEST_HIST"]
    assert ev("g.getNodeByName(ODD).strokewidth") == 5                      # the odd node is ringed
    enter(a, "matrix", ticks=300)
    assert ev("matrix_chart()") is not None
    enter(a, "corrected", ticks=300)
    assert all(ev(f"g.getNodeByName({v!r}).strokewidth") == 5 for v in a["K_OFF"])
    enter(a, "starts", ticks=300)
    assert a["st"]["starts"] == [(L, s) for L, s, _p in a["STARTS"]] and ev("sim_chart()") is not None
    enter(a, "planted", ticks=300)                                         # leaving clears the climbs
    assert a["st"]["starts"] == []
    enter(a, "yours", ticks=300)
    assert a["st"]["part"] == a["P_RAND"] and a["mode"].tab == "Fit"


def test_starts_are_the_explainers_simulation(a):
    """The story's 20 climbs are the ones the explainer's 'Simulate' button runs."""
    a.s.run('load(KARATE); st["model"] = DC; st["starts"] = []; st["sim"] = {"left": 20, "timer": None}\n'
            'while sim_step():\n    pass')
    assert not a.errors()
    assert a["st"]["starts"] == [(L, s) for L, s, _p in a["STARTS"]]


def test_claims_match_the_numbers(a):
    ev = a.ev
    enter(a, "planted", ticks=300)                                         # the planted network, plain model
    # planted: three groups of 12; most edges inside
    assert a["P_N"] == 36 and sorted(a["P_TRUTH"].values()).count(0) == 12 and a["P_IN"] > 3 * a["P_OUT"]
    # score: "edges cross between groups everywhere"; the planted groups score higher
    assert ev("sum(1 for x, y in st['edges'] if P_RAND[x] != P_RAND[y])") > a["P_M"] / 2
    assert a["L_TRUTH"] > a["L_RAND"]
    # climb: rises, then stops "well below" the planted groups, with "almost no relation" to them
    assert a["L_RAND"] < a["L_STUCK"] < a["L_TRUTH"] - 20 and a["NMI_STUCK"] < 0.1
    assert ev("best_move(dict(P_STUCK))") is None                         # a local maximum
    # best: the planted groups except one node; "a little higher" than the planted groups
    assert len(a["P_OFF"]) == 1 and 0 < a["L_BEST"] - a["L_TRUTH"] < 2
    lk = a["ODD_LINKS"]
    odd = a["ODD"]
    assert lk[a["P_BEST"][odd]] >= lk[a["P_TRUTH"][odd]]                   # "as many" (or more) to the other group
    # matrix: estimates "close to the 0.45 and 0.04"
    assert abs(a["P_PIN"] - 0.45) < 0.06 and abs(a["P_POUT"] - 0.04) < 0.01
    # hubs: the plain model puts the five best-connected together; "the factions play no part"
    assert a["K_SMALL"] == a["HUBS"] and a["NMI_PLAIN"] < 0.05 and a["LK_PLAIN"] > a["LK_PLAIN_T"]
    # corrected: the factions apart from a few nodes; "again higher", "slightly better"
    assert 0 < len(a["K_OFF"]) <= 2 and 0 < a["LK_DC"] - a["LK_DC_T"] < 10
    # starts: "only" a few reach the best, which is sbmClusters' division; the rest look "little" like the factions
    assert 0 < a["S_HITS"] <= 5 and abs(a["S_BEST"] - a["LK_DC"]) < 1e-6 and a["S_TOP"] == a["K_DC"]
    assert a["S_MID_NMI"] < 0.2
    # the planted network: both models agree
    assert a["SAME_DC"]
