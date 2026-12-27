---
title: "GUESS for Biology"
subtitle: "Protein interactions, modules and enrichment, signaling pathways and feedback, expression overlays, with two worked case studies"
---

# Why networks?

Molecular biology is full of relations: proteins bind, kinases
phosphorylate, transcription factors regulate genes, enzymes pass
metabolites along, neurons synapse. A network view asks questions that a
list of genes can't answer:

- Which proteins hold the system together (hubs and bottlenecks)?
- Which genes work together (modules, complexes)?
- How does a signal travel from receptor to response, and where does it
  loop back (pathways, feedback)?
- How does a measurement, such as expression after a treatment, map onto
  that structure?

This book assumes the Kitchen for loading, querying and drawing. Its data
are in the cookbooks' `data` folder:

| file | what it is |
|---|---|
| `yeast-modules.gdf` | 134 budding-yeast genes from seven well-known complexes and pathways (`module`), with the 1,320 interactions STRING scores at 0.7 or more. Edge `score` is STRING's combined confidence, and `experiments`, `databases`, `textmining` and `coexpression` are the evidence behind it. From string-db.org, CC BY 4.0. |
| `brca1-intact.gdf` | BRCA1's interaction neighborhood from IntAct: 1,228 proteins (`uniprot`, `species`, `description`) and 1,439 interacting pairs, with IntAct's `miscore` and the number of experiments behind each (`evidence`). Taken from the Cytoscape export in LUMINA's demo data. From IntAct (EMBL-EBI), CC BY 4.0. |
| `brca2-intact.mitab` | The 188 IntAct records of interactions involving BRCA2 in any species, in PSI-MI TAB 2.7, as IntAct's PSICQUIC service returns them (November 2026). From IntAct (EMBL-EBI), CC BY 4.0. |
| `WP707-dna-damage.gpml` | WikiPathways' "DNA damage response" pathway (WP707), as drawn there. From wikipathways.org, CC0. |
| `yeast-go-slim.csv` | Gene Ontology slim terms for those genes (gene, aspect, term), from the Saccharomyces Genome Database, CC BY 4.0. |
| `pheromone-pathway.csv` | A simplified, directed and signed map of the yeast mating-pheromone pathway, drawn from textbook accounts: who `activates` or `inhibits` whom. For teaching, not a curated resource. |
| `yeast-cell-cycle-expression.csv` | Real expression data: Spellman et al.'s (1998) yeast cell-cycle time course after release from alpha-factor arrest, 18 samples 7 minutes apart (`t0` to `t119`), as log ratios against unsynchronized cells. It has the 600 most variable genes, with their GO-slim processes (`process`). From NCBI GEO (GSE22); names and processes from SGD, CC BY 4.0. |
| `pheromone-expression-SIMULATED.csv` | **Simulated** log2 fold changes at 15, 30 and 60 minutes after pheromone, for the 134 genes. They are shaped like the known response (mating genes up, G1 cyclins down) but invented: use them to learn the recipes, never as results. |

# Getting the data in

## Fetch interactions for a gene list [Basic]{.level}

**You have** a list of genes (a screen's hits, a differential-expression
list). **You want** the known interactions among them.

::: ingredients
**Ingredients:** an internet connection · `makeFromSTRING`
:::

```{.python .norun}
makeFromSTRING("TP53 MDM2 ATM CHEK2 CDKN1A BAX", score=0.7, add=10)
query >> color
```

**How it works.** `makeFromSTRING(genes)` asks the STRING database for
interactions among the genes. `species` is an NCBI taxon number (9606
human, the default; 10090 mouse; 4932 yeast; 7227 fly; 6239 worm; 3702
Arabidopsis), and `score` is the minimum combined confidence (0.4 medium,
0.7 high, 0.9 highest). `add=10` also brings in the ten proteins that
interact most with your list, marked `query = false`. That's how a screen's
hits get connected through genes the screen missed. Every edge records
the evidence behind its score: `experiments`, `databases`, `textmining`,
`coexpression` and others.

**Variations.** `makeFromNDEx(uuid)` opens a published network from the
NDEx repository (Cytoscape's network commons). Files from Cytoscape open
with `makeFromGraphML`, `makeFromGML` or `makeFromCSV` (for SIF-like tables).

**Pitfalls.** A STRING edge means "associated", not "binds". Text mining and
co-expression edges link genes that are studied together or switched on
together. For physical interactions, keep the edges with strong
experimental evidence, `showOnly(experiments > 0.5)`, or build from
a physical-interaction database.

## Diseases linked to a target, from Open Targets [Basic]{.level}

**You have** a gene. **You want** the diseases it is associated with, and
how they group.

::: ingredients
**Ingredients:** an internet connection · `makeFromGraphQL`
:::

```{.python .norun}
q = """{ target(ensemblId: "ENSG00000141510") { id __typename approvedSymbol
          associatedDiseases(page: {index: 0, size: 40}) { count
            rows { score disease { id __typename name
              therapeuticAreas { id __typename name } } } } } }"""
makeFromGraphQL(q, "https://api.platform.opentargets.org/api/v4/graphql")
kind >> color
score >> width(1, 6)
labelBy(label)
forceAtlas2Layout()
```

**How it works.** The Open Targets Platform answers GraphQL queries without
a login (see *Open data from a GraphQL service* in the core cookbook). The
query asks for TP53 (by its Ensembl id) and its 40 most strongly associated
diseases, each linked to its therapeutic areas. Each gene–disease edge
carries the association `score` (0 to 1), and the gene gets
`associatedDiseases_count`, the total number of associated diseases
(over 5,000 for TP53). The therapeutic areas become hubs, so the diseases
gather by area.

**Variations.** The same service links diseases to drugs (`drugAndClinicalCandidates`) and
targets to their interactions. Other biology services with open GraphQL
APIs include DGIdb (drug–gene interactions), CIViC (cancer variants) and
gnomAD (population variants).

**Pitfalls.** An association score combines genetics, literature, animal
models and more, and a high score for a much-studied gene partly reflects
how much it has been studied. Lists come a page at a time, so raise `size`
or ask for further pages to see past the strongest associations.

## Drugs shared between targets, from DGIdb [Intermediate]{.level}

**You have** a set of genes, here ten that drive many cancers. **You want**
the drugs known to act on them, and which genes the same drugs hit.

::: ingredients
**Ingredients:** an internet connection · `makeFromGraphQL` · `project`
:::

```{.python .norun}
q = """{ genes(names: ["EGFR", "ERBB2", "BRAF", "KRAS", "ALK", "MET", "PIK3CA", "KIT", "ABL1", "FLT3"]) {
          nodes { id __typename name
            interactions { interactionScore
              drug { id __typename name approved } } } } }"""
makeFromGraphQL(q, "https://dgidb.org/api/graphql")
remove([n for n in g.nodes if n.kind == "Drug" and n.degree < 3]);
targets = project(kind, "Gene")
weight >> width(1, 8)
for e in sortBy(weight)[-3:]: print(e.node1.label, e.node2.label, e.weight)
```

**How it works.** DGIdb, the Drug–Gene Interaction Database, gathers
drug–gene claims from dozens of sources and answers GraphQL queries without
a login. Each gene links to its drugs, and since the query leaves out the
interaction's own `id`, each interaction becomes the gene–drug edge,
carrying its `interactionScore`. The ten genes bring in over 1,300 drugs.
Keeping the 135 that act on at least three of them leaves the drugs that
hit several targets, and projecting onto genes links two genes by the
number of those drugs they share. BRAF and PIK3CA share the most (51).
Such overlaps are where one drug's side effects, and its chances for a
second use, come from.

**Variations.** `project(kind, "Drug")` links drugs that share targets,
the usual start for finding new uses for old drugs. Filter first: with
every drug kept, it has over 200,000 edges.

**Pitfalls.** A DGIdb "interaction" is a claim from a source, not a
measured binding. Combination trials and literature mining put drugs
beside genes they don't act on: pembrolizumab, an antibody against the
immune checkpoint PD-1, is linked to eight of these ten kinases and
oncogenes. Use `interactionScore`, or keep only the claims from curated
sources, before reading an edge as a mechanism.

## Open interactions from IntAct or BioGRID [Basic]{.level}

**You have** interactions downloaded from a molecular interaction database,
in the PSI-MI format they share. **You want** a network with the evidence
behind each tie.

::: ingredients
**Ingredients:** `brca2-intact.mitab` · `makeFromFile` · `species` · `evidence`
:::

```python
makeFromFile("brca2-intact.mitab")
species >> color
legendFor(species)
highest(degree, 3) >> table(degree)
len(species == "Homo sapiens")
motifLayout()
```

**How it works.** IntAct, BioGRID, MINT and the other IMEx databases export
interactions as PSI-MI TAB ("MITAB"): one line per experiment, each naming
two interactors, the detection method, the publication and a confidence
score. `makeFromFile` recognizes the format whatever the file is called
(here `makeFromMITAB` would do the same). Proteins are named by gene name,
with `ident`, `taxid`, `species` and `aliases`. Repeated evidence for the
same pair becomes one edge, with how many records support it in
`evidence`, the methods and publications joined with `|`, and IntAct's
`miscore`; `makeFromMITAB(file, merge=false)` keeps one edge per record.

The 188 records give 101 proteins and 99 interactions. Human BRCA2
(`BRCA2_P51587`) has 78 partners; 78 of the proteins are human, the rest
come from experiments in mice, flies, plants and other organisms. Most of
the ties come from co-immunoprecipitation with a tagged bait.

**Pitfalls.** One gene can appear as several interactors: human BRCA2 as
the protein (`BRCA2_P51587`) and as its gene (`BRCA2_ENSG00000139618`),
and its counterparts in other species. Names that clash get their
identifier added, so check `aliases` before merging them with
`mergeNodes`.

## Open the yeast network and add measurements [Basic]{.level}

```python
makeFromGDF("yeast-modules.gdf")
makeFromCSV("pheromone-expression-SIMULATED.csv")
FUS1 >> table(description, lfc60)
```

**How it works.** The second file is a node table (an `Id` column plus
values), so GUESS adds its columns to the matching nodes instead of
replacing the graph ([*Kitchen: Add attributes from a second table*](GUESS-for-core.html#add-attributes-from-a-second-table-basic)). The
same works for any per-gene table: expression, essentiality, abundance,
mutation counts. Gene names must match node names. Check the message
("134 updated"), since unmatched IDs become new, unconnected nodes.

# Hubs and bottlenecks

## Find the hubs [Basic]{.level}

```python
makeFromGDF("yeast-modules.gdf")
plotDistrib(degree)
sortBy(degree)[-5:] >> table(module, degree)
```

**How it works.** In most molecular networks a few proteins have many
partners and most have few. `plotDistrib` shows the shape. The biggest
hubs here are proteasome subunits (RPN11 has 45 partners), because a
large complex makes every member a partner of many others. The cell-cycle
kinase CDC28 is the only hub outside a complex.

**Variations.** Are the hubs inside modules or between them? Ravasz et al.
(2002) found, in metabolic networks, that a protein's clustering falls
with its degree k, roughly as 1/k: small proteins sit in tight modules,
and hubs join modules that aren't otherwise linked. `makeHierarchical` builds
their model network, built to have it, to compare with:

```python
import math
def slope():                       # of log clustering against log degree
    pts = [(math.log(n.degree), math.log(n.clustering)) for n in g.nodes if n.clustering > 0]
    mx = sum(x for x, y in pts) / len(pts); my = sum(y for x, y in pts) / len(pts)
    return sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, y in pts)
plotScatter(degree, clustering)
round(slope(), 2)
makeHierarchical(3)                # 125 nodes: modules of 5, of 25, then the whole
plotScatter(degree, clustering)
round(slope(), 2)
```

In the model the slope is −0.96: the 120 nodes with 5 or fewer partners
have clustering 0.63 on average, the 5 hubs 0.09. In the yeast network it
is −0.06: its hubs are members of large complexes, all of whose partners
bind each other, so a hub's clustering is as high as anyone's.

**Pitfalls.** Hubs are partly an artifact of attention: well-studied
proteins have more recorded interactions. Compare against `experiments`
evidence, or against a less biased data source, before concluding that a
hub is biologically central.

**See also.** [Find the bottlenecks between modules](#find-the-bottlenecks-between-modules-intermediate).

## Find the bottlenecks between modules [Intermediate]{.level}

**You want** the proteins that connect otherwise separate parts of the
network, which are often signaling or regulatory links.

```python
makeFromGDF("yeast-modules.gdf")
module >> color
legendFor(module)
betweenness >> size(6, 40)
forceAtlas2Layout()
interEdges(module).color = gray
[(n, n.module, round(n.betweenness)) for n in sortBy(betweenness)[-6:]] >> table(columns=["protein", "module", "betweenness"])
```

![Seven yeast modules, sized by betweenness](img/bio-bottlenecks.png)

**How it works.** High betweenness means many shortest paths run through a
protein. Here the list mixes two kinds of bottleneck. RPN11 (proteasome)
and RPS3 (ribosome) are hubs of big complexes that touch many others.
CDC28, FAR1 and SKP1 sit where modules meet. FAR1 is the pheromone
response's link to the cell cycle: all 11 of its partners outside its own
module are cell-cycle proteins.

**Variations.** `mixingMatrix(module)` counts the edges between each pair of
modules. The largest cross-module count here is proteasome–ribosome (48),
and 41 of those edges have strong experimental evidence. That isn't
necessarily function: very abundant complexes tend to turn up together in
pull-down experiments. Check the evidence channels before reading a
cross-module edge as cross-talk.

**See also.** [*SNA: Find the brokers between groups*](GUESS-for-sna.html#find-the-brokers-between-groups-intermediate) and [*Infrastructure: Hubs are not the same as bridges*](GUESS-for-infrastructure.html#hubs-are-not-the-same-as-bridges-intermediate).

# Modules and complexes

## Find modules and name them [Intermediate]{.level}

**You want** groups of genes that work together, and to know what each
group does.

::: ingredients
**Ingredients:** `yeast-modules.gdf`, `yeast-go-slim.csv` · `leidenClusters` · `readSets` · `enrichment`
:::

```python
makeFromGDF("yeast-modules.gdf")
leidenClusters() >> table
go = readSets("yeast-go-slim.csv", item="gene", set="term",
              where={"aspect": "process"})
r = enrichment(leiden_class == 0, go, count=5)
```

**How it works.** `leidenClusters()` finds communities (*Kitchen:
Communities*). `readSets` reads a table with one row per gene and term into
a dictionary of gene sets. `where=` keeps only biological-process terms.
`enrichment(nodes, sets)` asks, for each term, whether the community has
more of its genes than chance. For each term it reports:

| column | meaning |
|---|---|
| `k/n` | community genes with the term / annotated community genes |
| `K/N` | genes with the term / annotated genes overall |
| `fold` | (k/n) ÷ (K/N): how over-represented |
| `p` | the chance of so many or more by chance (hypergeometric) |
| `q` | the false discovery rate over all terms tested (Benjamini–Hochberg) |

The largest community has 28 of its 31 genes in "protein catabolic process"
(q ≈ 2e-15): it's the proteasome. `r` holds every row, and
`r[0]["members"]` is a set of the genes, so `r[0]["members"].color = red`
shows them.

**Variations.** Name every community at once:

```python
makeFromGDF("yeast-modules.gdf")
leidenClusters() >> table
go = readSets("yeast-go-slim.csv", item="gene", set="term",
              where={"aspect": "process"})
rows = []
for grp in groupBy(leiden_class):
    best = enrichment(grp, go, show=False)[0]
    rows.append((grp[0].leiden_class, len(grp), best["set"], "%.0e" % best["q"]))
rows >> table(columns=["community", "genes", "top term", "q"])
```

**Pitfalls.**

- **Choose the background deliberately.** By default it's every node that
  has at least one annotation. Against the whole genome, everything in a
  hand-picked network looks enriched. Pass `background=` to choose.
- **These data are unrealistically clean.** The genes were picked from known
  complexes, so communities match them exactly
  (`compareClusters(leiden_class, module)` is 1.0). Real gene lists give
  messier modules, and that's when enrichment earns its keep.

**See also.** [Find protein complexes with MCODE and MCL](#find-protein-complexes-with-mcode-and-mcl-intermediate), [*Text: Name the research fronts*](GUESS-for-text.html#name-the-research-fronts-intermediate) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

## Find protein complexes with MCODE and MCL [Intermediate]{.level}

**You want** the tightly knit complexes in an interaction network, the way
Cytoscape users do with MCODE or MCL.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `mcodeClusters` · `mclClusters` · `compareClusters`
:::

```python
makeFromGDF("yeast-modules.gdf")
mcodeClusters() >> table
mcode_class >> color
(mcode_class == 0).labelvisible = true
[(c, len(mcode_class == c), sorted({n.module for n in (mcode_class == c)})) for c in range(4)] >> table(columns=["complex", "genes", "modules"])
```

**How it works.** MCODE (Bader and Hogue, 2003) was designed for protein
networks. It weights each protein by how dense the core of its
neighborhood is, grows complexes outward from the heaviest seeds, and
scores each complex by density × size. Here it finds nine; the best
(`mcode_class == 0`, score 31) is the proteasome, all 31 of its genes, and
the next is the small ribosomal subunit. `mcode_score` holds each protein's
weight. Four proteins belong to no complex (`mcode_class == -1`).

MCL (van Dongen, 2000) takes a different route: it simulates random walks,
alternately spreading them out and sharpening them, until the flow stays
inside clusters. Every protein ends up in exactly one cluster:

```python
makeFromGDF("yeast-modules.gdf")
mclClusters(inflation=2) >> table
compareClusters(mcl_class, module)
```

**Variations.** Higher `inflation` gives more, smaller clusters. MCODE's
`fluff=true` adds the dense neighbors of each complex, and `haircut=false`
keeps proteins with a single tie into it.

**Pitfalls.**

- **These modules are easy.** MCL reproduces the seven modules exactly
  (`compareClusters` is 1.0), because the genes were chosen from well-known
  complexes. MCODE splits the cell-cycle genes into three complexes and
  merges one with the pheromone pathway, which is closer to what real
  data look like: the complexes it reports are dense cores, not whole
  pathways.
- **MCL needs memory.** It refuses connected pieces of more than 3,000
  proteins; filter by `score` first on big networks.

**See also.** [Find modules and name them](#find-modules-and-name-them-intermediate), [*SNA: Members of several groups at once*](GUESS-for-sna.html#members-of-several-groups-at-once-intermediate) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

## Is the network just its complexes? [Intermediate]{.level}

**You want** to know how much of an interaction network its complexes
explain, and what is left over.

```python
makeFromGDF("yeast-modules.gdf")
shapes = structures()
structure >> color
[(s["size"], sorted({n.module for n in s["nodes"]})) for s in shapes] >> table(columns=["size", "modules"])
s = supergraph()
```

![Each module is one clique](img/bio-complexes.png)

**How it works.** `structures()` summarizes the network as cliques, stars,
chains and bipartite cores, and keeps a shape only when it shortens the
description of the whole network (minimum description length). Here it
keeps seven cliques, one per module: the proteasome (31 of its 31 genes),
the cell cycle (23 of 27), the small ribosomal subunit, the pheromone
response, the TCA cycle, RNA polymerase II and DNA repair (7 of 10). The
seven hold 86% of the 1,320 interactions, and the description is 48%
shorter. What's left (the four cell-cycle and three DNA-repair genes, and
the links between modules) is what deserves a closer look.

`supergraph()` compresses the same network into 18 supernodes and 35
superedges plus corrections: 245 items for 1,320 interactions, 81% smaller.
Each of its large supernodes lies inside one module.

**Pitfalls.** As with MCL, the modules here are easy, because the genes
were chosen from well-known complexes. On a whole proteome most links are
noise to this kind of summary, and the shapes it keeps are the densest
complexes.

**See also.** [Find protein complexes with MCODE and MCL](#find-protein-complexes-with-mcode-and-mcl-intermediate) and [*SNA: A network in a few shapes*](GUESS-for-sna.html#a-network-in-a-few-shapes-intermediate).

## Rank genes from a few known ones [Intermediate]{.level}

**You know** a few genes that matter most to your question, a few that
matter less, and a few that don't. **You want** the rest of the network
ranked the same way.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `rankFromPreferences`
:::

```python
makeFromGDF("yeast-modules.gdf")
first = ["CLN2", "SIC1", "CDC20"]                 # cell cycle
second = ["STE2", "FUS3", "STE12"]                # pheromone response
rest = ["RPN11", "PRE1", "RPB2", "CIT1", "RPS3", "RAD52"]
prefs = [(a, b) for a in first for b in second] + \
        [(a, b) for a in second for b in rest] + \
        [(a, b, 2) for a in first for b in rest]
rankFromPreferences(prefs, smooth=0.1)
rank >> color("200,210,240", "200,40,40")
modules = sorted({n.module for n in g.nodes})
[(m, round(sum(n.rank for n in g.nodes if n.module == m) / len([n for n in g.nodes if n.module == m]), 2)) for m in modules] >> table(columns=["module", "mean rank"])
```

![Genes colored by rank: the cell cycle and pheromone response (red) above the other five modules](img/bio-rank-prefs.png)

**How it works.** This is the protein-ranking task from Agarwal's *ranking
on graph data* (2006), on a small scale: genes in a target group first,
genes in a related group next, everything else last. Twelve genes are
judged; each pair `(a, b)` says "rank a above b", and the weight 2 asks for
a wider gap between the first and last levels. `rankFromPreferences`
scores all 134 genes so the 45 judgements hold and interacting genes score
alike. The mean rank comes out at 0.88 for the cell cycle, 0.76 for the
pheromone response and 0.14 or less for the other five modules. 20 of the
24 top-ranked unjudged genes are cell-cycle genes; the other four (FAR1,
STE5, STE11, DIG2) are pheromone genes. FAR1 binds the cell-cycle kinase
to arrest the cycle, so its place is earned, not a mistake (see
[Case study: how pheromone stops the cell cycle](#case-study-how-pheromone-stops-the-cell-cycle-intermediate)).

**Pitfalls.** With `smooth=1` (the default) the network evens the scores
out more and only 18 of the top 24 are cell-cycle genes; at 10 the
judgements are lost. The modules here are cliques, which makes the task
easy. In a whole proteome, judge more genes, and use STRING's `score` as
`weight="score"` so weak links pull less.

**See also.** [Find modules and name them](#find-modules-and-name-them-intermediate) and [*Text: Rank papers from a few judgements*](GUESS-for-text.html#rank-papers-from-a-few-judgements-intermediate).

## Which wiring patterns are over-represented? [Intermediate]{.level}

**You have** an interaction network. **You want** the small patterns that
occur far more (or less) often than chance: network motifs.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `motifCensus`
:::

```python
makeFromGDF("yeast-modules.gdf")
motifCensus(size=4, trials=10) >> table
```

**How it works.** `motifCensus(size=4)` counts every connected pattern of
four proteins (a star, a path, a tailed triangle, a square, a diamond, a
clique) and compares each count with ten copies of the network rewired at
random, keeping every protein's number of partners (Milo et al.). The z-score
says how many standard deviations the real count is from the random ones.
Here four-protein cliques are overwhelmingly over-represented (40,930
against about 600, z ≈ 890), while stars and paths are rarer than chance:
the network is built of complexes, whose members all bind each other, not
of hubs with unrelated partners. Pointing at a count highlights the
proteins in those patterns.

**Variations.** `size=3` counts open triads and triangles. In a directed
network (`celegans-neural.gdf`) the census is of directed patterns, such
as the feed-forward loops of gene regulation and neural circuits.

Once a pattern matters, `motifClusters` divides the network where the
fewest copies of it are cut (Benson, Gleich and Leskovec), so the circuits
built from it stay whole. `"M5"` is the feed-forward loop (a → b, b → c,
a → c):

```python
makeFromFile("celegans-neural.gdf")
motifClusters("M5") >> table
```

The worm's 1,972 feed-forward loops divide its neurons into groups of 157
and 118, cutting 23% of the loops that touch the smaller group; 22 neurons
are in no loop (`motif_class == -1`). `count=4` splits further, and
`"triangle"`, `"bifan"` and `"M1"` to `"M13"` name other patterns.

**Pitfalls.** A motif is only significant relative to its null model:
rewiring keeps degrees, but not, say, the spatial or functional constraints
that produce the pattern.

**See also.** [Find the feedback loops](#find-the-feedback-loops-advanced) and [*Kitchen: Simplify a hairball with motifs*](GUESS-for-core.html#simplify-a-hairball-with-motifs-intermediate).


## Untangle a bait-and-prey network [Intermediate]{.level}

**You have** interactions from pull-down experiments: a few bait proteins,
each with dozens of partners found only with it. **You want** a drawing in
which every protein can be seen.

::: ingredients
**Ingredients:** `brca1-intact.gdf` · `motifLayout` · `motif` · `encircleBy`
:::

```python
makeFromGDF("brca1-intact.gdf")
motifLayout(outline=true)
highest(degree, 4) >> table(degree)
len([n for n in g.nodes if n.motif.startswith("star")])
```

**How it works.** A force layout pulls every partner of a bait toward it,
so a bait with 100 partners becomes a solid blob. `motifLayout()` (a port of
LUMINA, the IntAct team's layout) recognizes the shapes that cause this: a
protein with partners that have no other partners is a *star*, drawn with
those partners in rings around it; proteins that share exactly the same
partners are *parallel* and line up in a grid between them; *cycles* become
circles and *chains* small rings. Each shape is laid out as one large node,
so the drawing still keeps the distances of the network, and the 17
separate pieces are packed side by side. Here 46 stars hold 1,052 of the
1,228 proteins: BRCA1 itself (`BRCA1_P38398`) has 275 partners, then PHF11,
BAP1 and NBR1. The field `motif` says which shape each protein is in.

**Variations.** `motif >> color` colors the shapes instead of outlining
them; `motifLayout(spacing=40)` spreads each shape out; `minStar=5` keeps
hubs with fewer leaves out of the star treatment.

**Pitfalls.**

- **It's for sparse, hub-rich networks.** On dense ones such as
  `yeast-modules.gdf`, built from complexes where everyone binds everyone,
  it finds almost no shapes and draws like a plain stress layout.
- **Merge repeated evidence first.** IntAct and STRING exports often list
  one pair many times; `simplify()` merges them, or the repeats are drawn
  as bundles of curves.

## Genes and their annotations as one network [Intermediate]{.level}

**You have** a gene annotation table: genes and the GO terms, diseases or
drugs linked to them. **You want** to treat it as the two-mode network it
is: find the blocks of genes that share annotations, and the annotations
that are probably missing.

::: ingredients
**Ingredients:** `yeast-go-slim.csv` · `makeFromTwoMode` · `maxBiclique` · `powerGraph` · `predictLinks(twoMode=…)`
:::

```python
makeFromTwoMode("yeast-go-slim.csv", "gene", "term")
twoModeStats(kind)
block = maxBiclique(kind, by="edges")     # 68 genes x 2 terms
block.color = red
compressed = powerGraph(show=false)       # 79 power edges stand for 89% of the links
predictLinks(5, twoMode=kind)             # likely missing annotations
```

**How it works.** `makeFromTwoMode` turns each row (a gene and one of its
terms) into a link: 134 genes, 195 GO-slim terms and 1534 links, with
`kind` set to `gene` or `term`. `twoModeStats(kind)` shows how sparse it is
(connectance 0.059: each gene has 11.4 terms on average).

- **Bicliques.** `maxBiclique(kind, by="edges")` finds the largest block of
  genes that all share the same terms: 68 genes annotated with both
  *organelle* and *protein-containing complex*. `by="nodes"` maximizes the
  number of nodes instead, which here gives a star (103 genes, one term).
- **Power graphs.** `powerGraph()` (Royer et al. 2008) redraws the network
  as power nodes (sets of genes or terms) joined by power edges, each
  standing for every link between two sets. Here 79 power edges cover
  1448 of the 1534 links, an 89% reduction. With `show=true` (the
  default) the largest power nodes are outlined in the graph.
- **Missing annotations.** In a two-mode network a gene and a term never
  share a neighbor, so the usual link predictors score nothing.
  `predictLinks(twoMode=kind)` counts paths of length 3 instead, gene to
  term to gene to term (Kovács et al. 2019). The top suggestions here are
  RAD52 and STE20 with *protein-containing complex*. Both proteins are
  known to work in complexes, which this slim table doesn't record for them.

**Variations.** `bicluster(kind, 4)` splits genes and terms into 4 blocks
at once; `showMatrix(order=bicluster_class)` draws them.
`project(kind, "gene", backbone="hypergeometric")` keeps only the gene pairs
that share more terms than chance would give.

**Pitfalls.** GO-slim terms are broad, so a few of them, such as
*protein-containing complex*, attach to most genes and dominate both
bicliques and predictions. Use specific terms (the full GO) for sharper
blocks.

## Genes that rise and fall together [Advanced]{.level}

**You have** expression measured in many samples. **You want** the groups
of genes that go up and down together, co-expression modules as WGCNA
finds them, and what each group is doing.

::: ingredients
**Ingredients:** `yeast-cell-cycle-expression.csv` · `makeFromCoexpression` · `eigengenes` · `readSets` · `enrichment`
:::

```python
modules = makeFromCoexpression("yeast-cell-cycle-expression.csv")
module >> color
(module == -1).visible = false            # genes in no module
g.nodes.size = 14
g.edges.color = "150,150,150,60"
patterns = eigengenes()
rows = []
for k, m in enumerate(modules):
    first = patterns[k][:11]              # 0 to 70 minutes: the first cycle
    rows.append({"module": k, "genes": len(m), "peak (min)": 7 * first.index(max(first)),
                 "hubs": sorted(m, key=lambda n: -n.kME)[:4]})
rows >> table
sets = readSets("yeast-cell-cycle-expression.csv", item="gene", set="process")
enrichment(modules[5], sets, count=2)
```

![Co-expression modules in the yeast cell cycle, one color per module; genes in no module are hidden](img/bio-coexpression.png)

**How it works.** The cells were stopped just before the cell cycle with
mating pheromone (alpha factor), released, and sampled every 7 minutes,
about two cycles. `makeFromCoexpression` follows WGCNA (Zhang and Horvath
2005):

1. It correlates every pair of genes across the 18 samples and raises the
   correlations to a power. That keeps strong ties and fades weak ones. It
   picks the smallest power at which connectivity looks scale-free (fit
   R² at least 0.8), which here is 5 (fit 0.82).
2. It replaces each tie by the genes' *topological overlap*: how many
   strong partners they share. One noisy correlation counts for less than
   a shared neighborhood.
3. It clusters the genes by overlap and cuts the tree into branches of at
   least `minSize=20` genes. It merges modules whose *eigengenes* (each
   module's main up-and-down pattern) correlate above 0.75.

It finds 10 modules, and 250 of the 600 genes are in none. `kME` is how
closely a gene follows its module's pattern, so the genes with the highest
`kME` are the module's *hubs*. The table gives each module's size, the
minute in the first cycle at which its pattern peaks, and its hubs:

| module | genes | peak (min) | hubs | GO-slim processes enriched |
|---|---|---|---|---|
| 3 | 40 | 0 | PRM1, FUS2, HAP4, BSC1 | nucleus organization, organelle fusion (mating) |
| 2 | 41 | 14 | SPI1, SRY1, GLK1, MSC1 | carbohydrate metabolism |
| 0 | 78 | 21 | CDC45, MCD1, RNR1, YDL163W | chromosome organization, DNA metabolism |
| 5 | 27 | 42 | HHF1, HHF2, HTA2, HTA1 | chromatin organization (the histones) |
| 1 | 45 | 56 | IQG1, CLB2, CDC5, FRK1 | ion transport (iron uptake), cytoskeleton organization |
| 6 | 26 | 70 | NIS1, PST1, FAA3, SIC1 | cell wall organization |

Read the peaks in order and they retrace the cell cycle. First come the
pheromone-response genes, still high from the arrest and fading. Then the
G1/S genes that copy DNA (RNR1, POL30, CDC45), then the histones that
package the new DNA, then mitosis (CLB2, CDC5), and last the M/G1 genes
that separate mother and daughter (SIC1, and cell-wall enzymes such as
PIR1 and DSE4). `enrichment` tests a module against the GO-slim processes
in the `process` column. For module 5 it finds chromatin organization 5.3
times more often than chance would give (q = 0.0007).

**Variations.**

- `eigengenes({"minutes": [7 * i for i in range(18)]})` is WGCNA's
  module–trait table: each module's correlation with a measured trait of
  the samples. Here the pheromone and carbohydrate modules (3 and 2) fall
  with time since release (r = −0.56 and −0.70).
- `showDendrogram()` draws the clustering tree.
- `signed=true` builds modules only from genes that go up together, not in
  opposite directions.

**Pitfalls.**

- **Few samples.** WGCNA's authors recommend at least 15 samples; with
  fewer, correlations are too noisy to trust. When no power reaches a fit
  of 0.8, `makeFromCoexpression` uses their recommended default and says so.
- **Not every module is biology.** Module 7's hubs (YLR365W, YLR434C,
  YLR460C) all sit on chromosome XII, and none of the GO-slim processes is
  significantly enriched. Check a module before naming it.
- **The modules depend on the settings.** `minSize` and `mergeCut` change
  how many modules there are; the histones only separate with modules as
  small as 20. A module that survives several settings is more believable.

**See also.** [Color genes by expression](#color-genes-by-expression-basic).

## Where does each protein sit in its neighbourhood? [Intermediate]{.level}

**You have** an interaction network. **You want** each protein's local
wiring as numbers, which proteins are wired alike, and whether two networks
are built the same way.

::: ingredients
**Ingredients:** `yeast-modules.gdf` · `brca1-intact.gdf` · `graphletOrbits` · `graphletSimilar` · `graphletAgreement`
:::

```python
makeFromGDF("yeast-modules.gdf")
graphletOrbits()
graphletSimilar(RPS3, count=5);
[(n, n.module, n.gdv_similarity) for n in sortBy(gdv_similarity)[-6:-1]] >> table
rewire()
graphletAgreement("main");
newGraph("brca1")
makeFromGDF("brca1-intact.gdf")
graphletAgreement("main");
```

**How it works.** A graphlet is a small connected pattern of 2–4 proteins.
Its orbits are the distinct positions in it: the end or the middle of a
path, the centre or a leaf of a star, and so on, 15 in all (Pržulj's
numbering). Each protein gets 15 counts, `orbit0` (its degree) to `orbit14`
(the 4-cliques it is in). Here 4-cliques dominate (163,720 = 4 × 40,930
cliques), while only 64 of the 134 proteins are ever the centre of a star
whose leaves don't touch: the network is made of complexes, not hubs with
unrelated partners.

`graphletSimilar` compares two proteins' counts on a log scale (Milenković
and Pržulj). For RPS3 the closest are two other ribosomal proteins (RPS1A,
RPS13), but also FAR1, CDC4 and CLN2, which are well connected in their own
modules. `graphletAgreement` compares whole networks, from 0 to 1: the yeast
modules agree 0.74 with a copy rewired to keep every degree, and 0.55 with
the BRCA1 bait–prey network from IntAct.

**Pitfalls.** Similar signatures mean similar wiring around a protein, not
the same function. Proteins that only bind each other inside one complex
will look alike whatever they do. Agreement is relative: compare it with a
rewired copy (`rewire()`) before calling two networks alike. Orbits ignore
direction.

# Pathways and regulation

## Open a pathway from WikiPathways or KEGG [Basic]{.level}

**You want** a curated pathway diagram as a network you can analyze,
drawn as its curators drew it.

::: ingredients
**Ingredients:** `WP707-dna-damage.gpml` · `makeFromFile` · `kind` · `arrow`
:::

```python
makeFromFile("WP707-dna-damage.gpml")
center()
(arrow == "TBar").color = red
(kind == "GeneProduct")[:8] >> table(label)
```

**How it works.** WikiPathways stores its pathways as GPML, PathVisio's
format; `makeFromFile` (or `makeFromGPML`) keeps the positions, sizes and
colors of the diagram. Each box becomes a node with its `kind`
(GeneProduct, Metabolite, Pathway, …) and database cross-reference, and
each line a directed edge whose `arrow` says what it means: here 75 arrows
(activation, conversion) and 22 "T bars" (inhibition), colored red above.
Where a line ends on another line, as a catalysis does on a reaction,
GUESS puts a small `anchor` node; lines that end on nothing get a small
`point` node, so no edge is lost.

**Variations.** KEGG maps (KGML, from the KEGG API) open the same way, as
do SBML models (BioModels) and BioPAX pathways (Reactome, Pathway
Commons):

```{.python .norun}
makeFromFile("hsa04115.xml")                 # KEGG p53 signaling (KGML)
makeFromFile("BIOMD0000000010.xml")          # an SBML model: species and reactions
makeFromBioPAX("R-HSA-69620.owl")            # a Reactome pathway, as a simple network
```

**Pitfalls.** A pathway diagram is a drawing: some boxes stand for groups
or other pathways (`kind` "group" or "Pathway"), and a gene can appear
twice. `removeNode` the decorations, or `mergeNodes` the repeats, before
measuring centrality.

## Draw a signaling pathway [Basic]{.level}

**You have** a directed, signed pathway. **You want** a readable picture,
from receptor to response.

::: ingredients
**Ingredients:** `pheromone-pathway.csv` · `dotLayout` · edge queries
:::

```python
makeFromCSV("pheromone-pathway.csv")
name >> label
g.nodes.labelpos = "inside"
fitNodesToLabels()
dotLayout()
(effect == "inhibits").color = red
(effect == "activates").color = darkgray
STE2.color = orange
STE12.color = purple
depth = {n: len(shortestPath(STE2, n)) // 2 for n in descendants(STE2)}   # steps from the receptor
depth[STE2] = 0
for e in g.edges:
    if e.node1 in depth: sendMessage(e, at=depth[e.node1])
```

![The pheromone pathway, laid out by Graphviz](img/bio-pathway.png)

**How it works.** `dotLayout()` (Graphviz) ranks nodes top to bottom by
following the arrows. Feedback edges point back up, which makes loops
easy to spot. `fitNodesToLabels()` sizes each node to hold its name. Do it
*before* the layout, so the layout leaves room for the bigger nodes.
The last lines follow the signal: `depth` counts the steps from the
receptor to each protein it reaches, and every edge sends a message once
the signal reaches its source, a step a second. In GUESS the dots run
down from STE2 to STE12 and the cell-cycle arrest, then back up the
feedback edges to the receptor and the G protein; the message bar under
the graph replays them.

**Variations.** `descendants(STE2)` is everything downstream of the
receptor. `ancestors(CDC28)` is everything that can influence the cell-cycle
kinase. `shortestPath(STE2, CDC28)` is the most direct route.
`paths(STE2, CDC28, length=(1, 8), direction="out")` lists every route
along the arrows: 13, the shortest 5 steps (STE2, STE4, STE5, FUS3, FAR1,
CDC28). Add `via=effect == "activates"` and there are none, because the last
step, FAR1 to CDC28, is an inhibition. Eleven all-activating routes
reach FAR1.

## Find the feedback loops [Advanced]{.level}

**You want** the cycles in a pathway, and whether each one amplifies the
signal (positive feedback) or damps it (negative feedback).

```python
makeFromCSV("pheromone-pathway.csv")
import networkx as nx
G = toNetworkX()
loops = []
for cyc in sorted(nx.simple_cycles(G), key=len)[:6]:
    steps = list(zip(cyc, cyc[1:] + cyc[:1]))
    signs = [G.edges[a, b]["effect"] for a, b in steps]
    loops.append(("negative" if signs.count("inhibits") % 2 else "positive", [g.nodes[x] for x in cyc]))
loops >> table(columns=["feedback", "loop"])
```

**How it works.** `toNetworkX()` hands the graph to networkx, whose
`simple_cycles` lists every cycle. A loop's sign is the product of its
edges' signs, so an odd number of inhibitions makes it negative. The
shortest loop, FUS3 → STE12 → MSG5 -| FUS3, is negative: the response
switches on a phosphatase that turns the kinase off. The loop through the
receptor (STE12 → STE2) is positive: responding cells make more receptor.

**Pitfalls.** Real pathways have many overlapping cycles (24 in this
small map). List the shortest, and look at which edges they share:
`feedbackEdges()` gives the fewest edges whose removal breaks every cycle.

**See also.** [*Software: Find the import cycles*](GUESS-for-software.html#find-the-import-cycles-intermediate) and [*Investigations: Follow the big money round in circles*](GUESS-for-investigations.html#follow-the-big-money-round-in-circles-intermediate).

## Which proteins steer a pathway? [Advanced]{.level}

**You have** a directed regulatory or signaling network. **You want** the
fewest proteins that, if you could set them, would steer the whole
network: the candidates for control.

::: ingredients
**Ingredients:** `pheromone-pathway.csv` · `driverNodes`
:::

```python
makeFromCSV("pheromone-pathway.csv")
dotLayout()
drivers = driverNodes()
drivers.color = orange
name >> label
```

**How it works.** `driverNodes()` applies structural controllability (Liu,
Slotine and Barabási 2011). A network can be steered from a set of driver
nodes when every other node has its own regulator, one not shared with
another node on the same chain of control. That's a maximum matching of
each edge's source to its target, and the drivers are the nodes left
unmatched. Here 6 of the 18 proteins are drivers:

- CDC42 and DIG2, which nothing in this map regulates;
- FAR1, MSG5, SST2 and STE2, four targets of the transcription factor
  STE12. One regulator can only steer one of its targets independently, so
  the others each need an input of their own.

The share of drivers (n_D = 0.33 here) tends to be high in sparse networks
with many hubs.

**Pitfalls.** Structural controllability says the network *can* be steered
from those nodes for almost any interaction strengths. It says nothing
about how hard that is. The answer also depends on the direction of every
edge, so check the map's arrows first.

# Measurements on the network

## Color genes by expression [Basic]{.level}

```python
makeFromGDF("yeast-modules.gdf")
makeFromCSV("pheromone-expression-SIMULATED.csv")
forceAtlas2Layout()
lfc60 >> color(blue, red, midpoint=0)
legendFor(lfc60)
```

![Simulated expression at 60 minutes, blue = down, red = up](img/bio-expression.png)

**How it works.** `colorBy(field, low, high)` maps numbers to a gradient.
`midpoint=0` makes it *diverging*: zero is white, and the two ends are equally
far from zero, so a gene down 2 is as deep a blue as a gene up 2 is red.
That's the right choice for fold changes, where zero means "no change" and
both directions matter.

**Pitfalls.** Without `midpoint=`, a three-color gradient puts its middle
color halfway between the lowest and highest values. Here the values run
from −3.0 to 4.4, so "white" would fall at +0.7 and every unchanged gene
would be tinted. Always pin the center for signed data.

## Animate a time course [Intermediate]{.level}

```python
makeFromGDF("yeast-modules.gdf")
makeFromCSV("pheromone-expression-SIMULATED.csv")
forceAtlas2Layout()
for t in (lfc15, lfc30, lfc60):
    t >> color(blue, red, midpoint=0)
    saveState(t.name)
loadState("lfc15")
morph("lfc30", 1500)
stateGallery()                            # all three time points in a row
```

**How it works.** Each time point is saved as a state with its own colors,
and `morph` animates between them, so the response is seen spreading
through the network. `stateGallery()` lays the time points side by side as
a film strip under the graph. Pointing at a gene in one frame rings it in
all three, and clicking a frame morphs there. `addSlide` instead of `ss`
makes a presentation.
To show all time points at once, `pieChart([lfc15, lfc30, lfc60])` draws
each gene as a pie of its values. Pies work best with positive amounts
(abundances, counts), not signed changes.

# Case studies

## A protein's contact network [Intermediate]{.level}

**You want** to see a protein's fold as a network, and find the residues
that hold it together.

```python
makeFromPDB("1ubq.pdb")
structure >> color
legendFor(structure)
betweenness >> size(6, 26)
(kind == "chain").color = "120,120,120"
sortBy(betweenness, descending=True)[:6]
```

![Ubiquitin as a residue contact network: helix, strands and coil, sized by betweenness](img/bio-protein.png)

**How it works.** `makeFromPDB` reads a structure file (or downloads a
four-character PDB id from RCSB) and makes one node per amino acid. Two
residues are joined if they follow each other along the chain (`kind`
"chain") or if their alpha carbons are closer than `cutoff` angstroms
(default 8; `kind` "contact", with the `distance`). Nodes carry `residue`,
the one-letter `aa`, the position `seq`, the `structure` (helix, strand or
coil, from the file's HELIX and SHEET records) and the 3D position. They
are placed by the structure's two main directions, so the picture looks
like the folded protein.

Ubiquitin (1ubq) has 76 residues, 75 chain links and 251 contacts. The
residues with the highest betweenness, the ones most shortest paths run
through, are in the hydrophobic core between the helix and the sheet:
LEU15, LEU50, GLN41, LEU69, ILE23 and ILE30. Residue networks like this
are used to find residues that pass signals across a protein (allostery)
and those whose mutation would most disturb the fold.

**Pitfalls.** The picture is a 2D shadow of a 3D object: residues that
look close may not be, so trust the edges, not the distances on screen.
The contact network depends on `cutoff`; 7 to 8.5 Å is usual.

## The worm's wiring [Intermediate]{.level}

**You want** a first look at a whole nervous system: who sends signals,
who receives them, and the hubs.

```python
makeFromFile("celegans-neural.gdf")
g.edges.width = 0.4                       # thin connections, so the neurons show
g.edges.color = "150,150,150,60"
degree >> size(3, 24)
outdegree >> color("200,210,240", "200,40,40")
plotFrequency(degree, cumulative=True, log=True)
plotSpectrum("adjacency")
```

![The C. elegans neural network, sized by connections and colored by outgoing synapses](img/bio-worm.png)

**How it works.** This is the neural network of the worm *C. elegans*
(White et al. 1986, as compiled by Watts and Strogatz): 297 neurons and
2,345 directed connections, with `weight` the number of synapses (1 to
70). The mean neuron has 15.8 connections, but a few have far more: n305
receives 134 and sends none (signals end there), and n71 and n72 have 83
and 80, about half in, half out. `plotFrequency(degree, cumulative=True,
log=True)` shows the heavy tail.

`plotSpectrum("adjacency")` charts the eigenvalues of the adjacency matrix
(direction ignored). The largest, 24.4, stands well clear of the next
(14.2): one dominant pattern of connection, centered on the hubs. It is
close to, but below, ⟨k²⟩/⟨k⟩ = 28, the value it would have if neurons were
wired at random with these degrees. `spectrum()` gives the numbers;
the Laplacian's (the default) has a single zero, so the network is in one
piece.

**Pitfalls.** The neurons are named by number (n1 to n306, as in Watts and
Strogatz's version), not by their biological names. Weights count
synapses, so a single connection can stand for many; `weight >> width` on
the edges shows them.

## Case study: how pheromone stops the cell cycle [Intermediate]{.level}

A haploid yeast cell that senses mating pheromone stops dividing in G1, so
it can fuse with a partner. Starting from the network alone, how does the
signal reach the cell-cycle machinery?

```python
makeFromGDF("yeast-modules.gdf")
module >> color
p = shortestPath(STE2, CDC28)
[n for n in p if n in g.nodes]
```

In the STRING network the shortest route from the receptor STE2 to the
cyclin-dependent kinase CDC28 runs through BEM1, a polarity scaffold shared
by mating and budding. Shortest paths in an association network are
suggestive, not mechanistic: an association can be any kind of link.

```python
showOnly((module == "pheromone response") | (module == "cell cycle"))
forceAtlas2Layout()
betweenness >> size(6, 40)
bridging = interEdges(module)
bridging.color = red
ends = [n for e in bridging for n in e]          # both ends of each edge
sorted(set(n.name for n in ends if n.module == "pheromone response"))
```

The 28 edges between the two modules touch ten pheromone genes, but
FAR1 alone accounts for 11 of them, all to cell-cycle proteins.
That points to the known mechanism (FUS3 activates FAR1, which inhibits
CDC28 with its G1 cyclins), which the directed pathway map makes explicit:

```python
makeFromCSV("pheromone-pathway.csv")
[n for n in shortestPath(STE2, CDC28) if n in g.nodes]
```

Following the arrows, the route is STE2 → STE4 → STE5 → FUS3 → FAR1 -|
CDC28: receptor, G-protein, scaffold, MAP kinase, then the CDK inhibitor.

## Case study: from a hit list to modules [Advanced]{.level}

A screen gives you genes. With a network connection, the full workflow is:

```{.python .norun}
hits = "RPN11 RPT5 PRE1 CDC28 CLN2 FAR1 FUS3 STE12 RPO21 MSH2"
makeFromSTRING(hits, species=4932, add=20)
leidenClusters()
```

The bundled network stands in for that result here:

```python
makeFromGDF("yeast-modules.gdf")
subgraph(experiments > 0.5, "physical")
leidenClusters() >> table
go = readSets("yeast-go-slim.csv", item="gene", set="term",
              where={"aspect": "process"})
rows = []
for grp in groupBy(leiden_class)[:5]:
    best = enrichment(grp, go, show=False)[0]
    rows.append((len(grp), best["set"], "%.0e" % best["q"]))
rows >> table(columns=["genes", "top term", "q"])
```

`subgraph(experiments > 0.5, "physical")` opens a graph of just the edges
with strong experimental evidence (1,028 of 1,320) and the genes they join
(`use("main")` goes back). Communities are then re-found and
named by their top term. Which modules survive with physical evidence
alone, and which were held together by co-expression and text mining? Ask
that of any network built from mixed evidence. Here all seven survive,
each still enriched for the right process. With a real hit list, expect
some modules to dissolve.

::: pitfall
**Pitfall.** A subgraph of edges loses any gene left with no strong edge.
`subgraph(experiments > 0.5)` keeps 134 genes here, but on noisier data
count the nodes before and after, and treat those that drop out as "no
physical evidence", not "no interaction".
:::

# Capstone

## Capstone: a module browser for a time course [Advanced]{.level}

**The problem.** A lab has a time course after a treatment and wants to
browse it through the interaction network. Which modules respond? When?
Which genes lead? This recipe builds a module browser:

- modules are found and named by their top GO term, and a drop-down picks one;
- a slider steps through the time points, recoloring every gene;
- a checkbox switches between all evidence and experimental evidence only;
- a click on a gene shows its description and its values at every time point;
- a legend shows the diverging scale.

```python
makeFromGDF("yeast-modules.gdf")
makeFromCSV("pheromone-expression-SIMULATED.csv")
forceAtlas2Layout()
_ = leidenClusters()
go = readSets("yeast-go-slim.csv", item="gene", set="term", where={"aspect": "process"})
names = {}
for grp in groupBy(leiden_class):
    names[enrichment(grp, go, show=False)[0]["set"]] = grp[0].leiden_class
times = [lfc15, lfc30, lfc60]
now = State(t=2)          # the time point shown, shared by the handlers

def recolor(i):
    now.t = int(i)
    times[now.t] >> color(blue, red, midpoint=0)
    legendFor(times[now.t], title=f"log2 change at {[15, 30, 60][now.t]} min")

def pick_module(term):
    members = (leiden_class == names[term])
    g.nodes.labelvisible = false
    members.labelvisible = true
    center(members)
    up = len(members & (times[now.t] > 1))
    info.text = f"{term}: {len(members)} genes, {up} up more than 2-fold"

def evidence(only):
    if only:
        showOnly(experiments > 0.5)
    else:
        showAll()

def gene(n):
    values = ", ".join(f"{t}: {getattr(n, f.name):+.1f}" for t, f in zip((15, 30, 60), times))
    info.text = f"{n.name} ({n.module}): {n.description}; {values}"

info = Label("pick a module, or click a gene")
ui.dock(Panel("Modules", Dropdown(sorted(names), label="module", onChange=pick_module),
              Slider(0, 2, 2, label="time point (15, 30, 60 min)", onChange=recolor),
              Checkbox("experimental evidence only", onChange=evidence), info, position="bottom"))
graphevents.clickNode = gene
recolor(2)
center()
```

![A module browser: simulated expression at 60 minutes on the yeast network](img/app-biology.png)

**How it works.**

- **Naming the modules.** The modules come from `leidenClusters()`, and
  each is named by its top enriched term (the module-naming recipe), so the
  drop-down lists biology ("signal transduction", "protein catabolic
  process"), not numbers.
- **The slider.** It indexes the three expression fields. `colorBy(...,
  midpoint=0)` and `legendFor` redraw the diverging scale for each time point.
- **The checkbox.** It toggles `showOnly(experiments > 0.5)`, the
  physical-evidence view from the second case study.
- **The click.** It reads a gene's fields into the label.

As before, the expression values are **simulated**: substitute your own
table, with an `Id` column of gene names, in the second line.

**As an app.** A capstone like this can be packaged so it opens on its own, without the console, through `?app=` (manual, *Apps*). *Help → Example apps → Interactome Explorer* is one for this book: BRCA1's interactions from IntAct, laid out by `motifLayout`, with tabs for exploring, coloring and filtering, the data table below and a confidence slider. Its source is `web/public/apps/interactome/`.
