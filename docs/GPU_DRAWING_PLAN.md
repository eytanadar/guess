# Drawing more on the GPU: plan

Large graphs pan and zoom smoothly only while every node and edge is "plain". The moment a
graph uses arrowheads, curved edges, polygon shapes, pies or many labels, those elements fall
back to Pixi `Graphics`, which tessellates each one on the CPU every redraw, and frame times
climb. This plan moves those elements onto the GPU path that already exists for plain ones.

Not started. Companion plans: [GPU_LAYOUT_PLAN.md](GPU_LAYOUT_PLAN.md) (layouts on the GPU)
and [WEBGPU_PLAN.md](WEBGPU_PLAN.md) (WebGPU instead of WebGL).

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
  (see [WEBGPU_PLAN.md](WEBGPU_PLAN.md)).

## Order and size

Step 0, then 1–3 together (about a week), then 4, then 5. In total, roughly 4–6 weeks
of work for everything, with the first visible gains after the first week. Steps 5 and 6
are optional, depending on what the benchmark shows.
