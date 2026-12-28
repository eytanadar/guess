"""Ranges as spells (DYNAMIC_PLAN item 16): spellTable, spellDurations, plotSpells,
makeSnapshots over ranges, temporal paths over spells, statsOverTime with any measure,
simulateTERGM(..., ranges=true). R numbers: networkDynamic 0.12.0 and tsna on the same
networks (the ndtv workshop's wheel, with a second spell and node spells added)."""
import itertools
import random

import pytest

from pathlib import Path

from guess import Session
from tests.test_gython import Recorder

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def run(s, code):
    assert s.run(code), s.rec.of("error")


def val(s, expr):
    run(s, f"__v = {expr}")
    return s.ns["__v"]


def wheel():
    """tsna's wheel: v1 -> v2 ... v9 -> v1 from k to 11, v10 -> each from 10 to 12; v1 off in
    [5, 7); a second spell 14-16 on v1 -> v2."""
    s = _s()
    run(s, "for k in range(1, 11):\n    addNode('v%d' % k)")
    for k in range(1, 10):
        run(s, f"addRange(addDirectedEdge(v{k}, v{k % 9 + 1}), ({k}, 11))")
    for k in range(1, 10):
        run(s, f"addRange(addDirectedEdge(v10, v{k}), (10, 12))")
    run(s, "addRange(v1, (0, 5)); addRange(v1, (7, 12))\n"
           "for k in range(2, 11):\n    addRange(eval('v%d' % k), (0, 12))\n"
           "addRange([e for e in g.edges if e.node1 == v1][0], (14, 16))")
    return s


def test_durations_cut_at_the_window_by_hand():
    s = _s()
    run(s, "addNode('a'); addNode('b'); addNode('c')\n"
           "ab = addEdge(a, b); addRange(ab, (0, 3)); addRange(ab, (5, 9))\nbc = addEdge(b, c); addRange(bc, (2, 10))")
    w = "start=1, end=8, show=false"
    assert val(s, f"spellDurations('spells', {w})") == [2, 3, 6]
    assert val(s, f"spellDurations('edges', {w})") == [5, 6] and val(s, "ab.edge_duration") == 5
    assert val(s, f"spellDurations('edges', counts=true, {w})") == [2, 1] and val(s, "ab.edge_spells") == 2
    assert val(s, f"spellDurations('ties', {w})") == [5, 11, 6] and val(s, "b.tied_duration") == 11
    assert val(s, f"spellDurations('nodes', {w})") == [7, 7, 7]        # no node ranges: on all the window
    rows = val(s, "spellTable(start=1, end=8)").value
    assert [(r["onset"], r["terminus"], r["onset_censored"], r["terminus_censored"]) for r in rows] == \
        [(1, 3, True, False), (2, 8, False, True), (5, 8, False, True)]
    # the default window: first onset to last terminus; touching it counts as censored
    rows = val(s, "spellTable()").value
    assert [(r["onset"], r["terminus"], r["onset_censored"], r["terminus_censored"]) for r in rows] == \
        [(0, 3, True, False), (2, 10, False, True), (5, 9, False, False)]
    assert not s.run("spellDurations('days')")


def test_wheel_matches_tsna():
    s = wheel()
    w = "start=0, end=16, show=false"
    assert val(s, f"spellDurations('edges', {w})") == [12, 9, 8, 7, 6, 5, 4, 3, 2] + [2] * 9
    assert val(s, f"spellDurations('spells', {w})") == [10, 2, 9, 8, 7, 6, 5, 4, 3, 2] + [2] * 9
    assert sorted(val(s, f"spellDurations('dyads', {w})")) == sorted([2, 2, 12, 2, 9, 2, 8, 2, 7, 2, 6, 2, 5, 2, 4,
                                                                      2, 3, 2])
    assert val(s, f"spellDurations('ties', {w})") == [12, 9, 8, 7, 6, 5, 4, 3, 2, 18]
    assert val(s, f"spellDurations('ties', direction='in', {w})") == [4, 14, 11, 10, 9, 8, 7, 6, 5, 0]
    assert val(s, f"spellDurations('ties', direction='both', {w})") == [16, 23, 19, 17, 15, 13, 11, 9, 7, 18]
    assert val(s, f"spellDurations('nodes', {w})") == [10] + [12] * 9
    assert val(s, f"spellDurations('nodes', counts=true, {w})") == [2] + [1] * 9

    def dist(cmd, field, t0, back=False):
        val(s, cmd)
        out = [val(s, f"v{k}.{field}") for k in range(1, 11)]
        return [None if a is None else (t0 - a if back else a - t0) for a in out]

    inf = None
    assert dist("temporalReach(v1, start=0)", "arrival", 0) == [0, 1, 2, 3, 4, 5, 6, 7, 8, inf]
    assert val(s, "[n.reached_by for n in g.nodes]") == ["", "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", ""]
    assert dist("temporalReach(v1, start=0, stepTime=1)", "arrival", 0) == [0, 2, 3, 4, 5, 6, 7, 8, 9, inf]
    assert dist("temporalReach(v5, backward=true)", "departure", 16, True) == [5, 5, 5, 5, 0, 5, 5, 5, 5, 4]
    assert val(s, "[n.passes_to for n in g.nodes]") == ["v2", "v3", "v4", "v5", "", "v7", "v8", "v9", "v1", "v5"]
    assert dist("temporalReach(v5, backward=true, stepTime=1)", "departure", 16, True) == \
        [9, 8, 7, 6, 0, inf, inf, inf, inf, 5]
    run(s, "temporalCentrality()")
    assert [r + 1 for r in val(s, "[n.temporal_reach for n in g.nodes]")] == [9] * 9 + [10]      # tReach
    run(s, "temporalCentrality(stepTime=1)")
    assert [r + 1 for r in val(s, "[n.temporal_reach for n in g.nodes]")] == [9, 9, 9, 8, 7, 6, 5, 4, 3, 10]
    path = val(s, "temporalPath(v1, v9)")
    assert len(path) == 8 and "leaves 1, arrives 8, takes 7, 8 hops" in path.annotation
    assert not s.run("temporalReach(v1, kind='fastest')") and not s.run("temporalReach(v1, maxWait=2)")

    # network.extract at each time, and over [t, t + 3) by rule
    names = val(s, "makeSnapshots(step=1, start=0, end=17)")
    st = s.graph.state_lookup
    assert [len(st(n).shown_edges()) for n in names] == [0, 1, 2, 3, 4, 4, 5, 7, 8, 9, 18, 9, 0, 0, 0, 0, 0]
    assert [len(st(n).shown_nodes()) for n in names] == [10, 10, 10, 10, 10, 9, 9] + [10] * 5 + [0] * 5
    for rule, edges, nodes in (("any", [2, 5, 8, 18, 0, 0], [10, 10, 10, 10, 0, 0]),
                               ("all", [0, 2, 5, 0, 0, 0], [10, 9, 9, 10, 0, 0])):
        names = val(s, f"makeSnapshots(step=3, window=3, rule='{rule}', start=0, end=18)")
        assert [len(st(n).shown_edges()) for n in names] == edges
        assert [len(st(n).shown_nodes()) for n in names] == nodes
    assert not s.run("makeSnapshots(rule='first')")


def test_reach_over_spells_matches_brute_force():
    rng = random.Random(4)
    for trial in range(15):
        s = _s()
        n = 8
        run(s, f"for k in range({n}):\n    addNode('n%d' % k)")
        spells = {}
        for a, b in itertools.combinations(range(n), 2):
            if rng.random() < 0.35:
                on = rng.randrange(0, 10)
                iv = [(on, on + rng.randrange(1, 4))]
                if rng.random() < 0.3:
                    iv.append((iv[0][1] + 1, iv[0][1] + 1 + rng.randrange(1, 3)))
                spells[(a, b)] = iv
                run(s, f"e = addEdge(n{a}, n{b})" + "".join(f"; addRange(e, {p})" for p in iv))
        if not spells:
            continue
        lo = min(p[0] for iv in spells.values() for p in iv)
        hi = max(p[1] for iv in spells.values() for p in iv)
        for step in (0, 1):
            for src in range(n):
                got = {x.name for x in val(s, f"temporalReach(n{src}, stepTime={step})")}
                reached = {src}
                for t in range(lo, hi + 1):            # integer spells: nothing changes between integers
                    if step == 0:
                        grow = True
                        while grow:
                            new = {y for (a, b), iv in spells.items() for x, y in ((a, b), (b, a))
                                   if x in reached and any(p <= t < q for p, q in iv)} - reached
                            grow = bool(new)
                            reached |= new
                    else:
                        reached = reached | {y for (a, b), iv in spells.items() for x, y in ((a, b), (b, a))
                                             if x in reached and any(p <= t and t + 1 <= q for p, q in iv)}
                assert got == {f"n{k}" for k in reached - {src}}, (trial, step, src)


def test_stats_over_time_any_measure():
    s = wheel()
    names = val(s, "makeSnapshots(step=1, start=0, end=13)")
    run(s, "def gtrans():\n    return transitivity(directed=true)")
    rows = val(s, f"statsOverTime(states={names!r}, measures=['nodes', gtrans, 'edges + mutual', "
                  "lambda: {'big': len(g.edges) > 5}, lambda: triadCensus(show=false)], show=false)").value
    assert [r["state"] for r in rows] == names              # every state a row, even with the same counts
    assert [r["edges"] for r in rows] == [0, 1, 2, 3, 4, 4, 5, 7, 8, 9, 18, 9, 0]    # tErgmStats
    assert [r["nodes"] for r in rows] == [10] * 5 + [9, 9] + [10] * 5 + [0]
    assert rows[10]["gtrans"] == 0.5 and rows[3]["gtrans"] == 0 and rows[0]["gtrans"] is None
    assert all(r["mutual"] == 0 for r in rows) and [r["big"] for r in rows][5:8] == [False, False, True]
    assert {k: rows[10][k] for k in ("003", "012", "021D", "021C", "030T")} == \
        {"003": 30, "012": 45, "021D": 27, "021C": 9, "030T": 9}           # sna's triad.census at 10

    assert s.graph.states.get("_statsOverTime_now") is None and len(val(s, "[e for e in g.edges if e.visible]")) == 0
    assert not s.run("statsOverTime(measures='edges + mutual')")          # formulas: over saved states
    assert not s.run("statsOverTime(states=true, measures=3)")


def test_simulate_tergm_writes_spells():
    s = _s()
    run(s, "for k in range(1, 13):\n    addNode('v%d' % k)\naddEdge(v1, v2); addEdge(v3, v4)")
    before = dict(s.graph.ranges)
    val(s, "simulateTERGM(Form(edges) + Persist(edges), coef=[-3, 2], steps=5, seed=1)")
    assert s.graph.ranges == before                               # the default: states only
    tab = val(s, "simulateTERGM(Form(edges) + Persist(edges), coef=[-3, 2], steps=30, monitor=edges, seed=2, "
                 "ranges=true)").value
    st = s.graph.state_lookup
    names = val(s, "makeSnapshots(step=1, start=1, end=31)")
    for k, n in enumerate(names, 1):
        sim = {frozenset((e.node1, e.node2)) for e in st(f"sim{k}").shown_edges()}
        assert {frozenset((e.node1, e.node2)) for e in st(n).shown_edges()} == sim
        assert len(sim) == tab[k - 1]["edges"]
    rows = val(s, "spellTable()").value
    first = {frozenset((r["from"].name, r["to"].name)) for r in rows if r["onset"] == 0}
    assert first == {frozenset(("v1", "v2")), frozenset(("v3", "v4"))}       # the start network, censored
    assert all(r["onset_censored"] == (r["onset"] == 0) and r["terminus_censored"] == (r["terminus"] == 31)
               for r in rows)
    assert val(s, "getRange(v1)") == "0-31"


def test_timeline_charts():
    s = wheel()
    s.rec.clear()
    run(s, "plotSpells()")
    c = s.rec.of("chart")[-1]
    assert c["kind"] == "line" and c["nokey"] and len(c["series"]) == 19 and c["xRange"] == [0, 16]
    assert c["series"][0]["points"] == [[1, 1], [11, 1]] and c["series"][0]["of"][0][0] == "e"
    run(s, "plotSpells('both')")
    assert len(s.rec.of("chart")[-1]["series"]) == 11 + 19
    run(s, "temporalReach(v1, start=0)\nplotTransmission()")
    c = s.rec.of("chart")[-1]
    assert c["title"] == "Transmission timeline" and len(c["series"]) == 9
    assert c["series"][0]["points"] == [[0, 0]] and c["series"][-1]["points"] == [[7, 7], [8, 8]]


def test_tie_change_takes_snapshot_names_as_text():
    s = Session(emit=lambda m: None)
    s.run(f"makeFromGDF({str(DATA / 'sampson.gdf')!r})")
    s.run("for e in g.edges:\n    for k, wave in enumerate([e.like1, e.like2, e.like3]):\n        if wave:\n            addRange(e, (k, k + 1))")
    s.run("makeSnapshots(step=1)")
    for a, b in [(0, 1), ("0", "1")]:
        s.run(f"ch = tieChange({a!r}, {b!r})")
        assert [len(s.ns["ch"][k]) for k in ("formed", "dissolved", "kept")] == [22, 20, 35]


def test_is_active_matches_network_dynamic():
    # R networkDynamic on the same wheel (edge.spells / vertex.spells as in wheel()):
    #   is.active(nd, onset=12, terminus=15, e=1) TRUE; onset=11, terminus=14, e=1 FALSE; at=11, e=1 FALSE;
    #   at=10, e=1:9 all TRUE; onset=3, terminus=9, e=3, rule="all" TRUE; terminus=12 FALSE;
    #   at=6, v=1 FALSE; onset=4, terminus=8, v=1, rule="all" FALSE; rule="any" TRUE
    s = wheel()
    run(s, "e1 = g.edges[0]; e3 = g.edges[2]")
    assert val(s, "[isActive(e1, 12, 15), isActive(e1, 11, 14), isActive(e1, 11)]") == [True, False, False]
    assert val(s, "isActive(g.edges[:9], 10)") == [True] * 9
    assert val(s, "[isActive(e3, 3, 9, rule='all'), isActive(e3, 3, 12, rule='all')]") == [True, False]
    assert val(s, "[isActive(v1, 6), isActive(v1, 4, 8, rule='all'), isActive(v1, 4, 8)]") == [False, False, True]
    run(s, "addNode('loner')")
    assert val(s, "isActive(loner, 100)") is True                     # no ranges: always on
    assert not s.run("isActive(v1, 1, rule='some')")
