// The live cell's widgets: clicking a value in the last console cell opens one
// (a slider, a color picker or a list) and every change rewrites that value.
// Which widget, and its bounds or choices, come from Python (py/guess/livecell.py).

export interface LiveSpot {
  from: number;
  to: number;
  kind: "number" | "color" | "choice" | "bool" | "op" | "more" | "text";
  text: string;
  options?: string[];
  /** shown instead of the options ("more": the hidden arguments), with a description each */
  labels?: string[];
  descs?: string[];
  value?: number;
  min?: number;
  max?: number;
  step?: number;
  integer?: boolean;
  /** the quote a picked color is written with when it has no name */
  quote?: string;
  /** "text": the string itself, without quotes */
  string?: string;
  /** options are font names: each is shown in its own font */
  font?: boolean;
  /** a number compared with a field: its sorted values and the comparison (field op value) */
  dist?: { values: number[]; op: string };
}

export interface WidgetHelp {
  /** a color's name, if it has one ("#ff0000" -> "red") */
  colorName(hex: string): string | null;
  /** the CSS color a color token stands for */
  colorOf(text: string): string | null;
  /** a palette strip's CSS background for a quoted palette name */
  palette(text: string): string | null;
  /** runs when the widget closes */
  onClose?(): void;
}

let open: { root: HTMLElement; close: () => void } | null = null;

export function closeWidget() {
  open?.close();
}

/** Show the widget for `spot` under `anchor`; `apply` gets each new text for the spot. */
export function openWidget(anchor: HTMLElement, spot: LiveSpot, apply: (text: string) => void, help: WidgetHelp) {
  closeWidget();
  const root = document.createElement("div");
  root.className = "live-pop";
  root.setAttribute("role", "dialog");
  const close = () => {
    root.remove();
    document.removeEventListener("pointerdown", outside, true);
    document.removeEventListener("keydown", onKey, true);
    if (open?.root === root) open = null;
    help.onClose?.();
  };
  const outside = (ev: Event) => {
    if (!root.contains(ev.target as Node) && ev.target !== anchor) close();
  };
  const onKey = (ev: KeyboardEvent) => {
    if (ev.key === "Escape") {
      ev.stopPropagation();
      close();
      anchor.focus();
    }
  };

  if (spot.kind === "number") numberWidget(root, spot, apply);
  else if (spot.kind === "color") colorWidget(root, spot, apply, help);
  else if (spot.kind === "text") textWidget(root, spot, (t) => {
    apply(t);
    close();
    anchor.focus();
  });
  else choiceWidget(root, spot, (t) => {
    apply(t);
    close();
    anchor.focus();
  }, help);

  document.body.append(root);
  const r = anchor.getBoundingClientRect();
  const w = root.offsetWidth, h = root.offsetHeight;
  root.style.left = `${Math.max(4, Math.min(r.left, innerWidth - w - 4))}px`;
  root.style.top = `${r.bottom + 4 + h > innerHeight ? Math.max(4, r.top - h - 4) : r.bottom + 4}px`;
  document.addEventListener("pointerdown", outside, true);
  document.addEventListener("keydown", onKey, true);
  open = { root, close };
  (root.querySelector<HTMLElement>("input, button.current, button") ?? root).focus();
}

function decimals(step: number) {
  return step >= 1 ? 0 : Math.min(6, Math.ceil(-Math.log10(step) - 1e-9));
}

function numberWidget(root: HTMLElement, spot: LiveSpot, apply: (text: string) => void) {
  const step = spot.step ?? 1;
  const fmt = (v: number) => (spot.integer ? String(Math.round(v)) : String(Number(v.toFixed(decimals(step)))));
  const range = document.createElement("input");
  range.type = "range";
  range.min = String(spot.min);
  range.max = String(spot.max);
  range.step = String(step);
  range.value = String(spot.value);
  range.setAttribute("aria-label", "Value");
  const box = document.createElement("input");
  box.type = "number";
  box.step = "any";
  box.value = spot.text;
  box.setAttribute("aria-label", "Value");
  let last = spot.text;
  const send = (v: number) => {
    const t = fmt(v);
    if (t !== last && Number.isFinite(v)) apply((last = t));
  };
  range.oninput = () => {
    box.value = fmt(Number(range.value));
    send(Number(range.value));
  };
  box.onchange = () => {
    if (box.value.trim() === "") return;
    range.value = box.value;
    send(Number(box.value));
  };
  const bounds = document.createElement("div");
  bounds.className = "live-bounds";
  bounds.textContent = `${fmt(spot.min!)} – ${fmt(spot.max!)}`;
  if (!spot.dist?.values.length) {
    root.append(range, box, bounds);
    return;
  }
  // a scented slider: the field's histogram over it, the bars the filter keeps in color
  const scent = scentedHistogram(spot.dist, spot.min!, spot.max!, !!spot.integer);
  const col = document.createElement("div");
  col.className = "live-scent";
  col.append(scent.svg, range);
  const kept = document.createElement("div");
  kept.className = "live-bounds";
  root.append(col, box, bounds, kept);
  const update = (v: number) => {
    kept.textContent = `keeps ${scent.update(v)} of ${spot.dist!.values.length}`;
  };
  update(Number(spot.value));
  range.addEventListener("input", () => update(Number(range.value)));
  box.addEventListener("change", () => update(Number(box.value)));
}

const TESTS: Record<string, (x: number, v: number) => boolean> = {
  "<": (x, v) => x < v, "<=": (x, v) => x <= v, ">": (x, v) => x > v,
  ">=": (x, v) => x >= v, "==": (x, v) => x === v, "!=": (x, v) => x !== v,
};

/** The histogram over a slider: update(v) colors the bars the comparison keeps at v
 *  and returns how many values it keeps. */
function scentedHistogram(dist: { values: number[]; op: string }, lo: number, hi: number, integer: boolean) {
  const SVG = "http://www.w3.org/2000/svg", W = 180, H = 30;
  const test = TESTS[dist.op] ?? TESTS["<="];
  // one bin per whole number when there are few, else 30 equal bins
  const n = integer && hi - lo + 1 <= 60 ? hi - lo + 1 : 30;
  const width = integer && n === hi - lo + 1 ? 1 : (hi - lo) / n || 1;
  const bins = Array.from({ length: n }, () => [] as number[]);
  for (const x of dist.values) bins[Math.min(n - 1, Math.max(0, Math.floor((x - lo) / width)))].push(x);
  const most = Math.max(1, ...bins.map((b) => b.length));
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("class", "live-hist");
  svg.setAttribute("aria-hidden", "true");
  const bw = W / n;
  const bars = bins.map((b, k) => {
    const r = document.createElementNS(SVG, "rect");
    // a square root, so a few tall bins don't flatten the rest
    const h = b.length ? Math.max(1.5, (H * Math.sqrt(b.length)) / Math.sqrt(most)) : 0;
    r.setAttribute("x", String(k * bw + (bw > 3 ? 0.5 : 0)));
    r.setAttribute("width", String(Math.max(0.5, bw > 3 ? bw - 1 : bw)));
    r.setAttribute("y", String(H - h));
    r.setAttribute("height", String(h));
    svg.append(r);
    return r;
  });
  const update = (v: number) => {
    let total = 0;
    bins.forEach((b, k) => {
      const keep = b.filter((x) => test(x, v)).length;
      total += keep;
      // a bin the value cuts through counts as kept when most of it is
      bars[k].classList.toggle("kept", keep * 2 >= b.length && keep > 0);
    });
    return total;
  };
  return { svg, update };
}

function colorWidget(root: HTMLElement, spot: LiveSpot, apply: (text: string) => void, help: WidgetHelp) {
  const input = document.createElement("input");
  input.type = "color";
  const cur = help.colorOf(spot.text);
  input.value = cur && /^#[0-9a-f]{6}$/i.test(cur) ? cur : "#888888";
  input.setAttribute("aria-label", "Color");
  const label = document.createElement("span");
  label.className = "live-bounds";
  label.textContent = spot.text;
  const q = spot.quote ?? '"';
  input.oninput = () => {
    const t = help.colorName(input.value.toLowerCase()) ?? `${q}${input.value}${q}`;
    label.textContent = t;
    apply(t);
  };
  root.append(input, label);
}

/** A string with nothing to pick from (a name, a title): a box; Enter writes it back. */
function textWidget(root: HTMLElement, spot: LiveSpot, apply: (text: string) => void) {
  const input = document.createElement("input");
  input.type = "text";
  input.value = spot.string ?? "";
  input.setAttribute("aria-label", "Text");
  const q = spot.quote ?? '"';
  input.onkeydown = (ev) => {
    if (ev.key !== "Enter") return;
    ev.preventDefault();
    apply(q + input.value.replace(/\\/g, "\\\\").replaceAll(q, "\\" + q) + q);
  };
  root.append(input);
}

function choiceWidget(root: HTMLElement, spot: LiveSpot, pick: (text: string) => void, help: WidgetHelp) {
  root.classList.add("live-list");
  root.setAttribute("role", "listbox");
  (spot.options ?? []).forEach((o, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.setAttribute("role", "option");
    b.textContent = spot.labels?.[i] ?? o;
    const desc = spot.descs?.[i];
    if (desc) {
      const d = document.createElement("span");
      d.className = "live-desc";
      d.textContent = desc;
      b.title = desc;
      b.append(d);
    }
    if (spot.font) {
      const bare = o.slice(1, -1);   // o is quoted already: "Georgia"; generic names must not be
      b.style.fontFamily = `${["serif", "sans-serif", "monospace"].includes(bare) ? bare : o}, var(--mono)`;
    }
    if (o === spot.text) {
      b.classList.add("current");
      b.setAttribute("aria-selected", "true");
    }
    const strip = help.palette(o);
    if (strip) {
      const s = document.createElement("span");
      s.className = "swatch palette-swatch";
      s.style.setProperty("--swatch", strip);
      b.append(s);
    }
    b.onclick = () => pick(o);
    b.onkeydown = (ev) => {
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        ((ev.key === "ArrowDown" ? b.nextElementSibling : b.previousElementSibling) as HTMLElement | null)?.focus();
      }
    };
    root.append(b);
  });
}
