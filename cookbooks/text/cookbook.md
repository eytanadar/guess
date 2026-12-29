---
title: "GUESS for Text, Knowledge and Citation Networks"
subtitle: "Character and word networks from text, keywords and summaries, citation analysis and main paths, co-authorship, keyword maps, document similarity and knowledge graphs"
---

# Why networks?

Texts and the literature about them are full of implicit networks.
Characters share scenes, words share sentences, papers cite papers,
authors write together, and documents share vocabulary. Making these
networks explicit answers questions such as:

- Who is at the center of a story, and who connects its worlds?
- What are the themes of a corpus, and how do they relate?
- Which words and sentences carry a text, and how are words related?
- Where did a research field come from, and how is it organized?

This book assumes the Kitchen for loading, querying and drawing. Its data
are in the cookbooks' `data` folder:

| file | what it is |
|---|---|
| `scandal-in-bohemia.txt` | Arthur Conan Doyle's "A Scandal in Bohemia" (1891), the first Sherlock Holmes short story. Public domain, from Project Gutenberg. |
| `vis-papers.gdf` | 1,044 highly cited papers whose titles mention graph drawing, graph layout or network/graph visualization (1980–2024), with the 4,073 citations among them (citing → cited). Node fields: `title`, `year`, `cites` (citations from anywhere), `firstauthor`, `venue`. From OpenAlex, CC0. |
| `vis-papers-nodes.csv` | the same papers as a node table |
| `vis-paper-authors.csv` | paper, author: one row per authorship |
| `vis-paper-keywords.csv` | paper, keyword, score: OpenAlex's keywords for each paper |
| `polblogs-sample.gdf` | 600 US political blogs from 2004 and the 2,786 links among them (a random sample of Adamic and Glance's 1,490), directed. Node fields: `label` (the blog's address), `leaning` (liberal or conservative). From Mark Newman's network data page. |
| `vis-institutions.gdf` | the 932 institutions of those papers' authors, located (`latitude`, `longitude`, `country`), with `papers` (how many) and `firstyear` (their first paper in the set), linked when they co-author (edge `firstyear`: their first joint paper). From OpenAlex, CC0. |

# Networks from text

## Map the characters of a story [Basic]{.level}

**You have** a story. **You want** its cast as a network: who appears with
whom.

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText`
:::

```python
cast = {"Holmes": ["Holmes", "Sherlock"], "Watson": ["Watson", "Doctor"],
        "Irene Adler": ["Irene Adler", "Irene", "Miss Adler", "the woman", "Mrs. Norton"],
        "the King": ["King", "Majesty", "Count Von Kramm", "Von Kramm"],
        "Godfrey Norton": ["Godfrey Norton", "Godfrey", "Mr. Norton"],
        "John": ["John"], "Mrs. Turner": ["Mrs. Turner"]}
makeFromText("scandal-in-bohemia.txt", cast)
count >> size(10, 50)
weight >> width(1, 10)
labelBy(label)
circleLayout()
```

![Who shares paragraphs with whom in "A Scandal in Bohemia"](img/text-cast.png)

**How it works.** `makeFromText(file, terms)` splits the text into
paragraphs and links two characters when they're named in the same one.
`weight` counts those paragraphs. Each character is a key in the
dictionary, and its list holds every way the text refers to them, so
"Irene Adler", "Miss Adler" and "the woman" all count for one node. Nodes get
`count` (mentions), `units` (paragraphs) and `first` (the first paragraph
they appear in). The strongest tie is Holmes and the King (8 paragraphs),
then Holmes and Irene Adler (5). The story is about the contest between
them, conducted through a client.

**Variations.** `by="sentence"` uses smaller units, giving fewer, more
intimate links. `window=15` links names within 15 words of each other.
`scatterLayout(first, count)` puts each character at the point where they
enter the story, which gives a rough cast timeline.

**Pitfalls.** Mentions aren't presence. Watson is named only 11 times
because he narrates, as "I". A first-person narrator is everywhere and
nowhere in a co-occurrence network. Pronouns ("he", "she") aren't counted
at all. Treat the network as "who is named together".

## Build a word network [Intermediate]{.level}

**You have** text with no list of names. **You want** its main words and how
they cluster.

```python
makeFromText("scandal-in-bohemia.txt", maxTerms=50, minCount=4,
             stopwords=["cried", "come", "came", "asked", "looked", "know", "see"])
remove(weight < 2);
louvainClusters(weight=weight)
louvain_class >> color
count >> size(6, 30)
labelBy(label)
forceAtlas2Layout()
```

**How it works.** Without `terms`, `makeFromText` takes the `maxTerms` most
frequent words that occur at least `minCount` times, ignoring a built-in
list of common English words (*the*, *of*, *said*…) and any `stopwords`
you add. `remove(weight < 2)` drops pairs that co-occur only once, the
usual first step against a hairball. Communities then group words that
keep company.

**Pitfalls.** In a single short story, frequent words are mostly the story's
furniture (*room*, *door*, *street*), and communities are weak
(modularity around 0.2). Word networks earn their keep on larger corpora
(many abstracts, many speeches), with a domain stopword list and a stricter
weight threshold.

# Language networks

These recipes follow Mihalcea and Radev, *Graph-Based Natural Language
Processing and Information Retrieval* (2011): words and sentences as
nodes, and random walks over them to rank, summarize and relate.

## Find the keywords of a text (TextRank) [Basic]{.level}

**You have** a text. **You want** the words it is about, which aren't simply
the most frequent ones.

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText` · `wpagerank`
:::

```python
makeFromText("scandal-in-bohemia.txt", window=2, maxTerms=300, minCount=2)
highest(wpagerank, 12) >> table(wpagerank)
highest(count, 12) >> table(count)
wpagerank >> size(4, 30)
labelBy(label)
```

**How it works.** This is TextRank (Mihalcea and Tarau 2004): link words
that occur within two words of each other, then rank them with PageRank,
counting how often they do (`wpagerank`; `pagerank` ignores the weights). A
word ranks high when it sits next to other high-ranking words, so names
and set phrases rise. By PageRank the story is about *holmes, sherlock,
adler, irene, briony, lodge, majesty*. By frequency, after *holmes*, it's
about *man, photograph, know, street, room, door*, the furniture of any story.
Adjacent top words are key phrases: *irene adler*, *briony lodge*.

**Pitfalls.** The original TextRank keeps only nouns and adjectives, which
needs a part-of-speech tagger; here a stopword list does that job more
roughly, so verbs such as *see* and *cried* slip in. Add them to
`stopwords=[...]`.

**See also.** [Build a word network](#build-a-word-network-intermediate) and [Summarize a text](#summarize-a-text-intermediate).

## Summarize a text [Intermediate]{.level}

**You have** a long text. **You want** the few sentences that best stand
for it, or the ones about a given topic.

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromSentences` · `wpagerank` · `personalizedPagerank`
:::

```python
makeFromSentences("scandal-in-bohemia.txt")
sorted(highest(wpagerank, 5), key=lambda n: n.position) >> table(position, text)
```

**How it works.** `makeFromSentences` makes one node per sentence (678
here) and links sentences that share words. The most central sentences
by PageRank are the summary, listed in story order. They name the cast and
the plot: Watson passing Holmes's door, "this marriage rather simplifies
matters", "Irene Adler is married", the photograph found behind the
bell-pull, and Irene's farewell letter. The weight is TextRank's: shared
words over the sentences' log lengths. `method="lexrank"` uses LexRank's
tf-idf cosine instead (Erkan and Radev 2004), which favors short
sentences; in a story full of dialogue, it picks lines like "Sherlock
Holmes."

To focus on one topic, restart the walk from the sentences that mention
it (biased LexRank, Otterbacher et al. 2005). Keep to sentences of a dozen
words or more, so the summary isn't just the seeds:

```python
about = [n for n in g.nodes if "photograph" in n.text.lower()]
personalizedPagerank(about)
long = [n for n in g.nodes if n.words >= 12]
sorted(highest(ppr, 5, long), key=lambda n: n.position) >> table(position, text)
```

The result tells the photograph's story: the plan to take it, Holmes
pulling it from behind the bell-pull, and Watson on why Holmes calls Irene
*the* woman.

**Pitfalls.** An extract is not a summary: sentences lose their context
("he cried"), and two central sentences can say the same thing. Skip a
sentence that is too similar to one already chosen.

**See also.** [Find the keywords of a text](#find-the-keywords-of-a-text-textrank-basic) and [Link documents with similar content](#link-documents-with-similar-content-intermediate).

## Is language a small world? [Intermediate]{.level}

**You want** to know whether words are organized like a social network,
tightly knit locally yet a few steps from anywhere (Ferrer i Cancho and
Solé 2001).

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText` · `averageClustering` · `averagePathLength` · `makeErdosRenyiRandom` · `fitPowerLaw`
:::

```python
makeFromText("scandal-in-bohemia.txt", window=2, maxTerms=1000, minCount=2)
n, C, L, p = len(g.nodes), averageClustering(), averagePathLength(), density()
print(n, len(g.edges), round(C, 3), round(L, 2))
print(fitPowerLaw(degree))
makeErdosRenyiRandom(n, p)
print(round(averageClustering(), 3), round(averagePathLength(), 2))
```

**How it works.** The word network (622 words, 863 links between words
within two words of each other) has clustering 0.095 and average path
length 5.4. A random network of the same size and density has clustering
0.003, thirty times less, and path length 6.2. High clustering with short
paths is the small-world signature. The degree tail fits a power law with
exponent about 3 from degree 4 up, driven by hubs such as *holmes* (37
links). Ferrer i Cancho and Solé found the same pattern, with an exponent
near 2.7, in a corpus of 70 million words.

**Variations.** Zipf's law: `makeFromText(..., maxTerms=100000, minCount=1)`
then `fitPowerLaw(count)` fits the word-frequency distribution (exponent
2.9 from 4 occurrences up here; Zipf's rank law with exponent 1 corresponds
to 2).

**Pitfalls.** One short story is a small sample, and the stopword list
removes the most frequent words, which are the biggest hubs in a real
word network. Compare against a random network of the same size every
time; clustering means little on its own.

**See also.** [*Kitchen: Compare with a random network*](GUESS-for-core.html#compare-with-a-random-network-intermediate) and [*Kitchen: Fit a power law*](GUESS-for-core.html#fit-a-power-law-intermediate).

## Whose side is each word on? [Intermediate]{.level}

**You have** a word network and two words that stand for opposite poles
(*good* and *bad*, two characters, two parties). **You want** every other
word placed between them.

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText` · `harmonicScores` · `minCut`
:::

```python
makeFromText("scandal-in-bohemia.txt", by="sentence", maxTerms=400, minCount=3)
harmonicScores(holmes, adler)
highest(hscore, 12) >> table(hscore)
lowest(hscore, 12) >> table(hscore)
hscore >> color
```

**How it works.** `harmonicScores(positive, negative)` holds the positive
seeds at 1 and the negative ones at 0, and gives every other word the
weighted average of its neighbors (a harmonic function; Zhu, Ghahramani
and Lafferty 2003). A word's score is the chance that a random walk from
it reaches *holmes* before *adler*. Holmes's side is Baker Street: *murmured,
pray, answered, voice, couch, eyes, lit*. Adler's is the plot around her:
*irene, miss, married, love, altar, years*. With seed words such as *good*
and *excellent* against *bad* and *poor*, the same command scores
sentiment, the semi-supervised approach that Mihalcea and Radev survey
for polarity and subjectivity. The seeds can be lists or selections.

**Variations.** `minCut(holmes, adler, capacity=weight)` splits the words
into two camps instead of scoring them: the fewest co-occurrences you
must cut to separate the seeds. Pang and Lee (2004) classified sentences
as subjective or objective this way.

**Pitfalls.** Words that never meet a seed's neighborhood get no score
(None). A hub such as *street* gets a score near the middle simply
because it touches everything. Read the extremes, not the middle.

**See also.** [How related are two words?](#how-related-are-two-words-advanced) and [Word senses with Chinese Whispers](#word-senses-with-chinese-whispers-advanced).

## How related are two words? [Advanced]{.level}

**You want** a distance between words that counts every route between
them, not only the shortest one.

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText` · `walkDistance` · `personalizedPagerank`
:::

```python
makeFromText("scandal-in-bohemia.txt", by="sentence", maxTerms=400, minCount=3)
walkDistance(photograph)
lowest(commute, 8) >> table(commute)
personalizedPagerank(photograph)
for n in g.nodes:
    n.ppr = n.ppr / n.wpagerank
highest(ppr, 8) >> table(ppr)
```

**How it works.** `walkDistance(v)` gives every word's commute time from
*photograph*: the expected number of steps a random walker takes to get
there and back. `method="resistance"` gives the effective resistance,
reading the network as an electrical circuit (Doyle and Snell 1984). Many
routes make two words close even when no single path is short. The closest
words are *holmes, street, man, room, adler, irene, hand*. That's a
lesson: commute time favors hubs, because a walker reaches a hub easily
from anywhere (von Luxburg et al. 2010).

The second measure follows Hughes and Ramage (2007): a random walk that
keeps restarting at *photograph* (personalized PageRank), divided by plain
PageRank to cancel how central each word is anyway. It finds *letter,
bell, dress, evening*: the photograph of Irene in evening dress, hidden
with a letter behind the bell-pull.

**Pitfalls.** On large networks commute times converge to a function of
the two nodes' degrees alone, so they are most useful on small or sparse
graphs. `walkDistance` works on one connected part of up to 5,000 nodes.

**See also.** [Whose side is each word on?](#whose-side-is-each-word-on-intermediate) and [*Kitchen: Paths and distances*](GUESS-for-core.html#paths-and-distances-basic).

## Word senses with Chinese Whispers [Advanced]{.level}

**You want** the different ways a word is used, found from the company it
keeps (word sense induction; Biemann 2006).

::: ingredients
**Ingredients:** `scandal-in-bohemia.txt` · `makeFromText` · `chineseWhispersClusters`
:::

```python
makeFromText("scandal-in-bohemia.txt", by="sentence", maxTerms=400, minCount=3)
context = hand.neighbors()
remove([n for n in g.nodes if n not in context]);
remove(weight < 2);
removeDisconnected();
chineseWhispersClusters(weight=weight)
groupBy(cw_class)[:4] >> table
```

**How it works.** Keep only the words that share a sentence with *hand*,
dropping *hand* itself, and cluster what's left. Without the word in the
middle, its contexts fall apart into groups, one per use. Chinese Whispers
suits this: it is fast, needs no number of clusters, and leaves small
groups small. In one story, the uses are scenes: the photograph found
by Holmes's hand, the fire alarm (*fire, room, rushed, cry, raise*), and
the masked visitor (*face, mask, visitor, strange*). Over a corpus, the
same procedure separates senses, such as *bank* the river from *bank* the
money.

**Pitfalls.** Clusters depend on the threshold `remove(weight < 2)`:
lower keeps more words and merges uses, higher leaves fragments.
Run it on a few thresholds before trusting a split.

**See also.** [Build a word network](#build-a-word-network-intermediate) and [*Kitchen: Communities*](GUESS-for-core.html#communities-basic).

# Citation networks

## Explore a citation network [Basic]{.level}

::: ingredients
**Ingredients:** `vis-papers.gdf` · `indegree` · `pagerank` · `generation` · `hub` · `authority`
:::

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
[(n, n.indegree, n.cites, n.title[:50]) for n in highest(indegree, 5)] >> table(columns=["paper", "indegree", "cites", "title"])
[(n, round(n.pagerank, 3), n.title[:50]) for n in highest(pagerank, 5)] >> table(columns=["paper", "pagerank", "title"])
```

**How it works.** Edges run from the citing paper to the cited one, so
`indegree` counts citations *within this set*. `cites` is the paper's
citation count from anywhere, which is much larger. Fruchterman and
Reingold's 1991 force-directed paper is the most cited here. `pagerank`
rewards papers cited by well-cited papers, so it favors foundations: the
annotated bibliography of Di Battista et al. (1994) and Eades's 1984
spring heuristic rank highest. `generation` is each paper's topological
level, counting back through chains of citation.
`removeDisconnected()` drops the 265 papers with no citation links to the
rest of the set.

**Variations.** Hubs and authorities (HITS; Kleinberg 1999) separate the
two jobs a paper can do:

```python
[(n, n.outdegree, n.title[:50]) for n in highest(hub, 5)] >> table(columns=["paper", "outdegree", "title"])
[(n, n.indegree, n.title[:50]) for n in highest(authority, 5)] >> table(columns=["paper", "indegree", "title"])
```

A good hub cites good authorities, and a good authority is cited by good
hubs. The hubs are surveys that cite the classics: Gibson et al.'s 2012
survey of layout techniques (51 references in the set), Kwon et al. 2017,
and Kobourov's two overviews of force-directed drawing (one a chapter of
Tamassia's handbook).
The authorities are those classics: Fruchterman and Reingold, Kamada and
Kawai, Eades, Di Battista et al. and Davidson and Harel. PageRank blends
the two roles into one score; HITS keeps them apart, which is how to find
the best reading list (a hub) on a topic.

## Rank papers from a few judgements [Intermediate]{.level}

**You want** to sort a whole literature by how close each paper is to the
kind of work you care about, and you can judge only a handful of papers
yourself.

::: ingredients
**Ingredients:** `vis-papers.gdf` · `rankFromPreferences`
:::

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
paper = {n.label: n for n in g.nodes}
theory = [paper["Kant 1996"], paper["Rosenstiehl 1986"], paper["Chrobák 1995"]]
design = [paper["Herman 2000"], paper["Wongsuphasawat 2017"], paper["Doncheva 2012"]]
rankFromPreferences([(a, b) for a in theory for b in design], smooth=0.1)
rank >> color(blue, red, midpoint=0.49)
[(n, round(n.rank, 2), n.title[:50]) for n in highest(rank, 8)] >> table(columns=["paper", "rank", "title"])
[(n, round(n.rank, 2), n.title[:50]) for n in sortBy(rank)[:8]] >> table(columns=["paper", "rank", "title"])
```

![Papers colored by rank: near the planar-drawing algorithms (red), near the visualization tools (blue), no evidence (white)](img/text-rank-prefs.png)

**How it works.** Each pair `(a, b)` says "rank a above b". Here three
algorithm papers on planar drawing are each preferred to three papers about
visualization systems and their users: nine judgements in all.
`rankFromPreferences` (Agarwal's *ranking on graph data*, 2006) gives
every paper a score in `rank` that keeps those nine orders and changes
little along a citation. So a paper takes the side of the papers it cites
and is cited by. The top of the list is convex and grid drawings of planar
graphs (Bonichon 2007, Felsner 2001, Chrobák 1997); the bottom is
visualizations of neural networks and of genetic or protein data (TensorFlow's
graph viewer, NetView). Checked against OpenAlex's keywords, a theory paper
outranks a design paper 96.5% of the time, among the 205 papers that
carry one kind of keyword and not the other.

**Variations.** Agarwal's own examples rank in levels: a document's own
newsgroup first, then the rest of its category, then everything else. Give
a third weight to say how far apart two levels are:
`(a, b, 2)` asks for a gap twice as wide as `(a, b)`.
[*Biology: Rank genes from a few known ones*](GUESS-for-biology.html#rank-genes-from-a-few-known-ones-intermediate)
does this with three levels.

**Pitfalls.** `smooth` sets how far the judgements spread. At 1, the
default, the network pulls every paper toward the middle and the two
sides blur; at 0.1 they reach only a few citations out. Papers far from
every judged paper stay near the middle (about 0.49): no evidence either
way, which is not the same as "in between". Labels are not unique (954
labels for 1,044 papers), so check that `paper[...]` found the paper you
meant.

**See also.** [Explore a citation network](#explore-a-citation-network-basic) and [Name the research fronts](#name-the-research-fronts-intermediate).

## Cumulative advantage [Intermediate]{.level}

**You want** to know why a few papers collect most of the citations, and
whether "the cited get cited more" is enough to explain it.

::: ingredients
**Ingredients:** `makePriceModel` · `born` · `revealUpTo` · `fitPowerLaw`
:::

```python
makePriceModel(500, c=3, a=1, seed=1)
indegree >> size(4, 30)
born >> color("200,60,40", "120,160,230")
center(g.nodes)
revealUpTo(150)
```

![Price's model after 150 of 500 papers: early papers (red) already collect the citations](img/text-price-model.png)

**How it works.** In Price's model (1976) papers arrive one at a time and
each cites c earlier ones, chosen in proportion to their citations so far
plus a head start a: *cumulative advantage*. `makePriceModel(n, c, a)`
grows such a network and records when each paper (and citation) arrived
in the field `born`. `revealUpTo(step)` shows the network as it was at
that step, with every paper already in its final place, so calling it with
growing steps (or from a timer) replays the growth. The oldest papers end
up the most cited: they have had the longest to accumulate.

The model predicts a power-law tail with exponent α = 2 + a/c, and a power
law in k + a rather than in k, so fit it with `shift=a`:

```python
makePriceModel(20000, c=3, a=1, seed=1, layout=false)
fitPowerLaw(indegree, shift=1)            # alpha about 2.24; theory 2.33
makeFromGDF("vis-papers.gdf")
fitPowerLaw(indegree)                     # the real set: about 3.0, from 13 citations up
```

The real graph-drawing papers have a steeper tail (α ≈ 3.0 from 13
citations up, only 80 papers in the tail) than the model with the same
mean of about 4 references per paper. A citation set chosen by topic is a
slice of the literature, not a closed system.

**Pitfalls.** Fitted exponents come out below the formula on finite
networks, and creep up as n grows (2.09 at 2,000 papers, 2.24 at
20,000). Fitting `indegree` without `shift=a` reads lower still. A good
fit is not evidence of the mechanism: other models, such as copying
citations from a paper you read, give the same tail.

**See also.** [Does the field densify?](#does-the-field-densify-intermediate) and [*Kitchen: Fit a power law*](GUESS-for-core.html#fit-a-power-law-intermediate).

## Does the field densify? [Intermediate]{.level}

**You have** a citation network with publication years. **You want** to see
how it grew: does every new paper cite more of the old ones?

::: ingredients
**Ingredients:** `vis-papers.gdf` · `statsOverTime`
:::

```python
makeFromGDF("vis-papers.gdf")
growth = statsOverTime(year, steps=8)
```

**How it works.** `statsOverTime(year)` rebuilds the network as it stood at
eight points in time and measures each: nodes, edges, density, the share in
the largest connected piece, the effective diameter and clustering. It
plots them and fits the *densification* exponent a in edges ∝ nodes^a.
Leskovec, Kleinberg and Faloutsos found a > 1 in citation, patent and web
networks: the average number of links grows over time. Here a is 1.73:
graph-drawing papers cite more and more of their field. The effective
diameter (the number of steps within which 90% of connected pairs lie)
grows from 1 to 4.7 as the field joins up, rather than shrinking as in
the largest networks Leskovec studied.

**Variations.** Compare with a model that densifies by design. In the
*forest fire* model (Leskovec, Kleinberg and Faloutsos) each new paper cites
a random earlier one, then some of the papers that one cites and is cited
by, and so on outwards, like a reader following references:

```python
makeForestFire(1000)
statsOverTime(born, steps=8)
```

The model densifies with a = 1.17, and its effective diameter stays between
5.2 and 5.7 as it grows from 143 to 1,000 papers. The graph-drawing
literature densifies much faster (1.73) than this model.

**Pitfalls.** A collection gathered by searching recent literature
under-represents old papers and their citations, which can fake or hide
densification.

**See also.** [Cumulative advantage](#cumulative-advantage-intermediate), [Name the research fronts](#name-the-research-fronts-intermediate) and [*Kitchen: Paths and distances*](GUESS-for-core.html#paths-and-distances-basic).


## What is this collection about? [Basic]{.level}

**You want** a quick look at what a set of documents covers, and anything
that doesn't belong.

::: ingredients
**Ingredients:** `vis-papers.gdf` · `wordCloud`
:::

```python
makeFromGDF("vis-papers.gdf")
wordCloud(title, count=60)
```

**How it works.** `wordCloud(field)` counts the words of a text field,
leaves out common English words, and draws the most frequent ones sized by
count. It is linked like the other charts: hover a word to light up the
papers whose title contains it, and click it to select them.

Most of the words are what you'd expect from graph drawing, such as
"graph", "visualization", "layout" and "force". But "forcing", "radiative"
and "aerosol" are there too. Ninety of the papers are climate science about
the "direct radiative forcing" of aerosols: the OpenAlex title search for
"force-directed" that helped collect the set matched them too. Hovering
"radiative" shows they form an island of their own: 247 citations among
themselves and none to or from the rest. Leave out the words you've
already understood to see what comes next:

```python
makeFromGDF("vis-papers.gdf")
wordCloud(title, stopwords=["graph", "graphs", "visualization", "drawing", "network", "networks"])
offtopic = [n for n in g.nodes if "forcing" in n.title.lower()]
len(offtopic)
```

**Pitfalls.** Counts are of words, not ideas: "network" and "networks" are
separate, and short phrases such as "force-directed" break into two words.

## Find the main path of a field [Intermediate]{.level}

**You want** the backbone of a field's history: the chain of papers through
which most of its citation paths run.

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
mp = mainPath()
showOnly(mp)
scatterLayout(year, generation)
mp.color = red
labelBy(label)
g.nodes.labelpos = "outside"
optimizeLabels()
```

![The main path of graph-drawing research](img/text-mainpath.png)

**How it works.** `mainPath()` performs main path analysis (Hummon and
Doreian). For every citation it counts how many chains from the newest
papers back to the oldest pass through it (its *search path count*,
stored as `spc`, a share of all such chains). Then it follows the
heaviest links. `mp` holds the path's papers and citations, and
`showOnly(mp)` shows exactly those (not the other citations among the same
papers). `scatterLayout(year, generation)` lays it out as a timeline: year across,
citation depth up. Here the path runs from Chiba et al. (1985) and Tamassia
et al. (1988) through Kamada–Kawai (1989) and Fruchterman–Reingold (1991)
to the multilevel methods of 2000–2006 (Walshaw, Harel and Koren,
Hachul and Jünger). It then turns to edge bundling (2008–2010, including
Holten's force-directed bundling), then to the visualization of dynamic
graphs (2011–2016), and ends at a 2024 review of how layout algorithms are
evaluated. That's the field's arc from drawing small graphs to drawing
large and changing ones.

**Variations.** `spc >> size(1, 10)` (before `showOnly`) widens edges by
their path count, showing the main path and its strongest tributaries.

**Pitfalls.** The main path is only as good as the paper set. It can't
pass through work that the search missed. Citation cycles (papers citing
each other's preprints) are ignored, so check `feedbackEdges()` if the
path looks odd.

## Name the research fronts [Intermediate]{.level}

**You want** the field's subareas, each with a name.

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
leidenClusters() >> table
kw = readSets("vis-paper-keywords.csv", item="paper", set="keyword")
[{"papers": len(grp), "keyword": enrichment(grp, kw, show=False)[0]["set"], "most cited": sortBy(grp, indegree)[-1]}
 for grp in groupBy(leiden_class)[:6]] >> table
```

**How it works.** Communities in a citation network are groups of papers
that cite each other: research fronts. `enrichment` names each one by its
most over-represented keyword ([*Biology: Find modules and name them*](GUESS-for-biology.html#find-modules-and-name-them-intermediate)),
and the most cited member makes a good exemplar. The fronts found here
are force-directed layout (around Fruchterman–Reingold), node-link
diagrams and surveys (around Di Battista et al.'s book), planar and
linear-time algorithms, aesthetics and symmetry (around Purchase's
readability studies), hierarchical and Graphviz-style layout (around
Gansner et al.), and dynamic network visualization.

**Variations.** To see how the fronts formed, find communities in the
network as it stood at a few dates and follow them from one to the next:

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
for yr in [2024, 2010, 2000]:             # the latest first: each step removes later papers
    remove(year > yr)
    removeDisconnected()
    leidenClusters()
    saveState(yr)
events = trackCommunities(leiden_class, states=[2000, 2010, 2024])
plotFlow(community_track, states=[2000, 2010, 2024])
```

`trackCommunities` matches each community with those of the next state
that share enough of its papers (Jaccard similarity at least 0.3), labels
what happened (continue, growth, shrink, merge, split, birth, death), and
gives every front an id that stays the same across states, in
`community_track`. The front around Tamassia et al. (1988) and Di Battista
et al. (1994), the planar and orthogonal drawing algorithms, has 38 papers
in 2000, 64 in 2010 and 109 in 2024, when it has merged with the front on
dynamic drawings around Cohen et al. (1995). The off-topic climate papers
(around Haywood 1997) are a front of their own throughout, growing from 16
to 64. Most of 2024's 39 fronts are born after 2000. `plotFlow` draws the
same story as an alluvial chart: a column per year, a bar per front, and
bands for the papers each front passes on, so the merge shows as two bands
joining. For a state every few years, `makeSnapshots(year, step=4)` and
`clusterStates()` do the loop for you, and keep communities from
reshuffling between steps.

**See also.** [Link documents with similar content](#link-documents-with-similar-content-intermediate) and [Map the keywords](#map-the-keywords-intermediate).

## Papers cited together [Intermediate]{.level}

**You want** the field's classic groups of papers, as later authors see
them: the works they cite side by side.

::: ingredients
**Ingredients:** `vis-papers.gdf` · `cocitation` · `bibliographicCoupling`
:::

```python
makeFromGDF("vis-papers.gdf")
cocitation()
[(e.node1, e.node2, e.shared) for e in highest(shared, 4)] >> table(columns=["paper", "paper", "cited together"])
remove(shared < 5);
removeDisconnected();
louvainClusters(weight=weight)
[{"papers": len(grp), "most cited": highest(cites, 3, grp)} for grp in groupBy(louvain_class)[:5]] >> table
```

**How it works.** `cocitation()` opens a new graph on the same papers,
linking two when later papers cite both (Small 1973); `shared` counts those
papers. Fruchterman 1991 and Kamada 1989, the two classic force-directed
layout papers, are cited together 97 times. Keeping pairs cited together
at least five times leaves 184 papers, and their communities are the
field's canon in groups: force-directed layout (Eades, Kamada,
Fruchterman), surveys and matrix views (Di Battista's book, Herman,
Henry), software (Graphviz, ForceAtlas2), planar drawing (Tamassia, Kant)
and readability studies (Purchase). Unlike the citation communities of
the previous recipe, these groups are made by the citing authors, not by
the papers themselves.

**Variations.** `bibliographicCoupling()` links two papers that cite the
same earlier work (Kessler 1963). It suits new papers that nobody has
cited yet: the most strongly coupled pair is Beck 2016 and Beck 2014, two
surveys of dynamic graph visualization with 34 references in common.
`method="salton"` divides each count by the square root of the product of
the two papers' counts, so that two much-cited papers aren't linked only
for being much cited. For co-authorship, fractional counting (each paper
adding 1/(authors − 1) to each pair of its authors) is
`project(kind, "author", method="newman")`.

**Pitfalls.** Co-citation sees only citations inside the collection: two
papers cited together by work outside it get no link. Old papers collect
co-citations for longer, so compare papers of similar age.

**See also.** [Name the research fronts](#name-the-research-fronts-intermediate) and [Who writes with whom?](#who-writes-with-whom-intermediate).

# Co-authorship and keywords

## Who writes with whom? [Intermediate]{.level}

**You have** a table of papers and their authors. **You want** the
collaboration network.

::: ingredients
**Ingredients:** `vis-paper-authors.csv` · `makeFromTwoMode` · `project`
:::

```python
makeFromTwoMode("vis-paper-authors.csv", "paper", "author")
crowded = [n for n in g.nodes if n.kind == "paper" and n.degree >= 20]
len(crowded)
for p in crowded: remove(p)
project(kind, "author")
removeDisconnected();
highest(affiliations, 5) >> table(affiliations, degree)
```

**How it works.** `makeFromTwoMode(file, "paper", "author")` reads one
row per authorship as a two-mode network: paper and author nodes, with
`kind` saying which. `project(kind, "author")` then links authors who
wrote together ([*SNA: Project onto one kind*](GUESS-for-sna.html#project-onto-one-kind-intermediate)). `affiliations` is each
author's number of papers in the set. Peter Eades, Stephen Kobourov and
Roberto Tamassia have the most.

**Pitfalls.** One paper with 25 authors adds 300 ties to the projection,
and swamps the collaboration structure. Here, four such papers turn out to
be atmospheric science: the title search for "force-directed" matched
"direct ... forcing". Look at the outliers before projecting. They're
where data problems hide. Removing papers with 20 or more authors fixes
both problems.

## Co-authors from a BibTeX file [Basic]{.level}

**You have** a bibliography in BibTeX, exported from Zotero, Mendeley,
JabRef or Google Scholar, or kept by hand for a paper. **You want** the
people in it and who wrote with whom.

::: ingredients
**Ingredients:** `vis-papers.bib` · `makeFromBibTeX`
:::

```python
makeFromBibTeX("vis-papers.bib")
papers >> size(4, 24)
highest(weight, 3) >> table(weight)
```

**How it works.** `makeFromBibTeX(file)` makes a node for each author and
links two authors when they share an entry, with `weight` counting the
entries they share. Each author gets `papers`, `first_year` and
`last_year`. Names written "Last, First" and "First Last" are matched, and
LaTeX accents such as `M{\"u}ller` become letters. The file holds 300
highly cited papers on graph drawing and network visualization, made from
the same OpenAlex data as `vis-papers.gdf`. It gives 1,030 authors and
3,027 ties. The strongest tie is Emden Gansner and Stephen North (six
papers together, the Graphviz authors), then Di Battista and Tamassia,
Batagelj and Mrvar (Pajek), and Fekete and Henry, at four each.

`mode="papers"` keeps the entries as nodes: a two-mode network of papers and
authors with `kind`, and papers carrying `title`, `year` and `type`
(`article` or `inproceedings`). From there, `project(kind, "author")` gives
the co-authorship network with the weighting choices of *Who writes with
whom?*.

**Pitfalls.** The largest connected group, 91 authors, is not about
visualization at all: it is atmospheric scientists, brought in by papers on
"direct forcing" that matched the title search for "force-directed". A
bibliography inherits the mistakes of whatever search built it, so look at
the biggest groups before reading them as a field. Names also vary between
sources: initials, accents and even the hyphen in "Jean‐Daniel" (here a
Unicode hyphen) make one person into two nodes, so check near-duplicate
labels.

## Map the keywords [Intermediate]{.level}

```python
makeFromTwoMode("vis-paper-keywords.csv", "paper", "keyword")
project(kind, "keyword", method="jaccard")
remove(affiliations < 8);
remove(weight < 0.05);
showOnly(giantComponent())
louvainClusters(weight=weight) >> table
louvain_class >> color
affiliations >> size(12, 60)
labelBy(label)
affiliations >> labelsize
forceAtlas2Layout()
```

![Keyword co-occurrence in graph-visualization papers](img/text-keywords.png)

**How it works.** Projecting papers × keywords onto the keywords links
two keywords when papers share them. Jaccard weights (shared papers ÷
papers with either) keep a ubiquitous keyword like "network visualization"
(382 papers) from linking to everything. Removing rare keywords (in fewer
than 8 papers) and weak links leaves 86 keywords. The 73 that stay connected
form a thematic map whose communities are the field's topics. Filter
first, then keep the largest component, since each removal can strand
more nodes.

# Similarity

## Link documents with similar content [Intermediate]{.level}

**You have** documents described by features (keywords, term counts,
measurements). **You want** each document linked to the ones most like it,
whether or not they cite each other.

::: ingredients
**Ingredients:** `vis-paper-keywords.csv`, `vis-papers-nodes.csv` · `makeFromSimilarity`
:::

```python
makeFromSimilarity("vis-paper-keywords.csv", features="keyword", values="score", count=4)
makeFromCSV("vis-papers-nodes.csv")
leidenClusters(weight=weight) >> table
kw = readSets("vis-paper-keywords.csv", item="paper", set="keyword")
[{"papers": len(grp), "keyword": enrichment(grp, kw, show=False)[0]["set"]} for grp in groupBy(leiden_class)[:5]] >> table
```

**How it works.** `makeFromSimilarity` turns a table into a network:
each row (here, each paper) is linked to its `k` most similar rows. The
table can be *wide* (one column per feature) or, as here, *long*, with one
row per paper, keyword and score (`features=` and `values=` name the
columns). `method` chooses the similarity:

| method | similar when | use for |
|---|---|---|
| `"cosine"` (default) | profiles point the same way | term weights, keyword scores |
| `"correlation"` | values rise and fall together | expression profiles, time series |
| `"jaccard"` | the same features are present | yes/no data |
| `"euclidean"` | values are close | measurements on one scale |

`threshold=0.5` links every pair at least that similar instead of the top
`k`, and `mutual=true` keeps only pairs that are in each other's top `k`.
`makeFromCSV` then adds titles and years from the node table.

**Pitfalls.** A k-nearest-neighbor network links every node to *k* others,
even an outlier with no real neighbors, so look at the weights
(`plotHistogram(weight)`). A threshold network leaves outliers isolated,
which is often more honest.

# Live sources

## Wikipedia's link neighborhood [Basic]{.level}

```{.python .norun}
makeFromWikipedia("Graph drawing", limit=100)
indegree >> size(4, 30)
labelBy(label)
forceAtlas2Layout()
```

**How it works.** `makeFromWikipedia(title)` opens an article, the
articles it links to (up to `limit`), and every link among them. Sizing
by `indegree` shows which linked articles the neighborhood itself
points to most: the topic's core concepts. Pages that citation templates
link to everywhere (such as "Doi (identifier)") are left out. `lang=`
picks another language edition. Comparing editions is a study in itself.

## The bow tie of a link network [Intermediate]{.level}

**You want** to know how a directed network of links hangs together: which
pages can reach which, and which only receive or only send.

::: ingredients
**Ingredients:** `polblogs-sample.gdf` · `bowTie` · `bowtie`
:::

```python
makeFromFile("polblogs-sample.gdf")
bowTie()
bowtie >> color
legendFor(bowtie)
```

![The bow tie of 600 political blogs](img/text-bowtie.png)

**How it works.** In 2000 Broder and colleagues found that the Web is shaped
like a bow tie. A strongly connected *core* of pages can all reach one
another. An *in* set can reach the core but not be reached from it, and an
*out* set is reached from the core but doesn't link back. *Tendrils* hang
off in or out, *tubes* run from in to out past the core, and the rest
isn't connected to the core at all. `bowTie()` sorts the nodes into those
parts, stores the part in the field `bowtie`, and returns it, with the
sizes in `.sizes`:

| part | blogs | share | the Web, 1999 |
|---|---|---|---|
| core | 224 | 37% | 28% |
| in | 89 | 15% | 21% |
| out | 69 | 12% | 21% |
| tendrils | 22 | 4% | 22% (with tubes) |
| outside | 196 | 33% | 8% |

The blogs' core is liberal and conservative alike (92 of 224 liberal), so
the two camps are linked into one structure even if they link mostly to
their own side. Many blogs in `in` link to the big blogs but nobody links
back to them.

**Pitfalls.** This is a random sample of 600 of the 1,490 blogs, which
keeps the proportions but cuts links: the third outside the bow tie is
partly an effect of sampling. In-sets and out-sets depend on direction,
so check that edges run from the linking page to the linked one.

## Any field's literature, from OpenAlex [Basic]{.level}

```{.python .norun}
makeFromOpenAlex("edge bundling", limit=200)
removeDisconnected();
mp = mainPath()
leidenClusters()
```

**How it works.** `makeFromOpenAlex(words)` builds the same kind of
citation network as `vis-papers.gdf` for any topic: the most cited works
with the words in their titles, and the citations among them.
`mode="authors"` gives the paper–author network for co-authorship
recipes. Every recipe in the citation chapters then works on the field you
care about. Remember the pitfalls of title search: synonyms are missed and
homonyms are caught.

## Who voices whom, from AniList [Basic]{.level}

**You want** a series' cast as a network: the characters and the actors who
voice them.

```{.python .norun}
q = """{ Media(search: "Cowboy Bebop", type: ANIME) { id __typename title { english }
          characters(perPage: 25) { edges { role
            node { id __typename name { full } }
            voiceActors(language: JAPANESE) { id __typename name { full } } } } } }"""
makeFromGraphQL(q, "https://graphql.anilist.co")
kind >> color
labelBy(label)
forceAtlas2Layout()
```

**How it works.** AniList, a community database of anime and manga,
answers GraphQL queries without a login (see *Open data from a GraphQL
service* in the core cookbook). The series links to its characters, each
edge carrying the character's `role` (`MAIN` or `SUPPORTING`), and each
character links to the actors who voice them. Leave out
`(language: JAPANESE)` to bring in every dubbed language: an actor's
`languageV2` then says which. Asking for `staff` and other series by the
same actors (`characterMedia`) grows the cast into a network of studios
and series.

# Knowledge graphs

## Query Wikidata [Intermediate]{.level}

**You want** a network from a public knowledge graph, here "influenced by"
links among philosophers.

```{.python .norun}
q = """SELECT ?source ?sourceLabel ?target ?targetLabel WHERE {
  ?source wdt:P106 wd:Q4964182; wdt:P737 ?target .
  ?target wdt:P106 wd:Q4964182 .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 400"""
makeFromSPARQL(q)
indegree >> size(6, 40)
labelBy(label)
g.nodes.labelpos = "outside"
forceAtlas2Layout()
```

**How it works.** `makeFromSPARQL(query)` runs a SPARQL query (on Wikidata
unless you give another endpoint) whose rows bind `?source` and `?target`.
`?sourceLabel`/`?targetLabel` become labels, and any other variables
become edge fields. In Wikidata, `P106` is occupation, `Q4964182` is
philosopher and `P737` is "influenced by", so edges run from each
philosopher to their influences. The most cited influences are Aristotle,
Marx, Plato, Hegel and Descartes.

**Pitfalls.** Knowledge graphs are incomplete in uneven ways: famous,
Western and recent subjects are better covered. `LIMIT` also truncates
silently. Read the result as "what Wikidata records", and check the
total count with a `COUNT(*)` query.

# History and geography

## Where was a field made, and when? [Intermediate]{.level}

**You want** to see the geography of a body of work change over time:
which places took part, and when they joined.

::: ingredients
**Ingredients:** `vis-institutions.gdf` · `geoLayout` · `showTime`
:::

```python
makeFromGDF("vis-institutions.gdf")
geoLayout(projection="equirectangular")
papers >> size(3, 24)
firstyear >> color(blue, red)
legendFor(firstyear)
g.edges.color = "120,120,120,30"
showTime(1999, firstyear)
```

![Institutions publishing on graph drawing before 2000](img/text-geography.png)

**How it works.** Each institution sits where it is (`geoLayout`), sized
by its number of papers and colored by the year it first appears.
`showTime(1999, firstyear)` shows only the institutions active by 1999,
and the edges between them. Step the year and the map fills in. *View →
Timeline* gives a slider. In the 1980s the field is mostly American (20 of
32 institutions). Germany, Britain, Australia and Canada join in the
1990s, and by the 2010s France has the second-largest group. In the 2020s
the largest group of newly active institutions is Chinese (42 of 143).

**Pitfalls.** A paper set built from title searches in English, sorted by
citations, under-counts recent work (it hasn't been cited yet) and work
published in other languages. The off-topic atmospheric-science papers
from *Who writes with whom?* bring their institutions too. A map makes a
sample look like a census. Say how the sample was drawn.

**See also.** [*Kitchen: Show a network as of a date*](GUESS-for-core.html#show-a-network-as-of-a-date-intermediate).

## Do collaborations cross borders? [Intermediate]{.level}

```python
makeFromGDF("vis-institutions.gdf")
rows = []
for d in (1990, 2000, 2010, 2020):
    ties = [e for e in g.edges if d <= e.firstyear < d + 10]
    abroad = [e for e in ties if e.node1.country != e.node2.country]
    rows.append((d, len(ties), round(len(abroad) / len(ties), 2)))
rows >> table(columns=["decade", "ties", "share abroad"])
geoLayout(projection="equirectangular")
g.edges.visible = false
for e in g.edges: e.visible = e.node1.country != e.node2.country
bundleEdges()
```

**How it works.** Each edge is a collaboration between two institutions,
dated by their first joint paper. Comparing the two ends' countries
shows how international the field's collaborations are: about half the
ties formed in each decade from the 1990s to the 2010s join institutions
in different countries, rising to 64% in the 2020s. The last lines show
only the cross-border ties on the map, bundled so the transatlantic and
transpacific corridors stand out.

# Case studies

## Case study: the contest in "A Scandal in Bohemia" [Basic]{.level}

```python
cast = {"Holmes": ["Holmes", "Sherlock"],
        "Irene Adler": ["Irene Adler", "Irene", "Miss Adler", "the woman",
                        "Mrs. Norton"],
        "the King": ["King", "Majesty", "Count Von Kramm", "Von Kramm"],
        "Godfrey Norton": ["Godfrey Norton", "Godfrey", "Mr. Norton"]}
makeFromText("scandal-in-bohemia.txt", cast)
sortBy(first) >> table(first, units)
```

The `first` field gives the order of entrances. Irene Adler is named in
the third paragraph (Watson's frame: she is "the woman"), long before the
King appears (paragraph 47), and Godfrey Norton comes last. Holmes is tied
to both the King and Irene Adler, and Norton only to her. The King and
Irene Adler, whose quarrel is the story, are never named in the same
paragraph, though he spends pages telling her story. In dialogue, speakers
are rarely named, so the paragraphs where he speaks about her don't
mention him. A co-mention network shows who is *named* together. Here
that means the plot runs through Holmes, but conversations don't show up.
For a play, where every speech is labeled with its speaker, link speakers
by scene instead.

## Case study: how graph drawing grew up [Advanced]{.level}

```python
makeFromGDF("vis-papers.gdf")
removeDisconnected();
leidenClusters() >> table
mp = mainPath()
addNodeField("decade", INTEGER, 0)
kw = readSets("vis-paper-keywords.csv", item="paper", set="keyword")
names = {}
for grp in groupBy(leiden_class)[:8]:
    names[grp[0].leiden_class] = enrichment(grp, kw, show=False)[0]["set"]
for n in g.nodes: n.decade = n.year // 10 * 10
rows = []
for d in (1980, 1990, 2000, 2010):
    fronts = sorted(groupBy(decade == d, leiden_class), key=len)[-3:]
    top = ", ".join(f"{names.get(f[0].leiden_class, 'other')} ({len(f)})" for f in reversed(fronts))
    rows.append((d, len(decade == d), top))
rows >> table(columns=["decade", "papers", "largest fronts"])
```

This puts the pieces together. Each research front is named by its top
keyword, and the papers of each decade are counted by front. In the 1980s
and 1990s the largest front is algorithmic ("linear-time algorithms":
planar and orthogonal drawing), with layout second. By the 2000s, the
force-directed "network visualization" front and the "node-link diagrams"
front have caught up. In the 2010s node-link work (bundling, surveys,
evaluation) leads. Overlay the main path (`mp.color = red`), which moves
through the same fronts in the same order. One citation network and three
recipes (communities, their names, the main path) give a defensible short
history of a field. Check it against what its practitioners say, of
course.

# Capstone

## Capstone: a literature explorer [Advanced]{.level}

**The problem.** A newcomer to a field wants to explore its literature
as a living thing: how it grew, what its fronts are, which papers
matter, and how the main line of work runs through it. This recipe builds
a literature explorer on the graph-drawing papers:

- a year slider grows the citation network up to the chosen year;
- a drop-down highlights one research front, named by keyword;
- a checkbox overlays the main path;
- a click on a paper shows its title, venue and citation count, and a
  right-click shows everything that builds on it;
- the legend explains the colors by front.

```python
makeFromGDF("vis-papers.gdf")
_ = removeDisconnected()
forceAtlas2Layout()
_ = leidenClusters()
kw = readSets("vis-paper-keywords.csv", item="paper", set="keyword")
fronts = {}
for grp in groupBy(leiden_class)[:8]:
    fronts[enrichment(grp, kw, show=False)[0]["set"]] = grp[0].leiden_class
leiden_class >> color
mp = mainPath()
indegree >> size(3, 28)

def until(y):
    showTime(int(y), year)
    shown.text = f"{len(year <= int(y))} papers by {int(y)}"

def front(name):
    g.nodes.labelvisible = false
    members = (leiden_class == fronts[name])
    for n in highest(indegree, 6, members): n.labelvisible = true
    center(members)

def main_path(on):
    g.edges.width = 1
    if on:
        for e in mp:
            if e in g.edges: e.width = 6

def paper(n):
    about.text = f"{n.label}: {n.title} ({n.venue or 'no venue'}); cited {n.cites} times overall"

shown, about = Label(""), Label("click a paper")
ui.dock(Panel("Literature", Slider(1980, 2024, 2024, label="year", onChange=until),
              Dropdown(sorted(fronts), label="research front", onChange=front),
              Checkbox("main path", onChange=main_path), shown, about, position="bottom"))
graphevents.clickNode = paper
item = NodeEditorPopup.addItem("Show what builds on this")
item.menuEvent = lambda n: showOnly(ancestors(n) | [n])
until(2024)
center(giantComponent())
```

![A literature explorer: graph-drawing research, colored by research front](img/app-text.png)

**How it works.**

- **The slider.** `showTime(t, year)` shows the papers published by year
  `t` and the citations among them, so dragging it replays the field's
  growth.
- **The fronts.** They're Leiden communities named by their top keyword
  (the research-fronts recipe), and the drop-down labels each front's
  most cited papers.
- **The main path.** `mainPath()` is computed once. The checkbox widens
  its edges.
- **The right-click item.** It uses `ancestors`: in a citation network
  (citing → cited), the ancestors of a paper are everything that cites it,
  directly or through others, which is its intellectual descendants.
