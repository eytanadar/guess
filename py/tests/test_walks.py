import pytest

from tests.test_netops import graph, node
from tests.test_small_batch import _s


def test_harmonic_scores_on_a_path():
    s = _s()
    graph(s, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    assert s.run("addNode('z')\nharmonicScores(a, e)"), s.rec.of("error")
    # a gambler's ruin: the chance of reaching a before e falls linearly along the path
    assert [node(s, x, "hscore") for x in "abcde"] == pytest.approx([1, 0.75, 0.5, 0.25, 0])
    assert node(s, "z", "hscore") is None                   # no seed reachable
    assert not s.run("harmonicScores(a, a)")


def test_weighted_harmonic_scores():
    s = _s()
    graph(s, [("p", "x"), ("x", "q")], weights=[3.0, 1.0])
    assert s.run("harmonicScores(p, q)"), s.rec.of("error")
    assert node(s, "x", "hscore") == pytest.approx(0.75)


def test_walk_distance():
    s = _s()
    graph(s, [("a", "b"), ("b", "c"), ("p", "q"), ("q", "r"), ("r", "p")])
    assert s.run("walkDistance(a, 'resistance')\nwalkDistance(a)\nwalkDistance(p, 'resistance', name='rx')"), \
        s.rec.of("error")
    assert node(s, "c", "resistance") == pytest.approx(2)    # two unit resistors in series
    assert node(s, "c", "commute") == pytest.approx(8)       # 2 x (2 edges) x resistance
    assert node(s, "a", "commute") == 0
    assert node(s, "p", "commute") is None                  # another component
    assert node(s, "q", "rx") == pytest.approx(2 / 3)        # 1 in parallel with 2
    assert not s.run("walkDistance(a, 'hitting')")


def test_make_from_sentences(tmp_path):
    p = tmp_path / "t.txt"
    p.write_text("Graphs model language well. Language graphs link related words. "
                 "Cats sleep all day long. Random walks rank graphs of language.")
    s = _s()
    for method in ("textrank", "lexrank"):
        assert s.run(f"makeFromSentences({str(p)!r}, {method!r}, threshold=0.01)"), s.rec.of("error")
        assert node(s, "s1", "position") == 0
        assert node(s, "s3", "text") == "Cats sleep all day long."
        assert node(s, "s3", "degree") == 0                 # shares no words with the others
        assert node(s, "s1", "degree") == 2
    assert not s.run(f"makeFromSentences({str(p)!r}, 'bogus')")
