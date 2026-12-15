"""The 'Structural and regular equivalence' story: each step sets the node, measure and α it describes,
and the claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-similarity-story")


def node(a, name):
    return a.ev(f'g.getNodeByName("{name}")')


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 9
    st, al = a["state"], a["alpha"]
    enter(a, "org")
    assert node(a, "s0").color == a["JOBCOL"]["head"]
    for step, v, m in (("workmates", "s1", 0), ("heads", "s0", 0), ("pearson", "s0", 2),
                       ("staff", "s1", 3), ("close", "s0", 4)):
        enter(a, step)
        assert (st.node, st.measure, al.value) == (v, a["MEASURES"][m], 0.9)
        assert node(a, v).color == "250,200,40"                          # the chosen node in yellow
    enter(a, "workmates")
    assert node(a, "s2").size == pytest.approx(44) and node(a, "l1").size == pytest.approx(18)
    enter(a, "regular")                                                 # the glide runs to the end
    assert st.measure == a["MEASURES"][3] and al.value == 0.9 and not a.s.gui.timers
    assert node(a, "l0").simnow == pytest.approx(a["sm_e0"]["l0"])      # painted (similarTo) = text (numpy)
    enter(a, "close")
    assert node(a, "l0").simnow == pytest.approx(a["sm_a0"]["l0"])
    enter(a, "roles")
    assert node(a, "s1").color == a["JOBCOL"]["staff"]
    enter(a, "yours")
    assert st.measure == a["MEASURES"][0] and a["sm_pick"].value == a["MEASURES"][0]
    a.s.dispatch(a["sm_pick"]._id, "change", a["MEASURES"][2])          # the reader's choice is used
    assert st.measure == a["MEASURES"][2] and "Pearson" in a.ev("text()")


def test_leaving_the_glide_part_way(a):
    """Rule 10: leave the α glide part-way; it must not carry on moving α under the next step."""
    enter(a, "org")
    a.s.dispatch(story_of(a)._id, "change", "regular")
    a.tick(2)
    assert 0.1 < a["alpha"].value < 0.9
    a.s.dispatch(story_of(a)._id, "change", "heads")
    assert not a.s.gui.timers
    for _ in range(30):                              # a glide left running would walk α back up from 0.2
        a.tick(1)
        assert a["alpha"].value == 0.9
    assert a["alpha"].value == 0.9 and a["state"].measure == a["MEASURES"][0] and not a.s.gui.timers
    assert node(a, "h0").simnow == 0.0


def test_claims_match_the_numbers(a):
    c1, c0, j0, p0 = a["sm_c1"], a["sm_cs0"], a["sm_j0"], a["sm_p0"]
    e0lo, e0, e1, a0, rows = a["sm_e0_lo"], a["sm_e0"], a["sm_e1"], a["sm_a0"], a["sm_rows"]
    cos, pea, even, every = a["MEASURES"][0], a["MEASURES"][2], a["MEASURES"][3], a["MEASURES"][4]
    # org: a tree of 1 + 2 + 4 heads + staff
    assert a["sm_m"] == a["sm_n"] - 1
    # workmates: s2-s4 score 1, vpA next, everyone else 0
    assert all(c1[w] == pytest.approx(1) for w in ("s2", "s3", "s4"))
    assert sorted(c1, key=c1.get)[-4] == "vpA" and all(c1[w] == 0 for w in c1 if w not in ("s2", "s3", "s4", "vpA"))
    # heads: the Director is most like the Sales head; the other VP's heads score 0; Jaccard same order
    assert max(c0, key=c0.get) == "dir" and c0["h0"] == c0["o0"] == 0 < c0["l0"]
    assert max(j0, key=j0.get) == "dir" and j0["h0"] == 0 < j0["l0"] < j0["dir"]
    # pearson: the least similar is a head of the same job (named in code); some scores negative
    assert a["sm_p_low"] in ("h0", "o0") and p0[a["sm_p_low"]] < 0
    # regular: tiny at α 0.1; the Lab head is top at 0.9 with no shared neighbour; own staff score 0
    assert max(e0lo.values()) < 0.01 and max(e0, key=e0.get) == "l0" and c0["l0"] < e0["l0"]
    assert e0["h0"] > 0 and e0["s1"] == pytest.approx(0, abs=1e-12)
    # staff: Lab 1 above 0 (was 0 by cosine); workmates more; vice-directors listed
    assert e1["l1"] > 0 == c1["l1"] and e1["h1"] > 0 and e1["s2"] > e1["l1"] and max(e1, key=e1.get) == "vpA"
    # close: the top five are the Sales head's own neighbours; even-path gave the top one 0; tree agreement
    assert set(a["sm_a_top"]) == set(a["ORG"]["s0"]) and max(a0, key=a0.get) == "vpA"
    assert all(e0[w] == pytest.approx(0, abs=1e-12) for w in a["ORG"]["s0"])
    assert all(a0[f"s{i}"] == pytest.approx(a0["s1"]) for i in (1, 2, 3, 4))
    assert all(a0[w] == pytest.approx(e0[w]) for w in ("l0", "h0", "o0", "dir"))
    # roles: cosine 0 across departments; regular above it; heads above their cosine; both regular agree
    assert rows[cos][1] == 0 and rows[even][1] > 0 and rows[even][0] > rows[cos][0]
    assert rows[even][:2] == pytest.approx(rows[every][:2])
    # the averages match the explainer's own Roles tab
    a["state"].measure = even
    assert f"**{rows[even][0]:.3f}**" in a.ev("roles_text()")
    # no source line starts with a whole number and a full stop (rule 8)
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    # rule 14: no story global is a node name
    assert not {nm for nm in a.s.ns if nm.startswith("sm_")} & set(a["NAMES"])
