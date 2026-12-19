// The guided tour (demo()): one step at a time in a panel below the graph.
// Each step explains an idea, shows its code, and runs it as an ordinary
// console cell (after a hidden tourReset(), so each step starts from the same
// graph); after it runs, a note says what to look for, *Show me* points at it,
// and some steps end with a small task of your own, checked after each command.
import type { Dock } from "./dock";

export interface TourStep {
  level: string;
  title: string;
  text: string;
  code: string;
  notice: string;
  /** what *Show me* points at (main.ts knows the names) */
  show?: string;
  /** a second button, e.g. "Undo it for me" */
  extra?: { label: string; code: string };
  /** "your turn": done when Python's check of it comes back true */
  task?: { text: string; answer: string };
}

export interface TourHost {
  /** run code as a console cell (hidden: out of sight, as node drags are); resolves with success */
  run(code: string, hidden?: boolean): Promise<boolean>;
  /** put code in the working cell to edit before running */
  edit(code: string): void;
  /** point at a part of the page; false if it isn't there (yet) */
  show(what: string): boolean;
  /** has the user done step i's task? */
  check(step: number): Promise<boolean>;
  /** the tour opened (other tips make way) */
  opened(): void;
}

const ID = "tour";
const KEY = "guess.tourStep";

/** `code`, *emphasis* and [links](url) in a step's text. */
function rich(text: string): DocumentFragment {
  const f = document.createDocumentFragment();
  for (const part of text.split(/(`[^`]+`|\*[^*]+\*|\[[^\]]+\]\([^)]+\))/)) {
    if (!part) continue;
    const link = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(part);
    if (link) {
      const a = document.createElement("a");
      a.textContent = link[1];
      a.href = new URL(link[2], document.baseURI).href;
      a.target = "_blank";
      a.rel = "noopener";
      f.append(a);
    } else if (part.startsWith("`") && part.endsWith("`")) {
      const c = document.createElement("code");
      c.textContent = part.slice(1, -1);
      f.append(c);
    } else if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      const e = document.createElement("em");
      e.textContent = part.slice(1, -1);
      f.append(e);
    } else {
      f.append(part);
    }
  }
  return f;
}

function store(at: number | null) {
  try {
    if (at === null) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, String(at));
  } catch {
    /* storage unavailable */
  }
}

function stored(): number {
  try {
    return Number(localStorage.getItem(KEY)) || 0;
  } catch {
    return 0;
  }
}

export class Tour {
  private steps: TourStep[] = [];
  private at = 0;
  private ran = new Set<number>();
  private done = new Set<number>();
  private body: HTMLElement | null = null;
  private running = false;
  private missing = false;   // *Show me* found nothing to point at

  constructor(private dock: Dock, private host: TourHost) {}

  /** at null: where the tour was left in this browser */
  start(steps: TourStep[], at: number | null) {
    this.steps = steps;
    this.at = Math.max(0, Math.min(steps.length - 1, at ?? stored()));
    store(this.at);
    if (!this.body || !this.dock.has(ID)) {
      this.body = this.dock.pane(ID, "Tour", "bottom", () => (this.body = null));
      this.body.classList.add("tour-body");
      this.body.addEventListener("keydown", (ev) => {
        if (ev.altKey || ev.ctrlKey || ev.metaKey || (ev.target as HTMLElement).closest("input, textarea")) return;
        if (ev.key === "ArrowRight" && this.at < this.steps.length - 1) this.go(this.at + 1, true);
        else if (ev.key === "ArrowLeft" && this.at > 0) this.go(this.at - 1, true);
        else return;
        ev.preventDefault();
      });
    }
    this.host.opened();
    this.render();
    this.focus(".tour-buttons .primary");
    this.focusAfterRun = true;   // the demo() cell gives the console focus back as it ends
  }
  private focusAfterRun = false;

  /** After any command: is this step's task done now? */
  async afterRun() {
    if (this.focusAfterRun) {
      this.focusAfterRun = false;
      setTimeout(() => this.focus(".tour-buttons .primary"));
    }
    const i = this.at;
    if (!this.body || !this.steps[i]?.task || !this.ran.has(i) || this.done.has(i) || this.running) return;
    if (await this.host.check(i)) {
      this.done.add(i);
      if (this.at === i) this.render();
    }
  }

  private focus(sel: string) {
    this.body?.querySelector<HTMLElement>(sel)?.focus();
  }

  private go(i: number, keyboard = false) {
    this.at = Math.max(0, Math.min(this.steps.length - 1, i));
    this.missing = false;
    store(this.at);
    this.render();
    if (keyboard) this.focus(".tour-buttons .primary");
  }

  private async runStep() {
    if (this.running) return;
    const i = this.at;
    this.running = true;
    this.missing = false;
    this.render();
    try {
      await this.host.run("tourReset()", true);   // the same starting point, whatever ran before
      if (await this.host.run(this.steps[i].code)) this.ran.add(i);
    } finally {
      this.running = false;
      if (this.at === i) {
        this.render();
        this.focus(".tour-buttons .primary");
      }
    }
  }

  private render() {
    const body = this.body;
    if (!body) return;
    const s = this.steps[this.at];
    const n = this.steps.length;
    const ran = this.ran.has(this.at);
    const button = (label: string, cls = "") => {
      const b = document.createElement("button");
      b.textContent = label;
      if (cls) b.className = cls;
      return b;
    };

    // progress: one segment per step, grouped by level; click to jump
    const bar = document.createElement("div");
    bar.className = "tour-progress";
    let level = "";
    this.steps.forEach((st, i) => {
      if (st.level !== level) {
        level = st.level;
        const l = button(level, "tour-level-jump");
        l.title = `Jump to the first ${level.toLowerCase()} step`;
        l.onclick = () => this.go(i);
        bar.append(l);
      }
      const dot = button("", "tour-dot" + (i === this.at ? " current" : "") + (this.ran.has(i) ? " done" : ""));
      dot.title = `${i + 1}. ${st.title}`;
      dot.setAttribute("aria-label", dot.title);
      if (i === this.at) dot.setAttribute("aria-current", "step");
      dot.onclick = () => this.go(i);
      bar.append(dot);
    });

    const head = document.createElement("div");
    head.className = "tour-head";
    const chip = document.createElement("span");
    chip.className = `tour-chip ${s.level.toLowerCase()}`;
    chip.textContent = s.level;
    const title = document.createElement("strong");
    title.textContent = `${this.at + 1}. ${s.title}`;
    head.append(chip, title);

    const text = document.createElement("p");
    text.className = "tour-text";
    text.append(rich(s.text));

    // the note's place is kept before the step runs, so nothing moves when it fills in
    const note = document.createElement("div");
    note.className = "tour-notice" + (ran ? "" : " pending");
    note.setAttribute("aria-live", "polite");
    if (ran) {
      const p = document.createElement("p");
      p.append(rich(s.notice));
      note.append(p);
      if (s.show) {
        const show = button("Show me", "tour-show");
        show.title = "Point at what the note is about";
        show.onclick = () => {
          this.missing = !this.host.show(s.show!);
          this.render();
        };
        note.append(show);
        if (this.missing) note.append(" Nothing to point at now: run the step again.");
      }
    } else {
      note.textContent = "Run the step; what to look for appears here.";
    }

    const left = document.createElement("div");
    left.className = "tour-left";
    left.append(head, text, note);
    if (s.task) {
      const task = document.createElement("div");
      const done = this.done.has(this.at);
      task.className = "tour-task" + (done ? " done" : "");
      const label = document.createElement("strong");
      label.textContent = done ? "✓ Done: " : "Your turn: ";
      task.append(label, rich(s.task.text));
      if (!done) {
        const answer = button("Show answer", "tour-answer");
        answer.title = "Put an answer in the console, to run or change";
        answer.onclick = () => this.host.edit(s.task!.answer);
        task.append(" ", answer);
        if (!ran) task.append(" (after running the step)");
      }
      left.append(task);
    }

    const code = document.createElement("pre");
    code.className = "tour-code";
    code.textContent = s.code;

    const buttons = document.createElement("div");
    buttons.className = "tour-buttons";
    const back = button("◂ Back");
    back.title = "Previous step (←)";
    back.disabled = this.at === 0;
    back.onclick = () => this.go(this.at - 1);
    // one main button: Run it, then (once the step has run) Next; running again would only repeat it
    const last = this.at === n - 1;
    const advance = () => {
      if (last) {
        store(null);
        this.dock.close(ID);
      } else this.go(this.at + 1);
    };
    const primary = ran
      ? button(last ? "Finish" : "Next ▸", "primary tour-next")
      : button(this.running ? "Running…" : "Run it", "primary tour-run");
    primary.title = ran ? (last ? "Close the tour (demo() starts it again)" : "Next step (→)") : "Run this step's code as a console cell";
    primary.disabled = this.running;
    primary.onclick = ran ? advance : () => void this.runStep();
    const edit = button(ran ? "Edit" : "Edit first");
    edit.title = ran ? "Put the code in the console to change it and run it yourself" : "Put the code in the console to change it before running";
    edit.onclick = () => this.host.edit(s.code);
    buttons.append(back, primary, edit);
    if (s.extra && ran) {
      const extra = button(s.extra.label);
      extra.onclick = () => void this.host.run(s.extra!.code);
      buttons.append(extra);
    }
    if (!ran && !last) {
      const skip = button("Skip ▸", "tour-skip");
      skip.title = "Next step without running this one (→)";
      skip.disabled = this.running;
      skip.onclick = advance;
      buttons.append(skip);
    }
    const count = document.createElement("span");
    count.className = "tour-count";
    count.textContent = `${this.at + 1} / ${n}`;
    buttons.append(count);

    const right = document.createElement("div");
    right.className = "tour-right";
    right.append(code, buttons);
    const main = document.createElement("div");
    main.className = "tour-main";
    main.append(left, right);
    // a redraw keeps keyboard focus on the same button
    const had = body.contains(document.activeElement) ? (document.activeElement as HTMLElement).className : null;
    body.replaceChildren(bar, main);
    if (had) body.querySelector<HTMLElement>(`[class="${had}"]`)?.focus();
  }
}
