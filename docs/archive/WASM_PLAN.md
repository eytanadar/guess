# WebAssembly sampler plan

GUESS's ERGM family spends almost all of its time in one loop: propose a
toggle, compute change statistics, accept or reject. In Python that loop
costs 4–7 µs per toggle on the desktop and 7–10 µs in the browser (Pyodide).
A spike (December 2026, scratch code only) ported the loop to about 230
lines of C. It ran 0.11–0.19 µs natively and 0.14–0.26 µs as WebAssembly
called from Pyodide, against R ergm's 0.31–0.45. Its samples matched exact
enumeration and GUESS's Python sampler. Timing every cookbook block put the
MCMC family at 57% of all recipe time (households 149 s, school 65 s, rank
ERGM 34 s).

## Shape

- **One C source,** `py/guess/kernel/ergm_kernel.c`: C99, no libc (its own
  RNG and `exp`/`log`), caller-supplied buffers. Our own code, written from
  GUESS's Python sampler and published methods; ergm's C is GPL and is not
  read.
- **Browser and desktop:** both run Pyodide (the desktop app is Electron), so
  one `.wasm` serves both. Build it with
  `clang --target=wasm32 -O2 -nostdlib -fuse-ld=wasm-ld` (lld from Homebrew;
  no Emscripten), commit the built file under `web/public/` so builds don't
  need the toolchain, and load it in `web/src/worker.ts` in the background,
  the way Graphviz is loaded. Python reaches it through `js`, one call per
  chain (the spike measured 0.06–0.15 ms per call).
- **CPython** (tests and scripts): ctypes over a shared library built from
  the same C with the system compiler on first use, cached in the user's
  cache folder. No compiler → the Python sampler.
- **Python stays the reference.** A model runs in the kernel only if every
  term and the proposal have C versions; otherwise the whole chain runs in
  Python (calling back into Python per toggle would throw away the gain).
  `ergm(..., engine="python")` forces the Python path; the fit says which
  engine ran.
- **Parity tests:**
  - a debug entry returning one change statistic, compared with
    `Term.one()` for every C term on random graphs and dyads, directed and
    undirected;
  - exact enumeration on 4–5 node graphs for each term family;
  - C and Python sampled means agree (z-tests) on the benchmark models.
  CPython runs these against the native build; one Playwright test checks
  the `.wasm` path in the browser.
- The kernel runs in chunks and keeps its state between calls, so the
  existing time limit, interrupt and degeneracy guard keep working.

## Phases

### 1. Binary ERGMs (about 6 days)
- **Dyad-only terms:** edges, sender/receiver, nodematch, nodemix,
  nodefactor/nodecov (and the i/o versions), absdiff, absdiffcat, edgecov,
  b1/b2 factor and cov.
- **Reciprocity:** mutual, asymmetric.
- **Degree terms:** kstar/istar/ostar, degree/idegree/odegree (with `by=`),
  degrange, concurrent, isolates, gwdegree family, b1star/b2star,
  gwb1/gwb2degree.
- **Triangles and shared partners:** triangle, ttriple, ctriple,
  transitive, intransitive, m2star, transitiveties, cyclicalties,
  esp/dsp/nsp and the gw versions (all four directed kinds), curved
  `fixed=False` statistics.
- **Proposals:** tie/no-tie plus the shared-partner (triadic) share; the
  free-dyad mask for missing data.
- **Wired into:** `ergm` MCMLE, `simulateERGM`, `ergmGOF`, `ergmEgo`'s
  simulations, Bergm's draws, multi-network `N()` models that reduce to the
  above.

**Status (built 2026-12-25).** `py/guess/kernel/ergm_kernel.c`,
`py/guess/ergmkernel.py` (term mapping, ctypes / Pyodide loaders),
`py/tools/build_kernel.sh` → `web/public/kernel/ergm_kernel.wasm`;
`ergm.simulate` hands every supported chain to it, so MCMLE, simulateERGM,
ergmGOF, ergmEgo, Bergm and `N()` models all use it; `engine="python"`
forces Python. Dyad-only terms go in as one generic term: Python's n×n×k
matrix shrunk to row codes, column codes and a table of distinct values.
Ties and shared-partner dyads are hash-indexed lists (no n×n tables). Done
early from phase 2: ±inf offsets, and every constraint that is a free-dyad
mask (blockdiag, blocks, fixallbut, Dyads, egocentric, observed, missing
data). µs per toggle (kernel / Python): CPython 0.12–0.25 / 4.5–11.6,
Pyodide 0.15–0.33 / 7.3–20.6.

**Phase 2 (built 2026-12-25).** The MPLE's design comes from the kernel
(`ergm_mple`: each free dyad's change statistics, hashed into distinct rows
with counts, as R's weighted rows; `Problem.mple_design`), so the start no
longer builds n×n matrix products: faux.magnolia.high's
`edges + gwesp(0.25, fixed=TRUE)` went from 38 s to 2.6 s in Pyodide (3.4 →
1.4 s in CPython), with the same estimates. `ergm_constrain` adds the `edges`
swap (a tie and a non-tie trade places), degree-preserving double edge swaps
(directed: alternating rectangles) and `bd` bounds (on tie / no-tie and on
swaps); `Sum` is a wrapper term (W times its bases' changes, nesting and
inside `N()` allowed). Every binary constraint now runs in C. faux.mesa.high
with `nodematch(Grade) + gwesp(0.25, fixed=TRUE)` under `edges` or `degrees`
passed the 600 s limit in Python; the kernel fits it in 2.7 / 4.4 s
(CPython) and 5.7 / 8.9 s (Pyodide). Left in
Python: the operators other than Sum, triadcensus and the other terms listed
below (valued and rank models: phase 3).

### 2. Constraints and the rest of the binary sampler (about 2–3 days)
Blocks and blockdiag, fixallbut, Dyads, egocentric and observed
constraints, `edges` swaps, degree-preserving swaps, `bd` bounds, ±Inf
offsets, the density cap, Sum mapped onto its base terms.

### 3. Count and rank samplers (about 4–5 days)
- **Count ERGMs:** the Poisson, Binomial, Geometric and DiscUnif
  references; sum, nonzero, atleast and related terms; `mutual(form)`;
  transitiveweights and cyclicalweights; the nodecovar family; `B()`.
- **Rank ERGMs:** CompleteOrder with deference, nonconformity and
  inconsistency.

**Status (built 2026-12-25).** `vergm_new` / `vergm_run` in the same C file
run `_simulate_valued`'s chain (the same pick, uniform or geometric jump,
reference weights and pick correction) and `simulate_order`'s alter swaps.
In C: every reference; sum (any `pow`), nonzero, atleast, atmost,
greaterthan, equalto, ininterval, CMP and the `form=` dyad-independent
terms (one term: f's kind times T_DYAD's table); `mutual(form)` (all four);
transitiveweights and cyclicalweights (all options; each move recounts the
pairs it touches over a dense value matrix); nodecovar, nodeocovar,
nodeicovar (centered, sqrt; running sums as `_CovarChain`); `B()` of any
binary term with a C version (a binary network of the dyads passing the
test, kept beside the values; every B() in a model must share its form);
rank.deference, rank.nonconformity (all six kinds), rank.inconsistency,
rank.edgecov and rank.nodeicov (comparisons as an n³ byte table; a swap's
change is a sum over the comparisons it flips). Directed `dyadcov` is in C
too (T_DYADR). Left in Python: user-written valued f's, B() terms with
different forms, rank terms mixed with other valued terms. Exact
enumeration agrees for each reference and for rank orders on 4 nodes. µs per
step (kernel / Python): karate's count model with transitiveweights 1.1 /
9.4 (CPython), 1.1 / 16.1 (Pyodide); newcomb's rank model 0.8 / 28.4
(CPython), 0.7 / 52.9 (Pyodide). Fits: karate with transitiveweights 308 s
→ 16–21 s (CPython), 15.6 s (Pyodide); the rank recipe 25.7 s → 0.8 s
(CPython), 1.2 s (Pyodide).

**Also (2026-12-25).** ergmEgo's dyad-independent fit takes the kernel's
weighted MPLE design; its MCMC start still needs a row per dyad (it draws
each dyad's tie from its own probability), now from the dyad-independent
terms only, whose matrices exist already. `NodeTerm.all` ("both" on
directed networks) and `Mutual` / `Asymmetric.all` (undirected) now match
`one()`. The CPython build knows Windows (`.dll`, MinGW gcc / clang or
`cl.exe`; untested there) and compiles with gcc (checked with gcc 16). The
Electron desktop app loads the `.wasm` and fits with it (checked over CDP:
Playwright's `_electron.launch` hangs with Electron 45).

### 4. SAOM ministeps

**Status (built 2026-12-26).** `saom_period` in the same C file runs one
period of `saom.py`'s simulation for B runs: opportunities in continuous
time (exponential waiting times at the period's rates, network or behaviour
by their shares, actors by their rates, so `rate(egoX(v))` works), each
network ministep scoring the n−1 toggles and no change, each behaviour
ministep down / stay / up within the observed range, and the score
functions of the network and behaviour effects. It returns the networks and
behaviours reached, the opportunity counts and the scores; Python turns
those into the target statistics (`statistics()`, unchanged) and the rate
scores, so the estimation (Robbins–Monro phases, derivatives, s.e.) stays
in Python. `ergmkernel._SaomSpec` maps the effects; every effect `saom.py`
has is in C: outdegree, recip, transTrip, transTies, cycle3, gwespFF, the
in/out popularity and activity effects and their sqrt versions, covariate
effects (egoX, altX, simX, sameX, egoXaltX, X: one n×n table each, from
Python's rows), the same five on the behaviour (following its current
values), interactions, creation/maintenance, and the behaviour effects
linear, quad, avSim, totSim, avAlt, indeg, outdeg, effFrom. An effect
without a C version would send the whole model to Python. `saom(...,
engine=)` and `simulateSAOM(..., engine=)` take "auto", "python" or
"kernel" as ergm does (the same `use_engine`), the fit's title says
"compiled sampler" or "Python sampler", and `fit.engine` says which ran.

Checks: `saom_change` returns every effect's row and the behaviour
statistics; on random states they equal Python's (1e-12) for every effect.
Fits with both engines agree within 0.07 s.e. on Sampson's waves (3 seeds;
the test asks 0.25), simulated panels recover their parameters under both,
and the s50 estimates match the RSiena comparison in docs/SAOM_PLAN.md.
CPython and the `.wasm` give identical fits for the same seed. s50, seed 1
(kernel / Python, the full fit):

| model | CPython | Pyodide | RSiena |
|---|---|---|---|
| outdegree + recip + transTrip + cycle3 | 1.7–2.2 s / 27.0 s | 2.8 s / 56.1 s | 7 s |
| + egoX/altX/simX(alc) + Behaviour(alc, linear + quad + avSim) | 3.1–3.5 s / 62.6 s | 4.3 s / 125.3 s | 11 s |

The `.wasm` grew from 46.5 KB to 55.5 KB.

SAOM step 5 (2026-12-26): groups run as several periods in the kernel
unchanged, and two-mode networks as one-mode ones with structural zeros and no
rate for the second mode, with one new slot, cycle4 (`.wasm` 57.0 KB).

Two co-evolving networks (2026-12-26): the kernel holds both networks' bit
rows and swaps them for a ministep of the second, so every slot reads "the
network deciding" and "the other one"; eight new slots are the cross-network
effects (crprod, crprodRecip, crprodMutual, outActIntn, inPopIntn, fromW, to,
closure). The spec ends with the first network's slot count and the second's
parameter count (its slots and parameters come last); `saom_period` takes the
second network's start and rate per actor, adds it to the Gillespie total
after the behaviour's, picks its actor uniformly among those present, and
returns its networks reached, opportunities and integrated rate (counts are
now 2n + 7 per run). A Behaviour with two networks (reading the first) runs
too. One-network models draw exactly as before: same seed, same networks,
behaviours, counts and scores as the previous build (checked byte for byte on
a behaviour model with composition change and rate(inRate)). Checks:
`saom_change` rows of all eight on both networks equal Python's (1e-12, 70
actors); 50-actor panel, all eight on both networks plus outdegree and recip,
4000 runs per engine at fitted parameters: all 24 statistics |z| <= 1.6
(`test_engines_agree_on_two_networks` and `..._and_a_behaviour` in
test_saom.py). The s50 two-network fit (outdegree, recip, transTrip, crprod;
advice: the same and to), seeds 1-3: 109-155 s in the Python sampler, 5.0-5.2
s compiled (RSiena 11 s); estimates as before (crprod 0.50-0.53, advice crprod
2.00-2.04). Pyodide not timed. Nothing two-network now needs the
Python sampler; neither engine has rate effects or missing/structural data for
the second network, or more than two networks. The `.wasm` is now 59.1 KB.

SAOM step 4's within-period features (2026-12-26): the kernel's period now
runs in time order as `_period` does (Gillespie): actors' network rates are
recomputed at every step, so `rate(outRate)`, `rate(inRate)` and
`rate(outdegree)` follow the current degrees; composition events (an actor
joining or leaving at a time in the period) switch actors on and off between
ministeps; absent actors get no opportunities (network or behaviour, so a
Behaviour with absent actors runs too) and no ties made or dropped to them.
Per run it also returns each actor's integrated rate, the behaviour's, and the
degree rate effects' score parts, which Python used to compute. Nothing in
SAOM step 4 now needs the Python sampler. Both engines' simulated statistics
agree at fixed parameters (s50, 2000 runs each, |z| <= 2.3 over all
statistics, reruns of the largest at 4000 runs within 1.5; tests in
`test_saom.py` for each feature). s50 fits, seed 1-3, kernel against the
Python sampler before:

| model | before (Python) | after (kernel) |
|---|---|---|
| outdegree + recip + transTrip, 2 joiners and 2 leavers (two mid-period) | 30.7 s | 1.7–2.1 s |
| outdegree + recip + rate(inRate) | 38.6 s | 1.9–2.0 s |
| outdegree + recip + rate(outRate) | 49.3 s | 2.1–2.3 s |
| co-evolution (alcohol) with an actor absent from wave 1, another from wave 3 | 104.8 s | 3.8–4.0 s |

Models without these features keep their speed (1.8–2.1 s). The `.wasm` is
now 56.7 KB (55.8 KB before).

SAOM extras (2026-12-27, docs/SAOM_PLAN.md step 7): `saom_ml` runs maximum
likelihood's Metropolis-Hastings proposals on one period's chain of ministeps
(the chain passed in and out as two int32 arrays; the network before any step
found by toggling from a cursor, since toggles undo themselves; each step's
log-probability cached) and returns the chain's score functions, complete-data
information and log-probability; `sa_util` (the utilities half of `sa_net`,
split out with the same arithmetic) serves both. A continuous behaviour's SDE
(`sa_sde`, Gaussian draws by Marsaglia's polar method) runs between events in
`saom_period` when its new last argument tau > 0. Method-of-moments fits are
byte for byte as before (s50 network, co-evolution and Python-sampler rate
fits and a GOF compared against the previous build). The `.wasm` is now 87.0 KB.
Python first, then compiled where profiling said so: s50 ML would take about 35
minutes in Python's sampler (0.74 ms per proposal, 0.8 s per draw, against 35 us
and 40 ms compiled); the
continuous behaviour's fit took 125 s in Python and 18 s compiled.
Later the same day `saom_ml` took a behaviour (chain steps j = n + 1 + d, applied and undone by
`ml_do` / `ml_undo` since a behaviour step doesn't undo itself), actors' own rates and a behaviour
rate (arrays), structural ties (`fixed`), absent actors (`act`) and the variables free at the
period's end (`fr`, pairs in the chain's encoding; their add-or-drop-the-last-step move draws an
extra uniform only when there are some); groups and random effects
stay in Python, one kernel call per group and period.

### 5. ergmm's latent space sampler

**Status (built 2026-12-27).** Profiling showed `ergmm.sample` itself was 98%
of a fit (numpy calls on 18- or 34-element rows, n of them per iteration), so
the whole iteration went to C, in its own file `py/guess/kernel/latent_kernel.c`
linked with ergm_kernel.c into the same library and `.wasm` (it uses that file's
`kalloc`, `kfree` and `kexp`; its log, normal, gamma and xoshiro256** are its
own). `latent_run` runs a chunk of iterations from a state vector Python passes
in and gets back: each node's position and random effects (one Metropolis
step, random order), the group move (coefficients, positions' scale and
random-effect shifts, drawn from the tuned covariance's Cholesky factor), the
normal family's variance, the random effects' variances, and the clusters'
Gibbs steps (memberships, Dirichlet shares, means, variances) or the positions'
spread. Every family, term, `G` and random effect is in C, so `engine="auto"`
always uses it when the kernel is there. Python keeps: the start (MLE
positions, gmm clusters, intercept level), the four pilot runs' tuning between
chunks (the kernel returns each iteration's coefficients, log scale and mean
effects), the time limit between chunks, Procrustes alignment, Stephens'
relabelling, the MKL fit and GOF. `ergmm(..., engine=)` takes "auto",
"python" or "kernel"; `fit.engine` and the printout say which ran.

Its random numbers differ from numpy's, so the chains differ for a seed;
`test_kernel_and_python_samplers_agree` checks each coefficient, variance and
lpY agree within 4 Monte Carlo s.e. (ESS from the autocorrelation) and in
spread, on Sampson G=3 + rreceiver, karate normal and Sampson binomial (G=3);
the latentnet comparison tests pass under `engine="auto"`. Longer runs (2000
draws, two seeds per engine) agree to 0.02 in the intercept and variances on
Sampson's `rsender + rreceiver` and karate's Poisson and sociality models too.

| fit | Python sampler | kernel | R latentnet |
|---|---|---|---|
| Sampson `euclidean(d=2, G=3) + rreceiver`, defaults (15k iterations), CPython | 7.5–8.1 s | 0.55 s (0.45 s in C) | 3.9 s (100k) |
| the same, Pyodide | 14.5 s | 0.9 s | |
| karate normal, 20k iterations, CPython | 13.1–14.4 s | 0.9–1.1 s (0.36 s in C) | 4 s (28k) |
| the same, Pyodide | 22.4 s | 1.2 s | |

What's left of a kernel fit is the MKL fit and the alignment, in numpy.
`latent_run` is compiled with clang's `minsize` attribute: same speed here,
and the `.wasm` grew 12.2 KB (60.2 KB → 72.4 KB) instead of 21 KB at -O2.

### 6. All-sources shortest paths (not a sampler)

**Built 2026-12-27** for docs/archive/NX_SPEEDUP_PLAN.md's batch A: `py/guess/kernel/paths_kernel.c`,
linked into the same library and `.wasm` (uses `kalloc` / `kfree`; the `.wasm` grew 89.6 →
94.3 KB). `paths_sweep` runs a BFS (or Dijkstra with arc lengths) from a range of sources over a
CSR graph and returns per source the nodes reached, their summed and largest distance, and
optionally adds stress's shortest-path counts (doubles, Neumaier-compensated); `paths_group`
sums group betweenness's shares from a BFS with and one without the group. Python
(`ergmkernel.paths_sweep`, `paths_group`, `paths_backend`) builds the CSR, merges parallel arcs
and calls in chunks of about 2e7 arcs so interrupts land between calls. Fields: stress,
domain_prestige, proximity_prestige, radiality, integration, wcloseness, groupCentrality's
betweenness; each keeps its Python code for when the kernel isn't there.

### 8. PHYS 7332 additions (2026-12-29, docs/archive/PHYS7332_PLAN.md batch BG)
Two-mode ERGM terms: `T_PSP` (gwb1nsp / gwb2nsp: undirected dsp over the pairs within one
node set) and `T_BNM` (b1nodematch / b2nodematch with beta=: a table of f(count), the mode and
a value code per node); `test_change_statistics_equal_one` covers both. Davis with
`edges + b1nodematch(grp, beta=0.5) + gwb2nsp(0.5)` 133.6 s → 0.97 s, `edges + gwb1nsp(0.5)`
157.7 s → 0.92 s (CPython; same estimates within MC error). SAOM: `maxDegree=` is the
spec's last int (sa_util shuts new ties of an actor at the limit on the first network);
`timeDummy(effect, p)` uses its effect's slot, and `saom_period` multiplies its weight and
score by the period's centered dummy, so period m draws exactly what the model without the
dummy draws at the shifted weight (`test_max_degree_and_time_dummy_in_the_kernel`). Sampson,
phase3=200: 12.4 s → 0.3 s each. The `.wasm` is now 102.7 KB.

### Later
Event simulators only if larger data make them slow.

## Stays in Python
triadcensus, balance, cycle(k), user-registered terms, the operators
(F, S, Symmetrize, Prod, the L/CMBL family, the tergm Form/Persist/Diss/
Cross/Change), the MPLE's logistic fit (its design is C's when the terms
are), the estimation steps and everything outside the chain; for SAOMs the
target statistics, rate scores and the Robbins–Monro estimation. For ergmm: the start, pilot tuning, alignment, relabelling, MKL and GOF.

### ergmGOF speed (2026-12-25)
With the sampler compiled, ergmGOF's own statistics were most of its time
on anything bigger than the textbook examples. Three changes, outputs
identical to before on every case below: geodesic distances by igraph's
BFS (`path_length_hist`; the numpy level-by-level matrix version stays as
the fallback until igraph loads in the page), ESP's `U @ U` in float32
(exact below 2^24), and for `GOF=` on multi-network fits the per-network
terms built once, dyad-independent terms summed from their fixed change
statistics, and each distinct simulated subnetwork counted once (small
households repeat). Total time, sampler / rest, 50 draws (this Mac,
CPython):

| fit | before | after |
|---|---|---|
| florentine, karate, sampson, southern women (bipartite), valued karate, ego, bergm | 0.01–0.02 s rest | same |
| polblogs-sample (600 nodes), edges + mutual | 1.18 s (0.10 / 1.08) | 0.62 s (0.09 / 0.53) |
| power-grid-region (400 nodes), edges + gwesp | 0.54 s (0.05 / 0.49) | 0.25 s (0.05 / 0.20) |
| Goeyvaerts households, `GOF="edges + triangles"` | 0.99 s (0.17 / 0.82) | 0.46 s (0.17 / 0.29) |
| emon, `GOF=edges` | 0.15 s (0.02 / 0.12) | 0.04 s (0.02 / 0.02) |
| tergm sampson, org-hightech layers | sampler-bound (4.3 s, 0.92 s) | same |

`gof_rows` alone on 50 random graphs of mean degree 3: 1000 nodes 6.5 s
to 1.2 s, 2000 nodes 50 s to 5.7 s (igraph's BFS is now nearly all of it).
The tergm GOF's time is `transition` (its operator sampler, in Python).

### 7. SAND loops (not samplers)

**Built 2026-12-28** for docs/archive/SAND_PLAN.md: `py/guess/kernel/stats_kernel.c`, linked into the same
library and `.wasm` (94.3 → 100.9 KB). `mb_lasso` runs `varnets.mb_path`'s coordinate descent at one
lambda over the whole stack of subsample correlations, with the same sweeps, active sets and stopping
rule; `(S B)[j]` sums only column j's nonzeros (kept as lists), so iterates match numpy to ~2e-15
and the supports exactly. `autologistic` runs `autoreg._autologistic_draw`'s Gibbs sweeps on a CSR
of the weights, colour by colour, with numpy's uniforms passed in, so both routes give the same
draws. `sbm_kl_pass` runs one Kernighan-Lin pass of `sbmClusters` (both models), scoring each try
from the 4k - 4 group pairs it changes with x log x from a table (counts are whole numbers); ties
can break differently from numpy, so partitions are equally good, not always identical; the
pass's log-likelihood is recomputed in Python as before. Python: `ergmkernel.stats_backend`,
`mb_lasso`, `autologistic`, `sbm_kl_pass`; each keeps its numpy code.
StARS on the E. coli data (153 variables, 20 subsamples): 20.2 s → 4.9 s; 1000 exact autologistic
draws on the 127-node PPI giant component: 22.6 s → 1.7 s; `sbmClusters(10, degreeCorrected=false,
restarts=10)` on fblog: 20.8–28.7 s → 0.6–0.9 s (same log-likelihoods, -2948.872 at seed 0), the
degree-corrected fit 5.9 s → 0.3 s.
