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
  /** "more": where a new argument goes (after `sep`), and each hidden argument
   *  with its default and the widget its value gets once written in */
  at?: number;
  sep?: string;
  args?: { name: string; text: string; desc: string; spot: LiveSpot | null; given?: boolean }[];
  /** "more": arguments that only work together (adding start= adds end=) */
  pairs?: Record<string, string[]>;
  /** "text": the string itself, without quotes */
  string?: string;
  /** options are font names: each is shown in its own font */
  font?: boolean;
  /** "node": a search box over all the graph's node names (options are only where the list starts) */
  search?: "node";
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
  /** set (null: remove) keyword `name` of the call opening at `at` in the live cell (the "more" panel) */
  setArg?(at: number, name: string, value: string | null): void;
  /** runs when the widget closes */
  onClose?(): void;
  /** every node name in the graph (the node search) */
  nodeNames?(): string[];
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

  if (spot.kind === "more" && spot.args && help.setArg) moreWidget(root, spot, help.setArg, (t) => {
    apply(t);
    close();
    anchor.focus();
  }, help);
  else if (spot.kind === "number") numberWidget(root, spot, apply);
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

/** The `…` panel: each argument left at its default, with its widget. Changing
 *  one writes name=value into the call (and re-runs it); (+) writes the default. */
function moreWidget(root: HTMLElement, spot: LiveSpot, setArg: (at: number, name: string, value: string | null) => void,
  pick: (text: string) => void, help: WidgetHelp) {
  root.classList.add("live-more-pop");
  const table = document.createElement("div");
  table.className = "live-args";
  // each argument once: in the call (−, removes it) or not (+, adds it at the value shown)
  const rows = new Map<string, { inCall: boolean; text: string; show: () => void }>();
  const put = (name: string, value: string | null) => {
    const r = rows.get(name)!;
    if (value !== null) r.text = value;
    r.inCall = value !== null;
    r.show();
    setArg(spot.from, name, value);
  };
  for (const a of spot.args ?? []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "live-add";
    const row = { inCall: !!a.given, text: a.text, show: () => {
      btn.textContent = row.inCall ? "−" : "+";
      btn.title = row.inCall ? `Remove ${a.name}= from the call` : `Add ${a.name}=${row.text}`;
      btn.setAttribute("aria-label", row.inCall ? `Remove ${a.name}` : `Add ${a.name}`);
    } };
    rows.set(a.name, row);
    row.show();
    const set = (text: string) => {
      const adding = !row.inCall;
      put(a.name, text);
      if (adding) for (const p of spot.pairs?.[a.name] ?? []) {    // start= needs end=
        const o = rows.get(p);
        if (o && !o.inCall) put(p, o.text);
      }
    };
    btn.onclick = () => (row.inCall ? put(a.name, null) : set(row.text));
    const name = document.createElement("span");
    name.className = "live-arg-name";
    name.textContent = a.name;
    const ctl = document.createElement("div");
    ctl.className = "live-arg-ctl";
    const below = control(ctl, a, set, help);
    const desc = document.createElement("span");
    desc.className = "live-desc";
    desc.textContent = a.desc;
    desc.title = a.desc;
    table.append(btn, name, ctl, desc);
    if (below) table.append(below);
  }
  root.append(table);
  // "all of them" / "hide defaults": whole new texts for the parentheses
  const extra = (spot.options ?? []).map((o, i) => [o, spot.labels?.[i] ?? o]).filter(([, l]) => l === "all of them" || l === "hide defaults");
  if (extra.length) {
    const row = document.createElement("div");
    row.className = "live-more-actions";
    for (const [o, l] of extra) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = l === "all of them" ? "Add all" : "Hide defaults";
      b.onclick = () => pick(o);
      row.append(b);
    }
    root.append(row);
  }
}

/** One argument's widget in the `…` panel, the same as the console's for that
 *  kind of value; `set` gets each new value text. A list opens below its row
 *  (returned, to be placed there). */
function control(ctl: HTMLElement, a: { name: string; text: string; spot: LiveSpot | null }, set: (t: string) => void,
  help: WidgetHelp): HTMLElement | null {
  const sp = a.spot;
  if (sp?.kind === "number") return numberWidget(ctl, sp, set), null;
  if (sp?.kind === "color") return colorWidget(ctl, sp, set, help), null;
  if (sp?.kind === "text") return textWidget(ctl, sp, set), null;
  let cur = a.text;
  const val = document.createElement("button");      // the value as in the code, as the console underlines it
  val.type = "button";
  val.className = "live-arg-val";
  val.setAttribute("aria-label", a.name);
  const show = () => {
    val.textContent = cur;
    if (sp?.font) val.style.fontFamily = `${cur}, var(--mono)`;
    const strip = help.palette(cur);
    if (strip) {
      const s = document.createElement("span");
      s.className = "swatch palette-swatch";
      s.style.setProperty("--swatch", strip);
      val.append(s);
    }
  };
  show();
  ctl.append(val);
  if (sp?.kind === "bool") {                          // click switches it, as in the console
    const flip: Record<string, string> = { true: "false", false: "true", True: "False", False: "True" };
    val.title = "Click to switch";
    val.onclick = () => {
      cur = flip[cur] ?? cur;
      show();
      set(cur);
    };
    return null;
  }
  if (sp?.kind === "choice" && sp.options?.length) {   // the console's list (palette strips, fonts), under the row
    const list = document.createElement("div");
    list.className = "live-sublist";
    list.hidden = true;
    val.title = "Click to choose";
    val.setAttribute("aria-expanded", "false");
    val.onclick = () => {
      list.hidden = !list.hidden;
      val.setAttribute("aria-expanded", String(!list.hidden));
      if (list.hidden) return;
      list.replaceChildren();
      choiceWidget(list, { ...sp, text: cur }, (t) => {
        cur = t;
        show();
        list.hidden = true;
        val.setAttribute("aria-expanded", "false");
        val.focus();
        set(t);
      }, help);
      list.querySelector<HTMLElement>("button.current, button")?.focus();
    };
    return list;
  }
  // no widget for this value (None, a list, …): the code itself; Enter writes it
  val.remove();
  const raw = document.createElement("input");
  raw.type = "text";
  raw.value = a.text;
  raw.setAttribute("aria-label", a.name);
  raw.onkeydown = (ev) => {
    if (ev.key !== "Enter") return;
    ev.preventDefault();
    if (raw.value.trim()) set(raw.value.trim());
  };
  ctl.append(raw);
  return null;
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
  if (spot.search === "node" && help.nodeNames) return nodeSearch(root, spot, pick, help.nodeNames());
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

/** A node argument: type to search every node name, 30 shown at a time (names first that start with the text). */
function nodeSearch(root: HTMLElement, spot: LiveSpot, pick: (text: string) => void, all: string[]) {
  // shortcut: names that aren't identifiers can't be written bare, so they're left out rather than quoted
  const names = all.filter((n) => /^[A-Za-z_][A-Za-z0-9_]*$/.test(n));
  const input = document.createElement("input");
  input.type = "search";
  input.className = "live-search";
  input.placeholder = `Search ${names.length} nodes`;
  input.setAttribute("aria-label", "Search nodes");
  const list = document.createElement("div");
  list.className = "live-search-list";
  const show = () => {
    const q = input.value.trim().toLowerCase();
    const hits = !q ? spot.options ?? [] : [
      ...names.filter((n) => n.toLowerCase().startsWith(q)),
      ...names.filter((n) => !n.toLowerCase().startsWith(q) && n.toLowerCase().includes(q)),
    ].slice(0, 30);
    list.replaceChildren();
    choiceWidget(list, { ...spot, search: undefined, options: hits }, pick, { colorName: () => null, colorOf: () => null, palette: () => null });
    if (!hits.length) list.append(Object.assign(document.createElement("div"), { className: "live-desc", textContent: "no node matches" }));
  };
  input.oninput = show;
  input.onkeydown = (ev) => {
    const first = list.querySelector<HTMLElement>("button");
    if (ev.key === "Enter" && first) { ev.preventDefault(); first.click(); }
    else if (ev.key === "ArrowDown" && first) { ev.preventDefault(); first.focus(); }
  };
  root.setAttribute("role", "dialog");   // the list inside is the listbox
  root.append(input, list);
  show();
  queueMicrotask(() => input.focus());
}
