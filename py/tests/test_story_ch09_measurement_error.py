"""The 'Errors in network data' story: each step shows the measurement it describes, and the claims fixed in
its text hold for the numbers of that step."""
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch09-measurement-error-story")


def shown(a):
    """(slider values, measured nodes, measured edges, missed, spurious, unsurveyed, merged) on screen."""
    st = a["st"]
    sl = tuple(a[n].value for n in ("missing_edges", "spurious_edges", "missing_nodes", "merged_pairs"))
    M = st["M"]
    return sl, M.number_of_nodes(), M.number_of_edges(), st["missed"], st["extra"], st["gone"], st["merged"]


def expected(a, m):
    (fn, fp, pn, k), seed = m
    M, missed, extra, _via, gone, merged = a["draw_measurement"](fn, fp, pn, k, seed)
    return (round(fn * 100), round(fp * 100), round(pn * 100), k), M.number_of_nodes(), M.number_of_edges(), \
        missed, extra, gone, merged


def flashing(a):
    return a.ev("[e.name for e in g.edges if e.linestyle == 'flow']")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    for title, m in (("truth", "TRUTH"), ("missed", "MISSED"), ("half", "HALF"), ("spurious", "SPUR"),
                     ("unsurveyed", "GONE"), ("merged", "MERGE"), ("yours", "MISSED"), ("half", "HALF")):
        enter(a, title, ticks=400)
        assert shown(a) == expected(a, a[m]), title
        assert not flashing(a) and not a["st"]["events"]                # the watched ones have settled
        if title == "unsurveyed":                                        # the red rings the text counts
            assert len(a.ev("[nd.name for nd in g.nodes if nd.strokecolor == '230,40,40']")) == a["off"]
    enter(a, "survive", ticks=400)
    assert a["sim"]["rows"] == a["ROWS"]["missed edges"] and not a["sim"]["rates"]   # the sweep ran to the end
    assert shown(a)[1:] == expected(a, a["SWEEP_SHOWN"])[1:] and a.ev("sweep_chart()") is not None
    a.s.run("missing_edges.value = 45; measure(new_seed=True)")         # the reader's own measurement...
    enter(a, "missed", ticks=400)                                        # ...is replaced on entering a step
    assert shown(a) == expected(a, a["MISSED"])


def test_the_sweep_is_the_explainers(a):
    """The story's precomputed rows are what the explainer's 'Simulate' computes."""
    for kind in a["KINDS"]:
        a.s.run(f'sim["kind"] = {kind!r}\nsim["rows"], sim["rates"] = [], [i / 20 for i in range(11)]\n'
                'while sweep_one():\n    pass')
        assert not a.errors()
        assert a["sim"]["rows"] == a["ROWS"][kind]


def test_leaving_mid_glide_is_safe(a):
    """A sweep or a watched measurement still running when the reader scrolls on must stop, not draw over
    the next step's measurement."""
    enter(a, "survive", ticks=2)
    assert a["sim"]["rates"]                                             # still sweeping
    enter(a, "unsurveyed", ticks=400)
    assert shown(a) == expected(a, a["GONE"]) and a["sim"]["rates"]      # stopped, not finished
    enter(a, "merged", ticks=3)
    assert a["st"]["events"]                                             # still watching
    enter(a, "truth", ticks=1)
    assert not flashing(a)
    a.tick(400)
    assert shown(a) == expected(a, a["TRUTH"]) and not flashing(a)


def group(v):
    i = int(v[1:])
    return i // 6 if i < 54 else None                                    # the five hubs belong to no group


def test_claims_match_the_numbers(a):
    ts, r, hubs = a["TS"], a["RES"], a["HUBS"]
    # truth: 59 people, nine groups of six, five hubs who are the best connected
    assert ts["n"] == 59 and len(hubs) == 5 and all(int(v[1:]) >= 54 for v in hubs)
    assert min(a["HUB_K"]) > a["NEXT_K"]
    # missed: mean degree falls "by the same share"; clustering "falls further"; distance "up only a little"
    m = r["missed"]
    assert abs(m["c"] / ts["c"] - (1 - m["missed"] / ts["m"])) < 1e-9
    assert m["C"] / ts["C"] < m["c"] / ts["c"] and m["dist"] < 1.15 * ts["dist"] and m["found"] >= 3
    # half: clustering "about half its true value"; "mostly holds together"; hubs lost "about half" on average;
    # "mostly the wrong people"
    h = r["half"]
    assert 0.4 < h["C"] / ts["C"] < 0.6 and h["giant"] > 0.85 and h["dist"] > ts["dist"]
    kept = a.ev("[draw_measurement(*HALF[0], HALF[1])[0].degree(v) / TRUE.degree(v) for v in HUBS]")
    assert 0.4 < sum(kept) / 5 < 0.6 and h["found"] <= 2
    # spurious: mean degree rises "in proportion"; clustering falls; "most of them join different groups";
    # distance drops; hubs "come through" with 1 or 2 more edges
    s = r["spur"]
    assert abs(s["c"] / ts["c"] - (1 + s["extra"] / ts["m"])) < 1e-9 and s["C"] < ts["C"] and s["dist"] < ts["dist"]
    extra = a.ev("draw_measurement(*SPUR[0], SPUR[1])[2]")
    across = sum(1 for p in extra if len({group(v) for v in p}) == 2 or None in {group(v) for v in p})
    assert across > len(extra) / 2 and s["found"] == 5
    # unsurveyed: mean degree falls but clustering "doesn't"; "breaks up"; hubs lost
    g = r["gone"]
    assert g["c"] < 0.75 * ts["c"] and g["C"] >= ts["C"] and g["giant"] < 0.8 and g["found"] <= 2
    off = a["off"]
    assert off == g["n"] - round(g["giant"] * 59) >= 0
    assert g["missed"] > len(g["gone"])                                   # "loses more than those people"
    # merged: "most measures barely move"; merged nodes "look like hubs", the biggest above any real person
    mg = r["merge"]
    assert abs(mg["c"] / ts["c"] - 1) < 0.1 and abs(mg["C"] / ts["C"] - 1) < 0.1 and abs(mg["dist"] / ts["dist"] - 1) < 0.1
    assert mg["kmax"] > max(a["HUB_K"]) and len(mg["fused"]) >= 2 and mg["found"] <= 3
    # survive: the summary sentences, at 50%
    at = a["AT50"]
    me, sp, ns = at["missed edges"], at["spurious edges"], at["nodes not surveyed"]
    assert abs(me["c"] - 0.5) < 0.05 and abs(ns["c"] - 0.5) < 0.1 and sp["c"] > 1.4         # "in proportion"
    assert me["C"] < 0.8 and sp["C"] < 0.8 and ns["C"] >= 0.95                              # clustering
    assert ns["giant"] == min(x["giant"] for x in at.values()) and ns["hubs"] == min(x["hubs"] for x in at.values())
    assert all(row["giant"] == 1 for _r, row in a["ROWS"]["spurious edges"])                # "never break it"
    # no line of text that Markdown would read as a numbered list (rule 8)
    for t in story_of(a)._children:
        for w in t._children:
            if w.kind == "markdown" and isinstance(w._state.get("text"), str):
                assert not any(ln.split(". ")[0].isdigit() for ln in w._state["text"].splitlines() if ". " in ln)
