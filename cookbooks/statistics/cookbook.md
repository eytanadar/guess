---
title: "GUESS for Statistical Network Analysis"
subtitle: "Descriptive statistics, random graph baselines, exponential random graph, block and latent models, link prediction and correlation networks, models of node labels, epidemics, gravity models and traffic estimation, experiments with interference and networks in time, with a gene network workbench"
---

# What this book covers

Statistics enters network analysis at every stage. Is a network more
clustered than chance would make it? Which ties does a model explain, and
does the model reproduce the network it was fitted to? When the network
itself has to be inferred, from gene expression, say, or from counts of
traffic, how many of the inferred ties are real? And when an experiment
treats some people in a network, how much of what we measure in their
friends is the treatment spilling over?

The recipes follow the order of a standard course in the subject, the
one Kolaczyk and Csárdi's *Statistical Analysis of Network Data with R*
(2nd ed., Springer 2020) takes: getting data in, describing a network,
random graph models, statistical models of ties, inferring networks,
processes on networks, flows, experiments and dynamic networks. Readers
of that book will recognise the analyses; here they run on the GUESS
cookbooks' own datasets, and each recipe names the R function that does
the same job, for anyone moving between the two. The methods themselves
come from the papers cited in each recipe.

This book assumes the Kitchen. Its datasets are in the cookbooks' `data`
folder (sources in `data/README.md`):

| file | what it is |
|---|---|
| `karate.gdf` | Zachary's karate club (1977): 34 members (`m1` is the instructor, Mr Hi; `m34` the club's president), 78 friendships weighted by the number of settings in which the pair met, and the side each member took when the club split (`club`). |
| `org-lawfirm.gdf` | Lazega's law firm (2001): 71 attorneys, with directed `advice`, `friends` and `cowork` relations; node fields `status` (partner or associate), `gender`, `office`, `seniority` (years with the firm), `practice` (litigation or corporate). |
| `org-hightech.gdf` | Krackhardt's high-tech managers (1987): 21 managers of a small firm, with directed `advice`, `friends` and `reports` relations; node fields `level` (1 manager, 2 vice president, 3 president), `tenure`, `age`, `dept`. |
| `us-airports.gdf` | US airports and the routes between them (OpenFlights, 2014). |
| `yeast-modules.gdf` | 134 yeast genes from seven well-known complexes and pathways (`module`) and their high-confidence interactions (STRING). |
| `yeast-go-slim.csv` | the biological processes each yeast gene takes part in (Saccharomyces Genome Database GO slim). |
| `yeast-cell-cycle-expression.csv` | expression of 600 yeast genes at 18 times through the cell cycle (Spellman et al. 1998). |
| `polblogs-sample.gdf` | 600 US political blogs and the links between them (Adamic and Glance 2005). |
| `highschool-SIMULATED.gdf` | **Simulated**: 200 students in a made-up school, with `grade` (7–12), `sex` and `race`, from a model with homophily and friends of friends (`make_school.py`). For learning, not for findings. |
| `vis-institutions.gdf` | the institutions of visualization researchers, where they are, how many papers each has, and how often each pair has written together (OpenAlex). |
| `mcfarland-classroom.gdf` | 691 remarks made in one high school class, each with the minute it was made (Bender-deMoll and McFarland 2006). |

Datasets that come with R packages (igraphdata, sand) are under the GPL and
aren't included; the first recipe shows how to open them yourself.

# Network data

## Networks from R [Basic]{.level}

**You want** to open a network you have in R (an igraph object, a statnet
network, or tables written by `write.csv`).

::: ingredients
**Ingredients:** `makeFromRData` · `makeFromCSV` · `makeFromGraphML`
:::

GUESS reads R's own files without R. Save the object in R and open the
file:

```{.python .norun}
# in R: save(karate, file="karate.rda")          (an igraph object)
makeFromRData("karate.rda", "karate")
# in R: save(lazega, file="lazega.rda")           (a statnet network)
makeFromRData("lazega.rda", "lazega")
# in R: write_graph(g, "g.graphml", "graphml")
makeFromGraphML("g.graphml")
```

Tables work too. R's `write.csv(as_edgelist(g))` writes an edge list whose
header is `"V1","V2"`, and a data frame of vertex attributes whose first
column holds the names; GUESS reads the pair as an edge table and a node
table:

```python
with open("ties.csv", "w") as f:
    f.write('"V1","V2"\n"Ann","Bob"\n"Bob","Cat"\n"Cat","Ann"\n"Cat","Dan"\n')
with open("people.csv", "w") as f:
    f.write('"name","age"\n"Ann",34\n"Bob",29\n"Cat",41\n"Dan",NA\n')
makeFromCSV("ties.csv", "people.csv")
g.nodes >> table(age, degree)
```

**How it works.** `makeFromRData` reads `.rda`, `.RData` and `.rds` files:
an igraph object's vertex names become the node names and its other
vertex and edge attributes become fields; a statnet network keeps its
attributes too (and networkDynamic's spells, as ranges). A square matrix
is an adjacency matrix, directed unless it is symmetric (`directed=false`
reads an asymmetric 0/1 matrix as undirected, as igraph's `mode="max"`
does). In GraphML, igraph's `name` attribute names the nodes. In every
format R's `NA` is a missing value: Dan's age is blank, not a category
called "NA".

**Pitfalls.** The datasets of R packages are under the packages' own
licences (igraphdata's and sand's are the GPL); you can open them, but
check the licence before passing them on.

## A first look [Basic]{.level}

**You want** the basic facts about a network: its size, whether it is
directed, weighted or simple, who is linked to whom, and whether it hangs
together.

::: ingredients
**Ingredients:** `karate.gdf` · `org-lawfirm.gdf` · `isSimple` · `isConnected` · `degree`, `strength`
:::

```python
makeFromGDF("karate.gdf")
print(len(g.nodes), len(g.edges), isSimple(), isConnected())
[(v, v.degree, v.strength, sorted(n.name for n in v.getNeighbors())[:6]) for v in [m1, m34]] >> table(columns=["member", "degree", "strength", "first neighbours"])
```

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "advice");
print(len(g.nodes), len(g.edges), isConnected(), isConnected(mode="strong"))
```

**How it works.** Every GUESS edge has a `weight` (1 unless the file
gives one), so there is no separate test for a weighted graph; a node's
`strength` is the sum of its edges' weights, as R's `strength`. The karate
club's instructor, `m1`, has 16 friends, and the weights (how many
settings each pair met in) add up to 42.

The law firm's advice network is directed: an attorney asks another for
advice. Ignoring direction, every one of the 71 attorneys can reach every
other (`isConnected()`, R's `is_connected(g, mode="weak")`), but not by
following the arrows (`mode="strong"`, R's `mode="strong"`): an
attorney whom nobody asks for advice can reach others but can't be
reached.

**Pitfalls.** `remove(relation != "advice")` keeps one of the file's
three relations; the others are back with `undo()`.

# Describing a network

## Degree and its distribution [Basic]{.level}

**You want** the degree distribution as numbers, and to know whether
well-connected nodes link to each other.

::: ingredients
**Ingredients:** `karate.gdf` · `degreeDistribution` · `neighborMean` · `plotScatter`
:::

```python
makeFromGDF("karate.gdf")
p = degreeDistribution()
[(k, round(p[k], 3)) for k in range(len(p)) if p[k] > 0] >> table(columns=["degree", "share"])
```

```python
neighborMean(degree)
plotScatter(degree, neighbor_degree)
lowest(degree, 3) >> table(degree, neighbor_degree, digits=1)
highest(degree, 3) >> table(degree, neighbor_degree, digits=1)
```

**How it works.** `degreeDistribution()` gives the share of nodes with
each degree, from 0 up (R's `degree_distribution`; `cumulative=true` for
the share with at least k). In the club, a third of the members have
exactly two friends, and two have more than 15.

`neighborMean(degree)` stores each node's average over its neighbours in
the field `neighbor_degree` (R's `knn`). The members with one or two
friends are friends of the hubs, so their neighbours' mean degree is high;
the hubs' friends are mostly members with few ties. The scatter plot falls
from left to right, the signature of a network whose hubs don't link to
each other (degree assortativity, in a later recipe, puts a number on it).

## Who is central? [Basic]{.level}

**You want** the usual centrality scores, with R's conventions in mind.

::: ingredients
**Ingredients:** `karate.gdf` · `org-lawfirm.gdf` · `closeness`, `betweenness`, `weigenvector`, `hub`, `authority` · `edgeBetweenness`
:::

```python
makeFromGDF("karate.gdf")
highest(betweenness, 3) >> table(degree, closeness, betweenness, weigenvector, digits=3)
```

```python
edgeBetweenness(weight=weight)
highest(edge_betweenness, 3) >> table(weight, edge_betweenness, digits=1)
```

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "advice");
highest(authority, 3) >> table(hub, authority, status, digits=4)
```

**How it works.** Centralities are node fields, computed when first read.
The instructor (`m1`) and the president (`m34`) lead on degree,
closeness and betweenness, as one would expect of the two people the club
split around. On eigenvector centrality, which rewards ties to central
members, member 33 edges out the instructor: he is linked to the
president and to the president's best-connected friends.

Three conventions differ from R's, and they matter when comparing numbers.
`closeness` is (n − 1) over the sum of distances, as R's sna package
gives it; igraph's `closeness` leaves out the n − 1 (`m1`: 0.569 here,
0.0172 in igraph), so the ranking is the same. `weigenvector` reads the
tie weights, as igraph's `eigen_centrality` does when there are any
(`eigenvector`, like networkx, ignores them), and has length 1
where igraph scales the largest to 1, and `hub` and `authority` add up to
1 and leave self-loops out (igraph's `hub_score` counts them). Edge
betweenness is the last: R's `edge_betweenness(g)` reads a weight as a
*length*, while the edge field `wbetweenness` treats it as a strength (a
heavier tie is a shorter path). `edgeBetweenness(weight=weight)` follows
R: the top edges are `m20`–`m34`, `m1`–`m20` and `m1`–`m32`, the light
ties that become the cheapest routes between the two camps.

In the advice network, hubs are attorneys who ask good sources and
authorities are the ones asked by good askers; the top authorities are
partners.

## Cohesion: cliques, cores, density and transitivity [Basic]{.level}

**You want** to measure how tightly knit a network, or part of it, is.

::: ingredients
**Ingredients:** `karate.gdf` · `org-lawfirm.gdf` · `cliqueCensus` · `largestCliques` · `coreness` · `density` · `transitivity` · `reciprocity` · `dyadCensus`
:::

```python
makeFromGDF("karate.gdf")
cliqueCensus()
largestCliques() >> table
```

```python
highest(coreness, 6) >> table(coreness, degree)
print(density(), transitivity(), m1.clustering, m34.clustering)
```

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "advice");
print(reciprocity(), reciprocity("dyad"))
dyadCensus()
```

**How it works.** A clique is a set of nodes all linked to each other.
The club has 45 triangles, 11 cliques of four and two of five, both of
which contain the instructor and members 2, 3 and 4 (R's `cliques` and
`largest_cliques`). The *k*-core is the largest part of the network in
which everyone has at least *k* neighbours inside it, and `coreness` is
the largest *k* for each node (R's `coreness`): the instructor's inner
circle forms the 4-core.

Density is the share of possible ties present: 0.139 for the club.
`transitivity()` is the share of connected triples that close into
triangles, 0.256, and each node's `clustering` is the same share among its
own neighbours, 0.15 for the instructor and 0.11 for the president (R's
`transitivity(g, "global")` and `"local"`).

For directed ties, `reciprocity()` is the share of ties returned (0.39 in
the advice network: an attorney who asks for advice is usually not asked
back), and `reciprocity("dyad")` the share of linked pairs whose tie runs
both ways. `dyadCensus()` counts the pairs that are mutual, asymmetric or
unlinked (R's `dyad_census`).

## Connectivity and distances [Intermediate]{.level}

**You want** to know whether a network is in one piece, how far apart its
nodes are, and how easily it falls apart.

::: ingredients
**Ingredients:** `us-airports.gdf` · `weakComponentClusters` · `giantComponent` · `averagePathLength` · `diameter` · `cutNodes` · `nodeConnectivity` · `edgeConnectivity` · `distances`
:::

```python
makeFromGDF("us-airports.gdf")
print(isConnected(), [len(c) for c in weakComponentClusters()])
subgraph(giantComponent());
print(len(g.nodes), averagePathLength(), diameter(), transitivity())
print(nodeConnectivity(), edgeConnectivity(), len(cutNodes()))
```

```python
distances(ATL, BOS)
distances(ATL)
highest(geodesic, 3) >> table(geodesic, city)
```

**How it works.** The US airport network has 549 airports. All but eight
are in one component; two groups of four are linked only among
themselves. Inside the giant component a traveller needs 3.2 flights on
average, and never more than 7 (R's `mean_distance` and `diameter`).

Connectivity asks how many nodes, or edges, must go before the network
breaks apart (R's `vertex_connectivity` and `edge_connectivity`). For the
airports the answer is one: many small airports hang on a single route,
and 58 airports are *cut nodes*, whose loss would strand somebody (R's
`articulation_points`). `distances(a, b)` is the number of hops between
two nodes, and `distances(a)` stores the hops from `a` to everyone in the
field `geodesic` (R's `distances(g, v=)`): from Atlanta, the farthest
airports are Alaskan villages five flights away. `distances()` returns the
whole matrix.

**Pitfalls.** `averagePathLength()` and `diameter()` ignore direction and
weights unless asked: `directed=true` follows direction, as R does by
default, and `weight=` reads an edge field as each edge's length.

## Splitting a network: communities and the Fiedler vector [Intermediate]{.level}

**You want** to divide a network into groups, and to check the division
against something known.

::: ingredients
**Ingredients:** `karate.gdf` · `fastGreedyClusters` · `matchClusters` · `spectrum` · `spectralBisection` · `roc`
:::

```python
makeFromGDF("karate.gdf")
fastGreedyClusters(weight=weight)
matchClusters(fastgreedy_class, club, contingency=true)
```

```python
spectrum(weight=weight)[:4]
left, right = spectralBisection(weight)
roc(fiedler, club == "Officer");
```

**How it works.** `fastGreedyClusters` merges groups while modularity
improves (Clauset, Newman and Moore 2004; R's `cluster_fast_greedy`). On
the weighted club it finds three groups with modularity 0.435: one is the
officers' side with a single member of the instructor's, the other two
split the instructor's side.

The spectral method looks for a single cut. The eigenvalues of the
Laplacian start at 0 (one zero per piece of the network), and the next one,
the *algebraic connectivity*, is small when the network nearly falls in
two (1.19 for the weighted club). Its eigenvector, the Fiedler vector,
gives each node a number, and the signs split the nodes. `roc` asks how
well that number separates the two sides of the real split: an AUC of 1
means that every member is on the side they joined, which is exactly how
the method is usually shown off on this network.

**Variations.** `spectrum(weight=weight, vectors=true)` returns the
eigenvectors too (R's `eigen(laplacian_matrix(g))`).

## Mixing: assortativity [Basic]{.level}

**You want** to know whether nodes link to others like themselves.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `assortativity` · `mixingMatrix`
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "cowork");
remove(status != "partner");
toUndirected();
remove(weight < 2);
print(assortativity(office, categorical=true), assortativity(practice, categorical=true), assortativity())
mixingMatrix(office)
```

**How it works.** The five lines before `print` build the network that
statistical texts usually call "Lazega's lawyers": the 36 partners, linked
when both said they worked with the other (`weight < 2` drops the ties
only one side reported), 115 ties in all. We use it again in the
modelling recipes.

`assortativity(field, categorical=true)` is Newman's assortativity
coefficient (R's `assortativity_nominal`): 0 when ties ignore the field, 1
when they never cross it. Office matters more than practice (0.51 against
0.24). Without a field, `assortativity()` is the correlation between the
degrees at either end of a tie (R's `assortativity_degree`); at −0.17,
busy partners tend to work with less busy ones. The `mixingMatrix` shows
where the ties go: 85 of the 115 stay within an office (the diagonal counts
each of them from both ends, 170 in all, as networkx does), and
Providence's partners work only with the other two offices.

# Random graph models

## Is that a lot? Comparing with random graphs [Intermediate]{.level}

**You want** to know whether a statistic of your network is unusual, by
comparing it with random networks that share some of its features.

::: ingredients
**Ingredients:** `karate.gdf` · `cugTest` · networkx
:::

```python
makeFromGDF("karate.gdf")
cugTest("transitivity")
```

```python
import networkx as nx
def communities(G):
    return len(nx.community.greedy_modularity_communities(G))
cugTest(communities, samples=200)
```

**How it works.** `cugTest` (a conditional uniform graph test) draws
random networks on the same nodes and compares. The `"density"` model
keeps the number of edges and places them at random (R's
`sample_gnm`); the `"degrees"` model keeps every node's degree and swaps
edge ends (R's `sample_degseq`, or `rewire` with `keeping_degseq`).

The club's transitivity, 0.256, is far above what 78 random edges give
(about 0.13), but not above what its degrees alone produce (0.22, with the
observed value inside the middle 95% of the random draws). Much of the
clustering comes with the hubs: two friends of a member with 16 friends
are quite likely to know each other.

Any statistic works if you write it as a function of a networkx graph. The
fast greedy method finds three communities in the club, against about five
in random networks of either kind: so the club's groups are fewer and
larger than chance would give, which is what real structure looks like.

**Pitfalls.** A function gets an unweighted networkx graph, so this
community count ignores the weights (it is still 3).

## Is that a lot, when ties have a direction? [Intermediate]{.level}

**You have** a directed network, where a tie from A to B may or may not
be returned. **You want** to test a count of patterns in it against
random networks that are fair to that.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `cugTest` (`models=["gnp", "density", "man"]`, `chart=true`) · `plotHistogram(mark=)`
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "friends");
r = cugTest("mutual", models=["gnp", "density", "man"])
r >> table
```

```python
t = cugTest("030T", models=["density", "man"], chart=true)
t >> table
```

**How it works.** The 71 lawyers named 575 friends among themselves,
and 176 of the pairs named each other. Is that a lot? Three null models
answer in turn. `"gnp"` ties each ordered pair with the network's
density (0.116) as its chance, so the number of ties varies from draw
to draw (R's `sample_gnp`, or sna's `rgraph`); `"density"` keeps exactly
575 ties and scatters them (`sample_gnm`). Both give about 33 mutual
pairs, and none of the 200 draws comes near 176: friendship in the firm
is returned far more often than chance would return it. The third model,
`"man"` (sna's `rguman`, the U|MAN distribution of Holland and
Leinhardt), keeps the *dyad census*: exactly 176 mutual pairs, 223
one-way pairs and 2,086 empty ones, placed at random. It can't test the
mutual count, which it holds fixed (every draw has 176 and both
p-values are 1), but it is the right baseline for anything built on
top of reciprocity.

The second test shows why. A transitive triad, `030T` in the triad
census, is three people with three one-way ties, A → B, B → C and
A → C. The firm has 109. Under the density model that is far *too
few*: 575 one-way ties scattered at random make about 368. Under U|MAN
it is far too many: with most friendship returned, only 223 one-way ties
are left to make such triads, and at random they make about 31 (95% of
draws between 20 and 44). The first model reads the firm's reciprocity
as a shortage of hierarchy; the second, which allows for it, finds more
ordered triads than chance, the reverse conclusion. `chart=true` draws
each model's 200 values as a histogram with the observed count marked.

Any statistic is a count of some pattern, so a count can be named as an
ERGM term (`"mutual"`, `"triangle"`, `"nodematch(office)"`,
`"kstar(2)"`) or, in a directed network, as a triad type. The table's
`.draws` keeps each model's simulated values, for a chart of your own:

```python
plotHistogram(t.draws["man"], 30, title="030T triads at the firm's dyad census", mark=109);
```

`mark=` draws a dashed line at a value and stretches the bins to take
it in, so the observed count shows even when it lies far outside the
simulated ones, as it does here.

**Pitfalls.** With 200 draws the smallest p-value possible is 1/201 ≈
0.005, which is what both models report; raise `samples=` for a finer
one. A model can't test what it holds fixed: compare the mutual count
under `"man"`, or degree centralization under `"degrees"`.

**See also.** [*SNA: Is the network itself unusual? (CUG tests)*](GUESS-for-sna.html#is-the-network-itself-unusual-cug-tests-intermediate) and [*SNA: Reciprocity, triads and status*](GUESS-for-sna.html#reciprocity-triads-and-status-intermediate).

## Triads without simulation, and a test of a theory [Advanced]{.level}

**You have** a directed network and a theory of which triads it should
favour: a ranking, say, in which ties run from lower to higher and
rarely come back round. **You want** exact expectations to compare the
triad census with, and one number that says whether the theory fits.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `triadTest`
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "friends");
t = triadTest()
```

**How it works.** The last recipe drew 200 random networks with the
firm's dyad census (U|MAN) and found that they make about 31 transitive
triads, with 95% of them between 20 and 44. Holland and Leinhardt (1975)
worked out the mean and the covariance of all 16 triad counts under that
model exactly, so no simulation is needed. `triadTest()` prints them
beside the observed counts: 030T has an expectation of 30.6 and a
standard deviation of 5.46, so the firm's 109 is 14.4 standard
deviations above it. The simulated answer was right; the exact one is
free of chance and takes a hundredth of a second. The table says more
than the one count did. Triads in which a mutual pair both name a
third person, or are both named by one (120U, 120D), and the nearly or
fully reciprocated 210 and 300 are 20 or so standard deviations too
common (19.7 to 26.2), while chains
(021C, A → B → C with nothing between A and C) are 10 too rare. There
is one cycle (030C) where chance gives 10.

A theory says which of these should be common. Wasserman and Faust
write it as a weight for each triad type, and their *tau* statistic is
the weighted sum of the counts, less its expectation, over its standard
deviation, using the covariances so that triads sharing ties aren't
counted as independent evidence:

```python
ranking = {"030T": 1, "120U": 1, "120D": 1, "300": 1, "021C": -1, "030C": -1}
round(triadTest(ranking, show=false)["tau"], 1)
```

Here the ranking gets +1 for each triad it predicts (the transitive
ones) and −1 for each it forbids (chains and cycles); types left out
weigh 0. tau is 24.6, where anything above about 1.65 supports the
theory at the 5% level. Dropping all but the two purest types,
`{"030T": 1, "030C": -1}`, still gives 13.8.

**Pitfalls.** tau tests the weights you give it against chance, not
against other theories: a model of cliques that favours 300 and 210
would also score highly here. Compare the z-scores of the types on
which two theories disagree. And a census compared with a handful of
simulations is noisy: *SNA: Reciprocity, triads and status* gets z =
+10.5 for transitive triads among the political blogs from 20 random
networks, where `triadTest` on the same data gives +8.2.

**See also.** [*SNA: Is the hierarchy really a hierarchy?*](GUESS-for-sna.html#is-the-hierarchy-really-a-hierarchy-intermediate).

## Classic random graph models [Basic]{.level}

**You want** to generate the standard random graphs and see how they
differ from each other.

::: ingredients
**Ingredients:** `makeErdosRenyiRandom` · `makeWattsStrogatz` · `makeBarabasiAlbertRandom` · `makeConfigurationModel` · `makeLattice` · `isIsomorphic`
:::

```python
makeErdosRenyiRandom(100, 0.02, seed=1)
print(isConnected(), [len(c) for c in weakComponentClusters()][:3], averagePathLength(), transitivity())
makeBarabasiAlbertRandom(1, 1, 99, seed=1)
print(max(g.nodes.degree), averagePathLength(), diameter())
```

```python
rows = []
for p in [0, 0.001, 0.01, 0.05, 0.1, 0.5]:
    makeWattsStrogatz(1000, 10, p, endpoints=true, seed=1)
    rows.append((p, round(transitivity(), 3), round(averagePathLength(), 2)))
rows >> table(columns=["p", "clustering", "mean distance"])
```

```python
makeFromGDF("karate.gdf")
makeConfigurationModel(degree, method="connected", seed=1)
print(isConnected(), transitivity())
makeLattice([5, 5, 5])
print(len(g.nodes), len(g.edges))
```

**How it works.** An Erdős–Rényi graph links each pair with the same
chance (R's `sample_gnp`). With 100 nodes and a mean degree of about 2 it
isn't connected: 86 nodes are in one large component, the rest in
fragments, and clustering (0.05) is close to the density. Preferential attachment
(Barabási and Albert 1999; R's `sample_pa`) adds nodes one at a time, each
linking to existing nodes in proportion to their degree; with one edge per
newcomer the result is a tree whose largest hub has 13 links, with
paths (5.1 hops on average, 11 at most) about as long as the random
graph's.

Watts and Strogatz (1998) start from a ring in which each node is linked
to its ten nearest neighbours, then rewire a share p of the edge ends.
The table shows their famous result: rewiring one end in a hundred cuts
the mean distance from 50 to under 7 hops, while clustering hardly
changes. `endpoints=true` rewires each end with chance p, as igraph's
`sample_smallworld` does; without it GUESS rewires each edge with chance p,
about half as many.

`makeConfigurationModel(degrees)` draws a network with given degrees (R's
`sample_degseq`): `method="connected"` gives a simple, connected one by
random edge swaps (igraph's `"vl"` method), `method="simple"` rejects
draws with loops or repeated edges. `makeLattice(dims)` builds a lattice
in any number of dimensions (R's `make_lattice`), and `makeComplete` and
`makeStar` the other fixed shapes. `isIsomorphic("other")` asks whether
two graphs have the same shape (R's `isomorphic`).

**Pitfalls.** When a few nodes have very high degree (as in the karate
club), rejection would take millions of draws, so `method="simple"`
randomizes a graph with those degrees by edge swaps instead: quick, and
close to uniform rather than exactly so.

# Statistical models of ties

## An exponential random graph model [Advanced]{.level}

**You want** to explain which partners work together, by their
attributes and by the tendency of collaborators to share collaborators.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `ergmStats` · `ergm` · `anova` · `compareModels`
:::

```python
import math
makeFromGDF("org-lawfirm.gdf")
remove(relation != "cowork");
remove(status != "partner");
toUndirected();
remove(weight < 2);
Node.corporate = 0
(practice == "corporate").corporate = 1
ergmStats(edges + kstar(2) + kstar(3) + triangle)
```

```python
f0 = ergm(edges + nodecov(seniority) + nodecov(corporate) + nodematch(practice) + nodematch(gender) + nodematch(office))
f1 = ergm(edges + gwesp(math.log(3)) + nodecov(seniority) + nodecov(corporate) + nodematch(practice) + nodematch(gender) + nodematch(office), seed=1)
f1 >> table
```

```python
anova(f0, f1) >> table
```

**How it works.** An exponential random graph model (ERGM) gives the
probability of the whole network as a function of counts of
configurations: edges, stars, triangles, ties between alike nodes. Its
coefficients say how each count raises or lowers the odds of a tie,
holding the others fixed (Frank and Strauss 1986; Hunter et al. 2008).
GUESS writes the formula as statnet's `ergm` does, and `ergmStats`
computes the counts (R's `summary(net ~ ...)`): 115 ties, 926 two-stars,
2681 three-stars and 120 triangles.

`f0` has only dyad-independent terms: it is a logistic regression on the
pairs. `f1` adds `gwesp`, a geometrically weighted count of the partners
two collaborators share, which captures the triangles without the
degeneracy of a raw triangle count; it is fitted by Markov chain Monte
Carlo maximum likelihood. Its terms say, in order: partners who have
been with the firm longer have fewer collaborators; corporate lawyers
have more; and partners of the same practice, gender and office work
together more than others, office most of all (1.16 on the log-odds
scale, odds about three times higher). The `gwesp` coefficient, 0.61, is
the tendency of collaborators to have collaborators in common, over and
above all of that.

`anova` is R's analysis of deviance for nested models: the null deviance
(every pair a coin flip), then the deviance each model explains. Adding
`gwesp` lowers it by 48, a large improvement for one parameter.

**Pitfalls.** The MCMC fit depends on its random draws, so `seed=`
makes it repeatable; refit with another seed to see how much the
estimates move (by much less than their standard errors, at the
defaults). The firm's `seniority` counts years, so its sign is the
reverse of analyses that use a seniority rank.

## Does the model fit? [Intermediate]{.level}

**You want** to check an ERGM by simulating networks from it and comparing
them with the real one on statistics the model wasn't fitted to.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `ergm` · `ergmGOF`
:::

```python
import math
makeFromGDF("org-lawfirm.gdf")
remove(relation != "cowork");
remove(status != "partner");
toUndirected();
remove(weight < 2);
Node.corporate = 0
(practice == "corporate").corporate = 1
fit = ergm(edges + gwesp(math.log(3)) + nodecov(seniority) + nodecov(corporate) + nodematch(practice) + nodematch(gender) + nodematch(office), seed=1)
ergmGOF(fit, samples=100, chart=true)
```

**How it works.** `ergmGOF` (R's `gof`) simulates networks from the fitted
model and compares them with the observed network on the model's own
statistics, the degree distribution, the edgewise shared partners (for each
tie, how many partners the two ends share) and the distances. A model that
fits should put each observed value within the range of the simulated
ones; `chart=true` draws them as statnet's box plots.

The model's own statistics come back close to the observed ones (115
ties against 120 on average), which says the fit converged, and none of
the 50 statistics falls outside the simulated range. The closest call is
in the shared partners: 29 ties have exactly two partners in common,
against 21 in the average simulated network. The model is short of such
ties, though not significantly so.

**More models.** The SNA book has the variants: [*SNA: Which ERGM fits better, and can I trust it?*](GUESS-for-sna.html#which-ergm-fits-better-and-can-i-trust-it-advanced), ties that are counts ([*SNA: valued ERGM*](GUESS-for-sna.html#when-ties-are-counts-valued-ergm-advanced)), a survey of individuals ([*SNA: egocentric ERGM*](GUESS-for-sna.html#a-network-model-from-a-survey-of-individuals-egocentric-ergm-advanced)), rankings ([*SNA: rank ERGM*](GUESS-for-sna.html#when-people-rank-each-other-rank-ergm-advanced)), uncertainty ([*SNA: Bayesian ERGM*](GUESS-for-sna.html#how-sure-are-we-about-an-ergm-bayesian-ergm-advanced)), terms that count only part of the network ([*SNA: ERGM operators*](GUESS-for-sna.html#count-a-pattern-only-where-it-matters-ergm-operators-advanced)), ties that form and dissolve ([*SNA: TERGM*](GUESS-for-sna.html#how-do-ties-form-and-how-long-do-they-last-tergm-advanced)), and actors who change their ties over time ([*SNA: Is reciprocity or transitivity driving change?*](GUESS-for-sna.html#is-reciprocity-or-transitivity-driving-change-advanced), [*SNA: SAOM by maximum likelihood and Bayes*](GUESS-for-sna.html#does-the-estimate-depend-on-the-method-saom-by-maximum-likelihood-and-bayes-advanced), [*SNA: Let a network change in continuous time*](GUESS-for-sna.html#let-a-network-change-in-continuous-time-advanced)).

## Can I trust the simulations behind the fit? (MCMC diagnostics) [Advanced]{.level}

**You have** an ERGM fitted by Markov chain Monte Carlo. **You want** to
know whether the simulated networks it rests on are a fair sample, before
believing its standard errors or its goodness of fit.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `ergm` (`interval=`) · `ergmDiagnostics`
:::

```python
import math
makeFromGDF("org-lawfirm.gdf")
remove(relation != "cowork");
remove(status != "partner");
toUndirected();
remove(weight < 2);
Node.corporate = 0
(practice == "corporate").corporate = 1
fit = ergm(edges + gwesp(math.log(3)) + nodecov(seniority) + nodecov(corporate) + nodematch(practice) + nodematch(gender) + nodematch(office), seed=1)
d = ergmDiagnostics(fit)
d >> table
```

**How it works.** An MCMC fit doesn't draw independent networks. It
starts from one and toggles ties a few at a time, so each network in its
sample is a small edit of the one before. `ergmDiagnostics` (statnet's
`mcmc.diagnostics`) asks of the 2,000 networks sampled at the final
estimates whether they behave as a sample should. Each statistic gets a
row. `autocorrelation` is the correlation between one network's value
and the next's: about 0.6 here, falling to about 0.13 five networks
apart and to nothing by fifty. `ess`, the effective sample size, turns
that into a count: the 2,000 correlated networks are worth about 400
independent ones. `gewekeZ` compares the mean of the first tenth of the
chain with that of the last half (Geweke 1992); a chain that was still
drifting away from where it started would give a large z. `diffZ` asks
whether the sample's mean matches the observed network's value, as it
should at the maximum likelihood estimate. Every row passes: no single
Geweke or mean test has p below 0.08.

The joint tests, printed above the table, take all seven statistics
together. The joint Geweke test agrees with the rows (chi-squared 7.7 on
7 degrees of freedom, p = 0.36): the start and the end of the chain look
alike. The joint mean test does not: the sample means and the observed
values differ (chi-squared 22.6, p = 0.002), although no single row does.
The reason is in the cross-correlations, also printed: every statistic
moves with every other (correlations from 0.76 to 0.98), because a network
with a few more ties has more of everything. Seven small differences that
all point the same way add up to a large one. statnet sees the same on
this model (its omnibus test gives p = 0.02). The remedy is more toggles
between sampled networks. statnet's default, which GUESS follows, is
1,024; try five times that:

```python
fit2 = ergm(edges + gwesp(math.log(3)) + nodecov(seniority) + nodecov(corporate) + nodematch(practice) + nodematch(gender) + nodematch(office), seed=1, interval=5000)
ergmDiagnostics(fit2, chart=false) >> table
```

The lag-1 autocorrelations drop to about 0.15, the effective sample size
rises to about 1,400 for the same 2,000 networks, and the joint tests
are both content (Geweke p = 0.88, mean test p = 0.12). The coefficients
barely move (`nodematch.gender`, the largest change, goes from 0.58 to
0.60, a tenth of its standard error); what has improved is the evidence
that they are the right ones.

**Pitfalls.** Diagnostics can show that a chain is bad, never that it
is good: a chain stuck in one corner of the space of networks can look
perfectly stationary. A larger `samples=` makes the mean test stricter,
since with 8,000 networks it notices differences too small to matter; read
`diffZ` beside the size of the difference (`mean` against `observed`).
The charts (one trace and one density per statistic) are the quickest
check: a trace should look like noise around a level line.

**See also.** [*SNA: Which ERGM fits better, and can I trust it?*](GUESS-for-sna.html#which-ergm-fits-better-and-can-i-trust-it-advanced) and, for Bayesian fits, whose posterior traces the same command checks, [*SNA: How sure are we about an ERGM? (Bayesian ERGM)*](GUESS-for-sna.html#how-sure-are-we-about-an-ergm-bayesian-ergm-advanced).

## Stochastic block models [Intermediate]{.level}

**You want** to find groups of nodes that link in similar ways, choose how
many groups there are, and get the probability of a tie within and between
them.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `sbmClusters` · `compareClusters` · `makeBlockModel`
:::

```python
makeFromGDF("yeast-modules.gdf")
rows = []
for k in [5, 6, 7, 8, 9, 10]:
    b = sbmClusters(k, degreeCorrected=false, name="sbm%d" % k)
    rows.append((k, round(b.loglik, 1), round(b.icl, 1), round(compareClusters("sbm%d" % k, module, method="ari"), 2)))
rows >> table(columns=["groups", "log-likelihood", "ICL", "match with modules"])
```

```python
b = sbmClusters(7, degreeCorrected=false)
[round(s, 3) for s in b.sizes]
[round(x, 2) for x in b.pi[0]]
print(min(g.nodes.sbm_class_p), transitivity())
```

```python
makeBlockModel([round(s * 134) for s in b.sizes], b.pi)
print(len(g.edges), transitivity())
```

**How it works.** In a stochastic block model each node belongs to one of
k groups, and the chance of a tie depends only on the two groups (Holland,
Laskey and Leinhardt 1983). `sbmClusters(k, degreeCorrected=false)` fits
the plain Bernoulli model by variational EM (Daudin, Picard and Robin
2008), as R's blockmodels package does. `.loglik` grows with every group
added, so it can't choose k; the integrated classification likelihood
(ICL), which charges for each parameter, can. Here it is highest at 7,
narrowly ahead of 8. The column on the right compares each partition with
the seven modules the genes were chosen from (adjusted Rand index, 1 = the
same): with seven groups the model recovers them exactly, and the eighth
group splits one module in two.

The fit carries the model: `.sizes` (each group's share), `.pi` (the
probability of a tie within and between groups) and each node's chance of
belonging to each group (`.memberships`; the largest is the field
`sbm_class_p`). The largest group, the 31 proteasome genes, is linked
with probability 1 inside and rarely outside, and every gene is placed
with near certainty. `makeBlockModel` simulates a network from the fitted
sizes and probabilities, to compare with the real one: 1,312 edges against
1,320, and transitivity 0.76 against the real 0.80.

**Pitfalls.** `degreeCorrected=true` (the default) lets nodes in a group
differ in degree, which usually fits real networks better; use the plain
model when you want R's numbers or the ICL.

## Does the block model reproduce the network? [Intermediate]{.level}

**You have** a network and a few ways of dividing its nodes: known
attributes, or groups found by a block model. **You want** to know which
division the network supports best, and whether a block model built on
it produces networks like the real one.

::: ingredients
**Ingredients:** `highschool-SIMULATED.gdf` · `sbmScore` · `sbmClusters` · `compareClusters` · `cugTest`
:::

```python
makeFromGDF("highschool-SIMULATED.gdf")
rows = [[f, sbmScore(f)["groups"], round(sbmScore(f)["dl"])] for f in [grade, race, sex]]
b = sbmClusters(None)
rows.append(["sbm_class", sbmScore(sbm_class)["groups"], round(sbmScore(sbm_class)["dl"])])
rows >> table(columns=["partition", "groups", "description length"])
```

**How it works.** `sbmScore(field)` scores a division of the nodes as a
degree-corrected block model without fitting anything: the groups are
the ones you give it. The score is Peixoto's *description length*, the
number of nats needed to write down the model and then the network
given the model (graph-tool's `BlockState(g, b=...).entropy()`). Lower
is better, and since every extra group has to be written down too, a
division into many groups wins only if it explains enough ties to pay
for itself. Grade (1,703 nats) beats sex (1,755) and race (1,896), as it
should: the network was simulated with a strong preference for friends
in one's own grade. `sbmClusters(None)` searches for the division with
the shortest description itself, and finds four groups with 1,572 nats,
shorter than grade's. Besides `"dl"`, `sbmScore` returns `"loglik"`,
which always rises with more groups, and `"marginal"`, the plain model's
marginal likelihood, which, like the description length, charges for
them.

Four groups, though the school has six grades. Which students are in
them?

```python
[[k] + [len([v for v in (sbm_class == k) if v.grade == y]) for y in range(7, 13)] for k in range(4)] >> table(columns=["group", "7", "8", "9", "10", "11", "12"])
round(compareClusters(sbm_class, grade, method="ari"), 2)
```

Three of the groups are pieces of single grades: 41 of the 46
seventh-graders, 15 of the 26 eleventh-graders and 14 of the 40
eighth-graders. The fourth holds the other 117 students of every grade.
The adjusted Rand index between the four groups and grade is only 0.23.
With 316 ties among 200 students, 3.2 each, the network is too sparse
to pay for a separate group for every grade, and the shortest
description keeps only the grades whose members stick together most.

A block model can also be checked the way any model can: simulate
networks from it and see whether they look like the real one. `cugTest`
with `models=["dcsbm"]` draws networks with the same number of ties
between every two groups and the same degree for every node (Peixoto's
microcanonical model), a *posterior predictive check* of the fitted
groups:

```python
cugTest("transitivity", models=["degrees", "dcsbm"], field=sbm_class) >> table
```

The real network's transitivity is 0.23. Random networks with the same
degrees give 0.03, and the block model's networks 0.12 (95% of them
between 0.09 and 0.14). The groups explain some of the triangles,
because friends of friends are often in the same group, but about half
of them are left over. That is no surprise here: the network was made
from a model with a term for closing triangles (`gwesp`), which a block
model doesn't have. An ERGM with that term
([An exponential random graph model](#an-exponential-random-graph-model-advanced))
is the next thing to try.

**Pitfalls.** The usual way to draw these networks, matching the ends of
ties at random within each pair of groups and dropping the self-loops
and repeated pairs that result, loses ties: a third of them in the dense
yeast modules above, and the copies' transitivity falls with them.
GUESS instead swaps the ends of the real ties, only between ties that
join the same two groups, so every copy keeps all 316 ties. In very dense
groups few swaps are possible and the copies stay close to the real
network, which makes the check weak there.
The description lengths of different networks can't be compared, only
those of different divisions of the same network.

## Latent factors and cross-validation [Advanced]{.level}

**You want** a model in which ties come from unobserved positions of the
nodes, and an honest measure of how well it predicts ties it hasn't seen.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `latentSpace`
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "cowork");
remove(status != "partner");
toUndirected();
remove(weight < 2);
r0 = latentSpace(model="eigen", layout=false, folds=5)
```

```python
r1 = latentSpace(model="eigen", covariates=[practice], layout=false, folds=5)
r2 = latentSpace(model="eigen", covariates=[office], layout=false, folds=5)
[(m, round(r["auc"], 3), round(r["cv"]["auc"], 3)) for m, r in [("positions only", r0), ("+ same practice", r1), ("+ same office", r2)]] >> table(columns=["model", "AUC on fitted ties", "cross-validated AUC"])
```

**How it works.** Hoff's (2007) latent eigenmodel gives each node a
position u in a few hidden dimensions, and the log-odds of a tie between i
and j is α + u~i~ Λ u~j~. Each dimension's weight in Λ can be positive
(nodes at the same end link) or negative (nodes at opposite ends link), so
the model can express both homophily and its opposite. Covariates add
their own terms, here "same practice" or "same office" (R's
`eigenmodel_mcmc(Y, X)`).

The AUC on the fitted ties flatters any model, because it scores ties the
model has seen. `folds=5` splits the pairs into five groups, refits with
each group left out and predicts it: the cross-validated AUC is about
0.77 with or without the covariates, well below the 0.93 the fitted ties
suggest. The positions already capture most of what office and practice
say about who works with whom.

**Pitfalls.** GUESS fits the eigenmodel by penalized maximum likelihood on
the logit scale, while R's `eigenmodel` uses MCMC and a probit link; its
coefficients are about 1/1.7 of these, and its cross-validated AUC comes
out a little higher. `missing=[(a, b), ...]` leaves chosen pairs out and
returns their predicted chances.

# Inferring networks

## Predicting links from common neighbours [Intermediate]{.level}

**You want** to score unlinked pairs by how likely they are to be linked,
and to measure how good the score is.

::: ingredients
**Ingredients:** `polblogs-sample.gdf` · `roc` · `evaluateLinks`
:::

```python
makeFromGDF("polblogs-sample.gdf")
nbrs = {v: set(v.getNeighbors()) for v in g.nodes}
nodes = list(g.nodes)
score, linked = [], []
for i, a in enumerate(nodes):
    for b in nodes[i + 1:]:
        score.append(len(nbrs[a] & nbrs[b]))
        linked.append(1 if b in nbrs[a] else 0)
r = roc(score, linked)
```

```python
evaluateLinks("all", hide=0.1) >> table
```

**How it works.** Two blogs that link to many of the same blogs are likely
to link to each other. The loop counts the common neighbours of every
pair, 179,700 of them, and `roc` compares the scores of linked and
unlinked pairs (R's ROCR `performance(..., "auc")`). The AUC, 0.91, is the
chance that a random linked pair outscores a random unlinked one.

That AUC is measured on links the score could see, which flatters it.
`evaluateLinks` does it honestly: it hides 10% of the links, scores every
unlinked pair from the rest, and asks how the hidden links rank. The
common-neighbour score still reaches an AUC of 0.91, and Adamic and Adar's
weighting (a rarely linked common neighbour counts more) does as well.

## Correlation networks and many tests [Intermediate]{.level}

**You want** to link genes whose expression rises and falls together,
keeping only the correlations that are unlikely to be chance.

::: ingredients
**Ingredients:** `yeast-cell-cycle-expression.csv` · `adjustP` · `localFDR` · `makeFromPartialCorrelations`
:::

The expression file has a row per gene. The cell-cycle and DNA replication
genes, with one row per time point, make the table these methods expect:

```python
import csv, math
import numpy as np
rows = list(csv.DictReader(open("yeast-cell-cycle-expression.csv")))
genes = [r for r in rows if "cell cycle" in r["process"] or "DNA replication" in r["process"]]
times = [c for c in rows[0] if c.startswith("t")]
with open("cellcycle-samples.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(["time"] + [r["gene"] for r in genes])
    for t in times:
        w.writerow([t] + [r[t] for r in genes])
print(len(genes), "genes,", len(times), "samples")
```

```python
X = np.array([[float(r[t]) for t in times] for r in genes])
corr = np.corrcoef(X)[np.triu_indices(len(genes), 1)]
z = np.arctanh(corr) * math.sqrt(len(times) - 3)
p = [math.erfc(abs(x) / math.sqrt(2)) for x in z]
q = adjustP(p)
print(len(p), "pairs;", sum(x < 0.05 for x in p), "with p < 0.05;", sum(x < 0.05 for x in q), "with BH q < 0.05")
fdr = localFDR(list(corr), statistic="correlation")
```

```python
makeFromPartialCorrelations("cellcycle-samples.csv", method="correlation", id="time")
makeFromPartialCorrelations("cellcycle-samples.csv", method="partial1", id="time")
```

**How it works.** With 58 genes there are 1,653 pairs, and testing each at
the 5% level would let about 80 through by chance alone. Fisher's
transformation turns each correlation into a z-score, and `adjustP`
corrects the p-values for the number of tests (R's `p.adjust`; the default
is Benjamini and Hochberg's false discovery rate). 443 pairs pass
unadjusted, 268 after the correction.

`localFDR` goes further (Efron 2004; R's fdrtool). Instead of assuming
that unrelated genes have correlations spread as theory says, it estimates
that spread from the bulk of the correlations themselves. Genes of the
cell cycle all move with the cycle, so their "null" correlations are
wider than theory's; only 71 pairs survive that stricter test, and the
estimated share of null pairs, `eta0`, is 0.90.

`makeFromPartialCorrelations` builds the networks directly:
`method="correlation"` links the pairs with BH q below 0.05 (the same 268),
and `method="partial1"` keeps a pair only if no single other gene explains
its correlation away (first-order partial correlations, as in the
literature on gene networks). With 18 samples almost nothing survives
that: one edge.

**Pitfalls.** Eighteen samples is very few for 58 genes. The next recipe
shows the methods built for that.

## More genes than samples: lasso networks [Advanced]{.level}

**You want** a network of direct associations (partial correlations) when
there are more variables than samples.

::: ingredients
**Ingredients:** `yeast-cell-cycle-expression.csv` · `makeFromPartialCorrelations` · `combineGraphs`
:::

```python
import csv
rows = list(csv.DictReader(open("yeast-cell-cycle-expression.csv")))
genes = [r for r in rows if "cell cycle" in r["process"] or "DNA replication" in r["process"]]
times = [c for c in rows[0] if c.startswith("t")]
with open("cellcycle-samples.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(["time"] + [r["gene"] for r in genes])
    for t in times:
        w.writerow([t] + [r[t] for r in genes])
newGraph("ric")
makeFromPartialCorrelations("cellcycle-samples.csv", method="mb", id="time")
newGraph("stars")
makeFromPartialCorrelations("cellcycle-samples.csv", method="mb", select="stars", id="time")
combineGraphs("ric", how="intersection")
print(len(g.edges))
```

**How it works.** A partial correlation is the correlation that remains
between two variables once all the others are held fixed. With 58 genes
and 18 samples it can't be computed directly, so these methods shrink it:
Meinshausen and Bühlmann (2006) regress each gene on all the others with
the lasso, which sets most coefficients to exactly zero, and link the genes
whose coefficients survive (`method="mb"`, R's `huge(x, method="mb")`).
The amount of shrinking decides how many edges there are. RIC, the
default, picks the least shrinking that keeps shuffled, unrelated data
empty: 45 edges. StARS (Liu, Roeder and Wasserman 2010) picks the amount
at which edges stay stable when the samples are resampled: 70 edges here.
`combineGraphs` keeps the edges both networks share, and all 45 of RIC's
are among StARS's 70: the two rules choose different amounts of shrinking
along the same path, so the sparser network sits inside the denser one.

**Pitfalls.** GUESS's RIC follows huge's idea but not its exact
arithmetic, so the amount it picks can differ a little from R's. The graphical
lasso (`method="glasso"`, with `select="stars"`) is the other standard
choice.

## Can a network be recovered from its dynamics? [Advanced]{.level}

**You want** to guess who is linked to whom from nothing but the way
the nodes' values rise and fall over time, and to know which method to
trust.

::: ingredients
**Ingredients:** `makeBlockModel` · `degroot` · `saveRuns` · `makeFromTimeSeries` · `roc`
:::

A method can only be scored on a network whose edges we already know,
so we make one. The truth here is a block model of three groups of ten
nodes, 53 edges in all. On it `degroot` runs DeGroot's (1974) averaging
with noise: at every step each node moves 35% of the way toward its
neighbours' average and then takes a small random shock. Five runs of
200 steps, each from a different random start, go into one file with a
row per step:

```python
makeBlockModel([10, 10, 10], 0.3, 0.02, seed=1)
truth = {frozenset((e.node1.name, e.node2.name)) for e in g.edges}
nbrs = {v.name: {n.name for n in v.getNeighbors()} for v in g.nodes}
runs = [degroot(seed=s, show=false) for s in range(5)]
saveRuns(runs, "runs.csv")
```

Every method gives each ordered pair a score, and `rate` keeps the
larger of a → b and b → a for the pair. `roc` then asks how well the
scores separate the 53 edges from the 382 pairs that are not edges. The
top 53 pairs are the network one would draw from the scores, so the
table also gives the share of them that are real edges, and how many of
the wrong ones are two steps apart in the truth (they share a
neighbour):

```python
def rate(method, file="runs.csv"):
    makeFromTimeSeries(file, day="run", beep="step", method=method)
    best = {}
    for e in g.edges:                     # a -> b and b -> a: keep the larger
        k = frozenset((e.node1.name, e.node2.name))
        best[k] = max(best.get(k, 0), e.weight)
    names = sorted(nbrs)
    pairs = [frozenset((a, b)) for i, a in enumerate(names) for b in names[i + 1:]]
    r = roc([best.get(p, 0) for p in pairs], [p in truth for p in pairs], k=len(truth), show=false)
    top = sorted(pairs, key=lambda p: -best.get(p, 0))[:len(truth)]
    wrong = [tuple(p) for p in top if p not in truth]
    return (method, round(r["auc"], 3), round(r["precision"][len(truth)], 2), len(wrong),
            sum(1 for a, b in wrong if nbrs[a] & nbrs[b]))
[rate(m) for m in ("lagged", "granger", "cgranger", "lasso")] >> table(columns=["method", "AUC", "precision, top 53", "wrong in top 53", "of them two steps apart"])
```

**How it works.** The simplest guess, `method="lagged"`, correlates
each node's value with every other node's value one step later. Its AUC
is 0.97, but 12 of its top 53 pairs are not edges, and every one of the
12 is a pair two steps apart. The reason is the chain of influence. If
A is linked to B and B to C, then A's value today pulls on B's tomorrow,
and B's pulls on C's the day after; since each node keeps most of its
own value from one step to the next, A today still correlates with C
tomorrow. Lagged correlation sees a path and an edge alike.

Granger's (1969) test (`method="granger"`, R's
`lmtest::grangertest(y ~ x, order=1)` for one pair) asks a sharper
question: does A's past help predict C's next value once C's own past is
known? That removes the part of the correlation that came from C simply
persisting, and the wrong pairs fall to 7, though all 7 are still two
steps apart. The path through B remains, because B is not in the
regression. Conditional Granger (Geweke 1984; `method="cgranger"`) puts
every node's past in it, B's included. Given B, A has nothing more to say
about C, so the path is explained away: 3 wrong pairs, only one of them
two steps apart. The lasso of the previous recipe, applied to each
node's next value (`method="lasso"`, neighbourhood selection after
Meinshausen and Bühlmann 2006), is conditional in the same way and does
as well, with the bonus that it sets most coefficients to zero; it keeps
291 of the 870 directed pairs.

Conditioning has a price, which shows when the runs are short:

```python
use("main")
runs = [degroot(seed=s, steps=25, show=false) for s in range(5)]
saveRuns(runs, "runs-short.csv")
[rate(m, "runs-short.csv") for m in ("lagged", "granger", "cgranger", "lasso")] >> table(columns=["method", "AUC", "precision, top 53", "wrong in top 53", "of them two steps apart"])
```

Five runs of 25 steps give 125 transitions, and conditional Granger
fits 31 coefficients for each node from them. Its estimates are mostly
noise: precision 0.34, worse than lagged correlation's 0.49. Plain
Granger, with two coefficients per regression, and the lasso, which
shrinks the many to a few, both reach 0.58. (`use("main")` matters
here: `degroot` runs on the current tab, and the last one opened is
`lasso`.)

**Pitfalls.** The scores rank pairs; they are not tests, and the cut at
53 used the true number of edges, which real data never offers. An
arrow from a Granger score says that A's past predicts B's future, not
that A causes B, and a node nobody measured that drives two others will
link them under every method here. The advantage of the conditional
methods also depends on recording every step. With runs of 2,000 steps
the conditional Granger score and the lasso find all 53 edges; keeping
only every tenth step, they find about two thirds, and nearly all their
mistakes are pairs two steps apart: influence crosses several edges
between recorded rows, so those pairs really do predict one another.

# Processes on networks

## Guessing a label from the neighbours [Basic]{.level}

**You want** to predict a property of a node from the same property of
its neighbours.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `yeast-go-slim.csv` · `neighborMean`
:::

```python
import csv
makeFromGDF("yeast-modules.gdf")
annotated = set(r["gene"] for r in csv.DictReader(open("yeast-go-slim.csv")) if r["term"] == "regulation of cell cycle")
Node.cycle = 0
for v in g.nodes:
    if v.name in annotated: v.cycle = 1
neighborMean(cycle)
wrong = [v for v in g.nodes if (v.neighbor_cycle > 0.5) != (v.cycle == 1)]
print(sum(g.nodes.cycle), len(wrong), round(len(wrong) / 134.0, 3), assortativity(cycle, categorical=true))
```

**How it works.** Genes that interact often take part in the same
processes. Here 21 of the 134 genes are annotated as regulating the cell
cycle, and the label is strongly assortative (0.49). The simplest
predictor labels a gene by the majority of its neighbours
(`neighborMean` stores the share in `neighbor_cycle`), and it gets 14
genes wrong, about one in ten. That is the benchmark the next two recipes
try to beat.

## Autologistic models [Advanced]{.level}

**You want** a statistical model of a 0/1 node label in which each node
leans towards its neighbours' values, and to check it by simulation.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `yeast-go-slim.csv` · `autologistic` · `simulateAutologistic`
:::

```python
import csv, statistics
makeFromGDF("yeast-modules.gdf")
annotated = set(r["gene"] for r in csv.DictReader(open("yeast-go-slim.csv")) if r["term"] == "regulation of cell cycle")
Node.cycle = 0
for v in g.nodes:
    if v.name in annotated: v.cycle = 1
fit = autologistic(cycle, [degree])
```

```python
sims = simulateAutologistic(fit, runs=100, sweeps=200)
values, counts = [], []
for s in sims:
    setField(s, "sim")
    values.append(assortativity(sim, categorical=true))
    counts.append(sum(s.values()))
print(assortativity(cycle, categorical=true), statistics.mean(values), statistics.mean(counts))
```

**How it works.** The autologistic model is a logistic regression in
which a node's chance of a 1 depends on its covariates and on its
neighbours' values (Besag 1975). In the centred form GUESS fits by
default (Caragea and Kaiser 2009, R's ngspatial `autologistic`), the
neighbours enter as departures from what the covariates predict for them,
so the other coefficients keep their plain meaning. `eta`, 0.43, is the
change in a gene's log-odds for each neighbour annotated beyond what its
own covariates predict; the fit is by
maximum pseudolikelihood, which has no trustworthy standard errors, so
GUESS gives none.

Simulation shows what the model believes. `simulateAutologistic` draws
labelings from the fitted model; the draws have about the right number of
annotated genes (25 on average, against 21) but are much more clustered
than the real labels (assortativity 0.74 against 0.49). In networks as
dense as these complexes, a neighbour effect strong enough to explain who
is annotated also packs the 1s into whole modules.

**Pitfalls.** `simulateAutologistic` draws exactly (by coupling from the
past) unless `sweeps=` is given; with an eta this large on a dense network,
the exact draws take too long, and 200 Gibbs sweeps per draw are plenty.

## Kernels and support vector machines [Advanced]{.level}

**You want** to classify nodes using everything the network says about
how close they are, not just their immediate neighbours.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `yeast-go-slim.csv` · `classifyNodes` · `kernelMatrix` · `roc`
:::

```python
import csv, random
makeFromGDF("yeast-modules.gdf")
annotated = set(r["gene"] for r in csv.DictReader(open("yeast-go-slim.csv")) if r["term"] == "regulation of cell cycle")
Node.cycle = 0
for v in g.nodes:
    if v.name in annotated: v.cycle = 1
random.seed(1)
hidden = random.sample(list(g.nodes), 20)
Node.known = None
for v in g.nodes:
    if v not in hidden: v.known = v.cycle
classifyNodes(known, C=10)
print(sum(1 for v in hidden if v.known_svm == str(v.cycle)), "of", len(hidden), "hidden genes right")
roc(known_svm_score, cycle);
```

```python
K = kernelMatrix("diffusion", beta=0.5)
K.row(CDC28, name="near_cdc28")
highest(near_cdc28, 5) >> table(near_cdc28, cycle, digits=3)
```

**How it works.** A graph kernel is a similarity between every pair of
nodes, high for nodes close in the network. The default here is the
pseudo-inverse of the Laplacian, which is large for pairs joined by many
short paths (R: `MASS::ginv(as.matrix(laplacian_matrix(g)))`).
`classifyNodes` trains a support vector machine on that kernel with the
labels it knows (R's kernlab `ksvm` with a kernel matrix) and predicts the
rest. We hid 20 genes' labels and all 20 come back right; three of the
114 known genes end up on the wrong side.

`kernelMatrix` returns a kernel to inspect or reuse: `.row(v)` stores one
node's similarities in a field, here the genes most similar to CDC28, the
cell cycle's master kinase.

**Pitfalls.** Only two of the twenty hidden genes are annotated, so "all
right" is less impressive than it sounds. The AUC printed by `roc`
(0.999) is no fairer: it covers the 114 genes the machine was trained
on. Repeat with other hidden sets (other seeds) before trusting a
number.

## Counts and ranks as outcomes (Poisson and ordinal regression) [Intermediate]{.level}

**You have** a node-level outcome that is not a measurement on a
continuous scale: how many colleagues ask someone for advice (a count),
or someone's rank in an organization (ordered categories). **You want**
to regress it on the nodes' attributes with a model that respects what
kind of number it is.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `org-hightech.gdf` · `nodeRegression` (`family="poisson"`, `family="ordinal"`, `predict=`)
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "advice");
nodeRegression(indegree, [status, seniority, gender, practice, office], family="poisson", predict="expected");
highest(indegree, 5) >> table(indegree, expected, status, office)
```

**How it works.** An attorney's in-degree in the advice network is the
number of colleagues who go to them for advice: a count, never
negative, and more spread out the larger it is. Poisson regression
(R's `glm(family=poisson)`) models its logarithm as a linear function of
the predictors, so each coefficient becomes a *rate ratio* when
exponentiated. Text fields enter as 0/1 dummies against the first value
in sorted order, as R's factors do: `statuspartner` compares partners
with associates, `officeHartford` Hartford with Boston.

Partners are asked about 2.3 times as often as associates with the same
seniority, gender, practice and office (rate ratio 2.29, z = 7.6).
Litigators are asked 17% more than corporate lawyers (p = 0.025), and
the two smaller offices less than Boston: Hartford 0.69 times as often,
Providence 0.59. Once status is known, years with the firm add nothing
(p = 0.43), and nor does gender (p = 0.13). `predict="expected"` stores
each attorney's fitted count, so the table sets the five most sought
after against what the model expects of someone like them: `a26`, asked
by 37 colleagues, would be expected to get about 22.

An ordered outcome needs a different model. Krackhardt's 21 managers
hold one of three ranks: 16 managers (`level` 1), four vice presidents
(2) and the president (3). Does being sought for advice go with rank?

```python
makeFromGDF("org-hightech.gdf")
remove(relation != "advice");
nodeRegression(level, [indegree, tenure], family="ordinal", predict="likeliest");
```

The proportional-odds model (R's `MASS::polr`; McCullagh 1980)
imagines a hidden scale cut into the observed levels at two
*thresholds*, `1|2` and `2|3`, and moves everyone along it by the
predictors. A positive coefficient makes the higher levels likelier.
Each colleague who asks a manager for advice multiplies the odds of
being at a higher level by 1.72 (p = 0.022); years with the firm add
nothing once that is known (odds ratio 1.07, p = 0.42).
`predict="likeliest"` stores each manager's most probable level. The
model places 18 of the 21 correctly: all 16 managers and two of the four
vice presidents. The three it misses are the interesting ones: the president, asked by 13, comes out a vice
president; vice president `m2`, asked by 18 (more than anyone), comes
out the president; and vice president `m14`, asked by 10, comes out a
manager.

**Pitfalls.** A Poisson model assumes the variance equals the mean.
Compare the residual deviance with its degrees of freedom: here 218 on
64 (71 attorneys less 7 coefficients), more than three times as large,
so the counts are *overdispersed* and the standard errors above are too
small. The partners' and offices' effects are large enough to survive
that; litigation's p = 0.025 may not. And the in-degrees aren't
independent observations: one generous asker raises several of them at
once. The ordinal fit rests on 21 managers and five people above the
first level, so its p-values are rough guides at best. For either
model, the QAP and network-autocorrelation recipes in the SNA book allow
for the ties.

**See also.** [*SNA: Do people resemble their contacts beyond their attributes?*](GUESS-for-sna.html#do-people-resemble-their-contacts-beyond-their-attributes-advanced), which fits `nodeRegression` with a logistic model, and [*SNA: Does one relation predict another? (QAP)*](GUESS-for-sna.html#does-one-relation-predict-another-qap-advanced).

## Epidemics in continuous time [Intermediate]{.level}

**You want** to compare how an epidemic spreads on networks of different
shapes, as curves of the typical outbreak over time.

::: ingredients
**Ingredients:** `makeBarabasiAlbertRandom` · `makeSimpleRandom` · `makeWattsStrogatz` · `outbreaks`
:::

```python
rows = []
for model, make in [("preferential attachment", lambda: makeBarabasiAlbertRandom(5, 5, 245, seed=1)),
                    ("random", lambda: makeSimpleRandom(250, 1250, seed=1)),
                    ("small world", lambda: makeWattsStrogatz(250, 10, 0.01, seed=1))]:
    make()
    o = outbreaks(200, beta=0.5, gamma=1.0, continuous=true, curves=true, show=false)
    c = o.curves
    peak = max(c["median"])
    rows.append((model, len(g.edges), round(o.large, 2), peak, round(c["time"][c["median"].index(peak)], 1)))
rows >> table(columns=["network", "edges", "share of large outbreaks", "median peak", "peak time"])
```

```python
o = outbreaks(200, beta=0.5, gamma=1.0, continuous=true, curves=true)
```

**How it works.** In the continuous-time SIR model each infected node
infects each susceptible neighbour at rate β and recovers at rate γ;
`continuous=true` simulates it exactly, event by event (Gillespie's
method, as R's igraph `sir`). `outbreaks` repeats it from random starting
nodes, and `curves=true` records the number infected over time: the
median across runs, with the 10% and 90% quantiles, which is what
`plot(sir(...))` draws in R. The last block charts it for the small world.

The three networks have about the same number of edges, but not the same
epidemics. On the random and preferential-attachment networks the
typical outbreak peaks within two time units at around 90 people infected
at once. On the small world, where most ties are local, the epidemic
creeps around the ring: its peak comes twice as late and is a fraction of
the size.

# Flows

## Gravity models [Advanced]{.level}

**You want** to explain how much flows between places by their sizes and
the distance between them.

::: ingredients
**Ingredients:** `vis-institutions.gdf` · `readMatrix` · `ergm` (Poisson)
:::

```python
import csv, math
makeFromGDF("vis-institutions.gdf")
subgraph(highest(papers, 60));
Node.lpapers = 0.0
for v in g.nodes: v.lpapers = math.log(v.papers)
def km(a, b):
    p1, p2 = math.radians(a.latitude), math.radians(b.latitude)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(math.radians(b.longitude - a.longitude))
    return 6371 * math.acos(max(-1.0, min(1.0, c)))
with open("logkm.csv", "w") as f:
    w = csv.writer(f)
    w.writerow([""] + [v.name for v in g.nodes])
    for a in g.nodes:
        w.writerow([a.name] + [round(math.log(1 + km(a, b)), 4) for b in g.nodes])
logkm = readMatrix("logkm.csv", label="log km")
fit = ergm(sum + nodecov(lpapers) + edgecov(logkm), response="weight", reference="Poisson")
fit >> table
```

```python
print(fit.deviance, fit.glm_aic)
fit.fitted[:5] >> table
```

**How it works.** The gravity model says that the flow between i and j
grows with their sizes and shrinks with the distance between them:
log E(y~ij~) = α + β log(size~i~ · size~j~) + γ log(distance~ij~). Here
the flow is the number of papers two of the 60 largest institutions have
written together, size is each institution's number of papers, and
distance is the great-circle distance between them. With counts as the
response, it is a Poisson regression on the pairs; the valued ERGM with a
Poisson reference and dyad-independent terms is exactly that model, and
GUESS fits it as R's `glm(y ~ ..., family=poisson)` does. `nodecov`
adds each end's log size, and `edgecov` takes the distance matrix.

Collaboration falls with distance (γ = −0.32: ten times as far, about half
as many joint papers) and rises with size (0.62 per unit of log papers at
each end). `fit.deviance` is the residual deviance, `fit.glm_aic` the AIC
as `glm` reports it, and `fit.fitted` lists each pair's count, fitted
value and deviance residual (R's `fitted`, `residuals`).

**Pitfalls.** `fit.aic` is on statnet's scale (relative to the model with
every coefficient 0); compare it only between fits with the same
reference, and use `fit.glm_aic` to compare with `glm`.

## Traffic between places from counts on links [Advanced]{.level}

**You want** to estimate how much traffic goes from each place to each
other place when you can only count the traffic on each link.

::: ingredients
**Ingredients:** `tomogravity`
:::

```python
import random
n = 4
pairs = [(i, j) for i in range(n) for j in range(n)]
links = [("leaves", i) for i in range(n)] + [("arrives", j) for j in range(n)] \
      + [(k, k + 1) for k in range(n - 1)] + [(k + 1, k) for k in range(n - 1)]
def crosses(link, i, j):
    a, b = link
    if a == "leaves": return int(i == b)
    if a == "arrives": return int(j == b)
    return int(i != j and (a < b and i <= a and j >= b or a > b and i >= a and j <= b))
routing = [[crosses(l, i, j) for (i, j) in pairs] for l in links]
random.seed(4)
actual = [0 if i == j else random.randint(5, 50) for (i, j) in pairs]
actual[pairs.index((0, 3))] = 200
loads = [sum(r[k] * actual[k] for k in range(len(pairs))) for r in routing]
est = tomogravity(loads, routing)
out, inn, total = loads[:n], loads[n:2 * n], float(sum(loads[:n]))
gravity = [0 if i == j else out[i] * inn[j] / total for (i, j) in pairs]
[("%d to %d" % (i + 1, j + 1), actual[k], round(gravity[k], 1), round(est[k], 1)) for k, (i, j) in enumerate(pairs) if i != j] >> table(columns=["pair", "actual", "gravity", "tomogravity"])
print(sum(abs(a - b) for a, b in zip(actual, gravity)), sum(abs(a - b) for a, b in zip(actual, est)))
```

**How it works.** Four places sit on a line, 1–2–3–4, and traffic
between them follows the line. Network operators count the traffic on
each link, not between each pair of places; the routing matrix says which
pairs' traffic crosses which link, and the link counts are the routing
matrix times the unknown traffic matrix. There are more unknowns (12
pairs) than links, so the counts alone don't determine it.

Tomogravity (Zhang, Roughan, Duffield and Greenberg 2003; R's
networkTomography `tomogravity`) starts from the gravity guess, each
place sending to each other in proportion to what it sends and what the
other receives, and then moves each flow as little as possible to fit the
link counts. The heavy flow from 1 to 4, which the gravity guess
underestimates (122 against 200), comes back at 167, and the total error
falls from 245 to 174.

**Pitfalls.** The links must include those where traffic enters and
leaves the network (each place's totals): without them the gravity guess
has nothing to start from.

# Experiments on networks

## Experiments with interference [Advanced]{.level}

**You want** to estimate the effect of a treatment when the treated can
affect their untreated friends.

::: ingredients
**Ingredients:** `karate.gdf` · `exposureProbabilities` · `exposureEffects`
:::

```python
makeFromGDF("karate.gdf")
p = exposureProbabilities(5, samples=5000)
highest(p_c01, 3) >> table(degree, p_c11, p_c10, p_c01, p_c00, digits=3)
lowest(p_c01, 3) >> table(degree, p_c11, p_c10, p_c01, p_c00, digits=3)
```

```python
import random, statistics, math
random.seed(3)
Node.treated = false
Node.score = 0.0
est, naive = {}, []
for run in range(300):
    chosen = random.sample(list(g.nodes), 5)
    for v in g.nodes:
        v.treated = v in chosen
        friend = any(n in chosen for n in v.getNeighbors())
        v.score = 10 + 4 * v.treated + 2 * friend + random.gauss(0, 1)
    for r in exposureEffects(score, treated, p, show=false):
        if not math.isnan(r["hajek"]):
            est.setdefault(r["contrast"], []).append(r["hajek"])
    naive.append(statistics.mean(v.score for v in chosen) - statistics.mean(v.score for v in g.nodes if v not in chosen))
rows = [(k, len(v), statistics.mean(v), statistics.stdev(v)) for k, v in est.items()]
rows.append(("treated - untreated", len(naive), statistics.mean(naive), statistics.stdev(naive)))
rows >> table(columns=["contrast", "designs", "mean", "sd"], digits=2)
```

**How it works.** Treat five club members at random. Each member is then
in one of four *exposure classes* (Aronow and Samii 2017): treated with a
treated friend (c11), treated without one (c10), untreated with a treated
friend (c01), or neither (c00). The chance of each class depends on the
network: the instructor and the president, with 16 and 17 friends, have a
treated friend in 98% of designs, while member 12, with one friend, is
untouched three times in four. `exposureProbabilities`
estimates every member's chances by simulating the design.

In the made-up outcome, treatment adds 4 and having a treated friend adds
2, so the true effects against c00 are 6, 4 and 2. `exposureEffects`
weights each member by one over the chance of the class they landed in,
and its Hájek estimates are right on average over 300 random designs. The
plain comparison of treated and untreated members mixes the two effects
and estimates neither. (When no two treated members are friends, c11 is
empty and can't be estimated; those designs are left out of its row.)

**Pitfalls.** The exposure classes are an assumption: here, that only
direct friends matter and one treated friend is as good as five. Other
mappings (`share=` for a share of treated friends) need their own
probabilities.

# Networks in time

## Time slices [Intermediate]{.level}

**You want** to cut a stream of timed interactions into slices and follow
the network from slice to slice.

::: ingredients
**Ingredients:** `mcfarland-classroom.gdf` · `showTime` · `shownOnly` · `makeSnapshots` · `statsOverTime`
:::

```python
makeFromGDF("mcfarland-classroom.gdf")
rows = []
for end in [10, 20, 30, 40, 50]:
    showTime(end, minute, window=10)
    with shownOnly():
        said = [e for e in g.edges if e.visible]
        rows.append((end, len(said), round(density(), 3), round(reciprocity(), 2),
                     round(sum(e.node1.teacher for e in said) / float(len(said)), 2)))
rows >> table(columns=["minutes to", "remarks", "density", "reciprocity", "teachers' share"])
```

```python
makeSnapshots(minute, step=10, window=10, start=0, end=50)
statsOverTime(states=true, measures=["nodes", "edges", "diameter"])
```

**How it works.** Each of the 691 edges is one remark, with the minute it
was made. `showTime(t, minute, window=10)` shows the remarks of the ten
minutes up to t, and inside `with shownOnly():` every measure counts only
what is shown (R's `network.extract`, or slicing with networkDynamic).
The class is busiest in its first ten minutes, when the teachers make
two-thirds of the remarks; after that they make a sixth or so, and in
most slices nearly every pair that talks talks both ways.

`makeSnapshots` saves a state per slice instead, which `statsOverTime`
measures and charts (R's tsna `tSnaStats`; its "diameter" is the
effective diameter, the distance within which 90% of connected pairs
lie). `start=0` makes the slices
(0, 10], (10, 20], ..., rather than starting at the first remark.

**Variations.** Data with spells (a tie on from one time to another) open
with `makeFromSpells`; `isActive(e, onset, terminus)` asks whether a node
or edge is on during a spell (networkDynamic's `is.active`).

# Capstone

## Capstone: a gene network workbench [Advanced]{.level}

**The problem.** A biologist with a few expression samples wants to see
how much the inferred gene network depends on the method, and to look up
the partners of any gene. This recipe builds a workbench:

- a drop-down for the method (tested correlations, first-order partial
  correlations, or the lasso chosen by RIC or StARS) and a slider for
  the false discovery rate;
- a line with the number of edges, and how many are negative;
- genes sized by their number of partners, negative edges in red;
- click a gene to list its partners.

```python
import csv
rows = list(csv.DictReader(open("yeast-cell-cycle-expression.csv")))
genes = [r for r in rows if "cell cycle" in r["process"] or "DNA replication" in r["process"]]
times = [c for c in rows[0] if c.startswith("t")]
with open("cellcycle-samples.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(["time"] + [r["gene"] for r in genes])
    for t in times:
        w.writerow([t] + [r[t] for r in genes])

def build(v=None):
    if method.value == "lasso (StARS)":
        makeFromPartialCorrelations("cellcycle-samples.csv", method="mb", select="stars", id="time")
    elif method.value == "lasso (RIC)":
        makeFromPartialCorrelations("cellcycle-samples.csv", method="mb", id="time")
    else:
        makeFromPartialCorrelations("cellcycle-samples.csv", method=method.value, fdr=rate.value / 100.0, id="time")
    g.nodes.labelvisible = true
    g.edges.color = gray
    (pcor < 0).color = red
    degree >> size(8, 30)
    negative = len(pcor < 0)
    result.text = f"{method.value}: {len(g.edges)} edges ({negative} negative) among {len(g.nodes)} genes"

def partners(n):
    names = sorted(m.name for m in n.getNeighbors())
    who.text = f"{n.name}: {len(names)} partners: " + ", ".join(names[:10])

method = Dropdown(["correlation", "partial1", "lasso (RIC)", "lasso (StARS)"], value="correlation", label="method", onChange=build)
rate = Slider(1, 20, 5, label="false discovery rate (%)", onChange=build)
result, who = Label(""), Label("click a gene")
ui.dock(Panel("Gene network workbench", method, rate, result, who, position="bottom"))
graphevents.clickNode = partners
build()
```

![The workbench: 58 cell-cycle genes linked by tested correlations, negative ones in red](img/app-statistics.png)

**How it works.**

- **The data.** The first lines turn the expression file around, one row
  per sample, as in the correlation recipe.
- **Building.** `build()` runs `makeFromPartialCorrelations` with the
  chosen method; the slider sets the false discovery rate for the two
  tested methods (the lasso methods choose their own amount of
  shrinking). Each change rebuilds the network and restyles it.
- **Looking up.** Clicking a gene lists its partners in the panel.

At a 5% false discovery rate, tested correlations link 268 pairs, 67 of
them negative (genes of opposite phases of the cycle). The lasso keeps
45 (RIC) or 70 (StARS), and first-order partial correlations only one:
with 18 samples the methods disagree by a factor of more than five, which
is the main thing the workbench is for showing.

**Variations.**

- Add a drop-down of GO processes to choose which genes go in.
- Add a button that keeps the current network as a new tab
  (`newGraph`), and use `combineGraphs` to keep the edges two methods
  agree on.
- `exportApp()` shares the workbench as a page.
