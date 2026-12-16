# User guide

GUESS is a graph exploration tool you drive with **Gython**: Python 3 with
operators for selecting and changing nodes and edges. The window has the graph
on the left and the code console on the right (below the graph on narrow
screens; drag the divider to resize).

## Getting a graph in

- **Sample graph** loads the bundled example (402 nodes).
- **Open…** or drag and drop: `.gdf`, `.gexf` (Gephi), `.graphml`/`.xml`, `.gml`, `.dot`/`.gv` (Graphviz),
  `.net` (Pajek), `.dl` (UCINET), `.csv`/`.tsv` (edge table, node table,
  adjacency matrix or list), `.guess` sessions, `.py` scripts (run), images
  (for `setBackgroundImage` or node images).
- From code: `makeFromGDF("file.gdf")`, `makeFromGEXF(...)`, `makeFromCSV("edges.csv", "nodes.csv")`,
  or generators such as `makeBarabasiAlbertRandom(5, 2, 300)`.

Your work is autosaved in the browser and restored when you come back
(variables excepted). **Save** downloads a `.guess` session file.

## The console

Type in the working cell at the bottom and press **Shift+Enter** (or
Cmd/Ctrl+Enter) to run; Enter adds a line, so multi-line code is natural.

| key / action | does |
|---|---|
| Shift+Enter, Cmd/Ctrl+Enter | run the cell |
| Tab | complete (commands, fields, nodes, attributes) |
| ↑ / ↓ on the first / last line | previous / next command from history |
| Esc (in the console) | interrupt running code (also the **Stop** button) |
| Ctrl+L | clear the output |
| **Edit** (or double-click the code) on an executed cell | copy it back into the working cell |
| **Run again** | run that cell's code again as a new cell at the bottom |
| `[n]` | fold / unfold a cell's output |
| **Hide** on an executed cell | collapse the cell to one line (click it to show it again) |

Output that refers to nodes and edges is linked: **hover** to highlight them in
the graph, **click** to select them (and zoom to them), **right-click** for a
menu (colour, size, labels, hide, assign to a variable). This also works for
`print(n)`. Hover a command name for its documentation, or run `help(name)`.

`history()` lists every command you ran this session, in order;
`saveHistory("work.py")` downloads them as a script.

## Gython in five minutes

```python
dept                                  # a field; fields are named like variables
dept == 'dept1'                       # the nodes whose dept is dept1 (a set)
(freq > 100).color = red              # setting an attribute on a set sets it on each
v1.color, v1.size = blue, 20          # nodes are variables named after them
v1 -> v2        v1 <- v2              # directed edges between nodes or sets
v1 <-> v2       v1 - v2               # undirected edges
v1 ? g.nodes                          # any edges between v1 and anything
(dept == 'dept1') & (freq > 10)       # set intersection; | is union
(freq > 100).nodes                    # the nodes those edges touch; (dept == 'dept3').edges: their edges
for n in (dept == 'dept3'):           # sets are iterable
    n.labelvisible = true
dept >> color; totaldegree >> size(5, 30, transform="rank")
pagerank >> size(5, 40, transform="log"); closeness >> color(yellow, red)
gemLayout                             # commands without arguments need no ()
```

See [API.md](API.md) for every command and field.

## Clicking and selecting in the graph

The app explains these itself: **Help → Mouse and gestures** (or the "Mouse &
gestures" tab of the Help panel, F1) has a card with a screenshot for every
gesture below, and a tip appears the first time a gesture becomes available
(e.g. after `circleLayout()`, sliding nodes around the ring).

| gesture | does |
|---|---|
| drag background | pan; mouse wheel / pinch zooms; double-click fits |
| Delete / Backspace | remove the selected nodes (Edit → Delete selected nodes; undoable) |
| drag a node | move it (and the whole selection, if it is selected); recorded as a hidden command (Edit → Settings → Console → Show hidden commands) |
| click a node (**Select** tool) | highlight it and its neighbours; click again or Esc to clear |
| Shift-drag | box-select nodes |
| Alt/Option-drag | lasso-select nodes |
| add Cmd/Ctrl to a box or lasso | add to the selection |
| Shift-click a node | add / remove it from the selection |
| Esc (outside the console), or click the background | leave the current tool, then clear the focus, then the selection |
| right-click | context menu (for the whole selection if you right-click a selected node) |

**Dragging with meaning.**
- After `circleLayout()`, nodes slide around the circle and the others make room.
- Alt-drag from one node to another adds an edge.
- After `scatterLayout(x, y)`, dragging a node edits those two fields.

Each drop is one command in the console, so it can be undone.

The selection is the variable **`sel`** in the console (`sel.color = red`,
`center(sel)`, `showOnly(sel)`), and `select(dept == "dept2")` selects from code.
Selecting writes no code, so the menus that act on the selection name its
nodes (`showOnly((v1, v2))`, `(v1, v2).color = red`), and a saved history
replays without it.

The **Select**, **Lens**, **Path** and **Heat** tools
are the icons in the toolbar; **Brush**, **Note** and **Cluster** are in the bar the **Edit** button opens on the left of the canvas. Path, Heat, Brush and Cluster turn clicks into commands (shown in
the console, so you can edit and re-run them): click two nodes to colour a
shortest path; click a node for a distance heat map; click nodes or edges to
paint them with the Brush's fields, set in the Properties panel (Shift-click paints neighbours too).

## Editing a graph (Edit mode)

The **Edit** button (the pencil in the toolbar) opens a bar of tools beside the graph and
folds the console away. Every change is a command run as a hidden cell, so it can be undone
and is in `history()`. The manual's section 13.7 has the details; in short:

1. **Draw.** *Add node* (N): click empty canvas. *Add edge* (E): drag from node to node, or
   click one then another; let go on empty canvas for a new, connected node. Hold the
   button for directed or bidirected edges. Drag an edge's end to another node to move it.
2. **Select.** Click, Shift-click, box (Shift-drag) or lasso (Alt-drag) nodes, **edges** and
   **shapes**. Double-click a shape for its nodes. *Select similar* (S) picks items that match
   on the fields you tick.
3. **Change.** **Properties** (P) shows the selection's fields under Look, Label, Position
   and Data; a change is set on all of them (*mixed* marks values that differ). Drag a
   number's name or press ↑/↓ to change it; rename a single node in its *name* box; *Add
   field…* adds your own. The eyedropper copies a field from the next item you click.
4. **Paint and stamp.** The **Brush** (B) applies the fields ticked in its section to what
   you click or box. Right-click an item → *Save as stamp* keeps its look as a thumbnail
   under *Stamps*: click it to give the selection that look, and new items take it too.
5. **Organise.** *Duplicate* (Ctrl/Cmd+D), *New cluster* (Ctrl/Cmd+G, with a shape that
   follows the cluster field), *Align…*, and *Show clusters…* (with nothing selected).
6. **Labels.** Double-click a label, or press F2, to edit it in place.

Esc cancels one step and says what it did; **?** lists every key; on a touch screen a long
press opens the right-click menu.

## Undo

*Edit → Undo* / *Redo*, Cmd/Ctrl+Z and Shift+Cmd/Ctrl+Z (or Ctrl+Y)
when the code cell isn't focused, or `undo()` / `redo()` in the console. Each
command is one step (a layout, a file load, `colorize`, a node drag…), up to 50
steps back. Undone cells are struck through in the console; redo restores them.
Undo covers the graph, fields, states, ranges, hulls, legends and display
settings, but not Python variables or downloaded files.

## Layouts and analysis

Layouts animate while they run and can be stopped with Esc/Stop:
`forceAtlas2Layout()` (Gephi's; options such as `linLog=true`,
`preventOverlap=true`), `gemLayout`, `frLayout`, `kkLayout`, `sgdLayout`, `fcoseLayout`, `elkLayout`, `colaLayout`, `ciseLayout(louvain_class)`, `springLayout`,
`mdsLayout`, `sugiyamaLayout`, `radialLayout(v1)`, `circleLayout`,
`binPackLayout`, `hiveLayout(field, position)` (a hive plot: radial axes per
group, nodes placed by a value), `treeLayout`, `noverlapLayout`, plus `rotateLayout`, `mirrorLayout`,
`rescaleLayout`.

Statistics are node fields computed on first use: `pagerank`, `betweenness`,
`closeness`, `harmonic`, `eccentricity`, `eigenvector`, `hub`, `authority`,
`clustering`, `triangles`, `coreness`, `strength`, `component`. Use them like
any field (`(pagerank > 0.01).labelvisible = true`) and run `recompute()` after
editing the graph. `graphStats()` prints a summary; `louvainClusters()` finds
communities (`louvain_class >> color`). Filters return sets: `kCore(3)`,
`egoNetwork(v1, 2)`, `giantComponent()`, `intraEdges(dept)`; `showOnly(...)`
hides the rest and `showAll()` brings it back.

## Display

- *View → Edges → Curved edges* toggles Gephi-style curved edges (`curvedEdges(0.6)` sets the
  curvature); `setEdgeColorMode("mixed")` colours edges by their endpoints.
- `labelOutlines()` and `hideOverlappingLabels()` keep labels readable.
- `encircle(dept == 'dept1', "hull", lavender.alpha(90))`, `Legend()`,
  `GradientLegend(...)`, `setDisplayBackground(black)` (`None` follows the theme); only the
  graph changes: its labels and default colours suit a light or dark background.
- `labelFont("Georgia")` changes the label font; `listFonts()` lists the common fonts this computer
  has, and clicking the name in the last `labelFont(...)` offers them.
- *Edit → Settings…* (⌘,) holds your own preferences, in groups with a search box: the theme
  (**Automatic**, **Light** or **Dark**) and an own background colour, the label font (Chrome and
  Edge can list every installed font), hover lines (lines from names in the console and from chart marks to the graph:
  bundling, dash, width, colour), the code cell (Vim keys, editable values, hidden commands) and the
  language model.
- *File → Export image* saves the view as PNG or SVG; `startMovie()` / `stopMovie()` record WebM.

## States, ranges, charts, apps

`saveState("before")`, change things, then `morph("before", 2000)` animates back.
`addRange(v1, "1-5")` and `Node rcontains 3` query existence intervals.
`plotSizesPie(dept)`, `plotSizes(dept)`, `plotHistogram(freq)` make charts linked to the graph.
`ui.dock(Panel("Edges", Slider(...), Button(...)))` builds controls, and
`exportApp("app.guess", "ui.py")` packages a graph with its interface for
`?load=app.guess&app=1`. See [API.md](API.md) for details.
