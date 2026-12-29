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

## Lessons from GQL (decided 2026-12-29)
GQL (ISO/IEC 39075, 2024) is the standard graph query language that grew out of Cypher; Neo4j 5's
Cypher has adopted much of it (quantified paths, label expressions, inline WHERE, shortest-path
selectors). Written from memory of the standard: check details when building. Decisions:

1. **GQL's meaning is the model; Cypher is one output.** GUESS graphs mix directed and undirected
   edges, as GQL's do (`->`, `<-`, `~` undirected, and any direction) and Neo4j's don't (relationships
   are directed; `-[]-` matches either way). The translator follows GQL and writes Cypher as a dialect,
   saying what Cypher can't express (an undirected edge becomes "either direction"). Possibly also a
   `gql(expr)` output.
2. **Conditions inside pattern elements.** GQL's `(n:Person WHERE n.born > 1970)` is
   `Node(born > 1970, kind="Person")`: step 0's design matches the standard.
3. **Repetition on an edge or a group.** GQL's `-[:KNOWS]->{1,3}` and `((a)-[:KNOWS]->(b)){1,3}`:
   `Edge(type="KNOWS", hops=(1, 3))` for a repeated step (`hops=2` for exactly two), and
   `(Node() -Edge(type="KNOWS")-> Node()).repeat(1, 3)` for a repeated sub-pattern. Translates to
   Cypher's quantified paths or `*1..3`.
4. **Say which paths count.** `match`/`countPattern` today treat different names as different nodes
   (about GQL's ACYCLIC/SIMPLE); Cypher forbids only a repeated relationship (TRAIL). Add
   `mode="simple"` (the default, as now), `"trail"`, `"walk"`, document it, and translate it (Cypher
   gets TRAIL by default, so "simple" needs extra conditions). Shortest-path selectors (`ANY SHORTEST`,
   `ALL SHORTEST`, `SHORTEST k`) map onto `shortestPath(a, b, k=..., all=...)`.
5. **Labels as a set.** `makeFromCypher` stores labels as one string ("Person:Actor"). Store them as a
   set (or match on membership) so `Node(kind="Person")` matches a node that is also an Actor; label
   expressions (`:Person|Actor`, `:Person&Actor`, `:!Person`) are then `kind=["Person", "Actor"]` and
   `&`, `|`, `~` on prototypes. Check how a set-valued field shows in tables, colours and exports.

Not needed in GUESS: `NEXT`, `LET`, `FILTER`, `FOR` (Python does this), `USE` (tabs: `use("name")`),
graph types (fields are typed already).

## Steps when picked up (after step 0)
1. Check the compiler tree exposes field comparisons, set operators, edge operators and `.set()`.
2. `cypher(expr)` for the direct table; refuse anything else with a clear message.
3. `makeFromCypher(where=...)`, using the translator.
4. Edit history to a Cypher script.
5. Tests: translations checked as text, and run against Neo4j 5 in Docker (the batch Z smoke setup),
   comparing results with GUESS's own on the same graph.

## Examples: Cypher and GUESS side by side (once the plan is built)

A Neo4j graph loaded with `makeFromCypher` keeps each node's labels in `kind` and each relationship's
type in `type` (batch Z), so `:Person` becomes `kind="Person"` and `[:ACTED_IN]` becomes
`type="ACTED_IN"`. The examples use a movie graph (people who act in and direct movies). **Today** marks
GUESS that works now; the rest needs step 0 (prototypes). `cypher(expr)` would print the left column
from the right.

One design point the examples settle: patterns need names, as Cypher's `(p)` does. A prototype takes
an optional name first, `Node("p", kind="Person")`; the same name twice is the same node (as in
`match("(a)-(b)-(c)-(a)")` today), and the results carry the names (`m.p`).

**Finding nodes and edges**

| Cypher | GUESS |
|---|---|
| `MATCH (p:Person {name: "Tom Hanks"}) RETURN p` | `Node(kind="Person", name="Tom Hanks")` |
| `MATCH (p:Person) WHERE p.born > 1970 RETURN p.name, p.born` | `Node(born > 1970, kind="Person") >> table[name, born]` |
| `MATCH (m:Movie) WHERE m.genre IN ["Drama", "War"] RETURN m` | `Node(kind="Movie", genre=["Drama", "War"])` |
| `MATCH (p:Person) WHERE p.name STARTS WITH "Tom" RETURN p` | `Node(kind="Person", name=lambda s: s.startswith("Tom"))` |
| `MATCH (p) WHERE p.born IS NULL RETURN p` | `Node(born=None)` (today: `born == None`) |
| `MATCH ()-[r:ACTED_IN]->() WHERE r.year > 2000 RETURN r` | `Edge(year > 2000, type="ACTED_IN")` |

**Relationships between them**

| Cypher | GUESS |
|---|---|
| `MATCH (a {name: "Tom Hanks"})-[r]-(b {name: "Meg Ryan"}) RETURN r` | today: `tom - meg` (with `tom`, `meg` the nodes) |
| `MATCH (a)-[r:ACTED_IN]->(m) WHERE a.name = "Tom Hanks" RETURN m` | today: `tom -(type == "ACTED_IN")-> g.nodes`; then `Node(name="Tom Hanks") -Edge(type="ACTED_IN")-> Node(kind="Movie")` |
| `MATCH (p:Person)-[:DIRECTED]->(m:Movie)<-[:ACTED_IN]-(p) RETURN p, m` (directed and acted) | `match(Node("p", kind="Person") -Edge(type="DIRECTED")-> Node("m", kind="Movie") <-Edge(type="ACTED_IN")- Node("p"))` |
| `MATCH (a:Person)-[:ACTED_IN]->(m)<-[:ACTED_IN]-(b:Person) RETURN a, b` (co-stars) | `match(Node("a", kind="Person") -Edge(type="ACTED_IN")-> Node("m") <-Edge(type="ACTED_IN")- Node("b", kind="Person"))`, or the co-star network: `project(kind, "Person")` |
| `MATCH (p:Person) WHERE NOT (p)-[:ACTED_IN]->() RETURN p` | `match(Node("p", kind="Person"), without=Node("p") -Edge(type="ACTED_IN")-> Node())` |
| `MATCH (a)--(b)--(c)--(a) RETURN count(*)` (triangles) | `countPattern(Node("a") - Node("b") - Node("c") - Node("a"))` (today: `countPattern("(a)-(b)-(c)-(a)")`) |

**Neighbourhoods and paths**

| Cypher | GUESS |
|---|---|
| `MATCH (p {name: "Tom Hanks"})-[*1..2]-(x) RETURN DISTINCT x` | today: `tom.neighbors(hops=2)` |
| `MATCH (p {name: "Tom Hanks"})-[:ACTED_IN*1..4]-(x) RETURN DISTINCT x` | today: `tom.neighbors(hops=4, via=type == "ACTED_IN")` |
| `MATCH p = shortestPath((a {name: "Tom Hanks"})-[*]-(b {name: "Kevin Bacon"})) RETURN length(p)` | today: `shortestPath(tom, kevin).hops` |
| `MATCH p = (a)-[:KNOWS*2]->(c) WHERE a.name = "Ann" RETURN c` (friends of friends) | `Node(name="Ann") -Edge(type="KNOWS")-> Node() -Edge(type="KNOWS")-> Node("c")`; later a repeat form such as `-Edge(type="KNOWS", hops=2)->` |

**Counting and grouping**

| Cypher | GUESS |
|---|---|
| `MATCH (m:Movie)<-[:ACTED_IN]-(p) RETURN m.title, count(p) AS cast ORDER BY cast DESC LIMIT 5` | `countPattern(Node("m", kind="Movie") <-Edge(type="ACTED_IN")- Node(), at="m", name="cast")`, then `highest(cast, 5) >> table[title, cast]` |
| `MATCH (p:Person) RETURN p.born / 10 * 10 AS decade, count(*)` | today: make a `decade` field, then `groupBy(people, decade)`; with prototypes `groupBy(Node(kind="Person"), decade)` (`groupBy` takes a field, not a function) |
| `MATCH (a)--(b) RETURN a.dept, b.dept, count(*)` | today: `mixingMatrix(dept)` |
| `MATCH (n) RETURN n.name, COUNT { (n)--() } AS degree ORDER BY degree DESC LIMIT 10` | today: `highest(degree, 10) >> table[name, degree]` (a self-loop counts 2 in GUESS) |

**Changing the graph**

| Cypher | GUESS |
|---|---|
| `CREATE (p:Person {name: "Ann", born: 1990})` | today: `addNode("Ann").set(kind="Person", born=1990)` |
| `MATCH (a {name: "Ann"}), (b {name: "Bob"}) MERGE (a)-[:KNOWS {since: 2020}]->(b)` | today: `(ann +> bob).set(type="KNOWS", since=2020)` (MERGE also checks it isn't there: `ann -(type == "KNOWS")-> bob` first) |
| `MATCH (p:Person) WHERE p.born < 1950 SET p.senior = true` | `Node(born < 1950, kind="Person").set(senior=true)` |
| `MATCH ()-[r:ACTED_IN]->() WHERE r.year < 1980 DELETE r` | `remove(Edge(year < 1980, type="ACTED_IN"))` |
| `MATCH (p:Temp) DETACH DELETE p` | `remove(Node(kind="Temp"))` |

**Procedures (Neo4j's Graph Data Science plugin) and GUESS commands**

| Cypher | GUESS |
|---|---|
| `CALL gds.pageRank.stream("g") YIELD nodeId, score` | today: `pagerank` (or `wpagerank` with weights); defaults differ |
| `CALL gds.louvain.stream("g")` | today: `louvainClusters()` (unweighted unless `weight=`) |
| `CALL gds.wcc.stream("g")` | today: `weakComponentClusters()` |
| `CALL gds.nodeSimilarity.stream("g")` | today: `similarTo(...)`, `predictLinks(method="jaccard")` |

**GUESS only (no Cypher)**: layouts, colours and sizes (`Node(kind="Movie") >> color`), charts, undo,
statistical models (`ergm`, `saom`, `sbmClusters`), simulations. These run on whatever a prototype
selects, so a query written once serves both: `cypher(Node(born > 1970, kind="Person"))` shows the
Cypher, and the same prototype colours the nodes on screen.
