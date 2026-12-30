from tests.test_small_batch import _s, ev


def blocks():
    s = _s()
    assert s.run("makeBlockModel([12, 12, 12], 0.6, 0.02, seed=3)"), s.rec.of("error")
    return s


def test_best_embedding_ranks_methods_and_keeps_the_winner():
    s = blocks()
    rows = ev(s, "bestEmbedding(['spectral', 'svd', 'random'], dims=4)").value
    assert {r["method"] for r in rows} == {"spectral", "svd", "random"} and rows[0]["score"] == 1
    assert all(0 <= r["auc"] <= 1 and r["_run"]["method"].startswith("embed(") for r in rows)
    assert max(r["communities"] for r in rows) > 0.8          # three clear blocks
    assert "emb3" in s.graph.node_schema
    assert not s.run("bestEmbedding('nope')")


def test_best_bundling_keeps_the_best_and_undo_goes_back():
    s = blocks()
    assert s.run("circleLayout()")
    rows = ev(s, "bestBundling(['mingle', 'path'])").value
    assert {r["method"] for r in rows} == {"mingle", "path"}
    assert all(r["distortion"] >= 1 and r["ink"] < 1 for r in rows)
    assert s.graph.bends
    assert s.run("undo()") and not s.graph.bends
    assert ev(s, "bestBundling('mingle', apply=false)") and not s.graph.bends


def test_best_bundling_gallery_draws_each_methods_bends():
    s = blocks()
    assert s.run("circleLayout()")
    rows = ev(s, "bestBundling(['mingle', 'path'], gallery=true, apply=false)").value
    t = [m for m in s.rec.msgs if m.get("type") == "tiles"][-1]
    assert {x["label"] for x in t["tiles"]} == {r["method"] for r in rows}
    for x in t["tiles"]:
        assert len(x["paths"]) == len(x["edges"]) // 2 and any(x["paths"])
        assert x["code"].startswith("bundleEdges(method=")
    assert not s.graph.bends                                   # apply=false: the drawing is untouched


def test_best_summary_compares_on_one_code():
    s = _s()
    assert s.run("makeBlockModel([8] * 6, 0.95, 0.01, seed=2)"), s.rec.of("error")
    rows = ev(s, "bestSummary(k=8, by=block)").value
    by = {r["method"]: r for r in rows}
    assert set(by) == {"structures", "snapGroups", "supergraph"}
    assert by["supergraph"]["compression"] > 0 and by["supergraph"]["wrong"] < 1
    best = rows[0]["method"]
    assert {"structures": "structure", "snapGroups": "snap_class", "supergraph": "supernode"}[best] in s.graph.node_schema
    assert not s.run("bestSummary(k=2, by=block)")             # fewer than the field's groups


def test_menu_dialogs():
    from guess.best import menu_choices
    s = _s()
    for cmd in ("bestEmbedding", "bestBundling", "bestSummary"):
        c = menu_choices(s, cmd)
        assert c["default"] and c["title"]
