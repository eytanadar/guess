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
| text edge lists split by spaces (`a b` or `a b weight`; SNAP) | `makeFromFile` |
| SAS transport `.xpt` (tables, as CSV) | `makeFromCSV` |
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

Some data isn't a network file at all:

```python
makeFromMatrix("human-connectome-fc-SIMULATED.csv", threshold=0.3)
```

- `makeFromMatrix` reads a square table of numbers as an adjacency matrix,
  with the names in the first row and column. Use it for correlation or
  connectivity matrices. Cells at or below `threshold` make no edge: this
  brain matrix has 4,946 pairs above 0 among 128 regions, and only 18 are
  above 0.3. A symmetric matrix gives undirected edges.
- `makeFromGephi("project.gephi")` opens a whole Gephi project, with its
  time intervals as ranges, when you have only the project and not an
  export from it.
- `makeFromJSON("graph.json")` reads the JSON that sigma.js and Gephi's JSON
  exporter write, so a network from a web page comes in with its layout.
- `makeFromFolder()` draws the current folder as a tree of files and
  folders, each with its `size` in bytes. It is a quick way to get a real
  tree to practice on ([Layouts for particular shapes](#layouts-for-particular-shapes-intermediate)).

Going the other way, pick the export by what the next tool must keep.
Exporting the karate club and opening each file again gives:

```python
makeFromGDF("karate.gdf")
frLayout(); club >> color
exportGraphML("karate.graphml")
exportGEXF("karate.gexf")
exportGML("karate.gml")
exportPajek("karate.net")
```

| export | for | keeps |
|---|---|---|
| `exportGraphML` | yEd, Cytoscape, networkx | names, every field, positions, colors |
| `exportGEXF` | Gephi | names, every field, positions, colors |
| `exportGML` | networkx, igraph | every field, positions, colors; nodes come back named by their labels |
| `exportPajek` | Pajek | labels, positions (rescaled) and edge weights only; `partitions=` and `vectors=` add node fields as a Pajek project |

GraphML or GEXF is the safe choice when you don't know what the other
tool needs. Any export whose name ends in `.zip` is compressed:
`exportPajek("karate.zip", partitions=[club])` writes the network and its
partition into one zip file.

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
ana >> table(team, age)
```

**How it works.** Opening a CSV with an `Id` column but no Source/Target
doesn't replace the graph. It adds the columns to the nodes whose names
match the Id, and creates nodes for Ids that aren't in the network yet
(`ivy`, who has no ties). Numbers become numeric fields, so `age > 30` works
straight away.

**Variations.** `makeFromCSV("edges.csv", "nodes.csv")` reads both tables at
once.

## Join two networks of the same people [Intermediate]{.level}

**You have** two networks over the same nodes, from two files: who
married whom and who did business with whom, say. **You want** them in
one graph, to compare the two kinds of tie or to count both.

::: ingredients
**Ingredients:** `florentine.gdf` · `florentine-business.gdf` · `newGraph` · `joinGraphs` · `multiEdges`
:::

```python
newGraph("marriage")
makeFromGDF("florentine.gdf")
newGraph("business")
makeFromGDF("florentine-business.gdf")
use("marriage")
joinGraphs("business", tag="relation")
multiEdges("lanes")
relation >> color
```

**How it works.** Each `newGraph` opens a graph of its own, so the two
files load side by side (`graphNames()` lists them).
`joinGraphs("business", tag="relation")` (tidygraph's `graph_join`)
builds a third graph from the current one and the one named: nodes with
the same name become one node, every edge of both is kept, and the text
field `relation` says which graph each edge came from. Padgett's
Florentine families give 16 nodes (the Pucci, in no marriage, come in
from the business file) and 35 edges, 20 marriages and 15 business
partnerships. A pair tied both ways now has two parallel edges, which
`multiEdges("lanes")` draws side by side. Both graphs' fields come
along, and the originals stay as they were.

Joined this way, the network is ready for the tools that compare kinds
of tie, such as `layerStats(relation)` ([*SNA: Advice, work and friendship*](GUESS-for-sna.html#advice-work-and-friendship-kinds-of-tie-compared-intermediate)).
To count instead, join with `how="sum"`:

```python
use("marriage")
joinGraphs("business", how="sum", name="both")
[(e.node1.name, e.node2.name) for e in (weight == 2)] >> table(columns=["family", "partner"])
```

Now each pair has one edge, its `weight` the sum over the two graphs,
so 8 of the 27 tied pairs have weight 2: tied by marriage and by
business. Three of the eight involve the Medici.

**Variations.** `how="disjoint"` keeps the graphs apart, side by side in
one graph (31 nodes here; a name already taken gets " (business)"
added), with `tag=` naming each node's graph: useful for drawing two
networks with one style. A list joins several graphs at once:
`joinGraphs(["business", "loans"], how="sum")`. `combineGraphs` does
set arithmetic on two graphs' edges instead: the ties in both, in
either, or in one and not the other.

**Pitfalls.** Nodes are matched by name, exactly: "Medici" and "medici"
are two families. A `weight` field already in either graph is what
`how="sum"` adds, so check both graphs' weights before summing.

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
highest(load, 3) >> table(load)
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
removeDisconnected();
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

**Variations.** Sometimes you want a measure on the whole network, and only
the measure is slow. Betweenness counts shortest paths between every pair
of nodes. `approxBetweenness(k)` follows the paths out of k random
airports only and scales the counts up (Brandes and Pich, 2007):

```python
use("main")
approxBetweenness(300, seed=1);
[(n, n.betweenness, n.approx_betweenness) for n in highest(approx_betweenness, 10)] >> table
```

On the airports, the estimate from 300 sources takes 0.07 s against 0.6 s
for the exact field. It finds 8 of the exact top 10 (Charles de Gaulle,
Los Angeles and Anchorage lead both), and the two correlate 0.98. The
middle of the list is noisier: for airports with betweenness above 1,000,
the estimate is typically off by about half. With 1,000 sources, 9 of the
top 10 match and the typical error falls to about a quarter. The saving
grows with size: at 100,000 nodes the exact field takes about 12 minutes
and the estimate a few seconds.

**Pitfalls.** No sample keeps everything. Check the measures you care about
on two or three samples (`seed=`) and methods before trusting one.

## Thin a dense network [Intermediate]{.level}

**You have** a network in which nearly every pair is tied, as a correlation
or similarity matrix gives. **You want** the strong ties only, without
losing any node.

::: ingredients
**Ingredients:** `human-connectome-fc-SIMULATED.csv` · `keepStrongest` · `removeLeaves` · `shortcutNodes`
:::

```python
makeFromMatrix("human-connectome-fc-SIMULATED.csv")
keepStrongest(3)
louvainClusters(seed=1, weight=weight);
frLayout()
louvain_class >> color
```

![A brain correlation matrix thinned to each region's three strongest ties, colored by community](img/core-thin.png)

**How it works.** The matrix joins its 128 brain regions by 4,946 positive
correlations, 61% of all possible pairs: drawn as is, it is a solid ball.
`keepStrongest(k)` keeps an edge only if it is among the k heaviest of at
least one of its two nodes (Pajek's "all lines except k highest per
vertex"). Here 308 edges are left, every region keeps at least three, and
the network stays in one piece. A node can keep more than k: the right
caudate keeps 25, because it is among the strongest partners of many
regions. A single cut-off treats regions unequally instead. With
`threshold=0.05`, `makeFromMatrix` keeps a similar 350 edges, but 14
regions have none left and only 102 are in the main piece: regions whose
correlations are all weak drop out. `undo()` brings the removed edges back.

**Variations.** A sparse network has the opposite problem: long chains and
dangling ends hide its loops. On the power grid, `removeLeaves()` deletes
nodes with one tie until none is left, and `shortcutNodes()` replaces each
node with two ties by an edge between its neighbors:

```python
makeFromGDF("power-grid-region.gdf")
removeLeaves();                           # 400 nodes become 285
shortcutNodes();                          # 125: the loops, without the chains
```

`condenseGraph()` repeats the two (and drops isolates and self-loops)
until nothing changes, leaving 110 nodes and 216 edges.

**Pitfalls.** Each step deletes data: weights and fields on the removed
nodes and edges are gone, and an edge added by `shortcutNodes` has none of
the chain's lengths. Both return what they removed, nodes and edges
together. For a test of which edges are stronger than chance, rather than
a rule of thumb, use the backbones in *SNA*.

**See also.** [*SNA: Keep only the ties that matter (backbones)*](GUESS-for-sna.html#keep-only-the-ties-that-matter-backbones-intermediate), [Merge duplicate edges into weights](#merge-duplicate-edges-into-weights-basic) and [Simplify a hairball with motifs](#simplify-a-hairball-with-motifs-intermediate).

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
highest(betweenness, 5) >> table(betweenness)  # the top five
[(grp[0].dept, len(grp)) for grp in groupBy(dept)] >> table(columns=["dept", "nodes"])
dept.distinct                               # every value once
table(dept == "dept4")                      # look at them in the data table
```

**How it works.** `highest(field, k)` gives the `k` largest, largest
first (`lowest` the smallest); `sortBy(field)` sorts everything, smallest
first. `groupBy(field)` returns one set per value, and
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

## What kind of graph is this? [Basic]{.level}

**You want** to know whether your network is a tree, planar, or hard to
cut apart, because that decides which layouts and measures suit it.

::: ingredients
**Ingredients:** `florentine.gdf`, `southern-women.gdf` · `graphTests`, `girth`, `cycleCounts`
:::

```python
makeFromGDF("florentine.gdf")
graphTests()
girth()                 # 3: the shortest cycle is a triangle
cycleCounts(5)          # {3: 3, 4: 2, 5: 3}
```

**How it works.** `graphTests()` prints one yes/no table. The 15
Florentine families and their 20 marriages make a simple, connected,
planar graph. It is not a tree, not outerplanar, and not biconnected: the
detail column counts 4 cut nodes (Medici, Albizzi, Salviati and Guadagni),
and pointing at the count lights them up. Each test is also a command that
returns `true` or `false`, for scripts:

| command | true when | why it matters |
|---|---|---|
| `isSimple()` | no self-loops or parallel edges | most measures assume it; see [Merge duplicate edges into weights](#merge-duplicate-edges-into-weights-basic) |
| `isConnected()` | every node can reach every other, ignoring direction | closeness, diameter and path length need it; see [Drop isolates and keep the main component](#drop-isolates-and-keep-the-main-component-basic) |
| `isAcyclic()` | no directed cycle (a DAG); for undirected edges, no cycle at all | a DAG has levels, which `dagLevel()` and `dotLayout()` use |
| `isTree()` | connected, with one edge fewer than nodes | tree layouts draw it with no crossings |
| `isBiconnected()` | connected, with no cut node | no single node can split it |
| `isTriconnected()` | connected after removing any two nodes | if also planar, `tutteLayout()` can draw it with no crossings |
| `isPlanar()` | it can be drawn with no edges crossing | any crossings are the layout's doing, not the data's |
| `isOuterplanar()` | it can be drawn with no crossings and every node on a circle | a circle layout can be clean, in the right order |

`girth()` is the length of the shortest cycle, and it prints the cycle.
`cycleCounts(5)` counts the cycles of each length up to 5. A girth of 3
means there are triangles, so clustering is above zero.

A two-mode network has no odd cycles, because every cycle alternates
between the two kinds of node:

```python
makeFromGDF("southern-women.gdf")
girth()                 # 4
cycleCounts(5)          # {3: 0, 4: 341, 5: 0}
```

If a network you think is two-mode has a girth of 3, some tie joins two
nodes of the same kind. `isBipartite()` checks directly and prints an odd
cycle when it fails.

**Variations.** `makeRandomTree(60, seed=1)` then `graphTests()` shows what
a tree looks like in the table: acyclic, tree, planar and outerplanar all
"yes", and 35 of the 60 nodes are cut nodes.

**Pitfalls.** Every test except `isAcyclic` ignores direction. Cycle counts
grow fast: *Les Misérables* has 467 triangles, 2,672 cycles of length 4 and
16,053 of length 5, so keep `cycleCounts` to short lengths on dense
networks (it stops with an error after `limit` steps). On large graphs
`graphTests()` skips the triconnected test; run `isTriconnected()` to force
it.

**See also.** [Components, bridges and cut points](#components-bridges-and-cut-points-basic) and [Layouts for particular shapes](#layouts-for-particular-shapes-intermediate).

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

These ignore edge weights, as networkx does; a `w` in front reads the
`weight` field instead: `wbetweenness`, `wcloseness`, `weigenvector`,
`wpagerank`, `whub`, `wauthority` (and `strength` for degree).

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

**Variations.** For three or more measures at once:

```python
plotScatterMatrix(degree, betweenness, closeness)
plotParallel(degree, betweenness, closeness, pagerank)
```

`plotScatterMatrix` draws a scatter for every pair, so you can see which
measures move together before you pick two to study. `plotParallel` draws
each node as a line across one axis per measure. Use it to find a profile,
such as nodes high on one measure and low on another. In both, dragging a
box selects the nodes inside it and grays the rest in every panel; in
`plotParallel`, boxes on several axes must all hold, so you can ask for
"high betweenness and low degree" with two drags.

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
{"average path length": averagePathLength(), "diameter": diameter()} >> table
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

`mds()` turns all the distances into coordinates at once (classical
multidimensional scaling): nodes few hops apart get close coordinates,
stored in `mds1`, `mds2`:

```python
makeFromGDF("karate.gdf")
mds()
scatterLayout(mds1, mds2)
club >> color
```

Two coordinates hold 59% of the variance of the karate club's distances,
and the first alone separates the two sides (its correlation with the side each
member chose is about 0.85, ignoring sign). Unlike a force layout, the result has no randomness, and
the fields can go into a model like any other measure. `mds(3)` adds a
third coordinate, `weight=` reads an edge field as a length.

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

Some methods answer a narrower question than "which groups are dense?":

```python
makeFromGDF("karate.gdf")
fluidClusters(2)                          # exactly 2 groups
eigenvectorClusters()                     # Newman's leading-eigenvector splits
v = voronoiClusters()                     # the nodes nearest each of a few centers
biComponentClusters()                     # pieces that survive losing any one node
```

- `fluidClusters(k)` gives exactly k groups, for when the number is known.
  Asked for two, it matches the karate club's real split far better (NMI
  0.84) than the best-modularity answer, which has four groups (0.59).
- `eigenvectorClusters()` splits the network in two by the leading
  eigenvector of the modularity matrix, then splits the parts again. It
  has no randomness, so it gives the same answer every run.
- `voronoiClusters()` picks a few central nodes (`v.seeds`: here members
  1, 25 and 34) and gives every other node to the nearest one. Use it when
  the groups should form around leaders or depots.
- `biComponentClusters()` finds the pieces that stay connected after any
  one node is removed. On the power grid that is a core of 248 stations
  and 130 small pieces hanging off it.
- `convolutionClusters(degree)` groups nodes by one number, cutting where
  the values are rare (the valleys of a smoothed histogram). In *Les
  Misérables* the degrees fall into 1–2, 3–22 and Valjean alone at 36.
- `dbscanClusters()` groups nodes that sit close together *in the drawing*
  and leaves stragglers as noise (−1). Comparing it with a community
  method shows whether the layout shows the communities you found.
- `showOnly(groupsOfSize(louvain_class, 10))` hides the communities with
  fewer than 10 members. On the visualization institutions, Louvain finds
  141 communities, and the 13 with ten or more hold 693 of the 932 nodes.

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
- On a small network, `optimalClusters()` finds the partition with the
  highest modularity there is, so you can see how far a fast method falls
  short. In the karate club the best is 0.4198. Louvain reaches it with 2
  of 10 seeds, gets 0.4188 with 5 of them (NMI 0.92 against the best), and
  0.4151 at worst. The method is exact and slow, so it refuses graphs over
  150 nodes.

```python
makeFromGDF("karate.gdf")
optimalClusters()
louvainClusters(seed=1)
compareClusters(louvain_class, optimal_class)
```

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

To see what a method does when you know the answer, plant the groups
yourself. `makeBlockModel(sizes, p_in, p_out)` joins pairs inside a group
with probability `p_in` and pairs across groups with `p_out`, and stores
each node's group in `block`:

```python
makeBlockModel([40, 40, 40], 0.2, 0.02)
louvainClusters(seed=1)
compareClusters(louvain_class, block)
infomapClusters();
compareClusters(infomap_class, block)
```

With `p_out=0.02` both methods find the three groups (NMI 0.90). At
`0.05`, a third of each node's ties leave its group: Louvain's answer
falls to 0.56 and Infomap returns a single community. At `0.1`, a node
has as many ties outside its group as inside, and the planted groups sit
at the limit below which no method can find them (Decelle et al. 2011). Louvain still reports 7 communities with modularity 0.20, but
`clusterSignificance()` gives z = −1.5: no better than chance.

The opposite mistake happens too. A 10 × 10 grid
(`makeLattice2DRandom(10, false)`) has no groups, only distance, yet
Louvain splits it into 6 communities with modularity 0.65, and
`clusterSignificance()` calls that highly significant (z = 11.5). Random
networks with the same degrees are not a fair baseline for a network laid
out in space, such as roads, power lines or contacts between neighbors.

**Pitfalls.** A significant modularity says there is structure, not that
this partition is the right one. Many quite different partitions have
nearly the same modularity, which is why `consensusClusters` and
`clusterAgreement` are worth a look.

## Communities when ties are missing [Intermediate]{.level}

**You want** communities you can trust in a sparse network, where many
ties that exist were never recorded: a survey that capped nominations, a
crawl that stopped early, a few weeks of messages.

```python
makeBlockModel([30] * 6, 0.12, 0.01)      # six planted groups, few ties each
louvainClusters(seed=1);
consensusClusters(runs=50);
edgeBoostClusters();
[(f, round(compareClusters(f, block), 2)) for f in [louvain_class, consensus_class, edgeboost_class]] >> table
```

**How it works.** Each node here has only about five ties, and nearly
a third leave its group. One Louvain run matches the planted groups with NMI
0.56. Fifty runs combined by `consensusClusters` reach 0.63.
`edgeBoostClusters` (EdgeBoost: Burgess, Adar and Cafarella 2016) also
runs 50 times, but before each run it adds a random batch of ties that
link prediction rates as likely: pairs with friends in common. Missing
ties inside a group tend to close such triangles, so the added ties
mostly fall inside groups. Pairs of nodes grouped together in many runs
become the communities, and it reaches 0.71.

**Variations.** `link="jaccard"`, `"adamic_adar"` or `"local_path"`
change how ties are scored, and `method="infomap"` (or `"leiden"`,
`"walktrap"`, `"labelpropagation"`) changes the clustering. The cutoff for
"together often enough" is chosen to give the steadiest groups;
`threshold=0.8` fixes it at 80% of the runs.

**Pitfalls.** The gain is largest in small, sparse networks. On a
2,000-node version of the same kind of network, consensus alone already
reaches NMI 0.89 and EdgeBoost adds only 0.01. When the network is dense
or the ties were all recorded, use `consensusClusters`.

## Small communities in a big network [Intermediate]{.level}

**You want** small, tight groups that modularity would lump together. In a
big network, modularity merges groups that are clearly separate but small
(its resolution limit, Fortunato and Barthélemy 2007).

```python
for c in range(30):                       # a ring of 30 cliques of 5, each tied to the next by one edge
    for a in range(5):
        addNode("c%d_%d" % (c, a))
for c in range(30):
    for a in range(5):
        for b in range(a + 1, 5):
            addEdge("c%d_%d" % (c, a), "c%d_%d" % (c, b))
    addEdge("c%d_4" % c, "c%d_0" % ((c + 1) % 30))
louvainClusters();
significanceClusters();
surpriseClusters();
[(f, len(set(getattr(n, f) for n in g.nodes))) for f in ["louvain_class", "significance_class", "surprise_class"]] >> table
```

**How it works.** Louvain finds 18 communities: it pairs up neighbouring
cliques, because in a network this size joining two cliques raises
modularity. `significanceClusters` (Traag, Krings and Van Dooren 2013) and
`surpriseClusters` (Aldecoa and Marín 2011; Traag, Aldecoa and Delvenne
2015) both find the 30 cliques. They ask how unlikely each community's
density is, given the density of the whole network, and a clique of five
is very unlikely at random however big the network around it is.
`surpriseClusters` also prints the exact surprise: here the chance of
putting 300 of the 330 edges inside these groups at random is 10^−556.

**Variations.** `initial=louvain_class` refines a partition you already
have instead; `runs=10` tries more starts.

**Pitfalls.** Significance favours small, dense groups. On the karate club
it finds 17 communities, most of them pairs and triangles, where Louvain
finds 4 and surprise 8. On large sparse networks surprise can also stop at
many small groups that a better search would merge, so compare with
`louvainClusters` before you trust either.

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
[("karate club", real[0], real[1]), ("same degrees", wired[0], wired[1]), ("same density", plain, None)] >> table(columns=["network", "clustering", "assortativity"])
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

**Variations.** A network laid out in space needs a second baseline, a
grid. The regional power grid's average path is 7.4 hops. A random
network with the same 400 nodes and 549 edges has 5.8, and a 20 × 20 grid
has 13.3: the power grid is much closer to the random end.

```python
makeFromGDF("power-grid-region.gdf")
averagePathLength()
makeSimpleRandom(400, 549)                # exactly 549 edges, placed at random
averagePathLength()
makeLattice2DRandom(20, false)            # a grid; true wraps it into a torus
averagePathLength()
```

Other generators: `makeKleinbergRandom(size, r)` adds one long link per
node to a grid, more often to near nodes as `r` grows. `makeLattice1DRandom`
makes a path or ring, `makeSimpleDirectedRandom(n, m)` a directed random
network, and `makeEppsteinRandom(n, m, r)` a random network whose degrees
follow a power law, without copying any real degrees.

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
same picture every time. For trees, levels, one focus node, planar graphs
and very large networks, see the next recipe.

## Layouts for particular shapes [Intermediate]{.level}

**You have** a network with a known shape: a tree, levels, a node you care
about, a planar mesh, or thousands of nodes. **You want** a layout that
uses that shape instead of a general force layout.

::: ingredients
**Ingredients:** `lesmis.gdf`, `org-hightech.gdf`, `world-airports.gdf`, `guess-imports.gdf` · `bubbleTreeLayout`, `multipartiteLayout`, `focusLayout`, `tutteLayout`, `pivotMDSLayout`, `routeEdges`
:::

A tree:

```python
makeRandomTree(60, seed=1)
bubbleTreeLayout()            # each subtree in its own circle
center()
```

![A random tree, each subtree in its own circle](img/core-bubble-tree.png)

Levels, one column each:

```python
makeFromGDF("org-hightech.gdf")
multipartiteLayout(level)     # 16 managers, 4 vice presidents, the president
```

One node's point of view:

```python
makeFromGDF("lesmis.gdf")
focusLayout(Valjean)          # rings at 1, 2 and 3 steps from Valjean
```

![Les Misérables from Valjean's point of view](img/core-focus.png)

A planar graph with no crossings:

```python
makeSample("dodecahedron")
tutteLayout()
```

![A Tutte drawing of the dodecahedron: no crossings](img/core-tutte.png)

Thousands of nodes:

```python
makeFromGDF("world-airports.gdf")
pivotMDSLayout()              # 3,257 airports in a fraction of a second
forceAtlas2Layout()           # then refine
```

Clean edges for a diagram:

```python
makeFromGDF("guess-imports.gdf")
dotLayout()
routeEdges("ortho")           # right-angled edges that go around the nodes
```

![Right-angled edges routed around the nodes](img/core-route.png)

**How it works.** Each layout uses what the shape guarantees.

- **Trees.** `bubbleTreeLayout()` puts each node at the middle of a circle
  that holds its subtree, so subtrees never overlap. On this 60-node tree
  it draws no crossings; `frLayout()` draws 38. Run
  [`graphTests()`](#what-kind-of-graph-is-this-basic) first if you aren't
  sure you have a tree. Both tree layouts work from a spanning tree, so
  they also run on graphs that aren't quite trees.
- **Levels.** `multipartiteLayout(field)` makes one column per value, in
  value order, and orders each column to cut crossings. `vertical=true`
  makes rows. It suits org charts, years, or kinds of node (person, phone,
  address).
- **A focus node.** `focusLayout(node)` puts the node in the middle and
  every other node on a ring at its distance in steps. Valjean meets 36
  characters directly, 38 more are two steps away, and only 2 are three
  steps away. Unlike `radialLayout`, it places each ring by the whole
  graph, not by a spanning tree, so the rest stays readable.
- **Planar graphs.** `tutteLayout()` pins a cycle on a circle and puts
  every other node at the average of its neighbors. For a planar,
  3-connected graph this draws no crossings when the pinned cycle is a
  face (a cycle with nothing inside it), and `tutteLayout()` picks the
  largest face it can find: the dodecahedron comes out with none.
  `tutteLayout(outer=[...])` pins a cycle of your choosing instead, for
  example the pentagon `girth()` finds.
- **Large graphs.** `pivotMDSLayout()` places nodes by their distances to
  50 pivot nodes. It took under a tenth of a second for 3,257 airports and
  18,930 routes, against about 3 seconds for `forceAtlas2Layout()`.
  Since layouts start from the current positions, a fast
  rough layout followed by a force layout is a good habit.
- **Edges.** `routeEdges()` moves edges, not nodes. It reroutes them
  around the nodes in their way: `"curved"` (the default), `"ortho"` (right
  angles, as in architecture diagrams) or `"polyline"`. Here it routed 106
  imports in 0.2 seconds. `straightenEdges()` undoes it.

**Variations.**

- `treemapLayout()` turns a tree into nested boxes. After
  `makeFromFolder()`, `treemapLayout(size)` gives each file an area by its
  size in bytes: a disk-usage map.
- `concentricLayout(degree, rings=4)` puts nodes on rings by the value of
  a field, highest in the center. `centralityLayout(betweenness)` does the
  same with a radius that follows the value exactly; on *Les Misérables*
  Valjean ends up in the center.
- `drlLayout()` and `lglLayout()` are force layouts built for tens of
  thousands of nodes; `lglLayout` suits big, tree-like networks.
  `sgdLayout()` minimizes stress (graph distance becomes drawn distance)
  and is often better than `kkLayout()`, but it stops at components of
  3,000 nodes.

**Pitfalls.** `routeEdges` needs nodes that don't overlap: run
`prismLayout()` first. It doesn't remove crossings; on a dense network the
routed edges cross more, not less. Any later layout straightens the edges
again.

**See also.** [Choose a layout](#choose-a-layout-basic), [What kind of graph is this?](#what-kind-of-graph-is-this-basic) and [Try settings side by side](#try-settings-side-by-side-intermediate).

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
freq >> width(1, 6)                 # edge widths, for an edge field
legendFor(dept)
```

**How it works.** `colorize` is for categories; `colorBy(field, low, high)`
is a gradient for numbers. Numbers get the middle of plasma by default
(`"plasma_mid"`), which keeps the ends readable on white and on black.
Any part of a palette can be named, and `_r` reverses it:
`degree >> color(palette="viridis[0.2:0.9]")`,
`palette="plasma_r"`. With `palette="pajek"`, whole-number classes get
Pajek's color for their number (0 cyan, 1 yellow, ...);
`order="rank"` starts at the first color whatever the numbers are. `resize(field, min, max)` scales sizes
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

**Variations.** Color is one channel. When you have two or three things to
show at once, give each its own:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
room >> color                 # fill: the class (10 of them)
borderBy(grade)               # outline: the grade, shared by its two classes
shapeBy(role)                 # circles for pupils, triangles for teachers
```

`shapeBy` is what `field >> shape` runs; it gives categories the most
distinct shapes first, so keep it to five values or fewer. `borderBy`
colors outlines by a field and leaves the fill free.
`labelSizeBy(degree, 0.8, 2)` scales labels from 0.8 to 2 times their
normal size, for when the labels, not the nodes, should carry the
emphasis.

Edges can carry a category without color too. In this bank network, 46 of
1,146 transfers belong to a laundering pattern:

```python
makeFromGDF("transfers-SIMULATED.gdf")
lineStyleBy(pattern)          # dashed, wavy, double... per pattern
edgeMarkBy(pattern)           # a dot, box, triangle... on each edge
```

Ordinary transfers, with no pattern, stay plain, so the 46 stand out in
any color scheme, and in black and white. `arrowheadBy(field)` varies the
arrowhead instead (triangle, swept, open, diamond…), which suits a
directed network where the head is already the part people look at.

If you use the same look on several networks, save it once:

```python
defineStyle("school", ["room >> color", "borderBy(grade)", "shapeBy(role)"])
makeFromGDF("school-contacts-SIMULATED.gdf")
applyStyle("school")
```

A style is a list of console lines. It is saved with the session, and the
style panel builds one for you from the current look.

If you come from R, you may know colors by R's names: `firebrick3`,
`grey80`, `steelblue4`. `colorNames("r")` loads all 657 of R's
`colors()`:

```python
makeFromGDF("florentine.gdf")
colorNames("r")
g.nodes.color = "grey80"
Medici.color = firebrick3
```

```python
colorNames("default")
```

A new name works bare (`firebrick3`) unless a field, command or variable
already has it, and always in quotes. A few names are in both sets and
mean different colors: R's `gray` is the X11 gray, a light 190 out of
255, where GUESS's is the middle gray, 128, and R's `orange` is redder.
In R mode those names take R's colors, and after `colorNames("default")`
GUESS's again. Colors set by R's own names are stored as numbers, so an
exported file shows the same color anywhere. Settings → Console → R
color names turns the mode on at every start.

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

**Variations.** `optimizeLabels()` keeps labels next to their nodes. When a
dense area has no room, `labelPlacement("particles")` searches further out
and draws a leader line to a label it moves away from its node; it is the
better choice for a printed figure, where nothing can be hidden on zoom.
`labelOutlines()` puts a halo in the background color around each label, so
labels stay readable where they cross edges.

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

# Choosing among methods

Most questions in network analysis have several methods that answer them.
There are seven common ways to find communities, a dozen ways to pick out a
backbone, and three ways to bundle edges, and they rarely agree. The `best`
commands run the candidates on your network and measure each result against
what the method is meant to deliver. They don't settle which one is right,
because that depends on what you want the result for. They do show what each
method gives up, and the charts below show whether the winner won by much.

## How the best commands rank methods [Basic]{.level}

**You want** to know which of several methods suits your network, and how
much better it is than the runner-up.

```python
makeFromGDF("karate.gdf")
t = bestClusters()
plotBest(t, measures=["modularity", "stability"])
```

![bestClusters on the karate club, drawn as a dot plot with a panel per measure](img/app-core-best-plot.png)

**How it works.** `bestClusters()` runs seven community methods and
measures each result: its modularity, its conductance, how much of the
network's weight falls inside communities, how stable it is from one random
seed to the next, and how well it agrees with the others. Each measure is
rescaled across the methods, from 0 for the worst to 1 for the best, and
the score is the average. In other words, a score says where a method falls
among the ones tried, not how good it is in any absolute sense. Leiden wins
here with 0.916; Infomap (0.867) and Louvain (0.84) are close behind.
Louvain finds the same four communities as Leiden (modularity 0.4198) but
loses points because a different seed sometimes gives a different answer
(stability 0.92 against 1.0).

A single score hides a good deal, and `plotBest(t)` puts it back. It draws
a panel per measure, with a row per method, best on top, and each panel says
which way is better (`measures=` picks the panels, here the two that split
Leiden from Louvain). A method that wins every panel is a safe choice. One
that wins on average while trailing on the measure you care about isn't.

Every `best` command's table works the same way. Pointing at a method's name
previews its result on the graph (its communities in color here), clicking
the name applies it, and `gallery=true` opens a small picture of each
result, best first. The winner is applied unless you pass `apply=false`.

**Variations.**

- `weights="modularity"` ranks by one measure alone, and
  `weights={"stability": 2, "modularity": 1}` counts stability twice.
- When you know the right answer for part of the network, give it:
  `bestClusters(truth=club)` adds agreement with the club's split (NMI) as a
  measure. Label propagation then wins, since it matches the split best
  (NMI 0.69 against Louvain's 0.59) even though its modularity is lower.
- `bestClusters(gallery=true)` outlines each community with its convex
  hull, and `gallery="ellipses"` with an ellipse.
- The other commands in this family are `bestLayout` ([Try settings side by
  side](#try-settings-side-by-side-intermediate)), `bestModel` (*SNA*),
  `bestAttack` (*Infrastructure*) and `bestCommunication` (*Brain*), and the
  recipes that follow.

**Pitfalls.** Since scores are relative, adding a poor method to the list
raises everyone else's. A method scoring 0 is only the worst of those
tried, and it may still be perfectly good. Read the measures, not just the
score.

## Choose a backbone [Intermediate]{.level}

**You have** a weighted network too dense to read. **You want** the
backbone that keeps the most of its structure.

::: ingredients
**Ingredients:** `lesmis.gdf` · `bestBackbone` · `plotBest` · `backboneSweep`
:::

```python
makeFromGDF("lesmis.gdf")
t = bestBackbone(gallery=true)
```

![Each backbone of Les Misérables in orange over the faded network, best first](img/app-core-best-backbone.png)

**How it works.** `bestBackbone()` extracts eight backbones from the 254
co-appearances among the 77 characters and measures what each keeps: the
share of nodes, of weight and of each node's strength, whether the network
stays in one piece, whether its communities and distances survive, and how
alike its degree and weight distributions stay. The methods that rank edges
(disparity, noise, threshold and the rest) are cut to the same size, 20% of
the edges, so they compete on equal terms. Quadrilateral (0.86) and
Pathfinder (0.848) come out on top. Each keeps a little under half of the
edges and leaves every character connected. The spanning tree (0.723)
keeps 30% and also connects everyone, but it has no triangles left at all.
In the gallery each backbone is drawn in orange over the faded network, so
the difference is easy to see: the 20% methods leave the minor characters
stranded.

Is a backbone better than simply keeping the heaviest edges? `plotBest(t)`
answers that directly. For each backbone it draws an orange diamond for a
plain weight cut of the same size, and a method whose dot sits on the
wrong side of its diamond does no better than a threshold.

```python
plotBest(t)
backboneSweep()
```

The trouble with comparing ranked methods at 20% is that 20% was an
arbitrary choice. `backboneSweep()` cuts each method at twenty sizes and
draws a line of the largest component's share against the share of edges
kept. At 20% of the edges, LANS keeps 40% of the characters in one piece,
the disparity filter 38%, a weight threshold 31% and the noise-corrected
filter only 16%. By half the edges, LANS is at 84%. A cross on each line marks
where a method with p-values stops at alpha = 0.05, which is the size it
would choose for itself.

**Variations.**

- `bestBackbone(keep=0.1)` sets the size of the ranked methods to 10%.
- `bestBackbone(["disparity", "lans"], alpha=0.05, fdr=true)` cuts the
  methods with p-values at a significance level instead, corrected for
  testing every edge at once (Benjamini–Hochberg).
- `backboneSweep(measure="communities")` follows another measure as the
  backbone grows.

**Pitfalls.** A backbone keeps edges, not meaning. When the weights are
counts of co-appearances, as here, a heavy edge between two major
characters is expected, and the methods that correct for node strength
(disparity, noise, LANS) are right to discount it. Which correction you want
is a question about your data, and no score answers it.

**See also.** [*SNA: Keep only the ties that matter (backbones)*](GUESS-for-sna.html#keep-only-the-ties-that-matter-backbones-intermediate) and [Thin a dense network](#thin-a-dense-network-intermediate).

## Is the backbone reading the weights? [Intermediate]{.level}

**You have** a backbone. **You want** some reason to believe the edges it
keeps are signal rather than noise.

```python
makeFromGDF("lesmis.gdf")
backboneShuffle()
```

![How many edges each backbone keeps from the real weights (filled) and from shuffled ones (hollow)](img/app-core-best-shuffle.png)

**How it works.** `backboneShuffle()` asks whether a method is reading the weights
at all. It shuffles the weights among the edges twenty times, which keeps
the network but destroys whatever the weights meant, and counts what each
method keeps. LANS keeps 43% of the edges from the real weights and 29%
from shuffled ones, and Pathfinder 46% against 35%. The disparity filter is
the odd one out: it keeps 3.5% of the real edges and 6.2% of the shuffled
ones. On this network, then, its test finds more structure in noise than
in the data.

Methods that keep a fixed share of the edges, such as a threshold or the
k strongest per node, keep the same number either way and are left out of
the chart.

**Pitfalls.** A method that keeps fewer edges from shuffled weights isn't
proven right; it has only passed a test a bad method would fail. Twenty
shuffles give a rough range, and `runs=100` a steadier one.

## Choose a sampling method [Intermediate]{.level}

**You want** to study a sample of a network that is too big to handle
whole, and you want the sample to look like the network.

```python
makeFromGDF("lesmis.gdf")
t = bestSample(n=0.3)
plotBest(t)
```

**How it works.** `bestSample(n=0.3)` draws three samples of 30% of the
nodes with each of ten methods and compares them with the whole network on
four distributions: degrees, clustering coefficients, distances and
component sizes. Each measure is one minus the largest gap between the two
cumulative distributions (the Kolmogorov–Smirnov distance), so 1 means the
sample has the network's shape exactly. A random walk wins (0.911), and
Metropolis (0.874) and the induced subgraph of random nodes (0.858) follow.
Picking nodes or edges at random and keeping only the edges drawn with them
does badly (0.436 and 0.079). The sample falls apart into small pieces, so its
components look nothing like the network's.

`plotBest` marks the `nodes` method as the baseline, because it is what
most people would do without thinking. Pointing at a method's name shows one
of its samples on the graph.

**Pitfalls.** The winner depends on the measure you care about. Traceroute
sampling keeps distances best (0.912) but distorts clustering badly
(0.283). With `weights="hops"` it wins. On a network this small, three
samples are a thin basis; `samples=10` steadies the averages.

## Choose seeds for spreading [Intermediate]{.level}

**You want** to start something spreading (a rumor, a product, a vaccine
campaign in reverse) from a few nodes, and you want to know whether a
simple rule picks them as well as an optimizer.

```python
makeFromGDF("lesmis.gdf")
t = bestSeeds(3)
plotBest(t)
```

**How it works.** `bestSeeds(3)` picks three seeds seven ways: greedy
influence maximization, the three nodes with the highest degree, PageRank,
coreness, collective influence or betweenness, and three at random. Each
set of seeds is scored by how many characters a cascade starting from it
reaches on average, with every contact passing it on with probability 0.1,
estimated from the same 10,000 samples for every method. The optimizer
reaches 17.3 characters, and the top three by degree reach 17.1. Random
seeds reach 6.3. In other words, on this network the simplest rule gets
within 1% of the optimizer, and nearly any sensible rule beats chance by a
factor of two or more.

**Variations.** `gallery=true` draws each method's seeds in red and shades
every other node by how likely it is to be reached. `model="linear"` uses
the linear threshold model instead of the cascade.

**Pitfalls.** Seeds chosen by degree tend to share neighbors, so their
reach overlaps. With `beta=0.1` that hardly matters here, but it can
matter on networks with dense cores, and more so as k grows, which is where
the optimizer earns its keep.

## Choose an embedding [Advanced]{.level}

**You want** coordinates for every node, to use in a classifier or a
similarity search, and you want the method that captures the network best.

```python
makeFromGDF("karate.gdf")
t = bestEmbedding()
plotBest(t)
```

**How it works.** `bestEmbedding()` embeds the network five ways in eight
dimensions and gives each two tests. In the first, 10% of the edges are
hidden, the network is embedded without them, and the method has to rank
the hidden pairs above pairs that were never linked (the area under the
curve, where 0.5 is chance). In the second, k-means on the coordinates
should find the communities Louvain finds. SVD predicts links best (0.722),
node2vec finds the communities best (0.703), and node2vec wins overall
(0.921). The spectral embedding scores 0.306 on the link test, worse than
chance, since its vectors describe the network's large-scale shape, and
the cosine of two of them says little about a single missing edge. Pointing at a
method's name moves the nodes to its first two coordinates; clicking it
keeps the coordinates and lays the graph out by them.

**Pitfalls.** The karate club has 78 edges, so hiding 10% leaves eight to
test, and that is too few to trust. With `seed=3` the same command gives
SVD an AUC of 0.75 instead of 0.722, and FastRP (`random`, a random
projection smoothed over the network) wins the link test with 0.822. Only
spectral's last place survives every seed. On a network this small, run
it with several seeds before believing a ranking.

## Choose an edge bundling [Intermediate]{.level}

**You want** to draw a dense network with its edges bundled into flows,
and you want the bundling that saves the most ink without bending edges
out of recognition.

```python
makeFromGDF("lesmis.gdf")
bestBundling(gallery=true)
```

![Three bundlings of Les Misérables side by side, best first](img/app-core-best-bundling.png)

**How it works.** `bestBundling()` bundles the edges three ways (MINGLE,
force-directed and path bundling) and measures two things. The first is ink:
the drawing is cut into a fine grid, and the share of cells the edges no
longer pass through is the ink saved. The second is distortion: how much
longer the drawn edges are than straight ones. Path bundling wins (0.827),
saving 27% of the ink while lengthening edges by 5%. Force-directed
bundling saves only 10%, and MINGLE saves 15% but lengthens edges by 12%.
Pointing at a method's name shows its bundles on the graph; clicking it
keeps them.

**Pitfalls.** Bundling is a drawing, not an analysis: an edge inside a
bundle can no longer be followed by eye from end to end. Any layout
straightens the edges again.

## Choose a summary [Advanced]{.level}

**You want** a short description of a network: a handful of groups and
structures that says most of what the edges say.

```python
makeFromGDF("lesmis.gdf")
bestSummary(apply=false)
```

**How it works.** `bestSummary()` treats each summary as a guess at which
pairs are linked and asks how many bits it saves over describing the
network as noise (the minimum description length idea behind VoG). The
supergraph (0.923), which groups the characters into supernodes and
links the groups (40 groups and links in all), and VoG's structures
(0.922), five cliques, stars and chains, end up nearly tied. The structures compress a little better (21% against 18%), but get
more pairs wrong (45% of the edges against 34%). k-SNAP, started without a
field to group by, stops at a single group and summarizes nothing.

**Variations.** `louvainClusters(seed=1);` and then
`bestSummary(by=louvain_class, apply=false)` start k-SNAP from the
communities instead, and `gallery=true` draws each summary with its groups
in color.

**Pitfalls.** A summary that compresses well isn't necessarily one a
person can read: 40 groups and links are still a lot to take in. The
`size` column counts what a reader would have to look at.

## Choose a link predictor [Intermediate]{.level}

**You want** to guess which missing ties are most likely to exist, and you
want the scoring rule that guesses best on your network.

```python
makeFromGDF("karate.gdf")
t = bestLinks()
plotBest(t)
```

**How it works.** `bestLinks()` hides 10% of the edges three times over,
scores every unlinked pair with each rule, and checks how high the hidden
edges rank (AUC) and how many of the top 20 guesses are hidden edges
(precision). Resource allocation wins (AUC 0.697), with Adamic–Adar (0.690)
and common neighbors (0.665) close behind. Jaccard trails at 0.574 and gets none
of its top 20 right. The three leaders all reward shared neighbors with few
other ties, and the club's two factions are full of those. Clicking a
rule's name runs `predictLinks` with it.

**Pitfalls.** The spread columns are as informative as the means: with
eight hidden edges per round, the AUCs vary by about 0.06 from round to
round, more than the gap between the top three. `folds=10` narrows it.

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

**Variations.** A morph shows the change as motion, which is hard to study
for long. `sideBySide("before")` splits the display instead: the live graph
on the left and the saved state on the right, as it was saved. Pointing at
a node on one side highlights it on the other. On the right, nodes that
exist only there get a green border, and nodes that exist only on the left
show as faint red ghosts. Here the live graph has lost the instructor, so
he appears only on the right, with a green border.
`sideBySide("before", "after")` compares two saved states, and
`sideBySide(false)` closes the split.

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

**Variations.** With ranges you can also ask who was around at the same
time, without changing what is shown:

```python
makeFromGDF("karate.gdf")
addRange(m1, "1970-1972")
addRange(m34, "1971-1973")
addRange(m2, "1968-1969,1972")
addRange(m3, "1970")
getRange(m2)                                # '1968-1969,1972'
searchOverlap("1972")                       # [m1, m34, m2]: present at some point in 1972
searchContained("1969-1972")                # [m1, m3]: present only within 1969-1972
```

`searchOverlap` answers "who was there during this period", for example
everyone whose term overlapped a scandal. `searchContained` finds those
who came and went inside it. `showTime(1971)` then shows 32 of the 34
members: the 30 without a range are always shown, and of the four with
one, only `m1` and `m34` were present in 1971.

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
plotTrajectory(highest(degree, 3))         # the three hubs, state by state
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

**Variations.** A figure for a paper usually needs notes and a legend that
says exactly what you mean:

```python
drawText(m1, "instructor")                   # a note above a node; it moves with the node
drawText(m34, "administrator")
drawLine(0, 0, 60, 0, on=m34, arrow=true)    # an arrow measured from m34's middle
l = Legend(club, "faction")                  # a legend with your own title
betweenness >> color(yellow, red)
GradientLegend(betweenness, "betweenness")   # a color ramp for a number
```

- `drawText`, `drawLine` and `drawRect(x, y, w, h, fill="255,200,0,60")`
  draw in graph coordinates, so they stay in place as you zoom, and they go
  into the SVG and PDF. `on=node` ties a drawing to a node.
- `legendFor(field)` writes the legend for you. `Legend(field, title)` does
  the same with your own title, and `Legend()` starts an empty one that you
  fill with `l.add(m1, "instructor")`. `GradientLegend(field, title)` shows
  a numeric field's color ramp from lowest to highest.
- `exportTikZ("karate.tex")` writes the graph as a TikZ picture, for a
  LaTeX paper whose figures should share its fonts. The first lines of the
  file list the `\usetikzlibrary` line it needs.
- `exportEPS("karate.eps", legends="right")` is for journals that still
  ask for EPS. It holds an image of the view, not vector shapes, so prefer
  PDF when it is accepted. `legends="right"` puts the legends beside the
  graph so they don't cover it.
- `printFigure(legends="right", background="white")` prints the whole graph
  through the system's print dialog, with a white background on a dark
  display to save ink.

**Pitfalls.** TikZ is built from the node and edge fields alone, so it
leaves out `drawText` notes, legends, hulls and bundled edges. Use SVG or
PDF for a figure that needs them.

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
first = highest(degree, 1)[0]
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
