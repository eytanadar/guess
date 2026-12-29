"""Measures for sports (passing) networks: in/out strength, 1/weight path
centralities, stress, subgraph and Laplacian centrality, directed density,
weighted centralization, flow centrality, pass motifs and the shadowed-field note."""
import math

import networkx as nx
import pytest

from tests.test_egostats import STAR, _graph
from tests.test_twomode import val


def _weighted(edges, directed=False):
    """edges: (a, b, weight[, directed]) -> session."""
    s = _graph([])
    s.run("addEdgeField('weight', DOUBLE, 1.0)")
    for a, b, w, *d in edges:
        for n in (a, b):
            if n not in s.graph._nodes:
                s.run(f"addNode({n!r})")
        kind = "Directed" if (d[0] if d else directed) else ""
        s.run(f"__e = add{kind}Edge({a}, {b})\n__e.weight = {w}")
    return s


def _vals(s, field, names):
    return [val(s, f"{n}.{field}") for n in names]


def test_in_and_out_strength_count_undirected_edges_both_ways():
    s = _weighted([("a", "b", 2, True), ("b", "c", 3, True), ("c", "a", 1, False)])
    assert _vals(s, "instrength", "abc") == [1, 2, 4]
    assert _vals(s, "outstrength", "abc") == [3, 3, 1]
    assert _vals(s, "strength", "abc") == [3, 5, 4]


def test_weighted_paths_treat_strong_ties_as_short():
    s = _weighted([("a", "b", 1), ("b", "c", 1), ("a", "c", 0.25)])
    assert _vals(s, "wbetweenness", "abc") == pytest.approx([0, 1, 0])
    assert _vals(s, "betweenness", "abc") == pytest.approx([0, 0, 0])        # hops: a-c is direct
    assert _vals(s, "wcloseness", "abc") == pytest.approx([2 / 3, 1, 2 / 3])
    s = _weighted([("a", "b", 1), ("b", "c", 1), ("a", "c", 0)])             # weight 0: no tie
    assert val(s, "b.wbetweenness") == pytest.approx(1)


def test_stress_counts_shortest_paths_through_a_node():
    s = _graph(STAR)
    assert _vals(s, "stress", "abcde") == [6, 0, 0, 0, 0]
    s = _graph([("a", "b"), ("b", "c")], directed=True)
    assert _vals(s, "stress", "abc") == [0, 1, 0]
    pairs = [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("d", "e")]
    s = _graph(pairs)
    assert _vals(s, "stress", "abd") == [1, 2, 5]
    G = nx.Graph(pairs)                                                       # brute force
    want = {v: sum(v in p[1:-1] for x in G for y in G if x < y for p in nx.all_shortest_paths(G, x, y))
            for v in G}
    assert _vals(s, "stress", "abcde") == [want[v] for v in "abcde"]


def test_subgraph_and_laplacian_centrality():
    s = _graph([("a", "b")])
    assert _vals(s, "subgraph_centrality", "ab") == pytest.approx([math.cosh(1)] * 2)
    s = _graph([("a", "b"), ("b", "c")])
    assert _vals(s, "laplacian_centrality", "abc") == pytest.approx([0.6, 1, 0.6])     # Qi et al.'s path example
    s = _weighted([("a", "b", 2), ("b", "c", 1)])
    assert _vals(s, "laplacian_centrality", "abc") == pytest.approx([20 / 24, 1, 8 / 24])


def test_density_respects_direction():
    s = _graph([("a", "b"), ("b", "c")], directed=True)
    assert val(s, "density()") == pytest.approx(2 / 6)
    s.run("addDirectedEdge(a, b)\naddDirectedEdge(c, b)")                     # parallel arc counts once
    assert val(s, "density()") == pytest.approx(3 / 6)
    assert val(s, "density()") == pytest.approx(nx.density(nx.DiGraph([("a", "b"), ("b", "c"), ("c", "b")])))
    s = _graph([("a", "b"), ("b", "c")])
    assert val(s, "density()") == pytest.approx(2 / 3)
    s = _graph([("a", "b")], directed=True)
    s.run("addNode('c')\naddEdge(b, c)")                                    # mixed: undirected links both ways
    assert val(s, "density()") == pytest.approx(3 / 6)


def test_centralization_of_weighted_degree():
    s = _weighted([(x, "a", 1, True) for x in "bcde"])
    assert val(s, "centralization(instrength)") == pytest.approx(1)
    assert val(s, "centralization(outstrength)") == pytest.approx(1 / 16)
    s = _weighted([("a", x, 2) for x in "bcde"])
    assert val(s, "centralization(strength)") == pytest.approx(1)


def _passes(s):
    # chain 1: a b c a b with a shot; chain 2: d a d; chain 3: a b, then a gap, c d c d
    log = [(1, 1, "a", "b", 0), (1, 2, "b", "c", 0), (1, 3, "c", "a", 0), (1, 4, "a", "b", 1),
           (2, 1, "d", "a", 0), (2, 2, "a", "d", 0),
           (3, 1, "a", "b", 0), (3, 2, "c", "d", 0), (3, 3, "d", "c", 0), (3, 4, "c", "d", 0)]
    s.run("addEdgeField('possession', INT, 0)\naddEdgeField('seq', INT, 0)\naddEdgeField('shot', INT, 0)")
    for p, q, a, b, shot in reversed(log):                                   # added out of order on purpose
        s.run(f"__e = addDirectedEdge({a}, {b})\n__e.possession = {p}\n__e.seq = {q}\n__e.shot = {shot}")


def test_flow_centrality_and_pass_motifs():
    s = _graph([("a", "b"), ("c", "d")], directed=True)
    s.run("for e in list(g.edges): removeEdge(e)")
    _passes(s)
    val(s, "flowCentrality(possession)")
    assert _vals(s, "flow", "abcd") == pytest.approx([1, 2 / 3, 2 / 3, 2 / 3])
    val(s, "flowCentrality(possession, outcome=shot)")
    assert _vals(s, "flow", "abcd") == pytest.approx([1, 1, 1, 0])
    val(s, "flowCentrality(possession, outcome=shot, success=[0], name='flow0')")
    assert _vals(s, "flow0", "abcd") == pytest.approx([1, 2 / 3, 2 / 3, 2 / 3])   # every chain has a pass without a shot
    m = val(s, "passMotifs(possession, seq)")
    assert m == {"ABAB": 1, "ABAC": 0, "ABCA": 2, "ABCB": 0, "ABCD": 0}
    assert s.emit.of("out")[-1]["segs"][0]["tbl"]["cols"] == ["pattern", "count", "share"]
    assert val(s, "passMotifs(possession, seq, length=2, show=false)") == {"ABA": 3, "ABC": 3}


def test_field_hidden_by_a_command_or_builtin_says_how_to_reach_it(tmp_path):
    p = tmp_path / "e.csv"
    p.write_text("Source,Target,match,round\na,b,1,2\nb,c,3,4\n")
    s = _graph([])
    s.emit.msgs.clear()
    assert s.run(f"makeFromCSV({str(p)!r})"), s.emit.of("error")
    text = "".join(m["text"] for m in s.emit.of("text"))
    assert "the field match is hidden by the command match(): use Edge.match" in text
    assert "the field round is hidden by Python's round()" in text
    assert val(s, "[e.match for e in g.edges]") == [1, 3] and val(s, "Edge.round").name == "round"


def test_node_anova_reports_eta2():
    s = _graph(STAR)
    s.run("addNodeField('grp', VARCHAR, 'x')\na.grp = 'y'\nb.grp = 'y'")
    out = val(s, "nodeAnova(degree, grp, permutations=10)")
    assert out["eta2"] == out["r2"]


def test_show_source_sends_code_of_commands_and_computed_fields():
    from guess import Session
    out, errs, shown = [], [], []

    def emit(m):
        if m.get("type") == "text":
            out.append(m.get("text", ""))
        elif m.get("type") == "error":
            errs.append(m.get("text"))
        elif m.get("type") == "source":
            shown.append(m)
    s = Session(emit)
    s.run('makeSample("karate")')
    assert s.run("showSource(hub)")
    codes = [p["code"] for p in shown[-1]["parts"]]
    assert '"hub": lambda g: _hits(g)[0],' in codes[0] and codes[1].startswith("def _hits(graph, weighted=False):")   # wrapper followed
    assert shown[-1]["title"] == "showSource(hub)"
    assert s.run("showSource(kCore)")
    assert shown[-1]["parts"][0]["code"].startswith("@cmd\ndef kCore(k):") and "igraph" in shown[-1]["note"]
    out.clear()
    assert s.run("showSource(kCore, show=false)")
    assert "def kCore(k):" in "".join(out) and len(shown) == 2
    assert not s.run("showSource(club)")
    assert "field of the data" in errs[-1]
    out.clear()
    s.run("help(pagerank)")
    assert "showSource(pagerank)" in "".join(out)
