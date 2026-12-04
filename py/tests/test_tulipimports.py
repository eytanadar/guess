from guess.tulipimports import latex_to_text, parse_bibtex, prufer_tree
from tests.test_netops import node
from tests.test_small_batch import _s, ev

BIB = r"""
@string{tvcg = "IEEE Trans. " # "Vis."}
@comment{ignore @article{fake, author = {Nobody}} }
@preamble{"\newcommand{\x}{y}"}
@article{a1,
  author = {M{\"u}ller, Hans and Jane Doe and Bob Smith},
  title = {Graphs {and {Nested}} Braces},
  journal = tvcg,
  year = 2001
}
@inproceedings{a2,
  author = "Hans M\"uller and Doe, Jane",
  title = "Second",
  year = {2005},
}
@misc{a3, author = {Jos\'{e} Garc\'ia and others}, title = {Solo}}
"""


def test_bibtex_parser():
    es = parse_bibtex(BIB)
    assert [k for _, k, _ in es] == ["a1", "a2", "a3"]
    assert es[0][2]["journal"] == "IEEE Trans. Vis."
    assert latex_to_text(es[0][2]["title"]) == "Graphs and Nested Braces"
    assert latex_to_text(es[2][2]["author"]) == "José García and others"
    assert latex_to_text(r"\c{c}a \v{s} {\ss} \emph{x}") == "ça š ß x"


def test_make_from_bibtex(tmp_path):
    p = tmp_path / "refs.bib"
    p.write_text(BIB, encoding="utf-8")
    s = _s()
    assert s.run(f"makeFromBibTeX({str(p)!r})"), s.rec.of("error")
    assert ev(s, "len(g.nodes)") == 4                  # Müller, Doe, Smith, García
    assert ev(s, "sorted(n.label for n in g.nodes)") == ["Bob Smith", "Hans Müller", "Jane Doe", "José García"]
    assert node(s, "Hans_Müller", "papers") == 2
    assert node(s, "Hans_Müller", "first_year") == 2001
    assert node(s, "Hans_Müller", "last_year") == 2005
    assert ev(s, "[e.weight for e in g.edges if {e.node1.label, e.node2.label} == {'Hans Müller', 'Jane Doe'}]") == [2]
    assert ev(s, "len(g.edges)") == 3
    assert s.run(f"makeFromBibTeX({str(p)!r}, 'papers')"), s.rec.of("error")
    assert ev(s, "sorted(n.kind for n in g.nodes)") == ["author"] * 4 + ["paper"] * 3
    assert node(s, "a1", "title") == "Graphs and Nested Braces"
    assert node(s, "a2", "type") == "inproceedings"
    assert ev(s, "len(g.edges)") == 6
    assert not s.run(f"makeFromBibTeX({str(p)!r}, 'bogus')")


def test_make_from_tgf(tmp_path):
    p = tmp_path / "g.tgf"
    p.write_text("1 First node\n2 Second\n3\n#\n1 2 likes\n2 3\n3 4 extra\n")
    s = _s()
    assert s.run(f"makeFromTGF({str(p)!r})"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (4, 3)
    assert ev(s, "sorted(n.label for n in g.nodes)") == ["3", "4", "First node", "Second"]
    assert ev(s, "[e.label for e in g.edges if e.node1.label == 'First node']") == ["likes"]
    assert ev(s, "all(e.directed for e in g.edges)")


def test_make_from_folder(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.csv").write_text("12345")
    (tmp_path / "sub" / "b.txt").write_text("xyz")
    s = _s()
    assert s.run(f"makeFromFolder({str(tmp_path)!r})"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (4, 3)
    assert node(s, "a_csv", "ext") == ".csv"
    assert node(s, "sub", "kind") == "folder"
    assert node(s, "sub", "size") == 3
    assert ev(s, "max(n.size for n in g.nodes)") == 8       # the top folder holds everything
    assert not s.run(f"makeFromFolder({str(tmp_path / 'nope')!r})")


def test_make_from_matrix(tmp_path):
    s = _s()
    p = tmp_path / "m.txt"
    p.write_text("0 2 0\n2 0 1\n0 1 0\n")                 # symmetric, no names
    assert s.run(f"makeFromMatrix({str(p)!r})"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (3, 2)
    assert ev(s, "sorted(e.weight for e in g.edges)") == [1, 2]
    assert not ev(s, "any(e.directed for e in g.edges)")
    assert s.run(f"makeFromMatrix({str(p)!r}, threshold=1)"), s.rec.of("error")
    assert ev(s, "len(g.edges)") == 1
    q = tmp_path / "m.csv"
    q.write_text(",a,b\na,0,3\nb,0,0\n")                  # names across and down; not symmetric
    assert s.run(f"makeFromMatrix({str(q)!r})"), s.rec.of("error")
    assert ev(s, "[(e.node1.name, e.node2.name, e.directed, e.weight) for e in g.edges]") == [("a", "b", True, 3)]
    p.write_text("0 1\n1 0 0\n")
    assert not s.run(f"makeFromMatrix({str(p)!r})")


def test_tree_generators():
    s = _s()
    assert s.run("makeCompleteTree(3, 2)"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (15, 14)
    assert node(s, "nd0", "degree") == 2
    assert s.run("makeRandomTree(40, seed=1)"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (40, 39)
    for n in (2, 5, 30):
        edges = prufer_tree(n, __import__("random").Random(n))
        lab = list(range(n))                                 # a tree: n-1 edges and no cycle
        for a, b in edges:
            while lab[a] != a:
                a = lab[a]
            while lab[b] != b:
                b = lab[b]
            assert a != b
            lab[a] = b
        assert len(edges) == n - 1


def test_random_planar():
    s = _s()
    assert s.run("makeRandomPlanar(30, seed=2)"), s.rec.of("error")
    assert ev(s, "len(g.nodes), len(g.edges)") == (30, 3 * 30 - 6)
    assert s.run("makeRandomPlanar(30, seed=2, drop=1)"), s.rec.of("error")
    assert ev(s, "len(g.edges)") == 29                   # only the spanning tree is left
    assert not s.run("makeRandomPlanar(2)")
