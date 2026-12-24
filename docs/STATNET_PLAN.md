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
| sna | centralities (lazy fields), `brokerage`, `krackhardt`, `triadCensus`, `cugTest`, `qapCorrelation`, `qapRegression` (netlm/netlogit), `networkRegression` (lnam, lag/error/both), `nodeRegression` (OLS and logistic), structural equivalence (`hierarchicalClusters`, `rege`), `blockmodel`, `concor`, random graphs (`make*Random`) |
| ergm | `ergm` (MPLE, MCMC MLE), `ergmGOF`, `simulateERGM`; terms: edges, mutual, sender, receiver, triangle, ttriple, ctriple, kstar, istar, ostar, gwesp, gwdegree, gwidegree, gwodegree, degree, isolates, nodematch, nodecov, nodeicov, nodeocov, absdiff, nodefactor |
| tergm | `tergm` (separable formation/persistence, Krivitsky & Handcock 2014) |
| latentnet | `latentSpace` (Hoff, Raftery & Handcock; `groups=` for the cluster model) |
| relevent | `relationalEvents` (Butts 2008) |
| networkDynamic, tsna, ndtv | time ranges and saved states, `temporalPath`, `temporalReach`, `temporalCentrality`, `temporalMotifs`, `morph`, `startMovie` |
| statnetWeb | GUESS's own interface |

Added in the Moody workshop batch (2026-12-24): `nodematch(field, diff=true)`,
`edgecov(relation)` and `edgecov(graph, "field")`, directed `gwesp` (OTP);
terms no tie can change get -inf as in statnet; `nodeRegression(logistic=true)`;
`networkRegression(model="both", errors=...)` (lnam with W1 and W2); SAS
`.xpt` files. Matched against R (ergm 4.12, glm, sna::lnam).

## Pieces, in a suggested order

### 1. More ERGM terms (the ones people use)
statnet's "ERGM terms cross-reference" vignette lists about 150. The common
ones still missing:
- dyad-independent: `nodemix`, `nodeifactor`, `nodeofactor`, `absdiffcat`,
  `dyadcov`, `asymmetric`, `density`
- degree: `idegree(k)`, `odegree(k)`, `degrange`, `idegrange`, `odegrange`,
  `concurrent`, `gwidegree`/`gwodegree` with `fixed=false` (see 2)
- triads and paths: `esp(k)`, `dsp(k)`, `nsp(k)`, `gwdsp`, `gwnsp`,
  `transitive`, `intransitive`, `cycle(k)`, `m2star`, `triadcensus`, `balance`,
  the other directed shared-partner types (ITP, OSP, ISP; OTP is done) for
  `dgwesp`/`dgwdsp`
- bipartite: `b1factor`, `b2factor`, `b1cov`, `b2cov`, `b1star`, `b2star`,
  `gwb1degree`, `gwb2degree`
- `levels=` on factor terms (which values to keep)
Each needs an exact change statistic (check against the brute-force
difference on small random graphs) and an MPLE comparison with R.

### 2. ERGM estimation features
- curved terms: estimate the decay of `gwesp`/`gwdegree` (fixed=false)
- constraints: fixed degrees (`degrees`), bounded degrees (`bd`), fixed edge
  count, blocks and `fixallbut` (only some dyads vary)
- `offset()` terms (a coefficient fixed by the user)
- missing ties (dyads with no observation), as statnet's NA edges
- MCMC diagnostics: trace and autocorrelation of the statistics (a chart)
- harder starting points: stepping (Hummel, Hunter & Handcock 2012) and
  contrastive divergence
- log-likelihood and AIC for dyad-dependent models (bridge sampling)
- the workshop's `ttriple` model is degenerate: statnet stops on it too
  (edges explode by iteration 2); GUESS now reports "did not converge"

### 3. Valued ERGMs (ergm.count, ergm.rank)
- counts: Poisson and binomial reference measures; terms `sum`, `nonzero`,
  `atleast(k)`, `transitiveweights`, `nodecovar`, valued `nodematch`
  (Krivitsky 2012)
- ranks: ergm.rank's terms for rank-order data (Krivitsky & Butts 2017);
  lower priority

### 4. tergm beyond formation/persistence
- tergm 4's operators: `Cross()`, `Change()`, `Diss()` and `Persist()`
  (already the second), and simulating many steps forward with fixed or
  target statistics (EpiModel's use)
- dynamic network GOF over the observed spells

### 5. Several networks or layers (ergm.multi)
- one ERGM fitted to a sample of networks (pooled, with network-level
  covariates)
- multilayer terms (`L(formula, layer)`), cross-layer terms; GUESS's
  `expandLayers`/`layerStats` hold the data

### 6. Egocentric ERGMs (ergm.ego)
- fitting an ERGM from ego-network samples (survey data) by scaling to a
  pseudo-population (Krivitsky & Morris 2017); needs an ego/alter table input

### 7. sna leftovers
Check one by one against sna's reference manual; likely missing:
`bbnam` (Bayesian network accuracy), `consensus`, `gilschmidt`, `prestige`,
`infocent`, `flowbet`, `loadcent`, `structure.statistics`, `hierarchy`
variants, `gtrans` options, conditional uniform graphs (`rguman`: fixed dyad
census). Skip 3D plots.

### 8. Bayesian versions
- latentnet's MCMC posterior (positions with uncertainty), if `latentSpace`
  is maximum likelihood only (check)
- Bayesian ERGM (Bergm: exchange algorithm, Caimo & Friel 2011)
- btergm (bootstrap TERGM, Leifeld, Cranmer & Desmarais 2018)

### Not planned
ergmgp (ERGM generating processes), ergm.userterms (a template for C terms),
statnetWeb (GUESS is the interface).
