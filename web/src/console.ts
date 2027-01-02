// The interactive console: a CodeMirror "working cell" at the bottom (Shift+Enter
// runs it) above which executed cells stack up with their output. Output spans
// are linked to graph elements; an executed cell can be pulled back into the
// working cell to edit and run again.
import { redactKeys } from "./llm";
import { reflowDoc } from "./help";
import { markdown } from "./dock";
import { Compartment, EditorState, Prec, StateEffect, StateField, type Extension } from "@codemirror/state";
import {
  Decoration, type DecorationSet, EditorView, MatchDecorator, ViewPlugin, type ViewUpdate, WidgetType, hoverTooltip, keymap, placeholder, drawSelection, tooltips, showTooltip, rectangularSelection,
  crosshairCursor, type Command, type Tooltip,
} from "@codemirror/view";
import { highlightSelectionMatches, searchKeymap } from "@codemirror/search";
import { vim } from "@replit/codemirror-vim";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { bracketMatching, indentOnInput, indentUnit, syntaxHighlighting, syntaxTree } from "@codemirror/language";
import { python, pythonLanguage } from "@codemirror/lang-python";
import {
  acceptCompletion, autocompletion, closeBrackets, closeBracketsKeymap, completionKeymap, completionStatus,
  startCompletion, type CompletionContext, type CompletionResult,
} from "@codemirror/autocomplete";
import { classHighlighter, highlightCode } from "@lezer/highlight";
import type { Seg } from "./protocol";
import { closeWidget, openWidget, type LiveSpot } from "./livewidgets";
import { Ring, type RingMsg } from "./progress";
import { lineHover, runText, tidyOutput } from "./outruns";

/** a node, an edge, or a hull (a shape drawn by encircle) */
export type Item = ["n" | "e" | "h", number];

export interface ConsoleHost {
  /** Run code; `cell` is the console cell number it belongs to. */
  run(code: string, cell: number, quiet?: boolean): Promise<boolean>;
  completions(text: string): Promise<{ prefix: string; items: string[] }>;
  /** every node name in the graph (a node argument's search) */
  nodeNames?(): string[];
  /** Hovering a documented name in an executed cell. */
  doc(name: string | null, ev: MouseEvent | null): void;
  interrupt(): void;
  /** items === null means the pointer left all linked output. */
  hover(items: Item[] | null, el: HTMLElement | null, ev: MouseEvent | null): void;
  context(items: Item[], ev: MouseEvent, expr?: string): void;
  /** Clicking linked output (a node, an edge or a group). */
  click(items: Item[], ev: MouseEvent, expr?: string): void;
  /** Hovering a cell's number: show what it changed (null: left it). */
  cellHover?(cell: number | null): void;
  /** Hovering a name or a query in executed code: what it means now (null: left it). */
  peek?(expr: string | null, ev: MouseEvent | null): void;
  /** Pin a watched cell's output in a side panel; onClose runs when the panel is closed. */
  pin?(id: string, title: string, onClose: () => void): HTMLElement;
  unpin?(id: string): void;
  /** Hovering a table row that stands for a saved state: preview it on the display
   *  (null: left it; keep: it is being loaded for real, so leave the display as it is). */
  preview?(state: string | null, keep?: boolean): void;
  /** Hovering a row whose link is highlightOnly(expr) or colorize(field): preview it (null: end it) */
  previewHighlight?(expr: string | null): void;
  /** Hovering a row with a kept preview (session.keep_preview): show it (null: end it) */
  previewKept?(key: string | null): void;
  /** A cell was deleted: drop its commands from the session's history. */
  forget?(cell: number): void;
  /** After every command and watched-cell refresh (e.g. the history panel follows). */
  afterRun?(): void;
  /** The values in the last cell that widgets can change (null: it can't be replaced). */
  liveSpots?(code: string, cell: number): Promise<LiveSpot[] | null>;
  /** code with keyword `name` of the call opening at `at` set to value (null: removed) */
  setArg?(code: string, at: number, name: string, value: string | null): Promise<string>;
  /** Undo the last cell and run `code` in its place, as the same cell. */
  replace?(code: string, cell: number): Promise<boolean>;
  /** Whether a language model is set up (the footer hint mentions Option/Alt+Enter then). */
  aiReady?(): Promise<boolean>;
  /** Option/Alt+Enter: ask the language model for code for this request. */
  ask?(request: string, context: { recent: string[]; error: string | null }, signal: AbortSignal):
    Promise<{ code: string; model: string; problems: string[] }>;
}

const MAX_TIP_ITEMS = 15;
const MAX_CELLS = 300;

type ExportCell = { n: number; code: string; output: string; /** the output as static HTML (for the report) */ html: string; failed: boolean; undone: boolean; hidden: boolean; secs?: number;
                    /** pictures of the network in its output (saveState, snapshot), as HTML */
                    pictures: string[] };

interface Cell {
  root: HTMLElement;
  out: HTMLElement;
  n: number;
}

export class Console {
  private out: HTMLElement;
  private inputBox: HTMLElement;
  private view: EditorView;
  private history: string[] = [];
  /** edits made to recalled commands while browsing history (cleared on run) */
  private recalledEdits = new Map<number, string>();
  private hpos = 0;
  private draft = "";
  private _busy = false;
  /** a cell is running */
  get busy() {
    return this._busy;
  }
  private queue: Promise<unknown> = Promise.resolve();
  /** commands run before start-up finished (restoring the saved session), from the editor,
   *  menus or toolbars: they wait here and run after it, in order, so the restore doesn't
   *  land on top of them. null: started */
  private early: (() => void)[] | null = [];

  /** Run now, or hold until start-up has finished (see early); a note says so unless hidden. */
  private whenStarted<T>(code: string, hidden: boolean, go: () => Promise<T>): Promise<T> {
    if (!this.early) return go();
    if (!hidden) this.note(`Runs once GUESS has started: ${code.split("\n")[0].slice(0, 60)}${code.includes("\n") || code.length > 60 ? " …" : ""}`);
    return new Promise<T>((resolve, reject) => this.early!.push(() => go().then(resolve, reject)));
  }
  private cellCount = 0;
  /** where output goes while a cell runs (null: loose output, e.g. from timers) */
  private current: HTMLElement | null = null;
  private currentCell: HTMLElement | null = null;
  private currentCode = "";
  private hot: HTMLElement | null = null;
  private linkedEls: HTMLElement[] = [];
  private lastText: HTMLElement | null = null;
  docs: Record<string, string> = {};
  private vimMode = new Compartment();
  private edgeOpMode = new Compartment();     // the edge operators drawn as arrows (with ligatures on)
  /** the code box's hint: demo() on a first visit, then commands suited to the graph, in turn */
  private hintComp = new Compartment();
  private hints: string[] = [];
  private hintAt = 0;
  private hintTimer = 0;
  private newcomer = false;
  private runsThisVisit = 0;
  /** watched cells: re-run (quietly, in place) after every other command */
  private watched = new Map<HTMLElement, { code: string; n: number; out: HTMLElement; cellOut: HTMLElement; pinned: boolean }>();
  private selTimer = 0;
  /** the last cell while its values can be changed in place (see livewidgets.ts) */
  private live: { cell: Cell; code: string; spots: LiveSpot[] } | null = null;
  private livePending: { i: number; text: string } | null = null;
  private liveBusy = false;
  private liveEdits: { at: number; name: string; value: string | null }[] = [];
  private liveEditing = false;
  private findBar = el("div", "console-find");
  private findInput = el("input") as HTMLInputElement;
  private findCount = el("span", "console-find-count");

  /** the saved state a hovered table row is previewing, if any */
  private previewing: string | null = null;
  private previewTimer = 0;

  /** Hovering a row of a table whose rows stand for saved states (bestLayout):
   *  preview that state after a short pause (so sweeping across rows doesn't
   *  start an animation for each), and go back when the pointer leaves. */
  private previewRow(tr: Element | null) {
    const link = tr?.classList.contains("preview-row") && !tr.closest(".stale")
      ? tr.querySelector<HTMLElement>("[data-preview], [data-highlight], [data-kept]") : null;
    const state = link?.dataset.preview ?? null, expr = link?.dataset.highlight ?? null, kept = link?.dataset.kept ?? null;
    const key = state ?? (expr && `h:${expr}`) ?? (kept && `v:${kept}`);
    if (key === this.previewing) return;
    const was = this.previewing;
    clearTimeout(this.previewTimer);
    this.previewing = key;
    this.previewTimer = window.setTimeout(() => {
      const wasHighlight = !!was?.startsWith("h:"), wasKept = !!was?.startsWith("v:");
      if (wasHighlight && !expr) this.host.previewHighlight?.(null);
      if (wasKept && !kept) this.host.previewKept?.(null);
      if (was && !wasHighlight && !wasKept && !state) this.host.preview?.(null);
      if (kept) this.host.previewKept?.(kept);
      if (expr) this.host.previewHighlight?.(expr);
      if (state) this.host.preview?.(state);
    }, key ? 150 : 100);
  }

  constructor(root: HTMLElement, private host: ConsoleHost) {
    root.classList.add("console");
    this.out = el("div", "console-out");
    // at the end, the console stays at the end when it changes size (a panel docked below it,
    // the find bar, the window); scrolled up to read something, it stays where it is
    // (a failed cell's code going back into the input box shrinks it too). A scroll event can
    // arrive after the resize, so "at the end" is measured against the height it had before.
    let atEnd = true, height = 0;
    this.out.addEventListener("scroll", () => {
      atEnd = this.out.scrollHeight - this.out.scrollTop - (height || this.out.clientHeight) < 8;
    });
    new ResizeObserver(() => {
      if (atEnd) this.scroll();
      height = this.out.clientHeight;
    }).observe(this.out);
    this.findInput.type = "search";
    this.findInput.placeholder = "Find in output…";
    this.findInput.oninput = () => this.applyFind();
    this.findInput.onkeydown = (ev) => {
      if (ev.key === "Escape") {
        ev.stopPropagation();
        this.closeFind();
      }
    };
    const findClose = el("button", "console-find-close");
    findClose.textContent = "✕";
    findClose.title = "Close (Esc)";
    findClose.onclick = () => this.closeFind();
    this.findBar.append(this.findInput, this.findCount, findClose);
    this.findBar.hidden = true;
    root.append(this.findBar);
    let lig = true, font = "", size = 0;
    try {
      lig = localStorage.getItem("guess.ligatures") !== "0";
      font = localStorage.getItem("guess.codeFont") ?? "";
      size = Number(localStorage.getItem("guess.codeSize")) || 0;
    } catch {
      /* no storage: the defaults */
    }
    document.body.classList.toggle("ligatures", lig);
    applyCodeFont(font);
    if (size) document.body.style.setProperty("--code-size", `${size}px`);
    this.inputBox = el("div", "console-in");
    const gutter = el("div", "cell-gutter");
    gutter.textContent = "▶";
    gutter.title = "Run (Shift+Enter)";
    gutter.onclick = () => this.runEditor();
    const hint = el("div", "cell-hint");
    const setHint = (ai: boolean) => {
      hint.textContent = `Shift+Enter runs${ai ? ` · ${/Mac|iPhone|iPad/.test(navigator.platform) ? "Option" : "Alt"}+Enter asks the AI` : ""} · Tab completes · ↑ history · Esc stops`;
    };
    setHint(false);
    // the AI part only once a language model is set up (checked again on each focus)
    const checkAi = () => void this.host.aiReady?.().then(setHint, () => setHint(false));
    checkAi();
    this.inputBox.addEventListener("focusin", checkAi);
    const editorBox = el("div", "cell-editor");
    this.inputBox.append(gutter, editorBox, hint);
    root.append(this.out, this.inputBox);
    try {
      this.history = JSON.parse(localStorage.getItem("guess.history") || "[]");
    } catch {
      this.history = [];
    }
    this.hpos = this.history.length;
    this.view = new EditorView({ parent: editorBox, state: EditorState.create({ extensions: this.extensions() }) });

    root.addEventListener("click", (ev) => {
      const t = ev.target as HTMLElement;
      if (window.getSelection()?.toString()) return;
      if (t.closest("[data-k], button, .cell-code, .console-in")) return;
      this.focus();
    });
    this.out.addEventListener("mouseover", (ev) => {
      const fn = (ev.target as HTMLElement).closest<HTMLElement>(".fn");
      const peek = fn ? null : this.peekAt(ev.target as HTMLElement);
      if (!peek) this.host.doc(fn ? fn.dataset.doc ?? fn.textContent : null, fn ? ev : null);
      this.setPeek(peek, ev);
      lineHover(ev.target as HTMLElement);
      this.onOver(ev);
      this.previewRow((ev.target as HTMLElement).closest("tr"));
    });
    this.out.addEventListener("mousemove", (ev) => {
      if (this.hot) this.host.hover(collect(this.hot), this.hot, ev);
    });
    this.out.addEventListener("mouseleave", (ev) => {
      this.previewRow(null);
      lineHover(this.out);
      this.setHot(null, null);
      this.setPeek(null, ev);
    });
    this.out.addEventListener("click", (ev) => {
      const v = (ev.target as HTMLElement).closest<HTMLElement>(".live-val");
      if (v && this.live) {
        ev.stopPropagation();
        this.openLive(Number(v.dataset.spot), v);
        return;
      }
      // anywhere in a previewing row runs its link
      const run = (ev.target as HTMLElement).closest<HTMLElement>("[data-run]")
        ?? (ev.target as HTMLElement).closest("tr.preview-row")?.querySelector<HTMLElement>("[data-run]") ?? null;
      if (run && !run.closest(".stale") && !window.getSelection()?.toString()) {
        ev.stopPropagation();
        clearTimeout(this.previewTimer);
        this.host.preview?.(null, true);
        if (run.dataset.highlight) this.host.previewHighlight?.(null);    // the click's own highlight takes over
        if (run.dataset.kept) this.host.previewKept?.(null);
        // still over the row: don't preview it again; leaving it has nothing to undo
        this.previewing = run.dataset.preview ?? (run.dataset.highlight ? `h:${run.dataset.highlight}` : null)
          ?? (run.dataset.kept ? `v:${run.dataset.kept}` : null);
        void this.submit(run.dataset.run!);
        return;
      }
      const t = (ev.target as HTMLElement).closest<HTMLElement>("[data-k]");
      if (!t || t.closest(".stale") || t.classList.contains("gone") || window.getSelection()?.toString()) return;
      this.host.click(collect(t), ev, t.dataset.q);
    });
    this.out.addEventListener("contextmenu", (ev) => {
      // right-click on selected output: act on the nodes and edges selected
      const picked = this.selectedItems(ev.target as Node);
      if (picked) {
        ev.preventDefault();
        if (picked.length) this.host.context(picked, ev);
        return;
      }
      const t = (ev.target as HTMLElement).closest<HTMLElement>("[data-k]");
      if (!t || t.closest(".stale") || t.classList.contains("gone")) return;
      ev.preventDefault();
      this.host.context(collect(t), ev, t.dataset.q);
    });
  }

  // ---- the working cell ----------------------------------------------------------
  private extensions(): Extension[] {
    const run: Command = () => {
      this.runEditor();
      return true;
    };
    const escape: Command = () => {
      if (this.asking) {
        this.asking.abort();
        return true;
      }
      if (!this.busy) return false;
      this.host.interrupt();
      return true;
    };
    // ↑ on the first line of the cell recalls the previous command; ↓ on the last
    // line goes forward again, back to the unsaved cell (kept intact); at that
    // cell ↓ does nothing. Inside a cell the arrows just move between lines.
    const lineOf = (v: EditorView) => v.state.doc.lineAt(v.state.selection.main.head).number;
    const up: Command = (v) => {
      if (completionStatus(v.state) || !v.state.selection.main.empty || lineOf(v) > 1) return false;
      this.recall(-1);
      return true;
    };
    const down: Command = (v) => {
      if (completionStatus(v.state) || !v.state.selection.main.empty || lineOf(v) < v.state.doc.lines) return false;
      if (this.hpos < this.history.length) this.recall(1);
      return true; // at the present cell: nothing
    };
    const tab: Command = (v) => {
      if (completionStatus(v.state) === "active") return acceptCompletion(v);
      const sel = v.state.selection.main;
      const before = lineBefore(v.state, sel.head);
      if (!sel.empty || !/[\w.]$/.test(before)) return false; // indent
      void this.tabComplete(v, before);
      return true;
    };
    let vimOn = false;
    try {
      vimOn = localStorage.getItem("guess.vim") === "1";
    } catch {
      /* storage unavailable */
    }
    return [
      errorMarks,
      this.vimMode.of(vimOn ? vim() : []),
      this.edgeOpMode.of(this.ligatures ? edgeOpGlyphs : []),
      history(),
      drawSelection(),
      EditorState.allowMultipleSelections.of(true),
      rectangularSelection(),
      crosshairCursor(),
      highlightSelectionMatches(),
      // the editor sits in a scroll box; keep popups from being clipped by it
      tooltips({ position: "fixed", parent: document.body }),
      indentUnit.of("    "),
      EditorState.tabSize.of(4),
      python(),
      syntaxHighlighting(classHighlighter),
      bracketMatching(),
      closeBrackets(),
      indentOnInput(),
      EditorView.lineWrapping,
      this.hintComp.of(placeholder(this.firstHint())),
      autocompletion({
        // with typing help off, the list only opens when asked for (Tab)
        override: [(ctx) => (this.typingHelp || ctx.explicit ? this.complete(ctx) : null)],
        activateOnTyping: true,
        icons: false,
        maxRenderedOptions: 80,
        // a color's square or a color scale's strip beside it in the list
        addToOptions: [{
          position: 60,
          render: (c) => {
            const name = c.label.replace(/^(['"])(.*)\1$/, "$2");
            const pal = paletteCss(c.label);
            const col = pal ? null : colorTable[name.toLowerCase()];
            return pal || col ? codeSwatch(pal ?? col!, name, !!pal) : null;
          },
        }],
      }),
      Prec.highest(keymap.of([
        { key: "Shift-Enter", run },
        { key: "Mod-Enter", run },
        { key: "Alt-Enter", run: () => (void this.askModel(), true) },
        { key: "Escape", run: escape },
        { key: "Ctrl-l", run: () => (this.clear(), true) },
      ])),
      Prec.high(keymap.of([
        { key: "Tab", run: tab },
        { key: "ArrowUp", run: up },
        { key: "ArrowDown", run: down },
      ])),
      keymap.of([...closeBracketsKeymap, ...completionKeymap, ...historyKeymap, ...searchKeymap, indentWithTab, ...defaultKeymap]),
      this.signatureHelp(),
      hoverTooltip((view, pos) => {
        const w = view.state.wordAt(pos);
        if (!w) return null;
        const name = view.state.sliceDoc(w.from, w.to);
        const doc = this.termDoc(view.state.sliceDoc(0, w.from), name) ?? this.docs[name];
        if (!doc || view.state.sliceDoc(w.from - 1, w.from) === ".") return null;
        return {
          pos: w.from, end: w.to, above: true,
          create: () => ({ dom: docDom(doc) }),
        };
      }, { hoverTime: 400 }),
      EditorView.contentAttributes.of({ "aria-label": "GUESS code cell", autocapitalize: "off", spellcheck: "false" }),
    ];
  }

  /** A term's doc when `name` at `pos` is in term position of a model call (ergm(edges + gwesp(0.5))):
   *  inside the model command or offset/B/Dyads, not inside a term's own parentheses. */
  private termDoc(before: string, name: string): string | undefined {
    const doc = this.docs[`ergm.${name}`];
    if (!doc) return undefined;
    const models = new Set((this.docs.__formula_commands__ ?? "").split(" "));
    let text = before.slice(-3000);
    for (let call = enclosingCall(text); call; call = enclosingCall(text)) {
      if (models.has(call.name)) return doc;
      if (!["offset", "B", "Dyads"].includes(call.name)) return undefined;
      text = text.slice(0, text.length - call.offsetFromEnd - call.name.length);
    }
    return undefined;
  }

  /** Parameter hints: inside `name(`, show its signature with the current argument in bold. */
  private signatureHelp(): Extension {
    const compute = (state: EditorState): Tooltip | null => {
      const sel = state.selection.main;
      if (!sel.empty || !this.typingHelp) return null;
      const call = enclosingCall(state.sliceDoc(Math.max(0, sel.head - 3000), sel.head));
      if (!call) return null;
      const open = sel.head - call.offsetFromEnd;
      const doc = this.termDoc(state.sliceDoc(0, open - call.name.length), call.name) ?? this.docs[call.name];
      if (!doc) return null;
      const sig = doc.split("\n")[0];
      return {
        pos: open, above: true, strictSide: true, arrow: false,
        create: () => ({ dom: sigDom(sig, call.name, call.arg, call.keyword) }),
      };
    };
    return StateField.define<Tooltip | null>({
      create: compute,
      update: (old, tr) => (tr.docChanged || tr.selection ? compute(tr.state) : old),
      provide: (f) => showTooltip.from(f),
    });
  }

  /** First visit (nothing remembered in this browser): suggest the tour. */
  private firstHint(): string {
    try {
      this.newcomer = !localStorage.getItem("guess.visited");
      localStorage.setItem("guess.visited", "1");
    } catch {
      this.newcomer = false;
    }
    this.hintTimer = window.setInterval(() => {
      if (!this.view?.state.doc.length && !this.busy) this.nextHint();
    }, 12_000);
    return this.newcomer ? "Gython — new here? try demo()" : "Gython — e.g. help()";
  }

  /** Commands suited to the graph showing now (short ones; they rotate in the hint). */
  setHints(hints: string[]) {
    this.hints = hints.filter((h) => h.length <= 40);
    this.hintAt = 0;
    if (!this.showingDemoHint()) this.nextHint();
  }

  /** A newcomer keeps seeing demo() until they run it or a few other commands. */
  private showingDemoHint() {
    return this.newcomer && this.runsThisVisit < 4;
  }

  private nextHint() {
    if (this.showingDemoHint() || !this.hints.length || !this.view) return;
    const h = this.hints[this.hintAt++ % this.hints.length];
    this.view.dispatch({ effects: this.hintComp.reconfigure(placeholder(`Gython — e.g. ${h}`)) });
  }

  private toggleWatch(root: HTMLElement, code: string, n: number, out: HTMLElement, btn: HTMLElement) {
    const w = this.watched.get(root);
    if (w) {
      if (w.pinned) this.togglePin(root);
      this.watched.delete(root);
      root.classList.remove("watched");
      btn.textContent = "Watch";
    } else {
      this.watched.set(root, { code, n, out, cellOut: out, pinned: false });
      root.classList.add("watched");
      btn.textContent = "Unwatch";
    }
  }

  /** Pin a watched cell: its live output moves to a side panel that stays in
   *  view while the console scrolls; closing the panel (or Unpin) brings it back. */
  private togglePin(root: HTMLElement) {
    const w = this.watched.get(root);
    if (!w || !this.host.pin) return;
    const id = `watch-${w.n}`;
    const btn = root.querySelector<HTMLElement>(".cell-pin");
    const unpinned = () => {
      w.pinned = false;
      w.out = w.cellOut;
      root.classList.remove("pinned");
      if (btn) btn.textContent = "Pin";
      void this.refreshWatched(root);
    };
    if (w.pinned) {
      this.host.unpin?.(id);      // its onClose restores the cell
      return;
    }
    const line = w.code.split("\n").find((l) => l.trim()) ?? "";
    const body = this.host.pin(id, `[${w.n}] ${line.length > 40 ? line.slice(0, 39) + "…" : line}`, unpinned);
    body.classList.add("watch-body");
    w.out = body;
    w.pinned = true;
    root.classList.add("pinned");
    w.cellOut.replaceChildren();
    const note = el("div", "note");
    note.textContent = "Pinned to the side panel (live).";
    w.cellOut.append(note);
    if (btn) btn.textContent = "Unpin";
    void this.refreshWatched(root);
  }

  /** Re-run watched cells now (in order with other commands): all of them, or one. */
  refreshWatched(only?: HTMLElement): Promise<unknown> {
    const run = this.queue.then(() => this.runWatched(only ? (r) => r === only : undefined));
    this.queue = run.catch(() => false);
    return run;
  }

  /** The display selection changed: refresh watched cells that use `sel`
   *  (after a short pause, so dragging a box doesn't re-run them constantly). */
  selectionChanged() {
    clearTimeout(this.selTimer);
    if (![...this.watched.values()].some((w) => /\bsel\b/.test(w.code))) return;
    this.selTimer = window.setTimeout(() => {
      const uses = new Set([...this.watched].filter(([, w]) => /\bsel\b/.test(w.code)).map(([r]) => r));
      const run = this.queue.then(() => this.runWatched((r) => uses.has(r)));
      this.queue = run.catch(() => false);
    }, 200);
  }

  private async runWatched(which?: (root: HTMLElement) => boolean) {
    for (const [root, w] of [...this.watched]) {
      if (!root.isConnected) {
        if (w.pinned) this.host.unpin?.(`watch-${w.n}`);
        this.watched.delete(root);
        continue;
      }
      if (which && !which(root)) continue;
      w.out.replaceChildren();
      this.current = w.out;
      this.currentCell = root;
      this.currentCode = w.code;
      this.lastText = null;
      root.classList.add("refreshing");
      try {
        const ok = await this.host.run(w.code, w.n, true);
        root.classList.toggle("failed", !ok);
      } finally {
        root.classList.remove("refreshing");
        this.current = null;
        this.currentCell = null;
        tidyOutput(w.out, w.code.split("\n").length);
      }
    }
    this.host.afterRun?.();
  }

  /** The executed cells, for notebook and report export. */
  cellsForExport(): ExportCell[] {
    const showMoves = this.out.classList.contains("show-moves");
    return [...this.archived, ...[...this.out.querySelectorAll<HTMLElement>(".cell:not(.pending)")].map((c) => this.exportCell(c))]
      .map((c) => ({ ...c, hidden: c.hidden && !showMoves }));
  }

  /** The console's log for a saved session (.guess) or the browser's autosave: each kept
   *  cell's code, its output as text and its pictures (PNG). Failed and undone cells are left out.
   *  shortcut: a live picture (snapshot(live=true)) is drawn, not an image, so it isn't kept. */
  sessionLog(): LogCell[] {
    return this.cellsForExport().filter((c) => !c.undone).map((c) => {
      const pictures = c.pictures.flatMap((h) => {
        const f = new DOMParser().parseFromString(h, "text/html").querySelector("figure");
        const src = f?.querySelector("img")?.getAttribute("src");
        if (!f || !src) return [];
        return [{ src, label: f.querySelector("figcaption b")?.textContent ?? "", caption: f.querySelector("figcaption span")?.textContent ?? "",
                  ...(f.dataset.state !== undefined ? { state: f.dataset.state } : {}) }];
      });
      return { n: c.n, code: c.code, output: c.output.slice(0, 50_000), ...(c.hidden ? { hidden: true } : {}), ...(pictures.length ? { pictures } : {}) };
    });
  }

  /** A saved session's log, shown as it was (not run again): before the running cell (the one
   *  opening the session), else at the end. The file may come from anyone: only text and PNG
   *  pictures are used, and %md goes through markdown(), which never parses HTML. */
  restoreLog(cells: unknown, title: string) {
    if (!Array.isArray(cells) || !cells.length) return;
    const str = (v: unknown, max = 50_000) => (typeof v === "string" ? v.slice(0, max) : "");
    const block = el("div", "restored-log");
    const head = el("div", "restored-head");
    head.textContent = title;
    block.append(head);
    for (const c of cells.slice(0, 2000)) {
      if (!c || typeof c !== "object") continue;
      const code = str((c as LogCell).code), output = str((c as LogCell).output);
      const root = el("div", "cell restored");
      if (Number.isFinite((c as LogCell).n)) root.dataset.n = String((c as LogCell).n);
      const h = el("div", "cell-head"), num = el("span", "cell-num");
      num.textContent = root.dataset.n ? `[${root.dataset.n}]` : "";
      const src = el("div", "cell-code echo");
      src.dataset.code = code;
      if (isMarkdown(code)) {
        root.classList.add("md-cell");
        src.classList.add("w-markdown");
        src.append(markdown(code.replace(/^.*\n?/, "")));
      } else {
        src.append(this.renderCode(code));
        src.title = "Double-click to edit";
        src.ondblclick = () => this.edit(code);
      }
      h.append(num, src);
      const out = el("div", "cell-out");
      if (output) {
        // runs of tab-separated lines were tables: drawn as tables again (text only)
        let rows: string[][] = [];
        const flush = () => {
          if (!rows.length) return;
          const t = el("table", "out-tbl");
          rows.forEach((r, i) => {
            const tr = el("tr");
            for (const c of r) tr.append(Object.assign(el(i ? "td" : "th"), { textContent: c }));
            t.append(tr);
          });
          out.append(t);
          rows = [];
        };
        let text: string[] = [];
        const flushText = () => {
          if (text.join("").trim()) out.append(Object.assign(el("div", "result restored-out"), { textContent: text.join("\n") }));
          text = [];
        };
        for (const line of output.split("\n")) {
          if (line.includes("\t")) { flushText(); rows.push(line.split("\t")); }
          else { flush(); text.push(line); }
        }
        flush();
        flushText();
      }
      const pics = Array.isArray((c as LogCell).pictures) ? (c as LogCell).pictures! : [];
      const row = el("div", "result inline-pictures");
      for (const p of pics.slice(0, 24)) {
        const pic = str(p?.src, 2_000_000);
        if (!pic.startsWith("data:image/png;base64,")) continue;
        const fig = el("figure", "tile");
        const img = el("img", "tile-svg") as HTMLImageElement;
        img.src = pic;
        img.alt = `${str(p.label, 200)}: ${str(p.caption, 200)}`;
        const cap = el("figcaption");
        cap.append(Object.assign(el("b"), { textContent: str(p.label, 200) }), Object.assign(el("span"), { textContent: str(p.caption, 200) }));
        fig.append(img, cap);
        const state = str(p.state, 200);
        if (state) {
          fig.dataset.state = state;
          fig.title = `Click: loadState(${JSON.stringify(state)})`;
          fig.tabIndex = 0;
          fig.setAttribute("role", "button");
          fig.onclick = () => void this.submit(`loadState(${JSON.stringify(state)})`);
        }
        row.append(fig);
      }
      if (row.childElementCount) out.append(row);
      if (!out.childElementCount) root.classList.add("empty");
      if ((c as LogCell).hidden) root.classList.add("minimized", "user-hidden");
      root.append(h, out);
      block.append(root);
    }
    if (this.currentCell?.isConnected) this.currentCell.before(block);
    else this.out.append(block);
    this.scroll();
  }

  /** Cells gone from the page (Ctrl+L, or past MAX_CELLS), still exported.
   *  shortcut: kept in memory without a cap; cap it if very long sessions run out of memory. */
  private archived: ExportCell[] = [];
  private archive(c: Element) {
    if (c.classList.contains("cell")) this.archived.push(this.exportCell(c as HTMLElement));
    c.remove();
  }

  private exportCell(c: HTMLElement): ExportCell {
    const code = c.classList.contains("md-cell") ? c.querySelector<HTMLElement>(".cell-code")?.dataset.code ?? ""
      : [...c.querySelectorAll(".cell-code .code-line")].map((l) => l.textContent ?? "").join("\n");
    const o = c.querySelector<HTMLElement>(".cell-out");
    const pictures = [...(o?.querySelectorAll(".inline-pictures .tile") ?? [])].map((f) => {
      const copy = f.cloneNode(true) as HTMLElement;      // a picture only: not a button in the copy
      for (const a of ["role", "tabindex", "aria-label", "title"]) copy.removeAttribute(a);
      copy.querySelector(".tile-remove")?.remove();
      return copy.outerHTML;
    });
    const blocks = o ? [...o.children].filter((x) => !x.classList.contains("inline-pictures")) : [];
    const output = blocks.map((x) => {
      const full = x.querySelector(".error-full");
      if (x.classList.contains("out-run")) return runText(x as HTMLElement);
      if (!full && x.querySelector("table.out-tbl")) {     // a table as tab-separated lines (restoreLog draws it again)
        const copy = x.cloneNode(true) as HTMLElement;
        copy.querySelectorAll(".col-grip, .list-toggle, .tbl-short, .list-short, button").forEach((e) => e.remove());
        for (const t of copy.querySelectorAll("table.out-tbl"))
          t.replaceWith([...t.querySelectorAll("tr")].map((tr) =>
            [...tr.children].map((c) => (c.firstChild?.textContent ?? c.textContent ?? "").trim()).join("\t")).join("\n"));
        return copy.textContent;
      }
      return full ? full.textContent : (x as HTMLElement).innerText ?? x.textContent;
    }).join("\n");
    return { n: Number(c.dataset.n), code, output: output.replace(/\n+$/, ""), html: blocks.map(staticHtml).join(""), failed: c.classList.contains("failed") || c.classList.contains("failed-kept"),
             undone: c.classList.contains("undone") || c.classList.contains("failed-kept"),
             secs: c.dataset.secs ? Number(c.dataset.secs) : undefined, hidden: c.classList.contains("hidden-move") || c.classList.contains("user-hidden"), pictures };
  }

  /** Vim key bindings in the working cell (remembered). */
  setVim(on: boolean) {
    this.view.dispatch({ effects: this.vimMode.reconfigure(on ? vim() : []) });
    try {
      localStorage.setItem("guess.vim", on ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }

  get vim(): boolean {
    try {
      return localStorage.getItem("guess.vim") === "1";
    } catch {
      return false;
    }
  }

  /** Show the hidden cells (node drags, cluster lassos; hidden by default; remembered). */
  setShowMoves(on: boolean) {
    this.out.classList.toggle("show-moves", on);
    this.scroll();
    try {
      localStorage.setItem("guess.showMoves", on ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }

  get showMoves(): boolean {
    try {
      return localStorage.getItem("guess.showMoves") === "1";
    } catch {
      return false;
    }
  }

  /** Find in output: show only cells whose code or output contains the text. */
  openFind() {
    this.findBar.hidden = false;
    this.findInput.focus();
    this.findInput.select();
    this.applyFind();
  }

  closeFind() {
    this.findBar.hidden = true;
    this.findInput.value = "";
    this.applyFind();
    this.focus();
  }

  private applyFind() {
    const q = this.findInput.value.trim().toLowerCase();
    let n = 0;
    for (const c of this.out.children as HTMLCollectionOf<HTMLElement>) {
      const hit = !q || (c.textContent ?? "").toLowerCase().includes(q);
      c.classList.toggle("find-hidden", !hit);
      if (q && hit) n++;
    }
    this.findCount.textContent = q ? `${n} match${n === 1 ? "" : "es"}` : "";
  }

  /** Put code in the working cell: replace it if empty, else add on a new line.
   *  With replace, a draft there is replaced instead and kept in the history (↑ brings it back). */
  insert(code: string, replace = false) {
    const cur = this.code();
    if (replace && cur.trim()) this.remember(cur);
    if (!cur.trim() || replace) this.setCode(code);
    else this.setCode(cur.replace(/\s+$/, "") + "\n" + code);
    this.focus();
  }

  /** Most recent commands first (for the palette). */
  recent(n = 30): string[] {
    const out: string[] = [];
    for (let i = this.history.length - 1; i >= 0 && out.length < n; i--) {
      if (!out.includes(this.history[i])) out.push(this.history[i]);
    }
    return out;
  }

  private async complete(ctx: CompletionContext): Promise<CompletionResult | null> {
    const before = lineBefore(ctx.state, ctx.pos);
    if (/^\s*%/.test(before) || isMarkdown(ctx.state.doc.toString())) return null;   // %md and markdown text: not code
    const m = /([A-Za-z_]\w*)?$/.exec(before)!;
    const word = m[1] ?? "";
    const afterDot = before.slice(0, before.length - word.length).endsWith(".");
    // a value spot: `palette=`, `palette="Se` or `multiEdges("` (Python offers the values it knows)
    const valueSpot = /(?:[(,]\s*[A-Za-z_]\w*\s*=|[(,]\s*["'])\s*["']?[\w-]*$/.test(before) && !/==\s*["']?[\w-]*$/.test(before);
    if (!ctx.explicit && !valueSpot) {
      if (!afterDot && word.length < 2) return null;
      const node = syntaxTree(ctx.state).resolveInner(ctx.pos, -1);
      if (/String|Comment/.test(node.name)) return null;
      if (afterDot && /\d\.$/.test(before.slice(0, before.length - word.length))) return null;
    }
    if (this.busy) return null; // the worker is occupied; don't queue requests behind the run
    const { prefix, items } = await this.host.completions(before);
    if (ctx.aborted || !items.length) return null;
    // after `x=` with no known values, don't pop up every name
    if (valueSpot && !ctx.explicit && !/^["']/.test(items[0]) && word.length < 2) return null;
    return {
      from: ctx.pos - prefix.length,
      options: items.map((label) => ({
        label,
        boost: label.endsWith("=") ? 1 : undefined,   // keyword names first
        // `palette=` opens its values at once; a quoted value doesn't add a second closing quote
        apply: label.endsWith("=")
          ? (v: EditorView, _c: unknown, from: number, to: number) => {
            v.dispatch({ changes: { from, to, insert: label }, selection: { anchor: from + label.length } });
            setTimeout(() => startCompletion(v));   // after this pick has closed the list
          }
          : /^["']/.test(label) && ctx.state.sliceDoc(ctx.pos, ctx.pos + 1) === label[0] ? label.slice(0, -1) : undefined,
        type: label in this.docs ? "function" : undefined,
        detail: label in this.docs ? signature(this.docs[label], label) : undefined,
        info: label in this.docs ? () => docDom(this.docs[label]) : undefined,
      })),
      // narrow this list as more is typed, except from 2 letters to 3: from 3 on, names that have the
      // word inside (layout -> frLayout) come back too, so ask again
      validFor: (t: string) => /^["']?[\w-]*=?$/.test(t) && (prefix.length >= 3 || t.length < 3),
    };
  }

  /** Tab: insert the longest common completion; show the list if still ambiguous. */
  private async tabComplete(v: EditorView, before: string) {
    if (this.busy) return;
    const { prefix, items } = await this.host.completions(before);
    if (!items.length) return;
    const head = v.state.selection.main.head;
    // one name found by a later word (layout -> frLayout): it replaces what was typed
    if (items.length === 1 && !items[0].startsWith(prefix)) {
      v.dispatch({ changes: { from: head - prefix.length, to: head, insert: items[0] }, selection: { anchor: head - prefix.length + items[0].length } });
      return;
    }
    const starts = items.filter((it) => it.startsWith(prefix));
    let common = starts[0] ?? "";
    for (const it of starts) while (!it.startsWith(common)) common = common.slice(0, -1);
    if (starts.length === items.length && common.length > prefix.length) {
      v.dispatch({ changes: { from: head, insert: common.slice(prefix.length) }, selection: { anchor: head + common.length - prefix.length } });
    }
    if (items.length > 1) startCompletion(v);
  }

  private recall(dir: -1 | 1): boolean {
    // with one line typed in the new cell, ↑ and ↓ step through only the commands that start with it
    const prefix = this.hpos === this.history.length ? this.code() : this.draft;
    let match = prefix && !prefix.includes("\n") ? prefix : "";
    if (match && !this.history.some((h) => h !== match && h.startsWith(match))) match = "";   // nothing like it: plain recall
    let n = this.hpos + dir;
    while (n >= 0 && n < this.history.length && !this.history[n].startsWith(match)) n += dir;
    if (n < 0 || n > this.history.length) return false;
    // keep what's in the cell: the unsaved draft, or edits to a recalled command
    if (this.hpos === this.history.length) this.draft = this.code();
    else if (this.code() !== this.history[this.hpos]) this.recalledEdits.set(this.hpos, this.code());
    this.hpos = n;
    const text = n === this.history.length ? this.draft : (this.recalledEdits.get(n) ?? this.history[n]);
    // going back, the caret lands on the first line (↑ again goes further back);
    // going forward, on the last line (↓ again goes further forward)
    this.setCode(text, dir < 0 ? "end-of-first" : "end");
    return true;
  }

  private code() {
    return this.view.state.doc.toString();
  }

  /** Replace the working cell (one undoable change, so Mod-z restores the old draft). */
  setCode(code: string, caret: "end" | "end-of-first" = "end") {
    const anchor = caret === "end" ? code.length : code.split("\n")[0].length;
    this.view.dispatch({ changes: { from: 0, to: this.view.state.doc.length, insert: code }, selection: { anchor }, scrollIntoView: true });
  }

  /** Scroll to a cell and flash it ("show the code that changed it"). */
  reveal(n: number): boolean {
    const cell = this.out.querySelector<HTMLElement>(`.cell[data-n="${n}"]`);
    if (!cell) return false;
    cell.scrollIntoView({ block: "center", behavior: "smooth" });
    cell.classList.remove("flash");
    void cell.offsetWidth;
    cell.classList.add("flash");
    return true;
  }

  /** Move the working cell's caret to a screen point (a drop); false if it isn't over the code.
   *  The next insertAtCursor then keeps a space from the words either side. */
  caretAt(x: number, y: number): boolean {
    // the nearest place in the code: a point on the hint line or just above the box goes to the closest line
    const r = this.view.contentDOM.getBoundingClientRect();
    const pos = this.view.posAtCoords({ x: Math.min(Math.max(x, r.left + 1), r.right - 1), y: Math.min(Math.max(y, r.top + 1), r.bottom - 1) }, false);
    if (pos === null) return false;
    this.view.dispatch({ selection: { anchor: pos } });
    this.padNext = true;
    return true;
  }
  private padNext = false;

  /** Put text at the caret of the working cell (replacing any selection). */
  insertAtCursor(text: string) {
    const sel = this.view.state.selection.main;
    if (this.padNext) {
      this.padNext = false;
      const doc = this.view.state.doc;
      if (/[^\s([{.]$/.test(doc.sliceString(Math.max(0, sel.from - 1), sel.from))) text = " " + text;
      if (/^[\w(]/.test(doc.sliceString(sel.to, sel.to + 1)) && /[\w)\]]$/.test(text)) text = text + " ";
    }
    this.view.dispatch({ changes: { from: sel.from, to: sel.to, insert: text },
                         selection: { anchor: sel.from + text.length }, scrollIntoView: true });
    this.focus();
  }

  /** Pull an executed cell back into the working cell. */
  edit(code: string) {
    this.setCode(code);
    this.hpos = this.history.length;
    this.focus();
  }

  focus() {
    this.view.focus();
  }

  private runEditor() {
    const code = this.code().replace(/\s+$/, "");
    if (!code.trim()) return;
    if (this.busy || this.asking) {
      this.inputBox.classList.remove("nudge");
      void this.inputBox.offsetWidth;
      this.inputBox.classList.add("nudge");
      return;
    }
    this.setCode("");
    // a model's suggestion run as it was suggested is marked as such
    const fromModel = this.suggestion !== null && code === this.suggestion.replace(/\s+$/, "");
    this.setAskNote(null);
    const cells = scriptCells(code) ?? [code];
    void this.whenStarted(code, false, () => {
      // "# %%" lines split a script into cells run one after another; a failure stops
      // there, and the cells not yet run go back into the working cell after the failed one
      const run = this.queue.then(async () => {
        for (let i = 0; i < cells.length; i++) {
          if (await this.execute(cells[i], false, fromModel ? "AI" : undefined)) continue;
          const rest = cells.slice(i + 1).map((c) => "# %%\n" + c).join("\n");
          if (rest) this.setCode(this.code().replace(/\s+$/, "") + "\n" + rest);
          return false;
        }
        return true;
      });
      this.queue = run.catch(() => false);
      return run;
    });
  }

  /** Start-up is done: run the commands that waited for it, in order. */
  started() {
    const early = this.early ?? [];
    this.early = null;
    for (const go of early) go();
  }

  // ---- asking a language model (Option/Alt+Enter) -------------------------------------
  private asking: AbortController | null = null;
  private suggestion: string | null = null;
  private lastError: string | null = null;
  private askNote: HTMLElement | null = null;

  private setAskNote(text: string | null, kind: "busy" | "done" | "error" = "done") {
    if (text === null) {
      this.askNote?.remove();
      this.askNote = null;
      this.suggestion = null;
      return;
    }
    if (!this.askNote) {
      this.askNote = el("div", "ask-note");
      this.askNote.setAttribute("role", "status");
      this.inputBox.before(this.askNote);
    }
    this.askNote.className = `ask-note ${kind}`;
    this.askNote.textContent = text;
  }

  /** Send the working cell to the language model; its code replaces the cell
   *  (one undoable change: Mod-Z brings the request back). Nothing runs. */
  private async askModel() {
    const request = this.code().trim();
    if (!request || !this.host.ask || this.asking) return;
    const ctl = new AbortController();
    this.asking = ctl;
    this.inputBox.classList.add("asking");
    this.setAskNote("Asking the language model… (Esc cancels)", "busy");
    try {
      const recent = this.history.slice(-4);
      const r = await this.host.ask(request, { recent, error: this.lastError }, ctl.signal);
      if (ctl.signal.aborted) return;
      this.setCode(r.code);
      this.suggestion = r.code;
      this.setAskNote(r.problems.length
        ? `${r.model} suggested this, but: ${r.problems.join("; ")}. Edit it, or ${modKey()}Z for your request.`
        : `Suggested by ${r.model}. Shift+Enter runs it; ${modKey()}Z brings back your request.`,
        r.problems.length ? "error" : "done");
    } catch (e) {
      if (ctl.signal.aborted) this.setAskNote("Cancelled.", "done");
      else this.setAskNote(e instanceof Error ? e.message : String(e), "error");
    } finally {
      this.asking = null;
      this.inputBox.classList.remove("asking");
      this.focus();
    }
  }

  // ---- executed cells ----------------------------------------------------------------
  /** Run code as a new cell (also used by menus and toolbar buttons). Cells run in order;
   *  before start-up has finished they wait for it, except start-up's own (boot: true). */
  submit(code: string, opts: { hidden?: boolean; focus?: boolean; boot?: boolean } = {}): Promise<boolean> {
    const go = () => {
      const run = this.queue.then(() => this.execute(code, opts.hidden ?? false, undefined, opts.focus ?? true));
      this.queue = run.catch(() => false);
      return run;
    };
    return opts.boot ? go() : this.whenStarted(code, opts.hidden ?? false, go);
  }

  /** Run code as a visible cell marked with a badge (e.g. "assistant") and
   *  resolve with whether it worked and the text it showed. */
  submitRead(code: string, badge: string): Promise<{ ok: boolean; output: string }> {
    return this.whenStarted(code, false, () => {
      const run = this.queue.then(async () => {
        const ok = await this.execute(code, false, badge);
        return { ok, output: this.lastCellText };
      });
      this.queue = run.then(() => true, () => false);
      return run;
    });
  }
  private lastCellText = "";
  private cellSeq = 0;
  /** the running cell's progress ring (progress.ts) */
  private ring: Ring | null = null;
  /** progress, line and size messages from the running cell (none for hidden cells and live re-runs) */
  ringMsg(m: RingMsg) {
    this.ring?.msg(m);
  }

  /** Each finished line's time beside it in multi-line cells (Settings → Console; off by default). */
  get lineTimes(): boolean {
    try {
      return localStorage.getItem("guess.lineTimes") === "1";
    } catch {
      return false;
    }
  }

  setLineTimes(on: boolean) {
    try {
      localStorage.setItem("guess.lineTimes", on ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }

  /** where the running cell's error is (line from 1, columns from 0), to mark in the working cell */
  private errAt: { line: number; col?: number; end?: number } | null = null;

  /** A hidden cell (a node drag) is a normal command — history(), undo, logs and
   * exports include it — but stays out of sight unless "Show hidden commands" is on,
   * or it fails. */
  private async execute(code: string, hidden = false, badge?: string, focus = true): Promise<boolean> {
    this.endLive();
    // switching the view again (another state, another highlight) right after switching it: the
    // earlier switch wasn't acted on, so its cell is replaced rather than piling up
    const view = !hidden && !badge && isViewSwitch(code);
    if (view) {
      const cells = this.out.querySelectorAll<HTMLElement>(":scope > .cell");
      const last = cells[cells.length - 1];
      if (last?.dataset.view === "1" && last.classList.contains("ok")) {
        if (Number(last.dataset.n) === this.cellCount) this.cellCount--;     // the new cell takes its number
        last.remove();
      }
    }
    const cell = this.newCell(redactKeys(code), hidden);   // a key in setApiKey("…") is never shown or kept
    if (view) cell.root.dataset.view = "1";
    if (badge) {
      const b = el("span", "cell-badge");
      b.textContent = badge;
      cell.root.querySelector(".cell-num")?.after(b);
      cell.root.dataset.badge = badge;
    }
    if (!hidden) this.remember(redactKeys(code));
    this.current = cell.out;
    this.currentCell = cell.root;
    this.currentCode = code;
    this.lastText = null;
    this.outAt = undefined;
    this.setBusy(true, cell);
    if (!hidden) this.ring = new Ring(cell.root, code, () => this.host.interrupt(), this.lineTimes);
    const t0 = performance.now();
    let ok = false;
    try {
      ok = await this.host.run(code, cell.n);
      return ok;
    } finally {
      this.ring?.end(ok);
      this.ring = null;
      tidyOutput(cell.out, code.split("\n").length);
      this.current = null;
      this.currentCell = null;
      this.lastText = null;
      this.setBusy(false, cell);
      cell.root.classList.add(ok ? "ok" : "failed");
      if (!ok) cell.root.classList.remove("hidden-move");
      const secs = (performance.now() - t0) / 1000;
      cell.root.dataset.secs = secs.toFixed(2);   // for the report
      if (secs >= 0.5) {
        const t = el("span", "cell-time");
        t.textContent = secs < 60 ? `${secs.toFixed(1)}s` : `${Math.floor(secs / 60)}m${Math.round(secs % 60)}s`;
        cell.root.querySelector(".cell-head")!.append(t);
      }
      if (!cell.out.childElementCount) cell.root.classList.add("empty");
      this.lastCellText = cell.out.innerText;
      if (!hidden) this.lastError = ok ? null : this.lastCellText.slice(0, 600);
      // a failed command comes back to the working cell (unless something is typed there), to fix in place
      const back = !ok && !hidden && badge !== "assistant" && !this.code().trim();
      if (back) this.setCode(code);
      if (!ok && badge !== "assistant") this.pendFailure(cell, back, code);
      this.runsThisVisit++;
      if (/\bdemo\(/.test(code)) this.newcomer = false;
      if (ok && !hidden && !badge && !isMarkdown(code)) await this.startLive(cell, code);
      this.nextHint();
      if (this.watched.size) await this.runWatched();
      else this.host.afterRun?.();
      if (!hidden && focus) this.focus();
    }
  }

  /** A command that failed was undone (py session.run): it isn't kept as a numbered cell. Only
   *  what it printed and its error stay, at the end of the output, until the next command;
   *  its code is back in the working cell to fix (`back`). */
  private pendFailure(cell: Cell, back: boolean, code: string) {
    const root = cell.root;
    root.dataset.failedCode = code;
    // the spot the error points at, marked in the code that came back, with the caret there
    const at = this.errAt, doc = this.view.state.doc;
    if (back && at && at.line <= doc.lines) {
      const ln = doc.line(at.line);
      const caret = at.col !== undefined ? Math.min(ln.from + at.col, ln.to) : ln.from + /^\s*/.exec(ln.text)![0].length;
      this.view.dispatch({ effects: markError.of(at), selection: { anchor: caret }, scrollIntoView: true });
    }
    // the failing line, as marked in the cell's code, stays under the error
    const bad = back ? root.querySelector(".cell-code .code-line.err-line") : null;
    if (bad) {
      const line = el("div", "pending-line");
      line.append(bad);
      cell.out.append(line);
    }
    root.classList.add("pending");
    root.classList.remove("hidden-move");
    root.querySelector(".cell-head")?.remove();
    if (back) root.querySelector(".cell-code")?.remove();   // else it stays here: the input box was in use
    if (Number(root.dataset.n) === this.cellCount) this.cellCount--;
    delete root.dataset.n;
    const note = el("div", "pending-note");
    note.textContent = `Nothing was changed: the command was undone.${back ? " Its code is below, to fix and run again." : ""}`;
    cell.out.append(note);
    this.scroll();
  }

  /** The next command ran: a failure waiting at the end becomes a record of it, greyed, with its
   *  code and error. It was undone and is not in history(), saveHistory() or the notebook, so a
   *  replay never meets it; Delete (in ⋯) removes it. */
  private keepFailure(root: HTMLElement) {
    const code = root.dataset.failedCode ?? "";
    root.classList.remove("pending");
    root.classList.add("failed-kept");
    root.querySelector(".pending-line")?.remove();
    root.querySelector(".pending-note")?.remove();
    root.querySelector(".cell-head")?.remove();
    root.querySelector(":scope > .cell-code")?.remove();
    const head = el("div", "cell-head");
    const mark = el("span", "cell-num failed-mark");
    mark.textContent = "✕";
    const src = el("div", "cell-code echo");
    src.dataset.code = code;
    src.append(this.renderCode(code));
    src.title = "Double-click to edit";
    src.ondblclick = () => this.edit(code);
    const del = el("button", "failed-delete");
    del.textContent = "Delete";
    del.title = "Remove this failed command from the console";
    del.onclick = () => root.remove();
    head.append(mark, src);
    const note = el("div", "failed-note");
    note.append("Failed and undone: not replayed or exported. ", del);
    root.prepend(head);
    root.querySelector(".cell-out")?.append(note);
  }

  private newCell(code: string, hidden = false): Cell {
    for (const p of this.out.querySelectorAll<HTMLElement>(".cell.pending")) this.keepFailure(p);   // the last failure stays, marked
    this.errAt = null;
    this.view.dispatch({ effects: markError.of(null) });
    const n = ++this.cellCount;
    const root = el("div", hidden ? "cell hidden-move" : "cell");
    root.dataset.n = String(n);
    root.dataset.seq = String(++this.cellSeq);   // never reused (a failed cell gives its number back)
    const head = el("div", "cell-head");
    const num = el("button", "cell-num");
    num.textContent = `[${n}]`;
    num.title = "Click: hide the output, then fold the cell to one line, then open it · hover: what this cell changed";
    num.onmouseenter = () => this.host.cellHover?.(n);
    num.onmouseleave = () => this.host.cellHover?.(null);
    // open → output hidden → folded to one line → open (a cell without output skips the middle step)
    num.onclick = () => {
      if (root.classList.contains("minimized")) setHidden(false);
      else if (root.classList.contains("collapsed") || root.classList.contains("empty")) {
        root.classList.remove("collapsed");
        setHidden(true);
      } else root.classList.add("collapsed");
    };
    const src = el("div", "cell-code echo");
    src.dataset.code = code;
    const md = isMarkdown(code);
    if (md) {
      // a %md cell: its text formatted, no code; clicking it (not a link or node chip in it) edits it
      root.classList.add("md-cell");
      src.classList.add("w-markdown");
      src.append(markdown(code.replace(/^.*\n?/, "")));
      const chip = (ev: Event): Item[] | null => {
        const t = (ev.target as HTMLElement).closest?.(".md-el") as HTMLElement | null;
        return t ? [[t.dataset.k as "n" | "e", Number(t.dataset.id)]] : null;
      };
      src.addEventListener("mouseover", (ev) => { const it = chip(ev); if (it) this.host.hover(it, ev.target as HTMLElement, ev); });
      src.addEventListener("mouseout", (ev) => { if (chip(ev)) this.host.hover(null, null, null); });
      src.addEventListener("click", (ev) => {
        const it = chip(ev);
        if (it) this.host.click(it, ev);
        else if (!(ev.target as HTMLElement).closest("a") && !window.getSelection()?.toString()) this.edit(src.dataset.code!);
      });
    } else src.append(this.renderCode(code));
    src.addEventListener("click", (ev) => {
      // a hidden cell: clicking its line shows it again
      if (!root.classList.contains("minimized")) return;
      ev.stopPropagation();
      setHidden(false);
    }, true);
    src.ondblclick = (ev) => {
      ev.preventDefault();
      window.getSelection()?.removeAllRanges();
      this.edit(src.dataset.code!);
    };
    const actions = el("span", "cell-actions");
    const editBtn = el("button", "cell-edit");
    editBtn.textContent = "Edit";
    editBtn.title = "Copy into the working cell";
    editBtn.onclick = () => this.edit(src.dataset.code!);
    const rerun = el("button", "cell-rerun");
    rerun.textContent = "Run again";
    rerun.onclick = () => void this.submit(src.dataset.code!);
    const watch = el("button", "cell-watch");
    watch.textContent = "Watch";
    watch.title = "Re-run this cell after every command (live statistics, charts, legends)";
    watch.onclick = () => this.toggleWatch(root, src.dataset.code!, n, out, watch);
    const pin = el("button", "cell-pin");
    pin.textContent = "Pin";
    pin.title = "Show this watched cell's live output in a side panel";
    pin.onclick = () => this.togglePin(root);
    const copy = (what: string, text: string, btn: HTMLElement) => void navigator.clipboard?.writeText(text).then(() => {
      btn.textContent = "Copied";
      setTimeout(() => (btn.textContent = what), 1200);
    });
    const copyCode = el("button", "cell-copy");
    copyCode.textContent = "Copy code";
    copyCode.onclick = () => copy("Copy code", src.dataset.code!, copyCode);
    const copyOut = el("button", "cell-copy-out");
    copyOut.textContent = "Copy output";
    copyOut.title = "The output as text";
    copyOut.onclick = () => copy("Copy output", this.exportCell(root).output, copyOut);
    // a note can go; a command only hides, so a replay of the session (history, script, notebook) still runs it
    const hide = el("button", "cell-hide");
    hide.textContent = "Hide";
    hide.title = "Fold this cell to one line and leave it out of the report; it stays in history(), saveHistory() and the notebook, so a replay still runs it. Click the line to show it again";
    hide.onclick = () => {
      setHidden(true);
      root.classList.add("user-hidden");
    };
    const del = el("button", "cell-delete");
    del.textContent = "Delete";
    del.title = "Remove this note from the console and the exports";
    del.onclick = () => {
      if (this.currentCell === root) return;   // still running
      if (this.watched.has(root)) this.toggleWatch(root, "", n, out, watch);
      if (this.live?.cell.root === root) this.endLive();
      root.remove();
      this.host.forget?.(n);
      this.focus();
    };
    const setHidden = (h: boolean) => {
      root.classList.toggle("minimized", h);
      if (!h) root.classList.remove("user-hidden");
      src.title = h ? "Folded: click to unfold" : md ? "Click to edit" : "Double-click to edit";
    };
    setHidden(false);
    actions.append(editBtn, rerun, copyCode, copyOut, watch, pin, md ? del : hide);
    // the actions open from a ⋯ beside the number, so they never cover the code
    const menu = el("span", "cell-menu");
    const more = el("button", "cell-more");
    more.textContent = "⋯";
    more.title = "Cell actions";
    more.setAttribute("aria-haspopup", "true");
    menu.append(more, actions);
    head.append(num, menu, src);
    const out = el("div", "cell-out");
    root.append(head, out);
    this.out.append(root);
    while (this.out.childElementCount > MAX_CELLS) this.archive(this.out.firstElementChild!);
    this.scroll();
    return { root, out, n };
  }

  // ---- the live cell: values in the last cell change through widgets -------------------
  /** Widgets on the last cell's values (remembered; on by default). */
  setLiveValues(on: boolean) {
    if (!on) this.endLive();
    try {
      localStorage.setItem("guess.liveValues", on ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }

  /** The code font: a family name or a Google Fonts link ("" is JetBrains Mono, bundled). */
  get codeFont(): string {
    return document.body.dataset.codeFont ?? "";
  }

  setCodeFont(font: string) {
    applyCodeFont(font);
    try {
      localStorage.setItem("guess.codeFont", font);
    } catch {
      /* private mode: just this session */
    }
  }

  /** The console's text size in px (12.5 by default). */
  get codeSize(): number {
    return parseFloat(document.body.style.getPropertyValue("--code-size")) || 12.5;
  }

  setCodeSize(px: number) {
    document.body.style.setProperty("--code-size", `${px}px`);
    try {
      localStorage.setItem("guess.codeSize", String(px));
    } catch {
      /* private mode: just this session */
    }
  }

  /** Code ligatures (-> drawn as an arrow) in the code font. */
  /** Parameter hints and the completion list while typing (Settings → Console). */
  typingHelp = (() => { try { return localStorage.getItem("guess.typingHelp") !== "0"; } catch { return true; } })();

  setTypingHelp(on: boolean) {
    this.typingHelp = on;
    try {
      localStorage.setItem("guess.typingHelp", on ? "1" : "0");
    } catch {
      /* private mode: just this session */
    }
  }

  get ligatures(): boolean {
    return document.body.classList.contains("ligatures");
  }

  setLigatures(on: boolean) {
    document.body.classList.toggle("ligatures", on);
    this.view.dispatch({ effects: this.edgeOpMode.reconfigure(on ? edgeOpGlyphs : []) });
    try {
      localStorage.setItem("guess.ligatures", on ? "1" : "0");
    } catch {
      /* private mode: just this session */
    }
  }

  /** The `…` inside a command's parentheses in the last cell (on by default). */
  get hiddenArgs(): boolean {
    try {
      return localStorage.getItem("guess.hiddenArgs") !== "0";
    } catch {
      return true;
    }
  }

  setHiddenArgs(on: boolean) {
    try {
      localStorage.setItem("guess.hiddenArgs", on ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
    const lv = this.live;
    if (lv) void this.host.liveSpots?.(lv.code, lv.cell.n).catch(() => null).then((spots) => {
      if (this.live !== lv) return;
      this.endLive();
      const keep = this.keepSpots(spots);
      if (keep.length) {
        this.live = { ...lv, spots: keep };
        this.markLive();
      }
    });
  }

  private keepSpots(spots: LiveSpot[] | null | undefined): LiveSpot[] {
    return (spots ?? []).filter((p) => p.kind !== "more" || this.hiddenArgs);
  }

  get liveValues(): boolean {
    try {
      return localStorage.getItem("guess.liveValues") !== "0";
    } catch {
      return true;
    }
  }

  private async startLive(cell: Cell, code: string) {
    if (!this.liveValues || !this.host.liveSpots) return;
    const spots = this.keepSpots(await this.host.liveSpots(code, cell.n).catch(() => null));
    if (!spots.length || this.out.lastElementChild !== cell.root) return;
    this.live = { cell, code, spots };
    this.markLive();
    // the first time ever: say what the underlines are (once per browser)
    try {
      if (localStorage.getItem("guess.liveHint")) return;
      localStorage.setItem("guess.liveHint", "1");
    } catch {
      return;
    }
    const d = el("div", "note live-hint");
    d.textContent = "Click or drag the underlined values to adjust them.";
    cell.root.append(d);     // beside the output, not in it (exports and the cell's text leave it out)
  }

  private markLive() {
    const lv = this.live;
    if (!lv) return;
    lv.cell.root.classList.add("live");
    const src = lv.cell.root.querySelector<HTMLElement>(".cell-code")!;
    const tokens = () => [...src.querySelectorAll<HTMLElement>("[data-from]")];
    // split tokens at the values' edges (the highlighter joins "?" with its spaces,
    // and splits "<->" into three), then wrap each value's tokens in one target
    for (const p of lv.spots) {
      for (const b of [p.from, p.to]) {
        const t = tokens().find((x) => Number(x.dataset.from) < b && b < Number(x.dataset.from) + (x.textContent ?? "").length);
        if (!t || t.classList.contains("edge-op")) continue;      // an operator drawn as one glyph stays whole
        const k = b - Number(t.dataset.from);
        const rest = t.cloneNode() as HTMLElement;
        rest.textContent = t.textContent!.slice(k);
        rest.dataset.from = String(b);
        t.textContent = t.textContent!.slice(0, k);
        t.after(rest);
      }
    }
    lv.spots.forEach((p, i) => {
      if (p.kind === "more") {      // a mark before the closing parenthesis; drawn by CSS, so it is never copied
        const close = tokens().find((x) => Number(x.dataset.from) === p.to);
        if (!close) return;
        const m = el("span", "live-val live-more");
        m.dataset.spot = String(i);
        m.tabIndex = 0;
        m.setAttribute("role", "button");
        m.setAttribute("aria-label", "Show more arguments");
        m.title = "Arguments: change, add or remove them";
        m.onkeydown = (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.openLive(i, m);
          }
        };
        close.before(m);
        return;
      }
      const covered = tokens().filter((x) => Number(x.dataset.from) >= p.from && Number(x.dataset.from) < p.to);
      if (!covered.length || covered.some((x) => x.parentElement !== covered[0].parentElement)) return;
      const w = el("span", "live-val");
      covered[0].before(w);
      w.append(...covered);
      w.dataset.spot = String(i);
      w.tabIndex = 0;
      w.title = p.kind === "bool" ? "Click to switch" : "Click to change";
      w.onkeydown = (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          this.openLive(i, w);
        }
      };
    });
  }

  private endLive() {
    const lv = this.live;
    if (!lv) return;
    closeWidget();
    this.live = null;
    this.livePending = null;
    lv.cell.root.classList.remove("live");
    for (const w of lv.cell.root.querySelectorAll<HTMLElement>(".live-more")) w.remove();
    for (const w of lv.cell.root.querySelectorAll<HTMLElement>(".live-val")) w.replaceWith(...w.childNodes);
  }

  private openLive(i: number, anchor: HTMLElement) {
    const sp = this.live?.spots[i];
    if (!sp) return;
    if (sp.kind === "bool") {
      const flip: Record<string, string> = { true: "false", false: "true", True: "False", False: "True" };
      void this.liveApply(i, flip[sp.text] ?? sp.text);
      return;
    }
    openWidget(anchor, sp, (text) => void this.liveApply(i, text), {
      colorName: (hex) => colorNames.get(hex) ?? null,
      colorOf: (text) => this.codeColor(text, /^['"]/.test(text) ? "string" : "variableName"),
      palette: (text) => (/^['"]/.test(text) ? paletteCss(text) : null),
      setArg: (at, name, value) => void this.liveSetArg(at, name, value),
      onClose: () => this.holdScroll(null),
      nodeNames: this.host.nodeNames,
    });
  }

  /** Put `text` in spot i of the live cell and re-run it; while a run is going
   *  only the newest change waits (a slider being dragged). */
  private async liveApply(i: number, text: string) {
    this.livePending = { i, text };
    if (this.liveBusy) return;
    this.liveBusy = true;
    try {
      while (this.livePending && this.live) {
        const p = this.livePending;
        this.livePending = null;
        const sp = this.live.spots[p.i];
        if (!sp || sp.text === p.text) continue;
        await this.replaceLive(this.live.code.slice(0, sp.from) + p.text + this.live.code.slice(sp.to));
      }
    } finally {
      this.liveBusy = false;
    }
  }

  /** Set (or with null remove) keyword `name` of the call opening at `at` in
   *  the live cell and re-run it (the `…` panel's edits); edits apply in order,
   *  and a newer one for the same argument replaces one still waiting. */
  private async liveSetArg(at: number, name: string, value: string | null) {
    const q = this.liveEdits;
    const same = q.find((e) => e.at === at && e.name === name);
    if (same) same.value = value;
    else q.push({ at, name, value });
    if (this.liveEditing) return;
    this.liveEditing = true;
    try {
      while (q.length && this.live && this.host.setArg) {
        const e = q.shift()!;
        const code = await this.host.setArg(this.live.code, e.at, e.name, e.value);
        if (this.live && code !== this.live.code) await this.replaceLive(code);
      }
    } finally {
      q.length = 0;
      this.liveEditing = false;
    }
  }

  private replaceLive(code: string): Promise<unknown> {
    const run = this.queue.then(async () => {
      const lv = this.live;
      if (!lv || !this.host.replace) return;
      const { cell } = lv;
      const src = cell.root.querySelector<HTMLElement>(".cell-code")!;
      src.dataset.code = code;
      src.replaceChildren(this.renderCode(code));
      if (document.querySelector(".live-pop")) this.holdScroll(cell.out);
      cell.out.replaceChildren();
      cell.root.classList.remove("ok", "failed", "empty");
      cell.root.querySelector(".cell-time")?.remove();
      this.current = cell.out;
      this.currentCell = cell.root;
      this.currentCode = code;
      this.lastText = null;
      this.setBusy(true, cell);
      let ok = false;
      try {
        ok = await this.host.replace(code, cell.n);
      } finally {
        tidyOutput(cell.out, code.split("\n").length);
        this.current = null;
        this.currentCell = null;
        this.lastText = null;
        this.setBusy(false, cell);
        cell.root.classList.add(ok ? "ok" : "failed");
        if (!cell.out.childElementCount) cell.root.classList.add("empty");
        const h = this.history;
        if (h[h.length - 1] === lv.code) {
          h[h.length - 1] = code;
          try {
            localStorage.setItem("guess.history", JSON.stringify(h));
          } catch {
            /* storage unavailable */
          }
        }
        const w = this.watched.get(cell.root);
        if (w) w.code = code;
        lv.code = code;
        const spots = this.live === lv ? this.keepSpots(await this.host.liveSpots?.(code, cell.n).catch(() => null)) : [];
        if (spots.length && this.live === lv) {
          lv.spots = spots;
          this.markLive();
        } else this.endLive();
        if (this.watched.size) await this.runWatched();
        else this.host.afterRun?.();
      }
    });
    this.queue = run.catch(() => false);
    return run;
  }

  /** Strike through a cell whose effect undo() reversed (redo() clears it). */
  markUndone(n: number, undone: boolean) {
    const cell = this.out.querySelector<HTMLElement>(`.cell[data-n="${n}"]`);
    if (!cell) {
      const a = this.archived.find((c) => c.n === n);
      if (a) a.undone = undone;
      return;
    }
    cell.classList.toggle("undone", undone);
    cell.querySelector(".cell-num")?.setAttribute("title", undone ? "Undone (redo() re-applies it)" : "Collapse/expand output");
  }

  /** Syntax-highlighted source; documented command names become hoverable,
   *  and every token knows its offset (for hovering names and queries). */
  /** Color names GUESS knows ("#rrggbb" by lower-case name), from the worker. */
  /** Color scales (name -> [kind, stops]), for palette strips beside their names. */
  set scales(t: Record<string, [string, string[]]>) {
    scaleCss = new Map();
    scaleStops = new Map();
    for (const [name, [kind, stops]] of Object.entries(t)) {
      if (kind !== "categorical") scaleStops.set(name.toLowerCase(), stops);
      const css = kind === "categorical"
        ? stops.map((c, i) => `${c} ${(100 * i) / stops.length}% ${(100 * (i + 1)) / stops.length}%`).join(", ")
        : stops.join(", ");
      scaleCss.set(name.toLowerCase(), `linear-gradient(to right, ${css})`);
    }
  }

  get colors(): Record<string, string> {
    return colorTable;
  }
  set colors(t: Record<string, string>) {
    colorTable = t;
    colorNames = new Map();
    for (const [name, hex] of Object.entries(t)) {
      // the first name for a color wins (the 2006 names come before the CSS ones)
      if (/^[a-z_]\w*$/.test(name) && !colorNames.has(hex.toLowerCase())) colorNames.set(hex.toLowerCase(), name);
    }
  }

  /** The CSS color a code token stands for: a color name (red, dandelion)
   *  or a string holding one ('#ff0000', '255,0,0', 'steelblue'); else null. */
  private codeColor(text: string, classes: string): string | null {
    if (classes.includes("variableName") && !(text in this.docs)) return this.colors[text.toLowerCase()] ?? null;
    if (!classes.includes("string")) return null;
    const m = /^(['"])(.*)\1$/.exec(text);
    if (!m) return null;
    const v = m[2].trim();
    if (/^#[0-9a-f]{6}$/i.test(v)) return v;
    const rgb = /^(\d{1,3}),\s*(\d{1,3}),\s*(\d{1,3})(?:,\s*(\d{1,3}))?$/.exec(v);
    if (rgb) return `rgba(${rgb[1]}, ${rgb[2]}, ${rgb[3]}, ${rgb[4] ? Number(rgb[4]) / 255 : 1})`;
    return this.colors[v.toLowerCase()] ?? null;
  }

  private renderCode(code: string): DocumentFragment {
    // one block per line, so an error can mark the line it happened on
    const frag = document.createDocumentFragment();
    const tree = pythonLanguage.parser.parse(code);
    let line = el("span", "code-line");
    let pos = 0;
    const recent: string[] = [];   // the last two tokens that aren't spaces
    const ops = edgeOps(code, tree);
    let skip = 0;                    // the end of the edge operator drawn last
    const put = (text: string, classes: string) => {
      const span = el("span", classes || "tok");
      if (classes && classes.includes("variableName") && this.termDoc(code.slice(0, pos), text)) {
        span.classList.add("fn");                 // an ERGM term inside a model call: its doc, not the field's values
        span.dataset.doc = `ergm.${text}`;
      } else if (classes && text in this.docs && classes.includes("variableName")) span.classList.add("fn");
      span.dataset.from = String(pos);
      span.textContent = text;
      line.append(span);
      const col = this.codeColor(text, classes);
      const pal = classes.includes("string") ? paletteCss(text) : null;
      // a name that is both a color and a scale ("darkblue") is a scale only after palette=
      if (pal && (!col || recent.join("") === "palette=")) line.append(codeSwatch(pal, text, true));
      else if (col) line.append(codeSwatch(col, text));
      if (text.trim()) recent.splice(0, recent.length, ...recent.slice(-1), text.trim());
      pos += text.length;
    };
    // an edge operator (+> </> ...) is one span, so it can be drawn as one arrow; its text stays as typed
    highlightCode(code, tree, classHighlighter, (text, classes) => {
      while (text) {
        if (pos < skip) {
          const k = Math.min(text.length, skip - pos);
          pos += k;
          text = text.slice(k);
          continue;
        }
        const op = ops.get(pos);
        if (op) {
          const span = edgeOpSpan(op);
          span.dataset.from = String(pos);
          line.append(span);
          skip = pos + op.length;
          continue;
        }
        let k = text.length;
        for (const at of ops.keys()) if (at > pos && at < pos + k) k = at - pos;
        put(text.slice(0, k), classes);
        text = text.slice(k);
      }
    }, () => {
      frag.append(line);
      line = el("span", "code-line");
      pos += 1;
    });
    frag.append(line);
    for (const r of foldRanges(code)) foldCode(frag, r);
    return frag;
  }

  // ---- hovering names and queries in executed code -------------------------------------
  private peekState: { expr: string; spans: HTMLElement[] } | null = null;

  /** The name or query under a token of executed code, with the tokens it spans. */
  private peekAt(t: HTMLElement): { expr: string; spans: HTMLElement[] } | null {
    const src = t.closest<HTMLElement>(".cell-code");
    if (!src || t.dataset.from === undefined || !src.dataset.code) return null;
    const code = src.dataset.code;
    const range = peekRange(code, Number(t.dataset.from));
    if (!range) return null;
    const spans = [...src.querySelectorAll<HTMLElement>("[data-from]")].filter((s) => {
      const f = Number(s.dataset.from);
      return f >= range[0] && f < range[1];
    });
    return { expr: code.slice(range[0], range[1]), spans };
  }

  private setPeek(p: { expr: string; spans: HTMLElement[] } | null, ev: MouseEvent) {
    if (p?.expr === this.peekState?.expr && p?.spans[0] === this.peekState?.spans[0]) return;
    for (const s of this.peekState?.spans ?? []) s.classList.remove("peeking");
    this.peekState = p;
    for (const s of p?.spans ?? []) s.classList.add("peeking");
    this.host.peek?.(p ? p.expr : null, p ? ev : null);
  }

  // ---- output ---------------------------------------------------------------------
  /** The element output goes to: the running cell, or a loose log block. */
  private target(): HTMLElement {
    if (this.current) return this.current;
    const last = this.out.lastElementChild as HTMLElement | null;
    if (last?.classList.contains("log")) return last;
    const log = el("div", "log");
    this.out.append(log);
    return log;
  }

  print(segs: Seg[], gid?: number) {
    const d = el("div", "result");
    if (gid !== undefined) {
      d.dataset.gid = String(gid);
      if (this.graph && gid !== this.graph.gid) d.classList.add("stale");
    }
    for (const s of segs) d.append(renderSeg(s));
    this.append(d);
  }

  /** A block in the output for an inline chart (chart >> inline); the same id
   *  (a live chart recomputing) reuses its block. */
  chartBlock(id: string): HTMLElement {
    const old = [...this.out.querySelectorAll<HTMLElement>(".inline-chart")].find((d) => d.dataset.chart === id);
    if (old) return old;
    const d = el("div", "result inline-chart");
    d.dataset.chart = id;
    if (this.graph) d.dataset.gid = String(this.graph.gid);
    this.append(d);
    // the chart draws after the block is added (Vega is async): keep the end in view as it grows
    const grow = new ResizeObserver(() => this.scroll());
    grow.observe(d);
    setTimeout(() => grow.disconnect(), 3000);
    return d;
  }

  /** Drop the pictures of the current graph's states that are gone (an undone saveState). */
  prunePictures(states: string[]) {
    if (!this.graph) return;
    const keep = new Set(states);
    for (const f of this.out.querySelectorAll<HTMLElement>(`.inline-pictures[data-gid="${this.graph.gid}"] .tile[data-state]`))
      if (!keep.has(f.dataset.state!)) f.remove();
    for (const r of this.out.querySelectorAll(".inline-pictures:empty")) r.remove();
  }

  /** renameState: the state's pictures take the new name (and pictures of the state it replaced go). */
  renamePictures(from: string, to: string, code: string) {
    if (!this.graph) return;
    const tiles = [...this.out.querySelectorAll<HTMLElement>(`.inline-pictures[data-gid="${this.graph.gid}"] .tile[data-state]`)];
    for (const f of tiles) if (f.dataset.state === to) f.remove();
    for (const f of tiles) {
      if (f.dataset.state !== from) continue;
      f.dataset.state = to;
      f.dataset.code = code;
      f.title = `Click: ${code}`;
      f.setAttribute("aria-label", `Load state ${to}`);
      const b = f.querySelector("figcaption b");
      if (b) b.textContent = to;
    }
    for (const r of this.out.querySelectorAll(".inline-pictures:empty")) r.remove();
  }

  /** A row in the output for pictures of the network (saveState, snapshot): pictures in a row
   *  share it. A state saved again drops its older pictures (they would load the new version). */
  pictureBlock(state?: string): HTMLElement {
    if (state !== undefined && this.graph) {
      for (const f of this.out.querySelectorAll<HTMLElement>(`.inline-pictures[data-gid="${this.graph.gid}"] .tile`))
        if (f.dataset.state === state) f.remove();
      for (const r of this.out.querySelectorAll(".inline-pictures:empty")) r.remove();
    }
    const last = this.target().lastElementChild as HTMLElement | null;
    if (last?.classList.contains("inline-pictures") && last.dataset.at === this.atAttr()) return last;
    const d = el("div", "result inline-pictures");
    if (this.graph) d.dataset.gid = String(this.graph.gid);
    this.append(d);
    return d;
  }

  private graph: { gid: number; name: string } | null = null;
  private graphNames = new Map<number, string>();

  /** A new graph is showing: output about earlier graphs stops linking (its
   *  element ids now mean other elements, or nothing). */
  setGraph(gid: number, name: string) {
    this.graph = { gid, name };
    this.graphNames.set(gid, name);
    this.out.querySelectorAll<HTMLElement>(".result[data-gid]").forEach((r) => {
      const stale = Number(r.dataset.gid) !== gid;
      r.classList.toggle("stale", stale);
      if (stale && !r.title) {
        const n = this.graphNames.get(Number(r.dataset.gid));
        r.title = `From an earlier graph${n ? ` (${n})` : ""}: not linked to this one`;
      }
    });
  }

  text(t: string) {
    const tgt = this.target();
    if (this.lastText && this.lastText === tgt.lastElementChild && this.lastText.dataset.at === this.atAttr()) {
      this.lastText.textContent += t;
      this.scroll();
      return;
    }
    this.lastText = el("div", "stdout");
    this.lastText.textContent = t;
    this.append(this.lastText);
  }

  /** An error: the one-line summary, with the full traceback behind "details";
   *  `line` marks that line of the running cell. */
  /** The code of the cell that is running (or ran last). */
  get runningCode() {
    return this.currentCode;
  }

  error(t: string, summary?: string, line?: number, segs?: Seg[], gid?: number, col?: number, end?: number): HTMLElement {
    const d = el("div", "error");
    const short = summary && summary.trim() !== t.trim() ? summary : null;
    const multi = !!(line && this.currentCell && this.currentCode.split("\n").length > 1);
    const column = col !== undefined ? `column ${col + 1}` : "";
    const where = multi ? `Line ${line}${column ? `, ${column}` : ""}: ` : column ? `${column[0].toUpperCase()}${column.slice(1)}: ` : "";
    // nodes and edges the message names are links, like printed output
    const linked = (into: HTMLElement) => {
      into.append(where);
      for (const sg of segs!) into.append(renderSeg(sg));
      d.classList.add("result");
      if (gid !== undefined) {
        d.dataset.gid = String(gid);
        if (this.graph && gid !== this.graph.gid) d.classList.add("stale");
      }
    };
    if (short) {
      const s = el("span", "error-summary");
      if (segs?.length) linked(s);
      else s.textContent = where + short;
      const more = el("button", "error-more");
      more.textContent = "details";
      more.title = "Show the full traceback";
      const full = el("div", "error-full");
      full.textContent = t;
      full.hidden = true;
      more.onclick = () => {
        full.hidden = !full.hidden;
        more.textContent = full.hidden ? "details" : "hide";
      };
      d.append(s, " ", more, full);
    } else if (segs?.length) {
      linked(d);
    } else {
      d.textContent = where + t;
    }
    if (line && this.currentCell) {
      this.errAt = { line, col, end };
      const lines = this.currentCell.querySelectorAll(".cell-code .code-line");
      const lineEl = lines[line - 1] as HTMLElement | undefined;
      lineEl?.classList.add("err-line");
      if (lineEl && col !== undefined) markColumns(lineEl, col, end ?? col);
    }
    this.append(d);
    return d;
  }

  /** Moves an earlier note to the end of the output (one written before the autosaved console was restored). */
  moveToEnd(node: HTMLElement) {
    this.append(node);
  }

  note(t: string): HTMLElement {
    const d = el("div", "note");
    d.textContent = t;
    this.append(d);
    return d;
  }

  /** Clickable snippets that load into the working cell. */
  examples(codes: string[]) {
    const d = el("div", "examples");
    for (const code of codes) {
      const b = el("button", "example");
      b.append(this.renderCode(code));
      b.title = "Copy into the working cell";
      b.onclick = () => this.edit(code);
      d.append(b);
    }
    this.append(d);
  }

  clear() {
    // the running cell stays, to keep showing its output
    const running = this.current?.closest(".cell");
    for (const c of [...this.out.children]) if (c !== running) this.archive(c);
    this.lastText = null;
  }

  /** The top-level line of the running cell that the next output comes from (Python's "at"). */
  outAt?: number;
  private atAttr() {
    return this.current && this.outAt !== undefined ? String(this.outAt) : undefined;
  }

  private append(node: HTMLElement) {
    const at = this.atAttr();
    if (at) node.dataset.at = at;
    const tgt = this.target();
    tgt.append(node);
    while (tgt.childElementCount > 2000) tgt.firstElementChild?.remove();
    this.scroll();
  }

  private scroll() {
    if (this.held && document.querySelector(".live-pop")) return;
    this.holdScroll(null);                 // no widget open (any more): let go
    this.out.scrollTop = this.out.scrollHeight;
  }

  /** While a value widget is open (a slider being dragged), keep the console still:
   *  the re-run output doesn't scroll to the end, and keeps at least its old height
   *  so a shorter result doesn't pull the cell (and the widget's anchor) down.
   *  null lets go. */
  private held: HTMLElement | null = null;
  private holdScroll(out: HTMLElement | null) {
    if (this.held && this.held !== out) this.held.style.minHeight = "";
    this.held = out;
    if (out) out.style.minHeight = `${Math.max(out.offsetHeight, parseFloat(out.style.minHeight) || 0)}px`;
  }

  private setBusy(busy: boolean, cell?: Cell) {
    this._busy = busy;
    document.dispatchEvent(new CustomEvent("guess-busy", { detail: busy }));
    this.inputBox.classList.toggle("busy", busy);
    cell?.root.classList.toggle("running", busy);
  }

  private remember(code: string) {
    if (this.history[this.history.length - 1] !== code) this.history.push(code);
    this.history = this.history.slice(-500);
    this.recalledEdits.clear();
    this.hpos = this.history.length;
    this.draft = "";
    try {
      localStorage.setItem("guess.history", JSON.stringify(this.history));
    } catch {
      /* storage unavailable */
    }
  }

  /** Mark the output that mentions these elements (hovered in the graph, a table, a chart or a legend). */
  highlight(items: Item[] | null) {
    for (const el of this.linkedEls) el.classList.remove("linked");
    this.linkedEls = [];
    if (!items || !items.length || items.length > 5000) return;
    const keys = new Set(items.map(([k, id]) => k + id));
    this.out.querySelectorAll<HTMLElement>(".result:not(.stale) [data-k=n], .result:not(.stale) [data-k=e]").forEach((x) => {
      if (keys.has(x.dataset.k! + x.dataset.id) && x !== this.hot) {
        x.classList.add("linked");
        this.linkedEls.push(x);
      }
    });
  }

  /** The nodes and edges in the text selected in the output, when `target`
   *  (what was right-clicked) is part of it; null when there's no such selection.
   *  A name cut off by the selection counts whole (selecting "25" of v25 means
   *  v25), and the selection grows to show that. */
  private selectedItems(target: Node): Item[] | null {
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
    const range = sel.getRangeAt(0);
    if (!this.out.contains(range.commonAncestorContainer) || !range.intersectsNode(target)) return null;
    const out: Item[] = [];
    const seen = new Set<string>();
    const add = (it: Item) => {
      if (!seen.has(it[0] + it[1])) (seen.add(it[0] + it[1]), out.push(it));
    };
    const spans: HTMLElement[] = [];
    this.out.querySelectorAll<HTMLElement>(".result:not(.stale) [data-k]").forEach((x) => {
      if (!range.intersectsNode(x) || x.classList.contains("gone") || !x.getClientRects().length) return;
      const k = x.dataset.k;
      if (k === "n" && x.classList.contains("end")) {
        // one end of an "a-b" edge: the node, unless the edge itself is selected
        const conn = x.parentElement?.querySelector(".conn");
        if (conn && range.intersectsNode(conn)) return;
        add(["n", Number(x.dataset.id)]);
      } else if (k === "n") {
        add(["n", Number(x.dataset.id)]);
      } else if (k === "e") {
        const conn = x.querySelector(".conn");
        if (conn && !range.intersectsNode(conn)) return;   // only its ends' names
        add(["e", Number(x.dataset.id)]);
      } else if (!x.querySelector("[data-k]")) {
        // a summary standing for elements ("12 edges", a value of a field)
        for (const it of collect(x)) add(it);
      } else return;
      spans.push(x);
    });
    if (spans.length) {
      // show what counts: grow the selection to whole names
      const r = range.cloneRange();
      const first = spans[0], last = spans[spans.length - 1];
      if (first.contains(r.startContainer) || first === r.startContainer) r.setStartBefore(first);
      if (last.contains(r.endContainer) || last === r.endContainer) r.setEndAfter(last);
      sel.removeAllRanges();
      sel.addRange(r);
    }
    return out;
  }

  /** Strike through printed nodes and edges that no longer exist (deleted);
   *  `exists` says whether an element is still in the graph. */
  markGone(exists: (k: "n" | "e", id: number) => boolean) {
    this.out.querySelectorAll<HTMLElement>(".result:not(.stale) [data-k=n], .result:not(.stale) [data-k=e]").forEach((x) => {
      const gone = !exists(x.dataset.k as "n" | "e", Number(x.dataset.id));
      if (gone !== x.classList.contains("gone")) {
        x.classList.toggle("gone", gone);
        x.title = gone ? "Deleted" : "";
      }
    });
  }

  // ---- linked hovering ---------------------------------------------------------------
  private onOver(ev: MouseEvent) {
    const t = (ev.target as HTMLElement).closest<HTMLElement>("[data-k]");
    this.setHot(t && this.out.contains(t) && !t.closest(".stale") && !t.classList.contains("gone") ? t : null, ev);
  }

  private setHot(t: HTMLElement | null, ev: MouseEvent | null) {
    if (t === this.hot) return;
    this.hot?.classList.remove("hot");
    this.hot = t;
    if (t) {
      t.classList.add("hot");
      this.host.hover(collect(t), t, ev);
    } else {
      this.host.hover(null, null, null);
    }
  }
}

// ---- helpers -------------------------------------------------------------------------

/** One line that only changes what is shown, not the graph: going to a saved state, highlighting,
 *  showing a subset, moving the camera, or drawing a sample without a new tab (bestSample's rows). */
const VIEW_LINE = /^\s*(?:(?:morph|loadState|showTime|highlightOnly|showOnly|showAll|center|select)\(.*\)|\w+\s*,\s*\w+\s*=\s*sampleGraph\(.*\btab\s*=\s*false\b.*\))\s*;?\s*$/;

/** Code that only switches the view (every line a VIEW_LINE), so a following switch can replace its cell. */
export function isViewSwitch(code: string): boolean {
  const lines = code.split("\n").filter((l) => l.trim() && !l.trim().startsWith("#"));
  return lines.length > 0 && lines.every((l) => VIEW_LINE.test(l));
}

/** The [from, to) of what hovering offset `pos` of `code` should show: a
 *  comparison (with its whole chain, as in 3 < degree < 6) when the name is part
 *  of one, the whole expression when on & | and or not, otherwise the name.
 *  Calls are never included (the worker refuses them anyway). */
/** Long literal lists of nodes and edges in code (a right-click menu's
 *  "(v1, v2, v3, …).color = red"): the stretch to fold, after the first item. */
const ITEM = /^\s*(?:[A-Za-z_]\w*|g\.getNodeByName\("(?:[^"\\]|\\.)*"\)|\((?:[A-Za-z_]\w*|g\.getNodeByName\("(?:[^"\\]|\\.)*"\)) (?:-|->) (?:[A-Za-z_]\w*|g\.getNodeByName\("(?:[^"\\]|\\.)*"\))\))\s*$/;
const FOLD_MIN = 6;
let colorTable: Record<string, string> = {};
let colorNames = new Map<string, string>();   // "#rrggbb" -> its first name
let scaleCss = new Map<string, string>();     // lower-case scale name -> CSS gradient
let scaleStops = new Map<string, string[]>(); // lower-case gradient name -> its colors

/** A color as generated code: its name (a bare identifier, as in red) when it
 *  is exactly a named color, else a quoted string ("#e8384f"). Takes a name
 *  or "#rrggbb". */
export function colorExpr(c: string): string {
  const v = c.trim().toLowerCase();
  if (/^[a-z_]\w*$/.test(v) && v in colorTable) return v;
  return colorNames.get(v) ?? JSON.stringify(/^#[0-9a-f]{6}$/.test(v) ? v : c);
}

export function foldRanges(code: string): { from: number; to: number; count: number; open: number }[] {
  const out: { from: number; to: number; count: number; open: number }[] = [];
  const stack: number[] = [];
  let quote = "";
  for (let i = 0; i < code.length; i++) {
    const ch = code[i];
    if (quote) {
      if (ch === "\\") i++;
      else if (ch === quote) quote = "";
      continue;
    }
    if (ch === "'" || ch === '"') quote = ch;
    else if (ch === "(") stack.push(i);
    else if (ch === ")" && stack.length) {
      const open = stack.pop()!;
      const inner = code.slice(open + 1, i);
      // split at top-level commas
      const items: [number, number][] = [];
      let depth = 0, start = 0, q = "";
      for (let k = 0; k <= inner.length; k++) {
        const c = inner[k];
        if (q) { if (c === "\\") k++; else if (c === q) q = ""; continue; }
        if (c === "'" || c === '"') q = c;
        else if (c === "(") depth++;
        else if (c === ")") depth--;
        else if ((c === "," && depth === 0) || k === inner.length) { items.push([start, k]); start = k + 1; }
      }
      if (items.length < FOLD_MIN || !items.every(([a, b]) => ITEM.test(inner.slice(a, b)))) continue;
      // keep the first item; fold the rest (with its comma)
      for (let j = out.length - 1; j >= 0; j--) if (out[j].from > open) out.splice(j, 1);
      out.push({ from: open + 1 + items[0][1], to: i, count: items.length - 1, open });
    }
  }
  return out;
}

/** The CSS gradient of a color scale named by `text` ("viridis" or '"Set2"'), else null. */
function paletteCss(text: string): string | null {
  const name = text.replace(/^(['"])(.*)\1$/, "$2").toLowerCase();
  const m = name.match(/^\s*(.+?)\s*\[\s*([\d.]+)\s*:\s*([\d.]+)\s*\]\s*([_\-\s.]r)?\s*$/);
  if (!m) return scaleCss.get(name) ?? null;
  // "plasma[0.25:0.75]": the part of the gradient between lo and hi, stretched to the strip
  const base = m[1], rev = !!m[4];
  let stops = scaleStops.get(base);
  if (!stops && /[_\-\s.]r$/.test(base)) stops = scaleStops.get(base.slice(0, -2))?.slice().reverse();
  const lo = +m[2], hi = +m[3];
  if (!stops || !(0 <= lo && lo < hi && hi <= 1)) return null;
  const at = (i: number) => (((i / (stops!.length - 1)) - lo) / (hi - lo)) * 100;
  const css = stops.map((c, i) => `${c} ${(rev ? 100 - at(i) : at(i)).toFixed(1)}%`);
  return `linear-gradient(to right, ${(rev ? css.reverse() : css).join(", ")})`;
}

/** A small swatch after a color (or a strip after a color scale) in code (not part of the code's text). */
function codeSwatch(color: string, text: string, palette = false): HTMLElement {
  const sw = el("span", palette ? "swatch code-swatch palette-swatch" : "swatch code-swatch");
  sw.style.setProperty("--swatch", color);
  sw.title = palette ? `color scale ${text.replace(/^['"]|['"]$/g, "")}` : `${text.replace(/^['"]|['"]$/g, "")}: ${color}`;
  sw.setAttribute("aria-hidden", "true");
  return sw;
}

/** Wrap the code tokens in [from, to) in a folded span with a "… +N more" toggle. */
function foldCode(frag: DocumentFragment, r: { from: number; to: number; count: number; open: number }) {
  const spans = [...frag.querySelectorAll<HTMLElement>("[data-from]")].filter((s) => {
    const f = Number(s.dataset.from);
    return f >= r.from && f < r.to;
  });
  if (!spans.length) return;
  const body = el("span", "code-fold-body");
  spans[0].before(body);
  body.append(...spans);
  const toggle = el("span", "code-fold");
  toggle.setAttribute("role", "button");
  // hovering the count stands for the whole list (as its brackets do)
  toggle.dataset.from = String(r.open);
  const set = (folded: boolean) => {
    body.hidden = folded;
    toggle.textContent = folded ? `, … +${r.count} more` : " ▴";
    toggle.title = folded ? `Show all ${r.count + 1}` : "Fold the list";
  };
  toggle.addEventListener("click", (ev) => {
    ev.stopPropagation();
    set(!body.hidden);
  });
  toggle.addEventListener("dblclick", (ev) => ev.stopPropagation());
  body.after(toggle);
  set(true);
}

export function peekRange(code: string, pos: number): [number, number] | null {
  const tree = pythonLanguage.parser.parse(code);
  let node = tree.resolveInner(pos, 1);
  const isCmp = (n: typeof node | null) => !!n && n.name === "BinaryExpression" &&
    !!(n.getChild("CompareOp") || n.getChild("in") || n.getChild("is"));
  const chain = (n: typeof node) => {
    while (n.parent && isCmp(n.parent)) n = n.parent;
    return n;
  };
  const p = node.parent;
  if (["CompareOp", "in", "is"].includes(node.name) && p && isCmp(p)) return [chain(p).from, chain(p).to];
  if (["BitOp", "and", "or"].includes(node.name) && p?.name === "BinaryExpression") return [p.from, p.to];
  if (node.name === "not" && p?.name === "UnaryExpression") return [p.from, p.to];
  // the brackets or commas of a tuple of nodes and edges ((v2, v7, v11).color = blue): the whole set
  if (["(", ")", ","].includes(node.name) && p?.name === "TupleExpression") return [p.from, p.to];
  if (node.name !== "VariableName") return null;
  // a callee (colorize in colorize(dept)) has its documentation instead
  if (p?.name === "CallExpression" && p.firstChild?.from === node.from) return null;
  for (let a = node.parent; a; a = a.parent) {
    if (isCmp(a)) {
      const c = chain(a);
      return [c.from, c.to];
    }
    if (!["BinaryExpression", "ParenthesizedExpression", "UnaryExpression"].includes(a.name)) break;
  }
  return [node.from, node.to];
}

function el(tag: string, cls?: string) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  return e;
}

function lineBefore(s: EditorState, pos: number) {
  const line = s.doc.lineAt(pos);
  return line.text.slice(0, pos - line.from);
}

function signature(doc: string, name: string) {
  const sig = doc.split("\n")[0];
  return sig.startsWith(name) ? sig.slice(name.length) : "";
}

function docDom(doc: string) {
  const d = el("div", "cm-doc");
  const [sig, ...rest] = doc.split("\n");
  const h = el("div", "cm-doc-sig");
  h.textContent = sig;
  d.append(h);
  const body = reflowDoc(rest.join("\n").trim(), sig);
  if (body) {
    const p = el("div", "cm-doc-body");
    p.textContent = body;
    d.append(p);
  }
  return d;
}

/** The error of a failed command, marked in its code back in the working cell: the line,
 *  and the columns it points at (a thin mark where something is missing). Edits carry the
 *  marks along; the next run clears them. */
class ErrGap extends WidgetType {
  toDOM() {
    return el("span", "err-at err-gap");
  }
}
const markError = StateEffect.define<{ line: number; col?: number; end?: number } | null>();
const errorMarks = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(marks, tr) {
    marks = marks.map(tr.changes);
    for (const e of tr.effects) {
      if (!e.is(markError)) continue;
      const at = e.value, doc = tr.state.doc;
      if (!at || at.line > doc.lines) {
        marks = Decoration.none;
        continue;
      }
      const ln = doc.line(at.line);
      const ranges = [Decoration.line({ class: "cm-err-line" }).range(ln.from)];
      if (at.col !== undefined) {
        const a = Math.min(ln.from + at.col, ln.to), b = Math.min(ln.from + (at.end ?? at.col), ln.to);
        ranges.push(b > a ? Decoration.mark({ class: "cm-err-at" }).range(a, b)
          : Decoration.widget({ widget: new ErrGap(), side: 1 }).range(a));
      }
      marks = Decoration.set(ranges, true);
    }
    return marks;
  },
  provide: (f) => EditorView.decorations.from(f),
});

/** Mark columns [from, to) of a highlighted code line (whose text is spread over
 *  token spans): wrap them in .err-at, or, when from == to (something missing
 *  there), put a thin .err-at.err-gap mark at that point. */
function markColumns(line: HTMLElement, from: number, to: number) {
  const walker = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
  const texts: Text[] = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) texts.push(n as Text);
  let pos = 0;
  if (to <= from) {
    const gap = el("span", "err-at err-gap");
    for (const t of texts) {
      if (from <= pos + t.data.length) {
        const rest = t.splitText(from - pos);
        rest.before(gap);
        return;
      }
      pos += t.data.length;
    }
    line.append(gap);                         // at the very end of the line
    return;
  }
  for (const t of texts) {
    const len = t.data.length;                // before splitting shortens it
    const a = Math.max(from, pos), b = Math.min(to, pos + len);
    if (a < b) {
      const mid = t.splitText(a - pos);
      mid.splitText(b - a);
      const mark = el("span", "err-at");
      mid.before(mark);
      mark.append(mid);
    }
    pos += len;
  }
}

/** Operators as typeset: edge connectors in output (an en dash for "-", arrows), and the
 *  edge-editing operators drawn as arrows in code while ligatures are on. A new glyph is one row. */
export const OP_GLYPHS: Record<string, string> = {
  "-": "\u2013", "->": "\u2192", "<-": "\u2190", "<->": "\u2194",
  "+>": "\u2945", "<+": "\u2946", "<+>": "\u2946\u2945",          // add: ⥅ ⥆ ⥆⥅
  "/>": "\u219B", "</": "\u219A", "</>": "\u21AE",                 // remove: ↛ ↚ ↮
  "&": "\u2229", "|": "\u222A", "~": "\u00AC",                      // intersection, union, complement: ∩ ∪ ¬
  ">>": "\u21A6", ">/>": "\u21F8",                               // x >> table, dept >> color: ↦; dept >/> color (reset): ⇸
};
// the code font draws these itself (ligatures); the rest of the table is drawn by edgeOpSpan
const FONT_DRAWN = new Set(["-", "->", "<-", "<->"]);
// longest first; <+ and </ before a number stay a comparison (x <+ 1), as the compiler reads them;
// &=, |= and >>= stay as typed
const EDGE_OP_RE = new RegExp(Object.keys(OP_GLYPHS).filter((k) => !FONT_DRAWN.has(k))
  .sort((a, b) => b.length - a.length)
  .map((k) => k.replace(/[+/|]/g, "\\$&") + (/[+/]$/.test(k) ? "(?!\\s*\\.?\\d)" : /^(&|\||>>)$/.test(k) ? "(?![=&|>])" : "")).join("|"), "g");

function connector(c: string): string {
  return OP_GLYPHS[c] ?? c;
}

/** An edge operator in code: its text as typed, with the arrow drawn over it (style.css .edge-op). */
function edgeOpSpan(op: string): HTMLElement {
  const s = el("span", "tok-operator edge-op");
  s.dataset.g = OP_GLYPHS[op];
  s.textContent = op;
  return s;
}

const outsideCode = (tree: ReturnType<typeof syntaxTree>, at: number) => !/String|Comment/.test(tree.resolveInner(at, 1).name);

/** The edge operators in code (not in strings or comments): start offset -> operator. */
function edgeOps(code: string, tree: ReturnType<typeof syntaxTree>): Map<number, string> {
  return new Map([...code.matchAll(EDGE_OP_RE)].filter((m) => outsideCode(tree, m.index!)).map((m) => [m.index!, m[0]]));
}

class EdgeOpWidget extends WidgetType {
  constructor(readonly op: string) {
    super();
  }
  eq(o: EdgeOpWidget) {
    return o.op === this.op;
  }
  toDOM() {
    return edgeOpSpan(this.op);
  }
}
const edgeOpMatcher = new MatchDecorator({
  regexp: EDGE_OP_RE,
  decorate: (add, from, to, m, view) => {
    if (outsideCode(syntaxTree(view.state), from)) add(from, to, Decoration.replace({ widget: new EdgeOpWidget(m[0]) }));
  },
});
/** The working cell's edge operators drawn as arrows; the text stays ASCII, and the cursor and
 *  Backspace treat each as one character (atomic). Only while ligatures are on. */
const edgeOpGlyphs = ViewPlugin.fromClass(class {
  decos: DecorationSet;
  constructor(v: EditorView) {
    this.decos = edgeOpMatcher.createDeco(v);
  }
  update(u: ViewUpdate) {
    this.decos = edgeOpMatcher.updateDeco(u, this.decos);
  }
}, {
  decorations: (p) => p.decos,
  provide: (p) => EditorView.atomicRanges.of((v) => v.plugin(p)?.decos ?? Decoration.none),
});

export function renderSeg(s: Seg): Node {
  if (typeof s === "string") return document.createTextNode(s);
  if ("tbl" in s) return renderTable(s);
  if ("col" in s) return renderSwatch(s);
  if ("g" in s) {
    const span = el("span", "grp");
    span.dataset.k = "g";
    if (s.a) span.dataset.a = s.a;
    if (s.x?.length) span.dataset.x = JSON.stringify(s.x);
    if (s.q) span.dataset.q = s.q;
    if (s.p) span.dataset.preview = s.p;
    if (s.h) span.dataset.highlight = s.h;
    if (s.v) span.dataset.kept = s.v;
    if (s.r) {
      span.dataset.run = s.r;
      span.classList.add("run-link");
      span.title = `Click to run ${s.r}`;
    }
    for (const c of s.g) span.append(renderSeg(c));
    collapsible(span, !!s.c);
    if (s.l) {
      // the set's label, just inside its opening bracket (folded or not)
      const open = [...span.childNodes].find((k) => k instanceof Text && k.data in CLOSE);
      if (open) {
        const lab = el("span", "grp-label");
        lab.textContent = `${s.l}: `;
        open.after(lab);
      }
    }
    return span;
  }
  const span = el("span", "n" in s ? "obj node" : "obj edge");
  span.dataset.k = "n" in s ? "n" : "e";
  span.dataset.id = String("n" in s ? s.n : s.e);
  // an edge shown as "a-b": each end is its node, the connector the edge
  const ends = "e" in s ? s.ends : undefined;
  const [a, b] = ends ?? [];
  if (a && b && s.t.length > a[1].length + b[1].length && s.t.startsWith(a[1]) && s.t.endsWith(b[1])) {
    const end = (id: number, name: string) => {
      const x = el("span", "obj node end");
      x.dataset.k = "n";
      x.dataset.id = String(id);
      x.textContent = name;
      return x;
    };
    const conn = el("span", "conn");
    conn.textContent = connector(s.t.slice(a[1].length, s.t.length - b[1].length));
    span.append(end(a[0], a[1]), conn, end(b[0], b[1]));
  } else {
    span.textContent = s.t;
  }
  return span;
}

/** An output block as static HTML for the report: no controls or handlers, folded parts
 *  shown (tables whole, runs and tracebacks behind <details>), numbers marked for alignment. */
function staticHtml(x: Element): string {
  let c = x.cloneNode(true) as HTMLElement;
  const canvases = x.querySelectorAll("canvas");
  c.querySelectorAll("canvas").forEach((cv, i) => {      // a cloned canvas is blank: its picture instead
    const img = el("img") as HTMLImageElement;
    img.src = canvases[i].toDataURL();
    img.style.cssText = cv.style.cssText;
    cv.replaceWith(img);
  });
  const more = c.classList.contains("out-run") ? c.querySelector(".run-more") : null, first = c.firstElementChild;
  if (more && first) {        // a collapsed run (outruns.ts): its first line and a note, the rest when opened
    const rest = [...more.children];
    const same = rest.every((l) => l.textContent === first.textContent);
    const d = el("details", "out-run"), sum = el("summary");
    sum.append(first, Object.assign(el("span", "run-note"), { textContent: same ? ` ×${rest.length + 1}` : ` … ${rest.length} similar lines` }));
    d.append(sum, ...rest);
    c = d;
  }
  for (const f of c.querySelectorAll(".error-full")) {
    const d = el("details"), sum = Object.assign(el("summary"), { textContent: "details" });
    f.replaceWith(d);
    f.removeAttribute("hidden");
    d.append(sum, f);
  }
  c.querySelectorAll("script, button, .col-grip, .list-toggle, .tbl-short, .list-short").forEach((e) => e.remove());
  for (const e of [c, ...c.querySelectorAll("*")]) {
    e.classList.remove("collapsed", "hot", "linked", "line-hot");
    for (const a of [...e.attributes]) if (/^on/i.test(a.name) || /^\s*javascript:/i.test(a.value)) e.removeAttribute(a.name);
  }
  for (const t of c.querySelectorAll("table.out-tbl")) {
    const rows = t.querySelectorAll("tbody tr").length;
    for (const td of t.querySelectorAll("td")) if (/^\s*[-−–]?[\d,]*\.?\d+(e[-+]?\d+)?%?\s*$/i.test(td.textContent ?? "")) td.classList.add("num");
    if (rows > 25) {
      t.closest(".tbl-box")?.classList.add("long");
      t.prepend(Object.assign(el("caption"), { textContent: `${rows} rows` }));
    }
  }
  return c.outerHTML;
}

/** A color in the output: a small square of it; hovering gives its rgb
 *  value and name. Its text stays in the page (hidden), so copying works. */
function renderSwatch(s: Extract<Seg, { col: unknown }>): HTMLElement {
  const [r, g, b, a] = s.col;
  const sw = el("span", "swatch");
  const fill = `rgba(${r}, ${g}, ${b}, ${+(a / 255).toFixed(2)})`;
  sw.style.setProperty("--swatch", fill);
  const rgb = a === 255 ? `rgb(${r}, ${g}, ${b})` : `rgba(${r}, ${g}, ${b}, ${a})`;
  const text = s.t.replace(/^'(.*)'$/, "$1");
  sw.title = s.nm && s.nm !== text ? `${text} — ${s.nm}, ${rgb}` : s.nm ? `${s.nm} — ${rgb}` : `${text === rgb ? "" : text + " — "}${rgb}`;
  const hidden = el("span", "swatch-text");
  hidden.textContent = s.t;
  sw.append(hidden);
  return sw;
}

/** A table printed in the console (x >> table): linked cells, columns that
 *  sort when their header is clicked, and an arrow to fold it to one line. */
function renderTable(s: Extract<Seg, { tbl: unknown }>): HTMLElement {
  const span = el("span", "grp out-table");
  span.dataset.k = "g";
  if (s.a) span.dataset.a = s.a;
  if (s.x?.length) span.dataset.x = JSON.stringify(s.x);
  const { cols, rows } = s.tbl;
  const table = el("table", "out-tbl");
  const head = el("tr");
  const body = el("tbody");
  const trs = rows.map((r) => {
    const tr = el("tr");
    if (r.some((c) => typeof c === "object" && (("p" in c && c.p) || ("h" in c && c.h) || ("v" in c && c.v)))) tr.classList.add("preview-row");
    // a row is a group of its own: hovering a plain cell (a number) shows that row's
    // elements, not the whole table's
    tr.dataset.k = "g";
    tr.dataset.a = `${cols[0]} ${typeof r[0] === "string" ? r[0] : ""}`.trim();
    for (const c of r) {
      const td = el("td");
      td.append(renderSeg(c));
      tr.append(td);
    }
    return tr;
  });
  body.append(...trs);
  let sorted = -1, desc = false;
  cols.forEach((name, i) => {
    const th = el("th");
    th.textContent = name;
    th.title = `Sort by ${name}`;
    th.addEventListener("click", (ev) => {
      ev.stopPropagation();
      desc = sorted === i ? !desc : false;
      sorted = i;
      const text = (tr: HTMLElement) => tr.children[i]?.textContent ?? "";
      // numbers as printed: thousands separators, a typographic minus
      const num = (t: string) => (t.trim() === "" ? -Infinity : Number(t.trim().replace(/,/g, "").replace(/^[−–]/, "-")));
      const nums = trs.every((tr) => !isNaN(num(text(tr))));
      const order = [...trs].sort((a, b) => {
        const d = nums ? num(text(a)) - num(text(b))
          : text(a).localeCompare(text(b), undefined, { numeric: true });
        return desc ? -d : d;
      });
      body.replaceChildren(...order);
      head.querySelectorAll("th").forEach((h, j) => h.dataset.sort = j === i ? (desc ? "▼" : "▲") : "");
    });
    th.append(colGrip(table, th));
    head.append(th);
  });
  const thead = el("thead");
  thead.append(head);
  table.append(thead, body);
  const box = el("span", "tbl-box");
  box.append(table);
  const short = el("span", "tbl-short");
  short.textContent = `table: ${cols.join(", ")} (${rows.length} row${rows.length === 1 ? "" : "s"})`;
  const arrow = el("sup", "list-toggle");
  arrow.setAttribute("role", "button");
  const set = (c: boolean) => {
    span.classList.toggle("collapsed", c);
    arrow.textContent = c ? "▸" : "▾";
    arrow.title = c ? `Show the table (${rows.length} rows)` : "Collapse";
  };
  arrow.addEventListener("click", (ev) => {
    ev.stopPropagation();
    set(!span.classList.contains("collapsed"));
  });
  arrow.addEventListener("contextmenu", (ev) => ev.stopPropagation());
  span.append(arrow, short, box);
  set(!!s.c);
  return span;
}

/** A handle on a header's right edge: dragging it sets that column's width.
 *  The first drag pins every column at its current width (fixed layout), so
 *  the others stay put; double-click goes back to automatic widths. */
function colGrip(table: HTMLElement, th: HTMLElement): HTMLElement {
  const grip = el("span", "col-grip");
  grip.title = "Drag to resize; double-click to fit";
  grip.addEventListener("click", (ev) => ev.stopPropagation());     // not a sort
  grip.addEventListener("dblclick", (ev) => {
    ev.stopPropagation();
    table.classList.remove("sized");
    table.style.width = "";
    table.querySelectorAll<HTMLElement>("thead th").forEach((h) => h.style.width = "");
  });
  grip.addEventListener("pointerdown", (ev) => {
    ev.preventDefault();
    ev.stopPropagation();
    const ths = [...table.querySelectorAll<HTMLElement>("thead th")];
    if (!table.classList.contains("sized")) {
      const ws = ths.map((h) => h.getBoundingClientRect().width);
      ths.forEach((h, i) => h.style.width = `${ws[i]}px`);
      table.style.width = `${ws.reduce((a, b) => a + b, 0)}px`;
      table.classList.add("sized");
    }
    const x0 = ev.clientX, w0 = parseFloat(th.style.width), t0 = parseFloat(table.style.width);
    grip.setPointerCapture(ev.pointerId);
    const move = (e: PointerEvent) => {
      const w = Math.max(24, w0 + e.clientX - x0);
      th.style.width = `${w}px`;
      table.style.width = `${t0 + w - w0}px`;
    };
    const up = () => {
      grip.removeEventListener("pointermove", move);
      grip.removeEventListener("pointerup", up);
      grip.removeEventListener("pointercancel", up);
    };
    grip.addEventListener("pointermove", move);
    grip.addEventListener("pointerup", up);
    grip.addEventListener("pointercancel", up);
  });
  return grip;
}

const CLOSE: Record<string, string> = { "[": "]", "(": ")", "{": "}" };

/** A printed list of more than one item gets a small arrow to fold it to its
 *  first item and a count ("[v3, … +31 more]"). */
function collapsible(span: HTMLElement, collapsed: boolean) {
  const kids = [...span.childNodes];
  const first = kids[0], last = kids[kids.length - 1];
  if (kids.length < 3 || !(first instanceof Text) || !(last instanceof Text)) return;
  const open = first.data;
  if (!(open in CLOSE) || last.data !== CLOSE[open]) return;
  // the items: runs of nodes between ", " separators
  const inner = kids.slice(1, -1);
  const items: Node[][] = [[]];
  for (const k of inner) {
    if (k instanceof Text && k.data === ", ") items.push([]);
    else items[items.length - 1].push(k);
  }
  let count = items.length;
  const tail = items[items.length - 1];
  const more = tail.length === 1 && tail[0] instanceof Text ? /^\.\.\. (\d+) more$/.exec(tail[0].data) : null;
  if (more) count += Number(more[1]) - 1;
  if (count < 2 || !items[0].length) return;
  const body = el("span", "list-body");
  body.append(...inner);
  // the folded form (built only while folded, so elements aren't shown twice)
  const short = el("span", "list-short");
  const firstItem = items[0];
  const arrow = el("sup", "list-toggle");
  arrow.setAttribute("role", "button");
  const set = (c: boolean) => {
    span.classList.toggle("collapsed", c);
    if (c) {
      short.replaceChildren(...firstItem.map((k) => k.cloneNode(true)), `, … +${count - 1} more`);
    } else short.replaceChildren();
    arrow.textContent = c ? "▸" : "▾";
    arrow.title = c ? `Show all ${count} items` : "Collapse";
  };
  arrow.addEventListener("click", (ev) => {
    ev.stopPropagation();
    set(!span.classList.contains("collapsed"));
  });
  arrow.addEventListener("contextmenu", (ev) => ev.stopPropagation());
  span.replaceChildren(arrow, first, body, short, last);
  span.classList.add("foldable");
  set(collapsed);
}

/** All graph elements inside an output span (the span itself if it is one). */
export function collect(t: HTMLElement): Item[] {
  if (t.dataset.k === "n" || t.dataset.k === "e") return [[t.dataset.k, Number(t.dataset.id)]];
  const out: Item[] = [];
  // a folded list's first item is shown twice (folded and not): count it once
  const own = t.closest(".list-short");
  const mine = (x: HTMLElement) => x.closest(".list-short") === own;
  // (an edge's ends stand for the edge here, not for their nodes)
  t.querySelectorAll<HTMLElement>("[data-k=n]:not(.end),[data-k=e]").forEach((x) => {
    if (mine(x)) out.push([x.dataset.k as "n" | "e", Number(x.dataset.id)]);
  });
  // members past the display limit, and the elements behind a summary
  for (const g of [t, ...t.querySelectorAll<HTMLElement>("[data-x]")]) {
    if (g.dataset.x && (g === t || mine(g))) for (const it of JSON.parse(g.dataset.x) as Item[]) out.push(it);
  }
  return out;
}

/** Tooltip body for a group span: its annotation and the first few members. */
export function groupTip(t: HTMLElement): { title: string; lines: string[] } {
  const box = t.querySelector<HTMLElement>(":scope > .list-body") ?? t;
  const members = Array.from(box.children).filter((c) => (c as HTMLElement).dataset.k) as HTMLElement[];
  const items = collect(t);
  const nodes = items.filter((i) => i[0] === "n").length;
  const edges = items.filter((i) => i[0] === "e").length;
  const hulls = items.length - nodes - edges;
  const parts = [];
  if (hulls) parts.push(`${hulls} shape${hulls === 1 ? "" : "s"}`);
  if (nodes) parts.push(`${nodes} node${nodes === 1 ? "" : "s"}`);
  if (edges) parts.push(`${edges} edge${edges === 1 ? "" : "s"}`);
  const title = (t.dataset.a ? t.dataset.a + " — " : "") + (parts.join(", ") || "empty");
  const lines = members.slice(0, MAX_TIP_ITEMS).map((m) =>
    m.dataset.k === "g" ? (m.dataset.a || "group") + ` (${collect(m).length})` : m.textContent || "");
  if (members.length > MAX_TIP_ITEMS) lines.push(`… ${members.length - MAX_TIP_ITEMS} more`);
  return { title, lines };
}


/** The innermost unclosed call before the cursor: its name, argument index and
 *  any keyword being typed; offsetFromEnd is the distance back to its "(". */
export function enclosingCall(text: string): { name: string; arg: number; keyword: string | null; offsetFromEnd: number } | null {
  let depth = 0, arg = 0, quote = "";
  for (let i = text.length - 1; i >= 0; i--) {
    const ch = text[i];
    if (quote) {
      if (ch === quote && text[i - 1] !== "\\") quote = "";
      continue;
    }
    if (ch === '"' || ch === "'") quote = ch;
    else if (ch === ")" || ch === "]" || ch === "}") depth++;
    else if (ch === "[" || ch === "{") {
      if (depth === 0) return null;
      depth--;
    } else if (ch === "(") {
      if (depth > 0) {
        depth--;
        continue;
      }
      const m = /([A-Za-z_]\w*)\s*$/.exec(text.slice(0, i));
      if (!m) return null;
      const segment = text.slice(i + 1);
      const kw = /(?:^|,)\s*([A-Za-z_]\w*)\s*=[^=]*$/.exec(segment);
      return { name: m[1], arg, keyword: kw ? kw[1] : null, offsetFromEnd: text.length - i };
    } else if (ch === "," && depth === 0) arg++;
  }
  return null;
}

function sigDom(sig: string, name: string, arg: number, keyword: string | null): HTMLElement {
  const box = el("div", "cm-sig");
  const open = sig.indexOf("(");
  const inner = open >= 0 ? sig.slice(open + 1, sig.lastIndexOf(")")) : "";
  const params: string[] = [];
  let depth = 0, cur = "";
  for (const ch of inner) {
    if (ch === "," && depth === 0) {
      params.push(cur.trim());
      cur = "";
      continue;
    }
    if ("([{".includes(ch)) depth++;
    if (")]}".includes(ch)) depth--;
    cur += ch;
  }
  if (cur.trim()) params.push(cur.trim());
  let active = -1;
  if (keyword) active = params.findIndex((p) => p.replace(/^\*+/, "").split(/[=:]/)[0].trim() === keyword);
  if (active < 0) {
    active = Math.min(arg, params.length - 1);
    const star = params.findIndex((p) => p.startsWith("*") && !p.startsWith("**"));
    if (star >= 0 && arg >= star) active = star;
  }
  const nameEl = el("span", "cm-sig-name");
  nameEl.textContent = name;
  box.append(nameEl, "(");
  params.forEach((p, k) => {
    if (k) box.append(", ");
    const pe = el("span", k === active ? "cm-sig-param active" : "cm-sig-param");
    pe.textContent = p;
    box.append(pe);
  });
  box.append(")");
  return box;
}

/** "⌘" on a Mac, "Ctrl+" elsewhere (for notes that name a shortcut). */
function modKey(): string {
  return /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl+";
}

/** The family a Google Fonts css link loads (…/css2?family=Fira+Code:wght@400 → Fira Code),
 *  or null if font isn't such a link. Only https://fonts.googleapis.com links are used. */
export function googleFontFamily(font: string): string | null {
  let u: URL;
  try {
    u = new URL(font.trim());
  } catch {
    return null;
  }
  if (u.protocol !== "https:" || u.hostname !== "fonts.googleapis.com") return null;
  return u.searchParams.get("family")?.split(":")[0].trim() || null;
}

/** Set the code font (--code-font), loading a Google Fonts link's stylesheet first. */
function applyCodeFont(font: string) {
  font = font.trim();
  document.body.dataset.codeFont = font;
  document.getElementById("guess-code-font")?.remove();
  const google = googleFontFamily(font);
  if (google) {
    const link = Object.assign(document.createElement("link"), { id: "guess-code-font", rel: "stylesheet", href: font });
    document.head.append(link);
  }
  const family = google ?? font;
  // a name with spaces needs quotes; a list with commas ("Fira Code, Menlo") is used as it is
  const css = !family ? "" : family.includes(",") || /^["']/.test(family) ? family : `"${family.replace(/"/g, "")}"`;
  if (css) document.body.style.setProperty("--code-font", css);
  else document.body.style.removeProperty("--code-font");
}

/** A script's cells, split at `# %%` lines (the VS Code / Jupytext marker); null if it has none.
 *  Text with no code (a header comment) isn't a cell. shortcut: a "# %%" line inside a
 *  triple-quoted string splits too; parse with the Python grammar if that ever matters. */
export function scriptCells(text: string): string[] | null {
  const parts = text.split(/^#\s*%%.*$/m);
  if (parts.length < 2) return null;
  return parts.map((p) => p.replace(/^\s*\n|\s+$/g, "")).filter((p) => p.split("\n").some((l) => l.trim() && !l.trim().startsWith("#")));
}

/** A cell of a saved session's console log (see sessionLog). */
export interface LogCell { n: number; code: string; output: string; hidden?: boolean;
  pictures?: { src: string; label: string; caption: string; state?: string }[] }

/** A markdown cell: its first line is `%md` (py compiler.as_script runs it as comments). */
export function isMarkdown(code: string): boolean {
  return /^[ \t]*%md[ \t]*(\n|$)/.test(code);
}
