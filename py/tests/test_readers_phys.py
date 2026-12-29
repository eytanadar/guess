"""Readers fixed after the PHYS 7332 / R book check (docs/archive/PHYS7332_PLAN.md batch BA)."""
import math

import numpy as np

from tests.test_gython import ev, s  # noqa: F401  (fixture)


def run(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")
    return " ".join(m["text"] for m in s.rec.of("text"))


def edges(g):
    return sorted((e._n1._name, e._n2._name, e._directed) for e in g._edges_list())


def test_space_separated_table_with_a_header(s, tmp_path):
    f = tmp_path / "lang.txt"
    f.write_text("# languages\nLanguage Region Meaning Word\nA north water wa|b\nB south water wo\nA north fire fi\n")
    for extra in ("", ", delimiter=' '"):
        run(s, f"makeFromCSV({str(f)!r}, source='Meaning', target='Word'{extra})")
        assert set(s.graph._nodes) == {"fi", "fire", "wa|b", "water", "wo"} and len(s.graph._edges) == 3
    t = tmp_path / "tilde.txt"
    t.write_text("Meaning~Word\nwater~wa\nfire~fi\n")
    assert not s.run(f"makeFromCSV({str(t)!r}, source='Meaning', target='Word')")
    assert "delimiter=" in s.rec.of("error")[-1]["summary"]
    run(s, f"makeFromCSV({str(t)!r}, source='Meaning', target='Word', delimiter='~')")
    assert edges(s.graph) == [("fire", "fi", False), ("water", "wa", False)]


def test_r_matrix_na_rows_and_direction(s, tmp_path):
    # R's write.csv of a 0/1 matrix: a blank corner, numeric labels; not symmetric
    r = tmp_path / "r.csv"
    r.write_text('"","1","2","3"\n"1",0,1,0\n"2",1,0,1\n"3",1,0,0\n')
    want = [("1", "2", True), ("2", "1", True), ("2", "3", True), ("3", "1", True)]   # nx.from_numpy_array(A, create_using=nx.DiGraph)
    run(s, f"makeFromMatrix({str(r)!r})")
    assert edges(s.graph) == want
    out = run(s, f"makeFromCSV({str(r)!r})")
    assert edges(s.graph) == want and "isn't symmetric" in out
    run(s, f"makeFromCSV({str(r)!r}, directed=false)")
    assert all(not e._directed for e in s.graph._edges_list())
    # NA: no tie; b's row is all NA off the diagonal, so b didn't answer
    m = tmp_path / "na.csv"
    m.write_text(",a,b,c\na,0,1,NA\nb,NA,NA,NA\nc,1,1,0\n")
    for cmd in ("makeFromCSV", "makeFromMatrix"):
        out = run(s, f"{cmd}({str(m)!r})")
        assert edges(s.graph) == [("a", "b", True), ("c", "a", True), ("c", "b", True)], cmd
        assert {v._name: v.respondent for v in s.graph._nodes_list()} == {"a": True, "b": False, "c": True}
        assert "4 NA cells" in out and "1 all-NA rows" in out


def test_in_memory_matrices_lists_and_dicts(s):
    run(s, "import numpy as np\nmakeFromMatrix(np.array([[0, 1, 1], [1, 0, 0], [1, 0, 0]]))")
    assert sorted(s.graph._nodes) == ["0", "1", "2"]               # as nx.from_numpy_array numbers them
    run(s, "makeFromEdgeList([(0, 1), (1, 2), (2, 0)])")
    assert edges(s.graph) == [("0", "1", False), ("1", "2", False), ("2", "0", False)]
    run(s, "makeFromEdgeList([(0, 1, 2.5), (1, 2, 1)])")
    assert sorted(e.weight for e in s.graph._edges_list()) == [1.0, 2.5]
    run(s, "makeFromAdjList({0: [1, 2], 1: [2], 3: []})")
    assert (len(s.graph._nodes), len(s.graph._edges)) == (4, 3)   # nx.from_dict_of_lists: 4 nodes, 3 edges


def test_edge_list_split_by_commas(s, tmp_path):
    f = tmp_path / "e.csv"
    f.write_text("from,to\na,b\nb,c\n")
    out = run(s, f"makeFromEdgeList({str(f)!r})")
    assert edges(s.graph) == [("a", "b", False), ("b", "c", False)] and "split by commas" in out


def test_na_in_a_node_table_is_missing(s, tmp_path):
    e, n = tmp_path / "e.csv", tmp_path / "n.csv"
    e.write_text("Source,Target\na,b\n")
    n.write_text("Id,grp,age\na,x,NA\nb,NA,3\n")
    run(s, f"makeFromCSV({str(e)!r}, {str(n)!r})")
    a, b = s.graph._nodes["a"], s.graph._nodes["b"]
    assert (a.grp, b.grp, b.age) == ("x", None, 3) and a.age is None


def test_ego_data_with_a_dotted_field(s):
    run(s, "e = egoData([{'egoID': 1, 'age.years': 30}], [{'egoID': 1, 'alterID': 1, 'age.years': 40}])\n"
           "makeFromEgoData(e)")
    assert sorted(v.age_years for v in s.graph._nodes_list()) == [30, 40]


def test_spells_by_position(s, tmp_path):
    f = tmp_path / "sp.csv"
    f.write_text("start_time,end_time,send_col,receive_col\n0,2,a,b\n1,3,b,c\n")
    run(s, f"makeFromSpells({str(f)!r}, directed=true)")
    g = s.graph
    assert edges(g) == [("a", "b", True), ("b", "c", True)]
    assert sorted(map(tuple, (g.ranges[e][0] for e in g._edges_list()))) == [(0, 2), (1, 3)]


def test_waves_directed_then_tergm(s, tmp_path):
    rng = np.random.default_rng(3)
    n, files, mats = 12, [], []
    A = (rng.random((n, n)) < 0.2).astype(int)
    for k in range(3):
        np.fill_diagonal(A, 0)
        mats.append(A.copy())
        f = tmp_path / f"w{k}.csv"
        f.write_text("Source,Target\n" + "".join(f"v{i},v{j}\n" for i, j in zip(*np.nonzero(A))))
        files.append(str(f))
        A = np.where(rng.random((n, n)) < 0.15, 1 - A, A)
    run(s, f"makeFromWaves({files!r}, directed=true)")
    assert all(e._directed for e in s.graph._edges_list())
    fit = ev(s, 'tergm(Form(edges) + Persist(edges), estimate="MPLE")')
    # edges-only formation and persistence: the logits of the pooled rates
    # over the nodes in both waves (a wave file lists edges, so a node without one isn't in it)
    def both(a, b):
        on = ((a.sum(0) + a.sum(1)) > 0) & ((b.sum(0) + b.sum(1)) > 0)
        return np.outer(on, on) & ~np.eye(n, dtype=bool)
    formed = sum(((a == 0) & (b == 1) & both(a, b)).sum() for a, b in zip(mats, mats[1:]))
    open_ = sum(((a == 0) & both(a, b)).sum() for a, b in zip(mats, mats[1:]))
    kept = sum(((a == 1) & (b == 1)).sum() for a, b in zip(mats, mats[1:]))
    tied = sum((a == 1).sum() for a in mats[:-1])
    logit = lambda p: math.log(p / (1 - p))  # noqa: E731
    assert np.allclose(list(fit.coef.values()), [logit(formed / open_), logit(kept / tied)], atol=1e-4)
