---
title: "GUESS for Social Network Analysis"
subtitle: "Ego networks, centrality and brokerage, cohesion, roles, homophily and statistical tests, directed and two-mode ties, organization design, with three worked case studies"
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
| `karate.gdf` | Zachary's karate club: 34 members of a university club that split in two after a dispute between the instructor (`m1`) and the club's officer (`m34`). `club` says which side each joined; `factionid` (−2 to 2) and `role` are from Zachary's paper. Edge `weight` is the number of contexts in which two members met. |
| `florentine.gdf` | Marriage ties among 15 leading families of Renaissance Florence (Padgett and Ansell 1993). `wealth` is each family's wealth in thousands of lira (Breiger and Pattison 1986). |
| `sampson.gdf` | Sampson's 18 novices in a monastery: whom each liked most at three times (`like1`–`like3`), `nominations` (how many times, 1–3), and `group` (Loyal, Turks, Outcasts). Directed. |
| `newcomb.gdf` | Newcomb's fraternity (Newcomb 1961; Nordlie 1958): 17 men in a University of Michigan house, fall 1956, who ranked each other every week. One directed edge per ordered pair, with edge fields `rank0` to `rank15` (week 9 missing; 1 is the first choice). |
| `highschool-SIMULATED.gdf` | **Simulated**: 200 students in a made-up school, with `grade` (7–12), `sex` and `race`, from a model with homophily and friends of friends (`make_school.py`). For learning ERGMs, not for findings. |
| `southern-women.gdf` | Davis, Gardner and Gardner's two-mode data: 18 women and the 14 social events (`E1`–`E14`) each attended. `kind` is `woman` or `event`. |
| `adamic-glance.gdf` | Links among 40 influential US political blogs in 2004, with each blog's `leaning`. Directed. |
| `sample.gdf` | GUESS's own example: an organization of 402 employees in departments (`dept`), with communication frequency (`freq`) on the ties. |
| `school-contacts-SIMULATED.gdf` | A **simulated** day of contact in a primary school: 246 pupils in ten classes (`room`) of five grades, and their ten teachers (`role`). Edge `weight` is minutes of contact. |
| `org-training.csv` | A made-up training plan for the sample organization of `makeSample("org")`: who learns which skill, and for how many hours. |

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

**You want** numbers that summarize an ego network, to compare people.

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

## What do each person's contacts look like? [Intermediate]{.level}

**You want** the same ego numbers for everyone at once, and what kind of
people each ego's contacts are: their own side, the other side, a mix.

::: ingredients
**Ingredients:** `karate.gdf` · `egoStats` · `efficiency` · `burt_hierarchy`
:::

```python
makeFromGDF("karate.gdf")
egoStats(club, nodes=[m1, m34, m9, m20])
egoStats(club, write=true)
(ego_ei > 0) >> table(ego_ei)
[(n, round(n.efficiency, 2), round(n.burt_hierarchy, 2)) for n in [m1, m34, m9]] >> table(columns=["member", "efficiency", "burt_hierarchy"])
```

**How it works.** `egoStats()` is UCINET's ego-network table: one row per
ego with the number of alters (`size`), the ties among them, their
`density`, the pairs of alters who are not tied (`broker`, the holes the
ego spans), the share of the network within two steps (`reach2`) and the
new people reached per direct contact (`reach_eff`). Given a field, it adds
the alters' *composition*: a count and share for each value, Blau's
`heterogeneity`, the share like the ego (`same`) and the ego's E-I index,
(alters unlike − alters like) / alters.

The instructor's 16 contacts are all on his side but one (E-I −0.88); the
officer's 17 include three of the instructor's people (−0.65). Only one
member has more contacts across the split than on his own side: `m9`, 3 of
5 (E-I +0.2), which is why community methods tend to put him on the wrong
side. `m20` has three contacts but is within two steps of 91% of the club,
ten new people per contact. `write=true` stores every column as a node
field (`ego_size`, `ego_density`, `ego_ei`, …) to color by or test.

`efficiency` (Burt's effective size / number of contacts) is near 0.9 for
both leaders: almost every contact brings someone new. `burt_hierarchy` is
how much of an ego's constraint comes from a single contact: 0.30 for the
officer against 0.17 for the instructor, so the officer leans more on one
person.

**Variations.** `egoStats(age)` with a numeric field gives the alters'
mean and the mean absolute difference from the ego instead. `mode="out"`
or `"in"` describes whom an ego names or who names them in directed data.
`information` is Stephenson and Zelen's information centrality, which
counts every path, not just the shortest.

## Ego networks from a survey [Intermediate]{.level}

**You have** a survey, not a whole network: each respondent named their
contacts and described them. **You want** each respondent's ego network
drawn, and the same numbers as above for each: its size, its density,
and how mixed the contacts are.

::: ingredients
**Ingredients:** `highschool-SIMULATED.gdf` · `egoSample` · `makeFromEgoData` · `egoStats` (`diversity`)
:::

A survey of this kind is what the General Social Survey's "with whom
did you discuss important matters?" collects. To have one at hand, draw
30 students from the simulated school, as a survey of them would see it:
each one's own fields, their friends' fields and which of the friends
are friends with each other.

```python
makeFromGDF("highschool-SIMULATED.gdf")
e = egoSample(30, seed=1)
makeFromEgoData(e)
frLayout()
role >> color
egoStats(race, nodes=(role == "ego"), write=true);
highest(ego_diversity, 5) >> table(race, ego_size, ego_diversity, ego_same)
```

**How it works.** `makeFromEgoData` (egor's `as_igraph`) replaces the
graph with the 30 ego networks side by side: each ego, a node for each
friend they named (94 in all, three each on average), and the ties among
the friends. A friend named by two egos appears twice, once in each
network, because a survey can't tell that they are the same person.
Every node gets `role` (`"ego"` or `"alter"`) and `ego`, the respondent
it belongs to, so `egoStats(..., nodes=(role == "ego"))` describes the
respondents' networks and nothing else.

Given a field, `egoStats` describes the alters' make-up as well, and
`write=true` keeps each column as a node field with an `ego_` prefix.
`ego_diversity` is Shannon's entropy of the alters' races, −Σ p ln p
over the shares p of each race (egor's `alts_diversity_entropy`): 0
when every friend is of one race, ln 5 ≈ 1.61 at most with five. The
most varied network belongs to `s025`, whose nine friends give 1.06.
Thirteen of the 29 students who named anyone have a diversity of 0.
Diversity measures the mix, not likeness to the ego: `s017`, Hispanic,
named five friends who are all White, and scores 0, the same as a White
student with five White friends. `ego_same`, the share of friends of
the ego's own race, tells those two apart (0 and 1).

**Variations.** For a real survey, `egoData(egos, alters, aaties)` reads
the three tables respondents' answers usually come in: one row per ego,
one per alter with their ego's id, and the ties among alters
([A network model from a survey of individuals (egocentric ERGM)](#a-network-model-from-a-survey-of-individuals-egocentric-ergm-advanced)).
`egoStats(grade, ...)` with a number gives the alters' mean and their
mean distance from the ego instead.

**Pitfalls.** `reach2` and `reach_eff` mean nothing here: each ego
network is its own component, so nobody can reach beyond it. An ego
with no alters gets no diversity at all, not 0. Ego networks describe
what respondents said; the whole school isn't in them, and two egos'
friends can't be linked.

**See also.** [What do each person's contacts look like?](#what-do-each-persons-contacts-look-like-intermediate), which explains the other columns.

# Centrality and power

## Which kind of central? [Basic]{.level}

**You want** to know who is important, and to understand why the measures
disagree.

```python
makeFromGDF("karate.gdf")
highest(betweenness, 5) >> table(degree, betweenness, eigenvector, columns=["member"], digits={"betweenness": 1, "eigenvector": 3})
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
highest(katz, 3) >> table(katz)
```

With α near 0 it ranks almost by degree; as α approaches the limit it
ranks almost like eigenvector centrality.

When what matters is how steadily something passing at random comes
round to a person, rather than shortest paths, use *second-order
centrality* (Kermarrec, Le Merrer, Sericola and Tredan, 2011). It lets a
random walker wander the network, adjusted so that it visits everyone
equally often in the long run, and measures how irregular the gaps
between visits to each person are. Lower is more central:

```python
secondOrderCentrality()
[(n, round(n.second_order, 1), n.degree) for n in sortBy(second_order)[:4]] >> table(columns=["member", "second_order", "degree"])
```

The officer (51.6) and the instructor (55.6) come first, and then member
`m3` (57.5) ahead of `m33` (61.5), although `m3` has 10 ties to `m33`'s 12:
`m3` has friends on both sides, so the walker returns to him from either.
Member `m12`, with a single friend, is last (194.7).

**Pitfalls.** Betweenness and closeness assume things flow along shortest
paths. Gossip, which wanders, is better modeled by `rwbetweenness`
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
betweenness >> size(10, 50)
degree >> color(lightgray, red)
name >> label
[(n, n.degree, round(n.betweenness, 1)) for n in [Medici, Strozzi]] >> table(columns=["family", "degree", "betweenness"])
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

## How sure is the ranking? [Intermediate]{.level}

**You have** a centrality ranking built from data that probably missed a
few ties (a survey someone skipped, a marriage the records lost). **You
want** to know which places in the ranking would survive that.

::: ingredients
**Ingredients:** `florentine.gdf` · `centralityRange` · `betweenness`
:::

```python
makeFromGDF("florentine.gdf")
kkLayout()
centralityRange(betweenness, top=5)
betweenness >> size(10, 50)
betweenness_top >> color(lightgray, red)
name >> label
```

![Florentine marriages, sized by betweenness and colored by how often each family stays in the top five](img/sna-centrality-range.png)

**How it works.** `centralityRange` recomputes betweenness 50 times, each
time on a copy of the network with a random 10% of the ties removed: here
2 of the 20 marriages. For each family it keeps the range its score falls
in (the 5th to the 95th percentile, in `betweenness_low` and
`betweenness_high`) and the share of trials in which it is in the top
five (`betweenness_top`, the color).

The Medici are in the top five in every trial; their betweenness (47.5
with every tie) stays above 23.5 in 95% of them. The Guadagni (88%) and
the Albizzi (86%) are fairly safe too. The Salviati are fourth on the full
data, with 13, yet make the top five in only 48% of trials, less often
than the fifth-placed Ridolfi (54%). Their range runs from 0 to 13, and
the reason is plain from the picture: all of their betweenness comes from
the Pazzi, whose one marriage is to the Salviati, and who reach everyone
else through the Salviati and then the Medici. Lose either of the
Salviati's two ties and their score drops to 0. Note too that the
Ridolfi's range reaches 23.67, above their full score of 10.33: removing a
tie pushes paths onto other routes, so it raises some scores as it lowers
others.

**Variations.** `drop=` sets how much is missing. With `drop=0.2` the
Medici are still in the top five every time, but the Albizzi fall to 64%
and the Salviati to 30%. Any computed node measure works in place of
betweenness:

```python
centralityRange(betweenness, top=5, drop=0.2)
centralityRange(closeness, top=5)
```

Closeness is steadier here: the Medici are in its top five 98% of the
time and the Ridolfi 94%.

**Pitfalls.** Dropping ties models ties that were missed, not ties that
were reported but aren't real. The shares come from random trials, so
they move by a few points from run to run: with `trials=200` the Guadagni
are at 94% rather than 88%. Use more trials before reporting a share.

**See also.** [Which kind of central?](#which-kind-of-central-basic) and [How you sample changes what you see](#how-you-sample-changes-what-you-see-intermediate).

## What do all centrality indices agree on? [Intermediate]{.level}

**You have** a network and several centrality indices that rank its nodes
differently. **You want** the part of the ranking that holds whichever
index you choose.

::: ingredients
**Ingredients:** `florentine.gdf` · `dominance` · `rankIntervals` · `flowBetweenness` · `loadCentrality` · `gilSchmidt`
:::

```python
makeFromGDF("florentine.gdf")
dominance()
rankIntervals();
lowest(rank_expected, 15) >> table(rank_best, rank_worst, rank_expected, dominates, dominated_by, columns=["family", "best", "worst", "expected", "dominates", "dominated by"])
dominates >> color(lightgray, red)
```

Then three more indices from sna, one line each: flow betweenness (how
much of the most that could flow between two families is lost without
this one), load (a unit sent between every pair, split evenly at each
step) and Gil and Schmidt's power (the mean of 1 / distance to the
others):

```python
flowBetweenness();
loadCentrality();
gilSchmidt();
highest(flowbet, 6) >> table(rank_best, rank_worst, flowbet, load, gilschmidt, columns=["family", "best", "worst", "flow betweenness", "load", "Gil-Schmidt"], digits={"load": 1, "gilschmidt": 2})
```

**How it works.** A family dominates another when it is also married into
every family the other is married into (apart from the two of them). Any
sensible centrality index (degree, closeness, betweenness, eigenvector) then
scores the first at least as high as the second (Schoch and Brandes 2016).
`dominance()` finds every such pair. `rankIntervals()` turns them into the
best and worst rank each family can get under some index that respects
them, and the average rank over all rankings that respect them. With 15
families the average is counted exactly.

Very little of the ranking is fixed: only 16 of the 105 pairs (15%) are
ordered. Ten families, the Medici among them, are dominated by nobody, so
each could come first under some index. The Medici and Albizzi dominate
three families each, and the Medici have the best average rank (4.91), but
the Albizzi (5.28) and Strozzi (5.33) are close behind. The firm
conclusions are at the bottom: the Acciaiuoli, married only to the Medici,
are dominated by six families and can do no better than 7th, and the
Lamberteschi, Ginori, Pazzi and Peruzzi can never be first. "The Medici
are central by any measure" says more than the structure alone guarantees.

The three sna indices respect the intervals. All three put the Medici
first and the Guadagni second, and every family's place under each falls
inside its interval. Below that they part: the Castellani are third by
flow betweenness (22) but tenth by load (39.0), and Gil and Schmidt's
index puts the Ridolfi third (0.57). The Acciaiuoli, Pazzi, Ginori and
Lamberteschi, each married into one family only, carry no flow at all.

**Variations.** On `karate.gdf`, 107 of 561 pairs (19%) are ordered. m1
dominates 9 members and m33 dominates 8. The average ranks put m1 (4.64),
m14 (7.02) and m34 (7.17) on top, but their intervals run from 1 to 25 and
from 1 to 27. Nodes with identical neighbourhoods stay side by side and
share the middle of their places. Above 16 nodes the averages are
sampled, so they move by a few tenths with `seed=`; raise `samples=` to
steady them. For a directed network, `prestige()` ranks by being chosen (in-degree, or `measure="domain"`, `"eigenvector"` and
others); on an undirected one like this it is the degree.

**Pitfalls.** Undirected networks only. Inclusion is strict: one extra tie
breaks it, so sparse real networks are usually far from fully ordered.
When the share is low, compare indices instead, as in
[Which kind of central?](#which-kind-of-central-basic).

**See also.** [How sure is the ranking?](#how-sure-is-the-ranking-intermediate)
(rankings under missing data).

## How centralized is the network? [Intermediate]{.level}

**You want** one number for how much a network revolves around a few
people, and measures of centrality that fit particular ideas of power:
local reach, local brokerage, the power of a group.

::: ingredients
**Ingredients:** `karate.gdf` · `centralization` · `reachCentrality` · `kBetweenness` · `groupCentrality` · `powerCentrality`
:::

```python
makeFromGDF("karate.gdf")
centralization(degree), centralization(betweenness), centralization(closeness)
reachCentrality(2)
highest(reach, 3) >> table(reach, columns=["member"], digits=2)
kBetweenness(2)
highest(kbetweenness, 4) >> table(kbetweenness, betweenness, columns=["member"], digits=0)
groupCentrality([m1, m34])
```

**How it works.** Freeman's *centralization* compares the most central
member with everyone else and scales the result so that a star scores 1
and a network where everyone is equally central scores 0. The club's
degree and betweenness centralization are both about 0.4: two leaders
stand out, but this is far from one hub.

`reachCentrality(2)` is the share of the others a member reaches within
two steps, for things that spread only a short way. The top is not a
leader but `m32` (97%), then `m3` and `m9` (91%): ordinary members with
friends on both sides. `kBetweenness(2)` counts only shortest paths of up
to two steps, the brokerage that happens between friends of friends. On
those, the officer (86) brokers as much as the instructor (85), although
the instructor's full betweenness is much larger (231 against 161): the
difference comes from long chains, which rarely carry anything.
`groupCentrality` treats a set as one actor (Everett and Borgatti): 29 of
the 32 other members are tied to one of the two leaders (degree 0.91), and
they sit on 68% of the shortest paths between the others.

**Variations.** Bonacich's *power centrality* has a parameter β. With β > 0,
being tied to well-connected people makes you central. With β < 0, being
tied to people who have *no other options* gives you power, as in exchange
networks, where a partner with alternatives can bargain. A line of five
shows the difference:

```python
newGraph("exchange")
for who in ["A", "B", "C", "D", "E"]:
    addNode(who)
for u, v in [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")]:
    addEdge(u, v)
powerCentrality(0.3).limit                # |beta| must stay below this, 0.58
g.nodes >> table(power, columns=["node"], digits=2)
powerCentrality(-0.3)
g.nodes >> table(power, columns=["node"], digits=2)
```

With β = 0.3 the middle, C, is the most central (1.26). With β = −0.3, B
and D lead (1.34 against 0.97 for C): each has a partner at the end of the
line who can deal with no one else, as exchange experiments find.
`kCloseness(2)` is closeness counting only the people within two steps.

**Pitfalls.** Centralization of a field other than degree, betweenness,
closeness or eigenvector has no known maximum, so it is scaled by the
observed range (it says so): compare such values only within one network.

## What if these people leave? [Intermediate]{.level}

**You want** to know what the network loses if particular people go,
compared with losing the same number of people at random.

```python
makeFromGDF("sample.gdf")
immediateImpact(highest(betweenness, 3))
immediateImpact(3, trials=20)
```

**How it works.** `immediateImpact(nodes)` (as in ORA) removes the people
from a copy, never from your graph, and tables the whole-network measures
before and after: density, components, the share in the largest piece,
average distance, diameter, clustering and centralization. Removing the
three people with the highest betweenness splits the organization from 28
pieces into 43, and the largest piece falls from 92% to 76% of the
employees. Those who stay connected are further apart (6.0 steps on average
to 6.7). Three people picked at random, averaged over 20 tries, change
almost nothing: the largest piece keeps 91% (sd 1%). The difference is the
cost of losing those particular people.

**Variations.** `perNode=true` stores each person's change in degree and
betweenness, to see who would take over the brokering. `keyPlayers` finds
the set whose removal fragments the network most.

To ask how many people it would take to break the organization up, rank
them by *collective influence* (Morone and Makse, 2015). A person scores
high when they have many ties and so do the people two steps away, so a
moderately connected person next to several busy ones can outrank a hub:

```python
collectiveInfluence()
highest(ci, 3) >> table(degree)
dismantle("ci")
dismantle("betweenness")
```

The top scorer, `v271`, has 13 ties, fewer than the three people with the
most (19, 18 and 17). `dismantle` removes people one at a time, from a
copy, until no piece holds more than 10% of the employees. Going by
collective influence, recomputed after each removal, it takes 36 people;
going by betweenness, 52, and by degree (`dismantle("degree")`), 50. Use
it when the question is how fast the whole network falls apart; for the
loss of particular people, `immediateImpact` above is the direct answer.

## Heavy tails, and do two groups differ? [Intermediate]{.level}

**You want** to know whether a few people have far more contacts than the
rest (a "scale-free" network), and whether two groups' numbers of contacts
are distributed alike.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `fitDistribution` · `ksTest`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
fitDistribution(degree) >> table
ksTest(degree, grade == 4, nodes=grade == 1)
```

**How it works.** `fitDistribution` fits a power law, a lognormal and an
exponential to the tail (the 71 people with at least 21 contacts, where
the power-law fit starts) and compares each pair by Vuong's
likelihood-ratio test (Clauset, Shalizi and Newman). A negative R favors
the second of the pair. Here the power law loses to the exponential
(p = 0.085) and can't be told from the lognormal: the school has no hubs,
as you'd expect when contact is limited by the hours in a day. "Neither"
means the data can't decide, which is common with a tail of a few dozen
values.

`ksTest` is the two-sample Kolmogorov–Smirnov test: D is the largest gap
between the two cumulative distributions. Grade 4's contacts differ from
grade 1's (D = 0.29, p = 0.02): the older pupils have more.

**Variations.** The second argument can be the name of another graph in
the session (the same field there) or a plain list of numbers, to compare
a network with a model of it. `fitPowerLaw(degree)` gives the exponent and
its standard error.

# Brokerage and structural holes

## Find the brokers between groups [Intermediate]{.level}

**You have** an organization with formal departments. **You want** the people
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
{"ties across departments": len(crossing), "brokers": len(brokers)} >> table
```

**How it works.** A *structural hole* is a gap between two groups with no
direct ties. People who span it see information from both sides early and
can broker between them. This recipe stores, for each person, how many
departments their contacts belong to (`ndepts`). Among those spanning three
or more, the least constrained are the strongest brokers. `cutNodes()` gives
the extreme case: people whose departure would disconnect part of the
organization.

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

![Constraint against betweenness, colored by how many departments each person's contacts span](img/app-sna-brokers-chart.png)

**How it works.** Brokers sit in the top-left corner: their contacts don't
know each other (low constraint), and many shortest paths run through them
(high betweenness). v30 has the highest betweenness, and v73 the lowest
constraint (0.064, with 19 contacts). The colors show `ndepts`: the 25
people whose contacts span three or more departments average a betweenness
of 6720, against 482 for everyone else. Drag a box over the corner. The
people inside light up in the graph while you drag, and are selected when
you let go, so `sel.color = orange` marks them. Pointing at a single dot
shows who it is.

**Pitfalls.** 23 people have no constraint (no contacts, or only one), so
they're missing from the chart. A corner is a judgment call: the brush
shows exactly which people your judgment includes.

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
brokerage_liaison >> color(white, red)
```

**How it works.** Every time someone is the middle of a path a – b – c whose
ends aren't tied, b brokers. Gould and Fernandez name the role by the three
people's groups. A *coordinator* brokers inside their own group. An
*itinerant* (consultant) belongs to another group than the two people it
connects. A *representative* carries their group's contact out, and a
*gatekeeper* lets an outsider in (in an undirected network, the two come
in pairs). A *liaison* connects two groups it doesn't belong to.
`brokerage(dept)` counts the five roles for every person in fields
`brokerage_coordinator`, … and the total in `brokerage_total`. Here v73 brokers
most (334 paths), in every role; v39 is a pure coordinator, all 134 of
their paths inside their own department. Across the organization there are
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

## Strong ties and bridges [Intermediate]{.level}

**You want** the weak ties that carry news between circles (Granovetter),
and the people whose ties hold groups together or join them.

::: ingredients
**Ingredients:** `karate.gdf` · `localBridges` · `modularityVitality` · `boundarySpanners` · `simmelianTies`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
lb = localBridges(3)
lb.color = red
lb >> table(bridge_span)
modularityVitality(club).modularity
lowest(vitality, 3) >> table(vitality)
highest(vitality, 3) >> table(vitality)
```

**How it works.** A *local bridge* is a tie whose two ends have no other
path between them shorter than k steps: without it, news between them
would go the long way round. Every tie gets that other path's length in
`bridge_span` (−1 when there is none). The club has 11 local bridges of
span 3 or more. One, `m1`–`m12`, is a true bridge: `m12`'s only friend is
the instructor. Seven of the other ten cross the line along which the club
split.

`modularityVitality(club)` (as in ORA) is how much each member adds to the
modularity of the two sides: modularity with them minus modularity
without them. Positive values are *hubs*, who hold their side together:
the two leaders and `m24`. Negative values are *bridges*, whose ties
blur the split: `m3`, `m9` and `m31`.

**Variations.** `boundarySpanners(group)` finds the people who are their
group's *only* tie to some other group, so the two lose touch without
them:

```python
makeFromGDF("sample.gdf")
len(boundarySpanners(dept))               # 35 people
highest(spanner, 3) >> table(dept, spanner)
```

`v30` alone connects dept8 to five other departments.

With directed ties, `simmelianTies()` marks the strongest ties (Krackhardt):
returned both ways and inside a triangle of returned ties. Among the 40
political blogs (`adamic-glance.gdf`), 426 of the 706 links are
Simmelian. In an undirected network every tie in a triangle qualifies, so
use it on directed data. `superFriends(5, weight=freq)` counts each
person's partners with at least 5 messages each way.


## Keep only the ties that matter (backbones) [Intermediate]{.level}

**You have** a dense weighted network: here, which characters of *Les
Misérables* share scenes, and how often. **You want** a sparser version
that keeps its structure.

::: ingredients
**Ingredients:** `lesmis.gdf` · `bestBackbone`
:::

```python
makeFromGDF("lesmis.gdf")
bestBackbone()
frLayout()
```

**How it works.** `bestBackbone()` extracts eight backbones. Some keep the
top 20% of ties by their own score:

- the disparity filter;
- the noise-corrected filter;
- LANS, which tests each tie against its ends' other ties;
- the heaviest ties;
- each tie's rank among its ends' ties.

Others take whatever size their rule gives:

- quadrilateral embeddedness;
- a maximum spanning tree;
- Pathfinder.

Each backbone is scored on how small it is, and on how much it keeps: the
weight, the characters, the main component, the order of who is most
connected, and the communities.

Pathfinder wins (0.84). It keeps 46% of the ties and 58% of the weight,
leaves no character cut off, and keeps the communities close (NMI 0.86).
The 20% backbones are smaller but cut off half the cast.

**What you get.** The winner's ties are highlighted over the faded network,
and stored in the edge field `backbone`; `showAll()` ends the highlight.
Each method's backbone is kept as `backbone_<method>`. Click a method's
name to highlight it.

**Variations.** `bestBackbone(keep=0.1)` sets the size of the ranked
backbones. `weights={"edges": 3}` cares most about size.

## Cores, cliques and cohesive blocks [Intermediate]{.level}

**You want** the tight-knit groups inside a network.

```python
makeFromGDF("karate.gdf")
frLayout()
coreness >> color(lightgray, red)
largestCliques() >> table
cohesiveBlocks() >> table
```

**How it works.** A *clique* is a group where everyone is tied to everyone:
the strictest definition, and brittle (one missing tie breaks it). A
*k-core* relaxes it: everyone has at least *k* ties inside the group.
`coreness` gives each member's deepest core, so coloring by it shows the
club's dense center. *Cohesive blocks* (Moody and White) are nested groups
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

`largestCliques()` gives only the biggest cliques. `cliqueCensus()` counts
every clique by size: the club has 45 triangles, 11 cliques of four and 2 of
five. `perNode=true` also stores each member's counts in `cliques3`,
`cliques4` and so on, so you can size members by them:

```python
cliqueCensus(perNode=true)
cliques4 >> size
```

The karate ties have weights, from 1 to 7: Zachary's count of how many
settings each pair met in. A k-core ignores them. `generalizedCore`
(Batagelj and Zaversnik) builds the cores from the total weight of each
member's ties inside the core instead of their number:

```python
generalizedCore(method="sum")
gcore >> color(lightgray, red)
```

The 4-core mixes ten members from both sides of the club. The weighted
cores pull them apart: the top core (13) is the instructor's circle, 1, 2,
3, 4, 8 and 14, and the next (12) is the officer's, 9, 24, 26, 32, 33 and
34. Use it when a few strong ties should count for more than many weak
ones; `method="max"` uses each member's strongest tie inside, and
`mode="in"` or `"out"` counts one direction in a directed network.

A k-core asks that each member have enough ties; a *k-brace* asks it of
each tie. `kBrace(k)` drops every tie whose two ends have fewer than k
friends in common, and repeats until no more go:

```python
kBrace(2).color = red
kBrace(3)
```

Of the 78 ties, 25 survive at k = 2, among 12 members around both
leaders; at k = 3 only the 14 ties inside the instructor's circle are
left. Pick it when the question is about ties (which friendships sit
inside a tight group, and which merely touch it) rather than members.

`edgeStrength` (Auber, Chiricota, Jourdan and Melançon) scores each tie by
the triangles and squares that pass through it, relative to how many
could. `strengthClusters` then cuts every tie weaker than a threshold and
takes the pieces that are left, choosing the threshold with the highest
modularity:

```python
edgeStrength() >> width(1, 6)
strengthClusters()
```

The tie from the instructor to member 12, his only friend, scores 0; ties
inside the instructor's circle score above 2. Cutting at 1.33 leaves the
officer's group (9, 24, 27, 30, 31, 33, 34), the instructor's circle, the
satellite 5, 6, 7 and 11, the pair 25 and 26, and 15 members on their
own. Use it to find dense kernels without fixing their number in
advance, not to place everyone: the members on the edge end up alone.

**See also.** [*Kitchen: Cores and cliques*](GUESS-for-core.html#cores-and-cliques-intermediate), [Core and periphery](#core-and-periphery-intermediate) and [The core of a two-mode network](#the-core-of-a-two-mode-network-intermediate).

## Groups looser than cliques [Intermediate]{.level}

**You want** cohesive groups that survive a missing tie or two: the
classic relaxations of the clique that UCINET offers.

::: ingredients
**Ingredients:** `karate.gdf` · `nCliques` · `nClans` · `kPlexes` · `lambdaSets`
:::

```python
makeFromGDF("karate.gdf")
{"2-cliques": len(nCliques(2, smallest=5)), "2-clans": len(nClans(2, smallest=5))} >> table
[sorted(int(n.label) for n in c) for c in kPlexes(2, smallest=5)]
{"lambda 3 set sizes": [len(s) for s in lambdaSets(3)], "lambda 4 set sizes": [len(s) for s in lambdaSets(4)]} >> table
```

**How it works.** Each relaxes a different part of "everyone tied to
everyone":

- An *n-clique* (Alba) is a largest group whose members are all within n
  steps of each other. The club has 12 2-cliques of five or more, the
  largest of 18.
- An *n-clan* (Mokken) is an n-clique that stays that close using only
  paths inside the group. Eight of the 12 pass; the other four were close
  only through outsiders.
- A *k-plex* (Seidman and Foster) is a group in which everyone is tied to
  all but at most k − 1 of the others. The 2-plexes of five or more are
  the instructor's inner circle (1, 2, 3, 4, 8, 14) and his satellite group
  (1, 5, 6, 7, 11), the same satellite a blockmodel finds in [Find
  structurally equivalent members](#find-structurally-equivalent-members-advanced).
- A *lambda set* (Borgatti, Everett and Shirey) is a group that no cut of
  fewer than k ties can separate, even if its members are not tied to each
  other. At level 3, 22 members hang together; at level 4, a core of 16
  that includes both leaders. Each member's set is in `lambda_class`.

**Pitfalls.** n-cliques and k-plexes overlap heavily, and their number
grows fast with network size: use `smallest=` to keep the large ones, and
read them as a map of overlapping circles, not a partition.

## A network in a few shapes [Intermediate]{.level}

**You have** a network too big to read edge by edge. **You want** a short
description of it: the handful of groups and patterns that account for
most of its links.

::: ingredients
**Ingredients:** `lesmis.gdf` · `structures` · `supergraph` · `collapseBy`
:::

```python
makeFromGDF("lesmis.gdf")
shapes = structures(panel=true)
structure >> color
```

![The five cliques of Les Misérables, and the gallery of shapes](img/sna-shapes.png)

**How it works.** `structures()` (VoG, Koutra et al. 2014) describes the
network as a list of familiar shapes: cliques and near cliques, stars,
chains, and bipartite cores. It keeps a shape only if naming it (its type
and its members) plus listing the links it gets wrong takes fewer bits
than leaving its links as unexplained noise. In *Les Misérables* it keeps
five cliques: the friends at the barricade (13), Tholomyès and the four
couples with Fantine (8), Thénardier's gang with Éponine and Javert (9),
the Champmathieu trial (6), and the Gillenormands with Marius and Cosette
(5). Together they hold 61% of the 254 links and make the description 21%
shorter. Each character's first shape is in `structure` (−1 for none),
and the gallery draws each shape; click a tile to select its members.

**Variations.** A supergraph is another kind of summary. It groups nodes
into supernodes, links supernodes with superedges (every pair across them
is linked), and lists the corrections that rebuild the network exactly:

```python
makeFromGDF("lesmis.gdf")
s = supergraph()
collapseBy(supernode, smallest=2)
```

It takes 101 items for the 254 links (60% smaller). Its supernodes are not
only cliques: one holds seven characters who appear with Bishop Myriel and
no one else, plus his sister and his housekeeper (who also meet Valjean),
corrected by a few additions and removals. `lossless=false`
drops the corrections and counts the pairs the summary then gets wrong.

**Pitfalls.** Small or dense networks often have no shape worth naming:
on the karate club `structures()` finds none, because in so small a
network naming a shape's members costs more bits than its links save. That is an answer,
not a failure.

**See also.** [Cores, cliques and cohesive blocks](#cores-cliques-and-cohesive-blocks-intermediate) and [*Biology: Is the network just its complexes?*](GUESS-for-biology.html#is-the-network-just-its-complexes-intermediate).

## Core and periphery [Intermediate]{.level}

**You want** to know whether a network is organized around a dense core
that everyone else hangs off, rather than around separate groups.

```python
makeFromGDF("karate.gdf")
frLayout()
corePeriphery().fit                       # 0.43; .size is 5
core >> color
degree >> size(10, 40)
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

The ideal pattern above asks for ties between every core member and
every peripheral one. A looser pattern asks only that the core be
complete and the periphery empty, and doesn't care about the pairs
between them. That is the model in R's netUtils, and `method=` picks
it:

```python
rows = []
for m in ["flip", "degree", "eigenvector", "search"]:
    cp = corePeriphery(name="core_" + m, method=m)
    rows.append([m, cp.size, round(cp.fit, 2), " ".join(sorted((n.name for n in (cp == 1)), key=lambda s: int(s[1:])))])
rows >> table(columns=["method", "size", "fit", "core"])
```

`"degree"` and `"eigenvector"` sort the members by that centrality and
try every cut of the list, keeping the best (netUtils' `rk1_dc` and
`rk1_ec`); `"search"` starts from the better of the two and moves single
members while the fit improves. Since the looser pattern doesn't
penalize a core member for lacking ties into the periphery, its core is
larger: nine or ten members, the original five plus `m4`, `m9`, `m14`
and `m32` (and `m24` by degree). Their fits, 0.54, can't be set against
the first model's 0.43, because each measures closeness to a different
ideal. The two cores agree on who is surely in.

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
(cpm_count > 1) >> table(cpm_classes)
```

**How it works.** Clique percolation (Palla et al., 2005) chains triangles
that share an edge into one community. Community detection usually gives
each person one group; here a person can sit in several. The club splits
into a large core of 25 and two small groups, one on each side of the
split. Two people are in two communities at once: the instructor (`m1`),
who also anchors a small circle of his own students, and `m32`, a member
of the officer's side who also belongs to a three-person cluster.
`showOverlaps` colors each community, draws the members of several as
pies, one slice per group, and with `hulls=true` shades each group.

**Variations.** `cliquePercolationClusters(4)` asks for groups built from
4-cliques: smaller, tighter groups. `linkCommunities()` clusters ties
rather than people (Ahn et al., 2010), which suits people who belong to
many contexts, such as family, work and sport. Each tie gets one context
(`link_class`) and each person all of theirs (`link_classes`).
`slpaClusters()` lets labels spread while each person remembers every label
they hear, so people between groups keep several (`slpa_classes`).
`compareClusters(cpm_classes, slpa_classes, method="onmi")` says how far
two overlapping answers agree.

Clique percolation lumps 25 members into one core. Ego-splitting (Epasto,
Lattanzi and Paes Leme, 2017) asks each person instead which of their
friends know each other, splits the person into one copy per circle, and
clusters the copies:

```python
egoSplitClusters(smallest=3, weight=weight)
showOverlaps(ego_classes, hulls=true)
```

It finds the two sides of the club (15 and 10 members), the instructor's
small circle (`m5`, `m6`, `m7`, `m11`, `m17`) and the trio `m25`, `m26`,
`m32`. The instructor and `m32` are again the members of two groups. Use
it when you want the main groups *and* the overlaps; without `smallest=3`
it also keeps eleven groups of two. `bigclamClusters()` (Yang and Leskovec,
2013) instead fits a model in which two people are likelier to be tied the
more groups they share, and gives everyone a strength in every group
(`bigclam0`, `bigclam1`, …). It suits large networks with dense, overlapping
cores; on the club it is strict, leaving 16 members in no group.

**Pitfalls.** People in no community (`cpm_count == 0`) are not isolates:
they have ties, just none that close a triangle.

**See also.** [Grow a group around one person](#grow-a-group-around-one-person-intermediate), [Groups made of ties and traits](#groups-made-of-ties-and-traits-advanced) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

## Groups made of ties and traits [Advanced]{.level}

**You have** a network whose members have attributes: office, job,
seniority. **You want** overlapping groups that use both, and a
description of each group by the attributes its members share.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `cesnaClusters` · `showOverlaps`
:::

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "friends", "friends")
frLayout()
cesnaClusters([office, practice, status])
showOverlaps(cesna_classes)
```

![Friendship groups among the law firm's attorneys, found from ties and traits together](img/sna-cesna.png)

**How it works.** Lazega's law firm has 71 attorneys in three offices,
partners and associates, in litigation or corporate law; 69 of them have
at least one friendship tie in the firm. CESNA (Yang, McAuley and Leskovec, 2013)
gives every attorney a strength of membership in every group, and asks the
groups to explain two things at once: who is friends with whom, and who
has which attribute. Attorneys who share attributes are pulled together
even where their ties alone are thin, and each group is labeled with the
attributes it raises most. It picks the number of groups, here 7, by
hiding some ties and keeping the number that predicts them best.

The groups follow the firm's formal lines. The largest is 16 partners,
15 of them in Boston, from both practices. Next are 14 litigators, partners
and associates together, and 10 associates. One group is all 10 of its
members in the Hartford office. Fifteen attorneys belong to two groups or
more (drawn as pies), and 18 to none. `cesna_classes` lists each
attorney's groups and `cesna0`, `cesna1`, … the strengths.

**Variations.** `alpha=` (0 to 1, default 0.5) sets how much the
attributes count against the ties. Text fields become one yes-or-no trait
per value (`office=Boston`); numbers become "above the median".

When ties have a direction, a group can be of two kinds: people who talk
among themselves, or people who ask and others who answer. CoDA (Yang,
McAuley and Leskovec, 2014) gives each person a strength for sending and
one for receiving in every group, so it finds both. On the advice ties:

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "advice", "advice")
codaClusters()
```

It finds five groups and labels four of them *cohesive*: the same people
ask and are asked. In the three made up mostly of partners, 12 associates
ask for advice and none is asked. The fifth is *2-mode*: 7 associates ask
14 others, 12 of them associates, so the askers and the asked are
different people. `coda_out0` and `coda_in0` hold the strengths. Use it
instead of an undirected method when who-asks-whom matters, as in advice,
citation or trade.

**Pitfalls.** The attributes shape the groups, so finding that the groups
match the offices is partly built in. To ask whether friendship *follows*
office, use a method that ignores attributes and compare its answer with
`office` (`compareClusters`), or test it as in [Is this pattern more than chance?](#is-this-pattern-more-than-chance-intermediate).

**See also.** [Members of several groups at once](#members-of-several-groups-at-once-intermediate) and [Do like link to like?](#do-like-link-to-like-basic).

## Bridges with few ties [Intermediate]{.level}

**You want** the people who connect parts of a network without being
busy hubs themselves.

::: ingredients
**Ingredients:** `karate.gdf` · `bridging` · `betweenness`
:::

```python
makeFromGDF("karate.gdf")
highest(bridging, 3) >> table(bridging, degree, columns=["member"], digits={"bridging": 1})
highest(betweenness, 3) >> table(betweenness, degree, columns=["member"], digits={"betweenness": 1})
bridging >> color(lightgray, red)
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
club >> color
group = localCommunity(m34)
(local == true).size = 16
```

**How it works.** `localCommunity` starts a random walk at the seed that
keeps jumping back to it (personalized PageRank), ranks everyone by how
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
since only the neighborhood of the seed is visited.

Are there good groups at all, and of what size? `ncpPlot()` runs the same
sweep from 50 random seeds and charts, for every group size, the lowest
conductance found (the *network community profile*, Leskovec et al.):

```python
ncpPlot();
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
open_triads >> size
triangles >> color(white, red)
name >> label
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

People also meet through what they have in common, not only through
friends. `predictLinks(fields=[club])` counts a shared value as a shared
item, as in Adamic and Adar's original *Friends and Neighbors* (2003). A
value shared by few people counts more, just like a friend with few
friends, so a pair from the same small club can be suggested even with no
friend in common. `evaluateLinks("all", fields=[club])` checks whether the
attribute helps.

Which way of ranking introductions should you trust? `bestLinks()` hides
10% of the ties three times and checks how well each scorer finds them
again:

- Resource allocation finds hidden ties best: a hidden tie outscores a
  pair that never existed 69% of the time.
- Jaccard is close to chance (57%).

It then lists the winner's top 20 pairs.

## Communities and the split they predict [Basic]{.level}

```python
makeFromGDF("karate.gdf")
frLayout()
louvainClusters(weight=weight)
louvain_class >> color
club >> shape
compareClusters(louvain_class, club)
```

**How it works.** Community detection finds groups denser inside than
between. Here, color is the found community and shape is the side each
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

Groups often sit inside larger groups: classes inside grades, teams
inside departments. Louvain builds its answer by merging small groups
into larger ones, and `louvainLevels` keeps every stage instead of only
the last:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
louvainLevels(resolution=0.2, weight=weight)
compareClusters(louvain_level1, grade)
compareClusters(louvain_level2, room)
```

At a low resolution, which favors fewer, larger groups, the coarse level
has 5 communities, exactly the five grades (NMI 1.0), and the finer level
has 11, almost exactly the ten classes (NMI 0.99). Use it instead of one
`louvainClusters` call when you expect groups within groups;
`zoomGroups(louvainLevels(resolution=0.2))` draws the grades and opens
them into classes as you zoom in.

Two older methods, from UCINET and from school studies, are here under
their usual names:

```python
makeFromGDF("karate.gdf")
factions(2)
compareClusters(faction, club)
crowds()
compareClusters(crowd, club)
```

`factions(2)` asks for exactly two groups that are as close as possible to
two cliques with no ties between them. It puts 32 of the 34 members on the
side they joined, though its fit is low (0.31): real factions are far from
complete. `crowds()` follows Moody's CROWDS, built to find peer groups in
large school networks. It decides the number of groups itself (4 here,
modularity 0.42) and splits each side of the club in two, with one
member of Mr Hi's side grouped with the officer's.

**See also.** [Case study: the karate club split](#case-study-the-karate-club-split-intermediate), [Test a model of positions (generalized blockmodeling)](#test-a-model-of-positions-generalized-blockmodeling-advanced) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

## Which community method should I trust? [Intermediate]{.level}

**You have** a network and a dozen community-detection methods that give
different answers. **You want** to know which answer holds up.

::: ingredients
**Ingredients:** `karate.gdf` · `bestClusters`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
bestClusters(weight=weight)
bestClusters(truth=club, weight=weight)
club >> shape
best_class >> color
```

**How it works.** `bestClusters()` runs seven methods and ranks their
partitions on five measures:

- *modularity*: edges inside groups beyond chance.
- *conductance*: the share of each group's ties that leave it.
- *singletons*: members left alone in a group.
- *stability*: whether a method gives the same answer with other random
  seeds.
- *agreement*: how much it agrees with the other methods.

On the club, Infomap, fast greedy and label propagation all find the same
three groups and tie at the top (score 0.8). Their modularity is 0.435, and
only 15% of each group's ties leave it (conductance 0.148).

Leiden finds the *most* modular partition (0.445), but it has four groups,
and a quarter of their ties cross between them. Modularity alone would have
picked it. That is why the other measures count too.

**Do the groups match the split?** With `truth=club`, the side each member
joined is the only thing scored. The three-group answers agree best
(NMI 0.69), against 0.56–0.60 for the four- and five-group ones.

**What you get.** Every method keeps its own field. Click a method's name
in the table to color by it. The winner is also copied into `best_class`.

**Variations.**

- `bestClusters(["louvainClusters(resolution=0.5)", "sbmClusters(count=2)"])`
  compares settings instead of methods.
- `weights="modularity"` ranks by modularity alone.
- `seeds=1` skips the stability reruns on a big network.
- `consensus=true` also ranks the consensus of all the methods
  (`consensus_class`). It tends to score well on `agreement`, since it
  sits between the methods.
- To see *where* the methods disagree, rather than which wins,
  `plotFlow([infomap_class, leiden_class, club])` draws an alluvial
  diagram of the answers next to the actual split. Leiden's fourth group
  shows up as a band peeling off Infomap's. `clusterAgreement([infomap_class,
  leiden_class, louvain_class])` then marks the members the methods place
  differently.
- `compareClusters(infomap_class, club, method="zrand")` asks whether the
  communities predict the split beyond chance (a z-score; above about 3 is
  unlikely by chance).

**See also.** [Communities and the split they predict](#communities-and-the-split-they-predict-basic) and [*Kitchen: Compare community methods*](GUESS-for-core.html#compare-community-methods-intermediate).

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
blockmodel_class >> color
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

**Variations.** `blockmodel_class >> collapse` draws the reduced graph: one node per
position. Try several counts: there is no single right number, only
more or less useful simplifications.

Structural equivalence asks for the *same* contacts. Two
team leaders in different departments share no contacts at all, yet play
the same role. *Regular equivalence* calls two members similar when their
contacts are similar, counting paths of every length (Leicht, Holme and
Newman):

```python
top = similarTo(m34, method="regular", alpha=0.9, count=3)
top >> table(similarity)
similarity >> color(white, red)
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
sides = blockmodel(model=[["den", "nul"], ["nul", "den"]], density=0.25, restarts=20, name="faction")
sides
faction >> color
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

**Variations.** `faction >> collapse` draws the *image*, one node per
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
rolx >> color
pieChart([rolx0, rolx1, rolx2])
```

**How it works.** RolX (Henderson et al.) describes every member by counts:
their ties, the ties inside and leaving their ego network, and the averages
and totals of their neighbors' counts. It then factors those counts into a
few roles, picking how many by how compactly they describe the data, and
says what each role is high and low on. In the club it finds three: 18
peripheral members (few ties, small ego networks), 13 near the average, and
3 hubs (high degree, low clustering): the instructor m1, the administrator
m34 and his lieutenant m33. Each member's share of each role is in
`rolx0`, `rolx1`, …; the pie chart shows members who are part hub, part
ordinary.

**Variations.** RolX starts from counts you can name. GraphWave (Donnat
et al., 2018) starts instead from how heat placed on a person spreads
through the network, which picks up finer differences in position but
gives up the plain-language labels. `roleClusters` groups people by it:

```python
roleClusters(3)
role_class >> color
similarTo(m34, method="role", count=3) >> table(similarity, columns=["member"], digits=2)
```

It agrees with RolX that most of the club is ordinary (29 members), but
splits RolX's three hubs. The two leaders, `m1` and `m34`, form a role of
their own; their lieutenants `m2`, `m3` and `m33` form another. Asked for
the members most like the officer, it names the instructor (0.64), then
`m33` (0.33) and `m3` (0.28): it matches people by the shape of their
position, not by the friends they share. `roleEmbed()` stores the signatures themselves
(`role0` to `role7`), to plot or to cluster another way. Use GraphWave when
you want finer roles and don't need them explained.

**Pitfalls.** Roles summarize position, not personality, and a small
network supports only a few. The labels (hub, peripheral) are rules of
thumb applied to the explanations.

**See also.** [Find structurally equivalent members](#find-structurally-equivalent-members-advanced) and [Five ways to broker: Gould and Fernandez's roles](#five-ways-to-broker-gould-and-fernandezs-roles-intermediate).

## Who occupies the same position? (CONCOR, REGE, clustering) [Advanced]{.level}

**You want** positions found the classic UCINET ways, and a tree of how
they nest, to choose how many to keep.

::: ingredients
**Ingredients:** `karate.gdf` · `concor` · `hierarchicalClusters` · `showMatrix` · `rege`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
concor(splits=2)
concor_class >> color
hierarchicalClusters("structural", "average", 4)
showMatrix(order="dendrogram")
showDendrogram()
```

**How it works.** CONCOR (Breiger, Boorman and Arabie) correlates every
pair of members' tie profiles, then correlates the correlations, again and
again, until the members fall into two blocks; `splits=2` splits each
block again. The four positions are the officer's followers (13), the
instructor's followers (10), the instructor with his satellite group (1, 5,
6, 7, 11, 17) and the officer with his closest allies (25, 26, 29, 33, 34).

`hierarchicalClusters` merges the most similar members step by step and
keeps the tree. With structural similarity and four groups it gives the two
sides (16 and 14 members) and two pairs, 25 and 26, and the officer with
his lieutenant 33. `showMatrix(order="dendrogram")` orders the adjacency
matrix by the tree's leaves, so positions appear as blocks, and
`showDendrogram()` draws the tree: cut it where the branches are long.

**Variations.** Structural equivalence needs the *same* contacts. REGE
(White and Reitz) asks only for contacts *of the same kind*: two managers
are alike if both manage people who are alike, whoever those people are.
It needs directed or valued ties (in the plain karate network everyone is
regularly equivalent):

```python
newGraph("chart")
for who in ["ceo", "ops", "sales", "ann", "bob", "cat", "dan", "eve"]:
    addNode(who)
for boss, staff in [("ceo", "ops"), ("ceo", "sales"), ("ops", "ann"), ("ops", "bob"), ("sales", "cat"), ("sales", "dan"), ("sales", "eve")]:
    addDirectedEdge(boss, staff)
rege(ann) >> table(rege_score, digits=2)
hierarchicalClusters("rege", count=3)
```

`ann` scores 1 with `cat`, `dan` and `eve` although they have a different
boss, and clustering by REGE gives the three levels of the chart. `"hops"`
clusters by distance instead, which finds communities rather than
positions.

## Positions across several kinds of tie [Advanced]{.level}

**You have** more than one relation among the same people: who is
friends with whom, who asks whom for advice, who works with whom.
**You want** positions that use all of them, and some guidance on how
many positions to keep.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `structuralDistance` · `hierarchicalClusters` (`"ward"`) · `clusterQuality` · `matchClusters`
:::

```python
makeFromGDF("org-lawfirm.gdf")
D = structuralDistance(relation=relation)
rows = []
for k in range(2, 7):
    hierarchicalClusters(D, "ward", k)
    q = clusterQuality(hclust_class, D)
    rows.append((k, q["silhouette"], q["calinskiHarabasz"]))
rows >> table(columns=["positions", "silhouette", "Calinski-Harabasz"], digits=3)
```

```python
hierarchicalClusters(D, "ward", 3);
matchClusters(hclust_class, status, contingency=true)
matchClusters(hclust_class, office, contingency=true)
```

**How it works.** The 71 lawyers of the firm answered three questions,
and `relation` says which each tie answers: `friends`, `advice` or
`cowork`. `structuralDistance(relation=relation)` lays each lawyer's
ties in all three relations side by side, sent and received, after
standardizing each relation so that the dense co-work network doesn't
drown out the sparser friendship one. Two lawyers who name the same
friends, ask the same people for advice and work with the same
colleagues are at distance 0. Ward's method then merges, at each
step, the two groups whose merger adds least to the spread within
groups.

How many positions? `clusterQuality` gives two common answers. The
*silhouette* asks of each lawyer how much nearer they are to their own
position than to the next nearest, and averages; the
*Calinski-Harabasz* index divides the spread between positions by the
spread within them. Both favour two positions here (0.085 and 6.54),
but only barely, and a silhouette under 0.1 says the positions overlap
a good deal. Real positions in a firm shade into each other, and the
numbers say so. Three positions are easier to name. The first holds
23 of the firm's 36 partners, nearly all in Boston; the second 25 of
its 35 associates, also mostly in Boston; the third is the whole
Hartford office, 17 lawyers, partners and associates together. Status
sorts the Boston lawyers and the office sorts the rest.

**Variations.** Treating every tie as one relation,
`structuralDistance()`, also finds the Hartford office, but splits
Boston into two positions that each hold about as many partners as
associates. Co-work is the largest relation (1,104 of the 2,571 ties),
and when the relations are pooled it presumably swamps the advice and
friendship ties that follow seniority. `weight=` compares tie values
instead of 0 and 1. `D` works anywhere a distance matrix does:
`mds(matrix=D)` draws it, and `hierarchicalClusters(D, "complete", 3)`
clusters it another way.

**Pitfalls.** The two quality scores read distances as Euclidean, which
suits Ward's method and `structuralDistance`; with correlation
similarities (`"structural"`) compare partitions by what they say, not
by these scores. Neither score can say that one position is best: on
data without groups, the silhouette is still highest for some number.

**See also.** [Who occupies the same position? (CONCOR, REGE, clustering)](#who-occupies-the-same-position-concor-rege-clustering-advanced) and [Advice, work and friendship: kinds of tie compared](#advice-work-and-friendship-kinds-of-tie-compared-intermediate).

# Homophily and mixing

## Do like link to like? [Basic]{.level}

**You have** a network and an attribute. **You want** to know whether ties
stay within groups.

::: ingredients
**Ingredients:** `adamic-glance.gdf` · `assortativity` · `mixingMatrix`
:::

```python
makeFromGDF("adamic-glance.gdf")
leaning >> color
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

Homophily also shows in triangles and paths. `typedMotifs(leaning)`
counts them by the leanings of their three blogs and compares each count
with the leanings shuffled 20 times among the same blogs:

```python
makeFromGDF("adamic-glance.gdf")
typedMotifs(leaning, panel=true)
```

All-conservative triangles number 833 against 349 with the leanings
shuffled, and all-liberal ones 558 against 320. A blog seldom sits between
two blogs of the other side: a liberal blog linked to two conservative
blogs that aren't linked to each other occurs 67 times, against 443 by
chance. In the table a path is written end–middle–end, so this pattern is
Conservative–Liberal–Conservative. Pointing at a count, or clicking a tile in
the gallery, selects the blogs involved.

Assortativity is one number for the whole network. `segregationIndex` gives
three classic views, in one table:

```python
makeFromGDF("adamic-glance.gdf")
segregationIndex(leaning)
```

Freeman's index compares the share of ties that cross sides with the
share expected if links ignored leaning: 0.42 here, so crossing ties are
42% fewer than chance would give. Coleman's index does the same per group,
scaled from −1 to 1. The spectral index (`ssi`, stored per node) is high
for a blog whose links go to its own side, to blogs whose links also stay
there.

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
club >> color
f1 = ergm(edges + nodematch(club))
f1
```

`nodematch.club` is about 2.1 on the log-odds scale: a tie between two
members of the same faction has about e^2.1^ ≈ 8 times the odds of one across.
Now add triangle closure. `gwesp(0.5)` rewards ties that close triangles,
with diminishing returns for each further shared friend. `f1.model` is
the first model's formula, so add the term to it:

```python
f2 = ergm(f1.model + gwesp(0.5))
f2
```

Homophily drops to about 1.5 and closure is clearly positive: part of what
looked like "like links to like" was friends of friends meeting. Homophily
is still large and significant once closure is allowed for.

**How it works.** `ergm` reads a formula of terms, as statnet's `ergm`
does. Inside `ergm(...)` the names are statnet's terms; inside a term's
parentheses they are your fields again (`club`). The same formula can be
given as a string, `ergm("edges + nodematch(club) + gwesp(0.5)")`, with
the same result. Terms like `edges` and `nodematch` depend only on the two people, so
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
with a small p are what the model misses; `ergmGOF(f2, chart=true)` draws
them as statnet's box plots, the observed values as a line over the
simulated ones. Here it's the two highest
degrees, 16 and 17: the instructor and the administrator. No term in the
model makes two people that central. The other misses go with them: more
members with only two friends, single ties with seven and ten shared
partners, and
many more pairs two steps apart than the simulated networks have. To see what the model thinks a
network like this looks like, draw one, then go back:

```python
simulateERGM(f2)
```

```python
undo()                                    # on its own: undo() takes back the last command run
```

**Variations.** Homophily needn't be the same in every group.
`diff=true` gives each value its own term:

```python
ergm(edges + nodematch(club, diff=true))
```

Mr Hi's faction (2.17) and the officer's (2.05) keep to themselves about
equally. A group with one member can't have a tie inside it, so its term
is −∞, as in statnet. `edgecov(relation)` brings in a second relation as a
covariate for every pair: another graph's name (its ties, nodes matched by
name), `edgecov(clubs, "overlap")` for an edge field of that graph, or a
matrix from `readMatrix`.
`nodecov(field)` (numeric attributes: do richer people have
more ties?), `absdiff(field)` (do similar ages link?), `nodefactor(field)`
(are some groups more active?). For directed ties, `mutual` (reciprocity)
and `ttriple` (transitive closure); `gwesp` then counts transitive shared
partners (a friend's friend you also name, statnet's OTP; `type="ITP"`
counts cyclic ones, see [*Organizations: Does advice run down the
hierarchy?*](GUESS-for-organizations.html#does-advice-run-down-the-hierarchy-advanced)).
For a two-mode network (people and events), name the field that tells the
two kinds apart: `ergm(edges + gwb1degree(0.5) + gwb2degree(0.5),
bipartite=kind)`; only ties between the kinds can vary, and `b1star(k)`,
`b2factor(field)` and the like describe each side (`b1` the field's
first value, statnet's rows; see [Do the cliques keep to themselves?](#do-the-cliques-keep-to-themselves-two-mode-ergm-advanced)). A statistic GUESS doesn't have can be
added in Python: `registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())`
makes `mindegree(2)` usable in any formula. `estimate="MPLE"` is faster but its
standard errors are too small when ties depend on each other. For a network
observed at several times, save each wave with `saveState` and fit
`tergm(Form(edges + nodematch(club)) + Persist(edges), ["w1", "w2", "w3"])`:
one model for which ties form, one for which ties last (see [How do ties
form, and how long do they last?](#how-do-ties-form-and-how-long-do-they-last-tergm-advanced)). To see the waves,
`layoutStates()` lays them out so nodes stay put from wave to wave, and
`stateGallery()` shows them in a row, with new ties marked in green.

**Pitfalls.** Some models make the simulation run away to an empty or a
complete network (*degeneracy*): `ergm` then says so. `gwesp` with a
moderate decay (0.25 to 1) is much better behaved than `triangle`. The
estimates come from simulation, so they move a little between seeds
(`seed=`). Before trusting a model, check `ergmGOF`; to choose between
models and check the simulation, see [Which ERGM fits better, and can I
trust it?](#which-ergm-fits-better-and-can-i-trust-it-advanced).

**See also.** [Do like link to like?](#do-like-link-to-like-basic) and [*Kitchen: Compare with a random network*](GUESS-for-core.html#compare-with-a-random-network-intermediate). The statistics book's [*Statistics: An exponential random graph model*](GUESS-for-statistics.html#an-exponential-random-graph-model-advanced) fits the same kind of model with the R function for each step, and goes on to [*Statistics: Does the model fit?*](GUESS-for-statistics.html#does-the-model-fit-intermediate) and [*Statistics: Stochastic block models*](GUESS-for-statistics.html#stochastic-block-models-intermediate).

## Friends at school: grade, race, and friends of friends [Advanced]{.level}

**You have** a school friendship network with students' grade, race and
sex. **You want** to know which of them friendships follow, group by
group, and whether the answer holds once friends of friends are allowed
for.

::: ingredients
**Ingredients:** `highschool-SIMULATED.gdf` · `ergm`
:::

statnet's workshops use a school network simulated from real data. Its
licence keeps it out of GUESS, so ours is simulated too, from a model we
chose (see `make_school.py`): 200 students, 316 friendships. Because we
know the model that made it, we can check whether `ergm` finds it again.
Start as the workshop does, with homophily for each grade and race
separately:

```python
makeFromGDF("highschool-SIMULATED.gdf")
grade >> color
s1 = ergm(edges + nodefactor(grade) + nodematch(grade, diff=true) + nodefactor(race) + nodematch(race, diff=true))
s1
```

`nodefactor` asks whether some groups make more friends overall; none
clearly does. `nodematch(..., diff=true)` asks, group by group, how much
more likely a friendship is within the group. Every grade keeps to
itself strongly (2.9 to 3.7 on the log-odds scale). Black and Hispanic
students do too (1.37 and 1.55). The `Other` row reads −Inf: no two
students in that group are friends, so the best estimate is minus
infinity. statnet reports −Inf for the same reason.

Now the model that made the network, with friends of friends:

```python
s2 = ergm(edges + nodematch(grade) + nodematch(race) + nodematch(sex) + gwesp(0.5))
s2
```

The script that simulated the school used 2.4 for the same grade, 0.9
for the same race, 0.5 for the same sex and 0.9 for `gwesp(0.5)`.
`ergm` recovers 2.57, 0.86, 0.64 and 0.83, each within about one
standard error (sex a little further, 1.3). The model with `gwesp` also has a much lower AIC (2292
against 2459), even with fewer terms: closure explains structure that
homophily alone cannot.

**How it works.** `nodematch(grade, diff=true)` has one statistic per
grade, the number of friendships within it, so each grade gets its own
coefficient. `nodefactor(grade)` counts each grade's friendships
(the first grade is the baseline). Together they separate "this group
makes many friends" from "this group's friends are each other".

**Variations.** `mixingMatrix(grade)` shows the counts behind the model.
`nodematch(race, diff=true, levels=-LARGEST)` and the like drop a level.
`ergmGOF(s2)` checks the model against the degree distribution and
shared partners. The workshop's next step, a model on a much larger
school (`loadStatnetData("faux.magnolia.high")`, 1461 students), takes
about five seconds here.

**Pitfalls.** This network is simulated. Use it to learn the method, not
to say anything about schools. A group with no ties inside (or no ties
at all) gives an infinite coefficient: drop the level, or merge small
groups, before comparing.

## A network model from a survey of individuals (egocentric ERGM) [Advanced]{.level}

**You have** a survey, not a network: each respondent (an *ego*) named
their contacts (*alters*) and described them. **You want** a network
model of the whole population all the same.

::: ingredients
**Ingredients:** `highschool-SIMULATED.gdf` · `egoSample` · `egoMixing` · `ergmEgo` · `ergmGOF`
:::

Krivitsky and Morris (2017) showed that many ERGM terms can be
estimated from ego reports alone, because each term is a sum of what
each ego sees: their number of ties, the groups their contacts belong
to, whether they have any ties at all. statnet's ergm.ego workshop
follows this. To check it against a known answer, take a survey of 80
students from the simulated school, where the whole network is known:

```python
makeFromGDF("highschool-SIMULATED.gdf")
e = egoSample(80, seed=1)
egoMixing(e, "race")
```

`egoSample` draws 80 egos and records, for each, their own fields, their
friends' fields and which of their friends are friends with each other.
`egoMixing` counts egos' reports by race: White students named White
friends 131 times out of 183. Now fit a model as if this were all we
had, and the same model on the whole network:

```python
f80 = ergmEgo(e, edges + nodefactor(sex) + nodematch(race) + absdiff(grade))
whole = ergm(edges + nodefactor(sex) + nodematch(race) + absdiff(grade))
```

The ego fit's first row, `offset(netsize.adj)`, scales the model to a
population: its `edges` coefficient, 1.78, describes a population where
a student would have the same expected number of friends whatever its
size. Subtract the log of the school's size to compare: 1.78 − log(200)
= −3.52, against −3.41 from the whole network. Same race: 1.01 against
1.10. A grade apart: −1.77 against −1.59. Boys: 0.47 against 0.22. Each
is within about one standard error, and the standard errors are one and a
half to three times as large, as they should be from 80 students out of 200.
They allow for which egos happened to be sampled.

Terms about each ego's degree also work:

```python
f2 = ergmEgo(e, edges + degree(0) + nodematch(race))
ergmGOF(f2)
```

Isolated students are more common than ties alone would predict (+1.93).
`ergmGOF` simulates whole networks from the fit and compares them with
the egos' reports: every degree from 0 to 11 is inside the simulated
range. Degree 12 is the exception: one student named 12 friends, and no
simulated network had anyone with that many.

**How it works.** An ego reports their degree, their own fields and
their alters' fields; with friends' ties to each other, also triangles
through themselves. Terms that are sums over egos of these (edges,
nodefactor, nodematch, nodemix, absdiff, degree, concurrent, gwdegree,
and with alter–alter ties, triangles and gwesp) can be scaled up from
the sample. The fit builds a pseudo-population of the chosen size
(`popsize=`; by default the sample's) whose statistics match the scaled
targets.

**Variations.** `egoData(egos, alters, aaties)` reads a real survey from
three tables (egos, alters with their ego's id, ties between alters).
`egoDegrees(e, by=sex)` gives the degree distribution by group.
`simulateERGM(f80, popsize=1000)` draws a larger population.
`egoSample(80, data=e, replace=true)` resamples egos, to see how much
the estimates move.

**Pitfalls.** Closure terms such as `gwesp` need ties between alters,
which many surveys don't ask about; they also fit more slowly (a few seconds
for 200 egos). Egos must be a random sample of the population. The data
here are simulated: use them to learn the method.

## Which ERGM fits better, and can I trust it? [Advanced]{.level}

**You have** a network and more than one ERGM that might explain it.
**You want** to choose between the models, check that the simulation
behind a fit did its job, and fit a model when some ties were never
recorded.

::: ingredients
**Ingredients:** `florentine.gdf` · `ergm` · `ergmDiagnostics`
:::

These steps follow statnet's introductory ERGM workshop, on the same data:
marriages among leading Florentine families around 1430, with each
family's wealth. Padgett's data has a sixteenth family, the Pucci, who
married into none of the others. Add them, so the model sees every pair
of families:

```python
makeFromGDF("florentine.gdf")
addNode("Pucci", wealth=3);
ergmStats(edges + triangle + nodecov(wealth))
m1 = ergm(edges)
m1
```

`ergmStats` counts a formula's statistics without fitting anything
(statnet's `summary(flomarriage ~ ...)`): 20 marriages, 3 triangles, and
2168 for wealth summed over both families of each marriage. These are the
numbers a fitted model must reproduce.

With `edges` alone every pair has the same chance of a marriage. The
estimate, −1.61, is that chance on the log-odds scale:
e^−1.61^ / (1 + e^−1.61^) ≈ 0.17, which is 20 marriages out of 120 pairs.
Now try two ideas, one at a time: marriages close triangles (`triangle`),
or rich families marry more (`nodecov(wealth)`):

```python
m2 = ergm(m1.model + triangle)
m3 = ergm(m1.model + nodecov(wealth))
[{"model": str(m.model), "AIC": round(m.aic, 1), "BIC": round(m.bic, 1)} for m in (m1, m2, m3)] >> table
m2
```

In `m2`, the triangle coefficient, 0.20, is small next to its standard
error (0.59), and the model's AIC (112.1) is worse than the plain random
graph's (110.1): closure adds nothing here. Wealth does: in `m3` each
extra thousand lira raises the log-odds of a marriage by 0.0105
(p = 0.02), and the AIC falls to 107.1. A lower AIC is a better trade between fit and
the number of terms, so of these three, wealth is the model to keep.
BIC charges more for each term and only just prefers it (112.7 against
112.9): with 16 families, the evidence for wealth is real but modest.

**Check the simulation.** `edges` and `nodecov` depend only on the two
families, so `m1` and `m3` are exact logistic regressions. `triangle`
depends on other marriages, so `m2` was fitted by simulating networks.
Check that the simulated networks are centred on the observed one:

```python
ergmDiagnostics(m2)
```

The table gives each statistic's observed value, the sample's mean and
spread, and the *effective sample size*: how many independent networks
the correlated sample is worth (here about 140 to 330 of 500). The charts
show each statistic's trace over the sample and its spread, with the
observed value dashed. A trace that wanders off, or an effective size of
a few dozen, means the estimates can't be trusted yet: fit again with a
larger `interval=` or `burnin=`.

**Missing ties.** Suppose the records of the Pazzi and the Salviati were
lost, so nobody knows whom they married. Leaving those families out would
change the network; treating their pairs as non-marriages would bias
the estimates down. `missing=` marks their pairs as unobserved instead:

```python
ergm(m3.model, missing=[Pazzi, Salviati])
```

The fit uses only the 91 pairs that were observed (29 are missing), and
the wealth effect, 0.0099, is close to the full data's. Its
log-likelihood and AIC describe fewer pairs, so don't compare them with
`m3`'s.

**How it works.** AIC is −2 × log-likelihood + 2 × the number of
coefficients. For dyad-independent models the log-likelihood is exact;
for the rest, `ergm` estimates it by *bridge sampling*: it simulates at
points between a model it knows exactly and the fitted one, and adds up
the differences. `loglik=false` skips that step when you only want the
estimates. With missing ties the estimates follow Handcock and Gile
(2010): the simulation fills in the missing pairs as it goes.

**Variations.** statnet's own example networks are a command away: `loadStatnetData("faux.mesa.high")` downloads the workshop's school (once; it is kept afterwards) and prints where it came from and what to cite. `constraints=` limits which networks the model compares
the observed one with. `ergm(triangle + nodecov(wealth),
constraints=edges)` compares only networks with 20 marriages, so no
`edges` term is needed. `constraints=degrees` keeps every family's degree, and
`bd(maxout=3)` caps degrees. `offset(term)` with `offsetCoef=` fixes a
coefficient instead of estimating it; `-inf` forbids a structure
outright. `gwesp(fixed=false)` estimates the decay along with the other
coefficients.

**Pitfalls.** AIC compares models fitted to the same network and the
same pairs, so don't use it across different data. The AIC of a
simulated fit is itself an estimate: differences of one or two points
can change between seeds.

**See also.** [Is it homophily, or just friends of friends?
(ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced) and
[*Organizations: Does advice run down the
hierarchy?*](GUESS-for-organizations.html#does-advice-run-down-the-hierarchy-advanced).

## When ties are counts (valued ERGM) [Advanced]{.level}

**You have** ties that come with a count: how many times two people met,
how many emails they swapped, how often one named the other. **You want**
a model of the counts, not just of whether a tie is there, without
throwing the numbers away.

::: ingredients
**Ingredients:** `karate.gdf`, `sampson.gdf` · `ergm` · `ergmGOF`
:::

These steps follow statnet's workshop on valued ERGMs, on the same two
networks. In Zachary's karate club, an edge's `weight` is the number of
contexts, from 1 to 7, in which two members met (karate classes,
tournaments and a campus bar among them). `response=` names the field to model;
pairs with no edge count as 0:

```python
makeFromGDF("karate.gdf")
v1 = ergm(sum + nonzero + nodematch(club), response="weight")
v1
```

A count model needs a *reference*: what the counts would look like with
no structure at all. The default is Poisson, for counts with no upper
limit. Each term then nudges the counts:

- `sum` adds up the counts; its coefficient shifts every pair's expected
  count.
- `nonzero` counts the pairs that met at all. At −4.15, it says many more
  pairs never met than a Poisson count would give: most members simply
  never crossed paths.
- `nodematch(club)` adds up the counts within each faction. At 0.77,
  members of the same faction share about e^0.77^ ≈ 2.2 times as many
  contexts as members of different factions.

Does the model reproduce the club? `ergmGOF` simulates counts from it and
compares their non-zero ties with the club's:

```python
ergmGOF(v1)
```

It misses the highest degrees (16 and 17 for the instructor and the
president, 12 for member 33), the counts of shared partners and the
pairs two and three steps apart. Nothing in the model makes some members much more active than
others, or makes friends of friends meet.

**Bounded counts.** Sampson asked 18 novices in a monastery, at three
times, to name the three others they liked most. `nominations` is how many
of the three times one monk named another, so it can't exceed 3. That is a
binomial count with 3 trials:

```python
makeFromGDF("sampson.gdf")
group >> color
v2 = ergm(sum + nodematch(group, diff=true, form="sum"), response="nominations", reference="Binomial(3)")
v2
```

With a binomial reference the coefficients are log-odds of a nomination
at any one time. Between groups, −2.69 means about a 6% chance
(e^−2.69^ / (1 + e^−2.69^)). Within a group, add the group's term: the
Loyal opposition named each other about 39% of the time, the Turks 47%
and the Outcasts 56%. The three groups Sampson saw are real, and the
Outcasts, the smallest, were the closest.

**How it works.** Krivitsky (2012) extends the ERGM from ties to counts:
the probability of a whole set of counts is the reference distribution
reweighted by e^(coefficients · statistics)^. When every term depends
on one pair alone, as in both models here, the fit is exact. Otherwise
it is by MCMC: the sampler raises or lowers one pair's count at a time
and the estimates are adjusted until the simulated statistics match the
observed ones, starting from the exact fit of the terms that depend on
one pair alone. The
log-likelihood is measured against the reference, so compare AICs only
between models with the same reference.

**Variations.** `t = simulateERGM(sum + nonzero, coef=[0.3, -1], response="weight", count=500)` simulates counts at coefficients you choose, and `plotDensity(t, "nonzero")` or `plotBox(t, "nonzero")` shows how a statistic varies. `B(edges, atleast(2))` counts the pairs with at least two contexts as a binary term inside a count model. `reference="Binomial(8)"` for counts capped at 8,
`"Geometric"` for counts with many small values, `"DiscUnif(0, 5)"` for
ratings. `transitiveweights` is the counts' version of triangle closure:
strong ties to a common friend make a strong tie more likely. In
Sampson, `mutual(form='min')` rewards liking that is returned and
`cyclicalweights` liking that runs round a cycle. `atleast(2)` counts the
pairs with 2 or more, and `form="nonzero"` on `nodematch`, `nodefactor`
and the like counts ties instead of adding up their values. A term such as
`B(gwesp(0.5))` in the formula puts any binary term on the non-zero ties. `simulateERGM(v1)` writes
simulated counts into `weight`.

**Pitfalls.** Count fits are slower than binary ones: the models here
take seconds, and `transitiveweights` on karate about 20 seconds. A model
with too many structural terms can fail to mix, in statnet as well as here:
when `ergm` says the fit did not converge, drop a term or check
`ergmDiagnostics`. `missing=` and the `edges` and `degrees` constraints
don't work with counts yet.

**See also.** [Is it homophily, or just friends of friends?
(ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced) and
[Which ERGM fits better, and can I trust
it?](#which-ergm-fits-better-and-can-i-trust-it-advanced).

## How do ties form, and how long do they last? (TERGM) [Advanced]{.level}

**You have** the same network observed at several times. **You want** to
know what makes new ties appear and what keeps old ones, as separate
questions, and to run the network forward to see where it is heading.

::: ingredients
**Ingredients:** `sampson.gdf` · `saveState` · `tergm` · `ergmGOF` · `simulateTERGM` · `btergm`
:::

These steps follow statnet's workshop on temporal ERGMs. Sampson asked the
novices of a monastery, three times over a year, to name the three
others they liked most. `like1`, `like2` and `like3` say which ties were
named each time. Save each time as a state:

```python
makeFromGDF("sampson.gdf")
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
```

A separable temporal ERGM (Krivitsky and Handcock 2014) asks two questions
about each step from one time to the next. `Form(...)` models which of the
missing ties appear; `Persist(...)` models which of the existing ties last:

```python
loadState("all")
f = tergm(Form(edges + mutual) + Persist(edges), states=["w1", "w2", "w3"])
f
```

Each coefficient is a log-odds. In formation, −3.11 means a monk who
didn't name another at one time named him at the next with about a 4%
chance. `mutual`, 2.05, says liking was returned: if the other monk
already named him, the chance rose to about 26%. In persistence, 0.71
means a liking tie lasted to the next time with about a 67% chance. The
two parts are fitted separately, so a term can matter for one and not the
other.

Does the model reproduce the changes it was fitted to?

```python
ergmGOF(f)
```

For each step it draws the next time again from the one before, 50
times, and compares the ties formed and kept with what Sampson saw.
Every p is above 0.5: the model is consistent with both steps. To see
where the monastery was heading, run it forward from the last time:

```python
loadState("w3")
simulateTERGM(f, steps=10, monitor=edges + mutual)
```

Each row is one simulated step: the ties formed and kept, and the
`monitor=` statistics of the whole network. The steps are saved as states
`sim1` to `sim10`, so `stateGallery()` shows them side by side. Run it
for `steps=1000` and the count settles at around 62 liking ties, more
than the 56 Sampson saw at the end.

**How it works.** A tie can only form where there was none, and only
last where there was one. `tergm` fits formation on the pairs without a
tie at the earlier time and persistence on the pairs with one, each as an
ERGM; the earlier network is fixed. `simulateTERGM` applies both at each
step: it draws which empty pairs fill and which ties drop.

**Variations.** `Diss(edges)` models dissolution instead of persistence
(the same model, with the sign flipped). `Cross(...)` fits the networks
at each time as cross-sections, and `Change(...)` models which pairs
change at all; with either, `tergm` fits everything jointly. A
one-operator model such as `tergm(Form(edges), ["w1", "w2", "w3"])`
fits only formation. `offset(...)` inside an operator, with
`offsetCoef=`, fixes a coefficient, for example a tie duration you
already know: a mean duration of D steps is `Persist~edges` = log(D − 1).
`simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=50)`
runs a model you write yourself, without fitting it.
`tergm("edges + mutual", "edges", ["w1", "w2", "w3"])`, the older form,
still works.

statnet's btergm takes another route: one model for every time, fitted
by pseudolikelihood, with earlier times entering as terms.
`memory(type="stability")` rewards a pair for staying as it was (tied or
not), and `delrecip` for answering a tie the other monk made at the
time before:

```python
b = btergm(edges + mutual + memory(type="stability") + delrecip, states=["w1", "w2", "w3"])
b
```

Stability is 1.34 (95% interval 1.14 to 1.59): pairs tend to stay as
they were. `delrecip`, 0.80 (0.14 to 1.26), says a monk named someone
who had named him a time earlier, on top of `mutual`, 1.13 (0.90 to
1.60), for ties returned at the same time. The intervals come from
refitting on time steps drawn with replacement, 500 times, and with
three times there are only two steps to draw from: btergm says so, and
the intervals are rough. They need many more waves to mean much.

**Pitfalls.** The states must hold the same nodes. A tie hidden in a
state (filtered out) counts as no tie. Fits that use `Cross` or `Change`
are by simulation over all pairs at once and move a little between
seeds; raise `samples=` (4000, say) before quoting their numbers.

**See also.** [Is it homophily, or just friends of friends?
(ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced) and
[When ties are counts (valued ERGM)](#when-ties-are-counts-valued-ergm-advanced).

## How long do ties last, and who can reach whom in time? [Advanced]{.level}

**You have** ties that switch on and off over time. **You want** to know
how long they last, whether news could travel from one person to
another in the order the ties existed, and how the network's structure
changed.

::: ingredients
**Ingredients:** `sampson.gdf` · `addRange` · `spellDurations` · `temporalReach` · `makeSnapshots` · `statsOverTime`
:::

These steps follow statnet's tsna workshop. Treat Sampson's three times
as periods 0–1, 1–2 and 2–3, and give each liking tie a *spell* for every
period in which it was named:

```python
makeFromGDF("sampson.gdf")
for e in g.edges:
    for k, wave in enumerate([e.like1, e.like2, e.like3]):
        if wave:
            addRange(e, (k, k + 1))
spellDurations("spells")
```

A spell from 0 to 1 means "on from time 0 up to, but not including, time
1", as in statnet's networkDynamic, so it lasts 1. Two adjacent periods
join into one spell. There are 93 spells: 48 lasted one period, 15 two,
and 30 all three. The 88 ties were on for 1.9 periods on average
(`spellDurations("edges")`). Most spells are *censored*: they touch the
start or the end of the observation, so their true length is unknown.

Could a rumour have spread from John Bosco to everyone? Only along ties
that existed, in time order:

```python
temporalReach(g.nodes["John Bosco"], stepTime=1)
temporalCentrality(stepTime=1)
```

With `stepTime=1`, passing news along a tie takes one period. John Bosco
reaches 15 of the other 17 monks in time order; by ordinary paths,
ignoring time, he reaches all 17. On average a monk reaches 14.2 others
in time order. Ignoring time overstates how far things can travel.

How did the structure change from one period to the next? Save a state
per period and measure each:

```python
names = makeSnapshots(step=1)
def transitive():
    return transitivity(directed=true)
statsOverTime(states=names, measures=["edges + mutual + triangle", transitive])
```

The number of liking ties barely moved (55, 57, 56), but closure rose:
triangles went from 31 to 62, and transitivity from 0.17 to 0.35. The
monks were sorting into tighter groups, before the crisis in which
several of them left the monastery, as Sampson recorded. `plotSpells("edges")` draws every tie as a
row with a bar for each spell.

**How it works.** `addRange` gives an element one or more spells. The
spell commands read them as half-open intervals [start, end), as
networkDynamic does. `makeSnapshots(step=)` without a time field slices
the spells into saved states, each showing what is on at that time (or,
with `window=`, at any time in a window; `rule="all"` for the whole
window). `temporalReach` follows ties forward in time: from a node, a tie
can be used if it is on when the news arrives and stays on for
`stepTime`.

**Variations.** `spellTable(filename="spells.csv")` writes the spells in networkDynamic's columns, and `makeFromSpells("spells.csv")` reads such a table back (or one exported from R); `makeFromWaves(["w1", "w2", "w3"])` builds the spells from saved states, one period per wave. `temporalReach(node, backward=true)` finds who could
have reached a node. `spellDurations("ties")` measures how long each
monk had at least one tie, and `spellDurations("nodes")` how long nodes
were present. `plotTransmission()` draws the last `temporalReach` as a
tree over time. `simulateTERGM(fit, steps=20, ranges=true)` writes a
simulated history as spells, so all of these apply to it (see [How do
ties form, and how long do they last?](#how-do-ties-form-and-how-long-do-they-last-tergm-advanced)).

**Pitfalls.** `showTime` and the timeline treat a range as closed, so at
exactly the end of a spell they still show it; the spell commands don't.
Durations at the edges of the observation are censored: don't read them
as completed.

**See also.** [How do ties form, and how long do they last?
(TERGM)](#how-do-ties-form-and-how-long-do-they-last-tergm-advanced) and
[*Kitchen: Show a network as of a date*](GUESS-for-core.html#show-a-network-as-of-a-date-intermediate).

## How much does the time window change what you see? [Advanced]{.level}

**You have** interactions with exact times. **You want** to see the
network over time, and you have to choose how long each snapshot is.

::: ingredients
**Ingredients:** `loadStatnetData` · `plotSpells` · `makeSnapshots` · `statsOverTime` · `stateGallery`
:::

McFarland recorded every remark in a high-school classroom, with the
minute it was made (Bender-deMoll and McFarland 2006; statnet's tsna
workshop). The file comes with statnet's networkDynamic package;
`loadStatnetData` downloads it the first time and keeps it:

```python
loadStatnetData("cls33_10_16_96");
plotSpells("edges")
```

20 people, 129 pairs that spoke; each bar is a remark. Snapshot by the
minute:

```python
moments = makeSnapshots(step=1, start=0, end=45);
statsOverTime(states=moments, measures=["edges", "density"])
```

Minute by minute there is almost nothing: 0 or 1 tie, except a burst
of 19 at minute 21. The class looks like a set of isolated remarks. Now
2.5-minute blocks:

```python
blocks = makeSnapshots(step=2.5, window=2.5, start=0, end=45);
statsOverTime(states=blocks, measures=["edges", "density"])
layoutStates(blocks, seed=1);
stateGallery(blocks)
```

Each block now holds 15 to 59 ties: 50 in the first, 15 in the next, 59
from minute 20. The gallery shows how the shape changes from block to
block. Neither view is wrong; they answer different questions. The
same states feed the table, the gallery and `morph(...)`, so you can
step from a number to the network behind it.

**How it works.** `makeSnapshots(step=, window=)` saves a state every
`step` minutes holding everything on at any time in [t, t + window).
With no `window=`, a state is what is on at exactly t.

**Variations.** `makeSnapshots(step=1, window=5, rule="latest")` gives
a rolling five-minute window. `stateGallery(moments)` shows how empty
the minute view is. The numbers match tsna's `meandeg` × 20.

**Pitfalls.** A second `makeSnapshots` replaces states of the same
name: show the gallery before slicing again. The download needs the
internet once.

## Let a network change in continuous time [Advanced]{.level}

**You have** a network observed once, and a model of it. **You want** to
watch it change: ties forming and ending one at a time, at moments of
their own, while the network keeps the structure the model describes.

::: ingredients
**Ingredients:** `florentine.gdf` · `ergm` · `egpHazard` · `simulateEGP` · `spellDurations`
:::

An ERGM describes which networks are likely, not how one turns into
another. Butts's *ERGM generating processes* (statnet's ergmgp) add the
missing piece: each pair of nodes switches its tie on or off at a rate
set by the model, and run long enough the network is a draw from the
ERGM. Fit the Florentine marriages, then say how long a marriage tie
lasts on average, here 12 time units:

```python
makeFromGDF("florentine.gdf")
fit = ergm(edges + gwesp(0.5))
egpHazard(fit, duration=12, toggles="nulls") >> table
```

`egpHazard` lists each pair's rate on the log scale, fastest first;
`toggles="nulls"` keeps only pairs without a tie. Every pair is at about
−3.9 (−3.86 to −3.93), a wait of about 50 time units: the fitted `gwesp` coefficient is
close to 0, so the marriages show no pull toward closing triangles, and
no unmarried pair is much likelier than another. To see what closure
would do, give it a coefficient yourself:

```python
egpHazard(edges + gwesp(0.5), coef=[-2, 1], duration=12, toggles="nulls") >> table
```

Now Medici–Guadagni and Tornabuoni–Albizzi, who share two partners, come
first at +0.30, about 120 times the rate of a pair with no partner in
common (−4.49). Every existing tie ends at the same rate, 1/12, because
`duration=` fixes it. Now run the process from the fitted model:

```python
simulateEGP(fit, duration=12, time=120, checkpoints=12, ranges=true, seed=3)
spellDurations("spells")
```

395 ties formed or ended over 120 time units, and every 10 units a state
was saved (`sim1` to `sim12`). The table holds the counts at each
checkpoint: the network wanders between 9 and 26 ties, around
the 20 the families actually had. Over a longer run (`time=1000`) the
average is 20.3, near the 20 the model expects. `ranges=true` wrote
the history as spells, so the tools of [How long do ties last, and who
can reach whom in
time?](#how-long-do-ties-last-and-who-can-reach-whom-in-time-advanced)
apply: the 216 spells lasted 10.5 on average, short of 12 because
spells cut by the end of the run are counted as they stand.

**How it works.** The simulation waits an exponential time at the total
rate of all pairs, then picks one pair in proportion to its rate and
switches it (the Gillespie method). With `duration=D`, ties end at rate
1/D and form at a rate set by the ERGM, so that the network over time
has the ERGM's distribution. `process=` picks other rules from ergmgp:
`"LERGM"` (the default without `duration=`), `"CI"`, `"DS"`,
`"CRSAOM"` and `"CTERGM"`.

**Variations.** A separable model gives formation and persistence their
own terms: `simulateEGP(Form(edges + nodematch(group)) + Persist(edges +
esp(0)), coef=[-3, 1.5, 1, 0.5], time=50, monitor=edges)` on Sampson's
monks. `runs=20, save=false` repeats a run to show the spread.
`makeSnapshots(step=10, start=0, end=120)` cuts the spells into states.
With a cross-section and a target such as mean duration, `tergm(Form(...)
+ Persist(offset(edges)), estimate="EGMME", targets=..., offsetCoef=[...])`
fits the formation model by matching simulated to observed statistics,
as in statnet's tergm workshop.

**Pitfalls.** The time unit is whatever `duration=` means: 12 here could
be months or years. EGMME on a small network with strong closure can
swing between near-empty and dense networks and stop short of its
targets: check `fit.trace` and `ergmDiagnostics(fit)` before reporting
it. After `ranges=true` the graph holds every tie that was ever on; use
`loadState` or `showTime` before simulating from it again.

## Is reciprocity or transitivity driving change? [Advanced]{.level}

**You have** the same people's ties observed at several times. **You
want** to know why each person changed their ties: to return a tie, to
join their friends' friends, or both.

::: ingredients
**Ingredients:** `sampson.gdf` · `saveState` · `saom` · `simulateSAOM`
:::

A stochastic actor-oriented model (SAOM; Snijders 2001, as in RSiena)
sees change from the people's side. Between two times each monk now
and then gets a chance to change one tie: add one, drop one, or leave
things as they are. He picks the option that makes his ties look best
to him, with some noise. The model's *effects* say what "best" means,
and fitting the model finds how much each one counts. Save Sampson's
three times as states, as for the TERGM:

```python
makeFromGDF("sampson.gdf")
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
```

Fit the three basic effects:

```python
s = saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], seed=1)
s
```

It takes well under a second. Every convergence t-ratio is below 0.07
and the overall maximum convergence ratio is 0.08, well under the 0.25
that counts as converged. (Had a t-ratio been above 0.1, the fit would
say so, and `saom(..., start=s)` runs it again from where it stopped.)
Read the estimates one at a time:

- The rates, 3.61 and 2.62, are how many chances to change a tie each
  monk had on average between the first and second time and between the
  second and third. 42 and 33 ties changed.
- `outdegree`, −1.48 (s.e. 0.21), is the value of a tie that has nothing
  else going for it. It is negative: a monk doesn't name others freely.
- `recip`, 1.27 (s.e. 0.27), is what a tie gains when the other monk
  already names him. A returned tie almost breaks even (−1.48 + 1.27 =
  −0.21). Faced with two monks alike in every other way, he is
  e^1.27^ ≈ 3.6 times as likely to pick the one who names him.
- `transTrip`, 0.27 (s.e. 0.11), is what a tie gains for each monk he
  already names who also names the new one. Three such go-betweens add
  0.80.

So both matter, and reciprocity more: each estimate is well beyond twice
its standard error (4.6 times for `recip`, 2.4 for `transTrip`), and one
returned tie is worth almost five shared friends.

**How it works.** `saom` simulates the changes from each time to the
next many times, one small step after another, and adjusts the effects
until the simulated changes match what Sampson saw, on average, in the
statistics the effects count (the method of moments, with RSiena's three
phases). The standard errors come from the spread of the simulations.
The *convergence t-ratio* of an effect is how far its simulated
statistic sits from the observed one, in standard deviations; the
overall maximum convergence ratio does the same for all of them
together. Above 0.25 the estimates can't be trusted yet; `start=` goes
on from an earlier fit.

**Variations.** `creation(recip)` adds a separate effect for making a
tie and `maintenance(recip)` one for keeping it. Here
`saom(outdegree + recip + creation(recip) + transTrip, ...)` gives
`recip` 0.84 and `creation(recip)` 0.82, with standard errors of 0.60
and 1.08: 75 changes among 18 monks are too few to tell making from
keeping. `cycle3` asks whether ties run round in circles (A names B, B
names C, C names A); here it is −0.22 (s.e. 0.20), no sign of it.
`simulateSAOM(s, seed=2)` runs the fitted model from each time to the
next, saves the results as states `sim2` and `sim3`, and lists the
changes: 44 and 35 ties, against 42 and 33 in the data. Compare them
with `stateGallery(["w2", "sim2", "w3", "sim3"])` or `morph("sim3")`.

**Pitfalls.** The estimates are from simulations and move a little
with `seed=`: seeds 2 to 4 give `recip` 1.26 to 1.28 and `transTrip`
0.27. Sampson asked for each monk's top three, so how many each
named was fixed by the question, not chosen; the model doesn't know
that, and `outdegree` takes it up. A SAOM's `recip` is not the TERGM's
`mutual`: one is a person's preference at a choice, the other a count
over the whole network, so their sizes can't be compared.

**See also.** [How do ties form, and how long do they last?
(TERGM)](#how-do-ties-form-and-how-long-do-they-last-tergm-advanced),
[Do friends become alike, or do alike people become
friends?](#do-friends-become-alike-or-do-alike-people-become-friends-advanced),
and, for testing and checking this model, [Does the model need another
effect, and does it
fit?](#does-the-model-need-another-effect-and-does-it-fit-advanced).

## Do friends become alike, or do alike people become friends? [Advanced]{.level}

**You have** friendships and a behaviour, both observed at several
times. **You want** to know whether people pick friends who behave as
they do (selection), or come to behave like the friends they have
(influence).

::: ingredients
**Ingredients:** `loadStatnetData` · `saveState` · `saom` · `Behaviour` · `simulateSAOM` · `saomPath`
:::

Fifty girls at a school in Glasgow named their best friends three times,
a year apart, from age 13, and said how often they drank alcohol, from
1 (never) to 5 (more than once a week). This excerpt of the Teenage
Friends and Lifestyle Study comes with RSiena; `loadStatnetData`
downloads it the first time and keeps it. The three friendship networks
are `s501` to `s503` and the drinking is a 50 × 3 table, `s50a`. Save
each time as a state, with that year's drinking in a node field:

```python
drinking = loadStatnetData("s50a")
for k in [1, 2, 3]:
    loadStatnetData("s50%d" % k);
    addNodeField("alcohol", INT, 0)
    for n in g.nodes:
        n.alcohol = drinking[int(n.name) - 1]["V%d" % k]
    saveState("w%d" % k)
```

Both can happen at once, and each hides the other: friends who drink
alike could have chosen each other for it, or grown alike. A SAOM lets
the network and the behaviour change together, one step at a time, and
estimates both. `simX(alcohol)` is selection: a friend whose drinking is
like one's own is worth more. `Behaviour(alcohol, ...)` lets each girl
move her drinking a step up or down, and its `avSim` is influence: a
step that brings her closer to her friends is worth more.

```python
s = saom(outdegree + recip + transTrip + egoX(alcohol) + altX(alcohol) + simX(alcohol) + Behaviour(alcohol, linear + quad + avSim), waves=["w1", "w2", "w3"], seed=1)
s
```

It takes about 3 seconds, and the overall maximum convergence ratio is
0.21. The network effects read as in the previous recipe (`outdegree`
−2.77, `recip` 2.37, `transTrip` 0.62). Now the two questions:

- Selection: `simX(alcohol)` is 1.43 (s.e. 0.57), more than twice its
  standard error. Girls prefer friends who drink about as much as they
  do. `egoX` (0.05) and `altX` (−0.06) are near zero: heavier drinkers
  neither name more friends nor are named more.
- Influence: `avSim` is 3.92 (s.e. 2.24), 1.7 standard errors. Girls
  move toward their friends' drinking, but the evidence is weaker: a
  test at the usual 5% would not call it.

The behaviour's own terms describe the drift: `linear`, 0.38 (s.e. 0.18),
says drinking tends to rise with age; `quad`, −0.07, is close to zero.
Each girl had about 1.3 chances to change her drinking in the first
year and 1.8 in the second. So both happen here, and selection is the
clearer. RSiena gives the same estimates, within a fraction of a
standard error.

**How it works.** Each girl gets chances to change a friendship and,
separately, chances to change her drinking by one step, each at its own
rate. At a friendship chance the effects of the network part decide;
at a drinking chance those inside `Behaviour(...)` do. Because both
run in the same simulation, a girl's drinking at the moment she picks a
friend is the drinking she has then, and the friends she copies are the
friends she has then, so the model can tell the two stories apart where
a single snapshot can't. `simX` and `avSim` use similarity scaled to the
range of the values (1 for the same level, 0 for 1 against 5), minus
its average.

**Variations.** Run the fitted model forward and look at what it makes:

```python
simulateSAOM(s, seed=1)
rows = []
for wave in ["w3", "sim3"]:
    loadState(wave)
    rows.append(dict(state=wave, **{"level %d" % k: len(alcohol == k) for k in range(1, 6)}))
rows >> table
```

The simulated third year has 3, 10, 20, 10 and 7 girls at the five
levels, against 1, 9, 17, 17 and 6 in the data. That is one run: the
model matches the data on average, not in every draw. `alcohol >>
color` then `morph("sim3")` shows ties and colours change together, and
`stateGallery(["w2", "sim2", "w3", "sim3"])` puts data and simulation
side by side. `avAlt` (friends' average level, instead of similarity)
and `totSim` (similarity summed, not averaged) are other forms of
influence; `fix(avSim, 0)` inside `Behaviour` fits the model without
influence.

The waves show only where each year ends. To watch one simulated year
unfold, change by change:

```python
saomPath(s, seed=1) >> table
```

The graph goes back to the first year, its nodes coloured by drinking
(dark purple for never, yellow for the most), and each change in this
one run becomes a time step: `showTime(100)` shows the school after 100
changes, and the Timeline bar plays them all. The run makes 268 tie
changes and 39 drinking steps, yet only 112 ties end up different from
where they began (the data have 115 between the first two years); the
rest were made and dropped again within the year. The table says what
was true at each change. Of the 138 ties made, 30 returned a tie and 39
went to a girl who drank as much as the chooser; of the 39 drinking
steps, 18 moved toward the girl's friends' average and 13 away. These
are facts about the moment, not causes: one run is a story the model
could tell, not evidence for it.

**Pitfalls.** Estimates vary a little from seed to seed: seeds 2 and 3
give `simX` 1.41 and 1.40, `avSim` 4.04 and 4.02, with standard errors
moving more (2.02 to 2.24 for `avSim`). Raise `phase3=` before quoting
a standard error. `totSim` estimates differ from RSiena 1.6.6's by
design: GUESS follows the RSiena manual's definition, and RSiena's
program appears to compute it differently (see docs/SAOM_PLAN.md).
Fifty girls and three times is a small panel: a non-significant
influence effect is weak evidence of no influence.

## Does one habit lead to another? [Advanced]{.level}

**You have** friendships and two behaviours, or one behaviour measured on
a fine scale, observed at several times. **You want** to know whether
one behaviour pushes the other along, and how friends affect each.

::: ingredients
**Ingredients:** `loadStatnetData` · `saveState` · `saom` · `Behaviour` (several; `effFrom`, `continuous=`)
:::

The Glasgow girls of [Do friends become alike, or do alike people become
friends?](#do-friends-become-alike-or-do-alike-people-become-friends-advanced)
also said whether they smoked: 1 not at all, 2 occasionally, 3 regularly
(`s50s`). Save both behaviours with each year:

```python
drinking = loadStatnetData("s50a")
smoking = loadStatnetData("s50s")
for k in [1, 2, 3]:
    loadStatnetData("s50%d" % k);
    addNodeField("alcohol", INT, 0)
    addNodeField("smoke", INT, 0)
    for n in g.nodes:
        n.alcohol = drinking[int(n.name) - 1]["V%d" % k]
        n.smoke = smoking[int(n.name) - 1]["V%d" % k]
    saveState("w%d" % k)
```

Two `Behaviour(...)` terms let both change along with the friendships,
each with its own rate and effects. `effFrom(smoke)` inside the drinking
asks whether a girl who smokes more tends to move her drinking up;
`effFrom(alcohol)` inside the smoking asks the reverse. Influence is
`avSim` for drinking, as before, and `avAlt` for smoking (a step toward
a higher level is worth more the more her friends smoke on average).

```python
s = saom(outdegree + recip + transTrip + egoX(alcohol) + simX(alcohol) + egoX(smoke) + Behaviour(alcohol, linear + quad + avSim + effFrom(smoke)) + Behaviour(smoke, linear + quad + avAlt + effFrom(alcohol)), waves=["w1", "w2", "w3"], seed=1)
s
```

It takes about 9 seconds, and the overall maximum convergence ratio is
0.13. (The fit notes that phase 3 ran twice as long because the standard
errors were noisy; that is automatic.) The network part reads as before:
`simX(alcohol)` 1.37 (s.e. 0.60). For the habits:

- Neither leads to the other. `alcohol: effFrom(smoke)` is −0.29 (s.e.
  0.34) and `smoke: effFrom(alcohol)` 0.12 (s.e. 0.26), each well
  within one standard error of 0. Over these two years, a girl's
  level of one habit didn't move the other.
- Smoking moves to the ends. Its `linear` is −1.88 and its `quad` 1.93
  (s.e. 0.42 and 0.47): with a positive quadratic, a girl who smokes
  regularly is drawn to stay there, and one who doesn't smoke stays
  away; occasional smoking is the unstable middle. Smoking changes
  often, about 3 chances per girl per year.
- Friends' smoking, `avAlt` 1.60 (s.e. 1.19), points toward influence
  but is too uncertain to call, as is drinking's `avSim`, 4.74 (2.85).

A behaviour with many values, or a measure like a score or a
proportion, need not move one step at a time. `continuous=true` makes
it drift between the network's changes, as Niezink and Snijders (2017)
proposed: a pull back toward its own average (`feedback`), a constant
(`intercept`) and the effects inside, here `avAlt`, the friends'
average. Treat drinking that way:

```python
c = saom(outdegree + recip + transTrip + Behaviour(alcohol, avAlt, continuous=true), waves=["w1", "w2", "w3"], seed=1)
c
```

This takes about 25 seconds (overall ratio 0.11). Instead of a rate,
each year gets a time `scale` (0.83 and 0.99) that says how far the
drift runs in it. `feedback` is −0.73 (s.e. 0.18): a girl's drinking is
pulled back toward the group's average. `avAlt` is 0.75 (s.e. 0.33),
2.3 standard errors: drinking drifts toward the friends' average. It is
a different effect on a different model from `avSim` above, so the two
can't be compared number for number. But both say friends pull each
other's drinking together, and with five levels treated as a scale the
evidence is a little stronger.

**How it works.** With several behaviours, each girl gets separate
chances to change each one, at its own rate, and effects of one
behaviour on another read its value at that moment. A continuous
behaviour follows a stochastic differential equation between the
network's changes, dz = τ(a z + d) dt + √τ dW, where a is the feedback,
d the intercept plus the other effects, and τ the period's scale; the
network reads the behaviour as it stands when a girl changes a tie.

**Variations.** `rate(outRate)` inside a `Behaviour` lets girls with more
friends change it more often; for drinking here it is 0.06 (s.e. 0.21),
no sign of that. `creation(avSim)` inside a `Behaviour` gives influence
a separate size for steps up (endowment, `maintenance(...)`, for steps
down); on drinking it is −6.3 with a standard error of 21: about 60
drinking steps over two years are far too few to tell the two
directions apart. `a:b` inside a `Behaviour` is an interaction, such as
`indeg:effFrom(alcohol)` on smoking (does drinking lead to smoking more
among popular girls?): 0.04 (s.e. 0.25). If in some period a
behaviour only rose (or only fell), the model lets it move only that
way in that period, as RSiena does; if it only ever rises, `linear`
can't be estimated, and `saom` stops and says so.

Smoking need not be something the model explains. If the question is
only whether girls pick friends who smoke as they do, smoking can be a
*changing covariate* (RSiena's `varCovar`): its values come from the
data, and each year's choices read the smoking of the year they start
from. `changing=` names such fields:

```python
v = saom(outdegree + recip + transTrip + egoX(smoke) + altX(smoke) + simX(smoke) + Behaviour(alcohol, linear + quad + avSim + effFrom(smoke)), waves=["w1", "w2", "w3"], changing=["smoke"], seed=1)
v
```

It takes about 5 seconds (overall ratio 0.10). The fit says what it
centred on: smoking's mean over the first two years, 1.45, marked
"(changing)". `simX(smoke)` is 0.48 (s.e. 0.22), 2.2 standard errors:
girls choose friends who smoke as they do. Leave out `changing=` and
every year reads the first year's smoking, as for a fixed covariate
(RSiena's `coCovar`); `simX(smoke)` is then 0.43 (s.e. 0.23), a little
weaker, as it should be when the second year's friendships are matched
against smoking a year out of date.

**Pitfalls.** Two behaviours double the parameters to estimate from the
same fifty girls; here several effects have standard errors as large
as the estimates, so don't read much into their signs. A continuous behaviour can't yet be
fitted beside an ordinal one, and it takes no `creation(...)`,
`maintenance(...)` or rate effects. The five drinking levels are
categories, not amounts: treating them as a scale assumes the steps are
equal.

## Does the model need another effect, and does it fit? [Advanced]{.level}

**You have** a SAOM fitted to panel data. **You want** to know whether
an effect you left out matters, whether the effects stayed the same
from one period to the next, and whether networks made by the model
look like the real ones.

::: ingredients
**Ingredients:** `sampson.gdf` · `saom` · `test` · `saomTest` · `saomGOF`
:::

One way to ask whether an effect matters is to add it and fit again.
That works, but a bigger model can fail to converge, and with several
candidates it gets tedious. A *score test* (Schweinberger 2012) asks
from the fit you have: hold the effect at 0 and measure how hard the
data pull against that. Write the effect as `test(...)` in the formula.
Sampson's monks again, saved as in [Is reciprocity or transitivity
driving
change?](#is-reciprocity-or-transitivity-driving-change-advanced), with
two candidates: 3-cycles, and `outAct`, which makes each tie a monk
names worth more or less the more he already names.

```python
makeFromGDF("sampson.gdf")
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
```

```python
s = saom(outdegree + recip + transTrip + test(cycle3) + test(outAct), waves=["w1", "w2", "w3"], seed=1)
s
```

The three estimated effects come out as in that recipe (`recip` 1.27,
`transTrip` 0.27). Below the table is a test for each held effect:

- `cycle3`: chi-squared 1.23, p = 0.27. No sign that ties run in
  circles, as the full fit found.
- `outAct`: chi-squared 25.4, p < 0.0001, and the one-sided z is −5.04.
  The model misses something about how many monks each one names, and
  the sign says which way: a monk who already names several is less
  keen to name another.

Seeds 2 to 4 give 24.4 to 25.3 for `outAct`. The held effects show
convergence t-ratios of 0.32 and 0.96, but those measure the misfit
the tests read, not convergence, so the convergence check skips them;
the estimated effects are all below 0.09.

The last line of the printout gives *one-step estimates*: one Newton step
from the fit toward where the estimates would go if the held effects
were freed (as RSiena prints them). `outAct`'s is −0.31 and `cycle3`'s
−0.24. They are rough guesses of size and direction, not estimates; see
Pitfalls for how far the full fit of `outAct` ends up.

For effects already in the model, the familiar test is the Wald test,
each estimate against its standard error:

```python
saomTest(s, recip + transTrip)
```

`recip` gives chi-squared 23.6 (that is, (1.27/0.26)^2^) and
`transTrip` 6.10, p = 0.014. The joint row, 31.1 on 2 degrees of
freedom, asks whether both could be 0 at once, and allows for the two
estimates being correlated, which two separate tests don't.

Did the monks choose the same way in both periods?

```python
saomTest(s, time=true)
```

For each estimated effect, the test adds one that applies only in the
second period, holds it at 0, and score-tests them all, again without
refitting (Lospinoso et al. 2011). The joint chi-squared is 0.23 on 3
degrees of freedom, p = 0.97, and no single effect comes near (p 0.65
or more). One set of estimates serves both periods; only the rates
differ, and the model already gives each period its own.

Last, does the model make networks like Sampson's?

```python
saomGOF(s, chart=true)
```

It simulates 1000 panels at the estimates and compares them with the
data on statistics the model wasn't fitted to, summed over the two
periods (36 monk-periods): degree distributions, distances and the
triad census. The chart has a panel for each, boxes for the
simulations and a black line for the data. Each kind gets a joint
p-value, the share of simulations at least as far from their average
as the data (the Mahalanobis distance, which allows for the statistics
moving together). Indegree passes (0.18). Outdegree fails (0.000): no
monk names fewer than three in either period, while the simulations
have about 13 who do; 31 name exactly three, against about 22 in the
simulations. This is the score test's finding seen from the other
side. Sampson asked each monk for his top three, so the data hold
everyone near three, and nothing in the model does. Distances (0.008)
and triads (0.020) miss more mildly: the simulations leave 58 ordered
pairs out of reach on average, against 17 in the data, presumably
because their monks who name one or two others are easier to cut off.
The degree rows link to the monks they count in the third wave.

**How it works.** In phase 3, `saom` simulates the periods many times
at the estimates. For a held effect, each simulation gives how far its
statistic lands from the observed one; the score test takes the part
of that gap the free effects can't absorb and compares it with its own
spread, a chi-squared with one degree of freedom per effect. The time
test is the same test with the period-2 copies as the held effects.
`saomGOF` runs fresh simulations, so it works on any fit.

**Variations.** `saomTest(s)` lists the score tests again as a table,
with each held effect's one-step estimate, and `test(fix(cycle3, 0.5))`
tests a value other than 0. `saomGOF(s, join=false)` checks each period
on its own instead of summing them. Here it shows that the misfit is
not all in one period: outdegree gives 0.030 and 0.019, distances
0.017 and 0.101. Indegree fails in the first period (0.029) and passes
in the second (0.420), which the sum (0.18) hid. `twoTailed=true` also
counts a fit that is too good: p is twice the smaller of the two tails,
so indegree's 0.18 becomes 0.37. With `missing=`, `saomGOF` leaves out
the missing ties in the data and the simulations alike; with Basil's
and Elias's second-wave answers missing, as in [Panels with
gaps](#panels-with-gaps-missing-answers-fixed-ties-people-who-come-and-go-advanced),
outdegree still fails (0.002). `saomGOF(s,
stats="outdegree", samples=200)` checks one statistic, faster. On a
model with a `Behaviour`, `stats="behaviour"` compares its distribution:
for the drinking model of [Do friends become alike, or do alike people
become
friends?](#do-friends-become-alike-or-do-alike-people-become-friends-advanced)
the joint p is 0.95.

**Pitfalls.** The obvious repair, adding `outAct`, fails here: the fit
doesn't converge, even with `start=`, and `outdegree` and `outAct`
drift off together (to about 13 and −2.5, overall maximum convergence
ratio 2.9). With every monk at three or four there is almost no
variation in outdegree to estimate them from; the top-three design is
better taken as a fact about the data than modelled. A score test of
one effect at a time can mislead when candidates overlap; the joint
row tests them together. The goodness of fit doesn't allow for the
held effects. And a large p in the time test means no evidence of
change across two periods of 18 monks, not proof of none.

## Panels with gaps: missing answers, fixed ties, people who come and go [Advanced]{.level}

**You have** a panel with holes: some people skipped a wave, some
joined or left between waves, or some ties were fixed by a rule rather
than chosen. **You want** a SAOM that uses what you have without
inventing the rest.

::: ingredients
**Ingredients:** `sampson.gdf` · `saveState` · `saom` (`missing=`, `structural=`)
:::

Sampson's data are complete, so each case below makes a gap and
compares the result with the full fit of [Is reciprocity or
transitivity driving
change?](#is-reciprocity-or-transitivity-driving-change-advanced):
`recip` 1.27 (s.e. 0.27) and `transTrip` 0.27 (s.e. 0.11).

```python
makeFromGDF("sampson.gdf")
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
```

Say Basil and Elias didn't answer the second time. `missing=` takes,
for each wave, the people whose ties out are unknown:

```python
saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], missing=[None, ["Basil", "Elias"], None], seed=1)
```

Whatever `w2` holds for the two of them is ignored. Their ties there
are filled in from the last wave they answered, so that the
simulations have somewhere to start, and left out of the statistics
the model matches. `recip` comes out at 1.11 (s.e. 0.29) and
`transTrip` at 0.28 (0.11), each within a standard error of the full
data's. Losing two answers out of 18 costs a little precision and
shifts nothing.

Now say Simplicius arrived after the first survey and Basil left before
the third. A person missing from a saved state is absent at that wave:

```python
loadState("w1")
remove(Simplicius);
saveState("w1x")
loadState("w3")
remove(Basil);
saveState("w3x")
saom(outdegree + recip + transTrip, waves=["w1x", "w2", "w3x"], seed=1)
```

Simplicius has no ties and no chances to change any before he joins.
After Basil leaves, his ties stay as they were, but he no longer
chooses and no one chooses him (Huisman and Snijders 2003). `recip` is
1.09 (s.e. 0.27) and `transTrip` 0.24 (0.11), again within a standard
error.

That is one way to count a newcomer's and a leaver's ties, RSiena's
option 1 for composition change. `composition=` picks another: 2 treats
a leaver's ties after he leaves as missing instead of carried forward,
3 treats every absent actor's ties as missing, and 4 keeps everyone in
the network, with absent actors' ties fixed at none:

```python
fits = [saom(outdegree + recip + transTrip, waves=["w1x", "w2", "w3x"], composition=option, seed=1) for option in [1, 2, 3, 4]]
compareModels(fits, names=["option 1", "option 2", "option 3", "option 4"])
```

Options 1 and 2 agree (`recip` 1.09 and 1.10): Basil's carried-forward
ties in the last wave count for little. Options 3 and 4 change how
Simplicius's arrival counts: under 1 and 2 his first ties count as
changes in the first period, under 3 and 4 they don't, so the first
period's rate drops from 4.2 to about 3.4 and `transTrip` rises to
about 0.3. `recip` stays within 0.05 throughout.

Last, ties that can't change. `structural=` takes a matrix, rows and
columns in node order, with RSiena's codes: 10 for a tie that can't
exist, 11 for one that can't end. Sampson's data have none, so make
some up: suppose the six pairs who named each other all three times
had taken vows that bound them.

```python
loadState("all")
pos = {n: k for k, n in enumerate(g.nodes)}
fixedTies = [[0] * len(pos) for n in pos]
lasting = set((e.node1, e.node2) for e in g.edges if e.like1 and e.like2 and e.like3)
for a, b in lasting:
    if (b, a) in lasting:
        fixedTies[pos[a]][pos[b]] = 11
saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], structural=fixedTies, seed=2)
```

Twelve ties are fixed. `recip` drops to 0.97 (s.e. 0.28), while
`transTrip` is 0.31 (0.10). Those six pairs kept a returned tie for the
whole study, which the full model counts as six choices to keep it; fixed,
they are no longer choices, and reciprocity loses about a quarter of
its size.

**How it works.** All three follow RSiena's manual. A missing tie is
imputed (none in the first wave, the last observed value after) and
counted in the targets only if it was observed at both ends of the
period. Absent actors and fixed ties are masked in the simulation, so
these fits stay in the compiled sampler and each takes well under a
second.

**Variations.** `missing=` also takes an n × n matrix, true where a
single tie is unknown, and in a `Behaviour` model a value of `None` is a
missing answer. `structural=` takes one matrix per wave when the rules
change. With `makeFromWaves`, a node spell such as [0.5, 3) makes an
actor join halfway through the first period. `rate(outRate)` and
`rate(inRate)` let the rate of change follow a person's degree.

A covariate used in `egoX`, `altX` or `simX` may have missing values
(`None`). Say we know where three monks lived only from a later,
less reliable list:

```python
addNodeField("inside", DOUBLE, 0.0)
addNodeField("inside_later", DOUBLE, 0.0)
for n in g.nodes:
    n.inside = n.inside_later = 1.0 if n.cloisterville else 0.0
(name in ["Basil", "Elias", "Simplicius"]).inside = None
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
saom(outdegree + recip + transTrip + simX(inside), waves=["w1", "w2", "w3"], seed=1)
saom(outdegree + recip + transTrip + simX(inside), waves=["w1", "w2", "w3"], impute={"inside": "inside_later"}, seed=1)
```

The first fit fills the three gaps with the field's mean, the second
with the later list (`impute=`, RSiena's imputation values). Either
way, the filled values only steer the simulation: every count that
needs a missing value is left out of the targets, as in RSiena. Here
the choice hardly matters. `simX(inside)` is −0.25 (s.e. 0.28) both
times, and `recip` barely moves (1.275 against 1.265), because 3 unknown values out of
18 change few of the pairs the effect counts. Imputation matters more
when many values are missing, or when the effect is strong.

**Pitfalls.** The ties
fixed above were picked from the data only to show the mechanics; in a
real study, structural values come from outside it (a rule, a roster),
because fixing ties for never changing throws away the evidence they
carry, as reciprocity's drop shows. And imputation assumes the missing
answers are like the rest: if people skipped a wave because they fell
out with the group, no imputation will fix it.

## Do many schools tell the same story? [Advanced]{.level}

**You have** the same kind of panel from several separate groups, such
as schools surveyed at the same two times. **You want** one
answer for all of them, and to know whether the groups really agree.

::: ingredients
**Ingredients:** `loadStatnetData` · `saveState` · `saom` (several groups) · `saomMeta`
:::

One group of 18 pupils, or 18 monks, gives only a few dozen changes to
learn from, and the standard errors show it. Most panel studies survey
several schools, and there are two ways to use them. One fits a single
model to all the schools at once, with the same effects everywhere and
only the rates of change left free. The other fits each school on its
own and then asks what the estimates have in common (a meta-analysis).

RSiena's example data include pupils from four Dutch schools, numbered
3401 to 3406, from Chris Baerveldt's study of adolescents (Snijders and
Baerveldt 2003). Each school has two waves: `N3401` from the first
survey and `HN3401` from the second. A tie means the pupil gives or
gets emotional support from the other. `loadStatnetData` fetches them the first time. Save each as a
state:

```python
for c in ["3401", "3403", "3404", "3406"]:
    loadStatnetData("N" + c);
    saveState(c + "a")
    loadStatnetData("HN" + c);
    saveState(c + "b")
classrooms = [["3401a", "3401b"], ["3403a", "3403b"], ["3404a", "3404b"], ["3406a", "3406b"]]
```

The schools have 45, 37, 33 and 36 pupils, and between 36 and 142
ties. A list of wave lists, one per school, fits them together:

```python
s = saom(outdegree + recip + transTrip, waves=classrooms, seed=1)
s
```

It takes about 3 seconds, and the overall maximum convergence ratio is
0.12. Each school gets its own rate, `g1` to `g4` in the order of the
list: 6.5, 5.6, 2.3 and 8.0 chances to change a tie per pupil. School
3404 was the quiet one. The other effects are shared, and estimated
from 151 pupils instead of 18: `outdegree` −2.21 (s.e. 0.08), `recip`
1.84 (s.e. 0.15) and `transTrip` 0.45 (s.e. 0.06). A returned
tie is worth about as much as four shared contacts, and both
standard errors are about half the size of Sampson's.

That fit assumes the schools choose whom to lean on the same way. To see
whether they do, fit each on its own. School 3403's fit stops at an
overall ratio of 0.32 the first time, so the loop runs it again from
where it stopped:

```python
fits = []
for w in classrooms:
    f = saom(outdegree + recip + transTrip, waves=w, seed=1)
    if not f.converged:
        f = saom(outdegree + recip + transTrip, waves=w, seed=1, start=f)
    fits.append(f)
compareModels(fits, names=[w[0][:4] for w in classrooms])
```

The two large schools, 3401 and 3406, look alike: `recip` 1.59 and
1.53, `transTrip` 0.45 and 0.47, with small standard errors. The two
smaller ones come out higher, `recip` 2.62 and 2.12 and `transTrip`
1.09 and 1.01, but their standard errors are three to five times
larger (0.29 and 0.30 for `transTrip`). Is that a real difference, or
the noise of small schools? The meta-analysis weighs each estimate by
its precision:

```python
saomMeta(fits)
```

Read the row for each effect. `estimate` is the mean, the typical value across
schools: `recip` 1.85 (s.e. 0.22) and `transTrip` 0.49 (s.e. 0.05),
close to the joint fit's. `sd` is how much the true value varies from
school to school: 0.29 for `recip`, and 0 for `transTrip`, which means
the two high values are no further out than their standard errors
allow. `p Q` tests whether the schools are all the same: 0.08 for
`recip` and 0.05 for `transTrip`, borderline in both. The rates, as
expected, differ (p Q = 0.01). So four schools give no clear evidence
that they choose differently, which is what the joint fit
took for granted. The meta-analysis's standard error for `recip` is
larger than the joint fit's (0.22 against 0.15) because it allows for
that variation.

With four schools a standard error says less than it seems, and the
table has two more readings. `t` and `p` test the mean against a t
distribution with 3 degrees of freedom, as `siena08` prints: `recip`'s
p is 0.004, not the near-zero a normal test would give. `lower` and
`upper` are a 95% interval from the profile likelihood, which allows
for not knowing the spread: for `transTrip` it runs from 0.39 to 0.95,
far wider above the mean than its standard error of 0.05 suggests,
because a larger spread between schools can't be ruled out (`sd hi`
is 0.53, though `sd` is 0). The `IWLS` columns are `siena08`'s other estimator, iterated
weighted least squares; it gives `transTrip` 0.66 (s.e. 0.16), between
the two large schools and the two small ones. Where the two estimators
disagree this much, the schools are too few to pin the mean down.

**How it works.** For the joint fit, `saom` simulates each school from
its first survey to its second with its own rate, adds up the
statistics over the schools, and matches the sum. Ties between schools
don't exist and aren't simulated. Covariates are centered over all the
pupils together, as RSiena's `sienaGroupCreate` does. `saomMeta`
follows Snijders and Baerveldt (2003) and RSiena's `siena08`: it treats
each school's true value as drawn from a normal distribution and finds
its mean and standard deviation by maximum likelihood. T² (`T2`) tests
whether the effect is 0 in every school, Q whether it is the same in
every school, and Fisher's combinations (`p right`, `p left`) whether it
is above, or below, 0 in at least one.

**Variations.** If all the schools are in one graph, with a node field
saying which school each pupil is in, `saom(..., waves=["t1", "t2"],
group=classroom)` fits them together and drops any tie between
schools. Groups need not have the same number of waves. `saomMeta(fits,
bound=5)` leaves out a school whose standard error for an effect is
above 5 (the default is 10), which keeps a degenerate fit from
counting. An effect held with `test(...)` in every fit gets Fisher's
combination of the schools' score tests instead of an estimate:

```python
held = []
for w in classrooms:
    f = saom(outdegree + recip + transTrip + test(cycle3), waves=w, seed=1)
    if not f.converged:
        f = saom(outdegree + recip + transTrip + test(cycle3), waves=w, seed=1, start=f)
    held.append(f)
saomMeta(held)
```

The `test(cycle3)` row asks whether support runs round in circles less
(`p score left`) or more (`p score right`) than the model expects in at
least one school. Less: p score left is below 0.0001, from schools 3404
and 3406, whose own score tests give z of −4.0 and −4.4. The other two
show nothing (z −0.3 and −1.1). A cycle penalty belongs in the model,
at least for some schools.

**Pitfalls.** The estimates move a little with `seed=`: seeds 2 and 3
give the joint fit's `recip` 1.84 and `transTrip` 0.45 again, and the
meta-analysis's `recip` mean 1.83 and 1.80, with `p Q` between 0.07
and 0.13 for both effects. Check that each separate
fit converged before the meta-analysis reads it. Four schools are few
for estimating a standard deviation: a `sd` of 0 means "no evidence of
spread", not "the same everywhere". With groups, `missing=` and
`structural=` take one entry per school, and `saomGOF` checks each
school on its own and then combines the p-values (as the RSiena manual
advises); with only four schools a combined p says little.

## Do people come to dislike whom their friends dislike? [Advanced]{.level}

**You have** two relations among the same people, both observed at
several times, such as liking and disliking, or friendship and advice.
**You want** to know whether one relation shapes how the other
changes.

::: ingredients
**Ingredients:** `newcomb.gdf` · `vis-papers-nodes.csv` · `vis-paper-authors.csv` · `vis-paper-keywords.csv` · `saom` (`Network`, `net=`, `bipartite=`)
:::

The 17 men of Newcomb's fraternity ranked each other every week, from
1 for the man they liked most to 16 for the man they liked least.
`newcomb.gdf` holds the ranks as edge fields `rank0` to `rank15`. We
build two networks from them, and they are constructed for this
recipe: a man *likes* the three he ranked highest that week and
*dislikes* the three he ranked lowest. Take weeks 4, 8 and 12, four
weeks apart:

```python
makeFromGDF("newcomb.gdf")
addEdgeField("liked", BOOLEAN, false);
addEdgeField("disliked", BOOLEAN, false);
saveState("all")
for k, week in enumerate([rank4, rank8, rank12], 1):
    loadState("all")
    (week <= 3).liked = true
    (week >= 14).disliked = true
    saveState("w%d" % k)
```

`Network(disliked, ...)` adds a second network with effects of its
own, and `net=liked` names the first. Effects inside `Network(...)`
belong to the disliking; those outside to the liking. The cross effect
`to` asks the question in the title: suppose A likes B, and B dislikes
C. `to` on the disliking says that A gains from disliking C as well.

```python
s = saom(outdegree + recip + transTrip + Network(disliked, outdegree + recip + to), waves=["w1", "w2", "w3"], net=liked, seed=1)
s
```

It takes under a second, and the overall maximum convergence ratio is
0.13. Each network has its own rates: about 2.2 changes per man per
period in liking, 4.2 and 4.0 in disliking. Dislikes moved more. The
liking reads much like Sampson's monks: `recip` 0.80 (s.e. 0.31) and
`transTrip` 0.17 (s.e. 0.15), too small to call. Antipathy is returned
too (`disliked: recip`, 1.12, s.e. 0.36). And `disliked: to` is 1.33
(s.e. 0.24), more than five standard errors: a man is about e^1.33^ ≈
3.8 times as likely to put a man at the bottom if a friend already has
him there.

Before believing that, consider a simpler story. Some men may be
disliked by nearly everyone, and then a man's friends dislike them too,
whatever he takes from his friends. `inPop` on the disliking makes a
man who is already disliked by many more likely to be disliked again:

```python
s2 = saom(outdegree + recip + transTrip + Network(disliked, outdegree + recip + inPop + to), waves=["w1", "w2", "w3"], net=liked, seed=1)
s2
```

`disliked: inPop` is 0.14 (s.e. 0.09), and `to` falls to 0.62 (s.e.
0.52), a little more than one standard error. Half of the agreement
with friends was agreement with everyone. With 17 men the two can't be
told apart: the data fit "dislike whom your friends dislike" and "dislike
whom the house dislikes" about equally well.

**How it works.** Each man gets chances to change a tie in each
network, at each network's own rate. At a chance in the disliking, the
effects inside `Network(...)` decide, and cross effects read the
liking as it stands at that moment, so each network can push the other
along as they change. Effects without an argument refer to the other
network; `to(liked)` names it. The waves give each network as a 0/1
edge field here, or as a value of the edge field `relation`.

**Variations.** `crprod` counts ties present in both networks, as when
advice runs along friendships; `crprodRecip` asks whether a tie in one
answers a tie in the other. Here, `crprodRecip` on the liking (do men
like those who dislike them?) is −0.01 (s.e. 0.53): no sign either way.
`fromW`, `closure`, `crprodMutual`, `outActIntn` and `inPopIntn` are
the other cross effects.

Any number of networks can co-evolve, one `Network(...)` for each. Add a
third, again constructed: the men each one ranked fourth to sixth, his
*warm* second tier. Does a man put his friends' friends there?

```python
addEdgeField("warm", BOOLEAN, false);
for k, week in enumerate([rank4, rank8, rank12], 1):
    loadState("w%d" % k)
    ((week >= 4) & (week <= 6)).warm = true
    saveState("w%d" % k)
s3 = saom(outdegree + recip + transTrip + Network(disliked, outdegree + recip + to(liked)) + Network(warm, outdegree + recip + to(liked)), waves=["w1", "w2", "w3"], net=liked, seed=1)
s3
```

With three networks a cross effect must name the network it reads,
`to(liked)`, and `net=` must name the first. The fit takes about 2
seconds (overall ratio 0.14). `warm: to(liked)` is 0.53 (s.e. 0.16):
yes, a man tends to rank his friends' friends just below his friends.
The first two networks' estimates barely move (`disliked: to` 1.35).
The warm tier changes most, about 9 chances per man in the first
period, and the fit warns that its first two waves share few ties
(Jaccard index 0.21), which makes estimates less stable. `missing=` and
`structural=` take a dict by network name when only one network has
gaps: with `missing={"disliked": [None, ["m1"], None]}` (man 1's
dislikes unknown in week 8), `disliked: to` is 1.34 (s.e. 0.29), and
the other networks keep his answers.

A two-mode network has two kinds of node, such as people and the
activities they take part in, and ties run only between the kinds.
`bipartite=` names the node field that says which is which; its first
value marks the people, who make the choices. Again the data are
constructed: from the visualization papers, take the 22 authors who
published before 2000, in the 2000s and since 2010, and tie each to
the graph-drawing topics (OpenAlex keywords) of their papers in that
period.

```python
import csv
period = {r["Id"]: (int(r["year"]) >= 2000) + (int(r["year"]) >= 2010) for r in csv.DictReader(open("vis-papers-nodes.csv"))}
writers, spans = {}, {}
for r in csv.DictReader(open("vis-paper-authors.csv")):
    writers.setdefault(r["paper"], []).append(r["author"])
    spans.setdefault(r["author"], set()).add(period[r["paper"]])
topics = ["network visualization", "graph layout", "graph layout algorithms", "planar graphs", "graph drawing algorithms", "force-directed layout", "large graph visualization", "straight-line drawings", "edge crossings", "crossing minimization"]
uses = set()
for r in csv.DictReader(open("vis-paper-keywords.csv")):
    for a in writers.get(r["paper"], []):
        if len(spans[a]) == 3 and r["keyword"] in topics:
            uses.add((a, r["keyword"], period[r["paper"]]))
newGraph("authors")
addNodeField("kind", VARCHAR, "author");
for a in spans:
    if len(spans[a]) == 3:
        addNode(a)
for t in topics:
    addNode(t, kind="topic")
for k in range(3):
    remove(list(g.edges));
    for a, t, p in uses:
        if p == k:
            addUndirectedEdge(a, t)
    saveState("p%d" % k)
saom(outdegree + cycle4 + inPopSqrt, waves=["p0", "p1", "p2"], bipartite=kind, seed=1)
```

The periods have 53, 60 and 52 ties, and the fit takes under a second
(overall ratio 0.06). `cycle4`, 0.053 (s.e. 0.024), counts four-cycles:
two authors who share two topics. It is positive, so an author tends to
take up a topic used by others who already share one of hers; topics
travel in pairs. `inPopSqrt`, 0.40 (s.e. 0.15), says that topics many
authors use draw more (network visualization most of all). Two-mode
effects are few: `outdegree`, `outAct(Sqrt)`, `inPop(Sqrt)`, `cycle4`,
`egoX` of the people and `altX` of the activities.

**Pitfalls.** Without `net=`, the first network is every edge not in
the second, which here would be all 272 ranked pairs less the dislikes.
`crprod` between liking and disliking is meaningless here: a man can't
rank the same man in his top three and his bottom three, so the two
never overlap. As with Sampson's monks, the survey fixed how many each
man names (three of each), and `outdegree` takes that up. The
estimates are stable across seeds 2 to 4 (`to` 1.34 to 1.35 alone,
0.61 to 0.63 with `inPop`). `saomGOF` and `saomPath` look at one
network at a time (`network=disliked`). The 22 authors are the few who
stayed in the field for three decades, not a sample of it; [Do authors
take up the topics of those they
cite?](#do-authors-take-up-the-topics-of-those-they-cite-advanced) lets
their topics co-evolve with a one-mode network among them.

## Do authors take up the topics of those they cite? [Advanced]{.level}

**You have** a network among people and a two-mode network from them to
things they use, such as topics, products or clubs, both at several
times. **You want** to know whether each shapes the other: do people
cite (or befriend) those who share their topics, and take up the
topics of those they cite?

::: ingredients
**Ingredients:** `vis-papers.gdf` · `vis-papers-nodes.csv` · `vis-paper-authors.csv` · `vis-paper-keywords.csv` · `saom` (`Network`, `net=`, `bipartite=`)
:::

Take the 22 authors of the visualization papers who published before
2000, in the 2000s and since 2010, as in [Do people come to dislike
whom their friends
dislike?](#do-people-come-to-dislike-whom-their-friends-dislike-advanced).
Two networks, both built for this recipe from the papers of each
period: *cited*, from an author to each of the 22 whose papers one of
hers cites (citations come from `vis-papers.gdf`, citing paper first),
and *topic*, from an author to each of ten graph-drawing topics her
papers carry.

```python
import csv
period = {r["Id"]: (int(r["year"]) >= 2000) + (int(r["year"]) >= 2010) for r in csv.DictReader(open("vis-papers-nodes.csv"))}
writers, spans = {}, {}
for r in csv.DictReader(open("vis-paper-authors.csv")):
    writers.setdefault(r["paper"], []).append(r["author"])
    spans.setdefault(r["author"], set()).add(period[r["paper"]])
stayers = [a for a in spans if len(spans[a]) == 3]
topics = ["network visualization", "graph layout", "graph layout algorithms", "planar graphs", "graph drawing algorithms", "force-directed layout", "large graph visualization", "straight-line drawings", "edge crossings", "crossing minimization"]
uses = set()
for r in csv.DictReader(open("vis-paper-keywords.csv")):
    for a in writers.get(r["paper"], []):
        if a in stayers and r["keyword"] in topics:
            uses.add((a, r["keyword"], period[r["paper"]]))
cites = set()
for line in open("vis-papers.gdf").read().split("edgedef>")[1].splitlines()[1:]:
    p, q = line.split(",")[:2]
    for a in writers.get(p, []):
        for b in writers.get(q, []):
            if a != b and a in stayers and b in stayers:
                cites.add((a, b, period[p]))
newGraph("authors")
addNodeField("kind", VARCHAR, "author");
addEdgeField("cited", BOOLEAN, false);
addEdgeField("topic", BOOLEAN, false);
for a in stayers:
    addNode(a)
for t in topics:
    addNode(t, kind="topic")
for k in range(3):
    remove(list(g.edges));
    for a, b, p in cites:
        if p == k:
            addDirectedEdge(a, b, cited=true)
    for a, t, p in uses:
        if p == k:
            addDirectedEdge(a, t, topic=true)
    saveState("p%d" % k)
```

`bipartite=kind` says which nodes are authors. With `Network(...)`
terms, each network is two-mode if its ties run from authors to topics
and one-mode among the authors if they don't. Two cross effects ask
the question. `fromW` on the citations: is an author more likely to
cite one who shares her topics? `to` on the topics: is she more likely
to take up a topic used by authors she cites?

```python
s = saom(outdegree + recip + transTrip + fromW + Network(topic, outdegree + inPopSqrt + to), waves=["p0", "p1", "p2"], net=cited, bipartite=kind, seed=1)
s
```

The periods have 74, 113 and 116 citation ties and 53, 60 and 52 topic
ties. The fit takes about 3 seconds (overall ratio 0.18). Citations
changed a lot between the 2000s and the 2010s (a rate of 12 against 6
before). Then:

- Topics follow citations. `topic: to` is 0.38 (s.e. 0.11), more than
  three standard errors: each author she cites who uses a topic makes
  her about e^0.38^ ≈ 1.5 times as likely to take it up.
- Citations don't clearly follow topics. `fromW` is 0.55 (s.e. 0.41),
  positive but within 1.5 standard errors.
- Once citations are in, popular topics draw no more than others
  (`inPopSqrt` 0.02, s.e. 0.21), unlike in the topics-only model of the
  other recipe (0.40). Some of what looked like a topic's popularity
  was authors following those they cite.

**How it works.** The second mode (the topics) never acts: only authors
get chances to change a tie, in each network at its own rate. The
citation network is constrained to authors, the topic network to ties
from authors to topics. Cross effects between a one-mode and a two-mode
network follow RSiena's manual (section 6.5): `fromW` and `outActIntn`
of the two-mode network on the one-mode one, `to` and `outActIntn` of
the one-mode network on the two-mode one.

**Variations.** `egoX(...)` of an author field and `altX(...)` of a
topic field work on the two-mode network as before. `saomGOF(s,
network=topic)` checks the topics (the authors' outdegrees and the
topics' indegrees); without `network=` it checks the citations among
the authors.

**Pitfalls.** These networks are aggregates over a decade, not
snapshots; a SAOM treats each as the state at one moment, which is a
stretch. A citation tie means any paper of one cites any paper of the
other within this collection, so co-authors who cite their own joint
work become citation ties between each other. Seeds 2 to 4 give `to`
0.38 (s.e. 0.10) and `fromW` 0.51 to 0.53. `structural=` doesn't work
with `bipartite=` yet.

## Does the estimate depend on the method? (SAOM by maximum likelihood and Bayes) [Advanced]{.level}

**You have** a SAOM fitted by the method of moments. **You want** a
second opinion from a method that uses more of the data, or a posterior
distribution, or effects that vary from one group to the next.

::: ingredients
**Ingredients:** `sampson.gdf` · `loadStatnetData` · `saveState` · `saom` (`method="ml"`, `method="bayes"`, `random=`)
:::

`saom` normally fits by the method of moments: it matches a few counts
(ties, returned ties, transitive triplets) between simulated and
observed waves. Maximum likelihood (Snijders, Koskinen and Schweinberger
2010) instead asks which estimates make the observed waves most
probable. Nobody saw the sequence of changes between two waves, so it
samples sequences that lead from one wave to the next and averages over
them. It is slower, but usually gives smaller standard errors. Sampson's
monks again, saved as in [Is reciprocity or transitivity driving
change?](#is-reciprocity-or-transitivity-driving-change-advanced):

```python
makeFromGDF("sampson.gdf")
saveState("all")
for k, wave in enumerate([like1, like2, like3], 1):
    loadState("all")
    remove(wave == false);
    saveState("w%d" % k)
```

```python
m = saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="ml", seed=1)
m
```

It takes 7 or 8 seconds, against under one for the method of moments,
and the overall maximum convergence ratio is 0.13. The estimates are
close to that recipe's: `recip` 1.35 (s.e. 0.26) against 1.27 (0.27),
`transTrip` 0.34 (0.10) against 0.27 (0.11), `outdegree` −1.65 against
−1.48. Each difference is under one standard error, so the two methods
tell the same story. The note under the table reports how well the
sampled sequences mixed: the largest autocorrelation of the scores is
0.22; above 0.4, raise `mult=` (proposals per draw, default 5).

A Bayesian fit (Koskinen and Snijders 2007) gives a distribution for
each effect instead of an estimate and a standard error. It samples the
sequences and the effects together:

```python
b = saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="bayes", phase3=300, seed=1)
b
```

`phase3=300` keeps 300 draws after a warm-up, in about 2 seconds. The
posterior means are `recip` 1.34 (s.d. 0.29) and `transTrip` 0.34
(0.10), near the maximum likelihood estimates, as they should be with a
wide prior (normal, mean 0, s.d. 10, on each effect). The 95% intervals
read directly: `recip` lies between 0.79 and 1.88 with probability 0.95
given the data and the prior, `transTrip` between 0.16 and 0.57.
`b.draws` holds every draw, to plot or summarize as you like. 300 draws
whose autocorrelation is 0.62 are few: use the default 1000 or more
before reporting an interval.

The Bayesian fit does one thing the others can't: with several groups,
`random=` lets an effect differ from group to group, each group's value
drawn from a normal distribution whose mean and spread are estimated
too (Koskinen, Caimo and Lomi 2015). The four Dutch schools of [Do many
schools tell the same
story?](#do-many-schools-tell-the-same-story-advanced), with reciprocity
free to vary:

```python
for c in ["3401", "3403", "3404", "3406"]:
    loadStatnetData("N" + c);
    saveState(c + "a")
    loadStatnetData("HN" + c);
    saveState(c + "b")
classrooms = [["3401a", "3401b"], ["3403a", "3403b"], ["3404a", "3404b"], ["3406a", "3406b"]]
r = saom(outdegree + recip + transTrip, waves=classrooms, method="bayes", random=["recip"], phase3=300, seed=1)
r
```

This takes about 40 seconds. The printed `recip`, 1.77 (s.d. 0.26), is
the mean across schools; the between-school s.d. is 0.39, with a 95%
interval from 0.19 to 0.80. `r.random["recip"]` holds each school's
draws, one column per school:

```python
[dict(school=w[0][:4], recip=round(r.random["recip"][:, k].mean(), 2)) for k, w in enumerate(classrooms)] >> table
```

The schools come out at 1.42, 2.24, 1.66 and 1.75. Fitted one at a
time, in that recipe, they gave 1.59, 2.62, 2.12 and 1.53. School 3403
still has the highest value but is pulled toward the others, as a
random effect does to a group that says little on its own. The values
aren't simply the separate fits shrunk toward the mean, though: here
`outdegree` and `transTrip` are shared, and each school's reciprocity
adjusts to those common values.

**How it works.** For maximum likelihood, each period's unobserved
changes are a chain of ministeps; Metropolis-Hastings proposals insert,
delete or reorder steps while keeping both ends fixed, and
Robbins-Monro steps solve "expected score = 0". Standard errors come
from the observed information. The Bayesian fit alternates moving the
chains with drawing the rates (flat priors) and the effects (normal
priors); with `random=`, it also draws each group's value and the mean
and spread across groups, under the conjugate prior of RSiena's manual.

**Variations.** `prior=1` makes every effect's prior normal with s.d. 1
instead of 10; `prior={"transTrip": [0, 1]}` sets one (mean and s.d.).
Maximum likelihood and Bayes take one network with a behaviour, missing
and structural values, actors absent for whole periods,
`rate(egoX(...))` and groups.

**Pitfalls.** Neither takes several networks or behaviours, two-mode
networks, a continuous behaviour, `test(...)`, or actors who join or
leave partway through a period yet. With a behaviour they are slow:
on the fifty Glasgow girls, a maximum likelihood fit of the drinking
model takes several minutes. With four schools the between-school
s.d. leans on its prior (a guess of 0.1 for the variance, about 0.3 for
the s.d.): an interval that excludes 0 here is not evidence that the
schools differ. Use `saomMeta` for that question, or more groups.

## Count a pattern only where it matters (ERGM operators) [Advanced]{.level}

**You have** an ERGM term that counts something across the whole network.
**You want** it counted only in one part: ties among one group, triangles
outside a clique, reciprocated pairs only.

::: ingredients
**Ingredients:** `sampson.gdf` · `ergmStats` · `ergm`
:::

*Operator terms* take other terms and change where they count. These steps
follow statnet's workshop on them, on Sampson's monks (a tie is one monk
naming another among those he liked most, at any of the three times;
`group` is the faction Sampson saw):

```python
makeFromGDF("sampson.gdf")
ergmStats(nodematch(group) + F(edges, nodefactor(group, levels="Turks") == 2) + F(ttriple, not nodefactor(cloisterville)) + Symmetrize(edges, "strong"))
```

- `nodematch(group)`: 63 of the 88 ties stay within a faction.
- `F(term, filter)` counts the term only on pairs that pass the filter.
  `nodefactor(group, levels="Turks") == 2` keeps pairs where both monks
  are Turks: 30 ties.
- `not nodefactor(cloisterville)` keeps pairs where neither came from the
  minor seminary at Cloisterville; 12 transitive triples lie entirely among
  them.
- `Symmetrize(term, rule)` counts the term on an undirected version of the
  network. `"strong"` keeps a tie only if both monks named each other: 28
  pairs. `"weak"` keeps it if either did, and `"upper"` and `"lower"` use
  one direction.

Now a model. Is reciprocity different among the Turks? `S(terms, nodes)`
counts terms on the subgraph of the nodes that pass a test:

```python
t = ergm(edges + mutual + S(edges + mutual, group == "Turks"))
t
```

Overall, a returned tie raises the log-odds by 2.45. Among the Turks, ties
are far more likely (+2.88), but returning one adds less: −2.20 on top
of 2.45, about 0.25 in all (p = 0.07 for the difference). The Turks liked
each other so widely that a tie in one direction says little about the
other.

**How it works.** An operator builds a new term from old ones. `F` and
`S` run the inner term on a smaller network: the ties on pairs that pass
the filter, or the ties among the chosen nodes. `Symmetrize` runs it on
an undirected network made from the directed one. The change statistics
come from the inner term on that network, so any term works inside, and
dyad-dependent ones are fitted by MCMC as usual.

**Variations.** `a:b` multiplies two dyad-independent terms (statnet's
interaction): `nodeofactor(group):nodeifactor(group)` gives a statistic
for each pair of factions; `a*b` is `a + b + a:b`. `Sum(edges + mutual,
"label")` adds terms into one statistic. Field expressions work as
covariates: `nodecov(wealth^2)` on the Florentine families tests whether
the wealth effect levels off (it doesn't detectably: −0.00004, p = 0.68, with the Pucci added as
in [Which ERGM fits better?](#which-ergm-fits-better-and-can-i-trust-it-advanced)),
and `nodefactor(wealth > 50)` splits rich from poor. In a string formula,
statnet's spellings work too: `'F(~edges, ~!nodefactor(~group != "Turks"))'`.
In code, write `not` for R's `!`.

**Pitfalls.** The filter in `F` must be a dyad-independent term
(`nodematch`, `nodefactor`, `absdiff`, a comparison of one). Interactions
take dyad-independent terms only. Inside a model call, `:` means
interaction; slices like `x[1:3]` are unaffected.

**See also.** [Is it homophily, or just friends of friends?
(ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced) and
[How do ties form, and how long do they last?
(TERGM)](#how-do-ties-form-and-how-long-do-they-last-tergm-advanced).

## How sure are we about an ERGM? (Bayesian ERGM) [Advanced]{.level}

**You have** a small network and an ERGM. **You want** to know not just
the best estimate of each coefficient but the range of values the data
allow, without leaning on large-sample approximations.

::: ingredients
**Ingredients:** `florentine.gdf` · `bergm` · `ergmDiagnostics` · `ergmGOF`
:::

Fifteen families and twenty marriages are not much data. A Bayesian fit
(Caimo and Friel 2011, statnet's Bergm) gives a whole distribution for
each coefficient, a *posterior*, from a prior (by default a wide normal
around 0) and the data:

```python
makeFromGDF("florentine.gdf")
b = bergm(edges + gwesp(0.5), iterations=300, seed=1)
b
```

The posterior mean for `edges` is −1.45, with 95% of the posterior
between −2.15 and −0.88. For `gwesp` it is −0.06, between −0.49 and
0.37: the marriages give no sign of a pull toward triangles, either way.
`ergm` gives nearly the same point estimates (−1.45 and 0.02); what
`bergm` adds is a range that doesn't assume a large sample.

```python
ergmDiagnostics(b)
ergmGOF(b)
```

`ergmDiagnostics` draws each chain's trace and the posterior densities:
the chains should overlap and wander without trend. `ergmGOF` simulates
each network from a different posterior draw, so its ranges carry the
uncertainty in the coefficients too.

**How it works.** The likelihood of an ERGM can't be computed, so
ordinary Bayesian samplers can't be used. The *exchange algorithm*
proposes new coefficients, simulates a network from them, and accepts
or rejects by comparing that network's statistics with the observed
ones; the unknown constants cancel. Several chains help each other
propose (adaptive direction sampling). An acceptance rate of about 0.2
is healthy.

**Variations.** `priorMean=[-1, 0]` and `priorSD=[2, 1]` set an
informative prior. `iterations=1000` (the default) gives smoother
posteriors and still takes about a second here. `simulateERGM(b)` simulates at
the posterior mean.

**Pitfalls.** It is slower than `ergm`, since each step simulates a
network, and on larger networks it can take minutes. Curved terms
with an estimated decay and offsets aren't supported yet. Check the
trace plots before reading the numbers.

## When people rank each other (rank ERGM) [Advanced]{.level}

**You have** rankings: each person put everyone else in order. **You
want** to know what shapes the orders: do people rank the same way as
each other, and do they rank those who rank them highly?

::: ingredients
**Ingredients:** `newcomb.gdf` · `ergmStats` · `ergm(reference="CompleteOrder")`
:::

Newcomb (1961) housed 17 men who had not met in a university house and
had each rank all the others every week. `newcomb.gdf` holds the ranks
as edge fields `rank0` (week 0) to `rank15`, with 1 the first choice.
statnet's ergm.rank (Krivitsky and Butts 2017) models a whole set of
rankings. It reads higher values as preferred, so turn the ranks round
first:

```python
makeFromGDF("newcomb.gdf")
Edge.pref = 0
for e in g.edges:
    e.pref = 17 - e.rank0
ergmStats(rank.deference + rank.nonconformity("localAND"), response=pref)
```

`rank.deference` counts *unreturned* preference: i ranks j above k, but j
ranks k above i. There are 844 such triples in week 0.
`rank.nonconformity("localAND")` counts disagreement with people one
likes: i ranks j above k, while l, whom i ranks above both, puts k
above j. There are 4305. Fit them:

```python
r0 = ergm(rank.deference + rank.nonconformity("localAND"), response=pref, reference="CompleteOrder")
r0
```

Both are negative (−0.17 and −0.020). Already in the first week, the men
tended to rank highly those who ranked them highly, and to agree with
the men they liked about everyone else.

**How it works.** `reference="CompleteOrder"` says each person's values
are a complete ranking. The fit samples other rankings by swapping two
people in one person's order, and finds the coefficients under which
the observed rankings are typical.

**Variations.** Week 1 with week 0 as a baseline: set `e.pref1 = 17 -
e.rank1` and add `rank.inconsistency(pref)`, which counts the pairs whose
order changed. `rank.edgecov` and `rank.nodeicov` bring in covariates.
`rank.nonconformity("all")`, `"local1"`, `"local2"` and
`"thresholds"` are other ways of counting disagreement.

**Pitfalls.** Each person must rank everyone (a complete order). The
fit takes about a second for 17 people and grows quickly with
size.

## Is this pattern more than chance? [Intermediate]{.level}

**You have** a pattern: ties stay within groups, teachers talk to
teachers, some grades are busier. **You want** a p-value that doesn't
pretend ties are independent observations.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `blockDensity` · `joinCounts` · `autocorrelation` · `nodeAnova` · `nodeTTest` · `permutationTest`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
blockDensity(grade, permutations=200) >> table
joinCounts(role, permutations=200)
autocorrelation(grade, permutations=200)
nodeAnova(degree, grade, permutations=200)
nodeTTest(degree, role, permutations=200)
permutationTest("modularity", room, permutations=200)
```

**How it works.** Two ties of one busy pupil, or two pupils in one tight
class, carry much the same information, so the textbook formulas give
p-values that are far too small. These commands, like UCINET's, shuffle
the labels among the people instead (200 times here; 1,000 by default) and
ask how often chance does as well as the data. Each prints the null mean,
the 95% range of the shuffled values and p.

- `blockDensity(grade)` prints the density of ties within and between
  grades: 0.30 within, 0.008 between (p = 0.01: no shuffle came close).
- `joinCounts(role)` sets each pair of values' ties beside the number
  expected by chance. Teachers have 12 ties among themselves where 2.9 are
  expected, four times as many. Pupil–teacher ties are a little below
  chance (135 against 160), but p = 0.26: no evidence either way.
- `autocorrelation(grade)` gives Moran's I (0.87, far above its expected
  −0.004) and Geary's C (0.07, far below 1): pupils in contact are nearly
  always in the same grade.
- `nodeAnova(degree, grade)` asks whether grades differ in their number of
  contacts: F = 2.4 and r² = 0.04, p = 0.055, borderline.
  `nodeTTest(degree, role)` finds no difference between pupils and
  teachers (16.6 against 15.9, p = 0.66).
- `permutationTest("modularity", room)` tests a grouping's modularity (or
  `"assortativity"`, `"eiIndex"`) against the same values shuffled: 0.80
  for the classes, against a null mean near 0.

**Variations.** When several attributes might explain a number, such as
how often a person is asked for advice, `nodeRegression` fits them
together, with p-values from the same shuffling:

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "advice", "advice")
nodeRegression(indegree, [seniority, age], permutations=200)
```

In Lazega's law firm, each year with the firm brings about half an extra
attorney asking for advice (0.54, p = 0.005), while age, once seniority
is known, adds nothing (p = 0.55). The two explain 30% of the variation
(R² 0.30). Use it instead of `nodeTTest` or `nodeAnova` when the
explanations are numbers, or when there is more than one.

**Pitfalls.** The smallest p a test can show is about 1 / permutations:
p = 0.01 from 200 shuffles means "none did as well", so use the default
1,000 or more for a finer p in a report. `seed=` makes a run repeatable.
Shuffling labels tests against "the same network, groups at random", not
against a model of how ties form; for that, see the ERGM recipe above.

## Do people resemble their contacts beyond their attributes? [Advanced]{.level}

**You have** a number for each node and some attributes that might explain
it. **You want** to know whether the network matters too: whether a node's
value tracks its contacts' values once the attributes are accounted for.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `networkRegression` · `nodeRegression`
:::

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "friends", "friends")
networkRegression(seniority, [age]);
networkRegression(seniority, [age], model="error");
```

**How it works.** Ordinary regression treats the 69 lawyers as independent.
The network lag model adds a term for each lawyer's friends: the average
seniority of the colleagues a lawyer names as friends, weighted by rho.
Older lawyers have been at the firm longer (0.56 years of seniority per
year of age, p < 0.001). Beyond age, friends' seniority counts too:
rho = 0.46 (se 0.10, p < 0.001), and the likelihood-ratio test against
plain regression gives 19.1 (p < 0.001). With friends in the model, the age
coefficient shrinks from 0.75 in `nodeRegression(seniority, [age])` to 0.56.
`model="error"` instead puts the friendship effect in the errors
(lambda = 0.76, p < 0.001). It fits worse than the lag model
(AIC 436.6 against 428.0).

The friendship effect could instead run through the errors of
colleagues who work cases together. `model="both"` fits both at once, with
a second network for the errors:

```python
use("main")
subgraph(relation == "cowork", "cowork")
use("friends")
networkRegression(seniority, [age], model="both", errors="cowork");
```

rho stays at 0.50 (se 0.10); lambda for co-workers is −0.50 with a large
standard error (0.46, p = 0.28), and the fit is no better than the lag
model alone (AIC 428.9). Friends, not co-workers, carry the resemblance.

A yes/no outcome needs a logistic model. Who has made partner?

```python
addNodeField("partner", INTEGER, 0)
(status == "partner").partner = 1
nodeRegression(partner, [seniority, age], logistic=true);
```

Each year at the firm nearly doubles the odds of being a partner (odds
ratio 1.96, p < 0.001); age adds nothing once seniority is known
(p = 0.19). The coefficients, standard errors and odds ratios are those
R's `glm` and SAS's PROC LOGISTIC give.

**Pitfalls.** Nobody's friends make them senior. Rho here measures
resemblance: lawyers befriend those from their own cohort, partners
befriend partners. The model cannot tell influence from that kind of
selection; only data over time can. The friendship ties are directed, so
each lawyer is compared with the friends they name. With one network for both,
rho and lambda are hard to separate; give `errors=` a different relation.

**See also.** [Do like link to like?](#do-like-link-to-like-basic) (its
variations fit `nodeRegression`, which ignores the ties).

## Is the network itself unusual? (CUG tests) [Intermediate]{.level}

**You have** a statistic of the whole network: its clustering, its
centralization, its E-I index. **You want** to know whether it is high
for a network of this size, or only what any network like it would show.

::: ingredients
**Ingredients:** `karate.gdf` · `cugTest` · `sampson.gdf` · `makeUMAN`
:::

```python
makeFromGDF("karate.gdf")
cugTest("transitivity")
cugTest("eiIndex", field=club)
```

**How it works.** A conditional uniform graph (CUG) test draws random
networks that keep some features of the real one, 200 of each by default,
and asks how often they match the real value. The `density` model keeps
the number of ties and places them at random; the `degrees` model keeps
every member's number of ties and rewires them. The karate club's
transitivity, 0.26, is far above the random networks with the same
density (mean 0.13, p = 0.005), but not above those with the same degrees
(mean 0.22, p = 0.12). Most of its clustering comes from a few members
having many ties. Its E-I index, −0.72, is far below both models (about
0.03): ties stay inside each faction, and degrees don't explain that.

**Variations.** `measure=` takes `"clustering"`, `"reciprocity"`,
`"degreeAssortativity"`, `"averagePathLength"`, `"diameter"`,
`"components"` and `"centralization"`, or with `field=`, `"eiIndex"` and
`"assortativity"`. A function of a networkx graph works too:
`cugTest(lambda G: max(dict(G.degree()).values()))`.

A directed network has one more thing to hold fixed: how many pairs
are mutual, one-way and empty (the dyad census). `makeUMAN` draws
random networks with exactly those counts, as sna's `rguman` does. Is
the closure among Sampson's monks at the last time more than their
reciprocity gives?

```python
makeFromGDF("sampson.gdf")
remove(like3 == false);
census = dyadCensus()
observed = transitivity(directed=true)
null = []
for k in range(200):
    makeUMAN(18, census["mutual"], census["asymmetric"], census["null"], exact=true, seed=k, layout=false)
    null.append(transitivity(directed=true))
{"mutual pairs": census["mutual"], "one-way pairs": census["asymmetric"], "empty pairs": census["null"],
 "transitivity": round(observed, 2), "random mean": round(sum(null) / 200, 2),
 "random at least as high": sum(x >= observed for x in null)} >> table
```

Of the 153 pairs, 15 are mutual, 26 one-way and 112 empty. Of the
monks' two-step paths (A names B, B names C), 35% close (A names C).
The random networks with the same census close 18% on average, about
the density (56 of 306 possible ties), and none of the 200 reach 35%
(p < 0.005). Reciprocity doesn't explain the closure. The loop leaves
the last random network on screen; load the data again to go on. The
loop shows what happens inside; `cugTest("transitivity", models=["man"])`
runs the same test in one line (random mean 0.17, p = 0.005), and the
statistics book's [*Is that a lot, when ties have a direction?*](GUESS-for-statistics.html#is-that-a-lot-when-ties-have-a-direction-intermediate)
shows how the answer can turn round once the census is held fixed.

**Pitfalls.** A model can't test what it holds fixed.
`cugTest("centralization")` gives p = 1 under the `degrees` model,
because degree centralization depends on degrees alone. And a CUG test
asks about the whole network. For an attribute's pattern on a fixed
network, shuffle the attribute instead with `permutationTest` (above).

**See also.** [Is this pattern more than chance?](#is-this-pattern-more-than-chance-intermediate) and [*Kitchen: Compare with a random network*](GUESS-for-core.html#compare-with-a-random-network-intermediate).

## Does one relation predict another? (QAP) [Advanced]{.level}

**You have** two or more relations among the same people: minutes of
contact, being in the same class, being in the same grade. **You want** to
correlate them, or regress one on the others, with honest p-values.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `qapCorrelation` · `qapRegression`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
qapCorrelation(weight, (room, "same"), permutations=200)
qapRegression(weight, [(room, "same"), (grade, "same"), (grade, "difference")], permutations=200)
qapRegression("edges", [(room, "same"), (grade, "same")], logistic=true, permutations=100)
```

**How it works.** A *relation* has a value for every pair of people:
an edge field (`weight`, 0 where there is no tie), `"edges"` (1 for a tie),
another graph of the session by name, or a node field turned into pairs:
`(room, "same")` is 1 when both are in the same class, `(grade,
"difference")` the gap between their grades, and `"sender"` and
`"receiver"` the value of one end, for directed ties.

QAP (Krackhardt) correlates two relations, then relabels the people of one
at random many times, which keeps every row and column of each relation
intact and so keeps the dependence among ties. Minutes of contact
correlate 0.49 with sharing a class (p = 0.01).

`qapRegression` (MR-QAP) gives the coefficients, standardized
coefficients and R². Over the 32,640 pairs, sharing a class adds 13.8
minutes of contact a day; sharing only a grade adds about one; how many
grades apart two pupils are adds nothing once those are known (p = 0.53).
The predictors overlap (classmates are always grade-mates), which is why
it uses Dekker, Krackhardt and Snijders' double semi-partialling by
default. `logistic=true` models whether there is any contact at all and
gives odds ratios: 11.8 for the same class, 10.8 for the same grade.

**Variations.** `qapCorrelation("edges", "wave2")` compares this graph's
ties with those of a graph named `wave2`, matching people by name: did
this year's friendships predict next year's? `method="y"` permutes the
dependent relation instead.

**Pitfalls.** QAP's p-values answer "could this association arise with
these structures, labels at random?" They don't make the regression a
model of how ties form, and with tens of thousands of pairs even tiny
effects are significant: judge them by the coefficients.

## Advice, work and friendship: kinds of tie compared [Intermediate]{.level}

**You have** several kinds of tie among the same people, stored as one
network with an edge field saying which kind each tie is. **You want** to
know how far the kinds go together: do people ask advice of the people
they work with, and are they friends with them too?

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `layerStats`
:::

```python
makeFromGDF("org-lawfirm.gdf")
frLayout()
r = layerStats(relation)
office >> color
(multiplexity < 3).visible = false
(relation != "cowork").visible = false      # one drawn edge per tie
```

![The law firm's attorneys colored by office, showing only the pairs tied by advice, work and friendship at once](img/sna-layers.png)

**How it works.** Lazega asked the 71 attorneys of a law firm whom they
go to for advice, whom they work with, and whom they see socially. The
file holds all three as edges, with the kind in `relation`.
`layerStats(relation)` treats each kind as a *layer* and, ignoring
direction, counts the pairs tied in each: 717 for advice, 726 for work and
399 for friendship (among 69 attorneys; two have no friends in the firm).

The second table compares the layers two at a time. The *edge overlap* is
the share of pairs tied in either layer that are tied in both. Advice and
work overlap most (0.55), then advice and friendship (0.37), then work and
friendship (0.29). To judge these, ask what chance would give: there are
2,485 pairs of attorneys, so if the 717 advice pairs and the 726 work pairs
were scattered independently, about 717 × 726 / 2,485 ≈ 209 pairs would
be in both and the overlap would be 0.17. Friendship with either would
overlap about 0.12. Every pair of layers overlaps two to three times as
much as chance. The *degree correlation* asks whether an attorney with
many ties of one kind has many of the other: +0.76 for advice and work.

`layerStats` also adds three fields. `multiplexity` on each edge counts
the layers its pair is tied in: of the 1,008 tied pairs, 400 are tied one
way, 382 two ways and 226 all three. The picture keeps only those 226,
and they mostly stay within an office: 203 of them (90%), against 73% of
all tied pairs. `layercount` on each node counts its layers, and
`participation` is 0 when all of a node's ties are in one layer and 1 when
they are spread evenly. Here it is high for everyone (mean 0.93); the
lowest, 0.72, are the two Providence associates with no friends in the
firm.

**Variations.** To study one layer on its own, take it as a subgraph:
`subgraph(relation == "advice", "advice")`, as in [Groups made of ties and traits](#groups-made-of-ties-and-traits-advanced).
`order=["friends", "advice", "cowork"]` sets the order of the layers in
the tables.

**Pitfalls.** The overlap counts pairs, not directions: if A asks B for
advice and B calls A a friend, the pair counts as tied in both. Dense
layers overlap more by chance than sparse ones, so compare an overlap with
what chance would give for those two layers, as above, not with the
overlap of a different pair.

**See also.** [Does one relation predict another? (QAP)](#does-one-relation-predict-another-qap-advanced), for p-values on how strongly one relation goes with another.

## Which attributes and ties go together? (entropy analysis) [Advanced]{.level}

**You have** several kinds of tie and several attributes for the same
people. **You want** to see at a glance which of them depend on which,
and to test whether a dependence survives once a third variable is
taken into account.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `dyadVariables` · `entropies` · `associationGraph` · `divergenceTest`
:::

Frank and Shafie (2016) proposed treating everything as categorical
variables on the *pairs* of people and measuring their dependence by
entropy, as R's netropy package does. Each pair of lawyers gets the
pair of their statuses ("partner,associate"), genders, offices and
practices, and, for each relation, a code for the tie between them:
none, one way, the other way, or both.

```python
makeFromGDF("org-lawfirm.gdf")
d = dyadVariables([status, gender, office, practice], ties=relation)
entropies(data=d, measure="joint")
```

**How it works.** The 71 lawyers make 2,485 pairs, so `d` is a table of
2,485 rows and seven variables. A variable's *entropy* H, in bits, is
how uncertain its value is: friendship, absent from most pairs, has
0.88 bits; the pair of offices, spread over nine combinations, 2.24.
The *joint entropy* of two variables, J(X, Y) = H(X) + H(Y) − H(X, Y),
is the information they share (what statisticians call mutual
information): 0 for independent variables, and the more one tells about
the other, the larger. `measure="joint"` puts each variable's own
entropy on the diagonal and J off it. The largest is advice with
cowork, 0.28 bits, then friendship with advice, 0.18, and status with
gender, 0.17 (most partners are men, so a pair's statuses say something
about its genders). The office pair shares about 0.08 to 0.10 with each
kind of tie; gender shares almost nothing with any (0.01 to 0.016).

To see the whole pattern at once, draw the variables as a graph with an
edge wherever J is above a cutoff:

```python
associationGraph(data=d, cutoff=0.05)
entropy >> size(20, 50)
name >> label
```

It opens in a new tab: 11 of the 21 pairs pass. The three relations
form a triangle; office and practice tie into it; status ties to
office and to advice; and gender hangs off status alone. Each node's
size is its entropy, each edge's width its J. A path through a
variable suggests that the ends depend on each other through it. Test
that directly with a *divergence test*: friendship and practice are
dependent on their own, but are they once office is known?

```python
divergenceTest("friends", "practice", data=d)
divergenceTest("friends", "practice", given="office", data=d)
```

On their own they are (chi-squared 43.8 on 9 degrees of freedom, far
above the critical 17.5). Given the pair's offices they are not: 85.2
on 81, below the critical 106.5, p = 0.35. Lawyers of the same practice
are friends more often mostly because practices cluster by office. The
statistic is 2nD ln 2, where n is the number of pairs and D the
divergence from independence in bits; netropy rejects when it exceeds
df + √(8 df), roughly the 95th percentile of a chi-squared, and GUESS
gives the exact chi-squared p-value beside it. (When the two disagree,
as they can near the edge, prefer the p-value.)

The same test on advice and gender shows the limit of a cutoff:
`divergenceTest("advice", "gender", given="status", data=d)` rejects
independence (p = 0.011), though gender and advice shared too little to
be joined in the graph. With 2,485 pairs, a test finds dependences far
smaller than any cutoff worth drawing.

**Variations.** `predictionPower("friends", data=d)` gives, for each
pair of the other variables, how uncertain friendship remains once both
are known: advice with office leaves the least (0.66 bits, from 0.88).
`entropies(data=d)` lists H(X, Y) and names any *redundant* variable,
one that is a function of another and can be dropped.
`triadVariables` does the same for every three lawyers, for patterns
such as transitivity, but its table grows as n³/6 (57,155 rows here).

**Pitfalls.** The tests treat the 2,485 pairs as independent
observations, which they aren't: every pair involving one sociable
lawyer shares that lawyer. Read the p-values as rough. Conditioning on
a variable with many values multiplies the degrees of freedom (81
above), and with sparse cells the chi-squared approximation suffers;
condition on one or two variables at a time. Numeric attributes such as
seniority must be cut into a few classes first.

**See also.** [Advice, work and friendship: kinds of tie compared](#advice-work-and-friendship-kinds-of-tie-compared-intermediate) and [Does one relation predict another? (QAP)](#does-one-relation-predict-another-qap-advanced).


## Reciprocity, triads and status [Intermediate]{.level}

**You have** directed ties (advice, citation, links). **You want** to know
how often they're returned and whether they form a hierarchy.

```python
makeFromGDF("adamic-glance.gdf")
reciprocity()
mutualEdges().color = red
triadCensus()
{"top authorities": highest(authority, 3), "top hubs": highest(hub, 3)} >> table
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
highest(rank, 3) >> table(rank)   # the top: BlogJohnKerry, JuanCole, Wonkette
```

Raw counts mostly reflect how many ties each blog has. To see which triads
are more or less common than chance, compare them with random networks.
`trials=20` builds 20 of them and gives each type a z-score. `panel=true`
draws the 16 types in a gallery, red where a type is far commoner than
chance and blue where it's rarer:

```python
triadCensus(trials=20, null="man", panel=true)
```

`null="man"` keeps the numbers of mutual, one-way and unlinked pairs, so
reciprocity can't explain what's left. Given how often these blogs link
back, transitive triads are still far commoner than chance (030T, z +10.5)
and cycles rarer (030C, z −8.0): the pecking order isn't a side effect of
reciprocity. The default, `null="degree"`, keeps each blog's in- and
out-degree instead, so hubs can't explain the result.

**Pitfalls.** The default null swaps links to keep degrees but doesn't keep
mutual pairs. In a network as reciprocal as this one, every triad type with
a mutual pair then looks far commoner than chance (102, z +32). Use
`null="man"` when reciprocity is high. On an undirected network,
`triadCensus` shows only the four types that can occur there: empty, one
edge, open triad and triangle.

**See also.** [Friends and enemies](#friends-and-enemies-intermediate) and [*Software: Draw the layers*](GUESS-for-software.html#draw-the-layers-basic).

## Is the hierarchy really a hierarchy? [Intermediate]{.level}

**You have** directed ties that are supposed to run one way: reporting
lines, advice up a chain. **You want** to measure how far they depart from
a pure hierarchy, and in what way.

::: ingredients
**Ingredients:** `krackhardt` · `cyclicity` · `transitivity` · `reciprocity`
:::

```python
for who in ["ceo", "ops", "sales", "ann", "bob", "cat", "dan"]:
    addNode(who)
for boss, staff in [("ceo", "ops"), ("ceo", "sales"), ("ops", "ann"), ("ops", "bob"), ("sales", "cat"), ("sales", "dan")]:
    addDirectedEdge(boss, staff)
krackhardt()
addDirectedEdge("ann", "ceo")             # straight to the top
addDirectedEdge("bob", "cat")             # across departments
krackhardt()
{"transitivity": transitivity(directed=true), "cyclicity": cyclicity()} >> table
```

**How it works.** Krackhardt (1994) defined a pure hierarchy as an
out-tree, every tie pointing from boss to subordinate, and scored four
ways of departing from it, each 1 for a tree:

- *connectedness*: the share of pairs joined at all;
- *hierarchy*: of the pairs where one reaches the other, the share where
  it doesn't go both ways (cycles lower it);
- *efficiency*: how few ties there are beyond the n − 1 a tree needs;
- *lubness*: the share of pairs with a single common boss above them.

The chart scores 1 on all four. Two informal ties, one from a staff member
to the CEO and one across departments, lower hierarchy to 0.83 (the CEO
now reaches `ann`, and she reaches him) and efficiency to 0.87. Of the
two-step paths i → j → k, none is closed forward by i → k
(`transitivity(directed=true)`) and 38% are closed backward by k → i
(`cyclicity()`): the new ties make loops, not shortcuts.

**Variations.** On the political blogs:

```python
makeFromGDF("adamic-glance.gdf")
krackhardt()["hierarchy"]                  # 0: everyone reaches everyone
{"of links": reciprocity(), "of pairs": reciprocity(method="dyad")} >> table   # 0.61 and 0.44
reciprocity(by=leaning)
{"transitivity": transitivity(directed=true), "cyclicity": cyclicity()} >> table   # 0.62 and 0.49
```

Hierarchy is 0: with this many returned links, every blog can reach every
other. The tilt toward a ranking found in the triad census shows instead
as directed transitivity (0.62) above cyclicity (0.49). Reciprocity has two
definitions: 61% of links are returned, but only 44% of linked pairs are
mutual, since a mutual pair has two links. `by=leaning` gives it within
each camp (conservatives 0.77, liberals 0.67), and `method="node"` stores
each blog's share in `reciprocated`.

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
name >> label
r = structuralBalance(sign)
camp >> color
(sign < 0).linestyle = "dashed"
r["frustrated"].color = red
{"balanced": r["balanced"], "unbalanced": r["unbalanced"]} >> table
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
into `count` groups, minimizing negative ties inside groups and positive
ties between, weighted by `alpha`:

```python
cl = signedClusters(3, alpha=0.8)
signed_class >> color
cl.error
```

With `alpha=0.8`, a negative tie inside a group costs four times as much as
a positive tie between groups. The best division now puts Gus on his own:
his friendship with Fay crosses groups (error 0.2), but neither of his
rivalries sits inside one. With two groups the error is 0.8.

`signedClusters` needs to be told how many groups to look for.
`spinglassClusters` (Reichardt and Bornholdt, with Traag and Bruggeman's
version for negative ties) chooses the number itself. Give it the signs
as `weight=`:

```python
spinglassClusters(weight=sign)
spinglass_class >> color
spinglassClusters(gamma=2, weight=sign)
```

It finds the same two camps as `structuralBalance`. A larger `gamma` asks
for smaller groups: with `gamma=2` it finds three, Ann, Bob and Cy; Dee
and Eve; Fay and Gus. Unlike `signedClusters(3)`, which left Gus alone,
it breaks up the Dee–Eve–Fay triangle to keep Gus with his friend Fay and
apart from his rival Dee. Use it when you don't know how many groups to
expect, or when the ties have strengths as well as signs (−3 for a feud,
−1 for a coolness). Forget `weight=sign` and every rivalry counts as a
friendship. Here that happens to give the same two camps, so the mistake
wouldn't show; check the weights before trusting the groups.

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

## How balanced is it, and who stands between the camps? [Intermediate]{.level}

**You have** a signed network that is not simply two hostile camps.
**You want** a number for how far it is from balance, groups that
allow for people on good terms with both sides, and a score for each
person's standing.

::: ingredients
**Ingredients:** `makeSignedIslands` · `balanceScore` · `signedClusters` · `signedBlockmodel` · `signedDegree` · `pnIndex`
:::

Build a network with a known answer: three groups of eight, friendly
inside (each pair tied with chance 0.7), with 16 hostile ties between
each two groups. Then make the third group mediators, by turning every
tie it has with the other two positive:

```python
makeSignedIslands(3, 8, 0.7, 16, seed=1)
for e in g.edges:
    if e.node1.island == 2 or e.node2.island == 2:
        e.sign = 1
(sign < 0).linestyle = "dashed"
[(m, round(balanceScore(m), 2)) for m in ["triangles", "walk", "frustration"]] >> table(columns=["method", "score"])
```

**How it works.** `makeSignedIslands` (signnet's
`sample_islands_signed`) stores the signs in the edge field `sign` and
each node's group in `island`. Of the 102 ties, 16 remain negative,
all between groups 0 and 1. `balanceScore` puts a number from 0 to 1 on
how balanced the network is, in three ways (Aref and Wilson 2018
compare them). `"triangles"` is the share of triangles with an even
number of negative ties: 0.94, since the mediators' triangles are
mostly all-positive. `"walk"` counts closed walks of every length,
balanced ones +1 and unbalanced ones −1, shorter walks weighing more
(Estrada and Benzi 2014): 0.33, much lower, because a mediator sits on
a great many long unbalanced cycles (friend of A, friend of B, and A and
B enemies). `"frustration"` is 1 − 2L/m, where L is the fewest ties
whose removal leaves two camps with friendship inside and enmity
between: here 16, so 0.69. The three disagree because they weigh
different things; quote the one that matches your question, and name
it.

Groups that are all hostile to each other can't hold this network.
`signedClusters(3)` (Doreian and Mrvar's partitioning) looks for such
groups, and the best split it finds uses only two of the three: it puts
the mediators in with one side, leaving their 16 friendly ties with the
other as errors (error 8, each counting 0.5 at the default weight).
The *generalized* blockmodel (Doreian and Mrvar 2009) lets you say
which pairs of groups should be positive and which negative.
Groups 0 and 1 are hostile; group 2 is friendly with everyone:

```python
signedClusters(3).error
signedBlockmodel([[1, -1, 1], [-1, 1, 1], [1, 1, 1]]);
signed_block >> color
[[i] + [len([n for n in (island == i) if n.signed_block == k]) for k in range(3)] for i in range(3)] >> table(columns=["island", "block 0", "block 1", "block 2"])
```

It fits with no errors at all, and recovers 21 of the 24 people's
groups. The three it moves are instructive. `nd4` and `nd15` have no
enemies, so they fit the mediators' block as well as their own;
`nd17`, a mediator, happens to have friends only in group 0, so it
fits there. With an error of 0, the blockmodel has no reason to prefer
the true groups.

Last, each person's standing:

```python
signedDegree(write=true);
pnIndex();
[[i, sum(n.signed_neg for n in (island == i)), round(sum(n.pn for n in (island == i)) / 8, 2)] for i in range(3)] >> table(columns=["island", "negative ties", "mean PN"])
```

`signedDegree` (signnet's `degree_signed`) counts each person's
positive and negative ties, with their ratio and difference;
`write=true` keeps them as `signed_pos`, `signed_neg`, `signed_ratio`
and `signed_net`. The *PN index* (Everett and Borgatti 2014) is a
centrality for signed ties: positive ties add, negative ones subtract
twice as much, over walks of every length, and a score above 1 is net
positive. The mediators average 1.20 against 1.07 and 1.08 for the
camps; the three highest scores (1.22 to 1.27) are mediators, and the
lowest, 0.91, is `nd5` of group 0, with 6 friends and 5 enemies.

**Variations.** `signedEigenvector()` is Bonacich and Lloyd's
eigenvector centrality for signed ties, whose sign says which side of
the main division a person is on. `balanceScore("frustration",
rounds=5000)` searches harder for the frustration index; the search
gives an upper bound, not a proof, and says so.

**Pitfalls.** The block pattern is yours to choose, and many patterns
fit some network: try the plausible ones and compare errors, but don't
read meaning into a pattern only because it fits. People with no
negative ties fit any positive block. All of these commands ignore
direction.

**See also.** [Friends and enemies](#friends-and-enemies-intermediate) and [Test a model of positions (generalized blockmodeling)](#test-a-model-of-positions-generalized-blockmodeling-advanced).

## Is the balance more than chance? [Intermediate]{.level}

**You have** a signed network with a balance score. **You want** to know
whether the network is more balanced than its signs would be by
accident, and whether the ties around a pair say what sign its own tie
has.

::: ingredients
**Ingredients:** `makeSignedIslands` · `karate.gdf` · `balanceScore` · `predictSigns` · `correlationClusters` · `spongeClusters`
:::

Build two hostile camps of twelve, then flip the signs of eight ties
chosen at random, so that the balance is real but imperfect:

```python
makeSignedIslands(2, 12, 0.5, 30, seed=2)
import random
random.seed(1)
for e in random.sample(list(g.edges), 8):
    e.sign = -e.sign
(sign < 0).linestyle = "dashed"
[[m, r.z, r.p] for m in ["shuffle", "rewire"] for r in [balanceScore(trials=500, null=m)]] >> table(columns=["null", "z", "p"])
```

**How it works.** Of the 95 ties, 36 are now negative, and 54 of the 71
triangles are balanced (0.76). Is that a lot? A network whose ties are
mostly negative has many −−− triangles and a network of mostly positive
ties many +++ ones, so the score depends on the share of each sign as
well as on how the signs are arranged. `trials=500` makes 500 random
copies and scores each. `null="shuffle"` keeps the ties and deals out the
same signs at random: the copies average 0.50, and the real network sits
4.5 standard deviations above them. `null="rewire"` keeps each person's
number of friends and of enemies and swaps the ties around (within each
sign): average 0.51, z = 4.4. In both, no copy is as balanced as the
real network, so p is 1/501 = 0.002, the smallest 500 copies can give.
The result is kept as `.null` (every copy's score), `.z` and `.p`.

Balance also makes a prediction: if two people share a friend they are
probably friends, and if one's friend is the other's enemy, probably
not. `predictSigns` (Leskovec, Huttenlocher and Kleinberg 2010) turns
this into a logistic regression on the kinds of common neighbor a pair
has (++, +− and −−) and on the two ends' positive and negative degrees.
Hide 20 signs and ask for them back:

```python
hidden = random.sample(list(g.edges), 20)
truth = [e.sign for e in hidden]
for e in hidden:
    e.sign = 0
predictSigns()
len([e for e, t in zip(hidden, truth) if (e.sign_prob > 0.5) == (t > 0)])
```

A tie whose sign is 0 counts as unknown. The model is fitted to the 75
known ties and scored on them by tenfold cross-validation: it gets 72% of
them right (AUC 0.79), against 61% for always guessing "positive". It
then gives each hidden tie a chance of being positive, in `sign_prob`,
and gets 15 of the 20 right; guessing "positive" every time gets 13. The
coefficients show where the skill comes from: a shared friend pushes
the odds up (+1.30) and a friend of one who is the enemy of the other
pushes them down (−0.84). The −− count, which balance says should mean
"friends", pulls the wrong way (−0.42), but with 75 ties it is too noisy
to read.

**Variations.** `signedClusters(count)` needs to be told how many camps
to look for. `correlationClusters()` chooses the number itself, as the
grouping with the fewest disagreements (negative ties inside groups plus
positive ties between them; Bansal, Blum and Chawla 2004), and
`spongeClusters(count)` (Cucuringu et al. 2019) is a fast spectral
method:

```python
for e, t in zip(hidden, truth):
    e.sign = t
correlationClusters();
spongeClusters(2);
[[c, round(compareClusters(island, c), 2)] for c in [cc_class, sponge_class]] >> table(columns=["method", "match with islands"])
```

Both recover the two islands exactly. `correlationClusters` settles on
two groups with 8 disagreements, which are the 8 flipped ties.

**Pitfalls.** The two random copies answer different questions, and the
difference matters when the negative ties gather on a few people.
Suppose the karate club's instructor quarrels with all 16 of his
contacts, and everyone else gets along:

```python
makeFromGDF("karate.gdf")
Edge.sign = 1
for e in m1.edges:
    e.sign = -1
[[m, r.z, r.p] for m in ["shuffle", "rewire"] for r in [balanceScore(trials=500, null=m)]] >> table(columns=["null", "z", "p"])
```

All 45 triangles are balanced, since each triangle through `m1` has two
negative ties and the rest have none. Against shuffled signs this looks
very unlikely (z = 5.0, p = 0.002). But rewiring keeps `m1`'s 16 enemies,
and every rewired copy is perfectly balanced too, so p is 1 (z is blank:
the copies don't vary). The network is balanced only because one person
dislikes everybody, which says little about camps. Report the rewired
test when some people have many more enemies than others. Both tests
also ignore direction.

**See also.** [Friends and enemies](#friends-and-enemies-intermediate) for `signedTriads`, which tests each kind of triangle separately.

# Two-mode networks

## People and the events they attend [Intermediate]{.level}

**You have** a two-mode (bipartite) network: people and the groups,
events or organizations they belong to. **You want** to see it, and then
to study the people through what they share.

::: ingredients
**Ingredients:** `southern-women.gdf` · `bipartiteLayout` · `project`
:::

```python
makeFromGDF("southern-women.gdf")
bipartiteLayout(kind)
kind >> color
name >> label
```

![Women and the events they attended](img/sna-two-mode.png)

**How it works.** `bipartiteLayout(field)` draws the two kinds of nodes in
two rows and orders each row to reduce crossings, so groups of women who
attend the same events cluster together.

**Variations.** A two-mode network has no triangles. Its smallest cycle is
a *butterfly*: two women who both attended the same two events.
`butterflies(kind)` counts them and stores each woman's and each event's
count in the field `butterfly_count`. `bitriangles(kind)` counts cycles of three
women and three events, the two-mode counterpart of a triangle:

```python
butterflies(kind)                         # 341
butterfly_count >> size
bitriangles(kind)                         # 4,683
```

Event E8 is in the most butterflies (143), and Theresa Anderson is the
woman in the most (91).

To see who went to which combination of a few events, draw an UpSet plot.
Each bar counts the women with one exact combination, and the dots below
it say which:

```python
plotUpset(E7.neighbors(), E8.neighbors(), E9.neighbors())
```

All 18 women went to at least one of the three big events, but only 4 to
all three. The largest combination is E8 and E9 without E7 (5 women),
then E7 and E8 without E9 (4). Olivia and Flora went only to E9. Venn
diagrams become unreadable past three sets; UpSet plots don't, so use them
for overlaps among many events or groups.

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
affiliations >> size(8, 30)
weight >> width(1, 8)
louvainClusters(weight=weight); louvain_class >> color
name >> label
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
island >> color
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
internalLinks(kind, "woman") >> table  # 55 of the 89 attendances aren't needed by the projection
project(kind, "woman", backbone="hypergeometric")
frLayout()
name >> label
p >> size(30, 8)                       # the smaller p, the bigger the tie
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

Both are stricter. With only 18 women, SDSM (the stochastic degree
sequence model of Neal 2014, R's `backbone::sdsm`) keeps 2 ties even at
`alpha=0.1`:

```python
use("main")
project(kind, "woman", backbone="sdsm", alpha=0.1, name="sdsm")
[(e.node1.name, e.node2.name, e.shared, round(e.p, 3)) for e in g.edges] >> table(columns=["first", "second", "events shared", "p"])
```

Katherina and Sylvia (6 events in common, p = 0.094) and Olivia and
Flora (2, p = 0.088), the two strongest pairs of the hypergeometric
backbone. SDSM computes each pair's chance of sharing an event from
both women's and the event's numbers of ties, and adds the chances up
exactly, so it needs no random networks and stays quick on large data.
On the visualization literature's 1,034 papers and 2,886 authors it
takes about half a second:

```python
makeFromTwoMode("vis-paper-authors.csv", "paper", "author")
for paper in [n for n in g.nodes if n.kind == "paper" and n.degree >= 20]: remove(paper)
removeDisconnected();
project(kind, "author", backbone="sdsm", name="coauthors")
```

It keeps 7,663 of the 7,726 co-author ties. That isn't a failure: an
author here wrote a paper or two among more than a thousand, so any
paper shared is already far beyond chance. A backbone thins a
projection only where events are large and people attend many of them,
as the women did. (Removing the four papers with 20 or more authors
first is explained in [*Text: Who writes with whom?*](GUESS-for-text.html#who-writes-with-whom-intermediate).)

`internalLinks(kind, "woman")` shows how much of the two-mode network the
projection loses. It marks the attendances whose removal wouldn't change
the projection, because the women they connect also meet at another
event. Here that's 55 of the 89 attendances.

**Pitfalls.** The test is run once per pair and isn't corrected for running
139 of them, so expect a few ties to pass by chance. Lower `alpha` for a
stricter backbone.

## Do the cliques keep to themselves? (two-mode ERGM) [Advanced]{.level}

**You have** people and the events they attend, and a grouping of the
people made without looking at the attendance. **You want** to know
whether people of a group turn up at the same events more than their
activity explains.

::: ingredients
**Ingredients:** `southern-women.gdf` · `ergmStats` · `ergm` (`bipartite=`, `b1factor`, `b1nodematch`)
:::

Davis and the Gardners, from interviews rather than the attendance
records, described two cliques among the women: roughly the first nine
in the data (Evelyn to Ruth) and the last nine (Verne to Flora).

```python
makeFromGDF("southern-women.gdf")
addNodeField("clique", "VARCHAR", None)
for w in g.nodes[:9]: w.clique = "first"        # Evelyn to Ruth
for w in g.nodes[9:18]: w.clique = "second"     # Verne to Flora
ergmStats(edges + b1star(2) + b2star(2) + b1nodematch(clique), bipartite=kind) >> table
```

```python
fit = ergm(edges + b1factor(clique) + b1nodematch(clique), bipartite=kind, seed=1)
fit
```

**How it works.** `bipartite=kind` tells the model that ties only run
between the two kinds of node, so only the 18 × 14 woman-event pairs
can vary. Terms starting `b1` describe the first kind, the first value
of `kind` (here `woman`, as statnet calls the rows of an incidence
matrix its first mode; `makeFromCSV` of such a matrix puts its rows
first too), and `b2` terms the second. `b1star(2)` counts pairs of
events that one woman attended, 214; `b2star(2)` counts pairs of women
at one event, 322. Of those 322 meetings, `b1nodematch(clique)` counts
the ones between women of the same clique: 211, about two in three.

Is that more than the cliques' sizes and activity would give? The fit
says yes. `b1factor(clique)` lets the second clique attend more or less
often than the first; its coefficient is near 0 (−0.08, z = −0.6), so
they are about equally busy. `b1nodematch(clique)` is 0.52 (z = 9.4):
each meeting with a woman of her own clique that an attendance would add
multiplies its odds by e^0.52^, about 1.7.

**Pitfalls.** `b1nodematch` makes ties depend on each other, so `ergm`
fits by MCMC, which takes under a second here; `estimate="MPLE"` is
faster still and gives 0.55, but its standard errors are too small for
a model like this. With two
cliques taken from the very data, such as `twoModeClusters` groups, the
test would be circular: the groups were chosen to make this count
large.

**See also.** [Which shared events mean something?](#which-shared-events-mean-something-advanced) and [Is it homophily, or just friends of friends? (ERGM)](#is-it-homophily-or-just-friends-of-friends-ergm-advanced).

## Women and events in the same groups [Intermediate]{.level}

**You have** a two-mode network. **You want** groups that hold both kinds
of node: the women *and* the events that bring them together.

::: ingredients
**Ingredients:** `southern-women.gdf` · `twoModeClusters` · `twoModeCentrality`
:::

```python
makeFromGDF("southern-women.gdf")
groups = twoModeClusters(kind)
twomode_class >> color
bipartiteLayout(kind)
twoModeCentrality(kind, "degree")
bi_degree >> size
name >> label
```

**How it works.** `twoModeClusters` maximizes Barber's bipartite modularity,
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

When you want a map rather than groups, *correspondence analysis*
(Greenacre, 1984) places the women and the events in one space, so that
women sit near the events they went to:

```python
correspondenceAnalysis(kind, layout=true)
```

![Women and events placed by correspondence analysis](img/sna-correspondence.png)

The first axis carries 38% of the pattern. It runs from E1 to E5 and
Evelyn's circle (Charlotte, Brenda, Laura) at one end, through the big
events E7 and E8 in the middle, to E10 to E14 and Katherina's circle
(Sylvia, Nora, Myra) at the other: Davis's two cliques, as a gradient
instead of a boundary. The second axis (19%) sets Flora, Olivia and E11
far apart from everyone. Coordinates are in `ca1` and `ca2`. Use it when
the membership shades from one group to the other, or to find who sits
between.

Which women and events make the gradient, and which are merely placed
on it? `details=true` returns what R's ca package reports:

```python
ca = correspondenceAnalysis(kind, details=true)
top = sorted(ca["contributions"], key=lambda n: -ca["contributions"][n][0])[:6]
[(n, ca["contributions"][n][0], ca["cos2"][n][0]) for n in top] >> table(columns=["node", "share of axis 1", "cos2 on axis 1"], digits=3)
```

A node's *contribution* is its share of an axis's inertia, counted
separately for the women and for the events (each side adds up to 1).
Katherina and Nora hold 12% and 11% of the women's part of the first
axis; the events E3, E5, E10 and E12 hold 11% each of the events' part,
nearly half between the four. A node's *cos2* is the share of the node's
own deviation from average that the axis shows, so it says how well the
map places it: 0.69 for E3, but 0.003 for E8 and 0.001 for Pearl, who
sit in the middle of the first axis because they belong to neither end,
not because the axis describes them. `ca["eigenvalues"]` lists all 13
axes (0.627, 0.319, 0.179, ...), and `ca["chisq"]` the table's
chi-square, 146.9 on 221 degrees of freedom. That isn't evidence
against any pattern: in a table of 0s and 1s the usual chi-square test
doesn't apply.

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
remove(bad);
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
            e = m <+> t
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
pairs. `maxMatching(role)` ignores preferences and only maximizes the
number of pairs (also 6).

## Women who went to the same kind of events [Intermediate]{.level}

**You have** a two-mode network of people and the events they attended.
**You want** to find who is most like a given person, even when they
didn't go to exactly the same events.

::: ingredients
**Ingredients:** `southern-women.gdf` · `simRank`
:::

```python
makeFromGDF("southern-women.gdf")
simRank(Evelyn, count=5)
simRank(count=4)
```

**How it works.** SimRank (Jeh and Widom 2002) calls two women alike when
they go to alike events, and two events alike when alike women go, so it
compares people even when they share no event. Evelyn's closest matches
are Frances (0.27), Laura (0.26), Brenda (0.26) and Theresa (0.25). All
four of Frances's events (E3, E5, E6, E8) are also Evelyn's. The top
pairs overall are Olivia and Flora (0.49; both went only to E9 and E11),
the events E13 and E14 (0.41), and Pearl and Dorothy (0.37).

Even identical attendance scores well below 1: every step through a
neighbour multiplies by `decay=0.8`, and the similarity of two women's
events includes unlike pairs. Women and events never score against each
other, because they sit an odd number of steps apart.

**Pitfalls.** Nodes with few neighbours score high together: two papers
cited only by the same single paper get 0.8, the most similar pair there
is. Compare nodes with similar numbers of ties, or prefer it on data like
this where everyone has several. SimRank keeps a table of every pair, so
it stops at 5,000 nodes.

## Rank women and events together [Intermediate]{.level}

**You have** a two-mode network. **You want** one ranking for each side
that takes the other side into account: a woman ranks high when she
attends high-ranked events, and an event when high-ranked women attend.

::: ingredients
**Ingredients:** `southern-women.gdf` · `biRank`
:::

```python
makeFromGDF("southern-women.gdf")
biRank(kind)
biRank(kind, query=Nora)
```

**How it works.** BiRank (He et al. 2017) ranks each side by the other's
ranks, dividing every tie by the square root of both ends' degrees, so busy
nodes don't win on activity alone. Top women: Nora 0.073, Evelyn 0.071,
Theresa 0.070 (8 events each), Sylvia 0.068, Laura 0.067. Top events: E8
0.093 (14 women), E9 0.088 (12), E7 0.079 (10), E6 0.072, E5 0.072. With
no query the order is close to degree order; the scores add how central
your partners are.

`query=Nora` personalises it: the women's starting weight sits on Nora
alone. Nora comes first (0.20), then Sylvia, Katherina and Helen, her
co-members in the second clique. Among events E9 (0.055) leads, and Nora's
small events E13 and E14 (3 women each) climb to 0.053, close to E10 and
E12.

**See also.** `project(kind, ...)` turns the two-mode network into a
network of women or of events.

# Organization design

Who talks to whom is one network of an organization. Who does which task,
who knows what, which task needs which skill or resource are others, and
the interesting questions sit between them: do the people on a task have
what it needs? CMU's ORA studies all of them together as one
*meta-network*. These recipes use `makeSample("org")`, a small made-up
team of 12 people, 6 tasks, 8 kinds of knowledge and 5 resources.

## Build a meta-network [Intermediate]{.level}

**You want** people, tasks, knowledge and resources in one network, an
overview of how they connect, and derived networks such as "who needs
which knowledge".

::: ingredients
**Ingredients:** `makeSample("org")` · `metaNetwork` · `metaStyle` · `metaLayout` · `metaMatrix` · `composeNetworks`
:::

```python
makeSample("org")
metaNetwork() >> table
metaStyle()
metaLayout()
M, agents, tasks = metaMatrix("agent", "task")
[(a, int(k)) for a, k in zip(agents, M.sum(axis=1)) if k > 1] >> table(columns=["agent", "tasks"])
composeNetworks("agent", "task", "knowledge")
composeNetworks("agent", "task", "agent", tab=true)
```

**How it works.** A meta-network in GUESS is an ordinary graph with a node
field giving each node's class, `nodeclass` by default. `metaNetwork()`
declares it and prints each class with its size and, for each pair of
classes, the number of ties and their density: the blocks ORA calls the
agent × agent, agent × task, task × knowledge … networks. `metaStyle()`
gives each class ORA's color and shape with a legend, and `metaLayout()`
puts each class in a band of its own.

`metaMatrix("agent", "task")` returns that block as a matrix with its row
and column nodes, for your own arithmetic: Ann, Gus and Jon have two tasks
each, everyone else one. `composeNetworks` multiplies blocks as ORA's
matrix algebra does: agent × task times task × knowledge is the knowledge
each person's tasks *need* (28 ties, relation
`"derived:agent-task-knowledge"`), to compare with what they know.
Agent × task × agent links people who share a task; `tab=true` opens it as
a graph of its own (`use("main")` goes back).

**Variations.** Your own data needs only the class field: load a node
table with a `nodeclass` column, or add a table of ties with
`addTwoMode` (next recipe but one). Values other than ORA's names work;
pass them to the commands (`agent="person"`). An edge field `relation`
separates several networks between the same classes, such as advice and
friendship.

## Who is overloaded, and who is irreplaceable? [Intermediate]{.level}

**You want** the people the organization leans on too hard, and those
whose departure would take something no one else has.

::: ingredients
**Ingredients:** `makeSample("org")` · `workload` · `exclusivity` · `keyEntities` · `saveState`
:::

```python
makeSample("org")
workload()
exclusivity()
keyEntities(3) >> table
saveState("before")
removeNode(Gus);
keyEntities(3, compare="before") >> table
```

**How it works.** `workload()` stores, for each person, the share of all
task requirements their tasks use (`workload`), the same if they did every
task (`potential_workload`), and ORA's *cognitive demand*, an average of
up to ten terms (contacts, tasks, co-workers, knowledge and resources
needed, negotiation, task dependencies) that ORA uses to spot emergent
leaders. Gus tops it (0.25): he works on two tasks, planning and
deployment, at opposite ends of the chain.

`exclusivity()` scores single points of failure: each item a person holds
adds exp(1 − holders), so an item no one else has counts 1 and widely
shared ones almost nothing. Cal, Eli and Gus each hold a resource no one
else has (the budget, the license, the server).

`keyEntities` is ORA's Key Entities report: for each class, the top nodes
on the measures that matter for it, with "+" for a value more than one
standard deviation above its class's mean. For knowledge and resources it
shows who holds them, which tasks need them and which are held by only one
person. With `compare=` a saved state, it adds the change: without Gus,
Ivy's betweenness among the people doubles (0.15 to 0.30). She becomes
the link Gus was.

**Pitfalls.** ORA's published formulas are not always unambiguous; where
they differ between its reports, GUESS says which reading it follows in
each command's help (`help(workload)`, and the notes in the module
`orgdesign`). Compare values between organizations measured the same way,
not with numbers from ORA itself.

## Can the organization get its work done? [Advanced]{.level}

**You want** to know whether the people on each task have the knowledge
and resources it needs, where coordination is likely to fail, and what
training would fix.

::: ingredients
**Ingredients:** `makeSample("org")` · `org-training.csv` · `congruence` · `taskCompletion` · `potentialErrors` · `situationAwareness` · `addTwoMode`
:::

```python
makeSample("org")
congruence() >> table
taskCompletion()
potentialErrors() >> table
situationAwareness() >> table
```

**How it works.** `congruence()` compares what tasks need with what their
people have. *Needs* is the share of required knowledge that is missing,
*waste* the share held but not needed. Here 42% of the knowledge tasks need
is missing among the people assigned to them, and much of what people know
is not used. *Communication congruence* (0.45) compares who talks to whom
with who needs to: people who share a task, hand work on, or must borrow
knowledge. Each person's own values are stored as node fields
(`knowledge_needs`, `communication`, …).

`taskCompletion()` is the blunt version: only one task in six (deployment)
has people with all the knowledge it needs, and half have the resources.
`potentialErrors()` lists pairs who should be talking but have no tie: ten
pairs share a task, and two (Ben and Jon, Dee and Lou) know exactly the
same things. `situationAwareness()` is Graham's shared situation awareness,
from centrality, distance and mutual ties among the people, stored in
`awareness`; ORA publishes no default weights for its terms, so GUESS uses
1 for each.

**Variations.** Plan training and measure it before it happens.
`org-training.csv` lists five people and a skill each would learn, with
the course hours:

```python
addTwoMode("org-training.csv", "person", "skill", classes=("agent", "knowledge"), weight="hours", relation="training")
taskCompletion()
congruence() >> table
```

`addTwoMode` adds one tie per row; a name that matches a node of that
class joins it, and others become new nodes (here a `cloud` skill no task
needs). Knowledge task completion rises from one task in six to five: only
testing still lacks someone who knows databases. Missing knowledge falls
from 42% to 8%, while the new cloud skill adds to the waste.


## How far does it spread, and from where? [Intermediate]{.level}

**You want** to know how far something (a rumor, an infection, an
innovation) travels through a network, and how much it matters where it
starts.

::: ingredients
**Ingredients:** `karate.gdf` · `spread`
:::

```python
makeFromGDF("karate.gdf")
frLayout()
spread([m1], "SIR", beta=0.15, gamma=0.3, seed=1)
infected_at >> color(yellow, red)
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

**Variations.** The threshold model asks about chosen seeds. *Bootstrap
percolation* asks about random ones: start a random share of people
active, let anyone with at least `k` active contacts become active, and see
how far it goes. Plotting the final share against the starting share shows
whether adoption creeps up or tips all at once:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
bootstrapPercolation(6)
makeFromGDF("sample.gdf")
bootstrapPercolation(2)
```

In the school, where each pupil has many contacts, a behavior that needs
six of them barely moves with 7.5% of pupils starting (9% end up active),
then reaches 62% at 10% and 97% at 12.5%: it tips. In the sparse
organization, needing only two contacts, it creeps from 29% at 5% to 74%
at 50%, because people with one tie can never be persuaded. Use it to ask
how many early adopters a complex contagion needs before it takes off.

**See also.** [How far does it spread, and from where?](#how-far-does-it-spread-and-from-where-intermediate).

## How do opinions settle? [Intermediate]{.level}

**You want** to model how views spread when people listen to their friends
but don't forget their own starting point, and see where each person ends
up.

::: ingredients
**Ingredients:** `karate.gdf` · `opinionInfluence`
:::

```python
makeFromGDF("karate.gdf")
addNodeField("view", DOUBLE, 0.0)
addNodeField("openness", DOUBLE, 1.0)
m1.view = 1.0
m34.view = -1.0
(m1, m34).openness = 0.0
opinionInfluence(view, openness, mode="both")
[(n, round(n.view_settled, 2)) for n in [m1, m3, m9, m20, m32, m34]] >> table(columns=["member", "view_settled"])
[n for n in g.nodes if (n.view_settled > 0) != (n.club == "Mr Hi")] >> table(club)
```

**How it works.** In Friedkin and Johnsen's model each round every person
takes a mix of their friends' average view and their own first view:
x = A W x + (1 − A) x₀, where A is the *susceptibility*, 0 for the stubborn
and 1 for those who simply average their friends. It can be one number or
a node field, as here: the two leaders hold their views (+1 and −1) and
everyone else starts neutral and listens. The settled views go in
`view_settled`. The sign predicts the side each member joined for 33 of
the 34; the exception is again `m9` (−0.19), whose friends were mostly on
the officer's side. Members between the circles, such as `m3` (0.02) and
`m20` (0.12), settle near the middle.

**Variations.** `steps=10` runs ten rounds and plots everyone's view, to
watch them converge. With one susceptibility for all
(`opinionInfluence(view, 0.5, mode="both")`), the leaders are pulled
toward the middle too, to about ±0.55. In directed data, `mode="in"`
(the default) listens to the people one is tied from, and `weight=` makes
heavy ties count more.

# Diffusion of innovations

## Did colleagues bring each other round? [Intermediate]{.level}

**You have** a network of who turns to whom for advice, and the month each
person first took up a new practice. **You want** to know whether people
adopted because their contacts had, and whose adoption mattered.

::: ingredients
**Ingredients:** `clinicians-SIMULATED.gdf` · `adoptionCurve` · `adoptionThresholds` · `adoptionInfluence`
:::

```python
makeFromGDF("clinicians-SIMULATED.gdf")
adoptionCurve(adopted)
adoptionThresholds(adopted)
[(n, n.adopted, n.threshold, n.indegree) for n in g.nodes if n.adopter_type == "late, low threshold"] >> table
adoptionInfluence(adopted, window=3)
[(n, n.adopted, n.infectiousness, n.indegree) for n in highest(infectiousness, 5)] >> table
```

**How it works.** `adopted` is the month each of 120 clinicians first
prescribed a new treatment (empty: not by month 18). An edge a -> b means a
asks b for advice, so b's adoption *exposes* a. By month 18, 90 had started:
2 in month 1, a quarter by month 7, half by month 13. Among those still
holding out, the share of advisers who had already adopted rose from 0 to
0.37. The regression asks if exposure predicts starting next month among
those who hadn't yet, with the general rise over time held fixed. It does:
someone whose advisers have all adopted is 16 times as likely (in odds) to
start as someone none of whose advisers have (z = 7.7, 1,321
clinician-months at risk).

`threshold` is a clinician's exposure when they started (mean 0.48).
Valente's types cross that with timing: 17 are "late, low threshold". A
third or fewer of their advisers had adopted when they did, so they held out
with little peer pressure, and they adopted late anyway. `infectiousness`
asks whose adoption was followed, within three months, by the people who ask
them for advice (adoptions a month later count fully, three months later a
third). c088, named by 14 colleagues and one of the first two adopters,
scores highest at 0.35. c007, the other first adopter and named by 12,
scores only 0.125. Being asked a lot is not the same as being followed.

**Pitfalls.** The data is simulated, with adoption planted to depend on
exposure, so the effect is clear. In real data, people who share advisers
also share patients, journals and meetings; exposure can stand in for those.
`direction="in"` measures exposure from the people who ask you instead.

## One adviser or several? [Advanced]{.level}

**You have** the clinicians' adoption months from the last recipe.
**You want** to know whether what matters is the *share* of a person's
advisers who have adopted or their *number*, and what each kind of rule
would do if it were the whole story.

::: ingredients
**Ingredients:** `clinicians-SIMULATED.gdf` · `adoptionCurve` (`exposure=`, `periods=`) · `spread(model="threshold", exposure=)`
:::

```python
makeFromGDF("clinicians-SIMULATED.gdf")
adoptionCurve(adopted, exposure="count");
adoptionCurve(adopted, exposure="count", periods="fixed");
```

```python
early = adopted <= 3                     # the 10 who started in the first three months
rows = []
for rule, th in [("share", 0.3), ("share", 0.5), ("count", 1), ("count", 2)]:
    spread(early, "threshold", threshold=th, exposure=rule, show=false)
    reached = infected_at >= 0
    rows.append((rule, th, len(reached), len([n for n in reached if n.adopted is not None])))
rows >> table(columns=["threshold as", "threshold", "reached", "of them, real adopters"])
```

**How it works.** `exposure="count"` measures exposure as the number of
advisers who had already adopted (netdiffuseR's unnormalized
exposure). Each one multiplies the odds of starting next month by 2.38
(z = 7.84). The last recipe measured it as a share instead and found
an odds ratio of 15.9 from none of a clinician's advisers to all of
them (z = 7.66). The two fit about equally well, and that is
no accident: every clinician names two, three or four advisers, so "two
advisers" and "at least half" pick out nearly the same people, and the
data can't tell the rules apart. `periods="fixed"` replaces the straight
time trend with a separate baseline for every month, as R's
`factor(per)`, so a month that was busy for reasons of its own
(a conference, a new guideline) can't pass for influence. The effect
hardly moves (2.45, z = 7.78).

The simulation asks the question the other way round: if each rule
were all there was, where would the ten earliest adopters lead?
`spread(..., "threshold")` reads a tie a → b as a asking b, so b's
adoption exposes a, the same direction as `adoptionCurve`. A share of
0.3, or a single adviser, reaches all 120 clinicians, including the 30
who never adopted. A share of a half reaches 96, of whom 82 really did
adopt. Two advisers, counted, stall at 23: from ten seeds, few
clinicians ask two of them. A count threshold makes a contagion
*complex* in the sense of [Simple and complex contagion](#simple-and-complex-contagion-advanced):
it needs seeds that share the people who ask them.

**Pitfalls.** With two to four advisers each, no regression on these
data can separate a share rule from a count rule; a network in which
people have very different numbers of contacts can. `covariates=` adds
numeric node fields to the regression, to hold other differences
between clinicians fixed.

# Samples and models

Most networks are samples: of a population (who answered the survey),
of interactions (the emails in the archive), or of routes (what
traceroute saw). Crane's *Probabilistic Foundations of Statistical
Network Analysis* (2018) argues that the sampling scheme and the model
should be chosen together. The recipes here show why, and fit models
built for the way network data arrives.

## How you sample changes what you see [Intermediate]{.level}

**You want** to know how much a sampled network can be trusted, by
sampling a network you know in different ways.

::: ingredients
**Ingredients:** `makeSimpleRandom` · `sampleGraph` · `use`
:::

```python
makeSimpleRandom(2000, 6000)
home = graphNames()[0]
rows = []
for m in ["nodes", "edges", "snowball", "ego", "traceroute"]:
    use(home)
    _ = sampleGraph(300, m, seed=1)
    ds = [n.degree for n in g.nodes]
    rows.append({"method": m, "nodes": len(ds), "edges": len(g.edges), "mean degree": round(sum(ds) / len(ds), 2),
                 "max degree": max(ds), "degree 1": f"{100 * sum(d == 1 for d in ds) / len(ds):.0f}%"})
use(home)
rows >> table
```

**How it works.** The network is a random graph: 2,000 nodes, 6,000
edges, mean degree 6, and only 1.6 % of nodes with a single tie.
`sampleGraph(300, method)` takes about 300 nodes five ways, each in its
own tab:

- `"nodes"`: random people and the ties among them, as a roster survey
  of a subset sees.
- `"edges"`: random ties and their ends, as a sample of calls or emails sees.
- `"snowball"`: from one person, their contacts, then their contacts'
  contacts; the last wave isn't asked, so its ties are missing.
- `"ego"`: random people, each with their contacts and the ties among them.
- `"traceroute"`: shortest paths from three sources to random targets,
  as traceroute maps the Internet.

No scheme recovers a mean degree of 6, and every one finds a network
full of people with one tie (33–92 %, against 1.6 %). Traceroute is the
famous case: its sample is almost a tree (310 edges among 302 nodes),
with hubs near the sources, and Lakhina and colleagues (2003) showed
that it makes even a random graph's degrees look heavy-tailed.

**Pitfalls.** Statistics of a sample estimate the whole only when the
model allows for how the sample was taken. A degree distribution from
traceroute or an edge sample is a property of the sampling as much as
of the network.

## Is the network getting denser? [Intermediate]{.level}

**You want** to know whether a growing network keeps the same mean
degree (sparse) or gets denser as it grows, which decides which models
can describe it.

::: ingredients
**Ingredients:** `newGraph` · `addUndirectedEdge` · `densification`
:::

```python
import csv
published = {r["Id"]: int(r["year"]) for r in csv.DictReader(open("vis-papers-nodes.csv"))}
authors = {}
for r in csv.DictReader(open("vis-paper-authors.csv")):
    authors.setdefault(r["paper"], []).append(r["author"])
newGraph("coauthors")
addEdgeField("year", INTEGER, 0)
for paper, names in authors.items():
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            addUndirectedEdge(addNode(a), addNode(b), year=published[paper])
r = densification(year)
```

**How it works.** The co-authorships of the graph-drawing and network
visualization papers from the Text book, one edge per pair of authors
per paper, dated by the paper's year. `densification(year)` measures
the network at 20 times as it grows (the edges so far, counting a
repeated collaboration once, and the authors they touch) and fits
edges ~ nodes^a on log scales (Leskovec, Kleinberg and Faloutsos 2005).
Here a = 1.22: each new author arrives with more co-authors than the
last, within the 1.1–1.7 range found for citation and collaboration
networks. a = 1 would mean a constant mean degree, and a = 2 a fixed
share of all pairs, the dense regime that graphon models imply.

**Pitfalls.** A sample that grows (more papers found by a search) also
"densifies". The exponent describes the data as collected, and the
search behind this dataset favored well-cited papers.

## Interactions as a sequence [Advanced]{.level}

**You want** a model for a network that arrives one interaction at a
time (calls, emails, co-authorships), and a forecast of how many new
people the next interactions will bring.

::: ingredients
**Ingredients:** `addDirectedEdge` · `fitHollywood` · `predictNew`
:::

```python
import csv
published = {r["Id"]: int(r["year"]) for r in csv.DictReader(open("vis-papers-nodes.csv"))}
authors = {}
for r in csv.DictReader(open("vis-paper-authors.csv")):
    authors.setdefault(r["paper"], []).append(r["author"])
newGraph("coauthors")
addEdgeField("year", INTEGER, 0)
for paper in sorted(authors, key=lambda p: published[p]):
    names = authors[paper]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            addDirectedEdge(addNode(a), addNode(b), year=published[paper])
fit = fitHollywood()
early = fitHollywood(year <= 2015)
later = len(year > 2015)
print(round(early.predictNew(later)), "new authors expected after 2015;",
      len(g.nodes) - early["vertices"], "arrived")
```

**How it works.** Crane and Dempsey's *Hollywood model* treats a network
as a sequence of interactions: each end of the next one is someone seen
before, in proportion to their degree − α, or someone new, in
proportion to θ + α × the people so far. α sets the tail of the degree
distribution (a power law with exponent 1 + α) and how fast new people
keep coming. `fitHollywood()` finds the α and θ that make the observed
degrees most likely. On these co-authorships α is 0: degrees have no
power-law tail, and new authors arrive at a rate set by θ alone (947).
`fit.predictNew(m)` forecasts the new people in the next m
interactions. Fitted to the papers up to 2015, it expects 313 new
authors in the 3,995 co-authorships after 2015; 1,092 arrived.

**Pitfalls.**

- The model assumes the order of interactions doesn't matter (edge
  exchangeability). A field that grows, as this one did after 2015,
  breaks that, and the forecast falls short by a factor of three. Check
  a forecast against held-out time before trusting it.
- A paper with five authors isn't ten separate pairs. Crane argues for
  keeping such multiway interactions whole (a hyperedge per paper);
  splitting them inflates repeat ties among the same people.

## Senders, receivers and reciprocity (p1) [Advanced]{.level}

**You want** to separate three reasons for a directed tie: some people
send many ties, some receive many, and ties tend to be returned.

::: ingredients
**Ingredients:** `ergm` · `sender` · `receiver` · `mutual`
:::

```python
makeFromGDF("adamic-glance.gdf")
fit = ergm(edges + sender + receiver + mutual, estimate="MPLE")
[r for r in fit.table if not r["effect"].startswith(("sender", "receiver"))] >> table
top = sorted(((v, k) for k, v in fit.coef.items() if k.startswith("receiver")), reverse=True)[:3]
[(g.nodes[k[len("receiver."):]], round(v, 2)) for v, k in top] >> table(columns=["blog", "receiver effect"])
```

**How it works.** Holland and Leinhardt's p1 model gives each node a
*sender* effect (how readily it sends ties) and a *receiver* effect (how
readily it gets them), plus one *mutual* effect for returned ties. In
`ergm`, `sender` and `receiver` add a coefficient for every node but
the first. On the 40 political blogs, the mutual effect is 2.1: even
allowing for who links a lot and who is linked to a lot, a link is
about e^2.1 ≈ 8 times as likely to be returned. The blogs most readily
linked to are Andrew Sullivan, Talking Points Memo and the Washington
Monthly.

**Pitfalls.** With `mutual` the model isn't dyad-independent, so MPLE is
an approximation. The exact fit uses MCMC, which with 80 coefficients
needs a longer chain than the default:
`ergm(edges + sender + receiver + mutual, samples=2000, burnin=20000, interval=200)`
gives edges −2.11 and mutual 1.97 here. Without `mutual`, MPLE is the
exact maximum likelihood.

## Which random graph does it look like? [Intermediate]{.level}

**You want** to know what kind of network you have: is it random, driven
by degrees, made of blocks, scale-free, or a small world?

::: ingredients
**Ingredients:** `karate.gdf` · `bestModel`
:::

```python
makeFromGDF("karate.gdf")
bestModel()
bestModel(weights="aic")
```

**How it works.** `bestModel()` fits six models and draws five graphs from
each. It then measures how far those graphs are from the club on six
statistics: degrees, clustering, path length, assortativity, the largest
component and modularity.

Preferential attachment (scale-free) comes closest overall (0.83). Its
degrees and path lengths are near the club's. No model reproduces the
club's clustering, though: the best gap is 0.07, from the small world,
which gets the path lengths badly wrong.

**What the likelihood says.** `weights="aic"` ranks by the Akaike
information criterion instead. That counts how well each model explains the
actual ties, and charges for the model's parameters. It prefers the
degree-corrected block model (AIC 307, against 454 for a uniform random
graph).

The two answers measure different things. One asks which model *makes*
graphs that look like this one; the other asks which model *explains* the
ties that are there.

**What you get.** Click a model's name to draw one of its graphs in a new
tab.

**Fitting a model's settings.** No model gets the club's clustering. So
try preferential attachment with a second step that closes triangles,
`makePowerlawCluster(n, m, p)`. After each new link, with probability `p`,
the newcomer also links to a neighbor of the node it just joined. Let
`bestModel` try the settings:

```python
bestModel(["scale-free", "degree blocks"] + paramGrid(makePowerlawCluster, n=34, m=[2, 3], p=[0, 0.25, 0.5, 0.75, 1]))
```

Each call runs five times on a scratch graph, so the club is never
replaced. The table has an `m` column and a `p` column, so you can see the
effect of each setting:

- With `p=0`, plain preferential attachment, the clustering gap is 0.39.
- With `p=0.5`, the gap falls to 0.18, and that setting wins overall (0.81).
- With `p=0.75`, clustering matches almost exactly (a gap of 0.004), but
  path lengths drift further off.
- Three links per newcomer (`m=3`) makes the degrees too high at every `p`.

The fit tells you what a model can't do as well as what it can. Even the
best setting misses the club's assortativity by 0.24: the karate club's
hubs avoid each other more than any of these models' hubs do.

This is a search by simulation, not a likelihood fit. Its result is only as
good as the statistics you weight: `weights="clustering"` fits clustering
alone.

**Variations.** Any generator can join the comparison. Each stands for a
different idea of how ties form:

```python
bestModel(["scale-free", "makeBarabasiAlbertAging(34, 2, aging=1)", "makeWattsStrogatz(34, 4, 0.1)", "makeGeometricRandom(34, 0.25)", "makeRandomRegular(34, 4)", "makeRMat(34, 78, directed=false)"])
```

- `makeBarabasiAlbertAging` is preferential attachment in which
  newcomers lose their pull as they age, for networks where only recent
  arrivals attract ties (papers, posts). It fits the club's degrees better
  than plain preferential attachment (a gap of 0.12 against 0.17) and comes
  second overall (0.80 against 0.83).
- `makeWattsStrogatz(n, k, p)` is the small world with the rewiring
  chosen by you rather than fitted. With 10% rewired, path lengths miss by
  0.45.
- `makeGeometricRandom(n, radius)` ties people who are close in space, as
  in contact between neighbors or sensors. It comes nearest the club's
  clustering (a gap of 0.07), but misses its assortativity by 0.90: in
  space, busy places neighbor busy places, while the club's hubs avoid
  each other.
- `makeRandomRegular(n, k)` gives everyone exactly k ties. It scores
  worst on degrees (0.53), as it should; its use is as a baseline with no
  hubs at all.
- `makeRMat(n, m)` places ties by repeatedly splitting the adjacency
  matrix into quarters (Chakrabarti, Zhan and Faloutsos, 2004), giving
  hubs and groups within groups, like the web. At 34 nodes it leaves some
  isolated (the largest piece misses by 0.16); it is meant for large
  synthetic test networks.

## Block models and graphons [Advanced]{.level}

**You want** to see the structure a dense network's ties come from:
which kinds of nodes link to which, as a smooth or blocky surface.

::: ingredients
**Ingredients:** `makeGraphon` · `estimateGraphon` · `sbmClusters` · `compareClusters`
:::

```python
makeGraphon(400, [[0.5, 0.1, 0.05], [0.1, 0.3, 0.02], [0.05, 0.02, 0.15]], seed=1)
addNodeField("truth", INTEGER, 0)
g.nodes.truth = lambda n: int(n.latent_u * 3)
est = estimateGraphon(k=3)
_ = sbmClusters(3)
print(round(compareClusters(truth, graphon_block), 2), round(compareClusters(truth, sbm_class), 2))
```

**How it works.** A *graphon* W(u, v) is a recipe for a random network:
each node draws a position u between 0 and 1, and each pair is linked
with probability W(u, v). `makeGraphon` takes W as a function or, here,
a step function: three groups with link probabilities 0.5, 0.3 and
0.15 inside and less between, which makes it a stochastic block model.
It stores each node's position in `latent_u`, so the true group is
`int(latent_u * 3)`. `estimateGraphon(k)` estimates W back by sorting
the nodes by degree and taking the density of each block of the sorted
adjacency matrix (Chan and Airoldi's sort-and-smooth, simplified). It
draws the estimate as a matrix: 0.51, 0.30 and 0.13 on the diagonal,
close to the truth. Its blocks agree with the true groups at 0.85
(normalized mutual information). `sbmClusters(3)`, which fits the block
model directly, recovers them exactly (1.0).

**Pitfalls.** Sorting by degree works only when the groups differ in
degree; groups of equal degree but different partners need a block
model. And graphon models make dense networks, where degree grows with
size. Crane's book is a long argument that most real networks are
sparse, so fit them to dense data, or use them to teach.

## How many groups does the spectrum see? [Advanced]{.level}

**You have** a large, sparse network that may fall into groups. **You
want** the number of groups and the groups themselves, from the
eigenvalues of a matrix rather than a search.

::: ingredients
**Ingredients:** `makeBlockModel` · `spectrum` · `betheHessianClusters` · `spectralClusters` · `compareClusters`
:::

Plant four groups of 250 people, each with about four ties inside the
group and one and a half to the other three groups together:

```python
makeBlockModel([250] * 4, 4 / 250, 0.5 / 250, seed=1)
[round(x, 2) for x in spectrum("bethe", k=6)]
betheHessianClusters();
spectralClusters(4);
[[c, round(compareClusters(block, c), 2)] for c in [bethe_class, spectral_class]] >> table(columns=["method", "match with planted groups"])
```

**How it works.** Spectral methods place each node by a few eigenvectors
of a matrix built from the network and then group the nodes that land
close together. Which matrix matters. `spectralClusters(k)` uses the
normalized Laplacian (Ng, Jordan and Weiss 2002), and has to be told k.
The *Bethe Hessian* H = (r² − 1)I − rA + D, with r a number set by the
degrees, is built so that each group the network can reveal gives it one
negative eigenvalue (Saade, Krzakala and Zdeborová 2014). Here the six
smallest are −3.68, −0.92, −0.67, −0.53, 0.23 and 0.26: four below zero,
so four groups, and `betheHessianClusters()` counts them itself. Its
groups match the planted ones at 0.52 (normalized mutual information,
1 = the same) and the Laplacian's at 0.49. Neither can do much better:
with 5.3 ties each, of which 1.5 leave the group, many people have too
few ties to give their group away.

The difference shows as the network thins out. Keep the ties between
groups and reduce those inside:

```python
rows = []
for inside in [5, 4, 3, 2.5, 2]:
    makeBlockModel([250] * 4, inside / 250, 0.5 / 250, seed=1, layout=false)
    found = len([x for x in spectrum("bethe", k=8) if x < 0])
    betheHessianClusters(4);
    spectralClusters(4);
    rows.append([inside, round(2 * len(g.edges) / 1000, 1), found, round(compareClusters(block, bethe_class), 2), round(compareClusters(block, spectral_class), 2)])
rows >> table(columns=["ties inside", "mean degree", "negative eigenvalues", "Bethe Hessian", "spectral"])
```

With five ties inside, the two methods agree (0.73 and 0.76). At three,
the Bethe Hessian finds twice as much of the structure (0.26 against
0.12), and it still counts four groups. At 2.5 ties inside,
the planted groups are at the *detectability limit* (Decelle et al.
2011): with four groups, the difference between the chances of a tie
inside and between groups, times n, must exceed four times the square
root of the mean degree (10 − 2 = 8 against 4 × √4 = 8). Below it no
method can find the groups, and the count of negative eigenvalues drops
to 2.

**Variations.** On a small real network the count is often believable.
The karate club gives two negative eigenvalues, and the two groups match
the club's split at 0.84:

```python
makeFromGDF("karate.gdf")
betheHessianClusters();
round(compareClusters(club, bethe_class), 2)
```

`spectrum(matrix, k=)` takes the other matrices too ("adjacency",
"normalized", "randomwalk"); past 500 nodes it finds the first k values
without building the full matrix. `nonBacktrackingClusters()` is the
Bethe Hessian's slower cousin and gives much the same answer (0.24 at
three ties inside, against 0.26).

**Pitfalls.** The count of negative eigenvalues is an estimate, and near
the limit it falls short, as the table shows. Each table row is one
network: with four ties inside, other seeds give 0.57 to 0.61 for the
Bethe Hessian and 0.46 to 0.59 for the Laplacian, so small differences
between the two mean nothing. Hubs and a
wide spread of degrees blur the count, and a block model fitted by
description length (`sbmClusters(None)`) is the safer way to choose the
number of groups in a network with hubs.

## Where does each person sit in social space? [Advanced]{.level}

**You have** a network. **You want** a map in which distance means
"unlikely to be tied", and to know whether a trait matters once position is
allowed for.

::: ingredients
**Ingredients:** `karate.gdf` · `latentSpace`
:::

```python
makeFromGDF("karate.gdf")
r = latentSpace(groups=2);
[(n, n.club, n.latent_group, n.degree) for n in g.nodes if n.club == "Mr Hi" and n.latent_group == 1] >> table
f = latentSpace(covariates=[club], layout=false);
```

**How it works.** A latent space model (Hoff, Raftery and Handcock 2002)
gives every member a position, so that the chance of a tie falls with
distance: logit P(tie) = α − distance. GUESS fits the positions by maximum
likelihood, stores them in `latent0` and `latent1`, and moves the nodes
there. It fits well: the AUC is 0.93, so a tie usually gets a higher fitted
chance than a non-tie. The pairs that should know each other but don't
(m8 and m14, 0.78; m19 and m23, 0.74) are candidates for missing ties.

`groups=2` clusters the positions. The two clusters match the club split
for 32 of 34 members. The table shows the exceptions: m3, tied to both
sides, and m9, whom the split is often said to misplace. Adding the club as
a covariate gives a large effect (2.8 on the log-odds of a tie), but the
fit barely improves (AIC 376.8 to 370.7): position and club encode the same
split, so the model can't tell them apart. Don't read 2.8 as homophily
beyond position.

**Pitfalls.** Positions are fixed only up to rotation, reflection and
shift: compare distances, not coordinates. A distance model can't say
"this person has many ties", so the hubs m1 and m34 fit poorly. The
standard errors treat the positions as known and are too small, and
`latent_group` clusters the positions after the fit rather than fitting
the clusters with them (Handcock, Raftery and Tantrum 2007). Large
networks (500 nodes) take several seconds, and the fit may stop before it
fully converges.

# Case studies

## Groups and positions with uncertainty (latentnet) [Advanced]{.level}

**You have** a network that seems to fall into groups. **You want**
positions and groups for each node with a measure of how sure they are,
and a model that allows some nodes to be more popular than others.

::: ingredients
**Ingredients:** `sampson.gdf` · `ergmm`
:::

`latentSpace` (above) finds the most likely positions. `ergmm`, after
statnet's latentnet (Handcock, Raftery and Tantrum 2007), samples them
in a Bayesian model: nodes sit in a space, ties are likelier between
nearby nodes, and the positions come from a mix of clusters.

```python
makeFromGDF("sampson.gdf")
lat = ergmm(euclidean(2, G=3) + rreceiver, seed=1)
lat
latent_group >> color
```

`euclidean(2, G=3)` asks for two dimensions and three clusters;
`rreceiver` gives each monk his own popularity, so a monk named by many
doesn't have to sit in the middle. The clusters recover Sampson's
groups exactly: the 7 Young Turks, the 7 Loyal opposition and the 4
Outcasts, though the model was never told them. The receiver variance,
0.99, says popularity differs a good deal between monks.

**How it works.** The model is fitted by Markov chain Monte Carlo: each
monk's position, the coefficients, cluster memberships and variances
are updated in turn. Positions are rotated to match between draws, and
cluster labels are matched so they mean the same thing throughout.
`latent_p0`, `latent_p1`, ... hold each node's probability of belonging
to each cluster: `pieChart([latent_p0, latent_p1, latent_p2])` shows
how sure each assignment is.

**Variations.** `rsender` and `rsociality` are other random effects.
Counts work too: `ergmm(euclidean(2, G=3), response=nominations,
family="binomial", trials=3)`. Add ordinary terms such as
`nodematch(group)` to model a known group directly. `ergmDiagnostics(lat)`
shows the traces.

**Pitfalls.** Cluster labels are arbitrary: compare memberships, not
numbers. Terms that depend on other ties, such as `mutual`, are allowed,
as in latentnet, but the model then treats them as fixed at their
observed values (a pseudo-likelihood), and a note says so.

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
centers of two loosely joined halves.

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
louvainClusters(resolution=0.6, weight=weight)
compareClusters(louvain_class, club, method="ari")
club >> color
louvain_class >> shape
```

![Sides joined (color) against detected communities (shape)](img/sna-karate-split.png)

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
(sbm_class == 1) >> table(degree)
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
name >> label
heatMap(Medici)
highest(betweenness, 4) >> table(degree, betweenness, constraint, columns=["family"], digits={"betweenness": 1, "constraint": 2})
```

The heat map colors families by marriage distance from the Medici. Eleven
of the other fourteen families are within two steps, and several reach
each other only through them. Their constraint is the lowest of any family, because their
in-laws weren't in-laws of each other. Now remove them and see what's left:

```python
saveState("with")
remove(Medici);
component >> color
graphStats()
```

Computed fields such as `component` and `betweenness` follow the edit:
they're recalculated the next time they're read. Without the Medici the network
falls into three pieces: the Acciaiuoli alone, the Pazzi and Salviati
together, and the other eleven. Their marriages were the glue of the
elite, which is why marrying into them was worth so much. `loadState("with")`
brings them back.

## Case study: the formal and the informal organization [Advanced]{.level}

Every organization has two structures: the chart (departments, reporting
lines) and the network of who actually talks to whom. Where they differ
is where coordination happens, or fails.

```python
makeFromGDF("sample.gdf")
dept >> color
louvainClusters() >> table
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

## Capstone: finding the brokers in an organization [Advanced]{.level}

**The problem.** An organisational consultant wants to find the people
who connect departments, and to understand each one's position. Who are
they? Which departments do they bridge? How redundant are their contacts?
This recipe builds a broker finder on the sample organization:

- people are colored by department and sized by how many departments
  their contacts span;
- a slider sets the minimum span to count as a broker, and the others fade;
- a drop-down focuses on one department and its outside ties;
- a click on a person shows their brokerage profile and highlights their
  ego network;
- a chart shows how constraint is distributed.

```python
makeFromGDF("sample.gdf")
forceAtlas2Layout()
dept >> color
addNodeField("span", INTEGER, 0)
for n in g.nodes: n.span = len(set(m.dept for m in n.getNeighbors()) - {n.dept})
span >> size(4, 26)
plotHistogram(constraint)

def brokers(v):
    g.nodes.labelvisible = false
    picked = (span >= int(v))
    g.nodes.color = "215,215,215"
    dept >> color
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
- **The slider.** It recolors and relabels so that only people above
  the threshold stand out. It doesn't hide anyone, so the brokers stay in
  context.
- **The drop-down.** It shows one department and everyone its members are
  tied to, with a count of the department's ties outside.
- **The click.** It reports the person's Burt measures, `effsize` and
  `constraint` (the ego-network recipe), and zooms to their ego network.
- **The chart.** `plotHistogram(constraint)` shows the distribution in a
  panel, so you can see where a given person falls.
