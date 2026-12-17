"""Crowds series: Braess's paradox (ch08-braess) and evolutionary games on a network
(ch07-evolutionary-games), with their stories. The controls do what the panels say, the
best-response equilibria match the analytic ones, and the stories' claims hold."""
import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


# ---- Braess --------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def br():
    return App("ch08-braess")


def analytic(n, opened):
    """Average trip at the equilibrium of the continuous model: slow roads n/2 min, fixed ones 30."""
    if not opened or n >= 120:
        return n / 4 + 30                 # split evenly (past 120 cars no one gains from the shortcut)
    return n if n <= 60 else 60           # everyone on the shortcut, then the shortcut and both sides tie at 2 x 30


def test_best_response_finds_the_analytic_equilibrium(br):
    for n in range(4, 161, 2):
        for opened in (False, True):
            cnt = br.ev(f"equilibrium({n}, {opened})")
            assert sum(cnt.values()) == n
            assert br.ev(f"best_move({cnt}, {opened})") is None                # nobody wants to switch
            assert br.ev(f"average({cnt})") == pytest.approx(analytic(n, opened), abs=1.0)   # one car moves a time by 0.5
    assert br.ev("average(equilibrium(48, False))") == 42 and br.ev("average(equilibrium(48, True))") == 48


def test_paradox_range_and_optimum(br):
    for n in (20, 48, 100, 140):
        best = br.ev(f"min(average({{'north': a, 'south': {n} - z - a, 'shortcut': z}}) "
                     f"for z in range({n} + 1) for a in range({n} - z + 1))")
        assert br.ev(f"average(optimum({n}, True))") == pytest.approx(best)                # every split tried
        assert br.ev(f"average(optimum({n}, True))") <= br.ev(f"average(equilibrium({n}, True))") + 1e-9
    br.press("Simulate")
    worse = [n for n, a, b, _ in br["st"].sims if b > a + 1e-9]
    assert worse == list(range(44, 117, 4))           # the continuous model: 40 < n < 120
    assert "from 44 to 116 cars" in br.markdown()


def test_braess_controls():
    a = App("ch08-braess")
    assert a["st"].cnt == {"north": 48, "south": 0, "shortcut": 0} and "Not settled yet" in a.markdown()
    a.press("Run")
    a.tick(60)
    assert a["st"].cnt == {"north": 24, "south": 24, "shortcut": 0} and "so this is an *equilibrium*" in a.markdown()
    a.set("checkbox", "shortcut", True)
    a.press("One switch")
    assert a["st"].cnt["shortcut"] == 1
    assert a.ev("edgeBetween('North', 'South')[0].linestyle") == "flow"     # the switch's new route lights up
    a.press("Run")
    a.tick(80)
    assert a["st"].cnt == {"north": 0, "south": 0, "shortcut": 48}
    md = a.markdown()
    assert "average trip takes 48 min" in md and "the shortcut makes things worse" in md
    assert "could bring the average to 41.25 min" in md
    a.set("checkbox", "shortcut", False)
    assert a["st"].cnt["shortcut"] == 0 and a.ev("edgeBetween('North', 'South')[0].label") == "closed"
    a.set("slider", "cars", 20)
    assert a["st"].cnt["north"] == 20 and "cutting the settled trip from 35 min to 20 min" in a.markdown()


def test_braess_story():
    a = App("ch08-braess-story")
    assert len(story_of(a)._children) == 7
    enter(a, "switching")
    assert a["st"].cnt == a["bp_closed"] == {"north": 24, "south": 24, "shortcut": 0}
    assert a["bp_dev_t"] > a["bp_t1"]["north"] == a["bp_eq1"] == a["bp_opt_closed"]   # equilibrium is also the best
    enter(a, "shortcut")
    assert a["st"].opened and a["st"].cnt == a["bp_opened"] == {"north": 0, "south": 0, "shortcut": 48}
    assert a["bp_eq2"] > a["bp_eq1"] and a["bp_back_t"] > a["bp_eq2"] and a["bp_opt"] < a["bp_eq2"]
    assert a["bp_best"]["shortcut"] > 0
    enter(a, "how many cars")
    assert a["st"].cars == 100 and a["bp_big_open"] > a["bp_big_closed"] and a["st"].sims
    enter(a, "equilibrium")                         # scrolling back closes the shortcut again
    assert not a["st"].opened and a["st"].cnt == a["bp_closed"]


# ---- evolutionary games ------------------------------------------------------------------------------
PD = "Prisoner's dilemma"
LAT, RND = "Lattice", "Random network (same degrees)"


@pytest.fixture(scope="module")
def eg():
    return App("ch07-evolutionary-games")


def share(eg, pop, b, seed=1, game=PD):
    return eg.ev(f"settled_share({pop!r}, {game!r}, {b}, seed={seed})")


def test_lattice_keeps_cooperators_the_mixed_crowd_loses(eg):
    mixed = eg["MIXED"]
    for seed in (1, 2, 3):
        for b in (1.1, 1.3, 1.5):
            assert share(eg, LAT, b, seed) > 0.8
            assert share(eg, mixed, b, seed) == 0
            assert eg.ev(f"mixed_prediction({PD!r}, {b})") == 0
        assert share(eg, LAT, 1.4, seed) > share(eg, RND, 1.4, seed) + 0.3     # the shuffled network keeps fewer
        assert share(eg, LAT, 1.75, seed) < 0.05                               # past the 5/3 of a straight edge


def test_hawk_dove_prediction_is_where_payoffs_tie(eg):
    for b in (1.2, 1.5, 1.8):
        x = eg.ev(f"mixed_prediction('Hawk–dove', {b})")
        R, S, T, P = eg.ev(f"GAMES['Hawk–dove']({b})")
        assert x == pytest.approx(2 - b) and x * R + (1 - x) * S == pytest.approx(x * T + (1 - x) * P)


def test_games_controls():
    a = App("ch07-evolutionary-games")
    assert a["N"] == 900 and len(a.s.graph.edges) == 2 * 29 * 30 + 2 * 29 * 29
    a.press("One round")
    assert a["st"].round == 1 and a["st"].s.mean() < 0.2              # defectors cash in at first
    a.click("p10_10")
    assert "Player p10_10" in a.markdown() and "Its best neighbor" in a.markdown()
    a.press("Run")
    a.tick(60)
    assert a["st"].s.mean() > 0.6
    a.set("dropdown", "Who plays whom", a["MIXED"])
    assert a["st"].round == 0 and not a.ev("list(g.edges)[0].visible")
    a.press("Run")
    a.tick(60)
    assert a["st"].s.mean() == 0
    a.set("slider", "temptation b", 1.6)
    assert a["st"].b == 1.6 and "a defector gets 1.6 from a cooperator" in a.markdown()
    a.press("Simulate")
    assert set(a["st"].sims) == set(a["POPS"]) | {"well-mixed prediction"}
    a.set("dropdown", "Game", "Hawk–dove")
    assert a["st"].sims == [] and "would end at 40% cooperators" in a.markdown()


def test_games_story():
    a = App("ch07-evolutionary-games-story")
    enter(a, "first round")
    assert a["st"].round == 1 and a["st"].s.mean() == pytest.approx(a["eg_lat"][0])
    enter(a, "clusters")
    assert a["st"].round == 40 and a["st"].s.mean() == pytest.approx(a["eg_lat"][-1])
    assert a["eg_lat"][-1] > 0.6 > 0.2 > a["eg_lat_low"]                  # crashes, then grows back
    assert a["eg_edge_c"] > a["eg_edge_d"] and a["eg_limit"] == pytest.approx(5 / 3)
    enter(a, "random")
    assert a["st"].pop == RND and a["st"].s.mean() == pytest.approx(a["eg_rnd"][-1])
    assert a["eg_rnd"][-1] < a["eg_lat"][-1] - 0.3
    enter(a, "mixed")
    assert a["st"].s.mean() == 0 and a["eg_gone"] <= 40
    enter(a, "sweep")
    assert a["st"].b == a["eg_high"] > 5 / 3 and a["st"].s.mean() < 0.05
    assert 1.5 <= a["eg_keep_lat"] < 5 / 3 and a["eg_keep_rnd"] < a["eg_keep_lat"] and a["eg_mix_max"] == 0
    enter(a, "players")                             # scrolling back starts the lattice over
    assert a["st"].pop == LAT and a["st"].round == 0
