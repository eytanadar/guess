---
title: "GUESS for Ecology"
subtitle: "Food webs, trophic levels and omnivory, keystones and extinction cascades, compartments, mutualistic networks, nestedness and modules, with an extinction explorer"
---

# Why networks?

An ecosystem is a network of who eats whom, who pollinates whom, who
parasitises whom. The network view asks questions about the whole that no
single species' biology answers:

- How long are the food chains, and who sits at the top?
- Which species does everything else depend on?
- If a species disappears, how many others follow it?
- Do communities split into compartments?
- Are mutualisms organized (nested), or random?

This book assumes the Kitchen. In its food webs, **edges run from food to
eater**, the direction energy flows. A species' `indegree` is how many
things it eats (its *generality*) and its `outdegree` how many things eat
it (its *vulnerability*).

Most recipes use model food webs that GUESS generates, so the numbers are
reproducible and need no data files. The niche model (first recipe)
produces webs with the structure of real ones. The real-data recipe uses
the Global Biotic Interactions database (GloBI), which needs an internet
connection.

# Food webs

## Build a food web and draw it by level [Basic]{.level}

**You want** a food web to work with, drawn so that the producers are at
the bottom and the top predators at the top.

::: ingredients
**Ingredients:** `makeNicheModel` · `trophicLevels` · `scatterLayout`
:::

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
scatterLayout(niche, trophic)
role >> color
degree >> size(6, 24)
legendFor(role)
```

![A niche-model food web, drawn by niche (across) and trophic level (up)](img/eco-web.png)

**How it works.** `makeNicheModel(species, connectance)` places each
species on a niche axis from 0 to 1 and lets it eat every species whose
niche falls within a range below its own: the *niche model* of Williams
and Martinez (2000). It's simple, but its webs match many statistics of
real ones. Connectance is links ÷ species², the share of possible
feeding links that exist (0.05–0.3 in nature). The web you get varies
around it: this one has 39 species and 111 links, connectance 0.073.
`trophicLevels()` then computes each species' trophic level: 1 for
species that eat nothing in the web, otherwise one more than the average
level of what it eats. `scatterLayout(niche, trophic)` draws the classic
food-web picture.

## Who eats whom: roles and levels [Basic]{.level}

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
[(grp[0].role, len(grp)) for grp in groupBy(role)] >> table(columns=["role", "species"])
[(n, round(n.trophic, 2), n.role, n.indegree, n.outdegree, round(n.omnivory, 2)) for n in sortBy(trophic)[-3:]] >> table(columns=["species", "trophic", "role", "prey", "predators", "omnivory"])
```

**How it works.** `role` classifies species as *basal* (eats nothing in
the web: producers, or detritus), *top* (nothing in the web eats it) or
*intermediate*. Here there are 12 basal, 22 intermediate and 5 top species,
with trophic levels from 1 to 4.45 (mean 2.36). `omnivory` is the spread
of the levels a species eats from. A strict herbivore has 0, and a species
eating plants and carnivores alike has a high value. Omnivory is common in
real webs, and it blurs the textbook picture of neat levels.

**Pitfalls.** Trophic levels depend on resolution. A web that lumps
"phytoplankton" into one node and splits fish into twenty species will
have long chains at the top and short ones at the bottom, whatever nature
does. Compare webs only at similar resolution.

## What does a predator depend on? [Basic]{.level}

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
top = sortBy(trophic)[-1]
needs = ancestors(top)
needs.color = orange
top.color = red
g.edges.color = "90,90,90,60"           # light edges, so the colors show
{"species it depends on": len(needs), "species": len(g.nodes)} >> table
```

![Everything the top predator (red) depends on (orange)](img/eco-depends.png)

**How it works.** Following edges backwards from a predator, `ancestors`
gives everything upstream: its food, its food's food, down to the
producers. The highest predator here depends, directly or indirectly, on
33 of the 39 species. `descendants(species)` goes the other way: every
species that eats it, or eats something that does.

**See also.** [*Software: What could a change break?*](GUESS-for-software.html#what-could-a-change-break-basic).

# Keystones and extinctions

## Extinction cascades [Intermediate]{.level}

**You want** to know how a web responds to species loss, and which losses
hurt most.

::: ingredients
**Ingredients:** a food web · `extinctions`
:::

```python
makeNicheModel(40, 0.12, seed=1)
r = extinctions(["random", "degree", "least", "basal"])
```

![Species surviving as species are removed, in four orders](img/app-eco-extinctions.png)

**How it works.** `extinctions()` removes species one by one (*primary*
extinctions), and any species left with nothing to eat dies out too
(*secondary* extinctions). Basal species never starve. It plots the share
of species surviving as removals proceed, and prints **R50**, the share
of primary removals that costs half the species. Higher is more robust.
For this web:

| removal order | R50 |
|---|---|
| random | 0.44 |
| least connected first | 0.44 |
| most connected first (`"degree"`) | 0.33 |
| producers first (`"basal"`) | 0.21 |

Losing the most connected species first does more harm than random loss,
and losing producers first does the most. The most connected species
here are intermediate predators, and many species depend on them
through few routes. The graph isn't changed, so try any order, including
a field of your own (`extinctions(threat)`).

**Pitfalls.** This is a topological model. Real secondary extinctions also
happen through population dynamics: a predator released from control, a
competitor freed. Those can make cascades worse than topology predicts
(when a top predator goes) or better (when consumers switch prey).

**See also.** [Find the keystone species](#find-the-keystone-species-intermediate) and [*Infrastructure: Failures versus attacks*](GUESS-for-infrastructure.html#failures-versus-attacks-intermediate).

## Find the keystone species [Intermediate]{.level}

```python
makeNicheModel(40, 0.12, seed=1)
addNodeField("cascade", INTEGER, 0)
import networkx as nx
G = toNetworkX()
for n in g.nodes:
    H = G.copy()
    H.remove_node(n.name)
    gone = 1
    changed = True
    while changed:
        changed = False
        for sp in list(H):
            if G.in_degree(sp) > 0 and H.in_degree(sp) == 0:
                H.remove_node(sp)
                gone += 1
                changed = True
    n.cascade = gone - 1
sortBy(cascade)[-5:] >> table(cascade, degree)
cascade >> size(6, 30)
g.edges.color = "90,90,90,60"           # light edges, so the sizes show
```

![Species sized by how many others die out without them](img/eco-keystone.png)

**How it works.** A *keystone* is a species whose loss causes losses out of
proportion to its abundance or links. This recipe removes each species in
turn from a copy of the web (`toNetworkX()`), lets the starving consumers
die out, and stores how many species followed it in `cascade`. Sizing by
`cascade` shows the keystones at once. In this web no single loss is
catastrophic: the worst, `s17`, takes three other species with it. The
species that set off cascades are producers and low-level consumers
(trophic levels 1 to 2.5) that some consumers depend on entirely. They
are not the best-connected species, which have 11 to 16 links and set off
no cascade at all.

**See also.** [Extinction cascades](#extinction-cascades-intermediate) and [*Infrastructure: Find the weak points*](GUESS-for-infrastructure.html#find-the-weak-points-basic).

# Structure

## Compartments [Basic]{.level}

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
louvainClusters()
louvain_class >> color
scatterLayout(niche, trophic)
g.nodes.size = 14                       # big enough to see the colors
g.edges.color = "90,90,90,40"
```

![Four compartments, each a stretch of the niche axis](img/eco-compartments.png)

**How it works.** Food webs are often *compartmentalised*: groups of
species that interact mostly among themselves, such as a soil web and a
canopy web. Compartments slow the spread of disturbances. Here Louvain
finds four compartments (modularity 0.44). In a niche-model web they are
overlapping stretches of the niche axis (from 0–0.65 up to 0.5–0.94),
because species eat near their own niche.

**See also.** [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

# Mutualistic networks

## Is a pollination network nested? [Advanced]{.level}

**You have** a plant–pollinator (or seed-disperser, or host–parasite)
network. **You want** to know whether it's *nested*: specialists
interacting with subsets of the generalists' partners.

::: ingredients
**Ingredients:** a two-mode network · `nestedness` · `rewire(keep=…)`
:::

```python
import random
newGraph("pollination")                   # start from an empty graph
addNodeField("kind", VARCHAR, None)
rng = random.Random(4)
plants = [addNode(f"plant{i}") for i in range(15)]
bees = [addNode(f"bee{i}") for i in range(25)]
for p in plants: p.kind = "plant"
for b in bees: b.kind = "pollinator"
ap = [rng.paretovariate(1.2) for _ in plants]
ab = [rng.paretovariate(1.2) for _ in bees]
for i, p in enumerate(plants):
    for j, b in enumerate(bees):
        if rng.random() < min(1, 0.08 * ap[i] * ab[j]):
            addEdge(p, b)
removeDisconnected();
bipartiteLayout(kind)
nestedness(kind, rows="plant")
rewire(keep=kind)
nestedness(kind, rows="plant")
```

**How it works.** The first block builds a model pollination network: 15
plants and 25 bees with very uneven abundances (`paretovariate`), and each
pair interacts with a probability proportional to their two abundances.
`nestedness(kind)` computes NODF (Almeida-Neto et al., 2008), from 0 (no
nesting) to 100 (perfect). Here it's 67.6. Is that high? It depends on
the null model:

- **Against random links**, it's high. A two-mode network with the same
  number of links placed at random scores 38 to 50, 45 on average (next
  block).
- **Against the same degrees**, it isn't. `rewire(keep=kind)` shuffles links
  while keeping every species' number of partners and keeping plants
  linked only to pollinators, and scores 67.5, the same as the original.

```python
vals = []
for k in range(10):
    makeRandomBipartite(15, 25, 165, seed=k, layout=false)    # 15 plants (kind 1), 25 bees, 165 links
    vals.append(float(nestedness(kind, rows=1)[0]))
{"lowest": min(vals), "mean": sum(vals) / 10, "highest": max(vals)} >> table
```

`makeRandomBipartite(n1, n2, m)` places m links at random between two sets
of nodes, the simplest null model for a two-mode network.

The nestedness of this network is fully explained by its uneven
abundances, which is how it was built. Whether real networks are more
nested than their degrees imply is a live question in ecology, and the
answer depends on exactly this choice.

**Variations.** `nestedness(kind, rows="plant", nulls=100)` runs the
same-degree comparison in one line. It scores 100 random networks with every
species' number of partners kept (curveball swaps). It reports their
mean (67.2 ± 1.0), a z-score (0.34), and p (0.46), the share of random
networks at least as nested. Other measures are available too:

- `method="temperature"`: Atmar and Patterson's temperature, from 0
  (perfectly nested) to 100. Here it's 23.6.
- `method="spectral"`: the network's largest eigenvalue (10.1). Higher is
  more nested.
- `method="wnodf", weight=…`: weighted NODF, when you have visit counts.

**Pitfalls.** `rewire()` without `keep=` would happily link plants to
plants, which a pollination network can't contain, and would score a
misleading 36. Always constrain a null model to what's possible in the
system.

**See also.** [*SNA: The core of a two-mode network*](GUESS-for-sna.html#the-core-of-a-two-mode-network-intermediate) and [*Kitchen: Compare with a random network*](GUESS-for-core.html#compare-with-a-random-network-intermediate).

## Describe a pollination web in numbers [Intermediate]{.level}

**You have** a plant–pollinator network with visit counts. **You want** the
standard descriptors that papers report and compare across studies.

::: ingredients
**Ingredients:** a weighted two-mode network · `twoModeStats` · `twoModeCentrality`
:::

```python
import random
newGraph("pollination")                   # start from an empty graph
addNodeField("kind", VARCHAR, None)
addEdgeField("weight", DOUBLE, 1.0)                       # visits
rng = random.Random(4)
plants = [addNode(f"plant{i}") for i in range(15)]
bees = [addNode(f"bee{i}") for i in range(25)]
for p in plants: p.kind = "plant"
for b in bees: b.kind = "pollinator"
ap = [rng.paretovariate(1.2) for _ in plants]
ab = [rng.paretovariate(1.2) for _ in bees]
for i, p in enumerate(plants):
    for j, b in enumerate(bees):
        if rng.random() < min(1, 0.08 * ap[i] * ab[j]):
            addEdge(p, b).weight = 1 + int(rng.expovariate(0.2) * ap[i])
removeDisconnected();
bipartiteLayout(kind)
stats = twoModeStats(kind, rows="plant", weight=weight)
twoModeCentrality(kind, "betweenness")
bi_betweenness >> size
g.edges.color = "90,90,90,50"           # light edges, so the sizes show
```

![Plants (below) and pollinators (above), sized by two-mode betweenness](img/eco-pollination.png)

**How it works.** The web is the model from the recipe before, with a visit
count on each link that grows with the plant's abundance.
`twoModeStats` prints a table of the usual descriptors (Dormann et al.
2009), counting plants as U and pollinators as V:

- **Connectance** is the share of possible links that occur, here 0.46
  (173 links among 15 × 25 pairs).
- **Generality** is a plant's mean number of pollinators (11.5).
  **Vulnerability** is a pollinator's mean number of plants (6.9).
- **Niche overlap** is how alike two species' partners are, within each
  side (Horn's index: 0.42 for plants, 0.55 for pollinators).
- **H2'** is how specialized the visits are, from 0 (everyone visits in
  proportion to abundance) to 1 (each pollinator keeps to its own plants).
  It's 0.33 here: a generalized web, as you'd expect from links drawn by
  abundance alone.

The table also has link density, web asymmetry, Latapy's and
Robins–Alexander's clustering coefficients (which count shared partners,
since a two-mode network has no triangles), NODF and the spectral radius.
`twoModeCentrality(kind, "betweenness")` stores betweenness normalized for
a two-mode network, where a species can only reach the other side directly.

**Pitfalls.** H2' and niche overlap depend on sampling effort: a web
recorded for one afternoon looks more specialized than the same web
recorded for a season. Compare webs sampled the same way.

## Modules in a pollination network [Intermediate]{.level}

**You have** a mutualistic network. **You want** its modules: groups of
plants and the pollinators that mostly visit them.

::: ingredients
**Ingredients:** a two-mode network · `twoModeClusters` · `bicluster` · `showMatrix`
:::

```python
import random
newGraph("pollination")                   # start from an empty graph
addNodeField("kind", VARCHAR, None)
addEdgeField("weight", DOUBLE, 1.0)
rng = random.Random(4)
plants = [addNode(f"plant{i}") for i in range(15)]
bees = [addNode(f"bee{i}") for i in range(25)]
for p in plants: p.kind = "plant"
for b in bees: b.kind = "pollinator"
ap = [rng.paretovariate(1.2) for _ in plants]
ab = [rng.paretovariate(1.2) for _ in bees]
for i, p in enumerate(plants):
    for j, b in enumerate(bees):
        if rng.random() < min(1, 0.08 * ap[i] * ab[j]):
            addEdge(p, b).weight = 1 + int(rng.expovariate(0.2) * ap[i])
removeDisconnected();
mods = twoModeClusters(kind, weight=weight)      # LPAwb+
twomode_class >> color
bipartiteLayout(kind)
modularity(twomode_class, twoMode=kind)          # Barber's Q_B again: 0.299
```

**How it works.** Ordinary modularity expects links between any two
nodes, so on a two-mode network it rewards the wrong groupings. Barber's
Q_B expects links only between the two sides. `twoModeClusters` maximizes
it with LPAwb+ (Beckett 2016), the method used in most recent pollination
studies: labels spread back and forth between the sides, then the modules
whose merger raises Q_B most are merged. Here it finds 5 modules
(Q_B = 0.30). `method="brim"` runs Barber's own BRIM from random starts
and finds 4 (0.296). The result is a field, `twomode_class`, so
`colorize` and `encircleBy` work as usual.

For a block picture, `bicluster(kind, k)` groups both sides into k blocks
at once (spectral co-clustering), and `showMatrix(order=…)` draws the
matrix sorted by them:

```python
bicluster(kind, 3, weight=weight)
showMatrix(order=bicluster_class)
```

**Pitfalls.** Q_B is above 0 even for random links: this web was built from
abundances alone and still scores 0.30. Before calling modules real,
compare with the same-degree null model, `rewire(keep=kind)`, as in the
nestedness recipe.

**See also.** [Is a pollination network nested?](#is-a-pollination-network-nested-advanced) Networks can be nested and modular at once.

# Animal societies

Field teams studying dolphins, whales, primates or birds record who is seen
together in each group. An animal–group table is a two-mode network, and
association indices turn it into a social network. These recipes use
`dolphin-sightings-SIMULATED.csv`, invented sightings of 38 dolphins in 160
groups (`make_ecology.py` says what was planted in it), and Lusseau's
observed dolphin network, `dolphins.gdf`.

## Who spends time with whom? [Intermediate]{.level}

**You have** sightings: one row per animal per group. **You want** the
pairs that stay together, not just the animals that are seen most.

::: ingredients
**Ingredients:** `dolphin-sightings-SIMULATED.csv` · `makeFromTwoMode` · `project(method="hwi")`
:::

```python
makeFromTwoMode("dolphin-sightings-SIMULATED.csv", "sighting", "animal")
project(kind, "animal", method="hwi")
highest(weight, 6) >> table(shared, weight)
highest(affiliations, 4) >> table(affiliations)
```

**How it works.** `project` links two animals when they were seen in the
same group. The half-weight index (`method="hwi"`) divides the number of
groups they shared by the mean of their two numbers of groups. It runs from
0 (never together) to 1 (never seen apart), and it allows for animals that
were present but missed. The four pairs at the top are the bonded pairs
planted in the data, with indices from 0.94 to 1.00. The next pair scores
0.54. The animals seen most often, A01 (44 groups) and B01 (41), are not
in any of the top pairs: they join many groups and prefer nobody.

**Variations.** `method="sri"` is the simple ratio index, the other common
choice: groups together divided by groups either was in. To ask which
associations are more than the animals' numbers of sightings explain, use
the data-stream permutation test. It shuffles who was in which group while
every animal keeps its number of sightings and every group its size:

```python
makeFromTwoMode("dolphin-sightings-SIMULATED.csv", "sighting", "animal")
project(kind, "animal", method="hwi", backbone="fdsm")
louvainClusters()
louvain_class >> color
```

133 of the 456 links pass (p < 0.05), and all of them join animals of the
same community: in this population the test mostly finds the communities.

**Pitfalls.**

- **Sightings are not independent.** Groups seen minutes apart are mostly
  the same group. Field studies thin their data to one sighting per day or
  per hour, or permute within days.
- **Rarely seen animals get extreme indices.** Two animals seen twice,
  both times together, have an index of 1. Set a minimum number of
  sightings and leave out animals below it before ranking pairs.

**See also.** [*Social networks: Project onto one kind*](GUESS-for-sna.html#project-onto-one-kind-intermediate) and [*Which shared events mean something?*](GUESS-for-sna.html#which-shared-events-mean-something-advanced).

## Whom to teach a new trick? [Intermediate]{.level}

**You have** a social network of animals. **You want** the few animals
that would spread a learned behaviour furthest, for example when choosing
which ones to tag or train.

::: ingredients
**Ingredients:** `dolphins.gdf` · `influenceMax` · `outbreaks`
:::

```python
makeFromGDF("dolphins.gdf")
louvainClusters()
seeds = influenceMax(4, beta=0.1)
hubs = sortBy(degree)[-4:]
seeds >> table(louvain_class, degree, influence)
hubs >> table(louvain_class, degree, influence)
outbreaks(runs=2000, seeds=seeds, model="cascade", beta=0.1, show=false)
outbreaks(runs=2000, seeds=hubs, model="cascade", beta=0.1, show=false)
```

**How it works.** In the independent cascade model each animal that has
just picked up the behaviour gets one chance, here 10%, to pass it to each
associate. `influenceMax(4)` picks four starting animals greedily, each
the one that adds the most expected spread to those already picked. The
best-connected animals are a poor choice because they overlap: two of the
four hubs are in one community and the other two in another, so they
reach many of the same dolphins. The greedy picks include Web, from a
third community. In 2,000 simulated cascades the greedy seeds reach 10.8
dolphins on average, against 9.6 for the hubs. `influence` is each
animal's own expected reach, counting itself.

**Variations.** `model="linear"` uses the linear threshold model instead:
an animal adopts once enough of its associates have, by a threshold drawn
at random. `weight=` makes strong associations more likely to pass it on.

**Pitfalls.** The answer depends on the spread rate. When `beta` is
large, almost any seeds reach everyone; when it is small, each seed reaches
only its own neighbours and the hubs do about as well. Try a few rates
before trusting a choice.

**See also.** [*Epidemiology*](GUESS-for-epidemiology.html) for `spread` and `outbreaks`, and [*Social networks: What if these people leave?*](GUESS-for-sna.html#what-if-these-people-leave-intermediate) for `keyPlayers`, which picks a set by a structural score instead of by simulated spread.

# Real data

## Fetch observed interactions [Intermediate]{.level}

```{.python .norun}
makeFromGloBI(["Vulpes vulpes", "Lynx lynx", "Canis lupus"], limit=300)
query >> color
degree >> size(4, 30)
forceAtlas2Layout()
```

**How it works.** `makeFromGloBI(taxa, interaction)` asks the Global
Biotic Interactions database for recorded interactions of each taxon:
`"eats"` (the default), `"preysOn"`, `"pollinates"`, `"parasiteOf"`,
`"visitsFlowersOf"` and more. Feeding links run from food to eater, like
the model webs. GloBI aggregates studies, museum records and
observations. A single request for the red fox returns nearly 200
recorded foods, from squirrels and chipmunks to nightshade and elder
berries. Querying
several predators shows which prey they share: the start of a regional
web.

**Pitfalls.** GloBI records what was observed and reported, which mixes
studies of different places, seasons and methods. It's a literature
database, not a food web of one place and time. Cite GloBI and its
underlying sources (each record has one).

# Case study

## Case study: top-down or bottom-up? [Intermediate]{.level}

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
top = sortBy(trophic)[-1]
with scratch():
    remove(top)
    print(len(g.nodes))
r = extinctions(["basal"], show=False)
next(x for x, y in r["basal"] if y <= 0.5)
```

Removing the top predator costs exactly one species, itself: in a
topological model nothing depends on a predator. Removing producers
first, the web loses half its species after a fifth of the removals.
Topologically, food webs are fragile from the bottom up. Field ecology
shows top-down effects are real too: the loss of predators can transform
an ecosystem through cascading changes in abundance, such as sea otters,
urchins and kelp forests. That's the limit of a who-eats-whom network.
It shows dependence, not dynamics. Pair it with population models when
abundance matters.

# Capstone

## Capstone: an extinction explorer [Advanced]{.level}

**The problem.** A conservation planner wants to ask "what if?" of a food
web: what happens if this species is lost, or that one, or those three?
This recipe builds a small explorer:

- the web drawn by trophic level;
- click a species to remove it, and watch the consumers that starve turn gray;
- a running count of species lost, against those removed directly;
- a drop-down to apply a whole removal order at once, and a slider for
  how far to go;
- a reset button, and the cascade curves in a chart beside the web.

```python
makeNicheModel(40, 0.12, seed=1)
trophicLevels()
scatterLayout(niche, trophic)
role >> color
legendFor(role)
addNodeField("lost", VARCHAR, None)
prey = {n: [e.node1 for e in n.getInEdges()] for n in g.nodes}
state = State(removed=[])

def cascade():
    gone = set(state.removed)
    changed = True
    while changed:
        changed = False
        for n in g.nodes:
            if n not in gone and prey[n] and all(p in gone for p in prey[n]):
                gone.add(n)
                changed = True
    g.nodes.lost = lambda n: None if n not in gone else ("removed" if n in state.removed else "starved")
    (lost == "removed").color = black
    (lost == "starved").color = "200,200,200"
    tally.text = f"removed {len(state.removed)}, starved {len(gone) - len(state.removed)}, surviving {len(g.nodes) - len(gone)} of {len(g.nodes)}"
    StatusBar.setStatus(tally.text)

def remove_species(n):
    if n not in state.removed:
        state.removed.append(n)
    cascade()

def reset():
    state.removed = []
    role >> color
    cascade()

def apply_order(name):
    key = {"most connected": lambda n: -n.degree, "least connected": lambda n: n.degree,
           "highest level": lambda n: -n.trophic, "producers": lambda n: n.trophic}[name]
    order = sorted(g.nodes, key=key)
    reset()
    state.removed = order[:int(depth.value)]
    cascade()

tally = Label("click a species to remove it")
order = Dropdown(["most connected", "least connected", "highest level", "producers"], label="order",
                 onChange=apply_order)
depth = Slider(0, 20, 5, label="species removed", onChange=lambda v: apply_order(order.value))
ui.dock(Panel("Extinction explorer", order, depth, Button("Reset", onClick=reset), tally, position="bottom"))
graphevents.clickNode = remove_species
_ = extinctions(["random", "degree", "basal"])
cascade()
center()
```

![The extinction explorer: removed species black, starved species gray](img/app-ecology.png)

**How it works.**

- **The cascade.** `prey` records what each species eats, once.
  `cascade()` repeats the extinction rule until nothing changes: a
  consumer whose food is all gone starves. It writes the outcome into the
  `lost` field and colors by it, which shows the result on the drawing.
- **Clicking.** `graphevents.clickNode = remove_species` turns every click
  on a species into a removal.
- **The controls.** `Dropdown` and `Slider` apply a whole removal order
  to a chosen depth. The `Label` and `StatusBar` keep the count in view.
- **The chart.** `extinctions()` draws the cascade curves of standard
  orders in the chart panel, for comparison.

**Variations.**

- Swap the model web for real data from `makeFromGloBI`, or for your own
  web from a file.
- Give species a `threat` field (an extinction-risk category) and add it
  to the drop-down's orders.
- `exportApp()` shares the explorer as a page.
