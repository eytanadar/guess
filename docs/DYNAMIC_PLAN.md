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

### Next (re-ranked after layoutStates)
- [ ] **11b. Difference encoding in the film strip.** Now the cheapest high-value step: frames are stable,
  so marking new (green) / leaving (faint red ghosts) per frame makes change readable at a glance. Same
  in `sideBySide`.
- [ ] **14. `makeSnapshots(time, step, window, ttl=)`.** Event data → states; with layoutStates and the
  strip this gives the whole pipeline on real data. Unblocks testing everything on non-toy sequences.
- [ ] **6b. Online `layoutStates(online=true)`.** For streaming/long sequences: each state starts from
  the previous one; anchor weight grows with a node's age.
- [ ] **8. Community flow (alluvial).** From trackCommunities; under the strip, columns aligned to frames.
- [ ] **4. Polar morph + animated re-centring.** `path="polar", center=v`.

### Later
- [ ] **7. Community-anchored layout.** Stable community centroids (trackCommunities ids), nodes around them.
- [ ] **9. Event timeline (TimeArcs / massive sequence view).** Nodes as rows, time on x, edges as lines.
- [ ] **10. Ego timeline (1.5D).** A node's contacts along a time axis at first contact.
- [ ] **3. Coherent group motion.** `morph(s, groups=field)`: each group moves rigidly first, then settles.
- [ ] **5. Staggered starts, duration scaled by motion, optional trails.**
- [ ] **12. Smoothed dynamic communities.** Warm-start Louvain from the previous partition; multislice
  coupling (Mucha et al.).
- [ ] **13. `partitionStability(field)`.** Consecutive NMI vs NMI under small perturbation.
- [ ] **15. Node trajectories.** Per-node measures across states, with change points.

## Log
- 2026-12-11 Phase 1: `fit_rotation` (Kabsch) + `morph(align=)`; staged morph in the renderer
  (`Morph.staged`, `stepStaged`). Tests: py/tests/test_morph_align.py, e2e "morph is staged".
- 2026-12-11 Galleries: shared tiles (`clusterview.py`: `emit_tiles(side, shared)`, `group_tile`,
  `state_tile`, `gallery_format`), dock strip mode with per-node pointing (`nids`) and click-to-run
  (`code`). Tests: py/tests/test_gallery.py, e2e "stateGallery is a film strip". Manual figure filmstrip.png.
- 2026-12-11 layoutStates (states.py), stability blend = stress + per-node anchor; tests in
  test_morph_align.py; manual §11. Measured on a 150-node growth sequence: mean move per step
  ~130 px (0), ~25 (0.5), 0 (1).
