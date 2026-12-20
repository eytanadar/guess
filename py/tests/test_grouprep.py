"""Collapsed groups drawn other ways (grouprep): pies of members, thumbnails, your
own representation; links between groups (groupLinks); names and tidying."""
from pathlib import Path

from guess import persist
from tests.test_small_batch import _s, ev

SAMPLE = str(Path(__file__).resolve().parents[2] / "gdfs" / "sample.gdf")


def karate():
    s = _s()
    assert s.run("makeSample('karate')\nlouvainClusters();\naddNodeField('half', VARCHAR, 'a')\n"
                 "for n in g.nodes:\n    n.half = 'a' if n.degree > 3 else 'b'"), s.rec.of("error")
    return s


def wedges(s, node):
    return [m for m in s.node_record(node).get("gl", {}).get("m", []) if m[0] == "w"]


def test_pie_of_members_one_color_per_value_and_a_legend():
    s = karate()
    assert s.run("ms = collapseBy(louvain_class, show='pie', by=half)"), s.rec.of("error")
    colors = {}
    for m in ev(s, "list(ms)"):
        w = wedges(s, m)
        assert w and abs(sum(x[2] - x[1] for x in w) - 1) < 1e-9
        for x in w:
            colors.setdefault(x[3], 0)
    assert len(colors) <= 2                                   # 'a' and 'b' have one color each, everywhere
    assert s.view.group_legend in s.view.legends
    assert ev(s, "ms[0].style") == "circle"


def test_thumbnail_draws_members_and_their_links():
    s = karate()
    assert s.run("m = collapse(louvain_class == 0, show='thumbnail')"), s.rec.of("error")
    gl = s.node_record(ev(s, "m"))["gl"]
    members = ev(s, "m.members")
    assert gl["f"] == 0 and sum(1 for x in gl["m"] if x[0] == "c") == members
    assert sum(1 for x in gl["m"] if x[0] == "l") > 0
    assert all(0 <= v <= 1 for x in gl["m"] if x[0] == "c" for v in x[1:3])


def test_your_own_representation_saves_and_undoes(tmp_path):
    s = karate()
    code = ("def bars(group, by):\n"
            "    counts = group.count(by).most_common()\n"
            "    top = max(c for _v, c in counts)\n"
            "    w = 0.8 / len(counts)\n"
            "    return [Glyph.rect(0.1 + i * w, 0.9 - 0.8 * c / top, w * 0.8, 0.8 * c / top, 'steelblue')\n"
            "            for i, (_v, c) in enumerate(counts)]\n"
            "groupRepresentation('bars', bars, fill=false)\n"
            "ms = collapseBy(louvain_class)")
    assert s.run(code), s.rec.of("error")
    assert s.run("showGroupsAs('bars', by=half)"), s.rec.of("error")
    m = ev(s, "ms[0]")
    gl = s.node_record(m)["gl"]
    assert gl["f"] == 0 and gl["m"] and all(x[0] == "r" for x in gl["m"])
    assert "bars" in ev(s, "groupRepresentations()")
    # kept in the session file
    data = persist.serialize(s)
    t = _s()
    persist.load(t, data)
    t.group_reps["bars"] = s.group_reps["bars"]
    meta = t.graph._nodes[m._name]
    assert t.node_record(meta)["gl"]["m"] == gl["m"]
    # one undo step back to plain nodes
    assert s.run("undo()") and "gl" not in s.node_record(m)
    # a bad option fails before anything changes
    assert not s.run("showGroupsAs('bars')")


def test_a_representation_that_cant_be_drawn_leaves_the_graph_alone():
    s = karate()
    n = len(s.graph._nodes)
    assert not s.run("collapse(louvain_class == 0, show='pie')")       # no by=
    assert "by=" in s.rec.of("error")[-1]["text"]
    assert len(s.graph._nodes) == n and not ev(s, "[x for x in g.nodes if isGroup(x)]")
    assert not s.run("showGroupsAs('nothing')")


def test_group_links_each_and_aggregate_and_expand_restores():
    s = karate()
    edges = len(s.graph._edges)
    assert s.run("ms = collapseBy(louvain_class)")
    merged = len(s.graph._edges)
    assert s.run("groupLinks('each')") and len(s.graph._edges) > merged
    assert s.run("groupLinks()") and len(s.graph._edges) == merged
    assert s.run("groupLinks('each')\nexpandAll()") and len(s.graph._edges) == edges
    assert s.run("collapseBy(louvain_class)")                          # later groups follow the mode
    assert len(s.graph._edges) > merged


def test_names_say_the_value_once():
    s = _s()
    assert s.run("addNode('a1', dept='dept1')\naddNode('a2', dept='dept1')\naddNode('a3', dept='dept1')\n"
                 "ms = collapseBy(dept)"), s.rec.of("error")
    assert "dept1" in [n._name for n in ev(s, "list(ms)")]


def test_expanding_drops_the_groups_legend():
    s = karate()
    assert s.run("collapseBy(louvain_class, show='pie', by=half)")
    lg = s.view.group_legend
    assert lg in s.view.legends
    assert s.run("expandAll()") and lg not in s.view.legends and s.view.group_legend is None


def test_tikz_draws_glyphs_and_matrices():
    from guess import tikz
    s = karate()
    assert s.run("collapseBy(louvain_class, show='pie', by=half)")
    out = tikz.write_tikz(s.graph, session=s)
    assert "arc[start angle=" in out and out.count("fill=none") == len(ev(s, "[n for n in g.nodes if isGroup(n)]"))
    assert s.run("expandAll()\nnodeTrix()")
    out = tikz.write_tikz(s.graph, session=s)
    assert "rectangle" in out and "rotate=90" in out


def test_collapse_pipe():
    s = _s()
    assert s.run(f"makeFromGDF({SAMPLE!r})"), s.rec.of("error")
    groups = lambda: ev(s, "[n.name for n in g.nodes if isGroup(n)]")
    assert s.run("dept == 'dept4' >> collapse") and len(groups()) == 1          # the whole query
    assert s.run("expandAll()\n(dept == 'dept4') >> collapse('four')") and groups() == ["four"]
    assert s.run("expandAll()\ndept >> collapse") and "dept1" in groups() and len(groups()) > 10
    assert s.run("expandAll()\ndept >> color >> collapse(show='pie', by=degree.bin(4))")
    assert s._glyph(s.graph._nodes["dept1"])["m"][0][0] == "w"
    assert s.run("expandAll()\nlouvainClusters() >> collapse") and all(n.startswith("louvain") for n in groups())
    assert not s.run("expandAll()\ng.edges >> collapse") and "bundleEdges" in s.rec.of("error")[-1]["text"]
    assert s.run("k = 16 >> 2") and ev(s, "k") == 4                              # still a shift
    assert s.run("expandAll()\nlouvain_class >> collapse(show='nodetrix')")       # another name for "matrix"
    assert all(s.node_record(s.graph._nodes[n]).get("mx") for n in groups())


def test_groups_of_groups_expand_back():
    s = _s()
    assert s.run(f"makeFromGDF({SAMPLE!r})")
    n, m = len(s.graph._nodes_list()), len(s.graph._edges_list())
    assert s.run('louvainClusters() >> collapse(show="nodetrix")')
    assert s.run('louvainClusters() >> collapse(show="thumbnail")')     # communities of the matrices
    assert s.run("expandAll()"), s.rec.of("error")[-1:]
    assert (len(s.graph._nodes_list()), len(s.graph._edges_list())) == (n, m)


def test_hull_groups_are_the_shape_around_their_members():
    s = karate()
    before = {n._name: (n.x, n.y) for n in s.graph._nodes_list()}
    assert s.run("grp = collapse(louvain_class == 0, show='hull')"), s.rec.of("error")
    grp = ev(s, "grp")
    members = s.groups[grp._id]["members"]
    gl = s.node_record(grp)["gl"]
    assert gl["b"] == 1 and gl["m"][0][0] == "p" and len(gl["m"][0][1]) >= 6
    # the node is the box around the members (6 wider each side), its name inside
    assert abs(grp.x - (min(n.x for n in members) - 6)) < 1e-6
    assert abs(grp.width - (max(n.x + n.width for n in members) - min(n.x for n in members) + 12)) < 1e-6
    assert grp.labelpos == "inside"
    pts = gl["m"][0][1]
    assert all(-1e-6 <= v <= 1 + 1e-6 for v in pts)                     # inside the node's box
    # moved, then back to a plain node and to a hull again, then expanded: the members move with it
    assert s.run("grp.x += 50\nshowGroupsAs('node')\nshowGroupsAs('hull')\nexpand(grp)"), s.rec.of("error")
    after = {n._name: (n.x, n.y) for n in s.graph._nodes_list()}
    for m in members:
        assert abs(after[m._name][0] - before[m._name][0] - 50) < 1e-6 and abs(after[m._name][1] - before[m._name][1]) < 1e-6
    assert s.run("louvain_class >> collapse(show='hull')"), s.rec.of("error")
    from guess import tikz
    assert "\\filldraw" in tikz.write_tikz(s.graph, session=s)


def test_hull_group_shapes():
    s = karate()
    for shape in ("box", "ellipse", "roundbox", "blob"):
        assert s.run(f"grp = collapse(louvain_class == 0, show='hull', shape='{shape}')"), s.rec.of("error")
        m = s.node_record(ev(s, "grp"))["gl"]["m"][0]
        pts = m[1]
        assert all(-1e-6 <= v <= 1 + 1e-6 for v in pts)
        if shape == "box":
            assert len(pts) == 8
        if shape == "ellipse":
            assert len(pts) == 144
        assert (len(m) == 5) == (shape == "blob")
        assert s.run("expand(grp)")
    assert not s.run("collapse(louvain_class == 0, show='hull', shape='star')")
    assert s.run("zoomGroups(louvain_class, show='hull', shape='ellipse')")
    assert s.view.record()["zoomGroups"]["hullShape"] == "ellipse"
    assert not s.run("zoomGroups(louvain_class, show='hull', by=half)")
