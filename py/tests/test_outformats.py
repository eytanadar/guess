"""Output formats: x >> table, showAs, setFormat by kind and by command, custom formats."""
from guess.compiler import to_python
from tests.test_linked_output import _s


def out(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")
    (o,) = s.rec.of("out")
    (seg,) = o["segs"]
    return seg


def test_pipe_applies_to_the_whole_query():
    # whether the name after >> is a format is decided at run time (count = 3 makes it a number)
    assert to_python("dept == 'd1' >> table") == \
        "__display__(__glift__(__gmark__(), dept == __ghole__('d1', table)))"
    assert "__gbool__" in to_python("degree > 3 and dept == 'x' >> summary").split("__glift__(")[1]
    assert to_python("a | b >> table(degree)") == \
        "__display__(__glift__(__gmark__(), __gor__(a, __ghole__(b, __gchan__(table, degree)))))"
    assert to_python("n == m >> 1") == "__display__(n == __gpipe__(m, 1))"      # still a shift
    # the command a value came from, for setFormat(command, ...)
    assert to_python("louvainClusters() >> table").endswith(", 'louvainClusters')")


def test_shift_still_shifts():
    s = _s()
    assert s.run("__r = 20 >> 2") and s.ns["__r"] == 5


def test_table_of_a_set_has_the_query_fields_and_links_nodes():
    s = _s()
    seg = out(s, "dept == 'dept1' >> table")
    assert seg["tbl"]["cols"] == ["node", "dept"]
    assert len(seg["tbl"]["rows"]) == 43
    assert "n" in seg["tbl"]["rows"][0][0] and seg["tbl"]["rows"][0][1] == "dept1"
    seg = out(s, "(degree > 8) >> table(dept, degree, sort=degree)")
    assert seg["tbl"]["cols"] == ["node", "dept", "degree"]
    degs = [int(r[2]) for r in seg["tbl"]["rows"]]
    assert degs == sorted(degs, reverse=True)
    seg = out(s, "(degree > 8) >> table(degree, sort=degree, descending=false)")
    degs = [int(r[1]) for r in seg["tbl"]["rows"]]
    assert degs == sorted(degs)


def test_table_of_groups_values_dict_and_node():
    s = _s()
    seg = out(s, "groupBy(dept) >> table(sort='size')")
    assert seg["tbl"]["cols"] == ["label", "size", "members"]
    first = seg["tbl"]["rows"][0]
    assert first[0] == "dept6" and first[1] == "52" and first[2]["c"] == 1
    seg = out(s, "dept.distinct >> table(sort='count')")
    assert seg["tbl"]["cols"] == ["dept", "count"] and seg["tbl"]["rows"][0][1] == "52"
    assert seg["tbl"]["rows"][0][0]["q"] == "dept == 'dept6'"
    seg = out(s, "{v1: 3, v2: 4} >> table")
    assert seg["tbl"]["cols"] == ["key", "value"] and seg["tbl"]["rows"][1] == [{"n": 1, "t": "v2"}, "4"]
    seg = out(s, "v4 >> table")
    assert seg["tbl"]["cols"] == ["field", "value"] and ["dept", "dept3"] in seg["tbl"]["rows"]


def test_summary_count_plain_folded():
    s = _s()
    seg = out(s, "groupBy(dept) >> summary")
    assert seg["g"] == ["grouped by dept: 21 groups, sizes 1–52 (402 nodes)"] and len(seg["x"]) == 402
    seg = out(s, "dept == 'dept1' >> count")
    assert seg["g"] == ["43"] and len(seg["x"]) == 43 and seg["a"] == "dept == 'dept1'"
    assert out(s, "dept == 'dept3' >> plain").startswith("v4, v5, ")
    assert out(s, "groupBy(dept) >> plain").splitlines()[3].startswith("dept3: [v4, ")
    assert out(s, "dept == 'dept1' >> folded")["c"] == 1
    assert out(s, "dept == 'dept1' >> 'count'")["g"] == ["43"]       # by name
    assert out(s, "showAs(dept == 'dept1', 'count')")["g"] == ["43"]


def test_set_format_by_kind_and_by_command():
    s = _s()
    assert s.run("setFormat('set', count)")
    assert out(s, "dept == 'dept1'")["g"] == ["43"]
    assert out(s, "print(dept == 'dept1')")["g"] == ["43"]
    assert "g" in out(s, "dept == 'dept1' >> list")              # given for this value: wins
    assert s.run("setFormat('set')")                              # back to the default
    assert "[" in out(s, "dept == 'dept1'")["g"]
    assert s.run("setFormat(groupBy, table)")
    assert "tbl" in out(s, "groupBy(dept)")
    assert "tbl" not in out(s, "louvainClusters()")
    assert s.run("resetFormats()")
    assert "tbl" not in out(s, "groupBy(dept)")
    s.rec.clear()
    assert not s.run("setFormat('bogus', table)")
    assert "not a kind or a command" in s.rec.of("error")[-1]["summary"]


def test_custom_format_function():
    s = _s()
    assert s.run("def sizes(v):\n    return f'{len(v)} things'\nsetFormat('set', sizes)")
    assert out(s, "dept == 'dept3'") == "9 things"
    assert out(s, "(dept == 'dept1') >> sizes") == "43 things"      # after >> too
    assert s.run("def firsts(v):\n    return v[:2]\nsetFormat('set', firsts)")
    seg = out(s, "dept == 'dept3'")
    assert [x for x in seg["g"] if isinstance(x, dict)] == [{"n": 3, "t": "v4"}, {"n": 4, "t": "v5"}]


def test_format_names_stay_usable_as_variables():
    s = _s()
    assert s.run("count = 3\nsummary = 'x'\n__r = count")
    assert s.ns["__r"] == 3
    assert "tbl" in out(s, "dept == 'dept1' >> table")             # table still a format


def test_formats_lists_kinds_and_formats():
    s = _s()
    s.rec.clear()
    assert s.run("setFormat('groups', table(sort='size'))\nformats()")
    kinds, fmts = [o["segs"][0] for o in s.rec.of("out")]
    assert ["groups", "a set of groups (groupBy(dept), louvainClusters())", "table(sort='size')"] in kinds["tbl"]["rows"]
    assert {r[0] for r in fmts["tbl"]["rows"]} == {"list", "folded", "table", "summary", "count", "plain", "gallery", "inline", "heatmap", "barchart", "linechart", "scatterplot", "histogram"}


def test_table_of_records_has_a_column_per_key_and_links_members():
    s = _s()
    assert s.run("louvainClusters()")
    s.rec.clear()
    assert s.run("showAs(groupStats(louvain_class, show=False), 'table')")
    t = s.rec.of("out")[-1]["segs"][0]["tbl"]
    assert t["cols"] == ["group", "size", "internal", "density", "boundary", "conductance", "hub", "members"]
    row = t["rows"][0]
    assert "n" in row[6] and row[7].get("c") == 1           # the hub links to its node; members folded
    s.rec.clear()
    assert s.run("[{'a': 1, 'b': 'x'}, {'a': 3}] >> table(sort='a')")
    t = s.rec.of("out")[-1]["segs"][0]["tbl"]
    assert t["cols"] == ["a", "b"] and t["rows"] == [["3", ""], ["1", "x"]]


def test_density_counts_each_linked_pair_once():
    s = _s()
    assert s.run("newGraph('t')\nfor k in 'abc': addNode(k)\naddEdge(a, b)\naddEdge(a, b)\naddEdge(b, b)\n"
                 "addNodeField('team', VARCHAR, 'x')"), s.rec.of("error")
    assert s.ns["density"]() == 1 / 3                        # one pair linked of three (parallel and loop ignored)
    (row,) = s.ns["groupStats"](s.ns["team"], show=False)
    assert row["density"] == 1 / 3 and row["internal"] == 3   # internal still counts every edge


def test_heatmap_draws_a_matrix_as_a_chart():
    s = _s()
    s.run("louvainClusters(); labelPropagationClusters()")
    s.rec.clear()
    assert s.run("compareClusters([louvain_class, lpa_class, dept], map=false) >> heatmap"), s.rec.of("error")
    (v,) = s.rec.of("vega")
    cells = v["spec"]["data"]["values"]
    assert len(cells) == 9 and {c["row"] for c in cells} == {"louvain_class", "lpa_class", "dept"}
    assert next(c["value"] for c in cells if c["row"] == c["column"] == "dept") == 1
    assert s.rec.of("vega")[-1].get("inline")                        # under the cell, like every pipe
    assert out(s, "[[1, 2], [3, 4]] >> heatmap(inline=false)") == "heatmap: 2 × 2"
    assert not s.rec.of("vega")[-1].get("inline")                    # in the dock
    assert out(s, "{'a': {'x': 1}, 'b': {'x': 2}} >> heatmap") == "heatmap: 2 × 1"
    assert not s.run("[1, 2] >> heatmap") and "needs a matrix" in s.rec.of("error")[-1]["text"]


def test_chart_formats_and_columns_in_brackets():
    s = _s()
    s.run("r = resolutionSweep(chart=false)")
    assert out(s, "r >> table['resolution', 'communities']")["tbl"]["cols"] == ["resolution", "communities"]
    assert out(s, "dept == 'dept1' >> table[degree]")["tbl"]["cols"] == ["node", "degree"]

    def chart(code):
        seg = out(s, code)
        return seg, s.rec.of("chart")[-1]
    seg, c = chart("r >> scatterplot['resolution', 'communities']")
    assert seg == "scatterplot: 9 dots" and (c["xlabel"], c["ylabel"]) == ("resolution", "communities")
    seg, c = chart("r >> linechart['resolution', 'modularity', 'stability']")
    assert [x["name"] for x in c["series"]] == ["modularity", "stability"]
    seg, c = chart("r >> linechart['communities']")                  # one name: against the first column
    assert c["xlabel"] == "resolution" and len(c["series"]) == 1
    seg, c = chart("degree > 8 >> scatterplot[degree, betweenness]")
    assert c["series"][0]["ids"] and c["xlabel"] == "degree"         # dots linked to their nodes
    seg, c = chart("groupBy(dept) >> barchart")
    assert len(c["items"]) == 21 and all(i["ids"] for i in c["items"]) and c["inline"]
    seg, c = chart("groupBy(dept) >> barchart(inline=false)")
    assert "inline" not in c
    assert not s.run("[1, 2] >> scatterplot") and not getattr(s, "chart_inline", False)   # reset after an error
    seg, c = chart("plotHistogram(degree) or 1")
    assert "inline" not in c                                         # plot commands still use the dock
    seg, c = chart("dept == 'dept1' >> barchart[degree]")
    assert len(c["items"]) == 43 and c["ylabel"] == "degree"
    seg, c = chart("[1, 2, 2, 3, 3, 3, 9] >> histogram(bins=4)")
    assert [i["value"] for i in c["items"]] == [3, 3, 0, 1] and c["title"] == "Histogram"
    seg, c = chart("degree > 1 >> histogram[degree]")
    assert c["title"] == "Histogram of degree" and sum(i["value"] for i in c["items"]) == int(seg.split()[1])
    assert not s.run("[1, 2] >> scatterplot") and "scatterplot needs" in s.rec.of("error")[-1]["text"]
    assert not s.run("r >> linechart['nope']") and "no numeric column 'nope'" in s.rec.of("error")[-1]["text"]


def test_views_at_the_end_of_a_pipe():
    from tests.test_grouprep import karate
    from tests.test_small_batch import ev
    s = karate()
    s.rec.clear()
    assert s.run("(degree > 4) >> table(docked=true, sort=degree)"), s.rec.of("error")
    t = s.rec.of("table")[-1]
    assert t["kind"] == "n" and len(t["ids"]) == len(ev(s, "list(degree > 4)"))
    assert s.run("first = list(g.nodes)[0]\nfirst >> table(docked=true)") and s.rec.of("table")[-1]["ids"] == [ev(s, "first")._id]
    assert not s.run("groupBy(louvain_class) >> table(docked=true)")
    s.rec.clear()
    assert s.run("louvain_class >> clusterGallery") and s.rec.of("tiles") and not s.rec.of("out")
    s.rec.clear()
    assert s.run("louvain_class >> gallery") and s.rec.of("tiles")
    s.rec.clear()
    assert s.run("(degree > 4) >> table") and s.rec.of("out") and not s.rec.of("table")


def test_fields_as_tables_and_commands_with_options_after_pipes():
    from tests.test_small_batch import _s
    s = _s()
    def tbl(code):
        s.rec.clear()
        assert s.run(code), s.rec.of("error")
        return s.rec.of("out")[-1]["segs"][0]["tbl"]
    t = tbl("freq >> table")
    assert t["cols"] == ["edge", "freq"]
    for code in ("(degree, pagerank) >> table", "[degree, pagerank] >> table(sort=pagerank)"):
        assert tbl(code)["cols"] == ["node", "degree", "pagerank"]
    s.rec.clear()
    assert s.run("[degree, pagerank] >> table(docked=true)")
    assert s.rec.of("table")[-1] == {"type": "table", "kind": "n", "ids": None, "fields": ["degree", "pagerank"]}
    assert s.run("freq >> table(docked=true)") and s.rec.of("table")[-1]["fields"] == ["freq"]
    assert not s.run("[degree, freq] >> table")
    s.run("louvainClusters(seed=1)")
    s.rec.clear()
    assert s.run("louvain_class >> clusterGallery(relayout=true)") and s.rec.of("tiles")
    assert s.run("dept == 'dept1' >> collapse(show='hull')"), s.rec.of("error")     # a call after a lifted query


def test_pipe_chains(tmp_path, monkeypatch):
    """x >> a >> b: a query lifts its first step; commands returning nothing pass x on;
    fields feed the charts; saveState refuses; exports write just what's piped in."""
    from tests.test_small_batch import _s, ev
    monkeypatch.chdir(tmp_path)
    s = _s()
    s.run("louvainClusters(seed=1)")
    works = ["dept >> color >> shape >> legendFor", "louvainClusters(seed=1) >> table >> color",
             "(degree > 8) >> table >> histogram[degree]", "freq >> table >> histogram",
             "[degree, pagerank] >> table >> scatterplot", "(degree, pagerank) >> scatterplot(logX=true)",
             "dept == 'dept1' >> table >> collapse", "expandAll()", "degree > 8 >> select >> center",
             "louvain_class >> clusterGallery >> color", "dept >> zoomGroups >> color", "zoomGroups(None)",
             "louvainClusters(seed=1) >> collapse(show='hull') >> expand", "v4 >> egoNetwork >> table",
             "louvain_class >> gallery(order='name')", "degree >> histogram(log=true, bins=5)",
             "{'a': [(1, 2), (2, 3)], 'b': [(1, 1), (2, 5)]} >> linechart(dashed=['b'])"]
    for code in works:
        assert s.run(code), (code, s.rec.of("error")[-1:])
    for code in ["(degree > 8) >> saveState('a')", "[1, 2] >> linechart(bogus=1)", "dept == 'dept1' >> table >> color"]:
        assert not s.run(code), code
    assert s.run("(degree > 8) >> exportCSV('hubs.csv', 'nodes')\n(freq > 5) >> exportCSV('e.csv')")
    assert len((tmp_path / "hubs.csv").read_text().splitlines()) - 1 == ev(s, "len(list(degree > 8))")
    assert len((tmp_path / "e.csv").read_text().splitlines()) - 1 == ev(s, "len(list(freq > 5))")
    assert len(s.graph._nodes_list()) == 402
