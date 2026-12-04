from tests.test_small_batch import _s, ev


def test_nodetrix_round_trip(tmp_path):
    s = _s()
    assert s.run("makeSample('karate')\nms = nodeTrix()"), s.rec.of("error")
    assert ev(s, "len(ms)") == 4 and ev(s, "sum(m.members for m in ms)") == 34
    m = ev(s, "ms[0]")
    rec = s.node_record(m)["mx"]
    k = len(rec["o"])
    assert k == m.members and len(rec["c"]) % 2 == 0 and all(0 <= c < k for c in rec["c"])
    # every edge between matrices keeps a port at both ends, one edge per original edge
    edges = [s.edge_record(e) for e in ev(s, "list(g.edges)")]
    assert edges and all("pa" in r and "pb" in r for r in edges)
    internal = sum(len(s.node_record(x)["mx"]["c"]) // 4 for x in ev(s, "list(ms)"))
    assert internal + len(edges) == 78                                 # karate's edges, all accounted for
    path = tmp_path / "t.guess"
    assert s.run(f"saveSession({str(path)!r})\nmakeFromSession({str(path)!r})"), s.rec.of("error")
    edges2 = [s.edge_record(e) for e in ev(s, "list(g.edges)")]
    assert sorted((r["pa"], r["pb"]) for r in edges2) == sorted((r["pa"], r["pb"]) for r in edges)
    assert s.run("expandAll()") and ev(s, "len(g.nodes), len(g.edges)") == (34, 78)


def test_matrix_group_next_to_plain_nodes():
    s = _s()
    assert s.run("makeSample('karate')\nm = matrixGroup(g.nodes[:5])"), s.rec.of("error")
    recs = [s.edge_record(e) for e in ev(s, "list(m._inc.values())")]
    assert recs and all(("pa" in r) != ("pb" in r) for r in recs)     # a port at the matrix end only
    assert s.run("expand(m)") and ev(s, "len(g.nodes), len(g.edges)") == (34, 78)


def _ports(s, e):
    from guess.groups import edge_ends
    return edge_ends(s, e)


def test_link_modes_and_bundling_start_at_ports():
    s = _s()
    assert s.run("makeSample('karate')\nforceAtlas2Layout(iterations=100)\nms = nodeTrix()"), s.rec.of("error")
    links = ev(s, "list(g.edges)")
    n = len(links)
    for mode in ("bundled", "merged", "each"):
        assert s.run(f"nodeTrixLinks({mode!r})"), s.rec.of("error")
        assert ev(s, "len(g.edges)") == n
    assert s.run("nodeTrixLinks('aggregate')"), s.rec.of("error")
    agg = ev(s, "[e for e in g.edges if e.nodetrix_links > 0]")
    assert agg and sum(e.nodetrix_links for e in agg) == n and not any(e.visible for e in links)
    assert s.run("nodeTrixLinks('each')") and ev(s, "len(g.edges)") == n and all(e.visible for e in links)
    # bundles leave each matrix just outside its member's row or column, not from the middle
    for cmd in ("nodeTrixLinks('bundled')", "bundleEdges()", "bundleEdges(method='fdeb')"):
        assert s.run(cmd), s.rec.of("error")
        g = s.graph
        for e in links:
            bends = g.bends.get(e)
            if not bends:
                continue
            (ax, ay, nx, ny), _ = _ports(s, e)
            if nx or ny:
                bx, by = bends[0]
                assert abs((bx - ax) * ny - (by - ay) * nx) < 1e-6 and (bx - ax) * nx + (by - ay) * ny > 0, (cmd, e)
    assert not s.run("nodeTrixLinks('sideways')")


def test_matrices_take_shared_fields_so_colorize_reaches_them():
    s = _s()
    assert s.run('makeSample("karate")\nm = nodeTrix()\ncolorize(louvain_class)'), s.rec.of("error")
    g = s.graph
    cls, col = g.node_schema["louvain_class"], g.node_schema["color"]
    mats = list(s.ns["m"])
    assert len(mats) > 1
    assert sorted(cls.get(t) for t in mats) == sorted({cls.get(t) for t in mats})   # one community each
    assert len({repr(col.get(t)) for t in mats}) == len(mats)                       # and its own colour
