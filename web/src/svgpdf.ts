// A vector PDF of an SVG chart on the page: shapes become PDF paths, text PDF text
// (Helvetica or Courier, stretched to the width the browser measured), so the PDF
// stays sharp at any zoom and its text can be selected. Covers what the charts draw:
// rect, circle, ellipse, line, polyline, polygon, path (all commands, arcs too) and
// text, with fill, stroke, dashes, opacity, transforms and rectangular/path clips.
// shortcut: gradients are filled with their stops' average colour; upgrade to PDF
// axial shadings if a chart needs a visible gradient in print.

type M = [number, number, number, number, number, number];   // a b c d e f, as in PDF

const mul = (p: M, q: M): M => [
  p[0] * q[0] + p[2] * q[1], p[1] * q[0] + p[3] * q[1],
  p[0] * q[2] + p[2] * q[3], p[1] * q[2] + p[3] * q[3],
  p[0] * q[4] + p[2] * q[5] + p[4], p[1] * q[4] + p[3] * q[5] + p[5],
];
const fromDOM = (d: DOMMatrix): M => [d.a, d.b, d.c, d.d, d.e, d.f];
const n = (v: number) => (Math.abs(v) < 1e-6 ? "0" : String(Math.round(v * 1000) / 1000));
const mat = (m: M) => m.map(n).join(" ");

/** "rgb(1, 2, 3)" / "rgba(1, 2, 3, 0.5)" -> [r, g, b, a] in 0-1; null for none/transparent. */
function colour(css: string): [number, number, number, number] | null {
  const m = css.match(/rgba?\(([^)]+)\)/);
  if (!m) return null;
  const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
  const a = p.length > 3 ? p[3] : 1;
  return a <= 0 ? null : [p[0] / 255, p[1] / 255, p[2] / 255, a];
}

/** A gradient's stops averaged into one colour. */
function gradientColour(root: SVGSVGElement, ref: string): [number, number, number, number] | null {
  const id = ref.match(/url\(["']?#([^"')]+)/)?.[1];
  const g = id ? root.querySelector(`#${CSS.escape(id)}`) : null;
  const stops = g ? [...g.querySelectorAll("stop")] : [];
  if (!stops.length) return null;
  const acc = [0, 0, 0, 0];
  for (const s of stops) {
    const cs = getComputedStyle(s);
    const c = colour(cs.stopColor) ?? [0, 0, 0, 1];
    const o = Number(cs.stopOpacity || 1);
    acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]; acc[3] += c[3] * o;
  }
  return acc.map((v) => v / stops.length) as [number, number, number, number];
}

// ---- path data -> PDF path operators -------------------------------------------------
function arcToCubics(x1: number, y1: number, rx: number, ry: number, phi: number, large: boolean, sweep: boolean, x2: number, y2: number): number[][] {
  // SVG endpoint arc -> centre form -> one cubic per quarter turn at most (SVG spec F.6)
  if (!rx || !ry) return [[x1, y1, x2, y2, x2, y2]];
  rx = Math.abs(rx); ry = Math.abs(ry);
  const c = Math.cos(phi), s = Math.sin(phi);
  const dx = (x1 - x2) / 2, dy = (y1 - y2) / 2;
  const xp = c * dx + s * dy, yp = -s * dx + c * dy;
  const lam = (xp * xp) / (rx * rx) + (yp * yp) / (ry * ry);
  if (lam > 1) { rx *= Math.sqrt(lam); ry *= Math.sqrt(lam); }
  const num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp;
  const k = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0, num / (rx * rx * yp * yp + ry * ry * xp * xp)));
  const cxp = (k * rx * yp) / ry, cyp = (-k * ry * xp) / rx;
  const cx = c * cxp - s * cyp + (x1 + x2) / 2, cy = s * cxp + c * cyp + (y1 + y2) / 2;
  const ang = (ux: number, uy: number, vx: number, vy: number) => Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
  const t1 = ang(1, 0, (xp - cxp) / rx, (yp - cyp) / ry);
  let dt = ang((xp - cxp) / rx, (yp - cyp) / ry, (-xp - cxp) / rx, (-yp - cyp) / ry);
  if (!sweep && dt > 0) dt -= 2 * Math.PI;
  if (sweep && dt < 0) dt += 2 * Math.PI;
  const segs = Math.ceil(Math.abs(dt) / (Math.PI / 2) - 1e-9) || 1;
  const d = dt / segs, al = (4 / 3) * Math.tan(d / 4);
  const pt = (t: number) => [cx + rx * Math.cos(t) * c - ry * Math.sin(t) * s, cy + rx * Math.cos(t) * s + ry * Math.sin(t) * c];
  const dv = (t: number) => [-rx * Math.sin(t) * c - ry * Math.cos(t) * s, -rx * Math.sin(t) * s + ry * Math.cos(t) * c];
  const out: number[][] = [];
  for (let i = 0; i < segs; i++) {
    const a = t1 + i * d, b = a + d;
    const [ax, ay] = pt(a), [bx, by] = pt(b), [dax, day] = dv(a), [dbx, dby] = dv(b);
    out.push([ax + al * dax, ay + al * day, bx - al * dbx, by - al * dby, bx, by]);
  }
  return out;
}

export function pathOps(d: string): string {
  const tok = d.match(/[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g) ?? [];
  const out: string[] = [];
  let i = 0, cmd = "", x = 0, y = 0, sx = 0, sy = 0, cx = 0, cy = 0, qx = 0, qy = 0, prev = "";
  const num = () => Number(tok[i++]);
  const cubic = (x1: number, y1: number, x2: number, y2: number, ex: number, ey: number) => {
    out.push(`${n(x1)} ${n(y1)} ${n(x2)} ${n(y2)} ${n(ex)} ${n(ey)} c`);
    cx = x2; cy = y2; x = ex; y = ey;
  };
  while (i < tok.length) {
    if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++];
    const rel = cmd === cmd.toLowerCase(), C = cmd.toUpperCase();
    const ox = rel ? x : 0, oy = rel ? y : 0;
    switch (C) {
      case "M": x = ox + num(); y = oy + num(); sx = x; sy = y; out.push(`${n(x)} ${n(y)} m`); cmd = rel ? "l" : "L"; break;
      case "L": x = ox + num(); y = oy + num(); out.push(`${n(x)} ${n(y)} l`); break;
      case "H": x = ox + num(); out.push(`${n(x)} ${n(y)} l`); break;
      case "V": y = oy + num(); out.push(`${n(x)} ${n(y)} l`); break;
      case "C": { const a = [ox + num(), oy + num(), ox + num(), oy + num(), ox + num(), oy + num()]; cubic(a[0], a[1], a[2], a[3], a[4], a[5]); break; }
      case "S": {
        const r1x = /[CS]/i.test(prev) ? 2 * x - cx : x, r1y = /[CS]/i.test(prev) ? 2 * y - cy : y;
        const a = [ox + num(), oy + num(), ox + num(), oy + num()];
        cubic(r1x, r1y, a[0], a[1], a[2], a[3]);
        break;
      }
      case "Q": case "T": {
        let px: number, py: number;
        if (C === "Q") { px = ox + num(); py = oy + num(); }
        else { px = /[QT]/i.test(prev) ? 2 * x - qx : x; py = /[QT]/i.test(prev) ? 2 * y - qy : y; }
        const ex = ox + num(), ey = oy + num();
        qx = px; qy = py;
        cubic(x + (2 / 3) * (px - x), y + (2 / 3) * (py - y), ex + (2 / 3) * (px - ex), ey + (2 / 3) * (py - ey), ex, ey);
        break;
      }
      case "A": {
        const rx = num(), ry = num(), rot = (num() * Math.PI) / 180, large = num() !== 0, sw = num() !== 0;
        const ex = ox + num(), ey = oy + num();
        for (const b of arcToCubics(x, y, rx, ry, rot, large, sw, ex, ey)) cubic(b[0], b[1], b[2], b[3], b[4], b[5]);
        break;
      }
      case "Z": out.push("h"); x = sx; y = sy; break;
      default: i++;                                  // unknown: skip a token rather than loop forever
    }
    prev = C;
  }
  return out.join("\n");
}

/** The outline of a shape element in its own user space, or null if it isn't one. */
function geometry(el: Element): string | null {
  const g = el as SVGGraphicsElement & Record<string, { baseVal: { value: number } }>;
  const v = (k: string) => (g[k] as { baseVal: { value: number } }).baseVal.value;
  switch (el.tagName.toLowerCase()) {
    case "rect": return `${n(v("x"))} ${n(v("y"))} ${n(v("width"))} ${n(v("height"))} re`;
    case "line": return `${n(v("x1"))} ${n(v("y1"))} m ${n(v("x2"))} ${n(v("y2"))} l`;
    case "circle": case "ellipse": {
      const cx = v("cx"), cy = v("cy");
      const rx = el.tagName.toLowerCase() === "circle" ? v("r") : v("rx"), ry = el.tagName.toLowerCase() === "circle" ? v("r") : v("ry");
      return pathOps(`M${cx - rx},${cy} A${rx},${ry} 0 1 0 ${cx + rx},${cy} A${rx},${ry} 0 1 0 ${cx - rx},${cy} Z`);
    }
    case "polyline": case "polygon": {
      const pts = [...(el as SVGPolylineElement).points];
      if (!pts.length) return null;
      return pts.map((p, k) => `${n(p.x)} ${n(p.y)} ${k ? "l" : "m"}`).join(" ") + (el.tagName.toLowerCase() === "polygon" ? " h" : "");
    }
    case "path": return pathOps(el.getAttribute("d") ?? "");
    default: return null;
  }
}

// Helvetica's advance widths (per 1000 em) for ASCII 32..126, from its AFM
const HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
  556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833,
  722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556,
  278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584];
// characters outside Latin-1 that WinAnsiEncoding has
const WIN: Record<string, number> = { "€": 0x80, "…": 0x85, "‘": 0x91, "’": 0x92, "“": 0x93, "”": 0x94, "•": 0x95, "–": 0x96, "—": 0x97, "™": 0x99, "−": 0x2d };

function encode(s: string): number[] {
  return [...s].map((ch) => {
    const c = ch.codePointAt(0)!;
    if (WIN[ch] !== undefined) return WIN[ch];
    return (c >= 32 && c < 127) || (c >= 160 && c < 256) ? c : 63;   // '?'
  });
}

/** A one-page vector PDF of the chart `root`, framed as the export is: the drawing units
 *  [x0, x1] x [y0, y1] at k points per unit, on a background colour. */
export function svgToPDF(root: SVGSVGElement, frame: { x0: number; y0: number; x1: number; y1: number; k: number }, bg: string): Blob {
  const { x0, y0, x1, y1, k } = frame;
  const W = (x1 - x0) * k, H = (y1 - y0) * k;
  const G: M = [k, 0, 0, -k, -k * x0, H + k * y0];             // drawing units -> PDF points (y up)
  const rootInv = fromDOM(root.getScreenCTM()!.inverse());
  const ops: string[] = [];
  const states = new Map<string, string>();
  const gs = (fill: number, stroke: number) => {
    const key = `${n(fill)}/${n(stroke)}`;
    if (!states.has(key)) states.set(key, `/GS${states.size}`);
    return `${states.get(key)} gs`;
  };
  const b = colour(bg) ?? [1, 1, 1, 1];
  ops.push(`${n(b[0])} ${n(b[1])} ${n(b[2])} rg 0 0 ${n(W)} ${n(H)} re f`);

  const walk = (el: Element, alpha: number) => {
    const tag = el.tagName.toLowerCase();
    if (["defs", "clippath", "lineargradient", "radialgradient", "title", "desc", "style", "metadata", "mask", "pattern"].includes(tag)) return;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") return;
    const a = alpha * Number(cs.opacity || 1);
    if (a <= 0) return;
    const g = el as SVGGraphicsElement;
    const ctm = g.getScreenCTM?.();
    if (!ctm) return;
    const E = mul(G, mul(rootInv, fromDOM(ctm)));
    // a clip on this element: its shapes, in this element's user space
    const clip = cs.clipPath && cs.clipPath !== "none" ? cs.clipPath.match(/url\(["']?#([^"')]+)/)?.[1] : null;
    const clipEl = clip ? root.querySelector(`#${CSS.escape(clip)}`) : null;
    const clipOps = clipEl ? [...clipEl.children].map(geometry).filter(Boolean).join("\n") : "";
    if (clipOps) ops.push(`q ${mat(E)} cm ${clipOps} W n ${mat(invert(E))} cm`);

    if (tag === "text") drawText(el as SVGTextElement, E, cs, a);
    else {
      const shape = geometry(el);
      if (shape !== null) {
        const fill = cs.fill.startsWith("url(") ? gradientColour(root, cs.fill) : colour(cs.fill);
        const stroke = cs.stroke.startsWith("url(") ? gradientColour(root, cs.stroke) : colour(cs.stroke);
        const fa = fill ? a * Number(cs.fillOpacity || 1) * fill[3] : 0;
        const sw = parseFloat(cs.strokeWidth) || 0;
        const sa = stroke && sw > 0 ? a * Number(cs.strokeOpacity || 1) * stroke[3] : 0;
        const open = tag === "line" || tag === "polyline";
        const doFill = fill && fa > 0 && !open, doStroke = stroke && sa > 0;
        if (doFill || doStroke) {
          const o = [`q ${mat(E)} cm`, gs(doFill ? fa : 1, doStroke ? sa : 1)];
          if (doFill) o.push(`${n(fill![0])} ${n(fill![1])} ${n(fill![2])} rg`);
          if (doStroke) {
            o.push(`${n(stroke![0])} ${n(stroke![1])} ${n(stroke![2])} RG ${n(sw)} w`);
            o.push(`${{ butt: 0, round: 1, square: 2 }[cs.strokeLinecap as "butt"] ?? 0} J ${{ miter: 0, round: 1, bevel: 2 }[cs.strokeLinejoin as "miter"] ?? 0} j`);
            const dash = cs.strokeDasharray && cs.strokeDasharray !== "none" ? cs.strokeDasharray.split(/[,\s]+/).map(parseFloat).filter((x) => x > 0) : [];
            o.push(`[${dash.map(n).join(" ")}] 0 d`);
          }
          const even = cs.fillRule === "evenodd" ? "*" : "";
          o.push(shape, doFill && doStroke ? `B${even}` : doFill ? `f${even}` : "S", "Q");
          ops.push(o.join("\n"));
        }
      }
      for (const c of el.children) walk(c, a);
    }
    if (clipOps) ops.push("Q");
  };

  const drawText = (t: SVGTextElement, E: M, cs: CSSStyleDeclaration, a: number) => {
    const str = (t.textContent ?? "").replace(/\s+/g, " ");
    if (!str.trim() || t.getNumberOfChars() === 0) return;
    const fill = colour(cs.fill);
    if (!fill) return;
    let box: DOMRect;
    try { box = t.getExtentOfChar(0); } catch { return; }
    const size = parseFloat(cs.fontSize) || 10;
    const mono = /mono|courier|menlo|consolas|monaco/i.test(cs.fontFamily);
    const bold = Number(cs.fontWeight) >= 600 || cs.fontWeight === "bold";
    const font = `/F${(mono ? 2 : 0) + (bold ? 1 : 0) + 1}`;
    const codes = encode(str);
    const natural = codes.reduce((s, c) => s + (mono ? 600 : (HELV[c - 32] ?? 556)), 0) * size / 1000;
    const width = t.getComputedTextLength();
    const tz = natural > 0 ? (100 * width) / natural : 100;
    // the first glyph's box: its left edge, and the baseline about four fifths of the way down
    const base = box.y + box.height * 0.8;
    const T = mul(E, [1, 0, 0, -1, box.x, base]);
    const s = codes.map((c) => (c === 40 || c === 41 || c === 92 ? "\\" + String.fromCharCode(c) : c < 32 || c > 126 ? "\\" + c.toString(8).padStart(3, "0") : String.fromCharCode(c))).join("");
    ops.push(`q ${gs(a * Number(cs.fillOpacity || 1) * fill[3], 1)} ${n(fill[0])} ${n(fill[1])} ${n(fill[2])} rg BT ${font} ${n(size)} Tf ${n(tz)} Tz ${mat(T)} Tm (${s}) Tj ET Q`);
  };

  walk(root, 1);
  return build(W, H, ops.join("\n"), states);
}

function invert(m: M): M {
  const det = m[0] * m[3] - m[1] * m[2] || 1;
  return [m[3] / det, -m[1] / det, -m[2] / det, m[0] / det, (m[2] * m[5] - m[3] * m[4]) / det, (m[1] * m[4] - m[0] * m[5]) / det];
}

function build(W: number, H: number, content: string, states: Map<string, string>): Blob {
  const enc = new TextEncoder();
  const fonts = ["Helvetica", "Helvetica-Bold", "Courier", "Courier-Bold"];
  const gsDict = [...states].map(([key, name]) => {
    const [f, s] = key.split("/");
    return `${name} << /Type /ExtGState /ca ${f} /CA ${s} >>`;
  }).join(" ");
  const objs = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${n(W)} ${n(H)}] /Contents 4 0 R /Resources << /Font << ${fonts.map((_, i) => `/F${i + 1} ${5 + i} 0 R`).join(" ")} >> /ExtGState << ${gsDict} >> >> >>`,
    `<< /Length ${enc.encode(content).length} >>\nstream\n${content}\nendstream`,
    ...fonts.map((f) => `<< /Type /Font /Subtype /Type1 /BaseFont /${f} /Encoding /WinAnsiEncoding >>`),
  ];
  let out = "%PDF-1.4\n";
  const offsets: number[] = [];
  objs.forEach((o, i) => {
    offsets.push(enc.encode(out).length);
    out += `${i + 1} 0 obj\n${o}\nendobj\n`;
  });
  const start = enc.encode(out).length;
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${offsets.map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}`;
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`;
  return new Blob([enc.encode(out)], { type: "application/pdf" });
}
