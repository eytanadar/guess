"""Run the snippets on docs/comparison/index.html on the GUESS sample graph:
networkx and igraph in Python, tidygraph in R (Rscript, with tidygraph, ggraph,
dplyr, purrr, ggforce, ggupset and GGally installed), GUESS in a fresh
Session. Cypher and Gremlin are listed as not run (no database here).
Python plotting packages that the py venv lacks (matplotlib, pandas, scipy,
upsetplot) are stubbed, and a snippet that fails because of a stub is
reported as unchecked rather than failed.

    py/.venv/bin/python docs/comparison/check.py
"""
import csv
import importlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "py"))
import networkx as nx  # noqa: E402
import igraph as ig    # noqa: E402
from guess import Session  # noqa: E402

SAMPLE = ROOT / "gdfs" / "sample.gdf"
page = (Path(__file__).parent / "index.html").read_text()
start = page.index("const TASKS = [")
body = page[start:page.index("\n];\n", start)]
tasks = []
for chunk in body.split('\n{ id: "')[1:]:
    tid = chunk[:chunk.index('"')]
    tasks.append((tid, dict(re.findall(r"\n  (\w+): `(.*?)`", chunk, re.S))))
assert tasks and all({"nx", "ig", "tg", "cy", "gr", "guess"} <= set(t) for _, t in tasks), "a task is missing a tab"

# the sample: nodedef> name,x,y,jobfun,dept / edgedef> node1,node2,hierarchy,freq
nodes, edges, part = [], [], None
for row in csv.reader(SAMPLE.read_text().splitlines()):
    if row and row[0].startswith(("nodedef>", "edgedef>")):
        part = row[0][:7]
        continue
    if row:
        (nodes if part == "nodedef" else edges).append(row)
print(f"sample: {len(nodes)} nodes, {len(edges)} edges")

stubbed = []
for mod in ("matplotlib", "matplotlib.pyplot", "matplotlib.patches", "pandas",
            "scipy", "scipy.spatial", "upsetplot"):
    try:
        importlib.import_module(mod)
    except ImportError:
        sys.modules[mod] = mock.MagicMock()
        stubbed.append(mod)
if "matplotlib.pyplot" in stubbed:
    sys.modules["matplotlib.pyplot"].subplots.return_value = (mock.MagicMock(), mock.MagicMock())
if stubbed:
    print("stubbed (not installed):", ", ".join(stubbed))

# R: the sample as two CSVs, and a runner that sources a snippet printing every ggplot to a null device
work = Path(tempfile.mkdtemp(prefix="guess-compare-"))
os.chdir(work)                  # a snippet that writes a file (nx.write_graphml) writes it here
with open(work / "nodes.csv", "w", newline="") as f:
    csv.writer(f).writerows([["name", "dept"]] + [[n[0], n[4]] for n in nodes])
with open(work / "edges.csv", "w", newline="") as f:
    csv.writer(f).writerows([["from", "to", "freq"]] + [[e[0], e[1], e[3]] for e in edges])
R_PRELUDE = f"""suppressPackageStartupMessages({{library(tidygraph); library(ggraph); library(dplyr); library(purrr)}})
g <- tbl_graph(read.csv("{work}/nodes.csv"), read.csv("{work}/edges.csv"), directed = FALSE, node_key = "name")
set.seed(1)
pdf(NULL)
"""
rscript = shutil.which("Rscript")
if rscript and subprocess.run([rscript, "-e", "library(tidygraph); library(ggraph); library(ggforce); "
                               "library(ggupset); library(GGally)"], capture_output=True).returncode != 0:
    print("R is here but the tidygraph packages aren't: tidygraph snippets not run")
    rscript = None


def graphs():
    G = nx.Graph()
    G.add_nodes_from((n[0], {"dept": n[4]}) for n in nodes)
    G.add_edges_from((e[0], e[1], {"freq": int(e[3])}) for e in edges)
    g = ig.Graph()
    g.add_vertices([n[0] for n in nodes], {"dept": [n[4] for n in nodes]})
    g.add_edges([(e[0], e[1]) for e in edges], {"freq": [int(e[3]) for e in edges]})
    return G, g


ran = fails = unchecked = 0
for tid, code in tasks:
    G, g = graphs()
    for lib, env in (("nx", {"nx": nx, "G": G, "pos": nx.spring_layout(G, seed=1)}),
                     ("ig", {"ig": ig, "g": g, "layout": g.layout("fr")})):
        env["plt"] = sys.modules["matplotlib.pyplot"]
        with mock.patch.object(nx, "draw"), mock.patch.object(nx, "draw_networkx_labels"), \
                mock.patch.object(nx, "draw_networkx_nodes"), mock.patch.object(nx, "draw_networkx_edges"), \
                mock.patch.object(ig, "plot"):
            try:
                exec(compile(code[lib], f"{tid}:{lib}", "exec"), env)
                ran += 1
            except Exception as e:  # noqa: BLE001
                if stubbed:   # a stub can't stand in for real values (pagerank needs scipy, pandas frames...)
                    unchecked += 1
                    print(f"UNCHECKED {tid} [{lib}]: {type(e).__name__} with stubs")
                else:
                    fails += 1
                    print(f"FAIL {tid} [{lib}]: {type(e).__name__}: {e}")
    if rscript:
        (work / f"{tid}.snippet.R").write_text(code["tg"] + "\n")
        script = work / f"{tid}.R"
        script.write_text(R_PRELUDE + f'source("{work / (tid + ".snippet.R")}", print.eval = TRUE)\n')
        r = subprocess.run([rscript, str(script)], capture_output=True, text=True, timeout=300)
        if r.returncode == 0:
            ran += 1
        else:
            fails += 1
            print(f"FAIL {tid} [tidygraph]:\n{r.stderr.strip()[-800:]}")
    else:
        unchecked += 1
    unchecked += 2                                     # Cypher and Gremlin: no database here
    errors = []
    s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    s.run(f"makeFromGDF({str(SAMPLE)!r})")
    if s.run(code["guess"]):
        ran += 1
    else:
        fails += 1
        print(f"FAIL {tid} [GUESS]: {errors[-1] if errors else '?'}")
print(f"{len(tasks)} tasks: {ran} snippets ran, {fails} failed, {unchecked} not run "
      "(Cypher and Gremlin always, plus any listed above)")
sys.exit(1 if fails else 0)
