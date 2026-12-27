# Scale plan

Where GUESS stops scaling, and what to do about it. Measured 2026-12-26 on
`makeRMat(n, 3n, seed=1, directed=False, layout=False)` (average degree
about 6), in Chrome with the real app and in CPython.

## Where it stands

- **10k nodes:** usable. Pan and zoom run at 60 fps, fa2 takes 3 s, fr 15 s,
  betweenness 3.4 s.
- **100k nodes:** slow. Load plus first draw takes 7.8 s, pan and zoom run at
  about 10 fps, fa2 takes 47 s, and fr and betweenness run past 2 minutes.
- **1M nodes:** the browser hangs while loading, and the cell can't be
  stopped. On the desktop, generating the graph takes 55 s and 4.6 GB.

The browser's Python is 2–3× slower than CPython on Python-heavy steps.
Where native code does the work, the two are about even.

## Done (2026-12-26)

- **32-bit index keys.** Pyodide's `np.intp` is int32, so `lo*n + hi` keys
  wrapped above about 46k nodes. That broke the automatic layout and
  `pivotMDSLayout` at 100k. The fix covers `layouts.py`, `bigclam.py`,
  `snapgen.py` and `snapmodels.py`; the remaining `*n+` sites were checked and
  are safe.
- **`distinctColors`.** k-means now runs on at most 256 colours, with the
  distance steps in blocks, and colours repeat past 256 with a printed note.
  `colorize` of 4k classes went from 28 s and 3.4 GB to 2.75 s and 19 MB.
- **`_binpack_positions`.** The 1,000 largest components pack exactly as
  before, and the rest go on shelves. `pivotMDSLayout` at 30k nodes went from
  10.3 s to 0.62 s.
- **igraph without networkx.** `igr.from_graph` builds igraph from arrays.
  `louvainClusters` and `louvainLevels` use it, and at 100k they went from
  2.9 s to 1.4 s with identical results.
- **Betweenness.** The `betweenness` field stays exact. `approxBetweenness(samples=500,
  seed=, cutoff=)` gives an estimate (Brandes and Pich), and a note points to it when
  nodes × edges is above 1e9. At 100k nodes the exact field takes 706 s and the
  estimate 4.3 s, but on a hubless random graph the estimate correlates only 0.53 with
  the exact values.

## Left, roughly in order

1. **Send the scene as binary.** Today each node and edge becomes a dict, then
   JSON, then `JSON.parse` in `worker.ts`, then a `postMessage` copy: 62 MB at
   100k and about 600 MB at 1M, past V8's string limit. Then the error message
   itself fails to send, so the cell never ends.
   - The fix: send typed arrays (positions, endpoints, packed colours) in
     chunks on the transfer list, and make a failed send end the cell with an
     error.
   - This speeds up loading, restyling, undo and layout frames on big graphs,
     but not the algorithms.
   - First step: time the transfer alone at 100k, since the split between
     computing and sending isn't measured yet.
   - Effort: medium to high.
2. **Columnar storage, needed for 1M.** Each node and edge is a Python
   object with a dict of fields, which costs about 4.6 GB at 1M in CPython.
   The browser has 2–4 GB.
   - The fix: store fields as numpy columns, with Node and Edge as thin views.
   - This touches the core data model and almost every command, so it needs
     its own plan before any work starts.
   - With item 1 alone, expect a few hundred thousand nodes in the browser.
3. **More commands onto igraph.** These compute in networkx today:
   `weakComponentClusters`, `biComponentClusters`, `averageClustering`,
   `modularity` and `shortestPath` (one query converts the whole graph).
   - `nx_betweenness` can also use `from_graph`.
   - Results, including the numbering, must stay identical.
   - Effort: low.
4. **Force layouts.**
   - `_rep_dense` pairs every node with every far cell.
   - Every animation step writes positions into each Node object
     (`model.py` `set`/`_store`).
   - The fix: keep positions in numpy, write them back once, and use a
     Barnes–Hut far field. Then the GPU engine in GPU_LAYOUT_PLAN.md.
   - Effort: medium.
5. **Page the data table.** `styles.py:table_data` sends every row and every
   field on open and on each refresh: 2.8 s at 100k, plus about 1 s per cell
   while the table is open.
   - The fix: send the row count and the visible rows. Sorting and filtering
     move to the worker, and copy-all needs its own path.
   - Effort: medium. Worth it only after item 1.
6. **Pan and zoom at 100k:** about 10 fps, limited by the GPU's fill rate on
   long edges. See archive/GPU_DRAWING_PLAN.md and WEBGPU_PLAN.md.
7. **Not checked yet:** `drlLayout` in the browser at 100k. Rechecked after
   the fixes, in the browser at 100k: generating the graph, including its
   automatic layout, takes 6.7 s; `pivotMDSLayout` 5.6 s (it used to fail);
   `louvainClusters` 2.7 s (it used to take 4.3–5.8 s); and colorize of 50k
   classes 4.9 s (it used to fail).
