# Plan (parked): GUESS expressions to Cypher

Written 2026-12-28 after batch Z (Neo4j read/write, docs/NETS7052_PLAN.md). Not scheduled: the user
will come back to it.

## Idea
GUESS's compiler already parses console code into a tree (it tells queries from edits for hover
previews: `compiler.edits_graph`). A translator over that tree could turn the parts of GUESS that mean
the same thing in Neo4j into Cypher, for three uses:

1. **Filtered loading:** `makeFromCypher(where=degree > 10 & kind == "Person")` runs the filter in
   Neo4j and loads only what matches.
2. **Show the Cypher:** `cypher(dept == "sales")` prints the equivalent query (teaching, export).
3. **Edits back to Neo4j:** the session's edit history (added/removed nodes and edges, set fields) as a
   Cypher script; batch Z's `writeToNeo4j` covers fields only.

## What translates

**Directly (plain Cypher)**

| GUESS | Cypher |
|---|---|
| `dept == "sales"` | `MATCH (n) WHERE n.dept = "sales" RETURN n` |
| `(dept == "a") & (age > 30)`, `\|`, `~` | `WHERE n.dept = "a" AND n.age > 30`, `OR`, `NOT` |
| `a -> b`, `a <-> b` | `MATCH (a)-[r]->(b)`, `MATCH (a)-[r]-(b)` |
| `findPattern("(a)-->(b)-->(c)")` | nearly verbatim (patterns.py uses Cypher's ASCII art) |
| `n.neighbors(hops=2)` | `MATCH (n)-[*1..2]-(m) RETURN DISTINCT m` |
| `shortestPath(a, b)` | `MATCH p = shortestPath((a)-[*]-(b))` |
| `addNode`, `a +> b`, `(a +> b).set(w=2)` | `CREATE` / `MERGE (a)-[:R {w: 2}]->(b)` |
| `remove(sel)`, `a /> b` | `DETACH DELETE n`, `DELETE r` |
| `g.nodes.score = ...`, `.set(...)` | `SET n.score = ...` |

**With care (aggregations and local measures)**
- degree as `COUNT { (n)--() }`: check how Cypher counts a self-loop (GUESS counts 2).
- `len(...)`, group counts, `mixingMatrix`: `MATCH (a)--(b) RETURN a.dept, b.dept, count(*)`.
- common neighbours, Jaccard, Adamic-Adar: aggregations over shared neighbours.
- triangles around a node.
- Semantics to match: directed vs undirected matching, parallel edges, null handling, types, and node
  identity (GUESS names vs Neo4j element ids / a key property).

**GDS procedures, not plain Cypher (optional, needs the GDS plugin)**
pagerank (`gds.pageRank`), betweenness, louvainClusters (`gds.louvain`), components (`gds.wcc`), embed
(`gds.node2vec`, `gds.fastRP`), similarTo (`gds.nodeSimilarity`), cores, triangle counts. Defaults
(damping, normalisation) differ from GUESS's; the plain `neo4j:5` image has no GDS.

**Not translatable (GUESS-side)**
layouts, styling, charts, undo/history, statistical models (ERGM, SAOM, SBM, regressions),
simulations, most newer measures.

## Step 0: prototype nodes and edges (decided 2026-12-29)
The user agreed to build this first: live, describable query objects that the pattern syntax, the
encircle fix and the translator all rest on.

- `Node(dept='dept4', name='bob')` and `Edge(freq > 100)`: calling the class gives a prototype.
  (`Node.newfield` for making a field is unaffected.)
- Conditions: a value means equals (`dept='dept4'`); a list means any of (`dept=['dept3', 'dept4']`);
  a comparison expression (`Edge(freq > 100)`); or a test (`Edge(freq=lambda f: f > 100)`). No
  comparison strings such as `freq=">100"`: that is the quoted mini-language the formulas got rid of.
- Live: a prototype re-evaluates each time it's used. Comparisons such as `freq > 100` are evaluated
  at once today, so they must also remember how they were built (the same need as `encircle`, below).
- It acts as a set wherever a set is accepted (`>> color`, `&`, `|`, `>> table`, `.set(...)`).
- It describes itself: printed and saved in history as it was written, and translatable to Cypher
  (`(n {dept: 'dept4', name: 'bob'})`).
- Paths with the edge-filter syntax (`a -(freq > 100)- b`, built 2026-12-29):
  `Node(dept='dept4') - Edge(freq > 100) - Node(name='bob')`; later multi-hop and variable-length paths.
- Pattern commands take prototypes instead of strings: `countPattern(Node() - Node() - Node())` for
  `countPattern("(a)-(b)-(c)")`, and `match(...)` likewise; the string forms stay as aliases.
- `encircle(Node(dept='dept3'))` is live without the string `encircle("dept == 'dept3'")`.

## Steps when picked up (after step 0)
1. Check the compiler tree exposes field comparisons, set operators, edge operators and `.set()`.
2. `cypher(expr)` for the direct table; refuse anything else with a clear message.
3. `makeFromCypher(where=...)`, using the translator.
4. Edit history to a Cypher script.
5. Tests: translations checked as text, and run against Neo4j 5 in Docker (the batch Z smoke setup),
   comparing results with GUESS's own on the same graph.
