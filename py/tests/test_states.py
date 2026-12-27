from tests.test_gython import Recorder, ev, names, s  # noqa: F401


def test_save_load_and_indexing(s):
    s.run("j = jane; saveState(1999)")
    s.run("bob.jobfunc = 'CEO'; (bob<->alice).freq = 50; remove(jane)")
    s.run("saveState(2000)")
    assert ev(s, "bob[1999].jobfunc") == "Manager"
    assert ev(s, "bob[2000].jobfunc") == "CEO"
    assert names(ev(s, "freq[2000] > freq[1999]")) == ["bob-alice"]
    assert ev(s, "j[2000].jobfunc") is None
    s.run("loadState(1999)")
    assert ev(s, "bob.jobfunc") == "Manager" and "jane" in s.ns
    assert len(s.graph.edges) == 4
    s.run("loadState(2000)")
    assert "jane" not in s.ns and ev(s, "bob.jobfunc") == "CEO"
    assert ev(s, "getStates()") == [1999, 2000]
    s.rec.clear()
    assert not s.run("loadState('nope')")
    assert "no saved state" in s.rec.of("error")[0]["text"]


def test_load_state_keeps_the_saved_order(s):
    first = [n.name for n in s.graph.nodes]
    s.run("saveState('a'); remove([g.nodes[0]])")
    s.run("loadState('a')")
    assert [n.name for n in s.graph.nodes] == first
    edges = [e._id for e in s.graph.edges]
    s.run("remove([g.nodes[1]])")
    s.run("undo()")
    assert [n.name for n in s.graph.nodes] == first and [e._id for e in s.graph.edges] == edges


def test_morph_marks_patch(s):
    s.run("saveState('a'); g.nodes.x = 0; saveState('b'); loadState('a')")
    s.rec.clear()
    s.run("morph('b', 500)")
    patch = s.rec.of("patch")[-1]
    assert patch["morph"]["duration"] == 500
    assert all(n["x"] == 0 for n in patch["nodes"])


def test_ranges(s):
    s.run("addRange(bob, '1,5-10,20'); addRange(alice, '3-6'); addRange(bob<->alice, '7')")
    assert names(ev(s, "Node rcontains 5")) == ["alice", "bob"]
    assert names(ev(s, "Node rcontains (5, 7)")) == ["bob"]
    assert names(ev(s, "Edge roverlaps (4, 8)")) == ["bob-alice"]
    assert names(ev(s, "g rcontained '0-12'")) == ["alice", "bob-alice"]
    assert names(ev(s, "Node rexact '3-6'")) == ["alice"]
    assert names(ev(s, "searchOverlap('19-30')")) == ["bob"]
    assert ev(s, "getRange(bob)") == "1,5-10,20"
    s.run("addNodeField('span', VARCHAR, '')\nbob.span = '2-4'")
    assert names(ev(s, "span rcontains 3")) == ["bob"]



def test_field_find(s):
    assert names(ev(s, "jobfunc.find('Manager')")) == names(ev(s, "jobfunc == 'Manager'"))
    assert names(ev(s, "jobfunc.find('nobody')")) == []
    assert names(ev(s, "freq.find(freq.max)")) == names(ev(s, "freq == freq.max"))


def test_a_field_names_a_state_and_the_session_still_saves(s):
    assert s.run("saveState(freq)\nloadState(freq)\nloadState('freq')")
    assert not s.run("saveState([1])")
    s.save_state_json()                    # used to fail: a Field as the state's key


def test_a_number_and_its_text_name_the_same_state(s):
    assert s.run("saveState(1999)\nsaveState('2000')\nloadState('1999')\nloadState(2000)\nmorph('1999', 0)")
    assert not s.run("loadState('1998')")


def test_hidden_edges_in_a_saved_state_are_not_ties():
    # makeSnapshots and showTime hide edges; tieChange and tergm must not count them
    from guess import Session
    s = Session(lambda m: None)
    assert s.run('makeSample("karate")\naddEdgeField("t", INTEGER, 1)')
    es = s.graph._edges_list()
    for i, e in enumerate(es):
        e.t = 1 + i % 3
    assert s.run("names = makeSnapshots(t, window=2)")      # each tie lasts two steps
    names = s.ns["names"]
    r = s.ns["tieChange"](names[0], names[1])
    assert r is not None
    assert s.run(f"f = tergm('edges', 'edges', {names!r})")
    assert all(abs(v) < 20 for v in s.ns["f"].coef.values())



def _pictures(s, code, cell=1, **kw):
    s.rec.clear()
    s.current_cell = cell
    assert s.run(code, **kw), s.rec.of("error")
    return [m for m in s.rec.of("tiles") if m.get("inline")]


def test_save_state_pictures_only_in_console_cells(s):
    [m] = _pictures(s, 'saveState("a")')
    [tile] = m["tiles"]
    assert tile["code"] == "loadState('a')" and tile["aria"] == "Load state a" and tile["state"] == "a"
    assert "nids" not in tile and m["images"]                     # an image unless asked for live
    assert _pictures(s, 'saveState("b");') == []                  # `;`: no picture
    assert _pictures(s, 'saveState("c")', cell=None) == []        # not a console cell
    s.quiet_next = True                                           # a watched cell's refresh
    assert _pictures(s, 'saveState("d")') == []
    assert _pictures(s, 'def f():\n    saveState("e")\nf()')    # the cell's own function
    assert len(_pictures(s, 'for i in range(30):\n    saveState(i)')) == 12   # capped per cell
    s.ns["inner"] = lambda: s.ns["saveState"]("inside")          # another command saving a state
    assert _pictures(s, 'inner()') == [] and "inside" in s.graph.states


def test_snapshot(s):
    [m] = _pictures(s, 'snapshot()')
    assert "code" not in m["tiles"][0] and "state" not in m["tiles"][0] and m["images"]
    [m] = _pictures(s, 'snapshot(live=true)')
    assert m["tiles"][0]["nids"] and "images" not in m
    [m] = _pictures(s, 'snapshot("x");')                          # the picture is its point: `;` keeps it
    assert m["tiles"][0]["code"] == "loadState('x')" and "x" in s.graph.states
    assert _pictures(s, 'snapshot("y")', cell=None) == [] and "y" in s.graph.states
    [m] = _pictures(s, 'snapshot(view=true)')                    # the page crops it to the view
    assert m["view"] is True and "view" not in _pictures(s, 'snapshot()')[0]
    [m] = _pictures(s, 'snapshot("v", view=true)')               # a name still saves the whole state
    assert m["tiles"][0]["code"] == "loadState('v')" and len(s.graph.states["v"].nodes) == len(s.graph._nodes_list())


def test_markdown_cell_runs_nothing_and_exports_as_comments(s, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _pictures(s, "%md\n# Title\nsome *text* with sel and degree\n\n- a") == []
    assert not s.rec.of("error") and not s.rec.of("out") and not s.rec.of("text")
    assert s.executed[-1].startswith("%md")
    _pictures(s, 'saveHistory("h.py")', cell=2)
    [d] = s.rec.of("download")
    assert "\n# %md\n# # Title\n# some *text* with sel and degree\n#\n# - a\n" in d["text"]
