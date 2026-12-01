# GUESS in Jupyter

Run Gython, GUESS's Python with graph queries, in a Jupyter notebook and see
the graph in the cell output:

```python
%%gython
makeFromGDF("sample.gdf")
colorize(dept)
(dept == 'dept3').color = red
show()
```

The notebook's kernel runs GUESS's Python side. The picture is the
interactive page that `exportHTML` writes: you can pan, zoom, search by name
and hover over a node for its fields.

## Install

You need Python 3.11 or later and a copy of this repository. From the
repository's top folder:

```sh
python3 -m venv .venv-notebook
source .venv-notebook/bin/activate        # Windows: .venv-notebook\Scripts\activate
pip install -r docs/notebook/requirements.txt
```

This installs networkx, numpy and JupyterLab. To use the commands that need
igraph (`leidenClusters()`, `infomapClusters()`, …, and faster statistics on
large graphs), uncomment `igraph` in `requirements.txt` before installing, or
run `pip install igraph` afterwards.

If you already have a Jupyter setup (Anaconda, VS Code), you only need
networkx and numpy in the kernel's environment.

GUESS itself isn't installed as a package. Each notebook adds the
repository's `py` folder to the path (below).

## Run the example

```sh
jupyter lab docs/notebook/guess-in-jupyter.ipynb
```

Run the cells from the top. The example loads the sample graph, colours it,
shows it, changes it in a later cell (the picture updates), prints a table,
and brings in a networkx graph.

## Use it in your own notebook

Start the notebook with these lines, setting the path to where your copy of
the repository is:

```python
import sys
sys.path.insert(0, "/path/to/guess/py")
%load_ext guess.notebook
```

Then:

| In a notebook | What it does |
|---|---|
| `%%gython` at the top of a cell | runs the cell as Gython in the notebook's GUESS session (one per kernel; variables carry over between cells) |
| `%gython colorize(dept)` | runs one line |
| `show()` | draws the graph in this cell's output |
| `show(height=400)` | the same, 400 pixels high |
| `show(live=false)` | a snapshot that later cells don't change |
| `%%gython G` | copies the notebook variable `G` into GUESS first, e.g. for `fromNetworkX(G)` |
| `table(dept == 'dept3')` | prints an HTML table of those nodes' data fields |
| `guess.notebook.session().ns` | GUESS's variables, from ordinary Python cells |

- **Updates:** the last `show()` redraws in place after each later cell that
  changes the graph. A redraw resets the zoom, and each one sends the whole
  page (about 600 KB in the notebook for the 400-node sample), so for big
  graphs show only when you need to.
- **Errors:** a failing cell shows GUESS's error message and stops "Run all".
- **File paths:** paths in `makeFromGDF("…")` and similar commands are relative
  to the notebook's folder.

## What needs the GUESS app

Most commands work: queries, styling, statistics, clustering, and the layouts
that run in Python (`forceAtlas2Layout`, `kkLayout`, `gemLayout`, …). These
need the GUESS web app:

- **Charts** (`plotSizesPie`, …): a cell prints a note instead.
- **`graphvizLayout`**: Graphviz runs in the browser.
- **The panels and direct manipulation:** the style and filter panels,
  dragging nodes, the timeline.

## Troubleshooting

- **`No module named 'guess'`:** the `sys.path.insert` line points to the
  wrong folder. It should be the `py` folder inside the repository, the one
  that contains `guess/`.
- **`… needs igraph: pip install igraph`:** install igraph in the kernel's
  environment, then restart the kernel.
- **The view is blank:** the graph may be empty, or the notebook may not be
  trusted (in Jupyter: *File → Trust Notebook*). Running the cell again
  redraws it.
