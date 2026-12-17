"""Crowds series, batch A: weak ties, structural holes, weak balance (explainers and stories)."""
import itertools

import networkx as nx
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App, _in_data_folder, _tabs  # noqa: F401


def _status(a):
    """The newest live label: the story's status line, made after the explainer's."""
    lab = [w for w in a.s.gui.widgets.values() if w.kind == "label" and w._id in a.s.gui.bound][-1]
    return a.s.gui.evaluate(a.s.gui.bound[lab._id])


def _story_statuses(name):
    a = App(name)
    out = []
    for t in [t._state["title"] for t in story_of(a)._children]:
        enter(a, t)
        out.append(_status(a))
    assert len(set(out)) == len(out), out          # every step changes what the status line shows
    return a


# ---- ch05-weak-balance --------------------------------------------------------------------------
def test_weak_balance_triangles_camps_and_chance():
    a = App("ch05-weak-balance")
    c = a.ev("counts()")
    assert sum(c) == 35 and c[2] == 0 and c[0] > 0                    # three camps: weak but not strong
    assert "rule out strong balance, but weak balance holds" in a.markdown() and "**3** camps" in a.markdown()
    a.press("Find the camps")
    cs = a.ev("camps()")
    assert len(cs) == 3 and a.ev("wb.show_camps")
    signs = a.ev("dict(SIGN)")
    for u, v in itertools.combinations(a.ev("CLUBS"), 2):              # friendly inside, hostile between
        same = any(u in g and v in g for g in cs)
        assert (signs[frozenset((u, v))] > 0) == same
    assert len({a.node(v).color for v in cs[0]} | {a.node(v).color for v in cs[1]}) == 2
    # flip one hostile edge across camps: (|A| - 1) + (|B| - 1) triangles break weak balance
    x, y = cs[0][0], cs[1][0]
    e = a.ev(f"edgeBetween('{x}', '{y}')[0]")
    a.s.dispatch("graph", "clickEdge", ["e", e._id])
    assert not a.errors()
    assert len(a.ev("breaks_weak()")) == len(cs[0]) + len(cs[1]) - 2
    assert a.ev("camps()") is None and "not weakly balanced" in a.markdown()
    # two camps are strongly balanced
    a.set("slider", "camps", 2)
    a.press("Plant camps")
    assert a.ev("counts()")[0] == 0 and "These signs are strongly balanced" in a.markdown()
    # the exact chance matches a direct count over all sign patterns of 5 clubs, and the simulation
    assert a.ev("len(PARTS)") == 877                                    # Bell number B7
    a.press("Simulate: 400 runs at each p")
    sims = a.ev("wb.sims")
    for (p, w), (_, s) in zip(sims["weakly balanced (400 runs)"], sims["strongly balanced (400 runs)"]):
        assert abs(w - a.ev(f"exact({p})")) < 0.08 and abs(s - a.ev(f"exact({p}, most=2)")) < 0.08
        assert s <= w
    assert a.ev("chance_chart()") is not None
    a.press("Random signs")
    assert not a.ev("wb.show_camps")


def test_weak_balance_exact_formula_on_four_clubs():
    a = App("ch05-weak-balance")
    four = ["Owls", "Bears", "Foxes", "Hawks"]
    pairs = list(itertools.combinations(four, 2))
    tris = list(itertools.combinations(four, 3))
    p = 0.3
    weak = 0.0
    for bits in itertools.product((1, -1), repeat=len(pairs)):
        s = {frozenset(pr): b for pr, b in zip(pairs, bits)}
        ok = all(sum(s[frozenset(e)] > 0 for e in itertools.combinations(t, 2)) != 2 for t in tris)
        if ok:
            k = bits.count(1)
            weak += p ** k * (1 - p) ** (len(pairs) - k)
    parts = a.ev(f"list(partitions({four!r}))")
    assert len(parts) == 15
    direct = sum(p ** sum(len(c) * (len(c) - 1) // 2 for c in pt) * (1 - p) ** (6 - sum(len(c) * (len(c) - 1) // 2
                 for c in pt)) for pt in parts)
    assert direct == pytest.approx(weak)


def test_weak_balance_story():
    a = _story_statuses("ch05-weak-balance-story")
    assert a["wbs_c3"][2] == 0 and a["wbs_c3"][0] > 0 and len(a["wbs_camps3"]) == 3
    assert a["wbs_cross_bad"] == a["wbs_expect"]
    assert a["wbs_c2"][0] == 0 and a["wbs_c2"][2] == 0
    assert a["wbs_weak_low"] > 10 * a["wbs_strong_low"]
    enter(a, "cross")
    assert len(a.ev("breaks_weak()")) == a["wbs_cross_bad"]
    enter(a, "camps")
    assert a.ev("wb.show_camps") and len(a.ev("camps()")) == 3


# ---- ch03-structural-holes ------------------------------------------------------------------------
def test_structural_holes_embeddedness_brokers_and_rumors():
    a = App("ch03-structural-holes")
    G = a.ev("G0")
    for u, v in [("A2", "A4"), ("C4", "D1"), ("Kim", "A1")]:
        e = a.ev(f"edgeBetween('{u}', '{v}')[0]")
        a.s.dispatch("graph", "clickEdge", ["e", e._id])
        assert not a.errors()
        k = len(set(G[u]) & set(G[v]))
        md = a.markdown()
        assert f"{u}–{v} has embeddedness **{k}**" in md or f"{v}–{u} has embeddedness **{k}**" in md
    assert len(set(G["C4"]) & set(G["D1"])) == 0
    # the broker: lowest constraint, highest effective size and betweenness; GUESS's own fields agree
    con, eff, bet = nx.constraint(G), nx.effective_size(G), nx.betweenness_centrality(G)
    assert min(con, key=con.get) == "Kim" and max(eff, key=eff.get) == "Kim" and max(bet, key=bet.get) == "Kim"
    assert a.ev("abs(g.getNodeByName('Kim').constraint - CON['Kim']) < 1e-9")
    assert a.ev("abs(g.getNodeByName('A5').effsize - EFF['A5']) < 1e-9")
    a.click("A3")
    md = a.markdown()
    assert "| **A5** | **A3** |" in md and f"| {con['A3']:.2f} |" in md
    a.click("Kim")
    assert "| **A3** | **Kim** |" in a.markdown()
    a.tab("Brokers")
    assert a.ev("scatter_chart()") is not None
    a.press("Remove Kim")
    assert a.ev("nx.number_connected_components(live())") == 3 and "**3** pieces" in a.markdown()
    assert len(a.s.graph.nodes) == len(G) - 1
    a.press("Put Kim back")
    assert len(a.s.graph.nodes) == len(G) and a.ev("hs.removed") is False
    a.tab("Information")
    a.press("Spread a rumor")
    a.tick(40)
    heard = a.ev("hs.rumor['heard']")
    assert len(heard) == len(G) and "By round" in a.markdown()
    a.press("Simulate: 300 rumors")
    sims = a.ev("hs.sims")
    assert min(sims, key=sims.get) == "Kim" and "rank 1 of" in a.markdown()


def test_structural_holes_story():
    a = _story_statuses("ch03-structural-holes-story")
    assert a["shs_bridge_k"] == 0 and a["shs_inside_k"] >= 4 and a["shs_lowest"] and a["shs_pieces"] == 3
    assert a["shs_order"][0] == "Kim"
    enter(a, "gone")
    assert a.ev("hs.removed") and len(a.s.graph.nodes) == len(a["G0"]) - 1
    enter(a, "embedded")                                  # scrolling back brings the broker back
    assert not a.ev("hs.removed") and len(a.s.graph.nodes) == len(a["G0"])


# ---- ch03-weak-ties ---------------------------------------------------------------------------------
def test_weak_ties_closure_rounds_and_chart():
    a = App("ch03-weak-ties")
    assert sorted(a.ev("graphNames()")) == ["closure", "strength", "ties"]
    assert len([e for e in a.s.graph.edges if e.visible]) == a["M0"]
    a.press("Play the rounds")
    a.tick(a["ROUNDS"] + 2)
    assert a.ev("cl.t") == a["ROUNDS"]
    assert len([e for e in a.s.graph.edges if e.visible]) == a.ev("CL_G.number_of_edges()")
    G = a.ev("CL_G")
    assert f"clustering coefficient is **{nx.transitivity(G):.2f}**" in a.markdown()
    # the round's text: new ties, and how many joined people with a friend in common (counted directly)
    before = nx.Graph([(u, v) for u, v, b in G.edges(data="born") if b < a["ROUNDS"]])
    new = [(u, v) for u, v, b in G.edges(data="born") if b == a["ROUNDS"]]
    closing = sum(1 for u, v in new if u in before and v in before and set(before[u]) & set(before[v]))
    assert f"**{len(new)}** new friendships" in a.markdown() and f"**{closing}** of them joined" in a.markdown()
    a.press("Simulate: 20 networks")
    rows = dict(a.ev("closure_rows(cl.sims)"))
    assert rows[0] < rows[1] < rows[2] < rows[4]                  # more common friends, more closing
    for k, p in rows.items():
        assert abs(p - a.ev(f"p_close({k})")) < 0.05 or k == a["KMAX"]
    assert a.ev("closure_chart()") is not None


def test_weak_ties_strong_triadic_closure_and_local_bridges():
    a = App("ch03-weak-ties")
    a.tab("Strong and weak ties")
    T = a.ev("T")
    loc = sorted(tuple(sorted(e)) for e in nx.local_bridges(T, with_span=False))
    assert a.ev("LOCAL") == loc
    for (u, v), s in a.ev("SPAN").items():
        span = dict(((min(x, y), max(x, y)), sp) for x, y, sp in nx.local_bridges(T))[(u, v)]
        assert (s is None and span == float("inf")) or s == span
    assert "| c4–d1 | ∞ (a bridge) |" in a.markdown()
    n_bad = len(a.ev("violations()"))
    assert n_bad > 0 and f"fails **{n_bad}** times" in a.markdown()
    a.press("Weaken local bridges")
    assert a.ev("violations()") and "Every local bridge is already weak" in a.markdown()
    a.press("Fix greedily")
    assert not a.ev("violations()") and "Strong triadic closure now holds everywhere" in a.markdown()
    # the claim: with closure holding, a strong local bridge has an end with no other strong tie
    S = a.ev("STRONG")
    for u, v in loc:
        if S[frozenset((u, v))]:
            assert any(sum(S[frozenset((w, x))] for x in T[w]) == 1 for w in (u, v))
    e = a.ev("edgeBetween('a1', 'b1')[0]")
    a.s.dispatch("graph", "clickEdge", ["e", e._id])
    assert a.ev("STRONG[frozenset(('a1', 'b1'))]") and a.ev("violations()")
    assert a.s.view.drawings                                          # the missing ties drawn dotted
    a.press("All strong")
    assert a.ev("all(STRONG.values())")


def test_weak_ties_overlap_and_removal():
    a = App("ch03-weak-ties")
    a.tab("Tie strength")
    W = a.ev("W")
    rows = a.ev("overlap_rows()")
    assert rows[-1][1] > 3 * rows[0][1]
    u, v = sorted(W.edges())[0]
    nu, nv = set(W[u]) - {v}, set(W[v]) - {u}
    assert a.ev(f"overlap('{u}', '{v}')") == pytest.approx(len(nu & nv) / len(nu | nv))
    a.press("Remove weakest first")
    a.tick(25)
    assert a.ev("st.s") == a["STEPS"] and len(a.s.graph.edges) == 0
    a.press("Remove strongest first")
    assert len(a.s.graph.edges) == W.number_of_edges()                 # starts again from every tie
    a.tick(25)
    weak, strong = a.ev("st.curves['weakest']"), a.ev("st.curves['strongest']")
    assert weak == a.ev("removal_curve('weakest')") and strong == a.ev("removal_curve('strongest')")
    assert all(weak[i][1] < strong[i][1] for i in range(10, 16)) and weak[12][1] < strong[12][1] - 0.3
    assert "half the ties gone" in a.markdown()
    a.press("Restore")
    assert len(a.s.graph.edges) == W.number_of_edges()
    a.press("Simulate: both orders")
    assert a.ev("removal_chart()") is not None


def test_weak_ties_story():
    a = _story_statuses("ch03-weak-ties-story")
    rows = a["wts_rows"]
    assert rows[0] < rows[1] < rows[2] < rows[3]                       # "more friends in common, more closing"
    assert a["wts_closing"] > a["wts_new"] / 2
    assert a["wts_bad_where"] == ["b5", "c1", "c2"] and a["wts_bad_all"] > len(a["wts_bad_bridges"]) > 0
    assert a.ev("SPAN") == {("a1", "b1"): 3, ("a3", "b4"): 3, ("c4", "d1"): None}
    assert a["wts_over"][-1][1] > 3 * a["wts_over"][0][1]
    W = a["W"]
    assert a["wts_between_gone"] > 0.85 * len(a["wts_between"])          # "because those ties were weak"
    k = a["wts_k"]
    assert a["wts_weak"][k][1] < 0.5 < 0.75 < a["wts_strong"][k][1]
    enter(a, "weakest")
    assert a.ev("st.s") == k and len(a.s.graph.edges) == W.number_of_edges() - k * W.number_of_edges() // a["STEPS"]
    enter(a, "rounds")                                                 # back to another network mid-way
    assert a.ev("cl.t") == a["ROUNDS"] and a.ev("view.mode") == "Triadic closure"
    enter(a, "holds")
    assert not a.ev("violations()") and not any(a.ev("STRONG")[frozenset(e)] for e in a["LOCAL"])
