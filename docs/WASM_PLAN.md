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
data). Left in Python: directed dyadcov, Sum, the operators, edges/degrees
swaps, bd. µs per toggle (kernel / Python): CPython 0.12–0.25 / 4.5–11.6,
Pyodide 0.15–0.33 / 7.3–20.6. In the browser magnolia's fit is now mostly
its MPLE (36 s of 38: n×n matrix products without BLAS).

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

### Later
SAOM ministeps (docs/SAOM_PLAN.md) on the same build and loader; event
simulators only if larger data make them slow.

## Stays in Python
triadcensus, balance, cycle(k), user-registered terms, the operators
(F, S, Symmetrize, Prod, the L/CMBL family, the tergm Form/Persist/Diss/
Cross/Change), the MPLE, the estimation steps and everything outside the
chain.
