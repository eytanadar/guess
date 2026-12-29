---
title: "GUESS for Economic Networks"
subtitle: "Small worlds and giant components, favour exchange, diffusion of microfinance, learning and coordination, jobs through contacts, games on networks, network formation and the price of anarchy, trade, financial contagion and input–output shocks, with a network formation lab"
---

# Why networks?

Economists used to treat people and firms as if each traded with an
anonymous market. Many decisions are made through relationships instead:
a household borrows rice from a neighbour, a worker hears of a job from
a friend, a bank holds another bank's debt, a factory buys parts from a
few suppliers. Who is linked to whom then shapes prices, information and
risk. The questions this book answers:

- What do real economic networks look like, and which simple models
  reproduce them?
- Whom should you tell first so that a new product or programme spreads?
- How do people learn from neighbours, and when does a whole community
  switch to a new technology?
- When effort spills over to neighbours, who works hardest, and whose
  removal hurts most?
- Which networks will people form for themselves, and are those the
  ones that would be best for everyone?
- How does a failure in one country, bank or industry travel to the
  others?

This book assumes the Kitchen. Its datasets are real, in the cookbooks'
`data` folder (sources in `data/README.md`):

| file | what it is |
|---|---|
| `village-19-households.gdf` | the 204 households of one village in Karnataka, India, and nine kinds of relation among them (Banerjee, Chandrasekhar, Duflo & Jackson 2013). `mf` marks households that joined a microfinance programme, `leader` those with a village leader. Edges carry a true/false field per relation (`borrowmoney`, `lendmoney`, `kerorice`, `advice`, `rel`, `nonrel`, `visit`, `templecompany`, `medic`) and `ties`, how many hold. |
| `villages-microfinance.csv` | one row for each of the study's 43 villages: size, mean degree, microfinance take-up, and how central the leaders were. |
| `world-trade-2009.gdf` | 194 countries, linked when they traded at least $10 million in 2009 (Correlates of War trade data, as packaged by Jackson & Nei 2015). |
| `alliances-2000.gdf` | the countries of 2000 and their military alliances (ATOP), with whether each allied pair traded. |
| `economics-journals.gdf` | 42 economics journals and who cites whom (Pieters & Baumgartner 2002, as used by Čopič, Jackson & Kirman 2009). |
| `eurozone-claims-2011.gdf` | the cross-holdings of debt among six eurozone countries' banks at the end of 2011 (BIS, as in Elliott, Golub & Jackson 2014). |
| `input-output-bea-2023.gdf` | 71 US industries and the inputs each buys from the others in 2023 (Bureau of Economic Analysis). |
| `growth-degrees.csv` | six degree distributions studied by Jackson & Rogers (2007), from the web to a prison. |

Many recipes also build small networks by hand, because the models of
network economics are often clearest on six or ten nodes.

# What economic networks look like

## Small worlds [Basic]{.level}

**You want** to know how far apart households, countries or journals are
in their networks, and whether that's surprising. (Sources: the village
from Banerjee et al. 2013, trade from the Correlates of War, alliances
from ATOP, the journals from Pieters & Baumgartner 2002; see the table
above.)

::: ingredients
**Ingredients:** `village-19-households.gdf` · `world-trade-2009.gdf` · `alliances-2000.gdf` · `economics-journals.gdf` · `averagePathLength` · `transitivity`
:::

```python
import math
rows = []
for f in ["village-19-households.gdf", "world-trade-2009.gdf", "alliances-2000.gdf", "economics-journals.gdf"]:
    makeFromGDF(f)
    n, k = len(g.nodes), g.nodes.degree.avg
    rows.append((f, n, round(k, 1), round(averagePathLength(), 2), round(math.log(n) / math.log(k), 2), round(transitivity(), 2)))
makeErdosRenyiRandom(204, 9.0 / 203)
rows.append(("random, as the village", 204, round(g.nodes.degree.avg, 1), round(averagePathLength(), 2), round(math.log(204) / math.log(9.0), 2), round(transitivity(), 2)))
rows >> table(columns=["network", "nodes", "mean degree", "mean distance", "log n / log k", "clustering"])
```

**How it works.** In a network where each node has k neighbours, and
those have k more, the number reached multiplies by about k at each step,
so everyone is reached after about log n / log k steps. That rough count
is the benchmark: the village's 204 households, with 9 relations each on
average, are 2.7 steps apart, close to the 2.42 it predicts and to the
2.65 of a random network of the same size and density. Countries that
trade are 1.7 steps apart, and journals 1.4: with dozens of partners
each, almost everyone is a neighbour's neighbour.

What the random network doesn't reproduce is *clustering*, the share of
a node's pairs of neighbours who are linked themselves (`transitivity`):
0.17 in the village against 0.05 at random. Real networks are short
*and* clustered, which is Watts and Strogatz's (1998) "small world". The
alliances' 0.92 comes from how they are made: a treaty with ten members
ties all ten to each other.

**Pitfalls.** `averagePathLength` averages over pairs that can reach each
other. Four village households have no recorded relation at all, and
are simply left out.

## How unequal are connections? [Intermediate]{.level}

**You want** to know whether a few nodes hold most of the links, and what
that says about how the network grew.

::: ingredients
**Ingredients:** `growth-degrees.csv` · `fitHybridGrowth` · `makeHybridGrowth` · `fitDistribution`
:::

Jackson and Rogers (2007) proposed that newcomers to a network meet some
people at random and others through those they already know. Meeting
friends of friends favours the well-connected (whoever has many links is
many people's friend), so the more links are made that way, the heavier
the tail of the degree distribution. `fitHybridGrowth` estimates the
share made at random from the degrees alone; the paper's six networks
are in `growth-degrees.csv` (source: Jackson & Rogers 2007).

```python
import csv
degrees = {}
for r in csv.DictReader(open("growth-degrees.csv")):
    degrees.setdefault(r["network"], []).extend([int(r["degree"])] * int(r["count"]))
rows = []
for net, d in degrees.items():
    fit = fitHybridGrowth(d, show=false)
    rows.append((net, len(d), round(fit["m"], 1), round(fit["randomShare"], 2), round(fit["R2"], 2)))
rows >> table(columns=["network", "nodes", "mean degree", "share met at random", "R2"])
```

```python
rows = []
for share in [0, 0.3, 0.6, 1]:
    makeHybridGrowth(2000, m=4, randomShare=share, layout=false)
    rows.append((share, round(fitHybridGrowth(show=false)["randomShare"], 2), max(g.nodes.indegree)))
rows >> table(columns=["true share", "estimated", "largest in-degree"])
```

```python
makeFromGDF("world-trade-2009.gdf")
fd = fitDistribution()
{"alpha": round(fd["powerlaw"]["alpha"], 2), "xmin": fd["xmin"], "n": fd["n"]} >> table
```

**How it works.** The first table reads the six networks the paper
studied. The web and the citation network were grown mostly through
existing links (40% and 42% at random); the co-author, ham-radio,
prison and romance networks mostly at random (86% to 100%), as the
paper also concluded. The romance network fits worst (R² 0.59): with a
mean degree of 1.7, most people have one partner and there is little
distribution to fit.

The second block checks the method on networks grown with a known
share. It ranks them correctly but reads them low, by about 0.06 to
0.1 (0.24 for a true 0.3, 0.50 for 0.6), except at zero, which it reads
as 0.13. The largest in-degree shows what the share does: 1,927 links
for one node when everyone meets through links, 35 when everyone meets
at random.

**Is it a power law?** The trade network's degrees are not.
`fitDistribution` fits a power law to the 88 countries with 53 or more
partners (exponent 2.86) but a lognormal and an exponential both fit
better (p = 0.01 and 0.0001). A country can trade with at most 193
others, which cuts the tail short. Heavy tails are common, but they
should be tested rather than read off a log-log plot (Clauset, Shalizi &
Newman 2009).

## When does a giant component appear? [Basic]{.level}

**You want** to know how many links a population needs before most of
it is connected: before a rumour, a credit chain or a market can reach
almost everyone.

::: ingredients
**Ingredients:** `makeErdosRenyiRandom` · `giantComponent` · `percolation` · `plotLine`
:::

```python
curve = []
for k in [0.25, 0.5, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 2, 2.5, 3, 4]:
    makeErdosRenyiRandom(2000, k / 1999.0, seed=1)
    curve.append((k, len(giantComponent()) / 2000.0))
plotLine(curve, title="Largest component", xlabel="mean degree", ylabel="share of nodes")
[(k, round(s, 2)) for k, s in curve] >> table(columns=["mean degree", "largest component"])
```

![The share of nodes in the largest component of a random network jumps once the mean degree passes 1](img/app-econ-giant.png)

```python
makeFromGDF("village-19-households.gdf")
curve = percolation(bond=true, theory=true)
near = lambda p: min(curve, key=lambda c: abs(c[0] - p))[1]
[(p, round(near(p), 2)) for p in [0.05, 0.1, 0.2, 0.5, 1]] >> table(columns=["share of ties kept", "largest component"])
```

**How it works.** In a random network of 2,000 nodes, the largest
connected piece is tiny while the mean degree is below 1: with 0.9 links
each, it holds 2% of the nodes. Just above 1 it takes off: 33% at 1.25,
77% at 2 and 98% at 4. Erdős and Rényi (1960) proved that the threshold
is exactly a mean degree of 1, where each node, on average, leads on to
one more.

The second block asks the same of the village: keep each of its ties at
random with some probability and measure the largest piece.
`percolation(bond=true, theory=true)` prints the critical share of ties
two ways; Molloy and Reed's (1995) formula, which uses the degrees,
gives 0.068. Keeping only 10% of the village's ties still connects 28% of
the households, and 20% connects two thirds. Uneven degrees lower the
threshold: a household with 40 relations stays connected through
almost any sample of them.

**See also.** [*Epidemiology: The epidemic threshold*](GUESS-for-epidemiology.html#the-epidemic-threshold-intermediate) uses the same threshold for outbreaks.

## Your friends have more friends than you [Basic]{.level}

**You want** to compare how connected people are with how connected
their contacts are.

```python
makeFromGDF("village-19-households.gdf")
linked = degree > 0
mine = linked.degree.avg
theirs = sum(n.getNeighbors().degree.avg for n in linked) / len(linked)
fewer = [n for n in linked if n.getNeighbors().degree.avg > n.degree]
{"mean relations": round(mine, 1), "their contacts' mean": round(theirs, 1), "fewer than their contacts": len(fewer), "households": len(linked)} >> table
```

**How it works.** The 200 households with any relation have 9.2
relations on average, but their contacts have 17.0. That's the
friendship paradox (Feld 1991): a household with 40 relations appears in
40 lists, one with 2 in only 2, so a contact picked from a list is
likely to be well connected. For 155 of the 200 households, the average
contact has more relations than they do.

It matters for policy. Asking a random household to name a contact, and
then informing or vaccinating that contact, reaches better-connected
households without knowing the network. *Epidemiology* has the same
calculation for a school: [*Your contacts have more contacts than you*](GUESS-for-epidemiology.html#your-contacts-have-more-contacts-than-you-basic).

## Do like households link to like? [Basic]{.level}

**You want** to know whether households mostly relate to others like
themselves (homophily). The study recorded caste, but this file leaves
it out, so we use what it has: the household's electricity, its
latrine, whether it has a leader, and the number of rooms.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `segregationIndex` · `assortativity`
:::

```python
makeFromGDF("village-19-households.gdf")
segregationIndex(electricity)
```

```python
{"by leader": assortativity(leader, categorical=true), "by rooms": assortativity(rooms)} >> table
```

**How it works.** Households with private electricity, the largest
group (97 of 204), keep 67% of their ties among themselves, against
47% if ties ignored electricity: Coleman's index (`coleman`) is 0.37,
on a scale where 0 is no preference and 1 is no tie outside. The other
two groups mix close to chance (0.02 and 0.05). Freeman's index for the
whole village is 0.22. Leaders show no preference for other leaders
(assortativity 0.00), nor large houses for large houses (0.04).

Coleman's index is the inbreeding homophily of Currarini, Jackson and
Pin (2009): how much more a group keeps to itself than its size alone
would give. The SNA book covers the measures in more depth: [*SNA: Do like link to like?*](GUESS-for-sna.html#do-like-link-to-like-basic).

## Favours need friends in common [Intermediate]{.level}

**You want** to know why lending relations cluster. Jackson,
Rodriguez-Barraquer and Tan (2012) argued that a favour, such as lending
rice or money, is safer when the two households have a friend in common:
a household that fails to return the favour risks its relation with that
friend too. They call a tie *supported* when such a friend exists.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `rewire` · `makeErdosRenyiRandom`
:::

```python
makeFromGDF("village-19-households.gdf")
def supported(e):
    return len(set(e.node1.getNeighbors()) & set(e.node2.getNeighbors())) > 0
def support(edges):
    edges = list(edges)
    return round(sum(supported(e) for e in edges) / float(len(edges)), 2)
favours = [e for e in g.edges if e.borrowmoney or e.lendmoney or e.kerorice]
others = [e for e in g.edges if not (e.borrowmoney or e.lendmoney or e.kerorice)]
real = (support(favours), support(others), support(g.edges))
rewire(seed=1)
same_degrees = support(g.edges)
makeErdosRenyiRandom(204, 918 / (204 * 203 / 2.0), seed=1)
[("village", real[2]), ("favour ties", real[0]), ("other ties", real[1]), ("same degrees, rewired", same_degrees), ("random", support(g.edges))] >> table(columns=["network", "ties with a friend in common"])
```

**How it works.** `supported(e)` checks whether the two ends of a tie
share a neighbour (any relation). In the village, 84% of ties are
supported: 85% of the favour ties (borrowing or lending money, kerosene
or rice) and 81% of the rest. `rewire` shuffles the ties while every
household keeps its number of relations; support then falls to 68%. In
a plain random network with the same number of ties it is 35%.

So most support is not an accident of who has many ties: the village
closes triangles far more than chance, and favour ties a little more
than others. Jackson, Rodriguez-Barraquer and Tan found favour ties far
more supported than chance across the study's villages.

**Variations.** Count support only through favour ties, or require two
common friends: `len(...) > 1`.

# Diffusion and learning

## Whom to tell first: leaders and microfinance [Intermediate]{.level}

**You want** to know whether *where* a programme starts matters. In 43
Karnataka villages, a microfinance lender first told the village leaders
(teachers, shopkeepers, heads of self-help groups) and let the news
spread. Banerjee, Chandrasekhar, Duflo and Jackson (2013) asked whether
villages whose leaders happened to be more central took it up more.
`villages-microfinance.csv` has one row per village (source: Banerjee et
al. 2013).

::: ingredients
**Ingredients:** `villages-microfinance.csv` · `plotScatter` · `village-19-households.gdf` · `diffusionCentrality`
:::

`makeFromCSV` with only a node table and `id=` reads the villages as
nodes without edges, so `plotScatter` can draw them:

```python
import numpy as np
g.clear()
makeFromCSV("villages-microfinance.csv", id="village")
plotScatter(leader_eigenvector, takeup, xlabel="leaders' mean eigenvector centrality", ylabel="microfinance take-up")
lead = [n.leader_eigenvector for n in g.nodes]
take = [n.takeup for n in g.nodes]
slope = np.polyfit(lead, take, 1)[0]
{"correlation": round(float(np.corrcoef(lead, take)[0, 1]), 2), "slope": round(float(slope), 2), "sd of centrality": round(float(np.std(lead)), 3)} >> table
```

![Each dot is a village: where the leaders who heard first were more central, more households joined](img/app-econ-takeup.png)

```python
corr = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 2)
{"mean degree": corr([n.mean_degree for n in g.nodes], take), "leader share": corr([n.leader_share for n in g.nodes], take), "households": corr([n.households for n in g.nodes], take)} >> table
```

```python
makeFromGDF("village-19-households.gdf")
frLayout()
diffusionCentrality();
diffusion >> size(4, 30)
mf >> color({true: orange, false: lightgray})
(leader == true).style = "square"
g.edges.color = "120,120,120,40"
center(giantComponent())
highest(diffusion, 5) >> table(degree, diffusion, eigenvector, leader, mf, columns=["household", "degree", "diffusion", "eigenvector", "leader", "joined"], digits={"diffusion": 1, "eigenvector": 3})
```

![Village 19: households sized by diffusion centrality, orange if they joined, leaders as squares](img/econ-village.png)

```python
{"with degree": corr([n.diffusion for n in g.nodes], [n.degree for n in g.nodes]), "with eigenvector": corr([n.diffusion for n in g.nodes], [n.eigenvector for n in g.nodes])} >> table
{"leaders": round((leader == true).diffusion.avg, 1), "others": round((leader == false).diffusion.avg, 1)} >> table
```

**How it works.** Across the 43 villages, the leaders' mean eigenvector
centrality and the share of other households that joined have a
correlation of 0.52. The fitted slope is 2.58: one standard deviation
more leader centrality (0.017) goes with 4.4 percentage points more
take-up, where the average is 18.5%. Village size, density and the
share of households with a leader don't predict take-up that way (−0.48,
−0.25 and −0.01; larger villages joined less).

The paper's measure is *diffusion centrality*: how many times, in
expectation, the village hears the news if it starts at a household and
each informed household passes it to each contact with probability p,
for T rounds. In village 19, `diffusionCentrality()` uses p = 1/λ~1~ =
0.065 (λ~1~ the largest eigenvalue of the adjacency matrix) and T = 5 (the
diameter). The values follow eigenvector centrality closely (correlation
0.99) and degree a little less (0.97); leaders average 4.4 against 2.7
for others. The most central household, h156, is a leader with 44
relations; it did not join (42 households did).

**Pitfalls.** Leaders weren't placed at random in the network, so the
cross-village correlation is suggestive, not proof; the paper adds
controls and a model of how the news spread. Within one village,
diffusion centrality with a large T is nearly eigenvector centrality;
the measures differ most when T is small.

## Seeding a product [Intermediate]{.level}

**You want** to choose five households to give a new product to, so that
word of mouth reaches as many as possible.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `influenceMax` · `spread`
:::

```python
import random
makeFromGDF("village-19-households.gdf")
picks = influenceMax(5, beta=0.1)
def reach(seeds, runs=300):
    total = 0
    for r in range(runs):
        spread(seeds, model="cascade", beta=0.1, seed=r, show=false)
        total += len(infected_at >= 0)
    return round(total / float(runs), 1)
rng = random.Random(1)
[("influenceMax", reach(picks)), ("most ties", reach(highest(degree, 5))),
 ("five leaders", reach(rng.sample(list(leader == true), 5))), ("five at random", reach(rng.sample(list(g.nodes), 5)))] >> table(columns=["seeds", "households reached"])
```

**How it works.** In an independent cascade, each newly convinced
household gets one chance, here 10%, to convince each contact.
`influenceMax` picks seeds greedily (Kempe, Kleinberg & Tardos 2003): the
first alone reaches 47.5 households on average, and five reach 64.
`reach` checks each set with 300 simulated cascades. The five households
with the most ties do as well (63.8). Five leaders chosen at random reach
56.4, five random households 39.2.

In a village this dense, degree is a good enough guide, and most of the
gain comes from the first seed: the next four add only 17 households
between them, because their audiences overlap. The greedy method earns
its keep when the best-connected nodes share their contacts, so that
the second-best hub adds little.

## Contagion, immunization and attack [Basic]{.level}

**You want** to know how far a disease (or a default, or a rumour) would
spread through the village, and how much protecting a few households
helps.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `outbreaks` · `robustness`
:::

```python
makeFromGDF("village-19-households.gdf")
sizes = outbreaks(300, beta=0.05, gamma=0.2)
{"mean size": round(sizes.mean, 1), "share taking off": round(sizes.large, 2), "size when it does": round(sizes.meanLarge, 1)} >> table
shot = outbreaks(300, beta=0.05, gamma=0.2, immune=highest(degree, 20), show=false)
{"mean size, hubs immune": round(shot.mean, 1), "share taking off, hubs immune": round(shot.large, 2)} >> table
```

```python
robustness(["random", "degree"]);
```

**How it works.** In 300 simulated outbreaks (each contact infected with
probability 0.05 a day, recovery after five days on average), 56% take
off and those reach 137 households; the mean over all runs is 78.
Vaccinating the 20 households with the most relations (`immune=`), a
tenth of the village, cuts the mean to 16.7 and the share taking off to
22%. `robustness` shows the same from the network's side: removing
households at random, the largest connected piece falls below half after
45% are gone; removing the best connected first, after 25%.

This is the robustness of heavy-tailed networks (Albert, Jeong &
Barabási 2000): they survive random losses and break under targeted
ones. [*Epidemiology: Whom to vaccinate first?*](GUESS-for-epidemiology.html#whom-to-vaccinate-first-intermediate) compares vaccination strategies.

## Learning from neighbours [Intermediate]{.level}

**You want** to know whether a village that talks things over ends up
right. In DeGroot's (1974) model, each household repeatedly replaces its
belief with the average of its contacts' beliefs. Golub and Jackson
(2010) asked when such averaging recovers the truth.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `opinionInfluence`
:::

Each household starts with a noisy signal of a true value, 10 (say, the
price a crop will fetch), with a standard deviation of 2:

```python
import random
makeFromGDF("village-19-households.gdf")
remove([n for n in g.nodes if n not in giantComponent()]);
addNodeField("signal", DOUBLE, 0);
rng = random.Random(1)
for n in g.nodes: n.signal = 10 + rng.gauss(0, 2)
r = opinionInfluence(signal, 1)
round(r.consensus, 2), round(g.nodes.signal.avg, 2), r.rounds
[(n, n.degree, round(r.weights[n], 4)) for n in sorted(g.nodes, key=lambda n: -r.weights[n])[:3]] >> table(columns=["household", "degree", "weight in the consensus"])
```

```python
w = r.weights
err_consensus = err_average = 0
for t in range(500):
    for n in g.nodes: n.signal = 10 + rng.gauss(0, 2)
    err_consensus += (sum(w[n] * n.signal for n in g.nodes) - 10) ** 2
    err_average += (g.nodes.signal.avg - 10) ** 2
{"consensus error": round((err_consensus / 500) ** 0.5, 3), "average error": round((err_average / 500) ** 0.5, 3), "effective households": round(1 / sum(v * v for v in w.values()))} >> table
```

**How it works.** `opinionInfluence(signal, 1)` makes every household
listen only to its contacts (susceptibility 1 is DeGroot's model). After
88 rounds everyone agrees on 10.15. The result's `.weights` say how much
each household's starting signal counts in that consensus: with equal
weight on each contact, it is proportional to degree, so h156, with 44
relations, counts 2.4%, against 0.5% for an average household.

The second block draws 500 fresh sets of signals and compares two
estimates of the truth: the consensus and the plain average. The
consensus is off by 0.174 (root mean square error), the average by
0.137. Uneven weights waste information: the consensus is as accurate
as an average of 117 households, not 200 (1/Σw²). Golub and Jackson's
"wise crowds" condition is that the largest weight shrink to zero as the
society grows; a village where one household's word counted for half
would learn badly however large it was.

**See also.** [*SNA: How do opinions settle?*](GUESS-for-sna.html#how-do-opinions-settle-intermediate) for stubborn
agents (susceptibility below 1).

## When does a new technology take over? [Intermediate]{.level}

**You want** to know whether a better technology spreads when it only
pays to adopt once enough of your contacts have. In a coordination game,
a household switches when at least a share q of its contacts have
switched; q is lower the better the new technology is. Morris (2000)
showed that whether a few adopters can convert everyone depends on q and
on how the network is knit.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `spread(model="threshold")` · `bootstrapPercolation`
:::

```python
makeFromGDF("village-19-households.gdf")
rows = []
for q in [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
    row = [q]
    for k in [1, 3, 10]:
        spread(highest(degree, k), model="threshold", threshold=q, show=false)
        row.append(len(infected_at >= 0))
    rows.append(row)
rows >> table(columns=["threshold", "1 seed", "3 seeds", "10 seeds"])
```

```python
curve = bootstrapPercolation(k=3, show=false)
[(round(f, 3), round(s, 2)) for f, s in curve[1:5]] >> table(columns=["started", "ended"])
```

**How it works.** Seeds are the best-connected households. With one
seed the technology takes over the whole connected village when q is
0.1 or less, and stops at 3 households when q = 0.2. Three seeds carry it
up to q = 0.2, ten seeds up to q = 0.4. Above that, each household's
other contacts outweigh the seeds, and adoption stalls in small pockets
(27 households with ten seeds at q = 0.5).

`bootstrapPercolation(k=3)` asks the same with a fixed number instead of
a share: a household adopts once three contacts have. Starting from a
random 2.5% of households, 19% end up adopting; from 5%, 83%. The jump
between is sudden, which is what makes technology adoption (and bank
runs) hard to predict: a small change in the start flips the outcome.

## Games with the neighbours: cooperation and conventions [Intermediate]{.level}

**You want** to know whether people who play a game only with their
neighbours end up cooperating, and which conventions a network can
hold in place. In a *prisoner's dilemma* each player does better by
defecting whatever the other does, yet both do better if both
cooperate. Nowak and May (1992) found that on a grid, where you play
only with the people next to you, cooperators can survive in clumps.

::: ingredients
**Ingredients:** `makeLattice` · `evolveGame` · `florentine.gdf` · `nashEquilibria`
:::

```python
makeLattice([30, 30], circular=true, neighbors=8)
rows = []
for b in [1.05, 1.1, 1.15, 1.2, 1.3]:
    evolveGame([[1, 0], [b, 0]], beta=10, steps=300, show=false)
    rows.append([b, round(len(strategy == "C") / 900, 2)])
rows >> table(columns=["temptation", "share cooperating"])
```

**How it works.** `makeLattice([30, 30], circular=true, neighbors=8)`
is a grid of 900 players whose edges wrap around (a torus, so no one
sits on a border), each with eight neighbours: the four beside and the
four on the diagonals. The game `[[1, 0], [b, 0]]` lists what a
cooperator gets against a cooperator (1) and against a defector (0),
then what a defector gets against each (b and 0). The *temptation* b is
how much a defector gains by exploiting a cooperator; above 1 the game
is a prisoner's dilemma (in its weak form, since mutual defection pays
the same as being exploited). Everyone plays all eight neighbours and
adds up the payoffs. Then, again and again, a random player looks at a
random neighbour and copies the neighbour's strategy with probability
1 / (1 + exp(−βΔ)), where Δ is the neighbour's payoff minus its own: the
*Fermi rule* (Szabó and Tőke 1998). With `beta=10` a better-paid neighbour is nearly always
copied; a small β would make the copying close to a coin toss.

Half the players start as cooperators. With b = 1.05 about 57% are
cooperating after 300 rounds (a round gives every player one chance to
copy, on average), and with b = 1.15 about a third. At b = 1.2 the
cooperators die out, after 128 rounds. Where they survive, they do so
in clumps: a cooperator inside a clump earns 1 from each of its
cooperating neighbours, while a defector on the clump's edge can
exploit only the few cooperators it touches. Watch it happen:

```python
evolveGame([[1, 0], [1.1, 0]], beta=10, steps=300)
strategy >> color
```

The chart shows the share of cooperators falling from half to 14% in
the first five rounds, as isolated cooperators are exploited, and then
climbing back, past half by round 50, as the surviving clumps grow. It
then wanders between about 0.47 and 0.57.

A *coordination game* has the opposite problem. Two conventions each
work if your neighbours share them, and there are many equilibria. Say
C pays 2 per neighbour who also plays C, D pays 1 per neighbour who also
plays D, and a mismatch pays nothing. All-C is best for everyone, but is
it the only stable outcome? `nashEquilibria` lists every assignment in
which no one gains by switching alone (the pure Nash equilibria):

```python
makeFromGDF("florentine.gdf")
eq = nashEquilibria([[2, 0], [0, 1]]);
from collections import Counter
sorted(Counter(list(e.values()).count("D") for e in eq).items()) >> table(columns=["families playing D", "equilibria"])
[sorted(v.name for v in e if e[v] == "D") for e in eq if list(e.values()).count("D") == 4]
```

Among the 15 Florentine families with marriage ties there are 36
equilibria. All-C and all-D are two of them; in the other 34, part of
the network keeps the worse convention. The smallest such group is
four families, Bischeri, Castellani, Peruzzi and Strozzi, who are
married mostly to each other. A family switches to C only if at least
a third of its partners play C (2 × a third = 1 × two thirds), and each
of the four has at least two thirds of its ties inside the group. This
is Morris's (2000) condition from the previous recipe, seen from the
other side: a group that is cohesive enough can't be converted from
outside.

**Pitfalls.** Two of the four, Castellani and Bischeri, have exactly
two thirds of their ties in the group and get the same payoff either
way. `nashEquilibria` counts a tie as no reason to switch. Make C pay a
little more (2.1) and only 4 equilibria are left: all-C, all-D, and two
in which a pair of families (Albizzi and Ginori, or Pazzi and Salviati)
plays C while everyone else plays D. The search tries
every combination, choosing node by node, so it suits networks of a few
dozen nodes. `evolveGame` takes snowdrift and stag-hunt payoffs too, and
other rules ("imitate", "best", "logit"); the outcome of a spatial game
depends on the rule as much as on the payoffs, so report both.

## Jobs through friends [Advanced]{.level}

**You want** to see how hearing of jobs through friends shapes
unemployment. Calvó-Armengol and Jackson (2004) model a labour market
where, each period, employed workers lose their job with some
probability, and everyone hears of an opening with some probability.
Someone out of work takes the job; someone employed passes the news to
a friend who is out of work. The recipe simulates it on the village's
households.

::: ingredients
**Ingredients:** `village-19-households.gdf` · plain Python
:::

```python
import random
def labour_market(news=0.02, loss=0.015, periods=2000, network=True, seed=1):
    rng = random.Random(seed)
    people = [n for n in g.nodes if n.degree > 0]
    friends = {n: list(n.getNeighbors()) for n in people}
    ends = [(e.node1, e.node2) for e in g.edges]
    job = {n: True for n in people}
    spell = {n: 0 for n in people}
    found, waiting = [0] * 6, [0] * 6
    jobs = both = pairs = 0
    for t in range(periods):
        for n in people:                          # some lose their job
            if job[n] and rng.random() < loss:
                job[n] = False
        hired = set()
        for n in people:                          # news of an opening
            if rng.random() < news:
                if not job[n]:
                    hired.add(n)
                elif network:                     # passed to a friend without work
                    out = [m for m in friends[n] if not job[m]]
                    if out:
                        hired.add(rng.choice(out))
        for n in people:
            if not job[n]:
                d = min(spell[n] // 10, 5)        # spells of 0-9, 10-19, ... 50+ periods
                waiting[d] += 1
                if n in hired:
                    found[d] += 1
                    job[n], spell[n] = True, 0
                else:
                    spell[n] += 1
        if t >= 500 and t % 10 == 0:
            for a, b in ends:
                jobs += job[a] + job[b]
                both += 2 * (job[a] and job[b])
                pairs += 2
    rate = jobs / float(pairs)
    corr = (both / float(pairs) - rate * rate) / (rate - rate * rate)
    return (round(sum(job[n] for n in people) / float(len(people)), 2),
            [round(f / float(w), 3) for f, w in zip(found, waiting)], round(corr, 3))

makeFromGDF("village-19-households.gdf")
labour_market()
labour_market(network=False)
```

```python
remove([e for e in g.edges if not e.kerorice]);
labour_market()
```

**How it works.** `labour_market` returns the share employed at the end,
the chance of finding a job in a period for spells of 0–9, 10–19, … and
50 or more periods, and the correlation between the employment of
linked households (sampled every ten periods). With news arriving at
rate 0.02 and jobs ending at 0.015:

- **Employment.** With the network, 83% of households are employed.
  Without it (`network=False`), news reaching someone already employed
  is wasted, and only 60% are.
- **Duration dependence.** With the network, someone just laid off finds
  a job at 8.5% a period, someone out of work for 50 periods at 3.8%.
  Without it the rate is a flat 2%. Nothing in the model makes a long
  spell itself harmful: those who stay out longest are those whose
  friends are out of work too, or who have few friends.
- **Correlation.** In the full village it is 0.00: with nine relations
  on average, a household has employed friends almost whatever happens
  to any one of them. With only the kerosene-and-rice ties (4.0 for
  each of the 170 households with any), it is 0.04, and employment
  falls to 71%. The model's positive correlation is strongest in sparse
  networks.

**Variations.** Raise `loss` to model a recession: the network then
spreads the shock, because the employed have fewer friends to pass news
to and the unemployed fewer friends with news.

## Finding a path with local knowledge [Intermediate]{.level}

**You want** to know how people find short paths without a map of the
network. Milgram's letters reached strangers in about six steps, passed
by people who knew only their own contacts. Kleinberg (2000) showed that
this works only if long-range ties are spread in a particular way: on a
grid, with the chance of a tie falling as distance to the power r.

::: ingredients
**Ingredients:** `makeKleinbergRandom` · `greedyRoute`
:::

```python
rows = []
for r in [0, 1, 2, 3]:
    makeKleinbergRandom(30, r)
    o = greedyRoute(pairs=200, show=false)
    rows.append((r, round(o["meanSteps"], 1), round(o["meanShortest"], 1)))
rows >> table(columns=["exponent", "greedy steps", "shortest path"])
```

**How it works.** `makeKleinbergRandom(30, r)` builds a 30 × 30 grid
with one long-range tie per node. `greedyRoute` passes 200 messages
between random pairs, each holder handing on to the contact nearest the
target on the grid. With r = 0 (ties of any length equally likely) the
shortest paths are short (4.4 steps) but greedy routing takes 8.9; with
r = 3 the ties are almost all local, and both are long (8.8 and 14.9).
r = 1 does best here (8.5).

Kleinberg's result is asymptotic: as the grid grows, only r = 2 keeps
greedy paths short (growing as the square of log n), and on a grid of
900 nodes the advantage hasn't shown yet. It hasn't on 3,600 either:
`makeKleinbergRandom(60, r)` gives 12.0 steps for r = 1 and 15.9 for
r = 2. The best exponent for a finite grid is below 2 and creeps up to
it only as the grid becomes enormous.

For economics, the point is that information is local: a job seeker,
or a firm looking for a supplier, searches through contacts who know
only roughly where the target is.

# Games on networks

## Effort with complements: the key player [Advanced]{.level}

**You want** to know who works hardest when effort is contagious (a
student studies more when friends do, a criminal is bolder when partners
are). Ballester, Calvó-Armengol and Zenou (2006) showed that in such a
game each player's equilibrium effort is their Katz–Bonacich centrality,
with β the strength of the spillover: x = (I − βA)^−1^ 1. The *key player*,
whose removal lowers total effort most, is not always the one who works
hardest.

::: ingredients
**Ingredients:** a small network · `katzCentrality` · `keyPlayers(goal="intercentrality")`
:::

Two groups of five, joined by a `bridge` tied to two members of each:

```python
g.clear()
for side in "ab":
    for i in range(5):
        addNode("%s%d" % (side, i))
addNode("bridge")
for side in "ab":
    for i in range(5):
        for j in range(i + 1, 5):
            addEdge("%s%d" % (side, i), "%s%d" % (side, j))
for m in [a0, a1, b0, b1]:
    bridge <+> m
kkLayout()
g.nodes.size = 16
g.nodes.labelvisible = true
g.edges.color = "120,120,120,120"
k = katzCentrality(alpha=0.2, beta=1)
round(k.limit, 3)
[(n, n.degree, round(n.katz, 2)) for n in [a0, a2, bridge]] >> table(columns=["node", "degree", "effort"])
```

```python
keyPlayers(1, goal="intercentrality", beta=0.1)
keyPlayers(1, goal="intercentrality", beta=0.2)
katz >> color(lightgray, orange)
bridge.color = red
```

![Two groups joined through a bridge: at high complementarity the bridge is the key player, though others have more ties](img/econ-keyplayer.png)

**How it works.** `katzCentrality(alpha=β, beta=1)` is the equilibrium
effort; the spillover must stay below 1/λ~1~ = 0.227 for it to exist. At
β = 0.2, a0, tied to its four group mates and the bridge, makes 9.17;
the bridge, with four ties, 8.33; a2, with four ties inside a group,
7.78.

`keyPlayers(1, goal="intercentrality")` removes each player in turn and
measures how much total effort falls. With weak spillovers (β = 0.1)
the answer is a0, one of the four best-connected players: total effort
drops 17%. With strong
ones (β = 0.2) it is the bridge, though it neither works hardest nor has
most ties: removing it drops total effort from 91.7 to 50, by 45%,
because the two groups stop feeding each other's effort. Policing a gang,
or targeting a peer programme, should aim at the bridge.

**Variations.** `powerCentrality(beta)` is the same measure scaled
differently; a negative β models substitutes, where a neighbour's effort
discourages yours (next recipe).

## Who free-rides on a public good? [Intermediate]{.level}

**You want** to know who provides a good that neighbours share: a
well, an agricultural experiment, information about a new crop. In
Bramoullé and Kranton's (2007) model, each household needs one unit and
counts its neighbours' effort as its own, so a household whose neighbour
provides has no reason to.

::: ingredients
**Ingredients:** `village-19-households.gdf` · `publicGoodsEquilibrium`
:::

```python
makeFromGDF("village-19-households.gdf")
frLayout()
publicGoodsEquilibrium()
invests >> color({1: orange, 0: lightgray})
g.edges.color = "120,120,120,40"
center(giantComponent())
{"providers' mean degree": round((invests == 1).degree.avg, 1), "others' mean degree": round((invests == 0).degree.avg, 1)} >> table
```

![The specialized equilibrium: orange households provide the good, gray ones take it from a neighbour](img/econ-publicgoods.png)

```python
publicGoodsEquilibrium(order="random", trials=200);
publicGoodsEquilibrium("dynamics", delta=0.5);
round(g.nodes.invests.avg, 2)
```

**How it works.** In a *specialized* equilibrium some households provide
fully and the rest free-ride. The providers must form a maximal
independent set: no two are neighbours (each would free-ride on the
other) and every free-rider has one. `publicGoodsEquilibrium()` builds
one taking the least connected first: 119 of the 204 households provide
(including the four with no relations), 42% free-ride. Providers have 4.3
relations on average, free-riders 15.6. The well connected free-ride,
the opposite of the previous recipe.

There are many equilibria: 200 random orders give 200 different ones,
with total effort from 72 to 118. Taking the least connected first gave
more than any of them. With `delta=0.5` (a neighbour's effort worth half
your own), best responses settle where 125 households put in something,
and average effort is 0.6.

**Variations.** `publicGoodsEquilibrium(order="random", seed=...)` and
`invests >> color` show how differently the same village can organise
itself.

## Peer effects and the reflection problem [Advanced]{.level}

**You want** to know whether households influence each other's outcomes.
Manski (1993) named the *reflection problem*: when everyone in a group
affects everyone else, the group average explains each member's outcome
whether or not anyone influences anyone. Networks help, because friends
of friends who aren't your friends give variation a group lacks
(Bramoullé, Djebbari & Fortin 2009).

::: ingredients
**Ingredients:** `village-19-households.gdf` · `networkRegression` · `numpy`
:::

First, a check with a known answer. The block builds an outcome in which
each household's value is 0.4 times its contacts' average, plus 0.5 per
room, plus noise, and asks `networkRegression` to recover the 0.4:

```python
import numpy as np
makeFromGDF("village-19-households.gdf")
remove([n for n in g.nodes if n not in giantComponent()]);
homes = list(g.nodes)
at = {n: i for i, n in enumerate(homes)}
W = np.zeros((len(homes), len(homes)))
for n in homes:
    for m in n.getNeighbors():
        W[at[n], at[m]] = 1.0 / n.degree
noise = np.random.default_rng(1).normal(0, 1, len(homes))
base = np.array([1.0 + 0.5 * n.rooms for n in homes]) + noise
made = np.linalg.solve(np.eye(len(homes)) - 0.4 * W, base)
addNodeField("outcome", DOUBLE, 0);
for n in homes: n.outcome = float(made[at[n]])
networkRegression(outcome, [rooms]);
```

```python
addNodeField("joined", DOUBLE, 0);
for n in homes: n.joined = 1.0 if n.mf else 0.0
networkRegression(joined, [rooms, beds]);
```

**How it works.** `networkRegression(y, [x])` fits the spatial lag model
y = ρWy + Xb + e by maximum likelihood, W averaging each household's
contacts. On the made-up outcome it finds ρ = 0.24 (standard error 0.10)
and 0.41 per room: the right sign and within two standard errors of the
truth, but well short of it. One village of 200 households pins ρ down
only loosely.

The second block asks a real question: does a household join
microfinance more when its contacts do, given its rooms and beds?
ρ = −0.02 (p = 0.87): no sign of it. Each extra room lowers the chance
of joining by 7.6 points (p = 0.004), as you'd expect of a loan aimed at
poorer households.

**Pitfalls.** A significant ρ in real data is not yet proof of
influence. Friends may be alike to begin with (homophily) or face the
same circumstances (a shared well, a shared employer), and the lag
model can't tell these apart from influence.

# Network formation

## Which networks form? [Intermediate]{.level}

**You want** to know which networks self-interested people form, and
whether those are the best ones. In Jackson and Wolinsky's (1996)
*connections model*, each person gets δ from each contact, δ² from each
contact's contact, δ³ from the next, and so on, and pays c for each of
their own links. A network is *pairwise stable* if no one wants to cut a
link and no two people both want to add one; it is *efficient* if it
gives the largest total payoff.

::: ingredients
**Ingredients:** `pairwiseStability` · `circleLayout`
:::

`start(n, full)` makes n players with no links or all of them;
`pairwiseStability(steps=300)` then lets random players make improving
changes until no one wants to:

```python
def start(n, full):
    g.clear()
    for i in range(n):
        addNode("p%d" % i)
    if full:
        for i in range(n):
            for j in range(i + 1, n):
                addEdge("p%d" % i, "p%d" % j)

rows = []
for cost in [0.1, 0.3, 0.45, 0.6]:
    for full in [False, True]:
        start(6, full)
        r = pairwiseStability(delta=0.5, cost=cost, steps=300, seed=2, show=false)
        rows.append((cost, "complete" if full else "empty", len(g.edges), r.shape, round(r.value, 1), r.efficientShape, round(r.efficient, 1)))
rows >> table(columns=["cost", "start", "links", "stable shape", "value", "efficient shape", "efficient value"])
```

```python
start(6, False)
pairwiseStability(delta=0.5, cost=0.45, steps=300, seed=2)
kkLayout()
g.nodes.size = 30
g.nodes.labelvisible = true
utility >> color(lightgray, red)
```

![A pairwise stable network when links cost 0.45 and value halves with each step: not the star that would be best](img/econ-formation.png)

```python
start(8, True)
pairwiseStability(model="coauthor", cost=0, steps=500, seed=1);
```

**How it works.** With δ = 0.5 and six players:

- **Cheap links** (c = 0.1, below δ − δ² = 0.25): everyone links to
  everyone, and that is also efficient.
- **Middling costs** (0.25 < c < 0.5): the efficient network is a star,
  where everyone is two steps from everyone through the center. The
  star is pairwise stable too (`pairwiseStability` on a star says so),
  but play from empty or complete ends elsewhere: improving moves are
  taken one pair at a time, and none of these paths passes through the
  star. At c = 0.3 players reach a stable
  network of 9 links worth 6.6 against the star's 7; at c = 0.45, 6
  links worth 4.6 against 5.5. The *price of anarchy*, efficient value
  over stable value, is 1.06 and 1.20.
- **Dear links** (c = 0.6, above δ): no one starts a link, since its
  first payoff δ is below its cost, though a star would still be worth 4.

The stable network is the same whether play starts from empty or
complete here, but that isn't guaranteed: `seed` changes the order of
moves and can change the result.

The coauthor model (each paper's value falls with how many other papers
the authors have) shows the gap even more sharply: eight researchers
starting from all pairs working together end stable at 17.1, against
24 for the efficient network of separate pairs (price of anarchy 1.4).
Researchers take on one more coauthor because it pays them, though it
dilutes their existing partners' attention.

**What you get.** `utility` holds each player's payoff; red players
gain most from where they sit.

## Research partnerships among rivals [Advanced]{.level}

**You want** to know which R&D partnerships competing firms form. In
Goyal and Joshi's (2003) model, each partnership lowers both firms'
production costs, and the firms then compete in quantities (Cournot).
A partnership helps its two members, but it also makes them tougher
rivals for everyone else.

::: ingredients
**Ingredients:** `pairwiseStability(model="rnd")`
:::

```python
rows = []
for cost in [0, 1, 2, 3, 6, 7, 8]:
    g.clear()
    for i in range(6):
        addNode("f%d" % i)
    r = pairwiseStability(model="rnd", cost=cost, steps=300, seed=1, show=false)
    rows.append((cost, len(g.edges), r.shape, sorted(g.nodes.degree), round(r.value, 1), r.efficientShape))
rows >> table(columns=["cost", "links", "stable shape", "degrees", "value", "efficient shape"])
```

**How it works.** Six firms start with no partnerships, and pairs form or
drop them while it pays. Each link lowers a firm's marginal cost by 1
and costs each partner `cost`:

- With costs of 0 to 3, every pair partners (15 links), as Goyal and
  Joshi showed for cheap links.
- At 6, a *dominant group* of five firms all partner with each other and
  leave the sixth isolated; at 7 the group is three firms. A firm
  outside faces rivals with lower costs and can't make a link pay.
- At 8 and above, no one partners.

`value` is the six firms' total profit, net of link costs. The firms pay
for partnerships whose gains are mostly competed away: at a cost of 6
they earn 82.8 in total, against 158.7 if none partnered. For profits
alone the best network is empty from a cost of 3 up, so the firms
over-connect. Consumers gain
from the lower prices, but this value leaves them out, so the
"efficient" shape here is the industry's view, not society's.

**Pitfalls.** The efficient network is found by trying every network,
which is only done up to six firms; for more, `efficientShape` is None.

## One-sided links: stars and wheels [Intermediate]{.level}

**You want** to know which networks form when one person can create a
link alone and pays for it, as with following someone or calling them.
In Bala and Goyal's (2000) model, each player gets 1 from every other
player whose information reaches them, and pays `cost` for each link it
forms. With *two-way flow* information passes both ways along a link
whoever paid; with *one-way flow* only to the player who formed it.

::: ingredients
**Ingredients:** `oneSidedLinks` · `circleLayout`
:::

```python
g.clear()
for i in range(7):
    addNode("p%d" % i)
oneSidedLinks(cost=0.5, steps=200, seed=1);
circleLayout()
```

```python
g.clear()
for i in range(7):
    addNode("p%d" % i)
oneSidedLinks("one-way", cost=0.5, steps=500, seed=1);
circleLayout()
g.nodes.size = 30
g.nodes.labelvisible = true
```

![One-way flow: seven players settle in a wheel, each paying for one link](img/econ-wheel.png)

**How it works.** `oneSidedLinks` lets one random player at a time switch
to its best set of links, until no one wants to change (a strict Nash
network). With two-way flow and links costing 0.5, seven players reach
a *center-sponsored star* in one move: one player links to all six
others, pays 3, and gets 6, and no one else needs a link. With one-way
flow they settle, after 28 changes in 82 turns, in a *wheel*: each
player links to one other, in a single cycle, so information goes all
the way round and everyone pays for exactly one link.

Both are the networks Bala and Goyal proved are the only strict Nash
networks for costs between 0 and 1. Both are minimal: removing any one
link disconnects someone. That makes them efficient here but fragile,
which is a recurring theme in network formation.

## Dividing the surplus [Intermediate]{.level}

**You want** to share the value a network creates fairly among its
members. Myerson's (1977) value gives each node its average extra
contribution over all the orders in which the nodes could join, where a
group is only worth what its connected pieces produce. Nodes that hold
the network together get more.

::: ingredients
**Ingredients:** `florentine.gdf` · `myersonValue`
:::

`florentine.gdf` is Padgett and Ansell's (1993) marriage network among
Florentine families, as in the SNA book.

```python
makeFromGDF("florentine.gdf")
myersonValue();
highest(myerson, 6) >> table(degree, myerson, betweenness, columns=["family", "marriages", "Myerson value", "betweenness"], digits={"myerson": 1, "betweenness": 1})
```

**How it works.** With the default value, each connected pair of
families produces 1, so the 15 Florentine families' marriage network
produces 105. Shared equally, each would get 7. The Myerson value gives
the Medici 17.6, a sixth of the total, though they have six of the 40
marriage ends. The Guadagni get 10.8, more than the Strozzi (6.7), who
have as many marriages: the Guadagni's ties connect families that would
otherwise be cut off. The ranking follows betweenness more than degree.
`myersonValue("size")` or a function of the piece's members changes what
a connected group is worth.

The SNA book tells the story of the Medici's position: [*SNA: The Medici: power from position*](GUESS-for-sna.html#the-medici-power-from-position-intermediate).

# Markets, trade and finance

## Trade and alliances [Intermediate]{.level}

**You want** to see the structure of world trade, and whether military
allies also trade. `world-trade-2009.gdf` links countries that traded
at least $10 million in 2009; `alliances-2000.gdf` links allies in 2000
(sources: Correlates of War trade, ATOP alliances, via Jackson & Nei
2015).

::: ingredients
**Ingredients:** `world-trade-2009.gdf` · `alliances-2000.gdf` · `wpagerank` · `louvainClusters`
:::

```python
makeFromGDF("world-trade-2009.gdf")
highest(wpagerank, 6) >> table(country, degree, wpagerank, columns=["state", "country", "partners", "pagerank"], digits={"wpagerank": 3})
```

```python
heaviest = sortBy(trade, descending=true)
share = heaviest[:100].trade.sum / g.edges.trade.sum
[(e.node1, e.node2, round(e.trade / 1000)) for e in heaviest[:5]] >> table(columns=["", "", "trade, $ billion"])
round(share, 2)
```

```python
louvainClusters(weight=weight);
remove(heaviest[150:]);
remove(degree == 0);
louvain_class >> color
trade >> width(0.5, 6)
g.edges.color = "120,120,120,90"
g.nodes.labelvisible = true
kkLayout()
```

![The 150 largest trade flows of 2009, among 53 countries, colored by trade community](img/econ-trade.png)

```python
makeFromGDF("alliances-2000.gdf")
allied = set(frozenset((e.node1.name, e.node2.name)) for e in g.edges)
round(len(traded == true) / float(len(g.edges)), 2)
makeFromGDF("world-trade-2009.gdf")
trading = set(frozenset((e.node1.name, e.node2.name)) for e in g.edges)
n = len(g.nodes)
pairs = [p for p in allied if all(g.getNodeByName(c) for c in p)]
{"allies that trade": round(sum(p in trading for p in pairs) / float(len(pairs)), 2), "density": round(density(), 2)} >> table
```

**How it works.** China trades with 175 of the 193 other states, the
United States with 168; PageRank, which weighs partners by their trade,
puts the United States (0.101) just ahead of China (0.099), then Japan,
France, Italy and the United Kingdom. Trade is very concentrated: the
largest flow, between the United States and China, was $431 billion, and
the 100 largest of the 5,488 pairs carry 54% of all trade. Louvain,
run on the whole network, finds 12 communities. The 53 countries in the
150 largest flows fall into three: the Americas (with Nigeria and
Israel), Europe (with Russia, Turkey and North Africa), and Asia and
the Pacific (with the Gulf states, Angola and South Africa).

The last block checks allies. Of the 2,200 allied pairs of 2000, 84%
traded that year. Nine years later, 61% of them traded at least $10
million, against 29% of all pairs of countries. Jackson and Nei (2015)
argue that the growth of trade helps explain why alliance networks have
been stable, and wars between allies rare, since 1950: a country with
valuable trading partners has more to lose from a war.

**Pitfalls.** Countries trade more with neighbours and with large
economies, and allies tend to be both. The comparison here doesn't
control for distance or size.

## Who cites whom in economics [Intermediate]{.level}

**You want** to see how a discipline is organised, from who cites whom
among 42 economics journals (source: Pieters & Baumgartner 2002, via
Čopič, Jackson & Kirman 2009).

::: ingredients
**Ingredients:** `economics-journals.gdf` · `wpagerank` · `louvainClusters`
:::

```python
makeFromGDF("economics-journals.gdf")
highest(wpagerank, 6) >> table(journal, wpagerank, columns=["journal", "", "pagerank"], digits={"wpagerank": 3})
```

```python
louvainClusters(weight=weight);
[(len(grp), " ".join(sorted(m.name for m in grp))) for grp in groupBy(louvain_class)] >> table(columns=["journals", "members"])
```

**How it works.** PageRank on citations (citer → cited, weighted by
count) ranks Econometrica (`E`, 0.129), the American Economic Review
(0.126) and the Journal of Political Economy (0.112) first, then the
QJE, the Review of Economic Studies and the Journal of Economic Theory:
the journals economists of every field cite.

Louvain finds five communities, with modularity only 0.15 (the `;`
hides that line; `modularity(louvain_class, weight=weight)` gives it
again), since these journals cite each other a lot. Two are clear fields: agricultural and
environmental economics (AJAE, JEEM, LAE), and economic history (EEH,
EHR, JEH). The other three mix general journals with fields:
Econometrica and JET with econometrics, macro, labour and health; the
QJE, RES and JPE with industrial organization, law and urban economics;
and the AER with development, public finance and European journals.
Čopič, Jackson and Kirman used these data to test a likelihood method
for finding communities, which, unlike modularity, says how much more
likely a tie is inside a community than across.

**Variations.** `sbmClusters(4)` fits a stochastic block model instead,
which groups journals by whom they cite, not only by how densely.

## Financial contagion [Advanced]{.level}

**You want** to know how a default in one country spreads through
banks' holdings of each other's debt. In Elliott, Golub and Jackson's
(2014) model, each country's value is its own assets plus its share of
the others'. When a country's value drops below a threshold θ of its
starting value, it fails and loses more (a discontinuous cost), and that
loss passes to its holders. `eurozone-claims-2011.gdf` has the banks'
cross-claims among six countries at the end of 2011 (source: BIS, via
Elliott, Golub & Jackson 2014).

::: ingredients
**Ingredients:** `eurozone-claims-2011.gdf` · `financialContagion`
:::

```python
makeFromGDF("eurozone-claims-2011.gdf")
[(e.node1, e.node2, round(e.claims / 1000)) for e in highest(claims, 5)] >> table(columns=["holder", "issuer", "claims, $ billion"])
hit = {n: n.gdp2011 for n in g.nodes}
financialContagion("egj", value=gdp2008, shock=hit, integration=0.33, threshold=0.935);
circleLayout()
failed_wave >> color(red, yellow)
gdp2011 >> size(20, 60)
claims >> width(0.5, 8)
g.edges.color = "120,120,120,110"
g.nodes.labelvisible = true
```

![Elliott, Golub and Jackson's cascade: Greece fails first, Germany and Italy last](img/econ-eurozone.png)

```python
rows = []
for th in [0.93, 0.935, 0.94, 0.95]:
    for c in [0.2, 0.33, 0.5]:
        r = financialContagion("egj", value=gdp2008, shock=hit, integration=c, threshold=th, show=false)
        rows.append((th, c, sum(len(w) for w in r.failed), len(r.failed)))
rows >> table(columns=["threshold", "integration", "failed", "waves"])
```

```python
addNodeField("gdpm", DOUBLE, 0);
for n in g.nodes: n.gdpm = n.gdp2011 * 1000
dr = [(c, round(financialContagion("debtrank", value=gdpm, shock=[c], show=false).debtRank, 3)) for c in g.nodes]
sorted(dr, key=lambda d: -d[1]) >> table(columns=["shocked", "DebtRank"])
```

```python
en = financialContagion("eisenberg-noe", value=gdpm, shock=[Greece], show=false)
{"Greece paid": round(Greece.paid, 3), "shortfall": en.shortfall} >> table
```

**How it works.** The shock is the fall in each country's GDP from 2008 to
2011 (`hit`). With 33% of each country held by the others (`integration`)
and failure below 93.5% of starting value, Greece fails first, then
Portugal, Spain, France, and finally Germany and Italy together: the
paper's cascade.

The table shows how sharp the edge is. At θ = 0.93 only Greece fails,
whatever the integration. At 0.935, all six fail when integration is
0.33 or 0.5 but only Greece at 0.2. Integration works both ways: it
carries a failure to more countries, but also spreads each loss thin.
The paper shows that cascades are worst at intermediate integration;
here, going from 0.2 to 0.33 turns one failure into six.

The other two models need balance sheets in the same units as the
claims (millions of dollars), so `gdpm` stands in for each country's
capacity to absorb losses. **DebtRank** (Battiston et al. 2012) asks
what share of total value is lost when one country is wiped out: Germany
or Italy 5.1%, Greece only 0.9%, because others hold little Greek debt
compared with their size. **Eisenberg and Noe** (2001) clear the
payments: if Greece's own assets go to zero, it can pay 6.5% of what it
owes, $78 billion goes unpaid, and no other country defaults.

**Pitfalls.** GDP is not bank capital, and the cross-holdings of six
countries leave out the rest of the world. The numbers show how the
models work, not a forecast.

## Where shocks travel in the US economy [Advanced]{.level}

**You want** to know which US industries the rest of the economy depends
on, and where a price shock in one would end up. The input–output table
records what each industry buys from each other; an edge supplier → user
has `flow` (millions of dollars) and `share`, the flow as a share of the
user's output (source: BEA 2023).

::: ingredients
**Ingredients:** `input-output-bea-2023.gdf` · `numpy`
:::

The Leontief inverse L = (I − A)^−1^, with A the matrix of shares (and
each industry's use of its own output on the diagonal), counts direct
and indirect requirements: L[i, j] is how much of i's output goes, along
all supply chains, into a dollar of j's.

```python
import numpy as np
makeFromGDF("input-output-bea-2023.gdf")
inds = list(g.nodes)
at = {n: i for i, n in enumerate(inds)}
A = np.diag([n.selfuse / n.output for n in inds])
for e in g.edges:
    A[at[e.node1], at[e.node2]] = e.share
L = np.linalg.inv(np.eye(len(inds)) - A)
addNodeField("supplies", DOUBLE, 0);
addNodeField("reach", DOUBLE, 0);
for n in inds:
    n.supplies = sum(e.share for e in n.getOutEdges())
    n.reach = float(L[at[n]].sum() - 1)
highest(reach, 6) >> table(industry, supplies, reach, columns=["code", "industry", "direct", "with knock-on"], digits={"supplies": 2, "reach": 2})
```

```python
addNodeField("oil", DOUBLE, 0);
for n in inds: n.oil = float(10 * L[at[n211], at[n]])
highest(oil, 6) >> table(industry, oil, columns=["code", "industry", "price rise %"], digits={"oil": 2})
```

```python
top = set(highest(flow, 120))
remove([e for e in g.edges if e not in top]);
remove(degree == 0);
reach >> size(8, 40)
oil >> color(lightgray, red)
flow >> width(0.5, 6)
g.edges.color = "120,120,120,80"
for n in highest(reach, 8): n.labelvisible = true
n211.labelvisible = n324.labelvisible = true
kkLayout()
```

![The 120 largest US input flows: industries sized by how much the economy leans on them, red by exposure to an oil price shock](img/econ-io.png)

**How it works.** `supplies` is the sum of an industry's shares across its
users, the weighted out-degree that Acemoglu, Carvalho, Ozdaglar and
Tahbaz-Salehi (2012) use to measure how much the economy leans on it;
`reach` adds the indirect requirements from L. Professional and
technical services, real estate and wholesale trade lead both: every
industry buys some of them, and so do their suppliers. A dollar of
output from each of the 71 industries needs, in all, $4.33 of
professional services counting every round of supply, against $2.09
directly. The governments sit at the
other end, at 0: they buy but don't sell to industries.

The second block follows a 10% rise in oil and gas costs through prices,
each industry passing its input costs on (the Leontief price model).
Petroleum and coal products rise 5.5%, air transport 0.75%, utilities
0.47%. Oil and gas itself rises 10.6%, more than the shock, because it
buys from itself and from its own customers.

Acemoglu et al. argued that shocks to industries like these, with many
users, don't average out: with an input–output network this uneven,
industry shocks can add up to economy-wide fluctuations.

**Pitfalls.** The table is in dollars at one year's prices, and flows
under $500 million are left out of the file, so small dependencies are
missing from L.

# Capstone

## Capstone: a network formation lab [Advanced]{.level}

**The problem.** A student of network formation wants to see, for each
model and each setting, which networks players form, whether they
are efficient, and how stable networks depend on where play starts. This
recipe builds a lab:

- a drop-down for the model (connections, coauthor, R&D among rivals)
  and sliders for δ and the link cost;
- buttons to start from no links or all of them, to make one improving
  move, or to play until no one wants to change;
- a line reporting whether the network is stable, its shape, its value,
  the efficient network's and the price of anarchy;
- click a player to see its links and payoff.

```python
lab = State(n=7)

def reset(full=False):
    g.clear()
    for i in range(lab.n):
        addNode("p%d" % i)
    if full:
        for i in range(lab.n):
            for j in range(i + 1, lab.n):
                addEdge("p%d" % i, "p%d" % j)
    circleLayout()
    check()

def rules():
    if model.value == "rnd":
        return dict(model="rnd", cost=cost.value)
    if model.value == "coauthor":
        return dict(model="coauthor", cost=cost.value / 10.0)
    return dict(model="connections", delta=delta.value / 100.0, cost=cost.value / 10.0)

def show(r, moves=""):
    g.nodes.size = 24
    g.nodes.labelvisible = true
    utility >> color(lightgray, red)
    result.text = (f"{model.value}: {len(g.edges)} links, {r.shape}; "
                   + ("stable" if r.stable else "not stable") + f"; value {r.value:.2f}"
                   + (f", efficient {r.efficient:.2f} ({r.efficientShape})" if r.efficient is not None else "")
                   + (f", price of anarchy {r.priceOfAnarchy:.2f}" if r.priceOfAnarchy else "") + moves)

def check():
    show(pairwiseStability(show=false, **rules()))

def play(steps):
    show(pairwiseStability(steps=steps, seed=len(g.edges), show=false, **rules()), f" after up to {steps} moves")

def payoff(n):
    who.text = f"{n.name}: {n.degree} links, payoff {n.utility:.2f}"

model = Dropdown(["connections", "coauthor", "rnd"], value="connections", label="model", onChange=lambda v: check())
delta = Slider(5, 95, 50, label="delta x 100", onChange=lambda v: check())
cost = Slider(0, 10, 3, label="cost x 10 (rnd: cost)", onChange=lambda v: check())
result, who = Label(""), Label("click a player")
ui.dock(Panel("Network formation lab", model, delta, cost,
              Button("Empty", onClick=lambda: reset(False)), Button("Complete", onClick=lambda: reset(True)),
              Button("One move", onClick=lambda: play(1)), Button("Play to stable", onClick=lambda: play(300)),
              result, who, position="bottom"))
graphevents.clickNode = payoff
reset(False)
play(300)
```

![The formation lab: seven players in the connections model, after playing to a stable network](img/app-economics.png)

**How it works.**

- **The rules.** `rules()` turns the controls into `pairwiseStability`
  arguments; the cost slider is in tenths for the connections and
  coauthor models and in whole units for R&D, whose costs are larger.
- **Checking and playing.** Moving a slider only checks the current
  network (`steps` 0): the line says whether it is still stable under
  the new costs. *One move* and *Play to stable* make improving changes;
  `undo()` takes back a move.
- **The players.** Each player is colored by its payoff, `utility`;
  clicking one shows its links and payoff.

With seven players, δ = 0.5 and cost 0.3, play from no links ends at a
stable network of 10 links worth 9.5, against 9.9 for the star (price of
anarchy 1.04). Raise the cost above 0.5 and press *Empty*: the empty
network is stable, while the star would still be worth something.

**Variations.**

- Add a *Star* button that builds the efficient network, then move the
  cost slider to see when it stops being stable.
- Switch to *R&D* and raise the cost to watch a dominant group form.
  With seven firms the efficient network isn't computed (it is only
  tried up to six), so the line leaves it out.
- `exportApp()` shares the lab as a page.
