# Running statnet's workshops in GUESS

Goal: every workshop at https://statnet.org/workshops/ can be taught in
GUESS. This file tracks what stops that, from a step-by-step audit of each
workshop's R code (2026-12-24). The plan for building statnet's methods is
[STATNET_PLAN.md](archive/STATNET_PLAN.md); gaps below name the plan step that
covers them, or "new". Update the status column as pieces land.

## Where each workshop stands

Re-audit 2026-12-25: every PARTIAL or GAP step and about one OK step in seven
was run in GUESS on repo data (`cookbooks/data`), with numbers checked against
R's statnet where it matters. Counts are the appendix rows: OK / PARTIAL / GAP
(BLOCKER), COSMETIC rows left out; "before" is the file as it stood that
morning. Later on 2026-12-25 the steps that had waited for data were rerun
on the workshops' own datasets (`loadStatnetData`), against R on the same
data; those rows say "rerun on real data 2026-12-25".

| workshop | steps | before (OK/P/G) | after (OK/P/G) | end to end? | what is left |
|---|---|---|---|---|---|
| Intro to SNA tools | 31 | 28 / 0 / 1 | 28 / 0 / 1 | yes (step 14 since 2026-12-25: `makeFromRData`) | none |
| statnetWeb | n/a | | | yes: the ERGM Workbench app (Help → Example apps; plan step 9, built 2026-12-25) | null-model tests (`cugTest`), `tergm` on saved states |
| Intro to ERGMs | 22 | 13 / 2 / 5 | 19 / 2 / 0 | yes, on the real data (`loadStatnetData`, rerun 2026-12-25; step 22 now PARTIAL) | speed on large networks (faux.magnolia.high's gwesp fit 232 s; R 7 s); triad proposal, density guard and `maxit=` fixed 2026-12-25 |
| Advanced ERGMs | 27 | 19 / 3 / 5 | 24 / 2 / 1 | no: step 27 (rerun on the real data 2026-12-25) | cohab (over 3000 nodes, SAN, `strat`); `levels=` inside `N()` fixed 2026-12-25 |
| ERGMs from egocentric data | 17 | 13 / 4 / 0 | 16 / 1 / 0 | yes, on the real data (rerun 2026-12-25) | a Bernoulli-graph overlay on the degree plot (`ergmEgo` s.e. fixed 2026-12-25) |
| Valued ERGMs | 27 | 4 / 7 / 14 | 18 / 4 / 3 | the ergm.count half and (since 2026-12-25, `ergmm`) the latentnet half, yes; ergm.rank too (2026-12-25); zach rerun on the real data 2026-12-25 | speed of larger valued fits |
| Temporal exploration (ndtv, tsna) | 45 | 27 / 11 / 5 | 31 / 9 / 3 | no (cls33 and windsurfers rerun on the real data 2026-12-25: step 22 now OK, step 24 now PARTIAL) | two datasets (short.stergm.sim, msm.sim); proximity timeline (spell-table and wave loaders done 2026-12-25); diffusion over time-varying contacts; `pShiftCount` group events fixed 2026-12-25 (cls33 as tsna) |
| Intro to TERGMs | 34 | 25 / 5 / 4 | 29 / 4 / 1 | yes (moodyContactSim via `loadStatnetData`; step 6 rerun on the real data 2026-12-25, equal to tsna) | a statistics overlay in animations, a proximity timeline, FRS trees by hand |
| ERGM generating processes (ergmgp) | 28 | 15 / 12 / 0 | 25 / 2 / 0 | yes, but the Desert High half only with a smaller model (rerun on the real data 2026-12-25) | no SA fitting: the Desert High ERGM doesn't converge from R's `init` in 20 iterations; `simulateEGP` with -inf coefficients fixed 2026-12-25 |
| Relational events (relevent) | 22 | 18 / 3 / 1 | 19 / 2 / 1 | yes but step 22 | time-varying covariates; event lists to graphs by hand |
| In-silico REM experiments | 15 | 10 / 3 / 2 | 13 / 1 / 1 | yes but step 15 | time-varying covariates |
| Custom terms (ergm.userterms) | 1 | 1 / 0 / 0 | 1 / 0 / 0 | yes (`registerTerm`, in Python) | none |

### Remaining gaps, ranked by workshop steps blocked (re-audit 2026-12-25)

Steps = appendix rows still PARTIAL or GAP because of the gap (B = blocks a
core step). Numbers refer to the table below.

1. **Datasets (gap 1):** done 2026-12-25 for everything statnet keeps in its
   repositories: `loadStatnetData("faux.magnolia.high")` fetches it from GitHub
   on request, keeps it, and reads it (faux.*, Goeyvaerts, cohab's tables,
   moodyContactSim, cls33_10_16_96, windsurfers, ...). Left: short.stergm.sim
   and msm.sim, which R builds at install time rather than keeping in `data/`
   (make them with `simulateTERGM(..., ranges=true)`); cohab's
   `cohab_TargetStats` (a plain vector) doesn't load.
2. **Box-plot and density charts (gap 27, new), 7 steps:** done 2026-12-25
   (`plotBox`, `plotDensity`).
3. **Dynamic import and time-varying attributes (gap 8's remainder), 6 steps:**
   done 2026-12-25: `makeFromSpells` (spell tables, `spellTable(filename=)`
   writes them) and `makeFromWaves` (a list of waves). TEAs and their per-slice aggregation: done 2026-12-25 (`addTimed`,
   `makeSnapshots(rule="earliest"/"latest")`; networkDynamic files via `makeFromRData`).
4. **Valued ERGM leftovers (gap 4's remainder), 6 steps (1 B):** done
   2026-12-25 (`simulateERGM(formula, coef=, response=, reference=,
   monitor=)`, `B(terms, atleast(k))`, ergm.rank); left: speed of larger
   valued fits.
5. **latentSpace extensions (gap 19):** done 2026-12-25 (`ergmm`).
6. **Animation overlays (gap 13's remainder), 4 steps:** a proximity
   timeline, a live statistics overlay (`show.stats`); FRS trees are drawn
   by hand (2 more steps).
7. **Time-varying REM covariates (gap 3's remainder), 2 steps (2 B).**
8. **Diffusion over time-varying contacts (gap 28, new), 2 steps.**
9. **Bipartite constraint in `simulateEGP` (gap 9's remainder), 2 steps:** done 2026-12-25 (`bipartite=`).
10. **`tieChange` on range snapshots (gap 29, bug):** fixed 2026-12-25.
11. One step each: `Prod` and a `Sum` weight matrix (gap 10, done 2026-12-25), more than 3000
    nodes with SAN (gap 22, B), a density
    guard (gap 21), a Bernoulli-graph degree overlay (ego).

## Gaps, ranked

Counts are workshop steps blocked or hampered (approximate, from the
audits below); B marks gaps that block a core part of a workshop.

| # | gap | steps | plan | status |
|---|---|---|---|---|
| 1 | **Workshop datasets** as small derived files with citations: full Florentine (16 families, marriage + business, wealth, priorates), Sampson's monks (3 waves), faux.mesa/magnolia/dixon/desert.high (synthetic; check terms), Coleman, newcomb, emon, karate's faction.id/role, the WTC police calls and classroom data (check sources) | ~30 (B) | new | mostly done 2026-12-24: `florentine-business.gdf` (16 families with Pucci, `wealth`; priorates left out, see cookbooks/data/README.md), `coleman.gdf`, `newcomb.gdf`, `emon.gdf`, `wtc-police-calls.gdf`, `mcfarland-classroom.gdf`, and our own `highschool-SIMULATED.gdf` (`make_school.py`) in place of faux.mesa.high; tests in `py/tests/test_workshop_data.py`. Left: faux.magnolia/dixon/desert.high look-alikes, Goeyvaerts, cohab, `makeSample()` entries; and for the temporal workshops short.stergm.sim, moodyContactSim, McFarland cls33 spells, windsurfers, msm.sim. Re-audit 2026-12-25: `florentine.gdf` plus `addNode("Pucci", wealth=3)` is R's flomarriage (edges -1.609); `karate.gdf` has `factionid` and `role`. Done 2026-12-25 (user approved fetching on request): `loadStatnetData(name)` downloads statnet's own files from GitHub (pinned commit, sha256 checked), keeps them outside the repo (browser: upload/ in IndexedDB; elsewhere `~/.guess/statnet`), and reads them with `makeFromRData` (lists of networks side by side with the field `network`); checked against R: faux.mesa.high 205/203, faux.desert.high 107/439, faux.dixon.high 248/1197, faux.magnolia.high 1461/974, windsurfers 95 nodes, Goeyvaerts 318 networks. Left: short.stergm.sim, msm.sim (not in statnet's `data/`) |
| 2 | **Formula statistics without fitting** (`summary(net ~ terms)`): `ergmStats(formula)` for the graph or each saved state | ~30 | new | done 2026-12-24 (`ergmStats(formula, states=, response=, bipartite=)`; MODEL_DSL_PLAN step 3) |
| 3 | **REM simulation**: from a fit or given coefficients, new covariates, continuing an observed sequence | ~20 (B) | 4b | done 2026-12-24: `simulateEvents(fit or terms, coef=, prefix=, until=)`, covariates from node fields; left: time-varying covariates |
| 4 | **Valued ERGMs** (ergm.count): edge-field response, reference measures, valued terms, simulation, GOF | ~12 (B) | 3 | done for counts (2026-12-24): `ergm(..., response=, reference=)`; left: `B()` with a threshold `form=`, ranks (ergm.rank); re-audit 2026-12-25: also simulating a valued model at chosen coefficients and `monitor=`; speed fixed 2026-12-25 (that karate model now 13 s); done 2026-12-25: `simulateERGM(formula, coef=, response=, reference=, monitor=)` (means match ergm.count's simulate), `B(terms, atleast(2))` and `B(terms, "sum")` (statistics match) |
| 5 | **REM terms**: participation shifts, recency, NTDegRec, sender/receiver covariates, fixed coefficients; `pShiftCount` | ~15 (B) | 4b | done 2026-12-24: rem.dyad's terms by name (all but OSPSnd and the group P-shifts), `fixed=`, `pShiftCount` |
| 6 | **Multi-step TERGM simulation** with tracked statistics, saved as states or time ranges; simulation from a formula and coefficients; several networks at once with a statistics table | ~13 (B) | 4 | done 2026-12-24: `simulateTERGM(fit or formula, steps=, coef=, monitor=, ranges=)` saves states and/or time ranges (spells) and returns the statistics per step; `simulateERGM(fit, count=)`; left: EpiModel's dissolution approximation |
| 7 | **REM timed likelihood and diagnostics**: exact timing, BIC/AICc, covariance, residuals, ranks, prediction rates | ~11 (B) | 4b | done 2026-12-24: `ordinal=False` with `end=`; AICc, BIC, `cov`, `residuals`, `ranks`, `predicted`, `match` |
| 8 | **Time ranges as spells**: durations, `makeSnapshots` from ranges (interval, window, rule), temporal paths and reachability over ranges, forward reachable sets, time-varying attributes, spell import (wave lists, spell tables) | ~30 | new (DYNAMIC_PLAN) | done 2026-12-24 (DYNAMIC_PLAN item 16): ranges read as spells [onset, terminus); `spellTable`, `spellDurations(of=edges/spells/dyads/ties/nodes, counts=, start=, end=)`; `makeSnapshots(step=, window=, rule=any/all, start=, end=)` from ranges; `temporalReach/temporalPath/temporalCentrality` over spells with `stepTime=` and `backward=`; matches tsna/networkDynamic on three networks. Time-varying attributes done 2026-12-25 (`addTimed`, `getTimed`, `makeSnapshots(rule=earliest/latest)`). Spell import done 2026-12-25: `makeFromSpells(edges, nodes)` (networkDynamic's spell tables; extra columns as time-varying values), `spellTable(filename=)` writes one, `makeFromWaves([states or files])` (Sampson's three waves give networkDynamic's 93 spells); R networkDynamic files load with `makeFromRData` |
| 9 | **ergmgp process simulation** (LERGM, CTERGM, CSTERGM, ...), dyad hazards | ~11 (B) | new (was "not planned") | done 2026-12-25: `simulateEGP(formula or fit, coef=, time= or events=, process=LERGM/CRSAOM/CI/DS/CTERGM, duration=, checkpoints=, logSpaced=, runs=, monitor=, save=, ranges=)`, `Form(...) + Persist/Diss(...)` as the continuum STERGM (CDC/CFC as special cases), `egpHazard(..., toggles=)`; hazards equal ergmgp's for all processes, equilibria match ergm; left: an event-log table (spells give it), EGPRateEst (a loop over `runs=`); bipartite constraint done 2026-12-25 (`simulateEGP`/`egpHazard(..., bipartite=)`, hazards equal ergmgp's on the between-side pairs) |
| 10 | **Operator terms**: `F`, `S`, `Symmetrize`, `:`/`*` interactions, `Sum`/`Prod`, `nodecov(~x^2)` | 8 (B) | 2 | done 2026-12-24, `Prod` and `Sum` with a weight matrix or a list of formulas 2026-12-25 (statistics and a fit match ergm 4.12): `F(edges, absdiff(grade) < 1)`, `S(edges + mutual, group == "Turks")`, `S(cycle(4), tails, heads)`, `Symmetrize(terms, "strong")`, `a:b`, `a*b`, `Sum(terms, label, weights=)`, `nodecov(wealth^2)`; statistics and fits match ergm 4.12 |
| 11 | **tergm operators** Diss, Cross, Change; Form-only fits; EGMME and offsets | ~12 (B) | 4, 2 | done 2026-12-24, EGMME 2026-12-25 (`tergm(..., estimate="EGMME", targets=, target=)`, separable models): `tergm(Form(...) + Persist(...))`, Diss, Cross, Change, one-operator fits, `offset()` with `offsetCoef=`; `ergmGOF(tergm fit)` per wave |
| 12 | **ergm.ego**: ego/alter tables, population scaling, pseudo-population fit, resampling | 7 (B) | 6 | done 2026-12-25: `egoSample(n, replace=, data=)`, `egoData(egos, alters, aaties)`, `egoDegrees(by=, scaleto=, prob=)`, `egoMixing(rowprob=)`, `ergmEgo(e, formula, popsize=, ppopsize=)` (Krivitsky & Morris 2017 variance), `ergmGOF` (model, degree) and `simulateERGM(fit, count=, popsize=)` of an ego fit; matches ergm.ego 1.1.4. Left: sampling weights, directed ego data, writing ego tables |
| 13 | **Timeline charts** (spell timeline, proximity, transmission) | 9 | new (DYNAMIC_PLAN item 9) | done 2026-12-24 except the proximity timeline: `plotSpells(of=edges/nodes/both)` (spell timeline), `plotTransmission()` (after `temporalReach`); left: proximity timeline, a statistics overlay in animations (4 steps) |
| 14 | **Constraints** (fixed edges, Dyads, blocks, bd, degrees) | 4 (B) | 2 | done 2026-12-24 (STATNET_PLAN step 2) |
| 15 | **Missing ties** (NA dyads, egocentric non-response) | 3 (B) | 2 | done 2026-12-24 (NA dyads; non-response as missing= nodes) |
| 16 | **Multilayer and multi-network ERGMs** (L, CMBL, Networks/N, gofN) | 6 (B) | 5 | done 2026-12-25: `ergm(..., layers=relation)` with `L`, layer logic, `CMBL`, `mutualL`, `twostarL`; `ergm(..., networks=field)` with `N(terms, ~lm)`; `ergmGOF` per network (gofN); left: the Goeyvaerts data, gofN's autoplot |
| 17 | **MCMC diagnostics** (trace, density, autocorrelation) | 3 | 2 | done 2026-12-24 (`ergmDiagnostics`) |
| 18 | **GOF**: box-plot chart; the model's own terms as rows | 3 | new | done 2026-12-25: model terms as rows; `ergmGOF(fit, chart=true)` draws statnet's panels (boxes of the simulated values, the observed as a line) |
| 19 | **latentSpace extensions**: Poisson/binomial, random effects, Bayesian posterior | 2 | 8 | done 2026-12-25: `ergmm` (clusters, `rsender`/`rreceiver`/`rsociality`, binomial and Poisson, posterior, pies via `latent_p0..`); left: Procrustes alignment across models |
| 20 | **User-defined terms**: `registerTerm(name, stat, change=None)` in Python | 1 workshop (B) | new (was "not planned") | done 2026-12-25: by name in strings and code, with arguments (a field arrives as an array of its values) and keyword options; fits, statistics, simulation, GOF |
| 21 | **Small terms and options**: `transitiveties`, `cyclicalties`, `mm`, `levels2=`, `absdiff(pow=)`, `triangles` alias, `gwesp(fixed=true)` accepted, `degree(k, by=)`, `levels=-LARGEST`, `target=`, `init=`, control options | ~10 | 1, 2 | done 2026-12-25 but some control options: `transitiveties`, `cyclicalties`, `mm`, `levels2=` (`mm`, `nodemix`), `absdiff(pow=)`, `degree`/`idegree`/`odegree(k, by=)`, `levels=-LARGEST`/`SMALLEST` (statistics match ergm 4.12), with `triangles`, `gwesp(fixed=true)`, `target=`, `init=`, `maxit=`/`verbose=` (2026-12-24); left: a density guard and effectiveSize, `degree(by=, homophily=true)`, `mm` of two fields or a formula, `levels2=` as a matrix |
| 22 | **Large networks** (over 3000 nodes; cohab is 50,000) | 1 (B) | new | open |
| 23 | **Statistics over time** for any measure (transitivity, triad census per slice) | 7 | new | done 2026-12-24: `statsOverTime(states=..., measures=[transitivity, lambda: triadCensus(show=false), "edges + mutual"])`: any command, function or ergm formula per state (tSnaStats, tErgmStats) |
| 24 | **SNA odds and ends**: dyad census, sna's reciprocity, copy a layout between graphs, R `.Rdata` reader | 4 | 7 | done 2026-12-25, the `.Rdata` reader too (`makeFromRData`): `dyadCensus()`, `reciprocity("dyadic")` (also `dyadic.nonnull`, `edgewise`, `edgewise.lrr`, `correlation`; match sna), `copyLayout(graph)` |
| 25 | **Cosmetic**: mp4/GIF movies, layout choice in `layoutStates` | 3 | n/a | done 2026-12-25: `startMovie(fps, "m.gif")` (animated GIF) or `"m.mp4"` (where the browser records MP4, else WebM); `layoutStates(layout=kkLayout)`, `layoutStates(weight=w, similarity=true)` |
| 26 | **Bug: hidden edges in saved states** counted as ties by `tergm`, `tieChange` and others | 6 | n/a | fixed 2026-12-24 for `tergm` (its fits on `makeSnapshots` states match R); `tieChange` still miscounts, see 29 |
| 27 | **Box-plot and density charts** (`plotBox`, `plotDensity`) | 7 | new | done 2026-12-25: `plotBox(data or table, column=, by=, observed=)` (R's boxplot whiskers), `plotDensity(...)` (R's density() bandwidth), Vega-Lite |
| 28 | **Diffusion over time-varying contacts** (rumour spreading over slices; a stochastic transmission tree) | 2 | new | open |
| 29 | **Bug: `tieChange` on `makeSnapshots` states from ranges** counts no dissolutions: Sampson waves 1 to 2 give "22 formed, 0 dissolved, 55 kept" (truth 22, 20, 35; `ergmStats(states=)` and `tergm` on the same states are right) | 2 | n/a | fixed 2026-12-25 (state names matched) |

Notes from the audits:
- `subgraph(relation == "friends")` drops nodes with no friendship ties
  (69 of 71 lawyers), which changes ERGM numbers; `remove(relation != "friends")`
  keeps all 71.
- ERGM speed at workshop scale: `ergm("edges + gwesp(0.25)")` by MCMC on
  1461 nodes took 73 s, its `ergmGOF` 29 s.
- Data licensing (2026-12-24): published research data (Florentine families,
  Sampson, Coleman, Newcomb, emon) is fine rebuilt from the publication with
  a citation. Avoid the faux.* high schools and cohab: synthetic networks
  fitted to restricted Add Health data, found only in GPL R packages; make
  our own synthetic school network instead. The WTC police calls and the
  classroom data (no stated terms) may ship, with citations: approved by the
  user 2026-12-24.
- Newcomb's fraternity: R's ergm.rank copy (via Pajek) is labelled CC BY-NC-ND
  2.5; we rebuilt it as published research data with citations, and the user
  approved keeping `newcomb.gdf` in the repo (2026-12-24).
- Workshop data shipped in statnet's R packages (GPL) is published research
  data or synthetic; rebuild from the original publications where possible
  and cite them (see the econ data rule: small derived files with citations).
- Testing (2026-12-24): any workshop data, faux.* included, may be used to
  test and compare with R, loaded from the R packages into a scratch
  folder. It is never saved in the repo; repo tests use repo data only.
- Fetching on request (2026-12-25, approved by the user): `loadStatnetData`
  downloads statnet's own files from GitHub when the user asks, at a pinned
  commit with a sha256 check, and keeps them outside the repo.

## Appendix: step-by-step audits

### Audit A: SNA tools, ERGMs, advanced ERGMs, statnetWeb

Workshops: Intro to SNA tools in R, Intro to ERGMs, Advanced ERGMs; plus the
statnetWeb feature list. Checked against the code and short sessions on
2026-12-24 (py/guess/ergm.py TERMS/KEYWORDS, docs/API.md). Status: OK, GAP
BLOCKER (a core step can't be done), GAP PARTIAL (workaround or missing
option), GAP COSMETIC (R plumbing or plot styling).

Checked in sessions: CSV adjacency matrix with row names, node table with
`id="name"`, edge list with edge attributes, `mixingMatrix`, `reciprocity`,
`centralization("indegree"/"eigenvector")`, `transitivity(directed=True)`,
`triadCensus`, `ergm` with edges/triangle/gwesp/degree(1)/nodematch levels/diff,
`ergmGOF`. Timing: `ergm("edges + gwesp(0.25)")` by MCMC on a 1461-node,
974-edge clustered graph (faux.magnolia.high's size) took 73 s and its
`ergmGOF` 29 s, so the workshop's largest network is in reach.

#### 1. Intro to SNA tools in R (network, sna, igraph, tidygraph)

Summary: everything runs but the `.Rdata` step (dyad census, sna's
reciprocity and `copyLayout` landed 2026-12-25; `dyadCensus` and `grecip`
values re-checked against sna on samplk3).

Datasets: `classroom-adjacency.csv`, `classroom-nodes.csv`,
`classroom-edges.csv`. These are the workshop's own download (a school
classroom with `female`, parents' `isei08_m`/`isei08_f`, and edge `liking`,
`question`). The source isn't stated on the page, so check it before shipping.
GUESS reads these CSVs as they are. `introToSNAinR.Rdata` holds
`contig_1993` and `mids_1993`, built from the Correlates of War data
(contiguity and militarized interstate disputes, public with citation). GUESS
can't open `.Rdata`.

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | read an adjacency matrix CSV with row and column names | `makeFromCSV("classroom-adjacency.csv", directed=True)` or `makeFromMatrix(...)` (it picks directed when the matrix is asymmetric) | OK (tested) |
| 2 | read a node table and attach names and attributes | `makeFromCSV(edges, nodes="classroom-nodes.csv", id="name", ...)`, or open the node table alone to add its columns | OK (needs `id="name"`; without it the node table didn't match) |
| 3 | summarize the network and list its attributes | `graphStats()`, `g.nodes.female`, `help(field)` | OK |
| 4 | read an edge list with edge attributes | `makeFromCSV("classroom-edges.csv", nodes="classroom-nodes.csv", id="name", source="from", target="to", directed=True)` | OK (tested; `liking` becomes an edge field) |
| 5 | an edge attribute as a valued matrix | `nx.to_numpy_array(toNetworkX(), weight="liking")`, or `showMatrix(weight="liking")` to view it | OK |
| 6 | build small graphs from literal edge lists or igraph formula notation | `newGraph()`, `addNode`, `addEdge` | OK |
| 7 | build from an adjacency matrix, an edge list, or data frames (igraph) | same as steps 1 and 4 | OK |
| 8 | tidygraph: derive a node attribute (min of two columns), edge attributes (`liking==5`, same-sex tie) | `setField({n: ... for n in g.nodes}, "status")`, loops over `g.edges` with `e.node1`/`e.node2` | OK |
| 9 | filter nodes (`female`) and edges (`liking >= 3`) | `subgraph(liking >= 3)`, `female == True` | OK (tested) |
| 10 | Bioconductor `graph` objects, intergraph conversion | not needed (one graph model; `toNetworkX`/`fromNetworkX`) | COSMETIC |
| 11 | default plot with labels; circle layout; sna's "target" layout | GUI; `circleLayout()`; `concentricLayout(degree)` | OK |
| 12 | colour nodes by `female`, set size | `colorize(female)`, `g.nodes.width = ...` | OK |
| 13 | edge width from an edge attribute | `g.edges.width = ...` per edge from `question` | OK |
| 14 | load `.Rdata` (`contig_1993`, `mids_1993`) | `makeFromRData("introToSNAinR.Rdata", "contig_1993")` (square matrices load as adjacency) | OK (2026-12-25; not run on the workshop file itself) |
| 15 | plot without arrows, label size and colour, hide isolates | `(degree == 0).visible = False`; label styling in the GUI | OK / COSMETIC |
| 16 | reuse one network's coordinates for another (contiguity layout for MIDs) | `copyLayout("contiguity")` (by node name; 2026-12-25) | OK |
| 17 | interactive layout editing, then save the coordinates | drag in the GUI; positions persist | OK (better than R) |
| 18 | igraph plots: FR layout, size by in-degree rescaled, colour by sex | `frLayout()`, `resize(indegree, 5, 25)`, `colorize(female)` | OK |
| 19 | dyad count, edge count, size | `len(g.nodes)`, `len(g.edges)`, n(n-1) by hand | OK |
| 20 | total, in- and out-degree | `degree`, `indegree`, `outdegree` fields | OK |
| 21 | in-degree vs out-degree scatter with labels and a 45-degree line | `plotScatter(indegree, outdegree, line=...)` | OK |
| 22 | in- and out-degree histograms | `plotHistogram(indegree)` | OK |
| 23 | node size from total degree, colour as an RGB mix of in/out | `resize(degree)`; a two-field RGB mix needs a loop | COSMETIC |
| 24 | betweenness (undirected), size nodes by it | `betweenness` field, `resize(betweenness)` | OK |
| 25 | closeness; sna's `suminvundir` (harmonic) closeness | `closeness`, `harmonic` fields (divide `harmonic` by n-1 to match sna) | OK |
| 26 | in-degree centralization; eigenvector centralization | `centralization("indegree")`, `centralization("eigenvector")` | OK (tested; not compared with sna's numbers) |
| 27 | density | `density()` | OK |
| 28 | dyad census (mutual, asymmetric, null) | `dyadCensus()` (2026-12-25) | OK |
| 29 | sna `grecip` default (dyadic: share of symmetric dyads, nulls included) and edgewise | `reciprocity("dyadic")`, `reciprocity("edgewise")` (also `dyadic.nonnull`, `edgewise.lrr`, `correlation`; 2026-12-25) | OK |
| 30 | transitivity (sna `gtrans`, weak) | `transitivity(directed=True)` | OK |
| 31 | igraph descriptives: ecount, vcount, is.directed, edge_density, reciprocity (default and ratio), degree, degree_distribution, betweenness, closeness | `graphStats()`, `density()`, `reciprocity()`, `reciprocity("dyad")`, fields, `plotFrequency(degree)` | OK |

#### 2. Intro to ERGMs (ergm)

Summary (re-audit 2026-12-25): runs end to end. Florentine (with Pucci
added), business ties, Sampson, missing ties, `ergmStats`, `ergmDiagnostics`,
`simulateERGM(count=)` and the GOF plot all work; the numbers checked match
R (flomarriage edges -1.609, `edges + nodecov(wealth)` -2.595 and 0.0105).
Left: a density guard for the degeneracy demo. Rerun on the real data
2026-12-25 (`loadStatnetData`): flomarriage, faux.mesa.high, samplk3 and
flobusiness match R; on faux.magnolia.high (1461 nodes) the MCMC barely
moves from the observed network, so the degeneracy demo (step 21) shows
nothing, and the gwesp fit (step 22) is slow (353 s against R's 7 s) and
about 2.5 s.e. from R's.

Datasets: `florentine` (flomarriage and flobusiness, 16 families with
`wealth`, `priorates`, `totalties`; Padgett & Ansell 1993, Breiger & Pattison
1986). GUESS's `makeSample("florentine")` and `cookbooks/data/florentine.gdf`
are networkx's 15-family marriage network: no Pucci isolate, no attributes, no
business ties. `faux.mesa.high` (205 nodes, Grade/Race/Sex) and
`faux.magnolia.high` (1461 nodes) are simulated networks fitted to Add Health.
They ship in ergm (GPL); the networks are synthetic, so check the terms before
redistributing. `samplk1-3` is Sampson's monks (Sampson 1968, widely
republished, e.g. in UCINET's data). GUESS ships none of these.

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | term help, keyword search of terms, term cross-reference | `help(ergm)` lists every term in one docstring | COSMETIC (no per-term page or keyword search) |
| 2 | read Pajek files | `makeFromPajek(...)` | OK |
| 3 | load florentine; print the network | `makeFromGDF("florentine.gdf"); addNode("Pucci", wealth=3)` gives R's flomarriage (16 families, 20 ties, `wealth`); business ties `makeFromGDF("florentine-business.gdf")` | OK (re-audit 2026-12-25; no `priorates`); rerun on real data 2026-12-25: `loadStatnetData("flomarriage")` gives the same 16 nodes and 20 ties; `ergmStats(edges + triangle)` 20, 3 (R 20, 3); `edges` -1.609 (R -1.609); `edges + triangle` -1.62, 0.07 (R -1.69, 0.18; s.e. 0.36, 0.59) |
| 4 | plot with labels; size by wealth reusing the coordinates | `resize(wealth)` on the same graph keeps positions | OK |
| 5 | `summary(net ~ edges + triangle)`: a formula's observed statistics without fitting | `ergmStats(edges + triangle)` (20, 3) | OK (2026-12-24) |
| 6 | fit `edges`, read the summary | `fit = ergm("edges"); print(fit)` | OK (tested; prints estimate, s.e., z, p, log-likelihood, AIC) |
| 7 | fit `edges + triangle` by MCMC MLE | `ergm("edges + triangle")` | OK (tested, 0.4 s) |
| 8 | turn coefficients into tie probabilities (`plogis`) | Python on `fit.coef` | OK |
| 9 | inspect the fit object (`coef`, components, `MCMCflag`) | `fit.coef`, `fit.se`, `fit.table`, `fit.method`, `fit.loglik` | OK |
| 10 | `edges + nodecov('wealth')` | `ergm("edges + nodecov(wealth)")` | OK; rerun on real data 2026-12-25 (flomarriage): -2.595, 0.01055, s.e. 0.536, 0.00467, equal to R |
| 11 | load faux.mesa.high; plot coloured by Grade with a legend | `colorize(Grade)` | OK (2026-12-25): `loadStatnetData("faux.mesa.high")` then `colorize(Grade)` (205 nodes, 203 ties, as R); our simulated `highschool-SIMULATED.gdf` remains the offline stand-in; rerun on real data 2026-12-25 |
| 12 | `edges + nodefactor(Grade) + nodematch(Grade, diff=T) + nodefactor(Race) + nodematch(Race, diff=T)` | the same formula with `diff=true` | OK; rerun on real data 2026-12-25: the 21 statistics and every estimate and s.e. equal R's (edges -8.0538, nodematch.Grade.7 7.4662, ...), log-likelihood -898.85 as R. Differences: nodematch.Race.Black and .Other print as -25.35 and -19.44 with s.e. 31000 where R fixes them at -Inf, and AIC/BIC count them as parameters (1839.71/2006.61; R 1835.71/1986.70). Fixed 2026-12-25: statistics at their smallest (largest) attainable value are fixed at -Inf (Inf) as R, printed -Inf with s.e. NA and left out of AIC/BIC: AIC 1835.71, BIC 1986.72 |
| 13 | frequency table of Race; `mixingmatrix(mesa, "Race")` | `groupStats(Race)`, `mixingMatrix(Race)` | OK; rerun on real data 2026-12-25: Race sizes 109/68/18/6/4 and every mixing-matrix cell equal R's (since 2026-12-29 the diagonal is twice R's: an edge inside a value counts from both ends, as in networkx) |
| 14 | Sampson's monks (directed), `edges + mutual` | `makeFromGDF("sampson.gdf"); remove(like3 != True); ergm("edges + mutual")` (samplk3), or `loadStatnetData("samplk3")` | OK (re-audit 2026-12-25); rerun on real data 2026-12-25: 56 ties, 15 mutual (as R); -2.164, 2.244 (R -2.144, 2.273; s.e. 0.22, 0.52) |
| 15 | network with NA (unobserved) dyads; fit `edges` ignoring them; compare with NAs set to 0 | `ergm("edges", missing="na")` (an edge field marking unobserved pairs) | OK (gap 15) |
| 16 | flobusiness `edges + degree(1)` by MLE, then `mcmc.diagnostics` | `makeFromGDF("florentine-business.gdf"); f = ergm("edges + degree(1)"); ergmDiagnostics(f)` (trace, density, autocorrelation, effective size) | OK (re-audit 2026-12-25); rerun on real data 2026-12-25 with `loadStatnetData("flobusiness")`: -2.096, -0.606 (R -2.108, -0.676; s.e. 0.30, 0.67) |
| 17 | refit with `MCMC.interval=1` to show bad mixing | `ergm(..., interval=1)`, then `ergmDiagnostics(fit)` shows it | OK |
| 18 | `simulate(fit, nsim=10)`: 10 networks, their statistics vs the observed; plot the 7th | `simulateERGM(fit, count=10, save=true)`: a table of statistics, draws saved as states sim1..sim10 (`loadState("sim7")`) | OK (re-audit 2026-12-25) |
| 19 | `gof(fit)`: table and boxplot panels | `ergmGOF(fit, chart=true)`: the table (model statistics, degree, ESP, distance, p-values; observed counts link to nodes) and the box-plot panels (2026-12-25) | OK |
| 20 | `gof(..., nsim=10)` | `ergmGOF(fit, samples=10)` | OK; rerun on real data 2026-12-25 on faux.mesa.high `edges` (-4.625, as R) |
| 21 | faux.magnolia.high `edges + triangle`: degeneracy demo with `MCMLE.maxit`, `density.guard` | `ergm("edges + triangle", maxit=3, verbose=true)` | OK since 2026-12-25 (see the end); before, PARTIAL: `maxit=` and `verbose=` exist; no density guard or effectiveSize, so a degenerate run is slow (on the 200-node `highschool-SIMULATED.gdf` it ran over 10 minutes); data: `loadStatnetData("faux.magnolia.high")` (2026-12-25). rerun on real data 2026-12-25: 1461 nodes, 974 ties, 169 triangles (as R). `ergm("edges + triangle", maxit=2)` did not stop at 2: after 2 iterations it retried with Hummel stepping and ran 7 more (64 s), returning -7.36, 5.19 with no degeneracy warning; R stops after 2 (-7.23, 4.28) and its sample shows the blow-up (edges up to 40,947 above the observed). `simulateERGM("edges + triangle", coef=[-7.3617, 5.1913], count=5)` stays at 966-1018 ties and 158-160 triangles, while R's `simulate` from the same coefficients drifts away (1473 to 1814 ties, 1814 to 2919 triangles over 5 draws): GUESS's chain barely moves from the observed network on 1461 nodes, so it neither shows the degeneracy the step is about nor flags it. Fixed 2026-12-25: R's default proposal for these models is SPDyad (a quarter of the picks among dyads with a shared partner, the `triadic` hint), which GUESS's sampler now uses; the chain now runs away (10,350 ties after the 50,000-step burnin), the density guard stops it as soon as a chain passes 20 times the observed ties ("the model looks degenerate", 3 s), and `maxit=` given by the user caps the fit (no Hummel retry) |
| 22 | `edges + gwesp(0.25, fixed=T)` with `MCMC.interval=10000`, `verbose=T` | `ergm("edges + gwesp(0.25, fixed=true)", interval=10000, verbose=true)` | PARTIAL (rerun on real data 2026-12-25, faux.magnolia.high): with `interval=10000` it stops at `timeout=600` after one iteration (R: 6.6 s); with the default interval and `timeout=None` 353 s: -7.474, 2.433 (R with interval 10000: -7.475, 2.316; s.e. 0.04-0.05, so gwesp is about 2.5 s.e. off). Fixed 2026-12-25 (statnet's triad-focused proposal, step 21): default interval -7.483 (0.040), 2.322 (0.049), as R; 232 s on a loaded machine, still far slower than R (Python toggle loop) |

#### 3. Advanced ERGMs (constraints, operators, ergm.multi, missing data, layers)

Summary (re-audit 2026-12-25): runs but the cohab step (27) (`Prod` done 2026-12-25); the Goeyvaerts data loads with `loadStatnetData("Goeyvaerts")`. This workshop is about ergm 4's machinery:
constraints, operator terms (`F`, `S`, `Symmetrize`, `Sum`/`Prod`,
interactions), joint models of many networks (`Networks`/`N`, `gofN`),
missing-data observation constraints, multilayer terms (`Layer`, `L`, `CMBL`,
`mutualL`, `twostarL`), and fitting to target statistics on a 50,000-node
pseudo-population. GUESS has the operator terms (built 2026-12-24) and the multilayer and multi-network models (2026-12-25); see the rows for the rest. What works: the plain terms and
the law-firm data (as `org-lawfirm.gdf`).

Datasets: `faux.mesa.high`, `faux.dixon.high` (simulated, ergm); `coleman`
(Coleman 1964, in sna); `sampson`/`samplike` (Sampson 1968); `florentine` (see
above); `Goeyvaerts` (household contact networks, Goeyvaerts et al. 2018,
ergm.multi); `Lazega`, which GUESS has as `cookbooks/data/org-lawfirm.gdf`
(71 attorneys, edge `relation` = advice/friends/cowork, via manynet, MIT);
`cohab` (synthetic population weights, target statistics and a mixing matrix,
from ergm). GUESS has only Lazega.

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | simulate from a fit with the edge count held fixed (`constraints = ~edges`) | `ergm("edges + triangle", constraints="edges")`, then `simulateERGM(fit, count=3)` | OK (re-audit 2026-12-25); rerun on real data 2026-12-25 on faux.mesa.high: `ergm("edges + nodematch(Grade)")` -6.034, 2.831 (as R); `simulateERGM` takes no `constraints=` (R's `simulate(fit, constraints = ~edges)`), so fit with `constraints="edges"` first (nodematch 2.827), then `simulateERGM(fit, count=10)`. Since 2026-12-25 `simulateERGM(fit, count=10, constraints="edges")` as R (on top of the fit's own constraints) |
| 2 | Coleman: two semesters as one block-diagonal network plus a Semester attribute | build with `addNode`/`addEdge` in Python | OK; data: `coleman.gdf` (edge booleans `fall`, `spring`; 2026-12-24) |
| 3 | plot the adjacency matrix | `showMatrix()` | OK |
| 4 | `edges + nodematch(Semester)` statistics; `mm(Semester, levels2=TRUE)` | `ergmStats("edges + nodematch(Semester) + mm(Semester, levels2=true)")` (2026-12-25) | OK |
| 5 | check `edges` against a hand logit | `ergm("edges")` and Python | OK |
| 6 | `constraints = ~Dyads(vary=~nodematch(Semester))`; `~blocks(Semester, levels2=...)` | `ergm("edges", constraints="Dyads(vary=nodematch(Semester))")`, `constraints="blocks(Semester, levels2=[[1, 2], [2, 1]])"` on the two semesters as one 146-node network (edges -2.984, as R) | OK (re-audit 2026-12-25) |
| 7 | Sampson plot with composite labels (number, group initial, name) | `sampson.gdf` (`group`, `cloisterville`), set `label` in a loop | OK |
| 8 | the `F()` filter operator: a term counted only on dyads that pass a filter (`nodefactor==2`, `absdiff(Grade)<1`, `!nodefactor(~group!="Turks")`, ttriple outside cloisterville) | `ergmStats(F(edges, nodefactor(group, levels="Turks") == 2) + F(edges, not nodefactor(group != "Turks")) + F(ttriple, nodefactor(cloisterville) == 0))` (30, 30, 12 as R; strings take `!` and `~` too) | OK (2026-12-24); rerun on real data 2026-12-25: faux.mesa.high `nodematch(Grade)` and `F(edges, absdiff(Grade) < 1)` 163, 163, and `loadStatnetData("samplike")` gives 30, 30, 30, 30 and ttriple 154, 12 (as R) |
| 9 | `Symmetrize(~edges, "strong"/"weak")` with `mutual`/`edges` | `ergmStats(Symmetrize(edges, "strong") + mutual)` (28, 28), `"weak"` 60 | OK (2026-12-24) |
| 10 | `S()` subgraph operator: `edges + mutual` inside the Turks; `cycle(4)` between two groups | `ergm(edges + mutual + S(edges + mutual, group == "Turks"))`; `S(cycle(4), group != "Turks", group == "Turks")` (3; 5 under `Symmetrize(..., "weak")`) | OK (2026-12-24); R's `tails ~ heads` is two arguments |
| 11 | faux.dixon.high `edges + mutual + absdiff(grade) + Symmetrize(~absdiff(grade), "strong")` | `ergm(edges + mutual + absdiff(grade) + Symmetrize(absdiff(grade), "strong"))` | OK (2026-12-24); data: `loadStatnetData("faux.dixon.high")` (2026-12-25); rerun on real data 2026-12-25: 248 nodes, 1197 ties; -3.260, 3.279, -0.908, -0.447 (R -3.252, 3.247, -0.912, -0.415; s.e. 0.05, 0.13, 0.04, 0.18), 19 s |
| 12 | interactions `nodefactor(Grade):nodefactor(Sex)`, `*`; `nodecov(wealth):nodecov(wealth)`; `nodecov(~wealth^2)` | `nodefactor(Grade, levels=true):nodefactor(Sex)`, `edges + nodefactor(Grade)*nodefactor(Sex)`; florentine `nodecov(wealth):nodecov(wealth) + nodecov(wealth^2)` (284058, 187814 as R) | OK (2026-12-24); dyad-independent terms only, as ergm's default; rerun on real data 2026-12-25: faux.mesa.high `nodefactor(Grade, levels=true):nodefactor(Sex)` 70, 99, 63, 46, 38, 26 and the `*` fit (12 estimates and s.e., log-likelihood -1094.25) equal R's |
| 13 | `nodeifactor(group, levels=TRUE)` | `ergm("... + nodeifactor(group, levels=true)")` | OK |
| 14 | `Sum()`/`Prod()` operators: weighted sums and products of statistics | `Sum(edges + mutual, "EdgesAndMutual")` (116), `Sum(nodeifactor(group, levels=true), "nf.L_T", weights=[1, 0, 1])`; `Sum([edges + mutual, triangle], "x")`, `weights=[[1, 0], [1, 1]]` (a matrix), `Prod(edges + mutual, "p", powers="geomean")` (statistics and a fit match R, 2026-12-25) | OK (2026-12-25); rerun on real data 2026-12-25: faux.dixon.high `Sum` 1416, `Prod` 262143 (as R). Bug: the workshop's two `Sum(..., "nf.L_T")` terms share a name, and `ergmStats` returns a dict, so only one shows (75; R prints both, 75 and 75). Fixed 2026-12-25: a repeated statistic name gets `.1`, `.2` (R's make.unique) everywhere (ergmStats, coefficients): `Sum~nf.L_T` 75, `Sum~nf.L_T.1` 75 |
| 15 | `For()` loops in formulas | build the formula string in Python: `" + ".join(f"nodematch(group, diff=true, levels=['{v}'])" for v in groups)` | OK |
| 16 | `absdiff(attr, pow=k)` | `absdiff(attr, pow=k)` (2026-12-25) | OK |
| 17 | Goeyvaerts: a list of household networks with network attributes (weekday, included); filter and tabulate them | several networks in one graph, a node field naming each (as emon.gdf's `network`); network-level values are node fields with one value per network; `ergm(..., networks=field)` | OK / PARTIAL (no list operations on networks); data: `loadStatnetData("Goeyvaerts")` loads the 318 households side by side, `network` naming each, `included` and `weekday` as node fields (2026-12-25); rerun on real data 2026-12-25: `remove(included == False)` leaves 316 households, 225 on weekdays; the weekday x size table (households, share complete, mean density) equals R's in all 10 rows |
| 18 | `ergm(Networks(G) ~ N(~edges, ~I(n<=3)+I(n>=5)) + N(~mm(role, levels2=...) + F(~nodecov(age), ...) + kstar(2)) + N(~triangles, ~I(n>=6)))` | `ergm("N(edges, ~I(n<=3)+I(n>=5)) + N(mm(role, levels2=...) + F(nodecov(age), ...) + kstar(2)) + N(triangles, ~I(n>=6))", networks=household)`; names as R (`N(I(n <= 3)TRUE)~edges`); emon: `N(edges, ~log(n)) + N(nodematch(sponsorship))` equals R | OK since 2026-12-25 (see the end); before, on real data, the workshop's model failed: inside `N()` each household is checked on its own, so `mm(role, levels=["Child", "Father", "Mother"], levels2=...)` stops with "no node has the value 'Father'" (a household without a father), and without `levels=` with "the terms give different statistics in different networks"; `nodefactor(role, levels=...)` in `F()` inside `N()` fails the same way. Workaround, same statistics as R's `N(1)` terms: put the role terms outside `N()`: `ergm('N(edges, ~I(n<=3)+I(n>=5)) + mm(role, levels2=[2, 4, 5]) + F(nodecov(age), nodematch(role, levels="Child")) + kstar(2) + N(triangles, ~I(n>=6))', networks=network)` (105 s): 1.14, 1.51, -0.82, -0.82, -0.07, -0.02, -0.080, -0.31, 2.12, -0.30 (R 0.86, 1.49, -0.80, -0.65, 0.10, 0.24, -0.072, -0.25, 2.04, -0.29), all within one s.e.; GUESS's s.e. run about a third larger (edges 0.73 vs 0.54, age 0.022 vs 0.016). Fixed 2026-12-25: factor levels inside `N()` come from every network (R's `levels=I(roleset)`), so the workshop's model runs as written (165 s): 0.83, 1.51, -0.85, -0.68, 0.12, 0.25, -0.0745, -0.22, 2.01, -0.31 (R 0.86, 1.49, -0.80, -0.65, 0.10, 0.24, -0.072, -0.25, 2.04, -0.29), s.e. 0.60, 0.50, 0.22, 0.47, 0.50, 0.58, 0.014, 0.25, 0.34, 0.12 (R 0.54, 0.45, 0.21, 0.48, 0.51, 0.59, 0.016, 0.22, 0.32, 0.11), AIC 631.71 (R 631.0) |
| 19 | `gofN` per-network GOF and its autoplot against fitted values or n | `ergmGOF(fit)` of a multi-network fit: rows "<network> <statistic>" with Pearson residuals, `GOF=triangle`; `chart=true` a panel per network | OK (2026-12-25) / COSMETIC (no residual-vs-fitted plot); rerun on real data 2026-12-25: `ergmGOF(fit, GOF="edges + kstar(2) + triangles")` on the Goeyvaerts fit: 667 rows in 3 s |
| 20 | samplike `edges + mutual + transitiveties + cyclicalties`, `eval.loglik=TRUE` | `ergm("edges + mutual + transitiveties + cyclicalties")` (within MCMC error of R); the log-likelihood, AIC and BIC by bridge sampling (`fit.loglik`) | OK (re-audit 2026-12-25) |
| 21 | one monk's row set to NA (non-response); fit with missing ties | `ergm("edges + mutual", missing=[the monk])` (the ties he sends are unobserved) | OK (re-audit 2026-12-25) |
| 22 | `obs.constraints = ~egocentric(~!refused, "out")`, also stored on the network | `ergm(..., missing=refused == true)` (nodes whose sent ties are unobserved); nothing is stored on the graph | OK (re-audit 2026-12-25) |
| 23 | build a multilayer network: `Layer()` from networks, or from edge attributes; `network_view` | one graph with a `relation` field: `ergm(..., layers=relation)` makes each value a layer on all 71 nodes; `ergmStats(..., layers=relation)`; `expandLayers`, `layerStats` | OK (2026-12-25) |
| 24 | plot each Lazega layer: colour by practice, size by status, shape by gender, office letter, legends | `colorize(practice)`, `resize`, shapes and labels from fields, `legends=` on export | OK / COSMETIC |
| 25 | `L(~edges, ~f)`, `L(~edges, c(~f, ~a))`, `L(~edges, ~.)`, layer logic `f|a`, `a&c`, `xor(a,c)`, `t(a)` | `L(edges, f)`, `L(edges, [f, a])` or `c(~f, ~a)`, `L(edges, ~.)`, `f|a`, `a&c`, `a&!c` (also `a & ~c`), `xor(a, c)`, `t(a)`, sums and comparisons; statistics equal R's | OK (2026-12-25); rerun on real data 2026-12-25: `loadStatnetData("Lazega")` gives one directed edge per pair with 0/1 fields `advice`, `coworker`, `friendship`, not the `relation` field `layers=` wants: a loop of `addDirectedEdge(e.node1, e.node2, relation=...)` per true field, then `remove` the originals (2571 edges, as `org-lawfirm.gdf`). Then `L(edges, f)` 575, `L(edges, [f, a])` 1467, `L(edges, ~.)` 2571, `L(edges, f|a)` 1109 (as R). Since 2026-12-25 `layers=[advice, coworker, friendship]` takes the 0/1 fields directly (same statistics; such a fit draws with `simulateERGM(fit, count=)` but can't write its layers back onto the graph) |
| 26 | `CMBL`, `mutualL`, `twostarL(type=out/in/path)` | `CMBL()`, `mutualL([a, f])`, `twostarL([a, f], "out"/"in"/"path", distinct=)`; statistics equal R's, fits within MCMC error | OK (2026-12-25); mutualL's same/diff/by left; rerun on real data 2026-12-25 (Lazega, as above): `twostarL([c, f], ...)` out/in/path 10563, 10118, 9890 (as R); `L(edges, ~.) + CMBL(~.)` -0.829, 1.422 (R -0.825, 1.423), 39 s |
| 27 | cohab: a 50,000-node pseudo-population fitted to `target.stats` with `bd(maxout=1)` and `blocks` constraints, `strat` proposals, MPLE start, SAN | `target=`, `constraints="bd(maxout=1) + blocks(...)"` and `init=` exist; no `strat` proposal or SAN, `MAX_NODES = 3000`; data: `loadStatnetData("cohab_PopWts")` and `"cohab_MixMat"` load (2026-12-25), `cohab_TargetStats` (a vector) doesn't | GAP BLOCKER (gap 22) |

#### statnetWeb feature list (skimmed)

| feature | GUESS |
|---|---|
| load and edit network data from R, Excel or Pajek | Excel (`makeFromExcel`), Pajek (`makeFromPajek`), CSV and many more; R objects: no (gap 24) |
| plots and summaries of descriptive statistics | yes (fields, `graphStats`, `plot*`, `mixingMatrix`, `triadCensus`) |
| compare with simple null models | `cugTest`, `triadCensus(trials=)` |
| fit ERGMs | `ergm` |
| diagnose specification and goodness of fit | `ergmGOF(fit, chart=true)`, `ergmDiagnostics(fit)` |
| simulate from models | `simulateERGM(fit, count=)` |
| customize and download plots and summaries | `export*`, `figure`, `exportChart` |

#### Gaps, ranked by the number of workshop steps they block

As of the first audit (2026-12-24); the current ranking is at the top of this file.

Count = steps in the tables above that the gap blocks or degrades (B = blocker
steps).

1. **Workshop datasets (10 steps, 6 B):** florentine with wealth, priorates
   and business ties (and Pucci); faux.mesa.high, faux.magnolia.high,
   faux.dixon.high; Sampson (samplk1-3, samplike with group and
   cloisterville); Coleman; Goeyvaerts; cohab; contig/mids 1993. To build:
   derive small files from the published sources into `cookbooks/data/` and
   `makeSample()` entries, with a citation each. The faux.* networks are
   synthetic, ergm-only artefacts: check their terms, or regenerate look-alike
   networks.
2. **Observed statistics of a formula, `summary(net ~ terms)` (about 15 uses
   across both ERGM workshops; PARTIAL):** to build, a command such as
   `ergmStats("edges + triangle")` that runs `parse` and `Problem.stats()`
   (already there) and prints the names and values. Simulated networks could
   reuse it.
3. **Operator terms `F`, `S`, `Symmetrize`, interactions `:`/`*`,
   `Sum`/`Prod`, formula covariates `nodecov(~expr)` (8 steps, 5 B):**
   built 2026-12-24 except `Prod` (see gap 10). The plan was a recursive formula parser, plus wrappers whose change statistic
   is the inner term's change on a filtered or transformed dyad set (`F`: mask;
   `S`: induced subgraph; `Symmetrize`: change on the symmetrized network).
   Products of statistics need a non-local change (statistic before and
   after).
4. **Constraints (`edges`, `Dyads`, `blocks`, `bd`, `degrees`) (4 steps, all
   B):** in STATNET_PLAN step 2. `Problem.free` already masks dyads, so
   `blocks`/`Dyads` are a `free` mask. A fixed edge count needs a TNT-style
   swap proposal (toggle one tie on and one off). `bd` rejects toggles past a
   degree bound.
5. **Missing ties / observation constraints (3 steps, all B):** STATNET_PLAN
   step 2. Mark dyads unobserved (an NA edge field or a missing-dyads matrix).
   MLE then needs a second, constrained MCMC sample over the missing dyads
   (Handcock & Gile 2010); MPLE just drops them from `free`.
6. **Multilayer ERGM terms `L`, `CMBL`, `mutualL`, `twostarL`, layer logic
   (3 steps, all B; done 2026-12-25 as a block-diagonal network of layers):** STATNET_PLAN step 5. Represent layers as a stack of
   adjacency matrices over the `relation` field, toggle (layer, i, j), and
   compute term changes on the logical combination of layers.
7. **Joint ERGM over many networks, `Networks()`/`N()` with network
   covariates, and `gofN` (3 steps, all B; done 2026-12-25 with a node field naming the networks):** STATNET_PLAN step 5. `_estimate`
   already sums over a list of Problems (as tergm does). The missing parts are
   a list-of-graphs input, network-level fields, `N(term, ~netcov)` (scale
   each network's statistics by its covariate row), and per-network GOF.
8. **MCMC diagnostics (2 steps, 1 B):** STATNET_PLAN step 2. Keep the sampled
   statistics from the last MCMLE iteration. Chart trace and density per
   statistic, with autocorrelation and Geweke z.
9. **Simulate many networks with their statistics (1 step) and GOF plot with
   model statistics (1 step) (PARTIAL):** to build, `simulateERGM(fit,
   count=10)` returning a table of statistics (needs gap 2), and a box or line
   chart for `ergmGOF` with an extra "model" section (observed vs simulated
   statistics of the fitted terms).
10. **Fitting to target statistics with SAN, and more than 3000 nodes (1
    step, B):** `target.stats`: simulated annealing to a network that matches
    the targets, then the usual MCMLE. Sparse adjacency and proposals for
    50,000 nodes are a larger rewrite (dense numpy now).
11. **Missing terms and options (4 steps, PARTIAL or B):** `transitiveties`
    and `cyclicalties` (B, 1 step); `mm` with `levels2=` (also `levels2=` on
    `nodemix`); `absdiff(pow=)`; `triangles` as an alias of `triangle`;
    accepting `fixed=true` on `gwesp`/`gwdegree`. Each is a small addition to
    `_term`/`KEYWORDS` with a brute-force change-stat test.
12. **Log-likelihood for dyad-dependent fits (1 step, PARTIAL):** STATNET_PLAN
    step 2 (bridge sampling).
13. **ERGM control options (2 steps, PARTIAL):** expose `maxit`, a density
    guard and verbose progress (`_estimate_live` already has a live hook).
14. **SNA descriptive odds and ends (4 steps, PARTIAL):** a dyad census
    (M/A/N) and sna's default dyadic `grecip` as `reciprocity` methods;
    copying layout coordinates from another graph (e.g. `copyLayout(graph)`
    by node name, like `copyColors`); reading R `.rda`/`.Rdata` (pyreadr as an
    optional dependency), or just shipping the converted data.

Not gaps: R object plumbing (tidygraph pipes, graph/intergraph conversion,
`For()` loops: Python does all of these), plot styling (arrows, label sizes,
RGB mixes, legends), interactive layout editing (GUESS's GUI does it better).

### Audit B: valued ERGMs, ergm.ego, ergmgp, userterms

Checked against the code on 2026-12-24 (py/guess/ergm.py, latentspace.py, docs/API.md) and a live session.
Verified in a session: `ergm("sum")` and `ergm("edges + nonzero")` fail with "unknown term"; `levels=-LARGEST`
can't be parsed; `degree(0, by=club)` fails with "degree has no option by="; `ergm(..., target=...)` isn't an
argument; `edges + degree([0,1]) + nodematch(club, diff=true)` fits.
Gap ids (G1...) refer to the ranked list at the end.

Status key: OK = works now. BLOCKER = a core step of the workshop can't be done. PARTIAL = doable with
workarounds or missing options. COSMETIC = R plotting or plumbing that doesn't matter in a GUI tool.

---

#### 1. Valued ERGMs (ergm.count, ergm.rank, latentnet)

**Summary (re-audit 2026-12-25):** the ergm.count half runs: `ergm(..., response=, reference=)` with the valued
terms, GOF, diagnostics and simulation; statistics and fits match ergm.count on Sampson and the karate club.
Simulating a valued model from coefficients you choose, `B()`'s threshold form and `monitor=` were done
2026-12-25; ergm.rank is done (3b, 2026-12-25) and the latentnet half runs with `ergmm` (gap 19,
2026-12-25). Speed fixed 2026-12-25: the full karate model (`sum + nonzero + nodefactor + absdiffcat + nodecovar`)
now converges in 13 s (it ran over 15 minutes before; R's own fit of it warns "nonidentifiable" and doesn't
finish).

**Datasets:**
- Sampson's monks: `cookbooks/data/sampson.gdf` (`like1`-`like3`, `nominations` = their sum, `group`).
- `zach`, the weighted karate club: `karate.gdf` has edge `weight` (Zachary's contexts counts, 1-7) and node
  fields `club`, `factionid` and `role`.
- `newcomb` (Newcomb fraternity rankings, 17 nodes x 15 weeks, from ergm.rank): `cookbooks/data/newcomb.gdf` (2026-12-24), one edge per ordered pair with `rank0`-`rank15` (no week 9).

| step | what it does | GUESS | status |
|---|---|---|---|
| Load Sampson | Three waves of monks' liking nominations | `makeFromGDF("sampson.gdf")` | OK (re-audit 2026-12-25) |
| Sum the waves | Make one valued network: how many waves i named j (0-3) | load the three as tabs, then `combineGraphs(other, how="union")` (weights add), or parallel edges + `groupEdges()` | OK |
| Edge list to network | Build a network from an (i, j, value) edge list | `makeFromCSV(..., weight=...)` | OK |
| Plot valued ties | Edge shade/width by value, node colour by group, labels | `colorize`/`resize` on edge weight, `colorize(group)` | OK (COSMETIC) |
| Plot weighted karate | Edge shade by contexts, nodes by faction | `colorize(weight)` on edges, `colorize(factionid)` | OK |
| Valued summary statistic | Total of tie values (`sum`) for a chosen edge field | `ergmStats("sum", response="nominations")` (168, as R) | OK |
| Reference distributions | Simulate one dyad's value under DiscUnif, Binomial, Geometric and Poisson references for given coefficients; histograms | `simulateERGM("sum", coef=[-0.5], response="nominations", reference="Geometric", count=1000)`, then `plotHistogram` or `plotDensity` (2026-12-25) | OK |
| Unbounded geometric trace | Show a geometric reference with coefficient 0 diverging (MCMC trace) | `simulateERGM("sum", coef=[0], response=..., reference="Geometric", count=200)`, then `plotLine` of the sum (2026-12-25) | OK |
| Search terms by keyword | List the valued terms | `help(ergm)` lists terms; no keyword search | COSMETIC |
| Binomial(3) fit | `sum + nodematch(group, diff, form="sum")`: within-group tie strength | `ergm("sum + nodematch(group, diff=true, form='sum')", response="nominations", reference="Binomial(3)")` | OK |
| MCMC diagnostics | Trace and autocorrelation plots | `ergmDiagnostics(fit)` | OK |
| Valued GOF | Goodness of fit of the valued model | `ergmGOF(fit)`: model statistics, then degrees, ESP and distances of the nonzero network | OK |
| Poisson fit (karate) | `sum + nodefactor(leader)` with contexts as counts | `ergm("sum + nodefactor(leader)", response="weight")` (-1.221, 1.439, exact in under 0.1 s; R -1.220, 1.431) | OK; rerun on real data 2026-12-25: `loadStatnetData("zach")` (edge `contexts`, node `faction_id` for R's faction.id, `role`), then `leader` from `role`: -1.221, 1.439 again |
| Zero inflation | Add `nonzero` to separate "any tie" from "how strong" | `+ nonzero` (Sampson `sum + nonzero + mutual(form='min')` matches R) | OK |
| Equivalent forms | `form="nonzero"` versions and the `B()` operator (binary terms applied to a valued net) | `form="nonzero"`, `B(edges + mutual)` | OK |
| Threshold terms | `B(~edges, ~atleast(k))` and a DiscUnif fit recovering the value proportions | `B(edges, atleast(2))` (50, as R); `ergm("B(edges, atleast(1)) + B(edges, atleast(2)) + B(edges, atleast(3))", reference="DiscUnif(0, 3)")` fits exactly (the value shares) (2026-12-25) | OK |
| Valued dyad-dependent terms | `mutual("min")`, `transitiveweights`, `cyclicalweights` | `mutual(form='min')`, `transitiveweights('min','max','min')`, `cyclicalweights(...)` (47, 96, 84, as R) | OK |
| Covariates on counts | `absdiffcat`, `nodecovar(center, transform="sqrt")` under Poisson | `absdiffcat(factionid)`, `nodecovar(center=true, transform='sqrt')` (statistics equal R's); `sum + nodecovar(center=true, transform='sqrt')` −1.018, 3.462 (R −1.024, 3.479); the full five-term fit converges in 13 s (2026-12-25) | OK; rerun on real data 2026-12-25 (zach): the eight statistics equal R's (231, 78, 90, 74, 12, 11, 10, 16.172); the five-term Poisson fit converges in 13 s |
| Simulate + monitor | Simulate 1000 networks' statistics, monitoring an extra statistic (`transitiveweights`); Monte Carlo p-value; density plot | `simulateERGM(fit, count=1000, monitor="transitiveweights")`, then `plotDensity(t, "transitiveweights.min.max.min", observed=...)` (2026-12-25) | OK; rerun on real data 2026-12-25 (zach): observed `transitiveweights('geomean', 'sum', 'geomean')` 288.979 (as R); 1000 draws, mean 282.0, two-sided Monte Carlo p 0.85 |
| ergm.rank: CompleteOrder | Fit rank-order data (Newcomb) with `rank.nonconformity`, `rank.deference` | `ergm(rank.deference + rank.nonconformity("localAND"), response=pref, reference="CompleteOrder")` on `newcomb.gdf` (pref = 17 - rank) | OK (2026-12-25; matches ergm.rank) |
| latentnet covariate-only | `ergmm(nodematch(group, diff))` compared with `ergm(edges + nodematch(group, diff=TRUE))` | `ergm("edges + nodematch(group, diff=true)")` (exact MLE, dyad-independent) | OK |
| Latent clusters | `euclidean(d=2, G=3)`: positions plus 3 clusters, Bayesian | `ergmm(euclidean(d=2, G=3))` (2026-12-25; same clusters as latentnet on Sampson) | OK |
| Random receiver effect | `+ rreceiver` | `ergmm(euclidean(d=2, G=3) + rreceiver)` (2026-12-25) | OK |
| latentnet MCMC diagnostics | Posterior traces | `ergmDiagnostics(fit)` of an ergmm fit (2026-12-25) | OK |
| Pie plot, aligned | Cluster-membership pies, Procrustes-aligned across models | `pieChart([latent_p0, latent_p1, latent_p2])` after ergmm (2026-12-25); `morph(..., align=true)` aligns layouts | OK (COSMETIC) |
| Valued latent: binomial | `ergmm(..., response="nominations", family="binomial", trials=3)` | `ergmm(euclidean(d=2, G=3), response=nominations, family="binomial", trials=3)` (2026-12-25) | OK |
| Valued latent: Poisson + sociality | `nodefactor(leader) + euclidean(d=2, G=2) + rsociality`, Poisson family | `ergmm(nodefactor(leader) + euclidean(d=2, G=2) + rsociality, response=weight, family="Poisson")` (2026-12-25; its intercept mixes slowly: use a long burnin) | OK |

---

#### 2. ERGMs from egocentric data (ergm.ego, egor)

**Summary (2026-12-25):** runs once the data is loaded: ego data from a graph (`egoSample`) or survey
tables (`egoData`), the descriptives, `ergmEgo` fits, GOF, simulation at another population size and ego
resampling. MCMC diagnostics of the fit work (`ergmDiagnostics`, re-audit 2026-12-25). Rerun on the real
data 2026-12-25 (`loadStatnetData("faux.mesa.high")`, `"faux.magnolia.high"`): descriptives equal egor's,
fits within MCMC error of ergm.ego and ergm, though `ergmEgo`'s s.e. on the magnolia census ran up to 2.5
times R's (fixed 2026-12-25: within MCMC error of R's, below). Still missing: a Bernoulli-graph overlay on the degree plot.

**Datasets:** `faux.mesa.high` (205 nodes, Grade/Race/Sex) and `faux.magnolia.high` (1461 nodes) come from
R's ergm package (.rda). Neither is in GUESS, and GUESS has no .rda reader (G12). magnolia is within
`ergm`'s 3000-node limit.

| step | what it does | GUESS | status |
|---|---|---|---|
| Load mesa, plot by grade | School friendship network, nodes coloured by grade | `loadStatnetData("faux.mesa.high")`, `colorize(Grade)` (2026-12-25) | OK |
| Network to ego data | Split a network into ego, alter and alter-alter tables (`as.egor`) | `egoSample()` (every node, or `egoSample(n, seed=)`) | OK |
| Write/read ego and alter CSVs, `egor()` | Build ego data from two survey-style tables (ego attributes; one row per named alter) | `egoData("egos.csv", "alters.csv", "aaties.csv")` reads them; no writer (the CSVs come from the survey) | OK |
| Ego attribute tables, barplots | Distribution of Sex, Race, Grade among egos | `plotSizes(Race)`, `plotDistrib`, `groupStats` | OK |
| Ego vs alter race distribution | Compare the alters' composition with the egos' | `egoMixing(e, "race")`: its rows are the egos' values, its columns the alters' | OK |
| Mixing matrix | Cross-tabulate ties by Grade/Race, plus row proportions | `egoMixing(e, "race", rowprob=true)`, equal to egor's `mixingmatrix` | OK; rerun on real data 2026-12-25 on `egoSample()` of faux.mesa.high: `egoMixing(e, "Grade")` and the Race row shares equal R's in every cell |
| Edge count, mean degree | Ties = alters/2; mean degree | `density()`, degree fields, on a whole network | OK |
| Degree distribution from egos | `degree(0:20)`, stratified `by="Sex"`, rescaled to a population (`scaleto`) | `egoDegrees(e, by="sex", scaleto=1000, prob=true)` (a table; `plotFrequency` for the bars) | OK; rerun on real data 2026-12-25: `egoDegrees(e)` 57, 51, 30, 28, 18, ..., `by="Sex"` and `scaleto=100000` (27805, 24878, ...) equal R's |
| degreedist vs Bernoulli graph | Observed degrees against a same-density random graph (`brg=TRUE`) | `cugTest` compares measures with random graphs; no degree-distribution overlay | PARTIAL |
| Fit `ergm.ego(edges)` | ERGM from ego data via a pseudo-population; `ppopsize`/`popsize` | `ergmEgo(e, edges, popsize=, ppopsize=)` (`edges + degree(0) + nodematch(sex)` on 200 egos: 80 s) | OK; rerun on real data 2026-12-25 (faux.mesa.high): `edges` 0.698 (s.e. 0.076; R 0.701, 0.072), `ppopsize=1000` 0.6863 (R 0.6864) |
| MCMC diagnostics | Trace plots | `ergmDiagnostics(egofit)` | OK (re-audit 2026-12-25) |
| GOF model / degree | Compare model terms and the degree distribution with simulations | `ergmGOF(egofit)`: model statistics and degrees against the ego data, scaled to the pseudo-population | OK |
| `edges + degree(0)` and full model | `degree(0:1)`, `nodefactor(..., levels=-LARGEST)`, `nodematch` on Sex/Race/Grade | `ergmEgo(e, edges + degree([0, 1]) + nodefactor(race, levels=-LARGEST) + nodematch(sex))` (degree terms by MCMC) | OK; rerun on real data 2026-12-25: `edges + degree(0)`, `ppopsize=1000`: 1.173, 1.493 (R 1.170, 1.482; 141 s); the full 17-term mesa model within 0.25 s.e. of R (degree0 2.19 vs 2.10, nodematch.Grade 3.07 vs 3.06; 90 s) |
| Simulate, compare statistics | Simulate from the ego fit; compare term statistics; simulate at twice the population | `simulateERGM(egofit, count=, popsize=)`: a table of each draw's statistics, and the ego data's at that size; the network itself isn't drawn into the graph | OK |
| Whole-network ERGM on magnolia | `degree(0:3) + nodefactor(Race, levels=TRUE) + nodematch + absdiff(Grade)` | `ergm(...)` with those terms (`levels=true` works) once data are loaded | OK (rerun on real data 2026-12-25: `loadStatnetData("faux.magnolia.high")`, `ergm("degree([0, 1, 2, 3]) + nodefactor(Race, levels=true) + nodematch(Race) + nodefactor(Sex) + nodematch(Sex) + absdiff(Grade)", timeout=None)`, 201 s (R 70 s): within half an s.e. of R, e.g. degree0 1.11 vs 0.97, nodematch.Race 1.64 vs 1.68, absdiff.Grade -2.112 vs -2.112) |
| Ego census fit, compare | `ergm.ego` on all egos, compare coefficients and SEs with the network fit | `ergmEgo(egoSample(), ...)` against `ergm(...)` (equal for dyad-independent terms) | OK; rerun on real data 2026-12-25: `ergmEgo(e, ..., popsize=1461, ppopsize=1461)` (164 s) within 0.1 s.e. of ergm.ego (degree0 0.94 vs 0.95, absdiff.Grade -2.136 vs -2.113), but its s.e. are larger: nodefactor.Sex.M 0.071 (R 0.029), nodefactor.Race.NatAm 0.289 (R 0.155), nodematch.Race 0.137 (R 0.082). Fixed 2026-12-25: the ego sampling variance equals ergm.ego's (all 14 statistics' s.d. as R's `v`), and the census needs no special case (ergm.ego's survey variance isn't 0 either); the gap was the ERGM covariance, taken from the fit's last, short MCMC sample on the pseudo-population and then squared by the sandwich. It now comes from a chain run into the fitted model and sampled 4 times as sparsely, and with the triad proposal the s.e. are within MCMC error of R's: Sex.M 0.027 (R 0.029), NatAm 0.19 (0.15), nodematch.Race 0.092 (0.082), nodematch.Sex 0.059 (0.054), absdiff.Grade 0.073 (0.070); 219 s |
| Sampled egos (N, N/4) | Resample egos with replacement, refit, compare SEs | `ergmEgo(egoSample(50, replace=true, data=e), ...)` | OK |

---

#### 3. ERGM generating processes (ergmgp, with tsna and ndtv)

**Summary (re-audit 2026-12-25):** runs. `simulateEGP` writes the history as spells, and the tsna-style
analysis (checkpoint statistics, durations, reach, path trees, statistics over time) reads them. Rerun on
faux.desert.high 2026-12-25 (`loadStatnetData`): the workshop's ERGM doesn't converge without stochastic
approximation, and `simulateEGP` from a fit with a -inf coefficient makes no toggles.

**Datasets:**
- `flomarriage`: `makeFromGDF("florentine.gdf"); addNode("Pucci", wealth=3)` is R's 16 nodes and 20 ties.
- `faux.desert.high` (107 nodes, directed): not in GUESS (G12). `emon` (the Drabek et al. EMON networks,
  from R's network package): `cookbooks/data/emon.gdf` (2026-12-24), all seven, node field `network`.
- The 922-node synthetic bipartite network is made with `rgraph`: `makeRandomBipartite` covers it.

| step | what it does | GUESS | status |
|---|---|---|---|
| CTERGM on 10 nodes | Continuous-time simulation of tie toggles under `edges` for 100 time units | `simulateEGP(edges, coef=[-1], process="CTERGM", time=100, ranges=true)` (2026-12-25) | OK |
| CSTERGM formation/dissolution | Separable continuous-time process: formation `edges + nodematch(x)`, dissolution `edges + esp(0)`, given coefficients; plot | `simulateEGP(Form(edges + nodematch(x)) + Persist(edges + esp(0)), coef=[...], time=)` (2026-12-25; ergmgp's dissolution formula is `Persist`) | OK |
| Many trajectories, stats only | 100 runs; mean degree across runs; histogram | `simulateEGP(..., runs=100, save=false)`: a table with a block per run | OK (2026-12-25) |
| LERGM checkpoints, log time | 150-node `kstar(2) + nsp(1:2)` run with 12 log-spaced checkpoints, plotted as panels | `simulateEGP(..., checkpoints=12, logSpaced=true)` saves states sim1..sim12, `stateGallery` (2026-12-25; dependent terms recompute all change statistics per toggle, so long 150-node runs are slow) | OK |
| Change times and event history | Per-dyad last change time; a full toggle log | `simulateEGP(..., ranges=true)` writes every spell (`spellTable()`); last change = the latest onset or terminus | OK (2026-12-25) |
| networkDynamic output, slice at t | Result as spells; extract the network at time 2pi | `showTime(t)` over edge ranges, once a history exists | OK (given data) |
| Replay toggles to checkpoints | Apply event-history toggles to the start network (`ergm.godfather`) and plot 9 checkpoints | `makeSnapshots(step=)` over the spells, or `checkpoints=9` (2026-12-25) | OK |
| Stats at checkpoints | `summary(traj ~ edges + kstar(2) + esp(1:3) + gwdegree)` for each checkpoint | `ergmStats("edges + kstar(2) + esp([1,2,3]) + gwdegree(0.5)", states=["sim1", ...])`, or `monitor=` | OK (re-audit 2026-12-25) |
| Within/between-group edges over time | Track two statistics through every toggle; log-time line plot | `simulateEGP(..., monitor=nodematch(x), checkpoints=<events>, logSpaced=true, save=false)`, then `plotLine(..., logX=true)` | OK (re-audit 2026-12-25) |
| Tie durations | Spell durations with censoring; density plot | `simulateEGP(..., ranges=true)`, then `spellDurations("spells")` (censoring reported); `plotDensity` for the curve (2026-12-25) | OK (re-audit 2026-12-25) |
| Forward reachability | Whom vertex 1 can reach over a window via time-respecting paths over spells | `temporalReach(v, start=, end=, stepTime=)` over the spells | OK (re-audit 2026-12-25) |
| Reach distribution | Reach from random vertices at random start times; histogram | loop `temporalReach(v, start=t)` in Gython; `plotHistogram` | OK |
| Temporal path trees | `tPath` forward from 1; backward to 1 with "latest" departure | `temporalReach(v)` (`reached_by`), `temporalReach(v, backward=true)` (latest departure) | OK (re-audit 2026-12-25) |
| Transitivity over time | `tSnaStats(gtrans)` at unit intervals | `makeSnapshots(step=1)`, then `statsOverTime(states=true, measures=lambda: transitivity())` | OK (re-audit 2026-12-25) |
| Degree distribution over time | Per-slice degree; 9 histograms | `analyzeStates(degree)` + `plotHistogram` per state | OK (given states) |
| Animate (render.d3movie) | Animate the dynamic network, coloured by x | `showTime`/`morph`/`startMovie`, `exportHTML(states=...)` | OK (COSMETIC) |
| EGPHazard on flomarriage | Log-hazard of each dyad toggling under LERGM `edges + esp(0)`; top 10 | `egpHazard(edges + esp(0), coef=[...])`, fastest first (2026-12-25; equal to ergmgp's) | OK |
| Hazard heat-map plot | Colour dyads by hazard; draw the most likely new ties | `colorize` edges once the values exist; candidate (non-)ties need extra edges | COSMETIC (G10) |
| EGPRateEst | Expected time for 100 events / events in 10 units | `simulateEGP(..., events=100, runs=25, save=false)`, mean of the last rows' time (or `time=10`, mean of events) (2026-12-25) | OK (by hand) |
| Desert High ERGM | Directed: `mutual + absdiff + nodefactor(levels=-k) + nodematch(diff) + idegree(0:1) + odegree(0:1) + gwesp(0.1)` with stochastic-approximation control and `init=` | all terms and `init=` exist (no SA method); data: `loadStatnetData("faux.desert.high")` (2026-12-25) | PARTIAL (no SA method); rerun on real data 2026-12-25: the 30 statistics equal R's (439, 91, 181, ...). Started at R's `init` (log 0.038, zeros) it did not converge in 20 iterations (635 s; R's stochastic approximation 55 s); several estimates are near R's (mutual 1.70 vs 1.58, gwesp 0.859 vs 0.871, nodematch.grade.7 1.87 vs 1.63) but absdiff.grade -0.22 vs -0.52 (s.e. 0.10) and odegree0 2.26 vs 1.69. Without `init=` it refuses ("the MPLE doesn't exist (separation)"): R fixes nodefactor.race.A, nodematch.race.A and .B at -Inf and goes on; GUESS fixes only nodematch.race.A. Since 2026-12-25 GUESS fixes all three at -Inf too, but still refuses without `init=`: no B-H, B-O or H-O tie exists, so edges - nodefactor.race.B/H/O + nodematch.race.H/O - nodematch.race.W runs off (a combination of statistics at its bound, which R's per-statistic check doesn't catch either; R's MPLE of this model is also separated, "The MPLE does not exist!"). With R's `init=` (rerun 2026-12-25, 581 s) it still doesn't converge in 20 iterations (mutual 1.50, absdiff.grade -0.24, gwesp 0.83, odegree0 1.71; R 1.58, -0.52, 0.87, 1.69), now with the three -Inf terms; `simulateEGP` from that fit makes 3672 toggles in 12 months. With `interval=10000` as the workshop it ran over 20 minutes and was stopped |
| CDCSTERGM from an ERGM | Turn ERGM coefficients plus a dissolution rate into a continuous-time process; 12 months; movie | `simulateEGP(fit, duration=, time=12, checkpoints=12)` then `morph`/`startMovie` (2026-12-25) | OK (rerun on real data 2026-12-25: desert `edges + nodematch(grade)`, `duration=3.16`, 3369 toggles in 12 months). Fixed 2026-12-25: a -inf coefficient now forbids only the toggles that change its statistic (desert `edges + nodematch(race, diff=true)`: 3337 toggles), and a run where no dyad can toggle says so |
| BonPow over time | `bonpow` with negative exponent per quarter-month; per-node lines; lag-1 scatter and correlation; grade means | `powerCentrality(beta)` + `analyzeStates` + `plotTrajectory`/`plotScatter` (given states) | OK (given data) |
| Synthetic bipartite ERGM from target stats | Fit `edges + degree(0, by="sex")` to target statistics (survey estimates), not an observed network | bipartite `ergm(..., bipartite=)`, `target=` and `degree(0, by=sex)` (2026-12-25); not checked on the workshop's data | PARTIAL |
| Simulate start network | Draw a starting network from that fit | `simulateERGM(fit)` | OK |
| Bipartite CDCSTERGM, 24 months, movie | as above | `simulateEGP(fit, duration=, time=24, bipartite=kind)`: only ties between the sides (2026-12-25; ergmgp itself lists every pair) | OK |
| Mean outbreak size over time | sum of squared component sizes / n per month | `statsOverTime(states=[...], measures=lambda: sum(len(c)**2 for c in weakComponentClusters()) / len(g.nodes))` | OK (re-audit 2026-12-25) |
| EMON ERGM + GOF | `nodecov(CRS) + nodefactor(Type) + nodematch(Loc) + gwesp(0.75)`; GOF panels | `ergm(...)`, `ergmGOF(fit, chart=true)` (model, degree, ESP and distance panels; 2026-12-25); data in `emon.gdf` (2026-12-24) | OK |
| LERGM trajectories from empty | 25 runs of 150 events from the empty graph, 25 checkpoints; animate run 1; boxplots of statistics vs events | `t = simulateEGP(..., events=150, checkpoints=25, runs=25)` (run 1 saved as states), `plotBox(t, ["edges", ...], by="events")` (2026-12-25) | OK |

---

#### 4. Custom ERGM terms (ergm.userterms)

**Summary:** statnet's workshop has you write a new term's statistic and change statistic in C, compile it,
and use it in `ergm()`. GUESS: `registerTerm(name, stat, change=None)` in Python (2026-12-25).

| step | what it does | GUESS | status |
|---|---|---|---|
| Define and use your own term | Write a statistic (and its change statistic), register it under a name, use it in a formula | `registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())`, then `ergm(edges + mindegree(2))`; `change=` gives the change statistic, else it's found by toggling the tie (2026-12-25) | OK |

---

#### Gaps, ranked by how many workshop steps they block

As of the first audit (2026-12-24); the current ranking is at the top of this file.

Counts are the table rows above that cite the gap: rows marked BLOCKER / all rows citing it.

1. **G1: Valued ERGMs (ergm.count).** 11 BLOCKER / 12 rows (valued workshop). A `response=` edge field;
   reference measures (Binomial, Poisson, Geometric, DiscUnif); valued MCMC (proposals change a dyad's
   value); valued terms (`sum`, `nonzero`, `atleast`, `B()`, `form=`, `mutual(min)`, `transitiveweights`,
   `cyclicalweights`, `nodecovar`, the valued forms of nodematch/nodefactor/absdiffcat); valued simulation
   and GOF. Already plan step 3.
2. **G2: ERGM generating-process simulation (ergmgp).** 9 BLOCKER / 10 rows (ergmgp workshop). Simulators
   for continuous-time processes (LERGM, CTERGM, CSTERGM, CDCSTERGM; Butts 2023): each dyad waits an
   exponential time, with a rate from change statistics x coefficients. Also many trajectories, checkpoints
   and an event log. Write the result as edge ranges (`addRange`) so `showTime`, `temporalReach` and movies
   work. Builds on `Problem.change_one`: a new module plus one or two commands. The plan lists ergmgp as
   "Not planned"; move it in if these workshops matter.
3. **G4: Egocentric ERGM (ergm.ego).** Done 2026-12-25 (`egoSample`, `egoData`, `ergmEgo`). Was 7 BLOCKER / 11 rows (ego workshop). Ego/alter table input (two
   CSVs, or split from a whole network); ego-level statistics scaled to a population; `ergm.ego` (fit on
   a pseudo-population of size `ppopsize`, with the network-size offset); resampling egos; simulation at
   a given `popsize`. Already plan step 6.
4. **G3: Formula statistics and simulation from given coefficients.** 4 BLOCKER / 7 rows, in all three
   workshops. Add `ergmStats(formula)` (the statistics of the graph or of each saved state), and let
   `simulateERGM` take a `formula=` with `coef=`, a `count=` and stats-only output with `monitor=` terms.
   Small: `Problem.stats()` and `simulate()` already exist.
5. **G7: latentSpace extensions (latentnet).** 2 BLOCKER / 6 rows. Poisson and binomial families for
   valued ties; sender, receiver and sociality random effects; a Bayesian MCMC posterior with soft cluster
   memberships (the pies). Done 2026-12-25: `ergmm` (plan step 8).
6. **G10: Dyad hazards and rates (EGPHazard, EGPRateEst).** 2 BLOCKER / 3 rows. The hazard is cheap:
   per-dyad change statistics x coefficients from `Problem.change_all`, as a pair table or edge field.
   Rate estimation needs G2.
7. **G11: ERGM fitting options.** 1 BLOCKER / 3 rows. `target=` (fit to given statistics, using the
   target in place of the observed statistics in MCMC MLE); `degree(k, by=field)` (plan step 1 lists it
   as left out); `levels=-LARGEST` (a keyword in `_keep`); `init=`.
8. **G13: User-defined ERGM terms (ergm.userterms).** 1 BLOCKER / 1 row, but it is the whole workshop. A
   `registerTerm(name, stat, change=None)` that takes Python functions of the adjacency matrix, with the
   change statistic computed as stat(with tie) - stat(without) when none is given. Python speed is fine
   for teaching-sized networks. Today, `edgecov(matrix)` covers terms that don't depend on other ties.
9. **G8: Rank-order ERGMs (ergm.rank).** Done 2026-12-25. 1 BLOCKER / 1 row. The CompleteOrder reference,
   `rank.nonconformity` and `rank.deference`, and the Newcomb data. Needs G1's valued machinery first; low
   priority, as the plan says.
10. **G12: Workshop datasets.** 1 BLOCKER (Newcomb, with G8) / 8 rows, and every workshop needs one.
    Sampson (samplk1-3), newcomb, zach with `faction.id`/`role`, faux.mesa.high, faux.magnolia.high,
    faux.desert.high, emon, and flomarriage with Pucci (GUESS's florentine has 15 nodes). Either ship
    small derived files in cookbooks/data (check each source's terms) or read R .rda files (e.g. pyreadr)
    and turn `network` objects into graphs.
11. **G5: MCMC diagnostics.** 1 BLOCKER (with G1) / 4 rows; every model fit is followed by one. A trace
    and autocorrelation chart of the sampled statistics from the last MCMC iteration. Plan step 2.
12. **G9: Spell-based temporal measures (tsna).** 0 BLOCKER / 4 rows. Tie durations with censoring, from
    ranges; `temporalReach`/`temporalPath` over ranges, where a tie can be used throughout its interval,
    not only at point events; backward "latest" paths.
13. **G6: GOF on model terms.** 1 BLOCKER (with G1) / 3 rows. Add the fitted terms' own statistics as
    `ergmGOF` rows (statnet's GOF="model"); the simulations are already there.
14. **G14: Scalar measures over states.** 0 BLOCKER / 2 rows. Let `analyzeStates` or `statsOverTime`
    record commands that return a number (`transitivity`, the sum of squared component sizes) per state,
    and add global transitivity to `statsOverTime`.

### Audit C: temporal, TERGMs, relational events

Workshops: ndtv/tsna (temporal exploration), tergm, relevent, relevent in-silico experiments.
Checked against docs/API.md, py/guess/{ergm,relevents,temporalpaths,snaptime,states,ranges,gexf}.py
and live sessions (2026-12-24).

Status key: OK (a GUESS command does it) · PARTIAL (doable with a script or with options missing) ·
BLOCKER (a core step can't be done) · COSMETIC (R plumbing or plot styling).

#### What GUESS had for time (verified 2026-12-24; much has landed since, see the rows)

- **Spells:** `addRange(obj, (lo, hi))` gives inclusive closed intervals and several per element. networkDynamic uses half-open [onset, terminus). `showTime(t)`, `statsOverTime()` and `slidingWindow(width=)` read ranges.
- **Snapshots:** `saveState`, `loadState`, `morph`, `layoutStates`, `stateGallery` (the filmstrip), `exportHTML(states=True)` (an animated HTML player) and `startMovie` (WebM only).
- **From time fields:** `makeSnapshots(time, step, window)` needs an edge or node time field and does not read ranges. `revealUpTo` and `showTime(t, field, window)` also work from fields.
- **Point-event paths:** `temporalReach`, `temporalPath` and `temporalCentrality` treat each edge as an event at one time, from an edge field. They don't read ranges or spells.
- **Models:** `tergm(form, persist, states)` (CMLE-style STERGM, Form and Persist only), `simulateERGM(tergmFit)` (one step) and `relationalEvents` (ordinal conditional logit, five endogenous terms plus covariates, no simulation). Since plan step 4b (2026-12-24): relevent's terms, the temporal likelihood, diagnostics, `simulateEvents` and `pShiftCount`; the relevent tables below are updated.
- **Loading:** `makeFromPajek` reads Pajek time intervals into ranges. GEXF spells are ignored (gexf.py: "Dynamic content ... is ignored"). R `.RData` files can't be read.
- **Bug found (verified in a session):** a state saved after `showTime(t)` or by `makeSnapshots` keeps the hidden edges. `tergm` and `tieChange` then count those edges as present. In the session, makeSnapshots with `window=1` gave "0 formed, 0 dissolved, 31 kept", and tergm gave Form/Persist estimates of about ±29 with SE 31000. Building each wave with `remove()` and then `saveState` gives correct fits.

---

#### 1. ndtv / tsna workshop (temporal network exploration and animation)

Summary: the static parts, snapshots and animation are well covered by states, morph and the filmstrip. Re-audit 2026-12-25: the tsna-style analysis (slicing spells, durations, spell timelines, statistics over time, forward reachable sets) now runs. Left: two datasets (short.stergm.sim, msm.sim; cls33 and windsurfers load with `loadStatnetData` since 2026-12-25), a spell-table/wave loader and time-varying attributes, the proximity timeline, and diffusion over time-varying contacts.

Datasets:

| Dataset | In GUESS? | Source |
|---|---|---|
| short.stergm.sim (16 nodes, 25 steps, simulated) | no | networkDynamic package |
| wheel (toy) | build by script | — |
| McFarland cls33_10_16_96 (classroom, edge and vertex spells plus TEAs) | `loadStatnetData("cls33_10_16_96")` (2026-12-25) | networkDynamic |
| windsurfers (vertex spells, 31 days) | `loadStatnetData("windsurfers")`; daily panels `loadStatnetData("beach")` (2026-12-25) | networkDynamic |
| msm.sim (large simulated) | no | networkDynamic |
| Harry Potter support (6 adjacency matrices plus attributes) | loadable | zip at stats.ox.ac.uk/~snijders/siena; `makeFromMatrix` reads each wave, but the waves must then be combined into states by script |
| Pajek Time.net | loadable | vlado.fmf.uni-lj.si; `download` then `makeFromPajek` |
| flobusiness | `florentine-business.gdf` (2026-12-24) | ergm package |

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | Quick tour: load a sample dynamic network | no short.stergm.sim; a look-alike: `makeFromGDF("florentine-business.gdf")`, then `simulateTERGM(Form(...) + Persist(...), coef=, steps=25, ranges=true)` (statnet's is a flobusiness STERGM simulation) | PARTIAL (data) |
| 2 | Play it as an animation (render.animation / d3movie) | `layoutStates()`, then `morph` through states or `exportHTML(states=True)` | OK (once states exist) |
| 3 | Filmstrip of slices | `stateGallery()` | OK |
| 4 | Time prism (slices stacked in 3D) | — | COSMETIC |
| 5 | Timeline of vertex and edge spells | `plotSpells("both")` | OK (2026-12-24) |
| 6 | Proximity timeline (nodes as lines whose vertical distance tracks graph distance over time) | — | PARTIAL: no equivalent |
| 7 | Spell table (onset, terminus, tail, head, duration) | `spellTable() >> table` (onset, terminus, from, to, duration, censoring) | OK (2026-12-24) |
| 8 | Edges forming per step (tEdgeFormation), plotted | `tieChange(t, t+1)` in a loop over states; `ergmStats("Form(edges)", states=)` is refused. Bug (re-audit 2026-12-25): on states made by `makeSnapshots` from ranges, `tieChange` counts no dissolutions | PARTIAL (a loop; gap 29) |
| 9 | Transitivity over time (tSnaStats 'gtrans') | `makeSnapshots(step=1)`, then `statsOverTime(states=true, measures=lambda: transitivity(directed=true))` (blank where there are no two-paths; sna's gtrans gives 1) | OK (2026-12-24) |
| 10 | Forward path from v13 with a step time of 1 (tPath) and plotPaths | `temporalReach(v13, stepTime=1)` over ranges (`arrival`, `reached_by`); colour by `arrival` | OK (2026-12-24) |
| 11 | Build a network with edge spells (wheel) | `addEdge` plus `addRange(e, (1, 11))` | OK (closed intervals, not half-open) |
| 12 | Extract the network at a time or over an interval | `showTime(t)`; `slidingWindow(width=, start=)` | OK |
| 13 | Label edges with their spells | `getRange(e)` into a label field | OK |
| 14 | Build a dynamic network from a list of matrices (t0, t1, t2) | `makeFromWaves(["t0.csv", "t1.csv", "t2.csv"])` (files or saved states; wave k is the spell [k, k + 1), as networkDynamic) (2026-12-25) | OK |
| 15 | Build one from a spell table (onset, terminus, tail, head) | `makeFromSpells("edge_spells.csv")` (2026-12-25) | OK |
| 16 | compute.animation with slice.par (interval, aggregate.dur, rule) | `makeSnapshots(step=, window=, rule="any"/"all", start=, end=)` over ranges | OK (2026-12-24; earliest/latest pick timed values since 2026-12-25) |
| 17 | Read the computed coordinates at a time | `loadState(t)`, then `n.x`/`n.y`, or `x[state]` | OK |
| 18 | Tween frames and render options | `morph(duration=)` | OK |
| 19 | Layout algorithm for the animation (Kamada-Kawai, MDSJ, Graphviz dot/neato, fixed coordinates) | `layoutStates(layout=kkLayout)` runs any layout in each state, from the last positions (2026-12-25); `revealUpTo` gives fixed coordinates | OK |
| 20 | Timeline with different aggregation windows; edge count active per slice | `makeSnapshots(step=, window=)`, then `statsOverTime(states=true, measures="edges")` | OK (2026-12-24) |
| 21 | tErgmStats('edges', time.interval, aggregate.dur) | `makeSnapshots(step=, window=)`, then `statsOverTime(states=true, measures="edges + mutual")` (a formula, counted by ergmStats) | OK (2026-12-24) |
| 22 | McFarland: 2.5-min slices, meandeg over time, three aggregation choices | `loadStatnetData("cls33_10_16_96")` (edge and vertex spells as ranges, 2026-12-25); mean degree = 2·edges/nodes from statsOverTime | OK (rerun on real data 2026-12-25): `makeSnapshots(step=2.5, window=2.5, start=0, end=50, rule="latest")` (and `step=1, window=5` and `step=1`), then `statsOverTime(states=names, measures="edges")`: R's `meandeg` on this directed network is edges/20 at every slice of all three slicings (2.5, 0.75, 2.45, ...; 2.8, 2.7, 2.05, ...; 0.95 at minute 21). GUESS has no `meandeg` term, and `statsOverTime`'s density ignores direction |
| 23 | Triad census over time slices | `statsOverTime(states=true, measures=lambda: triadCensus(show=false))` | OK (2026-12-24); rerun on real data 2026-12-25 (cls33, `makeSnapshots(step=5, window=5, start=0, end=21)`): all 16 types at 0, 5, 10, 15, 20 equal tsna's |
| 24 | pShiftCount (participation-shift census) | `pShiftCount("order")` (13 types) | OK since 2026-12-25 (see the end); before, PARTIAL on the real data: on cls33 (events from `spellTable()` onsets) GUESS counts AB-BA 247 (as R) but AB-AY 210 (R 29), AB-XY 166 (155), AB-BY 47 (45), and none of R's A0-* and AB-X0/AB-A0/AB-B0 (3, 2, 5, 4, 1, 2); 688 shifts against R's 508. 180 events share an onset (a teacher speaking to 19 at minute 21): tsna appears to treat same-time events from one sender together, GUESS one by one. Fixed 2026-12-25: as tsna's documentation says, a sender's events with the same onset (and terminus, a fourth column) are one event to the group; cls33's 13 counts now equal R's (247, 2, 45, 3, 2, 5, 4, 7, 8, 155, 0, 1, 29: 508 shifts). The WTC counts are unchanged; the cookbook's simulated email log changes slightly (AB-BA 283 to 281: two emails from one sender on one day) |
| 25 | edgeDuration, tiedDuration and vertexDuration (spells vs edges, counts, histograms) | `spellDurations("edges"/"spells"/"dyads"/"ties"/"nodes", counts=)` | OK (2026-12-24); rerun on real data 2026-12-25 (cls33): every spell is an instant (0, as R) and `counts=true` gives R's table (1: 28, 2: 17, ..., 15: 1) |
| 26 | tPath from v13: plot the path tree and the transmission timeline | `temporalReach(v13)`, then `plotTransmission()`; tree with `reached_by` and `dotLayout` | OK (2026-12-24; the tree by hand) |
| 27 | tReach: fraction of nodes reachable | `temporalCentrality()` over ranges → `temporal_reach` (+ 1 for tReach, which counts the node itself) | OK (2026-12-24) |
| 28 | Save the movie as mp4, GIF or LaTeX; d3 options | `startMovie(fps, "m.gif")` or `"m.mp4"` (MP4 where the browser records it; 2026-12-25), `exportHTML(states=True)` | OK (no LaTeX) |
| 29 | Windsurfers: vertex spells, network size per day, daily density, 1- and 7-day aggregations | node `addRange`, `makeSnapshots(step=1, window=7)`, `statsOverTime(states=true, measures=["nodes", "density"])`; data: `loadStatnetData("windsurfers")` (95 nodes, spells as ranges, 2026-12-25) | OK (rerun on real data 2026-12-25): `makeSnapshots(step=1, window=1, start=1, end=33, rule="earliest")`: nodes per day 14, 23, 22, 13, ... equal `network.size.active` for days 1-32; edges and density per day equal `tErgmStats`/`tSnaStats(gden)` (GUESS gives density 0 for the empty day 24, R NA); `spellDurations("nodes")` mean 4.947 (as R) |
| 30 | vertexDuration histogram | `spellDurations("nodes")` | OK (2026-12-24) |
| 31 | Time-varying attributes (activate.edge/vertex.attribute, when.*.attrs.match) | `addTimed(v, "status", value, (lo, hi))`, `getTimed`; `showTime`/`makeSnapshots` set the values; no "when does x match" query | OK (2026-12-25; match networkDynamic) but the query |
| 32 | Size, colour or width by a TEA in the animation | set fields per state, then `morph` | OK (per state) |
| 33 | Styling computed per slice (e.g. betweenness per slice) | `analyzeStates(betweenness)`, then size by it per state | OK |
| 34 | Edge-age colour effect | script per state | COSMETIC |
| 35 | Collapse to an aggregate network with activity.duration as weight | `spellDurations("edges", start=, end=)` stores `edge_duration` (time on in the window) | OK (2026-12-24) |
| 36 | Layout with edge weights as similarity or as distance | `layoutStates(weight=w)` (lengths) or `weight=w, similarity=true` (2026-12-25) | OK |
| 37 | msm.sim: extract one time point, MDS layout, filmstrip of a large network | data missing; `pivotMDSLayout`, `stateGallery` | BLOCKER (data) |
| 38 | Harry Potter: download a zip, read 6 matrices, names, attributes, set obs period, animate with shape and colour by attribute | `download` + `makeFromMatrix` for each wave; zip members (`makeFromFile(member=)`?); no "matrices → states" loader | PARTIAL |
| 39 | McFarland from TSV vertex and edge spells with TEAs (weight, interaction_type) | `makeFromSpells("edges.tsv", "vertices.tsv")`: extra columns become time-varying values (2026-12-25) | OK (given data) |
| 40 | Aggregate edge colour and width from TEAs over an interval | script | PARTIAL |
| 41 | Read Pajek Time.net into a dynamic network | `makeFromPajek(download(url))` gives ranges | OK |
| 42 | Fit a STERGM with EGMME on flobusiness, simulate 25 slices, plot stats, animate with show.stats | `tergm(..., estimate="EGMME", targets=)`, `simulateTERGM(fit, steps=25, monitor=)` (2026-12-25); no live statistics overlay | PARTIAL |
| 43 | Rumour spreading over the windsurfers' time-varying contacts (custom loop with probability p) | `spread()` runs on a static graph only; a Python loop over `showTime` slices with fields works | PARTIAL; rerun on real data 2026-12-25: the deterministic bound works on windsurfers: `temporalReach(g.nodes["1"], start=1, end=8, stepTime=1)` reaches 45 others (tsna `tPath(..., graph.step.time=1)` 46 with itself), and `temporalCentrality(start=1, end=8, stepTime=1)` mean 13.6 (`tReach` 14.57 counting itself) |
| 44 | Transmission tree: build it, dot layout, morph from the aggregate network to the tree | `temporalReach` → `reached_by`; `dotLayout`; two `saveState`s plus `morph` | PARTIAL (the deterministic reach, not a stochastic tree) |
| 45 | Colours with transparency, backgrounds | built in | OK |

#### 2. tergm workshop (TERGMs: Form, Persist, Diss, Cross, Change)

Summary (re-audit 2026-12-25): runs end to end on `sampson.gdf` and `florentine-business.gdf`; the CMLE fits match R's tergm. Left: short.stergm.sim (a simulated look-alike is possible; moodyContactSim loads with `loadStatnetData` since 2026-12-25), a proximity timeline, a statistics overlay in animations, FRS trees drawn by hand, and the `tieChange` bug on range snapshots (gap 29).

Datasets:

| Dataset | In GUESS? | Source |
|---|---|---|
| samplk1/2/3 (Sampson monks, 18 nodes, 3 directed waves) | `sampson.gdf` (`like1`-`like3`) | ergm package; Sampson 1968 |
| moodyContactSim | `loadStatnetData("moodyContactSim")` (2026-12-25) | tsna |
| short.stergm.sim | no | networkDynamic |
| flobusiness plus `wealth` | `florentine-business.gdf` (2026-12-24) | ergm package |

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | Load 3 Sampson waves and combine them into one dynamic network | `makeFromGDF("sampson.gdf")`, `addRange(e, (k - 1, k))` for each wave k where `like<k>`, then `makeSnapshots(step=1, start=0, end=3)` (states 0, 1, 2) | OK (re-audit 2026-12-25; a loop, no wave loader) |
| 2 | Extract the network at each time and plot the 3 waves plus the collapsed network | `stateGallery()`, `sideBySide`; collapsed = union graph | OK |
| 3 | Degree per wave (tSnaStats degree) | `analyzeStates(degree)` + `plotTrajectory` | OK |
| 4 | summary(net ~ edges + triangle) and tErgmStats over waves | `ergmStats("edges + triangle")`, `ergmStats(..., states=["0", "1", "2"])` (55, 57, 56 edges) | OK (re-audit 2026-12-25) |
| 5 | Forward reachable set from v1 (tPath fwd), plot, overlay on the collapsed network | ranges per wave (`addRange(e, (k - 1, k))`), `temporalReach(v1)`; colour by `arrival` | OK (2026-12-24; on Sampson's waves the tdist and previous vectors equal tsna's) |
| 6 | moodyContactSim: FRS from v1 and v10, overlay both | `loadStatnetData("moodyContactSim")` (2026-12-25); then as 5 | OK (rerun on real data 2026-12-25): `temporalReach(v)` from v1 and v10: `arrival` minus the first onset (40) equals tsna's `tdist` at every node, `reached_by` its `previous`, FRS sizes 10 and 16; `temporalCentrality()` `temporal_reach` + 1 equals `tReach` for all 16 nodes |
| 7 | FRS as a hierarchical tree (Graphviz dot) | `reached_by` → tree graph, then `dotLayout` | PARTIAL |
| 8 | Spell durations vs edge durations (edgeDuration, subject = spells or edges) | `spellDurations("spells")`, `spellDurations("edges")` | OK (2026-12-24) |
| 9 | Animate short.stergm.sim; proximity timeline | `morph`/`exportHTML(states=True)`; no proximity timeline | PARTIAL |
| 10 | NetSeries (panel container) | states | OK |
| 11 | Draw a cyclical and a transitive triad with fixed coordinates | `addNode` with x and y set | OK |
| 12 | Form(edges+mutual+cyclicalties+transitiveties) + Persist(same), CMLE | `tergm("Form(edges + mutual + cyclicalties + transitiveties) + Persist(...)", states=["0", "1", "2"])`: within MCMC error of R (Form edges -3.47 vs -3.47, Persist transitiveties 0.47 vs 0.51) | OK (re-audit 2026-12-25) |
| 13 | Cross(...) + Change(...) CMLE | `tergm(Cross(...) + Change(...), states=[...])` | OK (2026-12-24) |
| 14 | EGMME: fit Form(edges+gwesp) + Persist(offset(edges)) from one cross-section, with targets and an SA progress plot | `tergm(Form(edges + gwesp(0.5)) + Persist(offset(edges)), estimate="EGMME", targets=edges + gwesp(0.5), offsetCoef=[2.2])` (2026-12-25); `fit.trace` (a row per iteration) for the progress plot, `ergmDiagnostics(fit)` for the final run; `gwesp(0)` is refused (decay above 0) | OK |
| 15 | mcmc.diagnostics plots | `ergmDiagnostics(tergmFit)` | OK (re-audit 2026-12-25) |
| 16 | simulate(egmme.fit, time.slices = 1000) | `simulateTERGM(fit, steps=1000, ranges=true)` (about 20 s on 18 nodes) | OK (2026-12-25) |
| 17 | Animate 25 slices with show.stats and vertex size by log(wealth) | states + `morph`, size from a `log(wealth)` field (`florentine-business.gdf`); no live statistics overlay | PARTIAL (overlay) |
| 18 | Compare target statistics with the simulated mean; plot the statistics over time | `simulateTERGM(..., monitor=)` table, then `plotLine` | OK (2026-12-24) |
| 19 | Mean duration from the simulated spells (direct vs edgeDuration) | `simulateTERGM(..., ranges=true)`, then `spellDurations("spells")` | OK (2026-12-24) |
| 20 | Get the formation coefficients from an ERGM fit, adjust them by −log(100) | `ergm(...)` then `fit.coef` | OK |
| 21 | Simulate 10,000 slices from a formula with user coefficients, Form+Persist vs Form+Diss | `simulateTERGM(Form(...) + Diss(...), coef=[...], steps=, monitor=)` (slow at 10,000) | OK (2026-12-24) |
| 22 | Compare equilibrium statistics and durations, Persist vs Diss | statistics from 21; durations from `ranges=true` and `spellDurations` | OK (2026-12-24) |
| 23 | Formation, dissolution and edge counts between two waves (tEdgeFormation/Dissolution) | `tieChange("w1","w2")` | OK with states built by removal; wrong on `makeSnapshots` states from ranges (gap 29) |
| 24 | Hand-computed form/diss/cross/change probabilities (xor network, dyad count) | from the `tieChange` counts plus n(n−1) | OK (arithmetic) |
| 25 | Form(~edges) CMLE fit | `tergm(Form(edges), states=[...])` | OK (2026-12-24) |
| 26 | Simulate 1000 steps from the form fit, monitor edges, line plot against the target | `simulateTERGM(fit, steps=1000, monitor=edges)` from the graph (`loadState` the start) + `plotLine` | OK (2026-12-24) |
| 27 | Diss(~edges) fit and simulation | `tergm(Diss(edges), ...)`, `simulateTERGM` | OK (2026-12-24) |
| 28 | Cross(~edges) fit and simulation | `tergm(Cross(edges), ...)` (pooled over waves 2..T), `simulateTERGM` | OK (2026-12-24) |
| 29 | Change(~edges) fit and simulation | `tergm(Change(edges), ...)`, `simulateTERGM` | OK (2026-12-24) |
| 30 | exp(coef) vs hand-computed odds; table of equilibrium edge counts | `fit.coef` plus arithmetic | OK |
| 31 | short.stergm.sim: FRS from every node (16×16 tdist matrix), FRS sizes, distinct times | `temporalCentrality()` for the sizes; the matrix from `temporalReach(v)` in a loop (`arrival`) | OK (2026-12-24; data missing) |
| 32 | Networks at key times with fixed coordinates | `showTime(t)` (positions fixed) or `sideBySide` | OK |
| 33 | Minimum and maximum FRS arrival per node | from the loop in 31 | OK (2026-12-24) |
| 34 | Plot the 3 distinct FRS trees, overlay with colours on the collapsed network | colour by `arrival`/`reached_by` per source; one overlay at a time | PARTIAL |

#### 3. relevent workshop (relational event models)

Summary: GUESS's `relationalEvents` fits an ordinal REM with inertia, reciprocity, senderOut, receiverIn and transitivity, plus static node covariates. The workshop's model ladder uses terms GUESS doesn't have:

- participation shifts (AB-BA, AB-BY, AB-AY);
- recency (RRecSnd, RSndSnd);
- NTDegRec;
- CovInt, and CovSnd/CovRec chosen separately.

It also needs things GUESS lacks entirely: the timed (interval) likelihood, BIC/AICc, residuals and ranks, simulation from a fit or from user coefficients, and time-varying covariates.

Update (2026-12-24, STATNET_PLAN step 4b): all of these but time-varying covariates are built; the table shows what is left.

Datasets:

| Dataset | In GUESS? | Source |
|---|---|---|
| WTCPoliceCalls (37 nodes, 481 events) and WTCPoliceIsICR | `wtc-police-calls.gdf` (2026-12-24; `order`, `icr`) | workshop `relevent_workshop.RData`; Butts, Petrescu-Prahova and Cross 2007 |
| Class (20 people, 691 events, timed) and ClassIsFemale, ClassIsTeacher, ClassIntercept | `mcfarland-classroom.gdf` (2026-12-24; `minute`, `teacher`, `female`, end 50.92) | same RData; Bender-deMoll and McFarland 2006 |

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | Load the event lists and covariates | `makeFromGDF("wtc-police-calls.gdf")`, `makeFromGDF("mcfarland-classroom.gdf")` | OK (2026-12-24). The classroom model matches R to 4 decimals; WTC too with `nodes="all"` (2026-12-25: all 37 in the risk set, as rem.dyad's n=37; by default the risk set is the 35 people in some call) |
| 2 | Event list → valued sociomatrix; plot with width by count and colour by ICR | `makeFromCSV` with events as edges, `simplify(combine="sum")`, `colorize` | OK |
| 3 | Model 1: CovInt(ICR), one coefficient on sender + receiver ICR | `stats=["CovInt(icr)"]` | OK |
| 4 | Model 2: CovSnd + CovRec (ICR); BIC comparison | `stats=["CovSnd(icr)", "CovRec(icr)"]`; `fit["bic"]` | OK |
| 5 | Wald test of equal coefficients from the covariance matrix | `fit["cov"]` and Python for the Wald test | OK |
| 6 | Model 3: + PSAB-BA (participation shift: B answers A right away) | `"PSAB-BA"` | OK |
| 7 | Model 4: + PSAB-BY, PSAB-AY | `"PSAB-BY"`, `"PSAB-AY"` | OK |
| 8 | Model 5: + RRecSnd, RSndSnd (recency) | `"RRecSnd"`, `"RSndSnd"` | OK |
| 9 | Model 6: + NTDegRec (normalised received degree) | `"NTDegRec"` | OK |
| 10 | Deviance residuals, hist, compare with the null; surprising events | `fit["residuals"]`, `plotHistogram` | OK |
| 11 | Surprising events as a network, overlaid with colour by share surprising | edges of the surprising events by hand from `fit["residuals"]` | PARTIAL |
| 12 | Observed rank of each event; ECDF "classification accuracy"; predicted.match (sender and receiver right) | `fit["ranks"]`, `fit["match"]`, `fit["predicted"]`; ECDF by hand | OK |
| 13 | simulate(fit) a new event sequence | `simulateEvents(fit)` | OK |
| 14 | Knock-out experiment: simulate with AB-BA = 0, 6 reps, correlation of betweenness with ICR, boxplot | `simulateEvents(fit, coef={"PSAB-BA": 0})`; graph from the list by hand; `plotBox` (2026-12-25) | PARTIAL (graph by hand) |
| 15 | Class: timed (interval) REM with an intercept, CovSnd (ordinal = FALSE) | `ordinal=False` with `"intercept"`, `"CovSnd(x)"`, `end=` | OK |
| 16 | Events per minute vs 20·19·exp(coef) | from the intercept and `exp` | OK |
| 17 | Class models 2–6: sender and receiver covariates chosen separately, + recency + P-shifts, AICc | CovSnd/CovRec apart, recency, P-shifts, `fit["aicc"]` | OK |
| 18 | Waiting-time interpretations from the coefficients (1/rate) | from the coefficients | OK |
| 19 | Class residuals, ranks, predicted.match, surprising-event network | as 10–12 | OK |
| 20 | Simulate Class; "anarchy" counterfactual (teacher covariate zeroed); plot 3 networks; degree densities | `simulateEvents` after setting the teacher field to 0; `plotDensity` of the degrees (2026-12-25) | OK |
| 21 | Model skeleton with no data (rem.dyad(NULL)), simulate 100 events with chosen coefficients, edgewise reciprocity | `simulateEvents([terms], coef=[...], events=100)` | OK |
| 22 | Time-varying covariate (100×10×1 array), simulate, plot inter-event times with a smoother | no time-varying covariates (a field changed between `simulateEvents(prefix=)` calls comes close) | BLOCKER |

#### 4. relevent in-silico experiments workshop

Summary: this workshop is almost entirely "fit a REM, then simulate under altered coefficients or covariates, replicated". Without REM simulation (plus the missing terms above), every experiment is blocked. (Built 2026-12-24 as `simulateEvents`; left: the data and time-varying covariates; box plots since 2026-12-25.) The replication loops, betweenness/degree correlations and t-tests are easy in Python inside GUESS.

Datasets: the same WTC and Class data, from `in_silico_experiments_tutorial.RData`; in GUESS as `wtc-police-calls.gdf` and `mcfarland-classroom.gdf`.

| step | what it does | GUESS | status |
|---|---|---|---|
| 1 | Load events and covariates; plot the valued networks | `makeFromGDF("wtc-police-calls.gdf")`, `makeFromGDF("mcfarland-classroom.gdf")`, `simplify` + `colorize` | OK (re-audit 2026-12-25) |
| 2 | Fit the full WTC model (CovInt, 3 P-shifts, 2 recency terms, NTDegRec) | `relationalEvents(order, stats=["CovInt(icr)", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", "RSndSnd", "NTDegRec"], nodes="all")`: R's wtcfit6 (BIC 2319.49) | OK |
| 3 | Rank histogram, ECDF, predicted.match | `fit["ranks"]`, `fit["match"]` | OK |
| 4 | Fit the full Class model (timed; CovSnd/CovRec; recency; P-shifts) | `ordinal=False` and the terms | OK |
| 5 | Class ranks, ECDF, predicted.match | as 3 | OK |
| 6 | Simulate from the WTC fit | `simulateEvents(fit)` | OK |
| 7 | Knock-out: 25 reps × {ICR-only, full, AB-BA = 0}; betweenness–ICR correlation; boxplot; t-tests | simulation; graph from the list by hand; `plotBox` (2026-12-25); t-tests via numpy | PARTIAL (graph by hand) |
| 8 | Knock-up/down: AB-BA × 1.5^(−3..3), 25 reps | `coef={"PSAB-BA": b * 1.5**k}` | OK |
| 9 | Communication volume by role and gender, observed vs 25 simulated (boxplot + points) | simulation; `plotBox(..., observed=)` (2026-12-25) | OK |
| 10 | Treatment sweep: add a gender contrast term with coefficients −2..2, mean volumes, line plot | a term in the list with `coef=` | OK |
| 11 | Anarchy counterfactual; 3 network plots; degree density | simulation; `plotDensity` (2026-12-25) | OK |
| 12 | Vary the number of ICRs (covariate intervention), share of degree held by ICRs | change the `icr` field, then `simulateEvents` | OK |
| 13 | Teacher removal: simulate the second half conditional on the observed first 25 minutes (edgelist = prefix), coefficient −50 for the removed teacher | `simulateEvents(fit, prefix=first25, until=...)` with the teacher's coefficient −50 | OK |
| 14 | Model skeleton + simulate with chosen coefficients | `simulateEvents([terms], coef=...)` | OK |
| 15 | Time-varying covariate simulation; inter-event time plot | no time-varying covariates | BLOCKER |

---

#### Deduplicated gaps, ranked by the number of workshop steps they block or hamper

As of the first audit (2026-12-24); the current ranking is at the top of this file.

Each count is the number of steps above (BLOCKER or PARTIAL) where the gap is a cause. One step can count toward several gaps.

| # | Gap | Steps | Kind | What building it would take |
|---|---|---|---|---|
| 1 | **REM simulation** (done 2026-12-24, plan step 4b) (from a fit, from user coefficients or a skeleton, with new covariates, conditional on an observed prefix) | 20 | BLOCKER | A sampler for the next event: draw a pair ∝ exp(b·x), plus an exponential waiting time when timed; update the endogenous statistics incrementally (reuse `endogenous()`); return an event list or new edges with a time field. Options: `coef=`, `covariates=`, `prefix=`, `nsim=`. |
| 2 | **REM terms** (done 2026-12-24, plan step 4b): participation shifts AB-BA/AB-BY/AB-AY, recency RRecSnd/RSndSnd, NTDegRec, CovInt, sender-only and receiver-only covariates, fixed-coefficient (offset) terms | 14 | BLOCKER | Add statistics to `endogenous()`: last-event state for P-shifts, recency ranks per sender, normalised degree. Covariates as `{"sender": [...], "receiver": [...], "either": [...]}`. Write from Butts 2008 and Gibson 2003. |
| 3 | **ERGM statistics without fitting** (`summary(formula)`, `tErgmStats` over states/time, monitored statistics during simulation, `show.stats` in animations) | 12 | PARTIAL/BLOCKER | Expose the term parser's `stats(y)` as `ergmStats(formula, states=)` returning a row per state; have simulation record them. |
| 4 | **Multi-step TERGM simulation** (done 2026-12-24 with spells: `simulateTERGM(..., ranges=true)`) (time.slices = N, monitor, nw.start, output saved as states or spells; simulate from a formula with user coefficients) | 11 | BLOCKER | A loop around the existing one-step `simulate` inside ergm.py (no per-step Python graph edits), recording toggles as spells/ranges or states, with `coef=` to skip fitting. |
| 5 | **REM diagnostics and likelihood options** (done 2026-12-24, plan step 4b): timed (interval) likelihood with an intercept, BIC/AICc, the covariance matrix, deviance residuals, observed ranks, predicted.match | 11 | BLOCKER | Timed likelihood = conditional logit + exponential waiting-time term (Butts 2008, eq. for interval data). Residuals and ranks fall out of the per-event probabilities already computed in `conditional_logit`. |
| 6 | **Spell durations** (done 2026-12-24: `spellDurations`, `spellTable`) (edgeDuration by spells or edges, tiedDuration, vertexDuration, aggregate activity.duration) | 9 | PARTIAL | A small command over `addRange` ranges: per-edge, per-spell and per-node durations with censoring at the observation window, as a table plus histogram. |
| 7 | **Dynamic-network import** (list of networks → states; spell tables onset/terminus/tail/head; vertex spells; TEA columns; GEXF spells; RData) | 9 | PARTIAL | `makeFromSpells(edges.csv, nodes.csv)` → `addRange`; `makeStates([files])` building each wave by removal; read GEXF `<spells>` and `start`/`end`. RData probably via a converter script, not in-app. |
| 8 | **Temporal paths on spell (interval) data** (done 2026-12-24: `temporalReach(v, stepTime=, backward=)` over ranges) (tPath/tReach with graph.step.time on ranges; FRS matrix for all nodes; plotPaths overlay) | 9 | PARTIAL | Let `events_of()` read ranges: an edge is usable at any t in its spell, with a step-time cost per hop. Add `temporalReach(all=True)` returning the tdist matrix. |
| 9 | **Slicing spell data** (done 2026-12-24: `makeSnapshots(step=, window=, rule=)` over ranges) (makeSnapshots from ranges with interval, aggregate.dur and rule earliest/latest; windowed stats over ranges) | 8 | PARTIAL | `makeSnapshots()` with no field reads ranges: state t contains the elements whose range overlaps [t, t + window); rule picks attribute values. |
| 10 | **States from `showTime`/`makeSnapshots` keep hidden edges, so `tergm` and `tieChange` count them** (bug) | 6 | BUG | In `tergm`/`tieChange` (and anything else reading `state.edges`), skip elements saved as hidden, or make `makeSnapshots` store absence. A one-line filter plus a test. |
| 11 | **tergm operators**: Diss, Cross, Change, Form-only/Persist-only fits | 8 | BLOCKER/PARTIAL | Generalise `tergm` to `tergm("Form(...) + Persist(...)")` formula parsing. Diss = negated Persist; Cross = pooled ergm on waves 2..T; Change = ergm on xor(y0, y1) with y0 fixed. Each is a `Problem` with a different free set and y. |
| 12 | **Timeline charts** (done 2026-12-24 but the proximity timeline and the time prism: `plotSpells`, `plotTransmission`) (spell timeline, proximity timeline, transmission timeline, time prism) | 9 | PARTIAL/COSMETIC | DYNAMIC_PLAN item 9 (event timeline); proximity timeline = 1-D MDS per slice joined as lines; transmission timeline = `plotScatter(arrival, generation)` from `temporalReach`. |
| 13 | **EGMME + offset coefficients** (done 2026-12-25: `tergm(..., estimate="EGMME", targets=, target=)`, `fit.trace`) (fit dynamic parameters from one cross-section to target statistics; MCMC/SA diagnostics plots) | 4 | BLOCKER | Stochastic approximation over the multi-step simulator (gap 4). `offset()` is already planned in STATNET_PLAN step 2. Diagnostics: trace chart of simulated statistics. |
| 14 | **Time-varying attributes** (TEAs on single elements; when.attrs.match; per-slice aggregation of TEA values) | 5 | PARTIAL | A field value per range or state (`value@t`); per-state fields already cover animation. Low priority. |
| 15 | **Statistics over time beyond the fixed six** (done 2026-12-24: `statsOverTime(measures=...)`) (gtrans, triad census per slice, arbitrary measure per slice) | 5 | PARTIAL | `statsOverTime(measures=<any command or lambda>)` running in `shownOnly()` for each slice (`analyzeStates` does this for node fields only). |
| 16 | **Missing workshop datasets** (partly done 2026-12-24: samplk as sampson.gdf, flobusiness+wealth as florentine-business.gdf, WTC as wtc-police-calls.gdf, Class as mcfarland-classroom.gdf; 2026-12-25: moodyContactSim, McFarland cls33 spells and windsurfers via `loadStatnetData`; left: short.stergm.sim, msm.sim; the simulated ones via `simulateTERGM(..., ranges=true)`) | 12 (loads) | BLOCKER (data) | Add small derived CSV/GDF files to cookbooks/data (check licences; most are in GPL R packages, so recreate them from the original publications, e.g. Sampson 1968, Padgett, Freeman's windsurfers, McFarland, Butts 2008 WTC). Simulated ones can be regenerated by GUESS once gap 4 exists. |
| 17 | **ERGM terms `cyclicalties` and `transitiveties`** | 2 | BLOCKER | Two change statistics in ergm.py (ties in at least one cyclic or transitive triad), checked by brute force as in step 1 of STATNET_PLAN. |
| 18 | **Stochastic diffusion over a temporal network** (rumour sim over time-varying contacts; stochastic transmission tree) | 2 | PARTIAL | `spread(..., time=field or ranges)` stepping through slices, recording `reached_by`/`arrival` as temporalReach does. |
| 19 | **Participation-shift census** (pShiftCount; done 2026-12-24) | 1 (+ REM terms) | BLOCKER (small) | Gibson's 13 P-shift types over an event list; shares code with gap 2. |
| 20 | **Animation export and layout choice** (mp4/GIF movies, per-frame styling functions, per-state layout algorithm, weights as similarity or distance in `layoutStates`) | 6 | COSMETIC | Done 2026-12-25 but per-frame styling: GIF/MP4 from `startMovie`, `layoutStates(layout=, weight=, similarity=)`. |
| 21 | **Charts: boxplot and density curves** | 5 | COSMETIC | `plotBox(lists)` and `plotDensity(values)`: Vega-Lite marks. |

