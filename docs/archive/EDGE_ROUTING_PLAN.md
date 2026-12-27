# Edge routing for any layout: plan

Today edges are routed around nodes only by the layouts that place the nodes (`dotLayout`,
`elkLayout`, `sugiyamaLayout(bends=True)`). After any other layout, or after dragging nodes by
hand, edges are straight lines that cut through nodes. This plan adds routing that keeps the
nodes where they are and reroutes only the edges, two ways:

- **around the nodes**: smooth curves that bend around nodes in their way;
- **orthogonal**: horizontal and vertical segments with right-angle turns, as in circuit and
  architecture diagrams.

Built 2026-12-19 (see Status at the end). Decided: a command and a pipe; live rerouting on by
default for small graphs; hulls are not obstacles for now; GUESS keeps placing edge labels.

## The engine: Graphviz, already in the page

Graphviz can take fixed node positions and only route the edges: `neato -n2` with
`splines=true` (curves around the nodes), `splines=ortho` (orthogonal) or `splines=polyline`
(straight pieces around the nodes). GUESS already has what this needs (`py/guess/gv.py`):

- the WebAssembly Graphviz that `dotLayout` uses, in the page and in Node for tests;
- `build_dot(..., with_pos=True)`, which writes the current positions, and the `nop` argument
  that `neato -n` needs;
- `routes(result)`, which turns Graphviz's edge splines into GUESS bend points, and
  `graph.set_bends`, which every view and export already draws (screen, SVG, PDF, TikZ, HTML).

So the first version is a short command over existing code, not a new algorithm. Graphviz is
under the Eclipse Public License, as now. Other routers were considered and left out:
libavoid (the usual orthogonal router) is LGPL, and elkjs has no router for fixed positions.

## The command

```python
routeEdges()                         # curves around the nodes, for the whole graph
routeEdges("ortho")                  # right angles
routeEdges("polyline")               # straight pieces around the nodes
routeEdges(padding=8)                # keep this far from nodes (graph units)
routeEdges(edges=(dept == 'dept1'))  # only these edges (the rest stay as they are)
straightenEdges()                    # undo: straight again (exists)
g.edges >> route                     # the same as a pipe
g.edges >> route("ortho", padding=8)
(dept == 'dept1') >> route           # a query of nodes: the edges among them
```

The pipe sends edges (or a query or set of nodes: the edges among them) to `routeEdges(edges=...)`.
It replaces today's `g.edges >> collapse` hint, which points at `bundleEdges`, with one that names
both.

- Node sizes and shapes go to Graphviz (width, height, and box or ellipse), so edges avoid the
  drawn shapes, not just the centres. `padding` becomes Graphviz's `esep`.
- With `edges=`, every node is still an obstacle; only the chosen edges are rewritten.
- One undo step. Saved with the session (bends already are).
- It prints how many edges were routed and how long it took. Above about 3,000 edges, or 500
  for `ortho`, it says it may be slow and asks for `edges=` or `force=true`.

## What happens after routing

- **A layout** clears the routes, as it does now for bundles (`clear_bends`).
- **Dragging a node** leaves routes stale. `routeEdges(live=true)` reroutes the moved node's
  edges when the drag ends (one Graphviz call, debounced), and keeps doing so until
  `routeEdges(live=false)` or a layout. On by default when the graph has under 300 edges
(the reroute is quick there); larger graphs need `live=true`.
- **Bundled edges** (`bundleEdges`) and routed edges use the same bend points: the last command wins.
- **Parallel edges**: Graphviz separates them itself; `multiEdges` styles that bend points
  (lanes, fans) don't apply to routed edges, as for bundled ones now.
- **Self-loops** keep the display's loop.
- **Collapsed groups and NodeTrix**: groups are ordinary nodes to the router; matrix ports
  (edges leaving a member's row) are left alone.

## Orthogonal specifics

- Graphviz's `ortho` ignores edge ports and puts parallel edges in one channel; edge labels
  sit at segment midpoints (`edgePoints` already gives the drawn path, so labels follow).
- Corners: the route keeps its corner points instead of sampling a curve (`routes()` samples
  Béziers; ortho segments are straight, so it reads the polyline). An option for rounded
  corners (`corners=4`, a radius) is drawn by the display, the SVG and TikZ (`rounded corners`).
- Arrowheads: drawn on the last segment, as for any bent edge.

## Where it touches

- `py/guess/gv.py`: `routeEdges` (build with positions, run `neato` with `nop=2` and the
  splines attribute, `routes()` with a polyline option for ortho), live rerouting hook.
- `py/guess/layouts.py` / session: clear `live` on layouts; the drag-end hook (the page already
  reports a finished drag as one cell).
- `web/src/renderer.ts`, `py/guess/tikz.py`, `htmlexport.py`: rounded corners for orthogonal routes.
- *Layout → Edges* menu: *Route around nodes*, *Route at right angles*, *Straight again*.
- Docs: a manual section beside bundling, a help example, the API reference.

## Tests

- Python (Graphviz through Node, as the dot tests do): after `routeEdges()` on a graph with a
  node sitting on another edge's straight line, that edge has bends and no sampled point lies
  inside the node's box; `ortho` routes have only horizontal and vertical segments; `edges=`
  leaves others untouched; undo; saved sessions keep routes; a layout clears them.
- Browser: routed edges draw along their bends; live rerouting after a drag; SVG/TikZ output.

## Decided

1. `routeEdges` is a command and a pipe target (`g.edges >> route`).
2. Live rerouting after a drag is on by default under 300 edges.
3. Hulls are not obstacles, for now.
4. GUESS keeps placing edge labels itself (no Graphviz `xlabel`).

## Status (built 2026-12-19)

Built: `routeEdges(method, padding=4, edges=, live=, force=)` and `route` as a pipe target;
live rerouting after nodes move (in `Session.flush`, under 300 edges by default); layouts,
`bundleEdges` and `straightenEdges` stop it; *Layout → Edges* menu items; docs and tests.

Found while building:
- Graphviz silently draws every edge straight when two obstacles overlap or come closer than
  the padding. `routeEdges` checks first: overlapping nodes give an error naming them (and
  `prismLayout()`); close nodes shrink the padding (said in the message); if curves still come
  back all straight, it retries with a quarter of the padding, then none.
- Obstacles are boxes (Graphviz's ellipses made curved routing about 70 times slower: 11.6 s vs
  0.17 s for 400 nodes); circles and polygons get the square inside them, so nodes that
  `prismLayout` separated never have overlapping obstacles. Edges can graze a round node's rim.
- Graphviz moves its output to the origin; routes are shifted back by the nodes' shift.
- Timings (sample graph, 402 nodes, 725 edges, in Node): curved ~4 s, ortho ~0.7 s. Limits:
  1,000 edges (3,000 for ortho) without `force=true`.

Changed: the pipe is `g.edges >> routeEdges("ortho")`, not `>> route`: a `route` command
broke seven explainers (and would break user scripts) that use `route` as a variable.

Not built: rounded corners for ortho; routing settings aren't saved in session files (bends
are); the live reroute runs in Python on each change of position, not debounced.
