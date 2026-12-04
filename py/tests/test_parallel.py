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
    assert len(views) == 3 and len(views[0]["layer"]) == 2 and len(views[-1]["layer"]) == 1
    names = [v["layer"][-1]["params"][0]["name"] for v in views]
    assert names == ["axis0", "axis1", "axis2"]
    # the axis is the real field (so the brush gives real values); lines use the 0..1 columns
    assert views[0]["layer"][1]["encoding"]["y"]["field"] == "degree"
    assert views[0]["layer"][0]["encoding"]["y2"]["field"] == "_n_indegree"
    assert s.run("plotParallel(degree, indegree, color=dept)")
    assert s.rec.of("vega")[-1]["spec"]["hconcat"][0]["layer"][0]["encoding"]["color"]["field"] == "dept"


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
