"""DSL shortcuts: per-element assignment, Values arithmetic, Field.map, edge
unpacking, lookups by name, State, PlayButton and named timers."""
from tests.test_linked_output import _s


def ok(s, code):
    assert s.run(code), s.rec.of("error")


def test_per_element_assignment():
    s = _s()
    ok(s, "g.nodes.width = lambda n: n.degree + 3")
    assert all(n.width == n.degree + 3 for n in s.graph._nodes_list())
    ok(s, "g.nodes.size = 4 + 2 * g.nodes.degree")
    assert all(n.width == n.height == 4 + 2 * n.degree for n in s.graph._nodes_list())
    ok(s, "g.nodes.label = dept")
    assert all(n.label == n.dept for n in s.graph._nodes_list())
    ok(s, "g.nodes.color = dept.map({'dept1': red}, default=grey)")
    assert {n.color for n in s.graph._nodes_list() if n.dept == "dept1"} == {"red"}
    assert {n.color for n in s.graph._nodes_list() if n.dept != "dept1"} == {"grey"}
    ok(s, "few = (dept == 'dept1')\nfew.width = [7] * len(few)")
    assert all(n.width == 7 for n in s.graph._nodes_list() if n.dept == "dept1")
    ok(s, "g.nodes.color = (255, 0, 0)")                      # a tuple is one colour, not one per node
    ok(s, "undo()")


def test_values_are_elementwise():
    s = _s()
    ok(s, "d = g.nodes.degree")
    d = s.ns["d"]
    assert list(d * 2) == [x * 2 for x in d]
    assert list(1 + d) == [1 + x for x in d] and list(d - d) == [0] * len(d)
    assert list(d / 0) == [None] * len(d)
    assert list(d + [99])[-1] == 99                            # + a plain list still appends
    assert list(g_map := d.map(lambda v: v > 3)) == [x > 3 for x in d] and g_map


def test_edges_unpack_and_lookups():
    s = _s()
    ok(s, "e0 = g.edges[0]\na, b = e0")
    e0 = s.ns["e0"]
    assert (s.ns["a"], s.ns["b"]) == (e0.node1, e0.node2) and s.ns["a"] in e0
    ok(s, "q = g.nodes['v1']\nk = edgeBetween('v1', 'v19')\np = pathEdges(['v1', 'v19', 'zz' if False else 'v1'])")
    assert s.ns["q"].name == "v1"
    assert len(s.ns["k"]) == 1 and {n.name for n in s.ns["k"][0]} == {"v1", "v19"}
    assert len(s.ns["p"]) == 2
    assert not s.run("g.nodes['nobody']") and "no node called" in s.rec.of("error")[-1]["text"]
    assert not s.run("edgeBetween('v1', 'nobody')")


def test_state_and_named_timers():
    s = _s()
    ok(s, "sim = State(t=0)\ndef step():\n    sim.t += 1\nstep()\nstep()")
    assert s.ns["sim"].t == 2
    ok(s, "t1 = every(1, step, name='sim')\nt2 = every(1, step, name='sim')")
    assert not s.ns["t1"].running and s.ns["t2"].running
    ok(s, "stopTimers('sim')")
    assert not s.ns["t2"].running


def test_play_button_runs_until_step_says_stop():
    s = _s()
    ok(s, "box = State(n=0)\ndef step():\n    box.n += 1\n    return box.n < 3\n"
          "done = State(yes=False)\np = PlayButton(step, every=0.1, onDone=lambda: setattr(done, 'yes', True))")
    p = s.ns["p"]
    assert p.text == "Run" and not p.playing
    p.toggle()
    assert p.playing and p.text == "Pause"
    timer = p._run["timer"]
    for _ in range(3):
        timer.fn()                                             # the timer firing
    assert s.ns["box"].n == 3 and not p.playing and p.text == "Run" and s.ns["done"].yes
    ok(s, "q = PlayButton(lambda: None, steps=2)")
    q = s.ns["q"]
    q.play()
    q._run["timer"].fn()
    assert q.playing
    q._run["timer"].fn()
    assert not q.playing


def test_a_variable_keeps_its_name_when_a_field_of_that_name_arrives():
    from guess import Session
    from tests.test_gython import Recorder
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    ok(s, "hits = State(show=1)\nhits.update(t=2)")
    from tests.test_linked_output import SAMPLE
    ok(s, f"makeFromGDF({str(SAMPLE)!r})")
    ok(s, "def f():\n    return hits.show + hits.t\nr = f()\nv = g.nodes[0].hits")
    assert s.ns["r"] == 3 and isinstance(s.ns["v"], float)       # the field still works on nodes
    ok(s, "del hits")
    ok(s, "h = hits")
    assert type(s.ns["h"]).__name__ == "Field"                     # and the name comes back


def test_path_edges_follow_the_path_direction_and_get_timer():
    s = _s()
    ok(s, "a = addNode('pa')\nb = addNode('pb')\nc = addNode('pc')\n"
          "ab = addDirectedEdge(a, b)\nba = addDirectedEdge(b, a)\nbc = addEdge(b, c)\nbc2 = addEdge(b, c)\n"
          "p = pathEdges(['pa', 'pb', 'pc'])\nq = pathEdges(['pc', 'pb', 'pa'])")
    ns = s.ns
    assert list(ns["p"]) == [ns["ab"], ns["bc"], ns["bc2"]]          # a -> b only, both parallel b - c
    assert list(ns["q"]) == [ns["bc"], ns["bc2"], ns["ba"]]
    ok(s, "t = every(1, lambda: None, name='w')\nr1 = getTimer('w')\nstopTimers('w')\nr2 = getTimer('w')")
    assert ns["r1"] is ns["t"] and ns["r2"] is None
