---
title: "The GUESS Kitchen"
subtitle: "Basic recipes for every GUESS cookbook: getting data in, cleaning it, asking questions, measuring, finding structure, drawing and sharing"
---

# About these cookbooks

Each "GUESS for X" cookbook is a set of short recipes for one field. This
one, the Kitchen, holds what they all share. The field books link back here
instead of repeating it.

Every recipe has the same parts:

- **You have / you want**: the situation and the goal, so you can tell
  quickly whether the recipe is the one you need.
- **Ingredients**: the data and commands it uses.
- **Steps**: code to type into the GUESS console (or paste, then
  Shift+Enter). Each recipe starts from scratch and loads its own data.
- **How it works**: what the commands did, and what the result means.
- **Variations** and **pitfalls**: related tasks, and where the method misleads.

Each recipe title ends with its level, one segment filled per step:
*Basic*\ [Basic]{.level}, *Intermediate*\ [Intermediate]{.level} or
*Advanced*\ [Advanced]{.level}. The data files
named in the steps are in the cookbooks' `data` folder. Open them with
*File → Open* (or drag them onto the page) and GUESS keeps a copy, so
`makeFromGDF("karate.gdf")` finds it afterward. `sample.gdf` is the graph
GUESS opens with.

Every code sample in these books is run by the build, so if a recipe doesn't
work as printed, that's a bug: please report it.

# Getting data in

## Open a network file [Basic]{.level}

**You have** a network saved by another tool. **You want** it in GUESS.

::: ingredients
**Ingredients:** `karate.gdf` · `makeFromGDF` and friends
:::

```python
makeFromGDF("karate.gdf")
```

**How it works.** Each format has its own loader. All of them replace the
current graph, turn the file's attributes into fields, and keep the file's
positions if it has them:

| format | command |
|---|---|
| GDF (GUESS, GUESS 2006) | `makeFromGDF` |
| GraphML (yEd, Cytoscape, networkx) | `makeFromGraphML` |
| GEXF (Gephi) | `makeFromGEXF` |
| GML | `makeFromGML` |
| DOT (Graphviz) | `makeFromDOT` |
| Pajek `.net` | `makeFromPajek` |
| UCINET DL | `makeFromDL` |
| CSV / TSV | `makeFromCSV` (next recipe) |
| Excel `.xlsx` | `makeFromExcel` |
| Cytoscape: SIF, Cytoscape.js JSON, CX / CX2, XGMML, session `.cys`, nested networks | `makeFromSIF`, `makeFromCYJS`, `makeFromCX`, `makeFromXGMML`, `makeFromCYS`, `makeFromNNF` |
| Biology: PSI-MI TAB and XML, SBML, BioPAX, KEGG, WikiPathways | `makeFromMITAB`, `makeFromPSIMI`, `makeFromSBML`, `makeFromBioPAX`, `makeFromKGML`, `makeFromGPML` |
| RDF (Turtle, N-Triples, RDF/XML) | `makeFromRDF` |

`makeFromFile` picks the loader for you: from the extension, or from the
content when the extension doesn't say (`.xml`, `.txt`, `.json`), and
*File → Open* and dropping a file use it. In a script,
`makeFromURL("https://…/graph.gexf")` downloads and opens a file in one step.
`exportCYJS("g.cyjs")` writes a file Cytoscape opens.

**Variations.** `makeSample()` lists the classic networks GUESS has built in
(the karate club, *Les Misérables*, Florentine families, Davis's southern
women…). `makeSample("karate")` opens one without a file.

## Build a network from a spreadsheet [Basic]{.level}

**You have** a table of who is linked to whom. **You want** a network.

::: ingredients
**Ingredients:** `friends.csv` (columns Source, Target, Weight) · `makeFromCSV`
:::

```python
makeFromCSV("friends.csv")
getEdgeSchema()
```

**How it works.** A CSV whose first two columns are named Source and Target
(as Gephi expects) is read as an edge table: one row per edge, and every
other column becomes an edge field (`weight` here). A first row of node
names and a first column of the same names is read as an adjacency matrix
instead. Edges are undirected unless the table has a Type column saying
`Directed`, or you pass `directed=true`.

**Pitfalls.** Spreadsheets often list a tie once in each direction, or repeat
it per contact. Here, `ana,ben` appears three times. See *Merge duplicate
edges into weights*.

## Add attributes from a second table [Basic]{.level}

**You have** a network, plus a spreadsheet of facts about the nodes (age,
team, gene expression…). **You want** those facts as node fields.

::: ingredients
**Ingredients:** `friends.csv` · `friends-nodes.csv` (columns Id, team, age)
:::

```python
makeFromCSV("friends.csv")
makeFromCSV("friends-nodes.csv")
ana.team, ana.age
```

**How it works.** Opening a CSV with an `Id` column but no Source/Target
doesn't replace the graph. It adds the columns to the nodes whose names
match the Id, and creates nodes for Ids that aren't in the network yet
(`ivy`, who has no ties). Numbers become numeric fields, so `age > 30` works
straight away.

**Variations.** `makeFromCSV("edges.csv", "nodes.csv")` reads both tables at
once.

## Bring in a networkx or igraph graph [Intermediate]{.level}

**You have** a graph built in Python, or want an algorithm GUESS doesn't
have. **You want** to move between GUESS and networkx.

::: ingredients
**Ingredients:** `toNetworkX` · `fromNetworkX` · `setField`
:::

```python
makeFromGDF("karate.gdf")
import networkx as nx
G = toNetworkX()
setField(nx.load_centrality(G), "load")
sortBy(load)[-3:]
```

**How it works.** `toNetworkX()` hands you the current graph with every
field as an attribute. `setField(result, "name")` stores what a networkx
function returns: a dict of node values becomes a node field, a dict of
node pairs becomes an edge field, and a list of node sets (communities)
becomes a field holding each node's group number. `fromNetworkX(G)` goes
the other way and replaces the graph.

## Open data from a GraphQL service [Intermediate]{.level}

**You have** a web service with a GraphQL API (many have one: code hosts,
biology databases, catalogs). **You want** what a query returns as a network.

::: ingredients
**Ingredients:** an internet connection · `makeFromGraphQL` · `makeFromGraphQLSchema` · `project`
:::

```{.python .norun}
q = """{ episodes(page: 1) {
          results { id __typename name episode
            characters { id __typename name species status } } } }"""
makeFromGraphQL(q, "https://rickandmortyapi.com/graphql")
cast = project(kind, "Character")
degree >> size(4, 30)
species >> color
forceAtlas2Layout()
```

**How it works.** A GraphQL answer is nested data shaped like the query,
and `makeFromGraphQL(query, endpoint)` reads it with one rule. Every object
that has an `id` becomes a node, its plain values become fields, and each
object or list inside it becomes an edge whose `field` is the name it came
under. Here each episode is linked to the characters in it. Asking for
`__typename` fills the node field `kind` (`Episode` or `Character`), which
is what `project` needs to turn the two-mode network into one of
characters, linked when they appear in the same episode. This test service
(about a cartoon) needs no login, and its first page holds 20 episodes and
338 characters.

Objects without an `id` add their values to the node above them, with the
field name in front: `owner { login }` becomes the field `owner_login`. One
exception: an object without an `id` that wraps exactly one object with an
`id`, such as `edges { role node { ... } }`, describes a link, so its
values go on that edge. Values named like GUESS's own fields (`x`, `size`,
`color`) get a trailing `_`. `token=` sends a login token, and `graphql(query,
endpoint)` returns the answer as Python data without building a graph.

**Variations.** To see what a service can be asked for, map it:
`makeFromGraphQLSchema(endpoint)` makes a node for each type and an edge for
each field that leads to another type (`many` is true for lists). Some
servers refuse the full description of their types, as this one does, and
the map then leaves out list and required fields.

To build a query by pointing and clicking, open the service in a GraphQL
explorer. Altair GraphQL Client (web.altairgraphql.dev, open source; not the
Altair charting library) and Apollo Sandbox
(studio.apollographql.com/sandbox/explorer) work with any service, and many
services have their own: GitLab's is at gitlab.com/-/graphql-explorer.
Explorers build queries without `id` and `__typename`, so add them to every
object you want as a node before passing the query to `makeFromGraphQL`.

**Pitfalls.** You get only what you ask for: a node needs `id` in the
query, and lists come one page at a time (`page:`, `first:` or `perPage:`,
depending on the service). The browser can reach a service only if it
allows requests from web pages (CORS), and busy services limit how much
one query may fetch.

## Countries that share a language [Basic]{.level}

**You want** a small, clean two-mode network to practice on: countries and
the languages spoken in them.

::: ingredients
**Ingredients:** an internet connection · `makeFromGraphQL` · `project` · `leidenClusters`
:::

```{.python .norun}
q = """{ countries { id: code __typename name
          continent { name }
          languages { id: code __typename name } } }"""
makeFromGraphQL(q, "https://countries.trevorblades.com/")
byLanguage = project(kind, "Country")
removeDisconnected()
leidenClusters()
leiden_class >> color
```

**How it works.** This public service lists 250 countries and territories
with their continents and languages. Its objects have a `code` but no `id`,
so the query renames one to the other (`id: code`), a GraphQL alias, and
`makeFromGraphQL` then makes them nodes. The continent has no `id` and
becomes the field `continent_name`. The two-mode network has 250 countries
and 114 languages, with English spoken in 90 of them.

`project` links countries that share a language, and `removeDisconnected`
keeps the 220 joined to the rest: Japan, with a language of its own, drops
out. `leidenClusters` finds the language worlds: English-speaking (78),
French with German and Dutch (54, held together by Belgium, Switzerland and
Luxembourg), Spanish (24), Arabic (21), and a group where Macao links the
Portuguese-speaking countries to China.

**Pitfalls.** The service records official and main languages, not every
language spoken, so India and Nigeria look far less multilingual than they
are. Territories (Bouvet Island, Aruba) count as countries here.

# Cleaning

## Merge duplicate edges into weights [Basic]{.level}

**You have** the same tie listed many times. **You want** one edge per pair,
weighted by how often (or how much) it occurred.

::: ingredients
**Ingredients:** `friends.csv` · `simplify`
:::

```python
makeFromCSV("friends.csv")
simplify()
(ana <-> ben).weight
```

**How it works.** `simplify()` merges edges joining the same two nodes (in
the same direction, for directed edges) and adds up their weights. It also
removes self-loops (`fay` to `fay`). `combine="max"`, `"mean"`, `"min"` or
`"first"` combine weights differently. It's one undo step.

## Drop isolates and keep the main component [Basic]{.level}

**You have** a network with stray nodes and small fragments. **You want** to
analyze the connected core.

::: ingredients
**Ingredients:** `friends.csv`, `friends-nodes.csv` · `giantComponent` · `removeDisconnected`
:::

```python
makeFromCSV("friends.csv"); makeFromCSV("friends-nodes.csv"); simplify()
removeDisconnected();               # ivy, who has no ties
showOnly(giantComponent())          # hide gus and hal's pair
```

**How it works.** `removeDisconnected()` deletes nodes with no edges and
returns them. `giantComponent()` is the largest connected piece.
`showOnly` hides the rest without deleting it (`showAll()` brings it back),
while `remove(g.nodes - giantComponent())` deletes it.

**Pitfalls.** Measures like closeness and average path length are only
meaningful within a component. Decide whether fragments are noise or
findings before you drop them.

## Work on a sample of a big network [Intermediate]{.level}

**You have** a network too big to draw or to measure quickly. **You want** a
smaller piece that still looks like it.

```python
makeFromGDF("world-airports.gdf")
sampleGraph(300)                          # forest fire: keeps clusters together
use("main")
sampleGraph(300, method="nodes")          # 300 airports at random
```

**How it works.** `sampleGraph(n)` opens a sample of about n nodes in a new
tab, with their fields, positions and look, and prints a table comparing
it with the whole (`use("main")` goes back). How you sample decides what
survives (Leskovec and Faloutsos, 2006). The default, *forest fire*, starts
at a random node and burns outwards along a few of each reached node's
links, keeping the edges among the burned nodes. From the 3,257 airports
it keeps 300 in two pieces, with clustering 0.60 (the whole has 0.49): the
regional clusters survive, though the sample is denser (18.9 routes per
airport against 11.6), because the fire reaches hubs early. Picking 300
airports at random keeps 145 routes in 202 pieces: almost all structure is
lost. `method="randomwalk"` also keeps clusters together; `"edges"` favors
hubs.

**Pitfalls.** No sample keeps everything. Check the measures you care about
on two or three samples (`seed=`) and methods before trusting one.

## Make, rename and fill fields [Basic]{.level}

**You have** values to store or derive. **You want** them as fields you can
query, color and size by.

```python
makeFromGDF("sample.gdf")
addNodeField("senior", BOOLEAN, false)
(dept == "dept4").senior = true
addEdgeField("heavy", BOOLEAN, false)
(freq > 50).heavy = true
getNodeSchema()
```

**How it works.** `addNodeField(name, type, default)` and `addEdgeField`
create a field with a default value. Assigning to a set (`(… ).senior =
true`) sets it on every member. The types are `VARCHAR` (text), `INTEGER`,
`DOUBLE`, `BOOLEAN`. A function sets each member from its own values:
`g.nodes.senior = lambda n: n.degree > 5`.

**Pitfalls.** Field, node and color names are reserved, so they can't
be used as variable names. `x = 5` is an error because `x` is the field
holding each node's position, and so are `size`, `color`, `label` and your
own fields' names. Pick another name (`xs = …`).

# Asking questions

## Select by value [Basic]{.level}

**You have** a field. **You want** the nodes or edges that match.

```python
makeFromGDF("sample.gdf")
dept4 = (dept == "dept4")
busy = (freq > 100)
dept.find("dept9")                 # the same as dept == "dept9"
(dept like "dept1%") >> table      # SQL patterns: % any run, _ one character
len(dept4), len(busy)
```

**How it works.** In GUESS, comparing a field with a value doesn't give
`True`/`False`; it gives the set of matching elements. Sets can be colored,
hidden, counted or passed to any command. `field.find(value)` is a
plain-method spelling of `field == value`.

## Combine and subtract sets [Basic]{.level}

```python
makeFromGDF("sample.gdf")
a = (dept == "dept4")
b = (degree > 5)
(a & b).color = red                 # in dept4 and well connected
(a | b).size = 20                   # either
a.difference(b).color = orange      # in dept4 but not well connected
```

**How it works.** `&` is intersection and `|` union, and `.difference()`
removes members. They work on any GUESS sets, including edges. Assigning a
field on a set assigns it on every member.

**Pitfalls.** Between sets of nodes, `-` doesn't subtract: `a - b` is the
*edges* joining `a` and `b` (see the next recipe). Use `.difference()`.

## Find the edges between groups [Basic]{.level}

**You want** the ties linking two sets of nodes, or the ties of one node.

```python
makeFromGDF("sample.gdf")
a = (dept == "dept4"); b = (dept == "dept9")
(a <-> b).color = red               # edges between the two departments (also a - b)
(v1 -> g.nodes).width = 4            # v1's outgoing edges
interEdges(dept).color = gray        # every edge that crosses departments
```

**How it works.** `->`, `<-` and `<->` between nodes or sets give the
edges in that direction (`<->` either way). `interEdges(field)` and
`intraEdges(field)` give the edges that cross between values of a field or
stay within one.

## Rank and group [Basic]{.level}

```python
makeFromGDF("sample.gdf")
sortBy(betweenness)[-5:]                    # the top five
[(grp[0].dept, len(grp)) for grp in groupBy(dept)]
dept.distinct                               # every value once
table(dept == "dept4")                      # look at them in the data table
```

**How it works.** `sortBy(field)` sorts ascending, so the largest values
are at the end. `groupBy(field)` returns one set per value, and
`groupAndSortBy` orders the groups by size. `table(seq)` opens the data
table on just those rows, where you can sort columns and edit values.

# Measuring

## Size, density and the usual summary [Basic]{.level}

```python
makeFromGDF("karate.gdf")
graphStats()
```

**How it works.** `graphStats()` prints the measures most papers report:
nodes, edges, density, mean degree, components, diameter, average path
length, average clustering, transitivity and degree assortativity (plus
reciprocity for directed graphs). Each is also a command on its own
(`density()`, `diameter()`, `transitivity()`…).

## Who is central? [Basic]{.level}

**You want** to find the important nodes, and to know which kind of
important you mean.

```python
makeFromGDF("karate.gdf")
frLayout()
betweenness >> size(8, 40)
closeness >> color(yellow, red)
labelBy(label)
```

![Karate club members sized by betweenness and colored by closeness](img/core-centrality.png)

**How it works.** These centrality fields are computed the first time you
use them:

| field | high when a node… |
|---|---|
| `degree`, `indegree`, `outdegree` | has many ties |
| `strength` | has heavy ties (sum of weights) |
| `betweenness` | lies on many shortest paths: a broker or gatekeeper |
| `closeness`, `harmonic` | is few steps from everyone (`harmonic` copes with fragments) |
| `eigenvector` | is tied to nodes that are themselves well tied |
| `pagerank` | is pointed to by important nodes (directed) |
| `hub`, `authority` | points to good authorities / is pointed to by good hubs |
| `constraint`, `effsize` | spans structural holes (Burt): low constraint = broker |
| `coreness` | sits in a deep k-core |

**Pitfalls.** Centralities disagree, and the disagreement is informative: a
node with low degree but high betweenness is a bridge between groups. Don't
report "the most central" node without saying which measure.

**See also.** [*SNA: Which kind of central?*](GUESS-for-sna.html#which-kind-of-central-basic) and [*Infrastructure: Hubs are not the same as bridges*](GUESS-for-infrastructure.html#hubs-are-not-the-same-as-bridges-intermediate).

## Look at distributions [Basic]{.level}

```python
makeFromGDF("lesmis.gdf")
plotHistogram(degree)
plotDistrib(betweenness)
```

**How it works.** `plotHistogram(field)` counts values in bins.
`plotDistrib(field)` plots each node's value in rank order, which makes
heavy tails (a few hubs, many small nodes) obvious. The charts appear in a
panel and can be saved as images.

## Scatter two measures [Basic]{.level}

**You want** to see how two measures go together: are the best-connected
characters also the ones on most shortest paths?

```python
makeFromGDF("lesmis.gdf")
plotScatter(degree, betweenness)                            # one dot per node
plotScatter(degree, ends=true, line=[(1, 1), (36, 36)])     # degree at both ends of every edge
```

![Betweenness against degree in Les Misérables](img/app-core-scatter.png)

**How it works.** `plotScatter(x, y)` draws one dot per node (or edge, for
edge fields) in the element's own color. Pointing at a dot highlights its
node in the graph, and clicking selects it, so the outliers are a click
away: here, characters with modest degree but high betweenness are the
brokers between parts of the story. `plotScatter(field, ends=true)` plots
the value at one end of every edge against the other end (both ways round
for undirected edges). Dots near the diagonal mean like links to like,
which is what `assortativity(field)` measures. `line=` adds a dashed
reference line, `log=true` (or `logX=`, `logY=`) uses log axes, and
`xrange=`/`yrange=` fix the axes.

**Pitfalls.** Many dots on top of each other look like one: use log axes for
heavy-tailed measures, or color the nodes first (`colorize(...)`) so the
dots carry a third variable.

## Fit a power law [Intermediate]{.level}

**You want** to know whether a degree distribution has a power-law tail,
p(k) ∝ k^−α, and what α is.

```python
makeFromGDF("polblogs-sample.gdf")
plotFrequency(degree, cumulative=true, log=true, fit=true)
fitPowerLaw(degree)                       # {'alpha': ..., 'sigma': ..., 'kmin': ..., 'n': ..., 'ks': ...}
```

![The cumulative degree distribution of 600 political blogs, with a fitted power law](img/app-core-power-law.png)

```python
import csv
rows = list(csv.DictReader(open("degree-sequences.csv")))
internet = [int(r["degree"]) for r in rows if r["network"].startswith("Internet")
            for _ in range(int(r["count"]))]
fitPowerLaw(internet)                     # the whole 2006 Internet: alpha about 2.08, from k = 5
```

**How it works.** `plotFrequency(field, cumulative=true, log=true)` plots
the share of nodes with at least each degree, which is much less noisy in
the tail than a histogram. `fit=true` adds the fitted power law as a dashed
line. `fitPowerLaw` estimates α by maximum likelihood (not by drawing a
line through the log-log plot, which is biased) and gives its standard
error `sigma`. Unless you pass `kmin=`, it chooses where the tail starts
by the Kolmogorov–Smirnov method; `n` is how many values the fit used. It
also takes a plain list of numbers, as for the Internet's 22,963 degrees in
`degree-sequences.csv`, a network too big to draw.

**Pitfalls.**

- A tail of a few dozen nodes can't establish a power law: look at `n` and
  `sigma` before quoting α.
- A small KS distance doesn't rule out other heavy tails, such as an
  exponential or log-normal one; compare them before claiming a power law.
- Some growth models give a power law in k + a rather than k (Price's model,
  for one). `fitPowerLaw(degree, shift=a)` fits that form; fitting k
  directly then reads too low.

**See also.** [*Text: Cumulative advantage*](GUESS-for-text.html#cumulative-advantage-intermediate).

## Charts of your own with Altair [Intermediate]{.level}

**You want** a chart GUESS has no command for, such as one measure plotted
against another, and you want it linked to the graph like the built-in charts.

::: ingredients
**Ingredients:** `lesmis.gdf` · `nodeData` · Altair (`alt`)
:::

```python
makeFromGDF("lesmis.gdf")
louvainClusters();
alt.Chart(nodeData("degree", "betweenness", "louvain_class")).mark_circle(size=60).encode(
    x="degree", y="betweenness", color="louvain_class:N", tooltip="name")
```

```python
alt.Chart(nodeData("louvain_class")).mark_bar().encode(
    x="louvain_class:N", y="count()")
```

![Two Altair charts in the dock: betweenness against degree, and community sizes](img/app-altair.png)

**How it works.** `nodeData(...)` gives one row per character with the
fields you name, and [Altair](https://altair-viz.github.io) turns rows into
any chart. A cell whose value is a chart shows it in the dock. `alt` is
imported the first time you use it. GUESS knows `degree` is a number and
`louvain_class` a field, so plain `x="degree"` works; the `:N` asks for the
community numbers to be treated as categories. Valjean stands far above
everyone in the scatter: betweenness 1624 with 36 contacts. Each row carries
its character's id, so pointing at a dot highlights that character in the
graph and clicking selects them. A bar stands for the query it counts
(`louvain_class == 2`): pointing at it lights up the whole community, and
clicking selects it.

**Variations.** Add `.add_params(alt.selection_interval())` to the scatter
and drag a box over it: the characters inside are selected, and `sel` holds
them. Click *● Live* on a chart and it redraws after every change. Run
`louvainClusters();` again and the bar chart follows. `nodeData(dept ==
"x", ...)` charts just some nodes, and `edgeData("weight")` gives one row
per edge.

## Pipe a result into a chart [Basic]{.level}

**You want** to see a result as a chart rather than a table, without
working out which plot command takes it.

```python
makeFromGDF("sample.gdf")
louvainClusters();
chineseWhispersClusters();
groupBy(dept) >> barchart(horizontal=true)                  # a bar per department
degree > 3 >> scatterplot[degree, betweenness]              # a dot per node
compareClusters([louvain_class, cw_class, dept], map=false) >> heatmap
```

![Results piped into charts under the cell: betweenness against degree, and a heatmap of how alike the groupings are (the department bar chart is above, scrolled out of view)](img/app-core-pipe-charts.png)

**How it works.** `>>` after a value chooses how it is shown, as
`>> table` does. `barchart`, `linechart`, `scatterplot`, `histogram` and
`heatmap` draw it as a chart under the cell instead, where a table would
have been; add `inline=false` to put the chart in the dock and keep it in
view while you work. The names in square brackets choose the columns, the same way for
every format: `table["a", "b"]` keeps those columns, `scatterplot[x, y]`
plots y against x, `linechart["x", "y1", "y2"]` draws a line per y, and
`histogram["col"]` counts one column. Charts of groups and nodes stay
linked: pointing at a department's bar lights up its nodes, and pointing at
a dot lights up its node. A table of numbers, such as `compareClusters`
gives for a list of results, is a matrix, and `heatmap` colors it: here
the two community methods agree more with each other than with the
departments.

**Variations.**

- `degree > 1 >> histogram[betweenness]` bins one field over a set of
  nodes; `bins=20` and `log=true` work as in `plotHistogram`.
- `resolutionSweep(chart=false) >> linechart["resolution", "communities"]`
  plots one column against another from any table of results.
- `heatmap["dept1", "dept2", "dept9"]` keeps just those rows and columns of
  a matrix such as `mixingMatrix(dept, show=false)`.
- `[3, 1, 4, 1, 5] >> linechart` and `{"a": 3, "b": 5} >> barchart` chart
  plain Python data.

**Pitfalls.** The value goes to the chart as it is: a table that `>>`
cuts to a few columns for display (`table["a"]`) still has all of them when
it is piped again from a variable.

## Read the adjacency matrix [Intermediate]{.level}

**You want** the network as a matrix, with groups as blocks.

```python
makeFromGDF("karate.gdf")
louvainClusters()
showMatrix(order=louvain_class)
```

![The karate club's adjacency matrix, ordered by community](img/app-core-matrix.png)

```python
makeFromGDF("southern-women.gdf")
showMatrix(rows=(kind == "event"), cols=(kind == "woman"), numbers=true)
```

**How it works.** `showMatrix()` draws a row and a column per node and a
dark cell for each edge. `order=field` sorts the rows and columns by a
field, with lines between its groups, so communities show as dense blocks
on the diagonal. `weight=` shades cells by an edge field, and
`numbers=true` writes each cell's value (for small matrices). `rows=` and
`cols=` give a rectangular matrix, such as the incidence matrix of people
and the events they attended. Pointing at a cell highlights its edge and
two nodes.

**Pitfalls.** Without an order the matrix looks like noise even when the
network has strong groups: the blocks only appear once rows are sorted by
something meaningful. Above a few hundred nodes, cells shrink below a pixel.

## Paths and distances [Basic]{.level}

```python
makeFromGDF("lesmis.gdf")
p = shortestPath(Napoleon, Javert)
p.color = red
heatMap(Valjean)                       # color everyone by hops from Valjean
averagePathLength(), diameter()
```

**How it works.** `shortestPath(a, b)` returns the nodes and edges of one
shortest path. `weight="weight"` treats the edge weight as a length (so
heavier means farther; invert weights first if they measure strength).
`heatMap(node)` colors by distance and stores it in `hops`.

**Variations.** The diameter is the single longest shortest path, so one
remote node can set it. `hopPlot()` charts the share of pairs within each
number of hops, and `effectiveDiameter()` reads off where 90% of connected
pairs lie (Leskovec, Kleinberg and Faloutsos):

```python
hopPlot()
effectiveDiameter()
```

In *Les Misérables* 86% of pairs of characters are within three hops, and
the effective diameter is 3.3, against a diameter of 5. On large networks
both start from a sample of nodes (`samples=`).

**See also.** [*Infrastructure: Fewest hops or shortest distance?*](GUESS-for-infrastructure.html#fewest-hops-or-shortest-distance-intermediate), [*Epidemiology: How far is it, for an epidemic?*](GUESS-for-epidemiology.html#how-far-is-it-for-an-epidemic-advanced) and [*Text: Does the field densify?*](GUESS-for-text.html#does-the-field-densify-intermediate).

## Coordinates for machine learning [Advanced]{.level}

**You want** to feed network position into a statistical model or a
classifier, which needs numbers per node, not a graph.

```python
makeFromGDF("karate.gdf")
embed(8, seed=1)
scatterLayout(emb0, emb1)
club >> color
```

**How it works.** `embed(dims)` gives each node coordinates (fields `emb0`,
`emb1`…) such that nodes in similar network positions are close
(node2vec). It takes many short random walks and factorizes how often
nodes appear near each other. `scatterLayout(emb0, emb1)` draws the first
two coordinates. In the karate club the first coordinate alone separates
the two sides fairly well (its correlation with `club` is about −0.6). The
fields export with the rest of the data (`exportCSV`) for use in any
modeling tool. `p` and `q` tune the walks: low `q` explores outwards
(communities), low `p` stays local (roles).

# Finding structure

## Components, bridges and cut points [Basic]{.level}

```python
makeFromGDF("sample.gdf")
component >> color
bridges().color = red                   # edges whose removal splits a part
cutNodes().size = 25                    # nodes whose removal splits a part
```

**How it works.** `component` numbers each connected piece (0 = largest).
`strongcomponent` is the directed version. A bridge is the only link
between two parts. A cut node holds two parts together. Both are where a
network is fragile.

**See also.** [*Infrastructure: Find the weak points*](GUESS-for-infrastructure.html#find-the-weak-points-basic) and [*SNA: Bridges with few ties*](GUESS-for-sna.html#bridges-with-few-ties-intermediate).

## Cores and cliques [Intermediate]{.level}

```python
makeFromGDF("karate.gdf")
coreness >> color(lightgray, red)
largestCliques()
showOnly(kCore(4))
```

**How it works.** The *k*-core is what remains after repeatedly removing
nodes with fewer than *k* ties. `coreness` is the deepest core each node
belongs to. A clique is a group in which everyone is tied to everyone.
`largestCliques()` returns the biggest ones. Cores are robust and
cliques are brittle (one missing tie breaks a clique), so prefer cores for
noisy data.

**See also.** [*SNA: Cores, cliques and cohesive blocks*](GUESS-for-sna.html#cores-cliques-and-cohesive-blocks-intermediate), [*SNA: Core and periphery*](GUESS-for-sna.html#core-and-periphery-intermediate) and [*SNA: The core of a two-mode network*](GUESS-for-sna.html#the-core-of-a-two-mode-network-intermediate).

## Communities [Basic]{.level}

**You want** groups of nodes more tied to each other than to the rest.

```python
makeFromGDF("karate.gdf")
frLayout()
leidenClusters()
leiden_class >> color
encircle(leiden_class == 0, "hull", "255,200,200,90")
legendFor(leiden_class)
```

![Leiden communities in the karate club](img/core-communities.png)

**How it works.** GUESS has many community methods. Each stores the result as
a field (0 = the largest community):

| command | field | good for |
|---|---|---|
| `louvainClusters()` | `louvain_class` | fast, standard (Gephi's "Modularity") |
| `leidenClusters()` | `leiden_class` | like Louvain, but every community is connected |
| `infomapClusters()` | `infomap_class` | directed flow: citations, web links |
| `walktrapClusters()`, `fastGreedyClusters()`, `labelPropagationClusters()`, … | | alternatives to compare |
| `edgeBetweennessClusters(n)` | | small graphs; a hierarchy you can cut |

`resolution=` (Louvain, Leiden) above 1 gives more, smaller communities.
`modularity(field)` scores any partition, including one you supply
(`modularity(dept)`).

Hierarchical methods (walktrap, fast greedy) build a tree of merges. Draw
it to choose how many communities to keep:

```python
walktrapClusters()
showDendrogram(cut=4, paint=true)         # the tree, cut into 4 groups, nodes colored to match
```

Pointing at a branch highlights its nodes; `cut=k` colors the k groups,
`paint=true` gives the nodes the same colors, and `field="name"` stores
the groups. `cutDendrogram(k)` re-cuts the stored field.

**Variations.** Before choosing a method, ask whether the network has
well-separated groups at all, and how big they are. `ncpPlot()` draws the
*network community profile* (Leskovec et al., 2009): for each group size,
the lowest conductance (the share of a group's ties that leave it) of any
group found by random walks from 50 random seeds:

```python
makeFromGDF("sample.gdf")
ncpPlot();
```

In GUESS's example organization the curve falls from 0.46 at 3 people to
0.037 at 20, and its minimum is 0.014 at 32 people, 30 of them from one
department. Larger groups are no better separated (0.043 at 100). In many
large social networks the curve rises again after a few dozen nodes: small
communities are real, big ones are not much better than random sets.

**Pitfalls.** Every method finds communities, even in random graphs. Check
that the modularity is well above chance (`clusterSignificance()`) and that
the result is stable (`resolutionSweep()`, `consensusClusters()`); see
[*Are the communities real?*](#are-the-communities-real-intermediate).

**See also.** [*SNA: Grow a group around one person*](GUESS-for-sna.html#grow-a-group-around-one-person-intermediate), [*SNA: Members of several groups at once*](GUESS-for-sna.html#members-of-several-groups-at-once-intermediate), [*SNA: Test a model of positions (generalized blockmodeling)*](GUESS-for-sna.html#test-a-model-of-positions-generalized-blockmodeling-advanced) and [*Biology: Find protein complexes with MCODE and MCL*](GUESS-for-biology.html#find-protein-complexes-with-mcode-and-mcl-intermediate).

## Compare two groupings [Intermediate]{.level}

```python
makeFromGDF("sample.gdf")
louvainClusters() >> table
compareClusters(louvain_class, dept)               # 0 = unrelated, 1 = identical
compareClusters(louvain_class, dept, method="ari")
mixingMatrix(dept);
```

**How it works.** `compareClusters` gives normalized mutual information (or
the adjusted Rand index) between two partitions, such as found communities
and a known attribute. `mixingMatrix(field)` counts edges between each pair
of values, which shows *which* groups mix.

A table of 21 departments by 21 is hard to scan; piped into a heatmap, the
strong diagonal (edges inside a department) and the few departments that
link to many others stand out:

```python
mixingMatrix(dept, show=false) >> heatmap(palette="greens")
```

![The edges between departments as a heatmap: most edges stay inside a department](img/app-core-mixing-heatmap.png)

To test a method where the right answer is known, run it on a benchmark
network with planted communities:

```python
makeLFR(250, mu=0.3, seed=1)              # 30% of each node's edges leave its community
louvainClusters() >> table
compareClusters(louvain_class, community) # near 1 for small mu; falls as mu grows
```

`makeLFR` gives the planted groups in the field `community`. Every method
finds them when `mu` is small and fails somewhere between about 0.3 and 0.5.
Where it fails, and how gracefully, is the fair comparison between methods.

**Variations.** NMI rises with the number of groups even between random
partitions. `method="ami"` corrects for chance (0 = chance), which matters
when there are many small groups. To ask whether communities line up with
an attribute, `method="zrand"` gives a z-score: how many standard deviations
the pairs grouped together in both lie above chance. A z-Rand above about 3
is unlikely by chance. Compare z-scores within one network only.

## Compare community methods [Intermediate]{.level}

**You want** to see where several community methods agree, where they
differ, and which nodes they dispute.

```python
makeFromGDF("sample.gdf")
frLayout()
louvainClusters(seed=1);
infomapClusters();
fastGreedyClusters();
compareClusters([louvain_class, infomap_class, fastgreedy_class, dept], method="ami")
clusterAgreement([louvain_class, infomap_class, fastgreedy_class])
agreement >> color(red, lightgray)
plotFlow([louvain_class, infomap_class, fastgreedy_class, dept])
```

![Three methods and the departments, compared: an alluvial diagram, a map of the results and the disputed nodes in red](img/app-core-compare-communities.png)

**How it works.** `compareClusters` with a list scores every pair (here by
AMI) and returns a table. With three or more results it also draws a map,
where results that agree sit close together. `plotFlow` with a list of
fields draws an alluvial diagram: a column per method and a band for the
nodes that go from a community in one to a community in the next. A
community kept whole is one thick band, and one that another method splits
fans out. Pointing at a band lights up its nodes. `clusterAgreement`
gives every node a score from 0 to 1. For each pair of results, it is the
share of the node's companions in one that stay its companions in the other.
The red nodes are the ones the methods place differently, usually on the
boundary between two communities.

**Variations.**

- `matchClusters(louvain_class, infomap_class)` lists each Louvain
  community with its best Infomap match (Jaccard), the share it holds, and
  the number of pieces it is spread over. `contingency=true` gives the full
  cross table.
- `compareClusters([...]) >> heatmap` draws the score table as a heatmap
  instead, darker where two results agree.
- `consensusClusters(fields=[louvain_class, infomap_class,
  fastgreedy_class])` turns the three into one result by letting them vote.
- For overlapping methods, `compareClusters(cpm_classes, slpa_classes,
  method="onmi")` (or `"omega"`) compares covers, and `showOverlaps` draws
  them as pies.

**Pitfalls.** Agreement between methods isn't correctness: methods that
optimize the same thing (Louvain, Leiden and fast greedy all maximize
modularity) agree with each other and can share the same blind spots. The
map shows such families as nearby points.

## Are the communities real? [Intermediate]{.level}

**You want** to know whether the communities are more than chance, and
which scale to trust.

```python
makeFromGDF("sample.gdf")
clusterSignificance()                     # modularity here vs. random networks with the same degrees
resolutionSweep()                         # communities and their stability at each resolution
consensusClusters()                       # one stable answer from 10 Louvain runs
consensus_class >> color
```

**How it works.** `clusterSignificance` compares the modularity Louvain
finds with what it finds in 20 random networks with the same degrees, and
reports a z-score and an empirical p-value. Random networks score well
above zero too, so the comparison is what counts. `resolutionSweep` runs
Louvain from resolution 0.25 to 4. At each step it records how many
communities appear, how alike repeated runs are (`stability`), and how much
changed from the step before. Look for a range of resolutions where
stability is high and nothing changes: those are robust scales.
`consensusClusters` (Lancichinetti and Fortunato 2012) groups nodes that
most runs put together and repeats until the runs agree. It also stores
each node's `agreement` across the runs.

**Variations.** A stochastic block model can choose the number of groups
itself: `sbmClusters(count=None)` picks it by minimum description length, so
extra groups must pay for themselves. In sparse networks, where spectral
methods usually fail, `nonBacktrackingClusters()` still works and also
estimates the number of groups.

**Pitfalls.** A significant modularity says there is structure, not that
this partition is the right one. Many quite different partitions have
nearly the same modularity, which is why `consensusClusters` and
`clusterAgreement` are worth a look.

## Compare with a random network [Intermediate]{.level}

**You want** to know whether a measure is surprising, or just what any
network with the same degrees would give.

```python
makeFromGDF("karate.gdf")
real = (averageClustering(), assortativity())
makeConfigurationModel(degree, simple=true)      # the same degrees, wired at random
wired = (averageClustering(), assortativity())
makeErdosRenyiRandom(34, 0.139)                  # only the same size and density
plain = averageClustering()
print(real, wired, plain)
```

**How it works.** A random network with the same degrees as the real one
(the configuration model) is the usual baseline: whatever it shares with the
real network comes from the degrees alone. The karate club's clustering
(0.57) is more than twice the rewired network's (about 0.23): the club's
triangles are real structure, not an effect of its hubs.
`makeConfigurationModel(degree)` copies the current graph's degrees (any
numeric field or list works); `simple=true` removes the self-loops and
repeated edges the random wiring makes. `makeExpectedDegree(weights)` joins
each pair independently with probability w_i w_j / Σw instead.
`makeErdosRenyiRandom(n, p)` keeps only the size and density. `rewire()`
does the same as the configuration model in place, by swapping edge ends.

**Pitfalls.**

- One random network is one sample: repeat with different seeds and compare
  with the spread, not a single value.
- Random generators are seeded (`seed=0` by default), so the same call gives
  the same network every time. Pass `seed=None` for a new one each time, or
  other numbers for a set of samples.
- The generators replace the current graph; save it first (`saveState`) or
  use a separate graph (`newGraph`).

**See also.** [Does a model reproduce my network?](#does-a-model-reproduce-my-network-advanced), [*SNA: Is it homophily, or just friends of friends? (ERGM)*](GUESS-for-sna.html#is-it-homophily-or-just-friends-of-friends-ergm-advanced) and [*Ecology: Is a pollination network nested?*](GUESS-for-ecology.html#is-a-pollination-network-nested-advanced).

## Does a model reproduce my network? [Advanced]{.level}

**You want** a generative model fitted to your network: a few numbers from
which networks like it can be made, and a check of how alike they are.

::: ingredients
**Ingredients:** `internet-as-sample.gdf` · `kronFit` · `makeKronecker` · `compareGraphs`
:::

```python
makeFromGDF("internet-as-sample.gdf")
fit = kronFit()
fit
makeKronecker(fit, isolates=false)
saveState("kronecker")
makeFromGDF("internet-as-sample.gdf")
compareGraphs("kronecker")
```

**How it works.** A *stochastic Kronecker graph* (Leskovec et al., 2010)
starts from a 2 × 2 matrix of probabilities, the *initiator*, and multiplies
it by itself k times: entry (i, j) of the result is the chance that nodes i
and j are linked. `kronFit()` finds the initiator under which the network is
most likely. For this sample of 300 networks of the Internet it is
[[1.00, 0.66], [0.66, 0.11]]: one cell near 1 and a small opposite one, a
core and periphery nested inside itself, as on the Internet. It prints the
network against one generated from the fit: the model has the hubs (top
degree 88 against 86) but a fifth of the clustering (0.067 against 0.37). `makeKronecker(fit)` generates one; the fit was padded
to 512 nodes (2 to the 9th), and `isolates=false` leaves out the nodes no edge
reached (435 remain).

`compareGraphs` then measures how alike the graphs are as wholes (NetLSD:
how heat spreads over each, at every scale), and adds random graphs of the
same size as yardsticks. The Kronecker graph is the nearest (0.028),
ahead of the same degrees rewired (0.037), a plain random graph (0.039), a
scale-free (0.050) and a small-world one (0.078).

**Variations.** `magFit()` fits a *multiplicative attribute graph* (Kim and
Leskovec) instead: each node gets a few hidden yes/no attributes, and each
attribute makes like link to like, or forms a core. Here its sample keeps the
spread of degrees (standard deviation 16.0 against 17.0) but leaves 64 nodes
with no links. `makeMAG(fit)` generates from it, with the attributes as
fields (`mag0`, `mag1`, …).

**Pitfalls.** A model can match the numbers it was fitted to and miss
others: check the measures you care about (clustering here) and compare
several samples (`seed=`). `compareGraphs` distances mean something only
relative to each other.

**See also.** [Compare with a random network](#compare-with-a-random-network-intermediate) and [*Text: Does the field densify?*](GUESS-for-text.html#does-the-field-densify-intermediate).

## Collapse groups into single nodes [Intermediate]{.level}

```python
makeFromGDF("sample.gdf")
dept >> collapse;
```

**How it works.** Each department becomes one meta-node, with edges summarizing
the ties between departments. `expand(node)` or `expandAll()` opens them
again. Double-clicking a meta-node in the display does the same.

# Laying out

## Choose a layout [Basic]{.level}

```python
makeFromGDF("lesmis.gdf")
forceAtlas2Layout()
```

**How it works.** No layout is "correct". Choose by what you want to see:

| you want | try |
|---|---|
| clusters to separate | `forceAtlas2Layout()`, `frLayout()`, `sfdpLayout()` (large graphs) |
| distances to mean graph distance | `kkLayout()`, `neatoLayout()`, `mdsLayout()` |
| a hierarchy or flow, top to bottom | `dotLayout()`, `sugiyamaLayout()`, `dagLayout()` |
| one node's view of the world | `radialLayout(node)`, `twopiLayout()`; `recenter(node)` animates to a new center |
| groups on a circle | `circleLayout()`, `circoLayout()`, `hiveLayout(field)` |
| two kinds of node | `bipartiteLayout(field)` |
| attributes as coordinates | `scatterLayout(x, y)` |

Layouts start from the current positions, so running one twice refines it.
`prismLayout()` (or `noverlapLayout()`) pushes overlapping nodes apart
afterward. For a hand-drawn look, `lombardiLayout()` draws edges as
circular arcs that leave each node at evenly spread angles (a "Lombardi
drawing"), and `lombardiEdges()` rounds the edges of any layout without
moving the nodes:

```python
makeFromGDF("karate.gdf")
lombardiLayout()                          # returns how even the angles were, before and after
```

Layouts are seeded, so the same network and starting positions give the
same picture every time.

## Try settings side by side [Intermediate]{.level}

**You want** to know which layout, and which of its settings, draws your
network best, without trying them one at a time.

```python
makeFromGDF("lesmis.gdf")
bestLayout(paramGrid(forceAtlas2Layout, scaling=[1, 5], linLog=[false, true]) + paramGrid(bigAngleLayout, sine=[1, 3]),
           gallery=true)
```

**How it works.** `paramGrid` writes one call for every combination of the
values: four ForceAtlas2 settings here, plus two BigAngle ones.
`bestLayout` runs each call, measures the drawing (crossings, overlaps,
crossing angles, and more), and ranks the six calls. The table has a column
for each setting, so you can sort by `scaling` or `linLog`.

`bestLayout` keeps BigAngle with `sine=3` (score 0.81). Every ForceAtlas2
drawing has fewer crossings (885–938, against 1,084), but BigAngle has no
overlapping nodes and crosses at wider angles. With `scaling=1`, plain
ForceAtlas2 piles 173 pairs of characters on top of each other.

Numbers don't settle it. `gallery=true` opens a picture of each drawing,
best first, and clicking one brings it back.

**Variations.**

- `weights="crossings"` ranks by crossings alone. Crossings are counted on
  the edges as drawn, so with `curvedEdges()` or bundled edges they follow
  the curves; changing how edges are drawn makes `bestLayout` run the
  layouts again rather than reuse its remembered runs.
- `tries=3` runs each setting from three starting positions, so a lucky
  start doesn't win.
- The same pattern compares clustering settings:
  `bestClusters(paramGrid(leidenClusters, resolution=[0.5, 1, 2]))`.

The manual's *Comparing settings (grid search)* covers charting a score
against a setting, and writing your own measure.

## Pin nodes while the rest moves [Basic]{.level}

```python
makeFromGDF("karate.gdf")
m1.x, m1.y = 100, 500
m34.x, m34.y = 900, 500
(m1, m34).fixed = true
frLayout()
```

**How it works.** Nodes with `fixed = true` stay put during layouts, and the
others arrange themselves around them. Here the two rival leaders anchor
the two ends of the picture. Dragging a node with the mouse also moves it.

# Drawing

## Color, size and shape by data [Basic]{.level}

```python
makeFromGDF("sample.gdf")
dept >> color                     # a distinct color per value
degree >> size(6, 30)              # proportional to a number
jobfun >> shape                    # a shape per value
freq >> width(1, 6)                 # edge widths, for an edge field
legendFor(dept)
```

**How it works.** `colorize` is for categories; `colorBy(field, low, high)`
is a gradient for numbers. `resize(field, min, max)` scales sizes
(`transform="log"` or `"sqrt"` for skewed values). `resize` spaces
sizes by rank. Legends follow the colors: re-run `colorize` and the legend
updates.

```python
directedEdges("arrow")       # arrowheads on directed edges
directedEdges("taper")       # back to the default: wide at the source, a point at the target
v1.strokewidth = 4           # a thicker outline marks one node
```

Directed edges are drawn tapered by default, with no arrowhead: in a user
study (Holten and van Wijk, CHI 2009), tapered edges were read fastest and
most accurately, and arrowheads among the worst. `directedEdges("fade")`
uses a dark-to-light ramp instead. A node's `strokewidth` field sets its
outline (0 = the display's default), which is a good way to mark a state
without changing the fill. For a cyclic value, such as a phase or an angle,
`colorByPhase(field, period=)` colors around a color wheel so the two ends
of the cycle match.

## Labels that don't collide [Basic]{.level}

```python
makeFromGDF("lesmis.gdf")
forceAtlas2Layout()
degree >> size(5, 30)
g.nodes.labelvisible = true
g.nodes.labelpos = "outside"
optimizeLabels()
hideOverlappingLabels()
```

**How it works.** `labelpos` is where a node's label goes: `"right"`,
`"left"`, `"above"`, `"below"`, `"inside"` (fitted into the shape), or `"outside"`, which lets
GUESS choose a free spot. `optimizeLabels()` runs a longer search for
positions, and `hideOverlappingLabels()` drops the labels that still
collide, smallest nodes first. `degree >> labelsize` makes important labels
bigger. `constantLabelSize(size=14)` keeps labels the same size on screen as
you zoom, so they stay readable on a big graph (zooming in then reveals
more of them).

## Outline groups and bundle the hairball [Intermediate]{.level}

```python
makeFromGDF("lesmis.gdf")
forceAtlas2Layout()
louvainClusters() >> table; louvain_class >> color
for grp in groupBy(louvain_class): encircle(grp, "hull")
bundleEdges()
```

**How it works.** `encircle(set, "hull")` shades the convex hull around a set of
nodes. `bundleEdges()` gathers edges that run in the same direction into
bundles (MINGLE). `method="fdeb"` gives smoother curves, and passing a
field (`louvain_class >> bundle`) bundles within groups.
`removeBundles()` undoes it.

## Simplify a hairball with motifs [Intermediate]{.level}

```python
makeFromGDF("sample.gdf")
findMotifs("fan", 3) >> table
collapseMotifs("fan", 3);
len(g.nodes)
```

**How it works.** Big drawings are cluttered by small repeated shapes:
*fans* (several leaves hanging off one node), *connectors* (nodes that all
link to the same few others and nothing else) and *cliques*.
`findMotifs(kind, minimum)` finds them, and `collapseMotifs` replaces each
with a single meta-node labeled with its kind and size. Here the
organization's 26 fans collapse, taking it from 402 nodes to 303 without
losing anything: double-click a meta-node, or `expandAll()`, to open it.

**See also.** [*Biology: Which wiring patterns are over-represented?*](GUESS-for-biology.html#which-wiring-patterns-are-over-represented-intermediate).

## Explore a crowded area with the lens [Basic]{.level}

Press **L** (or the Lens button in the toolbar) and move over a dense area: the lens
lists the labels of everything under it, in a column beside the cursor,
with lines to each node. The mouse wheel resizes it, Shift+wheel scrolls
long lists, and a click pins it. `excentricLens(true, radius=80)` turns it
on from the console.

# Change over time

## Save, compare and animate states [Intermediate]{.level}

```python
makeFromGDF("karate.gdf")
frLayout()
saveState("before")
remove(m1);                       # what if the instructor leaves?
component >> color
saveState("after")
morph("before", 1500)
```

**How it works.** `saveState(name)` saves the whole graph (membership, positions,
every field) as a named state. `loadState(name)` returns to it, and
`morph(name, ms)` animates the change in steps: what goes turns red and
fades, then nodes move, then what comes fades in from green. Fields can be
read in a state: `betweenness["before"]`, `m2["before"].color`. States can
be named with numbers (`saveState(1999)`), which suits snapshots over time.
`stateGallery()` shows every saved state as a film strip under the graph:
pointing at a node in one frame rings it in all of them, and clicking a
frame morphs to it.

**See also.** [Show a network as of a date](#show-a-network-as-of-a-date-intermediate) and [*Text: Name the research fronts*](GUESS-for-text.html#name-the-research-fronts-intermediate).

## Show a network as of a date [Intermediate]{.level}

```python
makeFromGDF("sample.gdf")
addEdgeField("since", INTEGER, 0)
g.edges.since = freq                        # pretend freq is a year
showTime(60, since)                         # edges that exist by "60"
showTime(150, since, window=50)             # only the last 50
```

**How it works.** `showTime(t, field)` shows only elements whose numeric
field is at most `t` (and within `window` of it, if given). For
elements that come and go, give them ranges with `addRange(node,
"1999-2003,2007")` and use `showTime(t)`. *View → Timeline* gives a slider.

To replay how a network grew, lay out the *final* network once and reveal
it in arrival order, so every node appears where it will stay:

```python
makePriceModel(200, c=2, a=1)             # a citation network; born = when each paper arrived
center(g.nodes)                           # frame the final picture
revealUpTo(20)                            # the first 20 papers and their citations
revealUpTo(199)                           # everything
```

`revealUpTo(step)` shows the nodes whose `born` field (or `field=`) is at
most `step`, and the edges between them, and returns what arrived at exactly
that step, ready to highlight. The growth models (`makePriceModel`,
`makeBarabasiAlbertRandom`, `makeGrowingNetwork`, `makeCopyingModel`) set
`born` themselves; for your own data, store the step or year in a field.

**See also.** [*Text: Does the field densify?*](GUESS-for-text.html#does-the-field-densify-intermediate) and [*Text: Name the research fronts*](GUESS-for-text.html#name-the-research-fronts-intermediate).

## Follow a network through time [Intermediate]{.level}

```python
makeFromGDF("sample.gdf")
addEdgeField("since", INTEGER, 0)
g.edges.since = freq                        # pretend freq is a year
makeSnapshots(since, step=40)               # a state every 40, growing
layoutStates(stability=0.6)                 # one steady layout for the sequence
stateGallery()                              # the states as a film strip
clusterStates()                             # communities in each state
trackCommunities(leiden_class, show=false) >> table  # the same id for the same community
community_track >> color
plotFlow(community_track)                   # how they split and merge
plotTrajectory(sortBy(degree)[-3:])         # the three hubs, state by state
```

![Six states of a growing network as a film strip (new nodes ringed in green), how its communities split and merge (bottom), and the three hubs' degree across the states (right).](img/app-through-time.png)

**How it works.** `makeSnapshots(field, step)` turns timestamped edges (or
nodes) into saved states, one per step; `window=` keeps only recent edges
instead of everything so far. `layoutStates` lays out the states together,
so a node moves only as much as the network around it changes:
`stability=1` pins every node, `0` lays each state out for itself. In the
film strip, what is new since the frame before is ringed in green and what
left is a faint red ghost. `clusterStates` finds communities in each state,
starting from the ones before so they don't reshuffle at every step, and
says how much each state agrees with the last (NMI). `plotFlow` then draws
them as an alluvial chart, where a band dividing is a split and bands
joining are a merge. Pointing at a band picks out its nodes in the graph
and in every frame.

**Pitfalls.** Analyses count hidden nodes and edges too, and a state made
by `makeSnapshots` hides what isn't there yet. To measure each state as it
was, use `analyzeStates(pagerank)` (then `pagerank[120]` and
`plotTrajectory(v1, measure=pagerank)`), or `with shownOnly():` around
your own analysis.

**Variations.** `layoutStates(groups=community_track)` gives each community
one place for the whole sequence, so a node that changes community visibly
moves. `layoutStates(online=true)` lays out one state at a time, for long
or still-growing sequences.

**See also.** [Save, compare and animate states](#save-compare-and-animate-states-intermediate).

# Sharing

## Export a figure [Basic]{.level}

```python
makeFromGDF("karate.gdf")
frLayout(); club >> color
exportSVG("karate.svg")
exportPDF("karate.pdf")
exportPNG("karate.png")
```

**How it works.** SVG and PDF are vector: the whole graph, at any size, with
labels and legends, ready for a paper. PNG is the current view as you see it.

## Tell a story with slides [Intermediate]{.level}

```python
makeFromGDF("karate.gdf")
frLayout()
addSlide("The club before the split")
club >> color
addSlide("The two factions")
slides()
```

**How it works.** `addSlide(note)` saves the graph and the camera as a
slide, and the Slides panel plays them, morphing from one to the next.

## A one-page report [Basic]{.level}

```python
makeFromGDF("karate.gdf")
louvainClusters()
report()
report("karate-report.html")
```

**How it works.** `report()` prints a summary of the graph: size, density,
components, the degree distribution, path lengths, clustering,
assortativity, the top nodes by degree, betweenness and PageRank, and any
communities found so far. `report("name.html")` (or `.md`) saves it as a
page to share. In the browser, it's offered as a download.

## A web page anyone can open [Basic]{.level}

**You want** to share an interactive network with people who don't use
GUESS.

```python
makeFromGDF("karate.gdf")
louvainClusters(); louvain_class >> color
legendFor(louvain_class)
betweenness >> size(8, 30)
exportHTML("karate.html", title="The karate club")
```

**How it works.** `exportHTML` writes one self-contained page: the graph,
its fields and legends, and a small viewer, with nothing to install and no
connection needed. Readers can pan and zoom, search for a node, hover to
read its fields and click to see its neighbors. It follows their light or
dark setting. Email it, or put it on any web server.
`exportJSON("karate.json")` writes the same graph for sigma.js and other
web libraries.

**Pitfalls.** The page holds all the data fields. `fields=false` leaves
them out when some shouldn't travel.

## Work with an AI assistant [Basic]{.level}

**You want** an assistant such as Claude to help explore a network, in
your session, where you can see and undo what it does.

```python
connectAssistant()
```

**How it works.** The assistant reaches GUESS through `mcp/guess-mcp.mjs`,
a small bridge it starts itself once you add it to its MCP settings (see
the manual, *Working with an AI assistant*). After `connectAssistant()`,
*● assistant* shows in the toolbar. The assistant can run Gython, read a
summary of the graph and the command help, and look at the view.
Everything it runs appears in the console as a cell marked **assistant**,
so `undo()` and *Edit → History…* work on its steps as on yours.
`disconnectAssistant()` ends it.

**Pitfalls.** The assistant's service sees what its tools return, including
screenshots and summaries of your data. Don't connect it to data you
couldn't share with that service.

## Save your work and your method [Basic]{.level}

```python
makeFromGDF("karate.gdf")
louvainClusters(); louvain_class >> color
saveSession("karate-analysis.guess")
history()
```

**How it works.** `saveSession` writes everything (graph, fields, states,
view) to one file that `makeFromSession` (or *File → Open*) restores.
`history()` lists the commands you ran, which is your method: save it as a
`.py` file and `execfile` replays it on new data.

# Capstone

## Animate a process step by step [Advanced]{.level}

**You want** an app that runs a process on the network (here, an infection
spreading from the best-connected member of the karate club) slowly enough
to watch, with a live chart and a running commentary.

```python
import random
makeFromGDF("karate.gdf")
frLayout()
constantLabelSize(size=14)
rnd = random.Random(4)
first = max(g.nodes, key=lambda n: n.degree)
run = {"sick": {first.name}, "new": [first], "curve": [(0, 1)]}

def look():
    for n in g.nodes:
        ill = n.name in run["sick"]
        n.color = "230,60,50" if ill else "120,160,220"
        n.size = 26 if n in run["new"] else (18 if ill else 12)
        n.strokewidth = 3 if n in run["new"] else 0          # the newest cases stand out
    fresh = {n.name for n in run["new"]}
    for e in g.edges:                                        # the edges the infection just crossed
        a, b = e
        hit = (a.name in fresh) != (b.name in fresh) and a.name in run["sick"] and b.name in run["sick"]
        e.color, e.width, e.linestyle = ("240,140,30", 3, "flow") if hit else ("160,160,160,120", 1, "solid")

def step():
    new = [m for n in g.nodes if n.name in run["sick"] for m in n.getNeighbors()
           if m.name not in run["sick"] and rnd.random() < 0.25]
    new = list({m.name: m for m in new}.values())
    run["sick"] |= {m.name for m in new}
    run["new"] = new
    run["curve"].append((len(run["curve"]), len(run["sick"])))
    look()
    return len(g.nodes) - len(run["sick"])                   # 0 stops the timer

def chart():
    t = len(run["curve"])
    return plotLine({"infected": run["curve"], "everyone": [(0, len(g.nodes)), (t, len(g.nodes))]},
                    title="Infected so far", xlabel="step", ylabel="people", yrange=(0, len(g.nodes)),
                    dashed=["everyone"], palette={"infected": "230,60,50", "everyone": "150,150,150"})

def story():
    names = " ".join(linkTo(n) for n in run["new"]) or "none"
    return (f"**{len(run['sick'])}** of {len(g.nodes)} infected. Newest: {names}. More in "
            "[the epidemics explainer](?app=explainers/networks/ch16-epidemics-on-networks/manifest.json).")

ui.layout(right=Column(Markdown(story), Chart(chart), Row(PlayButton(step, text="Spread", paced=True, fast=0.2))),
          sizes={"right": 360})
look()
for _ in range(3):
    step()
```

![An infection stepping through the karate club, with a live chart and the newest cases as chips](img/app-core-animate.png)

**How it works.**

- **Pacing.** `PlayButton(step, paced=True)` calls `step` on a timer when
  clicked, and a second click pauses it. Paced, the timer starts slow,
  speeds up, and slows down again as `step`'s return value (the steps left)
  runs out, so the start and end of a process can be watched and the middle
  doesn't drag. Returning 0 or `False` stops it; `steps=` fixes the number
  of steps instead. Without a button, `everyPaced(step, slow=, fast=)`
  starts the same timer from code.
- **Making changes visible.** The newest cases are bigger and outlined
  (`strokewidth`), and the edges the infection just crossed flow orange. A
  color change alone is easy to miss on small nodes.
  `constantLabelSize(size=14)` keeps labels readable at any zoom.
- **Live text and charts.** `Markdown(story)` and `Chart(chart)` take
  functions, which run again after every step. `linkTo(n)` writes a chip
  that highlights its node when pointed at and selects it when clicked. A
  Markdown link to `?app=…/manifest.json` opens another app on the same
  site. In `plotLine`, `dashed=` and `palette=` mark a reference or theory
  curve and give it a matching color.
- **Growth.** For a network that grows, build the final network first, lay it
  out once, and give each node and edge the step it arrives in a `born`
  field. Then call `revealUpTo(step)` from the timer, so each node appears
  where it will stay.

**Pitfalls.** A process that runs at full speed is over before anyone sees
it, which is what the pacing is for. Keep the work in `step` small: it runs
inside the timer, and in the browser a slow step stalls the whole page. Do
expensive simulations off screen and chart the results.

## Capstone: an explorer for any network [Advanced]{.level}

**The problem.** You've just been handed a network file and want a quick,
reusable way to look at it from every angle without typing a command for
each view. This recipe builds a small explorer that works on any graph:

- drop-downs to color by any field and size by any numeric field;
- a slider that hides weakly connected nodes;
- buttons to find communities, lay out again and reset;
- a click shows everything known about a node, and a right-click focuses
  on its neighborhood;
- the legend and status bar keep track of what's shown.

```python
makeFromGDF("sample.gdf")
fields = [f for f in getNodeSchema() if not f.builtin]          # the data's own fields
categories = [f.name for f in fields if len(f.distinct) <= 30]
numbers = [f.name for f in fields if all(isinstance(v, (int, float)) for v in f.values()) and len(f.distinct) > 1]
numbers = numbers + ["degree", "betweenness", "pagerank"]

def colour_by(name):
    if name in numbers and name not in categories:
        name >> color(lightgray, red)
    else:
        name >> color
    legendFor(name)
    StatusBar.setStatus(f"color: {name}")

def size_by(name):
    name >> size(4, 30)

def min_degree(v):
    showOnly(degree >= int(v))
    shown.text = f"{len(degree >= int(v))} of {len(g.nodes)} nodes with degree >= {int(v)}"

def details(n):
    vals = ", ".join(f"{f.name}={getattr(n, f.name)}" for f in fields[:8])
    about.text = f"{n.name}: degree {n.degree}; {vals}"

def communities():
    louvainClusters()
    colour_by("louvain_class")

shown, about = Label(""), Label("click a node")
panel = Panel("Explore",
              Dropdown(categories + [n for n in numbers if n not in categories], label="color", onChange=colour_by),
              Dropdown(numbers, label="size", onChange=size_by),
              Slider(0, 10, 0, label="minimum degree", onChange=min_degree),
              Button("Communities", onClick=communities),
              Button("Lay out", onClick=lambda: forceAtlas2Layout()),
              Button("Show all", onClick=lambda: (showAll(), min_degree(0))),
              shown, about, position="bottom")
ui.dock(panel)
graphevents.clickNode = details
item = NodeEditorPopup.addItem("Focus on neighborhood")
item.menuEvent = lambda n: showOnly(egoNetwork(n, 2))
min_degree(0)
colour_by(max(categories, key=lambda c: len(getattr(Node, c).distinct)) if categories else "degree")
size_by("degree")
center()
```

![An explorer for any network, here the sample organization](img/app-core.png)

**How it works.**

- **Reading the fields.** `getNodeSchema()` lists the graph's fields, and
  `builtin` marks GUESS's own (position, color, visibility). The recipe
  sorts the data's fields into categories (few distinct values) and
  numbers, adds three computed measures, and offers them in two
  `Dropdown`s. Choosing one calls `colorize` or
  `colorBy` (with a live legend), or `resize`, with the field's name:
  every command that takes a field also takes its name as a string.
- **Filtering.** The `Slider` calls `showOnly(degree >= v)`, a query
  built from its value.
- **The rest.** The buttons wrap commands from this book. `graphevents`
  and `NodeEditorPopup` add click and right-click behavior. Because
  nothing in it names a field of the sample data, the explorer works
  unchanged on any file: replace the first line.
