# Columns plan

Moving node and edge field values out of per-object dicts into numpy columns,
with Node and Edge as thin handles. This is item 2 of SCALE_PLAN.md, and it
pairs with item 1 there (binary scene transfer): once values live in columns,
the scene can be sent as the columns themselves.

Written 2026-12-27. Nothing here is built yet.

## Goals and non-goals

Goals:

- A 1M-node, 3M-edge graph (`makeRMat(1_000_000, 3_000_000, seed=1,
  directed=False, layout=False)`) loads, draws and restyles in the browser,
  inside the 2–4 GB that Pyodide gets.
- Bulk work runs on arrays: field queries (`degree > 3`), set assignment
  (`(degree > 3).color = red`), aggregates (`max(degree)`), layouts reading
  x/y and weight, and `igr.from_graph`.
- The command language does not change. `n.x`, `n.x = 3`, `Node.score = 0`,
  `g.nodes.color = red`, `>> table`, saved states, undo/redo, ranges, exports
  and readers all behave as they do now, and the pytest and Playwright suites
  stay green at every step.

Non-goals:

- No change to the field types (VARCHAR, INTEGER, DOUBLE, BOOLEAN, LIST) or
  to coercion rules (`model.py:83` `coerce`).
- No change to the `.guess` save format in the first pass (`persist.py`
  keeps writing per-element value dicts; a columnar save can come later).
- No dataframe library (pandas, arrow). numpy only, which both CPython and
  Pyodide already have.
- Faster algorithms are not the aim. Commands that build networkx graphs stay
  as they are (SCALE_PLAN item 3 covers moving them to igraph).

## Where things stand

Measured with the 100k probe (`makeRMat(100000, 300000, seed=1,
directed=False, layout=False)`, CPython, `sys.getsizeof`):

| Per element | Bytes |
|---|---|
| Node object (`__slots__`) | 88 |
| Node `_vals` dict (label, x, y) | 184, plus 96 for the value objects |
| Node `_inc` dict (edge id to Edge) | 321 on average |
| Node name string | about 50 |
| Edge object | 96 |
| Edge `_vals` dict (empty) | 64 |

That is about 740 bytes a node and 160 an edge, plus about 200 bytes a node
in `g._nodes`, `g._node_ids` and `g._edges`: roughly 1.4 GB of graph objects
at 1M, before the scene. Generation peaks at about 510 MB traced at 100k,
so the 4.6 GB at 1M is the objects plus the temporaries of building them
and the scene records.

The data model is in `py/guess/model.py`:

- `Node` (`model.py:1302`) and `Edge` (`model.py:1462`) have `__slots__`
  `_g, _id, _name, _vals, _inc` and `_g, _id, _n1, _n2, _directed, _vals`.
  There is no per-object `__dict__`, so nothing can rely on one today.
  `__getattr__` and `__setattr__` look the name up in `g.node_schema` /
  `g.edge_schema` and go through the `Field`.
- `Field` (`model.py:699`) holds name, kind, type, default and flags.
  `Field.get` (`:745`) reads `elem._vals.get(name, default)`, computed fields
  call `compute(elem)`, and lazy ones (`lazy_at`) refresh through
  `Graph._refresh_lazy` (about `:1822`), which writes `elem._vals` directly.
  `Field._store` (`:789`) journals, handles visibility cascade, bends and
  dirty marking, then sets `elem._vals[name]`.
- An absent key means "unset, read the default". This is observable: the
  journal records `_UNSET` (`Journal.note`, `:1605`), retyping a field keeps
  only set values (`measures.py:628`), and `gdf.py:86` changes a field's
  default after loading, which changes what every unset element reads.
- Queries (`Field._query`, `:861`) loop over `elements()` calling `get` and
  return a `GSet`, a Python list of Node/Edge objects (`:328`). `GSet`
  attribute reads build `Values` element by element (`:345`); bulk sets go
  through `Field.set_all` when the set has 64+ members of one kind (`:388`).
  `GSet.__contains__` hashes `id(x)` (`:407`), so set membership depends on
  object identity.
- Structure: `g._nodes` (name to Node, insertion order), `g._node_ids`,
  `g._edges` (id to Edge), and each node's `_inc`. Ids come from
  `_next_node_id` / `_next_edge_id` and are never reused, also across
  `clear()`. Removed elements keep their objects and values: `remove()` puts
  them in `g._deleted` (`:1934`) and `add()` puts the same objects back
  (`:1961`), which is how undo, `g.deleted` and saved states restore them.
- Undo (`Journal`, `:1592`; `Graph.revert`, `:2067`; driven from
  `session.py:503`, `:643`, `:861`, `:988`) records structural ops by
  object and the first old value per `(id(elem), name)`.
- Saved states (`states.py:25` `Snapshot`) copy `dict(n._vals)` for every
  node and edge, keyed by object, and `_restore_into` (`states.py:155`) puts
  the dicts back. `Session.state_scene` (`session.py:1908`) swaps `_vals`
  in place to render a state.
- Waves and time (`ranges.py:478-507`) copy `_vals` per element, and
  `g.ranges` / `g.bends` are dicts keyed by Edge or Node objects.
- The scene: `Session.scene` (`session.py:1927`) builds one dict per element
  with `node_record` (`:1753`) and `edge_record` (`:1861`); `flush`
  (`:1994`) sends patches, already partly columnar for simple fields
  (`_columns`, `session.py:70`; `_NODE_COLS`, `:52`) and as a flat position
  list. The worker sends every message as `json.dumps` to a JS string,
  `JSON.parse`, then `postMessage` (`web/src/worker.ts:94-104`). The desktop
  app is Electron over the same Pyodide worker, so there is one transport to
  change.
- Algorithms: `igr.from_graph` (`igr.py:142`) already builds int64 endpoint
  arrays from the objects; layouts read `nd._vals` and edge weights into
  numpy (`layouts.py:73`, `:91`, `:2814`, `:3268`).

How much code reaches past the `Field` API (grep over `py/guess`, line
counts):

| Pattern | Files | Lines |
|---|---|---|
| `._vals` | 36 | 105 |
| `._inc` | 22 | 66 |
| `._n1` / `._n2` | 101 | 546 |
| `._id` | 80 | 641 |
| `_nodes_list()` / `_edges_list()` | 112 | 668 |
| `getattr(elem, …)` / `setattr(elem, …)` | about 35 | 79 |
| pickling (`pickle`, `__reduce__`, `__getstate__`) | 0 | 0 |

The `_vals` users are the real migration work: `states.py` (14),
`model.py` (14), `session.py` (7), `investigate.py` (6), `visuals.py`,
`ranges.py` (5 each), `persist.py`, `netops.py`, `measures.py`, `layouts.py`,
`ergm.py` (4 each), and single uses in about 20 more. `_n1`, `_n2`, `_id`
and `_nodes_list()` can keep working unchanged, which is why the plan keeps
them as attributes of the handles.

## Proposed design

### The column store

One `Columns` object per kind on the graph (`g._ncols`, `g._ecols`), holding:

- `rows`: the number of rows in use. Row i belongs to one element; the
  Node or Edge object gets a `_row` slot. Arrays grow by doubling.
- One array per stored field, created on first write, not when the field is
  added (a field nobody has set costs nothing, and reads give its default).
- A `set` mask per field (a bool array), so "unset" survives: reads give
  `default` where the mask is false. This keeps `_UNSET` in the journal,
  retyping, `gdf.py` default changes and persist output exactly as now. A
  field whose every row is set can drop its mask (a flag) to save memory.

Dtypes by field type:

| Type | Array | Missing value |
|---|---|---|
| DOUBLE | float64 | mask (NaN is a legal value today) |
| INTEGER | int64 | mask |
| BOOLEAN | bool | mask |
| VARCHAR | object array of str, or categorical | mask (None is stored as unset or as None in the object array) |
| LIST | object array | mask |

Categorical strings: `color`, `labelpos`, `linestyle`, `arrowhead`,
`edgemark` and loaded text fields with few distinct values store int32
codes plus a category list. A column starts as an object array and converts
when it is large (say 10k rows) and has under 1/16 distinct values; it goes
back to objects if it passes 2^31 categories, which will not happen in
practice. `Field.categorical` already exists (`model.py:1792`) as a user
flag; the storage choice is separate and invisible.

Colors are normalized strings today (`Field._check`). They stay strings in
the API; the column is categorical, and the scene encoder keeps a code to
RGBA table so it converts each distinct color once.

Computed fields (`name`, `degree`, `indegree`, `outdegree`, `node1`,
`node2`, `directed`, `source`, `destination`) keep their `compute`
functions for single reads and gain a vectorized `compute_all` for queries
(degree from `np.bincount` over the endpoint arrays). Lazy fields
(betweenness, louvain_class) write a whole column in `_refresh_lazy`.

### Rows, removal and compaction

Removed elements must keep their values: undo, `g.deleted`, `add()` and
saved states all hand back the same objects with their old values. The
store does this by detaching:

- On removal, the element's row values are copied into a small dict on the
  object (`_vals`, now only used while detached), and the row is marked dead.
- On `add()`, the element gets a fresh row at the end and the dict is
  written back, then dropped.
- Dead rows are compacted away when they exceed a quarter of the rows, and
  always before a full scene send or export. Compaction keeps row order,
  rewrites `_row` on live objects, and is O(rows).

Row order equals `g._nodes` / `g._edges` insertion order (removals delete,
restores append, renames keep their place), so `_nodes_list()` order and
column order agree and `g.nodes.x` can be a slice of a live mask.

Detaching costs memory only for removed elements, which is the case today
too. `clear()` detaches everything, which at 1M is slow and large; the
cheaper path is to keep the whole old `Columns` object in the journal and
point the old objects at it (an open question below).

### Edge endpoints and adjacency

`Columns` for edges also keeps `src`, `dst` (int64 node rows) and
`directed` (bool). `Edge._n1` and `_n2` stay as object slots in the first
phases, since 546 lines use them. `Node._inc` (321 bytes a node) is replaced
later by a CSR index (`indptr`, `edge_rows`) built from `src`/`dst` on
demand and dropped on structural change; `n.edges`, `getNeighbors` and
`degree` read from it. Pair keys (`lo * n + hi`) are int64 everywhere: in
Pyodide `np.intp` is int32 and wraps above about 46k nodes (SCALE_PLAN,
done list).

### Node and Edge as handles

Phase by phase:

1. Same objects, same identity, `_vals` gone: `__slots__` become
   `_g, _id, _name, _row, _inc` (Node) and `_g, _id, _n1, _n2, _directed,
   _row` (Edge). `__copy__` and `__deepcopy__` still return self. GSet
   membership by `id()`, dicts keyed by elements (`g.ranges`, `g.bends`,
   `Snapshot`), and `is` comparisons (about 980 lines match `is e`/`n is`
   patterns) keep working.
2. Later, if 1M still does not fit: Edge objects created on demand and cached
   in a `WeakValueDictionary` by id, with `__eq__`/`__hash__` on `(graph,
   id)` so a re-created handle equals the old one. That breaks `id()` based
   membership in GSet and any `is` test on edges, so it needs its own audit
   and is gated on measurement (see open questions).

`Node.__getattr__` and `__setattr__` keep their shape; only `Field.get`,
`Field._store` and `Field.set_all` change underneath. `dir(n)` and error
hints do not change.

### Field API on columns

- `Field.get(elem)` reads `col[elem._row]` (or the default where unset) and
  returns a Python scalar (`.item()`), never a numpy scalar, so printing,
  JSON and `type(v) is int` checks (`_read`, `model.py:1147`) keep working.
- `Field._store` writes one cell and keeps all its side effects (journal,
  `lazy_at`, weight version bump, watched, visibility cascade, bends, dirty
  marks).
- New `Field.array(rows=None)` and `Field.mask()` give numpy views for bulk
  readers, and `Field.set_rows(rows, values)` writes many cells, journaling
  once per call (old values saved as an array, not per element).
- `Field.values()` and the aggregates (`max`, `avg`, `median`, ...) use the
  array plus mask. Results must match today's, including how None and bools
  are skipped.

### Queries and sets

`Field._query` compares the column against a scalar or another column with
numpy (`col > 3` and `mask`), the same `_safe` rules (mismatched types are
simply false, not an error), and builds the GSet from the matching rows.
GSet stays a list of objects in this plan; building it from row indexes is
one list comprehension over a row-to-object list kept by `Columns`. A
row-backed GSet (indexes plus a lazy object list) is a later option, worth
it only if building the list dominates at 1M.

`GSet.__getattr__` and `__setattr__` use `Field.array` / `set_rows` when all
members are of one kind and graph (the same test as `_bulk_fields`), and
fall back to per-element work otherwise.

### Undo and redo

`Journal.values` keeps `(id(elem), name) -> (elem, name, old)` for single
writes. Bulk writes add an op `("cols", field, rows, old_values, old_mask)`
that `revert` undoes with one `set_rows` and turns into its own inverse.
The undo size budget (`session.py:876`) counts array cells. Structural ops
stay object based ("add", "rem", "rename", "field", "unfield"), and since
removal detaches values onto the object, reverting a removal brings them
back as now.

### Saved states and time

`Snapshot` becomes, per kind, the list of member objects plus a copy of
each column and mask over their rows (numpy copies, not a dict per
element). `values_for(elem)` looks up the object's position in the
snapshot. `_restore_into` writes the copied columns back with `set_rows`
after the structural add/remove it already does. `state_scene` encodes the
snapshot's arrays directly instead of swapping `_vals` into live objects.
The waves code in `ranges.py:478-507` copies and restores through the same
helpers. `g.ranges` and `g.bends` stay dicts keyed by object (they are
small and sparse), with a later option of a `range` column.

### Scene transfer

This is SCALE_PLAN item 1, done on top of columns:

- A full scene becomes a header (counts, field names, category tables, gid)
  plus typed arrays: node `id` (int32), `x`, `y`, `w`, `h` (float32), packed
  RGBA (uint32), style (uint8), flags (visible, labelvisible as bits), edge
  `src`/`dst` (int32 node rows mapped to ids on the JS side or sent as ids),
  edge color, width. Labels go as one joined string with an offsets array,
  and only when label fields are visible or set.
- Rare per-element extras (groups, glyphs, pies, images, ports, zoom keys,
  bends) stay JSON records keyed by id, sent alongside.
- In the worker, Python hands numpy buffers to JS (`pyodide.ffi.to_js` on a
  `memoryview`, copied once into a JS `ArrayBuffer`) and `postMessage` puts
  them on the transfer list. Large scenes go in chunks of, say, 256k
  elements, so no single message or string approaches V8's limits.
- A send that fails ends the cell with an error (today the error message
  itself fails to send and the cell never ends).
- `flush` patches already send `ncols` and `pos` as columns; they switch to
  the same typed arrays. The renderer's `applyPatch` / `fromColumns`
  (`web/src/renderer.ts:694`) and `protocol.ts:351` grow a binary path; the
  JSON path stays for small graphs and for tests that read messages.

### Algorithms, readers and exports

- `igr.from_graph` builds from `src`/`dst` and the weight column without
  touching objects.
- Layouts read `x`, `y`, `weight` and `fixed` as arrays and write positions
  back with one `set_rows` per frame (this also covers SCALE_PLAN item 4's
  "write them back once").
- Readers (GDF, GraphML, CSV) and generators (`snapgenerators.py`) add rows
  and columns in bulk through a `Graph.addNodes(names, **columns)` /
  `addEdges(src, dst, **columns)` path; per-element `addNode` stays.
- Exports and `>> table` read columns; `styles.py:table_data` can page from
  the arrays (SCALE_PLAN item 5).

## Compatibility risks

- Code writing `elem._vals` directly (105 lines in 36 files). Each site moves
  to `Field.get`/`_store`, `Field.array`/`set_rows`, or a small
  `elem_values(elem)` / `set_elem_values(elem, dict)` pair for the
  snapshot-style copies. Phase 1 keeps a read-only `_vals` property that
  builds a dict, so missed readers still work while the writers are moved;
  it is removed at the end and a grep test keeps it out.
- Unset versus default must survive (journal `_UNSET`, retype, `gdf.py`
  default changes, persist). The mask is the guard; tests below pin it.
- Numpy scalars leaking out (`np.float64` prints the same but
  `type(v) is float` and JSON differ; `np.bool_` is not `bool`). Every
  single-element read returns Python types.
- NaN: a DOUBLE field can hold NaN today and that is distinct from unset;
  NaN must never be used as the missing marker.
- Integer overflow: INTEGER fields hold Python ints today, which can exceed
  int64. Values outside int64 switch that column to an object array.
- Pyodide `np.intp` is int32: row arrays are fine up to 2^31, but any key
  built as `a * n + b` must be int64.
- Edge order and parallel edges: `from_graph` mimics networkx edge order
  (`igr.py:165-173`); building from columns must produce the same order, so
  clusters and numbering stay identical.
- Field add/remove via undo (`"field"`/`"unfield"` ops) must keep the
  column with the `Field` object, so re-adding a removed field brings its
  values back.
- Extensions and cookbooks that set `n._vals` or rely on per-node dicts.
  Grep `cookbooks/` and `web/public` extension code before phase 4.
- Persist (`persist.py:135`, `:210`): stays per-element dicts in the file;
  only the in-memory side changes. Old saves must load unchanged.

## Phased migration

Each step leaves `pytest` (parallel) and the Playwright e2e suite green and
is committed on its own.

1. **Baseline and guards.** Record memory and time at 100k and 1M (below).
   Add tests that pin unset-versus-default (journal, retype, gdf default
   change, persist round trip), numpy-free single reads, and query results
   on mixed-type fields. Add a test that `_vals` is only used in an allowed
   list of files, shrinking with each step.
2. **Access helpers, no storage change.** Add `Field.array`, `Field.mask`,
   `Field.set_rows`, `elem_values`/`set_elem_values`, and move the 105
   `_vals` sites onto them while `_vals` is still the storage. Tests: full
   suite, plus `test_states.py`, `test_undo.py`, `test_persist.py`,
   `test_listfields.py`, `test_field_order.py`.
3. **Columns behind the helpers.** `Columns` with masks, detach on remove,
   compaction, `_row` slots; drop `_vals` from live objects. Tests: as in
   step 2, plus new tests for remove/add/undo round trips keeping values,
   compaction order, `clear()` then undo, and `renameNode` order.
4. **Vectorized queries, aggregates, bulk sets and bulk journal ops.**
   Tests: `test_queries_v2.py` and the other query/aggregate tests; a property test
   comparing old (per-element) and new query results on random typed fields.
5. **Endpoint arrays and CSR adjacency; `from_graph` and layouts on
   arrays.** Drop `Node._inc`. Tests: igraph result identity tests from
   SCALE_PLAN (louvain numbering, components), layout tests.
6. **Bulk build path** for readers and generators (`makeRMat` first).
   Tests: reader round trips, generator seeds give identical graphs.
7. **Binary scene transfer** (SCALE_PLAN item 1): Python encoder, worker
   transfer list, chunking, failure ends the cell, renderer binary path.
   Tests: a Python test that decodes the binary scene and compares it to
   the JSON records on sample graphs; Playwright e2e for load, restyle,
   undo, morph to a saved state, and the 100k load timing.
8. **Snapshots on columns** and waves through the same helpers.
   Tests: `test_states.py`, the dynamic/waves tests, morph e2e.
9. **Remove the `_vals` compatibility property** and close the grep test.
   Decide on lazy edge handles from the measurements.

## What to measure

Before step 1 and after steps 3, 5, 6 and 7, with
`makeRMat(n, 3n, seed=1, directed=False, layout=False)` at n = 100k and 1M:

- CPython: peak and resident memory after generation (`tracemalloc` and
  RSS), generation time, `(degree > 3).color = red` time, `max(degree)`,
  undo of that recolor, `louvainClusters`, one `fa2` frame.
- Browser (Chrome, real app): load to first draw, scene message size and
  transfer time (split from compute, which is not measured yet), recolor
  to redraw, undo, saved state morph, worker heap from
  `performance.measureUserAgentSpecificMemory` or the devtools snapshot.

Targets: 1M generates and draws in the browser without hanging; memory per
node plus three edges under 300 bytes in CPython; recolor of 1M under 1 s.

## Open questions

- `clear()` at 1M: detach a million rows into dicts, or keep the old
  `Columns` whole in the journal and repoint the old objects? The second is
  cheaper but means an object can belong to a store that is not the
  graph's current one.
- Are 1M Node objects plus 3M Edge objects (about 90 bytes each, plus dict
  entries in `g._nodes`/`g._edges`) small enough after steps 3 and 5? If
  not, lazy Edge handles (phase 2 of the handle design) are next, and they
  need an audit of `is` and `id()` uses on edges.
- Should GSet become row-backed (indexes plus kind) so `degree > 3` on 1M
  nodes never builds a million-item list? This touches set algebra, `>>`
  output and every command taking a GSet.
- Categorical conversion threshold, and whether user text fields should
  convert at all (it is invisible but costs a pass).
- Should the `.guess` file gain a columnar section for big graphs, and
  when?
- How much of `node_record` (groups, glyphs, pies, zoom keys) must reach
  the renderer for a 1M scene, or can extras be fetched on demand?
