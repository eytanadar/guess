"""The 'Testing community detection' story: each step draws the benchmark and the found groups its text
describes, and the claims fixed in its text hold for the numbers of that step."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch14-measuring-performance-story")


def state(a):
    return a.ev("st['mu']"), a.ev("st['found']"), a.ev("st['seed']")


STEPS = (("planted", 0.1, None), ("found", 0.1, "Louvain"), ("blur", 0.3, "Louvain"),
         ("measures", 0.3, "Greedy modularity"), ("collapse", 0.4, "Label propagation"), ("half", 0.5, "Louvain"),
         ("sweep", 0.5, "Louvain"), ("real", 0.2, None), ("yours", 0.2, None))


def test_steps_set_their_state(a):
    assert [t._state["title"] for t in story_of(a)._children] == [s[0] for s in STEPS]
    for title, mu, method in STEPS + (("blur", 0.3, "Louvain"), ("found", 0.1, "Louvain")):   # and back up
        enter(a, title, ticks=300)
        assert state(a) == (mu, method, 1), title
        assert a["mu_slider"].value == mu, title
        if method:
            assert a["methodpick"].value == method, title
    enter(a, "sweep", ticks=300)                       # the benchmark plot ran to the end
    assert not a.ev("st['simtodo']") and a.ev("st['sim']") and a.ev("sim_chart()") is not None
    enter(a, "collapse", ticks=300)                    # the rings the text counts are the ones drawn
    assert a.ev("wrong_now()") == a["D"]["wrong"]


def test_a_new_network_is_put_back(a):
    enter(a, "yours", ticks=300)
    a.ev("new_net()")
    assert a.ev("st['seed']") == 2
    enter(a, "planted", ticks=300)                     # same mu, other seed: the step's network again
    assert state(a) == (0.1, None, 1) and a.ev("crossing()") == a["CROSS"]


def test_leaving_a_step_mid_glide(a):
    """Scrolling on before a step's rebuilds finish must not let them run on into the next step."""
    enter(a, "planted", ticks=300)
    enter(a, "half", ticks=1)                          # still raising mu
    assert a.ev("st['mu']") < 0.5
    enter(a, "planted", ticks=300)                     # lower mu: no glide of its own
    assert state(a) == (0.1, None, 1)
    enter(a, "half", ticks=300)                        # same mu as the plot's step, so it starts at once
    a.ev("st.__setitem__('sim', {})")                  # as if never run (the module's first test ran it)
    enter(a, "sweep", ticks=2)                         # the simulation is part-way
    assert a.ev("st['simtodo']")
    enter(a, "real", ticks=300)
    left = len(a.ev("st['simtodo']"))
    a.tick(50)
    assert left and len(a.ev("st['simtodo']")) == left  # stopped, not running on
    enter(a, "sweep", ticks=300)                       # coming back runs it again, to the end
    assert not a.ev("st['simtodo']")


def test_claims_match_the_numbers(a):
    A, B, C, D, DL, E = (a[k] for k in ("A", "B", "C", "D", "D_LOUV", "E"))
    n, planted = 250, a["PLANTED"]
    # planted: "the construction overshoots" mu = 0.1
    assert a["CROSS"] / a["N_EDGES"] > 0.1 and planted == len(a["SIZES"])
    # found: Louvain "finds exactly the planted groups"
    assert A["nmi"] > 0.999 and A["groups"] == planted and A["wrong"] == 0
    # blur: a new network "with the same planted sizes"; "mostly right but no longer exact"
    a.ev("show(0.3)")
    assert a.ev("sorted([sum(1 for v in g.nodes if v.community == c) for c in set(v.community for v in g.nodes)], "
                "reverse=True)") == a["SIZES"]
    assert 0.8 < B["nmi"] < 0.999 and B["groups"] != planted and B["wrong"] > 1
    # measures: "finds only ... merging planted communities"; "the scores disagree"; the useless answer
    assert C["groups"] < planted and max(C["nmi"], C["ari"], C["correct"]) - min(C["nmi"], C["ari"], C["correct"]) > 0.1
    assert a["ALONE_SHARE"] == 1.0 and a["ALONE_NMI"] > 0.3
    # collapse: one group; "every node is ringed except those of the largest community"; Louvain "still finds"
    assert D["groups"] == 1 and D["nmi"] == 0 and D["wrong"] == n - a["SIZES"][0]
    assert abs(D["correct"] - a["SIZES"][0] / n) < 1e-9
    assert DL["groups"] > 1 and DL["nmi"] > 0.5
    # half: "worse than that"; others "match ... less and less"
    assert a["E_CROSS"] / a["E_EDGES"] > 0.5 and E["most"] > n / 2 and E["nmi"] < DL["nmi"] < B["nmi"]
    # real: the wording is chosen from the numbers; NMI well short of 1 on both networks
    assert len(a["REAL"]) == 2 and max(a["REAL_NMI"]) < 0.8


def test_no_line_reads_as_a_numbered_list(a):
    for line in a.markdown().splitlines():         # every step's text, as rendered
        assert not re.match(r"^\d+\. ", line), line
