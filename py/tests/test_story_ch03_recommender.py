"""The 'Recommendations' story: each step lights the people and films it describes, and the claims fixed in
its text hold for the explainer's ratings."""
import re

import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

CYAN, YELLOW, GREEN, ORANGE = "70,200,240", "250,190,40", "60,170,80", "240,140,40"


@pytest.fixture(scope="module")
def a():
    return App("ch03-recommender-story")


def colour(a, name):
    return a.ev(f"NODE[{name!r}].color")


def lit(a, rgb):
    return {n.name for n in a.s.graph.nodes if n.color == rgb}


def strong(a):
    return {frozenset((e.node1.name, e.node2.name)) for e in a.s.graph.edges if e.visible and not e.color.endswith(",35")}


def test_steps_set_their_state(a):
    ev = a.ev
    assert len(story_of(a)._children) == 8
    enter(a, "ratings")
    assert not lit(a, CYAN) and not lit(a, YELLOW) and len(strong(a)) == a["n_ratings"]
    enter(a, "one")
    assert lit(a, CYAN) == {"Cal"} and not lit(a, YELLOW) and not lit(a, GREEN)
    assert strong(a) == {frozenset(("Cal", f)) for f in a["hero_r"]}
    enter(a, "similar")
    assert lit(a, YELLOW) == {q for _s, q in a["hero_near"]} and not lit(a, GREEN)
    enter(a, "recommend")
    assert lit(a, GREEN) == {f for f, _s in a["hero_recs"]}
    enter(a, "thin")
    assert lit(a, CYAN) == {"Sue"} and lit(a, YELLOW) == {a["odd_helper"]} and lit(a, GREEN) == {a["odd_film"]}
    enter(a, "hide")
    hidden = [e for e in a.s.graph.edges if not e.visible]
    assert len(hidden) == 1 and {hidden[0].node1.name, hidden[0].node2.name} == {a["hide_p"], a["hide_f"]}
    assert lit(a, YELLOW) == {q for _s, q in a["hide_near"]} and lit(a, ORANGE) == {a["hide_f"]}
    enter(a, "fifty")
    assert all(e.visible for e in a.s.graph.edges) and len(strong(a)) == 50 and not lit(a, CYAN)
    enter(a, "recommend")                                     # scrolling back from the test brings Cal back
    assert lit(a, CYAN) == {"Cal"} and lit(a, GREEN) == {f for f, _s in a["hero_recs"]}
    enter(a, "yours")
    assert ev("chosen") is None and not lit(a, CYAN) and ev("tests") == {"hit": 0, "miss": 0}
    a.call("click(NODE['Zoe'])")                              # the reader's choice shows in cyan, not near-black
    assert colour(a, "Zoe") == CYAN
    a.call("hide_and_mark()")
    assert sum(ev("tests").values()) == 1 and a["chosen"].color == CYAN
    enter(a, "one")                                           # and leaving puts every edge back
    assert all(e.visible for e in a.s.graph.edges) and ev("tests") == {"hit": 0, "miss": 0}


def test_leaving_a_step_mid_glide():
    """Scrolling on while the similar people are still lighting up stops them: the next step shows only its own."""
    a = App("ch03-recommender-story")
    enter(a, "similar", ticks=1)
    assert 0 < len(lit(a, YELLOW)) < 5
    enter(a, "ratings", ticks=400)
    assert not lit(a, YELLOW) and not lit(a, CYAN)
    enter(a, "recommend", ticks=2)
    enter(a, "thin", ticks=400)
    assert lit(a, CYAN) == {"Sue"} and lit(a, GREEN) == {a["odd_film"]}


def test_the_fifty_are_the_explainers(a):
    a.call("unhide()")
    a["tests"]["hit"], a["tests"]["miss"] = 0, 0
    a.call("many()")
    assert a["tests"]["hit"] == a["fifty_hits"]
    a["tests"]["hit"], a["tests"]["miss"] = 0, 0


def test_claims_match_the_numbers(a):
    ev = a.ev
    R = a["all_r"]
    # ratings: "edges run only between a person and a film"
    assert all(e.node1.kind != e.node2.kind for e in a.s.graph.edges)
    assert a["n_people"] == 28 and a["n_films"] == 24
    # one: every film Cal liked is in Cal's genres, every one disliked is not
    assert a["likes_fit"] and a["dislikes_fit"] and len(a["hero_likes"]) == len(a["hero_dislikes"]) == 4
    # similar: the five are "in order"; "all five share at least one of Cal's two genres"
    sims = [s for s, _q in a["hero_near"]]
    assert sims == sorted(sims, reverse=True) and len(sims) == 5 and len(a["shared_genre"]) == 5
    assert 0 < len(a["same_taste"]) < 5
    # cosine: "people who disagree score below 0"
    assert any(ev(f"similarity(all_r['Cal'], all_r[{q!r}])") < 0 for q in R)
    # recommend: "all comedy films"; "every recommendation is in a genre Cal likes"; the top film's raters
    assert a["recs_fit"] and {ev(f"genre_of({f!r})") for f, _s in a["hero_recs"]} == {"comedy"}
    assert all(a["top_film"] in R[q] for _s, q in a["top_near"])
    # thin: Sue's first recommendation is outside Sue's genres, "the highest possible rating", from "one person",
    # who agrees with Sue "just" a little; Sue's most similar person "hasn't seen it"
    assert ev("genre_of(odd_film)") not in ev("taste_of(odd)") and a["odd_score"] == 2
    assert len(a["odd_near"]) == 1 and a["odd_near"][0][0] < 0.2 and len(a["odd_shared"]) == 1
    assert a["odd_film"] not in R[a["odd_best"][1]] and a["odd_best"][0] > 3 * a["odd_near"][0][0]
    # hide: "only three"; wrong; the two who agree most haven't rated it
    assert len(a["hide_near"]) == 3 and not a["hide_ok"] and a["hide_rating"] > 0 > a["hide_guess"]
    assert all(a["hide_f"] not in a["hide_r"][q] for q in a["hide_top"])
    # fifty: better than guessing "like" or "dislike" every time, "but not by a wide margin"
    like = a["n_likes"] / a["n_ratings"]
    assert max(like, 1 - like) < a["fifty_hits"] / 50 < max(like, 1 - like) + 0.15


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
