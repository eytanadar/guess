"""The 'Web search' story: each step sets the query, the blend and the farm it describes, and the claims fixed
in its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of

NS, BG = "network science", "best guide"


@pytest.fixture(scope="module")
def a():
    return App("ch18-web-search-story")


def shows(a, q, w, k):
    st = a["st"]
    assert st["q"] == q and a["query"].value == q and a["blend"].value == w and st["farm"] == k
    visible = {v.name for v in a.s.graph.nodes if v.visible}
    assert {f"pg_farm{i}" for i in range(k)} <= visible
    assert not any(f"pg_farm{i}" in visible for i in range(k, a["FARM"]))
    assert a.ev("status()").startswith(f"query: {q} · {100 - w}% words, {w}% links · {k} farm pages")


def test_steps_set_their_state(a):
    F = a["FARM"]
    assert len(story_of(a)._children) == 9
    for title, q, w, k, tab in (("match", NS, 0, 0, "Search"), ("words", NS, 0, 0, "Search"),
                                ("links", NS, 100, 0, "Search"), ("blend", NS, 50, 0, "Search"),
                                ("guide", BG, 50, 0, "Search"), ("farm", NS, 50, 1, "Search"),
                                ("whole", NS, 50, F, "Link farm"), ("wins", NS, 100, F, "Link farm"),
                                ("blend", NS, 50, 0, "Search"), ("yours", NS, 50, 0, "Search")):
        enter(a, title, ticks=400)
        shows(a, q, w, k)
        assert a["mode"].tab == tab
    enter(a, "wins", ticks=400)
    assert a["st"]["sweep"] == a["SWEEP"] and a.ev("farm_chart()") is not None
    enter(a, "whole", ticks=400)
    assert a["st"]["sweep"] is None and len(a["st"]["farm_rows"]) == F + 1 and a.ev("farm_chart()") is not None
    enter(a, "blend", ticks=400)
    assert a.ev("scatter_chart()") is not None
    a["blend"].value = 80                                     # the reader's own settings are put back
    a.call("search('rail network')")
    enter(a, "yours", ticks=400)
    shows(a, NS, 50, 0)


def test_leaving_a_step_mid_glide():
    """Scrolling on while the farm is still being built stops it: the next step shows only its own state."""
    a = App("ch18-web-search-story")
    enter(a, "whole", ticks=3)
    assert 0 < a["st"]["farm"] < a["FARM"]
    enter(a, "guide", ticks=400)
    shows(a, BG, 50, 0)
    enter(a, "links", ticks=2)
    enter(a, "farm", ticks=400)
    shows(a, NS, 50, 1)
    a.call("build_farm()")                                    # the explainer's own builder, started in "Your turn"
    a.tick(3)
    enter(a, "match", ticks=400)
    shows(a, NS, 0, 0)
    enter(a, "blend", ticks=400)                              # a step already reached starts no glide of its own,
    enter(a, "whole", ticks=0)                                # so it must stop the one still running
    while a["st"]["farm"] < 1:
        a.tick(1)
    enter(a, "farm", ticks=400)
    shows(a, NS, 50, 1)


def test_the_sweep_is_the_explainers(a):
    a["st"]["farm"] = 0
    a.call("simulate_farm()")
    a.tick(200)
    assert a["st"]["sweep"] == a["SWEEP"]


def test_claims_match_the_numbers(a):
    ev = a.ev
    T0, L0, H = a["TEXT0"], a["LINK0"], a["HALF"]
    # match: "one page made by a spammer"; "at least one of the two words"
    assert sum(1 for t in a["TITLE"].values() if "!!!" in t) == 1 and a["M"] < a["N"]
    # words: the spam page is first by words; the lecture notes are "actually about network science" yet lower
    assert T0[0] == "pg_spam" and T0.index("pg_notes") >= 2 and "network science" in " ".join(a["WORDS"]["pg_notes"])
    # links: "only 1 page, the forum, links to it"; "encyclopedia comes first"; rail map and travel portal 3rd and
    # 4th "above the journal"; "they contain the word network"
    assert a["INTO_SPAM"] == ["pg_forum"]
    assert L0[0] == "pg_wiki" and L0.index("pg_journal") > 3
    assert {L0[2], L0[3]} == {"pg_trains", "pg_tportal"} and all("network" in a["WORDS"][p] for p in L0[2:4])
    # blend: encyclopedia first; spam's words "match better than any other page's", "almost nothing links to it";
    # "alone at the far right, on the bottom"
    assert H[0] == "pg_wiki" and H.index("pg_spam") > 0
    txt = a["TXT"]
    assert txt["pg_spam"] == 1 and max(v for p, v in txt.items() if p != "pg_spam") < 0.6
    assert a["PR0"]["pg_spam"] < 0.2 * a["PR0"]["pg_wiki"]
    # guide: "first by a wide margin"; at half and half the guide is first "but only just"; FLIP is a real flip
    g, h = a["G_TEXT"], a["G_HALF"]
    assert max(g, key=g.get) == "pg_spam" and g["pg_spam"] > 2 * g["pg_sourdough"]
    assert max(h, key=h.get) == "pg_sourdough" and h["pg_sourdough"] - h["pg_spam"] < 0.1
    assert all(ev(f"place('pg_spam', BG, {w} / 100)") == 1 for w in range(0, a["FLIP"], 5)) and 0 < a["FLIP"] <= 50
    # farm: one farm page and the spam page is first; "goes from ... to ..." at least doubles
    assert ev("place('pg_spam', NS, 0.5, 1)") == 1 and a["PR1"]["pg_spam"] > 2 * a["ROWS"][0][1]
    # whole: "the most of any page in this web"; best honest page "still the encyclopedia", its share "has fallen"
    pr10 = a["PR10"]
    assert max(pr10, key=pr10.get) == "pg_spam" and a["H10"][1] == "pg_wiki" and a["H10"][0] < a["ROWS"][0][2]
    assert abs(sum(pr10.values()) - 1) < 1e-9
    # wins: with no farm, the spam page wins only where most weight is on words, and from ALL_K at every blend
    w0 = a["WINS"][0]
    assert w0 == list(range(0, max(w0) + 1, 5)) and max(w0) < 50
    assert len(a["WINS"][1]) > len(w0) and 1 < a["ALL_K"] <= a["FARM"]
    assert all(len(a["WINS"][k]) == 21 for k in range(a["ALL_K"], a["FARM"] + 1))


def test_no_line_reads_as_a_numbered_list(a):
    import re
    assert not re.search(r"^\d+\. ", a.markdown(), re.M)
