// Legends as SVG for image exports (exportPNG/SVG/PDF(…, legends="right")): the same
// rows the on-screen legends show (main.ts renderLegends), drawn with plain shapes and
// text so the PDF export keeps them as vectors. Color ramps are thin strips, not a
// gradient (svgpdf.ts fills gradients with one color).
import type { LegendEntry, LegendRec } from "./protocol";
import { markPrims } from "./edgestyles";

export type LegendSide = "right" | "left" | "top" | "bottom" | "inside";
export const LEGEND_SIDES: LegendSide[] = ["right", "left", "top", "bottom", "inside"];

export const SIZE = 12;   // text, in drawing units
const ROW = 18;
const PAD = 8;            // inside a legend's box
const GAP = 12;           // between legends, and between them and the graph
const RAMP_W = 160;

export interface LegendBlock { svg: string; w: number; h: number }

const hex = (c: number) => `#${(c & 0xffffff).toString(16).padStart(6, "0")}`;
const esc = (t: string) => t.replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[ch]!);

/** Text ink for a background: dark on light, light on dark. */
export function inkFor(bg: string): { ink: string; muted: string; line: string } {
  const m = bg.match(/\d+(\.\d+)?/g)?.map(Number) ??
    [1, 3, 5].map((i) => parseInt(bg.replace("#", "").padEnd(6, "0").slice(i - 1, i + 1), 16));
  const lum = 0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2];
  return lum > 140 ? { ink: "#1a1a1a", muted: "#666666", line: "rgba(0,0,0,0.3)" }
    : { ink: "#f2f2f2", muted: "#a6a6a6", line: "rgba(255,255,255,0.35)" };
}

let ctx: CanvasRenderingContext2D | null = null;
function width(t: string, font: string, italic = false) {
  ctx ??= document.createElement("canvas").getContext("2d")!;
  ctx.font = `${italic ? "italic " : ""}${SIZE}px ${font}`;
  return ctx.measureText(t).width;
}

/** A regular polygon's points in a box of side d at (x, y), corner at the top. */
function polygon(k: number, x: number, y: number, d: number) {
  return Array.from({ length: k }, (_, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / k;
    return `${(x + d / 2 + (d / 2) * Math.cos(a)).toFixed(2)},${(y + d / 2 + (d / 2) * Math.sin(a)).toFixed(2)}`;
  }).join(" ");
}

function swatch(e: LegendEntry, x: number, cy: number, zmax: number): string {
  const op = e.k === "h" ? Math.max(e.a, 0.35) : e.a;
  const fill = `fill="${hex(e.c)}" fill-opacity="${op}"`;
  if (e.k === "e") {
    const w = e.z !== undefined && zmax > 0 ? Math.max(1, (12 * e.z) / zmax) : Math.min(Math.max(e.w ?? 2, 1), 8);
    return `<rect x="${x + 5}" y="${cy - w / 2}" width="18" height="${w}" rx="${Math.min(2, w / 2)}" ${fill}/>` + legendMark(e, x + 14, cy, "#fff");
  }
  if (e.k === "h") return `<rect x="${x + 6}" y="${cy - 6}" width="16" height="12" rx="4" ${fill}/>`;
  const d = e.z !== undefined && zmax > 0 ? Math.max(3, (28 * e.z) / zmax) : 12;
  const sx = x + (28 - d) / 2, sy = cy - d / 2;
  const edge = `stroke="rgba(0,0,0,0.35)" stroke-width="1"`;
  const s = e.s ?? 1;
  const k = ({ 11: 3, 12: 4, 13: 6, 14: 8 } as Record<number, number>)[s] ?? (s > 102 && s <= 164 ? s - 100 : 0);
  if (k) return `<polygon points="${polygon(k, sx, sy, d)}" ${fill} ${edge}/>`;
  if (s === 2 || s === 5 || s === 9) return `<circle cx="${sx + d / 2}" cy="${cy}" r="${d / 2}" ${fill} ${edge}/>`;
  return `<rect x="${sx}" y="${sy}" width="${d}" height="${d}"${s === 3 ? ` rx="${d / 4}"` : ""} ${fill} ${edge}/>`;
}

/** An edge row's edgemark at (cx, cy), as SVG; bg fills hollow marks. */
export function legendMark(e: LegendEntry, cx: number, cy: number, bg: string): string {
  if (!e.mk) return "";
  const BG = -2;                     // a stand-in color: hollow marks are filled with the legend's background
  const c = (n: number) => (n === BG ? bg : hex(n));
  return markPrims(e.mk, cx, cy, 1, 0, 5, 1.5, e.mc ?? e.c, 1, BG).map((q) => {
    if (q.k === "poly") return `<polygon points="${q.p.map((v) => v.toFixed(2)).join(" ")}" fill="${c(q.c)}"/>`;
    if (q.k === "dot") return `<circle cx="${q.x}" cy="${q.y}" r="${q.r.toFixed(2)}" fill="${c(q.c)}"/>`;
    return `<polyline points="${q.p.map((v) => v.toFixed(2)).join(" ")}" fill="none" stroke="${c(q.c)}" stroke-width="${q.w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  }).join("");
}

/** The ramp's color at t (0…1), as CSS's linear-gradient would mix it. */
function rampColor(r: NonNullable<LegendRec["ramp"]>, t: number): string {
  const stops = r.stops?.length ? r.stops : [[0, r.from], [1, r.to]] as [number, number][];
  let i = 0;
  while (i < stops.length - 2 && t > stops[i + 1][0]) i++;
  const [a0, c0] = stops[i], [a1, c1] = stops[Math.min(i + 1, stops.length - 1)];
  const f = a1 > a0 ? Math.min(1, Math.max(0, (t - a0) / (a1 - a0))) : 0;
  const ch = (sh: number) => Math.round(((c0 >> sh) & 255) * (1 - f) + ((c1 >> sh) & 255) * f);
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

/** One legend at (0, 0): its markup and size. `expanded`: list every row, as on screen. */
function legendSVG(lg: LegendRec, font: string, ink: ReturnType<typeof inkFor>, num: (v: number) => string,
                   expanded: boolean, boxed: boolean, bg: string): LegendBlock {
  const out: string[] = [];
  let y = PAD, w = 0;
  const text = (t: string, x: number, baseline: number, opts: { muted?: boolean; italic?: boolean; anchor?: string; size?: number } = {}) =>
    out.push(`<text x="${x}" y="${baseline}" font-family="${esc(font)}" font-size="${opts.size ?? SIZE}"` +
      `${opts.italic ? ' font-style="italic"' : ""}${opts.anchor ? ` text-anchor="${opts.anchor}"` : ""}` +
      ` fill="${opts.muted ? ink.muted : ink.ink}">${esc(t)}</text>`);
  const title = (t: string) => {
    text(t, PAD, y + SIZE);
    w = Math.max(w, width(t, font));
    y += ROW;
  };
  if (lg.ramp) {
    const r = lg.ramp;
    if (r.title) title(r.title);
    const n = 64;
    for (let i = 0; i < n; i++) {
      out.push(`<rect x="${(PAD + (RAMP_W * i) / n).toFixed(2)}" y="${y}" width="${(RAMP_W / n + 0.3).toFixed(2)}" height="10" fill="${rampColor(r, (i + 0.5) / n)}"/>`);
    }
    out.push(`<rect x="${PAD}" y="${y}" width="${RAMP_W}" height="10" fill="none" stroke="${ink.line}" stroke-width="1"/>`);
    y += 10;
    const span = r.max - r.min;
    if (r.ticks && span > 0 && span / r.ticks <= 50) {
      for (let v = Math.ceil(r.min / r.ticks) * r.ticks; v <= r.max + 1e-9; v += r.ticks) {
        const x = PAD + ((v - r.min) / span) * RAMP_W;
        out.push(`<line x1="${x}" y1="${y}" x2="${x}" y2="${y + 5}" stroke="${ink.muted}" stroke-width="1"/>`);
      }
      y += 5;
    }
    text(num(r.min), PAD, y + 12, { muted: true, size: 11 });
    text(num(r.max), PAD + RAMP_W, y + 12, { muted: true, size: 11, anchor: "end" });
    y += 16;
    w = Math.max(w, RAMP_W);
  }
  if (lg.auto?.enc && !lg.ramp) {
    title(lg.auto.title || `${lg.auto.field} (${lg.auto.enc === "size" ? (lg.auto.kind === "edge" ? "width" : "size") : "shape"})`);
  }
  const zmax = Math.max(0, ...lg.entries.map((e) => e.z ?? 0));
  for (const e of lg.entries) {
    if ((e.hid && !expanded) || (e.more && expanded)) continue;
    const cy = y + ROW / 2;
    if (e.k !== "x") out.push(swatch(e, PAD, cy, zmax));
    text(e.t, PAD + 35, cy + 4, e.k === "x" ? { muted: true, italic: true } : {});
    w = Math.max(w, 35 + width(e.t, font, e.k === "x"));
    y += ROW;
  }
  const W = Math.ceil(w + 2 * PAD), H = Math.ceil(y + PAD - 2);
  if (boxed) out.unshift(`<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="6" fill="${bg}" stroke="${ink.line}" stroke-width="1"/>`);
  return { svg: out.join(""), w: W, h: H };
}

/** Every legend, stacked for a side of the image: a column beside it (left, right,
 *  inside) or a row above or below it. null when there are none to show. */
export function legendBlock(legends: LegendRec[], side: LegendSide, opts: { font: string; bg: string; num: (v: number) => string;
                            expanded: Set<number>; folded: Set<number>; scale?: number }): LegendBlock | null {
  const b = unscaled(legends, side, opts);
  const f = opts.scale ?? 1;
  return !b || f === 1 ? b : { svg: `<g transform="scale(${f})">${b.svg}</g>`, w: b.w * f, h: b.h * f };
}

function unscaled(legends: LegendRec[], side: LegendSide, opts: { font: string; bg: string; num: (v: number) => string;
                  expanded: Set<number>; folded: Set<number> }): LegendBlock | null {
  const ink = inkFor(opts.bg);
  const parts = legends.filter((lg) => (lg.entries.length || lg.ramp) && !opts.folded.has(lg.i))
    .map((lg) => legendSVG(lg, opts.font, ink, opts.num, opts.expanded.has(lg.i), side === "inside", opts.bg));
  if (!parts.length) return null;
  const column = side !== "top" && side !== "bottom";
  const out: string[] = [];
  let at = 0, w = 0, h = 0;
  for (const p of parts) {
    const [x, y] = column ? [0, at] : [at, 0];
    out.push(`<g transform="translate(${x} ${y})">${p.svg}</g>`);
    at += (column ? p.h : p.w) + GAP;
    w = column ? Math.max(w, p.w) : at - GAP;
    h = column ? at - GAP : Math.max(h, p.h);
  }
  // in a column, right-aligned when inside (as on screen)
  if (column && side === "inside") {
    out.length = 0;
    at = 0;
    for (const p of parts) {
      out.push(`<g transform="translate(${w - p.w} ${at})">${p.svg}</g>`);
      at += p.h + GAP;
    }
  }
  return { svg: out.join(""), w, h };
}

/** Where the graph and the legends go when the legends sit on `side` of a graph
 *  w × h: the new size and both offsets. Inside: over the top-right corner. */
export function arrange(side: LegendSide, w: number, h: number, b: LegendBlock) {
  switch (side) {
    case "right": return { w: w + GAP + b.w, h: Math.max(h, b.h), graph: [0, 0], legends: [w + GAP, Math.max(0, (h - b.h) / 2)] };
    case "left": return { w: w + GAP + b.w, h: Math.max(h, b.h), graph: [b.w + GAP, 0], legends: [0, Math.max(0, (h - b.h) / 2)] };
    case "top": return { w: Math.max(w, b.w), h: h + GAP + b.h, graph: [0, b.h + GAP], legends: [Math.max(0, (w - b.w) / 2), 0] };
    case "bottom": return { w: Math.max(w, b.w), h: h + GAP + b.h, graph: [0, 0], legends: [Math.max(0, (w - b.w) / 2), h + GAP] };
    case "inside": return { w, h, graph: [0, 0], legends: [Math.max(0, w - b.w - 10), 10] };
  }
}
