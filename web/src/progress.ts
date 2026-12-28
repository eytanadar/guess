// The progress ring beside a running console cell (docs/archive/PROGRESS_PLAN.md): elapsed time,
// the fraction a command reports (Python's progress()), or an estimate from earlier runs.

export type RingMsg =
  | { type: "progress"; frac: number; label: string | null; done: number; total: number }
  | { type: "at"; line: number }
  | { type: "cellStart"; n: number; m: number; igraph: boolean };

const SHOW_AFTER = 0.5;            // s: quick commands never show a ring
const R = 5, C = 2 * Math.PI * R;  // the ring's radius and circumference (12 px box)
const KEEP = 8;                    // run times kept per command
const STORE = "guess.runTimes";

/** t = a · size^b by least squares on the logs (b clamped to 0.5–3; one run, or runs at a
 *  single size: b = 1, so the time scales linearly). points: [size, seconds]. */
export function fitRuntime(points: [number, number][], size: number): number | null {
  if (!points.length) return null;
  const xs = points.map(([s]) => Math.log(s + 1)), ys = points.map(([, t]) => Math.log(t));
  const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
  const mx = mean(xs), my = mean(ys);
  const sxx = xs.reduce((a, x) => a + (x - mx) ** 2, 0);
  const b = sxx > 1e-6 ? Math.min(3, Math.max(0.5, xs.reduce((a, x, i) => a + (x - mx) * (ys[i] - my), 0) / sxx)) : 1;
  return Math.exp(my + b * (Math.log(size + 1) - mx));
}

function loadTimes(): Record<string, [number, number][]> {
  try {
    return JSON.parse(localStorage.getItem(STORE) || "{}");
  } catch {
    return {};
  }
}

/** The command a line runs ("x = louvainClusters(...)" -> louvainClusters); none for for/if/def lines. */
function commandOf(line: string): string | null {
  if (/^\s*(for|while|if|elif|else|def|class|with|try|except|finally|async)\b/.test(line)) return null;
  return /^\s*(?:[\w.]+\s*=\s*)?([A-Za-z_]\w*)\s*\(/.exec(line)?.[1] ?? null;
}

const secs = (s: number) => (s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);

export class Ring {
  private btn: HTMLButtonElement | null = null;
  private bar!: SVGSVGElement;
  private arc!: SVGCircleElement;
  private t0 = performance.now();
  private lineT0 = this.t0;
  private line = 1;
  private report: Extract<RingMsg, { type: "progress" }> | null = null;
  private size = 0;
  private igraph = false;
  /** lines that ran, with their seconds, for the history (a line seen twice ran in a loop: not kept) */
  private ran: [number, number][] = [];
  /** the running line's earlier run times */
  private past: [number, number][] | null = null;
  private timer: number;
  private lines: string[];

  constructor(private root: HTMLElement, code: string, private stop: () => void, private lineTimes: boolean) {
    this.lines = code.split("\n");
    this.timer = window.setInterval(() => this.tick(), 200);
  }

  msg(m: RingMsg) {
    const now = performance.now();
    if (m.type === "cellStart") {
      this.size = m.n + m.m;
      this.igraph = m.igraph;
    } else if (m.type === "progress") {
      this.report = m;
    } else if (m.line !== this.line) {
      this.finishLine(now);
      this.line = m.line;
      this.lineT0 = now;
      this.report = null;
      this.past = null;
      this.place();
    }
    this.tick();
  }

  private finishLine(now: number) {
    const s = (now - this.lineT0) / 1000;
    if (this.ran.some(([k]) => k === this.line)) this.ran.push([this.line, 0]);   // ran in a loop: not kept
    else this.ran.push([this.line, s]);
    if (this.lineTimes && s >= 0.1 && this.lines.length > 1 && this.ran.filter(([k]) => k === this.line).length === 1) {
      const t = document.createElement("span");
      t.className = "line-time";
      t.textContent = s < 10 ? `${s.toFixed(1)} s` : secs(s);
      t.style.top = `${this.offset(this.line)}px`;
      this.root.querySelector(".cell-head")?.append(t);
    }
  }

  /** The command finished (ok: it worked, so its times go into the history) or stopped. */
  end(ok: boolean) {
    clearInterval(this.timer);
    this.finishLine(performance.now());
    this.btn?.remove();
    this.root.querySelector(".cell-menu")?.classList.remove("ringed");
    if (!ok) return;
    const store = loadTimes();
    for (const [k, s] of this.ran) {
      const cmd = commandOf(this.lines[k - 1] ?? "");
      if (!cmd || s < 0.1 || this.ran.filter(([j]) => j === k).length > 1) continue;
      const key = `${cmd}|${this.igraph ? 1 : 0}`;
      store[key] = [...(store[key] ?? []), [this.size, s] as [number, number]].slice(-KEEP);
    }
    try {
      localStorage.setItem(STORE, JSON.stringify(store));
    } catch {
      /* storage unavailable */
    }
  }

  /** px from the top of the cell's head to line k of its code (0 when folded or one line) */
  private offset(k: number): number {
    const line = this.root.querySelectorAll(".cell-code .code-line")[k - 1];
    const head = this.root.querySelector(".cell-head");
    if (!line || !head || this.root.classList.contains("minimized")) return 0;
    const r = line.getBoundingClientRect();
    return r.height ? r.top - head.getBoundingClientRect().top : 0;
  }

  private place() {
    if (this.btn) this.btn.style.transform = `translateY(${this.offset(this.line)}px)`;
  }

  private make() {
    const ns = "http://www.w3.org/2000/svg";
    const btn = document.createElement("button");
    btn.className = "cell-ring";
    btn.onclick = (e) => {
      e.stopPropagation();
      this.stop();
    };
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 12 12");
    svg.setAttribute("role", "progressbar");
    svg.setAttribute("aria-valuemin", "0");
    svg.setAttribute("aria-valuemax", "100");
    const circle = (cls: string) => {
      const c = document.createElementNS(ns, "circle");
      c.setAttribute("class", cls);
      for (const [k, v] of [["cx", "6"], ["cy", "6"], ["r", String(R)]]) c.setAttribute(k, v);
      svg.append(c);
      return c;
    };
    circle("track");
    this.arc = circle("arc");
    btn.append(svg);
    const menu = this.root.querySelector(".cell-menu");
    menu?.classList.add("ringed");
    menu?.append(btn);
    this.btn = btn;
    this.bar = svg;
    this.place();
  }

  private tick() {
    const t = (performance.now() - this.lineT0) / 1000;
    if ((performance.now() - this.t0) / 1000 < SHOW_AFTER) return;
    if (!this.btn) this.make();
    const cmd = commandOf(this.lines[this.line - 1] ?? "");
    const past = (this.past ??= cmd ? loadTimes()[`${cmd}|${this.igraph ? 1 : 0}`] ?? [] : []);
    const predicted = this.report ? null : fitRuntime(past, this.size);
    let frac: number | null = null, text = `${secs(t)} so far`;
    if (this.report) {
      const r = this.report;
      frac = r.frac;
      const what = r.label && r.total ? `${r.done} of ${r.total} ${r.label}` : `${Math.round(frac * 100)}%`;
      text = `${cmd ? `${cmd}: ` : ""}${what} · ${text}${frac > 0.05 ? ` · about ${secs((t * (1 - frac)) / frac)} left` : ""}`;
    } else if (predicted) {
      frac = 1 - Math.exp(-t / predicted);
      const from = `from ${past.length} earlier run${past.length > 1 ? "s" : ""} on similar graphs`;
      text += predicted - t >= 1 ? ` · about ${secs(predicted - t)} left (${from})` : ` · usually about ${secs(predicted)} (${from})`;
    }
    text += " · click to stop";
    this.btn!.title = text;
    this.btn!.setAttribute("aria-label", text);
    this.bar.classList.toggle("spin", frac === null);
    if (frac === null) {
      this.bar.removeAttribute("aria-valuenow");
      this.bar.setAttribute("aria-busy", "true");
      this.arc.setAttribute("stroke-dasharray", `${C / 4} ${C}`);
    } else {
      this.bar.removeAttribute("aria-busy");
      this.bar.setAttribute("aria-valuenow", String(Math.round(frac * 100)));
      this.arc.setAttribute("stroke-dasharray", `${frac * C} ${C}`);
    }
  }
}
