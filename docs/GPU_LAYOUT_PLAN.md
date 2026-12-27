# Force layouts on the GPU: plan

On graphs of tens of thousands of nodes, force-directed layouts are the slowest thing a user
waits for in the browser. Force layouts are a natural GPU job: every node's forces can be
computed in parallel. This plan adds a GPU engine for ForceAtlas2 (and then
Fruchterman–Reingold) above a size threshold, keeping today's engines as the fallback.

Not started. Companion plans: [GPU_DRAWING_PLAN.md](archive/GPU_DRAWING_PLAN.md) and
[WEBGPU_PLAN.md](WEBGPU_PLAN.md).

## What's there now

- Layouts run in Python, in the Pyodide worker (`py/guess/layouts.py` has 33 layout commands;
  more in `igr.py`, `gv.py`, `hierlayouts.py`, ...). Iterative layouts are Python generators
  that yield a position array every ~60 ms, so the display animates and Stop works between
  steps.
- `forceAtlas2Layout` on big graphs already hands the work to JavaScript: `web/src/fa2.ts`
  (Barnes–Hut, Gephi's forces) is exposed in the worker as `GuessFA2`, and `_fa2_js_gen`
  calls its `step(k)` synchronously from Python, a few iterations per call.
- The same commands run natively (tests, scripts) in plain Python with numpy; that path has
  no GPU and must keep working.
- GUESS cares that the same graph lays out the same way in the browser and natively
  (`scatter_position`). A GPU engine breaks that (different float order, approximations).

## The constraint that shapes the design

Python calls an engine synchronously. Reading results back from the GPU is asynchronous in
WebGPU (`mapAsync`), and Pyodide can only wait on a promise with JSPI, which isn't available in
every browser. Three ways around it:

| option | how | for | against |
|---|---|---|---|
| A. WebGL2 in the worker | an `OffscreenCanvas` WebGL2 context in the worker; forces computed in fragment shaders on float textures; `readPixels` is synchronous | fits `_fa2_js_gen` as is: `GuessGPUFA2.step(k)` | needs float render targets (`EXT_color_buffer_float`); no compute shaders, so tree building is awkward |
| B. On the main thread | Python asks the page to run the layout; the page runs it on the renderer's GPU device, draws every frame directly, and writes final positions into a `SharedArrayBuffer`; the worker waits with `Atomics.wait` | smooth animation with no per-frame Python round trip; works with WebGPU compute | a new protocol message and a second animation path; Stop and undo need care |
| C. JSPI | `await` the GPU from Python | simplest code | not in every browser yet: rejected for now |

The page is always cross-origin isolated (Vite headers, `coi-serviceworker.js` when hosted),
so `SharedArrayBuffer` and `Atomics` are available for B.

Recommendation: **prototype A first.** It slots into the existing engine hook, with no new
protocol and the same Stop/undo/animation behaviour. Move to B only if readback or the lack of
compute shaders limits it (B is also the natural home of a WebGPU engine).

## The algorithm

- **Attraction** (along edges): one pass over edges, scattered into nodes. On WebGL2 the scatter
  is done by drawing each edge as points into a float texture with additive blending.
- **Repulsion** (all pairs) is the expensive part:
  - up to ~20k nodes: exact all-pairs, tiled (each fragment sums over all nodes in blocks);
  - above that: an approximation. Options: a mipmapped density grid (splat node mass into a
    texture, sum coarse cells far away and exact neighbours near; the approach of cosmos.gl,
    MIT), or Barnes–Hut with the quadtree built on the CPU each step and uploaded (simpler,
    CPU-bound at ~100k).
- **Gravity, speed and swinging** (ForceAtlas2's adaptive speed) are per-node and global sums;
  the global sums need a reduction (mipmap of a texture, or a small readback).
- Options that must keep working: `gravitySources`, `strongGravity`, `linLog`, `dissuadeHubs`,
  `preventOverlap`, fixed (pinned) nodes, edge weights.

## Steps

1. **Measure.** Time today's `fa2.ts` engine in the worker at 10k, 50k, 100k and 250k nodes
   (iterations per second, time to a usable layout). Without this we don't know the threshold
   or the gain. ~1 day.
2. **Prototype A** for ForceAtlas2 with exact repulsion, as `GuessGPUFA2` beside `GuessFA2`,
   same constructor and `step(k)`. Compare quality (stress, edge-length spread,
   `layoutQuality` in `layoutquality.py`) against the JS engine on the same graphs, not exact
   positions. ~1 week.
3. **Approximate repulsion** for large graphs; pick the method by the measurements. ~1 week.
4. **Wire it in.** `forceAtlas2Layout` picks the GPU engine above a node count when a WebGL2
   float context is available (`gpu=False` forces the CPU engines, `gpu=True` asks for it), and
   says which engine ran. Fall back silently to `fa2.ts` otherwise. ~2 days.
5. **Fruchterman–Reingold** (`frLayout`) on the same engine: different force laws, same
   machinery. ~3 days.
6. Option B and WebGPU compute, only if A hits a wall (see [WEBGPU_PLAN.md](WEBGPU_PLAN.md)).

## Risks and decisions

- **Reproducibility.** GPU results differ from the native numpy engine and between GPUs.
  Decide: GPU only above a size where native runs are impractical anyway, and say so in the
  output ("ran on the GPU: positions differ slightly from a native run").
- **Testing.** Headless Chromium in Playwright needs a GPU or SwiftShader (software WebGL2:
  slow but correct). Unit tests compare quality metrics, not positions.
- **Precision.** Float32 on the GPU vs float64 now: fine for drawing, but very spread layouts
  may lose detail; keep coordinates centred.
- **Memory.** 250k nodes is a few MB of textures; edges as vertex buffers. Not a concern.

## Order and size

Steps 1–4 make ForceAtlas2 fast on big graphs: about 2.5–3 weeks. Step 5 adds about half a
week. The gain to expect, to be confirmed by step 1: roughly 10–100x faster iterations on
50k+ nodes; little or none below ~5k nodes, where today's engine is already quick.
