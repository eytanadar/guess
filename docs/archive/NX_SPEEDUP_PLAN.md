# networkx speed-up plan

Survey of 2026-12-27: GUESS functions that call networkx or loop in pure Python,
and faster routes through igraph, numpy or the C kernel.

## Status

Done 2026-12-27 (tests: `py/tests/test_nx_speedups.py`, igraph path against the networkx one).
Times: makeRMat(n, 3n, seed=1), 10k / 100k, before → after; bowTie on the directed version.

- Row 1 done: `constraint`, `effsize`, `efficiency`, `burt_hierarchy` (`structure._burt`).
  10k: >60 s each → 0.20 / 0.12 / 0.12 / 0.11 s; 100k: never → 1.96 / 1.85 / 1.88 / 1.84 s.
- Row 2 done: `bowTie`, one search from all "in" nodes and one from all "out" nodes. 10k 39.4 → 0.84 s;
  100k (~40 min est.) → 3.3 s.
- Row 4 done: `cliquePercolationClusters` (`moreclusters._clique_percolation`). 10k 19.6 → 0.15 s;
  100k never → 3.9 s. Deviation: no union-find over a dict of subsets (that took >60 s and ~0.5 GB
  at 100k); the (k-1)-subsets are numpy rows, sorted, and cliques sharing one are joined by igraph
  components. Above 2e7 subset entries it compares cliques that share a node, as networkx does.
- Row 5 done: `wcloseness`, distance graph built from arrays. 10k 88 → 8.6-11 s (all-pairs Dijkstra
  in igraph is most of it); 100k not run (est. 15 min, the C call can't be interrupted).
- Row 7 done: `averageClustering`, `transitivity` (igraph straight from the GUESS graph) and
  `igr.average_clustering` / `igr.transitivity` for smallWorld, orastats, cugTest, snapgen,
  snapmodels, best. 10k 1.16 / 1.34 → 0.05 / 0.07 s; 100k 7.9 / 8.3 → 0.42 / 0.39 s.
- Row 9 done: `wclustering` (Onnela, numpy over igraph triangles). 10k 2.0 → 0.13 s;
  100k 13.7 → 0.93 s. Deviation: all weights <= 0 now gives 0s where networkx divided by zero.
- Row 15 done: `cliques()` and `findMotifs("clique")` through `igr.graph_cliques` (igraph from the
  GUESS graph, networkx without igraph). cliques 10k 0.79 → 0.17 s, 100k 3.9 → 2.5 s; clique
  motifs 0.41 → 0.21 s, 100k 2.7 → 2.6 s (the rest of motifs dominates). Deviation: equal-size
  cliques are now ordered by their sorted node ids instead of networkx's discovery order, which
  can change which ties `cliques(limit=)` keeps and which nodes a clique motif claims first.
- Row 8 done: `cugTest` with a built-in measure and igraph loaded draws its nulls in igraph
  (`Erdos_Renyi(n, m)`; `rewire(n=4m)` on a copy, seeded per sample) and computes the statistic
  there (`inference._cug_igraph`; observed values identical to networkx's on directed and
  undirected test graphs). makeRMat(10k, 30k, seed=1, undirected): transitivity, default 200
  samples × 2 models, 150 → 9.3 s; degreeAssortativity 20 samples 20.2 → 0.9 s;
  averagePathLength 2 samples 197 → 8.5 s (default 200: ~5.5 h → ~11 min; igraph's all-pairs
  BFS, ~1.6 s per graph, is all of it). Callable measures keep the networkx path. Deviation: not
  `rewired_arcs`, whose degree-preserving nulls are biased: on makeRMat(300, 900) its mean degree
  assortativity is -0.244 at 5, 20 or 50 rounds, against -0.197 for networkx's double_edge_swap
  and igraph's `rewire` and `Degree_Sequence(method="edge_switching_simple")`. Its other callers
  (motif rewiring, clustercompare, structure.py:824) share this; fixed since, see below.
- Generators done (full GUESS command, CPython, mean degree 6, 10k / 100k, before → after):
  makeSimpleRandom 0.73 / 4.98 → 0.57 / 3.45 s; makeSimpleDirectedRandom 0.47 / 5.30 →
  0.45 / 3.38 s; makeErdosRenyiRandom 3.51 / 335 → 0.39 / 3.36 s; makeGeometricRandom 25.9 / not
  run (all pairs) → 0.36 / 3.35 s; makeRandomRegular 0.50 / 5.84 → 0.34 / 3.07 s;
  makeBarabasiAlbertRandom 0.56 / 5.48 → 0.43 / 3.94 s. What's left is building the GUESS graph
  (`make_from` / `build`, ~3 s at 100k). igraph `Erdos_Renyi`, `Barabasi(zero_appeal=1,
  psumtree, start_from=v isolated seeds)` (the old degree+1 rule; `born` from the node index),
  `GRG` (vertices shuffled: igraph numbers points by x), `K_Regular`. K_Regular's heuristic
  stalls on dense sequences (100 nodes, k = 98 never finished), not on size (100k, k = 6 in
  0.14 s), so above k = (n-1)/2 it takes the complement of a (n-1-k)-regular graph. Seeds: same
  seed same graph, the caller's `random` state untouched (`igr._Seeded`, or gen()'s own save
  and restore); the graphs differ from networkx's. Recipe and explainer prose updated
  (cookbooks core, economics, sna, text; ch17 explainers' seeds re-picked so their stories'
  claims hold). Left on networkx: makeWattsStrogatz (igraph rewires both ends of an edge, which
  changes what p means; a numpy version saved 0.3 s of a 5.2 s command at 100k),
  makePowerlawCluster (no igraph equivalent; a Python loop would be no faster),
  makeKleinbergRandom and makeEppsteinRandom (quadratic, not in the table), and the
  null models of bestModel and the roles comparison (n is bounded by their n × n matrices,
  so the generator time doesn't matter).
- `rewired_arcs` bias fixed: the batched round judged each swap against arcs other swaps in the
  round removed or made, so a round wasn't a reversible move. Now a pair sharing any old or new arc
  with another pair sits the round out; the rest can't interact, and the result is uniform over
  graphs with the degrees (enumeration test, `py/tests/test_rewire.py`). makeRMat(300, 900) mean
  assortativity -0.278 → -0.237 (networkx / igraph -0.235); directed reciprocity and assortativity
  now match igraph and a sequential swap. ~25% slower per round. Recipe numbers updated
  (clusterSignificance z in core, smallWorld σ and richClub in brain, richClub in infrastructure).
- Row 11 done: `twoModeCentrality` closeness / betweenness by igraph on the biadjacency matrix
  (`twomode._two_mode_paths`), networkx's normalisations kept. 10k (alternate nodes as sides):
  8.6 / 45 s → 0.91 / 1.43 s. Same stored values (rounded to 6 places). 100k not run: `two_mode`
  builds a dense |R| × |C| matrix (20 GB at 100k), untouched here.
- Row 12 done: `bridges`, `cutNodes` (igraph multigraph, so parallel edges are never bridges),
  `spanningTree`, degree `assortativity` (`igr.simple_undirected`). 10k 0.16 / 0.04 / 0.07 /
  0.07 s → 0.008 / 0.007 / 0.023 / 0.019 s; 100k 1.56 / 0.61 / 0.76 / 1.01 s → 0.13 / 0.12 /
  0.56 / 0.30 s. Same sets and order. spanningTree is still networkx's tree: igraph gets each
  pair's position in Kruskal's stable weight order as its weight, so ties break the same way;
  a NaN weight falls back to networkx (its error). Field assortativity stays on networkx.
- Row 14 done: `richClub` without networkx (`extras._rich_club`, numpy; rewiring straight on the
  arc array in networkx's edge order, so the same seed gives the same values). `rewired_arcs`:
  sorted-key lookups by searchsorted instead of `np.isin`, shared arcs by one argsort instead of
  `np.unique`; output identical (checked on 200 graphs), 20 rounds at 300k edges 3.6 → 1.6 s.
  richClub 10k 1.52 → 0.68 s, 100k 18.5 → 8.5 s (normalized, 5 trials; raw 0.74 → 0.20 s).
- Batch A (rows 3, 5, 6, 13) done: one compiled all-sources sweep, `py/guess/kernel/paths_kernel.c`
  (BFS, or Dijkstra with lengths; per source reach, distance sum and farthest distance, plus
  stress's path-count accumulation, and group betweenness's counts with and without the group),
  linked into the ERGM kernel library and `.wasm`, called in chunks of sources
  (`ergmkernel.paths_sweep` / `paths_group`; tests `py/tests/test_paths_kernel.py`, e2e in
  `ergmkernel.spec.ts`). Each field runs its own sweep (about 1.15 s at 10k). 10k before → after:
  `stress` 67.5 → 2.1 s; `domain_prestige` / `proximity_prestige` 13.3 / 13.7 → 1.16 / 1.16 s;
  `radiality` / `integration` 22.2 / 21.1 → 1.15 / 1.15 s; `groupCentrality` (20-node group)
  300 → 2.6 s; `wcloseness` 3.75 (igraph) → 3.5 s (no real gain over igraph's Dijkstra, but no
  second reach sweep and no networkx when igraph isn't loaded, 88 s before). 100k (kernel): stress 194 s
  (~3 h est. before), domain / proximity prestige 94 / 93 s (~30 min est. before); the others
  scale the same (80-90x their 10k time: n sources × m arcs, and cache misses at this size). Results: stress, prestige, radiality and integration identical;
  wcloseness equal to 1e-15 (summation order). Stress counts in doubles (int64 overflows on big
  graphs): exact below 2^53, relative error ~1e-15 above (a chain of 4-cycles past 2^63 is
  checked against Python's exact ints). Deviation: groupCentrality's betweenness on disconnected
  graphs is the definition (checked by listing every shortest path); networkx's
  `group_betweenness_centrality` there depends on the order of the group's members (a 23-node
  test graph: 0.295 vs 0.303-0.316 by order). Same on connected graphs. Without the kernel
  (no C compiler, or before the page loads it) the old Python / igraph / networkx code runs.
- All rows keep the old networkx code as the fallback when igraph isn't loaded.
- Not started: the rest of the table.


Graphs: GUESS `makeRMat(n, 3n, seed=1, directed=False, layout=False)` (10k nodes / 30k edges,
100k / 300k; heavy-tailed degrees), CPython 3.14 desktop, igraph on, no scipy (as in the browser).
Times include building the networkx graph (`to_networkx`, `_undirected`) or the igraph graph
(`igr.from_graph`: 0.017 s at 10k, 0.48 s at 100k). ">30s" = hit the timer. The timing scripts and prototypes were scratch files and are not kept.

Already done or planned (not re-proposed): SPEEDUP_PLAN §1-2, SCALE_PLAN item 3
(weakComponentClusters, biComponentClusters, averageClustering, modularity, shortestPath,
nx_betweenness). Rows 7 and 12 add measurements and extra callers for those.

## Ranked table

| # | Command / field | file:line | Now 10k / 100k | Route | Speed-up | Same results? | Effort |
|---|---|---|---|---|---|---|---|
| 1 | fields `constraint`, `effsize`, `efficiency`, `burt_hierarchy` | structure.py:232-249, egostats.py:103-117 | 1k: 25 / 42 / 41 / 52 s; 10k: >30 s each (hours est.) / never | numpy over igraph `list_triangles` (prototype `burt.py`) | 10k: 0.10 s, 100k: 1.6 s (>1000x) | yes: equal to 1e-9 against nx (weighted, 5 graphs) | S |
| 2 | `bowTie` | metrics.py:196-197 | 2k 0.53 s, 10k 25.5 s; 100k ~40 min est. (quadratic) | one multi-source BFS instead of a union of per-node descendants | whole command 0.49 s / 5.0 s (50x at 10k) | yes (sets) | S |
| 3 | field `stress` | analysis.py:262 | 1k 0.74, 2k 3.85, 3k 8.5 s; 10k >30 s (~100 s est.); 100k ~3 h est. | C kernel (Brandes BFS with path counts); igraph has no stress | igraph betweenness as proxy: 0.28 s at 3k (30x), ~2 s at 10k (~50x) | yes up to overflow: counts exceed 2^63 on big graphs (Python ints now); use double or uint128 | M |
| 4 | `cliquePercolationClusters` | moreclusters.py:752 | >40 s / never | igraph `maximal_cliques(min=k)` + union-find over (k-1)-subsets (prototype `cpm.py`) | 0.14 s / 4.7 s (>300x) | yes: identical for k=3,4 on 12 graphs | S |
| 5 | fields `wcloseness` | analysis.py:259 | 1k 1.4 s; 10k >30 s (~140 s est.) | igraph `closeness(weights=dist, mode="in")` × Wasserman-Faust factor (reach-1)/(n-1) | 10k 5.1 s (6x measured, ~25x est.) | yes (sums, no tie issue); directed = incoming, as nx | S |
| 6 | fields `domain_prestige`, `proximity_prestige`, `radiality`, `integration` | measures.py:100-143, orastats.py:38-44 | 13 / 13 / 20 / 21 s; 100k ~30 min est. | igraph: `neighborhood_size(order=n)` + `closeness` + `diameter` (prototype `prest.py`); better: one C-kernel BFS sweep giving reach, sum, max | igraph 5.9 s for all four at 10k (2-3.5x); kernel est. 1-2 s (10x) | yes: matched exactly at 2k | S (igraph) / M (kernel) |
| 7 | `averageClustering`, `transitivity` (+ smallWorld, orastats, cugTest, snapmodels, snapgen, best) | analysis.py:558, structure.py:1046, communication.py:673, orastats.py:82 | 0.78 / 0.82 s; 12.4 / 12.5 s | igraph `transitivity_avglocal_undirected(mode="zero")`, `transitivity_undirected()` | 0.04-0.05 s / 0.45 s (28x) | yes after `simplify()` (nx ignores self-loops and merges parallels) | S |
| 8 | `cugTest` (default 200 samples × 2 models) | inference.py:64-114, 420-440 | 8 samples 7.1 s → ~6 min default; averagePathLength 2 samples >40 s | null graphs from numpy (`rewired_arcs`, G(n,m) in numpy) straight into igraph; built-in measures in igraph (`transitivity`, `average_path_length`, `diameter`, `assortativity_degree`, `reciprocity`, components) | per "degrees" sample 1.5 s → 0.43 s; per "density" sample 0.7 s → ~0.02 s; paths: minutes → ~3 s; overall ~5x, ~15x with fewer rewiring rounds | NO: null draws change for a given seed; callable measures still need a networkx graph | M |
| 9 | field `wclustering` | measures.py:177-187 | 1.16 s / 20.0 s | numpy over igraph triangles (Onnela formula) | ~1 s at 100k est. (20x) | yes; NOT igraph's weighted transitivity (Barrat, different values) | S |
| 10 | `egoSplitClusters` | moreclusters.py:811-815 | 2.8 s / 29.7 s (75% in networkx subgraph-view BFS) | personas = components of an igraph graph on arcs, joined by triangles | est. 5-10x | yes only if persona ids keep the current order (Louvain depends on it) | M |
| 11 | `twoModeCentrality` betweenness / closeness | twomode.py:765-767 | not timed (nx betweenness/closeness, pure Python) | igraph `betweenness` / `closeness` + Borgatti-Everett normalisation | ~26x (as the betweenness field) | float near-ties as in nx_betweenness | S |
| 12 | `bridges`, `cutNodes`, `spanningTree`, `assortativity` (and the SCALE_PLAN item 3 ones) | structure.py:400, 409, 436, 643 | 0.38 / 0.12 / 0.19 / 0.22 s; 3.2 / 1.2 / 1.6 / 2.1 s | igraph `bridges`, `articulation_points`, `spanning_tree`, `assortativity_degree` | 0.45 / 0.45 / 0.40 / 0.41 s at 100k (3-7x; conversion is most of it) | bridges/cutNodes yes; spanningTree may pick another tree on equal weights | S |
| 13 | `groupCentrality` | egostats.py:376-378 | >40 s at 10k | C kernel: path counts with and without the group (Brandes 2008); closeness/degree already cheap | est. 50x | yes | M |
| 14 | `richClub` | extras.py:355-363 | 4.7 s / 38 s | 70% is our own `rewired_arcs` (np.isin/unique each of 20 rounds), 25% nx rich club; numpy rich club + cheaper rewiring | est. 2-3x | rewiring change alters normalised values for a seed | S |
| 15 | `cliques()`, `motifs("clique")` | measures.py:375, extras.py:180 | nx.find_cliques directly (missed by the igr.maximal_cliques switch) | `igr.maximal_cliques` | 4x (SPEEDUP_PLAN measure) | same sets; order is re-sorted already | S |

## Notes

1. **Burt measures.** networkx's loop recomputes each neighbour's normalising sum inside
   every `local_constraint` call (cost grows like sum of deg^3), and its sparse path needs
   scipy, which the browser lacks. The prototype: p_uv = w_uv / s_u, m_uv = w_uv / max_u, then
   for each triangle (u, v, c) adds p_uc·p_cv to arc (u, v) (constraint) and p_uc·m_vc to u
   (redundancy). Per-arc local constraint feeds `burt_hierarchy` too; `efficiency` = effsize/deg.
   Keep `_undirected`'s rules: self-loops dropped, the first parallel edge's weight (from_graph
   keeps the last), isolates NaN. Zero/negative weights need the same treatment nx gives them.
2. **bowTie.** `set().union(*(nx.descendants(G, v) for v in in_))` runs a BFS from every "in"
   node, each crossing the core. Seed one BFS with the successors of all of `in_` (reached in
   one or more steps, as descendants() means), likewise for `to_out`. Pure Python is enough.
3. **stress.** Python ints keep exact counts; a C kernel needs a counter type. Sits naturally
   beside the ERGM/SAOM kernel (`py/guess/kernel/`), but it needs the wasm build like the others.
4. **Clique percolation.** Combinations of size k-1 explode for big cliques with mid-sized k
   (a 30-clique at k=10 gives 14M keys); fall back to pairwise clique overlap (as nx) when the
   sum of C(|c|, k-1) is large.
5. **wcloseness.** igraph's normalized closeness is (reached)/(sum); multiply by
   reached/(n-1) for nx's default wf_improved. Reach: component sizes when undirected, else a
   second sweep. The distance graph itself is still built through networkx (`_distance_graph`);
   build it from arrays too.
6. **Prestige / radiality.** igraph's `distances` is unusable here: returning 10k × 10k Python
   floats took 48 s. Each igraph all-source sweep costs ~2-3 s at 10k, so three sweeps only
   win 2-3x; a kernel sweep returning (reach, sum, max) per source gets ~10x. On undirected
   graphs radiality = integration and `distance_stats` (already igraph) has what they need.
7. **Clustering.** Five more callers than SCALE_PLAN lists use `nx.average_clustering` or
   `nx.transitivity` (smallWorld runs it on every null graph; cugTest on 400).
8. **cugTest.** The networkx swap (0.92 s per sample at 10k) is not much slower than our
   `rewired_arcs` with 20 rounds (0.42 s); nx makes 2m swap attempts, about 4-5 rounds' worth,
   so rounds=5 would match its mixing at a quarter of the cost. `averagePathLength`/`diameter`
   build all-pairs dicts in Python: the biggest single win in this command.
9. **wclustering** must stay Onnela's geometric mean of normalised weights (nx); igraph's
   weighted local transitivity is Barrat's.
10. **egoSplit.** nx `G.subgraph(G[v])` views filter every neighbour lookup; an arc graph
   (vertex = (v, u), edge between (v, u) and (v, w) for each triangle v-u-w) gives every
   persona in one igraph `connected_components` call. Number personas by (v, first member in
   graph order) to keep Louvain's input identical.
11. **Small wins.** `igr.IG` (used by every igraph field) costs 0.83 s at 100k vs 0.48 s for
   `from_graph`; switching saves ~0.35 s per field at 100k.

## Measured and NOT worth changing

- `edgeBetweennessClusters` (Girvan-Newman): igraph `community_edge_betweenness` builds the
  whole dendrogram, networkx stops at `count`: igraph is 9-20x SLOWER (400 nodes 0.6 vs 5.6 s;
  1k 3.3 vs 66 s).
- `lambdaSets` (`nx.k_edge_components`): 0.5 s / 4.3 s; igraph `gomory_hu_tree` >40 s at 10k.
- `kComponents(k>=3)` (`nx.k_components`): slow (>40 s at 10k) but igraph `cohesive_blocks` is
  no faster (300 nodes: 10.4 vs 8.8 s).
- `best.graph_stats` (bestModel): 0.2 s a call, models capped at 2,000 nodes.
- `reciprocity` (0.38 s at 10k), `generation` (0.82 s at 100k), ancestors/descendants (one
  BFS), `weakComponentClusters`/`biComponentClusters`/`kComponents(1,2)` (0.15-0.5 s at 10k,
  1-4.5 s at 100k; already in SCALE_PLAN item 3; conversion is half the igraph time).
- `subgraph_centrality` (>30 s at 10k): numpy dense `eigh`, O(n^3), not Python; needs a
  different algorithm (Lanczos/expm), not igraph.

Not timed, not worth it:
- Generators (gnm, gnp, watts_strogatz, barabasi_albert, configuration_model,
  random_regular, random_geometric, powerlaw_cluster, navigable_small_world, LFR) and the
  named graphs in interop: one call each, GUESS node creation dominates, and igraph's RNG
  would change every seeded graph.
- `maxMatching()` general graphs: nx blossom O(n^3), capped at 5,000; python-igraph has
  matching for bipartite graphs only.
- `transitiveClosure` (quadratic output), `transitiveReduction` (DAG only; igraph has none),
  `lineGraph` (output-bound), `check_planarity` (linear; no igraph equivalent),
  `greedy_color` (linear; igraph's strategy differs), `network_simplex`/`min_cost_flow`
  (small inputs), krackhardt (capped at 1,000), `clusterview` spring_layout (cluster graph).
- `bridgeCentrality` (varnets.py:959-968): all-pairs Dijkstra plus `all_shortest_paths` for
  every pair (n^2 searches), but used on psychometric networks of tens of nodes.
- `motifs`/patterns k-shortest paths (patterns.py:422): Yen per source-target pair; igraph has
  `get_k_shortest_paths`, but inputs are a few chosen nodes.
- twoModeStats Latapy / Robins-Alexander clustering, Hopcroft-Karp: small ecological webs.

## Generators (revisited 2026-12-27)

Changing seeded output is acceptable for now (small user base), so generators are back on
the table. Generator call alone, CPython, average degree 6:

| Generator | networkx 10k / 100k | igraph 10k / 100k |
|---|---|---|
| gnm | 0.33 / 1.88 s | 0.18 / 0.29 s |
| watts_strogatz | 0.13 / 0.92 s | 0.007 / 0.14 s |
| barabasi_albert | 0.19 / 1.62 s | 0.009 / 0.19 s |
| powerlaw_cluster | 0.20 / 1.71 s | none in igraph |
| random_regular | 0.23 / 3.24 s | K_Regular 0.01 s at 10k; did not finish at 100k (check) |
| random_geometric | over 90 s at 10k (no scipy: all pairs) | GRG 0.04 / 0.23 s |

Callers: algorithms.py:223-300, measures.py:825-902, best.py:512-522, inference.py:428
(cugTest, row 8), roles.py:204-207, snapgenerators.py:312. Queued after rows 1-15; also
row 8 (cugTest), whose seed change is now acceptable. Done 2026-12-27: see Status.

- Closed 2026-12-28: the rows above were the ones worth doing; the rest of the table was not needed.
