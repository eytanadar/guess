# Progress ring for running commands: plan

Status: built (2026-12-27), steps 1–5. See "As built" at the end.

While a console command runs, a small ring sits where the cell's ⋯ is. It fills as
the command gets through its work. Hovering over it says how long it has run and,
when GUESS can tell, about how long is left. Clicking it stops the command, as Stop
does today.

## What exists

- **Running cells.** The console marks the running cell with a `running` class
  (`web/src/console.ts:1679`; style at `web/src/style.css:195`). The ⋯ button
  (`cell-more`, `console.ts:1079`) sits between the number and the code, and shows on
  hover.
- **Messages mid-run.** Python runs in a worker. `session.emit` reaches
  `self.postMessage` (`web/src/worker.ts:62`) at once, so the page can hear from a
  command while it is still running.
- **A hook in long loops.** `model.check_time()` (`py/guess/model.py:125`) is called
  by long loops (layouts, ERGM, ergmm, best, attacks and more) so that
  `setTimeLimit` can stop them. Stop itself uses Pyodide's interrupt buffer, which
  works at any line of Python but not inside C code; the C kernel already works in
  chunks for this reason.
- **Timings.** `docs/tools/bench/bench.py` times every zero-argument command on a
  3,000-node graph; the speed-up plans hold timings at 10k and 100k nodes.

## Design

### Where the fraction comes from

From the most trustworthy source to the least:

1. **Reported.** A command that knows its total work calls
   `progress(done, total, label=None)` (new, in `model.py`, next to `check_time`).
   It sends `{"type": "progress", "frac": done / total, "label": ...}` at most about
   10 times a second (it checks the clock and returns at once otherwise), so it is
   cheap enough for inner loops. Nested work (a fit that runs a simulation) is
   handled by `progress_span(start, end)`, a context manager that maps the inner
   command's 0–1 onto part of the outer one's range. Without that, the ring would
   jump back.
2. **Estimated.** Commands that report nothing get an estimate. The page keeps, in
   `localStorage`, the last few run times of each command name with the graph's
   node and edge counts at the time. Python sends those counts with the cell-start
   message. With two or more earlier runs, it fits t = a · (n + m)^b for that
   command (least squares on the logs, b clamped to 0.5–3) and predicts this run.
   With only one run, it scales linearly. Shipped first guesses come from the bench
   timings, for commands nobody has run yet on this machine.
3. **Unknown.** No report and no estimate: an indeterminate arc that turns slowly.

An estimate is shown as a fill that follows the prediction but slows as it nears
the end: frac = 1 − exp(−t / predicted). It reaches about 63% at the predicted time
and never claims 100% before the command finishes. A reported fraction always
replaces an estimate as soon as the first `progress` message arrives.

### What it looks like

- Nothing for the first 0.5 s, so quick commands don't flicker.
- Then a 12 px ring (SVG, two circles; the fill is `stroke-dasharray`) in place of
  the ⋯. It is always visible while the command runs, not only on hover, in the
  running cell's accent colour, and it honours `prefers-reduced-motion` (the
  indeterminate arc doesn't spin; it pulses opacity instead).
- **Hover text:**
  - reported: "Layout: 340 of 500 iterations · 12 s so far · about 6 s left";
  - estimated: "12 s so far · about 30 s left (from 3 earlier runs on similar graphs)";
  - unknown: "12 s so far".

  The time left for a reported fraction is elapsed × (1 − frac) / frac, shown once
  frac > 0.05.
- **Click** stops the command (the existing interrupt) and asks nothing.
- **When the command ends,** the ⋯ comes back. The run time is recorded for future
  estimates (only for runs that finished, not stopped or failed ones).
- **Accessibility:** the ring has `role="progressbar"` with `aria-valuenow` when the
  fraction is known, and `aria-busy` otherwise. Its label is the hover text.

### Which commands report

The first pass covers the ones that take longest in practice, each with a natural
loop counter:

| Area | Commands | Unit |
|---|---|---|
| Layouts | `forceAtlas2Layout`, `frLayout`, `springLayout`, `physicsLayout`, `sgdLayout`, `gemLayout`, `isomLayout`, and other iterative layouts | iterations |
| ERGM family | `ergm` (MCMLE iterations, then MCMC sample), `simulateERGM`, `ergmGOF`, `tergm`, `btergm` bootstrap, `ergmm`, `bergm` | phases and iterations |
| SAOM | `saom` (phases 1–3, subphases), `saomGOF`, `simulateSAOM`; ML and Bayes draws | phases and draws |
| Simulation and inference | `cugTest`, `qapTest`, `outbreaks`, `richClub` (trials), `clusterSignificance`, `motifCensus` with nulls, `bootstrap`-style commands | samples |
| Path measures | the C kernel's chunked sweeps (stress, prestige, groupCentrality, wcloseness) and `approxBetweenness` | sources done |

Each one is a one-line call in a loop that already exists. Where a command calls
`check_time()`, `progress` goes beside it.

### Cells with several commands: the ring follows the running line

In a cell of several lines, the ring sits in the gutter beside the line that is
running, and moves down as the cell goes on. Only one ring is shown.

- **Knowing the line.** The Gython compiler already walks a cell's top-level
  statements one by one (`compiler.py`, `visit_Module`), so before each one it inserts
  a call `__at__(k)`, where k is that statement's first line in the cell. `__at__`
  stores k and the time, and posts `{"type": "at", "line": k}` only when the line has
  changed and the ring is showing (after 0.5 s). It is cheap: one call per top-level
  statement, not per loop turn.
- **Lines inside a loop.** For a top-level `for` or `while` in the cell, markers also
  go before the statements of its body, so a slow command on line 4 inside a loop puts
  the ring on line 4. To keep this cheap, these inner markers check the clock before
  doing anything (as `progress` does) and send a message at most a few times a second.
  Deeper nesting (functions defined in the cell) keeps the ring on the outermost
  running line.
- **`progress` messages** carry no line: the ring shows them on whatever line `__at__`
  last named.
- **Placing it.** The page measures the y of line k in the cell's code element (the
  code is shown as text lines, so it is k − 1 line heights from the top). It places the
  ring absolutely in the gutter there, sliding it (150 ms, none with reduced motion)
  when the line changes. A one-line cell keeps it in the ⋯ spot as above.
- **Finished lines.** Lines already done could get a faint tick and their time, e.g.
  "2.1 s", in the gutter, so a slow cell shows where its time went. This is cheap
  once `__at__` exists; make it a setting, off by default, to keep cells uncluttered.
- **Estimates per line.** Since the ring knows which command is running, the history
  estimate uses that line's command, not the whole cell. This removes the "only for a
  one-command cell" restriction below.
- **Hidden and folded cells:** a folded cell shows the ring in the ⋯ spot.

## Steps

1. **The ring with elapsed time only** (web only): appears after 0.5 s, shows the
   indeterminate arc and "N s so far", and stops on click. E2e test: a command that
   sleeps shows the ring, hover text and stop.
2. **`progress()` and `progress_span()`** in Python, the message, and the fill.
   Wire up the layouts and `saom`, whose progress is easy to check. Tests:
   - the throttling sends at most N messages for a tight loop;
   - nested spans stay monotone;
   - an e2e check that the ring's `aria-valuenow` rises during a layout.
3. **Wire the rest of the table.** One small change per command, with a test that
   each reports at least once and ends near 1.
4. **Estimates from history:** recording, the fit, the shipped bench defaults, and
   the hover wording. Unit test of the fit on synthetic timings (TypeScript, in the
   e2e suite or a small vitest if one exists).

5. **The ring follows the running line:** `__at__` markers in the compiler, the
   gutter placement, and estimates per line. Tests:
   - the compiler inserts markers only at the top level and in top-level loop bodies;
   - the messages name the right lines;
   - e2e: in a three-line cell with a slow middle line, the ring sits beside line 2.

   The finished-line times are a setting, off by default.

Steps 1–2 alone already help: every run shows elapsed time, and the slowest
families fill properly.

## Risks and open questions

- **Cost of reporting.** A `postMessage` per call would slow tight loops, so the
  throttle must run before any message is built. Measure a fa2 run at 10k nodes with
  and without it; the target is no measurable difference.
- **Estimates can mislead.** Run time depends on more than size: density,
  parameters, and whether igraph is loaded. Show estimates only after two runs of
  the same command, say "about", and say what they're based on. Key the history by
  command name and the igraph on/off state.
- **Commands with phases of unknown length** (MCMLE stops when it converges) can
  only report within a phase. Label the phase ("ERGM: MCMC sample 3 of 20") instead
  of pretending to know the total.
- **Scripts and the desktop app.** Running GUESS from desktop Python ignores
  `progress` messages; nothing changes there.
- **Several commands in one cell:** handled by the running-line ring (step 5).
  Before step 5, the ring stays in the ⋯ spot, and estimates exist only for
  one-command cells.
- **Markers and compiled code.** `__at__` must not change line numbers in
  tracebacks or the error marking in the cell (`errAt`). Insert the calls with the
  statement's own line numbers, and check that error lines and `history()` output
  are unchanged.

## As built (2026-12-27)

- **Python** (`py/guess/model.py`): `progress(done, total, label)`, `progress_span(start, end)`,
  `progress_range(n, label)` (a range whose steps are spans, so work inside a step fills
  that step), `progress_start(sink)` and `at_line(k, inner)` (`__at__`). The session sets
  the sink only for a console cell's outer run and sends `cellStart` with n, m and whether
  igraph is on.
- **Markers** (`compiler.add_markers`, only with `compile_gython(markers=True)`, which only
  console cells use): `__at__(k)` before every top-level statement; `__at__(k, 1)` before
  statements in a top-level `for`/`while` body of two or more statements **that use a GUESS
  command** (not any call: a marker before `x = abs(i)` doubled that loop's time). Markers
  carry the statement's own line number, so tracebacks, `errAt`, `history()`, saved and
  exported code and undo are unchanged (tests in `py/tests/test_progress.py`). In a loop,
  a line known to be quick hands the ring to the line where the loop has spent its time.
- **Web**: `web/src/progress.ts` (the ring, hover text, estimates, `fitRuntime`), wired
  in `console.ts` (`execute` only: hidden cells and live re-runs get no ring) and
  `main.ts`. Within one line the ring never goes back (inner work that restarts, such as
  the MCMC sampler inside each MCMLE iteration, holds it). "Time beside each finished line"
  is in Settings → Console, off by default.
- **Wired**: the iterative layouts (FA2 in numpy and JS, FR, spring, physics, JUNG spring
  and KK, ISOM, SGD, fCoSE, stress, noverlap, label adjust); ergm (MCMLE iterations,
  sample_stats spans, CD steps, bridges, the Python and compiled samplers), ergmGOF,
  simulateERGM, tergm (through ergm), btergm bootstrap, ergmm (both samplers), bergm;
  saom (phases), saomGOF, ML (phases) and Bayes draws; cugTest, qapCorrelation,
  qapRegression, outbreaks, richClub, clusterSignificance, motifCensus nulls, the paths
  kernel's source chunks, and the check_time loops in communication, econgames and
  attacks (rewiring swaps).
- **Skipped**: shipped first guesses (bench.py keeps no timings to ship); approxBetweenness
  (one igraph call with nothing to count); simulateSAOM (a single simulation); best() and
  the attack loops whose length is unknown; the finished-line ticks (the times are there).
- **Overhead** (Chrome, Pyodide): forceAtlas2Layout(iterations=300) on a 10k-node,
  30k-edge graph 5.45–5.72 s with progress vs 5.44–5.91 s with it switched off;
  `for i in range(10**6): q = i` compiled by Gython 0.054–0.055 s with markers vs
  0.054–0.060 s without; a two-statement loop body without commands is unchanged
  (0.014 s both).
