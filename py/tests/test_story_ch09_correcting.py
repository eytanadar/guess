"""The 'Correcting errors' story: each step shows the state it describes, and the claims fixed in its text
hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch09-correcting-story")


def visible(a):
    return a.ev("(len([n for n in g.nodes if n.visible]), len([e for e in g.edges if e.visible]))")


def test_steps_set_their_state(a):
    assert [t._state["title"] for t in story_of(a)._children] == [
        "links", "hide", "predict", "popular", "every method", "records", "split", "merge", "yours"]
    k, m = a["LP_K"], len(a["EDGES0"])
    for title in ("links", "predict", "hide", "popular", "predict", "every method", "records", "merge",
                  "split", "yours", "links"):
        enter(a, title, ticks=400)
        lp, cur = a["lp"], a["cur"]
        assert a["mode"] == ("Link prediction" if title in ("links", "hide", "predict", "popular", "every method")
                             else "Disambiguation"), title
        if title == "links":
            assert visible(a) == (77, m) and not lp["hidden"]
        if title == "hide":
            assert sorted(lp["hidden"]) == sorted(a["LP_HID"]) and visible(a) == (77, m - k) and not lp["ranked"]
        if title in ("predict", "popular"):
            r = a["LP_AA" if title == "predict" else "LP_PA"]
            assert sorted(lp["hidden"]) == sorted(a["LP_HID"])
            assert lp["ranked"] == r["ranked"] and lp["shown"] == k and lp["hits"] == r["hits"]
            assert lp["auc"] == r["auc"] and not lp["sims"]
        if title == "every method":
            assert lp["sim_timer"] is None and all(len(v) == 5 for per in lp["sims"].values() for v in per.values())
        if title == "records":
            assert len(cur["G"]) == a["RAWSTATS"]["n"] and not cur["log"]
        if title == "split":
            assert len(cur["G"]) == a["DA_SPLIT"]["n"] and cur["log"] == [f"split {n}" for n, _ in a["DA_SUS"]]
        if title == "merge":
            assert a.ev("stats(cur['G'])") == a["DA_DONE"] and len(cur["log"]) == 4
        if title == "yours":
            assert len(cur["G"]) == a["RAWSTATS"]["n"] and not lp["hidden"] and not lp["sims"]


def mine(a, kind, text):
    """The story's own control (the explainer's hidden tabs have ones with the same names, made earlier)."""
    return [w for w in a.s.gui.widgets.values() if w.kind == kind
            and text in (str(w._state.get("text", "")), str(w._state.get("label", "")))][-1]


def test_your_turn_controls_switch_networks(a):
    """A control for the other tab switches to its network first, instead of acting on the wrong one."""
    enter(a, "yours")
    a.s.dispatch(mine(a, "button", "Predict")._id, "click")
    assert a["mode"] == "Link prediction" and a["lp"]["hidden"]
    a.tick(100)
    a.s.dispatch(mine(a, "button", "Split merged names")._id, "click")
    assert a["mode"] == "Disambiguation"
    a.tick(100)
    a.s.dispatch(mine(a, "dropdown", "Score")._id, "change", a["METHODS"][4])
    assert a["mode"] == "Link prediction"
    a.tick(100)
    assert not a.errors()


def test_leaving_mid_glide_is_safe(a):
    """Predictions, the sweep or the fixes still running when the reader scrolls on must stop, not draw on
    the next step's network."""
    enter(a, "predict", ticks=3)
    assert a["lp"]["timer"] is not None and a["lp"]["shown"] < a["LP_K"]     # still guessing
    enter(a, "records", ticks=2)                                              # another network
    enter(a, "split", ticks=1)
    assert a["cur"]["timer"] is not None                                     # still fixing
    enter(a, "every method", ticks=2)
    assert a["lp"]["sim_timer"] is not None                                  # still sweeping
    enter(a, "merge", ticks=1)
    enter(a, "popular", ticks=400)
    assert a["lp"]["ranked"] == a["LP_PA"]["ranked"] and a["lp"]["shown"] == a["LP_K"]
    assert not a["lp"]["sims"] and a["cur"]["timer"] is None


def test_claims_match_the_numbers(a):
    k, base, aa, pa = a["LP_K"], a["LP_BASE"], a["LP_AA"], a["LP_PA"]
    assert k == round(0.1 * len(a["EDGES0"]))                                 # "10%"
    # predict: about N times random; AUC between guessing and perfect
    assert aa["hits"] / k > 10 * base and 0.5 < aa["auc"] < 1
    # popular: many of its guesses involve the most-connected character; fewer right than Adamic–Adar;
    # "still beats chance"
    assert a["LP_STAR_N"] > k / 2 and a["LP_STAR"][1] == max(d for _, d in a["G0"].degree())
    assert pa["hits"] < aa["hits"] and 0.5 < pa["auc"] < aa["auc"]
    # every method: at 10% and 40% the four shared-neighbour methods beat PA, which beats random at exactly 0.5;
    # every method but random is worse at 40% than at 10%
    enter(a, "every method", ticks=400)
    mean = {m: {f: sum(v) / len(v) for f, v in per.items()} for m, per in a["lp"]["sims"].items()}
    ms = a["METHODS"]
    for f in (10, 40):
        assert min(mean[m][f] for m in ms[:4]) > mean[ms[4]][f] > mean[ms[5]][f] == 0.5
    assert all(mean[m][40] < mean[m][10] for m in ms[:5])
    # records: merged names make a false hub above any real person, and shorten distances
    raw, truth = a["RAWSTATS"], a["TRUTH"]
    assert raw["n"] < truth["n"] and a["DA_TOP"][1] > truth["top"][1] and raw["dist"] < truth["dist"]
    assert a["DA_TOP"][0] in [n for n, _ in a["DA_SUS"]]
    # split: three names, each with coauthors in two groups; distance "close to the true"
    assert [n for n, _ in a["DA_SUS"]] == ["J. Smith", "M. Garcia", "Y. Wang"]
    assert all(len(s) == 2 for _, s in a["DA_SUS"]) and abs(a["DA_SPLIT"]["dist"] - truth["dist"]) < 0.05
    assert abs(raw["dist"] - truth["dist"]) > 1
    # merge: the Kumars share "many", the Larsens none (after the splits); the end matches the truth
    assert a["DA_KUMAR"] >= 0.5 and a["DA_LARSEN"] == 0 and a["DA_MATCH"]
    # no line of text that Markdown would read as a numbered list (rule 8)
    for t in story_of(a)._children:
        for w in t._children:
            if w.kind == "markdown" and isinstance(w._state.get("text"), str):
                assert not any(ln.split(". ")[0].isdigit() for ln in w._state["text"].splitlines() if ". " in ln)
