"""The 'degree distributions' story: each step shows the network, view and fit it describes, and the claims
fixed in its text hold for that step's numbers."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch10-degree-distributions-story")


def state(a):
    return a["cur"]["choice"], a["mode"], a["cur"]["view"]


def test_steps_set_their_state(a):
    views = a["VIEWS"]
    air, grid, inet = a["air_choice"], a["grid_choice"], a["inet_choice"]
    assert len(story_of(a)._children) == 10
    assert state(a) == (air, "Histograms", views[0]) and not a["count"]["hist"]       # as the story opens
    enter(a, "count")
    assert state(a) == (air, "Histograms", views[0])
    assert a["count"]["i"] == len(a["g"].nodes) == a["air"]["n"]                     # every airport counted
    assert all(v.strokewidth == 0 for v in a["g"].nodes)                              # the last batch cleared
    assert sorted(a["count"]["hist"].items()) == sorted((k, a["air_ks"].count(k)) for k in set(a["air_ks"]))
    for title, view in (("loglog", views[1]), ("bins", views[2]), ("cumulative", views[3])):
        enter(a, title)
        assert state(a) == (air, "Histograms", view) and not a["count"]["hist"]
        assert a.ev("hist_chart()") is not None
    enter(a, "fit")
    assert a["cur"]["choice"] == air and a["mode"] == "Fit a power law"
    r = a["fit_state"]["result"]
    assert r == a["air"]["fit"] and a.ev("fit_chart()") is not None
    ringed = [v for v in a["g"].nodes if v.strokewidth == 3]
    assert len(ringed) == r["n"] and all(v.degree >= r["kmin"] for v in ringed)      # the tail has red rings
    enter(a, "grid")
    assert a["cur"]["choice"] == grid and a["fit_state"]["result"] == a["grid"]["fit"]
    enter(a, "sample")
    assert a["cur"]["choice"] == inet and a["fit_state"]["result"] == a["inet"]["fit"]
    enter(a, "whole")
    assert a["mode"] == "Whole networks" and a["whole"].name == a["inet_whole"] and not a["sim"]["rows"]
    assert a.ev("whole_chart()") is not None
    enter(a, "samples")
    assert a["mode"] == "Whole networks" and a["sim"]["rows"] == a["sample_rows"]    # the run its text quotes
    enter(a, "loglog")                                                                # scrolling back
    assert state(a) == (air, "Histograms", views[1]) and not a["sim"]["rows"]
    enter(a, "yours")
    assert state(a) == (air, "Histograms", views[0])
    assert a["net_menu"].value == air and a["view_menu"].value == views[0]


def test_leaving_mid_glide(a):
    """A count still running when the next step changes network must not carry on into it."""
    enter(a, "count", ticks=2)                     # leave while the airports are still being counted
    assert 0 < a["count"]["i"] < a["air"]["n"]
    enter(a, "grid")
    assert a["cur"]["choice"] == a["grid_choice"] and a["count"]["i"] == 0 and not a["count"]["hist"]
    assert a["fit_state"]["result"] == a["grid"]["fit"]
    enter(a, "samples", ticks=1)                   # leave while the samples are still being fitted
    enter(a, "fit")
    assert not a["sim"]["rows"] and a["sim"]["timer"] is None and a["cur"]["choice"] == a["air_choice"]


def test_claims_match_the_numbers(a):
    air, grid, inet = a["air"], a["grid"], a["inet"]
    ks = a["air_ks"]
    # count: "strongly right-skewed"; "the tallest bar is at k = 1"; the hubs have "very many"
    assert a["air_below"] > 0.75 * air["n"]
    assert max(set(ks), key=ks.count) == 1
    assert air["hubs"][0][1] > 10 * air["mean"]
    # loglog: the tail "jumps between one airport and none" (most tail degrees have none or one)
    assert a["tail_zero"] + a["tail_one"] > 0.8 * len(a["tail_ks"]) and a["tail_zero"] > a["tail_one"]
    # bins: "several airports" in the wide bins
    assert a["wide_bins"] >= 10 and len(a["air_bins"]) == 8
    # cumulative: "only" a few have 100 or more
    assert a["air_hundred"] < 0.02 * air["n"]
    # fit: the power law beats the exponential for the airports; a "close" fit
    assert a.ev("verdict(air['lr'])") == "power law" and air["fit"]["ks"] < 0.06
    # grid: "only" a few lines at most; "a respectable-looking answer", yet the exponential fits better
    assert grid["top"] < 15 and 2 < grid["fit"]["alpha"] < 4 and grid["fit"]["sigma"] < 0.3
    assert a.ev("verdict(grid['lr'])") == "exponential"
    # sample: "only" a few nodes in the tail; "the error is large"; the hub has "lost most" of its links
    assert inet["fit"]["n"] < 30 and inet["fit"]["sigma"] > 0.5
    name, here, whole = inet["full"][0]
    assert name.startswith("AS") and here < whole / 2
    # whole: the Internet "wins clearly", the grid is exponential, the blogs' fit is "the loosest of the three"
    fits, lr = a["FITS"], a["LR"]
    wi, wg, wb = a["inet_whole"], a["grid_whole"], a["blogs_whole"]
    assert a.ev(f"verdict(LR[{wi!r}])") == "power law" and lr[wi] > 0.5
    assert a.ev(f"verdict(LR[{wg!r}])") == "exponential" and a.ev(f"verdict(LR[{wb!r}])") == "exponential"
    assert fits[wb]["ks"] == max(fits[w]["ks"] for w in (wi, wg, wb))
    assert abs(fits[wi]["alpha"] - 2.1) < 0.05                                     # "α ≈ 2.1" in the explainer
    # samples: small samples "scatter widely"; "thousands of nodes" pin α to about ±0.1
    full = fits[wi]["alpha"]
    dev = lambda size: max(abs(x - full) for s, x in a["sample_rows"] if s == size)
    assert dev(100) > 0.3 and dev(1000) > 0.1 and dev(3000) <= 0.1 and dev(10000) <= 0.1
    # no source line starts with a number and a full stop (Markdown would read a numbered list)
    assert not any(line[:1].isdigit() and line.split(" ")[0].rstrip(".").isdigit() and line.split(" ")[0].endswith(".")
                   for line in a.markdown().splitlines())
