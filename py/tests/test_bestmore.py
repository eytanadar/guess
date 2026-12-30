from tests.test_small_batch import _s, ev


def test_best_sample_ranks_methods_and_leaves_the_graph_alone():
    s = _s()
    assert s.run("makeSample('karate')")
    n, m = ev(s, "len(g.nodes)"), ev(s, "len(g.edges)")
    rows = ev(s, "bestSample(['forestfire', 'nodes', 'edges', 'nope'], n=0.5, samples=2)").value
    ok = [r for r in rows if "error" in r]
    assert [r["method"] for r in ok] == ["nope"]
    good = [r for r in rows if "score" in r]
    assert good[0]["score"] == 1 and all(0 <= r[x] <= 1 for r in good for x in ("degree", "hops", "components"))
    assert good[0]["_run"]["method"].startswith("vs, es = sampleGraph(17, ")
    assert (ev(s, "len(g.nodes)"), ev(s, "len(g.edges)")) == (n, m)
    assert "inclusion" not in s.graph.node_schema and "inclusion" not in s.graph.edge_schema
    assert not s.run("bestSample(weights={'beauty': 1})")


def test_best_seeds_beats_random_and_keeps_each_methods_picks():
    s = _s()
    assert s.run("makeSample('karate')")
    rows = ev(s, "bestSeeds(3, ['influenceMax', 'degree', 'random'], samples=3000)").value
    by = {r["method"]: r for r in rows}
    assert by["influenceMax"]["spread"] >= by["random"]["spread"] and rows[0]["score"] == 1
    assert ev(s, "len([v for v in g.nodes if v.seeds_degree > 0])") == 3
    assert s.run(by["degree"]["_run"]["method"])
    assert "error" in ev(s, "bestSeeds(2, ['nope', 'degree'])").value[-1]
