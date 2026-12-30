import pytest

from tests.test_small_batch import _s, ev


def planted():
    s = _s()
    assert s.run("makeBlockModel([30, 30, 30], 0.3, 0.01, seed=2)"), s.rec.of("error")
    return s


def test_best_clusters_finds_planted_groups():
    s = planted()
    rows = ev(s, "bestClusters(truth=block)").value
    assert rows[0]["truth"] > 0.9 and rows[0]["score"] == 1
    assert ev(s, "compareClusters(best_class, block)") > 0.9            # the winner was applied
    assert all(r["_run"]["method"].startswith("colorize(") for r in rows)
    rows = ev(s, "bestClusters(['louvainClusters()', 'nope()'], seeds=1)").value
    assert "error" in rows[-1] and "stability" not in rows[0]
    assert not s.run("bestClusters(weights={'beauty': 1})")


def test_best_clusters_can_rank_a_consensus_of_the_methods():
    s = planted()
    rows = ev(s, "bestClusters(['louvainClusters()', 'labelPropagationClusters()', 'walktrapClusters()'], "
                 "truth=block, consensus=true)").value
    c = next(r for r in rows if r["method"] == "consensus")
    assert c["truth"] > 0.9 and "stability" in c and c["_run"]["method"] == "colorize(consensus_class)"
    assert ev(s, "compareClusters(consensus_class, block)") > 0.9
    rows = ev(s, "bestClusters(['louvainClusters()'], consensus=true)").value     # one method: nothing to combine
    assert [r["method"] for r in rows] == ["louvainClusters()"]


def test_best_clusters_gallery_outlines_each_cluster():
    s = planted()
    assert s.run("circleLayout()")
    for shape, sides in (("true", None), ('"ellipses"', 24)):
        rows = ev(s, f"bestClusters(['louvainClusters()', 'walktrapClusters()'], seeds=1, gallery={shape})").value
        t = [m for m in s.rec.msgs if m.get("type") == "tiles"][-1]
        assert [x["label"] for x in t["tiles"]] == [r["method"] for r in sorted(rows, key=lambda r: -r["score"])]
        for x, r in zip(t["tiles"], sorted(rows, key=lambda r: -r["score"])):
            assert len(x["hulls"]) == r["clusters"] and x["code"] == r["_run"]["method"]
            assert len({x["nodes"][4 * k + 3] for k in range(len(x["nodes"]) // 4)}) == r["clusters"]
            assert all(len(h["points"]) // 2 == sides for h in x["hulls"]) if sides else True


def test_outline_hull_encloses_its_points():
    from guess.clusterview import outline
    pts = outline([(0, 0), (4, 0), (0, 3), (4, 3), (2, 1)], 0.5)
    xs, ys = pts[::2], pts[1::2]
    assert min(xs) == -0.5 and max(xs) == 4.5 and min(ys) == -0.5 and max(ys) == 3.5
    assert len(outline([(1, 1), (2, 2)], 0.1)) >= 6            # a pair: still a closed shape


def test_one_big_cluster_scores_worst_conductance():
    import numpy as np
    from guess.best import partition_stats
    pairs = np.array([[0, 1], [1, 2], [2, 3], [3, 0]])
    st = partition_stats(4, pairs, np.ones(4), np.zeros(4, int))
    assert st["conductance"] == 1 and st["modularity"] == 0


def test_best_links_ranks_methods_and_lists_predictions():
    s = _s()
    assert s.run("makeSample('karate')")
    m = ev(s, "len(g.edges)")
    rows = ev(s, "bestLinks(count=5)").value
    assert sorted(r["method"] for r in rows) == ["adamic_adar", "common", "jaccard", "resource"]
    assert rows[0]["score"] == 1 and rows[0]["auc"] > 0.6 and "aucSpread" in rows[0]
    assert ev(s, "len(g.edges)") == m                                  # compared only
    assert s.run("bestLinks(['common'], count=3, add=true)") and ev(s, "len(g.edges)") == m + 3
    assert not s.run("bestLinks(['magic'])")


def test_best_model_prefers_blocks_for_a_block_graph():
    s = planted()
    rows = ev(s, "bestModel(samples=2)").value
    order = [r["model"] for r in rows]
    assert order.index("blocks") < order.index("random") and order.index("degree blocks") < order.index("random")
    blocks = next(r for r in rows if r["model"] == "blocks")
    assert blocks["aic"] < next(r for r in rows if r["model"] == "random")["aic"]
    assert s.run(blocks["_run"]["model"]) and ev(s, "len(g.nodes)") == 90  # click: one of its graphs, in a new tab
    assert s.run("use('main')")
    rows = ev(s, "bestModel(samples=1, weights='aic')").value     # no likelihood: last on aic
    assert rows[0]["aic"] is not None and next(r for r in rows if r["model"] == "scale-free")["score"] == 0
    assert not s.run("bestModel(['magic'])")


def test_best_backbone_keeps_fields_and_shows_the_winner():
    s = _s()
    assert s.run("makeSample('karate')")
    assert s.run("addEdgeField('w', 'DOUBLE', 1.0)\nfor i, e in enumerate(g.edges): e.w = 1 + i % 7"), s.rec.of("error")
    rows = ev(s, "bestBackbone(weight=w)").value
    methods = {r["method"] for r in rows}
    assert {"disparity", "noise", "threshold", "spanning", "pathfinder"} <= methods
    assert ev(s, "len([e for e in g.edges if e.backbone_spanning])") == 33          # a tree on 34 nodes
    assert ev(s, "len([e for e in g.edges if e.visible])") == ev(s, "len(g.edges)")       # highlighted, not hidden
    assert len(s.view.emphasis["edges"]) == ev(s, "len([e for e in g.edges if e.backbone])") < ev(s, "len(g.edges)")
    rows = ev(planted(), "bestBackbone()").value               # no weight field: no threshold
    assert "threshold" not in {r["method"] for r in rows}


def test_each_caps_one_candidate():
    from guess.best import run
    from guess.model import GuessError, check_time
    s = _s()

    def slow():
        while True:
            check_time()
    with pytest.raises(GuessError, match="stopped after"):
        run(s, slow, each=0.05)


def test_grid_lists_every_combination_and_tables_show_the_settings():
    s = _s()
    assert s.run("makeSample('karate')")
    assert ev(s, "paramGrid(bigAngleLayout, cosine=[0, 1], sine=[0, 3], iterations=100)") == [
        "bigAngleLayout(cosine=0, sine=0, iterations=100)", "bigAngleLayout(cosine=0, sine=3, iterations=100)",
        "bigAngleLayout(cosine=1, sine=0, iterations=100)", "bigAngleLayout(cosine=1, sine=3, iterations=100)"]
    assert ev(s, "paramGrid('forceAtlas2Layout(linLog=true)', scaling=[1, 2])")[1] == "forceAtlas2Layout(linLog=true, scaling=2)"
    rows = ev(s, "bestLayout(paramGrid(bigAngleLayout, cosine=[0, 3], sine=1), gallery=true)").value
    assert list(rows[0])[:3] == ["layout", "score", "cosine"] and "sine" not in rows[0]    # only what varies
    assert {r["cosine"] for r in rows} == {0, 3}
    msg = s.rec.of("gallery")[-1]
    assert [i["state"] for i in msg["items"]] == [r["layout"] for r in rows]                 # best first
    rows = ev(s, "bestClusters([f'fluidClusters({k})' for k in (2, 3)], seeds=1)").value    # positional, named
    assert sorted(r["count"] for r in rows) == [2, 3]
    assert not s.run("stateGallery(['nope'])")


def test_best_model_fits_a_generators_parameters_without_touching_the_graph():
    s = _s()
    assert s.run("makeSample('karate')\nkarate_pos = [(n.x, n.y) for n in g.nodes]")
    fields, undo = ev(s, "sorted(g.node_schema)"), len(s.undo_stack)
    rows = ev(s, "bestModel(['random'] + paramGrid(makeWattsStrogatz, n=34, k=[2, 4], p=[0.01, 0.3]) "
                 "+ ['makeWattsStrogatz(34, 40, 0.1)'], samples=2, weights='clustering')").value
    calls = [r for r in rows if r["model"].startswith("makeWattsStrogatz(n=")]
    assert len(calls) == 4 and {r["k"] for r in calls} == {2, 4} and "n" not in calls[0]     # only what varies
    assert all(r["nodes"] == 34 for r in calls)
    assert "error" in next(r for r in rows if r["model"] == "makeWattsStrogatz(34, 40, 0.1)")    # k >= n
    assert next(r for r in rows if r["model"] == "random")["k"] is None
    # the graph, its positions and fields, and the undo history are as they were
    assert ev(s, "(len(g.nodes), len(g.edges))") == (34, 78)
    assert ev(s, "[(n.x, n.y) for n in g.nodes] == karate_pos") and ev(s, "sorted(g.node_schema)") == fields
    assert len(s.undo_stack) == undo
    assert s.run(calls[0]["_run"]["model"]) and ev(s, "len(g.nodes)") == 34      # click: one of its graphs, in a new tab
    assert not s.run("bestModel(['nope'])")
