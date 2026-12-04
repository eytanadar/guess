---
title: "GUESS for Social Network Analysis"
subtitle: "Ego networks, centrality and brokerage, cohesion, roles, homophily, directed and two-mode ties, with three worked case studies"
---

# Why networks?

Social network analysis studies people (or teams, firms, countries) through
their relations: who advises, befriends, marries, cites or trades with whom.
The questions are old. Who holds power? Who connects groups that otherwise
don't talk? Do people cluster with others like them? Do roles exist that
different people fill in the same way? What the network adds is that the
answers depend on *patterns of ties*, not just on each person's attributes.

This book assumes the Kitchen (*The GUESS Kitchen*) for loading, querying
and drawing. Its data, in the cookbooks' `data` folder, are classic
small networks whose results you can compare with the literature:

| file | what it is |
|---|---|
| `karate.gdf` | Zachary's karate club: 34 members of a university club that split in two after a dispute between the instructor (`m1`) and the club's officer (`m34`). `club` says which side each joined. Edge `weight` is the number of contexts in which two members met. |
| `florentine.gdf` | Marriage ties among 15 leading families of Renaissance Florence (Padgett). |
| `southern-women.gdf` | Davis, Gardner and Gardner's two-mode data: 18 women and the 14 social events (`E1`–`E14`) each attended. `kind` is `woman` or `event`. |
| `adamic-glance.gdf` | Links among 40 influential US political blogs in 2004, with each blog's `leaning`. Directed. |
| `sample.gdf` | GUESS's own example: an organisation of 402 employees in departments (`dept`), with communication frequency (`freq`) on the ties. |

Network data has two shapes. In *sociocentric* (whole-network) data, every
tie in a bounded group is recorded, as in the karate club. In *egocentric*
data, each respondent describes their own contacts and the ties among them.
Most recipes work on both; ego recipes work on either.

# Ego networks

## Draw one person's world [Basic]{.level}

**You have** a whole network. **You want** to see it from one member's point
of view: their contacts (alters) and how those contacts are tied to each other.

::: ingredients
**Ingredients:** `karate.gdf` · `egoNetwork` · `subgraph`
:::

```python
makeFromGDF("karate.gdf")
ego = egoNetwork(m1)
subgraph(ego, "m1's world")
radialLayout(m1)
rescaleLayout(700, 700)
m1.color = red
labelBy(label)
alters = ego.difference([m1])
len(alters), len(alters <-> alters)
```

![The instructor's ego network](img/sna-ego.png)

**How it works.** `egoNetwork(node, depth)` is the node plus everyone within
`depth` steps (1 by default). `subgraph` opens it as a graph of its own
(`use("main")` goes back), so the layout arranges only the ego network.
`showOnly(ego)` would instead hide everything else in place.
`alters <-> alters` is the set of ties among
the contacts. The instructor has 16 contacts with 18 ties among them out
of 120 possible, so his contacts mostly don't know each other: he is the
hub that holds his side of the club together.

**Variations.** `egoNetwork(m1, 2)` adds friends of friends. For egocentric
survey data, load each respondent's network as its own graph (`newGraph`, then
`use` to switch between them) or keep them in one graph with an `ego` field.

## Ego density and effective size [Basic]{.level}

**You want** numbers that summarise an ego network, to compare people.

```python
makeFromGDF("karate.gdf")
alters = m34.neighbors()
ties = len(alters <-> alters)
possible = len(alters) * (len(alters) - 1) / 2
ties / possible                         # ego density
m34.effsize, m34.constraint
```

**How it works.** *Ego density* is the share of possible ties among the
alters that exist: high when the alters form a closed group, low when the
ego bridges otherwise separate people. Burt's *effective size* (`effsize`)
counts alters minus their redundancy: 10 contacts who all know each other
are effectively fewer than 10. *Constraint* (`constraint`) is high when an
ego's contacts are few and tied to each other, which leaves the ego no
alternatives. Both are built-in node fields, computed for every node on
first use, so `sortBy(constraint)[:5]` gives the least constrained people.

# Centrality and power

## Which kind of central? [Basic]{.level}

**You want** to know who is important, and to understand why the measures
disagree.

```python
makeFromGDF("karate.gdf")
for n in sortBy(betweenness)[-5:]:
    print(n.label, n.degree, round(n.betweenness, 1), round(n.eigenvector, 3))
```

**How it works.** Each measure models a different idea of importance.
*Degree* is activity: how many ties. *Betweenness* is control: how often a
node lies on the shortest paths between others, so its removal would
lengthen them. *Closeness* is reach: how few steps to everyone.
*Eigenvector* centrality is status: ties to people who are themselves well
tied. The instructor and the officer top every list here. Further down
the lists differ. Member `m32` has only 6 ties but almost the betweenness
of `m33`, who has 12, because `m32`'s friends are on both sides of the club.

**Variations.** Eigenvector centrality gives zero to anyone no one points
to in a directed network, and to everyone they point to. *Katz centrality*
gives every node a free amount β as well, so it works on any network:

```python
f = katzCentrality(alpha=0.1)
f.limit                                   # alpha must stay below this: 1/κ₁
[n.label for n in sortBy(katz)[-3:]]
```

With α near 0 it ranks almost by degree; as α approaches the limit it
ranks almost like eigenvector centrality.

**Pitfalls.** Betweenness and closeness assume things flow along shortest
paths. Gossip, which wanders, is better modelled by `rwbetweenness`
(random-walk betweenness) or `pagerank`.

## The Medici: power from position [Intermediate]{.level}

**You have** the Florentine marriage network. **You want** to see why one
family dominated without having the most of anything.

::: ingredients
**Ingredients:** `florentine.gdf` · `betweenness` · `scatterLayout`
:::

```python
makeFromGDF("florentine.gdf")
kkLayout()
resize(betweenness, 10, 50)
colorBy(degree, lightgray, red)
labelBy(name)
Medici.degree, Strozzi.degree
round(Medici.betweenness, 1), round(Strozzi.betweenness, 1)
```

![Florentine marriages, sized by betweenness](img/sna-medici.png)

**How it works.** The Medici have six marriage ties, the Strozzi four, but
the Medici lie on nearly half of all shortest paths between families. They
married into families that weren't tied to each other, so other families
reached each other through them. This is Padgett's classic argument:
the Medici's power came from bridging, not from size.

**Variations.** `scatterLayout(degree, betweenness)` with labels on puts
each family at its degree (x) and betweenness (y). Families far above the
diagonal are brokers.

# Brokerage and structural holes

## Find the brokers between groups [Intermediate]{.level}

**You have** an organisation with formal departments. **You want** the people
who connect departments.

::: ingredients
**Ingredients:** `sample.gdf` · `interEdges` · `constraint` · `cutNodes`
:::

```python
makeFromGDF("sample.gdf")
crossing = interEdges(dept)
crossing.color = red
addNodeField("ndepts", INTEGER, 0)
for n in g.nodes: n.ndepts = len(set(m.dept for m in n.getNeighbors()))
brokers = (ndepts >= 3)
brokers.color = orange
sortBy(brokers, constraint)[:5]
len(crossing), len(brokers)
```

**How it works.** A *structural hole* is a gap between two groups with no
direct ties. People who span it see information from both sides early and
can broker between them. This recipe stores, for each person, how many
departments their contacts belong to (`ndepts`). Among those spanning three
or more, the least constrained are the strongest brokers. `cutNodes()` gives
the extreme case: people whose departure would disconnect part of the
organisation.

**Pitfalls.** A tie across a hole is valuable only if the groups differ in
what they know. Check that the groups are meaningful before celebrating the
brokers.

**See also.** [Five ways to broker: Gould and Fernandez's roles](#five-ways-to-broker-gould-and-fernandezs-roles-intermediate), [Bridges with few ties](#bridges-with-few-ties-intermediate) and [*Infrastructure: Find the weak points*](GUESS-for-infrastructure.html#find-the-weak-points-basic).

## Brush the brokers out of a chart [Intermediate]{.level}

**You have** the brokers from the last recipe. **You want** to see how they
stand out, and pick them by eye.

::: ingredients
**Ingredients:** `sample.gdf` · `nodeData` · an Altair brush
:::

```python
makeFromGDF("sample.gdf")
addNodeField("ndepts", INTEGER, 0)
for n in g.nodes: n.ndepts = len(set(m.dept for m in n.getNeighbors()))
corner = alt.selection_interval()
alt.Chart(nodeData("constraint", "betweenness", "ndepts")).mark_point().encode(
    x="constraint", y="betweenness", color="ndepts:O", tooltip="name").add_params(corner)
```

![Constraint against betweenness, coloured by how many departments each person's contacts span](img/app-sna-brokers-chart.png)

**How it works.** Brokers sit in the top-left corner: their contacts don't
know each other (low constraint), and many shortest paths run through them
(high betweenness). v30 has the highest betweenness, and v73 the lowest
constraint (0.064, with 19 contacts). The colours show `ndepts`: the 25
people whose contacts span three or more departments average a betweenness
of 6720, against 482 for everyone else. Drag a box over the corner. The
people inside light up in the graph while you drag, and are selected when
you let go, so `sel.color = orange` marks them. Pointing at a single dot
shows who it is.

**Pitfalls.** 23 people have no constraint (no contacts, or only one), so
they're missing from the chart. A corner is a judgement call: the brush
shows exactly which people your judgement includes.

## Five ways to broker: Gould and Fernandez's roles [Intermediate]{.level}

**You have** groups (departments, factions, firms). **You want** to know not
just who brokers, but *how*: within their group, for it, or between others.

::: ingredients
**Ingredients:** `sample.gdf` · `brokerage` · `eiIndex`
:::

```python
makeFromGDF("sample.gdf")
roles = brokerage(dept)
roles
eiIndex(dept)
colorBy(brokerage_liaison, white, red)
```

**How it works.** Every time someone is the middle of a path a – b – c whose
ends aren't tied, b brokers. Gould and Fernandez name the role by the three
people's groups. A *coordinator* brokers inside their own group. An
*itinerant* (consultant) belongs to another group than the two people it
connects. A *representative* carries their group's contact out, and a
*gatekeeper* lets an outsider in (in an undirected network, the two come
in pairs). A *liaison* connects two groups it doesn't belong to.
`brokerage(dept)` counts the five roles for every person in fields
`brokerage_coordinator`, … and the total in `brokerage`. Here v73 brokers
most (334 paths), in every role; v39 is a pure coordinator, all 134 of
their paths inside their own department. Across the organisation there are
about five coordinations for every liaison (2556 against 498): most
brokering stays inside departments.

`eiIndex(dept)` sums that up as Krackhardt's E-I index, (ties across −
ties within) / all ties: −0.58 overall, so ties mostly stay inside. It
also gives every department's index. A department near +1 (dept7, dept18) is
mostly tied outward, and the node field `ei` does the same per person.

**Pitfalls.** With directed ties (who asks whom), the roles separate:
representatives send out, gatekeepers take in. Counts grow with the number
of contacts, so compare people with similar degrees, or divide by the
number of paths they sit on.

**See also.** [Find the brokers between groups](#find-the-brokers-between-groups-intermediate) and [Roles you can explain (RolX)](#roles-you-can-explain-rolx-advanced).

# Cohesive subgroups

## Cores, cliques and cohesive blocks [Intermediate]{.level}

**You want** the tight-knit groups inside a network.

```python
makeFromGDF("karate.gdf")
frLayout()
colorBy(coreness, lightgray, red)
[sorted(n.label for n in c) for c in largestCliques()]
cohesiveBlocks()
```

**How it works.** A *clique* is a group where everyone is tied to everyone:
the strictest definition, and brittle (one missing tie breaks it). A
*k-core* relaxes it: everyone has at least *k* ties inside the group.
`coreness` gives each member's deepest core, so colouring by it shows the
club's dense centre. *Cohesive blocks* (Moody and White) are nested groups
that stay connected after removing any *k*−1 members, so they catch groups
held together by many independent paths.

**Variations.** `kComponents(k)` finds the *k-components*: groups in which
every pair is joined by *k* independent paths (no shared members), largest
first, in the field `kcomponent_class`. A k-core only counts ties, so two dense
groups joined through a single member can form one k-core; they can't form
one k-component:

```python
[len(c) for c in kComponents(2)]          # bicomponents: 28 and 6 members
[len(c) for c in kComponents(3)]
```

**See also.** [*Kitchen: Cores and cliques*](GUESS-for-core.html#cores-and-cliques-intermediate), [Core and periphery](#core-and-periphery-intermediate) and [The core of a two-mode network](#the-core-of-a-two-mode-network-intermediate).

## Core and periphery [Intermediate]{.level}

**You want** to know whether a network is organised around a dense core
that everyone else hangs off, rather than around separate groups.

```python
makeFromGDF("karate.gdf")
frLayout()
corePeriphery().fit                       # 0.43; .size is 5
colorize(core)
resize(degree, 10, 40)
showMatrix(order=core)
```

![Five members form the karate club's core](img/sna-core-periphery.png)

**How it works.** `corePeriphery()` looks for the split that best matches
an ideal pattern: every pair that includes a core member is tied, and no
pair of peripheral members is (Borgatti and Everett). It stores 1 in `core`
for core members and returns that field, with the core's size in `.size`
and the correlation with the ideal in `.fit`. In the matrix, ordered by `core`, the core's rows and columns are
dense and the periphery's corner is nearly empty. In the karate club the
core is the instructor, the officer and three of their closest
associates: `m1`, `m2`, `m3`, `m33`, `m34`.

**Variations.** A two-group block model without degree correction finds the
same split here, because it groups nodes by how many ties they have:

```python
sbmClusters(2, degreeCorrected=false)
compareClusters(core, sbm_class)          # 1.0: the same five members
```

**Pitfalls.** Every network has a best core, so look at the fit and the
matrix before calling it core–periphery. A network with two communities can
also have a "core" of their leaders, as the karate club does.

**See also.** [Test a model of positions (generalized blockmodeling)](#test-a-model-of-positions-generalized-blockmodeling-advanced) and [*Kitchen: Does a model reproduce my network?*](GUESS-for-core.html#does-a-model-reproduce-my-network-advanced).

## Members of several groups at once [Intermediate]{.level}

**You want** groups that may overlap, because people belong to more than
one.

::: ingredients
**Ingredients:** `karate.gdf` · `cliquePercolationClusters` · `showOverlaps`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
cs = cliquePercolationClusters(3)
showOverlaps(cs, hulls=true)
[(n.label, n.cpm_classes) for n in (cpm_count > 1)]
```

**How it works.** Clique percolation (Palla et al., 2005) chains triangles
that share an edge into one community. Community detection usually gives
each person one group; here a person can sit in several. The club splits
into a large core of 25 and two small groups, one on each side of the
split. Two people are in two communities at once: the instructor (`m1`),
who also anchors a small circle of his own students, and `m32`, a member
of the officer's side who also belongs to a three-person cluster.
`showOverlaps` colours each community, draws the members of several as
pies, one slice per group, and with `hulls=true` shades each group.

**Variations.** `cliquePercolationClusters(4)` asks for groups built from
4-cliques: smaller, tighter groups. `linkCommunities()` clusters ties
rather than people (Ahn et al., 2010), which suits people who belong to
many contexts, such as family, work and sport. Each tie gets one context
(`link_class`) and each person all of theirs (`link_classes`).

**Pitfalls.** People in no community (`cpm_count == 0`) are not isolates:
they have ties, just none that close a triangle.

**See also.** [Grow a group around one person](#grow-a-group-around-one-person-intermediate) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

## Bridges with few ties [Intermediate]{.level}

**You want** the people who connect parts of a network without being
busy hubs themselves.

::: ingredients
**Ingredients:** `karate.gdf` · `bridging` · `betweenness`
:::

```python
makeFromGDF("karate.gdf")
[(n.label, round(n.bridging, 1), n.degree) for n in highest(bridging, 3)]
[(n.label, round(n.betweenness, 1), n.degree) for n in highest(betweenness, 3)]
colorBy(bridging, lightgray, red)
```

**How it works.** `betweenness` rewards lying on shortest paths, and the
busiest nodes win: the instructor (`m1`) and the officer (`m34`).
Bridging centrality (Hwang et al., 2006) multiplies betweenness by a
*bridging coefficient* that is high when a person's contacts are better
connected than they are. The top bridge is `m20`, with only three ties:
one each to the instructor, his student `m2` and the officer. Next is `m9`,
tied to both leaders and to the officer's side. Those are the people
through whom the two factions could still talk.

**Variations.** `weightedBridging()` treats heavy ties as short ones, for
networks whose weights mean closeness. `bridging_coef` on its own is the
coefficient without betweenness.

**See also.** [Find the brokers between groups](#find-the-brokers-between-groups-intermediate) and [*Kitchen: Components, bridges and cut points*](GUESS-for-core.html#components-bridges-and-cut-points-basic).

## Grow a group around one person [Intermediate]{.level}

**You have** one person of interest. **You want** the group they belong to,
without clustering everybody.

::: ingredients
**Ingredients:** `karate.gdf` · `localCommunity`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
colorize(club)
group = localCommunity(m34)
(local == true).size = 16
```

**How it works.** `localCommunity` starts a random walk at the seed that
keeps jumping back to it (personalised PageRank), ranks everyone by how
often the walk visits them, and then grows the group one person at a
time down that ranking. At each size it measures *conductance*: the share
of the group's ties that leave it. The size with the lowest conductance is
the group (Andersen, Chung and Lang; Leskovec's network community
profile), here 17 members around the administrator, m34, of whom 15 sided
with him in the split. Only 15 ties leave the group (conductance 0.195).
The chart shows conductance at every size; a clear dip means a real
group, a flat line means the person sits in no group in particular.

**Variations.** Several seeds, `localCommunity([m33, m34])`, find the group
around a pair. `motif="triangle"` counts triangles instead of ties, so the
group keeps its friends-of-friends together. It's fast on large networks,
since only the neighbourhood of the seed is visited.

Are there good groups at all, and of what size? `ncpPlot()` runs the same
sweep from 50 random seeds and charts, for every group size, the lowest
conductance found (the *network community profile*, Leskovec et al.):

```python
ncpPlot()
```

In the club the curve bottoms out at 17 members (conductance 0.128): the
officer's side, with m9. Groups larger or smaller are all less well
separated.

**Pitfalls.** The group depends on the seed: a broker between two groups
gets a mixture, or one side. Compare a few seeds.

**See also.** [Communities and the split they predict](#communities-and-the-split-they-predict-basic), [Members of several groups at once](#members-of-several-groups-at-once-intermediate) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).


## Who could be introduced? [Intermediate]{.level}

**You have** a friendship network. **You want** the *open triads*: two
friends of the same person who don't know each other yet. They are the
introductions most likely to happen (triadic closure), and the person in the
middle is the one who could make them.

::: ingredients
**Ingredients:** `karate.gdf` · `match` · `countPattern`
:::

```python
makeFromGDF("karate.gdf")
open3 = match("(a)-(b)-(c)", without="(a)-(c)")
len(open3)                                                      # 393
countPattern("(a)-(b)-(c)", at="b", without="(a)-(c)", name="open_triads")
countPattern("(n)-(a)-(b)-(n)", name="triangles")
resize(open_triads)
colorBy(triangles, white, red)
labelBy(name)
```

**How it works.** `match` takes a pattern drawn in ASCII, as in the graph
query language Cypher. `(a)-(b)-(c)` is a person `b` with two friends, and
`without="(a)-(c)"` drops the cases where those two are already friends.
The club has 393 open triads. `countPattern` stores a count for every node:

- `open_triads` counts how often a person is the `b` in the middle. The two
  leaders dominate: m34 is in the middle of 121 and m1 of 102.
- `triangles` counts closed triangles, `(n)-(a)-(b)-(n)`. m1 is in 18.

Together they give the local clustering coefficient: for m1, 18 closed out
of 18 + 102 pairs of friends, or 0.15. The leaders know many people who
don't know each other, which is what made them leaders, and why the club
split along their two circles.

**Variations.** One person's possible introductions:
`match("(a)-(b)-(c)", a=m1, without="(a)-(c)").c` is everyone two steps
from m1 who isn't already a friend. `predictLinks()` ranks such pairs by
how many friends they share. Add conditions to any name in the pattern to
ask who could connect the two factions:
`match("(a)-(b)-(c)", a=club == "Mr Hi", c=club == "Officer", without="(a)-(c)").b`.

## Communities and the split they predict [Basic]{.level}

```python
makeFromGDF("karate.gdf")
frLayout()
louvainClusters()
colorize(louvain_class)
shapeBy(club)
compareClusters(louvain_class, club)
```

**How it works.** Community detection finds groups denser inside than
between. Here, colour is the found community and shape is the side each
member actually joined after the split. The two largely coincide: the
fault line was visible in the friendships before the club broke up. See
the case study for a sharper version.

**Variations.** `motifClusters("triangle")` splits the club where the
fewest *triangles* are cut, rather than ties (Benson, Gleich and
Leskovec), so that groups of mutual friends stay together:

```python
motifClusters("triangle")
compareClusters(motif_class, club)
```

Its *motif conductance* (triangles cut ÷ triangles touching the smaller
side) is 0.035, and it puts 31 of 32 members on the side they joined (only m9 is misplaced). m10 and m12 are in no triangle,
so they get no group (`motif_class == -1`).

**See also.** [Case study: the karate club split](#case-study-the-karate-club-split-intermediate), [Test a model of positions (generalized blockmodeling)](#test-a-model-of-positions-generalized-blockmodeling-advanced) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

# Roles and positions

## Find structurally equivalent members [Advanced]{.level}

**You want** *roles*: sets of people tied in the same way to the same
others, whether or not they're tied to each other. Leaders who share the
same followers, or followers who share the same leaders, are examples.

::: ingredients
**Ingredients:** `karate.gdf` · `blockmodel` · `collapseBy`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
blockModelClusters(4)
colorize(blockmodel_class)
legendFor(blockmodel_class)
```

![Four positions in the karate club](img/sna-positions.png)

**How it works.** `blockModelClusters(count)` compares every pair of members' tie
profiles (whom they're tied to) by correlation and groups the most
similar into `count` positions, stored in `blockmodel_class`. The printed *image
matrix* gives the density of ties from each position to each other. A
dense diagonal cell means a cohesive position. A dense off-diagonal cell
with a sparse diagonal means a role that serves another, such as followers
who all tie to the same leaders but not to each other. In the karate club,
two large positions follow the two sides. A third position, members 5, 6, 7,
11 and 17, is a satellite of the instructor: tied to him and to each other
but to almost no one else. A fourth is the pair 25 and 26, who share the
same few officer-side contacts.

**Variations.** `collapseBy(blockmodel_class)` draws the reduced graph: one node per
position. Try several counts: there is no single right number, only
more or less useful simplifications.

Structural equivalence asks for the *same* contacts. Two
team leaders in different departments share no contacts at all, yet play
the same role. *Regular equivalence* calls two members similar when their
contacts are similar, counting paths of every length (Leicht, Holme and
Newman):

```python
top = similarTo(m34, method="regular", alpha=0.9, count=3)
[n.label for n in top]
colorBy(similarity, white, red)
```

`alpha` (below 1) weighs longer paths; the score is in `similarity`.

**Pitfalls.** Communities and positions answer different questions. A
position can hold people with no ties to each other at all (the followers
of one leader), and a community can mix leaders and followers.

**See also.** [Test a model of positions (generalized blockmodeling)](#test-a-model-of-positions-generalized-blockmodeling-advanced) and [Roles you can explain (RolX)](#roles-you-can-explain-rolx-advanced).

## Test a model of positions (generalized blockmodeling) [Advanced]{.level}

**You have** an idea of the structure: two rival factions, a core and its
periphery, a chain of command. **You want** to know whether the network
fits it, and who goes where.

::: ingredients
**Ingredients:** `karate.gdf` · `blockmodel` · `collapseBy`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
factions = blockmodel(model=[["den", "nul"], ["nul", "den"]], density=0.25, restarts=20, name="faction")
factions
colorize(faction)
(faction == 0).size = 14
```

**How it works.** Generalized blockmodeling (Doreian, Batagelj and
Ferligoj) starts from a model: for each pair of positions, the kind of
block of ties allowed between them. Here: two positions, each dense inside
(`den`, at least a quarter of the possible ties) and no ties between them
(`nul`). `blockmodel` moves people between positions until the network
fits the model as well as it can, and reports the *error*, the number of
ties that would have to be added or removed for a perfect fit. The error
is 10: the ten friendships that cross the factions. The two positions are
the club's real split, except for two members, who are near the middle.

Block types: `nul` (no ties), `com` (complete), `reg` (regular: everyone
in one position has a tie into the other, and is tied from it), `rre` and
`cre` (every row or every column), `rdo` and `cdo` (one member tied to all),
`den` (dense) and `dnc` (don't care). A core and its periphery is
`[["com", "dnc"], ["dnc", "nul"]]`. `model="structural"` and
`model="regular"` let it choose among null and complete, or null and
regular blocks. Compare models by their errors.

**Variations.** `collapseBy(faction)` draws the *image*, one node per
position. Run the same model on a later wave of the network and compare the
errors.

**Pitfalls.** The search can stop at a good but not the best partition,
especially with regular blocks: raise `restarts=` and check that the
answer comes back. The error counts ties, so it grows with the size of the
network; compare it with the number of ties.

**See also.** [Find structurally equivalent members](#find-structurally-equivalent-members-advanced) and [Core and periphery](#core-and-periphery-intermediate).

## Roles you can explain (RolX) [Advanced]{.level}

**You want** roles, as in the last two recipes, but described in plain terms,
and soft: a person can be partly one role and partly another.

::: ingredients
**Ingredients:** `karate.gdf` · `rolxRoles` · `pieChart`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
r = rolxRoles()
r
colorize(rolx)
pieChart([rolx0, rolx1, rolx2])
```

**How it works.** RolX (Henderson et al.) describes every member by counts:
their ties, the ties inside and leaving their ego network, and the averages
and totals of their neighbours' counts. It then factors those counts into a
few roles, picking how many by how compactly they describe the data, and
says what each role is high and low on. In the club it finds three: 18
peripheral members (few ties, small ego networks), 13 near the average, and
3 hubs (high degree, low clustering): the instructor m1, the administrator
m34 and his lieutenant m33. Each member's share of each role is in
`rolx0`, `rolx1`, …; the pie chart shows members who are part hub, part
ordinary.

**Pitfalls.** Roles summarise position, not personality, and a small
network supports only a few. The labels (hub, peripheral) are rules of
thumb applied to the explanations.

**See also.** [Find structurally equivalent members](#find-structurally-equivalent-members-advanced) and [Five ways to broker: Gould and Fernandez's roles](#five-ways-to-broker-gould-and-fernandezs-roles-intermediate).


# Homophily and mixing

## Do like link to like? [Basic]{.level}

**You have** a network and an attribute. **You want** to know whether ties
stay within groups.

::: ingredients
**Ingredients:** `adamic-glance.gdf` · `assortativity` · `mixingMatrix`
:::

```python
makeFromGDF("adamic-glance.gdf")
colorize(leaning)
interEdges(leaning).color = gray
assortativity(leaning)
mixingMatrix(leaning)
```

**How it works.** `assortativity(field)` is near 1 when ties stay within
values, 0 when they mix at random, and negative when they cross values.
`mixingMatrix` shows the counts behind it. For these 40 blogs the
assortativity is about 0.29: positive, but 210 of the 706 links cross
sides. These are the most prominent blogs, which watched and answered each
other. Adamic and Glance's study of many more blogs found the two sides
far more separated.

**Variations.** A numeric field is treated as a quantity: `assortativity(age)`
is the correlation of the values at the two ends of each tie. If the numbers
are codes for categories (a grade, a class, a department number), say so,
and the categorical measure is used instead:

```python
makeFromGDF("karate.gdf")
addNodeField("side_code", INTEGER, 0)
g.nodes.side_code = club.map({"Mr Hi": 1}, default=2)
assortativity(side_code, categorical=true)
```

**Pitfalls.** Homophily has two explanations that the network alone can't
separate: people choose similar others (*selection*), or tied people grow
alike (*influence*). Telling them apart needs data over time.

**See also.** [Is it homophily, or just friends of friends? (ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced).

## Is it homophily, or just friends of friends? (ERGM) [Advanced]{.level}

**You have** a network with an attribute, and ties within groups look
common. **You want** to know whether that is homophily, or something else
(triangle closure, popular members) that happens to keep ties in groups,
and how sure you can be.

::: ingredients
**Ingredients:** `karate.gdf` · `ergm` · `ergmGOF` · `simulateERGM`
:::

An exponential random graph model (ERGM) says how likely each tie is, given
the nodes' attributes *and the rest of the network*. Start with homophily
alone:

```python
makeFromGDF("karate.gdf")
colorize(club)
f1 = ergm("edges + nodematch(club)")
f1
```

`nodematch.club` is about 2.1 on the log-odds scale: a tie between two
members of the same faction has about e^2.1^ ≈ 8 times the odds of one across.
Now add triangle closure. `gwesp(0.5)` rewards ties that close triangles,
with diminishing returns for each further shared friend:

```python
f2 = ergm("edges + nodematch(club) + gwesp(0.5)")
f2
```

Homophily drops to about 1.6 and closure is clearly positive: part of what
looked like "like links to like" was friends of friends meeting. Homophily
is still large and significant once closure is allowed for.

**How it works.** `ergm` reads a formula of terms, as statnet's `ergm`
does. Terms like `edges` and `nodematch` depend only on the two people, so
the fit is an ordinary logistic regression and is exact. Terms like `gwesp`
depend on other ties, so `ergm` simulates networks by MCMC and adjusts the
estimates until the simulated networks match the observed one on every
term. A model is only believable if it also reproduces things it wasn't
fitted to:

```python
ergmGOF(f2)
```

`ergmGOF` simulates 50 networks from the model and compares their degree
distribution, edgewise shared partners and distances with the club's. Rows
with a small p are what the model misses. Here it's the two highest
degrees, 16 and 17: the instructor and the administrator. No term in the
model makes two people that central. To see what the model thinks a
network like this looks like, draw one, then go back:

```python
simulateERGM(f2)
undo()
```

**Variations.** `nodecov(field)` (numeric attributes: do richer people have
more ties?), `absdiff(field)` (do similar ages link?), `nodefactor(field)`
(are some groups more active?). For directed ties, `mutual` (reciprocity)
and `ttriple` (transitive closure). `estimate="MPLE"` is faster but its
standard errors are too small when ties depend on each other. For a network
observed at several times, save each wave with `saveState` and fit
`tergm("edges + nodematch(club)", "edges", ["w1", "w2", "w3"])`: one model
for which ties form, one for which ties last.

**Pitfalls.** Some models make the simulation run away to an empty or a
complete network (*degeneracy*): `ergm` then says so. `gwesp` with a
moderate decay (0.25 to 1) is much better behaved than `triangle`. The
estimates come from simulation, so they move a little between seeds
(`seed=`). Before trusting a model, check `ergmGOF`.

**See also.** [Do like link to like?](#do-like-link-to-like-basic) and [*Kitchen: Compare with a random network*](GUESS-for-core.html#compare-with-a-random-network-intermediate).

# Directed ties

## Reciprocity, triads and status [Intermediate]{.level}

**You have** directed ties (advice, citation, links). **You want** to know
how often they're returned and whether they form a hierarchy.

```python
makeFromGDF("adamic-glance.gdf")
reciprocity()
mutualEdges().color = red
triadCensus()
sortBy(authority)[-3:], sortBy(hub)[-3:]
```

**How it works.** *Reciprocity* is the share of directed ties returned.
The *triad census* counts the 16 kinds of three-node configuration.
Many transitive triads (A→B, B→C, A→C) and few cycles (A→B→C→A) suggest
a ranking. Many cycles suggest exchange among equals. Among the blogs, 61% of
links are returned, and transitive triads outnumber cycles 455 to 29: a
pecking order, not a ring. `authority` and
`hub` (HITS) split status into being pointed to by good hubs (authorities)
and pointing to good authorities (hubs).

**Variations.** `rankNodes()` places every node on a ladder so that ties
mostly point one way (SpringRank, De Bacco, Larremore and Moore). By default
an edge a → b pulls a one step above b, which suits dominance (a beat b)
and placement (b hired a's graduates). A link to a blog endorses the blog
linked, so here the edges are read the other way with `endorsements=true`.
It stores the position in `rank` and returns that field, with the share of
ties that agree with the ladder in `.agreement`:

```python
rankNodes(endorsements=true).agreement    # 0.65 of the links agree with the ladder
[n.name for n in sortBy(rank)[-3:]]       # the top: Wonkette, JuanCole, BlogJohnKerry
```

**See also.** [Friends and enemies](#friends-and-enemies-intermediate) and [*Software: Draw the layers*](GUESS-for-software.html#draw-the-layers-basic).

# Signed ties

## Friends and enemies [Intermediate]{.level}

**You have** ties that are positive or negative (friend or rival, trust or
distrust). **You want** to know whether the group is stable, and if not,
which ties are the trouble.

```python
newGraph("rivals")
for v in ["Ann", "Bob", "Cy", "Dee", "Eve", "Fay", "Gus"]:
    addNode(v)
Edge.sign = 1
ties = [("Ann", "Bob", 1), ("Ann", "Cy", 1), ("Bob", "Cy", 1), ("Dee", "Eve", 1), ("Eve", "Fay", 1),
        ("Dee", "Fay", 1), ("Fay", "Gus", 1), ("Cy", "Dee", -1), ("Bob", "Eve", -1), ("Ann", "Fay", -1),
        ("Cy", "Gus", -1), ("Gus", "Dee", -1)]
for a, b, sg in ties:
    e = addEdge(g.getNodeByName(a), g.getNodeByName(b))
    e.sign = sg
circleLayout()
g.nodes.size = 30
labelBy(name)
r = structuralBalance(sign)
colorize(camp)
(sign < 0).linestyle = "dashed"
r["frustrated"].color = red
r["balanced"], r["unbalanced"]
```

![Two camps, with the one tie that doesn't fit in red](img/sna-balance.png)

**How it works.** A network of friends and enemies is *balanced* (Heider,
Cartwright and Harary) when every cycle has an even number of negative
ties: "the enemy of my enemy is my friend". Harary showed that a balanced
network splits into at most two camps, with friendship inside each and
enmity between. `structuralBalance(sign)` reads an edge field of +1 and
−1 (or "+" and "−"), puts the best two-camp split in `camp`, and returns
whether the network is balanced, the triangles with an odd number of
negative ties, and the ties that disagree with the camps. Here Gus is a
friend of Fay but an enemy of Dee, who is Fay's friend. Two triangles are
unbalanced (Dee, Fay, Gus, with one negative tie, and Cy, Dee, Gus, with
three), and both run through the same tie: Gus–Dee, the one the camps
can't place.

**Variations.** Davis showed that a network can also be balanced with *more*
than two camps, if no cycle has exactly one negative tie.
`signedClusters(count)` (Doreian and Mrvar) looks for the best division
into `count` groups, minimising negative ties inside groups and positive
ties between, weighted by `alpha`:

```python
cl = signedClusters(3, alpha=0.8)
colorize(signed_class)
cl.error
```

With `alpha=0.8`, a negative tie inside a group costs four times as much as
a positive tie between groups. The best division now puts Gus on his own:
his friendship with Fay crosses groups (error 0.2), but neither of his
rivalries sits inside one. With two groups the error is 0.8.

`signedTriads(sign)` makes the comparison with chance (Leskovec,
Huttenlocher and Kleinberg): it counts the triangles of each sign pattern
and sets each count against what the same share of positive ties, placed
at random, would give:

```python
signedTriads(sign)
```

Balance theory predicts more +++ and +−− triangles than chance, and fewer
++− and −−−. Here there are only four triangles (two +++, one ++− and one
−−−), and no count is even 2 standard deviations from chance (the largest
surprise is 1.5): too few to say anything. The test is for networks with thousands of triangles.
On directed ties, `test="status"` checks status theory instead ("a
positive link points up, a negative one down").

**Pitfalls.** Balance theory predicts which configurations are under
strain, not that they will change. Real signed networks are rarely
perfectly balanced; compare the number of unbalanced triangles with what
the same signs shuffled at random would give (`signedTriads(sign,
trials=1000)` shuffles them).

**See also.** [Reciprocity, triads and status](#reciprocity-triads-and-status-intermediate).

# Two-mode networks

## People and the events they attend [Intermediate]{.level}

**You have** a two-mode (bipartite) network: people and the groups,
events or organisations they belong to. **You want** to see it, and then
to study the people through what they share.

::: ingredients
**Ingredients:** `southern-women.gdf` · `bipartiteLayout` · `project`
:::

```python
makeFromGDF("southern-women.gdf")
bipartiteLayout(kind)
colorize(kind)
labelBy(name)
```

![Women and the events they attended](img/sna-two-mode.png)

**How it works.** `bipartiteLayout(field)` draws the two kinds of nodes in
two rows and orders each row to reduce crossings, so groups of women who
attend the same events cluster together.

## The core of a two-mode network [Intermediate]{.level}

**You have** people and events. **You want** the regulars: the people who
come to many of the events that many of the regulars come to.

```python
makeFromGDF("southern-women.gdf")
bipartiteLayout(kind)
core = twoModeCore(kind, 4, 4)
showOnly(twomode_core)
```

**How it works.** The (k1, k2)-core of a two-mode network is the largest
part in which every event has at least k1 participants and every person at
least k2 events, both counted inside the core. It's peeled like a k-core:
anyone who falls short is removed, which may push others below, until
nothing changes. The order follows the field's sorted values, here events
first. The (4, 4)-core keeps 14 of the 18 women and the events they share;
Dorothy, Flora, Olivia and Pearl, who came to few of them, drop out. At
(5, 5) nothing is left. `showAll()` brings everyone back.

**Variations.** Is a core of 14 women remarkable? Compare a random two-mode
network with as many events, women and attendances:

```python
makeRandomBipartite(14, 18, 89)       # 14 "events" (kind 1), 18 "women" (kind 2), 89 ties at random
twoModeCore(kind, 4, 4)
```

Its (4, 4)-core keeps 13 events and 14 women (12 to 14 events and 13 to 15
women over five seeds). The size of the core is what any network this dense
gives; what is not random is that the real core keeps only 9 of the 14
events, the large ones.

**See also.** [Cores, cliques and cohesive blocks](#cores-cliques-and-cohesive-blocks-intermediate) and [*Ecology: Is a pollination network nested?*](GUESS-for-ecology.html#is-a-pollination-network-nested-advanced).

## Project onto one kind [Intermediate]{.level}

```python
makeFromGDF("southern-women.gdf")
project(kind, "woman", method="newman")
frLayout()
resize(affiliations, 8, 30)
resize(weight, 1, 8)
louvainClusters(); colorize(louvain_class)
labelBy(name)
```

![The women's network, projected](img/sna-projection.png)

**How it works.** `project(kind, "woman")` makes a new graph of just the
women, tying two when they attended an event together, and switches to it
(the two-mode graph stays: `use("main")` goes back). Every edge stores
`shared`, the number of events in common, and `weight` according to
`method`:

| method | weight | use when |
|---|---|---|
| `"count"` | the events shared | events are similar in size |
| `"jaccard"` | shared ÷ events either attended | some people attend everything |
| `"newman"` | each shared event adds 1/(its size − 1) | big events say less about a tie than small ones |

`affiliations` is each woman's number of events. The communities found
in the projection recover the two cliques that Davis and the Gardners
described.

**Variations.** `project(kind, "event")` gives the dual: events tied by the
women they share, which shows how the social calendar hung together.

A projection is a valued network, and Pajek's tools for valued networks find
its structure without choosing a threshold:

```python
makeFromGDF("southern-women.gdf")
project(kind, "woman")
frLayout()
groups = islands(weight, smallest=3, largest=10)
colorize(island)
showOnly(pathfinder(weight))
```

`islands(weight)` finds *line islands*: groups whose internal ties are all
stronger than any tie leaving them. With weights counting shared events,
the two islands are Davis's two cliques: Evelyn, Laura, Theresa, Brenda,
Charlotte, Frances, Eleanor and Ruth, and Nora, Sylvia, Helen, Katherina,
Myra and Verne. `pathfinder(weight)` keeps only the ties that no chain of
stronger ties beats, a backbone to draw instead of the hairball, and
`showAll()` brings the rest back.

**Pitfalls.** Projection makes dense, clique-ridden networks (everyone at one
event becomes a clique), so degree and clustering in the projection are
inflated. Compare with the two-mode graph, and prefer weighted measures.

**See also.** [*Text: Who writes with whom?*](GUESS-for-text.html#who-writes-with-whom-intermediate) and [*Investigations: Link people by what they share*](GUESS-for-investigations.html#link-people-by-what-they-share-intermediate).

## Which shared events mean something? [Advanced]{.level}

**You have** a projection, where every pair of women who attended any event
together is tied. **You want** only the ties that are stronger than
chance.

::: ingredients
**Ingredients:** `southern-women.gdf` · `project(backbone=…)` · `internalLinks`
:::

```python
makeFromGDF("southern-women.gdf")
internalLinks(kind, "woman")           # 55 of the 89 attendances aren't needed by the projection
project(kind, "woman", backbone="hypergeometric")
frLayout()
labelBy(name)
resize(p, 30, 8)                       # the smaller p, the bigger the tie
```

**How it works.** The plain projection ties 139 of the 153 pairs of women,
because a few big events bring nearly everyone together. A tie only means
something if two women shared more events than you'd expect from how many
each attended. `backbone="hypergeometric"` tests each pair: given that
Evelyn went to 8 of the 14 events and Theresa to 8, how likely is it that
they would share 7 or more if each picked events at random? Only the pairs
with p < 0.05 are kept (17 of 139), and each edge stores its `p`. Katherina
and Sylvia (p = 0.002) and Olivia and Flora (p = 0.011) are the strongest.
What's left is a sparse network of close pairs within Davis's two cliques.

The hypergeometric test treats every event as equally likely to be chosen.
Two other null models take the size of each event into account:

- `backbone="fdsm"` compares against random networks in which every woman
  attends as many events as she did and every event draws as many women
  (`samples=` of them).
- `backbone="sdsm"` keeps those numbers only on average, and is quicker.

Both are stricter: with only 18 women, SDSM keeps 2 ties at
`alpha=0.1`.

`internalLinks(kind, "woman")` shows how much of the two-mode network the
projection loses. It marks the attendances whose removal wouldn't change
the projection, because the women they connect also meet at another
event. Here that's 55 of the 89 attendances.

**Pitfalls.** The test is run once per pair and isn't corrected for running
139 of them, so expect a few ties to pass by chance. Lower `alpha` for a
stricter backbone.

## Women and events in the same groups [Intermediate]{.level}

**You have** a two-mode network. **You want** groups that hold both kinds
of node: the women *and* the events that bring them together.

::: ingredients
**Ingredients:** `southern-women.gdf` · `twoModeClusters` · `twoModeCentrality`
:::

```python
makeFromGDF("southern-women.gdf")
groups = twoModeClusters(kind)
colorize(twomode_class)
bipartiteLayout(kind)
twoModeCentrality(kind, "degree")
resize(bi_degree)
labelBy(name)
```

**How it works.** `twoModeClusters` maximises Barber's bipartite modularity,
which counts a tie inside a group only between a woman and an event. With
LPAwb+ it finds 4 groups (Q_B = 0.345):

- Evelyn, Laura, Theresa, Brenda, Charlotte, Frances and Eleanor with events
  E1 to E6;
- Nora, Sylvia, Helen, Katherina and Myra with E10 and E12 to E14;
- Ruth, Verne, Pearl and Dorothy with E7 to E9, the big events both groups
  attended;
- Flora and Olivia with E11.

That's Davis's two cliques, plus the people and events on their edge.
`twoModeCentrality(kind, "degree")` divides each node's degree by the size of
the other side, so women and events can be compared. E8 (attended by 78% of
the women) and E9 are the most central.

**Variations.** `twoModeClusters(kind, "brim")` uses Barber's BRIM and
splits the middle group differently. `bicluster(kind, 2)` asks for exactly
two blocks.

## Is it really two-mode? [Basic]{.level}

**You have** a network that should only join two kinds of node, such as
buyers and sellers, mentors and mentees, or partners in a contact network.
**You want** to check it, and find the ties that break the pattern.

::: ingredients
**Ingredients:** `isBipartite` · `bipartivity` · `bipartize` · `twoColor`
:::

```python
makeRandomBipartite(20, 20, 50, seed=3)            # two kinds, a0... and b0...
for a, b in [("a1", "a5"), ("b2", "b7"), ("a3", "a12")]:
    addEdge(a, b)                                    # three ties within a kind
isBipartite()
bipartivity()                                        # 0.993
bad = bipartize(edges=true)
bad.color = red
bad.width = 4
```

**How it works.** `isBipartite()` tries to split the nodes in two with no
tie inside a side. Here it can't, and it prints an odd cycle as proof
(`oddCycle()` returns it). `bipartivity()` measures how close the network
comes, from Estrada's spectral β, where 1 is fully two-mode. Here it's
0.993. `bipartivity("frustration")` is 1 minus the share of ties that must
sit inside a side: 0.943, which is 3 of 53. `bipartize(edges=true)` finds
those ties, the three that were added. `bipartize()` finds nodes to remove
instead.

Once the stray ties are gone, `twoColor()` splits the nodes into the two
sides and stores the split in a field, `side`. The two-mode commands can
then use it: `bipartiteLayout(side)`, `project(side, 1)`,
`twoModeStats(side)`.

```python
remove(bad)
isBipartite()
twoColor()
bipartiteLayout(side)
```

**Pitfalls.** `twoColor` splits each connected piece on its own. For a piece
with no labels, it can't know which half is "buyers", so it gives the larger
half 1. When you know the kinds, keep your own field.

## Pair people up [Intermediate]{.level}

**You have** two groups to pair off, such as mentors and mentees, or
reviewers and papers, where each side ranks the other. **You want**
pairings that nobody would rather break.

::: ingredients
**Ingredients:** a two-mode network with scores · `stableMatching` · `maxMatching`
:::

```python
import random
rng = random.Random(2)
addNodeField("role", VARCHAR, None)
addEdgeField("mentorScore", DOUBLE, 0.0)            # how much the mentor wants the mentee
addEdgeField("menteeScore", DOUBLE, 0.0)            # and the other way
mentors = [addNode(f"mentor{i}") for i in range(6)]
mentees = [addNode(f"mentee{i}") for i in range(8)]
for m in mentors: m.role = "mentor"
for t in mentees: t.role = "mentee"
for m in mentors:
    for t in mentees:
        if rng.random() < 0.6:                       # only pairs that could work are linked
            e = addEdge(m, t)
            e.mentorScore = rng.randint(1, 10)
            e.menteeScore = rng.randint(1, 10)
pairs = stableMatching(role, "menteeScore", "mentorScore", proposers="mentee")
pairs.color = red
pairs.width = 4
bipartiteLayout(role)
```

**How it works.** `stableMatching` runs Gale and Shapley's algorithm. Each
mentee proposes to the mentors in order of `menteeScore`, and each mentor
keeps the best offer so far by `mentorScore`. The result is *stable*: no
mentor and mentee would both rather be with each other than with their
partners. Here all 6 mentors are paired. Two mentees are left over, since
there are only 6 mentors.

The side that proposes gets its best stable outcome. With
`proposers="mentor"` the mentors get theirs; here both give the same
pairs. `maxMatching(role)` ignores preferences and only maximises the
number of pairs (also 6).

# Diffusion

## How far does it spread, and from where? [Intermediate]{.level}

**You want** to know how far something (a rumour, an infection, an
innovation) travels through a network, and how much it matters where it
starts.

::: ingredients
**Ingredients:** `karate.gdf` · `spread`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
spread([m1], "SIR", beta=0.15, gamma=0.3, seed=1)
colorBy(infected_at, yellow, red)
(infected_at < 0).color = lightgray
for n in infected_by != "":    # from the friend who passed it on
    sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)
reach = []
for k in range(20):
    spread([m12], "SIR", beta=0.15, gamma=0.3, seed=k, show=False)
    reach.append(len(infected_at >= 0))
sum(reach) / len(reach)
```

**How it works.** `spread(seeds, model)` simulates step by step. In the
SIR model each infected member infects each susceptible friend with
probability `beta` per step, and recovers with probability `gamma`. It
stores when each member was reached (`infected_at`, −1 if never) and
from whom (`infected_by`), and plots
the susceptible, infected and recovered counts. The first loop sends a
message to each member reached, from the friend who passed it on, one
step a second:
in GUESS the dots fan out from the instructor, and the message bar under
the graph replays the run. Because it's random, one
run proves little: the loop repeats it 20 times. Started from the
instructor, an outbreak with these parameters reaches about 18 members on
average. Started from member 12, who has a single friend, it reaches about
8. Position decides reach.

**Variations.** `showTime(t, infected_at)` replays a run step by step.
Compare `"SI"` (no recovery), and `"cascade"`, where each newly reached
member gets one chance to pass it on.

**See also.** [*Epidemiology: Simulate an outbreak*](GUESS-for-epidemiology.html#simulate-an-outbreak-basic), [*Epidemiology: Who infected whom, from dates alone*](GUESS-for-epidemiology.html#who-infected-whom-from-dates-alone-advanced) and [*Epidemiology: Fit the textbook model to a curve*](GUESS-for-epidemiology.html#fit-the-textbook-model-to-a-curve-intermediate).

## Simple and complex contagion [Advanced]{.level}

```python
makeFromGDF("karate.gdf")
spread([m1, m2], "threshold", threshold=0.4)
spread([m1, m34], "threshold", threshold=0.4)
```

**How it works.** Some things spread through single contacts (a cold).
Others need reinforcement from several (an expensive new habit). In the
*threshold* model a member adopts only once at least `threshold` of their
friends have. Seeded with two close allies, the instructor and member 2,
it reaches 14 members, and stalls at the edge of their side of the club.
Seeded with the two rival leaders, it reaches 29. Complex contagions need
seeds spread across groups, because bridging ties carry them poorly. That's
the opposite of the advice for simple contagions, where a single central
seed does well.

**See also.** [How far does it spread, and from where?](#how-far-does-it-spread-and-from-where-intermediate).

# Case studies

## Case study: the karate club split [Intermediate]{.level}

Zachary watched a university karate club for two years, during which a
dispute between the instructor and the club's officer split it in two. He
asked whether the split could be predicted from the friendships before it.

```python
makeFromGDF("karate.gdf")
frLayout()
(m1, m34).color = red
(m1, m34).size = 30
labelBy(label)
```

First, look: the instructor (`m1`) and the officer (`m34`) sit at the
centres of two loosely joined halves.

```python
fl = minCut(m1, m34)
fl
```

Zachary's own prediction was a minimum cut: the fewest friendship ties
that, removed, separate the two leaders. `minCut(a, b)` returns those ties.

```python
addNodeField("side", VARCHAR, None)
for n in g.nodes:
    closer = len(shortestPath(n, m1)) <= len(shortestPath(n, m34))
    n.side = "Mr Hi" if closer else "Officer"
compareClusters(side, club, method="ari")
louvainClusters(resolution=0.6)
compareClusters(louvain_class, club, method="ari")
colorize(club)
shapeBy(louvain_class)
```

![Sides joined (colour) against detected communities (shape)](img/sna-karate-split.png)

**Reading it.** A naive rule (each member follows whichever leader is fewer
steps away) gets an adjusted Rand index of 0.67 against the real split. It
misplaces members 25, 26 and 32, who are close to the instructor in steps
but bound to the officer's side by their friends. Louvain at a coarse
resolution (two communities) does better, at 0.88, and gets exactly one
member wrong: `m9`. Three of his five friends were on the officer's side,
yet he followed the instructor. Zachary's explanation is one no network
holds: he was close to his black-belt examination, and staying with the
instructor protected years of training. Report the mistakes, not just the
score.

**A model's view.** Instead of a community method, fit a stochastic block
model: the two groups that make the observed friendships most probable.

```python
sbmClusters(2, degreeCorrected=false)     # the plain model
sorted(n.name for n in g.nodes if n.sbm_class == 1)
sbmClusters(2)                            # degree-corrected (the default)
compareClusters(sbm_class, club)
```

The plain model splits the club into its five best-connected members and
everyone else: in that model, members of a group have similar numbers of
ties, so hubs group with hubs. Allowing for degree (Karrer and Newman)
recovers the two factions, except `m9` and `m10`. That is not a failure of
the search: this split has a higher likelihood (−739.4) than the real one
(−743.2). The model, too, can't see why `m9` stayed with the instructor.

## Case study: marriage, money and the Medici [Intermediate]{.level}

```python
makeFromGDF("florentine.gdf")
kkLayout()
labelBy(name)
heatMap(Medici)
for n in sortBy(betweenness)[-4:]:
    print(n.name, n.degree, round(n.betweenness, 1), round(n.constraint, 2))
```

The heat map colours families by marriage distance from the Medici. Eleven
of the other fourteen families are within two steps, and several reach
each other only through them. Their constraint is the lowest of any family, because their
in-laws weren't in-laws of each other. Now remove them and see what's left:

```python
saveState("with")
remove(Medici)
colorize(component)
graphStats()
```

Computed fields such as `component` and `betweenness` follow the edit:
they're recalculated the next time they're read. Without the Medici the network
falls into three pieces: the Acciaiuoli alone, the Pazzi and Salviati
together, and the other eleven. Their marriages were the glue of the
elite, which is why marrying into them was worth so much. `loadState("with")`
brings them back.

## Case study: the formal and the informal organisation [Advanced]{.level}

Every organisation has two structures: the chart (departments, reporting
lines) and the network of who actually talks to whom. Where they differ
is where coordination happens, or fails.

```python
makeFromGDF("sample.gdf")
colorize(dept)
louvainClusters()
compareClusters(louvain_class, dept)
mixingMatrix(dept, show=False)["dept4"]
```

The found communities agree with departments fairly well (normalized
mutual information about 0.75, where 1 is identical), but Louvain finds 44
communities for 21 departments: departments contain several working
groups. `mixingMatrix(dept)[d]` shows where one department's ties go.

```python
assortativity(dept)
subgraph(freq > 100, "heavy ties")
assortativity(dept)
```

`subgraph(freq > 100, "heavy ties")` opens a graph of just the 367 heavy
communication ties and the people they join (`use("main")` goes back). If assortativity by department rose there,
departments would be where the real work happens. If it fell, the
important work would cross department lines. Here it barely moves (0.77
to 0.76): heavy and light ties follow the chart alike. The exceptions are
the brokers (*Find the brokers between groups*): the few people whose
heavy ties cross departments.

# Capstone

## Capstone: finding the brokers in an organisation [Advanced]{.level}

**The problem.** An organisational consultant wants to find the people
who connect departments, and to understand each one's position. Who are
they? Which departments do they bridge? How redundant are their contacts?
This recipe builds a broker finder on the sample organisation:

- people are coloured by department and sized by how many departments
  their contacts span;
- a slider sets the minimum span to count as a broker, and the others fade;
- a drop-down focuses on one department and its outside ties;
- a click on a person shows their brokerage profile and highlights their
  ego network;
- a chart shows how constraint is distributed.

```python
makeFromGDF("sample.gdf")
forceAtlas2Layout()
colorize(dept)
addNodeField("span", INTEGER, 0)
for n in g.nodes: n.span = len(set(m.dept for m in n.getNeighbors()) - {n.dept})
resize(span, 4, 26)
plotHistogram(constraint)

def brokers(v):
    g.nodes.labelvisible = false
    picked = (span >= int(v))
    g.nodes.color = "215,215,215"
    colorize(dept)
    (span < int(v)).color = "225,225,225"
    picked.labelvisible = true
    summary.text = f"{len(picked)} people reach {int(v)} or more other departments"

def focus(d):
    team = (dept == d)
    contacts = [m for n in team for m in n.getNeighbors()]
    showOnly(list(team) + contacts)
    summary.text = f"{d}: {len(team)} people, {len(interEdges(dept) & (team <-> g.nodes))} ties outside"

def profile(n):
    reached = sorted(set(m.dept for m in n.getNeighbors()) - {n.dept})
    person.text = (f"{n.name} ({n.dept}): {n.degree} contacts in {len(reached)} other departments; "
                   f"effective size {n.effsize:.1f}, constraint {n.constraint:.2f}")
    center(egoNetwork(n))

summary, person = Label(""), Label("click a person")
ui.dock(Panel("Brokers", Slider(0, 6, 2, label="other departments reached", onChange=brokers),
              Dropdown(sorted(dept.distinct), label="department", onChange=focus),
              Button("Everyone", onClick=lambda: (showAll(), brokers(2))), summary, person, position="bottom"))
graphevents.clickNode = profile
brokers(2)
center(giantComponent())
```

![A broker finder: people sized by the number of other departments they reach](img/app-sna.png)

**How it works.**

- **The measure.** `span` counts, for each person, the departments their
  contacts belong to beyond their own: the raw material of brokerage (the
  brokerage recipe).
- **The slider.** It recolours and relabels so that only people above
  the threshold stand out. It doesn't hide anyone, so the brokers stay in
  context.
- **The drop-down.** It shows one department and everyone its members are
  tied to, with a count of the department's ties outside.
- **The click.** It reports the person's Burt measures, `effsize` and
  `constraint` (the ego-network recipe), and zooms to their ego network.
- **The chart.** `plotHistogram(constraint)` shows the distribution in a
  panel, so you can see where a given person falls.
