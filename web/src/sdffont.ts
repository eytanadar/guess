// Label glyphs as signed distance fields, so text stays sharp at any zoom. Pixi draws SDF
// bitmap fonts with its own shader (fonts loaded from files); here a font Pixi builds on the
// fly gets its glyphs converted as they are added: each glyph is drawn as usual, read back,
// and replaced by its distance field (white, with the distance in alpha: 0.5 on the outline).
import type { BitmapFont } from "pixi.js";

const INF = 1e20;

/** 1-D squared distance transform of f (n samples) into d (Felzenszwalb & Huttenlocher). */
function edt1(f: Float64Array, n: number, d: Float64Array, v: Int32Array, z: Float64Array) {
  let k = 0;
  v[0] = 0;
  z[0] = -INF;
  z[1] = INF;
  for (let q = 1; q < n; q++) {
    let s = (f[q] + q * q - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
    while (s <= z[k]) {
      k--;
      s = (f[q] + q * q - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
    }
    k++;
    v[k] = q;
    z[k] = s;
    z[k + 1] = INF;
  }
  k = 0;
  for (let q = 0; q < n; q++) {
    while (z[k + 1] < q) k++;
    d[q] = (q - v[k]) * (q - v[k]) + f[v[k]];
  }
}

/** 2-D squared distance transform in place (rows, then columns). */
function edt(grid: Float64Array, w: number, h: number) {
  const n = Math.max(w, h);
  const f = new Float64Array(n), d = new Float64Array(n), v = new Int32Array(n), z = new Float64Array(n + 1);
  for (let x = 0; x < w; x++) {
    for (let y = 0; y < h; y++) f[y] = grid[y * w + x];
    edt1(f, h, d, v, z);
    for (let y = 0; y < h; y++) grid[y * w + x] = d[y];
  }
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) f[x] = grid[y * w + x];
    edt1(f, w, d, v, z);
    for (let x = 0; x < w; x++) grid[y * w + x] = d[x];
  }
}

/** Coverage (0..1 per pixel, w x h) to a distance field: 0.5 on the outline, rising inside,
 *  falling outside, reaching 0 and 1 at `radius` pixels away. Edge pixels use their coverage
 *  for a sub-pixel start, as antialiased glyphs need. */
export function distanceField(cover: Float32Array, w: number, h: number, radius: number): Float32Array {
  const outer = new Float64Array(w * h), inner = new Float64Array(w * h);
  for (let i = 0; i < w * h; i++) {
    const a = cover[i];
    outer[i] = a >= 1 ? 0 : a <= 0 ? INF : Math.max(0, 0.5 - a) ** 2;
    inner[i] = a >= 1 ? INF : a <= 0 ? 0 : Math.max(0, a - 0.5) ** 2;
  }
  edt(outer, w, h);
  edt(inner, w, h);
  const out = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) {
    const dist = Math.sqrt(outer[i]) - Math.sqrt(inner[i]);     // > 0 outside the glyph
    out[i] = Math.min(1, Math.max(0, 0.5 - dist / (2 * radius)));
  }
  return out;
}

type Glyphy = BitmapFont & {
  _padding: number;
  _style: { _stroke?: { width?: number }; dropShadow?: { distance?: number } };
  resolution: number;
  _drawGlyph: (ctx: CanvasRenderingContext2D, metrics: { width: number; height: number }, x: number, y: number, fontScale: number, style: unknown) => void;
};

/** Make a font Pixi builds on the fly (BitmapFont.install, before any glyph is drawn) an SDF
 *  font: its glyphs are converted as they're added. radius: in texture pixels; the font's
 *  padding must be at least that. */
export function makeSdf(font: BitmapFont, radius: number) {
  const f = font as Glyphy;
  const draw = f._drawGlyph.bind(f);
  f._drawGlyph = (ctx, metrics, x, y, fontScale, style) => {
    draw(ctx, metrics, x, y, fontScale, style);
    const pad = f._padding + (f._style.dropShadow?.distance ?? 0) + (f._style._stroke?.width ?? 0);
    const res = f.resolution;
    const x0 = Math.floor((x - pad) * res), y0 = Math.floor((y - pad) * res);
    const w = Math.ceil((Math.ceil(metrics.width * fontScale) + 2 * pad) * res);
    const h = Math.ceil((metrics.height * fontScale + 2 * pad) * res);
    if (w <= 0 || h <= 0) return;
    const img = ctx.getImageData(x0, y0, w, h);
    const px = img.data, cover = new Float32Array(w * h);
    for (let i = 0; i < w * h; i++) cover[i] = px[i * 4 + 3] / 255;
    const sdf = distanceField(cover, w, h, radius * res);
    for (let i = 0; i < w * h; i++) {
      // white, the distance in alpha: premultiplied on upload, every channel then holds it
      px[i * 4] = px[i * 4 + 1] = px[i * 4 + 2] = 255;
      px[i * 4 + 3] = Math.round(sdf[i] * 255);
    }
    ctx.putImageData(img, x0, y0);
  };
  // the shader maps the stored 0..1 onto ±radius (font units) around the outline
  (f as { distanceField: { type: string; range: number } }).distanceField = { type: "sdf", range: 2 * radius };
}
