// A modal dialog asking for one value (instead of the browser's prompt()).
import { codeBlock } from "./help";

/** When the dialog closes: remove it, give focus back to where it was, then call done. */
function onClose(dlg: HTMLDialogElement, done: () => void) {
  const back = document.activeElement as HTMLElement | null;
  dlg.addEventListener("close", () => {
    dlg.remove();
    if (back?.isConnected && back !== document.body) back.focus({ preventScroll: true });
    else (document.activeElement as HTMLElement | null)?.blur();
    done();
  });
}

export interface AskOptions {
  title: string;
  label?: string;
  value?: string;
  /** extra explanation under the title */
  note?: string;
  placeholder?: string;
  ok?: string;
  type?: "text" | "number" | "url";
  /** OK with nothing typed gives "" (otherwise OK needs a value) */
  allowEmpty?: boolean;
}

/** Resolves to the entered text, or null if cancelled. */
export function ask(opts: AskOptions): Promise<string | null> {
  return new Promise((resolve) => {
    const dlg = document.createElement("dialog");
    dlg.className = "ask-dialog";
    const form = document.createElement("form");
    form.method = "dialog";
    const h = document.createElement("h3");
    h.textContent = opts.title;
    form.append(h);
    if (opts.note) {
      const p = document.createElement("p");
      p.textContent = opts.note;
      form.append(p);
    }
    const label = document.createElement("label");
    label.className = "ask-label";
    if (opts.label) label.append(opts.label);
    const input = document.createElement("input");
    input.type = opts.type ?? "text";
    if (opts.type === "number") input.step = "any";
    input.value = opts.value ?? "";
    input.placeholder = opts.placeholder ?? "";
    input.required = !opts.allowEmpty;
    label.append(input);
    const actions = document.createElement("div");
    actions.className = "ask-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    const ok = document.createElement("button");
    ok.type = "submit";
    ok.className = "primary";
    ok.textContent = opts.ok ?? "OK";
    actions.append(cancel, ok);
    form.append(label, actions);
    dlg.append(form);
    document.body.append(dlg);
    let result: string | null = null;
    form.addEventListener("submit", () => {
      result = opts.allowEmpty ? input.value.trim() : input.value.trim() || null;
    });
    cancel.addEventListener("click", () => dlg.close());
    onClose(dlg, () => resolve(result));
    dlg.showModal();
    input.focus();
    input.select();
  });
}

/** A modal question answered with one of several buttons (the last is the
 *  default). Resolves to the chosen button's value, or null if cancelled. */
export function choose(opts: { title: string; note?: string; choices: { label: string; value: string }[] }): Promise<string | null> {
  return new Promise((resolve) => {
    const dlg = document.createElement("dialog");
    dlg.className = "ask-dialog";
    const form = document.createElement("form");
    form.method = "dialog";
    const h = document.createElement("h3");
    h.textContent = opts.title;
    form.append(h);
    if (opts.note) {
      const p = document.createElement("p");
      p.textContent = opts.note;
      form.append(p);
    }
    const actions = document.createElement("div");
    actions.className = "ask-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    actions.append(cancel);
    let result: string | null = null;
    const buttons = opts.choices.map((c, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = c.label;
      b.dataset.value = c.value;
      if (i === opts.choices.length - 1) b.className = "primary";
      b.onclick = () => {
        result = c.value;
        dlg.close();
      };
      return b;
    });
    actions.append(...buttons);
    form.append(actions);
    dlg.append(form);
    document.body.append(dlg);
    cancel.addEventListener("click", () => dlg.close());
    onClose(dlg, () => resolve(result));
    dlg.showModal();
    buttons[buttons.length - 1]?.focus();
  });
}

/** A modal list of checkboxes in groups (the fields shown on hover). Resolves to
 *  the checked names by group key, or null if cancelled. */
export function pickFields(opts: {
  title: string; note?: string;
  groups: { key: string; label: string; fields: string[]; checked: string[] }[];
  /** the confirm button's text (default Apply) and what "Select none" says it does */
  ok?: string; noneTitle?: string;
}): Promise<Record<string, string[]> | null> {
  return new Promise((resolve) => {
    const dlg = document.createElement("dialog");
    dlg.className = "ask-dialog pick-fields";
    const form = document.createElement("form");
    form.method = "dialog";
    const h = document.createElement("h3");
    h.textContent = opts.title;
    form.append(h);
    if (opts.note) {
      const p = document.createElement("p");
      p.textContent = opts.note;
      form.append(p);
    }
    const cols = document.createElement("div");
    cols.className = "pick-cols";
    const boxes: { key: string; name: string; box: HTMLInputElement }[] = [];
    for (const g of opts.groups) {
      const col = document.createElement("fieldset");
      const lg = document.createElement("legend");
      lg.textContent = g.label;
      col.append(lg);
      // the chosen ones first, in their order, then the rest
      const order = [...g.checked.filter((f) => g.fields.includes(f)), ...g.fields.filter((f) => !g.checked.includes(f))];
      for (const name of order) {
        const l = document.createElement("label");
        const box = document.createElement("input");
        box.type = "checkbox";
        box.checked = g.checked.includes(name);
        box.dataset.field = name;
        l.append(box, name);
        col.append(l);
        boxes.push({ key: g.key, name, box });
      }
      if (!order.length) col.append("(none)");
      cols.append(col);
    }
    form.append(cols);
    const actions = document.createElement("div");
    actions.className = "ask-actions";
    const all = document.createElement("button");
    all.type = "button";
    all.textContent = "Select all";
    all.onclick = () => boxes.forEach((b) => (b.box.checked = true));
    const none = document.createElement("button");
    none.type = "button";
    none.textContent = "Select none";
    none.title = opts.noneTitle ?? "Clear every box: the tooltip shows just the label at first";
    none.onclick = () => boxes.forEach((b) => (b.box.checked = false));
    const spacer = document.createElement("span");
    spacer.style.flex = "1";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    const ok = document.createElement("button");
    ok.type = "submit";
    ok.className = "primary";
    ok.textContent = opts.ok ?? "Apply";
    actions.append(all, none, spacer, cancel, ok);
    form.append(actions);
    dlg.append(form);
    document.body.append(dlg);
    let result: Record<string, string[]> | null = null;
    form.addEventListener("submit", () => {
      result = Object.fromEntries(opts.groups.map((g) => [g.key, [] as string[]]));
      for (const b of boxes) if (b.box.checked) result[b.key].push(b.name);
    });
    cancel.addEventListener("click", () => dlg.close());
    onClose(dlg, () => resolve(result));
    dlg.showModal();
    ok.focus();
  });
}

/** Code to read (showSource): highlighted like the console, with a Copy button. */
export function showCode(opts: { title: string; parts: { where: string; code: string }[]; note?: string }) {
  const dlg = document.createElement("dialog");
  dlg.className = "ask-dialog code-dialog";
  const h = document.createElement("h3");
  h.textContent = opts.title;
  const body = document.createElement("div");
  body.className = "code-dialog-body";
  for (const p of opts.parts) {
    const where = document.createElement("div");
    where.className = "code-dialog-where";
    where.textContent = p.where;
    body.append(where);
    if (p.code) body.append(codeBlock(p.code));
  }
  dlg.append(h, body);
  if (opts.note) {
    const n = document.createElement("p");
    n.textContent = opts.note;
    dlg.append(n);
  }
  const actions = document.createElement("div");
  actions.className = "ask-actions";
  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy";
  copy.title = "Copy the code, to paste into the console and change";
  copy.onclick = async () => {
    const text = opts.parts.filter((p) => p.code).map((p) => `# ${p.where}\n${p.code}`).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = "Copy failed";
    }
    setTimeout(() => { copy.textContent = "Copy"; }, 1500);
  };
  const close = document.createElement("button");
  close.type = "button";
  close.className = "primary";
  close.textContent = "Close";
  close.onclick = () => dlg.close();
  actions.append(copy, close);
  dlg.append(actions);
  document.body.append(dlg);
  onClose(dlg, () => {});
  dlg.showModal();
  close.focus();
}

/** Pictures side by side with a caption each; clicking one calls pick(i) and closes. */
export function showGallery(opts: { title: string; items: { img: string; label: string; caption: string }[]; pick: (i: number) => void }) {
  const dlg = document.createElement("dialog");
  dlg.className = "ask-dialog gallery-dialog";
  const h = document.createElement("h3");
  h.textContent = opts.title;
  const body = document.createElement("div");
  body.className = "gallery-grid";
  opts.items.forEach((it, i) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "gallery-card";
    card.title = `Go back to ${it.label}`;
    const img = document.createElement("img");
    img.src = it.img;
    img.alt = it.label;
    const name = document.createElement("div");
    name.className = "gallery-label";
    name.textContent = it.label;
    card.append(img, name);
    if (it.caption) {
      const cap = document.createElement("div");
      cap.className = "gallery-caption";
      cap.textContent = it.caption;
      card.append(cap);
    }
    card.onclick = () => { dlg.close(); opts.pick(i); };
    body.append(card);
  });
  const actions = document.createElement("div");
  actions.className = "ask-actions";
  const close = document.createElement("button");
  close.type = "button";
  close.className = "primary";
  close.textContent = "Close";
  close.onclick = () => dlg.close();
  actions.append(close);
  dlg.append(h, body, actions);
  document.body.append(dlg);
  onClose(dlg, () => {});
  dlg.showModal();
  close.focus();
}
