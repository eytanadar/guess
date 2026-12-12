---
title: "GUESS for Archaeology"
subtitle: "Roman roads, ceramic similarity, proximity and visibility networks, spatial interaction models, missing data and co-authorship, with a site-similarity explorer"
---

# Why networks?

Archaeologists rarely observe interaction directly. What survives is
where people lived, what they made and used, and what they could see
and reach. Networks turn those traces into relations that can be
compared and tested:

- Which settlements did a road system depend on?
- Do sites that made their pots the same way cluster by region, or by
  something else?
- With only site locations, which sites are plausible neighbours, and
  which could see each other's signal fires?
- Where would flows concentrate if size followed interaction?
- How much of a result survives the sites that were never found?

This book follows Tom Brughmans and Matthew A. Peeples, *Archaeological
Network Science* (Cambridge University Press, 2023), and its online
companion, which works the same examples in R. The recipes use the
companion's own data, read at run time from its public repository
(github.com/mpeeples2008/ArchNetSci). The companion is licensed CC
BY-NC-ND 4.0, so nothing is copied into GUESS: each recipe downloads
what it needs with `download()`. Cite the book and the original sources
named in each recipe.

- **Sites are nodes.** Locations come as latitude and longitude, or as
  UTM eastings and northings. The companion jitters site locations by
  up to 10 km to protect them.
- **Edges are inferred relations:** roads, similar assemblages, lines of
  sight, or modelled flows. Each recipe says which, because the meaning
  of every measure depends on it.

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
```

Every recipe starts by defining `book`, the folder the data come from.

**More networks.** Past Networks (pastnetworks.org), run by the Past
Social Networks Project at Aarhus University, catalogues network data
about the human past: Roman transport (ORBIS), visibility networks,
papyri, inquisition registers and more. It holds descriptions and
links, not files. Each record names its own licence and where the
data live; many are CSV files that `download()` and `makeFromCSV` can
read directly. The recipe *Who named whom* uses one of them.

# Roads and routes

## The Roman roads of Hispania [Basic]{.level}

**You want** the road network of Roman Iberia on a map, with the towns
that most routes pass through standing out.

::: ingredients
**Ingredients:** `download` · `makeFromCSV` · `geoLayout` · `geoDistance` · `wbetweenness`
:::

The data are Pau de Soto's digitisation of the roads of the Iberian
Peninsula (de Soto and Carreras 2021), as prepared for the companion:
122 towns and 127 road segments, each with its length.

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromCSV(download(book + "Hispania_roads.csv"), download(book + "Hispania_nodes.csv"))
for v in g.nodes:
    v.label = v.label.strip('"')
geoLayout()
geoDistance()
print(round(sum(e.km for e in g.edges)), "km of road between", len(g.nodes), "towns")
resize(wbetweenness, 6, 40)
colorBy(wbetweenness, "lightgray", "darkred")
for v in sortBy(wbetweenness)[-6:]:
    v.labelvisible = True
```

![Roman roads of Hispania, towns sized by how many shortest routes (by length) pass through them](img/arch-roads.png)

**How it works.**

- `download` saves each file in the working folder and returns its
  name, so `makeFromCSV` reads it as if it were local.
- The towns' names arrive wrapped in quotes in this file;
  `strip('"')` removes them.
- `geoLayout` finds the `lat` and `long` fields and draws the towns on
  a map. `geoDistance` stores each road's great-circle length in `km`.
  The file's own `weight` is the same straight-line length (they agree
  to within 0.2 km), not the distance along the road's winding course.
- `wbetweenness` counts shortest paths by edge weight, here the road
  length: Augusta Emerita (Mérida) and Caesaraugusta (Zaragoza), both
  provincial capitals, are among the towns most routes go through.

**Variations.**

- `shortestPath(a, b, weight=km)` is the shortest route by distance;
  colour it to compare with the straight line.
- The companion's whole-Empire roads come from the Barrington Atlas as
  digitised by the Ancient World Mapping Center; Stanford's ORBIS adds
  travel times by road, river and sea.

## Where the network would break [Intermediate]{.level}

**You want** the towns and roads whose loss would cut the network
apart.

::: ingredients
**Ingredients:** `cutNodes` · `bridges` · `isPlanar` · `components`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromCSV(download(book + "Hispania_roads.csv"), download(book + "Hispania_nodes.csv"))
for v in g.nodes:
    v.label = v.label.strip('"')
geoLayout()
cuts, links = cutNodes(), bridges()
print(len(cuts), "towns and", len(links), "roads would each split the network")
cuts.color = red
cuts.labelvisible = True
links.color = red
links.width = 4
print("planar:", isPlanar())
```

**How it works.** A cut node (articulation point) is a town whose
removal leaves the rest in more than one piece; a bridge is the same
for a road. Here 8 towns and 7 roads are single points of failure. The
network is not planar: some roads cross without a junction, as roads do on a
map.

**Variations.** `robustness()` asks how fast the network falls apart as
towns are removed at random or largest first.

# Similar things, similar people

## Ceramic similarity with Brainerd-Robinson [Basic]{.level}

**You want** a network of sites linked when their pottery was made the
same way, as Peeples (2011, 2018) built for the Cibola region of
Arizona and New Mexico.

::: ingredients
**Ingredients:** `makeFromSimilarity(method="brainerd-robinson")` · `makeFromCSV(id=)` · `colorize`
:::

`Cibola_clust.csv` counts, for each of 31 sites, the corrugated cooking
pots in each of ten technological clusters (how the pots were made).

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromSimilarity(download(book + "Cibola_clust.csv"), threshold=0.65, method="brainerd-robinson")
makeFromCSV(download(book + "Cibola_attr.csv"), id="Site")
for v in g.nodes:
    v.x, v.y = v.x / 200, -v.y / 200
colorize(Region)
legendFor(Region)
g.nodes.labelvisible = True
center()
print(len(g.edges), "links among", len(g.nodes), "sites")
```

![Cibola sites at their (jittered) locations, linked when their cooking pots are at least 65% alike](img/arch-cibola.png)

**How it works.**

- **Brainerd-Robinson** is archaeology's standard similarity for
  assemblages (Robinson 1951). Each site's counts become proportions,
  and two sites' similarity is 1 minus half the summed differences: 1
  for the same mix, 0 for nothing in common. The traditional scale runs
  0 to 200; GUESS uses 0 to 1, as the companion does.
- `threshold=0.65` keeps pairs at least 65% alike. That reproduces the
  companion's published Cibola network edge for edge (167 links).
- The site table has no `Id` column: `id="Site"` names the column that
  holds the names. Its `x` and `y` are UTM coordinates, so the sites
  land at their places (scaled down to screen units, with north at the
  top).

**Variations.** Raise the threshold to see the strongest similarities
only, or use `count=3` to link each site to its three most similar.

## Does similarity follow region? [Intermediate]{.level}

**You want** to know whether technological similarity follows the
regions archaeologists have drawn.

::: ingredients
**Ingredients:** `louvainClusters` · `compareClusters` · `qapCorrelation` · `ergm`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromSimilarity(download(book + "Cibola_clust.csv"), threshold=0.65, method="brainerd-robinson")
makeFromCSV(download(book + "Cibola_attr.csv"), id="Site")
for v in g.nodes:
    v.x, v.y = v.x / 200, -v.y / 200   # UTM metres to screen units, north up
louvainClusters()
colorize(louvain_class)
g.nodes.labelvisible = True
center()
print("agreement with region (NMI):", round(compareClusters(louvain_class, Region), 2))
qapCorrelation("edges", (Region, "same"))
print(ergm("edges + nodematch(Region) + nodematch(Great_Kiva)"))
```

**How it works.**

- **Communities.** Louvain finds four groups of similar sites. Their
  agreement with the eight regions (normalised mutual information,
  0.56) is clear but partial: some regions share their technology.
- **QAP** correlates "linked" with "in the same region" over every pair
  of sites, against a null from shuffling the sites: a test that
  respects the network's dependence.
- **ERGM.** With the number of links fixed (`edges`), a pair in the
  same region is far more likely to be linked (`nodematch.Region`,
  positive and significant). Sharing a kind of great kiva adds nothing
  (estimate −0.06, p = 0.8).

**Pitfall.** Adding triangle closure (`gwesp(0.25)`) makes this model
unstable on 31 sites; the estimates run to extremes or the fit fails as
degenerate. The companion's ERGM chapter discusses why; check any
model with `ergmGOF`.

## Public architecture in the Chaco World [Intermediate]{.level}

**You want** to see whether the sites with great houses, the Chaco
World's public architecture, were also central in ceramic similarity
around A.D. 1050–1100.

::: ingredients
**Ingredients:** `makeFromSimilarity` · `eigenvector` · `qapCorrelation`
:::

The Southwest Social Networks project (Mills et al. 2013; now cyberSW)
apportioned ware counts at 223 Chacoan sites to fifty-year intervals.

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromSimilarity(download(book + "AD1050cer.csv"), threshold=0.75, method="brainerd-robinson")
makeFromCSV(download(book + "AD1050attr.csv"), id=0)
for v in g.nodes:
    v.x, v.y = v.EASTING / 200, -v.NORTHING / 200
center()
colorize(CSN_macro_group)
resize(eigenvector, 4, 30)
import numpy as np
r = np.corrcoef([v.GH_Count for v in g.nodes], [v.eigenvector for v in g.nodes])[0, 1]
print(f"great houses vs eigenvector centrality: r = {r:.2f}")
qapCorrelation("edges", (CSN_macro_group, "same"))
```

**How it works.** With `threshold=0.75` the network has about as many
links (7,251) as the companion's binarised Chaco network. Eigenvector
centrality hardly tracks the number of great houses (r ≈ 0.08): the
sites with public architecture were not the hubs of ceramic
similarity. Similarity does follow the macro-regions (QAP r ≈ 0.22, p
< 0.01).

**Variations.** `plotScatter(GH_Count, eigenvector)` shows the points;
`missingData(eigenvector)` asks whether a sample this size can rank
sites reliably (see *What if sites are missing?*).

# Networks in space

## Proximity networks for Iron Age sites [Basic]{.level}

**You want** plausible neighbours among 86 Iron Age settlements of the
Guadalquivir valley in southern Spain (Keay and Earl 2011; Brughmans et
al. 2014), from their locations alone.

::: ingredients
**Ingredients:** `proximityGraph` · `saveState` · `stateGallery`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
g.clear()   # a table of sites alone would add to the open graph
makeFromCSV(download(book + "Guadalquivir.csv"), id="SiteNo")
geoLayout()
for m in ["mst", "relative", "gabriel", "delaunay"]:
    proximityGraph(m)
    saveState(m)
proximityGraph("distance", distance=5)
saveState("within 5 km")
stateGallery()
```

![Five proximity networks of the same sites, from sparsest to densest](img/app-arch-proximity.png)

**How it works.** `proximityGraph` replaces the edges with one of the
standard models of who is near whom, each a subset of the next:

| method | links i and j when | here |
|---|---|---|
| `mst` | they are on the shortest tree connecting every site | 85 links |
| `relative` | no third site is nearer to both | 96 |
| `beta` (`beta=1.5`) | an empty lens between them | between the two |
| `gabriel` | the circle with them as diameter holds no other site | 145 |
| `delaunay` | their Voronoi (Thiessen) cells touch | 244 |
| `knn` (`k=`) | either is among the other's k nearest | |
| `distance` (`distance=`) | they are within that distance | 133 at 5 km, in 31 pieces |

Lengths go into the edge field `length` (km, from latitude and
longitude). The distance network is the only one that can fall apart:
at 5 km the valley's sites form 31 separate groups.

**Variations.** `proximityGraph("knn", k=2)`; compare each with the
lines of sight in the next recipe.

## Lines of sight between Himalayan forts [Intermediate]{.level}

**You want** the network of forts in Garhwal (Uttarakhand, India) that
could see each other, as Rawat and colleagues (2020) mapped it.

::: ingredients
**Ingredients:** `makeFromCSV(source=, target=)` · `remove` · `louvainClusters`
:::

The edge file lists every pair of the 193 forts within 25 km, with the
distance and whether one is visible from the other (computed in a GIS
from an elevation model).

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromCSV(download(book + "Himalaya_visibility.csv"), download(book + "Himalaya_nodes.csv"),
            source="nodeID1", target="nodeID2")
remove(Visible == false)
geoLayout()
print(len(g.edges), "lines of sight; mean length", round(sum(e.Distance for e in g.edges) / len(g.edges) / 1000, 1), "km")
remove(Distance > 15000)
louvainClusters()
colorize(louvain_class)
```

**How it works.** `source=` and `target=` say which columns hold the
pair. `remove(Visible == false)` keeps the 346 pairs with a line of
sight. Large fire and smoke signals carry about 25 km; the companion
looks for communities among the lines of sight up to 15 km, which here
split the forts into many small groups (58) that could signal among
themselves. A fort's number of lines of sight is unrelated to its
elevation in these data (r ≈ −0.02).

# Flows between places

## Rihll and Wilson's Greek city states [Intermediate]{.level}

**You want** to see which places would grow into centres if each
attracted flows in proportion to its size, as Rihll and Wilson (1987)
modelled Greece in the 9th–8th centuries B.C.

::: ingredients
**Ingredients:** `interactionModel("retail")` · `resize` · `colorize`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
g.clear()   # a table of sites alone would add to the open graph
makeFromCSV(download(book + "Rihll_Wilson.csv"), id="SiteID")
for v in g.nodes:
    v.label = v.Name
geoLayout(Latitude_N, Longitude_E)
interactionModel("retail", alpha=1.05, beta=0.1, lat=Latitude_N, lon=Longitude_E)
resize(W, 4, 40)
colorize(terminal)
(terminal == true).labelvisible = True
print(sorted(v.label for v in g.nodes if v.terminal))
```

![Rihll and Wilson's model: terminal places (labelled) and each place's largest flow](img/arch-retail.png)

**How it works.**

- Every place starts the same size. Each sends out one unit of flow,
  shared among destinations by attractiveness W^alpha and distance
  (exp(−beta·d), d in km). W then grows where more arrives, until it
  settles.
- **Terminal places** take in more than their own largest outflow:
  the centres the model finds with no information about size. With
  alpha 1.05 and beta 0.1 these are 14 places, among them Athens,
  Thebes, Megara and Argos, the same as the companion's.
- The edges are each place's largest flow to another place, so the
  drawing shows which centre each place leans towards.

**Variations.** `alpha=1.15` (returns to scale) leaves 7 terminals;
`beta=0.35` (costly travel) gives 17, all small and local. The model
returns the full flow matrix: `m = interactionModel(...)`, then
`m.show()`.

## Gravity and radiation in the Bolivian altiplano [Advanced]{.level}

**You want** to compare two classic models of interaction among Late
Intermediate period settlements of the Wankarani region, with site area
standing in for population.

::: ingredients
**Ingredients:** `interactionModel("gravity")` · `interactionModel("radiation")` · `remove`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
g.clear()   # a table of sites alone would add to the open graph
makeFromCSV(download(book + "Wankarani_siteinfo.csv"), id="SiteNo")
remove((Period != "Late Intermediate") | (Type != "habitation"))
for v in g.nodes:
    v.x, v.y = v.Easting / 20, -v.Northing / 20
center()
interactionModel("gravity", size=Area, beta=0.0001, x=Easting, y=Northing, edges=0.05)
resize(inflow, 4, 40)
```

**How it works.**

- **Gravity:** the flow between two sites grows with both sizes and
  falls with distance, T = size_i · size_j · exp(−beta·d). The
  coordinates are UTM metres (`x=Easting, y=Northing`), so beta is per
  metre: 0.0001 is 0.1 per km. `edges=0.05` draws the strongest 5% of
  flows.
- **Radiation** (Simini et al. 2012) has no distance parameter: flow
  from i to j depends on how much population lies closer to i than j
  does. `interactionModel("radiation", size=Area, x=Easting,
  y=Northing)` runs it on the same sites.
- In both models a site's total inflow follows its area closely
  (r ≈ 0.98 for gravity, 0.90 for radiation): with size as an input,
  the big sites are the centres by construction. The retail model of the
  previous recipe is the one that finds centres without being told.

# Uncertainty and the record

## What if sites are missing? [Intermediate]{.level}

**You want** to know how far a centrality ranking can be trusted when
some sites were never found or never dated, as in every archaeological
network.

::: ingredients
**Ingredients:** `missingData`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromCSV(download(book + "Hispania_roads.csv"), download(book + "Hispania_nodes.csv"))
geoLayout()
missingData(betweenness, trials=100)
missingData("degree", kind="edges", trials=100)
```

**How it works.** `missingData` removes a random share of the nodes (or
edges) many times, recomputes the measure, and compares the surviving
nodes' values with the full network's by rank correlation (Spearman's
rho). On the road network, betweenness is fragile: with 10% of towns
missing the ranking correlates about 0.84 with the full one, and with a
third missing about 0.6, because a missing town reroutes every path
through it. Degree with missing roads holds up much better (about 0.95
with 10% missing). This is the companion's chapter on uncertainty
(after Borgatti et al. 2006); the chart shows the mean and the 5th–95th
percentile band.

**Variations.** Sites are rarely missing at random: remove the smallest
first with a loop over `sortBy(Area)` inside `with scratch():` and
compare.

## Who writes archaeological network research [Basic]{.level}

**You want** the co-authorship network of the field itself, from the
companion's bibliography of more than 400 publications that use formal
network methods in archaeology (Brughmans and Peeples 2017).

::: ingredients
**Ingredients:** `makeFromCooccurrence` · `components` · `betweenness`
:::

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromCooccurrence(download(book + "biblio_attr.csv"), "Authors")
showOnly(giantComponent())
resize(count, 4, 30)
for v in sortBy(betweenness)[-8:]:
    v.labelvisible = True
frLayout()
```

**How it works.** Each publication lists its authors separated by
semicolons; `makeFromCooccurrence` links every pair on the same paper,
with `count` the author's number of papers. The 278 authors fall into
119 separate groups: 70 authors never wrote with anyone else on the
list, and most other groups have two or three people. The largest group
has 66 authors; the recipe keeps it and labels the eight with the
highest betweenness, the people who link its teams.

**Variations.** `makeFromTwoMode` with the `Publication Title` column
gives the author–venue network of the book's Fig. 2.8.

## Who named whom before the inquisitors [Intermediate]{.level}

**You want** the network of incriminations in the inquisition register
of Bologna, 1291–1310: who named whom as a heretic, and who was named
most.

::: ingredients
**Ingredients:** `download(url, filename)` · `makeFromCSV(source=, target=, id=)` · `indegree` · `outdegree`
:::

The data are Katia Riccardo, David Zbíral, Zoltán Brys and Tomáš
Hampejs's coding of the register (Zenodo, 2024, CC BY 4.0), found
through Past Networks: 663 people, each with gender, status, religious
affiliation and treatment, and 1,074 "named" links.

```python
zen = "https://zenodo.org/api/records/13935366/files/"
makeFromCSV(download(zen + "df_edges.tsv/content", "bologna_edges.tsv"),
            download(zen + "df_nodes.tsv/content", "bologna_nodes.tsv"),
            source="from", target="to", directed=true, id="name")
Node.group = "other"
for v in g.nodes:
    if v.cathar_aff or v.apostle_aff:
        v.group = "Cathar" if v.cathar_aff else "Apostle"
colorize(group)
resize(indegree, 3, 30)
for v in sortBy(outdegree)[-5:]:
    v.labelvisible = True
frLayout()
```

**How it works.**

- **Two files from a web archive.** Zenodo's links end in `/content`,
  so `download` is given a file name for each. The files are tab
  separated; `makeFromCSV` reads them like CSV.
- `source="from", target="to"` names the edge columns, `directed=true`
  keeps who named whom, and `id="name"` says the person table's key
  is its `name` column (its `label` column has the readable names).
- **Few named many.** Only 177 people name anyone, and five of them
  account for 290 names, led by Rolandinus de Ollis of Modena (91). The three people known to have been
  tortured named 20 people each on average, against fewer than 2 for
  everyone else; three is far too few to say why.
- Apostles (followers of Gerard Segarelli) were named more often than
  Cathars: 2.2 times each on average, against 1.3.

**Variations.** `ergm("edges + mutual + nodematch(group)")` asks
whether people named members of their own movement; `inq_FV`,
`inq_GV`, … record which inquisitor heard them.

# Capstone

## Capstone: a site-similarity explorer [Advanced]{.level}

**The problem.** A researcher wants to explore the Chaco World ceramic
similarity network around A.D. 1050 on the map: change how alike two
sites must be to count as linked, colour by region or by community,
and click a site to see its closest matches.

- sites at their (jittered) locations, sized by great houses;
- a slider for the Brainerd-Robinson threshold;
- a drop-down to colour by macro-region or by detected community;
- click a site: its links only, with its five most similar sites in the status bar;
- a summary line: links, density, and communities.

```python
book = "https://raw.githubusercontent.com/mpeeples2008/ArchNetSci/main/data/"
makeFromSimilarity(download(book + "AD1050cer.csv"), threshold=0.5, method="brainerd-robinson")
makeFromCSV(download(book + "AD1050attr.csv"), id=0)
for v in g.nodes:
    v.x, v.y = v.EASTING / 200, -v.NORTHING / 200
resize(GH_Count, 4, 24)
pairs = [(e.node1, e.node2, e.weight) for e in g.edges]
state = State(focus=None)

def rebuild(*_):
    _ = remove(g.edges)
    for a, b, w in pairs:
        if w >= threshold.value:
            addEdge(a, b, weight=w, color="80,80,80,60")
    louvainClusters()
    recolor()
    summary.text = (f"{len(g.edges)} links at BR >= {threshold.value:.2f}, density {density():.2f}, "
                    f"{len(set(v.louvain_class for v in g.nodes))} communities")

def recolor(*_):
    colorize(CSN_macro_group if colour_by.value == "macro-region" else louvain_class)
    for e in g.edges:
        e.visible = state.focus is None or state.focus in (e.node1, e.node2)

def focus(v):
    state.focus = None if state.focus is v else v
    recolor()
    if state.focus:
        near = sorted(((w, b if a is v else a) for a, b, w in pairs if v in (a, b)), key=lambda t: -t[0])[:5]
        StatusBar.setStatus(f"{v.label}: " + ", ".join(f"{u.label} {w:.2f}" for w, u in near))

threshold = Slider(0.5, 0.95, 0.75, step=0.05, label="Brainerd-Robinson threshold", onChange=rebuild)
colour_by = Dropdown(["macro-region", "community"], label="colour by", onChange=recolor)
summary = Label("")
ui.dock(Panel("Chaco World, A.D. 1050-1100", threshold, colour_by, summary, position="bottom"))
graphevents.clickNode = focus
rebuild()
center()
```

![The site-similarity explorer](img/app-archaeology.png)

**How it works.**

- **Every similarity is kept.** The network is built once at a low
  threshold (0.5) and its pairs kept in `pairs`; `rebuild()` draws only
  those at or above the slider's value, then finds communities again.
- **Colour.** The drop-down switches between the project's
  macro-regions and the communities of the current network, so the two
  can be compared at each threshold.
- **Clicking** a site shows only its links and lists its five most
  similar sites in the status bar; clicking it again shows them all.

**Variations.**

- Add the AD 1300 network (`AD1300sim.csv`, a similarity matrix:
  `makeFromCSV` reads it directly) in a second tab with `newGraph`, and
  compare the two periods.
- `exportApp()` shares the explorer as a page.
