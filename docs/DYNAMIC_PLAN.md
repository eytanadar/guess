# Dynamic networks: analysis and visualization plan

Sources: Beck et al. 2017 (taxonomy of dynamic graph vis, `dynamic1.pdf`), Kale et al. 2023
(dynamic multivariate networks, `dynamic2.pdf`), Rossetti & Cazabet 2018 (dynamic community
discovery, `dynamic3.pdf`), Yee et al. 2001 (animated radial layout, `radial1.pdf`).
Implement from the papers only (no GPL/LGPL code).

## What the literature says

- **The mental map is task-dependent.** Stability helps some tasks (locating, path tracing),
  readable per-step layouts help others (Beck §6). So stability should be a dial, not a fixed choice.
- **Animation wins for two adjacent steps; timelines (small multiples, time-to-space) for more.**
  Hybrids help (Beck §6, Kale Table 6).
- **Plain linear morphing is the weakest transition.** Better: staged (remove → move the whole →
  move nodes → add), coherent group motion, polar paths for radial layouts.
- **Community detection is unstable between steps** (one node removed → ~2,000 Louvain changes,
  Rossetti §3.2), so tracking independent runs mixes evolution with noise.

## Already in GUESS

| Need | Have |
|---|---|
| Supergraph layout, reveal by time | `showTime`, `revealUpTo` (fixed positions) |
| Animation between states | `morph` (Cartesian lerp, ease in-out, 2-stage fades) |
| Small multiples / comparison | `stateGallery`, `sideBySide` |
| Measures over time | `statsOverTime`, `changePoints`, `tieChange`, `temporalMotifs` |
| Communities across states | `trackCommunities` (Jaccard matching + events, size plot) |
| Radial | `radialLayout(node)` (static) |

## Work items (current priority order)

Status: `[ ]` todo · `[x]` done · `[~]` in progress

### Done
- [x] **1. Procrustes-align before morph.** `morph(s, align=true)`. Opt-in: aligning leaves the graph
  turned rather than as saved, which broke bestLayout/stateGallery "go back" links and deliberate
  coordinates, so the default stays off. Its real home is sequences laid out separately (item 6).
- [x] **2. Staged transitions.** On by default (`staged=false` for the old timing): going (red, fades)
  → moves → coming (from green); stages skipped when empty.

- [x] **11a. Film strip of states + one gallery for everything** (user requests). Galleries share
  `side="right"` (grid) / `"bottom"` (one long row), `columns=`, `images=`: `stateGallery()` (film strip:
  frames at one shared scale, a node pointed at is ringed in every frame and the graph, click a frame to
  morph), `clusterGallery()` (was clusterView, old name kept), `groups >> gallery` (any groups or a set),
  `showMotifs(panel=true, side=)`. `stateGallery(pictures=true)` keeps the old full-size pictures
  (bestLayout(gallery=true) uses them).

- [x] **6. `layoutStates(states, stability=0..1)`.** Union laid out once (PivotMDS + sampled stress),
  then each state by stress with a per-node pull to the union position (blend `stability`), aligned to
  the union (item 1), scale and centre kept from the current states. Returns state / nodes / moved.
  Not done: the online mode (start from the previous state, older nodes stiffer); > 5000 nodes refused
  (all-pairs hops).

- [x] **11b. Changes in the film strip.** Each frame: new nodes/edges ringed green, ghosts of nodes that
  left (faint red), caption "+n −m nodes"; `stateGallery(changes=false)` turns it off. Not in sideBySide.
- [x] **14. `makeSnapshots(time, step=, steps=, window=)`.** Edge or node time field (numbers or dates,
  steps like "2w"); window=None grows, window=step slices. Saves states named by time (hidden = absent).
  `ttl=` folded into `window=`.
- [x] **6b. `layoutStates(online=true)`.** Each state from the previous; anchor weight
  `stability ** (1/age)` (older stiffer, 1 freezes); newcomers start at their placed neighbours' mean.
  The 5000-node cap applies per state.
- [x] **8. `plotFlow(field)`.** New chart kind "flow" (alluvial): column per state, bar per group (top 12 +
  "(other)"), bands for members moving; colours from the live graph (colorize after trackCommunities);
  linked hover/click; Vega-Lite export as stacked bars. Lives in the chart dock (right), not under the strip.
- [x] **16. Ranges as spells** (statnet's ndtv/tsna workshops; STATNET_WORKSHOPS gaps 8, 13, 23). A range
  lo-hi is the spell [lo, hi) as in networkDynamic (lasts hi - lo; lo-lo an instant); `showTime` and the
  range queries keep closed intervals. `spellTable()`, `spellDurations(of=edges/spells/dyads/ties/nodes,
  counts=)` (tsna's edgeDuration, tiedDuration, vertexDuration; cut at the window, touching it = censored);
  `makeSnapshots(step=, window=, rule=any/all, start=, end=)` over ranges (ndtv's slice.par);
  `temporalReach/Path/Centrality` over spells with `stepTime=` and `backward=` (tPath, tReach);
  `statsOverTime(measures=[command, function, "formula"])` per state (tSnaStats, tErgmStats);
  `plotSpells()` (spell timeline) and `plotTransmission()` (line chart series with `nokey`);
  `simulateTERGM(..., ranges=true)`. Not done: proximity timeline, time-varying attributes on one
  element, a spell-table/wave-list loader.
- [x] **4. Polar morph + `recenter(v)`.** `morph(s, path="polar", center=v)`: radius/angle interpolated about
  a moving centre. `recenter(v)`: radial tree around v, the new focus takes the old one's place on screen
  and the old focus keeps its bearing (Yee et al. 2001). Not done: keeping child order between trees.

### Next (re-ranked after item 16)
- [x] **7. `layoutStates(groups=field)`.** Each group's home = mean of its members' union positions;
  anchors = halfway between a node's union position and its group's home. Groups ~35% tighter
  (sample graph, louvain tracked). Not with online=true.
- [x] **15. `plotTrajectory(nodes, measure="degree")`.** A line per node across states (degree from the
  state's shown edges, or a saved numeric field). Not done: change points; lines don't link to nodes.
- [x] **12. `clusterStates(smooth=true)`** + `leidenClusters(initial=field)`. Leiden per state on the
  shown subgraph only, warm-started from the previous state; writes into each state. Consecutive NMI
  0.96–0.98 → 0.97–0.98 (sample graph, 30 edges hidden per step).
- [~] **13. Partition stability.** clusterStates reports consecutive NMI per state. Not done: the
  baseline (NMI between two runs on the same state) that says which changes are noise.
- [~] **9. Event timeline.** Nodes as rows, time across, edges as marks (needs a time field, as
  makeSnapshots). `plotSpells` draws ranges this way; point events from a time field are left.
- [~] **17. Spell import.** A spell table (onset, terminus, tail, head) or a list of waves straight into
  ranges (today `addRange` in a loop); GEXF spells. Done 2026-12-25: networkDynamic objects from R files
  (`makeFromRData`) bring their spells as ranges.
- [ ] **18. Proximity timeline** (ndtv): nodes as lines whose vertical gaps track graph distance per slice
  (1-D MDS per state, aligned).
- [ ] **4b. Radial child order.** recenter keeps each node's children in the same angular order (Yee).

### Later
- [x] **19. Time-varying attributes.** A value per spell on one element (networkDynamic's TEAs,
  `when.*.attrs.match`); per-state fields cover animation today. Done 2026-12-25: `addTimed`, `getTimed`;
  `showTime` and `makeSnapshots(rule="earliest"/"latest"/"all")` set the values (match networkDynamic);
  saved with the graph. Left: `when.*.attrs.match`; undo of the spells themselves.
- [ ] **10. Ego timeline (1.5D).** A node's contacts along a time axis at first contact.
- [ ] **3. Coherent group motion.** `morph(s, groups=field)`: each group moves rigidly first, then settles.
- [ ] **5. Staggered starts, duration scaled by motion, optional trails.**

## Log
- 2026-12-11 Phase 1: `fit_rotation` (Kabsch) + `morph(align=)`; staged morph in the renderer
  (`Morph.staged`, `stepStaged`). Tests: py/tests/test_morph_align.py, e2e "morph is staged".
- 2026-12-11 Galleries: shared tiles (`clusterview.py`: `emit_tiles(side, shared)`, `group_tile`,
  `state_tile`, `gallery_format`), dock strip mode with per-node pointing (`nids`) and click-to-run
  (`code`). Tests: py/tests/test_gallery.py, e2e "stateGallery is a film strip". Manual figure filmstrip.png.
- 2026-12-11 layoutStates (states.py), stability blend = stress + per-node anchor; tests in
  test_morph_align.py; manual §11. Measured on a 150-node growth sequence: mean move per step
  ~130 px (0), ~25 (0.5), 0 (1).
- 2026-12-11 Items 11b, 14, 6b, 8, 4 (one pass). Files: clusterview.py (state_tile prev), best.py
  (changes=), snaptime.py (makeSnapshots, plotFlow), states.py (online, polar, recenter), dock.ts (ghosts,
  drawFlow), renderer.ts (moveNode polar), vegalite.ts (flow). Tests: py/tests/test_dynamic.py, e2e
  "film strip shows what came and went". Bug found: radialLayout flushes, so recenter writes positions
  itself (else the morph starts from the raw layout).
- 2026-12-11 Items 7 and 15: layoutStates(groups=), plotTrajectory (snaptime.py). Tests in test_dynamic.py.
- 2026-12-11 Item 12 (+ part of 13). Found: analyses count hidden elements, so per-state analyses
  must remove hidden ones (clusterStates does it in scratch()). The same holds for statsOverTime?
  (it builds its own edge lists, so fine) and anything else run on states made with visibility.
- 2026-12-11 Gaps: `shownOnly()` / `analyzeStates(fn or field)` (analyses on shown elements only, saved
  per state); `plotLine(links=)` + plotTrajectory lines linked to their nodes; sideBySide marks (green
  border / red ghosts) and a fix: numbered states (1999) never drew on the right (the display asks for
  "1999"); session._state_named; `plotFlow(side="bottom")` full-width under the strip; figures
  docs/manual/img/dynamic.png and cookbooks/core/img/app-through-time.png.
- 2026-12-24 Item 16 (spells). Files: ranges.py (spell_on, spell_window, clipped, spellTable,
  spellDurations, plotSpells), temporalpaths.py (spell_foremost: Dijkstra on arrival times;
  backward = forward in reversed time), snaptime.py (spell_snapshots, statsOverTime custom measures:
  callables in shownOnly, formulas by one ergmStats(states=) call), ergm.py (simulateTERGM ranges=),
  dock.ts/vegalite.ts (`nokey`). Tests: py/tests/test_spells.py, e2e "plotSpells draws a bar per spell".
  Matched R networkDynamic 0.12.0/tsna on the wheel (durations, tPath fwd/bkwd with step 0 and 1,
  tReach, network.extract at/any/all, tErgmStats, triad census), a tergm simulation (16 nodes, 25
  slices) and Sampson's three waves (tPath's tdist and previous vectors equal). Found:
  statsOverTime(states=) skipped a state whose node and edge counts equaled the one before (right
  for growth only); fixed. tsna's tPath checks `wait + step > terminus` against absolute time; GUESS
  checks departure + step <= terminus (equal on integer data).
