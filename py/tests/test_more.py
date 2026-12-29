"""Groups, several graphs, glyphs, tree/label layouts, timeline, slides,
connectors (with a fake network), workspace, watched-cell quiet runs."""
import json

import numpy as np
import pytest

from guess import connectors
from guess.layouts import _close_pairs, _label_boxes, _Snapshot
from tests.test_gython import SAMPLE, Recorder, ev, s  # noqa: F401  (fixture)
from tests.test_persist import roundtrip
from guess import Session


@pytest.fixture
def big():
    rec = Recorder()
    sess = Session(rec)
    assert sess.run(f"makeFromGDF({str(SAMPLE)!r})"), rec.of("error")
    sess.rec = rec
    return sess


def counts(sess):
    return len(sess.graph._nodes), len(sess.graph._edges)


def test_collapse_expand_nested_and_undo(big):
    assert counts(big) == (402, 725)
    assert big.run("m = collapse(dept == 'dept3', 'three')")
    m = big.ns["m"]
    assert m.members == 9 and m.label == "three (9)" and big.node_record(m)["m"] == 1
    assert big.run("collapseBy(dept)")
    assert counts(big)[0] == 21
    assert big.run("expandAll()") and counts(big) == (402, 725)
    big.run("undo()")
    assert counts(big)[0] == 21
    big.run("undo(); undo()")
    assert counts(big) == (402, 725)
    assert not big.run("expand(v1)")


def test_groups_survive_save_and_load(s):
    s.run("collapse(dept == 'IT', 'it')")
    t = roundtrip(s)
    assert t.run("expand(it)") and sorted(t.graph._nodes) == ["al_x", "alice", "bob", "jane"]


def test_several_graphs(big):
    big.run("colorize(dept)")
    color = ev(big, "v4.color")
    assert big.run("subgraph(dept == 'dept3', 'three')")
    assert counts(big) == (9, 12) and ev(big, "v4.color") == color and ev(big, "graphNames()") == ["three", "main"]
    assert big.run("use('main')") and counts(big) == (402, 725)
    assert big.run("newGraph('empty')") and counts(big) == (0, 0)
    t = roundtrip(big)
    assert t.workspaces["current"] == "empty" and set(t.workspaces["stored"]) == {"three", "main"}
    assert t.run("use('three')") and counts(t) == (9, 12)
    assert not big.run("closeGraph('empty')")
    assert big.run("use('main'); closeGraph('empty')") and "empty" not in ev(big, "graphNames()")


def slices(rec):
    """A pie node's slices, as fractions of the circle (from its glyph's wedges)."""
    return [round(m[2] - m[1], 6) for m in rec.get("gl", {}).get("m", []) if m[0] == "w"]


def test_pie_border_bundle(big):
    assert big.run("pieNeighbors(dept)")
    p = slices(big.node_record(ev(big, "v4")))
    assert p and abs(sum(p) - 1) < 1e-6          # slices share the circle by neighbor count
    assert big.view.pie and big.view.legends
    assert big.run("pieChart([indegree, outdegree])") and slices(big.node_record(ev(big, "v4"))) == [0.5, 0.5]
    assert big.run("removePies()") and "gl" not in big.node_record(ev(big, "v4"))
    assert big.run("borderBy(dept)") and big.view.border_width == 2.5 and ev(big, "v4.strokecolor")
    assert big.run("louvainClusters(); bundleEdges(louvain_class)")
    assert len(big.graph.bends) > 20
    assert big.run("removeBundles()") and not big.graph.bends


def test_tree_and_label_adjust(big):
    assert big.run("treeLayout(v128)")
    v = ev(big, "v128")
    kids = [e.opposite(v) for e in v._inc.values()]
    assert all(k.y > v.y for k in kids if k is not v)
    assert big.run("treeLayout(horizontal=true)")
    big.run("g.nodes.labelvisible = true")
    assert big.run("labelAdjustLayout()")
    sn = _Snapshot(big.graph)
    half, off = _label_boxes(sn)
    B = sn.pos + sn.size / 2 + off
    ii, jj = _close_pairs(B, np.hypot(*half.T))
    d = B[ii] - B[jj]
    over = ((half[ii, 0] + half[jj, 0] - abs(d[:, 0])) > 0.5) & ((half[ii, 1] + half[jj, 1] - abs(d[:, 1])) > 0.5)
    assert not over.any()


def test_timeline(s):
    s.run("addRange(bob, '1-3'); addRange(alice, '2-5'); addRange(bob-alice, '2-3')")
    info = s.panel_data("timeline", "")
    assert info["min"] == 1 and info["max"] == 5 and info["steps"] == [1, 2, 3, 4, 5] and info["counts"][1] == 3
    assert s.run("showTime(4)")
    assert not ev(s, "bob.visible") and ev(s, "alice.visible") and ev(s, "jane.visible")
    s.run("addNodeField('year', INT, 0); bob.year = 2000; alice.year = 2005; jane.year = 2010; al_x.year = 2010")
    assert s.panel_data("timeline", "year")["counts"][-1] == 4
    assert s.run("showTime(2006, year)")
    assert ev(s, "(bob.visible, alice.visible, jane.visible)") == (True, True, False)
    assert s.run("showTime(2006, year, window=3)")
    assert ev(s, "(bob.visible, alice.visible)") == (False, True)


def test_slides(s):
    s.rec.clear()
    assert s.run("addSlide('first', camera=[1, 2, 3])")
    s.run("bob.color = red")
    assert s.run("addSlide('second')")
    assert s.rec.of("slides")[-1]["slides"] == [{"note": "first"}, {"note": "second"}]
    s.rec.clear()
    assert s.run("showSlide(0, 0)")
    assert s.rec.of("camera")[-1]["camera"] == [1, 2, 3]
    assert ev(s, "bob.color") == "cornflowerblue"
    assert ev(s, "slides()") == ["first", "second"]
    assert roundtrip(s).view.slides[1]["note"] == "second"
    assert s.run("removeSlide(0)") and ev(s, "slides()") == ["second"]


def test_connectors_with_fake_network(s, monkeypatch, tmp_path):
    pages = {
        "https://x.org/g.gexf": open(tmp_path / "x", "w").close() or """<gexf><graph><nodes><node id="a"/><node id="b"/></nodes><edges><edge source="a" target="b"/></edges></graph></gexf>""",
    }
    sparql_json = {"results": {"bindings": [
        {"source": {"type": "uri", "value": "http://www.wikidata.org/entity/Q1"}, "sourceLabel": {"type": "literal", "value": "Kant"},
         "target": {"type": "uri", "value": "http://www.wikidata.org/entity/Q2"}, "targetLabel": {"type": "literal", "value": "Hume"},
         "year": {"type": "literal", "value": "1781", "datatype": "http://www.w3.org/2001/XMLSchema#integer"}}]}}
    cx2 = [{"attributeDeclarations": [{"nodes": {"type": {"d": "string"}}}]},
           {"nodes": [{"id": 1, "v": {"name": "TP53", "type": "gene"}, "x": 10, "y": 20}, {"id": 2, "v": {"name": "MDM2"}}]},
           {"edges": [{"id": 5, "s": 1, "t": 2, "v": {"interaction": "binds"}}]},
           {"networkAttributes": [{"name": "p53 net"}]}]
    neo = {"results": [{"data": [{"graph": {"nodes": [{"id": "1", "labels": ["Person"], "properties": {"name": "Ann", "age": 30}},
                                                       {"id": "2", "labels": ["Person"], "properties": {"name": "Bo"}}],
                                             "relationships": [{"id": "9", "type": "KNOWS", "startNode": "1", "endNode": "2", "properties": {"since": 2001}}]}}]}],
           "errors": []}

    def fake(url, method="GET", body=None, headers=None):
        if url in pages:
            return pages[url]
        if "sparql" in url:
            return json.dumps(sparql_json)
        if "ndexbio" in url:
            return json.dumps(cx2)
        if "query/v2" in url:       # a Neo4j 4 server has no Query API: makeFromCypher falls back to tx/commit
            raise connectors.GuessError(f"{url}: HTTP 404 Not Found")
        if "tx/commit" in url:
            assert method == "POST" and headers["Authorization"].startswith("Basic ")
            return json.dumps(neo)
        raise AssertionError(url)

    monkeypatch.setattr(connectors, "http", fake)
    monkeypatch.setattr(connectors, "_QUERY_API", {})
    monkeypatch.chdir(tmp_path)
    assert s.run("makeFromURL('https://x.org/g.gexf')") and counts(s) == (2, 1)
    assert s.run("makeFromSPARQL('SELECT ...')"), s.rec.of("error")
    assert ev(s, "Q1.label") == "Kant" and ev(s, "g.edges[0].year") == "1781"
    assert s.run("makeFromNDEx('abc')")
    assert ev(s, "n1.label") == "TP53" and ev(s, "n1.type") == "gene" and ev(s, "(n1.x, n1.y)") == (10, 20)
    assert s.run("makeFromCypher('MATCH p=()-->() RETURN p', 'http://h:7474', 'neo4j', 'pw')")
    assert ev(s, "(n1.label, n1.kind, n1.age, n1.name_, n1.neo4j_id)") == ("Ann", "Person", 30, "Ann", "1")
    assert ev(s, "g.edges[0].type") == "KNOWS"
    s.rec.clear()
    assert s.run("installPackage('tqdm')") and s.rec.of("install")[-1]["name"] == "tqdm"


def test_neo4j_query_api_table_merge_write_and_login(s, monkeypatch):
    """Neo4j 5's Query API (202, {"data": {"fields", "values"}}; a path is a list of
    nodes and relationships), table results by key, merge=, writeToNeo4j, and a
    password from neo4jLogin that never reaches the code or the history."""
    E = "4:5b7f:"
    ann = {"elementId": E + "0", "labels": ["Person", "Actor"], "properties": {"name": "Ann", "x": 1}}
    bo = {"elementId": E + "1", "labels": ["Person"], "properties": {"name": "Bo"}}
    cy = {"elementId": E + "2", "labels": ["City"], "properties": {"title": "Oslo"}}
    knows = {"elementId": "5:5b7f:7", "startNodeElementId": E + "0", "endNodeElementId": E + "1",
             "type": "KNOWS", "properties": {"since": 2001}}
    lives = {"elementId": "5:5b7f:8", "startNodeElementId": E + "1", "endNodeElementId": E + "2",
             "type": "LIVES_IN", "properties": {}}
    answers = {"MATCH p": {"fields": ["p"], "values": [[[ann, knows, bo]]]},
               "MATCH (b)": {"fields": ["b", "r", "c"], "values": [[bo, lives, cy]]},
               "RETURN n.name": {"fields": ["name", "score"], "values": [["Ann", 0.5], ["Bo", 0.25], ["Zed", 1.0]]},
               "UNWIND": {"fields": ["written"], "values": [[3]]},
               "bad": None}
    sent = []

    def fake(url, method="GET", body=None, headers=None):
        assert url.startswith("http://h:7474/db/neo4j/query/v2") and method == "POST"
        req = json.loads(body)
        sent.append((req, headers))
        for k, data in answers.items():
            if k in req["statement"]:
                if data is None:
                    raise connectors.GuessError(f"{url}: HTTP 400 Bad Request " + json.dumps(
                        {"errors": [{"code": "Neo.ClientError.Statement.SyntaxError", "message": "Invalid input 'bad'"}]}))
                return json.dumps({"data": data, "bookmarks": ["FB:kcwQ"]})
        raise AssertionError(req)
    monkeypatch.setattr(connectors, "http", fake)
    monkeypatch.setattr(connectors, "_QUERY_API", {})
    monkeypatch.setattr(connectors, "_LOGINS", {})
    s.rec.clear()
    assert s.run("neo4jLogin('http://h:7474/', 'neo4j')")
    assert s.rec.of("neo4jLogin")[-1] == {"type": "neo4jLogin", "url": "http://h:7474", "user": "neo4j"}
    connectors.remember_login("http://h:7474", "neo4j", "s3cret")     # what the page's dialog sends
    assert s.run("makeFromCypher('MATCH p=()-->() RETURN p', 'http://h:7474')"), s.rec.of("error")
    assert sent[-1][1]["Authorization"] == "Basic bmVvNGo6czNjcmV0"      # neo4j:s3cret
    assert counts(s) == (2, 1)
    assert ev(s, "(n0.label, n0.kind, n0.name_, n0.x_, n0.neo4j_id)") == ("Ann", "Person:Actor", "Ann", 1, E + "0")
    assert ev(s, "(g.edges[0].type, g.edges[0].since, g.edges[0].neo4j_id)") == ("KNOWS", 2001, "5:5b7f:7")
    assert s.run("makeFromCypher('MATCH (b)-[r]->(c) RETURN b, r, c', 'http://h:7474', merge=true)")
    assert counts(s) == (3, 2) and ev(s, "n2.label") == "Oslo"
    assert s.run("makeFromCypher('MATCH (n) RETURN n.name AS name, n.score AS score', 'http://h:7474')")
    assert counts(s) == (3, 2) and ev(s, "(n0.score, n1.score, n2.score)") == (0.5, 0.25, None)
    assert s.run("w = writeToNeo4j([score], 'http://h:7474')") and ev(s, "w") == 3
    req = sent[-1][0]
    assert "elementId(n) = r.k" in req["statement"] and "SET n += r.p" in req["statement"]
    assert req["parameters"]["rows"] == [{"k": E + "0", "p": {"score": 0.5}}, {"k": E + "1", "p": {"score": 0.25}}]
    assert s.run("writeToNeo4j(score, 'http://h:7474', key=name_, user='neo4j', password='other')")
    assert "n[$prop] = r.k" in sent[-1][0]["statement"] and sent[-1][0]["parameters"]["prop"] == "name"
    assert sent[-1][0]["parameters"]["rows"][0] == {"k": "Ann", "p": {"score": 0.5}}
    assert sent[-1][1]["Authorization"] == "Basic bmVvNGo6b3RoZXI="       # neo4j:other
    s.rec.clear()
    assert not s.run("makeFromCypher('bad', 'http://h:7474')") and "Invalid input" in str(s.rec.of("error"))
    s.rec.clear()
    assert s.run("history()")
    shown = str(s.rec.msgs)
    assert "password='…'" in shown and "other" not in shown and "s3cret" not in shown


def test_graphql_connectors(s, monkeypatch):
    answer = {"data": {"repository": {"id": "R1", "__typename": "Repository", "name": "networkx", "stars": 9,
        "x": 3, "owner": {"login": "nx"}, "topics": ["graphs", "python"],
        "contributors": {"totalCount": 2, "pageInfo": {"hasNextPage": False}, "edges": [
            {"node": {"id": "U1", "__typename": "User", "login": "ann", "repos": {"nodes": [{"id": "R2", "name": "other"}]}}},
            {"role": "MAIN", "node": {"id": "U2", "__typename": "User", "name": {"full": "Bo B"}}}]}}}}
    schema = {"data": {"__schema": {"types": [
        {"name": "Query", "kind": "OBJECT", "fields": [{"name": "repo", "type": {"name": "Repo", "kind": "OBJECT"}}]},
        {"name": "Repo", "kind": "OBJECT", "fields": [
            {"name": "name", "type": {"name": None, "kind": "NON_NULL", "ofType": {"name": "String", "kind": "SCALAR"}}},
            {"name": "owners", "type": {"name": None, "kind": "LIST", "ofType": {"name": "User", "kind": "OBJECT"}}}]},
        {"name": "User", "kind": "OBJECT", "fields": []},
        {"name": "String", "kind": "SCALAR"}, {"name": "__Type", "kind": "OBJECT"}]}}}
    sent = []

    def fake(url, method="GET", body=None, headers=None):
        sent.append(headers)
        assert method == "POST"
        return json.dumps(schema if "__schema" in json.loads(body)["query"] else answer)
    monkeypatch.setattr(connectors, "http", fake)
    assert s.run("makeFromGraphQL('{ repository { id } }', 'https://api.x/graphql', token='t0k')"), s.rec.of("error")
    assert sent[-1]["Authorization"] == "Bearer t0k"
    assert counts(s) == (4, 3)
    assert ev(s, "(q1.label, q1.kind, q1.stars, q1.x_, q1.owner_login)") == ("networkx", "Repository", 9, 3, "nx")
    assert ev(s, "sorted((e.node1.label, e.node2.label, e.field) for e in g.edges)") == [
        ("ann", "other", "repos"), ("networkx", "Bo B", "contributors"), ("networkx", "ann", "contributors")]
    assert ev(s, "[e.role for e in g.edges if e.node2.label == 'Bo B']") == ["MAIN"]
    assert ev(s, "q1.contributors_totalCount") == 2
    assert json.loads(ev(s, "q1.topics")) == ["graphs", "python"]
    assert s.run("makeFromGraphQLSchema('https://api.x/graphql')"), s.rec.of("error")
    assert counts(s) == (3, 2)
    assert ev(s, "sorted((e.node1.label, e.node2.label, e.field, e.many) for e in g.edges)") == [
        ("Query", "Repo", "repo", False), ("Repo", "User", "owners", True)]
    answer = {"data": None, "errors": [{"message": "Bad credentials"}]}
    s.rec.clear()
    assert not s.run("makeFromGraphQL('{ x }', 'https://api.x/graphql')")
    assert "Bad credentials" in str(s.rec.of("error"))


def test_workspace_and_quiet_runs(s):
    s.run("hubs = (dept == 'IT')\nn_count = 4")
    ws = s.workspace()
    names = {v["name"]: v for v in ws["vars"]}
    assert names["hubs"]["value"] == "2 nodes" and names["hubs"]["items"][0][0] == "n"
    assert names["n_count"]["value"] == "4" and "VARCHAR" not in names
    before = len(s.executed), len(s.undo_stack)
    s.quiet_next = True
    assert s.run("bob.color = red")
    assert (len(s.executed), len(s.undo_stack)) == before


def test_charts_update_in_place(s):
    s.rec.clear()
    s.run("plotSizes(dept)")
    s.run("plotSizes(dept)")
    ids = [m["id"] for m in s.rec.of("chart")]
    assert len(ids) == 2 and ids[0] == ids[1]


def test_hive_layout(big):
    import math
    assert big.run("hiveLayout(dept, pagerank, axes=4)")
    guides = big.view.guides
    assert len(guides) == 4 and guides[-1]["label"].startswith("other")
    assert "pagerank" in big.view.guides_note
    # every node lies on one of the axis rays from the center
    angles = [math.atan2(g["y2"] - 500, g["x2"] - 500) for g in guides]
    for n in big.graph._nodes_list():
        cx, cy = n.x + n.width / 2 - 500, n.y + n.height / 2 - 500
        a = math.atan2(cy, cx)
        assert min(abs((a - b + math.pi) % (2 * math.pi) - math.pi) for b in angles) < 1e-6
    assert len(big.graph.bends) > 500
    from tests.test_persist import roundtrip
    assert len(roundtrip(big).view.guides) == 4
    # the sample graph is undirected: leaves / connectors / hubs by degree
    assert big.run("hiveLayout()")
    assert [g["label"].split(" (")[0] for g in big.view.guides] == ["leaves", "connectors", "hubs"]
    big.run("makeSimpleDirectedRandom(30, 60)")
    assert big.run("hiveLayout()")
    assert [g["label"].split(" (")[0] for g in big.view.guides] == ["sources", "hubs", "sinks"]
    assert big.run("gemLayout()") and big.view.guides == [] and not big.graph.bends
    assert not big.run("hiveLayout(dept, transform='cubic')")


def test_new_graph_drops_old_overlays(big, tmp_path):
    assert big.run("hiveLayout(dept); colorize(dept); legendFor(dept); encircle(dept == 'dept1', 'hull'); pieNeighbors(dept)")
    assert big.view.guides and big.view.legends and big.view.hulls and big.view.pie
    big.run("curvedEdges(); select(dept == 'dept1')")
    assert big.run(f"makeFromGDF({str(SAMPLE)!r})")
    v = big.view
    assert v.guides == [] and v.guides_note == "" and v.legends == {} and v.hulls == {} and v.pie is None
    assert v.drag == {} and len(ev(big, "sel")) == 0
    assert v.curvature > 0                       # display preferences stay
    big.run("undo()")                            # undoing the load brings them back
    assert big.view.guides and big.view.legends and big.view.hulls
    # a saved session restores its own legends after the clear
    f = tmp_path / "s.guess"
    assert big.run(f"saveSession({str(f)!r})")
    assert big.run("makeSimpleRandom(5, 4)") and not big.view.legends
    assert big.run(f"makeFromSession({str(f)!r})") and big.view.legends and big.view.guides


def test_set_nodes_and_edges(s):
    heavy = ev(s, "(freq > 9).nodes")             # bob-alice (10), bob->jane (30)
    assert sorted(n._name for n in heavy) == ["alice", "bob", "jane"]
    assert len(ev(s, "(dept == 'IT').edges")) == 4    # every edge touching bob or alice
    assert [n._name for n in ev(s, "(dept == 'IT').nodes")] == ["bob", "alice"]
    assert s.run("(freq > 9).nodes.color = red") and ev(s, "jane.color") == "red"
    s.run("setEdgeColorMode('mixed')")
    s.rec.clear()
    s.run("(freq > 9).color = blue")
    assert "setEdgeColorMode" in "".join(m["text"] for m in s.rec.of("text"))


def test_pie_from_list_field(big):
    # one text field holding a list per node: slice k is the k-th value
    assert big.run("Node.shares = ''\nv4.shares = [12, 21, 12]\nv5.shares = '3, 1'"), big.rec.of("error")
    assert ev(big, "v4.shares") == "12,21,12"
    assert big.run("pieChart(shares)"), big.rec.of("error")
    assert slices(big.node_record(ev(big, "v4"))) == [round(12 / 45, 6), round(21 / 45, 6), round(12 / 45, 6)]
    assert slices(big.node_record(ev(big, "v5"))) == [0.75, 0.25]          # an empty slice isn't drawn
    assert slices(big.node_record(ev(big, "v6"))) == []     # no list: drawn plainly
    assert big.view.pie["labels"] == ["shares[0]", "shares[1]", "shares[2]"]
    assert len(big.view.pie["colors"]) == 3                             # one color per slice
    assert big.run("pieChart(shares, labels=['a', 'b', 'c'], palette=[red, green, blue])")
    assert big.view.pie["labels"] == ["a", "b", "c"]
    # mistakes say what to do
    assert not big.run("pieChart([shares, indegree])")
    assert not big.run("Node.empty = ''\npieChart(empty)")
    assert big.run("removePies()")


def test_edge_line_styles_and_arrowheads(big, tmp_path):
    e = ev(big, "g.edges[0]")
    rec = big.edge_record(e)
    assert "st" not in rec and "ah" not in rec                  # defaults send nothing
    assert big.run("g.edges[0].linestyle = 'Dashed'\ng.edges[0].arrowhead = 'swept'"), big.rec.of("error")
    rec = big.edge_record(e)
    assert rec["st"] == "dashed" and rec["ah"] == "swept"
    assert not big.run("g.edges[0].linestyle = 'zigzag'")
    assert "solid, dashed" in big.rec.of("error")[-1]["summary"]
    assert not big.run("g.edges[0].arrowhead = 'arrow'")
    # one per value, the most common value first
    assert big.run("lineStyleBy(directed)\narrowheadBy(directed)"), big.rec.of("error")
    styles = {x.linestyle for x in big.graph._edges_list()}
    assert styles <= {"solid", "dashed"} and len(styles) == len({x._directed for x in big.graph._edges_list()})
    assert not big.run("lineStyleBy(dept)")                     # a node field
    # saved with the session
    assert big.run("g.edges[1].linestyle = 'flow'")
    t = roundtrip(big)
    assert t.graph._edges_list()[1].linestyle == "flow"
    # Graphviz arrowheads and styles map both ways
    p = tmp_path / "d.dot"
    p.write_text('digraph { a -> b [arrowhead=vee, style="dashed,bold"]; b -> c [arrowhead=odot]; c -> a }')
    assert big.run(f"makeFromFile({str(p)!r})"), big.rec.of("error")
    es = {(x._n1._name, x._n2._name): x for x in big.graph._edges_list()}
    assert (es["a", "b"].arrowhead, es["a", "b"].linestyle) == ("swept", "dashed")
    assert es["b", "c"].arrowhead == "circle" and es["c", "a"].arrowhead == "triangle"
    from guess import dot
    out = dot.write_dot(big.graph)
    assert 'arrowhead="vee"' in out and 'style="dashed"' in out and 'arrowhead="dot"' in out
