"""The 'book index' story: each step morphs to its drawing and picks its word or page, and the claims fixed
in its text hold for the book's words and pages."""
import re

import numpy as np
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

RED, YELLOW = "220,40,40", "250,190,40"


@pytest.fixture(scope="module")
def a():
    return App("ch03-keyword-index-story")


def page(a, i):
    return a.node(f"page{i + 1}")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 6
    enter(a, "index")
    assert a["view"]["layout"] == "index" and a["chosen"] is None
    assert not any(n.color == RED for n in a.s.graph.nodes)
    enter(a, "entry")
    assert a["chosen"].name == "w_photograph" and a.node("w_photograph").color == RED
    pale = sorted(int(n.label) for n in a.s.graph.nodes if n.kind == "page" and n.color == "250,200,180")
    assert pale == a["WORD_PAGES"]
    enter(a, "shared")
    pw = a["PW"]
    assert page(a, pw).color == RED and {j for j in range(a["P"]) if page(a, j).color == YELLOW} == set(a["PW_TOP"])
    assert not any(n.strokecolor == a["PURPLE"] for n in a.s.graph.nodes)     # LSA marks come later
    enter(a, "lsa")
    assert a["view"]["layout"] == "lsa" and a["chosen"] is None
    enter(a, "hidden")
    pl, best = a["PL"], a["PL_BEST"]
    assert a["view"]["layout"] == "lsa" and page(a, pl).color == RED and page(a, best).strokecolor == a["PURPLE"]
    enter(a, "entry")                                                    # scrolling back morphs back
    assert a["view"]["layout"] == "index" and a["chosen"].name == "w_photograph"
    enter(a, "yours")
    assert a["chosen"] is None
    a.click("page5")
    assert a["view"]["pick"] == "page: 5" and page(a, 4).color == RED


def test_claims_match_the_numbers(a):
    ev = a.ev
    P, sw, sl = a["P"], a["SIM_WORDS"], a["SIM_LSA"]
    # entry: none of the first pages
    assert a["WORD_PAGES"][0] > 5
    # shared: the score is the cosine; the highest of any pair
    pw, best = a["PW"], a["PW_BEST"]
    n1, n2 = len(ev(f"words_of({pw})")), len(ev(f"words_of({best})"))
    assert sw[pw, best] == pytest.approx(len(a["PW_SHARED"]) / np.sqrt(n1 * n2))
    off = sw - np.eye(P) * 9
    assert sw[pw, best] == pytest.approx(off.max())
    # lsa: the first pattern is "little more than how many index words a page has"
    assert a["LENGTH_R"] > 0.8
    # lsa: pages from the same part of the story sit together (neighbours in the book are close in the drawing)
    enter(a, "lsa")
    xy = [(page(a, i).x, page(a, i).y) for i in range(P)]
    d = lambda i, j: np.hypot(xy[i][0] - xy[j][0], xy[i][1] - xy[j][1])
    next_to = np.mean([d(i, i + 1) for i in range(P - 1)])
    every = np.mean([d(i, j) for i in range(P) for j in range(i + 1, P)])
    assert next_to < 0.7 * every
    # hidden: Baker Street pages 3 and 6, alike by LSA with one index word in common, linked through others
    pl, lb = a["PL"], a["PL_BEST"]
    assert (pl, lb) == (2, 5) and len(a["PL_SHARED"]) == 1 and sl[pl, lb] > 0.9 and a["PL_RANK"] > 3
    others = [k for k in range(P) if k not in (pl, lb)
              and len(ev(f"shared_words({k}, {pl})")) >= 3 and len(ev(f"shared_words({k}, {lb})")) >= 3]
    assert others


def test_no_line_reads_as_a_numbered_list(a):
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)             # rule 8
