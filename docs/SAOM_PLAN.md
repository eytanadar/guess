# SAOM plan (stochastic actor-oriented models, RSiena)

Stochastic actor-oriented models (Snijders 1996, 2001; Snijders, van de Bunt
and Steglich 2010) are the standard model for **panel network data**: the
same people observed in two or more waves, often with a behaviour that
changes too. Between waves, actors get chances to change one tie (or one
step of behaviour) at a time; which change they make depends on an
*objective function* of effects such as reciprocity, transitivity,
homophily and popularity. Estimation finds the effect sizes under which
simulated change between waves matches the observed change.

GUESS has none of this yet. The nearest pieces are the `"CRSAOM"` process in
`simulateEGP` (it simulates actor-driven toggles but can't estimate from
waves), waves as saved states (`makeFromWaves`, `saveState`), spells and
time-varying values (`addTimed`), and the ERGM change-statistic machinery.

RSiena is GPL-3 (github.com/stocnet/rsiena). Write every method from the
papers and the RSiena manual (Ripley, Snijders, Boda, Vörös and Preciado,
*Manual for RSiena*), in our own code and words. Use R only to compare
numbers: install RSiena for that. Build one step at a time and re-rank
after each.

## Data and comparisons

- RSiena's example data are in one file, `data/RSiena.rda`. It includes the
  50-pupil excerpt of the Teenage Friends and Lifestyle Study (`s501`,
  `s502`, `s503` networks; `s50a` alcohol; `s50s` smoking) and the van de
  Bunt students (`tmp3`, `tmp4`). Add it to `loadStatnetData`'s table
  (pinned commit plus checksum, as for statnet's data). Never save it in
  the repo. `makeFromRData` already picks one object out of a file of many,
  and reads a matrix as a network.
- Repo tests use repo data: Sampson's three waves (`sampson.gdf`, like1 to
  like3) and small simulated panels made by our own SAOM simulator (step 1).
  A simulated panel also gives a ground truth, since we know the effects
  that made it.
- RSiena's estimates are stochastic, so compare against several R seeds:
  estimates within about one standard error, standard errors within
  roughly 20%, and the convergence t-ratios below 0.1 on both sides.

## API sketch (to settle in step 1)

```python
makeFromWaves(["w1", "w2", "w3"])          # or saved states / R matrices
s = saom(outdegree + recip + transTrip + cycle3 + simX(smoke),
         waves=["w1", "w2", "w3"], seed=1)
s                                          # rate, effects, s.e., t-ratios
saomGOF(s, "indegree")                     # box chart vs observed
simulateSAOM(s)                            # animate the changes between waves
```

`saom` returns a fit like `ergm`'s, so diagnostics traces, `plotBox` and
the app can reuse it.

## The formula DSL for SAOMs

Use the ERGM DSL's machinery (py/guess/formula.py): formula objects, scoped
names, code and string forms, completion and help from a catalogue,
unquoted fields. What carries over unchanged:

- `saom(outdegree + recip + transTrip + simX(smoke), waves=...)` in code, or
  the same as a string.
- Inside `saom(...)` effect names resolve against the SAOM catalogue, as
  term names do inside `ergm(...)`.
- `s.model + cycle3` refits with one more effect.
- Interactions with `*` and `:` (RSiena's `includeInteraction`).
- `fix(transTies, 0)` holds an effect at a value, like `offset()`.

What differs, because a SAOM has a different shape from an ERGM:

| SAOM feature | DSL |
|---|---|
| Several dependent variables (a network and behaviours), each with its own objective and rate | A `Behaviour(drink, linear + quad + avSim(friends))` object added to the formula. The network's effects are the formula's other terms. Chosen over a `behaviour={...}` dict because it keeps one formula, so `s.model + ...` works for behaviour effects too. |
| Function types: evaluation, creation, maintenance ("endowment") | Wrappers like tergm's `Form`/`Persist`: `recip` is evaluation, `creation(recip)`, `maintenance(recip)`. |
| Rate effects | `rate(outdegree)`, `rate(egoX(gender))`, in the same formula; `Behaviour(..., rate(...))` for a behaviour's rate. |
| Cross effects: which network or behaviour an effect refers to | An argument: `avSim(friends)`, `indeg(friends)` inside a behaviour; `egoX(drink)` on the network. With one network and one behaviour the argument can be left out. |
| Score-type test of an effect held at 0 | `test(cycle3)`: fit without it, report the test (Schweinberger 2012). |

Names:
- Use RSiena's short names (`recip`, `transTrip`, `cycle3`, `inPop`,
  `outAct`, `egoX`, `altX`, `simX`, `avSim`, `avAlt`, `linear`, `quad`, ...)
  so the manual's effect tables and published results read directly.
- Keep the SAOM catalogue separate from the ERGM one even where names look
  alike. `recip`/`mutual`, `outdegree`/`edges` and `transTrip`/`triangle`
  mean different things: a SAOM effect is the deciding actor's change in
  their own objective, not a whole-network count. Sharing objects would
  invite wrong comparisons.
- An ERGM name in a SAOM formula is an error that suggests the SAOM name
  ("`mutual` is an ERGM term; in a SAOM use `recip`"), and the other way
  round.
- `saom.recip` is the explicit namespace, as `ergm.<term>` is for ERGMs.

## Pieces, in a suggested order

### 1. Network-only SAOM: estimation of the core model

Status: built 2026-12-25 (`py/guess/saom.py`, `tests/test_saom.py`). `saom(formula,
waves=, seed=, start=, phase3=)` and `simulateSAOM(fit, seed=, save=)`; waves are saved
states or makeFromWaves' ranges; every listed effect (with sqrt versions), `fix`,
`creation`/`maintenance`, `a:b`/`a*b` (both dyadic, or one an ego effect), `rate(egoX(v))`;
`saom.<effect>`; ERGM/SAOM names suggest each other; RSiena's `RSiena.rda` in
`loadStatnetData` (a 50 x 3 matrix such as `s50a` loads as a table). Checked against
RSiena 1.6.6 on s50 (outdegree + recip + transTrip + cycle3, 5 seeds each, `cond=FALSE`):
estimates within 0.07 s.e., s.e. within 10%, overall maximum convergence ratios
0.10-0.22 (RSiena 0.09-0.20). Deviations: unconditional estimation only (rate as a
parameter); derivatives by score functions with a 100-run phase 1; target statistics equal
RSiena's except cycle3 (RSiena reports a third of the sum of the actors' statistics; same
estimates), and the sqrt degree effects (ours are RSiena's internal parameter 1, its default
for outPopSqrt/inActSqrt is 0, the start-of-period degrees). The creation and maintenance
statistics of non-dyadic effects differed too; fixed in step 2 (see there). Degree-dependent
rate effects came with step 4. The ministeps run in the compiled kernel (docs/archive/WASM_PLAN.md,
phase 4; numpy, one step for all runs at once, is the fallback): an s50 fit takes about 2 s
in CPython and 3 s in the page (numpy: 27 s and 56 s; RSiena about 7 s).
- **Data model.** Waves as saved states of one graph; the outcome is a
  directed 0/1 network on a fixed set of actors. Check that consecutive
  waves differ (and warn when a wave pair has very few changes, as RSiena
  does with its Jaccard index).
- **Simulation.** Between waves m and m+1, a continuous-time process: each
  actor gets opportunities at rate ρ_m; at an opportunity the actor picks
  one of the n−1 toggles or no change with probability proportional to
  exp(change in objective function). Vectorize the choice over alters with
  numpy (one actor's row of change statistics at a time).
- **DSL.** The SAOM catalogue in formula.py, `saom(...)` scoping, `fix()`,
  `creation()`/`maintenance()`, `rate()`, `*`/`:` interactions, and the
  ERGM-name suggestions (see "The formula DSL for SAOMs"). `Behaviour(...)`
  and `test()` come with steps 2 and 3.
- **Effects (first set).** outdegree (density), recip, transTrip,
  transTies, cycle3, gwespFF, inPop, outPop, outAct, inAct (and their
  sqrt versions), egoX, altX, simX, sameX, egoXaltX, X (dyadic covariate).
  Each effect needs its value for every possible toggle of the deciding
  actor; check each against brute-force recomputation.
- **Estimation.** Method of moments by the Robbins–Monro algorithm in three
  phases (Snijders 2001): phase 1 estimates the derivative matrix, phase 2
  iterates in subphases with shrinking gain, phase 3 simulates at the
  estimate for standard errors (delta method with the derivative matrix)
  and the convergence t-ratios. Report the overall maximum convergence
  ratio, as RSiena does, and refuse to call a fit converged above 0.25.
- **Checks.** The s50 network-only model from the manual's examples
  (outdegree, recip, transTrip, ...): estimates against RSiena over
  several seeds; a simulated panel recovers its own effects; Sampson's
  three waves for repo tests.

### 2. Behaviour co-evolution (selection and influence)
- A behaviour variable (ordinal, a few values) observed in every wave,
  changing one step up or down at a time, with its own rate and
  objective function: linear and quadratic shape, avSim / totSim (influence
  from friends' similarity), avAlt, indeg / outdeg effects on behaviour,
  and effects of covariates.
- Network effects that depend on the behaviour (egoX, altX, simX with the
  behaviour as X), so selection and influence are estimated together.
- Check against the manual's s50 alcohol model. This is the step that
  answers the question SAOMs are best known for: do friends become alike,
  or do alike people become friends?

Status: built 2026-12-26 (`py/guess/saom.py`, `tests/test_saom.py`). In the DSL,
`saom(outdegree + recip + transTrip + egoX(drink) + altX(drink) + simX(drink) +
Behaviour(drink, linear + quad + avSim), waves=[...])`: `Behaviour(field, effects)` is a
term of the one formula (several `Behaviour` terms of the same field merge, so `s.model +
Behaviour(drink, totSim)` adds an effect); its field is an integer node field read from each
saved state (`waves=` is required: makeFromWaves keeps only one wave's node values). Effects
linear, quad, avSim, totSim, avAlt, indeg, outdeg, effFrom(v), and `fix(...)` inside; egoX,
altX, simX, sameX and egoXaltX of the behaviour field follow its current values during
simulation. One rate per period for the behaviour (keys `rate drink 1`, ...), effect keys
`drink: avSim`. `simulateSAOM` writes the simulated behaviour into the saved states. The
behaviour is centered by the mean of the waves' means, moves within its observed range,
and its similarity uses the observed range and the mean similarity over the waves that
start a period. Target statistics follow RSiena's, which we checked on s50: network
statistics take the behaviour at the period's start, behaviour statistics the network at
the start (Snijders, Steglich & Schweinberger 2007), and the behaviour rate's target is the
total absolute change. Checked against RSiena 1.6.6 on s50 (outdegree, recip, transTrip,
egoX/altX/simX alcohol; behaviour linear, quad, avSim; 5 seeds each, `cond=FALSE`):

| effect | RSiena (5 seeds) | GUESS (5 seeds) | diff / s.e. | s.e. RSiena / GUESS |
|---|---|---|---|---|
| rate 1, 2 | 6.53, 5.13 | 6.45, 5.12 | -0.07, 0.00 | 1.16, 0.83 / 1.11, 0.90 |
| outdegree | -2.753 | -2.756 | -0.02 | 0.144 / 0.138 |
| recip | 2.370 | 2.374 | +0.02 | 0.204 / 0.198 |
| transTrip | 0.621 | 0.618 | -0.03 | 0.080 / 0.080 |
| egoX(alc), altX(alc) | 0.054, -0.061 | 0.052, -0.062 | -0.01, -0.01 | 0.118, 0.110 / 0.120, 0.114 |
| simX(alc) | 1.379 | 1.393 | +0.02 | 0.599 / 0.620 |
| alc rate 1, 2 | 1.338, 1.830 | 1.338, 1.823 | 0.00, -0.01 | 0.356, 0.503 / 0.361, 0.526 |
| alc linear | 0.376 | 0.372 | -0.02 | 0.176 / 0.176 |
| alc quad | -0.073 | -0.072 | +0.01 | 0.108 / 0.106 |
| alc avSim | 3.92 | 3.96 | +0.02 | 2.20 / 2.29 |

Estimates within 0.07 s.e., s.e. within 10%, overall maximum convergence ratios 0.12-0.19
(RSiena 0.14-0.17), convergence t-ratios at most 0.104 (RSiena 0.079). An s50 co-evolution
fit takes about 3.5 s in CPython and 4.3 s in the page with the compiled kernel (numpy: 63 s
and 125 s; RSiena 11 s).
Deviations:
- totSim: with linear + quad + totSim RSiena stops on 6 of 8 seeds (the behaviour rate
  passes thetaBound = 50); its 2 converged runs give behaviour rates 3.6/5.4 (s.e. 4-6),
  linear 0.25, quad -0.10, totSim 1.21, while ours converge on all 5 seeds to rates
  1.32/1.82, linear 0.38, quad -0.078, totSim 1.45 (network effects agree). RSiena's targets
  equal ours, but its simulations differ: at fixed parameters (`simOnly`) its behaviour
  changes fall steeply with the totSim parameter while ours barely do. Every RSiena
  statistic we tried at totSim = -1, 1.26 and 3 is reproduced by our simulation if each
  move of an actor (up or down, not staying) costs an extra totSim parameter x mean
  similarity x outdegree, which is what an uncentered statistic for one option and a
  centered one for another would give. That reading of RSiena's output is a guess; we keep
  the manual's definition (in which the centering cancels from every change), so totSim
  estimates are not comparable with RSiena 1.6.6's. avSim agrees (above).
- **Filled in 2026-12-27** (`saom.py`, `ergm_kernel.c`, `tests/test_saom.py`), RSiena 1.6.6, s50 (cond=FALSE,
  5 seeds, means RSiena / GUESS):
  - Several behaviours: `Behaviour(alc, ...) + Behaviour(smo, ...)`, each with its own rates and
    effects (keys `alc: linear`, `rate smo 1`); effects of another behaviour take its current values
    in the dynamics and its values at the period's start in the targets (as RSiena's): effFrom(smo),
    and avXAlt/totXAlt (average/total alter value of a covariate or another behaviour, RSiena's
    avXAlt/totXAlt). Behaviour rate effects inside Behaviour: rate(egoX(v)) (RSiena's RateX),
    rate(outRate), rate(inRate) (degrees of the first network); their targets weigh each actor's
    steps. Both samplers take any number of networks and behaviours (64 at most compiled). Net +
    alc (linear, quad, avSim, effFrom(smo), avXAlt(smo), rate(outRate)) + smo (linear, quad, avAlt,
    effFrom(alc)), with egoX/simX(alc) and egoX(smo) on the network: all 22 targets equal RSiena's;
    every estimate within 0.04 s.e. (outRate 0.063 / 0.066, s.e. 0.21; avXAlt 0.101 / 0.115, 1.0;
    smo avAlt 1.598 / 1.602, 1.1; alc rates 1.10, 1.49 / 1.10, 1.47), 20-25 s (RSiena 40-48 s).
    totXAlt, the rate effects RateX and inRate, and interactions targets also equal RSiena's.
  - Interactions inside Behaviour, a:b (RSiena's behUnspInt): s_a with z_i = 1 times s_b, a must
    be z_i times something (linear, intercept, avAlt, indeg, outdeg, effFrom, avXAlt, totXAlt; the
    manual's rule, section 13.2.1). smo with avAlt, indeg, effFrom(cv) and indeg:effFrom(cv), cv a
    covariate, plus alc rate(egoX(cv)) and smo rate(inRate): estimates within 0.06 s.e. (interaction
    -1.213 / -1.269, s.e. 2.3; inRate -0.146 / -0.151; RateX -0.167 / -0.135, s.e. 0.37); 25-49 s
    (RSiena 26-58 s).
  - creation(...) and maintenance(...) inside Behaviour count only up (down) steps in the
    dynamics; their statistics are the manual's (48) and (49). RSiena 1.6.6's targets differ from
    those formulas wherever the effect depends on the actor's own value or the alters': equal for
    linear, indeg, outdeg, effFrom (endowment with the opposite sign, which doesn't change the
    estimates), but its creation quad is the sum over risers of s(z1 + dz) - s(z1), not s(z1) -
    s(z0), and for avAlt/avSim we found no formula of the waves that gives its numbers (probes
    with single movers fit the network at the start but not the alters' values). So estimates of
    those differ: alc creation(avAlt) 4.76 / 2.58, maintenance(quad) 1.67 / 0.92, quad -1.85 /
    -1.06, all within 0.15 of RSiena's s.e. (18, 6.4, 6.6; ours 2.7, 1.2, 1.1: RSiena's moments
    carry less information); the rest of that model within 0.1 s.e.
  - Up-only/down-only (manual 5.2.4): in a period where a behaviour only rose (fell) it can't go
    the other way, in both samplers; if it only rises (falls) in every period with linear free,
    saom stops with a message (RSiena: linear isn't identified).
  - Bit-identical one-network and one-behaviour fits on both engines.
- Not yet: RSiena's many other behaviour effects (avAltW, maxAlt, recipRate, avExposure, ...);
  a continuous behaviour beside an ordinal one; creation/maintenance of a continuous behaviour
  (RSiena has none); the creation/endowment targets of RSiena 1.6.6 above.

Creation and maintenance (endowment) statistics, fixed here: the manual defines the
creation and endowment functions by the same effects as the evaluation function
(sections 2.1.2 and 13.1.4: creation uses f + c, dissolution f + e), which our ministeps
already did, but gives no formula for their target statistics. RSiena's targets on s50
(13 effects, each as creation and as endowment) all match one rule: write the effect as
s_i(x) = sum_j x_ij w_ij(x); the creation statistic sums w_ij over the ties made, at the
period's end, and the maintenance statistic is minus the sum of w_ij over the ties dropped,
at the period's start; weights of the ego alone (inAct, inActSqrt, outAct, outActSqrt) are
taken at the start for creation too. For dyadic effects w_ij is the change statistic, so
nothing changed for recip; for transTrip w_ij is the two-paths i -> h -> j only (the change
statistic also counts the triplets where i -> j is the first leg), hence the old -137
against RSiena's -74 for maintenance(transTrip); likewise transTies, gwespFF, outAct and
outActSqrt, and the creation statistics of transTrip and the ego-degree effects. All 26
now equal RSiena's (cycle3 still 3 times). With outdegree + recip + transTrip +
maintenance(transTrip) (3 seeds each) we get transTrip 1.19 and maintenance -1.49 against
RSiena's 1.24 and -1.58 (about 0.1 s.e. apart); our standard errors for this nearly
collinear pair vary from seed to seed (0.29-2.1 and 0.67-4.8, RSiena 0.32-0.45 and
0.76-1.00), so the phase 3 derivative matrix needs more runs or a better estimator there
(fixed in step 4).

### 3. Testing and goodness of fit
- Wald tests for single and joint effects; score-type tests for an effect
  held at 0 (Schweinberger 2012), so adding one effect can be tested
  without refitting.
- `saomGOF`: auxiliary statistics on networks simulated at the estimate
  (indegree and outdegree distributions, geodesic distances, triad census,
  behaviour distribution), compared by Mahalanobis distance with an
  empirical p-value, as in Lospinoso and Snijders (2019). Draw them with
  `plotBox`.

Status: built 2026-12-26 (`py/guess/saom.py`, `tests/test_saom.py`). `test(cycle3)` in the
formula holds the effect at 0 (`test(fix(x, v))` at v) and the fit prints a score-type test
for each such effect, and a joint one for several, from phase 3's simulations (Schweinberger
2012's generalized score test: the held effects' deviations less what the free parameters'
deviations explain through the derivative matrix, against their covariance); `fit.tests` and
`saomTest(fit)` give the table. `saomTest(fit, recip + transTrip)` (or names as strings, e.g.
`"drink: avSim"`) is the Wald test, per effect and joint (Wald.RSiena / Multipar.RSiena).
`saomGOF(fit, stats=, samples=1000, seed=, chart=, engine=)` simulates every period at the
estimate (compiled kernel) and, summed over the periods as sienaGOF's `join=TRUE`, compares
the cumulative indegree and outdegree distributions (actors with degree <= 0..8, as
RSiena's IndegreeDistribution, checked against its observed values), geodesic distances
(ordered pairs at distance <= 1..5, and unreachable), the triad census and the behaviour's
cumulative distribution; rows as ergmGOF's plus "joint p" (Mahalanobis distance with a
pseudo-inverse covariance, p = share of simulations at least as far), `chart=true` is
ergmGOF's box chart, degree and behaviour rows link to their actors in the last wave.
Checked against RSiena 1.6.6 on s50 (outdegree + recip + transTrip + cycle3, `cond=FALSE`,
5 seeds each; means, ranges):

| quantity | RSiena | GUESS |
|---|---|---|
| Wald transTrip + cycle3 (df 2) | 67.1 (62.9-70.3) | 63.2 (51.3-73.9) |
| Wald cycle3 | 0.090 (0.063-0.133) | 0.124 (0.093-0.168) |
| Wald recip + transTrip | 129 (112-140) | 138 (114-163) |
| score test(cycle3) (outdegree + recip + transTrip) | 0.115, p 0.73-0.75, z -0.32 to -0.35 | 0.100, p 0.73-0.80, z -0.25 to -0.35 |
| score test(transTrip) (outdegree + recip; 3 seeds) | 174-207, z 13.2-14.4 | 164-193, z 12.8-13.9 |
| GOF joint p indegree | 0.488 (0.455-0.515) | 0.482 (0.401-0.544) |
| GOF joint p outdegree | 0.437 (0.407-0.462) | 0.433 (0.401-0.473) |
| GOF joint p triad census | 0.005 (0.002-0.008) | 0.005 (0.002-0.007) |
| GOF joint p geodesic distances | 0.001-0.004 | 0.000-0.002 |

All within simulation noise (the Wald differences follow the standard errors' seed-to-seed
spread). saomGOF with all four statistics takes 1.1-1.8 s on s50 (2.1 s on the Python
engine), RSiena's four sienaGOF calls 8-11 s after a `returnDeps=TRUE` fit.
Deviations:
- saomGOF simulates afresh instead of keeping phase 3's networks (RSiena's returnDeps), so
  it works on any fit and the fit stays small.
- RSiena has no geodesic distance function built in (the manual's example defines one); ours
  is checked against the same definition written in R with sna's geodist.
- **Filled in 2026-12-27** (`py/guess/saom.py`, `tests/test_saom.py`), RSiena 1.6.6, s50, 5 seeds, means
  and ranges RSiena / GUESS:
  - One-step estimates (Schweinberger 2012; manual section 9.2.1): one Newton step from phase 3,
    theta - D^-1 (mean statistics - targets), over all parameters; RSiena's printed one-step estimates
    equal this formula from its own `dfra` and `sf` exactly. The fit's printout lists them, `fit.onestep`
    holds them and `saomTest(fit)` gives the tested effect's as "one-step". outdegree + recip +
    transTrip + test(cycle3) + test(inPop): cycle3 -0.188 (-0.240 to -0.163) / -0.135 (-0.152 to
    -0.105), inPop -0.126 (-0.131 to -0.120) / -0.134 (-0.140 to -0.127), transTrip 0.775 / 0.745,
    outdegree -2.250 / -2.214 (all within 0.2 s.e. of the freed effects' estimates); 2.5-3.4 s a fit.
  - `saomGOF(join=false)`, sienaGOF's `join=FALSE`: a row per period, each with its joint p. Same
    model without the tests: indegree period 1 0.710 (0.685-0.732) / 0.736 (0.720-0.749), period 2
    0.696 (0.667-0.736) / 0.729 (0.689-0.760); outdegree 0.467 / 0.467 and 0.385 (0.332-0.459) /
    0.340 (0.300-0.377); triad census 0.053 / 0.049 and 0.048 / 0.035.
  - `twoTailed=true`: p = 2 min(P(simulated distance >= observed), P(<=)), capped at 1 (RSiena's
    0.93 for its one-tailed 0.465). Indegree 0.964 (0.910-0.988) / 0.942 (0.878-0.972).
  - Behaviour GOF against sienaGOF's BehaviorDistribution (outdegree, recip, transTrip, egoX/altX/
    simX(alcohol), Behaviour(alcohol, linear + quad + avSim)): observed counts equal; joint p 0.951
    (0.944-0.968) / 0.951 (0.933-0.964); per period 0.432 / 0.469 and 0.863 / 0.836.
  - Missing values, as sienaGOF (manual section 6.15.4): ties missing at either end of a period count
    as 0 and behaviour values missing then as missing, in observed and simulated networks alike; a
    tie fixed at the period's start keeps that value in the observed end. s50 with missing rows (3, 7
    in wave 2, 12 in wave 3): observed counts equal; indegree 0.259 (0.225-0.312) / 0.244
    (0.212-0.310), outdegree 0.489 / 0.470. With 3 missing alcohol values too: behaviour 0.975
    (0.963-0.987) / 0.971 (0.953-0.988), per period 0.492 / 0.519 and 0.849 / 0.863, indegree 0.309 /
    0.318.
  - Not done: GOF corrected for tested effects (sienaGOF's `tested=`, the modified Mahalanobis
    distances of Lospinoso & Snijders 2019). RSiena's per-effect one-step parameter vectors
    (`oneStepSpecs`) equal ours (theta - D^-1 dev with only that tested effect freed) to 5 digits,
    but its predicted distances (e.g. 3.01 and 1.17 for inPop in the two periods) don't follow from
    the linear approximation E[a] + cov(a, score) (theta' - theta) with the same covariance (4.81,
    2.63; no scaling of that step gets below 2.5 in period 2), nor from the variants tried (all
    periods' scores, scores less their regression on the statistics). The paper's estimator (with
    "control variates for the score function", RSiena's 2015 change log) isn't in the manual or the
    help pages, and its text wasn't reachable here, so this waits for the paper.

### 4. Data features real panels need
- Composition change (actors joining and leaving between waves, Huisman
  and Snijders 2003), using node spells.
- Structural zeros and ones (ties that can't exist or can't end).
- Missing data: ties and behaviour missing in some waves (the manual's
  approach of imputing from the previous wave and dropping them from the
  moments).
- Rate effects (rates depending on degree or covariates) and
  time-heterogeneity tests across periods.

Status: built 2026-12-26 (`py/guess/saom.py`, `tests/test_saom.py`). Checked against RSiena 1.6.6
on s50 (`cond=FALSE`): targets equal RSiena's exactly in every case below, expected statistics at
fixed parameters (`simOnly`, 2000 runs each) agree within 2 Monte Carlo s.e. except for leavers, and
estimates (5 seeds each unless said) as follows.
- **Missing data.** `saom(..., missing=[None, ["3", "7"], ["12"]])`: per wave, the actors whose ties
  out are missing (non-response), or an n x n matrix; a behaviour value of None is missing. As the
  manual (section 5.3.2): ties are imputed with 0 in wave 1 and the last observed value later;
  behaviour with the last observed value, else the next, else the wave's mode; the moment equations
  (observed and simulated alike) count a tie only if observed at both ends of the period. RSiena's
  targets showed the behaviour rules the manual leaves out, which we follow: network effects of the
  behaviour drop actors missing at the period's start (simX: their pairs' similarity is 0);
  behaviour effects count egos and alters observed at both ends (avSim averages over the observed
  alters); the mean similarity is pooled over observed pairs. s50 with 4 missing rows and 100
  structural zeros: rates 6.26-6.33 / 4.89-4.96 (RSiena 6.28-6.35 / 4.87-4.93), outdegree -2.64 to
  -2.65 (-2.64 to -2.65), recip 2.51-2.55 (2.51-2.53), transTrip 0.607-0.611 (0.61-0.62). s50
  co-evolution with 4 missing alcohol values (3 seeds): every estimate within 0.1 s.e. of RSiena's,
  e.g. simX 1.44-1.47 (1.45-1.50), avSim 4.39-4.55 (4.34-4.67), linear 0.39-0.41 (0.40).
- **Structural zeros and ones.** `structural=` an n x n matrix (or one per wave) with RSiena's codes,
  10 and 11. A tie fixed at a period's start can't change in it (the kernel masks it, so this stays
  compiled); one fixed only at the end is set there before the statistics; the target replaces the
  observed end by the fixed start value (manual section 5.3.1).
- **Composition change** (Huisman & Snijders 2003). An actor absent from some saved states is present
  over each run of waves it is in; with makeFromWaves, a node spell [a, b) makes it present from a to
  b - 1 in waves from 0, so fractions place joins and leaves between waves ([0.5, 3) joins halfway
  through the first period). As RSiena's option 1: no ties before joining, a leaver's ties carried
  forward (and counted); while absent an actor gets no opportunities and no ties are made or dropped
  to it. Joiners agree with RSiena (actors 5 and 20 joining at 1.5 and 2: rate 1 6.45-6.49, RSiena
  6.55-6.64; others within 0.13 s.e.). Leavers don't: RSiena 1.6.6 keeps an actor that leaves exactly at
  a wave active through the next period (its simulated statistics equal ours with the actor
  present), and with a leaver mid-period (2.5) its simulated period has about 4 fewer ties and
  13 fewer transitive triplets than ours, in a way the manual doesn't describe; we keep the
  manual's definition. With two joiners and two leavers RSiena's estimates are 0.1-0.3 s.e. from ours.
- **Rate effects.** `rate(outRate)` and `rate(inRate)` (also `rate(outdegree)`), with the current
  degree in the rate; the target, as RSiena's, weighs each actor's changes by its degree at the
  period's start. The ministeps then run in time order (Gillespie) and each rate's score is its
  events less its integrated rate. outdegree + recip + rate(inRate): rates 2.03-2.09 / 1.61-1.66,
  inRate 0.375-0.387 (RSiena 1.98-2.12 / 1.56-1.70, 0.369-0.394), others within 0.05 s.e.; with
  rate(outRate), RSiena's fits mostly don't converge (overall maximum ratio 0.17-0.39; outRate
  0.31-0.35 against our 0.28-0.30, about 0.25 s.e.), but expected statistics at fixed parameters agree.
- **Time heterogeneity.** `saomTest(fit, time=true)`: Lospinoso et al. (2011)'s score-type test from
  the fit's phase 3, a dummy per estimated effect and later period (its statistic and score in that
  period alone) through `score_test`; rows per dummy, per effect (more than 2 periods) and joint.
  s50 outdegree + recip + transTrip + cycle3: joint p 0.36-0.43 (RSiena sienaTimeTest 0.36-0.41),
  per-effect chi-squared outdegree 0.05-0.13 (0.06-0.11), recip 0.90-1.19 (0.88-0.94), transTrip
  0.34-0.52 (0.26-0.37), cycle3 0.33-0.50 (0.30-0.33).
- **Standard errors of nearly collinear effects.** The cause: our derivative matrix was the
  covariance of the summed statistics with the summed score functions, which includes the
  cross-period terms (period 1's statistic against period 2's score); those are 0 in expectation
  but add noise, and with transTrip and maintenance(transTrip) the matrix is close to singular, so
  the noise reached the s.e. (and the rates'). RSiena's derivative matrix has exact zeros there. We
  now sum each period's covariance (`_deriv`), and when a jackknife over the phase 3 runs says
  an effect's s.e. would still move by more than 15%, phase 3 runs again (up to 4 times
  `phase3=`, with a note in the fit). s50 outdegree + recip + transTrip + maintenance(transTrip):
  s.e. of transTrip / maintenance before 0.30-0.59 / 0.66-1.43 over 5 fits (at fixed parameters,
  20 phase-3 seeds: 0.29-2.0 / 0.69-4.7, rate 2 up to 3.4); after 0.31-0.44 / 0.72-1.00 over 8 fits
  (RSiena: 0.32-0.46 / 0.76-1.07 over 8 fits; 0.31-0.62 / 0.68-1.40 over 30 phase-3 seeds). Models
  without such a pair don't trigger the extra runs.
- The compiled kernel runs all of the above (2026-12-26): missing data, structural values,
  composition change at whole waves and within periods, degree rate effects and a Behaviour with
  absent actors (docs/archive/WASM_PLAN.md, phase 4). s50 fits that took 31-105 s in Python's sampler take
  1.7-4 s; both engines' simulated statistics agree within noise.
- **Filled in 2026-12-27** (`py/guess/saom.py`, `tests/test_saom.py`), RSiena 1.6.6, s50 with joiners
  and leavers (actor 5 joins at 1.5, 20 at wave 2, 10 leaves at wave 2, 30 at 2.5; NA codes for the
  absent waves; outdegree, recip, transTrip), 5 seeds, means RSiena / GUESS:
  - `saom(..., composition=k)`, sienaCompositionChange's option: 2, a leaver's ties after leaving
    are missing (left out of the moments); 3, every absent actor's ties are; 4 ("not available at
    present" in RSiena 1.6.6), everybody stays in and absent actors' ties are structural zeros at the
    waves they're absent from, compared with RSiena run on those structural zeros. Targets equal
    RSiena's in all four. Estimates, option 2: rates 6.52, 5.49 / 6.42, 5.33 (s.e. 1.1, 0.95),
    outdegree -2.587 / -2.599, recip 2.360 / 2.370, transTrip 0.600 / 0.595; option 3: 6.36, 5.47 /
    6.24, 5.32, -2.589 / -2.603, 2.343 / 2.349, 0.607 / 0.601; option 4: 6.20, 5.50 / 6.19, 5.50,
    -2.596 / -2.597, 2.337 / 2.347, 0.607 / 0.598. (Option 1's leavers differ as described above.)
    8-11 s a fit (compiled).
  - Option 4 brought out a rule for changing structural values: RSiena's rate target (the distance)
    leaves out ties fixed only at the period's end; `_stats` now does too (period 2 above: 100, was
    117). Fits with structural values that change between waves move accordingly; others are
    unchanged.
  - GOF with joiners and leavers: sienaGOF works only with NA codes for absent actors (manual 5.3.3);
    saomGOF treats the ties and values of actors absent at either end of a period as missing.
    Observed counts equal; indegree joint p, options 1-4: 0.412 / 0.440, 0.455 / 0.468, 0.426 / 0.441,
    0.397 / 0.434.
  - Time test with composition change (sienaTimeTest joint p): option 2 0.30-0.36 / 0.35-0.39,
    option 3 0.24-0.34 / 0.31-0.39, option 4 0.33-0.40 / 0.35-0.45; option 1 0.21-0.23 / 0.38-0.44,
    probably from the leaver difference above (option 4, whose leavers are structural zeros, agrees).
  - Missing covariate values (manual 5.3.2; as_covariate_rsiena's imputationValues): the mean, or
    `impute={field: other field}`'s values, in the dynamics, and every contribution that needs a
    missing value left out of the moments: egoX/altX/egoXaltX by ego or alter, simX by pair, with the
    similarity centered over the observed pairs (and their creation/maintenance weights alike). s50
    with alcohol missing for 3 actors: targets equal RSiena's with and without imputationValues.
    egoX, altX, simX: mean imputation simX 0.852 / 0.849 (s.e. 0.35), egoX 0.006 / 0.004, altX
    -0.024 / -0.025, rates 6.68, 5.31 / 6.66, 5.32; imputation values (5, 1, 3) simX 0.819 / 0.825,
    rates 6.59, 5.27 / 6.54, 5.31.
  - creation/maintenance(simX(z)) (and sameX) of a Behaviour with missing values count only pairs
    observed at the period's start: targets equal RSiena's (creation 4.277, 3.289; endowment -1.618,
    -3.063; were 4.875, 3.386 and -1.417, -3.660).
- **Changing covariates** (RSiena's varCovar; built 2026-12-28 for the R4SNA check, docs/archive/R4SNA_PLAN.md
  batch N): `saom(..., changing=["smoke"])` reads each period's values from the wave it starts at
  (the last wave's never), centered over those waves, with simX's mean similarity over the periods'
  pairs (RSiena's `mean` and `simMean` attributes: Glasgow's tobacco 1.3101 and 0.7415). Network
  effects (egoX, altX, simX, sameX, egoXaltX, interactions) and a behaviour's effFrom / avXAlt /
  totXAlt of it follow the period (`Data.m`, set by the simulation and the targets); the compiled
  sampler gets a table per period (`_saom_spec(data, effs, m)`; the C code is unchanged), and its
  rows equal Python's in every period (test_changing_covariate). Glasgow 129 Model 2 (sex coCovar,
  smoking varCovar), 3 seeds (1108, 1, 2): smoking ego 0.071, 0.073, 0.073, alter 0.106, 0.109,
  0.106, similarity 0.373, 0.375, 0.377 (s.e. 0.06, 0.06, 0.12) against RSiena's 0.073, 0.112,
  0.381 (seed 1108); kernel and Python simulations at fixed parameters agree within 2.2 Monte Carlo
  s.e. on all 22 per-period statistics. The fit's notes list the means it centers on (`fit.means`).
- Not yet: sameX and dyadic covariates with missing values, and behaviour effects of a covariate
  (effFrom) with missing values. (Several behaviours: step 2.) Changing covariates in rate effects
  (`rate(egoX(v))`) or with method="ml"/"bayes" (refused), and changing dyadic covariates
  (varDyadCovar).

### 5. Beyond one network
- Several groups estimated together (sienaGroup-style; e.g. many
  classrooms) and a meta-analysis of separate fits (Snijders and Baerveldt
  2003, siena08-style).
- Two networks co-evolving (friendship and advice), and two-mode networks
  (people and activities).
- Continuous behaviour (Niezink and Snijders 2017) and maximum likelihood or
  Bayesian estimation: later, only if asked (built 2026-12-27: see step 7).

Status: built 2026-12-26 (`py/guess/saom.py`, `tests/test_saom.py`), checked against RSiena 1.6.6
(`cond=FALSE`, 5 seeds each unless said; RSiena's data stay in the scratchpad).
- **Groups** (sienaGroupCreate). `saom(f, waves=[["a1", "a2"], ["b1", "b2", "b3"]])` (a list of waves
  per group) or `saom(f, waves=[...], group=classroom)` (one set of saved states split by a node field;
  ties between groups are dropped). Each group's periods run on their own with their own basic rates
  (keys `rate g1 1`, or `rate <value> 1` with group=); every other parameter is shared. Actor covariates
  are centered by the mean over all groups' actors and simX uses the range over all groups with each
  group's own mean similarity (the manual, section 12.1); a Behaviour keeps per-group centering, which
  gives RSiena's targets exactly on our check. `Groups` in saom.py stacks the groups' periods, so groups
  run in the compiled kernel unchanged. s50 split into actors 1-25 and 26-50 (outdegree, recip,
  transTrip, egoX/simX of wave-1 alcohol): targets equal RSiena's; means over 5 seeds RSiena / GUESS:
  rates 5.54, 3.39, 3.02, 3.15 / 5.53, 3.39, 3.00, 3.18; outdegree -3.167 / -3.164, recip 3.105 /
  3.108, transTrip 0.683 / 0.678, egoX 0.000 / 0.004, simX 0.739 / 0.728 (all within 0.05 s.e.; s.e.
  within 10%); 1.4 s per fit (RSiena about 2 s). With alcohol as a Behaviour (linear, quad, avSim, and
  egoX/altX/simX on the network) every estimate is within 0.1 s.e., e.g. avSim 2.31 / 2.29 (s.e.
  1.8), simX 1.42 / 1.43; 2.3 s.
- **Meta-analysis** (siena08, Snijders & Baerveldt 2003). `saomMeta([fa, fb, ...], bound=10)`: per
  effect present in every fit, the maximum likelihood mean and standard deviation of the true values,
  the mean's s.e., z and p, T^2 (all zero, N df), Q (all equal, N - 1 df) and Fisher's combinations of
  right and left one-sided p-values (2N df); fits with s.e. above bound or the effect fixed are left
  out. On six fits' values all of these equal siena08's (mu.ml, mu.ml.se, sigma.ml, Tsq, Qstat,
  pttilde, cjplus, cjminus and their p) to 4+ digits. Filled in 2026-12-27: siena08's IWLS estimates
  (`iwls`: weights 1 / (sd^2 + se_j^2), sd^2 the weighted residual variance over 1 - sum h_j^2 less
  the weighted error variance, iterated until the residuals change by less than 1e-4 relatively; the
  mean's s.e. is that residual s.d. over sqrt(N)), worked out from iwlsm's numbers on designed inputs;
  95% profile-likelihood intervals of the mean and s.d. (chi-squared(1)); p of the mean on t with N - 1
  df, as siena08 prints (the column is now t); and for effects held with test(...) in every fit,
  Fisher's combinations of the score tests' one-sided p-values (scoreplus, scoreminus). On the six
  fits and on three s50 fits with test(cycle3) + test(inPop): IWLS mean, s.e. and s.d., intervals,
  the printed p and the score combinations all equal siena08's to 4-6 digits (the interval ends to
  5e-5, from its grid).
- **Two networks** (Snijders, Lomi & Torló 2013). `saom(outdegree + recip + crprod + Network(advice,
  outdegree + recip + crprod + to), waves=[...])`: `Network(w, effects)` names the second network, a
  0/1 edge field or a value of the edge field `relation` (GUESS's convention for several relations);
  the first network is the other edges, or `net=` names it the same way. Keys `rate advice 1`,
  `advice: crprod`. Cross-network effects, the core set of the manual's section 6.5 plus inPopIntn:
  crprod, crprodRecip, crprodMutual, outActIntn and inPopIntn (RSiena's default p = 2: square roots
  of degrees, less the root of the mean degree over all waves), `fromW` (RSiena's `from`, a Python
  keyword), `to` and `closure`; each takes the other network's name or nothing. Targets take the
  other network at the period's start; all 24 targets of a model with all eight on both networks
  equal RSiena's. A synthetic 50-actor panel (s50 friendship start, advice made by our simulator;
  friend: outdegree, recip, transTrip, crprod; advice: the same and to): means RSiena / GUESS
  rates 4.49, 6.25, 4.40, 2.79 / 4.46, 6.25, 4.40, 2.81; friend crprod 0.515 / 0.510 (s.e. 0.5),
  advice crprod 2.026 / 2.029 (0.46), advice to -0.133 / -0.138 (0.6), the rest within 0.05 s.e.
  110-140 s per fit in the Python sampler, RSiena 11 s; compiled into the kernel (2026-12-26, see
  docs/archive/WASM_PLAN.md), 5.0-5.2 s, seeds 1-3, every estimate within 0.1 s.e. of the Python sampler's.
  A Behaviour with two networks (it reads the first) runs compiled too.
- **Two-mode networks** (Koskinen & Edling 2012). `saom(outdegree + cycle4 + inPopSqrt + egoX(age) +
  altX(members), waves=[...], bipartite=kind)`: the node field's first value marks the actors, the other
  the second mode (as ergm's bipartite=); edges may be undirected and are read from actor to
  activity. The network is held as a one-mode one with structural zeros everywhere but actor ->
  activity and no rate for the second mode, so the compiled kernel runs it (cycle4 added to
  ergm_kernel.c). Effects: outdegree, outAct(Sqrt), inPop(Sqrt), cycle4, egoX (centered over the
  actors), altX (over the second mode), egoXaltX, X; others are refused. cycle4 counts actor i's
  four-cycles, twice the manual's formula and RSiena's reported target: RSiena's ministeps use the
  doubled change (its expected statistics at fixed parameters, simOnly, match ours only so), so the
  estimates are RSiena's. A synthetic 40 x 12 panel (outdegree, cycle4, inPopSqrt, egoX, altX):
  RSiena / GUESS rates 3.30, 2.75 / 3.29, 2.77; outdegree -3.90 / -3.87 (s.e. 0.46), cycle4 0.054 /
  0.050 (0.021), inPopSqrt 0.799 / 0.798, egoX 0.250 / 0.254, altX 0.214 / 0.219; 2 s per fit
  (RSiena 3 s). With outActSqrt too neither converges (overall ratio 0.5-0.98 both).
- **Filled in 2026-12-27** (`py/guess/saom.py`, `saomviz.py`, `ergm_kernel.c`; `tests/test_saom.py`,
  `tests/test_saomviz.py`), checked against RSiena 1.6.6 as above (5 seeds each, means and ranges):
  - `simulateSAOM`, `saomGOF`, `saomPath` on group, two-network and two-mode fits. Groups: as the
    manual (section 6.15.3) says, sienaGOF checks one group at a time (`groupName=`), then the
    p-values are combined; `saomGOF` does each group (rows get a `group` column; `group=` picks
    one) and adds Fisher's combination per statistic ("combined p"; the inverse normal one is
    printed). s50 halves (outdegree, recip, transTrip, egoX/simX(alc)), joint p RSiena / GUESS:
    group 1 indegree 0.509 (0.499-0.515) / 0.504 (0.475-0.525), outdegree 0.721 / 0.730, triads
    0.660 / 0.675; group 2 indegree 0.249 (0.193-0.286) / 0.251 (0.218-0.293), outdegree 0.589 /
    0.566, triads 0.098 / 0.101. 0.7-0.8 s for the three statistics on both groups (RSiena's six
    sienaGOF calls 6.6-7.0 s after a `returnDeps=TRUE` fit). Two networks: `network=` names the one
    checked (default the first). The synthetic friend/advice panel: friend indegree 0.920 / 0.920,
    outdegree 0.866 / 0.863, triads 0.314 / 0.302; advice 0.699 / 0.718, 0.887 / 0.890, 0.276 /
    0.329. Two-mode: the actors' outdegrees and the second mode's indegrees (distances and triads
    are refused). RSiena's Indegree/OutdegreeDistribution zero the "diagonal" of the actors x
    activities matrix (ties actor k -> activity k; its observed counts on our 40 x 12 panel equal
    the waves' only after `diag(Y) <- 0`), so we compare under that quirk but keep the plain
    counts: indegree 0.778 (0.741-0.803) / 0.731 (0.682-0.768), outdegree 0.520 / 0.531; 0.5 s
    (RSiena 1.3 s). `simulateSAOM`: group=field groups share the saved states, groups given as
    lists of waves get `sim_g1_2` and so on; both networks are saved, each tie marked by its edge
    field or relation; two-mode ties are undirected when the waves' were. `saomPath(network=,
    group=)` plays one network (the other stays) or one group; two-mode ties from the actors.
  - `missing=` and `structural=` with groups: one entry per group, each as for one group. s50
    halves with 2 + 1 missing rows and 40 structural zeros per group: targets equal RSiena's;
    rates 4.88, 2.72, 2.67, 2.29 / 4.85, 2.73, 2.64, 2.31, outdegree -3.014 / -3.010 (s.e. 0.25),
    recip 2.863 / 2.858, transTrip 0.904 / 0.899; 1.1 s (RSiena 2 s).
  - A Behaviour of a two-mode network's actors: effects linear, quad, outdeg, effFrom, and egoX of
    it on the network. The second mode's values count as missing (never in the statistics) and it
    gets no behaviour opportunities (a mask in both samplers). A synthetic 40 x 12 panel with a
    5-level behaviour (outdegree, inPopSqrt, egoX(z); linear, quad, outdeg): all ten targets equal
    RSiena's; outdegree -2.546 / -2.540 (s.e. 0.38), inPopSqrt 0.544 / 0.542, egoX 0.436 / 0.439,
    linear -0.988 / -1.000 (0.67), quad -0.407 / -0.408, outdeg 0.442 / 0.446, rates within 0.05
    s.e.; 1.4-1.7 s (RSiena 2.5 s).
  - The second network: `missing=` and `structural=` hold for both networks (its fixed ties are
    masked in both samplers, its missing ties left out of its statistics), and `rate(...)` inside
    `Network(...)` gives it rate effects (egoX, outRate, inRate on its own degrees; the kernel's
    second-network rate is now per actor). Friend/advice with 3 missing rows and 100 structural
    zeros: all 13 targets equal RSiena's, every estimate within 0.07 s.e. (advice transTrip 0.717 /
    0.662, s.e. 0.85; the rest closer), 5 s (RSiena 11 s). With advice rate(egoX(v)) +
    rate(inRate): targets equal; egoX -0.062 / -0.064 (s.e. 0.11), inRate -0.288 / -0.286 (0.35),
    the rest within 0.05 s.e.; 8-9 s (RSiena 16 s).
  - One-network fits, GOF, simulateSAOM and paths are bit-identical to before for a given seed on
    both engines.
- **Filled in 2026-12-27** (`saom.py`, `ergmkernel.py`, `tests/test_saom.py`), RSiena 1.6.6, 5 seeds:
  - Any number of networks: one `Network(name, effects)` per extra network; with three or more a
    cross effect names the network it reads (`crprod(esteem)`), and the first needs `net=`.
    `missing=` and `structural=` take a dict by network name (`missing={"advice": [...]}`; a plain
    value still holds for all). Composition change works with several networks (an absent actor
    is absent from all; each network constrained as the first). s50 friendship (net) with two
    permuted copies of it as est and adv, actor 5 joining at wave 2 in all three, and actor 3's adv
    row missing at wave 2 (net: outdegree, recip, transTrip, crprod(est); est: outdegree, recip,
    crprodRecip(net); adv: outdegree, recip, crprod(net), to(est)): all 17 targets equal RSiena's,
    every estimate within 0.08 s.e. (crprod 0.160 / 0.163, s.e. 0.43; crprodRecip 0.543 / 0.533;
    adv crprod -0.599 / -0.595; to 0.262 / 0.244, 0.30; rates within 0.08 s.e.), 21-34 s (RSiena
    49-70 s).
  - A two-mode network beside a one-mode one (`bipartite=` with Network terms): each network is
    two-mode if its ties join the modes, one-mode among the actors if they don't; the second
    mode never acts in either and the one-mode network's ties to it are structural zeros.
    Covariates are centered over the actors (altX on the two-mode network over the second mode),
    simX and X() over the actors' pairs, outActIntn/inPopIntn's centering over the right node
    set; saomGOF of the one-mode network works over the actors. Mixed cross effects, as manual 6.5
    allows: on a one-mode X with a two-mode W, fromW (RSiena's "from", shared activities) and
    outActIntn; on a two-mode X with a one-mode W, to and outActIntn; two two-mode networks: crprod,
    outActIntn, inPopIntn. s50 friendship + a synthetic 50 x 5 activities network from alcohol and
    smoking (net: outdegree, recip, transTrip, egoX/simX(alcc), outActIntn(act), fromW(act); act:
    outdegree, inPopSqrt, egoX(alcc), outActIntn(net), to(net)): all 16 targets equal RSiena's, every
    estimate within 0.05 s.e. (fromW 0.262 / 0.265, s.e. 0.24; to 0.558 / 0.556; outActIntn 1.048 /
    1.060, 1.3; act outdegree -0.359 / -0.340, 0.95), 14-24 s (RSiena 15-32 s).
  - Behaviour effects of a two-mode network that read the second mode: avXAlt/totXAlt of a
    second-mode covariate (RSiena's "alter's (act) av average/total"). Synthetic 50 x 5 panel with
    smoking (linear, quad, outdeg, avXAlt(av), totXAlt(av)): targets equal; avXAlt 0.589 / 0.535
    (s.e. 2.4), totXAlt -0.276 / -0.245 (1.3), quad 2.26 / 2.17 (0.42; RSiena's seeds 2.15-2.55,
    ours 2.15-2.19), the rest within 0.1 s.e.; 6-8 s (RSiena 9-11 s).
  - Not yet: RSiena's other two-mode behaviour effects that read the second mode (popAlt,
    avInAltDist2, totInAltDist2, avInSimDist2: they need the whole network in the behaviour
    statistics, both samplers) and its many other mixed cross effects (sharedTo, toAny, JoutMix,
    ...); structural= with bipartite=.

### 6. Where GUESS can show more than RSiena
- Built 2026-12-26 (`saomPath`, py/guess/saomviz.py): animate a simulated
  wave-to-wave path ministep by ministep, coloured by behaviour, to show
  selection and influence happening. One Python run of the period
  (`_period(..., rec=)` records each ministep; the C kernel is untouched)
  is written onto the period's first wave as time: each tie gets ranges
  over the change numbers, and a Behaviour's field and colour (viridis)
  get timed values, so `showTime(k)` and the Timeline bar play it with the
  layout fixed. Rows give each change and facts about that moment
  (reciprocation, two-paths closed, the two behaviour values, toward or
  away from friends' mean), not a cause. Needs `waves=` saved states.
  Not done: `morph`-style tweening between changes.
- Link the GOF chart's misfit back to the actors and ties behind it.
- Built 2026-12-26: a SAOM tab in the ERGM Workbench app (pick effects,
  fit, check convergence, GOF): waves as saved states (a button makes
  Sampson's), checkboxes for common network effects plus free text, an
  optional Behaviour, fit and fit-again (`start=`), the estimates with
  the overall maximum convergence ratio, a path slider with Play
  (`saomPath`), and `saomGOF`. Tested in web/e2e/statnetapp.spec.ts.
- Recipes: "Do friends become alike, or do alike people become friends?"
  (s50 smoking or alcohol, via the data loader), "Is reciprocity or
  transitivity driving change?" (Sampson's waves, repo data).

### 7. Maximum likelihood, continuous behaviour, Bayesian estimation (the extras of step 5)

Status: built 2026-12-27 (`py/guess/saomml.py`, `saom.py`, `ergm_kernel.c`; `tests/test_saom.py`,
`web/e2e/ergmkernel.spec.ts`), checked against RSiena 1.6.6 (5 seeds each; data in the scratchpad only).
- **Maximum likelihood** (`saom(..., method="ml", mult=5)`; RSiena's maxlike=TRUE, Snijders, Koskinen &
  Schweinberger 2010). Each period's unobserved changes are a chain of ministeps from one wave to the
  next; with the period's length integrated out its probability is exp(-n lam) lam^R / R! times the
  choice probabilities, so its score is R / lam - n for the rate and the method of moments' score
  functions for the effects. Metropolis-Hastings over such chains (our proposals, after the paper's:
  insert or delete a no-change step, permute a stretch of 2 to 40 steps with the length adapted, insert
  or delete a cancelling pair of identical steps; each keeps the ends), `mult` x the observed changes
  proposals per draw (RSiena's mult); Robbins-Monro on "expected score = 0" with the observed
  information (mean complete-data information less the scores' covariance; Louis) as its matrix; the
  s.e. from that information, phase 3 run longer (up to 4x) if it isn't positive definite. Checked
  exactly: on 3 actors (64 networks) the chains' mean score and information equal the finite-difference
  gradient and Hessian of the exact log-likelihood (matrix exponential of the generator), in Python and
  in the kernel (`saom_ml`). s50, outdegree + recip + transTrip, means RSiena / GUESS: rates 6.00, 5.06 /
  6.15, 5.18 (0.16 and 0.12 s.e.), outdegree -2.655 / -2.652, recip 2.219 / 2.227, transTrip 0.709 / 0.708
  (all within 0.04 s.e.); median s.e. 0.81, 0.86, 0.111, 0.181, 0.072 / 1.17, 0.85, 0.106, 0.177, 0.072 (the
  rates' s.e. swing from seed to seed in both: 0.61-1.42 / 0.69-1.63); scores' autocorrelations 0.4-0.6 in
  both at mult=5, overall maximum ratios 0.25-0.48 in both. 106 s per fit (RSiena 260-300 s). A behaviour,
  missing and structural values, absent actors, rate(egoX(v)) and groups: see "ML and Bayes extras" below.
- **Continuous behaviour** (`Behaviour(z, avAlt + indeg, continuous=true)`; Niezink & Snijders 2017).
  Between the network's ministeps z (centered) drifts as dz = tau (a z + d) dt + sqrt(tau) dW: a the
  feedback, d the intercept plus the other effects' statistics per unit of z_i (avAlt, indeg, outdeg,
  effFrom), taken at each span's start, tau a time scale per period (keys `scale z 1`); each span is the
  linear SDE's exact Gaussian step (with RSiena's help-page example, dZ = [aZ + b] dt + dW over time tau,
  its null-model start values agree). Targets: the squared change per period (scales), next times last
  value (feedback), the effects' discrete statistics at the next value with the network at the start;
  all equal RSiena's on s50 alcohol. The SDE's variance parameters (scales, feedback) get their
  derivatives by central differences with common random numbers (their score functions sum over many
  short steps: too noisy, and fits wandered off); the others keep score functions. Python first, then the
  kernel (`sa_sde`, 4x faster). s50, outdegree + recip + transTrip + alcohol (centered) with avAlt, means
  RSiena (firstg=0.1, diagonalize=0.9 as its tutorial; with the defaults one of two seeds diverged) /
  GUESS: rates 6.54, 5.26 / 6.51, 5.26, scales 0.828, 0.990 / 0.831, 0.989, outdegree -2.649 / -2.646,
  recip 2.423 / 2.426, transTrip 0.610 / 0.605, feedback -0.729 / -0.730, intercept 0.223 / 0.226, avAlt
  0.747 / 0.745: all within 0.05 s.e. Median s.e. RSiena / GUESS: feedback 0.19 / 0.18, intercept 0.13 /
  0.12, avAlt 0.34 / 0.30, scales 0.17, 0.22 / 0.20, 0.24 (RSiena's swing: scale 2 0.11-8.7, avAlt
  0.26-0.67; ours 0.23-0.25 and 0.27-0.33). 18 s per fit (RSiena 10 s). saomGOF's "behaviour" statistic
  for it counts actors at or below the observed deciles.
  Filled in 2026-12-27: a continuous behaviour with two or more networks, absent actors (joiners
  and leavers don't move while absent), missing values (imputed as an ordinal behaviour's, the
  wave's mean if never observed; left out of every target) and groups (centered by the mean over
  all groups; RSiena takes the raw values as one scale). Data: s50 alcohol plus a fixed fraction,
  centered. Two networks (net and its reverse, est with crprod): all 14 targets equal RSiena's; every
  estimate within 0.05 s.e. (feedback -0.635 / -0.638, avAlt 0.609 / 0.614, crprod -0.205 / -0.222
  (s.e. 0.7), scales 1.365, 1.637 / 1.358, 1.627); 104-124 s (RSiena 40-44 s). Actor 5 joining at
  wave 2: targets equal; within 0.05 s.e. (feedback -0.626 / -0.627, avAlt 0.597 / 0.598); 52-61 s
  (RSiena 17-19 s). Missing values and groups: targets equal RSiena's but for the centering (GUESS
  centers z by its mean, RSiena doesn't: only the intercept moves, and on centered data they agree).
  Not yet: two-mode (RSiena's continuousBipartiteObjective effects), missing ties, interactions
  (RSiena 1.6.6 takes their targets but its estimation doesn't move them: "turned off" per its
  changelog), saomPath (no ministeps to play), the time test (sienaTimeTest refuses this model:
  its time dummies are linearly dependent), ML, and a continuous behaviour beside an ordinal one.
- **Bayesian estimation, one group** (`saom(..., method="bayes", prior=10, phase3=1000)`; Koskinen & Snijders
  2007, RSiena's sienaBayes without the groups and random effects of Koskinen et al. 2015). One Markov
  chain over the parameters and the periods' chains of ministeps: each iteration moves the chains as
  method="ml" does, draws each rate from its posterior given its chain (flat prior: Gamma(ministeps + 1,
  n)), then 5 random-walk Metropolis steps of the effects (normal prior N(0, prior^2); proposals from the
  inverse complete-data information, scaled toward a quarter accepted in the warm-up of max(200, phase3 /
  2) iterations); `phase3` draws kept (`fit.draws`), printed as posterior means, s.d. and 95% intervals.
  The kernel's `saom_ml` now also returns the chain's log-probability (one replay with no proposals
  gives the effects' likelihood). RSiena has no single-group Bayesian estimator (its manual: multilevel
  only, now multiSiena, which isn't installable here), so we compare with RSiena's maximum likelihood on
  s50 (outdegree + recip + transTrip, 5 seeds): posterior means rates 6.57, 5.34, outdegree -2.658, recip
  2.249, transTrip 0.701 against RSiena's ML 6.00, 5.06, -2.655, 2.219, 0.709 (effects within 0.17 s.e.;
  the rates' flat-prior posterior is skewed, its mean 0.3-0.6 s.e. above the MLE); median posterior s.d.
  0.89, 0.74, 0.104, 0.177, 0.066 against RSiena's s.e. 0.81, 0.86, 0.111, 0.181, 0.072. Lag-1
  autocorrelation of the draws 0.6-0.9 (the augmented data hold most of the information): about 70 s per
  1000 draws. Groups, random effects and other priors: below.
- **ML and Bayes extras** (built 2026-12-27; `saomml.py`, `ergm_kernel.c`'s `saom_ml`; tests
  `test_ml_chains_with_a_behaviour_and_missing_values_give_the_exact_score`,
  `test_ml_and_bayes_with_a_behaviour_groups_and_missing_ties_in_the_session`). All in the kernel; Python's
  `_mh` stays for one network without them (and refuses them with a message).
  - A behaviour: the chain mixes network ministeps (i, j) and behaviour ones (i, n + 1 + d), each kind
    with its own rate, so the chain's probability is exp(-n (lam + lz)) lam^Rx lz^Rz / R! times the
    choices'; no-change steps and cancelling pairs (one up, one down) come in both kinds (a coin picks),
    and a step past the behaviour's range has probability 0, so proposals that would leave it are
    refused. Rates' scores Rx / lam - n and Rz / lz - n. Checked exactly (3 actors, a 0/1 behaviour,
    512 states, the generator's matrix exponential): the chains' mean score equals the log-likelihood's
    gradient and Louis's information its curvature. s50 with alcohol (outdegree, recip, transTrip,
    egoX, altX, simX of alcohol; linear, quad, avSim), 5 seeds, means RSiena maxlike / GUESS: rates
    6.19, 5.20 / 6.16, 5.19, alcohol rates 1.28, 1.85 / 1.24, 1.77, outdegree -2.714 / -2.709, recip 2.204 /
    2.208, transTrip 0.702 / 0.702, egoX 0.026 / 0.024, altX -0.019 / -0.015, simX 0.916 / 0.905, linear
    0.301 / 0.313, quad -0.167 / -0.175, avSim 1.37 / 1.32: all within 0.15 s.e. Median s.e. 0.120, 0.195,
    0.067, 0.49 (simX), 0.146, 0.124, 2.3 (avSim) / 0.129, 0.171, 0.070, 0.45, 0.143, 0.113, 1.5; RSiena
    gave NA s.e. in 2 of 5 fits. Overall maximum ratios 0.32-0.61 / 0.21-0.71 (GUESS's scores' autocorrelation
    about 0.7 at mult=5). RSiena 24 min per fit (machine heavily loaded), GUESS 7-10 min.
  - Missing and structural values: ties fixed by structural values have probability 0; tie variables
    and behaviour values missing at a period's end, and ties structural only there, are free at the end
    (the likelihood sums over them, as RSiena's manual says of a structural value at a period's end): a
    tenth of the proposals add one of their steps at the chain's end or drop the last step if it is one
    (Hastings ratio lam_i p n_free / (R + 1)). Starts are imputed as for the method of moments. In the
    exact check above (one tie and one behaviour value missing at the end, a structural zero). s50,
    outdegree + recip + transTrip, 3 seeds each, means RSiena maxlike / GUESS: actors 1-4's ties missing at
    wave 2 and 5-8's at wave 3: rates 6.10, 4.82 / 6.30, 4.88, outdegree -2.629 / -2.611, recip 2.255 /
    2.197, transTrip 0.679 / 0.675 (within 0.35 s.e.; median s.e. 0.106, 0.178, 0.072 / 0.112, 0.175,
    0.066); structural zeros from actor 10 to 11-20 and a structural one 21 -> 22: rates 5.77, 4.99 /
    5.70, 5.02, outdegree -2.639 / -2.630, recip 2.219 / 2.199, transTrip 0.718 / 0.716 (within 0.11 s.e.).
    RSiena 10-16 min per fit, GUESS 8-9 min (both on a machine loaded by other runs).
  - Rate effects: rate(egoX(v)) gives each actor its own rate lam_i (constant in a period), so lam^R
    becomes the product of the movers' lam_i, exp(-sum lam_i); the rate effect's score is the movers'
    v less sum lam_i v_i. RSiena's maxlike refuses them ("Non constant rate effects are not yet
    implemented for maximum likelihood"), so: in the exact check, and on s50 + rate(egoX(smoke))
    beside the method of moments (RSiena / GUESS MoM rate effect 0.70 / 0.69, s.e. 0.31; GUESS ML 0.44,
    s.e. 0.13; ML's recip 2.19 against MoM's 2.44, the usual gap on s50). Not yet: rate(outRate) and
    rate(inRate): rates that change along the chain make the period's length matter (refused).
  - Absent actors: actors absent for a whole period (joiners at a wave, leavers after one) neither act
    nor get ties in its chain, and their tie variables keep their start (the period's end for them is
    ignored), as the manual's advice for ML (structural zeros for absent actors). RSiena's maxlike
    refuses composition change. Joiners at a wave differ from the method of moments, whose targets count
    the joiner's first observed ties as period 1's changes: s50 with actors 47-50 joining at wave 2, ML
    rates 6.70, 5.30 against MoM's 8.2, 5.2 (RSiena's MoM on the same data 8.6, 5.2). Not yet: joining or
    leaving within a period (fractional spells: the chain would need times), refused.
  - Groups: each group's periods have their own chains; shared effects, per-group rates. RSiena's
    maxlike on s50 as two groups (waves 1-2 and 2-3; the same likelihood as the 3-wave fit), 3 seeds:
    rates 6.12, 5.19 / 6.28, 5.29, outdegree -2.659 / -2.654, recip 2.238 / 2.242, transTrip 0.702 / 0.696;
    RSiena 12-13 min per fit, GUESS 2.5-8 min.
  - When the observed information isn't positive definite after 4 x phase3 draws the fit keeps its
    estimates with no standard errors and says so (RSiena prints NA: 2 of its 5 s50 alcohol fits).
    Robbins-Monro now steps by the complete data's information, never the noisy observed one, after one
    s50 alcohol seed wandered to behaviour rates of 5 and 8 and stayed (the observed one is still the
    s.e.'s); the network-only s50 fits are unchanged within 0.3 s.e.
  - Bayes with groups and random effects (sienaBayes proper; Koskinen, Caimo & Lomi 2015): `saom(...,
    method="bayes", random=["recip"])` with groups gives each group its own value of the named effects,
    normal with mean mu and covariance Sigma under the manual's conjugate prior (Sigma inverse-Wishart
    with df r + 2 and Lambda0 = df x 0.1 I, mu | Sigma normal around the prior's means with covariance
    Sigma / 0.01); Gibbs steps for mu and Sigma, 5 random-walk Metropolis steps per group for its values
    (its own chains' likelihood), the shared effects and rate effects as before; rates per group and
    period with flat priors (RSiena puts the rates into mu and Sigma too, with a data-based prior). The
    printout's estimate of a random effect is mu's posterior; notes add each one's between-group s.d.
    (posterior mean and 95% interval) and `fit.random[key]` holds the groups' draws. multiSiena isn't
    installable, so on panels simulated by our own sampler: 20 groups of 20 actors, 2 waves, rate 4,
    outdegree -1.5, recip normal(1.5, 0.6) per group, 1000 draws, 5 seeds: mu 1.38, 1.43, 1.52, 1.25,
    1.45 (posterior s.d. 0.13-0.16; the groups' realised means 1.58, 1.59, 1.62, 1.24, 1.46), between-group
    s.d. 0.61, 0.49, 0.50, 0.49, 0.45 (95% intervals all cover 0.6), the groups' posterior means correlate
    0.84-0.89 with their true values; outdegree -1.48 to -1.53. The method of moments' shared recip on
    the same panels 1.56, 1.52, 1.58, 1.30, 1.50 (s.e. 0.08) and outdegree within 0.03 of the posterior's.
    About 200 s per fit.
  - Priors: `prior=` a number (s.d. of every effect's normal prior, mean 0) or a dict {effect: s.d. or
    [mean, s.d.]} (others 10); a random effect's [mean, s.d.] gives mu's prior mean.
  - Not yet: two networks, two-mode networks, a continuous behaviour, changing covariates, test() / score tests and
    `saomTest(time=true)` for ML fits (the time test needs phase 3's per-period scores, which ML's
    chains have, but RSiena's derivation is for the method of moments; not done).

## Risks
- Speed: estimation needs thousands of simulated wave-to-wave paths. Each
  path has many ministeps, each scoring n−1 options over every effect. At
  50 actors this should take seconds to a minute in numpy; at several
  hundred it will be slow without the incremental tricks used for valued
  ERGMs.
- Exact effect definitions matter: RSiena's effects have specific
  conventions (centering of covariates, sqrt versions, how "similarity" is
  scaled by the range). Take them from the manual's effect definitions and
  check each against RSiena's reported target statistics before trusting
  estimates.
- Robbins–Monro settings (gain, subphase lengths, phase 3 length) decide
  whether fits converge as reliably as RSiena's; expect tuning.
