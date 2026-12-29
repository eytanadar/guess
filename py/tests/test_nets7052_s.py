"""Batch S of docs/NETS7052_PLAN.md: networkx's conventions for degree and the link-analysis
fields, the CSV and edge-list readers, sbmClusters' description length and small fixes."""
import math

import networkx as nx
import pytest
from networkx.algorithms.link_analysis.hits_alg import _hits_python
from networkx.algorithms.link_analysis.pagerank_alg import _pagerank_python

from guess import Session
from tests.test_gython import Recorder


def _s():
    rec = Recorder()
    s = Session(rec)
    s.rec = rec
    return s


def ev(s, code):
    assert s.run(f"__r = {code}"), s.rec.of("error")
    return s.ns["__r"]


def texts(s, code):
    s.rec.msgs.clear()
    assert s.run(code), s.rec.of("error")
    return "".join(m.get("text", "") for m in s.rec.msgs if m.get("type") == "text")


def test_self_loop_counts_two_toward_degree():
    s = _s()
    assert s.run("addEdge('a', 'a', weight=3)\naddEdge('a', 'b', weight=1)\n"
                 "addDirectedEdge('c', 'c')\naddDirectedEdge('c', 'd')")
    # nx.MultiGraph([('a','a'),('a','b')]).degree('a') == 3; in a MultiDiGraph a loop is 1 in and 1 out
    assert ev(s, "(a.degree, a.totaldegree, b.degree, a.strength)") == (3, 3, 1, 7.0)
    assert ev(s, "(c.degree, c.indegree, c.outdegree, d.indegree)") == (3, 1, 2, 1)
    assert ev(s, "sum(n.degree for n in g.nodes)") == 2 * ev(s, "len(g.edges)")


def test_link_analysis_fields_unweighted_and_weighted_twins():
    s = _s()
    assert s.run("makeSample('karate')")
    G = nx.Graph()
    for e in s.graph._edges_list():
        G.add_edge(e._n1._name, e._n2._name, weight=float(e._vals.get("weight", 1.0)))
    assert len({d["weight"] for *_e, d in G.edges(data=True)}) > 1        # the sample is weighted
    ref = {"eigenvector": nx.eigenvector_centrality(G, max_iter=1000, tol=1e-10, weight=None),
           "weigenvector": nx.eigenvector_centrality(G, max_iter=1000, tol=1e-10, weight="weight"),
           "pagerank": _pagerank_python(G, weight=None, tol=1e-12),
           "wpagerank": _pagerank_python(G, weight="weight", tol=1e-12)}
    h, a = _hits_python(nx.DiGraph(nx.Graph(G.edges())), max_iter=1000, tol=1e-12)    # weights would count
    ref.update(hub=h, authority=a)
    for field, want in ref.items():
        got = {n._name: getattr(n, field) for n in s.graph._nodes_list()}
        assert got == pytest.approx(want, abs=1e-6), field
    assert ev(s, "n0.whub") != pytest.approx(ev(s, "n0.hub"))


def test_csv_without_header_reads_the_node_table_too(tmp_path):
    (tmp_path / "e.csv").write_text("0,1\n1,2\n")
    (tmp_path / "n.csv").write_text("0,alpha,x\n1,beta,y\n2,gamma,z\n")
    s = _s()
    assert s.run(f"makeFromCSV({str(tmp_path / 'e.csv')!r}, nodes={str(tmp_path / 'n.csv')!r}, header=false)"), \
        s.rec.of("error")
    assert ev(s, "[(n.name, n.col1, n.col2) for n in g.nodes]") == [("0", "alpha", "x"), ("1", "beta", "y"),
                                                                    ("2", "gamma", "z")]
    # a node table alone, header=false and id=: adds to the graph's nodes, doesn't replace the graph
    (tmp_path / "more.csv").write_text("2,7\n3,8\n")
    assert s.run(f"makeFromCSV({str(tmp_path / 'more.csv')!r}, header=false, id=0)"), s.rec.of("error")
    assert ev(s, "(len(g.nodes), len(g.edges), g.nodes['2'].col1)") == (4, 2, "7")    # col1 is text already
    # header-less edge table: columns numbered as source= numbers them
    (tmp_path / "t.csv").write_text("100,a,b\n200,b,c\n")
    assert s.run(f"makeFromCSV({str(tmp_path / 't.csv')!r}, header=false, source=1, target=2)")
    assert ev(s, "sorted(e.col0 for e in g.edges)") == [100, 200]


def test_incidence_matrix_reads_two_mode(tmp_path):
    (tmp_path / "rev.csv").write_text(",Lodge,Caucus,Party\nAdams,0,1,1\nRevere,1,1,1\nWarren,0,0,1\nOtis,0,0,0\n")
    s = _s()
    out = texts(s, f"makeFromCSV({str(tmp_path / 'rev.csv')!r})")
    assert "two-mode" in out
    assert ev(s, "(len(g.nodes), len(g.edges))") == (7, 6)
    assert ev(s, "sorted(n.name for n in g.nodes if n.kind == 'column')") == ["Caucus", "Lodge", "Party"]
    assert ev(s, "Otis.kind") == "row"


def test_edge_list_keeps_unicode_line_separators_in_names(tmp_path):
    f = tmp_path / "w.edges"
    f.write_text("hi\u2029e:ma bo\na b\n", encoding="utf-8")
    s = _s()
    assert s.run(f"makeFromEdgeList({str(f)!r})")
    assert ev(s, "len(g.nodes)") == 4


def test_edge_list_parallel_lines_and_simplify_last(tmp_path):
    f = tmp_path / "f.edges"
    f.write_text("a b 1\nb a 5\na c 2\na c 3\nc c 1\n")
    s = _s()
    assert "2 repeat a pair" in texts(s, f"makeFromEdgeList({str(f)!r})")
    assert s.run("simplify('last', loops=false)")
    G = nx.read_edgelist(str(f), data=[("weight", float)])
    assert ev(s, "len(g.edges)") == G.number_of_edges() == 3
    assert ev(s, "sorted((min(e.node1.name, e.node2.name), max(e.node1.name, e.node2.name), e.weight) "
                 "for e in g.edges)") == \
        sorted((min(a, b), max(a, b), d["weight"]) for a, b, d in G.edges(data=True))


def test_partition_count_and_sbm_description_length():
    s = _s()
    assert s.run("makeSample('karate')")
    # graph-tool: minimize_blockmodel_dl(karate, state_args=dict(deg_corr=True)).entropy() = 222.89013 (B = 1)
    b = ev(s, "sbmClusters(1)")
    assert b.dl == pytest.approx(222.8901, abs=1e-3)

    def q(m, n):                                      # partitions of m into at most n parts, exactly
        P = [[1] * (n + 1)] + [[0] * (n + 1) for _ in range(m)]
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                P[i][j] = P[i][j - 1] + (P[i - j][j] if i >= j else 0)
        return P[m][n]
    # B = 1 by hand: partition + edges + adjacency + degrees (karate, 34 nodes, 78 edges)
    ks = [len(n._inc) for n in s.graph._nodes_list()]
    lf = lambda x: math.lgamma(x + 1)                 # noqa: E731
    hand = (math.log(34) + lf(156) - 78 * math.log(2) - lf(78) - sum(map(lf, ks))
            + math.log(q(156, 34)) + lf(34) - sum(lf(ks.count(k)) for k in set(ks)))
    assert b.dl == pytest.approx(hand, abs=1e-4)
    # an easy planted graph: the spectral start finds it for count=3 too
    for seed in range(1, 5):
        assert s.run(f"makeBlockModel([50] * 3, .125, .005, seed={seed});\nsbmClusters(3)")
        assert ev(s, "compareClusters(sbm_class, block, method='nmi')") > 0.95


def test_small_fixes(tmp_path):
    s = _s()
    (tmp_path / "n.csv").write_text("Id,_0\na,5\n")
    assert s.run(f"addNode('a')\nmakeFromCSV({str(tmp_path / 'n.csv')!r})")
    assert ev(s, "a._0") == 5
    assert ev(s, "addNode('b', website='b.org').website") == "b.org"
    assert s.run("makeBlockModel([10, 10], .5, .05, seed=1);")
    r = ev(s, "blockDensity(block, permutations=0)")
    assert r["permutations"] == 0 and "p" not in r and r["difference"] > 0
    assert not s.run("assortativity(block, categorical=block)")
    assert "categorical=" in s.rec.of("error")[-1]["text"]
    assert texts(s, "rewire(seed=1);") == ""
    out = texts(s, "for i in range(6):\n    makeBarabasiAlbert(20, 2)")
    assert out.count("generated") == 3 and "hidden" in out
    assert not s.run("list(g.nodes)[0].node1")
    assert "node2" not in s.rec.of("error")[-1]["text"]
