# Menus: audit and proposed revision

Status: built (2026-12-21): all four steps, plus the Centrality size-or-color choice, a
check on the Links between groups mode, and the palette listing commands that need a
selection with the reason. Everything is built. Built later: "Lay out just these" (`layoutOnly()`: ForceAtlas2 with the
rest pinned, or another layout sized by edge length and capped by the nodes' old box; a first
version, to improve), "Ungroup" (`ungroup()`, shown for groups that hold
groups), "Show as matrix" for an existing group (`showGroupsAs("matrix", groups=...)`), and
checks on "Draw groups as" (the look every group shares; none when they differ). Changes from the proposal:
- Round edges (Lombardi) stayed in View → Edges as a checkbox that keeps edges Lombardi
  while you drag nodes (`lombardiEdges(live=true)`).
- In the node menu, "Select its neighbors" and "Neighbors within" became one
  *Select neighbors ▸* (within 1, 2 or 3 steps).

## What there is now

The menu bar has 7 menus, 356 commands and 30 submenus. Three menus hold most of them:

| Menu    | Commands | Submenus | Notes |
|---------|---------:|---------:|-------|
| File    | 87 | 6 | Generate alone has 31 items; Export data has 18 with no grouping |
| Edit    | 28 | 2 | half of it is about groups, not editing |
| View    | 38 | 5 | mixes display settings, panels, edge geometry and console commands |
| Best    | 6  | 0 | each item duplicates a topic in another menu |
| Layout  | 86 | 7 | Adjust has 19 items |
| Analyze | 98 | 9 | Communities has 22 items in 4 sections |
| Help    | 13 | 1 | |

There are 21 checkable items. No item is ever disabled: commands that need a selection fail
when clicked, with a message in the status line.

Right-click menus:

- **Node or edge** (one menu for both, `openMenu` in `main.ts`): a header, 10 color swatches,
  then a flat list of up to 17 commands. The same menu opens from legend rows, console
  output, data-table rows and chart marks.
- **Shape** (a hull or `encircle`): 4 commands and 1–2 rows of chips.
- **Drawing or note**: 1–2 commands and 1–2 rows of chips.
- **Empty canvas**: nothing.

## What's wrong

1. **Too long to scan.** About 30 items is the most a menu or submenu should hold before
   people stop reading and start searching. File › Generate has 31, Analyze › Communities
   has 22, Layout › Adjust 19, File › Export data 18, Layout › Force-directed 16. Analyze has
   98 commands in all.

2. **Items in the wrong menu.**
   - Edit holds grouping and display: Communities as groups/matrices/pies, Draw groups as,
     Links between groups, Expand all groups. None of these edits anything.
   - View › Edges holds bundling and routing, which compute new edge geometry. Users look
     for those near layouts.
   - View holds console commands (Find in console output, Clear console output).
   - Settings and Extensions are in Edit, but Connect AI assistant is in File.

3. **"Best" cuts across the other menus.** Each Best item duplicates a topic that already
   has a home:

   | Best item | Already in |
   |---|---|
   | Best › Layout | Layout |
   | Best › Communities | Analyze › Communities |
   | Best › Backbone | Layout › Backbone and Analyze › Pathfinder backbone |
   | Best › Link predictor | Analyze › Predicted links |
   | Best › Random-graph model | File › Generate |
   | Best › Attack | Analyze › Robustness |

   A user looking for communities finds two places and can't tell which to use.

4. **Duplicates and near-duplicates.** The inventory found 31; the ones that confuse most:
   - **Pies:** three items in two menus, each a different thing (group pies, pies of a field,
     pies of the neighbors' values).
   - **Matrices:** three items in two menus.
   - **"Report":** two different commands share the name.
   - **History:** three items in three menus (the History panel, history(), Save commands as
     script).
   - **Overlaps:** three "Remove overlaps" variants that differ only in a parenthesis.
   - **Label overlaps:** two commands in different menus.

5. **Algorithm names instead of tasks.**
   - Some names say which library is used rather than what the user gets: Spring (JUNG) next
     to Spring, Kamada–Kawai (JUNG), Tree (ELK), Force (Graphviz fdp).
   - Centrality mixes "Size by …" and "Color by …" for no visible reason.

6. **Selection-dependent commands don't show it.**
   - Tree, radial and path items need a selection, as do Collapse selection, New graph from
     selection, Show only the selection and others.
   - They look the same as every other item and fail after the click.

7. **The node/edge menu is flat and mixed.**
   - Its 17 commands come in no fixed order: selecting, looks, structure, visibility,
     navigation and code.
   - "Size 5 / 10 / 20 …" opens a prompt; "Style: circle" and "Style: square" are the only
     two of 30-odd shapes offered.
   - Edges get almost nothing of their own: no line style, arrowhead, reverse direction or
     make (un)directed, and no straighten or curve.
   - A selection of nodes and edges acts on the nodes only.
   - Commands that use a node (layouts around it, paths, neighbors) are only in the menu bar,
     where they need a selection first.

8. **No empty-canvas menu.** Right-clicking the background does nothing, though it is the
   natural place for Fit, Paste, Add node here, Add a note and Select all.

## Proposed menu bar

The top-level names stay (apps refer to them, for example `keep=["Help"]`), and one menu is
added: **Groups**. Best is folded into the menus whose topic it covers: each topic's
submenu starts with "Choose the best …", one line above the methods it chooses among.

**File**
- New blank graph · Open… ⌘O · Paste a table… · Files…
- Samples ▸ (as now)
- Generate ▸
  - Random ▸ (Erdős–Rényi, n nodes and m edges, directed, regular, two-mode, given
    degrees, expected degrees, geometric)
  - Small world and growth ▸ (Watts–Strogatz, Kleinberg, Barabási–Albert, aging,
    Holme–Kim, Eppstein–Wang, Price, copying, forest fire, growing, geographic)
  - Communities and structure ▸ (block model, LFR, hierarchical, Kronecker, R-MAT, MAG,
    niche)
  - Regular shapes ▸ (ring, grid, complete tree, random tree, random planar)
  - Fit a model to this graph… (was Best › Random-graph model)
- Open from the web ▸ (as now)
- Save session ⌘S · Save commands as script
- Share ▸ (Copy share link, Copy viewer link)
- Export ▸
  - Image ▸ (PNG, SVG, PDF, JPEG) · Figure…
  - Data for other programs ▸ (Gephi GEXF, GraphML, Cytoscape .cyjs, Cytoscape .xgmml,
    Pajek .net, Pajek bundle, UCINET DL, NetDraw VNA, Tulip, GML, Graphviz DOT, Mermaid)
  - Tables ▸ (CSV, Excel)
  - Web and maps ▸ (Interactive web page, sigma.js JSON, KML, Shapefiles, RDF)
  - Notebook and report ▸ (Jupyter notebook, HTML report)
- Print… ⌘P

**Edit**
- Undo ⌘Z · Redo ⇧⌘Z · History…
- Select ▸ (All nodes, Invert, Clear Esc, Similar to the selection…)
- Delete selected ⌫ · New graph from the selection
- Show only the selection · Show all · Show hidden shapes
- Settings… ⌘, · Extensions ▸ (Manage…, Install…) · Connect AI assistant

**View**
- Fit graph · Overview map · Panels ▸ (as now)
- Labels ▸ (outlines, hide overlapping, hover fields…, place to avoid overlaps)
- Edges ▸ (Curved; Direction ▸ as three radio items: tapered, dark to light, arrowheads)
- Nodes as pies of their neighbors' values… · Plain nodes
- Semantic zoom ▸ (as now)
- Bring changed elements to the front · Pause display · Hover lines
- (Find in and Clear console output move to the console's own ⋯ menu; their shortcuts stay)

**Groups** (new; from Edit and View)
- Collapse the selection · Show the selection as a matrix · Encircle the selection
- Communities as ▸ (groups, matrices, pies of a field…)
- Draw groups as ▸ (radio: plain nodes, pies of a field…, thumbnails, hulls)
- Links between groups ▸ (radio: default, every link, merged, bundled, one per pair)
- Expand all groups · Cluster viewer

**Layout**
- Choose the best layout… (was Best › Layout)
- Force-directed ▸ (the 14 as now; the JUNG versions move to a "Classic (JUNG)" section at
  the end, labelled by what they are for)
- Stress and distances ▸ · Layers and trees ▸ · Circles and rings ▸ · By a field ▸ · Large
  graphs ▸ (as now)
- Edges ▸ (from View: bundle (MINGLE), bundle (force-directed), round edges (Lombardi),
  route around nodes, route at right angles, straighten)
- Overlaps ▸ (Remove node overlaps, keeping the shape; Remove node overlaps; Remove node
  overlaps (FORBID, for crowded graphs); Remove label overlaps)
- Transform ▸ (rotate, mirror, spread out, draw together, shift…, move to the origin,
  random positions)
- Align and distribute ▸ (the 6 aligns and 2 distributes)
- Pull in small components · Run ForceAtlas2 continuously · Measure this layout

**Analyze**
- Graph statistics · Report on the graph · Graph tests
- Whole-graph measures ▸ (as now, plus "Choose the worst attack…", was Best › Attack)
- Centrality ▸ (every item named by the measure; one setting decides whether results
  are shown by size or color, so the list isn't split between "Size by" and "Color by")
- Communities ▸
  - Choose the best method… (was Best › Communities)
  - Find communities ▸ (Louvain, Leiden, Infomap, label propagation)
  - More methods ▸ (the 9 in the second section)
  - With a number or size ▸ (the 5 that ask a question)
  - Overlapping and roles ▸ (the 4 in the last section)
- Groups by a field ▸ · Structure ▸ (Backbone choice moves here: "Choose the best
  backbone…") · Paths and neighborhoods ▸ · Directed networks ▸
- Predicted links ▸ (Choose the best predictor…, Likely missing links, How good are the
  predictions?)
- Charts ▸

**Help**
- Take the tour · Help and examples F1 · Mouse and gestures · Commands run so far
- Documentation ▸ (Manual, Cookbooks, Network explainers, Networks, Crowds, and Markets
  explainers)
- Example apps ▸ · GitHub · About GUESS

**Across the menu bar**

- **Disabled, not hidden.** Commands that need a selection, or a second selected node, show
  as disabled with the reason in a tooltip ("Select a node first"), and say so in the
  command palette. A disabled item stays in place, so the menu doesn't change shape.
- **Radio items** wherever only one choice can be on (edge direction, draw groups as, links
  between groups).
- **Ellipses** only on items that ask something before running.
- **One name per command** across menus, the palette and the manual; the duplicate names
  (Report, Edit, History, Delete in different senses) get distinct labels.

## Proposed right-click menus

Every right-click menu follows one order, so each part of it is always in the same place:

1. **Header**: what was clicked.
2. **Quick look**: the color swatches.
3. **Select**: commands that change the selection.
4. **Appearance**: how it looks.
5. **Structure**: groups, layouts around it, paths.
6. **Visibility**: hide or delete.
7. **Navigate**: center on it.
8. **More ▸**: the code-related commands, which most users don't need.

**One node**
- Swatches
- Select · Add to selection · Select its neighbors · Select similar…
- Label ▸ (show, hide, edit text…) · Size… · Shape ▸ (all node styles) · Duplicate
- Lay out around it ▸ (radial, focus rings, tree from here, bubble tree) · Shortest path to… ·
  Neighbors within ▸ (1 step, 2 steps)
- Hide · Delete
- Center on
- More ▸ (Save as stamp, Insert as code, Show the code that changed it, Assign to variable…)

**Several nodes** (or a selection of nodes and edges, acting on both)
- Swatches
- Select these · Add to selection · Select similar…
- Labels ▸ · Size… · Shape ▸
- Group ▸ (new cluster, encircle, collapse into a group, show as a matrix) · Align and
  distribute ▸ (the 8 commands themselves, not a dialog) · Lay out just these ▸ · New graph
  from these
- Hide · Delete
- Center on
- More ▸

**A group or collapsed node**
- Expand · Ungroup · Show as ▸ (plain node, pie of a field…, thumbnail, matrix)
- Then the node menu

**One edge**
- Swatches
- Select · Select its two nodes · Select parallel edges
- Width… · Line style ▸ (solid, dashed, dotted, taper, …) · Arrowhead ▸ (directed edges only) ·
  Curve ▸ (straight, arc left, arc right)
- Reverse direction · Make directed / undirected
- Hide · Delete
- Center on
- More ▸

**Empty canvas** (new)
- Fit graph · Add a node here · Add a note here · Paste
- Select all · Clear selection
- Layout ▸ (the 5 used most recently, then Choose the best layout…)
- Export view ▸ (PNG, SVG, PDF)

**Shape and drawing menus** keep their chips. They also get the same order: header,
swatches, appearance, then Hide and Delete.

**Python-added items** (`NodeEditorPopup` and friends) go in their own section above More ▸,
as now.

## What changing it costs

- **Tests:** 57 `menu(page, …)` calls in `web/e2e/` name a menu and item. They need updating
  wherever an item moves or is renamed; the command palette tests keep working, since the
  palette is built from the menus.
- **Manual:** about 64 menu paths (*Menu → Item*) in `docs/manual/MANUAL.md`, plus the
  cookbooks and explainers that name menus.
- **Apps** that use `ui.menubar(..., keep=[...])`: unaffected, since the top-level names stay;
  "Groups" is new, so an app that keeps only some menus won't see it unless it asks.

## Order of work

1. **No moves, only fixes** (about a day):
   - disable selection-dependent items;
   - radio items;
   - distinct names for the duplicate labels;
   - Shape ▸ and Size… in the node menu;
   - the empty-canvas menu.
2. **The right-click menus** (2–3 days): the order above, edge commands, More ▸, the
   group menu.
3. **Groups menu and folding Best in** (1–2 days, plus tests and manual).
4. **Regrouping Generate, Export, Communities, Adjust** (1–2 days, plus tests and manual).

Each step leaves the app consistent, so it can stop after any of them.

## Not checked

The inventory comes from the source, not from using the app. In particular, I didn't check
what right-clicking a collapsed group or a semantic-zoom group shows; the code suggests the
ordinary node menu.
