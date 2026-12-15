// The Properties panel: the selection's fields as inputs. A field whose values differ
// across the selection shows "mixed"; a change sets it on every selected item that has
// the field, as one command. Nodes and edges together show only the fields both have.
import type { TableData } from "./table";

export interface PropsHost {
  table(kind: "n" | "e", ids: number[]): Promise<TableData>;
  selection(): { nodes: number[]; edges: number[] };
  /** Gython naming these items: `a` or `(a, b)` */
  spell(kind: "n" | "e", ids: number[]): string | null;
  /** a Gython literal for what was typed into a field */
  lit(field: string, value: string, type: string): string;
  run(code: string): void;
}

type Field = { name: string; type: string; editable: boolean; value: unknown; mixed: boolean };

const SHAPES: [string, number][] = [["circle", 2], ["rectangle", 1], ["rounded", 3], ["triangle", 11], ["diamond", 12],
  ["hexagon", 13], ["octagon", 14], ["pentagon", 105]];

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

/** "r,g,b" or "#rrggbb" as "#rrggbb" for a colour picker, else null */
function hexOf(v: unknown): string | null {
  if (typeof v !== "string") return null;
  if (/^#[0-9a-f]{6}$/i.test(v)) return v;
  const m = v.match(/^(\d+),\s*(\d+),\s*(\d+)/);
  return m ? "#" + m.slice(1, 4).map((x) => Number(x).toString(16).padStart(2, "0")).join("") : null;
}

/** Fields of the rows (each [id, name, ...values]) with one value each, or mixed. */
export function summarize(data: TableData): Field[] {
  return data.fields.map((f, i) => {
    const vals = data.rows.map((r) => r[i + 2]);
    const mixed = vals.some((v) => v !== vals[0]);
    return { ...f, value: mixed ? null : vals[0], mixed };
  });
}

export class PropsPanel {
  private seq = 0;
  constructor(readonly root: HTMLElement, private host: PropsHost) {
    root.classList.add("pp");
  }

  async show() {
    const seq = ++this.seq;
    const { nodes, edges } = this.host.selection();
    const [nd, ed] = await Promise.all([nodes.length ? this.host.table("n", nodes) : null, edges.length ? this.host.table("e", edges) : null]);
    if (seq !== this.seq) return;                        // a newer selection already asked
    const focused = (document.activeElement as HTMLElement | null)?.closest<HTMLElement>(".pp [data-field]")?.dataset.field;
    const head = [nodes.length && `${nodes.length} node${nodes.length === 1 ? "" : "s"}`, edges.length && `${edges.length} edge${edges.length === 1 ? "" : "s"}`].filter(Boolean).join(", ");
    if (!head) {
      this.root.replaceChildren(el("h3", "", "Properties"),
        el("p", "pp-empty", "Nothing selected. Click a node, shift-drag a box or Alt-drag a lasso; with Edit on, click an edge."));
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
    for (const f of fields) form.append(...this.row(f, nodes, edges));
    this.root.replaceChildren(el("h3", "", `Properties · ${head}`), ...(title !== null ? [el("p", "pp-title", String(title))] : []), form);
    if (focused) this.root.querySelector<HTMLElement>(`[data-field="${focused}"]`)?.focus();
  }

  /** the label and input for one field */
  private row(f: Field, nodes: number[], edges: number[]): HTMLElement[] {
    const id = `pp-${f.name}`;
    const label = el("label", "pp-label", f.name);
    label.htmlFor = id;
    const set = (lit: string) => {
      const code = ([["n", nodes], ["e", edges]] as const)
        .map(([k, ids]) => ids.length ? this.host.spell(k, ids) : null).filter(Boolean)
        .map((who) => `${who}.${f.name} = ${lit}`).join("; ");
      if (code) this.host.run(code);
    };
    let input: HTMLInputElement | HTMLSelectElement;
    const extra: HTMLElement[] = [];
    if (f.type === "BOOLEAN") {
      const c = input = el("input");
      c.type = "checkbox";
      c.checked = f.value === true;
      c.indeterminate = f.mixed;
      c.onchange = () => set(c.checked ? "true" : "false");
    } else if (f.name === "style" && nodes.length && !edges.length) {
      const s = input = el("select");
      if (f.mixed) s.append(new Option("mixed", "", true, true));
      for (const [name, n] of SHAPES) s.append(new Option(name, String(n), false, f.value === n));
      s.onchange = () => s.value && set(JSON.stringify(SHAPES.find(([, n]) => String(n) === s.value)![0]));
    } else {
      const t = input = el("input");
      t.type = f.type === "DOUBLE" || f.type === "INTEGER" ? "number" : "text";
      if (t.type === "number") t.step = "any";
      t.value = f.mixed || f.value === null || f.value === undefined ? "" : String(f.value);
      t.placeholder = f.mixed ? "mixed" : "";
      t.onchange = () => {
        if (f.mixed && t.value === "") return;           // leaving a mixed field empty keeps the values
        set(this.host.lit(f.name, t.value, f.type));
      };
      t.onkeydown = (ev) => {
        if (ev.key === "Enter") t.blur();
        if (ev.key === "Escape") { t.value = f.mixed || f.value == null ? "" : String(f.value); t.blur(); }
        ev.stopPropagation();                            // typing here isn't a tool shortcut
      };
      if (/color$/.test(f.name) && f.editable) {
        const pick = el("input");
        pick.type = "color";
        pick.className = "pp-pick";
        pick.value = hexOf(f.value) ?? "#888888";
        pick.title = `Pick the ${f.name}`;
        pick.setAttribute("aria-label", `Pick the ${f.name}`);
        pick.onchange = () => set(this.host.lit(f.name, pick.value, f.type));
        extra.push(pick);
      }
    }
    input.id = id;
    input.dataset.field = f.name;
    input.disabled = !f.editable;
    const cell = el("div", "pp-input");
    cell.append(input, ...extra);
    return [label, cell];
  }
}
