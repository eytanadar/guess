"""Crowds series, batch c: threshold cascades as a coordination game, collective action and common
knowledge, and information cascades. Each explainer's controls do what its text says, and each story's
quoted numbers hold for the state its steps put on screen."""
import random

import networkx as nx
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


def rounds_to_end(a):
    for _ in range(60):
        if a.ev("step()") is False:
            return


# ---- ch19-threshold-cascades ---------------------------------------------------------------------------
@pytest.fixture
def tcas():
    return App("ch19-threshold-cascades")


def test_payoffs_set_q(tcas):
    tcas.set("slider", "a, payoff", 2)
    tcas.set("slider", "b, payoff", 3)
    assert tcas.ev("q()") == pytest.approx(0.4)


def test_town_cascade_stops_at_the_dense_groups_and_breaks_them_as_b_rises(tcas):
    club, family = set(tcas["TOWN_NAMES"]["club"]), set(tcas["TOWN_NAMES"]["family"])
    left = {}
    for b in (2, 3, 4):
        tcas.set("slider", "b, payoff", b)
        rounds_to_end(tcas)
        left[b] = set(tcas["tc"]["adj"]) - tcas["tc"]["b"]
        if left[b]:
            assert tcas.ev("stuck()") and len(tcas.s.view.hulls) == 1        # the blocking cluster is circled
            assert tcas.ev("densest_share(tc['adj'], set(tc['adj']) - tc['b'])") > 1 - tcas.ev("q()")
    assert left[2] == club | family and left[3] == club and left[4] == set()
    assert "complete cascade" in tcas.markdown()


def test_cascade_stops_exactly_at_a_cluster_denser_than_one_minus_q(tcas):
    tcas.set("dropdown", "Network", "The karate club")
    adj, final, dens = tcas["tc"]["adj"], tcas["final"], tcas["densest_share"]
    rnd = random.Random(0)
    for _ in range(200):
        start = rnd.sample(sorted(adj), rnd.randint(1, 4))
        q = rnd.choice([0.2, 0.25, 1 / 3, 0.4, 0.5])
        rest = set(adj) - final(adj, start, q)
        if rest:
            assert dens(adj, rest) > 1 - q
        # and any cluster of density > 1 - q among non-starters survives
        for clique in nx.find_cliques(nx.Graph([(u, v) for u in adj for v in adj[u]])):
            c = set(clique) - set(start)
            if c and dens(adj, c) > 1 - q:
                assert c <= rest


def test_clicks_choose_the_starters_and_run_matches_rounds(tcas):
    tcas.click("Kim")
    assert tcas["tc"]["start"] == {"Ada", "Jo", "Kim"} and "Kim" in tcas["tc"]["b"]
    tcas.click("Kim")
    assert tcas["tc"]["start"] == {"Ada", "Jo"}
    tcas.press("Run")
    tcas.tick(30)
    assert tcas["tc"]["b"] == tcas.ev("final(tc['adj'], tc['start'], q())")
    assert tcas["tc"]["curve"][-1] == (3, 10)


def test_capacity_sweep_finds_the_known_capacities(tcas):
    tcas.tab("Cascade capacity")
    tcas.press("Simulate")
    tcas.tick(40)
    caps = [tcas.ev(f"capacity({i})") for i in range(4)]
    assert caps == pytest.approx([1 / 2, 1 / 4, 3 / 8, 1 / 6])
    assert tcas.ev("sweep_chart()") is not None and "| line | 0.500 | 0.500 |" in tcas.markdown()


def test_threshold_story():
    a = App("ch19-threshold-cascades-story")
    club, family = set(a["TOWN_NAMES"]["club"]), set(a["TOWN_NAMES"]["family"])
    n = a["ts_n"]
    assert len(story_of(a)._children) == 8
    assert a["ts_rest1"] == club | family and a["ts_q2"] == set(a["ts_adj"]) - club and len(a["ts_q3"]) == n
    dc, df = a["ts_dclub"], a["ts_dfam"]                 # each group holds while its density > 1 - q
    assert df > 1 - 1 / 3 and not df > 1 - 1 / 4 and dc > 1 - 1 / 4 and not dc > 1 - 1 / 5
    assert len(a["ts_klow"]) == 34 and len(a["ts_k"]) < 34 and a["ts_kdens"] > 0.6
    adj = a["ts_adj"]
    assert sum(1 for v in club if adj[v] - club) == 2                                # "only two know anyone outside"
    assert len(adj["Quin"]) == 4 and len(adj["Quin"] - family) == 1                  # "one friend with B among four"
    assert a["ts_first_club"] and a["ts_rounds1"] > 0
    assert a["ts_caps"] == pytest.approx([1 / 2, 1 / 4, 3 / 8, 1 / 6]) and a["ts_rand_above"] < 0.05
    for title, net, size in (("game", "town", 2), ("spread", "town", len(a["ts_q1"])),
                             ("blocked", "town", len(a["ts_q1"])), ("family", "town", len(a["ts_q2"])),
                             ("everyone", "town", n), ("karate", "karate", len(a["ts_k"]))):
        enter(a, title)
        assert a["tc"]["net"] == net and len(a["tc"]["b"]) == size, title
    enter(a, "blocked")
    assert len(a.s.view.hulls) == 1
    enter(a, "capacity")
    assert a.ev("sweep_chart()") is not None


# ---- ch19-collective-action ----------------------------------------------------------------------------
@pytest.fixture
def col():
    return App("ch19-collective-action")


def sure(a):
    return sorted(a.ev("sure_group(graph_now(), K)"))


def test_presets_give_who_can_be_sure(col):
    want = {"A circle of friends": ["Ari", "Bea"], "A circle with one tight group": ["Ari", "Bea", "Cy", "Dot", "Eve"],
            "An organizer who knows everyone": [], "Everyone knows everyone": sorted(col["NAMES"])}
    for label, people in want.items():
        col.set("dropdown", "Network", label)
        assert sure(col) == people, label
    assert len(col.ev("if_public(K)")) == 8
    col.set("dropdown", "Network", "An organizer who knows everyone")
    assert "Nobody can be sure" in col.markdown()


def test_clicking_two_people_toggles_their_edge(col):
    col.click("Cy")
    assert col["ca"]["picked"] == "Cy"
    col.click("Eve")
    assert len(col.s.graph.edges) == 9 and sure(col) == ["Ari", "Bea", "Cy", "Dot", "Eve"]
    col.click("Cy")
    col.click("Eve")
    assert len(col.s.graph.edges) == 8 and sure(col) == ["Ari", "Bea"]


def test_sure_groups_are_cliques_and_never_beat_public_information(col):
    sure_group, if_public = col["sure_group"], col["if_public"]
    rnd = random.Random(3)
    for _ in range(200):
        G = nx.gnp_random_graph(9, rnd.random(), seed=rnd.randrange(10 ** 6))
        k = {v: rnd.randint(1, 9) for v in G}
        s = sure_group(G, k)
        assert s <= if_public(k)
        for v in s:          # each sure person is in a clique of sure people at least as big as their threshold
            assert any(v in c and sum(1 for u in c if u in s) >= k[v] for c in nx.find_cliques(G.subgraph(s)))


def test_simulation_more_acquaintance_more_sure(col):
    col.tab("Simulate")
    col.press("Simulate")
    col.tick(20)
    sims = col["ca"]["sims"]
    assert len(sims) == 10 and all(s <= u for _p, s, u in sims)
    assert sims[0][1] < 1 and sims[-1][1] == sims[-1][2] and sims[-2][1] < sims[-2][2] / 2
    assert col.ev("sim_chart()") is not None


def test_collective_action_story():
    a = App("ch19-collective-action-story")
    assert len(story_of(a)._children) == 8
    s = a["cs_s"]
    assert s[a["CS_ALONE"]] == [] and s[a["CS_CIRCLE"]] == ["Ari", "Bea"] and s[a["CS_ORG"]] == []
    assert s[a["CS_TIGHT"]] == ["Ari", "Bea", "Cy", "Dot", "Eve"] and len(s[a["CS_ALL"]]) == a["cs_pub"] == 8
    K = a["K"]
    assert K["Cy"] == K["Dot"] == K["Eve"] == 3 and K["Bea"] == 2 and K["Hu"] == 5      # quoted thresholds
    near, hi = a["cs_near"], a["cs_hi"]
    assert near[1] < near[2] / 2 and hi[1] == hi[2]
    for title, edges, n_sure in (("people", 0, 0), ("circle", 8, 2), ("cy", 8, 2), ("tight", 9, 5),
                                 ("organizer", 7, 0), ("all", 28, 8)):
        enter(a, title)
        assert len(a.s.graph.edges) == edges and len(sure(a)) == n_sure, title
    enter(a, "cy")
    assert a["ca"]["picked"] == "Cy"


# ---- ch16-information-cascades -------------------------------------------------------------------------
@pytest.fixture
def info():
    return App("ch16-information-cascades")


def test_once_the_lead_is_two_everyone_follows(info):
    rule = info["run_all"]
    for seed in range(300):
        u, _three = info.ev(f"draws({seed})")
        sig, ch = rule(u, 0.7, [list(range(j)) for j in range(20)])
        c = info["cascade_start"](ch)
        if c is None:
            assert all(ch[j] == sig[j] for j in range(20))          # no cascade: choices reveal signals
        else:
            assert len(set(ch[c:])) == 1 and all(ch[j] == sig[j] for j in range(c))


def test_buttons_step_and_run(info):
    info.press("Next person")
    assert len(info["ic"]["choice"]) == 1
    info.press("Run")
    info.tick(30)
    assert len(info["ic"]["choice"]) == 20
    seed = info["ic"]["seed"]
    info.press("New signals")
    assert info["ic"]["seed"] == seed + 1 and info["ic"]["choice"] == []
    info.click("p4")
    assert len(info["ic"]["choice"]) == 5
    info.set("dropdown", "Who sees", "Each sees three earlier people")
    assert len(info.s.graph.edges) == sum(len(t) for t in info["ic"]["three"])


def test_publishing_signals_breaks_a_wrong_cascade(info):
    for seed in range(1, 200):
        info.call(f"new_run({seed})")
        info.call("for _i in range(10): next_person()")
        sig = info.ev("signals(ic['u'], p_sl.value)")
        if info["ic"]["choice"][:3] == [-1, -1, -1] and sum(sig[:10]) > 0:
            break
    assert all(c < 0 for c in info["ic"]["choice"])
    info.press("Publish the signals so far")
    info.call("while next_person(): pass")
    assert info["ic"]["public"] == 10 and all(c > 0 for c in info["ic"]["choice"][10:])
    assert "were published" in info.markdown()


def test_simulated_wrong_cascades_match_the_theory(info):
    info.tab("How often wrong")
    info.press("Simulate")
    info.tick(12)
    for p, wrong, _three in info["ic"]["sweep"]:
        assert wrong == pytest.approx(info.ev(f"wrong_theory({p})"), abs=0.03), p
    assert 0.02 < info.ev("wrong_theory(0.8)") < 0.1                 # "about N runs in a hundred"
    assert info.ev("sweep_chart()") is not None


def test_information_cascades_story():
    a = App("ch16-information-cascades-story")
    N = a["N"]
    assert len(story_of(a)._children) == 7
    assert a["ics_rstart"] >= 4 and a["ics_r_low"] > 0 and a["ics_rc"][-1] > 0
    ws = a["ics_ws"]
    assert ws[:2] == [-1, -1] and a["ics_wc"] == [-1] * N and sum(ws) > 0 and a["ics_wstart"] == 2
    assert a["ics_after"] == N - a["ICS_PUB"] and a["ics_pc"][:a["ICS_PUB"]] == [-1] * a["ICS_PUB"]
    assert a["ics_pub_high"] > a["ICS_PUB"] / 2
    sw = a["ics_sw"]
    assert sw[0.7][1] < sw[0.7][0] and sw[0.9][0] < 0.05
    for title, n, accepts in (("line", 0, 0), ("right", N, a["ics_rc"].count(1)), ("wrong", N, 0),
                              ("publish", N, a["ics_pc"].count(1)), ("three", N, a["ics_t_acc"])):
        enter(a, title)
        assert len(a["ic"]["choice"]) == n and a["ic"]["choice"].count(1) == accepts, title
    assert a["ic"]["mode"] == "three"
