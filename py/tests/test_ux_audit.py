"""Usability fixes: deleting and renaming saved states, error hints for first guesses
(louvain(), pagerank()), p-values too small to print, heatMap vs heatmap, state
thumbnails for the Variables panel, and a saved session's console log coming back."""
import json

from tests.test_small_batch import _s, ev


def errors(s, code):
    s.rec.clear()
    s.run(code)
    return [m["summary"] for m in s.rec.of("error")]


def test_delete_and_rename_states_undo():
    s = _s()
    assert s.run('saveState("a")\nsaveState("b")\nsaveState(3)'), s.rec.of("error")
    s.rec.clear()
    assert s.run('renameState("a", "z")')
    assert ev(s, "getStates()") == ["z", "b", 3]                       # keeps its place
    assert [m for m in s.rec.of("stateRenamed")] == [{"type": "stateRenamed", "old": "a", "new": "z", "code": "loadState('z')"}]
    assert s.run('deleteState("b")') and ev(s, "getStates()") == ["z", 3]
    assert s.run("undo()") and ev(s, "getStates()") == ["z", "b", 3]
    assert s.run("undo()") and ev(s, "getStates()") == ["a", "b", 3]
    assert errors(s, 'deleteState("nope")') == ["no saved state 'nope' (saved: 'a', 'b', 3)"]
    assert s.run('renameState("3", "a")') and ev(s, "getStates()") == ["b", "a"]   # replaces the old "a"


def test_hints_for_first_guesses():
    s = _s()
    assert errors(s, "louvain()") == ["Unknown name 'louvain' — did you mean 'louvainClusters()'?"]
    assert errors(s, "degre") == ["Unknown name 'degre' — did you mean 'degree'?"]
    assert errors(s, "bestCommunication()") == \
        ["bestCommunication() missing 1 required argument: 'target' (help(bestCommunication) lists its arguments)"]
    assert errors(s, "pagerank()") == ["a field is not a command: use it without parentheses (pagerank, not pagerank())"]


def test_heatMap_and_heatmap_point_at_each_other():
    s = _s()
    assert "heatMap(node)" in errors(s, "heatmap(v1)")[0]
    assert "x >> heatmap" in errors(s, "[[1, 2], [3, 4]] >> heatMap")[0]
    assert s.run("heatMap(v1);") and s.run("[[1, 2], [3, 4]] >> heatmap")


def test_tiny_p_values_are_not_zero():
    s = _s()
    s.rec.clear()
    assert s.run("fit = ergm(edges + nodematch(dept))\nfit >> table"), s.rec.of("error")
    t = [seg["tbl"] for m in s.rec.of("out") for seg in m["segs"] if "tbl" in seg][-1]
    assert t["cols"][-1] == "p" and [r[-1] for r in t["rows"]] == ["<0.0001", "<0.0001"]


def test_state_thumbnails_and_pictures_draw_as_shown():
    s = _s()
    assert s.run('saveState("a")')
    w = s.workspace()
    t = w["thumbs"][0]
    assert w["states"] == ["a"] and len(t["ecolors"]) == len(t["edges"]) // 2
    assert t["caption"] == "402 nodes, 725 edges"                     # self-loops count, as when loaded
    assert t["nodes"][3] == 0x9ceefd and t["ecolors"][0] == 0xfcd870   # the default colors as drawn
    assert s.workspace()["thumbs"][0] is t                              # kept on the state


def test_session_log_comes_back(tmp_path):
    s = _s()
    f = tmp_path / "x.guess"
    data = json.loads(json.dumps({"console": [{"n": 1, "code": "%md\nhi", "output": ""}]}))
    assert s.run(f"saveSession({str(f)!r})")
    saved = json.loads(f.read_text())
    f.write_text(json.dumps({**saved, **data}))                       # the page adds the log to the download
    s.rec.clear()
    assert s.run(f"makeFromSession({str(f)!r})"), s.rec.of("error")
    assert s.rec.of("consoleLog") == [{"type": "consoleLog", "name": "x.guess", "cells": data["console"]}]


def test_piped_channel_string_offers_choices():
    from guess import livecell
    s = _s()
    spot = [x for x in livecell.spots(s, 'dept >> hull("hull")') if x.get("kind") == "choice"]
    assert spot and '"ellipse"' in spot[0]["options"]


def test_table_columns_and_digits():
    s = _s()
    out = []
    s.emit = out.append
    assert s.run('highest(degree, 2) >> table(degree, betweenness, columns=["who", "ties", "betweenness"], digits={"betweenness": 1})')
    tbl = next(m for m in out if m.get("type") == "out")["segs"][0]["tbl"]
    assert tbl["cols"] == ["who", "ties", "betweenness"]
    r = tbl["rows"][0]
    assert "." not in r[1] and len(r[2].split(".")[1]) == 1          # ints stay whole; one decimal
    out.clear()
    assert s.run('highest(degree, 2) >> table(degree, columns=["ties"])')
    assert next(m for m in out if m.get("type") == "out")["segs"][0]["tbl"]["cols"] == ["node", "ties"]


def test_no_command_stores_a_field_under_a_command_name():
    # a field named like a command is out of reach by its bare name (rege(v) used to store `rege`)
    import inspect
    s = _s()
    cmds = {n: o for n, (o, k) in s.system.items() if k == "command"}
    bad = []
    for n, fn in cmds.items():
        try:
            p = inspect.signature(fn).parameters.get("name")
        except (TypeError, ValueError):
            continue
        if p is not None and isinstance(p.default, str) and p.default in cmds:
            bad.append(f"{n}(name={p.default!r})")
    allowed = {"brokerage(name='brokerage')", "consensus(name='consensus')", "bbnam(name='bbnam')", "mds(name='mds')"}  # prefixes / tab names, not fields
    assert sorted(set(bad) - allowed) == []


def test_node_argument_offers_other_nodes():
    from guess import livecell
    s = _s()
    names = {n._name for n in s.graph._nodes_list()}
    sp = [x for x in livecell.spots(s, "heatMap(v1)") if x.get("kind") == "choice"]
    assert sp and sp[0]["text"] == "v1" and "v1" in sp[0]["options"] and set(sp[0]["options"]) <= names
    assert not [x for x in livecell.spots(s, "v1.color = red") if x.get("text") == "v1"]
    assert not [x for x in livecell.spots(s, "(v1, v2).color = red") if x.get("search")]   # a tuple, not a call
