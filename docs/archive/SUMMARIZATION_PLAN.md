# Graph summarization plan

From Liu, Safavi, Dighe and Koutra, "Graph Summarization Methods and
Applications: A Survey" (ACM Computing Surveys 51(3), 2018), checked against
what GUESS has (2026-12-22). Write every method from its paper, in our own
code and words (no GPL/LGPL code).

## Already covered

| Survey category | GUESS |
|---|---|
| Grouping into supernodes | `collapseBy`, `zoomGroups` / semantic zoom, `blockmodel`, `makeBlockModel` |
| Attribute grouping (S-Node, SNAP) | `collapseBy(field)`, `groupBy`, `showGroupsAs` |
| Motif simplification (Dunne and Shneiderman 2013) | `findMotifs`, `collapseMotifs` |
| Compression with power edges | `powerGraph` (exact bicliques and cliques) |
| Sparsification | `bestBackbone`, `backboneLayout`, `condenseGraph`, `simplify` |
| Sampling | `sampleGraph` |
| Snapshots | `makeSnapshots`, `temporalMotifs` |

## To build (in this order)

### 1. VoG: a vocabulary of structures (Koutra et al. 2014)

The graph as a short ranked list of structures: full and near cliques, stars,
chains, full and near bipartite cores. A structure is kept when it shortens
the MDL description of the graph (model bits + error bits).

- Candidates: split the graph into subgraphs (VoG uses SlashBurn: remove hubs,
  take the pieces; or our communities), label each candidate with the
  structure type that encodes it in the fewest bits.
- Selection: "top-k" by gain, and the greedy "stepwise" pass that keeps a
  structure only if the total description gets shorter.
- Command sketch: `structures(k=10)` returns rows (type, nodes, gain); a
  table plus a tile gallery (`panel=true`) like `showMotifs`; clicking a tile
  selects its nodes; `collapse=true` folds each into a meta-node labeled with
  its type.
- Tests: planted cliques/stars/bicliques/chains in noise are found and typed;
  description length falls with each kept structure.

### 2. k-SNAP: attribute-and-relationship grouping (Tian et al. 2008)

Start from the groups of a field (or one group), split groups until every
group relates to each other group in the same way, k = the number of groups.
Shows how departments connect, not just who is in which.

- Top-down: split the group whose members disagree most on which groups they
  link to (participation ratio), until k groups.
- Command sketch: `snapGroups(dept, k=10)` writes `snap_class`; `collapse`
  shows the summary graph with superedge strength = participation ratio.
- Tests: on a planted block graph it recovers the blocks; k = number of
  attribute values gives the attribute grouping itself.

### 3. MDL supergraph with corrections (Navlakha et al. 2008; SSumM, Lee et al. 2020)

Supernodes, superedges, and corrections (edges to add or remove) that
rebuild the graph exactly; a lossy mode drops corrections and reports the
reconstruction error. Complements `powerGraph`, which needs complete
bicliques.

- Greedy merging of node pairs two hops apart by cost reduction (Navlakha);
  SSumM's sparse, size-budgeted version for big graphs.
- Command sketch: `summarize(budget=0.3, lossless=true)` → supernode field,
  superedges drawn as collapsed groups, corrections listed; prints the size
  saving and (lossy) the error.
- Tests: lossless mode reconstructs the edge set exactly; the cost never rises
  with a merge.

## Later

- Reconstruction-error summaries (GraSS; Riondato et al. 2014): an `error=`
  readout on blockmodels.
- CoarseNet / NetCondense: coarsening that keeps the leading eigenvalue (for
  the epidemic and cascade tools).
- TimeCrunch: VoG over snapshots (structures that last, repeat or flicker),
  after 1.
- Query-preserving, dedensification, privacy summaries: database-oriented;
  skipped.

## Status

- [x] 1. VoG `structures` (2026-12-22): SlashBurn + louvain candidates, trimmed; greedy or top-k;
      field, table, gallery, collapse. world-airports (3.3k nodes) 11 s, mostly labeling big candidates
- [x] 2. k-SNAP `snapGroups(by, k)`: top-down splits by participation; k below the number of
      values is an error (k-SNAP only splits)
- [x] 3. MDL supergraph `supergraph()`: Navlakha's randomized greedy, lossless (verified rebuild);
      lossy = superedges alone with the error count. Not done: SSumM's budgeted lossy mode;
      2-hop candidates are sampled (200) for hubs
