# Plan: what the CNET 5052 course showed

Checked 2026-12-28 against "Advanced Tools for Complex Network Analysis" (Spring 2026; same authors as
NETS 7052, see docs/NETS7052_PLAN.md; untracked copy in cnet5052_sp26/, MIT licence, so its code may be
read). Three agents ran classes 01-12; reports in the session scratchpad (`cnet5052/{a,b,c}/report.md`).

Where GUESS has the command, the numbers match (exactly, or within Monte Carlo error): graph distances,
backbones (all five on the BTS network, the marginal likelihood filter), link-prediction AUCs, Louvain
and its nulls, the karate SBM description length (222.8901, as graph-tool), reconstruction by
correlation, glasso, mutual information, Granger and BH thresholding, Schelling and voter runs, every
spectrum, Fiedler vector, heat kernel and epidemic threshold, triangles, graphlets, ESU counts, and the
balance and frustration indices. Not checked: graph-tool runs (stored outputs only), osmnx downloads,
the sklearn steps.

**Fixed already** (uncommitted, with tests in py/tests/test_cnet5052_fixes.py): `g.nodes["name"]`
copied every node per call (now shared until the graph changes: 126 µs to 0.8 µs at 20k nodes);
`shortestPath(weight=)` took the last of parallel edges, not the shortest; space-separated tables with
"quoted cells" (OpenFlights) split inside the quotes; a `src,dst,weight` header read as an adjacency
list; `makeFromFile` on a binary file (a shapefile) loaded junk and on a folder gave a traceback;
`spectrum(weight=sign)` used signed degrees (now the signed Laplacian, 0 on a balanced network).

## Decisions
1. **Community commands and `weight`: decided 2026-12-29, consistent with NETS 7052 decision 1.**
   Unweighted unless `weight=` names a field; the note says which weight was used.
2. **`mixingMatrix` diagonal: decided 2026-12-29, networkx's way.** A within-group edge counts twice
   (e_rs sums to 2m), as attribute_mixing_matrix does; docstring to match.
3. **Sketches: decided 2026-12-29.** HyperANF only (batch AG).
4. **Course names: decided 2026-12-29, only where common outside the course.** "paw" is the standard
   name (ISGCI, graph theory texts): accept it beside "tailed triangle". "Diamond" is already standard;
   "kite" is not (it often means a diamond with a tail): no alias. Balance: the share of balanced
   triangles is the common form (Estrada, Aref and Wilson); add it to `balanceScore` beside the
   2·share-1 scale. The course's 1-2L/m frustration scale is its own: no change.

## Status 2026-12-29: done, archived
All batches built: AE and the genealogy loader in 2c83498; AA and decision 1 (community commands unweighted unless weight=) in 12f678e; `sbmClusters()` now chooses the count; printed result lines after `;` became notes (docs/archive/PHYS7332_PLAN.md decision 1). Earlier:
Built: AB, AC (rewire null as one chain), AD (replicates keep every edge: plain draws distinct pairs,
degree-corrected swaps within each pair of groups), AF (fields grid_row/grid_col), AG, AH; recipes in
sna (balance vs chance, spectrum's group count), statistics (block model check), economics (games).
Open from the recipe pass: `sbmClusters()` with no argument fits 2 groups (only `sbmClusters(None)`
chooses), a trap; printed lines from commands still show after `;`.

## Batch AA: small fixes and awkward calls
- `cugTest` result iterable (as a table); `giantComponent(edges=true)` or a `keepGiant()`; a hop count
  for `shortestPath` results (`len(path)-1` is twice the distance); `nodeRegression(permutations=0)`.
- `triadCensus(null="gnp")` (density-matched; `"man"` fixes the edge count, half the spread).
- `rewire()` in a loop chains from the last rewired tab: say so, or rewire from the original.
- gen() generators: a clear message for `layout=false`; `a(); b();` on one line silences only `b`.
- "column has no variation" names the column (`makeFromPartialCorrelations`).
- `bbnam`: count data (k reports of N rounds) without fake observers; warn when chains disagree
  (flat priors average mirror-image modes).
- Speed and memory: the 787k-row BTS file loads in 73 s (pandas 5 s); 1M edges take 1.78 GB.

## Batch AB: spectral
- `spectrum(k=)`: the k smallest/largest only, sparse (dense full takes 13 s at 4k nodes); check
  what Pyodide offers (scipy.sparse.linalg) before writing a Lanczos.
- `matrix="randomwalk"`, `"lazy"`; the Laplacian as a matrix object (`adjacencyMatrix` has one).
- `spectralClusters(k)` (k-way, eigenvectors plus k-means); Bethe Hessian clusters; the
  non-backtracking matrix itself.
- `conductance(set)`, inverse participation ratio, the lazy-walk mixing curve.

## Batch AC: signed networks
- Nulls for the balance index (shuffle signs; rewire within each sign).
- Signed Katz (`katzCentrality(weight=)`), signed clustering coefficient, status consistency.
- Sign prediction (features from signed triads, logistic fit, as Leskovec et al. 2010).
- Correlation clustering with unknown k; SPONGE.

## Batch AD: block models
- `makeBlockModel(edges=E)`: the microcanonical generator (fixed block edge counts, simple graph).
- The block edge-count matrix e_rs for a partition.
- `sbmScore(partition)`: description length and log-likelihood of a given partition.
- Replicate graphs from a fitted degree-corrected SBM (posterior predictive checks).
- Directed modularity (Leicht-Newman) for `modularity` and the clusterers that take it.
- Later, if asked: weighted, overlapping, layered SBMs.

## Batch AE: reconstruction and dynamics
- Lagged correlation and conditional Granger in `makeFromTimeSeries`; fast L1 neighbourhood selection
  (graphicalVAR takes 148 s at 20 variables).
- `bins=` for mutual information on continuous data.
- Spread: noisy diffusion, per-node thresholds; a simulation's history as a time-series table (to feed
  `makeFromTimeSeries`); the ThredgeCorr generator.

## Batch AF: games and agent-based models
- `makeLattice(neighbors=8)` (Moore) and grid coordinates as fields.
- Evolutionary games on networks: prisoner's dilemma and similar 2×2 games with imitation updates.
- Pure Nash equilibria of graphical games (best-response search).

## Batch AG: HyperANF (decided 2026-12-29)
- `approx=true` on `averagePathLength` and `effectiveDiameter` (and its hop plot): HyperANF (Boldi, Rosa
  and Vigna 2011), one HyperLogLog counter per node, merged along edges once per distance step, so
  memory is n x 2^b registers and each step is one pass over the edges. Gives the distance
  distribution, average path length and effective diameter of graphs too big for exact all-pairs.
- Check against exact values on graphs where both run (relative error ~1.04/sqrt(2^b)), and time it at
  1M nodes. Bloom, count-min and plain HyperLogLog not planned (the course's code runs in the console);
  MinHash for Jaccard on big graphs maybe later.

## Batch AH: more graph distances
- NetSimile, portrait divergence, Hamming-Ipsen-Mikhailov, DeltaCon in `graphDistance`
  (netrd is MIT: its code may be read).

## Not planned
Shapefiles and spatial joins, trees and forests, train/test helpers, the osmnx download steps.

## Errors in the notebooks (to pass on to the authors, not GUESS)
- Class 02 [100]: `nx.maximum_spanning_tree(G, 'kruskal')` passes 'kruskal' as the weight attribute.
- Class 03 [38]: the reference posterior formula gives 17 or 13 edges at 0.3 and 0.7 instead of 16.
- Class 04 [104]: the microcanonical generator samples with replacement and includes self-pairs.
- Class 05: assortativity's ± is the square root of graph-tool's error (0.067; it is 0.0045).
- Class 10 cell 73: segregation is computed from the initial graph at every step (flat curves).
