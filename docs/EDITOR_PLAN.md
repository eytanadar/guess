# Editor toolbar

An **Edit** toggle in the top bar shows a second row of tools for building and
editing a graph by hand. Every edit writes Gython, like the right-click menu
does, so undo, history(), saved sessions and the console keep working. One
gesture is one undo step.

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
| Add edge | E | Drag node to node (the Alt-drag rubber band, no Alt), or click A then B. After click-click, B is the next start, so a path can be chained; Esc drops the start. Directed graphs get directed edges. | `addEdge(a, b)` |
| Delete | D | Click a node or edge to delete it (a node takes its edges). | `remove(x)` |
| Properties | P | Shows or hides the Properties panel. | |

In every edit tool:

- **Delete / Backspace** removes the selection (one step).
- **Ctrl/Cmd+A** selects everything.
- **Ctrl/Cmd+D** duplicates the selected nodes (below).
- **Double-click a visible label** edits it on the canvas (below). In Edit
  mode this replaces double-click's zoom-to-node.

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

An eyedropper button beside each editable field, and one in the panel header
for "all style fields".

- Click it: the pointer becomes an eyedropper and the status line says
  "Click a node or edge to copy its colour (Esc: cancel)".
- Click a node or edge: its value for that field is set on everything
  selected, one command (`(a, b, c).color = bob.color`, using the source's
  name, so the console shows where it came from). The sampler then turns off.
  Shift-click keeps it on, to try several sources.
- The source doesn't change the selection.
- If the source has no such field (an edge's width onto a node), the status
  line says so and the sampler stays on.
- The header's eyedropper copies the style fields (colour, size, shape, width,
  label shown, and label colour and size if present), not names, labels or
  data fields.
- Hovering a candidate source previews its value in the field.

## Editing labels on the canvas

In Edit mode, double-clicking a node or edge whose label is showing (or
pressing F2 or Enter with one item selected) opens a text box over the
label, in the label's own font and size.

- Enter or clicking away commits `bob.label = "…"`; Esc cancels.
- An empty label is allowed (the label goes blank); the name is unchanged.
- The box follows the node if the view pans or zooms while it is open.
- Hidden labels aren't editable on the canvas (use the panel).

## Edge selection

Selection today holds nodes only (`renderer.selection`). It needs edges too:
a highlight for selected edges, hit-testing on click, box and lasso picking up
edges whose ends are both inside, and `syncSelection` passing edges to Python.
This is the riskiest piece because the renderer, the data table and charts all
read the selection.

## Order

1. Edit button, Select / Add node / Add edge / Delete, keys, Delete-selection.
2. Edge selection.
3. Properties panel with mixed values and multi-item edits.
4. Sampler.
5. Duplicate.
6. Label editing on the canvas.
7. Tests (add, connect, multi-edit, sample, duplicate, rename, undo, delete)
   and entries in the Mouse and gestures guide.

Not planned: a format painter outside the panel (the header eyedropper does
that), copy and paste between sessions, and grouping.
