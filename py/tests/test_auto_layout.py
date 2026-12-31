"""A console cell that loads a graph without coordinates lays it out (small
graphs) or offers a link that does (large ones); files with positions, and
code run outside the console, are left as they are."""
from guess import Session
from guess.model import unplaced

EDGES = "\n".join(f"n{i},n{(i * 7 + 3) % 40}" for i in range(40))


def _session(tmp_path, n_edges=None):
    out = []
    s = Session(lambda m: out.append(m))
    f = tmp_path / "g.csv"
    f.write_text("source,target\n" + (EDGES if n_edges is None else
                 "\n".join(f"n{i},n{i + 1}" for i in range(n_edges))))
    return s, out, f


def test_a_console_load_without_positions_is_laid_out(tmp_path):
    s, out, f = _session(tmp_path)
    s.current_cell = 1
    assert s.run(f"makeFromCSV({str(f)!r})")
    assert not unplaced(s.graph)
    assert "laid out with frLayout()" in repr(out)


def test_scripts_and_placed_graphs_are_left_alone(tmp_path):
    s, out, f = _session(tmp_path)
    assert s.run(f"makeFromCSV({str(f)!r})")            # no console cell: a script or a test
    assert unplaced(s.graph)
    s.current_cell = 2
    assert s.run(f"makeFromCSV({str(f)!r}); circleLayout()")   # the cell placed it itself
    assert "laid out with" not in repr(out)


def test_a_large_graph_gets_a_quick_placement_and_a_link(tmp_path):
    s, out, f = _session(tmp_path, n_edges=Session.AUTO_LAYOUT_MAX + 10)
    s.current_cell = 1
    assert s.run(f"makeFromCSV({str(f)!r})")
    assert not unplaced(s.graph)                  # randomLayout(smooth=3): quick at any size
    assert "pulled toward neighbors" in repr(out)
    assert "'r': 'forceAtlasGLayout()'" in repr(out)


def test_generators_that_dont_place_their_nodes_get_the_same():
    out = []
    s = Session(lambda m: out.append(m))
    s.current_cell = 1
    assert s.run("makeSimpleRandom(80, 200)")
    assert not unplaced(s.graph)
    assert "laid out with frLayout()" in repr(out)
    out.clear()
    s.current_cell = 2
    assert s.run("makeSimpleRandom(1500, 3000)")
    assert not unplaced(s.graph)
    assert "'r': 'forceAtlasGLayout()'" in repr(out)
