"""Build the GUESS manual: MANUAL.md plus generated appendices -> PDF, HTML,
EPUB and Word, with pandoc.

    python3 docs/manual/build.py              # all formats
    python3 docs/manual/build.py pdf html     # some

Output goes to docs/manual/build/, with an index.html that links the formats
(the deploy scripts copy it all to manuals/ on the site), and the examples
in build/embed/, tikz/, mermaid/ and sigma/ (docs/*/make.py). The colour table (Appendix A) comes from
py/guess/colors.py and the command reference (Appendix D) from docs/API.md
(regenerate that with py/tools/gen_api_docs.py), so both follow the code.

Needs pandoc 3; the PDF also needs XeLaTeX (TeX Live / MacTeX). Figures are
made by `cd web && npm run manual-shots` (docs/manual/img) and
`npm run help-shots` (web/public/help).
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "build"
sys.path.insert(0, str(ROOT / "py"))


CHROME_CSS = (HERE / "tools" / "chrome.css").read_text()
# index pages (manual, cookbooks): one column of hairline lists
INDEX_CSS = """
  main { max-width: 768px; margin: 0 auto; padding: 64px 24px 96px; }
  h1 { margin: 0 0 8px; font-size: var(--t-h1); line-height: 1.08; letter-spacing: -.02em; font-weight: 700; text-wrap: balance; }
  h2 { margin: 64px 0 8px; font-size: var(--t-h2); line-height: 1.15; letter-spacing: -.02em; font-weight: 700; }
  .sub { margin: 0 0 32px; max-width: 64ch; color: var(--muted); }
  main ul { margin: 0; padding: 0; list-style: none; }
  main li { padding: 16px 0; border-top: 1px solid var(--border); }
  main li:last-child { border-bottom: 1px solid var(--border); }
  main li > a:first-child, .t { font-weight: 600; font-size: var(--t-body); }
  .meta { margin-inline-start: 8px; color: var(--muted); font-size: var(--t-sm); }
  .note { margin-top: 4px; color: var(--muted); font-size: var(--t-sm); }
  .links { margin-top: 4px; font-size: var(--t-sm); }
  .data { margin-top: 4px; color: var(--muted); font-size: var(--t-sm); overflow-wrap: anywhere; }
  footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--border); color: var(--muted); font-size: var(--t-sm); }
"""


def nav(root, here, skip="#main", icon=True):
    """The landing page's header nav. root: the path from this page up to the site root."""
    links = [("explainers", "Explainers", f"{root}explainers/networks/index.html"),
             ("cookbooks", "Cookbooks", f"{root}manuals/cookbooks/"),
             ("manual", "Manual", f"{root}manuals/"),
             ("comparison", "Comparison", f"{root}manuals/comparison/"),
             ("github", "GitHub", "https://github.com/eytanadar/guess")]
    cur = ' aria-current="page"'
    items = "".join(f'<li><a href="{href}"{cur if key == here else ""}>{label}</a></li>' for key, label, href in links)
    return (f'<a class="skip" href="{skip}">Skip to content</a>\n'
            f'<header class="top"><nav aria-label="Main">'
            f'<a class="brand" href="{root}landing/index.html">'
            + (f'<img src="{root}favicon.svg" alt="" width="28" height="28">' if icon else "") + 'GUESS</a>'
            f'<ul>{items}</ul><a class="btn" href="{root}">Open GUESS</a></nav></header>')


def nav_file(root, here):
    """nav() in a file, for pandoc's --include-before-body (the long HTML pages)."""
    f = Path(tempfile.gettempdir()) / f"guess-nav-{here}.html"
    # no icon: pandoc's --embed-resources can't find the site's favicon and mangles the <img>
    f.write_text(nav(root, here, skip="#title-block-header", icon=False))
    return str(f)


def color_table():
    from guess import colors
    items = sorted(colors.COLORS.items(), key=lambda kv: kv[0].lower())
    cols = 3
    rows = (len(items) + cols - 1) // cols
    head = "| " + " | ".join(["name", "r, g, b"] * cols) + " |\n|" + "---|" * (2 * cols) + "\n"
    lines = []
    for r in range(rows):
        cells = []
        for c in range(cols):
            i = c * rows + r
            if i < len(items):
                name, rgb = items[i]
                cells += [f"`{name.lower()}`", ", ".join(str(int(v)) for v in rgb[:3])]
            else:
                cells += ["", ""]
        lines.append("| " + " | ".join(cells) + " |")
    return head + "\n".join(lines) + "\n"


def api_reference():
    text = (ROOT / "docs" / "API.md").read_text()
    # drop the title, intro and contents; keep the sections
    body = text[text.index("\n## ", text.index("## Contents") + 5):]
    body = re.sub(r"^(#{2,}) ", lambda m: m.group(1) + " ", body, flags=re.M)
    intro = ("Every command, generated from the code's own documentation (the same text "
             "as `help(name)` and the Help panel).\n")
    return "# Appendix D. Command reference\n\n" + intro + body


def assemble():
    src = (HERE / "MANUAL.md").read_text()
    src = src.replace("<!-- COLOR-TABLE -->", color_table())
    src = src.replace("<!-- API-REFERENCE -->", "\\newpage\n\n" + api_reference())
    OUT.mkdir(exist_ok=True)
    full = OUT / "GUESS-manual.md"
    full.write_text(src)
    return full


def font_args():
    """Fonts for the PDF: nicer ones when installed, LaTeX defaults otherwise."""
    try:
        have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        return []
    args = []
    for var, choices in (("mainfont", ["Charter", "STIX Two Text", "DejaVu Serif"]),
                         ("sansfont", ["Avenir Next", "Helvetica Neue", "DejaVu Sans"]),
                         ("monofont", ["Menlo", "DejaVu Sans Mono"])):
        for f in choices:
            if re.search(rf"^{re.escape(f)}(,|$)", have, flags=re.M):
                args += ["-V", f"{var}={f}"]
                break
    return args


COMMON = ["--from", "markdown+raw_tex", "--resource-path", f"{HERE}:{ROOT}", "--toc", "--toc-depth=2",
          "--syntax-highlighting=tango"]

FORMATS = {
    "pdf": ["--pdf-engine=xelatex", "-V", "geometry:margin=1in", "-V", "fontsize=11pt",
            "-V", "colorlinks=true", "-V", "linkcolor=[HTML]{1F4E8C}", "-V", "urlcolor=[HTML]{1F4E8C}",
            "-V", "documentclass=article", "-V", "papersize=letter",
            "--include-in-header", str(HERE / "tools" / "header.tex")],
    "html": ["--standalone", "--embed-resources", "--css", str(HERE / "tools" / "chrome.css"),
             "--css", str(HERE / "tools" / "manual.css"),
             "--include-before-body", nav_file("../", "manual"),
             "--include-after-body", str(HERE / "tools" / "copy-code.html"),
             "--include-after-body", str(HERE / "tools" / "toc.html"),
             "--metadata", "pagetitle=GUESS manual"],
    "epub": ["--css", str(HERE / "tools" / "chrome.css"), "--css", str(HERE / "tools" / "manual.css"),
             "--split-level=1"],
    "docx": [],
}


LABELS = {
    "html": ("Web page", "one self-contained page; read it in the browser"),
    "pdf": ("PDF", "for printing and reading offline"),
    "epub": ("EPUB", "for e-readers (Apple Books, Kobo, …)"),
    "docx": ("Word", "to edit or excerpt"),
}


def examples_section():
    """The examples built beside the manual (docs/embed, docs/tikz), shown live on the index page."""
    parts = []
    if (OUT / "embed" / "lesmis.json").exists():
        parts.append("""<div class="ex"><a href="embed/">A graph in your own web page</a>
<div class="note">exportEmbed writes the graph as JSON plus guess-view.js; this one is live: hover, click a
legend entry, drag the sliders, press Play. The <a href="embed/">full example</a> adds names in the text
that light up the graph and a camera that follows the story.</div>
<guess-graph src="embed/lesmis.json"></guess-graph>
<script src="embed/guess-view.js"></script></div>""")
    if (OUT / "tikz" / "example.pdf").exists():
        figs = " · ".join(f'<a href="tikz/{f}.tex">{f}.tex</a>' for f in ("lesmis", "florentine", "pipeline"))
        parts.append(f"""<div class="ex"><a href="tikz/example.pdf">Network figures for LaTeX</a>
<span class="meta"><a href="tikz/example.tex">example.tex</a> · {figs}</span>
<div class="note">exportTikZ writes the graph as a TikZ picture to \\input into a paper.</div>
<iframe class="pdf" src="tikz/example.pdf" title="exportTikZ example (PDF)"></iframe></div>""")
    if (OUT / "mermaid" / "example.html").exists():
        parts.append("""<div class="ex"><a href="mermaid/example.html">Mermaid diagrams for Markdown</a>
<span class="meta"><a href="mermaid/example.md">example.md</a> · <a href="mermaid/services.mmd">services.mmd</a></span>
<div class="note">exportMermaid writes flowcharts that GitHub, GitLab, Notion and Obsidian draw from a code
block, and makeFromMermaid reads them back: here a chart is read, its single points of failure found and
written back in red.</div>
<iframe class="pdf" src="mermaid/example.html" title="exportMermaid example"></iframe></div>""")
    if (OUT / "sigma" / "index.html").exists():
        parts.append("""<div class="ex"><a href="sigma/">GUESS graphs in sigma.js</a>
<span class="meta"><a href="sigma/lesmis.json">lesmis.json</a></span>
<div class="note">exportJSON writes graphology JSON for sigma.js (graph.import), with positions, colours, sizes
and every field; makeFromJSON reads it, or Gephi's sigma JSON, back.</div>
<iframe class="pdf" src="sigma/" title="sigma.js example"></iframe></div>""")
    if not parts:
        return ""
    return "<h2>Examples</h2>\n" + "\n".join(parts)


def write_index():
    """build/index.html: links to whichever formats have been built."""
    import datetime
    rows = []
    for fmt, (label, note) in LABELS.items():
        f = OUT / f"GUESS-manual.{fmt}"
        if f.exists():
            mb = f.stat().st_size / 1e6
            rows.append(f'<li><a href="{f.name}">{label}</a> <span class="meta">{f.name} · {mb:.1f} MB</span>'
                        f'<div class="note">{note}</div></li>')
    date = datetime.date.today().isoformat()
    # the cookbooks, deployed beside the manual in cookbooks/ (web/scripts/copy-manuals.mjs)
    books = []
    cb = ROOT / "cookbooks"
    for md in sorted(cb.glob("*/cookbook.md")):
        meta = dict(re.findall(r'^(title|subtitle): "?(.*?)"?$', md.read_text().split("---")[1], flags=re.M))
        books.append((md.parent.name, meta.get("title", md.parent.name), meta.get("subtitle", "")))
    order = ["core", "sna", "biology", "text", "infrastructure", "software", "investigations", "ecology", "epidemiology"]
    books.sort(key=lambda b: order.index(b[0]) if b[0] in order else len(order))
    sys.path.insert(0, str(ROOT / "cookbooks" / "tools"))
    from datasets import used_by

    def data_links(v):
        files = used_by(v)
        if not files:
            return '<div class="data">Data: made by the recipes themselves (no files)</div>'
        return ('<div class="data">Data: ' + " · ".join(f'<a href="cookbooks/data/{f}" download>{f}</a>' for f in files)
                + "</div>")
    cook = "".join(f'<li><a href="cookbooks/GUESS-for-{v}.html">{t}</a> <span class="meta">'
                   f'<a href="cookbooks/GUESS-for-{v}.pdf">PDF</a> · <a href="cookbooks/GUESS-for-{v}.epub">EPUB</a></span>'
                   f'<div class="note">{s}</div>{data_links(v)}</li>' for v, t, s in books)
    examples = examples_section()
    (OUT / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GUESS manual</title>
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<style>
{CHROME_CSS}
{INDEX_CSS}
  guess-graph {{ display: block; height: 440px; border: 1px solid var(--border); border-radius: var(--r-md); margin: 12px 0; }}
  .pdf {{ width: 100%; height: 560px; border: 1px solid var(--border); border-radius: var(--r-md); margin: 12px 0; background: #fff; }}
  .ex {{ padding: 16px 0; border-top: 1px solid var(--border); }}
  .ex > a {{ font-weight: 600; }}
</style>
</head>
<body>
{nav("../", "manual")}
<main id="main">
<h1>GUESS manual</h1>
<p class="sub">The Graph Exploration System, for the web</p>
<ul>
{chr(10).join(rows)}
</ul>
<h2>Cookbooks</h2>
<p class="sub">Short, runnable recipes for one field each, all building on the GUESS Kitchen.
Every book ends with a capstone: a small visual-analytics app. The data files
each book uses are linked below it (in GUESS they're already there: just open them by name).
Sources and licences: <a href="cookbooks/data/README.md">datasets README</a>. <a href="cookbooks/">All cookbooks</a></p>
<ul>
{cook}
</ul>
{examples}
<h2>Compared with other tools</h2>
<p class="sub"><a href="comparison/">Sixteen tasks in GUESS, networkx, igraph, tidygraph, Cypher and Gremlin</a>,
side by side with line counts.</p>
<footer>Built {date}. The same manual in each format, including the full command reference (Appendix D).</footer>
</main>
</body>
</html>
""")
    print(f"  {(OUT / 'index.html').relative_to(ROOT)}")


def main(which):
    if not shutil.which("pandoc"):
        sys.exit("pandoc not found (https://pandoc.org/installing.html)")
    full = assemble()
    for fmt in which:
        out = OUT / f"GUESS-manual.{fmt}"
        extra = font_args() if fmt == "pdf" else []
        cmd = ["pandoc", str(full), "-o", str(out), *COMMON, *FORMATS[fmt], *extra]
        print(f"  {out.relative_to(ROOT)}")
        subprocess.run(cmd, check=True, cwd=HERE)
    import runpy
    runpy.run_path(str(HERE.parent / "embed" / "make.py"), run_name="__main__")   # build/embed/
    runpy.run_path(str(HERE.parent / "tikz" / "make.py"), run_name="__main__")    # build/tikz/
    runpy.run_path(str(HERE.parent / "mermaid" / "make.py"), run_name="__main__")  # build/mermaid/
    runpy.run_path(str(HERE.parent / "sigma" / "make.py"), run_name="__main__")    # build/sigma/
    write_index()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a in FORMATS] or list(FORMATS)
    main(args)
