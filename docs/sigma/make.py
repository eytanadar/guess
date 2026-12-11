"""Build the sigma.js example: a graph written by exportJSON (graphology JSON)
and a page that draws it with sigma.js (index.html, loading graphology and
sigma from their CDN), into docs/manual/build/sigma/. It also reads the JSON
back with makeFromJSON, to check the round trip.

    py/.venv/bin/python docs/sigma/make.py

docs/manual/build.py runs this too, and web/scripts/copy-manuals.mjs deploys
the folder beside the manual (manuals/sigma/).
"""
import html
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs" / "manual" / "build" / "sigma"
DATA = ROOT / "cookbooks" / "data"
sys.path.insert(0, str(ROOT / "py"))

CODE = f"""makeFromGDF({str(DATA / "lesmis.gdf")!r})
louvainClusters(seed=1)
colorize(louvain_class)
resize(totaldegree, 3, 14)
g.edges.color = "205,205,215"
resize(weight, 0.5, 4)
exportJSON("lesmis.json")"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GUESS graphs in sigma.js</title>
<style>
  :root { --text: #1d1f23; --muted: #5b616b; --bg: #fff; --soft: #f4f5f7; --border: #dfe2e6; --link: #1f4e8c; color-scheme: light dark; }
  @media (prefers-color-scheme: dark) {
    :root { --text: #e4e6ea; --muted: #a0a6b0; --bg: #17181b; --soft: #212328; --border: #3a3d44; --link: #8ab4f8; }
  }
  body { margin: 0 auto; max-width: 60rem; padding: 2.5rem 1.25rem 4rem; background: var(--bg); color: var(--text);
         font: 17px/1.6 "Iowan Old Style", Georgia, serif; }
  h1, h2 { font-family: "Avenir Next", "Helvetica Neue", system-ui, sans-serif; }
  h1 { font-size: 2rem; margin: 0; } h2 { font-size: 1.3rem; margin: 2rem 0 .4rem; }
  .sub { color: var(--muted); }
  pre, code { font: 13px/1.5 ui-monospace, Menlo, monospace; }
  pre { background: var(--soft); padding: .8rem; border-radius: 8px; overflow-x: auto; }
  /* sigma draws labels in dark text: keep its canvas light in dark mode too */
  #stage { position: relative; height: 560px; background: #fff; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  #bar { position: absolute; top: 10px; left: 10px; z-index: 2; display: flex; gap: 6px; font: 14px system-ui, sans-serif; }
  #bar input, #bar button { font: inherit; padding: 5px 9px; border: 1px solid #d0d3d8; border-radius: 7px; background: #fff; color: #1d1f23; }
  #info { position: absolute; right: 10px; top: 10px; z-index: 2; width: 240px; max-height: 70%; overflow: auto; display: none;
          background: rgba(255,255,255,.95); color: #1d1f23; border: 1px solid #d0d3d8; border-radius: 8px; padding: 8px 10px; font: 13px/1.4 system-ui, sans-serif; }
  #info b { font-size: 14px; }
  a { color: var(--link); }
</style>
</head>
<body>
<h1>GUESS graphs in sigma.js</h1>
<p class="sub"><code>exportJSON</code> writes graphology JSON, the format <a href="https://www.sigmajs.org/">sigma.js</a>
reads with <code>graph.import(data)</code>: positions, sizes, colours, labels and every data field.
Below, <a href="lesmis.json">lesmis.json</a> drawn by sigma.js: hover a character to see who they meet,
click for their fields, or search.</p>
<div id="stage">
  <div id="bar"><input id="q" type="search" placeholder="Find a character" list="names"><datalist id="names"></datalist><button id="reset">Reset view</button></div>
  <div id="info"></div>
</div>
<h2>In GUESS</h2>
<pre>__CODE__</pre>
<p><code>exportJSON("g.json", format="sigma")</code> writes the older sigma.js format instead (the one Gephi's
JSON exporter makes), and <code>makeFromJSON("g.json")</code> reads either back into GUESS:
<code>__CHECK__</code>.</p>
<h2>In the page</h2>
<pre>__JS__</pre>
<p class="sub">See the export table in the <a href="../GUESS-manual.html">GUESS manual</a>. For a viewer with no
dependencies at all, see <a href="../embed/">exportEmbed</a>.</p>
<script type="module">
__JS__
</script>
</body>
</html>
"""

# the page's script, also shown on the page
JS = """import Graph from "https://cdn.jsdelivr.net/npm/graphology@0.25.4/+esm";
import Sigma from "https://cdn.jsdelivr.net/npm/sigma@3/+esm";

const graph = new Graph();
graph.import(await (await fetch("lesmis.json")).json());
const renderer = new Sigma(graph, document.getElementById("stage"), { labelRenderedSizeThreshold: 8 });

// hover: light up a node and its neighbours, fade the rest
let hovered = null;
renderer.on("enterNode", ({ node }) => { hovered = node; renderer.refresh(); });
renderer.on("leaveNode", () => { hovered = null; renderer.refresh(); });
renderer.setSetting("nodeReducer", (node, data) => {
  if (!hovered || node === hovered || graph.areNeighbors(node, hovered)) return { ...data, highlighted: node === hovered };
  return { ...data, color: "#e4e4ea", label: "" };
});
renderer.setSetting("edgeReducer", (edge, data) =>
  hovered && !graph.hasExtremity(edge, hovered) ? { ...data, hidden: true } : data);

// click: the node's fields (every GUESS field came along in the JSON)
const info = document.getElementById("info");
renderer.on("clickNode", ({ node }) => {
  const a = graph.getNodeAttributes(node);
  const skip = new Set(["x", "y", "size", "color", "label", "highlighted"]);
  info.innerHTML = `<b>${a.label}</b><br>` + Object.entries(a).filter(([k]) => !skip.has(k))
    .map(([k, v]) => `${k}: ${v}`).join("<br>") + `<br>${graph.degree(node)} neighbours`;
  info.style.display = "block";
});
renderer.on("clickStage", () => (info.style.display = "none"));

// search: centre the camera on a character
const q = document.getElementById("q");
document.getElementById("names").innerHTML = graph.mapNodes((n, a) => `<option value="${a.label}">`).join("");
q.addEventListener("change", () => {
  const node = graph.findNode((n, a) => a.label.toLowerCase() === q.value.trim().toLowerCase());
  if (!node) return;
  const pos = renderer.getNodeDisplayData(node);
  renderer.getCamera().animate({ x: pos.x, y: pos.y, ratio: 0.3 }, { duration: 600 });
  hovered = node; renderer.refresh();
});
document.getElementById("reset").onclick = () => { hovered = null; renderer.getCamera().animatedReset(); };"""


def main():
    from guess import Session
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    out = OUT / "lesmis.json"
    if not s.run(CODE.replace('"lesmis.json"', repr(str(out)))) or errors:
        sys.exit(f"sigma example failed: {errors}")
    n, e = len(s.graph._nodes_list()), len(s.graph._edges_list())
    # read it back: the round trip keeps every node and edge
    t = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    if not t.run(f"makeFromJSON({str(out)!r})") or errors or len(t.graph._nodes_list()) != n or len(t.graph._edges_list()) != e:
        sys.exit(f"sigma example: makeFromJSON did not read lesmis.json back: {errors}")
    check = f'makeFromJSON("lesmis.json")  # loaded {n} nodes, {e} edges'
    page = (PAGE.replace("__CODE__", html.escape(CODE.replace(str(DATA) + "/", "")))
                .replace("__CHECK__", html.escape(check))
                .replace("<pre>__JS__</pre>", f"<pre>{html.escape(JS)}</pre>")
                .replace("__JS__", JS))
    (OUT / "index.html").write_text(page)
    print(f"  {OUT.relative_to(ROOT)}/ (index.html, lesmis.json)")


if __name__ == "__main__":
    main()
