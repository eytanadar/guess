# Semantic zooming: plan

Zooming in a GUESS graph today only magnifies. Semantic zooming changes *what* is drawn as the
view gets closer or farther: labels for single nodes appear only once there is room for them,
small details fade in, and from far away whole groups are drawn as one node each, opening into
their members as you zoom in on them.

## Status (2026-12-19)

Built, with the open questions answered: zoom relative to the fitted graph, groups open one at a
time, a click zooms in, zooming never changes the graph, names `zoomGroups` and `labelzoom`.

- Phase 1: the `labelzoom`, `minzoom`, `maxzoom` fields (nodes and edges), their pipes
  (`degree >> labelzoom(4, 0)`, which is `zoomLimitBy`), the zoom in the toolbar.
- Phase 2: `zoomGroups(field, show=, at=, smallest=)` and `>> zoomGroups`; logic in
  `web/src/semzoom.ts`, records from `py/guess/zoomgroups.py`.
- Phase 3: nested fields and `louvainLevels()`.
- Added after: `show="hull"` (closed groups as their shape, open ones a faint shape behind the
  members; a hull opens when each member has about 120 px) and animated opening and closing
  (members spread out from the group and gather back, 400 ms; off with reduced motion).
- Groups also open once their members' box fills 60% of the screen's shorter side (not before
  1.2x the fitted zoom): opening only by the stand-in's size let wide groups open with their
  members spanning up to 2.7 screens.
- Phase 4: SVG, PDF, PNG and `figure` draw what is on screen; `exportHTML` applies the three
  limits (not the groups); saved in sessions and undo; *View → Semantic zoom*; a manual section.

Differences from the plan: labels appear without fading (as screen-sized labels already did);
the minimap shows every node; there is no `figure(zoom=)` or `exportTikZ(zoom=)`
(zoom the view first); the HTML viewer does not draw zoomGroups; no explainer yet.

The plan as written:

## What exists to build on

- **Label activation zoom.** With screen-sized labels (`labels(screen=true)`), each label
  already gets the zoom at which it first fits without overlapping a more important one (Been et
  al.), computed in `renderer.ts` (`activationScales`, `sizeForZoom`). Labels then appear one by
  one as you zoom in. This is semantic zooming for labels, but automatic only: you can't say
  "these labels from zoom 2".
- **Label culling.** `hideOverlappingLabels()` hides labels that would overlap, at every zoom.
- **Groups.** `collapse`, `collapseBy`, `nodeTrix` and the group representations in
  `grouprep.py` (pie, thumbnail, your own marks) draw a group as one node. They *change the
  graph*: the members are removed and a meta-node added, in Python. Semantic zooming should
  not, see below.
- **Glyph marks.** Any group representation is a list of marks (wedge, rect, line, dot) that the
  renderer, SVG, PDF, HTML and TikZ exports all draw. A zoomed-out group can reuse them.
- **Group owner lookup.** `groups.owner_fn` maps each node to the group node that stands for it.
  The renderer needs the same idea to route edges to whichever node is shown.
- **The camera.** The renderer owns it (`scale`, `world.x/y`, `center()`, tweens). Python only
  sends camera requests (`center`, `camera`) and never learns the zoom.

## The main design choice: draw, don't change the graph

Zoom changes many times a second. If semantic zoom ran `collapse`/`expand` in Python, every
crossing of a threshold would be a round trip to the worker, a graph edit, an undo step and a
full patch. Queries such as `degree > 3` would also return different nodes depending on how far
you had zoomed.

So semantic zooming is **display only**. Python sends the rules and the grouping once, and the
renderer decides each frame what to draw. The graph, its fields, selections, queries, undo and
saved states always see every node. `collapse` stays what it is: an edit you choose to make.

## Zoom units

The renderer's `scale` means nothing to a reader (it depends on the graph's coordinates). The
user-facing zoom is **relative to the whole graph fitted**: 1 is "everything in view", 2 is
twice as close, 0.5 is farther out. The renderer computes it from the fitted scale, which is
remembered when the graph is fitted and updated when the layout changes.

The status bar shows the current zoom (`zoom 2.4×`) while semantic zoom rules are on, so
thresholds can be picked by looking.

## Phase 1: thresholds for labels and elements

The smallest useful step, renderer-only apart from new fields.

**New visual fields**, on nodes and edges:

| field | meaning |
|---|---|
| `labelzoom` | the label shows from this zoom in (0: always, the default) |
| `minzoom` | the element is drawn only at this zoom or closer (0: always) |
| `maxzoom` | the element is drawn only up to this zoom (0: no limit) |

They are ordinary fields, so they work with queries, pipes, undo, states and the `.guess` file:

```python
g.nodes.labelzoom = 3                 # node labels only when zoomed in 3×
(degree > 20).labelzoom = 0           # except the hubs: always
degree >> labelzoom(4, 0)             # high degree labeled first: 4× for the least, always for the most
(weight < 2).minzoom = 2              # weak ties appear only up close
```

A command for the common case: `labelsFrom(zoom=3, keep=highest(degree, 10))`.

**Rendering.** The renderer already tests every label each frame (`zoomHidden`); add the
`labelzoom` test there, and a `minzoom`/`maxzoom` test where nodes and edges are drawn (the
WebGL fast path included). Elements fade over a short zoom range (about 15% around the
threshold) instead of popping. When screen-sized labels are on, `labelzoom` is a floor under the
automatic activation zoom: a label waits for both.

**Pipes.** `labelzoom`, `minzoom` and `maxzoom` become channels, so a number field maps to
thresholds the way `>> size` maps to sizes (`smallest`/`largest` become the far and near zoom).

## Phase 2: groups that open as you zoom in

**The command.**

```python
zoomGroups(louvain_class)                         # each community one node from far away
zoomGroups(dept, show="pie", by=jobfun)           # drawn as a representation (grouprep)
zoomGroups(dept, at=1.5)                          # open at 1.5× (default: see below)
zoomGroups(None)                                  # off
louvainClusters() >> zoomgroups                   # as a pipe
```

**What Python sends.** One `zoomGroups` overlay message: for each group its id, name, member
ids, and glyph marks (built with the same `grouprep` code as `showGroupsAs`, so pies,
thumbnails and your own representations all work). It is re-sent only when the grouping, the
representation or the members' fields change.

**What the renderer draws.** Each group has a position (the center of its members, recomputed
when they move, so layouts and morphs carry the groups along) and a size (from the member
count, as `collapse` sizes it). Below the opening zoom it draws the group node and hides the
members; above it, the reverse, cross-faded.

**Edges.** Each frame that a group opens or closes (not every frame), the renderer rebuilds
the edges it draws: an edge whose end is in a closed group is drawn to the group instead, and
parallel edges between the same pair are merged into one, as wide as their count (the
`groupLinks("aggregate")` look). This is `owner_fn` in TypeScript.

**Opening per group, not all at once.** A group opens when *it* is big enough on screen (its
drawn width over about 120 pixels), not at one global zoom. Zooming into one corner then opens
the groups there and leaves the rest closed, which is the point of semantic zoom. `at=` sets a
global zoom instead, for a uniform look. Opening and closing use different thresholds (open at
120 px, close at 90 px) so a group at the edge doesn't flicker.

**Interaction.**
- Hover on a closed group: its name, member count and the representation's legend entry.
- Click: zoom to the group, which opens it. Shift-click selects its members.
- Selection and search: selecting a member of a closed group outlines the group. `zoomTo` a
  node zooms close enough to open its group.
- Labels: a closed group has its name as its label. Members' labels belong to phase 1's rules.

## Phase 3: nested levels

```python
zoomGroups([region, country, city])              # fields from coarse to fine
zoomGroups(louvainLevels())                       # Louvain's own hierarchy, all its levels
```

Each level is a grouping of the one below. A group opens into the groups of the next level, and
the finest level into nodes. Edges are routed to the deepest open ancestor, which is the same
owner lookup walked up the tree. `louvainLevels()` would expose the multilevel partition Louvain
already computes and today discards.

## Phase 4: everywhere else

- **Exports.** PNG, SVG and PDF draw what is on screen at the export's zoom. `figure()` gets
  `zoom=`, so a paper figure can show the coarse view. `exportHTML` carries the rules and the
  groups, and the HTML viewer applies them as you zoom there. TikZ draws one level, chosen with
  `exportTikZ(zoom=)`.
- **Persistence.** Rules and groups live in the view, so they are saved in `.guess` files, undo
  and states, like legends.
- **Minimap.** Draws the coarsest level.
- **Menus.** View → Semantic zoom: *Labels when zoomed in*, *Communities from far away*, *Off*.
- **Docs.** A manual section, and a short explainer that shows the same graph at three zooms.

## Performance

Semantic zooming should make large graphs faster, not slower: far out, the renderer draws a few
hundred group nodes instead of every member. The per-frame cost added is one comparison per
element (thresholds) and one size test per group. Rebuilding the drawn edges is O(edges), only
when a group opens or closes. A test on a 50,000-node graph should show the far view drawing
fewer primitives and the frame time not getting worse.

## Tests

- **Python:** the fields and their defaults; `labelsFrom`; the `zoomGroups` message (members,
  marks, re-sent when members change); persistence and undo; the pipes.
- **Browser:** set the camera to known zooms and check which labels and elements are drawn;
  that a group opens only near it; that edges reroute and merge; that click zooms in and opens;
  no flicker at the threshold (hysteresis); screenshots at three zooms; exports at a zoom.
- **Manual and cookbook** examples run, as always.

## Open questions

1. **Zoom units.** Relative to the fitted graph (proposed) or to the nodes' screen size?
   Relative to fitted is easier to explain; screen size is how phase 2 opens groups anyway.
2. **Per-group or global opening** as phase 2's default (per-group proposed)?
3. **Clicking a closed group:** zoom in (proposed), or select its members?
4. **Should semantic zoom ever change the graph?** This plan says no. The alternative, real
   `collapse`/`expand` on zoom, would let queries see the zoomed-out graph but costs round trips
   and undo noise.
5. **Names.** `zoomGroups` and `labelzoom`, or a single `semanticZoom(...)` command?
