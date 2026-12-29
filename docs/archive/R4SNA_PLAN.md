# Plan: what "R for Social Network Analysis" (R4SNA) showed

**Status: done.** Batches L-R built and committed 2026-12-28 (d9671f8).

Checked 2026-12-28 against R4SNA (schochastics/R4SNA, Quarto chapters; no license, so read for topics
and numbers only: nothing from it goes into the repo). Four agents ran each chapter's R code and the
same steps in GUESS; reports in the session scratchpad (`r4sna/<part>/report.md`).

Most numbers match R exactly: descriptives, censuses, centralities (incl. flow/information, netrankr's
dominance and rank intervals), community detection, two-mode projections, CUG tests, dyad-independent
ERGMs, relational event models (Model 1 exact; Model 2 equals relevent with `fit.method="MLE"`). MCMC
ERGMs and SAOMs agree within Monte Carlo error (GUESS fits the co-evolution SAOM in 3.5-6 min, RSiena
11-17).

## Batch L: bugs

1. `makeBarabasiAlbertRandom(10, 2)` fails with a raw TypeError (the `gen()` wrapper in algorithms.py).
2. `combineGraphs(other, "union")` gives edges only in `other` the first graph's field default (netops.py).
3. `makeFromGraphML` with repeated names silently switches every node to its GraphML id and moves the
   names to `name_` (formats.py): say so, or keep names and make only the repeats unique.
4. `mixingMatrix` with a bad field says "assortativity needs a field" (structure.py).
5. `project(backbone="sdsm")` is slow: 41 s and 908 s on the senator data; the Poisson-binomial tail
   is a Python loop per pair (twomode.py `poibin_sf`): vectorise or move to the kernel.
6. `signedClusters` with the default restarts stops at error 15 where the optimum is 11.5 (found with
   restarts=200): better search (annealing / more restarts by default).
7. `centralization(eigenvector)` matches neither igraph nor sna; degree centralization's convention
   differs from igraph's default. Add `normalize=` conventions (igraph / sna / loops) and document them.

## Batch M: colour names as a mode (decided with the user)

No automatic R colour names. `colorNames("r")` / `colorNames("default")` loads or drops R's 657
`colors()` names (X11 names, from `col2rgb(colors())` output): quoted names parse; bare names are bound
only where they don't shadow a field/command/variable. A Settings toggle (Console) remembers the mode and
runs the command at start-up; saved sessions record the mode; exports write resolved colours. Room for
other sets later (`colorNames({...})`).

## Batch N: SAOM and relational events

1. Changing covariates in `saom` (RSiena `varCovar`): per-wave values, as behaviours already have
   (`wave_values`). The book's Model 2 smoking effects need it.
2. Print the covariate means the fit centres on.
3. `s = saom(...)` prints nothing: a one-line summary on assignment.
4. `relationalEvents`: per-event predicted-match flags; document (or count as a match) ties for the
   likeliest pair; optional posterior-mode fit (relevent's default).

## Batch O: tests and models

1. Directed G(n,p) (`makeErdosRenyiRandom(directed=true)`).
2. `cugTest`: G(n,p) and U|MAN null models; counts as measures (an ergm term string: mutual, triad
   types, nodematch); return the null draws / a chart with the observed value marked.
3. `ergmDiagnostics`: Geweke (per statistic and joint), cross-correlations, autocorrelation at several
   lags, the sample-mean test.
4. `plotHistogram(..., mark=value)` for an observed-value line.
5. Poisson and ordinal (proportional-odds) regression next to `nodeRegression`, factors as dummies
   automatically, predictions from a fit.

## Batch P: descriptive extras

1. Core-periphery: netUtils' model (rk1_dc, rk1_ec, GA search) next to `corePeriphery`.
2. Census by node attribute (dyad and triad census by attribute).
3. netrankr's exact rank probabilities.
4. Blockmodel group-size limits (`mingr`/`maxgr`).
5. Two-mode clustering (Opsahl's global and local).
6. Signed networks: balance scores (walk, frustration, triangles), signed eigenvector centrality, PN
   index, signed degree, the generalized signed blockmodel, a signed random graph.
7. Ego: egoData to per-ego graphs and measures; Shannon diversity of alters.
8. netropy (entropy-based analysis of multivariate network data): dyad/triad variables, entropies,
   redundancy, association graph, prediction power, divergence tests.
9. SVD/PCA of a numeric node table.

## Batch Q: graphs, generators, drawing

1. Graph joins: disjoint union; a join keeping both graphs' edges as tagged parallel edges; combining
   many graphs at once (summing weights).
2. Generators: islands model, directed preferential attachment.
3. Drawing: edge-path bundling; `focusLayout(rings=true)`; a one-command multilevel layout.
4. `field.bin(right=true, labels=[...])`.
5. Readers: LGL, DIMACS, graphdb.
6. Writing a figure from a headless script (exportSVG/PNG without the browser).

## Awkward calls worth a look

A field named `type` must be `Node.type`; node names become globals and overwrite variables (dbces11's
"D"); `distances(node)` prints the field name, not the distances; `colorize` on a 0/1 field gives a
gradient; GraphML `sex.F` arrives as `sex_F`; no `stressLayout` alias for `sgdLayout`; `resize` picks a
log/sqrt scale on its own; edge filters on endpoint fields need a loop; no explicit edge z-order.

## Batch R: cookbook recipes (approved 2026-12-28)

After L-Q merge, before the full check: recipes in existing books, repo data only, our own words
(styleguides/style-guide-newman.md + critique.md). SNA: signed networks (balance, signed blockmodel),
ego-network surveys (makeFromEgoData, diversity), entropy analysis (netropy) on the law-firm data, a
changing covariate in the SAOM recipes, netUtils core-periphery models, SDSM in the two-mode recipes.
Statistics: CUG tests with the new null models and marked histograms, MCMC diagnostics, Poisson and
ordinal regression. Core: joining graphs; R colour names for R users.
