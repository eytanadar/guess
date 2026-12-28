# statnet plan

What the statnet suite (https://statnet.org/packages/, read 2026-12-24) does
that GUESS doesn't yet, in pieces to build one at a time. statnet's packages
are GPL: write every method from its paper, in our own code and words, and
use R only to compare numbers (installing R packages for that is fine).
Re-rank after each piece.

## Already covered

| statnet package | GUESS |
|---|---|
| network | graphs with node and edge fields |
| sna | centralities (lazy fields), `brokerage`, `krackhardt`, `triadCensus`, `cugTest`, `qapCorrelation`, `qapRegression` (netlm/netlogit), `networkRegression` (lnam, lag/error/both), `nodeRegression` (OLS and logistic), structural equivalence (`hierarchicalClusters`, `rege`), `blockmodel`, `concor`, random graphs (`make*Random`, `makeUMAN`), `gilSchmidt`, `prestige`, `flowBetweenness`, `loadCentrality`, `structureStatistics`, `transitivity(measure=)` (gtrans), `consensus`, `bbnam` (step 7) |
| ergm | `ergm` (MPLE, MCMC MLE, two-mode with `bipartite=`), `ergmGOF`, `simulateERGM`; terms: edges, density, mutual, asymmetric, sender, receiver, triangle, ttriple, ctriple, transitive, intransitive, transitiveties, cyclicalties, m2star, cycle, triadcensus, balance, kstar, istar, ostar, degree, idegree, odegree, degrange, idegrange, odegrange, concurrent, isolates, gwdegree, gwidegree, gwodegree, esp, dsp, nsp, gwesp, gwdsp, gwnsp (directed types OTP, ITP, OSP, ISP), nodematch, nodemix, mm, nodefactor, nodeifactor, nodeofactor, nodecov, nodeicov, nodeocov, absdiff, absdiffcat, edgecov, dyadcov, b1factor, b2factor, b1cov, b2cov, b1star, b2star, gwb1degree, gwb2degree; `levels=` on factor terms (also `-LARGEST`), `levels2=`, `absdiff(pow=)`, `degree(k, by=)`; your own with `registerTerm` |
| ergm.count | `ergm(..., response=, reference=)` (step 3) |
| ergm.ego, egor | `egoSample`, `egoData`, `egoDegrees`, `egoMixing`, `ergmEgo` (step 6) |
| tergm | `tergm` with Form, Persist, Diss, Cross, Change (Krivitsky & Handcock 2014; step 4), `simulateTERGM`, `ergmGOF` of a tergm fit |
| latentnet | `ergmm` (Bayesian: `euclidean(d, G)` clusters, `rsender`/`rreceiver`/`rsociality`, Bernoulli/binomial/Poisson/normal, MKL estimates, `ergmGOF` as gof.ergmm; step 8); `latentSpace` (maximum likelihood) |
| Bergm | `bergm` (exchange algorithm; `ergmGOF` is bgof; step 8) |
| btergm | `btergm` (pooled MPLE, bootstrapped time steps; memory, delrecip, timecov; step 8) |
| relevent | `relationalEvents` (Butts 2008; rem.dyad's terms, ordinal and temporal likelihoods; step 4b), `simulateEvents`, `pShiftCount` (tsna) |
| networkDynamic, tsna, ndtv | time ranges and saved states, `temporalPath`, `temporalReach`, `temporalCentrality`, `temporalMotifs`, `morph`, `startMovie` |
| statnetWeb | GUESS's own interface; the ERGM Workbench app (step 9, built) |

Added in the Moody workshop batch (2026-12-24): `nodematch(field, diff=true)`,
`edgecov(relation)` and `edgecov(graph, "field")`, directed `gwesp` (OTP);
terms no tie can change get -inf as in statnet; `nodeRegression(logistic=true)`;
`networkRegression(model="both", errors=...)` (lnam with W1 and W2); SAS
`.xpt` files. Matched against R (ergm 4.12, glm, sna::lnam).

Speed (2026-12-25): the binary sampler reads change statistics from Python-int
bit rows (`Bits`, popcounts of ANDs; `Term.fast`) for edges, mutual, the triangle
family, degree terms, shared partners (all kinds), transitiveties, curved and
stacked terms, and finds the triadic proposal's shared-partner dyads the same way;
`transitiveweights` keeps sparse running state (`_TransChain`). Per toggle: florentine
gwesp 28 -> 4.5 us, faux.mesa.high 36 -> 7, faux.magnolia.high 55 -> 6 (R 0.3-0.5);
fits: mesa 230 -> 35 s (R 6), magnolia 357 -> 42 s (R 3-6), bergm 68 -> 16 s
(R 7.5), karate count model 202 -> 123 s (R 107). Tried and dropped: numpy chains
side by side (2-3 us per chain-step at best, lost to per-chain burn-in) and fewer
bridges (8 raise the log-likelihood's MC error by half). The rest of the gap needs
compiled code. Tests: py/tests/test_ergm_speed2.py.

## Pieces, in a suggested order

### 1. More ERGM terms: done (2026-12-24)
All the terms listed in the old step 1 are in (see the table above), each with
an exact change statistic checked by brute force and statistics and MPLEs
matched against ergm 4.12 (`tests/test_ergm_more_terms.py`). Found on the way:
statnet's `transitive` and `intransitive` count two-paths i->j->k closed (or
not) by i->k, not the triad types its help page names; GUESS matches the
numbers. Left out (small, add if asked): the RTP shared-partner type; the
`by=`/`homophily=` options of the degree terms; `levels2=` on `nodemix`;
`levels=` on `absdiffcat` and `triadcensus`; `asymmetric(attr)`; directed
semicycles (`cycle(k, semi=TRUE)`); `b1degree`/`b2degree` and other bipartite
terms not listed here. `gwidegree`/`gwodegree` with `fixed=false` belong to
step 2 (curved terms).

### 2. ERGM estimation features: done (2026-12-24)
All in `ergm` (tests in `tests/test_ergm_estimation.py`, each matched against
ergm 4.12):
- constraints= in statnet's spelling: `edges` (a tie and a non-tie swap),
  `degrees` (double edge swaps; directed: alternating rectangles), `bd(...)`
  (degree bounds by rejection), `blockdiag`, `blocks(field, levels2=[[a, b]])`,
  `fixallbut(x)`, `Dyads(fix=, vary=)`, `egocentric(field)`, `observed`;
  statistics held constant get 0 with a note, as statnet; `simulateERGM` and
  `ergmGOF` keep the constraints
- `offset(term)` with `offsetCoef=` (also -inf / inf), shown as fixed
- missing ties (`missing=` an edge field or nodes): MPLE without those dyads,
  MCMC MLE with the conditional sampler (Handcock & Gile 2010)
- MCMC diagnostics: `fit.samples`, `ergmDiagnostics(fit)` (ESS,
  autocorrelation, trace and density charts); `ergmGOF` rows for the model's
  own statistics
- curved gwesp/gwdsp/gwnsp/gwdegree/gwidegree/gwodegree/gwb1degree/gwb2degree
  with `fixed=false` (or no decay): coefficients `gwesp` and `gwesp.decay`;
  `fixed=true` accepted; `triangles` alias
- Hummel stepping as the fallback when the MLE doesn't converge;
  `init="CD"`, `init=` coefficients, `target=`, `maxit=`, `verbose=`
- log-likelihood, AIC and BIC for dyad-dependent fits by path sampling from
  the dyad-independent model's exact likelihood (16 bridges; `loglik=false`
  skips it)
- operator terms (2026-12-24, `tests/test_ergm_operators.py`): `F(terms,
  filter)`, `S(terms, nodes)` and `S(terms, tails, heads)`,
  `Symmetrize(terms, rule)`, `Sum(terms, label, weights=)`, interactions
  `a:b` / `a*b` of dyad-independent terms, field expressions
  (`nodecov(wealth^2)`); not `Prod`. They rebuild the counted network per
  toggle (n^2), as tergm's operators do

Left out (small, add if asked): `blocks`' `levels=` and numeric `levels2`;
`egocentric(direction=)`; `bd(attribs=)`; the log-likelihood with missing
ties, with `edges`/`degrees`/`bd` constraints and with infinite offsets
(statnet computes the first; the others are ill-defined there too);
the curved terms other than undirected `gwesp`
are checked for names and change statistics but not matched against R
estimates. The convex-hull test in stepping uses 400 random directions
instead of a linear program (no scipy).

### 3. Valued ERGMs (ergm.count): done for counts (2026-12-24)
`ergm(formula, response=field, reference=...)` (Krivitsky 2012; tests in
`tests/test_ergm_valued.py`, statistics matched against ergm.count 4.1.3):
- references `Poisson` (default), `Binomial(trials)`, `Geometric`,
  `DiscUnif(a, b)`
- terms `sum` (`pow=`), `nonzero` (`edges` is `nonzero`, as statnet),
  `atleast`, `atmost`, `greaterthan`, `equalto(k, tolerance=)`,
  `ininterval(a, b, open=)`, `CMP`, `mutual(form=)` (min, nabsdiff,
  product, geometric), `transitiveweights` and `cyclicalweights` (twopath,
  combine, affect), `nodecovar`/`nodeocovar`/`nodeicovar` (`center=`,
  `transform=`), `B(terms)` (binary terms of the nonzero ties), and
  `form="sum"`/`"nonzero"` on nodematch, nodemix, nodefactor,
  nodeifactor, nodeofactor, nodecov, nodeicov, nodeocov, absdiff,
  absdiffcat, edgecov, sender, receiver; statnet's names
- MCMC MLE only (no MPLE for counts), from contrastive divergence; the
  sampler picks dyads as TNT does and moves values by a symmetric random
  walk (bounded supports: uniformly); default interval two sweeps of the
  dyads; log-likelihood bridged from the reference model, relative to it
  as statnet reports it (none for Geometric)
- `simulateERGM` writes the response field, `ergmGOF` adds the model's
  statistics to degree/ESP/distance of the nonzero ties,
  `ergmDiagnostics` works unchanged; `bipartite=` and the dyad-fixing
  constraints work

Matched against R (seed 1, defaults): karate (`weight` = contexts),
Poisson, `sum + nonzero + nodematch(club)` and `sum + nonzero +
transitiveweights`; Sampson (`nominations`), Binomial(3), `sum +
nodematch(group, diff=true, form="sum")` with and without `mutual(form="min")
+ transitiveweights + cyclicalweights`: every estimate within 0.25 SE of
statnet's, SEs within 12%, log-likelihoods within 4. The workshop's zach
model (`nonzero + sum + nodefactor(role) + absdiffcat(faction.id) +
nodecovar(center, sqrt)`) doesn't converge in statnet either (60
iterations); simulating at statnet's coefficients gives the same sums
(about 1100) in both, so the samplers agree there.

Left out (small, add if asked): `missing=`, `target=` and the `edges`,
`degrees`, `bd` constraints for valued fits; `B()` with a threshold
`form=` (e.g. `~atleast(2)`); `sum(pow=)`-style options on other terms;
`nodeiocovar`, `nodesqrtcovar`, `nodeosqrtcovar`/`nodeisqrtcovar`
(deprecated aliases); `ergmGOF` on value distributions (statnet's valued
GOF is model statistics only); simulating from given coefficients without
a fit (gap 3 of the workshops); transitiveweights assumes values of at
least 0 (a DiscUnif with negative values would be wrong there); CMP models
are often degenerate (statnet's fit of `sum + nonzero + nodecovar + CMP`
on karate didn't mix either). Change statistics of `nodecovar` and
`transitiveweights` are computed over the affected rows (n^2 per
proposal), fine to a few hundred nodes.

### 3b. Ranks (ergm.rank): done 2026-12-25
`ergm(..., response=field, reference="CompleteOrder")` with `rank.deference`,
`rank.nonconformity(to, par)` (all, localAND, local1, local2, thresholds,
geometric), `rank.inconsistency(x, weights=, wtcenter=)`, `rank.edgecov(x)`,
`rank.nodeicov(field)` (py/guess/ergmrank.py; Krivitsky & Butts 2017). Higher
values are preferred (R's descrank). MCMC swaps two alters of one ego; changes
are counted over that ego's row. Dotted term names now read in formulas.
`ergmStats` equals ergm.rank 4.1.2's summary() on Newcomb exactly; the week-0
and week-1 fits are within R's standard errors (tests/test_ergm_rank.py); a
17-node fit takes about a minute, as in R.
Left: `wtname=` (R ignores it in names); one field in `rank.nodeicov`; ties in
a ranking (CompleteOrder needs complete orders).

### 4. tergm beyond formation/persistence: done (2026-12-24)
- tergm 4's operators in formula form: `tergm(Form(...) + Persist(...),
  states=[...])`, `Diss()` (minus Persist), `Cross()` (the later wave),
  `Change()` (y0 xor y1); Form-only and Persist-only fits (the dyads left out
  change with chance 1/2, as in R's log-likelihood). Form/Persist/Diss fit
  apart (separable); any Cross or Change makes one joint fit over all dyads.
  The old `tergm(form, persist, states)` call is `Form(form) + Persist(persist)`
  with the same numbers. Fits keep `fit.model`.
- `offset(...)` inside an operator with `offsetCoef=` (step 2's leftover).
- `simulateTERGM(fit or formula, steps=, coef=, monitor=, save=, seed=)`:
  one transition per step from the graph; a table of the model's operator
  statistics and the monitor terms per step; steps saved as states
  (`sim1`, ...), the graph left as it was.
- dynamic GOF: `ergmGOF(tergm fit)` draws each observed transition again
  from the wave before it and compares the model's statistics per wave.
- `simulateERGM(fit, count=, save=)`: several draws as a statistics table.
- Matched against R tergm 4.2.2 on Sampson's three waves: CMPLE to 5
  decimals for Form/Persist/Diss/Cross/Change mixes; CMLE within MCMC error;
  simulated equilibria (edges, mutual) within a few percent.
- Also fixed: the MPLE's Newton steps now halve when they overshoot (an
  offset far from 0 made `ergm(offset(edges) + mutual)` diverge).

EGMME (2026-12-25): `tergm(model, estimate="EGMME", targets=, target=,
offsetCoef=)` fits a separable model to the graph alone (start from the
cross-section's MPLE, slope from the long run's covariance or jittered runs,
Newton steps on simulated means, averaged); on flobusiness it matches
tergm's estimate within its standard errors.
Left: EpiModel's edges-dissolution approximation (`duration=`; today by hand:
`Persist~edges = log(D - 1)`, adjust Form's edges coefficient); per-step MCMC is
the fit's burnin (no `time.burnin`/`time.interval` options); GOF on the
model's statistics only (no degree/ESP rows per wave); operators nested in
`offset(...)` (write the offset inside); operator terms rebuild the
counted network per toggle (n^2), fine to a few hundred nodes.
Done since (2026-12-24, DYNAMIC_PLAN item 16): `simulateTERGM(..., ranges=true)`
writes the steps as spells (the start network at 0, step k [k, k + 1)), so
`spellDurations`, `makeSnapshots`, `temporalReach` and `plotSpells` read them.

### 4b. Relational events (relevent): done (2026-12-24)
Covers STATNET_WORKSHOPS gaps 3, 5 and 7 (the relevent and in-silico
workshops), from Butts 2008 and Gibson 2003.
- rem.dyad's terms in `relationalEvents(stats=[...])`, by relevent's
  names: P-shifts PSAB-BA/BY/XA/XB/XY/AY; RRecSnd, RSndSnd; NIDSnd,
  NIDRec, NODSnd, NODRec, NTDegSnd, NTDegRec; FrPSndSnd, FrRecSnd; OTPSnd,
  ITPSnd, ISPSnd; `CovSnd(x)`, `CovRec(x)`, `CovInt(x)`, `CovEvent(w)`;
  FESnd/FERec/FEInt; `intercept`; `fixed={term: value}` (offsets). The old
  five terms and `covariates=` are unchanged, numbers included.
- the temporal likelihood (`ordinal=False`, `start=`, `end=`), with
  relevent's constant-rate null deviance.
- AIC, AICc, BIC, the covariance matrix, deviance residuals, observed
  ranks, the predicted pair and predicted.match.
- `simulateEvents(fit or terms, events=, coef=, prefix=, nodes=, until=,
  seed=)`: from a fit or a model with no data; covariates read from node
  fields at call time (interventions); continuing an observed prefix.
- `pShiftCount(events)` (tsna's): Gibson's 13 counts.
- Matched against R relevent 1.2.1 on a simulated 150-event sequence:
  every term alone (both likelihoods) and two workshop-shaped models,
  coefficients, SEs, deviance, AICc, BIC, residuals, ranks and
  predicted.match to 4 decimals; simulated sequences agree with
  simulate.rem.dyad's (reply rate, waiting times, sender mix).

Left: time-varying covariates (relevent's m x p x n arrays; today change
a field between `simulateEvents` calls with `prefix=`); OSPSnd (no
definition matched R's numbers); events to or from the group (A0/B0
P-shifts, NA receivers); `conditioned.obs`; redraw.timing/redraw.events;
same-time events see the history before all of them (relevent takes rows
one at a time); Bayesian fits (BPM, BSIR); turning simulated sequences
into a graph is by hand (edges from the list); no boxplot or density
chart (STATNET_WORKSHOPS gap 21); the workshop data (gap 1).

### 5. Several networks or layers (ergm.multi): done 2026-12-25
- one ERGM fitted to a sample of networks (pooled, with network-level
  covariates)
- multilayer terms (`L(formula, layer)`), cross-layer terms; GUESS's
  `expandLayers`/`layerStats` hold the data
- built (Krivitsky, Koehly & Marcum 2020; Krivitsky, Coletti & Hens 2023; both
  as one block-diagonal network, as ergm.multi): `ergm(..., layers=relation)`
  with `L(terms, layer logic)` (`&`, `|`, `~`/`!`, `xor`, `t()`, arithmetic,
  comparisons, lists summed, `~.`), `CMBL`, `mutualL([a, b])`,
  `twostarL([a, b], type, distinct=)`; `ergm(..., networks=field)` with
  `N(terms, ~lm)` (R's lm columns and names: `n`, `I()`, `factor()`, `0 +`,
  node fields constant within a network); `ergmStats(..., layers=/networks=)`;
  `ergmGOF` per network (gofN: Pearson residuals, `GOF=`) or per layer;
  `simulateERGM` writes layers back. Statistics equal R's; dyad-independent fits
  equal R's to 4 decimals (tests/test_ergm_multi.py)
- left: constraints/missing/bipartite with layers=; layers and networks
  together; curved terms with estimated decay, `subset=`, `offset=` in `N`;
  `mutualL`'s same/diff/by; layer weights (`3~a`); formula + `coef=` forms of
  simulateERGM/ergmGOF; speed of cross-layer MCMC on bigger layers (the
  71-node law firm, 6 terms: about 70 s); the Goeyvaerts data

### 6. Egocentric ERGMs (ergm.ego): done 2026-12-25
- fitting an ERGM from ego-network samples (survey data) by scaling to a
  pseudo-population (Krivitsky & Morris 2017); needs an ego/alter table input
- built: `egoSample(n, seed=, replace=, data=)` (ego data from the graph or
  resampled), `egoData(egos, alters, aaties)` (egor's tables), `egoDegrees`,
  `egoMixing`, `ergmEgo(e, formula, popsize=, ppopsize=)` with the
  `netsize.adj` offset and the paper's sampling variance (dyad-independent
  models exactly, the rest by MCMC to target statistics), `ergmGOF` and
  `simulateERGM(fit, count=, popsize=)` of an ego fit; matches ergm.ego 1.1.4
  (py/tests/test_ergm_ego.py)
- left: sampling weights (survey designs), directed ego data, factor levels
  seen only among alters, drawing a simulated population into the graph

### 7. sna leftovers: done (2026-12-25)
Check one by one against sna's reference manual; likely missing:
`bbnam` (Bayesian network accuracy), `consensus`, `gilschmidt`, `prestige`,
`infocent`, `flowbet`, `loadcent`, `structure.statistics`, `hierarchy`
variants, `gtrans` options, conditional uniform graphs (`rguman`: fixed dyad
census). Skip 3D plots.
- built (py/guess/snaextra.py, from sna's help pages and the papers):
  `gilSchmidt(normalize=)`, `prestige(measure=)` (indegree, indegree.rownorm,
  eigenvector, eigenvector.rownorm, eigenvector.colnorm, domain,
  domain.proximity), `flowBetweenness(measure="raw"|"norm"|"frac")` (igraph
  max flows, up to 100 nodes), `loadCentrality()`, `structureStatistics()`,
  `transitivity(measure=)` with gtrans's weak, strong, weakcensus,
  strongcensus, rank and correlation (valued ones read `weight`),
  `makeUMAN(n, mutual, asymmetric, null, exact=)` (rguman),
  `consensus(by, method=)` (central.graph, single.reweight, PCA.reweight,
  LAS.intersection, LAS.union, OR.row, OR.col; reports are edges whose field
  `by` names the observer; the result opens in a new tab), `bbnam(by,
  model="actor"|"pooled"|"fixed")` (Gibbs sampler, posterior tie probabilities
  in a new tab, error rates returned)
- equal to sna 2.8 to 1e-8 on random 8-9 node digraphs and graphs and on
  karate (gilschmidt, prestige, flowbet all three, loadcent, infocent,
  structure.statistics, gtrans all six, consensus's seven methods, bbnam fixed
  posterior); bbnam actor/pooled posterior means within 0.0015 of sna's (20000
  draws each); tests/test_snaextra.py
- already there under other names: infocent is the `information` field (per
  connected component; sna's single inverse is singular on disconnected
  graphs), hierarchy is `1 - reciprocity(method="dyadic")` and
  `krackhardt()["hierarchy"]`
- deviations: domain.proximity follows Lin when some nodes can't reach j
  (sna gives 0 then); eigenvector prestige is nonnegative (sna's sign can
  flip) and taken from the eigen decomposition, so it can differ from sna's
  power iteration when that does not converge (not strongly connected);
  PCA.reweight weights are the absolute first eigenvector of the observers'
  correlations, which is what sna's numbers show
- skipped: the rowcolnorm prestige variants (sna's make.stochastic anneals at
  random), consensus's iterative.reweight and romney.batchelder (the manual
  gives no formulas to rebuild them from; `bbnam(model="actor")` is the
  principled version), missing reports, edge values as flow capacities,
  `rescale=`, bbnam's per-dyad error rates and its sqrt(R-hat), gtrans's `use.adjacency`

### 8. Bayesian versions
- latentnet's MCMC posterior: done 2026-12-25, `ergmm(euclidean(d=2, G=3) +
  rreceiver)` (py/guess/ergmm.py): dyad-independent ergm terms, clusters,
  sender/receiver/sociality random effects, Bernoulli, binomial and Poisson
  ties, latentnet's default priors; Procrustes-aligned positions, Stephens'
  relabelling, membership probabilities in `latent_p0..` for `pieChart`;
  `ergmDiagnostics` draws the traces. Posterior means match latentnet 2.12
  (tests/test_ergmm.py). Added 2026-12-27: the normal family
  (`family="normal", priorVar=, priorVarDf=`, latentnet's fam.par; the
  variance drawn by Gibbs), `ergmGOF(fit)` as gof.ergmm (each network from
  a random posterior draw; degree, ESP and distance rows), `fit.mkl`
  (minimum Kullback-Leibler coefficients, positions and random effects: the
  fit to the posterior mean tie values, best of two starts), and
  dyad-dependent terms as latentnet takes them (change statistics in the
  observed network, a pseudo-likelihood, with a printed note). All checked
  against latentnet 2.12. Left: the `bilinear` latent term, latentnet's
  `-1`/`1(mean=, var=)` intercept and per-term prior options, `predict`,
  BIC, `mcmc.pmode`/`mle` point estimates, MKL for `mbc`, GOF of normal fits.
  Compiled 2026-12-27 (docs/archive/WASM_PLAN.md, phase 5): the MCMC iterations run in
  py/guess/kernel/latent_kernel.c for every ergmm model (`engine="auto"`;
  `engine="python"` keeps the reference sampler; `fit.engine` says which ran).
  Its random draws are its own, so posteriors agree within Monte Carlo error,
  not draw for draw (tests/test_ergmm.py). Default Sampson fit 7.5-8.1 s →
  0.55 s (CPython), 14.5 → 0.9 s (Pyodide), against R's 3.9 s for its longer
  run; karate normal, 20k iterations, 13.1-14.4 s → 0.9-1.1 s (CPython), 22.4 →
  1.2 s (Pyodide), against R's 4 s for 28k
- Bayesian ERGM: done 2026-12-25, `bergm(formula, priorMean=, priorSD=)`
  (py/guess/bergm.py): Caimo & Friel's exchange algorithm with adaptive
  direction sampling; `ergmGOF(fit)` simulates from posterior draws (bgof),
  `ergmDiagnostics(fit)` draws the traces. Posteriors match Bergm 6.0
  (tests/test_bergm.py). Left: curved terms and offsets
- btergm: done (2026-12-26), `btergm(edges + mutual + memory(type="stability")
  + delrecip + timecov, states=[...], R=500)` (py/guess/btergm.py): one
  logistic pseudolikelihood pooled over the waves (saved states, node fields
  read at each wave), percentile intervals from refitting on time steps drawn
  with replacement (Desmarais & Cranmer 2012); `fit.draws` keeps the
  replications. btergm's temporal terms as dyadic covariates of the earlier
  wave: `memory(type=, lag=)` (autoregression y, stability 2y - 1,
  innovation 1 - y, loss -y), `delrecip(mutuality=, lag=)` (the transpose,
  or 2y' - 1), `timecov(x, minimum=, maximum=, transform="t^2")` (transform
  an expression in t, the wave's place in states=; times relation x if
  given); a lag drops the first waves as outcomes. Coefficients a resample
  can't identify (one wave repeated makes timecov collinear with edges) are
  left out of that coefficient's interval, as btergm does. `ergmGOF(fit)`
  simulates each wave from the pooled coefficients (rows per wave,
  "w2.degree 3", rather than btergm's pooled boxes). Matched against btergm
  1.11.1: on Sampson's three waves the pooled MPLE equals R's to 5 decimals
  for five models mixing every temporal term with mutual, ttriple, gwesp and
  nodematch (tests/test_btergm.py); on a simulated 20-node, 10-wave panel
  the estimates are identical and the 95% intervals differ between R and
  GUESS no more than between R's own seeds (memory 1.33-1.55 vs 1.34-1.55,
  delrecip 0.79-1.53 vs 0.80-1.49). R=500 on that panel: 0.4 s (R 0.5 s).
  Left: offsets and curved terms, time-varying `edgecov` lists (use
  timecov(x) or node fields saved per wave), btergm's `offset=TRUE`
  structural zeros (nodes missing from a wave are dropped from that step),
  mtergm/tbergm, `interpret`/`edgeprob`, parallel bootstrap

### 9. A statnetWeb-style app: done 2026-12-25
The ERGM Workbench (`web/public/apps/ergm/`, *Help → Example apps*;
web/e2e/statnetapp.spec.ts): tabs for data (sample networks,
`loadStatnetData`, *File → Open*), descriptives (degree and geodesic
distributions, `mixingMatrix`, centralities), model fitting (term picker,
editable formula, `ergm`/`bergm`/valued, coefficient table,
`ergmDiagnostics`), `ergmGOF(fit, chart=true)` and `simulateERGM`. Left:
null models (`cugTest`), tergm on saved states, a downloads tab (charts
export from their ⤓ menu). The plan as written:
A point-and-click ERGM workbench as a GUESS app (a fourth example app in
`web/public/apps/`), with statnetWeb's tabs: data (Excel, Pajek, CSV,
sample networks), network plot, descriptives (`plotDistrib`,
`mixingMatrix`, centralities), null models (`cugTest`), model fitting
(a term picker that builds the formula, plus an editable formula box and a
coefficient table), MCMC diagnostics, goodness of fit, simulation
(`simulateERGM`) and downloads. Needs first:
- MCMC diagnostics: keep the sampled statistics during fitting and chart
  their traces and densities (also in step 2)
- an `ergmGOF` box-plot chart (simulated against observed): done 2026-12-25, `ergmGOF(fit, chart=true)`
- optional: an R `.rda` reader for statnetWeb users' own data: done 2026-12-25,
  `makeFromRData(file, name)` (networks, networkDynamic spells and time-varying
  attributes, square matrices, data frames as tables; tests/test_rdata.py)

### ergmgp (ERGM generating processes): done 2026-12-25
`simulateEGP` and `egpHazard` (STATNET_WORKSHOPS gap 9): continuous-time
processes with an ERGM equilibrium (Butts 2023), written from ergmgp's
documented rates; hazards equal ergmgp's. User-defined terms (gap 20) are
built too: `registerTerm`. [STATNET_WORKSHOPS.md](../STATNET_WORKSHOPS.md)
tracks the gaps the plan's steps don't cover (datasets, formula statistics,
time spells).
