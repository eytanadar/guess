# SAND parity plan

What came out of checking GUESS against Kolaczyk & Csárdi, *Statistical Analysis of Network Data
with R* (2nd ed.), 2026-12-28: four agents ran each chapter's computing chunks in R and in GUESS.
Most of chapters 2-4 and 11 match R exactly. Chapters 5-9 match where GUESS has the command, but
several steps need numpy by hand. Chapter 10 has no GUESS commands. Reports, with every number and
script: scratchpad `sand/ch2-4`, `ch5-6`, `ch7-8`, `ch9-11` (session of 2026-12-28; the R numbers
are reproducible from `sand/sand/inst/code/chapterN.R`).

Rules for all batches:
- Licensing: sand, igraph, ergm, sna, huge, ngspatial, eigenmodel, blockmodels, kernlab,
  networkTomography and fdrtool are GPL. Implement from the papers named below and the packages' help
  pages only; compare numbers only; never read their source.
- The book's data (`sand/`) is GPL and stays out of the repo. Tests use the repo's own samples
  (karate, lesmis, sample.gdf, ...) or generated data, with reference numbers computed in R.
- Each batch gets targeted tests only; one full check at the end, then commit, re-run the four
  comparison scripts, and rebuild the desktop apps.
- B, C, D, E (without E2 and E4's cross-validation) and F ran in parallel, each in its own git
  worktree, merged by hand into main.

## Status

- A done 2026-12-28 (not committed yet): Poisson fits linear in the values are a Poisson regression by
  IRLS (R's glm numbers, 0.01 s on counts that took 4 GB), with fitted values, deviance residuals,
  deviance and glm AIC; the tabulated exact fit checks its size first. MCMC defaults are statnet's
  (interval 1024, burn-in 16384) and the last MCMLE iteration samples 4x (MCMLE.last.boost): Lazega fit
  spread across seeds about 10x smaller, SEs as R's, gof no longer flags the model's terms. gof distances
  count undirected pairs once. `anova(fit, ...)`. nodeRegression keeps full precision. Tests:
  test_ergm_valued (glm), test_ergm_estimation (defaults, distances, anova).
- G done 2026-12-28 (not committed): cookbook `cookbooks/statistics` ("GUESS for Statistical Network
  Analysis", 26 recipes in the book's chapter order on the repo's own data, R equivalents named; all
  blocks run), registered in build.py, the manual's menu list, landing and comparison menus and both
  READMEs; comparison page tasks `block-model` (sbmClusters/ICL vs R's blockmodels) and `experiment`
  (exposure mappings). The manual's HTML picks up the new menu entry on its next build.
- B done 2026-12-28 (merged, not committed): R write.csv edge lists and node tables, igraph objects in
  .rda, makeFromRData(directed=), GraphML name as node name, spaces and NA from igraph files.
  Tests: test_rdata, test_csv_columns.

## Batch A: ERGM correctness (blocks chapter 9; makes chapter 6 trustworthy)

1. Valued ERGM, Poisson reference: `_exact_valued` tabulates every count up to 4·max+30 and checks
   its size only afterwards (4.4 GB on calldata). Check the size first; fit dyad-independent
   Poisson and Bernoulli models by IRLS, with no tabulation.
2. Poisson/GLM dyadic regression results as R's `glm` gives them: deviance, AIC, fitted values and
   residuals on the fit (the gravity model, 9.x).
3. The ERGM sampler mixes poorly: lag-1 autocorrelation 0.98 (R 0.78); draws start far from
   equilibrium. `ergmGOF` flags a converged model's own terms (edges simulated 67-128, R 112-116).
   Add burn-in and thinning as R does (`burnin=`, `interval=`), and better defaults.
4. Fit noise at the defaults is about 10x R's and standard errors are about 14% too large (probably
   the same cause as 3). Re-check after 3; raise the default `samples` if needed.
5. `ergmGOF` distance rows count each pair twice.
6. An anova (deviance table) for ERGM fits: null and residual deviance, chi-square test, e.g. in
   `compareModels`.
7. `nodeRegression(logistic=True)` rounds coefficients to 4 decimals.

## Batch B: getting data in

1. `makeFromCSV` reads a two-column `"V1","V2"` header (R's `write.csv`) as an adjacency list: 103
   nodes / 412 edges instead of 36 / 115, with no warning. Read it as an edge table, or warn.
2. `makeFromRData` rejects igraph objects (every sand dataset is one). Read them.
3. GraphML: the `name` attribute should become the node name (now the field `name_`, nodes n0, n1...).
4. Leading spaces in text values are stripped (fblog's " PS" becomes "PS"); igraph writes missing
   values as "NA", which becomes a category. Keep the spaces; read "NA" as missing.
5. `makeFromRData` reads an asymmetric 0/1 matrix as directed: add `directed=`.

## Batch C: measures and generators (chapters 2-5)

1. Edge betweenness with weights (4.11: the top-3 edges are different from the book's).
2. Weighted Laplacian with eigenvectors (`spectrum(weight=, vectors=True)`) and spectral
   partitioning by the Fiedler vector (4.38-41; now numpy).
3. Vertex and edge connectivity (4.28; now networkx).
4. `isConnected(mode="strong")`.
5. `averagePathLength` / `diameter`: `directed=` and `weights=` options; respect `showTime` (now
   they measure the whole graph unless run inside `with shownOnly():`, so every slice is the same).
6. Directed (Fagiolo) clustering (5.31; now numpy).
7. Hop distances from a node or between all pairs, like R's `distances(g, v=, to=)`.
8. Generators: complete graph, star, d-dimensional lattice; a configuration model that guarantees a
   simple or connected graph.
9. The degree distribution as numbers (not only `plotFrequency`); an isomorphism test; a
   neighbour average of a node field.
10. Conventions to settle and document (or add an option):
    - hub / authority drop self-loops (R keeps them) and sum to 1 (R: max 1);
    - `rewire` keeps edge weights, which `fastGreedyClusters` then uses (karate null: 5.32 vs 5.00);
    - small-world `p` rewires about half as many edges as igraph's;
    - `makeBarabasiAlbertRandom` is slightly off igraph's (mean distance and diameter ~3.5 SE
      high; a different starting graph).

## Batch D: statistics toolkit (chapters 6-8)

1. ROC / AUC for any score against labels (6.31, 7.3; now numpy). Make `evaluateLinks`' AUC exact
   (by ranking): it now changes with what else is asked for (0.9372 vs 0.9383, a shared random stream).
2. Multiple-testing correction (`p.adjust`: BH and others; BH exists inside `enrichment`).
3. Local FDR estimation (fdrtool's job; Efron 2004, Strimmer 2008).
4. Correlation networks with tests: Fisher transform, p-values, first-order partial correlations,
   FDR or BH threshold (7.8-7.18; now numpy).
5. Sparse partial-correlation networks with more variables than samples: graphical lasso and
   Meinshausen-Bühlmann, chosen by StARS or RIC (huge's job, 7.22-7.26; now refused: "40 rows too
   few for 153 variables"). Friedman, Hastie & Tibshirani 2008; Meinshausen & Bühlmann 2006;
   Liu, Roeder & Wasserman 2010.
6. Ranking with ties (R's `rank`); a cross-tab of the fields at an edge's two ends (`table(S1, S2)`).

## Batch E: models (chapters 6-9)

1. Autologistic model, fit and simulation, centred or not, with covariates (8.19-8.27; Besag 1975,
   Caragea & Kaiser 2009). The numpy pseudolikelihood fit already matches R exactly.
2. Kernel node classification: an SVM on a graph kernel, and the kernels themselves (Laplacian
   pseudo-inverse, diffusion) (8.34-8.42; Platt's SMO; no sklearn in the app).
3. Block models: membership probabilities, the block probability matrix, ICL; a better search
   (R's partition fits better: log-likelihood -2949 vs -2985; `restarts=50` doesn't help);
   `makeBlockModel` should allow an empty block. (Daudin, Picard & Robin 2008.)
4. Latent eigenmodel (bilinear latent factors, Hoff 2007) and missing dyads in latent models, for
   the cross-validated AUC of 6.31-6.34.
5. Traffic-matrix estimation (tomogravity; Zhang, Roughan, Duffield & Greenberg 2003), 9.x.

## Batch F: networked experiments (chapter 10) and time

1. Exposure mappings, exposure probabilities by Monte Carlo over the design, and Horvitz-Thompson /
   Hájek estimators of direct and indirect effects (Aronow & Samii 2017).
2. `makeSnapshots(start=, end=)` on a time field (bins now start at the first event).
3. `isActive(edge, onset, terminus)`.
4. Epidemics: a continuous-time option for `spread`, and median infected-over-time curves across runs.

## Batch G: docs

- A cookbook (or chapters in the statistics/SNA ones) following the book's analyses with the repo's
  own data, in our own words (styleguides/style-guide-newman.md + critique.md).
- Manual: the two-window autosave note, and each batch's new commands.
- Then re-run the four comparison scripts against R and update the comparison page if it gains rows.

## Decisions (2026-12-28)

- C, D, E, E2, E4 (latentSpace folds=), F and the manual (G) merged; chapters 2-4 rechecked: all match R.
- `edgeBetweenness(directed=, weight=)` reads weight as a length (R's numbers); the field wbetweenness
  keeps weight as strength.
- localFDR keeps fdrtool's documented "pct0" cutoff (its default "fndr" rule isn't documented).
- RIC stays an approximation of huge's (Lysen's thesis gives the idea, not huge's way of combining
  rotations); not pursued further.
- The eigenmodel fit stays as written (a GPL function body was printed once after it was written; the
  user decided no rewrite is needed).
- Kernel: mb lasso path and autologistic draws compiled (stats_kernel.c); sbmClusters' search being moved,
  accepting equally good partitions that may differ from before.

## Closed (2026-12-28)

All batches A-G built and committed (591973e, e9b1b63, dc68b18), with the cookbook `cookbooks/statistics`. Accepted gaps: RIC is approximate, eigenmodel CV AUC about 0.78 vs 0.819, karate ICL at Q=3, ERGM GOF spread, the separable 8.24 autologistic fit, the BA start graph.
