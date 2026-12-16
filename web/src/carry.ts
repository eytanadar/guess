// Cmd/Ctrl-drag: carry a node, an edge, a shape, a selection, a linked item in the console's
// output, a chart mark or a legend row to the console's input, and drop it there as code.
// Each source already inserts its code on Alt-click, so a drop puts the caret where the
// pointer is and replays that Alt-click; the canvas hands over its items directly.

export interface CarryHost {
  /** Insert text at the caret (a cell's code, dragged). */
  insertText(text: string): void;
  /** The console's input box (the drop target). */
  input: HTMLElement;
  /** Put the caret at a screen point in the input; false if the point isn't on it. */
  caretAt(x: number, y: number): boolean;
  /** The canvas element, and what a Cmd-drag from a point on it carries (null: nothing). */
  canvas: HTMLElement;
  canvasCarry(ev: PointerEvent): { label: string; insert: () => void } | null;
  /** Stop the canvas's own drag (a node move) once the carry starts. */
  cancelCanvasDrag(): void;
}

/** Elements outside the canvas whose Alt-click inserts code. */
const SOURCES = ".console-out [data-k], .console-out .cell-code, .dock, #legends .live";
const THRESHOLD = 5;

export function installCarry(host: CarryHost) {
  document.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0 || !(ev.metaKey || ev.ctrlKey) || ev.shiftKey || ev.altKey || ev.pointerType !== "mouse") return;
    const target = ev.target as Element;
    let label: string, drop: () => void, startCanvas = false;
    const src = target.closest(SOURCES);
    if (src && !src.closest(".cell.stale, .gone")) {
      // swallow the press so a chart doesn't brush and text doesn't select; a click still follows
      ev.stopPropagation();
      ev.preventDefault();
      const at = { clientX: ev.clientX, clientY: ev.clientY };
      const code = src.closest<HTMLElement>(".cell-code");
      if (code && !target.closest("[data-k]")) {
        // a cell's code: the part selected in it, else all of it
        const s = window.getSelection();
        const text = s && !s.isCollapsed && code.contains(s.anchorNode) ? s.toString() : code.dataset.code ?? code.innerText;
        label = text.split("\n")[0] + (text.includes("\n") ? " …" : "");
        drop = () => host.insertText(text);
      } else {
        label = (target.closest("[data-k], .live") as HTMLElement | null)?.innerText.trim().split("\n")[0]
          || (target as HTMLElement).getAttribute?.("aria-label") || "chart item";
        drop = () => target.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, altKey: true, ...at }));
      }
    } else if (host.canvas.contains(target)) {
      const c = host.canvasCarry(ev);
      if (!c) return;
      ({ label, insert: drop } = { label: c.label, insert: c.insert });
      startCanvas = true;
    } else return;
    const x0 = ev.clientX, y0 = ev.clientY;
    let chip: HTMLElement | null = null;
    // the input box, its hint lines, and a line's height above it all count: a near miss still drops
    const over = (x: number, y: number) => {
      const r = host.input.getBoundingClientRect();
      return x >= r.left && x <= r.right && y >= r.top - 24 && y <= r.bottom;
    };
    const move = (e: PointerEvent) => {
      if (!chip) {
        if (Math.hypot(e.clientX - x0, e.clientY - y0) < THRESHOLD) return;
        if (startCanvas) host.cancelCanvasDrag();
        chip = document.createElement("div");
        chip.className = "carry-chip";
        chip.textContent = label.length > 40 ? label.slice(0, 39) + "…" : label;
        document.body.append(chip);
        document.body.classList.add("carrying");
      }
      chip.style.left = `${e.clientX + 12}px`;
      chip.style.top = `${e.clientY + 10}px`;
      host.input.classList.toggle("drop-target", over(e.clientX, e.clientY));
    };
    const stop = () => {
      window.removeEventListener("pointermove", move, true);
      window.removeEventListener("pointerup", up, true);
      window.removeEventListener("keydown", esc, true);
      chip?.remove();
      document.body.classList.remove("carrying");
      host.input.classList.remove("drop-target");
    };
    const up = (e: PointerEvent) => {
      const carried = chip !== null;
      stop();
      if (!carried) return;
      if (over(e.clientX, e.clientY) && host.caretAt(e.clientX, e.clientY)) drop();
      // the release isn't a click on what's under it
      const eat = (c: Event) => { c.stopPropagation(); c.preventDefault(); };
      window.addEventListener("click", eat, { capture: true, once: true });
      setTimeout(() => window.removeEventListener("click", eat, true), 0);
    };
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape" && chip) { e.stopPropagation(); stop(); }
    };
    window.addEventListener("pointermove", move, true);
    window.addEventListener("pointerup", up, true);
    window.addEventListener("keydown", esc, true);
  }, true);
}
