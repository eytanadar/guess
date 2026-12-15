# Editor toolbar

An **Edit** toggle in the top bar shows a vertical bar of tools on the canvas's
left edge, for building and editing a graph by hand. The tools are icons with
tooltips: Select, Add node, Add edge (with its kinds), Brush, Note, Cluster,
Delete. Every edit writes Gython, run the way a node drag is: as a hidden cell, so the
console isn't cluttered, but undo, history(), saved logs and sessions keep
working (Settings → Console → Show hidden commands shows them). One gesture is
one undo step.

Hidden in apps (explainers and other `ui.layout` pages), which bring their own
toolbars.

## Tools

The edit tools join the existing one-at-a-time tools (`setTool` in
`web/src/main.ts`), so picking one turns off Path, Heat, Paint and the rest.
Turning Edit off returns to Select. The single-letter keys work only while
Edit is on and the canvas has focus, never while typing in the console.

| Tool | Key | Behaviour | Gython |
|---|---|---|---|
| Select | V | Click a node or an edge to select it; Shift-click adds or removes one. A box or lasso selects the nodes inside and the edges with both ends inside. Background click clears. Dragging still moves nodes. | `select(...)` |
| Add node | N | Click empty canvas: a node named `n17` (the next free name) appears there and becomes the selection. The tool stays on. | `n17 = addNode("n17"); n17.x, n17.y = …` |
| Add edge | E | Drag node to node (the Alt-drag rubber band, no Alt), or click A then B. After click-click, B is the next start, so a path can be chained; Esc drops the start. Three kinds, in a flyout (hold or right-click the button, or → on it; Shift+E cycles): undirected, directed (first node to second; the rubber band shows an arrowhead) and bidirected (a pair of directed edges, arrowheads at both ends). It starts on directed when every edge in the graph is directed. | `addEdge(a, b)` / `addDirectedEdge(a, b)` / both directions |
| Delete | D | Click a node or edge to delete it (a node takes its edges). | `remove(x)` |
| Brush | B | Applies the brush's properties (below) to what you click: a node or edge, Shift-click a node for it and its neighbours, a box or lasso for everything inside. | `(a, b).color = …; (a, b).size = …` |
| Properties | P | Shows or hides the Properties panel. | |

In every edit tool:

- **Delete / Backspace** removes the selection (one step).
- **Ctrl/Cmd+A** selects everything.
- **Ctrl/Cmd+D** duplicates the selected nodes (below).
- **Double-click a visible label** edits it on the canvas (below). In Edit
  mode this replaces double-click's zoom-to-node.

## Brush

Replaces the Paint tool in the top toolbar (the colour picker stays there for
Path). A brush holds a set of properties and stamps all of them at once.

- **Setting it.** The Brush section of the Properties panel lists the style
  fields (colour, size, shape, width, label shown, label colour, label size),
  each with a checkbox and a value. Only checked fields are applied. A new
  brush has just colour checked, which behaves like the old Paint.
- **Loading it from an object.** An eyedropper in the Brush section: click a
  node or edge and the brush takes its values for every field it has, and
  checks them. "From selection" does the same from a single selected item.
- **Applying.** With the Brush tool, click a node or edge, Shift-click a node
  to include its neighbours, or drag a box or lasso. One command per gesture,
  so one undo step. Each object gets only the fields it has: an edge takes
  colour and width, a node colour, size and shape.
- The brush is kept with the session.
- The per-field samplers stay: they copy one field from one object onto the
  selection, where the brush copies several fields onto whatever you paint.

## Duplicate

On the selected nodes, from Ctrl/Cmd+D, a Duplicate button in the Properties
panel, or the right-click menu.

- Each node is copied with `copyNode(node, newName, x=…, y=…)`: every field
  that isn't read-only, offset 20 screen pixels down and right.
- New name: `bob_2`, `bob_3`, … (the next free one).
- If the label was just the name, the copy's label is its own new name;
  a label set by hand is copied as it is.
- Edges between the duplicated nodes are copied too (with their fields),
  so duplicating a small cluster gives a second cluster. Edges to nodes
  outside the selection are not.
- The copies become the selection, ready to drag. One undo step.

## Properties panel

A docked panel, like Style and Filter, showing the selection.

- **One item:** every field, in an input that fits its type: colour picker
  (the menu's swatches plus a custom colour), number, shape dropdown,
  checkbox, text. Read-only fields (degree and the like) are greyed out.
- **Several items:** the same form; a field whose values differ shows
  *mixed*. A change sets it on every selected item in one command,
  `(a, b, c).color = "red"`.
- **Nodes and edges together:** only the fields both have (colour, label,
  visible, and user fields with the same name). The header says
  "3 nodes, 2 edges".
- A change applies on Enter or leaving the field; there is no Apply button.

Node fields: name, label, colour, size, shape, label shown, visible, user
fields. Edge fields: colour, width, label, visible, user fields.

### Sampler

An eyedropper button beside each editable field.

- Click it: the pointer becomes an eyedropper and the status line says
  "Click a node or edge to copy its colour (Esc: cancel)".
- Click a node or edge: its value for that field is set on everything
  selected, one command (`(a, b, c).color = bob.color`, using the source's
  name, so the console shows where it came from). The sampler then turns off.
  Shift-click keeps it on, to try several sources.
- The source doesn't change the selection.
- If the source has no such field (an edge's width onto a node), the status
  line says so and the sampler stays on.
- Hovering a candidate source previews its value in the field.

## Editing labels on the canvas

In Edit mode, double-clicking a node or edge whose label is showing (or
pressing F2 or Enter with one item selected) opens a text box over the
label, in the label's own font and size.

- Enter or clicking away commits `bob.label = "…"`; Esc cancels.
- An empty label is allowed (the label goes blank); the name is unchanged.
- The box follows the node if the view pans or zooms while it is open.
- Hidden labels aren't editable on the canvas (use the panel).

## Select similar

Find the items that look like (or share a value with) the one you have, as in
Illustrator's Select → Same. It writes the Gython query, so the result is `sel`
and the console shows how it was found.

- **From a field.** Beside each field in Properties (next to the eyedropper), a
  "select the same" button: `select(color == bob.color)`. Numbers get a
  tolerance menu (exactly, ±10%, ±25%): `select((degree >= lo) & (degree <= hi))`.
- **From several fields.** Tick fields in Properties (the same ticks the Brush
  uses, shown in this mode) and "Select similar": the fields joined with `&`,
  `select((color == bob.color) & (style == bob.style))`.
- **Right-click → Select same →** colour, shape, size, label colour, and each user
  field (dept, …), for the clicked item; Shift adds to the selection (`|`).
- Nodes give nodes and edges give edges. With several items selected, "same as
  any of them" (`color in (a.color, b.color)`).
- Undo isn't needed (selecting isn't recorded), but Esc restores the previous
  selection once.

## Shapes (hulls) in the editor

Shapes made by `createConvexHull`, `encircle` or the Cluster tool get the same
treatment as nodes and edges while Edit is on.

- **Select.** Click a shape's body or its label to select it (today a click on a
  shape selects its nodes; in Edit mode that becomes double-click). Selected shapes
  get the selection outline; Shift-click adds.
- **Properties** shows the shape's look, the `_HULL_LOOK` fields: colour, shape
  (hull, ellipse, box, blob, bubble), padding, outline colour and width, visible,
  and its label (text, shown, colour, size, position, background, halo), with the
  same mixed values, lists, eyedroppers and live colour as for nodes.
  A change is `h.color = …` on the shape (`hull(3)` in the command).
- **Brush** paints shapes too: colour and outline go on a shape you click.
- **Delete** removes the selected shapes (`removeConvexHull`); Duplicate does not
  apply. A live shape (made from a query) keeps its query; only its look changes.
- Needs a "hulls" query for the panel (`panel_data("hulls", ids)`) and hull ids in
  the selection message, kept apart like the edges.

## Edge selection

Selection today holds nodes only (`renderer.selection`). It needs edges too:
a highlight for selected edges, hit-testing on click, box and lasso picking up
edges whose ends are both inside, and `syncSelection` passing edges to Python.
This is the riskiest piece because the renderer, the data table and charts all
read the selection.

## Order

Done: 1 (with Brush, Note and Cluster moved into the bar, the edge-kind flyout, hidden
commands, quick tooltips) and 2 (selected edges: a band in the selection colour; `sel`
holds them after the nodes; the box and lasso take edges with both ends inside; a drag from
an edge does nothing, since moving an edge's ends has no clear meaning for the rest of the
graph) and 3 (the Properties panel, `web/src/props.ts`; not yet: renaming a node from it),
4 (per-field samplers; the Brush section and its eyedropper; `setStyle(items, **fields)` —
not `brush`, which Altair code uses as a variable; new items take the last edited look via
`styleLike`; skipped: hover preview of a sampler's source, "From selection") and 5
(`duplicate(items, dx, dy)`, Ctrl/Cmd+D, a panel button and the right-click menu), 6 (the
label box sits where the label is drawn), 7 (the Editing section of the gestures guide) and
8 (Select similar as a dialog, since the console is collapsed in Edit mode: S, a panel button,
the right-click menu; x, y, the name and fields every item shares aren't offered; non-visual
fields are; numbers take a tolerance; `select(..., edges=True)` keeps edges as edges. Also
Add field… in Properties: `addNodeField` / `addEdgeField` and a value for the selection) and
9 (shapes: a click selects one in Edit mode, outlined; Properties edits its look through a
"hulls" panel query; Delete removes it; the Brush paints a shape's colour, outline and label
fields; samplers take values from shapes too). The samplers also preview the hovered node's or
edge's value in their field. All nine steps are done.


1. Edit button, Select / Add node / Add edge / Delete, keys, Delete-selection.
   Paint moves out of the top toolbar into the Edit bar as Brush, colour only
   for now (today's behaviour).
2. Edge selection.
3. Properties panel with mixed values and multi-item edits.
4. Sampler, and the full Brush (property set, loading it from an object).
5. Duplicate.
6. Label editing on the canvas.
7. Tests (add, connect, multi-edit, sample, duplicate, rename, undo, delete)
   and entries in the Mouse and gestures guide.
8. Select similar (below).
9. Shapes (hulls) in the editor (below).

Not planned: named brush presets, copy and paste between sessions, and
grouping.

## After the audit (next edits)

An audit of Edit mode after step 9, worst first. Ticked items are done.

Speed on big graphs
- [x] 1. Commands name the selection (`sel.color = red`) instead of spelling every item,
      whenever they act on the whole selection: Properties, Delete, Duplicate, samplers,
      Brush on a box. Long tuples slow parsing and bloat history, undo and saved sessions.
      Done above 8 items (`editTarget`); shorter ones stay spelled out. Saved history and
      logs (saveHistory, log/stopLog) pin a display selection: the first command using `sel`
      after a selection is made is preceded by `sel = (a, b, ...)`, so a replayed script does
      the same; parallel edges, which `(a - b)` can't tell apart, get a warning comment instead.
- [x] 2. Selected edges and shapes are cheap to draw: the overlay is redrawn on every pan
      and zoom. One stroke for all selected nodes and one for all edges: 0.6 ms for 2000 of
      each. Shape outlines are still recomputed per frame (few are ever selected).
- [x] 3. Properties doesn't reload after its own edits.
- [x] 4. Select similar with many values writes a long `in (...)` tuple. Over 8 values:
      `_like_n_dept = set(y.dept for y in sel)`, then `x.dept in _like_n_dept`.

Missing
- [x] 5. Rename a node (name field in Properties; refuse clashes with commands and nodes).
- [x] 6. Drag an edge's end to another node; Add edge dropped on empty canvas makes a node.
- [x] 7. Clusters: Ctrl/Cmd+G (also a Properties button and the right-click menu) labels
      the selected nodes as the next cluster (`labelCluster`) and draws a live shape,
      `encircle("cluster == 4")`, so editing a node's cluster field moves it in or out.
      With nothing selected, Properties offers Show clusters… (`encircleBy` on a field with
      a few values) and Remove all shapes. Not done: adding to a shape made from a fixed
      list of nodes (only live shapes follow their field).
- [x] 8. Align and distribute: Align… (Properties, right-click) with alignNodes / distributeNodes.
- [x] (dropped) 9. Copy and paste: Duplicate covers it; it would only matter with Cut (left out on purpose so far).
- [x] 10. A shortcut sheet ("?"), and the key in every Edit bar tooltip.

Confusing
- [x] 11. Double-click a shape selects its nodes (today only the right-click menu does).
- [x] 12. Esc: say what it did; it never leaves Edit mode.
- [x] 13. Properties: friendly names and groups (Look, Label, Position, Data), dragging
      numbers (and ↑/↓). No size field: width and height are locked together already.
- [x] 14. Messages ("that edge has no width", sampler prompts) near the pointer, not
      only in the status line.
- [x] (kept as is) 15. The Brush is saved in the browser, not the session.
- [x] 16. Path colour (Settings → Tools) can't be changed without the console.

Access
- [ ] (skipped for now) 17. Keyboard: arrow keys on the Edit bar; walking between nodes with the keys; or
      keep the console open for keyboard users.
- [~] 18. Touch: long press (half a second, held still) opens the context menu (done); still open: a touch way to add to a selection (Shift-click has none).

## Stamps (proposed)

Save a node or edge as an exemplar and use it as a stamp for new ones, instead of only
"the last one edited" (`styleLike`).

- Right-click a node or edge → Save as stamp… (a name, e.g. "hub", "weak tie"). It keeps the
  look fields (`_LOOK`: colour, shape, size, outline, label look; for edges colour, width,
  line style, arrowhead), not the data fields.
- Add node and Add edge get a stamp list (Add edge's flyout already exists; Add node would get
  one the same way): pick a stamp and new items take it; "Last edited" stays the default.
- Properties → Apply stamp ▸ on the selection; the Brush could load from a stamp.
- Gython: `saveStamp("hub", bob)`, `stamp(sel, "hub")`, `stamps()`; stored with the session
  (so a saved session keeps its stamps), unlike the Brush.

Open question: per session (travels with the file) or per browser (like the Brush)?

