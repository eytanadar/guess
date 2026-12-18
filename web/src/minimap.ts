// A small overview of the whole graph in the graph's bottom-right corner (View → Overview map):
// the nodes as dots, the visible part as a box; click or drag in it to move there, wheel to zoom.
import type { Renderer } from "./renderer";

const W = 180, H = 130, PAD = 6;

export function minimapOn() {
  return localStorage.getItem("guess.minimap") === "1";
}

export class Minimap {
  readonly el = document.createElement("canvas");
  private dots = document.createElement("canvas");   // the nodes, redrawn at most once a second
  private box = { x0: 0, y0: 0, k: 1 };               // world → minimap: (x - x0) * k + PAD
  private lastDots = 0;
  private lastKey = "";
  private timer = 0;

  constructor(private host: HTMLElement, private r: Renderer) {
    const dpr = window.devicePixelRatio || 1;
    for (const c of [this.el, this.dots]) { c.width = W * dpr; c.height = H * dpr; }
    this.el.className = "minimap";
    this.el.setAttribute("role", "img");
    this.el.setAttribute("aria-label", "Overview of the whole graph; click or drag to move the view, scroll to zoom");
    this.el.title = "Overview: click or drag to move the view, scroll to zoom (View → Overview map hides it)";
    const go = (ev: PointerEvent) => {
      const b = this.el.getBoundingClientRect();
      const [, , s] = r.getView();
      r.setView([(ev.clientX - b.left - PAD) / this.box.k + this.box.x0, (ev.clientY - b.top - PAD) / this.box.k + this.box.y0, s], 0);
    };
    this.el.addEventListener("pointerdown", (ev) => { ev.stopPropagation(); this.el.setPointerCapture(ev.pointerId); go(ev); });
    this.el.addEventListener("pointermove", (ev) => { if (this.el.hasPointerCapture(ev.pointerId)) go(ev); });
    this.el.addEventListener("wheel", (ev) => {
      ev.preventDefault(); ev.stopPropagation();
      const [cx, cy, s] = r.getView();
      r.setView([cx, cy, s * Math.pow(1.0015, -ev.deltaY)], 0);
    }, { passive: false });
    this.set(minimapOn());
  }

  get on() { return !!this.el.parentElement; }

  set(on: boolean) {
    localStorage.setItem("guess.minimap", on ? "1" : "0");
    clearInterval(this.timer);
    if (!on) { this.el.remove(); return; }
    this.host.appendChild(this.el);
    this.lastDots = 0;
    this.timer = window.setInterval(() => this.draw(), 100);
    this.draw();
  }

  private draw() {
    const now = performance.now();
    const nodes = [...this.r.nodes.values()].filter((n) => n.v);
    this.el.hidden = nodes.length === 0;
    if (!nodes.length) return;
    if (now - this.lastDots > 1000) this.drawDots(nodes, now);
    const key = this.r.cameraKey() + this.lastDots;
    if (key === this.lastKey) return;
    this.lastKey = key;
    const dpr = window.devicePixelRatio || 1;
    const g = this.el.getContext("2d")!;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, this.el.width, this.el.height);
    g.drawImage(this.dots, 0, 0);
    g.scale(dpr, dpr);
    const a = this.r.toWorld(0, 0), b = this.r.toWorld(this.host.clientWidth, this.host.clientHeight);
    const { x0, y0, k } = this.box;
    const x = (a.x - x0) * k + PAD, y = (a.y - y0) * k + PAD, w = (b.x - a.x) * k, h = (b.y - a.y) * k;
    g.lineWidth = 1.5;
    g.strokeStyle = getComputedStyle(this.el).getPropertyValue("--accent").trim() || "#ff1f6b";
    // the whole graph in view: no box (it would just frame the map)
    if (x > 0 || y > 0 || x + w < W || y + h < H) g.strokeRect(Math.max(1, x), Math.max(1, y), Math.min(W - 2, x + w) - Math.max(1, x), Math.min(H - 2, y + h) - Math.max(1, y));
  }

  private drawDots(nodes: { x: number; y: number; c: number }[], now: number) {
    this.lastDots = now;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of nodes) { x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x); y1 = Math.max(y1, n.y); }
    const k = Math.min((W - 2 * PAD) / Math.max(x1 - x0, 1e-9), (H - 2 * PAD) / Math.max(y1 - y0, 1e-9));
    // centre the drawing in the map
    this.box = { x0: x0 - ((W - 2 * PAD) / k - (x1 - x0)) / 2, y0: y0 - ((H - 2 * PAD) / k - (y1 - y0)) / 2, k };
    const dpr = window.devicePixelRatio || 1;
    const g = this.dots.getContext("2d")!;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, W, H);
    const d = nodes.length > 5000 ? 1 : nodes.length > 500 ? 1.5 : 2.5;
    g.globalAlpha = nodes.length > 20000 ? 0.5 : 0.85;
    for (const n of nodes) {
      g.fillStyle = `#${(n.c & 0xffffff).toString(16).padStart(6, "0")}`;
      g.fillRect((n.x - this.box.x0) * k + PAD - d / 2, (n.y - this.box.y0) * k + PAD - d / 2, d, d);
    }
  }
}
