// Help browser: searchable commands (signature + docstring) and curated examples.
// Examples insert into the working cell or run directly.
import { classHighlighter, highlightCode } from "@lezer/highlight";
import { pythonLanguage } from "@codemirror/lang-python";
import { GESTURE_SECTIONS, type Gesture } from "./gestures";

export interface HelpCommand { name: string; sig: string; doc: string; group: string }
export interface HelpExample { group: string; title: string; code: string; tags: string }
export interface HelpIndex { commands: HelpCommand[]; groups: string[]; examples: HelpExample[] }
/** A cookbook recipe (cookbooks/tools/build.py writes recipes.json beside the books). */
export interface Recipe { book: string; id: string; title: string; chapter: string; level: string; code: string }
interface RecipeIndex { books: { book: string; title: string; subtitle?: string }[]; recipes: Recipe[] }

const COOKBOOKS = "manuals/cookbooks/";
let recipeIndex: Promise<RecipeIndex> | null = null;
/** The cookbooks' recipes, fetched once; none if the cookbooks aren't deployed. */
export function loadRecipes(): Promise<RecipeIndex> {
  recipeIndex ??= fetch(new URL(COOKBOOKS + "recipes.json", document.baseURI))
    .then((r) => (r.ok ? r.json() : { books: [], recipes: [] }))
    .catch(() => ({ books: [], recipes: [] }));
  return recipeIndex;
}

const LEVEL_FILLED: Record<string, number> = { Entry: 0, Basic: 1, Intermediate: 2, Advanced: 3 };
/** A recipe's level as the books draw it (cookbooks/tools/level.lua): a pill cut in three, n filled. */
function levelIcon(level: string): HTMLElement {
  const n = LEVEL_FILLED[level];
  const span = el("span", "help-level", n === undefined ? level : "");
  if (n === undefined) return span;
  span.title = `${level} level`;
  const d = ["M8.75 .5H5A4.5 4.5 0 0 0 5 9.5H8.75Z", "M11.25 .5H18.75V9.5H11.25Z", "M21.25 .5H25A4.5 4.5 0 0 1 25 9.5H21.25Z"];
  span.innerHTML = `<svg viewBox="0 0 30 10" role="img" aria-label="${level} level" stroke="currentColor" stroke-width="1">`
    + d.map((p, i) => `<path d="${p}" fill="${i < n ? "currentColor" : "none"}"/>`).join("") + "</svg>";
  return span;
}

/** A book's page, or a recipe's place in it. */
export function bookUrl(book: string, anchor = ""): string {
  return new URL(`${COOKBOOKS}GUESS-for-${book}.html${anchor ? "#" + anchor : ""}`, document.baseURI).href;
}
export const recipeUrl = (r: Recipe) => bookUrl(r.book, r.id);

/** A section of the manual (h1-h3), with its text up to the next heading, for search. */
export interface ManualSection { id: string; title: string; level: number; chapter: string; text: string }
const MANUAL = "manuals/GUESS-manual.html";
export const manualUrl = (anchor = "") => new URL(MANUAL + (anchor ? "#" + anchor : ""), document.baseURI).href;
let manualIndex: Promise<ManualSection[]> | null = null;
/** The manual's sections, from its HTML, fetched once; none if the manual isn't deployed. */
export function loadManual(): Promise<ManualSection[]> {
  manualIndex ??= fetch(manualUrl())
    .then((r) => (r.ok ? r.text() : ""))
    .then(parseManual)
    .catch(() => []);
  return manualIndex;
}
export function parseManual(html: string): ManualSection[] {
  // the images are inlined as data: URIs, most of the file's size: drop them before parsing
  const doc = new DOMParser().parseFromString(html.replace(/(src|href)="data:[^"]*"/g, ""), "text/html");
  const heads = [...doc.querySelectorAll<HTMLElement>("h1[id], h2[id], h3[id]")];
  const range = doc.createRange();
  let chapter = "";
  return heads.map((h, i) => {
    const title = (h.textContent ?? "").replace(/\s+/g, " ").trim();
    if (h.tagName === "H1") chapter = title;
    range.setStartAfter(h);
    if (heads[i + 1]) range.setEndBefore(heads[i + 1]);
    else range.setEndAfter(doc.body.lastChild!);
    return { id: h.id, title, level: +h.tagName[1], chapter, text: range.toString().replace(/\s+/g, " ") };
  });
}

/** Sections matching a search, best first: headings, then text. */
export function searchManual(q: string, sections: ManualSection[], limit = 30): ManualSection[] {
  const ql = q.toLowerCase();
  return sections
    .map((m) => ({ m, s: Math.max(fuzzy(q, m.title), m.text.toLowerCase().includes(ql) ? 300 : -1) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s)
    .slice(0, limit)
    .map((x) => x.m);
}

/** Styles for the Run/Insert bars added to a book shown in the panel. */
const BOOK_CSS = `html { font-size: 14px; }
body { padding: 10px 12px !important; font-size: 15px !important; }
.guess-run { display: flex; gap: 6px; justify-content: flex-end; align-items: center; margin: -6px 0 12px; font: 12px system-ui, sans-serif; }
.guess-run button { font: inherit; padding: 3px 10px; border: 1px solid #b9c0c9; border-radius: 6px; background: #fff; color: #1d1f23; cursor: pointer; }
.guess-run button.go { background: #1f4e8c; border-color: #1f4e8c; color: #fff; }
.guess-run .ran { color: #2e7d32; }
header.top, .skip, .open-in { display: none !important; }   /* the site's header and Open in GUESS: already in the app */`;
/** The manual's site header and table of contents: the panel's outline replaces them. */
const MANUAL_CSS = BOOK_CSS + "\nnav#TOC { display: none !important; }";

/** Recipes matching a search, best first. */
export function searchRecipes(q: string, recipes: Recipe[], limit = 8): Recipe[] {
  const ql = q.toLowerCase();
  return recipes
    .map((r) => ({ r, s: Math.max(fuzzy(q, r.title), fuzzy(q, r.chapter) - 100, r.code.toLowerCase().includes(ql) ? 350 : -1) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s)
    .slice(0, limit)
    .map((x) => x.r);
}

export interface HelpHost {
  insert(code: string): void;
  /** may resolve false when the code failed: a block's later statements then don't run */
  run(code: string): void | Promise<boolean>;
}

/** Split Python into its top-level statements, one console cell each. Compound
 *  statements stay whole (with else/elif/except/finally and decorators), as do
 *  statements spanning lines in brackets, strings or after a backslash; comments
 *  go with the statement below them; blank lines are dropped. */
export function splitStatements(code: string): string[] {
  const cells: string[][] = [];
  let comments: string[] = [];
  let depth = 0;          // open brackets
  let quote = "";         // the open string's delimiter
  let backslash = false;
  let decorated = false;
  for (const line of code.split("\n")) {
    const t = line.trim();
    if (depth || quote || backslash) cells[cells.length - 1].push(line);
    else if (!t) continue;
    else if (t.startsWith("#")) {
      comments.push(line);
      continue;
    } else {
      const joins = cells.length && (/^\s/.test(line) || decorated || /^(else|elif|except|finally)\b/.test(t));
      if (joins) cells[cells.length - 1].push(...comments, line);
      else cells.push([...comments, line]);
      comments = [];
      decorated = t.startsWith("@");
    }
    let i = 0;
    for (; i < line.length; i++) {
      const c = line[i];
      if (quote) {
        if (c === "\\") i++;
        else if (line.startsWith(quote, i)) {
          i += quote.length - 1;
          quote = "";
        }
      } else if (c === "#") break;
      else if (c === '"' || c === "'") {
        quote = line.startsWith(c.repeat(3), i) ? c.repeat(3) : c;
        i += quote.length - 1;
      } else if ("([{".includes(c)) depth++;
      else if (")]}".includes(c)) depth = Math.max(0, depth - 1);
    }
    backslash = i >= line.length && line.endsWith("\\") && quote.length !== 3;
    if (quote.length === 1 && !backslash) quote = "";      // an unclosed '…' ends with its line
  }
  if (comments.length) cells.length ? cells[cells.length - 1].push(...comments) : cells.push(comments);
  return cells.map((c) => c.join("\n"));
}

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

export interface DocBlock { kind: "p" | "param" | "pre" | "defs"; text: string; name?: string; items?: [string, string][] }

/** A docstring as paragraphs. Docstrings are wrapped at about 75 columns, so a
 *  paragraph's lines are joined to rewrap at the width they're shown at. A new
 *  paragraph starts at a blank line, a bullet, or a parameter's description
 *  ("weights= ...", "apply=false ...": a name from the signature followed by =);
 *  indented lines (option lists, examples) are kept as preformatted blocks. */
export function docBlocks(doc: string, sig = ""): DocBlock[] {
  const params = new Set([...(sig.match(/\(([\s\S]*)\)/)?.[1] ?? "").matchAll(/(?:^|,)\s*\**(\w+)/g)].map((m) => m[1]));
  // name -> default as written in the signature (literals only: true, 3, "x", None)
  const defaults = new Map([...(sig.match(/\(([\s\S]*)\)/)?.[1] ?? "").matchAll(/(\w+)=("[^"]*"|'[^']*'|true|false|True|False|None|-?[\d.]+)/g)]
    .map((m) => [m[1], m[2].replace(/^True$/, "true").replace(/^False$/, "false")] as [string, string]));
  const out: DocBlock[] = [];
  let cur: DocBlock | null = null;
  const pre: string[] = [];
  const flushPre = () => {
    if (!pre.length) return;
    const cut = Math.min(...pre.filter((l) => l.trim()).map((l) => l.match(/^\s*/)![0].length));
    const lines = pre.map((l) => l.slice(cut));
    const text = lines.join("\n").replace(/\s+$/, "");
    pre.length = 0;
    // an option list: `"name"   what it does` lines, with deeper-indented continuations
    const heads = lines.filter((l) => l.trim() && !/^\s/.test(l));
    const last = out[out.length - 1];
    if (last?.kind === "p" && last.text.trim() === "Arguments:" && heads.length && heads.every((l) => /^\S.*?\s{2,}\S|^\w+\s*$/.test(l))) {
      // the Arguments: block: each one as a parameter, with its default from the signature
      out.pop();
      out.push({ kind: "p", text: "Arguments" });
      let p: DocBlock | null = null;
      for (const l of lines) {
        if (!l.trim()) continue;
        const m = l.match(/^(\w+)(?:\s{2,}(\S.*))?$/);
        if (m && !/^\s/.test(l)) {
          const d = defaults.get(m[1]);
          p = { kind: "param", name: m[1], text: `${m[1]}=${d && d !== "None" ? d : ""} ${m[2] ?? ""}`.trimEnd() };
          out.push(p);
        } else if (p) p.text += " " + l.trim();
      }
      return;
    }
    if (heads.length > 1 && heads.every((l) => /^\S.*?\s{2,}\S/.test(l))) {
      const items: [string, string][] = [];
      for (const l of lines) {
        if (!l.trim()) continue;
        const m = l.match(/^(\S.*?)\s{2,}(\S.*)$/);
        if (m && !/^\s/.test(l)) items.push([m[1], m[2]]);
        else if (items.length) items[items.length - 1][1] += " " + l.trim();
      }
      out.push({ kind: "defs", text, items });
    } else {
      out.push({ kind: "pre", text });
    }
  };
  for (const line of doc.split("\n")) {
    if (!line.trim()) {
      if (pre.length) pre.push("");
      cur = null;
      continue;
    }
    if (/^\s/.test(line)) {
      cur = null;
      pre.push(line);
      continue;
    }
    flushPre();
    const param = line.match(/^(\w+)=/);
    const last = out[out.length - 1];
    if (param && params.has(param[1]) && !(cur && cur.name === param[1])) {
      cur = { kind: "param", name: param[1], text: line };
      out.push(cur);
    } else if (!cur && param && last?.kind === "param" && last.name === param[1]) {
      cur = last;                                       // the same parameter, after an example
      cur.text += " " + line;
    } else if (cur?.kind === "param" && /[.!?)]$/.test(cur.text) && /^[A-Z]/.test(line)) {
      cur = { kind: "p", text: line };                  // a parameter's text ends with its sentence
      out.push(cur);
    } else if (cur && !/^[-*\u2022] /.test(line)) {
      cur.text += " " + line;
    } else {
      cur = { kind: "p", text: line };
      out.push(cur);
    }
  }
  flushPre();
  return out;
}

/** A docstring as plain text with its paragraphs (for tooltips and the editor's hints). */
export function reflowDoc(doc: string, sig = ""): string {
  return docBlocks(doc, sig).map((b) => b.text).join("\n\n");
}

/** Text with `code` spans and a leading "name=value" set as code. */
function docText(cls: string, b: DocBlock): HTMLElement {
  const p = el("p", cls);
  let text = b.text;
  if (b.kind === "param") {
    const lead = text.match(/^\w+=(?:true|false|None|-?[\d.]+|"[^"\s]*")?/)![0];
    p.append(el("code", "help-param-name", lead));
    text = text.slice(lead.length);
  }
  text.split(/(`[^`]+`)/).forEach((s, i) => p.append(i % 2 ? el("code", "", s.slice(1, -1)) : document.createTextNode(s)));
  return p;
}

/** A docstring laid out: paragraphs, parameters and code blocks. */
export function docDom(doc: string, sig = ""): HTMLElement {
  const d = el("div", "help-doc");
  for (const b of docBlocks(doc, sig)) {
    if (b.kind === "defs") {
      const list = el("div", "help-defs");
      for (const [term, text] of b.items!) {
        list.append(el("code", "help-def-term", term), docText("help-def-text", { kind: "p", text }));
      }
      d.append(list);
    } else {
      d.append(b.kind === "pre" ? codeBlock(b.text) : docText(b.kind === "param" ? "help-param" : "help-p", b));
    }
  }
  return d;
}

/** Syntax-highlighted code (same classes as the console). */
export function codeBlock(code: string): HTMLElement {
  const pre = el("pre", "help-code");
  const tree = pythonLanguage.parser.parse(code);
  highlightCode(code, tree, classHighlighter, (text, classes) => {
    const s = document.createElement("span");
    if (classes) s.className = classes;
    s.textContent = text;
    pre.append(s);
  }, () => pre.append("\n"));
  return pre;
}

/** Score a fuzzy match of query against text (higher is better; -1 = no match). */
export function fuzzy(query: string, text: string): number {
  const q = query.toLowerCase(), t = text.toLowerCase();
  if (!q) return 0;
  const at = t.indexOf(q);
  if (at >= 0) return 1000 - at * 2 - (t.length - q.length) * 0.1 + (at === 0 ? 500 : 0);
  let score = 0, ti = 0, prev = -2;
  for (const ch of q) {
    const k = t.indexOf(ch, ti);
    if (k < 0) return -1;
    score += k === prev + 1 ? 8 : (k === 0 || /[\s_.(-]/.test(t[k - 1]) || (text[k] >= "A" && text[k] <= "Z")) ? 6 : 1;
    prev = k;
    ti = k + 1;
  }
  return score;
}

export class HelpPanel {
  private index: HelpIndex | null = null;
  private search = el("input", "help-search") as HTMLInputElement;
  private body = el("div", "help-body");
  /** The manual's reader, kept between visits: the page is large, and moving or recreating an iframe reloads it. */
  private manualView: { root: HTMLElement; frame: HTMLIFrameElement } | null = null;
  private current: string | null = null;
  private tabs = el("div", "help-tabs");
  private recipes: RecipeIndex = { books: [], recipes: [] };
  private manual: ManualSection[] | null = null;

  constructor(readonly root: HTMLElement, private host: HelpHost, private load: () => Promise<HelpIndex>) {
    root.classList.add("help");
    this.search.type = "search";
    this.search.placeholder = "Search commands and examples…";
    this.search.setAttribute("aria-label", "Search help");
    this.search.addEventListener("input", () => {
      // searching inside the gestures guide, the cookbooks or the manual stays in that tab
      if (!/^(gestures|cookbook|manual)/.test(this.current ?? "")) this.current = null;
      this.render();
    });
    this.search.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") {
        const first = this.body.querySelector<HTMLElement>("[data-cmd], .help-example button, a.help-recipe, a.help-section");
        ev.preventDefault();   // else the key goes on to press the Contents button a section gives focus to
        first?.click();
      }
    });
    // two kinds of help: the language (commands, examples) and the mouse (gestures)
    this.tabs.setAttribute("role", "tablist");
    for (const [id, label] of [["commands", "Commands"], ["gestures", "Gestures"], ["cookbooks", "Cookbooks"], ["manual", "Manual"]]) {
      const b = el("button", "", label);
      b.dataset.tab = id;
      b.setAttribute("role", "tab");
      b.onclick = () => {
        this.tabPicks++;
        this.current = id === "commands" ? null : id === "gestures" ? "gestures" : id === "cookbooks" ? "cookbook" : "manual";
        this.search.value = "";
        this.render();
      };
      this.tabs.append(b);
    }
    root.append(this.tabs, this.search, this.body);
  }

  /** tabs clicked so far: one clicked while the first show() was loading wins over its default */
  private tabPicks = 0;
  async show(topic: string | null = null) {
    const shown = this.rendered, picks = this.tabPicks;
    if (!this.index) [this.index, this.recipes] = await Promise.all([this.load(), loadRecipes()]);
    if (!topic && this.tabPicks !== picks) return this.render();   // a tab picked while it loaded
    // back to Help from another tab: as it was left; a book keeps its place, the commands list refreshes
    if (!topic && shown) return this.current === null ? this.render() : undefined;
    this.current = topic;
    if (topic) this.search.value = "";
    this.render();
    if (!topic || topic === "cookbook" || topic === "manual") this.search.focus();
  }

  /** Called when commands may have changed (new session). */
  invalidate() {
    this.index = null;
  }

  private rendered = false;

  private render(): void {
    this.rendered = true;
    const gestures = !!this.current?.startsWith("gestures");
    const cookbook = !!this.current?.startsWith("cookbook");
    const manual = !!this.current?.startsWith("manual");
    const tab = gestures ? "gestures" : cookbook ? "cookbooks" : manual ? "manual" : "commands";
    for (const b of this.tabs.querySelectorAll<HTMLElement>("button")) b.setAttribute("aria-selected", String(b.dataset.tab === tab));
    // "cookbook:<book>#<anchor>" and "manual:<anchor>" read in the panel; "cookbook" and "manual" show the contents
    const reading = (cookbook && !!this.current!.split(":")[1]?.replace(/^list$/, "")) || (manual && this.current !== "manual");
    this.search.hidden = reading;
    this.root.classList.toggle("help-book-mode", reading);
    this.search.placeholder = gestures ? "Search gestures…" : cookbook ? "Search the cookbooks…" : manual ? "Search the manual…" : "Search commands and examples…";
    const idx = this.index;
    this.body.replaceChildren();
    if (this.manualView) this.manualView.root.hidden = true;
    if (!idx) return;
    if (this.current === "gestures" || this.current?.startsWith("gestures:")) return this.renderGestures(this.current.split(":")[1]);
    if (cookbook) return reading ? this.renderCookbook(this.current!.split(":")[1]) : this.renderCookbookContents();
    if (manual) return reading ? this.renderManual(this.current!.slice("manual:".length)) : this.renderManualContents();
    if (this.current) return this.renderCommand(this.current);
    const q = this.search.value.trim();
    if (q) return this.renderSearch(q);
    const intro = el("p", "help-intro");
    intro.innerHTML = "Search above, or browse. <kbd>Cmd/Ctrl+K</kbd> searches commands, examples, nodes and values from anywhere; <code>help(name)</code> in the console shows one command.";
    const guide = el("button", "help-guide-link");
    guide.innerHTML = "<strong>Mouse and gestures</strong><span>selecting, dragging with meaning, click tools, panels — with pictures</span>";
    guide.onclick = () => {
      this.current = "gestures";
      this.render();
    };
    this.body.append(intro, guide);
    const ex = el("details", "help-group");
    ex.open = true;
    ex.append(el("summary", "", "Examples"));
    const exGroups = [...new Set(idx.examples.map((e) => e.group))];
    for (const g of exGroups) {
      const d = el("details", "help-subgroup");
      d.append(el("summary", "", g));
      for (const e of idx.examples.filter((x) => x.group === g)) d.append(this.example(e));
      ex.append(d);
    }
    this.body.append(ex);
    const cmds = el("details", "help-group");
    cmds.append(el("summary", "", `Commands (${idx.commands.length})`));
    for (const g of idx.groups) {
      const list = idx.commands.filter((c) => c.group === g);
      if (!list.length) continue;
      const d = el("details", "help-subgroup");
      d.append(el("summary", "", `${g} (${list.length})`));
      for (const c of list) d.append(this.commandLink(c));
      cmds.append(d);
    }
    this.body.append(cmds);
  }

  private renderSearch(q: string) {
    const idx = this.index!;
    const cmds = idx.commands
      .map((c) => ({ c, s: Math.max(fuzzy(q, c.name) * 2, c.doc.toLowerCase().includes(q.toLowerCase()) ? 300 : -1) }))
      .filter((x) => x.s >= 0)
      .sort((a, b) => b.s - a.s)
      .slice(0, 25);
    const exs = idx.examples
      .map((e) => ({ e, s: Math.max(fuzzy(q, e.title), fuzzy(q, e.tags) - 50, e.code.toLowerCase().includes(q.toLowerCase()) ? 400 : -1) }))
      .filter((x) => x.s >= 0)
      .sort((a, b) => b.s - a.s)
      .slice(0, 12);
    const recs = searchRecipes(q, this.recipes.recipes);
    if (!cmds.length && !exs.length && !recs.length) {
      this.body.append(el("p", "help-intro", `Nothing matches “${q}”.`));
      return;
    }
    if (cmds.length) {
      this.body.append(el("h4", "", "Commands"));
      for (const { c } of cmds) this.body.append(this.commandLink(c, true));
    }
    if (exs.length) {
      this.body.append(el("h4", "", "Examples"));
      for (const { e } of exs) this.body.append(this.example(e));
    }
    this.recipeList("In the cookbooks", recs);
  }

  /** A link that opens `topic` in the panel (Cmd/Ctrl+click: `href` in a new tab). */
  private panelLink(cls: string, href: string, topic: string, title: string, doc?: HTMLElement): HTMLAnchorElement {
    const a = el("a", `help-cmd ${cls}`) as HTMLAnchorElement;
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
    a.title = "Open in the panel (Cmd/Ctrl+click: a new tab)";
    a.onclick = (ev) => {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button !== 0) return;
      ev.preventDefault();
      this.current = topic;
      this.render();
      this.body.querySelector<HTMLElement>(".help-book-back")?.focus();
    };
    a.append(el("span", "", title));
    if (doc) a.append(doc);
    return a;
  }

  /** Links into the cookbooks, each opening the book at its recipe; `brief` leaves out the book and chapter. */
  private recipeList(heading: string, recs: Recipe[], parent: HTMLElement = this.body, brief = false) {
    if (!recs.length) return;
    if (heading) parent.append(el("h4", "", heading));
    const books = new Map(this.recipes.books.map((b) => [b.book, b.title]));
    for (const r of recs) {
      const doc = el("span", "help-cmd-doc", brief ? "" : `${books.get(r.book) ?? r.book} · ${r.chapter}`);
      if (r.level) doc.append(" ", levelIcon(r.level));
      parent.append(this.panelLink("help-recipe", recipeUrl(r), `cookbook:${r.book}#${r.id}`, r.title, doc));
    }
  }

  private missing(text: string, url: string) {
    const p = el("p", "help-intro", text);
    const a = el("a", "", "cond.org/guess") as HTMLAnchorElement;
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener";
    p.append(a, ".");
    this.body.append(p);
  }

  /** The cookbooks: search results, or one group per book listing its recipes by chapter. */
  private renderCookbookContents() {
    const { books, recipes } = this.recipes;
    if (!books.length) return this.missing("The cookbooks aren't included in this copy of GUESS. Read them at ", "https://www.cond.org/guess/manuals/cookbooks/");
    const q = this.search.value.trim();
    if (q) {
      const recs = searchRecipes(q, recipes, 30);
      if (!recs.length) this.body.append(el("p", "help-intro", `No recipe matches “${q}”.`));
      return this.recipeList("", recs);
    }
    this.body.append(el("p", "help-intro", "Short, runnable recipes, one book per field. Each code block has Run and Insert. Start with the Kitchen."));
    for (const b of books) {
      const mine = recipes.filter((r) => r.book === b.book);
      const group = el("details", "help-group");
      group.dataset.book = b.book;
      group.append(el("summary", "", `${b.title} (${mine.length})`));
      group.append(this.panelLink("help-recipe help-whole-book", bookUrl(b.book), `cookbook:${b.book}`, "The whole book", b.subtitle ? el("span", "help-cmd-doc", b.subtitle) : undefined));
      for (const ch of new Set(mine.map((r) => r.chapter))) {
        const d = el("details", "help-subgroup");
        d.append(el("summary", "", ch));
        this.recipeList("", mine.filter((r) => r.chapter === ch), d, true);
        group.append(d);
      }
      this.body.append(group);
    }
  }

  /** A cookbook in the panel ("book#anchor"), with Run and Insert on each code block. */
  private renderCookbook(target: string): void {
    const books = this.recipes.books;
    const [want, anchor] = target.split("#");
    const book = books.find((b) => b.book === want);
    if (!book) {
      this.current = "cookbook";
      return this.render();
    }
    const pick = el("select") as HTMLSelectElement;
    pick.setAttribute("aria-label", "Cookbook");
    for (const b of books) {
      const o = el("option", "", b.title) as HTMLOptionElement;
      o.value = b.book;
      o.selected = b === book;
      pick.append(o);
    }
    pick.onchange = () => {
      this.current = `cookbook:${pick.value}`;
      this.render();
    };
    this.reader("cookbook", book.title, bookUrl(book.book, anchor), "h1, h2", BOOK_CSS, this.body, pick);
  }

  /** The manual: search results (headings, then text), or one group per chapter listing its sections. */
  private renderManualContents() {
    if (!this.manual) {
      this.body.append(el("p", "help-intro", "Loading the manual…"));
      void loadManual().then((m) => {
        this.manual = m;
        if (this.current === "manual") this.render();
      });
      return;
    }
    if (!this.manual.length) return this.missing("The manual isn't included in this copy of GUESS. Read it at ", "https://www.cond.org/guess/manuals/GUESS-manual.html");
    const link = (m: ManualSection, chapter = false) => {
      const a = this.panelLink("help-section", manualUrl(m.id), `manual:${m.id}`, m.title, chapter && m.level > 1 ? el("span", "help-cmd-doc", m.chapter) : undefined);
      a.classList.toggle("help-section-sub", m.level === 3);
      return a;
    };
    const q = this.search.value.trim();
    if (q) {
      const hits = searchManual(q, this.manual);
      if (!hits.length) this.body.append(el("p", "help-intro", `No section matches “${q}”.`));
      for (const m of hits) this.body.append(link(m, true));
      return;
    }
    this.body.append(el("p", "help-intro", "The GUESS manual, by chapter. Each code block has Run and Insert."));
    let group: HTMLElement | null = null;
    for (const m of this.manual) {
      if (m.level === 1) {
        group = el("details", "help-group");
        group.append(el("summary", "", m.title));
        this.body.append(group);
      }
      group?.append(link(m));
    }
  }

  private renderManual(anchor: string) {
    const view = this.manualView;
    if (view?.frame.contentWindow) {
      view.root.hidden = false;
      view.frame.contentWindow.location.hash = anchor;       // same page: jumps without reloading
      view.root.querySelector<HTMLElement>(".help-book-back")?.focus();
      return;
    }
    const root = el("div", "help-manual-view");
    this.root.append(root);                                   // in place before the iframe starts loading
    this.reader("manual", "GUESS manual", manualUrl(anchor), "h1, h2, h3", MANUAL_CSS, root);
    this.manualView = { root, frame: root.querySelector("iframe")! };
  }

  /** A page in the panel's iframe, with Run and Insert on its code, under a bar: back to `contents`, `extra`, Open in a tab. */
  private reader(contents: string, title: string, src: string, headings: string, css: string, into: HTMLElement = this.body, ...extra: HTMLElement[]) {
    const bar = el("div", "help-book-bar");
    const back = el("button", "help-book-back", "← Contents");
    back.onclick = () => {
      this.current = contents;
      this.render();
      this.search.focus();
    };
    const frame = el("iframe", "help-book") as HTMLIFrameElement;
    frame.title = title;
    frame.src = src;
    frame.addEventListener("load", () => this.addRunButtons(frame, headings, css));
    const open = el("a", "help-book-open", "Open in a tab ↗") as HTMLAnchorElement;
    open.target = "_blank";
    open.rel = "noopener";
    open.href = frame.src;
    open.onclick = () => (open.href = frame.contentWindow?.location.href ?? open.href);   // where the reader is
    bar.append(back, ...extra, open);
    into.append(bar, frame);
  }

  /** Run and Insert under each Python block. Run also runs the section's earlier
   *  blocks that haven't been run yet: a recipe's blocks build on each other.
   *  Blocks marked norun (fragments, not examples) get neither. */
  private addRunButtons(frame: HTMLIFrameElement, headings: string, css: string) {
    const doc = frame.contentDocument;
    if (!doc?.head) return;
    const style = doc.createElement("style");
    style.textContent = css;
    doc.head.append(style);
    const ran = new WeakSet<Element>();
    const code = (pre: Element) => (pre.textContent ?? "").trimEnd();
    let recipe: { pre: Element; mark: HTMLElement }[] = [];
    for (const node of doc.querySelectorAll(`${headings}, div.sourceCode`)) {
      if (node.tagName !== "DIV") {
        recipe = [];
        continue;
      }
      const pre = node.querySelector("pre.python:not(.norun)");
      if (!pre) continue;
      const bar = doc.createElement("div");
      bar.className = "guess-run";
      const mark = doc.createElement("span");
      mark.className = "ran";
      const before = recipe.slice();
      recipe.push({ pre, mark });
      const run = doc.createElement("button");
      run.className = "go";
      run.textContent = "▶ Run";
      run.title = before.length ? "Run in GUESS (with this recipe's earlier blocks, if not run yet)" : "Run in GUESS";
      run.onclick = async () => {
        const todo = [...before.filter((b) => !ran.has(b.pre)), { pre, mark }];
        for (const b of todo) ran.add(b.pre);           // claimed now, so a second click doesn't queue them again
        for (const [i, b] of todo.entries()) {
          b.mark.textContent = "running…";
          for (const cell of splitStatements(code(b.pre)))
            if ((await this.host.run(cell)) === false) {
              for (const u of todo.slice(i)) {
                ran.delete(u.pre);
                u.mark.textContent = "";
              }
              return;
            }
          b.mark.textContent = "✓ ran";                  // only once its cells have all finished
        }
      };
      const ins = doc.createElement("button");
      ins.textContent = "Insert";
      ins.title = "Put this code in the working cell";
      ins.onclick = () => this.host.insert(code(pre));
      bar.append(mark, ins, run);
      node.after(bar);
    }
  }

  /** The illustrated guide to direct manipulation; `focus` scrolls to one card. */
  private renderGestures(focus?: string) {
    this.body.append(el("p", "help-intro", "Everything you do with the mouse also appears as Gython in the console, so it can be read, undone (Cmd/Ctrl+Z) and run again."));
    const q = this.search.value.trim().toLowerCase();
    let target: HTMLElement | null = null;
    for (const sec of GESTURE_SECTIONS) {
      const items = sec.items.filter((g) => !q || `${g.title} ${g.how} ${g.what} ${g.when ?? ""}`.toLowerCase().includes(q));
      if (!items.length) continue;
      this.body.append(el("h4", "", sec.title));
      for (const g of items) {
        const card = this.gestureCard(g);
        if (g.id === focus) {
          card.classList.add("flash");
          target = card;
        }
        this.body.append(card);
      }
    }
    if (target) requestAnimationFrame(() => target!.scrollIntoView({ block: "start", behavior: "smooth" }));
  }

  private gestureCard(g: Gesture): HTMLElement {
    const card = el("section", "gesture");
    card.id = `gesture-${g.id}`;
    card.append(el("div", "gesture-title", g.title));
    if (g.when) card.append(el("div", "gesture-when", g.when));
    if (g.img) {
      const img = el("img", "gesture-img") as HTMLImageElement;
      img.src = `help/${g.img}.png`;
      img.alt = g.title;
      img.loading = "lazy";
      card.append(img);
    }
    const how = el("div", "gesture-how");
    how.append(el("span", "gesture-label", "Do"), document.createTextNode(g.how));
    const what = el("div", "gesture-what");
    what.append(el("span", "gesture-label", "Then"), document.createTextNode(g.what));
    card.append(how, what);
    return card;
  }

  private renderCommand(name: string) {
    const idx = this.index!;
    const c = idx.commands.find((x) => x.name === name);
    const back = el("button", "help-back", "← All help");
    back.onclick = () => {
      this.current = null;
      this.render();
    };
    this.body.append(back);
    if (!c) {
      this.body.append(el("p", "help-intro", `No command named ${name}.`));
      return;
    }
    this.body.append(el("div", "help-group-name", c.group));
    this.body.append(codeBlock(c.sig));
    this.body.append(c.doc ? docDom(c.doc, c.sig) : el("div", "help-doc", "(no description)"));
    const act = el("div", "help-actions");
    const ins = el("button", "", "Insert");
    ins.onclick = () => this.host.insert(`${c.name}(`);
    const src = el("button", "", "Show source");
    src.title = "Print this command's Python code in the console";
    src.onclick = () => this.host.run(`showSource(${c.name})`);
    act.append(ins, src);
    this.body.append(act);
    const related = idx.examples.filter((e) => new RegExp(`\\b${c.name}\\b`).test(e.code));
    if (related.length) {
      this.body.append(el("h4", "", "Examples"));
      for (const e of related) this.body.append(this.example(e));
    }
    const word = new RegExp(`\\b${c.name}\\(`);
    this.recipeList("In the cookbooks", this.recipes.recipes.filter((r) => word.test(r.code)).slice(0, 8));
    const sameGroup = idx.commands.filter((x) => x.group === c.group && x.name !== c.name).slice(0, 30);
    if (sameGroup.length) {
      this.body.append(el("h4", "", "Related commands"));
      const wrap = el("div", "help-related");
      for (const x of sameGroup) wrap.append(this.commandLink(x, false, true));
      this.body.append(wrap);
    }
  }

  private commandLink(c: HelpCommand, withDoc = false, compact = false): HTMLElement {
    const b = el("button", compact ? "help-cmd compact" : "help-cmd");
    b.dataset.cmd = c.name;
    b.append(el("code", "", compact ? c.name : c.sig));
    if (!compact) b.append(el("span", "help-cmd-doc", (withDoc ? c.doc : c.doc).split("\n")[0]));
    b.onclick = () => {
      this.current = c.name;
      this.render();
      this.root.scrollTop = 0;
    };
    return b;
  }

  private example(e: HelpExample): HTMLElement {
    const box = el("div", "help-example");
    const head = el("div", "help-example-head");
    head.append(el("span", "", e.title));
    const ins = el("button", "", "Insert");
    ins.title = "Put this code in the working cell";
    ins.onclick = () => this.host.insert(e.code);
    const run = el("button", "", "Run");
    run.onclick = () => this.host.run(e.code);
    head.append(ins, run);
    box.append(head, codeBlock(e.code));
    return box;
  }
}
