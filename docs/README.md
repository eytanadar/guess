# GUESS for the web — documentation

| document | for |
|---|---|
| [manual/MANUAL.md](manual/MANUAL.md) | **the GUESS manual**: the 2006 manual brought up to date (tutorial, data formats, queries, layouts, analysis, states, gestures, interface building, deployment); builds to PDF/HTML/EPUB/Word |
| [USER_GUIDE.md](USER_GUIDE.md) | using the app: console, Gython basics, selection and tools, undo, layouts, analysis, display |
| [API.md](API.md) | every Gython command and field (generated from the docstrings) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | how it works: Pyodide worker, Python package, protocol, renderer, undo |
| [DEVELOPER.md](DEVELOPER.md) | setting up, testing, adding commands/layouts/statistics, conventions |
| [DEPLOY.md](DEPLOY.md) | bundling (`npm run bundle`), web server setup, headers, GitHub Pages, apps |
| [MANUAL_COMPARISON.md](MANUAL_COMPARISON.md) | the 2006 GUESS manual vs. this implementation: what matches, what differs, what was fixed |
| [COMPETITIVE_ANALYSIS.md](COMPETITIVE_ANALYSIS.md) | comparison with Cytoscape, Gephi, Graphistry, notebooks and IDEs; prioritised suggestions |
| [GRAPH_LIBRARIES_PROPOSAL.md](archive/GRAPH_LIBRARIES_PROPOSAL.md) | what GUESS could take from networkx, igraph and Graphviz: ranked proposal plus the full survey notes |
| [LIVE_CELL_PLAN.md](archive/LIVE_CELL_PLAN.md) | built: click a value in the last console command (colour, number, choice, operator) to change it with a widget; the cell is undone and re-run in place |
| [NOTEBOOK_PLAN.md](NOTEBOOK_PLAN.md) | proposed: a Jupyter/marimo-style notebook view as an alternative to the console (not started; decisions open) |

Finished plans (built; kept for their decisions and comparison notes) are in
[archive/](archive/).

Also: [../README.md](../README.md) (quick start), [../PLAN.md](../PLAN.md)
(design decisions, progress log and deviations from the original GUESS), and
the original paper in `output-md/guess-chi2006/`.
