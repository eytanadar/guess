"""The 'Extra edges and edge removal' story: each step grows the network for its own w and v and shows the
step it describes, and the claims fixed in its text hold for the numbers of that network."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch13-growth-variations-story")


def state(a):
    st = a["st"]
    return st.w, st.v, st.k


def test_steps_set_their_state(a):
    end = a["END"]
    assert len(story_of(a)._children) == 9
    for title, want in (("plain", (0, 0, end)), ("extra", (1, 0, a["K_EX"])), ("heavier", (1, 0, end)),
                        ("removal", (0, 0.5, a["K_RM"])), ("steeper", (0, 0.5, end)), ("balance", (0.5, 0.5, end)),
                        ("limit", (0, 1, end))):
        enter(a, title)
        assert a["mode"] == "Grow it" and state(a) == want, title
        assert a["st"].seed == a["SEED0"] and a.ev("grow_chart()") is not None
    enter(a, "extra")                                                   # scrolling back replays to the step ...
    assert state(a) == (1, 0, a["K_EX"])
    last = a["st"].last                                                 # ... and lights its arrivals
    assert last["new"].name == f"nd{a['K_EX'] + 2}" and len(last["extra"]) == 1
    ends = sorted(a["degrees_at"](a["K_EX"] - 1)[a.ev("idx")(x)] for x in last["extra"][0])
    assert ends == sorted(a["ROW_EX"][1:3])
    enter(a, "removal")
    gone = a["st"].last["gone"]
    assert len(gone) == 1 and gone[0].died == a["K_RM"] and gone[0].visible
    enter(a, "sweep")
    assert a["mode"] == "Change the exponent" and a["st"].sweep == a["SWEEP"] and state(a) == (0, 0, end)
    assert a.ev("sweep_alpha_chart()") is not None and a.ev("sweep_ccdf_chart()") is not None
    enter(a, "yours")
    assert a["mode"] == "Grow it" and state(a) == (0, 0, 0) and not a["st"].sweep


def test_leaving_a_step_mid_glide(a):
    """Scrolling on while a step is still replaying must not let the old replay run on the next network."""
    enter(a, "plain")
    a.s.dispatch(story_of(a)._id, "change", "removal")                  # starts replaying to K_RM ...
    a.tick(2)
    enter(a, "limit")                                                   # ... and is left before it gets there
    assert state(a) == (0, 1, a["END"])
    a.tick(50)
    assert state(a) == (0, 1, a["END"]) and not a.errors()


def test_sweep_matches_the_explainers(a):
    enter(a, "plain")
    a.call("run_sweep()")
    a.tick(20)
    assert a["st"].sweep == a["SWEEP"]


def test_claims_match_the_numbers(a):
    P, X, R, B, L = (a[k] for k in "PXRBL")
    # extra: "favour the well-connected nodes"; the example edge has a busy end
    assert a["EX_ENDS"] > 1.4 * a["EX_MEAN"]
    # heavier: more edges, bigger hubs, α = 2.5
    assert X["edges"] > P["edges"] and X["top"][0] > 1.3 * P["top"][0] and a["A_X"] == pytest.approx(2.5)
    # removal: the example touches a node with at least twice the mean; ends busier than the mean overall
    row = a["ROW_RM"]
    assert max(row[1], row[2]) >= 2 * row[3] and a["RM_ENDS"] > 1.3 * a["RM_MEAN"]
    # steeper: smaller hubs, some nodes lose every link, α = 4
    assert R["top"][0] < P["top"][0] and R["zero"] > 0 and a["A_R"] == 4
    assert R["edges"] == P["edges"] - len(R["gone"])
    # balance: α back to 3; "about the same as" the plain network's leader (chosen in code)
    assert a["A_B"] == 3 and (a["B_VS_P"] == "about the same as") == (abs(B["top"][0] - P["top"][0]) <= 0.15 * P["top"][0])
    # limit: "only" a few links for the largest, many isolated, many pieces; no power law
    assert L["top"][0] < R["top"][0] and L["zero"] > 0.2 * 200 and a["L_PIECES"] > L["zero"]
    assert a.ev("alpha_theory(C, 0, 1.0)") is None
    # sweep: fits "rise with v", "fall short of" theory, "by more as the tail steepens"; largest degree falls
    fits = [r["fit"] for r in a["SWEEP"]]
    assert fits == sorted(fits) and all(x > 0 for x in a["SHORT"]) and a["SHORT"] == sorted(a["SHORT"])
    assert a["SWEEP"][0]["kmax"] > a["SWEEP"][-1]["kmax"]
    # rule 8: no line of step text starts with a number and a full stop (Markdown would make it a list)
    text = a.markdown()
    text = "\n".join(text) if isinstance(text, list) else text
    assert not re.search(r"^\s*\d+\.\s", text, re.M)
