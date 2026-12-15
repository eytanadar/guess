"""The 'Homophily and assortative mixing' story: each step sets the graph and state it describes, and the
claims fixed in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-assortativity-story")


def r(a):
    return a.ev("r_now()")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 10
    enter(a, "school")
    assert a.ev("graphNames()[0]") == "school" and a.ev("as_edges()") == a["as_orig"]
    enter(a, "matrix")
    assert a.ev("category_chart()") is not None and r(a) == a["as_r0"]
    enter(a, "age")
    assert a.ev("value_chart()") is not None
    enter(a, "sociable")
    top = max(a.ev("list(g.nodes)"), key=lambda n: n.degree)
    assert top.size > 30                                            # sized by degree
    enter(a, "karate")
    assert a.ev("graphNames()[0]") == "compare" and a["view"].picked == "Karate club" and len(a.ev("g.edges")) == 78
    enter(a, "others")
    assert a["view"].picked == "US airports"
    enter(a, "swaps")
    assert a.ev("graphNames()[0]") == "school" and a["cur"]["k"] == a["as_few"]
    assert r(a) == a["as_at_few"][1:] and a["shuffle"].swaps == a["as_few"]
    enter(a, "shuffled")                                            # carries on from the few swaps
    assert a["cur"]["k"] == a["as_full"] and r(a) == a["as_at_full"][1:]
    assert len(a["shuffle"].trace) == a["as_full"] + 1 and a.ev("shuffle_chart()") is not None
    assert not [e for e in a.ev("list(g.edges)") if e.width > 3]   # flashes cleared once settled
    enter(a, "chance")
    assert a.ev("as_edges()") == a["as_orig"] and a["shuffle"].null == a["as_null"] and a.ev("null_chart()") is not None
    enter(a, "swaps")                                               # scrolling back: from the real school again
    assert a["cur"]["k"] == a["as_few"] and r(a) == a["as_at_few"][1:]
    enter(a, "yours")
    assert a.ev("as_edges()") == a["as_orig"] and a["shuffle"].swaps == 0
    a.press("Shuffle, keeping degrees")                             # the reader's own shuffle…
    a.tick(20)
    assert a.ev("as_edges()") != a["as_orig"]
    enter(a, "school")                                              # …is undone by the next step
    assert a.ev("as_edges()") == a["as_orig"] and not a.s.gui.timers


def test_leaving_a_replay_part_way(a):
    """Rule 10: leave the shuffle part-way for a step on another network; nothing of it carries on there."""
    enter(a, "school")
    a.s.dispatch(story_of(a)._id, "change", "shuffled")
    a.tick(2)
    assert 0 < a["cur"]["k"] < a["as_full"]
    a.s.dispatch(story_of(a)._id, "change", "karate")
    a.tick(30)
    assert a.ev("graphNames()[0]") == "compare" and len(a.ev("g.edges")) == 78 and not a.s.gui.timers
    assert a.ev("assortativity()") == pytest.approx(a["as_cmp"]["Karate club"])
    enter(a, "shuffled")                                            # and the replay starts again, to the end
    assert a["cur"]["k"] == a["as_full"] and r(a) == a["as_at_full"][1:]


def test_claims_match_the_numbers(a):
    n, m, cmp = a["as_n"], a["as_m"], a["as_cmp"]
    r0, few, full = a["as_r0"], a["as_at_few"], a["as_at_full"]
    # school: four grades 9 to 12; most friendships within a grade
    assert a["GRADES"] == [9, 10, 11, 12] and a["as_within"] > m / 2
    # matrix: rows add up to a_i; Q and r as printed; matches the explainer's own grade_r
    e, aa = a["as_e"], a["as_a"]
    assert abs(sum(aa.values()) - 1) < 1e-9 and r0[0] == pytest.approx(a["as_q"] / a["as_qmax"])
    # age: positive, friends of similar age
    assert r0[1] > 0.5
    # sociable: "assortative" by degree, as the explainer labels r > 0.05
    assert r0[2] > 0.05
    # karate: "strongly disassortative"; its two leaders have many friends with few of their own
    assert cmp["Karate club"] < -0.3
    # others: the counts and neutral ones are chosen in code with the explainer's ±0.05; airports are negative
    assert cmp["US airports"] < -0.05 and a["as_most"] == min(cmp, key=cmp.get)
    assert set(a["as_social"]) == {"Karate club", "Dolphins", "Les Misérables"}
    # swaps: "ten swaps change little" (every r falls by less than 0.1, and stays clearly positive)
    for i in (1, 2, 3):
        assert 0 <= r0[i - 1] - few[i] < 0.1 and few[i] > 0.2
    # shuffled: two swaps per edge; all three r "drained away" to about zero
    assert a["as_full"] == 2 * m and all(abs(full[i]) < 0.05 for i in (1, 2, 3))
    # chance: "about zero", and the real school "far above all of them"
    nul = a["as_null"]
    assert len(nul) == 20 and all(abs(x[0]) < 0.2 for x in nul)
    assert a["as_real_nx"] == pytest.approx(r0[0]) and a["as_real_nx"] > max(x[0] for x in nul) + 0.4
    # no source line starts with a whole number and a full stop (rule 8)
    for md in a.markdown().split("\n"):
        word = md.split(" ")[0]
        assert not (word.endswith(".") and word[:-1].isdigit()), md
    # rule 14: no story global is a node name in any network the story loads
    names = {nm for nm in a.s.ns if nm.startswith("as_")}
    for which in ("Karate club", "US airports"):
        a.call(f'load("{which}")')
        assert not names & {nd.name for nd in a.ev("list(g.nodes)")}
