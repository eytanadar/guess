# Plan: what the NETS/PHYS 7052 course showed

Checked 2026-12-28 against the course "Computational Methods for Network Science" (Fall 2026;
untracked copy in nets7052_fa26/, MIT licence, so its code may be read). Four agents ran classes 02-22
with networkx (or the notebooks' stored outputs) and the same steps in GUESS; reports in the session
scratchpad (`nets7052/{a,b,c,d}/report.md`).

Most steps match exactly or within Monte Carlo error: graph building, components and paths, clustering,
community detection (Girvan-Newman, Louvain, modularity, nulls), every link-prediction AUC, random-walk
MFPT and commute times, SIS/SIR spread, temporal windows, backbone evaluation, sampling estimators,
reconstruction by correlation, partial correlation, glasso and Ising, and the street networks. Not
checked: graph-tool data not shipped, live scraping, GIS steps, the GCN (no GNN, decided earlier).

## Decisions

1. **Weighted centralities: decided 2026-12-28.** `eigenvector`, `pagerank`, `hub`, `authority` become
   unweighted (as networkx, and as the other plain fields); weighted twins `weigenvector`, `wpagerank`,
   `whub`, `wauthority`, following degree/strength, betweenness/wbetweenness. Commands with `weight=`
   (louvainClusters, communication, walkDistance) stay as they are.
2. **Self-loop degree: decided 2026-12-28.** A self-loop counts 2 toward degree (as networkx), so
   handshake and Euler parity counts hold. Strength counts its weight twice likewise.
3. **`toUndirected()`: decided 2026-12-28.** Keep `combine="sum"` (Pajek, igraph; right for counts and
   flows). Its note says how many pairs merged and that `combine="max"` keeps the larger (the lead does
   this after batch S merges).
4. **`x`, `y`, `true` stay reserved: decided 2026-12-28.**

## Batch S: bugs (plus decisions 1 and 2)
- `makeFromCSV(edges, nodes=..., header=false)` ignores `header` for the node table (757 of 758 blogs);
  a nodes-only `makeFromCSV(..., header=false, id=0)` replaces or silently merges into the graph
  (two agents saw each); time column named `col1`. (commands.py)
- Two-mode incidence matrices (Paul Revere) load as an adjacency list with "0"/"1" nodes: detect them,
  or refuse with a message, plus a reader (`makeFromIncidence` or `makeFromCSV(twoMode=true)`).
- Edge-list reader splits at Unicode line separators (`.splitlines()`): 3085 of 3086 words.
- `makeFromEdgeList` keeps reciprocal and duplicate lines as parallel edges while saying "as networkx's
  read_edgelist": say so and point to `simplify()`; add `simplify(combine="last")`.
- `sbmClusters(count=k)` skips its spectral start (NMI 0.55 on an easy planted graph, 2 of 4 seeds).
- `sbmClusters` description lengths for plain and degree-corrected fits aren't comparable (DC about
  twice plain; karate 399 vs graph-tool 222.9): fix the DL so it matches graph-tool's.
- `assortativity(categorical=field)` silently returns degree assortativity: reject non-bool.
- Fields starting with `_` can't be read as attributes; `addNode(name, newfield=...)` fails unless the
  field exists; `blockDensity(permutations=0)` errors.
- `;` doesn't silence `rewire()`; generators print "generated" in loops.
- `_suggest` pools node and edge field names in "did you mean"; `analyzeStates` docstring uses
  `pagerank(damping=0.9)`.

## Batch T: measures and matrices
- Directed eccentricity and radius (polblogs GSCC radius 5; GUESS has none).
- Adjacency matrix out (chosen node order) and a graph from an in-memory matrix; walk counts (A^k).
- Barrat weighted clustering; complement graph.
- Graph distances in one call: edge Jaccard, degree-distribution Jensen-Shannon, D-measure.
- Euler paths and circuits, `eulerize`.
- Duplication-divergence generator; log-binned degree distribution as densities.
- Partition overlap measure; jackknife errors for clustering and assortativity.
- An undirected conversion that keeps genuinely parallel edges (street networks).

## Batch U: link prediction and node features
- `predictLinks(method="pa")`; score a given list of pairs; precision@k and average precision;
  expose `evaluateLinks`' train/test split.
- Multi-column node features (Cora's 1433 words) and multinomial logistic regression on them
  (`nodeRegression(family="multinomial")`). Trees, forests and cross-validation: probably out of scope.

## Batch V: dynamics and sampling
- Random walks: a walk generator, cover time, stationary distribution, Metropolis-Hastings walk.
- Deterministic mean-field SIS/SIR/SEIR (well-mixed; `spread` on a complete graph is too slow at 1000).
- Voter model with one random listener per step; noisy voter; Ising/Glauber; Schelling segregation.
- Temporal: inter-event times and burstiness; activity-driven generator; degree-changing rewiring.
- Backbones: disparity filter by alpha with p-values; marginal likelihood filter.
- `sampleGraph`: edge count, induced edge sampling, labelled star, snowball waves, traceroute targets,
  fly-back probability, inclusion probabilities; no new tab per call.

## Batch W: block models beyond the flat fit (large)
- Nested SBM, MCMC posterior sampling and marginals, SBM-based link prediction; faster
  `sbmClusters(count=None)` (112 s on 1222 nodes, at most 12 groups tried).

## Batch X: reconstruction
- Pairwise Granger causality, transfer entropy, a time-series mutual information command, glasso with
  a fixed penalty, voter-model likelihood. netrd's other methods (MLE, free energy, TAP, mean field,
  CCM, OU, Marchenko-Pastur): pick a few.

## Batch Z: Neo4j (from "Graph Data Science with Neo4j", Packt, MIT; added 2026-12-28)
- `writeToNeo4j(fields, ...)`: write node fields back as properties (GDS's write mode), matching nodes
  by the Neo4j id kept at load (or a key property); batched; nothing else in the database changes.
- `makeFromCypher`: table results (`RETURN n.name AS name, n.score AS score`) add fields to the current
  graph by a key; `merge=true` adds to the loaded graph instead of replacing it; every label kept (not
  just the first); Neo4j 5's Query API (`/db/<db>/query/v2`, Aura) as well as the old `tx/commit`.
- The password never stays in history, autosave or saved sessions (as setApiKey), and a
  `neo4jLogin(url, user)` that asks once per session, so scripts don't carry it.
- Link prediction from embeddings: node vectors (`embed`) to pair features (Hadamard, cosine, L2) and a
  logistic regression, with a proper train/test edge split (`evaluateLinks(method="embedding")` /
  `predictLinks(method="embedding")`).
- Tests: a fake HTTP server in the tests (no Neo4j needed); a manual check against Neo4j 5 in Docker.

## Batch Y: cookbook recipes
- Recipes for what the course does that the cookbooks lack, chosen after S-X.

## Awkward calls (not scheduled)
`"0" in g.nodes` is False for an existing node; numeric IDs become strings; a `name` column lands in
`name_`; `toDirected()` then `toUndirected()` doubles weights; `undo()` in a script; make* and
`makeSample` replace the current tab (even a subgraph); `distances().at()` needs Node objects;
`entropies()` returns a non-iterable `Formatted`; `distance()` is screen distance; repeated
`makeFromTimeSeries` tabs; osmnx `length` loads as text; loading 1M arcs peaks at 3.4 GB, a 1M-node BA
plus samples at 7.3 GB.
