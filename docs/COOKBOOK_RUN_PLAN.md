# Plan: "Launch" and "Output" buttons in the cookbooks

Status: parked (2026-12-10). Built since, inside the app: Help → Cookbooks shows a book in the
side panel with Run/Insert on each Python block (`web/src/help.ts`, `renderCookbook`). The
standalone books (outside the app) still have no buttons; the steps below are for those.

## Goal

Each code block in the HTML cookbooks gets:

- **Launch**: opens the GUESS web app in a new tab, runs the recipe's blocks up
  to and including this one, and leaves a live session (needed for interactive
  recipes: sliders, panels, capstone apps).
- **Output** (static blocks only): a collapsed panel showing the block's printed
  output and/or figure, computed at build time. No Python runs in the page.

Not planned: running the app live in an inline `<iframe>`. Each page would load
Pyodide (about 10–20 MB, several seconds), and Launch already covers the
interactive case.

## What already exists

- The web app runs Python in the browser (Pyodide in a worker); no server process.
- Shared-session links `#s=<gzip+base64url>`: `packSession`/`unpackSession` and
  the restore in `onReady` (`web/src/main.ts`).
- `?app=1` viewer mode (hides the console).
- `web/demo/cookbook-shots.mjs`: runs a recipe's python blocks in the real app
  and saves the figure to `cookbooks/<vol>/img/NAME.png`. It relies on each
  recipe (`## ` section) being self-contained.
- `cookbooks/tools/check_recipes.py`: runs every block in Python and sees each
  block's output messages.

## Steps

1. `web/src/main.ts`: handle `#run=<gzip+base64url code>` next to `#s=`: write
   the code and `term.submit` it (about 15 lines).
2. `check_recipes.py`: save each block's output segments to
   `cookbooks/<vol>/outputs.json` (keyed by recipe and block index).
3. `cookbooks/tools/build.py` (HTML only): a pandoc Lua filter or an HTML post-process
   that adds under each block a Launch link (the recipe's blocks so far, packed)
   and, when outputs.json or a figure has something, an Output `<details>` panel.
   PDF/EPUB: static output only, or one "Try it" link per recipe.
4. One Playwright test: open a `#run=` link and check that a node count or output appears.

Block kind comes from the build-time data, not from guessing at the code:
a block with output or a figure gets a panel, and every block gets Launch.

## Open questions

- Hosted URL of the web app, needed for absolute Launch links. Default: a build
  option, falling back to a relative `../web/` path.
- URL length: very long recipes in `#run=` may hit browser or server limits. If so,
  fall back to `?app=<manifest url>` with the code in a file next to the HTML.

Scale: 262 python blocks across 11 cookbooks (as of this note).
