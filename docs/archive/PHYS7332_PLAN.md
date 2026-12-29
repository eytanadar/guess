# PHYS 7332 and the Rawlings et al. R book: what GUESS is missing

Checked 2026-12-29 against PHYS 7332 "Network Science Data & Models" (Fall 2025; no licence, so topics and
numbers only) and "Integrating Social Network Theory, Method, and Application with R" (Rawlings, Smith,
Moody, McFarland; CC BY-NC-ND, topics and numbers only). Neither folder is committed; no code, text or
data from either is copied.

Where GUESS has the command, it gives the reference numbers (networkx, igraph, statnet, relevent,
netdiffuseR, RSiena, ca) exactly or within Monte Carlo error: about 66 of 76 steps in the R book's
chapters 2-9 and every comparable step in PHYS 7332. The R book's data is on the authors' GitHub, so many
chapters were checked on stand-in data run through R and GUESS alike.

## Status 2026-12-29: done, archived
Built: BA-BE (7ce4866), BG (the timing pass and kernel ports: two-mode ERGM terms, SAOM maxDegree and
timeDummy, cugTest's directed transitivity; six recipes; the ERGM kernel now loads beside igraph instead of
after it), and Girvan-Newman on igraph. Skipped by decision: BF (scale), topic models. Left over: directed
block models (sbmClusters/sbmHierarchy/sbmScore); a run against EpiModel's netsim; triadPositions above
1000 nodes; cugTest's "man" model speed; tergm/simulateTERGM samplers in Python; b1nodematch alpha=/diff=,
gwb1nsp fixed=false.

## Decisions (2026-12-29)

1. Community commands' "modularity ... communities" line becomes a note: hidden by `;`, capped like other
   notes (batch BB).
2. Two-mode graphs follow statnet: rows (the incidence matrix's first index, the "actors") are mode 1, in
   the readers, `bipartite=`, twoModeStats and the b1/b2 ERGM terms (batch BC). Changes existing results.
3. Threshold spread on directed graphs follows netdiffuseR's direction, and thresholds may be counts as
   well as fractions (batch BE).
4. Text topic models (document-term matrices, LDA): not planned.
5. Scale (batch BF): skipped for now; massive networks wait for SCALE_PLAN.md.

## Batches

### BA: readers
- Space-separated tables with a header and `|` in cells load as nodes named after whole lines
  (gexf.py `_rows`); add `delimiter=` to makeFromCSV; "no column X; columns: X ..." message.
- makeFromMatrix misreads R's write.csv matrix (blank corner, numeric labels); with a numpy array names
  nodes n1.. instead of 0..; refuses a matrix with NA rows that makeFromCSV reads.
- NA cells in a matrix: note them, and mark all-NA rows `respondent=false` instead of "no tie".
  "NA" in a node CSV becomes missing, not a level.
- makeFromEdgeList on a comma-separated file loads 0 nodes without a warning.
- makeFromCSV of an asymmetric matrix: directed by default (now undirected with parallel edges).
- makeFromEdgeList / makeFromAdjList take an in-memory list or dict.
- makeFromEgoData fails on a dotted field name (age.years) that egoData accepted.
- makeFromSpells: first four columns by position when the names aren't onset/terminus/tail/head.
- makeFromWaves: `directed=`; its doc says tergm reads the waves, but tergm refuses: make it work.

### BB: small bugs and awkward calls
- slidingWindow / tieChange: "1y" and "1mo" are calendar years and months, not 365.24 / 30.44 days.
- removeEdge(edgeBetween(a, b)) and removeEdge("a", "c") crash with raw errors.
- statsOverTime(states=true) on a graph with ranges: say to run makeSnapshots() first.
- cugTest("reciprocity") on an empty graph reports 1.0; reciprocity() errors.
- transitivity(measure=) prints np.float64(...); colorize(palette={dict}) says "no palette called {...}".
- distances(weight=...).row(v) fails ("invalid field name 'shortest-path'").
- nodemix(levels2=) drops positions past the end without a word.
- roc(k=) larger than the item count: clamp, not error.
- predictLinks: scores rounded to 4 decimals (false ties); method="pa" with pairs= refused above 3000 nodes.
- rewire() in a loop keeps every copy (500 runs, 501 tabs).
- `'1' in g.nodes` is False for node "1"; `v.newfield = ...` needs Node.newfield first (already listed in
  NETS7052_PLAN).
- paths() on a directed graph defaults to direction="both".
- edgeBetweennessClusters(levels=true) leaves out the components-only split.
- tergm with waves as separate graphs returns -inf without a warning; nodematch then crashes (ergm.py _term).

### BC: ERGM and relatives
- ergm(target=): terms fixed at -inf from the observed statistics, not the targets; crashes on an empty
  graph (mcmc_mle), nonsense with one edge (`extreme` block in _estimate). Dyad-independent target fits:
  solve exactly. An empty graph can be made directed.
- edgecov: accept a matrix with row/column names and match them to nodes (now silently wrong if not in
  g.nodes order).
- New terms: mutual(by=), b1nodematch/b2nodematch(beta=), gwb1nsp/gwb2nsp. cugTest "size" model.
- cugTest("reciprocity") with dyadic.nonnull (now needs a lambda).

### BD: positions, roles and multivariate tools
- Directed closeness on igraph's scale (in/out, reachable nodes only); gilSchmidt / harmonic mode="in".
- Local node connectivity (node-disjoint paths between two nodes).
- Exact expected triad census and covariance under U|MAN; Wasserman-Faust tau for a weight vector.
- The directed 36-position triad census.
- imputeTies: leave non-respondent pairs empty; probabilistic reconstruction (keep each reverse tie with p).
- Correlation matrix of node fields.
- weight= on blockDensity and structural similarity; multi-relation Euclidean structural-equivalence
  distance; MDS of a given distance matrix.
- Clustering of a node-by-feature table: k-means, Ward linkage, Calinski-Harabasz and silhouette; CONCOR
  on a table.
- Correspondence analysis: eigenvalues, chi-square, more than 2 dimensions, contributions and cos2.
- Ego data: one wide file (onefile_to_egor-style), a homophily odds ratio against random pairing.

### BE: dynamics and diffusion
- meanFieldEpidemic: a starting value for E.
- A stochastic well-mixed compartment simulator (spread on makeComplete(1000) takes 25 s a run).
- sampleGraph walks: jump after k idle steps.
- Diffusion regression: count exposure, period fixed effects, covariates; adoptionCurve's risk set as
  netdiffuseR (898 vs 872 node-periods).
- relationalEvents(ordinal=false): the last event ends the observation, as relevent.
- SAOM: MaxDegree, estimated time dummies, the influence table.
- EpiModel-style: dissolution coefficients, network diagnostics, an epidemic on a simulated temporal network
  with an act rate.
- Block models on directed graphs (sbmClusters, sbmHierarchy, sbmScore).
- degreeDistribution: linear bins, bin midpoints.

### BF: scale (skipped for now, decision 5)
- predictLinks on 58k pairs: Jaccard 66 s / 4.6 GB. embed(dims=32): 210 s / 3.7 GB.
  evaluateLinks(method="embedding"): 610 s / 9.7 GB with no warning.
- sbmClusters without degree correction: 167 s on 793 nodes.
- Generators in a loop: 20x slower than networkx.
- tergm with mutual: 196 s on 18 nodes; simulateTERGM at 750 nodes: 225 s for 300 steps.
- Large CSV loads (72 s / 3.3 GB for DB1B): see SCALE_PLAN.md (bulk columns for new elements).

### BG: after BA-BE are merged
- Optimization: time the commands the batches added or changed (on the course-sized graphs the checks
  used) and list the hot loops that would gain from the C/WebAssembly kernel (docs/archive/WASM_PLAN.md:
  py/guess kernels with a numpy fallback). Port the ones that are slow in the browser and simple to
  port; list the rest with timings.
- Cookbooks: recipes for what the batches added where a reader would look for it (statistics, sna,
  epidemiology, social), following styleguides/style-guide-newman.md and critique.md, checked with
  check_recipes; update recipes whose text the decisions changed.

### Not planned
Text topic models (decision 4). GCN and other neural graph models, random forests and cross-validation, pickle and shapefile readers,
colour-blind simulation (as in NETS7052_PLAN).

## Errors in the course notebooks (for the authors)
- PHYS 7332 class 22 cell 113: fly_back never moves the walker.
- Class 22 cell 90: 17342 counts raw lines with reciprocal and duplicate links (15143 on the simple graph).
- Class 21 cells 85 and 97: max and min spanning tree labels swapped; radar labels misaligned.
- Class 14 cell 13: the shuffle has no effect, because the update is synchronous.
