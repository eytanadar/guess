// The live cell's widgets: clicking a value in the last console cell opens one
// (a slider, a colour picker or a list) and every change rewrites that value.
// Which widget, and its bounds or choices, come from Python (py/guess/livecell.py).

export interface LiveSpot {
  from: number;
  to: number;
  kind: "number" | "color" | "choice" | "bool" | "op";
  text: string;
  options?: string[];
  value?: number;
  min?: number;
  max?: number;
  step?: number;
  integer?: boolean;
  /** the quote a picked colour is written with when it has no name */
  quote?: string;
  /** options are font names: each is shown in its own font */
  font?: boolean;
}

export interface WidgetHelp {
  /** a colour's name, if it has one ("#ff0000" -> "red") */
  colorName(hex: string): string | null;
  /** the CSS colour a colour token stands for */
  colorOf(text: string): string | null;
  /** a palette strip's CSS background for a quoted palette name */
  palette(text: string): string | null;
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
  root.append(range, box, bounds);
}

function colorWidget(root: HTMLElement, spot: LiveSpot, apply: (text: string) => void, help: WidgetHelp) {
  const input = document.createElement("input");
  input.type = "color";
  const cur = help.colorOf(spot.text);
  input.value = cur && /^#[0-9a-f]{6}$/i.test(cur) ? cur : "#888888";
  input.setAttribute("aria-label", "Colour");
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

function choiceWidget(root: HTMLElement, spot: LiveSpot, pick: (text: string) => void, help: WidgetHelp) {
  root.classList.add("live-list");
  root.setAttribute("role", "listbox");
  for (const o of spot.options ?? []) {
    const b = document.createElement("button");
    b.type = "button";
    b.setAttribute("role", "option");
    b.textContent = o;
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
  }
}
