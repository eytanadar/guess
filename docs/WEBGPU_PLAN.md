# WebGPU instead of WebGL: plan

WebGPU is the newer browser GPU interface: lower overhead per draw and, above all, compute
shaders (general GPU programs), which WebGL lacks. This plan covers what moving GUESS's display
to WebGPU would involve, and when it is worth it.

Not started. Short answer: switching the display alone gains little, because GUESS already
draws its bulk in a few instanced WebGL draws. WebGPU pays off as the home of GPU compute: force
layouts ([GPU_LAYOUT_PLAN.md](GPU_LAYOUT_PLAN.md), option B), and later things like edge
bundling or label collision. Do it together with that work, not before.

## What's there now

- PixiJS 8 (`pixi.js` 8.22) supports both WebGL and WebGPU. GUESS lets Pixi choose, and Pixi 8
  picks WebGL unless asked for WebGPU (`app.init` in `renderer.ts` sets no `preference`).
- GUESS's own shaders (`web/src/fastdraw.ts`) are GLSL only, and `this.fast` is on only under
  WebGL. Under WebGPU today every node and edge would take the slow `Graphics` path: forcing
  WebGPU now would make big graphs **slower**.
- Everything else (Sprites for images, `BitmapText` labels, `Graphics`) is Pixi's own and
  already works under both.
- The Pyodide worker has no GPU context; layouts run on the CPU (or `fa2.ts` in JS).
- The desktop app is Electron, i.e. Chromium: WebGPU is available there.

## Browser support

WebGPU is on by default in Chrome and Edge (since 2023), in Safari from version 26, and in
Firefox on Windows, with other platforms following. It is not yet everywhere (older Safari,
Linux Firefox, some GPUs on the blocklist). Check the current status before starting, because it
changes quickly. WebGL2 remains the fallback in every case.

## What the switch involves

1. **WGSL twins of the shaders.** Pixi 8 shaders take both a `GlProgram` (GLSL) and a
   `GpuProgram` (WGSL), so each fastdraw shader gets a WGSL version alongside the GLSL one,
   and `this.fast` becomes true under either renderer. Today that's two programs (nodes, edges);
   every step of [GPU_DRAWING_PLAN.md](archive/GPU_DRAWING_PLAN.md) adds more. ~2–3 days now, more
   later.
2. **Renderer choice.** `app.init({ preference: "webgpu" })` with automatic fallback to WebGL,
   plus a setting (and `?renderer=webgl`) to force one for troubleshooting. ~1 day.
3. **Readbacks.** Anything that reads pixels back (raster export in `rasterexport.ts`,
   thumbnails, tests that sample the canvas) must use Pixi's extract API, which is asynchronous
   under WebGPU; check each caller. ~1–2 days.
4. **Testing.** Playwright's headless Chromium needs `--enable-unsafe-webgpu` and a software
   adapter, or a real GPU; run the canvas specs under both renderers. Screenshot comparisons
   between the two renderers catch differences. ~2 days.
5. **GPU compute for layouts** (the reason to do this): a WebGPU compute engine for
   ForceAtlas2 on the main thread, per [GPU_LAYOUT_PLAN.md](GPU_LAYOUT_PLAN.md) option B
   (positions handed back to the worker through a `SharedArrayBuffer`). Compute shaders make the
   Barnes–Hut tree and the reductions far more natural than WebGL2's texture tricks. ~2–3 weeks,
   on top of the layout plan's groundwork.

## Risks and decisions

- **Two shader languages** to keep in step, for as long as WebGL is the fallback (years).
- **Drivers.** WebGPU implementations are younger; expect device-loss handling (recreate
  resources) and the odd platform bug.
- **No gain for small graphs.** Below a few thousand elements, either renderer is idle most of
  the frame.

## Recommendation

1. Don't switch the display on its own.
2. If the GPU layout work (option A, WebGL2) reaches its limits, then do steps 1–4 here and
   build the layout engine on WebGPU compute (step 5).
3. If we never need WebGPU compute, revisit only when WebGL is deprecated somewhere that
   matters.

Size: steps 1–4 are about 1.5 weeks; step 5 is a few weeks more.
