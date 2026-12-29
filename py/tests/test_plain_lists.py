"""Edge and adjacency lists as A First Course in Network Science ships them (SNAP/networkx
text files, often gzipped). Reference counts are networkx 3.x's, e.g.
    nx.read_edgelist(path)  /  nx.read_adjlist(path)  /  nx.read_graphml(path)
on the same small files."""
import gzip

from tests.test_gython import s  # noqa: F401  (fixture)


def _counts(s):
    return len(s.graph._nodes), len(s.graph._edges)


def _load(s, code):
    assert s.run(code), s.rec.of("error")
    return _counts(s)


def test_comment_lines_with_commas_dont_make_a_csv(s, tmp_path):
    f = tmp_path / "enron.edges"
    f.write_text("# Unweighted, undirected\n17 1\n72 1\n17 72\n")
    # nx.read_edgelist: 3 nodes, 3 edges
    assert _load(s, f"makeFromFile({str(f)!r})") == (3, 3)
    assert _load(s, f"makeFromCSV({str(f)!r})") == (3, 3)
    f.write_text("# directed, weighted\n67 3 2.832627E+03\n67 4 1.313124E+03\n3 4 2\n")
    assert _load(s, f"makeFromFile({str(f)!r}, directed=true)") == (3, 3)
    assert all(e._directed for e in s.graph._edges_list())
    assert sorted(e.weight for e in s.graph._edges_list()) == [2.0, 1313.124, 2832.627]


def test_third_column_that_isnt_a_number(s, tmp_path):
    f = tmp_path / "flights.edges"
    f.write_text("RDD SFO {}\nSFO LAX {}\nLAX RDD {}\nEUG SFO {}\n")
    # nx.read_edgelist: 4 nodes, 4 edges
    assert _load(s, f"makeFromFile({str(f)!r})") == (4, 4)
    assert "{}" not in s.graph._nodes
    f.write_text("a b {'weight': 2.5, 'kind': 'x'}\nb c {'weight': 1}\n")
    assert _load(s, f"makeFromEdgeList({str(f)!r})") == (3, 2)
    assert sorted((e.weight, e.kind) for e in s.graph._edges_list()) == [(1.0, None), (2.5, "x")]
    # string ids, then a number: the weight (retweet-digraph, IMDB costar)
    f.write_text("n1 n15743 1\nn1 n5410 1\nn15743 n7114 6\n")
    assert _load(s, f"makeFromFile({str(f)!r}, directed=true)") == (4, 3)
    assert sorted(e.weight for e in s.graph._edges_list()) == [1.0, 1.0, 6.0]


def test_hash_header(s, tmp_path):
    f = tmp_path / "email.edges"
    f.write_text("#Source\tTarget\tWeight\n1000\t966\t2\n100\t100\t1\n966\t100\t5\n")
    # nx.read_weighted_edgelist(f, create_using=nx.DiGraph): 3 nodes, 3 edges
    assert _load(s, f"makeFromFile({str(f)!r}, directed=true)") == (3, 3)
    assert "#Source" not in s.graph._nodes and "Target" not in s.graph._nodes
    assert sorted(e.weight for e in s.graph._edges_list()) == [1.0, 2.0, 5.0]
    assert _load(s, f"makeFromEdgeList({str(f)!r}, directed=true)") == (3, 3)


def test_adjlist_with_single_name_lines(s, tmp_path):
    f = tmp_path / "friends.adjlist"
    f.write_text("George Frank Dennis\nDennis Claire Esther\nClaire Frank Alice Esther\nBob Alice\nFrank Alice\nAlice\nEsther\nShelly\n")
    # nx.read_adjlist: 8 nodes, 9 edges
    assert _load(s, f"makeFromFile({str(f)!r})") == (8, 9)
    assert _load(s, f"makeFromAdjList({str(f)!r})") == (8, 9)
    assert _load(s, f"makeFromCSV({str(f)!r}, header=false)") == (8, 9)
    assert "col1" not in s.graph._nodes
    f.write_text("% made by hand\n1 2 3\n2 3 % three\n")
    # an adjacency list of numbers is still one: nx.read_adjlist(f, comments="%"): 3 nodes, 3 edges
    assert _load(s, f"makeFromAdjList({str(f)!r}, comments='%', directed=true)") == (3, 3)


def test_edge_list_options(s, tmp_path):
    f = tmp_path / "e.txt"
    f.write_text("// pairs\na;b;3\nb;c;4 // heavy\nc\n")
    # nx.read_edgelist(f, comments="//", delimiter=";", data=[("weight", float)]): 3 nodes, 2 edges
    assert _load(s, f"makeFromEdgeList({str(f)!r}, comments='//', delimiter=';')") == (3, 2)
    assert sorted(e.weight for e in s.graph._edges_list()) == [3.0, 4.0]


def test_gzipped_files_open_with_their_own_reader(s, tmp_path):
    gml = tmp_path / "air.graphml.gz"
    gml.write_bytes(gzip.compress(
        b'<?xml version="1.0"?><graphml xmlns="http://graphml.graphdrawing.org/xmlns">'
        b'<key attr.name="name" attr.type="string" for="node" id="d0"/><graph edgedefault="undirected">'
        b'<node id="IND"><data key="d0">Indianapolis</data></node><node id="ORD"><data key="d0">O\'Hare</data></node>'
        b'<edge source="IND" target="ORD"/></graph></graphml>'))
    # nx.read_graphml: 2 nodes, 1 edge (nodes IND and ORD, with name attributes)
    assert _load(s, f"makeFromGraphML({str(gml)!r})") == (2, 1)
    assert {n._name: n.graphml_id for n in s.graph._nodes_list()} == {"Indianapolis": "IND", "O'Hare": "ORD"}
    assert not s.run(f"makeFromFile({str(gml)!r}, directed=true)")       # GraphML says its own direction
    edges = tmp_path / "air.edges.gz"
    edges.write_bytes(gzip.compress(b"IND ORD {}\nORD ATL {}\n"))
    for cmd in ("makeFromCSV", "makeFromEdgeList", "makeFromFile"):
        assert _load(s, f"{cmd}({str(edges)!r})") == (3, 2), cmd


def test_graphml_repeated_names_stay_names(s, tmp_path):
    f = tmp_path / "w.graphml"
    f.write_text('<?xml version="1.0"?><graphml xmlns="http://graphml.graphdrawing.org/xmlns">'
                 '<key attr.name="name" attr.type="string" for="node" id="d0"/><graph edgedefault="undirected">'
                 '<node id="n1"><data key="d0">Woman</data></node><node id="n2"><data key="d0">Woman</data></node>'
                 '<node id="n3"><data key="d0">Valjean</data></node>'
                 '<edge source="n1" target="n3"/><edge source="n2" target="n3"/></graph></graphml>')
    # nx.read_graphml: 3 nodes, 2 edges
    assert _load(s, f"makeFromGraphML({str(f)!r})") == (3, 2)
    assert sorted((n._name, n.label) for n in s.graph._nodes_list()) == \
        [("Valjean", "Valjean"), ("Woman", "Woman"), ("Woman_2", "Woman")]
    assert any("Woman_2" in str(m) for m in s.rec.msgs)
