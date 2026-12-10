"""Build the Mermaid example: Markdown with Mermaid diagrams written by
exportMermaid (example.md, which GitHub, GitLab and Obsidian render as is) and
the same page rendered (example.html, drawn by mermaid.js from its CDN), into
docs/manual/build/mermaid/.

    py/.venv/bin/python docs/mermaid/make.py

docs/manual/build.py runs this too, and web/scripts/copy-manuals.mjs deploys
the folder beside the manual (manuals/mermaid/).
"""
import html
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs" / "manual" / "build" / "mermaid"
DATA = ROOT / "cookbooks" / "data"
sys.path.insert(0, str(ROOT / "py"))

# a hand-written Mermaid chart, read into GUESS in the third example
SERVICES = """flowchart LR
    web[Web app] --> gw{{API gateway}}
    mobile[Mobile app] --> gw
    gw --> auth(Auth)
    gw --> orders(Orders)
    gw --> search(Search)
    orders --> pay(Payments)
    orders --> db[(Orders DB)]
    search --> idx[(Search index)]
    pay --> bank[/Bank API/]
    auth --> users[(Users DB)]
"""

# (title, prose, GUESS code, output file)
EXAMPLES = [
    ("A flowchart built in GUESS",
     "Nodes and links made in code; labels, shapes, a dotted labelled link and colours "
     "come through as Mermaid syntax.",
     """remove(g.nodes)
for i, step in enumerate(["Collect", "Clean", "Model", "Report"]):
    addNode(step, x=i * 120, y=0, color="225,235,250", strokecolor="70,110,170")
for a, b in [(Collect, Clean), (Clean, Model), (Model, Report)]:
    addDirectedEdge(a, b)
back = addDirectedEdge(Report, Clean)
back.linestyle = "dotted"
back.label = "revise"
Model.style = "diamond"
Report.color = "255,224,178"
exportMermaid("pipeline.mmd", direction="LR")""", "pipeline.mmd"),
    ("Communities as subgraphs",
     "The Florentine families, with Louvain communities as Mermaid subgraphs "
     "(<code>clusters=</code> names the field) and as colours (<code>classDef</code>).",
     f"""makeFromGDF({str(DATA / "florentine.gdf")!r})
louvainClusters(seed=1)
colorize(louvain_class)
Medici.style = "diamond"
exportMermaid("florentine.mmd", direction="LR", clusters="louvain_class")""", "florentine.mmd"),
    ("Round trip: analyse a diagram",
     "A Mermaid architecture chart (services.mmd) read into GUESS, its single points "
     "of failure found with <code>cutNodes()</code> and painted red, and written back.",
     """makeFromMermaid("services.mmd")
g.nodes.color = "236,236,255"
cutNodes().color = "255,170,170"
cutNodes().strokecolor = "200,40,40"
exportMermaid("services-risk.mmd", direction="LR")""", "services-risk.mmd"),
]

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mermaid diagrams from GUESS</title>
<style>
  :root { --text: #1d1f23; --muted: #5b616b; --bg: #fff; --soft: #f4f5f7; --border: #dfe2e6; --link: #1f4e8c; color-scheme: light dark; }
  @media (prefers-color-scheme: dark) {
    :root { --text: #e4e6ea; --muted: #a0a6b0; --bg: #17181b; --soft: #212328; --border: #3a3d44; --link: #8ab4f8; }
  }
  body { margin: 0 auto; max-width: 52rem; padding: 2.5rem 1.25rem 4rem; background: var(--bg); color: var(--text);
         font: 17px/1.6 "Iowan Old Style", Georgia, serif; }
  h1, h2 { font-family: "Avenir Next", "Helvetica Neue", system-ui, sans-serif; }
  h1 { font-size: 2rem; margin: 0; } h2 { font-size: 1.3rem; margin: 2.5rem 0 .4rem; }
  .sub { color: var(--muted); }
  pre, code { font: 13px/1.5 ui-monospace, Menlo, monospace; }
  pre { background: var(--soft); padding: .8rem; border-radius: 8px; overflow-x: auto; }
  .diagram { background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 1rem; margin: .8rem 0; text-align: center; }
  /* Mermaid's default theme draws for a light page: keep the diagram light in dark mode too */
  .diagram pre.mermaid { background: #fff; color: #333; margin: 0; padding: 0; }
  details { margin: .5rem 0; } summary { cursor: pointer; color: var(--muted); font: 14px system-ui, sans-serif; }
  a { color: var(--link); }
</style>
</head>
<body>
<h1>Mermaid diagrams from GUESS</h1>
<p class="sub">Each diagram below is a Mermaid flowchart written by <code>exportMermaid</code>, rendered here by
mermaid.js. The same page as Markdown is <a href="example.md">example.md</a>: paste it into GitHub, GitLab,
Notion or Obsidian and the diagrams draw themselves. <code>makeFromMermaid</code> reads such charts back.</p>
__BODY__
<p class="sub">See the export table in the <a href="../GUESS-manual.html">GUESS manual</a>. Mermaid draws the
layout itself, so node positions from GUESS are not kept; labels, shapes, links, colours and subgraphs are.</p>
<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  mermaid.initialize({ startOnLoad: true, theme: "default", flowchart: { htmlLabels: true } });
</script>
</body>
</html>
"""


def main():
    from guess import Session
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "services.mmd").write_text(SERVICES)
    md = ["# Mermaid diagrams from GUESS", "",
          "Each diagram is a Mermaid flowchart written by `exportMermaid`; Markdown viewers that",
          "support Mermaid (GitHub, GitLab, Notion, Obsidian) draw it from the code block.", ""]
    body = []
    for title, prose, code, out in EXAMPLES:
        errors = []
        s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
        run = code.replace('"services.mmd"', repr(str(OUT / "services.mmd"))).replace(f'"{out}"', repr(str(OUT / out)))
        if not s.run(run) or errors:
            sys.exit(f"mermaid example {title!r} failed: {errors}")
        chart = (OUT / out).read_text()
        shown = code.replace(str(DATA) + "/", "")
        plain = prose.replace("<code>", "`").replace("</code>", "`")
        md += [f"## {title}", "", plain, "", "```python", shown, "```", "", "```mermaid", chart.rstrip(), "```", ""]
        body.append(f"<h2>{html.escape(title)}</h2>\n<p>{prose}</p>\n<pre>{html.escape(shown)}</pre>\n"
                    f'<div class="diagram"><pre class="mermaid">{html.escape(chart)}</pre></div>\n'
                    f"<details><summary>Mermaid source ({out})</summary><pre>{html.escape(chart)}</pre></details>")
    (OUT / "example.md").write_text("\n".join(md))
    (OUT / "example.html").write_text(PAGE.replace("__BODY__", "\n".join(body)))
    print(f"  {OUT.relative_to(ROOT)}/ (example.md, example.html and the .mmd files)")


if __name__ == "__main__":
    main()
