# Developer guide

## Setup

Requirements: Node 24+, Python 3.14 (Pyodide's CPython version) and
[uv](https://docs.astral.sh/uv/) or pip, Chrome (for the Playwright tests).
A C compiler (`cc`, `clang`, `gcc`, or `cl` on Windows) lets CPython build the
compiled kernel on first use; without one the tests still pass on the Python
fallback, only slower. Rebuilding the `.wasm` needs clang with the wasm32
target and `wasm-ld` (macOS: `brew install lld`).

```sh
# Python package (runs in Pyodide in the browser; tested under CPython)
cd py
uv venv -p 3.14 .venv && uv pip install -p .venv -r requirements-dev.txt

# front end
cd ../web
npm install
npm run dev            # http://localhost:5173 — reloads on TS/CSS and Python changes
```

The dev server sends the COOP/COEP headers that make the page cross-origin
isolated (needed for interrupting Python). The Python files are imported into
the bundle with `import.meta.glob("../../py/guess/*.py", {query: "?raw"})`, so
editing them reloads the page; there is no separate Python build.

## Tests

```sh
cd py && .venv/bin/python -m pytest -q -n 6   # about 2,800 tests, about 5 minutes
cd web && npm run typecheck && npm run test:e2e
```

Use `python -m pytest` (not the `pytest` script) so `tests/` imports resolve.
`-n 6` runs six workers with pytest-xdist (in `py/requirements-dev.txt`).
Playwright starts its own Vite server on port 5318 and uses your installed
Chrome locally (Playwright's Chromium in CI).

| suite | covers |
|---|---|
| `py/tests/test_gython.py` | the paper's examples, compiler, operators, completions |
| `test_phase1.py`, `test_states.py`, `test_visuals.py`, `test_gui.py`, `test_sql.py`, `test_bends.py` | model, commands, states/ranges, hulls/legends, widgets, SQL, routed edges |
| `test_layouts.py` | every layout (determinism, fixed nodes, quality, the KK fast path) |
| `test_sgd_layout.py`, `test_fcose_layout.py`, `test_cola_layout.py`, `test_cise_layout.py` | the ported layouts: stress against a random layout, overlaps, pinned nodes, repeatability; s_gd2's round-robin schedule, cose-base's overlap separation, VPSC, AVSDF ordering |
| `test_graphviz.py`, `test_elk.py` | Graphviz and ELK through Node, using the same builds as the page (skipped without Node and `web/node_modules`) |
| `test_persist.py` | session files and display settings round trips |
| `test_gephi.py` | statistics, Louvain, filters, paths, palettes, GEXF/CSV, ForceAtlas2, selection |
| `test_undo.py` | undo/redo, drags, history, linked `print` |
| `test_docargs.py`, `test_choices.py` | every command's `Arguments:` block; every text option with fixed values listed in `choices.py` |
| `test_ergm*.py`, `test_saom.py`, `test_paths_kernel.py` | the statnet family and SAOMs; the compiled kernel against the Python code |
| `web/e2e/*.spec.ts` | the real app in Chrome: console, tools, files, selection, undo, theme |

Python output goes through `session.emit`; tests use the `Recorder` fixture in
`test_gython.py` and the `ev(session, expr)` helper. Note that `ev` clears the
recorder, so read `s.rec` before calling it.

## Code map

```
py/guess/          the Python package (see ARCHITECTURE.md for each module)
py/tests/          pytest suites
py/guess/kernel/   the compiled kernel's C (ERGM, SAOM, latent space, shortest paths)
py/tools/          gen_api_docs.py (writes docs/API.md), build_kernel.sh (builds the .wasm)
web/index.html     page shell and toolbar
web/src/           main.ts, renderer.ts, console.ts, dock.ts, worker.ts, protocol.ts, store.ts, style.css
web/e2e/           Playwright tests (helpers.ts: boot, type, run, lastError)
web/public/        coi-serviceworker.js, examples/, kernel/ergm_kernel.wasm, apps/, explainers/
cookbooks/         the cookbooks; tools/ has build.py and check_recipes.py
web/deploy/        server config templates copied into bundles
web/scripts/       bundle.mjs (npm run bundle)
docs/              this documentation; finished plans move to docs/archive/
gdfs/              sample.gdf (the built-in sample graph) and other GDF files
guess-orig/        the original Java/Jython GUESS (reference only; not in git)
```

## Common tasks

### Add a Gython command

Define a function inside the relevant module's `install(session)` and register
it; the docstring becomes `help()`, the hover tooltip and `docs/API.md`.

```python
def install(session):
    g = session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def degreeHistogram(field=None):
        """degreeHistogram() prints how many nodes have each total degree."""
        ...
```

Guidelines:
- Change the graph through attributes (`n.color = c`), `g.addNode`,
  `g.addEdge`, `g.remove`; these mark elements for the next patch **and**
  record undo information. Writing `elem._vals` directly bypasses both.
- Raise `GuessError("...")` for user mistakes; the console shows the message
  without a traceback through the internals.
- Return a `GSet` (with an annotation) for sets of elements so the output is
  linked and works with the set operators.
- For display-level state, extend `View` in `visuals.py` (and `capture` /
  `restore` for undo, `record` for the overlay message, `persist.py` for
  session files).
- Regenerate the reference: `cd py && .venv/bin/python tools/gen_api_docs.py`
  (a test fails if `docs/API.md` is stale).

### Add a computed statistic

Add a function `graph -> {node: value}` (or `({node: value}, INT)`) to
`analysis.LAZY`. It becomes a node field computed the first time it is used.

### Add a layout

Write a generator `_my_gen(snap, ...)` in `layouts.py` that yields `(n, 2)`
position arrays (top-left corners, as node `x`/`y`), and a command that calls
`lay.run(lay.snap(), _my_gen(...))` (or `lay.apply(snap, positions)` for a
one-shot layout). Respect `snap.fixed`. `_repulsion(P, power, cutoff, mass=)`
gives O(n log n)-ish pairwise repulsion for large graphs.

Ports of other tools' layouts follow the same pattern: `sgdLayout` and
`fcoseLayout` live in `layouts.py`; Cola and CiSE in their own modules
(`colalayout.py`, `ciselayout.py`), each with an `install(session)` that
registers its command and is called from `Session.__init__`. Port from the
original source rather than from the paper, and note deviations in the
docstring.

Layouts that run in JavaScript (Graphviz in `gv.py`, ELK in `elk.py`) are
loaded by `worker.ts` in the background after start-up and exposed as a
synchronous global (`guessGraphvizLayout`, `guessElkLayout`) that Python calls
through `js`. ELK's loader, `web/src/elk.ts`, evaluates elkjs's worker script
against a stand-in `self`, so it doesn't take over the Pyodide worker's
messages. Each module also has a `node_runner` that drives the same build
through Node, for the Python tests.

### Change the compiled kernel

After editing `py/guess/kernel/*.c`, rebuild the WebAssembly with
`sh py/tools/build_kernel.sh` and commit `web/public/kernel/ergm_kernel.wasm`:
web and desktop builds use the committed file and need no toolchain. CPython
rebuilds its own library by itself (the cache name carries a hash of the
source). Keep the Python version of each piece working: it runs when the
kernel isn't there, and the tests compare the two.

### Change the protocol

Edit `web/src/protocol.ts` (the single source of truth), then the emitter in
Python (`session.emit({...})`) and the handler in `main.ts` (`worker.onmessage`)
or `worker.ts` (`handle`). Keep messages JSON-serialisable: the Python test
recorder enforces it.

### Python conventions

- Docstrings describe each argument in an `Arguments:` block, with at least
  two spaces between the name and its description (`test_docargs`).
- A new text option with a fixed set of values goes in `py/guess/choices.py`
  (`test_choices`), so completion and the live-value lists offer it.
- GPL R packages (statnet, sna, ergm, RSiena, …) are implemented from their
  papers, manuals and help pages only, never from their source code. Compare
  with them by numbers (run R and check the results).

### Front-end conventions

- No framework; plain DOM + CSS variables (`style.css` tokens; dark theme via
  `prefers-color-scheme` and `html[data-theme]`).
- The renderer never talks to the worker; `main.ts` wires events.
- Anything the user does that changes the model goes through Python as Gython
  (`term.submit("...")`) so it appears in the console, the history and undo.

## Debugging tips

- `to_python("a->b")` (in `guess.compiler`) shows the Python a Gython snippet compiles to.
- In the browser console, worker errors appear as `error` messages in the GUESS console.
- `?load=<url>` opens a graph or session at startup; `&app=1` hides the console.
- Clear autosave: DevTools → Application → IndexedDB → `guess`.

## Rebuilding the documentation

After changing commands, docstrings or the UI, bring every document up to
date. All paths are from the repository root. The Python steps use the
package's virtualenv (`py/.venv`), and the screenshot steps need `web/`
installed (`npm install`) and, for the PDFs, pandoc 3 and XeLaTeX.

| what | where | rebuild | check |
|---|---|---|---|
| Colour scales | `py/guess/_colorscales.py` | `node py/tools/gen_colorscales.mjs` (reads d3-scale-chromatic and vega-scale from `web/node_modules`) | `py/tests/test_colorscales.py` |
| Command reference | `docs/API.md` | `cd py && .venv/bin/python tools/gen_api_docs.py` | a pytest test fails when it is stale |
| Manual | `docs/manual/MANUAL.md` → `docs/manual/build/` | `py/.venv/bin/python docs/manual/build.py` (or `… build.py pdf html` for some formats) | `cd py && .venv/bin/python ../docs/manual/tools/check_examples.py` runs every example |
| Manual figures | `docs/manual/img/` | `cd web && npm run manual-shots` (or `-- hive fa2` for some) | look at them |
| Cookbooks | `cookbooks/<book>/cookbook.md` → `cookbooks/build/` | `py/.venv/bin/python cookbooks/tools/build.py` | `cd py && .venv/bin/python ../cookbooks/tools/check_recipes.py [book]` runs every recipe |
| Cookbook figures | `cookbooks/<book>/img/` | `cd web && npm run cookbook-shots` (or `-- book[:figure]`) | look at them; figures named `app-…` capture the whole window, the others the graph |
| Explainers | `web/public/explainers/networks/<id>/` (`manifest.json` + `main.gy`), listed in `index.html` there | nothing to build: they are served as they are and opened with `?app=explainers/networks/<id>/manifest.json` | `cd py && .venv/bin/python -m pytest -q tests/test_explainers*.py` drives each one's controls; `cd web && npx playwright test e2e/explainers.spec.ts` opens each one in the browser |
| Gestures guide | `web/public/help/` | `cd web && npm run help-shots` | look at them |

Details are in [docs/manual/README.md](manual/README.md),
[cookbooks/README.md](../cookbooks/README.md) and, for the explainers,
[web/public/explainers/networks/PLAN.md](../web/public/explainers/networks/PLAN.md).

The built manual and cookbooks are committed, so the links in the top-level
README work. `npm run build` copies them into the site (`manuals/`, which
*Help → Manual* and *Help → Cookbooks* open), and the explainers come along
with the rest of `web/public/`. The full check before a commit, in this order:

```sh
cd py && .venv/bin/python tools/gen_api_docs.py
cd .. && py/.venv/bin/python docs/manual/build.py
git checkout docs/manual/build/tikz/example.pdf    # rebuilt each time, not a real change
cd py && .venv/bin/python ../docs/manual/tools/check_examples.py
.venv/bin/python ../cookbooks/tools/check_recipes.py
cd .. && py/.venv/bin/python cookbooks/tools/build.py
cd py && GUESS_EXAMPLES_CHECKED=1 .venv/bin/python -m pytest -q -n 6
cd ../web && npx tsc --noEmit && npx playwright test    # includes the explainers
```

`GUESS_EXAMPLES_CHECKED=1` skips the pytest test that reruns the manual's
examples, since `check_examples.py` just did.

## Gestures guide screenshots

The in-app "Mouse and gestures" guide (`web/src/gestures.ts`) uses screenshots
in `web/public/help/`. Regenerate them after UI changes with
`npm run help-shots` (all) or `npm run help-shots -- ring edge` (some).

## Demo video

`web/demo/` rebuilds the narrated demo after changes (see its README):
`npm run demo:script` (Claude rewrites the script), `npm run demo -- --dry-run`,
then `npm run demo`. When UI selectors change, update the action table in
`web/demo/PROMPT.md`.

## Releasing

1. Bump `version` in `web/package.json`.
2. Run both test suites.
3. `npm run bundle` (and/or `npm run bundle -- --offline`), see [DEPLOY.md](DEPLOY.md).
