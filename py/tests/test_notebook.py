"""guess.notebook: %%gython cells in a Jupyter kernel (the parts that don't need IPython)."""
import pytest

from guess import notebook
from tests.test_linked_output import SAMPLE


@pytest.fixture(autouse=True)
def fresh():
    notebook._state.update(session=None, live=None, error=None)
    yield
    notebook._state.update(session=None, live=None, error=None)


def test_cells_print_and_share_variables(capsys):
    notebook.run(f"makeFromGDF({str(SAMPLE)!r})\nhubs = highest(totaldegree, 2)\nprint(hubs)")
    out = capsys.readouterr().out
    assert "loaded 402 nodes" in out and out.strip().endswith("]") and "v" in out.splitlines()[-1]
    notebook.run("print(len(hubs))")                       # the session persists between cells
    assert capsys.readouterr().out.strip() == "2"
    assert "show" in notebook.session().system


def test_errors_stop_the_cell_with_guess_message():
    with pytest.raises(notebook.GythonError) as e:
        notebook.run("x = 5")
    assert "is a field of this graph" in str(e.value) and e.value._render_traceback_()


def test_notebook_variables_come_in_by_name(capsys):
    import networkx as nx
    notebook.run("fromNetworkX(G)\nprint(len(g.nodes))", {"G": nx.path_graph(5)}, ["G"])
    assert capsys.readouterr().out.strip().endswith("5")
    with pytest.raises(notebook.GythonError):
        notebook.run("print(1)", {}, ["H"])


def test_the_view_is_a_self_contained_page():
    notebook.run(f"makeFromGDF({str(SAMPLE)!r})")
    frame = notebook._frame(notebook._page(notebook.session()), 300)
    assert frame.startswith("<div><iframe srcdoc=") and "height:300px" in frame and "<script" not in frame   # escaped


def test_tables_show_the_data_fields():
    notebook.run(f"makeFromGDF({str(SAMPLE)!r})")
    t = notebook._table("n", [3, 4])
    assert "<th>dept</th>" in t and "<td>v4</td>" in t and "strokewidth" not in t and "<th>x</th>" not in t
