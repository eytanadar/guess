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
session, the history, your settings) and starts again with the sample graph;
`freshStart(execute=true)` does the same from the console.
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
- **Help → Help and examples** (or **F1**) opens a panel with four tabs. *Commands* is a searchable list of every
  command and a set of worked examples; click an example to put it in the
  console. *Gestures* explains, with pictures, everything the mouse does.
  *Cookbooks* and *Manual* open those books beside the graph.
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

A cell whose first line is `%md` is a note: the rest of it shows in the log as
formatted text (Markdown: `#` headings, `**bold**`, `*italics*`, `` `code` ``,
lists), and nothing runs. Click the text to edit it. In a saved history the
note becomes `#` comment lines, so the script still runs.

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
Undo keeps a copy of a graph you replaced by loading another, so after
loading a large graph over a large one the console offers `freeMemory()`.
It forgets the undo history and the table-row previews; the graph, saved
states and your variables stay. In the browser the page itself shrinks only
when it's reloaded.

A cell that stops with an error is undone by itself: nothing it did before
the error is kept, not even its variables, the panels and charts it opened or the
click handlers it set. Its code goes back into the code cell with the
error's line marked, ready to fix and run again. After your next command
the failure stays in the log, greyed and marked ✕ with its code and
error, but it is not part of the session: `history()`, `saveHistory()`,
the notebook and the report leave it out, so a replay never meets it.
Its *Delete* button removes it from the log. A command you
stop yourself (the Stop button, or `setTimeLimit`) keeps what it did.

GUESS also has analysis commands that simplify common tasks. First, let's
put things back: `g.nodes.visible = true`, `g.edges.color = dandelion` and
`g.nodes.color = cornflowerblue` (the defaults). Now type `density()`. This
calculates the density of the graph, the share of all pairs of nodes that
are linked (0.0076).

Other commands do more interesting things. `dept >> color` gives each
department its own color, chosen to be as different from each other as
possible. `freq >> color(blue, red)` colors the edges along a range from
blue to red by their frequency. `dept >/> color` resets it: the colors go back
to the default and the field's legends go (`freq >/> width`, `dept >/> hull` and
`dept >/> bundle` likewise).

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
than a plain scatter), with a *lay it out* link (`drlLayout()`) after the
"loaded" line. Random-graph generators that don't place their nodes
(`makeSimpleRandom`, `makeErdosRenyiRandom`, ...) get the same. The other
generators (`makeRMat`, `makeLFR`, `makePriceModel`, ...) run `frLayout()` up
to 3,000 nodes and `randomLayout(smooth=3)` above that, in scripts too. This happens
only for commands run in the console: scripts and explainers get the nodes
where the file or generator left them.

Compressed files open too: a `.gz`, `.bz2`, `.xz` or `.zst` file is unpacked and the
file inside opened as usual (`makeFromFile("net.graphml.gz")`; the readers
themselves unpack them too: `makeFromGraphML("net.graphml.gz")`). A `.zip`
holding one graph file opens it; one holding several asks which, and in the
console you name it: `makeFromFile("data.zip", "edges.csv")`. 7-Zip (`.7z`)
and Unix `.Z` files aren't read: unpack those first.

Node names from files are made to work as console variables: spaces and
punctuation become `_` (`Richard Alba` is the node `Richard_Alba`, its label
keeps the text, and `getNodeByName("Richard Alba")` still finds it); repeats
get `_2`. GDF files keep their names as written. Readers of formats with node
fields take `id=` to name the nodes by one of them (`makeFromGML("f.gml",
id="label")`). Netzschleuder's layout (`_pos`, from graph-tool) places the
nodes when the file has no other positions, and an attribute called `width`
or `height` (a pokemon's height) is kept as data in `width_` or `height_`
rather than sizing the nodes.

| extension | format | command |
|---|---|---|
| `.gdf` | GUESS data file (section 4.2) | `makeFromGDF("f.gdf")` |
| `.gexf` | Gephi | `makeFromGEXF("f.gexf")` |
| `.gephi` | Gephi project (the graph, its columns, colors, sizes, positions and time intervals; not the appearance or layout settings) | `makeFromGephi("f.gephi")` |
| `.graphml`, `.xml` | GraphML (a node attribute `name` names the nodes, repeats made unique as `Woman_2`; the GraphML id is kept in `graphml_id`) | `makeFromGraphML("f.graphml")` |
| `.gml` | GML (networkx, igraph, yEd, Cytoscape; a node attribute `name` names the nodes) | `makeFromGML("f.gml")` |
| `.gt` | graph-tool (as Netzschleuder offers its networks, `.gt.zst`; pickled Python values aren't read) | `makeFromGT("f.gt.zst")` |
| `.dot`, `.gv` | Graphviz DOT | `makeFromDOT("f.dot")` |
| `.json` | graphology / sigma.js JSON (sigma.js 2+, and the older sigma JSON that Gephi exports), or Cytoscape.js JSON: GUESS tells them apart | `makeFromJSON("f.json")` |
| `.mmd`, `.mermaid` | Mermaid flowchart (laid out in layers in its own direction; subgraphs become a `cluster` field and labeled hulls) | `makeFromMermaid("f.mmd")` |
| `.net`, `.paj` | Pajek network or project (a project's partitions, vectors, permutations and clusters become fields) | `makeFromPajek("f.net")` |
| `.clu`, `.vec`, `.per`, `.cls` | Pajek partition, vector, permutation, cluster: fields for the current graph | `readPartition("f.clu")` |
| `.vna` | NetDraw (UCINET) | `makeFromVNA("f.vna")` |
| `.tlp` | Tulip | `makeFromTLP("f.tlp")` |
| `.dl` | UCINET DL | `makeFromDL("f.dl")` |
| `.lgl` | Large Graph Layout: `# node`, then its neighbours (and weights) | `makeFromLGL("f.lgl")` |
| `.dimacs` | DIMACS flow or edge problems (`p`, `a`/`e`, `n` lines; capacities and the source and target become fields) | `makeFromDIMACS("f.dimacs")` |
| (any) | GraphDB, the binary graph-matching benchmark format | `makeFromGraphDB("f.A00")` |
| `.csv`, `.tsv` | edge table, node table, adjacency matrix or list (as Gephi reads them) | `makeFromCSV("edges.csv", "nodes.csv")` |
| `.txt`, `.edges`, `.adjlist` | an edge list split by spaces or tabs (`a b`, `a b weight` or networkx's `a b {}` per line, `#` comments, a `#Source Target Weight` header; SNAP, networkx) or an adjacency list (networkx's `.adjlist`), or any of the above | `makeFromFile("edges.txt")`, `makeFromEdgeList`, `makeFromAdjList` |
| `.xpt` | SAS transport file (version 5): read as a table, edges or node fields | `makeFromCSV("nodes.xpt", id="row")` |
| `.rda`, `.RData`, `.rds` | R's saved data: an igraph object, a statnet network (networkDynamic's spells as ranges, its time-varying attributes as timed fields), a list of networks (side by side, named in the node field `network`) or a square matrix; a data frame comes back as a table (`edges=true`: an edge list) | `makeFromRData("f.rda", "net")` |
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
- **GraphML** keeps typed attributes (`<key>`) with their defaults. A node
  attribute `name` (igraph's vertex names) names the nodes when every node
  has one (otherwise the nodes keep the file's ids and `name` becomes the
  field `name_`); a repeated name gets a suffix (`Woman`, `Woman_2`, with a
  note) and the label keeps the plain name. In a file igraph wrote, `NA` is a
  missing value rather than a category of its own, and text keeps its
  leading spaces.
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
  Tables written by R's `write.csv` read as you'd expect: a two-column
  header such as `"V1","V2"` or `from,to` is an edge table (not an
  adjacency list), a node table without an `Id` column takes its first
  column as the node names, and `NA` is a missing value. An adjacency
  matrix that isn't symmetric loads directed (`directed=false` says
  otherwise); its `NA` cells are no tie, and a node whose row is all `NA`
  (someone who didn't answer the survey) gets `respondent = false`, ready
  for `imputeTies()`. `makeFromMatrix` reads such files the same way. A
  table split by spaces (R's `write.table`, pandas' `sep=" "`) reads as a
  table when every line has the same number of columns; when the columns
  are split by something else GUESS doesn't guess, say so:
  `makeFromCSV("words.txt", source="Meaning", target="Word", delimiter=" ")`.
- **R's own files** (`.rda`, `.RData`, `.rds`) open without R:
  `makeFromRData("f.rda", "net")` reads an igraph object (vertex names as
  node names, the other vertex and edge attributes as fields) as well as
  statnet's networks. A square matrix is an adjacency matrix, directed
  unless it is symmetric; `directed=false` reads an asymmetric 0/1 matrix as
  undirected (a tie when either cell is nonzero, igraph's `mode="max"`), and
  `directed=true` keeps a symmetric one directed. A data frame comes back as
  a table; `edges=true` reads it as an edge list instead, its first two
  columns named from/to, V1/V2, ego/alter, ... (or Source and Target).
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
`header=false` for a table without one: its columns are `col0`, `col1`, ...,
numbered as `source=` numbers them, and a node table given with `nodes=` is
read without a header too, its names in `col0` unless `id=` says otherwise). The interaction type goes in the
edge field `interaction`. A table with an empty top-left cell, names down
the side and other names across the top and numbers inside is a two-mode
incidence matrix (people by the groups they belong to, as Paul Revere's): an
edge for each nonzero cell, with the node field `kind` = `"row"` or
`"column"`, ready for `project(kind, "row")`. The rows come first, so they
are the first mode (statnet's b1) in `twoModeStats(kind)` and
`ergm(..., bipartite=kind)`.

**Plain edge and adjacency lists** (the `.edges` and `.adjlist` files
networkx writes, SNAP's text files) open with `makeFromFile` or
`makeFromCSV`, which tell an edge list from an adjacency list by the
lines. To say which, read them as networkx's `read_edgelist` and
`read_adjlist` do: `makeFromEdgeList(file)` reads a source and a target per
line, then a weight or networkx's data dict (`{}`, `{'weight': 2}`: its keys
become edge fields); `makeFromAdjList(file)` reads a node and its
neighbours per line. Both take `directed=`, `comments=` (`"#"`; a comment
runs to the end of its line) and `delimiter=` (spaces or tabs by default;
a file with no spaces or tabs between names is split by commas). Both also
take the edges themselves, as networkx's `from_edgelist` and
`from_dict_of_lists` do: `makeFromEdgeList([(0, 1), (1, 2)])`,
`makeFromAdjList({0: [1, 2], 1: [2]})`.
`makeFromFile` takes `directed=` too, for the readers that do. GUESS keeps
every line's edge: a file that lists each undirected edge twice (`a b` and
`b a`) gives two edges where networkx's `Graph` keeps one, and the load
says how many lines repeat a pair. `simplify("last", loops=false)` then
merges them as networkx does, keeping the last line's weight and fields.

```{.python .norun}
makeFromEdgeList("email-Enron.edges.gz", directed=true)
makeFromEdgeList("pairs.txt", comments="%", delimiter=";")
makeFromAdjList("friends.adjlist")
makeFromFile("celegansneural.edges", directed=true)
makeFromExcel("network.xlsx", sheet="edges", nodes="people")
makeFromCooccurrence("papers.csv", "authors", ";")
makeFromRDF("foaf.ttl")
makeFromCSV("edges.csv", "nodes.csv")    # from R: write.csv(as_edgelist(g)), write.csv(vertex attributes)
makeFromRData("nets.rda", "lazega")      # an igraph object saved with save()
makeFromRData("adj.rda", directed=false) # an asymmetric matrix, read as undirected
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
neo4jLogin("http://localhost:7474", "neo4j")            # asks for the password once
makeFromCypher("MATCH (a)-[r]->(b) RETURN a, r, b LIMIT 500")
makeFromMathGenealogy(18231)                            # Gauss's advisors, from mathgenealogy.org
makeFromGraphQL("{ ... }", "https://graphql.anilist.co")    # any GraphQL service
makeFromGraphQLSchema("https://graphql.anilist.co")         # what that service offers
```

Most of these are also on *File → Open from the web*: *Open a URL…* and
*Bluesky ego network…* ask for the address or handle, *Mathematics Genealogy
Project…* for a person's id, and the others (Wikipedia,
OpenAlex, STRING, PDB, GloBI, Neo4j, GraphQL, a live stream) put the command in the
code cell for you to edit and run.

`neo4jLogin(url, user)` asks for the password in a dialog, so scripts carry
none; run it in a cell of its own first. The password stays in the window's
memory until it closes, and a password written in code (`password="…"`, or
`makeFromCypher`'s fourth argument) is blanked out in the console, history,
logs, autosave and saved sessions. `makeFromCypher` uses Neo4j 5's Query
API (Aura has only that) and falls back to the older `tx/commit` API.
Nodes keep all their labels in `kind` (`Person:Actor`), their Neo4j id in
`neo4j_id`, and properties that clash with GUESS's own fields get a `_`
(`name_`). `merge=true` adds to the current graph instead of replacing it. A
query returning only values, such as `RETURN n.name AS name, n.score AS
score`, adds fields to the current nodes, matching the first column (or
`key=`) against the node field of that name (`name` matches `name_`).
`writeToNeo4j([pagerank, louvain])` writes node fields back as properties of
the nodes they came from (by `neo4j_id`, or `key=` a property), in batches of
1,000; nothing else in the database changes.

`makeFromMathGenealogy(ids)` opens academic family trees from the
Mathematics Genealogy Project, fetched through David Alber's Geneagrapher
server (the project's own site can't be read from a web page). Give a
person's MGP id (the number in their mathgenealogy.org address) or a list
of ids; `advisors=true` (the default) follows their advisors back,
`descendants=true` their students forward, which can mean thousands of
people. An edge runs from each advisor to each student, and the tree is
laid out in layers with the oldest at the top. Nodes are named by MGP id,
labelled with the person's name, and carry `mgp_id`, `institution`, `year`
(of the degree; empty when unknown) and `start` (true for the ids you
asked for). In the browser the answer arrives after the cell ends, with
progress in the status line, so run it in a cell of its own; the tree is
also saved as `mgp-<id>.json`. That file, or one saved by the
`geneagrapher -f json` command-line tool, opens again without the network.
A large request can come back truncated, which GUESS reports.

```python
makeFromMathGenealogy("gauss-genealogy.json")
(start == true).color = red
```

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

**statnet's example data.** `loadStatnetData("faux.mesa.high")` does what R's
`data(faux.mesa.high)` does: it downloads the dataset from the statnet package's
GitHub repository, checks it against a fixed version, and opens it with
`makeFromRData`. The file is kept for later visits (in the browser with your
uploads, which *File → Files…* lists; elsewhere in `~/.guess/statnet`), so only
the first load uses the network; `refresh=true` downloads it again. The names are
R's: `flomarriage`, `samplike`, `windsurfers`, `Goeyvaerts`, `newcomb` and others
(completion lists them; `package="ergm.rank"` picks that package's `newcomb`). A
list of networks, such as Goeyvaerts' 318 households, opens side by side, each
node's network named in the field `network` for `ergm(..., networks=network)`;
a data frame such as `cohab_PopWts` comes back as a table. GUESS ships none of
these files: they belong to their packages (GPL) and the studies they come from,
which the command names so you can cite them.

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
addEdge("bo", "cy")              # a name with no node yet adds the node
addPath(["cy", "di", "ed"])      # cy-di, di-ed
addCycle(["x", "y", "z"])        # x-y, y-z, z-x
Node.score = 0.0                 # a new node field (Edge.kind = "" for edges)
ann.score = 4.5
```

`addNode` makes a node and a variable with its name (when the name is a
valid Python name: `alice.bsky.social` isn't, so reach it as
`g.nodes["alice.bsky.social"]`). `addEdge` (or `addUndirectedEdge`) and
`addDirectedEdge` connect two nodes, adding any named node that isn't there
yet, as networkx's `add_edge` does. `addPath(nodes)` and `addCycle(nodes)`
link a list of nodes in order (`directed=true` points each edge on).
Keyword arguments set fields. `Node.score = 0.0` makes a number field whose
default is 0.0 (`0` an integer field, `""` text, `false` true/false), as
does `addNodeField("score", DOUBLE, 0.0)`. Assigning to one node or edge
also makes a field (`ann.score = 3`: an integer field, empty for the other
nodes), unless the name is close to a field there already: `ann.scroe = 1`
is an error that suggests `score`. `"ann" in g.nodes` asks whether a node
has that name.

Classic networks from the literature load with `makeSample(name)`:
`karate` (Zachary's karate club, with each member's `club`), `lesmis` (Les
Misérables co-appearances), `florentine`, `davis` (Southern Women, two-mode),
`petersen`, `kite`, `tutte`, `dodecahedron` and `caveman`. `makeSample()`
lists them.

There are also random graph generators: `makeSimpleRandom(nodes, edges)`,
`makeErdosRenyiRandom(n, p)` (`directed=true` draws each ordered pair on
its own), `makeBarabasiAlbert(n, m)`,
`makeBarabasiAlbertRandom(start, add, steps)`,
`makeKleinbergRandom(side, exponent)`, `makeLattice1DRandom(n, toroidal)`,
`makeLattice2DRandom(side, toroidal)`, `makeEppsteinRandom(n, e, r)`,
`makeSimpleDirectedRandom(n, e)`, `makeWattsStrogatz(n, k, p)` (small world),
`makeBarabasiAlbertAging(n, m, aging)` (preferential attachment that fades
with a node's age), `makeGeometricRandom(n, radius)` and
`makePowerlawCluster(n, m, p)`, and `makeDuplicationDivergence(n, p)` (a
random node is copied, the copy keeping each link with chance p; networkx's
`duplication_divergence_graph`). Three fixed shapes go with them:
`makeComplete(n)` (every pair linked, R's `make_full_graph`), `makeStar(n)`
(node `nd0` in the middle, `make_star`) and `makeLattice(dims)`, a lattice
of any number of dimensions (`makeLattice([5, 5, 5])` is a cube of 125
nodes; `circular=true` joins each row's ends, R's `make_lattice`;
`neighbors=8` adds the diagonals of a grid). Each one
replaces the current graph; in a loop, end the line with `;`
(`makeSimpleRandom(100, 200);`) to skip the "generated" note each time.

`makeBarabasiAlbert(n, m)` is the textbook Barabási–Albert model, as *A
First Course in Network Science* builds it: a clique of m + 1 nodes, then
each new node links to m different nodes chosen in proportion to their
degree, so the graph is connected (BA(100, 3): 294 edges, clustering about
0.16). networkx's `barabasi_albert_graph` starts from a star instead, m(m −
1)/2 fewer edges. `makeBarabasiAlbertRandom(start, add, steps)` is the
original GUESS generator: it starts from `start` isolated nodes and attaches
in proportion to degree + 1, as igraph's `sample_pa` does;
`makeBarabasiAlbertRandom(1, 5, 249)` gives R's `sample_pa(250, m=5,
directed=FALSE)` with its 1,235 edges. A note for readers coming from R:
`makeWattsStrogatz`'s `p` is the chance that an edge is rewired, while
igraph's `sample_smallworld` gives each end of an edge that chance, so it
moves nearly twice as many edges; `endpoints=true` does it igraph's way (`k`
must then be even, `k/2` being R's `nei`).

```python
makeComplete(6)
makeStar(10)
makeWattsStrogatz(100, 4, 0.05, endpoints=true)   # sample_smallworld(1, 100, 2, 0.05)
makeLattice([4, 4, 4])                   # 64 nodes, each linked along three axes
makeLattice([10, 10], neighbors=8)       # diagonals too; fields grid_row and grid_col
makeFromGDF("sample.gdf")
```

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

Sets combine with `&` (intersection), `|` (union) and `~` (complement), and
with `.difference(...)`. With code ligatures on, the editor draws them as
∩, ∪ and ¬ (the text stays as typed). `and`, `or` and `not` do the same on
sets, a chained comparison is the
intersection of its parts, and `in` asks for any of several values:

```python
(dept == 'dept1') & (totaldegree > 3)
(dept == 'dept1') and (totaldegree > 3)  # the same
(dept == 'dept1') | (dept == 'dept2')
dept in ('dept1', 'dept2')               # the same
3 < totaldegree <= 6                     # (totaldegree > 3) & (totaldegree <= 6)
not (dept == 'dept1')                    # every other node
~(dept == 'dept1')                       # the same
g.nodes.difference(dept == 'dept1')      # the same
```

| typed | shown as | meaning |
|---|---|---|
| `a & b` | a ∩ b | in both |
| `a \| b` | a ∪ b | in either |
| `~a` | ¬a | every other node (or edge) |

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

`.set(...)` sets several fields at once on a node, an edge or a set, the same
way, and gives back what it was called on, so it can end the line that makes
it: `(dept == 'dept3').set(color=orange, size=20)`,
`(v1 +> v2).set(freq=30, color=red)`.

**Edges between sets.** The edge operators work between nodes and between sets
of nodes:

| expression | shown as | gives |
|---|---|---|
| `a -> b` | a → b | edges directed from a to b |
| `a <- b` | a ← b | edges directed from b to a |
| `a <-> b`, `a - b` | a ↔ b, a – b | edges between a and b (undirected, or either direction) |
| `a ? b` | a ? b | any edges between a and b |

So `v1 ? g.nodes` is every edge touching v1, and
`(dept == 'dept1') - (dept == 'dept3')` is every edge between the two
departments.

Put a set of edges in the middle of the operator to keep only the edges
between a and b that are also in that set:

```python
(dept == 'dept1') -(freq > 100)- (dept == 'dept6')     # same as ((dept == 'dept1') - (dept == 'dept6')) & (freq > 100)
(dept == 'dept1') -(freq > 100)-> (dept == 'dept6')    # directed from dept1 to dept6
(dept == 'dept1') <-(freq > 100)- (dept == 'dept6')    # directed from dept6 to dept1
(dept == 'dept1') -(freq > 100)? (dept == 'dept6')     # any direction
```

Between two nodes joined by one such edge it gives that edge. The middle can
be any set of edges. An edge set on its own next to an edge operator, as in
`v22 - (freq > 100)`, is an error.

**Adding and removing edges with operators.** Put a `+` or a `/` in the arrow
to add or remove edges:

| expression | shown as | does |
|---|---|---|
| `a +> b`, `a <+ b` | a ⥅ b, a ⥆ b | adds a directed edge from a to b (from b to a) |
| `a <+> b` | a ⥆⥅ b | adds an undirected edge |
| `a /> b`, `a </ b`, `a </> b` | a ↛ b, a ↚ b, a ↮ b | removes what `a -> b`, `a <- b`, `a <-> b` find |

Between sets they add an edge for every pair (no self-loops) and say how many,
and they give the new or removed edges, so you can set a field at once or put
removed edges back with `add(...)`:

```python
(v1 +> v2).freq = 30
new = (dept == 'dept1') <+> (dept == 'dept3')
gone = v1 </> v2
add(gone)
```

Each add makes a new edge, even when one is there already (as `addEdge`
does). A whole command is one undo step. `x <+ 1` is still a comparison
(`x < +1`), and hovering one of these operators in the console never runs it.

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
is the set of edges joining two nodes (names or nodes; usually one edge;
`removeEdge("a", "b")` or `removeEdge(edgeBetween("a", "b"))` removes them), and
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
  - Paths follow directed edges forward; `direction="both"` lets them run
    against the arrows.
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
| `elkLayout()` | the Eclipse Layout Kernel (ELK), loaded in the background like Graphviz: `"layered"` (the default; edges routed), `"mrtree"`, `"radial"`, `"stress"`, `"force"`, `"box"`, `"rectpacking"`, …; `direction=`, `spacing=`, and any ELK option through `options={...}`; over 300 nodes `"stress"`, `"force"` and `"radial"` run GUESS's sparse stress, `forceAtlasGLayout()` and `twopiLayout()` instead (ELK's take minutes there) |
| `colaLayout()` | Cola (WebCola, Dwyer et al.): stress layout with constraints; no overlapping nodes, `flow="y"` for downward edges, `alignment=` and `gapInequalities=`; stops after 4 s by default (`maxSimulationTime=None` to run to convergence) |
| `ciseLayout(clusters)` | CiSE (Dogrusoz et al.): each cluster on its own circle, ordered to cut crossings, circles placed by a spring embedder; `clusters` is a field (`ciseLayout(louvain_class)`) or groups (`ciseLayout(groupBy(dept))`) |
| `springLayout()`, `weightedSpringLayout(min, max)`, `isomLayout()`, `physicsLayout()` | other force and self-organizing layouts |
| `mdsLayout()` | multidimensional scaling of the graph distances |
| `spectralLayout()` | eigenvectors of the normalized Laplacian (Pajek's EigenValues layout): no randomness; each component laid out on its own, then packed |
| `sugiyamaLayout()`, `dagLayout()` | layered drawing for hierarchies |
| `treeLayout(root)` | a tree (`horizontal=true` for left to right) |
| `radialLayout(v1)` | rings around a node by distance |
| `focusLayout(v1)` | rings around a node by distance, arranged by stress so every edge reads, not just a tree; `group=` keeps each group in its own sector; `rings=true` draws the rings (graphlayouts) |
| `centralityLayout(field)` | the higher a node's value (degree, pagerank, …), the nearer the center, angles arranged by stress; `group=` as above (graphlayouts) |
| `constrainedStressLayout(x=field)` | one axis fixed by a field, stress on the other (`y=` for upwards) (graphlayouts) |
| `backboneLayout(keep=0.2)` | lays out only the most embedded edges, so hidden groups in a hairball come apart; marks them in the edge field `backbone` (graphlayouts) |
| `ricciLayout(iterations=10)` | Ricci flow (Ni et al. 2019): bridges between groups stretch and edges inside them shrink, then stress lays out the lengths; the final lengths go in the edge field `ricciflow` (average 1). Up to a few thousand edges |
| `circleLayout()` | a circle; `circleLayout(dept)` makes one circle per group |
| `hiveLayout(axis, position)` | a hive plot (below) |
| `scatterLayout(x, y)` | a scatter plot of two fields |
| `randomLayout()`, `randomLayout(smooth=3)` | random positions; smooth= then pulls each node toward its neighbors a few times (quick, much shorter edges) |
| `drlLayout()`, `lglLayout()`, `umapLayout()` | for large graphs (igraph, section 7.9): DrL (tens of thousands of nodes, clusters well apart), LGL (grown from a root), UMAP (tight islands) |
| `openOrdLayout(edgeCut=0.8)` | OpenOrd, DrL's successor, compiled into GUESS: two to three times faster than `drlLayout()` on 40,000 nodes, with a sixth of the memory. `edgeCut=` from 0 to 1 sets how far apart clusters pull; `multilevel=true` merges clusters, lays out the smaller graph, then spreads them back out. Pieces of the graph are packed side by side |
| `forceAtlasGLayout()` | ForceAtlas for GUESS: ForceAtlas2's forces, compiled, on a multilevel scheme (merge neighbours down to a few hundred nodes, lay that out from a pivot-MDS sketch, spread back out). Tens of thousands of nodes in seconds, with evener spacing and fewer crossings than `forceAtlas2Layout()`; a last pass pushes overlapping nodes apart (`preventOverlap=false` skips it). `linLog=true` for tighter, further-apart clusters; `stress=1` evens out edge lengths a little more. Takes ForceAtlas2's `dissuadeHubs=`, `edgeWeightInfluence=` and `gravitySources=`, and `continuous=true` keeps it running between cells. Pieces of the graph are packed side by side |
| `dhLayout()` | Davidson–Harel: even spacing, few crossings; small graphs. `dhLayout(warm=true)` only fine-tunes the current positions, about three times faster (e.g. after `forceAtlasGLayout()`) |
| `dotLayout(rankdir="TB", clusters=None)` | Graphviz dot: layers with few crossings, long edges routed around nodes; `clusters=dept` keeps groups together |
| `neatoLayout()` | Graphviz neato (stress majorization): distances on screen follow distances in the graph; over 1000 nodes GUESS's own sparse stress (pivots plus sampled pairs) runs instead, in seconds on 10,000 nodes |
| `circoLayout()` | each biconnected part on its own circle, ordered to cut crossings, the circles hung off each other where they share a node (like Graphviz's circo, but GUESS's own: no Graphviz needed, thousands of nodes in seconds; `graphvizLayout("circo")` runs Graphviz's). `leafRows=2` staggers a hub's leaves over two rows, for tighter fans; `root=` picks the middle circle; `oneBlock=true` puts every node on one circle |
| `twopiLayout(root)` | rings by distance from a root, each subtree in its own wedge (like Graphviz's twopi, but GUESS's own: each ring only as big as its nodes need, so rings stay circles without overlaps). `ranksep=` sets the gap between rings in inches, or ring by ring as a list (`[1, 2, 0.5]`); edges with weight 0 are left out of the rings; `root=` can list one node per piece. `graphvizLayout("twopi")` runs Graphviz's |
| `sfdpLayout()`, `fdpLayout(clusters=)`, `osageLayout(field)` | other Graphviz engines: multilevel force (large graphs), force with cluster boxes, packed groups; their overlap="prism" (fdp's default too) is GUESS's own PRISM pass |
| `graphvizLayout(engine, **attrs)` | any Graphviz engine with any graph attributes, e.g. `graphvizLayout("neato", mode="sgd")` |
| `bipartiteLayout(field)` | a two-mode network in two rows |
| `multipartiteLayout(field)` | one column per value of a field, each ordered to reduce crossings (`vertical=true` for rows) |
| `concentricLayout(field)` | rings by a field's value, the highest in the center |
| `dualCircleLayout(count)` | the `count` busiest nodes on an inner circle, the rest outside, near the hubs they link to |
| `orderedLayout(field)` | one axis fixed by a field (a year, a step), ForceAtlas2 on the other |
| `circlePackLayout(field, …)` | nodes packed into nested, labeled circles by one or more fields |
| `groupInABoxLayout(field, ...)` | a squarified-treemap box per value, its area by the group's size, groups with many ties side by side; each group laid out inside its labeled box (`inner="stress"`, `"circle"` or `"keep"`); more fields nest boxes, e.g. `groupInABoxLayout(*louvainLevels())` (Group-in-a-Box) |
| `isometricLayout(field)` | the current layout stacked into tilted layers by a field (the layer is stored in `zlayer`) |
| `multilevelLayout(field, mode)` | a multilevel network as stacked planes, each laid out by stress: `"separate"` (each level by its own ties), `"all"` (one joint layout), `"fix1"`/`"fix2"` (one level by its ties, the others over their neighbours) (graphlayouts) |
| `hairballLayout()` | the Hairball Buster plot: nodes by degree rank, with a tick under each neighbor |
| `motifLayout()` | structure-aware: rings for cycles, stars for hubs with leaves, grids for nodes with the same neighbors (below) |
| `binPackLayout()` | packs the connected components side by side |
| `prismLayout()` | separate overlapping nodes while keeping the layout's shape (GUESS's own PRISM, no Graphviz needed; the other methods run Graphviz's); works after any layout |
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
type `morph(kkLayout)`) to animate back to it, fitted to the view.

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
family: `forceAtlasGLayout` (spring), `forceAtlas2Layout(linLog=true)` (energy),
`kkLayout` (stress), `lglLayout` (multilevel) and `motifLayout` (structure
first). Above 2,000 nodes it tries layouts made for large graphs instead:
`forceAtlasGLayout`, `frLayout`, `openOrdLayout` and
`openOrdLayout(multilevel=true)`, plus `forceAtlas2Layout(linLog=true)` up to
20,000 nodes. *Layout → Choose the best layout…* offers the rest, grouped by family,
and Analyze and File have the same kind of dialog for `bestClusters`, `bestBackbone`,
`bestModel`, `bestLinks`, `bestEmbedding`, `bestSummary` and `bestAttack` (View has
one for `bestBundling`). Edges count as straight lines between node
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
morph(kkLayout)                                 # look at another candidate
```

The search is one undo step, and the layouts don't animate while it runs.
Numbers alone can mislead, so look at the drawings too: each candidate is
kept as a state named after it, and `morph(kkLayout)` or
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
by the display itself, as `bestLayout(gallery=true)` does. When the states
keep most nodes in place (a network growing), the frames share one scale;
when they don't (different layouts), each frame fits its own drawing.

The gallery is also the state browser (*View → Panels → Saved states*):
each frame has *Load*, *Rename…* and *Delete*, and the gallery follows the
states as they are saved, renamed, deleted or undone.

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
groupInABoxLayout(dept)                # a box per department, sized by its headcount
gemLayout()
isometricLayout(dept)                  # the layout as stacked, tilted planes
multilevelLayout(dept, "fix1")         # the first department laid out, the rest over it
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
focusLayout(v1, rings=true)            # ... with a circle at each distance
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
louvainClusters(weight=freq)       # communities with freq as each edge's strength
modularity(louvain_class, weight=freq)   # Q with the same weights
edgeBetweennessClusters(5)         # Girvan-Newman: 5 communities, in edgebetweenness_class
edgeBetweennessClusters()          # Girvan-Newman's split of highest modularity
splits = edgeBetweennessClusters(levels=true)   # every split, 2 communities up
modularity(splits[0])              # Q of a list of groups
isPartition(splits[0])             # true: every node in exactly one group
weakComponentClusters()            # connected components, in weakcomponent_class
biComponentClusters()              # biconnected components, in bicomponent_class
groupsOfSize(dept, 40)             # groups with at least 40 members
```

`modularity` takes a node field or a list of groups of nodes (or names)
that holds every node once (`isPartition` checks). Community commands and
`modularity` count every edge as 1 unless `weight=` names an edge field
of tie strengths, even when the graph has a field called `weight` (as
networkx's plain measures do); the printed note says which, e.g.
`modularity 0.4198 (unweighted): 4 communities` or `(weighted by
weight)`. Like other notes it is hidden by a closing `;`, and in a loop
it prints three times. Give the same `weight=` to `modularity` to score a weighted
partition. `edgeBetweennessClusters()` with no count
removes every edge once and keeps the split of highest modularity;
`levels=true` returns every split instead, for one run of Girvan–Newman
rather than one per count; with `weight=` its betweenness takes 1/weight
as each edge's length, so strong ties are cut last. It runs on igraph
when igraph is loaded (a 600-node graph in seconds; networkx, used
otherwise, takes minutes); with `weight=` the two can cut different edges
where path lengths tie only up to rounding (0.1 + 0.2 against 0.3):
igraph counts those paths as equally short, networkx doesn't. In a directed network `modularity(field,
directed=true)` gives Leicht and Newman's directed modularity, and
`louvainClusters(directed=true)` optimizes it.

Every command that splits the nodes into groups works the same way: it
stores each node's group in a field named `<method>_class` (0 is the
largest group), returns the groups, and takes `name=` to use another field.

Fitting a model instead of optimizing modularity: `sbmClusters(count)` finds
the `count` groups of a stochastic block model that make the edges most
probable.
It is degree-corrected by default; `degreeCorrected=false` gives the plain
model, which tends to put the hubs in a group of their own.
`sbmClusters()` with no count (or `count=None`) chooses the number of groups as well, by minimum
description length (Peixoto's microcanonical model, 2017): the fit plus the
cost of describing the model, so each extra group must pay for itself. It
searches as graph-tool's `minimize_blockmodel_dl` does (Peixoto 2014): from
every node alone it merges groups and moves nodes, halving the number of
groups while that shortens the description, then homes in on the best
number. It prints the description length of each number it tried, in nats,
the number graph-tool's `state.entropy()` gives for the same partition, so
plain and degree-corrected fits compare (lower is better); `restarts=`
says how many searches to run (5; about 7 seconds each on the 1,222 political
blogs). Expect few groups in
small networks: on the karate club the degree-corrected model finds no
evidence for more than one (222.89, as graph-tool).
The result carries the fitted model: `.dl` (its description length), `.loglik`, `.sizes` (each group's share
of the nodes) and `.pi` (the density of ties within and between groups,
largest group first, the form `makeBlockModel` takes). The plain model is
R's blockmodels Bernoulli model, and its `.loglik` is the same number; it
finishes with variational EM (Daudin, Picard and Robin 2008), which also
gives each node's chance of belonging to each group in `.memberships`, the
largest of them in the node field `sbm_class_p`, and the integrated
classification likelihood in `.icl`, computed as blockmodels does (higher
is better when comparing numbers of groups).

Two more steps of Peixoto's Bayesian approach:

```python
makeSample("lesmis")
r = sbmHierarchy()          # groups, groups of groups, ... up to one group
r.levels                    # the number of groups at each level, finest first
colorize(sbm_level1)
makeSample("karate")
r = sbmPosterior(sweeps=500)
r.B                         # the share of sampled partitions with each number of groups
sbmScore(club)              # a given partition's description length and likelihoods
cugTest("transitivity", models="dcsbm", field=sbm_class, samples=50)
makeFromGDF("sample.gdf")
```

`sbmHierarchy()` fits the nested block model (Peixoto 2014): each level is
a block model of the groups below it, so describing many small groups costs
less than in a flat fit, and it finds structure at several scales. Each
node's group at level l goes in `sbm_level<l>`; `.dl` is the whole
hierarchy's description length (graph-tool's `NestedBlockState.entropy()`)
and `.dls` each level's share. On the 1,222 political blogs graph-tool
finds [25, 4, 1] groups and 51,095 nats; GUESS finds 25 to 35 groups at the
bottom and 51,105 to 51,135 nats, in about 25 seconds (`restarts=` tries
more fits and keeps the shortest).
`sbmPosterior()` samples partitions in proportion to exp(-description
length) instead of keeping the best one, by moving one node at a time and
merging and splitting whole groups. It stores each node's most frequent
group in `sbm_class` and that group's share of the samples in
`sbm_class_p`, and returns each node's group probabilities in `.marginals`,
the share of samples with each number of groups in `.B`, and the mean-field
entropy of the marginals in `.entropy`. On the karate club half to two
thirds of the samples have one group and most of the rest two (graph-tool's
chain: 60% one group). `predictLinks(method="sbm")`
scores every unlinked pair by how little adding it would lengthen the
degree-corrected model's description, averaged over sampled partitions;
`evaluateLinks(method="sbm")` tests it.
`sbmScore(field)` scores a partition you give, without fitting: its
description length (`.dl`, graph-tool's `BlockState(g, b=...).entropy()`),
the profile log-likelihood (which always rises with more groups) and the
plain model's log marginal likelihood with a uniform prior on each block
density (which, like the description length, charges for extra groups).
For a posterior predictive check, `cugTest(measure, models="dcsbm",
field=sbm_class)` draws replicate networks from the fitted block model,
each pair of groups keeping its number of edges and each node its degree
(`"sbm"` keeps only the edge counts), and says how often a replicate's
statistic is at least the observed one.
Not yet: overlapping, layered (multilayer) and weighted block models.

`nonBacktrackingClusters()` is spectral clustering with the
non-backtracking matrix (Krzakala et al. 2013). Unlike the adjacency or
Laplacian spectra it keeps working in sparse networks, and the number of its
eigenvalues outside the bulk says how many groups there are (`nb_class`).
`blockModelClusters(count)` groups structurally equivalent nodes (the same
ties) into positions, in `blockmodel_class`. `corePeriphery()` splits a
network into a dense core and a periphery (field `core`); `method=` picks
netUtils' versions, which ignore core-periphery pairs and score only a
complete core against an empty periphery: `"degree"` and `"eigenvector"`
(R's rk1_dc, rk1_ec: the best cut of the nodes by that centrality) and
`"search"` (the better of those, then single-node flips; in place of the
genetic algorithm). `rankNodes()`
puts the nodes of a directed network on a ladder so that edges mostly point
down (SpringRank; field `rank`). Both return their field, with the extra
results as attributes (`.fit`, `.agreement`).
`makeLFR(n, mu=)` makes benchmark networks with planted communities (field
`community`) to test the methods on. Hierarchical methods draw their tree
with `showDendrogram()`; `cut=` colors that many groups and `field=`
stores them:

```python
sbmClusters(2).loglik                     # field sbm_class; the groups' log-likelihood
sbmClusters(2).dl                         # description length (nats); compare with degreeCorrected=false
b = sbmClusters(3, degreeCorrected=false)
b.pi                                      # tie densities within and between the groups
b.icl                                     # compare with sbmClusters(2, degreeCorrected=false).icl
corePeriphery().fit
corePeriphery(method="search").size       # netUtils' pattern: core complete, periphery empty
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
wins only when combining beats every single method. `gallery=true` opens a
picture of each method's clusters side by side, best first: the nodes in
that method's cluster colors and each cluster outlined by its convex hull
(`gallery="ellipses"` draws ellipses two standard deviations out instead);
click one to color the graph by it.

```python
makeLFR(250, mu=0.3)
bestClusters(truth=community)             # which method recovers the planted groups?
bestClusters(truth=community, consensus=true)   # ... and does combining them do better?
bestClusters(gallery=true)                # each method's clusters, outlined, side by side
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
| `"overlap"` | the share of nodes in the same group once the groups are paired up to agree the most (graph-tool's `partition_overlap`), 0 to 1 | you want "how many nodes it got right" against a planted partition |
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
| `kmeansClusters(fields, k)` | k-means on numeric node fields (coordinates, embedding vectors, counts), best of 10 starts (`kmeans_class`) |
| `mcodeClusters()` | MCODE's dense complexes (Bader & Hogue), best first (`mcode_class`, `mcode_score`) |
| `nonBacktrackingClusters()` | spectral communities that hold up in sparse networks; counts the groups itself (`nb_class`) |
| `kCentersClusters(k)` | k clusters around central nodes: each node joins the center whose personalized PageRank ranks it highest, and centers move until they settle (scikit-network's KCenters; `kcenter_class`) |

```python
chineseWhispersClusters()
cw_class >> color
dbscanClusters((degree, pagerank), minPts=5)       # clusters in two fields, not positions
kmeansClusters([x, y], 4)                           # four compact groups of positions
```

`clusterQuality(kmeans_class, [x, y])` scores a partition of such a table:
the mean silhouette (-1 to 1, Rousseeuw) and the Calinski-Harabasz index
(higher is better), to choose the number of groups. It also takes a node
matrix of distances, such as `structuralDistance()` (section on roles).
`fieldCorrelations([indegree, outdegree, betweenness])` prints and returns
the Pearson correlations between node fields, every pair (R's `cor()` on a
table of measures).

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
the same arrow that shows a value as a table (`louvainClusters() >> table`).
With code ligatures on, the editor draws `>>` as ↦ (`dept ↦ color`), and
`>/>`, which undoes a channel (`dept >/> color`), as ⇸:

```python
dept >> color                           # a distinct color per department
dept >> color(adjacent=true)            # ... groups tied by many edges get the most different colors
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
sizes grow with them, and legends list them low to high. A value on a cut
point goes in the bin above it; `right=true` puts it in the bin below, as
R's `cut` does, and `labels=` names the bins.

```python
degree.bin(5) >> color(legend=true)               # 5 bins with about as many nodes each
degree.bin(5, "jenks") >> color(palette="Blues")  # natural breaks
degree.bin([3, 10]) >> size(5, 25)                # your own cut points: 0–2, 3–9, 10 and up
degree.bin([3, 10], right=true, labels=["few", "some", "many"])   # 0–3, 4–10, 11 and up, named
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
colorize(dept, adjacent=true)           # ... groups tied by many edges get the most different colors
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
The first ten colors are Tableau 10, a palette chosen by hand so its
colors are easy to tell apart; past ten, more are picked to differ as
much as possible from those and from each other.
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
pieNeighbors(dept)                  # a pie of the neighbors' departments (also Groups → Neighbors as pies)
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
`bundleEdges(method="path")` is edge-path bundling (Wallinger et al. 2022):
from the longest edge down, each edge is drawn along the shortest path
between its ends through other edges, if that path is less than
`distortion=` (2) times as long, so a bundle never suggests a tie that
isn't there. `bestBundling()` tries all three and keeps the one that saves
the most ink (the grid cells the edges pass through, against straight
edges) while lengthening the edges least; undo goes back.
`bestBundling(gallery=true)` also opens a picture of each method's bundles,
best first; click one to bundle with it.

```python
bundleEdges()                       # MINGLE
bundleEdges(method="fdeb", strength=0.7)
bundleEdges(method="path")          # along paths of other edges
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
| `indegree`, `outdegree`, `totaldegree` (`degree`) | degree; a self-loop adds 2 to `degree` (1 to `indegree` and 1 to `outdegree`), as in networkx, so the degrees add up to twice the edges |
| `degrank` | degree as a fraction of the total degree |
| `strength` | weighted degree (sum of edge weights; a self-loop's weight counts twice) |
| `instrength`, `outstrength` | weights of the edges arriving at / leaving a node (undirected edges count both ways) |
| `wbetweenness`, `wcloseness` | betweenness and closeness where an edge's length is 1/weight, so strong ties are short (passing and communication networks); weight 0 or less is no tie, parallel edges add up |
| `stress` | how many shortest paths between other nodes pass through a node (Shimbel) |
| `subgraph_centrality` | Estrada's subgraph centrality: closed walks through a node, short ones counting more |
| `laplacian_centrality` | Laplacian centrality (Qi et al. 2012): the share of the Laplacian energy lost when the node is removed (weighted) |
| `pagerank` | PageRank |
| `hub`, `authority` (`hits`) | HITS scores, adding up to 1; self-loops are left out, as for `pagerank` and `eigenvector` (R's `hub_score` scales the largest to 1 and counts loops) |
| `eigenvector` | eigenvector centrality |
| `wpagerank`, `whub`, `wauthority`, `weigenvector` | the same reading the edge field `weight` (`pagerank`, `hub`, `authority` and `eigenvector` ignore it, as networkx's do by default) |
| `betweenness` | betweenness centrality (also an edge field) |
| `rwbetweenness` | random-walk (current-flow) betweenness |
| `closeness`, `harmonic` | closeness and harmonic centrality (direction ignored) |
| `incloseness`, `outcloseness` | directed closeness on igraph's scale (`closeness(mode="in"/"out", normalized=TRUE)`): the nodes that reach it, or that it reaches, over their total distance; 0 when none (`gilSchmidt(mode="in")` stores the mean of 1/distance from the others, and with `normalize=false` the in-harmonic closeness) |
| `eccentricity` | the greatest distance to another node |
| `clustering`, `triangles` | local clustering coefficient, triangle count |
| `coreness` | k-core number |
| `component`, `strongcomponent` | which (strongly) connected component |
| `constraint`, `effsize` | Burt's structural holes: low constraint and a large effective size mark brokers |
| `generation` | the step in a directed hierarchy (0 = nothing points to it) |
| `katz` | Katz centrality: walks of every length, the longer ones counting less |
| `domain_prestige`, `proximity_prestige`, `rank_prestige` | prestige in directed networks: the share that can reach a node, also rewarding short distances, and being pointed at by prestigious nodes |
| `bridging_coef`, `bridging` | Hwang's bridging coefficient, and betweenness × bridging coefficient (bridging centrality) |
| `wclustering` | clustering weighted by edge weights (Onnela's, networkx's `clustering(weight=)`) |
| `bclustering` | Barrat's weighted clustering: the triangles at a node weighted by the mean weight of its two edges in them, over strength × (degree − 1) |
| `knn` | the average degree of a node's neighbors |

Edge fields computed the same way: `betweenness`, `wbetweenness` (edge
betweenness with length 1/weight, raw counts like `betweenness`; R's
`edge_betweenness(g)` reads the weight as a length instead, so compare it with
`edge_betweenness(g, weights=1/E(g)$weight)`; `edgeBetweenness(weight=weight)`
reads the weight as a length, as R does, and `directed=true` follows direction;
`normalized=true` divides by the number of node pairs, as networkx's
`edge_betweenness_centrality` does), and two kinds of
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

`betweenness` holds raw counts, as R's `betweenness()` does. networkx
normalizes by default (divides by the (n − 1)(n − 2)/2 pairs of other
nodes): `approxBetweenness(None, normalized=true)` stores that exact value
in `approx_betweenness`.

These fields follow the graph: after you add or remove nodes or edges (or
change edge weights), each is recalculated the next time it's read, once,
however many edits came before. If you assign to one yourself
(`v1.pagerank = 0`) it keeps your values until `recompute(pagerank)`.

Whole-graph measures are commands: `density()` (linked ordered pairs over
n(n−1) when edges are directed), `diameter()`,
`averagePathLength()`, `averageClustering()`, `transitivity()`,
`assortativity()` (do hubs link to hubs?), `reciprocity()` (directed edges;
also sna's measures, `reciprocity("dyadic")` and others), `dyadCensus()`
(mutual, asymmetric and null pairs; `dyadCensus(by=dept)` per pair of
departments, as netUtils' dyad_census_attr),
`triadCensus()` (the 16 directed triad types, counted with Batagelj and
Mrvar's 2001 algorithm: about a second for 100,000 nodes;
`triadCensus(method="networkx")` counts with networkx instead, as a check;
`triadCensus(panel=true)` draws the 16 types in a gallery, and clicking one
selects its nodes; `trials=20` adds each type's z-score against random graphs
that keep every node's degrees, or with `null="man"` the numbers of mutual and
one-way pairs, or with `null="gnp"` only the density, G(n, p), whose edge
count varies, so its spread is wider; in a graph with no directed edges it counts just the four
undirected types: empty, one edge, open triad and triangle;
`triadCensus(by=dept)` splits each type by its nodes' departments, as
netUtils' triad_census_attr: `T021D-211` is an out-star from a node of the
second value to two of the first; `triadTest()` gives each type's exact
expected count, standard deviation and z-score under U|MAN, with no
simulation, and `triadTest({"030T": 1, "300": 1, "030C": -1})` Wasserman and
Faust's tau for a model's weights; `triadPositions()` counts, for every
node, the triads that put it in each of the 36 positions of the 16 types
(Burt's triad census: `triadpos1` .. `triadpos36`)),
and `graphStats()` for a summary. `distance(v1, v2)` is the distance between two nodes on the screen.

Path lengths ignore direction and count hops unless told otherwise.
`diameter()` and `averagePathLength()` (R's `diameter` and
`mean_distance`) take `directed=true` to follow edge direction, as R does by
default, and `weight=` to read an edge field as each edge's length.
On graphs too big for every pair, `averagePathLength(samples=300)`
estimates it from the paths out of 300 random nodes (`seed=` picks them);
`approx=true` estimates it from every node with HyperANF (Boldi, Rosa and
Vigna), a small counter per node: about 1% off, a few seconds at 100,000
nodes. `effectiveDiameter()` and `hopPlot()` take `approx=true` too.
`hasPath(a, b)` asks whether any path joins two nodes.
`distances(a, b)` is the length of a shortest path between two nodes (None
when there is none), `distances(a)` stores the lengths from `a` to everyone
in the node field `geodesic`, and `distances()` gives every pair as a
matrix (`m.at(a, b)`), as R's `distances(g, v=, to=)`. Like every measure,
these count hidden nodes and edges too: after `showTime(...)`, run them
inside `with shownOnly():` (section 11) to measure only what's on screen.
`averageClustering(directed=true)` is Fagiolo's directed clustering, which
counts every directed triangle a node is in. `radius(directed=true)` follows
direction too, from `outEccentricity()`, which stores each node's most hops
out to a node it can reach (networkx's eccentricity of a directed graph; the
`eccentricity` field ignores direction). `transitivity(error=true)` and
`assortativity(field, error=true)` return (value, standard error), the error
from a jackknife as graph-tool's `global_clustering` and `assortativity`
give it.

Connectivity: `isConnected()` asks whether every node can reach every other
ignoring direction; `isConnected(mode="strong")` follows it.
`nodeConnectivity()` and `edgeConnectivity()` are the fewest nodes or edges
whose removal breaks the graph apart (R's `vertex_connectivity` and
`edge_connectivity`; 0 for a graph already in pieces).
`nodeConnectivity(v1, v9)` is the most paths from one node to another that
share no node but the ends (R's `vertex_disjoint_paths`; `maxFlow` counts
edge-disjoint paths).
`degreeDistribution()` gives the share of nodes with each degree as a list,
p[0], p[1], ... (`cumulative=true` for the share with at least k; the
numbers `plotFrequency(degree)` draws). `degreeDistribution(bins=15)` bins
the degrees in 15 log-spaced bins from 1 to the largest degree + 1 and
returns `{"bins": ..., "mids": ..., "density": ...}` (edges, midpoints
to plot against, densities), as numpy's `histogram(..., density=True)`
gives them; `linear=true` spaces the bins evenly from 0 instead. `degreeHeterogeneity()` is
⟨k²⟩/⟨k⟩²: 1 when every node has the same degree, large with hubs.
`neighborMean(field)` stores each
node's mean of a field over its neighbors in `neighbor_<field>`; `knn` is
`neighborMean(degree)`.

The spectrum: `spectrum()` returns the eigenvalues of the Laplacian,
smallest first (`"adjacency"` and `"normalized"` are the other matrices).
It has as many zeros as the graph has pieces, and the next one, the
algebraic connectivity, says how hard the graph is to cut in two.
`spectrum(weight=weight, vectors=true)` uses an edge field as the weights
and returns the eigenvectors too. `spectralBisection()` makes that cut: the
eigenvector of the algebraic connectivity (the Fiedler vector) goes in the
node field `fiedler`, and its signs split the nodes into two sides. On the
karate club, the weighted cut puts every member on the side they went to
when the club split:

```python
makeSample("karate")
averagePathLength()                       # 2.41 hops
averagePathLength(samples=10)             # an estimate from 10 nodes
averagePathLength(approx=true)            # HyperANF: about 2.4
hasPath(n0, n33)                          # true
degreeHeterogeneity()                     # 1.69
diameter(weight=weight)                   # weights read as lengths
edgeConnectivity()                        # 1: member n11 hangs on a single tie
distances(n0, n33)                        # 2
distances(n0) >> color                    # hops from n0, in the field geodesic
degreeDistribution()[:5]
degreeDistribution(bins=5)["density"]     # log-binned, as densities
transitivity(error=true)                  # (0.2557, 0.0631): value and jackknife error
left, right = spectralBisection(weight)   # the Fiedler vector's signs, in fiedler
roc(fiedler, club == "Officer", k=10);    # AUC 1: the cut is the split
makeFromGDF("sample.gdf")
```

`spectrum` knows more matrices: `"randomwalk"` (P = D⁻¹A, largest
first), `"lazy"` ((I + P)/2: one minus its second value is the spectral
gap, which sets how fast a random walk forgets where it started) and
`"bethe"` (the Bethe Hessian, whose negative values count the communities
of a sparse network). `spectrum(k=5)` returns only the first five: past
500 nodes a Lanczos solver finds them without the whole matrix, so a
20,000-node graph takes seconds. `laplacianMatrix(...)` returns any of
these matrices as a matrix object (`.values`, `.nodes`), and
`nonBacktrackingMatrix()` the non-backtracking matrix with its directed
edges. `spectralClusters(k)` clusters by the normalized Laplacian's
eigenvectors and k-means; `betheHessianClusters()` also counts the groups.
`conductance(nodes)` scores a set by the edges leaving it,
`inverseParticipationRatio(vector)` says how concentrated an eigenvector
is, and `mixingCurve(node)` follows a lazy walk from a node towards the
stationary distribution:

```python
makeSample("karate")
spectrum("lazy", k=2)                     # [1, 0.933]: the gap is 0.067
spectralClusters(2)                       # in spectral_class
betheHessianClusters()                    # the number of negative eigenvalues sets k
conductance(club == "Officer")            # 0.147: few edges leave the faction
vals, vecs = spectrum("adjacency", vectors=true)
inverseParticipationRatio(vecs[0])        # 0.073; 1/34 = 0.029 if spread evenly
mixingCurve(n0, steps=20)[-1]             # distance from stationary after 20 steps
B, pairs = nonBacktrackingMatrix()        # 156 x 156: two rows per edge
makeFromGDF("sample.gdf")
```

`roc(score, labels)` measures how well any score separates two kinds of
thing: the ROC curve and its area, the AUC (the chance that a positive
scores above a negative; ties count half, 0.5 is chance). The labels are a
field, a set of nodes or edges, or a list of 0s and 1s; `plot=true` draws the
curve, and the result holds `auc`, `averagePrecision` (the area under the
precision-recall curve, as scikit-learn's `average_precision_score`), `fpr`,
`tpr` and `thresholds`. `k=10` (or `k=[5, 10, 20]`) adds `precision`: the
share of positives among the k top scores, with ties at the k-th score
counted as broken at random.

A few more commands measure and store:

```python
weightedBridging()                 # wbridging: bridging with heavy edges as short ones
cliques(4)                         # every maximal clique of 4 or more
mds(3)                             # mds1, mds2, mds3: coordinates from graph distances
mds(matrix=structuralDistance())   # or from any distances (R's cmdscale)
pca([degree, betweenness, closeness], scale=true)   # pc1, pc2: principal components
showOnly(kBrace(2))                # edges whose ends share 2+ neighbors, after pruning
showAll()
```

`pca()` also takes a table of your own: rows of numbers, or a dict of rows
by name (say a `triadCensus(show=false)` per network, each divided by its
total), and returns the singular values (`d`), shares, loadings and scores;
`center=false` decomposes the table as it is, as R's `svd()`.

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
the same total weight; other fields the observed range). `normalize="igraph"`
or `"sna"` gives those packages' numbers where they differ: igraph's
`centr_degree` counts a self loop per node and `centr_eigen` scales the
vector to max 1; sna's eigenvector centralization divides by (n-2)/sqrt(2).
`reachCentrality(k)`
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
centralization(eigenvector, normalize="igraph")   # R's centr_eigen()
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
(counts and shares per value, Blau heterogeneity, IQV, Shannon diversity
-sum p ln p, the share like ego and ego's E-I index), or for a numeric field the alters' mean and the mean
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
subgraph(giantComponent())                # keep only the giant component, in a new tab
showOnly(intraEdges(dept))                # edges inside departments
interEdges(dept)                          # edges between departments
showAll()
```

`shortestPath(v1, v14).hops` is the path's length in edges (`len()` counts
its nodes and edges).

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

The chart `plotHistogram` returns holds its numbers: `h.counts` (how many
in each bin) and `h.bins` (the edges of the bins, one more), as
`numpy.histogram` gives them: `plotHistogram(degree, 5).counts`.

**Numbers that aren't a field.** `plotHistogram([...], bins, title=)`
counts a plain list (eigenvalues, delivery times, simulation results) the
same way it counts a field. `mark=` draws a dashed line at a value, such
as an observed statistic among simulated ones; the bins stretch to take it
in. For a cyclic value such as an oscillator's
phase, `colorByPhase(phase)` colors nodes around a color wheel (period
2π by default, `period=360` for degrees), so values a whole cycle apart look
the same:

```python
plotHistogram([n.degree / 2 for n in g.nodes], 8, title="Half degrees")
plotHistogram([n.degree for n in g.nodes], 8, mark=10)
Node.phase = 0.0
for i, n in enumerate(g.nodes):
    n.phase = i * 0.3
colorByPhase(phase)
```

**Box plots and density curves.** `plotBox(data)` draws a box per series
(median, middle half, whiskers to 1.5 box lengths, as R's `boxplot`) and
`plotDensity(data)` a smoothed histogram per series (a Gaussian kernel with
R's default bandwidth, as `plot(density(x))`). The data is a list of
numbers, `{"name": numbers}`, or a table such as `simulateERGM(...,
count=100)` returns: `column=` picks the column (a list of columns gives a
panel each) and `by=` a column whose values each get a box, such as
simulated runs at each checkpoint. `observed=` (a number, or one per
column) draws the observed value as a black line.

```python
plotBox({"before": [3, 4, 4, 6, 9], "after": [5, 6, 8, 8, 12]}, observed=5)
plotDensity([n.degree for n in g.nodes], observed=4, xlabel="degree")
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
edges unless `simple=true`, which deletes them afterward (so some degrees
come out lower). To keep every degree exactly, `method="simple"` draws again
until there is no self-loop or repeated edge (R's `sample_degseq` with
`"configuration.simple"`; when that would take over about 10^5 draws, as with
the karate club's hubs, it randomizes the degrees by edge swaps instead), and `method="connected"` gives a simple connected
graph by random edge swaps (Viger & Latapy). `makeExpectedDegree` joins each pair
independently with probability w_i w_j / Σw (the Chung–Lu model):

```python
makeSample("karate")
makeConfigurationModel(degree, method="connected")   # the club's degrees, simple and in one piece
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
node's group (a group may be empty, as happens when the sizes are drawn at
random). With `edges=` instead of probabilities it is the microcanonical
model: exactly that many edges between each two groups, on distinct pairs.
The matrix is the block edge counts e_rs that `mixingMatrix(block)` gives:
the edges between two groups, and twice the edges inside a group on the
diagonal. `makeIslands(islands, size, p_in, between)` is R's `sample_islands`:
random groups joined by exactly `between` ties per pair of groups (node
field `island`). `makePriceModel(n, c=m, a=1)` is directed preferential
attachment, R's `sample_pa(n, m)`:

```python
makePriceModel(500, c=3, a=1)
fitPowerLaw(indegree)                     # alpha near 2 + 1/3
revealUpTo(50)                            # the first 50 papers; a timer can step on
showAll()
makeGrowingNetwork(300, m=2, gamma=1.5)   # one hub gets a large share of every edge
makeBlockModel([30, 30, 30], 0.3, 0.02)
makeBlockModel([30, 0, 30], 0.3, 0.02)    # the middle group is empty
makeBlockModel([50, 50], edges=[[200, 20], [20, 200]])   # 100 + 20 + 100 edges exactly
block >> color
modularity(block, resolution=1.5)        # resolution as in louvainClusters
makeIslands(4, 12, 0.8, 4)
island >> color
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

**The graph as a matrix, and as a whole.** `adjacencyMatrix()` is the
adjacency matrix (networkx's `to_numpy_array`): `.values` is the numpy
array, `.nodes` the order of its rows (`order=` picks it), `weight=` adds up
an edge field instead of counting edges, and `power=k` gives A^k, whose
entries count the walks of k steps. `makeFromMatrix(m)` turns a matrix, a
list of rows or a numpy array back into a graph (nodes `"0"`, `"1"`, ...,
as networkx numbers them, unless the matrix brings its names). `complementGraph()` opens
the complement in a new tab. `graphDistance(other, method)` compares this
graph with another tab, as netrd does: `"jaccard"` (1 − shared edges over
edges in either, nodes matched by name), `"degree"` (the Jensen-Shannon
divergence of the degree distributions), `"dmeasure"` (Schieber et al.'s
D-measure, for connected graphs), `"netsimile"` (Berlingerio et al.: the
Canberra distance of moments of seven node features), `"portrait"`
(Bagrow and Bollt's portrait divergence, with netrd's percentile bins),
`"him"` (Hamming-Ipsen-Mikhailov with xi=1, Jurman et al.) or `"deltacon"`
(Koutra et al.'s exact DeltaCon, root euclidean distance). `"him"` and
`"deltacon"` match nodes by name; these four ignore self-loops and edge
weights. `eulerPath()` walks every edge once
(`circuit=true` returns to the start), or says why it can't;
`eulerize()` first adds copies of edges, along as few edges as possible,
until every degree is even (the Chinese postman; copies keep the fields of
the edge they copy, so a street keeps its length).

```python
makeSample("karate")
adjacencyMatrix(power=3).values.trace() / 6   # 45 triangles
here = graphNames()[0]
complementGraph("no ties")
graphDistance(here, "jaccard")            # 1: no edge in common
graphDistance(here, "portrait")           # 0.89
use(here)
eulerPath()                               # None: 12 nodes have an odd degree
eulerize();
len(eulerPath(circuit=true))              # 86: 78 edges and 8 copies
makeFromGDF("sample.gdf")                 # back to the sample graph
```

**Statistical models of ties (ERGM).** `ergm(formula)` fits an exponential
random graph model: how likely each tie is given the nodes' fields and the
rest of the network. *Analyze → Statistical models* puts a starting point for
each kind of model (ERGM, its fit and sampler checks, simulation, CUG tests,
regressions, latent space, SAOM, comparing fits) into the code cell to edit
and run, and opens the point-and-click ERGM Workbench. The formula is written as in statnet's `ergm`, terms
joined with `+`: `edges`, `mutual`, `triangle`, `ttriple`, `ctriple`,
`kstar(k)`, `istar(k)`, `ostar(k)`, `gwesp(decay)`, `gwdegree(decay)`,
`gwidegree`, `gwodegree`, `degree(k)`, `isolates`, `nodematch(field)`,
`nodecov(field)`, `nodeicov`, `nodeocov`, `absdiff(field)`,
`nodefactor(field)` and `edgecov(relation)`, and also:

- `mutual(by=sex)`: each node of a mutual pair counted under its value, one
  statistic per value (`mutual.by.sex.1`, ...), as statnet's;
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
  `gwb1degree(decay)`, `gwb2degree(decay)`, `b1nodematch(field)` and
  `b2nodematch(field)` (two-paths between same-valued nodes of that mode;
  `beta=0.5` discounts each node's count, Bomiriya et al. 2014), and
  `gwb1nsp(decay)`, `gwb2nsp(decay)` (shared partners of the pairs within a
  mode). Only ties between the modes vary. As in statnet, `b1factor` and
  `b2factor` take the values of their own mode's nodes, and `nodemix` crosses
  a first-mode value with a second-mode value (`mix.grp.A.x`, `levels2=`
  positions counted as statnet's).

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
edge field of this graph, a matrix from `readMatrix`, a matrix whose rows
and columns are named by node (a dict of rows, `{"a": {"b": 1.5}}`, or a
pandas DataFrame), or an n × n numpy array or list of rows in `g.nodes`
order. On directed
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
statistics instead of the network's (exactly when every term is
dyad-independent; the graph may be empty, with `directed=true` if it should
be directed), `maxit=` caps the iterations (with
no second try) and `verbose=true` prints each one. The sampler's settings
are statnet's: `samples=500` networks per iteration, `interval=` 1024 tie
toggles between them and `burnin=` 16 times that before the first, and the
last iteration draws four times as many networks, so the estimates and
their standard errors are close to R's at the defaults. As statnet's, a
dyad-independent statistic at the smallest (or largest) value it can take,
such as `nodematch(race, diff=true)` for a group with no ties among its
members, gets the coefficient -Inf (Inf) and the rest are fitted; AIC and
BIC don't count it.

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
  statistics (`weights=[...]` weighs them, `weights="mean"` averages
  them, and a matrix, a list of rows, gives a statistic per row);
  `Sum([edges + mutual, triangle + asymmetric], "label")` adds formulas
  elementwise, `weights=` then one entry per formula (a number, a list or
  a matrix), as statnet's left-hand sides;
- `Prod(terms, "label")` is the product of the terms' statistics (each at
  least 0), with `powers=` in place of weights (`"geomean"`, a list, a
  matrix) and a list of formulas multiplied elementwise.

A term's field may be an expression of fields, worked out node by node:
`nodecov(wealth^2)` (`^` is a power, as in R), `nodefactor(group !=
"Turks")`. Operators nest (`Symmetrize(S(...), "weak")`) and work inside
`offset(...)` and tergm's operators.

`ergmDiagnostics(fit)` checks the MCMC as statnet's `mcmc.diagnostics`: for
each statistic of the last sample, the observed value, the sample's mean,
spread, autocorrelation (lag 1, and `lag5`, `lag10`, `lag50`) and effective
size, Geweke's test that the sample's start and end agree (`gewekeZ`,
`gewekeP`, as coda's `geweke.diag`) and a test that the sample mean equals
the observed value (`diffZ`, `diffP`), with a trace and a density chart (the
sample itself is `fit.samples`, columns `fit.statnames`). It prints the
joint tests over all the statistics and their cross-correlations; the table
keeps them as `.geweke`, `.meanTest` and `.crosscorr`.
`ergmGOF(fit)` compares networks simulated from the model with the real one
on the model's own statistics, then on degrees, shared partners and
distances (each undirected pair counted once, as in statnet; `chart=true` draws statnet's GOF plot: boxes of the simulated
values with the observed ones as a line); `simulateERGM(fit)` replaces the edges with a simulated network
(`undo()` brings them back). Both also take a formula with given
coefficients, `simulateERGM(edges + triangle, coef=[-2, 0.3])`;
`simulateERGM(fit, count=100)` draws 100 networks instead, leaves the graph
alone and returns a table of their statistics (`save=true` also keeps each
as a state, `sim1`, `sim2`, ...); `constraints="edges"` holds the tie count
in the draws, as `ergm(..., constraints=)`.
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
...)` one joint model. The states may come from one graph or from waves
loaded one by one (`makeFromCSV(...)` then `saveState(...)` for each): nodes
are matched by name, and only those in both waves of a transition count.
`offset(...)` inside an operator, with `offsetCoef=`, fixes a coefficient. `simulateTERGM(fit, steps=100, monitor=edges + mutual)`
runs a fit (or a formula with `coef=`) forward from the graph, saves each
step as a state (`sim1`, ...) and returns the model's and the monitor's
statistics per step; `ergmGOF(fit)` of a tergm fit simulates each observed
transition again from the wave before it. `dissolutionCoef(25,
deathRate=0.001)` gives the Persist(edges) coefficient for ties lasting 25
steps on average (EpiModel's `dissolution_coefs`: crude 3.178, adjusted for
partners leaving 3.229). `tergm(Form(edges + gwesp(0.5)) +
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
pair's rate of changing next. On a two-mode network, `bipartite=kind` (the
node field saying which side each node is on, as in `ergm`) keeps ties
between the sides. Written from the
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

`anova(fit1, fit2, ...)` is R's analysis of deviance for nested fits of the
same network, simplest first: a row for the null model (every coefficient
0), then one per fit with the deviance it explains over the row before and
a chi-squared test of the change. It needs fits with a log-likelihood (MCMC
or exact fits, not `estimate="MPLE"` of a model with dependence).

```python
makeFromGDF("karate.gdf")
f1 = ergm(edges)
f2 = ergm(edges + nodematch(club))
anova(f1, f2) >> table                    # does homophily explain much?
makeFromGDF("sample.gdf")
```

**Formulas are objects.** The formula can be written as code, as above, or
as a string, `ergm("edges + nodematch(club) + gwesp(0.5)")`; both give the
same formula and the same fit. Inside a model call (the formula arguments
of `ergm`, `tergm`, `ergmStats`, `ergmGOF`, `simulateERGM`,
`simulateTERGM`, `simulateEGP`, `egpHazard`, `ergmEgo`, `bergm`, `ergmm` and `model(...)`) a name or call joined by `+` is a statnet term, even when the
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
nonzero ties (`B(edges + mutual, atleast(2))` of the values of at least 2,
`B(nodematch(club), "sum")` weighs a dyad-independent term by the values). When every term is dyad-independent and the reference is `"Poisson"`, the
model is a Poisson regression, and GUESS fits it as R's `glm` does (in a
fraction of a second, however large the counts): `f.fitted` lists each
pair's value, fitted value and deviance residual, and `f.deviance` holds the
residual deviance, as R's `fitted`, `residuals` and `deviance` give them.
Otherwise there is no pseudo-likelihood for counts, so the fit is by
MCMC from a contrastive-divergence start. Its log-likelihood is measured
from the reference model, as statnet reports it, so compare it only
between models with the same reference. `ergmGOF` checks the model's own
statistics, then the degrees, shared partners and distances of the
nonzero ties. `simulateERGM` writes simulated counts into the field;
`simulateERGM(sum + nonzero, coef=[0.3, -1], response="weight",
count=1000, monitor=transitiveweights)` draws from a model at chosen
coefficients (`reference=` as in `ergm`) and tabulates each draw's
statistics, the monitor terms after the model's.

```python
makeFromGDF("karate.gdf")                 # weight: contexts two members share
f = ergm(sum + nonzero + nodematch(club), response="weight", samples=200)
f.coef["nodematch.sum.club"]              # stronger ties within a club
f = ergm(sum + nodematch(club, form="sum"), response="weight")   # a Poisson regression
f.deviance
f.fitted >> table
makeFromGDF("sample.gdf")
```

**Rankings (ergm.rank).** When each node ranks all the others, as the 17
men of Newcomb's fraternity did week by week, `reference="CompleteOrder"`
models the rankings (Krivitsky & Butts 2017): every ego's complete order
of its alters is equally likely when the coefficients are 0. Higher values
mean preferred (R's `descrank`; `newcomb.gdf` stores 1 for the first
choice, so turn it round first). `rank.deference` counts an ego ranking j
over k while j ranks k over the ego, `rank.nonconformity` an ego
disagreeing with another about a pair (`"localAND"`: only with egos it
ranks above both, `"local1"`, `"local2"`, `"thresholds"`, `"geometric"`),
`rank.inconsistency(x)` pairs ranked the other way round in another
ranking (last week's), and `rank.edgecov(x)` and `rank.nodeicov(field)`
covariates. The fit is by MCMC, swapping two alters of one ego.

```python
makeFromGDF("newcomb.gdf")
Edge.pref = 0
for e in g.edges: e.pref = 17 - e.rank0
ergmStats(rank.deference + rank.nonconformity("localAND"), response=pref)
makeFromGDF("sample.gdf")
```

```{.python .norun}
f = ergm(rank.deference + rank.nonconformity("localAND"), response=pref, reference="CompleteOrder")
```

**ERGMs from ego data.** A survey that asks each respondent (an ego)
about their contacts (alters) never sees the whole network, yet many
models can still be fitted from it (Krivitsky & Morris 2017, statnet's
ergm.ego). `egoData("egos.csv", "alters.csv", "aaties.csv")` reads the
survey as egor does: a row per ego, a row per alter named (with its ego's
`egoID`) and, optionally, the ties among each ego's alters (`egoID`,
`Source`, `Target`, the alters' `alterID`s). A survey kept as one wide file
(egor's onefile_to_egor) reads with the number of alter slots in place of
the alters: `egoData("gss.csv", 5, aaties="close", egoID="id")` takes alter
k's fields from the columns ending in k (`age1` .. `age5`) and their ties
from `close12`, `close13`, ... (or `close1_2`; a tie unless empty or 0).
`egoSample(50, seed=1)` takes
the same data from the graph (every node when no number is given), and
`egoSample(50, replace=true, data=e)` resamples egos. `egoDegrees(e,
by="sex")` and `egoMixing(e, "race", rowprob=true)` are the descriptives;
`egoHomophily(e, "race")` is the odds that an ego and an alter match on a
field over the odds that two egos paired at random do (1: no homophily).
`makeFromEgoData(e)` replaces the graph with the ego networks side by side
(each ego, its alters and their ties; node fields `role` and `ego`), so
`egoStats(sex, nodes=(role == "ego"))` gives each ego's network size,
density and the alters' make-up, as egor's ego_density, comp_ply and
alts_diversity_entropy do (a 0/1 field counts as numbers: set
`sex.categorical = true` for the make-up).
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
& Marcum 2020); `layers=[advice, friendship, cowork]` takes 0/1 edge fields
instead, a layer each. `L(terms, layer)` counts terms on one layer,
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
ergmStats(L(edges, advice & friends) + mutualL([advice, friends]), layers=relation)
f = ergm(L(edges, advice) + L(edges, friends) + L(edges, reports) + CMBL(), layers=relation, samples=100)
makeFromGDF("emon.gdf")                   # network: 7 emergencies
f = ergm(N(edges, ~log(n)) + N(nodematch(sponsorship)), networks=network)  # after ~, n is the size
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
`model="eigen"` fits Hoff's (2007) latent eigenmodel instead, for undirected
networks: logit P(tie) = α + u~i~ Λ u~j~, where each dimension of Λ can
be positive (alike nodes tie) or negative (unlike nodes tie, as across the
two sides of a two-mode network). It is fitted by penalized maximum
likelihood rather than R's eigenmodel MCMC, and on the logit scale (R's
probit coefficients are about 1/1.7 of these); `latent0`, `latent1`, ...
hold the eigenvectors and the result Λ under `"eigenvalues"`.
The printed AUC is measured on the ties the model was fitted to, so it
flatters the model. `missing=[(a, b), ...]` leaves those pairs out of the fit
and returns their fitted chances under `"missing"`, and `folds=k` does
the whole job: it splits the pairs into k random folds (`seed=`), refits
with each fold left out, and prints the cross-validated AUC, each pair
predicted by a fit that never saw it. The result's `"cv"` holds `auc`,
`folds` and `heldout`, a list of (node, node, tie, p). It costs k more fits.

```python
makeSample("karate")
r = latentSpace(model="eigen", layout=false, folds=5)
r["cv"]["auc"]                            # about 0.75, against 0.93 on the fitted ties
r = latentSpace(model="eigen", layout=false, missing=[(n0, n33), (n0, n1)])
r["missing"]                              # (n0, n33, p) and (n0, n1, p)
makeFromGDF("sample.gdf")
```

**Bayesian latent space models and ERGMs.** `ergmm(euclidean(d=2, G=3) +
rreceiver)` is latentnet's model: positions, clusters and random sender,
receiver or sociality effects (`rsender`, `rreceiver`, `rsociality`) fitted
together by MCMC with latentnet's priors, beside ERGM terms such as
`nodematch(group)` (terms like `mutual` that depend on other ties make it a
pseudo-likelihood, as in latentnet). `response=nominations,
family="binomial", trials=3` or `family="Poisson"` model counts, and
`family="normal", priorVar=1, priorVarDf=2` real values. `ergmGOF(fit)`
checks the fit, and `fit.mkl` holds latentnet's minimum Kullback-Leibler
estimates. It prints the posterior means,
sds and 95% intervals, stores the mean positions in `latent0`, `latent1`
and, with clusters, each node's membership probabilities in `latent_p0`,
`latent_p1`, ... (`pieChart([latent_p0, latent_p1, latent_p2])` draws the
pies). `bergm(edges + kstar(2))` is a Bayesian ERGM (Caimo & Friel 2011, as
statnet's Bergm): it samples the coefficients' posterior under a normal
prior (`priorMean=`, `priorSD=`) with several chains; `ergmGOF(fit)`
simulates each network from its own posterior draw. For both,
`ergmDiagnostics(fit)` draws the posterior traces.

**The ERGM Workbench app.** *Help → Example apps → ERGM Workbench* (or
`app/?app=apps/ergm/manifest.json`) puts these commands behind buttons, as
statnet's statnetWeb does. Its tabs:

- *Data* loads a sample network (florentine, sampson, karate and others),
  one of statnet's datasets (`loadStatnetData`, which downloads it the
  first time and shows where from), or your own from *File → Open* (an R
  `.rda` file too), and lists its node attributes; the table below edits
  them.
- *Descriptives* draws the degree distribution (`plotFrequency(degree)`)
  and the geodesic distances, counts a mixing matrix (`mixingMatrix`) and
  sizes the nodes by a centrality, listing the ten highest.
- *Fit model* builds a formula from a term picker (the attribute picked
  fills the term's first argument) or lets you type it, fits it with
  `ergm`, `bergm` (*Bayesian*) or as a valued ERGM (*edge values*, the
  `response=`), and shows the coefficient table; *MCMC diagnostics* runs
  `ergmDiagnostics`.
- *Goodness of fit* runs `ergmGOF(fit, chart=true)`: the table, and the
  box plots on the right.
- *Simulate* runs `simulateERGM`: one network onto the graph (*Show
  observed* brings the real ties back from the saved state `observed`), or
  several as a table of their statistics.

Each result names the command it ran, and Ctrl+\` opens the console to run
them yourself. The source is `web/public/apps/ergm/`.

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
shows them and `remove(imputed > 0)` takes them out. `"symmetric"` is
`"reconstruct"` with no ties drawn between two non-respondents;
`"probabilistic"` keeps each reverse tie with a chance (`chance=`, by default
the respondents' reciprocity). `imputations=5` keeps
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

**Node embeddings.** `embed(dims)` gives every node coordinates `emb0`,
`emb1`, … so that nodes near each other in the network are near each other in
space, ready for `scatterLayout(emb0, emb1)`, `similarTo` or a classifier.
The default is node2vec (random walks, then a factorization). The other
methods factor a matrix directly, as scikit-network does, and are exact and
quick: `method="spectral"` (the walk's slowest-mixing directions, the
eigenvectors of the normalized Laplacian), `"svd"` (the adjacency matrix's
singular vectors), `"gsvd"` (the same with hubs scaled down) and `"random"`
(FastRP, a random projection smoothed over three steps). With
`twoMode=kind`, `"svd"` and `"gsvd"` factor the two-mode matrix, so people
and the events they attend share one space. `bestEmbedding()` compares the
methods: each embeds the graph with a tenth of its edges hidden and is scored
on how often the cosine of two nodes' vectors ranks a hidden edge above an
unlinked pair (AUC), and on how well k-means on its coordinates recovers the
Louvain communities (NMI); the winner's coordinates are kept. `wlColors(iterations=3)` colors
the nodes by Weisfeiler-Lehman refinement into `wl_class`: nodes with
different neighborhoods (up to that many steps out) get different colors, and
two graphs whose color counts differ can't be isomorphic.

```python
embed(dims=2, method="spectral")
scatterLayout(emb0, emb1)
embed(dims=4, method="random", name="fast")
wlColors()
wl_class >> color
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
`hierarchicalClusters("structural", weight=weight)` compares valued tie
profiles. `structuralDistance(relation=kind, weight=weight)` measures
structural equivalence over several relations at once (each relation's
matrix standardized, ties sent and received side by side, Euclidean
distance, as R's `dist` on stacked matrices) and returns a node matrix that
`hierarchicalClusters`, `mds(matrix=)` and `clusterQuality` take.
`hierarchicalClusters` also clusters a table of node fields
(`hierarchicalClusters([ca1, ca2], "ward", 5)`; `"ward"` is R's ward.D2),
and `concor(fields=[...])` splits on a table instead of tie profiles.

```python
nCliques(2)[:3]                           # the three largest 2-cliques
kPlexes(2, smallest=4)[:3]
lambdaSets(3)                             # also in the field lambda_class
simmelianTies().color = red
localBridges(4).width = 4                 # span in bridge_span
concor(splits=2)                          # 4 positions in concor_class
hierarchicalClusters("structural", "complete", 4)
D = structuralDistance()
hierarchicalClusters(D, "ward", 3)
clusterQuality(hclust_class, D)           # silhouette, Calinski-Harabasz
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
repeated ties merged into one with their weights summed; for dates,
`"1y"` and `"3mo"` are calendar years and months), and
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
or threshold (`threshold=` a share of neighbors, or a node field giving
each node its own, as in Watts's cascades; `exposure="count"` makes it a
number of neighbors; on directed edges a node watches the nodes it points
to, as netdiffuseR, while the other models pass infection along the
arrows). `duration=k` makes each infection last exactly k steps,
which makes SIR exactly bond percolation; each node's steps spent infected
end up in `infected_steps`. `continuous=true` runs the SI, SIR, SIS, SIRS
and SEIR models in continuous time instead (Gillespie's method, as igraph's
`sir`): `beta`, `gamma`, `sigma` and `waning` become rates per unit of time,
`steps` the latest time, and `infected_at` holds times. In steps, the
result's `.infected` lists the infected nodes at each step, which
`saveRuns` (below) writes as a time series. Like every random
command, `spread` is seeded: run again, it gives the same outbreak, and
`seed=1`, `seed=2`, ... (or `seed=None`) give others. `influenceMax(k)` picks the k seeds that reach
the most nodes on average under the cascade or linear threshold model
(greedy, on reverse-reachable samples), and stores each node's own
expected reach in `influence`. `bestSeeds(k)` compares its picks with the top k
nodes by degree, PageRank, coreness, collective influence and betweenness,
and k random ones, by expected reach on the same fresh samples. For spread that has already happened, give
a node field with when each node took something up (a number or a date,
empty if never): `adoptionCurve(adopted)` shows adoptions and the hazard
per period, fits a Bass curve and tests whether exposure (the share of a
node's contacts who had adopted) predicts adopting next, as netdiffuseR's
`diffreg` (from the second period; nodes without contacts have exposure 0).
`exposure="count"` uses the number of adopted contacts, `periods="fixed"`
a dummy per period instead of a time trend, and `covariates=[city]` adds
node fields.
`adoptionThresholds(adopted)` stores each adopter's exposure when it
adopted (Valente's `threshold`) and sorts adopters into early or late and
low or high threshold (`adopter_type`). `adoptionInfluence(adopted,
window=3)` stores how closely a node's adoption followed its contacts'
(`susceptibility`) and was followed by theirs (`infectiousness`). `outbreaks()` repeats `spread` many times
and charts the final sizes; with `curves=true` it charts instead the median
number infected over time across the runs, with the 10% and 90% quantiles
dashed (igraph's `plot` of a `sir` result), and returns them in `.curves`:

```python
percolation()                             # random failure: share present against largest piece
percolation("degree")                     # attack: hubs removed first
spread([v1], model="SIS", beta=0.3, gamma=0.2, steps=50)
spread([v1], model="SEIR", sigma=0.3)
o = outbreaks(200, beta=0.5, gamma=0.2, continuous=true, curves=true)
o.curves["median"][:5]
```

`meanFieldEpidemic(model, beta=, gamma=)` runs the deterministic
compartmental model of a well-mixed population ("SI", "SIS", "SIR" or
"SEIR"), step by step: each step beta S I / N susceptibles are infected,
gamma of the infected recover and `sigma=` of the exposed become
infectious. It ignores the network, which makes it the baseline to compare
`spread()` with; `population=` (1000), `infected=` (1) and `exposed=` (0,
for SEIR) set the start, and it returns `{"S": [...], "I": [...], ...}`,
one number per step. `stochastic=true` draws whole people each step
(binomial infections, recoveries and onsets), a well-mixed simulation that
needs no complete graph and can die out:

```python
c = meanFieldEpidemic("SIR", beta=0.3, gamma=0.1, steps=100)
max(c["I"])                               # the peak
c = meanFieldEpidemic("SIS", beta=0.02, gamma=0.009, steps=500, population=1020, infected=20, stochastic=true)
```

**Opinions and other states.** `voter(4)` is the voter model: every node
starts with one of four opinions (A to D) at random, and at each step
copies the opinion of a random neighbor, until all agree or `steps=` (100)
have run. `sync=false` updates the nodes one at a time in a random order
instead of all at once. `unfriend=true` (with `sync=false`) is the adaptive
version: after copying, a node looks at another random neighbor and cuts
the tie if they disagree, so the graph splits into like-minded pieces. The
opinions go in the field `opinion`, a chart shows the share holding each
one at each step, and the result is the history: `h[t]` is `{node:
opinion}` after t steps, `h.steps` how many ran and `h.stopped` whether
they agreed. `opinions=` also takes a field of starting opinions.
`sync="random"` is the classic one-listener-at-a-time update: each step is
N updates of a node picked at random, so some nodes get two turns and some
none. `noise=0.05` is the noisy voter model: at each update a node picks a
random opinion instead of copying, with that chance; consensus then never
lasts, so every step runs.

`ising(beta)` runs the Ising model under Glauber dynamics: every node holds
a spin, +1 or -1, and a node that updates picks +1 with probability 1 / (1 +
exp(-2 beta h)), where h adds up its neighbors' spins. A step is N updates
of random nodes (`sync=` as for `voter`); the spins go in `spin` and the
result is the history, as for `voter`. Small beta (a high temperature)
leaves the spins flickering on their own; large beta makes neighbors agree.

`degroot(alpha=0.35, noise=0.15)` is noisy linear diffusion (DeGroot
averaging): every node holds a number and at each step moves `alpha` of the
way to its neighbors' average, plus a normal shock of sd `noise`; the
values go in `value` and the result is the history. `saveRuns(runs,
file)` writes histories (from `degroot`, `voter`, `ising`, `schelling`,
`simulateStates`) or `spread` results as one table, a row per step with
columns `run`, `step` and one per node, the input `makeFromTimeSeries`
needs to guess the network back from the dynamics (section 7.7). Text
states are written as their place in sorted order (A = 0, B = 1), spread's
as 1 for infected:

```python
home = graphNames()[0]
runs = [degroot(seed=k, show=false) for k in range(5)]
saveRuns(runs, "runs.csv")
makeFromTimeSeries("runs.csv", day="run", beep="step", method="lasso")   # opens the tab "lasso"
use(home)
```

`schelling(groups, empty=0.2, tolerance=0.5)` is Schelling's segregation
model on the network: nodes are cells, empty (0) or holding an agent of
group 1, 2, .... An agent is unhappy when less than `tolerance` of its
neighbors are in its group (`ignoreEmpty=true` counts only occupied
neighbors), and each step every unhappy agent moves to a random empty
node, until everyone is happy. `makeLattice([30, 30])` gives Schelling's
grid. The groups go in `group`, the result is the history, and the summary
gives the mean share of an agent's neighbors in its own group.

`simulateStates(start, rule)` runs any dynamics of this kind, as the
Simulation class of Menczer, Fortunato and Davis's *A First Course in
Network Science*. `start` is a node field (or `{node: state}`) of starting
states; `rule(n)` or `rule(n, around)` (with the list of the neighbors'
states) returns a node's next state, or None to keep it. The states live in
the field `state` (`name=`), `stop=` takes a function of `{node: state}`,
and `sync=` and the result are as for `voter`:

```python
saveState("before")
h = voter(4)                              # until consensus
h.steps, h.counts(0)
voter(4, sync=false, unfriend=true, steps=40)
loadState("before")
h = voter(2, sync="random", noise=0.05, steps=50)
h = ising(0.3, steps=50)
h = schelling(2, empty=0.2, tolerance=0.5)
h.stopped
def rule(n, around):                      # SIS with beta = gamma = 0.1
    if n.state == "I":
        return "S" if random.random() < 0.1 else None
    if any(s == "I" and random.random() < 0.1 for s in around):
        return "I"
Node.start = "S"
g.nodes[0].start = "I"
h = simulateStates(start, rule, steps=50)
h[10]
```

**Games on networks.** `evolveGame(game)` is evolutionary game theory: every
node cooperates (C) or defects (D) and plays a 2 x 2 game with each
neighbor. `game` is the payoff table `[[R, S], [T, P]]`: what C gets against
C and against D, then what D gets against C and against D, so
`[[b - c, -c], [b, 0]]` is the donation game (a prisoner's dilemma) and
`[[1, 0], [b, 0]]` Nowak and May's weak one. A node's payoff is the sum of
what it gets from each neighbor (`payoff="mean"` divides by its degree).
Then nodes revise their strategy by `rule`: `"fermi"` (the default) copies
a random neighbor with probability 1 / (1 + exp(-beta (theirs - mine))),
`"imitate"` copies the best-paid of itself and its neighbors, `"best"`
plays the best response to its neighbors' current strategies and
`"logit"` is a noisy best response. `start=` is the share starting with C
(or a field of C and D), and `sync=` is as for `ising`: `"random"` by
default, `true` for Nowak and May's all-at-once updates. The strategies go
in `strategy`, a chart shows the share of each per step, and the result is
the history, as for `voter`; it stops early once one strategy is left or no
one would change.

`nashEquilibria(game)` lists every pure Nash equilibrium: each node picks C
or D and no node gains by switching alone. `game` is a 2 x 2 table as for
`evolveGame`, or a function `payoff(n, a, around)` of a node, its action and
`{neighbor: action}` (a graphical game). The search is exhaustive, so keep to
a few dozen nodes. `makeLattice([50, 50], neighbors=8)` gives a grid with
diagonal neighbors (the Moore neighborhood) for spatial games; every
lattice node keeps its place in the fields `grid_row` and `grid_col`.

```python
newGraph("games")
makeLattice([20, 20], circular=true, neighbors=8)
h = evolveGame([[1, 0], [1.1, 0]], beta=5, steps=30)
h.counts()
evolveGame([[1, 0], [1.6, 0]], "imitate", sync=true)
makeLattice(2)
nashEquilibria([[0, 1], [1, 0]])          # anti-coordination: (C, D) and (D, C)
evolveGame([[0, 1], [1, 0]], "best", start=1, sync=true, steps=6)   # flips back and forth
use("main")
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
sampled above). `rankProbabilities()` (netrankr's exact_rank_prob) gives
the chance of every rank for every node as a table and stores `rank_top`,
the chance of coming first. Undirected networks only.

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

Most real networks are not quite balanced, so R's signnet asks how close
they come. `balanceScore()` is the share of balanced triangles;
`balanceScore("walk")` weighs closed walks of every length, shorter ones
more (Estrada and Benzi); `balanceScore("frustration")` is 1 - 2L/m, where
the frustration index L is the fewest ties whose removal leaves two
perfect camps (found by search, so an upper bound, as signnet's). Each is 1
for a balanced network. `signedDegree()` counts each node's positive and
negative ties (pos, neg, their ratio and net; `write=true` stores them),
`signedEigenvector()` is eigenvector centrality with negative ties
(Bonacich and Lloyd) and `pnIndex()` Everett and Borgatti's PN index, where
a negative tie costs twice what a positive one gives. `signedBlockmodel(blocks)`
fits your own pattern of positive and negative blocks (Doreian and Mrvar's
generalized model): `[[1, -1], [-1, 1]]` is two hostile camps,
`signedClusters(count)` its many-group form. `makeSignedIslands(islands,
size, p, between)` makes a test network: dense positive islands joined by a
few negative ties.

```python
balanceScore("walk")
signedDegree(write=true)
pnIndex() >> size
signedBlockmodel([[1, -1, -1], [-1, 1, -1], [-1, -1, 1]])
```

`balanceScore()` prints the triangle count and keeps 2s - 1 (tr(A³) /
tr(|A|³), from -1 to 1) as `.index`. With `trials=`, any of the three scores
is compared with random copies: `null="shuffle"` shuffles the signs over the
same ties, `"rewire"` rewires the positive and negative ties separately,
keeping each node's positive and negative degree; mean, sd, z and p are
printed and kept as `.null`, `.z` and `.p`. `signedClustering()` is each
node's signed clustering coefficient: over pairs of its neighbors, +1 for a
balanced triangle, -1 for an unbalanced one, 0 for an open pair.
`katzCentrality(weight=sign)` is signed Katz: a negative tie passes on the
opposite. For directed networks `statusConsistency()` reverses each
negative tie (A -> B negative: B is below A), ranks the nodes by in-degree
minus out-degree (or `method="pagerank"`) and returns the share of ties
that point up the ranking. `predictSigns()` fits a logistic regression of
each tie's sign on the ties around it (Leskovec, Huttenlocher and Kleinberg:
the kinds of signed triangle it closes, and the two ends' signed degrees),
prints the cross-validated accuracy and AUC, and puts each tie's chance of
being positive in the edge field `sign_prob`; ties with no sign (0) are
predicted. `correlationClusters()` finds groups with the fewest
disagreements without being told how many (pivot starts, then node moves);
`spongeClusters(count)` is the SPONGE spectral method (Cucuringu et al.).

```python
b = balanceScore(sign=sign, trials=50, null="rewire")
b.z
signedClustering(sign) >> color
correlationClusters(sign)
spongeClusters(2, sign)
predictSigns(sign)
```

**Entropy analysis.** With several categorical variables, on the nodes or
on pairs of nodes, entropies show which go together (Frank and Shafie 2016;
R's netropy). `entropies([dept, jobfun])` gives each variable's entropy H(X)
(in bits) and each pair's H(X, Y), and prints redundant pairs (one a
function of the other); `measure="joint"` gives the joint entropy J(X, Y) =
H(X) + H(Y) - H(X, Y), 0 for independent variables, and `"trivariate"` each
three. `dyadVariables(fields, ties=kind)` turns node fields and relations
into variables of each pair of nodes: the two values of a field, and for
each value of the edge field `kind` whether the pair is tied (directed: 0
none, 1 back, 2 forward, 3 both); `triadVariables` does the same for every
three nodes. Give the table to the same commands with `data=`.
`predictionPower(target, fields)` says how well each pair of variables
predicts a third (lower: better), `divergenceTest(x, y, given=z)` tests
independence (or, with x alone, uniformity) and `associationGraph(fields,
cutoff=0.1)` draws the variables in a new tab, joined where J is above the
cutoff:

```python
entropies([dept, jobfun], measure="joint")
d = dyadVariables([dept, jobfun], ties=true)
divergenceTest("tie", "dept", data=d)
divergenceTest("tie", "dept", given="jobfun", data=d)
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
  Opsahl's two-mode clustering (2013, tnet's clustering_tm) is in
  `twoModeStats` as `clusteringOpsahlU` and `clusteringOpsahlV`, and per node
  with `twoModeCentrality(kind, "opsahl")`: the share of 4-paths through
  two different partners that close into a 6-cycle.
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
nodeRegression(degree, [betweenness, site], family="poisson", predict="expected")
nodeRegression(dept, [degree, site], family="multinomial", smooth=1, predict="guessed")
autocorrelation(degree, permutations=200)                  # Moran's I and Geary's C
joinCounts(dept, permutations=100)                         # observed vs expected ties per pair of values
blockDensity(dept, permutations=200)
cugTest("triangle", models=["gnp", "density"], samples=100, chart=true)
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
  random networks of the same density and of the same degrees. In a directed
  network transitivity and clustering follow direction. A count works too:
  an ergm term (`"mutual"`, `"nodematch(dept)"`) or a triad type
  (`"030T"`). `models=` also takes `"gnp"` (each pair tied with the
  network's density as its chance, so the edge count varies) and, in a
  directed network, `"man"` (U|MAN: the same dyad census); `"size"` (only
  the number of nodes, every pair tied with chance 1/2, as sna's
  `cmode="size"`); `"sbm"` and
  `"dcsbm"` with `field=` holding groups draw from a block model of them
  (see section 7.1). Reciprocity is arc reciprocity unless `method=` says
  otherwise, as `reciprocity(method=)`: `cugTest("reciprocity",
  method="dyadic.nonnull")` is sna's `grecip` default. `chart=true`
  draws each model's random values with the observed one marked; the
  table's `.draws` holds them. The table is a list of rows too:
  `for r in cugTest("transitivity"): print(r["model"], r["pGreater"])`.
- *Node-level tests.* `nodeTTest(y, group)` compares two groups' means,
  `nodeAnova(y, group)` several groups (F and r²), and
  `nodeRegression(y, [x1, ...])` regresses a node field on others. The
  p-values come from shuffling y among the nodes (`permutations=0` skips
  them, for R² alone). With `logistic=true` a
  yes/no field (0/1 or true/false) is the outcome of a logistic regression,
  as SAS's PROC LOGISTIC or R's `glm` fit it: coefficients, standard errors,
  Wald p-values, odds ratios, AIC and McFadden's r². `family="poisson"` fits
  a count (R's `glm(family=poisson)`: rate ratios, deviance, AIC) and
  `family="ordinal"` ordered levels by proportional odds (R's `MASS::polr`:
  a coefficient per predictor and a threshold between each two levels). A
  predictor holding text enters as 0/1 dummies, the first value in sorted
  order the baseline, as R's factors; a list field enters as one 0/1 column
  per item, so a paper's words (Cora's 1433) can be predictors:
  `Node.wordlist = []`, then `n.wordlist = n.words.split()` for each node.
  `family="multinomial"` fits unordered levels (softmax regression) with
  scikit-learn's default penalty, half the sum of squared coefficients, so
  it works with more predictors than nodes; it gives coefficients per level
  and the share of nodes fitted right. `smooth=2` first replaces each node's
  predictors by the mean over it and its neighbours, twice (D⁻¹(A+I)X, a
  simplified graph convolution). `predict="name"` stores each node's
  fitted value (the likeliest level for ordinal and multinomial), nodes
  missing y included: give y only to the training nodes and compare the
  rest.
- *Network autocorrelation.* `autocorrelation(field)` gives Moran's I (above
  −1/(n−1) when tied nodes are alike) and Geary's C (below 1 when they are
  alike). `joinCounts(field)` counts the ties between each pair of values,
  as `mixingMatrix(field)` does but with a tie inside a value counted once,
  next to the counts expected by chance, their ratio and a p-value.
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
- *Autologistic models.* `autologistic(y, [x1, ...])` models a 0/1 node
  field as a logistic regression in which each node's chance of a 1 also
  leans towards its neighbours' values (eta). By default it is centred
  (Caragea and Kaiser 2009, R's ngspatial `autologistic`), so the other
  coefficients keep their plain logistic meaning; `centered=false` is
  Besag's (1975) model, where eta counts the neighbours with a 1. It is
  fitted by maximum pseudolikelihood and stores each node's fitted chance
  in `autologistic_p`; there are no standard errors, since
  pseudolikelihood ones are too small. `simulateAutologistic(fit,
  runs=100)` draws node values from the fit (exact draws by coupling from
  the past when eta ≥ 0, as `rautologistic` does), to judge it by
  simulation; `sweeps=` takes that many Gibbs sweeps instead, much quicker
  when eta is large. Each draw is {node: 0 or 1}.
- *Density by groups.* `blockDensity(field)` prints the density of ties within
  and between groups, beside the whole network's density, and tests whether
  ties stay within groups more than chance allows. `weight=` gives the mean
  tie value per block instead (sna's `blockmodel` on a valued matrix).

```python
makeSample("karate")
Node.officer = 0
(club == "Officer").officer = 1
fit = autologistic(officer, [degree])     # eta: how much a node leans to its neighbours
sims = simulateAutologistic(fit, runs=20, sweeps=200)
setField(sims[0], "sim")                  # the first draw as the field sim
makeFromGDF("sample.gdf")
```

**Many tests at once.** Test a thousand pairs of genes at the 5% level and
about fifty come out "significant" by chance alone, so p-values need
adjusting when there are many of them. `adjustP(pvalues)` does it as R's
`p.adjust`: `method="BH"` (the default, Benjamini-Hochberg) controls the
false discovery rate, the share of false positives among the ones you keep;
`"BY"` does the same under any dependence; `"bonferroni"`, `"holm"` and
`"hochberg"` control the chance of even one false positive. It takes a list
or a numeric field and returns the adjusted values in the same order (a dict
for a field); keep those below 0.05. `localFDR(values)` goes further when
there are hundreds of statistics: it estimates the null distribution from
the data themselves, as R's fdrtool does (Efron 2004; Strimmer 2008), and
gives each value a p-value, a q-value (the tail-area false discovery rate)
and a local fdr, the chance that this particular one is null, along with
`eta0`, the estimated share of nulls. `statistic=` says what the values are:
`"normal"` (z-scores), `"correlation"` or `"pvalue"`. `rankValues(values)`
ranks numbers from 1, ties sharing their average rank, as R's `rank`
(`descending=true` puts the largest first).

```python
adjustP([0.01, 0.04, 0.03, 0.2])          # BH: [0.04, 0.0533, 0.0533, 0.2]
adjustP([0.01, 0.04, 0.03, 0.2], method="holm")
import random
random.seed(2)
z = [random.gauss(0, 1) for i in range(900)] + [random.gauss(4, 1) for i in range(100)]
r = localFDR(z)                           # eta0 near 0.9: about 100 real effects
rankValues([3, 1, 4, 1, 5])               # [3, 1.5, 4, 1.5, 5]
```

**Classifying nodes by their place in the network.** When a node field is
known for some nodes and missing (None) for others, `classifyNodes(field)`
predicts the rest with a support vector machine on a graph kernel, a
similarity between every pair of nodes that is high for nodes close in the
graph (as R's kernlab `ksvm` with a kernel matrix). The predictions go in
`<field>_svm`; with two classes, `<field>_svm_score` holds each node's
decision value, ready for `roc()`. The printed training error says how well
the classes follow the network. `kernel=` is `"laplacian"` (the
pseudo-inverse of the Laplacian), `"diffusion"` (exp(−beta L)) or
`"regularized"` ((I + beta L)^-1^), and `C=` is the cost of a known node on the
wrong side (larger fits the known nodes more closely). `kernelMatrix(kernel)`
returns the kernel itself, for `qapCorrelation` or your own numpy: `.values`
is the matrix and `.row(v)` puts one node's row in a field.

Other methods need only a few known nodes. `method="diffusion"` gives each
node the class whose known nodes a random walk from it is most likely to
reach first (the harmonic function of Zhu et al. 2003, one per class, as
networkx's `harmonic_function`); `"pagerank"` runs one personalized
PageRank from each class's known nodes; `"propagation"` is the local and
global consistency of Zhou et al. (2004), as networkx's
`local_and_global_consistency` (`alpha=` is the PageRank damping or the
propagation's share from neighbors); `"knn"` lets the `k` nearest known
nodes vote in the space of `fields=`, e.g. `embed()`'s coordinates. Their
predictions go in `<field>_<method>`; with two classes `_score` holds the
share for the later class. When few nodes are known, try these first: on a
sample of political blogs with one label in ten known, diffusion got 95% of
the others right, while the SVM with its default `C` called every blog
liberal. `classificationScores(truth, predicted)` checks
predictions against the true classes: it prints the confusion matrix and
each class's precision, recall and F1, and returns the accuracy, `f1` (of
the later class of two, or `positive=`), `macro_f1`, `micro_f1` and the
counts.

```python
makeSample("karate")
Node.side = ""
for v in g.nodes: v.side = v.club
for v in [n2, n5, n9, n13, n19, n26, n31]: v.side = None   # pretend we don't know these
classifyNodes(side, C=10)                 # side_svm: all seven guessed right
K = kernelMatrix("diffusion", beta=0.5)
for v in g.nodes: v.side = None
n0.side = n5.side = "Mr. Hi"
n24.side = n33.side = "Officer"
classifyNodes(side, method="diffusion")   # side_diffusion: wrong only for n2 and n8
r = classificationScores(club, side_diffusion)   # accuracy 0.941
classifyNodes(side, method="knn", fields=embed(), k=1)
makeFromGDF("sample.gdf")
```

**Experiments on networks.** Treat some people in a network (a vaccine, an
advert, a training course) and the untreated can still be affected through
their treated friends, so the simple treated-versus-untreated comparison
mixes two effects. Aronow and Samii (2017) sort each node into an exposure
class: treated with a treated neighbor (`c11`), treated without (`c10`),
untreated with a treated neighbor (`c01`) or neither (`c00`).
`exposureClasses(treated)` stores that in the node field `exposure`
(`share=` asks for a share of treated neighbors rather than one).
Hub nodes are more likely to have a treated neighbor, so each class must be
weighted by its chance: `exposureProbabilities(design)` simulates the
randomized design, `m` nodes treated at random or each node with chance `p`
(a number below 1), and stores each node's chance of each class in `p_c11`,
`p_c10`, `p_c01` and `p_c00`. `exposureEffects(outcome, treated, probs)`
then estimates the average effect of each exposure against `c00`, by
Horvitz-Thompson and by Hájek (steadier, slightly biased), with the
paper's conservative standard errors. In the made-up outcome below,
treatment adds 2 and a treated friend 0.5:

```python
makeSample("karate")
Node.treated = false
for v in [n0, n5, n16, n24, n30]: v.treated = true
exposureClasses(treated);
p = exposureProbabilities(5, samples=2000)    # the design: 5 of the 34 treated at random
Node.score = 0.0
for v in g.nodes: v.score = 1 + 2 * v.treated + 0.5 * (v.exposure == "c01")
exposureEffects(score, treated, p)            # Hájek: 2, 2 and 0.5
makeFromGDF("sample.gdf")
```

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
  sit close. It stores `ca1` and `ca2`; `layout=true` draws them. `dims=4`
  keeps more axes, and `details=true` returns what R's ca package reports:
  every axis's eigenvalue (principal inertia) and share, the chi-square,
  and each node's mass, contributions to the axes and cos2 (how well an
  axis shows it).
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
  they keep. The methods are the disparity filter, the noise-corrected
  filter, LANS, the heaviest edges, each edge's rank at its ends,
  quadrilateral embeddedness, a maximum spanning tree and Pathfinder. On
  unweighted graphs, local degree and L-Spar replace LANS and the heaviest
  edges. The ranked methods keep the top `keep=0.2` share of the edges.
  The measures are the share of edges kept (lower), and how much is kept
  of the weight, nodes, largest component, node-strength order, Louvain
  communities, reachability, components, weight entropy, weight and
  degree distributions (Kolmogorov–Smirnov) and transitivity (higher).
  Each backbone is kept as the edge field `backbone_<method>`, and the
  winner's edges are highlighted over the faded graph (`showAll()` ends
  that); clicking a method's name highlights its backbone the same way.
  `highlightOnly(seq)` does this for any nodes and edges.
  Some methods run only when named in `methods=`:
  - `"marginal"`, `"ecm"` and `"polya"`: the marginal likelihood
    filter (Dianati 2016), the enhanced configuration model filter
    (Gemmetto et al. 2017; up to 1500 nodes) and the Pólya urn filter
    (Marcaccioli & Livan 2019), for weights that count something;
  - `"metric"`: the metric backbone, the same as `pathfinder(r=1)`;
  - `"ultrametric"`: Pathfinder under its other name;
  - `"doubly_stochastic"`: Slater's filter, which fails on graphs whose
    weights can't be scaled, such as two leaves on one node;
  - `"pmfg"`: the planar maximally filtered graph, slow past a few
    thousand edges.

  `alpha=0.05` makes the filters with p-values (disparity, noise,
  marginal, LANS, ECM, Pólya) keep every edge significant at that level
  instead of a share; `fdr=true` first adjusts the p-values for testing
  every edge (Benjamini–Hochberg). It stores each edge's p-value in
  `pvalue_<method>`, so
  `len(pvalue_disparity < a)` sweeps alpha without rerunning:
  `bestBackbone("disparity", alpha=0.05)`.

  `gallery=true` opens a small picture of each backbone, best first,
  its edges in orange over the faded graph (`bestSample`, `bestSeeds` and
  `bestSummary` take it too). `plotBest(t)` draws any bestX table `t` as
  a dot plot, a panel per measure: on weighted graphs each backbone gets
  an orange diamond for a weight cut keeping as many edges, which it
  should beat on what it aims at (Keegan's "what survives"). Two charts
  follow Keegan's nx-backbone gallery: `backboneSweep(measure="giant")`
  draws a measure as each ranked backbone grows from few edges to all,
  with the fixed-size methods as squares and alpha = 0.05 marked; and
  `backboneShuffle()` compares the edges each method keeps from the real
  weights with what it keeps when the weights are shuffled among the same
  edges. A method that keeps as much from shuffled weights is finding
  noise. All three draw in the dock; `inline=true` draws them in the
  console under the cell instead, and the ⤢ button on a docked chart
  opens it larger.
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
  use more `restarts=`. `minSize=` and `maxSize=` bound the clusters' sizes
  (blockmodeling's mingr and maxgr); equal, they fix them.
- `signedClusters(count)`: divides a signed network (an edge field `sign`)
  into groups with as few negative ties inside and positive ties between as
  possible (Doreian and Mrvar); `structuralBalance()` is the two-camp case.
  Its error counts each tie once: R's blockmodeling and signnet report
  twice as much.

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
- `bestSummary()`: runs the three above and ranks them by how much shorter
  the network's description gets (in bits, with VoG's code for the errors
  of all three; a grouping counts two groups as linked when more than half
  their pairs are) and by how many pairs each gets wrong without
  corrections. `by=` gives `snapGroups` a field to start from; the winner's
  node field is kept.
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
  `effectiveDiameter()` measure how quickly the network is reached in hops
  (`approx=true` estimates them with HyperANF, for millions of nodes).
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
- `interEventTimes(time, minimum=0)`: the gaps between each node's
  successive contacts, pooled over the nodes (gaps up to `minimum` left
  out, e.g. a sensor's tick). `burstiness(gaps)` is (sd - mean) / (sd +
  mean): -1 for regular events, 0 for a Poisson process, near 1 for bursts.
  `makeActivityDriven(n, steps, m)` makes a temporal network by the
  activity-driven model (Perra et al. 2012): each step a node is active
  with its `activity` and then contacts m random others; each contact is an
  edge with its step in `time` (`simplify("sum")` aggregates them).
  `makeThredgeCorr(n, covariance=c, degree=8)` thresholds correlated
  normal edge weights (ThredgeCorr; Cantwell, St-Onge and Young 2020):
  pairs that share a node have weights correlated by c, from 0 (an
  Erdős–Rényi graph) to 0.5 (triangles and heavy-tailed degrees from
  nothing but a threshold).
- `makeForestFire(n)`: the forest fire model of growing networks;
  `sampleGraph(n, method=)` opens a sample of a large graph in a new tab
  (forest fire, random walk, Metropolis-Hastings walk, nodes, edges, edges
  with induction (`"induced"`), and the survey schemes `"snowball"`,
  `"ego"`, `"star"` and `"traceroute"`, which show how the way a network
  is sampled shapes what it seems to be, after Crane 2018, ch. 3).
  `edges=`, `waves=` and `targets=` size a sample by edges drawn, snowball
  waves or traceroute targets instead of nodes, `seeds=` sets the egos of
  `"ego"` and `"star"`, `flyback=` the walks' return chance, and `jump=10`
  makes a walk jump to a random node after more than 10 steps that find
  nothing new (as many course notebooks' walks do). Where the
  chance that a node or edge is sampled is known (nodes, edges, star) it is
  stored in `inclusion`, for Horvitz-Thompson estimates. `tab=false` opens
  nothing and returns the sample's nodes and edges (`vs, es =
  sampleGraph(50, "nodes", tab=false)`), fast enough to repeat hundreds of
  times; `bestSample()` draws samples with each method and ranks them by
  how closely they keep the graph's degree, clustering, path length and
  component size distributions (1 minus the Kolmogorov-Smirnov distance,
  after Leskovec and Faloutsos 2006), without changing the graph;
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
  `end=` closes the observation; without it the last event closes it and
  isn't fitted, as in relevent), `fixed={term: value}` holds a
  coefficient, and the result carries AIC, AICc, BIC, the covariance
  matrix, each event's deviance residual and rank, and how often the
  likeliest pair was right (`fit["match"]`; per event, sender and receiver
  right, in `fit["matched"]`; among pairs tied as likeliest, the first in
  the graph's node order counts, as in relevent). `method="bpm"` gives the
  posterior mode under relevent's default prior (its `fit.method="BPM"`), which
  stays finite when a term separates the events. `simulateEvents(fit)` draws a
  new sequence, with `coef={"PSAB-BA": 0}` to knock a term out, node
  fields changed first for an intervention, or `prefix=` to continue
  observed events; given a list of terms and `coef=` it needs no data.
  `pShiftCount(time)` counts Gibson's participation shifts; as tsna's, a
  sender's events at the same time are one event to the group (A0, B0, X0).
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
- `diffuseValues(field, steps=3)`: spreads the known values of a field
  (None: unknown) for a few steps, every node, known ones included, moving
  halfway (`damping=0.5`) toward its neighbors' average each step
  (scikit-network's Diffusion). Few steps keep values local; many smooth
  them out. Stored in `diffused`.
- `walkDistance(v)`: the commute time (expected steps there and back) from
  v to every node, or `method="resistance"`, the effective resistance with
  each edge as a resistor of 1/weight. It counts every route, not just
  the shortest. Up to 5,000 connected nodes.
- `randomWalk(v, steps)`: the path of a random walk from v (a random node by
  default), a list of nodes; `method="metropolis"` moves to a neighbor of
  degree k' from degree k only with chance min(1, k / k'), so every node is
  visited equally often. `coverTime(runs=30)` is how many steps a walk takes
  to visit every node, and `stationaryDistribution()` stores the share of
  its time a long walk spends at each node (k / 2M) in `stationary`.

```{.python .norun}
makeFromSentences("story.txt")
for n in sorted(highest(pagerank, 5), key=lambda n: n.position): print(n.text)
makeFromText("story.txt", by="sentence")
harmonicScores(holmes, adler)             # which words lean to which character
diffuseValues(rating, steps=5)            # known ratings spread to their neighbors
walkDistance(photograph)
```

```python
path = randomWalk(steps=1000)
stationaryDistribution()
```

**Networks estimated from measurements.** These commands estimate a
network, or the traffic on one, from a table of numbers rather than a list
of ties:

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
  Two methods test each pair instead of shrinking: `method="correlation"`
  links pairs whose correlation is significant (Fisher's z test, with
  Benjamini-Hochberg q below `fdr=0.05`), and `method="partial1"` links a
  pair only when no single other variable explains its correlation away
  (first-order partial correlations, the largest p-value still
  significant); edges get `pvalue` and `qvalue`. With more variables than
  rows, as in gene expression (150 genes measured in 40 samples, say), use
  `method="mb"` (Meinshausen and Bühlmann: each variable regressed on the
  rest with the lasso, as R's huge does by default) or glasso with
  `select="stars"` (keep the edges that stay stable over subsamples; Liu,
  Roeder and Wasserman 2010) or `select="ric"` (mb's default: the least
  shrinking that keeps shuffled, unrelated data empty). GUESS's RIC follows
  huge's idea but not its exact numbers, so the chosen amount can differ a
  little from R's. `penalty=0.05` fixes the graphical lasso's penalty
  instead of choosing it (scikit-learn's `GraphicalLasso(alpha=0.05)` on
  standardized data). `method="mi"` weights every pair by its mutual
  information (in nats, each column cut into `bins=10` equal-width bins, or
  with `binning="quantile"` bins holding about as many rows each), which
  also sees relations that aren't straight lines.
- `tomogravity(loads, routing)`: how much traffic goes between each pair
  of places, estimated from the traffic counted on the links (network
  tomography; Zhang, Roughan, Duffield and Greenberg 2003, as R's
  networkTomography). It starts from the gravity model (i sends to j in
  proportion to all i sends times all j receives) and moves each flow as
  little as it can to fit the link counts, keeping every flow at 0 or more.
  `routing` has a row per link and a 0/1 column per origin-destination
  pair; the links must include those where traffic enters and leaves, so
  each place's totals are known. It returns the n × n flows as one list
  (1 to 1, 1 to 2, ...), or a list per time when `loads` has a row per
  time; `lam=` (0.01) is how much the gravity guess weighs against the
  counts.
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
  For reconstructing a network from the dynamics on it (one column per
  node, one row per step; several runs with `day="run", beep="step"`, as
  `saveRuns` writes them), these methods score ordered pairs a → b in
  one directed graph named after the method (`score`, and `weight` its
  size), to be ranked: `method="granger"` (how much a's last value shrinks
  the error in predicting b from b's own last value; log of the ratio of
  residual standard deviations), `"cgranger"` (conditional Granger: the
  same given every node's last value, so a common driver doesn't link the
  nodes it drives), `"lagged"` (the correlation of a with b's next value),
  `"lasso"` (L1 neighbourhood selection: b's next value regressed on every
  node's value by the lasso, the penalty chosen on the last 30% of each run;
  only nonzero coefficients become edges), `"te"` (transfer entropy, the same
  question in information terms, each column cut into two bins), and for
  +1/−1 states the couplings of a kinetic Ising model, `"mle"` (maximum
  likelihood) and `"tap"` (the Thouless-Anderson-Palmer formula), as in
  netrd. `voterLikelihood(file, noise=0.05)` gives the log-likelihood of a
  noisy voter-model series if the current graph is the network it ran on:
  the higher, the more likely the graph.

```{.python .norun}
makeFromTimeSeries("esm.csv", id="id", day="day", beep="beep", method="mlVAR")
use("between")
makeFromPartialCorrelations("phq9.csv", correlation="spearman")
networkStability()                        # edge intervals and CS coefficients
differenceTest(depressed, failure)        # is one really more central?
makeFromCoexpression("expression.csv")
eigengenes({"minutes": [0, 7, 14, 21]})   # one value per sample
makeFromPartialCorrelations("expression.csv", method="mb", select="stars")
makeFromTimeSeries("spins.csv", method="granger")   # one column per node
voterLikelihood("spins.csv", noise=0.05)  # of the current graph
```

```python
makeFromPartialCorrelations("phq9-nhanes.csv", method="partial1")   # NHANES's depression items
# every pair is linked: with 5068 people, even small correlations are significant
makeFromPartialCorrelations("phq9-nhanes.csv", method="correlation", fdr=0.01)
makeFromGDF("sample.gdf")
# two places, a and b; four links: a's traffic out, b's out, into a, into b
# columns: the flows a->a, a->b, b->a, b->b
tomogravity([60, 40, 70, 30], [[1, 1, 0, 0], [0, 0, 1, 1], [1, 0, 1, 0], [0, 1, 0, 1]])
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
  adjacency matrix; a list of rows, a numpy array or `adjacencyMatrix()`'s
  result works too), `makeFromFolder(".")` (your files as a tree).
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
the modularity. Like `louvainClusters`, each is unweighted unless `weight=`
names an edge field:

| command | method |
|---|---|
| `leidenClusters(resolution=1)` | Leiden: like Louvain, but every community is connected; `objective="CPM"` avoids modularity's resolution limit |
| `infomapClusters()` | Infomap: random-walk flow, best for directed graphs |
| `walktrapClusters(count)`, `fastGreedyClusters(count)` | hierarchies; `cutDendrogram(count)` re-cuts them into `count` groups |
| `parisClusters(count)`, `louvainHierarchy(depth=2)` | hierarchies too: Paris (Bonald et al. 2018) merges the groups with the most edges between them for their degrees, fast on large graphs; `louvainHierarchy` runs Louvain again inside each community |
| `labelPropagationClusters(field)` | very fast; given a field, spreads its values to the nodes without one |
| `eigenvectorClusters()`, `fluidClusters(count)`, `voronoiClusters()` | spectral; exactly `count` groups; around central nodes (the groups' `.seeds`) |
| `spinglassClusters()`, `optimalClusters()`, `cohesiveBlocks()` | small graphs: signed networks; the exact optimum; nested cohesive groups |
| `factions(count)` | UCINET's FACTIONS: exactly `count` groups as near as possible to cliques with no ties between them; prints the fit (correlation with that ideal) and the errors |
| `crowds()` | Moody's CROWDS (2001): starting groups from averaging random positions over neighbours, then node moves and merges that raise modularity; finds the number of groups itself |

`cutDendrogram(maxSize=20)` cuts the last of these hierarchies into
communities of at most 20 nodes. `dendrogramScore()` rates any hierarchy,
including `hierarchicalClusters()`'s, against the edges: Dasgupta's score
(1 = edges join low in the tree), `"cost"` for Dasgupta's cost, or `"tsd"`
for the tree sampling divergence (Charpentier & Bonald 2019), as
scikit-network computes them.

```python
makeFromGDF("sample.gdf")
leidenClusters()
leiden_class >> color
compareClusters(leiden_class, dept)
parisClusters()                            # field paris_class, cut where modularity is highest
cutDendrogram(maxSize=20)                  # no community over 20 nodes
dendrogramScore("tsd")
similarTo(v1)                              # nodes whose neighbors overlap v1's
predictLinks(5)                            # likely missing edges
predictLinks(pairs=[(v1, v2), (v3, v9)], method="pa")   # score chosen pairs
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
whether a pattern is more than chance (`degrees=false` moves edge ends at
random instead, so degrees change). The copy becomes the current graph, so
`rewire()` in a loop rewires the last copy each time, a chain; `use()` the
original before each call for draws that each start from it (each call
replaces the tab of the same name, so a loop leaves one copy).

`predictLinks(threshold=0.5)` keeps only pairs scoring at least 0.5
(`count=None` for all of them). With `add=true` each added edge stores its
score in the edge field `predicted` (`name=` another), so
`remove(predicted < 0.5)` drops weak predictions, `colorize(predicted)`
shows their strength, and real edges, which have no `predicted` value, are
left alone. Scores are on each method's own scale (Jaccard runs from 0 to 1;
the others grow with the number of shared neighbors), so a threshold fits
one method; `method="sbm"` scores are log probability ratios from a block
model (section 7.1, `sbmPosterior`). Edges added earlier count as real ties in a new prediction, and
`predictLinks` warns when there are some: `remove(predicted != None)`
first for a fresh start.

`evaluateLinks(method)` hides a share of the edges (`hide=0.1`), scores the
unlinked pairs from what's left, and reports the precision among the
top-scored pairs and the AUC: how often a hidden edge outscores a pair that
was never linked, counted over every such pair (ties count half), so it
doesn't change with what else you ask for. `roc()` (section 7.3) does the
same for any score. `method="pa"` (preferential attachment: degree times
degree) scores every pair, so it is limited to 3000 nodes and isn't part of
`"all"`. The result's `hidden` holds the hidden edges, for running a split
yourself: `predictLinks(pairs=...)` scores the pairs you give, linked or
not, in your order, ready for `roc(scores, labels, k=20)`.

`method="embedding"` (in both) learns instead of counting: node2vec vectors
(`embed`), a pair's features from them (their product coordinate by
coordinate, cosine similarity, squared distance), and a logistic regression
trained on the edges against as many random unlinked pairs, as Neo4j's link
prediction pipeline does. Its scores are probabilities. In `evaluateLinks`
the vectors come from the graph with the test edges already hidden, so they
can't leak in. On small, clustered graphs the neighbor counts often do as
well or better (Les Misérables: AUC 0.86 against Adamic-Adar's 0.88).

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
merges a → b and b → a into one undirected edge (`pairs=true` merges each
a → b with one b → a only, so two parallel streets stay two, as osmnx's
`to_undirected` does), `toDirected()` splits each
undirected edge into two directed ones, and `keepStrongest(k)` keeps only
each node's k strongest edges (a backbone for dense similarity networks).
`combineGraphs(other, how)` combines this graph with another tab by node
name: `"union"`, `"intersection"`, `"difference"` or `"multiply"` (the
matrix product, e.g. authors × papers times papers × papers); the result
opens in a new tab. Edges keep the fields of the graph they come from (with
a note when the other graph lacks some of this graph's edge fields). `joinGraphs(others, how)` joins one or more tabs and
keeps every graph's fields: `"parallel"` (the default) keeps each graph's
edges, so a tie in two graphs becomes two edges, tagged with their graph's
name in the field `graph` (`tag=` names it); `"disjoint"` puts the graphs
side by side with separate nodes (a clashing name gets " (graph)" added);
`"sum"` merges ties and adds up their weights, over any number of graphs.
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
| `exportSVG("g.svg")` | the whole graph as vector graphics. A script run outside the app (python, Jupyter) has no browser to draw it, so GUESS writes a plain SVG itself from the fields (shapes, colors, labels, arrows, bends, layout guides; no legends, hulls or drawings); PNG and PDF need the app |
| `figure("fig.pdf", width=3.5, legends="right")` | the whole graph at a printed size for a paper (PDF, SVG, PNG or JPEG, by the ending), legends beside it (below) |
| `printFigure()` | prints the graph and its legends (*File → Print…*, Cmd+P) |
| `exportGDF("g.gdf")`, `exportGEXF(...)`, `exportGraphML(...)`, `exportGML(...)`, `exportDOT(...)`, `exportCSV(...)` | the graph and its fields |
| `exportXGMML("g.xgmml")`, `exportExcel("g.xlsx")`, `exportVNA("g.vna")`, `exportTLP("g.tlp")` | the graph, its fields, positions, colors and sizes, for Cytoscape, Excel, NetDraw and Tulip. NetDraw ties are directed, so an undirected edge is written both ways, and a file where every tie has its reverse reads back undirected; Tulip files keep the names and which edges are undirected |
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
| `saveSession("s.guess")` | everything: graph, fields, states, styles, legends, hulls, view, slides, and the console's log |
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

`isIsomorphic("other")` asks whether the current graph and another tab's
have the same shape: whether the nodes of one can be renamed to give exactly
the edges of the other (R's `isomorphic`). Direction counts; fields,
self-loops and repeated edges don't.

```python
newGraph("ring")
makeLattice(12, circular=true)            # a ring of 12
newGraph("world")
makeWattsStrogatz(12, 2, 0)               # a small world with nothing rewired
isIsomorphic("ring")                      # true: the same ring
use("office")
closeGraph("ring")
closeGraph("world")
```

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

In the console, `saveState('before')` also puts a small picture of the network
as saved into the log, with the state's name under it; clicking the picture
loads the state again (as a new command, so `undo()` takes it back). Saving
the state again replaces its older pictures. `saveState('before');` (with a `;`)
saves without the picture, and states saved by scripts or by other commands
show none. `snapshot()` puts a picture of the network as it is now into the
log; `snapshot('before')` also saves the state, so its picture loads it,
and `snapshot(live=true)` draws it so pointing at a node in it picks out the
same node in the graph. `snapshot(view=true)` shows only what the graph view
shows: zoom in on a region first and the picture is that region, in the view's
shape (with a name, the whole state is still saved). Pictures are drawn in the
graph's colors; the × on a picture removes it (a saved state stays).

`renameState('before', 'start')` renames a state and `deleteState('start')`
deletes one; `undo()` takes either back. The *Variables* panel lists the saved
states with a small picture of each and buttons to morph to, load, rename or
delete them.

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
network). Each state shows only what is there at its time. The states start
at the first time and end at the last; `start=` and `end=` set them
yourself, so `start=0, step=12, window=12` gives the slices (0, 12],
(12, 24], ... whatever the first event's time.

```{.python .norun}
makeSnapshots(year, step=1)              # a state per year, growing
makeSnapshots(day, step=7, window=7, start=0, end=70)   # weekly slices from day 0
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
- `isActive(e, onset, terminus)` asks whether a node or edge is on at a
  time, or over the spell [onset, terminus) (networkDynamic's `is.active`);
  `rule="all"` asks whether it is on throughout. An element without ranges
  is always on. Given a set or list, it answers for each.
- `addTimed(v1, "status", "ill", (3, 8))` gives a field a value for a
  time (networkDynamic's time-varying attributes): `showTime` and
  `makeSnapshots` set the field to the value in force (the field's default
  outside), over a window the earliest one (`rule="latest"` the latest,
  `rule="all"` only one lasting all of it); `getTimed(v1, "status", 5)`
  reads it.
- `temporalReach(v1)`, `temporalPath` and `temporalCentrality` without a
  time field travel over spells (tsna's tPath and tReach): `stepTime=` is
  how long each hop takes, `backward=true` finds who could have reached
  `v1` in time, and `plotTransmission()` draws the last reach as a
  transmission timeline.
- `simulateTERGM(..., ranges=true)` and `simulateEGP(..., ranges=true)`
  write a simulated history as spells; `spread(seeds, "SIS",
  ranges=true)` then runs an epidemic on it, step t passing infection only
  along the edges on at time t (EpiModel's `netsim`; for an act rate a
  per step use `beta = 1 - (1 - p)**a`).
- `makeFromSpells("edges.csv", "nodes.csv")` reads a spell table, a row
  per spell with onset, terminus, tail and head (networkDynamic's
  `as.data.frame`; vertex spells with `vertex.id`; columns with other names
  are taken by position, in that order); other columns become
  time-varying values. `spellTable(filename="spells.csv")` writes one.
  `makeFromWaves(["w1", "w2", "w3"])` combines saved states or files into
  one network, wave k the spell [k, k + 1), as `networkDynamic(network.list=)`
  (`directed=true` for wave files that don't say). `tergm(...)` and
  `saom(...)` then read its waves without saved states.

```python
spellDurations("nodes")          # v1 is on 1..5, v2 at 3 and over 7..9
addTimed(v1, "status", "ill", (3, 8))
getTimed(v1, "status", 5)        # "ill"
isActive(v1, 2)                  # true
isActive(v2, 4, 8)               # true: on at 7
isActive(v2, 4, 8, rule="all")   # false: off at 4
```

```{.python .norun}
makeSnapshots(step=1, window=3)  # ndtv's slice.par(interval=1, aggregate.dur=3)
makeSnapshots(step=5, window=5, prefix="w5_")   # states w5_0, w5_5, ... kept beside the others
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

New shapes don't replace the ones already drawn. When shapes from before
are still shown, the console says how many, with a **Remove them** link
that removes just those (end the line with `;` to skip the note).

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

`"map"` draws each group as a country on a map (GMap, Gansner, Hu and
Kobourov, 2010): the part of the drawing nearer to its nodes than to any
other node, out to about the layout's spacing between nodes (plus
`padding`). Neighbouring groups meet along shared borders and empty space
stays empty, so `encircleBy(louvain_class, "map")` turns a clustered layout
into a map of its communities. `"line"` draws a LineSet (Alper, Henry Riche
and others, 2011): a smooth band threaded through the group's nodes in a
short route, `padding` wide on each side. Lines cross rather than cover
each other, so they suit groups that overlap or are spread out:

```python
encircleBy(dept, "map")
removeConvexHulls()
encircle(dept == 'dept1', "line")
encircle(dept == 'dept2', "line")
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
- When labels are shown on a graph with up to 300 of them, GUESS places them
  for you: a short `optimizeLabels` search when they appear, and again when
  a layout or a node drag stops. It moves labels at the default `right`
  without changing `labelpos`, so saved sessions keep what you set, and
  exports draw the placed labels. `autoPlaceLabels(false)` turns it off;
  while `hideOverlappingLabels()` is on, that decides alone.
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
| | Code ligatures | draw `->`, `<->`, `>=`, `!=` as single symbols in fonts that have them, the edge operators `+>` `<+` `<+>` `/>` `</` `</>` as ⥅ ⥆ ↔ with a plus, ↛ ↚ ↮, and `&` `\|` `~` `>>` `>/>` as ∩ ∪ ¬ ↦ ⇸ (the text stays as typed); on by default |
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
| View → Hover lines | while hovering, also draw lines joining the names in the console output, and chart marks (bars, slices, dots, ribbons), to their nodes and edges in the graph (off until you turn it on; remembered; holding Shift shows them while it is held). Pointing at a bar joins it to its nodes; pointing at a node joins it to the bar that holds it. Lines sharing an end are bundled; Edit → Settings → Appearance → Hover lines sets bundling, the line (dashed, dotted, solid, dash-dot), its width and color |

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
| **Hide** | fold the cell to one muted line and leave it out of the report. It stays in `history()`, `saveHistory()` and the notebook, so a replay of the session still runs it; click the line to show it again |
| **Delete** (a `%md` note) | remove the note from the console and the exports |
| `[n]` | click to hide the output, again to fold the cell to one muted line (to keep the console tidy), and again to open it; clicking a folded line also opens it. Hover it to highlight everything that cell changed |
| Cmd/Ctrl-drag into the input | carry something to the code as you write it: a node, edge or shape on the display (or the selection, from an empty spot), a node or set in a cell's output, a legend row, a chart's bar or point, or a cell's code (the part selected in it, else all of it). It drops where you let go, as the node's name, the set's query, or a new variable for a large set; Esc cancels. Alt-click inserts the same at the caret |
| `;` at the end of a line | don't print its value, nor the routine notes of the commands it runs (`louvainClusters();`, `makeUMAN(...);` in a loop). Warnings, `note:` advisories, results the command prints, errors and your own `print()` still show |

*Edit → Settings → Console → Vim keys* switches the editor to vim bindings.

**Long output.** Within a cell's output, repeated lines show once with a count
(`… ×200`), and a run of lines that differ only in their numbers shows its first
line and "… 199 similar lines"; click either to see them all. A line of another
kind ends the run, so a warning in the middle stands out. *Copy output* copies
every line. In a cell of several lines where more than one line prints, each
output block has its line's number beside it (`3│`); pointing at the output
highlights its line of code, and the other way round.

A routine note is a line that reports what a command just did and asks nothing
of you: "generated makeUMAN: 18 nodes, 61 edges", "loaded 402 nodes …", "wrote
graph.html". A trailing `;` hides those. Anything you should read (a warning, a
`note:` that something was approximated, skipped or left out, a result) always
shows.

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

A model fit (`ergm`, `saom`, `bergm`, `ergmm`, `qapRegression`,
`relationalEvents`, ...) piped to `>> table`, or given to `table(fit)`,
prints a row per parameter with the same columns whatever the model:
`effect`, `estimate`, `se`, `z` or `t`, `p`, then `lower` and `upper`
where the method gives an interval, then the method's own (`tratio` for
SAOM convergence, say). `compareModels([m1, m2], names=["base", "full"])` puts
several fits side by side, a row per effect, with n, log-likelihood, AIC
and BIC below where the fits have them.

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
available, as the author chooses). *Help → Example apps* has four: one
for each of the biology, infrastructure and epidemiology cookbooks, and the
ERGM Workbench (section 7.7); their source is in `web/public/apps/`.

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
slides, groups, the other graph tabs and the view, with the console's
cells, `%md` notes, output and pictures. Opening the file restores it and
shows that log again, marked as saved and not run again (a picture of a
saved state still loads it). The browser keeps the same log with its
autosave, so a reload brings it back too. Python variables aren't saved. If you need them, save your
history as a script.

**Two windows.** Every GUESS window or tab in the same browser autosaves to
the same place, so only the last one to save is kept, and a reload brings
back whichever window saved last. When GUESS notices another window (one
opened alongside it, or one that has saved since this one did), the console
says so, once. The note's *Stop autosaving in this window* button turns
autosave off for that tab alone, until the tab is closed (a reload keeps it
off); the other window carries on autosaving. To keep both windows' work,
save each with *File → Save*.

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

Code from R often uses R's color names (`"grey66"`, `"firebrick3"`).
`colorNames("r")` loads R's 657 `colors()` names and `colorNames("default")`
drops them again; *Settings → Console → R color names* loads them every
time GUESS starts. The 38 names in both with different colors (`gray`,
`orange`, `purple`, `goldenrod` ...) take R's colors in R mode and GUESS's
again after `colorNames("default")`; nodes and edges colored by such a name
change with them, and exported files write them as `"r,g,b"` in the current
mode. A new name is usable without quotes unless a field, command or
variable of yours has that name, and a color set by one is stored as
`"r,g,b"`, so exported files read anywhere; a saved session keeps the names
and remembers the mode.

<!-- COLOR-TABLE -->

# Appendix B. Gython and Python 3

Gython is Python 3 with these additions:

| addition | meaning |
|---|---|
| `field == value` (and `!=`, `<`, `>`, `<=`, `>=`, `like`) | a query: the set of matching nodes or edges |
| `3 < field < 6`, `field in (a, b)` | the matching set (Python would give a bool or the wrong set) |
| `set.field = value` | sets the field on every member |
| `x.set(field=value, ...)` | sets several fields on a node, edge or set; gives back x |
| `set.field.avg` (`.sum`, `.min`, `.max`, `.median`) | summaries of the members' values |
| `a & b`, `a \| b`, `~a`; `a and b`, `a or b`, `not a` | intersection, union and complement of sets, drawn as ∩ ∪ ¬ in the editor (in an `if` test, `and`/`or`/`not` are plain Python; `~` on a number is Python's) |
| `print(f"... {node} ...")` | the nodes and edges in an f-string stay linked in the output |
| `->`, `<-`, `<->`, `-`, `?` | edges between nodes or sets |
| `a -(freq > 100)- b`, `-(…)->`, `<-(…)-`, `-(…)?` | the same, keeping only the edges that match the query in the middle |
| `+>`, `<+`, `<+>`; `/>`, `</`, `</>` | add edges between nodes or sets; remove what `->`, `<-`, `<->` find |
| `Node rcontains x`, `roverlaps`, `rcontained` | range queries |
| `field['state']` | values in a saved state |
| `true`, `false` | the same as `True`, `False` |
| `field >> channel` (`color`, `size`, `width`, `shape`, `label`, `labelsize`, `border`, `linestyle`, `edgemark`, `hull`, `bundle`, `x`, `y`) | shows a field on a visual channel (`dept >> color`, `degree >> size(5, 40)`); `>>` is drawn as ↦ |
| `field >/> channel` | resets what `field >> channel` did: the default look, and the field's legends go (`dept >/> color`); drawn as ⇸ |
| `x >> table` (`summary`, `count`, `plain`, `folded`, `list`, `gallery`, or your own function) | shows `x` in that format; after a query it applies to the whole query (`dept == 'd1' >> table`). Otherwise `>>` is Python's shift |
| `x >> table(docked=true)` | opens the data table with just those nodes or edges |
| `[degree, pagerank] >> table` | every node, with just those columns (`docked=true` for the data table) |
| `x >> select`, `x >> exportCSV("x.csv")` | any command after `>>` runs on `x`: `select(x)`; an export writes just `x` |
| `x >> a >> b` | `b` gets what `a` passes on: a format's value, a command's result, or `x` when the command returns nothing |
| `x >> heatmap` (`barchart`, `linechart`, `scatterplot`, `histogram`) | draws `x` as a chart under the cell instead of printing it (`inline=false` puts it in the dock) |
| `x >> table["a", "b"]`, `x >> scatterplot[x, y]` | square brackets after a format pick the columns, the same as `table("a", "b")` |
| a trailing `;` | hides the echo of the line's value and its commands' routine notes (`louvainClusters();`) |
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
but not in `b`, use `a.difference(b)`, `a & ~b` or `a & (not b)`.

With code ligatures on (Settings), the editor draws the operators as
symbols: `->` →, `<->` ↔, `+>` ⥅, `/>` ↛, `&` ∩, `\|` ∪, `~` ¬, `>>` ↦, `>/>` ⇸. The
text stays as typed, so copying code gives plain ASCII.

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

<!-- API-REFERENCE -->
