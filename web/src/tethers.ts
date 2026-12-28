// Hover lines: while pointing at elements, draw a line from each place the
// console output mentions one to where it is in the graph. Off by default.
import type { Item } from "./console";
import type { Renderer } from "./renderer";

const SVG = "http://www.w3.org/2000/svg";

/** How the lines look (Edit → Settings → Display). */
export interface TetherStyle {
  /** lines sharing an end run together and fan out near the other ends */
  bundle: boolean;
  dash: "dashed" | "dotted" | "solid" | "dash-dot";
  width: number;
  color: string;
}
export const DASHES: Record<TetherStyle["dash"], string> = { dashed: "3 3", dotted: "1 3", solid: "none", "dash-dot": "6 3 1 3" };
const DEFAULT: TetherStyle = { bundle: true, dash: "dashed", width: 1.2, color: "#ff1f6b" };
const KEY = "guess.tethers.style";
export const SETTINGS_EVENT = "guess-settings";

export function tetherStyle(): TetherStyle {
  try {
    const st = { ...DEFAULT, ...JSON.parse(localStorage.getItem(KEY) || "{}") } as TetherStyle;
    if (!(st.dash in DASHES)) st.dash = DEFAULT.dash;
    st.width = Math.min(8, Math.max(0.5, Number(st.width) || DEFAULT.width));
    if (!/^#[0-9a-f]{6}$/i.test(st.color)) st.color = DEFAULT.color;
    return st;
  } catch {
    return { ...DEFAULT };
  }
}

export function setTetherStyle(st: Partial<TetherStyle>) {
  localStorage.setItem(KEY, JSON.stringify({ ...tetherStyle(), ...st }));
  window.dispatchEvent(new Event(SETTINGS_EVENT));
}

export function tethersOn() {
  return localStorage.getItem("guess.tethers") === "1";
}

export function setTethersOn(on: boolean) {
  localStorage.setItem("guess.tethers", on ? "1" : "0");
  window.dispatchEvent(new Event(SETTINGS_EVENT));
}
const MAX = 60;   // more lines than this is a hairball, not a pointer

export class Tethers {
  on = tethersOn();
  private shift = false;   // Shift held: lines show even when they're off
  private style = tetherStyle();
  private svg = document.createElementNS(SVG, "svg");
  private last: Item[] | null = null;

  /** `charts` gives the lit chart marks (hovered, or holding a hovered element) and which
   *  of the highlighted elements each stands for: they get lines too. */
  constructor(private renderer: Renderer, private graph: HTMLElement, private output: HTMLElement,
              private charts: (items: Item[]) => { el: Element; items: Item[] }[] = () => []) {
    this.svg.setAttribute("class", "tethers");
    this.svg.setAttribute("aria-hidden", "true");
    document.body.append(this.svg);
    this.applyStyle();
    window.addEventListener(SETTINGS_EVENT, () => {
      this.on = tethersOn();
      this.style = tetherStyle();
      this.applyStyle();
      this.draw(this.last);
    });
    const held = (down: boolean) => () => { if (this.shift !== down) { this.shift = down; this.draw(this.last); } };
    window.addEventListener("keydown", (e) => e.key === "Shift" && held(true)());
    window.addEventListener("keyup", (e) => e.key === "Shift" && held(false)());
    window.addEventListener("blur", held(false));
  }

  private applyStyle() {
    const st = this.style;
    this.svg.style.setProperty("--tether-color", st.color);
    this.svg.style.setProperty("--tether-width", String(st.width));
    this.svg.style.setProperty("--tether-dash", DASHES[st.dash]);
  }

  toggle(on = !this.on) {
    setTethersOn(on);   // the settings event updates this.on and redraws
    return this.on;
  }

  /** Lines for what is highlighted now (null clears).
   *  shortcut: drawn at hover time, so they don't follow a pan or scroll until the next hover */
  draw(items: Item[] | null) {
    this.last = items;
    this.svg.replaceChildren();
    if (!(this.on || this.shift) || !items?.length) return;
    const g = this.graph.getBoundingClientRect(), o = this.output.getBoundingClientRect();
    const r = this.renderer;
    const point = ([k, id]: Item): [number, number] | null => {
      let x: number, y: number;
      if (k === "n") {
        const n = r.nodes.get(id);
        if (!n || !n.v) return null;
        x = n.x + n.w / 2;   // n.x, n.y is the corner
        y = n.y + n.h / 2;
      } else if (k === "e") {
        const e = r.edges.get(id), a = e && r.nodes.get(e.s), b = e && r.nodes.get(e.t);
        if (!a || !b || !e.v) return null;
        x = (a.x + a.w / 2 + b.x + b.w / 2) / 2;
        y = (a.y + a.h / 2 + b.y + b.h / 2) / 2;
      } else return null;
      const { sx, sy } = r.toScreen(x, y);
      const px = g.left + sx, py = g.top + sy;
      return px >= g.left && px <= g.right && py >= g.top && py <= g.bottom ? [px, py] : null;
    };
    // each line: from the text or chart mark (s) to the graph (p); which source and which element it joins
    const lines: { s: [number, number]; p: [number, number]; src: Element; dst: string }[] = [];
    // a source's end: its side nearest the graph (the middle of it when it overlaps the graph)
    const start = (b: DOMRect): [number, number] =>
      [b.left > g.right ? b.left : b.right < g.left ? b.right : b.left + b.width / 2, b.top + b.height / 2];
    const join = (el: Element, b: DOMRect, mine: Item[]) => {
      const s = start(b);
      for (const it of mine) {
        const p = point(it);
        if (p && lines.length < MAX) lines.push({ s, p, src: el, dst: it[0] + it[1] });
      }
    };
    // the hovered text joins every element it stands for; text lit by a graph hover joins its own element
    // hovered code (heatMap(Valjean)): its first span joins everything it stands for
    const peek = this.output.querySelector<HTMLElement>(".peeking");
    for (const el of [...this.output.querySelectorAll<HTMLElement>(".hot, .linked"), ...(peek ? [peek] : [])]) {
      const b = el.getBoundingClientRect();
      if (b.bottom < o.top || b.top > o.bottom || !b.width) continue;   // scrolled out of sight
      if (!el.classList.contains("hot") && el.parentElement?.closest(".hot")) continue;   // the hovered group draws its own
      const mine: Item[] = el.dataset.id && (el.dataset.k === "n" || el.dataset.k === "e")
        ? [[el.dataset.k, Number(el.dataset.id)] as Item] : items;
      join(el, b, mine);
    }
    for (const { el, items: mine } of this.charts(items)) {
      const b = el.getBoundingClientRect(), panel = el.closest(".panel")?.getBoundingClientRect() ?? b;
      if (!b.width && !b.height) continue;                                   // folded or hidden
      if (b.bottom < panel.top || b.top > panel.bottom || b.top > innerHeight || b.bottom < 0) continue;   // scrolled away
      join(el, b, mine);
    }
    const f = (v: number) => v.toFixed(1);
    const bundles = this.style.bundle ? bundled(lines) : null;
    for (const [k, ln] of lines.entries()) {
      const path = document.createElementNS(SVG, "path");
      const [sx, sy] = ln.s, [px, py] = ln.p;
      const b = bundles?.[k];
      if (b) {
        // a cubic whose two control points both lean on the bundle's trunk point
        const [cx, cy] = b;
        path.setAttribute("d", `M${f(sx)},${f(sy)} C${f(cx)},${f(cy)} ${f(cx)},${f(cy)} ${f(px)},${f(py)}`);
      } else {
        const mx = (sx + px) / 2;
        path.setAttribute("d", `M${f(sx)},${f(sy)} C${f(mx)},${f(sy)} ${f(mx)},${f(py)} ${f(px)},${f(py)}`);
      }
      this.svg.append(path);
    }
  }
}

const BETA = 0.85;   // how tightly bundled lines follow their trunk (0: straight)

/** For each line that shares an end with others, the control point that pulls it
 *  into its bundle: two thirds of the way from the shared end to the middle of the
 *  other ends, so the lines run together and fan out near the far ends. Lines
 *  sharing a piece of text bundle there; otherwise lines sharing a graph element. */
export function bundled(lines: { s: [number, number]; p: [number, number]; src: unknown; dst: string }[]): ([number, number] | null)[] {
  const out: ([number, number] | null)[] = lines.map(() => null);
  const group = (key: (k: number) => unknown) => {
    const m = new Map<unknown, number[]>();
    lines.forEach((_, k) => (out[k] ? null : m.set(key(k), [...(m.get(key(k)) ?? []), k])));
    return [...m.values()].filter((g) => g.length > 1);
  };
  const pull = (g: number[], shared: (k: number) => [number, number], far: (k: number) => [number, number]) => {
    const [ax, ay] = shared(g[0]);
    const cx = g.reduce((t, k) => t + far(k)[0], 0) / g.length, cy = g.reduce((t, k) => t + far(k)[1], 0) / g.length;
    const tx = ax + (cx - ax) * 0.66, ty = ay + (cy - ay) * 0.66;
    for (const k of g) {
      const [bx, by] = far(k), mx = (ax + bx) / 2, my = (ay + by) / 2;
      out[k] = [mx + (tx - mx) * BETA, my + (ty - my) * BETA];
    }
  };
  for (const g of group((k) => lines[k].src)) pull(g, (k) => lines[k].s, (k) => lines[k].p);
  for (const g of group((k) => lines[k].dst)) pull(g, (k) => lines[k].p, (k) => lines[k].s);
  return out;
}
