# Architecture

GUESS for the web is a static site. Everything runs in the browser: the graph
model and the Gython language run in Python (CPython 3.14 compiled to
WebAssembly by [Pyodide](https://pyodide.org)) inside a Web Worker; the page
draws the graph with [PixiJS](https://pixijs.com) (WebGL) and hosts the code
console ([CodeMirror 6](https://codemirror.net)). There is no server-side code.

```
┌──────────────────────── page (main thread) ────────────────────────┐
│ main.ts      wiring: toolbar, tools, menus, tooltips, autosave,     │
│              theme, file open/drop, movie recording                 │
│ renderer.ts  PixiJS scene: nodes, edges, labels, hulls, selection,  │
│              focus, camera, hit testing, PNG/SVG export             │
│ console.ts   working cell (CodeMirror) + executed-cell stack        │
│ dock.ts      Python-defined panels/widgets and linked SVG charts     │
│ store.ts     IndexedDB autosave                                     │
└───────────────▲──────────────────────────────┬──────────────────────┘
                │ FromWorker messages           │ ToWorker messages
                │ (scene, patch, out, overlay…) │ (run, move, select…)
┌───────────────┴──────────── worker.ts ────────▼──────────────────────┐
│ Pyodide + numpy + networkx, the `guess` package in /guess_py,        │
│ user files in /data (the working directory); igraph and the compiled │
│ kernel (kernel/ergm_kernel.wasm) load in the background after start  │
│                                                                      │
│  Session (session.py) ── namespace, run(), undo, output, patches    │
│   ├─ compiler.py   Gython → Python 3 AST                             │
│   ├─ runtime.py    helpers compiled code calls (__gop__, __gsub__ …) │
│   ├─ model.py      Graph, Node, Edge, Field, GSet, Journal           │
│   └─ commands, analysis, algorithms, layouts, visuals, states,       │
│      ranges, charts, gui, persist, formats, gdf, gexf, sqlquery      │
└──────────────────────────────────────────────────────────────────────┘
```

## The Python side (`py/guess/`)

| module | role |
|---|---|
| `session.py` | One interactive session: the Gython namespace, `run()`, protected system names, completions, docs, render records/patches, undo/redo stacks, `print` with linked output, selection (`sel`). Talks to the page only through `emit(dict)`. |
| `compiler.py` | Gython → Python. Stage 1 rewrites the infix graph operators (`->`, `<-`, `<->`, `?`, `like`, …) at the token level into marker comparisons so Python's parser gives them comparison precedence; stage 2 is an AST transformer (operators → `__gop__`, attribute access/assignment broadcasting over sets, `-` → `__gsub__`, bare command names auto-called at statement level, protected-name checks). |
| `runtime.py` | The functions compiled code calls. |
| `model.py` | `Graph` (nodes by name and id, edges by id, schemas, change tracking, `remove`/`add` with `g.deleted`, journaled for undo), `Node`/`Edge` (field values in a dict), `Field` (typed column; comparisons build queries), `GSet` (list of elements whose attribute access/assignment broadcasts), `Journal` and `Graph.revert` (undo). |
| `commands.py` | The global commands of the original `Main.py`: loading/saving formats, structure edits, grouping, colour/size mappings (`colorize`, `resize`, `colorBy`, …), `center`, `help`. |
| `analysis.py` | Gephi-style statistics as lazily computed node fields, Louvain communities, structural filters, `shortestPath`, `heatMap`, `paint`, `showOnly`. |
| `algorithms.py` | networkx bridge (`to_networkx`), betweenness, Girvan–Newman/components clusters, random-graph generators. |
| `igr.py` | igraph bridge: `from_graph` builds an igraph graph straight from the GUESS graph; `average_clustering`, `transitivity`, betweenness, distances, cliques, coreness and components run there when igraph is loaded, otherwise the networkx/numpy versions run. Also the igraph-only commands (Leiden, Infomap, DrL, `maxFlow`, …). |
| `ergmkernel.py`, `kernel/*.c` | The compiled kernel and its Python side: see [The compiled kernel](#the-compiled-kernel). |
| `ergm.py`, `bergm.py`, `btergm.py`, `ergmm.py`, `latentspace.py`, `relevents.py` | The statnet family, written from the papers: ERGMs (MPLE, MCMC MLE, `simulate`, `ergmGOF`, count and rank ERGMs) and separable temporal ERGMs (`tergm`), Bayesian ERGMs, bootstrapped TERGMs, latent space models (`ergmm`), relational event models. `formula.py` holds the model formulas they share. |
| `saom.py`, `saomml.py`, `saomviz.py` | Stochastic actor-oriented models (RSiena): method-of-moments estimation, simulation and GOF (`saom.py`), maximum likelihood and Bayesian estimation (`saomml.py`), and `saomPath`, a simulated period replayed on the Timeline (`saomviz.py`). |
| `layouts.py` | All layouts on a numpy snapshot (`_Snapshot`); iterative layouts are generators driven by `_Layouts.run`, which publishes positions ~30×/s and stops cleanly on interrupt. Includes ForceAtlas2, Noverlap and the sampled-stress Kamada–Kawai fast path. Also the ports of s_gd2 (`sgdLayout`) and fCoSE with cose-base (`fcoseLayout`). |
| `colalayout.py`, `ciselayout.py` | Ports of WebCola (stress majorization with VPSC constraints, overlap avoidance, flow) and CiSE with AVSDF (clusters on circles), each registering its command through `install(session)`. |
| `gv.py`, `elk.py` | Graphviz and the Eclipse Layout Kernel, which run as JavaScript/WebAssembly in the worker (loaded in the background by `worker.ts`; ELK through `web/src/elk.ts`). Python builds the input (DOT, or ELK JSON), calls the page synchronously and applies positions and edge routes. |
| `visuals.py` | The `View`: hulls, legends, background, background image, arrow sizes, curved edges, edge colour mode, label options, selection command; sent as one `overlay` message. |
| `states.py`, `ranges.py` | Saved states (`saveState`/`loadState`/`morph`, `field[state]`) and existence-interval queries. |
| `charts.py`, `gui.py` | Linked charts and Python-built panels/widgets/timers/graph events (rendered by `dock.ts`). `gui.py`'s `Story` and `Step` make a scrolling story: the steps run down a panel, and each step's `onEnter()` runs as it reaches the middle (`dock.ts`, case `"story"`). |
| `persist.py` | `.guess` session files (JSON) and apps; also used for autosave. |
| `formats.py`, `gdf.py`, `gexf.py`, `sqlquery.py` | Pajek/GraphML/DL, GDF, GEXF/CSV, `sql()` over SQLite. |

### The compiled kernel

The ERGM sampler (binary, count and rank), the SAOM ministep simulation and
maximum likelihood chains, ergmm's latent space sampler and an all-sources
shortest-path sweep are written in C in `py/guess/kernel/` (`ergm_kernel.c`,
`latent_kernel.c`, `paths_kernel.c`). The path sweep serves stress, domain and
proximity prestige, radiality, integration, `wcloseness` and
`groupCentrality`'s betweenness. `py/guess/ergmkernel.py` loads the kernel in
one of two ways:

- **Browser and desktop app (Pyodide):** `py/tools/build_kernel.sh` compiles
  the three files with clang into one `web/public/kernel/ergm_kernel.wasm`,
  which is committed. `worker.ts` fetches it after igraph and puts its exports
  at `js.guessErgmKernel`.
- **Desktop CPython (tests, scripts):** on first use, `ergmkernel.build()`
  compiles the same C with the system compiler (`cc`, `clang`, `gcc` or
  `cl`) into a shared library, loaded with `ctypes`. The library is cached per
  version of the source in `~/.cache/guess` (or `$XDG_CACHE_HOME/guess`; on
  Windows `%LOCALAPPDATA%\guess\cache`).

Commands that use it take `engine="auto"` (the default): the kernel when it is
loaded and supports every term, otherwise the Python code, which is kept for
each piece. `engine="kernel"` makes a missing kernel an error. Without a
compiler or before the `.wasm` has loaded, everything still runs, more slowly.

### Content outside the package

- **Explainers** (`web/public/explainers/networks/`, `explainers/crowds/`):
  each is an app (`manifest.json` + `main.gy`), and most also have a
  scrolling story (`<id>-story/`) built with `Story`/`Step`.
- **Apps** (`web/public/apps/`): GUESS with its own interface, opened with
  `?app=<manifest>`.
- **Cookbooks** (`cookbooks/<book>/cookbook.md`): recipes built into
  `cookbooks/build/` and shown in the app under *Help → Cookbooks*.

### Execution of one console cell

1. `console.ts` sends `{type: "run", code, cell}`; `worker.ts` sets
   `session.current_cell` and calls `session.run(code)`.
2. `run` starts an undo **journal** on the graph, compiles the Gython,
   computes any lazy statistic the code names (`_prepare_fields`), and
   `exec`s it in the namespace with stdout redirected to `text` messages.
   Expression statements go through `__display__` → an `out` message whose
   segments link to node/edge ids.
3. Model writes go through `Field.set` / `Graph.add*`/`remove*`, which mark
   elements dirty and record previous values/operations in the journal.
4. Long-running code (layouts) calls `session.tick()`, which flushes patches
   about 30 times a second so the display animates. The Stop button writes
   SIGINT into a `SharedArrayBuffer` Pyodide polls (`setInterruptBuffer`),
   raising `KeyboardInterrupt`.
   For the cell's progress ring (`web/src/progress.ts`), the compiler puts
   `__at__(line)` before each top-level statement of a console cell (and
   before command calls in a top-level loop's body), which sends `at` messages;
   long loops call `model.progress(done, total, label)` (throttled to about
   10 messages a second, `progress_span`/`progress_range` for nested work),
   which sends `progress`. The page keeps past run times per command in
   `localStorage` to estimate commands that report nothing.
5. Afterwards `flush()` turns the dirty sets into one `patch` (changed node
   and edge records, removals, packed positions for move-only changes,
   optional morph timing) plus an `overlay` if the view changed, and the
   journal becomes an undo entry if anything changed.

### Undo

Every top-level `run` (and every node drag) records a `Journal`: structural
operations in order (`add`/`rem` of elements, `field`/`unfield` of schema
columns), the *first* previous value of each `(element, field)` written, and
copies of `g.deleted`/`g.bends` if touched. The session also snapshots the
view (hulls, legends, display settings), saved states and ranges, and keeps
them only if they changed. `Graph.revert(journal)` replays it backwards
(structure first, then values, then the deleted/bends dictionaries) **while
journaling**, so the reversal is itself a journal: undo pushes it on the redo
stack and redo reverts it again. The stack holds 50 steps and about 3 million
recorded values. Not undoable: Python variables, files written to `/data`,
downloads. Lazy statistic fields are not journaled (recomputing is harmless).

### Rendering protocol

`protocol.ts` is the single definition of the messages. Python → page:

| message | meaning |
|---|---|
| `scene` | full node and edge records (after loading a graph) |
| `patch` | changed records, removed ids, packed `pos` for move-only nodes, optional `morph` |
| `overlay` | view state: background (null = theme), image, arrows, curvature, edge colour mode, label options, hulls, legends |
| `out` / `text` / `error` | console output (segments link to elements) |
| `center`, `export`, `download`, `image`, `movie` | camera, file output and media |
| `chart`, `ui` | dock charts, panels, widget updates, timers, graph events, status |
| `select` | selection set from Python (`select(...)`) |
| `undone` | undo/redo affected console cell N (strike-through) |
| `ready`, `status`, `done`, `reply` | lifecycle and request/response |

Page → Python: `init`, `run`, `completions`, `docs`, `describe` (tooltip),
`assign` (context menu → variable), `event` (widget/graph/timer callbacks),
`move` (dragged nodes, one undo step), `select` (box/lasso → `sel`),
`snapshot` (autosave), `writeFile` (opened files).

Node records are compact: `{i, name, x, y, w, h, c, a, s, sc, l, lv, lc, v, img}`
(colours as 0xRRGGBB plus alpha); edges `{i, s, t, d, c, a, w, v, l, lv, lc, b}`.

### The renderer

`renderer.ts` keeps only visual state (maps of node/edge records). It redraws
nodes and edges into PixiJS `Graphics` when something is dirty, labels as
pooled `BitmapText` (rendered at 4× and scaled), and an overlay layer for
hover highlights, the selection outline and the marquee. Edges are straight,
quadratic curves for parallel edges, polylines for routed (Sugiyama) edges, or
Gephi-style circular arcs (`curvedEdges`). Focus mode dims everything outside a
node's neighbourhood; label culling hides overlapping labels by priority on
zoom. Hit testing is geometric (nodes, then nearest edge polyline).

### Front-end state that is not in Python

Camera, hover, focus, tool mode, theme (`localStorage guess.theme`), console
width (`guess.consoleWidth`) and command history (`guess.history`). The graph
itself is autosaved to IndexedDB two seconds after changes (a `.guess`
session JSON) and restored on reload.

## Why these choices

- **Pyodide in a worker** keeps the UI responsive during layouts and lets the
  Stop button interrupt Python; the model stays in Python so Gython semantics
  are exactly Python's.
- **numpy** for layouts and statistics; **igraph** (C core, shipped with
  Pyodide) first for heavy statistics; **networkx** (pure Python, loaded
  without its matplotlib dependency chain) as the fallback while igraph isn't
  loaded and for algorithms igraph lacks. PageRank/HITS/eigenvector are numpy
  reimplementations because networkx's versions require scipy.
- **C compiled twice** (WebAssembly and a native library) for the inner
  loops of the samplers and path sweeps, so the browser and CPython run the
  same code; the Python versions remain as the fallback.
- **Patches, not polling**: Python tracks dirty elements and sends deltas, so
  large graphs stay cheap to update.
- **Static hosting**: no backend to run or secure; `coi-serviceworker.js`
  provides cross-origin isolation where the server can't send headers.
