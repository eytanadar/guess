# GUESS for the web — documentation

## Reference

| document | for |
|---|---|
| [manual/MANUAL.md](manual/MANUAL.md) | **the GUESS manual**: the 2006 manual brought up to date (tutorial, data formats, queries, layouts, analysis, states, gestures, interface building, deployment); builds to PDF/HTML/EPUB/Word |
| [USER_GUIDE.md](USER_GUIDE.md) | using the app: console, Gython basics, selection and tools, undo, layouts, analysis, display |
| [API.md](API.md) | every Gython command and field (generated from the docstrings) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | how it works: Pyodide worker, Python package, compiled kernel, protocol, renderer, undo |
| [DEVELOPER.md](DEVELOPER.md) | setting up, testing, the full check before a commit, adding commands/layouts/statistics, conventions |
| [DEPLOY.md](DEPLOY.md) | bundling (`npm run bundle`), web server setup, headers, GitHub Pages, apps |
| [MANUAL_COMPARISON.md](MANUAL_COMPARISON.md) | the 2006 GUESS manual vs. this implementation: what matches, what differs, what was fixed |
| [COMPETITIVE_ANALYSIS.md](COMPETITIVE_ANALYSIS.md) | comparison with Cytoscape, Gephi, Graphistry, notebooks and IDEs; prioritised suggestions |
| [STATNET_WORKSHOPS.md](STATNET_WORKSHOPS.md) | statnet's workshops step by step: what runs in GUESS now and what is missing |
| [COOKBOOK_PROPOSAL.md](COOKBOOK_PROPOSAL.md) | the "GUESS for X" cookbook series: how it was set up and what each book added |
| [DECLARATIVE_DRAGGING.md](DECLARATIVE_DRAGGING.md) | notes on declarative dragging (Horowitz, Blinn and Heer) and what GUESS could take from it |
| [LANDING_DESIGN.md](LANDING_DESIGN.md) | design direction for the landing page (`web/landing.html`) |
| [notebook/](notebook/README.md) | using GUESS from Jupyter |

## Plans

| plan | status |
|---|---|
| [SAOM_PLAN.md](SAOM_PLAN.md) | stochastic actor-oriented models (RSiena): steps 1–7 built 2026-12-25 to 12-27, leftovers listed in the plan |
| [NX_SPEEDUP_PLAN.md](NX_SPEEDUP_PLAN.md) | networkx and pure-Python code moved to igraph, numpy or the C kernel: most rows and batch A (compiled shortest paths) done 2026-12-27 |
| [WASM_PLAN.md](WASM_PLAN.md) | the compiled ERGM, SAOM and latent space samplers and the shortest-path sweep: phases 1–6 built 2026-12-25 to 12-27 |
| [SCALE_PLAN.md](SCALE_PLAN.md) | where GUESS stops scaling (10k fine, 100k slow, 1M hangs): first fixes done 2026-12-26; binary scene transfer next |
| [COLUMNS_PLAN.md](COLUMNS_PLAN.md) | field values in numpy columns instead of per-object dicts (item 2 of SCALE_PLAN): written 2026-12-27, not started |
| [MODEL_DSL_PLAN.md](MODEL_DSL_PLAN.md) | model formulas as Gython objects: steps 1–5 and most of 6 built 2026-12-24; `Prod` and step 7 not started |
| [DYNAMIC_PLAN.md](DYNAMIC_PLAN.md) | dynamic networks, analysis and display: most items done, the rest tracked in its checklist |
| [APPS_PLAN.md](APPS_PLAN.md) | GUESS apps (`?app=<manifest>`): built, apart from the items it lists as not built |
| [EXTENSIONS_PLAN.md](EXTENSIONS_PLAN.md) | extensions that add commands: built, apart from its "Not built yet" list |
| [SCROLLY_PLAN.md](SCROLLY_PLAN.md) | explainers as scrolling stories (`Story`/`Step`): all 108 Networks explainers have one |
| [DSL_REVIEW.md](DSL_REVIEW.md) | review of the Gython DSL and code–view linking (2026-11-10): the four agreed items done 2026-11-11; status at the end |
| [COOKBOOK_RUN_PLAN.md](COOKBOOK_RUN_PLAN.md) | Launch/Output buttons in the standalone cookbooks: parked (the in-app cookbooks have Run/Insert) |
| [PIPES_PLAN.md](PIPES_PLAN.md) | next steps for `>>` pipes: discussed and parked, none built |
| [NOTEBOOK_PLAN.md](NOTEBOOK_PLAN.md) | a Jupyter/marimo-style notebook view as an alternative to the console: proposed, not started |
| [GPU_LAYOUT_PLAN.md](GPU_LAYOUT_PLAN.md) | force layouts on the GPU above a size threshold: not started |
| [WEBGPU_PLAN.md](WEBGPU_PLAN.md) | moving the display to WebGPU: not started; worth it only together with GPU layouts |

Finished plans (built; kept for their decisions and comparison notes) are in
[archive/](archive/), among them the statnet, speed-up, summarization, menu,
editor, semantic zoom, edge marks and edge routing plans, and the graph
libraries proposal.

Also: [../README.md](../README.md) (quick start), [../PLAN.md](../PLAN.md)
(design decisions, progress log and deviations from the original GUESS), and
the original paper in `output-md/guess-chi2006/`.
