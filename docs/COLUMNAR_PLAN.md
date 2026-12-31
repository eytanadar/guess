# Columnar storage plan

Item 2 of SCALE_PLAN.md: store node and edge field values in numpy columns,
and make Node and Edge thin handles. Written 2026-12-30. Stage 0's two quick
wins are built (2026-12-31); nothing else is.

**Relation to COLUMNS_PLAN.md.** docs/COLUMNS_PLAN.md (2026-12-27) sketched
this work first. Its model.py line numbers are now stale (it puts Node at
:1302; Node is now at :1500). This plan replaces it. It keeps most of that
design and changes six decisions:

1. Removed elements stay in place as dead rows. COLUMNS_PLAN copied a removed
   element's values out to a dict.
2. Each handle refers to its store, and `clear()` swaps in a new store.
3. Values of elements a command creates are not journalled. Built on today's
   model (stage 0).
4. Undo and saved states share one copy-on-write mechanism for columns.
5. Dirty tracking moves to arrays.
6. The bulk-add path comes earlier, because loading is where the memory and
   time go.

## 1. Where it stands (measured)

`makeRMat(100000, 300000, seed=1, directed=False, layout=False)` through
`Session.run`, CPython, tracemalloc:

| | Before stage 0 | After stage 0 (2026-12-31) |
|---|---|---|
| Held after the load | 254 MB | 192 MB |
| Peak during the load | 509 MB | 447 MB |
| Undo of the load | 0.9 s | 0.5 s |
| Redo of the load | did not finish (434 s at 20k) | 3.2 s |

What the 254 MB was made of:
- The load's undo journal, 61 MB: `Journal.note` entries for label, x and y of
  every new node. Gone after stage 0.
- Edge objects, 28.8 MB.
- `_inc` dicts (each node's edges), about 48 MB.
- An empty `_vals` dict on every edge, 19.2 MB.
- Node `_vals` entries, 12 MB. Nodes store 3 values each; edges store none.
  The schemas have 25 node fields and 23 edge fields, whose defaults are shared.

Measured on a bare `Graph()` (no session, no journal), CPython 3.11, numpy 1.26:

| Step | Today |
|---|---|
| Build 100k nodes (label, x, y) and 300k edges | 5.2 s, 171 MB |
| `degree > 6` | 0.169 s |
| `g.nodes.color = "red"` (no journal) | 0.034 s |
| `g.nodes.x` | 0.056 s |
| `degree.max` | 0.19 s |
| `g.edges.width = 3.0`, journalled | 0.67 s, 300k journal entries |
| One read of `n.x` / `n.color` | 348 ns / 820 ns |
| One write `n.x = 1.0` | 486 ns |

Reading one element from a numpy array costs 30–57 ns (`col.item(r)`, or with
a mask check), against 16 ns for `dict.get` or `array.array[r]`.

At 1M nodes, CPython takes 55 s and 4.6 GB to generate the graph
(SCALE_PLAN), and the browser hangs.

## 2. Target design

### 2.1 The store

Each graph has one `Store` per kind, `g._ns` and `g._es`. A store holds:

- `n`, the rows in use; arrays grow by doubling.
- `ids`, int64 per row, always ascending (see 2.3).
- `alive`, bool per row.
- `objs`, row to handle: for nodes, and for edges until stage 9.
- For edges: `src` and `dst` (int32 node rows) and `directed` (bool).
- `cols`, field name to `Column`. A column is made on the first write, not when
  the field is added: a field nobody set costs nothing, and reads give its
  default.
- `epoch`, bumped on every compaction.

A `Column` holds `data` (a numpy array of the field's dtype), `state` (int8 per
row: 0 unset, read the field's default; 1 a value; 2 None) and `shared` (a
copy-on-write flag, see 4). A column whose rows are all state 1 drops `state`
and keeps a flag.

`state` is needed because "unset" is observable today:
- `Field.get` returns `elem._vals.get(name, self.default)` (model.py:928).
- gdf.py changes `f.default` after a load, which changes what every unset
  element reads.
- The journal records `_UNSET`.

### 2.2 Types

| Field type | Array | Notes |
|---|---|---|
| DOUBLE | float64 | NaN is a legal value, never the missing marker |
| INTEGER | int64 | A value outside int64 turns the column into an object column |
| BOOLEAN | bool | |
| VARCHAR | object array, or categorical | Categorical: int32 codes, a category list and a value-to-code dict |
| LIST | object array of `ValueList` | |
| any | object fallback | When a write doesn't fit the dtype |

The object fallback is needed because not every write goes through `coerce`:
`Graph._lazy_field` and `_refresh_lazy` write `elem._vals[name] = v`
uncoerced, and so do about 29 `_vals` writers in other modules.

Categorical columns:
- The built-in color and choice fields always use them: `color`,
  `strokecolor`, `labelcolor`, `labelpos`, `linestyle`, `arrowhead`,
  `edgemark`, `markcolor`.
- A loaded VARCHAR column converts after a bulk load when it has at most
  65,535 distinct values and at most a quarter as many distinct values as
  rows. Otherwise `dept` read from a file holds one str object per row.
- A column with many distinct values (labels equal to names) stays an object
  array pointing at the shared name strings.

Single-element reads return Python scalars (`.item()` or a category lookup),
never numpy scalars: style handling checks `type(v) is int`, and JSON output
depends on Python types.

### 2.3 Rows, ids, removal, compaction, `clear()`

- **Row order = id order = today's `_nodes_list()` order.** This already
  holds: `addNode` and `addEdge` take increasing ids, `add()` keeps id order,
  `renameNode` keeps the node's place, `tidy_names` rebuilds in the same order,
  and `_next_node_id` is never reset.
- **Removal leaves a dead row.** It sets `alive[r] = False` and keeps the
  values; `add()` sets it back. So undo of a removal costs nothing in values,
  the order holds without re-sorting, and undo, `g.deleted`, saved states and
  persist still find removed elements' values.
- **Compaction.** When dead rows pass a quarter of `n` and 64k, they move into
  `store.graveyard` (id to a values dict), live rows are packed in order,
  `epoch` is bumped and `_row` is rewritten on live handles (an O(n) Python
  loop, about 0.1 s per 1M, and rare). A handle whose row was dropped gets
  `_row = -1` and reads from the graveyard.
- **`clear()` swaps stores.** It installs empty stores and journals one op,
  `("stores", old_ns, old_es)`. Old handles keep their `_s` and read their old
  values; undo swaps back. Today `clear()` removes node by node, journalling a
  `("rem", x)` per node and edge and firing `on_node_removed` per node. Ids keep
  counting across stores, so ids on the page never collide.
- **`add()` of an element from an older store** (a variable held across a
  reload) copies its values into the current store, inserted at its sorted row
  with `np.insert`: O(n), but rare.
- **Ids versus rows.** Ids are int64; rows are int32, matching Pyodide's
  `np.intp`. Keys like `a * n + b` are built in int64. A test should flag
  `* n +` without int64.

### 2.4 Adjacency

`Node._inc` (a dict per node, about 48 MB at 100k) goes away. The edge store
keeps a CSR index instead: `indptr` (int64, nodes + 1) and `erows` (int32, 2m,
edge rows sorted by endpoint), built lazily from `src`, `dst` and `alive` with
argsort and bincount, and cached per `g._version`.
- `n.edges`, `getNeighbors`, `degree_of` and `neighbors_of` read slices.
- `degree` for all nodes is `bincount(src[alive]) + bincount(dst[alive])`,
  self-loops counted twice, matching `degree_of`.
- Edges added since the last build go in a small side list that reads merge,
  so `for ...: addEdge(...); x.degree` doesn't rebuild every time. The CSR is
  rebuilt when the list passes 1% of m (about 50 ms at 3M edges in CPython).
- `_inc` stays as a compatibility property returning `{eid: Edge}` from the
  slice, so its 46 readers outside model.py keep working at O(degree).

### 2.5 Handles and identity

- `Node.__slots__ = ("_g", "_s", "_row", "_id", "_name", "__weakref__")`.
- `Edge.__slots__ = ("_g", "_s", "_row", "_id", "_n1", "_n2", "_directed", "__weakref__")`
  until stage 9, when `_n1`, `_n2` and `_directed` become properties.
- **One handle per element.** `store.objs[row]` is the only Node object for
  that row, so `g.nodes["a"] is v1`, `id(x)` stays stable, and `__eq__` and
  `__hash__` (identity) keep their meaning. This matters: GSet set algebra and
  membership use `id(x)`, the journal keys on `id(elem)`, `g.bends`,
  `g.ranges`, `g.timed` and states are dicts keyed by element, and there are
  119 `id(...)` lines in 15 files and many `e._n1 is n` tests.
- **A removed element's handle keeps working**, reading its dead row or its
  graveyard entry. `_alive` becomes `store.alive[x._row]` plus `x._s is store`.
- **Stage 9 (only if needed): lazy edge handles,** made on demand and interned
  in a `weakref.WeakValueDictionary` by row, so `is` and `id()` hold while any
  reference exists. `__eq__`/`__hash__` become `(store, id)` as a safety net.
  Known hazard: code keeping only `id(e)` after dropping `e` could see the id
  reused. Spike S6 audits this.
- **`_vals` compatibility.** During migration `_vals` is a property returning a
  mapping proxy over the element's row (`get`, `[]`, `[]=`, `in`, `update`,
  `pop`, `clear`, `items`, `dict(...)`). Writes through it bypass the journal
  and dirty marks, exactly as `_vals` writes do today. All 137 sites keep
  working while they're moved.

### 2.6 Field API on columns

- `Field.get(elem)` keeps compute and lazy handling, then reads the column by
  `state`.
- `Field._store` keeps every side effect (journal, `lazy_at` reset, weight
  bumping `_version`, `watched`, the visibility cascade, `moved_nodes` and
  bends, `_mark_field`); only the final write changes.
- New bulk methods:
  - `Field.array(rows=None)` returns values and state, or values with the
    default filled in.
  - `Field.set_rows(rows, values)` checks once, journals once (see 4), writes,
    and marks the dirty arrays. The visibility cascade and bends run
    vectorised, or per element only for rows whose `visible`, `x` or `y`
    changed while bends exist.
  - `Field.compute_all()` for the built-in computed fields (degree, indegree,
    outdegree, name, node1, node2, directed, source, destination).
- Lazy fields may return an ndarray aligned with live rows as well as
  `{elem: value}`. There are 9 registrations in 6 files (analysis, netstats,
  egostats, measures, orastats, structure).

## 3. Fast paths

1. **Query predicates.** `Field._query` evaluates `freq > 10` as a mask:
   `alive & (state == 1) & (data > 10)`.
   - The `_safe` rules must hold exactly: None and unset-with-None-default
     match only `==`/`!=` None, and a type mismatch is False. So the vector path
     runs only when the value is a number for a numeric column, a str for a
     VARCHAR column or a bool for a BOOL column; anything else falls back to
     today's loop.
   - On categorical columns the value is compared against the categories once,
     then `np.isin(codes, hits)`. `isin` and `like` work the same way, so a
     regex runs once per category, not per row.
   - `x > y` between two fields compares two columns.
   - Results are GSets built from `objs`, carrying a `_rows` cache
     `(store, epoch, rows)` that mutations invalidate.
2. **Bulk set and get on GSets.** `GSet.__setattr__` and `_bulk_fields` (today
   for 64+ members, then a Python loop in `Field.set_all`) use `_rows` and call
   `set_rows`. `GSet.__getattr__` returns `Values(col.tolist())`. The
   aggregates (`max`, `min`, `avg`, `sum`, `median`, `count`) run on the column,
   keeping today's skipping of None and bool values.
3. **Bulk add.** `Graph.add_nodes(names, **cols)` and
   `Graph.add_edges(src_rows, dst_rows, directed, **cols)` append rows, make
   the handles in one loop, extend `_nodes` with one `dict.update`, journal one
   `("addrows", store, lo, hi)` op and fire one `on_nodes_added(nodes)` event.
   Session is the only graph listener, so it can bind names in one pass. Users:
   the snap generators (the makeRMat path), `metrics._build`,
   `snapmodels._build`, and the GDF, GML, GraphML and edge-list readers, which
   today call `addNode` and then `setattr` per field per element.
4. **`snap()`.** `_Snapshot.__init__` (layouts.py) loops over every node's
   `_vals` and every edge's `_n1._id`. It becomes array reads of `x`, `y`,
   `width`, `height` and `fixed` over live rows, with `src`/`dst` remapped to
   live positions. `index` stays a dict, built once with
   `dict(zip(ids.tolist(), range(n)))`. `write` becomes one `set_rows` each for
   x and y, which also covers SCALE_PLAN item 4's "write positions back once".
   `igr.from_graph` builds from the same arrays, keeping its edge order and
   int64 keys.
5. **Scene and patches.** `node_record` and `edge_record` (session.py) stay for
   small graphs and the rare extras (groups, glyphs, pies, images, ports, bends,
   zoom keys). The bulk of the scene (id, x, y, w, h, color as packed RGBA,
   style, flags) comes from columns; a categorical color column converts each
   distinct color to RGBA once, then `take`. The dirty sets (`g.dirty_nodes`
   and friends, Python sets of ids today) become bool arrays per store plus the
   field-name sets, and `ncols` and `pos` patches are sliced from columns.

## 4. Undo, saved states, session files

**Copy-on-write columns.** A snapshot of a column keeps references to `data`
and `state` and sets `shared`. The next write copies the column first, once.
Arrays grow by `np.resize` into new arrays, so old references stay valid.

**Journal.**
- Single writes keep `values[(id(elem), name)] = (elem, name, old)`, about 200
  bytes an entry.
- When a command notes more than `max(4096, rows/32)` cells of one field, or
  calls `set_rows`, the journal takes one snapshot of the column,
  `("col", store, name, data_ref, state_ref, n_rows)`. Earlier per-cell old
  values go into a private copy of that snapshot and leave the dict; later
  notes on that field are skipped.
- Revert finds changed rows with `(old != cur) | (old_state != cur_state)`,
  writes them back, marks them dirty, and returns the inverse op (a snapshot
  of the current column).
- Elements the command creates are not noted (built, stage 0).
- Structural ops: `("add", x)` and `("rem", x)` for single elements;
  `("addrows", store, lo, hi)`, `("remrows", store, rows)` and `("stores", …)`
  for bulk changes and `clear()`.
- `UNDO_BUDGET` counts entries today; it becomes bytes (about 200 per cell
  entry plus column snapshot sizes).

**Saved states.** `states.Snapshot` copies `dict(n._vals)` for every element.
It becomes, per kind, a copy of the alive ids plus copy-on-write references to
every column. `_restore_into` does its structural `remove` and `add` as now,
then `set_rows` per column. `state_scene` (session.py), which swaps `_vals` on
live objects today, encodes from the snapshot arrays. Waves (ranges.py) use the
same helpers.

**Session files.** `persist.serialize` keeps the v2 JSON format, building each
element's `"vals"` from cells with state 1 or 2, and must produce the same
output (the round-trip tests pin it). `load` uses the bulk-add path. Old files
must load unchanged. A columnar v3 section is open question 5.

**Autosave** serializes the whole session to JSON 2 s after each change
(web/src/main.ts, session.py `save_state_json`). At 1M that is hundreds of MB
per change, whatever the storage. It needs a size gate (open question 2).

**Memory at 1M nodes and 3M edges, CPython** (estimates: the 100k
measurements times 10):

| Item | Today | Columnar |
|---|---|---|
| Journal of the load | about 256 MB of `("add", x)` ops (the 600 MB of values is gone since stage 0) | O(1) with `addrows` |
| Recolor every node, journalled | about 200 MB | about 5 MB (int32 codes and int8 state) |
| Layout moving every node | about 400 MB (2M cells) | 18 MB (two float64 columns and states) |
| `saveState` | about 380 MB (a dict per element) | O(columns) at save, then only columns changed later (x and y: 18 MB) |
| Undo of `clear()` plus load | 4M ops | one store swap |

## 5. Binary transfer (SCALE_PLAN item 1)

The two are independent but share the encoder.
- The transport (typed arrays on the transfer list, chunking, a failed send
  ending the cell) can be done at any time. Today every message goes through
  `json.dumps`, a JS string, `JSON.parse` and `postMessage` (worker.ts). At
  100k it removes the 62 MB of JSON, though Python still builds per-element
  records.
- The encoder should be written on `Field.array` (stage 2). It then runs on
  today's dicts, slowly, and becomes vector-fast when stage 3 lands, with no
  second rewrite.
- The page keys elements by id (renderer.ts holds `Map<number, NodeRec>`). The
  binary scene sends int32 id arrays and edge endpoints as node ids; the
  encoder raises an error above 2^31.
- The renderer holding 1M JS objects in a Map is a separate blocker with its
  own plan.
- Order: stages 0–2, then item 1's transport and encoder, then stages 3 onward.

## 6. Touch points by category

Greps over py/guess; counts are lines, not semantics.

| Category | Pattern (hits / files) | What happens |
|---|---|---|
| A. Model core | model.py | Rewritten: Field, Node, Edge, GSet, Journal, Graph |
| B. Value storage | `._vals` 137 / 40 | Writers: 29 lines in 10 files. Whole-dict copies: 7 (states, ranges, visuals). About 100 readers, mostly `e._vals.get("weight", 1.0)`, become `Field.get` or `Field.array`. The proxy covers all of them until moved. |
| C. Adjacency | `._inc` 66 / 22 | Writes only in model.py; 46 reads outside it, served by the property. Hot readers (neighbors_of, select_edges, `_carry_bends`, commands.py, groups.py) move to the CSR. |
| D. Structure dicts | `g._nodes` 225 / 59, `_node_ids` 43 / 11, `g._edges` 76 / 25 | `_nodes` (name to Node) stays a dict. `_node_ids` and `_edges` become table objects with the dict API, backed by the store. Some `._nodes` hits are other classes' attributes (hulls, messages). |
| E. Element lists | `_nodes_list()` 434 / 118, `_edges_list()` 376 / 110 | Unchanged (they return handles). Hot ones move to rows: `_Snapshot`, `from_graph`, the scene, `table_data`/`field_info`, `cluster_info`/`suggestions`, `unplaced`. |
| F. Handle attributes | `._id` 905 / 86, `._n1`/`._n2` 660 / 112 | Unchanged: slots, later properties |
| G. Identity | `id(x)` 119 / 15, many `is` | Unchanged with canonical handles; audited only for stage 9 |
| H. Public API | `f.get`, getattr/setattr, GSet, queries | No change, and faster |
| I. Tests | `_vals`/`_inc` 28 / 22, `._nodes` 237 / 64 | `_vals` tests run through the proxy, then are moved |
| J. Private writes | `object.__setattr__(x, "_vals"/"_name")` | state_scene is rewritten; the `_name` writes stay |

The query language (compiler.py, runtime.py) reaches values only through Field
methods (`like`, field comparisons, `isin`), so it needs no direct changes.

## 7. Stages

Each stage keeps the pytest and Playwright suites green and is committed on
its own; the full run with `GUESS_EXAMPLES_CHECKED=1` (about 11 min) closes
each stage. Estimates are working days.

**0. Baseline and quick wins on today's model (2 days).** Partly built.
- Built 2026-12-31: `Journal(graph)` records the first new node and edge ids,
  and `note()` skips elements created during the command (undo removes them
  anyway). The edge-colour hint also checks added edges. 254 → 192 MB held
  after a 100k load.
- Built 2026-12-31: `Graph.add` re-sorts only when an element goes back out of
  id order. Redo of a load put elements back one at a time and re-sorted each
  time: 434 s at 20k, now 3.2 s at 100k.
- Left: the benchmark script (section 9), and measuring per-element provenance
  (`_note_provenance`) and node-name bindings (`_bind`: two dict entries and a
  tuple per node, about 13 MB at 100k in a mock).

**1. Pins (2 days).** New tests:
- unset versus default: journal `_UNSET`, the gdf default change, retyping a
  field, the persist round trip;
- single reads return Python types;
- identity: `g.nodes["a"] is a`, stable `id`, a removed handle keeps its
  values, `add()` restores them in order;
- a property test comparing queries (`== != < <= > >=`, `isin`, `like`,
  `hasAny`) on random mixed-type, None-holding fields against a frozen copy of
  today's loop;
- a grep test listing the files allowed to use `_vals`, shrinking stage by
  stage.

**2. Access helpers on today's storage (5 days).** Add `Field.array`,
`Field.set_rows`, `Field.compute_all`, `elem_values(x)` /
`set_elem_values(x, d)`, and the `_node_ids` / `_edges` table API. Move the 29
writers, 7 dict copiers and the hot readers. Write the item 1 encoder on these
helpers. Nothing should change in the measurements; the full suite guards it.

**3. The store behind the helpers (8–10 days; the riskiest stage).** `Store`
and `Column`, dead rows, compaction, `_s`/`_row` slots, the `_vals` proxy, the
`clear()` store swap and the column-snapshot journal ops. `_inc` and
`_n1`/`_n2` stay.
- Measure: memory at 100k (expect about −40%), single access in CPython and
  Pyodide (at most +30%), build time.
- Guards: the undo, states, persist, list-field, field-order, dynamic,
  timed-attribute, provenance, investigate and nodetrix tests, plus new tests
  for remove/add/undo round trips, compaction keeping order, `clear()` then
  undo and redo, and `renameNode` order.

**4. Vector queries, aggregates and bulk sets; array dirty tracking; patches
from columns (5 days).** Measure `degree > 6`, recolor plus undo, and
`g.edges.width = 3`. Guards: the query and list-field tests, the stage 1
property test, undo, and the e2e edit and restyle tests.

**5. CSR adjacency; drop `_inc`; `_Snapshot`, `write` and `from_graph` on
arrays (5 days).** Measure snap(), one fa2 frame, louvainClusters at 100k.
Guards: the layout tests, the igraph tests (identical numbering), the networkx
speed-up tests, continuous layouts.

**6. Bulk add and categorical strings (5 days).** `add_nodes`/`add_edges` and
the bulk event, then generators, then the GDF, GML, GraphML and edge-list
readers. Measure makeRMat at 100k and 1M, and a GML load. Guards: the
generator tests (same seed, same graph), GML, persist, the format tests and
formats.spec.ts.

**7. States, waves and persist on columns; autosave settings (5 days).**
Settings gets an autosave choice: on, delayed (only when idle) or off (open
question 2); switching it automatically by graph size comes later. Measure
`saveState`, morph and `serialize` at 100k. Guards: the states,
dynamics and persist tests, and the morph and slides e2e tests.

**8. SCALE_PLAN item 1, binary transfer,** finishes (its own plan; medium to
high effort).

**9. Lazy edge handles and the `_edges` table on sorted ids (5–8 days).** Only
if the 500k browser goal (open question 1) is still missed after stage 8. Guards: the S6 audit,
then the full suite.

**10. Remove the `_vals` and `_inc` proxies and close the grep test (2 days).**

Total: about 9–11 weeks for stages 0–7 plus 9–10, not counting item 1.

## 8. Spikes before committing

About a day each, on a scratch branch. S1 and S2 should run before stage 3.

- **S1. Per-access cost in Pyodide.** `n.x` and `n.color` through a
  column-backed `Field.get` against the dict version, in the real worker. In
  CPython a numpy scalar read adds 15–40 ns to a 348 ns access. Pass: at most
  +30%. If it fails, try `array.array` storage with `np.frombuffer` views
  (16 ns reads); the catch is that an array exporting a view can't grow, so
  bulk readers must copy.
- **S2. Handle memory at 1M under wasm32.** A CPython mock at 100k measured:
  names 6.4 MB; node handles plus the name and id dicts 19.9 MB; 300k edge
  handles plus the id dict 45.3 MB; name bindings 13.3 MB. That is about
  850 MB at 1M in CPython, half of it edges. Pyodide should be about 0.6×
  (4-byte pointers). This decides whether stage 9 and lazy bindings are
  needed.
- **S3. Categorical columns.** Per-element set and get on a categorical color
  column, `==`/`isin`/`like` on it, and the conversion pass at 1M. Check that
  Color objects and `value_key` grouping behave the same.
- **S4. Copy-on-write undo.** Recolor plus undo at 1M, a per-element loop
  `for n in g.nodes: n.x = …` crossing the switch threshold, and a layout
  followed by undo: memory, and that the result is right.
- **S5. Store swap.** Load, hold a node in a variable, load another graph,
  read the old node, undo, redo, `g.add(old)`.
- **S6. Lazy edges.** Run the suite with an Edge that warns when a second live
  handle is made for one row, to list every place that depends on edge
  identity.
- **S7. Transfer.** Copy a 1M float32 array from numpy to a JS ArrayBuffer and
  post it on the transfer list, to size item 1's chunks.
- **S8. Lazy name binding.** Can a `dict` subclass with `__missing__` serve as
  `exec` globals for compiled cells, in CPython and Pyodide? Names would then
  resolve without 1M binding entries.

## 9. Targets and how to measure

Add `py/tools/bench_scale.py`. For n in 100k and 1M, through a `Session` with
a counting `emit`:
- `makeRMat(n, 3*n, seed=1, directed=False, layout=False)`;
- `session.scene()`, timed apart from the send;
- `(degree > 6).color = red`, then undo;
- `g.edges.width = 3`;
- `max(degree)`;
- `saveState("a")`;
- one `_Snapshot` and one `write`;
- `igr.from_graph`;
- `louvainClusters()`;
- `persist.serialize`.

Record time per step, tracemalloc peak and held memory, and RSS, as JSONL. For
the browser, a `PERF=1`-gated Playwright spec in the style of e2e/perf.spec.ts
runs the same cells and reads the wasm heap size after each step.

| Measure | Today | Target CPython 100k / 1M | Target Pyodide 1M |
|---|---|---|---|
| Held memory after makeRMat | 192 MB / about 2 GB | 120 MB / 1.0 GB after stage 6; 0.6 GB after stage 9 | under 1.2 GB peak heap |
| makeRMat time (no layout) | 11.4 s / 55 s | 1 s / 8 s | under 25 s, no hang |
| `degree > 6` | 0.17 s at 100k | 10 ms / 100 ms | 300 ms |
| Recolor all nodes, journalled, plus undo | about 0.4 s and 20 MB of journal at 100k (inferred) | 20 ms / 200 ms, 5 MB journal at 1M | 0.6 s |
| `g.edges.width = 3`, journalled | 0.67 s at 100k | 30 ms / 300 ms | 1 s |
| `_Snapshot` build | Python loop per node | 5 ms / 50 ms | 150 ms |
| Single `n.x` | 348 ns | at most 450 ns | at most +30% over today |
| `saveState` | about 38 MB at 100k (inferred) | under 1 ms, 0 MB until columns change | |

Drawing and transfer targets belong to item 1 and the renderer plans.

## 10. Out of scope

- Moving algorithms to igraph (SCALE_PLAN item 3).
- Barnes–Hut and GPU layouts (item 4); only the position write-back is here.
- Paging the data table (item 5); `table_data` only switches to reading
  columns.
- The renderer's per-record store and drawing at 1M.
- networkx conversions, which stay per object.
- pandas and arrow.
- Changing field types or coercion rules.
- A columnar `.guess` format (open question 5).

## 11. Open questions

Answered 2026-12-31:

1. **Size goal: 500k nodes in the browser** (no hard limit beyond that). Stage 9
   (lazy edges) and S8 (lazy name binding) are probably not needed; run S2
   first to confirm, and keep them as fallbacks.
2. **Autosave: settings, not a new format.** Settings gets an autosave choice:
   on (as now), delayed (save only after the page has been idle for a while),
   or off. Later GUESS can pick delayed or off on its own for large graphs,
   with a note saying so. No binary or columnar autosave for now. This goes in
   stage 7.

Still open:

3. Should every node name stay bound as a console variable at 1M? It costs
   about 130 MB in CPython and one Python call per node.
4. Keep undo of a whole-graph load at 1M? The store swap makes it cheap.
   Should `UNDO_BUDGET` count bytes?
5. Should `.guess` files get a columnar v3 section for big graphs, and when?
6. Can an element held across a reload and re-added with `add()` take a slow
   path (insertion at its sorted row), or should it get a new id?

## Facts this plan depends on (verified in the code, 2026-12-30)

- Nodes and edges are in ascending id order everywhere: `add()` keeps id
  order, `renameNode` keeps the node's place, and `_next_node_id` is set only
  in `Graph.__init__`.
- "Unset" differs from "default" and is observable (`Field.get`, the gdf
  default change, the journal's `_UNSET`).
- Writes bypass `coerce` in `_lazy_field`, `_refresh_lazy` and 29 `_vals`
  writer lines.
- Identity is load-bearing: GSet algebra and membership use `id(x)`, the
  journal keys on `id(elem)`, and bends, ranges, timed values and states are
  dicts keyed by element. No module uses weakrefs or pickling.
- Session is the only graph listener and binds every identifier-named node into
  the console namespace.
- `_Snapshot` and `write` loop over Python objects, and `write` goes through
  `nd.x = …`, so through the journal, dirty marks and bends.
- GSet bulk set needs 64+ members and still loops `_store` per element; queries
  loop over elements with `_safe`.
- The page keys everything by element id, every message goes through
  `json.dumps`, and autosave serializes the whole session 2 s after each
  change.
- Nothing has been run in Pyodide or at 1M for this plan: those figures are
  extrapolated from 100k CPython measurements and mocks.
