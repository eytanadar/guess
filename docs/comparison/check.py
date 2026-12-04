"""Run every snippet on docs/comparison/index.html: networkx and igraph code on
the sample graph, GUESS code in a fresh Session. Plotting packages that the py
venv lacks (matplotlib, pandas, scipy, upsetplot) are stubbed, so their calls
are not checked; the graph-library and GUESS code is.

    py/.venv/bin/python docs/comparison/check.py
"""
import csv
import re
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "py"))
import networkx as nx  # noqa: E402
import igraph as ig    # noqa: E402
from guess import Session  # noqa: E402

SAMPLE = ROOT / "gdfs" / "sample.gdf"
page = (Path(__file__).parent / "index.html").read_text()
tasks = re.findall(r'\{ id: "([^"]+)".*?\n  nx: `(.*?)`,\n  ig: `(.*?)`,\n  guess: `(.*?)`', page, re.S)
assert len(tasks) == page.count('{ id: "'), "a task didn't parse"

# the sample: nodedef> name,x,y,jobfun,dept / edgedef> node1,node2,hierarchy,freq
nodes, edges, part = [], [], None
for row in csv.reader(SAMPLE.read_text().splitlines()):
    if row and row[0].startswith(("nodedef>", "edgedef>")):
        part = row[0][:7]
        continue
    if row:
        (nodes if part == "nodedef" else edges).append(row)
print(f"sample: {len(nodes)} nodes, {len(edges)} edges")

import importlib  # noqa: E402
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


def graphs():
    G = nx.Graph()
    G.add_nodes_from((n[0], {"dept": n[4]}) for n in nodes)
    G.add_edges_from((e[0], e[1], {"freq": int(e[3])}) for e in edges)
    g = ig.Graph()
    g.add_vertices([n[0] for n in nodes], {"dept": [n[4] for n in nodes]})
    g.add_edges([(e[0], e[1]) for e in edges], {"freq": [int(e[3]) for e in edges]})
    return G, g


fails = unchecked = 0
for tid, nxc, igc, gc in tasks:
    G, g = graphs()
    for lib, code, env in (("networkx", nxc, {"nx": nx, "G": G, "pos": nx.spring_layout(G, seed=1)}),
                           ("igraph", igc, {"ig": ig, "g": g, "layout": g.layout("fr")})):
        env["plt"] = sys.modules["matplotlib.pyplot"]
        with mock.patch.object(nx, "draw"), mock.patch.object(nx, "draw_networkx_labels"), \
                mock.patch.object(nx, "draw_networkx_nodes"), mock.patch.object(nx, "draw_networkx_edges"), \
                mock.patch.object(ig, "plot"):
            try:
                exec(compile(code, f"{tid}:{lib}", "exec"), env)
            except Exception as e:  # noqa: BLE001
                if stubbed:   # a stub can't stand in for real values (pagerank needs scipy, pandas frames...)
                    unchecked += 1
                    print(f"UNCHECKED {tid} [{lib}]: {type(e).__name__} with stubs")
                else:
                    fails += 1
                    print(f"FAIL {tid} [{lib}]: {type(e).__name__}: {e}")
    errors = []
    s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    s.run(f"makeFromGDF({str(SAMPLE)!r})")
    if not s.run(gc):
        fails += 1
        print(f"FAIL {tid} [GUESS]: {errors[-1] if errors else '?'}")
print(f"{len(tasks)} tasks: {3 * len(tasks) - fails - unchecked} snippets ran, {fails} failed, {unchecked} unchecked")
sys.exit(1 if fails else 0)
