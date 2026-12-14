---
title: "GUESS for Brain Networks"
subtitle: "The connectome as a network: hubs, modules and small worlds, how signals might travel (shortest paths, navigation, diffusion), which model explains brain activity, stimulation and lesions, with a stimulation explorer"
---

# Why networks?

Brain regions talk to each other through bundles of axons, the white
matter. Map those bundles for a whole brain and you have a *connectome*:
a network with regions as nodes and fibre bundles as edges. Network
neuroscience asks what that wiring does:

- Which regions are hubs, and do the hubs form a club?
- Does the brain split into modules, and which regions join them up?
- How might a signal get from one region to another that it isn't wired to?
- Which model of that signalling best explains the activity we measure?
- Where would stimulating a region reach, and what does losing one break?

This book follows the review of Seguin, Sporns and Zalesky, *Brain
network communication: concepts, models and applications* (Nature
Reviews Neuroscience 24, 2023). Its central idea is the *communication
matrix*: for a model of how signals travel, a value for every pair of
regions, connected or not, saying how well one could reach the other.
The models range from *routing*, where signals take efficient paths and
someone must know the map, to *diffusion*, where signals spread with
only local knowledge and waste effort on the way.

The data are one healthy adult from the Human Connectome Project, as
processed by Barjuan, Soriano and Serrano (*NeuroImage*, 2024; CC BY
4.0) from diffusion MRI with tractography:

- **Nodes are 128 grey-matter regions** of the Lausanne parcellation,
  with `hemisphere`, `region` (the anatomical area, split into numbered
  parcels such as `lh_precuneus_1`), `lobe`, and the region's centre in
  millimetres (`cx` left to right, `cy` back to front, `cz` bottom to
  top). `x` and `y` draw the brain seen from above, front at the top.
- **Edges are white-matter connections**, with `weight` (fibre density,
  how strong) and `fiber_length` (millimetres, how far).
- Tractography finds some fibres between almost half of all pairs,
  mostly a handful each. The file keeps the strongest 1,200 connections
  (15% of pairs), plus whatever is needed so no region is cut off, the
  usual clean-up before analysis.

One more file, `human-connectome-fc-SIMULATED.csv`, stands in for
*functional connectivity*: how strongly each pair of regions' activity
rises and falls together. It is **simulated**, from a noisy model of
firing rates running on the full connectome, because this data set has
no fMRI. Read its results as a demonstration of the method, not as
findings about the brain.

# The connectome

## Load and draw the connectome [Basic]{.level}

**You want** to see the network: regions in place, coloured by lobe,
sized by how strongly they are wired, with the strong connections on
top.

::: ingredients
**Ingredients:** `makeFromFile` · `colorize` · `resize` · `strength`
:::

```python
makeFromFile("human-connectome.gdf")
colorize(lobe)
legendFor(lobe)
resize(strength, 8, 40)
resize(weight, 0.3, 6)
g.edges.color = "90,90,90,90"
(weight < 0.0035).visible = False
center()
```

![The human connectome seen from above: regions coloured by lobe and sized by strength, with the 300 strongest connections](img/brain-connectome.png)

**How it works.** The file's `x` and `y` place each region where it sits
in the head, seen from above, so don't run a layout: the positions are
data. `strength` is the sum of a region's edge weights (here, its total
fibre density); `resize` turns it into node size, and the edge weights
into widths. Hiding connections below 0.0035 leaves the strongest 300.

Two things stand out. The strongest region is not cortex: the caudate
and putamen (`Left_Caudate`, 46 connections; `Right_Caudate`, 48) are
the most strongly wired, and the strongest single connection joins the
left caudate to the left putamen, 10 mm apart. And of the 1,200
connections only 180 cross between the hemispheres; the rest stay on
one side. The mean connection is 41 mm long.

**Pitfalls.**

- Tractography favours short, straight, thick bundles, so deep regions
  packed with fibres (the basal ganglia) look like super-hubs. Treat
  their strength as partly a property of the method.
- `x` and `y` are drawing positions. Running a layout moves them, but
  `cx`, `cy` and `cz` keep the anatomy. In Gython, don't name a loop
  variable `x` or `y`: they are fields of this graph.

**See also.** [*GUESS for Biology: The C. elegans nervous system*](GUESS-for-biology.html).

## Hubs and modules [Intermediate]{.level}

**You want** the brain's modules, and to know which regions are hubs
inside one module and which link several.

::: ingredients
**Ingredients:** `louvainClusters` · `moduleRoles` · `compareClusters`
:::

```python
makeFromFile("human-connectome.gdf")
louvainClusters() >> table
g.edges.color = "90,90,90,60"; (weight < 0.0035).visible = False   # the 300 strongest connections, in grey
g.nodes.size = 16
colorize(louvain_class)
print(compareClusters(louvain_class, lobe))
moduleRoles(louvain_class)
table(module_role != "peripheral", sort=module_participation)
```

![Louvain's five modules, mostly one hemisphere each](img/brain-modules.png)

**How it works.** `louvainClusters()` finds 5 modules (modularity 0.57).
They are mostly one hemisphere each, and within it front versus back:
a frontal-parietal module spanning both sides, and four of the form
"left (or right) temporal and occipital" or "left (or right) frontal
and insula". Their agreement with the lobes (`compareClusters`, 0 =
none, 1 = the same) is 0.37: modules cut across lobes. A low NMI can
still be far above chance, and `compareClusters(louvain_class, lobe,
method="zrand")` says how far, as a z-score (Traud et al. 2011): above
about 3, the modules follow the lobes more than chance would.

`moduleRoles` gives each region the two numbers of Guimerà and Amaral's
roles: `module_z`, how much more connected it is within its own module
than its module-mates are (a z-score), and `module_participation`, how
evenly its links spread across modules (0 = all at home). Regions with
z ≥ 2.5 are hubs: *provincial hubs* keep their links at home, *connector
hubs* spread them. Here 2 regions are connector hubs, the left and
right hippocampus, and 36 are *connectors*, non-hubs with
participation above 0.62, including the thalamus and pallidum on both
sides (participation 0.71 to 0.74). The other 90 are peripheral.

**Pitfalls.** Modules depend on the run and the threshold: run
`consensusClusters()` (one answer from 10 Louvain runs, with each region's
`agreement`) or `bestClusters()` before reading much into the borders.
Roles inherit those borders.

**See also.** [*GUESS for Social Network Analysis: Which community method should I trust?*](GUESS-for-sna.html#which-community-method-should-i-trust-intermediate)

## Is it a small world? [Basic]{.level}

**You want** the classic test: is the brain clustered like a lattice yet
as short as a random network? And do its hubs form a rich club?

::: ingredients
**Ingredients:** `smallWorld` · `richClub`
:::

```python
makeFromFile("human-connectome.gdf")
sw = smallWorld()
rc = richClub()
```

**How it works.** `smallWorld()` compares the network with random ones
that keep every region's degree (rewired 10 times). The connectome's
clustering is 0.50 against 0.20 for the random versions, while its
characteristic path length is 2.16 steps against 1.92. The small-world
index σ = (C/C_random) / (L/L_random) is 2.28: well above 1, so a small
world, as nearly every connectome is.

`richClub()` measures how densely the regions of degree above k link to
each other, divided by the same in degree-preserving random networks.
The ratio rises above 1 for the best-connected regions, reaching about
1.2 at degree 25: the hubs are more interconnected than their degrees
alone would make them. Above degree 45 too few regions remain to say.

**Pitfalls.** Both tests ignore weights and depend on the threshold: a
denser connectome is shorter and less clustered. State the density
(here 15%) with the numbers.

# How signals travel

## Shortest paths, and what "short" means [Intermediate]{.level}

**You want** the routing view: if signals took the best path between
two regions, how good would it be? And what does "best" mean for a
weighted connectome?

::: ingredients
**Ingredients:** `communication` · `m.row` · `fiber_length`
:::

```python
makeFromFile("human-connectome.gdf")
spe = communication("spe")
spl = communication("spl", length=fiber_length)
hops = communication("hops")
spl.row(lh_precuneus_1, "mm_from_precuneus")
g.edges.color = "90,90,90,60"; (weight < 0.0035).visible = False   # the 300 strongest connections, in grey
g.nodes.size = 16
colorize(mm_from_precuneus)
```

![Distance along fibres from the left precuneus, in millimetres](img/brain-spl.png)

**How it works.** `communication(measure)` computes a communication
matrix: a value for every ordered pair of the 128 regions (16,256
pairs), and prints its mean. A path measure needs each connection's
*length*, the cost of crossing it:

| `length=` | a connection's length | means |
|---|---|---|
| (none) | 1 / weight | strong connections are short |
| `"log"` | −log(weight / largest weight) | the same, gentler on weak links |
| an edge field, e.g. `fiber_length` | millimetres | physical distance |

`"spe"` is the efficiency (1 / length) of the shortest path; `"spl"`
the length itself; `"hops"` the fewest steps, ignoring weights (2.16 on
average: most regions are two steps apart). The matrix `m` can put one
row into a node field: `spl.row(v, name)` holds the shortest distance,
along fibres, from the precuneus to every region, ready for `colorize`.
`m.at(a, b)` gives one value and `m.mean()` the average.

**Pitfalls.** Shortest paths assume someone knows the whole map: each
region would need to know which of its neighbours lies on the best
route to every target. That is the review's main objection to them as
a model of the brain. They remain the benchmark the other models are
measured against.

## Navigation: routing without a map [Intermediate]{.level}

**You want** a routing model with only local knowledge: each region
passes the signal to its neighbour that is closest, in space, to the
target.

::: ingredients
**Ingredients:** `communication("navigation")` · `position=`
:::

```python
makeFromFile("human-connectome.gdf")
nav = communication("navigation", position=[cx, cy, cz], length=fiber_length)
navw = communication("navigation", position=[cx, cy, cz])
lost = [(a.name, b.name) for a in g.nodes for b in g.nodes if a is not b and nav.at(a, b) is None]
print(len(lost), lost[:3])
```

**How it works.** Navigation is greedy routing: from the source, step to
whichever neighbour is nearest the target in the head (the centres
`cx`, `cy`, `cz`), and repeat. It needs to know only where the target
is, not the whole map. It can fail, by going round in a loop; then the
pair gets `None`. It prints the *success ratio*, the share of pairs it
reaches, and the *efficiency ratio*, how its paths compare with the
shortest (1 = as good).

Navigation reaches 99.7% of pairs. With physical lengths
(`length=fiber_length`) its paths are 67% as efficient as the shortest:
following the geometry costs a third more millimetres. Measured against
strength-based lengths (1/weight, `navw`) the same paths score 28%,
because steering by space ignores which connections are strong. The 51
failures all end at one region, `rh_postcentral_1`, which greedy steps
approach from the wrong side and can't enter.

**Pitfalls.** Navigation needs real positions: `position=` names the
fields. With the drawing's `x` and `y` you would navigate the picture,
not the brain.

## Diffusion: random walks and communicability [Intermediate]{.level}

**You want** the other end of the spectrum: signals that spread without
any map, and measures of how well the wiring steers them.

::: ingredients
**Ingredients:** `communication` · `m.show`
:::

```python
makeFromFile("human-connectome.gdf")
mfpt = communication("mfpt")
si = communication("search")
pt = communication("transitivity")
cmy = communication("communicability")
cmy.show(order=lobe)
```

**How it works.** Four diffusion-flavoured measures:

- `"mfpt"`, the *mean first passage time*: how many steps a random
  walker, choosing each next connection in proportion to its weight,
  takes on average to first reach the target (252 here). `"diffusion"`
  is its inverse, the diffusion efficiency.
- `"search"`, *search information*: how many bits of guidance a random
  walker would need to follow the shortest path exactly (14.3 on
  average). Low means the wiring alone tends to steer walkers along it.
- `"transitivity"`, *path transitivity*: how many local detours
  surround the shortest path (0.72 on average), so a signal that strays
  can rejoin it.
- `"communicability"`: all walks between two regions, the short ones
  counting more (each walk of length k weighted by 1/k!). It models
  *broadcasting*, every region passing the signal to all its neighbours
  at once.

`m.show(order=lobe)` draws the matrix with the regions grouped by lobe:
the blocks on the diagonal show that regions of the same lobe and side
communicate best, and the off-diagonal blocks which lobes talk to which.

**Pitfalls.** Communicability normalises each connection by its two
regions' strengths (Crofts and Higham), so a weak region's few links
still count. Compare matrices from the same preprocessing only.

## Which model explains brain activity? [Advanced]{.level}

**You want** to compare the models the way the field does: how well
does each communication matrix predict functional connectivity, the
co-fluctuation of regions' activity?

::: ingredients
**Ingredients:** `readMatrix` · `bestCommunication` · `qapCorrelation`
:::

```python
makeFromFile("human-connectome.gdf")
fc = readMatrix("human-connectome-fc-SIMULATED.csv")
bestCommunication(fc, position=[cx, cy, cz])
bestCommunication(fc, pairs="unconnected", position=[cx, cy, cz])
cmy = communication("communicability", show=False)
r = qapCorrelation(cmy, fc, permutations=200)
```

**How it works.** `readMatrix` reads a square table, matching its header
of region names to the nodes. `bestCommunication(fc)` computes every
communication matrix and ranks them by the Spearman correlation with
the target over all pairs of regions. For lengths and times the sign is
flipped, so higher is always better. On all pairs, shortest path
efficiency leads (0.33), with path transitivity, navigation and
communicability close behind (0.32 to 0.33).

The direct connections dominate that comparison, and every model
agrees about them. `pairs="unconnected"` keeps only the pairs with no
direct connection, which is where the models differ (Goñi et al.,
2014). There, diffusion efficiency comes first (0.19), shortest paths
next (0.18), and fewest steps last (0.09).

`qapCorrelation(cmy, fc)` tests one model properly: QAP shuffles the
region labels of one matrix to build the null, which keeps each
matrix's structure. Communicability correlates with the simulated FC at
r = 0.51 (Pearson), far above anything the shuffles produce (p = 0.01
with 200 permutations, the smallest possible).

**Pitfalls.**

- This FC is simulated on the connectome itself, so any model that
  follows the wiring will do well. With real fMRI, expect lower
  correlations (0.2 to 0.5) and, in published comparisons, diffusion
  measures such as search information and communicability beating
  shortest paths.
- Correlations over all pairs treat neighbouring pairs as independent
  data points, which they aren't: use QAP for a p-value, not the
  textbook test.

## Where does a stimulus go? [Intermediate]{.level}

**You want** to compare candidate sites for stimulating a deep target:
regions the same number of steps away, which might reach it very
differently.

::: ingredients
**Ingredients:** `m.column` · `communication("search")` · `communication("hops")`
:::

```python
makeFromFile("human-connectome.gdf")
target = lh_precuneus_1
hops = communication("hops", show=False)
si = communication("search", show=False)
si.column(target, "si_to_target")
two = [v for v in g.nodes if hops.at(v, target) == 2]
for v in sorted(two, key=lambda v: v.si_to_target)[:3]: print(v.name, round(v.si_to_target, 1))
for v in sorted(two, key=lambda v: v.si_to_target)[-3:]: print(v.name, round(v.si_to_target, 1))
g.edges.color = "90,90,90,60"; (weight < 0.0035).visible = False   # the 300 strongest connections, in grey
g.nodes.size = 16
colorize(si_to_target)
```

![Search information to the precuneus: how many bits a random walker needs to stay on the shortest path](img/brain-stimulus.png)

**How it works.** A row of a communication matrix is what a region
sends out (where a stimulus there would go); a column is what a region
receives. `si.column(target)` stores, for every region, the search
information of its shortest path *to* the precuneus. 75 regions are
exactly two steps from it, so shortest paths alone can't tell them
apart. Search information can: from the left precentral gyrus a random
walker needs 5.4 bits to stay on the shortest path, from the right
lingual gyrus 24.2. The first is a far better site for reaching the
precuneus by spreading activity; the second would scatter its signal.
This is Figure 4 of the review: in the patients of Seguin et al.
(2023), search information and communicability predicted the response
to direct electrical stimulation better than shortest-path efficiency.

**Pitfalls.** Search information is asymmetric: the bits from a to b
differ from b to a, because each region's choices depend on its own
connections. Use `column` for "into the target" and `row` for "out of
the site".

## What does a lesion break? [Intermediate]{.level}

**You want** to simulate damage: remove a region, as a stroke or a
pharmacological shutdown would, and see which surviving regions lose
the most communication.

::: ingredients
**Ingredients:** `lesion` · `colorize`
:::

```python
makeFromFile("human-connectome.gdf")
d = lesion([v for v in g.nodes if v.region == "Hippocampus"])
g.edges.color = "90,90,90,60"; (weight < 0.0035).visible = False   # the 300 strongest connections, in grey
g.nodes.size = 16
colorize(lesion_effect)
for v in lowest(lesion_effect, 3): print(v.name, round(v.lesion_effect, 2))
d = lesion([v for v in g.nodes if v.region == "Amygdala"], measure="spe")
```

![Losing both hippocampi: the regions coloured by how much communication they lose](img/brain-lesion.png)

**How it works.** `lesion(regions)` computes a communication matrix with
and without the regions and leaves the graph alone. It prints the
change across all surviving pairs and stores, for each surviving
region, the change in its total communication with the others
(`lesion_effect`: −0.2 means 20% less). Losing both hippocampi lowers
communicability by 1.9% overall, but the left parahippocampal gyrus
loses 49% of its communicability with the rest, the right
parahippocampal 31%, and the entorhinal cortices about 12%: the
neighbours that relied on the hippocampus as their route out. This is
how Grayson et al. (2016) explained the far-reaching changes in a
monkey's brain activity after its amygdala was silenced.

`measure=` picks the model. Walk times (`mfpt`, `diffusion`) are left
out: removing regions shortens every random walk, so they would
"improve" after any lesion.

**Pitfalls.** The connectome is one person's, and lesions reroute
signals in a way a static model can't: read the numbers as where to
look, not as predicted deficits.

**See also.** [*GUESS for Infrastructure: Break it, then harden it*](GUESS-for-infrastructure.html#break-it-then-harden-it-advanced) for attacks on many regions at once (`dismantle`, `robustness`).

# Capstone

## Capstone: a stimulation explorer [Advanced]{.level}

**The problem.** A researcher planning a stimulation study wants to
click a region and see where a stimulus there would reach, under the
model of their choice, with the most-reached regions named.

- the connectome seen from above, coloured by communication from the clicked region;
- a drop-down for the model: communicability, shortest path efficiency, diffusion efficiency or path transitivity;
- the clicked region drawn large, the top three receivers in the status bar.

```python
makeFromFile("human-connectome.gdf")
resize(weight, 0.3, 4)
g.edges.color = "90,90,90,60"
(weight < 0.0035).visible = False
state = State(site=None, m=None)

def pick_model(*_):
    state.m = communication(model_box.value, show=False)
    show_site()

def show_site():
    if state.site is None:
        return
    v = state.site
    state.m.row(v, "reach")
    colorize(reach)
    g.nodes.width = 10
    v.width = 30
    top = sorted([n for n in g.nodes if n is not v], key=lambda n: -n.reach)[:3]
    StatusBar.setStatus(f"{v.name}: reaches " + ", ".join(n.name for n in top) + f" most ({model_box.value})")

def clicked(n):
    state.site = n
    show_site()

model_box = Dropdown(["communicability", "spe", "diffusion", "transitivity"], label="model", onChange=pick_model)
ui.dock(Panel("Stimulation", model_box, Label("click a region to stimulate it"), position="bottom"))
graphevents.clickNode = clicked
pick_model()
clicked(lh_precuneus_1)
center()
```

![The stimulation explorer, stimulating the left precuneus](img/app-brain-stimulation.png)

**How it works.**

- **One matrix per model.** `pick_model` computes the chosen
  communication matrix once (a fraction of a second at 128 regions);
  clicking only reads a row of it.
- **The row is the stimulus.** `state.m.row(v, "reach")` stores how well
  `v` reaches every region in the field `reach`, which `colorize` turns
  into colour. All four models are "higher is better", so the brightest
  regions are the most reached.
- **Clicking.** `graphevents.clickNode` calls `clicked` with the region;
  the status bar names the top three receivers.

**Variations.**

- Add `"search"` with the colours reversed (fewer bits is better).
- Read a real functional matrix with `readMatrix` and colour by the
  clicked region's row of it next to the model's, to see where they
  disagree.
- `exportApp()` shares the explorer as a page.
