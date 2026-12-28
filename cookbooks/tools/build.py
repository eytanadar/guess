"""Build the "GUESS for X" cookbooks with pandoc: each volume's cookbook.md ->
HTML, PDF and EPUB in cookbooks/build/, plus an index page linking them all.

    py/.venv/bin/python cookbooks/tools/build.py               # every volume, every format
    py/.venv/bin/python cookbooks/tools/build.py sna html      # some volumes / formats
    py/.venv/bin/python cookbooks/tools/build.py --force       # rebuild even what's up to date

A book is rebuilt only when its cookbook.md, its figures or the shared styles
are newer than the output.

Uses the manual's stylesheet and LaTeX header (docs/manual/tools). Check the
recipes first with tools/check_recipes.py; make the figures with
`cd web && npm run cookbook-shots`.
"""
import datetime
import html
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOOKS = HERE.parent
ROOT = BOOKS.parent
OUT = BOOKS / "build"
MANUAL_TOOLS = ROOT / "docs" / "manual" / "tools"
sys.path.insert(0, str(ROOT / "docs" / "manual"))
from build import CHROME_CSS, INDEX_CSS, font_args, nav, nav_file  # noqa: E402  (the manual's font picker and page chrome)
sys.path.insert(0, str(HERE))

VOLUMES = ["core", "sna", "statistics", "organizations", "social", "biology", "text", "infrastructure", "software", "investigations", "ecology", "epidemiology", "sports", "brain", "archaeology", "economics"]   # reading order


def volumes():
    found = [p.parent.name for p in sorted(BOOKS.glob("*/cookbook.md"))]
    return sorted(found, key=lambda v: VOLUMES.index(v) if v in VOLUMES else len(VOLUMES))


def meta(vol):
    """title/subtitle from the cookbook's YAML block."""
    text = (BOOKS / vol / "cookbook.md").read_text()
    m = re.match(r"---\n(.*?)\n---", text, flags=re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip().strip('"')
    return out


COMMON = ["--from", "markdown+raw_tex", "--toc", "--toc-depth=2", "--syntax-highlighting=tango",
          "--number-sections", "--lua-filter", str(HERE / "level.lua")]
FORMATS = {
    "html": ["--standalone", "--embed-resources", "--css", str(MANUAL_TOOLS / "chrome.css"),
             "--css", str(MANUAL_TOOLS / "manual.css"), "--css", str(HERE / "cookbook.css"),
             "--include-before-body", nav_file("../../", "cookbooks"),
             "--include-after-body", str(MANUAL_TOOLS / "copy-code.html"),
             "--include-after-body", str(MANUAL_TOOLS / "toc.html")],
    "pdf": ["--pdf-engine=xelatex", "-V", "geometry:margin=1in", "-V", "fontsize=11pt",
            "-V", "colorlinks=true", "-V", "linkcolor=[HTML]{1F4E8C}", "-V", "urlcolor=[HTML]{1F4E8C}",
            "-V", "documentclass=article", "-V", "papersize=letter",
            "--include-in-header", str(MANUAL_TOOLS / "header.tex"), "--include-in-header", str(HERE / "level.tex")],
    "epub": ["--css", str(MANUAL_TOOLS / "chrome.css"), "--css", str(MANUAL_TOOLS / "manual.css"),
             "--css", str(HERE / "cookbook.css"),
             "--split-level=1"],
}


STAMPS = OUT / "sources.json"


def source_hash(vol):
    """A hash of what a book is written from: its text and its figures."""
    # shortcut: shared styles (css/lua/tex) aren't hashed, so a style change rebuilds nothing; use --force then
    h = hashlib.sha256()
    for f in [BOOKS / vol / "cookbook.md", *sorted((BOOKS / vol / "img").glob("*"))]:
        if f.is_file():
            h.update(f.name.encode() + b"\0" + f.read_bytes())
    return h.hexdigest()


def build(vol, fmts, force=False):
    src = BOOKS / vol / "cookbook.md"
    OUT.mkdir(exist_ok=True)
    stamps = json.loads(STAMPS.read_text()) if STAMPS.exists() else {}
    digest = source_hash(vol)
    built = False
    for fmt in fmts:
        out = OUT / f"GUESS-for-{vol}.{fmt}"
        args = list(FORMATS[fmt])
        stamp = digest
        if fmt == "html":   # this book's own header: its PDF and EPUB, and Open in GUESS
            i = args.index("--include-before-body") + 1
            args[i] = nav_file("../../", "cookbooks", [("PDF", f"GUESS-for-{vol}.pdf"), ("EPUB", f"GUESS-for-{vol}.epub")], name=f"cookbook-{vol}", app=f"cookbook={vol}")
            stamp = hashlib.sha256((digest + Path(args[i]).read_text()).encode()).hexdigest()   # a new header rebuilds the page
        if not force and out.exists() and stamps.get(out.name) == stamp:
            continue
        extra = font_args() if fmt == "pdf" else []
        cmd = ["pandoc", str(src), "-o", str(out), "--resource-path", f"{BOOKS / vol}:{ROOT}",
               *COMMON, *args, *extra]
        print(f"  {out.relative_to(ROOT)}")
        subprocess.run(cmd, check=True, cwd=BOOKS / vol)
        stamps[out.name] = stamp
        built = True
        STAMPS.write_text(json.dumps(stamps, indent=1, sort_keys=True) + "\n")
    return built


def recipe_index(vol):
    """Each recipe (a level-2 section) in a built book: its anchor, title, chapter and code,
    for the app's help search (deep links into the book)."""
    page = (OUT / f"GUESS-for-{vol}.html").read_text()
    text = lambda h: html.unescape(re.sub(r"<[^>]+>", "", h)).strip()
    out, chapter = [], ""
    parts = re.split(r'(<h[12][^>]*id="[^"]*"[^>]*>.*?</h[12]>)', page, flags=re.S)
    for i in range(1, len(parts), 2):
        h = parts[i]
        title = " ".join(text(re.sub(r"<span class=\"(header-section-number|level)\"[^>]*>.*?</span>", "", h, flags=re.S)).split())
        if h.startswith("<h1"):
            chapter = title
            continue
        level = re.search(r'<span class="level" data-level="([^"]*)"', h)
        code = "\n".join(text(c) for c in re.findall(r"<pre[^>]*>(.*?)</pre>", parts[i + 1], flags=re.S))
        out.append({"book": vol, "id": re.search(r'id="([^"]*)"', h).group(1), "title": title,
                    "chapter": chapter, "level": level.group(1) if level else "", "code": code})
    return out


def write_recipes():
    """recipes.json: every recipe of every built book (Help's search links to them)."""
    books = [{"book": v, "title": meta(v).get("title", v), "subtitle": meta(v).get("subtitle", "")}
             for v in volumes() if (OUT / f"GUESS-for-{v}.html").exists()]
    recipes = [r for b in books for r in recipe_index(b["book"])]
    (OUT / "recipes.json").write_text(json.dumps({"books": books, "recipes": recipes}, ensure_ascii=False))
    print(f"  {(OUT / 'recipes.json').relative_to(ROOT)} ({len(recipes)} recipes)")


def write_index():
    from datasets import used_by
    items = []
    for vol in volumes():
        m = meta(vol)
        links = " · ".join(f'<a href="GUESS-for-{vol}.{f}">{f.upper()}</a>'
                           for f in FORMATS if (OUT / f"GUESS-for-{vol}.{f}").exists())
        if links:
            links = f'<a href="../../app/?cookbook={vol}">Open in GUESS</a> · ' + links
            items.append(f'<li><div class="t">{html.escape(m.get("title", vol))}</div>'
                         f'<div class="note">{html.escape(m.get("subtitle", ""))}</div>'
                         f'<div class="links">{links}</div>'
                         + (f'<div class="data">Data: ' + " · ".join(f'<a href="data/{f}" download>{f}</a>' for f in used_by(vol))
                            + "</div>" if used_by(vol) else "")
                         + "</li>")
    (OUT / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GUESS cookbooks</title>
<link rel="icon" href="../../favicon.svg" type="image/svg+xml">
<style>
{CHROME_CSS}
{INDEX_CSS}
</style>
</head>
<body>
{nav("../../", "cookbooks")}
<main id="main">
<h1>GUESS cookbooks</h1>
<p class="sub">Short, runnable recipes for network analysis in GUESS, one book per field.
Start with the Kitchen; the field books build on it.</p>
<ul>
{chr(10).join(items)}
</ul>
<footer>Built {datetime.date.today().isoformat()}. Every code sample in these books is run by the build.
In GUESS the data files are already available: open them by name. Sources and licenses: <a href="data/README.md">datasets README</a>.
On the GUESS site, <a href="../">the manual</a> is one level up.</footer>
</main>
</body>
</html>
""")
    print(f"  {(OUT / 'index.html').relative_to(ROOT)}")


def main(args):
    if not shutil.which("pandoc"):
        sys.exit("pandoc not found (https://pandoc.org/installing.html)")
    vols = [a for a in args if a in volumes()] or volumes()
    fmts = [a for a in args if a in FORMATS] or list(FORMATS)
    built = [build(v, fmts, force="--force" in args) for v in vols]
    if any(built) or not (OUT / "index.html").exists():   # its footer has the date: only touch it when a book changed
        write_index()
    write_recipes()


if __name__ == "__main__":
    main(sys.argv[1:])
