"""Crowds series, batch F: matching markets, trading through intermediaries, exchange networks
(explainers and stories)."""
import itertools
import random

import networkx as nx

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App, _in_data_folder  # noqa: F401


def _status(a):
    """The newest live label: the story's status line, made after the explainer's."""
    lab = [w for w in a.s.gui.widgets.values() if w.kind == "label" and w._id in a.s.gui.bound][-1]
    return a.s.gui.evaluate(a.s.gui.bound[lab._id])


def _story(name, ticks=200):
    """Enter every step in order; each must change the status line. Returns the app and {step: status}."""
    a = App(name)
    out = {}
    for t in [t._state["title"] for t in story_of(a)._children]:
        enter(a, t, ticks)
        out[t] = _status(a)
    assert len(set(out.values())) == len(out), out
    return a, out


def _edge(a, u, v):
    return next(e for e in a.s.graph.edges if {e.node1.name, e.node2.name} == {u, v})


def _click_edge(a, u, v):
    assert a.s.dispatch("graph", "clickEdge", ["e", _edge(a, u, v)._id]) is not False
    assert not a.errors(), a.errors()


# ---- ch10-matching-markets ----------------------------------------------------------------------
def test_matching_hall_constricted_set_and_perfect_matching():
    a = App("ch10-matching-markets")
    ok = a.ev("mk.ok")
    M, (S, N) = a.ev("match_or_constricted(RENTERS, FLATS, mk.ok)")
    assert M is None and len(N) < len(S)
    assert set(N) == {f for r, f in ok if r in S}                  # N(S) really is everything S accepts
    assert "Between them, Ana, Ben and Cleo (red) will accept only Loft and Cabin" in a.markdown()
    assert a.node("Ana").strokecolor == "220,40,40" and a.node("Loft").strokecolor == "240,140,20"
    _click_edge(a, "Cleo", "Studio")
    M, con = a.ev("match_or_constricted(RENTERS, FLATS, mk.ok)")
    assert con is None and len(set(M.values())) == 4 and all((r, f) in a.ev("mk.ok") for r, f in M.items())
    assert "*perfect matching*" in a.markdown() and _edge(a, "Cleo", "Studio").width == 6
    _click_edge(a, "Cleo", "Studio")                                 # and back
    assert "*constricted set*" in a.markdown()
    a.press("Every pair")
    assert len(a.ev("mk.ok")) == 16 and "perfect matching" in a.ev("status()")


def _check_clearing(rounds, vals, flats, renters):
    prices, pref, M, con = rounds[-1]
    assert con is None and len(set(M.values())) == len(renters)
    for r, f in M.items():                                          # everyone gets a favorite at these prices
        pay = [v - p for v, p in zip(vals[r], prices)]
        assert pay[flats.index(f)] == max(pay) >= 0 and (r, f) in pref
    total = sum(vals[r][flats.index(f)] for r, f in M.items())
    best = max(sum(vals[r][i] for r, i in zip(renters, p)) for p in itertools.permutations(range(len(flats))))
    B = nx.Graph()
    B.add_weighted_edges_from((r, f, vals[r][i] + 1) for r in renters for i, f in enumerate(flats))
    nxbest = sum(vals[r][flats.index(f)] for r, f in
                 ((u, v) if u in renters else (v, u) for u, v in nx.max_weight_matching(B, maxcardinality=True)))
    assert total == best == nxbest
    assert min(prices) == 0
    for (p0, _, _, con0), (p1, _, _, _) in zip(rounds, rounds[1:]):  # each round: +1 on N(S), then shift down
        raised = [p0[i] + (f in con0[1]) for i, f in enumerate(flats)]
        assert p1 == [x - min(raised) for x in raised]


def test_matching_prices_clear_the_market_at_the_best_total():
    a = App("ch10-matching-markets")
    flats, renters = a.ev("FLATS"), a.ev("RENTERS")
    for vals in a.ev("VALUES").values():
        _check_clearing(a.ev(f"clear({vals!r})"), vals, flats, renters)
    r = random.Random(3)
    for _ in range(60):
        vals = {p: [r.randint(0, 9) for _ in flats] for p in renters}
        rounds = a.ev(f"clear({vals!r})")
        assert len(rounds) < 200
        _check_clearing(rounds, vals, flats, renters)
    a.tab("Prices")
    assert "round 0" in a.ev("status()") and "a constricted set" in a.markdown()
    a.press("Raise prices once")
    assert "round 1" in a.ev("status()")
    a.press("Run to the end")
    a.tick(40)
    assert "cleared" in a.ev("status()") and "total value is 24, and no assignment of the flats does better than 24" in a.markdown()
    assert a.ev("mk.rounds[-1][0]") == [6, 4, 1, 0]
    assert a.node("Loft").label == "Loft $6"
    a.set("dropdown", "Values", "Varied tastes")
    assert "round 0" in a.ev("status()")
    a.press("Random values")
    a.press("Run to the end")
    a.tick(80)
    assert "the market *clears*" in a.markdown()


def test_matching_story_steps():
    a, st = _story("ch10-matching-markets-story")
    assert "constricted set" in st["pairs"] and "perfect matching" in st["fixed"]
    assert "round 0" in st["values"] and "cleared" in st["clears"] and "Varied" in st["varied"]
    enter(a, "clears")
    assert a.ev("mm_te == mm_be") and a.ev("len(mk.rounds) == len(mm_close)")
    assert a.ev("sum(mm_pv) < sum(mm_pe)")                         # "less to fight over"
    assert a.ev("len(mm_want)") == 4                                # "all 4 renters like the Loft best"
    enter(a, "rounds")
    assert a.ev("mk.rounds[-1][3] is not None")                    # still constricted mid-way
    assert a.ev("len(mm_close[mm_mid][1]) > len(mm_close[0][1])")  # "the preferred-seller graph gains edges"
    enter(a, "values")                                              # scrolling back resets the prices
    assert a.ev("len(mk.rounds)") == 1


# ---- ch11-intermediaries ------------------------------------------------------------------------
def _deviation_payoff(t, edges, bid, ask, mine, trad, sell, buy):
    """What trader t earns posting the prices `mine` ({node: price}) while the others keep theirs: a seller
    sells to t only if t beats every other bid to it (or t is its only trader and bids >= 0); the same for
    buyers with asks. t may not sell more than it buys."""
    got_s = [s for s in sell if (s, t) in edges and mine[s] >= 0 and
             all(mine[s] > bid[s] for u in trad if u != t and (s, u) in edges)]
    got_b = [b for b in buy if (t, b) in edges and mine[b] <= 1 and
             all(mine[b] < ask[b] for u in trad if u != t and (u, b) in edges)]
    if len(got_b) > len(got_s):
        return None
    return sum(mine[b] for b in got_b) - sum(mine[s] for s in got_s)


def _check_no_deviation(a, edges, eq):
    flow, bid, ask = eq
    trad, sell, buy = a.ev("TRAD"), a.ev("SELL"), a.ev("BUY")
    prof = a.ev(f"profits({flow!r}, {bid!r}, {ask!r})")
    # just above or below the others' prices (all in {0, 1/2, 1}), or out of reach (-1, 2): no deal
    sgrid, bgrid = (-1, 0, 0.01, 0.51, 1.01), (2, 1, 0.99, 0.49, -0.01)
    for t in trad:
        mine = [x for x in sell + buy if (x, t) in edges or (t, x) in edges]
        for vals in itertools.product(*[sgrid if x in sell else bgrid for x in mine]):
            got = _deviation_payoff(t, edges, bid, ask, dict(zip(mine, vals)), trad, sell, buy)
            assert got is None or got <= prof[t] + 1e-9, (t, vals, got, prof)


def test_intermediaries_equilibria_and_the_essential_edge_rule():
    a = App("ch11-intermediaries")
    presets = a.ev("PRESETS")
    for name, edges in presets.items():
        eqs = a.ev(f"equilibria({edges!r})")
        assert eqs, name
        for who in a.ev("FOR"):
            _check_no_deviation(a, edges, a.ev(f"chosen({edges!r}, {who!r})"))
    assert a.ev('best_profit(PRESETS["One trader for everyone"], "T1")') == 3
    assert all(a.ev(f'best_profit(PRESETS["Two traders everywhere"], "{t}")') == 0 for t in ("T1", "T2", "T3"))
    r = random.Random(11)
    all_edges = a.ev("ALL")
    for _ in range(30):
        edges = {e for e in all_edges if r.random() < 0.45}
        k = a.ev(f"most({edges!r})")
        G = nx.DiGraph()                                            # independent check of "most": a max flow
        for s, t in (e for e in edges if e[0][0] == "S"):
            G.add_edge("src", s, capacity=1)
            G.add_edge(s, t, capacity=1)
        for t, b in (e for e in edges if e[1][0] == "B"):
            G.add_edge(t, b, capacity=1)
            G.add_edge(b, "dst", capacity=1)
        flow = nx.maximum_flow_value(G, "src", "dst") if "src" in G and "dst" in G else 0
        assert k == flow
        assert all(len(f) == k for f, _, _ in a.ev(f"equilibria({edges!r}, every_route=True)"))   # efficient
        ess = a.ev(f"essential({edges!r})")
        for t in a.ev("TRAD"):
            assert (a.ev(f"best_profit({edges!r}, {t!r})") > 0) == any(t in e for e in ess)
        _check_no_deviation(a, edges, a.ev(f"chosen({edges!r}, 'the traders')"))


def test_intermediaries_controls():
    a = App("ch11-intermediaries")
    assert "T1 1 T2 0 T3 0" in a.ev("status()")
    assert _edge(a, "S1", "T1").color == "230,80,40"                # essential, drawn red
    a.set("dropdown", "Network", "A ring of traders")
    assert "T1 0 T2 0 T3 0" in a.ev("status()")
    _click_edge(a, "S1", "T3")                                      # cut: T1 now has S1 to itself
    assert "your own · 11 edges" in a.ev("status()") and "T1 1 " in a.ev("status()")
    assert "| T1 | 1 | 0 / 1 | S1–T1 |" in a.markdown()
    a.set("dropdown", "Show the equilibrium best for", "the sellers and buyers")
    assert "T1 0 " in a.ev("status()")
    a.press("Simulate")
    assert "We tried 40 random networks. In 40 of them" in a.markdown()


def test_intermediaries_story_steps():
    a, st = _story("ch11-intermediaries-story")
    assert "T1 3" in st["one"] and "T1 0 T2 0" in st["two"] and "T1 1" in st["cut"] and "T1 0" in st["some"]
    two = a.ev("PRESETS['Two traders everywhere']")
    for f, bid, ask in a.ev(f"equilibria({two!r})"):                # "no gap between bid and ask"
        assert all(ask[b] == bid[s] for s, (t, b) in f.items())
    assert all(a.ev(f"best_profit({two!r}, {t!r})") == 0 for t in ("T1", "T2", "T3"))   # "in every equilibrium"
    assert all(x == 0 for x in a.ev("tr_ring_best").values())
    enter(a, "cut")
    flow, bid, ask = a.ev("chosen(tn.edges, tn.best_for)")
    assert bid["S1"] == 0 and flow["S1"][0] == "T1"                # "it bids 0 for S1's unit"
    enter(a, "some")
    flow, bid, ask = a.ev("chosen(tn.edges, tn.best_for)")
    assert ask[flow["S1"][1]] == 0
    assert a.ev("tr_mix_lo") == 1 and a.ev("tr_eff")
    mixed = a.ev("tr_mixed")                                        # "T1 alone links S1 to B1"
    assert [t for s, t in mixed if s == "S1"] == ["T1"] and [t for t, b in mixed if b == "B1"] == ["T1"]


# ---- ch12-network-exchange ----------------------------------------------------------------------
def _independent_balance(G, M, v, tol=1e-3):
    """Stable (every edge's shares add to >= 1) and balanced (each pair: outside option + half the surplus)."""
    partner = {a: b for a, b in M} | {b: a for a, b in M}
    assert all(abs(v[a] + v[b] - 1) < 1e-9 for a, b in M)
    assert all(v[x] == 0 for x in G if x not in partner)
    alt = {x: max([0] + [1 - v[y] for y in G[x] if y != partner.get(x)]) for x in G}
    stable = all(v[a] + v[b] >= 1 - tol for a, b in G.edges())
    balanced = all(abs(v[a] - (alt[a] + (1 - alt[a] - alt[b]) / 2)) < tol for a, b in M)
    return stable, balanced


def test_exchange_balanced_outcomes():
    a = App("ch12-network-exchange")
    expect = {"2-node path": {"A": 1 / 2, "B": 1 / 2},
              "3-node path": {"A": 0, "B": 1, "C": 0},                # this model gives the center exactly 1
              "4-node path": {"A": 1 / 3, "B": 2 / 3, "C": 2 / 3, "D": 1 / 3},
              "5-node path": {"A": 0, "B": 1, "C": 0, "D": 1, "E": 0},
              "Star (a center and 3 leaves)": {"A": 1, "B": 0, "C": 0, "D": 0},
              "Stem (a triangle with a tail)": {"A": 1 / 2, "B": 1 / 2, "C": 3 / 4, "D": 1 / 4}}
    for name in a.ev("list(NETS)"):
        a.set("dropdown", "Network", name)
        assert a.ev("len(ex.hist)") == 1
        a.press("Run")
        a.tick(400)
        G, M, v = a.ev("ex.G"), a.ev("ex.M"), a.ev("ex.v")
        assert len(M) == len(nx.max_weight_matching(G, maxcardinality=True))
        stable, balanced = _independent_balance(G, M, v)
        if name == "Triangle":
            assert not stable and "This outcome is not stable" in a.markdown() and "unstable" in a.ev("status()")
            continue
        assert stable and balanced and "The outcome is now *stable*" in a.markdown(), name
        assert all(abs(v[x] - expect[name][x]) < 1e-3 for x in G), (name, v)
        assert abs(a.node("A").size - (22 + 30 * v["A"])) < 1e-9
    a.set("dropdown", "Network", "4-node path")
    a.press("Bargain once")
    assert "round 1" in a.ev("status()")
    a.press("Even splits")
    assert "round 0" in a.ev("status()")
    a.press("Simulate")
    assert "| 4-node path | A 0.33, B 0.67, C 0.67, D 0.33 | yes |" in a.markdown()
    assert "| Triangle | A 0.00, B 0.50, C 0.50 | no |" in a.markdown()


def test_exchange_story_steps():
    a, st = _story("ch12-network-exchange-story", ticks=400)
    assert "B 1.00" in st["three"] and "B 0.67" in st["four"] and "C 0.00" in st["five"]
    assert "A 1.00" in st["star"] and "C 0.75 D 0.25" in st["stem"] and "unstable" in st["triangle"]
    md = a.markdown()
    assert "B and C get 2/3 each and the ends 1/3" in md and "half of the rest, 3/4 of" in md and "outside option is 1/2" in md
    enter(a, "triangle", 0)
    enter(a, "four", 400)                                           # leaving mid-run for another network
    assert "4-node path" in _status(a) and "B 0.67" in _status(a)
