// A finished cell's output, made easier to read: runs of repeated lines (or lines that
// differ only in their numbers) collapse to their first line, and in cells of several
// lines each output block is labelled with the line that printed it (data-at, from Python).

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

/** A line of output that can join a run, or null for what ends one (tables, charts, errors). */
type Line = { node: HTMLElement; text: string; key: string } | null;

function lines(out: HTMLElement): Line[] {
  const res: Line[] = [];
  const line = (node: HTMLElement, text: string): Line =>
    text.trim() ? { node, text, key: `${node.dataset.at ?? ""}|${text.replace(/\d+(\.\d+)?/g, "#")}` } : null;
  for (const c of [...out.children] as HTMLElement[]) {
    if (c.classList.contains("stdout")) {
      const parts = (c.textContent ?? "").replace(/\n$/, "").split("\n");
      if (parts.length === 1) {
        res.push(line(c, parts[0]));
        continue;
      }
      for (const t of parts) {          // one element per line, so a run can take some of them
        const d = el("div", "stdout", t);
        if (c.dataset.at) d.dataset.at = c.dataset.at;
        c.before(d);
        res.push(line(d, t));
      }
      c.remove();
    } else if (c.matches(".result:not(.error, .inline-chart)") && !c.querySelector("table, svg, canvas, img")) {
      res.push(line(c, c.textContent ?? ""));
    } else res.push(null);
  }
  return res;
}

/** Collapse a run: its first line, a toggle (×N when all are the same, else "… N similar lines"), the rest hidden. */
function collapse(run: NonNullable<Line>[]) {
  const same = run.every((l) => l.text === run[0].text);
  const box = el("div", "out-run");
  if (run[0].node.dataset.at) box.dataset.at = run[0].node.dataset.at;
  run[0].node.before(box);
  const more = el("div", "run-more");
  more.hidden = true;
  more.append(...run.slice(1).map((l) => l.node));
  const closed = same ? `×${run.length}` : `… ${run.length - 1} similar lines`;
  const btn = el("button", "run-toggle", closed);
  btn.title = "Show every line";
  btn.onclick = () => {
    more.hidden = !more.hidden;
    btn.textContent = more.hidden ? closed : "fewer";
    btn.title = more.hidden ? "Show every line" : "Show only the first line";
  };
  box.append(run[0].node, btn, more);
}

/** Tidy a cell's output once it has run (codeLines: how many lines its code has). */
export function tidyOutput(out: HTMLElement, codeLines: number) {
  const ls = lines(out);
  for (let i = 0; i < ls.length; ) {
    let j = i + 1;
    while (ls[i] && ls[j] && ls[j]!.key === ls[i]!.key) j++;
    const run = ls.slice(i, j) as NonNullable<Line>[];
    // the same line twice or more; lines that only differ in values from 6 on (a few are easier read in full)
    if (run.length >= 6 || (run.length >= 2 && run.every((l) => l.text === run[0].text))) collapse(run);
    i = j;
  }
  const blocks = [...out.children] as HTMLElement[];
  const ats = new Set(blocks.map((b) => b.dataset.at).filter(Boolean));
  if (codeLines < 2 || ats.size < 2) return;
  out.classList.add("labelled");
  let prev: string | undefined;
  for (const b of blocks) {
    if (b.dataset.at && b.dataset.at !== prev) b.classList.add("at-start");
    prev = b.dataset.at;
  }
}

/** Text of a collapsed run for Copy output: every line. */
export function runText(box: HTMLElement): string {
  const first = box.firstElementChild as HTMLElement;
  const rest = [...(box.querySelector(".run-more")?.children ?? [])];
  return [first, ...rest].map((n) => n.textContent ?? "").join("\n");
}

let hot: Element[] = [];
/** Pointing at labelled output highlights its line of code, and pointing at a line its output. */
export function lineHover(target: HTMLElement) {
  let found: Element[] = [];
  const cell = target.closest(".cell");
  const out = cell?.querySelector(".cell-out.labelled");
  if (cell && out) {
    const block = target.closest<HTMLElement>(".cell-out.labelled > [data-at]");
    const code = target.closest(".code-line");
    const codeLines = [...cell.querySelectorAll(".cell-code .code-line")];
    const at = block ? block.dataset.at : code ? String(codeLines.indexOf(code) + 1) : null;
    if (at) {
      const line = codeLines[Number(at) - 1];
      const outs = [...out.children].filter((c) => (c as HTMLElement).dataset.at === at);
      if (line && outs.length) found = [line, ...outs];
    }
  }
  if (found.length === hot.length && found.every((f, i) => f === hot[i])) return;
  for (const h of hot) h.classList.remove("line-hot");
  hot = found;
  for (const h of hot) h.classList.add("line-hot");
}
