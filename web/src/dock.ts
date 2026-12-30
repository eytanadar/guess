// Dock area: user widget panels (from the Python `ui` API) and linked charts.
import type { ChartMsg, PanelRec, TilesMsg, WidgetRec } from "./protocol";
import { ask, onClose } from "./dialog";
import { svgToPDF } from "./svgpdf";
import { toVegaLite } from "./vegalite";

export type ChartFormat = "svg" | "png" | "pdf" | "json";
import type { VegaChart, VegaMsg } from "./vegachart";

export type Item = ["n" | "e" | "h", number];

export interface DockHost {
  /** A widget event (click/change/slide/enter) for Python. */
  event(target: string, name: string, value: unknown): void;
  /** Hovering a chart mark: highlight its elements (null = clear). */
  hover(items: Item[] | null, title: string, lines: string[], ev: MouseEvent | null): void;
  /** Clicking a mark selects its elements (shift adds). */
  click(items: Item[], ev: MouseEvent, expr?: string): void;
  /** Right-clicking a mark: the element menu (on its query, when the chart knows one). */
  context(items: Item[], ev: MouseEvent, expr: string | undefined, title: string): void;
  /** Pointing at a line chart: the values there, and (with a query) the elements
   *  it stands for; ev null = left the chart. click: true when clicked. */
  lineAt(expr: string | null, title: string, lines: string[], ev: MouseEvent | null, click?: boolean): void;
  /** Altair charts: the elements a query gives now */
  resolve?(expr: string): Promise<Item[]>;
  /** run code in the console (a gallery frame that morphs to its state) */
  run?(code: string): void;
  /** Altair charts: a selection (brush) changed; null when cleared */
  brush?(expr: string | null): void;
  /** dark theme now? (Altair charts pick their theme when drawn) */
  dark?(): boolean;
  /** the graph's background color (0xRRGGBB): console pictures are drawn on it */
  graphBg?(): number;
  /** make a chart live or not; resolves with its state */
  live?(id: string, on: boolean): Promise<boolean>;
  /** View(name): put one of the page's own views (table, style, …) into el */
  mountView?(name: string, el: HTMLElement): void;
}

export type Region = "bottom" | "right" | "left";

/** A little Markdown, safely: headings, **bold**, *italics*, `code`, lists,
 *  [links](https://…) and paragraphs. Everything else is text. */
export function markdown(text: string): DocumentFragment {
  const f = document.createDocumentFragment();
  const inline = (s: string, into: HTMLElement) => {
    for (const part of s.split(/(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)\s]+\))/)) {
      if (!part) continue;
      let m: RegExpExecArray | null;
      if (part.startsWith("`") && part.endsWith("`") && part.length > 1) {
        const c = document.createElement("code"); c.textContent = part.slice(1, -1); into.append(c);
      } else if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        const b = document.createElement("strong"); b.textContent = part.slice(2, -2); into.append(b);
      } else if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
        const i = document.createElement("em"); i.textContent = part.slice(1, -1); into.append(i);
      } else if ((m = /^\[([^\]]+)\]\(guess:([ne])(\d+)\)$/.exec(part))) {
        // linkTo(node): a chip for a node or edge; pointing at it highlights the element (see the markdown widget)
        const c = document.createElement("span");
        c.className = "md-el";
        c.dataset.k = m[2];
        c.dataset.id = m[3];
        c.textContent = m[1];
        into.append(c);
      } else if ((m = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(part)) && /^https?:\/\//.test(m[2])) {
        const a = document.createElement("a"); a.textContent = m[1]; a.href = m[2]; a.target = "_blank"; a.rel = "noopener";
        into.append(a);
      } else if ((m = /^\[([^\]]+)\]\((\?app=[\w./-]+)\)$/.exec(part))) {
        // another app on this site (an explainer linking to a related one): opens here
        const a = document.createElement("a"); a.textContent = m[1]; a.href = new URL(m[2], location.href).href;   // this page, not <base>
        into.append(a);
      } else into.append(part);
    }
  };
  let list: HTMLElement | null = null;
  // a paragraph's (or list item's) lines are joined first, so **bold** and
  // *italics* may wrap onto the next line
  let para: string[] = [];
  let item: { el: HTMLElement; text: string[] } | null = null;
  const flush = () => {
    if (para.length) {
      const p = document.createElement("p");
      inline(para.join(" "), p);
      f.append(p);
      para = [];
    }
    if (item) {
      inline(item.text.join(" "), item.el);
      item = null;
    }
  };
  let table: HTMLTableElement | null = null;
  const cells = (line: string) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
  for (const block of text.replace(/\r/g, "").split(/\n\s*\n/)) {
    list = null;
    table = null;
    for (const line of block.split("\n")) {
      // a table: rows of | a | b |, the second row a separator like |---|---|
      if (/^\s*\|.*\|\s*$/.test(line)) {
        flush();
        if (/^\s*\|[\s:|-]+\|\s*$/.test(line) && table) continue;
        const head = !table;
        if (!table) { table = document.createElement("table"); table.className = "md-table"; f.append(table); }
        const tr = document.createElement("tr");
        for (const c of cells(line)) {
          const td = document.createElement(head ? "th" : "td");
          inline(c, td);
          tr.append(td);
        }
        table.append(tr);
        continue;
      }
      table = null;
      const h = /^(#{1,4})\s+(.*)$/.exec(line);
      const li = /^\s*(?:[-*]|\d+\.)\s+(.*)$/.exec(line);
      if (h) {
        flush();
        const el = document.createElement(`h${Math.min(6, h[1].length + 2)}`);
        inline(h[2], el); f.append(el); list = null;
      } else if (li) {
        flush();
        if (!list) { list = document.createElement(/^\s*\d/.test(line) ? "ol" : "ul"); f.append(list); }
        const el = document.createElement("li"); list.append(el);
        item = { el, text: [li[1]] };
      } else if (line.trim()) {
        if (item) item.text.push(line.trim());       // a list item continued on the next line
        else para.push(line.trim());
      }
    }
    flush();
    f.append(document.createComment("block"));
  }
  return f;
}

const SVG = "http://www.w3.org/2000/svg";
const hex = (c: number) => "#" + c.toString(16).padStart(6, "0");

// styles a chart takes from the page's CSS, written into an exported copy so it looks the same anywhere
const CHART_STYLE = ["fill", "fill-opacity", "stroke", "stroke-width", "stroke-opacity", "stroke-dasharray", "stroke-linecap",
  "opacity", "font-family", "font-size", "font-weight", "font-style", "text-anchor", "dominant-baseline", "display", "visibility"];

/** A chart (an SVG in the dock) as a file: the SVG with its styles inlined, or a PNG or PDF of it. */
export async function chartFile(svg: SVGSVGElement, fmt: "svg" | "png" | "pdf"): Promise<Blob> {
  const copy = svg.cloneNode(true) as SVGSVGElement;
  const from = [svg, ...svg.querySelectorAll("*")], to = [copy, ...copy.querySelectorAll("*")];
  from.forEach((el, k) => {
    const cs = getComputedStyle(el);
    to[k].setAttribute("style", CHART_STYLE.map((p) => `${p}:${cs.getPropertyValue(p)}`).join(";"));
    to[k].classList.remove("hot", "linked");
  });
  // the panel's background behind it (the first ancestor that has one)
  let bg = "#ffffff";
  for (let el: Element | null = svg; el; el = el.parentElement) {
    const c = getComputedStyle(el).backgroundColor;
    if (c && c !== "transparent" && !/rgba\(.*,\s*0\)$/.test(c)) { bg = c; break; }
  }
  // the frame: the chart's own, grown to take in whatever spills over it (tilted axis labels)
  const box = svg.getBoundingClientRect();
  const own = svg.viewBox.baseVal && svg.viewBox.baseVal.width ? svg.viewBox.baseVal : { x: 0, y: 0, width: box.width, height: box.height };
  const k = box.width / own.width || 1;                 // screen pixels per drawing unit
  const bb = svg.getBBox(), pad = 4 / k;
  const x0 = Math.min(own.x, bb.x - pad), y0 = Math.min(own.y, bb.y - pad);
  const x1 = Math.max(own.x + own.width, bb.x + bb.width + pad), y1 = Math.max(own.y + own.height, bb.y + bb.height + pad);
  const w = Math.round((x1 - x0) * k), h = Math.round((y1 - y0) * k);
  copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  copy.setAttribute("width", String(w));
  copy.setAttribute("height", String(h));
  copy.setAttribute("viewBox", `${x0} ${y0} ${x1 - x0} ${y1 - y0}`);
  copy.removeAttribute("preserveAspectRatio");
  const vb = copy.viewBox.baseVal;
  const back = document.createElementNS(SVG, "rect");
  for (const [k, v] of [["x", vb.x], ["y", vb.y], ["width", vb.width], ["height", vb.height]] as const) back.setAttribute(k, String(v));
  back.setAttribute("fill", bg);
  copy.insertBefore(back, copy.firstChild);
  if (fmt === "pdf") return svgToPDF(svg, { x0, y0, x1, y1, k }, bg);   // vector, from the chart on the page
  const text = new XMLSerializer().serializeToString(copy);
  if (fmt === "svg") return new Blob([text], { type: "image/svg+xml" });
  const img = new Image();
  img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(text)}`;
  await img.decode();
  const scale = 3;
  const cv = document.createElement("canvas");
  cv.width = w * scale;
  cv.height = h * scale;
  const cx = cv.getContext("2d")!;
  cx.scale(scale, scale);
  cx.drawImage(img, 0, 0, w, h);
  return new Promise((ok) => cv.toBlob((b) => ok(b!), "image/png"));
}

function download(blob: Blob, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

/** film strip changes: what came since the frame before, and ghosts of what went (as morph's colors) */
const NEW = "#30a46c", GONE = "#e5484d";

export class Dock {
  private panels = new Map<string, HTMLElement>();
  private widgets = new Map<string, HTMLElement>();
  /** chart id -> marks (each with the elements it stands for) */
  private marks = new Map<string, { el: Element; keys: Set<string> }[]>();
  /** each bar chart's standing range brush (first and last bar), kept across redraws */
  private brushes = new Map<string, [number, number]>();
  /** each scatter plot's standing box brush (x0, y0, x1, y1 in the chart's own units) */
  private boxes = new Map<string, [number, number, number, number]>();
  /** panels that want to know when they are closed (pinned cells, history) */
  private onClose = new Map<string, () => void>();
  /** Altair charts by panel id */
  private vegas = new Map<string, VegaChart>();
  private vegaReady = new Map<string, Promise<void>>();
  /** each chart panel's message, for Vega-Lite export */
  private sources = new Map<string, ChartMsg | VegaMsg>();

  constructor(private bottom: HTMLElement, private right: HTMLElement, private host: DockHost,
              private left: HTMLElement | null = null) {}

  // ---- panels ---------------------------------------------------------------------
  dockPanel(p: PanelRec) {
    const where: Region = p.props.position === "right" ? "right" : p.props.position === "left" && this.left ? "left" : "bottom";
    const body = this.frame(p.id, String(p.props.title ?? ""), where);
    const panel = this.panels.get(p.id)!;
    panel.classList.toggle("bare", Boolean(p.props.bare));
    // a panel moved to another region (ui.layout again)
    const region = this.regionEl(where);
    if (panel.parentElement !== region) region.append(panel);
    body.classList.toggle("vertical", Boolean(p.props.vertical));
    body.replaceChildren(...p.children.map((w) => this.widget(w)));
    this.layoutChanged();
  }

  /** A widget made outside a panel (toolbar, status bar). */
  makeWidget(w: { id: string; kind: string; props: Record<string, unknown>; children?: unknown[] }): HTMLElement {
    return this.widget(w as never);
  }

  private regionEl(where: Region): HTMLElement {
    return where === "right" ? this.right : where === "left" && this.left ? this.left : this.bottom;
  }

  close(id: string) {
    this.vegas.get(id)?.destroy();
    this.vegas.delete(id);
    this.panels.get(id)?.remove();
    this.panels.delete(id);
    this.marks.delete(id);
    this.layoutChanged();
    const done = this.onClose.get(id);
    this.onClose.delete(id);
    done?.();
  }

  /** The ● Live toggle in a chart's header (charts that know how they were made). */
  private liveButton(id: string, can: boolean, on: boolean) {
    const head = this.panels.get(id)?.querySelector("header");
    if (!head) return;
    let b = head.querySelector<HTMLButtonElement>(".panel-live");
    if (!can) {
      b?.remove();
      return;
    }
    if (!b) {
      b = document.createElement("button");
      b.className = "panel-live";
      b.textContent = "● Live";
      b.onclick = async () => {
        const want = b!.getAttribute("aria-pressed") !== "true";
        const state = this.host.live ? await this.host.live(id, want) : false;
        this.setLive(id, state);
      };
      head.append(b);                    // at the right; × and ▾ are at the left
    }
    this.setLive(id, on);
  }

  /** Show whether a chart is live (Python says when one stops). */
  setLive(id: string, on: boolean) {
    const b = this.panels.get(id)?.querySelector<HTMLButtonElement>(".panel-live");
    if (!b) return;
    b.setAttribute("aria-pressed", String(on));
    b.title = on ? "Live: recomputed after every change to the graph (click to stop)"
      : "Make this chart live: recompute it after every change to the graph";
  }

  /** A panel for the page's own use (a pinned cell, the history): its body. */
  pane(id: string, title: string, where: Region = "right", onClose?: () => void): HTMLElement {
    const body = this.frame(id, title, where);
    if (onClose) this.onClose.set(id, onClose);
    return body;
  }

  has(id: string) {
    return this.panels.has(id);
  }

  private frame(id: string, title: string, where: Region): HTMLElement {
    let panel = this.panels.get(id);
    if (!panel) {
      panel = document.createElement("section");
      panel.className = "panel";
      const head = document.createElement("header");
      const h = document.createElement("span");
      const x = document.createElement("button");
      x.className = "panel-close";
      x.textContent = "×";
      x.title = "Close";
      x.onclick = () => this.close(id);
      // fold to its title bar (and back); double-clicking the title does the same
      const f = document.createElement("button");
      f.className = "panel-fold";
      const sec = panel;
      const setFold = (on: boolean) => {
        sec.classList.toggle("folded", on);
        f.textContent = on ? "▸" : "▾";
        f.title = on ? "Expand" : "Collapse";
        f.setAttribute("aria-expanded", String(!on));
      };
      setFold(false);
      f.onclick = () => setFold(!sec.classList.contains("folded"));
      h.ondblclick = () => f.click();
      // close and fold first: a wide panel's right end can be out of view
      head.append(x, f, h);
      const body = document.createElement("div");
      body.className = "panel-body";
      panel.append(head, body);
      this.panels.set(id, panel);
      this.regionEl(where).append(panel);
    }
    panel.querySelector("header span")!.textContent = title;
    this.layoutChanged();
    return panel.querySelector(".panel-body") as HTMLElement;
  }

  private layoutChanged() {
    for (const r of [this.bottom, this.right, this.left]) {
      if (r) r.hidden = !r.querySelector(":scope > .panel");
    }
  }

  private widget(w: WidgetRec): HTMLElement {
    const p = w.props as Record<string, any>;
    let el: HTMLElement;
    const send = (name: string, value: unknown) => this.host.event(w.id, name, value);
    switch (w.kind) {
      case "label":
        el = document.createElement("span");
        el.className = "w-label";
        break;
      case "button": {
        const b = document.createElement("button");
        b.onclick = () => send("click", null);
        el = b;
        break;
      }
      case "slider": {
        el = document.createElement("label");
        el.className = "w-slider";
        const cap = document.createElement("span");
        const input = document.createElement("input");
        input.type = "range";
        const out = document.createElement("output");
        input.oninput = () => {
          out.textContent = sliderText(Number(input.value), Number(input.step));
          send("slide", Number(input.value));
        };
        input.onchange = () => send("change", Number(input.value));
        el.append(cap, input, out);
        break;
      }
      case "checkbox": {
        el = document.createElement("label");
        el.className = "w-check";
        const input = document.createElement("input");
        input.type = "checkbox";
        input.onchange = () => send("change", input.checked);
        el.append(input, document.createElement("span"));
        break;
      }
      case "dropdown": {
        el = document.createElement("label");
        el.className = "w-select";
        const sel = document.createElement("select");
        sel.onchange = () => send("change", sel.value);
        el.append(document.createElement("span"), sel);
        break;
      }
      case "textfield": {
        const input = document.createElement("input");
        input.type = "text";
        input.onkeydown = (ev) => {
          if (ev.key === "Enter") send("enter", input.value);
        };
        input.onchange = () => send("change", input.value);
        el = input;
        break;
      }
      case "markdown": {
        el = document.createElement("div");
        el.className = "w-markdown";
        // chips made by linkTo(): hover highlights their element in the graph, click selects it
        const item = (ev: Event): Item[] | null => {
          const t = (ev.target as HTMLElement).closest?.(".md-el") as HTMLElement | null;
          return t ? [[t.dataset.k as "n" | "e", Number(t.dataset.id)]] : null;
        };
        el.addEventListener("mouseover", (ev) => {
          const it = item(ev);
          if (it) this.host.hover(it, (ev.target as HTMLElement).textContent ?? "", [], ev as MouseEvent);
        });
        el.addEventListener("mouseout", (ev) => { if (item(ev)) this.host.hover(null, "", [], null); });
        el.addEventListener("click", (ev) => { const it = item(ev); if (it) this.host.click(it, ev as MouseEvent); });
        break;
      }
      case "chart":
        el = document.createElement("div");
        el.className = "w-chart";
        break;
      case "view":
        el = document.createElement("div");
        el.className = "w-view";
        queueMicrotask(() => this.host.mountView?.(String(p.name), el));
        break;
      case "row": case "column": {
        el = document.createElement("div");
        el.className = `w-${w.kind}`;
        el.append(...(w.children ?? []).map((c) => this.widget(c)));
        break;
      }
      case "group": {
        const d = document.createElement("details");
        d.className = "w-group";
        d.open = !p.collapsed;
        const sum = document.createElement("summary");
        const inner = document.createElement("div");
        inner.className = p.vertical === false ? "w-row" : "w-column";
        inner.append(...(w.children ?? []).map((c) => this.widget(c)));
        d.append(sum, inner);
        el = d;
        break;
      }
      case "tabs": {
        el = document.createElement("div");
        el.className = "w-tabs";
        const bar = document.createElement("div");
        bar.className = "w-tabbar";
        bar.setAttribute("role", "tablist");
        const pages = document.createElement("div");
        pages.className = "w-tabpages";
        const show = (title: string, tell: boolean) => {
          for (const b of bar.children) b.setAttribute("aria-selected", String((b as HTMLElement).dataset.title === title));
          for (const pg of pages.children) (pg as HTMLElement).hidden = (pg as HTMLElement).dataset.title !== title;
          if (tell) send("change", title);
        };
        for (const t of w.children ?? []) {
          const title = String(t.props.title ?? "");
          const b = document.createElement("button");
          b.setAttribute("role", "tab");
          b.textContent = title;
          b.dataset.title = title;
          b.onclick = () => show(title, true);
          bar.append(b);
          const page = this.widget(t);
          page.dataset.title = title;
          pages.append(page);
        }
        el.append(bar, pages);
        (el as any)._show = show;
        show(String(p.selected ?? w.children?.[0]?.props.title ?? ""), false);
        break;
      }
      case "story": {
        // scrollytelling: the steps run down the panel; the one crossing the middle of the
        // window is current (the rest fade) and Python hears about it, like a tab switch
        el = document.createElement("div");
        el.className = "w-story";
        el.tabIndex = 0;
        el.setAttribute("role", "region");
        el.setAttribute("aria-label", "Story: ↓ or j for the next step, ↑ or k for the previous one");
        const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (still) send("reducedMotion", true);
        const bar = document.createElement("div");
        bar.className = "w-story-bar";
        const where = document.createElement("span");
        where.setAttribute("role", "status");
        const keys = document.createElement("span");
        keys.className = "w-story-keys";
        keys.textContent = "↓ j next · ↑ k back";
        bar.append(where, keys);
        el.append(bar);
        const steps: HTMLElement[] = [];
        let current = "";
        let aim = -1;                                    // the step a key press is scrolling to, until a step is marked
        const mark = (title: string) => {
          current = title;
          aim = -1;
          const i = steps.findIndex((st) => st.dataset.title === title);
          steps.forEach((st, j) => {
            st.classList.toggle("current", j === i);
            j === i ? st.setAttribute("aria-current", "step") : st.removeAttribute("aria-current");
          });
          where.textContent = `Step ${i + 1} of ${steps.length}`;
        };
        // a deep link names the step by its title (#step=doubling): titles are short and stay put when
        // steps are added; the hash is URLSearchParams like main.ts's #s=…&app=1
        const link = (title: string) => {
          const h = new URLSearchParams(location.hash.slice(1));
          h.set("step", title);
          history.replaceState(history.state, "", "#" + h);
        };
        const scrollTo = (st: HTMLElement | undefined, smooth = true) =>
          st?.scrollIntoView({ behavior: smooth && !still ? "smooth" : "auto", block: "center" });
        const watch = new IntersectionObserver((entries) => {
          for (const e of entries) {
            const title = (e.target as HTMLElement).dataset.title ?? "";
            if (e.isIntersecting && title !== current) {
              mark(title);
              link(title);
              send("change", title);
            }
          }
        }, { rootMargin: "-50% 0px -50% 0px" });       // a line across the middle of the window
        // a faded step coming on screen draws its live charts once; they follow the graph only when current
        const peek = new IntersectionObserver((entries) => {
          for (const e of entries) {
            const title = (e.target as HTMLElement).dataset.title ?? "";
            if (e.isIntersecting && title !== current) send("peek", title);
          }
        });
        for (const t of w.children ?? []) {
          const step = this.widget(t);
          step.dataset.title = String(t.props.title ?? "");
          steps.push(step);
          el.append(step);
          watch.observe(step);
          peek.observe(step);
        }
        el.addEventListener("keydown", (e) => {
          if ((e.target as HTMLElement).closest("input, select, textarea, [contenteditable]")) return;
          const dir = ["ArrowDown", "PageDown", "j"].includes(e.key) ? 1 : ["ArrowUp", "PageUp", "k"].includes(e.key) ? -1 : 0;
          if (!dir || e.ctrlKey || e.metaKey || e.altKey) return;
          e.preventDefault();
          const from = aim >= 0 ? aim : steps.findIndex((st) => st.dataset.title === current);
          aim = Math.max(0, Math.min(steps.length - 1, from + dir));    // pressed twice quickly: two steps
          scrollTo(steps[aim]);
        });
        (el as any)._show = (title: string) => {
          mark(title);
          scrollTo(steps.find((st) => st.dataset.title === title));
        };
        mark(String(p.selected ?? w.children?.[0]?.props.title ?? ""));
        // on load, #step=<title> scrolls there before the first intersection check, which then runs its onEnter
        const linked = steps.find((st) => st.dataset.title === new URLSearchParams(location.hash.slice(1)).get("step"));
        if (linked) queueMicrotask(() => scrollTo(linked, false));
        break;
      }
      case "step": {
        el = document.createElement("section");
        el.className = p.vertical === false ? "w-step w-row" : "w-step w-column";
        el.append(...(w.children ?? []).map((c) => this.widget(c)));
        break;
      }
      case "tab": {
        el = document.createElement("div");
        el.className = p.vertical === false ? "w-tab w-row" : "w-tab w-column";
        el.setAttribute("role", "tabpanel");
        el.append(...(w.children ?? []).map((c) => this.widget(c)));
        break;
      }
      case "menuitem": {
        const b = document.createElement("button");
        b.onclick = () => send("click", null);
        el = b;
        break;
      }
      default:
        el = document.createElement("span");
    }
    el.dataset.kind = w.kind;
    this.widgets.set(w.id, el);
    this.update(w.id, p);
    return el;
  }

  update(id: string, props: Record<string, any>) {
    const el = this.widgets.get(id);
    if (!el) {
      const panel = this.panels.get(id);
      if (panel && "title" in props) panel.querySelector("header span")!.textContent = props.title;
      return;
    }
    const kind = el.dataset.kind;
    const input = el.querySelector("input, select") as HTMLInputElement | HTMLSelectElement | null;
    for (const [k, v] of Object.entries(props)) {
      if (k === "enabled") {
        (input ?? (el as HTMLButtonElement)).toggleAttribute("disabled", !v);
      } else if (kind === "label" && k === "text") {
        el.textContent = String(v);
      } else if (kind === "markdown" && k === "text") {
        el.replaceChildren(markdown(String(v)));
      } else if (kind === "chart" && k === "spec") {
        this.widgetChart(id, el, v as ChartMsg | VegaMsg | { type: "error"; text: string } | null);
      } else if (kind === "group" && k === "title") {
        el.querySelector("summary")!.textContent = String(v);
      } else if ((kind === "tabs" || kind === "story") && k === "selected" && v != null) {
        (el as any)._show?.(String(v), false);
      } else if (kind === "menuitem" && k === "text") {
        el.textContent = String(v);
      } else if (kind === "button" && k === "text") {
        el.textContent = String(v);
      } else if (kind === "slider") {
        const r = input as HTMLInputElement;
        if (k === "label") el.querySelector("span")!.textContent = String(v);
        else if (k === "value") {
          r.value = String(v);
          el.querySelector("output")!.textContent = sliderText(Number(v), Number(props.step ?? r.step));
        } else if (k === "min" || k === "max" || k === "step") r[k] = String(v);
      } else if (kind === "checkbox") {
        if (k === "text") el.querySelector("span")!.textContent = String(v);
        if (k === "checked") (input as HTMLInputElement).checked = Boolean(v);
      } else if (kind === "dropdown") {
        const sel = input as HTMLSelectElement;
        if (k === "label") el.querySelector("span")!.textContent = String(v);
        if (k === "options") {
          sel.replaceChildren(...(v as string[]).map((o) => new Option(o, o)));
        }
        if (k === "value") sel.value = String(v);
      } else if (kind === "textfield") {
        const t = el as HTMLInputElement;
        if (k === "value") t.value = String(v);
        if (k === "placeholder") t.placeholder = String(v);
      }
    }
    // a slider's value may arrive before its min/max: re-apply
    if (kind === "slider" && "value" in props) (input as HTMLInputElement).value = String(props.value);
  }

  // ---- charts ----------------------------------------------------------------------
  chart(c: ChartMsg) {
    const side = c.side === "bottom" ? "bottom" : "right";
    const body = this.frame(c.id, c.title, side);
    const panel = this.panels.get(c.id)!, region = this.regionEl(side);
    if (panel.parentElement !== region) { region.append(panel); this.layoutChanged(); }   // side changed
    this.liveButton(c.id, !!c.canLive, !!c.live);
    this.exportButton(c.id, c.title);
    this.sources.set(c.id, c);
    this.drawChart(c, body, c.id);
  }

  /** A chart panel's drawing (a built-in chart, or an Altair chart's SVG) as a file; null if there's none. */
  async exportChart(id: string, fmt: ChartFormat): Promise<Blob | null> {
    if (fmt === "json") {
      const m = this.sources.get(id);
      if (!m || !this.panels.has(id)) return null;
      const spec = "spec" in m ? m.spec : toVegaLite(m);
      return new Blob([JSON.stringify(spec, null, 2)], { type: "application/json" });
    }
    await this.vegaReady.get(id);                          // an Altair chart draws asynchronously
    const panel = this.panels.get(id);
    const svg = panel?.querySelector<SVGSVGElement>("svg.chart, .vega-body svg.marks");
    if (!panel || !svg) return null;
    panel.classList.remove("folded");                      // measuring needs it drawn
    return chartFile(svg, fmt);
  }

  /** ⤓ in a chart's header: save the chart as SVG, PNG or PDF. */
  private exportButton(id: string, title: string) {
    const head = this.panels.get(id)?.querySelector("header");
    if (!head || head.querySelector(".panel-export")) return;
    const b = document.createElement("button");
    b.className = "panel-export";
    b.textContent = "⤓";
    b.title = "Save this chart as an image: SVG, PNG or PDF";
    b.setAttribute("aria-haspopup", "menu");
    b.onclick = (ev) => {
      ev.stopPropagation();
      document.querySelector(".panel-export-menu")?.remove();
      const menu = document.createElement("div");
      menu.className = "panel-export-menu";
      menu.setAttribute("role", "menu");
      for (const fmt of ["svg", "png", "pdf", "json"] as const) {
        const item = document.createElement("button");
        item.setAttribute("role", "menuitem");
        item.textContent = { svg: "SVG (vector)", png: "PNG image", pdf: "PDF (vector)", json: "Vega-Lite JSON" }[fmt];
        item.onclick = async () => {
          menu.remove();
          const blob = await this.exportChart(id, fmt);
          if (blob) download(blob, `${title.replace(/[^\w.-]+/g, "_").replace(/^_|_$/g, "") || "chart"}.${fmt}`);
        };
        menu.append(item);
      }
      const r = b.getBoundingClientRect();
      menu.style.left = `${Math.max(4, r.right - 140)}px`;
      menu.style.top = `${r.bottom + 2}px`;
      document.body.append(menu);
      (menu.firstElementChild as HTMLElement).focus();
      setTimeout(() => document.addEventListener("click", () => menu.remove(), { once: true }));
    };
    const live = head.querySelector(".panel-live");
    if (live) live.before(b);
    else head.append(b);
  }

  /** The cluster viewer: a scrolling grid of small drawings, each scaled to fit its tile.
   *  Hovering a tile highlights what it stands for, clicking selects it; pointing at
   *  those elements elsewhere lights the tile up (as chart marks do). */
  tiles(t: TilesMsg) {
    const strip = t.side === "bottom";
    const body = this.frame(t.id, t.title, strip ? "bottom" : "right");
    const panel = this.panels.get(t.id)!;
    const region = this.regionEl(strip ? "bottom" : "right");
    if (panel.parentElement !== region) { region.append(panel); this.layoutChanged(); }   // side changed
    this.liveButton(t.id, !!t.canLive, !!t.live);
    body.classList.add("tiles-body");
    body.closest(".panel")?.classList.add("tiles-panel");
    body.closest(".panel")?.classList.toggle("tiles-strip", strip);
    const grid = document.createElement("div");
    grid.className = strip ? "tiles strip" : "tiles";
    if (t.columns) grid.style.gridTemplateColumns = `repeat(${t.columns}, minmax(0, 1fr))`;
    const marks: { el: Element; keys: Set<string> }[] = [];
    // drawing units per tile: wider tiles (fewer columns) get more, so dots keep their size on screen
    const S = t.columns ? Math.max(110, Math.round(260 / t.columns)) : 110;
    const muted = getComputedStyle(body).getPropertyValue("--muted").trim() || "#888";
    // shared: one frame around every tile's nodes, so a node sits in the same place in each; but
    // when the tiles' extents differ a lot (states from different layouts), each fits its own
    let all: [number, number, number, number] | null = null;
    if (t.shared) {
      const boxes = t.tiles.filter((tl) => tl.nodes.length).map((tl) => {
        const xs = tl.nodes.filter((_, i) => i % 4 === 0), ys = tl.nodes.filter((_, i) => i % 4 === 1);
        return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
      });
      if (boxes.length) {
        const u: [number, number, number, number] = [Math.min(...boxes.map((b) => b[0])), Math.max(...boxes.map((b) => b[1])),
          Math.min(...boxes.map((b) => b[2])), Math.max(...boxes.map((b) => b[3]))];
        // alike: most nodes the tiles share stay put (a network growing, a few nodes moved), not another layout
        const tol = 0.02 * Math.max(u[1] - u[0], u[3] - u[2]);
        const at = (tl: TilesMsg["tiles"][number]) => new Map((tl.nids ?? []).map((id, k) => [id, k]));
        const first = t.tiles[0], fk = at(first);
        const alike = t.tiles.every((tl) => {
          if (!tl.nids || !first.nids) return true;
          let same = 0, both = 0;
          tl.nids.forEach((id, k) => {
            const j = fk.get(id);
            if (j === undefined) return;
            both++;
            if (Math.abs(tl.nodes[4 * k] - first.nodes[4 * j]) <= tol && Math.abs(tl.nodes[4 * k + 1] - first.nodes[4 * j + 1]) <= tol) same++;
          });
          return !both || same >= 0.5 * both;
        });
        if (alike) all = u;
      }
    }
    this.lastTiles.set(t.id, t);
    const manage = t.id === "tiles:states";          // the state browser: Load, Rename, Delete on each
    for (const tile of t.tiles) {
      const fig = this.tileFigure(tile, S, !!t.images, all, muted, marks);
      if (manage && tile.state !== undefined) fig.append(this.stateButtons(tile.state));
      grid.append(fig);
    }
    if (!t.tiles.length) {
      const p = document.createElement("p");
      p.className = "tiles-empty";
      p.textContent = manage ? "No saved states yet. saveState(\"name\") saves one; they appear here as they are saved." : "Nothing to show.";
      body.replaceChildren(p);
    } else body.replaceChildren(grid);
    this.marks.set(t.id, marks);
  }

  private lastTiles = new Map<string, TilesMsg>();

  /** Draw a gallery again with new tiles (the state browser, after states change). */
  retile(id: string, tiles: TilesMsg["tiles"]) {
    const t = this.lastTiles.get(id);
    if (t && this.panels.has(id)) this.tiles({ ...t, tiles });
  }

  /** Load, Rename… and Delete under a state's frame (clicking the frame morphs to it). */
  private stateButtons(state: string): HTMLElement {
    const lit = JSON.stringify(state);
    const row = document.createElement("div");
    row.className = "tile-actions";
    const add = (label: string, title: string, act: () => void) => {
      const b = document.createElement("button");
      b.textContent = label;
      b.title = title;
      b.addEventListener("click", (ev) => { ev.stopPropagation(); act(); });
      b.addEventListener("keydown", (ev) => ev.stopPropagation());
      row.append(b);
    };
    add("Load", `loadState(${lit})`, () => this.host.run?.(`loadState(${lit})`));
    add("Rename…", "Rename this state", async () => {
      const v = (await ask({ title: `Rename state ${state}`, label: "New name", value: state }))?.trim();
      if (v && v !== state) this.host.run?.(`renameState(${lit}, ${JSON.stringify(v)})`);
    });
    add("Delete", "Delete this state (undo brings it back)", () => this.host.run?.(`deleteState(${lit})`));
    return row;
  }

  /** A picture in the console (saveState, snapshot): its tile, drawn as in the gallery.
   *  view: the graph view's corners [x0, x1, y0, y1] in graph units, to show only that region. */
  tilesInline(t: TilesMsg, el: HTMLElement, view?: [number, number, number, number]) {
    for (const [k, m] of this.marks) if (k.startsWith("snapshot:") && !m[0]?.el.isConnected) this.marks.delete(k);   // removed from the log
    const marks: { el: Element; keys: Set<string> }[] = [];
    const muted = getComputedStyle(el).getPropertyValue("--muted").trim() || "#888";
    // drawn at 4x so the picture stays sharp when shown larger (the HTML report)
    for (const tile of t.tiles) el.append(this.tileFigure(tile, 110, !!t.images, view ?? null, muted, marks, 4, !!view));
    this.marks.set(t.id, marks);
  }

  /** One tile: a small drawing of its nodes and edges, with its label and caption under it. */
  private tileFigure(tile: TilesMsg["tiles"][number], S: number, images: boolean, all: [number, number, number, number] | null,
                     muted: string, marks: { el: Element; keys: Set<string> }[], dpr = 2, view = false): HTMLElement {
    // view: `all` is the region to show, edge to edge in its own shape; what's outside is cut off
    const PAD = view ? 0 : 8;
    const fig = document.createElement("figure");
    fig.className = "tile";
    if (tile.state !== undefined) fig.dataset.state = tile.state;
    const n = tile.nodes.length / 4;
    const xs: number[] = [], ys: number[] = [], sz: number[] = [];
    for (let k = 0; k < n; k++) {
      xs.push(tile.nodes[4 * k]);
      ys.push(tile.nodes[4 * k + 1]);
      sz.push(tile.nodes[4 * k + 2]);
    }
    const [x0, x1, y0, y1] = all ?? [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const H = view ? Math.round(S * (y1 - y0) / Math.max(x1 - x0, 1e-9)) : S;
    const scale = Math.min((S - 2 * PAD) / Math.max(x1 - x0, 1e-9), (H - 2 * PAD) / Math.max(y1 - y0, 1e-9));
    const ox = (S - (x1 - x0) * scale) / 2, oy = (H - (y1 - y0) * scale) / 2;
    const px = (k: number) => (n === 1 && !all ? S / 2 : ox + (xs[k] - x0) * scale);
    const py = (k: number) => (n === 1 && !all ? S / 2 : oy + (ys[k] - y0) * scale);
    // dots shrink as a tile fills, and never take more than a few percent of it
    const mid = [...sz].sort((a, b) => a - b)[Math.floor(n / 2)] || 1;
    const base = Math.max(1, Math.min(3.2, 24 / Math.sqrt(n + 6))) * (S / 110) ** 0.5;
    const r = (k: number) => Math.max(0.8, Math.min(base * 1.6, base * Math.sqrt(sz[k] / mid)) * (tile.nodeScale ?? 1));
    const added = new Set(tile.added ?? []), addedE = new Set(tile.addedEdges ?? []);
    const ghosts = tile.ghosts ?? [];
    // in a view, only the nodes in it, and the edges that may cross it
    const inX = (v: number) => !view || (v >= x0 && v <= x1), inY = (v: number) => !view || (v >= y0 && v <= y1);
    const shown = (k: number) => inX(xs[k]) && inY(ys[k]);
    const crosses = (a: number, b: number) => !view || !(Math.max(xs[a], xs[b]) < x0 || Math.min(xs[a], xs[b]) > x1
      || Math.max(ys[a], ys[b]) < y0 || Math.min(ys[a], ys[b]) > y1);
    if (view) {
      let k = 0;
      for (let i = 0; i < n; i++) if (shown(i)) k++;
      tile.caption = `${k} node${k === 1 ? "" : "s"} in view`;
    }
    const gx = (v: number) => ox + (v - x0) * scale, gy = (v: number) => oy + (v - y0) * scale;
    // the classic default colors, drawn darker on a light graph as the renderer does (renderer.themeDefaults)
    // a console picture is drawn on the graph's background, so it looks as the graph did, on any page (the report)
    const bg = tile.ecolors ? this.host.graphBg?.() : undefined;
    const dark = bg !== undefined ? 0.299 * (bg >> 16) + 0.587 * ((bg >> 8) & 255) + 0.114 * (bg & 255) < 128 : this.host.dark?.() ?? true;
    const themed = (c: number, node: boolean) => dark ? c : c === (node ? 0x9ceefd : 0xfcd870) ? (node ? 0x2b8cbe : 0xb8860b) : c;
    // an edge's bends (tile.paths), in tile pixels; none: a straight line
    const bends = (k: number) => {
      const p = tile.paths?.[k / 2] ?? [];
      const out: [number, number][] = [];
      for (let i = 0; i + 1 < p.length; i += 2) out.push([gx(p[i]), gy(p[i + 1])]);
      return out;
    };
    const hullPts = (h: { points: number[] }) => {
      const out: [number, number][] = [];
      for (let i = 0; i + 1 < h.points.length; i += 2) out.push([gx(h.points[i]), gy(h.points[i + 1])]);
      return out;
    };
    let pic: Element;
    if (images) {
      // a picture (PNG) instead of an element per node and edge: much lighter for many or big clusters
      const cv = document.createElement("canvas");
      cv.width = S * dpr;
      cv.height = H * dpr;
      const cx = cv.getContext("2d")!;
      cx.scale(dpr, dpr);
      if (bg !== undefined) {
        cx.fillStyle = hex(bg);
        cx.fillRect(0, 0, S, H);
      }
      for (const h of tile.hulls ?? []) {       // outlines behind everything: a faint fill, a stroked edge
        const pts = hullPts(h);
        if (pts.length < 3) continue;
        cx.beginPath();
        pts.forEach(([x, y], i) => (i ? cx.lineTo(x, y) : cx.moveTo(x, y)));
        cx.closePath();
        cx.fillStyle = cx.strokeStyle = hex(h.color);
        cx.globalAlpha = 0.12;
        cx.fill();
        cx.globalAlpha = 0.8;
        cx.lineWidth = 1;
        cx.stroke();
      }
      cx.strokeStyle = muted;
      cx.globalAlpha = 0.55;
      cx.lineWidth = 0.7;
      cx.fillStyle = GONE;
      for (let k = 0; k < ghosts.length; k += 3) {
        cx.globalAlpha = 0.3;
        cx.beginPath();
        cx.arc(gx(ghosts[k]), gy(ghosts[k + 1]), base, 0, 2 * Math.PI);
        cx.fill();
      }
      cx.globalAlpha = 0.55;
      if (tile.ecolors) {                 // a console picture: each edge in its own color, as in the graph
        const faint = new Set(tile.faint ?? []);
        // edge galleries: thick lines, thinner as more of them are drawn (a 400-edge backbone is not a blob)
        const ew = tile.edgeWidth && Math.min(tile.edgeWidth, Math.max(0.8, 18 / Math.sqrt(tile.edges.length / 2 - faint.size || 1)));
        const order = [...Array(tile.edges.length / 2).keys()].sort((i, j) => +faint.has(j) - +faint.has(i));
        for (const i of order) {
          const k = 2 * i;
          if (!crosses(tile.edges[k], tile.edges[k + 1])) continue;
          cx.globalAlpha = faint.has(i) ? 0.12 : tile.faint || tile.edgeWidth ? 0.95 : 0.55;
          cx.lineWidth = faint.has(i) ? 0.6 : ew || (tile.faint ? 1.6 : 0.6);
          cx.strokeStyle = hex(themed(tile.ecolors[k / 2], false));
          cx.beginPath();
          cx.moveTo(px(tile.edges[k]), py(tile.edges[k]));
          for (const [x, y] of bends(k)) cx.lineTo(x, y);
          cx.lineTo(px(tile.edges[k + 1]), py(tile.edges[k + 1]));
          cx.stroke();
        }
      } else for (const fresh of [false, true]) {
        cx.strokeStyle = fresh ? NEW : muted;
        cx.lineWidth = fresh ? 1.2 : 0.7;
        cx.beginPath();
        for (let k = 0; k < tile.edges.length; k += 2) {
          if (addedE.has(k / 2) !== fresh || !crosses(tile.edges[k], tile.edges[k + 1])) continue;
          cx.moveTo(px(tile.edges[k]), py(tile.edges[k]));
          for (const [x, y] of bends(k)) cx.lineTo(x, y);
          cx.lineTo(px(tile.edges[k + 1]), py(tile.edges[k + 1]));
        }
        cx.stroke();
      }
      cx.globalAlpha = 1;
      for (let k = 0; k < n; k++) {
        if (!shown(k)) continue;
        cx.fillStyle = hex(tile.ecolors ? themed(tile.nodes[4 * k + 3], true) : tile.nodes[4 * k + 3]);
        cx.beginPath();
        cx.arc(px(k), py(k), r(k), 0, 2 * Math.PI);
        cx.fill();
        if (added.has(k)) {
          cx.strokeStyle = NEW;
          cx.lineWidth = 1.2;
          cx.stroke();
        }
      }
      const img = document.createElement("img");
      img.className = "tile-svg";
      img.alt = `${tile.label}: ${tile.caption ?? ""}`;
      img.src = cv.toDataURL("image/png");
      pic = img;
    } else {
      const svg = document.createElementNS(SVG, "svg");
      svg.setAttribute("viewBox", `0 0 ${S} ${H}`);
      svg.setAttribute("class", "tile-svg");
      if (bg !== undefined) svg.style.background = hex(bg);
      for (const h of tile.hulls ?? []) {
        const pts = hullPts(h);
        if (pts.length < 3) continue;
        const poly = document.createElementNS(SVG, "polygon");
        poly.setAttribute("points", pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" "));
        poly.setAttribute("class", "tile-hull");
        poly.setAttribute("fill", hex(h.color));
        poly.setAttribute("fill-opacity", "0.12");
        poly.setAttribute("stroke", hex(h.color));
        poly.setAttribute("stroke-opacity", "0.8");
        poly.setAttribute("stroke-width", "1");
        svg.append(poly);
      }
      for (let k = 0; k < ghosts.length; k += 3) {
        const c = document.createElementNS(SVG, "circle");
        c.setAttribute("cx", gx(ghosts[k]).toFixed(1));
        c.setAttribute("cy", gy(ghosts[k + 1]).toFixed(1));
        c.setAttribute("r", base.toFixed(1));
        c.setAttribute("class", "tile-ghost");
        svg.append(c);
      }
      const arcs = new Set<string>();
      for (let k = 0; k < tile.edges.length; k += 2) arcs.add(`${tile.edges[k]},${tile.edges[k + 1]}`);
      const faintE = new Set(tile.faint ?? []);
      const ewS = tile.edgeWidth && Math.min(tile.edgeWidth, Math.max(0.8, 18 / Math.sqrt(tile.edges.length / 2 - faintE.size || 1)));
      // faint edges (what a method left out) first, so the ones it kept are drawn over them
      const edgeOrder = [...Array(tile.edges.length / 2).keys()].sort((i, j) => +faintE.has(j) - +faintE.has(i));
      const fade = (s: SVGElement, k: number) => {
        if (!tile.faint && !tile.edgeWidth) return;
        s.style.opacity = faintE.has(k / 2) ? "0.15" : "1";
        if (!faintE.has(k / 2)) s.style.strokeWidth = String(ewS || 1.6);
      };
      for (const i of edgeOrder) {
        const k = 2 * i;
        const a = tile.edges[k], b = tile.edges[k + 1];
        if (!crosses(a, b)) continue;
        let x1 = px(a), y1 = py(a), x2 = px(b), y2 = py(b);
        const cls = addedE.has(k / 2) ? "tile-edge new" : "tile-edge";
        const bent = bends(k);
        if (bent.length) {                // a bundled / routed edge: a polyline through its bends, no arrowhead
          const pl = document.createElementNS(SVG, "polyline");
          pl.setAttribute("points", [[x1, y1], ...bent, [x2, y2]].map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" "));
          pl.setAttribute("class", cls);
          pl.setAttribute("fill", "none");
          if (tile.ecolors) pl.style.stroke = hex(themed(tile.ecolors[k / 2], false));
          fade(pl, k);
          svg.append(pl);
          continue;
        }
        const len = Math.hypot(x2 - x1, y2 - y1);
        if (tile.directed && len > 0) {
          // an arrowhead at the target; a mutual pair as two lines side by side
          const ux = (x2 - x1) / len, uy = (y2 - y1) / len;
          const off = arcs.has(`${b},${a}`) ? 2 : 0;
          x1 += -uy * off; y1 += ux * off; x2 += -uy * off; y2 += ux * off;
          const tx = x2 - ux * (r(b) + 0.5), ty = y2 - uy * (r(b) + 0.5), h = 4.5, w = 2;
          x2 = tx - ux * h; y2 = ty - uy * h;
          const head = document.createElementNS(SVG, "polygon");
          head.setAttribute("points", [[tx, ty], [x2 - uy * w, y2 + ux * w], [x2 + uy * w, y2 - ux * w]]
            .map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" "));
          head.setAttribute("class", `${cls} tile-arrow`);
          svg.append(head);
        }
        const line = document.createElementNS(SVG, "line");
        line.setAttribute("x1", x1.toFixed(1));
        line.setAttribute("y1", y1.toFixed(1));
        line.setAttribute("x2", x2.toFixed(1));
        line.setAttribute("y2", y2.toFixed(1));
        line.setAttribute("class", cls);
        if (tile.ecolors) line.style.stroke = hex(themed(tile.ecolors[k / 2], false));
        fade(line, k);
        svg.append(line);
      }
      for (let k = 0; k < n; k++) {
        if (!shown(k)) continue;
        const c = document.createElementNS(SVG, "circle");
        c.setAttribute("cx", px(k).toFixed(1));
        c.setAttribute("cy", py(k).toFixed(1));
        c.setAttribute("r", r(k).toFixed(1));
        c.setAttribute("fill", hex(tile.ecolors ? themed(tile.nodes[4 * k + 3], true) : tile.nodes[4 * k + 3]));
        if (added.has(k)) c.setAttribute("class", "new");
        svg.append(c);
        // a named node: lit when that node is highlighted anywhere (the same node in every frame)
        if (tile.nids) marks.push({ el: c, keys: new Set([`n${tile.nids[k]}`]) });
      }
      if (tile.nids) {
        // pointing at a node in the frame: the nearest one, within a few units
        const nids = tile.nids;
        svg.addEventListener("mousemove", (ev) => {
          const m = svg.getScreenCTM();
          if (!m) return;
          const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
          let best = -1, bd = 36;
          for (let k = 0; k < n; k++) {
            const d = (px(k) - p.x) ** 2 + (py(k) - p.y) ** 2;
            if (d < bd) { bd = d; best = k; }
          }
          if (best >= 0) this.host.hover([["n", nids[best]]], `${tile.label}`, [], ev);
          else this.host.hover(null, "", [], null);
        });
        svg.addEventListener("mouseleave", () => this.host.hover(null, "", [], null));
      }
      pic = svg;
    }
    const cap = document.createElement("figcaption");
    cap.append(Object.assign(document.createElement("b"), { textContent: tile.label }));
    if (tile.caption) cap.append(Object.assign(document.createElement("span"), { textContent: tile.caption }));
    fig.append(pic, cap);
    if (tile.code) {
      const code = tile.code;
      fig.dataset.code = code;
      fig.title = `Click: ${code}`;
      fig.tabIndex = 0;
      fig.setAttribute("role", "button");
      fig.setAttribute("aria-label", tile.aria ?? `Run ${code}`);
      // not from an earlier graph's picture in the console (its state belongs to that graph)
      const go = () => { if (!fig.closest(".stale")) this.host.run?.(fig.dataset.code!); };   // renameState changes it
      fig.addEventListener("click", go);
      fig.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); go(); }
      });
    } else if (tile.ids.length) {
      marks.push({ el: pic, keys: new Set(tile.ids.map(([k, id]) => k + id)) });
      const lines = tile.tip ?? (tile.caption ? [tile.caption] : []);
      fig.addEventListener("mouseenter", (ev) => this.host.hover(tile.ids as Item[], tile.label, lines, ev));
      fig.addEventListener("mouseleave", () => this.host.hover(null, "", [], null));
      fig.addEventListener("click", (ev) => this.host.click(tile.ids as Item[], ev, tile.q));
      fig.addEventListener("contextmenu", (ev) => {
        ev.preventDefault();
        this.host.context(tile.ids as Item[], ev, tile.q, tile.label);
      });
    } else {
      fig.classList.add("static");
      fig.title = [tile.label, ...(tile.tip ?? (tile.caption ? [tile.caption] : []))].join("\n");
    }
    return fig;
  }

  /** Draw a chart into body; key names its marks (the panel, or a Chart widget). */
  private drawChart(c: ChartMsg, body: HTMLElement, key: string) {
    body.classList.add("chart-body");
    if (c.kind === "matrix") {
      this.drawMatrix(c, body, key);
      return;
    }
    if (c.kind === "dendrogram") {
      this.drawDendrogram(c, body, key);
      return;
    }
    if (c.kind === "flow") {
      this.drawFlow(c, body, key);
      return;
    }
    // horizontal bars: a row per bar, so the chart grows with the number of rows
    const across = !!c.horizontal && (c.kind === "bar" || c.kind === "distrib");
    const rowH = across ? Math.max(1, Math.min(16, 560 / Math.max(c.items.length, 1))) : 0;
    const W = 300, H = across ? Math.max(120, 32 + c.items.length * rowH) : c.kind === "pie" ? 230 : c.kind === "chord" ? 270 : 190;
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("class", "chart");
    const marks: { el: SVGElement; keys: Set<string> }[] = [];
    const items = c.items;
    // plotHistogram(mark=): a dashed line at a value (in bins: bin i spans i..i+1) with its label
    const markLine = (x1: number, y1: number, x2: number, y2: number) => {
      if (!c.mark) return;
      const ln = document.createElementNS(SVG, "line");
      Object.entries({ x1, y1, x2, y2, stroke: "#E15759", "stroke-width": 1.5, "stroke-dasharray": "4 3" })
        .forEach(([k, v]) => ln.setAttribute(k, String(v)));
      const t = document.createElementNS(SVG, "text");
      const right = x1 === x2 && x1 < W * 0.7;           // a vertical line's label goes right of it if there's room
      t.setAttribute("x", String(x1 === x2 ? x1 + (right ? 3 : -3) : x2 - 2));
      t.setAttribute("y", String(x1 === x2 ? y1 + 9 : y1 - 3));
      t.setAttribute("class", "tick");
      t.setAttribute("fill", "#E15759");
      t.style.textAnchor = right ? "start" : "end";
      t.textContent = c.mark.label;
      svg.append(ln, t);
    };
    const add = (el: SVGElement, i: number) => {
      const it = items[i];
      el.setAttribute("fill", hex(it.color));
      el.classList.add("mark");
      const keys = new Set(it.ids.map(([k, id]) => k + id));
      marks.push({ el, keys });
      el.addEventListener("mouseenter", (ev) => {
        el.classList.add("hot");
        this.host.hover(it.ids as Item[], `${it.label}`, [`${c.ylabel}: ${fmt(it.value)}`], ev);
      });
      el.addEventListener("mousemove", (ev) => this.host.hover(it.ids as Item[], `${it.label}`, [`${c.ylabel}: ${fmt(it.value)}`], ev));
      el.addEventListener("mouseleave", () => {
        el.classList.remove("hot");
        this.host.hover(null, "", [], null);
      });
      if (it.ids.length) {
        el.addEventListener("click", (ev) => this.host.click(it.ids as Item[], ev, it.q));
        el.addEventListener("contextmenu", (ev) => {
          ev.preventDefault();
          this.host.context(it.ids as Item[], ev, it.q, it.label);
        });
      } else {
        el.style.cursor = "default";
      }
      svg.append(el);
    };
    if (c.kind === "line") {
      // the series key goes in rows above the plot, never over the data
      const keyPos: [number, number][] = [];
      const keyed = c.nokey ? [] : (c.series ?? []).filter((s) => !s.line && s.name);    // scatter reference lines have no key
      if (keyed.length > 1) {                                   // one series: the axis label says it
        let kx = 40, ky = 9;
        for (const s of keyed) {
          const w = s.name.length * 5.6 + 14;
          if (kx + w > W - 4 && kx > 40) { kx = 40; ky += 12; }
          keyPos.push([kx, ky]);
          kx += w;
        }
      }
      const keyRows = keyPos.length ? keyPos[keyPos.length - 1][1] / 12 + 0.25 : 0;
      const left = 40, bottom = 30, right = 8;
      const keyH = keyPos.length ? Math.round(6 + 12 * keyRows) : 0;
      const top = keyH + (c.ylabel ? 18 : 8);                 // room above the plot for the key, then the y label
      const pw = W - left - right, ph = H - top - bottom;
      const all = (c.series ?? []).flatMap((s) => s.points)
        .filter((p) => (!c.logX || p[0] > 0) && (!c.logY || p[1] > 0));
      const tx = c.logX ? Math.log10 : (v: number) => v, ty = c.logY ? Math.log10 : (v: number) => v;
      const txs = all.map((p) => tx(p[0])), tys = all.map((p) => ty(p[1]));
      let xmin = c.logX ? Math.min(...txs) : Math.min(0, ...txs), xmax = c.logX ? Math.max(...txs) : Math.max(1e-9, ...txs);
      let ymin = c.logY ? Math.min(...tys) : Math.min(0, ...tys), ymax = c.logY ? Math.max(...tys) : Math.max(1e-9, ...tys);
      // round outward to a 1-2-5 step, so the axis ends are round numbers
      const pad = (lo: number, hi: number): [number, number] => {
        const raw = ((hi - lo) || Math.abs(hi) || 1) / 5;
        const mag = Math.pow(10, Math.floor(Math.log10(raw)));
        const step = [1, 2, 5, 10].map((m) => m * mag).find((v) => v >= raw) ?? 10 * mag;
        const a = Math.floor(lo / step + 1e-9) * step, b = Math.ceil(hi / step - 1e-9) * step;
        const r = (v: number) => +v.toPrecision(12);
        return [r(a), r(b > a ? b : a + step)];
      };
      if (c.scatter && all.length) {
        // scatter plots fit the data rather than always including zero
        if (!c.logX) [xmin, xmax] = pad(Math.min(...txs), Math.max(...txs));
        if (!c.logY) [ymin, ymax] = pad(Math.min(...tys), Math.max(...tys));
      } else if (all.length) {
        // line charts: round numbers at the ends of both axes
        if (!c.logY && ymax > ymin) [ymin, ymax] = pad(ymin, ymax);
        if (!c.logX && xmax > xmin) [xmin, xmax] = pad(xmin, xmax);
      }
      if (!all.length) { xmin = 0; xmax = 1; ymin = 0; ymax = 1; }
      if (c.xRange) [xmin, xmax] = c.logX ? [Math.log10(c.xRange[0]), Math.log10(c.xRange[1])] : c.xRange;
      if (c.yRange) [ymin, ymax] = c.logY ? [Math.log10(c.yRange[0]), Math.log10(c.yRange[1])] : c.yRange;
      // a single point (or all at one value): give the axis a sensible span
      if (!c.logX && xmax - xmin < 1e-6) xmax = xmin + (Math.abs(xmin) || 1);
      if (!c.logY && ymax - ymin < 1e-6) ymax = ymin + (Math.abs(ymin) || 1);
      if (c.logX && xmax - xmin < 1) { xmin = Math.floor(xmin); xmax = Math.max(xmax, xmin + 1); }
      if (c.logY && ymax - ymin < 1) { ymin = Math.floor(ymin); ymax = Math.max(ymax, ymin + 1); }
      // X, Y take data values; XT, YT values already on the axis' scale
      const XT = (v: number) => left + (pw * (v - xmin)) / (xmax - xmin || 1);
      const YT = (v: number) => top + ph * (1 - (v - ymin) / (ymax - ymin || 1));
      const X = (v: number) => XT(tx(v)), Y = (v: number) => YT(ty(v));
      // fixed ranges (xrange=/yrange=) can leave points outside: clip them to the plot
      let clip = "";
      if (c.xRange || c.yRange) {
        clip = `clip${Math.random().toString(36).slice(2, 9)}`;
        const cp = document.createElementNS(SVG, "clipPath");
        cp.setAttribute("id", clip);
        const cr = document.createElementNS(SVG, "rect");
        cr.setAttribute("x", String(left - 4)); cr.setAttribute("y", String(top - 4));
        cr.setAttribute("width", String(pw + 8)); cr.setAttribute("height", String(ph + 8));
        cp.append(cr);
        svg.append(cp);
      }
      const clipped = (el: SVGElement) => { if (clip) el.setAttribute("clip-path", `url(#${clip})`); return el; };
      const axis = document.createElementNS(SVG, "path");
      axis.setAttribute("d", `M${left},${top} V${top + ph} H${W - right}`);
      axis.setAttribute("class", "axis");
      svg.append(axis);
      /** tick values (on the axis' own scale): the ends, or the powers of ten between them */
      const ticks = (lo: number, hi: number, log: boolean | undefined) => {
        if (!log) return [lo, hi];
        // powers of ten; with fewer than two of them, 1-2-5 steps
        for (const ms of [[1], [1, 2, 5], [1, 2, 3, 5, 7]]) {
          const out: number[] = [];
          for (let k = Math.floor(lo) - 1; k <= Math.ceil(hi); k++) {
            for (const m of ms) {
              const v = k + Math.log10(m);
              if (v >= lo - 1e-9 && v <= hi + 1e-9) out.push(v);
            }
          }
          if (out.length >= 2) return out.length > 7 ? out.filter((_, i) => i % Math.ceil(out.length / 7) === 0) : out;
        }
        return [lo, hi];
      };
      const label = (v: number, log: boolean | undefined) => {
        if (!log) return fmt(v);
        const x = +Math.pow(10, v).toPrecision(2);
        return x >= 1e4 || (x < 1e-3 && x > 0) ? x.toExponential(0) : String(x);
      };
      for (const v of ticks(ymin, ymax, c.logY)) {
        const t = document.createElementNS(SVG, "text");
        t.setAttribute("x", String(left - 4));
        t.setAttribute("y", String(YT(v) + 3));
        t.setAttribute("class", "tick");
        t.textContent = label(v, c.logY);
        svg.append(t);
      }
      for (const v of ticks(xmin, xmax, c.logX)) {
        const t = document.createElementNS(SVG, "text");
        t.setAttribute("x", String(XT(v)));
        if (XT(v) > W - right - 12) t.style.textAnchor = "end";      // the last label stays inside the chart
        t.setAttribute("y", String(top + ph + 11));
        t.setAttribute("class", "xtick");
        t.textContent = label(v, c.logX);
        svg.append(t);
      }
      if (c.logX || c.logY) {
        const note = document.createElementNS(SVG, "text");
        note.setAttribute("x", "2");
        note.setAttribute("y", String(H - 2));
        note.setAttribute("class", "tick");
        note.style.textAnchor = "start";
        note.textContent = c.logX && c.logY ? "log–log" : c.logX ? "log x" : "log y";
        svg.append(note);
      }
      const dots: { x: number; y: number; ids: Item[] }[] = [];
      if (c.scatter) {
        // one dot per element: pointing highlights it, clicking selects it
        for (const s of c.series ?? []) {
          if (s.line) {
            const ln = document.createElementNS(SVG, "polyline");
            ln.setAttribute("points", s.points.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(" "));
            ln.setAttribute("fill", "none");
            ln.setAttribute("stroke", hex(s.color));
            ln.setAttribute("stroke-dasharray", "4 3");
            ln.setAttribute("stroke-width", "1.2");
            svg.append(clipped(ln));
            continue;
          }
          const r = s.points.length > 400 ? 1.8 : s.points.length > 100 ? 2.5 : 3.2;
          s.points.forEach(([x, y], k) => {
            if ((c.logX && x <= 0) || (c.logY && y <= 0)) return;
            const dot = document.createElementNS(SVG, "circle");
            dot.setAttribute("cx", X(x).toFixed(1));
            dot.setAttribute("cy", Y(y).toFixed(1));
            dot.setAttribute("r", String(r));
            dot.setAttribute("fill", hex(s.colors?.[k] ?? s.color));
            dot.setAttribute("fill-opacity", "0.8");
            dot.setAttribute("stroke", "rgba(0,0,0,.35)");
            dot.setAttribute("stroke-width", "0.5");
            dot.classList.add("mark");
            const ids = (s.ids?.[k] ?? []) as Item[];
            const title = s.labels?.[k] ?? s.name;
            const lines = [`${c.xlabel}: ${fmt(x)}`, `${c.ylabel}: ${fmt(y)}`];
            dot.addEventListener("mouseenter", (ev) => {
              dot.classList.add("hot");
              dot.setAttribute("r", String(r * 1.8));
              this.host.hover(ids, title, lines, ev);
            });
            dot.addEventListener("mouseleave", () => {
              dot.classList.remove("hot");
              dot.setAttribute("r", String(r));
              this.host.hover(null, "", [], null);
            });
            if (ids.length) dot.addEventListener("click", (ev) => this.host.click(ids, ev));
            if (ids.length) marks.push({ el: dot, keys: new Set(ids.map(([kk, id]) => kk + id)) });
            svg.append(clipped(dot));
            dots.push({ x: X(x), y: Y(y), ids });
          });
        }
        this.boxBrush(svg, left, top, pw, ph, dots, key);
      }
      if (c.ylabel) {
        const yl = document.createElementNS(SVG, "text");
        yl.setAttribute("x", "2");
        yl.setAttribute("y", String(keyH + 11));
        yl.setAttribute("class", "tick");
        yl.style.textAnchor = "start";
        yl.textContent = c.ylabel;
        svg.append(yl);
      }
      (c.scatter ? [] : c.series ?? []).forEach((s, i) => {
        const pts = s.points.filter((p) => (!c.logX || p[0] > 0) && (!c.logY || p[1] > 0));
        const line = document.createElementNS(SVG, "polyline");
        line.setAttribute("points", pts.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(" "));
        line.setAttribute("fill", "none");
        line.setAttribute("stroke", hex(s.color));
        line.setAttribute("stroke-width", c.dots && !s.dash ? "1" : "1.8");
        if (c.dots && !s.dash) line.setAttribute("stroke-opacity", "0.5");
        if (s.dash) line.setAttribute("stroke-dasharray", "5 3");
        svg.append(clipped(line));
        if (s.of?.length) {
          // a line standing for elements: point at it (a wide invisible copy) to pick them out
          const its = s.of as Item[];
          const hit = line.cloneNode() as SVGPolylineElement;
          hit.setAttribute("stroke", "transparent");
          hit.setAttribute("stroke-width", "8");
          hit.setAttribute("stroke-opacity", "1");
          hit.classList.add("mark", "line-hit");
          hit.addEventListener("mouseenter", (ev) => { line.classList.add("hot"); this.host.hover(its, s.name, [], ev); });
          hit.addEventListener("mouseleave", () => { line.classList.remove("hot"); this.host.hover(null, "", [], null); });
          hit.addEventListener("click", (ev) => this.host.click(its, ev));
          marks.push({ el: line, keys: new Set(its.map(([kk, id]) => kk + id)) });
          svg.append(clipped(hit));
        }
        if ((c.dots || s.big) && !s.dash) {
          for (const [x, y] of pts) {
            const dot = document.createElementNS(SVG, "circle");
            dot.setAttribute("cx", X(x).toFixed(1));
            dot.setAttribute("cy", Y(y).toFixed(1));
            dot.setAttribute("r", s.big ? "5" : "2.2");
            if (s.big) { dot.setAttribute("stroke", "rgba(0,0,0,.6)"); dot.setAttribute("stroke-width", "1"); }
            dot.setAttribute("fill", hex(s.color));
            svg.append(clipped(dot));
          }
        }
      });
      keyed.forEach((s, i) => {
        if (!keyPos[i]) return;
        const [kx, ky] = keyPos[i];
        const sw = document.createElementNS(SVG, "rect");
        sw.setAttribute("x", String(kx));
        sw.setAttribute("y", String(ky - 6));
        sw.setAttribute("width", "8");
        sw.setAttribute("height", "3");
        sw.setAttribute("fill", hex(s.color));
        svg.append(sw);
        const key = document.createElementNS(SVG, "text");
        key.setAttribute("x", String(kx + 11));
        key.setAttribute("y", String(ky));
        key.setAttribute("class", "tick");
        key.style.textAnchor = "start";
        key.setAttribute("fill", hex(s.color));
        key.textContent = s.name;
        svg.append(key);
      });
      const xl = document.createElementNS(SVG, "text");
      xl.setAttribute("x", String(left + pw / 2));
      xl.setAttribute("y", String(H - 2));
      xl.setAttribute("class", "axis-label");
      xl.textContent = c.xlabel;
      svg.append(xl);
      // pointing: a guide at the nearest x, every series' value there, and
      // for charts that know their elements (spread), those elements in the graph
      const xs = [...new Set(all.map((p) => p[0]))].sort((a, b) => a - b);
      if (xs.length && !c.scatter) {
        const guide = document.createElementNS(SVG, "line");
        guide.setAttribute("class", "guide");
        guide.setAttribute("y1", String(top));
        guide.setAttribute("y2", String(top + ph));
        guide.style.display = "none";
        svg.append(guide);
        const hit = document.createElementNS(SVG, "rect");
        hit.setAttribute("x", String(left));
        hit.setAttribute("y", String(top));
        hit.setAttribute("width", String(pw));
        hit.setAttribute("height", String(ph));
        hit.setAttribute("class", "line-hit");
        svg.append(hit);
        const at = (ev: MouseEvent) => {
          const r = svg.getBoundingClientRect();
          const sx = ((ev.clientX - r.left) / r.width) * W;
          const v = xmin + ((sx - left) / pw) * (xmax - xmin);
          let best = xs[0];
          for (const x of xs) if (Math.abs(tx(x) - v) < Math.abs(tx(best) - v)) best = x;
          guide.setAttribute("x1", String(X(best)));
          guide.setAttribute("x2", String(X(best)));
          guide.style.display = "";
          const lines = (c.series ?? []).map((s) => {
            const p = s.points.find((q) => q[0] === best);
            return `${s.name}: ${p ? fmt(p[1]) : "–"}`;
          });
          return { x: best, title: `${c.xlabel} ${fmt(best)}`, lines };
        };
        const expr = (x: number) => (c.xq ? c.xq.split("{x}").join(String(x)) : null);
        hit.addEventListener("mousemove", (ev) => {
          const a = at(ev);
          this.host.lineAt(expr(a.x), a.title, a.lines, ev);
        });
        hit.addEventListener("mouseleave", () => {
          guide.style.display = "none";
          this.host.lineAt(null, "", [], null);
        });
        hit.addEventListener("click", (ev) => {
          const a = at(ev);
          if (c.xq) this.host.lineAt(expr(a.x), a.title, a.lines, ev, true);
        });
      }
    } else if (c.kind === "chord") {
      // groups as arcs round a ring, ribbons between them through the center (as d3-chord)
      const k = items.length, cx = W / 2, cy = H / 2, r = H / 2 - 26, ri = r - 9;
      const total = items.reduce((s, it) => s + Math.max(0, it.value), 0) || 1;
      const pad = k > 1 ? Math.min(0.04, Math.PI / k) : 0;
      const scale = (2 * Math.PI - pad * k) / total;
      const width = new Map<string, number>();               // "i,j" -> flow out of i toward j
      for (const ch of c.chords ?? []) {
        width.set(`${ch.a},${ch.b}`, ch.ab);
        if (ch.a !== ch.b) width.set(`${ch.b},${ch.a}`, ch.ba);
      }
      const sub = new Map<string, [number, number]>();       // "i,j" -> i's sub-arc for j
      const span: [number, number][] = [];
      let a = -Math.PI / 2;
      for (let i = 0; i < k; i++) {
        const a0 = a;
        for (let j = 0; j < k; j++) {
          const w = width.get(`${i},${j}`);
          if (w === undefined) continue;
          sub.set(`${i},${j}`, [a, a + w * scale]);           // zero-wide where nothing flows this way
          a += w * scale;
        }
        a = Math.max(a, a0 + Math.max(0, items[i].value) * scale);
        span.push([a0, a]);
        a += pad;
      }
      const pt = (t: number, rr = ri) => `${(cx + rr * Math.cos(t)).toFixed(2)},${(cy + rr * Math.sin(t)).toFixed(2)}`;
      const big = (t0: number, t1: number) => (t1 - t0 > Math.PI ? 1 : 0);
      for (const ch of c.chords ?? []) {
        const [s0, s1] = sub.get(`${ch.a},${ch.b}`)!;
        const t = ch.a === ch.b ? null : sub.get(`${ch.b},${ch.a}`)!;
        const d = t
          ? `M${pt(s0)} A${ri},${ri} 0 ${big(s0, s1)} 1 ${pt(s1)} Q${cx},${cy} ${pt(t[0])} A${ri},${ri} 0 ${big(t[0], t[1])} 1 ${pt(t[1])} Q${cx},${cy} ${pt(s0)} Z`
          : `M${pt(s0)} A${ri},${ri} 0 ${big(s0, s1)} 1 ${pt(s1)} Q${cx},${cy} ${pt(s0)} Z`;
        const path = document.createElementNS(SVG, "path");
        path.setAttribute("d", d);
        path.setAttribute("class", "ribbon");
        const A = items[ch.a], B = items[ch.b];
        path.setAttribute("fill", hex((ch.ab >= ch.ba ? A : B).color));
        if (c.directed && t) {
          // direction as a transparency gradient, 75% at the main source to 50% at its target (CHORDination)
          const [from, to] = ch.ab >= ch.ba ? [(s0 + s1) / 2, (t[0] + t[1]) / 2] : [(t[0] + t[1]) / 2, (s0 + s1) / 2];
          const gid = `chordg-${key.replace(/\W/g, "")}-${ch.a}-${ch.b}`;
          const grad = document.createElementNS(SVG, "linearGradient");
          grad.id = gid;
          grad.setAttribute("gradientUnits", "userSpaceOnUse");
          const [x1, y1] = pt(from).split(","), [x2, y2] = pt(to).split(",");
          grad.setAttribute("x1", x1); grad.setAttribute("y1", y1); grad.setAttribute("x2", x2); grad.setAttribute("y2", y2);
          for (const [off, op] of [["0", "0.75"], ["1", "0.5"]]) {
            const st = document.createElementNS(SVG, "stop");
            st.setAttribute("offset", off);
            st.setAttribute("stop-color", hex((ch.ab >= ch.ba ? A : B).color));
            st.setAttribute("stop-opacity", op);
            grad.append(st);
          }
          svg.append(grad);
          path.setAttribute("fill", `url(#${gid})`);
          path.classList.add("graded");
        }
        const lines = ch.a === ch.b ? [`inside: ${fmt(ch.ab)} ${c.ylabel}`]
          : [`${A.label} → ${B.label}: ${fmt(ch.ab)}`, `${B.label} → ${A.label}: ${fmt(ch.ba)}`];
        const title = ch.a === ch.b ? A.label : `${A.label} ↔ ${B.label}`;
        marks.push({ el: path, keys: new Set(ch.ids.map(([kk, id]) => kk + id)) });
        path.addEventListener("mouseenter", (ev) => { path.classList.add("hot"); this.host.hover(ch.ids as Item[], title, lines, ev); });
        path.addEventListener("mousemove", (ev) => this.host.hover(ch.ids as Item[], title, lines, ev));
        path.addEventListener("mouseleave", () => { path.classList.remove("hot"); this.host.hover(null, "", [], null); });
        path.addEventListener("click", (ev) => this.host.click(ch.ids as Item[], ev));
        svg.append(path);
      }
      items.forEach((it, i) => {
        const [a0, a1] = span[i];
        if (a1 <= a0) return;
        const mid = (a0 + a1) / 2;
        const path = document.createElementNS(SVG, "path");
        path.setAttribute("d", `M${pt(a0, r)} A${r},${r} 0 ${big(a0, a1)} 1 ${pt(a1, r)} L${pt(a1, ri + 2)} A${ri + 2},${ri + 2} 0 ${big(a0, a1)} 0 ${pt(a0, ri + 2)} Z`);
        path.style.setProperty("--dx", `${Math.cos(mid) * 4}px`);
        path.style.setProperty("--dy", `${Math.sin(mid) * 4}px`);
        add(path, i);
        if (a1 - a0 > 0.12) {
          const t = document.createElementNS(SVG, "text");
          t.setAttribute("x", String(cx + Math.cos(mid) * (r + 5)));
          t.setAttribute("y", String(cy + Math.sin(mid) * (r + 5)));
          t.setAttribute("class", "chord-label");
          t.setAttribute("text-anchor", Math.cos(mid) >= 0 ? "start" : "end");
          t.textContent = it.label;
          svg.append(t);
        }
      });
    } else if (c.kind === "pie") {
      const total = items.reduce((s, it) => s + Math.max(0, it.value), 0) || 1;
      const cx = W / 2, cy = H / 2, r = H / 2 - 12;
      let a0 = -Math.PI / 2;
      items.forEach((it, i) => {
        const a1 = a0 + (2 * Math.PI * Math.max(0, it.value)) / total;
        const path = document.createElementNS(SVG, "path");
        const mid = (a0 + a1) / 2;
        path.setAttribute("d", arc(cx, cy, r, a0, a1));
        path.style.setProperty("--dx", `${Math.cos(mid) * 8}px`);
        path.style.setProperty("--dy", `${Math.sin(mid) * 8}px`);
        path.setAttribute("stroke", "#fff");
        add(path, i);
        if (a1 - a0 > 0.25) {
          const t = document.createElementNS(SVG, "text");
          t.setAttribute("x", String(cx + Math.cos(mid) * r * 0.65));
          t.setAttribute("y", String(cy + Math.sin(mid) * r * 0.65));
          t.setAttribute("class", "pie-label");
          t.textContent = it.label;
          svg.append(t);
        }
        a0 = a1;
      });
    } else if (across) {
      const named = rowH >= 9;                              // room for a label on each row
      const longest = Math.max(1, ...items.map((it) => Math.min(it.label.length, 18)));
      const left = named ? Math.min(120, 10 + 5.4 * longest) : 10, top = 6, bottom = 26, right = 12;
      const pw = W - left - right, ph = items.length * rowH;
      const pos = items.map((it) => it.value).filter((v) => v > 0);
      const maxV = c.logY ? Math.max(1, ...pos) : Math.max(1e-9, ...items.map((it) => it.value));
      const minV = c.logY ? Math.min(...pos, maxV) / 2 : Math.min(0, ...items.map((it) => it.value));
      const x = c.logY
        ? (v: number) => left + pw * ((Math.log10(Math.max(v, minV)) - Math.log10(minV)) / (Math.log10(maxV) - Math.log10(minV) || 1))
        : (v: number) => left + pw * ((v - minV) / (maxV - minV || 1));
      const axis = document.createElementNS(SVG, "path");
      axis.setAttribute("d", `M${left},${top} V${top + ph} H${W - right}`);
      axis.setAttribute("class", "axis");
      svg.append(axis);
      for (const v of c.logY ? [Math.min(...pos, maxV), maxV] : [minV, maxV]) {
        const t = document.createElementNS(SVG, "text");
        t.setAttribute("x", String(x(v)));
        t.setAttribute("y", String(top + ph + 11));
        t.setAttribute("class", "tick");
        t.style.textAnchor = "middle";                 // .tick is right-aligned for the row labels
        t.textContent = fmt(v);
        svg.append(t);
      }
      items.forEach((it, i) => {
        const rect = document.createElementNS(SVG, "rect");
        const x0 = c.logY ? left : x(Math.max(0, minV)), x1 = c.logY && it.value <= 0 ? left : x(it.value);
        rect.setAttribute("y", String(top + i * rowH + (rowH > 3 ? rowH * 0.1 : 0)));
        rect.setAttribute("height", String(Math.max(rowH > 3 ? rowH * 0.8 : rowH, 0.5)));
        rect.setAttribute("x", String(Math.min(x0, x1)));
        rect.setAttribute("width", String(Math.max(Math.abs(x1 - x0), 0.5)));
        add(rect, i);
        if (named) {
          const t = document.createElementNS(SVG, "text");
          t.setAttribute("x", String(left - 4));
          t.setAttribute("y", String(top + (i + 0.5) * rowH + 3));
          t.setAttribute("class", "tick");
          t.textContent = it.label.length > 18 ? it.label.slice(0, 17) + "…" : it.label;
          svg.append(t);
        }
      });
      if (c.mark) markLine(left, top + c.mark.at * rowH, W - right, top + c.mark.at * rowH);
      const xl = document.createElementNS(SVG, "text");
      xl.setAttribute("x", String(left + pw / 2));
      xl.setAttribute("y", String(H - 3));
      xl.setAttribute("class", "axis-label");
      xl.textContent = c.ylabel || "";
      svg.append(xl);
    } else {
      const left = 34, bottom = c.kind === "distrib" ? 16 : 34, top = 8, right = 6;
      const pos = items.map((it) => it.value).filter((v) => v > 0);
      const maxV = c.logY ? Math.max(1, ...pos) : Math.max(1e-9, ...items.map((it) => it.value));
      // log axis: bars start a little below the smallest value so it still shows
      const minV = c.logY ? Math.min(...pos, maxV) / 2 : Math.min(0, ...items.map((it) => it.value));
      const pw = W - left - right, ph = H - top - bottom;
      const y = c.logY
        ? (v: number) => top + ph * (1 - (Math.log10(Math.max(v, minV)) - Math.log10(minV)) / (Math.log10(maxV) - Math.log10(minV) || 1))
        : (v: number) => top + ph * (1 - (v - minV) / (maxV - minV || 1));
      const bw = pw / Math.max(items.length, 1);
      const axis = document.createElementNS(SVG, "path");
      axis.setAttribute("d", `M${left},${top} V${top + ph} H${W - right}`);
      axis.setAttribute("class", "axis");
      svg.append(axis);
      for (const v of c.logY ? [Math.min(...pos, maxV), maxV] : [minV, maxV]) {
        const t = document.createElementNS(SVG, "text");
        t.setAttribute("x", String(left - 4));
        t.setAttribute("y", String(y(v) + 3));
        t.setAttribute("class", "tick");
        t.textContent = fmt(v);
        svg.append(t);
      }
      if (c.logY) {
        const note = document.createElementNS(SVG, "text");
        note.setAttribute("x", String(W - right));
        note.setAttribute("y", String(top + 9));
        note.setAttribute("class", "tick");
        note.textContent = "log scale";
        svg.append(note);
      }
      items.forEach((it, i) => {
        const rect = document.createElementNS(SVG, "rect");
        const y0 = c.logY ? top + ph : y(Math.max(0, minV)), y1 = c.logY && it.value <= 0 ? top + ph : y(it.value);
        rect.setAttribute("x", String(left + i * bw + (bw > 3 ? bw * 0.1 : 0)));
        rect.setAttribute("width", String(Math.max(bw > 3 ? bw * 0.8 : bw, 0.5)));
        rect.setAttribute("y", String(Math.min(y0, y1)));
        rect.setAttribute("height", String(Math.max(Math.abs(y0 - y1), 0.5)));
        add(rect, i);
        if (c.kind === "bar" && items.length <= 24) {
          const t = document.createElementNS(SVG, "text");
          const x = left + (i + 0.5) * bw;
          t.setAttribute("transform", `translate(${x},${top + ph + 4}) rotate(${items.length > 8 ? 40 : 0})`);
          t.setAttribute("class", items.length > 8 ? "xtick slanted" : "xtick");
          t.textContent = it.label.length > 12 ? it.label.slice(0, 11) + "…" : it.label;
          svg.append(t);
        }
      });
      if (c.mark) markLine(left + c.mark.at * bw, top, left + c.mark.at * bw, top + ph);
      const xl = document.createElementNS(SVG, "text");
      xl.setAttribute("x", String(left + pw / 2));
      xl.setAttribute("y", String(H - 2));
      xl.setAttribute("class", "axis-label");
      xl.textContent = c.kind === "distrib" ? c.xlabel : "";
      svg.append(xl);
      this.brush(svg, W, left, top, pw, ph, bw, items, c, key);
    }
    body.replaceChildren(svg);
    this.marks.set(key, marks);
  }

  /** showMatrix: one cell per edge (both ways when undirected), rows and columns in the given
   *  order, lines between groups; hovering a cell highlights its edge and nodes. */
  /** A dendrogram: leaves along the bottom, merges at their heights; every branch links to its nodes. */
  /** An alluvial chart: a bar per group per state, bands for the members that go from one to the next. */
  private drawFlow(c: ChartMsg, body: HTMLElement, key: string) {
    const cols = c.columns ?? [], flows = c.flows ?? [];
    const nc = Math.max(cols.length, 1);
    const wide = c.side === "bottom";      // under the graph: a full-width row
    body.closest(".panel")?.classList.toggle("flow-panel", wide);
    const W = wide ? Math.max(600, 120 * nc) : Math.max(300, 70 * nc), H = 210, left = 10, right = 10, top = 8, bottom = 22, bw = 8, gap = 3;
    const pw = W - left - right - bw, ph = H - top - bottom;
    const most = Math.max(1, ...cols.map((col) => col.groups.reduce((s, gp) => s + gp.size, 0)));
    const maxGroups = Math.max(1, ...cols.map((col) => col.groups.length));
    const k = (ph - gap * (maxGroups - 1)) / most;
    const X = (i: number) => left + (nc === 1 ? pw / 2 : (pw * i) / (nc - 1));
    // each group's top, and how much of it the bands out of / into it have used so far
    const y0 = cols.map((col) => {
      let y = top;
      return col.groups.map((gp) => { const at = y; y += gp.size * k + gap; return at; });
    });
    const outAt = y0.map((ys) => [...ys]), inAt = y0.map((ys) => [...ys]);
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("class", "chart flow");
    const marks: { el: SVGElement; keys: Set<string> }[] = [];
    const link = (el: SVGElement, ids: Item[], title: string, lines: string[]) => {
      el.classList.add("mark");
      marks.push({ el, keys: new Set(ids.map(([kd, id]) => kd + id)) });
      el.addEventListener("mouseenter", (ev) => { el.classList.add("hot"); this.host.hover(ids, title, lines, ev); });
      el.addEventListener("mouseleave", () => { el.classList.remove("hot"); this.host.hover(null, "", [], null); });
      el.addEventListener("click", (ev) => this.host.click(ids, ev));
    };
    // bands in the order of their ends, so they don't cross inside a bar
    const order = [...flows].sort((a, b) => a.from[0] - b.from[0] || a.from[1] - b.from[1] || a.to[1] - b.to[1]);
    const ins = new Map<typeof flows[number], number>();
    for (const f of [...flows].sort((a, b) => a.to[0] - b.to[0] || a.to[1] - b.to[1] || a.from[1] - b.from[1])) {
      const [ci, gi] = f.to;
      ins.set(f, inAt[ci][gi]);
      inAt[ci][gi] += f.size * k;
    }
    for (const f of order) {
      const [ca, ga] = f.from, [cb, gb] = f.to;
      const ya = outAt[ca][ga], yb = ins.get(f)!, h = f.size * k;
      outAt[ca][ga] += h;
      const xa = X(ca) + bw, xb = X(cb), xm = (xa + xb) / 2;
      const p = document.createElementNS(SVG, "path");
      p.setAttribute("d", `M${xa},${ya} C${xm},${ya} ${xm},${yb} ${xb},${yb} V${yb + h} C${xm},${yb + h} ${xm},${ya + h} ${xa},${ya + h} Z`);
      p.setAttribute("fill", hex(cols[ca].groups[ga].color));
      p.setAttribute("class", "flow-band");
      const a = cols[ca].groups[ga].label, b = cols[cb].groups[gb].label;
      link(p, f.ids as Item[], `${a} → ${b}`, [`${f.size} nodes, ${cols[ca].label} → ${cols[cb].label}`]);
      svg.append(p);
    }
    cols.forEach((col, ci) => {
      col.groups.forEach((gp, gi) => {
        const r = document.createElementNS(SVG, "rect");
        r.setAttribute("x", String(X(ci))); r.setAttribute("y", String(y0[ci][gi]));
        r.setAttribute("width", String(bw)); r.setAttribute("height", String(Math.max(0.5, gp.size * k)));
        r.setAttribute("fill", hex(gp.color));
        link(r, gp.ids as Item[], gp.label, [`${gp.size} nodes in ${col.label}`]);
        svg.append(r);
      });
      const t = document.createElementNS(SVG, "text");
      // the end columns' labels grow inwards so a long one (a field name) isn't cut off
      const edge = nc > 1 && ci === 0 ? "start" : nc > 1 && ci === nc - 1 ? "end" : "middle";
      t.setAttribute("x", String(edge === "start" ? X(ci) : edge === "end" ? X(ci) + bw : X(ci) + bw / 2));
      t.setAttribute("y", String(H - 8));
      t.setAttribute("class", "tick"); t.style.textAnchor = edge;
      t.textContent = col.label;
      svg.append(t);
    });
    body.replaceChildren(svg);
    this.marks.set(key, marks);
  }

  private drawDendrogram(c: ChartMsg, body: HTMLElement, key: string) {
    const leaves = c.leaves ?? [], clusters = c.clusters ?? [], groups = c.dgroups ?? [];
    const n = Math.max(leaves.length, 1);
    const named = n <= 50;
    const W = 300, left = 34, right = 8, top = 10, bottom = named ? 46 : 14;
    const H = 200;
    const pw = W - left - right, ph = H - top - bottom;
    const ymax = Math.max(1e-9, ...clusters.map((k) => k.y));
    const X = (x: number) => left + (n === 1 ? pw / 2 : (pw * x) / (n - 1));
    const Y = (y: number) => top + ph * (1 - y / ymax);
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("class", "chart dendrogram");
    const marks: { el: SVGElement; keys: Set<string> }[] = [];
    const items = (lo: number, hi: number): Item[] => leaves.slice(lo, hi + 1).map((l) => ["n", l.id] as Item);
    // the color of a branch: its cut group's, if it lies inside one below the cut
    const color = (lo: number, hi: number, y: number) => {
      const gp = groups.find(([a, b, , h]) => lo >= a && hi <= b && y <= h + 1e-9);
      return gp ? hex(gp[2]) : "var(--muted, #8a8a8a)";
    };
    const link = (el: SVGElement, lo: number, hi: number) => {
      const its = items(lo, hi);
      const title = hi > lo ? `${hi - lo + 1} nodes` : leaves[lo]?.label ?? "";
      el.classList.add("mark");
      marks.push({ el, keys: new Set(its.map(([k, id]) => k + id)) });
      el.addEventListener("mouseenter", (ev) => {
        el.classList.add("hot");
        this.host.hover(its, title, hi > lo ? [leaves.slice(lo, Math.min(hi + 1, lo + 6)).map((l) => l.label).join(", ") + (hi - lo > 5 ? ", …" : "")] : [], ev);
      });
      el.addEventListener("mouseleave", () => { el.classList.remove("hot"); this.host.hover(null, "", [], null); });
      el.addEventListener("click", (ev) => this.host.click(its, ev));
    };
    for (const k of clusters) {
      const col = color(k.lo, k.hi, k.y);
      const p = document.createElementNS(SVG, "path");
      p.setAttribute("d", `M${X(k.a[0])},${Y(k.a[1])} V${Y(k.y)} H${X(k.b[0])} V${Y(k.b[1])}`);
      p.setAttribute("fill", "none");
      p.setAttribute("stroke", col);
      p.setAttribute("stroke-width", "1.4");
      svg.append(p);
      // a wide, invisible bar along the merge to point at
      const hit = document.createElementNS(SVG, "rect");
      const x0 = Math.min(X(k.a[0]), X(k.b[0])), x1 = Math.max(X(k.a[0]), X(k.b[0]));
      hit.setAttribute("x", String(x0 - 2)); hit.setAttribute("y", String(Y(k.y) - 4));
      hit.setAttribute("width", String(Math.max(4, x1 - x0 + 4))); hit.setAttribute("height", "8");
      hit.setAttribute("fill", "transparent");
      link(hit, k.lo, k.hi);
      svg.append(hit);
    }
    // a dashed line at the cut
    if (groups.length > 1) {
      const top = Math.max(...groups.map((gp) => gp[3]));
      const above = clusters.filter((k) => k.y > top + 1e-9).map((k) => k.y);
      const yc = above.length ? (top + Math.min(...above)) / 2 : top;
      const l = document.createElementNS(SVG, "line");
      l.setAttribute("x1", String(left)); l.setAttribute("x2", String(W - right));
      l.setAttribute("y1", String(Y(yc))); l.setAttribute("y2", String(Y(yc)));
      l.setAttribute("stroke", "var(--accent, #e0457b)"); l.setAttribute("stroke-dasharray", "4 3");
      svg.append(l);
      const t = document.createElementNS(SVG, "text");
      t.setAttribute("x", String(left)); t.setAttribute("y", String(Y(yc) - 3));
      t.setAttribute("class", "tick"); t.style.textAnchor = "start";
      t.style.paintOrder = "stroke"; t.style.stroke = "var(--bg, #1b1b1d)"; t.style.strokeWidth = "3px";
      t.textContent = `${groups.length} groups`;
      svg.append(t);
    }
    leaves.forEach((l, i) => {
      const dot = document.createElementNS(SVG, "circle");
      dot.setAttribute("cx", String(X(i))); dot.setAttribute("cy", String(Y(0)));
      dot.setAttribute("r", n > 120 ? "1.2" : "2.2");
      dot.setAttribute("fill", color(i, i, 0));
      link(dot, i, i);
      svg.append(dot);
      if (named) {
        const t = document.createElementNS(SVG, "text");
        t.setAttribute("x", String(X(i))); t.setAttribute("y", String(Y(0) + 5));
        t.setAttribute("class", "tick");
        t.setAttribute("transform", `rotate(-60 ${X(i)} ${Y(0) + 5})`);
        t.style.textAnchor = "end";
        t.style.fontSize = `${Math.max(5, Math.min(9, pw / n))}px`;
        t.textContent = l.label.length > 10 ? l.label.slice(0, 9) + "…" : l.label;
        svg.append(t);
      }
    });
    const axis = document.createElementNS(SVG, "path");
    axis.setAttribute("d", `M${left - 4},${top} V${Y(0)}`);
    axis.setAttribute("class", "axis");
    svg.append(axis);
    for (const v of [0, ymax]) {
      const t = document.createElementNS(SVG, "text");
      t.setAttribute("x", String(left - 6)); t.setAttribute("y", String(Y(v) + 3));
      t.setAttribute("class", "tick");
      t.textContent = fmt(+v.toPrecision(3));
      svg.append(t);
    }
    body.append(svg);
    this.marks.set(key, marks);
  }

  private drawMatrix(c: ChartMsg, body: HTMLElement, key: string) {
    const rl = c.labels ?? [], rids = c.ids ?? [], cells = c.cells ?? [];
    const cl = c.clabels ?? rl, cids = c.cids ?? rids;
    const nr = Math.max(rl.length, 1), nc = Math.max(cl.length, 1);
    const named = Math.max(nr, nc) <= 40;
    const pad = named ? 46 : 6, W = 300;
    const step = (W - pad - 10) / Math.max(nr, nc);
    const wid = step * nc, hei = step * nr;
    const H = pad + hei + 4;
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("class", "chart matrix");
    const frame = document.createElementNS(SVG, "rect");
    frame.setAttribute("x", String(pad)); frame.setAttribute("y", String(pad));
    frame.setAttribute("width", String(wid)); frame.setAttribute("height", String(hei));
    frame.setAttribute("class", "matrix-frame");
    svg.append(frame);
    const line = (x1: number, y1: number, x2: number, y2: number) => {
      const l = document.createElementNS(SVG, "line");
      l.setAttribute("x1", String(x1)); l.setAttribute("y1", String(y1));
      l.setAttribute("x2", String(x2)); l.setAttribute("y2", String(y2));
      l.setAttribute("class", "matrix-group");
      svg.append(l);
    };
    const rg = c.groups, cg = c.cgroups ?? (c.clabels ? undefined : c.groups);
    if (rg) for (let i = 1; i < nr; i++) if (rg[i] !== rg[i - 1]) line(pad, pad + i * step, pad + wid, pad + i * step);
    if (cg) for (let j = 1; j < nc; j++) if (cg[j] !== cg[j - 1]) line(pad + j * step, pad, pad + j * step, pad + hei);
    const short = (t: string) => (t.length > 8 ? t.slice(0, 7) + "…" : t);
    // name labels as big as the rows allow (readable on small matrices)
    const labelPx = Math.max(5, Math.min(11, step * 0.55));
    if (named) {
      rl.forEach((t, i) => {
        const row = document.createElementNS(SVG, "text");
        row.setAttribute("x", String(pad - 3)); row.setAttribute("y", String(pad + (i + 0.5) * step));
        row.setAttribute("class", "tick matrix-row"); row.style.fontSize = `${labelPx}px`;
        row.textContent = short(t);
        svg.append(row);
      });
      cl.forEach((t, j) => {
        const col = document.createElementNS(SVG, "text");
        col.setAttribute("transform", `translate(${pad + (j + 0.5) * step},${pad - 3}) rotate(-90)`);
        col.setAttribute("class", "xtick matrix-col"); col.style.fontSize = `${labelPx}px`;
        col.textContent = short(t);
        svg.append(col);
      });
    }
    const max = Math.max(1e-9, ...cells.map((x) => Math.abs(x[2])));
    const shaded = c.weighted || cells.some((x) => x[2] !== 1);
    const numbers = !!c.numbers && Math.max(nr, nc) <= 30;
    const fontPx = Math.max(4, Math.min(11, step * 0.5));

    const marks: { el: SVGElement; keys: Set<string> }[] = [];
    for (const [r, k, v, eid] of cells) {

      const rect = document.createElementNS(SVG, "rect");
      rect.setAttribute("x", String(pad + k * step)); rect.setAttribute("y", String(pad + r * step));
      rect.setAttribute("width", String(Math.max(step, 0.6))); rect.setAttribute("height", String(Math.max(step, 0.6)));
      rect.setAttribute("class", "mark matrix-cell");
      rect.setAttribute("fill-opacity", String(shaded ? 0.25 + (0.75 * Math.abs(v)) / max : 1));
      const items: Item[] = [["e", eid], ["n", rids[r]], ["n", cids[k]]];
      const title = `${rl[r]} → ${cl[k]}`;
      const lines = [`value: ${fmt(v)}`];
      rect.addEventListener("mouseenter", (ev) => { rect.classList.add("hot"); this.host.hover(items, title, lines, ev); });
      rect.addEventListener("mousemove", (ev) => this.host.hover(items, title, lines, ev));
      rect.addEventListener("mouseleave", () => { rect.classList.remove("hot"); this.host.hover(null, "", [], null); });
      rect.addEventListener("click", (ev) => this.host.click(items, ev));
      rect.addEventListener("contextmenu", (ev) => { ev.preventDefault(); this.host.context(items, ev, undefined, title); });
      marks.push({ el: rect, keys: new Set([`e${eid}`]) });
      svg.append(rect);
    }
    if (numbers) {
      const valueAt = new Map(cells.map(([r, k, v]) => [`${r},${k}`, v]));
      for (let r = 0; r < nr; r++) {
        for (let k = 0; k < nc; k++) {
          const v = valueAt.get(`${r},${k}`) ?? 0;
          const t = document.createElementNS(SVG, "text");
          t.setAttribute("x", String(pad + (k + 0.5) * step));
          t.setAttribute("y", String(pad + (r + 0.5) * step));
          t.setAttribute("class", v ? "matrix-num on" : "matrix-num");
          t.style.fontSize = `${fontPx}px`;
          t.textContent = fmt(v);
          svg.append(t);
        }
      }
    }
    body.replaceChildren(svg);
    this.marks.set(key, marks);
  }

  /** Drag across bars to pick a range of them: while dragging, the graph shows
   *  their elements; letting go selects them (shift adds). The query is the
   *  bars' queries joined with |, when every bar has one. */
  /** A box brush on a scatter plot: drag to draw it, drag inside it to move it (the dots in it
   *  are selected on release), right-click it for the selection menu, double-click it to clear it. */
  private boxBrush(svg: SVGSVGElement, left: number, top: number, pw: number, ph: number,
                   dots: { x: number; y: number; ids: Item[] }[], key: string) {
    if (!dots.some((d) => d.ids.length)) return;
    type Box = [number, number, number, number];
    const rect = document.createElementNS(SVG, "rect");
    rect.setAttribute("class", "brush");
    rect.style.display = "none";
    svg.append(rect);
    const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
    const at = (ev: MouseEvent): [number, number] => {
      const pt = svg.createSVGPoint();
      pt.x = ev.clientX;
      pt.y = ev.clientY;
      const q = pt.matrixTransform(svg.getScreenCTM()!.inverse());
      return [q.x, q.y];
    };
    const inside = (b: Box, x: number, y: number) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3];
    const show = (b: Box) => {
      rect.setAttribute("x", String(b[0]));
      rect.setAttribute("y", String(b[1]));
      rect.setAttribute("width", String(Math.max(b[2] - b[0], 0.5)));
      rect.setAttribute("height", String(Math.max(b[3] - b[1], 0.5)));
      rect.style.display = "";
    };
    const picked = (b: Box) => {
      const hit = dots.filter((d) => inside(b, d.x, d.y));
      return { ids: hit.flatMap((d) => d.ids), title: `${hit.length} point${hit.length === 1 ? "" : "s"}` };
    };
    let sel: Box | null = this.boxes.get(key) ?? null;
    if (sel) show(sel);
    let start: [number, number] | null = null, cur: Box | null = null, grab: Box | null = null;
    let dragging = false, swallowClick = false;
    const box = (ev: MouseEvent): Box => {
      const [x, y] = at(ev);
      if (grab) {
        const w = grab[2] - grab[0], h = grab[3] - grab[1];
        const x0 = clamp(grab[0] + x - start![0], left, left + pw - w), y0 = clamp(grab[1] + y - start![1], top, top + ph - h);
        return [x0, y0, x0 + w, y0 + h];
      }
      const [cx, cy] = [clamp(x, left, left + pw), clamp(y, top, top + ph)];
      return [Math.min(start![0], cx), Math.min(start![1], cy), Math.max(start![0], cx), Math.max(start![1], cy)];
    };
    const move = (ev: MouseEvent) => {
      if (!start) return;
      const [x, y] = at(ev);
      if (!dragging && Math.hypot(x - start[0], y - start[1]) < 4) return;
      dragging = true;
      svg.classList.add("brushing");
      cur = box(ev);
      show(cur);
      const p = picked(cur);
      this.host.hover(p.ids, p.title, [], ev);
    };
    const up = (ev: MouseEvent) => {
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseup", up);
      if (!start) return;
      svg.classList.remove("brushing");
      if (dragging && cur) {
        sel = cur;
        this.boxes.set(key, sel);
        this.host.hover(null, "", [], null);
        this.host.click(picked(sel).ids, ev);
        swallowClick = true;          // the click that follows isn't a dot click
      }
      start = null;
      grab = null;
      dragging = false;
    };
    svg.addEventListener("mousedown", (ev) => {
      if (ev.button !== 0) return;
      const [x, y] = at(ev);
      if (x < left || x > left + pw || y < top || y > top + ph) return;
      start = [x, y];
      grab = sel && inside(sel, x, y) ? [...sel] as Box : null;
      dragging = false;
      swallowClick = false;
      ev.preventDefault();
      window.addEventListener("mousemove", move);
      window.addEventListener("mouseup", up);
    });
    svg.addEventListener("click", (ev) => {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopPropagation();
    }, true);
    svg.addEventListener("contextmenu", (ev) => {
      const [x, y] = at(ev);
      if (!sel || !inside(sel, x, y)) return;
      const p = picked(sel);
      if (!p.ids.length) return;
      ev.preventDefault();
      ev.stopPropagation();
      this.host.context(p.ids, ev, undefined, p.title);
    }, true);
    svg.addEventListener("dblclick", (ev) => {
      const [x, y] = at(ev);
      if (!sel || !inside(sel, x, y)) return;
      sel = null;
      this.boxes.delete(key);
      rect.style.display = "none";
      this.host.click([], ev);
    });
  }

  /** A range brush over the bars: drag to draw it, drag inside it to move it (the selection
   *  follows on release), right-click it for the selection menu, double-click it to clear it.
   *  It stays after the mouse is let go. */
  private brush(svg: SVGSVGElement, W: number, left: number, top: number, pw: number, ph: number, bw: number,
                items: ChartMsg["items"], c: ChartMsg, key: string) {
    if (items.length < 2 || !items.some((it) => it.ids.length)) return;
    const band = document.createElementNS(SVG, "rect");
    band.setAttribute("class", "brush");
    band.setAttribute("y", String(top));
    band.setAttribute("height", String(ph));
    band.style.display = "none";
    svg.append(band);
    const toX = (ev: MouseEvent) => {
      const r = svg.getBoundingClientRect();
      return ((ev.clientX - r.left) / r.width) * W;
    };
    const bar = (x: number) => Math.max(0, Math.min(items.length - 1, Math.floor((x - left) / bw)));
    const show = (lo: number, hi: number) => {
      band.setAttribute("x", String(left + lo * bw));
      band.setAttribute("width", String((hi - lo + 1) * bw));
      band.style.display = "";
    };
    let sel = this.brushes.get(key) ?? null;
    if (sel && sel[1] >= items.length) sel = null;
    if (sel) show(...sel);
    let start: number | null = null, dragging = false, swallowClick = false;
    let grab: [number, number] | null = null;      // moving the brush: where it was, and the bar grabbed
    const range = (ev: MouseEvent): [number, number] => {
      if (grab) {
        const span = grab[1] - grab[0];
        const lo = Math.max(0, Math.min(items.length - 1 - span, grab[0] + bar(toX(ev)) - bar(start!)));
        return [lo, lo + span];
      }
      const a = bar(start!), b = bar(toX(ev));
      return [Math.min(a, b), Math.max(a, b)];
    };
    const picked = (lo: number, hi: number) => {
      const chosen = items.slice(lo, hi + 1);
      const ids = chosen.flatMap((it) => it.ids) as Item[];
      const qs = chosen.filter((it) => it.ids.length).map((it) => it.q);
      const expr = qs.length && qs.every(Boolean) ? (qs.length === 1 ? qs[0] : qs.map((q) => `(${q})`).join(" | ")) : undefined;
      const total = chosen.reduce((t, it) => t + it.value, 0);
      const title = hi > lo ? `${chosen[0].label} … ${chosen[chosen.length - 1].label}` : chosen[0].label;
      return { ids, expr, title, lines: [`${hi - lo + 1} bars · ${c.ylabel}: ${fmt(total)}`] };
    };
    const move = (ev: MouseEvent) => {
      if (start === null) return;
      if (!dragging && Math.abs(toX(ev) - start) < 4) return;
      dragging = true;
      svg.classList.add("brushing");
      const [lo, hi] = range(ev);
      show(lo, hi);
      const p = picked(lo, hi);
      this.host.hover(p.ids, p.title, p.lines, ev);
    };
    const up = (ev: MouseEvent) => {
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseup", up);
      if (start === null) return;
      const was = dragging;
      dragging = false;
      svg.classList.remove("brushing");
      if (was) {
        sel = range(ev);
        this.brushes.set(key, sel);
        const p = picked(...sel);
        this.host.hover(null, "", [], null);
        if (p.ids.length) this.host.click(p.ids, ev, p.expr);
        swallowClick = true;          // the click that follows this mouseup isn't a bar click
      } else if (sel) {
        show(...sel);
      }
      start = null;
      grab = null;
    };
    svg.addEventListener("mousedown", (ev) => {
      if (ev.button !== 0) return;
      const x = toX(ev);
      if (x < left || x > left + pw) return;
      start = x;
      grab = sel && bar(x) >= sel[0] && bar(x) <= sel[1] ? [sel[0], sel[1]] : null;
      dragging = false;
      swallowClick = false;
      ev.preventDefault();
      window.addEventListener("mousemove", move);
      window.addEventListener("mouseup", up);
    });
    svg.addEventListener("click", (ev) => {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopPropagation();
    }, true);
    svg.addEventListener("contextmenu", (ev) => {   // inside the brush: the menu for all of it
      const b = bar(toX(ev));
      if (!sel || b < sel[0] || b > sel[1]) return;
      const p = picked(...sel);
      if (!p.ids.length) return;
      ev.preventDefault();
      ev.stopPropagation();
      this.host.context(p.ids, ev, p.expr, p.title);
    }, true);
    svg.addEventListener("dblclick", (ev) => {      // the band itself lets the mouse through
      const b = bar(toX(ev));
      if (!sel || b < sel[0] || b > sel[1]) return;
      sel = null;
      this.brushes.delete(key);
      band.style.display = "none";
      this.host.click([], ev);
    });
  }

  /** An Altair chart: drawn by Vega (loaded on first use); the same id redraws in place. */
  async vega(m: VegaMsg) {
    const body = this.frame(m.id, m.title, "right");
    this.liveButton(m.id, !!m.canLive, !!m.live);
    this.exportButton(m.id, m.title);
    this.expandButton(m.id, m.title);
    this.sources.set(m.id, m);
    const done = this.drawVega(m, body, m.id, { actions: false });     // the panel's ⤓ button downloads it
    this.vegaReady.set(m.id, done);
    await done;
  }

  /** A built-in chart drawn in the console (x >> barchart): its title, then the chart, linked as in the dock. */
  chartInline(c: ChartMsg, el: HTMLElement) {
    this.widgetChart(c.id, el, c);
  }

  /** An Altair chart drawn in the console (chart >> inline): the same chart and links as a dock panel. */
  vegaInline(m: VegaMsg, el: HTMLElement) {
    void this.drawVega(m, el, m.id);
  }

  /** ⤢ in a chart panel's header: the same chart, larger, in a dialog (still linked to the graph). */
  private expandButton(id: string, title: string) {
    const head = this.panels.get(id)?.querySelector("header");
    if (!head || head.querySelector(".panel-expand")) return;
    const b = document.createElement("button");
    b.className = "panel-export panel-expand";
    b.textContent = "⤢";
    b.title = "Open this chart larger";
    b.onclick = (ev) => {
      ev.stopPropagation();
      const m = this.sources.get(id);
      if (m) this.chartDialog(m as VegaMsg, title);
    };
    head.querySelector(".panel-export")?.before(b);
  }

  private chartDialog(m: VegaMsg, title: string) {
    const dlg = document.createElement("dialog");
    dlg.className = "ask-dialog chart-dialog";
    const h = document.createElement("h3");
    h.textContent = title;
    const body = document.createElement("div");
    body.className = "chart-dialog-body";
    const actions = document.createElement("div");
    actions.className = "ask-actions";
    const close = document.createElement("button");
    close.type = "button";
    close.className = "primary";
    close.textContent = "Close";
    close.onclick = () => dlg.close();
    actions.append(close);
    dlg.append(h, body, actions);
    document.body.append(dlg);
    const key = `big:${m.id}`;
    onClose(dlg, () => {
      this.vegas.get(key)?.destroy();
      this.vegas.delete(key);
    });
    dlg.showModal();
    close.focus();
    void this.drawVega(m, body, key, { actions: false, scale: 1.6 });
  }

  private async drawVega(m: VegaMsg, body: HTMLElement, key: string, opts: { actions?: boolean; scale?: number } = {}) {
    body.classList.add("vega-body");
    this.vegas.get(key)?.destroy();
    this.vegas.delete(key);
    const holder = document.createElement("div");
    body.replaceChildren(holder);
    const h = this.host;
    const resolve = (expr: string) => (h.resolve ? h.resolve(expr) : Promise.resolve([] as Item[]));
    try {
      const { renderVega } = await import("./vegachart");
      const chart = await renderVega(holder, m, {
        hover: (items, _expr, title, lines, ev) => h.hover(items && items.length ? items : null, title, lines, ev),
        click: (items, expr, ev) => {
          if (items.length) h.click(items, ev, expr ?? undefined);
        },
        context: (items, expr, title, ev) => h.context(items, ev, expr ?? undefined, title),
        brush: (expr) => h.brush?.(expr),
        resolve,
      }, h.dark?.() ?? false, opts);
      if (body.firstChild === holder) this.vegas.set(key, chart);
      else chart.destroy();
    } catch (e) {
      const err = document.createElement("div");
      err.className = "vega-error";
      err.textContent = `Couldn't draw this chart: ${String(e).split("\n")[0]}`;
      body.replaceChildren(err);
    }
  }

  /** A Chart widget's chart: the title above, drawn like a dock chart. */
  private widgetChart(id: string, el: HTMLElement, spec: ChartMsg | VegaMsg | { type: "error"; text: string } | null) {
    this.vegas.get(id)?.destroy();
    this.vegas.delete(id);
    this.marks.delete(id);
    el.replaceChildren();
    if (!spec) {
      // nothing to show yet (the function made no chart): take no room
      el.classList.add("w-chart-empty");
      return;
    }
    el.classList.remove("w-chart-empty");
    const type = (spec as { type?: string }).type;
    if (type === "error") {
      el.textContent = `⚠ ${(spec as { text: string }).text}`;
      el.classList.add("w-chart-empty");
      return;
    }
    const title = document.createElement("div");
    title.className = "w-chart-title";
    title.textContent = (spec as ChartMsg).title;
    const body = document.createElement("div");
    el.append(title, body);
    if (type === "vega") void this.drawVega(spec as VegaMsg, body, id);
    else this.drawChart(spec as ChartMsg, body, id);
  }

  /** Highlight marks whose elements intersect the given ones (from graph/console hover). */
  /** The chart marks lit now and the highlighted elements each holds (for hover lines). */
  tetherSources(items: Item[]): { el: Element; items: Item[] }[] {
    const out: { el: Element; items: Item[] }[] = [];
    for (const marks of this.marks.values()) {
      for (const m of marks) {
        if (!m.el.classList.contains("hot") && !m.el.classList.contains("linked")) continue;
        const mine = items.filter(([k, id]) => m.keys.has(k + id));
        if (mine.length) out.push({ el: m.el, items: mine });
      }
    }
    return out;
  }

  highlight(items: Item[] | null) {
    for (const v of this.vegas.values()) v.highlight(items);
    const keys = new Set((items ?? []).map(([k, id]) => k + id));
    for (const marks of this.marks.values()) {
      for (const m of marks) {
        let hit = false;
        if (keys.size) for (const k of keys) if (m.keys.has(k)) { hit = true; break; }
        m.el.classList.toggle("linked", hit);
      }
    }
  }
}

function arc(cx: number, cy: number, r: number, a0: number, a1: number) {
  if (a1 - a0 >= 2 * Math.PI - 1e-6) {
    return `M${cx - r},${cy} a${r},${r} 0 1,0 ${2 * r},0 a${r},${r} 0 1,0 ${-2 * r},0`;
  }
  const x0 = cx + r * Math.cos(a0), y0 = cy + r * Math.sin(a0);
  const x1 = cx + r * Math.cos(a1), y1 = cy + r * Math.sin(a1);
  return `M${cx},${cy} L${x0},${y0} A${r},${r} 0 ${a1 - a0 > Math.PI ? 1 : 0},1 ${x1},${y1} Z`;
}

/** A slider's readout: as many decimals as its step has (0.05 -> 2), so values set from code don't show float noise. */
function sliderText(v: number, step: number): string {
  const d = step > 0 && isFinite(step) ? Math.min(6, Math.max(0, -Math.floor(Math.log10(step) + 1e-9))) : 3;
  const dec = step > 0 && !Number.isInteger(+(step * 10 ** d).toFixed(6)) ? d + 1 : d;
  return v.toFixed(dec);
}

function fmt(v: number) {
  return Number.isInteger(v) ? String(v) : String(+v.toPrecision(4));   // 0.05, not 0.05000
}
