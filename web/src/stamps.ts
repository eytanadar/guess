// Stamps: a node's or edge's look, saved from the right-click menu and shown as a small
// thumbnail in Properties. Picking one gives the selected items that look and makes it the
// look of new nodes (or edges) drawn in Edit mode. Kept in this browser, like the Brush.

/** A saved look: the look fields (name → [value, field type]) of a node or an edge. */
export interface Stamp { kind: "n" | "e"; look: Record<string, [unknown, string]> }

/** The fields a stamp keeps (as styleLike): looks, not names, labels or data. */
export const STAMP_FIELDS = {
  n: ["color", "strokecolor", "strokewidth", "style", "width", "height", "labelcolor", "labelvisible", "labelpos", "labelsize"],
  e: ["color", "width", "linestyle", "arrowhead", "labelcolor", "labelvisible", "labelsize"],
} as const;

const KEY = "guess.stamps";

export function loadStamps(): Stamp[] {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((s) => (s?.kind === "n" || s?.kind === "e") && s.look && typeof s.look === "object") : [];
  } catch {
    return [];
  }
}

export function saveStamps(list: Stamp[]) {
  localStorage.setItem(KEY, JSON.stringify(list));
}

const SVG = "http://www.w3.org/2000/svg";
const svgEl = (tag: string, attrs: Record<string, string | number>) => {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
};

/** A drawn shape's corners, for the polygon styles (triangle 11, diamond 12, hexagon 13, octagon 14, 1nn: nn sides). */
function polygon(style: number, cx: number, cy: number, rx: number, ry: number): string | null {
  const k = ({ 11: 3, 12: 4, 13: 6, 14: 8 } as Record<number, number>)[style] ?? (style > 102 && style <= 164 ? style - 100 : 0);
  if (!k) return null;
  return Array.from({ length: k }, (_, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / k;
    return `${(cx + rx * Math.cos(a)).toFixed(1)},${(cy + ry * Math.sin(a)).toFixed(1)}`;
  }).join(" ");
}

/** A 32×32 picture of the stamp: the node's shape in its colours and proportions, or the edge's line. */
export function stampThumb(s: Stamp, hex: (v: unknown) => string | null): SVGSVGElement {
  const svg = svgEl("svg", { viewBox: "0 0 32 32", width: 32, height: 32, "aria-hidden": "true" }) as SVGSVGElement;
  const v = (f: string) => s.look[f]?.[0];
  const fill = hex(v("color")) ?? "#888888";
  if (s.kind === "n") {
    const w = Number(v("width")) || 10, h = Number(v("height")) || w;
    // size shows, within the tile: 10 → a medium shape, bigger → up to the tile's edge
    const big = Math.max(w, h), scale = Math.min(13, 5 + 4 * Math.log2(Math.max(1, big / 4))) / big;
    const rx = Math.max(3, w * scale), ry = Math.max(3, h * scale);
    const style = Number(v("style")) || 2;
    const sw = Number(v("strokewidth")) || 0;
    const look = { fill, stroke: hex(v("strokecolor")) ?? "none", "stroke-width": sw ? Math.min(3, Math.max(1, sw)) : 0 };
    const pts = polygon(style, 16, 16, rx, ry);
    svg.append(pts ? svgEl("polygon", { points: pts, ...look })
      : style === 2 ? svgEl("ellipse", { cx: 16, cy: 16, rx, ry, ...look })
      : svgEl("rect", { x: 16 - rx, y: 16 - ry, width: 2 * rx, height: 2 * ry, rx: style === 3 ? Math.min(rx, ry) / 2 : 0, ...look }));
  } else {
    const width = Math.min(6, Math.max(1.5, Number(v("width")) || 1));
    const ls = String(v("linestyle") ?? "solid");
    const dash = ls === "dashed" ? "5 3" : ls === "dotted" ? "1.5 3" : "";
    svg.append(svgEl("line", { x1: 5, y1: 25, x2: 25, y2: 8, stroke: fill, "stroke-width": width, "stroke-linecap": "round", ...(dash ? { "stroke-dasharray": dash } : {}) }));
    if (String(v("arrowhead") ?? "none") !== "none") svg.append(svgEl("polygon", { points: "29,5 20,8 25,13", fill }));
  }
  return svg;
}

/** The stamp in words, for its tooltip. */
export function stampText(s: Stamp, shapeName: (n: unknown) => string | null): string {
  const v = (f: string) => s.look[f]?.[0];
  return s.kind === "n"
    ? `Node: ${v("color") ?? "default colour"}, ${shapeName(v("style")) ?? "shape"}, ${v("width")}×${v("height")}`
    : `Edge: ${v("color") ?? "default colour"}, width ${v("width")}, ${v("linestyle") ?? "solid"}${v("arrowhead") && v("arrowhead") !== "none" ? `, ${v("arrowhead")} arrow` : ""}`;
}
