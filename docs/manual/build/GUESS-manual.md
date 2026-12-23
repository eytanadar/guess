---
title: "GUESS"
subtitle: "The Graph Exploration System — for the web"
author: "Eytan Adar"
date: "Manual version: December 2026"
lang: en
toc: true
toc-depth: 2
numbersections: false
---

# 1. GUESS features

GUESS is a tool for exploring graphs: social networks, citation networks,
communication logs, biological pathways, anything with nodes and edges. You
look at the graph, and you talk to it in a language built for the job. That
was the idea in 2006 and it hasn't changed. What has changed is everything
underneath: GUESS now runs in a web browser, there is nothing to install,
and the language is Python 3.

This tool is/includes:

- **Gython**, Python 3 extended with operators for selecting and changing
  nodes and edges. `(freq > 100).color = red` colors every edge whose `freq`
  field is over 100. `(dept == 'dept4') - (dept == 'dept9')` gives the edges
  between two departments. These are real Python expressions, so you can store
  them in variables, loop over them and write functions around them.
- **A zoomable view** of the graph. You can pan, zoom, hover for details, and
  select with clicks, boxes and lassos. Drags can mean something: after a
  circle layout, dragging a node reorders the ring.
- **A console made of cells.** Every command you run stays on the screen and
  can be edited, re-run, undone and redone. Output that mentions nodes or edges
  is linked back to the graph.
- **Fields and queries.** Nodes and edges carry properties (fields). You query
  them, map them to color, size, shape and labels, chart them, and run SQL
  over them.
- **Analysis**: centrality measures computed on demand, communities
  (Louvain, edge betweenness, bicomponents), shortest paths, filters, and
  random graph generators.
- **Layouts**: ForceAtlas2, GEM, Fruchterman–Reingold, Kamada–Kawai, MDS,
  Sugiyama (layered), radial, circle, tree, hive plots, scatter plots by field,
  and overlap removal.
- **States and animation.** Save the graph as a named state, change things,
  and *morph* smoothly between states. Ranges and a timeline let you look at
  graphs that change over time.
- **Many formats in and out**: GDF (the GUESS format), GEXF (Gephi), GraphML,
  GML, Graphviz DOT, Pajek, UCINET DL, CSV, URLs, SPARQL endpoints (e.g.
  Wikidata), NDEx and Neo4j. Out: GDF, GEXF, GraphML, GML, CSV, PNG, JPG, GIF, SVG, PDF, PostScript/EPS,
  WebM movies, notebooks and HTML reports.
- **Interface building.** Panels, buttons, sliders and timers are a few lines
  of Gython. Package a graph and its interface as an *app*: a link that opens
  straight into your interactive figure.
- **Help everywhere**: a searchable command and example index, signature
  hints as you type, a guide to every mouse gesture, and error messages that
  point at the line and suggest the name you probably meant.

This tool isn't:

- A replacement for Gephi, Cytoscape, UCINET, Pajek or networkx. GUESS is for
  *exploring*: looking, asking, changing, and looking again. It does a fair
  amount of analysis, and when you need more it's still Python.
- A tool for enormous graphs. A hundred thousand nodes are fine (see
  section 12.3 for keeping them fast). Millions are not what it's built for.

\newpage

# 2. Getting started

## 2.1 Opening GUESS

GUESS is a web page. Open its address in a current browser (Chrome, Edge,
Firefox or Safari) and wait a few seconds. The first visit downloads the
Python runtime, which takes a little while. After that it's cached, and
GUESS also works offline. When it's ready, the sample graph appears and the
console says `loaded 402 nodes, 725 edges`.

Nothing you load leaves your computer. Files you open are read by the page
itself, and your work is autosaved in the browser. If you close the tab and
come back, the graph, the history and the display are where you left them.
Python variables you defined are not kept, but the commands that made them
are in the history. *Start fresh*, at the end of *Edit → Settings*, forgets all of it (the saved
session, the history, your settings) and starts again with the sample graph.
To start with the sample graph once without forgetting anything, add `?new` to the
address; add `?blank` as well (`?new&blank`) to start with an empty graph. A file dropped on the page while GUESS is still starting opens once it is
ready, after the saved session has been restored.

The data files used by the GUESS cookbooks are there too: open them by name,
e.g. `makeFromGDF("karate.gdf")`. Each is downloaded the first time it's used.

*File → Files…* holds documents for the session: upload a text, a table or
an image without opening it as a graph, then read it by name
(`makeFromSentences("upload/notes.txt")`, `open("upload/notes.txt").read()`).
The dialog lists what you've uploaded or written and removes files. Drop
several files on the dialog to upload them all at once. In the browser,
every file you upload, drop on the page or open with *File → Open…* goes
in `upload/` and is kept in the browser, so a later visit can read it again
(`makeFromPajek("upload/foo.net")`) until you remove it here or *Start
fresh*. Files your code writes stay in the tab's memory only. The desktop
app reads files from your disk, so it keeps uploads by their name alone
and only until you close it.

If you want to run your own copy, on a laptop with no network or on your
group's web server, see [Deploying GUESS](#deploying-guess).

## 2.2 The window

![The GUESS window. The graph is on the left and the console on the right. The menus and tools are along the top.](img/interface.png)

The window has three parts:

- **The graph** (left). This is where you look, hover, click and drag.
- **The console** (right). Commands go in the working cell at the bottom. Each
  command you run becomes a numbered cell above it, followed by its output.
  You can drag the divider between the graph and the console. On a narrow
  screen the console moves below the graph.
- **The menu bar** (top): *File*, *Edit*, *View*, *Groups*, *Layout*,
  *Analyze* and *Help*. Items named "Choose the best …" are a quick start:
  each compares several layouts, clusterings, backbones, link predictors,
  models or attacks on your graph and keeps the best (*Layout → Choose the
  best layout…*, *Analyze → Communities → Choose the best method…* and so
  on). Items that need a selection are greyed until there is one; their
  tooltip says what to select. Longer menus group their items in submenus (▸): hover over one, or
  use the arrow keys. Some items, such as *File → Open from the web →
  Wikipedia links…*, put a command in the code cell for you to edit and run.
  Then come the toolbar icons (below), a *Search* box, *Stop*, and a
  status line.

![The menus collect the commands you'd otherwise type. Every menu item runs a command, and the command shows up in the console, so you can learn the language by using the menus.](img/menus.png){width=70%}

![The toolbar, from the left: Select, Lens, Fisheye, Neighborhood; Path, Heat; Undo, Redo; Edit; Center; Search; Stop.](img/toolbar.png){width=100%}

The icons pick what a click on the graph does. Hover over any of them for a
description and the command it runs.

| Icon | Name | What it does |
|--------------|------------|------------------------------------------------|
| pointer on a dot | **Select** | Click a node to highlight it; Shift-drag a box or Alt-drag a lasso to select (`sel`). The default. |
| dot with lines | **Lens** | Lists the labels under the pointer, for crowded graphs (L toggles it). |
| dotted circle | **Fisheye** | Spreads out the nodes near the pointer and squeezes the rest, with any tool; display only. |
| hub with spokes | **Neighborhood** | Point at a node to fade everything more than *k* hops away; + and − change *k*. |
| path through dots | **Path** | Click two nodes to color a shortest path between them. |
| scattered dots | **Heat** | Click a node to color every node by its distance from it. |
| arrows | **Undo**, **Redo** | Undo or redo the last command (Cmd/Ctrl+Z, Shift+Cmd/Ctrl+Z). |
| pencil | **Edit** | Edit mode: the bar of drawing tools (section 13.7). |
| corners | **Center** | Fit the whole graph in the view (`center()`). |
| magnifier | **Search** | Commands, examples, nodes and values (Cmd/Ctrl+K). |
| square | **Stop** | Interrupt a running command (Esc). |

Most menu items simply run a Gython command and show it in the console. This
is deliberate. If you lay out the graph from the *Layout* menu, the console
shows `forceAtlas2Layout()`, and the next time you can type it, change its
options, or put it in a script.

## 2.3 Finding help

There are several ways in:

- **Help → Take the tour**, or `demo()` in the console, is a guided tour for
  newcomers. In 17 steps it goes from selecting nodes, through coloring,
  charts, centrality, communities and paths, to a what-if analysis, an Altair
  chart, a contagion model and a small app. Each step explains one idea and
  shows its code. *Run it* runs the code as a normal console cell (*Edit
  first* lets you change it), and a note then says what to look for;
  *Show me* points at it. Some steps end with a small task of your own,
  ticked off when you've done it (*Show answer* puts one in the console).
  Each step starts from the same graph: people you removed come back and
  colors, sizes and labels reset (positions stay), so you can jump to any
  step from the progress bar. ← and → move between steps. The tour uses the
  sample organization; if you have a graph of your own, it opens the sample
  in a new graph tab and leaves yours alone. `demo()` picks up where you
  left off, `demo(1)` starts again, `demo(9)` starts at step 9, and
  `demo("advanced")` at the advanced steps.
- **The code box's hint** suggests `demo()` on your first visit. After that
  it shows, in turn, short commands that work on the graph you have open,
  using its own fields and names: `club >> color` on the karate club,
  `plotHistogram(freq)` on the sample graph.
- **Help → Help and examples** (or **F1**) opens a panel with two tabs. *Commands &
  examples* is a searchable list of every command and a set of worked
  examples; click an example to put it in the console. *Mouse & gestures*
  explains, with pictures, everything the mouse does.
- **Search** (or **Cmd/Ctrl+K**) is a command palette. Type a few letters to
  find commands, examples, menu actions, nodes and fields.

  ![The command palette (Cmd/Ctrl+K), searching for "lay".](img/palette.png){width=85%}

- `help(colorize)` in the console shows a command's documentation in the help panel
  (`help(colorize, console=true)` also prints it in the console).
- `showSource(betweenness)` opens the Python code behind a command or a computed
  field in a window, highlighted, with its file and line, a note when igraph or networkx
  does the work, and a **Copy** button for starting your own version
  (`show=false` prints it in the console instead). In the help browser, a command's
  **Show source** button does the same.
  `help()` alone opens the help panel.
- Hovering over a command name in the console shows its documentation. Typing
  `colorize(` shows its signature, and **Tab** completes names. A word of three
  or more letters also finds names it appears in, after the ones that start
  with it: `layout` then Tab lists every layout (`frLayout`, `gemLayout`,
  …), `clusters` every clustering, `export` every export. Inside a call
  it also offers the command's options (`colorize(dept, pa` → `palette=`) and,
  where there is a fixed list, their values: after `palette=` the color
  scales, after `multiEdges("` the styles.
- When something goes wrong, the error names the line and, for misspelled
  names, the name you probably meant. Click *details* for the full Python
  traceback.
- **Help → Documentation → Manual** opens this manual in a new tab, as a web page, PDF, EPUB
  or Word file. **Help → Documentation → Cookbooks** has runnable recipes by field, and
  **Help → Documentation → Networks explainers** small interactive programs for each section
  of Mark Newman's textbook *Networks*, and **Help → Networks, Crowds, and
  Markets explainers** more for the topics of David Easley and Jon
  Kleinberg's textbook. **Help → GitHub** opens the project's
  page, with the source code and issue tracker.
- **Help → About GUESS** shows the version, the author (Eytan Adar) and what
  GUESS is built on. The version is 2 followed by the date the page was
  built, e.g. `2.20261117`. *Copy version* puts it on the clipboard, for a
  bug report.

![The help panel, searching for "color". Commands come first, then examples.](img/help.png){width=85%}

## 2.4 Asking an AI for code

GUESS can ask a language model to write Gython for you. Type what you want
in the code box, in plain words or as half-written code, and press
**Option+Enter** (Alt+Enter on Windows and Linux) instead of Shift+Enter:

    make the five busiest people bigger and show their names

The model's code replaces your request in the code box. Nothing runs until
you press Shift+Enter, and **Cmd/Ctrl+Z** brings your request back.
**Esc** cancels a request that is still waiting. Cells that run a
suggestion unchanged are marked *AI*.

Choose the model in **Edit → Settings… → Assistant → Language model** (Cmd/Ctrl+,; section 12.5). It can be Claude
(Anthropic), OpenAI, any other server that speaks the OpenAI chat
protocol, or a model on your own computer through Ollama or LM Studio.
*List* asks the provider for its models, and *Test* sends a tiny request.
The same can be done in code:

```text
setApiKey("…", provider="anthropic")   # the key stays in this page
useModel("ollama", "llama3.2")          # a local model, no key needed
settings()                              # opens the dialog
```

A key is kept only in the page; *remember the key in this browser* keeps
it for next time. The key in a `setApiKey` call is blanked out wherever the
code is shown or saved. When GUESS runs from its development server, keys
in a `.env` file (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`) are used without
setting one, and never reach the page.

Each request sends the model GUESS's Gython rules, an index of every command,
a description of the graph you have open (its fields with sample values,
its size, your variables, your last few cells and the last error), and the
full help of the commands that best match your request. Before showing the
answer, GUESS checks that it compiles and uses only names that exist. If
not, it asks the model once to fix it, and says if a problem remains.
Models on your own computer get a shorter command index, because they
usually have less room for context.

\newpage

# 3. Tutorial

Let's start with a simple example. The sample graph that GUESS opens with
(`sample.gdf`) has about 400 nodes and 700 edges. It represents a corporate
communication network. Each node is an employee with a department (the
`dept` field). Each edge is communication between two employees, and its
`freq` field is the number of messages. If you've replaced the sample with
something else, *File → Sample graphs → GUESS sample* brings it back. The
same submenu opens other classics (Les Misérables, the karate club, the
Florentine families…), and *More…* lists every example graph that comes
with GUESS.

First, some basics. Try moving around in this space:

- Drag the background to pan (or scroll with two fingers on a trackpad).
  Turn the wheel or pinch to zoom. Double-click the background to fit the
  whole graph.
- Hover over a node or edge to see its fields. Hovering an edge also rings its
  two endpoints, so you can see where it goes.
- Click a node to select it and focus on it and its neighbors. Click again,
  or press Esc, to clear the focus. Double-click a node to zoom to it.
- Drag a node to move it.

Now click in the working cell at the bottom of the console. You're talking to
a Python 3 interpreter. Type `2+2` and press **Shift+Enter** (or
Cmd/Ctrl+Enter). It answers 4. Plain **Enter** adds a new line, so longer
code is easy to write:

```python
def fact(a):
    if a == 1:
        return 1
    else:
        return a * fact(a - 1)

fact(5)
```

Press Shift+Enter and you get 120. A longer script can be split with
`# %%` lines (the marker VS Code and Jupyter use): Shift+Enter then runs each
part as its own cell, in order. If one fails, the run stops there, and that
part and the ones after it come back to the working cell to fix and run again.

Through the console you can also control
what you see. Type `center` and press Shift+Enter: the display zooms to fit
all the nodes. Commands that take no arguments don't need the parentheses.

Nodes can be selected by name or by a query on their properties. For example,
try `(v5, v6).color = red`. Nodes 5 and 6 turn red. Every node is a variable
named after it, and assigning to a field of a group of nodes assigns it to
each one. Nodes in the sample have a department, so

```python
(dept == 'dept5').color = black
```

makes everyone in department 5 black. `dept == 'dept5'` is a query: it
returns the set of nodes whose `dept` is `dept5`. Try typing just
`dept == 'dept5'`. The console lists the nodes. Hover over one in the output
and it lights up in the graph; click it and the view zooms to it.

Edges are accessed in a slightly different way. Edges are named by their
end points. `(v67 - v76).color = red` changes the edge between person 67 and
76 to red. You can also find edges by query. Edges here have a `freq` field,
so if we wanted to hide edges where the communication frequency was under 100
we would type:

```python
(freq < 100).visible = false
```

The `-` operator means an edge in either direction. If the graph had directed
edges (this one doesn't) you could also write `v67 -> v76` and `v67 <- v76`.
`v67 <-> v76` means an undirected edge, and `v67 ? v76` means any edge at all.

The last way to get at edges is through node sets. Let's say we only care
about the communication between departments 4 and 9.

1. Let's hide everything: `g.nodes.visible = false`.
2. Then show only the nodes in departments 4 or 9:
   `((dept == 'dept4') | (dept == 'dept9')).visible = true`.
3. Color the edges between the two departments:
   `((dept == 'dept4') - (dept == 'dept9')).color = red`. This finds all the
   nodes in department 4 and all the nodes in department 9, then all the
   edges between them (in this case only one).
4. Color the edges inside department 9 blue:
   `((dept == 'dept9') - (dept == 'dept9')).color = blue`.

Because the language is Python, we could have made this simpler with some
intermediate variables. The following gives the same result:

```python
g.nodes.visible = false
dept4 = (dept == 'dept4')
dept9 = (dept == 'dept9')
(dept4, dept9).visible = true
(dept4 - dept9).color = red
(dept9 - dept9).color = blue
center()
```

![Departments 4 and 9. The one edge between them is red, and the edges inside department 9 are blue.](img/tutorial-depts.png)

Made a mess? Press **Cmd/Ctrl+Z** (when the cursor isn't in the code cell),
choose *Edit → Undo*, or type `undo()`. Each command is one step, and
undone cells are struck through in the console. Redo brings them back.

A cell that stops with an error is undone by itself: nothing it did before
the error is kept, not even its variables, the panels and charts it opened or the
click handlers it set. Its error stays above the code
cell until your next command, and its code goes back into the code cell
with the error's line marked, ready to fix and run again. A command you
stop yourself (the Stop button, or `setTimeLimit`) keeps what it did.

GUESS also has analysis commands that simplify common tasks. First, let's
put things back: `g.nodes.visible = true`, `g.edges.color = dandelion` and
`g.nodes.color = cornflowerblue` (the defaults). Now type `density()`. This
calculates the density of the graph, the share of all pairs of nodes that
are linked (0.0076).

Other commands do more interesting things. `dept >> color` gives each
department its own color, chosen to be as different from each other as
possible. `freq >> color(blue, red)` colors the edges along a range from
blue to red by their frequency.

Let's try something a little more interesting:

```python
dept >> color
deptg = groupBy(dept)
xy = Legend()
for d in deptg: xy.add(d[0], d[0].dept)
```

`groupBy(dept)` returns a set of sets, one for each department. `Legend()`
makes an empty legend. The last line goes through the departments and adds a
"prototype" node from each, the first one, to the legend, along with its
department's name. (The one-liner `legendFor(dept)` does the same thing.)

![dept >> color and a legend built by hand.](img/tutorial-legend.png)

This is standard Python, and any Python tutorial will help you with the
general language. The rest of this manual is about the parts that are
particular to GUESS.

\newpage

# 4. Getting your data in

There are three ways to get a graph into GUESS:

1. **Open a file.** Use *File → Open…*, or drag a file onto the window.
2. **Fetch it from the web.** Load a URL, query a SPARQL endpoint, or load an
   NDEx network or a Neo4j query.
3. **Build it in code.** Use `addNode`, `addEdge` and the random graph
   generators.

## 4.1 Opening files

*File → Open…* (or drag and drop) understands these formats. Some files
add to the graph instead of replacing it: a Pajek partition (`.clu`),
vector (`.vec`), permutation (`.per`) or cluster (`.cls`) runs
`readPartition`, `readVector`, `readPermutation` or `readCluster`, each of
which gives the nodes a field. GUESS also looks at what's in a file: one
number per line under a `*Vertices` header is one of these whatever its
extension. When a file could be read more than one way, GUESS asks which.
For example, a table whose first column names this graph's nodes could be
a new graph or sets for `readSets`. Likewise, a matrix over its nodes could
be a new graph or `readMatrix`, and a list of its node names a new graph or
`readNames`. A file without
node positions is laid out with `frLayout()` as it opens, when it has up to
1,000 nodes; a larger one is placed at random and pulled toward its
neighbors (`randomLayout(smooth=3)`, quick at any size, edges much shorter
than a plain scatter), with a *lay it out* link (`fcoseLayout()`) after the
"loaded" line. Random-graph generators that don't place their nodes
(`makeSimpleRandom`, `makeErdosRenyiRandom`, ...) get the same. The other
generators (`makeRMat`, `makeLFR`, `makePriceModel`, ...) run `frLayout()` up
to 3,000 nodes and `randomLayout(smooth=3)` above that, in scripts too. This happens
only for commands run in the console: scripts and explainers get the nodes
where the file or generator left them.

Compressed files open too: a `.gz`, `.bz2` or `.xz` file is unpacked and the
file inside opened as usual (`makeFromFile("net.graphml.gz")`). A `.zip`
holding one graph file opens it; one holding several asks which, and in the
console you name it: `makeFromFile("data.zip", "edges.csv")`. 7-Zip (`.7z`)
and Unix `.Z` files aren't read: unpack those first.

| extension | format | command |
|---|---|---|
| `.gdf` | GUESS data file (section 4.2) | `makeFromGDF("f.gdf")` |
| `.gexf` | Gephi | `makeFromGEXF("f.gexf")` |
| `.gephi` | Gephi project (the graph, its columns, colors, sizes, positions and time intervals; not the appearance or layout settings) | `makeFromGephi("f.gephi")` |
| `.graphml`, `.xml` | GraphML | `makeFromGraphML("f.graphml")` |
| `.gml` | GML (networkx, igraph, yEd, Cytoscape) | `makeFromGML("f.gml")` |
| `.dot`, `.gv` | Graphviz DOT | `makeFromDOT("f.dot")` |
| `.json` | graphology / sigma.js JSON (sigma.js 2+, and the older sigma JSON that Gephi exports), or Cytoscape.js JSON: GUESS tells them apart | `makeFromJSON("f.json")` |
| `.mmd`, `.mermaid` | Mermaid flowchart (laid out in layers in its own direction; subgraphs become a `cluster` field and labeled hulls) | `makeFromMermaid("f.mmd")` |
| `.net`, `.paj` | Pajek network or project (a project's partitions, vectors, permutations and clusters become fields) | `makeFromPajek("f.net")` |
| `.clu`, `.vec`, `.per`, `.cls` | Pajek partition, vector, permutation, cluster: fields for the current graph | `readPartition("f.clu")` |
| `.vna` | NetDraw (UCINET) | `makeFromVNA("f.vna")` |
| `.tlp` | Tulip | `makeFromTLP("f.tlp")` |
| `.dl` | UCINET DL | `makeFromDL("f.dl")` |
| `.csv`, `.tsv` | edge table, node table, adjacency matrix or list (as Gephi reads them) | `makeFromCSV("edges.csv", "nodes.csv")` |
| `.guess` | a saved GUESS session | `makeFromSession("s.guess")` |
| `.py` | a Gython script (it runs) | `execfile("s.py")` |
| `.png`, `.jpg`, … | an image, for a background or node images | `setBackgroundImage("map.png")` |

Opening a graph replaces the current one completely, its fields included,
so nothing of the old graph lingers (`undo()` brings it back; to keep both,
open the new one in another tab, section 10). Computed fields you were using,
such as `pagerank`, are computed again for the new graph.

An opened file is also copied into GUESS's own file space, so the command
form works on it afterward. If you dropped `office.gdf` on the window,
`makeFromGDF("office.gdf")` reloads it. *File → Paste a table…* takes a table
copied from a spreadsheet.

GML and DOT files bring their layout with them when they have one: GML
`graphics [ x y w h fill type ]` and Graphviz `pos`, `width`, `height`,
`color`/`fillcolor` and `shape` become positions, sizes, colors and shapes.
Every other attribute becomes a field. Nodes in a Graphviz `cluster_*`
subgraph get a `cluster` field, so `cluster >> color` shows the clusters.
`makeFromGML` still opens GraphML too, as it did in GUESS 2006.

Loading a graph replaces the current one. To keep several graphs at once,
see section 10.

## 4.2 The GUESS .gdf format

The GDF format is very simple. First we define the nodes and their
properties, then the edges and theirs. The node section starts with a line
like:

    nodedef> name

The `nodedef>` line tells GUESS what is on each of the following lines. In the
simplest case there is one column, the node's name. Names must be unique.
GUESS makes a variable for every node, so names that are valid Python names
(`v1`, `alice`, `gene_42`) are the most convenient. Other names still work,
but you then reach the node with `g.getNodeByName("name with spaces")` instead.

The edge section starts with:

    edgedef> node1,node2

and each line after it names the two endpoints. Here is a complete file:

    nodedef> name
    alice
    bob
    carol
    edgedef> node1,node2
    alice,bob
    bob,carol

Now let's add some properties. Each column after the first is a field: a
name, optionally followed by a type and a default value.

    nodedef> name,dept VARCHAR(32),salary INT default 0,manager BOOLEAN
    alice,sales,52000,true
    bob,sales,48000,false
    carol,engineering,,false
    edgedef> node1,node2,freq INT,directed BOOLEAN
    alice,bob,12,false
    bob,carol,3,true

The types are `VARCHAR` (text, the default if you don't say), `INT`/`INTEGER`
(also `TINYINT`, `SMALLINT`, `BIGINT`), `DOUBLE` (also `FLOAT`, `REAL`,
`DECIMAL`) and `BOOLEAN` (also `BIT`). An empty value takes the default.
Values containing commas go in single or double quotes.

Some field names are special. They control how nodes and edges look and
behave, and you can set them in the file:

| node field | meaning | default |
|---|---|---|
| `name` | the node's id (read-only once loaded; `v1` in code) | |
| `x`, `y` | position (if missing, GUESS lays out the graph) | |
| `color` | fill color (a name or `"r,g,b"` / `"r,g,b,a"`) | cornflowerblue |
| `strokecolor` | outline color | darker fill |
| `strokewidth` | outline width (0: the display's, 0.75) | 0 |
| `style` | shape, by name or number: `'rectangle'` 1, `'circle'` 2, `'rounded'` 3, 4–6 the same with the label inside, `'image'` 7, `'triangle'` 11, `'diamond'` 12, `'hexagon'` 13, `'octagon'` 14, `'polygon5'` … `'polygon64'` or `polygon(n)` (all pictured in §7.2) | 2 (`'circle'`) |
| `width`, `height` | size | 10 |
| `label`, `labelvisible`, `labelcolor` | the label text, whether it's shown, its color (inside a node: black or white for contrast, unless set) | name, false |
| `labelpos` | where the label goes: `right`, `left`, `above`, `below`, `inside`, or `outside` (GUESS picks a free side; pictured in §12.4) | right |
| `labelsize` | label size as a scale (1 = normal) | 1 |
| `labelrotation` | the label's angle in degrees, clockwise; a label on the right points out from the node at that angle and is flipped on the left half so it never reads upside down (§12.4) | 0 |
| `image` | a picture for the node (with style 7): a PNG, JPEG or SVG file, a web address, SVG markup (`'<svg …>…</svg>'`), or an emoji (`'🐱'`) | |
| `visible` | whether it's drawn | true |
| `fixed` | layouts don't move it | false |
| `indegree`, `outdegree`, `totaldegree` (`degree`) | the number of edges in, out and in total (read-only) | |

Setting `size` sets `width` and `height` together.

| edge field | meaning | default |
|---|---|---|
| `directed` | a directed edge (arrow) | false |
| `node1`, `node2` | its two ends (read-only) | |
| `source`, `destination` | for a directed edge, where it starts and ends (None when undirected; read-only) | |
| `color`, `width` | color and thickness | dandelion, 2 |
| `weight` | used by weighted layouts and paths | 1 |
| `linestyle` | how the line is drawn: `solid`, `dashed`, `dotted`, `taper`, `wave`, `double`, `fuzzy`, `gradient`, `flow`, `fade` (§12.3) | solid |
| `arrowhead` | the head of a directed edge: `triangle`, `swept`, `open`, `diamond`, `circle`, `tee`, `none` (§12.3) | triangle |
| `arc` | bends the edge into a circular arc leaving its ends at this angle in degrees (0: straight; Lombardi edges, §12.2) | 0 |
| `label`, `labelvisible`, `labelcolor`, `labelsize` | as for nodes; edge labels sit on a small background pill at the middle of the edge | |
| `visible` | whether it's drawn | true |

GDF files embedded in old GUESS applets end each line with `;` and are
sometimes written on one line. Both forms load.

## 4.3 Other formats

**Columns named like GUESS's own names.** A file's columns become fields,
but some names are already taken:

- Columns for the look and position (`x`, `y`, `color`, `label`, `size`,
  `visible`, edge `weight`, ...) set them, as in GDF.
- Columns named like a field GUESS computes or controls (`degree`,
  `indegree`, a `name` that isn't the id column, an edge's `source`) keep
  their values under a name with a trailing underscore: `degree_`,
  `name_`.
- Columns named like a computed measure (`betweenness`, `pagerank`, ...)
  keep the file's numbers, and GUESS computes them again once the graph
  changes. This is what happens when you export a graph with a measure and
  load it back. If the column holds something else, such as words, it is
  renamed (`pagerank_`) and the measure is free again.
- Columns named like a command (`table`, ...) keep their name; the bare
  name still means the command, so read them as `n.table` or `Node.table`.

A note after loading lists what was renamed, hidden or will be recomputed.

- **GEXF** (Gephi's format) keeps node attributes, edge attributes, colors,
  sizes and positions. `exportGEXF("g.gexf")` writes it back for Gephi.
- **GraphML** keeps typed attributes (`<key>`) with their defaults.
- **Pajek** `.net` reads vertices (with their coordinates, shapes and colors),
  arcs (directed) and edges (undirected), with weights. Relation numbers
  (`*Arcs :2 "boss"`) go into the edge field `relation`; a two-mode network
  (`*Vertices 30 10`) gets a node field `kind` (1 for the first 10, 2 for the
  rest), ready for `project(kind, 1)`; time intervals such as `[5-10,12-*]`
  become ranges, so `showTime(7)` works. A project (`.paj`) loads its first
  network (`network=2` or `network="name"` picks another), and each
  partition and vector becomes a node field. `readPartition("groups.clu")`
  and `readVector("size.vec")` add separate ones. `exportPajek("graph.net")`
  writes the network; `exportPajek("graph.paj", partitions=[dept],
  vectors=[pagerank])` a project with those fields; `exportPartition(dept)`
  and `exportVector(pagerank)` single `.clu` and `.vec` files.
- **UCINET DL** reads the edgelist and full-matrix forms, with labels.
- **GML** (networkx, igraph, yEd, Cytoscape) and **Graphviz DOT** keep their
  attributes and any layout they carry (section 4.1). `exportGML("g.gml")`
  and `exportDOT("g.dot")` write them. `exportDOT` groups nodes into Graphviz
  clusters by a field (`exportDOT("g.dot", clusters="louvain_class")`), and
  `layout=False` leaves positions out so Graphviz lays the graph out itself.
- **CSV** works as in Gephi. An edge table has `Source`, `Target`, and
  optionally `Type` (directed/undirected), `Weight` and `Label`; other columns
  become edge fields. A node table has `Id`, optionally `Label`, and other
  columns. GUESS also recognizes adjacency matrices and adjacency lists.
  Opening only a node table adds its columns to the current graph's nodes.
- **Excel** workbooks (`.xlsx`) open the same way: `makeFromExcel("data.xlsx")`
  reads an edge sheet (or a matrix or list), and a node sheet with `Id` when
  there is one; `sheet=` and `nodes=` choose the sheets. `makeFromCSV` hands
  `.xlsx` files to it.
- **Lists in a column.** `makeFromCooccurrence("papers.csv", "authors", ";")`
  links the values that share a cell (co-authors, co-occurring keywords):
  nodes get `count`, edges `weight`. It reads CSV, TSV and Excel.
- **RDF** (Turtle, N-Triples, RDF/XML): `makeFromRDF("data.ttl")`. Resources
  become nodes, labeled by `rdfs:label` or `foaf:name`, with the IRI in
  `uri`; links between resources become edges with the property in
  `predicate`; literal values become node fields. Classes are nodes too
  (`types=false` keeps them as a `type` field).

As in Cytoscape's table import, any columns can hold the edges:
`makeFromCSV("ppi.tsv", source="gene_a", target="gene_b",
interaction="type", weight="score")` (by header, or by number from 0;
`header=false` for a table without one). The interaction type goes in the
edge field `interaction`.

```{.python .norun}
makeFromExcel("network.xlsx", sheet="edges", nodes="people")
makeFromCooccurrence("papers.csv", "authors", ";")
makeFromRDF("foaf.ttl")
```

**Cytoscape's formats.** GUESS opens what Cytoscape opens:

| format | command |
|---|---|
| SIF (simple interaction file) | `makeFromSIF`: the type goes in `interaction` |
| Cytoscape.js JSON (`.cyjs`, Cytoscape's web export) | `makeFromCYJS`; `exportCYJS` writes one for Cytoscape |
| CX and CX2 (NDEx) | `makeFromCX` |
| XGMML (Cytoscape's XML) | `makeFromXGMML` |
| a session (`.cys`) | `makeFromCYS(file)` opens its first network and lists the rest; `makeFromCYS(file, "all")` opens each as its own graph |
| NNF (nested networks) | `makeFromNNF`: `network` says where each node and edge belongs, `nested` which network a node stands for |

Attributes become typed fields, and positions, colors, sizes and shapes
come along; Cytoscape's style mappings don't. A name two nodes share gets the
node's id added, and the original stays as the label.

**Biological formats.**

| format | command |
|---|---|
| PSI-MI TAB (MITAB 2.5–2.7: IntAct, BioGRID, IMEx) | `makeFromMITAB` |
| PSI-MI XML 2.5 and 3.0 | `makeFromPSIMI`: complexes are expanded around their bait (spoke), or to every pair |
| SBML (systems biology models) | `makeFromSBML`: species, and reactions as small gray nodes (`reactions="edges"` for edges instead) |
| BioPAX level 3 (Reactome, Pathway Commons) | `makeFromBioPAX`: a simple network of molecules, after Pathway Commons' rules (`mode="reactions"` keeps the reactions) |
| KEGG KGML, WikiPathways GPML | `makeFromKGML`, `makeFromGPML`: the map as drawn |
| Protein structures (PDB, mmCIF) | `makeFromPDB`: a residue contact network, from a file or a PDB id downloaded from RCSB |

Interaction files name proteins by gene name, with `ident`, `taxid` and
`species`; repeated evidence for a pair becomes one edge with an `evidence`
count, the methods and publications, and IntAct's `miscore`
(`merge=false` keeps every record).

A protein's folded chain is a network too. `makeFromPDB("1ubq.pdb")` (or
`makeFromPDB("1ubq")`, downloaded from RCSB) makes a node per amino acid
and joins residues next to each other along the chain (`kind` "chain")
and residues whose alpha carbons are closer than `cutoff` angstroms (8 by
default; `kind` "contact", with `distance`). Nodes carry `aa`, `seq`,
`chain` and `structure` (helix, strand or coil), and are placed by the
structure's two widest directions.

```python
makeFromPDB("1ubq.pdb")
structure >> color
(kind == "chain").width = 3
```

**Any file.** `makeFromFile(name)` picks the reader by extension, or by
content when the extension doesn't say (`.xml`, `.txt`, `.json`), which is
how *File → Open* and dropping a file work. `makeFromURL` does the same for
downloads.

```python
exportCYJS("sample.cyjs")
makeFromFile("sample.cyjs")
```

## 4.4 Data from the web

```{.python .norun}
makeFromURL("https://example.org/network.gexf")         # any supported format
makeFromSPARQL("""
  SELECT ?item ?itemLabel ?linked ?linkedLabel WHERE {
    ?item wdt:P31 wd:Q5; wdt:P737 ?linked .               # people and who influenced them
    SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
  } LIMIT 300""")
makeFromNDEx("<network uuid>")                          # a network from ndexbio.org
makeFromCypher("MATCH (a)-[r]->(b) RETURN a, r, b LIMIT 500",
               url="http://localhost:7474", user="neo4j", password="...")
makeFromGraphQL("{ ... }", "https://graphql.anilist.co")    # any GraphQL service
makeFromGraphQLSchema("https://graphql.anilist.co")         # what that service offers
```

Most of these are also on *File → Open from the web*: *Open a URL…* and
*Bluesky ego network…* ask for the address or handle, and the others (Wikipedia,
OpenAlex, STRING, PDB, GloBI, Neo4j, GraphQL, a live stream) put the command in the
code cell for you to edit and run.

`makeFromSPARQL` turns each result row into an edge from the first column to
the second (Wikidata is the default endpoint). Columns ending in `Label` name
the nodes, and the remaining columns become fields. `sparql(query)` returns
the rows without building a graph. A server must allow requests from web pages
(CORS) for the browser to reach it; Wikidata and NDEx do.

`makeFromGraphQL(query, endpoint)` turns a GraphQL answer into a graph:
every object with an `id` becomes a node, its plain values become fields,
and objects or lists inside it become edges, with the GraphQL field name in
the edge field `field`. Ask for `__typename` too, and it fills the node field
`kind`. `token=` sends a login token. `makeFromGraphQLSchema(endpoint)` maps
the service itself: its types as nodes, and fields leading from one type to
another as edges. The core cookbook's *Open data from a GraphQL service*
explains the rules, and the text, biology and software cookbooks use AniList,
Open Targets and GitHub. To build a query by pointing and clicking, use a
GraphQL explorer such as Altair GraphQL Client (web.altairgraphql.dev) or Apollo Sandbox,
then add `id` and `__typename` to the objects you want as nodes.

**Bluesky.** `makeFromBluesky("handle")` builds the follow network of an
account from Bluesky's public API: who it follows (`mode="followers"` or
`"both"` for the other directions), and with `depth=2` who they follow in
turn, up to `maxNodes` accounts. `depth=1.5` builds the *ego network*: the
account, its accounts and every follow among them, both ways, and no one
else. It takes about n²/60 requests for n accounts, so keep `limit`
modest; 50 accounts take a few seconds. Nodes are named after their handles
with dots and dashes as underscores, so `bsky.app` is the variable `bsky_app`
(`bsky_app.neighbors()`), and carry `handle` (the real one), `followers`,
`follows`, `posts` and `description`.

**Live streams.** `streamFrom(url)` follows a graph that changes as you watch,
in the format of Gephi's Graph Streaming plugin: one JSON event per line
(over HTTP) or per message (over a `ws://` WebSocket), adding, changing and
removing nodes and edges. Events are applied between commands, new nodes
appear next to a neighbor, and streamed changes are not undo steps.
`stopStream()` stops following.

```{.python .norun}
makeFromBluesky("bsky.app", limit=50)
makeFromBluesky("bsky.app", depth=1.5, limit=50, mode="both")   # the ego network
streamFrom("http://localhost:8080/workspace1?operation=getGraph")   # Gephi's streaming server
# each line: {"an": {"A": {"label": "Alice"}}}  {"ae": {"AB": {"source": "A", "target": "B"}}}
stopStream()
```

## 4.5 Building graphs in code

```python
newGraph("scratch")              # an empty graph in a new tab (section 10)
addNode("ann", color=red)
addNode("bo")
addEdge(ann, bo, weight=3)
addDirectedEdge(bo, ann)
Node.score = 0.0                 # a new node field (Edge.kind = "" for edges)
ann.score = 4.5
```

`addNode` makes a node and a variable with its name. `addEdge` (or
`addUndirectedEdge`) and `addDirectedEdge` connect two nodes. Keyword
arguments set fields. A new field must be made before you assign to it:
`Node.score = 0.0` makes a number field whose default is 0.0 (`0` an integer
field, `""` text, `false` true/false), as does `addNodeField("score",
DOUBLE, 0.0)`. GUESS won't make a new field from a typo: `ann.scroe = 1` is
an error that suggests `score`.

Classic networks from the literature load with `makeSample(name)`:
`karate` (Zachary's karate club, with each member's `club`), `lesmis` (Les
Misérables co-appearances), `florentine`, `davis` (Southern Women, two-mode),
`petersen`, `kite`, `tutte`, `dodecahedron` and `caveman`. `makeSample()`
lists them.

There are also random graph generators: `makeSimpleRandom(nodes, edges)`,
`makeErdosRenyiRandom(n, p)`, `makeBarabasiAlbertRandom(start, add, steps)`,
`makeKleinbergRandom(side, exponent)`, `makeLattice1DRandom(n, toroidal)`,
`makeLattice2DRandom(side, toroidal)`, `makeEppsteinRandom(n, e, r)`,
`makeSimpleDirectedRandom(n, e)`, `makeWattsStrogatz(n, k, p)` (small world),
`makeBarabasiAlbertAging(n, m, aging)` (preferential attachment that fades
with a node's age), `makeGeometricRandom(n, radius)` and
`makePowerlawCluster(n, m, p)`. Each one replaces the current graph.

\newpage

# 5. Manipulating and querying nodes and edges

## 5.1 Nodes, edges and fields

Every node is a variable named after it: `v1`, `alice`. The variable `g` is
the graph. `g.nodes` and `g.edges` are all the nodes and all the edges.
Edges are reached through their endpoints: `v1 - v2`, or `v1 -> v2` if
direction matters.

A **field** is a property that every node (or every edge) has. Fields are
named like variables. `dept` on its own is the department field, and `v1.dept`
is v1's department. Fields come from the file you loaded, from the built-in
set (section 4.2), from commands that add them (`louvainClusters()` adds
`louvain_class`), and from `addNodeField`/`addEdgeField`. The node and
edge fields are listed by `getNodeSchema()` and `getEdgeSchema()`. The
*View → Panels → Data table* shows them all.

Fields know a little about themselves:

```python
freq.min, freq.max, freq.avg, freq.sum, freq.median
max(freq)                      # a field is also its list of values
dept.distinct                  # every value, once each
dept.find('eng')               # the nodes whose dept is 'eng' (same as dept == 'eng')
highest(freq, 5)               # the five edges with the highest freq (lowest(...) too)
sortBy(freq, descending=true)  # every edge, highest freq first
groupBy(dept)                  # a set of sets, one per value
groupAndSortBy(dept)           # the same, ordered by value (dept0, dept1, ...)
```

Some node fields aren't stored but computed the first time you use them:
`indegree`, `outdegree` and `totaldegree`, and the network statistics in
section 7.3, such as `pagerank` and `betweenness`.

Names you've defined are yours, but GUESS protects its own names. You can't
overwrite `g`, `dept`, `colorize` or a node's name by accident. Assigning
to one gives an error that says so.

## 5.2 Queries and sets

A **query** compares a field with a value and returns the set of matching
nodes or edges:

```python
dept == 'dept3'                  # nodes
freq > 100                       # edges
totaldegree >= 10
name like 'v1%'                  # SQL-style pattern: % any text, _ one character
dept != 'dept3'
freq > freq.avg                  # compare with a statistic
```

Sets combine with `&` (intersection) and `|` (union), and with `.difference(...)`.
`and`, `or` and `not` do the same on sets, a chained comparison is the
intersection of its parts, and `in` asks for any of several values:

```python
(dept == 'dept1') & (totaldegree > 3)
(dept == 'dept1') and (totaldegree > 3)  # the same
(dept == 'dept1') | (dept == 'dept2')
dept in ('dept1', 'dept2')               # the same
3 < totaldegree <= 6                     # (totaldegree > 3) & (totaldegree <= 6)
not (dept == 'dept1')                    # every other node
g.nodes.difference(dept == 'dept1')      # the same
```

Put each comparison in parentheses when you use `&` or `|`:
`dept == 'dept1' & totaldegree > 3` means something else, and GUESS says so.
In the test of an `if` or `while`, `and`, `or` and `not` keep their usual
meaning (`if s and t:` asks whether both are non-empty).
`dept == 'dept1' or 'dept2'` is an error that suggests
`dept in ('dept1', 'dept2')`.

Two sets are equal when they hold the same members, in any order, and
`a + b` is their union, like `a | b`. A query's set is a snapshot: change
the data and run the query again to see the new members.

**List fields.** A field can hold a list of values per node or edge, such
as the fruit each person likes. Make one with `Node.fruit = []` (or
`addNodeField('fruit', LIST)`), then give nodes their lists:

```python
Node.fruit = []
v1.fruit = ['plum', 'apple']
v2.fruit = ['apple']
v3.fruit = 'plum, kiwi'                  # text is split at the commas

fruit == 'plum'                          # who has plums (and maybe more)
fruit != 'plum'                          # who doesn't
fruit == ['apple', 'plum']               # exactly these, in any order
fruit.hasAny('plum', 'apple')            # plums, apples or both
fruit in ('plum', 'apple')               # the same
fruit.hasAll('plum', 'apple')            # both
(fruit == 'plum') & (fruit == 'apple')   # the same
fruit like 'ki%'                         # any item matching the pattern
```

Printing a list value links it like any other value: in `print(v1.fruit)`,
pointing at `'plum'` highlights everyone with plums, and pointing at the
brackets highlights everyone with exactly that list. A list value can't be
changed in place (`v1.fruit.append('fig')` is an error, since it would
slip past undo); assign a new one instead: `v1.fruit = v1.fruit + ['fig']`.
Items are text, numbers or true/false. Lists are kept in saved sessions;
exports (GDF, GraphML, GEXF) and `sql()` write them as text, `plum,apple`.
`plotUpset(fruit)` (section 7.5) charts how many nodes have each combination.

Color fields compare colors, not spellings: `color == red`,
`color == 'red'` and `color == '#FF0000'` find the same nodes, and
`groupBy(color)` puts every spelling of a color in one group.

A tuple or list of nodes also works as a set: `(v1, v2, v3).color = green`.

For a test no comparison can express, `where` keeps the members for which
a function is true, and gives a set:

```python
g.edges.where(lambda e: e.node1.dept != e.node2.dept)   # also interEdges(dept)
```

A query that can't match because of its type, such as `dept == 3` when
`dept` holds text, prints a note saying so instead of quietly returning an
empty set.

**Broadcasting.** Setting a field on a set sets it on every member. Reading
a field from a set gives a list of values:

```python
(dept == 'dept3').color = orange
(dept == 'dept3').size = 20          # size sets width and height together
(dept == 'dept3').labelvisible = true
(dept == 'dept3').totaldegree        # a list, one value per node
(dept == 'dept3').totaldegree.avg    # ... with .avg, .sum, .min, .max, .median, .distinct
```

**Edges between sets.** The edge operators work between nodes and between sets
of nodes:

| expression | gives |
|---|---|
| `a -> b` | edges directed from a to b |
| `a <- b` | edges directed from b to a |
| `a <-> b`, `a - b` | edges between a and b (undirected, or either direction) |
| `a ? b` | any edges between a and b |

So `v1 ? g.nodes` is every edge touching v1, and
`(dept == 'dept1') - (dept == 'dept3')` is every edge between the two
departments.

**From edges to nodes and back.** `.nodes` on a set of edges gives their
endpoints. `.edges` on a set of nodes gives the edges touching them:

```python
(freq > 100).nodes.labelvisible = true     # label everyone in a busy conversation
(dept == 'dept3').edges.color = gray       # every edge touching department 3
v1.getNeighbors()                          # v1's neighbors
```

Each node and edge also has the 2006 methods for walking the graph:

| method | gives |
|---|---|
| `n.getNeighbors()` | the nodes it shares an edge with |
| `n.getIncidentEdges()` | every edge touching it |
| `n.getInEdges()`, `n.getOutEdges()` | the directed edges into it, and out of it |
| `n.getPredecessors()`, `n.getSuccessors()` | the nodes with an edge into it, and the nodes it points to |
| `e.getNode1()`, `e.getNode2()` | its two ends (as `e.node1`, `e.node2`) |
| `e.opposite(n)` | the end that isn't `n` |

(`findNodes(set)` and `findEdges(set)` pick out just the nodes, or just the
edges, from a mixed set.)

![(freq > 100).color = red; (freq > 100).width = 5; (freq > 100).nodes.labelvisible = true](img/queries.png){width=75%}

Sets are Python sequences. You can loop over them, take `len(...)`, index them
and slice them:

```python
for n in (dept == 'dept3'):
    n.label = n.name + " (" + n.dept + ")"
len(freq > 100)
```

**One value per element, without a loop.** Setting a field on a set gives
every member the same value. To give each its own, assign a function of the
member, a field, a field's `.map(...)`, or a list of values as long as the
set. Field values read from a set do arithmetic element by element:

```python
g.nodes.size = lambda n: 4 + n.degree               # a function of each node
g.nodes.size = 4 + 2 * g.nodes.degree               # values, element by element
g.nodes.label = dept                                # copy another field
g.nodes.color = dept.map({"dept1": red, "dept2": blue}, default=lightgray)
(dept == 'dept3').label = lambda n: f"{n.name} ({n.dept})"
```

A tuple stays one value (`g.nodes.color = (255, 0, 0)` is one color), and
a list is spread over the members only when it is exactly as long as the set.
`size` sets a node's width and height together.

**Finding things by name.** `g.nodes["New York"]` is the node with that
name (for names that aren't valid variable names). `edgeBetween("a", "b")`
is the set of edges joining two nodes (names or nodes; usually one edge), and
`pathEdges(path)` the edges along a list of nodes (following the path's
direction where edges are directed), so a path from elsewhere
(networkx, your own search) can be styled at once:
`pathEdges(["a", "b", "c"]).width = 4`. `shortestPath(a, b)` already gives
the path's nodes and edges together.

An edge unpacks into its two ends, and `in` asks whether a node is one of
them:

```python
for e in g.edges:
    a, b = e                     # e.node1, e.node2
    if v1 in e:
        e.color = red
```

**Neighbors, patterns and paths.** Queries and edge operators look one
step at a time. For longer reaches and for shapes, GUESS borrows from the
graph query languages Cypher and Gremlin:

```python
v1.neighbors(hops=3)                          # everyone within three steps of v1
(dept == 'dept4').neighbors(via=freq > 100)   # one step, over busy links only
m = match("(a)-[r]-(b)-(c)", a=dept == 'dept4', r=freq > 100, c=dept == 'dept9')
m.a.color = red                               # every node that played a
match("(a)-(b)-(c)-(a)")                      # triangles
match("(a)-(b)-(c)", without="(a)-(c)", limit=50)   # friends of friends who aren't friends
countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
dept9_ties >> color(white, red)
p = paths(v1, v40)                            # all shortest paths
p.color = red
paths(v1, dept == 'dept9', length=(2, 4), via=freq > 50, avoid=dept == 'dept1')
paths(v1, v40, k=3)                           # the three shortest
```

- `neighbors()` works on a node, an edge or a set. `hops=None` goes as far
  as the graph reaches. `via=` limits the steps to some edges, and
  `direction="out"` or `"in"` follows directed edges one way.
- `match(pattern, …)` takes a pattern drawn in ASCII, as in Cypher:
  - Nodes go in parentheses: `(a)`, or `()` for any node.
  - Edges join them: `-` for any direction, `->` or `<-` for directed
    ones. Name an edge in brackets to refer to it: `-[r]-`, `-[r]->`.
  - Commas join chains: `"(a)-(b), (a)-(c)"`. A name used twice is the
    same node, and different names are different nodes.
  - Each name can take a condition: a query, a node or set, or a function.
    `without=` is a pattern that must not also be there.

  The result holds one set per match. `m.a` is everything bound to `a`,
  and `m[0].a` is the first match's `a`. The same nodes and edges matched
  in a different order count once.
- `countPattern(pattern, …)` stores, for every node, how many matches it
  takes part in as the pattern's first named node (`at=` another), like
  Cypher's `COUNT { }`.
- `paths(source, target)` finds every shortest path between them; the two
  ends can be nodes or sets.
  - `length=3` or `length=(2, 4)` lists every simple path of that many
    edges instead, and `k=5` gives the five shortest.
  - `via=` and `avoid=` keep the paths to some edges and off some nodes,
    and `weight=` makes it the cheapest by an edge field.
  - Each path is a set of its nodes and edges in order, with `.length`
    and `.cost`. `p.shortest()` keeps the shortest ones, and
    `p.where(lambda q: …)` filters them.

## 5.3 Visibility

Hidden nodes and edges stay in the graph, so they still show up in queries.
Two rules keep the picture consistent. Hiding a node hides its edges, and
showing an edge shows its endpoints:

```python
(dept == 'dept3').visible = false      # their edges disappear too
(freq > 150).visible = true            # these edges and their endpoints reappear
```

`showOnly(set)` hides everything except the set, and `showAll()` shows
everything again. A set of nodes keeps the edges among them. A set that
includes edges keeps just those edges, so `showOnly(freq > 100)` shows only
the heavy ties and `showOnly(shortestPath(v1, v2))` only the path.
`showOnly(set, induced=true)` keeps every edge among the shown nodes. To take nodes out of the graph rather than
hide them, see section 8.

**Playing back a growing network.** To animate a network that grows, build the
final network first and lay it out once. Then reveal it step by step, so each
node appears where it will stay. Give each node the step at which it arrives
in a field such as `born`, and edges too if they arrive separately.
`revealUpTo(step)` shows the nodes with `born <= step` and the edges between
them, hides the rest, and returns what arrives at exactly that step, so you can
highlight it:

```python
makeSample("karate")
Node.born = 0
for n in g.nodes:
    n.born = int(n.name[1:]) if n.name[1:].isdigit() else 0
center(g.nodes)                    # frame the final picture
revealUpTo(5).color = orange       # the first steps; call it from a timer to animate
showAll()
makeFromGDF("sample.gdf")
```

## 5.4 The selection

What you select with the mouse (section 13) is the variable `sel` in the
console, and `select(...)` selects from code:

```python
select(dept == 'dept2')
sel.color = orange
center(sel)
select()                       # clear it
select(freq > 100, edges=True) # edges stay edges (in Edit mode they show as selected)
```

How the selection and the hover highlight look (outline colors, fading the
rest, your own highlight code) is up to you: see section 13.6.

## 5.5 The data table

*View → Panels → Data table* (or `table()`) opens a spreadsheet of the nodes or edges
below the graph. `table(dept == 'dept3')` shows just those, and
`table(dept == 'dept3', sort=degree)` sorts them (largest first; add
`descending=false`). You can sort by a
column, filter, and double-click a cell to edit it. An edit is an ordinary
command and can be undone. Selecting rows selects the nodes, and vice versa;
in the edge table, the edges between selected nodes are marked. Hovering a
node anywhere marks its row, and scrolls the table to it.

The filter box takes text or Gython. Text keeps the rows with a matching
cell. A query keeps the rows it gives, and the box turns blue to say it was
read as one:

```{.python .norun}
degree > 5
dept == 'dept1' and degree > 3
sel                     # the selection
hubs                    # any variable holding nodes or edges
```

Queries are re-read as you type and whenever the graph changes. Expressions
with calls, such as `highest(degree, 20)` or `(dept == 'dept1').neighbors`,
run when you press Enter. They run on a scratch copy, so even
`remove(...)` changes nothing. A query for edges typed in the node table
(say `weight > 2`) says how many edges it found, so you can switch tabs.

Right-click a row for the same menu as on the graph: color, labels, size,
hide, *Select*, *Add to selection (sel)*, *Assign to variable…* and the rest.
When the row is one of several selected rows, the menu acts on all of them.
*Actions ▾* opens the menu for the selected rows or, with none selected, for
every row shown, so a filter followed by *Actions* acts on what it found.

![table(dept == 'dept3'): the data table below the graph.](img/table.png)

## 5.6 SQL

If you'd rather ask in SQL, `sql(...)` puts the nodes and edges in two tables
and runs your query:

```python
sql("SELECT dept, count(*) FROM nodes GROUP BY dept ORDER BY 2 DESC")
sql("SELECT name FROM nodes WHERE totaldegree > 10")      # a set of nodes
sql("SELECT __edgeid FROM edges WHERE freq > 100")        # a set of edges
sql("UPDATE nodes SET color = 'red' WHERE dept = 'dept3'")
```

A query that returns only `name` (nodes) or `__edgeid` (edges) gives a set,
so it combines with the rest of Gython. Other queries give rows. `UPDATE`s
change the graph. Inserting and deleting rows isn't supported (use
`addNode` and `remove`).

\newpage

# 6. Laying out graphs

A layout command moves the nodes. Layouts animate while they run, and the
*Stop* button or **Esc** stops them where they are. They're all under the
*Layout* menu too, and every layout is one step for undo.

To stop without being there, set a time limit. `with timeLimit(10): forceAtlas2Layout()`
runs the layout for at most 10 seconds and carries on with the rest of the
script, keeping the positions it reached; it works the same for simulations and
ERGM fits, and in scripts. `setTimeLimit(30)` stops every console run that
takes longer than 30 seconds, as if you had pressed *Stop*, and
`setTimeLimit(0)` removes it. A single call into compiled code (igraph, numpy,
Graphviz) runs to its end before either notices.

The spring layouts (`forceAtlas2Layout`, `frLayout`, `springLayout`,
`weightedSpringLayout`, `physicsLayout`) can also keep running while you
work, as in Gephi: add `continuous=true`, or tick *Layout → Run ForceAtlas2
continuously*. The console stays free. A node you drag stays under the
pointer, held in place while the rest of the layout moves around it, until
you let go; change the graph and the layout carries on from there. `stopLayout()`, Esc (on the graph) or
starting another layout stops it. Continuous running isn't recorded for undo.

```python
forceAtlas2Layout(linLog=true, continuous=true)
stopLayout()
```

| command | what it does |
|---|---|
| `forceAtlas2Layout()` | Gephi's force-directed layout. Options: `linLog=true` (tighter clusters), `preventOverlap=true`, `gravity=`, `scaling=`, `dissuadeHubs=true`, `edgeWeightInfluence=`, `iterations=` |
| `gemLayout()` | GEM, a fast force-directed layout |
| `frLayout()` | Fruchterman–Reingold |
| `kkLayout()`, `weightedKKLayout()` | Kamada–Kawai (spring distances follow graph distance) |
| `sgdLayout()` | stress layout by stochastic gradient descent (Zheng, Pawar & Goodman, the s_gd2 method): fast and reliable, from a random start; `weight=` an edge field as edge lengths |
| `fcoseLayout()` | fCoSE (Balci & Dogrusoz), as in Cytoscape.js: a fast spectral draft, then the CoSE spring embedder; `quality="draft"` or `"proof"`, and `idealEdgeLength=`, `nodeRepulsion=`, `gravity=` |
| `elkLayout()` | the Eclipse Layout Kernel (ELK), loaded in the background like Graphviz: `"layered"` (the default; edges routed), `"mrtree"`, `"radial"`, `"stress"`, `"force"`, `"box"`, `"rectpacking"`, …; `direction=`, `spacing=`, and any ELK option through `options={...}` |
| `colaLayout()` | Cola (WebCola, Dwyer et al.): stress layout with constraints; no overlapping nodes, `flow="y"` for downward edges, `alignment=` and `gapInequalities=`; stops after 4 s by default (`maxSimulationTime=None` to run to convergence) |
| `ciseLayout(clusters)` | CiSE (Dogrusoz et al.): each cluster on its own circle, ordered to cut crossings, circles placed by a spring embedder; `clusters` is a field (`ciseLayout(louvain_class)`) or groups (`ciseLayout(groupBy(dept))`) |
| `springLayout()`, `weightedSpringLayout(min, max)`, `isomLayout()`, `physicsLayout()` | other force and self-organizing layouts |
| `mdsLayout()` | multidimensional scaling of the graph distances |
| `spectralLayout()` | eigenvectors of the normalized Laplacian (Pajek's EigenValues layout): no randomness; each component laid out on its own, then packed |
| `sugiyamaLayout()`, `dagLayout()` | layered drawing for hierarchies |
| `treeLayout(root)` | a tree (`horizontal=true` for left to right) |
| `radialLayout(v1)` | rings around a node by distance |
| `focusLayout(v1)` | rings around a node by distance, arranged by stress so every edge reads, not just a tree; `group=` keeps each group in its own sector (graphlayouts) |
| `centralityLayout(field)` | the higher a node's value (degree, pagerank, …), the nearer the center, angles arranged by stress; `group=` as above (graphlayouts) |
| `constrainedStressLayout(x=field)` | one axis fixed by a field, stress on the other (`y=` for upwards) (graphlayouts) |
| `backboneLayout(keep=0.2)` | lays out only the most embedded edges, so hidden groups in a hairball come apart; marks them in the edge field `backbone` (graphlayouts) |
| `ricciLayout(iterations=10)` | Ricci flow (Ni et al. 2019): bridges between groups stretch and edges inside them shrink, then stress lays out the lengths; the final lengths go in the edge field `ricciflow` (average 1). Up to a few thousand edges |
| `circleLayout()` | a circle; `circleLayout(dept)` makes one circle per group |
| `hiveLayout(axis, position)` | a hive plot (below) |
| `scatterLayout(x, y)` | a scatter plot of two fields |
| `randomLayout()`, `randomLayout(smooth=3)` | random positions; smooth= then pulls each node toward its neighbors a few times (quick, much shorter edges) |
| `drlLayout()`, `lglLayout()`, `umapLayout()` | for large graphs (igraph, section 7.9): DrL (tens of thousands of nodes, clusters well apart), LGL (grown from a root), UMAP (tight islands) |
| `dhLayout()` | Davidson–Harel: even spacing, few crossings; small graphs |
| `dotLayout(rankdir="TB", clusters=None)` | Graphviz dot: layers with few crossings, long edges routed around nodes; `clusters=dept` keeps groups together |
| `neatoLayout()` | Graphviz neato (stress majorization): distances on screen follow distances in the graph; the best quality up to a few thousand nodes |
| `sfdpLayout()`, `fdpLayout(clusters=)`, `circoLayout()`, `twopiLayout(root)`, `osageLayout(field)` | other Graphviz engines: multilevel force (large graphs), force with cluster boxes, circles, rings around a root, packed groups |
| `graphvizLayout(engine, **attrs)` | any Graphviz engine with any graph attributes, e.g. `graphvizLayout("neato", mode="sgd")` |
| `bipartiteLayout(field)` | a two-mode network in two rows |
| `multipartiteLayout(field)` | one column per value of a field, each ordered to reduce crossings (`vertical=true` for rows) |
| `concentricLayout(field)` | rings by a field's value, the highest in the center |
| `dualCircleLayout(count)` | the `count` busiest nodes on an inner circle, the rest outside, near the hubs they link to |
| `orderedLayout(field)` | one axis fixed by a field (a year, a step), ForceAtlas2 on the other |
| `circlePackLayout(field, …)` | nodes packed into nested, labeled circles by one or more fields |
| `isometricLayout(field)` | the current layout stacked into tilted layers by a field (the layer is stored in `zlayer`) |
| `hairballLayout()` | the Hairball Buster plot: nodes by degree rank, with a tick under each neighbor |
| `motifLayout()` | structure-aware: rings for cycles, stars for hubs with leaves, grids for nodes with the same neighbors (below) |
| `binPackLayout()` | packs the connected components side by side |
| `prismLayout()` | separate overlapping nodes while keeping the layout's shape (Graphviz PRISM); works after any layout |
| `noverlapLayout()`, `labelAdjustLayout()` | nudge nodes until they (or their labels) don't overlap |
| `rotateLayout(90)`, `mirrorLayout()`, `rescaleLayout(0.5)`, `translateLayout(dx, dy)`, `moveLayout(x, y)` | transform the current layout; `rescaleLayout(nodes, 1.5)` spreads out just those nodes |

The Graphviz, ELK and igraph layouts are loaded in the background a few
seconds after GUESS starts (about 3.5 MB together). If you run one sooner,
GUESS says so; run it again a moment later.

**Which layout?** For a first look, `forceAtlas2Layout()` or `fcoseLayout()`.
When distances on screen should match distances in the graph, `sgdLayout()`
(fast and dependable) or `neatoLayout()`. To keep nodes apart, or to make
edges flow one way, `colaLayout(flow="y")`. For hierarchies and flows,
`elkLayout()` or `dotLayout()`, which route edges around nodes. To show
communities, `ciseLayout(louvain_class)` puts each on its own circle.

![Nine layouts of the sample graph's largest component, colored by department.](img/layouts.png)

**Measuring and picking a layout.** `layoutStats()` measures the drawing on
screen. `bestLayout()` tries several layouts from the current positions,
measures each, keeps the best and prints a table of all of them. From the
menu, *Layout → Choose the best layout…* first asks which layouts to try: the
usual five are ticked, and a dozen more (BigAngle, spectral, fCoSE, Cola,
DrL and others) can be added. Every layout tried is kept: click its name in the table (or
type `morph("kkLayout()")`) to animate back to it, fitted to the view.

| measure | what it counts | better |
|---|---|---|
| `crossings` | pairs of edges that cross | lower |
| `crossingAngle` | the mean angle at which edges cross, in degrees (70–90 reads well) | higher |
| `overlaps` | pairs of nodes that overlap | lower |
| `nodeEdgeOverlaps` | edges passing through a node that isn't one of their ends | lower |
| `stress` | how far distances on screen are from the number of hops between nodes | lower |
| `neighborhoodPreservation` | how many of each node's neighbors are the nodes drawn nearest to it, 0–1 | higher |
| `nodeSpreadCV` | how unevenly the nodes are spread (the spread of each node's distance to its nearest neighbor) | lower |
| `edgeLength` | mean edge length, as a share of the drawing's diagonal | lower |
| `edgeLengthCV` | the spread of edge lengths (standard deviation / mean) | lower |
| `angularResolution` | how evenly each node's edges spread around it, 0–1 | higher |
| `aspectRatio` | the drawing's short side / long side, 0–1 | higher |
| `edgeOrthogonality` | how close edges are to horizontal or vertical, 0–1 | higher |
| `flow` | share of directed edges pointing the same way (down, up, left or right); only with directed edges | higher |
| `labelClutter` | visible node labels sitting on another node, an edge or another label; only when labels show (`outside` labels take their clearest side) | lower |

Each layout's `score` runs from 0 to 1: 1 means best of the layouts tried on
every measure. Every measure counts equally except `edgeOrthogonality`,
which is a matter of style and only counts when you weight it. The table
also shows each layout's `time` in seconds and its `displacement`: how far
it moved the nodes from where they started, after allowing for shifting,
scaling and turning. Neither is scored, but give `displacement` a weight to
prefer layouts that keep the shape of the drawing you have. Crossings
and overlaps count on a log scale, so one hopeless layout doesn't make the
rest look alike. By default `bestLayout` tries one quick layout from each
family: `forceAtlas2Layout(linLog=true)` (energy), `frLayout` (spring),
`kkLayout` (stress), `lglLayout` (multilevel) and `motifLayout` (structure
first). *Layout → Choose the best layout…* offers the rest, grouped by family,
and Analyze and File have the same kind of dialog for `bestClusters`, `bestBackbone`,
`bestModel`, `bestLinks` and `bestAttack`. Edges count as straight lines between node
centers. With labels showing, `bestLayout` measures `labelClutter` with every
layout scaled to the size of the drawing you started from, so a layout
doesn't win just by spreading the nodes far apart (which shrinks the labels
on screen).

Each layout it tries is kept as a saved state, named after the layout. In the
table it prints, hovering over a row previews that layout: the nodes move
there and the view follows, on the display only. Moving off the table goes
back to the current layout. Clicking a row loads it (`morph(...)`). Other
tables whose rows stand for saved states (`compareGraphs`, `statsOverTime`
over states, `trackCommunities`) preview the same way.

```python
layoutStats()                                       # this drawing
bestLayout()                                        # try the usual five, keep the best
bestLayout(["kkLayout()", "forceAtlas2Layout(linLog=true)", "circleLayout(dept)"])
bestLayout(weights={"crossings": 3, "overlaps": 0}) # crossings count three times; overlaps not at all
bestLayout(weights={"edgeOrthogonality": 1, "crossings": 1})   # straight-ish, uncrossed edges
bestLayout(weights="stress")                        # rank by one measure
bestLayout(apply=false)                             # compare only; the graph stays as it was
bestLayout(tries=3)                                 # each layout from 3 starting positions; keep its best run
morph("kkLayout()")                                 # look at another candidate
```

The search is one undo step, and the layouts don't animate while it runs.
Numbers alone can mislead, so look at the drawings too: each candidate is
kept as a state named after it, and `morph("kkLayout()")` or
`loadState("kkLayout()")` shows it. These restore the whole graph as it
was during the search, so do this before changing colors or other values.
Layouts with randomness can do better or worse from another start, and
`tries=` gives each several.

`bestLayout` remembers its runs. Running the same layout from the same
positions, on a graph whose nodes, edges and data haven't changed
(colors and line styles don't count) and whose edges are drawn the same
way, reuses the result instead of running the layout again. Curving
(`curvedEdges`), bundling or straightening the edges counts as a change,
because crossings are measured on the edges as drawn: along their curves
and bends. Running `bestLayout` again on the drawing the
last search left starts from where that search started. So changing
`weights=`, or adding a few layouts or grid values, takes a moment and runs
only what's new. `cache=false` runs everything again: use it for a layout
whose code asks for a different result each time (`seed=None`).

**Comparing settings (grid search).** The `best*` commands take any list
of calls, so they can also compare one method's settings. `paramGrid` writes
the list for you, with a call for every combination of values:

```python
paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3])   # nine calls, as code
bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3]), gallery=true)
```

The table gets a column for each setting that varies (`cosine`, `sine`),
so you can sort by it. `gallery=true` also opens a picture of every layout
tried, best first, drawn the way the display draws it: compare them by eye,
and click one to go back to it. A single value stays fixed
(`paramGrid(bigAngleLayout, sine=[0, 3], iterations=500)`), the command can
already have arguments (`paramGrid("forceAtlas2Layout(linLog=true)", scaling=[1, 2, 5])`),
and grids add up like lists. A plain list comprehension works the same way,
and positional arguments get their parameter's name: in a table of
`fluidClusters(3)`, `fluidClusters(4)`, ... the column is `count`.

```python
bestLayout(paramGrid(bigAngleLayout, sine=[0, 3]) + paramGrid(forceAtlas2Layout, scaling=[1, 5]) + ["kkLayout()"],
           weights={"crossings": 2}, tries=2)
bestClusters(paramGrid(leidenClusters, resolution=[0.5, 1, 2, 4]))
```

**Charting the results.** The table is the command's value, a list of
rows, so you can chart a score against a setting:

```python
res = bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 2, 3], sine=[0, 3]), apply=false)
plotLine({f"sine={s}": sorted((r["cosine"], r["crossings"]) for r in res.value if r["sine"] == s)
          for s in (0, 3)}, title="BigAngle settings", xlabel="cosine", ylabel="crossings", dots=true)
```

**Your own measure.** When the thing to compare isn't a layout, clustering,
link predictor, model or backbone, write the loop yourself. Run each
setting, measure what matters to you, and collect a row per setting:

```python
rows = []
for r in [0.5, 1, 2, 4]:
    leidenClusters(resolution=r)
    rows.append({"resolution": r, "groups": len(leiden_class.distinct),
                 "modularity": round(modularity(leiden_class), 3),
                 "matches dept": round(compareClusters(leiden_class, dept), 3)})
rows >> table
```

To look at drawings from your own loop, save each as a state and open
them with `stateGallery`, captioned with whatever you measured. It shows
the states as a film strip under the graph: a small drawing of each, as
saved. Pointing at a node in one frame picks out the same node in every
frame (and in the graph), so you can follow it through a sequence, and
clicking a frame morphs to that state. `side="right"` puts the frames in a
grid down the right instead; `pictures=true` opens full-size pictures drawn
by the display itself, as `bestLayout(gallery=true)` does.

```python
caps = []
for s in [0, 1, 3]:
    bigAngleLayout(sine=s)
    saveState(f"sine {s}")
    caps.append(f"{layoutStats()['crossings']} crossings")
stateGallery([f"sine {s}" for s in [0, 1, 3]], captions=caps)
```

![stateGallery() after saving a growing network at six steps: the frames share one scale, so the network fills in from frame to frame. Pointing at a node in one frame rings it in every frame and in the graph.](img/filmstrip.png)

To compare two states on one screen, `sideBySide(state)` splits the display:
the live graph on the left, the saved state on the right, each drawn as it
was saved. Pointing at a node or edge on either side highlights the same one
on the other, and clicking one on the right selects it in the live graph.
Each side has a menu to switch it to another state (so two saved states can
be compared too); `sideBySide(false)`, or the close button at its top right, closes it. View → Panels →
*Side by side with a saved state* does the same with the latest state. The
right side marks what differs from the left: nodes only on the right have
a green border, and nodes only on the left are faint red ghosts where they
were.

```python
saveState("before")
louvainClusters()
louvain_class >> color
frLayout()
sideBySide("before")         # the drawing before, beside the one now
```

![sideBySide("before"): the live graph after louvainClusters, colorize and frLayout on the left, the saved state on the right. Pointing at v73 rings it on both sides.](img/sidebyside.png)

```python
makeSimpleDirectedRandom(30, 45)
remove(feedbackEdges())                   # make it acyclic (section 7.7)
dotLayout()                               # layers, arrows pointing down
generation >> color
neatoLayout()
prismLayout()
makeFromGDF("sample.gdf")                 # back to the sample graph
```

**BigAngle.** `bigAngleLayout()` (Huang, Eades, Hong and Lin, 2013) is a
spring layout with two more forces. One turns edges that cross toward a
right angle, since wide crossings are easier to read. The other spreads each
node's edges evenly around it. In the authors' study, people read its
drawings faster and more accurately than the plain spring layout's. It
suits small graphs (the paper drew 10 to 50 nodes). `cosine=` and `sine=`
set the strength of the two forces, and 0 turns one off. Compare the
results with `layoutStats()`: on random graphs of about 30 nodes, GUESS's
version widens the average crossing angle from about 68° to 70–73° and
spreads edges more evenly, but it can add a few crossings.

```python
makeSample("karate")
bigAngleLayout()
bigAngleLayout(cosine=2, sine=0)          # only open up the crossings
makeFromGDF("sample.gdf")
```

Nodes whose `fixed` field is true stay where they are. So you can pin a few
nodes and lay out the rest around them:

```python
v1.fixed = true
gemLayout()
```

Use `centerAfterLayout(false)` if you'd rather the view didn't re-center
after every layout.

Force-directed layouts (frLayout, forceAtlas2Layout, springLayout, kkLayout,
drlLayout and the like) push small components away from the rest, often
leaving a wide empty margin. When they finish, each smaller component slides
straight back toward the center of the largest, nearest first, until it is
about to touch a node already there. Components with a fixed node stay put.
`pullComponents(false)` turns this off; `binPackLayout()` packs components
side by side instead.

**Laying out some nodes.** `layoutOnly(sel)` lays out just those nodes and
leaves every other node where it is. By default it runs ForceAtlas2 with the
rest pinned, so the nodes settle among their neighbors. Give it another
layout and the nodes are arranged by themselves, sized so their edges are as
long as the rest of the graph's (but no bigger than the area they took up),
and centered there; their links to the rest can then be long:

```python
layoutOnly(dept == 'dept1')                    # settle them among their neighbors
layoutOnly(dept == 'dept2', circleLayout)      # a circle where they were
layoutOnly(dept == 'dept3', "kkLayout", tidy=false)   # by name; without nudging them apart
```

Right-click a selection for *Lay out just these*, or use *Layout → Lay out
just the selection*.

![louvainClusters(); louvain_class >> color; pagerank >> size(6, 40); forceAtlas2Layout(linLog=true, preventOverlap=true)](img/fa2.png){width=80%}

**Hive plots.** A hive plot puts each group on its own axis and places nodes
along the axis by a value. Unlike force-directed layouts, the picture
depends only on the data and not on chance, so two networks can be compared
by their shapes.

```python
hiveLayout(dept, totaldegree)             # an axis per department, ordered by degree
hiveLayout(dept, pagerank, axes=5)        # the 4 largest groups, plus "other"
```

The axes, their labels and the position note are drawn with the graph. They
go away when you run another layout or load another graph.

![hiveLayout(dept, totaldegree)](img/hive.png){width=75%}

**Scatter plots.** `scatterLayout(betweenness, pagerank)` places nodes by two
fields, with axes. Dragging a node then edits those two fields (section 13).

**Groups, rings and layers.** These place nodes by a field, so the picture
says what the field means:

```python
multipartiteLayout(dept)               # a column per department
concentricLayout(degree)               # the best connected in the middle
circlePackLayout(dept)                 # departments as packed circles
gemLayout()
isometricLayout(dept)                  # the layout as stacked, tilted planes
orderedLayout(degree)                  # x from degree, y untangled by forces
forceAtlas2Layout(gravitySources=[v1, v73])   # two centers of gravity
```

**Structure-aware layout.** Protein interaction networks, and many others,
are full of hubs with dozens of partners that touch nothing else. A force
layout piles those partners into blobs. `motifLayout()` (a port of LUMINA,
the IntAct team's layout) finds four shapes and gives each its own tidy
arrangement: a node and its leaves become a *star* with the leaves in rings,
nodes linked to exactly the same others form a *parallel* grid between them,
*cycles* become circles and *chains* (paths ending in a leaf) small rings.
Each shape is treated as one big node while the whole is laid out by stress
majorization, then the components are turned to fit and packed. The field
`motif` says which shape each node is in, and `outline=true` draws an
ellipse or box around every shape.

```python
motifLayout()
motif >> color
motifLayout(outline=true, spacing=40)
removeConvexHulls()
```

**Around a node, by a value, along an axis.** Four layouts ported from the
graphlayouts R package (David Schoch) are built on stress majorization,
so linked nodes stay near each other while one thing is held fixed:

```python
focusLayout(v1)                        # rings by distance from v1
focusLayout(v1, group=dept)            # ... each department in its own sector
centralityLayout(pagerank)             # nearer the center, the higher the pagerank
constrainedStressLayout(x=degree)      # x from degree, y by stress
backboneLayout()                       # the groups hidden in a hairball
ricciLayout()                          # groups pulled apart along long bridges
(backbone == false).color = '200,200,200,60'
gemLayout()
```

`focusLayout` and `centralityLayout` (Brandes and Pich's radial layouts)
differ from `radialLayout` and `concentricLayout` in that every edge
counts, not just a spanning tree or a ring. `backboneLayout` (Nocaj,
Ortmann and Brandes) weights each edge by the quadrangles it is part of,
keeps the strongest share (`keep=`) plus the edges of every maximum
spanning tree, and lays out just those; the other edges are still drawn.

`orderedLayout` suits anything with an order, such as citations by year
or events by step, and works like Gephi's Ordered Layout and Event Graph
Layout. `isometricLayout` stands in for 3D views such as Gephi's Network
Splitter 3D: each value of the field gets its own plane. Running it again
with another field starts from the flat layout.

**Old names.** The 2006 names still work, apart from the few renamed in
Appendix C. `random()` is the random layout,
and `jfrLayout`, `jkkLayout` and `jSpringLayout` are the JUNG versions of
the force layouts. Every command is also a method of `g`,
so `g.gemLayout()` works.

\newpage

# 7. Analysis commands

## 7.1 Clustering and communities

Clustering commands return a set of sets (one per cluster) and, where it
makes sense, add a field so you can color by it:

```python
louvainClusters()                  # communities; adds the field louvain_class
louvain_class >> color
modularity(louvain_class)       # how good the partition is
edgeBetweennessClusters(5)         # Girvan-Newman: 5 communities, in edgebetweenness_class
weakComponentClusters()            # connected components, in weakcomponent_class
biComponentClusters()              # biconnected components, in bicomponent_class
groupsOfSize(dept, 40)             # groups with at least 40 members
```

Every command that splits the nodes into groups works the same way: it
stores each node's group in a field named `<method>_class` (0 is the
largest group), returns the groups, and takes `name=` to use another field.

Fitting a model instead of optimizing modularity: `sbmClusters(count)` finds
the `count` groups of a stochastic block model that make the edges most
probable.
It is degree-corrected by default; `degreeCorrected=false` gives the plain
model, which tends to put the hubs in a group of their own.
`sbmClusters(count=None)` chooses the number of groups as well, by minimum
description length (Peixoto 2013): the fit plus the cost of describing the
model, so each extra group must pay for itself. It tries 1 to √n groups (at
most 12) and prints each one's description length. Expect few groups in
small networks: on the karate club the degree-corrected model finds no
evidence for more than one.
`nonBacktrackingClusters()` is spectral clustering with the
non-backtracking matrix (Krzakala et al. 2013). Unlike the adjacency or
Laplacian spectra it keeps working in sparse networks, and the number of its
eigenvalues outside the bulk says how many groups there are (`nb_class`).
`blockModelClusters(count)` groups structurally equivalent nodes (the same
ties) into positions, in `blockmodel_class`. `corePeriphery()` splits a
network into a dense core and a periphery (field `core`), and `rankNodes()`
puts the nodes of a directed network on a ladder so that edges mostly point
down (SpringRank; field `rank`). Both return their field, with the extra
results as attributes (`.fit`, `.agreement`).
`makeLFR(n, mu=)` makes benchmark networks with planted communities (field
`community`) to test the methods on. Hierarchical methods draw their tree
with `showDendrogram()`; `cut=` colors that many groups and `field=`
stores them:

```python
sbmClusters(2).loglik                     # field sbm_class; the groups' log-likelihood
corePeriphery().fit
showDendrogram([(0, 1), (2, 3), (4, 5)], nodes=list(g.nodes)[:4] + [v1, v2], cut=2)
makeLFR(250, mu=0.2)
louvainClusters()
compareClusters(louvain_class, community) # 1: the planted groups found exactly
makeFromGDF("sample.gdf")
```

**Which method?** `bestClusters()` runs several methods (Louvain, Leiden,
Infomap, Walktrap, fast greedy, label propagation and leading eigenvector)
and ranks their partitions, as `bestLayout` ranks layouts. It scores
`modularity` (higher), `conductance` (the share of each cluster's edges that
leave it; lower), `singletons` (lower), `stability` (how alike runs with
other seeds are; higher) and `agreement` (how alike each method is to the
others; higher). `coverage` is reported, not scored. With
`truth=field` it ranks by agreement with groups you know (`truth`, NMI)
instead. Each method keeps its own field; clicking its name in the table
colors by it, and the winner is copied into `best_class`. `methods=`
takes your own list, `weights=` works as in `bestLayout`, and `each=`
stops a method after that many seconds. `consensus=true` adds a
`consensus` row: the methods' partitions combined as `consensusClusters`
does, scored on the same measures (and kept in `consensus_class`), so it
wins only when combining beats every single method.

```python
makeLFR(250, mu=0.3)
bestClusters(truth=community)             # which method recovers the planted groups?
bestClusters(truth=community, consensus=true)   # ... and does combining them do better?
bestClusters(["louvainClusters(resolution=2)", "sbmClusters(count=6)"], weights="modularity")
makeFromGDF("sample.gdf")
```

**Are the communities real?** Every method finds communities, even in a
random network, and modularity is high there too. `clusterSignificance()`
runs Louvain on the network and on `samples=` (20) random networks with the
same degrees, and reports both modularities, the z-score and an empirical
p-value (the random modularities aren't normally distributed, so trust p).
Modularity also has a resolution limit: it can't see communities smaller
than about √(edges). `resolutionSweep()` runs Louvain from resolution 0.25
to 4 and tabulates, for each, the number of communities, the modularity,
the `stability` (the mean NMI between runs with different seeds) and the
`change` from the previous resolution (1 - NMI). Stable resolutions where
little changes are the network's natural scales, and
`louvainClusters(resolution=r)` keeps one. Methods with random starts give a
different answer each run; `consensusClusters()` (Lancichinetti and
Fortunato 2012) runs Louvain 10 times, links every pair of nodes grouped
together in at least half of the runs, weighted by how often, and clusters
that network again until all the runs agree. The result goes in
`consensus_class`. `consensusClusters(fields=[...])` starts from results you
already have, so different methods vote. `edgeBoostClusters()` (EdgeBoost: Burgess,
Adar and Cafarella 2016) is a consensus for networks with missing ties.
Before each of its 50 runs it adds a random batch of absent ties that link
prediction rates as likely (`link="common"` neighbours, `"jaccard"`,
`"adamic_adar"` or `"local_path"`), then clusters (`method="louvain"`,
`"leiden"`, `"infomap"`, `"walktrap"` or `"labelpropagation"`). Pairs
grouped together in enough runs form the communities, with the cutoff
chosen to give the steadiest groups (`threshold=0.8` fixes it at 80% of the
runs), and nodes left out join the group they shared most runs with. The
result goes in `edgeboost_class`. It helps most in small, sparse networks.
`significanceClusters()` (Traag, Krings and Van Dooren 2013) and
`surpriseClusters()` (asymptotical surprise, Traag, Aldecoa and Delvenne
2015) replace modularity with how unlikely the communities' densities are
in a random graph as dense as the whole one. Neither has a resolution
limit: a ring of 30 cliques comes out as 30 communities, where Louvain
pairs them up. Significance favours small, dense groups; `surpriseClusters`
also prints Aldecoa and Marín's (2011) exact surprise of the result, as
−log10 of a hypergeometric chance. Both refine modularity's answer and
`runs=` (3) runs from single nodes and keep the best (`initial=field`
refines a partition you have), ignore edge weights, and store
`significance_class` and `surprise_class`.

```python
clusterSignificance()                     # {'modularity': ..., 'random': ..., 'z': ..., 'p': ...}
resolutionSweep()                         # a table and a chart of stability against resolution
consensusClusters()
consensus_class >> color
```

**Comparing results.** `compareClusters(a, b)` scores how far two
partitions agree, over the nodes that have a value in both. Give it a list
instead and it compares every pair, returning a table. With three or more
it also plots a map in which results that agree sit close together (a
classical MDS of the distances), so families of methods show up as clusters
of points. The measures (`method=`):

| method | meaning | use it when |
|---|---|---|
| `"nmi"` (default) | normalized mutual information, 0 to 1 | a quick, widely reported score |
| `"ami"` | NMI corrected for chance (Vinh et al. 2009): 0 = chance, 1 = identical | there are many groups or small ones; NMI rises with the number of groups even for random partitions |
| `"ari"`, `"rand"` | (adjusted) Rand index: pairs of nodes grouped alike | you think in pairs of nodes |
| `"vi"`, `"nvi"` | variation of information (Meilă 2007), a true distance; `nvi` divides by log n so it runs 0 to 1 | you need distances, as for the map |
| `"zrand"` | z-Rand (Traud et al. 2011): how many standard deviations above chance the pairs grouped together in both lie | comparing communities with node attributes, or very different partitions; rank attributes within one network, not across networks |
| `"onmi"`, `"omega"` | overlapping NMI (McDaid et al. 2011) and the omega index (Collins and Dent 1988), the adjusted Rand for overlapping communities | either result is overlapping (`bigclam_classes`, `cpm_classes`, `slpa_classes`); a partition field works too |

`matchClusters(a, b)` pairs each community of `a` with its best match in
`b` by Jaccard (members of both over members of either). It also reports
the share of the community that match holds and how many of `b`'s
communities it is spread over (`pieces`; 1 = kept whole). With
`contingency=true` it returns the cross table instead. `clusterAgreement([a,
b, c])` gives every node an `agreement` from 0 to 1. Across each pair of
results, it is the share of the node's companions in one that are its
companions in the other too. Nodes with low values sit on the boundaries
the methods dispute, and `agreement >> color` shows them.
`plotFlow([a, b, c])` draws the results as an alluvial diagram, a column per
method, and pointing at a band lights up its nodes in the graph. The bands
show at a glance which communities the methods agree on, which method splits
another's community in two, and where an attribute such as `dept` lines up
with the communities.

```python
makeFromGDF("sample.gdf")
louvainClusters(seed=1)
infomapClusters()
fastGreedyClusters()
compareClusters([louvain_class, infomap_class, fastgreedy_class, dept], method="ami")
matchClusters(louvain_class, infomap_class)
clusterAgreement([louvain_class, infomap_class, fastgreedy_class])
agreement >> color(red, lightgray)
plotFlow([louvain_class, infomap_class, fastgreedy_class, dept])
```

![Louvain, Infomap and fast greedy on the example organization. plotFlow compares them with the departments (right column), compareClusters maps the four results by AMI, and the nodes are colored by agreement: red nodes are the ones the methods place differently.](img/communities.png)

More algorithms, each storing its result in a field named after it:

| command | finds |
|---|---|
| `chineseWhispersClusters()` | fast, parameter-free communities: each node repeatedly takes its neighbors' most common class (`cw_class`) |
| `mclClusters(inflation=2)` | Markov clustering: random-walk flow sharpened until it stays in clusters; higher inflation, smaller clusters (`mcl_class`) |
| `dbscanClusters()` | nodes close together in the layout, or in any numeric fields, with the rest marked noise (-1) (`dbscan_class`) |
| `mcodeClusters()` | MCODE's dense complexes (Bader & Hogue), best first (`mcode_class`, `mcode_score`) |
| `nonBacktrackingClusters()` | spectral communities that hold up in sparse networks; counts the groups itself (`nb_class`) |

```python
chineseWhispersClusters()
cw_class >> color
dbscanClusters((degree, pagerank), minPts=5)       # clusters in two fields, not positions
```

**Overlapping communities.** In real networks people belong to several
groups at once. `cliquePercolationClusters(k)` chains cliques of k nodes that
share k-1 of them; `linkCommunities()` clusters the edges instead of the nodes
and cuts where partition density peaks. `egoSplitClusters()` (Epasto et al.
2017) splits each node into one copy per group of its neighbors that know
each other, clusters the copies with Louvain, and puts the node in every
community a copy lands in, so unlike clique percolation every connected node
gets one. `slpaClusters()` (Xie et al. 2011) is label propagation in which
every node remembers every label it hears, so a node between groups keeps
several; `threshold=` (0.1) is the share of its memory a label needs. A node
can then be in several
communities: they're listed in a text field (`cpm_classes`, `link_classes`,
`ego_classes`, `slpa_classes`, as in `"0;3"`) with a count (`cpm_count`,
`link_count`, `ego_count`, `slpa_count`). `compareClusters(a, b,
method="onmi")` or `method="omega"` compares overlapping results. `showOverlaps`
colors each community and draws the nodes in several as pies, one slice per
community; `removePies()` goes back to plain nodes.

```python
cs = cliquePercolationClusters(3)
showOverlaps(cs, hulls=true)
cpm_count > 1                      # the people in more than one community
removePies()
```

## 7.2 Visualizing fields

The quickest way to see a field is to send it to a visual channel with `>>`,
the same arrow that shows a value as a table (`louvainClusters() >> table`):

```python
dept >> color                           # a distinct color per department
betweenness >> size                     # node sizes from betweenness
dept >> shape                           # a shape per department
freq >> width                           # edge widths (freq is an edge field)
pagerank >> labelsize                   # label sizes
name >> label                           # labels from a field, shown
dept >> border                          # an outline color per department
hierarchy >> linestyle                  # a line style per value of an edge field
dept >> hull                            # a shape around each department
dept >> bundle                          # edges between the same departments bundled
```

`label`, `border`, `linestyle`, `hull` and `bundle` are each one command
(`labelBy`, `borderBy`, `lineStyleBy`, `encircleBy` and `bundleEdges`), and
take that command's options: `dept >> hull("blob", label=true)`,
`dept >> border(4)`.

Each channel takes the same options, written as a call:

```python
betweenness >> size(5, 40, transform="sqrt")      # smallest and largest, and the scale
degree >> color(white, red)             # a gradient between two colors (or three)
dept >> color(palette="Set2")           # a palette by name (see below)
dept >> shape(order="value")            # which value gets which shape
betweenness >> size(legend=true)        # ... and a legend that explains it
betweenness >> size(start=5, end=40, title="betweenness", legend=true)
```

The options are the range as two values (or `start=`, `end=`, and `middle=`
for a color in between), `palette=`, `transform=` (`"linear"`, `"sqrt"`,
`"log"`, `"rank"`), `order=` for shapes, `legend=true` and `title=`. Left out,
GUESS chooses as described below. The result prints what it did
(`<betweenness → size>`); `m = betweenness >> size` keeps it, and
`m.legend()` adds the legend later. `legendFor(betweenness)` also knows that
betweenness was last shown as size, and draws sized nodes.

To choose the setting for particular values yourself, give a dictionary from
value to setting. It works on every channel:

```python
dept >> color({"dept1": red, "dept2": "#00aa00"})       # colors
dept >> size({"dept1": 5, "dept2": 30})                 # node sizes
dept >> shape({"dept1": "triangle", "dept2": "square"}) # shapes (the names n.style takes)
dept >> labelsize({"dept1": 2})                         # label sizes
freq >> width({1: 5, 2: 8})                             # edge widths
dept >> color >> color({"dept1": red})                  # color all, then pin one
dept >> size({"dept1": 5, "dept2": 30}, legend=true)    # with a legend
```

Values not in the dictionary are left unchanged, with a warning that lists
them. A key matches the value or its text, so `{1: red}` and `{"1": red}` both
find the number 1. Only `legend=` and `title=` combine with a dictionary: the
range, `palette=` and `transform=` don't apply when you give the settings.

To show numbers in a few classes rather than a smooth range, bin them first.
`degree.bin(5)` stores each node's bin in a new field, `degree_bin`, labelled
by its range ("3–5"), and the bins keep their order: colors run along them,
sizes grow with them, and legends list them low to high.

```python
degree.bin(5) >> color(legend=true)               # 5 bins with about as many nodes each
degree.bin(5, "jenks") >> color(palette="Blues")  # natural breaks
degree.bin([3, 10]) >> size(5, 25)                # your own cut points: 0–2, 3–9, 10 and up
(degree_bin == "3–9").labelvisible = true         # the bin field works like any other
degree >> color(bins=4, binning="equal")          # binning as a channel option (re-bins degree_bin)
```

The methods are the usual ones for maps and charts:

| method | bins |
|---|---|
| `"quantile"` (default) | about the same number of elements in each |
| `"equal"` | equal width |
| `"log"` | equal width on a log scale (exponential intervals); values above 0 |
| `"jenks"` | natural breaks: the least spread within bins |
| `"stddev"` | one standard deviation wide, around the mean |
| `"headtail"` | head/tail breaks for heavy tails such as degree: split at the mean, then again among those above it |
| `"pretty"` | round numbers (1, 2 or 5 times a power of ten) |

Binning prints the bins and how many elements fell in each, which gives you
the labels to use in a dictionary. It can make fewer bins than you asked for:
quantiles merge when many values are equal, and empty bins are left out.

Steps chain, and each passes its input on to the next:

```python
louvainClusters() >> table >> color     # show the communities, then color by them
dept >> color >> shape                  # the same field on two channels
betweenness >> size >> legend           # a legend as the last step
louvainClusters() >> legend("communities")
```

A clustering result stands for the field it was stored in, so
`louvainClusters() >> color` is `louvain_class >> color`. Communities have
no order, so they go to `color` or `shape`, not `size`; overlapping ones
(`cliquePercolationClusters`) are drawn with `showOverlaps` instead.

Positions are channels too. A number field on `x` or `y` puts every node at
its value along that axis and arranges the other axis by stress
(`constrainedStressLayout`), so the picture reads as a timeline or ranking
and still as a network. A field of values (a department, a community) gives
one column per value on `x` and one row per value on `y`
(`multipartiteLayout`). Pipe into the other axis next, before anything else
moves the nodes, and the two combine: `dept >> x` then `degree >> y` is a
column per department with degree going up, and two number fields make a
scatter plot:

```python
degree >> x                            # degree left to right, the rest by stress
louvainClusters() >> y                 # one row per community
degree >> x
betweenness >> y                       # degree across, betweenness up: a scatter plot
dept >> x
degree >> y                            # a column per department, degree going up
dept >> x(gap=120)                     # one column per department, 120 apart
```

Communities count as values, not numbers, even though they are stored as
whole numbers. `bins=` works here as on the other channels: `degree >>
x(bins=4)` gives a column per bin, in order. `x(length=…)` sets the pixels
per hop for numbers.

A pipe can also end in `collapse`. A field collapses into one node per value
(as `collapseBy`), and a query collapses into one node (as `collapse`):

```python
dept >> collapse                                   # one node per department
expandAll()
dept == 'dept4' >> collapse                        # the whole query: department 4 as one node
expandAll()
dept >> color >> collapse(show="pie", by=degree.bin(4))   # colored, then pies of their degrees
expandAll()
louvainClusters() >> collapse(show="thumbnail")    # each community as a small drawing
expandAll()
louvainClusters() >> collapse(show="hull")         # each community as the shape around it
expandAll()
louvainClusters() >> collapse(show="hull", shape="ellipse")   # ... as an ellipse
expandAll()
```

The options in parentheses are `collapse`'s and `collapseBy`'s (see
*Drawing groups* in section 8).

The channels are the graph's own visual fields, `color`, `width`, `height`,
`style`, `labelsize`, `x` and `y`, plus `size` and `shape`. Whether nodes or
edges change follows the field on the left: `freq >> color` colors edges,
and `freq >> width` sets edge widths, while `degree >> width` widens nodes
and leaves their height alone (`degree >> height` is the other side; `size`
sets both). `Node.size` and
`Edge.color` say it explicitly, and also work if a script uses `size` or
`shape` as a variable name. `>>` takes a field, not a query: to color the
matching nodes, set their field, as in `(dept == 'dept1').color = red`.

The same mappings have their own commands, which older scripts use. Each
`>>` line above is one of these:

```python
colorize(dept)                          # a distinct color per value
colorize(degree)                        # a number: a gradient (sqrt or log when skewed)
colorBy(betweenness, yellow, red)       # a gradient between two colors you choose
colorBy(freq, yellow, red, transform='log')   # transforms: 'linear', 'log', 'sqrt', 'rank'
resize(pagerank)                        # node size (or edge width) from a field
resize(pagerank, 5, 40, transform='log')      # ... with your own sizes and transform
labelBy(dept)                           # labels from a field
shapeBy(dept)                           # a shape per value, the most distinct shapes first
shapeBy(dept, order=['dept3', 'dept1']) # ... which value gets which: a list, 'value' or 'text'
shapeBy(degree)                         # a number: more sides for more (triangle to octagon)
legendFor(degree, encoding='shape')     # a legend for the shapes: one row per step
polygonBy(dept, 3, 8)                   # a regular polygon per value (3 to 8 sides)
borderBy(dept)                          # a border color per value
legendFor(dept)                         # a legend for the current colors
GradientLegend(betweenness)             # the ramp betweenness is colored with
```

`colorize` and `resize` look at the field before choosing. Text, true/false
and group ids (the `*_class` fields community commands write, Pajek
partitions, and fields named like `cluster`, `community`, `group` or
`partition`) get a distinct color each, or sizes spaced evenly by rank.
For other numbers that are really classes, ask for it:
`classes >> color(palette="distinct")` gives each value its own clearly
different color, however many there are. To choose colors, sizes or shapes
for particular values yourself, give a dictionary (see the start of this
section): `dept >> color({"dept1": red})`.

**The order of a field's values.** Distinct colors and categorical palettes
go to the largest group first. To hand them out in an order of your own,
set the field's order once; colors, shapes, legends and `dept.distinct`
then follow it:

```python
dept.order = ["dept3", "dept1"]       # these first, the rest after (natural order)
dept.order = "value"                  # natural order: dept2 before dept10
dept.order = "text"                   # plain text order: dept10 before dept2
dept.order = "count"                  # the largest group first (the default; None does the same)
dept >> color(palette="pajek")        # dept3 gets the first color, dept1 the second
dept.distinct                         # the departments, in that order
dept >> color(palette="pajek", order="count")   # this time only: the largest first
```

The order is saved with the session. A binned field (`degree.bin(5)`)
already has one, its bins from low to high.

A palette of your own works like the built-in ones.
`addPalette("100distinct", distinctColors(100))` names one, and then
`dept >> color(palette="100distinct")` or `colorize(dept, "100distinct")` uses
it; `kind="sequential"` spreads its colors over numbers instead. A list also
works without a name: `dept >> color(palette=[red, blue, "#00aa00"])`. Named
palettes last until the page is reloaded, so keep the line in your script. Numbers get a gradient, or sizes
in proportion to the value, through a `sqrt` transform when the values are
skewed (the largest more than ten times the median, as with degree), `log`
when they span three orders of magnitude, and a diverging scale when they
cross zero. `resize` picks node sizes from the typical spacing of the layout
and edge widths from 0.5 up to a few units. Each says what it chose; give
`transform=`, `smallest=` and `largest=` (or a palette) to choose yourself.

A node's `style` takes a name or a number: `v92.style = 'triangle'` and
`v92.style = 11` do the same thing. Read back, a style prints as its name
(`v92.style` shows `'triangle'`) but is still the number, so
`v92.style == 11` and `style == 'triangle'` both work. The names are
`rectangle` (also `box`, `square`), `circle` (`ellipse`, `oval`), `rounded`,
`image`, `triangle`, `diamond`, `hexagon`, `octagon`, `pentagon`, `heptagon`,
`nonagon`, `decagon` and `polygon3` … `polygon64`.

`polygon(sides)` is the shape code for any regular polygon, as in
`(dept == 'dept1').style = polygon(5)`; `polygonBy(field)` takes the number
of sides from a whole-number field, or gives each value of another field its
own polygon.

![The node shapes (the `style` field). Style 7 shows the node's `image`.](img/nodeshapes.png){width=90%}

**Pictures as nodes.** Style 7 (`'image'`) draws the node's `image`
instead of a shape, stretched to the node's width and height:

```python
v1.style = 'image'
v1.image = "logo.png"                    # a PNG, JPEG or SVG file, or a web address
v2.style = 'image'
v2.image = '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><path d="m50 48c11.5 0 20.844-9.3438 20.844-20.844s-9.3438-20.812-20.844-20.812-20.844 9.3438-20.844 20.812 9.3438 20.844 20.844 20.844z" fill="teal"/><path d="m14.625 93.656h70.75c1.7188 0 3.125-1.4062 3.125-3.125v-9.6562c0-15.906-12.938-28.844-28.812-28.844h-19.375c-15.875 0-28.812 12.938-28.812 28.844v9.6562c0 1.7188 1.4062 3.125 3.125 3.125z" fill="teal"/></svg>'
(dept == 'dept1').style = 'image'
(dept == 'dept1').image = "person.svg"   # one picture for many nodes
v3.style = 'image'
v3.image = '🐱'                          # an emoji
```

A text of one or a few emoji (no plain letters or digits) is drawn as that
emoji, in color. SVG pictures and emoji stay sharp when you zoom in. The
pictures are kept in SVG and PDF exports and in `exportHTML` pages.

![The karate club with the SVG person above as its nodes (a teal and an orange copy, one per side of the split) and each side's leader as an emoji: `highest(degree, 2)`.](img/nodepictures.png){width=70%}

`colorize` and `colorBy` work on node fields and on edge fields (they color
whichever the field belongs to). `colorize(freq, blue, red)` with two colors
behaves like `colorBy`.

**Palettes.** Instead of choosing two colors, you can name one of
about 70 built-in palettes. They come from ColorBrewer, d3 and Vega:

```python
betweenness >> color(palette="viridis")         # a perceptually even gradient
degree >> color(palette="RdBu", midpoint=3)       # diverging: the middle color at 3
dept >> color(palette="Set2")                  # categorical: the largest group gets the first color (or dept.order)
degree >> color(palette="distinct")            # numbers as classes: one distinct color each, any number of them
dept >> color({"dept1": red, "dept2": blue})   # your own color for chosen values; the rest are left as they are
addPalette("100distinct", distinctColors(100))   # a named palette of your own
degree >> color(palette="YlGnBu")              # sequential, over the sorted values
generateColors("Blues", 5)              # ColorBrewer's own 5-class Blues
heatMap(v1, palette="magma_r")          # _r reverses a palette
GradientLegend("viridis", 0, 1)         # a legend for a palette
pieChart([indegree, outdegree], palette="Dark2")
palettes()                              # every palette, with a preview of each
```

| Kind | Palettes |
|---|---|
| sequential | `Blues`, `Greens`, `Greys`, `Oranges`, `Purples`, `Reds`, `BuGn`, `BuPu`, `GnBu`, `OrRd`, `PuBu`, `PuBuGn`, `PuRd`, `RdPu`, `YlGn`, `YlGnBu`, `YlOrBr`, `YlOrRd`; `viridis`, `inferno`, `magma`, `plasma`, `cividis`, `turbo`, `warm`, `cool`, `cubehelix`; Vega's `tealblues`, `teals`, `browns`, `warmgreys`, `goldgreen`, `goldorange`, `goldred`, `lightgreyred`, `lightgreyteal`, `lightmulti`, `lightorange`, `lighttealblue`, `darkblue`, `darkgold`, `darkgreen`, `darkmulti`, `darkred` |
| diverging | `BrBG`, `PRGn`, `PiYG`, `PuOr`, `RdBu`, `RdGy`, `RdYlBu`, `RdYlGn`, `Spectral`, `blueorange` |
| cyclical | `rainbow`, `sinebow` |
| categorical | `category10`, `tableau10`, `observable10`, `Accent`, `Dark2`, `Paired`, `Pastel1`, `Pastel2`, `Set1`, `Set2`, `Set3`, `category20`, `category20b`, `category20c`, `tableau20`; `pajek` (Pajek's 40 partition colors, in Pajek's order) |

Names ignore case, so `"rdbu"` is `"RdBu"`. Vega's long names work too
(`"redblue"`, `"yellowgreenblue"`), as do matplotlib's `"tab10"` and
`"tab20"`. With a ColorBrewer palette, `colorize` and `generateColors` use
ColorBrewer's own colors for that number of classes (3 to 9, or 11 for the
diverging palettes) when there is one.

To see a palette's colors, `palette("pajek")` shows it as a strip and
`palette("pajek").colors()` lists all its colors as swatches with their
names (`colors(5)`: the first 5). The result is a list, so
`pal = palette("pajek").colors()` then `v1.color = pal[3]` works, and
`print(pal)` gives the colors as plain `r,g,b` text.

`palette("viridis")` is the palette itself:

- `.at(0.3)` is the color 30% of the way along;
- `.colors(5)` gives five colors from it;
- `.reversed()` runs it the other way.

Printing a palette or a color shows swatches of the colors. The viridis
family is easy to read in grayscale and for color-blind readers, which a
red-to-green gradient isn't.

![The four scales of `colorBy`. The nodes are in PageRank order, lowest first. `linear` keeps most of the gradient for the few highest values, and `rank` spreads it evenly.](img/colorscales.png){width=85%}

![betweenness >> color(yellow, red); betweenness >> size(5, 40, transform='log'); GradientLegend(...)](img/color-by.png){width=75%}

If you'd rather click than type, the **Style panel** (*View → Panels → Style panel*)
does the same mappings with menus: pick nodes or edges, a property, a field
and a mapping. It shows the command it runs. You can save a set of mappings as
a named style, and `defineStyle`/`applyStyle` do the same from code:

```python
defineStyle('by dept', ['dept >> color', 'legendFor(dept)'])
applyStyle('by dept')
```

![The Style panel.](img/style.png)

A few more ways to show values on nodes:

```python
pieChart([indegree, outdegree])     # each node becomes a pie of several fields
Node.shares = ''                    # or give each node its own list of values
v1.shares = [12, 21, 12]
pieChart(shares, labels=['A', 'B', 'C'])
pieNeighbors(dept)                  # a pie of the neighbors' departments (also View → Nodes as pies)
removePies()
dept >> bundle                      # bundle edges that run between the same groups
removeBundles()
```

Edge bundling also works without groups. `bundleEdges()` uses MINGLE
(Gansner et al. 2011): edges that run alike merge, level by level, into
bundles that share a trunk, saving "ink". It is fast enough for large graphs.
`bundleEdges(method="fdeb")` is force-directed edge bundling (Holten and van
Wijk 2009): edges attract compatible edges like elastic strands, giving
smooth, organic curves; it suits up to a few thousand edges. Both work best
when many long edges run between the same regions, and `strength=` (0 to 1)
relaxes the bundles toward straight lines. The View menu has both.

```python
bundleEdges()                       # MINGLE
bundleEdges(method="fdeb", strength=0.7)
removeBundles()
```

![The three kinds of edge bundling. Edges take their source node's color.](img/bundling.png){width=85%}

**Routing edges around nodes.** After most layouts, or after you drag nodes,
edges are straight lines, and some cut through nodes they don't touch.
`routeEdges()` reroutes them around the nodes in their way, leaving the
nodes where they are (Graphviz does the routing). *Layout → Edges* has the
first two:

```python
prismLayout()                        # nodes must not overlap: this moves them apart
routeEdges()                         # smooth curves around the nodes
routeEdges("ortho")                  # horizontal and vertical, right-angle turns
routeEdges("polyline", padding=8)    # straight pieces, 8 units clear of the nodes
(dept == 'dept1') >> routeEdges      # only the edges among these nodes
straightenEdges()                    # straight again
```

Every node is in the way, even when you route only some edges. Nodes must
not overlap, and when they sit closer together than `padding`, edges keep
less room (the message says how much). In graphs
with fewer than 300 edges, dragging a node routes the edges again
(`live=false` turns this off; `live=true` turns it on for larger graphs).
A layout, `bundleEdges()` or `straightenEdges()` stops it. Routing more than
1,000 edges (3,000 with `"ortho"`) needs `force=true`, as it may be slow:
curves around 400 nodes take a few seconds.

![The karate club after prismLayout(): straight edges, routeEdges() and routeEdges('ortho'). Curves bend only where a node is in the way.](img/routing.png)

## 7.3 Field, graph, node and edge statistics

These node fields are computed the first time you use them. Use them like any
other field:

| field | meaning |
|---|---|
| `indegree`, `outdegree`, `totaldegree` | degree |
| `degrank` | degree as a fraction of the total degree |
| `strength` | weighted degree (sum of edge weights) |
| `instrength`, `outstrength` | weights of the edges arriving at / leaving a node (undirected edges count both ways) |
| `wbetweenness`, `wcloseness` | betweenness and closeness where an edge's length is 1/weight, so strong ties are short (passing and communication networks); weight 0 or less is no tie, parallel edges add up |
| `stress` | how many shortest paths between other nodes pass through a node (Shimbel) |
| `subgraph_centrality` | Estrada's subgraph centrality: closed walks through a node, short ones counting more |
| `laplacian_centrality` | Laplacian centrality (Qi et al. 2012): the share of the Laplacian energy lost when the node is removed (weighted) |
| `pagerank` | PageRank |
| `hub`, `authority` (`hits`) | HITS scores |
| `eigenvector` | eigenvector centrality |
| `betweenness` | betweenness centrality (also an edge field) |
| `rwbetweenness` | random-walk (current-flow) betweenness |
| `closeness`, `harmonic` | closeness and harmonic centrality |
| `eccentricity` | the greatest distance to another node |
| `clustering`, `triangles` | local clustering coefficient, triangle count |
| `coreness` | k-core number |
| `component`, `strongcomponent` | which (strongly) connected component |
| `constraint`, `effsize` | Burt's structural holes: low constraint and a large effective size mark brokers |
| `generation` | the step in a directed hierarchy (0 = nothing points to it) |
| `katz` | Katz centrality: walks of every length, the longer ones counting less |
| `domain_prestige`, `proximity_prestige`, `rank_prestige` | prestige in directed networks: the share that can reach a node, also rewarding short distances, and being pointed at by prestigious nodes |
| `bridging_coef`, `bridging` | Hwang's bridging coefficient, and betweenness × bridging coefficient (bridging centrality) |
| `wclustering` | clustering weighted by edge weights |
| `knn` | the average degree of a node's neighbors |

Edge fields computed the same way: `betweenness`, and two kinds of
curvature (direction and weights ignored). `forman` is Forman curvature,
4 − deg(a) − deg(b) + 3 × the triangles on the edge, quick on any graph.
`ricci` is Ollivier–Ricci curvature: positive on edges inside dense groups,
negative on bridges between them. It solves a small transport problem per
edge, so very large or hub-heavy graphs are refused; use `forman` there.
`ricci >> color` shows the communities and the ties between them.

```python
(pagerank > 0.01).labelvisible = true
sortBy(betweenness)[-10:]           # the ten most "between" nodes
```

These fields follow the graph: after you add or remove nodes or edges (or
change edge weights), each is recalculated the next time it's read, once,
however many edits came before. If you assign to one yourself
(`v1.pagerank = 0`) it keeps your values until `recompute(pagerank)`.

Whole-graph measures are commands: `density()` (linked ordered pairs over
n(n−1) when edges are directed), `diameter()`,
`averagePathLength()`, `averageClustering()`, `transitivity()`,
`assortativity()` (do hubs link to hubs?), `reciprocity()` (directed edges),
`triadCensus()` (the 16 directed triad types, counted with Batagelj and
Mrvar's 2001 algorithm: about a second for 100,000 nodes;
`triadCensus(method="networkx")` counts with networkx instead, as a check;
`triadCensus(panel=true)` draws the 16 types in a gallery, and clicking one
selects its nodes; `trials=20` adds each type's z-score against random graphs
that keep every node's degrees, or with `null="man"` the numbers of mutual and
one-way pairs; in a graph with no directed edges it counts just the four
undirected types: empty, one edge, open triad and triangle),
and `graphStats()` for a summary. `distance(v1, v2)` is the distance between two nodes on the screen.

A few more commands measure and store:

```python
weightedBridging()                 # wbridging: bridging with heavy edges as short ones
cliques(4)                         # every maximal clique of 4 or more
mds(3)                             # mds1, mds2, mds3: coordinates from graph distances
showOnly(kBrace(2))                # edges whose ends share 2+ neighbors, after pruning
showAll()
```

`geoVectors()` (for nodes with latitude and longitude) stores each edge's
`bearing` and length in `km` and summarizes the edges' mean length and their
overall direction.

**Events on a street network.** Crashes, crimes or shop openings cluster
along streets, not as the crow flies. `networkDensity(events, bandwidth)`
snaps each event (x, y points, rows, or a CSV file) to its nearest edge and
spreads it along the network up to `bandwidth` away in network distance,
storing events per unit length in the edge and node field `kde` and
returning the densest edges. With `method="equal"` (the default; Okabe,
Satoh and Sugihara 2009) the kernel splits evenly at junctions, so each
event adds exactly one; `"simple"` (Xie and Yan 2008) over-counts near
junctions. `kernel=` is `"quartic"`, `"epanechnikov"`, `"triangle"` or
`"uniform"`. `networkK(events, distances)` is Okabe and Yamada's network
K-function: it counts pairs of events within each network distance against
`simulations` (99) sets of random points on the network, and labels each
distance clustered, random or dispersed. Positions come from the x and y
fields (`x=`, `y=` for others); edge lengths are straight lines or a field
via `length=`, such as `km` from `geoVectors()`.

**Centralization, reach and ego networks (as in UCINET).** `centralization(field)`
is Freeman's whole-graph centralization: 1 for a star, 0 when every node is
equally central (degree, betweenness, closeness and eigenvector use their
theoretical maximum, `strength`, `instrength` and `outstrength` the star with
the same total weight; other fields the observed range). `reachCentrality(k)`
stores `reach`, the share of nodes within k steps, and `dwreach`, the mean of
1/distance (Borgatti 2006); `kBetweenness(k)` counts only paths of at most k
steps. `powerCentrality(beta)` is Bonacich's power: beta > 0 rewards ties to
well-connected nodes, beta < 0 ties to dependent ones, 0 is degree.
`groupCentrality(nodes)` gives the group degree, closeness and betweenness of a
set (Everett & Borgatti 1999). Three more computed fields: `information`
(Stephenson & Zelen), and Burt's `efficiency` (effsize / contacts) and
`burt_hierarchy` (how much of a node's constraint comes from one contact).

```python
centralization(degree)                  # 1 = a star, 0 = everyone equal
centralization(betweenness)
reachCentrality(2)                      # reach and dwreach
kBetweenness(2)
f = powerCentrality(-0.1)               # |beta| < f.limit = 1/lambda
groupCentrality(dept == "dept0")        # {"degree": ..., "closeness": ..., "betweenness": ...}
highest(burt_hierarchy, 5)
```

**Event sequences (passes, messages).** When each edge is an event with a
sequence id and an order, a pass log with `possession` and `seq` say,
`flowCentrality(possession)` stores in `flow` each node's share of the chains
it takes part in (Duch et al. 2010; `outcome=shot` counts only the chains
with a shot), and `passMotifs(possession, seq)` counts the patterns of three
consecutive passes, ABAB, ABAC, ABCA, ABCB and ABCD (Gyarmati et al. 2014).
A pass whose passer is not the previous receiver breaks the run.

```{.python .norun}
flowCentrality(possession, outcome=shot)
passMotifs(possession, seq)             # {"ABAB": ..., "ABAC": ..., ...}
```

`egoStats(field)` describes each node's ego network, one row per ego: size,
ties among the alters, density, broker (pairs of alters not tied),
two-step reach and reach efficiency, and for the field the alters' make-up
(counts and shares per value, Blau heterogeneity, IQV, the share like ego and
ego's E-I index), or for a numeric field the alters' mean and the mean
difference from ego. `nodes=` picks egos, `mode=` "out" or "in" for directed
graphs, and `write=true` also stores the numbers as `ego_size`,
`ego_density`, ...

```python
egoStats(dept, nodes=[v1, v2])
egoStats(dept, write=true)
ego_heterogeneity >> color
```

## 7.4 Paths and filters

```python
shortestPath(v1, v14).color = red         # nodes and edges of a shortest path
v1.unweightedShortestPath(v14)            # the path's edges (2006 form)
v1.dijkstraShortestPath(v14)              # weighted by the weight field
heatMap(v1)                               # color everyone by distance from v1
showOnly(kCore(3))                        # the 3-core
showOnly(egoNetwork(v1, 2))               # everyone within 2 steps of v1
showOnly(giantComponent())
showOnly(intraEdges(dept))                # edges inside departments
interEdges(dept)                          # edges between departments
showAll()
```

The filters return sets, so they combine with queries:
`showOnly(kCore(3) & (dept == 'dept1'))`. The **Filter panel** (*View → Panels →
Filter panel*) stacks filters with sliders and checkboxes, if you'd rather
build them by hand.

![The Filter panel.](img/filter.png)

## 7.5 Charts

Charts are linked to the graph. Hover over a bar or a slice and its nodes
light up, along with the console output and table rows that mention them;
click and they're selected (shift-click adds). Drag across several bars of a
bar chart, histogram or `plotDistrib` to select them all at once; on a
`plotScatter`, drag a box around the dots. The range or box stays drawn:
drag inside it to move it (the selection follows), right-click inside it for
the menu of everything in it, and double-click it to clear it. Right-click for the element
menu: on a histogram bin or a bar it acts on the bin's query, such as
`(degree >= 0) & (degree < 4.75)`. Hovering a bar also marks the bars of
other charts that share its elements. On a line chart (`spread`,
`robustness`, `extinctions`), pointing shows every series' value at that
step. On the `spread` chart it also highlights who was reached by then, and
a click selects them.

```python
plotSizesPie(dept)           # how many in each department
plotSizes(dept)              # the same, as bars
plotHistogram(pagerank)      # distribution of a number
plotDistrib(totaldegree)     # each value in rank order
plotFrequency(degree)        # the fraction of nodes with each degree, p(k)
plotChord(dept)              # links between departments as a chord diagram
```

**Saving a chart.** The save button (a down arrow) in a chart's title bar saves it as an
SVG (with its colors and fonts written in, for editing or for a paper), a
PNG (at three times screen resolution), a PDF, or Vega-Lite JSON, named
after the chart. The JSON is a Vega-Lite spec with the chart's data in
it, to open in the online Vega editor, restyle, or load into Altair
(`alt.Chart.from_dict`). Vega-Lite has no chord diagram or dendrogram,
so those go out as a heatmap of the flows between groups and as the
tree's line segments.
The SVG and PDF are vector drawings, sharp at any size, with text you can
select. From code, call `.save()` on what a chart command returns, or
`exportChart` with a chart's title (or nothing, for the newest chart):

```python
plotHistogram(degree).save("degree.pdf")
exportChart("Histogram of degree", "degree.svg")
```

As with `exportPNG`, the file is downloaded, or added to the zip after
`startImages()`. Altair charts (`showChart`) get the same button.

**Fonts in PDFs.** A PDF (of a chart, or `exportPDF` of the graph) carries
its fonts, only the characters used, so it looks the same on any machine
and any language's text comes through. That needs the browser to hand over
the font file: Chrome and Edge do, once you allow font access (Settings →
Labels asks for it). Otherwise the text is set in Helvetica or Courier,
fitted to the same widths, and the status bar says which fonts were
swapped. An SVG names its fonts rather than carrying them, so it shows
them only where they are installed.

**Chord diagrams.** `plotChord(field)` draws the links between the groups
of a node field: each group an arc, each ribbon the links between two
groups (its width at each end the flow out of that end; `weight=` sums an
edge field instead of counting). Following Wang et al.'s study of chord
diagrams (CHORDination, 2024), it shows at most `count=12` groups, merging the
smallest into "(other)", and draws directed flows fading from source to
target. `chordLayout(field)` draws the network itself the same way: every
node on one ring, each group in its own arc, with the edges bundled through
the groups (hierarchical edge bundling), so the links between two groups
merge into one arc.

**Galleries.** `clusterGallery(louvain_class)` (once called `clusterView`)
opens a gallery: a panel with a small drawing of each cluster, scaled to fit its tile; `relayout=true` lays
each one out on its own. Pointing at a tile highlights its nodes in the
graph, clicking selects them, and pointing at nodes in the graph lights up
their tiles. `order=` sets the order (`"size"`, `"value"`, a numeric field
such as `pagerank` by group average, or a list of values; `"-size"`
reverses), `columns=1` shows one wide tile per row, `live=true` (or the
panel's Live button) redraws it after every change, and `images=true` draws
each tile as a picture (PNG), which is much lighter with many or big clusters.
`side="bottom"` puts the tiles in one long row under the graph instead of a
grid down the right. Any groups go in a gallery with the `gallery` output
format, and every gallery takes the same `side=`, `columns=` and
`images=`: `stateGallery()` (saved states, a film strip), `showMotifs(4,
panel=true)` (motif patterns).

```python
louvainClusters()
clusterGallery(order=pagerank, relayout=true, live=true)
groupBy(dept) >> gallery                  # a drawing per department
louvainClusters() >> gallery(side="bottom")
```

![chordLayout(dept) with its edges bundled through each department's arc (left), and plotChord(dept): the eleven largest departments and "(other)" (middle).](img/chord.png)

![clusterGallery(relayout=true) after louvainClusters(): a tile per community. Pointing at community 1 highlights its nodes in the graph.](img/clusterview.png)

**Log scales.** Heavy-tailed values such as degree are easier to read on
log axes. `plotFrequency(degree, log=true)` draws p(k) on log–log axes,
where a power law is a straight line; `cumulative=true` plots the fraction
with that value or more, which is smoother in the tail. Pointing at a point
lights up the nodes with that value. `plotHistogram(degree, 10, log=true)`
uses bins of equal width on a log scale and a log count axis, and
`plotDistrib(degree, log=true)` a log value axis.

**Adjacency matrix.** `showMatrix()` draws the network as a matrix, a row
and a column per node with a dark cell for each edge. `order=` a field
sorts the rows by it with lines between the groups, so communities show as
blocks on the diagonal: `showMatrix(order=louvain_class)`. Without a field,
`order="rcm"` (reverse Cuthill–McKee) or `order="seriation"` (spectral)
reorders the rows so that ties gather near the diagonal. `weight=` shades
cells by an edge field, and `nodes=` draws part of the graph. Cells are
linked like any chart: hover one to highlight its edge and nodes.

**Your own numbers.** `plotLine(points)` draws a line through a list of
`(x, y)` pairs; a dictionary of lists draws one line per series. `log=true`
(or `logX=`/`logY=`) makes the axes logarithmic and `dots=true` marks each
point. `yrange=(lo, hi)` and `xrange=` fix the axes (useful for values near
1), and `dashed=["theory"]` draws the named series dashed, for theory
curves beside data. A chart with the same `title` replaces the last one, so a loop can
update it:

```python
sizes = [(k, len(kCore(k))) for k in range(1, 6)]
plotLine(sizes, title="k-cores", xlabel="k", ylabel="nodes", dots=true)
plotLine({"degree": [(n.degree, n.betweenness) for n in g.nodes if n.degree]},
         title="Betweenness by degree", log=true, dots=true)
```

**Numbers that aren't a field.** `plotHistogram([...], bins, title=)`
counts a plain list (eigenvalues, delivery times, simulation results) the
same way it counts a field. For a cyclic value such as an oscillator's
phase, `colorByPhase(phase)` colors nodes around a color wheel (period
2π by default, `period=360` for degrees), so values a whole cycle apart look
the same:

```python
plotHistogram([n.degree / 2 for n in g.nodes], 8, title="Half degrees")
Node.phase = 0.0
for i, n in enumerate(g.nodes):
    n.phase = i * 0.3
colorByPhase(phase)
```

**Scatter plots.** `plotScatter(degree, betweenness)` puts a dot for each
node at (x, y), in the node's color. Point at a dot to highlight its node,
and click to select it. Brokers, with few links but high betweenness, stand
out. `plotScatter(age, ends=true)` plots a node field at one end of every
edge against the other end; for an undirected edge both ways round. That is
the picture behind assortativity. Lists and dictionaries of points work too,
and `line=` adds a dashed reference line:

```python
plotScatter(degree, betweenness)
plotScatter(degree, ends=true, line=[(0, 0), (10, 10)])
```

![plotSizesPie(dept)](img/chart.png)

**Live charts.** A chart shows the graph as it was when you made it. Click
*● Live* in its header and it is recomputed after every command that changes
the graph or the display, including undo and the history scrubber.
`liveCharts()` makes every chart live, now and from then on;
`liveCharts(False)` stops them all. Recomputing only redraws the chart: a
command like `spread` that colors nodes when you run it doesn't recolor
them when its chart updates. A chart that can no longer be made (its field
has no numbers left, say) stops being live and says so. Legends made by
`colorize` and `legendFor` follow the colors by themselves.

**Altair charts.** For any other chart, use [Altair](https://altair-viz.github.io).
`nodeData(...)` gives one row per node with the fields you name (all data
fields when you name none), and `edgeData(...)` one row per edge. A cell whose
value is a chart shows it in the dock, like the charts above. `alt` is
imported the first time you use it, which takes a few seconds once.

```python
alt.Chart(nodeData("degree", "pagerank", "dept")).mark_point().encode(
    x="degree", y="pagerank", color="dept", tooltip="name")

alt.Chart(nodeData("dept")).mark_bar().encode(x="dept", y="count()")

alt.Chart(nodeData(dept == "dept3", "degree")).mark_bar().encode(
    alt.X("degree", bin=True), y="count()")
```

Field types come from the graph, so `x="degree"` is a number and `x="dept"`
a category, without `:Q` or `:N`. A chart that uses a field missing from its
data says how to add it.

Altair charts are linked like the others. Each row carries its element's id,
so a point for one node highlights that node, clicking selects it, and
right-clicking opens its menu. Hovering nodes anywhere else fades the other
points. A mark that summarizes several nodes stands for the query it was
grouped by: a `count()` bar for `dept == 'dept1'`, or a bin for
`(degree >= 4) & (degree < 6)`. Selections you add with Altair link too:
dragging an `alt.selection_interval()` brush highlights the nodes inside it,
and selects them when you stop. A point selection on a field (a clickable
legend) does the same for the values chosen. Drag inside a brush to move it.
The brushed nodes are the selection like any other (`sel`): right-click
anywhere in the chart off the marks (on a brush, an axis, the background)
for the same menu as a selection in the graph: assign them to a variable,
paint them, hide their labels. Tooltips wait while you drag.

**UpSet plots.** `plotUpset(...)` shows how many nodes (or edges) have each
exact combination of sets, which a Venn diagram can't show beyond three or
four sets. A set is an item of a list field (`plotUpset(fruit)` gives one set
per fruit), a true/false field, or any query or set of elements:

```python
Node.fruit = []
v1.fruit = ['plum', 'apple']
v2.fruit = ['apple']
v3.fruit = ['plum', 'kiwi']
plotUpset(fruit, degree > 5)
```

![`plotUpset(fruit, max=10)`: each column is one combination of fruits, counted above; the bars at the left are each fruit's total.](img/upset.png){width=75%}

The bars on top count each combination, largest first (`max=40` of them).
The dots below show which sets make it up, and the bars at the left give each
set's size. Point at a bar or a column of dots to highlight its elements,
click to select them (shift-click adds), and right-click for the selection
menu. A combination built from fields stands for a query such as
`(fruit == 'apple') & (fruit == 'plum') & (fruit != 'kiwi')`, so the menu can
write it into code. *Analyze → Charts → UpSet plot of a list field…* asks for
the field.

Charts sit in a column beside the graph. Drag its left edge to make it wider
(or narrower) when a chart doesn't fit; the width is remembered.

`showChart(chart, title)` shows a chart from inside a script or function.
Running the same cell again redraws its chart in place.

To keep an Altair chart with the code that made it, draw it in the console
instead of the dock: `chart >> inline`, or `showChart(chart, inline=true)`.
It is linked to the graph in the same way.

```python
alt.Chart(nodeData("dept")).mark_bar().encode(x="dept", y="count()") >> inline
```
 Altair charts can be
live too: their `nodeData` and `edgeData` rows are rebuilt from the graph
each time. The *…* menu on a chart saves it as SVG or
PNG. Data frames work too (`import pandas`), but only `nodeData` and
`edgeData` rows link to the graph.

**Word clouds.** `wordCloud(field)` shows the most frequent words of a text
field, sized by how often they occur, with common English words left out
(`stopwords=[...]` adds more). Hovering a word lights up the nodes whose
text contains it; clicking selects them. Like the other charts it can be
live.

```python
wordCloud(dept)
```

## 7.6 Random graph generation

See section 4.5 for the generators. A typical use is to compare a network
with random networks of the same size:

```python
makeErdosRenyiRandom(400, 0.009)
averageClustering()
```

`bestModel()` does the comparison for you. It fits six models to the
graph: random, same degrees (Chung-Lu), a block model and a
degree-corrected block model (blocks from Louvain), scale-free and
small-world. It draws `samples=5` graphs from each and ranks the models by
how far those graphs are from yours. The gaps it measures are the degree
distribution (Kolmogorov-Smirnov), clustering, mean path length,
assortativity, the largest component and modularity; lower is better. Models with a
likelihood also get an `aic`, which is reported but not scored. Clicking a
model's name draws one of its graphs in a new tab. Direction is
ignored, and it handles up to 2000 nodes.

```python
bestModel()                               # which random graph looks most like this one?
bestModel(["random", "same degrees", "blocks"], weights="degree")
```

`bestModel` also takes generator calls, which fits a model's settings by
trying them. Each call runs `samples=` times on a scratch graph, so your
graph is never replaced. It gets `seed=0, 1, ...` when the generator takes
a seed, and no layout. The calls are ranked with any built-in models you
list, by the same gaps. With `paramGrid`, the table has a column for each
setting:

```python
bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6], p=[0.01, 0.1, 0.3]), weights="clustering")
bestModel(["scale-free"] + paramGrid(makePowerlawCluster, n=34, m=[2, 3], p=[0, 0.5, 1]))
```

This is a search by simulation, not a likelihood fit, and it is only as good
as the statistics you weight. It costs `samples` generated graphs per
setting, so keep grids small, or set `each=` to stop a slow call. For
models with a likelihood, `kronFit`, `magFit`, `fitHollywood` and `ergm`
estimate the parameters directly.

![Four generators, each graph's largest component laid out with forceAtlas2Layout(), colored by degree (by block for the block model).](img/randomgraphs.png){width=85%}

To compare with a random network that has *the same degrees*, use the
configuration model: each node gets as many stubs (half-edges) as its
degree, and the stubs are paired at random. It keeps self-loops and repeated
edges unless `simple=true`. `makeExpectedDegree` joins each pair
independently with probability w_i w_j / Σw (the Chung–Lu model):

```python
makeSample("karate")
makeConfigurationModel(degree)            # the karate club's degrees, wired at random
averageClustering()                       # far below the real club's
makeConfigurationModel([3, 3, 2, 2, 1, 1], seed=2)
makeExpectedDegree([5, 4, 3, 2, 2, 1, 1, 1, 1])
makeFromGDF("sample.gdf")
```

Growth models record when each node and edge arrived in the field `born`,
so `revealUpTo(step)` can replay the growth with every node already in its
final place. `makePriceModel(n, c, a)` grows a citation network in which
papers cite in proportion to in-degree + a (Price's cumulative advantage;
the in-degrees follow a power law of exponent 2 + a/c), and
`makeBarabasiAlbertRandom` and `makeBarabasiAlbertAging` set `born` too.
`makeGrowingNetwork(n, m, gamma, a)` is the general version: each new node
links to m nodes chosen in proportion to (degree + a)^gamma. gamma = 1 gives
a power law, gamma < 1 a thinner tail, and gamma > 1 one dominant hub.
`extra=` adds edges between old nodes and `remove=` deletes random edges as
it grows; a removed edge keeps the step it went in `died`, and
`revealUpTo` hides it from then on. `makeCopyingModel(n, c, copy)` grows a
network by copying links from a random existing node (a power law without
preferential attachment). `makeBlockModel(sizes, p_in, p_out)` makes a
network with community structure, the node field `block` holding each
node's group:

```python
makePriceModel(500, c=3, a=1)
fitPowerLaw(indegree)                     # alpha near 2 + 1/3
revealUpTo(50)                            # the first 50 papers; a timer can step on
showAll()
makeGrowingNetwork(300, m=2, gamma=1.5)   # one hub gets a large share of every edge
makeBlockModel([30, 30, 30], 0.3, 0.02)
block >> color
modularity(block, resolution=1.5)        # resolution as in louvainClusters
makeFromGDF("sample.gdf")
```

**Exchangeable models** (Crane, *Probabilistic Foundations of Statistical
Network Analysis*, 2018). `makeHollywood(edges, alpha, theta)` grows a
network one interaction at a time: each end of a new edge is an old node in
proportion to degree - alpha, or a new one in proportion to theta + alpha
times the nodes so far. Edges are directed, repeats stay as parallel edges,
and the edge field `arrival` replays the sequence; the degrees get a power-law
tail with exponent 1 + alpha (0 <= alpha < 1; the finite-population
alpha < 0 isn't supported). `fitHollywood()` estimates alpha and theta from
the edges by maximum likelihood, and `fit.predictNew(m)` gives the expected
number of new nodes in the next m edges. `makeGraphon(n, W)` makes a
W-random graph: each node draws `latent_u` uniformly from (0, 1) and each
pair is tied with probability W(u, v), W a function, a k x k matrix (equal
blocks) or `"ranked"` (u v). `estimateGraphon(k)` estimates W back by sorting
the nodes by degree and taking block densities (Chan & Airoldi's
sort-and-smooth, simplified), storing `graphon_block`. Graphon models make
dense graphs, so use it on dense networks or for teaching:

```python
makeHollywood(2000, alpha=0.6, theta=2)
f = fitHollywood()                        # alpha near 0.6
f.predictNew(100)                         # new nodes expected in 100 more edges
makeGraphon(300, [[0.6, 0.1], [0.1, 0.2]])
estimateGraphon(k=2)                      # roughly the matrix back
makeFromGDF("sample.gdf")
```

## 7.7 Structure, mixing and comparing partitions

These commands return sets you can color, hide or show, or a single number:

```python
makeFromGDF("sample.gdf")                 # back to the sample graph
bridges().color = red                     # edges whose removal splits the graph
cutNodes().size = 30                      # nodes whose removal splits it
showOnly(spanningTree(maximum=True))      # the backbone of strongest ties
showAll()
sortBy(constraint)[:5]                    # brokers (structural holes)
assortativity(dept)                       # 1: ties stay in a department; 0: random
mixingMatrix(dept)                        # edges between each pair of departments
louvainClusters()
compareClusters(louvain_class, dept)   # do the communities match departments?
```

![bridges() in red and cutNodes() enlarged, on the sample graph's largest component.](img/structure.png){width=70%}

Some measures from the textbook literature (Newman, *Networks*, ch. 7):

```python
f = katzCentrality(alpha=0.05)            # x = alpha A x + beta; alpha < f.limit = 1/kappa1
kComponents(2)                            # bicomponents (k = 3: tricomponents), largest first
similarTo(v1, method="regular")           # similar neighbors, not shared ones
```

**Statistical models of ties (ERGM).** `ergm(formula)` fits an exponential
random graph model: how likely each tie is given the nodes' fields and the
rest of the network. The formula is written as in statnet's `ergm`, terms
joined with `+`: `edges`, `mutual`, `triangle`, `ttriple`, `ctriple`,
`kstar(k)`, `istar(k)`, `ostar(k)`, `gwesp(decay)`, `gwdegree(decay)`,
`gwidegree`, `gwodegree`, `degree(k)`, `isolates`, `nodematch(field)`,
`nodecov(field)`, `nodeicov`, `nodeocov`, `absdiff(field)` and
`nodefactor(field)`. `sender` and `receiver` give every node but the first
its own out-tie and in-tie effect, so `"edges + sender + receiver + mutual"`
is Holland & Leinhardt's p1 model (directed networks, up to 200 nodes;
coefficients `sender.<node>`, `receiver.<node>`). When no term depends on other ties the fit is an exact
logistic regression; otherwise it's by MCMC maximum likelihood
(`estimate="MPLE"` for the faster pseudo-likelihood). `ergmGOF(fit)`
compares networks simulated from the model with the real one on degrees,
shared partners and distances; `simulateERGM(fit)` replaces the edges with a
simulated network (`undo()` brings them back). `tergm(formation,
persistence, states)` fits a separable temporal ERGM to saved states: one
model for ties that form, one for ties that last. Written from the
published methods (Hunter & Handcock 2006; Snijders et al. 2006; Morris,
Handcock & Hunter 2008; Hummel, Hunter & Handcock 2012; Krivitsky &
Handcock 2014), up to 3000 nodes; estimates match statnet's on its test
networks.

```python
makeFromGDF("karate.gdf")
f = ergm("edges + nodematch(club) + gwesp(0.5)")
f.coef["nodematch.club"]                  # homophily once closure is allowed for
ergmGOF(f)                                # what the model misses
makeFromGDF("sample.gdf")                 # back to the sample graph
```

**Latent space models.** `latentSpace()` gives every node a position in an
unseen "social space" in which ties are likelier between nearby nodes:
logit P(tie) = α + β·x − distance (Hoff, Raftery and Handcock 2002). It
fits by maximum likelihood from a start that places nodes by their path
distances, stores the positions in `latent0`, `latent1`, ... and moves the
nodes there. It prints α, the log-likelihood, AIC and BIC, the AUC (how
well fitted chances separate ties from non-ties) and the likeliest absent
ties. `covariates=[office, seniority]` adds "same value" (text fields) or
"absolute difference" (numbers) terms. `groups=k` clusters the positions
into `latent_group`, a two-step stand-in for Handcock, Raftery and
Tantrum's (2007) clustered model. The standard errors hold the positions
fixed, so they are too small; there is no MCMC.

**Social relations model.** `socialRelations()` splits every ordered pair's
value y_ij (1/0 for a tie, or an edge weight with `weight=`) into a group
mean, a sender effect of i, a receiver effect of j and a part unique to the
pair (Kenny's social relations model, with the ANOVA estimators of Warner,
Kenny and Stoto 1979). It prints each part's variance and share of the
total, the generalized reciprocity correlation (do those who send much also
receive much?) and the dyadic one (is a pair's i→j matched by j→i beyond
those tendencies?), and stores `srm_sender` and `srm_receiver`. An absent
edge counts as 0, not as missing. `edges=(relation == "advice")` uses some
edges only; `covariates=[level]` first regresses the values on node fields
(sender, receiver and difference terms for numbers, "same" for text) and
decomposes what is left. A variance estimate slightly below zero means zero.
There are no standard errors.

**Missing ties of non-respondents.** In a survey network, people who never
answered still appear because others named them, but they look as if they
named nobody. `imputeTies()` fills in their outgoing ties (Huisman 2009;
Krause, Huisman and Snijders 2018). Mark them with `missing=[...]` or a false
`respondent` node field. `method="reconstruct"` (the default) assumes ties
are mutual: if j named i, it adds i→j. `"preferential"` sends ties to the
people named most. `"model"` fits a logistic model on the observed pairs
(reciprocity, the target's in-degree and any `covariates=`) and draws ties
by its probabilities. New edges carry `imputed = 1`, so `colorize(imputed)`
shows them and `remove(imputed > 0)` takes them out; `imputations=5` keeps
the ties drawn in at least half of five draws. Directed networks only.

**Roles and whole-graph comparison** (ported from the karateclub library).
Communities group nodes that are near each other; roles group nodes that play
the same part wherever they are: the hubs of different clusters, the bridges,
the leaves on the edge. `roleClusters(count)` groups nodes by their GraphWave
signature (Donnat et al. 2018: how heat placed on a node spreads over the
graph) into `role_class`; `roleEmbed(dims)` stores the signatures as
coordinates `role0`, `role1`, …; `similarTo(v, method="role")` ranks the nodes
most like `v`. `compareGraphs()` compares whole graphs by NetLSD (Tsitsulin et
al. 2018: how heat spreads at every time scale): the current graph against
saved states and against random graphs of the same size, nearest first. The
nearest random model hints at what kind of network it is. All three handle up
to 2000 nodes.

```python
roleClusters(4)
role_class >> color
similarTo(v1, method="role")              # same kind of position, anywhere
saveState("full")
compareGraphs("full")                     # how far the graph has moved since
compareGraphs()                           # random, same degrees, scale-free or small-world?
```

**Cohesive subgroups, hierarchy and positions** (as in UCINET). Cliques
are often too strict, so there are looser groups: `nCliques(n)` (everyone
within n steps; Alba 1973), `nClans(n)` (the same, using only paths inside
the group; Mokken 1979), `kPlexes(k)` (each member tied to all but k-1 of
the others; Seidman & Foster 1978) and `lambdaSets(k)` (no cut of fewer
than k edges separates them; Borgatti, Everett & Shirey 1990).
`simmelianTies()` marks ties inside reciprocated triangles (Krackhardt
1999) and `localBridges(k)` the ties with no other path shorter than k
(Granovetter's weak ties). `concor()` and `hierarchicalClusters()` find
positions of structurally equivalent nodes; `rege()` scores regular
equivalence (White & Reitz 1983), which `hierarchicalClusters("rege")`
groups. `showDendrogram()` draws the last tree and
`showMatrix(order="dendrogram")` the matrix in its order.

```python
nCliques(2)[:3]                           # the three largest 2-cliques
kPlexes(2, smallest=4)[:3]
lambdaSets(3)                             # also in the field lambda_class
simmelianTies().color = red
localBridges(4).width = 4                 # span in bridge_span
concor(splits=2)                          # 4 positions in concor_class
hierarchicalClusters("structural", "complete", 4)
showDendrogram()
showMatrix(order="dendrogram")
```

For directed networks, `krackhardt()` scores how far the graph is from a
pure hierarchy (an out-tree, edges from boss to subordinate) on
Krackhardt's (1994) connectedness, hierarchy, efficiency and
least-upper-boundedness; `transitivity(directed=true)` and `cyclicity()`
give the share of two-step paths closed forwards and backwards;
`reciprocity(method="dyad")` counts mutual pairs instead of returned
edges, `method="node"` scores each node and `by=field` each group.
`lineGraph()` and `transitiveClosure()` open new graphs (use() goes back).

```python
newGraph("org")
for boss, staff in [("ceo", "vp1"), ("ceo", "vp2"), ("vp1", "m1"), ("vp1", "m2"), ("vp2", "m3")]:
    addDirectedEdge(addNode(boss), addNode(staff))
krackhardt()                              # all four are 1 for an out-tree
addDirectedEdge(m3, ceo)
cyclicity(), reciprocity(method="dyad")
rege(vp1)                                 # vp2 is in the same kind of position
transitiveClosure()                       # who is over whom, directly or not
use("main")
```

Over time, `slidingWindow(year, width)` returns the edges whose time falls
in each window `width` wide (`start=` opens that one window as a graph,
repeated ties merged into one with their weights summed), and
`tieChange(a, b)` the ties formed, dissolved and kept between two saved
states or times:

```python
addEdgeField("year", INTEGER, 2000)
(freq > 100).year = 2001
w = slidingWindow(year, 1)
showOnly(w[1])
showAll()
ch = tieChange(2000, 2001, year, width=1)
ch["formed"].color = green
```

`katzCentrality` stores its result in `katz` and returns that field. With a
small `alpha` it ranks nodes almost by degree, and as `alpha` nears
`f.limit` almost by eigenvector centrality. `kComponents(k)` sets the field
`kcomponent_class` (a node in several k-components gets the largest).

Resilience and spreading: `robustness()` and `percolation()` chart the
largest connected piece as nodes fail or are attacked. `percolation` uses
the fast Newman–Ziff method, so it gives the whole curve in one pass, for
nodes or (with `bond=true`) edges. `spread(seeds, model=)` simulates an
outbreak with the models SI, SIR, SIS (no immunity), SIRS (immunity wanes
at rate `waning=`), SEIR (a latent stage, leaving at rate `sigma=`), cascade
or threshold. `duration=k` makes each infection last exactly k steps,
which makes SIR exactly bond percolation; each node's steps spent infected
end up in `infected_steps`. `influenceMax(k)` picks the k seeds that reach
the most nodes on average under the cascade or linear threshold model
(greedy, on reverse-reachable samples), and stores each node's own
expected reach in `influence`. For spread that has already happened, give
a node field with when each node took something up (a number or a date,
empty if never): `adoptionCurve(adopted)` shows adoptions and the hazard
per period, fits a Bass curve and tests whether exposure (the share of a
node's contacts who had adopted) predicts adopting next.
`adoptionThresholds(adopted)` stores each adopter's exposure when it
adopted (Valente's `threshold`) and sorts adopters into early or late and
low or high threshold (`adopter_type`). `adoptionInfluence(adopted,
window=3)` stores how closely a node's adoption followed its contacts'
(`susceptibility`) and was followed by theirs (`infectiousness`). `outbreaks()` repeats it many times:

```python
percolation()                             # random failure: share present against largest piece
percolation("degree")                     # attack: hubs removed first
spread([v1], model="SIS", beta=0.3, gamma=0.2, steps=50)
spread([v1], model="SEIR", sigma=0.3)
```

**Attacks and dismantling.** How many nodes must an attacker remove to
break a network into small pieces? `dismantle(method, target=0.1)` removes
nodes until no connected piece holds more than `target` of them, and says
how many that took. It doesn't change the graph: the order of removal goes
in the node field `attack_order` (`attack_order >> color`), and it returns
the nodes, their count and share, and the AUC (the area under the
largest-piece curve; lower means a faster break-up). The methods are
`"degree"`, `"betweenness"` and `"pagerank"` (ranked once); their
`"adaptive ..."` forms (ranked again as nodes go); `"ci"`, collective
influence (Morone and Makse 2015; `collectiveInfluence()` stores the
scores); `"corehd"` (the highest degree in the 2-core, then trees cut at
their centers; fast and among the best); `"random"` failures; or any node
field. `reinsert=true` then puts back the removed nodes the attack didn't
need, which lowers the count for every method. `bestAttack()` runs them
all and ranks them by AUC and count; it takes `paramGrid` like the other
best* commands.

`robustness(orders)` charts the whole curve for each order and prints the
robustness R (the mean largest-piece share over all removals; 0.5 at best)
and where the largest piece drops below half. `second=true` adds the
second-largest piece, which peaks where the network breaks apart;
`measure="efficiency"` charts global efficiency instead; `edges=true`
attacks links (by edge betweenness, at random, or by an edge field).

```python
dismantle("corehd", reinsert=true)        # how few nodes break it up
bestAttack()                              # compare the attacks
robustness(["random", "adaptive degree", "ci"], second=true)
robustness(["random", "betweenness"], edges=true)
```

`percolation(theory=true)` adds the curve message passing predicts
(dashed) and prints the critical point by Molloy–Reed (`<k>/(<k²>-<k>)`, for
random networks) and by the non-backtracking matrix (`1/λ`, better on real
ones). `percolation(core=3)` follows the 3-core instead of the largest piece
(k-core percolation collapses suddenly); `percolation(order="product",
bond=true)` is explosive percolation, where the giant piece arrives late and
all at once. `bootstrapPercolation(k)` charts how much ends up active when a
share of nodes starts active and any node with k active neighbors joins.

Cascades and hardening: `overloadCascade(seeds, alpha)` is the Motter–Lai
model of blackouts. Each node's load is its betweenness and it can carry
`1 + alpha` times that; the seeds fail, loads shift, and overloaded nodes
fail in turn. The field `failed` holds the step each node failed at.
`harden(swaps)` rewires the network, keeping every degree, so it survives a
hub attack better (Schneider et al. 2011): it prints R before and after,
and `undo()` takes it back.

```python
overloadCascade(1, alpha=0.2)             # fail the busiest node
failed >> color
harden(2000)                              # then robustness(["degree"]) again
```

**Communication between regions (brain networks).** `communication(measure)`
gives a *communication matrix*: for every pair of nodes, connected or
not, how well a signal could travel from one to the other under a model
(Seguin, Sporns and Zalesky 2023). The measures run from routing to
diffusion: `"spe"` (shortest path efficiency), `"spl"` and `"hops"`;
`"navigation"` (greedy routing toward the target's position in space,
`position=[x, y, z]` fields; it prints the share of pairs it reaches);
`"search"` (search information: the bits a random walker needs to stay on
the shortest path); `"transitivity"` (path transitivity); `"mfpt"` and
`"diffusion"` (random-walk passage times); and `"communicability"`
(every walk, short ones counting most). Path measures turn weights into
lengths: 1/weight by default, `length="log"`, or an edge field of
physical lengths. The result `m` has `m.row(v, name)` and `m.column(v,
name)` (one node's values into a node field), `m.at(a, b)`, `m.mean()`
and `m.show()` (or `showMatrix(matrix=m)`); `qapCorrelation` and
`qapRegression` take it as a relation. `readMatrix("fc.csv")` reads a
square table (e.g. functional connectivity) the same way, and
`bestCommunication(fc)` ranks the measures by how well they predict it
(`pairs="unconnected"` for pairs with no edge). `lesion(nodes)` compares
communication with and without some nodes and stores each survivor's
change in `lesion_effect`. Two brain-network staples go with them:
`moduleRoles(modules)` (Guimerà–Amaral `module_z`,
`module_participation` and `module_role`: provincial or connector hub,
connector, peripheral) and `smallWorld()` (clustering and path length
against degree-preserving random graphs, and σ).

```python
m = communication("search")               # bits needed to follow shortest paths
m.row(v1, "si_from_v1")                   # what v1 sends out
nav = communication("navigation", position=[x, y])
lesion([v1])                              # who loses most without v1?
louvainClusters()
moduleRoles(louvain_class)
smallWorld()
```

How sure is a ranking? `centralityRange(measure)` recomputes a computed
measure many times, each time with a random share of the edges dropped (as
if they had been missed when the data was collected). It adds the fields
`<measure>_low` and `<measure>_high` (the 5th and 95th percentiles) and
`<measure>_top` (the share of trials in which the node was in the top
`top`), and prints the current leaders with their ranges:

```python
centralityRange(betweenness)              # 50 trials, 10% of edges dropped, top 10
centralityRange(pagerank, drop=0.2, top=5)
betweenness_top >> color                 # 1 = a safe call, 0.5 = could be another
```

Some of a ranking holds for every index. Node v dominates u when every
neighbour of u (other than v) is also v's neighbour; degree, closeness,
betweenness, eigenvector and most other indices then never rank u above v
(Schoch and Brandes 2016). `dominance()` finds these pairs, stores
`dominates` and `dominated_by`, prints the share of pairs they order (all
of them only in threshold graphs) and returns the nodes nobody dominates.
`rankIntervals()` stores `rank_best`, `rank_worst` and `rank_expected`:
the range of ranks a node can take under any such index, and its average
rank over all rankings that respect the order (exact up to 16 nodes,
sampled above). Undirected networks only.

For a multiplex network (one set of nodes, several kinds of edge told apart
by an edge field), `layerStats(kind)` compares the layers. It prints each
layer's nodes, edges, mean degree and density, and for each pair of layers
the edge overlap (the share of linked pairs linked in both) and the degree
correlation (are hubs in one layer hubs in the other?). It adds the node
fields `participation` (Battiston et al.'s multiplex participation
coefficient: 0 when all of a node's edges are in one layer, 1 when they are
spread evenly over all of them) and `layercount`, and the edge field
`multiplexity` (in how many layers that pair is linked).
`expandLayers(kind)` then draws the layers as a stack:

```python
Edge.kind = ""                            # a text field for the kind of tie
g.edges.kind = lambda e: "inside" if e.node1.dept == e.node2.dept else "across"
layerStats(kind)
participation >> color
g.edges.width = multiplexity
```

For a signed network (an edge field of +1 and -1, or "+" and "-"),
`structuralBalance(sign)` tests whether every cycle has an even number of
negative edges. It returns `{"balanced": ..., "unbalanced": [triangles],
"frustrated": edges}` and puts the two camps of Harary's theorem in the node
field `camp`:

```python
Edge.sign = 1                             # friends within a department, rivals across
for e in g.edges:
    if e.node1.dept != e.node2.dept:
        e.sign = -1
r = structuralBalance(sign)
camp >> color
r["frustrated"].color = red               # edges that disagree with the camps
```

For a directed network, `bowTie()` sorts the nodes the way the Web was
first described: a strongly connected core, the nodes that reach it (in),
the nodes it reaches (out), tubes and tendrils, and the rest. It sets the
field `bowtie` and returns it, with the sizes in `.sizes`. For a heavy-tailed field,
`fitPowerLaw(degree)` estimates the exponent α of p(k) ∝ k^−α by maximum
likelihood, with its standard error. It picks k_min by the
Kolmogorov–Smirnov method unless you give `kmin=`, and it also takes a plain
list of numbers. `plotFrequency(..., fit=true)` draws the fit as a dashed
line:

```python
makeFromFile("polblogs-sample.gdf")
bowTie().sizes                            # {'core': 224, 'in': 89, 'out': 69, ...}
bowtie >> color
fitPowerLaw(degree)                       # {'alpha': ..., 'sigma': ..., 'kmin': ..., ...}
plotFrequency(degree, cumulative=true, log=true, fit=true)
makeFromGDF("sample.gdf")
```

`compareClusters` gives normalized mutual information by default (0 to 1);
`method="ami"` (corrected for chance), `"ari"` (adjusted Rand), `"rand"`,
`"vi"`, `"nvi"`, `"zrand"`, and for overlapping communities `"onmi"` and
`"omega"` are the alternatives (see section 7.1, Comparing results).

For directed graphs such as citations or dependencies, `ancestors(node)` and
`descendants(node)` follow the arrows, the `generation` field gives each node's
step in the hierarchy, `transitiveReduction()` returns the edges that longer
paths already imply (hide them to see the backbone), and `feedbackEdges()`
returns edges that close cycles.

**Two-mode (bipartite) networks.** Many networks join two kinds of things:
people and the events they attend, genes and diseases, plants and their
pollinators. These commands follow the survey by Pavlopoulos et al.
(*GigaScience*, 2018). Most take the node field that says which side each
node is on. `twoColor()` makes that field when the data doesn't have one.

```python
home = graphNames()[0]                    # the graph we're in, to come back to
newGraph("women"); makeSample("davis")   # the Southern Women, in a tab of their own
isBipartite()                             # true; otherwise it prints an odd cycle
twoColor()                                # side: 1 or 2 for each node
twoModeStats(side)                        # connectance, generality, nestedness, clustering...
nestedness(side, method="temperature", nulls=50)   # against 50 random networks
twoModeClusters(side)                     # LPAwb+ modules, by Barber's Q_B
twomode_class >> color
project(side, 1, backbone="hypergeometric")         # only the surprising links
use("women")
predictLinks(5, twoMode=side)             # missing links across the two sides
use(home)
```

- *Is it two-mode?* `isBipartite()`, `oddCycle()` (the proof when it
  isn't), `twoColor()`. `bipartivity()` says how close a network is to
  two-mode. It uses Estrada's spectral β by default, or `"frustration"`
  (Holme) or `"szeged"`. `bipartize()` finds nodes to remove (or edges,
  `bipartize(edges=true)`) so that the rest is two-mode.
- *Measures.* `twoModeStats(kind)` covers the ecological indices
  (connectance, link density, generality, vulnerability, web asymmetry,
  niche overlap), the Latapy and Robins–Alexander clustering coefficients,
  NODF and spectral radius. With `weight=` it adds interaction diversity,
  evenness and H2'. `twoModeCentrality(kind, measure)` stores degree,
  closeness, betweenness or clustering, normalized for each side.
  `biRank(kind)` ranks both sides together (He et al. 2017): a node ranks
  high when its partners do, with each tie divided by the square root of
  both ends' degrees so busy nodes don't win on activity alone;
  `query=` personalises it to some nodes. `simRank(v1)` scores how alike
  every node is to v1 (Jeh and Widom 2002: alike when their neighbours are
  alike; in-neighbours in a directed graph), in `simrank`; `simRank()`
  lists the most alike pairs. It keeps every pair, so it stops at 5,000
  nodes.
- *Nestedness.* `nestedness(kind, method=)` gives NODF, WNODF
  (`weight=`), temperature or spectral radius. `nulls=` compares the value
  with random networks that keep every node's number of partners.
- *Projections.* `project(kind, side, backbone=)` keeps only the links
  that are more than chance: `"hypergeometric"`, `"fdsm"` (exact degrees)
  or `"sdsm"` (degrees on average). `internalLinks(kind, side)` marks the
  links the projection doesn't need. For animals seen in groups,
  `method="hwi"` (half-weight) or `"sri"` (simple ratio) gives the usual
  association indices, and `backbone="fdsm"` is the data-stream
  permutation test.
- *Citations.* `cocitation()` and `bibliographicCoupling()` open a new
  graph linking papers cited together, or citing the same work
  (`method="salton"` normalizes the counts).
- *Communities.* `twoModeClusters(kind)` uses LPAwb+, or `"brim"`.
  `modularity(field, twoMode=kind)` gives Barber's Q_B. `bicluster(kind, k)`
  groups both sides into k blocks (spectral co-clustering);
  `showMatrix(order=bicluster_class)` shows them.
- *Links, matchings and control.* `predictLinks(twoMode=kind)` scores only
  pairs across the sides, by paths of length 3 (`"l3"`) or `"sinh"`.
  `maxMatching(kind)` gives the largest matching, `stableMatching(kind)` the
  stable marriage (Gale–Shapley). `driverNodes()` finds the nodes that
  steer the network (structural controllability).
- *Bicliques and cycles.* `maxBiclique(kind)` finds the largest set of
  nodes linked all-to-all, or `by="edges"` for the most links.
  `powerGraph()` compresses the network into bicliques, stars and cliques.
  `girth()` and `cycleCounts(6)` give the shortest cycle and the cycles of
  each length.
- *Butterflies and bitriangles.* `butterflies(kind)` counts the two-mode
  network's butterflies (two nodes on one side both linked to the same two
  on the other, the smallest two-mode cycle) and stores each node's and
  edge's count in `butterfly_count`, so you can size or color by it.
  `bitriangles(kind)` counts six-cycles, three nodes from each side, the
  two-mode analog of a triangle. Both are quick on large networks; without
  `kind` they two-color the graph themselves.
- *Failure and ranking.* `percolation(bond=true, alpha=1)` makes the links
  between hubs fail first. `rankFromPreferences(prefs)` ranks nodes from
  pairs (better, worse), smoothed along the network's links.

**Statistical tests (as in UCINET).** Ties are not independent observations:
two ties of the same busy node, or two nodes in the same tight group, carry
much of the same information, so the usual formulas for p-values are too
confident. These commands get their p-values by permutation instead. They
shuffle node labels or values many times (`permutations=1000`; `seed=` makes
the result repeatable) and ask how often chance alone does as well as the
data. Each prints its result and returns it with the null mean, the 95% range
of the shuffled values and p.

A *relation* is a value for every pair of nodes: `"edges"` (the ties), an
edge field such as `freq`, the name of another graph of the session (nodes
matched by name), or a node field made dyadic: `(dept, "same")`,
`(age, "difference")`, `(age, "sender")`, `(age, "receiver")`.

```python
qapCorrelation(freq, (dept, "same"), permutations=200)     # QAP: Krackhardt 1988
qapRegression("edges", [freq, (dept, "same")], permutations=100)
qapRegression("edges", [(dept, "same")], logistic=true, permutations=100)
permutationTest("eiIndex", dept, permutations=200)         # or "assortativity", "modularity"
addNodeField("site", VARCHAR, "north")
(dept == "dept9").site = "south"
nodeTTest(betweenness, site, permutations=200)
nodeAnova(degree, dept, permutations=200)
nodeRegression(betweenness, [degree], permutations=200)
autocorrelation(degree, permutations=200)                  # Moran's I and Geary's C
joinCounts(dept, permutations=100)                         # observed vs expected ties per pair of values
blockDensity(dept, permutations=200)
```

- *QAP.* `qapCorrelation(x, y)` correlates two relations and relabels the
  nodes of one at random, which keeps each relation's structure intact
  (Krackhardt 1988). `qapRegression(y, [x1, x2])` (MR-QAP) gives
  coefficients, standardized coefficients, R² and p-values. By default it
  uses Dekker, Krackhardt and Snijders' double semi-partialling (2007), which
  holds up when predictors are correlated. `method="y"` permutes y instead.
  `logistic=true` fits 0/1 ties and gives odds ratios.
- *Existing measures.* `permutationTest(measure, field)` tests `eiIndex`,
  `assortativity` or `modularity` of a grouping against the same values
  shuffled among the nodes.
- *Whole-network statistics (CUG tests).* `cugTest(measure)` compares a
  statistic (transitivity, clustering, reciprocity, centralization, path
  length, E-I index with `field=`, or a function of a networkx graph) with
  random networks of the same density and of the same degrees.
- *Node-level tests.* `nodeTTest(y, group)` compares two groups' means,
  `nodeAnova(y, group)` several groups (F and r²), and
  `nodeRegression(y, [x1, ...])` regresses a node field on others. The
  p-values come from shuffling y among the nodes.
- *Network autocorrelation.* `autocorrelation(field)` gives Moran's I (above
  −1/(n−1) when tied nodes are alike) and Geary's C (below 1 when they are
  alike). `joinCounts(field)` is `mixingMatrix(field)` with the counts expected
  by chance, their ratio and a p-value for each pair of values.
  `networkRegression(y, [x1, ...])` goes further: it regresses a node field
  on others plus the average of each node's neighbours' values (a network
  autocorrelation model, fitted by maximum likelihood). rho says how
  strongly a value leans towards the neighbours'; `model="error"` lets the
  unexplained parts be shared along ties instead (lambda). It tests both
  against ordinary regression. A large rho means tied nodes resemble each
  other; it can't tell influence from people choosing similar partners.
- *Density by groups.* `blockDensity(field)` prints the density of ties within
  and between groups, beside the whole network's density, and tests whether
  ties stay within groups more than chance allows.

**Measures and analyses from ORA.** CMU CASOS's ORA adds measures for
organizations and for change. These are written from ORA's published
definitions. The ones that need ORA's agent, task, knowledge and resource
node classes are under *Organization design* below.

```python
opinionInfluence(degree, 0.8)                # Friedkin-Johnsen: degree_settled
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])   # CUSUM: the first change and every flagged point
kCloseness(2)                                # closeness counting only nodes within 2 steps
immediateImpact(highest(betweenness, 3))     # network measures before and after removing them
immediateImpact(3, trials=20)                # the same for 3 random nodes, averaged
fitDistribution(degree)                      # power law vs lognormal vs exponential
ksTest(degree, dept == "dept1", nodes=dept == "dept0")
highest(radiality, 5)                        # also integration, is_interlocker, is_radial
modularityVitality(dept)                     # vitality: + hubs, - bridges
boundarySpanners(dept)
superFriends()
oraStats()                                   # span of control, average and minimum speed
home = graphNames()[0]
newGraph("women2"); makeSample("davis")
correspondenceAnalysis(bipartite, layout=true)   # ca1, ca2 for women and events
use(home)
```

- *Influence.* `opinionInfluence(opinion, susceptibility)` runs Friedkin
  and Johnsen's model: each round a node mixes the average of the nodes it
  listens to (`mode="in"`, `"out"` or `"both"`; `weight=`) with its own
  starting opinion, `x = A W x + (1 − A) x0`. A susceptibility of 0 keeps
  the start and 1 gives plain averaging. It may be a node field. The
  settled opinions go in `opinion_settled`; `steps=10` runs ten rounds and
  plots them.
- *Change over time.* `changePoints(series)` takes a list of numbers, of
  (x, y) pairs, or a table such as `statsOverTime(year, show=false)` with a
  column: `changePoints(t, "density")`. It measures the mean and spread of
  the first values (`baseline=`) and flags later ones by CUSUM (`k=`, `h=`;
  small, lasting shifts) or `method="shewhart"` (single jumps beyond `h`
  standard deviations).
- *Correspondence analysis.* `correspondenceAnalysis(side)` maps both
  sides of a two-mode network together. Rows and columns that share ties
  sit close. It stores `ca1` and `ca2`; `layout=true` draws them.
- *Local closeness.* `kCloseness(k)` is closeness within k steps,
  (r / (n − 1)) × (r / total distance) for the r nodes in reach. It takes
  `mode=` as `reachCentrality` does.
- *Immediate impact.* `immediateImpact(nodes)` removes the nodes from a copy,
  never from your graph, and tables density, components, largest share,
  average distance, diameter, clustering and degree and betweenness
  centralization before and after. A number removes random nodes
  `trials=` times. `perNode=true` stores each node's change in degree and
  betweenness.
- *Distributions.* `fitDistribution(field)` fits a power law, a lognormal
  and an exponential above the `xmin` that `fitPowerLaw` chooses. It
  compares them by Vuong's likelihood-ratio test (Clauset, Shalizi and
  Newman 2009). `ksTest(field, other)` is the two-sample
  Kolmogorov–Smirnov test against another graph (by name), a set of nodes
  or a list of numbers.
- *Small measures.* `radiality` and `integration` (Valente and Foreman
  1998) are computed fields. So are `is_interlocker` and `is_radial`: nodes in
  more, or fewer, triangles than the mean by one standard deviation.
  `modularityVitality(group)` is the drop in modularity when each node
  goes. ORA calls the positive ones hubs and the negative ones bridges.
  `boundarySpanners(group)` finds nodes that are their group's only tie to
  another group. `superFriends(min, weight=)` counts strong two-way ties.
  `oraStats(level)` gives span of control, average and minimum speed,
  network levels, and the shares of reciprocal, pooled, sequential and skip
  links; with a hierarchy level field, also the share of lateral links.

**Meta-networks (as in ORA).** ORA studies an organization as one network of
several kinds of node: agents (people), organizations, knowledge, resources,
tasks, events, locations and beliefs. Who knows whom, who does which task and
which task needs what knowledge are then blocks of the same network. In
GUESS a meta-network is an ordinary graph with a node field, `nodeclass` by
default, giving each node's class. Any values will do; ORA's names get
ORA's look. A tie's type follows from its two ends' classes. An edge field
`relation`, if you add one, tells apart several networks between the same
classes (advice and friendship among agents, say).

```python
home = graphNames()[0]
newGraph("org"); makeSample("org")       # 12 agents, 6 tasks, 8 knowledge, 5 resources
metaNetwork()                            # classes; ties and density of each pair of classes
metaStyle()                              # a color and shape per class, with a legend
metaLayout()                             # one band per class
M, agents, tasks = metaMatrix("agent", "task")
print(M.sum(axis=1))                     # tasks per agent
composeNetworks("agent", "task", "knowledge")    # the knowledge each agent's tasks need
composeNetworks("agent", "task", "agent", tab=true)   # agents who share tasks, in a new graph
use(home)
```

- *Declaring it.* `metaNetwork(field)` names the class field. GUESS
  remembers it, and saves it with the session, for the other commands. It
  prints and returns the classes with their node counts and, for each pair
  of classes (and relation), the number of ties and the density.
- *Blocks.* `metaMatrix(rows, cols)` returns the ties between two classes as
  a numpy matrix, with the row and column nodes. Undirected ties count both
  ways; directed ones go from the row's node to the column's. Repeated ties
  add up, or `weight=` adds an edge field. `relation=` keeps one relation.
- *Composition.* `composeNetworks(a, b, c)` multiplies the a × b block by the b × c
  block, as ORA's matrix algebra does. Each nonzero product becomes an edge
  with relation `"derived:a-b-c"` whose weight counts the b nodes linking
  the pair (`weight="binary"` makes it 1). Running it again replaces the
  derived ties, `undo()` removes them, and the blocks of later commands
  leave them out unless you ask for that relation. `tab=true` puts the a and
  c nodes with their derived ties in a new graph.
- *Adding data.* `addTwoMode("skills.csv", "person", "skill",
  classes=("agent", "knowledge"))` adds a table with one row per tie to the
  current graph. A value joins the existing node of that class with that
  label or name; others become new nodes. `weight=` names a numeric column
  and `relation=` labels the ties. (`makeFromTwoMode` instead starts a new
  graph.)

**Organization design (as in ORA).** On a meta-network, ORA's organization
measures ask whether people have what their tasks need, who is overloaded and
who is a single point of failure. They follow the formulas in CASOS's
technical reports (Carley and Reminga 2004; the ORA User's Guides of 2013 and
2020); each command's help gives them. Every command takes the class names,
`agent="agent"`, `task=`, `knowledge=` and `resource=`, so your own class
values work too, and `relation=` to use one relation's ties.

```python
home = graphNames()[0]
newGraph("org2"); makeSample("org")
congruence()                 # needs, waste, strict, communication, social-technical
workload()                   # workload, cognitive_demand, personnel_cost, ...
exclusivity()                # knowledge_exclusivity, knowledge_access, ...
taskCompletion()             # completion, negotiation, under-supply
situationAwareness()         # awareness field; dyad matrix
potentialErrors()            # unlinked pairs who share tasks or knowledge
saveState("before")
removeNode(Gus)
keyEntities(3, compare="before")   # top nodes per class, and what changed
use(home)
```

- *Congruence.* `congruence()` stores, on agents and on tasks,
  `knowledge_needs` (the share of needed knowledge that is missing),
  `knowledge_waste` (the share held but not needed) and the resource
  versions. On agents it also stores `communication` and
  `individual_congruence` and `weighted_congruence`: how many of an agent's
  coordination needs a tie meets. It returns the organization's needs and
  waste, strict knowledge and resource congruence (1 when knowledge reaches
  tasks exactly where it is needed), communication congruence and
  social-technical congruence.
- *Workload.* `workload()` stores each agent's actual and potential
  workload (knowledge, resource and both), its `cognitive_demand` (ORA's
  emergent-leader score: the average of up to ten terms covering contacts,
  tasks, co-workers, knowledge, resources, negotiation and task dependencies)
  and its `personnel_cost`.
- *Single points of failure.* `exclusivity()` stores
  `knowledge_exclusivity`, `resource_exclusivity` and `task_exclusivity`.
  Each item adds exp(1 − its holders), so an item nobody else has counts 1.
  It also stores the access index, `knowledge_access` and
  `resource_access`: 1 for a sole holder with a single contact, and for that
  contact.
- *Getting work done.* `taskCompletion()` returns the share of tasks whose
  agents have all the knowledge (resources) needed, the overall mean, the
  share that must negotiate, and the missing items per task.
- *Awareness and errors.* `situationAwareness()` is Graham's shared
  situation awareness, with optional `proximity=` and `similarity=`
  relations among agents and weights `alpha=` to `mu=` (1 by default).
  `potentialErrors(similarity=0.5)` lists unlinked agent pairs who share a
  task or whose knowledge overlaps.
- *Key entities.* `keyEntities(count)` prints, for each class, the top nodes
  by the measures that matter for it. For agents that is degree,
  betweenness, eigenvector, cognitive demand, workload and exclusivity. For
  knowledge and resources it is holders, tasks needing it, sole holder and
  shortfall. For tasks it is agents, needs and precedence. A `+` marks values
  more than one standard deviation above the class mean. `compare=` a saved
  state also shows each value's change since then.
- Not included: echo chamberness, whose published formula is incomplete.

**Methods from Pajek.** Several of Pajek's analyses, written from their papers:

- `brokerage(field)`: Gould and Fernandez's brokerage roles. For each path
  a → b → c with no tie a → c, the groups of a, b and c make b a
  *coordinator*, *itinerant*, *representative*, *gatekeeper* or *liaison*.
  The counts go into node fields; directed or not.
- `eiIndex(field)`: Krackhardt's E-I index, from −1 (all ties inside
  groups) to +1 (all across), overall, per group and per node (`ei`).
- `segregationIndex(field)`: Freeman's segregation index for the network,
  Coleman's homophily index per group, and Echenique and Fryer's spectral
  segregation index per node (`ssi`).
- `islands(weight)`: the islands of a valued network (Zaveršnik and
  Batagelj): connected groups whose internal ties are all stronger than any
  tie leaving them. Give an edge field for line islands, a node field for
  vertex islands; `smallest=`, `largest=`.
- `pathfinder(weight)`: the Pathfinder network (PFNET), the backbone used for
  co-citation and co-word maps. An edge stays only if no path joins its ends
  more closely; `r=` and `q=` as in Pajek.
- `bestBackbone(weight=)`: tries several backbones and ranks them by what
  they keep. The methods are the disparity filter, a noise-corrected score,
  the heaviest edges, each edge's rank at its ends, quadrilateral
  embeddedness, a maximum spanning tree and Pathfinder. The ranked methods
  keep the top `keep=0.2` share of the edges. The measures are the share
  of edges kept (lower), and the share of weight, nodes, the largest
  component, node-strength order and Louvain communities kept (higher).
  Each backbone is kept as the edge field `backbone_<method>`, and the
  winner's edges are shown (`showAll()` brings the rest back).
- `generalizedCore(method, mode)`: k-cores by degree, sum of weights or
  strongest tie, counting in-, out- or all ties. `twoModeCore(kind, k1, k2)`
  is the (k1, k2)-core of a two-mode network.
- `mainPath(weights=, method=, routes=)`: the main path by SPC, SPLC or
  SPNP; the local key-route path (several with `routes=`) or the global one.
- `blockmodel(count, model)`: generalized blockmodeling (Doreian, Batagelj
  and Ferligoj 2005). It splits the nodes so that the ties between each
  pair of clusters fit an ideal block type, and reports the error: how many
  ties would have to change for a perfect fit. `model="structural"` (null or
  complete blocks), `"regular"` (null or regular), or your own model as a
  count × count list of allowed types per block, as in Pajek's model files:
  `nul`, `com`, `reg`, `rre`, `cre`, `rdo`, `cdo`, `den`, `dnc` (don't care).
  Unlike `blockModelClusters`, which groups similar profiles, it fits the
  model you give and says how well. Regular models have many local optima:
  use more `restarts=`.
- `signedClusters(count)`: divides a signed network (an edge field `sign`)
  into groups with as few negative ties inside and positive ties between as
  possible (Doreian and Mrvar); `structuralBalance()` is the two-camp case.

```python
brokerage(dept)                           # who brokers between departments, and how
eiIndex(dept)
islands(freq, smallest=3, largest=20)     # tightly knit groups by e-mail frequency
showOnly(pathfinder(freq))                # the backbone of strongest links
showAll()
generalizedCore("sum", weight=freq)       # cores by total frequency
cp = blockmodel(model=[["com", "dnc"], ["dnc", "nul"]], restarts=3, name="core")
cp                                        # a dense core and its periphery, with the error
```

**Methods from SNAP.** From the Stanford Network Analysis Platform (SNAP,
Leskovec et al.; BSD license), ported to Python:

- `localCommunity(seeds)`: the best-separated group around one or more
  nodes, without clustering the whole graph. A random walk that keeps
  returning to the seeds ranks nearby nodes, and the size with the lowest
  conductance (the share of the group's ties that leave it) is kept; the
  chart shows conductance at every size. `motif="triangle"` keeps triangles
  together instead of edges.
- `motifCensus(size=3 to 6)`: counts every connected pattern of three to six
  nodes (directed: three or four) and compares it with degree-preserving
  rewirings (z-scores). Pointing at a count highlights the nodes in those
  patterns. `showMotifs(size)` draws the same census as a grid in a new tab
  (`panel=true`: as tiles in a gallery instead):
  every possible pattern as a small graph, labeled with its count (and its
  z-score and color with `trials=`), in a fixed order so grids of different
  networks line up.
- `graphletOrbits()`: how often each node sits in each of the 15 positions
  (orbits) of the connected shapes with 2–4 nodes (edge, path, triangle,
  star, square, paw, diamond, 4-clique; Pržulj's numbering), in the fields
  `orbit0` to `orbit14`. `graphletSimilar(v1)` ranks the nodes whose counts
  are most like v1's (wired alike, even far apart), in `gdv_similarity`.
  `graphletAgreement("other")` scores from 0 to 1 how alike this graph's
  and another open graph's orbit distributions are.
- `typedMotifs(dept)`: triangles and open paths counted by the values of a
  field on their nodes: how many triangles lie inside one department, how
  many paths run A–B–A, and so on, against the field's values shuffled among
  the nodes (`trials=20`). A large z marks homophily, or its opposite, at the
  level of triangles and paths rather than single links. `panel=true` draws
  the patterns in a gallery, nodes colored by value.
- `cliqueCensus()`: how many cliques there are of each size, 3 and up
  (every clique, not just the largest ones `largestCliques()` finds);
  `perNode=true` also stores each node's counts in `cliques3`, `cliques4`, ...
- `structures()`: a summary of the network as a short list of familiar
  shapes: cliques and near cliques, stars, chains, and bipartite cores (VoG,
  Koutra et al.). A shape is kept only if naming it, and listing the edges it
  gets wrong, takes fewer bits than leaving its edges as noise. Each node's
  first shape goes in `structure`; `panel=true` draws the shapes in a
  gallery and `collapse=true` folds each into one node. Small or dense
  networks often have none worth naming, and it says so.
- `snapGroups(dept, k)`: starts from the groups of a field and splits them
  until the members of each group link to the same other groups (k-SNAP,
  Tian et al.). The table shows, for each group, the share of its members
  linked to each other group; `collapseBy(snap_class)` draws the summary.
- `supergraph()`: supernodes, superedges and corrections that rebuild the
  network exactly, found by merging nodes two steps apart while the total
  shrinks (Navlakha et al.). It prints how much smaller the summary is;
  `lossless=false` drops the corrections and reports how many pairs the
  summary then gets wrong. Each node's supernode goes in `supernode`.
- `keyPlayers(k, goal=)`: the k nodes that together reach the most others
  (`"reach"`), whose removal breaks the network up most (`"fragment"`), or
  that are closest to everyone (`"closeness"`) (Borgatti's key player problem).
- `rolxRoles()`: soft, explained structural roles (RolX). Each node's main
  role is in `rolx`, its share of each role in `rolx0`, `rolx1`, …, and each
  role is described by the counts where its members stand out ("high
  degree, low clustering"). `roleClusters` groups by GraphWave signatures
  instead, with no explanation.
- `statsOverTime(field)`: nodes, edges, density, giant component, effective
  diameter and clustering as the network grows along a time field (or over
  saved states), with the densification exponent. `hopPlot()` and
  `effectiveDiameter()` measure how quickly the network is reached in hops.
- `temporalMotifs(time, delta)`: the 36 patterns of three time-stamped events
  among two or three nodes within `delta` (Paranjape et al.): ping-pongs,
  cycles, stars. `trackCommunities(field)` follows a clustering across saved
  states: births, deaths, merges and splits, with a stable id in
  `community_track`.
- `temporalReach(source, time)`: whom a node can reach through contacts in
  time order (a meets b, then b meets c later), with each node's earliest
  `arrival` and `reached_by`; `start=`, `end=` (a time, or a length such as
  `"1d"`) and `direction=`. `temporalPath(a, b, time)` gives the edges of
  the earliest journey. `temporalCentrality(time)` stores every node's
  `temporal_reach`, `temporal_closeness` and `temporal_betweenness`, and
  compares the reach with static paths over the same contacts.
- `makeForestFire(n)`: the forest fire model of growing networks;
  `sampleGraph(n, method=)` opens a sample of a large graph in a new tab
  (forest fire, random walk, nodes, edges, and the survey schemes
  `"snowball"`, `"ego"` and `"traceroute"`, which show how the way a network
  is sampled shapes what it seems to be, after Crane 2018, ch. 3);
  `densification(year)` fits edges ~ nodes^a as a timestamped network grows
  (a = 1: constant mean degree, a > 1: densifying, a = 2: dense);
  `inferNetwork(cascades)` infers who infected whom from infection times
  alone (NetInf, or `model="netrate"` for transmission rates), in a new tab.
- `kronFit()` and `magFit()` fit a Kronecker graph or a Multiplicative
  Attribute Graph to the network and compare a generated copy with it;
  `makeKronecker(fit)` and `makeMAG(fit)` generate from a fit or from
  parameters you give.
- `bigclamClusters()`: overlapping communities with a strength of
  membership for every node in every community (BigCLAM), stored as
  `bigclam_classes` for `showOverlaps` and as strengths `bigclam0`, `bigclam1`, ….
  `cesnaClusters(fields)` also learns from node fields and names each
  community by the values that characterize it; `codaClusters()` finds
  directed communities and says whether each is cohesive or a group of
  senders aimed at a group of receivers. Leave out `count` to choose it by
  cross-validation (slower).
- `motifClusters(motif, count)`: spectral clustering that cuts as few motifs
  as possible: `"triangle"`, directed `"M1"`–`"M13"` (`"M5"` is the
  feed-forward loop) or `"bifan"` (Benson, Gleich and Leskovec). `ncpPlot()`
  plots the best conductance at every community size: whether the network
  has real communities, and how big.
- `cascadesFromEvents(events, window)`: chains events at neighboring nodes
  within `window` into cascades, with a table of their sizes, depths and
  durations; `.times` feeds `inferNetwork`. `fitEpidemic(cases)` fits a
  well-mixed SIR or SEIR model to daily counts and reports R0 (give
  `population=` for case lists).
- `relationalEvents(time)`: a relational event model (Butts 2008) of
  timestamped events such as emails or calls, given as edges with a time
  field, a list of (sender, receiver, time) or a CSV file. Each event is one
  choice among all ordered pairs of active nodes, and the fitted terms say
  what made this pair likelier, from what happened strictly before:
  `inertia` (i wrote to j before), `reciprocity` (j wrote to i),
  `senderOut`, `receiverIn`, `transitivity` (i wrote to someone who wrote to
  j), and `covariates=` node fields. exp(coef) multiplies a pair's rate;
  `stats=` picks terms. With `controls=k`, or automatically on big logs,
  each event is compared with k sampled pairs instead (case-control
  sampling): similar estimates, wider errors. Past events count equally,
  with no decay.
- `sharedItemGroups(field, members, items)`: groups of members who all share
  the same items (accounts on the same phones and addresses), the maximal
  complete two-mode cores (trawling). `signedTriads()` counts the triangles
  of a signed network against chance (balance theory), or with
  `test="status"` asks whether positive links point up a hierarchy.
- More generators: `makeRMat`, `makeGeoPrefAttach`, `makeRandomBipartite`,
  `makeHierarchical` (the Ravasz-Barabási network, whose clustering falls as
  1/degree) and `makeRandomRegular`.

```python
localCommunity(v73)                       # v73's group: marks the field local
motifCensus(size=4, trials=5)             # diamonds and cliques far above chance
keyPlayers(5, goal="fragment")            # five people whose loss splits the network most
r = rolxRoles()
r.explain                                 # what each role stands for
effectiveDiameter()
bigclamClusters(count=12)
showOverlaps(bigclam_classes)
motifClusters("triangle", count=4)
```

```python
kf = kronFit()                            # a 2x2 initiator for the sample graph
makeKronecker(kf, isolates=false)         # a Kronecker graph like it
makeForestFire(300)
statsOverTime(born, steps=6)              # densification as the fire spreads
makeFromGDF("sample.gdf")                 # back to the sample graph
```

**Methods for text and random walks.** From Mihalcea and Radev,
*Graph-Based Natural Language Processing and Information Retrieval* (2011):

- `makeFromSentences(file)`: one node per sentence (`text`, `position`,
  `words`), linked when sentences share words. The weight is TextRank's
  overlap (the default) or LexRank's tf-idf cosine (`method="lexrank"`).
  The sentences with the highest `pagerank` summarize the text;
  `personalizedPagerank` of the sentences on a topic focuses the summary.
- `harmonicScores(positive, negative)`: holds the positive nodes at 1 and
  the negative ones at 0, and gives every other node the weighted average
  of its neighbors: the chance that a random walk from it reaches a positive
  node first (Zhu, Ghahramani and Lafferty 2003). Seed words give every
  word a sentiment; two characters, every word a side. Stored in `hscore`.
- `walkDistance(v)`: the commute time (expected steps there and back) from
  v to every node, or `method="resistance"`, the effective resistance with
  each edge as a resistor of 1/weight. It counts every route, not just
  the shortest. Up to 5,000 connected nodes.

```{.python .norun}
makeFromSentences("story.txt")
for n in sorted(highest(pagerank, 5), key=lambda n: n.position): print(n.text)
makeFromText("story.txt", by="sentence")
harmonicScores(holmes, adler)             # which words lean to which character
walkDistance(photograph)
```

**Networks estimated from measurements.** Two methods build a network
from a table of numbers, not a list of ties:

- `makeFromPartialCorrelations(file)`: the "psychological network" of
  questionnaire items or symptoms (one column each, one row per person).
  Two items are linked when they are still correlated after every other
  item is held fixed. The graphical lasso sets small partial correlations
  to zero, and the extended BIC picks how many to keep (`gamma=0.5`; lower
  keeps more), as R's qgraph does. Edges get `pcor` (signed) and `weight`
  (its size); nodes get `strength` and `expected_influence` (negative edges
  subtract). `correlation="spearman"` suits short answer scales.
  `networkStability()` refits on resampled people. It gives every edge a
  95% interval (`low`, `high`) and gives strength and expected influence a
  CS coefficient: the share of people you can drop and still get the same
  centralities. Above 0.5 is stable; below 0.25, don't interpret the
  centralities (Epskamp, Borsboom and Fried 2018). `differenceTest(a, b)`
  then tests whether two nodes' strengths (or two edges) really differ,
  and `netSimulator()` estimates how many people the network needs.
  `nodePredictability()` stores how much of each item its neighbours
  explain (Haslbeck and Fried 2017): R² for numeric items, and for yes/no
  items under `"ising"` or `"mgm"` the accuracy gained over always
  guessing the commoner answer (nCC). It is measured on the data the
  network was fitted to, so it is a little optimistic.
  Other estimators: `correlation="polychoric"` or `"auto"` (qgraph's
  `cor_auto`) for answers on short scales; `threshold=true` and
  `refit=true` as in EBICglasso; `method="ggmModSelect"` (better with
  many people); `method="ising"` for yes/no items (`binarize=k` makes
  answers above k a yes); `method="mgm"` for a mix of yes/no and
  numeric columns. `bridgeCentrality(group)` finds the nodes that tie
  groups together, in this or any network.
- `makeFromCoexpression(file)`: gene co-expression modules as WGCNA finds
  them (one row per gene, one column per sample). Correlations are raised
  to the power that makes connectivity roughly scale-free. Genes are
  clustered by topological overlap (shared strong partners), and modules
  whose eigengenes (main up-and-down pattern) agree are merged. Nodes get
  `module` (-1 = in none) and `kME` (how closely a gene follows its
  module: hubs are near 1). `eigengenes()` returns each module's pattern,
  and `eigengenes({"trait": [...]})` correlates each module with sample
  traits.

```{.python .norun}
makeFromPartialCorrelations("phq9.csv", correlation="spearman")
networkStability()                        # edge intervals and CS coefficients
differenceTest(depressed, failure)        # is one really more central?
makeFromCoexpression("expression.csv")
eigengenes({"minutes": [0, 7, 14, 21]})   # one value per sample
```

**Methods from Tulip.** Ideas from the Tulip graph system, written from the
published papers:

- Layouts: `pivotMDSLayout()` (fast scaling for big graphs, Brandes and
  Pich 2006), `tutteLayout()` (an outer cycle on a circle, every other node
  at the average of its neighbors), `forbidLayout()` (removes overlaps but
  keeps the layout's shape, Giovannangeli et al. 2022),
  `polyominoLayout()` (packs components tightly, small ones into the gaps
  of big ones), `treemapLayout(size=field)` (nested rectangles; it changes
  node shapes and sizes, so undo to get them back) and `bubbleTreeLayout()`
  (each subtree in a bubble around its root).
- Tidying: `alignNodes("left")` (also right, center, top, bottom, middle)
  and `distributeNodes("x")` work on the selected nodes, or all of them.
- Tests: `isPlanar()`, `isOuterplanar()`, `isTree()`, `isAcyclic()`,
  `isSimple()`, `isConnected()`, `isBiconnected()`, `isTriconnected()`, and
  `graphTests()` for all of them in one table.
- Measures: `strahler()` (how branched the part below each node is),
  `dagLevel()`, `secondOrderCentrality()` (the spread of random-walk return
  times; lower is more central), `edgeStrength()` (how embedded an edge is;
  bridges score 0).
- Clusters: `strengthClusters()` cuts the weakest edges at the threshold
  with the best modularity; `convolutionClusters(field)` splits a numeric
  field at the valleys of its smoothed histogram.
- Charts: `plotParallel(degree, pagerank, betweenness)` (parallel
  coordinates: drag along an axis to draw a box, drag the box to move it;
  only lines through every box keep their color, and those nodes are
  selected; double-click a box to clear it) and `plotScatterMatrix(...)`
  (every pair of fields; drag a box in any cell to select). Right-click a
  box for the selection menu.
- Files: `makeFromBibTeX(file)` (co-authors; `mode="papers"` for papers and
  authors), `makeFromTGF(file)`, `makeFromMatrix(file)` (a bare numeric
  adjacency matrix), `makeFromFolder(".")` (your files as a tree).
- Generators: `makeCompleteTree(depth, children)`, `makeRandomTree(n)`,
  `makeRandomPlanar(n)`.
- The **Neighborhood** tool (next to Lens) fades everything but the nodes
  within k steps of the node under the pointer; + and − (or Shift+wheel over
  a node) change k, and a click selects the neighborhood.

```python
makeRandomPlanar(30)
graphTests()
tutteLayout()
strahler()
plotParallel(degree, pagerank, strahler_number)
```

![`plotParallel(degree, pagerank, betweenness)` with a box on the degree axis: the lines through it keep their colors, the rest turn gray, and those nodes are selected in the graph.](img/parallel.png){width=100%}

## 7.8 networkx from the console

networkx is loaded with GUESS, so any of its algorithms is one line away.
`toNetworkX()` gives the graph with its fields as attributes (node keys are
node names). `setField` stores a result as a field: a node dictionary, an
edge dictionary, or a list of communities.

```python
import networkx as nx
G = toNetworkX()
setField(nx.average_neighbor_degree(G), "nbrdeg")
setField(nx.community.greedy_modularity_communities(G), "greedy")
greedy >> color
```

`fromNetworkX` goes the other way. It turns attributes into fields and uses
`pos` (or `x` and `y`) for positions, with a spring layout when there are
none. Given a name, it opens the graph in a new tab and switches to it; the
tabs above the graph switch back.

```python
fromNetworkX(nx.karate_club_graph(), "karate")
club >> color
use("main")                                # back to the first graph
```

## 7.9 igraph: faster statistics and more methods

GUESS also loads igraph, a graph library written in C, a few seconds after
it starts. Once it is there, betweenness, closeness, harmonic, eccentricity,
diameter, clustering, triangles, coreness and components use it. The numbers
are the same and large graphs are many times faster. `useIgraph(false)`
switches back to the networkx and numpy versions, for comparison.

igraph also adds community methods. Each stores its result in a field
(`leiden_class`, `infomap_class`, ...; 0 is the largest community) and prints
the modularity:

| command | method |
|---|---|
| `leidenClusters(resolution=1)` | Leiden: like Louvain, but every community is connected; `objective="CPM"` avoids modularity's resolution limit |
| `infomapClusters()` | Infomap: random-walk flow, best for directed graphs |
| `walktrapClusters(count)`, `fastGreedyClusters(count)` | hierarchies; `cutDendrogram(count)` re-cuts them into `count` groups |
| `labelPropagationClusters(field)` | very fast; given a field, spreads its values to the nodes without one |
| `eigenvectorClusters()`, `fluidClusters(count)`, `voronoiClusters()` | spectral; exactly `count` groups; around central nodes (the groups' `.seeds`) |
| `spinglassClusters()`, `optimalClusters()`, `cohesiveBlocks()` | small graphs: signed networks; the exact optimum; nested cohesive groups |

```python
makeFromGDF("sample.gdf")
leidenClusters()
leiden_class >> color
compareClusters(leiden_class, dept)
similarTo(v1)                              # nodes whose neighbors overlap v1's
predictLinks(5)                            # likely missing edges
evaluateLinks("all")                       # how well each method finds hidden edges
bestLinks()                                # the same over 3 folds, ranked; lists the winner's predictions
findPattern([("a", "b"), ("b", "c"), ("c", "a")])   # every triangle
minCut(v1, v14)                            # fewest edges separating two nodes
personalizedPagerank(v1)                   # relevance to v1, in the field ppr
largestCliques()
```

Also: `maxFlow(source, target)` (writes an edge field `flow`), `dominatorTree(root)`,
`maxMatching()`, the node field `knn` (average degree of the neighbors),
and two commands that don't need igraph: `simplify()` merges parallel edges,
and `rewire()` makes a degree-preserving random copy in a new tab, to check
whether a pattern is more than chance.

`predictLinks(threshold=0.5)` keeps only pairs scoring at least 0.5
(`count=None` for all of them). With `add=true` each added edge stores its
score in the edge field `predicted` (`name=` another), so
`remove(predicted < 0.5)` drops weak predictions, `colorize(predicted)`
shows their strength, and real edges, which have no `predicted` value, are
left alone. Scores are on each method's own scale (Jaccard runs from 0 to 1;
the others grow with the number of shared neighbors), so a threshold fits
one method. Edges added earlier count as real ties in a new prediction, and
`predictLinks` warns when there are some: `remove(predicted != None)`
first for a fresh start.

\newpage

# 8. Modifying graphs

Let's take a few nodes out of the graph:

```python
remove(totaldegree == 0)       # remove the isolated nodes
remove(v4)                     # a node takes its edges with it
remove(freq < 10)              # edges can be removed too
```

Removed elements go to `g.deleted`, so `add(g.deleted)` puts everything back.

Pajek-style transforms change many edges at once, each an undo step:
`reverseEdges()` turns directed edges around, `toUndirected(combine="sum")`
merges a → b and b → a into one undirected edge, `toDirected()` splits each
undirected edge into two directed ones, and `keepStrongest(k)` keeps only
each node's k strongest edges (a backbone for dense similarity networks).
`combineGraphs(other, how)` combines this graph with another tab by node
name: `"union"`, `"intersection"`, `"difference"` or `"multiply"` (the
matrix product, e.g. authors × papers times papers × papers); the result
opens in a new tab.
As in the 2006 version, a removed node keeps its name, so this works:

```python
removeNode(v10)
addNode(v10)
```

`removeComplete(x)` removes something for good (it doesn't go to
`g.deleted`). Undo works either way.

Data such as transactions or messages often has many edges between the
same two nodes. `groupEdges()` folds them into one edge per pair (and
direction); `by=` keeps one per pair *and* kind. Say how each field
combines: `"sum"`, `"mean"`, `"min"`, `"max"`, `"first"`, `"last"`,
`"mode"` (most common) or `"unique"` (the different values as text).
`weight` is summed unless you say otherwise, other fields keep the first
edge's value, and the edge field `count` says how many edges each one
stands for. `undo()` brings the separate edges back.

```python
makeFromGDF("sample.gdf")
Edge.amount = 0.0
for e in g.edges: e.amount = e.freq * 10
groupEdges(by=directed, amount="sum")   # one edge per pair and direction
makeFromGDF("sample.gdf")
```

Three field tools: `castField(score, INTEGER)` changes a field's type and
converts its values; `showOnly(readNames("keep.txt"))` keeps the nodes
listed in a file (one name per line); `copyColors("other")` copies node
colors, matched by name, from another graph of the session (section 10).

Other structural commands:

```python
copyNode(v128, 'v128copy', color=red)    # a copy with the same fields
duplicate((v1, v2), dx=20, dy=20)        # copies, with the edges among them
renameNode(v128copy, "hub")              # the variable v128copy becomes hub
e = g.edges[0]
reconnectEdge(e, e.node2, v3)            # move e's second end over to v3
setStyle((v2, v3), color=red, size=12)   # several look fields at once
styleLike((v5, v6), v1)                  # v1's look: color, shape, size, outline, label style
removeDisconnected()        # nodes with no edges
removeLeaves()              # nodes with one edge
removeSelfLoops()
shortcutNodes()             # replace nodes of degree 2 by a single edge
condenseGraph()             # remove leaves and shortcut nodes until nothing changes
```

**Fields.** Declare a new field before you use it. It then has a value on
every node (or edge):

```python
addNodeField("seniority", INTEGER, 0)
addEdgeField("kind", VARCHAR, "email")
v128.seniority = 10
```

The types are `INTEGER`, `DOUBLE`, `VARCHAR` and `BOOLEAN`, as in GDF.

**Grouping.** You can collapse a set of nodes into one *meta-node* and expand
it again. This is useful for showing the structure between groups:

```python
dept >> collapse           # one node per department (3 or more people), edges merged
expandAll()
collapse(dept == 'dept3', 'dept3group')
expand(dept3group)
both = collapse([collapse(dept == 'dept3')] + list(dept == 'dept4'), 'both')   # a group in a group
ungroup(both)              # opens every level, back to the nodes (expand opens one)
```

A meta-node's area grows with how many nodes it holds, and double-clicking
it expands it. `collapseBy()` with no field finds communities first, as
`nodeTrix()` does. Groups are named after their value: `dept3` for
department 3, or `louvain_class_3` when the value alone doesn't say which
field it came from. `collapseBy` then pushes nodes apart so the groups
don't overlap. *Groups* has *Communities as → Groups* and *Expand all groups*.

**Drawing groups.** A meta-node can show what it stands for. `show=` picks
how when collapsing, and `showGroupsAs` changes it afterward:

```python
collapseBy(show="pie", by=dept)                  # each community: a pie of its members' departments
showGroupsAs("thumbnail")                        # each: a small drawing of its members and links
showGroupsAs("hull")                             # each: the shape around its members, where they were
showGroupsAs("hull", shape="ellipse")            # ... or "box", "roundbox", "blob"
showGroupsAs("matrix", groups=[n for n in g.nodes if isGroup(n)][:1])   # one group as its adjacency matrix
showGroupsAs("node")                             # plain nodes again
groupRepresentations()                           # the ways there are
```

A pie gives each department one color in every group, with a legend. A
thumbnail keeps the members where they were and draws the links among them,
so a star, a clique or a chain shows at a glance. A hull is the shaded
shape around the members, where they were, with the group's name in the
middle; links to the group meet its edge. `shape=` makes it a box,
roundbox, ellipse or blob. Collapsing to a hull, and expanding one, fades
the members out and in where they are instead of sliding them. Exports
(SVG, PDF, TikZ, HTML) draw a blob as the plain hull.

![Two karate club communities collapsed with show='hull' and each shape=. The other nodes stay on top; links to a group meet its edge.](img/hullgroups.png) *Groups → Draw groups as*
has the same choices and checks the one every group is drawn with (none when they
differ); right-click a group for *Show as*, and for *Ungroup* when it holds other
groups. Without `groups=`, matrices keep their matrix unless you ask for `"matrix"`. Undo takes a change back, and saved sessions keep it.

You can add your own. A representation is a function that gets one group
and returns marks placed in the node's box, from 0 to 1 across and down:
`Glyph.wedge(start, end, color)` (a slice of a pie, in turns from 12
o'clock), `Glyph.rect(x, y, w, h, color)`, `Glyph.line(x1, y1, x2, y2,
color)` and `Glyph.dot(x, y, r, color)`. `group.members` are its nodes,
`group.edges` the links among them, and `group.count(field)` how many
members have each value. A bar per department:

```python
def bars(group, by):
    counts = group.count(by).most_common(6)
    top = max(c for _v, c in counts)
    w = 0.8 / len(counts)
    return [Glyph.rect(0.1 + i * w, 0.9 - 0.8 * c / top, w * 0.8, 0.8 * c / top, "steelblue")
            for i, (_v, c) in enumerate(counts)]

groupRepresentation("bars", bars, fill=false)    # fill=false: drawn on the canvas color
expandAll()
louvain_class >> collapse(show="bars", by=dept)
expandAll()
```

The display, `exportSVG`, `exportPDF`, `exportHTML` and `exportTikZ` all
draw these marks, so your representation exports with no further work. `groupRepresentation` also
takes `legend=`, `size=` and `prepare=` (run once before drawing every
group; the pie uses it to give each value the same color everywhere).

**Groups as matrices (NodeTrix).** Social networks are sparse overall but
dense inside their communities, and a dense community is a tangle as nodes
and lines. NodeTrix (Henry, Fekete and McGuffin 2007) draws such groups as
adjacency matrices instead and keeps the lines between them. `nodeTrix()`
finds communities and draws each as a matrix; `nodeTrix(field)` (or
`collapseBy(field, show="nodetrix")`, or `field >> collapse(show="nodetrix")`)
uses your own groups;
`matrixGroup(nodes)` does one group. A matrix has a row and a column per
member, ordered so that dense blocks show, and a filled cell for each edge
between two members. Each edge to the rest of the graph leaves from its
member's row (left or right) or column (top or bottom), whichever faces the
other end. Double-click a matrix, or use `expand` or `expandAll()`, to get
the nodes back. A matrix keeps its matrix when you draw other groups or
nodes as pies.

**Links between groups.** `groupLinks(mode)` chooses how links to and
between groups are drawn, for meta-nodes and matrices alike, now and for
groups made later: `"each"` (every underlying link), `"merged"` (thick, so
links from neighboring rows blend into bands as wide as their number),
`"bundled"` (the links between two matrices gather into one band and fan
out at each end) and `"aggregate"` (one link per pair, labeled with how many
it stands for). `groupLinks()` goes back to the defaults: one link per
neighbor for a meta-node, every link for a matrix. `nodeTrixLinks(mode)` is
the same command. *Groups → Links between groups* has these too.
`bundleEdges()` also bundles from a matrix's ports.

```python
nodeTrix()                     # each Louvain community as a matrix
groupLinks("bundled")          # or "merged", "aggregate", "each"
expandAll()
matrixGroup(dept == 'dept3')   # one group
```

![nodeTrix() on the karate club: four communities as matrices, the edges between them leaving from their members' rows and columns.](img/nodetrix.png){width=70%}

![collapse(dept == 'dept1', 'dept1'): department 1 as one meta-node.](../../web/public/help/expand.png){width=60%}

**Semantic zoom.** Collapsing changes the graph. Semantic zoom changes only
what is drawn as you zoom: labels and minor details wait until there is room
for them, and groups are drawn as one node from far away and open into their
members as you zoom in. Queries, undo, saved states and exports of the data
still see every node.

Zoom is measured against the whole graph: 1 is everything in view (what
`center()` shows), 2 is twice as close. While any of this is on, the toolbar
shows the current zoom. Three fields, on nodes and on edges, set the limits;
0, the default, means none:

| field | meaning |
|---|---|
| `labelzoom` | the label shows from this zoom in |
| `minzoom` | the element is drawn from this zoom in |
| `maxzoom` | the element is drawn up to this zoom |

```python
g.nodes.labelvisible = true
g.nodes.labelzoom = 3                   # labels from 3x in ...
(degree > 8).labelzoom = 0              # ... except the hubs, always
degree >> labelzoom(4, 0)               # or by degree: the least connected from 4x, the most always
(freq < 2).minzoom = 2                  # weak ties only up close
```

Nodes and edges fade in and out near their limits rather than popping.
`degree >> labelzoom(4, 0)` is `zoomLimitBy(degree, 4, 0)`, and `minzoom`
and `maxzoom` work as pipes the same way.

`zoomGroups(field)` draws each group of nodes with the same value as one node
until you zoom in on it. A group opens when it is near the view and either
its node is big enough on screen or its members would fill most of the
screen (so they open while they still fit), though not before 1.2 times the
whole graph's zoom. Zooming into one corner opens the groups there and leaves
the rest closed. Edges to a closed group are drawn to the group, and
those between the same two groups merge into one line, wider the more there
are. Clicking a group zooms in until it opens; Shift+click selects its
members; zooming to a node (`center(v1)`) goes close enough to open its group.
As a group opens, its members spread out from it; as it closes, they gather
back in. `collapse` and `expand` (and a double-click on a group) move
the members the same way.

![A block model with zoomGroups(block): from far away each block is one node, and lines between them are wider the more edges they stand for (left). Zoomed in, the nearest block has opened into its members (right).](img/zoomgroups.png)

```python
zoomGroups(dept)                                    # each department one node from far away
zoomGroups(dept, show="pie", by=dept, smallest=3)   # drawn as pies (any showGroupsAs representation)
zoomGroups(dept, show="hull")                       # the shape around the members; faint once open
zoomGroups(dept, show="hull", shape="ellipse")      # or "box", "roundbox", "blob"
zoomGroups(dept, transition="fade")                 # members fade in where they are
zoomGroups(dept, at=2)                              # every group opens at 2x instead
louvainClusters() >> zoomGroups                     # communities, as a pipe
zoomGroups(louvainLevels())                         # nested: Louvain's levels, coarse to fine
zoomGroups(None)                                    # off
```

With `show="hull"` a closed group is the shaded shape around its members,
with its name in the middle, and it opens once its members have room on
screen (about 120 pixels each) or would fill most of it; an open group keeps a faint shape behind its
members. `shape=` draws a box, a rounded box, an ellipse or a blob instead of
the convex hull.

As a group opens, its members spread out of its node and slide back in as it
closes (`transition="spread"`). Hulls instead fade: the shape fades out as
its members fade in where they are (`transition="fade"`). Either works with
either look.

![zoomGroups(block, show='hull'): closed groups as hulls (left) and ellipses (middle). Zoomed in (right), the open group keeps a faint hull behind its members.](img/zoomhulls.png)

A list of fields, coarse to fine (`zoomGroups([region, country])`), nests the
groups: a region opens into its countries, a country into its nodes.
`louvainLevels()` stores each level Louvain passes through as
`louvain_level1` (the coarsest), `louvain_level2` and so on, and returns
them in that order. *View → Semantic zoom* has the common cases.

What is drawn is what is exported: PNG, SVG, PDF and `figure` show the
groups and labels as they are on screen, so zoom out first for a figure of
the groups. `exportHTML` pages apply `labelzoom`, `minzoom` and `maxzoom` as
you zoom them; they draw zoomGroups' members, not the groups. The settings
are saved with the session.

\newpage

# 9. Output commands

| command | output |
|---|---|
| `exportPNG("g.png")`, `exportJPG(...)`, `exportGIF(...)` | an image of the view |
| `exportPDF("g.pdf")` | the whole graph as a vector PDF (like `exportSVG`): sharp at any size, labels as text; `legends="right"` adds the legends (below) |
| `exportPS(...)`, `exportEPS(...)` | an image of the view in a PostScript page |
| `exportSVG("g.svg")` | the whole graph as vector graphics |
| `figure("fig.pdf", width=3.5, legends="right")` | the whole graph at a printed size for a paper (PDF, SVG, PNG or JPEG, by the ending), legends beside it (below) |
| `printFigure()` | prints the graph and its legends (*File → Print…*, Cmd+P) |
| `exportGDF("g.gdf")`, `exportGEXF(...)`, `exportGraphML(...)`, `exportGML(...)`, `exportDOT(...)`, `exportCSV(...)` | the graph and its fields |
| `exportXGMML("g.xgmml")`, `exportExcel("g.xlsx")`, `exportVNA("g.vna")`, `exportTLP("g.tlp")` | the graph, its fields, positions, colors and sizes, for Cytoscape, Excel, NetDraw and Tulip. NetDraw and Tulip ties are directed, so an undirected edge is written both ways |
| `exportDL("g.dl")`, `exportTGF(...)`, `exportSIF(...)`, `exportNNF(...)` | just the network (names, labels, weights or interactions), for UCINET, yEd and Cytoscape |
| `exportRDF("g.nt")` | RDF N-Triples (also Turtle): node fields as typed values, edges as triples named by `predicate` or the label |
| `exportPermutation(degree)`, `exportCluster(degree > 3)` | a Pajek permutation (`.per`) or cluster (`.cls`), alongside `exportPartition` and `exportVector` |
| `exportPajekZip("g.zip")` | a zip for Pajek: the network (`.net`), a project with everything (`.paj`), and a `.clu`, `.vec` or `.cls` file per node field (`partitions=`, `vectors=`, `clusters=`, `permutations=` choose them) |
| `exportMermaid("g.mmd", direction="LR")` | a Mermaid flowchart to paste into Markdown (GitHub, GitLab, Notion, Obsidian): labels, shapes, directed and undirected links, colors, subgraphs from the `cluster` field. Mermaid lays it out itself, so positions are not kept. Worked examples: *Mermaid diagrams for Markdown* on the manual's web site |
| `exportTikZ("g.tex", width=8)` | a TikZ picture for LaTeX, `width` cm wide, drawn from the fields (positions, shapes, colors, visible labels, arrows, dashes, arcs). `\input{g.tex}` it after `\usepackage{tikz}` and `\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds}`; bundled edges and hulls are screen-only, so use SVG for those. Worked examples: *Network figures for LaTeX* on the manual's web site |
| `exportHTML("g.html")` | one self-contained, interactive web page (below) |
| `exportEmbed("g.json")` | the graph and `guess-view.js`, for a `<guess-graph>` in your own web page (below) |
| `exportJSON("g.json")` | graphology JSON for sigma.js and other web libraries (`format="sigma"` for the older sigma format); `makeFromJSON` reads both back. Worked example: *GUESS graphs in sigma.js* on the manual's web site |
| `exportKML("g.kml")`, `exportSHP("g.zip")` | for Google Earth, and point and line shapefiles for QGIS or ArcGIS, from latitude and longitude fields |
| `saveSession("s.guess")` | everything: graph, fields, states, styles, legends, hulls, view, slides |
| `saveHistory("work.py")` | every command you ran, as a script |
| `exportProject("study.zip")` | a project: data files and scripts, with `__init__.gy` as the main script (`openProject` runs it) |
| `startMovie(30, "m.webm")` … `stopMovie()` | a movie of the display |
| `startImages("frames.zip")` … `stopImages()` | every image exported in between, in one zip file (below) |

**Figures with legends.** On screen, legends float over the graph, so the image
exports leave them out unless you ask. `legends=` adds them, drawn as part of
the image (as text and shapes in SVG and PDF):

```python
dept >> color
legendFor(dept)
setDisplayBackground(white)              # a white page for print
exportPDF("figure.pdf", legends="right")
```

`"right"`, `"left"`, `"top"` and `"bottom"` put the legends beside the graph
and make the image bigger to hold them, so they never cover any of it;
`"inside"` puts them over the top-right corner, as on screen. Every export
takes it: `exportPNG("figure.png", legends="bottom")`. Folded legends are
left out; an expanded one is listed in full.

**Figures for a paper.** `figure` saves the whole graph at the size it will be
printed, so it goes into a document without scaling and its legend text comes
out at a size you choose:

```python
figure("fig1.pdf", width=8.5, units="cm", legends="right")      # one journal column
figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")
```

The file's ending picks the format: `.pdf` and `.svg` are vector, `.png` and
`.jpg` are drawn at `dpi` dots per inch (300 unless you say). `width` and
`height` are in `units` (`"in"`, the default, `"cm"`, `"mm"`, `"pt"` or `"px"`);
give both and the figure fits inside them, keeping its shape. `fontsize` is the
legends' text size in points (8 unless you say). `background="white"` or
`"black"` (or any color) replaces the display's background, and the labels and
legends take colors that suit it; `"none"` makes PNG and SVG transparent. Only
the legends are sized in points: node labels keep their size relative to the
graph, so on a small figure make them larger beforehand.

*File → Export → Figure…* sets all of this in a dialog, shows the `figure(...)`
command it will run, and runs it in the console, so you can edit and rerun it.

**Printing.** *File → Print…* (Cmd+P or Ctrl+P) runs `printFigure()`: the whole
graph, scaled to fit the page, with its legends where they are on screen, in
the system's print dialog. `printFigure(legends="right")` puts the legends
beside the graph instead, and `printFigure(background="white")` saves ink when
the display is dark.

In a browser, "saving a file" means downloading it, so these files go to your
downloads folder. *File → Export* has the common ones (*Image*, *Data for other
programs*, *Tables*, *Web and maps*, *Notebook and report*), plus:

- **Export notebook** writes the session as a Jupyter notebook (one cell per
  command).
- **Export report** writes an HTML page with the commands, their output, and a
  picture of the graph.
- **Share link** makes a URL that contains the whole session. Anyone who opens
  it sees your graph as you left it. **Share as viewer** does the same, but
  hides the console.

**Many images from a script.** Each export shows the display at that point
in the script: GUESS waits until the display has caught up, including any
camera move or animation, before taking the picture. So a loop can save one
image per step. Between `startImages` and `stopImages` the images are
collected and download as one zip file, not one download each:

```python
addNodeField('year', INTEGER, 0)
for n in g.nodes: n.year = 1990 + int(n.name[1:]) % 20
startImages("years.zip")
for yr in range(1995, 2010, 5):
    showTime(yr, 'year', 5)
    exportPNG("year_%d.png" % yr)
stopImages()
```

A name used twice gets `-2`, `-3` and so on added. Every export format works,
including `exportSVG`. For a movie of the display as it changes, use
`startMovie(30, "m.webm")` and `stopMovie()`.

**A page anyone can open.** `exportHTML("graph.html")` writes the graph as
one web page with nothing else to install: open it from disk, email it or put
it on any web server. It shows the graph as drawn here (colors, sizes,
shapes, labels, legends, images) and lets the reader pan and zoom, search
for a node, hover to read its fields and click to see its neighbors. It
follows the reader's light or dark setting. `fields=false` leaves the data
fields out; `hidden=true` includes hidden nodes and edges.

```python
exportHTML("organization.html", title="Who works with whom")
```

The page needs no Python, but it can still do more than show one picture:

- **Legend entries** hide and show their color when clicked (make a legend
  first, for example with `Legend()` and `add`).
- **Sliders:** `sliders=["degree", "weight"]` adds a slider for each number
  field that hides the nodes or edges below it.
- **States, played back:** save states as you go and the page animates between
  them, moving nodes and changing colors, sizes and which elements are
  visible. There are Previous and Next buttons, Play and a slider.
  `states=true` uses every saved state.

```python
saveState("before")
v1.color = red
v2.visible = false
saveState("after")
loadState("before")
exportHTML("lesion.html", states=["before", "after"], sliders=["degree"])
```

Hulls (`encircle(..., "hull")`, with their labels), curved edges (`arc`,
`curvedEdges`) and bundled edges are drawn as in GUESS; a **Controls** button
folds the legend and player out of the way, and clicking a node opens its
fields and neighbors (× or Esc closes them).

The page only replays what was saved; it can't run a layout or a command. The
slider values come from the graph as it is when you export, not from each state.

**In your own page.** `exportEmbed("graph.json")` writes the same viewer as
`guess-view.js`, plus the data as JSON, for pages with text around the graph
or several graphs:

```html
<script src="guess-view.js"></script>
<guess-graph src="graph.json" style="height:500px"></guess-graph>
```

The page must come from a web server: browsers don't fetch the JSON for a page
opened from disk. `exportEmbed` takes the same `title=`, `states=`, `sliders=`,
`hidden=` and `fields=` options. In an embedded graph the mouse wheel scrolls
the page until the reader clicks the graph. The page's own script can drive it:

| call | does |
|---|---|
| `el.select("bob")` | selects a node, as a click does, and flies to it and its neighbors |
| `el.highlight(["bob", "alice"])` | lights up these nodes and dims the rest (`null` clears) |
| `el.zoomTo(["bob", "alice"])` | centers and zooms on one node or several, animated |
| `el.fit()` | shows the whole graph |
| `el.camera` | where the camera is: `{x, y, zoom}`, the graph point at the center and the zoom |
| `el.setCamera({zoom: 2})` | moves the camera; `x`, `y` and `zoom` left out stay as they are |
| `el.showState(2)` or `el.showState("after")` | plays a saved state |
| `el.showControls(false)` | folds the legend, sliders and player away (the **Controls** button does the same; `<guess-graph collapsed>` starts folded) |

Camera moves take 600 ms; pass the time as a last argument (0 jumps). The element
also fires `nodehover` and `nodeselect` events, whose `event.detail` has the node's
`name`, `label` and `fields` (or is `null`). The manual's web site has a worked
example, *Who's who in Les Misérables* (`embed/`), built by `docs/embed/make.py`.
For example, to highlight a node when the reader hovers over its name in the text:

```html
<span data-node="bob">Bob</span> ...
<script>
  const g = document.querySelector("guess-graph");
  document.querySelectorAll("[data-node]").forEach(s => {
    s.onmouseenter = () => g.highlight(s.dataset.node);
    s.onmouseleave = () => g.highlight(null);
  });
</script>
```

`history()` lists every command you've run this session. `log("work.py")`
starts writing commands to a file as you go, and `stopLog()` stops.

\newpage

# 10. Several graphs

Sometimes you want to look at part of a graph on its own, or compare two
graphs. Each graph lives in a tab above the display:

```python
subgraph(dept == 'dept3', 'dept3')        # a copy of these nodes and their edges, in a new tab
subgraph(freq > 100, 'heavy')             # just these edges and the nodes they join
use('main')                               # switch back to the first graph
renameGraph('office')                     # rename the current graph
newGraph('scratch')                       # an empty graph
graphNames()
use('office')
closeGraph('scratch')                     # (not the current one)
for n in graphNames()[1:]: closeGraph(n)  # close all but the current one
```

Clicking a tab switches to it as well. With three or more graphs open, *Close others* at the end of the tab
bar closes every graph but the current one. Commands always apply to the current
graph, and `g` always refers to it.

\newpage

# 11. States and animations

A **state** is a snapshot of the graph: which nodes and edges exist, and every
field value. Save one with `ss`, change things, and load it again with `ls`
or animate back to it with `morph`:

```python
saveState('before')
dept >> color
circleLayout()
morph('before', 2000)       # animate back over 2 seconds
loadState('before')                # jump back
getStates()
```

A morph is staged, so a change is easy to follow: what goes turns red and fades
out first, then the nodes move, then what comes fades in from green (a stage is
skipped when nothing needs it). `morph('before', staged=false)` does it all at
once instead, with fades timed by `setNodeDisappearBy(.2)`,
`setNodeAppearAfter(.8)`, `setEdgeDisappearBy(…)` and `setEdgeAppearAfter(…)`
(fractions of the morph).

The view follows the nodes as they move, ending fitted to where they land,
so a layout that reaches off screen stays in view. `morph('before',
follow=false)` keeps the camera still.

States laid out separately (a force-directed layout per year, say) often come
out turned or mirrored relative to each other, and a morph then spins the
whole picture. `morph(2000, align=true)` first turns, mirrors if that helps,
and shifts state 2000's layout to sit as close as it can to what is on screen,
so only real changes move. The graph then ends up turned rather than exactly
as saved, which is why it is off by default; leave it off when the orientation
means something (a map, axes).

To make a whole sequence easy to follow, `layoutStates(stability=0.5)` lays
out every saved state again: first all of them together, then each one on its
own, pulled toward that shared layout. `stability=1` keeps every node in the
same place in every state, so only what changes moves, but a single state may
be drawn less well. `stability=0` lays out each state for itself and only
turns it to line up with the others. Values in between trade one for the
other (this is Foresighted Layout with Tolerance). It keeps the graph's scale
and changes only the saved positions. It returns a row per state with how
far its nodes moved on average since the state before, which makes a useful
caption:

```python
saveState(1999)
remove(dept == 'dept1')
saveState(2000)
r = layoutStates(stability=0.5)
stateGallery(captions=[f"moved {x['moved'] or 0}" for x in r.value])
morph(1999)                       # every node back, in its new place
```

`online=true` lays the states out one after another instead, each starting
where the one before left off; a node is held in place more firmly the
longer it has been there, and a newcomer starts among its neighbors. Use it
for long sequences or a network that is still growing.

`layoutStates(groups=community_track)` gives each group one place for the
whole sequence (best with the ids from `trackCommunities`) and pulls its
members toward it. A community then stays put from state to state, and a
node that changes community visibly moves to its new one.

In the film strip, each frame marks what changed since the frame before:
new nodes and edges are ringed in green, nodes that left are faint red
ghosts, and the caption counts them (`+12 −3 nodes`).
`stateGallery(changes=false)` leaves the marks out.

**From timestamps to states.** `makeSnapshots(year)` turns timestamped data
into saved states, one per step of time. `year` can be an edge field (an
edge happens at its time, and a node is there from its first edge) or a node
field. `step=` sets the time between states (for dates, a number of days or
`"12h"`, `"2w"`, `"3mo"`, `"1y"`); without it you get `steps=` even steps.
`window=` sets how long an edge stays after its time: `window=step` gives
separate slices, and by default everything so far is kept (a growing
network). Each state shows only what is there at its time.

```{.python .norun}
makeSnapshots(year, step=1)              # a state per year, growing
layoutStates(stability=0.6)
stateGallery()
```

**How groups change.** `plotFlow(field)` draws an alluvial chart: a column
per saved state with a bar per group, and bands for the nodes that go from a
group in one state to a group in the next. Splits, merges and nodes changing
sides show as bands dividing and joining. It works best after
`trackCommunities(field)`, whose ids stay the same across states. Pointing at
a bar or band highlights its nodes in the graph and in the film strip.
It opens under the graph, below the film strip (`side="right"` puts it with
the other charts). Given a list of fields instead, `plotFlow([louvain_class,
infomap_class])` compares community results in the current graph, a column
per method (section 7.1).

![makeSnapshots, layoutStates and stateGallery on a growing network, with clusterStates' communities in plotFlow below. Pointing at a band lights up its nodes in the graph and in every frame.](img/dynamic.png)

`clusterStates()` finds communities (Leiden) in every saved state, using
only what each state shows, and saves them into the state's `leiden_class`.
By default each state starts from the communities of the one before, so
groups change only where the graph does instead of reshuffling at every step
(`smooth=false` clusters each state from scratch). It returns how much each
state's groups agree with the state before (NMI: 1 means the same). Then
`trackCommunities(leiden_class)` and `plotFlow(community_track)` follow them.
`leidenClusters(initial=field)` does the same for one graph: it starts from
an earlier clustering.

**Analyses and hidden elements.** Analyses (`pagerank`, `betweenness`,
`louvainClusters()`, `graphStats()`, ...) count every node and edge, shown or
not. A state made by `makeSnapshots` or `revealUpTo` hides what isn't there
yet, so to measure the network as it was, run the analysis inside
`with shownOnly():`, which takes hidden elements out for the block and puts
them back afterward (results stored in fields stay).
`analyzeStates(pagerank)` does this in every saved state and saves the
results into each, so `pagerank[2000]` reads a node's score then.

`plotTrajectory(v1)` charts one node (or a list or query, up to 12) across
the saved states: its degree in each, or any numeric node field as it was
saved (`measure=pagerank`, after `analyzeStates(pagerank)`). Pointing at a
line highlights its node; any line chart can do this with
`plotLine(data, links={"name": nodes})`.

**Moving the center of a radial layout.** `recenter(v)` lays the graph out
as a radial tree around `v` and animates there along arcs, so the change
reads as the tree turning about its center. The new center takes the old
one's place on screen, and the old center stays in the same direction from
it, so a series of `recenter` calls can walk through a network. Any morph can
move along arcs: `morph(state, path="polar", center=v)`.

States can be saved under numbers too (`saveState(1999)`, `saveState(2000)`), which
suits a series of snapshots over time.

To try something and put everything back, use `with scratch():`:

```python
with scratch():
    remove(dept == 'dept1')
    print(len(g.nodes), graphStats())
```

When the block ends, the graph is as it was: the same nodes, edges and
values, and fields made inside the block are gone. Print or keep in
variables what you want to keep.

## 11.1 State-sensitive queries

A field subscripted with a state reads the values in that state:

```python
saveState('before')
(freq > 100).color = red
freq['before'] > 100              # the edges that had freq > 100 in 'before'
v1['before'].color                # v1's color then
g.deleted                         # what's been removed
weight['_deleted'] > 5            # the 2006 form: deleted edges with weight > 5
```

Saved states can't be changed: `v1['before'].x = 20` is an error.

## 11.2 Ranges and time

A state is a whole snapshot. When nodes and edges simply come and go over
time, **ranges** are lighter. Give each element the times it exists:

```python
addRange(v1, "1-5")
addRange(v2, "3,7-9")
Node rcontains 4                 # nodes whose range contains 4
Node roverlaps (2, 5)            # nodes whose range overlaps 2..5
Node rcontained (0, 10)          # nodes whose range lies inside 0..10
getRange(v1)
```

Ranges are closed intervals. "3-5" includes 3 and 5. If your nodes have a text
field called `range` holding ranges like "1-5" (or another text field you name
with `Node.setRangeField(when)`), the range operators use it for nodes without
`addRange`.

Many graphs instead have a number for when each node appeared, such as a year.
`showTime` shows the graph at a moment. Let's give the sample graph a
(made-up) year for each person:

```python
addNodeField('year', INTEGER, 0)
for n in g.nodes: n.year = 1990 + int(n.name[1:]) % 20
showTime(1995, year)            # nodes with year <= 1995 (and their edges)
showTime(1995, year, 5)         # only the last five years
showTime(3)                     # by ranges: only what exists at time 3
```

Dates work too: a field whose values are all dates (text such as
`"2021-03-04"`, `"2021/3/4"`, `"2021-03-04 10:15"` or ISO timestamps like
`"2021-03-04T10:15:00Z"`) can be used like a number. Times without a time
zone count as UTC. With dates, `window=` is in days, or a text such as
`"12h"`, `"30min"`, `"2w"`, `"3mo"` or `"1y"`:

```python
Node.joined = ""
for n in g.nodes: n.joined = "2021-03-%02d" % (1 + int(n.name[1:]) % 28)
showTime("2021-03-14", joined)              # joined on or before 14 March
showTime("2021-03-14", joined, window=7)    # only the week up to it
showAll()
```

The **timeline** (*View → Panels → Timeline*) gives you a slider and a play button for
the same thing. It finds number and date fields that look like time and
plays through them (by the minute, hour, day or week for dates, depending on
the span), labeling each step with its date.

![showTime(1995, 'year', 5): only nodes from 1991–1995 are shown.](img/timeline.png)

## 11.3 Messages

A **message** is a small dot that travels from node to node along the
edges, following each edge's drawn path (curves and bends included). Use
messages to watch something spread: a broadcast, a rumor, a packet's
route. `sendMessage(a, b)` sends one from `a` to `b`, along the edge
between them, or along a shortest path when they aren't neighbors. It
also takes an edge, edges in order, nodes in order, or a path:

```python
m = sendMessage(v1, v9)                 # along a shortest path
sendMessage(shortestPath(v1, v30), at=2, color=red)
```

Time is in seconds. `at=` is when the message leaves, and `duration=` is
the time it takes per edge (1 by default). A broadcast that spreads one
hop a second, a wave at a time:

```python
clearMessages()
for e in v1.getIncidentEdges():
    sendMessage(v1, e.opposite(v1))
for n in v1.getNeighbors():
    for e in n.getIncidentEdges():
        if e.opposite(n) not in (v1, n):
            sendMessage(n, e.opposite(n), at=1)
```

New messages start playing by themselves. The **message bar** under the
graph has a play/pause button, a button to go back to the start, a slider
to scrub through time, the speed (×0.25 to ×8) and a loop switch. The
same controls are commands:

```python
playMessages(speed=2, loop=true)
pauseMessages()
messageTime(1.5)            # as they are at 1.5 seconds
m.duration = 0.5            # .start, .duration, .color and .size can change
m.end                       # when it arrives
removeMessage([x for x in getMessages() if x.start > 1])   # one, several or a list
clearMessages()
```

`spread` (section 7.7) records who infected whom in `infected_by`, so an
outbreak can be replayed as messages, each infection traveling from the
person who passed it on:

```python
spread([v1], "SIR", beta=0.2, show=false)
for n in infected_by != "":
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
```

Without a color, a message is white on a dark background and near-black
on a light one, so it stands out from nodes and edges of any color.
Printed in the console, a message is linked to its route: hover it to
highlight the nodes and edges it travels.

## 11.4 Uncertain edges: NetHOPs

Sometimes each edge only *might* exist: a tie reported by some of the
people asked, a predicted link, an interaction seen by chance. Drawing
such edges thin or faint makes it hard to judge anything that depends on
many of them at once, such as a path, an isolate or a community.
**Network hypothetical outcome plots** (NetHOPs; Zhang, Adar and Hullman,
2021) show the uncertainty as frequency instead. `netHOPs` samples many
possible versions of the graph (each edge kept with its probability) and
plays them one after another. You judge how likely something is by how
often you see it.

```python
makeFromGDF("karate.gdf")
import random
random.seed(2)
Edge.p = 0.0
for e in g.edges: e.p = random.uniform(0.35, 0.95)   # each edge's probability
h = netHOPs(p, samples=50, speed=1)
```

![Four of the sampled versions of the karate club, with hulls around the matched communities. The same community keeps its color from version to version.](img/nethops.png)

The probability can be an edge field, a number, or a function of an edge.
Without one, `netHOPs` uses a field named `probability`, `prob` or `p`, or
`weight` if its values lie between 0 and 1.

**Layout.** NetHOPs first finds a reference layout, by stress
majorization on each pair's average shortest path across all versions;
pairs whose distance varies little count more. Each version gets its own
stress layout, which is then blended with the reference: `alpha=` is the
reference's share. 1 keeps every node in place, so only the edges change;
0 lays each version out on its own; the default 0.5 lets nodes move a
little. Layouts are kept for each alpha, so changing it while the
animation plays is quick. This follows the authors' R code, which uses the
`layout_as_dynamic` layout of the graphlayouts package.

**Communities.** Each version is split into communities (Louvain), and the
communities are matched across versions, so the same community keeps its
color even though Louvain numbers it differently each time. A community
that appears only in some versions gets one of the colors left over. (The
study used exact modularity optimization, which only works on very small
graphs; GUESS uses Louvain.) `hulls="hull"`, `"blob"` or
`"bubble"` also draws a shape around each community. `hops_stability` (0
to 1) says in how many versions a node stays linked to, and in one
community with, its most constant partner, and `hops_frequency` the share
of versions an edge appears in.

**Transitions.** By default each change is staged over the first 40% of a
version's time (`tween=0.4`): edges that vanish fade out first, the nodes
glide to their new places and switch color halfway, and the new edges fade
in last, so it's easier to see what changed. `tween=0` jumps from one
version to the next, as the authors' prototype did. `morph()` between
saved states (section 11) stages edges and nodes that are shown or hidden
in the same way.

```python
h.tween = 0.7               # slower, clearer changes
h.alpha = 1                 # hold the nodes still
h.speed = 0.3               # seconds per version
h.pause(); h.show(12); h.play()
import networkx as nx
plotHistogram(h.values(nx.density))   # how density varies across the versions
h.stop()                    # put the graph back
```

\newpage

# 12. Legends, hulls and the display

## 12.1 Legends

`legendFor(field)` makes a legend for the current colors of a field;
`Legend(field)` does the same. `GradientLegend(field)` always shows a ramp,
from the field's lowest value to its highest, in the colors the field was
given (after `colorBy`), titled with the field's name (`GradientLegend(freq,
"Frequency")` for another title). These three follow the colors: run
`colorBy` again and they change with it.

A legend can explain other encodings too. `encoding="size"` shows node sizes
(edge widths for an edge field), `encoding="width"` edge widths and
`encoding="shape"` node shapes. Each follows the graph as the color legend
does:

```python
totaldegree >> size(5, 40)
legendFor(totaldegree, encoding="size")     # five sizes, smallest to largest
polygonBy(dept)
legendFor(dept, encoding="shape")
```

The rows' order suits the encoding:

- **Sizes, and colors that run along a scale** (`colorBy`, or `colorize` with
  `"Blues"` or `"viridis"`): in value order, with text in natural order
  (`dept2` before `dept10`).
- **One color or shape per category** (`dept >> color`): the largest group
  first.

To choose the order yourself, use `order="value"` or `order="count"`, and
`reverse=true` to turn it around: `legendFor(dept, order="value")`.

![Color (`tier >> color(palette='Blues')`), size and shape legends. The tiers run light to dark, `tier10` last.](img/legends.png){width=75%}

`GradientLegend(start, end, min, max)` makes a fixed color ramp, and a fifth
argument adds tick marks. For full control, build one yourself:

```python
lg = Legend()
lg.add(v1, "a node")            # a node (as a prototype), a label
lg.add(sortBy(freq)[-1], "busiest")   # edges work too
lg.add(red, "important")        # or just a color
```

Legends appear at the top right of the display, and they're included in
exports and reports. The ▾ beside a legend's × folds it to one line
("Legend: degree"); click that line, or ▸, to open it again. Panels in the
dock (charts, pinned cells, the history) fold the same way, to their title
bar, with the ▾ in their header or by double-clicking the title.

## 12.2 Convex hulls

`encircle` shades the area around a group of nodes. With `"hull"` it is the
group's convex hull:

```python
h = encircle(dept == 'dept4', "hull", lavender.alpha(90))
for d in ('dept4', 'dept6', 'dept9'):
    grp = dept == d
    encircle(grp, "hull", averageColor(grp[0].color, white))
removeConvexHull(h)
removeConvexHulls()
```

Hulls follow their nodes when you move them or run a layout.

A group can also be marked by a box, a box with rounded corners or an ellipse (the default):
`"box"`, `"roundbox"` or `"ellipse"`, turned to fit the group (the smallest box at any
angle, and the ellipse around it) or, with `rotate=false`, upright. Without
a color each shape gets one of its own, faint on a light background and
stronger on a dark one (a color you give is used as it is); `encircleBy` draws one shape per
value of a field, and keeps following it: after recoloring or clustering
again, a new value gets a shape, one that has gone loses it, and the shapes
take in their new members. The shape, rotation and padding can be changed later:

```python
e = encircle(dept == 'dept4')                 # a turned ellipse
encircle(dept == 'dept6', "box")              # a turned box
encircle(dept == 'dept9', "box", rotate=false)   # an upright box
e.shape = "box"
e.padding = 20
removeConvexHulls()
dept >> hull                                  # one ellipse per department
removeConvexHulls()
```

`"blob"` draws a soft outline that hugs the nodes, like drops of liquid
(metaballs): nodes close together melt into one shape, a node far from the
rest gets its own, and a ring of nodes leaves a hole in the middle.
`padding` is how far the outline stays from each node. With
`connect=true` the blob is one piece: thin bridges join each group along
the shortest links between its members.

```python
dept >> hull("blob")
removeConvexHulls()
dept >> hull("blob", connect=true)
```

`"bubble"` draws a Bubble Set (Collins, Penn and Carpendale, 2009). It is
one piece, like a connected blob, but its bridges bend around the nodes
that are not in the group, and those nodes push the outline away, so the
shape takes in as few outsiders as it can. Use it when a group is spread
across a layout made for something else, where a hull or an ellipse would
cover other nodes:

```python
encircle(dept == 'dept3', "bubble")
removeConvexHulls()
```

Every shape is filled with `color` and outlined with `strokecolor`
(by default a darker shade of the fill) at `strokewidth` (0 for no
outline). These can be given to `encircle` and `encircleBy` or changed
later:

```python
b = encircle(dept == 'dept1', "blob", connect=true, strokecolor=red, strokewidth=2)
b.color = "100,149,237,60"
b.strokewidth = 0
```

A shape can carry a **label**, such as its group's name. By default
(`labelpos="auto"`) it goes just outside the shape, in the emptiest spot:
clear of the other shapes, of nodes and of the other labels, toward the
outer edge of the drawing. It has a halo to stay readable, and `center()`
leaves room for it. The label settings match node labels: `labelpos`
(`"auto"`, or a fixed `"top"`, `"bottom"`, `"left"`, `"right"` or
`"center"`), `labelsize`, `labelcolor` (by default
a darker shade of the fill), `labelshape` (`"pill"` or `"box"` puts a
background behind the text), `labeloutline` (the halo) and
`labelvisible`. `field >> hull(label=true)` (or `encircleBy(field, label=true)`) names each shape after its
group's value, and `label="Dept {}"` puts the value into a text:

```python
c = encircle(dept == 'dept3', label="Department 3")
c.labelshape = "pill"
c.labelpos = "bottom"
dept >> hull(label=true)                      # each shape named after its department
dept >> hull(label="Dept {}", labelsize=1.5)
getConvexHulls().labelsize = 1.2            # every shape at once
```

The list `encircleBy` or `getConvexHulls()` returns passes a setting on to
each shape in it, so `shapes.labelshape = "pill"` changes them all.

**On the canvas.** Click inside a shape to select its nodes (Shift adds
them to the selection); while they are selected, dragging the shape moves
them all. Drag a shape's label to put it somewhere else: that pins it
(`h.labelat = (dx, dy)`, from the middle of the shape) until you choose a
side again with `labelpos`. Right-click a shape or its label for a menu:
a color, **Rename…** (or *Add a label…*), **Select its nodes**, its shape,
its label's side, **Hide** (*Edit → Show hidden shapes* brings hidden
shapes back) and **Delete**. Leaving the name empty in **Rename…** removes
the label. To draw a shape around nodes
you have selected, right-click one of them and choose **Encircle**. Each of
these runs as a command you can undo, such as `getConvexHull(7).label =
"Core"` or `removeConvexHull(7)`, where 7 is the number the shape prints
as (`<ellipse 7 'Core': 12 nodes>`).

A shape printed in the console, such as `b` or the list `encircleBy`
returns, is linked like a set: hovering it highlights the shape and its
nodes, and clicking it selects the nodes.

Any set can draw its own shape with `.encircle(...)`, which takes the same
settings. Calling it again on the same nodes changes that shape rather
than adding a second one, and only the settings given change. With
`visible=false` the shape is hidden but kept, so it can come back:

```python
(dept == 'dept3').encircle("blob")
(dept == 'dept3').encircle(strokecolor=red, strokewidth=2)   # the same shape, restyled
(dept == 'dept3').encircle(visible=false)                    # hidden
(dept == 'dept3').encircle(visible=true)                     # and back
```

Given a query as a string, the shape is *live*: its nodes are whatever
the query matches after each command, so nodes join and leave it as their
fields change. Only plain queries can be live (names, fields, comparisons,
`&`, `|`, `not`), not calls:

```python
h = encircle("dept == 'dept3'", "blob")
(dept == 'dept4').dept = 'dept3'          # the blob grows to take them in
h.query
removeConvexHulls()
```

![Hulls around three departments.](img/hulls.png){width=75%}

![The three shapes: `shape="hull"` (the default), `"box"` and `"ellipse"`.](img/enclosures.png){width=75%}

**Lombardi-style edges.** The artist Mark Lombardi drew networks with
circular-arc edges that leave each node at evenly spaced angles.
`lombardiEdges()` bends the edges into such arcs without moving any node,
choosing each arc so that every node's edges are spread as evenly as
possible; `lombardiLayout()` also places the nodes (a spring embedder with an
extra force that turns edges so both ends can agree on an arc). Both return
`lombardiness()` before and after: 100 means every node's edges leave it at
equal angles. Each edge's bend is its `arc` field (degrees; 0 = straight),
which you can also set yourself; `straightenEdges()` undoes it (and any other
curving: routed or bundled edges and `curvedEdges(true)`).

`lombardiEdges(live=true)` (*View → Edges → Round edges (Lombardi)*) keeps
the drawing Lombardi while you edit it: dragging a node refits the arcs of
its edges as it moves, so its fan and its neighbors' fans stay even. Each
arc keeps its side while that side still works, so arcs flip only when they
must.
The new arcs are part of the move, so one undo puts back both;
`lombardiEdges(live=false)` stops refitting and keeps the arcs.

```python
makeSample("petersen")
lombardiEdges()          # e.g. (58.7, 83.2)
lombardiLayout()
straightenEdges()
makeFromGDF("sample.gdf")   # back to the sample graph
```

**Drawing on the display.** `drawLine`, `drawText`, `drawRect` and
`drawCircle` put plain marks on the display, in graph coordinates (the same
as node `x` and `y`; a node's center is `n.x + n.width/2`,
`n.y + n.height/2`). Lines and shapes go under the graph and text over it;
all of them zoom with the graph, are saved with the session and appear in
exports. Each returns the drawing, and `.remove()` takes it away;
`clearDrawings()` removes them all.

```python
drawLine(0, 0, 400, 0, style="dashed")             # a guide line
drawLine(0, 40, 400, 40, color=red, width=3, arrow=true)
drawText(200, -30, "upstream", size=20)
drawRect(-20, -60, 440, 120, fill="255,220,0,40", lineWidth=0)
c = drawCircle(200, 200, 80, style="dotted")
c.remove()
clearDrawings()
```

`color=` defaults to the theme's text color; `style=` is `"solid"`,
`"dashed"` or `"dotted"`; `fill=` fills a box or circle (use a color with
alpha for a translucent one); `anchor=` places text by its `"start"`,
`"middle"` or `"end"`.

A drawing can be pinned to a node, an edge or a shape from `encircle`, so it
moves with it through layouts and dragging: `drawText(n, "hub")` writes a note
just above the node (`drawText(a - b, "busy")` just above the middle of an
edge), and `on=` measures any drawing's coordinates from the middle of a node,
edge or shape. A drawing's settings can be changed after it is made, and
`getDrawing(7)` finds the one numbered 7:

```python
hub = g.nodes[0]
note = drawText(hub, "the hub")                    # follows the node
drawLine(60, -60, 12, -12, arrow=true, on=hub)     # an arrow pointing at it
note.text = "the busiest node"
note.color = red
note.move(0, -10)
```

The **Note** tool (under **Edit**) does this with the mouse: click to write a
note (clicked on a node or an edge, it is pinned to it), or drag to draw an
arrow from the note to what it points at (pinned to the node or edge it ends
on). With the Select tool, drag a note
or drawing to move it, and right-click it to edit its text, color, size or
line style, or to delete it.

## 12.3 The display

- **Theme**: GUESS starts in *Dark*. *Edit → Settings → Appearance → Theme*
  switches to *Light* or *Automatic* (follows your system), and remembers the
  choice. The graph's background follows the theme, unless you set one there
  (*Own background color*) or with `setDisplayBackground(black)`. That
  changes only the graph: its labels and default colors switch to suit a
  light or dark background, while the console and toolbar keep the theme. `setDisplayBackground(None)` follows the
  theme again.
- **Edges**: *View → Edges → Curved edges* or `curvedEdges(true)`.
  Directed edges bow clockwise from source to target, as in Gephi, so a→b
  and b→a separate. Undirected edges, on graphs of up to 150 edges, each
  bow to the side that crosses fewer edges and nodes; on bigger graphs they
  all bow the same way on screen, so a hub's edges mirror each other.
  `setEdgeColorMode("mixed")` draws each edge in the colors of its two ends.
- **Several edges between two nodes**: by default they fan out as curves (at
  most 40% of the edge's length to each side, so many edges squeeze
  together), and several self-loops on a node nest. `multiEdges(style)` draws
  them another way. Only the drawing changes; queries, degrees and the table
  still see every edge (`groupEdges()` is the one that merges them in the
  data):

  | style | draws each pair as |
  |---|---|
  | `"fan"` | curves spreading out (the default; `maxSpread=` the widest bulge as a share of the length) |
  | `"lanes"` | straight lines side by side, like rail tracks |
  | `"merge"` | one edge, as wide as its edges together, in their most common color |
  | `"stripes"` | one band made of each edge's color and width |
  | `"badge"` | one edge with the number of edges in a bubble |
  | `"ticks"` | one edge with a tick per member, placed along it by `at=` (a number or date field; earliest at the source end) |

  ![The six styles on three pairs with 4, 3 and 2 edges (work in red, home in blue) and three self-loops on the bottom node. The ticks are placed by date over all edges, so the top pair's early dates sit near its source end.](img/multiedges.png){width=90%}

  `order=kind` puts edges with the same value in the same lane on every pair
  (fan, lanes, stripes). `expand="click"` opens a merged pair into a fan when
  you click it (click again to fold it); `expand="hover"` while the pointer is
  on it. The hover tip of a merged pair says how many edges it stands for.
  Lanes, merge and stripes stay on the graphics card.

  ```python
  multiEdges("lanes")
  multiEdges("merge", expand="click")
  multiEdges()                              # back to the fan
  ```
- **Labels**: `labelOutlines()` draws labels with a halo so they read on any
  background. `hideOverlappingLabels()` drops labels that would collide,
  keeping the bigger nodes' labels. `edgeLabelsAlong()` turns edge labels to
  run along their edges.
- **Label font**: `labelFont("Georgia")` draws labels (and `drawText`) in
  another font, with fallbacks after commas (`labelFont("Avenir, Helvetica,
  sans-serif")`); `weight="bold"` or a number from 100 to 900. Any font
  installed on the computer works; `serif`, `sans-serif` and `monospace`
  always do. SVG exports use the same font. `labelFont()` goes back to
  Helvetica. `listFonts()` lists the common fonts this computer has (a
  browser can't list every installed font, so it checks a list by
  measuring); `listFonts("Lato", "Fira Code")` checks those. In Chrome and Edge,
  *Edit → Settings → Appearance → Labels → List installed fonts* lists every
  font on the computer (the browser asks your permission once), with a
  preview; saving runs `labelFont`.
- **Big graphs**: plain nodes (circles, ellipses, boxes, rounded boxes) and
  straight edges, solid or the default taper of a directed edge, are drawn by
  the graphics card, so a hundred thousand of them redraw in a few hundredths
  of a second. Pie charts, images, polygon shapes (triangles and the like),
  curved or bent edges, self-loops, line styles and arrowheads are drawn the
  slower way, a node or edge at a time; on a big graph, keep them to the few
  elements that need them. Setting a field on a whole set at once
  (`g.nodes.color = red`) is much faster than a loop over the nodes.
- **Density map**: `densityMap()` shades the space under the graph by how
  crowded it is with nodes, and draws contour lines around the dense areas.
  `densityMap(sales)` weights each node by a numeric field instead of
  counting it once. `radius=` is how far each node spreads (default: from the
  node spacing), `levels=` the number of contour lines or a list of fractions
  of the peak (`levels=[0.25, 0.5, 0.75]`), `palette=` any palette,
  `heat=false` keeps only the lines and `lines=false` only the heat. It follows
  layouts and hidden nodes and is redrawn as nodes move.
  `removeDensityMap()` takes it away.
- **Drawing order**: a node or edge whose color, size, shape, label or
  visibility changes is drawn on top of the others (edges stay under nodes),
  so what you just changed isn't hidden. Moving a node doesn't raise it.
  `raiseChanged(false)` or *View → Bring changed elements to the front*
  keeps the order fixed.
- **Background image**: `setBackgroundImage("map.png", x, y)` puts an image
  under the graph (a map, say), and `removeBackgroundImage()` takes it away.
- **Arrows**: `overrideArrowLength(12)`, `overrideArrowWidth(6)`.

**How directed edges show direction.** By default a directed edge is drawn
*tapered*: wide where it leaves its source, narrowing to a point at its
target, with no arrowhead. This follows Holten and van Wijk's user study of
directed-edge drawings ("A User Study on Visualizing Directed Edges in
Graphs", CHI 2009). Tapered edges were read fastest and most accurately. A
dark-to-light intensity ramp came next. Standard arrowheads did worst, being
cluttered where many edges meet a node. Adding a second cue, such as taper
plus color, did not help, so GUESS uses one cue at a time.
`directedEdges(style)` switches between them:

```python
directedEdges('taper')    # the default: wide at the source, a point at the target
directedEdges('fade')     # dark at the source, light at the target
directedEdges('arrow')    # lines with arrowheads
```

The same choices are under *View → Edges*. The setting is saved with a
session and applies to HTML export. An edge's own `arrowhead` still applies,
and so does a line style that shows direction by itself (`taper`, `fade`,
`gradient`, `flow`). Styles that can't show direction (`dashed`, `dotted`
and the like) keep an arrowhead.

**Line styles and arrowheads.** Each edge has a `linestyle` and, when it is
directed, an `arrowhead`:

```python
g.edges.linestyle = 'dashed'          # every edge; e.linestyle for one
g.edges.arrowhead = 'swept'
directed >> linestyle                 # a style per value, the most common first
arrowheadBy(directed)
```

- `linestyle` is `solid` (the default), `dashed`, `dotted`, `taper` (wide at
  the source, a point at the target, so direction shows without arrows),
  `wave`, `double`, `fuzzy`, `gradient` (the source node's color fading to
  the target's), `fade` (dark to light along the edge) or `flow` (dashes
  moving from source to target; still, if your system asks for less motion).
- `arrowhead` is `triangle` (drawn when `directedEdges('arrow')` is set),
  `swept`, `open`, `diamond`,
  `circle`, `tee` or `none`.
- In the *Style* panel, *Line style* and *Arrowhead* give each value of an
  edge field its own style. SVG export draws them all, and flow edges keep
  moving in the SVG. DOT files' `arrowhead` and `style` (dashed, dotted,
  tapered) are read and written.
- Curved, weighted flows: `curvedEdges(true)`, `g.edges.arrowhead = "swept"`,
  `weight >> width(0.5, 7)` and `weight >> color(lightgray, '50,70,90')`.

![Line styles (left) and arrowheads (right).](img/edgestyles.png)

**Edge marks.** A small glyph on an edge can say what kind of edge it is,
without color or a label, so it survives grayscale printing and leaves color
free for something else:

```python
addEdgeField('kind', 'STRING', 'bond')
for i, e in enumerate(g.edges): e.kind = ['bond', 'spring'][i % 2]
kind >> edgemark                       # a mark per value: dot, square, diamond ...
kind >> edgemark({'spring': 'circle'}) # the listed values only
freq.bin(3) >> edgemark                # ordered values: tick, ticks2, ticks3
g.edges[0].markat = 0.25               # a quarter of the way from the source
legendFor(kind)                        # the rows show the marks
```

- `edgemark` is `none` (the default), `dot`, `circle` (hollow), `square`,
  `box` (hollow), `diamond`, `triangle`, `tick`, `ticks2`, `ticks3`, `slash`,
  `slash2`, `cross`, `bar`, `arrow`, `chevron`, `chevron2` (these point
  toward the target, a way to show direction away from the crowded ends) or
  `reverse` (toward the source).
- `markat` is where along the edge, from 0 (the source) to 1 (the target);
  the mark stays clear of the nodes and the arrowhead. `marksize` scales it,
  and `markcolor` colors it (by default, the edge's color).
- `edgeMarkBy(kind, marks=[...])` is the command the pipe runs.
- Marks follow curved and bent edges, and appear in SVG, PDF, TikZ and HTML
  exports and in legends.

![Every edgemark, at marksize 1.8. The arrow, chevron and reverse marks point along the edge.](img/edgemarks.png)

![The four edge color modes, with gray edges between red, blue and green nodes.](img/edgecolormodes.png){width=70%}

![Dark theme, with dept >> color, name >> label and hideOverlappingLabels().](img/dark.png)

## 12.4 Labels inside nodes, positions and sizes

A node's `labelpos` says where its label goes. `inside` fits the label into
the node: it wraps long labels onto several lines when the node is tall
enough, shrinks the text down to about half size, and finally shortens it
with "…". The text is black or white, whichever reads better on the fill
(unless `labelcolor` is set). Styles 4–6 always put the label inside.
`outside` lets GUESS choose a side for each label, bigger nodes first,
avoiding other nodes and labels.

```python
g.nodes.labelvisible = true
g.nodes.labelpos = "outside"              # a free side for each label
(dept == "dept3").labelpos = "inside"
fitNodesToLabels(dept == "dept3")         # or: grow nodes to fit their labels
pagerank >> labelsize(0.8, 2)             # bigger labels for important nodes
for e in (freq > 150): e.label = str(e.freq)
(freq > 150).labelvisible = true
edgeLabelsAlong()
```

The Style panel sets the same things: map *Label* with a position, or *Label
size* to a number.

`labelrotation` turns a label, in degrees clockwise. A label on the right
(the default, or `outside`) then points out from its node at that angle,
which suits circular and radial layouts: labels on the left half are
flipped so that none reads upside down. Labels in other positions turn in
place. A label inside a node is turned and then fitted at that angle, so
`labelrotation = 90` runs a label up a tall, narrow node at full size.

```python
import math
circleLayout()
g.nodes.labelvisible = true
cx = sum(n.x for n in g.nodes) / len(g.nodes)
cy = sum(n.y for n in g.nodes) / len(g.nodes)
for n in g.nodes:                          # each label points away from the centre
    n.labelrotation = math.degrees(math.atan2(n.y - cy, n.x - cx))
(dept == "dept3").labelrotation = 0        # level again
```

![Labels around a circle, each turned by `labelrotation` to point away from the centre.](img/labelrotation.png){width=70%}

![The six label positions (`labelpos`). For `outside`, GUESS picks the side.](img/labelpos.png){width=55%}

**Finding room for labels.** Labels placed `outside`, and edge labels (which
slide along their edge), are placed to avoid other labels, nodes and edges:

- `labelPlacement("candidates")` (the default) tries 16 positions around each
  node, biggest nodes first, then moves the labels that still collide.
- `labelPlacement("particles")` also searches further out, ring by ring, and
  draws a thin leader line to labels it places away from their node. It keeps
  labels off edges best.
- `optimizeLabels(2)` polishes the positions by simulated annealing for two
  seconds and keeps the result (until the graph is replaced or the method
  changes). Labels at the default `right` become `outside` first, so a label
  lying on an edge moves to a clear side when there is one (right is still
  preferred); labels you put `left`, `above` and so on stay. The status bar
  reports how much it improved; *View → Labels and tooltips → Place labels to
  avoid overlaps* runs it. Use it before exporting a figure.
- `constantLabelSize()` keeps labels the same size on screen as you zoom.
  Each label appears once there is room for it and stays as you zoom further
  in, so zooming in reveals more labels. `constantLabelSize(size=14)` sets
  that size in pixels (10 by default), for presentations and apps.

On the sample graph with every label shown, placing them `outside` cuts
label overlaps by about two thirds and edges crossing labels by about the
same; particles all but removes the edge crossings.

## 12.5 Settings

**Edit → Settings…** (Cmd/Ctrl+,) holds your own preferences: the ones
that belong to you and this browser rather than to a graph. They are
remembered between visits and are not saved in sessions. The groups are
listed on the left (click one to go to it); the settings are on the right,
each with a short description. Type in *Search settings* to keep only the
settings whose name or description matches. Nothing changes until you
press *Save*; *Cancel* leaves everything as it was.

![Edit → Settings: groups on the left, settings on the right, and a search box.](img/settings.png){width=75%}

| Group | Setting | What it does |
|---|---|---|
| Appearance → Theme | Color theme | *Dark* (the default), *Light*, or *Automatic* to follow the system |
| | Own background color | draws the graph on a color of your choice; saving runs `setDisplayBackground(...)` (undoable, saved with the session). Only the graph changes: labels and default colors suit a light or dark background, while the console and toolbar keep the theme |
| Appearance → Labels | Font, Weight | the label font, with a live preview; saving runs `labelFont(...)`. In Chrome and Edge, *List installed fonts* offers every font on the computer (the browser asks permission once) |
| Appearance → Hover lines | Show hover lines | lines joining names in the console output, and the bars, slices and dots of charts, to their nodes and edges while you point at either (also *View → Hover lines*) |
| | Bundle lines, Line, Width, Color | lines sharing an end run together and fan out; dashed, dotted, solid or dash-dot; width; color |
| Console → Code cell | Vim keys | vim bindings in the code cell |
| | Editable values in the last command | click a value in the last command to change it (section 14) |
| | Show hidden commands | show the cells for node moves and cluster lassos |
| | Code font | the font for code: any installed font (*List installed fonts* in Chrome and Edge), or a Google Fonts link such as `https://fonts.googleapis.com/css2?family=Fira+Code`; empty is JetBrains Mono, built in |
| | Code ligatures | draw `->`, `<->`, `>=`, `!=` as single symbols in fonts that have them; on by default |
| Assistant → Language model | Provider, Address, Model, Key | the model that helps write Gython (section 2.4) |

What belongs to a graph, such as its background, label font, curved edges
or label outlines, is set with commands and saved with the session; the
settings that run a command (background, font) show it in the console.
`labelFont`'s font name, like other values in the last command, is
clickable: it lists the fonts found on this computer, each shown in its own
font.

```python
setDisplayBackground("#f4ecd8")   # cream: labels turn dark, the app keeps its theme
labelFont("Georgia")              # then click "Georgia" to pick another font
listFonts()                       # the common fonts this computer has
setDisplayBackground(None)        # back to the theme's background
labelFont()
```

\newpage

# 13. Direct manipulation

The mouse does more than pan and zoom. *Help → Mouse and gestures* shows all
of this with pictures, and a tip appears the first time a gesture becomes
useful.

## 13.1 Looking

| gesture | does |
|---|---|
| drag the background, two-finger scroll, or the arrow keys | pan |
| wheel, pinch, or + and − | zoom |
| double-click the background, or 0 | fit the graph |
| hover a node or edge | its label at once, then (after a moment) all its fields; an edge rings its two endpoints |
| click a node | select it, and focus on it and its neighbors (click again or Esc to clear the focus) |
| double-click a node or edge | zoom to it |
| hover a node or edge in the console output | highlight it in the graph; click to select and zoom to it |
| hover a node, a table row, a legend row or a chart bar | mark everywhere else it appears: console output, table rows, legend rows and chart bars |
| View → Overview map | a small map of the whole graph in the bottom-right corner, with a box around the part in view: click or drag in the map to move there, scroll over it to zoom. Useful for finding your way around a large graph while zoomed in (off until you turn it on; remembered). `overviewMap()` and `overviewMap(false)` do the same from code |
| View → Hover lines | while hovering, also draw lines joining the names in the console output, and chart marks (bars, slices, dots, ribbons), to their nodes and edges in the graph (off until you turn it on; remembered). Pointing at a bar joins it to its nodes; pointing at a node joins it to the bar that holds it. Lines sharing an end are bundled; Edit → Settings → Appearance → Hover lines sets bundling, the line (dashed, dotted, solid, dash-dot), its width and color |

![Hover lines: pointing at the list sortBy(degree)[-8:] joins it to its eight nodes, bundled where they leave the text.](img/hoverlines.png)

![The overview map, bottom right: zoomed in on one node's neighbors, the box shows where they sit in the whole graph.](img/overviewmap.png)

![Hovering an edge rings both endpoints.](../../web/public/help/hover-edge.png){width=60%}

The tooltip comes in two stages: the label straight away, so it doesn't
get in the way as you sweep across the graph, and every field (with the
code that last changed the element) once you stay on it for a moment. To
see some fields at once, pick them in *View → Labels and tooltips → Hover fields…* or name them:

```python
hoverFields(dept, degree)               # node fields; edge fields go to edges
hoverFields(nodes=["dept"], edges=["weight"])
hoverFields()                           # back to the label only
```

Hovering a hidden node or edge somewhere else (the console output, the
table, a chart) draws a ghost of it in the graph, a dashed outline, so you
can see where it is.

## 13.2 Selecting

| gesture | does |
|---|---|
| click a node | select just it |
| Shift-drag | box select (also starting on a node) |
| Alt/Option-drag | lasso select (from a node with Select: drag out a new edge) |
| Cmd/Ctrl with a box or lasso | add to the selection |
| Shift-click or Cmd/Ctrl-click a node | add it to (or remove it from) the selection |
| Cmd/Ctrl+A | select every visible node |
| Shift+arrow keys | nudge the selected nodes (one undo step) |
| Esc, or click the background | clear the selection |
| Esc while dragging | cancel the drag |
| right-click | a menu for the node, the edge, or the whole selection |
| Delete or Backspace | remove the selected nodes (also *Edit → Delete selected nodes*, or *Delete* in the right-click menu); undo brings them back |

The pointer shows what a click or drag would do before you press:

- With **Select**, it's the arrow over a node or edge, and the hand over
  the background (a drag pans).
- Holding **Shift** or **Alt/Option** over the background turns it into +
  (a drag draws a box or a lasso).
- The Path, Heat and Brush tools show + over the background and the
  pointing hand over a node they can act on.
- The Lens and Cluster tools show +.

![A lasso selection (Alt/Option-drag).](../../web/public/help/lasso.png){width=60%}

The selection is `sel` in the console (section 5.4). Selecting writes no
code, so the commands that act on the selection name its nodes instead: the
right-click menu writes `(v1, v2, v3).color = red`, and the Edit and Layout
menus write `showOnly((v1, v2))`, `collapse(…)`, `subgraph(…)`,
`select(ninverse(…))`, `radialLayout(v3)` and `treeLayout(v3)`. Delete writes
`remove(v1, …)`. Your history then replays without the selection. *Clear
selection* (Esc) writes no code, and *View → Fit graph* runs `center()`.
*Assign to variable…* runs a cell such as `mine = (v1, v2, v3)`.

A few things write no code at all: selecting (box, lasso, click), turning
the Lens on and off, scrubbing the timeline (*Keep* records the moment) and
moving the History slider.

## 13.3 Dragging with meaning

Dragging a node moves it, and the selection moves with it if the node is
selected. Each drag is recorded as an ordinary command, such as
`v12.x = 310.5; v12.y = -42`. It is one undo step, and `history()`,
`saveHistory()`, `log()` and notebook export include it, so a saved
script puts the nodes back where you left them. To keep the console readable,
these commands are hidden. *Edit → Settings → Console → Show hidden commands* shows
them (node moves and cluster lassos).

After some commands, a drag also *means* something. GUESS knows
what the arrangement on the screen stands for, so it can turn your drag into
the change you meant:

- **Reordering a circle.** After `circleLayout()`, nodes slide around the
  circle and the others make room. Dropping runs `ringMove(node, position)`.
- **Adding an edge.** Alt/Option-drag from one node to another adds an edge.
- **Editing values.** After `scatterLayout(x, y)`, dragging a node changes its
  two fields.

![Alt/Option-drag between two nodes adds an edge.](../../web/public/help/edge.png){width=55%}

![After scatterLayout(cost, value), dragging a node changes its two fields.](../../web/public/help/scatter.png){width=55%}

![After circleLayout(), a dragged node slides around the ring and the others make room.](../../web/public/help/ring.png){width=60%}

Each of these drops appears in the console as a visible command (for
example `ringMove(v128, 4)`). So you can see what happened, undo it, or
copy it into a script.

## 13.4 The click tools

The tools next to the menus turn clicks into commands. Each is an icon
drawn from nodes and edges; hover one for its name and what it does. The
pressed tool is drawn in the accent color.

- **Select** (a node with its neighborhood; the default) is everything above.
- **Path** (a route through nodes): click two nodes to color a shortest path between them.
- **Heat** (rings of nodes): click a node for a heat map of the distance from it: red near
  it, through violet, to blue for the farthest (gray: unreachable).
- **Brush** (under **Edit**, section 13.7): click nodes, edges or shapes to give them the
  Brush's fields (color, size, shape, width, label style), ticked in the Properties panel's
  Brush section. Shift-click paints the neighbors too.
- **Lens** (a circle with labels beside it; or press **L**, which switches between Select and Lens): an
  excentric labeling lens. A circle follows the pointer, and
  the labels of the nodes under it are listed beside it, each joined to its
  node by a line, in their nodes' colors (Fekete and Plaisant 1999, extended
  by Bertini, Rigamonti and Lalanne 2009). The wheel resizes it and
  Shift+wheel scrolls long lists. A bar chart under it counts the nodes by
  color. Click to pin it: then click a label to select its node (Shift-click
  adds or removes), click the bars to show only some colors, and *Select N*
  selects everything shown. Esc releases it. Hover popups are off while the
  lens is on. `excentricLens(radius=80,
  autoSize=true)` turns it on from code; with `autoSize` it grows over sparse
  areas and shrinks over dense ones.
- **Pause display** (*View → Pause display*, or `pauseDisplay()`): stops
  updating the graph view while you work on a large graph. Layouts stop
  animating and nothing is redrawn; the console works as usual. Resume (the
  button over the view, or `pauseDisplay(false)`) sends everything that
  changed in one go and fits the view if a layout asked to. On a
  20,000-node graph this makes a layout about 10% faster, and keeps the page
  responsive while it runs.
- **Fisheye lens** (the toolbar's Fisheye button, or
  `fisheyeLens()`): a graphical
  fisheye (Sarkar and Brown 1992; Pajek's FishEye) that works with any tool.
  Nodes near the pointer spread apart and those farther away crowd together;
  edges and labels follow. A node at normalized distance u from the focus is
  drawn at (d+1)u/(du+1), d being `distortion` (default 3). `mode="polar"`
  distorts by distance from the focus, `mode="cartesian"` along x and y
  separately, keeping rows and columns straight. `radius` limits it to that
  many pixels around the focus (default 250; 0 = the whole view),
  `sizes=true` also enlarges nodes, and `focus=Medici` or `focus=(x, y)` pins
  the focus. Only the display changes: x, y, layouts and the selection are
  untouched, and a node dragged under the lens lands where you drop it.
  `fisheyeLens(false)` turns it off.
- **Cluster** (a hull around nodes, under **Edit**): label clusters by hand. It first asks which field to use:
  `cluster`, or `cluster1`, `cluster2`, … when that is taken. The field is
  made if it doesn't exist. If you name one that already has values, it asks
  whether to clear it (`g.nodes.cluster = None`, undoable) or keep the values
  and add to them. Then
  every lasso you draw puts the nodes it catches in the next cluster: 1,
  then 2, and so on. Type in *next id* to choose a number or a name
  yourself (`a7` is followed by `a8`). Plain drag draws a lasso, shift-drag
  a box, and Space-drag pans. While the tool is on, labeled nodes show in
  their cluster's color and the rest are gray. The bar counts the clusters,
  the labeled nodes and those left: hover *left* to highlight them, click
  it to zoom to them. A new lasso moves the nodes it catches to the new
  cluster, even if they had one. Untick *relabel* to make it skip labeled
  nodes, so quick lassos can overlap.
  Cmd/Ctrl-drag, or clicking a node, adds to the last cluster. *Color by
  it* runs `cluster >> color`; *Done* or Esc ends the tool.

![The Path tool: two clicks color a shortest path.](../../web/public/help/path.png){width=55%}

![The Heat tool: distance from the clicked node, red near it to blue far away.](../../web/public/help/heat.png){width=55%}

Each click runs a command in the console
(`shortestPath(v1, v14).color = orange`, `heatMap(v3)`,
`setStyle(v5, color=red)`, or `setStyle(egoNetwork(v5, 1), color=red)` with Shift), so you can
edit it and run it again. A color is written as its name when it has one
(`red`), otherwise as `"#rrggbb"`. The Path tool's color is set in *Edit → Settings → Tools*. The
Cluster tool's lassos run `labelCluster(["v1", "v7", …], 3, "cluster")`
as hidden cells, like node drags: they can be undone, and `history()` and
`saveHistory()` include them.

## 13.5 Responding to clicks in code

You can also attach your own code to the mouse:

```python
graphevents.clickNode = lambda n: center([n] + n.getNeighbors())
graphevents.mouseEnterNode = lambda n: setattr(n, 'labelvisible', true)
graphevents.mouseLeaveNode = lambda n: setattr(n, 'labelvisible', false)
```

The events are `clickNode`, `clickEdge`, `shiftClickNode`, `shiftClickEdge`,
`altClickNode`, `altClickEdge`, `ctrlClickNode`, `ctrlClickEdge` (Ctrl, or
Cmd on a Mac), `doubleClickNode`, `doubleClickEdge`, `mouseEnterNode`,
`mouseLeaveNode`, `mouseEnterEdge` and `mouseLeaveEdge`. A handler replaces
what that click does by default (selecting, adding to the selection, Alt's
copy into the console, double-click zoom and expand); the clicks you leave
alone keep their defaults. The first click of a double-click is still a
click. Setting one to `None` turns it off. For example, a page for each node:

```python
addNodeField("url", VARCHAR, "")
v1.url = "https://en.wikipedia.org/wiki/Graph_theory"
graphevents.doubleClickNode = lambda n: openURL(n.url) if n.url else center(n)
def redNeighborhood(n):
    egoNetwork(n, 1).color = red
graphevents.ctrlClickNode = redNeighborhood
```
 `vf.defaultNodeHighlights(false)`,
`vf.defaultNodeZooming(false)`, `vf.defaultEdgeHighlights(false)` and
`vf.defaultEdgeZooming(false)` turn off the built-in hover highlight and
double-click zoom. Do this when your own handlers should be the only thing
that happens. `lastClick()` gives the last place clicked, as `(x, y)` in
graph coordinates.

You can add items to the right-click menu, too:

```python
def paintRed(n):
    n.color = red

item = NodeEditorPopup.addItem("Paint red")
item.menuEvent = paintRed
```

`EdgeEditorPopup` adds to the edge menu and `GraphElementPopup` to both. When
several things are selected, the function receives the selection.

## 13.6 How the selection and the hover highlight look

`selectionStyle()` and `hoverStyle()` change how the selection and the
hover highlight are drawn. They change only the display, not your nodes'
colors or sizes. Both can be undone and are saved with the session.

```python
selectionStyle(color=orange, width=3)   # the outline round selected nodes
selectionStyle(dim=0.15)                # fade everything not selected
selectionStyle(hideLabels=true)         # and hide its labels
hoverStyle(color=yellow, dim=0.15)      # fade the rest while pointing at something
hoverStyle(neighbors=false)             # ... the hovered node's neighbors too
selectionStyle()                        # back to the defaults
hoverStyle()
```

`dim` is the opacity of the rest, from 0 (hidden) to 1 (no fading);
`dim=true` means 0.15. Settings you leave out keep their values. An edge
stays bright when both its ends are selected. By default a hovered node's
own edges and neighbors stay bright too. The hover highlight is the same one
you see when pointing at nodes in the console, a table or a chart, so the
fading follows those as well.

For anything else, `onSelect(fn)` runs your own function each time the
selection changes, with the selected nodes and the rest:

```python
def look(sel, rest):
    sel.color = red
    sel.labelvisible = true
    rest.labelvisible = false

onSelect(look)
```

What the function changes is put back before it runs again and when the
selection is cleared, so it behaves like a highlight. A value that something
else changed in the meantime is left alone. `onSelect()` stops it and puts
things back. Unlike `selectionStyle`, these are real changes to the nodes:
they aren't undo steps, and a session saved while something is selected
keeps them. If the function fails, the console says so and its partial
changes are put back.

## 13.7 Edit mode: drawing and changing a graph by hand

![Edit mode: the Edit bar beside the graph, Properties on the left, and a cluster drawn with Ctrl/Cmd+G.](img/editmode.png){width=100%}

The **Edit** button (the pencil at the right of the toolbar) turns on Edit mode. A
bar of tools appears beside the graph, the console folds away to make room (it comes
back as it was when you leave; Ctrl+\` shows it at any time), and clicks and drags
change the graph. Every change is an ordinary command, run as a hidden cell: it can be
undone (Ctrl/Cmd+Z, or the undo button), it is in `history()`, and `saveHistory()`
writes it out.

**The tools** (hover for a description; the letter picks the tool):

![The Edit bar, from the top: Select, Add node, Add edge, Brush, Note, Cluster, Delete, Properties.](img/editbar.png){width=12%}

| Tool | Key | What it does |
|------------|----|------------------------------------------------|
| Select | V | click, Shift-click, box (Shift-drag) and lasso (Alt-drag) select nodes, **edges** and **shapes** |
| Add node | N | click empty canvas: `addNode("n12", x=…, y=…)` |
| Add edge | E | drag from node to node, or click one then another (a chain); hold or right-click the button for undirected, directed or bidirected (Shift+E cycles) |
| Brush | B | click nodes, edges or shapes to give them the ticked fields of the Brush (`setStyle`) |
| Note | T | click to write a note, drag to draw an arrow |
| Cluster | C | each lasso labels the next cluster (section 13.4) |
| Delete | D | click a node or edge to remove it; Delete/Backspace removes the selection |
| Properties | P | the panel of the selection's fields |

![Hold or right-click Add edge to choose the kind of edge it draws.](img/edgekinds.png){width=45%}

**Drawing.** With Add edge, dragging from a node and letting go on empty canvas makes
a new node there, joined to the first. With Select, an edge grabbed near one end can be
dragged to another node: `reconnectEdge(e, old, new)` moves that end, keeping the
edge's direction and look. New nodes and edges take the look of the last one you
edited (`styleLike`), or of the stamp you picked (below).

![Dragging the end of edge a–b from b to c. The circle around c shows where it will land.](img/reconnect.png){width=50%}

**Properties** (P, or *View → Panels → Properties panel*) shows the fields of everything
selected, under *Look*, *Label*, *Position* and *Data*, with plain names (hover one
for its Gython name: *outline color* is `strokecolor`). A field whose values differ
says *mixed*; a value typed or picked is set on everything selected, as one undo step
(`(v1, v2).color = red`, or `sel.color = red` for more than eight items). Colors have a
picker that shows the change as it moves; shapes, label positions, line styles and
arrowheads are lists; width and height are locked together (the link button). Drag a
number's name sideways to change it, or press ↑/↓ in its box (Shift: ten steps). With
one node selected, its **name** can be changed: `renameNode(v1, "hub")` renames the
variable too, refuses a name a node or command already has, and a label that was the
name follows it. *Add field…* makes a new field (text, number or yes/no) with a value
for the selected. The **eyedropper** beside a field copies that field from the next
node, edge or shape you click (it shows the value under the pointer first; Shift-click
keeps sampling; Esc stops).

**Stamps.** Right-click a node or edge → *Save as stamp* keeps its look (color, shape,
size, outline and label style; for an edge its color, width, line and arrowhead), shown
as a small picture under *Stamps* in Properties. Click one: the selected nodes (or
edges) take that look, and so does every node (or edge) you draw until you pick *last*
again. The × on a stamp removes it. Stamps are kept in this browser, like the Brush.

![Stamps in the Properties panel: three node looks and two edge looks. *last* (outlined) means the look of the last item edited.](img/stamps.png){width=50%}

**The Brush** (B) paints with a set of fields rather than one: tick color, size, shape,
outline, edge width or label fields in its section of Properties, set their values (or
load them all from an item with its eyedropper), then click, Shift-click (with the
neighbors) or drag a box over what to paint: `setStyle(sel, color=red, size=12)`.
On a shape it sets the color, outline and label fields.

**More with the selection** (the buttons in Properties, or right-click):

- *Duplicate* (Ctrl/Cmd+D): `duplicate(sel, dx, dy)` copies the nodes and the edges
  among them, a little down and to the right, and selects the copies.
- *New cluster* (Ctrl/Cmd+G): `labelCluster(sel, 4, "cluster")` and a live shape around
  cluster 4. Changing a node's cluster in Properties moves it in or out of the shape.
  With nothing selected, *Show clusters…* draws a shape around each group of a field
  (`encircleBy`) and *Remove all shapes* clears them.
- *Align…*: left, center or right edges, tops, middles or bottoms (`alignNodes`), or
  evenly spaced across or down (`distributeNodes`).
- *Select similar…* (S): a dialog of the fields that tell items apart (never x, y or the
  name, nor a field every item shares). Tick the ones to match; numbers can be matched
  within 10, 25 or 50%. It runs a query such as
  `select(g.nodes.where(lambda x: x.dept == v1.dept), edges=True)`.

![Select similar for one node: tick dept to select every node in the same department.](img/similar.png){width=55%}

**Labels and shapes.** Double-click a node or edge with a visible label (or press F2 or
Enter with one selected) to edit the label where it is drawn; Enter keeps it, Esc
doesn't. A click on a shape (a convex hull or cluster) selects the shape itself:
Properties then edits its look and label, and Delete removes it but not its nodes.
Double-click a shape to select its nodes instead.

**Esc** undoes one step of what you are doing (a pending edge, a tool, the selection)
and says which beside the pointer; it never leaves Edit mode. Messages such as
"Duplicate: select nodes first" appear beside the pointer too. On a touch screen, a long
press opens the right-click menu. Press **?** for the list of keys.

**Saved scripts and `sel`.** A selection made with the mouse is not a command, so when
a command uses `sel`, `saveHistory()` and `log()` first write the items it held,
`sel = (v1, v2, v3)  # the selection on the display`, and the script does the same when
replayed.

\newpage

# 14. The console, history and undo

| key / action | does |
|---|---|
| Shift+Enter, Cmd/Ctrl+Enter | run the cell (split at `# %%` lines into several) |
| Enter | a new line |
| Tab | complete commands, fields, nodes and attributes (a word also finds names it is part of: `layout` lists every layout), a command's options (`palette=`) and their values |
| ↑ / ↓ | move between the lines of the code; ↑ on the first line recalls the previous command, ↓ on the last line goes forward again, back to your unsaved code (kept, as are edits to recalled commands). With the start of a command typed (`color`), ↑ and ↓ step through only the commands that start with it; press Esc first if the completion list is open |
| Esc, or *Stop* | interrupt running code |
| Ctrl+L, or the console's ⋯ menu → *Clear console output* | clear the output (`history()`, `saveHistory()` and the exports keep the cells) |
| Shift+Cmd/Ctrl+F | find in the console output |
| `⋯` beside a cell's number | point at it for the cell's actions: |
| **Edit** (or double-click the code) | copy it into the working cell |
| **Run again** | run it again, as a new cell at the bottom |
| **Copy code**, **Copy output** | copy the cell's code, or its output as text |
| **Watch** | re-run it whenever the graph changes, or when you select nodes on the display (if the code uses `sel`) |
| **Pin** (a watched cell) | show its live output in a side panel, which stays in view as the console scrolls; close the panel to put it back |
| **Delete** | remove the cell from the console, `history()`, `saveHistory()` and the exports. What it did to the graph stays (`undo()` takes that back), so a saved script may then rebuild something different |
| `[n]` | click to hide the output, again to fold the cell to one muted line (to keep the console tidy), and again to open it; clicking a folded line also opens it. Hover it to highlight everything that cell changed |
| Cmd/Ctrl-drag into the input | carry something to the code as you write it: a node, edge or shape on the display (or the selection, from an empty spot), a node or set in a cell's output, a legend row, a chart's bar or point, or a cell's code (the part selected in it, else all of it). It drops where you let go, as the node's name, the set's query, or a new variable for a large set; Esc cancels. Alt-click inserts the same at the caret |
| `;` at the end of a line | don't print its value (`louvainClusters();`) |

*Edit → Settings → Console → Vim keys* switches the editor to vim bindings.

**Changing values in the last command.** The values in the most recent
command are underlined. Click one to change it, and the command is undone and
run again in place, as the same cell, with one step in the undo history:

| click on | you get | its range or choices |
|---|---|---|
| a color: `red`, `"#fa002a"` | a color picker | any color; one with a name is written by name |
| a number compared with a field: `(freq < 100)` | a slider | the field's smallest to largest value |
| a number given to a property: `.size = 3` | a slider | a range for that property (`size` 1–50, `labelsize` 4–48, …) |
| a command's number: `kCore(3)`, `beta=0.3` | a slider | guessed from the command's default |
| text compared with a field: `dept == 'dept4'` | a list | the field's values |
| a command's option: `multiEdges(style='fan')`, `palette="Set2"` | a list | the values Tab completion offers |
| a field given to a command: `freq >> color` | a list | the other fields of that kind |
| `true` / `false` | — | clicking switches it |
| `<`, `==`, … | a list | `<`, `<=`, `>`, `>=`, `==`, `!=`; only `==` and `!=` for text |
| `->`, `<-`, `<->`, `-`, `?` | a list | the other edge operators |

Only the last command can change this way, and only until something else runs
(a command, a node drag). Commands that do something undo can't take back,
such as saving, exporting, loading a graph or starting a timer, aren't
underlined. *Edit → Settings → Console → Editable values in the last command* turns this
off.

![Clicking 100 in the last command opens a slider over freq's range. Each move re-runs the cell in place.](img/livecell.png){width=75%}

Long results print compactly: a set of many groups (`groupBy(dept)`, the
communities from `louvainClusters()`) shows as a list of groups, each folded
to its label and first member, `[[dept0: v1, … +27 more], [dept1: v2, … +42
more], …]`, each linked to its members (see *Folding lists* and *Group
labels* below).

**Output formats.** You can choose how a value prints. Put `>> format`
after it to print it differently once:

```python
dept == 'dept1' >> table                  # a row per node: the node and its dept
(degree > 8) >> table(dept, degree, sort=degree)
groupBy(dept) >> table(sort='size')       # a row per group: label, size, members
groupBy(dept) >> summary                  # grouped by dept: 21 groups, sizes 1–52 (402 nodes)
dept == 'dept1' >> count                  # 43
dept == 'dept3' >> plain                  # v4, v5, v20, … as text, easy to copy
groupBy(dept) >> gallery                  # a small drawing per group, in a gallery panel
[[1, 0.8, 0.3], [0.8, 1, 0.4], [0.3, 0.4, 1]] >> heatmap   # a matrix as a chart, not a table
groupBy(dept) >> barchart                 # a bar per department, linked to its nodes
degree > 3 >> scatterplot[degree, betweenness]
degree > 1 >> histogram[betweenness]
```

The `>>` applies to the whole query, so `dept == 'dept1' >> table` needs no
parentheses. Between numbers, `>>` is still Python's shift.

The chart formats draw under the cell, as the other formats print there;
`inline=false` puts the chart in the dock instead, where it stays while
you work (`groupBy(dept) >> barchart(inline=false)`). The plot commands
(`plotHistogram`, `plotScatter`, ...) still use the dock.

**Views at the end of a pipe.** Any command can end a pipe: `x >> command`
is `command(x)`, and `x >> command(a, b)` is `command(x, a, b)`. `>> table`
prints in the console; `docked=true` opens the data table (*View → Data
table*) with just those rows instead. A field, or a list of fields, makes a
table of every node (or edge) with just those columns:

```python
freq >> table                                    # two columns: each edge and its freq
[degree, pagerank] >> table(sort=pagerank)       # node, degree, pagerank; highest first
(degree, pagerank) >> table(docked=true)         # the same in the data table, only those columns
g.nodes >> table(docked=true)                    # every node, in the data table
(degree > 8) >> table(docked=true, sort=degree)  # the hubs, busiest first
dept == 'dept1' >> table(docked=true)            # the whole query, as with >> table
```

The chart formats take fields too, and every option of the plot command
behind them, so a pipe never needs the longer name:

```python
degree >> histogram(log=true, bins=8)            # as plotHistogram(degree, log=true, bins=8)
[degree, pagerank] >> scatterplot(logX=true)     # as plotScatter(degree, pagerank, logX=true)
(degree > 3) >> scatterplot[degree, pagerank](yrange=(0, 0.02))   # just these nodes
degree >> scatterplot(ends=true)                 # degree at either end of each edge
{"model": [(1, 2), (2, 4)], "fit": [(1, 2.2), (2, 3.8)]} >> linechart(dashed=["fit"])
louvainClusters(seed=1) >> gallery               # a drawing per community
louvain_class >> gallery(order="name")           # the same, from the field
```

These commands read naturally after `>>`:

| pipe | does |
|---|---|
| `x >> select` | selects `x` |
| `x >> center` | zooms to `x` |
| `x >> showOnly` | hides everything else |
| `x >> remove` | removes `x` |
| `x >> collapse(...)`, `x >> expand` | collapses `x` into a group; expands groups |
| `x >> routeEdges(...)` | routes the edges among `x` around the nodes |
| `x >> exportCSV("x.csv")`, any `export…` | writes just `x` (nodes and the edges among them, or edges and their ends) |
| `v4 >> egoNetwork(depth=2)`, `v4 >> radialLayout` | a node's neighborhood; a layout around it |
| `dept >> circleLayout`, `dept >> zoomGroups`, `dept >> legendFor` | commands that take a field |
| `louvain_class >> exportPartition("c.clu")` | a field's values, for Pajek |

`saveState` and `morph` take a state name, not what is piped in, so after
`>>` they say so instead of saving a state named after a set; call them on
their own. `dept >> colorize` and `name >> labelBy` work, but `dept >> color`
and `name >> label` say the same thing.

**Chains.** Each `>>` passes something on to the next. A format passes on
what it showed; a command passes on what it returns, or, if it returns
nothing (a gallery, a layout), what was piped into it. After a query, the
first `>>` takes the whole query and the rest follow:

```python
(degree > 8) >> select >> table                  # select the hubs, then list them
degree > 8 >> select >> center                   # select the hubs and zoom to them
louvain_class >> gallery >> color                # a gallery, then color by the same field
louvainClusters(seed=1) >> collapse(show="hull") >> expand   # hulls, then open them again
dept == 'dept1' >> table >> collapse             # list department 1, then collapse it
```

**Choosing columns.** Square brackets after a format name the columns it
uses, the same as listing them in parentheses: `table["a", "b"]` is
`table("a", "b")`. Each format reads them its own way. `table[...]` shows
those columns, and `scatterplot[x, y]` plots y against x.
`linechart[x, y1, y2]` draws a line per y against x; with one name, it
plots that column against the first. `barchart[label, value]` takes the
labels from one column and the heights from another; `barchart[degree]`
after a set of nodes draws a bar per node. `histogram[col]` counts one
column, and `heatmap[a, b]` keeps just those rows and columns. Fields work
as well as names in quotes (`scatterplot[degree, pagerank]`), and options
still go in parentheses: `histogram(degree, bins=20)`. A result that
already prints as a table, such as `resolutionSweep()`, can be piped again:
`resolutionSweep(chart=false) >> linechart["resolution", "communities"]`.

| Format | Shows |
|---|---|
| `list` | the default: linked lists, `[v1, v2, …]` |
| `folded` | lists start folded, `[v1, … +27 more]`; one folded list per group |
| `table` | a table. For a set: a row per node or edge, with columns for the fields its query used (or `table(degree, dept)`). For groups: a row per group (label, size, members). For `dept.distinct`: a row per value, with its count. For a dict: a row per key. For one node: a row per field. `sort=` sorts by a field (or by `'size'`, `'count'` or `'label'`), largest first; add `descending=false` for smallest first |
| `summary` | one line: `12 nodes`, `21 groups, sizes 1–52` |
| `count` | just how many |
| `plain` | unlinked text, a line per group |
| `barchart` | a bar chart: a bar per group (`groupBy(dept)`, linked to its members), per value (`dept.distinct`), per node (`nodes >> barchart[degree]`), per key (`{label: number}`) or per record (`barchart["label", "value"]`); `horizontal=true`, `title=` |
| `linechart` | a line chart: numbers, `(x, y)` pairs, `{x: y}`, `{name: series}`, or a table of records (`linechart["x", "y1", "y2"]`; with no names, every numeric column against the first); `log=true`, `dots=true` |
| `scatterplot` | a scatter plot: nodes or edges and two fields (`scatterplot[degree, pagerank]`, each dot linked to its element), `(x, y)` pairs, or two columns of a table of records; `log=true` |
| `histogram` | a histogram: numbers, nodes and a field (`histogram[pagerank]`), or one column of a table of records; `bins=10`, `log=true`, `horizontal=true` |
| `heatmap` | a matrix drawn as a heatmap instead of a table: a table of records such as `compareClusters([a, b, c])` gives (the first column labels the rows), a dict of dicts, or rows of numbers (lists, a 2-D array). `title=`, `palette="viridis"`, `values=false` hides the numbers in the cells |
| `gallery` | a small drawing per group in a gallery panel (a set is one drawing); `gallery(side="bottom")` for one long row under the graph, `columns=1`, `images=true`, `relayout=true` |

Tables in the output stay linked: hover a node in a cell to see it, or
hover the table to see all its rows. Click a column header to sort by it,
and click again to reverse. Drag a header's right edge to resize its
column; double-click the edge to go back to automatic widths. The ▾ folds
the table to one line.

`setFormat` changes how a kind of value prints from now on. It applies to
every value of that kind, or to just one command's results:

```python
setFormat("groups", table)                # every set of groups, as a table
setFormat(louvainClusters, summary)       # just louvainClusters()'s results
setFormat("set", count)
formats()                                 # what is set, and the formats there are
setFormat("set")                          # back to the default for sets
resetFormats()                            # back to the default for everything
```

The kinds are `node`, `edge`, `set`, `groups` (from `groupBy` and the
clustering commands), `values` (`dept.distinct`), `fieldvalue` (`v4.dept`),
`dict` and `other`. A format given with `>>` beats one set for the command,
which beats one set for the kind. `print()` follows these settings too.
Inside a function or loop, a bare expression isn't printed; use
`showAs(value, format)` there.

A format can be your own function. It gets the value and returns what to
print, which is linked as usual. Returning `None` prints the value the
default way:

```python
def firstThree(v):
    return v[:3]
setFormat("set", firstThree)
dept == 'dept3'                           # [v4, v5, v20]
resetFormats()
(dept == 'dept3') >> firstThree           # once
```

A query before `>> format` is shown whole in that format, for your own
functions too. GUESS decides when the line runs: if the value after `>>`
isn't a format (after `count = 3`, say), `>>` is Python's shift as usual.
In an f-string a formatted value shows as that format's text:
`f"{highest(degree, 3) >> count} nodes"` is `3 nodes`.

![Hovering v128 in the output of dept == 'dept3' highlights it on the graph.](../../web/public/help/output.png){width=60%}

**Code and graph, linked.** The console and the graph point at each other:

- **Output.** Nodes, edges, sets, dicts, f-strings and `dept.distinct`
  values in the output highlight what they stand for. Hover `'dept1'` in
  `dept.distinct` to see the nodes in dept1. An edge prints as `v1–v2`
  (`v1→v2` when directed): hover either name for that node, or the dash or
  arrow between them for the edge.
  A field's value read off one element, `v4.dept`, prints as `'dept4'`
  linked to every node with that value: hover it to see them, right-click
  it to act on `dept == 'dept4'`. The same holds inside `print()` and
  f-strings. In
  `for c in groupBy(dept): print(c[0].dept, c[0].color)`, each printed
  department is linked to its nodes, and each color shows as a swatch
  linked to the nodes with that color.
  What commands print is linked the same way. Hover the nodes in each pair
  `predictLinks` lists, or "added 10 predicted edges" to see the edges
  `predictLinks(10, add=true)` made. The same goes for cut edges, cliques,
  routes, merged nodes and newly imported nodes.
  Colors (`red`, `v4.color`, `color.distinct`, `generateColors(…)`) print
  as small squares of the color. Hover one for its name and rgb value.
  Copying the output copies the color's text.
- **Folding lists.** A printed list of two or more things has a small ▾
  before it: click it to fold the list to its first item and a count,
  `[v73, … +5 more]`, and ▸ to open it again. A folded list still stands for
  all its members when you hover or right-click it. Commands that return
  many groups (`louvainClusters()` or `groupBy(dept)` on a big graph) print
  a list of the groups with each one folded; hover a group for its name and
  size, or open it to see its members.
- **Group labels.** A group made by a grouping or clustering command shows
  its label inside its brackets, folded or open: `[dept3: v4, … +8 more]`
  from `groupBy(dept)`, `[community 0: v9, …]` from `louvainClusters()`,
  `[degree=4: …]` from `groupBy(degree)`. Any set can have one:
  `t = dept == 'dept3'; t.grouplabel = 'team three'` prints as
  `[team three: v4, v5, …]`. (`t.label = …` would set every node's label.)
- **Deleted elements.** A printed node or edge that has since been removed
  is struck through and no longer linked. Undo brings it back, and the line
  goes.
- **Right-clicking a selection.** Select part of the output (drag across
  it) and right-click the selection: the menu acts on just the nodes and
  edges selected. A name the selection cuts off counts whole (selecting from
  the "5" of `v25` includes `v25`), and the selection grows to show it.
- **Menu actions write real code.** A menu action on some nodes or edges
  runs code that names them, e.g. `(v2, v7, v11).color = blue`. So the cell
  does the same thing when you run it again, and `saveHistory()` replays it.
  A long list is folded in the cell, `(v2, … +17 more).color = blue`: click
  the count to see them all. Hovering the count, the brackets or a comma
  highlights the whole set in the graph (hovering one name highlights that
  node). *Edit* and copying still give the whole code.
- **Colors in code.** A color in code you've run, whether a name (`blue`,
  `dandelion`) or a string (`'#ff8800'`, `'255,0,0'`), has a small swatch
  after it. Hover the swatch for its value.
- **Executed code.** Hover a name or a query in code you've run to see what
  it means *now*: a variable's members, the matches of `degree > 5` (or of
  the whole of `3 < degree < 6`), a node, or a value. Hovering a field shows
  its values and previews coloring by it; nothing is changed. Commands show
  their documentation.
- **Reverse highlighting.** Hovering a node in the graph, a table row, a
  legend row or a chart bar marks the output that mentions it.
- **Which code changed it.** A node's tooltip lists the cells that last
  changed it (`color ← [12] dept >> color`). Its right-click menu has *Show
  the code that changed it*.
- **Into your code.** Alt-click a node in the graph, a table row, a legend
  row, a chart bar or anything in the output to insert it at the cursor:
  its name, a query, or a tuple of up to 12. A larger set is bound to a new
  variable by a visible cell, `picked1 = (v1, v2, …)`, and `picked1` is
  inserted. The right-click menu has *Insert as code*.
- **Earlier graphs.** Output from an earlier graph (before a new file was
  opened, or another graph tab) is grayed out and no longer linked, since
  its elements are gone.

**Undo.** Every command is one step: a layout, a file load, `colorize`, a
node drag, a table edit. *Edit → Undo*, Cmd/Ctrl+Z (when the code cell isn't
focused) or `undo()` reverses the last step, up to 50 steps back. Redo is
Shift+Cmd/Ctrl+Z, Ctrl+Y or `redo()`. Undone cells are struck through until
you redo them. Undo covers the graph, the fields, states, ranges, hulls,
legends, styles and the display. It doesn't cover Python variables you made,
or files you've downloaded.

*Edit → History…* opens the undo history as a list with a slider. Drag the
slider, or click a step, to undo or redo to that point; the graph changes as
you go, and each step you cross is highlighted. Hovering a step highlights
the nodes and edges it changed, and its `[n]` scrolls the console to the
cell. Running a new command after going back discards the steps after it,
as with `undo()`.

**History.** The session's history is the commands that worked, in the order
you ran them. `history()` lists them and `saveHistory("work.py")` downloads
them as a script that rebuilds your work. Commands that failed are left out,
so the script runs through. Each cell in the script starts with a `# %%`
line, the cell marker VS Code and Jupytext also use. Opening the file in
GUESS (*File → Open*, or dropping it on the page) runs it as those cells
again, one by one, and stops at the first that fails. `execfile("work.py")`
runs it as one script. Errors have a red bar, and the
line that failed is underlined. Nodes and edges an error names are links,
like printed output: hover to see them, click to select them.

\newpage

# 15. Modifying the interface / expanding GUESS

GUESS can be extended in Gython itself: new commands, panels of controls,
and handlers for the mouse. In 2006 this meant Java Swing. Now it's a few
small Python classes.

## 15.1 Example 1: a simple button

```python
def bigger():
    g.nodes.size = 20

b = Button("Bigger nodes", onClick=bigger)
ui.dock(Panel("Tools", b))
```

`Panel(title, *widgets)` makes a panel, and `ui.dock(panel)` docks it below
the graph (`position="right"` docks it to the right). The widgets are `Button`,
`Label`, `Slider`, `Checkbox`, `Dropdown` and `TextField`.

## 15.2 Example 2: a threshold slider

This slider hides edges whose `freq` is below the threshold, and a label
counts what's left:

```python
lab = Label('')
def hideshow(val):
    g.edges.visible = true
    (freq < val).visible = false
    lab.text = '%d edges visible' % len(Edge.visible == true)

s = Slider(freq.min, freq.max, value=100, label='Minimum frequency', onChange=hideshow)
ui.dock(Panel('Threshold', s, lab))
hideshow(100)
```

`onChange` runs when you let go of the slider. `onSlide` runs continuously
while you drag. (`Edge.visible == true` is a query on the edge field `visible`.
`Node` and `Edge` pick which kind of field when the name is shared.)

![The threshold slider docked below the graph.](img/slider.png)

## 15.3 Example 3: a network monitor

A timer runs code every few seconds, for instance to poll for new data:

```python
def tick():
    v = randomColor()
    (dept == 'dept3').color = v

t = every(2, tick)       # every 2 seconds
t.stop()                 # or stopTimers() for all of them
after(5, gemLayout)      # once, in 5 seconds
```

Give a timer a name and starting another with the same name stops the first,
so running the cell again doesn't leave two timers going:
`every(1, tick, name="poll")`; `stopTimers("poll")` stops just that one.
`every`, `after` and `everyPaced` all take `name=`, and `getTimer("poll")` is
that timer while it runs (`None` once it has stopped).

**A Run/Pause button.** `PlayButton(step)` is a button that calls `step()`
every `every=` seconds (0.6) when clicked, shows *Pause* while running, and
stops on the next click, when `step()` returns `False`, or after `steps=`
calls. `paced=True` runs it slow-fast-slow, like `everyPaced` (with its
`slow=`, `fast=` and `ramp=`); `onDone=` is
called when a run ends by itself; `.play()`, `.pause()` and `.playing` work
from code. Values the step function changes between calls go in a `State`
(or use Python's `global`):

```python
sim = State(t=0)
status = Label("")
def step():
    sim.t += 1
    status.text = f"step {sim.t}"
    return sim.t < 20                  # False ends the run
ui.dock(Panel("Simulation", PlayButton(step, every=0.3), status))
```

A timer's code runs between your commands, so it never interrupts one. A
handler that takes longer than its interval doesn't pile up behind itself.

To animate a process so it can be followed, `everyPaced(step)` calls `step()`
again and again, **slow-fast-slow**: slowly for the first few calls, faster in
the middle, and slowly again near the end. Give `steps=` when you know how
many calls there will be, or let `step()` return how many are left (it slows
down as that number gets small); returning `False` stops it.

```python
reached = [v1]
def spread_once():
    new = [m for n in reached for m in n.getNeighbors() if m not in reached]
    for m in new:
        m.color = red
    reached.extend(new)
    return len(g.nodes) - len(reached) or False

t = everyPaced(spread_once, slow=1.0, fast=0.2)
t.stop()
```

## 15.4 Example 4: an app

`exportApp` packages the current session with a script that builds its
interface:

```{.python .norun}
exportApp("threshold.guess", "ui.py")
```

Opening `app/?load=threshold.guess&app=1` (with the file on the same
server) shows the graph and its panels without the console. *File → Share
as viewer* does the same thing as a single link. This replaces the applets
of 2006. For an app with an interface of its own, see the next section.

## 15.5 Apps

An app is GUESS with its own interface: a script that runs when GUESS
opens, arranging the window for one job, with the console hidden (or
available, as the author chooses). *Help → Example apps* has three, one
for each of the biology, infrastructure and epidemiology cookbooks; their
source is in `web/public/apps/`.

**Running an app.** An app is a small JSON file, its *manifest*, next to
its script:

```{.python .norun}
{
  "guess-app": 1,
  "name": "Interactome Explorer",
  "console": "toggle",
  "theme": "light",
  "data": ["brca1-intact.gdf"],
  "script": "main.gy"
}
```

and `app/?app=apps/interactome/manifest.json` runs it. `data` files
(relative to the manifest) are copied into the session's folder first,
then the script runs; its setup isn't an undo step. `console` is
`"hidden"` (the default), `"toggle"` (hidden, but Ctrl+\` shows it) or
`"shown"`; `theme` is `"light"`, `"dark"` or `"auto"`. Instead of
`script`, short apps can give the code itself as `code`. If the script
stops with an error, the console opens to show it. An app from another
web site asks before it runs. The script is Gython; name it `.gy`
rather than `.py`, since some web servers try to run `.py` files as
programs instead of sending them.

Every app has a *</> Source* button beside its name that shows the script
and the manifest it was built from, highlighted, with *Copy* and
*Download*: a reader can see how it's done and start their own from it.
`Action("source")` puts the same in a menu or toolbar, and `"source": false`
in the manifest leaves the button out.

**Arranging the window.** These commands work in any script or in the
console, so you can build an app interactively:

```python
info = Markdown("### Organization\nClick a person to see their department.")
ui.layout(
    left=Tabs(Tab("About", info, Label(lambda: f"{len(sel)} selected")),
              Tab("Style", View("style"))),
    bottom=View("table"),
    sizes={"left": 300, "bottom": 200})
ui.toolbar(Action("tools"), "|", Action("fit"), Action("png"))
ui.statusbar(Label(lambda: f"{len(g.nodes)} people"))
ui.menubar(Menu("Analysis", MenuItem("Communities", run="louvainClusters(); louvain_class >> color"),
                Action("table")), keep=["File", "Help"])
ui.title("Organization", "sample data")
```

- `ui.layout(left=…, right=…, bottom=…)` fills the regions around the graph,
  each with a panel, a widget or a list of them; the edges can be dragged,
  and `sizes=` sets them in pixels.
- Containers: `Tabs(Tab(title, …), …)`, `Group(title, …, collapsed=false)` (a
  box that folds), `Row(…)` and `Column(…)`, besides `Panel`.
- `View(name)` places one of GUESS's own views: `"table"`, `"style"`,
  `"filter"`, `"variables"`, `"help"`, `"timeline"` or `"console"`.
- `Markdown(text)` shows formatted notes. `Label` and `Markdown` given a
  function, as in `Label(lambda: f"{len(sel)} selected")`, are live: they
  update after every command and every change of selection.
  `linkTo(node)` writes a chip for a node or edge into Markdown. Pointing
  at the chip highlights the element in the graph and clicking selects
  it, so a panel can list a queue, a path or search results:
  `Markdown(lambda: "Queue: " + " ".join(linkTo(n) for n in queue))`.
  Links may point to web pages (`[text](https://…)`, opened in a new tab)
  or to another app on the same site (`[text](?app=path/manifest.json)`),
  so an app can send readers to a related one.
- `Chart(fn)` puts a chart in a panel instead of the dock: `fn` makes it
  with any plot command (or returns an Altair chart), and runs again after
  every command, so `Chart(lambda: plotFrequency(degree, log=true))` follows
  the graph as an app changes it. Its bars and points are linked to the
  graph like any chart's.
- `ui.menubar(Menu(title, items…), keep=[…])` replaces the menus (keeping
  the ones named). Items are `MenuItem(label, run="code")` or
  `MenuItem(label, onClick=fn)`, `Action(name)` for one of GUESS's own
  commands (`"open"`, `"save"`, `"png"`, `"table"`, `"style"`, `"tool:lens"`,
  `"fit"`, …; `help(Action)` lists them) and `"-"` for a line.
  `ui.menubar()` removes the menus.
- `ui.toolbar(…)` and `ui.statusbar(…)` add a bar under the menus and along
  the bottom: actions, widgets and `"|"`. `Action("tools")` moves the whole
  tool strip into the toolbar.
- `ui.title(name, subtitle)` names the window, and `ui.console("hidden" |
  "toggle" | "shown")` hides or shows the console.

```python
ui.toolbar()
ui.statusbar()
ui.layout()
ui.menubar(keep=["File", "Edit", "View", "Layout", "Analyze", "Help"])
ui.title("GUESS")
```

## 15.6 Code bits

- `execfile("file.py")` runs a script you've opened.
- `openURL(url)` opens a web page.
- `installPackage("name")` installs a pure-Python package from PyPI into the
  page, so you can `import` it.
- Presentations: `addSlide("note")` saves the current view as a slide, and
  *View → Panels → Presentation* steps through them with the arrow keys.
  `showSlide(2)`, `moveSlide(…)`, `noteSlide(…)` and `removeSlide(…)` edit them.

\newpage

## 15.7 Extensions

An extension is a file of commands you install once: it loads every time
GUESS starts, and its commands work like GUESS's own (help, tab completion,
the command list, undo). A file is an extension only if it says so, in a
docstring at its top with the lines `extension:` and `version:`:

```{.python .norun}
"""Hubs: the best-connected nodes.

extension: hubs
version: 1.0
"""
@command
def hubs(k=3):
    """hubs(k) returns the k nodes with the most edges."""
    return sorted(g.nodes, key=lambda n: -n.degree)[:k]
```

Write it in Gython (`.gy`) or Python (`.py`). `@command` makes a function a
command; `export(value, "NAME")` makes any other value visible in the console.
Everything else stays inside the extension, so a helper called `size`
doesn't replace the `size` channel. An extension reads the console's names
(`g`, fields, commands) as they are when it runs. A command can't take a
GUESS command's name unless it says `@command(replaces="center")`; then
`del center` brings GUESS's back. Optional lines: `guess: >=2.0` (the GUESS
it needs) and `requires: scipy` (Python packages that must be available).

| | |
|---|---|
| *Edit → Extensions → Install an extension…*, `installExtension("hubs.gy")` | shows what the file adds (its commands and code) and a link that installs it; `confirm=true` installs at once. Installing a newer version replaces the old one |
| *Edit → Extensions → Manage extensions…*, `extensions()` | the installed extensions, with links to turn each off or on and to remove it. It returns a list (`.name`, `.version`, `.enabled`, `.loaded`, `.commands`, `.error`) |
| `disableExtension("hubs")`, `enableExtension("hubs")` | off (its commands go, and it doesn't load at start-up) or back on |
| `removeExtension("hubs")` | asks, then uninstalls; `confirm=true` uninstalls at once |
| `loadExtension("draft.gy")` | loads a file for this session only, without installing it: for trying one out while you write it |
| `reloadExtensions()` | loads them all again (in the desktop app, re-reading the files) |

The browser keeps its extensions itself (in its storage for this site); the
desktop app keeps them as files in `~/.guess/extensions`, which you can edit
(then `reloadExtensions()`). An extension that fails while GUESS starts is
reported and turned off, and the others still load. Opening GUESS with `?safe`
at the end of its address loads none. Opening a dropped extension file
shows it, ready to install, rather than running it.

An extension runs with GUESS's access: your graph, the web, and (in the desktop
app) the files the session can reach. Install only ones you trust; installing
always shows the code first.

Not yet possible:
- an extension adding its own menu items
- installing from a web address
- saved sessions and exported apps recording or carrying the extensions they use
- skipping extensions on the desktop by holding Shift
- `requires:` loading a missing package: it only checks the package is there

# 16. Sharing and deploying

## 16.1 Sessions

`saveSession("work.guess")` (*File → Save*) saves everything about the
graph: the nodes, edges and fields, the states, styles, legends, hulls,
slides, groups, the other graph tabs and the view. Opening the file
restores it. Python variables aren't saved. If you need them, save your
history as a script.

**Projects.** A project is a .zip of data files and scripts with a main
script, `__init__.gy`. `openProject("study.zip")` (or opening or dropping
the zip in the page) unpacks every file into a folder named after the zip,
then runs `__init__.gy` there, so the script reads its files by their names
in the zip: `makeFromGDF("data/edges.gdf")`, `execfile("helpers.gy")`, or
`import helpers` for a .py module. Other scripts run only if `__init__.gy`
runs them. `exportProject("study.zip")` (*File → Save as project*) packs
the files the open graphs were loaded from with this session's commands as
`__init__.gy`; `files=[...]` and `script=` choose them yourself. A file
given by its full path is stored by its name, and the script changed to
match. A zip without `__init__.gy` opens as graph files, as before.

## 16.2 Links

*File → Share → Copy a share link* puts the whole session, compressed, into a URL. Nothing
is uploaded: the graph travels in the link itself, so links to big graphs are
long. *Share as viewer* adds `&app=1`, which hides the console.

## 16.3 Notebooks and reports

*File → Export → Notebook and report → Jupyter notebook* writes a Jupyter notebook of your commands.
*File → Export → Notebook and report → Report (HTML)* writes a self-contained HTML page with the commands,
their output and a picture of the graph. Use it to send someone what you
found. So that someone else can check or repeat it, the report also says
where the data came from, describes the graph (nodes, edges, mean degree and
a small chart of the degree distribution), names the versions of GUESS,
Python and the browser, and gives each command's running time.

Every graph remembers where it came from: the command that made it, and for
a file its name, size and SHA-256 checksum, with the time it was loaded.
`g.source` holds this, `graphStats()` and `report()` print it, and saved
sessions keep it.

GUESS also runs *inside* Jupyter. GUESS's Python side runs in an ordinary
Python kernel (it needs networkx and numpy). Put the repository's `py` folder
on the path and load the extension. Then `%%gython` cells run Gython in a
session the kernel keeps, and `show()` draws the graph in the cell's output:

```{.python .norun}
import sys
sys.path.insert(0, "path/to/guess/py")
%load_ext guess.notebook
```

```{.python .norun}
%%gython
makeFromGDF("sample.gdf")
dept >> color
show()                           # pan, zoom, search, hover for fields
```

- **The view:** it is the page `exportHTML` writes, so it works in any
  notebook front end.
- **Updates:** the last `show()` redraws in place after each later cell that
  changes the graph; `show(live=false)` keeps a snapshot instead.
  `show(height=400)` sets its height.
- **Redrawing replaces the whole view:** it starts again at the default
  zoom.
- **One-liners:** `%gython dept >> color`.
- **Notebook variables:** `%%gython G` copies the notebook's variable `G` into
  the session first, so `fromNetworkX(G)` works.
- **From Python:** `guess.notebook.session()` is the session, and
  `session().ns` holds its variables.
- **Tables and charts:** `table(dept == 'dept3')` prints an HTML table of the
  data fields. Charts (`plotSizesPie`, …), `graphvizLayout` and the panels
  need the GUESS app; the other layouts run in the kernel.

`docs/notebook/README.md` explains installing it (with
`docs/notebook/requirements.txt`), and `docs/notebook/guess-in-jupyter.ipynb`
is a worked example.

## 16.4 Deploying GUESS

GUESS is a set of static files, so any web server can host it. From a copy of
the source:

```{.python .norun}
cd web
npm install
npm run bundle             # web/bundle/guess-web-<version>/ (older ones are deleted)
npm run bundle -- --archive   # also .zip and .tar.gz
npm run bundle -- --offline   # the same, with the Python runtime included
```

Copy the contents of the `guess-web-<version>` folder (or unzip the archive)
to the server. The front page is the GUESS home page; the app itself is under
`app/`. The site includes this manual under `manuals/`, which
*Help → Documentation → Manual* opens. A normal bundle loads the Python runtime from a CDN the
first time it runs. An `--offline` bundle carries it (about 25 MB more), so it
works with no internet access. The server must send two
headers (`Cross-Origin-Opener-Policy` and `Cross-Origin-Embedder-Policy`) for
the *Stop* button to interrupt running code. The bundle includes a fallback
for servers that can't. `docs/DEPLOY.md` has ready-made settings for Apache,
nginx, Caddy, Netlify and GitHub Pages.

To open a graph straight away, link to `app/?load=mygraph.gdf`, with the
file in the site's top folder (addresses in the app resolve from there). Add `&app=1` to hide the console.

To open GUESS with a cookbook in Help, ready to run, link to
`app/?cookbook=sna` (the book's name, as in `GUESS-for-sna.html`); add
`&recipe=` and a recipe's anchor from the book's address to open it at that
recipe. `app/?cookbook` lists all the cookbooks.

## 16.5 Working with an AI assistant

An AI assistant that speaks the Model Context Protocol (Claude Desktop,
Claude Code and others) can work in GUESS with you. It runs Gython in your
session, reads a summary of the graph and the command help, and looks at the
view. Everything it runs appears in the console as a cell marked
**assistant**, so you see each step and can undo it.

The bridge is `mcp/guess-mcp.mjs` in the GUESS source, a small Node program
with nothing to install. Add it to your assistant's MCP settings, for example
for Claude Desktop (`claude_desktop_config.json`):

```{.python .norun}
{"mcpServers": {"guess": {"command": "node", "args": ["/path/to/guess/mcp/guess-mcp.mjs"]}}}
```

or for Claude Code: `claude mcp add guess -- node /path/to/guess/mcp/guess-mcp.mjs`.
Then, in GUESS, choose *Edit → Connect AI assistant* or run
`connectAssistant()`; *● assistant* in the toolbar shows the connection,
and clicking it (or `disconnectAssistant()`) ends it.

The bridge listens only on your own computer (127.0.0.1, port 7777, or
`GUESS_MCP_PORT`) and accepts only GUESS pages: from `localhost` by default,
or the addresses you list in `GUESS_ORIGINS` (for a GUESS you host,
`GUESS_ORIGINS=https://guess.example.org`). The assistant's own service sees
what its tools return: command output, the graph summary and screenshots.

\newpage

# Appendix A. Colors

Colors can be given by name (`red`, `cornflowerblue`), as `"r,g,b"` or
`"r,g,b,a"` strings (0–255), or as `"#rrggbb"`. The names are variables, so
`v1.color = wildstrawberry` needs no quotes. `averageColor(c1, c2)`,
`generateColors(start, end, n)`, `distinctColors(count)` and `randomColor()` make
new colors, and every color has variations: `red.alpha(80)` (or
`red.alpha(0.3)`) is partly transparent, `red.lighter(0.3)` is 30% of the way
to white, and `red.darker(0.3)` 30% of the way to black. Colors compare by
the color they mean: `v1.color == red` holds whether the field says `red`,
`"255,0,0"` or `"#ff0000"`, so `color == red` finds every red node.

The named colors are below (case doesn't matter): the ones from 2006 and
the standard web (CSS) color names. Where a name is in both, such as `green`
or `orange`, the 2006 color is used, so old sessions look the same; use
`"r,g,b"` for the web version.

| name | r, g, b | name | r, g, b | name | r, g, b |
|---|---|---|---|---|---|
| `aliceblue` | 240, 248, 255 | `goldenrod` | 253, 241, 112 | `olivedrab` | 107, 142, 35 |
| `antiquewhite` | 250, 235, 215 | `gray` | 128, 128, 128 | `olivegreen` | 13, 201, 7 |
| `apricot` | 251, 213, 184 | `green` | 0, 255, 0 | `orange` | 255, 200, 0 |
| `aqua` | 0, 255, 255 | `greenyellow` | 236, 252, 151 | `orangered` | 251, 11, 187 |
| `aquamarine` | 115, 253, 217 | `grey` | 128, 128, 128 | `orchid` | 210, 161, 253 |
| `azure` | 240, 255, 255 | `honeydew` | 240, 255, 240 | `palegoldenrod` | 238, 232, 170 |
| `beige` | 245, 245, 220 | `hotpink` | 255, 105, 180 | `palegreen` | 152, 251, 152 |
| `bisque` | 255, 228, 196 | `indianred` | 205, 92, 92 | `paleturquoise` | 175, 238, 238 |
| `bittersweet` | 223, 45, 2 | `indigo` | 75, 0, 130 | `palevioletred` | 219, 112, 147 |
| `black` | 0, 0, 0 | `ivory` | 255, 255, 240 | `papayawhip` | 255, 239, 213 |
| `blanchedalmond` | 255, 235, 205 | `junglegreen` | 23, 253, 184 | `peach` | 252, 186, 148 |
| `blue` | 0, 0, 255 | `khaki` | 240, 230, 140 | `peachpuff` | 255, 218, 185 |
| `bluegreen` | 106, 253, 212 | `lavender` | 251, 190, 254 | `periwinkle` | 170, 178, 254 |
| `blueviolet` | 79, 66, 249 | `lavenderblush` | 255, 240, 245 | `peru` | 205, 133, 63 |
| `brickred` | 218, 1, 2 | `lawngreen` | 124, 252, 0 | `pinegreen` | 8, 222, 111 |
| `brown` | 168, 0, 1 | `lemonchiffon` | 255, 250, 205 | `pink` | 255, 175, 175 |
| `burlywood` | 222, 184, 135 | `lfadedgreen` | 241, 253, 230 | `plum` | 182, 18, 253 |
| `burntorange` | 253, 184, 7 | `lightblue` | 173, 216, 230 | `powderblue` | 176, 224, 230 |
| `cadetblue` | 161, 174, 226 | `lightcoral` | 240, 128, 128 | `processblue` | 46, 253, 253 |
| `canary` | 251, 252, 187 | `lightcyan` | 227, 253, 254 | `purple` | 191, 106, 253 |
| `carnationpink` | 250, 163, 253 | `lightgoldenrodyellow` | 250, 250, 210 | `rawsienna` | 194, 1, 1 |
| `cerulean` | 61, 240, 253 | `lightgray` | 192, 192, 192 | `rebeccapurple` | 102, 51, 153 |
| `chartreuse` | 127, 255, 0 | `lightgreen` | 228, 253, 216 | `red` | 255, 0, 0 |
| `chocolate` | 210, 105, 30 | `lightgrey` | 211, 211, 211 | `redorange` | 252, 130, 101 |
| `coral` | 255, 127, 80 | `lightmagenta` | 251, 229, 254 | `redviolet` | 197, 13, 211 |
| `cornflowerblue` | 156, 238, 253 | `lightorange` | 252, 229, 216 | `rhodamine` | 250, 118, 253 |
| `cornsilk` | 255, 248, 220 | `lightpink` | 255, 182, 193 | `rosybrown` | 188, 143, 143 |
| `crimson` | 220, 20, 60 | `lightpurple` | 227, 229, 253 | `royalblue` | 0, 187, 253 |
| `cyan` | 0, 255, 255 | `lightsalmon` | 255, 160, 122 | `royalpurple` | 130, 91, 253 |
| `dandelion` | 252, 216, 112 | `lightseagreen` | 32, 178, 170 | `rubinered` | 250, 14, 239 |
| `darkblue` | 0, 0, 139 | `lightskyblue` | 135, 206, 250 | `saddlebrown` | 139, 69, 19 |
| `darkcyan` | 0, 139, 139 | `lightslategray` | 119, 136, 153 | `salmon` | 252, 181, 205 |
| `darkgoldenrod` | 184, 134, 11 | `lightslategrey` | 119, 136, 153 | `sandybrown` | 244, 164, 96 |
| `darkgray` | 64, 64, 64 | `lightsteelblue` | 176, 196, 222 | `seagreen` | 150, 253, 187 |
| `darkgreen` | 0, 100, 0 | `lightyellow` | 252, 252, 202 | `seashell` | 255, 245, 238 |
| `darkgrey` | 169, 169, 169 | `lime` | 0, 255, 0 | `sepia` | 147, 0, 1 |
| `darkkhaki` | 189, 183, 107 | `limegreen` | 188, 252, 9 | `sienna` | 160, 82, 45 |
| `darkmagenta` | 139, 0, 139 | `linen` | 250, 240, 230 | `silver` | 192, 192, 192 |
| `darkolivegreen` | 85, 107, 47 | `lskyblue` | 234, 247, 254 | `skyblue` | 162, 253, 240 |
| `darkorange` | 255, 140, 0 | `magenta` | 255, 0, 255 | `slateblue` | 106, 90, 205 |
| `darkorchid` | 199, 124, 230 | `mahogany` | 209, 0, 2 | `slategray` | 112, 128, 144 |
| `darkred` | 139, 0, 0 | `maroon` | 213, 0, 31 | `slategrey` | 112, 128, 144 |
| `darksalmon` | 233, 150, 122 | `mediumaquamarine` | 102, 205, 170 | `snow` | 255, 250, 250 |
| `darkseagreen` | 143, 188, 143 | `mediumblue` | 0, 0, 205 | `springgreen` | 221, 252, 134 |
| `darkslateblue` | 72, 61, 139 | `mediumorchid` | 186, 85, 211 | `steelblue` | 70, 130, 180 |
| `darkslategray` | 47, 79, 79 | `mediumpurple` | 147, 112, 219 | `tan` | 236, 198, 176 |
| `darkslategrey` | 47, 79, 79 | `mediumseagreen` | 60, 179, 113 | `teal` | 0, 128, 128 |
| `darkturquoise` | 0, 206, 209 | `mediumslateblue` | 123, 104, 238 | `tealblue` | 95, 250, 208 |
| `darkviolet` | 148, 0, 211 | `mediumspringgreen` | 0, 250, 154 | `thistle` | 237, 170, 253 |
| `deeppink` | 255, 20, 147 | `mediumturquoise` | 72, 209, 204 | `tomato` | 255, 99, 71 |
| `deepskyblue` | 0, 191, 255 | `mediumvioletred` | 199, 21, 133 | `turquoise` | 104, 253, 230 |
| `dimgray` | 105, 105, 105 | `melon` | 252, 192, 187 | `violet` | 119, 99, 253 |
| `dimgrey` | 105, 105, 105 | `midnightblue` | 0, 176, 198 | `violetred` | 250, 121, 253 |
| `dodgerblue` | 30, 144, 255 | `mintcream` | 245, 255, 250 | `wheat` | 245, 222, 179 |
| `emerald` | 0, 253, 187 | `mistyrose` | 255, 228, 225 | `white` | 255, 255, 255 |
| `firebrick` | 178, 34, 34 | `moccasin` | 255, 228, 181 | `whitesmoke` | 245, 245, 245 |
| `floralwhite` | 255, 250, 240 | `mulberry` | 204, 82, 251 | `wildstrawberry` | 251, 59, 203 |
| `forestgreen` | 39, 239, 34 | `navajowhite` | 255, 222, 173 | `yellow` | 255, 255, 0 |
| `fuchsia` | 174, 47, 244 | `navy` | 0, 0, 128 | `yellowgreen` | 196, 252, 139 |
| `gainsboro` | 220, 220, 220 | `navyblue` | 57, 180, 254 | `yelloworange` | 253, 198, 7 |
| `ghostwhite` | 248, 248, 255 | `oldlace` | 253, 245, 230 |  |  |
| `gold` | 255, 215, 0 | `olive` | 128, 128, 0 |  |  |


# Appendix B. Gython and Python 3

Gython is Python 3 with these additions:

| addition | meaning |
|---|---|
| `field == value` (and `!=`, `<`, `>`, `<=`, `>=`, `like`) | a query: the set of matching nodes or edges |
| `3 < field < 6`, `field in (a, b)` | the matching set (Python would give a bool or the wrong set) |
| `set.field = value` | sets the field on every member |
| `set.field.avg` (`.sum`, `.min`, `.max`, `.median`) | summaries of the members' values |
| `a & b`, `a \| b`; `a and b`, `a or b`, `not a` | intersection, union and complement of sets (in an `if` test, `and`/`or`/`not` are plain Python) |
| `print(f"... {node} ...")` | the nodes and edges in an f-string stay linked in the output |
| `->`, `<-`, `<->`, `-`, `?` | edges between nodes or sets |
| `Node rcontains x`, `roverlaps`, `rcontained` | range queries |
| `field['state']` | values in a saved state |
| `true`, `false` | the same as `True`, `False` |
| `x >> table` (`summary`, `count`, `plain`, `folded`, `list`, `gallery`, or your own function) | shows `x` in that format; after a query it applies to the whole query (`dept == 'd1' >> table`). Otherwise `>>` is Python's shift |
| `x >> table(docked=true)` | opens the data table with just those nodes or edges |
| `[degree, pagerank] >> table` | every node, with just those columns (`docked=true` for the data table) |
| `x >> select`, `x >> exportCSV("x.csv")` | any command after `>>` runs on `x`: `select(x)`; an export writes just `x` |
| `x >> a >> b` | `b` gets what `a` passes on: a format's value, a command's result, or `x` when the command returns nothing |
| `x >> heatmap` (`barchart`, `linechart`, `scatterplot`, `histogram`) | draws `x` as a chart under the cell instead of printing it (`inline=false` puts it in the dock) |
| `x >> table["a", "b"]`, `x >> scatterplot[x, y]` | square brackets after a format pick the columns, the same as `table("a", "b")` |
| a trailing `;` | hides the echo of the line's value (`louvainClusters();`) |
| `sel` | the nodes selected in the graph |
| `set.field = lambda x: ...`, `= other_field`, `= field.map({...})`, `= [values]` | one value per member, computed or looked up (a list must be as long as the set) |
| `set.field * 2 + 1` | field values from a set do arithmetic element by element |
| `a, b = e`, `n in e` | an edge's two ends; whether `n` is one of them |
| `g.nodes["name"]`, `edgeBetween(a, b)`, `pathEdges(path)` | a node by name; the edges joining two nodes; the edges along a path |
| `State(t=0)` | a namespace for values shared by functions: `sim.t += 1` |
| `highest(field, k)`, `lowest(field, k)`, `set.where(fn)` | the top or bottom `k` elements; the members passing your test, as a set |
| `with scratch():` | runs the block, then puts the graph back as it was |
| `red.alpha(90)`, `.lighter()`, `.darker()` | color variants; colors compare by meaning (`color == "#ff0000"` matches `red`) |
| `a == b`, `a + b` on sets | equal when they hold the same members in any order; `+` is a union, like `\|` |
| `print(n.dept)`, `f"{n.dept}"` | field values printed stay linked to the element |
| a command name on its own (`center`) | calls it |
| node names, field names, commands, colors | predefined, protected variables |

**Command conventions.**
- **Fields.** An argument that takes a field also takes its name: `degree >> size` and
  `degree >> size` are the same. A command with one field argument calls
  it `field`; one with several names them by role (`scatterLayout(x, y)`).
- **Nodes.** One node is `node` (`egoNetwork(node)`, `heatMap(node)`); a
  pair is `source` and `target` (`shortestPath`, `maxFlow`, `minCut`,
  `distance`, `addEdge`); `root` is for trees (`treeLayout`,
  `dominatorTree`).
- **Ranges.** Sizes run from `smallest` to `largest`, colors from `start` to
  `end` (with an optional `middle`). `midpoint=` is the value that gets the
  middle color (`lfc >> color(blue, red, midpoint=0)`).
- **Palettes.** `palette=` takes a palette's name or a `palette(...)`
  wherever colors can come from a palette (`colorBy`, `colorize`,
  `generateColors`, `GradientLegend`, `heatMap`, `pieChart`, `plotLine`,
  `showOverlaps`).
- **Transforms.** `transform=` (`"linear"`, `"log"`, `"sqrt"`, `"rank"`)
  says how values are spread before they become sizes, colors or positions
  (`resize`, `colorBy`, `labelSizeBy`, `hiveLayout`).
- **Counts.** A number of things to make or return is `count`; a cap on a
  search is `limit` (`cliques`, `findCycles`, `findPattern`); a smallest
  group size is `smallest`.
- **Weights.** `weight=` is an edge field read as each edge's weight or
  length, or `None` to count every edge the same (`shortestPath`,
  `spanningTree`, `chineseWhispersClusters`). Flows take `capacity=` the
  same way; without it every edge carries 1. Random commands default to
  `seed=0`, so they give the same result each time.
- **Groups.** A command that splits the nodes into groups stores each
  node's group in `<method>_class` (0 is the largest), returns the groups,
  and takes `name=` for another field (`louvainClusters()`,
  `blockModelClusters(count)`, `sbmClusters(count)`).
- **Switching things off.** A display mode takes `on=`
  (`curvedEdges(false)`); something drawn on top is removed with a
  matching `remove…` command (`removePies()`, `removeBundles()`,
  `removeConvexHulls()`, `removeLegends()`, `removeMap()`).
- **`name=`** always names what the command creates: a field, a graph or
  a node. A command that creates a field returns it, with any other
  results as attributes (`katzCentrality().limit`, `rankNodes().agreement`).

**Names.** GUESS's own names (commands, colors, fields, node names, `g`)
are protected, and assigning to one is an error that says what the name
is. Three exceptions:
- an explicit import replaces a command for the session (`from math import
  log`; `del log` brings the command back);
- a `for` loop variable may reuse a node's name for that cell;
- nodes and fields named after a Python builtin (`len`, `type`) don't hide
  it: use `g.getNodeByName('len')` or `Node.type`.

`a - b` between node sets is the 2006 edge operator (the edges between
them, like `a <-> b`), and `a -= b` does the same. For the nodes in `a`
but not in `b`, use `a.difference(b)` or `a & (not b)`.

Things to know if you're coming from the 2006 version (Jython, i.e.
Python 2):

- `print` is a function: `print(v1)`, not `print v1`.
- `/` always divides exactly (`7/2` is 3.5). `//` is integer division.
- `except (A, B) as e`, not `except (A, B), e`.
- Strings are Unicode. There's no `unicode()`, and `str()` is all you need.
- Java isn't there: `import javax.swing` and friends don't exist (see section
  15 for the widgets that replace them). Neither does the R interface.

# Appendix C. Changes from the 2006 version

Nearly everything in the 2006 manual still works, and its examples run
unchanged except where Python 3 differs. The main differences:

- **Platform.** A web page instead of a Java application. No installation, no
  database files, no start-up dialogs. Work is autosaved in the browser, and
  `.guess` files hold sessions.
- **The console** is made of cells, with history, completion, undo and help.
- **Mouse.** Clicking a node focuses its neighborhood instead of centering on
  it. Shift-drag selects instead of zooming. Zoom is the wheel or a pinch,
  not a right-drag. The five tool buttons (node, edge, hull and annotation
  editing) are replaced by the click tools and the drag gestures of section 13.
- **Output.** SWF, Java, CGM and EMF export are gone. Use SVG or PDF. Movies
  are WebM instead of QuickTime.
- **Java-only names are gone (2026).** `Types.INTEGER` and `Integer(0)`:
  use `INTEGER` and `0`. `Morpher.setNodeDisappearBy(…)`: use
  `setNodeDisappearBy(…)`. `InfoWindow.details(x)` and `infowindow()`: use
  `table(x)` and `table()`. `getAppletContext().showDocument(url)`: use
  `openURL(url)`. The display object `v`: use `setBackgroundImage(…)`,
  `center(…)` and `lastClick()` (for `v.getLastClickedPosition()`);
  `v.repaint()` isn't needed. `readjustEdges()` and `setSynchronous()` did
  nothing and are gone too.
- **Interface building** uses `Panel`, `Button`, `Slider` and timers instead
  of Java Swing classes, threads and sockets.
- **Not available**: the R interface, applet signing and `jythonc`, the
  Prefuse and TouchGraph front ends, and command-line options. These are
  replaced by links and apps (section 16).
- **Multiple edges.** Any number of edges is allowed between two nodes, not
  just three.
- **Defaults.** Nodes are cornflowerblue ellipses and edges are dandelion, as
  the 2006 code had them (the 2006 manual says blue and green).
- **Names made consistent (2026).**
  - `pieOff()` is now `removePies()`, and `unbundleEdges()` is
    `removeBundles()`. `biComponentCluster()` is gone: use
    `biComponentClusters()`.
  - `addNodeField(name, type, default)` and `addEdgeField(...)` (were
    `fieldName`, `sqlType`, `defaultValue`).
  - `resizeLinear(field, smallest, largest)` and `resizeRandom(...)` (were
    `start`, `end`).
  - `springLayout(iterations=...)` and the other force layouts (was `max`).
  - `moveLayout(x, y)` and `translateLayout(dx, dy)` (were `newX`, `newY`).
  - Keyword arguments named `fld`, `kindField`, `typeField`, `seedField` and
    `lenField` are now `field`, `scatterLayout(xfield, yfield)` is
    `scatterLayout(x, y)`, `minimum=` (motifs, `collapseBy`) is
    `smallest=`, and `k` or `n` (a number of groups or colors) is `count`.

  These only matter when an argument is given by name, as in
  `resizeLinear(degree, start=5, end=30)`.
- **Louvain's field** is `louvain_class`, like `leiden_class` and the other
  methods' (it was `modularity_class`, Gephi's name).
- **More names made consistent (2026-11-17).**
  - `resizeLinear(field, smallest, largest)` and `sizeBy(field, smallest, largest,
    transform)` are now one command, `resize(field, smallest=None, largest=None,
    transform=None)`: sizes and transform are optional and chosen from the field
    and the layout. `resizeLinear`'s even spacing is `transform="rank"`. (2026-11-22)
  - Commands renamed: `stoplog()` is now `stopLog()`; `ss(state)` and
    `ls(state)` are `saveState(state)` and `loadState(state)`;
    `removeOverlap()` is `prismLayout()`; `blockmodel(k)` is
    `blockModelClusters(count)`; `fitBlockModel(k)` is `sbmClusters(count)`.
    `jkkLayout1()` and `jkkLayout2()` (the same algorithm) are both
    `jkkLayout()`. `createConvexHull(seq, color)` is gone: use
    `encircle(seq, "hull", color)`.
  - Groups: every command that splits the nodes stores a `<method>_class`
    field, returns the groups and takes `name=`.
    `weakComponentClusters()`, `biComponentClusters()` and
    `edgeBetweennessClusters()` now store `weakcomponent_class`,
    `bicomponent_class` and `edgebetweenness_class`; `kComponents()` stores
    `kcomponent_class` (was `kcomponent`) and `blockModelClusters()`
    `blockmodel_class` (was `position`). `voronoiClusters()` returns the
    communities, with the generator nodes in `.seeds` (it returned the
    generators); `sbmClusters()` returns the groups, with `.loglik` (it
    returned a dict); `colorGraph()` returns the color classes (it
    returned how many there were).
  - Commands that make a field return it, with the rest as attributes:
    `katzCentrality()` (was `(field, limit)`: now `f.limit` and `f.alpha`),
    `rankNodes()` (was the share of agreeing edges: `.agreement`),
    `bowTie()` (was the sizes: `.sizes`), `corePeriphery()` (was a dict:
    `.size`, `.fit`), `heatMap()` (`hops`), `trophicLevels()` (`trophic`)
    and `mds()` (its fields). `name=` is new in `personalizedPagerank`,
    `heatMap`, `similarTo`, `predictLinks`, `maxFlow`, `minCostFlow`,
    `dominatorTree`, `cohesiveBlocks`, `mainPath`, `transitiveReduction`,
    `offspring`, `trophicLevels` and the `*Clusters` commands.
  - Node arguments: `egoNetwork(node)`, `heatMap(node)`, `paint(node, …)`,
    `radialLayout(node)` and `circleLayout(field, node)` (were `center`);
    `effectiveDistance(node)` (was `origin`); `expand(node)` (was `meta`);
    `distance(source, target)` and `addEdge(source, target)` (were
    `node1`, `node2`); `maxFlow(source, target)` and `minCut(source,
    target)` (were `a`, `b`).
  - Colors: `colorBy(…, midpoint=0)` (was `center=`); `transform=` (was
    `scale=`) in `colorBy`, `sizeBy`, `labelSizeBy` and `hiveLayout`;
    `heatMap(node, start, end, middle, unreachable)` (were `near`, `far`);
    `plotLine(palette=)` (was `colors=`); `showOverlaps(unassigned=)` (was
    `none=`). `palette=` is new in `colorBy`, `colorize`, `generateColors`,
    `GradientLegend`, `heatMap` and `showOverlaps`. `colorBy`'s fourth
    positional argument is now `middle`: give the transform by name,
    `freq >> color(yellow, red, transform="log")`.
  - Counts: `count=` (was `top=`) in `groupStats`, `enrichment`,
    `findDuplicates`, `similarTo`, `predictLinks`, `report` and
    `wordCloud`, and in `makeFromSimilarity` (was `k=`); `smallest=` (was
    `minSize=`) in `cliques` and `enrichment`, and in `linkCommunities`
    (was `minEdges=`). `limit=` is kept for caps on a search, so
    `lombardiEdges(maxAngle=)` (was `limit=`) names its largest bend.
  - Weights: `shortestPath(source, target, weight="weight")` (was
    `weighted=true`); `spanningTree(weight=None)` and
    `chineseWhispersClusters(weight=None)` (were `weighted=false`); any edge
    field can be the weight. `maxFlow` counts each edge as 1 unless
    `capacity=` is given, as `minCut` does (it used `weight`). `gemLayout`
    and `makeLFR` default to `seed=0`.
- **Language.** `3 < degree < 6`, `field in (...)`, and `and`, `or` and
  `not` on sets now do what they say (Appendix B). A node or field named
  after a Python builtin (`len`, `type`) no longer hides it.

`docs/MANUAL_COMPARISON.md` goes through the 2006 manual section by section.

\newpage

# Appendix D. Command reference

Every command, generated from the code's own documentation (the same text as `help(name)` and the Help panel).

## Graph structure, loading and saving, mapping, view

### `add(seq)`

Re-add removed nodes/edges, e.g. add(g.deleted).

### `addDirectedEdge(source, target, **attrs)`

addDirectedEdge(source, target) adds a directed edge from source to
target (by node or name).

### `addEdge(source, target, **attrs)`

addEdge(source, target) adds an undirected edge between two nodes (by
node or name); field values may follow, addEdge(v1, v2, weight=3).

### `addEdgeField(name, type='VARCHAR', default=None)`

Create an edge field, e.g. addEdgeField("kind", VARCHAR, "").

### `addNode(name, **attrs)`

Add a node (or return the existing one with that name). addNode(vx)
with a removed node puts it back, with its field values.

### `addNodeField(name, type='VARCHAR', default=None)`

Create a node field, e.g. addNodeField("score", DOUBLE, 0).

### `addTwoMode(filename, a, b, classes=('agent', 'task'), weight=None, relation=None)`

addTwoMode("assignments.csv", "person", "task") adds a table of ties,
one row per pair, to the current graph as one block of a meta-network:
values in column a are nodes of class classes[0] (default "agent"),
column b of classes[1] ("task"). A value matches an existing node of
that class by label or name; others become new nodes with their class
set. weight= names a numeric column (repeated rows add up) and
relation= sets the edges' `relation`. Unlike makeFromTwoMode, which
replaces the graph, this adds to it.

### `addUndirectedEdge(source, target, **attrs)`

addUndirectedEdge(source, target) adds an undirected edge between two
nodes (by node or name), as addEdge does.

### `adoptionCurve(time, weight=None, direction=None)`

adoptionCurve(adopted) follows an innovation through the network,
`adopted` being a node field with when each node took it up (a number
or a date; empty: never). Returns a table with a row per period (each
distinct adoption time): adopters, cumulative, share (of all nodes:
the S-shaped curve), atRisk (not yet adopted), hazard (adopters /
atRisk) and exposure (the mean share of contacts who had already
adopted, among those at risk). Contacts are a node's neighbours; on
directed ties, the nodes it points to (direction="in": those pointing
to it, "both"); weight= an edge field weighs them. Prints a Bass fit
(p: adopting on one's own, q: by imitation) and a discrete-time
logistic regression of adopting in a period on exposure at its start,
with a linear time trend, among those at risk: is exposure tied to
adopting beyond the general rise over time?

### `adoptionInfluence(time, window=3, direction=None)`

adoptionInfluence(adopted, window=3) asks, for each adopter, how
closely its adoption follows its contacts' and leads theirs (Myers
2000; Valente et al. 2015), looking `window` periods back and ahead
(days, for dates) and counting an adoption k periods away as 1/k:

```
susceptibility   of those who adopted 1..window periods before
                 it, the (1/k-weighted) share who were its contacts
infectiousness   of those who adopted 1..window periods after it,
                 the share who count it as a contact
```

Each runs 0..1; empty when nobody adopted in the window, or for
non-adopters. A high infectiousness with many adopters in the
window is telling; with one or two it is noise. Contacts as in
adoptionCurve (unweighted). Returns the adopters, most infectious
first.

### `adoptionThresholds(time, weight=None, direction=None)`

adoptionThresholds(adopted) stores in `threshold` each adopter's
exposure when it adopted (Valente 1996): the share of its contacts
(weighted by weight=, an edge field) who had adopted strictly before
it. Empty for those who never adopted or have no contacts. Each
adopter's `adopter_type` crosses time with threshold: "early, low
threshold", "early, high threshold", "late, low threshold" or "late,
high threshold", early and low meaning below the adopters' mean.
Early adopters with high thresholds held out against little;
late ones with low thresholds held out though their contacts had
adopted. Contacts as in adoptionCurve. Returns the adopters in order
of adoption, e.g. adoptionThresholds(adopted) >> table(adopted,
threshold, adopter_type).

### `alignNodes(side='left', nodes=None)`

alignNodes("left") lines up the selected nodes (all nodes if none are
selected) on the leftmost left edge; side is left, right or center (the
same x) or top, bottom or middle (the same y); center and middle use the
middle of the nodes' bounding box. alignNodes(side, nodes) aligns those
nodes instead.

### `autocorrelation(field, permutations=1000, seed=0)`

autocorrelation(field) measures whether tied nodes have similar
values of a numeric node field: Moran's I (like a correlation across
the ties: above its expected value -1/(n-1) when neighbors are
alike) and Geary's C (from squared differences across the ties: below
1 when neighbors are alike). p-values from shuffling the values
among the nodes. Returns {"moran": {...}, "geary": {...}}, each with
observed, expected, nullMean, range95 and p.

### `averageEdgeColor(edges=None)`

Color edges the average of their endpoint colors (all edges by default).

### `backboneLayout(keep=0.2, length=50)`

backboneLayout() lays the graph out by its backbone, the edges most
embedded in dense groups (quadrilateral Simmelian backbone, Nocaj,
Ortmann & Brandes 2015; graphlayouts' layout_as_backbone): edges are
weighted by the quadrangles they're in, re-weighted by how much their
ends' strongest neighbors overlap, and the strongest `keep` share
(0.2) plus every maximum spanning tree is laid out by stress. Hidden
groups in a hairball come apart. Every edge stays drawn; the edge
field backbone says which ones shaped the layout, e.g.
(backbone == false).color = '200,200,200,60'.

### `bestAttack(methods=None, target=0.1, reinsert=False, weights=None)`

bestAttack() runs several dismantling attacks (dismantle) and ranks
them by how fast they break the network: auc (area under the
largest-piece curve up to the target; lower) and removed (the share
of nodes it took; lower). By default: degree, adaptive degree,
betweenness, adaptive betweenness, collective influence (l=1 and 2),
CoreHD and random failures. methods= your own list, as dismantle
calls (paramGrid(dismantle, method=["ci", "corehd"], reinsert=[false,
true])). Each attack's order is kept in the field attack_1,
attack_2, ...; click a method's name to color by it. weights= as
in bestLayout. The graph isn't changed.

### `bestBackbone(methods=None, keep=0.2, weight='weight', weights=None, apply=True, name='backbone')`

bestBackbone() extracts several backbones (the edges that matter
most) and ranks them by what they preserve. Direction is ignored and
parallel edges are added up. Methods:

```
disparity      edges carrying an unusual share of a node's strength
               (Serrano et al. 2009)
noise          weight beyond what the ends' strengths predict, in
               standard deviations (after Coscia & Neffke 2017)
threshold      the heaviest edges
strongest      each edge's best rank among either end's edges
               (as keepStrongest)
quadrilateral  edges embedded in many 4-cycles (Nocaj et al. 2015;
               ignores weights; as backboneLayout)
spanning       a maximum spanning tree (its own size)
pathfinder     PFNET(r=inf), the union of maximum spanning trees
               (its own size, as pathfinder)
```

The ranked methods keep the top keep= share of the edges (0.2), so
they're compared at the same size. Measures (higher is better):

```
edges        share of edges kept (lower: a backbone should be small)
weight       share of the total weight kept
nodes        share of linked nodes still linked
giant        share of nodes in the largest component
strength     how well node strengths keep their order (Spearman)
communities  how alike Louvain communities are before and after (NMI)
```

When the edges' weights are all the same, threshold is left out and
weight isn't scored. weights= as in bestLayout. Each backbone is kept as the edge
field backbone_<method> (click a method's name to show only it);
apply=true copies the winner into backbone (name= another) and shows
only its edges (showAll() brings the rest back).

### `bestClusters(methods=None, weights=None, apply=True, truth=None, seeds=3, each=None, name='best_class', consensus=False)`

bestClusters() runs several community-detection methods and ranks
their partitions, returning a table best first (score 1 = best on
every measure, 0 = worst). By default it tries louvainClusters,
leidenClusters, infomapClusters, walktrapClusters,
fastGreedyClusters, labelPropagationClusters and
eigenvectorClusters.
methods= your own list, as commands:
bestClusters(["louvainClusters(resolution=2)", "sbmClusters(count=4)"]).
Measures (undirected, with edge weights):

```
modularity   edges inside clusters beyond chance (higher)
conductance  share of each cluster's edges that leave it, mean over
             nodes (lower)
coverage     share of the edge weight inside clusters (higher; not
             scored unless weighted: one big cluster covers everything)
singletons   share of nodes alone in a cluster (lower)
stability    how alike runs with other seeds are (NMI; higher);
             a method without a seed= option counts as 1
agreement    how alike it is to the other methods (mean NMI; higher)
truth        NMI with known groups, with truth=field (higher)
```

Modularity favors methods that maximize modularity, so the default
balances it against conductance, singletons, stability and agreement.
With truth=, only truth is scored unless you give weights.
weights= as in bestLayout: {"modularity": 2, "agreement": 0}, or a
measure's name to rank by that alone.
seeds= runs per method for stability (1 skips it). each= stops a
method after that many seconds (only methods that report progress
notice it).
consensus=true also ranks a "consensus" row: the methods' partitions
combined as consensusClusters(fields=...) does (each method counts
once), stored in consensus_class. Its stability comes from combining
each seed's reruns. It sits in the middle of the methods, so it
tends to win on agreement; weights={"agreement": 0} drops that edge.
Each method keeps its own field (louvain_class, ...); click a
method's name in the table to color by it. apply=true also copies
the winner into best_class (name= another).

### `bestCommunication(target, measures=None, weight='weight', length=None, position=None, pairs='all', weights=None)`

bestCommunication(fc) asks which model of communication best
explains a relation between nodes, e.g. functional connectivity
read with readMatrix: it computes each communication matrix and
ranks them by the Spearman correlation with the target over pairs
of nodes (the sign is flipped for measures where less means more,
such as path length, so higher is always better). pairs="unconnected"
uses only pairs with no direct edge, where the models differ most
(Goni et al. 2014). Click a measure to compute its matrix as m.

### `bestLayout(layouts=None, weights=None, apply=True, tries=1, gallery=False, cache=True)`

bestLayout() tries several layouts from the current positions, measures
each with layoutStats(), and keeps the best one, returning a table of
every layout's statistics and score (1 = best on every measure, 0 =
worst). By default it tries one quick layout from each family:
forceAtlas2Layout(linLog=true) (energy), frLayout (spring),
kkLayout (stress), lglLayout (multilevel) and motifLayout
(structure first).
layouts= your own list, as commands: bestLayout(["kkLayout()",
"forceAtlas2Layout(linLog=true)", "circleLayout(dept)"]).
weights= how much each measure counts (1 by default, 0 for
edgeOrthogonality):
weights={"crossings": 3, "overlaps": 0} (the others keep their
defaults), or a measure's name to
rank by that alone: weights="stress".
apply=false only compares: the graph stays as it was. Every layout
tried is kept as a saved state named after it, so morph("kkLayout()")
(or clicking its name in the table) goes back to it.
tries= runs each layout that many times, the first from the current
positions and the others from random ones, and keeps its best run.
When labels are showing, labelClutter (labels sitting on a node,
edge or another label) is scored too, with every layout scaled to
the size of the drawing you started from, so spreading nodes far
apart doesn't win by shrinking the labels in comparison.
Columns: time (seconds) and displacement (how far the layout moved
nodes from where they started, after allowing for shifting, scaling
and turning; give it a weight to prefer layouts that keep your
drawing's shape) are reported but not scored.
Each layout is kept as a state named after it, so you can look:
morph("kkLayout()") or loadState("kkLayout()") (these restore the
whole graph as it was during the search).
Runs are remembered: running the same layout again from the same
positions, on a graph whose nodes, edges and data haven't changed
(colors don't count), reuses the result, so changing weights= or
adding layouts to the list only runs what's new. Running bestLayout
again on the drawing the last search left starts from where that
search started, so the layouts are compared from the same place. cache=false runs
everything again (for a layout with seed=None, say).
gallery=true opens pictures of every layout tried, side by side, best
first (stateGallery); click one to go back to it.
To compare settings, give a grid: bestLayout(paramGrid(bigAngleLayout,
cosine=[0, 1, 3], sine=[0, 1, 3])); the table gets a column per
setting.
The whole search is one undo step.

### `bestLinks(methods=None, hide=0.1, folds=3, weights=None, count=20, add=False, seed=0)`

bestLinks() compares link-prediction methods: for each of `folds`
rounds it hides a share of the edges (hide=0.1), scores the unlinked
pairs from what's left with every method, and measures how well the
hidden edges come out on top, as evaluateLinks does:

```
auc        how often a hidden edge outscores a pair that was never
           linked (0.5 is chance; higher)
precision  of the top-scored pairs, as many as were hidden, the
           share that are hidden edges (higher)
```

Both are means over the folds (aucSpread and precisionSpread give
their standard deviation). methods= a list of predictLinks methods
(default: "adamic_adar", "jaccard", "common", "resource"). weights=
as in bestLayout. Returns a table, best first; it then lists the
winner's top `count` predictions (predictLinks); add=true adds
them as edges. Click a method's name to list its predictions. The
graph isn't changed unless add=true.

### `bestModel(models=None, samples=5, weights=None, seed=0, each=None)`

bestModel() fits several random-graph models to the graph,
draws `samples` graphs from each and ranks the models by how well
their graphs match this one (direction ignored; up to 2000 nodes):

```
random         every pair joined with the same probability (Erdos-Renyi)
same degrees   expected degrees as in the graph (Chung-Lu)
blocks         stochastic block model, blocks from Louvain
degree blocks  degree-corrected block model (Karrer & Newman 2011)
scale-free     preferential attachment (Barabasi-Albert)
small-world    a rewired ring (Watts-Strogatz), rewiring chosen to
               match the clustering
```

Measures, each a gap between the models' graphs and this one (0 =
matches; lower is better):

```
degree         degree distributions (Kolmogorov-Smirnov distance)
clustering     mean clustering coefficient
paths          mean shortest-path length (relative)
assortativity  degree assortativity
giant          share of nodes in the largest component
modularity     the best (Louvain) modularity
aic            Akaike information criterion, for the models with a
               likelihood (not scored unless weighted; then the
               models without one rank last on it)
```

The block models' blocks are found, not counted as parameters, which
flatters their aic.
models= can also hold generator calls, to fit a model's parameters
by trying them: bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6],
p=[0.01, 0.1, 0.3])) runs each call `samples` times (with seed=0,
1, ... when it takes a seed, and without a layout) on a scratch graph,
so yours isn't touched, and ranks them with the built-in models
you list; the table has a column per parameter that varies. This is a
search by simulation, not a likelihood fit. each= stops one call
after that many seconds. weights= as in bestLayout. Returns a table, best
first; click a model's name to draw one of its graphs in a new tab
(the degree-corrected model has no generator).

### `bicluster(field, k=2, weight=None, seed=0, name='bicluster_class')`

bicluster(kind, k) groups both sides at once into k blocks whose
rows and columns link mostly to each other (spectral co-clustering,
Dhillon 2001), as biclustering does for genes and conditions.
weight= an edge field. Nodes without links get -1. Stores the block
in bicluster_class (name= another) and returns the blocks;
showMatrix(order=bicluster_class) shows them.

### `bigAngleLayout(length=80, iterations=300, cosine=1.0, sine=1.0, seed=0)`

bigAngleLayout() runs BIGANGLE (Huang, Eades, Hong and Lin, 2013) from
the current positions: a spring layout with two more forces, one that
opens edge crossings toward right angles and one that spreads each
node's edges evenly around it. In the authors' study it gave fewer
crossings, wider crossing angles and more even edges than the plain
spring layout, and people read its drawings faster and more accurately.
length= the natural edge length; iterations= steps; cosine= and sine=
scale the two extra forces (0 turns one off: both 0 is the plain
spring layout). It suits small graphs (the paper drew 10-50 nodes);
crossings are checked between every pair of edges.

### `bigclamClusters(count=None, seed=0, name='bigclam', minStrength=None)`

bigclamClusters() finds overlapping communities with BigCLAM (Yang
& Leskovec 2013, ported from SNAP): every node gets a strength of
membership in every community, and two nodes are likelier to be
linked the more communities they share strongly (P = 1 -
exp(-sum of products of strengths)). A node is in a community when
its strength there exceeds sqrt(-log(1 - density)) (minStrength=
another cut). count: how many communities to fit; None chooses it by
hiding some edges and keeping the count that predicts them best
(slower). Stores bigclam_classes ("0;2"), bigclam_count and the raw
strengths bigclam0, bigclam1, ... (0 = none; name= another prefix);
returns the communities, largest first (members strongest first).
showOverlaps(bigclam_classes) draws them; resize(bigclam0) shows
one community's core. Direction and weights are ignored. seed=None
varies the result.

### `bipartivity(method='spectral', seed=0, name='bipartivity')`

bipartivity() measures how close the network is to two-mode (1 = it
is; ignoring direction, weights and loops):

```
"spectral"     Estrada and Rodriguez-Velazquez's beta (2005): the
               share of closed walks of even length. Also stores each
               node's own beta in the field bipartivity (name= another).
"frustration"  Holme et al. (2003): 1 - the share of edges inside a
               side, for the best split found (annealing, seed=).
"szeged"       Pisanski and Randic's Sz/Sz* (2008), from the Szeged
               index and its revised form, within each connected
               piece (all-pairs distances; up to about 3,000 nodes).
```

Returns the value.

### `bipartize(edges=False, seed=0)`

bipartize() finds nodes whose removal leaves a two-mode network (the
odd cycle transversal problem); bipartize(edges=true) finds edges
instead (edge bipartization). Both are NP-complete, so these are
heuristics: for edges, those inside a side of the best two-way split
found by annealing (seed=); for nodes, the best-connected node of
each odd cycle, keeping only those still needed. Returns the set;
e.g. bipartize().color = red, or remove(bipartize(true)).

### `biRank(field, alpha=0.85, beta=0.85, weight=None, query=None, count=5, name='birank')`

biRank(kind) ranks both sides of a two-mode network together
(BiRank, He et al. 2017): a woman ranks high when she goes to
high-ranked events, and an event when high-ranked women go. Each
tie's push is divided by the square root of both ends' degrees, so a
busy node can't win on activity alone. alpha (0.85) is how much the
first kind's scores (the field's first value) come from their ties
rather than from the prior; beta the same for the other kind. The
prior is uniform, or with query= a node or set of nodes the ranking
is personalised to them (each side's query nodes share its prior; a
side with none in the query gets none). weight= an edge field to use
as tie strength. Stores the score in the field birank (name=
another; the scores of each kind sum to about 1 with the uniform
prior) and returns a table of the `count` top nodes of each kind.

### `bitriangles(field=None)`

bitriangles() counts the bitriangles of a two-mode network: cycles of
six, three nodes from each side (Opsahl 2013's two-mode analog of a
triangle). The sides come from the two-valued node field given
(bitriangles(kind)), or from two-coloring the graph. Counted from the
triangles of one side's projection, with the nodes each pair shares
(inclusion-exclusion; no exhaustive search, unlike cycleCounts(6)).

### `blockDensity(field, permutations=1000, seed=0)`

blockDensity(field) prints the density of ties within and between
the groups of a node field (the share of possible ties present; the
diagonal is within each group) with the expected density, that of the
whole network. It tests whether ties stay within groups: the
difference between the density within groups and between them,
against shuffling the field's values among the nodes. Returns
{"density": {value: {value: d}}, "expected", "within", "between",
"difference", "nullMean", "range95", "p", "permutations"}.

### `blockmodel(count=None, model='structural', restarts=10, seed=0, name='block', density=0.5)`

blockmodel(3, model="structural") finds a generalized blockmodel
(Doreian, Batagelj & Ferligoj, Generalized Blockmodeling, 2005; Pajek's
Operations > Blockmodeling): it splits the nodes into count clusters
(default 3) so that the ties between every pair of clusters (a block) fit an ideal
block type as closely as possible, and reports the error: how many ties
would have to be added or removed for a perfect fit.
model="structural": every block is null (no ties) or complete (all
ties), i.e. structural equivalence. model="regular": null or regular
(every node in the row cluster sends a tie into the column cluster and
every node there receives one), i.e. regular equivalence: same kind of
ties to the same kinds of others (bosses each have some workers).
Or prespecify the model, as in Pajek's MDL files: a count x count list
of rows, each cell a block type or a list of allowed types, e.g.
[["com", "com"], ["com", "nul"]] for core-periphery (cluster 0 the core).
Block types: "nul" null, "com" complete, "reg" regular, "rre"
row-regular (every row has a tie), "cre" column-regular, "rdo"
row-dominant (one row node tied to every column node), "cdo"
column-dominant, "den" density at least density= (default 0.5),
"dnc" don't care. Self-ties are ignored, so a
complete diagonal block needs every tie except to itself.
The error is minimized by relocation (moving a node to another cluster
or swapping two, keeping improvements) from restarts= random partitions
(default 10; seed= makes it repeatable), stopping early at error 0.
It is a local search: more restarts can find a lower error, and
regular models especially have many near-optimal partitions.
Undirected graphs count each tie once. Writes each node's cluster to
the field name= (default block): with "structural"/"regular" 0 is
the largest cluster; with your own model, cluster i is row i of it.
Returns the result (print it, or .error, .image, .clusters, .sizes).
Unlike blockModelClusters (structural equivalence only, by
correlating tie profiles and clustering them: fast, but no error and
no choice of model), this fits the model you choose and reports how
well it fits. Time: about 0.1-2 s per restart at 400 nodes and 3
clusters, growing with nodes squared and with count; up to 1500 nodes.
Self-ties and edge weights are ignored (binary blockmodeling).

### `bootstrapPercolation(k=2, trials=10, seed=0, show=True)`

bootstrapPercolation(k) asks how much of the network ends up active
when a random share f of the nodes starts active and any node with
at least k active neighbors becomes active too, until nothing
changes. Returns [(f, final active share)] for f from 0 to 1 and
charts it: for k >= 2 the jump to (nearly) everything is sudden, a
discontinuous transition (Artime et al. 2024, Fig. 1d). Averaged
over trials. The graph isn't changed.

### `boundarySpanners(field, name='spanner')`

boundarySpanners(group) finds ORA's boundary spanners: nodes that
are their group's only tie to some other group, so the two groups
lose touch without them. Stores in spanner the number of groups each
node alone connects its group to (0 for most nodes) and returns the
spanners. Direction is ignored.

```
boundarySpanners(dept)
spanner >> color
```

### `bowTie(name='bowtie')`

bowTie() splits a directed network the way the Web was described in
2000: the largest strongly connected component ("core"), the nodes that
can reach it but not be reached from it ("in"), those reached from it
that can't reach back ("out"), "tube" nodes on paths from in to out that
bypass the core, "tendril" nodes hanging off in or out, and "other"
for nodes outside the core's weakly connected component. Sets the node
field bowtie (name= another) and returns it, with the part sizes in
.sizes, e.g. {"core": 224, "in": 89, ...}.
Undirected edges count both ways.

### `bridgeCentrality(field, weight=None)`

bridgeCentrality(community) finds the nodes that tie one group to
another (Jones, Ma & McNally 2019), for symptoms that link two
disorders or people who link two teams. field gives each node's
group. It stores bridge_strength (total size of a node's edges into
other groups), bridge_ei (their signed sum: one-step expected
influence), bridge_closeness (1 / average distance to the nodes of
other groups, edges as long as 1/size) and bridge_betweenness
(shortest paths between other groups that pass through it). weight=
an edge field; default pcor if there is one, else weight, else 1.
Returns the nodes by bridge strength.

### `brokerage(field, name='brokerage')`

brokerage(field) counts, for every node, the five brokerage roles of
Gould and Fernandez (1989): each time it is the middle of a path a -> b -> c
with no direct tie a -> c, the groups (values of field) of a, b and c
say which role b plays:

```
coordinator     all three in the same group
itinerant       a and c in one group, b in another (a consultant)
representative  a and b in one group, c in another (b speaks for the group)
gatekeeper      b and c in one group, a in another (b lets outsiders in)
liaison         all three in different groups
```

Undirected edges count both ways. Each role goes into a node field
brokerage_coordinator, ... (name= another prefix), with the total in
brokerage_total. Returns a table of the nodes with any brokerage, most first.

### `bubbleTreeLayout(root=None)`

bubbleTreeLayout() draws each component as a Bubble Tree (Grivet et
al. 2006) of its breadth-first spanning tree (from the best-connected
node, or from root): every node sits at the center of a circle (its
bubble) holding its subtree, with its children's bubbles on a ring
around it, leaving an opening toward its parent, so edges stay short
and subtrees never overlap. The bubbles are outlined; any later layout
removes them.

### `butterflies(field=None, name='butterfly_count')`

butterflies() counts the butterflies of a two-mode network: two nodes
on one side both linked to the same two on the other (a 2x2 biclique, the
smallest cycle a two-mode network can have; Robins-Alexander clustering
is built on them). Each node and edge gets the number of butterflies it
is in, in the field butterfly_count (name= another). The sides come from
the two-valued node field given (butterflies(kind)), or from
two-coloring the graph. Counted through wedges, from whichever side has
fewer (Sanei-Mehri et al. 2018): fast on large sparse networks. Returns
the total.

### `cascadesFromEvents(events, window, name='cascade', minSize=2, show=True)`

cascadesFromEvents(events, window) finds cascades in a log of
events (posts, purchases, calls, infections): an event at node v
follows an event at a neighbor u (an edge u - v, or u -> v when
directed) that happened before it, at most `window` earlier
(0 < t_v - t_u <= window); chains of such events form a cascade
(SNAP's CascGraph / CascFind; Leskovec et al. 2007). Events can be:

```
a node field              one event per node (blank or negative: none)
[(node, time), ...]       several events per node allowed
[(item, node, time), ...] item = what spread (a meme, a product, a
                          URL): only events of the same item chain
[(item, node, time, src)] src = the node it replied to / reshared
                          from: follows src's event instead of
                          the graph (no edge needed; None = graph)
"events.csv"              rows node,time or item,node,time[,source]
```

Nodes are nodes or names. Cascades with fewer than minSize (2)
events are left out. Stores `cascade` on nodes (0 = largest; -1 =
none; a node in several takes the largest) and `cascade_edge` on
the edges events traveled along. Prints a table (size = nodes,
events, depth = longest chain of hops, duration, start node; point at
a row to see the cascade), charts the size distribution, and returns
the cascades, largest first, each a set of its nodes and the edges
it traveled (c.edges is every edge touching its nodes, as for any set);
.times is [{node: time}, ...] for inferNetwork(c.times) to guess who
passed it to whom without the graph. Time grows with events x degree.

### `center(*d)`

center() fits the whole graph; center(seq) zooms to the given elements.

### `centralityLayout(field='degree', group=None, shrink=10, length=50)`

centralityLayout(field) puts the node with the highest value of a
numeric field (degree, pagerank, betweenness, ...) in the center and
every other node at a distance that grows as its value falls, then
arranges the angles by stress so linked nodes stay near each other
(Brandes & Pich 2011, graphlayouts' layout_with_centrality). Unlike
concentricLayout, the radius follows the value exactly instead of a
few rings. group= a node field keeps each group in its own angular
sector, shrink= degrees of gap between sectors (10); length= pixels
per hop (sets the overall size).

### `cesnaClusters(fields, count=None, alpha=0.5, seed=0, name='cesna', minStrength=None)`

cesnaClusters(fields) finds overlapping communities from the links
and from node attributes together, with CESNA (Yang, McAuley &
Leskovec 2013, ported from SNAP): like bigclamClusters, but each
community also predicts attributes (a logistic model per attribute),
so nodes that share attributes are drawn together and each community
is described by the attributes it raises. fields: node fields, e.g.
cesnaClusters([dept, jobfun]); text fields become one yes/no
attribute per value (dept=sales), true/false fields stay as they
are, numbers become "above the median". alpha (0-1, default 0.5):
the weight of the attributes against the links. Stores cesna_classes,
cesna_count and strengths cesna0, cesna1, ... (name= another prefix);
prints and labels each community with its most characteristic
attributes. count=None chooses the number of communities by
cross-validation (slower).

### `changePoints(series, column=None, baseline=None, k=0.5, h=None, method='cusum', show=True)`

changePoints(series) finds when a measure over time changed, as
ORA's change detection does: it takes the mean and standard deviation
of the first `baseline` values (a third of them, at least 3), and

```
method="cusum"     (Page 1954) adds up standardized deviations
                   beyond k (0.5) in each direction and flags a
                   point when either sum passes h (4): small
                   lasting shifts show up
method="shewhart"  flags a single value more than h (3) standard
                   deviations from the mean: sudden jumps
```

series: a list of numbers, of (x, y) pairs, or a table such as
statsOverTime's with column= the measure:

```
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
changePoints(statsOverTime(year, show=false), "density")
changePoints(values, method="shewhart", baseline=10)
```

Plots the series with the flagged points marked and returns
{"change": x of the first flagged point (None: no change), "index",
"flags": every flagged x, "mean", "sd"}.

### `clearMessages()`

clearMessages() removes every message.

### `cliqueCensus(maxSize=None, perNode=False, limit=50000000)`

cliqueCensus() counts the cliques of every size from 3 up (groups where
everyone is linked to everyone; a triangle is a 3-clique), every clique,
not just the largest ones, which largestCliques() gives. maxSize=5 stops
at 5. perNode=true also stores in each node how many cliques of each
size it is in, in fields cliques3, cliques4, ... Each clique is found
once, grown only toward later nodes of a degeneracy order (kClist,
Danisch et al. 2018): quick on sparse graphs, but dense ones can have
very many cliques; it stops with an error after `limit` of them.
Direction is ignored. Returns {size: count}.

### `clusterAgreement(fields, name='agreement')`

clusterAgreement([louvain_class, leiden_class, infomap_class]) gives
every node an agreement (0-1, in the field agreement; name= another):
across each pair of results, the share of the nodes grouped with it
in one that are grouped with it in the other too. 1 = the results
agree where it belongs; low values are boundary nodes the methods
dispute (agreement >> color shows them). Returns the mean.

### `clusterGallery(field=None, relayout=False, count=60, order='size', columns=None, live=False, images=False, side='right')`

clusterGallery(louvain_class) opens a gallery with a small drawing of each
group of a node field (largest first, up to count), each scaled to fit
its tile. relayout=true lays each group out on its own (a spring
layout of just its nodes and the edges among them) instead of keeping
its place in the whole drawing. Hovering a tile highlights its nodes,
clicking selects them; pointing at nodes in the graph lights up their
tiles. With no field, the newest clustering (a *_class field).
order= sets the order of the tiles: "size" (largest first, the default),
"value" (by the field's value), a numeric node field (highest group
average first, e.g. order=pagerank), or a list of values; a leading
"-" reverses it ("-size": smallest first). columns=1 shows one tile
per row (wider tiles); the default fits as many as the panel allows.
live=true redraws it after every change to the graph (or click Live
on the panel). images=true draws each tile as a picture (PNG) instead
of SVG, which is much lighter with many or big clusters (count=500).
side="bottom" puts the tiles in one long row under the graph instead.
Any groups can go in a gallery too: groupBy(dept) >> gallery.
(clusterView is its old name.)

### `clusterSignificance(samples=20, resolution=1.0, seed=0)`

clusterSignificance() asks whether the communities are more than
chance: modularity is high even in random networks (Guimera et al.
2004), so it compares the modularity Louvain finds here with what it
finds in `samples` (20) random networks with the same degrees
(edge-end swaps). Reports both, the z-score and an empirical p-value
(the null isn't normal, so trust p over z). Edge weights and
direction are ignored.

### `clusterStates(states=None, resolution=1.0, smooth=True, seed=0, name='leiden_class')`

clusterStates() finds communities (Leiden) in every saved state and
saves them into each state's `name` field (leiden_class). smooth=true
(the default) starts each state from the communities of the one
before, so groups only change where the graph does, instead of
reshuffling at every step; then trackCommunities(leiden_class) and
plotFlow follow them. Returns a row per state: its groups and how
much they agree with the state before (NMI: 1 the same, 0 unrelated).

### `codaClusters(count=None, seed=0, name='coda', minStrength=None)`

codaClusters() finds communities in a directed network with CoDA
(Yang, McAuley & Leskovec 2014, ported from SNAP): each node gets a
sending and a receiving strength for every community, and u -> v is
likelier the more u sends to communities v receives in. A community
can be cohesive (its senders are its receivers: a group that talks
among itself) or 2-mode (senders differ from receivers: fans and
stars, buyers and sellers). A node is a sender (receiver) of a
community when its strength exceeds sqrt(-log(1 - density));
minStrength= another cut. Stores coda_classes (communities a node
sends or receives in), coda_count, and strengths coda_out0,
coda_in0, ... (name= another prefix); prints each community's kind,
senders and receivers; returns the communities, largest first.
Undirected edges count both ways. count=None chooses the number by
cross-validation (slower).

### `collapseMotifs(kind='fan', smallest=3)`

collapseMotifs("fan") collapses every motif found by findMotifs into
one meta-node (labeled with the kind and its size), which simplifies
the drawing without losing anything: expand(node) or expandAll() bring
the members back. Returns the meta-nodes.

### `collectiveInfluence(l=2, name='ci')`

collectiveInfluence() stores each node's collective influence (Morone
and Makse 2015) in the field ci: (k - 1) times the sum of (k - 1) over
the nodes exactly l steps away (l=2). High CI marks the nodes whose
removal breaks the network apart soonest, including ones that are
not hubs but sit next to many; dismantle("ci") removes them one at a
time, recomputing as it goes. Returns the field.

### `colorBy(field, start=None, end=None, middle=None, palette=None, transform='linear', midpoint=None)`

colorBy(field, start, end) colors elements along a gradient in
proportion to a numeric field's value; colorBy(field, palette="viridis")
uses a palette instead (see palettes; colorBy(field, "viridis")
is the same; "RdBu" with midpoint=0 for diverging data). transform may
be "linear", "log", "sqrt" or "rank"; middle=color adds a midpoint
color. midpoint=value makes a diverging gradient: that value gets the
middle color (white unless given) and the ends are equally far from
it, so equal changes up and down look equally strong, e.g.
colorBy(lfc, blue, red, midpoint=0) for fold changes. Compare
colorize, which spaces distinct values evenly.

### `colorByPhase(field, period=None, saturation=0.75, lightness=0.55)`

colorByPhase(phase) colors elements around a color wheel by a cyclic
value such as an oscillator's phase or an angle, so values a whole
period apart get the same color and nearby values similar ones (unlike
colorBy, whose ends differ). period= is the length of one cycle (default
2*pi; 360 for degrees, 24 for hours).

### `colorGraph(strategy='DSATUR', show=True, name='color_class')`

colorGraph() gives every node a color class (color_class, 0, 1,
2, ...; name= another field) so that no two neighbors share one,
using as few as it can find (greedy coloring; strategy "DSATUR"
(default), "largest_first", "smallest_last" or "random_sequential");
show=true also colors the nodes by class. Returns the classes (as
groups, largest first: len(colorGraph()) is the number of colors).
Planar networks (maps) never need more than four, though greedy
methods sometimes use five.

### `colorize(field, *cs, palette=None, transform=None, order=None)`

colorize(field) picks colors to suit the field: each value its own
clearly different color for text, true/false and group ids (louvain_class
and the like; the largest group first, see distinctColors), a gradient
for numbers (viridis; diverging around 0 when the values cross it, and
a sqrt or log transform when they are skewed; transform= overrides it,
"linear", "log", "sqrt" or "rank"). colorize(field, start, end) or
colorize(field, start, middle, end) a gradient over the sorted values.
colorize(field, palette="Set2") uses a palette (see palettes;
colorize(field, "Set2") is the same): a categorical one ("Set2",
"tableau10") gives the largest group its first color; a sequential or
diverging one ("Blues", "viridis", "RdBu") runs over the sorted
values. palette="distinct" treats any field, numbers included, as
classes: each value its own clearly different color, as many as needed.
colorize(field, {"dept1": red, "dept2": blue}) colors the listed values
(as field >> color({...}) does); the rest keep their color. Classes
take colors in the field's order (dept.order = ["dept3", "dept1"],
"value", "text"; the largest group first when it has none); order=
overrides it for this call: colorize(dept, "pajek", order="value").

### `combineGraphs(other, how='union', name=None)`

combineGraphs(other, how) combines this graph with another graph of the
session (a tab; see graphNames()) into a new one, matching nodes by name,
as Pajek's Networks menu does:

```
"union"         nodes and edges of both; weights of matching edges add up
"intersection"  edges in both (weight: the smaller)
"difference"    edges of this graph that the other lacks
"multiply"      the matrix product: an edge a -> c weighted by the sum
                over b of weight(a, b) x weight(b, c), e.g. authors x
                papers times papers x papers gives authors x papers
                cited; undirected inputs give undirected edges when
                the product is symmetric
```

Edges are matched with their direction (undirected ones either way).
The result opens in a new tab; use(name) goes back.

### `communication(measure='spe', weight='weight', length=None, position=None, show=True)`

communication(measure) computes a communication matrix: for every
pair of nodes, how well a signal could travel from one to the other
under a model of how signals move (Seguin, Sporns and Zalesky 2023).
Returns a matrix m: m.row(v) puts v's values to every node in a node
field (colorize it: where would stimulating v reach?), m.column(v)
those into v, m.at(a, b) one value, m.mean() the average, m.show()
draws it; qapCorrelation(m, fc) compares it with another relation.
Measures, from routing to diffusion:

```
"spe"   shortest path efficiency, 1/length (the default); "spl"
        the length itself; "hops" the fewest steps
"navigation"  greedy routing: each node passes the signal to its
        neighbor nearest the target in space (fields x, y and
        z if there is one; position=[...] others). Prints the
        share of pairs it reaches and how its paths compare
        with the shortest; failed pairs are None
"search"  search information: the bits a random walk would need
        to follow the shortest path (lower = easier to find)
"transitivity"  path transitivity: how many local detours
        surround the shortest path
"mfpt"  mean first passage time of a random walk (steps);
        "diffusion" its inverse
"communicability"  all walks, shorter ones counting more
```

weight= the edge field of connection strengths (more = stronger;
None counts each edge as 1). Path measures need lengths: 1/weight
by default, length="log" for -log(weight/max), or an edge field of
physical lengths (e.g. fiber_length). Direction is ignored.

### `compareGraphs(*states, models=True, seed=0)`

compareGraphs() says how alike whole graphs are, by NetLSD
(Tsitsulin et al. 2018): how heat spreads over each graph at 250 time
scales, from within a neighborhood to the whole graph, compared as a
distance (0 = indistinguishable; only the order and relative size of
distances mean anything). It compares the current graph with saved
states (saveState; name some, or all are used) and, with
models=true, with random graphs of the same size: "random" (same
nodes and edges), "same degrees" (edges rewired, degrees kept),
"scale-free" (Barabasi-Albert) and "small-world" (Watts-Strogatz).
The nearest model hints at what kind of network this is. Returns a
table, nearest first. Up to 2000 nodes; direction is ignored.

### `complement(seq)`

Everything (nodes if seq has nodes, edges if it has edges) not in seq.

### `composeNetworks(a, b, c, relation=None, weight='count', tab=False, name=None)`

composeNetworks("agent", "task", "knowledge") derives a-c ties through b, as
ORA's matrix algebra does: block agent x task times block task x
knowledge gives the knowledge each agent's tasks need. Each nonzero
product becomes an edge with relation "derived:agent-task-knowledge"
and weight = the product (how many tasks link them; weight="binary"
makes every weight 1). Running it again replaces that set; undo()
removes it. a == c (agent, task, agent: agents sharing tasks) gives
ties between different nodes only. relation= uses only ties with
that relation (see metaMatrix). tab=true puts just the a and c nodes
and the derived ties in a new graph instead (name= names it; use()
goes back).

### `condenseGraph()`

removeDisconnected, removeSelfLoops, then alternate removeLeaves and
shortcutNodes until nothing changes. Returns [removed, added].

### `congruence(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

congruence() measures how well who-knows-what and who-has-what match
what the tasks need, as ORA does on a meta-network (see metaNetwork):

```
node fields, on agents and on tasks:
  knowledge_needs   share of the knowledge needed (by an agent's tasks;
                    by a task) that is missing (0 = nothing missing)
  knowledge_waste   share of the knowledge held (by an agent; brought to
                    a task by its agents) that is not needed
  resource_needs, resource_waste   the same for resources
node fields on agents:
  agent_communication   share of other agents it talks to or must (handoff,
                        shared task, negotiation)
  individual_congruence, weighted_congruence   share of its coordination
                    needs (AT*TT*AT') met by an actual tie
```

Returns and prints the network values: the organization's needs and
waste (agent and task views), strict knowledge/resource congruence
(1 = knowledge supplied to tasks exactly when needed), communication
congruence and social technical congruence.
Formulas from ORA's technical reports (CMU-ISRI-04-106, CMU-ISR-13-108,
CMU-ISR-20-110); class names and relation= as in blocks(); help in
the module orgdesign for each formula.

### `consensusClusters(fields=None, runs=10, threshold=0.5, resolution=1.0, seed=0, name='consensus_class')`

consensusClusters() combines many community detections into one
(Lancichinetti & Fortunato 2012): it runs Louvain `runs` times (10)
with different seeds, counts for every pair of nodes the share of
runs that group them together, keeps the pairs at or above
threshold (0.5) as a weighted network and clusters that, repeating
until every run agrees. The result is steadier than any single run.
fields=[louvain_class, infomap_class, ...] starts from results you
already have instead (each method then counts once; nodes the
methods split are settled by Louvain on the shared network).
resolution as in louvainClusters. Stores consensus_class (name=
another) and agreement (as clusterAgreement, for the starting
results).

### `constrainedStressLayout(x=None, y=None, length=50)`

constrainedStressLayout(x=year) puts every node at its value of a
numeric field along one axis (x= left to right, or y= upwards) and
arranges the other axis by stress, so it reads as a timeline or a
ranking and still as a network (graphlayouts'
layout_with_constrained_stress). The field's range is spread over as
many hops as the graph is wide; length= pixels per hop.

### `convolutionClusters(field, width=None, name='convolution_class')`

convolutionClusters(field) splits nodes into classes by the values of a
numeric node field (Melancon and Sallaberry 2008): the values are
histogrammed, the histogram is smoothed with a Gaussian of standard
deviation width, and it is cut at the valleys (local minima) of the
smoothed curve; nodes between two cuts share a class. The default width
is Silverman's rule of thumb; a smaller width gives more classes. Try
plotHistogram(field) to see the valleys. Nodes without a number get -1.
Stores convolution_class (0 = largest; name= another field) and returns
the classes.

### `copyNode(template, name, **extra)`

Create node `name` with all field values copied from `template`.

### `corePeriphery(name='core')`

corePeriphery() splits the nodes into a densely connected core and a
periphery that links to the core but hardly to itself (Newman, Networks,
section 14.7.3; Borgatti and Everett's discrete model): the split that
best matches the ideal pattern where every pair involving a core node
is linked and no pair of peripheral nodes is. Sets the node field
core (1 in the core, 0 outside; name= another) and returns it, with
.size (the core's size) and .fit (the correlation with the ideal
pattern). Direction is ignored.

### `correspondenceAnalysis(field, rows=None, weight=None, name='ca', layout=False)`

correspondenceAnalysis(kind) places both sides of a two-mode
network on the same map (Greenacre 1984; ORA's Correspondence
Analysis): rows (nodes whose kind is `rows`, by default its first
value) and columns (the other side) that share ties sit close
together, and the first axis is the strongest pattern in who goes
with what. It is the SVD of the standardized residuals of the row x
column table; weight= an edge field counts ties by weight.

```
correspondenceAnalysis(kind)
correspondenceAnalysis(kind, layout=true)    # also draw it
```

Coordinates go in ca1 and ca2 (name= another prefix; nodes with no
ties get none). Prints each axis's share of the inertia (how much of
the pattern it shows) and returns the two fields.

### `countPattern(pattern, at=None, name='pattern_count', without=None, **conditions)`

countPattern(pattern, name=condition, ...) counts, for every node,
the matches of a pattern it takes part in as `at` (default: the
pattern's first named node), and stores the count in a field
(pattern_count; name= another), as Cypher's COUNT { } does:

```
countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
countPattern("(n)-(a)-(b)-(n)", name="triangles")
```

Conditions and without= as in match(). Returns the field.

### `cugTest(measure, models=('density', 'degrees'), field=None, samples=200, seed=0)`

cugTest("transitivity") is a conditional uniform graph (CUG) test:
is a statistic of this network unusual for random networks that share
some of its features? Each model draws `samples` random networks on
the same nodes:

```
"density"  the same number of edges, placed at random (G(n, m))
"degrees"  every node keeps its degree, edges rewired by swaps
```

measure= "transitivity", "clustering" (average local), "reciprocity",
"degreeAssortativity", "averagePathLength" and "diameter" (over pairs
that can reach each other), "components", "centralization" (Freeman's,
of degree), or with field=: "eiIndex" and "assortativity" (the nodes
keep their values, the edges move). A function works too: it gets a
networkx graph and returns a number. Returns a table, a row per
model: observed, nullMean, range95 (middle 95% of the random
networks), pGreater and pLess (shares at least / at most as extreme,
counting the observed network). Direction is kept; parallel edges
count once.

### `cycleCounts(maxLength=6, limit=5000000)`

cycleCounts(maxLength) counts the simple cycles of each length from 3
to maxLength (default 6), ignoring direction: {length: count}. In a
two-mode network only even lengths occur. The search is exhaustive;
it stops with an error after `limit` steps (try a smaller maxLength).

### `dagLevel(name='dag_level')`

dagLevel() gives each node of a directed acyclic graph its level: 0 for a
source (no incoming edges), otherwise one more than the highest level
among the nodes with an edge into it, i.e. the length of the longest path
reaching it. Useful as a layer for hierarchical drawings. Raises an
error when an edge is undirected or the graph has a cycle. Stored in
dag_level (name=...); returns the field.

### `demo(step=None)`

demo() starts a guided tour of GUESS for newcomers, from selecting
nodes to communities, what-if analysis, Altair charts, a contagion model
and a small app. Each step explains an idea and runs its code as a
normal console cell. demo() picks up where you left the tour; demo(1)
starts it again, demo(9) at step 9, demo("advanced") at the first step
of that level (basic, intermediate, advanced). If you have a graph of
your own, the tour opens the sample in a new graph tab and leaves yours alone.

### `densification(time, steps=20, show=True)`

densification(year) asks whether a growing network gets denser: as
it grows, edges e(t) ~ nodes(t)^a (Leskovec, Kleinberg & Faloutsos
2005). `time` is an edge field (a number or date); the network at time t
is the edges up to t and the nodes they touch, measured at `steps` times;
repeated ties between the same two nodes count once.
a = 1: mean degree stays the same as it grows (sparse, as most models
assume); a > 1: it densifies (1.1-1.7 in citation, patent and
collaboration networks); a = 2: a fixed share of all pairs (dense, as
graphon models imply). Returns {"a", "points"} and, when show, draws
the log-log line with its fit.

### `density()`

The share of all possible node pairs that are linked: linked pairs
divided by n(n-1)/2 (parallel edges count once, self-loops not at all).
Direction counts: when any edge is directed, linked ordered pairs
divided by n(n-1), an undirected edge linking both ways (so a -> b
alone is 1/2 of the pair, a -> b plus b -> a all of it).

### `densityMap(weight=None, radius=None, levels=4, palette='Blues', heat=True, lines=True, opacity=0.6)`

densityMap() shades the space under the graph by how crowded it is
with nodes (a heatmap) and draws contour lines around the dense areas.
densityMap(sales) weights each node by a numeric field instead of
counting it once (missing or negative values count 0).
radius= is how far each node spreads, in graph units (default: from
the spacing of the nodes); levels= is the number of contour lines, or
a list of levels as fractions of the peak, e.g. [0.25, 0.5, 0.75];
palette= any palette (palettes()); heat=false draws only the
lines, lines=false only the heat; opacity= the heat's strongest
opacity. It follows layouts and hidden nodes. removeDensityMap().

### `differenceTest(a=None, b=None, measure='strength')`

differenceTest(a, b) asks whether node a's strength really differs
from node b's, from networkStability()'s resamples (bootnet's
bootstrapped difference test): the middle 95% of the resampled
differences, significant when it leaves out 0. measure="expected
influence", or two edges with measure="edge". With no a and b it
prints every significantly different pair. Returns {"difference",
"low", "high", "significant"} (a list of them for all pairs).

### `disableExtension(name)`

disableExtension("brokerage") turns an extension off: its commands go
away now and it doesn't load at start-up, but it stays installed
(enableExtension brings it back).

### `dismantle(method='ci', target=0.1, reinsert=False, l=2, seed=0, name='attack_order', show=True)`

dismantle() removes nodes, as an attacker would, until the largest
connected piece holds at most target= of the nodes (0.1), and says
how many it took. The graph isn't changed. method= the attack:

```
"degree", "betweenness", "pagerank"   highest first, ranked once
"adaptive degree", "adaptive betweenness", "adaptive pagerank"
               ranked again as nodes go (betweenness and PageRank
               every 1% of the nodes)
"ci"           collective influence (Morone and Makse 2015), l=2
               steps out, recomputed as nodes go
"corehd"       the highest degree in the 2-core until there is no
               core, then trees cut at their centers (Zdeborova
               et al. 2016); fast and among the best
"random"       failures, for comparison
or a node field (highest first).
```

reinsert=true then puts back the removed nodes the attack didn't
need, those that join the smallest pieces first (Braunstein et al.
2016): it lowers the count for every method.
Stores the order of removal in the node field attack_order (1 =
first; attack_order >> color shows it; name= another), charts the
largest piece against the share removed, and returns {"nodes":
removed nodes in order, "removed": how many, "share": as a share of
all nodes, "auc": area under the curve up to the target (lower
means a faster break-up; the measure in Artime et al. 2024),
"curve": [(share removed, largest piece share)]}. Direction is
ignored. bestAttack() compares the methods.

### `distance(source, target)`

distance(source, target): the straight-line distance between two
nodes' positions on screen.

### `distributeNodes(axis='x', nodes=None)`

distributeNodes("x") spreads the selected nodes (all nodes if none are
selected) so their centers are evenly spaced along x between the two
outermost ones, keeping their order; distributeNodes("y") does the same
vertically. distributeNodes(axis, nodes) spreads those nodes instead.

### `dominance()`

dominance() finds what every centrality index agrees on. v
dominates u when all of u's neighbours (other than v) are also v's
neighbours; then degree, closeness, betweenness, eigenvector and
most other indices never rank u above v. Stores `dominates` (how
many nodes it strictly dominates) and `dominated_by` (how many
strictly dominate it); nodes with the same neighbours are tied and
count for neither. Prints the share of pairs that are ordered this
way (1 only for a threshold graph, where every index gives the same
ranking) and returns a table of the nodes nobody dominates: every
such index puts one of them first. Undirected graphs only.
Example: dominance(), then colorize(dominates).

### `driverNodes(name='driver')`

driverNodes() finds a smallest set of nodes from which a linear
dynamic system on the network can be steered to any state (structural
controllability, Liu, Slotine and Barabasi 2011): the nodes left
unmatched by a maximum matching of the edges' heads to their tails.
Edges should be directed (an undirected edge counts both ways). Marks
them in the field driver (name= another), prints their share n_D and
returns them.

### `duplicate(items, dx=20, dy=20)`

duplicate(items, dx=20, dy=20) copies the nodes in items, every field,
dx and dy to the right and down, with the edges among them; it returns the
copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the name
becomes the new name, one set by hand is kept. Edges to nodes outside items
are not copied. Edit mode's Ctrl/Cmd+D runs it on the selection.

### `edgeBetween(a, b)`

edgeBetween("Alice", "Bob") is the set of edges joining two nodes
(given by name or as nodes), in either direction; usually one edge,
empty when they aren't linked. edgeBetween(a, b).color = red styles it;
edgeBetween(a, b)[0] is the edge itself.

### `edgeBoostClusters(method='louvain', link='common', runs=50, share=None, threshold=None, seed=0, name='edgeboost_class')`

edgeBoostClusters() finds communities that survive missing ties
(EdgeBoost: Burgess, Adar & Cafarella 2016). It adds a random batch of
likely-but-absent ties to the network, scored by link prediction
(link="common" neighbours, "jaccard", "adamic_adar" or "local_path"),
clusters it (method="louvain", "leiden", "infomap", "walktrap" or
"labelpropagation"), and repeats `runs` times (50). Nodes grouped
together in many runs form the communities: the cutoff is the number
of runs that best separates steady groups (threshold=0.8 fixes it at
80% of runs), and nodes in no steady group of three or more join the
group they share most runs with. share=0.1 adds ties equal to 10% of
the edges each run instead of a random number. Helps most on sparse
or partly observed networks. Stores edgeboost_class (name= another).
Example: edgeBoostClusters(method="infomap", link="jaccard")

### `edgeCrossings(pairs=False)`

edgeCrossings() counts the pairs of edges that cross in the current
drawing, with edges as they are drawn: straight, routed through bends
(bundling, orthogonal routing) or curved (curvedEdges); edges sharing
a node don't count. pairs=true returns the crossing pairs instead, e.g.
for e1, e2 in edgeCrossings(pairs=true): e1.color = red. A planar
network can be drawn with no crossings; finding such a drawing is
another matter.

### `edgeData(*args)`

edgeData(field, ...) or edgeData(edges, field, ...): one row per edge
(`name` is "a-b"), with `_edge`, the edge's id, for linking.

### `edgeStrength(name='edge_strength')`

edgeStrength() measures how embedded each edge is in its neighborhood
(Auber, Chiricota, Jourdan and Melancon 2003): it counts the triangles
and squares through the edge, relative to how many there could be. Edges
inside dense groups score high; a bridge between groups scores 0, so
hiding or cutting weak edges reveals the groups (see strengthClusters).
Directions are ignored. Stored in the edge field edge_strength
(name=...); returns the field.

### `effectiveDiameter(q=0.9, samples=None)`

effectiveDiameter() is the number of hops within which 90% (q=0.9)
of the connected pairs of nodes lie, interpolated between whole hops
(Leskovec, Kleinberg, Faloutsos 2005; SNAP's definition). Less
sensitive to a few long paths than the diameter. From every node, or
`samples` random ones (by default 1000 when there are over 2000
nodes). Direction is ignored.

### `effectiveDistance(node, weight='weight', name='eff_distance')`

effectiveDistance(node) measures how 'close' every node is to
node through a travel network, as an epidemic would see it
(Brockmann and Helbing, Science 2013). From node m, the share of m's
traffic (weight) that goes to n is P; the step m -> n costs
1 - ln P, so busy routes are short and a route among many is long.
Stores the shortest total in `eff_distance` (name=...; unreachable
nodes get None) and marks the edges of the shortest-path tree in the
edge field `eff_tree`. Arrival times of real epidemics grow almost
linearly with it. Returns the field.

### `eigengenes(traits=None)`

eigengenes() returns each module's eigengene from the last
makeFromCoexpression: {module: [one value per sample]}, the
module's main up-and-down pattern. eigengenes(traits), with traits
a dict {name: [one number per sample]}, instead prints and returns
the correlation of every module with every trait and its p-value
(Fisher z), WGCNA's module-trait table.

### `eiIndex(field)`

eiIndex(field) is Krackhardt and Stern's E-I index: (external ties -
internal ties) / all ties, where internal ties join two nodes with the
same value of field. -1: every tie stays inside its group; +1: every tie
crosses groups. Returns {"overall": ..., "groups": {value: index}} (a
group's index counts the ties of its members) and stores each node's own
index in the node field ei.

### `einverse(seq)`

All edges not in seq.

### `embed(dims=8, walks=10, length=40, window=5, p=1.0, q=1.0, seed=0, name='emb')`

embed(dims=8) gives every node coordinates in `dims` dimensions such
that nodes in similar network positions are close (node2vec, Grover
and Leskovec 2016): random walks from every node (`walks` of `length`
steps; p and q bias them toward returning or exploring), then a
factorization of how often nodes co-occur within `window` steps. The
coordinates are stored in fields emb0, emb1, ... (name=...), ready for
scatterLayout(emb0, emb1), similarity searches or a classifier
(toNetworkX(), or export the table). Fine up to a few thousand nodes.

### `enableExtension(name)`

enableExtension("brokerage") turns an extension back on and loads it.

### `enrichment(seq, sets, background=None, count=10, smallest=2, show=True)`

enrichment(seq, sets) tests which sets (from readSets, or any
{name: [node names]}) are over-represented among the nodes, against
the background (default: every node in the graph that is in at least
one set). For each set it gives the overlap k of n nodes, the set's
size K among the N background nodes, the fold enrichment
(k/n)/(K/N), the hypergeometric p-value and the Benjamini-Hochberg
q-value (the false discovery rate over all sets tested). Sets with
fewer than smallest background members are skipped. Prints the `count`
rows by p-value and returns all rows as dicts, best first.

### `ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0)`

ergm("edges + nodematch(dept) + gwesp(0.5)") fits an exponential random
graph model to the graph: how likely each tie is given the rest of the
network and the nodes' fields. A positive estimate means networks with
more of that statistic are more likely (homophily for nodematch,
closure for gwesp). Terms: edges, mutual, sender, receiver, triangle, ttriple, ctriple,
kstar(k), istar(k), ostar(k), gwesp(decay), gwdegree(decay),
gwidegree(decay), gwodegree(decay), degree(k), isolates,
nodematch(field), nodecov(field), nodeicov(field), nodeocov(field),
absdiff(field), nodefactor(field), named as in statnet's ergm.
sender and receiver give each node (but the first) its own out-tie
and in-tie effect, so "edges + sender + receiver + mutual" is Holland
& Leinhardt's p1 model (directed networks, up to 200 nodes).
estimate="MPLE" (pseudo-likelihood, fast; the exact MLE when no term
depends on other ties) or "MLE" (MCMC, the default when one does).
samples, interval and burnin tune the MCMC. The network is directed
if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
Written from the published methods (Hunter & Handcock 2006 and
others; see the manual), up to 3000 nodes.

### `ergmGOF(fit, samples=50, seed=0)`

ergmGOF(fit) checks an ERGM fit (Hunter, Goodreau & Handcock 2008):
it simulates `samples` networks from the fitted model and compares them
with the observed one on the degree distribution, edgewise shared
partners (ESP) and geodesic distances, statistics the model wasn't
fitted to. Each row gives the observed count, the simulated mean and
middle 95%, and a p-value: small p (and observed outside the range)
marks where the model misses. Returns the table.

### `estimateGraphon(k=None, show=True)`

estimateGraphon() estimates the graphon behind the graph by a
simplified sort-and-smooth (Chan & Airoldi 2014): the nodes are put in
order of degree (lowest first), the ordered adjacency matrix is cut
into k x k equal blocks (k defaults to sqrt(n)/2, at least 2), and each
block's density estimates W there. That works when nodes with
different u have different expected degrees (W's row averages
differ), the method's assumption. Returns the k x k matrix and stores
each node's block in the node field `graphon_block`; show=true draws
it as a matrix chart. As Crane (2018, chapter 6) stresses, graphon
models imply dense graphs (a positive share of all pairs tied), which
real large networks rarely are: use it for dense networks or for
teaching. Edge direction, weights and repeats are ignored.

### `exclusivity(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

exclusivity() finds single points of failure among the agents of a
meta-network (see metaNetwork), as node fields:

```
knowledge_exclusivity, resource_exclusivity, task_exclusivity
    sum over its items of exp(1 - how many agents have that item):
    1 for each item only it has, less the more others share it
knowledge_access, resource_access   1 if it alone has some item and
    has a single contact, and for that contact (the access index)
```

Prints the top `count` agents and returns the knowledge_exclusivity field.

### `execfile(filename)`

Run a Gython script file in the current namespace.

### `expandLayers(field, order=None, directed=False, name='layers')`

expandLayers(kind) turns a multiplex network (one set of nodes,
several kinds of edge, told apart by the edge field `kind`) into a
multilayer one in a new graph tab: a copy of every node in each layer
it has edges in, the layer's edges between the copies, and
"interlayer" edges joining each node's copies in consecutive layers
(order= a list of the layer values; default sorted). directed=true
points the interlayer edges forward, as for time: a temporal network
where nothing travels back in time. Copies keep the node's position
and get `layer` and `original`; run isometricLayout(layer) to stack
the layers. use(name) goes back to the original (the message names it).

### `exportCluster(nodes, filename='cluster.cls')`

exportCluster(degree > 3) writes a Pajek cluster (.cls): the vertex
numbers of some nodes (a set, a list, or a BOOLEAN node field: its true
nodes), in the vertex order exportPajek uses. readCluster reads it back.
Offered as a download.

### `exportCSV(filename='edges.csv', table='edges')`

exportCSV("edges.csv") writes the edge table (Source, Target, Type, Weight,
Label and edge fields); exportCSV("nodes.csv", "nodes") the node table.

### `exportDL(filename='graph.dl')`

exportDL("graph.dl") writes the graph as UCINET DL (an edge list with
weights). UCINET ties are directed, so an undirected edge is written both
ways. Offered as a download.

### `exportDOT(filename='graph.dot', clusters='cluster', layout=True)`

exportDOT("graph.dot") writes the graph for Graphviz: positions (fixed
nodes pinned with !), sizes, shapes, colors, labels, hidden elements and
every user field; nodes are grouped into cluster subgraphs by the field
named by clusters= (default `cluster`, e.g. clusters="louvain_class").
layout=False leaves positions out so Graphviz lays the graph out itself.
makeFromDOT reads it back. Offered as a download.

### `exportExcel(filename='graph.xlsx')`

exportExcel("graph.xlsx") writes an Excel workbook with an Edges sheet
(Source, Target, Type, Weight, Label, edge fields) and a Nodes sheet (Id,
Label, node fields), as exportCSV writes them; makeFromExcel reads it
back. Offered as a download.

### `exportGDF(filename)`

Write the graph to a GDF file (offered as a download in the browser).

### `exportGEXF(filename='graph.gexf')`

Write the graph as GEXF 1.3 for Gephi (offered as a download).

### `exportGML(filename)`

Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
it): fields, positions, colors and sizes. Offered as a download.

### `exportGraphML(filename)`

Write the graph as GraphML (offered as a download in the browser).

### `exportMermaid(filename='graph.mmd', direction='LR', clusters='cluster')`

exportMermaid("graph.mmd") writes the graph as a Mermaid flowchart, to
paste into Markdown (GitHub, GitLab, Notion, Obsidian) or the Mermaid
live editor: node labels and shapes, directed (-->) and undirected (---)
links with labels, dotted and thick lines, and colors as classDef
classes. direction= is TB, BT, LR or RL; nodes are grouped into
subgraphs by the field named by clusters= (default `cluster`). Mermaid
lays the chart out itself, so positions are not kept. Hidden elements
are left out. Offered as a download.

### `exportNNF(filename='graph.nnf', network='graph')`

exportNNF("graph.nnf") writes the graph as Cytoscape's nested network
format: each edge in its network (the edge field `network`, or
network=) with its interaction. Offered as a download.

### `exportPajek(filename=None, partitions=None, vectors=None)`

exportPajek("graph.net") writes the graph for Pajek: vertices with
labels and positions, directed edges as *Arcs and undirected ones as
*Edges with their weights (and time ranges). partitions= and vectors=
take node fields (one, or a list) and write a Pajek project (.paj)
instead, e.g. exportPajek("g.paj", partitions=[cluster], vectors=pagerank).
A text field is numbered 1, 2, ... in sorted order. Offered as a download.

### `exportPajekZip(filename='graph.zip', partitions=None, vectors=None, clusters=None, permutations=None)`

exportPajekZip("graph.zip") writes a zip of Pajek files: the network
(graph.net), a project with everything in it (graph.paj, which Pajek
opens in one go), and a file per node field: a partition (.clu) for
whole numbers and for text that groups nodes (fewer distinct values
than half the nodes), a vector (.vec) for decimals, a cluster (.cls)
for true/false fields. partitions=, vectors=, clusters= and
permutations= (.per) choose the fields instead, e.g.
exportPajekZip("g.zip", partitions=[dept], vectors=pagerank). Offered
as a download.

### `exportPartition(field, filename=None)`

exportPartition(cluster) writes a node field as a Pajek partition
(cluster.clu), in the vertex order exportPajek uses. A text field is
numbered 1, 2, ... in sorted order; no value is 0. Offered as a download.

### `exportPermutation(field, filename=None)`

exportPermutation(degree) writes a Pajek permutation (degree.per): each
vertex's place, 1 to n, when the nodes are sorted by the field (smallest
first), in the vertex order exportPajek uses. readPermutation reads it
back. Offered as a download.

### `exportProject(filename='project.zip', files=None, script=None)`

exportProject("work.zip") saves a project (openProject reopens it):
a zip of data files and scripts with __init__.gy as the main script.
files=[...] names the files to include (data, other scripts); without
it, the files the open graphs were loaded from. script= is the main
script, as source text or the name of a .py file; without it, every
command run this session (as saveHistory writes them). Files given by
a full path are stored by their name alone, and the script is changed
to match. Offered as a download.
Example: exportProject("study.zip", files=["edges.csv", "helpers.py"])

### `exportRDF(filename='graph.nt')`

exportRDF("graph.nt") writes the graph as RDF N-Triples (also valid
Turtle, so "graph.ttl" works): each node is a resource (its `uri` field,
or urn:guess:node:<name>) with an rdfs:label and its fields as typed
values; each edge a triple whose property is the edge's `predicate` (or
its label). Edge fields aren't written. makeFromRDF reads it back.
Offered as a download.

### `exportSIF(filename='graph.sif')`

exportSIF("graph.sif") writes the graph as Cytoscape's SIF: one line per
edge (source, interaction, target; the interaction from the edge field
`interaction`, `relation` or `predicate`, or the label) and each
unconnected node on its own. Names only: no fields or positions. Offered
as a download.

### `exportTGF(filename='graph.tgf')`

exportTGF("graph.tgf") writes the graph as Trivial Graph Format (yEd):
node names and labels, then edges with their labels. makeFromTGF reads it
back (as directed edges). Offered as a download.

### `exportTikZ(filename='graph.tex', width=8)`

exportTikZ("fig.tex") writes the graph as a TikZ picture for LaTeX,
`width` cm wide, from the node and edge fields: positions, sizes, shapes,
colors, visible labels, line styles, arrows and arcs (hidden elements are
left out). Include it with `\input{fig.tex}` after `\usepackage{tikz}` and
`\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
Screen-only effects (bundled edges, hulls) and annotations (drawText and other
drawings, legends) are not drawn; use the SVG export for those.
Offered as a download.

### `exportTLP(filename='graph.tlp')`

exportTLP("graph.tlp") writes the graph as a Tulip TLP file: labels,
positions, colors, sizes and every user field as properties. Tulip edges
are directed, so an undirected edge is written both ways. Offered as a
download.

### `exportVector(field, filename=None)`

exportVector(pagerank) writes a number node field as a Pajek vector
(pagerank.vec), in the vertex order exportPajek uses. Offered as a download.

### `exportVNA(filename='graph.vna')`

exportVNA("graph.vna") writes the graph as NetDraw VNA: node fields,
positions, colors, sizes, labels and hidden nodes, and ties with their
weight and text fields (number edge fields are left out: VNA reads a
tie's only number as its weight). Ties are directed, so an undirected
edge is written both ways. Offered as a download.

### `exportXGMML(filename='graph.xgmml')`

exportXGMML("graph.xgmml") writes the graph as XGMML (Cytoscape): names,
labels, every user field, positions, sizes, shapes, colors and edge
widths. makeFromXGMML reads it back. Offered as a download.

### `extensions()`

extensions() lists the installed extensions: name, version, whether
it's on, its commands, with links to turn each off or on and to remove
it. It returns a list of extensions with .name, .version, .enabled,
.loaded, .commands, .description and .error (why it didn't load).

### `extinctions(orders=('random', 'degree'), trials=10, seed=0, show=True)`

extinctions() simulates species loss in a food web: species are
removed one at a time ("primary" extinctions) and any species left
with nothing to eat dies out too ("secondary" extinctions; species
that eat nothing in the web, the basal ones, never starve). orders:
"random" (averaged over `trials`), "degree" (most connected first),
"least" (least connected first), "basal" (producers first) or a node
field (highest first). Plots the share of species surviving against
the share removed, and prints R50, the share of primary removals
that brings total losses to half the species (higher = more robust).
The graph isn't changed. Returns {order: [(removed, surviving)...]}.

### `findCycles(maxLength=5, among=None, limit=1000)`

findCycles(maxLength=5) finds directed cycles (A -> B -> ... -> A)
of up to maxLength nodes, e.g. money sent round a ring of accounts
back to where it started. among=nodes restricts the search. Each
cycle is a set of its nodes and edges (shortest first); at most
`limit` are returned. Undirected edges count both ways.

### `findDuplicates(field=None, threshold=0.85, among=None, count=50, show=True)`

findDuplicates(name) lists pairs of nodes whose values of a text
field look like the same entity: compared after normalizing (case,
accents, punctuation, word order, company suffixes and titles like
Ltd, Inc, Mr), scored 0..1 by string similarity, best first, at least
`threshold`. among=nodes restricts the search (e.g. one kind of
entity). Default field: label. Prints the first `count` pairs and
returns them all as (node, node, score) for review and mergeNodes; it
never merges anything itself.

### `findEdges(seq)`

The edges among the members of a (possibly mixed) set.

### `findMotifs(kind='fan', smallest=3, show=True)`

findMotifs("fan") finds NodeXL-style motifs, the small repeated
shapes that clutter big drawings:

```
"fan"        several leaves (nodes with one neighbor) on the same node
"connector"  several nodes linked to exactly the same 2-4 others and
             nothing else (e.g. people who all know the same two)
"clique"     groups where everyone is linked to everyone (each node
             in at most one, largest first)
```

with at least `smallest` members. Returns the groups (members only);
collapseMotifs(kind) replaces each with one meta-node.

### `findNodes(seq)`

The nodes among the members of a (possibly mixed) set.

### `fitDistribution(field='degree', xmin=None)`

fitDistribution(degree) fits a power law, a lognormal and an
exponential to the values of a numeric node field (or a list of
numbers) from xmin up, by maximum likelihood, and compares each pair
by Vuong's log-likelihood ratio test, as Clauset, Shalizi & Newman
(2009) recommend: R > 0 favors the first, and p says whether the
difference could be chance (p > 0.1: the data can't tell them apart).
With xmin left out it is chosen as fitPowerLaw does. Whole numbers
are fitted as continuous values from xmin - 1/2 (their approximation).

```
fitDistribution(degree)
fitDistribution(strength, xmin=2)
```

Returns {"xmin", "n", "powerlaw": {"alpha", "loglik"}, "lognormal":
{"mu", "sigma", "loglik"}, "exponential": {"rate", "loglik"},
"compare": [{"pair", "R", "p", "favors"}, ...]}.

### `fitEpidemic(cases=None, model='SIR', population=None, kind='incidence', show=True, seed=0)`

fitEpidemic(cases) fits a compartmental epidemic model to an
outbreak's curve by least squares, assuming a well-mixed population
(everyone equally likely to meet everyone: compare with spread() and
outbreaks() on the contact network, where clusters and hubs bend the
curve). Cases can be:

```
[3, 5, 9, ...]       counts per day (day 0 first)
{day: count}         missing days count 0
a node field         onset days, counted per day (e.g. onset, or
                     infected_at after spread(); negative = never)
nothing              infected_at from the last spread()
```

kind="incidence" (default): new cases per day; "prevalence": number
currently infected each day. model="SIR" (beta = transmission rate,
gamma = recovery rate per day) or "SEIR" (+ sigma = 1 / mean latent
period; cases counted when infected). population: N, by default the
number of nodes for a node field; for counts, estimated too (poorly
determined until the curve has turned). The fit starts at the first
case, with I0 (fitted) infected. Prints the parameters and
R0 = beta / gamma, plots observed vs fitted, and returns them
(.beta .gamma .sigma .R0 .I0 .N .rmse .fitted). Note the rates are
per day of a continuous model, not spread()'s chances per contact
per step. A few seconds for a few hundred days (SNAP's sir.cpp).

### `fitHollywood(edges=None)`

fitHollywood() estimates the Hollywood model's alpha and theta by
maximum likelihood (Crane 2018, eq. 9.13), treating the graph's edges
as a sequence of interactions: every edge counts once, parallel edges
included, a self-loop adds 2 to its node's degree, and only nodes with
an edge count. The likelihood depends only on the number of nodes, of
edges and of nodes of each degree. Returns a result with alpha, theta,
loglik, vertices, edges and exponent (1 + alpha, the implied power-law
degree exponent); fit.predictNew(m) gives the expected number of new
nodes in the next m edges. edges= fits only those edges, e.g.
fitHollywood(arrival <= 100).

### `fitNodesToLabels(seq=None, padding=4)`

fitNodesToLabels() puts each node's label inside it (labelpos =
"inside") and resizes the node to fit the label, as in a flowchart or a
Graphviz drawing; fitNodesToLabels(dept == 'dept3') does some nodes.
padding is the space around the text. Labels with line breaks
(`\n`) make taller nodes.

### `fitPowerLaw(field='degree', kmin=None, shift=0)`

fitPowerLaw(degree) fits a power law p(k) ~ k^-alpha to the values
of a numeric node field (or a list of numbers) from kmin up, by maximum likelihood (Newman,
Networks, eq. 10.9, with the -1/2 correction for whole numbers), not
by drawing a line through a log-log plot. With kmin left out it is
chosen as the value that makes the fitted distribution closest to the
data (the smallest Kolmogorov-Smirnov distance; Clauset, Shalizi and
Newman 2009). Returns {"alpha", "sigma" (its standard error), "kmin",
"n" (values in the tail), "ks"}. shift=a fits a power law in k + a
rather than k, as Price's model gives (p_k ~ (k + a)^-alpha); kmin and
the returned kmin stay in units of k. plotFrequency(degree, cumulative=true,
log=true, fit=true) draws the fit.

### `floatRange(a, b, inc)`

Like range() but for floats.

### `flowCentrality(chain, outcome=None, success=True, name='flow')`

flowCentrality(chain) stores in flow each node's share of the chains
(edges grouped by the edge field chain, e.g. possession) it takes part
in as passer or receiver (Duch, Waitzman & Amaral 2010), and returns
the field. outcome= an edge field counts only the chains in which some
edge's outcome matches success: true (default) means any true-ish
value, a list any of its values, anything else that value.

```
flowCentrality(possession)
flowCentrality(possession, outcome=shot)              # chains ending in a shot
flowCentrality(possession, outcome=result, success=["goal", "saved"])
```

name= another field.

### `focusLayout(node, group=None, shrink=10, length=50)`

focusLayout(node) puts node in the center and every other node on a
ring at its distance (in hops) from it, arranging each ring by stress
so the whole graph stays readable, not just a spanning tree (Brandes &
Pich 2011, graphlayouts' layout_with_focus). group= a node field keeps
each group in its own angular sector, shrink= degrees of gap between
sectors (10). length= the least pixels per hop; the rings are spread
further when needed so every ring has room for its nodes. Nodes not
connected to the focus stay where they are.

### `forbidLayout(margin=5)`

forbidLayout() removes node overlaps while keeping the layout's shape
(FORBID, Giovannangeli et al. 2022): it finds the smallest enlargement of
the layout from which a stress minimization can separate the nodes,
moving overlapping pairs just apart (margin between them) and keeping
the distances of the others. Nodes are treated as discs; fixed nodes
stay put. Compared with noverlapLayout(), neighborhoods and relative
positions change less.

### `generalizedCore(method='degree', mode='all', weight='weight', name='gcore')`

generalizedCore() gives each node its generalized core number
(Batagelj and Zaversnik 2002): the largest t such that the node is in
a group where every member scores at least t on the group's internal
ties. method: "degree" (the usual k-core), "sum" (sum of the weights of
ties inside: a weighted core) or "max" (strongest tie inside). mode:
"all", "in" or "out" (which ties count, for directed networks).
Stores the core number in gcore (name= another); showOnly(gcore >= t)
shows the t-core. coreness is the undirected degree version.

### `geoDistance(name='km', lat=None, lon=None)`

geoDistance() stores each edge's great-circle length in kilometres
(from its ends' latitude and longitude fields, as geoLayout finds them)
in the edge field `km` (or name=...). Use it as a cost:
shortestPath(source, target, weight=km) is the shortest route by
distance. Returns the field.

### `geoLayout(lat=None, lon=None, projection='mercator', map='auto', width=1000, land=None, borders=None, parallels=(29.5, 45.5), center=(-96.0, 37.5))`

geoLayout() places nodes by their latitude and longitude fields
(found by name: latitude/lat and longitude/lon/lng, or pass them:
geoLayout(lat, lon)) and draws a map underneath. projection:
"mercator" (default; shapes kept, high latitudes enlarged),
"equirectangular" (longitude and latitude as x and y) or "albers"
(equal-area conic; with parallels= and center=, US by default, which
suits the lower 48 states). map: "world" (land outlines), "usa" (the
states), None for no map, or "auto" (usa when every node is in the
US, else world). land= and borders= set the map's colors (default:
light or dark gray to suit the theme). The layout fits nodes into
`width` units across; nodes without coordinates are set in a row
below. Outlines: Natural Earth 1:110m, public domain.

### `getEdgeSchema()`

The edge fields.

### `getMessages()`

getMessages(): every message, in the order sent.

### `getNodeSchema()`

The node fields.

### `girth()`

girth(): the length of the shortest cycle (0 if there is none),
ignoring direction, self-loops and repeated edges; prints the cycle.
In a two-mode network it is even.

### `graphletAgreement(other)`

graphletAgreement("other") compares this graph with another open
graph (see graphNames()) by graphlet degree distribution agreement
(Przulj 2007): for each of the 15 orbits, how alike the two
distributions of "how many nodes touch the orbit k times" are (1 =
identical, 0 = nothing in common), then their arithmetic and geometric
means. Networks of the same kind (two protein networks, say) agree more
than a network and a random graph of the same size. An orbit no node
touches in either graph counts as agreeing fully. Returns {"arithmetic",
"geometric", "orbits": the 15 agreements}. Example:
graphletAgreement("main")

### `graphletOrbits()`

graphletOrbits() counts, for every node, how many times it touches
each of the 15 orbits of the connected shapes with 2 to 4 nodes
(Przulj 2004): orbit0 is the degree, orbit3 the triangles, orbit7 how
often it is the center of a 3-leaf star, orbit14 its 4-cliques, and so
on (help(graphletOrbits) lists them all). Shapes are induced (a square
is a square only without diagonals); direction, repeated edges and
self-loops are ignored. Stores orbit0 .. orbit14 on every node and
returns a table: each orbit, its shape, total count and how many
nodes touch it. Example: graphletOrbits(); (orbit13 > 100).color = red

### `graphletSimilar(node, count=10)`

graphletSimilar(v1) finds the nodes whose graphlet orbit counts
(their graphlet degree signature) are most like v1's, by Milenkovic and
Przulj's (2008) signature similarity: 1 means the same counts in every
orbit; orbits that other orbits don't already imply weigh more, and
counts are compared on a log scale so hubs aren't all alike. Stores
gdv_similarity on every node and returns the count most similar (not v1
itself). Nodes in the same position in the wiring tend to score high
even when far apart. Example: graphletSimilar(v1, count=5)

### `graphTests()`

graphTests() prints every test (simple, connected, acyclic, tree,
biconnected, triconnected, planar, outerplanar) as one yes/no table, with
the counts behind them; point at a count to see those nodes or edges.

### `groupAndSortBy(*d)`

Like groupBy, with the groups ordered by value.

### `groupBy(*d)`

groupBy(field) or groupBy(seq, field): groups of elements sharing a value.

### `groupEdges(by=None, count='count', **combine)`

groupEdges() turns the parallel edges between each pair of nodes
(same direction) into one edge; groupEdges(by=kind) keeps one per
pair and kind (by= a field or a list of them). Fields are combined
as you say, field="how": amount="sum", date="min" (earliest),
"mean", "max", "first", "last", "mode" (most common), "unique" (the
different values as text, e.g. "wire, cash"). weight is summed
unless you say otherwise; any other field keeps the first edge's
value. The edge field `count` (count= another name, or None) says
how many edges each stands for (grouping again adds them up).
Self-loops are grouped too. One undo step: undo() brings the
separate edges back. Returns the number of edges removed.

### `groupRepresentation(name, draw, prepare=None, legend=None, size=None, fill=True, shape=None)`

groupRepresentation("bars", draw) adds a way to draw collapsed
groups, for showGroupsAs("bars", ...). draw(group, **options) returns
marks made with Glyph.wedge, Glyph.rect, Glyph.line and Glyph.dot, in
the node's box (0 to 1 across and down); group.members, group.edges
(the links among them) and group.count(field) describe it. Optional:
prepare(groups, **options) returns the options to draw every group
with; legend(**options) the legend's [(label, color), ...]; size(n)
the node's side for n members; fill=false draws on the canvas color;
shape= a node style (2 is a circle).

### `groupRepresentations()`

The ways collapsed groups can be drawn (showGroupsAs).

### `groupStats(field, count=12, show=True)`

groupStats(louvain_class) profiles each group of nodes sharing a
value of a field: size, internal edges, density (the share of its
node pairs that are linked; parallel edges count once), boundary edges (to the rest), conductance (boundary
/ all edges touching the group: low = well separated), and the
group's most connected member. Prints the largest `count` groups and
returns a row per group, largest first; a dense, isolated group of
entities that should be unrelated is a classic red flag.

### `harden(swaps=1000, seed=0, show=True)`

harden() rewires the network to survive attacks on its hubs better,
keeping every node's degree (Schneider et al. 2011): it picks two
edges a-b and c-d at random, tries a-d and c-b instead, and keeps
the swap if the robustness R against a degree attack goes up. Tries
`swaps` swaps; the result tends toward an "onion": hubs linked to
each other, rings of lower degree around them. Prints R before and
after and returns {"before", "after", "accepted"}. Changes the
graph's edges (undo() takes it back); swapped edges lose their field
values. Direction is ignored.

### `harmonicScores(positive, negative, weight='weight', name='hscore')`

harmonicScores(positive, negative) learns from a few labeled nodes
(Zhu, Ghahramani and Lafferty 2003): the positive nodes are held at 1,
the negative ones at 0, and every other node gets the weighted average
of its neighbors. A node's score is the chance that a random walk from
it reaches a positive node before a negative one, so it says how far
each node leans to each side; e.g. seed words "good" and "bad" in a
word network give every other word a sentiment. Directions are
ignored; weight= names the edge weights. Nodes in parts of the graph
with no seed get no score (None). Stored in hscore (name=...);
returns the field.

### `help(obj=None, console=False)`

help() opens the help browser (searchable commands and examples; also
F1 or Cmd/Ctrl+K for the command palette); help(command) shows that
command's documentation in it. console=true also prints it here.
Outside the app (a Python kernel), it's printed.

### `hideDisconnected()`

Hide nodes with no edges other than self loops.

### `highest(field, count=10, seq=None)`

highest(degree) is the 10 nodes (or edges) with the largest degree,
largest first; highest(degree, 5), or highest(degree, 5, seq) within a
set. Elements without a value are left out.

### `hopPlot(samples=None, show=True)`

hopPlot() plots, for each number of hops h, the share of (node,
node) pairs that are within h hops of each other (each node counts
itself at h = 0, as in SNAP), from a breadth-first search from every
node, or from `samples` random nodes (by default 1000 when there are
over 2000 nodes). The curve flattens at the share of pairs that are
connected at all; the effective diameter (printed) is where it reaches
90% of that. Direction is ignored. Returns [(h, share), ...].

### `immediateImpact(nodes, trials=20, seed=0, perNode=False)`

immediateImpact(nodes) measures the whole network with and without
the given nodes (ORA's immediate impact: what is lost if they leave),
on a copy; the graph is not changed. Measures: nodes, edges, density,
components, largest share (of the nodes left), average distance
(between connected pairs), diameter, clustering, and Freeman's
degree and betweenness centralization. Direction is ignored.

```
immediateImpact([v1])
immediateImpact(dept == "IT")
immediateImpact(3, trials=50)      # 3 random nodes, averaged over 50 draws
```

A number removes that many random nodes `trials` times (seed=) and
gives the mean after and its spread (sd), to compare a chosen set
with chance. perNode=true also stores, per remaining node, the change
in degree and betweenness in impact_degree and impact_betweenness.
Returns a table: measure, before, after, change.

### `imputeTies(missing=None, respondent='respondent', method='reconstruct', covariates=None, imputations=1, seed=0, name='imputed')`

imputeTies() fills in the outgoing ties of non-respondents in a
directed network: people who were named by others but never filled in
the survey themselves. Leaving their ties out makes them look like
isolates who name nobody; imputing guesses them.

The non-respondents are missing= (a list of nodes) or, by default, the
nodes whose `respondent` field is false (respondent= another node
field). Any outgoing ties they already have are left alone and not
used. method= "reconstruct" (default) adds i -> j wherever j named i,
on the idea that ties are mostly mutual; ties between two
non-respondents are drawn at the observed density. "preferential"
draws ties to popular people: j is picked with chance proportional to
its in-degree + 1, about as many ties per person as the respondents
report. "model" fits a logistic model on the dyads that were observed,
tie ~ reciprocity + log(1 + target's in-degree) (+ covariates= node
fields: same value for text, absolute difference for numbers), prints
its coefficients and draws ties by its probabilities (Huisman 2009;
Krause, Huisman and Snijders 2018).

New edges get the edge field `imputed` (name= another) set to 1;
observed ones have 0, so colorize(imputed) shows them and
remove(imputed > 0) takes them out. imputations=5 draws five times and
keeps the ties drawn in at least half of them, with `imputed` the
share of draws that had the tie. seed= fixes the draws. Returns the
new edges; one undo step.
Example: imputeTies(method="model", covariates=[dept])

### `inferNetwork(time, model='netinf', edges=None, alpha=1.0, delay='exponential', horizon=None, name='inferred')`

inferNetwork(cascades) guesses who infected whom (or who copied
whom) from nothing but when each node was infected, in many
cascades (outbreaks, rumors, adoptions, citations of one idea). It
opens a new tab, `name` ("inferred"), with the current graph's nodes
(and any new names in the data) and the inferred directed edges, from
likely infector to infected, with `weight` (see below) and `rank`
(1 = strongest). Cascades can be:

```
a node field             one cascade: infected_at from spread()
                         (missing or negative = never infected)
[field1, field2, ...]    one cascade per field
[{v1: 0, v7: 2.5}, ...]  one dict of node (or name) -> time per cascade
[(c, node, time), ...]   events; c names the cascade
"events.csv"             rows cascade,node,time (or node,time: one cascade)
```

A node can be in many cascades; only the earliest time in each counts.
Models:

```
"netinf"   (default) NetInf (Gomez-Rodriguez, Leskovec & Krause
           2010): greedily adds the edges that best explain every
           cascade as a tree, each infection blamed on its likeliest
           earlier infector. edges= how many (default: as many as
           nodes seen in the cascades). weight = the edge's gain in
           log-likelihood when it was added
"netrate"  NetRate (Gomez-Rodriguez, Balduzzi & Schoelkopf 2011):
           a transmission rate for every pair, the convex maximum
           likelihood that also uses who was NOT infected (until the
           cascade's last infection, or its first + horizon: give
           the observation window when you know it, it helps).
           weight = the rate (expected transmissions per unit of
           time); keeps the edges= highest rates (same default)
```

delay: how long transmission takes, "exponential" (default; alpha is
the rate, 1 / the mean delay), "powerlaw" (alpha > 1 the exponent) or
"rayleigh". Only infections strictly later than the infector count.
If the graph you came from has edges, says how many inferred edges
it contains (precision) and how many of its edges were found (recall).
A few hundred nodes and cascades take seconds.

### `influenceMax(k, model='cascade', beta=0.1, weight=None, samples=20000, seed=0, name='influencer')`

influenceMax(5) picks the 5 seed nodes that together reach the most
nodes, on average, when something spreads from them (Kempe, Kleinberg
and Tardos 2003): who to give free samples, or whom to brief first.
model="cascade" (independent cascade, as spread(model="cascade")):
each newly reached node gets one chance, beta, to pass it to each
neighbor (weight=field: 1 - (1 - beta)**w for an edge of weight w).
model="linear" (linear threshold): each node has a random threshold
and is reached when the reached share of its neighbors (by weight)
passes it. Picks are greedy, each adding the most expected reach,
which is within 63% of the best possible set; reach is estimated from
`samples` reverse-reachable sets (Borgs et al. 2014): random nodes and
everyone who could have reached each. Directed edges are followed in
their direction. Stores `influence` (a node's own expected reach,
itself included) and `name` (1 for the first pick, 2 for the next;
0 for the rest), prints the expected reach as seeds are added
(estimated again on fresh samples, since the picks look best on the
samples they were chosen with), and returns the seeds in the order
chosen.

### `installExtension(filename, confirm=False)`

installExtension("brokerage.gy") shows what an extension would add (its
commands, any GUESS commands it takes over, its code) and a link that
installs it; installExtension("brokerage.gy", confirm=true) installs it
at once. Installed extensions load every time GUESS starts (in the browser
they're kept by this browser; in the desktop app in ~/.guess/extensions).

A file is an extension only if it starts with a docstring holding the
lines `extension: <name>` and `version: <number>` (also, optionally,
`guess: >=2.0` and `requires: <packages>`). In it, @command makes a
function a command, @command(replaces="name") takes over GUESS's command
of that name, and export(value) makes a value visible in the console;
everything else stays inside the extension. Installing a newer version
replaces the old one. See extensions(), disableExtension(), removeExtension().

### `internalLinks(field, side, name='internal')`

internalLinks(kind, side) marks the links that the projection onto
`side` doesn't need (Allali, Magnien and Latapy 2013): removing an
internal link leaves project(kind, side) unchanged, because every pair
it joins also shares another partner. Sets the edge field internal
(true/false; name= another) and each side node's internal_degree,
prints how many links are internal and how many absent links are
internal pairs (adding one wouldn't change the projection either), and
returns the internal links.

### `isAcyclic()`

isAcyclic() is True when there is no cycle. With directed edges it
follows only the directed edges (no directed cycle: a DAG; undirected
edges are ignored, as in feedbackEdges()); with only undirected edges it
means a forest (no cycle, self-loop or parallel edge).

### `isBiconnected()`

isBiconnected() is True when the graph is connected and stays connected
after removing any one node (no cutNodes(); direction ignored). A single
edge counts; a lone node does not.

### `isBipartite()`

isBipartite() is true when the nodes can be split in two so that every
edge joins the two sides (no cycle of odd length), ignoring direction
and self-loops. When false it prints an odd cycle (oddCycle() returns it).

### `isConnected()`

isConnected() is True when every node can reach every other, ignoring
direction (weakly connected). An empty graph is not connected.

### `islands(weight='weight', smallest=2, largest=None, name='island')`

islands(weight) finds the islands of a valued network (Zaversnik and
Batagelj 2004), Pajek's way to find the cohesive parts of a big weighted
network: an island is a connected group whose internal ties (a spanning
tree of them) are all stronger than any tie leaving it. With an edge
field they are line islands; with a node field, vertex islands (every
member's value above that of any neighbor outside). Islands nest; this
keeps the largest ones with between `smallest` and `largest` members
(default: up to a third of the nodes), so each node is in at most one.
Stores island (0 = the largest, -1 = in none) and returns the islands.

### `isOuterplanar()`

isOuterplanar() is True when the graph can be drawn with no crossings
and every node on the outer face, e.g. with all nodes on a circle and
edges inside it: a cycle is, K4 is not.

### `isPlanar()`

isPlanar() is True when the graph can be drawn in the plane with no
edges crossing (direction, self-loops and parallel edges ignored). Uses
the Left-Right planarity test; K5 and K3,3 are not planar.

### `isSimple()`

isSimple() is True when the graph has no self-loops and no parallel
edges (two edges joining the same pair; a -> b with b -> a is fine).

### `isTree()`

isTree() is True when the graph, ignoring direction, is connected with
one edge fewer than nodes (so no cycles).

### `isTriconnected()`

isTriconnected() is True when the graph has at least 4 nodes and stays
connected after removing any two (direction ignored): K4 is, a cycle is
not. Tries removing each node in turn, so time grows with nodes times
edges; fine for thousands of nodes.

### `joinCounts(field, permutations=1000, seed=0)`

joinCounts(field) counts the ties between each pair of values of a
node field (join counts, Cliff and Ord 1981) next to the count
expected if the values were spread at random over the nodes, their
ratio (above 1: more ties than chance) and a p-value from shuffling
the values among the nodes. It is mixingMatrix(field) with expected
counts. Direction counts when the ties are directed. Returns the
table.

### `katzCentrality(alpha=None, beta=1.0, name='katz')`

katzCentrality(alpha, beta) gives each node x = alpha A x + beta: the
importance its in-neighbors pass on (scaled by alpha) plus a free amount
beta, so even nodes no one points to count. alpha must be below 1/kappa1
(the largest eigenvalue of A; returned along with the field) for the
sum to converge; small alpha ranks nodes almost by degree, alpha near
1/kappa1 almost like eigenvector centrality. With alpha left out it is
0.85/kappa1. Edges follow their direction (undirected ones both ways).
Stores the values in the field katz (name= another) and returns it,
with .alpha (the alpha used) and .limit (1/kappa1).

### `kCloseness(k=2, mode='out', name='kcloseness')`

kCloseness(k) is closeness counting only the nodes within k steps
(radius-limited closeness): with r of the n - 1 other nodes within k
steps at total distance s, it is (r / (n - 1)) x (r / s), so a node
close to many nodes nearby scores high, and the graph beyond k steps
does not matter. mode="out" follows directed edges forwards, "in"
backwards, "both" either way (as reachCentrality).

```
kCloseness(2)
highest(kcloseness, 5)
```

Stored in kcloseness (name= another) and returned.

### `kComponents(k=2, name='kcomponent_class')`

kComponents(k) finds the k-components: the largest groups of nodes in
which every pair is joined by at least k node-independent paths (k = 1:
components; 2: bicomponents; 3: tricomponents). Unlike k-cores they need
the paths, not just the degrees. Returns them as groups, largest first,
and stores each node's in the field kcomponent_class (name= another;
-1 for none). A node can belong to more than one, e.g. a cut node
shared by two bicomponents: the field holds the largest. Direction is
ignored. Exact for k <= 2; for k >= 3 uses networkx's k_components
(Moody and White), which can be slow on big graphs.

### `keepStrongest(k=3, weight='weight')`

keepStrongest(k) removes every edge that is not among the k strongest
(by weight) of at least one of its two nodes, Pajek's "all lines except
k highest per vertex": a quick backbone for dense similarity networks.
Ties at the k-th weight are kept. undo() brings the edges back.

### `keyEntities(count=5, compare=None, agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

keyEntities() is ORA's Key Entities report for a meta-network (see
metaNetwork): for each class, the top `count` nodes by the measures
that matter for it -

```
agents      degree, betweenness, eigenvector (agent ties), cognitive
            demand, workload, knowledge/resource/task exclusivity
knowledge, resources   share of agents holding it, share of tasks
            needing it, sole holder (1 if one agent has it),
            shortfall (share of tasks needing it whose agents lack it)
tasks       share of agents on it, knowledge and resource needs,
            precedence ties
other classes   degree
```

A value more than 1 sd above its class's mean is marked "+".
compare= a saved state (saveState) recomputes everything there and
adds the value then and the change. Returns
{class: {measure: [{"node", "value", "high", "before", "change"}]}}.

### `keyPlayers(k, goal='reach', name='key')`

keyPlayers(5) picks a set of k nodes that together matter most
(Borgatti's key player problem, 2006), greedily one at a time as SNAP's
MaxCPGreedyBetter does: each pick is the node that improves the set's
score most. goal="reach" (default): reach the most nodes in one step
(the set plus its neighbors: group degree, e.g. who to tell so news
spreads). goal="fragment": break the network apart the most when the
set is removed, scored by the share of the remaining node pairs that
can no longer reach each other (Borgatti's F; 1 = all cut off). goal=
"closeness": be close to everyone, scored by the average of
1/distance from the set to each other node (0 if unreachable), and
reports the average distance. Marks the set in the field key (name=
another) and returns its nodes in the order chosen. Direction is
ignored. reach and fragment handle tens of thousands of nodes (fragment
recomputes the cut points for each pick: about k x a second per
100,000 edges); closeness needs a full distance table and stops at
5,000 nodes.

### `kronFit(size=2, iterations=50, samples=20, warmup=None, seed=0)`

kronFit() fits a stochastic Kronecker graph to the graph (KronFit,
Leskovec et al. 2010): a small size x size initiator matrix whose
k-th Kronecker power gives every pair of the size^k nodes its
probability of an edge (the graph is padded with isolated nodes up
to the next power of size, as SNAP does). The fit climbs the
log-likelihood by gradient steps, averaging over ways of matching the
graph's nodes to the model's (sampled by Metropolis node swaps);
samples= batches of swaps averaged per step, warmup= batches before
each (default: about 10 tries per node).
A cell 0 near 1 with small others means a core-periphery hierarchy.
Returns the fit (fit.initiator, fit.loglik) and shows the graph
against one generated from it; makeKronecker(fit) generates more.
Undirected edges count both ways. Ported from SNAP (BSD, Leskovec).

### `ksTest(field, other, nodes=None)`

ksTest(degree, other) asks whether a node field has the same
distribution in two samples, by the two-sample Kolmogorov-Smirnov
test: D is the largest gap between their cumulative distributions,
p (asymptotic) how often two samples from one distribution differ that
much. other: the name of another graph of the session (same field
there; degree, indegree and outdegree are counted from its edges), a
set of nodes, or a list of numbers. nodes= limits the first sample to
some nodes, so two groups can be compared:

```
ksTest(degree, "other graph")
ksTest(degree, dept == "B", nodes=dept == "A")
ksTest([1, 2, 3, 4], [2, 3, 4, 5])
```

Returns {"D", "p", "n1", "n2"}.

### `labelCluster(nodes, value, field='cluster', relabel=True)`

labelCluster(nodes, value, field="cluster") puts `value` in `field` for
each of the nodes (a set, or a list of node names), making the field if
needed: INTEGER for a number, VARCHAR for text; nodes not labeled hold
None. relabel=False leaves nodes that already have a value alone. The
Cluster tool writes one of these per selection. Returns the nodes labeled.

### `labelSizeBy(field, smallest=0.8, largest=2.0, transform='linear')`

labelSizeBy(field, 0.8, 2) scales labels (of nodes, or of edges for an
edge field) in proportion to a numeric field: 1 is the normal size. Sets
the labelsize field; transform as in resize ("linear", "log", "sqrt", "rank").

### `lastClick()`

lastClick() is where the display was last clicked, as (x, y) in graph
coordinates, or None before the first click.

### `latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0)`

latentSpace() fits Hoff, Raftery and Handcock's latent space model:
every node gets a position in an unseen "social space", and the chance
of a tie falls with distance, logit P(tie) = alpha - |z_i - z_j|.
Positions are stored in latent0, latent1 (one field per dimension) and
the nodes are moved there (layout=false leaves them). Prints alpha,
the log-likelihood, AIC/BIC and the AUC (how well the fitted
probabilities separate ties from non-ties), and the absent ties the
model finds most likely.

covariates=[office, seniority] adds a term per node field: for text,
1 when the two share a value ("same.office"); for numbers, the
absolute difference ("absdiff.seniority"). Their beta says how much
the field matters beyond position. groups=3 then clusters the positions
into 3 Gaussian groups, stored in latent_group (a two-stage stand-in
for Handcock et al.'s clustered model). Positions are identified only
up to rotation, reflection and shift; they are centred at 0.
Example: r = latentSpace(covariates=[gender], groups=2)

### `layoutStats()`

layoutStats() measures how readable the current drawing is (visible
nodes and edges; edges as straight lines between node centers, except
crossings, which follow edges as drawn: curved or routed through bends):

```
crossings          pairs of edges that cross (lower is better)
crossingAngle      mean angle at which edges cross, in degrees; 70-90 reads
                   well (higher)
overlaps           pairs of nodes that overlap (lower)
nodeEdgeOverlaps   edges passing through a node that isn't one of their ends (lower)
stress             how far distances on screen are from the number of
                   hops between nodes, at the best scale (lower)
neighborhoodPreservation  how many of each node's neighbors are the
                   nodes drawn nearest to it, 0-1 (higher)
nodeSpreadCV       how unevenly nodes are spread: the spread of each node's
                   distance to its nearest neighbor, std / mean (lower)
edgeLength         mean edge length as a share of the drawing's diagonal (lower)
edgeLengthCV       spread of edge lengths: standard deviation / mean (lower)
angularResolution  how evenly each node's edges spread around it, 0-1 (higher)
aspectRatio        the drawing's short side / long side, 0-1 (higher)
edgeOrthogonality  how close edges are to horizontal or vertical, 0-1 (higher;
                   not scored by bestLayout unless weighted)
flow               share of directed edges pointing the same way: down, up,
                   left or right (higher; only when there are directed edges)
labelClutter       visible node labels sitting on another node, an edge or
                   another label, so hard to read (lower; only when labels
                   show; "outside" labels take their clearest side)
```

bestLayout() uses these to compare layouts, and adds displacement (how
much each layout changed the shape you started from) and time.

### `lesion(nodes, measure='communicability', weight='weight', length=None, name='lesion_effect')`

lesion(nodes) asks what losing some nodes would do to communication
between the rest (Grayson et al. 2016, where removing a monkey's
amygdala in silico predicted the change in its brain activity): it
computes a communication matrix with and without them, prints the
overall change, and stores in the node field lesion_effect each
surviving node's change in its mean communication with the others
(as a share: -0.2 = 20% less; name= another). measure= as in
communication; for lengths and times the sign is flipped, so
negative always means worse. The graph isn't changed. Returns the
matrix of changes.

### `loadExtension(filename)`

loadExtension("draft.gy") loads an extension for this session only,
without installing it: for trying one out while writing it (run it again
after each edit).

### `localCommunity(seeds, alpha=0.15, motif=None, name='local')`

localCommunity(v1) finds the best-separated group of nodes around one
or more seed nodes (a node, a list or a set): a random walk that keeps
jumping back to the seeds (approximate personalized PageRank,
Andersen, Chung & Lang 2006) ranks the nearby nodes, then the group
is grown one node at a time in that order and the size with the lowest
conductance (edges leaving the group / edges touching it; low = well
separated) is kept, as in Leskovec et al.'s network community
profile (2009). alpha is the chance of jumping back at each step:
larger keeps the community smaller and tighter. motif="triangle"
weights each edge by the triangles it is in and minimizes triangle
conductance instead (MAPPR, Yin, Benson, Leskovec & Gleich 2017), so
the group cuts as few triangles as possible; the seeds must then be in
a triangle. Marks the members in the field local (name= another),
charts conductance against group size, and returns the members.
Direction is ignored. Seeds in different parts of the network give
one combined group.

### `lombardiEdges(iterations=300, maxAngle=70, live=None)`

lombardiEdges() turns the edges into circular arcs, without moving
any node, so that each node's edges leave it as evenly spread as
possible (a "near-Lombardi" drawing, after the artist Mark Lombardi;
Chernobelskiy et al., GD 2011). Each edge's bend is the angle, in
degrees, at which it leaves its ends, stored in its `arc` field (0 =
straight; at most `maxAngle`). Returns lombardiness() before and after.
straightenEdges() undoes it. live=true also keeps it so: dragging a
node refits the arcs of its edges as it moves; live=false stops that
(the arcs stay).

### `lombardiLayout(iterations=400, seed=0)`

lombardiLayout() makes a Lombardi-style drawing: circular-arc edges,
with each node's edges leaving it at (nearly) equal angles. It is the
tangent-based spring embedder of Chernobelskiy et al. (GD 2011):
attraction (d - k)/d along edges and repulsion k^2/d^3 between all
pairs place the nodes, while a tangential force turns each edge's
chord so that the angles both ends want for it agree, and each
node's fan of edge tangents turns to fit; edges then get the arc
that matches (stored in `arc`, as by lombardiEdges). Returns
lombardiness() of the straight-line drawing it starts from and of
the result. Best for small and medium graphs (up to a few hundred
nodes).

### `lombardiness()`

lombardiness() scores how close the drawing is to a Lombardi drawing,
0-100: 100 when every node's edges leave it at equal angles (as
measured by their tangents, so arcs count; see lombardiEdges). Nodes
with one edge are always perfect (Chernobelskiy et al., GD 2011).

### `louvainLevels(resolution=1.0, seed=0)`

louvainLevels() runs Louvain and keeps every level it passes
through: louvain_level1 is the coarsest communities, then finer ones,
each inside one of the level above. It returns the fields from coarse
to fine, so zoomGroups(louvainLevels()) opens communities into
smaller ones as you zoom in.

### `lowest(field, count=10, seq=None)`

lowest(degree, 5): the 5 with the smallest degree, smallest first
(see highest).

### `magFit(attributes=4, iterations=20, estep=3, seed=0)`

magFit(attributes=4) fits a Multiplicative Attribute Graph model (Kim
& Leskovec 2012): every node has `attributes` hidden yes/no
attributes, attribute l being 1 with probability mu_l, and a node
links to another with probability the product over attributes of
theta_l[its value][the other's value], so each attribute can make
like link to like (large diagonal) or form a core and periphery.
Fitted by variational EM in the spirit of SNAP's MagFit (a simpler
mean-field version; see the manual). Returns the fit (fit.mu,
fit.thetas, fit.loglik, a lower bound on the log-likelihood) and
shows the graph against one generated from it; makeMAG(fit)
generates more. Undirected edges count both ways.

### `makeBlockModel(sizes, p_in, p_out=None, seed=0, layout=True)`

makeBlockModel([30, 30, 40], 0.3, 0.02) makes a stochastic block model:
nodes in groups of the given sizes, each pair inside a group joined with
probability p_in and each pair in different groups with p_out, so the
network has community structure (Newman, Networks, section 12.11.6).
p_in can instead be a matrix of probabilities between groups. The node
field `block` gives each node's group (0, 1, ...).

### `makeCompleteTree(depth=3, children=2)`

makeCompleteTree(3, 2) makes a complete (balanced) tree: a root
with `children` children, each with `children` of its own, down to
`depth` levels below the root; makeCompleteTree(3, 2) has 15 nodes.
Nodes are nd0 (the root), nd1, ... level by level; drawn with treeLayout.

### `makeConfigurationModel(degrees, simple=False, seed=0, layout=True)`

makeConfigurationModel([3, 2, 2, 1, ...]) replaces the graph with a
random network with exactly those degrees: each node gets that many
"stubs" (half-edges) and the stubs are paired up uniformly at random
(Newman, Networks, section 12.1). Some pairs make self-loops or join
nodes already joined; simple=true deletes those afterward (so some
degrees come out lower). degrees can be a node field of the current
graph, e.g. makeConfigurationModel(degree), which randomizes a network
keeping its degrees. The node field `stubs` keeps each node's intended
degree. The degrees must add up to an even number. Returns the counts of
self-loops and repeated edges. layout=false skips the force-directed
layout (for when you lay it out yourself). (GUESS's degree field counts a self-loop
once; in the book's convention it adds 2 to the degree, which is what
`stubs` holds.)

### `makeCopyingModel(n, c=3, copy=0.5, seed=0, layout=True)`

makeCopyingModel(n, c, copy) grows a directed network by node copying
(Newman, Networks, section 13.5, after Kleinberg et al.): each new node
picks an existing node at random and goes through its c out-links; each
one is copied with probability `copy`, otherwise replaced by a link to
a node chosen uniformly at random. Without any preference this gives a
power-law in-degree distribution with exponent 1 + 1/copy (it is Price's
model with a = c(1 - copy)/copy). Starts from c + 1 nodes each linking
to all the others. Fields: `born` (arrival step, on nodes and edges)
and `copied` (the index of the node copied, -1 for the first nodes).

### `makeExpectedDegree(weights, seed=0, layout=True)`

makeExpectedDegree([5.5, 3, 1.2, ...]) replaces the graph with a random
network in which each pair i, j is joined independently with
probability w_i w_j / sum(w) (at most 1), so node i's expected degree is
about w_i: the Chung-Lu model, the configuration model's cousin with
independent edges (Newman, Networks, section 12.1.2). weights can be a
node field of the current graph. No self-loops or repeated edges. The
node field `expected` keeps w. layout=false skips the layout.

### `makeForestFire(n, forward=0.37, backward=0.32, seed=0, directed=True, layout=True)`

makeForestFire(n) grows a network by the forest fire model
(Leskovec, Kleinberg & Faloutsos 2005; ported from SNAP): each new node
picks a random existing node as its ambassador and links to it, then
"burns" outwards: from every node reached it follows a random number of
that node's out-links (geometric, mean forward / (1 - forward)) and
in-links (mean backward / (1 - backward)) to nodes not yet reached,
and links to every node the fire reaches. Like real networks it gets
heavy-tailed degrees, communities and densification (edges grow faster
than nodes, so the mean degree rises) with a shrinking diameter.
forward=0.37, backward=0.32 are the paper's values; higher values give
much denser graphs. Edges point from the new node to the old one
(directed=false makes them undirected). The field `born` gives every
node's and edge's arrival step, so revealUpTo(step) replays the growth.

### `makeFromBibTeX(filename, mode='coauthor')`

makeFromBibTeX("refs.bib") builds a co-authorship network from a
BibTeX file: a node per author, linked when they wrote a paper
together; the edge weight is the number of papers they share. Nodes
get `papers` (how many papers) and `first_year` and `last_year` (from
the entries' years). "Last, First" and "First Last" are the same
person, and LaTeX accents ({\"u}, \'e) are turned into letters, so
Müller, M{\"u}ller and M\"uller match. mode="papers" makes a two-mode
network instead: papers and authors, each paper linked to its authors,
with `kind` ("paper" or "author"), ready for bipartiteLayout(kind) or
project(kind, "author"); papers get `title`, `year` and `type`
(article, inproceedings, ...). @string abbreviations are applied;
@comment and @preamble are ignored.

### `makeFromCalls(target)`

makeFromCalls("package.module") builds a call graph of a module (a
module name or a .py file): a node per function and method, an edge
from each to the functions it calls. Calls are matched by name
(f(), self.f(), cls.f(), Class.f()), so it's an approximation: calls
through variables, other modules or dynamic dispatch are missed.
Nodes get `function` (Class.name or name), `cls`, `lines`, `params`
and `public` (no leading underscore); edges get `weight`, the number
of call sites.

### `makeFromCoexpression(filename, power=None, minSize=20, mergeCut=0.25, signed=False, count=5, id=None, columns=None)`

makeFromCoexpression("expression.csv") finds co-expression modules
as WGCNA does (Zhang & Horvath 2005): one row per gene (the first
column or id= names it), one numeric column per sample. Genes are
correlated across samples and the correlations raised to a power
that makes connectivity roughly scale-free (power=None picks the
smallest of 1-10, 12, ..., 20 whose fit R^2 reaches 0.8; signed=true
keeps only positive co-expression). Topological overlap (how many
strong partners two genes share) is clustered by average linkage
and the tree cut top-down while both halves keep at least minSize
genes; modules whose eigengenes (first principal component)
correlate above 1 - mergeCut are merged. Nodes get `module` (0 =
largest; -1 = in no module, WGCNA's grey) and `kME` (correlation
with their module's eigengene: hubs are near 1); each gene is linked
to its `count` highest-overlap partners (weight = overlap).
eigengenes() then relates modules to sample traits. Up to 3000
genes: keep the most variable ones. Returns the modules.

### `makeFromCSV(filename, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True, id=None)`

makeFromCSV("edges.csv") replaces the graph with a spreadsheet table as
Gephi reads it: an edge table (Source, Target[, Type, Weight, Label, ...]),
an adjacency matrix or an adjacency list. makeFromCSV("edges.csv",
"nodes.csv") also reads a node table (Id[, Label, ...]). Opening just a node
table adds its columns to the current graph's nodes (matched by Id).
Other columns become fields. Edges are undirected by default (directed=false)
unless a Type column says otherwise; directed=true makes edges without a
Type directed.

As in Cytoscape, any columns can hold the edges: source= and target=
name them (by header, or number from 0), interaction= the type of
interaction (stored in the edge field `interaction`) and weight= the
weight: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b",
interaction="type"). header=false reads a table without a header row
(columns col1, col2, …; source=0, target=1 pick them).
A node table needs an Id column, or id= names the column that holds
the nodes' names (makeFromCSV("sites.csv", id="Site") adds a site
table to a network already open, matching "Tri-R Pueblo" to the node
Tri_R_Pueblo too). A name column becomes the label when there is no
Label column.

### `makeFromDL(filename)`

Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1).

### `makeFromDOT(filename)`

Replace the current graph with a Graphviz DOT file (.dot, .gv): node
and edge statements, subgraphs (cluster_* members get a `cluster` field),
default attributes; pos, color/fillcolor, label, width/height, shape,
penwidth and weight map to GUESS, other attributes become fields.

### `makeFromFolder(path='.', bundled=False)`

makeFromFolder() draws the current folder as a tree: a node per
file and folder, each linked from the folder that holds it. In the
browser the current folder holds the files you uploaded (File →
Files…); bundled=true also shows the datasets that come with GUESS.
Nodes get `kind` ("file" or "folder"), `ext` (".csv", ...) and `size`
in bytes (a folder's is the total of everything in it). Stops after
5,000 entries; symbolic links are not followed.

### `makeFromGDF(filename)`

Replace the current graph with the contents of a GDF file.

### `makeFromGenealogy(table, person='person', father='father', mother='mother', spouse=None, label=None)`

makeFromGenealogy("people.csv") builds a P-graph (White and Jorion):
a node for each couple, and an edge for each person, from their
parents' couple to their own (a single person when no spouse is
known). The table has a row per person (or per person and spouse)
with columns person, father and mother; spouse= and label= name
optional columns. table may also be a list of dicts, such as the rows
sparql() returns. Cycles in a P-graph are marriages between relatives
or children of the same ancestors through two lines: the largest
bicomponent, its "kinship core", is in node field core, and the
printout gives the share of couples in it (structural endogamy).

### `makeFromGephi(filename)`

makeFromGephi("project.gephi") replaces the current graph with the
graph in a Gephi project: nodes and edges, their columns as fields,
positions, colors and sizes, edge weights, edge types (the edge field
`relation`) and time intervals (as ranges, see showTime). Columns that
change over time become text ("3 [1920, 1925]; 5 [1925, 1930]").

### `makeFromGEXF(filename)`

Replace the current graph with a GEXF file (Gephi's format): attributes,
colors, positions, sizes, edge weights and thickness.

### `makeFromGloBI(taxa, interaction='eats', limit=500, server='https://api.globalbioticinteractions.org')`

makeFromGloBI(["Vulpes vulpes", "Lynx lynx"]) opens observed species
interactions from the Global Biotic Interactions database (GloBI):
for each taxon, what it `interaction`s (eats, preysOn, pollinates,
parasiteOf, visitsFlowersOf, ...), up to `limit` records each.
Feeding links run from food to eater, other kinds from the taxon to
its partner. Edges get `weight` (records) and `interaction`; nodes
`taxon` (the full name) and `query` (true for the taxa you asked
for). GloBI aggregates many studies with their own licenses: cite
GloBI and the sources you use.

### `makeFromGML(filename)`

Replace the current graph with a GML file (Graph Modeling Language, as
written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
fill color, size and shape, and every other attribute as a field). For
compatibility with GUESS 2006, a GraphML (XML) file works too.

### `makeFromGraphML(filename)`

Replace the current graph with a GraphML file.

### `makeFromImports(target, external=False, tests=False, level=None)`

makeFromImports("networkx") builds the import graph of a Python
package (an installed package's name, or a folder or file of
source): a node per module, an edge from each module to each module
of the package it imports (importer -> imported). Nodes get `module`
(the dotted name), `package` (its parent package), `depth`, `lines`,
`functions` and `classes`; edges get `weight` (import statements) and
`toplevel` (false when every import between the two happens inside a
function: a deferred import, often used to dodge an import cycle).
external=true also adds the outside packages imported (`external`
true). level=k merges modules below depth k into their parent (e.g.
level=2 gives one node per subpackage). Test modules are skipped
unless tests=true. The code is parsed, never run.

### `makeFromMap(region='usa')`

makeFromMap("usa") makes the network of the lower 48 US states, an
edge wherever two share a border (touching at a single point, like
the Four Corners, doesn't count); makeFromMap("world") does the same
for countries.
Nodes get `abbrev`, `latitude`, `longitude` (and `continent` for
countries) and are placed on a map. Such networks are planar (when
each region is one piece of land), which is why four colors always
suffice to color a map. Data: Natural Earth 1:50m, public domain.

### `makeFromMatrix(filename, directed=None, threshold=0)`

makeFromMatrix("matrix.csv") reads a square table of numbers (comma,
tab or space separated) as an adjacency matrix: the number in row i,
column j is the weight of the edge from node i to node j. A first row
and/or first column of names labels the nodes (otherwise n1, n2, ...).
Cells not above threshold (0) make no edge; the diagonal is ignored.
A symmetric matrix gives undirected edges unless directed=true.
(makeFromCSV also reads a matrix whose top-left cell is empty and
whose first row and column hold the names.)

### `makeFromMermaid(filename, layout=True)`

makeFromMermaid("chart.mmd") replaces the current graph with a Mermaid
flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
and class colors. Mermaid has no positions, so the chart is laid out in
layers in its own direction (layout=false scatters the nodes instead).

### `makeFromPajek(filename, network=None)`

makeFromPajek("file.net") replaces the current graph with a Pajek
network; nodes are named pajek1, pajek2, ... with the file's labels.
Arcs are directed, edges undirected, line values become `weight`.
Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
first 10 vertices, 2 for the rest), ready for project(kind, 1); time
intervals like [5-10,12-*] become ranges for showTime and rcontains.
A Pajek project (.paj) loads its first network (network=2 or
network="name" picks another) and each partition (INTEGER field),
vector (DOUBLE field), permutation (INTEGER field) and cluster (BOOLEAN
field) that fits its vertices.

### `makeFromPartialCorrelations(filename, columns=None, method='glasso', gamma=None, correlation='pearson', threshold=False, refit=False, binarize=None, id=None)`

makeFromPartialCorrelations("survey.csv") builds the network
psychologists draw between questionnaire items or symptoms: one node
per numeric column, one row per person, and an edge where two
variables are still related after every other variable is held
fixed (a partial correlation). method:
"glasso" (default) shrinks small partial correlations to zero with
the graphical lasso and picks the amount by the extended BIC
(gamma=0.5; 0 keeps more edges, 1 fewer), as qgraph's EBICglasso;
threshold=true also drops entries below a theoretical bound (fewer
false edges) and refit=true refits the chosen edges without
shrinking. "ggmModSelect" refits each candidate structure without
shrinking and then adds or drops single edges while the BIC
(gamma=0) improves: better than glasso with many people.
"pcor" keeps every partial correlation. "ising" is for yes/no
answers (0/1 columns; binarize=k turns values above k into 1):
each item is predicted from the rest by L1 logistic regression
(IsingFit; gamma=0.25). "mgm" mixes the two: logistic for 0/1
columns, linear for the rest (a mixed graphical model).
correlation: "pearson", "spearman" (ranks), "polychoric" (answers on
short scales as cut-up normal variables) or "auto" (qgraph's
cor_auto: polychoric for columns of at most 7 levels). A column
named id, text columns and rows with a blank are left out;
columns=[...] picks the variables. Edges get `pcor` (signed weight)
and `weight` (its size); nodes get `mean`, `strength` and
`expected_influence` (negative edges subtract). networkStability()
then tests how far to trust it.

### `makeFromSentences(filename, method='textrank', threshold=0.1, by='sentence', stopwords=None)`

makeFromSentences("article.txt") builds a sentence network, as
TextRank (Mihalcea and Tarau 2004) and LexRank (Erkan and Radev 2004) do
for summaries: one node per sentence (by="paragraph" or "line" for
other units), linked when they share words (common words and
stopwords=[...] left out). The weight is

```
"textrank"  the number of shared words / (log length + log length),
            the default; long, content-rich sentences come out on top
"lexrank"   the cosine of their tf-idf word vectors (0 to 1); short
            sentences can score high, e.g. lines of dialogue
```

Pairs less similar than threshold (0.1) are not linked. Nodes get
`text`, `position` (0 for the first sentence) and `words`. The
sentences with the highest pagerank are a summary; personalizedPagerank
of the sentences about a topic gives a summary focused on it.

### `makeFromSimilarity(filename, count=5, threshold=None, method='cosine', id=None, columns=None, features=None, values=None, mutual=False)`

makeFromSimilarity("profiles.csv") links each row of a feature table
to the `count` rows most similar to it (count=5), or, with threshold=t, every
pair at least t similar. The table is wide (an id column, here the
first or id=..., then numeric columns; columns=[...] picks them, and
text columns become node fields) or long, one row per (id, feature,
value): features="keyword", values="score" (values default to 1).
method: "cosine" (default; profiles pointing the same way),
"correlation" (same ups and downs), "jaccard" (shared nonzero
features), "euclidean" (close values; 1/(1+distance)) or
"brainerd-robinson" (archaeology's measure for assemblages: counts
become proportions and similarity is 1 - half the summed differences,
0 = nothing in common, 1 = the same mix; multiply by 200 for the
classic 0-200 scale). mutual=true
keeps only pairs that are in each other's top count. Edges get `weight`
= similarity. Typical uses: co-expression networks, documents by
term profile, people by votes or answers.

### `makeFromText(filename, terms=None, by='paragraph', window=None, minCount=3, maxTerms=60, caseSensitive=False, stopwords=None)`

makeFromText("story.txt", terms) builds a co-occurrence network: one
node per term, linked when two terms occur in the same paragraph
(by="sentence" or "line" for smaller units; window=k for within k
words of each other, in the same paragraph). terms is a list of names, or a dict from each
node's name to its aliases, e.g. {"Holmes": ["Holmes", "Sherlock"],
"Adler": ["Irene Adler", "Miss Adler", "the woman"]} (matching ignores
case unless caseSensitive=true). Without terms, the maxTerms most
frequent words (at least minCount times, minus common words and
stopwords=[...]) are used. Nodes get `count` (occurrences), `units`
(paragraphs etc. containing them) and `first` (the first unit, for
story order); edges get `weight`, the number of shared units (or
windows).

### `makeFromTGF(filename)`

makeFromTGF("graph.tgf") reads a Trivial Graph Format file (yEd
writes it): one node per line ("id label"), a line with just #, then
one edge per line ("source target label"). Edges are directed, as
yEd reads them; the labels become node and edge labels.

### `makeFromTLP(filename)`

makeFromTLP("graph.tlp") replaces the current graph with a Tulip TLP
file: its nodes and (directed) edges, labels, positions, colors and sizes
(viewLabel, viewLayout, viewColor, viewSize), its other properties as
fields, and each node's subgraph (cluster) in the node field `subgraph`.

### `makeFromTwoMode(filename, a=None, b=None, weight=None)`

makeFromTwoMode("paper-authors.csv", "paper", "author") reads a table
with one row per pair (a paper and one of its authors, a gene and one
of its terms, a person and an event) as a two-mode network: a node
for every value of each column, an edge for every row, and `kind` set
to the column's name, ready for bipartiteLayout(kind) or
project(kind, "author"). a= and b= name the columns (default: the
first two); weight= names a numeric column to use as edge weight.
Repeated rows add to the weight.

### `makeFromVNA(filename)`

makeFromVNA("net.vna") replaces the current graph with a NetDraw VNA
file: node attributes become node fields, each relation column of the
ties an edge field (ties are directed; a row with every relation 0 is no
tie), and the node and tie properties (x, y, color, size, shortlabel,
active) set positions, colors, sizes, labels and what's visible.

### `makeGeoPrefAttach(n, m, radius, seed=0)`

makeGeoPrefAttach(n, m, radius) grows a network in space by
geometric preferential attachment (Flaxman, Frieze & Vera 2006; ported
from SNAP): nodes arrive one at a time at random places in the unit
square, and each links to m of the earlier nodes within distance
radius, picked with probability proportional to their degree + 1
(fewer if fewer are that close; a node with none nearby stays alone).
You get hubs, like preferential attachment, but only local ones:
degrees are heavy-tailed while every edge is short, as in road,
wireless or neighborhood networks. Nodes are drawn where they landed
(x, y), so the picture shows the geometry. (SNAP puts the points on a
sphere to avoid edge effects; nodes near the square's border here have
fewer neighbors.) `born` gives each node's and edge's arrival step,
so revealUpTo(step) replays the growth. Each step compares the new node
with all earlier ones: 10,000 nodes take a few seconds.

### `makeGraphon(n, W, seed=0, layout=True)`

makeGraphon(200, W) replaces the graph with a W-random graph (Crane
2018, chapter 6): each node i gets a latent u_i drawn uniformly from
(0, 1), kept in the node field `latent_u`, and each pair i < j is
joined with probability W(u_i, u_j). W is a function of two numbers,
e.g. lambda x, y: x * y; a k x k matrix of probabilities, a step
function on k equal blocks of (0, 1); or "ranked" (W = u v). Undirected,
no self-loops. Graphon models give dense graphs (edges grow like n^2).
estimateGraphon() estimates W back. layout=false skips the layout.

### `makeGrowingNetwork(n, m=2, gamma=1.0, a=1.0, extra=0.0, remove=0.0, seed=0, layout=True)`

makeGrowingNetwork(n, m, gamma, a) grows an undirected network one node
at a time (Newman, Networks, sections 13.2 and 13.4). Each new node links
to m existing nodes chosen with probability proportional to
(degree + a)^gamma: gamma = 1 is linear preferential attachment (a
power law), gamma < 1 gives a stretched exponential, gamma > 1
"condensation" where one node gets a finite share of all edges, and
gamma = 0 is uniform attachment. extra= adds that many edges per step
(on average) between existing nodes, both ends chosen the same way;
remove= deletes that many random edges per step. Every node and edge
has a `born` step; removed edges stay in the graph, hidden, with the
step they were removed in `died` (-1 for edges still there), so
revealUpTo(step) replays additions and removals.

### `makeHierarchical(levels=3)`

makeHierarchical(levels) builds the Ravasz-Barabasi deterministic
hierarchical network (Ravasz & Barabasi 2003; ported from SNAP's
GenBaraHierar), with 5^levels nodes: start from a module of 5 (a hub
joined to a ring of 4), make 4 copies of it and link the outer nodes
of the copies to the original hub; make 4 copies of those 25, link
the nodes that are outer at every level to the main hub; and so on.
Degrees follow a power law, yet clustering stays high, and the
clustering of a node falls with its degree as C(k) ~ 1/k: hubs join
modules that aren't otherwise linked. Try
plotScatter(degree, clustering). Fields: `module` (which 5-node module,
0, 1, ...) and `level` (0 for outer nodes, 1 for a module's hub, 2 for
the hub of 25, ..., levels for the main hub nd0). Drawn as the paper's
nested squares. levels runs from 1 to 6 (15,625 nodes).

### `makeHollywood(edges, alpha=0.5, theta=1.0, seed=0, layout=True)`

makeHollywood(500, alpha=0.5, theta=1) replaces the graph with a
network grown one edge (one interaction: a call, an email, a film) at a
time by the Hollywood process (Crane & Dempsey 2018; Crane 2018,
section 9.7). Each end of a new edge, sender then receiver, is an
existing node i with probability proportional to degree_i - alpha, or a
new node with probability proportional to theta + alpha * (nodes so
far). Edges point from sender to receiver; repeated pairs stay as
parallel edges and a node may meet itself. alpha (0 <= alpha < 1) sets
the power-law degree tail, exponent 1 + alpha (sparse when alpha >
1/2); theta (> -alpha) makes new nodes more common early on. The edge
field `arrival` (1, 2, ...) is each edge's place in the sequence, so it can
be replayed. fitHollywood() estimates alpha and theta back. (The
book's finite-population regime, alpha < 0, isn't supported.)
layout=false skips the layout.

### `makeKronecker(initiator, k=None, seed=0, directed=None, isolates=True, layout=True)`

makeKronecker([[0.9, 0.5], [0.5, 0.1]], 8) replaces the graph with a
stochastic Kronecker graph of 2^8 nodes: the initiator's 8th Kronecker
power gives each pair of nodes its edge probability. Edges are placed
one at a time as in SNAP's KronGen: about sum(initiator)^k of them
(half that many when undirected), each found by descending k levels,
choosing a cell of the initiator in proportion to its value; repeats
and self-loops are drawn again. initiator can be a kronFit(...)
result, which also gives k and the direction by default. directed
defaults to true for a matrix. isolates=false leaves out the nodes no
edge reached (a fitted graph was padded with isolated nodes up to a
power of the initiator's size, so this is closer to compare).

### `makeLFR(n=250, tau1=2.5, tau2=1.5, mu=0.1, degree=10, maxDegree=None, minCommunity=20, seed=0, layout=True)`

makeLFR(n, tau1, tau2, mu) makes a Lancichinetti-Fortunato-Radicchi
benchmark network: power-law degrees (exponent tau1) and community sizes
(exponent tau2), with a share mu of each node's edges leaving its
community (Newman, Networks, section 14.6.2). mu near 0 gives obvious
communities; past about 0.5 they stop being communities at all. The
node field `community` holds the planted groups (0 = largest), to
compare with what an algorithm finds: compareClusters(louvain_class,
community). degree= is the mean degree. The construction fails for some
seeds, so up to ten seeds from seed= (default 0) are tried, the same
ones every time; if all fail, try larger communities or a lower mu.

### `makeMAG(n, mu=None, thetas=None, seed=0, directed=None, layout=True)`

makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])
replaces the graph with a Multiplicative Attribute Graph: each of n
nodes gets binary attributes (attribute l is 1 with probability
mu[l]) and each pair is linked with probability the product over l
of thetas[l][a][b], a and b being the two nodes' values. The
attributes are kept as node fields mag0, mag1, ... (colorize(mag0)).
makeMAG(fit) or makeMAG(fit, n) generates from a magFit(...) result
(n defaults to the fitted graph's size). Sampled exactly, pattern by
pattern. directed defaults to the fit's direction, else false.

### `makeNicheModel(species=30, connectance=0.15, seed=0)`

makeNicheModel(species, connectance) builds a food web with the niche
model (Williams and Martinez 2000), which reproduces the structure of
real food webs well: each species has a niche value (0..1) and eats
every species whose niche falls in a range below its own. connectance
(links / species^2) is typically 0.05-0.3. Edges run from food to
eater; nodes get `niche` and `range`. Species left without any link
are dropped. seed= gives a different web.

### `makePriceModel(n, c=3, a=1.0, seed=0, layout=True)`

makePriceModel(n, c, a) grows a citation network by Price's model
(Newman, Networks, section 13.1): papers arrive one at a time, and each
cites c earlier papers (on average, when c isn't a whole number),
chosen with probability proportional to in-degree + a, so the
much-cited get cited more (cumulative advantage). The in-degrees end up
with a power-law tail of exponent 2 + a/c. Uses Newman's fast method:
with probability c/(c + a) copy a citation made by a random earlier
paper, otherwise pick a paper uniformly. Edges point from citing to
cited. The field `born` gives each node's and edge's arrival step (paper
k arrives at step k), so revealUpTo(step) replays the growth.

### `makeRandomBipartite(n1, n2, m=None, p=None, seed=0, layout=True)`

makeRandomBipartite(n1, n2, m) makes a random two-mode network
(SNAP's GenRndBipart): n1 nodes a0, a1, ... and n2 nodes b0, b1, ...,
and m distinct edges, each joining an a to a b chosen uniformly at
random; with p= instead of m, every a-b pair is joined independently
with probability p. Nodes get `kind` (1 for the a's, 2 for the b's,
as makeFromPajek does for two-mode files), ready for
bipartiteLayout(kind), project(kind, 1) or nestedness(kind): a null
model for affiliation networks such as the Southern Women
(makeSample("davis")). Drawn in two rows (layout=false skips that).

### `makeRandomPlanar(n=50, seed=None, drop=0.0)`

makeRandomPlanar(50) makes a random planar network: start from a
triangle and repeatedly put a new node inside a randomly chosen
triangle, joined to its three corners (a random Apollonian network).
Every face is a triangle, so it has 3n - 6 edges, the most a planar
network can have; degrees are very uneven (early nodes become hubs).
It is drawn with no edges crossing. drop=0.3 then removes about 30%
of the edges at random, keeping it connected. seed= repeats it.

### `makeRandomRegular(n, k, seed=0, layout=True)`

makeRandomRegular(n, k) makes a random network in which every node
has exactly k neighbors (no self-loops or repeated edges), chosen
uniformly among all such networks (SNAP's GenRndDegK; networkx's
random_regular_graph). The null model with no degree variation at
all: compare clustering or path lengths against it. n x k must be even.

### `makeRandomTree(n=50, seed=None)`

makeRandomTree(50) makes a random tree on n nodes, every one of the
n^(n-2) labeled trees equally likely (decoded from a random Prüfer
sequence). Such trees are long and thin: their height grows like
the square root of n. seed= repeats a tree. Drawn with treeLayout
from nd0.

### `makeRMat(n, m, a=0.57, b=0.19, c=0.19, d=0.05, seed=0, directed=True, layout=True)`

makeRMat(n, m) makes an R-MAT graph (Chakrabarti, Zhan & Faloutsos
2004; ported from SNAP): each of the m edges is placed by splitting the
adjacency matrix into four quarters again and again, going into the
top-left with probability a, top-right b, bottom-left c and
bottom-right d, until one cell is left. Uneven a, b, c, d give
heavy-tailed degrees, communities within communities and a small
diameter, like the web or social networks; a = b = c = d = 0.25 is an
ordinary random graph, and a larger a makes the hubs bigger. The
defaults are the paper's. a, b, c, d are rescaled to add up to 1. As in
SNAP, each level's probabilities get a little random noise (smoothing
the degree distribution). The matrix is 2^k wide for the smallest
2^k >= n; draws outside the n nodes, self-loops and repeats are thrown
away and redrawn, so you get exactly n nodes and m distinct edges
(directed=false: undirected). Up to about a million edges in a few
seconds.

### `makeSnapshots(time, step=None, steps=10, window=None)`

makeSnapshots(year) turns timestamped data into saved states, one
per step of time, ready for layoutStates, stateGallery, morph and
trackCommunities. time: an edge field (each edge happens at its time;
a node is there from its first edge) or a node field (an edge once
both its ends are). step= the time between states (a number, or for
dates a number of days or "12h", "2w", "3mo", "1y"); without it,
steps= even steps from the first time to the last. window= how long
an edge stays after its time (same units as step): window=step gives
disjoint slices, window=None (the default) keeps everything so far
(a growing network); a node shows while it has an edge in the window
(or, for a node field, its time is in it). Each state is saved under
its time and shows only what is there then (the rest hidden); the
graph is left showing the last one. Returns the state names.

### `match(pattern, without=None, limit=10000, distinct=True, **conditions)`

match(pattern, name=condition, ...) finds every place a pattern
occurs, as in Cypher's MATCH. The pattern is ASCII art: nodes in
parentheses, (a) or (), joined by - (any direction), -> or <-, with
a name in brackets for an edge you want to refer to: -[r]-, -[r]->.
Commas join chains, "(a)-(b), (a)-(c)"; a name used twice is the same
node. Each name can take a condition, a set (dept == 'dept4', freq >
100, v1) or a function of the element:

```
match("(a)-[r]-(b)", a=dept == 'dept4', b=dept == 'dept9', r=freq > 100)
match("(a)-(b)-(c)-(a)")                       triangles
match("(a)-(b)-(c)", without="(a)-(c)")        open triads
```

without= is a pattern over the same names that must not also occur.
Different names are different nodes. Returns the matches (each a set
of its nodes and edges, with the names as attributes: m[0].a); m.a
is everything bound to a, so m.a.color = red. The same nodes and
edges matched in another order count once (distinct=false keeps
both); at most `limit` matches.

### `matchClusters(field1, field2, contingency=False)`

matchClusters(louvain_class, infomap_class) pairs each community of
the first result with its best match in the second: the group sharing
the most members by Jaccard (shared / either), the share of the
community it holds, and how many groups of the second it is spread
over (1 = kept whole). Low Jaccard marks communities the two results
disagree on; a community over many pieces was split. contingency=true
gives the cross table instead: a row per group of the first, a column
per group of the second, counting nodes in both. Works with a field
of known groups (dept) too.

### `maxBiclique(field, by='nodes')`

maxBiclique(kind) finds a largest biclique: nodes from each side such
that every one is linked to every one on the other side (both sides
non-empty). by="nodes" maximizes the number of nodes, exactly (König's
theorem, one matching per edge); by="edges" maximizes the number of
links, by a heuristic over the common partners of pairs of nodes (the
exact problem is NP-complete). Returns its nodes and edges.

### `mergeNodes(*nodes, name=None)`

mergeNodes(a, b, ...) merges nodes that are the same entity into
the first (or name=...): every edge of the others moves to it
(parallel edges are combined, adding their weights; edges between the
merged nodes disappear), empty fields of the kept node are filled
from the others, `aliases` records the other names and labels, and
`merged` counts the nodes it stands for. One undo step. Also takes a
set or a list of pairs from findDuplicates (each pair merged).

### `messageTime(t)`

messageTime(t) shows the messages as they are at time t (paused).

### `metaLayout()`

metaLayout() places each class of a meta-network (see metaNetwork)
in its own band, ordered to reduce crossings (multipartiteLayout by
the class field, as rows).

### `metaMatrix(rows, cols, relation=None, weight=None)`

metaMatrix("agent", "task") returns (matrix, row nodes, column nodes):
the ties between two classes of a meta-network (see metaNetwork) as a
numpy matrix, a row per agent and a column per task in graph order.
Undirected ties count both ways, directed ones from the row's node to
the column's; repeated ties add up, or weight= adds an edge field
instead. relation= keeps only ties with that `relation`; without it
every tie counts except the ones composeNetworks() derived.
E.g. M, agents, tasks = metaMatrix("agent", "task"); M.sum(axis=1)
is each agent's number of tasks.

### `metaNetwork(field='nodeclass')`

metaNetwork() treats the graph as an ORA meta-network: the node field
`nodeclass` (or metaNetwork(field)) says each node's class, any
values, ORA's being agent, organization, knowledge, resource, task,
event, location and belief. A tie's type follows from its ends'
classes; an edge field `relation` tells apart several networks
between the same classes. Prints and returns the classes with their
node counts and each pair of classes (and relation) with its ties and
density; the field is remembered (and saved with the session) for
metaMatrix, composeNetworks, addTwoMode, metaStyle and metaLayout.

### `metaStyle()`

metaStyle() colors and shapes the nodes by class (see metaNetwork):
ORA's classes always get the same look (agent blue circles, task
teal hexagons, knowledge green diamonds, resource red triangles, ...),
other values the next distinct colors and polygons, with a legend.

### `minCostFlow(source, target, amount, capacity='capacity', cost='weight', name='flow')`

minCostFlow(source, target, 100) finds the cheapest way to send
`amount` units from source to target: each edge can carry up to its
`capacity` field (missing or empty = unlimited) at its `cost` field
per unit (default: weight; missing = 1). Direction is followed for
directed edges; an undirected edge can carry flow either way. Stores
each edge's flow in flow (name= another field) and returns the total
cost (an error if the amount can't get through).

### `missingData(measure='degree', kind='nodes', shares=None, trials=100, seed=0, show=True)`

missingData(betweenness) asks how much a measure can be trusted when
some of the network is missing, as archaeological networks always are
(Brughmans and Peeples, Archaeological Network Science, chapter 5;
Borgatti et al. 2006): it removes a random share of the nodes (or,
kind="edges", of the edges), computes the measure again, and compares
the surviving nodes' values with the full network's by rank
correlation (Spearman's rho: 1 = the same order, 0 = none of it).
shares= the shares removed (default 0.1, 0.2, ... 0.9), each
`trials` times (100). measure= a node field (betweenness, pagerank,
coreness, ...) or "degree". Returns a table (missing, mean rho and the
5th and 95th percentiles) and, with show=true, plots it. The graph
isn't changed.

### `modularityVitality(field, weight=None, name='vitality')`

modularityVitality(group) is how much each node adds to the
modularity of a grouping (Magelinski, Bartulovic & Carley 2021, ORA's
hub and bridge modularity vitality): modularity with the node minus
modularity without it (and its ties), the grouping unchanged.
Positive: a hub that holds its group together; negative: a bridge
whose ties cross groups (removing it makes the groups clearer).

```
modularityVitality(dept)
lowest(vitality, 5)        # the strongest bridges
```

Direction is ignored; weight= an edge field. Stored in vitality
(name= another) and returned, with .modularity.

### `moduleRoles(modules, weight=None)`

moduleRoles(community) gives each node's role in a network of
modules (Guimera and Amaral 2005), as used to find the hubs of
brain networks: module_z, how much more connected the node is
within its own module than its module-mates (a z-score), and
module_participation, how evenly its links spread over modules (0
= all in its own). The field module_role names the role:
"provincial hub" (z >= 2.5, most links at home), "connector hub"
(z >= 2.5, links spread over modules), "connector" (not a hub, but
P > 0.62) or "peripheral". modules: a node field of module labels
(from a clustering, e.g. louvainClusters()). weight= an edge field
to count link strengths.

### `motifCensus(size=3, trials=20, seed=0, directed=None)`

motifCensus() counts every connected pattern of 3 nodes (size=4: of
4 nodes; up to 6 in undirected networks) in the network, as induced
subgraphs, and compares each count with `trials` randomized copies that
keep every node's degree (edge swaps): z = (count - random mean) /
random sd. A large positive z marks a motif, a pattern far more common
than chance (Milo et al. 2002). Counting by igraph's RAND-ESU. Motif
ids are igraph's isomorphism classes; undirected patterns are named
(open triad, triangle; for 4 nodes star, path, tailed triangle, cycle,
diamond, clique). directed=None follows the graph. showMotifs() draws
every pattern with its count. Pointing at a count shows the nodes
taking part in that pattern when there are at most 200,000 patterns.
Returns a row per pattern.

### `motifClusters(motif='triangle', count=2, name='motif_class')`

motifClusters("triangle") splits the network where it cuts the fewest
motifs rather than the fewest edges (Benson, Gleich & Leskovec,
Science 2016). Each pair of nodes is weighted by the number of motif
instances containing both; the Fiedler vector of that weighted graph's
normalized Laplacian orders the nodes, and the prefix of lowest motif
conductance (motifs cut / motifs touching the smaller side) is one
cluster. count > 2 bisects again, each time the cluster with the most
motif volume, so clusters come from recursive bisection, not k-means.
motif: "edge" (ordinary spectral clustering), "triangle" (direction
ignored), or the directed three-node motifs "M1".."M13" of the
paper (M1 the cycle a->b->c->a, M4 the all-reciprocal triangle,
M5 the feed-forward loop a->b, b->c, a->c; M8..M13 are open wedges)
and "bifan" (a->c, a->d, b->c, b->d). Arrows must match exactly
(an undirected edge counts as reciprocal). Nodes in no instance get
-1; if the motifs fall into separate pieces those are split first
(conductance 0). Writes the categorical field motif_class (0 = the
largest cluster; name= another), prints each cluster's size and motif
conductance and returns the clusters. Up to 5000 nodes in motifs
(a dense eigendecomposition).

### `multiEdges(style='fan', order=None, at=None, maxSpread=0.4, expand=None)`

multiEdges(style) sets how several edges between the same two
nodes are drawn; the edges themselves don't change (groupEdges()
merges them in the data). Styles:

```
"fan"      curves spreading out (the default), at most maxSpread of
           the edge's length to each side; self-loops nest
"lanes"    straight lines side by side, like rail tracks
"merge"    one edge per pair: as wide as its edges together, in
           their most common color; the hover tip counts them
"stripes"  one band per pair made of each edge's color and width
           (color by kind first to see the mix)
"badge"    one edge with the number of edges in a bubble
"ticks"    one edge with a tick per member, placed along it by
           at= (a number or date field: earliest at the source end)
```

order=kind puts edges with the same value in the same lane on every
pair (fan, lanes, stripes). expand="click" (or "hover") opens a
merged pair into a fan on click (or while the pointer is on it).
multiEdges() goes back to the default.

### `ncpPlot(seeds=50, alpha=(0.1, 0.01, 0.002), maxSize=None, seed=0)`

ncpPlot() draws the network community profile (Leskovec, Lang,
Dasgupta & Mahoney 2009): for every group size k, the lowest
conductance (edges leaving / edges touching the group; low = well
separated) of any group of k nodes found, on log-log axes. Groups come
from personalized PageRank sweeps (as localCommunity) started at
`seeds` random nodes with each `alpha` (smaller reaches further), so
it is an estimate from above. Reading it: a curve that falls with size
means ever larger, ever better communities (as in a grid or a
well-clustered network, minimum near the cluster size); a dip at small
sizes followed by a rise, typical of large social and information
networks, means there are small well-separated communities (tens to
a hundred nodes) but no large ones -- big groups are no better
separated than random ones. The minimum is marked. maxSize limits the
sizes (default half the nodes). Only the largest connected piece is
used (Leskovec et al. do the same). Prints the best groups at the five
lowest-conductance sizes (linked) and returns rows of size,
conductance and, for those five, the nodes. Direction is ignored.

### `nestedness(field, rows=None, method='nodf', weight=None, nulls=0, seed=0, show=True)`

nestedness(kind) measures how nested a two-mode network is: in a
nested plant-pollinator network, the specialists interact with
subsets of the species the generalists interact with. kind is the
field saying which side each node is on; rows= names one side
(default: the first value). method:

```
"nodf"         NODF (Almeida-Neto et al. 2008; 0 = not at all,
               100 = perfectly). Returns (NODF, NODF of the rows,
               NODF of the columns).
"wnodf"        weighted NODF (Almeida-Neto and Ulrich 2011), with
               weight= an edge field
"temperature"  Atmar and Patterson's temperature (0 = perfectly
               nested, 100 = not at all); the matrix is packed by
               its totals, not by BINMATNEST's search, so values
               can differ a little from other software
"spectral"     the largest eigenvalue of the network (Staniczenko
               et al. 2013): higher is more nested
```

nulls=100 also compares with 100 random networks keeping every node's
number of partners (curveball swaps, seed=; weights shuffled over the
new links for wnodf) and returns {"value", "null", "z", "p"}: p is
the share of random networks at least as nested.

### `netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60, tween=0.4)`

netHOPs(probability) animates network hypothetical outcome plots
(Zhang, Adar & Hullman 2021): when each edge exists only with some
probability, it samples `samples` realizations (each edge kept
independently with its probability) and shows them one after another,
so you judge uncertainty by how often things appear: an edge, a path,
an isolate, a community. probability= an edge field (or its name), a
number, or a function of an edge; by default a field named
probability, prob or p, or weight if it lies between 0 and 1.
alpha= anchors the layout: each realization's stress layout is blended
with a reference layout of the average distances, (1 - alpha) *
own + alpha * reference (0: each on its own, 1: nodes never move).
speed= seconds per realization. tween= the share of each realization's
time spent changing to it (0.4): vanishing edges fade out, nodes
glide, new edges fade in, so it's clearer what changed; 0 jumps, as
the authors' prototype did. communities=true colors Louvain
communities matched across realizations, so the same community keeps
its color (Tableau 10); hulls="hull", "blob" or "bubble" also draws a
shape around each. Stores hops_stability (0..1: how many
realizations a node stays linked to and in a community with its most
constant partner) and hops_frequency (the share of realizations an
edge is in). Follows the authors' R code and graphlayouts'
layout_as_dynamic. Returns the animation: .play(), .pause(),
.show(k), .stop() (puts the graph back), .alpha, .speed, and
.values(f) for a statistic's distribution, e.g. h.values(nx.density).

### `netSimulator(sizes=(100, 250, 500, 1000), reps=20, seed=0)`

netSimulator() asks how many people the last
makeFromPartialCorrelations network needs (bootnet's netSimulator):
it treats that network as the truth, draws `reps` data sets of each
size from it (normal data, cut at the observed thresholds when the
columns are ordinal) and re-estimates them the same way. Prints and
returns, per size, the mean sensitivity (true edges found),
specificity (absent edges left out) and correlation of estimated
with true edge weights. Gaussian methods only.

### `networkDensity(events, bandwidth, kernel='quartic', method='equal', x='x', y='y', length=None, name='kde', count=10)`

networkDensity(events, bandwidth) estimates how densely events
(crashes, crimes, shops) lie along a street network, measuring
distance along the streets rather than as the crow flies (network
kernel density). events is a list of (x, y) points, rows with x and y
columns, or a CSV file name; each is snapped to the nearest edge.
Node positions come from the x and y fields (x=lon, y=lat for map
data); an edge's length is the straight line between its ends, or a
field: length=km (see geoDistance). bandwidth is how far, along the
network, an event's influence reaches, in the same units.
method "equal" (default; Okabe et al. 2009) splits the kernel evenly
at every junction, so each event adds exactly one to the total
(except mass lost at dead ends); "simple" (Xie and Yan 2008) uses the
shortest network distance unsplit, which over-counts near junctions.
kernel: "quartic" (default), "epanechnikov", "triangle" or "uniform".
Stores events per unit length in the edge field kde (its mean
along the edge) and the node field kde (the value arriving at
the node), name= another; returns a table of the `count` densest edges.
Example: networkDensity("crashes.csv", 300) >> table

### `networkK(events, distances=None, simulations=99, seed=0, x='x', y='y', length=None)`

networkK(events, distances) asks whether events cluster along a
network at each distance, by Okabe and Yamada's network K-function:
K(t) is the network length times the share of event pairs within
network distance t. It compares K with `simulations` (99) sets of
the same number of points spread at random along the network
(seed= for the same draw), whose lowest and highest K make the
envelope: K above it means clustered at that distance, below it
dispersed. distances: a list, or a number of steps (default 10) up to
half the largest distance between two events. events, x=, y= and
length= are as in networkDensity. Up to 3000 nodes. Returns a table of
distance, K, low, high and pattern ("clustered", "random" or "dispersed").
Example: networkK("crashes.csv", [100, 200, 400, 800], simulations=199) >> table

### `networkRegression(y, predictors, model='lag', weight=None, normalize=True)`

networkRegression(y, [x1, x2, ...]) regresses the node field y on
other numeric node fields while letting nodes influence their
neighbours (a network autocorrelation model), e.g.
networkRegression(wealth, [degree], model="lag").
model="lag" (network effects): y = rho W y + X b + e, where W y is
the average of a node's neighbours' y; rho > 0 means nodes resemble
those they are tied to beyond what the predictors explain.
model="error" (network disturbances): the errors are correlated
through the ties instead (lambda). model="both" fits both terms,
which are hard to tell apart with one W, so treat it with care.
W[i, j] is the tie from i to j: on directed graphs a node is
influenced by those it points to. weight= an edge field to use as
tie strengths; normalize=false keeps raw sums instead of averages
(rows of nodes with no ties stay zero). Nodes missing a value are
left out, with their ties. Fitted by maximum likelihood; prints and
returns coefficients with standard errors, z and p, rho/lambda,
sigma², log-likelihood, AIC and a likelihood-ratio test against
ordinary regression.

### `networkStability(boots=200, seed=0)`

networkStability() asks how far the last makeFromPartialCorrelations
network can be trusted, by redoing it on resampled people (Epskamp,
Borsboom & Fried 2018). Each edge gets `low` and `high`, the middle
95% of its pcor over `boots` resamples with replacement, and `kept`,
the share of resamples in which it appears. Then another `boots`
subsamples drop 5% to 75% of the people, and the correlation-
stability (CS) coefficient of strength and expected influence is the
largest share that can go while, in 95% of the subsamples at that
share, the centralities still correlate at least 0.7 with the full
network's. Read CS above 0.5 as stable and below 0.25 as not to be
interpreted. Returns {"strength": cs, "expected influence": cs};
differenceTest() then uses the resamples. It refits the network
2 x boots times: seconds for ten variables with glasso, longer for
many variables, polychoric correlations, ising or mgm.

### `ninverse(seq)`

All nodes not in seq.

### `nodeAnova(y, group, permutations=1000, seed=0)`

nodeAnova(y, group) asks whether the node field y differs between
the groups of a field (one-way analysis of variance), e.g.
nodeAnova(betweenness, dept). The F statistic's p-value comes from
shuffling y among the nodes. Returns the group means, the share of
variance the groups explain (r2, also as eta2, the name in
sport and psychology papers) and {"F", "nullMean", "range95",
"p", "permutations"}.

### `nodeData(*args)`

nodeData(field, ...) or nodeData(nodes, field, ...): one row per node
for an Altair chart, with `name`, the fields given (all data fields when
none are) and `_node`, the node's id, which links each mark to its node.
alt.Chart(nodeData("degree", "dept")).mark_point().encode(x="degree", y="dept")

### `nodePredictability()`

nodePredictability() asks how well each variable of the last
makeFromPartialCorrelations network is predicted by its neighbours
(Haslbeck & Fried 2017; Haslbeck & Waldorp 2018): the ceiling on how
much the network can explain about a node. Each node is predicted
from the data of the others with the model's own edge weights (for a
Gaussian network the regression weights pcor_jk * d_k / d_j, d from
the precision matrix implied with unit variances; for ising and mgm
the edge weights as logistic or linear coefficients, refitting only
the intercept). Continuous nodes get R^2, the share of their
variance explained; 0/1 nodes of ising and mgm get the accuracy,
the marginal accuracy (always guessing the commoner answer) and the
normalized accuracy nCC = (accuracy - marginal) / (1 - marginal),
the gain beyond the marginal. Stores `predictability` (R^2 or nCC),
prints the nodes and returns rows (node, kind, predictability,
accuracy, marginal) for >> table. In-sample, so somewhat
optimistic.

### `nodeRegression(y, predictors, permutations=1000, seed=0)`

nodeRegression(y, [x1, x2, ...]) regresses the node field y on
other numeric node fields (ordinary least squares), e.g.
nodeRegression(betweenness, [degree, age]). p-values come from
shuffling y among the nodes, as UCINET's node-level regression does.
Nodes missing a value are left out. Prints and returns the
coefficients, standardized coefficients, p-values and R².

### `nodeTTest(y, group, permutations=1000, seed=0)`

nodeTTest(y, group) compares the mean of the node field y between
the two values of group, e.g. nodeTTest(degree, gender). Nodes in a
network aren't independent, so the p-value comes from shuffling y
among the nodes (as UCINET's node-level t-test). Returns the two
means and {"difference" (first minus second), "nullMean", "range95",
"p", "permutations"}.

### `oddCycle()`

oddCycle(): the nodes and edges of a short cycle of odd length, the
proof that the graph isn't two-mode (an empty set if it is).

### `offspring(cases=None, show=True, name='offspring')`

offspring() reads a transmission tree (directed edges from infector
to infected) and counts how many each case infected (its outdegree).
Returns them with R (the mean), the dispersion k of a negative
binomial fitted to them (small k, below 1: a few superspreaders cause
most transmission), the share who infected no one, and the share of
transmissions caused by the top 20% of cases. offspring(cases) uses
only those cases, e.g. offspring(onset < 28); their infections count
wherever they lead. Stores the count in the field `offspring` (name=
another).

### `openProject(filename)`

openProject("work.zip") opens a project: a zip of data files and
Python or Gython scripts whose __init__.gy is the main script. Every
file is unpacked into a folder named after the zip ("work/"), then
__init__.gy runs with that folder as the working folder, so it reads
its files by their names in the zip (makeFromGDF("data.gdf"),
execfile("helpers.gy"), import helpers for .py modules). Other
scripts run only if __init__.gy runs them. Opening such a zip in the page does this.
Example: openProject("work.zip")

### `opinionInfluence(opinion, susceptibility=0.5, mode='in', weight=None, steps=None, name=None, show=True)`

opinionInfluence(opinion) settles opinions by Friedkin & Johnsen's
(1999) model, as ORA's belief propagation: each round every node
takes a mix of its neighbors' current opinions and its own starting
one, x = A W x + (1 - A) x0. W averages the neighbors (row-normalized,
by weight= an edge field if given); A is the susceptibility, a number
from 0 (never moves: keeps x0) to 1 (only listens: plain averaging,
DeGroot), or a node field of such numbers. mode="in": a node listens
to those with ties to it (undirected ties count both ways); "out": to
those it points to; "both". Nodes with no one to listen to keep
their opinion.

```
opinionInfluence(score, 0.8)
opinionInfluence(score, stubborn, mode="both")
opinionInfluence(score, 0.9, steps=10)     # ten rounds, plotted
```

Runs to convergence, or exactly `steps` rounds (then .trajectory has
each round's values, plotted for up to 30 nodes). Stored in
name + "_settled" (or name=) and returned, with .rounds and .converged.

### `oraStats(level=None)`

oraStats() gives ORA's measures of organizational architecture
(Carley 2002, as defined in the ORA User's Guide). Ties are read as a
binary matrix: an undirected edge is a tie each way.

```
span of control   mean out-degree of the nodes with out-ties
average speed     mean over ordered pairs of 1 / distance (0 if unreachable)
network levels    the longest shortest path; minimum speed = 1 / it
reciprocal links  share of ties (i, j) whose (j, i) is also a tie
pooled links      share of ties (i, j) whose j has another incoming tie
sequential links  share of ties that are neither reciprocal nor pooled
skip links        share of ties (i, j) where j stays reachable from i
                  without that tie: the shortcuts in a chain of command
interlockers, radials   nodes with many / few triangles (fields is_interlocker, is_radial)
```

With level= a numeric node field (dagLevel() makes one) or a root
node (levels = distance from it), also gives lateral links: the share
of ties between two nodes on the same level.

```
oraStats()
oraStats(dag_level)
```

Distances follow directed edges. Returns a dict.

### `outbreaks(runs=200, seeds=1, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, immune=None, weight=None, steps=1000, large=0.1, seed=0, name='risk', show=True, waning=0.05, sigma=0.5, duration=None)`

outbreaks(runs) repeats spread() many times, because one simulated
outbreak is an anecdote. Each run starts from `seeds` random nodes (a
number) or from the given nodes. immune=nodes (vaccinated, isolated)
can't be infected or start an outbreak; weight=field makes long
contacts riskier (see spread). Stores each node's share of runs it was
reached in `risk` (name=...), charts the final sizes (hover a bar to see
where those outbreaks started), and returns them
(.mean, .median, .large = share of runs reaching more than `large` of
the nodes).

### `overloadCascade(seeds=1, alpha=0.2, name='failed', show=True)`

overloadCascade(seeds, alpha) runs a Motter-Lai cascade (2002), the
model of blackouts in power grids: each node's load is its
betweenness (how many shortest paths pass through it) and it can carry
(1 + alpha) times its starting load. The seed nodes fail; loads are
recomputed on what's left, and every node now over its capacity fails
too, until none is. seeds: nodes, or a number to fail that many of
the most loaded. Stores the step at which each node failed in the
field failed (0 = the seeds; name= another), prints each step and
returns {"failed": count, "share": of all nodes, "steps": , "largest":
largest piece share left, "history": [(step, failed so far, largest
share)]}. The graph isn't changed. Recomputing betweenness each step
costs about n x m: up to a few thousand nodes.

### `overviewMap(on=True)`

overviewMap() shows a small map of the whole graph in the bottom-right
corner, with a box around the part in view: click or drag in it to move
there, scroll over it to zoom. overviewMap(false) hides it. The browser
remembers the choice (also View → Overview map).

### `paramGrid(command, **params)`

paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1]) lists the calls
for every combination of the values, as console code:
["bigAngleLayout(cosine=0, sine=0)", "bigAngleLayout(cosine=0, sine=1)",
...], ready for bestLayout, bestClusters or a for loop:
bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3])).
A single value is kept fixed (iterations=500); command can be code
with arguments already: paramGrid("forceAtlas2Layout(linLog=true)",
scaling=[1, 2, 5]). Join grids with +. The best* tables get a column
for each parameter that varies.

### `passMotifs(chain, order, length=3, show=True)`

passMotifs(chain, order) counts the patterns of `length` consecutive
edges (3 by default) inside each chain: the edges of a chain (grouped
by the edge field chain, e.g. possession) are put in order of the edge
field order (e.g. seq), and every run of length edges is labeled by
who appears first: A passes to B, then for three passes B -> A -> B is
ABAB, B -> A -> C ABAC, B -> C -> A ABCA, B -> C -> B ABCB and
B -> C -> D ABCD (Gyarmati, Kwak & Rodriguez 2014). An edge whose
source is not the previous edge's target breaks the run (the ball was
lost or the log has a gap), so no pattern spans it. Prints the counts
and shares (show=false: quietly) and returns {pattern: count}.

```
passMotifs(possession, seq)
```

### `pathEdges(path)`

pathEdges(path) is the set of edges along a path given as a list of
nodes (or names), e.g. pathEdges(["a", "b", "c"]).width = 4. For each
step a -> b: the edges that go that way (undirected ones, or directed
a -> b; parallel edges included), or, if there are none, any edge
joining the two. A step with no edge is skipped.

### `pathfinder(weight='weight', r=inf, q=None, distances=False, name='pathfinder')`

pathfinder(weight) finds the Pathfinder network (PFNET(r, q),
Schvaneveldt 1990), the backbone used to map co-citation and co-word
networks: an edge is kept only if no path of at most q edges joins its
ends more closely. Weights are similarities (stronger = closer, taken as
distance 1/w; 0 = no tie, never kept) unless distances=true. r sets how a path's length adds up:
infinity (default) = its longest step, 1 = the sum, 2 = Euclidean; q
(default: any number of steps) limits the paths compared. Each edge gets
the boolean field pathfinder (name= another); showOnly(pathfinder)
shows the backbone. Returns the kept edges. The default (r = infinity,
any number of steps, undirected) is fast on any size; other settings
compare all paths and handle up to 1000 nodes.

### `paths(source, target=None, length=None, via=None, avoid=None, direction='both', k=None, weight=None, limit=1000)`

paths(source, target) finds paths between nodes or sets of nodes, as
Cypher's variable-length patterns and Gremlin's repeat() do:

```
paths(v1, v40)                          all shortest paths
paths(v1, dept == 'dept9', length=(2, 4))   every simple path of 2 to 4 edges
paths(v1, length=3)                     every path of 3 edges from v1
paths(v1, v40, k=5)                     the 5 shortest (k shortest paths)
```

via= only uses those edges (freq > 50, or a function of the edge);
avoid= keeps those nodes off the path's inside (dept == 'dept1');
direction="out" follows directed edges forward (undirected edges
always count); weight= an edge field read as each edge's length
(for the shortest and k shortest). Between two sets, the shortest
are the shortest between any pair. Returns the paths, each a set of
its nodes and edges in order with .length (edges) and .cost; so
paths(v1, v40).color = red, p.shortest(), p.where(lambda p: ...),
p.length. At most `limit` paths.

### `pauseDisplay(on=True)`

pauseDisplay() stops sending changes to the graph view while you work
on a large graph: layouts stop animating (they run faster and send
nothing until they finish), and coloring, sizing and filtering update
nothing on screen. The console works as usual. pauseDisplay(false), or
the Resume button over the view, sends everything that changed in one
go and fits the view if a layout asked to. View → Pause display
toggles it.

### `pauseMessages()`

pauseMessages() stops the messages where they are.

### `permutationTest(measure, field, permutations=1000, seed=0)`

permutationTest(measure, field) compares eiIndex(field),
assortativity(field) or modularity(field) (measure= "eiIndex",
"assortativity" or "modularity") with its values when the field's
values are shuffled among the nodes, the ties staying where they are:
is the grouping really tied to the network? e.g.
permutationTest("eiIndex", dept). Returns {"observed", "nullMean",
"range95", "p", "permutations"}.

### `pivotMDSLayout(pivots=50)`

pivotMDSLayout() places nodes by PivotMDS (Brandes and Pich 2006):
classical scaling of the hop distances to 50 well-spread pivot nodes, fast
on large graphs; pivots= uses more or fewer. Each connected component is
laid out on its own and the components are packed side by side.

### `playMessages(speed=None, loop=None, at=None)`

playMessages() plays the messages (from where the clock is; from
the start once they've all arrived). speed= 2 is twice as fast;
loop=true starts over at the end; at= jumps to a time first.

### `plotFlow(field, states=None, count=12, title=None, side='bottom')`

plotFlow(community_track) draws how the groups of a node field
(communities, departments) change across saved states, as an
alluvial chart: a column per state with a bar per group, and bands for
the nodes that go from a group in one state to a group in the next,
so splits, merges and nodes changing sides show as bands dividing and
joining. Best after trackCommunities(field), whose ids stay the same
across states. Only shown nodes count; beyond count groups (12) the
smallest in each state are put together as "(other)". Pointing at a
bar or band highlights its nodes. It opens under the graph, below
the film strip (side="right": with the other charts).
plotFlow([louvain_class, infomap_class, sbm_class]) compares community
results instead: a column per field, in the graph as it is now, so the
bands show which communities the methods agree on and which one
splits or merges another's.

### `plotParallel(*fields, color=None, title=None)`

plotParallel(degree, pagerank, betweenness) draws parallel coordinates
in the dock: one line per node across an axis per numeric node field,
each axis scaled to its own min–max (labeled in real values). Lines
take their node's color, or color=field. Dragging along an axis draws a
box that selects the nodes in that range and grays the other lines;
drag the box to move it, and boxes on several axes must all hold
(double-click clears one). Pointing at a line highlights its node. With no
fields, the graph's numeric fields (up to 6). Draws at most 1000 nodes
(a random sample); a brush still selects every matching node.

### `plotScatterMatrix(*fields, title=None)`

plotScatterMatrix(degree, pagerank, betweenness) shows a scatter plot
for every pair of numeric node fields, one dot per node in its color.
Dragging a box in any cell selects the nodes in it and grays the others
in every cell (double-click clears). With no fields, the graph's numeric
fields (up to 4). Draws at most 8000 dots in all (a random sample of
nodes); a brush still selects every matching node.

### `plotSpectrum(matrix='laplacian')`

plotSpectrum() charts the eigenvalues of the Laplacian (or
"adjacency", "normalized") in order, one dot each: count the zeros
to count components; a small second eigenvalue means the network
nearly splits in two.

### `plotTrajectory(nodes, measure='degree', states=None, count=12)`

plotTrajectory(v1) charts how a node changes across saved states:
a line per node through the states, of measure: "degree" (its shown
edges in each state) or any numeric node field as it was saved
(pagerank, if you ran it before each saveState). nodes: a node, a
list or a query (the first count, 12). A node not shown in a state
has no point there.

### `plotUpset(*sets, max=40, title=None)`

plotUpset(fruit) draws an UpSet plot in the dock: how many nodes (or
edges) have each exact combination of sets. A set is an item of a
list field (plotUpset(fruit): one set per fruit), a field of overlapping
groups such as cpm_classes ("0;2": one set per group), a true/false field,
or a query or set of elements (plotUpset(fruit, degree > 5)). Bars on
top count each combination (largest first, at most max=); the dots
below show which sets make it up; bars beside count each set. Pointing
at a bar or a column of dots highlights its elements, clicking selects
them (shift-click adds), right-click gives the selection menu.
Elements in none of the sets aren't counted.

### `polyominoLayout(spacing=None)`

polyominoLayout() packs the connected components tightly around the
largest (Freivalds et al. 2001): each component's nodes and edges are
drawn onto a grid of cells and, biggest first, it goes to the place
nearest the center where its cells meet no others, so small components
fill the gaps of larger ones. Components keep their own layout and are
only moved. spacing= sets the least gap between components (default: the
typical node size).

### `potentialErrors(similarity=0.5, agent='agent', task='task', knowledge='knowledge', relation=None)`

potentialErrors() lists agent pairs of a meta-network (see
metaNetwork) who would be expected to interact - they share a task,
or their knowledge overlaps (Jaccard similarity >= similarity) - but
have no tie, where coordination may fail. Each row shows the shared
tasks, the knowledge similarity and the expertise each could get from
the other (share of what one lacks that the other knows), the
measures ORA's Potential Errors report uses. Returns a list of dicts.

### `powerGraph(minEdges=4, show=True, name='powernode')`

powerGraph() compresses the network into power nodes (sets of nodes)
and power edges (Royer et al. 2008): a power edge between two power
nodes stands for all the links between them (a biclique, or a star
when one side is a single node), and a power node joined to itself for
a clique. Candidates are each node's neighbors and the common
neighbors of pairs; the power edge covering most links not yet covered
is taken, while it covers at least minEdges. Prints the edge
reduction, numbers the power nodes in the field powernode (name=
another; a node keeps its first), draws them (show=false skips) and
returns one set per power edge: its nodes and the links it covers.

### `qapCorrelation(x, y, permutations=1000, seed=0)`

qapCorrelation(x, y) is the correlation between two relations over
all pairs of nodes, e.g. qapCorrelation(freq, (dept, "same")): do
frequent ties join people of the same department? A relation is
"edges", an edge field, another graph's name, a matrix
(communication(...), readMatrix(...)), or a node field made
dyadic: (field, "same"), (field, "difference"), (field, "sender") or
(field, "receiver"). The p-value comes from relabeling the nodes of
y at random (QAP, Krackhardt 1988), which keeps each relation's
structure intact; permutations= how many, seed= for repeatable
results. Returns {"r", "nullMean", "range95", "p", "permutations"}.

### `qapRegression(y, predictors, permutations=1000, seed=0, method='dsp', logistic=False)`

qapRegression(y, [x1, x2, ...]) regresses one relation on others
over all pairs of nodes (MR-QAP), e.g.
qapRegression("edges", [freq, (dept, "same")]). Relations are given as
in qapCorrelation. p-values come from node permutations:
method="dsp" (the default) permutes each predictor's part that the
others don't explain (double semi-partialling, Dekker, Krackhardt and
Snijders 2007), which stays reliable when predictors are correlated;
method="y" permutes y (Krackhardt 1988). logistic=true fits a
logistic regression, for 0/1 ties (y counts as 1 where it is above
0). Prints and returns the coefficients, standardized coefficients
(odds ratios when logistic), p-values and R² (McFadden's when
logistic).

### `rankFromPreferences(prefs, smooth=1.0, weight=None, name='rank')`

rankFromPreferences(prefs) scores every node so that preferred nodes
score higher, and nodes linked in the network score alike (ranking on
graph data, Agarwal 2006): it minimizes the squared misses
sum w (f(a) - f(b) - 1)^2 over the preferences plus smooth x
sum over edges of weight x (f(u) - f(v))^2. prefs: a set of directed
edges (each from the preferred node; edges of another graph work by
name) or a list of (better, worse) or (better, worse, weight) pairs
of nodes or names. Nodes without preferences get scores from their
neighbors. Stores the score in rank (name= another), prints how many
preferences it keeps, and returns the field.

### `rankIntervals(expected=True, samples=1000, seed=0, count=10)`

rankIntervals() gives each node the best and worst rank (1 = most
central) it can have under any centrality index that respects
neighbourhood inclusion (see dominance()): rank_best is 1 + the
number of nodes that dominate it, rank_worst is the number of nodes
minus the number it dominates; tied nodes share an interval. With
expected=True it also stores rank_expected, the average rank over all
rankings consistent with the order: counted exactly up to 16 nodes,
estimated above that from `samples` draws of a random-swap Markov
chain (seed= for repeatable numbers). The estimate is rough: on a few
dozen nodes it is typically within half a rank, and on thousands of
nodes the chain mixes slowly, so read it as a coarse ordering. Prints
how many nodes have a fixed rank and returns a table of the `count`
nodes by expected rank (by best rank with expected=False).
Example: rankIntervals(samples=2000).

### `rankNodes(name='rank', alpha=0.0, endorsements=False)`

rankNodes() places the nodes of a directed network on a ladder so that
edges mostly point the same way (Newman, Networks, section 14.7.4): the
SpringRank method (De Bacco, Larremore and Moore 2018), where each edge
i -> j is a spring pulling i one unit above j, as in dominance networks
(i beat j) or who-hires-whose-graduates (j hired from i).
endorsements=true reads each edge the other way, j above i, for links,
citations or votes, where pointing to someone ranks them up. Sets the
node field rank (higher = above; name= another) and returns it, with
.agreement: the share of edges that agree with the ladder. alpha > 0
pulls ranks toward 0 (useful when the network is in pieces).

### `readCluster(filename, name=None)`

readCluster("core.cls") reads a Pajek cluster, a list of vertex numbers,
as a BOOLEAN node field (true for its vertices) and returns those nodes.
name= names the field (default: the file's name).

### `readMatrix(filename, label=None)`

readMatrix("fc.csv") reads a square table of numbers (comma, tab
or space separated), e.g. functional connectivity, as a matrix over
the graph's nodes: rows and columns match the nodes by name when the
first row is a header of names, else in the graph's node order.
Returns a matrix like communication() does (m.row(v), m.show(),
qapCorrelation(m, ...)).

### `readPartition(filename, name=None)`

readPartition("groups.clu") adds a Pajek partition as an INTEGER node
field, one value per vertex in Pajek order (pajek1, pajek2, ... for a
graph from makeFromPajek). name= names the field (default: the file's name).

### `readPermutation(filename, name=None)`

readPermutation("order.per") adds a Pajek permutation as an INTEGER node
field: each vertex's place in an order (1 to n, each once), in Pajek vertex
order, e.g. for sortBy(order) or circleLayout(order). name= names the field
(default: the file's name).

### `readSets(filename, item=None, set=None, where=None)`

readSets("go.csv") reads a table with one row per (item, set) pair,
e.g. gene,term, into {set: {items}} for enrichment(). item= and set=
name the columns (default: the first two); where={"aspect": "process"}
keeps only matching rows. A row's set may list several, separated by
";" or "|".

### `readVector(filename, name=None)`

readVector("sizes.vec") adds a Pajek vector as a DOUBLE node field, one
value per vertex in Pajek order. name= names the field (default: the file's name).

### `reconnectEdge(edge, end, node)`

reconnectEdge(e, bob, jane) moves the end of edge e that is at bob over to
jane, keeping its direction and fields (it is a new edge; e is removed).
Returns the new edge. In Edit mode, dragging an edge's end runs it.

### `relationalEvents(events, stats=None, covariates=None, controls=None, seed=0)`

relationalEvents(time) fits a relational event model (Butts 2008):
why the next event (an email, call or message) went from this sender
to this receiver rather than any other pair. Events are the edges
(sender -> receiver) at their edge field `time` (numbers or dates),
a list of (sender, receiver, time), or a CSV file of
sender,receiver,time rows. Every ordered pair of nodes that takes
part in some event could have been next; each term below raises or
lowers a pair's chance, counted over the events strictly before:

```
inertia       i has sent to j before (habit)
reciprocity   j has sent to i before (returning the favour)
senderOut     i has sent many events (busy senders)
receiverIn    j has received many (popular receivers)
transitivity  how many k with i -> k -> j (a friend's contact)
```

Counts enter as log(1 + count). stats= picks some of these (a
name or a list). covariates= node fields: a numeric field adds
"sender x" and "receiver x" terms, any other adds "same x" (1 when
both ends share the value). The full risk set has n(n-1) pairs per
event; on big data (or with controls=k) each event is compared with
k pairs drawn at random instead (case-control sampling; seed= fixes
the draw), which estimates the same coefficients with wider
errors. Prints and returns coefficients, standard errors, z, p and
exp(coef), the factor by which one unit of the term multiplies a
pair's rate.
Example: relationalEvents(time, covariates=["dept"])

### `reloadExtensions()`

reloadExtensions() loads every installed extension again: in the desktop
app it reads ~/.guess/extensions anew, so edits to the files there take effect.

### `remove(seq)`

Remove nodes and/or edges (a node takes its edges). Undo with add(...).
As in the original, a removed node's name still refers to it, so
add(name) or addNode(name) puts it back.

### `removeComplete(seq)`

Remove nodes and/or edges permanently (they cannot be re-added).

### `removeDensityMap()`

removeDensityMap() takes away the density map (densityMap()).

### `removeDisconnected()`

Remove (and return) nodes with no edges other than self loops.

### `removeEdge(e)`

Remove one edge.

### `removeExtension(name, confirm=False)`

removeExtension("brokerage") offers to uninstall an extension (a link
that does it); removeExtension("brokerage", confirm=true) does it at once.
Its commands go away and its code is deleted from this browser or folder.

### `removeLeaves()`

Repeatedly remove nodes of total degree <= 1. Returns what was
removed: the nodes and their edges together.

### `removeMap()`

removeMap() removes the map drawn by geoLayout (the positions stay).

### `removeMessage(*messages)`

removeMessage(m) removes a message sent by sendMessage; it also
takes several, or a list: removeMessage(getMessages()),
removeMessage([m for m in getMessages() if m.start > 2]).

### `removeNode(node)`

Remove one node and its edges (undo with add(g.deleted) or undo()).
Its name still refers to it, so addNode(n) puts it back.

### `removeSelfLoops()`

Remove (and return) all edges whose endpoints are the same node.

### `renameNode(node, name)`

renameNode(bob, "robert") gives a node another name: the variable bob
becomes robert, and a label that was the name follows it. Refused when
another node or a command already has that name. Undo puts it back.
In Edit mode, the name field in Properties runs it.

### `report(filename=None, count=5)`

report() writes a one-page summary of the graph: size, density,
components, degree distribution, path lengths, clustering,
assortativity, the `count` nodes by degree, betweenness and PageRank,
and the communities if any have been found (louvain_class,
leiden_class, infomap_class). report("summary.html") saves it as a web
page (offered as a download in the browser) and report("summary.md")
as Markdown; with no name it's printed. Returns the Markdown.

### `resize(field, smallest=None, largest=None, transform=None, which=None)`

resize(field) sizes nodes (or edge widths, for an edge field) by a
field, choosing what suits it:

```
the scale      numbers in proportion to their value, with a sqrt or
               log transform when they are skewed (degree, pagerank);
               text, true/false and group ids evenly by rank
the sizes      from the layout: nodes between about a fifth and two
               thirds of the typical spacing between them, edges
               from 0.5 to a few units wide
```

Override any of it: resize(degree, 5, 40), resize(pagerank,
transform="log"); transform is "linear", "log", "sqrt" or "rank"
(evenly spaced distinct values). which="width" or "height" sizes only
that side of the nodes (degree >> width).

### `resizeRandom(field, smallest, largest)`

Give each distinct value of field a random size (or edge width) between smallest and largest.

### `resolutionSweep(resolutions=None, runs=5, seed=0, chart=True)`

resolutionSweep() runs Louvain at a range of resolutions (0.25 to
4) to show communities at every scale, past modularity's resolution
limit: for each, the number of communities, the modularity (at
resolution 1), the stability (mean NMI between `runs` runs with
different seeds; 1 = every run agrees) and the change from the
previous resolution (1 - NMI; 0 = the same communities). Resolutions where stability is high and
the change small are robust scales; louvainClusters(resolution=r)
then keeps one. resolutions= your own list. chart=true also plots
stability and communities against resolution.

### `reverseEdges(seq=None)`

reverseEdges() turns every directed edge around (Pajek's Transpose);
reverseEdges(seq) only those edges. Fields are kept; undirected edges
stay as they are. Returns the new edges; undo() turns them back.

### `ricciLayout(iterations=10, length=50)`

ricciLayout() lays the graph out by Ricci flow (Ni et al. 2019): each
round, every edge's length changes by its Ollivier-Ricci curvature
(see the ricci field), so bridges between groups stretch and edges
inside groups shrink; after `iterations` rounds the lengths are laid
out by stress. Communities come apart, joined by long ties. The final
lengths go in the edge field ricciflow (average 1), e.g.
(ricciflow > 2).color = red marks the stretched bridges. Direction
and weights are ignored; it solves one small transport problem per
edge per round, so it suits graphs up to a few thousand edges.

### `richClub(normalized=True, trials=5, seed=0, show=True)`

richClub() asks whether the well-connected nodes are densely linked
to each other: for each degree k, the rich-club coefficient is the
density of the links among nodes with degree > k. normalized=True
divides it by the same coefficient in degree-preserving random
networks (averaged over `trials`): above 1 = a rich club (hubs prefer
each other, as in airline or scientific elites), below 1 = hubs avoid
each other. Prints a table and returns {k: value}.

### `robustness(orders=('random', 'degree'), trials=5, seed=0, show=True, target=0.5, edges=False, measure='largest', second=False)`

robustness() asks how the network falls apart as nodes fail: for
each way of removing nodes it gives the share of nodes still in the
largest connected piece after removing each share of them, and plots
the curves. orders: "random" (failures; averaged over `trials`
random orders), "degree", "betweenness" or "pagerank" (attacks,
ranked once at the start), "adaptive" or "adaptive degree", "adaptive
betweenness", "adaptive pagerank" (ranked again as nodes go), "ci",
"corehd" (as in dismantle), or a node field (highest first). The
graph isn't changed. Returns {order: [(removed share, largest-piece
share), ...]} and prints, for each order, the robustness R (the
mean largest-piece share over all removals, Schneider et al. 2011;
0.5 at best, lower is more fragile) and the share removed at which
the largest piece drops below target= (half). Many real networks
shrug off random failures but break quickly under attack.
second=true also charts the second-largest piece, dashed: it peaks
where the network breaks apart. measure="efficiency" charts global
efficiency (mean 1/distance over pairs, as a share of its starting
value) instead of the largest piece, at 40 points. edges=true attacks links instead: orders
"random", "betweenness", "adaptive betweenness" (edge betweenness)
or an edge field, against the share of links removed.

### `roleClusters(count=4, seed=0, name='role_class')`

roleClusters(count=4) groups nodes by the part they play in the
graph's structure (GraphWave signatures, as roleEmbed, grouped by
k-means): hubs with hubs, bridges with bridges, peripheral nodes with
each other, wherever they are. Unlike communities, a role's nodes
need not be connected. Stores role_class (0 = the largest role) and
returns the roles, largest first; colorize(role_class) shows them.
similarTo(v, method="role") ranks the nodes most like one node.

### `roleEmbed(dims=8, name='role')`

roleEmbed(dims=8) gives every node coordinates that describe its
position in the graph's structure rather than where it is: nodes
playing the same part (the hubs of different clusters, bridges,
leaves on the periphery) get close coordinates even when they are far
apart. GraphWave (Donnat et al. 2018): how heat placed on a node
spreads over the graph, summarized and reduced to `dims` principal
components, stored in fields role0, role1, ... (name= another prefix).
embed() instead puts nodes that are near each other close together.
Up to 2000 nodes; direction and weights are ignored.

### `rolxRoles(count=None, iterations=3, seed=0, name='rolx')`

rolxRoles() finds structural roles that explain themselves (RolX,
Henderson et al. 2012, as in SNAP): every node is described by
ReFeX features (degree, edges inside and leaving its ego network,
and the totals and means of its neighbors' features, recursively
for up to `iterations` rounds, dropping near-duplicates), and those
are split by non-negative matrix factorization into roles. Each node
belongs to every role in some share: its main role is in field rolx
(0 = the largest role) and its shares in rolx0, rolx1, ... (0..1,
summing to 1), so pieChart([rolx0, rolx1, rolx2]) draws them.
count=None picks the number of roles (2..8) by minimum description
length; or give it. Each role is explained by the features where its
members are well above or below the graph's average, with a tag
(hub, clique member, peripheral, bridge) when clear. Returns the roles,
largest first (.explain, .memberships, .features); colorize(rolx).
Unlike roleClusters (GraphWave, hard clusters), roles are soft and
described. Direction counts only for in/out degree.

### `sampleGraph(n, method='forestfire', seed=0, name=None, seeds=None)`

sampleGraph(100) opens a sample of about 100 nodes of the current
graph in a new tab (keeping fields, positions and look; use() goes
back) and shows how it compares with the whole: nodes, edges, mean
degree, clustering and components. Methods (Leskovec & Faloutsos 2006):

```
"forestfire"  (default) burn outwards from a random node, following
              a geometric number of each reached node's links
              (mean 2.3, ignoring direction), restarting elsewhere
              when the fire dies; the sample keeps the edges among
              the burned nodes. Best at keeping degree and
              clustering shapes
"randomwalk"  walk from a random node, flying back to it with
              probability 0.15 a step (jumping to a new start if
              stuck); edges among the visited nodes
"nodes"       n nodes chosen at random and the edges among them
              (sparser than the original)
"edges"       random edges and their ends, until about n nodes
              (keeps only the chosen edges; favors hubs)
```

and the schemes of survey and measurement studies (Crane 2018, ch. 3):

```
"snowball"    from `seeds` random people, ask each for their
              contacts, then ask those, wave by wave, until about
              n nodes; the last wave isn't asked, so ties among
              its members are missing
"ego"         random egos, each with their contacts and the ties
              among those (the ego networks a survey collects)
"traceroute"  shortest paths from `seeds` random sources to random
              targets (as traceroute maps the Internet), keeping
              only the edges on the paths; it makes even a random
              graph's degrees look heavy-tailed
```

seeds: the number of starting points for snowball and traceroute
(default 1 and 3).

### `sbmClusters(count=2, degreeCorrected=True, restarts=5, seed=0, name='sbm_class')`

sbmClusters(count) divides the nodes into count groups by fitting a
stochastic block model by maximum likelihood (Newman, Networks,
section 14.4; Karrer and Newman 2011): the groups that make the
observed edges most probable. degreeCorrected=True (the default)
allows hubs and small nodes in the same group; the plain model
(False) tends to put hubs in one group and everyone else in another,
as on the karate club. Uses Kernighan-Lin passes of single-node moves
from `restarts` random starts and keeps the best. Stores the groups in
sbm_class (0 = largest; name= another field) and returns them, with
the fit's log-likelihood in .loglik.
count=None chooses the number of groups too, by minimum description
length (Peixoto 2013): the fit plus the cost of describing the model,
so more groups must earn their place; it tries 1 to sqrt(n) (at most
12), printing each one's description length (lower is better).
Edge direction and self-loops are ignored. Meant for networks of up to
a few hundred nodes.

### `scaleUp(filename=None, known=None, hidden=None, N=None, method='ratio', visibility=1.0, samples=1000, seed=None, id=None, name='netsize')`

scaleUp("survey.csv", known={"michael": 4000, "teachers": 9000},
hidden="drug_users", N=1000000) estimates hidden population sizes by
the network scale-up method, from answers to "how many X do you
know?". Each row of the table is a respondent (first column, or id=,
is the name) and becomes a node with its answers as fields; with no
filename the current graph's nodes and fields are used. known maps
answer columns to the true size of those groups, N is the whole
population, hidden is one column or a list. Each respondent gets
`netsize` (name=...), their estimated number of acquaintances:
N * (their known answers) / (sum of known sizes). A hidden group's
size is N * (its answers) / (all netsizes) with method="ratio"
(default, Killworth's estimate) or the average of each respondent's
own ratio with method="mean". visibility=0.7 (a number, or a dict per
hidden group) corrects for respondents not knowing that 30% of the
group's members are in it. Returns a table: one row per group, with
95% intervals from resampling respondents samples=1000 times (seed=
for repeatable ones); known groups are estimated from the others as a
check, and `overdispersion` near 1 means answers vary as much as
chance allows, well above 1 that the group is clustered.
Example: scaleUp("cookbooks/data/scaleup-SIMULATED.csv", known={"michael": 4800, "nurses": 9500, "postal_workers": 2200}, hidden="injects_drugs", N=1000000, seed=1)

### `secondOrderCentrality(weight='weight', name='second_order')`

secondOrderCentrality() rates nodes by how regularly a random walker
comes back to them (Kermarrec, Le Merrer, Sericola and Tredan 2011): each
node gets self-loops weighing (largest degree - its degree) so the walk
visits every node equally often in the long run, and the score is the
standard deviation of the time between visits. LOWER means MORE central:
a walker returns to a central node at steady intervals, to a peripheral
one in bursts. Computed exactly from the walk's fundamental matrix,
separately for each connected part (scores compare only within a part;
a lone node gets 0), up to MAX_DENSE nodes per part. Directions are
ignored; weight= names the edge weights. Stored in second_order
(name=...); returns the field.

### `segregationIndex(field, name='ssi')`

segregationIndex(field) measures how far ties stay inside the groups
given by field, three ways:

```
Freeman (1978)   one number for the network: 1 - (share of ties
                 across groups) / (the share expected if ties
                 ignored groups, given their sizes). 0: no
                 segregation, 1: no tie crosses, below 0: more
                 crossing than chance
Coleman (1958)   per group: how much more of its members' ties stay
                 inside than its size alone would give (the share
                 of other nodes in the group), scaled to -1..1
spectral         per node (Echenique and Fryer 2007): within each
                 group, a node is segregated when most of its ties
                 go to group members who are themselves
                 segregated; the leading eigenvalue of the
                 within-group tie matrix, rows divided by each
                 node's degree, shared over the component as its
                 eigenvector. Stored in the node field `name`;
                 0 for nodes without ties inside their group
```

Directed ties count from their sender; nodes without a value are left
out. Prints Freeman's index and returns a table per group: nodes,
within (share of ties inside), expected, coleman and ssi (the group's
mean spectral index).

### `sendMessage(*path, at=0, duration=1, color=None, size=None)`

sendMessage(a, b) sends a message (a small dot) from node a to node
b along the edge between them, or along a shortest path if they
aren't neighbors. It also takes an edge (node1 to node2), several
nodes or edges in order, or a path: sendMessage(shortestPath(v1, v9)).
at= when it leaves (seconds), duration= the time per edge; color= and
size= (default: from the theme and the nodes). The page plays the
messages, with a bar to pause, scrub, change speed or loop; see also
playMessages, pauseMessages, messageTime and clearMessages. E.g. a
broadcast, one hop a second:

```
for n in v1.getNeighbors(): sendMessage(v1, n)
```

Returns the message (.start, .duration, .color, .size; .end is when
it arrives).

### `setApiKey(key=None, provider=None, remember=False)`

setApiKey("…") sets the key for the language model GUESS uses to
help write code; provider= switches provider too ("anthropic",
"openai", "ollama", "lmstudio" or "custom"). The key stays in this
page (remember=true keeps it in this browser) and is blanked out
wherever the code is shown or kept. With no key, it opens Edit →
Settings to type it there instead. On the dev server, a key in .env
(ANTHROPIC_API_KEY, OPENAI_API_KEY) is used without setting one.

### `setDirected(seq, directed=True)`

setDirected(edges) makes these edges directed, from their first node
to their second; setDirected(edges, false) makes them undirected.
Fields are kept. Returns the new edges; undo() turns them back.
(toDirected and toUndirected change every edge, merging pairs.)

### `setTimeLimit(seconds=0)`

setTimeLimit(30) stops any console run that takes longer than 30
seconds, as if you had pressed Stop; setTimeLimit(0) (or no argument)
removes the limit. Layouts stop where they are and keep their
positions. Calls into compiled code (igraph, numpy, Graphviz) only
notice the stop when they return. For one command, use
`with timeLimit(10):` instead. This session only.

### `settings()`

settings() opens Edit → Settings (the language model and other preferences).

### `sharedItemGroups(field=None, members=None, items=None, minMembers=3, minItems=2, name='shared_group')`

sharedItemGroups(kind, "person", ["phone", "address"]) finds groups
of at least minMembers nodes that ALL link to the same at least
minItems items: complete bipartite cores, such as three people
sharing the same two phones, or (on the web) pages that all link to
the same few sites. field splits nodes into kinds: members are the
nodes whose value is `members` (default: the first value when there
are two), items those of the value(s) `items` (default: every other
value). With no field, a directed graph's sources are members of the
nodes they point to (Kumar et al.'s trawling), and an undirected
graph's nodes are members of their neighbors. Only maximal groups
are kept: adding a member or an item breaks them. Marks the field
shared_group (0 = the biggest group, -1 = none; a node in several
keeps the biggest) and shared_group_role ("member" or "item"), and
returns a table, biggest first; pointing at a cell shows the group.
Apriori search (as SNAP's trawling): stops past 200,000 candidate
item sets, so very large cores need higher minimums.

### `shortcutNodes()`

Repeatedly replace degree-2 nodes by an edge between their neighbors.
If the neighbors are already joined the node just goes, which can
leave new leaves. Returns [removed, added]; removed holds the nodes
and their edges.

### `showChart(chart, title=None, inline=False)`

showChart(chart, title=None) shows an Altair chart in the dock (a cell
whose value is a chart does this by itself). Hovering a mark highlights
its nodes, clicking selects them, right-click opens the element menu;
interval selections (brushes) select what they cover. inline=true
draws it in the console under the cell instead (as chart >> inline).

### `showGroupsAs(kind='node', groups=None, **options)`

showGroupsAs("pie", by=dept) draws every collapsed group (or just
groups=...) as a pie of its members' values of dept; "thumbnail" as a
small drawing of its members and links; "hull" as the shape around
its members, where they were; "matrix" as an adjacency matrix (as
matrixGroup); "node" as a plain node again. groupRepresentations() lists
them all; groupRepresentation() adds your own. Without groups=, matrices
keep their matrix (unless "matrix" is asked for).

### `showMotifs(size=3, trials=0, seed=0, directed=None, name=None, panel=False, side='right')`

showMotifs(4) draws every connected pattern of 4 nodes (3 to 6
undirected, 3 or 4 directed) as a small graph in a grid, in a new tab,
each labeled with how often it occurs in the network as an induced
subgraph (igraph's RAND-ESU), and its name when it has one. trials=20
adds each count's z-score against that many degree-keeping rewirings
(as motifCensus does), and colors the patterns by it: red far more
common than chance, blue far rarer. Patterns are in igraph's
isomorphism-class order, so grids of different networks line up. The
nodes of each pattern carry `motif` (its id), `count` and `z`. use()
goes back. Returns the rows, as motifCensus does, each with the
drawn pattern in "pattern": showMotifs(4) >> table lists them, and
pointing at a row highlights its pattern (clicking shows it).
panel=true shows the patterns in a gallery panel instead, beside the
network, which stays as it is (side="bottom": in a row under it).

### `showSource(obj, show=True)`

showSource(command) shows the Python code of a GUESS command, and
showSource(field) the code that computes a computed field such as
showSource(pagerank) or showSource(betweenness), with the file and line it
comes from, in a window with a Copy button (to start your own version).
A short wrapper is followed into the helpers it calls. Many measures
hand the work to igraph or networkx when they can: the code shows where,
and a note says which library ran. show=false prints the code instead.

### `signedClusters(count=2, sign='sign', alpha=0.5, restarts=20, seed=0, name='signed_class')`

signedClusters(count) divides a signed network (an edge field `sign`,
positive for friendly ties and negative for hostile ones) into `count`
groups as balanced as possible (Doreian and Mrvar 1996): it minimizes
alpha x (negative ties inside groups) + (1 - alpha) x (positive ties
between groups), weighted by |sign|, by moving nodes between groups from
`restarts` random starts. 0 error: a perfectly balanced (count-clusterable)
network. structuralBalance() is the two-camp test. Stores signed_class
and returns the groups; the error is printed and kept as .error.

### `signedTriads(sign='sign', trials=0, seed=0, test='auto')`

signedTriads() counts the triangles of a signed network (an edge
field of +1/-1 or "+"/"-") by their signs and says which are more or
less common than chance (Leskovec, Huttenlocher & Kleinberg 2010).
test="balance" (undirected graphs) counts +++, ++-, +-- and ---
triangles and compares each with the count expected if the same
share of positive edges were placed at random: surprise is that
difference in standard deviations (above 2 or below -2 is unlikely
by chance). Balance theory ("the enemy of my enemy is my friend")
predicts +++ and +-- above chance, ++- and --- below. trials=100
shuffles the signs that many times instead of using the formula.
test="status" (directed graphs) looks at each link A -> B in the
context of every X linked to both (16 kinds of context: direction
and sign of A-X and X-B). Status theory reads A +> X as "X is above
A" and A -> X negative as "X is below A"; it predicts the sign of
A -> B against A's usual share of positive links (generative
surprise) and B's usual share of positive links received (receptive
surprise). Each row says whether balance and status got that context
right. Pointing at a count shows the edges.

### `significanceClusters(runs=3, initial=None, seed=0, name='significance_class')`

significanceClusters() finds communities that maximize significance
(Traag, Krings & Van Dooren 2013): for each community, how unlikely its
density is in a random graph as dense as the whole one, summed. Unlike
modularity it has no resolution limit, so small dense groups are kept
apart in big networks, and it tends to find more, smaller communities.
Edge weights are ignored. It refines modularity's answer and `runs`
(3) runs from single nodes and keeps the best; initial=field also
refines an answer you have (initial=leiden_class). Stored in
significance_class (name= another).
Example: significanceClusters(initial=louvain_class)

### `simRank(node=None, count=10, decay=0.8, iterations=10, name='simrank')`

simRank(v1) scores how alike every node is to v1 by SimRank (Jeh and
Widom 2002): two nodes are alike when their neighbours are alike, so
two papers cited by similar papers match even if no paper cites both.
A node is 1 alike with itself; each step away multiplies by decay
(0.8). Directed edges use in-neighbours (who points at the node, e.g.
who cites a paper); undirected edges use all neighbours. Repeats the
update `iterations` times (10: the scores are then within
decay^11, about 0.09 at 0.8, of their limit, and the order settles
sooner). Stores each node's score against v1 in the field simrank
(name= another; 0 for v1 itself) and returns a table of the `count`
most alike nodes. simRank() with no node returns the `count` most
alike pairs instead. Up to 5000 nodes (it keeps every pair's score).

### `simulateERGM(fit, seed=0)`

simulateERGM(fit) replaces the graph's edges with a network drawn from
the fitted model, keeping the nodes and their positions, so you can
see what the model thinks networks like this look like; undo() brings
the real edges back. For a tergm(...) fit it draws the next step from
the current graph: ties form and persist by the fitted models.

### `situationAwareness(interaction=None, proximity=None, similarity=None, alpha=1.0, beta=1.0, delta=1.0, gamma=1.0, mu=1.0, agent='agent', name='awareness')`

situationAwareness() is ORA's shared situation awareness (Graham
2005): for each pair of agents

```
SSA(i,j) = alpha e(i)e(j) + beta P(i,j) + delta S(i,j)/(gamma d(i,j)) + mu [i and j both ways linked]
```

e eigenvector centrality and d distance in the interaction network
(agent ties with relation == interaction, default all), P and S the
agent ties whose relation is proximity= and similarity= (none if
not given). The node field `awareness` is each agent's row sum / the
largest; returns {"network": mean awareness, "dyad": matrix, "agents": nodes}.
ORA does not publish default weights: they are 1.

### `skitter(field)`

Nodes around a circle ordered by field; radius shrinks with outdegree.

### `smallWorld(trials=10, seed=0)`

smallWorld() compares the network with random ones of the same
degrees (degree-preserving rewiring, averaged over trials): its
clustering C and characteristic path length L against theirs, and
the small-world index sigma = (C/C_random) / (L/L_random)
(Humphries and Gurney 2008); above 1, and clearly so, means
clustered like a lattice yet as short as a random graph. Unweighted;
L is measured within the largest connected piece. Returns {"C",
"L", "C_random", "L_random", "sigma"}.

### `snapGroups(by=None, k=10, name='snap_class', show=True)`

snapGroups(dept, k) groups nodes by a field and then by how they
connect (k-SNAP, Tian et al. 2008): it starts from the groups of `by`
(a field or list of fields; None: one group) and repeatedly splits
the group whose members disagree most about linking to some other
group, into those with a tie there and those without, until there
are k groups or every member of a group links to the same groups.
Writes the group number to snap_class (name= another), prints each
group with its values and the groups it links to, and returns the
field. collapseBy(snap_class) then draws the summary. Direction is
ignored.

### `socialRelations(weight=None, edges=None, covariates=None)`

socialRelations() fits Kenny's social relations model: every
directed value y_ij = mean + sender effect of i + receiver effect of j
+ a relationship part. It says how much of the variation comes from
who is sending (some people name many others), who is receiving (some
are named by many) and the particular pair. Sender and receiver
effects are stored in srm_sender and srm_receiver. Prints the variance
of each part and its share of the total, the generalized reciprocity
correlation (do people who send much also receive much?) and the
dyadic reciprocity correlation (beyond that, is a pair's i->j value
matched by j->i?).

Without weight= a value is 1 if there is an edge i->j and 0 if not;
weight= an edge field uses its value (parallel edges add up). An
absent edge always counts as 0, never as missing. An undirected edge
counts in both directions. edges= uses only those edges, e.g.
edges=(relation == "advice"); every node still takes part.
covariates=[age, dept] first regresses the values on node fields (a
number gives a sender term, a receiver term and the absolute
difference; text gives "same value") and decomposes what is left.
Estimates are the ANOVA ones of Warner, Kenny and Stoto (1979) for a
single group; a variance estimate can come out negative, which means
"about zero".
Example: r = socialRelations(edges=(relation == "advice"))

### `sortBy(*d, descending=False)`

sortBy(field) or sortBy(seq, field), smallest first;
descending=true for largest first.

### `spectralLayout()`

spectralLayout() places the nodes by the eigenvectors of the
normalized Laplacian with the smallest non-zero eigenvalues (Hall 1970;
Pajek's Layout/EigenValues): connected nodes land close and clusters
separate, with no randomness. Each component is laid out on its own,
then they are packed (binPackLayout). Exact eigenvectors: up to a few
thousand nodes.

### `spectrum(matrix='laplacian')`

spectrum() returns the eigenvalues of the graph Laplacian L = D - A,
smallest first; spectrum("adjacency") those of A (largest first),
spectrum("normalized") of the normalized Laplacian I - D^-1/2 A D^-1/2.
Direction and weights are ignored (edges count once each way). The
Laplacian has as many zero eigenvalues as the network has
components; the second smallest is the algebraic connectivity.

### `spread(seeds, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, steps=100, seed=0, show=True, immune=None, weight=None, waning=0.05, sigma=0.5, duration=None)`

spread([v1, v2], model="SIR") simulates something spreading from
the seed nodes, one step at a time:

```
"SI"         each step, every infected node infects each susceptible
             neighbor with probability beta
"SIR"        the same, and each infected node recovers (and can't be
             infected again) with probability gamma
"SIS"        the same, but recovered nodes can be infected again (no
             immunity): the infection can settle at an endemic level
"SIRS"       SIR, but immunity wanes: each recovered node becomes
             susceptible again with probability `waning` per step
"SEIR"       SIR with a latent stage: newly infected nodes are Exposed
             and become infectious with probability `sigma` per step
"cascade"    independent cascade: a newly active node gets one chance
             (probability beta) to activate each neighbor
"threshold"  a node becomes active when at least `threshold` of its
             neighbors are (complex contagion: ideas, adoption)
```

duration=k makes every infection last exactly k steps (instead of
recovering with probability gamma); SIR is then exactly bond percolation
with transmissibility T = 1 - (1 - beta)**k.
Directed edges are followed in their direction. immune=nodes can't be
infected (vaccinated, say: state V). weight=field makes long contacts
riskier: beta is then the chance per unit of weight, so an edge of
weight w transmits with chance 1 - (1 - beta)**w per step. Stores
`infected_at` (the step a node was reached; -1 = never), `state`
(S, E, I, R or V at the end), `infected_steps` (steps spent
infected, e.g. for SIS prevalence by degree) and `infected_by` (the
name of the node that first passed it on; "" for seeds and the
threshold model), plots how many are in each state at each step, and
returns those counts. Replay it with showTime(t, infected_at), or
watch it pass from node to node:

```
for n in infected_by != "":
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
```

outbreaks() repeats it many times.

### `stableMatching(field, prefer='weight', preferBack=None, proposers=None, highest=True)`

stableMatching(kind) pairs the two sides so that no two nodes would
both rather be with each other than with their partners (Gale and
Shapley 1962; the stable marriage problem). Each node ranks its
partners in the network by the edge field prefer= (higher first;
highest=false for ranks, lower first); preferBack= gives the other
side its own ranking field. proposers= names the side that proposes
(default the field's first value); the result is the best stable
matching for that side. Returns the matched edges.

### `State(**values)`

State(t=0, timer=None): values that functions (button handlers, timer
steps) share and change, read and set as attributes: sim.t += 1. Any
attribute can be added later (sim.best = v1).

### `stateGallery(states=None, captions=None, title='Saved states', side='bottom', columns=None, images=False, pictures=False, changes=True)`

stateGallery() shows the saved states as a film strip: a small
drawing of each, as saved (positions, colors), in one long row under
the graph. Pointing at a node in a frame picks out the same node in
every frame and in the graph, so you can follow it through time;
clicking a frame morphs to that state. states= the names (all saved
states by default, in the order saved); captions= a line under each
frame, a list or {state: text}. side="right" puts the frames in a
grid down the right instead (columns=1: one per row); images=true
draws them as pictures (lighter for big graphs, but nodes in them
can't be pointed at). changes=true (the default) marks in each frame
what is new since the frame before (ringed in green) and leaves faint
red ghosts where nodes left; the caption counts them (+5 −2 nodes). pictures=true opens the older gallery of
full-size pictures drawn by the display itself (what
bestLayout(gallery=true) shows).

### `statsOverTime(time=None, steps=10, measures=('nodes', 'edges', 'density', 'giant', 'diameter', 'clustering'), states=None, show=True)`

statsOverTime(year) measures the graph as it grows: at `steps`
times from the first to the last value of a numeric or date field
(an edge field: an edge counts from its time, a node from its first
edge; a node field: a node counts from its time, an edge once both
ends are there), it takes everything up to then and measures nodes,
edges, density, giant (share of nodes in the largest connected
piece), diameter (effective diameter: hops within which 90% of
connected pairs lie; from 200 sampled nodes on snapshots over 400
nodes) and clustering (average local clustering). With no field it
uses existence ranges (addRange; a range's start is when an element
appears), or saved states: statsOverTime(states=true) measures every
saved state (or name some: states=[1999, 2000]). Plots the measures
and, when nodes and edges are both measured, prints the
densification exponent a in edges ~ nodes^a (Leskovec et al. 2005:
a > 1, average degree grows as graphs grow, and the effective
diameter often shrinks). Direction is ignored. Returns the rows.

### `strahler(root=None, name='strahler_number')`

strahler() gives each node its Strahler number, how branched the part of
the graph hanging below it is (Horton 1945, Strahler 1952): a leaf is 1, a
node takes its largest child's number, plus one when two children share
that largest number. Big numbers mark the trunk, small ones twigs, so it
is a good size or color for exploring big trees (Auber 2002). On a
directed acyclic graph the children are a node's successors. Any other
graph is read as a tree: a breadth-first spanning tree of each connected
part, rooted at root= (a node) or else at the middle of its longest
shortest path (the center, for a tree); edges outside that tree are
ignored. Stored in strahler_number (name=...); returns the field.

### `straightenEdges()`

straightenEdges() makes every edge straight again: no arcs (arc = 0,
from lombardiEdges), no bends (from edge routing or bundleEdges) and no
curves (curvedEdges(true)). Parallel edges between the same two nodes
still curve apart, so each stays visible.

### `strengthClusters(name='strength_class')`

strengthClusters() finds groups by cutting weak edges (Auber, Chiricota,
Jourdan and Melancon 2003): edges are ranked by edgeStrength, every edge
weaker than a threshold is dropped, and the connected parts that remain
are the clusters. The threshold is the one giving the highest
modularity (the paper uses the MQ measure; modularity is the usual
score elsewhere in GUESS). Stores strength_class (0 = largest; name=
another field) and returns the clusters.

### `structuralBalance(sign='sign', name='camp')`

structuralBalance(sign) tests a signed network (an edge field of +1/-1,
or "+"/"-") for structural balance: every cycle has an even number of
negative edges, so no triangle has exactly one or three. Harary's
theorem says a balanced network splits into (at most) two camps with
positive edges inside and negative edges between; the node field `camp`
(0 or 1) gets that split, or for an unbalanced network one that follows
a spanning tree. Returns {"balanced": ..., "unbalanced": [(a, b, c), ...]
(triangles with an odd number of negative edges), "frustrated": [edges
that disagree with the camps]}. Direction is ignored.

### `structures(k=10, method='greedy', panel=False, collapse=False, side='right', name='structure', show=True)`

structures() summarizes the network as a short list of familiar
shapes (VoG, Koutra et al. 2014): cliques and near cliques, stars,
chains, and bipartite cores (full or near). Candidates come from
repeatedly removing the biggest hubs (SlashBurn): each hub's
neighborhood, and the pieces that break off. Each is labeled with the
shape that describes it in the fewest bits, and a shape is kept only
if it makes the description of the whole network (shapes plus their
missing and extra edges) shorter: minimum description length.
method="top" keeps the k best by their own saving instead. Returns
the first k shapes as rows (type, nodes, size, bits saved, and the
parts: hub and spokes, left and right sides of a core, or a chain's
order), largest saving first; each node's first shape goes in the field structure
(name= another; -1 for none). panel=true draws them in a gallery
(click one to select it); collapse=true folds each into one node.
Direction is ignored.

### `superFriends(min=1, weight=None, name='superfriends')`

superFriends(min) counts each node's super friends (ORA): others
it has strong ties with in both directions, each way weighing at least
`min` (by weight= an edge field, else the number of edges; an
undirected edge counts both ways).

```
superFriends()                 # reciprocated ties
superFriends(5, weight=freq)   # at least 5 messages each way
```

Stored in superfriends (name= another) and returned.

### `supergraph(lossless=True, name='supernode', collapse=False, seed=0, show=True)`

supergraph() compresses the network into supernodes (groups of
nodes), superedges (every pair across two supernodes, or inside one,
is linked) and corrections (edges to add or remove), merging nodes
two steps apart while the total shrinks (minimum description length;
Navlakha et al. 2008). With the corrections it rebuilds the network
exactly; lossless=false drops them and reports how many pairs the
summary gets wrong. Writes each node's supernode to supernode (name=
another), prints the sizes, and returns a dict: supernodes (sets of
two or more nodes), superedges (pairs of supernode numbers), add and
remove (pairs of nodes). collapse=true folds supernodes of two or
more nodes into meta-nodes (or collapseBy(supernode, smallest=2)).
Direction is ignored.

### `surpriseClusters(runs=3, initial=None, seed=0, name='surprise_class')`

surpriseClusters() finds communities that maximize asymptotical
surprise (Traag, Aldecoa & Delvenne 2015): how much larger the share of
edges inside communities is than the share of node pairs inside them.
It also prints the exact surprise of the result (Aldecoa & Marin 2011:
-log10 of the chance that random edges put at least as many inside).
Like significance it has no resolution limit. Edge weights are ignored.
runs= and initial= as in significanceClusters. Stored in
surprise_class (name= another).
Example: surpriseClusters(runs=10)

### `taskCompletion(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

taskCompletion() asks whether the agents on each task of a
meta-network (see metaNetwork) have what it needs. Returns and prints:

```
knowledge (resource) task completion   share of tasks whose agents
    have all the knowledge (resources) they need
overall task completion   the mean of those two
knowledge (resource) negotiation   share of tasks that must borrow
    some (1 - completion)
knowledge (resource) under supply   missing items per task
```

A version is left out when its networks have no ties.

### `temporalCentrality(time, start=None, end=None, direction=None)`

temporalCentrality(time) measures every node by time-respecting
journeys that start at `start` (default: the first event) and end by
`end` (default: the last; for dates also a length, end="1d"):

```
temporal_reach        how many nodes it can reach in time order
temporal_closeness    how soon, on average over the other nodes:
                      1 - (arrival - start) / (end - start)
                      for those reached, 0 for the rest; 1 would
                      mean reaching everyone at once
temporal_betweenness  how many (source, target) earliest-arrival
                      journeys pass through it (one journey per
                      pair; ties go to the earlier edge)
```

Prints the mean temporal and static reach. A node met late in the
data has little time left, so its numbers are low: compare nodes
that were active over the same period, or set start=.

### `temporalMotifs(time, delta, show=True)`

temporalMotifs(time, delta) counts the 36 kinds of three-event
motifs in a temporal network (Paranjape, Benson, Leskovec 2017): three
edges, in time order, on two or three nodes, all within `delta` of the
first. `time` is a numeric or date edge field (for dates delta is in
days, or "12h", "30min", "2w"); each edge is one timestamped event, so
use parallel edges for repeated contacts. Prints the paper's 6 x 6
grid: M5,1 M5,2 M6,1 M6,2 are two-node motifs (e.g. M5,1 = a->b,
b->a, a->b ping-pong), M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6 are
triangles, the other 24 are stars. Undirected edges count as node1 ->
node2; self-loops and edges without a time are skipped; events at the
same time are taken in edge order. Returns the grid as 6 lists of 6
counts (grid[i-1][j-1] is M i,j). SNAP's fast counting algorithms:
time grows roughly with the number of edges, plus triangles.

### `temporalPath(source, target, time, start=None, end=None, direction=None)`

temporalPath(a, b, time) is the earliest-arriving journey from a to b
through contacts in time order (see temporalReach): its edges, in
order, or an empty list when b can't be reached. Each edge's time is
later than the one before.

### `temporalReach(source, time, start=None, end=None, direction=None)`

temporalReach(v1, time) asks whom v1 could reach through contacts
that happen in time order (each edge an event at its `time`, a
number or a date): v1 meets b, then b meets c later, and so on.
Starts at `start` (default: the first event) and stops at `end`
(default: the last; for dates also a length, end="1d"). Stores, for every node
reached, `arrival` (the earliest time it could have it) and
`reached_by` (the node it got it from; blank for the source and the
unreached), prints how many it reaches against how many a static
path reaches, and returns the nodes reached, earliest first.
Directed edges pass things in their direction; direction="in"
reverses them (a reply edge author -> parent passes news from the
parent), "both" ignores it.

### `tergm(formation, persistence, states=None, estimate=None, samples=500, interval=None, burnin=None, seed=0)`

tergm("edges + nodematch(dept)", "edges", ["s1", "s2", "s3"]) fits a
separable temporal ERGM (Krivitsky & Handcock 2014) to a network saved
at several moments (saveState): one model for which ties form between
one moment and the next (Form~ terms, fitted on the dyads that were
not tied) and one for which ties persist (Persist~ terms, on the dyads
that were). Each transition counts; node fields are read at the start
of each. states: the saved states in time order (default: all, in the
order saved). Terms and estimate= as in ergm. Returns the fit;
simulateERGM(fit) draws the next step from the current graph.

### `timeLimit(seconds)`

with timeLimit(10): forceLayout() runs the block for at most 10
seconds, then carries on after it: a layout keeps the positions it
reached, a simulation or an ERGM fit stops where it is. Works in
scripts too. Long-running commands notice the limit when they report
progress, so a single call into compiled code (igraph, numpy,
Graphviz) runs to its end first. setTimeLimit(s) limits every
console run instead.

### `toDirected()`

toDirected() replaces every undirected edge by two directed edges,
one each way, with the same fields (Pajek's Edges to Arcs). undo()
goes back.

### `toUndirected(combine='sum', weight='weight')`

toUndirected() makes every directed edge undirected, merging a -> b
and b -> a (and parallel edges) into one edge whose weight is the
"sum" (default), "max", "min" or "mean" of theirs (Pajek's Arcs to
Edges). Other fields come from the first edge. undo() goes back.

### `tourReset()`

tourReset() puts the tour's sample graph back as each tour step expects:
removed people and ties come back, and colors, sizes, labels and legends go
back to how they were when the tour started, and the whole graph is in view.
Positions stay.

### `trackCommunities(field, states=None, threshold=0.3, name='community_track', show=True)`

trackCommunities(community) follows the groups of a node field
(communities, clusters) through saved states (saveState; all of them
in order, or states=[...]). Groups of consecutive states are matched
when their Jaccard similarity (shared nodes / all their nodes) is at
least `threshold` (Greene et al. 2010). Each matched group gets an
event: continue, growth or shrink (one to one), merge (several
groups become one), split (one becomes several); unmatched groups
are a birth or, in the earlier state, a death. Each community keeps a
stable id across states: the closest match inherits it, the rest get
new ones. The ids are stored in the node field `name` (community_track)
in every state (community_track[2000], and loadState/morph show them)
and, for the latest state, on the graph now: colorize(community_track)
colors a community the same in every state. Prints the events
(pointing at a community shows its nodes), plots community sizes
across states and returns the events.

### `travelingSalesman(stops=None, weight='weight', cycle=True)`

travelingSalesman(stops) finds a short route that visits every node
in `stops` (default: all) and returns to the start (cycle=False: an
open path), traveling along the graph's edges with `weight` as the
length (missing = 1); a stop can be passed through more than once.
It's an approximation (Christofides' algorithm on undirected graphs,
a greedy method otherwise), fine for planning, not a proof of
optimality. Returns the route's nodes and edges in order; .length
holds its total length.

### `treemapLayout(size=None, root=None)`

treemapLayout() draws the graph as a squarified treemap (Bruls et al.
2000) of its breadth-first spanning tree (from the best-connected node
of each component, or from root): every node becomes a rectangle, each
leaf a cell with an area set by the node field size (default 1 each)
and each inner node a header bar across the top of the box holding its
subtree. Node widths, heights and shapes are changed; edges are left
as they are (hide them for a plain treemap).

### `trophicLevels(name='trophic')`

trophicLevels() computes each species' prey-averaged trophic level
(`trophic`, name= another field: 1 for species that eat nothing in the
web, otherwise 1 + the mean level of what it eats), `omnivory` (the
spread of its food's levels: 0 = eats on one level) and `role`
(basal: eats nothing here; top: nothing eats it; else intermediate).
Prints a summary and returns the trophic field.

### `tutteLayout(outer=None)`

tutteLayout() draws each connected component as a Tutte barycentric
embedding: an outer cycle is pinned evenly on a circle and every other
node sits at the average of its neighbors (planar, 3-connected graphs
come out with no crossings). The cycle is the largest face of a planar
embedding when the component is planar, else a long cycle found by
depth-first search from the best-connected node;
tutteLayout(outer=[a, b, c, ...]) pins those nodes, in that order, instead.
Components without a cycle (trees) keep their layout.

### `twoColor(name='side')`

twoColor() splits a two-mode network into its two sides: each node
gets 1 or 2 in the field side (name= another), so every edge joins a
1 to a 2. Each connected piece is split on its own, its larger side
getting 1. For bipartiteLayout(side), project(side, 1),
twoModeStats(side) and the rest. Fails, showing an odd cycle, if the
graph isn't two-mode (see bipartize()).

### `twoModeCentrality(field, measure='degree', mode='dot', name=None)`

twoModeCentrality(kind, measure) stores a centrality normalized for a
two-mode network, where a node can only reach the other side directly
(Borgatti and Everett 1997): "degree" (partners / size of the other
side), "closeness", "betweenness", or "clustering" (Latapy et al.
2008: how much a node's partners are shared with nodes like it;
mode "dot", "min" or "max"). The field is named bi_<measure> (name=
another) and returned.

### `twoModeClusters(field, method='lpawb', weight=None, seed=0, name='twomode_class')`

twoModeClusters(kind) finds communities in a two-mode network by
Barber's bipartite modularity Q_B (2007), which only expects links
across the two sides: method "lpawb" (LPAwb+, Beckett 2016: label
propagation, then merging modules while Q_B rises; the default) or
"brim" (Barber's BRIM from random starts, seed=). weight= an edge
field. Each module holds nodes of both sides. Stores the module in
twomode_class (name= another), prints Q_B and returns the modules.

### `twoModeCore(field, k1, k2, name='twomode_core')`

twoModeCore(kind, k1, k2) finds the (k1, k2)-core of a two-mode network
(Ahmed, Batagelj et al. 2007): the largest part in which every node of the
first kind (the first value of field, in sorted order) has at least k1
neighbors and every node of the second at least k2. Ties within a kind
are ignored. Marks members with the boolean field twomode_core and
returns them; showOnly(twomode_core) shows the core.

### `twoModeStats(field, rows=None, weight=None)`

twoModeStats(kind) prints and returns the standard measures of a
two-mode network (Dormann et al. 2009), rows= naming the side counted
as U (default the field's first value), weight= an edge field for
the weighted ones:

```
connectance          links / (|U| |V|)
linkDensity          links / (|U| + |V|)
generality           links / |U| (mean partners of a U node)
vulnerability        links / |V|
webAsymmetry         (|V| - |U|) / (|U| + |V|)
clusteringLatapy     mean Latapy et al. clustering (shared partners)
clusteringRA         Robins-Alexander: 4 x 4-cycles / 3-paths
nodf                 nestedness (see nestedness())
spectralRadius       largest eigenvalue, also a nestedness measure
nicheOverlapU/V      mean Horn overlap of partners within a side
```

and, with weight=, interactionDiversity (Shannon H of the links),
interactionEvenness (H / ln(|U| |V|)) and H2' (specialization, 0..1).

### `typedMotifs(field, trials=20, seed=0, panel=False, side='right', show=True)`

typedMotifs(dept) counts triangles and open paths (two links sharing a
node, the third pair unlinked) by the values of a node field on their
nodes (typed motifs, Rossi et al. 2019): how many triangles have all
three nodes in one department, how many paths run A-B-A (B in the
middle) or A-A-B, and so on. trials=20 compares each count with the
field's values shuffled among the nodes that many times, keeping the
network as it is: z = (count - shuffled mean) / shuffled sd (taken as at
least 1, so a mix shuffling almost never makes needs more than a few
cases to stand out), so a large z
marks a mix of types far commoner than the types alone would give
(homophily at the level of triangles and paths); trials=0 just counts.
Nodes without a value are left out. panel=true draws the patterns in a
gallery beside the network (side="bottom": in a row under it), nodes
colored by type; clicking one selects the nodes in that pattern.
The table lists the 40 most unusual (all are returned), the panel 30.
Direction is ignored. Returns a row per pattern: {"motif", "types",
"count", "random", "sd", "z"}, most unusual first.

### `useModel(provider, model=None, url=None)`

useModel(provider, model) picks the language model: provider is
"anthropic", "openai", "ollama", "lmstudio" or "custom" (any
OpenAI-compatible server, with url= its address, e.g.
"http://localhost:8080/v1"). Without a model, the provider's first
one (if it has one we can name). E.g. useModel("ollama", "llama3.2").

### `walkDistance(source, method='commute', weight='weight', name=None)`

walkDistance(v) measures how far every node is from v for a random
walker, counting every route rather than only the shortest (the
electrical view of random walks, Doyle and Snell 1984):

```
"commute"     the expected number of steps to walk from v to the node
              and back (the default)
"resistance"  the effective resistance between them, treating each
              edge as a resistor of 1/weight; commute time is this
              times the total weight x 2
```

Two nodes joined by many routes are close even when no single path is
short, which makes it a semantic distance in word networks. Directions
are ignored. Nodes the walker can't reach get None. Stored in a field
named after the method (name=...); returns the field.

### `wordCloud(field, count=80, stopwords=None, minLength=3)`

wordCloud(field) shows the most frequent words in a text field as a
word cloud in the dock (as Gephi's Word Cloud plugin), sized by how
many times each occurs. Hovering a word lights up the nodes (or edges)
whose text contains it; clicking selects them. Common English words
are left out; stopwords=[...] adds more, count= sets how many words,
minLength= the shortest word kept.

### `workload(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

workload() gives each agent of a meta-network (see metaNetwork) ORA's
load measures as node fields:

```
actual_workload, knowledge_workload, resource_workload   the knowledge and
    resources its tasks use, / all the task requirements
potential_workload, knowledge_potential, resource_potential   the same
    if it did every task
cognitive_demand   ORA's emergent-leader score: the average of up to
    ten normalized terms (contacts, tasks, co-workers, resources,
    knowledge, what its tasks need, what it must negotiate for,
    task dependencies)
personnel_cost     ties from agents + its knowledge, resources and
    tasks, / the most it could have
```

Prints the top `count` agents by cognitive demand and returns the
cognitive_demand field.

### `zoomGroups(fields, show=None, at=None, smallest=2, transition=None, **options)`

zoomGroups(field) draws each group of nodes with the same value as
one node from far away; zooming in on a group opens it into its
members (it opens once its node is big enough on screen, so groups
near where you zoom open first). Clicking a group zooms in on it;
Shift+click selects its members. Only the display changes: queries,
undo and saved states still see every node.
A list of fields from coarse to fine nests them (zoomGroups([region,
country])), as does zoomGroups(louvainLevels()). show="hull" draws a
closed group as the shape around its members, with its name, and an
open one as a faint shape behind them (shape="box", "roundbox",
"ellipse" or "blob" instead of the convex hull); show= any representation
(show="pie", by=dept; see showGroupsAs) draws it as a node;
at=2 opens every group at zoom 2 instead (1 is the whole graph in
view); smallest= the fewest members a group needs (default 2).
transition="spread" moves the members out of a group as it opens
(and back as it closes); "fade" fades them in where they are, as the
group fades out. Hulls fade by default, other groups spread.
zoomGroups(None) turns it off.

### `zoomLimitBy(field, start=4.0, end=0.0, limit='labelzoom', transform='linear')`

zoomLimitBy(degree, 4, 0) sets each node's labelzoom from a numeric
field: the lowest value gets 4 (its label shows from 4x zoom in), the
highest 0 (always shown), the rest in between. limit= is "labelzoom",
"minzoom" or "maxzoom" (edges too, for an edge field); zoom is
relative to the whole graph in view. degree >> labelzoom(4, 0) is the
same. transform as in resize ("linear", "log", "sqrt", "rank").

## Undo, redo, history and logging

### `history()`

history() lists every command run this session, in order.

### `log(filename='session.py')`

Start recording every successful command (save with stopLog()).

### `redo()`

redo() re-applies the last command undone with undo().

### `saveHistory(filename='history.py')`

saveHistory("work.py") downloads every command run this session as a
script. Each cell starts with a `# %%` line: opening the file in GUESS runs
it as those cells again (execfile runs it as one script).

### `stopLog()`

Stop recording and save the log (offered as a download); replay with execfile.

### `undo()`

undo() reverses the most recent command that changed the graph, its
fields, states, hulls, legends or display settings (Ctrl/Cmd+Z outside
the code cell). Repeat to go further back (up to 50 steps); redo()
re-applies. Variables and downloaded files are not undone.

## Statistics, communities, filters and paths

### `averageClustering()`

The mean local clustering coefficient.

### `averagePathLength()`

Mean shortest-path length (hops, ignoring direction) over all connected pairs.

### `diameter()`

The longest shortest path (in hops, ignoring direction) between any two
connected nodes.

### `egoNetwork(node, depth=1)`

egoNetwork(node, depth=1): the node and everything within `depth` hops of
it (ignoring direction).

### `giantComponent()`

The nodes of the largest connected component (ignoring direction).

### `graphStats()`

Print a summary: size, density, degree, components, diameter, average
path length, clustering, transitivity, degree assortativity, reciprocity
(directed edges) and (if computed) modularity.

### `groupsOfSize(field, smallest, largest=None)`

groupsOfSize(field, smallest[, largest]): the nodes (or edges) whose
value of field is shared by at least smallest (and at most largest)
elements — e.g. drop
tiny communities with showOnly(groupsOfSize(louvain_class, 5)).

### `heatMap(node, start='#d7191c', end='#2c7bb6', middle='#8e5fbf', unreachable='#bdbdbd', spread=True, palette=None, name='hops')`

heatMap(node) colors every node by its distance (hops, ignoring
direction) from node: red at the node, through violet, to blue for the
farthest, gray if unreachable. The distance is stored in the hops
field (-1 if unreachable; name= another), which is returned.
spread=True (default) spaces the colors by how many nodes are at
each distance, so every band is visible; spread=False spaces them by
distance alone. start, middle, end and unreachable change the colors
(middle=None: a straight blend); palette= uses a color scale
instead, heatMap(v1, palette="magma_r") (see palettes). Gephi's
heat map tool.

### `interEdges(field)`

interEdges(field): edges joining nodes with different values of the field.

### `intraEdges(field)`

intraEdges(field): edges whose two endpoints share the field's value
(e.g. edges inside each community).

### `kCore(k)`

kCore(k): the nodes of the k-core — the largest subgraph in which every
node has at least k neighbors. E.g. showOnly(kCore(3)).

### `louvainClusters(resolution=1.0, seed=0, name='louvain_class')`

louvainClusters() finds communities by Louvain modularity optimization
(Gephi's Modularity statistic) using edge weights, stores each node's
community in the louvain_class field (0 = largest; name= another) and returns the
communities. louvainClusters() >> color colors by them. resolution > 1 gives more,
smaller communities; seed=None varies the result between runs.

### `modularity(field, resolution=1.0, twoMode=None)`

modularity(field): the modularity Q of the partition given by a node
field (e.g. modularity(dept), modularity(louvain_class)). resolution=
weighs the expected edges as in louvainClusters(resolution=): above 1
favors smaller communities. twoMode=kind gives Barber's bipartite
modularity Q_B instead (only links across the sides are expected;
weighted by the edge field weight if there is one), e.g.
modularity(twomode_class, twoMode=kind).

### `mutualEdges()`

Directed edges whose reverse edge also exists.

### `paint(node, color, depth=0)`

paint(node, color, depth=0) colors a node, and with depth=k everything
within k hops of it (Gephi's brush).

### `radius()`

The smallest eccentricity among nodes with at least one neighbor.

### `recompute(*fields)`

Computed fields (betweenness, pagerank, component, ...) recalculate
themselves when read after the graph has changed, so this is rarely
needed: recompute(pagerank, ...) forces it now (e.g. for a field you
had overwritten, which then follows the graph again); recompute() redoes
every computed field that has been used so far.

### `revealUpTo(step, field='born')`

revealUpTo(step) plays back a network's growth: nodes whose `born`
field (or field=) is at most step are shown and the rest hidden, and an
edge is shown once both its ends are (and, if edges have the field too,
once its own value is at most step). The way to animate a growing
network: build the final network first, give every node (and edge) the
step it arrives at, lay it out once, center(g.nodes) to fit the final
picture, then call revealUpTo(0), revealUpTo(1), ... from a timer, so
nodes appear where they will stay. Edges with a `died` field (as
makeGrowingNetwork's removed edges have) disappear again from that
step on. Returns the nodes and edges that arrive at exactly this step
(to highlight them).

### `setStyle(items, **fields)`

setStyle(items, color=red, size=20, style="diamond", width=3, ...) sets the
fields on every node and edge in items that has them: size sets a node's
width and height, width an edge's width (a node's width is its size), and
an edge skips node-only fields such as style. The Edit bar's Brush runs it.

### `shortestPath(source, target, weight=None)`

shortestPath(source, target): the nodes and edges of a shortest path
from source to target (following edge direction), or an empty set if
there is none. weight= an edge field read as each edge's length
(weight="weight", weight=km); None counts hops. E.g.
shortestPath(v1, v9).color = red

### `showAll()`

Make every node and edge visible again.

### `showOnly(seq, induced=False)`

showOnly(seq) hides every node and edge not in seq: a set of nodes
keeps the edges among them; a set with edges keeps just those edges
and their endpoints, plus any nodes listed (showOnly(shortestPath(a, b))
shows the path and nothing else). induced=true keeps every edge among
the shown nodes instead. Undo with showAll(). As subgraph does.

### `styleLike(items, source)`

styleLike(items, source) gives the nodes (or edges) in items the look of
source, a node (or an edge): color, outline, shape, size and label style
(an edge's color, width, line, arrowhead and label style). Names, labels
and other fields stay. New nodes and edges drawn in Edit mode take the look
of the last one edited.

## Clustering and generators

### `biComponentClusters(name='bicomponent_class')`

biComponentClusters(): the biconnected components (ignoring edge
direction), largest first. A cut node belongs to several; the field
bicomponent_class (name= another) holds the largest one it is in, and
-1 for nodes in none (isolated nodes).

### `edgeBetweennessClusters(count, name='edgebetweenness_class')`

edgeBetweennessClusters(count) splits the graph into `count`
communities with Girvan-Newman (removing the edges of highest
betweenness), stores each node's community in edgebetweenness_class
(0 = largest; name= another field) and returns the communities.

### `makeBarabasiAlbertRandom(*args, seed=0)`

makeBarabasiAlbertRandom(vert, edges, evolve): preferential attachment; starts from `vert` nodes and adds `evolve` nodes with `edges` edges each. The field `born` records the step each node and edge arrived (0 for the seeds), so revealUpTo(step) can replay the growth. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeEppsteinRandom(*args, seed=0)`

makeEppsteinRandom(nodes, edges, r): power-law graph by r rounds of degree-biased rewiring of a uniform random graph (Eppstein & Wang). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeErdosRenyiRandom(*args, seed=0)`

makeErdosRenyiRandom(nodes, p): each edge present with probability p. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeKleinbergRandom(*args, seed=0)`

makeKleinbergRandom(size, clust): Kleinberg small world on a size x size grid with one long-range edge per node, chosen with probability ~ distance^-clust; the fields gx and gy give each node's grid coordinates (for greedy routing by lattice distance). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeLattice1DRandom(*args, seed=0)`

makeLattice1DRandom(nodes, toroidal): a path (or ring if toroidal). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeLattice2DRandom(*args, seed=0)`

makeLattice2DRandom(size, toroidal): a size x size grid (torus if toroidal). seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeSimpleDirectedRandom(*args, seed=0)`

makeSimpleDirectedRandom(nodes, edges): uniform random directed graph. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `makeSimpleRandom(*args, seed=0)`

makeSimpleRandom(nodes, edges): uniform random undirected graph. seed= picks the random graph (the same seed gives the same graph; seed=None, a new one each time).

### `weakComponentClusters(name='weakcomponent_class')`

weakComponentClusters(): the connected components (ignoring edge
direction), largest first; each node's component is stored in
weakcomponent_class (0 = largest; name= another field).

## More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators

### `castField(field, type)`

castField(field, INTEGER) changes a field's type (INTEGER, DOUBLE,
BOOLEAN or VARCHAR) and converts its values: "12" becomes 12, 3.7
becomes 3, "yes" becomes true. Values that can't be converted are
counted and left empty. One undo step.

### `cliques(smallest=3, limit=1000)`

cliques(smallest=3) finds every maximal clique (a group where everyone
is linked to everyone, that no other node could join) with at least
smallest nodes, ignoring edge direction; largest first, up to `limit`.
largestCliques() gives just the biggest ones.

### `copyColors(fromGraph, field='name')`

copyColors("other") gives each node the color of the node with the
same name (or the same value of field=...) in another graph of this
session, so the same people look the same in both (Gephi's Node Color
Manager). Nodes with no match keep their color. One undo step.

### `evaluateLinks(method='adamic_adar', hide=0.1, seed=0, show=True, fields=None)`

evaluateLinks() tests how well predictLinks would have done: it hides
a share of the edges (hide=0.1), scores the unlinked pairs from what's
left, and reports precision (of the top-scored pairs, as many as were
hidden, how many are hidden edges) and AUC (how often a hidden edge
outscores a pair that was never linked; 0.5 is chance). The graph
isn't changed. method as in predictLinks, or "all" to compare them;
fields as in predictLinks, e.g. evaluateLinks(fields=[dept]) to see
whether the attributes help.

### `geoVectors(edges=None, lat=None, lon=None)`

geoVectors() stores each edge's compass bearing (degrees from north,
from node1 to node2) in `bearing` and its great-circle length in `km`,
and summarizes the edges (all, or the given ones): their mean length and
its standard deviation, and the resultant vector (the edges added up
as arrows, as east and north kilometres) with its size and bearing.
Latitude and longitude fields are found as geoLayout finds them, or
named: geoVectors(lat=y, lon=x). Returns the summary as a dict.

### `kBrace(k=2)`

kBrace(k) is the k-brace: what's left after repeatedly removing every
edge whose two ends have fewer than k neighbors in common (an edge's
embeddedness), ignoring direction. Weakly embedded ties go; the dense
core stays. showOnly(kBrace(2)) shows it. (It equals the (k+2)-truss:
each remaining edge lies in at least k triangles.) Returns the edges.

### `makeBarabasiAlbertAging(n, m, aging=1.0, seed=0)`

makeBarabasiAlbertAging(n, m, aging=1) grows a preferential-attachment
network in which old nodes lose their appeal: each new node links to m
existing ones, chosen with probability proportional to degree x
age^-aging (age in steps since the node arrived). aging=0 is plain
Barabási-Albert; larger values favor recent nodes (Dorogovtsev and
Mendes' model). The field `born` records the step each node and edge
arrived (0 for the starting clique), for revealUpTo.

### `makeGeometricRandom(n, radius, seed=0)`

makeGeometricRandom(n, radius) scatters n nodes in the unit square
and links every two closer than radius (a random geometric graph:
sensor and contact networks). Nodes are drawn where they fell.

### `makePowerlawCluster(n, m, p, seed=0)`

makePowerlawCluster(n, m, p) grows a scale-free network with
clustering (Holme and Kim): preferential attachment with m edges per
new node, each followed with probability p by a triangle-closing edge.

### `makeWattsStrogatz(n, k, p, seed=0)`

makeWattsStrogatz(n, k, p) replaces the graph with a Watts-Strogatz
small world: n nodes on a ring, each linked to its k nearest
neighbors, then each edge rewired with probability p (0 keeps the
ring lattice; 1 is close to random). Nodes are drawn on the ring.

### `mds(dims=2, weight=None, name='mds')`

mds(dims=2) places the nodes in `dims` dimensions by classical
multidimensional scaling of their shortest-path distances (hops; with
weight=... an edge field read as a distance), storing the coordinates
in fields mds1, mds2, ... (or name=...) and returning them as a list.
Unreachable pairs count as one more than the longest distance.
scatterLayout(mds1, mds2) draws them. (mdsLayout() is different: it
scales edge weights, with every other pair at distance 1.)

### `readNames(filename, field='name')`

readNames("keep.txt") is the nodes whose name (or field=...) appears
in a text file: one per line, or separated by commas, semicolons, tabs
or spaces. showOnly(readNames("keep.txt")) keeps just them (Gephi's
FilterFromFile). Says how many listed names matched no node.

### `weightedBridging(weight='weight', name='wbridging')`

weightedBridging() is bridging centrality for weighted networks: a
strong tie (big weight) counts as a short one (distance 1/weight), so
shortest paths prefer strong ties. Stores weighted betweenness (raw,
direction ignored) x bridging_coef in `wbridging` (or name=...). Edges
with weight 0 or less are left out. The weighted betweenness on its
own is the computed field `wbetweenness` (normalized, following
direction).

## More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities

### `chineseWhispersClusters(iterations=20, weight='weight', seed=0, name='cw_class')`

chineseWhispersClusters() finds communities by Chinese Whispers
(Biemann 2006): every node starts in its own class and repeatedly takes
the class with the most (weighted) ties among its neighbors. Fast and
parameter-free; the number of communities isn't chosen in advance.
Stores cw_class (0 = largest; name= another field) and returns the
communities. weight= is the edge field read as tie strength (None:
every tie counts 1); seed=None varies the result.

### `cliquePercolationClusters(k=3)`

cliquePercolationClusters(k=3) finds overlapping communities by
clique percolation (Palla et al. 2005): a community is a chain of
k-cliques that share k-1 nodes, so a node can be in several (and many
nodes are in none). Stores cpm_classes (e.g. "0;2"; "" for none) and
cpm_count; returns the communities, largest first. showOverlaps(...)
draws them.

### `dbscanClusters(fields=('x', 'y'), eps=None, minPts=4, name='dbscan_class')`

dbscanClusters() groups nodes that lie close together on screen with
DBSCAN (Ester et al. 1996): a cluster is a dense region (at least
minPts nodes within eps of each other), and nodes in sparse areas are
noise (dbscan_class -1). fields: numeric node fields to measure
distance in, by default the positions (x, y); e.g.
dbscanClusters((degree, pagerank)). Fields aren't rescaled, so give
them comparable ranges. eps=None picks it from the knee of the sorted
k-distance curve and prints it. Stores dbscan_class (name= another
field).

### `egoSplitClusters(resolution=1.0, smallest=2, seed=0)`

egoSplitClusters() finds overlapping communities by ego-splitting
(Epasto, Lattanzi and Paes Leme, KDD 2017): each node is split into
one copy per group of its neighbors that know each other (family,
work, school), each edge joins the right copies, Louvain clusters the
copies (resolution= as louvainClusters), and a node belongs to every
community one of its copies lands in. Unlike clique percolation,
every connected node gets at least one community. Communities of
fewer than `smallest` nodes are dropped. Stores ego_classes ("0;2")
and ego_count; returns the communities, largest first.
showOverlaps(ego_classes) draws them. Direction is ignored.

### `linkCommunities(threshold=None, smallest=2)`

linkCommunities() finds overlapping communities by clustering edges
(Ahn, Bagrow & Lehmann 2010): two edges sharing a node are similar when
their other ends have similar neighborhoods; edges are merged by
single linkage and the dendrogram is cut where partition density is
highest (or at similarity `threshold`, 0-1). Each edge gets link_class;
a node belongs to the communities of its edges (link_classes "0;3",
link_count). Communities of fewer than `smallest` edges are dropped
(link_class -1). Returns node communities, largest first.

### `mclClusters(inflation=2.0, expansion=2, loops=True, iterations=100, name='mcl_class')`

mclClusters() finds clusters by the Markov Cluster algorithm (MCL,
van Dongen 2000): random walks are expanded and then "inflated" until
flow stays inside clusters. inflation (1.2-5, default 2) sets the
granularity: higher gives more, smaller clusters. Uses edge weights;
loops=True adds self loops (recommended). Stores mcl_class (name=
another field).
Works on connected pieces of up to 3000 nodes.

### `mcodeClusters(degreeCutoff=2, scoreCutoff=0.2, haircut=True, fluff=False, fluffDensity=0.1, kCore=2, maxDepth=100, name='mcode_class')`

mcodeClusters() finds densely connected regions with MCODE (Bader &
Hogue 2003), made for protein complexes in interaction networks. Each
node is weighted by the density of the highest k-core of its
neighborhood; complexes grow from the heaviest seeds through
neighbors weighing at least (1 - scoreCutoff) of the seed's. Defaults
are the paper's: degreeCutoff 2, scoreCutoff 0.2, haircut (keep only
the 2-core) on, fluff (add dense neighbors, fluffDensity) off, kCore 2,
maxDepth 100. Stores mcode_class (0 = best scoring, -1 = in none;
name= another field) and
mcode_score (the node weight); returns the complexes, best first, and
prints their scores (density x size).

### `nonBacktrackingClusters(count=None, seed=0, name='nb_class')`

nonBacktrackingClusters() finds communities by spectral clustering
with the non-backtracking matrix (Krzakala et al. 2013): unlike the
adjacency or Laplacian, it keeps working in sparse networks right down
to the limit where communities can be detected at all, and the
number of its real eigenvalues outside the bulk says how many groups
there are (count=None uses that; count= forces one). Stores nb_class
(0 = largest; name= another field). Direction and weights are
ignored. Up to 2000 nodes.

### `showOverlaps(communities, hulls=False, unassigned='lightgray', palette=None)`

showOverlaps(communities) shows overlapping communities: each gets
its own color (palette= a color scale or a list of colors to use
instead), a node in one takes that color, a node in several is drawn
as a pie with a slice per community, and nodes in none are lightgray
(unassigned= another color). communities: the result of
cliquePercolationClusters()/linkCommunities(), any set of sets, or a
field listing them (cpm_classes, link_classes, or a class field).
hulls=True also shades each community. removePies() goes back to
plain nodes.

### `slpaClusters(iterations=20, threshold=0.1, seed=0, name='slpa')`

slpaClusters() finds overlapping communities by SLPA, speaker-listener
label propagation (Xie, Szymanski & Liu 2011): label propagation in
which every node remembers every label it has heard, so a node
between groups keeps several. threshold (0-0.5, default 0.1): the
share of a node's memory a label needs for the node to belong to
it; higher gives fewer overlaps (0.5 or more: none). Stores
slpa_classes ("0;2"), slpa_count and slpa_class (each node's main
community, for comparing with partitions); name= another prefix.
showOverlaps(slpa_classes) draws them. Direction and weights are
ignored; seed=None varies the result.

## Comparing layers (multiplex), edge curvature, how sure a centrality ranking is

### `centralityRange(measure='betweenness', trials=50, drop=0.1, top=10, seed=0, show=True)`

centralityRange(betweenness) asks how much a centrality ranking
depends on the exact edges: it recomputes the measure `trials` times,
each time on a copy with a random share `drop` of the edges removed
(as if they had been missed when the data was collected). Node fields
<measure>_low and <measure>_high get the 5th and 95th percentiles,
<measure>_top the share of trials in which the node was in the top
`top`. It prints the current top nodes with their ranges: a hub whose
top share is near 1 is a safe call, one near 0.5 could easily be
another. measure: a computed node field (betweenness, pagerank,
closeness, eigenvector, coreness, katz, ...). The graph isn't
changed. Returns {name: (low, high)}.

### `layerStats(kind, order=None, show=True)`

layerStats(kind) compares the layers of a multiplex network: one set
of nodes, several kinds of edge told apart by the edge field `kind`
(direction ignored). It prints, per layer, the nodes with an edge in
it, its edges, mean degree and density; for each pair of layers the
edge overlap (the share of pairs linked in either that are linked in
both, Jaccard) and the degree correlation (do hubs in one layer have
many edges in the other?). It adds node fields `participation` (0 =
all of a node's edges in one layer, 1 = spread evenly over all of
them) and `layercount` (layers it has an edge in), and the edge field
`multiplexity` (in how many layers that pair is linked), so
colorize(participation) or g.edges.width = multiplexity show them.
order= a list of layer values sets the order. Returns {"layers":
{layer: {...}}, "overlap": {(l1, l2): share}, "correlation": {(l1,
l2): r}}.

## Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions

### `ancestors(node)`

ancestors(node): every node with a directed path to node (upstream: what it
depends on or cites, transitively). Undirected edges count both ways.

### `assortativity(field=None, categorical=None)`

assortativity() is the degree assortativity of the graph: positive when
hubs link to hubs, negative when hubs link to small nodes.
assortativity(dept) measures homophily by a field: near 1 = ties stay
within the same value, 0 = random mixing, negative = ties cross values.
Numeric fields use the correlation of values across edges;
categorical=true treats a numeric field (a grade, a class number) as
categories instead, and categorical=false treats a text field's values
as numbers.

### `blockModelClusters(count=4, show=True, name='blockmodel_class')`

blockModelClusters(count) groups the nodes into count positions of structurally
equivalent nodes: nodes tied to the same others (in the same
directions), whether or not they're tied to each other, which is a
role (teacher, broker, follower), not a community. Profiles are
compared by correlation and merged by average-linkage clustering.
Stores each node's position in blockmodel_class (0 = largest; name=
another field), prints the image matrix (the density of ties from
each position to each other; a dense diagonal means cohesive
positions, dense off-diagonals mean roles that serve each other) and
returns the positions, with the matrix in .image. Try
colorize(blockmodel_class), then collapseBy(blockmodel_class) for the
reduced graph.
Fine up to a couple of thousand nodes.

### `bridges()`

bridges(): the edges whose removal would split a connected part of the
graph in two (direction ignored; a pair joined by parallel edges is never
a bridge). bridges().color = red shows the weak ties.

### `compareClusters(field1, field2=None, method='nmi', map=True)`

compareClusters(louvain_class, dept) says how well two partitions of
the nodes agree, over the nodes that have both values. method:

```
"nmi"    normalized mutual information (0..1); rises with the number of
         groups even by chance
"ami"    adjusted mutual information: NMI corrected for chance (0 =
         chance, 1 = identical; Vinh et al. 2009), better when groups
         are small or many
"ari"    adjusted Rand (0 = chance, 1 = identical); "rand" unadjusted
"vi"     variation of information (0 = identical; a true distance,
         Meila 2007); "nvi" divided by log(n), so 0..1
"zrand"  z-Rand (Traud et al. 2011): standard deviations above chance
         of the pairs grouped together in both; best for a partition
         against node attributes, or very different partitions
```

Overlapping communities (bigclam_classes, cpm_classes, ...; a
partition field works too): "onmi" (overlapping NMI, McDaid et al.
2011) or "omega" (the omega index, an adjusted Rand for overlaps).
compareClusters([louvain_class, leiden_class, infomap_class]) compares
every pair, as a table, and (map=true, 3 or more) plots a map where
results that agree sit close together (classical MDS of the
distances). Two fields work for edge fields too.

### `cutNodes()`

cutNodes(): the nodes whose removal would split a connected part of the
graph (articulation points; direction ignored).

### `descendants(node)`

descendants(node): every node reachable from node along directed edges
(downstream: what depends on it, or what it leads to).

### `feedbackEdges()`

feedbackEdges(): directed edges that close cycles (back edges of a
depth-first search, plus self-loops); removing or reversing them leaves
the directed part acyclic. A small set, not necessarily the smallest.

### `mainPath(name=None, weights='spc', method='local', routes=1)`

mainPath() finds the main path of a citation (or other flow)
network: the chain of directed edges that the most source-to-sink
paths run through (Hummon and Doreian's main path analysis; Batagelj
2003). Each directed edge gets its traversal weight in a field named
after weights= (name= another):

```
"spc"   search path count: source-to-sink paths through the edge, as a
        share of all of them (0..1; the default)
"splc"  search path link count: paths from any node to a sink
"spnp"  search path node pair: paths from any node to any node
```

(splc and spnp are scaled so the largest is 1). method="local" (the
default) starts at the strongest edge and extends both ways along the
strongest edge, to a source and a sink (the key-route path);
routes=k starts from the k strongest edges and joins their paths.
method="global" finds the source-to-sink path with the largest total
weight. Edges closing cycles (feedbackEdges()) are ignored. Returns
the path's nodes and edges. In a citation network with edges citing ->
cited, it runs from recent work back to the field's foundations.

### `mixingMatrix(field, show=True)`

mixingMatrix(dept) counts the edges between each pair of values of a
node field (dept1-dept1, dept1-dept2, ...), printed as a table and
returned as {value: {value: count}}. A directed edge counts once, in
its source's row and its target's column (advice up vs. down); an
undirected edge counts both ways. With many values only the 20 most
common are printed.

### `percolation(order='random', bond=False, trials=10, seed=0, show=True, alpha=None, theory=False, core=None)`

percolation() gives the size of the largest connected piece for every
share of nodes present, in one pass (the Newman-Ziff algorithm, Newman,
Networks, section 15.5): nodes are added back one at a time, in an
order, and the pieces they join are merged with union-find. Returns
[(phi, S)]: phi the share of nodes present (occupation probability),
S the largest piece as a share of all nodes. order: "random" (failures;
averaged over `trials` random orders), "degree" (the hubs are the last
to come back, i.e. the first removed by an attack), or a node field
(highest removed first). bond=true occupies edges instead of nodes:
phi is then the share of edges present. With bond=true, alpha= makes
edges between hubs fail first: an edge joining nodes of degrees k and
q stays with a chance proportional to (k q)^-alpha (Hooyberghs et al.
2010, studied on two-mode networks). order="product" with bond=true
is explosive percolation: of two random candidate edges, the one
joining the smaller pieces goes in first (Achlioptas et al. 2009); the
giant piece then appears late and suddenly. core=k measures the
k-core instead of the largest piece (k-core percolation, a sudden
collapse for k >= 3). theory=true (random order) adds the curve
message passing predicts (Karrer, Newman and Zdeborova 2014), dashed,
and prints the critical point two ways: Molloy-Reed <k>/(<k^2>-<k>)
and 1/lambda of the non-backtracking matrix (better on real networks).
Charts the curve. The graph isn't changed. Direction is ignored.

### `reciprocity(method='arc', by=None, name='reciprocated')`

reciprocity(): the share of directed edges whose reverse edge also
exists (1 = every tie returned). Undirected edges are left out.
method="dyad" counts pairs instead: mutual pairs / pairs with any
tie (a -> b, b -> a is one mutual pair, where by edges it is two
returned edges). method="node" stores each node's share of its
partners with whom ties go both ways in the field reciprocated (name=
another). by=dept gives a dict of the reciprocity inside each group.

### `spanningTree(maximum=False, weight='weight')`

spanningTree() returns the edges of a minimum spanning tree (a forest if
the graph is in pieces) by edge weight: the cheapest backbone that keeps
everything connected. spanningTree(maximum=True) keeps the strongest ties
instead, a good backbone when weight means strength:
showOnly(spanningTree(maximum=True)). weight= another edge field to
use (weight=km); weight=None counts every edge the same.

### `transitiveReduction(name='redundant')`

transitiveReduction(): in a directed acyclic graph, the edges implied
by longer paths (a -> c when a -> b -> c exists, and repeated edges). They
are marked in the edge field `redundant` (name= another) and returned, so
transitiveReduction().visible = false shows the backbone of a citation or
dependency graph. Only directed edges count; cycles are an error (see
feedbackEdges).

### `transitivity(directed=False)`

transitivity(): the share of connected triples that close into
triangles (global clustering coefficient; direction ignored).
transitivity(directed=true): the share of two-step paths i -> j -> k
(i and k different) with a direct i -> k as well; undirected edges
count both ways (cyclicity() is the share closed by k -> i).

### `triadCensus(show=True, method='batagelj', panel=False, side='right', trials=0, null='degree', seed=0)`

triadCensus() counts the 16 kinds of directed triads (Holland and
Leinhardt): how often three nodes form a cycle, a transitive triple, a
star and so on. Undirected edges count as mutual. Prints the types that
occur and returns {type: count}. method="batagelj" (default) is Batagelj
and Mrvar's algorithm (2001) in numpy: fast on large sparse graphs, slower
only when some nodes have very many neighbors; method="networkx" counts
with networkx's version of the same algorithm (a check). panel=true also
draws the 16 types in a gallery panel beside the network (side="bottom":
in a row under it), each with its count; clicking one selects the nodes
in triads of that type (003, 012 and 102 have none to select).
trials=20 compares each count with that many random graphs: z = (count -
random mean) / random sd, red in the panel when far commoner than chance,
blue when far rarer. null="degree" (default) keeps every node's in- and
out-degree (arc swaps, as motifCensus), so hubs alone don't make out- and
in-stars stand out; but it breaks mutual pairs, so in a graph with many
of them every type with one looks common. null="man" keeps the numbers
of mutual, one-way and empty pairs instead (U|MAN), but not degrees. With
trials, returns {type: {"count", "random", "sd", "z"}}. In a graph with no
directed edges only 003, 102 (one edge), 201 (open triad) and 300
(triangle) can occur: just those are shown and returned, edges are drawn
without arrows, and null="degree" swaps undirected edges.

## Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows

### `concor(splits=1, iterations=50, name='concor_class')`

concor() splits the nodes into positions by CONCOR (Breiger, Boorman
and Arabie 1975): correlate the nodes' tie profiles (whom each sends
to and receives from), then correlate the correlations again and
again until every entry is +1 or -1, which splits the nodes in two.
splits=2 splits each half again (4 positions), and so on. Stores each
node's position in concor_class (0 = largest; name= another) and
returns the positions; showMatrix(order=concor_class) shows the blocks.
Nodes with identical profiles always end up together.

### `cyclicity()`

cyclicity(): the share of two-step paths i -> j -> k (i and k
different) that lead back, k -> i: high when ties go round in cycles,
0 in a pure hierarchy. Undirected edges count both ways. Compare
transitivity(directed=true), the share closed forwards by i -> k.

### `hierarchicalClusters(similarity='structural', linkage='average', count=4, name='hclust_class')`

hierarchicalClusters() groups nodes by agglomerative clustering:
start with each node alone and keep merging the two most similar
groups. similarity: "structural" (correlation of tie profiles),
"rege" (regular equivalence, as rege()), "hops" (fewer steps apart
is more similar), or any square matrix of similarities in the order
of g.nodes (for distances, pass their negatives). linkage: "average"
(mean similarity between the groups), "single" (most similar pair:
long chains) or "complete" (least similar pair: tight groups).
Stores the `count` groups in hclust_class (0 = largest; name=
another) and returns them; showDendrogram() then draws the tree
and showMatrix(order="dendrogram") the matrix in its leaf order.

```
hierarchicalClusters("rege", "complete", 3)
```

### `kPlexes(k=2, smallest=None, limit=1000)`

kPlexes(k=2) finds the k-plexes (Seidman and Foster 1978): the largest
groups in which every member is tied to all but at most k-1 of the
others (k=1: cliques), so one or two missing ties don't break a group
up. smallest= is the least size kept (default 2k-1 and at least 3, so
every pair in a group is at most two steps apart); largest first, up
to `limit`. Direction is ignored. The search grows quickly with k and
with dense graphs: raise smallest= if it says it stopped early.

```
kPlexes(2, smallest=4)
```

### `krackhardt()`

krackhardt() scores how close the directed graph is to a pure
hierarchy (an out-tree, edges pointing from boss to subordinate) on
Krackhardt's (1994) four dimensions, each 1 for an out-tree:

```
connectedness  share of pairs joined at all (direction ignored)
hierarchy      1 - share of pairs reaching each other both ways
               among pairs where one reaches the other
efficiency     1 - ties beyond the n - 1 needed to stay
               connected, out of the most there could be
lubness        share of pairs with a least upper bound: a common
               boss that every other common boss reaches
```

Undirected edges count both ways. Returns a dict (None where a score
has nothing to measure). Up to 1000 nodes.

### `lambdaSets(k=2, name='lambda_class')`

lambdaSets(k=2) finds the lambda sets at level k (Borgatti, Everett and
Shirey 1990): groups of nodes that no cut of fewer than k edges
(anywhere in the graph) can separate, so ties between members are
hard to break even if the group has few ties inside. Stores each
node's set in lambda_class (name= another; -1 for none) and returns
the sets, largest first. Direction is ignored and parallel edges
count once. Uses networkx's k_edge_components.

### `lineGraph(name=None)`

lineGraph() opens the line graph in a new tab: a node for each edge,
linked when the two edges share an end (in a directed graph, when
one edge ends where the other starts). Edge fields become node
fields and each node sits midway along its edge, so
betweenness() there ranks the edges. Parallel edges merge. use()
goes back. Uses networkx's line_graph.

### `localBridges(k=3, name='bridge_span')`

localBridges(k=3) returns the local bridges of degree k or more
(Granovetter 1973): ties whose two ends have no other path between
them shorter than k steps, the weak ties that carry news between
circles (bridges(), which have no other path at all, are among them).
Every edge gets its span in bridge_span (name= another): the length of
the shortest other path between its ends (2 when the ends share a
neighbor, 1 for a parallel edge, -1 when there is none). Direction is
ignored.

### `nClans(n=2, smallest=3, limit=1000)`

nClans(n=2) finds the n-clans (Mokken 1979): n-cliques whose members
are still within n steps of each other using only paths inside the
group, so the group doesn't lean on outsiders to be close. Largest
first; smallest= and limit= as in nCliques. Direction is ignored.

### `nCliques(n=2, smallest=3, limit=1000)`

nCliques(n=2) finds the n-cliques (Alba 1973): the largest groups
whose members are all within n steps of each other, counting paths
through nodes outside the group too; n=1 gives ordinary cliques.
smallest= leaves out smaller groups; largest first, up to `limit`.
A path a-b-c-d has the 2-cliques {a,b,c} and {b,c,d}. Direction is
ignored. nClans(n) keeps only those that are close on their own.

### `rege(node=None, iterations=3, name='rege')`

rege() scores how regularly equivalent each pair of nodes is (REGE,
White and Reitz 1983): two nodes are alike when they have ties of the
same kinds (in, out, of the same value) to nodes that are themselves
alike, e.g. two managers with different staff. Iterates
`iterations` times (3, as is usual) from all pairs alike; parallel
edges add to a tie's value, undirected edges count both ways.
rege() returns the matrix of scores (0..1) in the order of g.nodes;
rege(v1) stores each node's score with v1 in the field rege (name=
another) and returns the nodes most like v1.
hierarchicalClusters("rege") groups the nodes by it. Up to 300 nodes.

### `simmelianTies(name='simmelian')`

simmelianTies() marks the Simmelian ties (Krackhardt 1999): ties that
are returned both ways and whose two ends also share a third person
with whom both have returned ties, i.e. ties inside a reciprocated
triangle, which are held to be the strongest and most stable.
Undirected edges count as returned. Sets the edge field simmelian
(name= another) and returns those edges:

```
simmelianTies().color = red
```

### `slidingWindow(time=None, width=1, start=None, step=None, name=None)`

slidingWindow(year, 5, start=1990) opens a new graph (all the nodes,
same places) of the ties whose edge field `year` falls in the window
1990 <= year < 1995: parallel ties merge into one edge whose weight
is the sum of theirs (their number, unweighted). With no start it
slides the window from the first time to the last, `step` apart
(default: width), and returns each window's edges as a set:

```
w = slidingWindow(year, 5)
showOnly(w[2])
```

Dates work too (width in days, or "2w", "3mo", "1y"). With no field it
reads existence ranges (addRange): a tie is in a window it overlaps.

### `tieChange(before, after, time=None, width=None)`

tieChange(1999, 2000) compares the ties at two moments and returns
{"formed": ..., "dissolved": ..., "kept": ...}, each a set of edges
(a tie is a pair of nodes, ordered for directed edges). The moments
are saved states (saveState) when both names are states, else times:
with no field, what exists then (ranges, addRange); with an edge field
of times, tieChange(1999, 2000, year) takes ties up to each time and
width=w only those in [t, t + w). Dissolved edges may be from a
saved state and no longer in the graph.

```
ch = tieChange(1999, 2000)
ch["formed"].color = green
```

### `transitiveClosure(name=None)`

transitiveClosure() opens a copy of the graph in a new tab with an
edge added from every node to every node it can reach (in an
undirected graph, between every pair in the same piece), marked
implied = true; the original edges stay. use(name) goes back (the
message names the original). Uses
networkx's transitive_closure.

## Centralization, reach, power and group centrality; ego-network composition (UCINET)

### `centralization(field='degree')`

centralization(field) is Freeman's (1979) centralization of the whole
graph: how far the most central node stands above all the others,
sum(max - value) over the nodes, divided by the largest that sum can be
on any graph of this size (reached by a star). 1: a star, everything
through one node; 0: every node equally central (a cycle).

```
centralization(degree)
centralization(betweenness)
centralization(closeness)
centralization(eigenvector)
```

indegree and outdegree use the directed maximum (n-1)^2. Weighted
degree is measured against the same total weight T on a star:
instrength and outstrength against (n-1) x T (one node receives, or
sends, everything; (n-2) x T as for strength when no edge is
directed), strength against (n-2) x T. For any other
numeric field there is no known maximum, so it divides by
(n - 1) x (max - min), the observed range (says so when it does).

### `egoStats(field=None, nodes=None, mode='both', write=False, name='ego')`

egoStats() describes every node's ego network (the node, its alters =
neighbors, and the ties among them), one row per ego, as UCINET's Ego
Networks does (Burt 1984; Marsden 1987):

```
size        number of alters
ties        pairs of alters tied to each other (either direction)
pairs       pairs of alters, size (size - 1) / 2
density     ties / pairs
broker      pairs of alters not tied (holes ego bridges); nbroker = broker / pairs
reach2      share of the other nodes within two steps of ego
reach_eff   nodes within two steps / size (new contacts per direct one)
```

With a field (egoStats(dept)), the alters' composition: a count per value
(n:value) and share (p:value), heterogeneity (Blau 1 - sum p^2), iqv
(Blau scaled to 0..1 by the field's number of values), same (share of
alters with ego's value) and ei (E-I for ego: (different - same) / size).
For a numeric field instead: alter_mean and absdiff (mean |ego - alter|).

```
egoStats()
egoStats(dept, nodes=[v1, v2])
egoStats(dept, write=true)        # also store the numbers in ego_size, ego_density, ...
```

mode for directed graphs: "both" (default), "out" (whom ego names) or
"in" (who names ego). Returns the table (write=true: fields named
name + "_" + column).

### `groupCentrality(nodes)`

groupCentrality(nodes) measures how central a set of nodes is as a
group (Everett & Borgatti 1999), e.g. a team or the nodes keyPlayers picks:

```
degree       share of the nodes outside the group tied to a member
closeness    nodes outside / total distance from the group (nearest member)
betweenness  share of pairs outside the group whose shortest paths go
             through a member (counted fractionally)
  groupCentrality([v1, v2, v3])
  groupCentrality(dept == "Sales")
```

Direction and weights are ignored. Uses networkx's group_* functions.
Returns {"degree": ..., "closeness": ..., "betweenness": ...}.

### `kBetweenness(k=2, name='kbetweenness')`

kBetweenness(k) is betweenness counting only shortest paths of at
most k steps (Borgatti & Everett 2006: brokerage that matters locally,
since long chains rarely carry anything). Like betweenness it counts
each pair once in an undirected graph; directed edges are followed
forwards. With k as large as the diameter it equals betweenness.
Written as Brandes' algorithm with the search cut off at k steps.

```
kBetweenness(2)
sortBy(kbetweenness)[-5:]
```

Stored in kbetweenness (name= another) and returned.

### `powerCentrality(beta, name='power')`

powerCentrality(beta) is Bonacich's (1987) power centrality,
c = alpha (I - beta A)^-1 A 1, scaled (alpha) so the squares of the
values add up to the number of nodes. beta > 0: being tied to
well-connected nodes makes you central (like eigenvector centrality as
beta nears 1/lambda); beta < 0: being tied to nodes with few other
options gives you power (exchange networks); beta = 0: degree.

```
powerCentrality(0.1)
powerCentrality(-0.2)
```

|beta| must be below 1/lambda (the adjacency matrix's largest
eigenvalue; returned as .limit). Directed edges count for the sender.
Stored in power (name= another) and returned, with .beta and .limit.

### `reachCentrality(k=2, mode='out', name='reach')`

reachCentrality(k) stores in reach each node's share of the other
nodes it reaches within k steps (Borgatti 2006: who spreads something
furthest in a few steps), and in dwreach the distance-weighted reach,
the mean over the other nodes of 1/distance (0 for unreachable), so a
node 1 step away counts 1, 2 steps 1/2, ... mode="out" follows directed
edges forwards (spreading), "in" backwards, "both" either way.

```
reachCentrality(2)
highest(reach, 5)
```

Returns the reach field (name= another; dwreach is then "dw" + name).

## networkx bridge and sample graphs

### `fromNetworkX(G, name=None)`

fromNetworkX(G) replaces the graph with networkx graph G: its node and
edge attributes become fields (types from the values), `pos` or x/y give
positions (otherwise a spring layout), and direction is kept. String keys
become node names; other keys become n0, n1, ... with the original in
`nxkey`. fromNetworkX(G, "name") opens it in a new tab instead and
switches to it (use("main") goes back).

### `makeSample(name=None)`

makeSample("karate") loads a classic network: karate, lesmis,
florentine, davis, petersen, kite, tutte, dodecahedron, caveman, org.
makeSample() lists them. They come with their attributes (karate's
`club`, lesmis' `weight`, davis' `bipartite`) and a spring layout.

### `setField(values, name, kind=None)`

setField(values, "name") stores a result as a field: a dict from nodes
(or node names) to values, as networkx centralities return; a dict from
node pairs (a, b) to values gives an edge field; a list of node sets (as
community algorithms return) gives each node its set's index, largest
first. The type is taken from the values. Returns the field.

```
setField(nx.core_number(toNetworkX()), "core")
setField(nx.community.greedy_modularity_communities(toNetworkX()), "greedy")
```

### `toNetworkX(directed=None, visibleOnly=False)`

toNetworkX() returns the graph as a networkx graph, to use any networkx
algorithm: node keys are node names, and every field (dept, color, x, y,
pagerank once used, ...) is an attribute; positions are also `pos`.
directed=True/False forces the type (a mixed graph becomes directed, with
undirected edges both ways); visibleOnly=True leaves out hidden elements.
Bring results back with setField:

```
import networkx as nx
setField(nx.katz_centrality(toNetworkX()), "katz")
```

## igraph: communities, large-graph layouts, similarity, patterns, cuts and flows

### `bipartiteLayout(field, hgap=1, vgap=1)`

bipartiteLayout(field) draws a two-mode network in two rows (by a field
with two values, e.g. bipartite in makeSample("davis")), ordering each
row to reduce edge crossings. Without igraph (still loading, or
turned off) the rows are ordered by the barycenter heuristic instead.

### `cohesiveBlocks(name='cohesion')`

cohesiveBlocks() finds nested groups that stay connected after removing
any k-1 nodes (Moody and White's cohesive blocking): a structural view
that k-cores miss. Each node's highest cohesion is stored in `cohesion`
(name= another field);
the blocks are returned, most cohesive last. Slow beyond a few thousand
nodes.

### `cutDendrogram(count)`

cutDendrogram(count) re-cuts the hierarchy of the last walktrapClusters or
fastGreedyClusters into count communities (same field), e.g. driven by a
Slider to explore coarser and finer groupings.

### `dhLayout(seed=0)`

dhLayout() is the Davidson-Harel layout: simulated annealing that
spreads nodes evenly and avoids edge crossings and nodes on edges. Slow
but tidy: for figures of up to a few hundred nodes.

### `dominatorTree(root, name='idom')`

dominatorTree(root) follows directed edges from root and finds, for
every node it reaches, its immediate dominator: the last node every path
from root must pass through (who controls access to whom). Stored in
idom (a node name; name= another field); returns the nodes root
reaches.

### `drlLayout(preset='default', seed=0)`

drlLayout() is a force-directed layout for large graphs (DrL /
OpenOrd): tens of thousands of nodes in seconds, with clusters pulled
well apart. preset: "default", "coarsen" (more separated clusters),
"coarsest", "refine" (polish an existing layout) or "final".

### `eigenvectorClusters(count=None, name='eigen_class')`

eigenvectorClusters() splits the graph by the leading eigenvector of
the modularity matrix (Newman), repeatedly; count limits the number of
communities. Stored in eigen_class.

### `fastGreedyClusters(count=None, name='fastgreedy_class')`

fastGreedyClusters() merges communities greedily by modularity
(Clauset-Newman-Moore), building a hierarchy; count as in
walktrapClusters. Stored in fastgreedy_class; cutDendrogram(count) re-cuts.

### `findPattern(pattern, induced=False, limit=100)`

findPattern(pattern) finds every place where a small pattern occurs in
the graph (subgraph isomorphism, LAD algorithm). The pattern is a list of
pairs, e.g. findPattern([("a","b"), ("b","c"), ("c","a")]) for
triangles, or a networkx graph (after import networkx as nx:
nx.cycle_graph(4), nx.star_graph(3)).
induced=True requires no extra edges among the matched nodes. Returns
up to `limit` matches, each a set of nodes; the same nodes matched in
another order count once.

### `fluidClusters(count, seed=0, name='fluid_class')`

fluidClusters(count) splits a connected graph into exactly count communities
(fluid communities). On a graph in pieces run it on one part, e.g. in
subgraph(giantComponent()). Stored in fluid_class.

### `infomapClusters(trials=10, seed=0, name='infomap_class')`

infomapClusters() finds communities by Infomap (how a random walker's
flow stays inside groups), following edge direction and weights; a good
choice for directed networks such as citations or web links. Stored in
infomap_class.

### `labelPropagationClusters(field=None, seed=0, name='lpa_class')`

labelPropagationClusters() finds communities very fast (linear time) by
letting each node adopt its neighbors' most common label; good for very
large graphs, rougher than Leiden. labelPropagationClusters(field)
starts from the values of a field and keeps those nodes fixed, filling in
the rest (semi-supervised). Stored in lpa_class.

### `largestCliques()`

largestCliques() returns the largest cliques (groups where everyone is
linked to everyone), each a set of nodes. Exponential in the worst
case, fast on sparse graphs.

### `leidenClusters(resolution=1.0, objective='modularity', iterations=-1, seed=0, name='leiden_class', initial=None)`

leidenClusters() finds communities with the Leiden algorithm (better
than Louvain: every community is internally connected) and stores them
in leiden_class (0 = largest). resolution > 1 gives more, smaller
communities. objective="CPM" (constant Potts model) avoids modularity's
resolution limit; its resolution is a density, typically 0.001-0.1.
iterations=-1 runs until stable; seed=None varies the result.
initial=field starts from the groups of a node field (an earlier
clustering), so a small change to the graph gives a similar result
(clusterStates does this through a sequence of states).

### `lglLayout(root=None, seed=0)`

lglLayout() is the Large Graph Layout: grows the drawing outward from
a root node (default: a random one, or lglLayout(v1)), suited to big,
tree-like networks.

### `maxFlow(source, target, capacity=None, name='flow')`

maxFlow(source, target) computes the maximum flow from source to
target, following edge direction when the graph has directed edges.
Every edge carries 1 (so the flow counts edge-disjoint routes);
capacity= an edge field gives each edge's capacity, e.g.
maxFlow(v1, v9, capacity=weight). Each edge's flow is stored in the
edge field flow (name= another); returns the total.

### `maxMatching(field=None)`

maxMatching() returns a largest set of edges with no node in two of
them (pairs everyone it can); maxMatching(field) matches across the two
values of a field in a two-mode network, using weights.

### `minCut(source, target, capacity=None)`

minCut(source, target) returns the fewest edges whose removal
separates source from target (direction ignored); capacity= an edge
field, minCut(v1, v9, capacity=weight), gives the cut of least total
capacity. Prints the cut's size.

### `optimalClusters(name='optimal_class')`

optimalClusters() finds the partition with the highest possible
modularity (exact, by integer programming): only for small graphs (up
to about 100 nodes), as a baseline for the other methods. Stored in
optimal_class.

### `personalizedPagerank(seq, damping=0.85, name='ppr')`

personalizedPagerank(seq) ranks every node by how easily a random walk
restarting at the given nodes reaches it: relevance to a chosen set
(e.g. personalizedPagerank(sel) or personalizedPagerank(v1)). Stored in
the field ppr (name= another), which is returned.

### `predictLinks(count=20, method='adamic_adar', show=True, add=False, name='predicted', twoMode=None, fields=None, threshold=None)`

predictLinks() lists likely missing edges: pairs of nodes that aren't
linked but share neighbors, scored by "adamic_adar" (shared neighbors,
rare ones counting more), "jaccard", "common" (count of shared
neighbors) or "resource" (resource allocation). A node's neighbors
never include itself, so self-loops are ignored (networkx and igraph
count a loop as 2 in degree, and differ unless loops are dropped).
Returns the `count` pairs as (node, node, score), best first;
threshold=0.5 keeps only pairs scoring at least 0.5 (count=None: all
of them). Scores are on each method's own scale (jaccard 0-1, the
others grow with shared neighbours), so a threshold suits one method.
add=true also adds them as edges with their score in the edge field
predicted (name= another), so remove(predicted < 0.5) drops weak ones,
showOnly(predicted != None) shows them all, colorize(predicted) draws
their strength, and undo() takes them away. Edges added by an earlier
add=true count as real ties: remove(predicted != None) first for a
fresh prediction (it warns when there are some).
In a two-mode network the two ends of a missing link share no
neighbors, so give the side field: predictLinks(twoMode=kind) scores
only pairs across the sides, by "l3" (paths of length 3, each counted
1/sqrt(degrees of its middle nodes); Kovacs et al. 2019; the default)
or "sinh" (the odd part of the exponential of the normalized network,
Kunegis et al. 2010).
fields=[dept, office] also counts shared attribute values as shared
items, as in Adamic & Adar's original Friends and Neighbors (2003):
nodes with the same value of a field share that value, and with
adamic_adar each shared value adds 1/log(how many nodes have it), so a
rare value counts more, the same as a rare neighbor. Pairs then need
a shared neighbor or a shared value.
evaluateLinks() tests how well a method would have predicted.

### `rewire(times=None, name=None, seed=0, keep=None)`

rewire() makes a randomized copy of the graph in a new tab keeping
every node's degree (repeated swaps of edge ends, 10 x edges by
default): the null model for "is this structure more than chance?".
Compare e.g. transitivity() or modularity here and there. Edge weights
travel with the swapped ends. keep=field only swaps ends that share
that field's value, so the edges between each pair of values stay
the same in number: rewire(keep=kind) keeps a two-mode network
two-mode (plants still only link to pollinators).

### `similarTo(node, method='jaccard', count=10, alpha=0.9, name='similarity')`

similarTo(v1) scores every node by how much its neighborhood overlaps
v1's, stores the score in the field similarity (name= another) and
returns the `count` most similar nodes. method: "jaccard" (shared neighbors / all
neighbors of either), "dice" (2 x shared / sum of degrees), or
"adamic_adar" (shared neighbors, rare ones counting more), or
"regular": regular equivalence (Leicht, Holme and Newman), where nodes
are similar if their neighbors are similar, so nodes with the same
role score high even with no neighbors in common; alpha (below 1)
weighs longer paths, or "role": GraphWave signatures (as roleEmbed),
so nodes in the same kind of position match wherever they are, scored
1 / (1 + distance) (up to 2000 nodes). Direction is ignored.

### `simplify(combine='sum', loops=True)`

simplify() merges parallel edges between the same two nodes (and the
same direction) into one, whose weight combines theirs: combine="sum"
(default), "max", "min", "mean" or "first"; loops=True also removes
self-loops. One undo step.

### `spinglassClusters(spins=25, gamma=1.0, seed=0, name='spinglass_class')`

spinglassClusters() finds communities by simulated annealing of a spin
model (Reichardt-Bornholdt); handles negative edge weights (signed
networks). Slow: for graphs up to about 2,000 nodes. spins is the most
communities allowed, gamma > 1 favors smaller ones. Stored in
spinglass_class. Needs a connected graph.

### `umapLayout(minDist=0.01, epochs=500, seed=0)`

umapLayout() places nodes by UMAP on the graph's connections: tight,
well-separated islands for clusters. Edge weights count as similarity.
minDist (0..1) is how tightly points may pack; more epochs, more
polish.

### `useIgraph(on=True)`

useIgraph(on=false) makes the statistics use networkx / numpy instead of
igraph (to compare results or work around a problem); useIgraph() turns
igraph back on. Prints which engine is active.

### `voronoiClusters(name='voronoi_class')`

voronoiClusters() picks central "generator" nodes automatically and
gives every other node to its nearest one (by weighted distance); the
communities are stored in voronoi_class (name= another field) and
returned, with the generator nodes in their .seeds.

### `walktrapClusters(count=None, steps=4, name='walktrap_class')`

walktrapClusters() groups nodes that short random walks (steps long)
tend to stay among, building a hierarchy; count=None cuts it where
modularity is highest, walktrapClusters(8) gives 8 communities.
Stored in walktrap_class; cutDendrogram(count) re-cuts it.

## Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal

### `circoLayout(mindist=0.5)`

circoLayout() puts the biconnected parts of the graph on circles,
chained together: shows rings and cycles (pathways, loops).
mindist= the space between neighbors on a circle, in inches (0.5:
edges about as long as frLayout's; Graphviz's own default, 1, spreads
the drawing about twice as wide).

### `dotLayout(rankdir='TB', clusters=None, nodesep=0.25, ranksep=0.5, route=True)`

dotLayout() draws the graph in layers with Graphviz's dot: edges point
down (rankdir="LR": left to right; "BT", "RL"), crossings are minimized
and long edges are routed around nodes as smooth bends (route=False:
straight edges). clusters=dept keeps each value's nodes together in a
box. nodesep and ranksep are spacings in inches. Best for hierarchies,
dependency and citation graphs.

### `fdpLayout(clusters=None, overlap='prism')`

fdpLayout() is a force layout that can keep clusters together:
fdpLayout(clusters=louvain_class) gives each community its own box.

### `graphvizLayout(engine='dot', **attrs)`

graphvizLayout("neato") lays the graph out with any Graphviz engine:
dot, neato, fdp, sfdp, circo, twopi, osage or patchwork. Keyword
arguments become Graphviz graph attributes, e.g.
graphvizLayout("neato", mode="sgd", overlap="prism") or
graphvizLayout("dot", rankdir="LR", ranksep=1). Pinned (fixed) nodes stay
put in neato and fdp.

### `neatoLayout(mode='major', model='shortpath', field=None, overlap='prism')`

neatoLayout() places nodes so their distances on screen follow their
distances in the graph (stress majorization: the best-quality layout up
to a few thousand nodes). mode: "major" (default), "sgd" (faster),
"KK" (Kamada-Kawai); model="circuit" uses resistance distance;
field=weight makes an edge field the preferred edge length;
overlap="prism" (default) then removes node overlaps (overlap="true"
leaves them).

### `osageLayout(clusters)`

osageLayout(dept) packs each value's nodes into a rectangle and packs
the rectangles together: a compact overview of the groups.

### `prismLayout(method='prism', sep=4)`

prismLayout() moves nodes apart until none overlap, keeping the shape
of the current layout (Graphviz's PRISM). Works after any layout. method:
"prism" (default), "voronoi", "scale" (spread evenly), "compress";
sep is the extra margin in points.

### `routeEdges(method='curved', padding=4, edges=None, live=None, force=False)`

routeEdges() reroutes edges around the nodes in their way, leaving
the nodes where they are: "curved" (smooth curves, the default),
"ortho" (horizontal and vertical pieces with right-angle turns, as in
circuit and architecture diagrams) or "polyline" (straight pieces).
padding=8 keeps edges that far from nodes (default 4). edges= routes only some:
edges, or nodes (the edges among them); every node is still in the
way, and nodes must not overlap (prismLayout() moves them apart).
With live=true (the default under 300 edges) edges are routed
again when you drag a node; a layout, bundleEdges or straightenEdges
stops that. g.edges >> routeEdges("ortho") and (dept == 'dept1') >> routeEdges
do the same.
straightenEdges() makes them straight again.

### `sfdpLayout(overlap='prism', K=None)`

sfdpLayout() is Graphviz's multilevel force layout: fast on large graphs
(thousands to tens of thousands of nodes) with good global structure.
K is the ideal edge length in inches; overlap="prism" removes overlaps.

### `twopiLayout(root=None)`

twopiLayout(v1) places nodes on rings by their distance from a root
(Graphviz's twopi; default root: chosen by Graphviz).

## ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing

### `elkLayout(algorithm='layered', direction=None, spacing=None, route=True, options=None)`

elkLayout() runs an ELK (Eclipse Layout Kernel) layout; the default,
"layered", is a Sugiyama-style layered drawing with its edges routed
around the nodes. Other algorithms: "mrtree", "radial", "stress",
"force", "disco", "box", "rectpacking", "random". direction= "DOWN"
(default for layered), "RIGHT", "LEFT" or "UP"; spacing= the space
between nodes; route=false keeps edges straight; options= any other ELK
options, e.g. options={"layered.spacing.nodeNodeBetweenLayers": 80}
(the "elk." prefix is added). Pinned nodes keep their positions where
the algorithm supports it.

## Cola layout (WebCola): constrained stress layout, no overlaps, flow

### `colaLayout(edgeLength=None, nodeSpacing=10, avoidOverlap=True, flow=None, flowSeparation=50, alignment=None, gapInequalities=None, handleDisconnected=True, unconstrIter=0, userConstIter=0, allConstIter=0, iterations=1000, maxSimulationTime=4000, convergenceThreshold=0.01, edgeSymDiffLength=None, edgeJaccardLength=None, randomize=False, seed=0)`

colaLayout() runs Cola (WebCola, the constraint-based layout of Tim Dwyer
and colleagues: Dwyer, Koren & Marriott, "IPSep-CoLa", InfoVis 2006; Dwyer,
Marriott & Stuckey, "Fast node overlap removal", GD 2005), ported from
WebCola with the defaults of cytoscape.js-cola. It minimizes stress (each
pair of nodes as far apart as their graph distance) by gradient descent,
and after every step projects the positions onto separation constraints
solved with VPSC, so nodes never overlap and user constraints hold.
It starts from the current positions and animates; Stop ends it early.

Options, by keyword:

```
edgeLength        ideal edge length (100), or an edge field giving one per edge
edgeSymDiffLength / edgeJaccardLength
                  instead: base length scaled up by how different the two
                  end nodes' neighborhoods are (Cola's link-length helpers)
nodeSpacing       extra space around every node (10)
avoidOverlap      keep node boxes apart (true)
flow              "y": every edge points down, "x": left to right, by at least
                  flowSeparation (50); edges inside cycles are left free
alignment         {"vertical": [[a, b, ...], ...], "horizontal": [[...]]}: each
                  list shares an x (vertical) or y (horizontal) coordinate;
                  an entry may be (node, offset)
gapInequalities   [{"axis": "y", "left": a, "right": b, "gap": 25}, ...]: b at
                  least gap below (or right of) a; "equality": true makes it exact
handleDisconnected  pack connected components side by side (true; skipped
                  when any node is pinned, so pinned nodes stay put)
unconstrIter, userConstIter, allConstIter
                  Cola's initial iterations without constraints, with user
                  constraints only, and with all constraints (0, 0, 0)
iterations        most iterations of the main loop (1000)
maxSimulationTime stop the main loop after this many ms (4000; None for no
                  limit -- needed for exactly repeatable results on big graphs)
convergenceThreshold  stop when a step moves nodes less than this (0.01)
randomize         start from random positions instead (false); seed= picks them
```

Pinned (fixed) nodes stay where they are. Every pair of nodes is compared,
so it suits graphs up to a few thousand nodes.

## CiSE: clusters drawn as circles

### `ciseLayout(clusters, nodeSeparation=12.5, idealInterClusterEdgeLengthCoefficient=1.4, allowNodesInsideCircle=False, maxRatioOfNodesInsideCircle=0.1, springCoeff=0.45, nodeRepulsion=4500, gravity=0.25, gravityRange=3.8, seed=0)`

ciseLayout(clusters) draws each cluster's nodes on a circle and lays
the circles out with a spring embedder (CiSE, Dogrusoz, Belviranli &
Dilek, IEEE TVCG 2013; ported from the i-Vis group's (Bilkent)
cytoscape.js-cise). clusters is a node field or its name -- one
circle per value, nodes with no value (None) are placed freely, e.g.
ciseLayout(louvain_class) or ciseLayout("dept") -- or a list of node
groups such as groupBy(dept).

Steps: AVSDF orders each circle to cut crossings; a CoSE spring embedder
places the circles (as big nodes) and the free nodes; then springs on
inter-cluster edges move and turn the circles, circles are reversed
when that aligns them better with their neighbors, and neighboring
nodes on a circle swap when that does not add crossings.

nodeSeparation (12.5) is the gap between nodes on a circle;
idealInterClusterEdgeLengthCoefficient (1.4) scales the 50 px ideal
length of inter-cluster edges; allowNodesInsideCircle=true lets up to
maxRatioOfNodesInsideCircle (0.1) of a circle's nodes that only link to
their circle neighbors move inside it; springCoeff (0.45),
nodeRepulsion (4500), gravity (0.25) and gravityRange (3.8) tune the
spring embedder; seed= the random start of the circle placement.

Pinned (fixed) nodes stay put: CiSE itself has no pinning, so a pinned
node is taken out of its cluster and treated as an immovable free node.

## Layouts

### `binPackLayout(rescale=True)`

binPackLayout() packs the connected components next to each other,
first rescaling them to similar densities; binPackLayout(false) packs
them without rescaling.

### `centerAfterLayout(state)`

centerAfterLayout(state): whether the view re-centers after each layout
(default true). Disable it to control the view yourself.

### `chordLayout(field, bundle=True)`

chordLayout(field) draws the network as a chord diagram: every node on
one ring, each group of a node field in its own arc (largest group first,
best-connected nodes first), with the edges bundled as chord diagrams
draw them (hierarchical edge bundling: through a point inside each
group's arc), so the links between two groups merge into one arc.
bundle=false keeps edges straight; bundle=0.5 bundles less (0..1,
default 0.85). The ring's size follows the node sizes. plotChord(field) is the
same picture as a chart, one arc per group.

### `circleLayout(field=None, node=None, x=None, y=None)`

circleLayout() places all nodes evenly on a circle (radius 450 around 500,500).

circleLayout(field) makes one circle per value of a node field (bigger
groups get bigger circles, the biggest first), packed in rows.

circleLayout(field, node) puts node at (500, 500) and its
neighbors on a circle around it, ordered by `field`, at a radius
proportional to `field` (a node field of the neighbors, or an edge
field of the connecting edges). Other nodes are left alone.
circleLayout(field, node, x, y) puts it at (x, y) instead.

### `dagLayout()`

dagLayout() lays out a directed acyclic graph with a spring layout,
keeping each node on a horizontal line for its level (sources at the
top), for 500 iterations (fewer on graphs over 1000 nodes). Cycles are
broken first.

### `fcoseLayout(quality='default', seed=0, idealEdgeLength=50, nodeRepulsion=4500, edgeElasticity=0.45, gravity=0.25, gravityRange=3.8, nodeSeparation=75, sampleSize=25, iterations=2500)`

fcoseLayout() runs fCoSE (Balci & Dogrusoz 2022, as in Cytoscape.js):
a fast spectral draft, then the CoSE spring embedder to tidy it. Good
all-round quality, fast on large graphs. quality="draft" stops after the
spectral step, "proof" cools more slowly for a tidier result.
idealEdgeLength (50), nodeRepulsion (4500), edgeElasticity (0.45),
gravity (0.25) and gravityRange (3.8) tune the springs;
nodeSeparation (75) and sampleSize (25) the spectral step. Pinned
(fixed) nodes stay where they are. Components are packed side by side.

### `forceAtlas2Layout(iterations=None, scaling=None, gravity=1.0, strongGravity=False, linLog=False, dissuadeHubs=False, preventOverlap=False, edgeWeightInfluence=1.0, gravitySources=None, continuous=False)`

forceAtlas2Layout() runs Gephi's ForceAtlas2 from the current positions
(animated; Stop ends it early). Options, by keyword:

```
iterations           steps to run (default 500, fewer on big graphs)
scaling              repulsion strength (default 2, or 10 under 100 nodes)
gravity              pull toward the center (default 1)
strongGravity=true   gravity grows with distance (keeps components close)
linLog=true          LinLog mode: tighter, more separated clusters
dissuadeHubs=true    pushes hubs to the periphery (authorities central)
preventOverlap=true  keep node discs apart (best run after a first pass)
edgeWeightInfluence  0 ignores weights, 1 uses them, >1 exaggerates
gravitySources       nodes that act as extra centers of gravity: every
                     node is pulled toward the nearest of them (in
                     hops) instead of the center, so the graph forms
                     a cluster around each (MultiGravity ForceAtlas2)
```

E.g. forceAtlas2Layout(linLog=true, preventOverlap=true)
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `frLayout(width=None, height=None, continuous=False)`

frLayout() runs Fruchterman-Rheingold (as in Pajek) starting from the
current positions and fits the result into a square grid sized for the
graph (side about 8 x node size x sqrt(nodes)) with cells the size of the
largest node; frLayout(width, height) uses that area.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `gemLayout(seed=0)`

gemLayout() runs the GEM force-directed layout (Frick et al.);
seed= picks another starting sequence for the random generator.

### `hiveLayout(axis=None, position=None, transform='rank', axes=None, inner=60, length=440, curved=True)`

hiveLayout(axis, position) draws a hive plot (Krzywinski et al.): one
radial axis per value of the node field `axis` (the most common values,
at most `axes` of them, the rest merged into "other"), each node placed
along its axis by the numeric field `position` (default totaldegree),
and edges drawn as curves between axes. transform is "rank" (default; evenly
spread), "linear" or "log". Without `axis`: for directed graphs the
classic source / hub / sink axes (only outgoing, both, only incoming
edges), otherwise leaves / connectors / hubs by degree. The axes are drawn
with their labels; any later layout removes them.
E.g. hiveLayout(dept, pagerank) or hiveLayout(louvain_class, axes=5)

### `isomLayout(iterations=None)`

isomLayout() runs the JUNG ISOM (self-organizing map) layout for 2000
epochs; isomLayout(iterations=n) runs n epochs.

### `jfrLayout()`

jfrLayout() runs the JUNG Fruchterman-Rheingold layout (random start in
a 1000 x 1000 area, up to 700 cooling iterations).

### `jkkLayout()`

jkkLayout() runs the JUNG Kamada-Kawai layout: unweighted graph
distances, random start, 2000 iterations each moving the worst-placed
node. (kkLayout is GUESS's own Kamada-Kawai: a circle start, each
component separately, fitted to a box.)

### `jSpringLayout(iterations=None)`

jSpringLayout() runs the JUNG spring layout from random positions until
it settles or for 500 iterations (fewer on graphs over 1000 nodes);
jSpringLayout(iterations=n) runs exactly n iterations.

### `kkLayout(width=None, height=None)`

kkLayout() runs Kamada-Kawai on each connected component, starting from
a circle, then fits the result into a square sized for the
graph (side about 8 x node size x sqrt(nodes)); kkLayout(width, height)
uses that area instead.

### `labelAdjustLayout(margin=2)`

labelAdjustLayout() moves nodes just enough that nodes and their
visible labels stop overlapping (Gephi's Label Adjust).

### `layoutOnly(nodes, layout=None, *args, **options)`

layoutOnly(sel) lays out just those nodes, leaving every other node where
it is: forceAtlas2Layout settles them against their neighbors.
layoutOnly(sel, circleLayout) uses another layout (any, by function or
name; more arguments go to it): the nodes are laid out by themselves, then
sized so their edges are as long as the graph's usual edge, but never
larger than the box they took up, and centered in it. Nodes pinned
(n.fixed = true) stay pinned. Then they are nudged apart from each other
(tidy=false skips it). Returns the nodes.

### `mdsLayout()`

mdsLayout() places nodes by classical multidimensional scaling of the
edge weights (an edge's weight is the distance between its endpoints,
every other pair is at distance 1). Nodes without edges are not moved.

### `mirrorLayout(horizontal=True)`

mirrorLayout() flips the layout left-right; mirrorLayout(false) flips it
upside down.

### `moveLayout(x, y)`

moveLayout(x, y) moves the layout so its top-left corner is at (x, y).

### `noverlapLayout(margin=5, ratio=1.2)`

noverlapLayout() nudges nodes apart until none overlap (Gephi's Noverlap):
each node is treated as a disc of ratio x its size plus margin.

### `physicsLayout(iterations=None, continuous=False)`

physicsLayout() runs the graphopt physics layout (charged nodes, springs)
for 500 steps from the current positions (fewer on graphs over 1000
nodes); physicsLayout(iterations=n) runs n steps.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `pullComponents(state=True)`

pullComponents(false) stops force-directed layouts (frLayout,
forceAtlas2Layout, springLayout, kkLayout, …) from pulling small
components back toward the largest one when they finish; by default
each drifts straight back toward its center until it nearly touches
something, so no big empty space is left. pullComponents() turns it on
again.

### `radialLayout(node, edges=None, direction='out')`

radialLayout(node) lays the graph out as a radial tree around node
(placed at 0,0), following a breadth-first spanning tree (Eades'
radial drawing). Nodes not reachable from it stay put.
radialLayout(node, edges) restricts the tree to the given edges.
Directed edges are followed outwards; direction="in" follows them
backwards (everything that leads to node), "both" ignores direction.

### `randomLayout(width=None, height=None, smooth=0)`

randomLayout() places nodes at random in a square sized for the graph
(side about 8 x node size x sqrt(nodes): 10 nodes of size 10, 253);
randomLayout(width, height) uses a width x height area. smooth=3 then
moves each node halfway to its neighbors' average, 3 times: still quick
on huge graphs (about 50 ms more for 50,000 nodes), with edges about 6
times shorter. More rounds shorten them further but pile leaves onto hubs.

### `rescaleLayout(*d)`

rescaleLayout(percent) scales the layout by percent (0.5 = half size)
about its top-left corner; rescaleLayout(xpercent, ypercent) scales each
axis separately; rescaleLayout(width, height) with integers fits the
layout into a width x height box at the origin. rescaleLayout(nodes,
percent) or rescaleLayout(nodes, xpercent, ypercent) spreads out (or
draws together) just those nodes about their center, leaving the rest
where they are (Gephi's Scale layout).

### `ringMove(node, index)`

ringMove(node, index) moves a node to position index around the circle made by
circleLayout() and re-spaces the ring (what dragging a node around the
circle does).

### `rotateLayout(degrees=90)`

rotateLayout(degrees) turns the layout clockwise about its center.

### `scatterLayout(x, y, width=1000, height=1000)`

scatterLayout(x, y) places nodes by two numeric fields (x to the
right, y upwards) in a width x height area. Dragging a node then edits
those two values.

### `sgdLayout(iterations=30, weight=None, seed=0, eps=0.01, length=40)`

sgdLayout() draws the graph by minimizing stress with stochastic
gradient descent (Zheng, Pawar & Goodman 2019, the s_gd2 method): every
pair of nodes moves toward being as far apart as their graph distance,
`length` pixels per hop. It starts from random positions and is fast
and reliable, often better than Kamada-Kawai. iterations= sets the
number of passes (30), weight= an edge field used as edge lengths,
eps= how small the last steps get (0.01), seed= the random start.
Each connected component is laid out on its own, then packed;
components of more than 3,000 nodes are refused (use pivotMDSLayout
or drlLayout).

### `springLayout(iterations=None, continuous=False)`

springLayout() runs the GUESS spring layout from the current positions
until it settles or for 1000 iterations (fewer on graphs over 1000
nodes: 1000 * 1000 / nodes, at least 100); springLayout(iterations=n)
runs exactly n iterations. Stop it early with the Stop button.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

### `stopLayout()`

stopLayout() stops a layout started with continuous=true.

### `sugiyamaLayout(bends=False)`

sugiyamaLayout() draws the graph in layers (Sugiyama): edges are made
acyclic, nodes put on levels so every edge points down, crossings reduced
by barycentres, on a 250 x 150 grid. sugiyamaLayout(true) also routes
long edges through dummy positions.

### `sugiyamaLayout2()`

sugiyamaLayout2() is a simpler layered layout: levels 200 apart, each
node given horizontal room in proportion to its children.

### `translateLayout(dx, dy)`

translateLayout(dx, dy) moves every node by (dx, dy).

### `treeLayout(root=None, horizontal=False, spacing=None)`

treeLayout() draws each connected component as a tidy tree (a
breadth-first spanning tree from its best-connected node, or from root),
parents centered over their children; horizontal=true grows it left to
right; spacing sets the distance between neighboring leaves.

### `weightedKKLayout()`

weightedKKLayout() runs the JUNG Kamada-Kawai layout using shortest
paths where each edge's `weight` is its length.

### `weightedSpringLayout(minLength, maxLength, iterations=None, continuous=False)`

weightedSpringLayout(minLength, maxLength[, iterations]) is springLayout
with each edge's natural length mapped linearly from its `weight`
(lowest weight -> minLength, highest -> maxLength). Iterations as for
springLayout.
continuous=true keeps it running between cells (stopLayout() or Esc ends it):
drag nodes or change the graph and it carries on from there.

## Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)

### `interactionModel(model='retail', size=None, alpha=1.05, beta=0.1, gamma=None, edges='largest', lat=None, lon=None, x=None, y=None, iterations=10000)`

interactionModel("retail") estimates how much flows between places
from where they are (and, for some models, how big they are), as in
Brughmans and Peeples, Archaeological Network Science, chapter 8.
Distances d come from the nodes' locations, as in proximityGraph (km
from latitude/longitude, or x= and y= fields).

```
"gravity"   T_ij = v_i v_j f(d_ij), with v = size= (a node field;
            default 1) and deterrence f(d) = exp(-beta d), or
            1 / (1 + beta d)^gamma when gamma= is given
"retail"    Rihll and Wilson (1987): every place sends out the same
            flow, shared among destinations by attractiveness W^alpha
            exp(-beta d); W then grows where more arrives
            (dW = 0.01 (inflow - W)) until it settles. Places that
            take in more than their own largest outflow are
            "terminals", the centers the model finds without being
            told any sizes
"radiation" Simini et al. (2012): T_ij = m_i n_j / ((m_i + s_ij)
            (m_i + n_j + s_ij)), s_ij the size of everything nearer
            to i than j is; size= the population (default 1)
```

Stores each node's total inflow in `inflow` (and, for retail, its
final attractiveness in `W` and `terminal` true or false), and replaces
the edges with flows (field `flow`): edges="largest" (default) draws
each place's largest flow to another place; a number such as 0.1
keeps that share of the strongest flows. Returns the flows as a
matrix (m.row(v), m.show()). alpha: returns to scale (above 1, big
places pull more than their share); beta: how fast flow falls off
with distance (per km for latitude/longitude).

### `proximityGraph(method='gabriel', k=3, distance=None, beta=1.5, lat=None, lon=None, x=None, y=None, name='length')`

proximityGraph("gabriel") replaces the edges with a proximity graph of
the nodes' locations: who is near whom, the usual null model for
spatial interaction (Brughmans and Peeples, Archaeological Network
Science, section 7.6). Methods, from sparsest to densest:

```
"mst"       minimum spanning tree: the shortest edges that connect
            everything
"relative"  relative neighborhood graph: i and j are linked unless
            some k is nearer to both of them than they are to each
            other (Toussaint 1980)
"beta"      beta skeleton, beta >= 1 (beta=): an empty region
            between i and j, the bigger beta the sparser (beta=1 is
            the Gabriel graph, beta=2 the relative neighborhood
            graph; Kirkpatrick and Radke 1985)
"gabriel"   i and j are linked when the circle with them at the
            ends of its diameter holds no other node (Gabriel and
            Sokal 1969)
"delaunay"  the Delaunay triangulation: neighbors across the
            edges of their Voronoi (Thiessen) cells
"knn"       each node to its k nearest (k=3); a link either way
"distance"  every pair within distance= of each other
```

Locations come from latitude/longitude fields (as geoLayout finds
them; distances in km), or x= and y= fields of projected coordinates
(UTM eastings and northings, in their units), or the drawing. Each
edge gets its length in the field `length` (name= another). Hidden
nodes are left out. Undo brings the old edges back. Returns the number
of edges.

## Structure-aware layout (motifLayout, after LUMINA)

### `motifLayout(spacing=None, minStar=3, minCycle=3, maxCycle=40, minChain=2, minParallel=2, leavesAround=True, gap=2.0, iterations=300, outline=False, seed=0)`

motifLayout() is a structure-aware layout (a port of LUMINA, the
IntAct team's layout for protein networks). It finds four shapes and
gives each its own arrangement: cycles become circles, chains (paths
ending in a leaf) hang off their anchor as small rings, a node with
leaves becomes a star with the leaves in rings around it, and nodes
sharing exactly the same neighbors (parallel) line up in a grid
between them. Each shape is treated as one big node while the whole
is laid out by stress majorization, so the drawing keeps graph
distances; components are turned to fit and packed. Each node's shape
is stored in the field `motif` ("star 3", "cycle 1", …), so
colorize(motif) or groupBy(motif) work.

spacing= the distance between neighboring nodes in a shape (default:
from node sizes); gap= the room between shapes, in spacings;
minStar= the leaves a node needs to be a star (leavesAround=false
leaves smaller groups of leaves to the layout); minCycle/maxCycle and
minChain set the sizes of rings and chains; outline=true draws an
ellipse or box around each shape (removeConvexHulls() clears them).
Fixed nodes keep their positions.

## More layouts: multipartite, concentric, ordered, circle packing, isometric layers

### `circlePackLayout(*fields, padding=4, outlines=True)`

circlePackLayout(field) packs the nodes as circles inside one circle
per value of a field; circlePackLayout(field1, field2, ...) nests them
(each value of field2 a circle inside its field1 circle, and so on). Each
node keeps its size, so nothing overlaps; padding is the gap between
circles. The group circles are drawn and labeled (outlines=false
leaves them out); any later layout removes them. Without a field all
nodes are packed into one circle. (Bostock's d3 circle packing.)

### `concentricLayout(field, rings=None)`

concentricLayout(field) puts the nodes on rings by their value of a
field, the highest value in the center (degree, a score, a level). A
numeric field with many values is cut into `rings` equal ranges
(default 8); a text field gets one ring per value. Each ring is ordered
so neighbors of the ring inside sit near them, and spaced to fit the
nodes' sizes. Compare twopiLayout(root), rings by distance from one node.

### `dualCircleLayout(count=None, field='degree')`

dualCircleLayout(count) puts the `count` nodes with the highest value
of field (default degree) on an inner circle and everyone else on an
outer circle, each outer node near the inner nodes it links to (Gephi's
Dual Circle Layout). count defaults to the square root of the number of
nodes.

### `hairballLayout(neighbors=True, logX=False, logY=False, width=1000, height=1000)`

hairballLayout() draws a Hairball Buster plot (node-neighbor
centrality, Matties et al., JHU/APL): nodes sorted by degree, the
busiest on the left, each at x = its rank and y = its degree (upwards),
with a short tick, level with each node, under the rank of every one of
its neighbors, so each row of ticks shows who a node is tied to. Hubs
tied mostly to hubs, to leaves, or to a clique stand out at a glance,
and two graphs can be compared plot to plot. Edges are left as they are:
g.edges.visible = false shows the plot alone. neighbors=false leaves
out the ticks (drawn for up to 5000 edges); logX/logY use log scales.
Any later layout removes the axes and ticks.

### `isometricLayout(field, layers=None, angle=30, gap=None)`

isometricLayout(field) stacks the graph in layers by a node field and
shows them at an angle, as planes one above the other: each layer keeps
the current layout's shape, squashed into a diamond, the lowest value at
the bottom (Gephi's Isometric Layout and Network Splitter 3D). Edges
between layers run between the planes. A text field gives one layer per
value; a numeric field with many values is cut into `layers` equal
ranges (default 5). angle tilts the planes (30 = isometric; smaller is
flatter); gap is the distance between layers. The layer number goes in
the zlayer field, and the planes are outlined; run it again to change
the field or angle without compounding. Any other layout removes the
outlines.

### `multipartiteLayout(field, gap=None, vertical=False)`

multipartiteLayout(field) puts the nodes in one column per value of a
node field (in value order: kind, year, level, ...), ordering each column
to reduce edge crossings; vertical=true makes rows instead. gap is the
distance between columns (default: they fill 1000 units). The
multipartite version of bipartiteLayout.

### `orderedLayout(field, axis='x', iterations=None, inverted=False, length=1000, gravity=1.0)`

orderedLayout(field) fixes each node's position on one axis by a
numeric field (a year, a step, an order) and runs a ForceAtlas2 force
on the other axis only, so connected nodes come together without
breaking the order (Gephi's Ordered Layout and EventGraphLayout).
axis="y" orders from top to bottom; inverted=true reverses; length is
the span of the ordered axis. Nodes without a value go in the middle.

## Display: hulls, legends, background, edges, labels, selection, export

### `clearDrawings()`

Remove every drawing made with drawLine, drawText, drawRect and drawCircle.

### `constantLabelSize(on=True, size=None)`

constantLabelSize() keeps labels the same size on screen as you zoom
(they grow with the graph otherwise); each label appears once there is
room for it and stays as you zoom further in, so zooming in reveals more
labels. size= sets that size in pixels (default 10; a node's labelsize
still scales its own label). Labels inside nodes keep fitting their
nodes. constantLabelSize(false) turns it off.

### `curvedEdges(on=True)`

curvedEdges() draws every edge as a circular arc. Directed edges run
clockwise from source to target, as in Gephi's preview, so a->b and b->a
separate and direction reads without arrows. Undirected edges have no
direction to show: up to 150 edges, each bows to whichever side crosses
fewer edges and nodes; on bigger graphs they all bow the same way on
screen (drawn left to right), so a hub's edges mirror rather than spin.
curvedEdges(false) goes back to straight
lines; curvedEdges(k) sets the curvature: the arc radius is edge length / k
(default 1.2, as in Gephi; 2 gives semicircles).

### `directedEdges(style='taper')`

directedEdges(style) sets how directed edges show which way they go.
"taper" (the default): wide at the source, narrowing to a point at the
target, with no arrowhead. "fade": dark at the source, light at the
target. "arrow": a line with an arrowhead at the target. Holten and van
Wijk's user study (CHI 2009) found tapered edges were read fastest and most
accurately, dark-to-light next, and standard arrows among the worst, and
that adding a second cue did not help, so the default uses the taper
alone. An edge's own arrowhead or linestyle still applies: dashed, dotted
and similar styles keep an arrowhead, since they cannot show direction.

### `drawCircle(x, y, r, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

drawCircle(x, y, r) draws a circle centered at (x, y) with radius r
(graph coordinates), under the graph. fill=, lineWidth= and style= as
for drawRect; on= as for drawLine.

### `drawLine(x1, y1, x2, y2, color=None, width=1.5, style='solid', arrow=False, on=None)`

drawLine(x1, y1, x2, y2) draws a line on the display, under the
graph, in graph coordinates (the same as node x and y; a node's
center is n.x + n.width/2, n.y + n.height/2). color= (default: the
theme's text color), width=, style="dashed" or "dotted", arrow=true
puts an arrowhead at (x2, y2). on=node (or a shape) measures the
points from its middle, and the line moves with it. Returns the
drawing (.remove(), .move(dx, dy), .color = ...).

### `drawRect(x, y, w, h, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

drawRect(x, y, w, h) draws a box with its top-left corner at (x, y)
(graph coordinates), under the graph. fill= a color fills it
(e.g. "255,200,0,60" for a translucent one); color= is the outline
(default: the theme's text color) and lineWidth=0 leaves it out.

### `drawText(x, y=None, text=None, color=None, size=14, anchor='middle', on=None)`

drawText(x, y, "text") writes text on the display at (x, y) in graph
coordinates, above the graph. size= is in graph units (it zooms with
the graph); anchor= "start", "middle" or "end" (horizontal).
drawText(node, "text") pins a note just above a node (or the middle of
an edge, or a shape from encircle) that moves with it; on=node
measures (x, y) from its middle.

### `edgeLabelsAlong(on=True)`

edgeLabelsAlong() turns edge labels to run along their edges (kept
upright, so they read left to right); edgeLabelsAlong(false) keeps them
horizontal (the default).

### `encircle(seq, shape=None, color=None, **look)`

encircle(seq) draws a shaded ellipse around a group of nodes (edges
contribute their endpoints), turned to fit it; encircle(seq, "box") a
box, encircle(seq, "roundbox") one with rounded corners, encircle(seq, "hull") the convex hull, encircle(seq, "blob") a soft
outline hugging the nodes (metaballs), in one piece with connect=true
(bridged along the shortest links between members), encircle(seq,
"bubble") a Bubble Set (Collins et al. 2009): one outline that winds
around the nodes not in the group, so it doesn't take them in. Also as a set's
method: (dept == 'dept3').encircle("blob").
Settings: rotate=false keeps a box or ellipse upright; padding= is the
room left around the nodes; strokecolor= (default a darker fill) and
strokewidth= (0: none) style the outline; visible=false hides it.
label="Core" names it, shown just outside the shape in an empty spot
(toward the outer edge of the graph, clear of other shapes); labelpos=,
labelsize=, labelcolor=, labelshape= ("pill", "box") and
labeloutline= style the label as for node labels.
Without a color, each group gets its own (light) color.
A query as a string, encircle("dept == 'dept3'", "blob"), makes a live
shape: its nodes are whatever the query matches as the graph changes.
Encircling the same nodes (or the same query) again changes that shape
instead of adding another: only the settings given change.
Returns the shape: .color, .strokecolor, .strokewidth, .shape,
.rotate, .padding, .connect and .visible change it;
removeConvexHull(hull) removes it and removeConvexHulls() removes
them all.

### `encircleBy(field, shape='ellipse', smallest=2, **look)`

encircleBy(field) draws one shape around each group of nodes that
share a value of a node field (with at least `smallest` members), each
in its own color: encircleBy(louvain_class), encircleBy(dept, "box"),
encircleBy(dept, "blob", connect=true). label=true names each shape
after its group's value (label="Group {}" puts the value in a text).
The other settings (rotate, padding, connect, strokecolor,
strokewidth, visible, labelpos, labelsize, labelshape, ...) are as in
encircle. The shapes are live: when the field changes (say after
clustering again) they follow, a new value gets a shape and a value
that has gone loses its one. Returns the shapes (set a setting on all
of them at once: shapes.labelsize = 1.5); removeConvexHulls() removes
them.

### `excentricLens(on=True, radius=None, autoSize=None, maxLabels=None)`

excentricLens() turns on the lens tool (the toolbar's Lens): a circle
that follows the pointer and lists the labels of the nodes under it
beside it, each joined to its node by a line (excentric labeling).
The wheel resizes it, Shift+wheel scrolls long lists; a click pins it,
and then clicking a label selects its node (Shift: add or remove),
"Select" takes everything under the lens, and the color bars filter
the list. radius in pixels; autoSize=true sizes the lens to the
density under it; maxLabels per side. excentricLens(false) turns it
off.

### `exportEPS(filename='guess.eps', legends=None)`

Save the display as EPS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportEPS("fig.eps", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportGIF(filename='guess.gif', legends=None)`

Save the display as GIF (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportGIF("fig.gif", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportJPG(filename='guess.jpg', legends=None)`

Save the display as JPG (downloaded by the browser, or added to the zip after startImages()). exportJPG("fig.jpg", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPDF(filename='guess.pdf', legends=None)`

Save the display as PDF (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area. exportPDF("fig.pdf", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPNG(filename='guess.png', legends=None)`

Save the display as PNG (downloaded by the browser, or added to the zip after startImages()). exportPNG("fig.png", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportPS(filename='guess.ps', legends=None)`

Save the display as PS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF. exportPS("fig.ps", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `exportSVG(filename='guess.svg', legends=None)`

Save the display as SVG (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area. exportSVG("fig.svg", legends="right") adds the legends beside the graph ("left", "top" and "bottom" too) so they never cover it, or legends="inside" over its top-right corner, as on screen.

### `figure(filename='figure.pdf', width=None, height=None, units='in', dpi=300, legends=None, fontsize=None, background=None)`

figure("fig.pdf", width=3.5) saves the whole graph as a figure for a paper:
PDF or SVG (vector) or PNG or JPEG (at dpi dots per inch), by the file's ending.
width and height are the printed size in units ("in", "cm", "mm", "pt" or "px");
with both, the figure fits inside them, keeping its shape; with neither, one
point per unit of the graph. legends="right" ("left", "top", "bottom") puts
the legends beside the graph, "inside" over its top-right corner; fontsize is
their text size in points (8 when a size is given). background="white",
"black" (any color), or "none" for transparent PNG and SVG, replaces the
display's; labels and legends take colors that suit it.

```
figure("fig1.pdf", width=8.5, units="cm", legends="right")
figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")
```

File → Export → Figure… sets all of this in a dialog.

### `fisheyeLens(on=True, distortion=None, radius=None, mode=None, sizes=None, focus=None)`

fisheyeLens() turns on a graphical fisheye (Sarkar & Brown 1992, as in
Pajek's FishEye): nodes near the pointer spread apart, those farther
away crowd together, edges and labels following them. Each node's
distance from the focus, normalized by the radius, becomes
(d+1)x/(dx+1) for distortion d (default 3). mode="polar" (default)
distorts radially, "cartesian" along x and y separately. radius in
pixels (default 250); 0 distorts the whole view. sizes=true grows
nodes by the local magnification. focus=a node or (x, y) fixes the
focus there; otherwise it follows the pointer. Display only: x and y,
layouts and the selection don't change (a node dragged under the lens
lands where it is dropped). fisheyeLens(false) turns it off.

### `getConvexHull(number)`

getConvexHull(7): the shape numbered 7 (the number printed as
<ellipse 7 ...>), to change it: getConvexHull(7).label = "Core".

### `getConvexHulls()`

getConvexHulls(): every shape drawn by encircle and encircleBy that
is currently shown. Set a setting on all of them at once:
getConvexHulls().labelsize = 10.

### `getDisplayBackground()`

The display background color, or None when it follows the light/dark theme.

### `getDrawing(number)`

getDrawing(7): the drawing numbered 7 (as printed: <drawing 7: ...>),
to change it: getDrawing(7).text = "hub".

### `getDrawings()`

The drawings on the display.

### `GradientLegend(start=None, end=None, lo=0, hi=1, ticks=None, palette=None)`

A color ramp legend: GradientLegend(start, end, lo, hi[, ticks]) shows
the ramp from color start at value lo to color end at value hi, with a
tick mark every `ticks` units; GradientLegend(palette="viridis", lo=0,
hi=10) shows a palette (see palettes; GradientLegend("viridis",
0, 10) is the same). GradientLegend(field[, title]) shows a numeric
field's current colors from its lowest to its highest value (after
colorBy), and follows them.

### `hideOverlappingLabels(on=True, by=None, padding=0)`

hideOverlappingLabels() hides labels that would overlap a label of a
bigger node, rechecked as you zoom; hideOverlappingLabels(false) shows all.
by=field lets the nodes with the highest values keep their labels
instead (e.g. by=pagerank; the values when you run it); padding= keeps
that many pixels free around each label.

### `hoverFields(*fields, nodes=None, edges=None)`

hoverFields(dept, degree) sets the fields the tooltip shows as soon as
the pointer is on a node or edge; by default it shows only the label.
Waiting a moment shows every field. Node fields go to nodes' tooltips
and edge fields to edges'; a kind you don't mention keeps its fields.
hoverFields(nodes=["dept"], edges=["weight"]) names them by kind (for a
field both have, such as color); hoverFields() goes back to labels
only. View → Labels and tooltips → Hover fields… picks them from a list.

### `hoverStyle(color=None, width=None, dim=None, neighbors=None)`

hoverStyle() sets how the highlight shows when you point at a node
or edge (in the graph, or in the console, a table or a chart):
color= and width= (pixels) for its outline; dim= the opacity, 0-1, of
everything else while something is highlighted (dim=true: 0.15);
neighbors=false fades a node's own edges and neighbors too (they
stay bright by default). Settings not given keep their values;
hoverStyle() with none goes back to the default. Display only.
vf.defaultNodeHighlights(false) turns the graph's hover highlight off.

### `labelFont(family=None, weight=None)`

labelFont("Georgia") draws labels (and drawText) in another font:
a font installed on this computer or loaded by the page, with
fallbacks after commas ("Avenir, Helvetica, sans-serif"); generic
names serif, sans-serif and monospace always work. weight= is
"normal", "bold" or a number 100..900. labelFont() goes back to the
default (Helvetica).

### `labelOutlines(on=True)`

labelOutlines() draws a halo in the background color around labels so
they stay readable over edges; labelOutlines(false) turns it off.

### `labelPlacement(method='candidates')`

labelPlacement("candidates") or labelPlacement("particles") chooses how
labels with labelpos "outside" (and edge labels, which slide along their
edge) find room. "candidates" (default) tries 16 positions around each
node, biggest nodes first, then re-places labels that still collide;
"particles" also searches further out, ring by ring, and draws a leader
line to labels it places away from their node. Both avoid other labels,
nodes and edges.

### `Legend(field=None, title=None, encoding='auto', order='auto', reverse=False)`

A legend box on the display. ``l = Legend(); l.add(bob, "managers")``.
Legend(field[, title]) explains a field, exactly as legendFor does, with the
same encoding= ("color", "size", "width", "shape"), order= and reverse=:
Legend(dept, encoding="shape", order="value").

Entries snapshot the look of the node, edge or hull at the time they are added.

### `listFonts(*names)`

listFonts() lists the fonts on this computer that labelFont can use,
from a list of common ones (system, web-safe and popular free fonts):
a browser can't list every installed font, so each is checked by
measuring sample text against the generic fallbacks. listFonts("Fira
Code", "Lato") checks just these. The generic names serif,
sans-serif and monospace always work and are not listed.

### `onSelect(fn=None)`

onSelect(fn) runs fn(sel, rest) each time the selection changes:
sel the selected nodes, rest the others. Whatever it changes (colors,
sizes, labels, visibility...) is put back before the next run and when
the selection is cleared, so it reads as a highlight:

```
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

A value something else changed meanwhile is left alone. onSelect() (or
onSelect(None)) stops it and puts things back. The changes aren't undo
steps, but a session saved while something is selected keeps them.
For outline colors and fading, selectionStyle() is faster.

### `optimizeLabels(seconds=2)`

optimizeLabels() moves node labels off edges, nodes and other labels
where there is room nearby (right of the node is still preferred), by
simulated annealing for a few seconds; edge labels slide along their
edge. Labels at the default labelpos "right" become "outside" so they
can move; other positions (left, above...) stay put. The result stays
until the graph is replaced, labelPlacement changes or you run it
again. Good before exporting a figure.

### `overrideArrowLength(length)`

Fix the arrowhead length (graph units) for all directed edges; None resets.

### `overrideArrowWidth(width)`

Fix the arrowhead width (graph units) for all directed edges; None resets.

### `printFigure(legends='inside', background=None)`

printFigure() prints the whole graph (File → Print…, ⌘P), its legends where
they are on screen; the system's print dialog picks the printer and paper, and
the graph is scaled to fit the page. legends="right" ("left", "top", "bottom")
puts them beside it, None leaves them out; background="white" saves ink on a
dark display (setDisplayBackground(white) also switches label colors to suit).

### `raiseChanged(on=True)`

raiseChanged() (the default) draws a node or edge on top of the others
once its appearance changes (color, size, shape, label, visibility),
so what you just changed isn't hidden under its neighbors; edges stay
under nodes. raiseChanged(false) keeps the drawing order fixed.

### `removeBackgroundImage()`

Remove the background image set with setBackgroundImage.

### `removeConvexHull(hull)`

removeConvexHull(hull) removes one shape drawn by encircle;
removeConvexHull(7) the one numbered 7 (as printed: <ellipse 7 ...>).

### `removeConvexHulls(seq=None)`

removeConvexHulls() removes every shape drawn by encircle and
encircleBy; removeConvexHulls(shapes) removes the given ones.

### `removeDrawing(d)`

Remove one drawing (from drawLine, drawText, drawRect or drawCircle).

### `select(seq=None, edges=False)`

select(seq) selects these nodes on the display (edges select their
endpoints) and binds them to `sel`, as a box, lasso or shift-click does;
select() clears the selection. edges=True keeps edges selected as edges,
as Edit mode does. On the display: shift-drag draws a box, alt-drag a
lasso, shift-click adds or removes one node.

### `selectionStyle(color=None, width=None, dim=None, hideLabels=None)`

selectionStyle() sets how the selection shows (display only: no
node or edge changes). color= and width= (pixels) for the outline
round selected nodes; dim= the opacity, 0-1, of everything not
selected while something is (dim=true: 0.15; edges stay bright when
both ends are selected); hideLabels=true hides the labels of nodes
not selected. Settings not given keep their values; selectionStyle()
with none goes back to the default (a blue outline, nothing faded).
For anything else, onSelect() runs your own code.

### `setBackgroundImage(source, x=0, y=0)`

Show an image (a file you opened, or a URL) behind the graph with its
top-left corner at (x, y) in graph coordinates.

### `setDisplayBackground(color)`

Set the display's background color. Only the graph changes: labels
and default colors switch to suit a light or dark background, while
the console and toolbar keep the app's theme. setDisplayBackground(None)
goes back to the theme's (white, or dark in dark mode).

### `setEdgeColorMode(mode='original')`

setEdgeColorMode("mixed") draws each edge in the blend of its endpoints'
colors; "source" / "target" use one endpoint's color; "original" (the
default) uses the edge's own color field. As in Gephi's preview.

### `startImages(filename='images.zip')`

Collect the images that exportPNG() and the other exports save into one
zip file, downloaded by stopImages(), instead of downloading each:

```
startImages('frames.zip')
for t in range(1990, 2001):
    showTime(t, 'year', 1)
    exportPNG('year_%d.png' % t)
stopImages()
```

Each export shows the display as it is at that point in the script.
Repeated names get -2, -3, ... added.

### `startMovie(fps=30, filename='guess.webm')`

Record the display (graph canvas) as a WebM video until stopMovie().
Everything shown — layouts, morphs, edits, panning — is captured.

### `stopImages()`

Stop collecting images (see startImages) and download the zip.

### `stopMovie()`

Stop recording and download the video.

## Styles and visual mappings

### `applyStyle(name)`

applyStyle(name) runs a style's commands (one undo step).

### `arrowheadBy(field)`

arrowheadBy(field) gives each value of an edge field its own
arrowhead (triangle, swept, open, diamond, circle, tee, then
repeating), the most common value first; heads show on directed edges.
One edge: e.arrowhead = "swept"; "none" leaves the head off.

### `defineStyle(name, commands)`

defineStyle(name, [command, ...]) saves a named style: Gython lines that
set colors, sizes, labels, legends or display settings. Styles are saved
with the session; the style panel builds them for you.

### `edgeMarkBy(field, marks=None)`

edgeMarkBy(kind) puts a mark on each edge saying its value of an
edge field: shapes (dot, square, diamond, triangle, circle, box, cross,
then repeating), the most common value first; numbers and bins get
tick, ticks2 and ticks3, low to high. marks=["dot", "tick"] gives the
marks in that order; marks={"bond": "slash2"} sets the listed values
only. One edge: e.edgemark = "dot", with markat (0 at the source to 1
at the target), marksize and markcolor. kind >> edgemark runs this.

### `getStyles()`

The saved styles: {name: [commands]}.

### `labelBy(field, show=True)`

labelBy(field) sets each node's (or edge's) label to its value of field
and shows the labels; labelBy(field, false) sets them without showing.

### `legendFor(field, title=None, encoding='auto', order='auto', reverse=False)`

legendFor(field) adds a legend explaining what the field shows on the
graph, as the last command that used it set it up: the colors after
colorize or colorBy (one entry per value, or a gradient for numbers),
the node sizes (edge widths) after resize, with each row its node at
that size, or the shapes after shapeBy. encoding="color", "size",
"width" or "shape" picks one instead (a field nothing has used: colors). The legend follows the graph: run
colorize, resize or the like again and it updates (until you add or
remove entries yourself).
order="value" lists the rows by value (text in natural order: dept2
before dept10), order="count" the largest group first; reverse=true
turns either around. By default sizes and color scales go by value and
one-color-per-category legends by count.

### `lineStyleBy(field)`

lineStyleBy(field) gives each value of an edge field its own line
style (solid, dashed, dotted, double, wave, taper, fuzzy, then
repeating), the most common value first. One edge: e.linestyle = "dashed";
the styles are solid, dashed, dotted, taper (narrows toward the
target), wave, double, fuzzy, gradient (source color to target color)
and flow (dashes moving toward the target).

### `polygon(sides)`

polygon(sides) is the node style for a regular polygon with that many
sides (3 to 64), a corner at the top: (dept == 'dept1').style = polygon(5).
polygonBy(field) sets one per node from a field.

### `polygonBy(field, smallest=3, largest=12)`

polygonBy(field) draws each node as a regular polygon whose number of
sides comes from a node field (as Gephi's Polygon Shaped Nodes): a whole
number field gives the sides directly (kept within smallest..largest);
any other field gives each value its own polygon, 3, 4, 5, … sides, the
most common value first.

### `removeLegend(legend)`

removeLegend(legend) or removeLegend(2) removes one legend (the number is the
one shown as <legend 2: …>; the × on a legend runs this).

### `removeLegends()`

removeLegends() removes every legend.

### `removeStyle(name)`

removeStyle(name) deletes a saved style.

### `shapeBy(field, levels=None, transform='linear', ordered=None, order=None)`

shapeBy(field) gives node shapes by a field. Categories (text, or a
field of group numbers such as louvain_class) get the most distinct
shapes first: circle, triangle, square, diamond, hexagon, rounded
square, octagon, then repeating, the most common value first; past
five, shapes get hard to tell apart, so color is the better choice.
Numbers get polygons with more sides for higher values: triangle,
square, pentagon, ... up to `levels` steps (default: one per value,
at most 6, i.e. up to an octagon), the values binned evenly after
transform= "linear", "log", "sqrt" or "rank" (equal counts).
ordered=true or false overrides the guess (e.g. shapeBy(kind,
ordered=false) for 1/2 codes). For categories, order= says which
value gets the first shape: the field's own order (dept.order = ...;
when it has none, "count": the most common first), "count", "value"
(dept2 before dept10), "text" (dept10 before dept2) or a list of values, e.g.
shapeBy(dept, order=['dept3', 'dept1']) (unlisted values follow, by
count). legendFor(field, encoding="shape") explains them, in the same
order with legendFor(..., order="value"). polygonBy(field) instead
reads a whole-number field as the number of sides itself.

### `table(seq=None, *more, sort=None, descending=None, docked=None, columns=None)`

table() opens the data table of all nodes; table(seq) shows just those
nodes or edges (e.g. table(sel), table(freq > 10), table(g.edges)), and
table(seq, sort=degree) in that order (largest first; descending=False
for smallest first). After >> it is an output format: x >> table prints
x as a table in the console, x >> table(degree, dept, sort=degree) with
those columns; rows of tuples, e.g. [(n, n.degree) for n in sel] >>
table(columns=["node", "degree"]), get those headers. x >>
table(docked=true) opens the data table with x instead (sort= and
descending= as above).

## Pie nodes, borders and edge bundling

### `borderBy(field, width=2.5)`

borderBy(field) gives node borders a distinct color per value of a
field (as colorize does for fills) and widens them (a display-wide
border width). Nodes with no value keep their border.

### `bundleEdges(field=None, strength=0.85, method=None, neighbors=10, angleStrength=1.2, stiffness=0.1, compatibility=0.6, cycles=6)`

bundleEdges() bundles edges that run alike, so the main flows stand
out of a hairball. Three methods:

```
bundleEdges()                 MINGLE (multilevel, saves "ink"): fast,
                              tree-like bundles; good for large graphs
bundleEdges(method="fdeb")    force-directed edge bundling: smooth,
                              organic curves; up to a few thousand edges
bundleEdges(louvain_class) through the centers of the groups of a
                              node field
```

strength 0..1 blends toward straight lines (0 = straight). MINGLE:
neighbors (edges compared with each), angleStrength (higher allows
sharper turns). FDEB: stiffness (of each edge), compatibility (0..1, how
alike edges must be to attract), cycles. Layouts and removeBundles()
straighten them again.

### `pieChart(fields, palette=None, labels=None)`

pieChart([f1, f2, ...]) draws each node as a pie whose slices are the
node's values of those numeric fields. pieChart(f) with one text field
reads each node's own list of values from it: v1.f = [12, 21, 12] gives
v1 three slices (slice k has the same color on every node).
palette=[colors] sets slice colors, or a color scale's name (palette="Set2",
see palettes); labels=[...] names the slices in the legend.

### `pieNeighbors(field)`

pieNeighbors(field) draws each node as a pie of its neighbors' values of
a categorical field (the most common values; the rest as "other").

### `removeBundles()`

Draw edges straight again after bundleEdges.

### `removePies()`

Draw nodes normally again (after pieChart / pieNeighbors).

## Grouping: collapse and expand

### `collapse(seq, name=None, show=None, **options)`

collapse(seq) replaces those nodes with one meta-node (see module help);
collapse(seq, "name") names it. show= draws it another way:
show="pie", by=dept (a pie of the members' depts), show="thumbnail" (a
small drawing of them), show="nodetrix" (as matrixGroup); see
groupRepresentations(). Returns the meta-node. Also a pipe:
(dept == 'dept4') >> collapse is collapse(dept == 'dept4'), and a field,
dept >> collapse(show="pie", by=degree), is collapseBy(dept, ...).

### `collapseBy(field=None, smallest=3, show=None, **options)`

collapseBy(field) collapses each group of nodes sharing a value of
field (with at least `smallest` members) into a meta-node named after
the value, then nudges nodes apart. With no field it finds communities
first (louvainClusters()). show= draws the groups another way, as in
collapse: collapseBy(louvain_class, show="pie", by=dept) shows what
each community is made of. expandAll() goes back.

### `expand(node)`

expand(node) brings back the nodes a meta-node stands for (also:
double-click it). Returns them. expand(list) expands each group in it
(louvainClusters() >> collapse >> expand).

### `expandAll()`

Expand every collapsed group (repeatedly, for nested groups).

### `groupLinks(mode=None, width=None)`

groupLinks(mode) chooses how links to and between collapsed groups
(meta-nodes and NodeTrix matrices) are drawn, now and for groups made
later; groupLinks() goes back to the defaults (one link per neighbor
for a meta-node, every link for a matrix):

```
"each"       every underlying link (a matrix's from its member's row
             or column)
"merged"     the same, drawn thick (width=, default 6), so links
             leaving neighboring rows blend into bands
"bundled"    every link; between two matrices those leaving the
             same sides gather into one band (Henry, Fekete and
             McGuffin 2007); for meta-nodes, as "each"
"aggregate"  one link per pair, as wide as the number of links it
             stands for, labeled with that number
```

width= sets the links' width in any mode.

### `isGroup(node)`

True if node is a collapsed group (meta-node).

### `matrixGroup(seq, name=None)`

matrixGroup(seq) collapses those nodes into one node drawn as their
adjacency matrix (NodeTrix, Henry, Fekete and McGuffin 2007): a row
and a column per member, ordered so that dense blocks show, a filled
cell for each edge between two members. Edges to the rest of the
graph stay one per member, attached at that member's row (left or
right side) or column (top or bottom), whichever faces the other end;
between two matrices an edge runs from a row of one to a column of
the other. expand(it) or a double-click brings the nodes back.
nodeTrix() does this for every community. Returns the matrix node.

### `nodeTrix(field=None, smallest=3)`

nodeTrix(field) draws each group of nodes sharing a value of field
(with at least `smallest` members) as an adjacency matrix, keeping the
node-link drawing between them (matrixGroup). Dense communities read
better as matrices; the sparse links between them read better as
lines. With no field it finds communities first (louvainClusters()).
Nodes are then nudged apart (noverlapLayout) to leave room for the
members' names. expandAll() goes back. Returns the matrix nodes.
The same as collapseBy(field, show="nodetrix").

### `nodeTrixLinks(mode='each', width=None)`

nodeTrixLinks(mode) is groupLinks(mode): how links between NodeTrix
matrices (and to other nodes) are drawn ("each", "merged", "bundled"
or "aggregate", the options of Henry, Fekete and McGuffin 2007).

### `ungroup(node)`

ungroup(group) expands a group and every group nested inside it, back to
the nodes it was made of (expand opens one level). Returns them.

## Several graphs: subgraphs and tabs

### `bibliographicCoupling(method='count', name=None)`

bibliographicCoupling() turns a citation network (citing paper ->
cited paper) into a new graph where two papers are linked when they
cite the same earlier work (Kessler 1963): `shared` counts their
references in common. Unlike co-citation it is fixed once the papers
are published, so it suits new papers that nobody cites yet.
method="salton" divides by the square root of the product of their
numbers of references. Opens as a new graph like cocitation().

### `closeGraph(name)`

closeGraph(name) discards a graph that isn't the current one.

### `cocitation(method='count', name=None)`

cocitation() turns a citation network (citing paper -> cited
paper) into a new graph where two papers are linked when later
papers cite them together (Small 1973): `shared` counts those papers.
Papers often cited together are usually about the same thing.
method="salton" divides by the square root of the product of the two
papers' citation counts, so two famous papers aren't linked just for
being famous. It opens as a new graph with the same nodes, fields and
positions (use(name) goes back).

### `graphNames()`

The graphs in this session; the current one first.

### `newGraph(name='untitled')`

newGraph(name) starts an empty graph and switches to it.

### `project(field, keep, method='count', name=None, backbone=None, alpha=0.05, samples=200, seed=0)`

project(kind, "woman") turns a two-mode network (people and the
events, groups or papers they belong to) into a one-mode network of
just the nodes whose `kind` is "woman": two are linked when they share
a neighbor of the other kind. It opens as a new graph (the two-mode
one stays; use(name) goes back), keeping fields and positions. Each edge
gets `shared` (how many neighbors in common) and `weight`, by method:

```
"count"    the number shared (default)
"jaccard"  shared / neighbors of either (0..1; removes the size
           effect of very active nodes)
"newman"   each shared neighbor adds 1/(its degree - 1), so a
           small event counts more than a crowded one (fractional
           counting, as for co-authorship)
"sri"      the simple ratio index of animal behaviour: groups seen
           together / groups either was seen in (= "jaccard")
"hwi"      the half-weight index: together / the mean of the two
           animals' numbers of groups (2x / (a + b)), which allows
           for animals missed when present (Cairns and Schwager 1987)
```

Each kept node also gets `affiliations`: its number of other-kind
neighbors. E.g. project(kind, "event") gives the event network.
backbone= keeps only the links whose number of shared neighbors is
higher than chance (one-sided p < alpha, no correction for testing
many pairs), and stores p in each edge's field p:

```
"hypergeometric"  given the two nodes' numbers of neighbors
                  (Tumminello et al. 2011)
"fdsm"            against `samples` random networks keeping every
                  node's number of neighbors exactly (curveball
                  swaps, seed=; Zweig and Kaufmann 2011)
"sdsm"            against the bipartite configuration model, which
                  keeps them on average (Neal 2014)
```

For sightings of animals in groups, backbone="fdsm" is the
data-stream permutation test of preferred associations (Bejder et al.
1998): who is seen together more than their numbers of sightings
explain.

### `renameGraph(name)`

renameGraph(name) renames the current graph.

### `subgraph(seq=None, name=None, induced=False)`

subgraph(seq) makes a new graph of exactly what seq selects, keeping
fields, positions and look, and switches to it: a set of nodes gives
those nodes and the edges among them (subgraph(dept == "dept3")); a
set with edges gives just those edges and their endpoints, plus any
nodes listed (subgraph(freq > 100) is the heavy-tie network;
subgraph(shortestPath(a, b)) is the path). induced=true keeps every
edge among the selected nodes instead. subgraph(seq, "name") names
the new graph; use(name) goes back. As showOnly does for the display.

### `use(name)`

use(name) switches to another graph of this session (see graphNames()).

## Time: ranges, years and the timeline

### `showTime(t, field=None, window=None)`

showTime(t) shows only the nodes and edges whose ranges contain time t
(elements without ranges stay visible); showTime(t, field) shows those
whose numeric field is <= t (window=w: only within the last w).
A field of dates works the same way: showTime("2021-03-04", date,
window=7) shows the week up to 4 March (window in days, or "12h",
"30min", "2w", "3mo", "1y"); t may also be "2021-03-04 18:00".
Edges are shown only when both ends are; with an edge field (when
each reply was posted), the nodes shown are those with an edge shown.

## Presentations (slides)

### `addSlide(note='', camera=None, at=None)`

addSlide(note) saves the current graph (as a state) and view as a slide;
camera=[x, y, zoom] is filled in by the page; at=k inserts it at k.

### `moveSlide(index, to)`

moveSlide(index, to) moves slide index to position to.

### `noteSlide(index, note)`

noteSlide(index, note) changes slide index's note.

### `removeSlide(index)`

removeSlide(index) deletes slide index.

### `showSlide(index, duration=1200)`

showSlide(index) morphs the graph to slide index's state and moves the camera.

### `slides()`

The slides' notes, in order.

## Data from the web: URLs, SPARQL, NDEx, Neo4j, packages

### `download(url, filename=None)`

download(url) saves a text file (CSV, a matrix, a node table, …) from
the web into the working folder and returns its name, so any command
that reads files can use it: makeFromCSV(download(edges_url),
download(nodes_url)). filename= the name to save as (default: the last
part of the URL). In the browser the server must allow cross-origin
requests (GitHub's raw.githubusercontent.com does).

### `graphql(query, endpoint, token=None, headers=None, variables=None)`

graphql(query, endpoint[, token]) runs a GraphQL query and returns its
data as Python dicts and lists. token is sent as a Bearer token.

### `installPackage(name)`

installPackage("name") installs a Python package into this session
(pure-Python wheels from PyPI, or Pyodide's own packages such as scipy),
in the background; a note appears when it's ready to import.

### `makeFromCypher(query, url='http://localhost:7474', user=None, password=None, database='neo4j')`

makeFromCypher(query, url, user, password) runs a Cypher query on a
Neo4j server's HTTP API and builds the graph from the nodes and
relationships it returns (properties become fields).

### `makeFromFile(filename, member=None)`

makeFromFile(filename) opens a graph file in any format GUESS reads,
choosing the reader from the file's extension or, when the extension
doesn't say (.xml, .txt, .json, …), from its content: GraphML, XGMML,
SBML, PSI-MI, KGML or GPML in .xml; PSI-MI TAB, SIF or CSV in .txt;
Cytoscape.js JSON or CX in .json. A Pajek .clu, .vec, .per or .cls adds
a field to the current graph instead (readPartition, ...). Compressed
files (.gz, .bz2, .xz, .zip) are unpacked first; for a zip holding
several graph files, name one: makeFromFile("data.zip", "edges.csv").
A zip with an __init__.gy is a project: openProject runs it.
Opening a file in the page (File → Open, or dropping it) does this.

### `makeFromGraphQL(query, endpoint, token=None, headers=None, variables=None)`

makeFromGraphQL(query, endpoint[, token]) builds a graph from a GraphQL
answer: every object with an id is a node, its plain values are fields,
and an object or list inside it is an edge (field: the GraphQL field's name).
Ask for id (and __typename, which becomes kind) on everything you want as
a node. An object without an id adds its values to the node above it,
unless it wraps one object with an id (edges { role node }): then its
values go on that edge.

### `makeFromGraphQLSchema(endpoint, token=None, headers=None)`

makeFromGraphQLSchema(endpoint[, token]) maps a GraphQL service: each
object, interface, union, enum or input type is a node, and each field
whose type is another of them is an edge (field: the field's name; many:
whether it holds many). A guide to what makeFromGraphQL can ask for.

### `makeFromNDEx(uuid, server='https://www.ndexbio.org')`

makeFromNDEx(uuid) opens a public network from the NDEx repository
(Cytoscape's network commons), with its attributes and layout.

### `makeFromOpenAlex(search, limit=200, mode='citations')`

makeFromOpenAlex("graph drawing") searches OpenAlex (the open
catalog of scholarly works, CC0) for works with those words in the
title, takes the `limit` most cited, and opens their citation network
(citing -> cited) with `title`, `year`, `cites` (citations from
anywhere), `venue` and `firstauthor`. mode="authors" opens a two-mode
paper-author network instead (kind = paper or author), ready for
project(kind, "author"). Ready for mainPath(), leidenClusters() and
the Text cookbook's recipes.

### `makeFromSPARQL(query, endpoint='https://query.wikidata.org/sparql', directed=True)`

makeFromSPARQL(query) builds a graph from a SPARQL query whose rows bind
?source and ?target (optionally ?sourceLabel / ?targetLabel, used as
labels; any other variables become edge fields). E.g. a Wikidata query
for "influenced by" links. Edges run from ?source to ?target
(directed=true, the default); directed=false makes them undirected.

### `makeFromSTRING(genes, species=9606, score=0.7, add=0, server='https://string-db.org')`

makeFromSTRING(["TP53", "MDM2", "ATM"]) opens the protein interactions
among those genes from the STRING database (string-db.org): species is
an NCBI taxon (9606 human, 10090 mouse, 4932 yeast, 7227 fly, 6239
worm, 3702 Arabidopsis, 511145 E. coli), score the minimum combined
confidence (0.4 medium, 0.7 high, 0.9 highest), add=n also brings in
the n proteins that interact most with the query. Genes may be a list
or one string separated by spaces/commas. Nodes get `description`,
`stringId` and `query` (true for the genes you asked for); edges get
`score` (also `weight`) and the evidence behind it: `experiments`,
`databases`, `textmining`, `coexpression`, `neighborhood`, `fusion`,
`cooccurrence` (each 0..1). STRING data are CC BY 4.0: cite it.

### `makeFromURL(url, format=None)`

makeFromURL(url) downloads a graph (GDF, GEXF, GraphML, GML, DOT, Pajek, DL, CSV,
RDF (Turtle, N-Triples, RDF/XML), Cytoscape's SIF, NNF, Cytoscape.js JSON, CX/CX2 and XGMML, PSI-MI TAB or XML, SBML, BioPAX, KEGG KGML, WikiPathways GPML, a .guess
session or a .py script) and opens it; format=".gexf" etc. when the URL doesn't end in the extension (the
biological formats are also recognized by their content).

### `makeFromWikipedia(title, limit=150, lang='en')`

makeFromWikipedia("Graph drawing") opens a page's link network: the
page, up to `limit` articles it links to, and every link among them
(directed: linking page -> linked page). Node `hop` is 0 for the start
page and 1 for the others; `indegree` then shows which linked
articles the neighborhood itself points to most (identifier pages
such as "Doi (identifier)", linked by citation templates, are left
out). lang= picks the
language edition ("de", "fr", ...). Wikipedia text is CC BY-SA; the
link structure is what's loaded here.

### `sparql(query, endpoint='https://query.wikidata.org/sparql')`

sparql(query[, endpoint]) runs a SPARQL query (Wikidata by default) and
returns the rows as a list of {variable: value} dicts.

## Standalone web pages (exportHTML)

### `exportEmbed(filename='graph.json', title=None, hidden=False, fields=True, states=None, sliders=None, script=True)`

exportEmbed("graph.json") writes the graph for embedding in your own
web page: the data as JSON and, next to it, guess-view.js (script=false
skips the script when you already have it). In the page:

```
<script src="guess-view.js"></script>
<guess-graph src="graph.json" style="height:500px"></guess-graph>
```

The element does everything exportHTML's page does (title=, states=,
sliders=, hidden=, fields= work the same way), and several can share a
page. From the page's own script: el.select("bob"), el.highlight(["bob",
"alice"]) (null clears), el.zoomTo(["bob", "alice"]) (center and zoom on
them), el.fit(), el.camera / el.setCamera({x, y, zoom}), el.showState(2);
the element fires "nodeselect" and "nodehover" events (event.detail has
the node's name, label and fields, or is null).

### `exportHTML(filename='graph.html', title=None, hidden=False, fields=True, states=None, sliders=None)`

exportHTML("graph.html") writes the graph as one self-contained web
page: open it in any browser, from disk or a web server, with nothing
else to install. It shows the graph as drawn here (colors, sizes,
shapes, labels, legends, images) and lets the reader pan and zoom,
search by name, hover for a node's fields, click to see its neighbors
and click a legend entry to hide or show that color.
states=[1999, 2000] (or states=true for every saved state) adds a player
that animates between states saved with saveState: positions, sizes,
colors and which elements are visible. sliders=["degree", "weight"]
adds a slider per number field that hides nodes or edges below it.
hidden=true includes hidden nodes and edges; fields=false leaves the
data fields out (a smaller, more private page).

## Live graph streams (Gephi streaming protocol)

### `stopStream()`

stopStream() stops every stream started with streamFrom.

### `streamFrom(url)`

streamFrom(url) follows a live graph stream in the Gephi streaming
format (Gephi's Graph Streaming plugin): an HTTP URL that sends one
JSON event per line, such as Gephi's own
"http://localhost:8080/workspace1?operation=getGraph", or a ws:// or
wss:// WebSocket sending one event per message. Nodes and edges are
added, changed and removed as events arrive (between commands, so a
long command delays them); new nodes appear next to a neighbor.
Streamed changes are not undo steps. stopStream() stops it. The
server must allow cross-origin requests (CORS) from this page.

## AI assistants (MCP bridge)

### `connectAssistant(port=7777)`

connectAssistant() connects this page to an AI assistant through the
GUESS MCP bridge (mcp/guess-mcp.mjs, which the assistant starts; see
the manual). The assistant can then run Gython here, read a summary
of the graph and the command help, and see the view. Everything it
runs appears in the console marked "assistant" and can be undone.
disconnectAssistant() ends it. port= must match GUESS_MCP_PORT.

### `disconnectAssistant()`

disconnectAssistant() disconnects the AI assistant (see connectAssistant).

## Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions

### `exportCYJS(filename='graph.cyjs')`

exportCYJS("graph.cyjs") writes the graph as Cytoscape.js JSON, which
Cytoscape (File → Import → Network from File) and Cytoscape.js read:
every field as data, positions, and each node's color, size and
shape as data (color, width, height, shape) for a style to map.

### `makeFromCX(filename, directed=True)`

makeFromCX("network.cx2") replaces the graph with a network in CX2
or CX (version 1), the formats of NDEx and Cytoscape's exchange
format: attributes (typed as declared), node positions, and the
default and per-node colors, sizes and shapes. Nodes are named by
their `name` (a name two nodes share gets the id added). CX edges have
a direction, as in Cytoscape, so they load directed by default
(directed=true); directed=false loads them undirected.

### `makeFromCYJS(filename)`

makeFromCYJS("network.cyjs") replaces the graph with Cytoscape.js
JSON, as Cytoscape exports for the web (File → Export → Network to
File → Cytoscape.js JSON) and as Cytoscape.js uses: each node's and
edge's data become fields, positions are kept, and compound (group)
nodes become the field `parent` of their members. Nodes are named by
their `name` (or label); a name two nodes share gets the node's id
added. exportCYJS writes the format.

### `makeFromCYS(filename, network=None)`

makeFromCYS("session.cys") opens a network from a Cytoscape session
file: its attributes, and positions, colors, sizes and shapes from
its view. A session can hold several networks: the first opens and
the others are listed; makeFromCYS(file, "name") or
makeFromCYS(file, 2) opens another, and makeFromCYS(file, "all") opens
each as a graph of its own (tabs above the graph; use(name) switches).
Styles (Cytoscape's visual mappings) aren't read.

### `makeFromNNF(filename)`

makeFromNNF("nested.nnf") replaces the graph with a Cytoscape nested
network file: lines `network node` (a node in a network) and `network
source type target` (an edge), # comments. Every network's nodes and
edges are loaded together: `network` says which network(s) each node
and edge is in, and a node named after a network (one that stands for
it, nested inside another) has that name in `nested`. So
showOnly(network == 'M1') shows one network, and
collapse(network == 'M1') folds a nested network into a node.

### `makeFromSIF(filename, directed=False)`

makeFromSIF("network.sif") replaces the graph with a Cytoscape SIF
file (simple interaction format): each line is `source type target
[target …]`, or a lone node name. If the file has tabs, fields are
tab-separated and names may contain spaces; otherwise names are
separated by spaces. The type goes in the edge field `interaction`
(colorize(interaction) shows it). Edges are undirected by default
(directed=false); directed=true makes every edge run from source to
target.

### `makeFromXGMML(filename)`

makeFromXGMML("network.xgmml") replaces the graph with an XGMML file,
Cytoscape's XML format: node and edge attributes (typed: string,
integer, real, boolean; lists joined with '; '), and each node's
graphics: position, size, fill and outline color and shape. Files
with bare '&' characters (a common fault) are repaired as they are
read.

## Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML

### `makeFromBioPAX(filename, mode='sif')`

makeFromBioPAX("pathway.owl") opens a BioPAX level 3 pathway (as
Reactome, Pathway Commons and WikiPathways export them) as a simple
network of molecules, after Pathway Commons' SIF rules: a reaction
links what it uses to what it produces ("used-to-produce"); the
controller of a reaction (a catalysis or other control) links to what
it changes ("controls-state-change-of", or "controls-production-of"
for small molecules) with the `sign` (activation, inhibition); the
regulator of a gene's expression links to its product
("controls-expression-of"); molecular interactions link their
participants ("interacts-with"); and each complex is a node linked
to its components ("in-complex-with"). Forms of the same protein
(states, places) are one node. mode="reactions" keeps the reactions
as small nodes instead, with left, right, controller and participant
edges.

### `makeFromGPML(filename)`

makeFromGPML("WP707.gpml") opens a WikiPathways pathway (GPML 2013a
or 2021), drawn as on WikiPathways: data nodes at their positions,
with their colors, shapes and database references (`xref_db`,
`xref_id`). Interactions become edges with their `arrow`
(mim-conversion, mim-catalysis, mim-inhibition, Arrow, TBar, …). An
interaction that ends on another one (a catalysis on a conversion)
meets it at a small anchor node; groups that interactions point at
become nodes, and members have the group in `group`.

### `makeFromKGML(filename)`

makeFromKGML("hsa04115.xml") opens a KEGG pathway map (KGML), drawn
as on KEGG: genes, compounds and linked maps at their positions, in
their colors and shapes, labeled with the first name. Relations
become directed edges with `kind` (PPrel, GErel, ECrel, PCrel) and
`subtype` (activation, inhibition, phosphorylation, …); reactions
become edges from substrates to products with the `enzyme`. Entries
in a group (a complex) have the group in `group`.

### `makeFromMITAB(filename, merge=True)`

makeFromMITAB("interactions.txt") opens molecular interactions in
PSI-MI TAB (MITAB 2.5, 2.6 or 2.7), as IntAct, BioGRID, MINT and the
IMEx databases export them. Each interactor becomes a node named by
its gene name when the file gives one (else its short label or
identifier), with `ident`, `taxid`, `species`, `kind` and `aliases`.
Each pair becomes an edge with the detection `method`, `kind`
(interaction type), `pubmed`, `author`, `sourcedb`, `interaction` ids
and IntAct's `miscore`; repeated evidence for a pair is merged into
one edge with an `evidence` count (merge=false keeps one edge per
line). An interactor paired with itself is a self-loop.

### `makeFromPDB(source, cutoff=8.0, chain=None)`

makeFromPDB("1ubq") or makeFromPDB("protein.pdb") turns a protein
structure into a residue contact network: one node per amino acid
(named like LYS48, with `residue`, `aa` (one letter), `seq`, `chain`,
`structure` = helix, strand or coil from the file's HELIX/SHEET
records, and its alpha-carbon's 3D position `x3`, `y3`, `z3`). Edges
join residues next to each other along the chain (kind "chain") and
residues whose alpha carbons are closer than `cutoff` angstroms
(kind "contact", with `distance`). A four-character PDB id is
downloaded from RCSB (files.rcsb.org); .pdb and .cif (mmCIF) files
are read. chain="A" keeps one chain. Nodes are placed by the
structure's two main directions, so the picture looks like the
folded protein seen from its widest side.

### `makeFromPSIMI(filename, merge=True)`

makeFromPSIMI("interactions.xml") opens molecular interactions in
PSI-MI XML (2.5 or 3.0), with the same nodes and fields as
makeFromMITAB. An interaction with more than two participants is
expanded into pairs: from the bait to each prey when a bait is named
(spoke expansion), otherwise between every pair (matrix expansion);
the edge field `expansion` says which.

### `makeFromSBML(filename, reactions='nodes')`

makeFromSBML("model.xml") opens a systems biology model (SBML level
2 or 3). Species become nodes (`compartment`, `initial` amount or
concentration, `sbo`); each reaction becomes a small gray node, with
directed edges from its reactants and modifiers and to its products
(`role`, `stoichiometry`). reactions="edges" draws each reaction as
edges from reactants (and modifiers) to products instead. A species
name used in two compartments gets the compartment added, as
"ATP [cytosol]". Positions from the SBML layout package are kept.

## Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML

### `exportJSON(filename='graph.json', format='graphology')`

exportJSON("graph.json") writes the graph for sigma.js and graphology
(graph.import(data)): nodes with label, x, y, size, color and every data
field, edges with weight, size, color and fields; hidden elements are
marked hidden. format="sigma" writes the older sigma.js JSON ({nodes:
[{id, label, x, y, size, color, attributes}], edges: [...]}) that
Gephi's JSON Exporter makes. Offered as a download.

### `exportKML(filename='graph.kml', lat=None, lon=None)`

exportKML("graph.kml") writes the graph for Google Earth and other
maps: each node with coordinates a placemark (its color, label and
fields), each edge between two placed nodes a line (its color and
width). Coordinates come from the latitude/lat and longitude/lon/lng
fields, or name them: exportKML("x.kml", lat="y", lon="x"). Offered as
a download.

### `exportSHP(filename='graph.zip', lat=None, lon=None)`

exportSHP("graph.zip") writes shapefiles for GIS (QGIS, ArcGIS) in a
zip: nodes.shp (points, with name, label, color and the node fields)
and edges.shp (lines between placed nodes, with source, target,
weight, color and the edge fields), in WGS 84 longitude/latitude.
Coordinates come from latitude/lat and longitude/lon/lng fields, or
name them with lat= and lon=. Field names are cut to 10 characters,
as the format requires. Offered as a download.

### `makeFromBluesky(handle, depth=1, limit=100, mode='follows', maxNodes=500)`

makeFromBluesky("alice.bsky.social") opens a Bluesky account's
network from the public API: the account and up to `limit` accounts it
follows, with directed "follows" edges. mode="followers" fetches who
follows it instead, "both" both. depth=1.5 makes the ego network:
the account, its accounts and every follow among them all (both
ways), but no one else (about n^2/60 requests for n accounts, so keep
limit modest);
makeFromBluesky("alice.bsky.social", depth=1.5, mode="both").
depth=2 also fetches the same for each account found, adding the ties
among them and new accounts, up to maxNodes accounts in all. Nodes are
named after their handles with punctuation as underscores, so they are
variables (bsky.app is bsky_app; the handle field keeps bsky.app), and
get did, followers, follows, posts and description; labels are
display names.

### `makeFromCooccurrence(filename, column=None, separator=';', sheet=None, keep=True)`

makeFromCooccurrence("papers.csv", "authors") builds a network of the
values that share a cell: each row's list (split at separator, ";" by
default; also "," or "|") links every pair in it, as co-authors on a
paper or keywords on an article. Nodes get `count` (rows they appear
in); edges `weight` (rows they share). Works on .csv, .tsv and .xlsx
(sheet= picks a sheet); column= is a header name or a number (0 =
first; default: the first column whose cells hold lists). keep=true
also adds a node for a value that never shares a row.

### `makeFromExcel(filename, sheet=None, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True)`

makeFromExcel("data.xlsx") replaces the graph with an Excel workbook
read as makeFromCSV reads tables: an edge sheet (Source, Target[, Type,
Weight, Label, ...]), an adjacency matrix or list; with a node sheet
(Id[, Label, ...]) too when the workbook has one. sheet= picks the edge
sheet by name or number (0 = first); nodes= names the node sheet, or
another file (.xlsx or .csv). Other columns become fields; edges are
undirected by default (directed=false) unless a Type column says
otherwise, and directed=true makes edges without a Type directed. makeFromCSV("data.xlsx") does the same.
source=, target=, interaction=, weight= and header= choose the edge
sheet's columns as in makeFromCSV.

### `makeFromJSON(filename)`

makeFromJSON("graph.json") replaces the graph with graphology JSON
(sigma.js 2 and later; what exportJSON writes) or the older sigma.js
JSON that Gephi's JSON Exporter makes: positions, sizes, colors,
labels, hidden elements, directed or undirected edges, weights, and
every other attribute as a field.

### `makeFromRDF(filename, format=None, types=True)`

makeFromRDF("data.ttl") replaces the graph with RDF data (Turtle,
N-Triples or RDF/XML, by extension or content; format="turtle", "nt"
or "xml" to say). Each resource becomes a node (labeled by rdfs:label,
foaf:name, skos:prefLabel or its local name; its IRI in `uri`), each
property linking two resources an edge (its name in `predicate`), and
each literal property a node field (numbers and booleans typed).
types=false keeps rdf:type as a `type` field instead of edges to class
nodes. For SPARQL endpoints use makeFromSPARQL.

## States and morphing

### `analyzeStates(analysis, states=None)`

analyzeStates(pagerank) runs an analysis in every saved state,
counting only what each state shows (shownOnly), and saves the fields
it sets into that state: then pagerank[2000] reads a node's score in
2000, and plotTrajectory(v1, measure=pagerank) charts it across the
states. analysis: a command (pagerank, betweenness, louvainClusters)
or any function of no arguments (lambda: pagerank(damping=0.9)).
states= the names (all saved states by default). The graph goes back
to how it was afterward.

### `getEdgeAppearAfter()`

The current edgeAppearAfter fraction (see setEdgeAppearAfter).

### `getEdgeDisappearBy()`

The current edgeDisappearBy fraction (see setEdgeDisappearBy).

### `getNodeAppearAfter()`

The current nodeAppearAfter fraction (see setNodeAppearAfter).

### `getNodeDisappearBy()`

The current nodeDisappearBy fraction (see setNodeDisappearBy).

### `getStates()`

Names of the saved states.

### `layoutStates(states=None, stability=0.5, online=False, groups=None, seed=0)`

layoutStates() lays out every saved state again so that a sequence
reads well: the states as a whole are laid out once, then each state
on its own, pulled toward that shared layout by stability (0..1).
stability=1: a node is in the same place in every state (only what
changes moves: easy to follow, but each state is drawn less well);
0: each state is laid out for itself (then turned to line up with the
others). In between trades one for the other (Foresighted Layout
with Tolerance, Diehl and Goerg). states= the names, in order (all
saved states by default). Keeps the graph's scale; changes only the
saved positions, so morph(state) or stateGallery() shows them.
online=true lays out the states one after another instead, each
starting where the one before left off and pulled toward it, the
harder the longer a node has been there (a new node starts among its
neighbors): for long sequences or ones still growing, and graphs
too big to lay out all at once. groups=community_track (a node
field, best one from trackCommunities) gives each group one place
for the whole sequence and pulls members toward it, so a group
stays put and a node that changes group visibly moves to its new
one (not with online=true). Returns a row per state: its nodes and
how far they moved, on average, from the state before.

### `loadState(state)`

loadState(state) loads a state saved with saveState: restores which
nodes and edges exist and all their values.

### `morph(state, duration=1000, align=False, staged=True, path='straight', center=None, follow=True)`

morph(state) animates from the current display to a saved state over
`duration` ms. align=true first turns (and if it helps, mirrors) and
shifts the state's layout to sit as close as it can to the current one,
so nodes don't travel only because a layout came out rotated (states
laid out separately); the graph then ends up turned, not exactly as
saved, so it's off by default and wrong where orientation means
something (a map, axes).
staged=true animates in steps: what goes fades out (in red), then the
nodes move, then what comes fades in (in green); staged=false does it
all at once (timed by setNodeAppearAfter and the like).
path="polar" moves nodes along arcs around center (a node: from
where it is to where it goes; by default the middle of the graph)
instead of in straight lines: easier to follow when a radial or
circular layout turns or changes its center (recenter does this).
follow=true (the default) moves the view with the nodes to fit where
they end up; follow=false leaves the camera where it is.

### `recenter(node, duration=1000)`

recenter(node) lays the graph out as a radial tree around node
(radialLayout) and animates there along arcs, so the move reads as the
tree turning about its center rather than everything flying across
(Yee, Fisher, Dhamija and Hearst, Animated exploration of dynamic
graphs with radial layout, 2001). The new center takes the old one's
place on screen, and the old center stays in the same direction from
it, so a series of recenter() calls walks through the graph
without losing your bearings.

### `saveState(state)`

saveState(state) saves the current graph (which nodes and edges exist,
and all field values) as a state named `state`, for loadState, morph and
field[name].

### `scratch()`

with scratch(): runs the block, then puts the graph back as it was
(which nodes and edges exist, and every value): for trying things out,
such as removing nodes and measuring the result. Fields made inside the
block are removed too; print or keep in variables what you want to keep.

### `setEdgeAppearAfter(v)`

Fraction (0..1) of a morph by which edgeAppearAfter takes effect.

### `setEdgeDisappearBy(v)`

Fraction (0..1) of a morph by which edgeDisappearBy takes effect.

### `setNodeAppearAfter(v)`

Fraction (0..1) of a morph by which nodeAppearAfter takes effect.

### `setNodeDisappearBy(v)`

Fraction (0..1) of a morph by which nodeDisappearBy takes effect.

### `shownOnly()`

with shownOnly(): ... runs the block as if hidden nodes and edges
weren't there, then puts them back. Analyses (pagerank(),
betweenness, louvainClusters(), graphStats() ...) normally count every
node and edge, shown or not; inside the block they count only what
is shown, as in a state made by makeSnapshots or revealUpTo. Results
stored in fields stay (hidden nodes get the field's default).
analyzeStates does this for every saved state.

### `sideBySide(right=None, left=None)`

sideBySide("before") splits the display in two: the live graph on the
left, the saved state "before" on the right, each drawn as it was saved
(positions, colors, sizes, which nodes and edges exist). Pointing at a
node or edge on one side highlights the same one on the other; clicking
one on the right selects it in the live graph. sideBySide("a", "b")
shows state "b" on the left instead of the live graph. sideBySide()
compares with the latest saved state; sideBySide(false) closes the
split. Each side's menu switches it to another state. The right side
marks what differs from the left: nodes only on the right get a green
border, nodes only on the left show as faint red ghosts.

## Ranges (existence intervals)

### `addRange(obj, spec)`

Attach an existence range like "1,5-10,20" to nodes/edges (adds to any existing range).

### `getRange(obj)`

The range of a node or edge as a string.

### `searchContained(spec)`

Nodes and edges whose range lies inside the given range.

### `searchContains(spec)`

Nodes and edges whose range contains the given range.

### `searchExact(spec)`

Nodes and edges whose range equals the given range.

### `searchOverlap(spec)`

Nodes and edges whose range overlaps the given range.

## Charts

### `exportChart(chart=None, filename='chart.png')`

exportChart(chart, "name.pdf") saves a chart as an image: .svg
(vector, colors and fonts written in), .png (three times screen
resolution), .pdf (vector) or .json (a Vega-Lite spec with the data
in it, for the Vega editor or Altair). chart is what a chart command returned
(c = plotHistogram(degree)), a chart's title, or None for the newest
chart. Like exportPNG, the file is downloaded, or added to the zip
after startImages(), so a loop can save one per step:

```
startImages("charts.zip")
for f in [degree, pagerank, betweenness]:
    plotHistogram(f).save(f.name + ".svg")
stopImages()
```

The same as the save button in the chart's title bar.

### `liveCharts(on=True)`

liveCharts() makes every chart live, now and from now on: each is
recomputed after any command that changes the graph or the display.
liveCharts(False) turns that off. (The Live button on a chart does it
for one chart.)

### `plotChord(field, weight=None, count=12)`

Chord diagram of the links between the groups of a node field: each
group an arc on a circle (its length the group's total links), each
ribbon the links between two groups (its width at each end the flow out
of that end; a ribbon back into the same arc is the links inside a
group). Directed edges count from source to target; undirected ones
both ways. weight= (an edge field) sums it instead of counting edges.
Click an arc to select its nodes, a ribbon to select its edges.
Chord diagrams read best with about ten groups (Wang et al.,
CHORDination, 2024): beyond count (12) the smallest groups are merged
into "(other)"; count=0 shows them all. With directed edges each
ribbon fades from its main source to its target, as that study's
experts preferred.

### `plotDistrib(field, sortField=None, log=False, horizontal=False)`

Each element's value of field, in rank order (or ordered by sortField).
log=true draws the values on a log axis; horizontal=true draws a row
per element, largest at the top. Dragging across bars selects them; the
range stays, drag it to move it, right-click it for the menu,
double-click it to clear it.

### `plotFrequency(field, log=False, cumulative=False, fit=False, kmin=None, shift=0)`

plotFrequency(degree) plots, for each value of a numeric field, the
fraction of nodes (or edges) with that value: the degree distribution
p(k). log=true draws both axes on log scales (a power law is then a
straight line; zeros are left out). cumulative=true plots the fraction
with that value or more (the complementary cumulative distribution,
smoother for heavy tails). Pointing at the chart highlights the
elements with that value. fit=true adds a power law fitted by maximum
likelihood (fitPowerLaw; kmin= fixes where it starts, shift= fits k + shift)
as a dashed line.

### `plotHistogram(field, bins=10, log=False, title=None, horizontal=False)`

Histogram of a numeric field's values in `bins` equal-width bins.
log=true uses bins of equal width on a log scale (for heavy-tailed
values such as degree; values <= 0 are left out) and a log count axis.
A list of numbers works too (eigenvalues, delivery times):
plotHistogram([...], 20, title="Eigenvalues"). horizontal=true draws
the bars across, one row per bin.

### `plotLine(data, title='Chart', xlabel='x', ylabel='y', log=False, logX=None, logY=None, dots=False, xrange=None, yrange=None, dashed=None, highlight=None, palette=None, links=None)`

plotLine(data) draws a line chart of [(x, y), ...] pairs;
plotLine({"infected": pts1, "recovered": pts2}) draws one line per
series. log=true makes both axes logarithmic (or logX=/logY= one of
them; points <= 0 are left out). dots=true marks each point. A chart
with the same title replaces the last one, so calling it in a loop
updates it. yrange=(lo, hi) fixes the y axis (e.g. (0.8, 1) for values
near 1), xrange= the x axis. dashed=["fit", ...] draws those series
dashed and without dots (for theory curves and fits), and
highlight=["this network"] draws those series' points large, so a single
point stands out among simulated ones. palette={"infected": red,
"infected (theory)": red} sets series colors, e.g. to give a theory
curve its data's color; a list goes in series order, and a color
scale's name (palette="Set2") takes its colors in turn.
links={name: elements} ties a line to nodes or edges: pointing at it
highlights them, clicking selects them, and pointing at them in the
graph thickens the line.

### `plotScatter(x, y=None, log=False, logX=None, logY=None, ends=False, title=None, xlabel=None, ylabel=None, line=None, xrange=None, yrange=None, elements=None)`

plotScatter(degree, betweenness) plots one dot per node (or edge) at
(x, y), in its own color; pointing at a dot highlights its element and
clicking selects it. plotScatter(age, ends=true) plots, for every edge,
the value of a node field at one end against the other (both ways round
for undirected edges), which shows assortative mixing. Data works too:
plotScatter([(x, y), ...]) or plotScatter({"name": points, ...}).
log=true uses log scales on both axes (logX=/logY= for one; values <= 0
are left out). line=[(x0, y0), (x1, y1), ...] adds a reference line,
e.g. y = x. xrange=/yrange=(lo, hi) fix the axes. elements= plots just
those nodes or edges. Dragging a box around dots selects them; the box
stays, drag it to move it, right-click it for the menu, double-click it
to clear it. A chart with the same title replaces the last one.

### `plotSizes(field, horizontal=False)`

Bar chart of how many elements share each value of field (largest first).
horizontal=true draws a row per value, which leaves room for long names.

### `plotSizesPie(field)`

Pie chart of how many elements share each value of field.

### `showDendrogram(merges=None, nodes=None, heights=None, cut=None, field=None, title=None, paint=False)`

showDendrogram() draws the tree of the last walktrapClusters() or
fastGreedyClusters(); showDendrogram(merges, nodes) draws any
hierarchy: merges is a list of pairs in merge order, where 0..n-1 are
the nodes (leaves) and merge i makes cluster n + i (igraph's and
scipy's convention). heights= gives each merge's height (default: its
step). cut=k colors the k groups left when the last merges are undone,
and field="name" also stores each node's group (0 = largest) in a node
field. Pointing at a branch highlights its nodes; clicking selects them.

### `showMatrix(order=None, weight=None, nodes=None, title=None, numbers=False, rows=None, cols=None, matrix=None)`

showMatrix() draws the adjacency matrix: a row and a column per
node, and a dark cell where an edge joins them (darker for a bigger
`weight` field value, when given). order=field sorts the rows and
columns by that field (a community, a group, a degree), with lines
between groups, so blocks and nested patterns show; nodes= limits it
to some nodes. Rows run from the sending node to the receiving one
for directed edges. Parallel edges add up; an undirected self-edge
counts 2 on the diagonal (1 if directed), as in the usual definition.
order="rcm" (reverse Cuthill-McKee) or order="seriation" (spectral, by
the Fiedler vector) reorder rows and columns so that ties gather near
the diagonal and blocks show without a field; order="dendrogram"
uses the leaf order of the last hierarchy (hierarchicalClusters,
walktrapClusters, ...).
numbers=true writes each cell's value, zeros included (for small
matrices). rows= and cols= give two sets of nodes for a rectangular
matrix, e.g. the incidence matrix of a two-mode network:
showMatrix(rows=(kind == 'group'), cols=(kind == 'person'), numbers=true).
Hovering a cell highlights its edge and two nodes; clicking selects
them. Up to 600 rows and columns. matrix= draws a matrix of values
for every pair instead of the edges (communication(...),
readMatrix(...); m.show() does the same).

## Interface building (panels, widgets, timers, events)

### `Action(name, label=None)`

Action(name): one of GUESS's own commands for a menu or toolbar: "open",
"save", "png", "svg", "sample", "share-link", "share-viewer", "table",
"style", "filter", "variables", "help", "history", "search", "stop",
"tour", "manual", "fit", the tools "tool:select", "tool:lens",
"tool:path", "tool:heat", "tool:paint", "tool:cluster", "tools"
(the whole tool strip, for a toolbar) and "source" (an app's code).

### `after(seconds, fn, name=None)`

Call fn() once after `seconds` seconds; returns a timer with .stop().
name= as for every().

### `Button(*a, **k)`

Button(text, onClick=fn): calls fn() when clicked; .enabled turns it on/off.

### `Chart(*a, **k)`

Chart(lambda: plotHistogram(degree)) puts a chart inside a panel
instead of the dock: the function makes the chart (any plot command, or
an Altair chart) and runs again after every command, so the chart
follows the graph. .refresh() redraws it now.

### `Checkbox(*a, **k)`

Checkbox(text, checked=False, onChange=fn): calls fn(checked) when toggled.

### `Column(*a, **k)`

Column(*widgets): widgets one under another.

### `Dropdown(*a, **k)`

Dropdown(options, value=None, label="", onChange=fn): a choice list; calls
fn(value) when the selection changes.

### `every(seconds, fn, name=None)`

Call fn() every `seconds` seconds; returns a timer with .stop().
name="sim" replaces (stops) an earlier timer of that name, and
stopTimers("sim") stops it.

### `everyPaced(fn, steps=None, slow=0.9, fast=0.15, ramp=3, name=None)`

everyPaced(fn) calls fn() again and again, slow-fast-slow, so a
process can be followed on screen: `slow` seconds apart for the first
`ramp` calls, speeding up to `fast`, and slowing down again over the
last `ramp` calls. Give steps= when the number of calls is known, or
let fn() return how many calls are left (an int); returning False
stops. Returns a timer with .stop().

### `getTimer(name)`

getTimer("sim"): the running timer started with name="sim" (every,
after, everyPaced), or None if there is none or it has stopped.

### `Group(*a, **k)`

Group(title, *widgets, collapsed=False): a titled box that can be folded.

### `Label(*a, **k)`

Label(text): a line of text in a panel; set .text to change it.
Label(lambda: f"{len(sel)} selected") is live: the function runs again
after every command and the label follows.

### `linkTo(element, text=None)`

linkTo(element) is Markdown for a small chip naming a node (or edge):
in a Markdown panel, pointing at the chip highlights the element in the
graph and clicking selects it. Good for listing a queue, a path or
search results beside the graph:

```
Markdown(lambda: "Queue: " + " ".join(linkTo(n) for n in queue))
```

text= replaces the shown name (e.g. "v3 (d=2)").

### `Markdown(*a, **k)`

Markdown(text): a block of formatted text in a panel (headings, **bold**,
*italics*, `code`, lists and links). Set .text to change it; a function
makes it live, like Label.

### `Menu(title, *items)`

Menu(title, *items): a menu for ui.menubar; items are MenuItem, Action,
Separator (or "-").

### `MenuItem(*a, **k)`

MenuItem(label, run="code" or onClick=fn, shortcut=""): an item for
Menu(...) or a menu bar. run= runs Gython as a command (one undo step).

### `openURL(url)`

Open a web page in a new browser tab.

### `Panel(*a, **k)`

Panel(title, *widgets, position="bottom", vertical=False). Show with
ui.dock(p), or place it with ui.layout(left=p, …). position is "bottom",
"right" or "left".

### `PlayButton(*a, **k)`

PlayButton(step, every=0.6, text="Run", pauseText="Pause"): a button that
runs step() again and again and pauses on the next click. step() returning
False ends the run (as does steps=, a number of calls); paced=True runs it
slow-fast-slow (everyPaced; slow=, fast= and ramp= as there). onDone=fn is
called when a run ends by itself.
.play(), .pause() and .playing work from code.

### `Row(*a, **k)`

Row(*widgets): widgets side by side.

### `Separator()`

Separator(): a line between menu or toolbar items.

### `Slider(*a, **k)`

Slider(min, max, value=None, step=1, label="", onChange=None, onSlide=None).
onChange fires on release, onSlide while dragging.

### `Step(*a, **k)`

Step(title, *widgets, onEnter=None): one step of a Story, a stretch of
text (and controls) the reader scrolls through. onEnter() runs when the
step comes into view: set the graph up for what the step says.

### `stopTimers(name=None)`

stopTimers() stops all timers; stopTimers("sim") only the one
started with name="sim" (every, after, everyPaced).

### `Story(*a, **k)`

Story(Step("Start", Markdown(...), onEnter=fn), Step(...), ...): a
scrollytelling column. The steps run down the panel with room between
them; as the reader scrolls, the step that reaches the middle becomes
the current one (the others fade), its onEnter() runs, then the Story's
onChange(title), as for Tabs. The graph beside it stays put and changes
with the story. .selected is the current step's title; setting it
scrolls there.

### `Tab(*a, **k)`

Tab(title, *widgets): one page of a Tabs.

### `Tabs(*a, **k)`

Tabs(Tab("Network", …), Tab("Style", View("style")), …): tabbed pages
in a panel; .selected is the title of the tab showing.

### `TextField(*a, **k)`

TextField(value="", placeholder="", onEnter=None): onEnter(text) on Return.

### `View(*a, **k)`

View(name) puts one of GUESS's own views inside a panel or tab: "table"
(the data table), "style", "filter", "variables", "help", "timeline" or
"console".

## Sessions and apps

### `exportApp(filename='app.guess', script=None)`

Save a session that opens as an app: with ?app=1 the console is hidden
and `script` (Gython source, or the name of a .py file) runs on load —
e.g. to dock panels and set graphevents handlers.

### `makeFromSession(filename)`

Load a .guess session file, replacing the current graph.

### `saveSession(filename='session.guess')`

Save the graph, fields, states, hulls, legends and view to a .guess file
(downloaded by the browser). User variables are not saved.

## SQL

### `sql(query)`

Two tables are materialized in an in-memory SQLite database on each call:


```
nodes(name, <every node field>)
edges(__edgeid, node1, node2, directed, <every edge field>)
```



```
sql("SELECT dept, count(*) FROM nodes GROUP BY dept ORDER BY 2 DESC")
sql("SELECT name FROM nodes WHERE x > y")            -> a set of nodes
sql("SELECT __edgeid FROM edges WHERE freq > 100")   -> a set of edges
sql("UPDATE nodes SET color = 'red' WHERE dept = 'dept3'")
```


SELECTs whose only column is `name` (nodes) or `__edgeid` (edges) return graph
elements, so they combine with the rest of Gython; other queries return rows.
UPDATEs are written back through the normal field setters (the display
updates). Inserting or deleting rows is not supported — use addNode/remove.

## Output formats: tables, summaries and counts in the console

### `formats()`

formats() lists the kinds of values, the format each is shown in, and
the formats there are (see setFormat, showAs and value >> format).

### `resetFormats()`

resetFormats() goes back to the default output for everything.

### `setFormat(target, format=None)`

setFormat(kind, format) shows every value of that kind in format from now
on: setFormat("groups", table), setFormat("set", summary). The kind can
instead be a command, for just its results: setFormat(louvainClusters, table).
Kinds: node, edge, set, groups, values, fieldvalue, dict, other. format can
be a function: it gets the value and returns what to show.
setFormat(kind) (or format None) goes back to the default.

### `showAs(value, format='list')`

showAs(value, format) prints value in an output format, as value >> format
does: showAs(louvainClusters(), table), showAs(sel, "summary"). Formats: list,
folded, table, summary, count, plain (see formats()).

## Colors

### `averageColor(c1, c2)`

The color halfway between two colors.

### `distinctColors(count, seed=1)`

distinctColors(count): count clearly different colors (as "r,g,b" strings), the
most different first — the categorical palette colorize(field) uses.

### `generateColors(*args, palette=None, count=None)`

generateColors(start, end, count) or generateColors(start, middle, end,
count): count colors along a gradient. generateColors(palette="viridis",
count=8) (or generateColors("viridis", 8)): count colors from a color
palette (see palettes).

### `randomColor(alpha=None)`

A random color "r,g,b"; randomColor(alpha) adds an alpha (0..255).

## Color scales: ColorBrewer, viridis, turbo, Tableau and more

### `addPalette(name, colors, kind='categorical')`

addPalette("100distinct", distinctColors(100)) adds a palette of
your own, usable by name anywhere a palette is: dept >> color(palette=
"100distinct"), colorize(dept, "100distinct"). colors is a list of colors
(names, "#hex" or "r,g,b"); kind is "categorical" (each value takes the
next color, the largest group first) or "sequential" / "diverging"
(colors spread over the sorted values). A list also works directly:
dept >> color(palette=[red, blue, green]). Palettes you add last until the
page is reloaded (add them again then, or keep the line in a script).

### `palette(name)`

palette("viridis") is that palette: .colors() lists its colors, .at(0.3) is the color 30%
of the way along, .colors(5) five colors from it, .reversed() runs the
other way. Anywhere a palette is taken, its name works too:
colorBy(degree, "viridis"), colorize(dept, "Set2"),
generateColors("RdBu", 7), GradientLegend("magma", 0, 10). Add "_r" to
a name to reverse it ("viridis_r"). palettes() lists them all.

### `palettes(kind=None)`

palettes() lists the built-in palettes with a preview of each:
sequential (Blues, viridis, magma, turbo, …), diverging (RdBu, Spectral,
…), cyclical (rainbow, sinebow) and categorical (Set2, tableau10, …).
palettes("diverging") lists one kind. From ColorBrewer, d3 and Vega.

## Examples

The same examples are searchable in the app's Help panel and command palette (Cmd/Ctrl+K).

### Basics

**Color nodes by a query**

```python
(freq > 100).color = red
```

**Nodes with a field value**

```python
dept == 'dept3'
```

**Pattern match names**

```python
name like 'v1%'
```

**Combine queries**

```python
(dept == 'dept1') & (totaldegree > 3)
```

**Loop over a set**

```python
for n in (dept == 'dept3'):
    n.labelvisible = true
```

**Edges between two groups**

```python
(dept == 'dept1') <-> (dept == 'dept3')
```

**Directed edges**

```python
v1 -> g.nodes
```

**Any edges touching a node**

```python
v1 ? g.nodes
```

**Neighbors of a node**

```python
v1.getNeighbors()
```

**Add nodes and edges**

```python
addNode('zed', color=red)
addEdge(zed, v1)
```

**Remove and restore**

```python
remove(totaldegree == 0)
add(g.deleted)
```

**Undo the last command**

```python
undo()
```

**Show a result as a table**

```python
(dept == 'dept1') >> table
louvainClusters() >> table
```

**Hide a result**

```python
louvainClusters();
```

**Act on the selection**

```python
sel.color = red
showOnly(sel)
```

**The top nodes by a field**

```python
highest(degree, 5)
lowest(pagerank, 3)
```

**Filter with your own test**

```python
g.edges.where(lambda e: e.node1.dept != e.node2.dept)
```

**Try something, then put it back**

```python
with scratch():
    remove(highest(betweenness, 5))
    print(len(giantComponent()))
```

**Lighter, darker, transparent colors**

```python
(dept == 'dept1').color = red.lighter()
(dept == 'dept2').color = blue.alpha(120)
```

### Appearance

**A color per category**

```python
dept >> color
```

**Gradient by value**

```python
freq >> color(yellow, red, transform='log')
```

**Size by importance**

```python
pagerank >> size
```

**Size by rank of a field**

```python
totaldegree >> size(5, 30, transform='rank')
```

**Labels from a field**

```python
dept >> label
```

**Shapes per category**

```python
dept >> shape
legendFor(dept, encoding='shape')
```

**Shapes for a number (more sides for more)**

```python
degree >> shape
legendFor(degree, encoding='shape')
```

**Legend for a mapping**

```python
dept >> color
legendFor(dept)
```

**Edge width by weight**

```python
freq >> width(1, 8)
```

**Several edges between two nodes**

```python
multiEdges('lanes')
multiEdges('merge', expand='click')
multiEdges('badge')
multiEdges()
```

**Curved, mixed-color edges**

```python
curvedEdges(true)
setEdgeColorMode('mixed')
```

**Line styles and arrowheads**

```python
directed >> linestyle
g.edges.arrowhead = 'swept'
```

**Marks on edges by kind**

```python
directed >> edgemark
g.edges.markat = 0.7
```

**Tapered or arrowed directed edges**

```python
directedEdges('taper')
directedEdges('arrow')
```

**Readable labels**

```python
labelOutlines()
hideOverlappingLabels()
```

**A different value for each node**

```python
g.nodes.size = lambda n: 4 + n.degree
g.nodes.size = 4 + 2 * g.nodes.degree
g.nodes.color = dept.map({'dept1': red}, default=lightgray)
```

**Edges between named nodes**

```python
edgeBetween('v1', 'v19').color = red
pathEdges(['v1', 'v19', 'v40']).width = 4
a, b = g.edges[0]
```

**A Run/Pause button**

```python
sim = State(t=0)
def step():
    sim.t += 1
    return sim.t < 20
ui.dock(Panel('Run', PlayButton(step)))
```

**Label font**

```python
labelFont("Georgia, serif", weight="bold")
labelFont()
```

**Fonts you can use**

```python
listFonts()
```

**Colors in an order of your own**

```python
dept.order = ["dept3", "dept1"]
dept.order = "value"
dept >> color(palette="pajek")
dept.distinct
```

**Palettes and their colors**

```python
palettes()
pal = palette("pajek").colors()
addPalette("mine", [red, blue, green])
```

**Where the nodes crowd (density map)**

```python
densityMap()
densityMap(pagerank, palette="Reds", heat=false)
removeDensityMap()
```

**Shade a group**

```python
encircle(dept == 'dept1', 'hull', lavender.alpha(90))
```

**Ellipse or box around a group**

```python
encircle(dept == 'dept1')
encircle(dept == 'dept2', 'box')
```

**A shape around every group**

```python
dept >> hull
```

**Groups that open as you zoom in**

```python
louvainClusters() >> zoomGroups
```

**Labels only when zoomed in**

```python
g.nodes.labelvisible = true
degree >> labelzoom(4, 0)
```

**Soft blobs around groups**

```python
dept >> hull('blob')
dept >> hull('blob', connect=true)
```

**A bubble that avoids other nodes**

```python
encircle(dept == 'dept1', 'bubble')
```

**Ask an AI for code**

```python
useModel("ollama", "llama3.2")
# then type a request and press Option/Alt+Enter
```

**Rings around a node**

```python
focusLayout(v1)
focusLayout(v1, group=dept)
```

**Nearer the center by a value**

```python
centralityLayout(pagerank)
```

**A timeline that still reads as a network**

```python
constrainedStressLayout(x=degree)
```

**Pull communities apart (Ricci flow)**

```python
ricciLayout()
(ricciflow > 2).color = red
```

**Find hidden groups in a hairball**

```python
backboneLayout()
(backbone == false).color = '200,200,200,60'
```

**Uncertain edges as an animation (NetHOPs)**

```python
h = netHOPs(p, samples=50)
h.alpha = 1
h.stop()
```

**Send a message along edges**

```python
sendMessage(v1, v9)
playMessages(speed=2)
```

**A set draws its own shape**

```python
(dept == 'dept1').encircle('blob')
(dept == 'dept1').encircle(visible=false)
```

**A shape that follows a query**

```python
encircle("dept == 'dept1'", 'blob')
```

**Style a group's shape**

```python
h = encircle(dept == 'dept1', 'blob')
h.strokecolor = red
h.strokewidth = 2
h.color = '100,149,237,60'
```

**Dark background**

```python
setDisplayBackground(black)
```

**Save a named style**

```python
defineStyle('by dept', ['dept >> color', 'legendFor(dept)'])
applyStyle('by dept')
```

**Polygon nodes**

```python
(dept == 'dept1').style = polygon(5)
polygonBy(dept, 3, 8)
```

**Word cloud of a text field**

```python
wordCloud(dept)
```

### Layouts

**ForceAtlas2**

```python
forceAtlas2Layout()
```

**ForceAtlas2, tighter clusters**

```python
forceAtlas2Layout(linLog=true, preventOverlap=true)
```

**GEM layout**

```python
gemLayout()
```

**Kamada-Kawai**

```python
kkLayout()
```

**Hierarchy**

```python
sugiyamaLayout()
```

**Hive plot**

```python
hiveLayout(dept, pagerank, axes=5)
```

**Radial around a node**

```python
radialLayout(v1)
```

**Remove overlaps**

```python
noverlapLayout()
```

**Pack components**

```python
binPackLayout()
```

**Rotate / mirror**

```python
rotateLayout(90)
mirrorLayout()
```

**One column per group**

```python
multipartiteLayout(dept)
```

**Rings by importance**

```python
concentricLayout(degree)
```

**Hubs inside, the rest outside**

```python
dualCircleLayout(10)
```

**Order by a field, untangle the rest**

```python
orderedLayout(degree)
```

**Hairball Buster plot**

```python
hairballLayout()
g.edges.visible = false
```

**Nested circles by group**

```python
circlePackLayout(dept)
```

**Layers in 3D-style planes**

```python
isometricLayout(dept)
```

**Two centers of gravity**

```python
forceAtlas2Layout(gravitySources=[v1, v73])
```

**Spread out part of a layout**

```python
rescaleLayout(dept == 'dept1', 1.5)
```

**Stars, rings and grids (structure-aware)**

```python
motifLayout(outline=true)
```

### Analysis

**Summary statistics**

```python
graphStats()
```

**Communities**

```python
louvainClusters()
colorize(louvain_class)
```

**Most central nodes**

```python
sortBy(pagerank)[-10:]
```

**Label the hubs**

```python
(betweenness > 1000).labelvisible = true
```

**Shortest path**

```python
shortestPath(v1, v14).color = red
```

**Distance heat map**

```python
heatMap(v1)
```

**Groups as charts**

```python
plotSizesPie(dept)
```

**Chord diagram of groups**

```python
plotChord(dept)
```

**Network as a chord diagram**

```python
dept >> color
chordLayout(dept)
```

**A drawing of each cluster**

```python
louvainClusters()
clusterGallery(relayout=true)
```

**A drawing of each group**

```python
groupBy(dept) >> gallery
```

**A matrix as a heatmap**

```python
compareClusters([louvain_class, infomap_class, dept]) >> heatmap
[[1, 2], [3, 4]] >> heatmap(palette="viridis")
```

**Pipe a result into a chart**

```python
groupBy(dept) >> barchart
degree > 3 >> scatterplot[degree, betweenness]
degree > 1 >> histogram[betweenness]
resolutionSweep(chart=false) >> linechart["resolution", "communities"]
```

**Just some columns of a table**

```python
resolutionSweep(chart=false) >> table["resolution", "communities"]
dept == 'dept1' >> table[degree, betweenness]
```

**Saved states as a film strip**

```python
saveState(1)
circleLayout()
saveState(2)
stateGallery()
```

**A stable layout for a sequence of states**

```python
layoutStates(stability=0.5)
stateGallery()
```

**States from timestamps**

```python
makeSnapshots(year, step=1)
layoutStates()
stateGallery()
```

**How communities change over time**

```python
trackCommunities(louvain_class)
plotFlow(community_track)
```

**Communities in every state, smoothed**

```python
clusterStates()
trackCommunities(leiden_class)
plotFlow(community_track)
```

**Measure each state as it was**

```python
analyzeStates(pagerank)
plotTrajectory(v1, measure=pagerank)
```

**A node's degree across states**

```python
plotTrajectory(v1)
```

**Move the center of a radial layout**

```python
recenter(v1)
```

**Compare with a saved state**

```python
saveState('before')
frLayout()
sideBySide('before')
```

**Distribution chart**

```python
plotHistogram(pagerank)
```

**SQL over fields**

```python
sql('select dept, count(*) from nodes group by dept')
```

**Weak points**

```python
bridges().color = red
cutNodes().size = 30
```

**Who is near whom: a proximity graph**

```python
geoLayout()
proximityGraph("gabriel")
```

**Where flows go: Rihll and Wilson's model**

```python
interactionModel("retail", alpha=1.05, beta=0.1)
terminal >> color
W >> size(5, 40)
```

**Similar assemblages (Brainerd-Robinson)**

```python
makeFromSimilarity("counts.csv", threshold=0.65, method="brainerd-robinson")
```

**How much can a measure be trusted if data are missing**

```python
missingData(betweenness)
```

**Kinship: a genealogy as a P-graph, and its kinship core**

```python
makeFromGenealogy("people.csv", spouse="spouse")
```

**Read a file from the web**

```python
makeFromCSV(download("https://.../edges.csv"))
```

**Backbone**

```python
showOnly(spanningTree(maximum=True))
```

**Brokers**

```python
sortBy(constraint)[:5]
```

**Homophily**

```python
assortativity(dept)
mixingMatrix(dept)
```

**Compare partitions**

```python
louvainClusters()
compareClusters(louvain_class, dept)
```

**Compare several community methods**

```python
louvainClusters()
infomapClusters()
sbmClusters(count=None)
compareClusters([louvain_class, infomap_class, sbm_class], method='ami')
plotFlow([louvain_class, infomap_class, sbm_class])
```

**Which communities do two methods agree on?**

```python
matchClusters(louvain_class, infomap_class)
matchClusters(louvain_class, infomap_class, contingency=true)
```

**Nodes the methods dispute**

```python
clusterAgreement([louvain_class, infomap_class, sbm_class])
colorize(agreement)
```

**Consensus clustering**

```python
consensusClusters()
colorize(consensus_class)
```

**Communities with missing ties (EdgeBoost)**

```python
edgeBoostClusters()
edgeBoostClusters(method="infomap", link="jaccard")
```

**Communities by significance or surprise**

```python
significanceClusters()
surpriseClusters()
surpriseClusters(initial=leiden_class)
```

**Relational event model**

```python
relationalEvents(day)
relationalEvents(day, covariates=["team"])
relationalEvents("events.csv", controls=20)
```

**Social relations model (sender, receiver, relationship variance)**

```python
socialRelations()
socialRelations(edges=(relation == "advice"))
socialRelations(covariates=[level])
```

**Impute missing ties of non-respondents**

```python
imputeTies(missing=[a5, a12])
imputeTies(method="model", covariates=[office])
remove(imputed > 0)
```

**Network scale-up: hidden population size**

```python
scaleUp("survey.csv", known={"michael": 4800, "nurses": 9500}, hidden="injects_drugs", N=1000000, seed=1)
```

**Network kernel density**

```python
networkDensity("crashes.csv", 150) >> table
networkDensity(pts, 300, method="simple", kernel="triangle")
```

**Network K-function**

```python
networkK("crashes.csv", [50, 100, 200]) >> table
```

**Are the communities more than chance?**

```python
clusterSignificance()
```

**Communities at every scale**

```python
resolutionSweep()
louvainClusters(resolution=2)
```

**Number of groups by description length (SBM)**

```python
sbmClusters(count=None)
```

**Communities in sparse networks (non-backtracking)**

```python
nonBacktrackingClusters()
```

**Overlapping communities by SLPA**

```python
slpaClusters()
showOverlaps(slpa_classes)
compareClusters(slpa_classes, cpm_classes, method='onmi')
```

**Any networkx algorithm**

```python
import networkx as nx
setField(nx.community.greedy_modularity_communities(toNetworkX()), 'greedy')
colorize(greedy)
```

**Classic networks**

```python
makeSample('karate')
colorize(club)
```

**Leiden communities**

```python
leidenClusters()
colorize(leiden_class)
```

**Communities in directed graphs**

```python
infomapClusters()
colorize(infomap_class)
```

**Similar nodes**

```python
similarTo(v1).color = red
```

**Likely missing links**

```python
predictLinks(10)
```

**Find a pattern**

```python
findPattern([('a','b'), ('b','c'), ('c','a')])
```

**Large-graph layout**

```python
drlLayout()
```

**Layered drawing (Graphviz)**

```python
dotLayout(rankdir='LR')
```

**Stress layout (Graphviz)**

```python
neatoLayout()
```

**Remove overlaps, keep shape**

```python
prismLayout()
```

**Labels inside nodes**

```python
g.nodes.labelvisible = true
fitNodesToLabels()
```

**Labels where there's room**

```python
g.nodes.labelvisible = true
g.nodes.labelpos = 'outside'
```

**Labels off the edges**

```python
g.nodes.labelpos = 'outside'
labelPlacement('particles')
```

**Polish label positions**

```python
optimizeLabels(2)
```

**Fade what isn't selected**

```python
selectionStyle(color=orange, width=3, dim=0.15)
```

**Fade the rest while pointing**

```python
hoverStyle(color=yellow, dim=0.15)
```

**Your own selection highlight**

```python
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

**Labels that stay readable when zooming**

```python
constantLabelSize()
```

**Pause the display on a big graph**

```python
pauseDisplay()
forceAtlas2Layout()
pauseDisplay(false)
```

**Fisheye lens (focus + context)**

```python
fisheyeLens(distortion=3, mode="polar")
```

**Excentric labeling lens**

```python
excentricLens(radius=80)
```

**Label size by a field**

```python
pagerank >> labelsize(0.8, 2)
```

**Edge labels**

```python
freq >> label
edgeLabelsAlong()
```

**Katz and prestige**

```python
highest(katz, 5)
highest(domain_prestige, 5)
```

**Bridging centrality**

```python
bridging >> color(yellow, red)
highest(bridging, 5)
```

**Weighted bridging**

```python
weightedBridging()
highest(wbridging, 5)
```

**Maximal cliques**

```python
cliques(4)
```

**Test link prediction**

```python
evaluateLinks('all')
```

**Coordinates from MDS**

```python
mds(2)
scatterLayout(mds1, mds2)
```

**Chinese Whispers communities**

```python
chineseWhispersClusters()
colorize(cw_class)
```

**Markov clustering (MCL)**

```python
mclClusters(inflation=2)
colorize(mcl_class)
```

**Clusters of nearby nodes**

```python
dbscanClusters()
colorize(dbscan_class)
```

**Dense complexes (MCODE)**

```python
mcodeClusters()
(mcode_class == 0).color = red
```

**Overlapping communities**

```python
cs = cliquePercolationClusters(3)
showOverlaps(cs)
```

**Compare the layers of a multiplex network**

```python
Edge.kind = ''
g.edges.kind = lambda e: 'inside' if e.node1.dept == e.node2.dept else 'across'
layerStats(kind)
colorize(participation)
```

**Edges inside groups vs bridges (curvature)**

```python
ricci >> color
colorize(forman)
```

**How sure is a centrality ranking?**

```python
centralityRange(betweenness)
colorize(betweenness_top)
```

**Which rankings does every centrality index agree on?**

```python
dominance()
rankIntervals()
colorize(dominates)
```

**Fold repeated edges into one**

```python
groupEdges()
groupEdges(by=directed, weight='max')
```

**Communities of edges**

```python
linkCommunities()
showOverlaps(link_classes)
```

**Communities as matrices (NodeTrix)**

```python
nodeTrix()
groupLinks('bundled')
expandAll()
```

**Overlapping communities by ego-splitting**

```python
egoSplitClusters()
showOverlaps(ego_classes)
```

**Pajek networks, projects, partitions and vectors**

```python
exportPajek('g.paj', partitions=[dept], vectors=[pagerank])
readPartition('groups.clu')
```

**Generalized blockmodel (core-periphery)**

```python
blockmodel(model=[['com','dnc'],['dnc','nul']], restarts=3)
```

**Cohesive subgroups (n-cliques, k-plexes, lambda sets)**

```python
nCliques(2)
nClans(2)
kPlexes(2, smallest=4)
lambdaSets(3)
```

**Simmelian ties and local bridges**

```python
simmelianTies().color = red
localBridges(4).width = 4
```

**Directed structure (Krackhardt hierarchy)**

```python
krackhardt()
transitivity(directed=true)
cyclicity()
reciprocity(method='dyad')
```

**Positions: CONCOR, REGE, hierarchical clustering**

```python
concor(splits=2)
hierarchicalClusters('rege', 'average', 3)
showDendrogram()
showMatrix(order='dendrogram')
```

**Line graph, transitive closure**

```python
lineGraph()
use('main')
transitiveClosure()
```

**Ties over time: sliding windows, tie change**

```python
w = slidingWindow(year, 5)
showOnly(w[0])
tieChange(1999, 2000)
```

**Local community around seed nodes**

```python
localCommunity(v73)
```

**Motif census (vs. random rewiring)**

```python
motifCensus(size=4)
```

**Graphlet orbits and signatures**

```python
graphletOrbits()
graphletSimilar(v1, count=5)
graphletAgreement("main")
```

**Triangles and paths by node type**

```python
typedMotifs(dept, panel=true)
```

**How many cliques of each size**

```python
cliqueCensus(perNode=true)
```

**Butterflies and bitriangles (two-mode)**

```python
butterflies(kind)
bitriangles(kind)
```

**Summarize as cliques, stars, chains, cores (VoG)**

```python
structures(panel=true)
```

**Group by a field and by links (k-SNAP)**

```python
snapGroups(dept, k=30)
collapseBy(snap_class)
```

**Supernodes, superedges, corrections**

```python
s = supergraph()
s['supernodes']
collapseBy(supernode, smallest=2)
```

**Key players (reach, fragment, closeness)**

```python
keyPlayers(5, goal='fragment')
```

**RolX roles: soft, explained structural roles**

```python
r = rolxRoles()
r.explain
colorize(rolx)
```

**Forest fire model**

```python
makeForestFire(500)
```

**Sample a large graph**

```python
sampleGraph(100, method='forestfire')
```

**Infer a network from cascades**

```python
inferNetwork(cs, model='netinf')
```

**How did the network grow?**

```python
statsOverTime(year)
```

**Hop plot and effective diameter**

```python
hopPlot()
effectiveDiameter(0.9)
```

**Temporal motifs**

```python
temporalMotifs(time, 3600)
```

**Time-respecting paths and reach**

```python
temporalReach(v1, time, end='1d')
temporalPath(v1, v2, time)
temporalCentrality(time)
```

**Adoption thresholds and diffusion curves**

```python
adoptionCurve(adopted)
adoptionThresholds(adopted)
adoptionInfluence(adopted, window=3)
```

**Track communities over time**

```python
trackCommunities(louvain_class)
```

**Fit a Kronecker graph**

```python
kf = kronFit()
print(kf)
```

**Generate a Kronecker graph**

```python
makeKronecker([[0.9, 0.5], [0.5, 0.1]], 10)
```

**Fit a Multiplicative Attribute Graph**

```python
mf = magFit(attributes=4)
print(mf)
```

**Generate a MAG graph**

```python
makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])
colorize(mag1)
```

**R-MAT recursive matrix graph**

```python
makeRMat(1024, 5000)
```

**Geometric preferential attachment**

```python
makeGeoPrefAttach(1000, 2, 0.08)
```

**Random two-mode (bipartite) graph**

```python
makeRandomBipartite(30, 15, 80)
project(kind, 1)
```

**Hierarchical network (Ravasz-Barabasi)**

```python
makeHierarchical(3)
plotScatter(degree, clustering)
```

**Random regular graph**

```python
makeRandomRegular(100, 4)
```

**Groups sharing the same items (fraud rings)**

```python
sharedItemGroups(kind, 'person', ['phone', 'address'])
colorize(shared_group)
```

**Signed triads: balance and status**

```python
signedTriads()
signedTriads(test='status')
```

**Motif clusters (higher-order spectral)**

```python
motifClusters('triangle', count=4)
colorize(motif_class)
```

**Network community profile (NCP plot)**

```python
ncpPlot(seeds=50)
```

**Cascades from an event log**

```python
c = cascadesFromEvents(infected_at, 1)
inferNetwork(c.times)
```

**Fit an SIR/SEIR epidemic curve**

```python
fitEpidemic(onset, model='SIR')
```

**Overlapping communities with strengths (BigCLAM)**

```python
bigclamClusters(count=12)
showOverlaps(bigclam_classes)
```

**Communities from links and attributes (CESNA)**

```python
cesnaClusters([dept, jobfun], count=12)
showOverlaps(cesna_classes)
```

**Senders and receivers in directed communities (CoDA)**

```python
codaClusters(count=12)
showOverlaps(coda_classes)
```

**Brokerage roles (Gould-Fernandez)**

```python
brokerage(dept)
```

**Centralization of the whole graph**

```python
centralization(degree)
centralization(betweenness)
```

**Reach, k-betweenness and power centrality**

```python
reachCentrality(2)
kBetweenness(2)
powerCentrality(-0.1)
```

**Information, efficiency and hierarchy**

```python
highest(information, 5)
highest(burt_hierarchy, 5)
```

**Group centrality of a set of nodes**

```python
groupCentrality(dept == 'dept0')
```

**Ego-network composition**

```python
egoStats(dept)
egoStats(dept, write=true)
```

**Opinion influence (Friedkin-Johnsen)**

```python
opinionInfluence(degree, 0.8)
```

**Change detection over time (CUSUM)**

```python
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
```

**Correspondence analysis of a two-mode network**

```python
makeSample('davis')
correspondenceAnalysis(bipartite, layout=true)
```

**Closeness within k steps**

```python
kCloseness(2)
```

**Immediate impact of removing nodes**

```python
immediateImpact(highest(betweenness, 3))
immediateImpact(3, trials=20)
```

**Power law, lognormal or exponential?**

```python
fitDistribution(degree)
```

**Compare two distributions (KS test)**

```python
ksTest(degree, dept == 'dept1', nodes=dept == 'dept0')
```

**ORA measures: radiality, vitality, spanners**

```python
highest(radiality, 5)
modularityVitality(dept)
boundarySpanners(dept)
superFriends()
oraStats()
```

**ORA meta-network: agents, tasks, knowledge, resources**

```python
makeSample('org')
metaNetwork()
metaStyle()
metaLayout()
M, agents, tasks = metaMatrix('agent', 'task')
composeNetworks('agent', 'task', 'knowledge')
```

**ORA organization design: congruence, workload, key entities**

```python
makeSample('org')
congruence()
workload()
exclusivity()
taskCompletion()
situationAwareness()
potentialErrors()
keyEntities(3)
```

**Add a two-mode table to a meta-network**

```python
addTwoMode('skills.csv', 'person', 'skill', classes=('agent', 'knowledge'))
```

**Psychological network (partial correlations)**

```python
makeFromPartialCorrelations('survey.csv', correlation='auto')
networkStability()
nodePredictability()
differenceTest()
netSimulator()
```

**Place nodes in a latent social space (latent space model)**

```python
r = latentSpace(groups=2)
r['top']                                  # likeliest missing ties
```

**Bridge centrality between groups**

```python
bridgeCentrality(dept)
```

**Gene co-expression modules (WGCNA)**

```python
makeFromCoexpression('expression.csv')
eigengenes()
```

**E-I index**

```python
eiIndex(dept)
```

**Segregation indices (Freeman, Coleman, spectral)**

```python
segregationIndex(dept)
```

**Seeds that spread furthest (influence maximization)**

```python
seeds = influenceMax(5, beta=0.1)
seeds >> table(influence, degree)
```

**Is the network unusual? (CUG test)**

```python
cugTest('transitivity')
cugTest('eiIndex', field=dept)
```

**Co-citation and bibliographic coupling**

```python
cocitation()
bibliographicCoupling(method='salton')
```

**Animal associations (half-weight index)**

```python
makeFromTwoMode('sightings.csv', 'sighting', 'animal')
project(kind, 'animal', method='hwi', backbone='fdsm')
```

**Islands in a weighted network**

```python
islands(weight, smallest=3, largest=30)
```

**Pathfinder backbone**

```python
showOnly(pathfinder(weight))
```

**Weighted or directed cores**

```python
generalizedCore('sum', weight=weight)
```

**Summarize a text (TextRank, LexRank)**

```python
makeFromSentences('article.txt')
for n in sorted(highest(pagerank, 5), key=lambda n: n.position): print(n.text)
```

**Spread labels from a few seed nodes**

```python
harmonicScores(good, bad)
colorize(hscore)
```

**Keep small components close to the rest**

```python
pullComponents(False)  # off; pullComponents() turns it back on
```

**Random-walk distance from a node**

```python
walkDistance(v1)
colorize(commute)
```

**Is it planar, a tree, a DAG...? (graph tests)**

```python
graphTests()
isPlanar()
```

**Strahler numbers (how branched)**

```python
strahler()
colorize(strahler_number)
```

**Levels of a DAG**

```python
dagLevel()
colorize(dag_level)
```

**Second-order centrality (random-walk return times)**

```python
secondOrderCentrality()
colorize(second_order)
```

**Edge strength and strength clusters**

```python
edgeStrength()
strengthClusters()
```

**Split a field at its histogram valleys**

```python
convolutionClusters(degree)
```

**Co-author network from a BibTeX file**

```python
makeFromBibTeX('refs.bib')
```

**Read a TGF or bare adjacency-matrix file**

```python
makeFromTGF('graph.tgf')
makeFromMatrix('matrix.txt')
```

**A folder as a tree**

```python
makeFromFolder('.')
```

**Generate trees and planar graphs**

```python
makeCompleteTree(3, 2)
makeRandomTree(50)
makeRandomPlanar(50)
```

**Parallel coordinates of node fields**

```python
plotParallel(degree, pagerank, betweenness)
```

**Scatter-plot matrix of node fields**

```python
plotScatterMatrix(degree, pagerank, betweenness)
```

**Everyone within a few steps**

```python
v1.neighbors(hops=3)
(dept == 'dept4').neighbors(via=freq > 100)
```

**Find a pattern (Cypher-style MATCH)**

```python
m = match('(a)-[r]-(b)-(c)', a=dept == 'dept4', c=dept == 'dept9')
m.a.color = red
match('(a)-(b)-(c)', without='(a)-(c)')
```

**Count a pattern for every node**

```python
countPattern('(n)-(m)', m=dept == 'dept9', name='dept9_ties')
```

**All paths between nodes or groups**

```python
paths(v1, v40).color = red
paths(v1, dept == 'dept9', length=(2, 4), avoid=dept == 'dept1')
paths(v1, v40, k=3)
```

**Name a group's shape (hull label)**

```python
dept >> hull(label=true)
h = encircle(dept == 'dept3', label='Dept 3', labelshape='pill')
```

**Is it two-mode? Split it into its sides**

```python
isBipartite()
twoColor()
bipartivity()
bipartize(edges=true)
```

**Two-mode network: indices, modules, backbone**

```python
twoModeStats(kind)
twoModeClusters(kind)
nestedness(kind, method='temperature', nulls=100)
project(kind, 'woman', backbone='hypergeometric')
```

**Rank both sides of a two-mode network**

```python
biRank(kind)
biRank(kind, query=v1)
```

**Nodes with similar neighbours (SimRank)**

```python
simRank(v1)
simRank()
```

**QAP: correlate and regress relations**

```python
qapCorrelation(freq, (dept, 'same'))
qapRegression('edges', [freq, (dept, 'same')])
qapRegression('edges', [(dept, 'same')], logistic=true)
```

**Is the pattern more than chance? (permutation tests)**

```python
permutationTest('eiIndex', dept)
nodeAnova(degree, dept)
autocorrelation(degree)
joinCounts(dept)
blockDensity(dept)
```

**Does a node follow its neighbours? (network autocorrelation model)**

```python
networkRegression(seniority, [age])
networkRegression(seniority, [age], model='error')
```

**Bicliques, power graphs, matchings, driver nodes**

```python
maxBiclique(kind, by='edges')
powerGraph()
stableMatching(kind)
driverNodes()
```

**UpSet plot: combinations of sets**

```python
Node.fruit = []
v1.fruit = ['plum', 'apple']
v2.fruit = ['apple']
plotUpset(fruit, degree > 5)
```

**Remove overlaps but keep the shape (FORBID)**

```python
forbidLayout()
```

**Treemap of a tree**

```python
treemapLayout(size=totaldegree)
```

**Bubble tree**

```python
bubbleTreeLayout()
```

**Fast layout for a big graph (PivotMDS)**

```python
pivotMDSLayout()
```

**Tutte (barycentric) drawing**

```python
tutteLayout()
```

**Line up or space out the selected nodes**

```python
alignNodes('left')
distributeNodes('x')
```

**Pack components tightly (polyomino)**

```python
polyominoLayout()
```

**Signed network: k balanced groups**

```python
signedClusters(3)
```

**Combine two graphs**

```python
combineGraphs('other', 'union')
```

**Reverse or merge edge directions**

```python
reverseEdges()
toUndirected('sum')
```

**Fit an ERGM (is it homophily?)**

```python
f = ergm('edges + nodematch(dept) + gwesp(0.5)')
ergmGOF(f)
```

**Model ties forming and lasting (TERGM)**

```python
tergm('edges + nodematch(dept)', 'edges', ['t1', 't2'])
```

**Nodes that play the same role**

```python
roleClusters(4)
colorize(role_class)
similarTo(v1, method='role')
```

**How alike are two graphs?**

```python
compareGraphs()
```

**Bundle edges**

```python
bundleEdges()
```

**Route edges around nodes**

```python
routeEdges()
routeEdges('ortho')
```

**Force-directed edge bundling**

```python
bundleEdges(method='fdeb')
```

### Filtering and selection

**Show only a core**

```python
showOnly(kCore(3))
```

**Ego network**

```python
showOnly(egoNetwork(v1, 2))
```

**Largest component**

```python
showOnly(giantComponent())
```

**Edges inside communities**

```python
showOnly(intraEdges(louvain_class))
```

**Show everything again**

```python
showAll()
```

**The k-brace core**

```python
showOnly(kBrace(2))
```

**Keep nodes listed in a file**

```python
showOnly(readNames('keep.txt'))
```

**Select from code**

```python
select(dept == 'dept2')
```

**Act on the selection**

```python
sel.color = orange
center(sel)
```

**Table of a set**

```python
table(dept == 'dept3')
```

### Files and sessions

**Load Gephi's format**

```python
makeFromGEXF('graph.gexf')
```

**Load spreadsheets**

```python
makeFromCSV('edges.csv', 'nodes.csv')
```

**Export for Gephi**

```python
exportGEXF('graph.gexf')
```

**Save a session**

```python
saveSession('work.guess')
```

**Save or open a project (.zip)**

```python
exportProject("study.zip")
exportProject("study.zip", files=["edges.csv", "helpers.gy"])
openProject("study.zip")
```

**Save what you ran**

```python
saveHistory('work.py')
```

**Snapshot and morph**

```python
saveState('before')
circleLayout()
morph('before', 2000)
```

**Random graph**

```python
makeBarabasiAlbertRandom(5, 2, 300)
```

**Small-world graph**

```python
makeWattsStrogatz(100, 4, 0.1)
```

**Open an Excel workbook**

```python
makeFromExcel('network.xlsx')
```

**Open any network file**

```python
makeFromFile('network.xml')
```

**Choose the edge columns**

```python
makeFromCSV('ppi.tsv', source='gene_a', target='gene_b', interaction='type')
```

**Open a Cytoscape SIF file**

```python
makeFromSIF('network.sif')
colorize(interaction)
```

**Open Cytoscape.js JSON**

```python
makeFromCYJS('network.cyjs')
```

**Export for Cytoscape**

```python
exportCYJS('graph.cyjs')
```

**Open a CX or CX2 network**

```python
makeFromCX('network.cx2')
```

**Open XGMML**

```python
makeFromXGMML('network.xgmml')
```

**Networks from a Cytoscape session**

```python
makeFromCYS('analysis.cys', 'all')
```

**Interactions from IntAct (MITAB)**

```python
makeFromMITAB('intact.txt')
```

**PSI-MI XML interactions**

```python
makeFromPSIMI('interactions.xml')
```

**A systems biology model (SBML)**

```python
makeFromSBML('model.xml')
```

**A Reactome pathway (BioPAX)**

```python
makeFromBioPAX('pathway.owl')
```

**A KEGG map**

```python
makeFromKGML('hsa04115.xml')
```

**A WikiPathways pathway**

```python
makeFromGPML('WP707.gpml')
```

**Co-authors from a list column**

```python
makeFromCooccurrence('papers.csv', 'authors', ';')
```

**Open RDF / Turtle**

```python
makeFromRDF('foaf.ttl')
```

**A Bluesky follow network**

```python
makeFromBluesky('bsky.app', limit=50)
```

**A Bluesky ego network (an account and the ties among its contacts)**

```python
makeFromBluesky('bsky.app', depth=1.5, limit=50, mode='both')
```

**Change a field's type**

```python
castField(year, INTEGER)
```

**An interactive web page**

```python
exportHTML('graph.html')
```

**Export for sigma.js**

```python
exportJSON('graph.json')
```

**Export to Google Earth**

```python
exportKML('graph.kml')
```

**Export shapefiles for GIS**

```python
exportSHP('graph.zip')
```

**Follow a live stream**

```python
streamFrom('http://localhost:8080/workspace1?operation=getGraph')
```

**Let an AI assistant help**

```python
connectAssistant()
```

### Interface building

**A slider that filters**

```python
s = Slider(freq.min, freq.max, label='min freq')
def update(v):
    (freq < v).visible = false
    (freq >= v).visible = true
s.onChange = update
ui.dock(Panel('Filter', s))
```

**React to clicks**

```python
graphevents.clickNode = lambda n: center([n] + n.getNeighbors())
```

**Record a movie**

```python
startMovie(30, 'run.webm')
gemLayout()
stopMovie()
```

**Save an image per step, as one zip**

```python
startImages('steps.zip')
for k in [1, 2, 3]:
    (degree >= k).color = red
    exportPNG('step_%d.png' % k)
stopImages()
```

**Arrange the window like an app**

```python
ui.layout(left=Tabs(Tab('About', Markdown('### My app')), Tab('Style', View('style'))), bottom=View('table'))
```

**A live label**

```python
ui.statusbar(Label(lambda: f'{len(sel)} selected'))
```

**Your own menu**

```python
ui.menubar(Menu('Tools', MenuItem('Communities', run='louvainClusters()'), Action('table')), keep=['Help'])
```

## Fields

Built-in node fields:

| field | type | default |
|---|---|---|
| `name` | VARCHAR | None (read-only) |
| `x` | DOUBLE | 500.0 |
| `y` | DOUBLE | 500.0 |
| `visible` | BOOLEAN | True |
| `color` | VARCHAR | 'cornflowerblue' |
| `strokecolor` | VARCHAR | None |
| `strokewidth` | DOUBLE | 0.0 |
| `labelcolor` | VARCHAR | None |
| `fixed` | BOOLEAN | False |
| `style` | INTEGER | 2 |
| `width` | DOUBLE | 10.0 |
| `height` | DOUBLE | 10.0 |
| `label` | VARCHAR | None |
| `image` | VARCHAR | None |
| `labelvisible` | BOOLEAN | False |
| `labelpos` | VARCHAR | 'right' |
| `labelsize` | DOUBLE | 1.0 |
| `labelrotation` | DOUBLE | 0.0 |
| `labelzoom` | DOUBLE | 0.0 |
| `minzoom` | DOUBLE | 0.0 |
| `maxzoom` | DOUBLE | 0.0 |
| `indegree` | INTEGER | 0 (read-only) |
| `outdegree` | INTEGER | 0 (read-only) |
| `totaldegree` | INTEGER | 0 (read-only) |
| `degree` | INTEGER | 0 (read-only) |

Built-in edge fields:

| field | type | default |
|---|---|---|
| `node1` | VARCHAR | None (read-only) |
| `node2` | VARCHAR | None (read-only) |
| `directed` | BOOLEAN | False (read-only) |
| `source` | VARCHAR | None (read-only) |
| `destination` | VARCHAR | None (read-only) |
| `color` | VARCHAR | 'dandelion' |
| `labelcolor` | VARCHAR | None |
| `visible` | BOOLEAN | True |
| `width` | DOUBLE | 2.0 |
| `weight` | DOUBLE | 1.0 |
| `label` | VARCHAR | None |
| `labelvisible` | BOOLEAN | False |
| `labelsize` | DOUBLE | 1.0 |
| `linestyle` | VARCHAR | 'solid' |
| `arrowhead` | VARCHAR | 'triangle' |
| `arc` | DOUBLE | 0.0 |
| `edgemark` | VARCHAR | 'none' |
| `markat` | DOUBLE | 0.5 |
| `marksize` | DOUBLE | 1.0 |
| `markcolor` | VARCHAR | None |
| `labelzoom` | DOUBLE | 0.0 |
| `minzoom` | DOUBLE | 0.0 |
| `maxzoom` | DOUBLE | 0.0 |

Computed node fields (calculated the first time they are used, by name or
as `n.<field>`; `recompute()` after editing the graph): `pagerank`, `hub`, `authority`, `eigenvector`, `closeness`, `harmonic`, `eccentricity`, `clustering`, `triangles`, `coreness`, `strength`, `instrength`, `outstrength`, `wbetweenness`, `wcloseness`, `stress`, `subgraph_centrality`, `laplacian_centrality`, `component`, `strongcomponent`, `betweenness`, `degrank`, `hits`, `rwbetweenness`, `knn`; edge field `betweenness`.

## Gython syntax

Gython is Python 3 plus these graph operators (see the CHI 2006 paper):

| expression | meaning |
|---|---|
| `freq > 10` | elements whose field matches (`==`, `!=`, `<`, `>`, `<=`, `>=`, `like`) |
| `(freq > 10).color = blue` | setting a field on a set sets it on every element |
| `a & b`, `a \| b` | intersection / union of element sets |
| `a -> b`, `a <- b` | directed edges from a to b / from b to a |
| `a <-> b`, `a - b` | undirected edges between a and b |
| `a ? b` | any edges between a and b |
| `s.difference(t)` | set difference |
| `bob[1999].color` | a value in a saved state |
| `Node rcontains 5` | range queries (`rcontains`, `roverlaps`, `rcontained`) |
| `g.nodes`, `g.edges` | all nodes / edges |
| `sel` | the current display selection |

