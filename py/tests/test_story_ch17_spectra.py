"""The 'Spectra of networks' story: each step sets its own network, matrix and eigenvector, a glide left
mid-way stops, and the claims fixed in its text hold for the numbers of that state."""
import math

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

STEPS = (("semicircle", "random", "A"), ("leading", "random", "A"), ("grow", "random", "A"),
         ("hubs", "powerlaw", "A"), ("one-hub", "powerlaw", "A"), ("laplacian", "random", "L"),
         ("bottleneck", "smallworld", "L"), ("normalised", "random", "N"), ("yours", "random", "A"))


@pytest.fixture(scope="module")
def a():
    return App("ch17-spectra-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == len(STEPS)
    ev = a.ev
    for title, net, mat in STEPS:
        enter(a, title, ticks=400)
        assert ev("st['net']") == net and ev("st['mat']") == mat, title
        assert ev("st['timer'] is None"), title
        gap = mat != "A"
        assert ev("st['shown']") == (ev("zeros()") if gap else 0), title       # the eigenvector the text describes
    enter(a, "grow", ticks=400)
    assert ev("st['grow'] == GROW")                                            # the glide plays the quoted run
    enter(a, "one-hub", ticks=400)
    assert ev("sorted(st['hubs']) == HUBRUN")
    enter(a, "semicircle", ticks=50)                                            # scrolling back
    assert ev("st['net'] == 'random' and st['mat'] == 'A' and float(st['vals'][-1]) == K1_R")
    enter(a, "yours")
    assert a["net_dd"].value.startswith("Random") and a["mat_dd"].value.startswith("Adjacency")


def test_leaving_mid_glide_is_safe(a):
    """A simulation still drawing when the reader moves on must stop, not run on into the next step."""
    ev = a.ev
    enter(a, "grow", ticks=1)
    assert len(ev("st['grow']")) < 4
    enter(a, "hubs", ticks=400)                                                 # another network, no glide
    assert len(ev("st['grow']")) < 4
    enter(a, "one-hub", ticks=1)
    left = len(ev("st['hubs']"))
    assert left < 6
    enter(a, "laplacian", ticks=400)
    assert len(ev("st['hubs']")) == left and ev("st['net'] == 'random'")
    a.call("toggle_walk()")                                                     # Your turn's walk, then scroll away
    enter(a, "bottleneck", ticks=400)
    assert ev("st['timer'] is None and st['shown'] == zeros()")


def test_claims_match_the_numbers(a):
    ev = a.ev
    # semicircle: "well outside" the bulk, "near c + 1"; most of the rest inside
    assert ev("K1_R - RAD_R") > 1 and abs(ev("K1_R - C_R - 1")) < 0.5 and ev("INSIDE_R / (N_R - 1)") > 0.95
    assert ev("K2_R < RAD_R + 0.5")
    # leading: one sign, "only" a few times the average; the next has red and blue mixed
    assert ev("SAME == N_R") and ev("SPREAD") < 4 and ev("CROSS_2") > 0.1
    # grow: κ₁ stays "near c + 1" and apart from the bulk at every n
    for n, k1, k2, c in a["GROW"]:
        assert abs(k1 - c - 1) < 0.5 and k1 - k2 > 1.5, n
    # hubs: "instead" (well above c + 1); at least √k_max; "close to" ⟨k²⟩/⟨k⟩; big entries on hubs
    assert ev("K1_P - C_P - 1") > 3 and ev("K1_P ** 2 >= KMAX_P")
    assert abs(ev("K1_P / RATIO_P") - 1) < 0.1 and ev("BIG4_DEG == TOP4_DEG")
    # one hub: "once big enough" follows √k_max (but not at first); ⟨k²⟩/⟨k⟩ "overshoots"
    km0, k10, _r0 = a["HUBRUN"][0]
    km, k1, r = a["HUBRUN"][-1]
    assert k10 / math.sqrt(km0) > 1.3 and abs(k1 / math.sqrt(km) - 1) < 0.1 and r > 1.5 * k1
    # laplacian: one zero; the gap's eigenvector has some links across
    assert ev("ZEROS_R") == 1 and 0 < ev("CROSS_R") < 0.5
    # bottleneck: "about the same" mean degree; gap "about a third"; "only" a few links across
    assert abs(ev("C_S - C_R")) < 0.5 and 0.25 < ev("GAP_S / GAP_R") < 0.4 and ev("CROSS_S < CROSS_R / 2")
    # normalised: between 0 and 2; the semicircle holds most; the gap smaller on the small world
    assert ev("TOPN_R") < 2 and ev("INSIDE_N") > 0.9 and ev("GAPN_S < GAPN_R / 2")
