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
and only until you close it. Either name works in both: `"upload/foo.net"`
and `"foo.net"` find the same uploaded file, so code written in the browser
runs in the desktop app and the other way round (a file of your own or a
bundled dataset already called `foo.net` keeps that short name).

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
| `.txt` | an edge list split by spaces (`a b` or `a b weight` per line, `#` comments; SNAP), or any of the above | `makeFromFile("edges.txt")` |
| `.xpt` | SAS transport file (version 5): read as a table, edges or node fields | `makeFromCSV("nodes.xpt", id="row")` |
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

Whole-number classes colored with `"pajek"` get Pajek's color for their
number, as Pajek draws a partition (class 0 cyan, 1 yellow, 2 lime green),
whichever classes there are. `order="rank"` sorts them and starts at the
palette's first color instead: with classes 7 to 10,
`cls >> color(palette="pajek", order="rank")` makes 7 cyan, 8 yellow and so
on. For other palettes `"rank"` is the same as `"value"`.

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
about 70 built-in palettes. They come from ColorBrewer, d3 and Vega.
Numbers colored without a palette (`degree >> color`) get `plasma_mid`,
the middle half of plasma (purple to orange): unlike the full scale, both
ends stay visible on a light and on a dark background.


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
degree >> color(palette="plasma[0.25:0.75]")   # only the middle half of plasma
GradientLegend("viridis", 0, 1)         # a legend for a palette
pieChart([indegree, outdegree], palette="Dark2")
palettes()                              # every palette, with a preview of each
```

| Kind | Palettes |
|---|---|
| sequential | `Blues`, `Greens`, `Greys`, `Oranges`, `Purples`, `Reds`, `BuGn`, `BuPu`, `GnBu`, `OrRd`, `PuBu`, `PuBuGn`, `PuRd`, `RdPu`, `YlGn`, `YlGnBu`, `YlOrBr`, `YlOrRd`; `viridis`, `inferno`, `magma`, `plasma`, `plasma_mid`, `cividis`, `turbo`, `warm`, `cool`, `cubehelix`; Vega's `tealblues`, `teals`, `browns`, `warmgreys`, `goldgreen`, `goldorange`, `goldred`, `lightgreyred`, `lightgreyteal`, `lightmulti`, `lightorange`, `lighttealblue`, `darkblue`, `darkgold`, `darkgreen`, `darkmulti`, `darkred` |
| diverging | `BrBG`, `PRGn`, `PiYG`, `PuOr`, `RdBu`, `RdGy`, `RdYlBu`, `RdYlGn`, `Spectral`, `blueorange` |
| cyclical | `rainbow`, `sinebow` |
| categorical | `category10`, `tableau10`, `observable10`, `Accent`, `Dark2`, `Paired`, `Pastel1`, `Pastel2`, `Set1`, `Set2`, `Set3`, `category20`, `category20b`, `category20c`, `tableau20`; `pajek` (Pajek's 40 partition colors, in Pajek's order; a whole-number field gets the color of each class's number, as Pajek draws a partition: class 0 cyan, 1 yellow, 2 lime green) |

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
- `.trim(0.25, 0.75)` keeps the part from 25% to 75% along, as a palette of
  its own; the name `"plasma[0.25:0.75]"` does the same, and
  `"plasma[0.25:0.75]_r"` runs that part the other way. (Any channel runs the
  other way by giving its range backwards: `degree >> size(40, 5)`.)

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
`assortativity()` (do hubs link to hubs?), `reciprocity()` (directed edges;
also sna's measures, `reciprocity("dyadic")` and others), `dyadCensus()`
(mutual, asymmetric and null pairs),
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
`nodecov(field)`, `nodeicov`, `nodeocov`, `absdiff(field)`,
`nodefactor(field)` and `edgecov(relation)`, and also:

- dyad-independent: `density`, `asymmetric`, `nodemix(field)` (one term per
  pair of values, the first pair the baseline), `nodeifactor`, `nodeofactor`,
  `absdiffcat(field)`, `dyadcov(relation)` (directed: `mutual`, `utri`,
  `ltri` parts);
- degrees: `idegree(k)`, `odegree(k)`, `degrange(from, to)`, `idegrange`,
  `odegrange`, `concurrent` (a list such as `degree([1, 2])` gives one term
  each);
- shared partners and triads: `esp(k)`, `dsp(k)`, `nsp(k)`, `gwdsp(decay)`,
  `gwnsp(decay)`, `m2star`, `transitive`, `intransitive`, `cycle(k)`,
  `triadcensus`, `balance`. On directed networks the shared-partner terms
  take `type="OTP"` (the default), `"ITP"`, `"OSP"` or `"ISP"`, e.g.
  `gwesp(0.5, type="OSP")`. statnet's `transitive` and `intransitive` count
  two-paths i→j→k closed (or not) by i→k, and GUESS matches those numbers;
  `transitiveties` and `cyclicalties` count the ties closed by a two-path
  i→k→j (or j→k→i);
- two-mode networks, with `ergm(formula, bipartite=kind)` naming the field
  that says which side each node is on (the first mode is its first value):
  `b1factor`, `b2factor`, `b1cov`, `b2cov`, `b1star(k)`, `b2star(k)`,
  `gwb1degree(decay)`, `gwb2degree(decay)`. Only ties between the modes vary.

Factor terms (`nodefactor`, `nodeifactor`, `nodeofactor`, `nodemix`,
`nodematch`, `b1factor`, `b2factor`) take `levels=[...]`, the values to
keep; `levels=-1` drops the first value (statnet's default),
`levels=true` keeps them all and `levels=-LARGEST` drops the most common
value (`LARGEST` keeps only it; also `SMALLEST`). `nodemix` and `mm` (the
same statistics under statnet 4's names, `mm[grade=7,grade=8]`) take
`levels2=true` for every pair of values or positions of pairs
(`levels2=[-1, -2]` drops the first two). `absdiff(age, pow=2)` squares the
difference, and `degree(k, by=sex)` (also `idegree`, `odegree`) counts the
nodes of each value apart. `nodematch(field, diff=true)`
gives each value its own homophily term (`nodematch.grade.7`, ...); a value
no tie could match (a group of one) gets −∞, as in statnet. `edgecov` takes
a value for every pair of nodes: another graph's name (its ties, nodes
matched by name), `edgecov(clubs, "overlap")` for one of its edge fields, an
edge field of this graph, or a matrix from `readMatrix`. On directed
networks `gwesp` counts transitive shared partners (statnet's OTP,
`gwesp.OTP.fixed.0.5`). `sender` and `receiver` give every node but the first
its own out-tie and in-tie effect, so `"edges + sender + receiver + mutual"`
is Holland & Leinhardt's p1 model (directed networks, up to 200 nodes;
coefficients `sender.<node>`, `receiver.<node>`). When no term depends on other ties the fit is an exact
logistic regression; otherwise it's by MCMC maximum likelihood
(`estimate="MPLE"` for the faster pseudo-likelihood); a fit by MCMC
reports its log-likelihood, AIC and BIC by bridge sampling (Hunter &
Handcock 2006; `loglik=false` skips it). If the MCMC doesn't converge from
the MPLE, `ergm` tries again with Hummel, Hunter & Handcock's stepping;
`init="CD"` starts from contrastive divergence instead, `init=[...]` or
`init={"edges": -2}` from given coefficients, `target=[...]` fits to given
statistics instead of the network's, `maxit=` caps the iterations and
`verbose=true` prints each one.

More of statnet's estimation options:

- `constraints=`, statnet's constraints joined by `+` (as code or a string): `"edges"` (the tie
  count is fixed), `"degrees"` (every degree), `"bd(maxout=3)"` (degree
  bounds: `maxout`, `maxin`, `minout`, `minin`), `"blockdiag(dept)"`,
  `"blocks(dept, levels2=[[a, b]])"`, `"fixallbut(x)"` (only the dyads of
  relation `x` vary), `"Dyads(fix=nodematch(dept))"` or `Dyads(vary=...)`,
  `"egocentric(field)"` and `"observed"`. A statistic the constraints hold
  constant gets 0, as in statnet; simulations keep the constraints;
- `offset(term)` fixes a coefficient at its value in `offsetCoef=`;
  `offsetCoef="-inf"` forbids the statistic (`offset(triangle)`: no
  triangles at all). Offsets print as "fixed";
- `missing=` marks ties nobody observed: an edge field (edges where it is
  true, or has no value, mark their pair unobserved) or the nodes whose ties
  are unknown. The MPLE leaves those pairs out; the MLE samples them,
  conditional on the observed ties (Handcock & Gile 2010);
- curved terms: `gwesp(0.5)` and the other gw terms hold the decay fixed
  (`fixed=true` may be written out); `gwesp(fixed=false)` or `gwesp()`
  estimate it too (coefficients `gwesp` and `gwesp.decay`; the number, if
  given, is where it starts). `triangles` is `triangle`.

statnet's operator terms count other terms on another network:

- `F(terms, filter)` counts the terms only on the pairs a dyad-independent
  filter passes: `F(edges, absdiff(grade) < 1)`, `F(edges,
  nodefactor(group, levels="Turks") == 2)`, `F(triangle, not
  nodematch(group))`; a filter without a comparison means "not 0"
  (statnet's `!` is `not`, though strings take `!` too);
- `S(terms, nodes)` counts them on the subgraph of some nodes,
  `S(edges + mutual, group == "Turks")`; `S(terms, tails, heads)` on the
  two-mode network of ties from the tails to the heads (no node in both),
  `S(cycle(4), group != "Turks", group == "Turks")`;
- `Symmetrize(terms, rule)` counts undirected terms on a directed network
  made undirected: `"weak"` (a tie either way), `"strong"` (both ways),
  `"upper"` or `"lower"` (the tie from the earlier or later node);
- `a:b` is the interaction of two dyad-independent terms (each pair of
  their statistics multiplied, `nodefactor.grade.8:nodefactor.sex.M`) and
  `a*b` is `a + b + a:b`;
- `Sum(terms, "label")` is one statistic, the sum of the terms'
  statistics (`weights=[...]` weighs them).

A term's field may be an expression of fields, worked out node by node:
`nodecov(wealth^2)` (`^` is a power, as in R), `nodefactor(group !=
"Turks")`. Operators nest (`Symmetrize(S(...), "weak")`) and work inside
`offset(...)` and tergm's operators.

`ergmDiagnostics(fit)` checks the MCMC as statnet's `mcmc.diagnostics`: for
each statistic of the last sample, the observed value, the sample's mean,
spread, autocorrelation and effective size, with a trace and a density
chart (the sample itself is `fit.samples`, columns `fit.statnames`).
`ergmGOF(fit)` compares networks simulated from the model with the real one
on the model's own statistics, then on degrees, shared partners and
distances (`chart=true` draws statnet's GOF plot: boxes of the simulated
values with the observed ones as a line); `simulateERGM(fit)` replaces the edges with a simulated network
(`undo()` brings them back). Both also take a formula with given
coefficients, `simulateERGM(edges + triangle, coef=[-2, 0.3])`;
`simulateERGM(fit, count=100)` draws 100 networks instead, leaves the graph
alone and returns a table of their statistics (`save=true` also keeps each
as a state, `sim1`, `sim2`, ...).
`ergmStats(formula)` gives a formula's observed statistics without fitting
(statnet's `summary(net ~ ...)`), for the graph or, with `states=[...]`,
for each saved state.
`registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())` adds a term
of your own (as statnet's ergm.userterms): a function of the adjacency
matrix (numpy, in node order) and the term's arguments, used by name in any
formula, `ergm(edges + mindegree(2))`. Each tie's effect is worked out by
counting with and without it; `change=` gives a faster change statistic.

`tergm` fits a temporal ERGM to saved states, one transition at a time,
with tergm 4's operators: `Form(...)` counts its terms on the ties of either
wave (how ties form), `Persist(...)` on the ties of both (how they last),
`Diss(...)` is minus `Persist` (dissolution), `Cross(...)` counts on the
later wave and `Change(...)` on the dyads that changed. So
`tergm(Form(edges + mutual) + Persist(edges), states=["w1", "w2", "w3"])`
is a separable model (formation and persistence fitted apart, as the older
`tergm(formation, persistence, states)` call still does), `tergm(Form(edges),
...)` fits formation alone and `tergm(Cross(edges + mutual) + Change(edges),
...)` one joint model. `offset(...)` inside an operator, with `offsetCoef=`,
fixes a coefficient. `simulateTERGM(fit, steps=100, monitor=edges + mutual)`
runs a fit (or a formula with `coef=`) forward from the graph, saves each
step as a state (`sim1`, ...) and returns the model's and the monitor's
statistics per step; `ergmGOF(fit)` of a tergm fit simulates each observed
transition again from the wave before it. `tergm(Form(edges + gwesp(0.5)) +
Persist(offset(edges)), estimate="EGMME", targets=edges + gwesp(0.5),
offsetCoef=[2.2])` fits one network instead (equilibrium generalized method
of moments): the coefficients whose simulated long run matches the
targets' statistics, `target=` giving values when the graph's aren't the
ones to match. `simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100)` runs
a model in continuous time (an ERGM generating process, as ergmgp's
`simEGP`): each pair of nodes forms or ends its tie at a rate the model
sets, one toggle at a time, and the long run is the model's ERGM.
`process=` picks how the rate follows the model (`"LERGM"`, `"CRSAOM"`,
`"CI"`, `"DS"`, `"CTERGM"`); `Form(...) + Persist(...)` is a continuum
STERGM and `duration=10` turns an ERGM (or an `ergm` fit) into a process
whose ties last 10 time units on average. Checkpoints are saved as states
and `ranges=true` writes the history as spells; `egpHazard` lists each
pair's rate of changing next. Written from the
published methods (Hunter & Handcock 2006; Snijders et al. 2006; Morris,
Handcock & Hunter 2008; Hummel, Hunter & Handcock 2012; Handcock & Gile
2010; Krivitsky & Handcock 2014; Butts 2023), up to 3000 nodes; estimates match statnet's on its test
networks.

```python
makeFromGDF("karate.gdf")
f = ergm(edges + nodematch(club) + gwesp(0.5))
f.coef["nodematch.club"]                  # homophily once closure is allowed for
ergmGOF(f)                                # what the model misses
makeFromGDF("sample.gdf")                 # back to the sample graph
```

**Formulas are objects.** The formula can be written as code, as above, or
as a string, `ergm("edges + nodematch(club) + gwesp(0.5)")`; both give the
same formula and the same fit. Inside a model call (the formula arguments
of `ergm`, `tergm`, `ergmStats`, `ergmGOF`, `simulateERGM`,
`simulateTERGM`, `simulateEGP`, `egpHazard`, `ergmEgo` and `model(...)`) a name or call joined by `+` is a statnet term, even when the
same word is a field or a command elsewhere: `degree(1)` is the term (not
the field `degree`) and `density` the term (not the command); the first
time a term hides something a note says so. Inside a term's parentheses
names are ordinary code again, fields first: `nodecov(degree)` is the
degree field. A variable holding a formula keeps its meaning. The fit
keeps its formula as `f.model`, which prints as the string and can be
changed as R's `update()` does:

```python
makeFromGDF("karate.gdf")
base = model(edges + nodematch(club))     # a formula kept for later
f = ergm(base + nodefactor(club))
f2 = ergm(f.model - nodefactor(club))     # drop a term
ergmStats(f.model + triangle + kstar(2))  # the statistics, no fit
ergm.gwesp(0.5)                           # a term written outside a model call
makeFromGDF("sample.gdf")
```

`constraints=` is written the same way, `constraints=bd(maxout=3) + edges`.
Misspelt terms and options are reported with the term's name (`unknown
term 'nodmatch'; did you mean nodematch?`, `gwesp has no option typ=`;
options are checked before the line runs), and the console's completion
offers term names inside model calls and fields inside a term's
parentheses; hovering a term shows what it counts.

**Valued ERGMs (counts).** When ties carry counts (contexts shared, times
named), `ergm(formula, response=field)` models the values themselves
(Krivitsky 2012, statnet's ergm.count). `reference=` says how a dyad's
value is distributed when every coefficient is 0: `"Poisson"` (the
default), `"Binomial(3)"` (at most 3), `"Geometric"` or `"DiscUnif(0, 3)"`.
`sum` plays the part of `edges` for the values and `nonzero` counts the
ties (extra zeros). `atleast(k)`, `atmost(k)`, `equalto(k)` and
`ininterval(a, b)` count values in a range. `mutual(form="min")` measures
reciprocity, `transitiveweights` (directed: also `cyclicalweights`)
closure, and `nodecovar` how much some nodes have stronger ties overall.
`nodematch`, `nodefactor`, `nodecov`, `absdiff`, `edgecov` and the other
dyad-independent terms take `form="sum"` (the values) or
`form="nonzero"`, and `B(terms)` applies binary terms to the network of
nonzero ties. There is no pseudo-likelihood for counts, so the fit is by
MCMC from a contrastive-divergence start. Its log-likelihood is measured
from the reference model, as statnet reports it, so compare it only
between models with the same reference. `ergmGOF` checks the model's own
statistics, then the degrees, shared partners and distances of the
nonzero ties. `simulateERGM` writes simulated counts into the field.

```python
makeFromGDF("karate.gdf")                 # weight: contexts two members share
f = ergm("sum + nonzero + nodematch(club)", response="weight", samples=200)
f.coef["nodematch.sum.club"]              # stronger ties within a club
makeFromGDF("sample.gdf")
```

**ERGMs from ego data.** A survey that asks each respondent (an ego)
about their contacts (alters) never sees the whole network, yet many
models can still be fitted from it (Krivitsky & Morris 2017, statnet's
ergm.ego). `egoData("egos.csv", "alters.csv", "aaties.csv")` reads the
survey as egor does: a row per ego, a row per alter named (with its ego's
`egoID`) and, optionally, the ties among each ego's alters (`egoID`,
`Source`, `Target`, the alters' `alterID`s). `egoSample(50, seed=1)` takes
the same data from the graph (every node when no number is given), and
`egoSample(50, replace=true, data=e)` resamples egos. `egoDegrees(e,
by="sex")` and `egoMixing(e, "race", rowprob=true)` are the descriptives.
`ergmEgo(e, formula, popsize=N)` averages each ego's share of the model's
statistics, scales the averages to a pseudo-population of the egos and
fits the ERGM that matches them, with an offset of -log N' on the ties
(`netsize.adj`) so that the coefficients hardly depend on the
pseudo-population's size once it has a few hundred nodes (`ppopsize=`
sets it); the standard errors include the sampling of egos. Terms are those an ego network fixes: `edges`, `nodefactor`,
`nodematch`, `nodemix`, `nodecov`, `absdiff`, the degree terms and, with
alter-alter ties, `triangle`, `esp`, `gwesp` and `transitiveties`.
`ergmGOF(f)` compares simulated networks with the ego data on the model's
statistics and the degree distribution; `simulateERGM(f, count=5,
popsize=400)` draws populations of another size and lists their statistics.

```python
makeFromGDF("highschool-SIMULATED.gdf")
e = egoSample()                           # every student as an ego
egoMixing(e, "race", rowprob=true);
f = ergmEgo(e, edges + nodematch(race) + absdiff(grade))
f.coef["nodematch.race"]                  # as ergm() on the whole network
makeFromGDF("sample.gdf")
```

**Several layers or several networks (ergm.multi).** `ergm(formula,
layers=relation)` models a multilayer network: the values of an edge field
are the layers (advice, friends, ...) on the same nodes (Krivitsky, Koehly
& Marcum 2020). `L(terms, layer)` counts terms on one layer,
`L(edges, friends)`, or on a logical one: `advice & friends` (both),
`advice | friends` (either), `advice & ~friends` (R's `!`), `xor(a, b)`,
`t(advice)` (reversed) and sums or comparisons, `(a + b + c) > 1`. A list,
`L(edges, [advice, friends])`, sums the layers and `L(edges)` counts on
every layer, as does a term written outside `L`. Cross-layer terms:
`CMBL()` (dependence among a dyad's layers), `mutualL([advice, friends])`
(advice returned as friendship) and `twostarL([advice, friends], "out")`.
`ergm(formula, networks=network)` fits one model to several networks at
once, a node field saying which network each node is in (Krivitsky, Coletti
& Hens 2023). `N(terms)` pools the terms over the networks and `N(terms,
~lm)` lets each coefficient depend on network covariates, an R-style
formula of `n` (the network's size) and node fields with one value per
network: `N(edges, ~log(n))`, `N(mutual, ~0 + factor(network))` (one
coefficient per network). `ergmGOF(fit)` then checks each network apart
(statnet's `gofN`, with Pearson residuals; `GOF=triangle` picks the
statistics); for a multilayer fit it checks each layer's degrees, shared
partners and distances. `ergmStats` takes `layers=` and `networks=` too,
and `simulateERGM` writes simulated layers into the edge field.

```python
makeFromGDF("org-hightech.gdf")           # relation: advice, friends, reports
ergmStats("L(edges, advice & friends) + mutualL([advice, friends])", layers=relation)
f = ergm("L(edges, advice) + L(edges, friends) + L(edges, reports) + CMBL()", layers=relation, samples=100)
makeFromGDF("emon.gdf")                   # network: 7 emergencies
f = ergm("N(edges, ~log(n)) + N(nodematch(sponsorship))", networks=network)
f.coef["N(log(n))~edges"]                 # bigger networks are sparser
makeFromGDF("sample.gdf")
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
  p-values come from shuffling y among the nodes. With `logistic=true` a
  yes/no field (0/1 or true/false) is the outcome of a logistic regression,
  as SAS's PROC LOGISTIC or R's `glm` fit it: coefficients, standard errors,
  Wald p-values, odds ratios, AIC and McFadden's r².
- *Network autocorrelation.* `autocorrelation(field)` gives Moran's I (above
  −1/(n−1) when tied nodes are alike) and Geary's C (below 1 when they are
  alike). `joinCounts(field)` is `mixingMatrix(field)` with the counts expected
  by chance, their ratio and a p-value for each pair of values.
  `networkRegression(y, [x1, ...])` goes further: it regresses a node field
  on others plus the average of each node's neighbours' values (a network
  autocorrelation model, fitted by maximum likelihood). rho says how
  strongly a value leans towards the neighbours'; `model="error"` lets the
  unexplained parts be shared along ties instead (lambda), and
  `model="both"` fits both at once, as R's `lnam` does with two weight
  matrices; `errors=` gives the second (another graph's name, an edge field
  or a matrix: e.g. friends for the influence, shared clubs for the
  errors). It tests each against ordinary regression. A large rho means tied nodes resemble each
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
  saved states), with the densification exponent. `measures=` also takes
  any command or function (`transitivity`, `lambda: triadCensus(show=false)`),
  run on what each state shows, and model formulas (`"edges + mutual"`)
  counted per saved state (tsna's tSnaStats and tErgmStats). `hopPlot()` and
  `effectiveDiameter()` measure how quickly the network is reached in hops.
- `temporalMotifs(time, delta)`: the 36 patterns of three time-stamped events
  among two or three nodes within `delta` (Paranjape et al.): ping-pongs,
  cycles, stars. `trackCommunities(field)` follows a clustering across saved
  states: births, deaths, merges and splits, with a stable id in
  `community_track`.
- `temporalReach(source, time)`: whom a node can reach through contacts in
  time order (a meets b, then b meets c later), with each node's earliest
  `arrival` and `reached_by`; `start=`, `end=` (a time, or a length such as
  `"1d"`) and `direction=`. `maxWait=` lets something wait at most that
  long at each node before moving on (for dates a number of days or a length
  such as `"6h"`): a rumour that goes stale, an infection that clears (Pan
  and Saramäki's delta-constrained paths). `temporalPath(a, b, time)` gives
  the edges of one journey, with when it leaves and arrives, how long it
  takes and its hops: by default the earliest-arriving ("foremost") one,
  `kind="fastest"` the one that takes least time even if it leaves later,
  `kind="shortest"` the one with fewest contacts (Wu et al. 2014).
  `temporalCentrality(time)` stores every node's `temporal_reach`,
  `temporal_closeness` and `temporal_betweenness`, and compares the reach
  with static paths over the same contacts; `kind=` and `maxWait=` work as
  for `temporalPath`. Without a time field all three travel over the edges'
  ranges as spells (section 11.2).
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
  with no decay. relevent's terms are there too, by their rem.dyad names:
  participation shifts (`"PSAB-BA"`, B answers A at once; `PSAB-BY`,
  `PSAB-AY`, ...), recency (`RRecSnd`, `RSndSnd`), normalised degrees
  (`NIDSnd`, `NTDegRec`, ...), `FrPSndSnd`, two-paths, `"CovSnd(x)"`,
  `CovRec`, `CovInt`, `CovEvent` and fixed effects `FESnd`. `ordinal=False`
  uses the exact times as well (add `"intercept"` for the base rate;
  `end=` closes the observation), `fixed={term: value}` holds a
  coefficient, and the result carries AIC, AICc, BIC, the covariance
  matrix, each event's deviance residual and rank, and how often the
  likeliest pair was right (`fit["match"]`). `simulateEvents(fit)` draws a
  new sequence, with `coef={"PSAB-BA": 0}` to knock a term out, node
  fields changed first for an intervention, or `prefix=` to continue
  observed events; given a list of terms and `coef=` it needs no data.
  `pShiftCount(time)` counts Gibson's participation shifts.
  `nodes="all"` puts every node of the graph in the risk set, not only
  those in some event, as relevent's `rem.dyad(n=)`.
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
- `makeFromTimeSeries(file, day="day", beep="beep")`: networks from
  experience sampling, where people answer the same short questions several
  times a day (one row per measurement, in time order). It opens up to three
  graphs, each node in the same place in every graph. The *temporal* graph
  is directed: a → b means a at one beep predicts b at the next, with every
  item's previous value held fixed (`beta`, in standard deviations; nodes
  get `autoregression`). The *contemporaneous* graph links items that move
  together within a beep, beyond what the last beep predicted (`pcor`).
  Lags never cross a night, or a missed beep when `beep=` is given. The
  default `method="graphicalVAR"` is for one person: lasso penalties on both
  networks chosen by the extended BIC (`gamma=0.5`), as in Epskamp,
  Waldorp, Mõttus and Borsboom (2018); it matches R's graphicalVAR to about
  0.001. `method="mlVAR", id="id"` is for many people: each person is
  centred on their own means and the people are pooled in node-wise
  regressions (Bringmann et al. 2013). Temporal edges are kept with
  p < `alpha` (standard errors clustered by person), and a *between* graph
  gives the partial correlations of people's average answers (lasso, so
  smaller than mlVAR's unpenalized values). It estimates the average
  effects only, not how much they vary from person to person.

```{.python .norun}
makeFromTimeSeries("esm.csv", id="id", day="day", beep="beep", method="mlVAR")
use("between")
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
| `factions(count)` | UCINET's FACTIONS: exactly `count` groups as near as possible to cliques with no ties between them; prints the fit (correlation with that ideal) and the errors |
| `crowds()` | Moody's CROWDS (2001): starting groups from averaging random positions over neighbours, then node moves and merges that raise modularity; finds the number of groups itself |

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
colors, matched by name, from another graph of the session (section 10),
and `copyLayout("other")` copies positions.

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

**Zipped exports.** Any export whose file name ends in `.zip` comes zipped:
`exportGEXF("g.zip")` saves `g.zip` holding `g.gexf`, `exportSVG("fig.zip")`
one holding `fig.svg`. Name the file inside by putting its ending before the
`.zip`: `figure("fig.pdf.zip")`, `report("summary.html.zip")` (`figure`,
`exportChart` and `report` choose their format by that ending). GUESS's
readers open the zip again: `makeFromFile("g.zip")`. `exportPajek("g.zip")`
writes the whole Pajek set, as `exportPajekZip` does.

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
`startMovie(30, "m.webm")` and `stopMovie()` (a name ending in `.gif`
gives an animated GIF, `.mp4` an MP4 where the browser can record one).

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
`layoutStates(layout=kkLayout)` runs a layout of your choice in each state
instead, starting from where the state before left each node, and
`layoutStates(weight=calls, similarity=true)` reads an edge field as
closeness (without `similarity=true`, as lengths).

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

**Ranges as spells.** statnet's networkDynamic calls a range a *spell* and
reads it as half-open: an edge on from 1 to 3 is there at 1 and 2 but not at
3, and lasts 2 (a range 3-3 is an instant). The commands below read ranges
the same way; `showTime`, the range queries above and the timeline keep
closed intervals, so at exactly a spell's end they still show it.

- `spellTable()` lists the spells: onset, terminus, the edge's nodes,
  duration, and whether each is *censored*, that is, runs into the start or
  end of the observation window (by default the first onset to the last
  terminus; `start=` and `end=` set it), so it may have begun earlier or
  gone on later. Spells are cut to the window.
- `spellDurations(of)` gives how long each edge (`"edges"`), spell, pair of
  nodes (`"dyads"`), node's ties (`"ties"`) or node (`"nodes"`) is on
  (tsna's edgeDuration, tiedDuration and vertexDuration), stores it in a
  field such as `edge_duration`, and draws a histogram; `counts=true`
  counts spells instead.
- `plotSpells()` draws a timeline: a row per edge (`"nodes"`, `"both"`) and
  a bar per spell.
- `makeSnapshots()` with no field slices the ranges into states, `step=`
  apart: each shows what is on at its time or, with `window=`, during
  [t, t + window) (`rule="all"`: on throughout).
- `temporalReach(v1)`, `temporalPath` and `temporalCentrality` without a
  time field travel over spells (tsna's tPath and tReach): `stepTime=` is
  how long each hop takes, `backward=true` finds who could have reached
  `v1` in time, and `plotTransmission()` draws the last reach as a
  transmission timeline.
- `simulateTERGM(..., ranges=true)` and `simulateEGP(..., ranges=true)`
  write a simulated history as spells.

```python
spellDurations("nodes")          # v1 is on 1..5, v2 at 3 and over 7..9
```

```{.python .norun}
makeSnapshots(step=1, window=3)  # ndtv's slice.par(interval=1, aggregate.dur=3)
statsOverTime(states=true, measures=[transitivity, "edges + triangle"])
temporalReach(v1, stepTime=1)
plotTransmission()
```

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
| | Arguments left at their defaults (…) | a panel to change, add and remove a command's arguments (section 14) |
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
| any other text: `name="leiden_class"`, `title="Legend"` | a text box | anything; Enter runs it again |
| `true` / `false` | — | clicking switches it |
| `<`, `==`, … | a list | `<`, `<=`, `>`, `>=`, `==`, `!=`; only `==` and `!=` for text |
| `->`, `<-`, `<->`, `-`, `?` | a list | the other edge operators |

Only the last command can change this way, and only until something else runs
(a command, a node drag). Commands that do something undo can't take back,
such as saving, exporting, loading a graph or starting a timer, aren't
underlined. *Edit → Settings → Console → Editable values in the last command* turns this
off.

**Arguments in the `…` panel.** A command's parentheses in the last
command end with a small `…`, as in `leidenClusters(…)`. Clicking it opens a
panel listing the command's arguments: each with its value (the one in the
call, or the default), a control for it (a slider, a list, a color, a check
box or a text box) and what it does. Changing a control writes the argument
into the call, as `leidenClusters(resolution=1.2)`, and runs it again; moving
it again changes that value in place. (+) adds an argument at the value shown
without changing anything; an argument already in the call has (−) instead,
which takes it out (an argument is never written twice). Options that only
work together come together: adding `start` to a color also adds `end`. If a
change makes the command fail, the cell is still the last command, so fix it
from the same panel. *Add all* adds every argument left out; *Hide defaults*
removes the ones still at their default. A channel after `>>` gets one too:
`degree >> color(…)` lists `palette`, `transform`, `legend`, `bins` and the
rest. A channel's defaults depend on the field, so each option starts at a
value for you to change (`palette="plasma_mid"`, `start=white`). The `…` is
drawn beside the code, not in it, so copying the cell, saving the history or
exporting a notebook leaves it out. *Edit → Settings → Console → Arguments
left at their defaults* turns it off.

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

Re-add removed nodes/edges.

**Arguments**

- `seq`: the removed node, edge, or set or list of them

Example: add(g.deleted)

### `addDirectedEdge(source, target, **attrs)`

Add a directed edge from source to target. Extra keyword arguments
set its fields.

**Arguments**

- `source`: the node the edge starts at (a node or its name)
- `target`: the node the edge points to (a node or its name)

### `addEdge(source, target, **attrs)`

Add an undirected edge between two nodes. Extra keyword arguments
set its fields.

**Arguments**

- `source`: one end: a node or a node's name
- `target`: the other end: a node or a node's name

Example: addEdge(v1, v2, weight=3)

### `addEdgeField(name, type='VARCHAR', default=None)`

Create an edge field (or return the one already there).

**Arguments**

- `name`: the field's name (a valid identifier)
- `type`: VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
- `default`: value for edges that have not set it

Example: addEdgeField("kind", VARCHAR, "")

### `addNode(name, **attrs)`

Add a node (or return the existing one with that name). Extra
keyword arguments set its fields, e.g. addNode("a", color=red).

**Arguments**

- `name`: the new node's name, or a removed node to put back with its field values

### `addNodeField(name, type='VARCHAR', default=None)`

Create a node field (or return the one already there).

**Arguments**

- `name`: the field's name (a valid identifier)
- `type`: VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
- `default`: value for nodes that have not set it

Example: addNodeField("score", DOUBLE, 0)

### `addTwoMode(filename, a, b, classes=('agent', 'task'), weight=None, relation=None)`

Adds a table of ties, one row per pair, to the current graph as one block
of a meta-network. A value matches an existing node of its class by label
or name; others become new nodes with their class set. Unlike
makeFromTwoMode, which replaces the graph, this adds to it.

**Arguments**

- `filename`: the table (CSV) of ties
- `a`: column whose values are nodes of the first class
- `b`: column whose values are nodes of the second class
- `classes`: the two classes, (class of a, class of b)
- `weight`: a numeric column to use as the edge weight (repeated rows add up) (default: none)
- `relation`: value for the edges' `relation` field (default: none)

Example: addTwoMode("assignments.csv", "person", "task")

### `addUndirectedEdge(source, target, **attrs)`

Add an undirected edge between two nodes, as addEdge does. Extra
keyword arguments set its fields.

**Arguments**

- `source`: one end: a node or a node's name
- `target`: the other end: a node or a node's name

### `adoptionCurve(time, weight=None, direction=None)`

Follow an innovation through the network. Returns a table with a
row per period (each distinct adoption time): adopters, cumulative,
share (of all nodes: the S-shaped curve), atRisk (not yet adopted),
hazard (adopters / atRisk) and exposure (the mean share of contacts
who had already adopted, among those at risk). Prints a Bass fit
(p: adopting on one's own, q: by imitation) and a discrete-time
logistic regression of adopting in a period on exposure at its start,
with a linear time trend, among those at risk: is exposure tied to
adopting beyond the general rise over time?

**Arguments**

- `time`: node field with when each node took the innovation up (a number or a date; empty: never)
- `weight`: edge field that weighs each contact (default: all count the same)
- `direction`: on directed ties, which nodes count as contacts: "out" (the nodes it points to, the default), "in" (those pointing to it) or "both"; on undirected ties, all neighbours

Example: adoptionCurve(adopted)

### `adoptionInfluence(time, window=3, direction=None)`

Ask, for each adopter, how closely its adoption follows its
contacts' and leads theirs (Myers 2000; Valente et al. 2015), counting
an adoption k periods away as 1/k:

```
susceptibility   of those who adopted 1..window periods before
                 it, the (1/k-weighted) share who were its contacts
infectiousness   of those who adopted 1..window periods after it,
                 the share who count it as a contact
```

Each runs 0..1; empty when nobody adopted in the window, or for
non-adopters. A high infectiousness with many adopters in the
window is telling; with one or two it is noise. Contacts are
unweighted. Returns the adopters, most infectious first.

**Arguments**

- `time`: node field with when each node adopted (a number or a date; empty: never)
- `window`: how many periods back and ahead to look (days, for dates)
- `direction`: which nodes count as contacts, as in adoptionCurve: "out", "in" or "both"

Example: adoptionInfluence(adopted, window=3)

### `adoptionThresholds(time, weight=None, direction=None)`

Store in `threshold` each adopter's exposure when it adopted
(Valente 1996): the share of its contacts who had adopted strictly
before it. Empty for those who never adopted or have no contacts. Each
adopter's `adopter_type` crosses time with threshold: "early, low
threshold", "early, high threshold", "late, low threshold" or "late,
high threshold", early and low meaning below the adopters' mean.
Early adopters with high thresholds held out against little;
late ones with low thresholds held out though their contacts had
adopted. Returns the adopters in order of adoption.

**Arguments**

- `time`: node field with when each node adopted (a number or a date; empty: never)
- `weight`: edge field that weighs each contact (default: all count the same)
- `direction`: which nodes count as contacts, as in adoptionCurve: "out", "in" or "both"

Example: adoptionThresholds(adopted) >> table(adopted, threshold, adopter_type)

### `alignNodes(side='left', nodes=None)`

Lines up nodes along one side, like the align buttons of a drawing
program.

**Arguments**

- `side`: "left" (default), "right" or "center" give them the same x; "top", "bottom" or "middle" the same y. left lines them up on the leftmost left edge (and so on); center and middle use the middle of the nodes' bounding box
- `nodes`: the nodes to align (default: the selected nodes, or all nodes if none are selected)

### `autocorrelation(field, permutations=1000, seed=0)`

Measure whether tied nodes have similar values of a numeric node
field: Moran's I (like a correlation across the ties: above its
expected value -1/(n-1) when neighbors are alike) and Geary's C (from
squared differences across the ties: below 1 when neighbors are
alike). p-values from shuffling the values among the nodes. Returns
{"moran": {...}, "geary": {...}}, each with observed, expected,
nullMean, range95 and p.

**Arguments**

- `field`: the numeric node field
- `permutations`: how many shuffles for the p-values
- `seed`: random seed, for repeatable results

### `averageEdgeColor(edges=None)`

Color edges the average of their endpoint colors.

**Arguments**

- `edges`: the edges to color (default: all edges)

### `backboneLayout(keep=0.2, length=50)`

Lays the graph out by its backbone, the edges most embedded in dense
groups (quadrilateral Simmelian backbone, Nocaj, Ortmann & Brandes 2015;
graphlayouts' layout_as_backbone): edges are weighted by the quadrangles
they're in, re-weighted by how much their ends' strongest neighbors
overlap, and the strongest share plus every maximum spanning tree is laid
out by stress. Hidden groups in a hairball come apart. Every edge stays
drawn; the edge field backbone says which ones shaped the layout, e.g.
(backbone == false).color = '200,200,200,60'.

**Arguments**

- `keep`: the share of the strongest edges kept (default 0.2)
- `length`: pixels per hop (default 50)

### `bestAttack(methods=None, target=0.1, reinsert=False, weights=None)`

Runs several dismantling attacks (dismantle) and ranks them by how fast
they break the network: auc (area under the largest-piece curve up to the
target; lower) and removed (the share of nodes it took; lower). Each
attack's order is kept in the field attack_1, attack_2, ...; click a
method's name to color by it. The graph isn't changed.

**Arguments**

- `methods`: your own list of dismantle calls as strings, e.g. paramGrid(dismantle, method=["ci", "corehd"], reinsert=[false, true]) (default: degree, adaptive degree, betweenness, adaptive betweenness, collective influence with l=1 and 2, CoreHD and random failures)
- `target`: passed to each attack that doesn't set its own (default 0.1)
- `reinsert`: true passes reinsert=true to each attack that doesn't set it
- `weights`: how much each measure counts in the ranking, as in bestLayout: a dict such as {"auc": 2, "removed": 1}, or one measure's name to rank by it alone

### `bestBackbone(methods=None, keep=0.2, weight='weight', weights=None, apply=True, name='backbone')`

Extract several backbones (the edges that matter most) and rank them
by what they preserve. Direction is ignored and parallel edges are
added up. Each backbone is kept as the edge field backbone_<method>
(click a method's name to show only it).

**Arguments**

- `methods`: the methods to try, from the list below (default: all that suit the graph)
- `keep`: the share of edges the ranked methods keep (0 to 1), so they're compared at the same size
- `weight`: the edge field holding the weights
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `apply`: true copies the winner into the edge field name and shows only its edges (showAll() brings the rest back)
- `name`: the edge field the winner is copied into

Methods:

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

Measures (higher is better):

```
edges        share of edges kept (lower: a backbone should be small)
weight       share of the total weight kept
nodes        share of linked nodes still linked
giant        share of nodes in the largest component
strength     how well node strengths keep their order (Spearman)
communities  how alike Louvain communities are before and after (NMI)
```

When the edges' weights are all the same, threshold is left out and
weight isn't scored.

### `bestClusters(methods=None, weights=None, apply=True, truth=None, seeds=3, each=None, name='best_class', consensus=False)`

Run several community-detection methods and rank their partitions,
returning a table best first (score 1 = best on every measure, 0 =
worst). Each method keeps its own field (louvain_class, ...); click a
method's name in the table to color by it.

**Arguments**

- `methods`: the methods to try, as commands: ["louvainClusters(resolution=2)", "sbmClusters(count=4)"] (default: louvainClusters, leidenClusters, infomapClusters, walktrapClusters, fastGreedyClusters, labelPropagationClusters and eigenvectorClusters)
- `weights`: how much each measure counts, as in bestLayout: {"modularity": 2, "agreement": 0}, or a measure's name to rank by that alone (default: balanced as below)
- `apply`: true copies the winner into the field name
- `truth`: a node field of known groups; scores the truth measure (and only it, unless you give weights)
- `seeds`: runs per method for stability (1 skips it)
- `each`: stop a method after this many seconds (only methods that report progress notice it; default: no limit)
- `name`: the node field the winner is copied into
- `consensus`: true also ranks a "consensus" row: the methods' partitions combined as consensusClusters(fields=...) does (each method counts once), stored in consensus_class. Its stability comes from combining each seed's reruns. It sits in the middle of the methods, so it tends to win on agreement; weights={"agreement": 0} drops that edge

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

### `bestCommunication(target, measures=None, weight='weight', length=None, position=None, pairs='all', weights=None)`

Asks which model of communication best explains a relation between
nodes, e.g. functional connectivity read with readMatrix: it computes
each communication matrix and ranks them by the Spearman correlation with
the target over pairs of nodes (the sign is flipped for measures where
less means more, such as path length, so higher is always better). Click
a measure to compute its matrix as m.

**Arguments**

- `target`: the matrix to explain, e.g. readMatrix("fc.csv")
- `measures`: a list of communication measures to try, or one (default: all of them)
- `weight`: the edge field of connection strengths, as in communication
- `length`: the lengths path measures use, as in communication
- `position`: for "navigation": node fields giving the position, as in communication
- `pairs`: "all" pairs of nodes, or "unconnected": only pairs with no direct edge, where the models differ most (Goni et al. 2014)
- `weights`: how much each measure counts in the ranking, as in bestLayout (there is one, r)

Example: bestCommunication(fc)

### `bestLayout(layouts=None, weights=None, apply=True, tries=1, gallery=False, cache=True)`

Tries several layouts from the current positions, measures each with
layoutStats(), and keeps the best one, returning a table of every
layout's statistics and score (1 = best on every measure, 0 = worst).
Every layout tried is kept as a saved state named after it, so
morph("kkLayout()") (or clicking its name in the table) goes back to
it. The whole search is one undo step.

**Arguments**

- `layouts`: a list of layouts to try, as commands, e.g. ["kkLayout()", "forceAtlas2Layout(linLog=true)", "circleLayout(dept)"]; default: one quick layout from each family: forceAtlas2Layout(linLog=true) (energy), frLayout (spring), kkLayout (stress), lglLayout (multilevel) and motifLayout (structure first)
- `weights`: how much each measure counts, e.g. {"crossings": 3, "overlaps": 0} (the others keep their defaults: 1, and 0 for edgeOrthogonality), or a measure's name to rank by that alone, e.g. "stress"
- `apply`: false only compares: the graph stays as it was
- `tries`: runs each layout that many times, the first from the current positions and the others from random ones, and keeps its best run
- `gallery`: true opens pictures of every layout tried, side by side, best first (stateGallery); click one to go back to it
- `cache`: false runs everything again instead of reusing remembered runs (for a layout with seed=None, say)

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
search started, so the layouts are compared from the same place.
To compare settings, give a grid: bestLayout(paramGrid(bigAngleLayout,
cosine=[0, 1, 3], sine=[0, 1, 3])); the table gets a column per
setting.

Example: bestLayout(weights={"crossings": 3})

### `bestLinks(methods=None, hide=0.1, folds=3, weights=None, count=20, add=False, seed=0)`

Compare link-prediction methods: for each of several rounds it hides
a share of the edges, scores the unlinked pairs from what's left with
every method, and measures how well the hidden edges come out on top,
as evaluateLinks does. Returns a table, best first; it then lists the
winner's top predictions (predictLinks). Click a method's name to list
its predictions. The graph isn't changed unless add=true.

**Arguments**

- `methods`: a list of predictLinks methods (default: "adamic_adar", "jaccard", "common", "resource")
- `hide`: the share of edges hidden in each round (0 to 1)
- `folds`: how many rounds to run
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `count`: how many of the winner's predictions to list
- `add`: true adds the winner's listed predictions as edges
- `seed`: random seed for which edges are hidden (round i uses seed + i)

Measures:

```
auc        how often a hidden edge outscores a pair that was never
           linked (0.5 is chance; higher)
precision  of the top-scored pairs, as many as were hidden, the
           share that are hidden edges (higher)
```

Both are means over the folds (aucSpread and precisionSpread give
their standard deviation).

### `bestModel(models=None, samples=5, weights=None, seed=0, each=None)`

Fit several random-graph models to the graph, draw sample graphs
from each and rank the models by how well their graphs match this one
(direction ignored; up to 2000 nodes). Returns a table, best first;
click a model's name to draw one of its graphs in a new tab (the
degree-corrected model has no generator).

**Arguments**

- `models`: the models to try: names from the list below, and/or generator calls (see below) (default: all built-in models)
- `samples`: graphs drawn from each model (or runs of each call)
- `weights`: how much each measure counts, as in bestLayout, or a measure's name to rank by that alone
- `seed`: random seed for the sampled graphs
- `each`: stop one generator call after this many seconds (default: no limit)

Models:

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
models can also hold generator calls, to fit a model's parameters
by trying them: bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6],
p=[0.01, 0.1, 0.3])) runs each call `samples` times (with seed=0,
1, ... when it takes a seed, and without a layout) on a scratch graph,
so yours isn't touched, and ranks them with the built-in models
you list; the table has a column per parameter that varies. This is a
search by simulation, not a likelihood fit.

### `bicluster(field, k=2, weight=None, seed=0, name='bicluster_class')`

Groups both sides at once into blocks whose rows and columns link mostly
to each other (spectral co-clustering, Dhillon 2001), as biclustering does
for genes and conditions. Nodes without links get -1. Returns the blocks;
showMatrix(order=bicluster_class) shows them.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `k`: how many blocks
- `weight`: edge field of link weights (default: none, all 1)
- `seed`: random seed
- `name`: node field to store each node's block in

Example: bicluster(kind, 3)

### `bigAngleLayout(length=80, iterations=300, cosine=1.0, sine=1.0, seed=0)`

Runs BIGANGLE (Huang, Eades, Hong and Lin, 2013) from the current
positions: a spring layout with two more forces, one that opens edge
crossings toward right angles and one that spreads each node's edges
evenly around it. In the authors' study it gave fewer crossings, wider
crossing angles and more even edges than the plain spring layout, and
people read its drawings faster and more accurately. It suits small
graphs (the paper drew 10-50 nodes); crossings are checked between
every pair of edges.

**Arguments**

- `length`: natural edge length (above 0)
- `iterations`: how many steps to run (1 or more)
- `cosine`: strength of the force that opens crossings toward right angles (0 turns it off)
- `sine`: strength of the force that spreads each node's edges evenly around it (0 turns it off; both 0 is the plain spring layout)
- `seed`: random seed for nudging apart nodes that sit on the same spot

### `bigclamClusters(count=None, seed=0, name='bigclam', minStrength=None)`

Finds overlapping communities with BigCLAM (Yang & Leskovec 2013,
ported from SNAP): every node gets a strength of membership in every
community, and two nodes are likelier to be linked the more
communities they share strongly (P = 1 - exp(-sum of products of
strengths)). Stores bigclam_classes ("0;2"), bigclam_count and the raw
strengths bigclam0, bigclam1, ... (0 = none); returns the
communities, largest first (members strongest first).
showOverlaps(bigclam_classes) draws them; resize(bigclam0) shows one
community's core. Direction and weights are ignored.

**Arguments**

- `count`: how many communities to fit (default: chosen by hiding some edges and keeping the count that predicts them best, which is slower)
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a member (default: sqrt(-log(1 - density)))

### `bipartivity(method='spectral', seed=0, name='bipartivity')`

Measures how close the network is to two-mode (1 = it is; ignoring
direction, weights and loops). Returns the value. Methods:

```
"spectral"     Estrada and Rodriguez-Velazquez's beta (2005): the share
               of closed walks of even length; also stores each node's
               own beta
"frustration"  Holme et al. (2003): 1 - the share of edges inside a
               side, for the best split found by annealing
"szeged"       Pisanski and Randic's Sz/Sz* (2008), from the Szeged
               index and its revised form, within each connected piece
               (all-pairs distances; up to about 3,000 nodes)
```

**Arguments**

- `method`: "spectral", "frustration" or "szeged"
- `seed`: random seed for "frustration"'s annealing
- `name`: node field for each node's beta ("spectral" only)

### `bipartize(edges=False, seed=0)`

Finds nodes whose removal leaves a two-mode network (the odd cycle
transversal problem), or edges (edge bipartization). Both are
NP-complete, so these are heuristics: for edges, those inside a side of
the best two-way split found by annealing; for nodes, the best-connected
node of each odd cycle, keeping only those still needed. Returns the set.

**Arguments**

- `edges`: false finds nodes; true finds edges instead
- `seed`: random seed for the annealing (edges only)

Example: bipartize().color = red, or remove(bipartize(true))

### `biRank(field, alpha=0.85, beta=0.85, weight=None, query=None, count=5, name='birank')`

Ranks both sides of a two-mode network together (BiRank, He et al.
2017): a woman ranks high when she goes to high-ranked events, and an
event when high-ranked women go. Each tie's push is divided by the
square root of both ends' degrees, so a busy node can't win on activity
alone. Returns a table of the top nodes of each kind.

**Arguments**

- `field`: the node field that says which kind each node is
- `alpha`: how much the first kind's scores (the field's first value) come from their ties rather than from the prior, 0 to below 1 (default 0.85)
- `beta`: the same for the other kind (default 0.85)
- `weight`: an edge field to use as tie strength (default: every tie counts 1)
- `query`: a node or set of nodes to personalise the ranking to: each side's query nodes share its prior, and a side with none in the query gets none (default: a uniform prior)
- `count`: how many top nodes of each kind the table shows (default 5)
- `name`: node field for the scores; with the uniform prior the scores of each kind sum to about 1 (default "birank")

### `bitriangles(field=None)`

Counts the bitriangles of a two-mode network: cycles of six, three nodes
from each side (Opsahl 2013's two-mode analog of a triangle). Counted from
the triangles of one side's projection, with the nodes each pair shares
(inclusion-exclusion; no exhaustive search, unlike cycleCounts(6)).

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind (default: found by two-coloring the graph)

### `blockDensity(field, permutations=1000, seed=0)`

Print the density of ties within and between the groups of a node
field (the share of possible ties present; the diagonal is within each
group) with the expected density, that of the whole network. It tests
whether ties stay within groups: the difference between the density
within groups and between them, against shuffling the field's values
among the nodes. Returns {"density": {value: {value: d}}, "expected",
"within", "between", "difference", "nullMean", "range95", "p",
"permutations"}.

**Arguments**

- `field`: the node field whose values are the groups
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

### `blockmodel(count=None, model='structural', restarts=10, seed=0, name='block', density=0.5)`

Find a generalized blockmodel (Doreian, Batagelj & Ferligoj,
Generalized Blockmodeling, 2005; Pajek's Operations > Blockmodeling):
split the nodes into clusters so that the ties between every pair of
clusters (a block) fit an ideal block type as closely as possible, and
report the error: how many ties would have to be added or removed for
a perfect fit. Returns the result (print it, or .error, .image,
.clusters, .sizes).

**Arguments**

- `count`: how many clusters (default: 3, or the size of a prespecified model)
- `model`: "structural": every block is null (no ties) or complete (all ties), i.e. structural equivalence. "regular": null or regular (every node in the row cluster sends a tie into the column cluster and every node there receives one), i.e. regular equivalence: same kind of ties to the same kinds of others (bosses each have some workers). Or a prespecified model, as in Pajek's MDL files: a count x count list of rows, each cell a block type or a list of allowed types, e.g. [["com", "com"], ["com", "nul"]] for core-periphery (cluster 0 the core)
- `restarts`: how many random starting partitions to try
- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's cluster: with "structural"/"regular" 0 is the largest cluster; with your own model, cluster i is row i of it
- `density`: the least density a "den" block needs (0 to 1)

Block types: "nul" null, "com" complete, "reg" regular, "rre"
row-regular (every row has a tie), "cre" column-regular, "rdo"
row-dominant (one row node tied to every column node), "cdo"
column-dominant, "den" density at least density=, "dnc" don't care.
Self-ties are ignored, so a complete diagonal block needs every tie
except to itself.
The error is minimized by relocation (moving a node to another cluster
or swapping two, keeping improvements) from each random partition,
stopping early at error 0. It is a local search: more restarts can
find a lower error, and regular models especially have many
near-optimal partitions. Undirected graphs count each tie once.
Unlike blockModelClusters (structural equivalence only, by
correlating tie profiles and clustering them: fast, but no error and
no choice of model), this fits the model you choose and reports how
well it fits. Time: about 0.1-2 s per restart at 400 nodes and 3
clusters, growing with nodes squared and with count; up to 1500 nodes.
Self-ties and edge weights are ignored (binary blockmodeling).

### `bootstrapPercolation(k=2, trials=10, seed=0, show=True)`

Asks how much of the network ends up active when a random share f of the
nodes starts active and any node with at least k active neighbors
becomes active too, until nothing changes. Returns [(f, final active
share)] for f from 0 to 1 in 40 steps: for k >= 2 the jump to (nearly)
everything is sudden, a discontinuous transition (Artime et al. 2024,
Fig. 1d). The graph isn't changed.

**Arguments**

- `k`: how many active neighbors make a node active (default 2)
- `trials`: how many random starts to average at each f (default 10)
- `seed`: random seed
- `show`: true charts the result

### `boundarySpanners(field, name='spanner')`

Finds ORA's boundary spanners: nodes that are their group's only tie to
some other group, so the two groups lose touch without them. Stores the
number of groups each node alone connects its group to (0 for most
nodes) and returns the spanners. Direction is ignored.

```
boundarySpanners(dept)
spanner >> color
```

**Arguments**

- `field`: the node field of groups
- `name`: the node field to store the count in (default spanner)

### `bowTie(name='bowtie')`

bowTie() splits a directed network the way the Web was described in
2000: the largest strongly connected component ("core"), the nodes that
can reach it but not be reached from it ("in"), those reached from it
that can't reach back ("out"), "tube" nodes on paths from in to out that
bypass the core, "tendril" nodes hanging off in or out, and "other"
for nodes outside the core's weakly connected component. Returns the
field, with the part sizes in .sizes, e.g. {"core": 224, "in": 89,
...}. Undirected edges count both ways.

**Arguments**

- `name`: the node field that gets each node's part

### `bridgeCentrality(field, weight=None)`

Finds the nodes that tie one group to another (Jones, Ma & McNally 2019),
for symptoms that link two disorders or people who link two teams. It
stores bridge_strength (total size of a node's edges into other groups),
bridge_ei (their signed sum: one-step expected influence),
bridge_closeness (1 / average distance to the nodes of other groups, edges
as long as 1/size) and bridge_betweenness (shortest paths between other
groups that pass through it). Returns the nodes by bridge strength.

**Arguments**

- `field`: node field giving each node's group, e.g. community
- `weight`: edge field of edge weights (default: pcor if there is one, else weight, else 1)

Example: bridgeCentrality(community)

### `brokerage(field, name='brokerage')`

Counts, for every node, the five brokerage roles of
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
brokerage_coordinator, ..., with the total in brokerage_total. Returns a
table of the nodes with any brokerage, most first.

**Arguments**

- `field`: the node field giving each node's group
- `name`: the prefix of the fields the roles are stored in

### `bubbleTreeLayout(root=None)`

Draw each component as a Bubble Tree (Grivet et al. 2006) of its
breadth-first spanning tree: every node sits at the center of a circle
(its bubble) holding its subtree, with its children's bubbles on a
ring around it, leaving an opening toward its parent, so edges stay
short and subtrees never overlap. The bubbles are outlined; any later
layout removes them.

**Arguments**

- `root`: the node (or a list, one per component) the tree grows from (default: the best-connected node of each component)

### `butterflies(field=None, name='butterfly_count')`

Counts the butterflies of a two-mode network: two nodes on one side both
linked to the same two on the other (a 2x2 biclique, the smallest cycle a
two-mode network can have; Robins-Alexander clustering is built on them).
Each node and edge gets the number of butterflies it is in. Counted
through wedges, from whichever side has fewer (Sanei-Mehri et al. 2018):
fast on large sparse networks. Returns the total.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind (default: found by two-coloring the graph)
- `name`: node and edge field to store the counts in

### `cascadesFromEvents(events, window, name='cascade', minSize=2, show=True)`

Finds cascades in a log of events (posts, purchases, calls,
infections): an event at node v follows an event at a neighbor u (an
edge u - v, or u -> v when directed) that happened before it, at most
`window` earlier (0 < t_v - t_u <= window); chains of such events form a
cascade (SNAP's CascGraph / CascFind; Leskovec et al. 2007). Returns the
cascades, largest first, each a set of its nodes and the edges it
traveled (c.edges is every edge touching its nodes, as for any set);
.times is [{node: time}, ...] for inferNetwork(c.times) to guess who
passed it to whom without the graph. Time grows with events x degree.

**Arguments**

- `events`: the events, one of (nodes are nodes or names):

  ```
  a node field              one event per node (blank or
                            negative: none)
  [(node, time), ...]       several events per node allowed
  [(item, node, time), ...] item = what spread (a meme, a
                            product, a URL): only events of
                            the same item chain
  [(item, node, time, src)] src = the node it replied to /
                            reshared from: follows src's
                            event instead of the graph (no
                            edge needed; None = graph)
  "events.csv"              rows node,time or
                            item,node,time[,source]
  ```
- `window`: the longest gap between an event and the one it follows, above 0
- `name`: node field for each node's cascade, 0 = largest, -1 = none; a node in several takes the largest (default "cascade"). The edges events traveled along get <name>_edge
- `minSize`: cascades with fewer events than this are left out (default 2)
- `show`: true (default) prints a table (size = nodes, events, depth = longest chain of hops, duration, start node; point at a row to see the cascade) and charts the size distribution

### `center(*d)`

center() fits the whole graph; center(seq) zooms to the given elements.

### `centralityLayout(field='degree', group=None, shrink=10, length=50)`

Puts the node with the highest value of a numeric field in the center
and every other node at a distance that grows as its value falls, then
arranges the angles by stress so linked nodes stay near each other
(Brandes & Pich 2011, graphlayouts' layout_with_centrality). Unlike
concentricLayout, the radius follows the value exactly instead of a few
rings.

**Arguments**

- `field`: the numeric node field (degree, pagerank, betweenness, ...)
- `group`: a node field: each group keeps its own angular sector (default: no sectors)
- `shrink`: degrees of gap between sectors (default 10)
- `length`: pixels per hop, which sets the overall size (default 50)

Example: centralityLayout(pagerank)

### `cesnaClusters(fields, count=None, alpha=0.5, seed=0, name='cesna', minStrength=None)`

Finds overlapping communities from the links and from node
attributes together, with CESNA (Yang, McAuley & Leskovec 2013,
ported from SNAP): like bigclamClusters, but each community also
predicts attributes (a logistic model per attribute), so nodes that
share attributes are drawn together and each community is described
by the attributes it raises. Stores cesna_classes, cesna_count and
strengths cesna0, cesna1, ...; prints and labels each community with
its most characteristic attributes.

**Arguments**

- `fields`: a node field or a list of them, e.g. [dept, jobfun]; text fields become one yes/no attribute per value (dept=sales), true/false fields stay as they are, numbers become "above the median"
- `count`: how many communities to fit (default: chosen by cross-validation, which is slower)
- `alpha`: weight of the attributes against the links, from 0 (links only) up to but not including 1
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a member (default: sqrt(-log(1 - density)))

### `changePoints(series, column=None, baseline=None, k=0.5, h=None, method='cusum', show=True)`

Finds when a measure over time changed, as ORA's change detection does:
it takes the mean and standard deviation of the first `baseline` values
and flags the points that stray from them. Plots the series with the
flagged points marked and returns {"change": x of the first flagged point
(None: no change), "index", "flags": every flagged x, "mean", "sd"}.

```
changePoints([5, 6, 5, 5, 6, 5, 9, 9, 10])
changePoints(statsOverTime(year, show=false), "density")
changePoints(values, method="shewhart", baseline=10)
```

**Arguments**

- `series`: a list of numbers, of (x, y) pairs, or a table such as statsOverTime's
- `column`: for a table: the column to watch
- `baseline`: how many of the first values set the mean and standard deviation (default: a third of them, at least 3)
- `k`: for "cusum": the standardized deviation ignored as noise (default 0.5)
- `h`: the threshold: for "cusum" the sum that flags a point (default 4), for "shewhart" the standard deviations from the mean (default 3)
- `method`: "cusum" (Page 1954) adds up standardized deviations beyond k in each direction and flags a point when either sum passes h: small lasting shifts show up; "shewhart" flags a single value more than h standard deviations from the mean: sudden jumps
- `show`: true plots the series

### `clearMessages()`

clearMessages() removes every message.

### `cliqueCensus(maxSize=None, perNode=False, limit=50000000)`

Counts the cliques of every size from 3 up (groups where everyone is
linked to everyone; a triangle is a 3-clique), every clique, not just the
largest ones, which largestCliques() gives. Each clique is found once,
grown only toward later nodes of a degeneracy order (kClist, Danisch et
al. 2018): quick on sparse graphs, but dense ones can have very many
cliques. Direction is ignored. Returns {size: count}.

**Arguments**

- `maxSize`: the largest clique size to count, e.g. 5 (default: no limit)
- `perNode`: true also stores in each node how many cliques of each size it is in, in fields cliques3, cliques4, ...
- `limit`: stop with an error after this many cliques (default 50 million)

### `clusterAgreement(fields, name='agreement')`

Gives every node an agreement (0-1): across each pair of results, the
share of the nodes grouped with it in one that are grouped with it in
the other too. 1 = the results agree where it belongs; low values are
boundary nodes the methods dispute (agreement >> color shows them).
Returns the mean.

**Arguments**

- `fields`: a list of node fields of groups (community results)
- `name`: node field to store the agreement in (default "agreement")

Example: clusterAgreement([louvain_class, leiden_class, infomap_class])

### `clusterGallery(field=None, relayout=False, count=60, order='size', columns=None, live=False, images=False, side='right')`

Open a gallery with a small drawing of each group of a node field,
each scaled to fit its tile. Hovering a tile highlights its nodes,
clicking selects them; pointing at nodes in the graph lights up their
tiles. Any groups can go in a gallery too: groupBy(dept) >> gallery.
(clusterView is its old name.)

**Arguments**

- `field`: the node field whose groups to show (default: the newest clustering, a *_class field)
- `relayout`: true lays each group out on its own (a spring layout of just its nodes and the edges among them) instead of keeping its place in the whole drawing
- `count`: the most tiles to show
- `order`: the order of the tiles: "size" (largest first), "value" (by the field's value), a numeric node field (highest group average first, e.g. order=pagerank), or a list of values; a leading "-" reverses it ("-size": smallest first)
- `columns`: tiles per row, e.g. 1 for wider tiles (default: as many as the panel allows)
- `live`: true redraws it after every change to the graph (or click Live on the panel)
- `images`: true draws each tile as a picture (PNG) instead of SVG, much lighter with many or big clusters (count=500)
- `side`: "right" (a panel beside the graph) or "bottom" (one long row of tiles under the graph)

Example: clusterGallery(louvain_class)

### `clusterSignificance(samples=20, resolution=1.0, seed=0)`

Asks whether the communities are more than chance: modularity is high
even in random networks (Guimera et al. 2004), so it compares the
modularity Louvain finds here with what it finds in random networks with
the same degrees (edge-end swaps). Reports both, the z-score and an
empirical p-value (the null isn't normal, so trust p over z). Edge
weights and direction are ignored.

**Arguments**

- `samples`: how many random networks (default 20)
- `resolution`: Louvain's resolution, as in louvainClusters (default 1)
- `seed`: seed for Louvain and the random networks (default 0)

### `clusterStates(states=None, resolution=1.0, smooth=True, seed=0, name='leiden_class')`

Find communities (Leiden) in every saved state; then
trackCommunities(leiden_class) and plotFlow follow them. Returns a row
per state: its groups and how much they agree with the state before
(NMI: 1 the same, 0 unrelated).

**Arguments**

- `states`: the saved states, in order (default: all of them)
- `resolution`: above 1 gives more, smaller communities
- `smooth`: true starts each state from the communities of the one before, so groups only change where the graph does, instead of reshuffling at every step
- `seed`: random seed
- `name`: the node field each state's communities are saved into

### `codaClusters(count=None, seed=0, name='coda', minStrength=None)`

Finds communities in a directed network with CoDA (Yang, McAuley &
Leskovec 2014, ported from SNAP): each node gets a sending and a
receiving strength for every community, and u -> v is likelier the
more u sends to communities v receives in. A community can be
cohesive (its senders are its receivers: a group that talks among
itself) or 2-mode (senders differ from receivers: fans and stars,
buyers and sellers). Stores coda_classes (communities a node sends or
receives in), coda_count, and strengths coda_out0, coda_in0, ...;
prints each community's kind, senders and receivers; returns the
communities, largest first. Undirected edges count both ways.

**Arguments**

- `count`: how many communities to fit (default: chosen by cross-validation, which is slower)
- `seed`: random seed (None varies the result)
- `name`: prefix for the stored fields
- `minStrength`: strength a node needs to count as a sender or receiver (default: sqrt(-log(1 - density)))

### `collapseMotifs(kind='fan', smallest=3)`

Collapses every motif found by findMotifs into one meta-node (labeled
with the kind and its size), which simplifies the drawing without
losing anything: expand(node) or expandAll() bring the members back.
Returns the meta-nodes.

**Arguments**

- `kind`: "fan", "connector" or "clique", as in findMotifs
- `smallest`: the fewest members a motif can have

Example: collapseMotifs("fan")

### `collectiveInfluence(l=2, name='ci')`

Stores each node's collective influence (Morone and Makse 2015): (k - 1)
times the sum of (k - 1) over the nodes exactly l steps away, where k is
degree. High CI marks the nodes whose removal breaks the network apart
soonest, including ones that are not hubs but sit next to many;
dismantle("ci") removes them one at a time, recomputing as it goes.
Returns the field.

**Arguments**

- `l`: how many steps out to look (default 2)
- `name`: the node field to store the scores in (default ci)

### `colorBy(field, start=None, end=None, middle=None, palette=None, transform='linear', midpoint=None)`

Color elements along a gradient in proportion to a numeric field's
value. Compare colorize, which spaces distinct values evenly.

**Arguments**

- `field`: the number field to color by
- `start`: color for the lowest value, or a palette name (then leave end out): colorBy(field, "viridis")
- `end`: color for the highest value
- `middle`: a color for the middle of the gradient
- `palette`: a palette name instead of start and end (see palettes), e.g. "viridis", or "RdBu" with midpoint=0 for diverging data
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)
- `midpoint`: a value that gets the middle color (white unless given), with the ends equally far from it, so equal changes up and down look equally strong (linear transform only)

Example: colorBy(lfc, blue, red, midpoint=0)

### `colorByPhase(field, period=None, saturation=0.75, lightness=0.55)`

Color elements around a color wheel by a cyclic value such as an
oscillator's phase or an angle, so values a whole period apart get the
same color and nearby values similar ones (unlike colorBy, whose ends
differ).

**Arguments**

- `field`: the number field holding the cyclic value
- `period`: the length of one cycle (default: 2*pi; 360 for degrees, 24 for hours)
- `saturation`: color saturation, 0 to 1
- `lightness`: color lightness, 0 to 1

Example: colorByPhase(phase)

### `colorGraph(strategy='DSATUR', show=True, name='color_class')`

Gives every node a color class (0, 1, 2, ...) so that no two neighbors
share one, using as few as it can find (greedy coloring). Returns the
classes (as groups, largest first: len(colorGraph()) is the number of
colors). Planar networks (maps) never need more than four, though greedy
methods sometimes use five.

**Arguments**

- `strategy`: the order nodes are colored in: "DSATUR" (default), "largest_first", "smallest_last" or "random_sequential"
- `show`: true (default) also colors the nodes by class
- `name`: node field to store the class in (default "color_class")

### `colorize(field, *cs, palette=None, transform=None, order=None)`

Pick colors to suit a field: each value its own clearly different
color for text, true/false and group ids (louvain_class and the like;
the largest group first, see distinctColors), a gradient for numbers
(plasma_mid, the middle half of plasma, which shows on light and dark
backgrounds; diverging around 0 when the values cross it, and a sqrt or
log transform when they are skewed). colorize(field, start, end) or
colorize(field, start, middle, end) makes a gradient over the sorted
values. colorize(field, {"dept1": red, "dept2": blue}) colors the
listed values (as field >> color({...}) does); the rest keep their
color. Classes take colors in the field's order (dept.order =
["dept3", "dept1"], "value", "text", "rank"; the largest group first
when it has none).

**Arguments**

- `field`: the node or edge field to color by
- `palette`: a palette name (see palettes): a categorical one ("Set2", "tableau10") gives the largest group its first color; a sequential or diverging one ("Blues", "viridis", "RdBu") runs over the sorted values; "distinct" treats any field, numbers included, as classes, each value its own color. colorize(field, "Set2") is the same
- `transform`: for numbers: "linear", "log", "sqrt" or "rank" (default: chosen from the values)
- `order`: the class order for this call, as for the field's order: a list of values, "value", "text" or "rank" (sorted, the palette's colors from its first; with "pajek", whole-number classes otherwise get the color of their number)

With "pajek", whole-number classes get Pajek's color for their number,
as Pajek draws a partition (class 0 cyan, 1 yellow, 2 lime green, ...),
whichever classes there are; order="rank" gives the smallest class
the first color instead.

Example: colorize(dept, "pajek", order="value")

### `combineGraphs(other, how='union', name=None)`

Combines this graph with another graph of the session into a new one,
matching nodes by name, as Pajek's Networks menu does. Edges are
matched with their direction (undirected ones either way). The result
opens in a new tab; use(name) goes back.

**Arguments**

- `other`: the name of the other graph (a tab; see graphNames())
- `how`: how to combine them:

  ```
  "union"         nodes and edges of both; weights of
                  matching edges add up
  "intersection"  edges in both (weight: the smaller)
  "difference"    edges of this graph that the other lacks
  "multiply"      the matrix product: an edge a -> c weighted
                  by the sum over b of weight(a, b) x
                  weight(b, c), e.g. authors x papers times
                  papers x papers gives authors x papers
                  cited; undirected inputs give undirected
                  edges when the product is symmetric
  ```
- `name`: the new graph's name (default: "<this> <how> <other>")

### `communication(measure='spe', weight='weight', length=None, position=None, show=True)`

Computes a communication matrix: for every pair of nodes, how well a
signal could travel from one to the other under a model of how signals
move (Seguin, Sporns and Zalesky 2023). Returns a matrix m: m.row(v) puts
v's values to every node in a node field (colorize it: where would
stimulating v reach?), m.column(v) those into v, m.at(a, b) one value,
m.mean() the average, m.show() draws it; qapCorrelation(m, fc) compares
it with another relation. Direction is ignored.

**Arguments**

- `measure`: the model, from routing to diffusion: "spe": shortest path efficiency, 1/length (the default); "spl": the length itself; "hops": the fewest steps; "navigation": greedy routing, each node passing the signal to its neighbor nearest the target in space (prints the share of pairs it reaches and how its paths compare with the shortest; failed pairs are None); "search": search information, the bits a random walk would need to follow the shortest path (lower = easier to find); "transitivity": path transitivity, how many local detours surround the shortest path; "mfpt": mean first passage time of a random walk (steps); "diffusion": its inverse; "communicability": all walks, shorter ones counting more
- `weight`: the edge field of connection strengths (more = stronger; None counts each edge as 1)
- `length`: the lengths path measures use: 1/weight by default, "log" for -log(weight/max), or an edge field of physical lengths (e.g. fiber_length)
- `position`: for "navigation": a list of node fields giving the position (default x, y and z if there is a z)
- `show`: true prints a summary

### `compareGraphs(*states, models=True, seed=0)`

Says how alike whole graphs are, by NetLSD (Tsitsulin et al. 2018): how
heat spreads over each graph at 250 time scales, from within a
neighborhood to the whole graph, compared as a distance (0 =
indistinguishable; only the order and relative size of distances mean
anything). It compares the current graph with saved states (saveState):
name some as the first arguments, or all are used. The nearest model
hints at what kind of network this is. Returns a table, nearest first.
Up to 2000 nodes; direction is ignored.

**Arguments**

- `models`: true (default) also compares with random graphs of the same size: "random" (same nodes and edges), "same degrees" (edges rewired, degrees kept), "scale-free" (Barabasi-Albert) and "small-world" (Watts-Strogatz); false compares states only
- `seed`: seed for the random graphs (default 0)

### `complement(seq)`

Everything not in seq: nodes if seq has nodes, edges if it has edges.

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `composeNetworks(a, b, c, relation=None, weight='count', tab=False, name=None)`

Derives a-c ties through b, as ORA's matrix algebra does: block agent x
task times block task x knowledge gives the knowledge each agent's tasks
need. Each nonzero product becomes an edge with relation
"derived:agent-task-knowledge" and a weight. Running it again replaces
that set; undo() removes it. a == c (agent, task, agent: agents sharing
tasks) gives ties between different nodes only.

**Arguments**

- `a`: the class the derived ties start from, e.g. "agent"
- `b`: the class they go through, e.g. "task"
- `c`: the class they end at, e.g. "knowledge"
- `relation`: use only ties with this relation (see metaMatrix)
- `weight`: "count": the product (how many b nodes link them); "binary": every weight 1
- `tab`: true puts just the a and c nodes and the derived ties in a new graph instead (use() goes back)
- `name`: name of that new graph (default: "a-c via b")

Example: composeNetworks("agent", "task", "knowledge")

### `condenseGraph()`

removeDisconnected, removeSelfLoops, then alternate removeLeaves and
shortcutNodes until nothing changes. Returns [removed, added].

### `congruence(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

Measures how well who-knows-what and who-has-what match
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
CMU-ISR-20-110); help in the module orgdesign for each formula.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `consensusClusters(fields=None, runs=10, threshold=0.5, resolution=1.0, seed=0, name='consensus_class')`

Combines many community detections into one (Lancichinetti & Fortunato
2012): it counts for every pair of nodes the share of results that group
them together, keeps the pairs at or above a threshold as a weighted
network and clusters that, repeating until every run agrees. The result
is steadier than any single run. Also stores agreement (as
clusterAgreement, for the starting results). Returns the communities.

**Arguments**

- `fields`: community results you already have, e.g. [louvain_class, infomap_class] (each method then counts once; nodes the methods split are settled by Louvain on the shared network). Default: run Louvain `runs` times with different seeds
- `runs`: how many Louvain runs per round (default 10)
- `threshold`: the share of runs a pair must be grouped together in to be kept, above 0 up to 1 (default 0.5)
- `resolution`: Louvain's resolution, as in louvainClusters (default 1)
- `seed`: seed for the first run; later runs add 1, 2, ... (default 0)
- `name`: node field to store the community in (default "consensus_class")

### `constrainedStressLayout(x=None, y=None, length=50)`

Puts every node at its value of a numeric field along one axis and
arranges the other axis by stress, so it reads as a timeline or a
ranking and still as a network (graphlayouts'
layout_with_constrained_stress). The field's range is spread over as many
hops as the graph is wide. Give one of x or y.

**Arguments**

- `x`: a numeric node field placed left to right
- `y`: a numeric node field placed upwards
- `length`: pixels per hop (default 50)

Example: constrainedStressLayout(x=year)

### `convolutionClusters(field, width=None, name='convolution_class')`

Split nodes into classes by the values of a numeric node field
(Melancon and Sallaberry 2008): the values are histogrammed, the
histogram is smoothed with a Gaussian, and it is cut at the valleys (local minima) of the
smoothed curve; nodes between two cuts share a class. Try
plotHistogram(field) to see the valleys. Nodes without a number get -1.
Stores the class (0 = largest) and returns the classes.

**Arguments**

- `field`: the numeric node field to split by
- `width`: the Gaussian's standard deviation (default: Silverman's rule of thumb); smaller gives more classes
- `name`: name of the node field to write

Example: convolutionClusters(pagerank)

### `copyNode(template, name, **extra)`

Create a node with all field values copied from another. Extra
keyword arguments set fields on the new node.

**Arguments**

- `template`: the node to copy
- `name`: the new node's name

### `corePeriphery(name='core')`

corePeriphery() splits the nodes into a densely connected core and a
periphery that links to the core but hardly to itself (Newman, Networks,
section 14.7.3; Borgatti and Everett's discrete model): the split that
best matches the ideal pattern where every pair involving a core node
is linked and no pair of peripheral nodes is. Returns the field, with
.size (the core's size) and .fit (the correlation with the ideal
pattern). Direction is ignored.

**Arguments**

- `name`: the node field set to 1 in the core, 0 outside

### `correspondenceAnalysis(field, rows=None, weight=None, name='ca', layout=False)`

Places both sides of a two-mode network on the same map (Greenacre 1984;
ORA's Correspondence Analysis): rows and columns (the other side) that
share ties sit close together, and the first axis is the strongest
pattern in who goes with what. It is the SVD of the standardized
residuals of the row x column table. Coordinates go in <name>1 and
<name>2 (nodes with no ties get none). Prints each axis's share of the
inertia (how much of the pattern it shows) and returns the two fields.

```
correspondenceAnalysis(kind)
correspondenceAnalysis(kind, layout=true)    # also draw it
```

**Arguments**

- `field`: the node field saying which side each node is on
- `rows`: the value of field that marks the row side (default: its first value)
- `weight`: an edge field that counts ties by weight (default: each tie 1)
- `name`: the prefix of the coordinate fields (default ca: ca1, ca2)
- `layout`: true also places the nodes at their coordinates

### `countPattern(pattern, at=None, name='pattern_count', without=None, **conditions)`

Counts, for every node, the matches of a pattern it takes part in, and
stores the count in a field, as Cypher's COUNT { } does. Conditions are
given as name=condition, as in match(). Returns the field.

```
countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
countPattern("(n)-(a)-(b)-(n)", name="triangles")
```

**Arguments**

- `pattern`: the pattern, as in match()
- `at`: the name in the pattern whose node gets the count (default: the pattern's first named node)
- `name`: the node field for the count (default pattern_count)
- `without`: a pattern that must not also occur, as in match()

### `cugTest(measure, models=('density', 'degrees'), field=None, samples=200, seed=0)`

A conditional uniform graph (CUG) test: is a statistic of this
network unusual for random networks that share some of its features?
Returns a table, a row per model: observed, nullMean, range95 (middle
95% of the random networks), pGreater and pLess (shares at least / at
most as extreme, counting the observed network). Direction is kept;
parallel edges count once.

**Arguments**

- `measure`: "transitivity", "clustering" (average local), "reciprocity", "degreeAssortativity", "averagePathLength" and "diameter" (over pairs that can reach each other), "components", "centralization" (Freeman's, of degree), or with field: "eiIndex" and "assortativity" (the nodes keep their values, the edges move). A function works too: it gets a networkx graph and returns a number
- `models`: which random networks to compare with, each on the same nodes: "density" (the same number of edges, placed at random, G(n, m)) and/or "degrees" (every node keeps its degree, edges rewired by swaps)
- `field`: the node field for "eiIndex" and "assortativity"
- `samples`: random networks drawn per model
- `seed`: random seed, for repeatable results

Example: cugTest("transitivity")

### `cycleCounts(maxLength=6, limit=5000000)`

Counts the simple cycles of each length from 3 up, ignoring direction:
{length: count}. In a two-mode network only even lengths occur. The search
is exhaustive.

**Arguments**

- `maxLength`: longest cycle to count
- `limit`: most search steps before it stops with an error (then try a smaller maxLength)

### `dagLevel(name='dag_level')`

Give each node of a directed acyclic graph its level: 0 for a
source (no incoming edges), otherwise one more than the highest level
among the nodes with an edge into it, i.e. the length of the longest path
reaching it. Useful as a layer for hierarchical drawings. Raises an
error when an edge is undirected or the graph has a cycle. Returns
the field.

**Arguments**

- `name`: name of the node field to write

### `demo(step=None)`

Starts a guided tour of GUESS for newcomers, from selecting nodes to
communities, what-if analysis, Altair charts, a contagion model and a
small app. Each step explains an idea and runs its code as a normal
console cell. If you have a graph of your own, the tour opens the sample
in a new graph tab and leaves yours alone.

**Arguments**

- `step`: where to start: a step number (1 starts again, 9 at step 9) or a level, "basic", "intermediate" or "advanced", for its first step (default: where you left the tour)

Example: demo(), demo(1), demo("advanced")

### `densification(time, steps=20, show=True)`

Asks whether a growing network gets denser: as it grows, edges e(t) ~
nodes(t)^a (Leskovec, Kleinberg & Faloutsos 2005). The network at time t
is the edges up to t and the nodes they touch; repeated ties between the
same two nodes count once. a = 1: mean degree stays the same as it grows
(sparse, as most models assume); a > 1: it densifies (1.1-1.7 in citation,
patent and collaboration networks); a = 2: a fixed share of all pairs
(dense, as graphon models imply). Returns {"a", "points"}.

**Arguments**

- `time`: edge field (a number or date) saying when each edge appeared
- `steps`: at how many times to measure the network
- `show`: true draws the log-log line with its fit

Example: densification(year)

### `density()`

The share of all possible node pairs that are linked: linked pairs
divided by n(n-1)/2 (parallel edges count once, self-loops not at all).
Direction counts: when any edge is directed, linked ordered pairs
divided by n(n-1), an undirected edge linking both ways (so a -> b
alone is 1/2 of the pair, a -> b plus b -> a all of it).

### `densityMap(weight=None, radius=None, levels=4, palette='Blues', heat=True, lines=True, opacity=0.6)`

Shades the space under the graph by how crowded it is with nodes (a
heatmap) and draws contour lines around the dense areas. It follows
layouts and hidden nodes. removeDensityMap() takes it away.

**Arguments**

- `weight`: a numeric node field to weight each node by (missing or negative values count 0); default: each node counts once
- `radius`: how far each node spreads, in graph units (default: from the spacing of the nodes)
- `levels`: the number of contour lines (0 to 20), or a list of levels as fractions of the peak, e.g. [0.25, 0.5, 0.75]
- `palette`: any palette name (see palettes())
- `heat`: false draws only the contour lines
- `lines`: false draws only the heat
- `opacity`: the heat's strongest opacity, 0 to 1

Example: densityMap(sales)

### `differenceTest(a=None, b=None, measure='strength')`

Asks whether node a's strength (or another measure) really differs from
node b's, from networkStability()'s resamples (bootnet's bootstrapped
difference test): the middle 95% of the resampled differences, significant
when it leaves out 0. Returns {"difference", "low", "high", "significant"}
(a list of them for all pairs).

**Arguments**

- `a`: a node, or an edge for measure="edge" (default: with b omitted too, prints every significantly different pair)
- `b`: the node (or edge) to compare it with
- `measure`: "strength", "expected influence", or "edge" to compare two edges' weights

### `diffusionCentrality(p=None, T=None, name='diffusion')`

How many times, in expectation, the network hears a piece of news that
starts at a node, when each informed node tells each neighbour with
probability p in each of T rounds (Banerjee, Chandrasekhar, Duflo &
Jackson 2013): DC = sum over t = 1..T of (pA)^t 1. Directed edges carry
the news from source to target. As T grows, with p below 1/lambda1 (the
largest eigenvalue of A) it approaches Katz-Bonacich centrality
(up to scale); with p above 1/lambda1 it becomes proportional to
eigenvector centrality. Stores the node field and returns {node: value},
highest first.

```
diffusionCentrality()
diffusionCentrality(p=0.2, T=3)
```

**Arguments**

- `p`: the chance a node passes the news to each neighbour per round (default 1/lambda1, the paper's critical value)
- `T`: the number of rounds (default: the diameter, the longest shortest path following direction; on more than 2,000 nodes, the longest found from 50 starting nodes)
- `name`: the node field for the result

### `disableExtension(name)`

Turns an extension off: its commands go away now and it doesn't load
at start-up, but it stays installed (enableExtension brings it back).

**Arguments**

- `name`: the extension's name, as extensions() lists it

Example: disableExtension("brokerage")

### `dismantle(method='ci', target=0.1, reinsert=False, l=2, seed=0, name='attack_order', show=True)`

Removes nodes, as an attacker would, until the largest connected piece
holds at most `target` of the nodes, and says how many it took. The graph
isn't changed. Stores the order of removal in a node field (1 = first;
attack_order >> color shows it), charts the largest piece against the
share removed, and returns {"nodes": removed nodes in order, "removed":
how many, "share": as a share of all nodes, "auc": area under the curve
up to the target (lower means a faster break-up; the measure in Artime
et al. 2024), "curve": [(share removed, largest piece share)]}. Direction
is ignored. bestAttack() compares the methods.

**Arguments**

- `method`: the attack, or a node field (highest first): "degree", "betweenness", "pagerank": highest first, ranked once; "adaptive degree", "adaptive betweenness", "adaptive pagerank": ranked again as nodes go (betweenness and PageRank every 1% of the nodes); "ci": collective influence (Morone and Makse 2015), recomputed as nodes go; "corehd": the highest degree in the 2-core until there is no core, then trees cut at their centers (Zdeborova et al. 2016), fast and among the best; "random": failures, for comparison
- `target`: stop when the largest piece holds at most this share of the nodes, between 0 and 1 (default 0.1)
- `reinsert`: true puts back the removed nodes the attack didn't need, those that join the smallest pieces first (Braunstein et al. 2016); it lowers the count for every method
- `l`: for "ci": how many steps out to look (default 2)
- `seed`: random seed, for "random" and tie-breaking
- `name`: the node field for the order of removal (default attack_order)
- `show`: true prints the result and draws the chart

### `distance(source, target)`

The straight-line distance between two nodes' positions on screen.

**Arguments**

- `source`: the first node
- `target`: the second node

### `distributeNodes(axis='x', nodes=None)`

Spreads nodes so their centers are evenly spaced between the two
outermost ones, keeping their order.

**Arguments**

- `axis`: "x" (default) spreads them horizontally, "y" vertically
- `nodes`: the nodes to spread (default: the selected nodes, or all nodes if none are selected)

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

Finds a smallest set of nodes from which a linear dynamic system on the
network can be steered to any state (structural controllability, Liu,
Slotine and Barabasi 2011): the nodes left unmatched by a maximum matching
of the edges' heads to their tails. Edges should be directed (an
undirected edge counts both ways). Marks them, prints their share n_D and
returns them.

**Arguments**

- `name`: node field marking the driver nodes

### `duplicate(items, dx=20, dy=20)`

Copy nodes, every field, with the edges among them, and return the
copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the
name becomes the new name, one set by hand is kept. Edges to nodes
outside items are not copied. Edit mode's Ctrl/Cmd+D runs it on the
selection.

**Arguments**

- `items`: the nodes to copy (a node, or a set or list; edges in it are ignored)
- `dx`: how far to the right of each original its copy goes
- `dy`: how far below each original its copy goes

### `edgeBetween(a, b)`

The set of edges joining two nodes, in either direction; usually one
edge, empty when they aren't linked. edgeBetween(a, b).color = red
styles it; edgeBetween(a, b)[0] is the edge itself.

**Arguments**

- `a`: one node, or its name
- `b`: the other node, or its name

Example: edgeBetween("Alice", "Bob")

### `edgeBoostClusters(method='louvain', link='common', runs=50, share=None, threshold=None, seed=0, name='edgeboost_class')`

Finds communities that survive missing ties (EdgeBoost: Burgess, Adar &
Cafarella 2016). It adds a random batch of likely-but-absent ties to the
network, scored by link prediction, clusters it, and repeats. Nodes
grouped together in many runs form the communities; nodes in no steady
group of three or more join the group they share most runs with. Helps
most on sparse or partly observed networks. Returns the communities.

**Arguments**

- `method`: the clustering: "louvain" (default), "leiden", "infomap", "walktrap" or "labelpropagation"
- `link`: the link prediction score: "common" neighbours (default), "jaccard", "adamic_adar" or "local_path"
- `runs`: how many runs (default 50, at least 3)
- `share`: add ties equal to this share of the edges each run (e.g. 0.1 for 10%; default: a random number each run)
- `threshold`: the share of runs a pair must be grouped together in (e.g. 0.8; default: the cutoff that best separates steady groups)
- `seed`: seed for the random choices (default 0)
- `name`: node field to store the community in (default "edgeboost_class")

Example: edgeBoostClusters(method="infomap", link="jaccard")

### `edgeCrossings(pairs=False)`

Counts the pairs of edges that cross in the current drawing, with edges
as they are drawn: straight, routed through bends (bundling, orthogonal
routing) or curved (curvedEdges); edges sharing a node don't count. A
planar network can be drawn with no crossings; finding such a drawing is
another matter.

**Arguments**

- `pairs`: true returns the crossing pairs of edges instead of the count

Example: for e1, e2 in edgeCrossings(pairs=true): e1.color = red

### `edgeData(*args)`

edgeData(field, ...) or edgeData(edges, field, ...): one row per edge
(`name` is "a-b"), with `_edge`, the edge's id, for linking.

### `edgeStrength(name='edge_strength')`

Measure how embedded each edge is in its neighborhood
(Auber, Chiricota, Jourdan and Melancon 2003): it counts the triangles
and squares through the edge, relative to how many there could be. Edges
inside dense groups score high; a bridge between groups scores 0, so
hiding or cutting weak edges reveals the groups (see strengthClusters).
Directions are ignored. Returns the field.

**Arguments**

- `name`: name of the edge field to write

### `effectiveDiameter(q=0.9, samples=None)`

The number of hops within which most of the connected pairs of
nodes lie, interpolated between whole hops (Leskovec, Kleinberg,
Faloutsos 2005; SNAP's definition). Less sensitive to a few long
paths than the diameter. Direction is ignored.

**Arguments**

- `q`: the share of connected pairs (0 to 1)
- `samples`: search from this many random nodes (default: every node, or 1000 when there are over 2000 nodes)

### `effectiveDistance(node, weight='weight', name='eff_distance')`

Measures how 'close' every node is to the given one through a travel
network, as an epidemic would see it (Brockmann and Helbing, Science
2013). From node m, the share of m's traffic (weight) that goes to n is
P; the step m -> n costs 1 - ln P, so busy routes are short and a route
among many is long. Marks the edges of the shortest-path tree in the edge
field `eff_tree`. Arrival times of real epidemics grow almost linearly
with it. Returns the field.

**Arguments**

- `node`: where the epidemic starts
- `weight`: the edge field of traffic (None: every edge 1)
- `name`: the node field for the shortest total (unreachable nodes get None; default eff_distance)

### `egpHazard(formula, coef=None, process=None, rate=1, duration=None, toggles='all')`

The rate at which each pair of nodes would toggle next (form or
end its tie) under an ERGM generating process, from the graph as it
is (ergmgp's EGPHazard). Returns a table, fastest first: from, to,
formation (true for a tie that would form) and logHazard (the log
rate; exp(logHazard) is the expected toggles per unit of time).

**Arguments**

- `formula`: the model, as in simulateEGP
- `coef`: the coefficients, as in simulateEGP
- `process`: "LERGM" (default), "CRSAOM", "CI", "DS" or "CTERGM", as in simulateEGP
- `rate`: multiplies every rate
- `duration`: the mean tie duration of a CDCSTERGM, as in simulateEGP
- `toggles`: "all" pairs, "edges" (ties that would end) or "nulls" (ties that would form)

Example: egpHazard(edges + esp(0), coef=[-1.5, 0.3]) >> table

### `eigengenes(traits=None)`

Each module's eigengene from the last makeFromCoexpression: {module: [one
value per sample]}, the module's main up-and-down pattern. With traits it
instead prints and returns the correlation of every module with every
trait and its p-value (Fisher z), WGCNA's module-trait table.

**Arguments**

- `traits`: a dict {name: [one number per sample]} (default: none, return the eigengenes)

### `eiIndex(field)`

Krackhardt and Stern's E-I index: (external ties - internal ties) /
all ties, where internal ties join two nodes in the same group. -1: every tie stays inside its group; +1: every tie
crosses groups. Returns {"overall": ..., "groups": {value: index}} (a
group's index counts the ties of its members) and stores each node's own
index in the node field ei.

**Arguments**

- `field`: the node field giving each node's group

### `einverse(seq)`

All edges not in seq.

**Arguments**

- `seq`: an edge or a set or list of edges

### `embed(dims=8, walks=10, length=40, window=5, p=1.0, q=1.0, seed=0, name='emb')`

Gives every node coordinates such that nodes in similar network
positions are close (node2vec, Grover and Leskovec 2016): random walks
from every node, then a factorization of how often nodes co-occur
within a few steps of each other. The coordinates are ready for
scatterLayout(emb0, emb1), similarity searches or a classifier
(toNetworkX(), or export the table). Fine up to a few thousand nodes.

**Arguments**

- `dims`: how many dimensions (coordinates per node)
- `walks`: how many random walks start from each node
- `length`: how many nodes long each walk is
- `window`: how many steps apart two nodes can be and still count as co-occurring
- `p`: return bias: below 1 the walks tend to step back to where they came from
- `q`: explore bias: below 1 the walks tend to move away to new nodes
- `seed`: random seed for the walks
- `name`: the fields' prefix: emb gives emb0, emb1, ...

Example: embed(dims=8)

### `enableExtension(name)`

Turns an extension back on and loads it.

**Arguments**

- `name`: the extension's name, as extensions() lists it

Example: enableExtension("brokerage")

### `enrichment(seq, sets, background=None, count=10, smallest=2, show=True)`

Test which sets are over-represented among some nodes. For each set
it gives the overlap k of n nodes, the set's size K among the N
background nodes, the fold enrichment (k/n)/(K/N), the hypergeometric
p-value and the Benjamini-Hochberg q-value (the false discovery rate
over all sets tested). Returns all rows as dicts, best first.

**Arguments**

- `seq`: the nodes to test, e.g. leiden_class == 0
- `sets`: the sets, from readSets or any {name: [node names or labels]}
- `background`: the nodes to compare against (default: every node in the graph that is in at least one set)
- `count`: how many rows to print, by p-value
- `smallest`: skip sets with fewer background members than this
- `show`: false prints nothing (just returns the rows)

### `ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0, bipartite=None, constraints=None, offsetCoef=None, missing=None, init=None, target=None, maxit=20, verbose=False, loglik=True, response=None, reference=None)`

Fits an exponential random graph model to the graph: how likely each
tie is given the rest of the network and the nodes' fields. A positive
estimate means networks with more of that statistic are more likely
(homophily for nodematch, closure for gwesp). The network is directed
if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
Written from the published methods (Hunter & Handcock 2006 and
others; see the manual), up to 3000 nodes.

**Arguments**

- `formula`: the model's terms joined by +, named as in statnet's ergm: edges, density, mutual, asymmetric, sender, receiver, triangle, ttriple, ctriple, transitive, intransitive, m2star, cycle(k), triadcensus, balance, kstar(k), istar(k), ostar(k), degree(k), idegree(k), odegree(k), degrange(from, to), idegrange, odegrange, concurrent, isolates, gwdegree(decay), gwidegree, gwodegree, esp(k), dsp(k), nsp(k), gwesp(decay), gwdsp(decay), gwnsp(decay), nodematch(field), nodemix(field), nodefactor(field), nodeifactor, nodeofactor, nodecov(field), nodeicov, nodeocov, absdiff(field), absdiffcat(field), edgecov(x), dyadcov(x), and for two-mode networks b1factor(field), b2factor, b1cov(field), b2cov, b1star(k), b2star(k), gwb1degree(decay), gwb2degree. Operators: F(terms, filter) counts terms on the dyads a filter passes (absdiff(grade) < 1, not nodematch(group)); S(terms, group == "a") on a subgraph; Symmetrize(terms, "weak") on a directed network made undirected; a:b and a*b interact dyad-independent terms; Sum(terms, label). A field expression is a covariate: nodecov(wealth^2). k may be a list, e.g. esp([0, 1, 2]), for one term each. nodematch(field, diff=true) gives each value its own homophily term. Factor terms (nodefactor, nodeifactor, nodeofactor, nodemix, nodematch, b1factor, b2factor) take levels=[values to keep]; levels=-1 drops the first value, levels=true keeps all. On directed networks the shared-partner terms (esp, dsp, nsp, gwesp, gwdsp, gwnsp) count partners k of i->j with i->k->j (type="OTP", the default), or type="ITP" (j->k->i), "OSP" (i->k, j->k), "ISP" (k->i, k->j). transitive and intransitive count two-paths i->j->k closed or not by i->k, as statnet computes them. edgecov(x) and dyadcov(x) are a value for each pair of nodes, given as qapRegression takes a relation (an edge field, another graph's name, a matrix), or edgecov(graph, field) for an edge field of another graph. sender and receiver give each node (but the first) its own out-tie and in-tie effect, so "edges + sender + receiver + mutual" is Holland & Leinhardt's p1 model (directed networks, up to 200 nodes). offset(term) fixes a term's coefficient at its value in offsetCoef, e.g. "offset(edges) + triangle". gwesp(0.5) and the other gw terms hold the decay fixed; gwesp(0.5, fixed=false) or gwesp() estimate it too (coefficients gwesp and gwesp.decay, a curved model; 0.5 is then the starting value; cutoff= caps the counts, 30 by default). triangles is triangle
- `estimate`: "MPLE" (pseudo-likelihood, fast; the exact MLE when no term depends on other ties) or "MLE" (by MCMC); default: "MLE" when a term depends on other ties, else "MPLE"
- `samples`: how many simulated networks each MCMC step uses
- `interval`: how many tie toggles between simulated networks (default: from the number of node pairs)
- `burnin`: how many toggles before the first simulated network (default: from the number of node pairs)
- `seed`: random seed for the MCMC
- `bipartite`: for a two-mode network, the node field saying which side each node is on (its first value is statnet's first mode, as in twoModeStats); only ties between the sides vary
- `constraints`: which networks the model ranges over, as statnet's constraints joined by +: "edges" (the tie count is fixed), "degrees" (every degree is fixed), "bd(maxout=3)" (degrees bounded: maxout, maxin, minout, minin; undirected networks use the out ones), "blockdiag(dept)" (only ties within a group vary), "blocks(dept, levels2=[[a, b]])" (ties between those values stay as observed), "fixallbut(x)" (only the dyads of relation x vary), "Dyads(fix=nodematch(dept))" or "Dyads(vary=...)" (dyad-independent terms say which dyads vary), "egocentric(field)" (dyads of nodes where field is true stay as observed), "observed" (missing dyads stay empty). Statistics a constraint holds constant get 0, as in statnet
- `offsetCoef`: the coefficients of the offset(...) terms, in order: a number or a list; -inf forbids the statistic (no network has more than the least possible), inf forces it
- `missing`: the ties nobody observed (statnet's NA edges): an edge field, whose edges with the value true or no value mark their pair of nodes unobserved (they aren't ties), or nodes whose ties are unknown (directed: the ties they send). The MPLE leaves those dyads out and the MLE samples them (Handcock & Gile 2010)
- `init`: where the MCMC starts: "MPLE" (default), "CD" (contrastive divergence), or the starting coefficients (a list in the fit's order, or {"edges": -2})
- `target`: fit to these statistics instead of the network's: one per statistic (a list) or {"edges": 40}
- `maxit`: the most MCMC iterations; if they don't converge from the MPLE, the fit tries again with Hummel, Hunter & Handcock's (2012) stepping
- `verbose`: true prints a line per MCMC iteration
- `loglik`: false skips the log-likelihood (AIC, BIC) of a fit by MCMC, which takes 16 more samples (bridge sampling)
- `response`: an edge field of counts: fits a valued ERGM (Krivitsky 2012) to its values (no edge: 0) by MCMC, with the valued terms sum, nonzero (edges is nonzero), atleast(k), atmost(k), greaterthan(k), equalto(k, tolerance=0), ininterval(lower, upper, open=[true, true]), CMP, mutual(form="min") (also "nabsdiff", "product", "geometric"), transitiveweights(twopath, combine, affect) and cyclicalweights (twopath "min" or "geomean", combine "max" or "sum", affect "min" or "geomean"), nodecovar, nodeocovar, nodeicovar (center=true, transform="sqrt"), B(terms) for binary terms of the network of nonzero values, and nodematch, nodemix, nodefactor, nodeifactor, nodeofactor, nodecov, nodeicov, nodeocov, absdiff, absdiffcat, edgecov, sender, receiver with form="sum" (the values, default) or form="nonzero". Constraints that fix dyads work; missing=, target= and the edges, degrees and bd constraints don't yet
- `reference`: a valued model's reference measure, the distribution of a dyad's value when every coefficient is 0: "Poisson" (default), "Binomial(3)" (3 trials), "Geometric" or "DiscUnif(0, 3)"

Example: ergm("edges + nodematch(dept) + gwesp(0.5)", constraints="bd(maxout=5)")

### `ergmDiagnostics(fit, chart=True, top=8)`

Checks the MCMC behind an ERGM fit, as statnet's mcmc.diagnostics:
for each statistic of the last iteration's sample of networks, its
observed value, the sample mean and spread, the lag-1
autocorrelation and the effective sample size (how many independent
networks the correlated sample is worth). A good fit's sample
centres on the observed values; a trace that drifts or a small
effective size asks for more interval= or burnin=. Draws a trace
and a density chart per statistic. Returns the table.

**Arguments**

- `fit`: the result of ergm(...) or tergm(...) fitted by MCMC
- `chart`: false skips the charts
- `top`: the most statistics to chart (the table has all)

Example: ergmDiagnostics(fit)

### `ergmGOF(fit, samples=50, seed=0, coef=None, chart=False)`

Checks an ERGM fit (Hunter, Goodreau & Handcock 2008): it simulates
networks from the fitted model (within its constraints) and compares
them with the observed one: first on the model's own statistics
("model edges", ...), which a converged fit reproduces on average, then
on the degree distribution, edgewise shared partners (ESP) and geodesic
distances, statistics the model wasn't fitted to (for a valued fit,
of the network of nonzero values). Each row gives the
observed count, the simulated mean and middle 95%, and a p-value: small
p (and observed outside the range) marks where the model misses.
For a tergm fit it draws each observed transition again from the wave
before it and compares the model's statistics, a row per transition
("<state> Form~edges"). Returns the table.

**Arguments**

- `fit`: the result of ergm(...) or tergm(...), or a model formula with coef=
- `samples`: how many networks to simulate
- `seed`: random seed for the simulation
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"edges": -2, ...})
- `chart`: true also draws statnet's GOF plot: a panel per kind of statistic, the simulated values as boxes and the observed ones as a black line through them

Example: ergmGOF(fit, chart=true)

### `ergmStats(formula, states=None, response=None, bipartite=None)`

The observed statistics of a model formula, without fitting it (as
statnet's summary(net ~ terms)): for the graph, or for each saved
state. Returns {statistic: value}, or a table with a row per state.

**Arguments**

- `formula`: the terms, as in ergm
- `states`: saved states' names (saveState): a row for each
- `response`: an edge field of counts: the statistics of valued terms (as ergm's response=)
- `bipartite`: for two-mode terms, the node field saying which side each node is on (as in ergm)

Example: ergmStats(edges + triangle + nodematch(club))

### `estimateGraphon(k=None, show=True)`

Estimates the graphon behind the graph by a simplified sort-and-smooth
(Chan & Airoldi 2014): the nodes are put in order of degree (lowest
first), the ordered adjacency matrix is cut into k x k equal blocks, and
each block's density estimates W there. That works when nodes with
different u have different expected degrees (W's row averages differ),
the method's assumption. Returns the k x k matrix and stores each node's
block in the node field `graphon_block`. As Crane (2018, chapter 6)
stresses, graphon models imply dense graphs (a positive share of all
pairs tied), which real large networks rarely are: use it for dense
networks or for teaching. Edge direction, weights and repeats are
ignored.

**Arguments**

- `k`: number of blocks per side (default: sqrt(n)/2, at least 2)
- `show`: true (default) draws the estimate as a matrix chart

### `exclusivity(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

Finds single points of failure among the agents of a
meta-network (see metaNetwork), as node fields:

```
knowledge_exclusivity, resource_exclusivity, task_exclusivity
    sum over its items of exp(1 - how many agents have that item):
    1 for each item only it has, less the more others share it
knowledge_access, resource_access   1 if it alone has some item and
    has a single contact, and for that contact (the access index)
```

Prints the top agents and returns the knowledge_exclusivity field.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie
- `count`: how many agents to print

### `execfile(filename)`

Run a Gython script file in the current namespace. A GUESS extension
file is offered for installation instead.

**Arguments**

- `filename`: path of the script to run

### `expandLayers(field, order=None, directed=False, name='layers')`

Turns a multiplex network (one set of nodes, several kinds of edge, told
apart by an edge field) into a multilayer one in a new graph tab: a copy
of every node in each layer it has edges in, the layer's edges between
the copies, and "interlayer" edges joining each node's copies in
consecutive layers. Copies keep the node's position and get `layer` and
`original`; run isometricLayout(layer) to stack the layers. use(name)
goes back to the original (the message names it).

**Arguments**

- `field`: the edge field whose values are the layers
- `order`: a list of the layer values, in order (default: sorted); edges with other values are left out
- `directed`: true points the interlayer edges forward, as for time: a temporal network where nothing travels back in time
- `name`: the new graph's name (default "layers")

Example: expandLayers(kind)

### `exportCluster(nodes, filename='cluster.cls')`

Writes a Pajek cluster (.cls): the vertex numbers of some nodes, in the
vertex order exportPajek uses. readCluster reads it back. Offered as a
download.

**Arguments**

- `nodes`: the nodes: a set, a list, or a true/false node field (its true nodes)
- `filename`: the name to save under (default "cluster.cls")

Example: exportCluster(degree > 3)

### `exportCSV(filename='edges.csv', table='edges')`

Write the edge table (Source, Target, Type, Weight, Label and edge
fields) or the node table as CSV. Offered as a download.

**Arguments**

- `filename`: file to write
- `table`: "edges" or "nodes"

Example: exportCSV("nodes.csv", "nodes")

### `exportDL(filename='graph.dl')`

Writes the graph as UCINET DL (an edge list with weights). UCINET ties
are directed, so an undirected edge is written both ways. Offered as a
download.

**Arguments**

- `filename`: the name to save under (default "graph.dl")

### `exportDOT(filename='graph.dot', clusters='cluster', layout=True)`

Write the graph for Graphviz: positions (fixed nodes pinned with !),
sizes, shapes, colors, labels, hidden elements and every user field.
makeFromDOT reads it back. Offered as a download.

**Arguments**

- `filename`: file to write
- `clusters`: name of the node field that groups nodes into cluster subgraphs, e.g. "louvain_class"
- `layout`: false leaves positions out so Graphviz lays the graph out itself

Example: exportDOT("graph.dot", clusters="louvain_class")

### `exportExcel(filename='graph.xlsx')`

Writes an Excel workbook with an Edges sheet (Source, Target, Type,
Weight, Label, edge fields) and a Nodes sheet (Id, Label, node fields),
as exportCSV writes them; makeFromExcel reads it back. Offered as a
download.

**Arguments**

- `filename`: the name to save under (default "graph.xlsx")

### `exportGDF(filename)`

Write the graph to a GDF file (offered as a download in the browser).

**Arguments**

- `filename`: file to write

### `exportGEXF(filename='graph.gexf')`

Write the graph as GEXF 1.3 for Gephi (offered as a download).

**Arguments**

- `filename`: file to write

### `exportGML(filename)`

Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
it): fields, positions, colors and sizes. Offered as a download.

**Arguments**

- `filename`: file to write

### `exportGraphML(filename)`

Write the graph as GraphML (offered as a download in the browser).

**Arguments**

- `filename`: file to write

### `exportMermaid(filename='graph.mmd', direction='LR', clusters='cluster')`

Write the graph as a Mermaid flowchart, to paste into Markdown
(GitHub, GitLab, Notion, Obsidian) or the Mermaid live editor: node
labels and shapes, directed (-->) and undirected (---) links with
labels, dotted and thick lines, and colors as classDef classes.
Mermaid lays the chart out itself, so positions are not kept. Hidden
elements are left out. Offered as a download.

**Arguments**

- `filename`: file to write
- `direction`: flow direction: "TB", "BT", "LR" or "RL"
- `clusters`: name of the node field that groups nodes into subgraphs

Example: exportMermaid("graph.mmd")

### `exportNNF(filename='graph.nnf', network='graph')`

Writes the graph as Cytoscape's nested network format: each edge in its
network with its interaction. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.nnf")
- `network`: the network name for unconnected nodes and for edges with no `network` field value (default "graph")

### `exportPajek(filename=None, partitions=None, vectors=None)`

Write the graph for Pajek: vertices with labels and positions,
directed edges as *Arcs and undirected ones as *Edges with their
weights (and time ranges). Offered as a download.

**Arguments**

- `filename`: file to write (default: graph.net, or graph.paj when partitions or vectors are given); a name ending in .zip writes a zip of Pajek files (as exportPajekZip)
- `partitions`: node fields (one, or a list) to write as Pajek partitions; giving any makes a Pajek project (.paj). A text field is numbered 1, 2, ... in sorted order
- `vectors`: number node fields (one, or a list) to write as Pajek vectors in the project

Example: exportPajek("graph.net")
Example: exportPajek("g.paj", partitions=[cluster], vectors=pagerank)

### `exportPajekZip(filename='graph.zip', partitions=None, vectors=None, clusters=None, permutations=None)`

Writes a zip of Pajek files: the network (graph.net), a project with
everything in it (graph.paj, which Pajek opens in one go), and a file
per node field. By default every field is written: a partition (.clu)
for whole numbers and for text that groups nodes (fewer distinct values
than half the nodes), a vector (.vec) for decimals, a cluster (.cls) for
true/false fields. Giving any of the field arguments writes just those
instead. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.zip")
- `partitions`: node field(s) to write as partitions (.clu)
- `vectors`: node field(s) to write as vectors (.vec)
- `clusters`: true/false node field(s) to write as clusters (.cls)
- `permutations`: node field(s) to write as permutations (.per)

Example: exportPajekZip("g.zip", partitions=[dept], vectors=pagerank)

### `exportPartition(field, filename=None)`

Write a node field as a Pajek partition, in the vertex order
exportPajek uses. A text field is numbered 1, 2, ... in sorted order;
no value is 0. Offered as a download.

**Arguments**

- `field`: the node field to write (a field or its name)
- `filename`: file to write (default: the field's name + .clu)

Example: exportPartition(cluster)

### `exportPermutation(field, filename=None)`

Writes a Pajek permutation: each vertex's place, 1 to n, when the nodes
are sorted by a field (smallest first), in the vertex order exportPajek
uses. readPermutation reads it back. Offered as a download.

**Arguments**

- `field`: the node field to sort by
- `filename`: the name to save under (default: the field's name plus ".per", e.g. degree.per)

Example: exportPermutation(degree)

### `exportProject(filename='project.zip', files=None, script=None)`

Save a project (openProject reopens it): a zip of data files and
scripts with __init__.gy as the main script. Files given by a full
path are stored by their name alone, and the script is changed to
match. Offered as a download.

**Arguments**

- `filename`: the .zip file to write
- `files`: the files to include (data, other scripts), a list or one name (default: the files the open graphs were loaded from)
- `script`: the main script, as source text or the name of a file (default: every command run this session, as saveHistory writes them)

Example: exportProject("study.zip", files=["edges.csv", "helpers.py"])

### `exportRDF(filename='graph.nt')`

Writes the graph as RDF N-Triples (also valid Turtle): each node is a
resource (its `uri` field, or urn:guess:node:<name>) with an rdfs:label
and its fields as typed values; each edge a triple whose property is the
edge's `predicate` (or its label). Edge fields aren't written.
makeFromRDF reads it back. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.nt"; "graph.ttl" works too)

### `exportSIF(filename='graph.sif')`

Writes the graph as Cytoscape's SIF: one line per edge (source,
interaction, target; the interaction from the edge field `interaction`,
`relation` or `predicate`, or the label) and each unconnected node on
its own. Names only: no fields or positions. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.sif")

### `exportTGF(filename='graph.tgf')`

Writes the graph as Trivial Graph Format (yEd): node names and labels,
then edges with their labels. makeFromTGF reads it back (as directed
edges). Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.tgf")

### `exportTikZ(filename='graph.tex', width=8)`

Write the graph as a TikZ picture for LaTeX, from the node and
edge fields: positions, sizes, shapes,
colors, visible labels, line styles, arrows and arcs (hidden elements are
left out). Include it with `\input{fig.tex}` after `\usepackage{tikz}` and
`\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
Screen-only effects (bundled edges, hulls) and annotations (drawText and other
drawings, legends) are not drawn; use the SVG export for those.
Offered as a download.

**Arguments**

- `filename`: file to write
- `width`: width of the picture in cm

Example: exportTikZ("fig.tex")

### `exportTLP(filename='graph.tlp')`

Writes the graph as a Tulip TLP file: labels, positions, colors, sizes
and every user field as properties. Tulip edges are directed, so an
undirected edge is written both ways. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.tlp")

### `exportVector(field, filename=None)`

Write a number node field as a Pajek vector, in the vertex order
exportPajek uses. Offered as a download.

**Arguments**

- `field`: the number node field to write (a field or its name)
- `filename`: file to write (default: the field's name + .vec)

Example: exportVector(pagerank)

### `exportVNA(filename='graph.vna')`

Writes the graph as NetDraw VNA: node fields, positions, colors, sizes,
labels and hidden nodes, and ties with their weight and text fields
(number edge fields are left out: VNA reads a tie's only number as its
weight). Ties are directed, so an undirected edge is written both ways.
Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.vna")

### `exportXGMML(filename='graph.xgmml')`

Writes the graph as XGMML (Cytoscape): names, labels, every user field,
positions, sizes, shapes, colors and edge widths. makeFromXGMML reads it
back. Offered as a download.

**Arguments**

- `filename`: the name to save under (default "graph.xgmml"); its stem also becomes the graph's title

### `extensions()`

extensions() lists the installed extensions: name, version, whether
it's on, its commands, with links to turn each off or on and to remove
it. It returns a list of extensions with .name, .version, .enabled,
.loaded, .commands, .description and .error (why it didn't load).

### `extinctions(orders=('random', 'degree'), trials=10, seed=0, show=True)`

Simulate species loss in a food web: species are
removed one at a time ("primary" extinctions) and any species left
with nothing to eat dies out too ("secondary" extinctions; species
that eat nothing in the web, the basal ones, never starve). Plots the
share of species surviving against the share removed, and prints R50,
the share of primary removals that brings total losses to half the
species (higher = more robust). The graph isn't changed. Returns
{order: [(removed, surviving)...]}.

**Arguments**

- `orders`: the removal orders to compare (one, or a list): "random", "degree" (most connected first), "least" (least connected first), "basal" (producers first) or a node field (highest first)
- `trials`: how many random orders to average over for "random"
- `seed`: random seed for the "random" order
- `show`: false skips the plot and the printed R50 values

### `financialContagion(model='egj', exposure='weight', value=None, shock=None, threshold=0.9, integration=None, failureCost=0.5, name='failed_wave', show=True)`

Follows a cascade of failures through a network of financial claims.
An edge u -> v with weight w means u holds a claim of w on v: v owes u
w, or u owns that much of v (an undirected edge is a claim each way).
The shock lowers some nodes' value; the nodes it pushes over the edge
fail in wave 0, their losses hit the nodes with claims on them, and so
on until no more fail. The wave each node failed in is stored in a node
field (-1 for none). Returns a result with .failed (the nodes failing in
each wave) and the model's numbers.

```
financialContagion("egj", value=gdp, shock={greece: 303}, integration=0.33, threshold=0.93)
financialContagion("eisenberg-noe", value=cash, shock=[bank1])
financialContagion("debtrank", value=equity, shock=[bank1])
```

**Arguments**

- `model`: which model, one of:

  ```
  "egj"            Elliott, Golub & Jackson (2014): the
                   weights are the shares C[u, v] of v
                   held by u (or, with integration, are
                   scaled into them); each node's value
                   is v = A (p - failure costs), A =
                   diag(1 - shares of it held by others)
                   (I - C)^-1, p the value field after
                   the shock. A node fails when v drops
                   below threshold x its value before
                   the shock, and then loses
                   failureCost x that threshold value
                   (the paper's example: half). Result:
                   .after, .before, .thresholds
  "eisenberg-noe"  Eisenberg & Noe (2001): the weights
                   are debts, value the outside assets;
                   each node pays what it owes, or all
                   it has if that is less, by the
                   fictitious default algorithm (waves
                   are its rounds). Stores the share of
                   its debts each node pays in the
                   field paid. Result: .paid, .shortfall
  "debtrank"       Battiston et al. (2012): value is
                   equity; a claim of w on a distressed
                   node costs w / equity of the
                   holder's distress per unit of the
                   debtor's (at most 1). Each node
                   passes its distress on once. Failing
                   is distress 1; distress is stored in
                   the field distress. Result:
                   .debtRank (the share of total equity
                   lost beyond the initial shock),
                   .distress
  ```

  Default: egj
- `exposure`: the edge field of claim sizes (default weight; each edge 1 if the graph has no such field)
- `value`: the node field of each node's own assets (egj: e.g. GDP; eisenberg-noe: outside assets; debtrank: equity); default 1 for every node
- `shock`: {node: new value}, or a node or list of nodes whose value drops to 0
- `threshold`: egj: the share of its pre-shock value below which a node fails (default 0.9)
- `integration`: egj: c, the share of each node held by the others: the exposures into each node are scaled to add up to c (the rest held by outsiders). Default: the weights are the shares themselves
- `failureCost`: egj: the loss when a node fails, as a share of its threshold value (default 0.5)
- `name`: the node field for the wave each node failed in
- `show`: true prints each wave

### `findCycles(maxLength=5, among=None, limit=1000)`

Finds directed cycles (A -> B -> ... -> A), e.g. money sent round a
ring of accounts back to where it started. Each cycle is a set of its
nodes and edges, shortest first. Undirected edges count both ways.

**Arguments**

- `maxLength`: the most nodes a cycle can have
- `among`: only cycles through these nodes (default: all nodes)
- `limit`: the most cycles to return

Example: findCycles(maxLength=5)

### `findDuplicates(field=None, threshold=0.85, among=None, count=50, show=True)`

Lists pairs of nodes whose values of a text field look like the same
entity: compared after normalizing (case, accents, punctuation, word
order, company suffixes and titles like Ltd, Inc, Mr), scored 0..1 by
string similarity, best first. Returns them all as (node, node, score)
for review and mergeNodes; it never merges anything itself.

**Arguments**

- `field`: the text field to compare (default: label)
- `threshold`: the lowest similarity, 0 to 1, that counts as a pair
- `among`: only these nodes are compared, e.g. one kind of entity (default: all nodes)
- `count`: how many pairs to print
- `show`: false prints nothing

Example: findDuplicates(name)

### `findEdges(seq)`

The edges among the members of a (possibly mixed) set.

**Arguments**

- `seq`: a set or list that may hold nodes, edges and other values

### `findMotifs(kind='fan', smallest=3, show=True)`

Finds NodeXL-style motifs, the small repeated shapes that clutter big
drawings. Returns the groups (members only); collapseMotifs(kind)
replaces each with one meta-node.

**Arguments**

- `kind`: "fan" (several leaves, nodes with one neighbor, on the same node), "connector" (several nodes linked to exactly the same 2-4 others and nothing else, e.g. people who all know the same two) or "clique" (groups where everyone is linked to everyone; each node in at most one, largest first)
- `smallest`: the fewest members a motif can have
- `show`: false skips the summary line

Example: findMotifs("fan")

### `findNodes(seq)`

The nodes among the members of a (possibly mixed) set.

**Arguments**

- `seq`: a set or list that may hold nodes, edges and other values

### `fitDistribution(field='degree', xmin=None)`

Fits a power law, a lognormal and an exponential to some values from xmin
up, by maximum likelihood, and compares each pair by Vuong's
log-likelihood ratio test, as Clauset, Shalizi & Newman (2009)
recommend: R > 0 favors the first, and p says whether the difference
could be chance (p > 0.1: the data can't tell them apart). Whole numbers
are fitted as continuous values from xmin - 1/2 (their approximation).
Returns {"xmin", "n", "powerlaw": {"alpha", "loglik"}, "lognormal":
{"mu", "sigma", "loglik"}, "exponential": {"rate", "loglik"}, "compare":
[{"pair", "R", "p", "favors"}, ...]}.

```
fitDistribution(degree)
fitDistribution(strength, xmin=2)
```

**Arguments**

- `field`: a numeric node field, or a list of numbers (default degree)
- `xmin`: the smallest value fitted (default: chosen as fitPowerLaw does)

### `fitEpidemic(cases=None, model='SIR', population=None, kind='incidence', show=True, seed=0)`

Fits a compartmental epidemic model to an outbreak's curve by least
squares, assuming a well-mixed population (everyone equally likely to
meet everyone: compare with spread() and outbreaks() on the contact
network, where clusters and hubs bend the curve). The fit starts at the
first case, with I0 (fitted) infected. Returns the parameters and R0
= beta / gamma (.beta .gamma .sigma .R0 .I0 .N .rmse .fitted). Note the rates are per day of a continuous model, not
spread()'s chances per contact per step. A few seconds for a few hundred
days (SNAP's sir.cpp).

**Arguments**

- `cases`: the outbreak, one of:

  ```
  [3, 5, 9, ...]  counts per day (day 0 first)
  {day: count}    missing days count 0
  a node field    onset days, counted per day (e.g. onset,
                  or infected_at after spread(); negative
                  = never)
  ```

  Default: infected_at from the last spread()
- `model`: "SIR" (default; beta = transmission rate, gamma = recovery rate per day) or "SEIR" (+ sigma = 1 / mean latent period; cases counted when infected)
- `population`: N (default: the number of nodes for a node field; for counts, estimated too, poorly determined until the curve has turned)
- `kind`: "incidence" (default): the cases are new cases per day; "prevalence": the number currently infected each day
- `show`: true (default) prints the parameters and plots observed vs fitted
- `seed`: seed for the fit's random starting points (default 0)

### `fitHollywood(edges=None)`

Estimates the Hollywood model's alpha and theta by maximum likelihood
(Crane 2018, eq. 9.13), treating the graph's edges as a sequence of
interactions: every edge counts once, parallel edges included, a
self-loop adds 2 to its node's degree, and only nodes with an edge
count. The likelihood depends only on the number of nodes, of edges and
of nodes of each degree. Returns a result with alpha, theta, loglik,
vertices, edges and exponent (1 + alpha, the implied power-law degree
exponent); fit.predictNew(m) gives the expected number of new nodes in
the next m edges.

**Arguments**

- `edges`: fit only these edges (default: all edges)

Example: fitHollywood(arrival <= 100)

### `fitHybridGrowth(degree=None, show=True)`

Estimates how a network grew in Jackson & Rogers's model
(makeHybridGrowth): r, the ratio of links made at random to links made
through neighbours, from the in-degree distribution, by their method.
The model's distribution is F(d) = 1 - ((d0 + r m)/(d + r m))^(1 + r),
m the mean degree and d0 the smallest; for each trial r, 1 - F(d) is
compared with the data's share of nodes with in-degree at least d (on
a log scale), and the r with the least squared error is kept (the
paper solves for r by regression, which can also settle on a spurious
r near 0). Returns {"r", "randomShare" (r / (1 + r)), "R2", "m",
"d0"}. The formula is a mean-field approximation, so the estimate is
rough: on simulated networks of 3000 nodes it ranks the shares
correctly, reads a true share of 0 as about 0.1, 0.3 as 0.25, 0.5 as
0.4, 0.8 as 0.75 and 1 as 0.95.

```
fitHybridGrowth()
fitHybridGrowth(indegree, show=false)
```

**Arguments**

- `degree`: the degrees: a node field or a list of numbers (default the in-degree, or the degree of an undirected graph)
- `show`: true charts the data's and the fit's share of nodes with in-degree at least d

### `fitNodesToLabels(seq=None, padding=4)`

Put each node's label inside it (labelpos = "inside") and resize the
node to fit the label, as in a flowchart or a Graphviz drawing. Labels
with line breaks (`\n`) make taller nodes.

**Arguments**

- `seq`: the nodes to fit (default: all nodes)
- `padding`: the space around the text

Example: fitNodesToLabels(dept == 'dept3')

### `fitPowerLaw(field='degree', kmin=None, shift=0)`

Fit a power law p(k) ~ k^-alpha to some values from kmin up, by
maximum likelihood (Newman, Networks, eq. 10.9, with the -1/2
correction for whole numbers), not by drawing a line through a log-log
plot. Returns {"alpha", "sigma" (its standard error), "kmin", "n"
(values in the tail), "ks"}. plotFrequency(degree, cumulative=true,
log=true, fit=true) draws the fit.

**Arguments**

- `field`: a numeric node field, or a list of numbers
- `kmin`: the smallest value in the tail that is fitted (default: the value that makes the fitted distribution closest to the data, the smallest Kolmogorov-Smirnov distance; Clauset, Shalizi and Newman 2009)
- `shift`: a: fit a power law in k + a rather than k, as Price's model gives (p_k ~ (k + a)^-alpha); kmin and the returned kmin stay in units of k

Example: fitPowerLaw(degree)

### `floatRange(a, b, inc)`

Like range() but for floats: a list from a up to (not including) b.

**Arguments**

- `a`: the first value
- `b`: the end (not included)
- `inc`: the step between values

### `flowCentrality(chain, outcome=None, success=True, name='flow')`

Stores each node's share of the chains (edges grouped by an edge field,
e.g. possession) it takes part in as passer or receiver (Duch, Waitzman &
Amaral 2010), and returns the field.

```
flowCentrality(possession)
flowCentrality(possession, outcome=shot)              # chains ending in a shot
flowCentrality(possession, outcome=result, success=["goal", "saved"])
```

**Arguments**

- `chain`: edge field whose values group edges into chains
- `outcome`: edge field: count only the chains in which some edge's outcome matches success (default: all chains)
- `success`: the outcome that counts: true means any true-ish value, a list any of its values, anything else that value
- `name`: node field to store the result in

### `focusLayout(node, group=None, shrink=10, length=50)`

Puts a node in the center and every other node on a ring at its distance
(in hops) from it, arranging each ring by stress so the whole graph stays
readable, not just a spanning tree (Brandes & Pich 2011, graphlayouts'
layout_with_focus). The rings are spread further when needed so every
ring has room for its nodes. Nodes not connected to the focus stay where
they are.

**Arguments**

- `node`: the node at the center
- `group`: a node field: each group keeps its own angular sector (default: no sectors)
- `shrink`: degrees of gap between sectors (default 10)
- `length`: the least pixels per hop (default 50)

Example: focusLayout(v1)

### `forbidLayout(margin=5)`

forbidLayout() removes node overlaps while keeping the layout's shape
(FORBID, Giovannangeli et al. 2022): it finds the smallest enlargement of
the layout from which a stress minimization can separate the nodes,
moving overlapping pairs just apart and keeping the distances of the
others. Nodes are treated as discs; fixed nodes stay put. Compared with
noverlapLayout(), neighborhoods and relative positions change less.

**Arguments**

- `margin`: the gap left between nodes that overlapped

### `generalizedCore(method='degree', mode='all', weight='weight', name='gcore')`

Gives each node its generalized core number (Batagelj and Zaversnik
2002): the largest t such that the node is in a group where every
member scores at least t on the group's internal ties.
showOnly(gcore >= t) shows the t-core. coreness is the undirected
degree version.

**Arguments**

- `method`: "degree" (the usual k-core), "sum" (sum of the weights of ties inside: a weighted core) or "max" (strongest tie inside)
- `mode`: which ties count, for directed networks: "all", "in" or "out"
- `weight`: the edge field for "sum" and "max"
- `name`: the node field for the core number

### `geoDistance(name='km', lat=None, lon=None)`

Store each edge's great-circle length in kilometres, from its ends'
latitude and longitude. Use it as a cost: shortestPath(source, target,
weight=km) is the shortest route by distance. Returns the field.

**Arguments**

- `name`: name of the edge field to write
- `lat`: node field holding latitude (default: found by name, as geoLayout does)
- `lon`: node field holding longitude (default: found by name)

### `geoLayout(lat=None, lon=None, projection='mercator', map='auto', width=1000, land=None, borders=None, parallels=(29.5, 45.5), center=(-96.0, 37.5))`

Place nodes by their latitude and longitude and draw a map
underneath. Nodes without coordinates are set in a row below.
Outlines: Natural Earth 1:110m, public domain.

**Arguments**

- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)
- `projection`: "mercator" (shapes kept, high latitudes enlarged), "equirectangular" (longitude and latitude as x and y) or "albers" (equal-area conic, set by parallels and center)
- `map`: "world" (land outlines), "usa" (the states), None for no map, or "auto" (usa when every node is in the US, else world)
- `width`: how many units across the layout fits the nodes into
- `land`: the map's land color (default: light or dark gray to suit the theme)
- `borders`: the map's border color (default: to suit the theme)
- `parallels`: the two standard parallels for "albers" (default suits the lower 48 US states)
- `center`: (longitude, latitude) of the center for "albers"

Example: geoLayout(lat, lon)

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

Compares this graph with another open graph by graphlet degree
distribution agreement (Przulj 2007): for each of the 15 orbits, how
alike the two distributions of "how many nodes touch the orbit k times"
are (1 = identical, 0 = nothing in common), then their arithmetic and
geometric means. Networks of the same kind (two protein networks, say)
agree more than a network and a random graph of the same size. An orbit
no node touches in either graph counts as agreeing fully. Returns
{"arithmetic", "geometric", "orbits": the 15 agreements}.

**Arguments**

- `other`: the other graph's name (see graphNames())

Example: graphletAgreement("main")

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

Finds the nodes whose graphlet orbit counts (their graphlet degree
signature) are most like the given node's, by Milenkovic and Przulj's
(2008) signature similarity: 1 means the same counts in every orbit;
orbits that other orbits don't already imply weigh more, and counts are
compared on a log scale so hubs aren't all alike. Stores gdv_similarity
on every node and returns the most similar (not the node itself). Nodes
in the same position in the wiring tend to score high even when far
apart.

**Arguments**

- `node`: the node to compare with
- `count`: how many similar nodes to return (default 10)

Example: graphletSimilar(v1, count=5)

### `graphTests()`

graphTests() prints every test (simple, connected, acyclic, tree,
biconnected, triconnected, planar, outerplanar) as one yes/no table, with
the counts behind them; point at a count to see those nodes or edges.

### `greedyRoute(source=None, target=None, pairs=200, by=None, seed=0, show=True)`

Passes a message as in Kleinberg's decentralised search (2000): each
holder hands it to the neighbour closest to the target, judging
closeness only by where the nodes are, not by the network's paths. It
stops at the target, or fails when no neighbour is closer than the
holder (a dead end). Directed edges are followed forward. Closeness is
lattice distance (Manhattan, on the grid fields gx and gy that
makeKleinbergRandom stores) when the graph has them, otherwise straight
distance between the nodes' positions. With source and target it
returns the path (nodes and edges, empty if it failed); without, it
routes `pairs` random pairs and returns {"pairs", "delivered" (share),
"meanSteps", "medianSteps", "meanShortest", "stretch"}, the step counts
of delivered messages and the shortest-path lengths of the same pairs.

```
makeKleinbergRandom(30, 2)
greedyRoute()
greedyRoute(nd0, nd899).color = red
```

**Arguments**

- `source`: the node the message starts at (with target)
- `target`: the node it is meant for
- `pairs`: how many random pairs to route when no source is given
- `by`: node fields of coordinates, e.g. ["gx", "gy"], compared by Manhattan distance (default: gx and gy if present, else positions)
- `seed`: random seed for the pairs
- `show`: true prints the outcome

### `groupAndSortBy(*d)`

Like groupBy, with the groups ordered by value.

### `groupBy(*d)`

groupBy(field) or groupBy(seq, field): groups of elements sharing a value.

### `groupEdges(by=None, count='count', **combine)`

Turns the parallel edges between each pair of nodes (same direction)
into one edge. Other fields are combined as you say, field="how":
amount="sum", date="min" (earliest), "mean", "max", "first", "last",
"mode" (most common), "unique" (the different values as text, e.g.
"wire, cash"). weight is summed unless you say otherwise; any other
field keeps the first edge's value. Self-loops are grouped too. One
undo step: undo() brings the separate edges back. Returns the number
of edges removed.

**Arguments**

- `by`: an edge field, or a list of them: keeps one edge per pair and value (default: one edge per pair)
- `count`: the edge field that says how many edges each stands for (grouping again adds them up); None leaves it out

Example: groupEdges(by=kind, amount="sum")

### `groupRepresentation(name, draw, prepare=None, legend=None, size=None, fill=True, shape=None)`

Adds a way to draw collapsed groups, for showGroupsAs(name, ...).

**Arguments**

- `name`: the representation's name, as given to showGroupsAs
- `draw`: a function draw(group, **options) that returns marks made with Glyph.wedge, Glyph.rect, Glyph.line and Glyph.dot, in the node's box (0 to 1 across and down); group.members, group.edges (the links among them) and group.count(field) describe the group. Its docstring's first line is what groupRepresentations() shows
- `prepare`: a function prepare(groups, **options) that returns the options to draw every group with (default: the options as given)
- `legend`: a function legend(**options) that returns the legend's [(label, color), ...] (default: no legend)
- `size`: a function size(n) that returns the node's side for n members (default: GUESS's usual group size)
- `fill`: false draws on the canvas color instead of the node's
- `shape`: a node style for the group node (2 is a circle; default: 3)

Example: groupRepresentation("bars", draw)

### `groupRepresentations()`

The ways collapsed groups can be drawn (showGroupsAs).

### `groupStats(field, count=12, show=True)`

Profiles each group of nodes sharing a value of a field: size, internal edges, density (the share of its
node pairs that are linked; parallel edges count once), boundary edges (to the rest), conductance (boundary
/ all edges touching the group: low = well separated), and the
group's most connected member. Returns a row per group, largest first;
a dense, isolated group of entities that should be unrelated is a
classic red flag.

**Arguments**

- `field`: the node field whose values define the groups
- `count`: how many of the largest groups to print
- `show`: false prints nothing

Example: groupStats(louvain_class)

### `harden(swaps=1000, seed=0, show=True)`

Rewires the network to survive attacks on its hubs better, keeping every
node's degree (Schneider et al. 2011): it picks two edges a-b and c-d at
random, tries a-d and c-b instead, and keeps the swap if the robustness R
against a degree attack goes up. The result tends toward an "onion": hubs
linked to each other, rings of lower degree around them. Returns
{"before", "after", "accepted"}. Changes the graph's edges (undo() takes
it back); swapped edges lose their field values. Direction is ignored.

**Arguments**

- `swaps`: how many swaps to try (default 1000)
- `seed`: random seed
- `show`: true prints R before and after

### `harmonicScores(positive, negative, weight='weight', name='hscore')`

Learns from a few labeled nodes (Zhu, Ghahramani and Lafferty
2003): the positive nodes are held at 1, the negative ones at 0, and
every other node gets the weighted average of its neighbors. A node's
score is the chance that a random walk from it reaches a positive node
before a negative one, so it says how far each node leans to each
side; e.g. seed words "good" and "bad" in a word network give every
other word a sentiment. Directions are ignored. Nodes in parts of the
graph with no seed get no score (None). Returns the field.

**Arguments**

- `positive`: the seed node or nodes held at 1 (a node, list or set)
- `negative`: the seed node or nodes held at 0; none may also be positive
- `weight`: edge field used as the edge weights; edges with weight 0 or less are left out (None: every edge counts 1)
- `name`: node field the scores are stored in

### `help(obj=None, console=False)`

Open the help browser (searchable commands and examples; also F1 or
Cmd/Ctrl+K for the command palette). Outside the app (a Python
kernel), the documentation is printed.

**Arguments**

- `obj`: a command (its documentation is shown) or a field (its type and default are printed); default: open the help browser
- `console`: true also prints a command's documentation in the console

Example: help(colorize)

### `hideDisconnected()`

Hide nodes with no edges other than self loops.

### `highest(field, count=10, seq=None)`

The nodes (or edges, for an edge field) with the largest values of
a field, largest first. Elements without a value are left out.

**Arguments**

- `field`: the field to rank by (a field or its name)
- `count`: how many to return
- `seq`: the elements to choose from (default: all nodes, or all edges for an edge field)

Example: highest(degree, 5)

### `hopPlot(samples=None, show=True)`

Plot, for each number of hops h, the share of (node, node) pairs
that are within h hops of each other (each node counts itself at h =
0, as in SNAP), from a breadth-first search from every node or from a
sample. The curve flattens at the share of pairs that are connected
at all; the effective diameter (printed) is where it reaches 90% of
that. Direction is ignored. Returns [(h, share), ...].

**Arguments**

- `samples`: search from this many random nodes (default: every node, or 1000 when there are over 2000 nodes)
- `show`: false prints and plots nothing (just returns the points)

### `immediateImpact(nodes, trials=20, seed=0, perNode=False)`

Measures the whole network with and without the given nodes (ORA's
immediate impact: what is lost if they leave), on a copy; the graph is
not changed. Measures: nodes, edges, density, components, largest share
(of the nodes left), average distance (between connected pairs),
diameter, clustering, and Freeman's degree and betweenness
centralization. Direction is ignored. Returns a table: measure, before,
after, change.

```
immediateImpact([v1])
immediateImpact(dept == "IT")
immediateImpact(3, trials=50)      # 3 random nodes, averaged over 50 draws
```

**Arguments**

- `nodes`: the nodes to remove, or a number to remove that many random nodes, giving the mean after and its spread (sd), to compare a chosen set with chance
- `trials`: for a number: how many random draws (default 20)
- `seed`: for a number: random seed
- `perNode`: true also stores, per remaining node, the change in degree and betweenness in impact_degree and impact_betweenness

### `imputeTies(missing=None, respondent='respondent', method='reconstruct', covariates=None, imputations=1, seed=0, name='imputed')`

imputeTies() fills in the outgoing ties of non-respondents in a
directed network: people who were named by others but never filled in
the survey themselves. Leaving their ties out makes them look like
isolates who name nobody; imputing guesses them. Any outgoing ties
non-respondents already have are left alone and not used. Returns the
new edges; one undo step.

**Arguments**

- `missing`: the non-respondents, a node or list of nodes (default: the nodes whose respondent field is false)
- `respondent`: the node field that is true for people who answered
- `method`: "reconstruct" adds i -> j wherever j named i, on the idea that ties are mostly mutual; ties between two non-respondents are drawn at the observed density. "preferential" draws ties to popular people: j is picked with chance proportional to its in-degree + 1, about as many ties per person as the respondents report. "model" fits a logistic model on the dyads that were observed, tie ~ reciprocity + log(1 + target's in-degree) (+ covariates), prints its coefficients and draws ties by its probabilities (Huisman 2009; Krause, Huisman and Snijders 2018)
- `covariates`: for method="model", node fields to add to the model: same value for text, absolute difference for numbers
- `imputations`: how many times to draw: with more than 1, keeps the ties drawn in at least half of them, with the name field the share of draws that had the tie
- `seed`: random seed, to fix the draws
- `name`: the edge field set to 1 on new edges and 0 on observed ones, so colorize(imputed) shows them and remove(imputed > 0) takes them out

Example: imputeTies(method="model", covariates=[dept])

### `inferNetwork(time, model='netinf', edges=None, alpha=1.0, delay='exponential', horizon=None, name='inferred')`

Guesses who infected whom (or who copied whom) from nothing but when each
node was infected, in many cascades (outbreaks, rumors, adoptions,
citations of one idea). It opens a new tab with the current graph's nodes
(and any new names in the data) and the inferred directed edges, from
likely infector to infected, with `weight` (see model) and `rank` (1 =
strongest). Cascades can be:

```
a node field             one cascade: infected_at from spread()
                         (missing or negative = never infected)
[field1, field2, ...]    one cascade per field
[{v1: 0, v7: 2.5}, ...]  one dict of node (or name) -> time per cascade
[(c, node, time), ...]   events; c names the cascade
"events.csv"             rows cascade,node,time (or node,time: one cascade)
```

A node can be in many cascades; only the earliest time in each counts.
Only infections strictly later than the infector count. If the graph you
came from has edges, says how many inferred edges it contains (precision)
and how many of its edges were found (recall). A few hundred nodes and
cascades take seconds.

**Arguments**

- `time`: the cascades, in any of the forms above
- `model`: "netinf": NetInf (Gomez-Rodriguez, Leskovec & Krause 2010) greedily adds the edges that best explain every cascade as a tree, each infection blamed on its likeliest earlier infector; weight = the edge's gain in log-likelihood when it was added. "netrate": NetRate (Gomez-Rodriguez, Balduzzi & Schoelkopf 2011) finds a transmission rate for every pair, the convex maximum likelihood that also uses who was NOT infected; weight = the rate (expected transmissions per unit of time)
- `edges`: how many edges to keep (default: as many as nodes seen in the cascades)
- `alpha`: the delay's parameter: for "exponential" the rate (1 / the mean delay), for "powerlaw" the exponent (above 1), for "rayleigh" its rate; used by netinf only
- `delay`: how long transmission takes: "exponential", "powerlaw" or "rayleigh"
- `horizon`: for netrate, the observation window: a cascade is watched until its first infection + horizon (default: until its last infection); give it when you know it, it helps
- `name`: name of the new tab

Example: inferNetwork(infected_at)

### `influenceMax(k, model='cascade', beta=0.1, weight=None, samples=20000, seed=0, name='influencer')`

Picks the k seed nodes that together reach the most nodes, on average,
when something spreads from them (Kempe, Kleinberg and Tardos 2003): who
to give free samples, or whom to brief first. Picks are greedy, each
adding the most expected reach, which is within 63% of the best possible
set; reach is estimated from reverse-reachable sets (Borgs et al. 2014):
random nodes and everyone who could have reached each. Directed edges are
followed in their direction. Stores `influence` (a node's own expected
reach, itself included) and the pick order, prints the expected reach as
seeds are added (estimated again on fresh samples, since the picks look
best on the samples they were chosen with), and returns the seeds in the
order chosen.

**Arguments**

- `k`: how many seed nodes to pick
- `model`: "cascade" (independent cascade, as spread(model="cascade")): each newly reached node gets one chance, beta, to pass it to each neighbor; "linear" (linear threshold): each node has a random threshold and is reached when the reached share of its neighbors (by weight) passes it
- `beta`: the chance of passing it along an edge, for "cascade" (default 0.1)
- `weight`: an edge field of contact weights: an edge of weight w passes it with chance 1 - (1 - beta)**w (default: every edge 1)
- `samples`: how many reverse-reachable sets estimate reach (default 20000)
- `seed`: random seed
- `name`: the node field for the pick order (1 for the first pick, 2 for the next; 0 for the rest; default influencer)

Example: influenceMax(5)

### `installExtension(filename, confirm=False)`

Shows what an extension would add (its commands, any GUESS commands
it takes over, its code) and a link that installs it. Installed
extensions load every time GUESS starts (in the browser they're kept by
this browser; in the desktop app in ~/.guess/extensions).

A file is an extension only if it starts with a docstring holding the
lines `extension: <name>` and `version: <number>` (also, optionally,
`guess: >=2.0` and `requires: <packages>`). In it, @command makes a
function a command, @command(replaces="name") takes over GUESS's command
of that name, and export(value) makes a value visible in the console;
everything else stays inside the extension. Installing a newer version
replaces the old one. See extensions(), disableExtension(), removeExtension().

**Arguments**

- `filename`: the extension's file (.gy or .py)
- `confirm`: true installs it at once, without showing it first

Example: installExtension("brokerage.gy")

### `internalLinks(field, side, name='internal')`

Marks the links that the projection onto one side doesn't need (Allali,
Magnien and Latapy 2013): removing an internal link leaves project(kind,
side) unchanged, because every pair it joins also shares another partner.
Sets the edge field (true/false) and each side node's internal_degree,
prints how many links are internal and how many absent links are internal
pairs (adding one wouldn't change the projection either), and returns the
internal links.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `side`: the value of field whose projection to keep unchanged
- `name`: edge field marking internal links

Example: internalLinks(kind, "person")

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

Finds the islands of a valued network (Zaversnik and Batagelj 2004), Pajek's way to find the cohesive parts of a big weighted
network: an island is a connected group whose internal ties (a spanning
tree of them) are all stronger than any tie leaving it. With an edge
field they are line islands; with a node field, vertex islands (every
member's value above that of any neighbor outside). Islands nest; this
keeps the largest ones within the size limits, so each node is in at
most one. Stores each node's island in a node field (0 = the largest,
-1 = in none) and returns the islands.

**Arguments**

- `weight`: an edge field (line islands) or node field (vertex islands)
- `smallest`: the fewest members an island may have
- `largest`: the most members an island may have (default: a third of the nodes)
- `name`: the node field for each node's island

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

Count the ties between each pair of values of a node field (join
counts, Cliff and Ord 1981) next to the count expected if the values
were spread at random over the nodes, their ratio (above 1: more ties
than chance) and a p-value from shuffling the values among the nodes.
It is mixingMatrix(field) with expected counts. Direction counts when
the ties are directed. Returns the table.

**Arguments**

- `field`: the categorical node field
- `permutations`: how many shuffles for the p-values
- `seed`: random seed, for repeatable results

### `katzCentrality(alpha=None, beta=1.0, name='katz')`

Give each node x = alpha A x + beta: the importance its in-neighbors
pass on (scaled by alpha) plus a free amount beta, so even nodes no
one points to count. Edges follow their direction (undirected ones
both ways). Returns the field, with .alpha (the alpha used) and .limit
(1/kappa1, kappa1 being the largest eigenvalue of A).

**Arguments**

- `alpha`: how much importance passes along each edge; must be below 1/kappa1 for the sum to converge. Small alpha ranks nodes almost by degree, alpha near 1/kappa1 almost like eigenvector centrality (default: 0.85/kappa1)
- `beta`: the free amount every node gets
- `name`: the node field that gets the values

### `kCloseness(k=2, mode='out', name='kcloseness')`

Closeness counting only the nodes within k steps (radius-limited
closeness): with r of the n - 1 other nodes within k steps at total
distance s, it is (r / (n - 1)) x (r / s), so a node close to many nodes
nearby scores high, and the graph beyond k steps does not matter. Stored
and returned.

```
kCloseness(2)
highest(kcloseness, 5)
```

**Arguments**

- `k`: how many steps out to count (default 2)
- `mode`: "out" follows directed edges forwards, "in" backwards, "both" either way (as reachCentrality)
- `name`: the node field to store it in (default kcloseness)

### `kComponents(k=2, name='kcomponent_class')`

Find the k-components: the largest groups of nodes in which every
pair is joined by at least k node-independent paths. Unlike k-cores
they need the paths, not just the degrees. Returns them as groups,
largest first. Direction is ignored. Exact for k <= 2; for k >= 3 uses
networkx's k_components (Moody and White), which can be slow on big
graphs.

**Arguments**

- `k`: the number of independent paths (1: components; 2: bicomponents; 3: tricomponents)
- `name`: the node field that gets each node's group (-1 for none). A node can belong to more than one, e.g. a cut node shared by two bicomponents: the field holds the largest

### `keepStrongest(k=3, weight='weight')`

Removes every edge that is not among the k strongest of at least one
of its two nodes, Pajek's "all lines except
k highest per vertex": a quick backbone for dense similarity networks.
Ties at the k-th weight are kept. undo() brings the edges back.

**Arguments**

- `k`: how many strongest edges each node keeps
- `weight`: the edge field that measures strength

### `keyEntities(count=5, compare=None, agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

ORA's Key Entities report for a meta-network (see metaNetwork): for
each class, the top nodes by the measures that matter for it -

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

A value more than 1 sd above its class's mean is marked "+". Returns
{class: {measure: [{"node", "value", "high", "before", "change"}]}}.

**Arguments**

- `count`: how many top nodes per measure
- `compare`: a saved state (saveState): recomputes everything there and adds the value then and the change
- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `keyPlayers(k, goal='reach', name='key', beta=None)`

Pick a set of nodes that together matter most
(Borgatti's key player problem, 2006), greedily one at a time as SNAP's
MaxCPGreedyBetter does: each pick is the node that improves the set's
score most. Marks the set in a node field and returns its nodes in
the order chosen. Direction is ignored. reach and fragment handle tens of thousands of nodes (fragment
recomputes the cut points for each pick: about k x a second per
100,000 edges); closeness and intercentrality need a full n x n
table and stop at 5,000 nodes.

**Arguments**

- `k`: how many nodes to pick
- `goal`: "reach": reach the most nodes in one step (the set plus its neighbors: group degree, e.g. who to tell so news spreads). "fragment": break the network apart the most when the set is removed, scored by the share of the remaining node pairs that can no longer reach each other (Borgatti's F; 1 = all cut off). "closeness": be close to everyone, scored by the average of 1/distance from the set to each other node (0 if unreachable); also reports the average distance. "intercentrality": remove the most total Bonacich centrality (Ballester, Calvo-Armengol & Zenou 2006, the key player in crime or peer-effect games): with M = (I - beta A)^-1 and b = M 1, node i's intercentrality is b_i^2 / M_ii, how much sum(b) drops without it; each pick is removed before the next is scored
- `name`: name of the node field marking the set
- `beta`: for "intercentrality": how fast influence decays with path length, below 1/lambda1 (lambda1 the largest eigenvalue of the adjacency matrix; default 0.5/lambda1)

Example: keyPlayers(5)

### `kronFit(size=2, iterations=50, samples=20, warmup=None, seed=0)`

Fit a stochastic Kronecker graph to the graph (KronFit, Leskovec et
al. 2010): a small size x size initiator matrix whose k-th Kronecker
power gives every pair of the size^k nodes its probability of an edge
(the graph is padded with isolated nodes up to the next power of size,
as SNAP does). The fit climbs the log-likelihood by gradient steps,
averaging over ways of matching the graph's nodes to the model's
(sampled by Metropolis node swaps).
A cell 0 near 1 with small others means a core-periphery hierarchy.
Returns the fit (fit.initiator, fit.loglik) and shows the graph
against one generated from it; makeKronecker(fit) generates more.
Undirected edges count both ways. Ported from SNAP (BSD, Leskovec).

**Arguments**

- `size`: the initiator's size (2 or more)
- `iterations`: how many gradient steps
- `samples`: batches of node swaps averaged per step
- `warmup`: batches of swaps before each step (default: about 10 tries per node)
- `seed`: random seed

### `ksTest(field, other, nodes=None)`

Asks whether a node field has the same distribution in two samples, by
the two-sample Kolmogorov-Smirnov test: D is the largest gap between
their cumulative distributions, p (asymptotic) how often two samples from
one distribution differ that much. Returns {"D", "p", "n1", "n2"}.

```
ksTest(degree, "other graph")
ksTest(degree, dept == "B", nodes=dept == "A")
ksTest([1, 2, 3, 4], [2, 3, 4, 5])
```

**Arguments**

- `field`: the node field (or a list of numbers) for the first sample
- `other`: the second sample: the name of another graph of the session (same field there; degree, indegree and outdegree are counted from its edges), a set of nodes, or a list of numbers
- `nodes`: limits the first sample to these nodes, so two groups can be compared (default: all nodes)

### `labelCluster(nodes, value, field='cluster', relabel=True)`

Put a value in a node field for each of the given nodes, making the
field if needed: INTEGER for a whole number, DOUBLE for a decimal,
VARCHAR for text; nodes not labeled hold None. The Cluster tool writes
one of these per selection. Returns the nodes labeled.

**Arguments**

- `nodes`: a node, a set of nodes, or a list of nodes or node names
- `value`: the cluster label to store (a number or text)
- `field`: name of the node field to write
- `relabel`: false leaves nodes that already have a value alone

Example: labelCluster(selected, 2)

### `labelSizeBy(field, smallest=0.8, largest=2.0, transform='linear')`

Scale labels (of nodes, or of edges for an edge field) in proportion
to a numeric field, setting the labelsize field (1 is the normal size).

**Arguments**

- `field`: the number field to scale by
- `smallest`: label scale for the lowest value
- `largest`: label scale for the highest value
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

Example: labelSizeBy(degree, 0.8, 2)

### `lastClick()`

lastClick() is where the display was last clicked, as (x, y) in graph
coordinates, or None before the first click.

### `latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0)`

Fits Hoff, Raftery and Handcock's latent space model: every node gets a
position in an unseen "social space", and the chance of a tie falls with
distance, logit P(tie) = alpha - |z_i - z_j|. Positions are stored in
latent0, latent1 (one field per dimension). Prints alpha, the
log-likelihood, AIC/BIC and the AUC (how well the fitted probabilities
separate ties from non-ties), and the absent ties the model finds most
likely. Positions are identified only up to rotation, reflection and
shift; they are centred at 0.

**Arguments**

- `dims`: number of dimensions of the social space (default 2)
- `covariates`: node fields to add a term for (default: none): for text, 1 when the two share a value ("same.office"); for numbers, the absolute difference ("absdiff.seniority"). Their beta says how much the field matters beyond position
- `groups`: cluster the positions into this many Gaussian groups, stored in latent_group (a two-stage stand-in for Handcock et al.'s clustered model; default: none)
- `layout`: true (default) moves the nodes to their positions; false leaves them
- `seed`: seed for the fitting (default 0)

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

Asks what losing some nodes would do to communication between the rest
(Grayson et al. 2016, where removing a monkey's amygdala in silico
predicted the change in its brain activity): it computes a communication
matrix with and without them, prints the overall change, and stores each
surviving node's change in its mean communication with the others (as a
share: -0.2 = 20% less). For lengths and times the sign is flipped, so
negative always means worse. The graph isn't changed. Returns the matrix
of changes.

**Arguments**

- `nodes`: the nodes to remove
- `measure`: the communication measure, as in communication (default "communicability")
- `weight`: the edge field of connection strengths, as in communication
- `length`: the lengths path measures use, as in communication
- `name`: the node field for each node's change (default lesion_effect)

### `loadExtension(filename)`

Loads an extension for this session only, without installing it: for
trying one out while writing it (run it again after each edit).

**Arguments**

- `filename`: the extension's file (.gy or .py)

Example: loadExtension("draft.gy")

### `localCommunity(seeds, alpha=0.15, motif=None, name='local')`

Find the best-separated group of nodes around one or more seed
nodes: a random walk that keeps
jumping back to the seeds (approximate personalized PageRank,
Andersen, Chung & Lang 2006) ranks the nearby nodes, then the group
is grown one node at a time in that order and the size with the lowest
conductance (edges leaving the group / edges touching it; low = well
separated) is kept, as in Leskovec et al.'s network community
profile (2009). Marks the members in a node field, charts conductance
against group size, and returns the members. Direction is ignored.
Seeds in different parts of the network give one combined group.

**Arguments**

- `seeds`: a node, a list or a set of nodes to grow the group from
- `alpha`: the chance of jumping back to the seeds at each step: larger keeps the community smaller and tighter
- `motif`: "triangle" weights each edge by the triangles it is in and minimizes triangle conductance instead (MAPPR, Yin, Benson, Leskovec & Gleich 2017), so the group cuts as few triangles as possible; the seeds must then be in a triangle (default: plain edges)
- `name`: name of the node field marking the members

Example: localCommunity(v1)

### `lombardiEdges(iterations=300, maxAngle=70, live=None)`

Turns the edges into circular arcs, without moving any node, so that
each node's edges leave it as evenly spread as possible (a
"near-Lombardi" drawing, after the artist Mark Lombardi; Chernobelskiy
et al., GD 2011). Each edge's bend is the angle, in degrees, at which it
leaves its ends, stored in its `arc` field (0 = straight). Returns
lombardiness() before and after. straightenEdges() undoes it.

**Arguments**

- `iterations`: how many rounds of adjusting the arcs (default 300)
- `maxAngle`: the largest bend, in degrees (default 70)
- `live`: true also keeps it so: dragging a node refits the arcs of its edges as it moves; false stops that (the arcs stay, and nothing else is done). Default: leave as it is

### `lombardiLayout(iterations=400, seed=0)`

Makes a Lombardi-style drawing: circular-arc edges, with each node's
edges leaving it at (nearly) equal angles. It is the tangent-based
spring embedder of Chernobelskiy et al. (GD 2011): attraction (d - k)/d
along edges and repulsion k^2/d^3 between all pairs place the nodes,
while a tangential force turns each edge's chord so that the angles both
ends want for it agree, and each node's fan of edge tangents turns to
fit; edges then get the arc that matches (stored in `arc`, as by
lombardiEdges). Returns lombardiness() of the straight-line drawing it
starts from and of the result. Best for small and medium graphs (up to a
few hundred nodes).

**Arguments**

- `iterations`: how many steps to run (default 400)
- `seed`: seed for the random starting positions (default 0)

### `lombardiness()`

lombardiness() scores how close the drawing is to a Lombardi drawing,
0-100: 100 when every node's edges leave it at equal angles (as
measured by their tangents, so arcs count; see lombardiEdges). Nodes
with one edge are always perfect (Chernobelskiy et al., GD 2011).

### `louvainLevels(resolution=1.0, seed=0)`

Runs Louvain and keeps every level it passes through: louvain_level1 is
the coarsest communities, then finer ones, each inside one of the level
above. It returns the fields from coarse to fine, so
zoomGroups(louvainLevels()) opens communities into smaller ones as you
zoom in.

**Arguments**

- `resolution`: Louvain's resolution: higher gives more, smaller communities
- `seed`: random seed

### `lowest(field, count=10, seq=None)`

The nodes (or edges, for an edge field) with the smallest values of
a field, smallest first (see highest).

**Arguments**

- `field`: the field to rank by (a field or its name)
- `count`: how many to return
- `seq`: the elements to choose from (default: all nodes, or all edges for an edge field)

Example: lowest(degree, 5)

### `magFit(attributes=4, iterations=20, estep=3, seed=0)`

Fit a Multiplicative Attribute Graph model (Kim & Leskovec 2012):
every node has hidden yes/no attributes, attribute l being 1 with
probability mu_l, and a node
links to another with probability the product over attributes of
theta_l[its value][the other's value], so each attribute can make
like link to like (large diagonal) or form a core and periphery.
Fitted by variational EM in the spirit of SNAP's MagFit (a simpler
mean-field version; see the manual). Returns the fit (fit.mu,
fit.thetas, fit.loglik, a lower bound on the log-likelihood) and
shows the graph against one generated from it; makeMAG(fit)
generates more. Undirected edges count both ways.

**Arguments**

- `attributes`: how many hidden attributes
- `iterations`: rounds of EM
- `estep`: inner passes over the attributes in each E-step
- `seed`: random seed

### `makeBlockModel(sizes, p_in, p_out=None, seed=0, layout=True)`

Replace the graph with a stochastic block model: nodes in groups,
each pair joined with a probability set by the two nodes' groups, so
the network has community structure (Newman, Networks, section
12.11.6). The node field `block` gives each node's group (0, 1, ...).

**Arguments**

- `sizes`: the number of nodes in each group, a list
- `p_in`: the probability of a tie inside a group; or a matrix of probabilities between every pair of groups
- `p_out`: the probability of a tie between groups (needed unless p_in is a matrix)
- `seed`: random seed
- `layout`: false skips laying out the new network

Example: makeBlockModel([30, 30, 40], 0.3, 0.02)

### `makeCompleteTree(depth=3, children=2)`

Makes a complete (balanced) tree, replacing the current graph:
every node down to the last level has the same number of children.
Nodes are nd0 (the root), nd1, ... level by level; drawn with
treeLayout. At most 100,000 nodes.

**Arguments**

- `depth`: how many levels below the root (0 or more)
- `children`: how many children each node has (1 or more)

Example: makeCompleteTree(3, 2) has 15 nodes

### `makeConfigurationModel(degrees, simple=False, seed=0, layout=True)`

Replace the graph with a random network with exactly the given
degrees: each node gets that many "stubs" (half-edges) and the stubs
are paired up uniformly at random (Newman, Networks, section 12.1).
Some pairs make self-loops or join nodes already joined. The node
field `stubs` keeps each node's intended degree. Returns the counts of
self-loops and repeated edges. (GUESS's degree field counts a
self-loop once; in the book's convention it adds 2 to the degree,
which is what `stubs` holds.)

**Arguments**

- `degrees`: a list of degrees, one per node, adding up to an even number; or a node field of the current graph, e.g. makeConfigurationModel(degree), which randomizes a network keeping its degrees
- `simple`: true deletes self-loops and repeated edges afterward (so some degrees come out lower)
- `seed`: random seed
- `layout`: false skips laying out the new network (for when you lay it out yourself)

Example: makeConfigurationModel([3, 2, 2, 1])

### `makeCopyingModel(n, c=3, copy=0.5, seed=0, layout=True)`

Replace the graph with a directed network grown by node copying
(Newman, Networks, section 13.5, after Kleinberg et al.): each new
node picks an existing node at random and goes through its out-links;
each one is copied or else replaced by a link to a node chosen
uniformly at random. Without any preference this gives a power-law
in-degree distribution with exponent 1 + 1/copy (it is Price's model
with a = c(1 - copy)/copy). Starts from c + 1 nodes each linking to
all the others. Fields: `born` (arrival step, on nodes and edges) and
`copied` (the index of the node copied, -1 for the first nodes).

**Arguments**

- `n`: how many nodes
- `c`: out-links per node
- `copy`: the probability (0 to 1) that each link is copied rather than made at random
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeExpectedDegree(weights, seed=0, layout=True)`

Replace the graph with a random network in which each pair i, j is
joined independently with probability w_i w_j / sum(w) (at most 1),
so node i's expected degree is about w_i: the Chung-Lu model, the
configuration model's cousin with independent edges (Newman, Networks,
section 12.1.2). No self-loops or repeated edges. The node field
`expected` keeps w.

**Arguments**

- `weights`: each node's expected degree w: a list, or a node field of the current graph
- `seed`: random seed
- `layout`: false skips laying out the new network

Example: makeExpectedDegree([5.5, 3, 1.2])

### `makeForestFire(n, forward=0.37, backward=0.32, seed=0, directed=True, layout=True)`

Grows a network by the forest fire model (Leskovec, Kleinberg & Faloutsos
2005; ported from SNAP): each new node picks a random existing node as its
ambassador and links to it, then "burns" outwards: from every node reached
it follows a random number of that node's out-links (geometric, mean
forward / (1 - forward)) and in-links (mean backward / (1 - backward)) to
nodes not yet reached, and links to every node the fire reaches. Like real
networks it gets heavy-tailed degrees, communities and densification
(edges grow faster than nodes, so the mean degree rises) with a shrinking
diameter. The field `born` gives every node's and edge's arrival step, so
revealUpTo(step) replays the growth.

**Arguments**

- `n`: how many nodes
- `forward`: forward burning probability (0.37 is the paper's value; higher values give much denser graphs)
- `backward`: backward burning probability (0.32 is the paper's value)
- `seed`: random seed (the same seed gives the same graph)
- `directed`: true: edges point from the new node to the old one; false: undirected
- `layout`: true lays the new graph out (frLayout up to 3000 nodes)

### `makeFromBibTeX(filename, mode='coauthor')`

Builds a network from a BibTeX file, replacing the current graph.
By default it is a co-authorship network: a node per author, linked
when they wrote a paper together; the edge weight is the number of
papers they share. Nodes get `papers` (how many papers) and
`first_year` and `last_year` (from the entries' years). "Last, First"
and "First Last" are the same person, and LaTeX accents ({\"u}, \'e)
are turned into letters, so Müller, M{\"u}ller and M\"uller match. The
two-mode version links papers and authors, with `kind` ("paper" or
"author"), ready for bipartiteLayout(kind) or project(kind, "author");
papers get `title`, `year` and `type` (article, inproceedings, ...).
@string abbreviations are applied; @comment and @preamble are ignored.

**Arguments**

- `filename`: the .bib file to read
- `mode`: "coauthor" (authors linked to each other) or "papers" (a two-mode network of papers and their authors)

Example: makeFromBibTeX("refs.bib")

### `makeFromCalls(target)`

Builds a call graph of a module: a node per function and method, an
edge from each to the functions it calls. Calls are matched by name
(f(), self.f(), cls.f(), Class.f()), so it's an approximation: calls
through variables, other modules or dynamic dispatch are missed. Nodes
get `function` (Class.name or name), `cls`, `lines`, `params` and
`public` (no leading underscore); edges get `weight`, the number of call
sites.

**Arguments**

- `target`: a module name (e.g. "package.module") or a .py file

### `makeFromCoexpression(filename, power=None, minSize=20, mergeCut=0.25, signed=False, count=5, id=None, columns=None)`

Finds co-expression modules as WGCNA does (Zhang & Horvath 2005): one row
per gene, one numeric column per sample. Genes are correlated across
samples and the correlations raised to a power that makes connectivity
roughly scale-free. Topological overlap (how many strong partners two
genes share) is clustered by average linkage and the tree cut top-down;
modules whose eigengenes (first principal component) correlate closely
are merged. Nodes get `module` (0 = largest; -1 = in no module, WGCNA's
grey) and `kME` (correlation with their module's eigengene: hubs are near
1); edges carry weight = overlap. eigengenes() then relates modules to
sample traits. Up to 3000 genes: keep the most variable ones. Returns the
modules.

**Arguments**

- `filename`: the expression table (CSV), one row per gene
- `power`: the power correlations are raised to (default: the smallest of 1-10, 12, ..., 20 whose scale-free fit R^2 reaches 0.8)
- `minSize`: the tree is cut while both halves keep at least this many genes
- `mergeCut`: modules whose eigengenes correlate above 1 - mergeCut are merged
- `signed`: true keeps only positive co-expression
- `count`: each gene is linked to this many highest-overlap partners
- `id`: the column naming each gene (default: the first column)
- `columns`: the sample columns to use (default: every numeric column)

Example: makeFromCoexpression("expression.csv")

### `makeFromCSV(filename, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True, id=None)`

Replace the graph with a spreadsheet table as Gephi reads it: an
edge table (Source, Target[, Type, Weight, Label, ...]), an adjacency
matrix or an adjacency list. Opening just a node table adds its columns
to the current graph's nodes (matched by Id). Other columns become
fields. As in Cytoscape, any columns can hold the edges (source=,
target=). A node table needs an Id column (or id=); a name column
becomes the label when there is no Label column.

**Arguments**

- `filename`: path of the CSV/TSV file (an .xlsx is passed to makeFromExcel); a SAS transport file (.xpt) is read as a table too, with N1/N2, from/to or ego/alter as its first two columns taken as source and target
- `nodes`: path of a node table (Id[, Label, ...]) to read too
- `directed`: true makes edges without a Type column directed; false (the default) leaves them undirected
- `source`: column holding each edge's source, by header or number from 0
- `target`: column holding each edge's target, as for source
- `interaction`: column holding the type of interaction (stored in the edge field `interaction`)
- `weight`: column holding the edge weight
- `header`: false reads a table without a header row (columns col1, col2, ...; source=0, target=1 pick them)
- `id`: in a node table, the column (header or number) that holds the nodes' names; "Tri-R Pueblo" also matches the node Tri_R_Pueblo; "row": row 1 is node 1, row 2 node 2, ... (when the edges number the table's rows)

Example: makeFromCSV("edges.csv", "nodes.csv")
Example: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b", interaction="type")
Example: makeFromCSV("sites.csv", id="Site")
Example: makeFromCSV("nodes.xpt", id="NID")
Example: makeFromCSV("s_nodes.xpt", id="row")

### `makeFromDL(filename)`

Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1).

**Arguments**

- `filename`: path of the DL file to read

### `makeFromDOT(filename)`

Replace the current graph with a Graphviz DOT file (.dot, .gv): node
and edge statements, subgraphs (cluster_* members get a `cluster` field),
default attributes; pos, color/fillcolor, label, width/height, shape,
penwidth and weight map to GUESS, other attributes become fields.

**Arguments**

- `filename`: path of the .dot or .gv file to read

### `makeFromFolder(path='.', bundled=False)`

Draws a folder as a tree, replacing the current graph: a node per
file and folder, each linked from the folder that holds it. Nodes get
`kind` ("file" or "folder"), `ext` (".csv", ...) and `size` in bytes
(a folder's is the total of everything in it). Stops after 5,000
entries; symbolic links are not followed.

**Arguments**

- `path`: the folder to draw (default: the current folder, which in the browser holds the files you uploaded with File → Files…)
- `bundled`: true also shows the datasets that come with GUESS (in the browser; they are hidden otherwise)

Example: makeFromFolder()

### `makeFromGDF(filename)`

Replace the current graph with the contents of a GDF file.

**Arguments**

- `filename`: path of the .gdf file to read

### `makeFromGenealogy(table, person='person', father='father', mother='mother', spouse=None, label=None)`

Builds a P-graph (White and Jorion): a node for each couple, and an edge
for each person, from their parents' couple to their own (a single
person when no spouse is known). Cycles in a P-graph are marriages
between relatives or children of the same ancestors through two lines:
the largest bicomponent, its "kinship core", is in node field core, and
the printout gives the share of couples in it (structural endogamy).

**Arguments**

- `table`: a CSV or tab-separated file with a row per person (or per person and spouse), or a list of dicts, such as the rows sparql() returns
- `person`: the column naming the person (default "person")
- `father`: the column naming the father (default "father")
- `mother`: the column naming the mother (default "mother")
- `spouse`: the column naming a spouse (default: none)
- `label`: the column to use as each person's label (default: none)

Example: makeFromGenealogy("people.csv")

### `makeFromGephi(filename)`

Replace the current graph with the
graph in a Gephi project: nodes and edges, their columns as fields,
positions, colors and sizes, edge weights, edge types (the edge field
`relation`) and time intervals (as ranges, see showTime). Columns that
change over time become text ("3 [1920, 1925]; 5 [1925, 1930]").

**Arguments**

- `filename`: path of the .gephi project file to read

Example: makeFromGephi("project.gephi")

### `makeFromGEXF(filename)`

Replace the current graph with a GEXF file (Gephi's format): attributes,
colors, positions, sizes, edge weights and thickness.

**Arguments**

- `filename`: path of the .gexf file to read

### `makeFromGloBI(taxa, interaction='eats', limit=500, server='https://api.globalbioticinteractions.org')`

Open observed species interactions from the Global Biotic
Interactions database (GloBI). Feeding links run from food to eater, other kinds from the taxon to
its partner. Edges get `weight` (records) and `interaction`; nodes
`taxon` (the full name) and `query` (true for the taxa you asked
for). GloBI aggregates many studies with their own licenses: cite
GloBI and the sources you use.

**Arguments**

- `taxa`: a taxon name, or a list of them
- `interaction`: the kind of interaction to fetch for each taxon: "eats", "preysOn", "pollinates", "parasiteOf", "visitsFlowersOf", ...
- `limit`: the most records to fetch for each taxon
- `server`: address of the GloBI API

Example: makeFromGloBI(["Vulpes vulpes", "Lynx lynx"])

### `makeFromGML(filename)`

Replace the current graph with a GML file (Graph Modeling Language, as
written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
fill color, size and shape, and every other attribute as a field). For
compatibility with GUESS 2006, a GraphML (XML) file works too.

**Arguments**

- `filename`: path of the .gml (or GraphML) file to read

### `makeFromGraphML(filename)`

Replace the current graph with a GraphML file.

**Arguments**

- `filename`: path of the .graphml file to read

### `makeFromImports(target, external=False, tests=False, level=None)`

Builds the import graph of a Python package: a node per module, an edge
from each module to each module of the package it imports (importer ->
imported). Nodes get `module` (the dotted name), `package` (its parent
package), `depth`, `lines`, `functions` and `classes`; edges get
`weight` (import statements) and `toplevel` (false when every import
between the two happens inside a function: a deferred import, often used
to dodge an import cycle). The code is parsed, never run.

**Arguments**

- `target`: an installed package's name, or a folder or file of source
- `external`: true also adds the outside packages imported (node field `external` true)
- `tests`: true includes test modules (skipped by default)
- `level`: merge modules below this depth into their parent (e.g. 2 gives one node per subpackage; default: keep every module)

Example: makeFromImports("networkx")

### `makeFromMap(region='usa')`

Makes the network of neighboring regions on a map: an edge wherever two
share a border (touching at a single point, like the Four Corners,
doesn't count). Nodes get `abbrev`, `latitude`, `longitude` (and
`continent` for countries) and are placed on a map. Such networks are
planar (when each region is one piece of land), which is why four colors
always suffice to color a map. Data: Natural Earth 1:50m, public domain.

**Arguments**

- `region`: "usa" (default; the lower 48 states) or "world" (countries)

### `makeFromMatrix(filename, directed=None, threshold=0)`

Reads a square table of numbers (comma, tab or space separated) as
an adjacency matrix, replacing the current graph: the number in row
i, column j is the weight of the edge from node i to node j. A first
row and/or first column of names labels the nodes (otherwise n1, n2,
...). The diagonal is ignored. (makeFromCSV also reads a matrix whose
top-left cell is empty and whose first row and column hold the
names.)

**Arguments**

- `filename`: the matrix file to read
- `directed`: true makes directed edges, false undirected ones (default: undirected if the matrix is symmetric, directed if not)
- `threshold`: cells not above this number make no edge

Example: makeFromMatrix("matrix.csv")

### `makeFromMermaid(filename, layout=True)`

Replace the current graph with a Mermaid
flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
and class colors.

**Arguments**

- `filename`: path of the Mermaid file (.mmd) to read
- `layout`: true lays the chart out in layers in its own direction (Mermaid has no positions); false scatters the nodes

Example: makeFromMermaid("chart.mmd")

### `makeFromPajek(filename, network=None)`

Replace the current graph with a Pajek
network; nodes are named pajek1, pajek2, ... with the file's labels.
Arcs are directed, edges undirected, line values become `weight`.
Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
first 10 vertices, 2 for the rest), ready for project(kind, 1); time
intervals like [5-10,12-*] become ranges for showTime and rcontains.
A Pajek project (.paj) loads one network and each partition (INTEGER
field), vector (DOUBLE field), permutation (INTEGER field) and cluster
(BOOLEAN field) that fits its vertices.

**Arguments**

- `filename`: path of the Pajek file (.net, or a .paj project)
- `network`: for a .paj project, which network to load: its number (1, 2, ...) or its name (default: the first)

Example: makeFromPajek("file.net")

### `makeFromPartialCorrelations(filename, columns=None, method='glasso', gamma=None, correlation='pearson', threshold=False, refit=False, binarize=None, id=None)`

Builds the network psychologists draw between questionnaire items or
symptoms: one node per numeric column, one row per person, and an edge
where two variables are still related after every other variable is held
fixed (a partial correlation). Text columns and rows with a blank are left
out. Edges get `pcor` (signed weight) and `weight` (its size); nodes get
`mean`, `strength` and `expected_influence` (negative edges subtract).
networkStability() then tests how far to trust it. Methods:

```
"glasso"        shrinks small partial correlations to zero with the
                graphical lasso and picks the amount by the extended BIC,
                as qgraph's EBICglasso
"ggmModSelect"  refits each candidate structure without shrinking and
                then adds or drops single edges while the BIC improves:
                better than glasso with many people
"pcor"          keeps every partial correlation
"ising"         for yes/no answers (0/1 columns): each item is predicted
                from the rest by L1 logistic regression (IsingFit)
"mgm"           mixes the two: logistic for 0/1 columns, linear for the
                rest (a mixed graphical model)
```

**Arguments**

- `filename`: the data table (CSV), one row per person
- `columns`: the columns to use as variables (default: every numeric column)
- `method`: "glasso", "ggmModSelect", "pcor", "ising" or "mgm"
- `gamma`: the extended BIC's tuning: 0 keeps more edges, 1 fewer (default: 0.5 for glasso, 0 for ggmModSelect and pcor, 0.25 for ising and mgm)
- `correlation`: "pearson", "spearman" (ranks), "polychoric" (answers on short scales as cut-up normal variables) or "auto" (qgraph's cor_auto: polychoric for columns of at most 7 levels)
- `threshold`: glasso: true also drops entries below a theoretical bound (fewer false edges)
- `refit`: glasso: true refits the chosen edges without shrinking
- `binarize`: for ising: values above this number become 1, the rest 0 (default: the columns are already 0/1)
- `id`: a column naming each row, left out of the data (default: a column named id, if any)

Example: makeFromPartialCorrelations("survey.csv")

### `makeFromSentences(filename, method='textrank', threshold=0.1, by='sentence', stopwords=None)`

Builds a sentence network, as TextRank (Mihalcea and Tarau 2004) and
LexRank (Erkan and Radev 2004) do for summaries: one node per sentence,
linked when they share words (common words and stopwords left out).
Nodes get `text`, `position` (0 for the first sentence) and `words`.
The sentences with the highest pagerank are a summary;
personalizedPagerank of the sentences about a topic gives a summary
focused on it.

**Arguments**

- `filename`: the text file to read
- `method`: how the edge weight is computed:

  ```
  "textrank"  the number of shared words / (log length +
              log length), the default; long, content-rich
              sentences come out on top
  "lexrank"   the cosine of their tf-idf word vectors (0
              to 1); short sentences can score high, e.g.
              lines of dialogue
  ```
- `threshold`: pairs less similar than this are not linked (default 0.1)
- `by`: the unit for each node: "sentence" (default), "paragraph" or "line"
- `stopwords`: extra words to leave out

Example: makeFromSentences("article.txt")

### `makeFromSimilarity(filename, count=5, threshold=None, method='cosine', id=None, columns=None, features=None, values=None, mutual=False)`

Links each row of a feature table to the rows most similar to it. The
table is wide (an id column, then numeric columns; text columns become
node fields) or long, one row per (id, feature, value). Edges get
`weight` = similarity. Typical uses: co-expression networks, documents
by term profile, people by votes or answers.

**Arguments**

- `filename`: the table to read (CSV or tab-separated)
- `count`: link each row to this many most similar rows (default 5)
- `threshold`: instead of count, link every pair at least this similar
- `method`: "cosine" (default; profiles pointing the same way), "correlation" (same ups and downs), "jaccard" (shared nonzero features), "euclidean" (close values; 1/(1+distance)) or "brainerd-robinson" (archaeology's measure for assemblages: counts become proportions and similarity is 1 - half the summed differences, 0 = nothing in common, 1 = the same mix; multiply by 200 for the classic 0-200 scale)
- `id`: the id column (default: the first)
- `columns`: the numeric columns to use (default: all numeric columns)
- `features`: for a long table, the column naming the feature (e.g. "keyword")
- `values`: for a long table, the column with the value (e.g. "score"; default: every value is 1)
- `mutual`: true keeps only pairs that are in each other's top count

Example: makeFromSimilarity("profiles.csv")

### `makeFromText(filename, terms=None, by='paragraph', window=None, minCount=3, maxTerms=60, caseSensitive=False, stopwords=None)`

Builds a co-occurrence network from a text: one node per term, linked
when two terms occur in the same unit of text. Nodes get `count`
(occurrences), `units` (paragraphs etc. containing them) and `first`
(the first unit, for story order); edges get `weight`, the number of
shared units (or windows).

**Arguments**

- `filename`: the text file to read
- `terms`: a list of names, or a dict from each node's name to its aliases (default: the most frequent words, minus common words and stopwords)
- `by`: the unit two terms must share: "paragraph" (default), "sentence" or "line"
- `window`: link terms within this many words of each other (in the same unit) instead of anywhere in it
- `minCount`: without terms, the fewest times a word must occur (default 3)
- `maxTerms`: without terms, how many words to keep (default 60)
- `caseSensitive`: true makes term matching respect case (default false; only used when terms are given)
- `stopwords`: extra words to leave out when picking words

Example: makeFromText("story.txt", {"Holmes": ["Holmes", "Sherlock"],
"Adler": ["Irene Adler", "Miss Adler", "the woman"]})

### `makeFromTGF(filename)`

Reads a Trivial Graph Format file (yEd writes it), replacing the
current graph: one node per line ("id label"), a line with just #,
then one edge per line ("source target label"). Edges are directed,
as yEd reads them; the labels become node and edge labels.

**Arguments**

- `filename`: the .tgf file to read

Example: makeFromTGF("graph.tgf")

### `makeFromTimeSeries(filename, columns=None, id=None, day=None, beep=None, method='graphicalVAR', gamma=0.5, person=None, alpha=0.05)`

Builds the networks psychologists draw from experience sampling, where
people answer the same short questions several times a day. The file has
one row per measurement in time order: one numeric column per item, and
optionally a person column, a day column and a beep number within the
day. Rows follow on only within a day, and with beep only when the beep
numbers are consecutive, so nights and missed beeps (blank answers) are
never treated as one step.
It opens new graphs (use(name) switches between them; the nodes sit in
the same places in each):

```
"temporal"         directed: an edge a -> b when a at one beep
                   predicts b at the next, with every item's
                   previous value held fixed. Edges get beta (the
                   signed coefficient, in standard deviations) and
                   weight (its size); nodes get autoregression (how
                   much an item carries over to the next beep).
"contemporaneous"  undirected partial correlations of what the
                   temporal model didn't predict: items that move
                   together within the same beep. Edges get pcor
                   and weight.
"between"          (mlVAR only) partial correlations of the
                   people's average answers: who is sadder on
                   average is also more tired on average.
```

**Arguments**

- `filename`: the table to read (CSV)
- `columns`: the item columns (default: every numeric column but the id, day and beep columns)
- `id`: the column naming each person (required for "mlVAR")
- `day`: the column of days
- `beep`: the column numbering the beeps within a day
- `method`: "graphicalVAR" is for one person: a lag-1 vector autoregression on standardized items, with lasso penalties on the temporal coefficients and on the contemporaneous partial correlations, both chosen by the extended BIC; temporal edges also get pdc, the partial directed correlation. "mlVAR" is for many people: each person's items are centered on their own means, each item at a beep is regressed on all items at the previous beep, pooled over people, and a temporal edge is kept when its p value (standard errors clustered by person) is below alpha; edges get p. The contemporaneous network is the EBIC graphical lasso of the residuals and the between network that of the person means. This estimates the average (fixed) effects only: how much the effects vary from person to person (random effects) is not estimated, and so neither are personal networks
- `gamma`: the extended BIC's extra penalty, for the lasso choices of both methods; higher keeps fewer edges (default 0.5)
- `person`: for "graphicalVAR" with an id column: which person's rows to use
- `alpha`: for "mlVAR": the p value below which a temporal edge is kept (default 0.05)

Example: makeFromTimeSeries("diary.csv", day="day", beep="beep") or
makeFromTimeSeries("esm.csv", id="id", day="day", beep="beep",
method="mlVAR")

### `makeFromTLP(filename)`

Replace the current graph with a Tulip TLP
file: its nodes and (directed) edges, labels, positions, colors and sizes
(viewLabel, viewLayout, viewColor, viewSize), its other properties as
fields, and each node's subgraph (cluster) in the node field `subgraph`.

**Arguments**

- `filename`: path of the .tlp file to read

Example: makeFromTLP("graph.tlp")

### `makeFromTwoMode(filename, a=None, b=None, weight=None)`

Reads a table with one row per pair (a paper and one of its authors, a
gene and one of its terms, a person and an event) as a two-mode network:
a node for every value of each column, an edge for every row, and `kind`
set to the column's name, ready for bipartiteLayout(kind) or
project(kind, "author"). Repeated rows add to the weight.

**Arguments**

- `filename`: the table to read (CSV or tab-separated)
- `a`: the column for the first kind of node (default: the first column)
- `b`: the column for the second kind (default: the second column)
- `weight`: a numeric column to use as edge weight (default: 1 per row)

Example: makeFromTwoMode("paper-authors.csv", "paper", "author")

### `makeFromVNA(filename)`

Replace the current graph with a NetDraw VNA
file: node attributes become node fields, each relation column of the
ties an edge field (ties are directed; a row with every relation 0 is no
tie), and the node and tie properties (x, y, color, size, shortlabel,
active) set positions, colors, sizes, labels and what's visible.

**Arguments**

- `filename`: path of the .vna file to read

Example: makeFromVNA("net.vna")

### `makeGeoPrefAttach(n, m, radius, seed=0)`

Grows a network in space by geometric preferential attachment (Flaxman,
Frieze & Vera 2006; ported from SNAP): nodes arrive one at a time at
random places in the unit square, and each links to m of the earlier
nodes within distance radius, picked with probability proportional to
their degree + 1 (fewer if fewer are that close; a node with none nearby
stays alone). You get hubs, like preferential attachment, but only local
ones: degrees are heavy-tailed while every edge is short, as in road,
wireless or neighborhood networks. Nodes are drawn where they landed (x,
y), so the picture shows the geometry. (SNAP puts the points on a sphere
to avoid edge effects; nodes near the square's border here have fewer
neighbors.) `born` gives each node's and edge's arrival step, so
revealUpTo(step) replays the growth. Each step compares the new node with
all earlier ones: 10,000 nodes take a few seconds.

**Arguments**

- `n`: how many nodes
- `m`: how many earlier nodes each new node links to
- `radius`: how far away, in the unit square, a node may link
- `seed`: random seed

Example: makeGeoPrefAttach(500, 2, 0.1)

### `makeGraphon(n, W, seed=0, layout=True)`

Replaces the graph with a W-random graph (Crane 2018, chapter 6): each
node i gets a latent u_i drawn uniformly from (0, 1), kept in the node
field `latent_u`, and each pair i < j is joined with probability W(u_i,
u_j). Undirected, no self-loops. Graphon models give dense graphs (edges
grow like n^2). estimateGraphon() estimates W back.

**Arguments**

- `n`: number of nodes, at least 1
- `W`: the graphon: a function of two numbers (e.g. lambda x, y: x * y); a k x k matrix of probabilities, a step function on k equal blocks of (0, 1); or "ranked" (W = u v)
- `seed`: seed for the random generator (default 0)
- `layout`: true (default) lays out the new graph; false skips it

Example: makeGraphon(200, lambda x, y: x * y)

### `makeGrowingNetwork(n, m=2, gamma=1.0, a=1.0, extra=0.0, remove=0.0, seed=0, layout=True)`

Replace the graph with an undirected network grown one node at a
time (Newman, Networks, sections 13.2 and 13.4). Each new node links
to existing nodes chosen with probability proportional to (degree +
a)^gamma. Every node and edge has a `born` step; removed edges stay in
the graph, hidden, with the step they were removed in `died` (-1 for
edges still there), so revealUpTo(step) replays additions and
removals.

**Arguments**

- `n`: how many nodes
- `m`: links each new node makes
- `gamma`: the attachment exponent: 1 is linear preferential attachment (a power law), below 1 gives a stretched exponential, above 1 "condensation" where one node gets a finite share of all edges, and 0 is uniform attachment
- `a`: the head start added to every node's degree
- `extra`: edges added per step (on average) between existing nodes, both ends chosen the same way
- `remove`: random edges deleted per step (on average)
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeHierarchical(levels=3)`

Builds the Ravasz-Barabasi deterministic hierarchical network (Ravasz &
Barabasi 2003; ported from SNAP's GenBaraHierar), with 5^levels nodes:
start from a module of 5 (a hub joined to a ring of 4), make 4 copies of
it and link the outer nodes of the copies to the original hub; make 4
copies of those 25, link the nodes that are outer at every level to the
main hub; and so on. Degrees follow a power law, yet clustering stays
high, and the clustering of a node falls with its degree as C(k) ~ 1/k:
hubs join modules that aren't otherwise linked. Try plotScatter(degree,
clustering). Fields: `module` (which 5-node module, 0, 1, ...) and
`level` (0 for outer nodes, 1 for a module's hub, 2 for the hub of 25,
..., levels for the main hub nd0). Drawn as the paper's nested squares.

**Arguments**

- `levels`: how many levels, from 1 to 6 (15,625 nodes; default 3)

### `makeHollywood(edges, alpha=0.5, theta=1.0, seed=0, layout=True)`

Replaces the graph with a network grown one edge (one interaction: a
call, an email, a film) at a time by the Hollywood process (Crane &
Dempsey 2018; Crane 2018, section 9.7). Each end of a new edge, sender
then receiver, is an existing node i with probability proportional to
degree_i - alpha, or a new node with probability proportional to theta +
alpha * (nodes so far). Edges point from sender to receiver; repeated
pairs stay as parallel edges and a node may meet itself. The edge field
`arrival` (1, 2, ...) is each edge's place in the sequence, so it can be
replayed. fitHollywood() estimates alpha and theta back. (The book's
finite-population regime, alpha < 0, isn't supported.)

**Arguments**

- `edges`: how many edges (interactions) to generate, at least 1
- `alpha`: 0 <= alpha < 1 (default 0.5): sets the power-law degree tail, exponent 1 + alpha (sparse when alpha > 1/2)
- `theta`: more than -alpha (default 1): larger makes new nodes more common early on
- `seed`: seed for the random generator (default 0)
- `layout`: true (default) lays out the new graph; false skips it

Example: makeHollywood(500, alpha=0.5, theta=1)

### `makeHybridGrowth(n, m=4, randomShare=0.5, seed=0, layout=True)`

Replaces the graph with a directed network grown as in Jackson &
Rogers (2007), "Meeting strangers and friends of friends": nodes arrive
one at a time, and each newcomer meets m_r = randomShare x m existing
nodes uniformly at random and m - m_r more among the nodes those link
to (friends of friends), and links to all of them. randomShare = 1 gives
near-exponential in-degrees; towards 0, meeting through links favours
the well linked and the in-degrees approach a power law (preferential
attachment). A fractional m_r is rounded up or down at random so it
averages right; with m_r = 0 the newcomer still meets one node at random
to search from, without linking to it. Growth starts from m + 1 nodes
all linked to each other. The field `born` gives each node's and
edge's arrival step, so revealUpTo(step) replays the growth.

```
makeHybridGrowth(2000, m=4, randomShare=0.3)
fitHybridGrowth()
```

**Arguments**

- `n`: how many nodes
- `m`: links each newcomer makes
- `randomShare`: the share of those made with nodes met at random (0 to 1); the rest go to their neighbours
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeKronecker(initiator, k=None, seed=0, directed=None, isolates=True, layout=True)`

Replace the graph with a stochastic Kronecker graph: the initiator's
k-th Kronecker power gives each pair of nodes its edge probability.
Edges are placed one at a time as in SNAP's KronGen: about
sum(initiator)^k of them (half that many when undirected), each found
by descending k levels, choosing a cell of the initiator in
proportion to its value; repeats and self-loops are drawn again.

**Arguments**

- `initiator`: a square matrix of probabilities, or a kronFit(...) result
- `k`: the Kronecker power: size^k nodes (default: a fit's k; needed for a matrix)
- `seed`: random seed
- `directed`: true for directed edges (default: a fit's direction; true for a matrix)
- `isolates`: false leaves out the nodes no edge reached (a fitted graph was padded with isolated nodes up to a power of the initiator's size, so this is closer to compare)
- `layout`: false skips laying out the new network

Example: makeKronecker([[0.9, 0.5], [0.5, 0.1]], 8) (2^8 nodes)

### `makeLFR(n=250, tau1=2.5, tau2=1.5, mu=0.1, degree=10, maxDegree=None, minCommunity=20, seed=0, layout=True)`

Replace the graph with a Lancichinetti-Fortunato-Radicchi benchmark
network: power-law degrees and community sizes, with a share of each
node's edges leaving its community (Newman, Networks, section
14.6.2). The node field `community` holds the planted groups (0 =
largest), to compare with what an algorithm finds:
compareClusters(louvain_class, community).

**Arguments**

- `n`: how many nodes
- `tau1`: the exponent of the power-law degrees
- `tau2`: the exponent of the power-law community sizes
- `mu`: the share of each node's edges leaving its community: near 0 gives obvious communities; past about 0.5 they stop being communities at all
- `degree`: the mean degree
- `maxDegree`: the largest degree (default: no cap set)
- `minCommunity`: the smallest community size
- `seed`: random seed. The construction fails for some seeds, so up to ten seeds from this one are tried, the same ones every time; if all fail, try larger communities or a lower mu
- `layout`: false skips laying out the new network

### `makeMAG(n, mu=None, thetas=None, seed=0, directed=None, layout=True)`

Replace the graph with a Multiplicative Attribute Graph: each node
gets binary attributes and each pair is linked with probability the
product over attributes l of thetas[l][a][b], a and b being the two
nodes' values. The attributes are kept as node fields mag0, mag1, ...
(colorize(mag0)). Sampled exactly, pattern by pattern.

**Arguments**

- `n`: how many nodes; or a magFit(...) result, which gives mu and thetas: makeMAG(fit) or makeMAG(fit, n)
- `mu`: for each attribute, the probability it is 1, a list (with a fit as the first argument, this is n; default: the fitted graph's size)
- `thetas`: for each attribute, a 2 x 2 matrix of link probabilities by the two nodes' values
- `seed`: random seed
- `directed`: true for directed edges (default: the fit's direction, else false)
- `layout`: false skips laying out the new network

Example: makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])

### `makeNicheModel(species=30, connectance=0.15, seed=0)`

Build a food web with the niche
model (Williams and Martinez 2000), which reproduces the structure of
real food webs well: each species has a niche value (0..1) and eats
every species whose niche falls in a range below its own. Edges run
from food to eater; nodes get `niche` and `range`. Species left
without any link are dropped.

**Arguments**

- `species`: how many species to start with
- `connectance`: links / species^2, typically 0.05-0.3
- `seed`: random seed; another value gives a different web

Example: makeNicheModel(30, 0.15)

### `makePriceModel(n, c=3, a=1.0, seed=0, layout=True)`

Replace the graph with a citation network grown by Price's model
(Newman, Networks, section 13.1): papers arrive one at a time, and
each cites earlier papers chosen with probability proportional to
in-degree + a, so the much-cited get cited more (cumulative
advantage). The in-degrees end up with a power-law tail of exponent
2 + a/c. Uses Newman's fast method: with probability c/(c + a) copy a
citation made by a random earlier paper, otherwise pick a paper
uniformly. Edges point from citing to cited. The field `born` gives
each node's and edge's arrival step (paper k arrives at step k), so
revealUpTo(step) replays the growth.

**Arguments**

- `n`: how many papers (nodes)
- `c`: citations per paper (on average, when not a whole number)
- `a`: the head start every paper gets: higher a weakens the rich-get-richer effect
- `seed`: random seed
- `layout`: false skips laying out the new network

### `makeRandomBipartite(n1, n2, m=None, p=None, seed=0, layout=True)`

Makes a random two-mode network (SNAP's GenRndBipart): nodes a0, a1, ...
on one side and b0, b1, ... on the other. Nodes get `kind` (1 for the
a's, 2 for the b's, as makeFromPajek does for two-mode files), ready for
bipartiteLayout(kind), project(kind, 1) or nestedness(kind): a null model
for affiliation networks such as the Southern Women (makeSample("davis")).

**Arguments**

- `n1`: how many a nodes
- `n2`: how many b nodes
- `m`: how many distinct edges, each joining an a to a b chosen uniformly at random
- `p`: instead of m: join every a-b pair independently with this probability
- `seed`: random seed
- `layout`: true draws the two sides in two rows

Example: makeRandomBipartite(20, 30, 60)

### `makeRandomPlanar(n=50, seed=None, drop=0.0)`

Makes a random planar network, replacing the current graph: start
from a triangle and repeatedly put a new node inside a randomly
chosen triangle, joined to its three corners (a random Apollonian
network). Every face is a triangle, so it has 3n - 6 edges, the most
a planar network can have; degrees are very uneven (early nodes
become hubs). It is drawn with no edges crossing.

**Arguments**

- `n`: how many nodes (3 or more)
- `seed`: any number, to get the same network again (default: a different one each time)
- `drop`: fraction of edges to remove at random, between 0 and 1, always keeping the network connected (0.3 removes about 30% of them)

Example: makeRandomPlanar(50, drop=0.3)

### `makeRandomRegular(n, k, seed=0, layout=True)`

Makes a random network in which every node has exactly k neighbors (no
self-loops or repeated edges), chosen uniformly among all such networks
(SNAP's GenRndDegK; networkx's random_regular_graph). The null model with
no degree variation at all: compare clustering or path lengths against
it.

**Arguments**

- `n`: how many nodes
- `k`: how many neighbors each node has; n x k must be even
- `seed`: random seed
- `layout`: true lays the result out when it is small enough

Example: makeRandomRegular(100, 4)

### `makeRandomTree(n=50, seed=None)`

Makes a random tree, replacing the current graph, every one of the
n^(n-2) labeled trees equally likely (decoded from a random Prüfer
sequence). Such trees are long and thin: their height grows like the
square root of n. Drawn with treeLayout from nd0.

**Arguments**

- `n`: how many nodes (1 or more)
- `seed`: any number, to get the same tree again (default: a different tree each time)

Example: makeRandomTree(50)

### `makeRMat(n, m, a=0.57, b=0.19, c=0.19, d=0.05, seed=0, directed=True, layout=True)`

Makes an R-MAT graph (Chakrabarti, Zhan & Faloutsos 2004; ported from
SNAP): each edge is placed by splitting the adjacency matrix into four
quarters again and again, going into the top-left with probability a,
top-right b, bottom-left c and bottom-right d, until one cell is left.
Uneven a, b, c, d give heavy-tailed degrees, communities within
communities and a small diameter, like the web or social networks; a = b
= c = d = 0.25 is an ordinary random graph, and a larger a makes the hubs
bigger. The defaults are the paper's. a, b, c, d are rescaled to add up
to 1. As in SNAP, each level's probabilities get a little random noise
(smoothing the degree distribution). The matrix is 2^k wide for the
smallest 2^k >= n; draws outside the n nodes, self-loops and repeats are
thrown away and redrawn, so you get exactly n nodes and m distinct edges.
Up to about a million edges in a few seconds.

**Arguments**

- `n`: how many nodes
- `m`: how many edges
- `a`: the chance of the top-left quarter (default 0.57)
- `b`: the chance of the top-right quarter (default 0.19)
- `c`: the chance of the bottom-left quarter (default 0.19)
- `d`: the chance of the bottom-right quarter (default 0.05)
- `seed`: random seed
- `directed`: true makes directed edges, false undirected
- `layout`: true lays the result out when it is small enough

Example: makeRMat(1000, 5000)

### `makeSnapshots(time=None, step=None, steps=10, window=None, rule='any', start=None, end=None)`

Turn timestamped data into saved states, one per step of time, ready
for layoutStates, stateGallery, morph and trackCommunities. Each state
is saved under its time and shows only what is there then (the rest
hidden); the graph is left showing the last one. Returns the state
names. With no time field it slices the ranges (addRange) read as
spells [onset, terminus), as ndtv's slice.par: the state at t shows
what is on at t, or with window= what is on in [t, t + window).

**Arguments**

- `time`: an edge field (each edge happens at its time; a node is there from its first edge) or a node field (an edge once both its ends are). Default: the nodes' and edges' ranges as spells (an edge shows when both its ends do; elements without ranges always show)
- `step`: the time between states (a number, or for dates a number of days or "12h", "2w", "3mo", "1y"). Default: even steps from the first time to the last (over ranges: each time something starts or ends, up to steps of them)
- `steps`: how many even steps, when step isn't given
- `window`: how long an edge stays after its time (same units as step): window=step gives disjoint slices; None keeps everything so far (a growing network). A node shows while it has an edge in the window (or, for a node field, its time is in it). Over ranges: how far each slice reaches after its time (ndtv's aggregate.dur); None takes the moment itself
- `rule`: over ranges with a window: "any" shows what is on at some time in the slice, "all" only what is on throughout it
- `start`: over ranges: the first state's time (default: the first onset)
- `end`: over ranges: no state at or after this time (default: the last terminus)

Example: makeSnapshots(year); makeSnapshots(step=1, window=3, rule="all")

### `match(pattern, without=None, limit=10000, distinct=True, **conditions)`

Finds every place a pattern occurs, as in Cypher's MATCH. Each name in
the pattern can take a condition, given as name=condition after the other
arguments: a set (dept == 'dept4', freq > 100, v1) or a function of the
element. Different names are different nodes. Returns the matches (each
a set of its nodes and edges, with the names as attributes: m[0].a); m.a
is everything bound to a, so m.a.color = red.

```
match("(a)-[r]-(b)", a=dept == 'dept4', b=dept == 'dept9', r=freq > 100)
match("(a)-(b)-(c)-(a)")                       triangles
match("(a)-(b)-(c)", without="(a)-(c)")        open triads
```

**Arguments**

- `pattern`: ASCII art: nodes in parentheses, (a) or (), joined by - (any direction), -> or <-, with a name in brackets for an edge you want to refer to: -[r]-, -[r]->. Commas join chains, "(a)-(b), (a)-(c)"; a name used twice is the same node
- `without`: a pattern over the same names that must not also occur
- `limit`: the most matches to return (default 10000)
- `distinct`: true counts the same nodes and edges matched in another order once; false keeps both

### `matchClusters(field1, field2, contingency=False)`

Pairs each community of the first result with its best match in the
second: the group sharing the most members by Jaccard (shared / either),
the share of the community it holds, and how many groups of the second
it is spread over (1 = kept whole). Low Jaccard marks communities the
two results disagree on; a community over many pieces was split. Works
with a field of known groups (dept) too.

**Arguments**

- `field1`: the first node field of groups
- `field2`: the second node field of groups
- `contingency`: true gives the cross table instead: a row per group of the first, a column per group of the second, counting nodes in both

Example: matchClusters(louvain_class, infomap_class)

### `maxBiclique(field, by='nodes')`

Finds a largest biclique: nodes from each side such that every one is
linked to every one on the other side (both sides non-empty). Returns its
nodes and edges.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `by`: "nodes" maximizes the number of nodes, exactly (Konig's theorem, one matching per edge); "edges" maximizes the number of links, by a heuristic over the common partners of pairs of nodes (the exact problem is NP-complete)

Example: maxBiclique(kind)

### `mergeNodes(*nodes, name=None)`

Merges nodes that are the same entity into the first: every edge of the others moves to it
(parallel edges are combined, adding their weights; edges between the
merged nodes disappear), empty fields of the kept node are filled
from the others, `aliases` records the other names and labels, and
`merged` counts the nodes it stands for. One undo step. Also takes a
set or a list of pairs from findDuplicates (each pair merged).

**Arguments**

- `name`: the name of the node to keep (one of those merged), instead of the first

Example: mergeNodes(a, b)

### `messageTime(t)`

Shows the messages as they are at a moment in time (paused).

**Arguments**

- `t`: the time, in seconds

### `metaLayout()`

metaLayout() places each class of a meta-network (see metaNetwork)
in its own band, ordered to reduce crossings (multipartiteLayout by
the class field, as rows).

### `metaMatrix(rows, cols, relation=None, weight=None)`

Returns (matrix, row nodes, column nodes): the ties between two classes of
a meta-network (see metaNetwork) as a numpy matrix, a row per node of the
first class and a column per node of the second, in graph order.
Undirected ties count both ways, directed ones from the row's node to the
column's.

**Arguments**

- `rows`: the class whose nodes are the rows, e.g. "agent"
- `cols`: the class whose nodes are the columns, e.g. "task"
- `relation`: count only ties with this `relation` (default: every tie except the ones composeNetworks() derived)
- `weight`: edge field whose values add up in each cell (default: each tie counts 1, so repeated ties add up)

Example: M, agents, tasks = metaMatrix("agent", "task"); M.sum(axis=1) is each agent's number of tasks

### `metaNetwork(field='nodeclass')`

Treats the graph as an ORA meta-network: a node field says each node's
class (any values; ORA's are agent, organization, knowledge, resource,
task, event, location and belief). A tie's type follows from its ends'
classes; an edge field `relation` tells apart several networks between the
same classes. Prints and returns the classes with their node counts and
each pair of classes (and relation) with its ties and density; the field
is remembered (and saved with the session) for metaMatrix,
composeNetworks, addTwoMode, metaStyle and metaLayout.

**Arguments**

- `field`: node field holding each node's class

### `metaStyle()`

metaStyle() colors and shapes the nodes by class (see metaNetwork):
ORA's classes always get the same look (agent blue circles, task
teal hexagons, knowledge green diamonds, resource red triangles, ...),
other values the next distinct colors and polygons, with a legend.

### `minCostFlow(source, target, amount, capacity='capacity', cost='weight', name='flow')`

Finds the cheapest way to send an amount from source to target.
Direction is followed for directed edges; an undirected edge can carry
flow either way. Returns the total cost (an error if the amount can't
get through).

**Arguments**

- `source`: the node the flow starts at
- `target`: the node it goes to
- `amount`: how many units to send
- `capacity`: the edge field holding how much each edge can carry (missing or empty = unlimited)
- `cost`: the edge field holding the cost per unit (missing = 1)
- `name`: the edge field to store each edge's flow in

Example: minCostFlow(source, target, 100)

### `missingData(measure='degree', kind='nodes', shares=None, trials=100, seed=0, show=True)`

Asks how much a measure can be trusted when some of the network is
missing, as archaeological networks always are (Brughmans and Peeples,
Archaeological Network Science, chapter 5; Borgatti et al. 2006): it
removes a random share of the nodes or edges, computes the measure again,
and compares the surviving nodes' values with the full network's by rank
correlation (Spearman's rho: 1 = the same order, 0 = none of it). Returns
a table (missing, mean rho and the 5th and 95th percentiles). The graph
isn't changed.

**Arguments**

- `measure`: a node field (betweenness, pagerank, coreness, ...) or "degree"
- `kind`: what goes missing: "nodes" or "edges"
- `shares`: the shares removed, a list (default 0.1, 0.2, ... 0.9)
- `trials`: how many random removals at each share (default 100)
- `seed`: random seed
- `show`: true plots the table

Example: missingData(betweenness)

### `model(formula)`

A model formula kept for later: inside model(...) and the formula
arguments of ergm, tergm, ergmStats, ergmGOF and simulateERGM, names
are statnet's terms (degree is the term degree(k), not the field;
inside a term's parentheses names are fields again). Formulas add
(m + mutual) and drop terms (fit.model - mutual), as R's update();
printed, a formula reads back the same: ergm(str(m)) is ergm(m).
Outside a model call, write a term as ergm.gwesp(0.5).

**Arguments**

- `formula`: the terms joined by +, or a formula string

Example: m = model(edges + nodematch(club))

### `modularityVitality(field, weight=None, name='vitality')`

How much each node adds to the modularity of a grouping (Magelinski,
Bartulovic & Carley 2021, ORA's hub and bridge modularity vitality):
modularity with the node minus modularity without it (and its ties), the
grouping unchanged. Positive: a hub that holds its group together;
negative: a bridge whose ties cross groups (removing it makes the groups
clearer). Direction is ignored. Stored and returned, with .modularity.

```
modularityVitality(dept)
lowest(vitality, 5)        # the strongest bridges
```

**Arguments**

- `field`: the node field of groups
- `weight`: an edge field of tie weights (default: each tie 1)
- `name`: the node field to store it in (default vitality)

### `moduleRoles(modules, weight=None)`

Gives each node's role in a network of modules (Guimera and Amaral 2005),
as used to find the hubs of brain networks: module_z, how much more
connected the node is within its own module than its module-mates (a
z-score), and module_participation, how evenly its links spread over
modules (0 = all in its own). The field module_role names the role:
"provincial hub" (z >= 2.5, most links at home), "connector hub" (z >=
2.5, links spread over modules), "connector" (not a hub, but P > 0.62)
or "peripheral".

**Arguments**

- `modules`: a node field of module labels (from a clustering, e.g. louvainClusters())
- `weight`: an edge field of link strengths (default: each link counts 1)

Example: moduleRoles(community)

### `motifCensus(size=3, trials=20, seed=0, directed=None)`

Count every connected pattern of a few nodes in the network, as
induced subgraphs, and compare each count with randomized copies that
keep every node's degree (edge swaps): z = (count - random mean) /
random sd. A large positive z marks a motif, a pattern far more common
than chance (Milo et al. 2002). Counting by igraph's RAND-ESU. Motif
ids are igraph's isomorphism classes; undirected patterns are named
(open triad, triangle; for 4 nodes star, path, tailed triangle, cycle,
diamond, clique). showMotifs() draws every pattern with its count.
Pointing at a count shows the nodes taking part in that pattern when
there are at most 200,000 patterns. Returns a row per pattern.

**Arguments**

- `size`: nodes per pattern: 3 or 4 (up to 6 in undirected networks)
- `trials`: how many randomized copies to compare with
- `seed`: random seed for the randomized copies
- `directed`: true or false counts directed or undirected patterns (default: follows the graph)

### `motifClusters(motif='triangle', count=2, name='motif_class')`

Split the network where it cuts the fewest
motifs rather than the fewest edges (Benson, Gleich & Leskovec,
Science 2016). Each pair of nodes is weighted by the number of motif
instances containing both; the Fiedler vector of that weighted graph's
normalized Laplacian orders the nodes, and the prefix of lowest motif
conductance (motifs cut / motifs touching the smaller side) is one
cluster. Nodes in no instance get -1; if the motifs fall into separate
pieces those are split first (conductance 0). Writes a categorical
node field (0 = the largest cluster), prints each cluster's size and
motif conductance and returns the clusters. Up to 5000 nodes in
motifs (a dense eigendecomposition).

**Arguments**

- `motif`: "edge" (ordinary spectral clustering), "triangle" (direction ignored), or the directed three-node motifs "M1".."M13" of the paper (M1 the cycle a->b->c->a, M4 the all-reciprocal triangle, M5 the feed-forward loop a->b, b->c, a->c; M8..M13 are open wedges) and "bifan" (a->c, a->d, b->c, b->d). Arrows must match exactly (an undirected edge counts as reciprocal)
- `count`: how many clusters: above 2 bisects again, each time the cluster with the most motif volume (recursive bisection, not k-means)
- `name`: name of the node field for the cluster numbers

Example: motifClusters("triangle")

### `multiEdges(style='fan', order=None, at=None, maxSpread=0.4, expand=None)`

Sets how several edges between the same two nodes are drawn; the edges
themselves don't change (groupEdges() merges them in the data).
multiEdges() goes back to the default. Styles:

```
"fan"      curves spreading out (the default), at most maxSpread of
           the edge's length to each side; self-loops nest
"lanes"    straight lines side by side, like rail tracks
"merge"    one edge per pair: as wide as its edges together, in
           their most common color; the hover tip counts them
"stripes"  one band per pair made of each edge's color and width
           (color by kind first to see the mix)
"badge"    one edge with the number of edges in a bubble
"ticks"    one edge with a tick per member, placed along it by at=
```

**Arguments**

- `style`: "fan", "lanes", "merge", "stripes", "badge" or "ticks"
- `order`: edge field: edges with the same value go in the same lane on every pair (fan, lanes, stripes) (default: none)
- `at`: for "ticks", a number or date edge field placing each tick along the edge, earliest at the source end
- `maxSpread`: for "fan", how far the curves spread to each side, as a share of the edge's length (above 0, at most 1)
- `expand`: for the merged styles, "click" opens a merged pair into a fan on click, "hover" while the pointer is on it (default: never)

### `myersonValue(value='pairs', samples=None, seed=0, name='myerson')`

Shares out what the network produces fairly, by Myerson's (1977)
value: a group of nodes produces the sum of v(C) over the connected
pieces C it forms using only links among themselves, and each node gets
its Shapley value in that game: its average extra contribution over
every order in which the nodes could arrive. Nodes that hold the
network together get more. Exact (every coalition) up to 16 nodes,
estimated from random orders above that. Stores the node field and
returns {node: value}, highest first, with .exact and .total (the values
add up to it).

```
myersonValue()
myersonValue("size")
myersonValue(lambda c: len(c) ** 1.5, samples=5000)
```

**Arguments**

- `value`: what a connected piece C produces: "pairs", its connected pairs |C|(|C|-1)/2; "size", |C|^2; or a function given the list of C's nodes that returns a number
- `samples`: the random orders to average over (default 2000); given, they are used even for 16 nodes or fewer
- `seed`: random seed for the orders
- `name`: the node field for the result

### `ncpPlot(seeds=50, alpha=(0.1, 0.01, 0.002), maxSize=None, seed=0)`

Draw the network community profile (Leskovec, Lang,
Dasgupta & Mahoney 2009): for every group size k, the lowest
conductance (edges leaving / edges touching the group; low = well
separated) of any group of k nodes found, on log-log axes. Groups come
from personalized PageRank sweeps (as localCommunity) started at
random nodes, so it is an estimate from above. Reading it: a curve that falls with size
means ever larger, ever better communities (as in a grid or a
well-clustered network, minimum near the cluster size); a dip at small
sizes followed by a rise, typical of large social and information
networks, means there are small well-separated communities (tens to
a hundred nodes) but no large ones -- big groups are no better
separated than random ones. The minimum is marked. Only the largest
connected piece is used (Leskovec et al. do the same). Prints the best
groups at the five lowest-conductance sizes (linked) and returns rows
of size, conductance and, for those five, the nodes. Direction is
ignored.

**Arguments**

- `seeds`: how many random nodes to start sweeps from
- `alpha`: the jump-back chance for the sweeps, one value or a list (each between 0 and 1; smaller reaches further)
- `maxSize`: the largest group size to plot (default: half the nodes)
- `seed`: random seed for picking the start nodes

### `nestedness(field, rows=None, method='nodf', weight=None, nulls=0, seed=0, show=True)`

Measure how nested a two-mode network is: in a nested
plant-pollinator network, the specialists interact with subsets of the
species the generalists interact with. The methods:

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

With nulls, returns {"value", "null", "z", "p"}: p is the share of
random networks at least as nested.

**Arguments**

- `field`: node field saying which side each node is on
- `rows`: the field's value for the side that makes the rows (default: the first value)
- `method`: "nodf", "wnodf", "temperature" or "spectral" (above)
- `weight`: edge field holding the weights, for "wnodf"
- `nulls`: how many random networks to compare with, each keeping every node's number of partners (curveball swaps; weights shuffled over the new links for wnodf); 0 skips the comparison
- `seed`: random seed for the random networks
- `show`: false skips the printed summary

Example: nestedness(kind, nulls=100)

### `netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60, tween=0.4)`

Animates network hypothetical outcome plots (Zhang, Adar & Hullman
2021): when each edge exists only with some probability, it samples
realizations (each edge kept independently with its probability) and
shows them one after another, so you judge uncertainty by how often
things appear: an edge, a path, an isolate, a community. Stores
hops_stability (0..1: how many realizations a node stays linked to and
in a community with its most constant partner) and hops_frequency (the
share of realizations an edge is in). Follows the authors' R code and
graphlayouts' layout_as_dynamic. Returns the animation: .play(),
.pause(), .show(k), .stop() (puts the graph back), .alpha, .speed, and
.values(f) for a statistic's distribution, e.g. h.values(nx.density).

**Arguments**

- `probability`: each edge's probability: an edge field (or its name), a number, or a function of an edge (default: a field named probability, prob or p, or weight if it lies between 0 and 1)
- `samples`: how many realizations to draw (default 100)
- `alpha`: anchors the layout: each realization's stress layout is blended with a reference layout of the average distances, (1 - alpha) * own + alpha * reference (0: each on its own, 1: nodes never move; default 0.5)
- `speed`: seconds per realization (default 0.5)
- `seed`: seed for the sampling (default 0)
- `communities`: true (default) colors Louvain communities matched across realizations, so the same community keeps its color (Tableau 10)
- `hulls`: "hull", "blob" or "bubble" also draws that shape around each community (default: none)
- `length`: scale of the layout: pixels per unit of average distance (default 60)
- `tween`: the share of each realization's time spent changing to it (default 0.4): vanishing edges fade out, nodes glide, new edges fade in, so it's clearer what changed; 0 jumps, as the authors' prototype did

### `netSimulator(sizes=(100, 250, 500, 1000), reps=20, seed=0)`

Asks how many people the last makeFromPartialCorrelations network needs
(bootnet's netSimulator): it treats that network as the truth, draws data
sets of each size from it (normal data, cut at the observed thresholds
when the columns are ordinal) and re-estimates them the same way. Prints
and returns, per size, the mean sensitivity (true edges found),
specificity (absent edges left out) and correlation of estimated with true
edge weights. Gaussian methods only.

**Arguments**

- `sizes`: the numbers of people to try
- `reps`: how many data sets to draw at each size
- `seed`: random seed

### `networkDensity(events, bandwidth, kernel='quartic', method='equal', x='x', y='y', length=None, name='kde', count=10)`

Estimates how densely events (crashes, crimes, shops) lie along a
street network, measuring distance along the streets rather than as
the crow flies (network kernel density). Each event is snapped to the
nearest edge. Stores events per unit length in an edge field (its mean
along the edge) and a node field of the same name (the value arriving
at the node); returns a table of the densest edges.

**Arguments**

- `events`: a list of (x, y) points, rows with x and y columns, or a CSV file name
- `bandwidth`: how far, along the network, an event's influence reaches, in the same units as the positions
- `kernel`: "quartic", "epanechnikov", "triangle" or "uniform"
- `method`: "equal" (Okabe et al. 2009) splits the kernel evenly at every junction, so each event adds exactly one to the total (except mass lost at dead ends); "simple" (Xie and Yan 2008) uses the shortest network distance unsplit, which over-counts near junctions
- `x`: the node field holding x positions (lon for map data)
- `y`: the node field holding y positions (lat for map data)
- `length`: an edge field holding each edge's length, e.g. km (see geoDistance); default: the straight line between its ends
- `name`: the edge and node field to store the density in
- `count`: how many of the densest edges to return

Example: networkDensity("crashes.csv", 300) >> table

### `networkK(events, distances=None, simulations=99, seed=0, x='x', y='y', length=None)`

Asks whether events cluster along a network at each distance, by
Okabe and Yamada's network K-function: K(t) is the network length
times the share of event pairs within network distance t. It compares
K with sets of the same number of points spread at random along the
network, whose lowest and highest K make the envelope: K above it
means clustered at that distance, below it dispersed. Up to 3000
nodes. Returns a table of distance, K, low, high and pattern
("clustered", "random" or "dispersed").

**Arguments**

- `events`: the events, as in networkDensity
- `distances`: a list of distances, or a number of evenly spaced steps up to half the largest distance between two events (default: 10 steps)
- `simulations`: how many random sets of points make the envelope
- `seed`: random seed for the random points
- `x`: the node field holding x positions, as in networkDensity
- `y`: the node field holding y positions, as in networkDensity
- `length`: an edge field holding each edge's length, as in networkDensity

Example: networkK("crashes.csv", [100, 200, 400, 800], simulations=199) >> table

### `networkRegression(y, predictors, model='lag', weight=None, normalize=True, errors=None)`

Regress a node field on other numeric node fields while letting
nodes influence their neighbours (a network autocorrelation model).
W[i, j] is the tie from i to j: on directed graphs a node is
influenced by those it points to. Nodes missing a value are left out,
with their ties. Fitted by maximum likelihood; prints and returns
coefficients with standard errors, z and p, rho/lambda, sigma²,
log-likelihood, AIC and a likelihood-ratio test against ordinary
regression.

**Arguments**

- `y`: the numeric node field to explain
- `predictors`: a list of numeric node fields to explain it with
- `model`: "lag" (network effects): y = rho W y + X b + e, where W y is the average of a node's neighbours' y; rho > 0 means nodes resemble those they are tied to beyond what the predictors explain. "error" (network disturbances): the errors are correlated through the ties instead (lambda). "both" fits both terms, which are hard to tell apart with one W, so give the error term its own ties with errors= (the model R's sna::lnam fits with W1 and W2)
- `weight`: edge field to use as tie strengths (default: every tie 1)
- `normalize`: false keeps raw sums of neighbours instead of averages (rows of nodes with no ties stay zero)
- `errors`: the ties that carry the error term ("error" and "both" models; default: the same as the lag term): "edges", an edge field (as tie strengths), the name of another graph of the session (nodes matched by name) or a matrix (communication(...), readMatrix(...)); normalize applies to it too

Example: networkRegression(wealth, [degree], model="lag"),
networkRegression(wealth, [degree], model="both", errors="friends")

### `networkStability(boots=200, seed=0)`

Asks how far the last makeFromPartialCorrelations network can be trusted,
by redoing it on resampled people (Epskamp, Borsboom & Fried 2018). Each
edge gets `low` and `high`, the middle 95% of its pcor over the resamples
with replacement, and `kept`, the share of resamples in which it appears.
Then as many subsamples drop 5% to 75% of the people, and the
correlation-stability (CS) coefficient of strength and expected influence
is the largest share that can go while, in 95% of the subsamples at that
share, the centralities still correlate at least 0.7 with the full
network's. Read CS above 0.5 as stable and below 0.25 as not to be
interpreted. Returns {"strength": cs, "expected influence": cs};
differenceTest() then uses the resamples. It refits the network 2 x boots
times: seconds for ten variables with glasso, longer for many variables,
polychoric correlations, ising or mgm.

**Arguments**

- `boots`: how many resamples (and as many subsamples)
- `seed`: random seed

### `ninverse(seq)`

All nodes not in seq.

**Arguments**

- `seq`: a node or a set or list of nodes

### `nodeAnova(y, group, permutations=1000, seed=0)`

Ask whether a numeric node field differs between groups (one-way
analysis of variance). The F statistic's p-value comes from shuffling
y among the nodes. Returns the group means, the share of variance the
groups explain (r2, also as eta2, the name in sport and psychology
papers) and {"F", "nullMean", "range95", "p", "permutations"}.

**Arguments**

- `y`: the numeric node field to compare
- `group`: the node field whose values are the groups
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: nodeAnova(betweenness, dept)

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

### `nodeRegression(y, predictors, permutations=1000, seed=0, logistic=False)`

Regress a numeric node field on others (ordinary least squares).
p-values come from shuffling y among the nodes, as UCINET's
node-level regression does. Nodes missing a value are left out.
Prints and returns the coefficients, standardized coefficients,
p-values and R².

With logistic=true, y is a 0/1 outcome and the model is a logistic
regression fitted by maximum likelihood, reported as SAS PROC
LOGISTIC and R's glm do: coefficients with standard errors, Wald z
and p, odds ratios, log-likelihood, AIC and McFadden's R². Those
p-values come from the normal distribution, not from shuffles, so
permutations and seed are not used. When a predictor separates the
0s from the 1s perfectly the estimates have no finite value; the
result then carries a "note" and no standard errors or p-values.

**Arguments**

- `y`: the numeric node field to explain (0/1 or true/false when logistic)
- `predictors`: a list of numeric node fields
- `permutations`: how many shuffles for the p-values
- `seed`: random seed, for repeatable results
- `logistic`: true fits a logistic regression for a 0/1 y

Example: nodeRegression(betweenness, [degree, age]),
nodeRegression(fights, [female, grade], logistic=true)

### `nodeTTest(y, group, permutations=1000, seed=0)`

Compare the mean of a numeric node field between two groups. Nodes
in a network aren't independent, so the p-value comes from shuffling
y among the nodes (as UCINET's node-level t-test). Returns the two
means and {"difference" (first minus second), "nullMean", "range95",
"p", "permutations"}.

**Arguments**

- `y`: the numeric node field to compare
- `group`: a node field with exactly two values
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: nodeTTest(degree, gender)

### `oddCycle()`

oddCycle(): the nodes and edges of a short cycle of odd length, the
proof that the graph isn't two-mode (an empty set if it is).

### `offspring(cases=None, show=True, name='offspring')`

Reads a transmission tree (directed edges from infector to infected) and
counts how many each case infected (its outdegree). Returns them with R
(the mean), the dispersion k of a negative binomial fitted to them (small
k, below 1: a few superspreaders cause most transmission), the share who
infected no one, and the share of transmissions caused by the top 20% of
cases.

**Arguments**

- `cases`: only these cases, e.g. offspring(onset < 28); their infections count wherever they lead (default: all nodes)
- `show`: true prints the numbers and charts the counts
- `name`: the node field for each node's count (default offspring)

### `oneSidedLinks(flow='two-way', cost=0.5, steps=200, seed=0, show=True)`

Networks formed by one-sided links, as in Bala & Goyal (2000): a
directed edge i -> j means i formed the link and pays cost for it,
and each node gets one unit from every other node it gets information
from. Reports whether the network is a Nash network (no node can do
better by changing its whole set of links) and a strict one (each
node's links are its only best response), and each node's payoff in
the node field payoff. With steps, nodes take turns: each step one
random node switches to a best response, picked at random when there
are several (so play can leave a Nash network that is not strict),
until the network is a strict Nash network (a change undo() takes
back). Known results for costs
between 0 and 1: two-way flow settles in a center-sponsored star, one-
way flow in a wheel. Exact best responses try every set of links, up
to 12 nodes; above that only single additions and drops are tried.
Undirected edges count as sponsored by their first node.

```
oneSidedLinks(steps=0)
oneSidedLinks("one-way", cost=0.5, steps=500)
```

**Arguments**

- `flow`: "two-way": information flows both ways along a link, whoever paid; "one-way": only to the node that formed it (i gets j's information through a path i -> ... -> j)
- `cost`: the cost of each link to the node forming it (default 0.5)
- `steps`: how many turns to take; 0 only checks (default 200). Stops early at a strict Nash network (above 12 nodes, at a Nash network)
- `seed`: random seed for whose turn it is and for ties
- `show`: true prints the summary

### `openProject(filename)`

Open a project: a zip of data files and Python or Gython scripts
whose __init__.gy is the main script. Every file is unpacked into a
folder named after the zip ("work/"), then __init__.gy runs with that
folder as the working folder, so it reads its files by their names in
the zip (makeFromGDF("data.gdf"), execfile("helpers.gy"), import
helpers for .py modules). Other scripts run only if __init__.gy runs
them. Opening such a zip in the page does this.

**Arguments**

- `filename`: the project's .zip file

Example: openProject("work.zip")

### `opinionInfluence(opinion, susceptibility=0.5, mode='in', weight=None, steps=None, name=None, show=True)`

Settles opinions by Friedkin & Johnsen's (1999) model, as ORA's belief
propagation: each round every node takes a mix of its neighbors' current
opinions and its own starting one, x = A W x + (1 - A) x0. W averages the
neighbors (row-normalized, by weight if given); A is the susceptibility.
Nodes with no one to listen to keep their opinion. Runs to convergence,
or exactly `steps` rounds (then .trajectory has each round's values).
Returns the settled opinions, with .rounds and .converged. With
susceptibility 1 everywhere (DeGroot) the result also has .weights,
each node's influence on the consensus (the left unit eigenvector of
W, summing to 1), and .consensus, the weighted sum of the starting
opinions everyone ends at; these need the listening graph to be
strongly connected and aperiodic, else they are None and .note says
why.

```
opinionInfluence(score, 0.8)
opinionInfluence(score, stubborn, mode="both")
opinionInfluence(score, 0.9, steps=10)     # ten rounds, plotted
```

**Arguments**

- `opinion`: the numeric node field of starting opinions
- `susceptibility`: a number from 0 (never moves: keeps x0) to 1 (only listens: plain averaging, DeGroot), or a node field of such numbers (default 0.5)
- `mode`: whom a node listens to: "in", those with ties to it (undirected ties count both ways); "out", those it points to; "both"
- `weight`: an edge field weighting the neighbors (default: equal)
- `steps`: run exactly this many rounds (default: until the opinions settle)
- `name`: the node field for the result (default: the opinion field's name + "_settled")
- `show`: with steps, true plots each round for up to 30 nodes

### `oraStats(level=None)`

Gives ORA's measures of organizational architecture (Carley 2002, as
defined in the ORA User's Guide). Ties are read as a binary matrix: an
undirected edge is a tie each way.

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

Distances follow directed edges. Returns a dict.

```
oraStats()
oraStats(dag_level)
```

**Arguments**

- `level`: a numeric node field (dagLevel() makes one) or a root node (levels = distance from it): also gives lateral links, the share of ties between two nodes on the same level (default: none)

### `outbreaks(runs=200, seeds=1, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, immune=None, weight=None, steps=1000, large=0.1, seed=0, name='risk', show=True, waning=0.05, sigma=0.5, duration=None)`

Repeats spread() many times, because one simulated outbreak is an
anecdote. Charts the final sizes (hover a bar to see where those
outbreaks started), and returns them (.mean, .median, .large = share of
runs reaching more than `large` of the nodes).

**Arguments**

- `runs`: how many outbreaks to simulate (default 200)
- `seeds`: where each run starts: a number of random nodes, or the given nodes
- `model`: "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or "threshold", as in spread
- `beta`: the chance per step of infecting a neighbor, as in spread
- `gamma`: the chance per step of recovering, as in spread
- `threshold`: for "threshold": the share of neighbors that must be active, as in spread
- `immune`: nodes (vaccinated, isolated) that can't be infected or start an outbreak
- `weight`: an edge field that makes long contacts riskier (see spread)
- `steps`: the most steps a run may take (default 1000)
- `large`: the share of the nodes an outbreak must pass to count as large (default 0.1)
- `seed`: random seed
- `name`: the node field for each node's share of runs it was reached in (default risk)
- `show`: true charts the final sizes
- `waning`: for "SIRS": the chance per step that immunity wears off
- `sigma`: for "SEIR": the chance per step that an exposed node becomes infectious
- `duration`: make every infection last exactly this many steps instead of recovering with chance gamma (default: use gamma)

Example: outbreaks(500)

### `overloadCascade(seeds=1, alpha=0.2, name='failed', show=True)`

Runs a Motter-Lai cascade (2002), the model of blackouts in power grids:
each node's load is its betweenness (how many shortest paths pass through
it) and it can carry (1 + alpha) times its starting load. The seed nodes
fail; loads are recomputed on what's left, and every node now over its
capacity fails too, until none is. Returns {"failed": count, "share": of
all nodes, "steps": , "largest": largest piece share left, "history":
[(step, failed so far, largest share)]}. The graph isn't changed.
Recomputing betweenness each step costs about n x m: up to a few thousand
nodes.

**Arguments**

- `seeds`: the nodes that fail first, or a number to fail that many of the most loaded (default 1)
- `alpha`: spare capacity, 0 or more (default 0.2)
- `name`: the node field for the step at which each node failed (0 = the seeds; default failed)
- `show`: true prints each step and the outcome

### `overviewMap(on=True)`

Show a small map of the whole graph in the bottom-right corner, with
a box around the part in view: click or drag in it to move there,
scroll over it to zoom. The browser remembers the choice (also View →
Overview map).

**Arguments**

- `on`: true shows the map, false hides it

### `pairwiseStability(model='connections', delta=0.5, cost=0.2, steps=0, seed=0, show=True, alpha=None, gamma=1.0, c0=None)`

Checks whether anyone wants to change the network, as in Jackson &
Wolinsky's (1996) strategic network formation: a network is pairwise
stable when no node gains by cutting one of its links and no two
unlinked nodes would both like a link between them (one strictly, the
other at least weakly). Also gives the network's total value, the most
valuable (efficient) network for this many nodes, and the price of
anarchy (efficient / actual value). Stores each node's payoff in the
node field utility. With steps, players act: each step makes one
improving cut or addition chosen at random (a change undo() takes back)
until the network is stable or the steps run out. "rnd" is Goyal &
Joshi's (2003) R&D network among Cournot firms: with free links the
complete network is the only stable one; with moderate costs a
dominant group forms and the rest stay isolated. Its efficient network
is found by trying every network, so only up to 6 firms (None above).

```
pairwiseStability()
pairwiseStability(delta=0.6, cost=0.1, steps=200)
pairwiseStability(model="coauthor", cost=0)
```

**Arguments**

- `model`: the payoffs: "connections", a node gets delta^d from each node d steps away and pays cost for each of its links; "coauthor", a node gets 1/n_i + 1/n_j + 1/(n_i n_j) from each coauthor j (n = number of coauthors) and pays cost per link; "rnd", firms whose links are R&D collaborations: each link cuts a firm's marginal cost by gamma, c_i = c0 - gamma deg(i); they compete in quantities (Cournot) facing price alpha - total quantity, so q_i = (alpha - n c_i + sum of the others' c_j) / (n + 1); profit is q_i^2 minus cost per link
- `delta`: for "connections": how much a link's value survives each step, between 0 and 1 (default 0.5)
- `cost`: the cost of each link to each of its ends (default 0.2)
- `steps`: the most improving changes to make (default 0: only check)
- `seed`: random seed for the changes
- `show`: true prints the summary
- `alpha`: for "rnd": the demand intercept (default c0 + gamma n^2; it must exceed c0 + gamma (n-1)(n-2) so that every firm produces in every network)
- `gamma`: for "rnd": the cost cut per collaboration (default 1)
- `c0`: for "rnd": a firm's marginal cost with no collaborations (default gamma (n-1), so costs never go below 0)

### `paramGrid(command, **params)`

List the calls for every combination of parameter values, as console
code: paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1]) gives
["bigAngleLayout(cosine=0, sine=0)", "bigAngleLayout(cosine=0, sine=1)",
...], ready for bestLayout, bestClusters or a for loop. Each keyword
is a parameter: a list of values to try, or a single value kept fixed
(iterations=500). Join grids with +. The best* tables get a column
for each parameter that varies.

**Arguments**

- `command`: the command to call, or code with arguments already: paramGrid("forceAtlas2Layout(linLog=true)", scaling=[1, 2, 5])

Example: bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3]))

### `passMotifs(chain, order, length=3, show=True)`

Counts the patterns of consecutive edges inside each chain: the edges of a
chain are put in order, and every run is labeled by who appears first: A
passes to B, then for three passes B -> A -> B is ABAB, B -> A -> C ABAC,
B -> C -> A ABCA, B -> C -> B ABCB and B -> C -> D ABCD (Gyarmati, Kwak &
Rodriguez 2014). An edge whose source is not the previous edge's target
breaks the run (the ball was lost or the log has a gap), so no pattern
spans it. Returns {pattern: count}.

**Arguments**

- `chain`: edge field whose values group edges into chains, e.g. possession
- `order`: edge field that puts a chain's edges in order, e.g. seq
- `length`: how many consecutive edges make a pattern
- `show`: true prints the counts and shares

Example: passMotifs(possession, seq)

### `pathEdges(path)`

The set of edges along a path. For each step a -> b: the edges that go
that way (undirected ones, or directed a -> b; parallel edges included),
or, if there are none, any edge joining the two. A step with no edge is
skipped.

**Arguments**

- `path`: a list of nodes (or names), in order

Example: pathEdges(["a", "b", "c"]).width = 4

### `pathfinder(weight='weight', r=inf, q=None, distances=False, name='pathfinder')`

Finds the Pathfinder network (PFNET(r, q), Schvaneveldt 1990), the
backbone used to map co-citation and co-word networks: an edge is kept
only if no path of at most q edges joins its ends more closely. Each
edge gets a true/false field; showOnly(pathfinder) shows the backbone.
Returns the kept edges. The default (r = infinity, any number of steps,
undirected) is fast on any size; other settings compare all paths and
handle up to 1000 nodes.

**Arguments**

- `weight`: the edge field to use
- `r`: how a path's length adds up: infinity = its longest step, 1 = the sum, 2 = Euclidean
- `q`: the most steps in the paths compared (default: any number)
- `distances`: false treats weights as similarities (stronger = closer, taken as distance 1/w; 0 = no tie, never kept); true treats them as distances
- `name`: the true/false edge field marking kept edges

### `paths(source, target=None, length=None, via=None, avoid=None, direction='both', k=None, weight=None, limit=1000)`

Finds paths between nodes or sets of nodes, as Cypher's variable-length
patterns and Gremlin's repeat() do. Between two sets, the shortest are
the shortest between any pair. Returns the paths, each a set of its nodes
and edges in order with .length (edges) and .cost; so paths(v1,
v40).color = red, p.shortest(), p.where(lambda p: ...), p.length.

```
paths(v1, v40)                          all shortest paths
paths(v1, dept == 'dept9', length=(2, 4))   every simple path of 2 to 4 edges
paths(v1, length=3)                     every path of 3 edges from v1
paths(v1, v40, k=5)                     the 5 shortest (k shortest paths)
```

**Arguments**

- `source`: the node or set of nodes paths start from
- `target`: the node or set of nodes they end at (default: anywhere, which needs length)
- `length`: a number of edges, or (shortest, longest), e.g. (2, 4): every simple path of that length (default: the shortest paths)
- `via`: only use these edges: a set (freq > 50) or a function of the edge
- `avoid`: keep these nodes off the path's inside (dept == 'dept1')
- `direction`: "both", or "out" to follow directed edges forward only (undirected edges always count)
- `k`: return the k shortest paths
- `weight`: an edge field read as each edge's length, for the shortest and k shortest (default: each edge 1)
- `limit`: the most paths to return (default 1000)

### `pauseDisplay(on=True)`

Stop sending changes to the graph view while you work on a large
graph: layouts stop animating (they run faster and send nothing until
they finish), and coloring, sizing and filtering update nothing on
screen. The console works as usual. View → Pause display toggles it.

**Arguments**

- `on`: true pauses; false (or the Resume button over the view) sends everything that changed in one go and fits the view if a layout asked to

### `pauseMessages()`

pauseMessages() stops the messages where they are.

### `permutationTest(measure, field, permutations=1000, seed=0)`

Compare a grouping measure with its values when the field's values
are shuffled among the nodes, the ties staying where they are: is the
grouping really tied to the network? Returns {"observed", "nullMean",
"range95", "p", "permutations"}.

**Arguments**

- `measure`: "eiIndex", "assortativity" or "modularity" (as the commands of those names)
- `field`: the node field the measure is taken over
- `permutations`: how many shuffles for the p-value
- `seed`: random seed, for repeatable results

Example: permutationTest("eiIndex", dept)

### `pivotMDSLayout(pivots=50)`

Places nodes by PivotMDS (Brandes and Pich 2006): classical scaling of
the hop distances to a set of well-spread pivot nodes, fast on large
graphs. Each connected component is laid out on its own and the
components are packed side by side.

**Arguments**

- `pivots`: how many pivot nodes to use (default 50, at least 2)

### `playMessages(speed=None, loop=None, at=None)`

Plays the messages, from where the clock is (from the start once
they've all arrived).

**Arguments**

- `speed`: playback speed (2 is twice as fast; default: unchanged)
- `loop`: true starts over at the end, false stops there (default: unchanged)
- `at`: a time in seconds to jump to first

### `plotFlow(field, states=None, count=12, title=None, side='bottom')`

Draw how the groups of a node field (communities, departments)
change across saved states, as an alluvial chart: a column per state
with a bar per group, and bands for
the nodes that go from a group in one state to a group in the next,
so splits, merges and nodes changing sides show as bands dividing and
joining. Best after trackCommunities(field), whose ids stay the same
across states. Only shown nodes count. Pointing at a bar or band
highlights its nodes.

**Arguments**

- `field`: the node field of groups; or a list of fields, e.g. [louvain_class, infomap_class, sbm_class], to compare community results instead: a column per field, in the graph as it is now, so the bands show which communities the methods agree on and which one splits or merges another's
- `states`: the saved states, in order (default: all of them; not with a list of fields)
- `count`: the most groups per column; the smallest beyond that are put together as "(other)"
- `title`: the chart's title (default: from the field)
- `side`: "bottom" opens it under the graph, below the film strip; "right" with the other charts

Example: plotFlow(community_track)

### `plotParallel(*fields, color=None, title=None)`

Draw parallel coordinates in the dock: one line per node across an
axis per numeric node field given (default: the graph's numeric
fields, up to 6), each axis scaled to its own min–max (labeled in real
values). Dragging along an axis draws a box that selects the nodes in
that range and grays the other lines; drag the box to move it, and
boxes on several axes must all hold (double-click clears one).
Pointing at a line highlights its node. Draws at most 1000 nodes (a
random sample); a brush still selects every matching node.

**Arguments**

- `color`: a node field to color the lines by (default: each node's own color)
- `title`: the chart's title

Example: plotParallel(degree, pagerank, betweenness)

### `plotScatterMatrix(*fields, title=None)`

Show a scatter plot for every pair of the numeric node fields given
(default: the graph's numeric fields, up to 4), one dot per node in
its color. Dragging a box in any cell selects the nodes in it and
grays the others in every cell (double-click clears). Draws at most
8000 dots in all (a random sample of nodes); a brush still selects
every matching node.

**Arguments**

- `title`: the chart's title

Example: plotScatterMatrix(degree, pagerank, betweenness)

### `plotSpectrum(matrix='laplacian')`

Charts the eigenvalues in order, one dot each: count the zeros of the
Laplacian to count components; a small second eigenvalue means the
network nearly splits in two.

**Arguments**

- `matrix`: "laplacian" (default), "adjacency" or "normalized", as for spectrum()

### `plotTrajectory(nodes, measure='degree', states=None, count=12)`

Chart how nodes change across saved states: a line per node through
the states. A node not shown in a state has no point there.

**Arguments**

- `nodes`: a node, a list or a query
- `measure`: "degree" (its shown edges in each state) or any numeric node field as it was saved (pagerank, if you ran it before each saveState)
- `states`: the saved states, in order (default: all of them)
- `count`: the most nodes to chart (the first ones)

Example: plotTrajectory(v1)

### `plotTransmission()`

Draws the last temporalReach as a transmission timeline (tsna's
transmissionTimeline): each node reached at its arrival time (across)
and generation (hops from the source, up), with a line from the node
it got it from. Pointing at a line highlights its node.

Example: temporalReach(v1); plotTransmission()

### `plotUpset(*sets, max=40, title=None)`

Draw an UpSet plot in the dock: how many nodes (or edges) have each
exact combination of sets. Each set given is an item of a list field
(plotUpset(fruit): one set per fruit), a field of overlapping groups
such as cpm_classes ("0;2": one set per group), a true/false field, or
a query or set of elements (plotUpset(fruit, degree > 5)). Bars on top
count each combination (largest first); the dots below show which
sets make it up; bars beside count each set. Pointing at a bar or a
column of dots highlights its elements, clicking selects them
(shift-click adds), right-click gives the selection menu. Elements in
none of the sets aren't counted.

**Arguments**

- `max`: the most combinations to show
- `title`: the chart's title

### `polyominoLayout(spacing=None)`

Packs the connected components tightly around the largest (Freivalds et
al. 2001): each component's nodes and edges are drawn onto a grid of
cells and, biggest first, it goes to the place nearest the center where
its cells meet no others, so small components fill the gaps of larger
ones. Components keep their own layout and are only moved.

**Arguments**

- `spacing`: the least gap between components (default: the typical node size)

### `potentialErrors(similarity=0.5, agent='agent', task='task', knowledge='knowledge', relation=None)`

Lists agent pairs of a meta-network (see
metaNetwork) who would be expected to interact - they share a task,
or their knowledge overlaps enough - but
have no tie, where coordination may fail. Each row shows the shared
tasks, the knowledge similarity and the expertise each could get from
the other (share of what one lacks that the other knows), the
measures ORA's Potential Errors report uses. Returns a list of dicts.

**Arguments**

- `similarity`: the smallest Jaccard similarity of two agents' knowledge that counts as overlapping
- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `powerGraph(minEdges=4, show=True, name='powernode')`

Compresses the network into power nodes (sets of nodes) and power edges
(Royer et al. 2008): a power edge between two power nodes stands for all
the links between them (a biclique, or a star when one side is a single
node), and a power node joined to itself for a clique. Candidates are each
node's neighbors and the common neighbors of pairs; the power edge
covering most links not yet covered is taken, while it covers enough.
Prints the edge reduction, numbers the power nodes (a node keeps its
first) and returns one set per power edge: its nodes and the links it
covers.

**Arguments**

- `minEdges`: fewest links a power edge must cover to be taken
- `show`: true draws the power nodes
- `name`: node field to number each node's power node in

### `pShiftCount(events)`

Counts Gibson's (2003) participation shifts: how each event
follows the one before. After A -> B the next event can be B -> A
(AB-BA, turn receiving), B -> Y (AB-BY), X -> A or X -> B (AB-XA,
AB-XB, turn usurping), X -> Y (AB-XY) or A -> Y (AB-AY, turn
continuing); a repeat of A -> B is no shift. Shifts to or from the
group ("0") need events without a receiver, so they stay 0 here.
Returns {shift: count} in Gibson's order.

**Arguments**

- `events`: an edge field of times, a list of (sender, receiver, time) or a CSV file, as relationalEvents takes them

Example: pShiftCount(time)

### `publicGoodsEquilibrium(method='specialized', order='degree', start=None, delta=1.0, trials=0, seed=0, name='invests')`

Who invests and who free-rides when effort benefits the neighbours, as
in Bramoulle & Kranton's (2007) local public goods: each node wants
one unit in total from its own effort plus delta times its neighbours',
so its best effort is max(0, 1 - delta x (sum of neighbours' efforts)).
"specialized" builds an equilibrium where some invest fully and the rest
free-ride: the investors are a maximal independent set (no two
neighbours, everyone else next to one), which is a Nash equilibrium
when delta is 1. "dynamics" lets each node in turn play its best
response until no one changes. Stores each node's effort and returns
the total effort, how many invest and the share free-riding.

```
publicGoodsEquilibrium()
publicGoodsEquilibrium(order="random", trials=200)
publicGoodsEquilibrium("dynamics", delta=0.5)
```

**Arguments**

- `method`: "specialized" (investors 1, others 0) or "dynamics" (best responses in turn)
- `order`: the order nodes are taken in: "degree", lowest degree first (ties by position), or "random"
- `start`: for "dynamics": a node field of starting efforts (default 0)
- `delta`: how much a neighbour's effort substitutes for one's own (default 1)
- `trials`: for "specialized": also try this many random orders and count the distinct equilibria found and their range of total effort
- `seed`: random seed for "random" orders and trials
- `name`: the node field for the efforts

### `qapCorrelation(x, y, permutations=1000, seed=0)`

The correlation between two relations over all pairs of nodes, e.g.
qapCorrelation(freq, (dept, "same")): do frequent ties join people of
the same department? The p-value comes from relabeling the nodes of y
at random (QAP, Krackhardt 1988), which keeps each relation's
structure intact. Returns {"r", "nullMean", "range95", "p",
"permutations"}.

**Arguments**

- `x`: a relation: "edges", an edge field, another graph's name, a matrix (communication(...), readMatrix(...)), or a node field made dyadic: (field, "same"), (field, "difference"), (field, "sender") or (field, "receiver")
- `y`: the other relation, in the same forms
- `permutations`: how many random relabelings for the p-value
- `seed`: random seed, for repeatable results

### `qapRegression(y, predictors, permutations=1000, seed=0, method='dsp', logistic=False)`

Regress one relation on others over all pairs of nodes (MR-QAP),
with p-values from node permutations. Prints and returns the
coefficients, standardized coefficients (odds ratios when logistic),
p-values and R² (McFadden's when logistic).

**Arguments**

- `y`: the relation to explain, given as in qapCorrelation
- `predictors`: a list of relations, given as in qapCorrelation
- `permutations`: how many node permutations for the p-values
- `seed`: random seed, for repeatable results
- `method`: "dsp" permutes each predictor's part that the others don't explain (double semi-partialling, Dekker, Krackhardt and Snijders 2007), which stays reliable when predictors are correlated; "y" permutes y (Krackhardt 1988)
- `logistic`: true fits a logistic regression, for 0/1 ties (y counts as 1 where it is above 0)

Example: qapRegression("edges", [freq, (dept, "same")])

### `rankFromPreferences(prefs, smooth=1.0, weight=None, name='rank')`

Scores every node so that preferred nodes score higher, and nodes linked
in the network score alike (ranking on graph data, Agarwal 2006): it
minimizes the squared misses sum w (f(a) - f(b) - 1)^2 over the
preferences plus smooth x sum over edges of weight x (f(u) - f(v))^2.
Nodes without preferences get scores from their neighbors. Prints how many
preferences it keeps, and returns the field.

**Arguments**

- `prefs`: a set of directed edges (each from the preferred node; edges of another graph work by name) or a list of (better, worse) or (better, worse, weight) pairs of nodes or names
- `smooth`: how strongly linked nodes are pulled to score alike
- `weight`: edge field of network edge weights (default: none, all 1)
- `name`: node field to store the score in

### `rankIntervals(expected=True, samples=1000, seed=0, count=10)`

Gives each node the best and worst rank (1 = most central) it can have
under any centrality index that respects neighbourhood inclusion (see
dominance()): rank_best is 1 + the number of nodes that dominate it,
rank_worst is the number of nodes minus the number it dominates; tied
nodes share an interval. Prints how many nodes have a fixed rank and
returns a table of nodes by expected rank (by best rank with
expected=False).

**Arguments**

- `expected`: True also stores rank_expected, the average rank over all rankings consistent with the order (tied nodes stay side by side and get the middle of their places): counted exactly up to 16 positions, estimated above that from a random-swap Markov chain. The estimate is rough: on a few dozen nodes it is typically within half a rank, and on thousands of nodes the chain mixes slowly, so read it as a coarse ordering
- `samples`: how many draws of the Markov chain the estimate uses (default 1000)
- `seed`: random seed, for repeatable numbers
- `count`: how many nodes the returned table shows (default 10)

Example: rankIntervals(samples=2000)

### `rankNodes(name='rank', alpha=0.0, endorsements=False)`

rankNodes() places the nodes of a directed network on a ladder so that
edges mostly point the same way (Newman, Networks, section 14.7.4): the
SpringRank method (De Bacco, Larremore and Moore 2018), where each edge
i -> j is a spring pulling i one unit above j, as in dominance networks
(i beat j) or who-hires-whose-graduates (j hired from i). Returns the
field, with .agreement: the share of edges that agree with the ladder.

**Arguments**

- `name`: the node field that gets each node's rank (higher = above)
- `alpha`: above 0 pulls ranks toward 0 (useful when the network is in pieces)
- `endorsements`: true reads each edge the other way, j above i, for links, citations or votes, where pointing to someone ranks them up

### `readCluster(filename, name=None)`

Read a Pajek cluster, a list of vertex numbers, as a BOOLEAN node
field (true for its vertices) and return those nodes.

**Arguments**

- `filename`: path of the .cls file to read
- `name`: name of the new field (default: the file's name)

Example: readCluster("core.cls")

### `readMatrix(filename, label=None)`

Reads a square table of numbers (comma, tab or space separated), e.g.
functional connectivity, as a matrix over the graph's nodes. Returns a
matrix like communication() does (m.row(v), m.show(), qapCorrelation(m,
...)).

**Arguments**

- `filename`: the file to read; rows and columns match the nodes by name when the first row is a header of names, else in the graph's node order
- `label`: a name for the matrix (default: the file's name without its extension)

Example: readMatrix("fc.csv")

### `readPartition(filename, name=None)`

Add a Pajek partition as an INTEGER node field, one value per vertex
in Pajek order (pajek1, pajek2, ... for a graph from makeFromPajek).

**Arguments**

- `filename`: path of the .clu file to read
- `name`: name of the new field (default: the file's name)

Example: readPartition("groups.clu")

### `readPermutation(filename, name=None)`

Add a Pajek permutation as an INTEGER node field: each vertex's place
in an order (1 to n, each once), in Pajek vertex order, e.g. for
sortBy(order) or circleLayout(order).

**Arguments**

- `filename`: path of the .per file to read
- `name`: name of the new field (default: the file's name)

Example: readPermutation("order.per")

### `readSets(filename, item=None, set=None, where=None)`

Read a table (comma- or tab-separated) with one row per (item, set)
pair, e.g. gene,term, into {set: {items}} for enrichment().

**Arguments**

- `filename`: the table to read
- `item`: the column of items (default: the first)
- `set`: the column of sets (default: the second); a row's set may list several, separated by ";" or "|"
- `where`: keep only rows matching these columns' values, e.g. {"aspect": "process"} (default: every row)

Example: readSets("go.csv")

### `readVector(filename, name=None)`

Add a Pajek vector as a DOUBLE node field, one value per vertex in
Pajek order.

**Arguments**

- `filename`: path of the .vec file to read
- `name`: name of the new field (default: the file's name)

Example: readVector("sizes.vec")

### `reconnectEdge(edge, end, node)`

Move one end of an edge to another node, keeping its direction and
fields (it is a new edge; the old one is removed). Returns the new
edge. In Edit mode, dragging an edge's end runs it.

**Arguments**

- `edge`: the edge to change
- `end`: the end to move: one of the edge's nodes (or its name)
- `node`: the node to move it to (or its name)

Example: reconnectEdge(e, bob, jane)

### `registerTerm(name, stat, change=None)`

Adds your own ERGM term (as statnet's ergm.userterms): after
registerTerm("mindegree", f), ergm(edges + mindegree(2)) fits it,
and ergmStats, ergmGOF and simulateERGM use it too. stat(A)
gives the statistic (a number, or a list of numbers for several) of
the network with adjacency matrix A (numpy, rows and columns in the
graph's node order, symmetric if undirected); the term's arguments
follow A (a field named without quotes arrives as an array of its
values, node by node; keyword parameters with defaults become
options). Without change= each tie's effect is found by working out
stat with and without it, slow on big graphs; change(A, i, j, ...)
gives it directly: the change in the statistics when the tie i -> j
(both ways if undirected) is added to A, which lacks it. stat's
docstring is the term's help. Registering a name again replaces it.

**Arguments**

- `name`: the term's name, used in formulas
- `stat`: function(A, args...): the statistic(s) of A
- `change`: function(A, i, j, args...): the change from adding the tie i -> j (optional)

Example: registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())

### `relationalEvents(events, stats=None, covariates=None, controls=None, seed=0, ordinal=True, fixed=None, start=None, end=None, nodes=None)`

Fits a relational event model (Butts 2008): why the next event (an
email, call or message) went from this sender to this receiver rather
than any other pair. Every ordered pair of nodes that takes part in
some event could have been next; each term below raises or lowers a
pair's chance, counted over the events strictly before. Prints and
returns coefficients, standard errors, z, p and exp(coef), the factor
by which one unit of the term multiplies a pair's rate; AIC, AICc and
BIC; and, using all pairs, each event's deviance residual and rank
(1: the model's likeliest pair) and how often the likeliest pair had
the right sender and receiver.

**Arguments**

- `events`: an edge field of times (numbers or dates): the edges are the events, sender -> receiver; or a list of (sender, receiver, time); or a CSV file of sender,receiver,time rows
- `stats`: a term name or a list of them, from the table below (default: the first five)
- `covariates`: node fields: a numeric field adds "sender x" and "receiver x" terms, any other adds "same x" (1 when both ends share the value)
- `controls`: compare each event with this many pairs drawn at random instead of all n(n-1) (case-control sampling: the same coefficients with wider errors); default: all pairs, or sampling chosen for you on big data; ordinal fits only
- `seed`: random seed for the sampled pairs
- `ordinal`: true (the default) uses only the order of events; false also uses the waiting times between them (add the "intercept" term for the base rate)
- `fixed`: {term: coefficient} for terms held at a value instead of fitted
- `start`: with ordinal=false, when observation began (default: 0, or the first event when times are dates)
- `end`: with ordinal=false, when observation ended (default: the last event)
- `nodes`: who could send or receive: "all" for every node of the graph, as R's rem.dyad(n=), or a list of nodes; default: those in some event

Terms (i sends to j; counts are of the events before):

```
inertia       i has sent to j, log(1 + count)
reciprocity   j has sent to i, log(1 + count)
senderOut     i has sent, log(1 + count)
receiverIn    j has received, log(1 + count)
transitivity  how many k with i -> k -> j, log(1 + count)
PSAB-BA       the last event was j -> i: an answer (participation
              shifts after A -> B, X and Y others: PSAB-BY,
              PSAB-XA, PSAB-XB, PSAB-XY, PSAB-AY)
RRecSnd       1 / j's rank among those who sent to i, latest first
RSndSnd       1 / j's rank among those i sent to, latest first
NIDSnd        events i received / all events (NIDRec: j received;
              NODSnd, NODRec: sent; NTDegSnd, NTDegRec: both / 2)
FrPSndSnd     share of i's events sent to j
FrRecSnd      share of i's received events that came from j
              (these shares are 1/(n - 1) before there are any)
OTPSnd        sum over k of the smaller of count(i -> k) and
              count(k -> j) (ITPSnd: j -> k -> i; ISPSnd: k -> i
              and k -> j)
intercept     1 for every pair (the base rate; ordinal=false)
CovSnd(x)     node field x of i (CovRec(x): of j; CovInt(x): i's
              plus j's; CovEvent(w): edge field w of an i -> j edge)
FESnd         a term per sender but the first (FERec, FEInt)
```


Example: relationalEvents(time, stats=["CovInt(icr)", "PSAB-BA", "RRecSnd"])

### `reloadExtensions()`

reloadExtensions() loads every installed extension again: in the desktop
app it reads ~/.guess/extensions anew, so edits to the files there take effect.

### `remove(seq)`

Remove nodes and/or edges (a node takes its edges). Undo with add(...).
As in the original, a removed node's name still refers to it, so
add(name) or addNode(name) puts it back.

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `removeComplete(seq)`

Remove nodes and/or edges permanently (they cannot be re-added).

**Arguments**

- `seq`: a node, an edge, or a set or list of them

### `removeDensityMap()`

removeDensityMap() takes away the density map (densityMap()).

### `removeDisconnected()`

Remove (and return) nodes with no edges other than self loops.

### `removeEdge(e)`

Remove one edge.

**Arguments**

- `e`: the edge to remove

### `removeExtension(name, confirm=False)`

Offers to uninstall an extension (a link that does it). Its commands
go away and its code is deleted from this browser or folder.

**Arguments**

- `name`: the extension's name, as extensions() lists it
- `confirm`: true uninstalls it at once, without asking

Example: removeExtension("brokerage")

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

**Arguments**

- `node`: the node to remove

### `removeSelfLoops()`

Remove (and return) all edges whose endpoints are the same node.

### `renameNode(node, name)`

Give a node another name: the variable bob becomes robert, and a
label that was the name follows it. Refused when another node or a
command already has that name. Undo puts it back. In Edit mode, the
name field in Properties runs it.

**Arguments**

- `node`: the node to rename, or its current name
- `name`: its new name

Example: renameNode(bob, "robert")

### `report(filename=None, count=5)`

Writes a one-page summary of the graph: size, density, components,
degree distribution, path lengths, clustering, assortativity, the top
nodes by degree, betweenness and PageRank, and the communities if any
have been found (louvain_class, leiden_class, infomap_class). Returns
the Markdown.

**Arguments**

- `filename`: a .html file saves it as a web page (offered as a download in the browser), any other name as Markdown; default: printed
- `count`: how many top nodes to list for each measure

Example: report("summary.html")

### `resize(field, smallest=None, largest=None, transform=None, which=None)`

Size nodes (or edge widths, for an edge field) by a field, choosing
what suits it:

```
the scale      numbers in proportion to their value, with a sqrt or
               log transform when they are skewed (degree, pagerank);
               text, true/false and group ids evenly by rank
the sizes      from the layout: nodes between about a fifth and two
               thirds of the typical spacing between them, edges
               from 0.5 to a few units wide
```

Override any of it with the arguments.

**Arguments**

- `field`: the node or edge field to size by
- `smallest`: the smallest size (default: from the layout)
- `largest`: the largest size (default: from the layout)
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values) (default: chosen from the values)
- `which`: "width" or "height" sizes only that side of the nodes (as degree >> width); default: both

Example: resize(degree, 5, 40)
Example: resize(pagerank, transform="log")

### `resizeRandom(field, smallest, largest)`

Give each distinct value of a field a random size (or edge width,
for an edge field).

**Arguments**

- `field`: the node or edge field whose values to size by
- `smallest`: the smallest size a value can get
- `largest`: the largest size a value can get

### `resolutionSweep(resolutions=None, runs=5, seed=0, chart=True)`

Runs Louvain at a range of resolutions to show communities at every
scale, past modularity's resolution limit: for each, the number of
communities, the modularity (at resolution 1), the stability (mean NMI
between runs with different seeds; 1 = every run agrees) and the change
from the previous resolution (1 - NMI; 0 = the same communities).
Resolutions where stability is high and the change small are robust
scales; louvainClusters(resolution=r) then keeps one.

**Arguments**

- `resolutions`: a list of resolutions to try (default: 9 from 0.25 to 4, evenly spaced on a log scale)
- `runs`: Louvain runs at each resolution (default 5)
- `seed`: seed for the first run; later runs add 1, 2, ... (default 0)
- `chart`: true (default) also plots stability and communities against resolution

### `reverseEdges(seq=None)`

Turns directed edges around (Pajek's Transpose). Fields are kept;
undirected edges stay as they are. Returns the new edges; undo() turns
them back.

**Arguments**

- `seq`: the edges to turn (default: every edge)

### `ricciLayout(iterations=10, length=50)`

Lays the graph out by Ricci flow (Ni et al. 2019): each round, every
edge's length changes by its Ollivier-Ricci curvature (see the ricci
field), so bridges between groups stretch and edges inside groups shrink;
then the lengths are laid out by stress. Communities come apart, joined
by long ties. The final lengths go in the edge field ricciflow (average
1), e.g. (ricciflow > 2).color = red marks the stretched bridges.
Direction and weights are ignored; it solves one small transport problem
per edge per round, so it suits graphs up to a few thousand edges.

**Arguments**

- `iterations`: how many rounds of flow (default 10)
- `length`: pixels per unit of length (default 50)

### `richClub(normalized=True, trials=5, seed=0, show=True)`

Asks whether the well-connected nodes are densely linked to each
other: for each degree k, the rich-club coefficient is the density of
the links among nodes with degree > k. Normalized, above 1 = a rich
club (hubs prefer each other, as in airline or scientific elites),
below 1 = hubs avoid each other. Prints a table and returns
{k: value}.

**Arguments**

- `normalized`: true divides each coefficient by the same coefficient in degree-preserving random networks
- `trials`: how many random networks to average over
- `seed`: random seed for the random networks
- `show`: false skips the table

Example: richClub()

### `robustness(orders=('random', 'degree'), trials=5, seed=0, show=True, target=0.5, edges=False, measure='largest', second=False)`

Asks how the network falls apart as nodes fail: for each way of removing
nodes it gives the share of nodes still in the largest connected piece
after removing each share of them, and plots the curves. The graph isn't
changed. Returns {order: [(removed share, largest-piece share), ...]}
and prints, for each order, the robustness R (the mean largest-piece
share over all removals, Schneider et al. 2011; 0.5 at best, lower is
more fragile) and the share removed at which the largest piece drops
below `target`. Many real networks shrug off random failures but break
quickly under attack.

**Arguments**

- `orders`: a list of ways to remove nodes (or one): "random" (failures), "degree", "betweenness" or "pagerank" (attacks, ranked once at the start), "adaptive" or "adaptive degree", "adaptive betweenness", "adaptive pagerank" (ranked again as nodes go), "ci", "corehd" (as in dismantle), or a node field (highest first). With edges=true: "random", "betweenness", "adaptive betweenness" (edge betweenness) or an edge field (default "random" and "degree")
- `trials`: how many random orders "random" averages over (default 5)
- `seed`: random seed
- `show`: true prints R for each order and draws the chart
- `target`: the largest-piece share whose crossing is reported (default 0.5, half)
- `edges`: true attacks links instead of nodes, against the share of links removed
- `measure`: what is charted: "largest" (the largest piece) or "efficiency" (global efficiency, mean 1/distance over pairs, as a share of its starting value, at 40 points)
- `second`: true also charts the second-largest piece, dashed: it peaks where the network breaks apart

### `roleClusters(count=4, seed=0, name='role_class')`

Groups nodes by the part they play in the graph's structure (GraphWave
signatures, as roleEmbed, grouped by k-means): hubs with hubs, bridges
with bridges, peripheral nodes with each other, wherever they are.
Unlike communities, a role's nodes need not be connected. Returns the
roles, largest first; colorize(role_class) shows them.
similarTo(v, method="role") ranks the nodes most like one node.

**Arguments**

- `count`: how many roles (default 4; at least 2, at most the number of nodes)
- `seed`: seed for k-means (default 0)
- `name`: node field to store each node's role in, 0 = the largest (default "role_class")

### `roleEmbed(dims=8, name='role')`

Gives every node coordinates that describe its position in the graph's
structure rather than where it is: nodes playing the same part (the hubs
of different clusters, bridges, leaves on the periphery) get close
coordinates even when they are far apart. GraphWave (Donnat et al.
2018): how heat placed on a node spreads over the graph, summarized and
reduced to principal components. embed() instead puts nodes that are
near each other close together. Up to 2000 nodes; direction and weights
are ignored. Returns the fields.

**Arguments**

- `dims`: how many coordinates (principal components) to keep (default 8)
- `name`: prefix for the fields: role0, role1, ... (default "role")

### `rolxRoles(count=None, iterations=3, seed=0, name='rolx')`

Finds structural roles that explain themselves (RolX, Henderson et al.
2012, as in SNAP): every node is described by ReFeX features (degree,
edges inside and leaving its ego network, and the totals and means of its
neighbors' features, recursively, dropping near-duplicates), and those
are split by non-negative matrix factorization into roles. Each node
belongs to every role in some share: its main role is in a field (0 =
the largest role) and its shares in <name>0, <name>1, ... (0..1, summing
to 1), so pieChart([rolx0, rolx1, rolx2]) draws them. Each role is
explained by the features where its members are well above or below the
graph's average, with a tag (hub, clique member, peripheral, bridge) when
clear. Returns the roles, largest first (.explain, .memberships,
.features); colorize(rolx). Unlike roleClusters (GraphWave, hard
clusters), roles are soft and described. Direction counts only for
in/out degree.

**Arguments**

- `count`: how many roles (default: picked from 2 to 8 by minimum description length)
- `iterations`: how many rounds of recursive neighbor features (default 3)
- `seed`: random seed for the factorization
- `name`: the node field for the main role, and the prefix of the share fields (default rolx)

### `sampleGraph(n, method='forestfire', seed=0, name=None, seeds=None)`

Opens a sample of the current graph in a new tab (keeping fields,
positions and look; use() goes back) and shows how it compares with the
whole: nodes, edges, mean degree, clustering and components. Methods
(Leskovec & Faloutsos 2006):

```
"forestfire"  burn outwards from a random node, following a geometric
              number of each reached node's links (mean 2.3, ignoring
              direction), restarting elsewhere when the fire dies; the
              sample keeps the edges among the burned nodes. Best at
              keeping degree and clustering shapes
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
"snowball"    from `seeds` random people, ask each for their contacts,
              then ask those, wave by wave, until about n nodes; the
              last wave isn't asked, so ties among its members are
              missing
"ego"         random egos, each with their contacts and the ties among
              those (the ego networks a survey collects)
"traceroute"  shortest paths from `seeds` random sources to random
              targets (as traceroute maps the Internet), keeping only
              the edges on the paths; it makes even a random graph's
              degrees look heavy-tailed
```

**Arguments**

- `n`: about how many nodes to sample
- `method`: one of the methods above
- `seed`: random seed (the same seed gives the same sample)
- `name`: name of the new tab (default: the graph's name + " sample")
- `seeds`: number of starting points for "snowball" and "traceroute" (default: 1 and 3)

Example: sampleGraph(100)

### `sbmClusters(count=2, degreeCorrected=True, restarts=5, seed=0, name='sbm_class')`

Divide the nodes into groups by fitting a stochastic block model by
maximum likelihood (Newman, Networks, section 14.4; Karrer and Newman
2011): the groups that make the observed edges most probable. Uses
Kernighan-Lin passes of single-node moves from random starts and
keeps the best. Returns the groups, with the fit's log-likelihood in
.loglik. Edge direction and self-loops are ignored. Meant for networks
of up to a few hundred nodes.

**Arguments**

- `count`: how many groups. None chooses the number too, by minimum description length (Peixoto 2013): the fit plus the cost of describing the model, so more groups must earn their place; it tries 1 to sqrt(n) (at most 12), printing each one's description length (lower is better)
- `degreeCorrected`: true allows hubs and small nodes in the same group; the plain model (false) tends to put hubs in one group and everyone else in another, as on the karate club
- `restarts`: how many random starts
- `seed`: random seed
- `name`: the node field that gets each node's group (0 = largest)

### `scaleUp(filename=None, known=None, hidden=None, N=None, method='ratio', visibility=1.0, samples=1000, seed=None, id=None, name='netsize')`

Estimate hidden population sizes by the network scale-up method,
from answers to "how many X do you know?". Each row of the table is a
respondent and becomes a node with its answers as fields. Each
respondent gets their estimated number of acquaintances:
N * (their known answers) / (sum of known sizes). Returns a table:
one row per group, with 95% intervals from resampling respondents;
known groups are estimated from the others as a check, and
`overdispersion` near 1 means answers vary as much as chance allows,
well above 1 that the group is clustered.

**Arguments**

- `filename`: the survey table to read (default: use the current graph's nodes and fields)
- `known`: a dict from answer columns to the true size of those groups
- `hidden`: the answer column for a group of unknown size, or a list of them
- `N`: the size of the whole population
- `method`: "ratio" (Killworth's estimate: N * (its answers) / (all netsizes)) or "mean" (the average of each respondent's own ratio)
- `visibility`: share of a hidden group's members whose membership respondents know of, e.g. 0.7 (a number, or a dict per hidden group)
- `samples`: how many times to resample respondents for the intervals
- `seed`: random seed, for repeatable intervals
- `id`: the column holding respondents' names (default: the first column)
- `name`: node field for each respondent's estimated number of acquaintances

Example: scaleUp("cookbooks/data/scaleup-SIMULATED.csv", known={"michael": 4800, "nurses": 9500, "postal_workers": 2200}, hidden="injects_drugs", N=1000000, seed=1)

### `secondOrderCentrality(weight='weight', name='second_order')`

Rate nodes by how regularly a random walker
comes back to them (Kermarrec, Le Merrer, Sericola and Tredan 2011): each
node gets self-loops weighing (largest degree - its degree) so the walk
visits every node equally often in the long run, and the score is the
standard deviation of the time between visits. LOWER means MORE central:
a walker returns to a central node at steady intervals, to a peripheral
one in bursts. Computed exactly from the walk's fundamental matrix,
separately for each connected part (scores compare only within a part;
a lone node gets 0), up to MAX_DENSE nodes per part. Directions are
ignored. Returns the field.

**Arguments**

- `weight`: name of the edge field holding edge weights
- `name`: name of the node field to write

### `segregationIndex(field, name='ssi')`

Measures how far ties stay inside groups, three ways:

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
                 eigenvector. Stored in a node field; 0 for
                 nodes without ties inside their group
```

Directed ties count from their sender; nodes without a value are left
out. Prints Freeman's index and returns a table per group: nodes,
within (share of ties inside), expected, coleman and ssi (the group's
mean spectral index).

**Arguments**

- `field`: the node field giving each node's group
- `name`: the node field for each node's spectral index

### `sendMessage(*path, at=0, duration=1, color=None, size=None)`

Sends a message (a small dot) from one node to another along the edge
between them, or along a shortest path if they aren't neighbors. The
page plays the messages, with a bar to pause, scrub, change speed or
loop; see also playMessages, pauseMessages, messageTime and
clearMessages. Returns the message (.start, .duration, .color, .size;
.end is when it arrives).

The route is given as plain arguments: two nodes (sendMessage(a, b)), an
edge (node1 to node2), several nodes or edges in order, or a path
(sendMessage(shortestPath(v1, v9))).

**Arguments**

- `at`: when it leaves, in seconds (default 0)
- `duration`: seconds per edge (default 1)
- `color`: the dot's color (default: from the theme)
- `size`: the dot's size (default: from the nodes)

Example: a broadcast, one hop a second:

```
for n in v1.getNeighbors(): sendMessage(v1, n)
```

### `setApiKey(key=None, provider=None, remember=False)`

Set the key for the language model GUESS uses to help write code.
The key stays in this page and is blanked out wherever the code is
shown or kept. On the dev server, a key in .env (ANTHROPIC_API_KEY,
OPENAI_API_KEY) is used without setting one.

**Arguments**

- `key`: the API key (default: open Edit → Settings to type it there instead)
- `provider`: switch provider too: "anthropic", "openai", "ollama", "lmstudio" or "custom"
- `remember`: true keeps the key in this browser, not just this page

Example: setApiKey("…")

### `setDirected(seq, directed=True)`

Makes edges directed, from their first node to their second, or
undirected. Fields are kept. Returns the new edges; undo() turns them
back. (toDirected and toUndirected change every edge, merging pairs.)

**Arguments**

- `seq`: the edges to change
- `directed`: true makes them directed; false undirected

### `setTimeLimit(seconds=0)`

Stop any console run that takes longer than a time limit, as if you
had pressed Stop. Layouts stop where they are and keep their
positions. Calls into compiled code (igraph, numpy, Graphviz) only
notice the stop when they return. For one command, use
`with timeLimit(10):` instead. This session only.

**Arguments**

- `seconds`: the limit in seconds; 0 removes it

Example: setTimeLimit(30)

### `settings()`

settings() opens Edit → Settings (the language model and other preferences).

### `sharedItemGroups(field=None, members=None, items=None, minMembers=3, minItems=2, name='shared_group')`

Find groups of member nodes that ALL link to the same items:
complete bipartite cores, such as three people sharing the same two
phones, or (on the web) pages that all link to the same few sites.
Only maximal groups are kept: adding a member or an item breaks them.
Returns a table, biggest first; pointing at a cell shows the group.
Apriori search (as SNAP's trawling): stops past 200,000 candidate
item sets, so very large cores need higher minimums.

**Arguments**

- `field`: a node field splitting nodes into kinds (default: a directed graph's sources are members of the nodes they point to, Kumar et al.'s trawling, and an undirected graph's nodes are members of their neighbors)
- `members`: the field value of the member nodes (default: the first value when there are two)
- `items`: the field value(s) of the item nodes (default: every other value)
- `minMembers`: the fewest members a group may have
- `minItems`: the fewest items they must all share
- `name`: the node field that gets each node's group (0 = the biggest, -1 = none; a node in several keeps the biggest); name_role gets "member" or "item"

Example: sharedItemGroups(kind, "person", ["phone", "address"])

### `shortcutNodes()`

Repeatedly replace degree-2 nodes by an edge between their neighbors.
If the neighbors are already joined the node just goes, which can
leave new leaves. Returns [removed, added]; removed holds the nodes
and their edges.

### `showChart(chart, title=None, inline=False)`

Show an Altair chart in the dock (a cell whose value is a chart does
this by itself). Hovering a mark highlights its nodes, clicking
selects them, right-click opens the element menu; interval selections
(brushes) select what they cover.

**Arguments**

- `chart`: an Altair chart
- `title`: the panel's title (default: the chart's own title, or one made from its fields)
- `inline`: true draws it in the console under the cell instead (as chart >> inline)

### `showGroupsAs(kind='node', groups=None, **options)`

Changes how collapsed groups are drawn. Other keyword arguments are
the representation's own options, e.g. by=dept for "pie".
groupRepresentations() lists the ways; groupRepresentation() adds your
own.

**Arguments**

- `kind`: "pie" (a pie of the members' values of a field, by=), "thumbnail" (a small drawing of the members and their links), "hull" (the shape around the members, where they were), "matrix" (an adjacency matrix, as matrixGroup), "node" (a plain node again), or any name added with groupRepresentation()
- `groups`: the collapsed group nodes to change (default: all of them, but matrices keep their matrix unless kind is "matrix")

Example: showGroupsAs("pie", by=dept)

### `showMotifs(size=3, trials=0, seed=0, directed=None, name=None, panel=False, side='right')`

Draw every connected pattern of a few nodes as a small graph in a
grid, in a new tab, each labeled with how often it occurs in the
network as an induced subgraph (igraph's RAND-ESU), and its name when
it has one. With trials, the patterns are colored by z-score: red far
more common than chance, blue far rarer. Patterns are in igraph's
isomorphism-class order, so grids of different networks line up. The
nodes of each pattern carry `motif` (its id), `count` and `z`. use()
goes back. Returns the rows, as motifCensus does, each with the
drawn pattern in "pattern": showMotifs(4) >> table lists them, and
pointing at a row highlights its pattern (clicking shows it).

**Arguments**

- `size`: nodes per pattern: 3 to 6 undirected, 3 or 4 directed
- `trials`: how many degree-keeping rewirings to compute z-scores against (as motifCensus does); 0 skips them
- `seed`: random seed for the rewirings
- `directed`: true or false draws directed or undirected patterns (default: follows the graph)
- `name`: name of the new tab (default: "<size>-node motifs of <graph>")
- `panel`: true shows the patterns in a gallery panel beside the network, which stays as it is, instead of a new tab
- `side`: for the panel: "right" or "bottom" (in a row under the network)

Example: showMotifs(4, trials=20)

### `showSource(obj, show=True)`

Show the Python code of a GUESS command, or the code that computes a
computed field, with the file and line it comes from, in a window with
a Copy button (to start your own version). A short wrapper is followed
into the helpers it calls. Many measures hand the work to igraph or
networkx when they can: the code shows where, and a note says which
library ran.

**Arguments**

- `obj`: a command, a computed field (pagerank, betweenness), or either's name
- `show`: false prints the code in the console instead of a window

Example: showSource(pagerank)

### `signedClusters(count=2, sign='sign', alpha=0.5, restarts=20, seed=0, name='signed_class')`

Divides a signed network into groups as balanced as possible (Doreian
and Mrvar 1996): it minimizes alpha x (negative ties inside groups) +
(1 - alpha) x (positive ties between groups), weighted by |sign|, by
moving nodes between groups from several random starts. 0 error: a
perfectly balanced (count-clusterable) network. structuralBalance() is
the two-camp test. Stores each node's group and returns the groups; the
error is printed and kept as .error.

**Arguments**

- `count`: how many groups
- `sign`: the edge field holding each tie's sign: positive for friendly ties, negative for hostile ones
- `alpha`: 0..1: the weight of negative ties inside groups against positive ties between them
- `restarts`: how many random starts to try
- `seed`: random seed, for repeatable results
- `name`: the node field for each node's group

### `signedTriads(sign='sign', trials=0, seed=0, test='auto')`

Count the triangles of a signed network by their signs and say which
are more or less common than chance (Leskovec, Huttenlocher &
Kleinberg 2010). Pointing at a count shows the edges.

**Arguments**

- `sign`: the edge field of signs: +1/-1 or "+"/"-"
- `trials`: for test="balance", shuffle the signs this many times instead of using the formula (0: the formula)
- `seed`: random seed for the shuffles
- `test`: "balance", "status" or "auto" (status for directed graphs, balance otherwise); see below

test="balance" counts +++, ++-, +-- and --- triangles and compares
each with the count expected if the same share of positive edges were
placed at random: surprise is that difference in standard deviations
(above 2 or below -2 is unlikely by chance). Balance theory ("the
enemy of my enemy is my friend") predicts +++ and +-- above chance,
++- and --- below.
test="status" looks at each link A -> B in the context of every X
linked to both (16 kinds of context: direction and sign of A-X and
X-B). Status theory reads A +> X as "X is above A" and A -> X
negative as "X is below A"; it predicts the sign of A -> B against
A's usual share of positive links (generative surprise) and B's usual
share of positive links received (receptive surprise). Each row says
whether balance and status got that context right.

### `significanceClusters(runs=3, initial=None, seed=0, name='significance_class')`

Finds communities that maximize significance (Traag, Krings & Van Dooren
2013): for each community, how unlikely its density is in a random graph
as dense as the whole one, summed. Unlike modularity it has no resolution
limit, so small dense groups are kept apart in big networks, and it tends
to find more, smaller communities. Edge weights are ignored. It refines
modularity's answer and some runs from single nodes, and keeps the best.

**Arguments**

- `runs`: how many runs from single nodes
- `initial`: node field holding a partition to refine too, e.g. leiden_class (default: none)
- `seed`: random seed
- `name`: node field to store each node's community in

Example: significanceClusters(initial=louvain_class)

### `simRank(node=None, count=10, decay=0.8, iterations=10, name='simrank')`

Scores how alike nodes are by SimRank (Jeh and Widom 2002): two nodes
are alike when their neighbours are alike, so two papers cited by
similar papers match even if no paper cites both. A node is 1 alike with
itself. Directed edges use in-neighbours (who points at the node, e.g.
who cites a paper); undirected edges use all neighbours. Up to 5000
nodes (it keeps every pair's score).

**Arguments**

- `node`: the node to compare every other node with; stores each node's score against it (0 for the node itself) and returns the most alike nodes. Default: return the most alike pairs instead
- `count`: how many rows the table shows (default 10)
- `decay`: how much each step away multiplies the score by (default 0.8)
- `iterations`: how many times to repeat the update (default 10: the scores are then within decay^11, about 0.09 at 0.8, of their limit, and the order settles sooner)
- `name`: node field for the scores, when node is given (default "simrank")

### `simulateEGP(formula, coef=None, time=None, events=None, process=None, rate=1, duration=None, checkpoints=1, logSpaced=False, runs=1, monitor=None, save=True, ranges=False, seed=0)`

Runs an ERGM generating process from the graph (Butts 2023, as
ergmgp's simEGP and simEGPTraj): in continuous time, one tie forms
or dissolves at a time, each pair of nodes at a rate set by the
model, and in the long run the networks are the model's ERGM. Each
checkpoint is saved as a state (sim1, sim2, ...); the graph stays as
it is. Returns a table with a row per checkpoint (and the start):
the time, the toggles so far, the model's statistics and the
monitor terms. Stop by time= for equilibrium draws: stopping after a
number of events biases the last network.

**Arguments**

- `formula`: the model's terms, or an ergm(...) fit; Form(...) + Persist(...) (or Diss(...)) makes a continuum STERGM (CSTERGM): ties form at rate exp(the Form potential gained) and end at rate exp(minus the Persist potential lost); Diss(edges) alone is a constant dissolution rate (CDCSTERGM), Form(edges) alone a constant formation rate (CFCSTERGM)
- `coef`: the coefficients, one per statistic (a list, or {"edges": -2, ...}); a fit has its own
- `time`: how long to run (the process's time units)
- `events`: or how many toggles to run
- `process`: how a toggle's rate follows the potential q (coefficients x statistics) it gains, d:

  ```
  "LERGM"   1 / (1 + exp(-d)) (default)
  "CRSAOM"  exp(q after the toggle)
  "CI"      min(1, exp(d))
  "DS"      exp(-q before) / the number of dyads
  "CTERGM"  exp(d); its equilibrium is the ERGM
            with twice the coefficients
  ```
- `rate`: multiplies every rate (the time scale)
- `duration`: the mean time a tie lasts: ties end at rate 1 / duration and form at that rate times exp(d), so the equilibrium is the formula's ERGM (a CDCSTERGM from an ERGM)
- `checkpoints`: how many checkpoints, evenly spaced up to time= (or events=); the last is the end
- `logSpaced`: true spaces the checkpoints in log time: the k-th of K at (T + 1)^(k / K) - 1
- `runs`: how many independent runs from the graph, each a block of rows (column run); save and ranges keep the first
- `monitor`: more terms to count at each checkpoint, e.g. triangle + kstar(2)
- `save`: true saves checkpoint k as state simk; a name saves it as that name and k; false saves none
- `ranges`: true writes the first run's history on the graph as ranges (spells [onset, terminus), real-valued times; the start network's ties begin at 0); it replaces the graph's ranges, so spellDurations, makeSnapshots, temporalReach, plotSpells and showTime read the history
- `seed`: random seed

Example: simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100, checkpoints=10, ranges=true)

### `simulateERGM(fit, seed=0, coef=None, count=1, save=None)`

Replaces the graph's edges with a network drawn from the fitted
model, keeping the nodes and their positions, so you can see what the
model thinks networks like this look like; undo() brings the real
edges back. The fit's constraints hold (fixed degrees stay fixed). For a tergm(...) fit it draws the next step from the
current graph: ties form and persist by the fitted models. For a
valued fit (response=) the simulated values go in that edge field;
dyads drawn as 0 have no edge. With count= above 1 (or save=) it
draws several networks instead, leaves the graph as it is and returns
a table of each one's model statistics.

**Arguments**

- `fit`: the result of ergm(...) or tergm(...), or a model formula with coef=
- `seed`: random seed for the simulation
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"edges": -2, ...})
- `count`: how many networks to draw (ergm fits): above 1, a table of their statistics instead of replacing the graph
- `save`: true saves draw k as state simk (a name instead of sim: that name and k)

Example: simulateERGM(edges + triangle, coef=[-2, 0.3])

### `simulateEvents(model, events=None, coef=None, prefix=None, nodes=None, until=None, seed=None)`

Simulates a relational event sequence from a relationalEvents fit,
or from terms with coefficients you choose (a model without data).
Each step draws the next pair with chance proportional to exp(b . x),
the statistics counted over every event so far, after a waiting time
with rate the sum of exp(b . x) (after an ordinal fit only the order
means much). Node and edge covariates are read from the graph's
fields now, so change a field to simulate an intervention. Returns
the events as (sender, receiver, time), prefix included.

**Arguments**

- `model`: a relationalEvents result, or a term or list of terms as relationalEvents' stats= takes them
- `events`: how many new events to draw (default: as many as the fitted data had)
- `coef`: coefficients: {term: value} replacing some of the fit's (unnamed terms of a list are 0), or a list in the terms' order
- `prefix`: observed events (as relationalEvents takes them) to continue: kept as they are, new events follow
- `nodes`: the nodes taking part (nodes or names); default: the fit's, else every node in the graph
- `until`: stop at this time instead of after `events` events
- `seed`: random seed

Example: simulateEvents(fit, coef={"PSAB-BA": 0}, seed=1)

### `simulateTERGM(fit, steps=10, coef=None, monitor=None, save=True, seed=0, ranges=False)`

Runs a temporal ERGM forward from the graph, one step at a time:
each step draws the next network from the one before by the model's
operators (Form, Persist, Diss, Cross, Change; see tergm). Each step
is saved as a state (sim1, sim2, ...) for loadState, morph and
stateGallery; the graph itself stays as it is. Returns a table with a
row per step: the model's statistics for that step's transition, then
the monitor terms counted on the step's network.

**Arguments**

- `fit`: the result of tergm(...), or a tergm formula with coef=, e.g. Form(edges + mutual) + Persist(edges)
- `steps`: how many steps to simulate
- `coef`: the coefficients of a formula given as fit, one per statistic (a list, or {"Form~edges": -3, ...})
- `monitor`: terms to count on each step's network, e.g. edges + mutual (an operator counts across the step: Form(edges))
- `save`: true saves step k as state simk; a name saves it as that name and k; false saves none
- `seed`: random seed for the simulation
- `ranges`: true also writes the history on the graph as ranges (spells, as tergm's networkDynamic output): the start network is time 0 and step k the spell [k, k + 1); each tie gets an edge (new ties a new one) whose range says when it was on, edges never on get an empty range, and every node the range 0 to steps + 1. It replaces the graph's ranges; then spellDurations, makeSnapshots, temporalReach and plotSpells read the history

Example: simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=100, monitor=edges)

### `situationAwareness(interaction=None, proximity=None, similarity=None, alpha=1.0, beta=1.0, delta=1.0, gamma=1.0, mu=1.0, agent='agent', name='awareness')`

ORA's shared situation awareness (Graham 2005): for each pair of agents

```
SSA(i,j) = alpha e(i)e(j) + beta P(i,j) + delta S(i,j)/(gamma d(i,j)) + mu [i and j both ways linked]
```

e eigenvector centrality and d distance in the interaction network, P
and S the proximity and similarity ties. Each agent's row sum / the
largest goes into a node field; returns {"network": mean awareness,
"dyad": matrix, "agents": nodes}. ORA does not publish default
weights: they are 1.

**Arguments**

- `interaction`: the relation value of the agent ties that make the interaction network (default: every agent tie)
- `proximity`: the relation value of proximity ties (default: none)
- `similarity`: the relation value of similarity ties (default: none)
- `alpha`: weight of the eigenvector term
- `beta`: weight of the proximity term
- `delta`: weight of the similarity term
- `gamma`: divisor on distance in the similarity term
- `mu`: weight of the mutual-tie term
- `agent`: the class name of agents (the value of the meta-network's class field)
- `name`: the node field for each agent's awareness

### `skitter(field)`

Place nodes around a circle ordered by a field; nodes with more
outgoing edges sit nearer the middle.

**Arguments**

- `field`: the node field to order by (a field or its name)

### `smallWorld(trials=10, seed=0)`

Compares the network with random ones of the same degrees
(degree-preserving rewiring): its clustering C and characteristic path
length L against theirs, and the small-world index sigma = (C/C_random)
/ (L/L_random) (Humphries and Gurney 2008); above 1, and clearly so,
means clustered like a lattice yet as short as a random graph.
Unweighted; L is measured within the largest connected piece. Returns
{"C", "L", "C_random", "L_random", "sigma"}.

**Arguments**

- `trials`: how many random networks to average over (default 10)
- `seed`: random seed

### `snapGroups(by=None, k=10, name='snap_class', show=True)`

Groups nodes by a field and then by how they connect (k-SNAP, Tian et
al. 2008): it starts from the groups of `by` and repeatedly splits the
group whose members disagree most about linking to some other group,
into those with a tie there and those without, until there are k
groups or every member of a group links to the same groups. Returns
the field; collapseBy(snap_class) then draws the summary. Direction
is ignored.

**Arguments**

- `by`: a node field or a list of them to start from (default: one group of every node)
- `k`: the most groups to end with (at least as many as `by` gives)
- `name`: the node field that gets each node's group number
- `show`: false skips printing each group with its values and the groups it links to

Example: snapGroups(dept, 10)

### `socialRelations(weight=None, edges=None, covariates=None)`

Fits Kenny's social relations model: every directed value y_ij = mean +
sender effect of i + receiver effect of j + a relationship part. It says
how much of the variation comes from who is sending (some people name many
others), who is receiving (some are named by many) and the particular
pair. Sender and receiver effects are stored in srm_sender and
srm_receiver. Prints the variance of each part and its share of the total,
the generalized reciprocity correlation (do people who send much also
receive much?) and the dyadic reciprocity correlation (beyond that, is a
pair's i->j value matched by j->i?).

An absent edge always counts as 0, never as missing. An undirected edge
counts in both directions. Estimates are the ANOVA ones of Warner, Kenny
and Stoto (1979) for a single group; a variance estimate can come out
negative, which means "about zero".

**Arguments**

- `weight`: edge field whose value is used, parallel edges adding up (default: 1 if there is an edge i->j, 0 if not)
- `edges`: use only these edges, e.g. (relation == "advice"); every node still takes part (default: all edges)
- `covariates`: node fields, e.g. [age, dept], to regress the values on first, decomposing what is left: a number gives a sender term, a receiver term and the absolute difference; text gives "same value" (default: none)

Example: r = socialRelations(edges=(relation == "advice"))

### `sortBy(*d, descending=False)`

Sort elements by a field, smallest first: sortBy(field) sorts all
nodes (or edges, for an edge field); sortBy(seq, field) sorts seq.

**Arguments**

- `descending`: true sorts largest first

Example: sortBy(degree, descending=true)

### `spectralLayout()`

spectralLayout() places the nodes by the eigenvectors of the
normalized Laplacian with the smallest non-zero eigenvalues (Hall 1970;
Pajek's Layout/EigenValues): connected nodes land close and clusters
separate, with no randomness. Each component is laid out on its own,
then they are packed (binPackLayout). Exact eigenvectors: up to a few
thousand nodes.

### `spectrum(matrix='laplacian')`

Returns the eigenvalues of a matrix of the graph (visible nodes and
edges). Direction and weights are ignored (edges count once each way).
The Laplacian has as many zero eigenvalues as the network has
components; the second smallest is the algebraic connectivity.

**Arguments**

- `matrix`: "laplacian" (default; L = D - A, smallest first), "adjacency" (A, largest first) or "normalized" (the normalized Laplacian I - D^-1/2 A D^-1/2, smallest first)

### `spread(seeds, model='SIR', beta=0.3, gamma=0.1, threshold=0.5, steps=100, seed=0, show=True, immune=None, weight=None, waning=0.05, sigma=0.5, duration=None)`

Simulates something spreading from the seed nodes, one step at a
time. Directed edges are followed in their direction. Stores
`infected_at` (the step a node was reached; -1 = never), `state`
(S, E, I, R or V at the end), `infected_steps` (steps spent
infected, e.g. for SIS prevalence by degree) and `infected_by` (the
name of the node that first passed it on; "" for seeds and the
threshold model), plots how many are in each state at each step, and
returns those counts. outbreaks() repeats it many times.

**Arguments**

- `seeds`: the node or nodes it starts from
- `model`: "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or "threshold" (see the table below)
- `beta`: the chance per step that an infected node infects each susceptible neighbor (per unit of weight with weight=)
- `gamma`: the chance per step that an infected node recovers (SIR, SIS, SIRS, SEIR)
- `threshold`: for "threshold": the fraction of a node's neighbors that must be active before it becomes active
- `steps`: the most steps to run (it stops early once nothing more can change)
- `seed`: random seed
- `show`: false skips the summary line and the chart
- `immune`: nodes that can't be infected (vaccinated, say: state V)
- `weight`: an edge field that makes long contacts riskier: an edge of weight w transmits with chance 1 - (1 - beta)**w per step (default: every edge has chance beta)
- `waning`: for "SIRS": the chance per step that a recovered node becomes susceptible again
- `sigma`: for "SEIR": the chance per step that an exposed node becomes infectious
- `duration`: every infection lasts exactly this many steps instead of recovering with chance gamma; SIR is then exactly bond percolation with transmissibility T = 1 - (1 - beta)**k for duration k (default: recover with chance gamma)

Models:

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


Replay it with showTime(t, infected_at), or watch it pass from node to
node:

```
for n in infected_by != "":
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
```


Example: spread([v1, v2], model="SIR")

### `stableMatching(field, prefer='weight', preferBack=None, proposers=None, highest=True)`

Pairs the two sides so that no two nodes would both rather be with each
other than with their partners (Gale and Shapley 1962; the stable marriage
problem). Each node ranks its partners in the network by an edge field.
The result is the best stable matching for the proposing side. Returns the
matched edges.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `prefer`: edge field each node ranks its partners by
- `preferBack`: edge field the other side ranks by (default: prefer)
- `proposers`: the value of field whose side proposes (default: the field's first value)
- `highest`: true: higher values are preferred; false: lower first (for ranks)

Example: stableMatching(kind)

### `State(**values)`

State(t=0, timer=None): values that functions (button handlers, timer
steps) share and change, read and set as attributes: sim.t += 1. Any
attribute can be added later (sim.best = v1).

### `stateGallery(states=None, captions=None, title='Saved states', side='bottom', columns=None, images=False, pictures=False, changes=True)`

Show the saved states as a film strip: a small drawing of each, as
saved (positions, colors), in one long row under the graph. Pointing at
a node in a frame picks out the same node in every frame and in the
graph, so you can follow it through time; clicking a frame morphs to
that state.

**Arguments**

- `states`: the names of the states to show (default: all saved states, in the order saved)
- `captions`: a line under each frame: a list, or {state: text}
- `title`: the gallery's title
- `side`: "bottom" (one long row under the graph) or "right" (a grid down the right)
- `columns`: frames per row in the grid (columns=1: one per row; default: fitted to the space)
- `images`: true draws the frames as pictures (lighter for big graphs, but nodes in them can't be pointed at)
- `pictures`: true opens the older gallery of full-size pictures drawn by the display itself (what bestLayout(gallery=true) shows)
- `changes`: true marks in each frame what is new since the frame before (ringed in green) and leaves faint red ghosts where nodes left; the caption counts them (+5 −2 nodes)

### `statsOverTime(time=None, steps=10, measures=('nodes', 'edges', 'density', 'giant', 'diameter', 'clustering'), states=None, show=True)`

Measure the graph as it grows: at several times from the first to
the last, take everything up to then and measure it. Plots the
measures and, when nodes and edges are both measured, prints the
densification exponent a in edges ~ nodes^a (Leskovec et al. 2005:
a > 1, average degree grows as graphs grow, and the effective
diameter often shrinks). Direction is ignored. Returns the rows.

**Arguments**

- `time`: a numeric or date field: an edge field (an edge counts from its time, a node from its first edge) or a node field (a node counts from its time, an edge once both ends are there). Default: existence ranges (addRange; a range's start is when an element appears), or else the saved states
- `steps`: how many times to measure at
- `measures`: the measures, a list or one name: "nodes", "edges", "density", "giant" (share of nodes in the largest connected piece), "diameter" (effective diameter: hops within which 90% of connected pairs lie; from 200 sampled nodes on snapshots over 400 nodes) and "clustering" (average local clustering). Also any command or function of no arguments giving a number or {name: number} (transitivity, lambda: triadCensus(show=false)), run on what each step shows (shownOnly; blank where it fails), and model formulas ("edges + mutual"), counted by ergmStats (tsna's tSnaStats, tErgmStats)
- `states`: measure saved states instead: true for every saved state, or a list of names such as [1999, 2000]
- `show`: false prints and plots nothing (just returns the rows)

Example: statsOverTime(year)

### `strahler(root=None, name='strahler_number')`

Give each node its Strahler number, how branched the part of
the graph hanging below it is (Horton 1945, Strahler 1952): a leaf is 1, a
node takes its largest child's number, plus one when two children share
that largest number. Big numbers mark the trunk, small ones twigs, so it
is a good size or color for exploring big trees (Auber 2002). On a
directed acyclic graph the children are a node's successors. Any other
graph is read as a tree: a breadth-first spanning tree of each connected
part; edges outside that tree are ignored. Returns the field.

**Arguments**

- `root`: the node to root the spanning tree at (default: the middle of each part's longest shortest path, the center for a tree); not used on a directed acyclic graph
- `name`: name of the node field to write

### `straightenEdges()`

straightenEdges() makes every edge straight again: no arcs (arc = 0,
from lombardiEdges), no bends (from edge routing or bundleEdges) and no
curves (curvedEdges(true)). Parallel edges between the same two nodes
still curve apart, so each stays visible.

### `strengthClusters(name='strength_class')`

Find groups by cutting weak edges (Auber, Chiricota,
Jourdan and Melancon 2003): edges are ranked by edgeStrength, every edge
weaker than a threshold is dropped, and the connected parts that remain
are the clusters. The threshold is the one giving the highest
modularity (the paper uses the MQ measure; modularity is the usual
score elsewhere in GUESS). Stores the cluster number (0 = largest) and
returns the clusters.

**Arguments**

- `name`: name of the node field to write

### `structuralBalance(sign='sign', name='camp')`

Test a signed network for structural balance: every cycle has an
even number of negative edges, so no triangle has exactly one or
three. Harary's theorem says a balanced network splits into (at most)
two camps with positive edges inside and negative edges between.
Returns {"balanced": ..., "unbalanced": [(a, b, c), ...] (triangles
with an odd number of negative edges), "frustrated": [edges that
disagree with the camps]}. Direction is ignored.

**Arguments**

- `sign`: the edge field of signs: +1/-1, or "+"/"-"
- `name`: the node field that gets each node's camp (0 or 1): the balanced split, or for an unbalanced network one that follows a spanning tree

### `structures(k=10, method='greedy', panel=False, collapse=False, side='right', name='structure', show=True)`

Summarizes the network as a short list of familiar
shapes (VoG, Koutra et al. 2014): cliques and near cliques, stars,
chains, and bipartite cores (full or near). Candidates come from
repeatedly removing the biggest hubs (SlashBurn): each hub's
neighborhood, and the pieces that break off. Each is labeled with the
shape that describes it in the fewest bits, and a shape is kept only
if it makes the description of the whole network (shapes plus their
missing and extra edges) shorter: minimum description length.
Returns the shapes as rows (type, nodes, size, bits saved, and the
parts: hub and spokes, left and right sides of a core, or a chain's
order), largest saving first. Direction is ignored.

**Arguments**

- `k`: how many shapes to return (0: all of them)
- `method`: "greedy" keeps a shape if the description gets shorter; "top" keeps the k best by their own saving instead
- `panel`: true draws the shapes in a gallery (click one to select it)
- `collapse`: true folds each shape into one node
- `side`: where the gallery goes: "right", or "bottom" (a row under the graph)
- `name`: the node field that gets each node's first shape number (-1 for none)
- `show`: false skips the printed summary and table

Example: structures(k=5, panel=true)

### `superFriends(min=1, weight=None, name='superfriends')`

Counts each node's super friends (ORA): others it has strong ties with in
both directions. An undirected edge counts both ways. Stored and
returned.

```
superFriends()                 # reciprocated ties
superFriends(5, weight=freq)   # at least 5 messages each way
```

**Arguments**

- `min`: how much each way must weigh (default 1)
- `weight`: an edge field of tie strengths (default: the number of edges)
- `name`: the node field to store the count in (default superfriends)

### `supergraph(lossless=True, name='supernode', collapse=False, seed=0, show=True)`

Compresses the network into supernodes (groups of nodes), superedges
(every pair across two supernodes, or inside one, is linked) and
corrections (edges to add or remove), merging nodes two steps apart
while the total shrinks (minimum description length; Navlakha et al.
2008). With the corrections it rebuilds the network exactly. Returns a
dict: supernodes (sets of two or more nodes), superedges (pairs of
supernode numbers), add and remove (pairs of nodes). Direction is
ignored.

**Arguments**

- `lossless`: false drops the corrections and reports how many pairs the summary gets wrong
- `name`: the node field that gets each node's supernode number
- `collapse`: true folds supernodes of two or more nodes into meta-nodes (as collapseBy(supernode, smallest=2))
- `seed`: random seed for the order nodes are merged in
- `show`: false skips printing the sizes

Example: supergraph()

### `surpriseClusters(runs=3, initial=None, seed=0, name='surprise_class')`

Finds communities that maximize asymptotical surprise (Traag, Aldecoa &
Delvenne 2015): how much larger the share of edges inside communities is
than the share of node pairs inside them. It also prints the exact
surprise of the result (Aldecoa & Marin 2011: -log10 of the chance that
random edges put at least as many inside). Like significance it has no
resolution limit. Edge weights are ignored.

**Arguments**

- `runs`: how many runs from single nodes (it also refines modularity's answer and keeps the best)
- `initial`: node field holding a partition to refine too, e.g. leiden_class (default: none)
- `seed`: random seed
- `name`: node field to store each node's community in

Example: surpriseClusters(runs=10)

### `taskCompletion(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None)`

Asks whether the agents on each task of a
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

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie

### `temporalCentrality(time=None, start=None, end=None, direction=None, kind='foremost', maxWait=None, stepTime=0)`

Measures every node by time-respecting journeys, stored in three
fields. Prints the mean temporal and static reach. A node met late in
the data has little time left, so its numbers are low: compare nodes
that were active over the same period, or set start. With no time
field it reads the edges' ranges as spells (see temporalReach;
temporal_reach + 1 is tsna's tReach).

**Arguments**

- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `kind`: which journeys count: "foremost" (earliest arrival); "fastest" (closeness becomes 1 - (arrival - departure) / (end - start)); "shortest" (fewest contacts; closeness becomes the mean of 1 / hops)
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time)

Fields:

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


Example: temporalCentrality(time, end="1d", kind="fastest")

### `temporalMotifs(time, delta, show=True)`

Count the 36 kinds of three-event motifs in a temporal network
(Paranjape, Benson, Leskovec 2017): three edges, in time order, on two
or three nodes, all within delta of the first. Each edge is one
timestamped event, so use parallel edges for repeated contacts.

**Arguments**

- `time`: a numeric or date edge field
- `delta`: the longest time from the first event to the third (for dates in days, or "12h", "30min", "2w")
- `show`: false prints nothing (just returns the grid)

Prints the paper's 6 x 6 grid: M5,1 M5,2 M6,1 M6,2 are two-node motifs (e.g. M5,1 = a->b,
b->a, a->b ping-pong), M1,3 M1,4 M2,3 M2,4 M3,5 M3,6 M4,5 M4,6 are
triangles, the other 24 are stars. Undirected edges count as node1 ->
node2; self-loops and edges without a time are skipped; events at the
same time are taken in edge order. Returns the grid as 6 lists of 6
counts (grid[i-1][j-1] is M i,j). SNAP's fast counting algorithms:
time grows roughly with the number of edges, plus triangles.

### `temporalPath(source, target, time=None, start=None, end=None, direction=None, kind='foremost', maxWait=None, stepTime=0)`

A journey from source to target through contacts in time order (see
temporalReach): its edges, in order, or an empty list when the target
can't be reached. Each edge's time is later than the one before. The
list's label gives when the journey leaves and arrives, how long it
takes and its hops. With no time field it reads the edges' ranges as
spells (see temporalReach).

**Arguments**

- `source`: the node it starts from
- `target`: the node it ends at
- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `kind`: "foremost" arrives earliest; "fastest" takes the least time from its first contact to its last, even if it leaves later; "shortest" uses the fewest contacts
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time)

Example: temporalPath(v1, v5, time, kind="fastest", maxWait=2)

### `temporalReach(source, time=None, start=None, end=None, direction=None, maxWait=None, stepTime=0, backward=False)`

Asks whom a node could reach through contacts that happen in time
order: v1 meets b, then b meets c later, and so on. Stores, for every
node reached, `arrival` (the earliest time it could have it) and
`reached_by` (the node it got it from; blank for the source and the
unreached), prints how many it reaches against how many a static path
reaches, and returns the nodes reached, earliest first. maxWait models
a rumour that goes stale or an infection that clears; the source
itself may wait as long as it likes. direction="in" suits reply edges
author -> parent, which pass news from the parent. With no time field
it reads the edges' ranges as spells (tsna's tPath): an edge passes
things on at any time while it is on; backward=true stores instead
`departure` (the latest time each node could set out and still reach
the source by end) and `passes_to` (the next node on the way).

**Arguments**

- `source`: the node it starts from
- `time`: the edge field of times (numbers or dates): each edge is an event at its time. Default: the edges' ranges as spells [onset, terminus) (addRange)
- `start`: when to start, a time like the edges' (default: the first event)
- `end`: when to stop, a time like the edges', or for dates also a length after the start such as "1d" (default: the last event; over spells, forward: no end)
- `direction`: "out" passes things along each edge from its first node to its second, "in" the other way, "both" either way; default: directed edges one way, undirected both
- `maxWait`: the longest anything can wait at a node in between before it moves on (for dates a number of days or a length such as "12h"; otherwise in the times' own units); default: no limit
- `stepTime`: over spells: how long each step takes (tsna's graph.step.time); the edge must stay on that long
- `backward`: over spells: true finds who could reach the source by end, latest departure first (tsna's bkwd paths)

Example: temporalReach(v1, time, end="1d", maxWait="2h"); temporalReach(v1, stepTime=1)

### `tergm(formation, persistence=None, states=None, estimate=None, samples=500, interval=None, burnin=None, seed=0, offsetCoef=None, targets=None, target=None)`

Fits a temporal ERGM to a network saved at several moments
(saveState), one transition at a time (Krivitsky & Handcock 2014,
with tergm 4's operators). The model joins operators, each with its
own terms: Form(...) counts them on the ties of either wave (how ties
form), Persist(...) on the ties of both waves (how ties last),
Diss(...) is minus Persist (how ties dissolve), Cross(...) counts them
on the later wave and Change(...) on the dyads that changed. Form,
Persist and Diss fit apart (formation on the dyads that were not
tied, persistence on those that were); Cross and Change make one joint
fit. Each transition counts; node fields are read at the start of
each. Returns the fit (fit.model is its formula); simulateTERGM(fit)
runs it forward and ergmGOF(fit) compares each wave with simulations.

**Arguments**

- `formation`: the model: operators joined by +, e.g. Form(edges + mutual) + Persist(edges); or the formation terms alone, with persistence's next
- `persistence`: the persistence terms, when formation holds the formation terms alone: tergm(f, p) is tergm(Form(f) + Persist(p))
- `states`: the saved states' names in time order, at least two (default: all, in the order saved)
- `estimate`: "MPLE" or "MLE", as in ergm; "EGMME" fits the model to one network (the graph) instead: the coefficients whose simulated long run matches the targets= statistics (Krivitsky & Handcock 2014), with Form, Persist and Diss operators
- `samples`: how many simulated networks each MCMC step uses
- `interval`: how many tie toggles between simulated networks (default: from the number of node pairs)
- `burnin`: how many toggles before the first simulated network (default: from the number of node pairs)
- `seed`: random seed for the MCMC
- `offsetCoef`: the coefficients of offset(...) terms in the formula's order, e.g. Persist(offset(edges)) with offsetCoef=[2]
- `targets`: for EGMME, the statistics to match: terms counted on the network (edges + gwesp(0.5)) or, with target=, across a step (Persist(edges): the ties that last a step); at least as many as the coefficients not fixed by offset()
- `target`: for EGMME, the targets' values (default: the graph's statistics), e.g. [40, 36] for edges + Persist(edges) when ties last 10 steps on average

Example: tergm(Form(edges + nodematch(dept)) + Persist(edges), states=["s1", "s2", "s3"])

### `timeLimit(seconds)`

Used with `with`, run a block for at most a given time, then carry
on after it: a layout keeps the positions it reached, a simulation or
an ERGM fit stops where it is. Works in scripts too. Long-running
commands notice the limit when they report progress, so a single call
into compiled code (igraph, numpy, Graphviz) runs to its end first.
setTimeLimit(s) limits every console run instead.

**Arguments**

- `seconds`: the most time the block may take, in seconds (more than 0)

Example: with timeLimit(10): forceLayout()

### `toDirected()`

toDirected() replaces every undirected edge by two directed edges,
one each way, with the same fields (Pajek's Edges to Arcs). undo()
goes back.

### `toUndirected(combine='sum', weight='weight')`

Makes every directed edge undirected, merging a -> b and b -> a (and
parallel edges) into one edge (Pajek's Arcs to Edges). Other fields
come from the first edge. undo() goes back.

**Arguments**

- `combine`: the merged edge's weight from theirs: "sum", "max", "min" or "mean"
- `weight`: the edge field to combine

### `tourReset()`

tourReset() puts the tour's sample graph back as each tour step expects:
removed people and ties come back, and colors, sizes, labels and legends go
back to how they were when the tour started, and the whole graph is in view.
Positions stay.

### `trackCommunities(field, states=None, threshold=0.3, name='community_track', show=True)`

Follow the groups of a node field (communities, clusters) through
saved states. Groups of consecutive states are matched when their
Jaccard similarity (shared nodes / all their nodes) is at least
threshold (Greene et al. 2010). Each matched group gets an
event: continue, growth or shrink (one to one), merge (several
groups become one), split (one becomes several); unmatched groups
are a birth or, in the earlier state, a death. Each community keeps a
stable id across states: the closest match inherits it, the rest get
new ones. colorize(community_track) colors a community the same in
every state. Prints the events (pointing at a community shows its
nodes), plots community sizes across states and returns the events.

**Arguments**

- `field`: the node field of groups, e.g. louvain_class
- `states`: the saved states to follow, in order (default: all of them)
- `threshold`: the least Jaccard similarity (0 to 1) for two groups to match
- `name`: the node field that gets the stable ids, in every state (community_track[2000]; loadState/morph show them) and, for the latest state, on the graph now
- `show`: false prints and plots nothing (just returns the events)

Example: trackCommunities(louvain_class)

### `travelingSalesman(stops=None, weight='weight', cycle=True)`

Finds a short route that visits every stop, traveling along the
graph's edges; a stop can be passed through more than once. It's an approximation (Christofides' algorithm on undirected graphs,
a greedy method otherwise), fine for planning, not a proof of
optimality. Returns the route's nodes and edges in order, starting at
the first stop; .length holds its total length.

**Arguments**

- `stops`: the nodes to visit (default: all)
- `weight`: the edge field used as length (missing = 1)
- `cycle`: true returns to the start; false gives an open path

Example: travelingSalesman(stops)

### `treemapLayout(size=None, root=None)`

Draw the graph as a squarified treemap (Bruls et al. 2000) of its
breadth-first spanning tree: every node becomes a rectangle, each leaf
a cell and each inner node a header bar across the top of the box
holding its subtree. Node widths, heights and shapes are changed;
edges are left as they are (hide them for a plain treemap).

**Arguments**

- `size`: a numeric node field setting each leaf's area (default: 1 each)
- `root`: the node (or a list, one per component) the tree grows from (default: the best-connected node of each component)

### `trophicLevels(name='trophic')`

Compute each species' prey-averaged trophic level (1 for species
that eat nothing in the web, otherwise 1 + the mean level of what it
eats), `omnivory` (the
spread of its food's levels: 0 = eats on one level) and `role`
(basal: eats nothing here; top: nothing eats it; else intermediate).
Prints a summary and returns the trophic field.

**Arguments**

- `name`: name of the node field for the trophic level

### `tutteLayout(outer=None)`

Draws each connected component as a Tutte barycentric embedding: an
outer cycle is pinned evenly on a circle and every other node sits at
the average of its neighbors (planar, 3-connected graphs come out with
no crossings). Components without a cycle (trees) keep their layout.

**Arguments**

- `outer`: nodes to pin on the circle, in that order (at least 3). Default: the largest face of a planar embedding when the component is planar, else a long cycle found by depth-first search from the best-connected node

### `twoColor(name='side')`

Splits a two-mode network into its two sides: each node gets 1 or 2, so
every edge joins a 1 to a 2. Each connected piece is split on its own, its
larger side getting 1. For bipartiteLayout(side), project(side, 1),
twoModeStats(side) and the rest. Fails, showing an odd cycle, if the graph
isn't two-mode (see bipartize()).

**Arguments**

- `name`: node field to store each node's side in

### `twoModeCentrality(field, measure='degree', mode='dot', name=None)`

Stores a centrality normalized for a two-mode network, where a node can
only reach the other side directly (Borgatti and Everett 1997), and
returns the field.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `measure`: "degree" (partners / size of the other side), "closeness", "betweenness", or "clustering" (Latapy et al. 2008: how much a node's partners are shared with nodes like it)
- `mode`: for "clustering", how two nodes' overlap is measured: "dot", "min" or "max"
- `name`: node field to store it in (default: bi_<measure>)

Example: twoModeCentrality(kind, "closeness")

### `twoModeClusters(field, method='lpawb', weight=None, seed=0, name='twomode_class')`

Finds communities in a two-mode network by Barber's bipartite modularity
Q_B (2007), which only expects links across the two sides. Each module
holds nodes of both sides. Prints Q_B and returns the modules.

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `method`: "lpawb" (LPAwb+, Beckett 2016: label propagation, then merging modules while Q_B rises) or "brim" (Barber's BRIM from random starts)
- `weight`: edge field of link weights (default: none, all 1)
- `seed`: random seed for "brim"
- `name`: node field to store each node's module in

Example: twoModeClusters(kind)

### `twoModeCore(field, k1, k2, name='twomode_core')`

Finds the (k1, k2)-core of a two-mode network (Ahmed, Batagelj et al.
2007): the largest part in which every node of the first kind has at
least k1 neighbors and every node of the second at least k2. Ties
within a kind are ignored. Marks members with a true/false field and
returns them; showOnly(twomode_core) shows the core.

**Arguments**

- `field`: the node field giving each node's kind; the first kind is its first value in sorted order
- `k1`: the fewest neighbors for a node of the first kind
- `k2`: the fewest neighbors for a node of the second kind
- `name`: the true/false node field marking members

### `twoModeStats(field, rows=None, weight=None)`

Prints and returns the standard measures of a two-mode network (Dormann et
al. 2009):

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

and, with weight, interactionDiversity (Shannon H of the links),
interactionEvenness (H / ln(|U| |V|)) and H2' (specialization, 0..1).

**Arguments**

- `field`: node field with two values saying which side each node is on, e.g. kind
- `rows`: the value of field whose side is counted as U (default: the field's first value)
- `weight`: edge field for the weighted measures (default: none)

Example: twoModeStats(kind)

### `typedMotifs(field, trials=20, seed=0, panel=False, side='right', show=True)`

Counts triangles and open paths (two links sharing a node, the third pair
unlinked) by the values of a node field on their nodes (typed motifs,
Rossi et al. 2019): how many triangles have all three nodes in one
department, how many paths run A-B-A (B in the middle) or A-A-B, and so
on. Nodes without a value are left out. The table lists the 40 most
unusual (all are returned), the panel 30. Direction is ignored. Returns a
row per pattern: {"motif", "types", "count", "random", "sd", "z"}, most
unusual first.

**Arguments**

- `field`: the node field of types
- `trials`: how many times to compare each count with the field's values shuffled among the nodes, keeping the network as it is: z = (count - shuffled mean) / shuffled sd (sd taken as at least 1, so a mix shuffling almost never makes needs more than a few cases to stand out), so a large z marks a mix of types far commoner than the types alone would give (homophily at the level of triangles and paths); 0 just counts (default 20)
- `seed`: random seed for the shuffles
- `panel`: true draws the patterns in a gallery beside the network, nodes colored by type; clicking one selects the nodes in that pattern
- `side`: where the gallery goes: "right", or "bottom" for a row under the network
- `show`: true prints the table

Example: typedMotifs(dept)

### `useModel(provider, model=None, url=None)`

Pick the language model GUESS uses to help write code.

**Arguments**

- `provider`: "anthropic", "openai", "ollama", "lmstudio" or "custom" (any OpenAI-compatible server)
- `model`: the model's name (default: the provider's first one, if it has one we can name)
- `url`: the server's address, for "custom", e.g. "http://localhost:8080/v1"

Example: useModel("ollama", "llama3.2")

### `walkDistance(source, method='commute', weight='weight', name=None)`

Measures how far every node is from the source for a random
walker, counting every route rather than only the shortest (the
electrical view of random walks, Doyle and Snell 1984). Two nodes
joined by many routes are close even when no single path is short,
which makes it a semantic distance in word networks. Directions are
ignored. Nodes the walker can't reach get None. Returns the field.

**Arguments**

- `source`: the node to measure from (if given a set, its first node)
- `method`: "commute" (the expected number of steps to walk from the source to the node and back) or "resistance" (the effective resistance between them, treating each edge as a resistor of 1/weight; commute time is this times twice the total weight)
- `weight`: edge field used as the edge weights; edges with weight 0 or less are left out (None: every edge counts 1)
- `name`: node field the distances are stored in (default: named after the method)

Example: walkDistance(v, "resistance")

### `wordCloud(field, count=80, stopwords=None, minLength=3)`

Show the most frequent words in a text field as a word cloud in the
dock (as Gephi's Word Cloud plugin), sized by how many times each
occurs. Hovering a word lights up the nodes (or edges) whose text
contains it; clicking selects them. Common English words are left
out.

**Arguments**

- `field`: a node or edge text field
- `count`: how many words to show
- `stopwords`: more words to leave out, a list
- `minLength`: the shortest word kept, in letters

### `workload(agent='agent', task='task', knowledge='knowledge', resource='resource', relation=None, count=10)`

Gives each agent of a meta-network (see metaNetwork) ORA's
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

Prints the top agents by cognitive demand and returns the
cognitive_demand field.

**Arguments**

- `agent`: the class name of agents (the value of the meta-network's class field)
- `task`: the class name of tasks
- `knowledge`: the class name of knowledge
- `resource`: the class name of resources
- `relation`: only ties with this relation value count, or a dict by block, e.g. {"AA": "advice"} (A agent, T task, K knowledge, R resource: only advice ties between agents, every tie in the other blocks); default: every tie
- `count`: how many agents to print

### `zoomGroups(fields, show=None, at=None, smallest=2, transition=None, **options)`

Draws each group of nodes with the same value as one node from far away;
zooming in on a group opens it into its members (it opens once its node is
big enough on screen, so groups near where you zoom open first). Clicking
a group zooms in on it; Shift+click selects its members. Only the display
changes: queries, undo and saved states still see every node.
zoomGroups(None) turns it off.

**Arguments**

- `fields`: a node field, or a list of fields from coarse to fine to nest them, e.g. [region, country] or louvainLevels(); None turns zoom groups off
- `show`: how a group is drawn: None or "node", a plain node; "hull", a closed group as the shape around its members, with its name, and an open one as a faint shape behind them (shape="box", "roundbox", "ellipse" or "blob" instead of the convex hull); or any representation of showGroupsAs, e.g. show="pie", by=dept, drawn as a node
- `at`: zoom at which every group opens (1 is the whole graph in view) (default: each opens when its node is big enough on screen)
- `smallest`: fewest members a group needs
- `transition`: "spread" moves the members out of a group as it opens (and back as it closes); "fade" fades them in where they are, as the group fades out (default: hulls fade, other groups spread)

Example: zoomGroups([region, country])

### `zoomLimitBy(field, start=4.0, end=0.0, limit='labelzoom', transform='linear')`

Set a zoom limit for each node (or edge, for an edge field) from a
numeric field: the lowest value gets start, the highest end, the rest
in between. Zoom is relative to the whole graph in view (1).
degree >> labelzoom(4, 0) is the same as zoomLimitBy(degree, 4, 0).

**Arguments**

- `field`: the number field to set limits by
- `start`: zoom for the lowest value (with labelzoom 4: its label shows from 4x zoom in)
- `end`: zoom for the highest value (0: always shown)
- `limit`: which limit to set: "labelzoom", "minzoom" or "maxzoom"
- `transform`: "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

Example: zoomLimitBy(degree, 4, 0)

## Undo, redo, history and logging

### `history()`

history() lists every command run this session, in order.

### `log(filename='session.py')`

Start recording every successful command (save with stopLog()).

**Arguments**

- `filename`: name of the file stopLog() saves the log to

### `redo()`

redo() re-applies the last command undone with undo().

### `saveHistory(filename='history.py')`

Download every command run this session as a script. Each cell
starts with a `# %%` line: opening the file in GUESS runs it as those
cells again (execfile runs it as one script).

**Arguments**

- `filename`: name of the script file

Example: saveHistory("work.py")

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

The node and everything within a few hops of it (ignoring direction).

**Arguments**

- `node`: the center node
- `depth`: how many hops out to go

### `giantComponent()`

The nodes of the largest connected component (ignoring direction).

### `graphStats()`

Print a summary: size, density, degree, components, diameter, average
path length, clustering, transitivity, degree assortativity, reciprocity
(directed edges) and (if computed) modularity.

### `groupsOfSize(field, smallest, largest=None)`

The nodes (or edges) whose value of a field is shared by a group of
a given size, e.g. drop tiny communities with
showOnly(groupsOfSize(louvain_class, 5)).

**Arguments**

- `field`: a node or edge field whose values define the groups
- `smallest`: the fewest members a group may have
- `largest`: the most members a group may have (default: no limit)

### `heatMap(node, start='#d7191c', end='#2c7bb6', middle='#8e5fbf', unreachable='#bdbdbd', spread=True, palette=None, name='hops')`

Color every node by its distance (hops, ignoring direction) from a
node: red at the node, through violet, to blue for the farthest, gray
if unreachable. The distance is stored in a node field (-1 if
unreachable), which is returned. Gephi's heat map tool.

**Arguments**

- `node`: the node to measure from
- `start`: color of the node itself
- `end`: color of the farthest nodes
- `middle`: color halfway; None blends straight from start to end
- `unreachable`: color of nodes with no path to node
- `spread`: true spaces the colors by how many nodes are at each distance, so every band is visible; false spaces them by distance alone
- `palette`: a color scale to use instead of start/middle/end, e.g. "magma_r" (see palettes)
- `name`: the node field that gets the distances

Example: heatMap(v1, palette="magma_r")

### `interEdges(field)`

Edges joining nodes with different values of the field.

**Arguments**

- `field`: a node field, e.g. dept or louvain_class

### `intraEdges(field)`

Edges whose two endpoints share the field's value (e.g. edges inside
each community).

**Arguments**

- `field`: a node field, e.g. dept or louvain_class

### `kCore(k)`

The nodes of the k-core: the largest subgraph in which every node
has at least k neighbors.

**Arguments**

- `k`: the least number of neighbors each node keeps

Example: showOnly(kCore(3))

### `louvainClusters(resolution=1.0, seed=0, name='louvain_class')`

Find communities by Louvain modularity optimization (Gephi's
Modularity statistic) using edge weights, store each node's community
in a field (0 = largest) and return the communities.
louvainClusters() >> color colors by them.

**Arguments**

- `resolution`: above 1 gives more, smaller communities; below 1 fewer, larger ones
- `seed`: random seed; None varies the result between runs
- `name`: the node field that gets each node's community number

### `modularity(field, resolution=1.0, twoMode=None)`

The modularity Q of the partition given by a node field, e.g.
modularity(dept), modularity(louvain_class).

**Arguments**

- `field`: the node field whose values define the groups
- `resolution`: weighs the expected edges as in louvainClusters: above 1 favors smaller communities
- `twoMode`: a node field marking the two sides of a two-mode network; gives Barber's bipartite modularity Q_B instead (only links across the sides are expected; weighted by the edge field weight if there is one). Default: ordinary modularity

Example: modularity(twomode_class, twoMode=kind)

### `mutualEdges()`

Directed edges whose reverse edge also exists.

### `paint(node, color, depth=0)`

Color a node and, optionally, everything near it (Gephi's brush).

**Arguments**

- `node`: the node to color
- `color`: the color to give it
- `depth`: also color everything within this many hops of it

### `radius()`

The smallest eccentricity among nodes with at least one neighbor.

### `recompute(*fields)`

Computed fields (betweenness, pagerank, component, ...) recalculate
themselves when read after the graph has changed, so this is rarely
needed: recompute(pagerank, ...) forces it now (e.g. for a field you
had overwritten, which then follows the graph again); recompute() redoes
every computed field that has been used so far.

### `revealUpTo(step, field='born')`

Play back a network's growth: nodes whose field value is at most
step are shown and the rest hidden, and an edge is shown once both its
ends are (and, if edges have the field too, once its own value is at
most step). Edges with a `died` field (as makeGrowingNetwork's removed
edges have) disappear again from that step on. Returns the nodes and
edges that arrive at exactly this step (to highlight them).

**Arguments**

- `step`: the step to show the network at (a number)
- `field`: the node (and optionally edge) field holding the step each element arrives at

The way to animate a growing network: build the final network first,
give every node (and edge) the step it arrives at, lay it out once,
center(g.nodes) to fit the final picture, then call revealUpTo(0),
revealUpTo(1), ... from a timer, so nodes appear where they will stay.

### `setStyle(items, **fields)`

Set fields, given as keywords, on every node and edge in items that
has them: size sets a node's width and height, width an edge's width (a
node's width is its size), and an edge skips node-only fields such as
style. The Edit bar's Brush runs it.

**Arguments**

- `items`: the nodes and edges to change

Example: setStyle(items, color=red, size=20, style="diamond", width=3)

### `shortestPath(source, target, weight=None)`

The nodes and edges of a shortest path from source to target
(following edge direction), or an empty set if there is none.

**Arguments**

- `source`: the start node
- `target`: the end node
- `weight`: an edge field read as each edge's length (weight="weight", weight=km); None counts hops

Example: shortestPath(v1, v9).color = red

### `showAll()`

Make every node and edge visible again.

### `showOnly(seq, induced=False)`

Hide every node and edge not in seq. Undo with showAll(). As
subgraph does.

**Arguments**

- `seq`: the nodes and edges to keep: a set of nodes keeps the edges among them; a set with edges keeps just those edges and their endpoints, plus any nodes listed (showOnly(shortestPath(a, b)) shows the path and nothing else)
- `induced`: true keeps every edge among the shown nodes, even when seq lists edges

### `styleLike(items, source)`

Give nodes (or edges) the look of another one: color, outline, shape,
size and label style (an edge's color, width, line, arrowhead and label
style). Names, labels and other fields stay. New nodes and edges drawn
in Edit mode take the look of the last one edited.

**Arguments**

- `items`: the nodes or edges to restyle (only those of the same kind as source change)
- `source`: the node or edge to copy the look from

## Clustering and generators

### `biComponentClusters(name='bicomponent_class')`

The biconnected components (ignoring edge direction), largest first.
A cut node belongs to several; its field holds the largest one it is
in, and -1 for nodes in none (isolated nodes).

**Arguments**

- `name`: node field to store each node's component in

### `edgeBetweennessClusters(count, name='edgebetweenness_class')`

Splits the graph into communities with Girvan-Newman (removing the
edges of highest betweenness), stores each node's community in a field
(0 = largest) and returns the communities.

**Arguments**

- `count`: how many communities to split into (it stops at the first split with at least this many)
- `name`: node field to store each node's community in

### `makeBarabasiAlbertRandom(*args, seed=0)`

makeBarabasiAlbertRandom(vert, edges, evolve): preferential attachment; starts from `vert` nodes and adds `evolve` nodes with `edges` edges each. The field `born` records the step each node and edge arrived (0 for the seeds), so revealUpTo(step) can replay the growth.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeEppsteinRandom(*args, seed=0)`

makeEppsteinRandom(nodes, edges, r): power-law graph by r rounds of degree-biased rewiring of a uniform random graph (Eppstein & Wang).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeErdosRenyiRandom(*args, seed=0)`

makeErdosRenyiRandom(nodes, p): each edge present with probability p.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeKleinbergRandom(*args, seed=0)`

makeKleinbergRandom(size, clust): Kleinberg small world on a size x size grid with one long-range edge per node, chosen with probability ~ distance^-clust; the fields gx and gy give each node's grid coordinates (for greedy routing by lattice distance).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeLattice1DRandom(*args, seed=0)`

makeLattice1DRandom(nodes, toroidal): a path (or ring if toroidal).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeLattice2DRandom(*args, seed=0)`

makeLattice2DRandom(size, toroidal): a size x size grid (torus if toroidal).

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeSimpleDirectedRandom(*args, seed=0)`

makeSimpleDirectedRandom(nodes, edges): uniform random directed graph.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `makeSimpleRandom(*args, seed=0)`

makeSimpleRandom(nodes, edges): uniform random undirected graph.

**Arguments**

- `seed`: picks the random graph: the same seed gives the same graph; None gives a new one each time

### `weakComponentClusters(name='weakcomponent_class')`

The connected components (ignoring edge direction), largest first;
each node's component number is stored in a field (0 = largest).

**Arguments**

- `name`: node field to store each node's component in

## More measures: Katz, prestige, bridging, cliques, MDS, k-brace; field tools and generators

### `castField(field, type)`

Changes a field's type and converts its values: "12" becomes 12, 3.7
becomes 3, "yes" becomes true. Values that can't be converted are counted
and left empty. One undo step.

**Arguments**

- `field`: the node or edge field to change
- `type`: the new type: INTEGER, DOUBLE, BOOLEAN or VARCHAR

Example: castField(age, INTEGER)

### `cliques(smallest=3, limit=1000)`

Finds every maximal clique (a group where everyone is linked to everyone,
that no other node could join), ignoring edge direction; largest first.
largestCliques() gives just the biggest ones.

**Arguments**

- `smallest`: fewest nodes a clique needs to be listed
- `limit`: most cliques to return

### `copyColors(fromGraph, field='name')`

Gives each node the color of the matching node in another graph of this
session, so the same people look the same in both (Gephi's Node Color
Manager). Nodes with no match keep their color. One undo step.

**Arguments**

- `fromGraph`: name of the other graph to take colors from
- `field`: node field that must match between the two graphs

Example: copyColors("other")

### `copyLayout(fromGraph, field='name')`

Gives each node the position of the matching node in another graph
of this session (as sna's coord= reuse: the same people in the same
places across two relations). Nodes with no match keep their place.
One undo step.

**Arguments**

- `fromGraph`: name of the other graph to take positions from
- `field`: node field that must match between the two graphs

Example: copyLayout("contiguity")

### `evaluateLinks(method='adamic_adar', hide=0.1, seed=0, show=True, fields=None)`

Tests how well predictLinks would have done: it hides a share of the
edges, scores the unlinked pairs from what's left, and reports precision
(of the top-scored pairs, as many as were hidden, how many are hidden
edges) and AUC (how often a hidden edge outscores a pair that was never
linked; 0.5 is chance). The graph isn't changed. Returns {"precision",
"auc"}, or one such dict per method for "all".

**Arguments**

- `method`: as in predictLinks: "adamic_adar", "jaccard", "common" or "resource"; "all" compares them
- `hide`: share of the edges to hide, 0 to 1
- `seed`: random seed for choosing the hidden edges
- `show`: true prints the results
- `fields`: as in predictLinks: node fields whose shared values count as shared neighbors

Example: evaluateLinks(fields=[dept]) shows whether the attributes help

### `geoVectors(edges=None, lat=None, lon=None)`

Stores each edge's compass bearing (degrees from north, from node1 to
node2) in `bearing` and its great-circle length in `km`, and summarizes
the edges: their mean length and its standard deviation, and the resultant
vector (the edges added up as arrows, as east and north kilometres) with
its size and bearing. Returns the summary as a dict.

**Arguments**

- `edges`: the edges to summarize (default: all)
- `lat`: node field holding latitude (default: found as geoLayout finds it)
- `lon`: node field holding longitude (default: found as geoLayout finds it)

Example: geoVectors(lat=y, lon=x)

### `kBrace(k=2)`

The k-brace: what's left after repeatedly removing every edge whose two
ends have fewer than k neighbors in common (an edge's embeddedness),
ignoring direction. Weakly embedded ties go; the dense core stays. (It
equals the (k+2)-truss: each remaining edge lies in at least k triangles.)
Returns the edges.

**Arguments**

- `k`: neighbors in common each remaining edge's ends need

Example: showOnly(kBrace(2))

### `makeBarabasiAlbertAging(n, m, aging=1.0, seed=0)`

Grows a preferential-attachment network in which old nodes lose their
appeal: each new node links to existing ones chosen with probability
proportional to degree x age^-aging (age in steps since the node arrived;
Dorogovtsev and Mendes' model). The field `born` records the step each
node and edge arrived (0 for the starting clique), for revealUpTo.

**Arguments**

- `n`: how many nodes
- `m`: how many edges each new node brings
- `aging`: how fast appeal fades: 0 is plain Barabasi-Albert; larger values favor recent nodes
- `seed`: random seed (the same seed gives the same graph)

### `makeGeometricRandom(n, radius, seed=0)`

Scatters nodes in the unit square and links every two closer than a radius
(a random geometric graph: sensor and contact networks). Nodes are drawn
where they fell.

**Arguments**

- `n`: how many nodes
- `radius`: link distance, as a share of the square's side
- `seed`: random seed (the same seed gives the same graph)

### `makePowerlawCluster(n, m, p, seed=0)`

Grows a scale-free network with clustering (Holme and Kim): preferential
attachment, with triangle-closing edges mixed in.

**Arguments**

- `n`: how many nodes
- `m`: how many edges each new node brings
- `p`: chance each preferential edge is followed by a triangle-closing one
- `seed`: random seed (the same seed gives the same graph)

### `makeWattsStrogatz(n, k, p, seed=0)`

Replaces the graph with a Watts-Strogatz small world: nodes on a ring, each
linked to its nearest neighbors, then each edge rewired at random. Nodes
are drawn on the ring.

**Arguments**

- `n`: how many nodes
- `k`: how many nearest neighbors each node is linked to
- `p`: chance each edge is rewired (0 keeps the ring lattice; 1 is close to random)
- `seed`: random seed (the same seed gives the same graph)

### `mds(dims=2, weight=None, name='mds')`

Places the nodes by classical multidimensional scaling of their
shortest-path distances, storing the coordinates in fields mds1, mds2, ...
and returning them as a list. Unreachable pairs count as one more than the
longest distance. scatterLayout(mds1, mds2) draws them. (mdsLayout() is
different: it scales edge weights, with every other pair at distance 1.)

**Arguments**

- `dims`: how many dimensions (coordinates per node)
- `weight`: edge field read as a distance (default: none, distances in hops)
- `name`: prefix for the coordinate fields: name1, name2, ...

### `readNames(filename, field='name')`

The nodes whose name (or other field) appears in a text file: one per
line, or separated by commas, semicolons, tabs or spaces. Says how many
listed names matched no node. showOnly(readNames("keep.txt")) keeps just
them (Gephi's FilterFromFile).

**Arguments**

- `filename`: the text file of names
- `field`: node field to match the names against

### `weightedBridging(weight='weight', name='wbridging')`

Bridging centrality for weighted networks: a strong tie (big weight) counts
as a short one (distance 1/weight), so shortest paths prefer strong ties.
Stores weighted betweenness (raw, direction ignored) x bridging_coef.
Edges with weight 0 or less are left out. The weighted betweenness on its
own is the computed field `wbetweenness` (normalized, following
direction).

**Arguments**

- `weight`: edge field holding the tie strengths
- `name`: node field to store the result in

## More clustering: Chinese Whispers, MCL, DBSCAN, MCODE, overlapping communities

### `chineseWhispersClusters(iterations=20, weight='weight', seed=0, name='cw_class')`

Finds communities by Chinese Whispers (Biemann 2006): every node starts
in its own class and repeatedly takes the class with the most (weighted)
ties among its neighbors. Fast and parameter-free; the number of
communities isn't chosen in advance. Returns the communities.

**Arguments**

- `iterations`: how many rounds of updates (default 20)
- `weight`: the edge field read as tie strength (default "weight"; None: every tie counts 1)
- `seed`: seed for the update order (default 0; None varies the result)
- `name`: node field to store the community in, 0 = largest (default "cw_class")

### `cliquePercolationClusters(k=3)`

Finds overlapping communities by clique percolation (Palla et al. 2005):
a community is a chain of k-cliques that share k-1 nodes, so a node can
be in several (and many nodes are in none). Stores cpm_classes (e.g.
"0;2"; "" for none) and cpm_count; returns the communities, largest
first. showOverlaps(...) draws them.

**Arguments**

- `k`: clique size, 2 or more (default 3)

### `dbscanClusters(fields=('x', 'y'), eps=None, minPts=4, name='dbscan_class')`

Groups nodes that lie close together on screen with DBSCAN (Ester et
al. 1996): a cluster is a dense region (at least minPts nodes within eps
of each other), and nodes in sparse areas are noise (class -1). Returns
the clusters.

**Arguments**

- `fields`: numeric node fields to measure distance in (default: the positions, x and y). Fields aren't rescaled, so give them comparable ranges
- `eps`: the neighborhood radius (default: picked from the knee of the sorted k-distance curve, and printed)
- `minPts`: how many nodes make a dense region (default 4)
- `name`: node field to store the cluster in (default "dbscan_class")

Example: dbscanClusters((degree, pagerank))

### `egoSplitClusters(resolution=1.0, smallest=2, seed=0)`

Finds overlapping communities by ego-splitting (Epasto, Lattanzi and
Paes Leme, KDD 2017): each node is split into one copy per group of its
neighbors that know each other (family, work, school), each edge joins
the right copies, Louvain clusters the copies, and a node belongs to
every community one of its copies lands in. Unlike clique percolation,
every connected node gets at least one community. Stores ego_classes
("0;2") and ego_count; returns the communities, largest first.
showOverlaps(ego_classes) draws them. Direction is ignored.

**Arguments**

- `resolution`: Louvain's resolution, as for louvainClusters (default 1; higher gives smaller communities)
- `smallest`: communities of fewer nodes than this are dropped (default 2)
- `seed`: seed for Louvain (default 0)

### `linkCommunities(threshold=None, smallest=2)`

Finds overlapping communities by clustering edges (Ahn, Bagrow &
Lehmann 2010): two edges sharing a node are similar when their other
ends have similar neighborhoods; edges are merged by single linkage and
the dendrogram is cut. Each edge gets link_class; a node belongs to the
communities of its edges (link_classes "0;3", link_count). Returns node
communities, largest first.

**Arguments**

- `threshold`: the similarity (0-1) to cut the dendrogram at (default: where partition density is highest)
- `smallest`: communities of fewer edges than this are dropped (link_class -1; default 2)

### `mclClusters(inflation=2.0, expansion=2, loops=True, iterations=100, name='mcl_class')`

Finds clusters by the Markov Cluster algorithm (MCL, van Dongen 2000):
random walks are expanded and then "inflated" until flow stays inside
clusters. Uses edge weights. Works on connected pieces of up to 3000
nodes. Returns the clusters.

**Arguments**

- `inflation`: the granularity, more than 1 (1.2 to 5, default 2): higher gives more, smaller clusters
- `expansion`: how many steps each random walk is expanded by, 2 or more (default 2)
- `loops`: true (default; recommended) adds self loops
- `iterations`: the most rounds to run before stopping (default 100)
- `name`: node field to store the cluster in (default "mcl_class")

### `mcodeClusters(degreeCutoff=2, scoreCutoff=0.2, haircut=True, fluff=False, fluffDensity=0.1, kCore=2, maxDepth=100, name='mcode_class')`

Finds densely connected regions with MCODE (Bader & Hogue 2003), made
for protein complexes in interaction networks. Each node is weighted by
the density of the highest k-core of its neighborhood; complexes grow
from the heaviest seeds. Defaults are the paper's. Also stores
mcode_score (the node weight); returns the complexes, best first, and
prints their scores (density x size).

**Arguments**

- `degreeCutoff`: nodes with fewer neighbors than this are not scored (default 2)
- `scoreCutoff`: complexes grow through neighbors weighing at least (1 - scoreCutoff) of the seed's (default 0.2)
- `haircut`: true (default) trims each complex to its kCore-core
- `fluff`: true adds dense neighbors to each complex (default false)
- `fluffDensity`: how dense a neighbor's neighborhood must be for fluff (default 0.1)
- `kCore`: complexes without a k-core of at least this k are dropped (default 2)
- `maxDepth`: how many steps from the seed a complex may grow (default 100)
- `name`: node field for the complex, 0 = best scoring, -1 = in none (default "mcode_class")

### `nonBacktrackingClusters(count=None, seed=0, name='nb_class')`

Finds communities by spectral clustering with the non-backtracking
matrix (Krzakala et al. 2013): unlike the adjacency or Laplacian, it
keeps working in sparse networks right down to the limit where
communities can be detected at all, and the number of its real
eigenvalues outside the bulk says how many groups there are. Direction
and weights are ignored. Up to 2000 nodes. Returns the communities.

**Arguments**

- `count`: how many communities (default: as many as the spectrum shows)
- `seed`: seed for the clustering (default 0)
- `name`: node field to store the community in, 0 = largest (default "nb_class")

### `showOverlaps(communities, hulls=False, unassigned='lightgray', palette=None)`

Shows overlapping communities: each gets its own color, a node in one
takes that color, a node in several is drawn as a pie with a slice per
community. removePies() goes back to plain nodes.

**Arguments**

- `communities`: the result of cliquePercolationClusters() or linkCommunities(), any set of sets, or a field listing them (cpm_classes, link_classes, or a class field)
- `hulls`: true also shades each community
- `unassigned`: color for nodes in no community (default "lightgray")
- `palette`: a color scale or a list of colors for the communities (default: distinct colors)

### `slpaClusters(iterations=20, threshold=0.1, seed=0, name='slpa')`

Finds overlapping communities by SLPA, speaker-listener label
propagation (Xie, Szymanski & Liu 2011): label propagation in which
every node remembers every label it has heard, so a node between groups
keeps several. Stores <name>_classes ("0;2"), <name>_count and
<name>_class (each node's main community, for comparing with
partitions). showOverlaps(slpa_classes) draws them. Direction and
weights are ignored. Returns the communities.

**Arguments**

- `iterations`: how many rounds of label propagation (default 20)
- `threshold`: the share of a node's memory a label needs for the node to belong to it (0-0.5, default 0.1); higher gives fewer overlaps (0.5 or more: none)
- `seed`: seed for the propagation (default 0; None varies the result)
- `name`: prefix for the fields (default "slpa")

## Comparing layers (multiplex), edge curvature, how sure a centrality ranking is

### `centralityRange(measure='betweenness', trials=50, drop=0.1, top=10, seed=0, show=True)`

Asks how much a centrality ranking depends on the exact edges: it
recomputes the measure many times, each time on a copy with a random
share of the edges removed (as if they had been missed when the data was
collected). Node fields <measure>_low and <measure>_high get the 5th and
95th percentiles, <measure>_top the share of trials in which the node was
in the top `top`. A hub whose top share is near 1 is a safe call, one
near 0.5 could easily be another. The graph isn't changed. Returns
{name: (low, high)}.

**Arguments**

- `measure`: a computed node field (betweenness, pagerank, closeness, eigenvector, coreness, katz, ...)
- `trials`: how many times to recompute it (default 50)
- `drop`: the share of edges removed each time (default 0.1)
- `top`: how many top nodes count as "the top" (default 10)
- `seed`: random seed
- `show`: true prints the current top nodes with their ranges

Example: centralityRange(betweenness)

### `layerStats(kind, order=None, show=True)`

Compares the layers of a multiplex network: one set of nodes, several
kinds of edge told apart by an edge field (direction ignored). It
prints, per layer, the nodes with an edge in it, its edges, mean degree
and density; for each pair of layers the edge overlap (the share of pairs
linked in either that are linked in both, Jaccard) and the degree
correlation (do hubs in one layer have many edges in the other?). It
adds node fields `participation` (0 = all of a node's edges in one
layer, 1 = spread evenly over all of them) and `layercount` (layers it
has an edge in), and the edge field `multiplexity` (in how many layers
that pair is linked), so colorize(participation) or g.edges.width =
multiplexity show them. Returns {"layers": {layer: {...}}, "overlap":
{(l1, l2): share}, "correlation": {(l1, l2): r}}.

**Arguments**

- `kind`: the edge field whose values name the layers
- `order`: a list of layer values, setting their order (and leaving out the others; default: sorted)
- `show`: true prints the comparison

Example: layerStats(kind)

## Structure: bridges, cut nodes, backbones, directed graphs, mixing, comparing partitions

### `ancestors(node)`

Every node with a directed path to a node (upstream: what it depends
on or cites, transitively). Undirected edges count both ways.

**Arguments**

- `node`: the node to start from

### `assortativity(field=None, categorical=None)`

Degree assortativity of the graph (positive when hubs link to hubs,
negative when hubs link to small nodes), or homophily by a node field
(near 1 = ties stay within the same value, 0 = random mixing, negative =
ties cross values). Numeric fields use the correlation of values across
edges.

**Arguments**

- `field`: a node field (e.g. dept); default: measure by degree
- `categorical`: true treats a numeric field (a grade, a class number) as categories; false treats a text field's values as numbers (default: decided by the field's type)

### `blockModelClusters(count=4, show=True, name='blockmodel_class')`

Groups the nodes into positions of structurally equivalent nodes: nodes tied to the same others (in the same
directions), whether or not they're tied to each other, which is a
role (teacher, broker, follower), not a community. Profiles are
compared by correlation and merged by average-linkage clustering.
Stores each node's position in a node field (0 = largest) and returns
the positions, with the image matrix (the density of ties from each
position to each other; a dense diagonal means cohesive positions,
dense off-diagonals mean roles that serve each other) in .image. Try
colorize(blockmodel_class), then collapseBy(blockmodel_class) for the
reduced graph. Fine up to a couple of thousand nodes.

**Arguments**

- `count`: how many positions
- `show`: true prints the image matrix
- `name`: the node field for each node's position

### `bridges()`

bridges(): the edges whose removal would split a connected part of the
graph in two (direction ignored; a pair joined by parallel edges is never
a bridge). bridges().color = red shows the weak ties.

### `compareClusters(field1, field2=None, method='nmi', map=True)`

Says how well two partitions of the nodes agree, over the nodes that
have both values, or compares every pair in a list of them, as a table.
Two fields work for edge fields too.

**Arguments**

- `field1`: a field (e.g. louvain_class), or a list of fields to compare every pair of
- `field2`: the field to compare field1 with (leave out when field1 is a list)
- `method`: how to score agreement:

  ```
  "nmi"    normalized mutual information (0..1); rises with
           the number of groups even by chance
  "ami"    adjusted mutual information: NMI corrected for
           chance (0 = chance, 1 = identical; Vinh et al.
           2009), better when groups are small or many
  "ari"    adjusted Rand (0 = chance, 1 = identical);
           "rand" unadjusted
  "vi"     variation of information (0 = identical; a true
           distance, Meila 2007); "nvi" divided by log(n),
           so 0..1
  "zrand"  z-Rand (Traud et al. 2011): standard deviations
           above chance of the pairs grouped together in
           both; best for a partition against node
           attributes, or very different partitions
  ```

  and for overlapping communities (bigclam_classes, cpm_classes, ...; a partition field works too): "onmi" (overlapping NMI, McDaid et al. 2011) or "omega" (the omega index, an adjusted Rand for overlaps)
- `map`: with a list of 3 or more, true plots a map where results that agree sit close together (classical MDS of the distances; not with "zrand")

Example: compareClusters(louvain_class, dept)

### `cutNodes()`

cutNodes(): the nodes whose removal would split a connected part of the
graph (articulation points; direction ignored).

### `descendants(node)`

Every node reachable from a node along directed edges (downstream:
what depends on it, or what it leads to).

**Arguments**

- `node`: the node to start from

### `dyadCensus()`

Counts the pairs of nodes tied both ways (mutual), one way
(asymmetric) and not at all (null), as sna's dyad.census; an
undirected edge counts as a mutual pair. Returns {"mutual",
"asymmetric", "null"}.

### `feedbackEdges()`

feedbackEdges(): directed edges that close cycles (back edges of a
depth-first search, plus self-loops); removing or reversing them leaves
the directed part acyclic. A small set, not necessarily the smallest.

### `mainPath(name=None, weights='spc', method='local', routes=1)`

Finds the main path of a citation (or other flow) network: the chain
of directed edges that the most source-to-sink paths run through
(Hummon and Doreian's main path analysis; Batagelj 2003). Each directed
edge gets its traversal weight in an edge field. Edges closing cycles
(feedbackEdges()) are ignored. Returns the path's nodes and edges. In a
citation network with edges citing -> cited, it runs from recent work
back to the field's foundations.

**Arguments**

- `name`: the edge field for the traversal weights (default: named after weights)
- `weights`: how edges are weighted (splc and spnp are scaled so the largest is 1):

  ```
  "spc"   search path count: source-to-sink paths through
          the edge, as a share of all of them (0..1)
  "splc"  search path link count: paths from any node to
          a sink
  "spnp"  search path node pair: paths from any node to
          any node
  ```
- `method`: "local" starts at the strongest edge and extends both ways along the strongest edge, to a source and a sink (the key-route path); "global" finds the source-to-sink path with the largest total weight
- `routes`: with method="local", start from this many strongest edges and join their paths

### `mixingMatrix(field, show=True)`

Counts the edges between each pair of values of a node field
(dept1-dept1, dept1-dept2, ...), returned as {value: {value: count}}. A
directed edge counts once, in its source's row and its target's column
(advice up vs. down); an undirected edge counts both ways.

**Arguments**

- `field`: the node field (e.g. dept)
- `show`: true prints the counts as a table (with many values, only the 20 most common)

### `percolation(order='random', bond=False, trials=10, seed=0, show=True, alpha=None, theory=False, core=None)`

Gives the size of the largest connected piece for every share of
nodes present, in one pass (the Newman-Ziff algorithm, Newman,
Networks, section 15.5): nodes are added back one at a time, in an
order, and the pieces they join are merged with union-find. Returns
[(phi, S)]: phi the share of nodes present (occupation probability),
S the largest piece as a share of all nodes. The graph isn't changed.
Direction is ignored.

**Arguments**

- `order`: "random" (failures; averaged over trials random orders), "degree" (the hubs are the last to come back, i.e. the first removed by an attack), a node field (highest removed first), or with bond=true "product": explosive percolation, where of two random candidate edges the one joining the smaller pieces goes in first (Achlioptas et al. 2009), so the giant piece appears late and suddenly
- `bond`: true occupies edges instead of nodes: phi is then the share of edges present
- `trials`: how many random orders to average over
- `seed`: random seed for the orders
- `show`: true charts the curve
- `alpha`: with bond=true, makes edges between hubs fail first: an edge joining nodes of degrees k and q stays with a chance proportional to (k q)^-alpha (Hooyberghs et al. 2010, studied on two-mode networks); default: no preference
- `theory`: true (random order only) adds the curve message passing predicts (Karrer, Newman and Zdeborova 2014), dashed, and prints the critical point two ways: Molloy-Reed <k>/(<k^2>-<k>) and 1/lambda of the non-backtracking matrix (better on real networks)
- `core`: k measures the k-core instead of the largest piece (k-core percolation, a sudden collapse for k >= 3; not with bond=true); default: the largest piece

### `reciprocity(method='arc', by=None, name='reciprocated')`

The share of directed edges whose reverse edge also exists (1 = every
tie returned). Undirected edges are left out.

**Arguments**

- `method`: "arc" counts edges; "dyad" counts pairs instead: mutual pairs / pairs with any tie (a -> b, b -> a is one mutual pair, where by edges it is two returned edges); "node" stores each node's share of its partners with whom ties go both ways in a node field; or sna's grecip measures (undirected edges count as mutual pairs): "dyadic" (pairs tied both ways or not at all / all pairs, sna's default), "dyadic.nonnull" (as "dyad"), "edgewise" (as "arc"), "edgewise.lrr" (log of edgewise / density), "correlation" (of i -> j with j -> i over ordered pairs)
- `by`: a node field (e.g. dept): returns a dict of the reciprocity inside each group (method "arc" or "dyad")
- `name`: the node field method="node" writes

### `spanningTree(maximum=False, weight='weight')`

Returns the edges of a minimum spanning tree (a forest if the graph is
in pieces) by edge weight: the cheapest backbone that keeps everything
connected.

**Arguments**

- `maximum`: true keeps the strongest ties instead, a good backbone when weight means strength
- `weight`: the edge field to use (e.g. km); None counts every edge the same

Example: showOnly(spanningTree(maximum=True))

### `transitiveReduction(name='redundant')`

In a directed acyclic graph, finds the edges implied by longer paths
(a -> c when a -> b -> c exists, and repeated edges), marks them in an
edge field and returns them, so transitiveReduction().visible = false
shows the backbone of a citation or dependency graph. Only directed
edges count; cycles are an error (see feedbackEdges).

**Arguments**

- `name`: the true/false edge field that marks redundant edges

### `transitivity(directed=False)`

The share of connected triples that close into triangles (global
clustering coefficient; direction ignored).

**Arguments**

- `directed`: true gives the share of two-step paths i -> j -> k (i and k different) with a direct i -> k as well; undirected edges count both ways (cyclicity() is the share closed by k -> i)

### `triadCensus(show=True, method='batagelj', panel=False, side='right', trials=0, null='degree', seed=0)`

Counts the 16 kinds of directed triads (Holland and Leinhardt): how
often three nodes form a cycle, a transitive triple, a star and so on.
Undirected edges count as mutual. Returns {type: count}, or with trials
{type: {"count", "random", "sd", "z"}}. In a graph with no directed
edges only 003, 102 (one edge), 201 (open triad) and 300 (triangle) can
occur: just those are shown and returned, edges are drawn without
arrows, and null="degree" swaps undirected edges.

**Arguments**

- `show`: true prints the types that occur
- `method`: "batagelj" is Batagelj and Mrvar's algorithm (2001) in numpy: fast on large sparse graphs, slower only when some nodes have very many neighbors; "networkx" counts with networkx's version of the same algorithm (a check)
- `panel`: true also draws the 16 types in a gallery panel beside the network, each with its count; clicking one selects the nodes in triads of that type (003, 012 and 102 have none to select)
- `side`: where the panel goes: "right", or "bottom" (in a row under the network)
- `trials`: 0, or how many random graphs to compare each count with (at least 2): z = (count - random mean) / random sd, red in the panel when far commoner than chance, blue when far rarer
- `null`: the random graphs: "degree" keeps every node's in- and out-degree (arc swaps, as motifCensus), so hubs alone don't make out- and in-stars stand out, but it breaks mutual pairs, so in a graph with many of them every type with one looks common; "man" keeps the numbers of mutual, one-way and empty pairs instead (U|MAN), but not degrees
- `seed`: random seed for the random graphs

## Cohesive subgroups, Krackhardt hierarchy, CONCOR/REGE positions, line graphs, sliding windows

### `concor(splits=1, iterations=50, name='concor_class')`

Split the nodes into positions by CONCOR (Breiger, Boorman and
Arabie 1975): correlate the nodes' tie profiles (whom each sends to
and receives from), then correlate the correlations again and again
until every entry is +1 or -1, which splits the nodes in two. Returns
the positions; showMatrix(order=concor_class) shows the blocks. Nodes
with identical profiles always end up together.

**Arguments**

- `splits`: how many times to split: 1 gives 2 positions, 2 splits each half again (4 positions), and so on
- `iterations`: the most rounds of correlating per split
- `name`: the node field that gets each node's position (0 = largest)

### `crowds(seed=0, name='crowd')`

Find dense peer groups the way Moody's CROWDS does (Moody 2001,
"Peer influence groups: identifying dense clusters in large
networks"), without being told how many. First every node gets random
positions that are averaged with its neighbours' a few times
(recursive neighbourhood means), so tightly tied nodes end up close
together, and nearby nodes form starting groups. Then nodes move to a
neighbouring group, and groups merge, whenever that raises the
modularity, until nothing does. Directions and weights are ignored.
Prints the number of groups and the modularity. Returns the groups.

**Arguments**

- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's group (0 = largest)

### `cyclicity()`

cyclicity(): the share of two-step paths i -> j -> k (i and k
different) that lead back, k -> i: high when ties go round in cycles,
0 in a pure hierarchy. Undirected edges count both ways. Compare
transitivity(directed=true), the share closed forwards by i -> k.

### `factions(count=4, restarts=10, seed=0, name='faction')`

Split the nodes into a given number of groups that are as close as
possible to the ideal of factions, every group fully tied inside and
no ties between groups, as UCINET's FACTIONS does. The fit is the
correlation between the ties and that ideal pattern over all pairs of
nodes (1 = perfect factions); a tabu search moves one node at a time
to the group that raises it most, and the best of several random
starts is kept. Prints the fit and the errors (missing ties inside
groups plus ties between them). Ties count as present or absent;
on a directed graph each direction is its own pair. Returns the
groups; showMatrix(order=faction) shows the blocks.

**Arguments**

- `count`: how many groups
- `restarts`: how many random starts (the best is kept)
- `seed`: random seed, for repeatable results
- `name`: the node field that gets each node's group (0 = largest)

### `hierarchicalClusters(similarity='structural', linkage='average', count=4, name='hclust_class')`

Group nodes by agglomerative clustering: start with each node alone
and keep merging the two most similar groups. Returns the groups;
showDendrogram() then draws the tree and showMatrix(order="dendrogram")
the matrix in its leaf order.

**Arguments**

- `similarity`: "structural" (correlation of tie profiles), "rege" (regular equivalence, as rege()), "hops" (fewer steps apart is more similar), or any square matrix of similarities in the order of g.nodes (for distances, pass their negatives)
- `linkage`: "average" (mean similarity between the groups), "single" (most similar pair: long chains) or "complete" (least similar pair: tight groups)
- `count`: how many groups to cut the tree into
- `name`: the node field that gets each node's group (0 = largest)

Example: hierarchicalClusters("rege", "complete", 3)

### `kPlexes(k=2, smallest=None, limit=1000)`

Find the k-plexes (Seidman and Foster 1978): the largest groups in
which every member is tied to all but at most k-1 of the others, so
one or two missing ties don't break a group up. Returned largest
first. Direction is ignored. The search grows quickly with k and with
dense graphs: raise smallest if it says it stopped early.

**Arguments**

- `k`: each member may miss ties to at most k-1 others (k=1: cliques)
- `smallest`: the least group size kept (default: 2k-1 and at least 3, so every pair in a group is at most two steps apart)
- `limit`: the most groups to return

Example: kPlexes(2, smallest=4)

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

Find the lambda sets (Borgatti, Everett and Shirey 1990): groups of
nodes that no cut of fewer than k edges (anywhere in the graph) can
separate, so ties between members are hard to break even if the group
has few ties inside. Returns the sets, largest first. Direction is
ignored and parallel edges count once. Uses networkx's
k_edge_components.

**Arguments**

- `k`: the level: the fewest edges a cut needs to separate members
- `name`: the node field that gets each node's set (-1 for none)

### `lineGraph(name=None)`

Open the line graph in a new tab: a node for each edge, linked when
the two edges share an end (in a directed graph, when one edge ends
where the other starts). Edge fields become node fields and each node
sits midway along its edge, so betweenness() there ranks the edges.
Parallel edges merge. use() goes back. Uses networkx's line_graph.

**Arguments**

- `name`: the new tab's name (default: "line graph")

### `localBridges(k=3, name='bridge_span')`

Return the local bridges (Granovetter 1973): ties whose two ends
have no other path between them shorter than k steps, the weak ties
that carry news between circles (bridges(), which have no other path
at all, are among them). Direction is ignored.

**Arguments**

- `k`: the least span a tie needs to count as a local bridge
- `name`: the edge field that gets every edge's span: the length of the shortest other path between its ends (2 when the ends share a neighbor, 1 for a parallel edge, -1 when there is none)

### `nClans(n=2, smallest=3, limit=1000)`

Find the n-clans (Mokken 1979): n-cliques whose members are still
within n steps of each other using only paths inside the group, so the
group doesn't lean on outsiders to be close. Returned largest first.
Direction is ignored.

**Arguments**

- `n`: the most steps apart members may be
- `smallest`: leave out groups with fewer members than this
- `limit`: the most groups to return

### `nCliques(n=2, smallest=3, limit=1000)`

Find the n-cliques (Alba 1973): the largest groups whose members are
all within n steps of each other, counting paths through nodes outside
the group too. Returned largest first. A path a-b-c-d has the
2-cliques {a,b,c} and {b,c,d}. Direction is ignored. nClans(n) keeps
only those that are close on their own.

**Arguments**

- `n`: the most steps apart members may be (1 gives ordinary cliques)
- `smallest`: leave out groups with fewer members than this
- `limit`: the most groups to return

### `rege(node=None, iterations=3, name='rege')`

Score how regularly equivalent each pair of nodes is (REGE, White
and Reitz 1983): two nodes are alike when they have ties of the same
kinds (in, out, of the same value) to nodes that are themselves
alike, e.g. two managers with different staff. Parallel edges add to
a tie's value, undirected edges count both ways.
hierarchicalClusters("rege") groups the nodes by it. Up to 300 nodes.

**Arguments**

- `node`: a node to compare with: rege(v1) stores each node's score with v1 in a field and returns the nodes most like v1. Default: return the matrix of scores (0..1) in the order of g.nodes
- `iterations`: rounds of refinement from all pairs alike (3 is usual)
- `name`: the node field that gets the scores when node is given

### `simmelianTies(name='simmelian')`

Mark the Simmelian ties (Krackhardt 1999): ties that are returned
both ways and whose two ends also share a third person with whom both
have returned ties, i.e. ties inside a reciprocated triangle, which
are held to be the strongest and most stable. Undirected edges count
as returned. Returns those edges.

**Arguments**

- `name`: the edge field set true on Simmelian ties

Example: simmelianTies().color = red

### `slidingWindow(time=None, width=1, start=None, step=None, name=None)`

Look at the ties in a window of time. With start, open a new graph
(all the nodes, same places) of the ties in the window: slidingWindow(year,
5, start=1990) keeps ties with 1990 <= year < 1995, and parallel ties
merge into one edge whose weight is the sum of theirs (their number,
unweighted). With no start, slide the window from the first time to
the last and return each window's edges as a set.

**Arguments**

- `time`: an edge field of times (numbers or dates). Default: the existence ranges (addRange): a tie is in a window it overlaps
- `width`: the window's length: a number, or for dates days or a duration such as "2w", "3mo", "1y"
- `start`: where the one window starts (default: slide over all times)
- `step`: how far apart the sliding windows start (default: width)
- `name`: the new graph's name when start is given (default: "window <start>")

Example:

```
w = slidingWindow(year, 5)
showOnly(w[2])
```

### `tieChange(before, after, time=None, width=None)`

Compare the ties at two moments and return {"formed": ...,
"dissolved": ..., "kept": ...}, each a set of edges (a tie is a pair
of nodes, ordered for directed edges). Dissolved edges may be from a
saved state and no longer in the graph.

**Arguments**

- `before`: the first moment: a saved state's name (when both moments are states and time is not given) or a time
- `after`: the second moment, as before
- `time`: an edge field of times: takes the ties up to each time. Default: what exists at each time (ranges, addRange)
- `width`: take only ties in [t, t + width) at each moment (a number, or a duration such as "1y" for dates)

Example:

```
ch = tieChange(1999, 2000)
ch["formed"].color = green
```

### `transitiveClosure(name=None)`

Open a copy of the graph in a new tab with an edge added from every
node to every node it can reach (in an undirected graph, between every
pair in the same piece), marked implied = true; the original edges
stay. use(name) goes back (the message names the original). Uses
networkx's transitive_closure.

**Arguments**

- `name`: the new tab's name (default: "closure")

## Centralization, reach, power and group centrality; ego-network composition (UCINET)

### `centralization(field='degree')`

Freeman's (1979) centralization of the whole graph: how far the most
central node stands above all the others, sum(max - value) over the nodes,
divided by the largest that sum can be on any graph of this size (reached
by a star). 1: a star, everything through one node; 0: every node equally
central (a cycle).

```
centralization(degree)
centralization(betweenness)
centralization(closeness)
centralization(eigenvector)
```

indegree and outdegree use the directed maximum (n-1)^2. Weighted degree is
measured against the same total weight T on a star: instrength and
outstrength against (n-1) x T (one node receives, or sends, everything;
(n-2) x T as for strength when no edge is directed), strength against
(n-2) x T. For any other numeric field there is no known maximum, so it
divides by (n - 1) x (max - min), the observed range (says so when it
does).

**Arguments**

- `field`: the numeric node field to measure, e.g. degree, betweenness, closeness, eigenvector, indegree, strength

### `egoStats(field=None, nodes=None, mode='both', write=False, name='ego')`

Describes every node's ego network (the node, its alters = neighbors, and
the ties among them), one row per ego, as UCINET's Ego Networks does (Burt
1984; Marsden 1987):

```
size        number of alters
ties        pairs of alters tied to each other (either direction)
pairs       pairs of alters, size (size - 1) / 2
density     ties / pairs
broker      pairs of alters not tied (holes ego bridges); nbroker = broker / pairs
reach2      share of the other nodes within two steps of ego
reach_eff   nodes within two steps / size (new contacts per direct one)
```

With a field, the alters' composition: a count per value (n:value) and
share (p:value), heterogeneity (Blau 1 - sum p^2), iqv (Blau scaled to
0..1 by the field's number of values), same (share of alters with ego's
value) and ei (E-I for ego: (different - same) / size). For a numeric
field instead: alter_mean and absdiff (mean |ego - alter|). Returns the
table.

```
egoStats()
egoStats(dept, nodes=[v1, v2])
egoStats(dept, write=true)        # also store the numbers in ego_size, ego_density, ...
```

**Arguments**

- `field`: node field whose values among the alters to describe (default: none, structure only)
- `nodes`: the egos to describe (default: all nodes)
- `mode`: for directed graphs: "both", "out" (whom ego names) or "in" (who names ego)
- `write`: true also stores each column as a node field
- `name`: prefix for those fields: name + "_" + column

### `groupCentrality(nodes)`

How central a set of nodes is as a group (Everett & Borgatti 1999), e.g. a
team or the nodes keyPlayers picks:

```
degree       share of the nodes outside the group tied to a member
closeness    nodes outside / total distance from the group (nearest member)
betweenness  share of pairs outside the group whose shortest paths go
             through a member (counted fractionally)
```

Direction and weights are ignored. Uses networkx's group_* functions.
Returns {"degree": ..., "closeness": ..., "betweenness": ...}.

```
groupCentrality([v1, v2, v3])
groupCentrality(dept == "Sales")
```

**Arguments**

- `nodes`: the group: a list or set of nodes (it must leave some nodes outside)

### `kBetweenness(k=2, name='kbetweenness')`

Betweenness counting only shortest paths of at most k steps (Borgatti &
Everett 2006: brokerage that matters locally, since long chains rarely
carry anything). Like betweenness it counts each pair once in an
undirected graph; directed edges are followed forwards. With k as large as
the diameter it equals betweenness. Written as Brandes' algorithm with the
search cut off at k steps. Stored and returned.

```
kBetweenness(2)
sortBy(kbetweenness)[-5:]
```

**Arguments**

- `k`: longest path, in steps, that counts (1 or more)
- `name`: node field to store it in

### `powerCentrality(beta, name='power')`

Bonacich's (1987) power centrality, c = alpha (I - beta A)^-1 A 1, scaled
(alpha) so the squares of the values add up to the number of nodes.
Directed edges count for the sender. Stored and returned, with .beta and
.limit.

```
powerCentrality(0.1)
powerCentrality(-0.2)
```

**Arguments**

- `beta`: above 0: being tied to well-connected nodes makes you central (like eigenvector centrality as beta nears 1/lambda); below 0: being tied to nodes with few other options gives you power (exchange networks); 0: degree. |beta| must be below 1/lambda, the adjacency matrix's largest eigenvalue (returned as .limit)
- `name`: node field to store it in

### `reachCentrality(k=2, mode='out', name='reach')`

Stores each node's share of the other nodes it reaches within k steps
(Borgatti 2006: who spreads something furthest in a few steps), and in
"dw" + name the distance-weighted reach, the mean over the other nodes of
1/distance (0 for unreachable), so a node 1 step away counts 1, 2 steps
1/2, ... Returns the reach field.

```
reachCentrality(2)
highest(reach, 5)
```

**Arguments**

- `k`: most steps away a node can be and still count (1 or more)
- `mode`: "out" follows directed edges forwards (spreading), "in" backwards, "both" either way
- `name`: node field for the reach (the distance-weighted reach goes in "dw" + name)

## networkx bridge and sample graphs

### `fromNetworkX(G, name=None)`

Replace the graph with a networkx graph: its node and edge attributes
become fields (types from the values), `pos` or x/y give positions
(otherwise a spring layout), and direction is kept. String keys become
node names; other keys become n0, n1, ... with the original in `nxkey`.

**Arguments**

- `G`: the networkx graph
- `name`: open it in a new tab with this name instead and switch to it (use("main") goes back)

Example: fromNetworkX(G)

### `makeSample(name=None)`

Load a classic network. They come with their attributes (karate's
`club`, lesmis' `weight`, davis' `bipartite`) and a spring layout.

**Arguments**

- `name`: karate, lesmis, florentine, davis, petersen, kite, tutte, dodecahedron, caveman or org (default: list them)

Example: makeSample("karate")

### `setField(values, name, kind=None)`

Store a result as a field. The type is taken from the values.
Returns the field.

**Arguments**

- `values`: a dict from nodes (or node names) to values, as networkx centralities return; a dict from node pairs (a, b) or edges to values gives an edge field; a list of node sets (as community algorithms return) gives each node its set's index, largest first
- `name`: the field's name
- `kind`: "edge" makes an edge field from pair keys (default: an edge field when every key is a pair or an edge, else a node field)

Examples:

```
setField(nx.core_number(toNetworkX()), "core")
setField(nx.community.greedy_modularity_communities(toNetworkX()), "greedy")
```

### `toNetworkX(directed=None, visibleOnly=False)`

Return the graph as a networkx graph, to use any networkx algorithm:
node keys are node names, and every field (dept, color, x, y, pagerank
once used, ...) is an attribute; positions are also `pos`.

**Arguments**

- `directed`: true or false forces the type (a mixed graph becomes directed, with undirected edges both ways); default: from the edges
- `visibleOnly`: true leaves out hidden elements

Bring results back with setField:

```
import networkx as nx
setField(nx.katz_centrality(toNetworkX()), "katz")
```

## igraph: communities, large-graph layouts, similarity, patterns, cuts and flows

### `bipartiteLayout(field, hgap=1, vgap=1)`

Draws a two-mode network in two rows, ordering each row to reduce edge
crossings. Without igraph (still loading, or turned off) the rows are
ordered by the barycenter heuristic instead.

**Arguments**

- `field`: a node field with exactly two values, saying which row each node goes in (e.g. bipartite in makeSample("davis"))
- `hgap`: least horizontal gap between nodes in a row, passed to igraph (the drawing is then stretched to fit, so it rarely shows)
- `vgap`: gap between the rows, passed to igraph (the rows are then placed at fixed heights, so it has no visible effect)

Example: bipartiteLayout(bipartite)

### `cohesiveBlocks(name='cohesion')`

Finds nested groups that stay connected after removing any k-1 nodes
(Moody and White's cohesive blocking): a structural view that k-cores
miss. Returns the blocks, most cohesive last. Slow beyond a few thousand
nodes (refuses above 5,000).

**Arguments**

- `name`: node field that gets each node's highest cohesion (the k of the most cohesive block it is in)

### `cutDendrogram(count)`

Re-cuts the hierarchy of the last walktrapClusters or
fastGreedyClusters into a different number of communities, in the same
field, e.g. driven by a Slider to explore coarser and finer groupings.

**Arguments**

- `count`: how many communities (a graph in pieces gets at least one per piece)

Example: cutDendrogram(5)

### `dhLayout(seed=0)`

The Davidson-Harel layout: simulated annealing that spreads nodes evenly
and avoids edge crossings and nodes on edges. Slow but tidy: for figures
of up to a few hundred nodes (refuses above 2,000).

**Arguments**

- `seed`: any number repeats the layout; None varies it

### `dominatorTree(root, name='idom')`

Follows directed edges from a root and finds, for every node it reaches,
its immediate dominator: the last node every path from the root must pass
through (who controls access to whom). Returns the nodes the root reaches.

**Arguments**

- `root`: the node to start from
- `name`: node field each node's immediate dominator (a node name) is stored in; None for the root and nodes it can't reach

Example: dominatorTree(v1)

### `drlLayout(preset='default', seed=0)`

A force-directed layout for large graphs (DrL / OpenOrd): tens of
thousands of nodes in seconds, with clusters pulled well apart.

**Arguments**

- `preset`: "default", "coarsen" (more separated clusters), "coarsest", "refine" (polish the current layout) or "final"
- `seed`: any number repeats the layout; None varies it

Example: drlLayout("coarsen")

### `eigenvectorClusters(count=None, name='eigen_class')`

Splits the graph repeatedly by the leading eigenvector of the
modularity matrix (Newman). Returns the communities.

**Arguments**

- `count`: the most communities to make (default: split until modularity stops improving)
- `name`: node field the communities are stored in

### `fastGreedyClusters(count=None, name='fastgreedy_class')`

Merges communities greedily by modularity (Clauset-Newman-Moore),
building a hierarchy, and cuts it into communities; cutDendrogram(count)
re-cuts it. Returns the communities.

**Arguments**

- `count`: how many communities to cut the hierarchy into (default: where modularity is highest); a graph in pieces gets at least one per piece
- `name`: node field the communities are stored in

### `findPattern(pattern, induced=False, limit=100)`

Finds every place where a small pattern occurs in the graph (subgraph
isomorphism, LAD algorithm). Returns the matches, each a set of nodes; the
same nodes matched in another order count once.

**Arguments**

- `pattern`: a list of pairs, e.g. [("a","b"), ("b","c"), ("c","a")] for triangles, or a networkx graph (after import networkx as nx: nx.cycle_graph(4), nx.star_graph(3))
- `induced`: true requires no extra edges among the matched nodes
- `limit`: the most matches to return

Example: findPattern([("a","b"), ("b","c"), ("c","a")])

### `fluidClusters(count, seed=0, name='fluid_class')`

Splits a connected graph into an exact number of communities (fluid
communities); edge weights are ignored. On a graph in pieces run it on one
part, e.g. in subgraph(giantComponent()). Returns the communities.

**Arguments**

- `count`: how many communities
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in

Example: fluidClusters(4)

### `infomapClusters(trials=10, seed=0, name='infomap_class')`

Finds communities by Infomap (how a random walker's flow stays inside
groups), following edge direction and weights; a good choice for directed
networks such as citations or web links. Returns the communities.

**Arguments**

- `trials`: how many times to run it, keeping the best result
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in

### `labelPropagationClusters(field=None, seed=0, name='lpa_class')`

Finds communities very fast (linear time) by letting each node adopt its
neighbors' most common label; good for very large graphs, rougher than
Leiden. Returns the communities.

**Arguments**

- `field`: a node field to start from: nodes with a value keep it and the rest are filled in (semi-supervised) (default: every node starts with its own label)
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in

### `largestCliques()`

largestCliques() returns the largest cliques (groups where everyone is
linked to everyone), each a set of nodes. Exponential in the worst
case, fast on sparse graphs.

### `leidenClusters(resolution=1.0, objective='modularity', iterations=-1, seed=0, name='leiden_class', initial=None)`

Finds communities with the Leiden algorithm (better than Louvain: every
community is internally connected) and stores them in a node field
(0 = largest community); returns the communities.

**Arguments**

- `resolution`: above 1 gives more, smaller communities; with "CPM" it is a density, typically 0.001-0.1
- `objective`: "modularity" or "CPM" (constant Potts model, which avoids modularity's resolution limit: it can find small communities in a big graph)
- `iterations`: how many passes to make; -1 runs until nothing changes
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in
- `initial`: a node field to start from (e.g. an earlier clustering), so a small change to the graph gives a similar result (clusterStates does this through a sequence of states); nodes with no value start alone (default: start from scratch)

Example: leidenClusters(objective="CPM", resolution=0.01)

### `lglLayout(root=None, seed=0)`

The Large Graph Layout: grows the drawing outward from a root node,
suited to big, tree-like networks. A graph in pieces gets its pieces drawn
on top of each other; binPackLayout() afterward separates them.

**Arguments**

- `root`: the node to grow from (default: a random one)
- `seed`: any number repeats the layout; None varies it

Example: lglLayout(v1)

### `maxFlow(source, target, capacity=None, name='flow')`

Computes the maximum flow from source to target, following edge
direction when the graph has directed edges. Each edge's flow is stored in
an edge field; returns the total.

**Arguments**

- `source`: the node the flow starts at
- `target`: the node the flow ends at
- `capacity`: an edge field giving each edge's capacity (default: every edge carries 1, so the flow counts edge-disjoint routes)
- `name`: edge field each edge's flow is stored in

Example: maxFlow(v1, v9, capacity=weight)

### `maxMatching(field=None)`

Returns a largest set of edges with no node in two of them (pairs
everyone it can).

**Arguments**

- `field`: in a two-mode network, a node field with two values: matches only across them, using edge weights (default: any pairs, ignoring weights)

### `minCut(source, target, capacity=None)`

Returns the fewest edges whose removal separates two nodes (direction
ignored). Prints the cut's size.

**Arguments**

- `source`: the node on one side
- `target`: the node on the other side (a different node)
- `capacity`: an edge field: find the cut of least total capacity instead (default: every edge counts 1)

Example: minCut(v1, v9, capacity=weight)

### `optimalClusters(name='optimal_class')`

Finds the partition with the highest possible modularity (exact, by
integer programming): only for small graphs (up to about 150 nodes), as a
baseline for the other methods. Returns the communities.

**Arguments**

- `name`: node field the communities are stored in

### `personalizedPagerank(seq, damping=0.85, name='ppr')`

Ranks every node by how easily a random walk restarting at the given
nodes reaches it: relevance to a chosen set. Returns the field.

**Arguments**

- `seq`: the node or nodes the walk restarts at (e.g. sel or v1)
- `damping`: chance the walk takes another step rather than restarting
- `name`: node field the scores are stored in

Example: personalizedPagerank(sel)

### `predictLinks(count=20, method='adamic_adar', show=True, add=False, name='predicted', twoMode=None, fields=None, threshold=None)`

Lists likely missing edges: pairs of nodes that aren't linked but share
neighbors. Returns the pairs as (node, node, score), best first. A node's
neighbors never include itself, so self-loops are ignored (networkx and
igraph count a loop as 2 in degree, and differ unless loops are dropped).
Scores are on each method's own scale (jaccard 0-1, the others grow with
shared neighbours), so a threshold suits one method. Edges added by an
earlier add=true count as real ties: remove(predicted != None) first for a
fresh prediction (it warns when there are some). evaluateLinks() tests how
well a method would have predicted.

**Arguments**

- `count`: how many pairs to return (None: all that pass threshold)
- `method`: "adamic_adar" (shared neighbors, rare ones counting more), "jaccard", "common" (count of shared neighbors) or "resource" (resource allocation); with twoMode, "l3" (paths of length 3, each counted 1/sqrt(degrees of its middle nodes); Kovacs et al. 2019; used when method is left at its default) or "sinh" (the odd part of the exponential of the normalized network, Kunegis et al. 2010)
- `show`: true prints the pairs
- `add`: true also adds them as edges with their score in an edge field, so remove(predicted < 0.5) drops weak ones, showOnly(predicted != None) shows them all, colorize(predicted) draws their strength, and undo() takes them away
- `name`: edge field the scores of added edges go in
- `twoMode`: in a two-mode network, the node field that says which side each node is on: only pairs across the sides are scored (the two ends of a missing link share no neighbors there)
- `fields`: node field or list of fields whose shared values count as shared items, as in Adamic & Adar's original Friends and Neighbors (2003): with adamic_adar each shared value adds 1/log(how many nodes have it), so a rare value counts more; pairs then need a shared neighbor or a shared value. Can't be given with twoMode
- `threshold`: keep only pairs scoring at least this (default: no limit)

Example: predictLinks(threshold=0.5, count=None, add=true)

### `rewire(times=None, name=None, seed=0, keep=None)`

Makes a randomized copy of the graph in a new tab keeping every node's
degree (repeated swaps of edge ends): the null model for "is this
structure more than chance?". Compare e.g. transitivity() or modularity
here and there. Edge weights travel with the swapped ends.

**Arguments**

- `times`: how many swaps (default: 10 x the number of edges)
- `name`: name of the new tab (default: "rewired")
- `seed`: any number repeats the result; None varies it
- `keep`: a node field: only swap ends that share its value, so the edges between each pair of values stay the same in number (default: any swap)

Example: rewire(keep=kind) keeps a two-mode network two-mode (plants still
only link to pollinators)

### `similarTo(node, method='jaccard', count=10, alpha=0.9, name='similarity')`

Scores every node by how similar it is to a given node, stores the
score in a node field and returns the most similar nodes. Direction is
ignored.

**Arguments**

- `node`: the node to compare against
- `method`: "jaccard" (shared neighbors / all neighbors of either), "dice" (2 x shared / sum of degrees), "adamic_adar" (shared neighbors, rare ones counting more), "regular" (regular equivalence, Leicht, Holme and Newman: nodes are similar if their neighbors are similar, so nodes with the same role score high even with no neighbors in common) or "role" (GraphWave signatures, as roleEmbed, so nodes in the same kind of position match wherever they are, scored 1 / (1 + distance); up to 2000 nodes)
- `count`: how many of the most similar nodes to return
- `alpha`: for "regular": how much longer paths count (below 1)
- `name`: node field the scores are stored in

Example: similarTo(v1, "regular")

### `simplify(combine='sum', loops=True)`

Merges parallel edges between the same two nodes (and the same
direction) into one, whose weight combines theirs. One undo step.

**Arguments**

- `combine`: how the weights combine: "sum", "max", "min", "mean" or "first"
- `loops`: true also removes self-loops

Example: simplify("max")

### `spinglassClusters(spins=25, gamma=1.0, seed=0, name='spinglass_class')`

Finds communities by simulated annealing of a spin model
(Reichardt-Bornholdt); handles negative edge weights (signed networks).
Slow: for graphs up to about 2,000 nodes (refuses above 5,000). Needs a
connected graph. Returns the communities.

**Arguments**

- `spins`: the most communities allowed
- `gamma`: above 1 favors smaller communities
- `seed`: any number repeats the result; None varies it
- `name`: node field the communities are stored in

### `umapLayout(minDist=0.01, epochs=500, seed=0)`

Places nodes by UMAP on the graph's connections: tight, well-separated
islands for clusters. Edge weights count as similarity.

**Arguments**

- `minDist`: how tightly points may pack, from 0 to 1
- `epochs`: how many rounds of optimization (more is more polished)
- `seed`: any number repeats the layout; None varies it

### `useIgraph(on=True)`

Switches the statistics between igraph and networkx / numpy (to compare
results or work around a problem). Prints which engine is active.

**Arguments**

- `on`: true uses igraph, false uses networkx / numpy instead

Example: useIgraph(false)

### `voronoiClusters(name='voronoi_class')`

Picks central "generator" nodes automatically and gives every other
node to its nearest one (by weighted distance). Returns the communities,
with the generator nodes in their .seeds.

**Arguments**

- `name`: node field the communities are stored in

### `walktrapClusters(count=None, steps=4, name='walktrap_class')`

Groups nodes that short random walks tend to stay among, building a
hierarchy, and cuts it into communities; cutDendrogram(count) re-cuts it.
Returns the communities.

**Arguments**

- `count`: how many communities to cut the hierarchy into (default: where modularity is highest); a graph in pieces gets at least one per piece
- `steps`: how long the random walks are
- `name`: node field the communities are stored in

Example: walktrapClusters(8)

## Graphviz layouts: dot, neato, sfdp, fdp, circo, twopi, osage; overlap removal

### `circoLayout(mindist=0.5)`

Puts the biconnected parts of the graph on circles, chained together:
shows rings and cycles (pathways, loops).

**Arguments**

- `mindist`: space between neighbors on a circle, in inches (0.5: edges about as long as frLayout's; Graphviz's own default, 1, spreads the drawing about twice as wide)

### `dotLayout(rankdir='TB', clusters=None, nodesep=0.25, ranksep=0.5, route=True)`

Draws the graph in layers with Graphviz's dot: edges point one way,
crossings are minimized and long edges are routed around nodes as smooth
bends. Best for hierarchies, dependency and citation graphs.

**Arguments**

- `rankdir`: which way edges point: "TB" (down), "LR" (left to right), "BT" or "RL"
- `clusters`: node field whose values' nodes are kept together in a box, e.g. dept (default: none)
- `nodesep`: space between nodes in a layer, in inches
- `ranksep`: space between layers, in inches
- `route`: true routes long edges as smooth bends; false draws them straight

### `fdpLayout(clusters=None, overlap='prism')`

A force layout that can keep clusters together.

**Arguments**

- `clusters`: node field whose values each get their own box, e.g. louvain_class (default: none)
- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```

Example: fdpLayout(clusters=louvain_class)

### `graphvizLayout(engine='dot', **attrs)`

Lays the graph out with any Graphviz engine. Other keyword arguments
become Graphviz graph attributes. Pinned (fixed) nodes stay put in neato
and fdp.

**Arguments**

- `engine`: "dot", "neato", "fdp", "sfdp", "circo", "twopi", "osage" or "patchwork"

Example: graphvizLayout("neato", mode="sgd", overlap="prism") or graphvizLayout("dot", rankdir="LR", ranksep=1)

### `neatoLayout(mode='major', model='shortpath', field=None, overlap='prism')`

Places nodes so their distances on screen follow their distances in the
graph (stress majorization: the best-quality layout up to a few thousand
nodes).

**Arguments**

- `mode`: "major" (stress majorization), "sgd" (faster) or "KK" (Kamada-Kawai)
- `model`: how graph distance is measured: "shortpath", or "circuit" for resistance distance
- `field`: an edge field giving each edge's preferred length, e.g. weight (default: all the same)
- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```

### `osageLayout(clusters)`

Packs each value's nodes into a rectangle and packs the rectangles
together: a compact overview of the groups.

**Arguments**

- `clusters`: node field whose values define the groups, e.g. dept

Example: osageLayout(dept)

### `prismLayout(method='prism', sep=4)`

Moves nodes apart until none overlap, keeping the shape of the current
layout (Graphviz's PRISM). Works after any layout.

**Arguments**

- `method`: "prism", "voronoi", "scale" (spread evenly), "scalexy", "compress", "vpsc" or "ortho"
- `sep`: extra margin around nodes, in points

### `routeEdges(method='curved', padding=4, edges=None, live=None, force=False)`

Reroutes edges around the nodes in their way, leaving the nodes where they
are. Every node is still in the way, and nodes must not overlap
(prismLayout() moves them apart). A layout, bundleEdges or straightenEdges
stops live rerouting; straightenEdges() makes the edges straight again.
g.edges >> routeEdges("ortho") and (dept == 'dept1') >> routeEdges do the
same as passing edges=.

**Arguments**

- `method`: "curved" (smooth curves), "ortho" (horizontal and vertical pieces with right-angle turns, as in circuit and architecture diagrams) or "polyline" (straight pieces)
- `padding`: how far edges keep from nodes (0 or more)
- `edges`: route only some: edges, or nodes (the edges among them) (default: all edges)
- `live`: true routes the edges again when you drag a node (default: true under 300 edges)
- `force`: true routes even very many edges (over 1000, or 3000 for "ortho"), which may take a while

### `sfdpLayout(overlap='prism', K=None)`

Graphviz's multilevel force layout: fast on large graphs (thousands to
tens of thousands of nodes) with good global structure.

**Arguments**

- `overlap`: a Graphviz overlap setting: "prism" removes node overlaps

  ```
  afterwards, "true" leaves them (also "false", "scale",
  "voronoi", "compress")
  ```
- `K`: ideal edge length in inches (default: Graphviz's)

### `twopiLayout(root=None)`

Places nodes on rings by their distance from a root (Graphviz's twopi).

**Arguments**

- `root`: the center node, a node or its name (default: chosen by Graphviz)

Example: twopiLayout(v1)

## ELK layouts (Eclipse Layout Kernel): layered, trees, radial, stress, force, packing

### `elkLayout(algorithm='layered', direction=None, spacing=None, route=True, options=None)`

Runs an ELK (Eclipse Layout Kernel) layout. Pinned nodes keep their
positions where the algorithm supports it.

**Arguments**

- `algorithm`: "layered" (a Sugiyama-style layered drawing with its edges routed around the nodes), "mrtree", "radial", "stress", "force", "disco", "box", "rectpacking" or "random"
- `direction`: "DOWN", "RIGHT", "LEFT" or "UP" (default: "DOWN" for layered, the algorithm's own choice otherwise)
- `spacing`: the space between nodes (default: ELK's)
- `route`: false keeps edges straight (only layered routes them)
- `options`: a dict of any other ELK options, e.g. {"layered.spacing.nodeNodeBetweenLayers": 80} (the "elk." prefix is added)

Example: elkLayout("layered", direction="RIGHT")

## Cola layout (WebCola): constrained stress layout, no overlaps, flow

### `colaLayout(edgeLength=None, nodeSpacing=10, avoidOverlap=True, flow=None, flowSeparation=50, alignment=None, gapInequalities=None, handleDisconnected=True, unconstrIter=0, userConstIter=0, allConstIter=0, iterations=1000, maxSimulationTime=4000, convergenceThreshold=0.01, edgeSymDiffLength=None, edgeJaccardLength=None, randomize=False, seed=0)`

Runs Cola (WebCola, the constraint-based layout of Tim Dwyer and
colleagues: Dwyer, Koren & Marriott, "IPSep-CoLa", InfoVis 2006; Dwyer,
Marriott & Stuckey, "Fast node overlap removal", GD 2005), ported from
WebCola with the defaults of cytoscape.js-cola. It minimizes stress (each
pair of nodes as far apart as their graph distance) by gradient descent,
and after every step projects the positions onto separation constraints
solved with VPSC, so nodes never overlap and user constraints hold.
It starts from the current positions and animates; Stop ends it early.
Pinned (fixed) nodes stay where they are. Every pair of nodes is
compared, so it suits graphs up to a few thousand nodes.

**Arguments**

- `edgeLength`: ideal edge length, a number or an edge field giving one per edge (default: 100)
- `nodeSpacing`: extra space around every node
- `avoidOverlap`: true keeps node boxes apart
- `flow`: "y": every edge points down; "x": left to right; None: no direction. Edges inside cycles are left free
- `flowSeparation`: how far each edge must point in the flow direction
- `alignment`: {"vertical": [[a, b, ...], ...], "horizontal": [[...]]}: each list shares an x (vertical) or y (horizontal) coordinate; an entry may be (node, offset)
- `gapInequalities`: [{"axis": "y", "left": a, "right": b, "gap": 25}, ...]: b at least gap below (or right of) a; "equality": true makes it exact
- `handleDisconnected`: true packs connected components side by side (skipped when any node is pinned, so pinned nodes stay put)
- `unconstrIter`: Cola's initial iterations without constraints
- `userConstIter`: initial iterations with user constraints only
- `allConstIter`: initial iterations with all constraints
- `iterations`: most iterations of the main loop
- `maxSimulationTime`: stop the main loop after this many ms (None for no limit, needed for exactly repeatable results on big graphs)
- `convergenceThreshold`: stop when a step moves nodes less than this
- `edgeSymDiffLength`: used when edgeLength is not given: a base length scaled up by how different the two end nodes' neighborhoods are, base * (1 + sqrt(size of the symmetric difference))
- `edgeJaccardLength`: the same with the Jaccard overlap of the two neighborhoods, base * (1 + overlap); used when neither edgeLength nor edgeSymDiffLength is given
- `randomize`: true starts from random positions instead of the current ones
- `seed`: random seed for randomize

## CiSE: clusters drawn as circles

### `ciseLayout(clusters, nodeSeparation=12.5, idealInterClusterEdgeLengthCoefficient=1.4, allowNodesInsideCircle=False, maxRatioOfNodesInsideCircle=0.1, springCoeff=0.45, nodeRepulsion=4500, gravity=0.25, gravityRange=3.8, seed=0)`

Draw each cluster's nodes on a circle and lay the circles out with a
spring embedder (CiSE, Dogrusoz, Belviranli & Dilek, IEEE TVCG 2013;
ported from the i-Vis group's (Bilkent) cytoscape.js-cise).

**Arguments**

- `clusters`: a node field or its name (one circle per value; nodes with no value (None) are placed freely), e.g. louvain_class or "dept", or a list of node groups such as groupBy(dept)
- `nodeSeparation`: the gap between nodes on a circle
- `idealInterClusterEdgeLengthCoefficient`: scales the 50 px ideal length of inter-cluster edges
- `allowNodesInsideCircle`: true lets nodes that only link to their circle neighbors move inside the circle
- `maxRatioOfNodesInsideCircle`: the largest share of a circle's nodes that may move inside it
- `springCoeff`: spring strength in the spring embedder
- `nodeRepulsion`: how hard nodes push apart in the spring embedder
- `gravity`: pull toward the center in the spring embedder
- `gravityRange`: how far out gravity starts to act
- `seed`: random seed for the circles' starting placement

Steps: AVSDF orders each circle to cut crossings; a CoSE spring embedder
places the circles (as big nodes) and the free nodes; then springs on
inter-cluster edges move and turn the circles, circles are reversed
when that aligns them better with their neighbors, and neighboring
nodes on a circle swap when that does not add crossings.


Pinned (fixed) nodes stay put: CiSE itself has no pinning, so a pinned
node is taken out of its cluster and treated as an immovable free node.

## Layouts

### `binPackLayout(rescale=True)`

Packs the connected components next to each other.

**Arguments**

- `rescale`: true (default) first rescales the components to similar densities; false packs them as they are

### `centerAfterLayout(state)`

Whether the view re-centers after each layout (on by default). Turn it
off to control the view yourself.

**Arguments**

- `state`: true re-centers the view after every layout, false leaves it alone

### `chordLayout(field, bundle=True)`

Draws the network as a chord diagram: every node on one ring, each group
of a node field in its own arc (largest group first, best-connected
nodes first), with the edges bundled as chord diagrams draw them
(hierarchical edge bundling: through a point inside each group's arc),
so the links between two groups merge into one arc. The ring's size
follows the node sizes. plotChord(field) is the same picture as a chart,
one arc per group.

**Arguments**

- `field`: the node field whose values make the arcs
- `bundle`: true (default) bundles edges with strength 0.85; a number from 0 to 1 sets how strongly (0.5 bundles less); false keeps edges straight

### `circleLayout(field=None, node=None, x=None, y=None)`

Places nodes on circles. With no arguments, all nodes go evenly on one
circle (radius 450 around 500,500).

With only `field`, it makes one circle per value of that node field
(bigger groups get bigger circles, the biggest first), packed in rows.

circleLayout(field, node) puts node at (500, 500) (or at x, y) and its
neighbors on a circle around it, ordered by `field`, at a radius
proportional to `field`. Other nodes are left alone.

**Arguments**

- `field`: a node field: one circle per value; or, with node, the field (of the neighbors, or of the connecting edges) that orders and spaces the neighbors
- `node`: the node to put at the center, with its neighbors around it
- `x`: x position of the center node (give with y; default 500)
- `y`: y position of the center node (default 500)

### `dagLayout()`

dagLayout() lays out a directed acyclic graph with a spring layout,
keeping each node on a horizontal line for its level (sources at the
top), for 500 iterations (fewer on graphs over 1000 nodes). Cycles are
broken first.

### `fcoseLayout(quality='default', seed=0, idealEdgeLength=50, nodeRepulsion=4500, edgeElasticity=0.45, gravity=0.25, gravityRange=3.8, nodeSeparation=75, sampleSize=25, iterations=2500)`

Runs fCoSE (Balci & Dogrusoz 2022, as in Cytoscape.js): a fast spectral
draft, then the CoSE spring embedder to tidy it. Good all-round quality,
fast on large graphs. Pinned (fixed) nodes stay where they are.
Components are packed side by side.

**Arguments**

- `quality`: "default"; "draft" stops after the spectral step; "proof" cools more slowly for a tidier result
- `seed`: seed for the random generator (default 0)
- `idealEdgeLength`: the length springs pull edges toward (default 50)
- `nodeRepulsion`: how strongly nodes push each other apart (default 4500)
- `edgeElasticity`: spring stiffness (default 0.45)
- `gravity`: pull toward the center (default 0.25)
- `gravityRange`: how far gravity reaches (default 3.8)
- `nodeSeparation`: spacing in the spectral step (default 75)
- `sampleSize`: nodes sampled in the spectral step (default 25)
- `iterations`: most spring steps to run (default 2500)

### `forceAtlas2Layout(iterations=None, scaling=None, gravity=1.0, strongGravity=False, linLog=False, dissuadeHubs=False, preventOverlap=False, edgeWeightInfluence=1.0, gravitySources=None, continuous=False)`

Runs Gephi's ForceAtlas2 from the current positions (animated; Stop ends
it early).

**Arguments**

- `iterations`: steps to run (default 500, fewer on big graphs)
- `scaling`: repulsion strength (default 2, or 10 under 100 nodes)
- `gravity`: pull toward the center (default 1)
- `strongGravity`: true makes gravity grow with distance (keeps components close)
- `linLog`: true uses LinLog mode: tighter, more separated clusters
- `dissuadeHubs`: true pushes hubs to the periphery (authorities central)
- `preventOverlap`: true keeps node discs apart (best run after a first pass)
- `edgeWeightInfluence`: 0 ignores weights, 1 (default) uses them, more than 1 exaggerates them
- `gravitySources`: nodes that act as extra centers of gravity: every node is pulled toward the nearest of them (in hops) instead of the center, so the graph forms a cluster around each (MultiGravity ForceAtlas2)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

Example: forceAtlas2Layout(linLog=true, preventOverlap=true)

### `frLayout(width=None, height=None, continuous=False)`

Runs Fruchterman-Rheingold (as in Pajek) starting from the current
positions and fits the result into a square grid with cells the size of
the largest node.

**Arguments**

- `width`: width of the area (give with height; default: a square with side about 8 x node size x sqrt(nodes))
- `height`: height of the area (give with width)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `gemLayout(seed=0)`

Runs the GEM force-directed layout (Frick et al.).

**Arguments**

- `seed`: seed for the random generator (default 0); change it for a different result

### `hiveLayout(axis=None, position=None, transform='rank', axes=None, inner=60, length=440, curved=True)`

Draws a hive plot (Krzywinski et al.): nodes on radial axes, placed
along them by a number, with edges drawn as curves between axes. The
axes are drawn with their labels; any later layout removes them.

**Arguments**

- `axis`: node field: one axis per value (the most common values, the rest merged into "other"). Default: for directed graphs the classic source / hub / sink axes (only outgoing, both, only incoming edges), otherwise leaves / connectors / hubs by degree
- `position`: numeric node field that places each node along its axis (default: totaldegree)
- `transform`: how positions are spread: "rank" (default; evenly spaced), "linear" or "log"
- `axes`: the most axes to draw (default 6)
- `inner`: distance from the center to where the axes start (default 60)
- `length`: length of each axis (default 440)
- `curved`: true (default) draws edges as curves; false leaves them straight

Example: hiveLayout(dept, pagerank) or hiveLayout(louvain_class, axes=5)

### `isomLayout(iterations=None)`

Runs the JUNG ISOM (self-organizing map) layout.

**Arguments**

- `iterations`: number of epochs (default 2000)

### `jfrLayout()`

jfrLayout() runs the JUNG Fruchterman-Rheingold layout (random start in
a 1000 x 1000 area, up to 700 cooling iterations).

### `jkkLayout()`

jkkLayout() runs the JUNG Kamada-Kawai layout: unweighted graph
distances, random start, 2000 iterations each moving the worst-placed
node. (kkLayout is GUESS's own Kamada-Kawai: a circle start, each
component separately, fitted to a box.)

### `jSpringLayout(iterations=None)`

Runs the JUNG spring layout from random positions.

**Arguments**

- `iterations`: run exactly this many steps (default: until it settles, or 500 steps, fewer on graphs over 1000 nodes)

### `kkLayout(width=None, height=None)`

Runs Kamada-Kawai on each connected component, starting from a circle,
then fits the result into a box.

**Arguments**

- `width`: width of the box (give with height; default: a square with side about 8 x node size x sqrt(nodes))
- `height`: height of the box (give with width)

### `labelAdjustLayout(margin=2)`

Moves nodes just enough that nodes and their visible labels stop
overlapping (Gephi's Label Adjust).

**Arguments**

- `margin`: extra space kept around each node and label (default 2)

### `layoutOnly(nodes, layout=None, *args, **options)`

Lays out just some nodes, leaving every other node where it is. With
forceAtlas2Layout (the default) they settle against their neighbors.
With another layout the nodes are laid out by themselves, then sized so
their edges are as long as the graph's usual edge, but never larger than
the box they took up, and centered in it. Nodes pinned (n.fixed = true)
stay pinned. Then they are nudged apart from each other (tidy=false
skips it). Any further arguments go to the layout. Returns the nodes.

**Arguments**

- `nodes`: the nodes to lay out (at least two)
- `layout`: the layout to use, as a function or its name (default: forceAtlas2Layout)

Example: layoutOnly(sel, circleLayout)

### `mdsLayout()`

mdsLayout() places nodes by classical multidimensional scaling of the
edge weights (an edge's weight is the distance between its endpoints,
every other pair is at distance 1). Nodes without edges are not moved.

### `mirrorLayout(horizontal=True)`

Flips the layout.

**Arguments**

- `horizontal`: true (default) flips it left-right; false flips it upside down

### `moveLayout(x, y)`

Moves the layout so its top-left corner is at (x, y).

**Arguments**

- `x`: new left edge
- `y`: new top edge

### `noverlapLayout(margin=5, ratio=1.2)`

Nudges nodes apart until none overlap (Gephi's Noverlap).

**Arguments**

- `margin`: extra space kept around each node (default 5)
- `ratio`: each node counts as a disc this many times its size (default 1.2)

### `physicsLayout(iterations=None, continuous=False)`

Runs the graphopt physics layout (charged nodes, springs) from the
current positions.

**Arguments**

- `iterations`: number of steps (default 500, fewer on graphs over 1000 nodes)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `pullComponents(state=True)`

Whether force-directed layouts (frLayout, forceAtlas2Layout,
springLayout, kkLayout, …) pull small components back toward the
largest one when they finish. When on (the default), each drifts
straight back toward its center until it nearly touches something, so
no big empty space is left.

**Arguments**

- `state`: true (the default) pulls components in; false leaves them where the layout put them

### `radialLayout(node, edges=None, direction='out')`

Lays the graph out as a radial tree around a node (placed at 0,0),
following a breadth-first spanning tree (Eades' radial drawing). Nodes
not reachable from it stay put.

**Arguments**

- `node`: the node at the center
- `edges`: only build the tree from these edges (default: all edges)
- `direction`: for directed edges: "out" (default) follows them outwards, "in" follows them backwards (everything that leads to node), "both" ignores direction

### `randomLayout(width=None, height=None, smooth=0)`

Places nodes at random. With no size given the area is a square sized
for the graph (side about 8 x node size x sqrt(nodes): 10 nodes of size
10, 253).

**Arguments**

- `width`: width of the area (give with height; default: sized for the graph)
- `height`: height of the area (give with width)
- `smooth`: how many rounds of moving each node halfway to its neighbors' average (default 0). smooth=3 is still quick on huge graphs (about 50 ms more for 50,000 nodes) and makes edges about 6 times shorter; more rounds shorten them further but pile leaves onto hubs

### `rescaleLayout(*d)`

rescaleLayout(percent) scales the layout by percent (0.5 = half size)
about its top-left corner; rescaleLayout(xpercent, ypercent) scales each
axis separately; rescaleLayout(width, height) with integers fits the
layout into a width x height box at the origin. rescaleLayout(nodes,
percent) or rescaleLayout(nodes, xpercent, ypercent) spreads out (or
draws together) just those nodes about their center, leaving the rest
where they are (Gephi's Scale layout).

### `ringMove(node, index)`

Moves a node to a new place around the circle made by circleLayout()
and re-spaces the ring (what dragging a node around the circle does).

**Arguments**

- `node`: the node to move
- `index`: its new position around the ring (0 is first)

### `rotateLayout(degrees=90)`

Turns the layout clockwise about its center.

**Arguments**

- `degrees`: how far to turn, in degrees (default 90)

### `scatterLayout(x, y, width=1000, height=1000)`

Places nodes by two numeric fields, as a scatter plot. Dragging a node
then edits those two values.

**Arguments**

- `x`: numeric field for the horizontal position (grows to the right)
- `y`: numeric field for the vertical position (grows upwards)
- `width`: width of the area (default 1000)
- `height`: height of the area (default 1000)

### `sgdLayout(iterations=30, weight=None, seed=0, eps=0.01, length=40)`

Draws the graph by minimizing stress with stochastic gradient descent
(Zheng, Pawar & Goodman 2019, the s_gd2 method): every pair of nodes
moves toward being as far apart as their graph distance. It starts from
random positions and is fast and reliable, often better than
Kamada-Kawai. Each connected component is laid out on its own, then
packed; components of more than 3,000 nodes are refused (use
pivotMDSLayout or drlLayout).

**Arguments**

- `iterations`: number of passes (default 30)
- `weight`: an edge field used as edge lengths (default: every edge counts as one hop)
- `seed`: seed for the random start (default 0)
- `eps`: how small the last steps get (default 0.01)
- `length`: pixels per hop of graph distance (default 40)

### `springLayout(iterations=None, continuous=False)`

Runs the GUESS spring layout from the current positions. Stop it early
with the Stop button.

**Arguments**

- `iterations`: run exactly this many steps (default: until it settles, or 1000 steps; on graphs over 1000 nodes 1000 * 1000 / nodes, at least 100)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

### `stopLayout()`

stopLayout() stops a layout started with continuous=true.

### `sugiyamaLayout(bends=False)`

Draws the graph in layers (Sugiyama): edges are made acyclic, nodes put
on levels so every edge points down, crossings reduced by barycentres,
on a 250 x 150 grid.

**Arguments**

- `bends`: true also routes long edges through dummy positions (default false: straight edges)

### `sugiyamaLayout2()`

sugiyamaLayout2() is a simpler layered layout: levels 200 apart, each
node given horizontal room in proportion to its children.

### `translateLayout(dx, dy)`

Moves every node by the same amount.

**Arguments**

- `dx`: distance to move right (negative moves left)
- `dy`: distance to move down (negative moves up)

### `treeLayout(root=None, horizontal=False, spacing=None)`

Draws each connected component as a tidy tree (a breadth-first spanning
tree), parents centered over their children.

**Arguments**

- `root`: the root node, or a list of roots (default: each component's best-connected node)
- `horizontal`: true grows the tree left to right (default: top to bottom)
- `spacing`: distance between neighboring leaves (default: set from the node sizes)

### `weightedKKLayout()`

weightedKKLayout() runs the JUNG Kamada-Kawai layout using shortest
paths where each edge's `weight` is its length.

### `weightedSpringLayout(minLength, maxLength, iterations=None, continuous=False)`

springLayout with each edge's natural length set by its `weight`,
mapped linearly from the lowest weight to the highest.

**Arguments**

- `minLength`: natural length of the lowest-weight edges
- `maxLength`: natural length of the highest-weight edges
- `iterations`: how many steps to run (default: scaled to the graph's size, as for springLayout)
- `continuous`: true keeps it running between cells (stopLayout() or Esc ends it): drag nodes or change the graph and it carries on from there

Example: weightedSpringLayout(10, 100)

## Spatial networks: proximity graphs (Gabriel, Delaunay, nearest neighbors) and interaction models (gravity, Rihll-Wilson, radiation)

### `interactionModel(model='retail', size=None, alpha=1.05, beta=0.1, gamma=None, edges='largest', lat=None, lon=None, x=None, y=None, iterations=10000)`

Estimates how much flows between places from where they are (and, for
some models, how big they are), as in Brughmans and Peeples,
Archaeological Network Science, chapter 8. Distances d come from the
nodes' locations, as in proximityGraph (km from latitude/longitude, or x=
and y= fields). Stores each node's total inflow in `inflow` (and, for
retail, its final attractiveness in `W` and `terminal` true or false),
and replaces the edges with flows (field `flow`). Returns the flows as a
matrix (m.row(v), m.show()).

**Arguments**

- `model`: "gravity": T_ij = v_i v_j f(d_ij), with v the size and deterrence f(d) = exp(-beta d), or 1 / (1 + beta d)^gamma when gamma is given; "retail": Rihll and Wilson (1987), every place sends out the same flow, shared among destinations by attractiveness W^alpha exp(-beta d); W then grows where more arrives (dW = 0.01 (inflow - W)) until it settles. Places that take in more than their own largest outflow are "terminals", the centers the model finds without being told any sizes; "radiation": Simini et al. (2012), T_ij = m_i n_j / ((m_i + s_ij) (m_i + n_j + s_ij)), s_ij the size of everything nearer to i than j is
- `size`: a node field of sizes (populations), for "gravity" and "radiation" (default: every node 1)
- `alpha`: for "retail": returns to scale (above 1, big places pull more than their share; default 1.05)
- `beta`: how fast flow falls off with distance (per km for latitude/longitude; default 0.1)
- `gamma`: for "gravity": use the power deterrence with this exponent (default: the exponential one)
- `edges`: which flows become edges: "largest" draws each place's largest flow to another place; a number such as 0.1 keeps that share of the strongest flows
- `lat`: the latitude field (default: found as geoLayout does)
- `lon`: the longitude field (default: found as geoLayout does)
- `x`: a field of projected x coordinates
- `y`: a field of projected y coordinates
- `iterations`: for "retail": the most rounds of growing W (default 10000; it stops sooner once W settles)

Example: interactionModel("retail")

### `proximityGraph(method='gabriel', k=3, distance=None, beta=1.5, lat=None, lon=None, x=None, y=None, name='length')`

Replaces the edges with a proximity graph of the nodes' locations: who
is near whom, the usual null model for spatial interaction (Brughmans and
Peeples, Archaeological Network Science, section 7.6). Locations come
from latitude/longitude fields (as geoLayout finds them; distances in
km), or x= and y= fields of projected coordinates (UTM eastings and
northings, in their units), or the drawing. Hidden nodes are left out.
Undo brings the old edges back. Returns the number of edges.

**Arguments**

- `method`: from sparsest to densest: "mst": minimum spanning tree, the shortest edges that connect everything; "relative": relative neighborhood graph, i and j are linked unless some k is nearer to both of them than they are to each other (Toussaint 1980); "beta": beta skeleton, an empty region between i and j, the bigger beta the sparser (Kirkpatrick and Radke 1985); "gabriel": i and j are linked when the circle with them at the ends of its diameter holds no other node (Gabriel and Sokal 1969); "delaunay": the Delaunay triangulation, neighbors across the edges of their Voronoi (Thiessen) cells; "knn": each node to its k nearest, a link either way; "distance": every pair within `distance` of each other
- `k`: for "knn": how many nearest neighbors (default 3)
- `distance`: for "distance": the largest distance linked, in km for latitude/longitude, else in the coordinates' units
- `beta`: for "beta": 1 or more (1 is the Gabriel graph, 2 the relative neighborhood graph; default 1.5)
- `lat`: the latitude field (default: found as geoLayout does)
- `lon`: the longitude field (default: found as geoLayout does)
- `x`: a field of projected x coordinates (eastings)
- `y`: a field of projected y coordinates (northings)
- `name`: the edge field for each edge's length (default length)

Example: proximityGraph("gabriel")

## Structure-aware layout (motifLayout, after LUMINA)

### `motifLayout(spacing=None, minStar=3, minCycle=3, maxCycle=40, minChain=2, minParallel=2, leavesAround=True, gap=2.0, iterations=300, outline=False, seed=0)`

A structure-aware layout (a port of LUMINA, the IntAct team's layout for
protein networks). It finds four shapes and gives each its own
arrangement: cycles become circles, chains (paths ending in a leaf) hang
off their anchor as small rings, a node with leaves becomes a star with
the leaves in rings around it, and nodes sharing exactly the same
neighbors (parallel) line up in a grid between them. Each shape is
treated as one big node while the whole is laid out by stress
majorization, so the drawing keeps graph distances; components are
turned to fit and packed. Each node's shape is stored in the field
`motif` ("star 3", "cycle 1", ...), so colorize(motif) or groupBy(motif)
work. Fixed nodes keep their positions.

**Arguments**

- `spacing`: the distance between neighboring nodes in a shape (default: from node sizes)
- `minStar`: the leaves a node needs to be a star (default 3)
- `minCycle`: the fewest nodes in a ring (at least 3)
- `maxCycle`: the most nodes in a ring (default 40)
- `minChain`: the fewest nodes in a chain (at least 2)
- `minParallel`: the fewest neighbors a node needs to join a parallel group (default 2)
- `leavesAround`: true puts smaller groups of leaves in rings around their node too; false leaves them to the layout
- `gap`: the room between shapes, in spacings (default 2)
- `iterations`: stress majorization steps (default 300)
- `outline`: true draws an ellipse or box around each shape (removeConvexHulls() clears them)
- `seed`: random seed

## More layouts: multipartite, concentric, ordered, circle packing, isometric layers

### `circlePackLayout(*fields, padding=4, outlines=True)`

Pack the nodes as circles inside one circle per value of a field;
circlePackLayout(field1, field2, ...) nests them (each value of field2
a circle inside its field1 circle, and so on). Each node keeps its
size, so nothing overlaps. Without a field all nodes are packed into
one circle. Any later layout removes the group circles. (Bostock's d3
circle packing.)

**Arguments**

- `padding`: the gap between circles
- `outlines`: false leaves out the drawn, labeled group circles

Example: circlePackLayout(dept)

### `concentricLayout(field, rings=None)`

Put the nodes on rings by their value of a field, the highest value
in the center. Each ring is ordered so neighbors of the ring inside sit
near them, and spaced to fit the nodes' sizes. Compare
twopiLayout(root), rings by distance from one node.

**Arguments**

- `field`: the node field to ring by (degree, a score, a level); a text field gets one ring per value
- `rings`: how many equal ranges to cut a numeric field with many values into (default: 8)

Example: concentricLayout(degree)

### `dualCircleLayout(count=None, field='degree')`

Put the nodes with the highest value of a field on an inner circle
and everyone else on an outer circle, each outer node near the inner
nodes it links to (Gephi's Dual Circle Layout).

**Arguments**

- `count`: how many nodes go on the inner circle (default: the square root of the number of nodes)
- `field`: the node field that picks the inner nodes

### `hairballLayout(neighbors=True, logX=False, logY=False, width=1000, height=1000)`

Draw a Hairball Buster plot (node-neighbor
centrality, Matties et al., JHU/APL): nodes sorted by degree, the
busiest on the left, each at x = its rank and y = its degree (upwards),
with a short tick, level with each node, under the rank of every one of
its neighbors, so each row of ticks shows who a node is tied to. Hubs
tied mostly to hubs, to leaves, or to a clique stand out at a glance,
and two graphs can be compared plot to plot. Edges are left as they are:
g.edges.visible = false shows the plot alone. Any later layout
removes the axes and ticks.

**Arguments**

- `neighbors`: false leaves out the ticks (drawn for up to 5000 edges)
- `logX`: true puts rank on a log scale
- `logY`: true puts degree on a log scale
- `width`: the plot's width
- `height`: the plot's height

### `isometricLayout(field, layers=None, angle=30, gap=None)`

Stack the graph in layers by a node field and
show them at an angle, as planes one above the other: each layer keeps
the current layout's shape, squashed into a diamond, the lowest value at
the bottom (Gephi's Isometric Layout and Network Splitter 3D). Edges
between layers run between the planes. The layer number goes in the
zlayer field, and the planes are outlined; run it again to change the
field or angle without compounding. Any other layout removes the
outlines.

**Arguments**

- `field`: the node field to layer by; a text field gives one layer per value
- `layers`: how many equal ranges to cut a numeric field with many values into (default: 5)
- `angle`: the planes' tilt in degrees (30 = isometric; smaller is flatter)
- `gap`: the distance between layers (default: from the layout's size)

Example: isometricLayout(kind)

### `multipartiteLayout(field, gap=None, vertical=False)`

Put the nodes in one column per value of a node field (in value
order), ordering each column to reduce edge crossings. The
multipartite version of bipartiteLayout.

**Arguments**

- `field`: the node field whose values make the columns (kind, year, level, ...)
- `gap`: the distance between columns (default: they fill 1000 units)
- `vertical`: true makes rows instead of columns

Example: multipartiteLayout(kind)

### `orderedLayout(field, axis='x', iterations=None, inverted=False, length=1000, gravity=1.0)`

Fix each node's position on one axis by a numeric field and run a
ForceAtlas2 force on the other axis only, so connected nodes come
together without breaking the order (Gephi's Ordered Layout and
EventGraphLayout). Nodes without a value go in the middle.

**Arguments**

- `field`: the numeric node field to order by (a year, a step, an order)
- `axis`: "x" orders from left to right, "y" from top to bottom
- `iterations`: how many ForceAtlas2 steps to run (default: scaled to the graph's size)
- `inverted`: true reverses the order
- `length`: the span of the ordered axis
- `gravity`: ForceAtlas2's pull toward the middle on the free axis

Example: orderedLayout(year)

## Display: hulls, legends, background, edges, labels, selection, export

### `clearDrawings()`

Remove every drawing made with drawLine, drawText, drawRect and drawCircle.

### `constantLabelSize(on=True, size=None)`

Keeps labels the same size on screen as you zoom (they grow with the
graph otherwise); each label appears once there is room for it and stays
as you zoom further in, so zooming in reveals more labels. Labels inside
nodes keep fitting their nodes.

**Arguments**

- `on`: true keeps them constant, false turns it off
- `size`: the size in pixels (default 10; a node's labelsize still scales its own label)

### `curvedEdges(on=True)`

Draws every edge as a circular arc. Directed edges run clockwise from
source to target, as in Gephi's preview, so a->b and b->a separate and
direction reads without arrows. Undirected edges have no direction to
show: up to 150 edges, each bows to whichever side crosses fewer edges
and nodes; on bigger graphs they all bow the same way on screen (drawn
left to right), so a hub's edges mirror rather than spin.

**Arguments**

- `on`: true for arcs, false for straight lines, or the curvature k from 0 to 2: the arc radius is edge length / k (default 1.2, as in Gephi; 2 gives semicircles)

### `directedEdges(style='taper')`

Sets how directed edges show which way they go. Holten and van Wijk's
user study (CHI 2009) found tapered edges were read fastest and most
accurately, dark-to-light next, and standard arrows among the worst, and
that adding a second cue did not help, so the default uses the taper
alone. An edge's own arrowhead or linestyle still applies: dashed, dotted
and similar styles keep an arrowhead, since they cannot show direction.

**Arguments**

- `style`: "taper" (the default): wide at the source, narrowing to a point at the target, with no arrowhead; "fade": dark at the source, light at the target; "arrow": a line with an arrowhead at the target

### `drawCircle(x, y, r, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

Draws a circle (graph coordinates), under the graph. Returns the
drawing.

**Arguments**

- `x`: the center's x
- `y`: the center's y
- `r`: the radius
- `color`: the outline color (default: the theme's text color)
- `fill`: a color to fill it (default: not filled)
- `lineWidth`: the outline's width; 0 leaves it out (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

### `drawLine(x1, y1, x2, y2, color=None, width=1.5, style='solid', arrow=False, on=None)`

Draws a line on the display, under the graph, in graph coordinates (the
same as node x and y; a node's center is n.x + n.width/2, n.y +
n.height/2). Returns the drawing (.remove(), .move(dx, dy), .color =
...).

**Arguments**

- `x1`: where the line starts: x
- `y1`: where the line starts: y
- `x2`: where it ends (the arrowhead's end): x
- `y2`: where it ends: y
- `color`: the line's color (default: the theme's text color)
- `width`: its width (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `arrow`: true puts an arrowhead at (x2, y2)
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

Example: drawLine(0, 0, 100, 50, arrow=true)

### `drawRect(x, y, w, h, color=None, fill=None, lineWidth=1.5, style='solid', on=None)`

Draws a box with its top-left corner at (x, y) (graph coordinates),
under the graph. Returns the drawing.

**Arguments**

- `x`: the top-left corner's x
- `y`: the top-left corner's y
- `w`: the width
- `h`: the height
- `color`: the outline color (default: the theme's text color)
- `fill`: a color to fill it, e.g. "255,200,0,60" for a translucent one (default: not filled)
- `lineWidth`: the outline's width; 0 leaves it out (default 1.5)
- `style`: "solid", "dashed" or "dotted"
- `on`: a node (or a shape) to measure the points from its middle; the drawing then moves with it

### `drawText(x, y=None, text=None, color=None, size=14, anchor='middle', on=None)`

Writes text on the display in graph coordinates, above the graph. Given
a node (or an edge, or a shape from encircle) instead of x and y, it pins
a note just above the node (the middle of the edge) that moves with it.

**Arguments**

- `x`: the text's x, or the node, edge or shape to pin it to
- `y`: the text's y (graph coordinates), or the text when x is a node
- `text`: the text
- `color`: its color (default: the theme's text color)
- `size`: its size in graph units: it zooms with the graph (default 14)
- `anchor`: which part of the text sits at x: "start", "middle" or "end"
- `on`: a node (or a shape) to measure (x, y) from its middle; the text then moves with it

Example: drawText(0, -40, "Before"), drawText(v1, "hub")

### `edgeLabelsAlong(on=True)`

Turns edge labels to run along their edges (kept upright, so they read
left to right).

**Arguments**

- `on`: true runs them along their edges, false keeps them horizontal (the default)

### `encircle(seq, shape=None, color=None, **look)`

Draws a shaded shape around a group of nodes (edges contribute their
endpoints). Also as a set's method: (dept == 'dept3').encircle("blob").
Settings, given as name=value after the color: rotate=false keeps a box
or ellipse upright; padding= is the room left around the nodes;
connect=true keeps a blob in one piece (bridged along the shortest links
between members); strokecolor= (default a darker fill) and strokewidth=
(0: none) style the outline; visible=false hides it. label="Core" names
it, shown just outside the shape in an empty spot (toward the outer edge
of the graph, clear of other shapes); labelpos=, labelsize=,
labelcolor=, labelshape= ("pill", "box") and labeloutline= style the
label as for node labels. Encircling the same nodes (or the same query)
again changes that shape instead of adding another: only the settings
given change. Returns the shape: .color, .strokecolor, .strokewidth,
.shape, .rotate, .padding, .connect and .visible change it;
removeConvexHull(hull) removes it and removeConvexHulls() removes them
all.

**Arguments**

- `seq`: the nodes (or edges), or a query as a string, encircle("dept == 'dept3'", "blob"), for a live shape: its nodes are whatever the query matches as the graph changes
- `shape`: "ellipse" (the default), turned to fit; "box"; "roundbox", a box with rounded corners; "hull", the convex hull; "blob", a soft outline hugging the nodes (metaballs); "bubble", a Bubble Set (Collins et al. 2009): one outline that winds around the nodes not in the group, so it doesn't take them in
- `color`: the fill color (default: each group gets its own light color)

### `encircleBy(field, shape='ellipse', smallest=2, **look)`

Draws one shape around each group of nodes that share a value of a node
field, each in its own color: encircleBy(louvain_class), encircleBy(dept,
"box"), encircleBy(dept, "blob", connect=true). Settings, given as
name=value: label=true names each shape after its group's value
(label="Group {}" puts the value in a text); the others (rotate,
padding, connect, strokecolor, strokewidth, visible, labelpos,
labelsize, labelshape, ...) are as in encircle. The shapes are live:
when the field changes (say after clustering again) they follow, a new
value gets a shape and a value that has gone loses its one. Returns the
shapes (set a setting on all of them at once: shapes.labelsize = 1.5);
removeConvexHulls() removes them.

**Arguments**

- `field`: the node field whose values make the groups
- `shape`: as in encircle (default "ellipse")
- `smallest`: the fewest members a group needs to get a shape (default 2)

### `excentricLens(on=True, radius=None, autoSize=None, maxLabels=None)`

Turns on the lens tool (the toolbar's Lens): a circle that follows the
pointer and lists the labels of the nodes under it beside it, each joined
to its node by a line (excentric labeling). The wheel resizes it,
Shift+wheel scrolls long lists; a click pins it, and then clicking a
label selects its node (Shift: add or remove), "Select" takes everything
under the lens, and the color bars filter the list. Settings not given
keep their values.

**Arguments**

- `on`: true turns it on, false off
- `radius`: the lens radius, in pixels
- `autoSize`: true sizes the lens to the density under it
- `maxLabels`: the most labels listed on each side

### `exportEPS(filename='guess.eps', legends=None)`

Saves the display as EPS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.eps)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportEPS("fig.eps", legends="right")

### `exportGIF(filename='guess.gif', legends=None)`

Saves the display as GIF (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.gif)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportGIF("fig.gif", legends="right")

### `exportJPG(filename='guess.jpg', legends=None)`

Saves the display as JPG (downloaded by the browser, or added to the zip after startImages()).

**Arguments**

- `filename`: the file to save (default guess.jpg)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportJPG("fig.jpg", legends="right")

### `exportPDF(filename='guess.pdf', legends=None)`

Saves the display as PDF (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area.

**Arguments**

- `filename`: the file to save (default guess.pdf)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPDF("fig.pdf", legends="right")

### `exportPNG(filename='guess.png', legends=None)`

Saves the display as PNG (downloaded by the browser, or added to the zip after startImages()).

**Arguments**

- `filename`: the file to save (default guess.png)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPNG("fig.png", legends="right")

### `exportPS(filename='guess.ps', legends=None)`

Saves the display as PS (downloaded by the browser): an image of the current view inside the file. For vector output use exportSVG or exportPDF.

**Arguments**

- `filename`: the file to save (default guess.ps)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportPS("fig.ps", legends="right")

### `exportSVG(filename='guess.svg', legends=None)`

Saves the display as SVG (downloaded by the browser, or added to the zip after startImages()). Vector: the whole graph, not just the visible area.

**Arguments**

- `filename`: the file to save (default guess.svg)
- `legends`: where the legends go: "right", "left", "top" or "bottom" puts them beside the graph so they never cover it, "inside" over its top-right corner, as on screen (default: left out)

Example: exportSVG("fig.svg", legends="right")

### `figure(filename='figure.pdf', width=None, height=None, units='in', dpi=300, legends=None, fontsize=None, background=None)`

Saves the whole graph as a figure for a paper: PDF or SVG (vector) or PNG
or JPEG, by the file's ending. Labels and legends take colors that suit
the background. File → Export → Figure… sets all of this in a dialog.

```
figure("fig1.pdf", width=8.5, units="cm", legends="right")
figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")
```

**Arguments**

- `filename`: the file to save; its ending (.pdf, .svg, .png, .jpg) sets the format
- `width`: the printed width, in units; with height too, the figure fits inside both, keeping its shape (default: one point per unit of the graph)
- `height`: the printed height, in units
- `units`: "in", "cm", "mm", "pt" or "px"
- `dpi`: dots per inch for PNG and JPEG (default 300)
- `legends`: "right", "left", "top" or "bottom" puts the legends beside the graph, "inside" over its top-right corner (default: left out)
- `fontsize`: the legends' text size in points (default 8 when a size is given)
- `background`: "white", "black" (any color), or "none" for transparent PNG and SVG (default: the display's)

### `fisheyeLens(on=True, distortion=None, radius=None, mode=None, sizes=None, focus=None)`

Turns on a graphical fisheye (Sarkar & Brown 1992, as in Pajek's
FishEye): nodes near the pointer spread apart, those farther away crowd
together, edges and labels following them. Each node's distance from the
focus, normalized by the radius, becomes (d+1)x/(dx+1) for distortion d.
Display only: x and y, layouts and the selection don't change (a node
dragged under the lens lands where it is dropped).

**Arguments**

- `on`: true turns it on, false off
- `distortion`: d, 0 or more (default 3)
- `radius`: in pixels (default 250); 0 distorts the whole view
- `mode`: "polar" (the default) distorts radially, "cartesian" along x and y separately
- `sizes`: true grows nodes by the local magnification
- `focus`: a node or (x, y) to fix the focus there (default: it follows the pointer)

### `getConvexHull(number)`

The shape with this number, to change it: getConvexHull(7).label =
"Core".

**Arguments**

- `number`: the shape's number, as printed: <ellipse 7 ...>

### `getConvexHulls()`

getConvexHulls(): every shape drawn by encircle and encircleBy that
is currently shown. Set a setting on all of them at once:
getConvexHulls().labelsize = 10.

### `getDisplayBackground()`

The display background color, or None when it follows the light/dark theme.

### `getDrawing(number)`

The drawing with this number, to change it: getDrawing(7).text = "hub".

**Arguments**

- `number`: the drawing's number, as printed: <drawing 7: ...>

### `getDrawings()`

The drawings on the display.

### `GradientLegend(start=None, end=None, lo=0, hi=1, ticks=None, palette=None)`

A color ramp legend. GradientLegend(start, end, lo, hi) shows the ramp
from color start at value lo to color end at value hi;
GradientLegend(palette="viridis", lo=0, hi=10) shows a palette (see
palettes; GradientLegend("viridis", 0, 10) is the same).
GradientLegend(field, title) shows a numeric field's current colors from
its lowest to its highest value (after colorBy), and follows them.

**Arguments**

- `start`: the color at lo, or a numeric field, or a palette's name
- `end`: the color at hi (with a field: the title)
- `lo`: the value at the start (default 0)
- `hi`: the value at the end (default 1)
- `ticks`: a tick mark every this many units (default: none)
- `palette`: a palette's name, instead of start and end

### `hideOverlappingLabels(on=True, by=None, padding=0)`

Hides labels that would overlap another label, rechecked as you zoom.

**Arguments**

- `on`: true hides them, false shows all
- `by`: a node field: the nodes with the highest values keep their labels, e.g. by=pagerank (the values when you run it; default: bigger nodes win)
- `padding`: pixels kept free around each label (default 0)

### `hoverFields(*fields, nodes=None, edges=None)`

Sets the fields the tooltip shows as soon as the pointer is on a node or
edge; by default it shows only the label. Waiting a moment shows every
field. hoverFields() goes back to labels only. View → Labels and
tooltips → Hover fields… picks them from a list.

**Arguments**

- `nodes`: a list of node fields for nodes' tooltips (for a field both kinds have, such as color)
- `edges`: a list of edge fields for edges' tooltips

Fields named first, as in hoverFields(dept, degree), go to nodes'
tooltips if they are node fields and to edges' if edge fields; a kind
you don't mention keeps its fields.

### `hoverStyle(color=None, width=None, dim=None, neighbors=None)`

Sets how the highlight shows when you point at a node or edge (in the
graph, or in the console, a table or a chart). Settings not given keep
their values; hoverStyle() with none goes back to the default. Display
only. vf.defaultNodeHighlights(false) turns the graph's hover highlight
off.

**Arguments**

- `color`: the outline color of what you point at
- `width`: the outline width, in pixels
- `dim`: the opacity, 0-1, of everything else while something is highlighted (true: 0.15)
- `neighbors`: false fades a node's own edges and neighbors too (they stay bright by default)

### `labelFont(family=None, weight=None)`

Draws labels (and drawText) in another font. labelFont() goes back to the
default (Helvetica).

**Arguments**

- `family`: a font installed on this computer or loaded by the page, with fallbacks after commas ("Avenir, Helvetica, sans-serif"); generic names serif, sans-serif and monospace always work
- `weight`: "normal", "bold" or a number from 100 to 900

Example: labelFont("Georgia")

### `labelOutlines(on=True)`

Draws a halo in the background color around labels so they stay readable
over edges.

**Arguments**

- `on`: true draws the halo, false turns it off

### `labelPlacement(method='candidates')`

Chooses how labels with labelpos "outside" (and edge labels, which slide
along their edge) find room. Both methods avoid other labels, nodes and
edges.

**Arguments**

- `method`: "candidates" (the default) tries 16 positions around each node, biggest nodes first, then re-places labels that still collide; "particles" also searches further out, ring by ring, and draws a leader line to labels it places away from their node

### `Legend(field=None, title=None, encoding='auto', order='auto', reverse=False)`

A legend box on the display: l = Legend(); l.add(bob, "managers").
Entries snapshot the look of the node, edge or hull at the time they are
added. Given a field, it explains it exactly as legendFor does.

**Arguments**

- `field`: a field to explain (default: an empty legend to fill with .add)
- `title`: the legend's title (default: the field's name)
- `encoding`: with a field: "color", "size", "width" or "shape" (default: chosen from the field)
- `order`: with a field: the order of its entries, as in legendFor
- `reverse`: with a field: true reverses that order

Example: Legend(dept, encoding="shape", order="value")

### `listFonts(*names)`

listFonts() lists the fonts on this computer that labelFont can use,
from a list of common ones (system, web-safe and popular free fonts):
a browser can't list every installed font, so each is checked by
measuring sample text against the generic fallbacks. listFonts("Fira
Code", "Lato") checks just these. The generic names serif,
sans-serif and monospace always work and are not listed.

### `onSelect(fn=None)`

Runs a function each time the selection changes. Whatever it changes
(colors, sizes, labels, visibility...) is put back before the next run
and when the selection is cleared, so it reads as a highlight:

```
def look(sel, rest):
    sel.color = red
    rest.labelvisible = false
onSelect(look)
```

A value something else changed meanwhile is left alone. The changes
aren't undo steps, but a session saved while something is selected keeps
them. For outline colors and fading, selectionStyle() is faster.

**Arguments**

- `fn`: called as fn(sel, rest): sel the selected nodes, rest the others; None (or nothing) stops it and puts things back

### `optimizeLabels(seconds=2)`

Moves node labels off edges, nodes and other labels where there is room
nearby (right of the node is still preferred), by simulated annealing;
edge labels slide along their edge. Labels at the default labelpos
"right" become "outside" so they can move; other positions (left,
above...) stay put. The result stays until the graph is replaced,
labelPlacement changes or you run it again. Good before exporting a
figure.

**Arguments**

- `seconds`: how long to search (default 2)

### `overrideArrowLength(length)`

Fixes the arrowhead length for all directed edges.

**Arguments**

- `length`: the length in graph units, or None to go back to the default

### `overrideArrowWidth(width)`

Fixes the arrowhead width for all directed edges.

**Arguments**

- `width`: the width in graph units, or None to go back to the default

### `printFigure(legends='inside', background=None)`

Prints the whole graph (File → Print…, ⌘P); the system's print
dialog picks the printer and paper, and the graph is scaled to fit the
page.

**Arguments**

- `legends`: "inside" where they are on screen, "right", "left", "top" or "bottom" beside the graph, or None to leave them out
- `background`: a color for the paper, e.g. "white" to save ink on a dark display (setDisplayBackground(white) also switches label colors to suit; default: the display's)

### `raiseChanged(on=True)`

Draws a node or edge on top of the others once its appearance changes
(color, size, shape, label, visibility), so what you just changed isn't
hidden under its neighbors; edges stay under nodes. On by default.

**Arguments**

- `on`: true raises changed elements, false keeps the drawing order fixed

### `removeBackgroundImage()`

Remove the background image set with setBackgroundImage.

### `removeConvexHull(hull)`

Removes one shape drawn by encircle.

**Arguments**

- `hull`: the shape, or its number (as printed: <ellipse 7 ...>)

### `removeConvexHulls(seq=None)`

Removes shapes drawn by encircle and encircleBy.

**Arguments**

- `seq`: the shapes to remove (default: all of them)

### `removeDrawing(d)`

Removes one drawing (from drawLine, drawText, drawRect or drawCircle).

**Arguments**

- `d`: the drawing, or its number

### `select(seq=None, edges=False)`

Selects nodes on the display and binds them to `sel`, as a box, lasso or
shift-click does; select() clears the selection. On the display:
shift-drag draws a box, alt-drag a lasso, shift-click adds or removes one
node.

**Arguments**

- `seq`: the nodes to select (edges select their endpoints; default: none, clearing the selection)
- `edges`: true keeps edges selected as edges, as Edit mode does

### `selectionStyle(color=None, width=None, dim=None, hideLabels=None)`

Sets how the selection shows (display only: no node or edge changes).
Settings not given keep their values; selectionStyle() with none goes
back to the default (a blue outline, nothing faded). For anything else,
onSelect() runs your own code.

**Arguments**

- `color`: the outline color round selected nodes
- `width`: the outline width, in pixels
- `dim`: the opacity, 0-1, of everything not selected while something is (true: 0.15); edges stay bright when both ends are selected
- `hideLabels`: true hides the labels of nodes not selected

### `setBackgroundImage(source, x=0, y=0)`

Shows an image behind the graph.

**Arguments**

- `source`: a file you opened, or a URL
- `x`: where its left edge goes, in graph coordinates (default 0)
- `y`: where its top edge goes, in graph coordinates (default 0)

### `setDisplayBackground(color)`

Sets the display's background color. Only the graph changes: labels and
default colors switch to suit a light or dark background, while the
console and toolbar keep the app's theme.

**Arguments**

- `color`: the color, or None to go back to the theme's (white, or dark in dark mode)

### `setEdgeColorMode(mode='original')`

Sets which color each edge is drawn in, as in Gephi's preview.

**Arguments**

- `mode`: "original" (the default): the edge's own color field; "mixed": the blend of its endpoints' colors; "source" or "target": that endpoint's color

Example: setEdgeColorMode("mixed")

### `startImages(filename='images.zip')`

Collects the images that exportPNG() and the other exports save into one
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

**Arguments**

- `filename`: the zip file's name (default images.zip)

### `startMovie(fps=30, filename='guess.webm')`

Records the display (graph canvas) as a video until stopMovie():
WebM, MP4 (where the browser can record it; else WebM) or an
animated GIF (at most 25 frames a second, 800 pixels wide).
Everything shown (layouts, morphs, edits, panning) is captured.

**Arguments**

- `fps`: frames per second (default 30)
- `filename`: the video's name, ending in .webm, .mp4 or .gif (default guess.webm)

### `stopImages()`

Stop collecting images (see startImages) and download the zip.

### `stopMovie()`

Stop recording and download the video.

## Styles and visual mappings

### `applyStyle(name)`

Runs a style's commands (one undo step).

**Arguments**

- `name`: the saved style's name

### `arrowheadBy(field)`

Gives each value of an edge field its own arrowhead (triangle, swept,
open, diamond, circle, tee, then repeating), the most common value
first; heads show on directed edges. One edge: e.arrowhead = "swept";
"none" leaves the head off.

**Arguments**

- `field`: the edge field

### `defineStyle(name, commands)`

Saves a named style: Gython lines that set colors, sizes, labels,
legends or display settings. Styles are saved with the session; the
style panel builds them for you.

**Arguments**

- `name`: the style's name
- `commands`: a list of Gython lines (or one line as a string)

### `edgeMarkBy(field, marks=None)`

Puts a mark on each edge saying its value of an edge field: shapes (dot,
square, diamond, triangle, circle, box, cross, then repeating), the most
common value first; numbers and bins get tick, ticks2 and ticks3, low to
high. One edge: e.edgemark = "dot", with markat (0 at the source to 1 at
the target), marksize and markcolor. kind >> edgemark runs this.

**Arguments**

- `field`: the edge field
- `marks`: a list of marks to use in that order (e.g. ["dot", "tick"]), or a dict that sets the listed values only (e.g. {"bond": "slash2"}); default: the order above

### `getStyles()`

The saved styles: {name: [commands]}.

### `labelBy(field, show=True)`

Sets each node's (or edge's) label to its value of a field.

**Arguments**

- `field`: the node or edge field whose values become the labels
- `show`: true (default) also shows the labels; false sets them without showing

### `legendFor(field, title=None, encoding='auto', order='auto', reverse=False)`

Adds a legend explaining what the field shows on the graph, as the last
command that used it set it up: the colors after colorize or colorBy
(one entry per value, or a gradient for numbers), the node sizes (edge
widths) after resize, with each row its node at that size, or the
shapes after shapeBy. The legend follows the graph: run colorize, resize
or the like again and it updates (until you add or remove entries
yourself).

**Arguments**

- `field`: the node or edge field
- `title`: the legend's title (default: the field's name)
- `encoding`: "auto" (default: whatever last used the field), or "color", "size", "width" or "shape" (a field nothing has used gets colors)
- `order`: "auto" (default: sizes and color scales by value, one-color-per-category legends by count), "value" (text in natural order: dept2 before dept10) or "count" (largest group first)
- `reverse`: true turns the order around

### `lineStyleBy(field)`

Gives each value of an edge field its own line style (solid, dashed,
dotted, double, wave, taper, fuzzy, then repeating), the most common
value first. One edge: e.linestyle = "dashed"; the styles are solid,
dashed, dotted, taper (narrows toward the target), wave, double, fuzzy,
gradient (source color to target color) and flow (dashes moving toward
the target).

**Arguments**

- `field`: the edge field

### `polygon(sides)`

The node style for a regular polygon, a corner at the top.
polygonBy(field) sets one per node from a field.

**Arguments**

- `sides`: number of sides, 3 to 64

Example: (dept == 'dept1').style = polygon(5)

### `polygonBy(field, smallest=3, largest=12)`

Draws each node as a regular polygon whose number of sides comes from a
node field (as Gephi's Polygon Shaped Nodes): a whole-number field gives
the sides directly; any other field gives each value its own polygon,
3, 4, 5, … sides, the most common value first.

**Arguments**

- `field`: the node field
- `smallest`: fewest sides (default 3, at least 3)
- `largest`: most sides (default 12, at most 64)

### `removeLegend(legend)`

Removes one legend (the × on a legend runs this).

**Arguments**

- `legend`: the legend, or its number (the one shown as <legend 2: …>)

### `removeLegends()`

removeLegends() removes every legend.

### `removeStyle(name)`

Deletes a saved style.

**Arguments**

- `name`: the saved style's name

### `shapeBy(field, levels=None, transform='linear', ordered=None, order=None)`

Gives node shapes by a field. Categories (text, or a field of group
numbers such as louvain_class) get the most distinct shapes first:
circle, triangle, square, diamond, hexagon, rounded square, octagon,
then repeating; past five, shapes get hard to tell apart, so color is
the better choice. Numbers get polygons with more sides for higher
values: triangle, square, pentagon, and so on. legendFor(field,
encoding="shape") explains them, in the same order with legendFor(...,
order="value"). polygonBy(field) instead reads a whole-number field as
the number of sides itself.

**Arguments**

- `field`: the node field
- `levels`: for numbers, how many shape steps, 2 to 10 (default: one per value, at most 6, i.e. up to an octagon)
- `transform`: for numbers, how values are binned: "linear" (default), "log", "sqrt" or "rank" (equal counts)
- `ordered`: true treats the values as numbers, false as categories (default: guessed from the field; e.g. ordered=false for 1/2 codes)
- `order`: for categories, which value gets the first shape: the field's own order (dept.order = ...; when it has none, "count": the most common first), "count", "value" (dept2 before dept10), "text" (dept10 before dept2) or a list of values (unlisted values follow, by count)

Example: shapeBy(dept, order=['dept3', 'dept1'])

### `table(seq=None, *more, sort=None, descending=None, docked=None, columns=None)`

Opens the data table, or, after >>, prints a table in the console.
table() opens the data table of all nodes; table(sel), table(freq > 10)
or table(g.edges) shows just those. After >> it is an output format:
x >> table prints x as a table in the console, x >> table(degree, dept,
sort=degree) with those columns; x >> table(docked=true) opens the data
table with x instead. Rows of tuples get headers from columns=.

**Arguments**

- `seq`: the nodes or edges to show (default: all nodes); after >>, the first column (a field)
- `sort`: a field to order the rows by (largest first)
- `descending`: false sorts smallest first
- `docked`: true (after >>) opens the data table instead of printing
- `columns`: headers for rows of tuples (with docked=true, the fields to show)

Example: [(n, n.degree) for n in sel] >> table(columns=["node", "degree"])

## Pie nodes, borders and edge bundling

### `borderBy(field, width=2.5)`

Give node borders a distinct color per value of a field (as colorize
does for fills) and widen them. Nodes with no value keep their border.

**Arguments**

- `field`: the node field to color borders by
- `width`: the border width (one width for the whole display)

### `bundleEdges(field=None, strength=0.85, method=None, neighbors=10, angleStrength=1.2, stiffness=0.1, compatibility=0.6, cycles=6)`

Bundle edges that run alike, so the main flows stand out of a
hairball. Layouts and removeBundles() straighten them again. Three
methods:

```
bundleEdges()                 MINGLE (multilevel, saves "ink"): fast,
                              tree-like bundles; good for large graphs
bundleEdges(method="fdeb")    force-directed edge bundling: smooth,
                              organic curves; up to a few thousand edges
bundleEdges(louvain_class)    through the centers of the groups of a
                              node field
```

**Arguments**

- `field`: a node field: bundle edges through the centers of its groups (default: a geometric method)
- `strength`: 0 to 1: how far to pull toward the bundles (0 = straight lines)
- `method`: "mingle" or "fdeb" (default: "mingle" when no field is given)
- `neighbors`: MINGLE: how many edges each is compared with
- `angleStrength`: MINGLE: higher allows sharper turns
- `stiffness`: FDEB: the stiffness of each edge
- `compatibility`: FDEB: 0 to 1, how alike edges must be to attract
- `cycles`: FDEB: how many rounds of refinement

### `pieChart(fields, palette=None, labels=None)`

Draw each node as a pie whose slices are its values of some fields.

**Arguments**

- `fields`: a list of numeric fields, one slice each; or one text field holding each node's own list of values: v1.f = [12, 21, 12] gives v1 three slices (slice k has the same color on every node)
- `palette`: the slice colors: a list of colors, or a color scale's name such as "Set2" (see palettes). Default: distinct colors
- `labels`: names for the slices in the legend (default: the field names)

Example: pieChart([f1, f2, f3])

### `pieNeighbors(field)`

Draw each node as a pie of its neighbors' values of a categorical
field (the most common values; the rest as "other").

**Arguments**

- `field`: the categorical node field, e.g. dept

### `removeBundles()`

Draw edges straight again after bundleEdges.

### `removePies()`

Draw nodes normally again (after pieChart / pieNeighbors).

## Grouping: collapse and expand

### `collapse(seq, name=None, show=None, **options)`

Replaces some nodes with one meta-node (see module help) and returns it.
Also a pipe: (dept == 'dept4') >> collapse is collapse(dept == 'dept4'),
and a field, dept >> collapse(show="pie", by=degree), is collapseBy(dept,
...).

**Arguments**

- `seq`: the nodes to collapse (a field instead collapses each of its values, as collapseBy)
- `name`: the meta-node's name (default: group1, group2, ...)
- `show`: how to draw it: None or "node", a plain node; "nodetrix", an adjacency matrix (as matrixGroup); or any of groupRepresentations(), e.g. "pie" with by=dept (a pie of the members' depts), "thumbnail" (a small drawing of them), "hull". Extra keywords such as by= go to that representation

### `collapseBy(field=None, smallest=3, show=None, **options)`

Collapses each group of nodes sharing a value of a field into a meta-node
named after the value, then nudges nodes apart. expandAll() goes back.

**Arguments**

- `field`: node field whose values define the groups (default: finds communities first with louvainClusters())
- `smallest`: fewest members a group needs to be collapsed
- `show`: how to draw the groups, as in collapse; extra keywords such as by= go to that representation

Example: collapseBy(louvain_class, show="pie", by=dept) shows what each community is made of

### `expand(node)`

Brings back the nodes a meta-node stands for (also: double-click it).
Returns them.

**Arguments**

- `node`: the meta-node, or a list of them to expand each (louvainClusters() >> collapse >> expand)

### `expandAll()`

Expand every collapsed group (repeatedly, for nested groups).

### `groupLinks(mode=None, width=None)`

Chooses how links to and between collapsed groups (meta-nodes and NodeTrix
matrices) are drawn, now and for groups made later. The modes:

```
"each"       every underlying link (a matrix's from its member's row
             or column)
"merged"     the same, drawn thick (width 6 unless given), so links
             leaving neighboring rows blend into bands
"bundled"    every link; between two matrices those leaving the same
             sides gather into one band (Henry, Fekete and McGuffin
             2007); for meta-nodes, as "each"
"aggregate"  one link per pair, as wide as the number of links it
             stands for, labeled with that number
```

**Arguments**

- `mode`: "each", "merged", "bundled" or "aggregate"; None goes back to the defaults (one link per neighbor for a meta-node, every link for a matrix)
- `width`: the links' width, in any mode (default: the mode's own)

### `isGroup(node)`

True if node is a collapsed group (meta-node).

**Arguments**

- `node`: the node to check

### `matrixGroup(seq, name=None)`

Collapses some nodes into one node drawn as their adjacency matrix
(NodeTrix, Henry, Fekete and McGuffin 2007): a row and a column per member,
ordered so that dense blocks show, a filled cell for each edge between two
members. Edges to the rest of the graph stay one per member, attached at
that member's row (left or right side) or column (top or bottom),
whichever faces the other end; between two matrices an edge runs from a
row of one to a column of the other. expand(it) or a double-click brings
the nodes back. nodeTrix() does this for every community. Returns the
matrix node.

**Arguments**

- `seq`: the nodes to collapse
- `name`: the matrix node's name (default: group1, group2, ...)

### `nodeTrix(field=None, smallest=3)`

Draws each group of nodes sharing a value of a field as an adjacency
matrix, keeping the node-link drawing between them (matrixGroup). Dense
communities read better as matrices; the sparse links between them read
better as lines. Nodes are then nudged apart (noverlapLayout) to leave room
for the members' names. expandAll() goes back. Returns the matrix nodes.
The same as collapseBy(field, show="nodetrix").

**Arguments**

- `field`: node field whose values define the groups (default: finds communities first with louvainClusters())
- `smallest`: fewest members a group needs to become a matrix

### `nodeTrixLinks(mode='each', width=None)`

The same as groupLinks(mode): how links between NodeTrix matrices (and to
other nodes) are drawn, with the options of Henry, Fekete and McGuffin
2007.

**Arguments**

- `mode`: "each", "merged", "bundled" or "aggregate" (see groupLinks)
- `width`: the links' width (default: the mode's own)

### `ungroup(node)`

Expands a group and every group nested inside it, back to the nodes it was
made of (expand opens one level). Returns them.

**Arguments**

- `node`: the group (meta-node) to take apart

## Several graphs: subgraphs and tabs

### `bibliographicCoupling(method='count', name=None)`

Turns a citation network (citing paper -> cited paper) into a new graph
where two papers are linked when they cite the same earlier work
(Kessler 1963): `shared` counts their references in common. Unlike
co-citation it is fixed once the papers are published, so it suits new
papers that nobody cites yet. Opens as a new graph like cocitation().

**Arguments**

- `method`: "count" (default): weight is the number of shared references; "salton" divides that by the square root of the product of their numbers of references
- `name`: the new graph's name (default: "coupling")

### `closeGraph(name)`

Discards a graph that isn't the current one.

**Arguments**

- `name`: the graph's name

### `cocitation(method='count', name=None)`

Turns a citation network (citing paper -> cited paper) into a new graph
where two papers are linked when later papers cite them together (Small
1973): `shared` counts those papers. Papers often cited together are
usually about the same thing. It opens as a new graph with the same
nodes, fields and positions (use(name) goes back).

**Arguments**

- `method`: "count" (default): weight is the number of papers citing both; "salton" divides that by the square root of the product of the two papers' citation counts, so two famous papers aren't linked just for being famous
- `name`: the new graph's name (default: "co-citation")

### `graphNames()`

The graphs in this session; the current one first.

### `newGraph(name='untitled')`

Starts an empty graph and switches to it.

**Arguments**

- `name`: the new graph's name (default "untitled"; a number is added if it is taken)

### `project(field, keep, method='count', name=None, backbone=None, alpha=0.05, samples=200, seed=0)`

Turns a two-mode network (people and the events, groups or papers they
belong to) into a one-mode network of just the nodes of one kind: two
are linked when they share a neighbor of the other kind. It opens as a
new graph (the two-mode one stays; use(name) goes back), keeping fields
and positions. Each edge gets `shared` (how many neighbors in common)
and `weight` (set by method); each kept node gets `affiliations`, its
number of other-kind neighbors.

**Arguments**

- `field`: the node field that says which kind each node is
- `keep`: the value of field for the nodes to keep
- `method`: how `weight` is computed:

  ```
  "count"    the number shared (default)
  "jaccard"  shared / neighbors of either (0..1; removes
             the size effect of very active nodes)
  "newman"   each shared neighbor adds 1/(its degree - 1),
             so a small event counts more than a crowded
             one (fractional counting, as for co-authorship)
  "sri"      the simple ratio index of animal behaviour:
             groups seen together / groups either was seen
             in (= "jaccard")
  "hwi"      the half-weight index: together / the mean of
             the two animals' numbers of groups (2x / (a +
             b)), which allows for animals missed when
             present (Cairns and Schwager 1987)
  ```
- `name`: the new graph's name (default: keep + " projection")
- `backbone`: keep only the links whose number of shared neighbors is higher than chance (one-sided p < alpha, no correction for testing many pairs), storing p in each edge's field p:

  ```
  "hypergeometric"  given the two nodes' numbers of
                    neighbors (Tumminello et al. 2011)
  "fdsm"            against `samples` random networks
                    keeping every node's number of
                    neighbors exactly (curveball swaps;
                    Zweig and Kaufmann 2011)
  "sdsm"            against the bipartite configuration
                    model, which keeps them on average
                    (Neal 2014)
  ```

  Default: keep every link
- `alpha`: the p-value cut-off for backbone (default 0.05)
- `samples`: how many random networks backbone="fdsm" draws (default 200)
- `seed`: seed for backbone="fdsm" (default 0)

For sightings of animals in groups, backbone="fdsm" is the data-stream
permutation test of preferred associations (Bejder et al. 1998): who is
seen together more than their numbers of sightings explain.

Example: project(kind, "woman"); project(kind, "event") gives the event
network

### `renameGraph(name)`

Renames the current graph.

**Arguments**

- `name`: the new name (must not be taken)

### `subgraph(seq=None, name=None, induced=False)`

Makes a new graph of exactly what a set selects, keeping fields,
positions and look, and switches to it: a set of nodes gives those nodes
and the edges among them (subgraph(dept == "dept3")); a set with edges
gives just those edges and their endpoints, plus any nodes listed
(subgraph(freq > 100) is the heavy-tie network;
subgraph(shortestPath(a, b)) is the path). use(name) goes back. As
showOnly does for the display.

**Arguments**

- `seq`: the nodes and/or edges to keep (default: the current selection)
- `name`: the new graph's name (default: the current graph's name plus "part")
- `induced`: true keeps every edge among the selected nodes, even when seq lists edges

### `use(name)`

Switches to another graph of this session (see graphNames()).

**Arguments**

- `name`: the graph's name

## Time: ranges, years and the timeline

### `showTime(t, field=None, window=None)`

Show only what exists at a time. Edges are shown only when both ends
are; with an edge field (when each reply was posted), the nodes shown
are those with an edge shown.

**Arguments**

- `t`: the time: a number, or for a date field a date such as "2021-03-04" or "2021-03-04 18:00"
- `field`: a numeric or date field (or its name): show the elements whose value is <= t. Default: the elements whose ranges contain t (elements without ranges stay visible)
- `window`: with a field, show only values within the last window before t (for dates in days, or "12h", "30min", "2w", "3mo", "1y"; default: everything up to t)

Example: showTime("2021-03-04", date, window=7) shows the week up to
4 March

## Presentations (slides)

### `addSlide(note='', camera=None, at=None)`

Save the current graph (as a state) and view as a slide. Returns the
slide's index.

**Arguments**

- `note`: the slide's note
- `camera`: the view as [x, y, zoom] (filled in by the page)
- `at`: insert the slide at this index (default: at the end)

### `moveSlide(index, to)`

Move a slide to another position.

**Arguments**

- `index`: the slide's index, from 0
- `to`: its new index

### `noteSlide(index, note)`

Change a slide's note.

**Arguments**

- `index`: the slide's index, from 0
- `note`: the new note

### `removeSlide(index)`

Delete a slide.

**Arguments**

- `index`: the slide's index, from 0

### `showSlide(index, duration=1200)`

Morph the graph to a slide's state and move the camera to its view.

**Arguments**

- `index`: the slide's index, from 0
- `duration`: how long the morph takes, in milliseconds

### `slides()`

The slides' notes, in order.

## Data from the web: URLs, SPARQL, NDEx, Neo4j, packages

### `download(url, filename=None)`

Saves a text file (CSV, a matrix, a node table, ...) from the web into the
working folder and returns its name, so any command that reads files can
use it. In the browser the server must allow cross-origin requests
(GitHub's raw.githubusercontent.com does).

**Arguments**

- `url`: web address of the file
- `filename`: name to save it as (default: the last part of the URL)

Example: makeFromCSV(download(edges_url), download(nodes_url))

### `graphql(query, endpoint, token=None, headers=None, variables=None)`

Runs a GraphQL query and returns its data as Python dicts and lists.

**Arguments**

- `query`: the GraphQL query text
- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers
- `variables`: a dict of values for the query's variables

### `installPackage(name)`

Installs a Python package into this session (pure-Python wheels from PyPI,
or Pyodide's own packages such as scipy), in the background; a note
appears when it's ready to import.

**Arguments**

- `name`: the package's name, e.g. scipy

### `makeFromCypher(query, url='http://localhost:7474', user=None, password=None, database='neo4j')`

Runs a Cypher query on a Neo4j server's HTTP API and builds the graph from
the nodes and relationships it returns (properties become fields).

**Arguments**

- `query`: the Cypher query text
- `url`: address of the Neo4j server
- `user`: user name (default: none, no login)
- `password`: password for user
- `database`: name of the database to query

### `makeFromFile(filename, member=None)`

Opens a graph file in any format GUESS reads, choosing the reader from the
file's extension or, when the extension doesn't say (.xml, .txt, .json,
...), from its content: GraphML, XGMML, SBML, PSI-MI, KGML or GPML in .xml;
PSI-MI TAB, SIF or CSV in .txt; Cytoscape.js JSON or CX in .json. A Pajek
.clu, .vec, .per or .cls adds a field to the current graph instead
(readPartition, ...). Compressed files (.gz, .bz2, .xz, .zip) are unpacked
first. A SAS transport file (.xpt) is read by makeFromCSV. A zip with an
__init__.gy is a project: openProject runs it.
Opening a file in the page (File -> Open, or dropping it) does this.

**Arguments**

- `filename`: the file to open
- `member`: for a zip holding several graph files, the one to open (default: the only one)

Example: makeFromFile("data.zip", "edges.csv")

### `makeFromGraphQL(query, endpoint, token=None, headers=None, variables=None)`

Builds a graph from a GraphQL answer: every object with an id is a node,
its plain values are fields, and an object or list inside it is an edge
(field: the GraphQL field's name). Ask for id (and __typename, which
becomes kind) on everything you want as a node. An object without an id
adds its values to the node above it, unless it wraps one object with an
id (edges { role node }): then its values go on that edge.

**Arguments**

- `query`: the GraphQL query text
- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers
- `variables`: a dict of values for the query's variables

### `makeFromGraphQLSchema(endpoint, token=None, headers=None)`

Maps a GraphQL service: each object, interface, union, enum or input type
is a node, and each field whose type is another of them is an edge (field:
the field's name; many: whether it holds many). A guide to what
makeFromGraphQL can ask for.

**Arguments**

- `endpoint`: URL of the GraphQL service
- `token`: sent as a Bearer token (default: none)
- `headers`: a dict of extra HTTP headers

### `makeFromNDEx(uuid, server='https://www.ndexbio.org')`

Opens a public network from the NDEx repository (Cytoscape's network
commons), with its attributes and layout.

**Arguments**

- `uuid`: the network's NDEx id
- `server`: URL of the NDEx server

### `makeFromOpenAlex(search, limit=200, mode='citations')`

Searches OpenAlex (the open catalog of scholarly works, CC0) for works
with some words in the title, takes the most cited, and opens their
citation network (citing -> cited) with `title`, `year`, `cites`
(citations from anywhere), `venue` and `firstauthor`. Ready for
mainPath(), leidenClusters() and the Text cookbook's recipes.

**Arguments**

- `search`: words to look for in titles
- `limit`: how many works to take, most cited first (1 to 1000)
- `mode`: "citations": the citation network; "authors": a two-mode paper-author network instead (kind = paper or author), ready for project(kind, "author")

Example: makeFromOpenAlex("graph drawing")

### `makeFromSPARQL(query, endpoint='https://query.wikidata.org/sparql', directed=True)`

Builds a graph from a SPARQL query whose rows bind ?source and ?target
(optionally ?sourceLabel / ?targetLabel, used as labels; any other
variables become edge fields). E.g. a Wikidata query for "influenced by"
links.

**Arguments**

- `query`: the SPARQL query text
- `endpoint`: URL of the SPARQL service (default: Wikidata's)
- `directed`: true: edges run from ?source to ?target; false: undirected

### `makeFromSTRING(genes, species=9606, score=0.7, add=0, server='https://string-db.org')`

Opens the protein interactions among some genes from the STRING database
(string-db.org). Nodes get `description`, `stringId` and `query` (true for
the genes you asked for); edges get `score` (also `weight`) and the
evidence behind it: `experiments`, `databases`, `textmining`,
`coexpression`, `neighborhood`, `fusion`, `cooccurrence` (each 0..1).
STRING data are CC BY 4.0: cite it.

**Arguments**

- `genes`: gene names, a list or one string separated by spaces or commas
- `species`: NCBI taxon id (9606 human, 10090 mouse, 4932 yeast, 7227 fly, 6239 worm, 3702 Arabidopsis, 511145 E. coli)
- `score`: minimum combined confidence, 0 to 1 (0.4 medium, 0.7 high, 0.9 highest)
- `add`: also bring in this many proteins that interact most with the query
- `server`: URL of the STRING server

Example: makeFromSTRING(["TP53", "MDM2", "ATM"])

### `makeFromURL(url, format=None)`

Downloads a graph (GDF, GEXF, GraphML, GML, DOT, Pajek, DL, CSV, RDF
(Turtle, N-Triples, RDF/XML), Cytoscape's SIF, NNF, Cytoscape.js JSON,
CX/CX2 and XGMML, PSI-MI TAB or XML, SBML, BioPAX, KEGG KGML, WikiPathways
GPML, a .guess session or a .py script) and opens it.

**Arguments**

- `url`: web address of the file
- `format`: the file's extension, e.g. ".gexf", when the URL doesn't end in it (default: from the URL; the biological formats are also recognized by their content)

### `makeFromWikipedia(title, limit=150, lang='en')`

Opens a page's link network: the page, the articles it links to, and every
link among them (directed: linking page -> linked page). Node `hop` is 0
for the start page and 1 for the others; `indegree` then shows which
linked articles the neighborhood itself points to most (identifier pages
such as "Doi (identifier)", linked by citation templates, are left out).
Wikipedia text is CC BY-SA; the link structure is what's loaded here.

**Arguments**

- `title`: title of the start page
- `limit`: most linked articles to include
- `lang`: language edition, e.g. "en", "de", "fr"

Example: makeFromWikipedia("Graph drawing")

### `sparql(query, endpoint='https://query.wikidata.org/sparql')`

Runs a SPARQL query and returns the rows as a list of {variable: value}
dicts.

**Arguments**

- `query`: the SPARQL query text
- `endpoint`: URL of the SPARQL service (default: Wikidata's)

## Standalone web pages (exportHTML)

### `exportEmbed(filename='graph.json', title=None, hidden=False, fields=True, states=None, sliders=None, script=True)`

Writes the graph for embedding in your own web page: the data as JSON
and, next to it, guess-view.js. The element does everything
exportHTML's page does, and several can share a page.

**Arguments**

- `filename`: the JSON file's name
- `title`: a title shown above the graph (default: none)
- `hidden`: true includes hidden nodes and edges
- `fields`: false leaves the data fields out (a smaller, more private page)
- `states`: a list of states saved with saveState, e.g. [1999, 2000], or true for every saved state: adds a player that animates between them (positions, sizes, colors and which elements are visible)
- `sliders`: a list of number fields, e.g. ["degree", "weight"]: adds a slider per field that hides nodes or edges below it
- `script`: false skips writing guess-view.js, when you already have it

In the page:

```
<script src="guess-view.js"></script>
<guess-graph src="graph.json" style="height:500px"></guess-graph>
```

From the page's own script: el.select("bob"), el.highlight(["bob",
"alice"]) (null clears), el.zoomTo(["bob", "alice"]) (center and zoom on
them), el.fit(), el.camera / el.setCamera({x, y, zoom}), el.showState(2);
the element fires "nodeselect" and "nodehover" events (event.detail has
the node's name, label and fields, or is null).

Example: exportEmbed("graph.json")

### `exportHTML(filename='graph.html', title=None, hidden=False, fields=True, states=None, sliders=None)`

Writes the graph as one self-contained web page: open it in any browser, from disk or a web server, with nothing
else to install. It shows the graph as drawn here (colors, sizes,
shapes, labels, legends, images) and lets the reader pan and zoom,
search by name, hover for a node's fields, click to see its neighbors
and click a legend entry to hide or show that color.

**Arguments**

- `filename`: the page's file name
- `title`: the page's title (default: the graph's name, else "Graph")
- `hidden`: true includes hidden nodes and edges
- `fields`: false leaves the data fields out (a smaller, more private page)
- `states`: a list of states saved with saveState, e.g. [1999, 2000], or true for every saved state: adds a player that animates between them (positions, sizes, colors and which elements are visible)
- `sliders`: a list of number fields, e.g. ["degree", "weight"]: adds a slider per field that hides nodes or edges below it

Example: exportHTML("graph.html", sliders=["degree"])

## Live graph streams (Gephi streaming protocol)

### `stopStream()`

stopStream() stops every stream started with streamFrom.

### `streamFrom(url)`

Follows a live graph stream in the Gephi streaming format (Gephi's Graph
Streaming plugin). Nodes and edges are added, changed and removed as
events arrive (between commands, so a long command delays them); new
nodes appear next to a neighbor. Streamed changes are not undo steps.
stopStream() stops it. The server must allow cross-origin requests
(CORS) from this page.

**Arguments**

- `url`: an http:// or https:// URL that sends one JSON event per line, such as Gephi's own "http://localhost:8080/workspace1?operation=getGraph", or a ws:// or wss:// WebSocket sending one event per message

## AI assistants (MCP bridge)

### `connectAssistant(port=7777)`

Connect this page to an AI assistant through the
GUESS MCP bridge (mcp/guess-mcp.mjs, which the assistant starts; see
the manual). The assistant can then run Gython here, read a summary
of the graph and the command help, and see the view. Everything it
runs appears in the console marked "assistant" and can be undone.
disconnectAssistant() ends it.

**Arguments**

- `port`: the bridge's port; must match GUESS_MCP_PORT

### `disconnectAssistant()`

disconnectAssistant() disconnects the AI assistant (see connectAssistant).

## Cytoscape formats: SIF, NNF, Cytoscape.js JSON, CX/CX2, XGMML, .cys sessions

### `exportCYJS(filename='graph.cyjs')`

Write the graph as Cytoscape.js JSON, which Cytoscape (File → Import
→ Network from File) and Cytoscape.js read: every field as data,
positions, and each node's color, size and shape as data (color,
width, height, shape) for a style to map.

**Arguments**

- `filename`: the file to write

### `makeFromCX(filename, directed=True)`

Replace the graph with a network in CX2 or CX (version 1), the
formats of NDEx and Cytoscape's exchange format: attributes (typed as
declared), node positions, and the default and per-node colors, sizes
and shapes. Nodes are named by their `name` (a name two nodes share
gets the id added).

**Arguments**

- `filename`: the .cx2 or .cx file to read
- `directed`: true loads edges directed (CX edges have a direction, as in Cytoscape); false loads them undirected

Example: makeFromCX("network.cx2")

### `makeFromCYJS(filename)`

Replace the graph with Cytoscape.js JSON, as Cytoscape exports for
the web (File → Export → Network to File → Cytoscape.js JSON) and as
Cytoscape.js uses: each node's and edge's data become fields,
positions are kept, and compound (group) nodes become the field
`parent` of their members. Nodes are named by their `name` (or label);
a name two nodes share gets the node's id added. exportCYJS writes the
format.

**Arguments**

- `filename`: the .cyjs (JSON) file to read

Example: makeFromCYJS("network.cyjs")

### `makeFromCYS(filename, network=None)`

Open a network from a Cytoscape session file: its attributes, and
positions, colors, sizes and shapes from its view. Styles (Cytoscape's
visual mappings) aren't read.

**Arguments**

- `filename`: the .cys file to read
- `network`: which network to open, since a session can hold several: its name, its number in the listing (from 0), or "all" to open each as a graph of its own (tabs above the graph; use(name) switches). Default: the first, with the others listed

Example: makeFromCYS("session.cys")

### `makeFromNNF(filename)`

Replace the graph with a Cytoscape nested network file: lines
`network node` (a node in a network) and `network source type target`
(an edge), # comments. Every network's nodes and edges are loaded
together: `network` says which network(s) each node and edge is in,
and a node named after a network (one that stands for it, nested
inside another) has that name in `nested`. So showOnly(network ==
'M1') shows one network, and collapse(network == 'M1') folds a nested
network into a node.

**Arguments**

- `filename`: the .nnf file to read

Example: makeFromNNF("nested.nnf")

### `makeFromSIF(filename, directed=False)`

Replace the graph with a Cytoscape SIF file (simple interaction
format): each line is `source type target [target …]`, or a lone node
name. If the file has tabs, fields are tab-separated and names may
contain spaces; otherwise names are separated by spaces. The type goes
in the edge field `interaction` (colorize(interaction) shows it).

**Arguments**

- `filename`: the .sif file to read
- `directed`: true makes every edge run from source to target; false loads them undirected

Example: makeFromSIF("network.sif")

### `makeFromXGMML(filename)`

Replace the graph with an XGMML file, Cytoscape's XML format: node
and edge attributes (typed: string, integer, real, boolean; lists
joined with '; '), and each node's graphics: position, size, fill and
outline color and shape. Files with bare '&' characters (a common
fault) are repaired as they are read.

**Arguments**

- `filename`: the .xgmml file to read

Example: makeFromXGMML("network.xgmml")

## Biology formats: PSI-MI (MITAB, XML), SBML, BioPAX, KEGG KGML, WikiPathways GPML

### `makeFromBioPAX(filename, mode='sif')`

Opens a BioPAX level 3 pathway, as Reactome, Pathway Commons and
WikiPathways export them.

**Arguments**

- `filename`: the BioPAX (.owl) file to read
- `mode`: "sif": a simple network of molecules, after Pathway Commons' SIF rules: a reaction links what it uses to what it produces ("used-to-produce"); the controller of a reaction (a catalysis or other control) links to what it changes ("controls-state-change-of", or "controls-production-of" for small molecules) with the `sign` (activation, inhibition); the regulator of a gene's expression links to its product ("controls-expression-of"); molecular interactions link their participants ("interacts-with"); and each complex is a node linked to its components ("in-complex-with"). Forms of the same protein (states, places) are one node. "reactions": keeps the reactions as small nodes instead, with left, right, controller and participant edges

Example: makeFromBioPAX("pathway.owl")

### `makeFromGPML(filename)`

Opens a WikiPathways pathway (GPML 2013a or 2021), drawn as on
WikiPathways: data nodes at their positions, with their colors, shapes
and database references (`xref_db`, `xref_id`). Interactions become edges
with their `arrow` (mim-conversion, mim-catalysis, mim-inhibition, Arrow,
TBar, ...). An interaction that ends on another one (a catalysis on a
conversion) meets it at a small anchor node; groups that interactions
point at become nodes, and members have the group in `group`.

**Arguments**

- `filename`: the GPML file to read

Example: makeFromGPML("WP707.gpml")

### `makeFromKGML(filename)`

Opens a KEGG pathway map (KGML), drawn as on KEGG: genes, compounds and
linked maps at their positions, in their colors and shapes, labeled with
the first name. Relations become directed edges with `kind` (PPrel,
GErel, ECrel, PCrel) and `subtype` (activation, inhibition,
phosphorylation, ...); reactions become edges from substrates to products
with the `enzyme`. Entries in a group (a complex) have the group in
`group`.

**Arguments**

- `filename`: the KGML file to read

Example: makeFromKGML("hsa04115.xml")

### `makeFromMITAB(filename, merge=True)`

Opens molecular interactions in PSI-MI TAB (MITAB 2.5, 2.6 or 2.7), as
IntAct, BioGRID, MINT and the IMEx databases export them. Each interactor
becomes a node named by its gene name when the file gives one (else its
short label or identifier), with `ident`, `taxid`, `species`, `kind` and
`aliases`. Each pair becomes an edge with the detection `method`, `kind`
(interaction type), `pubmed`, `author`, `sourcedb`, `interaction` ids and
IntAct's `miscore`. An interactor paired with itself is a self-loop.

**Arguments**

- `filename`: the MITAB file to read
- `merge`: true merges repeated evidence for a pair into one edge with an `evidence` count; false keeps one edge per line

Example: makeFromMITAB("interactions.txt")

### `makeFromPDB(source, cutoff=8.0, chain=None)`

Turns a protein structure into a residue contact network: one node per
amino acid (named like LYS48, with `residue`, `aa` (one letter), `seq`,
`chain`, `structure` = helix, strand or coil from the file's HELIX/SHEET
records, and its alpha-carbon's 3D position `x3`, `y3`, `z3`). Edges join
residues next to each other along the chain (kind "chain") and residues
whose alpha carbons are close (kind "contact", with `distance`). Nodes
are placed by the structure's two main directions, so the picture looks
like the folded protein seen from its widest side.

**Arguments**

- `source`: a four-character PDB id, downloaded from RCSB (files.rcsb.org), or a .pdb or .cif (mmCIF) file
- `cutoff`: the largest alpha-carbon distance, in angstroms, that counts as a contact (default 8)
- `chain`: keep only this chain, e.g. "A" (default: all chains)

Example: makeFromPDB("1ubq") or makeFromPDB("protein.pdb")

### `makeFromPSIMI(filename, merge=True)`

Opens molecular interactions in PSI-MI XML (2.5 or 3.0), with the same
nodes and fields as makeFromMITAB. An interaction with more than two
participants is expanded into pairs: from the bait to each prey when a
bait is named (spoke expansion), otherwise between every pair (matrix
expansion); the edge field `expansion` says which.

**Arguments**

- `filename`: the PSI-MI XML file to read
- `merge`: true merges repeated evidence for a pair into one edge with an `evidence` count; false keeps one edge per interaction

Example: makeFromPSIMI("interactions.xml")

### `makeFromSBML(filename, reactions='nodes')`

Opens a systems biology model (SBML level 2 or 3). Species become nodes
(`compartment`, `initial` amount or concentration, `sbo`). A species name
used in two compartments gets the compartment added, as "ATP [cytosol]".
Positions from the SBML layout package are kept.

**Arguments**

- `filename`: the SBML file to read
- `reactions`: "nodes": each reaction becomes a small gray node, with directed edges from its reactants and modifiers and to its products (`role`, `stoichiometry`); "edges": each reaction becomes edges from reactants (and modifiers) to products

Example: makeFromSBML("model.xml")

## Import and export: Excel, RDF, Bluesky, JSON, KML, shapefiles, standalone HTML

### `exportJSON(filename='graph.json', format='graphology')`

Write the graph for sigma.js and graphology (graph.import(data)):
nodes with label, x, y, size, color and every data field, edges with
weight, size, color and fields; hidden elements are marked hidden.
Offered as a download.

**Arguments**

- `filename`: file to write
- `format`: "graphology", or "sigma" for the older sigma.js JSON ({nodes: [{id, label, x, y, size, color, attributes}], edges: [...]}) that Gephi's JSON Exporter makes

Example: exportJSON("graph.json")

### `exportKML(filename='graph.kml', lat=None, lon=None)`

Write the graph for Google Earth and other maps: each node with
coordinates a placemark (its color, label and fields), each edge
between two placed nodes a line (its color and width). Offered as a
download.

**Arguments**

- `filename`: file to write
- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)

Example: exportKML("x.kml", lat="y", lon="x")

### `exportSHP(filename='graph.zip', lat=None, lon=None)`

Write shapefiles for GIS (QGIS, ArcGIS) in a zip: nodes.shp (points, with name, label, color and the node fields)
and edges.shp (lines between placed nodes, with source, target,
weight, color and the edge fields), in WGS 84 longitude/latitude.
Field names are cut to 10 characters, as the format requires. Offered
as a download.

**Arguments**

- `filename`: file to write (a .zip)
- `lat`: node field holding latitude (default: found by name, latitude or lat)
- `lon`: node field holding longitude (default: found by name, longitude, lon or lng)

Example: exportSHP("graph.zip")

### `makeFromBluesky(handle, depth=1, limit=100, mode='follows', maxNodes=500)`

Open a Bluesky account's network from the public API: the account
and the accounts it follows (or that follow it), with directed
"follows" edges. Nodes are
named after their handles with punctuation as underscores, so they are
variables (bsky.app is bsky_app; the handle field keeps bsky.app), and
get did, followers, follows, posts and description; labels are
display names.

**Arguments**

- `handle`: the account's handle, e.g. "alice.bsky.social"
- `depth`: 1: the account and its accounts. 1.5: the ego network, those plus every follow among them all (both ways) but no one else (about n^2/60 requests for n accounts, so keep limit modest). 2, 3, ...: also fetches the same for each account found, adding the ties among them and new accounts
- `limit`: the most accounts to fetch for each account
- `mode`: "follows" (whom it follows), "followers" (who follows it) or "both"
- `maxNodes`: the most accounts in all

Example: makeFromBluesky("alice.bsky.social", depth=1.5, mode="both")

### `makeFromCooccurrence(filename, column=None, separator=';', sheet=None, keep=True)`

Build a network of the values that share a cell: each row's list
links every pair in it, as co-authors on a paper or keywords on an
article. Nodes get `count` (rows they appear in); edges `weight`
(rows they share).

**Arguments**

- `filename`: path of a .csv, .tsv or .xlsx file
- `column`: the column holding the lists: a header name or a number (0 = first; default: the first column whose cells hold lists)
- `separator`: what splits a cell's list, e.g. ";", "," or "|"
- `sheet`: for .xlsx, the sheet to read
- `keep`: true also adds a node for a value that never shares a row

Example: makeFromCooccurrence("papers.csv", "authors")

### `makeFromExcel(filename, sheet=None, nodes=None, directed=False, source=None, target=None, interaction=None, weight=None, header=True)`

Replace the graph with an Excel workbook read as makeFromCSV reads
tables: an edge sheet (Source, Target[, Type, Weight, Label, ...]), an
adjacency matrix or list; with a node sheet (Id[, Label, ...]) too
when the workbook has one. Other columns become fields.
makeFromCSV("data.xlsx") does the same.

**Arguments**

- `filename`: path of the .xlsx workbook
- `sheet`: the edge sheet, by name or number (0 = first)
- `nodes`: the node sheet's name, or another file (.xlsx or .csv) holding the node table
- `directed`: true makes edges without a Type column directed; false (the default) leaves them undirected
- `source`: column holding each edge's source, by header or number from 0, as in makeFromCSV
- `target`: column holding each edge's target
- `interaction`: column holding the type of interaction (stored in the edge field `interaction`)
- `weight`: column holding the edge weight
- `header`: false reads a sheet without a header row

Example: makeFromExcel("data.xlsx")

### `makeFromJSON(filename)`

Replace the graph with graphology JSON
(sigma.js 2 and later; what exportJSON writes) or the older sigma.js
JSON that Gephi's JSON Exporter makes: positions, sizes, colors,
labels, hidden elements, directed or undirected edges, weights, and
every other attribute as a field.

**Arguments**

- `filename`: path of the JSON file to read

Example: makeFromJSON("graph.json")

### `makeFromRDF(filename, format=None, types=True)`

Replace the graph with RDF data (Turtle, N-Triples or RDF/XML). Each resource becomes a node (labeled by rdfs:label,
foaf:name, skos:prefLabel or its local name; its IRI in `uri`), each
property linking two resources an edge (its name in `predicate`), and
each literal property a node field (numbers and booleans typed). For
SPARQL endpoints use makeFromSPARQL.

**Arguments**

- `filename`: path of the RDF file
- `format`: "turtle", "nt" or "xml" (default: from the extension or content)
- `types`: false keeps rdf:type as a `type` field instead of edges to class nodes

Example: makeFromRDF("data.ttl")

## States and morphing

### `analyzeStates(analysis, states=None)`

Runs an analysis in every saved state, counting only what each state
shows (shownOnly), and saves the fields it sets into that state: after
analyzeStates(pagerank), pagerank[2000] reads a node's score in 2000,
and plotTrajectory(v1, measure=pagerank) charts it across the states.
The graph goes back to how it was afterward.

**Arguments**

- `analysis`: a command or computed field (pagerank, betweenness, louvainClusters) or any function of no arguments (lambda: pagerank(damping=0.9))
- `states`: a state name or list of names (default: all saved states except slides)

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

### `layoutStates(states=None, stability=0.5, online=False, groups=None, seed=0, layout=None, weight=None, similarity=False)`

Lays out every saved state again so that a sequence reads well: the
states as a whole are laid out once, then each state on its own, pulled
toward that shared layout (Foresighted Layout with Tolerance, Diehl and
Goerg). Keeps the graph's scale; changes only the saved positions, so
morph(state) or stateGallery() shows them. Returns a row per state: its
nodes and how far they moved, on average, from the state before.

**Arguments**

- `states`: the state names, in order (default: all saved states)
- `stability`: 0..1: 1 puts a node in the same place in every state (only what changes moves: easy to follow, but each state is drawn less well); 0 lays each state out for itself (then turned to line up with the others); in between trades one for the other
- `online`: true lays out the states one after another instead, each starting where the one before left off and pulled toward it, the harder the longer a node has been there (a new node starts among its neighbors): for long sequences or ones still growing, and graphs too big to lay out all at once
- `groups`: a node field naming each node's group (best one from trackCommunities, e.g. community_track): each group gets one place for the whole sequence and pulls its members toward it, so a node that changes group visibly moves (not with online=true)
- `seed`: random seed, for a repeatable layout
- `layout`: a layout command (or its name, "kamadaKawai") run in each state on its own instead, starting from where the state before left each node; stability, online and groups don't apply
- `weight`: an edge field of lengths for the built-in layout (default: every edge one hop)
- `similarity`: true reads weight as closeness instead: length 1 / weight, so heavier ties pull nodes closer

### `loadState(state)`

Loads a state saved with saveState: restores which nodes and edges
exist and all their values.

**Arguments**

- `state`: the name of a saved state

### `morph(state, duration=1000, align=False, staged=True, path='straight', center=None, follow=True)`

Animates from the current display to a saved state.

**Arguments**

- `state`: the name of a saved state
- `duration`: how long the animation takes, in milliseconds
- `align`: true first turns (and if it helps, mirrors) and shifts the state's layout to sit as close as it can to the current one, so nodes don't travel only because a layout came out rotated (states laid out separately); the graph then ends up turned, not exactly as saved, so it's off by default and wrong where orientation means something (a map, axes)
- `staged`: true animates in steps: what goes fades out (in red), then the nodes move, then what comes fades in (in green); false does it all at once (timed by setNodeAppearAfter and the like)
- `path`: "straight" (straight lines) or "polar" (arcs around center): polar is easier to follow when a radial or circular layout turns or changes its center (recenter does this)
- `center`: for path="polar", the node the arcs go around, moving from where it is to where it goes (default: the middle of the graph)
- `follow`: true moves the view with the nodes to fit where they end up; false leaves the camera where it is

### `recenter(node, duration=1000)`

Lays the graph out as a radial tree around a node (radialLayout) and
animates there along arcs, so the move reads as the
tree turning about its center rather than everything flying across
(Yee, Fisher, Dhamija and Hearst, Animated exploration of dynamic
graphs with radial layout, 2001). The new center takes the old one's
place on screen, and the old center stays in the same direction from
it, so a series of recenter() calls walks through the graph
without losing your bearings.

**Arguments**

- `node`: the node to put at the center
- `duration`: how long the animation takes, in milliseconds

### `saveState(state)`

Saves the current graph (which nodes and edges exist, and all field
values) as a named state, for loadState, morph and field[name].

**Arguments**

- `state`: the state's name: a string or number (a field stands for its name); saving under an existing name replaces that state

### `scratch()`

with scratch(): runs the block, then puts the graph back as it was
(which nodes and edges exist, and every value): for trying things out,
such as removing nodes and measuring the result. Fields made inside the
block are removed too; print or keep in variables what you want to keep.

### `setEdgeAppearAfter(v)`

Sets the fraction of a morph by which edgeAppearAfter takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setEdgeDisappearBy(v)`

Sets the fraction of a morph by which edgeDisappearBy takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setNodeAppearAfter(v)`

Sets the fraction of a morph by which nodeAppearAfter takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `setNodeDisappearBy(v)`

Sets the fraction of a morph by which nodeDisappearBy takes effect.

**Arguments**

- `v`: a fraction from 0 to 1 (values outside are clamped)

### `shownOnly()`

with shownOnly(): ... runs the block as if hidden nodes and edges
weren't there, then puts them back. Analyses (pagerank(),
betweenness, louvainClusters(), graphStats() ...) normally count every
node and edge, shown or not; inside the block they count only what
is shown, as in a state made by makeSnapshots or revealUpTo. Results
stored in fields stay (hidden nodes get the field's default).
analyzeStates does this for every saved state.

### `sideBySide(right=None, left=None)`

Splits the display in two, a saved state beside the live graph (or
another state), each drawn as it was saved (positions, colors, sizes,
which nodes and edges exist). Pointing at a node or edge on one side
highlights the same one on the other; clicking one on the right selects
it in the live graph. Each side's menu switches it to another state.
The right side marks what differs from the left: nodes only on the
right get a green border, nodes only on the left show as faint red
ghosts.

**Arguments**

- `right`: the state shown on the right (default: the latest saved state); false closes the split
- `left`: the state shown on the left (default: the live graph)

Example: sideBySide("before"); sideBySide("a", "b")

## Ranges (existence intervals)

### `addRange(obj, spec)`

Attaches an existence range to nodes or edges, adding to any range
they already have.

**Arguments**

- `obj`: a node, an edge, or a set or list of them
- `spec`: the range: a string like "1,5-10,20" (time 1, the period 5..10 inclusive, and 20), a number, a (low, high) pair, or a list of these

### `getRange(obj)`

The range of a node or edge as a string, e.g. "1,5-10,20".

**Arguments**

- `obj`: the node or edge

### `plotSpells(of='edges', elements=None, start=None, end=None)`

A timeline of spells (ndtv's timeline): a row per edge or node
across time, with a bar for each spell, in the element's color.
Pointing at a bar highlights its element in the graph. Rows go in
order of first onset. An instant (a range lo-lo) is a dot.

**Arguments**

- `of`: "edges", "nodes" or "both" (nodes first)
- `elements`: just these nodes or edges (default: all with ranges)
- `start`: the window's start (default: the first onset)
- `end`: the window's end (default: the last terminus)

Example: plotSpells("both")

### `searchContained(spec)`

Nodes and edges whose range lies inside the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchContains(spec)`

Nodes and edges whose range contains the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchExact(spec)`

Nodes and edges whose range equals the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `searchOverlap(spec)`

Nodes and edges whose range overlaps the given range.

**Arguments**

- `spec`: the range to compare with: a string like "1,5-10,20", a number, a (low, high) pair, or a list of these

### `spellDurations(of='edges', counts=False, start=None, end=None, direction=None, show=True)`

How long ties or nodes are on, from their ranges read as spells
(tsna's edgeDuration, tiedDuration and vertexDuration). Spells are cut
to the window, so durations of spells that are censored (on at its
start or end) are lower bounds. Returns the values; for edges, ties
and nodes also stores them in a field (edge_duration, tied_duration,
node_duration; with counts, edge_spells, tied_spells, node_spells),
prints the mean and plots a histogram.

**Arguments**

- `of`: what to measure: "edges" (each edge's total time on), "spells" (each spell), "dyads" (each pair of nodes, adding up parallel edges), "ties" (each node's total time tied, over its edges) or "nodes" (each node's own ranges)
- `counts`: true counts spells instead of adding up their time
- `start`: the window's start (default: the first onset of any range)
- `end`: the window's end (default: the last terminus)
- `direction`: for "ties" with directed edges: "out" (the default), "in" or "both"
- `show`: false prints and plots nothing

Example: spellDurations("spells"); mean(edge_duration)

### `spellTable(of='edges', start=None, end=None)`

A row per spell, as networkDynamic's as.data.frame: onset,
terminus, the edge's two nodes (or the node), duration, and whether
the spell is censored, that is, reaches the start or end of the
window and may have begun earlier or gone on later. Spells are cut
to the window. A range lo-hi is the spell [lo, hi), lasting hi - lo.

**Arguments**

- `of`: "edges" or "nodes"
- `start`: the window's start (default: the first onset of any range)
- `end`: the window's end (default: the last terminus)

Example: spellTable() >> table

## Charts

### `exportChart(chart=None, filename='chart.png')`

Save a chart as an image. The same as the save button in the
chart's title bar.

**Arguments**

- `chart`: what a chart command returned (c = plotHistogram(degree)), a chart's title, or None for the newest chart
- `filename`: the file to write; its ending picks the format: .svg (vector, colors and fonts written in), .png (three times screen resolution), .pdf (vector) or .json (a Vega-Lite spec with the data in it, for the Vega editor or Altair)

Like exportPNG, the file is downloaded, or added to the zip after
startImages(), so a loop can save one per step:

```
startImages("charts.zip")
for f in [degree, pagerank, betweenness]:
    plotHistogram(f).save(f.name + ".svg")
stopImages()
```

### `liveCharts(on=True)`

Make every chart live, now and from now on: each is recomputed after
any command that changes the graph or the display. (The Live button on
a chart does it for one chart.)

**Arguments**

- `on`: false turns live charts off again

### `plotChord(field, weight=None, count=12)`

Chord diagram of the links between the groups of a node field: each
group an arc on a circle (its length the group's total links), each
ribbon the links between two groups (its width at each end the flow out
of that end; a ribbon back into the same arc is the links inside a
group). Directed edges count from source to target; undirected ones
both ways. Click an arc to select its nodes, a ribbon to select its
edges. With directed edges each ribbon fades from its main source to
its target, as the CHORDination study's experts preferred.

**Arguments**

- `field`: the node field whose values are the groups
- `weight`: an edge field to sum instead of counting edges
- `count`: the most groups shown; beyond it the smallest are merged into "(other)" (0 shows them all). Chord diagrams read best with about ten groups (Wang et al., CHORDination, 2024)

### `plotDistrib(field, sortField=None, log=False, horizontal=False)`

Each element's value of a field, in rank order. Dragging across bars
selects them; the range stays, drag it to move it, right-click it for
the menu, double-click it to clear it.

**Arguments**

- `field`: a numeric node or edge field
- `sortField`: another field to order the elements by (default: field)
- `log`: true draws the values on a log axis
- `horizontal`: true draws a row per element, largest at the top

### `plotFrequency(field, log=False, cumulative=False, fit=False, kmin=None, shift=0)`

Plot, for each value of a numeric field, the fraction of nodes (or
edges) with that value: the degree distribution p(k). Pointing at the
chart highlights the elements with that value.

**Arguments**

- `field`: a numeric node or edge field
- `log`: true draws both axes on log scales (a power law is then a straight line; zeros are left out)
- `cumulative`: true plots the fraction with that value or more (the complementary cumulative distribution, smoother for heavy tails)
- `fit`: true adds a power law fitted by maximum likelihood (fitPowerLaw) as a dashed line
- `kmin`: where the fitted power law starts (default: chosen as fitPowerLaw does)
- `shift`: fit a power law in k + shift rather than k

Example: plotFrequency(degree)

### `plotHistogram(field, bins=10, log=False, title=None, horizontal=False)`

Histogram of a numeric field's values in equal-width bins.

**Arguments**

- `field`: a numeric field, or a list of numbers (eigenvalues, delivery times)
- `bins`: how many bins
- `log`: true uses bins of equal width on a log scale (for heavy-tailed values such as degree; values <= 0 are left out) and a log count axis
- `title`: the chart's title (default: from the field)
- `horizontal`: true draws the bars across, one row per bin

Example: plotHistogram([...], 20, title="Eigenvalues")

### `plotLine(data, title='Chart', xlabel='x', ylabel='y', log=False, logX=None, logY=None, dots=False, xrange=None, yrange=None, dashed=None, highlight=None, palette=None, links=None)`

Draw a line chart. A chart with the same title replaces the last
one, so calling it in a loop updates it.

**Arguments**

- `data`: [(x, y), ...] pairs, or {"infected": pts1, "recovered": pts2} for one line per series
- `title`: the chart's title
- `xlabel`: the x axis label
- `ylabel`: the y axis label
- `log`: true makes both axes logarithmic (points <= 0 are left out)
- `logX`: true or false: whether the x axis is logarithmic (default: as log)
- `logY`: true or false: whether the y axis is logarithmic (default: as log)
- `dots`: true marks each point
- `xrange`: (lo, hi) fixes the x axis
- `yrange`: (lo, hi) fixes the y axis, e.g. (0.8, 1) for values near 1
- `dashed`: series names drawn dashed and without dots (for theory curves and fits), e.g. ["fit"]
- `highlight`: series names whose points are drawn large, so a single point stands out among simulated ones, e.g. ["this network"]
- `palette`: series colors: {"infected": red, "infected (theory)": red}, a list in series order, or a color scale's name ("Set2") whose colors are taken in turn
- `links`: {series name: elements} ties a line to nodes or edges: pointing at it highlights them, clicking selects them, and pointing at them in the graph thickens the line

### `plotScatter(x, y=None, log=False, logX=None, logY=None, ends=False, title=None, xlabel=None, ylabel=None, line=None, xrange=None, yrange=None, elements=None)`

Plot one dot per node (or edge) at (x, y), in its own color;
pointing at a dot highlights its element and clicking selects it.
Dragging a box around dots selects them; the box stays, drag it to
move it, right-click it for the menu, double-click it to clear it. A
chart with the same title replaces the last one.

**Arguments**

- `x`: a numeric field for the x axis; or data: [(x, y), ...] or {"name": points, ...}
- `y`: a numeric field for the y axis (not needed for data or with ends)
- `log`: true uses log scales on both axes (values <= 0 are left out)
- `logX`: true or false: whether the x axis is logarithmic (default: as log)
- `logY`: true or false: whether the y axis is logarithmic (default: as log)
- `ends`: true plots, for every edge, the value of the node field x at one end against the other (both ways round for undirected edges), which shows assortative mixing
- `title`: the chart's title (default: from the fields)
- `xlabel`: the x axis label (default: from the field)
- `ylabel`: the y axis label (default: from the field)
- `line`: a reference line, [(x0, y0), (x1, y1), ...], e.g. y = x
- `xrange`: (lo, hi) fixes the x axis
- `yrange`: (lo, hi) fixes the y axis
- `elements`: plot just these nodes or edges (default: all)

Example: plotScatter(degree, betweenness); plotScatter(age, ends=true)

### `plotSizes(field, horizontal=False)`

Bar chart of how many elements share each value of a field (largest
first).

**Arguments**

- `field`: a node or edge field
- `horizontal`: true draws a row per value, which leaves room for long names

### `plotSizesPie(field)`

Pie chart of how many elements share each value of a field.

**Arguments**

- `field`: a node or edge field

### `showDendrogram(merges=None, nodes=None, heights=None, cut=None, field=None, title=None, paint=False)`

Draw a hierarchy as a tree: by default the last one found
(walktrapClusters(), fastGreedyClusters(), hierarchicalClusters()...).
Pointing at a branch highlights its nodes; clicking selects them.

**Arguments**

- `merges`: a list of pairs in merge order, where 0..n-1 are the nodes (leaves) and merge i makes cluster n + i (igraph's and scipy's convention). Default: the last hierarchy
- `nodes`: the leaves, in order (default: every node)
- `heights`: each merge's height (default: its step)
- `cut`: k: color the k groups left in the chart when the last merges are undone
- `field`: with cut, also store each node's group (0 = largest) in this node field
- `title`: the chart's title
- `paint`: with cut, true also colors the nodes by their group

### `showMatrix(order=None, weight=None, nodes=None, title=None, numbers=False, rows=None, cols=None, matrix=None)`

Draw the adjacency matrix: a row and a column per node, and a dark
cell where an edge joins them. Rows run from the sending node to the
receiving one for directed edges. Parallel edges add up; an
undirected self-edge counts 2 on the diagonal (1 if directed), as in
the usual definition. Hovering a cell highlights its edge and two
nodes; clicking selects them. Up to 600 rows and columns.

**Arguments**

- `order`: a field to sort the rows and columns by (a community, a group, a degree), with lines between groups, so blocks and nested patterns show; or "rcm" (reverse Cuthill-McKee) or "seriation" (spectral, by the Fiedler vector), which gather ties near the diagonal so blocks show without a field; or "dendrogram", the leaf order of the last hierarchy (hierarchicalClusters, walktrapClusters, ...)
- `weight`: an edge field: darker cells for bigger values
- `nodes`: limit the matrix to these nodes (default: all)
- `title`: the chart's title
- `numbers`: true writes each cell's value, zeros included (for small matrices)
- `rows`: with cols, two sets of nodes for a rectangular matrix, e.g. the incidence matrix of a two-mode network
- `cols`: the column nodes, with rows
- `matrix`: a matrix of values for every pair, drawn instead of the edges (communication(...), readMatrix(...); m.show() does the same)

Example: showMatrix(rows=(kind == 'group'), cols=(kind == 'person'), numbers=true)

## Interface building (panels, widgets, timers, events)

### `Action(name, label=None)`

One of GUESS's own commands, for a menu or toolbar.

**Arguments**

- `name`: which command: "open", "save", "png", "svg", "sample", "share-link", "share-viewer", "table", "style", "filter", "variables", "help", "history", "search", "stop", "tour", "manual", "fit", the tools "tool:select", "tool:lens", "tool:path", "tool:heat", "tool:paint", "tool:cluster", "tools" (the whole tool strip, for a toolbar) or "source" (an app's code)
- `label`: the text shown (default: the command's own)

Example: Action("save")

### `after(seconds, fn, name=None)`

Calls fn() once after `seconds` seconds; returns a timer with .stop().

**Arguments**

- `seconds`: how long to wait
- `fn`: the function to call, with no arguments
- `name`: a name for the timer, as for every()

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

Calls fn() every `seconds` seconds; returns a timer with .stop().

**Arguments**

- `seconds`: the time between calls
- `fn`: the function to call, with no arguments
- `name`: a name for the timer: it replaces (stops) an earlier timer of that name, and stopTimers(name) or getTimer(name) find it

### `everyPaced(fn, steps=None, slow=0.9, fast=0.15, ramp=3, name=None)`

Calls fn() again and again, slow-fast-slow, so a process can be followed
on screen: `slow` seconds apart for the first `ramp` calls, speeding up
to `fast`, and slowing down again over the last `ramp` calls. Returns a
timer with .stop().

**Arguments**

- `fn`: the function to call, with no arguments; when steps isn't given it returns how many calls are left (an int), and returning False stops
- `steps`: how many calls, when that is known (default: as fn() says)
- `slow`: seconds between calls at the start and end (default 0.9)
- `fast`: seconds between calls in the middle (default 0.15)
- `ramp`: how many calls the speeding up and slowing down take (default 3)
- `name`: a name for the timer, as for every()

Example: everyPaced(step)

### `getTimer(name)`

The running timer started with this name (every, after, everyPaced), or
None if there is none or it has stopped.

**Arguments**

- `name`: the name the timer was started with

Example: getTimer("sim")

### `Group(*a, **k)`

Group(title, *widgets, collapsed=False): a titled box that can be folded.

### `Label(*a, **k)`

Label(text): a line of text in a panel; set .text to change it.
Label(lambda: f"{len(sel)} selected") is live: the function runs again
after every command and the label follows.

### `linkTo(element, text=None)`

Markdown for a small chip naming a node (or edge): in a Markdown panel,
pointing at the chip highlights the element in the graph and clicking
selects it. Good for listing a queue, a path or search results beside the
graph:

```
Markdown(lambda: "Queue: " + " ".join(linkTo(n) for n in queue))
```

**Arguments**

- `element`: the node or edge
- `text`: the text shown instead of its name (e.g. "v3 (d=2)")

### `Markdown(*a, **k)`

Markdown(text): a block of formatted text in a panel (headings, **bold**,
*italics*, `code`, lists and links). Set .text to change it; a function
makes it live, like Label.

### `Menu(title, *items)`

A menu for ui.menubar.

**Arguments**

- `title`: the menu's name in the menu bar

After the title come the items: MenuItem, Action, Separator (or "-").

### `MenuItem(*a, **k)`

MenuItem(label, run="code" or onClick=fn, shortcut=""): an item for
Menu(...) or a menu bar. run= runs Gython as a command (one undo step).

### `openURL(url)`

Opens a web page in a new browser tab.

**Arguments**

- `url`: the page's address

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

Stops timers started with every, after or everyPaced.

**Arguments**

- `name`: only the timer started with this name (default: all timers)

Example: stopTimers("sim")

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

Saves a session that opens as an app: with ?app=1 the console is hidden
and a script runs on load, e.g. to dock panels and set graphevents
handlers.

**Arguments**

- `filename`: the file to write (default app.guess)
- `script`: the code to run on load: Gython source, or the name of a .py file (default: none)

### `makeFromSession(filename)`

Loads a .guess session file, replacing the current graph.

**Arguments**

- `filename`: the .guess file to read

### `saveSession(filename='session.guess')`

Saves the graph, fields, states, hulls, legends and view to a .guess
file (downloaded by the browser). User variables are not saved.

**Arguments**

- `filename`: the file to write (default session.guess)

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

**Arguments**

- `query`: the SQL statement, as a string (SQLite dialect)

## Output formats: tables, summaries and counts in the console

### `formats()`

formats() lists the kinds of values, the format each is shown in, and
the formats there are (see setFormat, showAs and value >> format).

### `resetFormats()`

resetFormats() goes back to the default output for everything.

### `setFormat(target, format=None)`

Show every value of a kind in a format from now on.

**Arguments**

- `target`: the kind of value: node, edge, set, groups, values, fieldvalue, dict or other; or a command, for just its results: setFormat(louvainClusters, table)
- `format`: the format (see formats()), or a function that gets the value and returns what to show. None goes back to the default

Example: setFormat("groups", table); setFormat("set", summary)

### `showAs(value, format='list')`

Print a value in an output format, as value >> format does.

**Arguments**

- `value`: the value to show
- `format`: the format: list, folded, table, summary, count or plain (see formats()), by name or as the format itself

Example: showAs(louvainClusters(), table); showAs(sel, "summary")

## Colors

### `averageColor(c1, c2)`

The color halfway between two colors, as an "r,g,b,a" string.

**Arguments**

- `c1`: first color (a name, "r,g,b", "#rrggbb" and so on)
- `c2`: second color

### `distinctColors(count, seed=1)`

Clearly different colors (as "r,g,b" strings), the most different
first: the categorical palette colorize(field) uses.

**Arguments**

- `count`: how many colors
- `seed`: random seed for picking them (the same seed gives the same palette)

### `generateColors(*args, palette=None, count=None)`

Colors along a gradient, generateColors(start, end, count) or
generateColors(start, middle, end, count), or colors from a named
palette, generateColors("viridis", 8) (see palettes).

**Arguments**

- `palette`: name of a color palette (see palettes), instead of giving it first
- `count`: how many colors, instead of giving it last

Example: generateColors(palette="viridis", count=8)

### `randomColor(alpha=None)`

A random color as an "r,g,b" string.

**Arguments**

- `alpha`: opacity from 0 to 255, added as a fourth part "r,g,b,a" (default: none, an opaque "r,g,b")

## Color scales: ColorBrewer, viridis, turbo, Tableau and more

### `addPalette(name, colors, kind='categorical')`

Add a palette of your own, usable by name anywhere a palette is:
dept >> color(palette="100distinct"), colorize(dept, "100distinct").
A list also works directly:
dept >> color(palette=[red, blue, green]). Palettes you add last until the
page is reloaded (add them again then, or keep the line in a script).

**Arguments**

- `name`: the palette's name
- `colors`: a list of colors (names, "#hex" or "r,g,b")
- `kind`: "categorical" (each value takes the next color, the largest group first), "sequential" or "diverging" (colors spread over the sorted values)

Example: addPalette("100distinct", distinctColors(100))

### `palette(name)`

A palette by name: .colors() lists its colors, .at(0.3) is the color
30% of the way along, .colors(5) five colors from it, .reversed() runs
the other way. Anywhere a palette is taken, its name works too:
colorBy(degree, "viridis"), colorize(dept, "Set2"),
generateColors("RdBu", 7), GradientLegend("magma", 0, 10). Add "_r" to
a name to reverse it ("viridis_r"), and [lo:hi] to keep part of it
("plasma[0.25:0.75]", the same as palette("plasma").trim(0.25, 0.75)).

**Arguments**

- `name`: the palette's name; palettes() lists them all

Example: palette("viridis")

### `palettes(kind=None)`

List the built-in palettes with a preview of each: sequential
(Blues, viridis, magma, turbo, …), diverging (RdBu, Spectral, …),
cyclical (rainbow, sinebow) and categorical (Set2, tableau10, …).
From ColorBrewer, d3 and Vega.

**Arguments**

- `kind`: list only one kind: "sequential", "diverging", "cyclical" or "categorical" (default: all)

Example: palettes("diverging")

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
layoutStates(layout=kkLayout)
layoutStates(weight=calls, similarity=true)
stateGallery()
```

**States from timestamps**

```python
makeSnapshots(year, step=1)
layoutStates()
stateGallery()
```

**States from ranges (spells)**

```python
makeSnapshots(step=1)
makeSnapshots(step=5, window=5, rule='all')
```

**How long ties last (spells)**

```python
spellDurations('spells')
spellDurations('ties')
spellTable() >> table
plotSpells('both')
```

**Any measure over time**

```python
makeSnapshots(step=1)
statsOverTime(states=true, measures=[transitivity, 'edges + mutual'])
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

**Relational events: relevent's terms, timing, diagnostics**

```python
fit = relationalEvents(day, stats=["CovInt(icr)", "PSAB-BA", "PSAB-BY", "RRecSnd", "NTDegRec"])
relationalEvents(day, stats=["intercept", "CovSnd(female)"], ordinal=False)
relationalEvents(day, nodes="all")
fit["ranks"]; fit["match"]; fit["bic"]
pShiftCount(day)
```

**Simulate relational events (in-silico experiments)**

```python
sim = simulateEvents(fit, seed=1)
simulateEvents(fit, coef={"PSAB-BA": 0})
simulateEvents(fit, prefix=firstHalf, until=50)
simulateEvents(["PSAB-BA", "RRecSnd"], coef=[2, 1], events=100)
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

**Same people, same places in another graph**

```python
copyLayout('friends')
copyColors('friends')
```

**Dyad census and sna's reciprocity (grecip)**

```python
dyadCensus()
reciprocity('dyadic')
reciprocity('edgewise.lrr')
```

**Factions and crowds (UCINET, Moody)**

```python
factions(4)
crowds()
compareClusters(crowd, faction)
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

**Key players (reach, fragment, closeness, intercentrality)**

```python
keyPlayers(5, goal='fragment')
keyPlayers(3, goal='intercentrality')
```

**Network formation: pairwise stability**

```python
pairwiseStability(delta=0.6, cost=0.1)
pairwiseStability(steps=200)
```

**Network formation: one-sided links (Nash networks)**

```python
oneSidedLinks(steps=0)
oneSidedLinks('one-way', cost=0.5, steps=500)
```

**Myerson value: fair shares of the network**

```python
myersonValue()
colorize(myerson)
```

**Local public goods: who invests, who free-rides**

```python
publicGoodsEquilibrium()
publicGoodsEquilibrium('dynamics', delta=0.5)
```

**Diffusion centrality**

```python
diffusionCentrality()
diffusionCentrality(p=0.2, T=3)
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
temporalReach(v1, time, end='1d', maxWait='6h')
temporalPath(v1, v2, time, kind='fastest')
temporalCentrality(time)
```

**Paths over spells (tsna)**

```python
temporalReach(v1, stepTime=1)
temporalReach(v1, backward=true)
plotTransmission()
temporalCentrality()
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

**Time-series psychological networks (graphicalVAR, mlVAR)**

```python
makeFromTimeSeries('diary.csv', day='day', beep='beep')
makeFromTimeSeries('esm.csv', id='id', day='day', beep='beep', method='mlVAR')
use('contemporaneous')
```

**Meeting strangers and friends of friends (hybrid growth)**

```python
makeHybridGrowth(2000, m=4, randomShare=0.3)
fitHybridGrowth()
```

**Decentralised search (greedy routing)**

```python
makeKleinbergRandom(30, 2)
greedyRoute()
greedyRoute(nd0, nd899).color = red
```

**Financial contagion (cascades of defaults)**

```python
financialContagion('egj', value=gdp, shock={greece: 303}, integration=0.33, threshold=0.93)
financialContagion('eisenberg-noe', value=cash, shock=[bank1])
financialContagion('debtrank', value=equity, shock=[bank1])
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

**A yes/no outcome from node measures (logistic)**

```python
nodeRegression(fought, [female, grade, degree], logistic=true)
```

**Does a node follow its neighbours? (network autocorrelation model)**

```python
networkRegression(seniority, [age])
networkRegression(seniority, [age], model='error')
networkRegression(seniority, [age], model='both', errors='clubs')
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

**ERGM: homophily per group, a pairwise covariate**

```python
ergm('edges + mutual + nodematch(grade, diff=true) + edgecov(clubs)')
```

**ERGM: degrees, shared partners, triads, two-mode**

```python
ergm('edges + gwesp(0.5, type="OSP") + idegree([0, 1]) + nodemix(dept)')
ergm('edges + b1factor(kind) + gwb2degree(0.5)', bipartite=kind)
```

**ERGM: constraints, offsets, missing ties**

```python
ergm('edges + gwesp(0.5)', constraints='degrees')
ergm('offset(edges) + triangle', offsetCoef=[-1.5])
ergm('edges + nodematch(dept)', missing=unobserved)
```

**ERGM: estimate the gwesp decay, check the MCMC**

```python
f = ergm('edges + gwesp(fixed=false)', init='CD', verbose=true)
ergmDiagnostics(f)
```

**ERGM for counts (valued ties)**

```python
f = ergm('sum + nonzero + nodematch(club) + transitiveweights', response='weight', reference='Poisson')
ergmGOF(f)
```

**ERGM formulas as code: keep, change, count**

```python
m = model(edges + nodematch(dept))
f = ergm(m + gwesp(0.5))
ergm(f.model - gwesp(0.5) + triangle)
ergmStats(edges + triangle + kstar(2))
```

**ERGM operators: filters, subgraphs, interactions**

```python
ergmStats(F(edges, absdiff(grade) < 1) + S(edges + mutual, group == 'Turks'))
ergm(edges + mutual + Symmetrize(absdiff(grade), 'strong') + nodefactor(grade):nodefactor(sex))
```

**Model ties forming and lasting (TERGM)**

```python
f = tergm(Form(edges + nodematch(dept)) + Persist(edges), states=['t1', 't2', 't3'])
ergmGOF(f)
```

**Simulate a TERGM forward**

```python
simulateTERGM(f, steps=100, monitor=edges + mutual)
simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=100, ranges=true)
spellDurations('spells')
```

**Run an ERGM in continuous time (ergmgp)**

```python
simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100, checkpoints=10, ranges=true)
simulateEGP(Form(edges + nodematch(x)) + Persist(edges), coef=[-3, 1, 2], time=50)
simulateEGP(fit, duration=10, time=120, runs=25, save=false)
egpHazard(edges + esp(0), coef=[-1.5, 0.3]) >> table
```

**Fit a TERGM to one network (EGMME)**

```python
f = tergm(Form(edges + gwesp(0.5)) + Persist(offset(edges)), estimate='EGMME', targets=edges + gwesp(0.5), offsetCoef=[2.2])
simulateTERGM(f, steps=100, monitor=edges)
```

**Your own ERGM term (ergm.userterms)**

```python
registerTerm('mindegree', lambda A, k: (A.sum(1) >= k).sum())
ergm(edges + mindegree(2))
```

**ERGM GOF plot (statnet's plot(gof))**

```python
ergmGOF(f, chart=true)
```

**ERGM: transitive ties, mixing cells, degree by group**

```python
ergm('edges + mutual + transitiveties + cyclicalties')
ergmStats('mm(grade, levels2=true) + degree([0, 1], by=sex) + absdiff(age, pow=2)')
ergm('edges + nodefactor(race, levels=-LARGEST)')
```

**Draw many networks from an ERGM**

```python
simulateERGM(f, count=100)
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

**Read SAS transport files (.xpt)**

```python
makeFromFile('edges.xpt')
makeFromCSV('nodes.xpt', id='row')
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
startMovie(10, 'run.gif')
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

