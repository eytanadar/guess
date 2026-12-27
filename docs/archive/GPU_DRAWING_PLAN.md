# Drawing more on the GPU: plan

Large graphs pan and zoom smoothly only while every node and edge is "plain". The moment a
graph uses arrowheads, curved edges, polygon shapes, pies or many labels, those elements fall
back to Pixi `Graphics`, which tessellates each one on the CPU every redraw, and frame times
climb. This plan moves those elements onto the GPU path that already exists for plain ones.

**Status (2026-12-22): all steps built; step 5 (SDF labels) as a hybrid (see the end).** See "What was
built" at the end. Companion plans: [GPU_LAYOUT_PLAN.md](../GPU_LAYOUT_PLAN.md) (layouts on the GPU)
and [WEBGPU_PLAN.md](../WEBGPU_PLAN.md) (WebGPU instead of WebGL).

## What's there now

- The display is PixiJS 8 on WebGL (`web/src/renderer.ts`, ~5,000 lines).
- `web/src/fastdraw.ts` (188 lines) draws with two instanced meshes and GLSL shaders: one quad
  per node, one per edge, shaped in the fragment shader by signed distance. A redraw is a
  buffer upload; 100k nodes is cheap.
  - Nodes: box, ellipse and rounded box (`fastShape`), with fill, border and border width.
  - Edges: straight, any width, tapered when directed, parallel edges offset into lanes.
- Everything else is drawn with Pixi `Graphics`, element by element (`renderer.ts`):
  - Node styles 11–14 and 103–164 (triangle, diamond, hexagon, octagon, `polygon(k)`).
  - Pie nodes, matrix (NodeTrix) nodes, glyph nodes.
  - Edges with a line style (dashed, dotted, flow), arrowheads, the "fade" directed style,
    curved edges (`curveOffset`, `chooseCurveSides`), bends from `routeEdges`, edge marks.
  - Image nodes are Sprites (already GPU textures; fine as they are).
- Labels are `BitmapText` objects, one per label plus one per halo, pooled
  (`labelPool`, `haloPool`) and placed by `labelplace.ts` on the CPU.
- `this.fast` is true only under WebGL (`RendererType.WEBGL`), because the shaders are GLSL.
  Without it everything takes the `Graphics` path, which must keep working.
- Exports (`exportSVG`, the PDF via `svgpdf.ts`, TikZ, HTML) are built from the data, not
  from the GPU, so none of this work touches them.

## Step 0: measure first

There is no performance harness today. Before any shader work:

- A benchmark page (or Playwright spec under `web/e2e/perf.spec.ts`, skipped by default)
  that builds synthetic graphs of 10k, 50k and 100k nodes and, for each style family (plain,
  arrows, curves, polygons, pies, labels on), records:
  - time of a full redraw (scene change),
  - frame time while panning and zooming (Pixi ticker, `performance.now()`),
  - time spent in tessellation vs. upload vs. GPU (Chrome's performance trace).
- Run it on the user's Mac and on a modest laptop GPU. The results rank the steps below;
  skip any step whose style turns out cheap enough.

Estimate: 1–2 days.

## The steps, cheapest first

Each step adds a shape or style to the GPU path and leaves the `Graphics` path in place as the
fallback (non-WebGL, and anything the shader can't do). Each comes with a screenshot test that
draws the same small graph both ways and compares them (`fast` forced off vs. on).

1. **Polygon nodes.** Add regular polygons (3–64 sides) to the node shader as a signed
   distance with a side-count attribute; `fastShape` returns a kind for them instead of -1.
   Small: one shader function, one attribute. ~1 day.
2. **Directed "fade" and line styles.** The edge quad already knows how far along the edge a
   fragment is (`aPosition.x`), so a fading alpha is one line, and dashes and dots need only the
   edge's length (a new attribute) and a dash pattern per edge. Flow (moving dashes) adds a time
   uniform. ~1–2 days.
3. **Arrowheads.** A third instanced layer: one small quad per arrowhead at the target end,
   placed on the CPU from the target node's border (the code that finds it exists for the
   `Graphics` arrow), shaped as a triangle in the fragment shader. The edge quad is shortened by
   the arrow length as now. ~2 days.
4. **Curved edges and bends.** Draw each curve as an instanced strip of N segments (say 16),
   with the vertex shader computing points on the quadratic curve from its two ends and control
   point; bends from `routeEdges` become polylines of instanced segments. Curve sides and
   offsets stay computed on the CPU (cheap). Arrowheads on curves use the curve's end tangent.
   ~3–4 days, mostly matching today's curves exactly.
5. **Labels.** Likely the biggest win on dense graphs, and the biggest job.
   - Replace per-label `BitmapText` objects with one glyph mesh: every visible character is one
     instanced quad sampling a signed-distance-field (SDF) font atlas.
   - SDF text stays sharp at every zoom (today labels are rendered at 4x and scaled), and the
     halo becomes a second threshold in the same shader, so the separate halo objects go.
   - Label placement (`labelplace.ts`) stays on the CPU; only drawing changes.
   - Needs an SDF atlas of the label font, generated at build time (e.g. msdf-bmfont, MIT), and
     care with non-Latin text and emoji labels (fall back to `BitmapText` for glyphs not in the
     atlas).
   ~1–2 weeks.
6. **Pies.** Slices per node vary, so pack each pie's slice fractions and colors into a data
   texture indexed by instance and let the fragment shader pick the slice by angle. Only worth
   doing if the benchmark shows pie-heavy graphs are common and slow. ~3 days.

Matrix and glyph nodes, edge marks and badges stay on `Graphics`: they are few per graph.

## Risks and decisions

- **Exact look.** Today's `Graphics` shapes are the reference; the screenshot comparisons in
  each step keep differences to antialiasing.
- **Picking** (hover, click) uses positions on the CPU, not the GPU, so it is unaffected.
- **Two paths to maintain.** The `Graphics` path stays for non-WebGL and for the rare styles;
  every visual change must be made in both. Keeping the shapes' geometry in shared helpers
  (as `edgePoints` is now) limits that.
- **WebGPU.** These shaders are GLSL; if GUESS later moves to WebGPU each needs a WGSL twin
  (see [WEBGPU_PLAN.md](../WEBGPU_PLAN.md)).

## Order and size

Step 0, then 1–3 together (about a week), then 4, then 5. In total, roughly 4–6 weeks
of work for everything, with the first visible gains after the first week. Steps 5 and 6
are optional, depending on what the benchmark shows.

## What was built (2026-12-21)

Step 0 showed the plan's premise was only half right. The slow part was not the shader-less
styles as such but Pixi's general-purpose triangulation (earcut) of long polygons: a tapered
or curved edge became a polygon of up to 1,600 points, triangulated again on every redraw.
Even a "plain" graph paid for it, because reciprocal pairs (a→b and b→a) are curved apart and
so left the GPU path: 970 such edges in a 10k-node R-MAT graph cost ~360 ms a redraw.

So instead of one shader per style, steps 1–4 became one general layer:

- **`Tris`** (`web/src/fastdraw.ts`): instanced triangles, built in drawing order from the same
  shape lists (`Prim`s from `edgestyles.ts`) that the Graphics path draws, so both paths share
  all geometry. Polylines are mitred strips (round caps where Graphics has them), polygons fans
  from their first point (every polygon made here is star-shaped from it), and the taper
  outline a strip (`strip: true` on its `Prim`). Antialiasing is the canvas's multisampling,
  as for Graphics. Covers arrowheads (all kinds), curves, arcs, bends, self-loops, wave,
  double, fuzzy, edge marks, and polygon and pie nodes (`trisNode`, `trisMark`).
- **Dashes, dots and flow** (`DashLines` in the same file): one quad per segment, the dash
  pattern cut in the fragment shader, so a long dashed edge costs no more than a short one;
  flow moves by a time uniform instead of being rebuilt 30 times a second.
- **Fade and gradient** on straight edges: the existing edge shader got a second color.
- Taper outlines resample to at most 32 points (they are linear in width, so more added
  nothing; this also makes SVG exports smaller).
- Still on Graphics: matrix (NodeTrix) nodes, image nodes (Sprites), "p" glyph marks (blobs),
  hull glyphs, multi-edge ticks and badges; and everything when WebGL is off (`fast` false).

Checks: `web/e2e/gpudraw.spec.ts` draws a scene with every edge style, arrowhead, polygon node
and pie both ways and compares pixels (about 0.4% differ, all antialiasing);
`web/e2e/perf.spec.ts` is the benchmark (`PERF=1`).

Second round, after profiling at 50k nodes:

- **Curves** (step 4 proper): `curveLayer` draws each curved edge (curvedEdges arcs, arc
  field arcs, parallel-edge fans) as a 24-segment strip placed by the vertex shader from a
  rational quadratic Bezier: two ends, a control point and a weight, which is exact for
  circular arcs (`arcControl`) and parabolas. No points are sampled on the CPU. Solid,
  tapered, fading and graded curves; ones with arrowheads or line styles stay on `Tris`.
- **Pies** (step 6): `pieLayer`, one quad per pie, up to 8 slices end to end (ends and colors
  packed in the instance), slice borders antialiased in the shader; others stay on `Tris`.
- **Labels**: the real costs were not drawing. (1) The selection overlay, redrawn as the view
  moves, made Pixi re-pack every label each pan frame; `labels` and `halos` are now render
  groups of their own. (2) The text measuring cache was cleared at 20k entries, so a graph
  with more labels re-measured all of them on every redraw; the limit is now 250k.
- Round caps from a table, and a short path for two-point lines (most edges).

Median full redraw (and pan frame), R-MAT graphs with 3 edges per node, random layout, on the
development Mac:

| style    | 10k before        | 10k after       | 50k after        |
|----------|-------------------|-----------------|------------------|
| plain    | 416 ms (11 ms)    | 31 ms (10 ms)   | 89 ms (52 ms)    |
| arrows   | 151 ms (5 ms)     | 38 ms (6 ms)    | 135 ms (22 ms)   |
| fade     | 866 ms (5 ms)     | 27 ms (11 ms)   | 97 ms (50 ms)    |
| dashed   | > 30 s to turn on | 40 ms (11 ms)   | 135 ms (58 ms)   |
| curves   | > 30 s to turn on | 40 ms (10 ms)   | 178 ms (53 ms)   |
| polygons | 441 ms (11 ms)    | 32 ms (11 ms)   | 119 ms (53 ms)   |
| pies     | 524 ms (12 ms)    | 23 ms (10 ms)   | 96 ms (49 ms)    |
| labels   | 478 ms (29 ms)    | 30 ms (10 ms)   | 121 ms (51 ms)   |

What's left:

- **SDF labels (step 5)**: built as a hybrid (`web/src/sdffont.ts`, `sharpLabels()` in
  renderer.ts). Bitmap labels as before; zoomed in past 1.3x of the font's size, the on-screen
  labels switch to an SDF copy of the same font (made on the fly, no build-time atlas) and stay
  sharp. Off-screen labels aren't drawn while zoomed in, so panning stays fast.
- **The 50k pan floor** (~50 ms) is the GPU filling 150k long edges of a random layout
  (tapered directed edges are fat at the source); real layouts have far shorter edges.
- "Turn on" times at 50k (1–2 s for dashes, pies, labels) are the Python side and the
  transfer, not drawing.
