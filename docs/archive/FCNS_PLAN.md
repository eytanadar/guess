# Plan: GUESS against "A First Course in Network Science"

The check (2026-12-28) ran every tutorial of Menczer, Fortunato & Davis's course (FirstCourseNetworkScience/,
untracked, CC BY 4.0; networkx notebooks) in GUESS and compared with networkx 3.7. Every analysis step
gives networkx's numbers once the data is in; the trouble is reading files, and a few missing commands.
Reports: the session scratchpad's fcns/ folder.

Rules: the course's datasets stay out of the repo (many outside sources); tests use repo data or small
generated files. networkx (BSD) and the course code (CC BY) may be read. Targeted tests per batch, one full
check at the end, then commit.

## Batch H: readers (data loads wrong without an error)

1. Comment lines are part of the delimiter sniffing (`gexf._rows`): "# Unweighted, undirected" makes a
   space-separated file comma-separated (ia-enron-only: 625 nodes / 1 edge; C. elegans; Everglades).
2. A space/tab-separated edge list whose third column isn't numeric (networkx's `{}` data column, string
   weights after string ids, a `#Source Target Weight` header) is read as an adjacency list: extra
   nodes, doubled edges (openflights, enwiki_math, email-Enron, retweet digraph, IMDB costar).
3. networkx `.adjlist` files (lines of different lengths, single-name lines) can't be read
   (friends.adjlist: 8 nodes, 0 edges; `makeFromCSV(header=false)` adds a node `col1`).
4. `makeFromGraphML` and `makeFromCSV` don't unpack `.gz` (ParseError / junk nodes); only `makeFromFile`
   does. `makeFromFile` has no `directed=`.
5. GraphML ids are dropped when `name` becomes the node name (openflights loses IND): keep the id as a field.
6. Plain edge-list / adjacency-list reading with `comments=`, `delimiter=`, `directed=` (networkx's
   read_edgelist / read_adjlist), as options or commands.

## Batch I: small fixes and commands

1. `groupEdges` prints wrong counts ("26 edges folded into 14" for 40 folded; "2203 folded into 2203").
2. cookbooks/social: the "handles as names" pitfall (no `alice_bsky_social` variable is made) and
   `addDirectedEdge` doesn't create nodes.
3. `hasPath(a, b)`, `isPartition`, degree heterogeneity <k²>/<k>², histogram counts and bins as values,
   `addCycle` / `addPath` (creating nodes), maybe `addEdge` creating missing nodes.
4. Normalised betweenness (networkx's convention) as an option; the manual says the field is raw.
5. `modularity` of a list of node sets, and `weight=` (unweighted Q on a weighted graph).
6. Girvan-Newman's whole sequence or its best-modularity level in one call (not k reruns).
7. The textbook Barabási-Albert model under the obvious name (`makeBarabasiAlbertRandom` attaches by
   degree+1 from isolated seeds: BA(100,3) gives 288 edges, C .121, 11% disconnected vs 294, .159,
   connected; `makeBarabasiAlbertAging(n, m, 0)` is the textbook one). Also SAND 8.43 (R's 1235 edges).
8. `averagePathLength(sample=k)` for very large graphs.
9. `spread`'s fixed default seed repeats the same outbreak; generators print on every call in loops.

## Batch J: opinion dynamics

1. A voter model: synchronous and asynchronous, several opinions, a stop at consensus, the adaptive
   "unfriend" variant (chapter 7).
2. A general discrete-state simulator (as the course's simulation.py): initial state, a transition
   function, a stop condition, history per step, a proportions chart.

## Batch K: scikit-network gaps (approved 2026-12-28; no GNN)

- K: scikit-network gaps: Paris hierarchy and dendrogram scores (Dasgupta, tree-sampling divergence,
  balanced cuts), classification from seeds (diffusion, per-class PageRank, propagation, kNN, F1 and
  confusion), matrix embeddings (spectral vectors, SVD/GSVD of two-mode networks, random projection),
  Weisfeiler-Lehman colouring, k-centres, free value diffusion. The user decided against a GNN classifier.
  K1 hierarchy, K2 classification from seeds, K3 embeddings + K4 small items run as parallel worktrees.

## Closed (2026-12-28)

H, I, J committed in a64287f; K (scikit-network) in dc68b18. A GNN classifier was decided against.
