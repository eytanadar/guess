"""The 'Eigenvector and Katz centrality' story: each step sets the network, iteration or α it describes,
and the claims fixed in its text hold for the numbers of that step."""
import numpy as np
import pytest

from tests.test_explainers import App
from tests.test_explainer_stories import enter, story_of


@pytest.fixture(scope="module")
def a():
    return App("ch07-eigenvector-katz-story")


def test_steps_set_their_state(a):
    N, D = a["NK"], len(a["DNAMES"])
    assert len(story_of(a)._children) == 10
    enter(a, "degree")
    assert len(a.ev("g.nodes")) == N and a["cur"]["mode"] == "degree" and a["power"].t == 0
    enter(a, "sum")
    assert a["power"].t == 2 and a["power"].start == "all ones"
    assert np.allclose(a["power"].x, a.ev("powered('all ones', 2)"))
    enter(a, "settle")
    assert a["power"].t == a["SETTLE"] and a.ev("power_chart()") is not None
    enter(a, "anywhere")
    assert a["power"].start.startswith("one node") and a["power"].t == a["SETTLE"]
    assert np.allclose(a["power"].x, a.ev("powered('one node', SETTLE)"))
    enter(a, "sum")                                              # scrolling back starts again from ones
    assert a["power"].t == 2 and a["power"].start == "all ones"
    enter(a, "friends")
    assert a["cur"]["mode"] == "eigenvector" and a.node("k31").strokecolor == a.node("k6").strokecolor
    enter(a, "zeros")
    assert len(a.ev("g.nodes")) == D and not a["dpow"].katz and a["dpow"].t == 12
    assert [v for i, v in enumerate(a["DNAMES"]) if a["dpow"].x[i] <= 1e-12] == a["DZ"][-1]
    enter(a, "katz")
    assert a["dpow"].katz and a["dpow"].t == 12
    assert all(x > 0 for x in a["dpow"].x)
    assert {v: float(a["dpow"].x[i]) for i, v in enumerate(a["DNAMES"])} == pytest.approx(a["DKZ"])
    enter(a, "small")
    assert len(a.ev("g.nodes")) == N and a["frac"].value == a["SMALL"] and a["katzs"].sweep is None
    enter(a, "large")
    assert a["frac"].value == a["BIG"] and a["katzs"].sweep is not None
    enter(a, "small")                                            # gliding back down, and the sweep cleared
    assert a["frac"].value == a["SMALL"] and a["katzs"].sweep is None
    enter(a, "yours")
    assert a["frac"].value == 50 and a["cur"]["mode"] == "katz"


def test_claims_match_the_numbers(a):
    ev, DEG, VEC = a.ev, a["DEG"], a["VEC"]
    # degree: "The two leaders stand out"
    d = sorted(DEG, reverse=True)
    assert d[1] > d[2] + 3
    # sum: after one round each score "is just their degree"
    assert np.allclose(ev("powered('all ones', 1)"), DEG / DEG.max())
    # settle: "nearly straight line"; picture "no longer changes" after SETTLE rounds; κ₁ is the top eigenvalue
    assert 0.6 < a["RATE"] < 0.75 and abs(ev("rate('all ones', 5, 15)") - a["RATE"]) < 0.02
    assert a["TEN"] < 0.01 and a["ONES20"] < 0.001
    assert a["KAPPA"] == pytest.approx(max(np.linalg.eigvalsh(a["KA"])))
    # anywhere: member 12 has "only one friend"; "further away" than from ones; same eigenvector
    assert ev("nbrs('k12')") == a["ONE_FIRST"] and len(a["ONE_FIRST"]) == 1
    assert a["ONES20"] < a["ONE20"] < 0.01
    # friends: both have four friends; two of 31's are "among the three best-connected"; 6's others are
    # "not well connected"; 31 scores far above 6
    assert DEG[a["KNAMES"].index("k31")] == DEG[a["KNAMES"].index("k6")] == 4
    assert len(a["IN_TOP3"]) == 2
    others = [DEG[a["KNAMES"].index("k" + v)] for v in ev("nbrs('k6')") if v != "1"]
    assert max(others) <= 4 and "1" in ev("nbrs('k6')")
    assert a["V31"] > 2 * a["V6"] and ev("place(VEC, 'k31')") <= 10 < 20 < ev("place(VEC, 'k6')")
    # zeros: the zeros spread S → P1, Q1 → P2 and stop; P2 "has two links coming in"; the core keeps a score
    assert a["FIRST_ZERO"] == {"S1": 1, "S2": 1, "S3": 1, "P1": 2, "Q1": 2, "P2": 3}
    assert a["DZ"][2] == a["DZ"][-1] and len(a["DIN"]["P2"]) == 2
    assert all(v not in a["DZ"][-1] for v in "ABCDEFGHI")
    # katz: "no node is left at zero"; sources have only β; P2 gets more than P1
    assert not a["KZ"][-1] and a["DKZ"]["S1"] == pytest.approx(0.5, abs=0.01)
    assert a["DKZ"]["P2"] > a["DKZ"]["P1"] > a["DKZ"]["S1"]
    # small: "follows degree closely" and only ties keep the correlation below 1 (Katz never ranks a member
    # above one with more friends); the sixth member is there by degree
    order = ev("[int(DEG[i]) for i in np.argsort(-katz_values(SMALL)[0], kind='stable')]")
    assert order == sorted(order, reverse=True)
    assert a["RS"][0] > a["RS"][1] + 0.1
    # large: "approaches eigenvector centrality"; the new sixth has "fewer friends but better connected ones"
    assert a["RB"][1] > 0.99 and a["RB"][0] < a["RS"][0] - 0.15
    six, nine = (a["KNAMES"].index("k" + v) for v in (a["RS"][2][5], a["RB"][2][5]))
    assert a["RS"][2][5] not in a["RB"][2] and DEG[nine] < DEG[six] and VEC[nine] > VEC[six]
    # the sweep's lines "cross", near the middle
    assert 30 <= a["CROSS"] <= 60
