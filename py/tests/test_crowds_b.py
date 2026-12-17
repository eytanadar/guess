"""Crowds explainers: the Schelling model, selection and influence, and unpredictable popularity."""
from tests.test_explainer_stories import enter
from tests.test_explainers import App, _in_data_folder  # noqa: F401


# ---- ch04-schelling ---------------------------------------------------------------------------------
def test_schelling_mild_wishes_sort_the_grid():
    a = App("ch04-schelling")
    n = a.ev("len(st.w['kind'])")
    assert a.ev("len(g.nodes)") == n and a.ev("st.t") == 0.35
    mix = a.ev("segregation(st.w)")
    assert 0.4 < mix < 0.6                                          # "a random mix gives about 50%"
    bad = a.ev("len(unhappy(st.w, st.t))")
    assert bad > 0 and f"{bad} people are discontented" in a.markdown()
    assert a.ev("sum(1 for nd in g.nodes if nd.strokecolor == UNHAPPY_LINE)") == bad
    a.press("Run")
    a.tick(1)
    assert a.ev("st.round") == 1 and 0 < a.ev("len(st.moved)") <= a["BATCH"]
    assert a.ev("sum(1 for nd in g.nodes if nd.strokecolor == MOVED_LINE)") == a.ev("len(st.moved)")
    # moved nodes sit at their new cells
    ag, _, new = a.ev("st.moved[0]")
    assert (a.node(f"ag{ag}").x, a.node(f"ag{ag}").y) == a.ev(f"xy({new})")
    a.tick(200)
    assert a.ev("len(unhappy(st.w, st.t))") == 0 and "The grid settled after" in a.markdown()
    seg = a.ev("segregation(st.w)")
    assert seg > mix + 0.15 and seg > 0.35 + 0.3                     # far above what anyone asked for
    assert a.ev("model_chart()") is not None
    # a new threshold redraws the outlines; a new mix moves everyone
    a.set("slider", "share of like neighbors wanted", 0.8)
    assert a.ev("st.t") == 0.8 and a.ev("len(unhappy(st.w, 0.8))") > 0
    a.press("New random mix")
    assert a.ev("st.seed") == 2 and a.ev("st.round") == 0 and a.ev("len(g.nodes)") == n
    a.tab("Simulate")
    a.press("Simulate: sweep t")
    a.tick(20)
    sweep = a.ev("st.sweep")
    assert [t for t, *_ in sweep] == a["SWEEP_T"]
    assert all(s > t + 0.1 for t, s, _, u in sweep if t <= 0.4)      # low thresholds, much more sorted than asked
    assert sweep[-1][1] > sweep[0][1] + 0.3                          # end state rises with t
    assert "| t | like neighbors |" in a.markdown() and a.ev("sweep_chart()") is not None


def test_schelling_story_numbers():
    a = App("ch04-schelling-story")
    enter(a, "mix")
    assert a.ev("st.t") == 0 and a.ev("len(unhappy(st.w, st.t))") == 0
    enter(a, "wish")
    assert a.ev("len(unhappy(st.w, st.t))") == a["sch_bad0"] > 0
    enter(a, "moves")
    assert a.ev("st.round") == 1 and a.ev("len(st.moved)") == a["sch_first"]
    assert a.ev("len(unhappy(st.w, st.t))") == a["sch_bad1"] < a["sch_bad0"]
    enter(a, "settled")
    assert a.ev("st.round") == a["sch_steps"] and a.ev("segregation(st.w)") == a["sch_seg"]
    assert a["sch_seg"] > a["sch_mix"] + 0.15
    enter(a, "milder")
    assert a.ev("st.t") == 0.25 and a["sch_lo_steps"] < a["sch_steps"] and a["sch_lo_seg"] > a["sch_mix"]  # "fewer moves", "more sorted"
    enter(a, "stricter")
    assert a["sch_hi_seg"] >= 0.9 and a.ev("segregation(st.w)") == a["sch_hi_seg"]                       # "close to complete"
    enter(a, "settled")                                              # scrolling back replays the seeded run
    assert a.ev("st.round") == a["sch_steps"] and a.ev("st.t") == 0.35
    enter(a, "sweep")
    assert a.ev("len(st.sweep)") == 8


# ---- ch04-selection-influence ------------------------------------------------------------------------
def test_selection_and_influence_make_friends_alike():
    a = App("ch04-selection-influence")
    assert a.ev("len(g.nodes)") == a["N"] + len(a["FOCI"])
    assert a.ev("sorted(len(f) for f in st.m['foci'])") == [2] * a["N"]
    cross0, chance = a.ev("homophily(st.m)")
    assert abs(cross0 - chance) < 0.15
    a.press("Run")                                                  # selection is on by default
    a.tick(40)
    assert a.ev("st.week") == 40
    cross, chance = a.ev("homophily(st.m)")
    assert cross < chance / 2 and "homophily" in a.ev("homophily_text()")
    # the drawing matches the model: one edge per friendship and membership
    assert a.ev("len(g.edges)") == a.ev("len(st.m['friends']) + sum(len(f) for f in st.m['foci'])")
    assert a.ev("sorted(len(f) for f in st.m['foci'])") == [2] * a["N"]       # two activities each, always
    # closure: the chance of a tie rises with k, as tallied
    a.tab("Closure")
    f, m = a.ev("rates('focal')"), a.ev("rates('member')")
    assert f[0][1] < f[1][1] < f[2][1] and m[0][1] < m[1][1] < m[2][1]
    assert a.ev("closure_chart()") is not None and "chances" in a.ev("closure_text()")
    a.press("Pause")
    # influence alone: people switch, unlike ties fall below chance
    a.set("checkbox", "selection", False)
    a.set("checkbox", "influence", True)
    a.press("Restart")
    a.press("Run")
    a.tick(1)
    a.tick(19)
    assert a.ev("st.week") == 20 and a.ev("(st.sel, st.inf)") == (False, True)
    cross, chance = a.ev("homophily(st.m)")
    assert cross < 0.8 * chance
    a.tab("Simulate")
    a.press("Simulate: the four combinations")
    a.tick(6)
    sims = {n: (c, e) for n, c, e in a.ev("st.sims")}
    assert abs(sims["neither"][0] - sims["neither"][1]) < 0.1
    for mode in ("selection only", "influence only", "both"):        # "either process alone pushes ... below chance"
        assert sims[mode][0] < 0.8 * sims[mode][1], mode


def test_selection_influence_story_numbers():
    a = App("ch04-selection-influence-story")
    enter(a, "town")
    assert a.ev("st.week") == 0 and abs(a["si_c0"] - a["si_e0"]) < 0.15
    enter(a, "week")
    assert a.ev("st.week") == 1 and a["si_made"] and a["si_joined"]
    assert a.ev("sum(1 for e in g.edges if e.color == NEW_FRIEND)") == len(a["si_made"])
    enter(a, "closure")
    assert a.ev("st.week") == a["si_weeks"]
    assert a["si_f0"] < a["si_f1"] < a["si_f2"] and a["si_m_0"] < a["si_m_1"] < a["si_m_2"]   # "more in common, more likely"
    enter(a, "neither")
    assert abs(a["si_cn"] - a["si_en"]) < 0.1                         # "about what chance gives"
    assert a.ev("homophily(st.m)") == (a["si_cn"], a["si_en"])
    enter(a, "selection")
    assert a.ev("(st.sel, st.inf)") == (True, False) and a.ev("homophily(st.m)") == (a["si_cs"], a["si_es"])
    assert a["si_cs"] < a["si_es"] / 2 and a["si_sel_word"] == "less than half"
    enter(a, "influence")
    assert a.ev("(st.sel, st.inf)") == (False, True) and a.ev("homophily(st.m)") == (a["si_ci"], a["si_ei"])
    assert a["si_inf_word"] == "below" and a["si_sw"]
    enter(a, "compare")
    assert [n for n, *_ in a.ev("st.sims")] == [n for n, _, _ in a["MODES"]]
    enter(a, "selection")                                             # back up: same seeded run
    assert a.ev("homophily(st.m)") == (a["si_cs"], a["si_es"])


# ---- ch18-popularity -----------------------------------------------------------------------------------
def test_popularity_copying_makes_hits_unequal_and_unpredictable():
    a = App("ch18-popularity")
    S, W = a["S"], a["W"]
    assert a.ev("len(g.nodes)") == (W + 1) * (S + 1) and a.ev("st.c") == 0.85
    a.press("Run")
    a.tick(40)
    assert a.ev("st.ws['n']") == a["LISTENERS"] and a.ev("st.ws['d'].sum(axis=1).tolist()") == [a["LISTENERS"]] * (W + 1)
    tops = a.ev("[top(st.ws, w, 1)[0] for w in range(W)]")
    assert len(set(tops)) >= 3                                       # different hits in different worlds
    g_copy, u_copy = a.ev("float(np.mean([gini(st.ws['d'][w]) for w in range(W)]))"), a.ev("unpredictability(st.ws)")
    assert a.ev("gini(st.ws['d'][W])") < g_copy                     # the no-copying world is more equal
    assert "| World 1 |" in a.markdown() and a.ev("share_chart()") is not None
    assert sum(1 for i in range(S) if a.node(f"w0s{i}").labelvisible) == 3
    a.set("slider", "copying c", 0.0)
    assert a.ev("st.ws['n']") == 0
    a.press("Run")
    a.tick(40)
    assert a.ev("unpredictability(st.ws)") < u_copy / 3
    assert a.ev("float(np.mean([gini(st.ws['d'][w]) for w in range(W)]))") < g_copy - 0.15
    a.tab("Simulate")
    a.press("Simulate: sweep c")
    a.tick(10)
    sw = a.ev("st.sweep")
    assert len(sw) == len(a["SWEEP_C"]) and sw[-1][1] > sw[0][1] + 0.2 and sw[-1][2] > 5 * sw[0][2]
    a.set("slider", "copying c", 0.9)
    a.tab("Long tail")
    a.press("Draw the long tail")
    c, d0, dc = a.ev("st.tail")
    assert c == 0.9 and d0.sum() == dc.sum() == a["TAIL_LISTENERS"]
    assert a.ev("tail_stats(st.tail[2])[0]") > 5 * a.ev("tail_stats(st.tail[1])[0]")   # copying steepens the head
    assert a.ev("tail_chart()") is not None and "top 10 items" in a.markdown()


def test_popularity_story_numbers():
    a = App("ch18-popularity-story")
    enter(a, "songs")
    assert a.ev("st.ws['n']") == 0
    enter(a, "alone")
    assert a.ev("st.c") == 0 and a.ev("st.ws['d'].tolist()") == a.ev("pop_free['d'].tolist()")
    assert a["pop_free_best"] >= 3 and all(a.ev(f"quality_rank({i})") <= 3 for i in a["pop_free_tops"])  # "near it in appeal"
    enter(a, "early")
    assert a.ev("st.ws['n']") == a["pop_early"] and a.ev("st.ws['d'].tolist()") == a.ev("pop_first['d'].tolist()")
    enter(a, "hits")                                                  # carries on from the early state
    assert a.ev("st.ws['d'].tolist()") == a.ev("pop_copy['d'].tolist()")
    assert a["pop_kept"] >= 3                                         # "early leads tend to last"
    assert a["pop_differ"] >= 3 and a["pop_gc"] > a["pop_g0"] + 0.15
    enter(a, "sweep")
    assert a.ev("len(st.sweep)") == len(a["SWEEP_C"])
    enter(a, "tail")
    assert a["pop_hc"] > 5 * a["pop_h0"] and a["pop_tc"] > 0.2          # "steeply"; "still take" a real share
    enter(a, "alone")                                                 # back up: replays the seeded run
    assert a.ev("st.ws['d'].tolist()") == a.ev("pop_free['d'].tolist()")
