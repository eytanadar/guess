"""plotParallel and plotScatterMatrix: Vega-Lite specs of node fields, linked by brushes."""
from tests.test_linked_output import _s


def test_parallel_one_line_per_node_with_an_axis_brush_per_field():
    s = _s()
    assert s.run("plotParallel(degree, indegree, outdegree)"), s.rec.of("error")
    m = s.rec.of("vega")[-1]
    spec = m["spec"]
    rows = spec["data"]["values"]
    assert len(rows) == 402 and all(0 <= r["_n_degree"] <= 1 for r in rows)
    assert rows[0]["_color"].startswith("#")
    views = spec["hconcat"]
    axes, lines = views[::2], views[1::2]                  # axis strips with lines between them
    assert len(axes) == 3 and len(lines) == 2 and all(v["width"] < l["width"] for v in axes for l in lines)
    names = [v["layer"][0]["params"][0]["name"] for v in axes]
    assert names == ["axis0", "axis1", "axis2"]
    # the axis is the real field (so the brush gives real values); lines use the 0..1 columns
    assert axes[0]["layer"][0]["encoding"]["y"]["field"] == "degree"
    assert lines[0]["encoding"]["y2"]["field"] == "_n_indegree"
    assert s.run("plotParallel(degree, indegree, color=dept)")
    assert s.rec.of("vega")[-1]["spec"]["hconcat"][1]["encoding"]["color"]["condition"]["field"] == "dept"


def test_parallel_defaults_caps_and_errors():
    s = _s()
    assert s.run("plotParallel()"), s.rec.of("error")
    assert len(s.rec.of("vega")[-1]["spec"]["hconcat"]) >= 2
    assert not s.run("plotParallel(degree, dept)")
    assert "numeric" in s.rec.of("error")[-1]["summary"]
    assert not s.run("plotParallel(degree)")
    assert "two or more" in s.rec.of("error")[-1]["summary"]
    assert s.run("for i in range(1200): addNode('extra%d' % i)")
    assert s.run("plotParallel(degree, indegree)")
    m = s.rec.of("vega")[-1]
    assert len(m["spec"]["data"]["values"]) == 1000 and "1000 of 1602" in m["title"]


def test_scatter_matrix_repeats_fields_with_one_brush():
    s = _s()
    assert s.run("plotScatterMatrix(degree, indegree, outdegree)"), s.rec.of("error")
    m = s.rec.of("vega")[-1]
    spec = m["spec"]
    assert spec["repeat"]["row"] == ["degree", "indegree", "outdegree"]
    assert spec["spec"]["params"][0]["name"] == "brush"
    assert spec["spec"]["encoding"]["color"]["condition"]["param"] == "brush"
    assert len(spec["data"]["values"]) == 402


def test_upset_counts_exact_combinations():
    from tests.test_gython import ev
    s = _s()
    assert s.run("Node.fruit = []\nv1.fruit = ['plum', 'apple']\nv2.fruit = ['apple']\nv3.fruit = ['plum', 'kiwi']\n"
                 "v4.fruit = ['apple', 'plum']\nNode.vip = false\nv2.vip = true\nplotUpset(fruit, vip)"), s.rec.of("error")
    d = s.rec.of("vega")[-1]["spec"]["datasets"]
    combos = {c["label"]: c for c in d["combos"]}
    assert combos["apple & plum"]["size"] == 2 and combos["apple & vip"]["size"] == 1
    assert d["combos"][0]["label"] == "apple & plum"                          # largest first
    assert {x["set"]: x["size"] for x in d["sets"]} == {"apple": 3, "plum": 3, "kiwi": 1, "vip": 1}
    # a combination's query finds exactly its elements
    q = combos["apple & plum"]["_expr"]
    assert sorted(ev(s, f"[n.name for n in {q}]")) == ["v1", "v4"]
    assert s.run("plotUpset(fruit, degree > 5, max=2)")
    assert "largest 2 of" in s.rec.of("vega")[-1]["title"]
    assert not s.run("plotUpset()") and not s.run("plotUpset(name)")
