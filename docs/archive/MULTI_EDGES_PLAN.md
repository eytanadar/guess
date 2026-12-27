# Showing multiple edges between two nodes

> **Status: built** (all three phases): `multiEdges()` in `py/guess/multiedges.py`; the drawing is in
> `web/src/renderer.ts` (`computeCurves`, `laneShift`, `drawRec`, `drawMarks`, `svgMarks`,
> `loopCircle`, `toggleExpand`, `hoverExpand`). Tests: `py/tests/test_multiedges.py`, and the
> "multiEdges draws parallel edges…" test in `web/e2e/features.spec.ts`.
>
> Where it differs from the plan below:
> - **No "select all members":** clicking an edge doesn't select edges in GUESS (selection is
>   nodes only). Instead, a merged pair's hover tip reads "N edges · …", and clicking with
>   `expand="click"` opens it.
> - **No new edge columns:** the `order=`/`at=` values go in the view overlay, only for edges that
>   share their pair. It is resent when those fields or the edges change: the graph tracks
>   "watched" fields for this.
> - **Self-loops:** with merge, badge and ticks, a node's self-loops also merge into one, drawn at
>   the widest member's width. Badges and ticks are only drawn on pairs of distinct nodes.
> - **Standalone pages (`exportHTML`)** still draw parallel edges on top of each other, as before;
>   the setting is saved with sessions.

## Where we are

- `web/src/renderer.ts` `computeCurves()` groups the *visible* edges by
  unordered pair and gives each a lane offset (`k - (n-1)/2`).
  `edgePoints()` turns the offset into a quadratic curve. The bulge grows
  with the edge length (`max(CURVE_SPACING, 12% of length)` per lane) and
  has no cap.
- With `curvedEdges()` on, parallel edges get different arc curvatures.
- Every curved edge drops off the GPU path (`fastEdge` refuses a non-zero
  offset) and falls back to Graphics.
- Several self-loops on one node draw as the same circle, so they all
  overlap.
- On the data side there is now `groupEdges()` (and `simplify()`), but they
  are destructive.

Problems at scale:
- 20 parallel edges make a fan wider than the graph.
- Kinds land in random lanes from pair to pair, so a "work" tie isn't in
  the same place twice.
- Self-loops hide each other.
- Big multigraphs lose the GPU path.

## Proposal: one view setting, several strategies

```python
multiEdges("fan")                         # today's behaviour, improved (default)
multiEdges("lanes", order=kind)           # straight, side by side, kinds in fixed lanes
multiEdges("merge")                       # one edge per pair: width = sum of widths, "×5" on hover
multiEdges("stripes")                     # one thick edge striped by the members' colours
multiEdges("badge")                       # one edge with a count bubble in the middle
multiEdges("ticks", at=date)              # one edge; each member a tick placed by a field
multiEdges("fan", expand="click")         # any merged style, opened into a fan on click
```

This only changes the drawing, never the graph. Queries, `degree` and the
data table still see every edge; `groupEdges()` stays the way to change
the data. It is a view setting like `curvedEdges()`, kept in `view`, and so
saved with sessions and pages (`persist.py`, `htmlexport.py`) and sent in
the view overlay.

### The strategies

| style | looks like | good for | notes |
|---|---|---|---|
| **fan** | curves spreading out | a few edges per pair | Improvements: cap the total bulge (`maxSpread=`, about 40% of the edge length) so many edges squeeze together instead of growing; `order=field` puts the same value in the same lane everywhere; self-loops fan out by angle and radius |
| **lanes** | straight lines offset sideways, like rail tracks | kinds of tie (multiplex), with colour by kind | Constant spacing in screen pixels; each lane keeps its own arrowhead. Straight, so it **stays on the GPU path**: offset endpoints feed the existing edge quads |
| **merge** | a single edge | dense multigraphs, transactions | Width = sum of the members' widths (capped), so `g.edges.width = amount` gives a width by total amount for free. The arrowhead shows the direction or both. Hover and the inspector say "5 edges" and list them. GPU path |
| **stripes** | a single "cable" made of coloured bands, each band as wide as its members | showing the mix of kinds on each pair | Uses the members' own colours: colour by kind first, and the stripes show the proportions. Drawn as n thin parallel quads, so it also stays on the GPU |
| **badge** | one line plus a number in a small circle | counting at a glance | The badge sits in the label layer (BitmapText), so it uses the label pools and culling |
| **ticks** | one line with a tick per member, placed along it by a field | dated edges (messages, payments): *when* within the pair | Python sends a 0–1 position per edge (field normalised over all edges). It pairs with the new date support |

### Interaction (any merged style)

- `expand="click"`: clicking a merged edge fans just that pair out; clicking
  again or pressing Esc folds it back.
- `expand="hover"` previews the fan while the pointer is over it.
- Hit testing returns a group id. Selecting a merged edge selects all of its
  members, so `selected().color = red` acts on the whole group.

### Where it has to reach

- **Python, `visuals.py`:** `multiEdges(style, order=None, at=None,
  maxSpread=0.4, expand=None)`. Validate the arguments, store them in
  `view.multi`, and include them in the view snapshot, restore and record.
  - `order=`: send the order as a per-edge rank in the column patches
    (`_EDGE_COLS`).
  - `at=`: send a per-edge position in the same way.
- **Protocol:** a `view.multi` object, plus two optional edge columns (`mo`
  lane rank, `mt` tick position).
- **Renderer:** `computeCurves()` becomes `computeGroups()`, which builds
  pair → members (visible only, ordered by `mo`, then id).
  - `edgePoints()` reads the style.
  - Merged styles draw the representative (lowest id) and skip the others in
    `drawEdges`, the label pass (`1625`), the occupancy grid used for
    placing labels (`1661`), hit testing (`2038`) and SVG export (`2447`).
    Every one of these already goes through `edgePoints()` or that loop.
  - The `fastEdge` test allows lanes, merge and stripes.
  - Self-loop fan in `edgePath()`.
- **Exports:** SVG and PNG follow the drawing automatically. Saved sessions
  and HTML pages get `view.multi`.
- **Docs:** manual 12.3 (the display), a help recipe, the AI rules.

### Tests

- **Python:** argument checks, persistence round trip, and the `mo`/`mt`
  columns sent only while needed.
- **e2e:** for each style, the number of drawn edge instances (as in the GPU
  test). Also: lanes and merge stay on the GPU; clicking a merged edge
  selects all its members; `expand="click"` opens and closes; a pixel check
  that three self-loops don't overlap; SVG export of a merged pair.

## Phases

1. **Plumbing, fan fixes, lanes and merge.** The capped fan, `order=`,
   self-loop fan, lanes and merge (sum width, hover count, select all
   members), all on the GPU path where straight. Covers the common cases.
2. **Stripes and badge.** Both only reuse what phase 1 builds (groups plus
   member colours, label pools).
3. **Expand on click/hover and ticks by a field.** These need new pieces:
   per-pair interaction state, the `mt` column, and ticks drawn as short
   quads.

## Open questions

- The default: keep "fan" (today's look), or switch to "merge" above some
  number of edges per pair (e.g. 8)? I'd keep "fan" and cap it.
- Should "merge" colour by the most common member colour, or by the first?
  I'd use the most common.
- For lanes, should a→b and b→a share the lane numbering or take separate
  sides? I'd use separate sides, as now, so reciprocity stays visible.
