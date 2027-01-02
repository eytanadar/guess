// The Properties panel: the selection's fields as inputs. A field whose values differ
// across the selection shows "mixed"; a change sets it on every selected item that has
// the field, as one command. Nodes and edges together show only the fields both have.
import type { TableData } from "./table";
import { stampText, stampThumb, type Stamp } from "./stamps";

export interface PropsHost {
  table(kind: "n" | "e", ids: number[]): Promise<TableData>;
  selection(): { nodes: number[]; edges: number[]; hulls: number[] };
  /** the selected shapes' look, in the table's form */
  hullTable(ids: number[]): Promise<TableData>;
  /** Gython naming these items: `a` or `(a, b)` */
  /** The nodes and edges as one expression (`sel` when they are the whole, long selection). */
  spell(nodes: number[], edges: number[]): string | null;
  /** a Gython literal for what was typed into a field */
  lit(field: string, value: string, type: string): string;
  run(code: string): Promise<unknown>;
  /** show this fill color on these items without changing them; null: the real colors */
  preview(hex: string | null, nodes: number[], edges: number[], field?: string): void;
  /** color name -> "#rrggbb" */
  colors(): Record<string, string>;
  /** saved looks (stamps.ts), the one new items of a kind take (null: the last edited), and picking or removing one */
  stamps(): Stamp[];
  stampFor(kind: "n" | "e"): number | null;
  useStamp(kind: "n" | "e", i: number | null): void;
  removeStamp(i: number): void;
  /** these fields were set on these items (new ones take the look of the last edited) */
  edited(nodes: number[], edges: number[]): void;
  /** the per-field sampler: the next node or edge clicked gives these fields to the selection */
  sample(fields: string[], nodes: number[], edges: number[]): void;
  /** the Brush's settings while the Brush tool is on, else null */
  brush(): Brush | null;
  brushChanged(): void;
  /** the next node or edge clicked loads the Brush */
  sampleBrush(): void;
  /** copy the selected nodes and the edges among them */
  duplicate(): void;
  /** line up or space out the selected nodes (alignNodes / distributeNodes) */
  align(): void;
  /** renameNode(node, name) */
  rename(id: number, name: string): void;
  /** the selected nodes as a new cluster with a live shape (Ctrl/Cmd+G) */
  newCluster(): void;
  /** a shape around each group of a chosen field (encircleBy) */
  showClusters(): void;
  /** removeConvexHulls() */
  clearShapes(): void;
  /** the Select similar dialog, for the selection */
  similar(): void;
  /** a new field, with a value for these items */
  addField(nodes: number[], edges: number[]): void;
}

/** the Brush: per field, whether it is applied and its value as typed */
export type Brush = Record<string, { on: boolean; value: string }>;
/** the Brush's fields: name, what it is, which items take it */
export const BRUSH_FIELDS: [string, "color" | "number" | "shape" | "bool", string][] = [
  ["color", "color", "nodes and edges"], ["size", "number", "nodes"], ["style", "shape", "nodes"],
  ["strokecolor", "color", "nodes"], ["width", "number", "edges"], ["labelcolor", "color", "nodes and edges"],
  ["labelsize", "number", "nodes and edges"], ["labelvisible", "bool", "nodes and edges"]];
export const BRUSH_TYPE: Record<string, string> = { color: "VARCHAR", size: "DOUBLE", style: "VARCHAR", strokecolor: "VARCHAR",
  width: "DOUBLE", labelcolor: "VARCHAR", labelsize: "DOUBLE", labelvisible: "BOOLEAN" };

type Field = { name: string; type: string; editable: boolean; value: unknown; mixed: boolean };

// py/guess/model.py: STYLE_NAMES (the first name of each number), LABEL_POSITIONS, LINE_STYLES, ARROWHEADS
export const SHAPES: [string, number][] = [["rectangle", 1], ["circle", 2], ["rounded", 3], ["image", 7], ["triangle", 11],
  ["diamond", 12], ["hexagon", 13], ["octagon", 14], ["pentagon", 105], ["heptagon", 107], ["nonagon", 109], ["decagon", 110]];
export const ARROWHEADS = ["triangle", "swept", "open", "diamond", "circle", "tee", "none"];
const CHOICES: Record<string, string[]> = {
  labelpos: ["right", "left", "above", "below", "inside", "outside"],
  linestyle: ["solid", "dashed", "dotted", "taper", "wave", "double", "fuzzy", "gradient", "flow", "fade"],
  arrowhead: ARROWHEADS,
};
// a shape's lists (py/guess/visuals.py: HULL_SHAPES, HULL_LABEL_POSITIONS, HULL_LABEL_SHAPES)
const HULL_CHOICES: Record<string, string[]> = {
  shape: ["hull", "box", "roundbox", "ellipse", "blob", "bubble", "map", "line"],
  labelpos: ["auto", "top", "bottom", "left", "right", "center"],
  labelshape: ["none", "pill", "box"],
};
/** a node's style (a number, or a name) as its shape's name */
export const shapeName = (v: unknown) => SHAPES.find(([name, n]) => n === v || name === v)?.[0] ?? null;

const DROPPER_ICON = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m14 7 3 3"/><path d="M5 19l1-4 9-9a2.1 2.1 0 0 1 3 3l-9 9z"/><path d="M15 4l5 5"/></svg>`;

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

/** a color name, "r,g,b" or "#rrggbb" as "#rrggbb" for a color picker, else null */
function hexOf(v: unknown, names: Record<string, string>): string | null {
  if (typeof v !== "string") return null;
  if (/^#[0-9a-f]{6}$/i.test(v)) return v;
  if (names[v.toLowerCase()]) return names[v.toLowerCase()];
  const m = v.match(/^(\d+),\s*(\d+),\s*(\d+)/);
  return m ? "#" + m.slice(1, 4).map((x) => Number(x).toString(16).padStart(2, "0")).join("") : null;
}

/** Plain names for the drawn fields (the Gython name is in each row's tooltip). */
const FRIENDLY: Record<string, string> = {
  color: "colour", style: "shape", strokecolor: "outline color", strokewidth: "outline width", visible: "shown",
  labelvisible: "label shown", labelcolor: "label color", labelsize: "label size", labelpos: "label position",
  labelshape: "label background", labeloutline: "label halo", linestyle: "line style", arc: "curve", fixed: "pinned",
  rotate: "turned to fit", connect: "in one piece",
};
/** Which heading each field goes under, in this order; any other field is Data, in its own order. */
const ORDER = {
  Look: ["color", "style", "shape", "width", "height", "strokecolor", "strokewidth", "linestyle", "arrowhead", "arc", "image", "rotate", "padding", "connect", "visible"],
  Label: ["label", "labelvisible", "labelcolor", "labelsize", "labelpos", "labelshape", "labeloutline"],
  Position: ["x", "y", "fixed"],
};
const GROUP: Record<string, string> = Object.fromEntries(Object.entries(ORDER).flatMap(([g, names]) => names.map((n) => [n, g])));
const rank = (n: string) => Object.values(ORDER).flat().indexOf(n);
const GROUPS = ["Look", "Label", "Position", "Data"];
const NUMERIC = /INT|DOUBLE|FLOAT|REAL|NUMERIC|DECIMAL/i;

/** A value as the panel shows it: an opaque "r,g,b,255" color as #rrggbb, a long decimal to two
 *  places. Only the display: nothing is written unless the field is changed. */
function shown(name: string, v: unknown): string {
  if (typeof v === "number" && !Number.isInteger(v)) return String(Math.round(v * 100) / 100);
  const rgb = /color$/.test(name) && typeof v === "string" ? /^(\d+),(\d+),(\d+)(?:,255)?$/.exec(v) : null;
  return rgb ? "#" + rgb.slice(1, 4).map((x) => Number(x).toString(16).padStart(2, "0")).join("") : String(v);
}

/** Fields of the rows (each [id, name, ...values]) with one value each, or mixed. */
export function summarize(data: TableData): Field[] {
  return data.fields.map((f, i) => {
    const vals = data.rows.map((r) => r[i + 2]);
    const mixed = vals.some((v) => v !== vals[0]);
    return { ...f, value: mixed ? null : vals[0], mixed };
  });
}

const LOCK_ICON = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>`;

export class PropsPanel {
  private seq = 0;
  /** the selection the panel just edited one field of: the reload that edit causes is skipped (the field already shows it) */
  private skipFor: string | null = null;
  private selKey() {
    return JSON.stringify(this.host.selection());
  }
  private previewing = false;
  /** a refresh that arrived while a picker previewed on the same selection: run once the picker settles */
  private stale = false;
  private previewFor = "";
  private endPreview() {
    if (this.previewing) this.host.preview(null, [], []);
    this.previewing = false;
    if (this.stale) {
      this.stale = false;
      void this.show();
    }
  }
  /** nodes: width and height set together (on to start with) */
  private locked = true;
  constructor(readonly root: HTMLElement, private host: PropsHost) {
    root.classList.add("pp");
  }

  async show() {
    if (this.skipFor !== null && this.skipFor === this.selKey()) {
      this.skipFor = null;
      return;
    }
    this.skipFor = null;
    // redrawing would end the preview and close the open picker
    if (this.previewing && this.previewFor === this.selKey()) {
      this.stale = true;
      return;
    }
    this.stale = false;
    const seq = ++this.seq;
    const { nodes, edges, hulls } = this.host.selection();
    this.endPreview();
    const [nd, ed, hd] = await Promise.all([nodes.length ? this.host.table("n", nodes) : null, edges.length ? this.host.table("e", edges) : null,
      hulls.length ? this.host.hullTable(hulls) : null]);
    if (seq !== this.seq) return;                        // a newer selection already asked
    const focused = (document.activeElement as HTMLElement | null)?.closest<HTMLElement>(".pp [data-field]")?.dataset.field;
    const head = [nodes.length && `${nodes.length} node${nodes.length === 1 ? "" : "s"}`, edges.length && `${edges.length} edge${edges.length === 1 ? "" : "s"}`].filter(Boolean).join(", ");
    const brush = this.brushSection();
    // selected shapes: their look, set on all of them
    const shapes: HTMLElement[] = [];
    if (hd?.rows.length) {
      const form = el("div", "pp-form");
      for (const f of summarize(hd)) form.append(...this.row(f, [], [], hd.rows.map((r) => r[0] as number)));
      shapes.push(el("h3", "", hd.rows.length === 1 ? String(hd.rows[0][1]) : `${hd.rows.length} shapes`), form);
    }
    if (!head && shapes.length) {
      this.root.replaceChildren(...brush, ...shapes);
      if (focused) this.root.querySelector<HTMLElement>(`[data-field="${focused}"]`)?.focus();
      return;
    }
    if (!head) {
      const act = (text: string, title: string, run: () => void) => {
        const b = el("button", "pp-act", text);
        b.type = "button";
        b.title = title;
        b.onclick = run;
        return b;
      };
      this.root.replaceChildren(...brush, el("h3", "", "Properties"),
        el("p", "pp-empty", "Nothing selected. Click a node, shift-drag a box or Alt-drag a lasso; with Edit on, click an edge."),
        el("h3", "", "Clusters"),
        el("p", "pp-note", "Select nodes and press Ctrl/Cmd+G for a new cluster; a node's cluster field moves it between them."),
        act("Show clusters…", "A shape around each group of a field, such as cluster or dept (encircleBy)", () => this.host.showClusters()),
        act("Remove all shapes", "removeConvexHulls()", () => this.host.clearShapes()),
        ...this.stampsSection(["n", "e"], false));
      return;
    }
    const nf = nd ? summarize(nd) : [], ef = ed ? summarize(ed) : [];
    let fields: Field[];
    if (nd && ed) {
      // both kinds: only the fields they share, mixed if either is mixed or they differ
      const byName = new Map(ef.map((f) => [f.name, f]));
      fields = nf.filter((f) => byName.has(f.name)).map((f) => {
        const g = byName.get(f.name)!;
        const mixed = f.mixed || g.mixed || f.value !== g.value;
        return { ...f, editable: f.editable && g.editable, mixed, value: mixed ? null : f.value };
      });
    } else fields = nd ? nf : ef;

    const title = nodes.length === 1 && !edges.length ? nd!.rows[0][1] : edges.length === 1 && !nodes.length ? ed!.rows[0][1] : null;
    const form = el("div", "pp-form");
    // grouped under Look, Label, Position and Data, each in its usual order
    for (const g of GROUPS) {
      const these = fields.filter((f) => (GROUP[f.name] ?? "Data") === g);
      if (g !== "Data") these.sort((a, b) => rank(a.name) - rank(b.name));
      if (these.length) form.append(el("h4", "pp-group", g), ...these.flatMap((f) => this.row(f, nodes, edges)));
    }
    const actions: HTMLElement[] = [];
    const button = (text: string, title: string, run: () => void) => {
      const b = el("button", "pp-act", text);
      b.type = "button";
      b.title = title;
      b.onclick = run;
      actions.push(b);
    };
    button("Add field…", "A new field (like dept), with a value for the selected", () => this.host.addField(nodes, edges));
    button("Select similar…", "Select the items that match these on the fields you tick (S)", () => this.host.similar());
    if (nodes.length) {
      const dup = el("button", "pp-dup", "Duplicate");
      dup.type = "button";
      dup.title = "Copy the selected nodes and the edges among them, a little down and right (Ctrl/Cmd+D)";
      dup.onclick = () => this.host.duplicate();
      actions.push(dup);
      button("New cluster", "The selected nodes as the next cluster, with a shape around them (Ctrl/Cmd+G)", () => this.host.newCluster());
      if (nodes.length > 1) button("Align…", "Line up the selected nodes, or space them evenly (alignNodes, distributeNodes)", () => this.host.align());
    }
    // one node: its name can be changed (renameNode); anything else shows its name
    let named: HTMLElement[] = title !== null ? [el("p", "pp-title", String(title))] : [];
    if (title !== null && nodes.length === 1) {
      const label = el("label", "pp-label", "name"), input = el("input");
      label.htmlFor = input.id = "pp-name";
      input.value = String(title);
      input.dataset.field = "name";
      input.title = "Rename the node (renameNode): the variable takes the new name";
      input.onchange = () => {
        const v = input.value.trim();
        if (v && v !== String(title)) this.host.rename(nodes[0], v);
        else input.value = String(title);
      };
      form.prepend(label, input);
      named = [];
    }
    this.root.replaceChildren(...brush, ...shapes, el("h3", "", `Properties · ${head}`), ...named, form, ...actions,
      ...this.stampsSection([...(nodes.length ? ["n" as const] : []), ...(edges.length ? ["e" as const] : [])], true));
    if (focused) this.root.querySelector<HTMLElement>(`[data-field="${focused}"]`)?.focus();
  }

  /** the label and input for one field */
  private row(f: Field, nodes: number[], edges: number[], hulls: number[] = []): HTMLElement[] {
    const id = hulls.length ? `pp-h-${f.name}` : `pp-${f.name}`;
    const choices = hulls.length ? HULL_CHOICES : CHOICES;
    const label = el("label", "pp-label", FRIENDLY[f.name] ?? f.name);
    label.title = f.name;
    label.htmlFor = id;
    // nodes only: width and height may be locked together
    const pair = nodes.length && !edges.length && f.editable ? ({ width: "height", height: "width" } as Record<string, string>)[f.name] : undefined;
    const set = (lit: string, after?: () => void) => {
      const names = pair && this.locked ? [f.name, pair] : [f.name];
      const shapes = hulls.map((i) => `getConvexHull(${i})`);
      const code = [nodes.length || edges.length ? this.host.spell(nodes, edges) : null,
        shapes.length > 1 ? `(${shapes.join(", ")})` : shapes[0] ?? null].filter(Boolean)
        .flatMap((who) => names.map((n) => `${who}.${n} = ${lit}`)).join("; ");
      if (code) {
        this.host.edited(nodes, edges);
        if (names.length === 1) this.skipFor = this.selKey();
        void this.host.run(code).then((ok) => {
          if (ok === false) {                           // refused: show what the field really holds
            this.skipFor = null;
            void this.show();
          }
          after?.();
        });
      }
    };
    let input: HTMLInputElement | HTMLSelectElement;
    const extra: HTMLElement[] = [];
    if (f.type === "BOOLEAN") {
      const c = input = el("input");
      c.type = "checkbox";
      c.checked = f.value === true;
      c.indeterminate = f.mixed;
      c.onchange = () => set(c.checked ? "true" : "false");
    } else if ((f.name === "style" && nodes.length && !edges.length) || choices[f.name]) {
      // a shape, a label position, a line style or an arrowhead: from a list
      const s = input = el("select");
      const names = f.name === "style" && !hulls.length ? SHAPES.map(([n]) => n) : choices[f.name];
      const cur = f.name === "style" ? shapeName(f.value) : f.value;
      if (f.mixed || cur === null) s.append(new Option(f.mixed ? "mixed" : "", "", true, true));
      for (const name of names) s.append(new Option(name, name, false, !f.mixed && cur === name));
      s.onchange = () => s.value && set(JSON.stringify(s.value));
    } else {
      const t = input = el("input");
      t.type = f.type === "DOUBLE" || f.type === "INTEGER" ? "number" : "text";
      if (t.type === "number") t.step = "any";
      t.value = f.mixed || f.value === null || f.value === undefined ? "" : shown(f.name, f.value);
      t.placeholder = f.mixed ? "mixed" : "";
      t.onchange = () => {
        if (f.mixed && t.value === "") return;           // leaving a mixed field empty keeps the values
        set(this.host.lit(f.name, t.value, f.type));
      };
      const numeric = NUMERIC.test(f.type) && f.editable;
      const step = () => {
        const a = Math.abs(Number(t.value));             // 1 for most sizes, 10 from 100, 0.1 below 1
        return f.type.toUpperCase().includes("INT") ? 1 : a >= 100 ? 10 : a >= 1 || a === 0 ? 1 : 0.1;
      };
      if (numeric) {
        // drag the field's name sideways to change the number; one command when let go
        label.classList.add("pp-scrub");
        label.title = `${f.name} · drag sideways to change, or ↑/↓ in the box`;
        label.onpointerdown = (ev) => {
          if (f.mixed || t.value === "" || isNaN(Number(t.value))) return;
          ev.preventDefault();
          label.setPointerCapture(ev.pointerId);
          const x0 = ev.clientX, v0 = Number(t.value), s = step();
          label.onpointermove = (m) => {
            const v = v0 + Math.round((m.clientX - x0) / 4) * s;
            t.value = String(Math.round(v * 100) / 100);
          };
          label.onpointerup = () => {
            label.onpointermove = label.onpointerup = null;
            if (Number(t.value) !== v0) set(this.host.lit(f.name, t.value, f.type));
            else t.focus();                                 // a plain click on the name: into the box
          };
        };
      }
      t.onkeydown = (ev) => {
        if (numeric && (ev.key === "ArrowUp" || ev.key === "ArrowDown") && t.value !== "" && !isNaN(Number(t.value))) {
          ev.preventDefault();
          const v = Number(t.value) + (ev.key === "ArrowUp" ? 1 : -1) * step() * (ev.shiftKey ? 10 : 1);
          t.value = String(Math.round(v * 100) / 100);
          set(this.host.lit(f.name, t.value, f.type));
        }
        if (ev.key === "Enter") t.blur();
        if (ev.key === "Escape") { t.value = f.mixed || f.value == null ? "" : String(f.value); t.blur(); }
        ev.stopPropagation();                            // typing here isn't a tool shortcut
      };
      if (/color$/.test(f.name) && f.editable) {
        const pick = el("input");
        pick.type = "color";
        pick.className = "pp-pick";
        pick.value = hexOf(f.value, this.host.colors()) ?? "#888888";
        pick.title = `Pick the ${f.name}`;
        pick.setAttribute("aria-label", `Pick the ${f.name}`);
        // the fill or label color shows on the display as the picker moves; the command runs when it settles
        if (f.name === "color" || f.name === "labelcolor") pick.oninput = () => {
          this.previewing = true;
          this.previewFor = this.selKey();
          this.host.preview(pick.value, nodes, edges, f.name);
        };
        pick.onchange = () => set(this.host.lit(f.name, pick.value, f.type), () => this.endPreview());
        extra.push(pick);
      }
    }
    if (pair) {
      const lock = el("button", "pp-lock");
      lock.type = "button";
      lock.innerHTML = LOCK_ICON;
      lock.title = "Width and height together (click to set them apart)";
      lock.setAttribute("aria-label", "Lock width and height together");
      lock.setAttribute("aria-pressed", String(this.locked));
      lock.onclick = () => {
        this.locked = !this.locked;
        for (const b of this.root.querySelectorAll(".pp-lock")) b.setAttribute("aria-pressed", String(this.locked));
      };
      extra.push(lock);
    }
    if (f.editable && !hulls.length) {
      // the sampler: copy this field from another node or edge onto the selection
      const drop = el("button", "pp-sample");
      drop.type = "button";
      drop.innerHTML = DROPPER_ICON;
      drop.title = `Copy the ${f.name} of the next node or edge you click onto the selection`;
      drop.setAttribute("aria-label", `Sample the ${f.name}`);
      drop.onclick = () => this.host.sample(pair && this.locked ? [f.name, pair] : [f.name], nodes, edges);
      extra.push(drop);
    }
    input.id = id;
    input.dataset.field = f.name;
    input.disabled = !f.editable;
    const cell = el("div", "pp-input");
    cell.append(input, ...extra);
    return [label, cell];
  }

  /** Stamps: a thumbnail per saved look of these kinds, and "last edited". Picking one sets the look of new
   *  items of its kind, and (with some selected) gives the selected ones that look. */
  private stampsSection(kinds: ("n" | "e")[], selected: boolean): HTMLElement[] {
    const all = this.host.stamps(), colors = this.host.colors();
    // GUESS's color names, else any the browser knows (the table may not have loaded yet)
    const hex = (v: unknown) => hexOf(v, colors) ?? (typeof v === "string" && CSS.supports("color", v) ? v : null);
    const rows: HTMLElement[] = [];
    for (const kind of kinds) {
      const what = kind === "n" ? "nodes" : "edges", cur = this.host.stampFor(kind);
      const row = el("div", "pp-stamps");
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", `Stamps for ${what}`);
      const tile = (i: number | null, label: string, art: Node) => {
        const b = el("button", "pp-stamp");
        b.type = "button";
        b.title = label;
        b.setAttribute("aria-label", label);
        b.setAttribute("aria-pressed", String(cur === i));
        b.append(art);
        b.onclick = () => this.host.useStamp(kind, i);
        return b;
      };
      row.append(tile(null, `New ${what}: the look of the last one edited`, document.createTextNode("last")));
      all.forEach((s, i) => {
        if (s.kind !== kind) return;
        const text = stampText(s, shapeName);
        const wrap = el("span", "pp-stamp-wrap");
        const x = el("button", "pp-stamp-x", "×");
        x.type = "button";
        x.title = x.ariaLabel = `Remove this stamp (${text})`;
        x.onclick = () => this.host.removeStamp(i);
        wrap.append(tile(i, `${text}. Click: ${selected ? `give the selected ${what} this look, and ` : ""}new ${what} take it`, stampThumb(s, hex)), x);
        row.append(wrap);
      });
      rows.push(el("h4", "pp-group", `Stamps · ${what}`), row);
    }
    if (rows.length && !all.length) rows.push(el("p", "pp-note", "Right-click a node or edge → Save as stamp to keep its look here."));
    return rows;
  }

  /** the Brush's settings (while the Brush tool is on): a tick and a value per field */
  private brushSection(): HTMLElement[] {
    const b = this.host.brush();
    if (!b) return [];
    const form = el("div", "pp-form pp-brush");
    for (const [name, kind, who] of BRUSH_FIELDS) {
      const st = b[name];
      const on = el("input");
      on.type = "checkbox";
      on.checked = st.on;
      on.id = `pb-on-${name}`;
      on.setAttribute("aria-label", `Brush sets ${name}`);
      const label = el("label", "pp-label");
      label.htmlFor = on.id;
      label.title = `For ${who}`;
      label.append(on, ` ${name}`);
      const changed = (v: string) => {
        st.value = v;
        st.on = on.checked = true;                       // a value given is a value wanted
        this.host.brushChanged();
      };
      on.onchange = () => {
        st.on = on.checked;
        this.host.brushChanged();
      };
      const cell = el("div", "pp-input");
      if (kind === "bool") {
        const c = el("input");
        c.type = "checkbox";
        c.checked = st.value === "true";
        c.id = `pb-${name}`;
        c.setAttribute("aria-label", `${name} value`);
        c.onchange = () => changed(String(c.checked));
        cell.append(c);
      } else if (kind === "shape") {
        const s = el("select");
        s.id = `pb-${name}`;
        s.setAttribute("aria-label", `${name} value`);
        for (const [n] of SHAPES) s.append(new Option(n, n, false, st.value === n));
        s.onchange = () => changed(s.value);
        cell.append(s);
      } else {
        const t = el("input");
        t.id = `pb-${name}`;
        t.setAttribute("aria-label", `${name} value`);
        t.type = kind === "number" ? "number" : "text";
        if (kind === "number") t.step = "any";
        t.value = st.value;
        t.onchange = () => changed(t.value);
        t.onkeydown = (ev) => {
          if (ev.key === "Enter") t.blur();
          ev.stopPropagation();
        };
        cell.append(t);
        if (kind === "color") {
          const pick = el("input");
          pick.type = "color";
          pick.className = "pp-pick";
          pick.value = hexOf(st.value, this.host.colors()) ?? "#888888";
          pick.setAttribute("aria-label", `Pick the brush's ${name}`);
          pick.onchange = () => {
            t.value = pick.value;
            changed(pick.value);
          };
          cell.append(pick);
        }
      }
      form.append(label, cell);
    }
    const load = el("button", "pp-load");
    load.type = "button";
    load.innerHTML = DROPPER_ICON;
    load.append(" Load from a node or edge");
    load.title = "Click a node or edge next: the brush takes its values and ticks them";
    load.onclick = () => this.host.sampleBrush();
    return [el("h3", "", "Brush"), el("p", "pp-note", "Click a node or edge to apply the ticked fields, Shift-click a node for its neighbors too, or drag a box or lasso."), form, load];
  }
}
