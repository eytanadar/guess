"""The other-random-models story: each step opens the original's tab with the step's settings and seed 1,
and the claims fixed in its text hold for the numbers of that step."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch12-other-models-story")


def sliders(a):
    return a.ev("(float(dslider.value), float(tslider.value), float(inslider.value), float(outslider.value))")


def visible(a):
    return sum(1 for e in a.s.graph.edges if e.visible)


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "directed")
    assert a["mode"] == "Directed" and sliders(a)[0] == 1.6 and a["st"]["seed"] == 1
    assert len(a.s.graph.nodes) == a["DN"] and dict(a["st"]["parts"]) == a["PARTS"]
    enter(a, "threshold")
    assert a["st"]["simkey"] == "Directed" and a["st"]["sim"] == a["DSIM"] and a.ev("directed_chart()") is not None
    enter(a, "bipartite")
    assert a["mode"] == "Bipartite" and not a["st"]["bip_proj"] and len(a.s.graph.nodes) == a["NP"] + a["NG"]
    enter(a, "projection")
    assert a["st"]["bip_proj"] and visible(a) == a["PROJ"].number_of_edges() == len(a.s.graph.edges)
    enter(a, "acyclic")
    assert a["mode"] == "Acyclic" and visible(a) == a["ACYC_E"] == len(a.s.graph.edges)
    enter(a, "clustered")
    assert a["mode"] == "Clustered" and sliders(a)[1] == 1.0 and a["st"]["sim"] == a["CSIM"]
    enter(a, "blocks")
    assert a["mode"] == "Communities" and sliders(a)[2:] == (6.0, 1.0) and a["st"]["simkey"] is None
    assert a["st"]["found"]["nmi"] == a["CLEAR"]["nmi"]
    enter(a, "faint")
    assert sliders(a)[2:] == (3.0, 2.0) and a["st"]["found"]["nmi"] == a["FAINT"]["nmi"]
    enter(a, "limit")
    assert a["st"]["sim"] == a["MSIM"] and a["st"]["found"]["nmi"] == a["FAINT"]["nmi"]
    enter(a, "blocks")                                                   # scrolling back glides back
    assert sliders(a)[2:] == (6.0, 1.0) and a["st"]["found"]["nmi"] == a["CLEAR"]["nmi"] and a["st"]["sim"] == []
    enter(a, "yours")
    a.press("Another random draw")                                       # Your turn's controls, then scroll back
    assert a["st"]["seed"] == 2
    enter(a, "blocks")
    assert a["st"]["seed"] == 1 and a["st"]["found"]["nmi"] == a["CLEAR"]["nmi"]
    enter(a, "projection")                                               # back up past several tabs
    assert a["mode"] == "Bipartite" and visible(a) == a["PROJ"].number_of_edges()
    enter(a, "directed")
    assert a["mode"] == "Directed" and dict(a["st"]["parts"]) == a["PARTS"]


def test_leaving_a_step_mid_glide(a):
    enter(a, "blocks")
    enter(a, "faint", ticks=2)                                           # still moving edges outside
    assert 3.0 < sliders(a)[2] < 6.0
    enter(a, "bipartite")                                                # starts no animation of its own: the glide must stop
    a.tick(50)
    assert a["mode"] == "Bipartite" and len(a.s.graph.nodes) == a["NP"] + a["NG"] and sliders(a)[2] < 6.0
    enter(a, "projection", ticks=2)                                      # cliques half arrived
    assert 0 < visible(a) < len(a.s.graph.edges)
    enter(a, "bipartite")
    a.tick(50)
    assert not a["st"]["bip_proj"] and visible(a) == len(a.s.graph.edges) == a["BIP"].number_of_edges()


def test_claims_match_the_numbers(a):
    P, D = a["PARTS"], a["DSIM"]
    at = {round(r[0], 1): r for r in D}
    # directed: a bow tie at c = 1.6, with a core the biggest part
    assert P["core"] > max(P["in"], P["out"]) > 0 and P["core"] + P["in"] + P["out"] + a["REST"] == a["DN"]
    # threshold: "no core to speak of" below 1; "slowly at first", "then quickly"; in/out grow, "then shrink"
    assert at[0.8][1] < 0.02 and at[1.2][1] < 0.1 < 0.4 < at[1.6][1] and at[3.0][1] > 0.8
    peak = a["PEAK"]
    assert 1.0 < peak[0] < 2.0 and abs(peak[2] - peak[3]) < 0.05 and at[3.0][2] < peak[2] / 2
    # bipartite: one to three stubs each; edges only person-group
    B = a["BIP"]
    assert all(1 <= B.degree(f"pe{i}") <= 3 for i in range(a["NP"]))
    assert all({u[:2], v[:2]} == {"pe", "gr"} for u, v in B.edges())
    # projection: "full of triangles" against random wiring
    assert a["BIP_C"] > 2 * a["BIP_CR"]
    # acyclic: no cycles, edges only to earlier nodes, each node after the first cites at least one
    enter(a, "acyclic")
    A = a["st"]["A"]
    assert all(int(u[1:]) > int(v[1:]) for u, v in A.edges()) and all(A.out_degree(f"a{i}") >= 1 for i in range(1, a["AN"]))
    # clustered: mean degree "near 3"; C "stays near" its mean while the configuration model's falls many-fold
    CS = a["CSIM"]
    mean = sum(r[1] for r in CS) / len(CS)
    assert all(abs(r[1] - mean) < 0.05 for r in CS) and CS[0][2] / CS[-1][2] > 10
    assert a["CLU_C"] > 3 * a["CLU_CR"]
    enter(a, "clustered")
    assert 2.6 < 2 * len(a.s.graph.edges) / a["CN"] < 3.2
    # blocks: detectable, Louvain close; "just" a few wrong
    C, F = a["CLEAR"], a["FAINT"]
    assert C["gap"] > C["limit"] and C["nmi"] > 0.75 and C["wrong"] <= 10
    # faint: below the limit, agreement falls, many wrong
    assert F["gap"] < F["limit"] and F["nmi"] < 0.3 and F["wrong"] > 30 and a["RATIO"] > 2
    # limit: Louvain loses the groups "well before" the limit
    assert a["LOST"] > 1.3 * a["LIMIT"]
    assert all(r[1] >= 0.5 for r in a["MSIM"] if r[0] > a["LOST"])


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)                                # rule 8
