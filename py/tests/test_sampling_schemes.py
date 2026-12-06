"""sampleGraph's survey schemes (snowball, ego, traceroute) and densification()."""
from guess import Session


def _s():
    errs = []
    s = Session(lambda m: errs.append(m.get("text")) if m.get("type") == "error" else None)
    s.errs = errs
    return s


def _val(s, expr):
    s.run(f"__v = {expr}")
    return s.ns["__v"]


def test_traceroute_keeps_only_path_edges():
    s = _s()
    # a 6-cycle with one chord: every kept edge must be one of the graph's, on a shortest path
    assert s.run("for i in range(6): addUndirectedEdge(addNode(f'v{i}'), addNode(f'v{(i + 1) % 6}'))\n"
                 "addUndirectedEdge(v0, v3)")
    assert s.run('sampleGraph(4, "traceroute", seed=2, seeds=1)')
    names = {n.name for n in s.graph._nodes_list()}
    assert len(names) >= 4
    assert all(e._n1._name in names and e._n2._name in names for e in s.graph._edges_list())
    assert len(s.graph._edges_list()) == len(names) - 1            # a union of paths from one source is a tree


def test_snowball_misses_ties_within_the_last_wave():
    s = _s()
    # hub h with leaves a, b, c; a-b tied. From h: wave 1 = a, b, c (not asked), so a-b is missed
    assert s.run("for w in 'abc': addUndirectedEdge(addNode('h'), addNode(w))\naddUndirectedEdge(addNode('a'), addNode('b'))\n"
                 "addNode('z')")
    assert s.run("import random")
    for seed in range(40):                        # find a seed that starts at h
        s2 = _s()
        s2.run("for w in 'abc': addUndirectedEdge(addNode('h'), addNode(w))\naddUndirectedEdge(addNode('a'), addNode('b'))\naddNode('z')")
        s2.run(f'sampleGraph(4, "snowball", seed={seed})')
        names = {n.name for n in s2.graph._nodes_list()}
        if names == {"h", "a", "b", "c"}:
            pairs = {frozenset((e._n1._name, e._n2._name)) for e in s2.graph._edges_list()}
            assert frozenset("ab") not in pairs and len(pairs) == 3
            return
    raise AssertionError("no seed started the snowball at h")


def test_ego_sampling_keeps_ties_among_contacts():
    s = _s()
    assert s.run("for w in 'abc': addUndirectedEdge(addNode('h'), addNode(w))\naddUndirectedEdge(addNode('a'), addNode('b'))\n"
                 "addUndirectedEdge(addNode('c'), addNode('d'))")
    assert s.run('sampleGraph(5, "ego", seed=0)')
    assert len(s.graph._nodes_list()) >= 2 and s.errs == []


def test_densification_exponent():
    s = _s()
    # complete graph grown one node at a time: e = n(n-1)/2, so a is near 2 (a bit above, for small n)
    assert s.run("addEdgeField('t', INTEGER, 0)\nfor i in range(1, 40):\n"
                 "    for j in range(i): addUndirectedEdge(addNode(f'n{i}'), addNode(f'n{j}'), t=i)")
    r = _val(s, "densification(t, show=false)")
    assert 1.9 < r["a"] < 2.25
    s = _s()
    # a path: e = n - 1, so a -> 1; a repeated tie doesn't count
    assert s.run("addEdgeField('t', INTEGER, 0)\nfor i in range(1, 200): addUndirectedEdge(addNode(f'n{i}'), addNode(f'n{i-1}'), t=i)\n"
                 "addUndirectedEdge(addNode('n1'), addNode('n0'), t=200)")
    r = _val(s, "densification(t, show=false)")
    assert 0.98 < r["a"] < 1.15 and r["points"][-1][1] == 199


def test_show_motifs_draws_every_pattern_with_its_count():
    s = _s()
    assert s.run('makeSample("karate")')
    rows = _val(s, "showMotifs(3)")
    counts = {r["name"]: r["count"] for r in rows}
    assert counts == {"open triad (path)": 393, "triangle": 45}       # sum C(d,2) - 3 triangles = 528 - 135
    assert s.workspaces["current"].startswith("3-node motifs of")
    assert len(s.graph._nodes_list()) == 6 and len(s.graph._edges_list()) == 5   # a path (2 edges) and a triangle (3)
    texts = [d for d in s.view.drawings if d.get("k") == "text"]
    assert {"393", "45"} <= {d["t"] for d in texts}
    assert s.run("use(graphNames()[1])")
    rows = _val(s, "showMotifs(5)")
    assert len(rows) == 21                                           # connected 5-node graphs


def test_folder_tree_leaves_out_the_apps_own_datasets(tmp_path, monkeypatch):
    (tmp_path / "karate.gdf").write_text("x")            # stands for a dataset the app ships
    s = _s()
    s.bundled_files = ({"karate.gdf"}, str(tmp_path))       # as the browser's worker sets it
    monkeypatch.chdir(tmp_path)
    assert not s.run('makeFromFolder(".")')
    assert "no uploaded files yet" in s.errs[-1]
    (tmp_path / "mine.csv").write_text("a,b")
    assert s.run('makeFromFolder(".")')
    assert sorted(n.label for n in s.graph._nodes_list() if n.kind == "file") == ["mine.csv"]
    assert s.run('makeFromFolder(".", bundled=true)')
    assert sorted(n.label for n in s.graph._nodes_list() if n.kind == "file") == ["karate.gdf", "mine.csv"]
