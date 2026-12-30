from guess import colors
from tests.test_small_batch import _s, ev


def _lesmis():
    s = _s()
    assert s.run("makeSample('lesmis')")
    return s


def _tiles(s):
    return [m for m in s.rec.msgs if m.get("type") == "tiles"][-1]


def test_galleries_show_a_tile_per_method_best_first():
    s = _lesmis()
    for code in ("bestBackbone(gallery=true)", "bestSample(['nodes', 'snowball'], samples=1, gallery=true)",
                 "bestSeeds(3, ['degree', 'random'], samples=2000, gallery=true)",
                 "bestSummary(['structures', 'supergraph'], gallery=true)"):
        rows = [r for r in ev(s, code).value if "score" in r]
        t = _tiles(s)
        assert t["shared"] and [x["label"] for x in t["tiles"]] == [r["method"] for r in rows], code
        assert t["tiles"][0]["caption"] == f"score {rows[0]['score']}"
        assert t["tiles"][0]["code"] == rows[0]["_run"]["method"]
        assert s.run(t["tiles"][-1]["code"]), s.rec.of("error")       # clicking a tile runs its link
    assert s.run("bestSeeds(3, ['degree'], samples=2000, gallery=true)")
    fills = _tiles(s)["tiles"][0]["nodes"][3::4]
    red = colors.to_rgba_int("215,48,39")[0]
    assert fills.count(red) == 3 and len(set(fills)) > 3                         # seeds red, the rest shaded by reach


def test_backbone_rows_carry_a_same_size_weight_cut_hidden_from_the_table():
    s = _lesmis()
    by = {r["method"]: r for r in ev(s, "t = bestBackbone(['disparity', 'threshold', 'spanning'], apply=false)\nt").value}
    assert "_baseline" not in by["threshold"]
    for m in ("disparity", "spanning"):
        assert by[m]["_baseline"]["edges"] == by[m]["edges"]                       # as many edges
    s.rec.clear()
    assert s.run("t")
    assert "_baseline" not in str(s.rec.msgs)                                      # not a column


def test_plot_best_draws_a_panel_per_measure_with_baselines():
    s = _lesmis()
    assert s.run("t = bestBackbone(['disparity', 'threshold', 'spanning'], apply=false)\nplotBest(t)")
    spec = s.rec.of("vega")[-1]["spec"]
    vals = spec["data"]["values"]
    assert "giant (higher is better)" in spec["facet"]["sort"] and "edges (lower is better)" in spec["facet"]["sort"]
    assert {v["kind"] for v in vals} == {"method", "baseline"}
    assert not [v for v in vals if v["kind"] == "baseline" and v["method"] == "threshold"]
    assert s.run("plotBest(bestSeeds(3, ['degree', 'random'], samples=2000))")
    vals = s.rec.of("vega")[-1]["spec"]["data"]["values"]
    assert {(v["method"], v["kind"]) for v in vals} == {("degree", "method"), ("random", "method"),
                                                       ("degree", "baseline (random)")}
    assert s.run("plotBest(t, baseline='threshold', measures='giant')")
    assert {v["measure"] for v in s.rec.of("vega")[-1]["spec"]["data"]["values"]} == {"giant (higher is better)"}
    assert not s.run("plotBest(t, measures='beauty')")
    assert not s.run("plotBest(t, baseline='nope')")
    assert not s.run("plotBest(3)")


def test_backbone_sweep_grows_each_method_and_marks_alpha():
    s = _lesmis()
    edges = ev(s, "len(g.edges)")
    assert s.run("backboneSweep(['disparity', 'threshold', 'spanning'], points=5)"), s.rec.of("error")
    vals = s.rec.of("vega")[-1]["spec"]["data"]["values"]
    thr = [v for v in vals if v["method"] == "threshold"]
    assert [v["kind"] for v in thr] == ["sweep"] * 5 and thr[-1]["keep"] == 1 and thr[-1]["value"] == 1
    assert [v["kind"] for v in vals if v["method"] == "spanning"] == ["own size"]
    assert [v["kind"] for v in vals if v["method"] == "disparity"][-1] == "alpha 0.05"
    assert ev(s, "len(g.edges)") == edges
    assert not s.run("backboneSweep(measure='beauty')")


def test_backbone_shuffle_compares_real_and_shuffled_weights_without_changing_them():
    s = _lesmis()
    before = ev(s, "[e.weight for e in g.edges]")
    assert s.run("backboneShuffle(['disparity', 'noise', 'threshold'], runs=5)"), s.rec.of("error")
    vals = s.rec.of("vega")[-1]["spec"]["data"]["values"]
    assert {v["method"] for v in vals} == {"disparity", "noise"}                  # threshold keeps a set share
    assert all(v["low"] <= v["shuffled"] <= v["high"] for v in vals)
    assert ev(s, "[e.weight for e in g.edges]") == before
    assert not _s().run("backboneShuffle()")                                       # all weights alike


def test_best_charts_can_be_drawn_in_the_console():
    s = _lesmis()
    for code in ("plotBest(bestBackbone(apply=false), inline=true)", "backboneSweep(['disparity'], points=4, inline=true)",
                 "backboneShuffle(['disparity'], runs=3, inline=true)", "plotBest(bestBackbone(apply=false))"):
        assert s.run(code), s.rec.of("error")
        m = [m for m in s.rec.msgs if m.get("type") == "vega"][-1]
        assert m.get("inline", False) == ("inline=true" in code), code
    inl = [m for m in s.rec.msgs if m.get("type") == "vega" and m.get("inline")][0]
    assert inl["spec"]["columns"] == 3                 # the console is wider than the dock


def test_best_backbone_works_before_igraph_loads():
    """The page loads igraph in the background: bestBackbone must not need it, and must agree with it."""
    from guess import igr
    s = _lesmis()
    code = "bestBackbone(['metric', 'pathfinder', 'disparity'], apply=false)"
    with_ig = [{k: v for k, v in r.items() if k != "time"} for r in ev(s, code).value]
    igr.ENABLED[0] = False
    try:
        without = [{k: v for k, v in r.items() if k != "time"} for r in ev(s, code).value]
    finally:
        igr.ENABLED[0] = True
    assert without == with_ig
