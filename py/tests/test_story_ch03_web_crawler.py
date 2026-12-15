"""The web-crawler story: each step replays the crawl to its own point (or colours every start page), and
the claims fixed in its text hold for the numbers of that step."""
import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch03-web-crawler-story")


def test_steps_set_their_state(a):
    crawl, cur, N, FULL = a["crawl"], a["cur"], a["N"], a["FULL"]
    assert len(story_of(a)._children) == 8
    enter(a, "web")
    assert crawl.start is None and not crawl.done and cur["mode"] == "web"
    assert a.node("news_0").labelvisible and not a.node("news_3").labelvisible and not a.node("orphan_0").labelvisible
    enter(a, "first")
    assert crawl.start == "news_0" and crawl.done == ["news_0"] and list(crawl.queue) == a["FIRST"]
    enter(a, "peak")
    assert len(crawl.done) == a["PK"] and len(crawl.queue) == a["PQ"] and len(crawl.trace) == a["PK"] + 1
    enter(a, "oldest")                                            # scrolling back replays from the start
    assert len(crawl.done) == a["K2"] and list(crawl.queue) == a["STORE2"]
    enter(a, "done")
    assert len(crawl.done) == FULL and not crawl.queue and crawl.now is None
    assert {v for v in a["G"] if a.node(v).color == a["COL"]["unseen"]} == set(a["MISSED"])
    enter(a, "every")
    assert cur["mode"] == "every" and crawl.start is None and not crawl.done
    assert a.node("archive_0").reach == a["BEST"]
    enter(a, "archive")
    assert crawl.start == "archive_0" and len(crawl.done) == a["A_FOUND"] and not crawl.queue
    a.click("wiki_3")                                             # the reader starts a crawl elsewhere
    enter(a, "oldest")
    assert crawl.start == "news_0" and len(crawl.done) == a["K2"]
    enter(a, "yours")
    assert crawl.start == "news_0" and not crawl.done and list(crawl.queue) == ["news_0"]
    a.call("step()")
    enter(a, "first")                                             # the reader's own step is replayed over
    assert crawl.done == ["news_0"] and list(crawl.queue) == a["FIRST"]


def test_leaving_mid_glide_is_safe(a):
    """A replay still running when the reader moves on must stop, not keep stepping the next step's crawl."""
    enter(a, "done", ticks=3)
    assert len(a["crawl"].done) < a["FULL"]
    enter(a, "every", ticks=50)
    assert a["cur"]["mode"] == "every" and not a["crawl"].done
    enter(a, "archive", ticks=3)
    enter(a, "first", ticks=50)
    assert a["crawl"].start == "news_0" and a["crawl"].done == ["news_0"]
    enter(a, "archive", ticks=3)
    enter(a, "yours", ticks=50)                                   # starts no glide of its own
    assert a["crawl"].start == "news_0" and not a["crawl"].done


def test_claims_match_the_numbers(a):
    G, N, FULL = a["G"], a["N"], a["FULL"]
    DIST, LOG = a["DIST"], a["LOG"]
    homes = a["HOMES"]
    # web: six sites of 18 and an archive; each home links to five of its pages; orphans link out, no links in
    assert sorted(a["SITE_N"].values()) == [8] + [18] * 6
    assert all(G.out_degree(h) == 5 + sum(1 for w in G.successors(h) if G.nodes[w]["site"] != G.nodes[h]["site"])
               for h in homes)
    assert all(G.in_degree(o) == 0 and G.out_degree(o) >= 1 for o in a["ORPHANS"])
    # first: the home page's links are "all new"
    assert len(a["FIRST"]) == G.out_degree("news_0") == 5
    # oldest: breadth-first, "every page one click from the start before any page two clicks away";
    # "All ... pages waiting now are two clicks from the news home page"
    order = [DIST[r["page"]] for r in LOG]
    assert order == sorted(order)
    assert all(DIST[v] == 2 for v in a["STORE2"])
    # peak: "about half" the early links find a new page; "the most it ever will"; later "most links lead to
    # pages already found"; the first link off the news site
    assert 0.4 < a["BEFORE_NEW"] / a["BEFORE_LINKS"] < 0.6
    assert a["PQ"] == max(len(r["queue"]) for r in LOG)
    assert a["AFTER_NEW"] / a["AFTER_LINKS"] < 0.4
    assert G.has_edge(a["FROM"], a["FW"]) and G.nodes[a["FW"]]["site"] != "news"
    # done: the missed pages split into no incoming links, the archive, and pages linked only from unreached ones
    missed = set(a["MISSED"])
    assert len(missed) == N - FULL and set(a["ORPHANS"]) <= set(a["NOLINK"])
    assert all(set(G.predecessors(v)) <= {w for w in G if G.nodes[w]["site"] == "archive"} for v in a["ARCH"])
    assert len(a["ARCH"]) == a["SITE_N"]["archive"]
    assert all(set(G.predecessors(v)) and set(G.predecessors(v)) <= missed for v in a["REST"])
    # every: "every one of the" starts finds at least 90%; "much the same pages"; the orphans find the page
    # itself and the core's reach and, for some, the page they link to, which the core never reaches
    R, best = a["R"], a["BEST"]
    assert a["CORE"] == N and a["WORST"] >= 0.9 * best
    for o in a["ORPHANS"]:
        (w,) = G.successors(o)
        assert R[o] == 1 + FULL + (w not in set(r["page"] for r in LOG))
    # archive: the pages that find the most are the archive's; it finds the news crawl's pages and more
    assert {v for v in R if R[v] == best} == {v for v in G if G.nodes[v]["site"] == "archive"}
    assert {r["page"] for r in LOG} < {r["page"] for r in a["ALOG"]}
    assert a["A_FOUND"] - FULL == a["SITE_N"]["archive"]
    assert all(G.nodes[p]["site"] == "archive" for v in a["ARCH"] for p in G.predecessors(v))
    assert nx.descendants(G, "news_0").isdisjoint(a["ARCH"])


def test_no_line_reads_as_a_numbered_list(a):
    import re
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
