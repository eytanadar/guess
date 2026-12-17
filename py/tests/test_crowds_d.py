"""ch20-core-periphery, ch21-concurrency, ch21-coalescence and their stories."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App, _in_data_folder  # noqa: F401


def status(a):
    lab = [w for w in a.s.gui.widgets.values() if w.kind == "label"][-1]
    fn = a.s.gui.bound.get(lab._id)
    return a.s.gui.evaluate(fn) if fn is not None else lab._state.get("text")


def steps_change_status(name):
    a = App(name)
    seen = []
    for title in [t._state["title"] for t in story_of(a)._children]:
        enter(a, title)
        seen.append(status(a))
    assert len(set(seen)) == len(seen), seen
    return a


# ---- core and periphery ------------------------------------------------------------------------------------------
def test_core_periphery_search_and_simulation():
    a = App("ch20-core-periphery")
    assert a.ev("len(cp['core'])") == a["K"]
    assert a.ev("all(v.incore == (v.pos in cp['core']) for v in g.nodes)")
    # greedy delivery: the chain ends at the target, is never shorter than the shortest one, and each hop moves closer
    a.set("dropdown", "Search", "periphery → periphery")
    a.press("Send the message")
    a.tick(200)
    path, short = a.ev("cs['path']"), a.ev("cs['short']")
    assert path[-1] == a.ev("cs['dst']") and len(path) >= len(short)
    d = a.ev("[ring_dist(v, cs['dst']) for v in cs['path']]")
    assert all(x > y for x, y in zip(d, d[1:]))
    assert "The message was delivered in" in a.markdown()
    # clicking two people picks the pair
    a.click("v005")
    a.click("v060")
    assert a.ev("(cs['src'], cs['dst'])") == (5, 60)
    a.tab("Simulate")
    a.press("Simulate: every kind of pair")
    a.tick(10)
    rows = a.ev("csim['rows']")
    assert len(rows) == 4
    cc, pc, cpp, pp = (rows[k] for k in a["KINDS"])
    # core targets are reached in fewer hops and more often; greedy wastes more hops into the periphery
    assert cc[0] < cpp[0] and pc[0] < pp[0]
    assert cc[2] > cpp[2] and pc[2] > pp[2]
    assert "Targets in the core are reached in fewer hops" in a.markdown()
    a.set("slider", "Drop-out per hop, %", 0)
    a.press("Simulate: every kind of pair")
    a.tick(10)
    assert all(v[2] == 1 for v in a.ev("csim['rows']").values())
    a.press("New network")
    assert a.ev("cp['seed']") == 2 and len(a.ev("list(g.nodes)")) == a["N"]


def test_core_periphery_story():
    a = steps_change_status("ch20-core-periphery-story")
    assert a.ev("cpx_through") > 0.5                   # "short chains run through the core"
    assert a.ev("cpx_hup") == a.ev("cpx_D[cpx_up[0]][cpx_up[1]]")      # "as few as possible"
    assert a.ev("cpx_hdown") > a.ev("cpx_sdown")
    assert a.ev("cpx_core_better")
    assert a.ev("cpx_kc") > 3 * a.ev("cpx_kp")
    enter(a, "down")
    assert a.ev("cs['path'][-1] == cs['dst']") and a.ev("len(cs['path']) - 1") == a.ev("cpx_hdown")
    assert "Targets in the core are found faster" in a.markdown()


# ---- concurrency -------------------------------------------------------------------------------------------------
def test_concurrency_timing_and_reach():
    a = App("ch21-concurrency")
    # serial timing: no one has two partners at once
    assert a.ev("concurrent_pairs(current()[0])") == 0
    serial = a.ev("len(current()[1])")
    assert serial < a["PEOPLE"]
    # every infection time respects its partnership's window
    assert a.ev("all(current()[0][tuple(sorted((u, v)))][0] <= t < current()[0][tuple(sorted((u, v)))][1] "
                "for v, u in current()[2].items() for t in [current()[1][v]])")
    a.set("dropdown", "Timing", "Overlapping")
    assert a.ev("cn['overlap']") == pytest.approx(0.7)
    assert a.ev("concurrent_pairs(current()[0])") > 0 and a.ev("len(current()[1])") == a["PEOPLE"]
    a.set("slider", "Overlap, %", 30)
    some = a.ev("len(current()[1])")
    assert serial <= some <= a["PEOPLE"]
    # the clock: at time 0 only the first case; at the end, everyone reachable
    a.press("Play the clock")
    assert a.ev("cn['t']") == 0
    a.tick(300)
    assert a.ev("cn['t']") == a.ev("horizon(current()[0])")
    assert a.ev("sum(1 for v in g.nodes if v.color == SICK)") == some
    a.click("p05")
    assert a.ev("cn['first']") == 5
    a.press("Another serial order")
    assert a.ev("cn['order']") == 1
    a.tab("Simulate")
    a.press("Simulate: outbreak size against overlap")
    a.tick(20)
    rows = a.ev("csm['rows']")
    assert len(rows) == 11
    ys = [y for _x, y in rows]
    assert all(x <= y + 1e-9 for x, y in zip(ys, ys[1:]))          # more overlap never reaches fewer people
    assert ys[0] < 0.5 and ys[-1] == 1
    assert "The partnerships never change" in a.markdown()


def test_concurrency_story():
    a = steps_change_status("ch21-concurrency-story")
    assert a.ev("cnx_reach0 < cnx_reach_some < cnx_reach_full == PEOPLE")
    u, v, s, e, t = a.ev("cnx_blocked()")
    assert t >= e and v not in a.ev("cnx_when0")
    enter(a, "forward")
    assert a.ev("cn['t'] == horizon(current()[0])")       # the clock ran to the end
    assert a.ev("sum(1 for v in g.nodes if v.color == SICK)") == a.ev("cnx_reach0")


# ---- coalescence -------------------------------------------------------------------------------------------------
def test_coalescence_trace_and_simulation():
    a = App("ch21-coalescence")
    N = a.ev("wf['N']")
    c = a.ev("lineage_counts(wf['parent'], range(wf['N']))")
    assert c[0] == N and all(x >= y for x, y in zip(c, c[1:])) and c[-1] == 1
    m = a.ev("mrca_time(wf['parent'], range(wf['N']))")
    assert m is not None and a.ev("wf['rows']") == m + 4          # three generations past the ancestor
    assert "common ancestor (gold)" in a.markdown()
    a.press("Trace back")
    assert a.ev("wf['shown']") == 0
    a.tick(100)
    assert a.ev("wf['shown']") == a.ev("wf['rows'] - 1") and a.ev("wf['timer']") is None
    gold = a.ev("[v.name for v in g.nodes if v.color == MRCA_FILL]")
    assert gold and gold[0].startswith(f"g{m:02d}_")
    a.set("dropdown", "Trace", "Two people")
    assert a.ev("len(wf['picked'])") == 2
    assert a.ev("mrca_time(wf['parent'], wf['picked'])") <= m          # two people's ancestor is no older
    a.click(a.ev("nm(0, 3)"))
    assert 3 in a.ev("wf['picked']")
    a.set("slider", "Population size N", 6)
    assert a.ev("wf['N']") == 6 and a.ev("len(list(g.nodes))") == 6 * a.ev("wf['rows']")
    a.tab("Simulate")
    a.press("Simulate: time to the common ancestor")
    a.tick(10)
    rows = a.ev("wsim['rows']")
    ev, two = rows["everyone"], rows["two people"]
    assert len(ev) == len(a["SIZES"])
    for (n, t), (_n, t2) in zip(ev, two):              # near theory, and everyone takes longer than two
        assert 0.6 * 2 * n * (1 - 1 / n) < t < 1.4 * 2 * n * (1 - 1 / n)
        assert 0.6 * n < t2 < 1.4 * n and t > t2
    assert ev[-1][1] > 20 * ev[0][1]
    assert "about half of the wait" in a.markdown()


def test_coalescence_story():
    a = steps_change_status("ch21-coalescence-story")
    assert a.ev("clx_counts[1]") < a.ev("clx_N")
    assert a.ev("clx_m_two <= clx_m_all")
    assert 1.4 < a.ev("clx_ratio_lo") and a.ev("clx_ratio_hi") < 2.6    # "about half the wait"
    assert a.ev("clx_heirs_mid") < a.ev("clx_N") / 2                  # "only ... have any"
    a.set("slider", "Population size N", 8)
    enter(a, "two")                                                   # scrolling back restores the story's population
    assert a.ev("wf['N']") == a.ev("clx_N") and len(a.ev("wf['picked']")) == 2
