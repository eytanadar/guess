"""voter() and simulateStates() (dynamics.py), checked against the course's
Simulation class (A First Course in Network Science, chapter 7 tutorial)."""
import statistics

from guess import Session
from tests.test_gython import Recorder


def _s(cmd="makeSimpleRandom(20, 50, seed=7)"):
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    assert s.run(cmd), rec.of("error")
    return s


def test_voter_two_nodes():
    s = _s("addEdge(addNode('a'), addNode('b'))")
    s.run("Node.o = ''; a.o = 'A'; b.o = 'B'")
    h = s.ns["voter"]("o", steps=10, show=False)           # sync: the two swap every step
    assert h.steps == 10 and not h.stopped
    h = s.ns["voter"]("o", sync=False, show=False)         # async: the first to move agrees
    assert h.steps == 1 and h.stopped and len(set(h[-1].values())) == 1
    assert s.graph.getNodeByName("a").opinion == h[-1][s.graph.getNodeByName("a")]


def test_voter_matches_course():
    # The course's code on the same graph (makeSimpleRandom(20, 50, seed=7) written out), 4000 runs:
    #   Simulation(G, lambda G: {n: random.choice('ABCD') for n in G}, transition, stop).run(100)
    #   sync: 33.85 +- 0.33 steps to consensus; async (shuffled order): 10.39 +- 0.10
    #   async with unfriending, run(40): 22.94 +- 0.10 edges, 3.32 +- 0.02 components, 2.47 opinions
    s = _s()
    voter = s.ns["voter"]
    sync = [voter(4, seed=r, show=False).steps for r in range(300)]
    assert 30 < statistics.mean(sync) < 38
    asyn = [voter(4, sync=False, seed=r, show=False).steps for r in range(300)]
    assert 9.4 < statistics.mean(asyn) < 11.4
    s.run('saveState("start")')
    edges = []
    for r in range(200):
        s.ns["loadState"]("start")
        voter(4, sync=False, unfriend=True, steps=40, seed=r, show=False)
        edges.append(len(s.graph._edges_list()))
    assert 21.5 < statistics.mean(edges) < 24.5


def test_voter_unfriend_needs_async():
    s = _s()
    assert not s.run("voter(4, unfriend=true)")
    assert "sync=false" in s.rec.of("error")[-1]["text"]


def test_simulate_states():
    s = _s("addEdge(addNode('a'), addNode('b')); addEdge(b, addNode('c'))")
    s.run("Node.start = 0; a.start = 1")
    # sync: the 1 moves one hop per step along the path a-b-c
    h = s.ns["simulateStates"]("start", lambda n, around: max(around + [n.state]), steps=5,
                               stop=lambda st: min(st.values()) == 1, show=False)
    assert [h.counts(t)[1] for t in range(h.steps + 1)] == [1, 2, 3] and h.stopped
    assert s.graph.node_schema["state"].type == "INTEGER"
    # a rule of the node alone, a dict start by name, no stop
    h = s.ns["simulateStates"]({"a": "asleep", "b": "asleep", "c": "asleep"}, lambda n: "awake",
                               steps=3, sync=False, name="mood", show=False)
    assert h.steps == 3 and not h.stopped and h.counts() == {"awake": 3}
    assert s.graph.getNodeByName("c").mood == "awake"
    assert not s.run("simulateStates({'a': 1}, lambda n: 1)")      # b and c have no state
