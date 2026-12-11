// Edit → Settings: groups of sections in a tree on the left, their settings on the
// right, and a search box that filters both. Further sections go in SECTIONS.
import { DASHES, setTetherStyle, setTethersOn, tetherStyle, tethersOn, type TetherStyle } from "./tethers";
import { chat, getSettings, keyStatus, listModels, LLMError, PROVIDERS, provider, setSettings, type LLMSettings } from "./llm";

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

/** A setting: its name, an optional one-line description, then the control. */
function row(label: string, input: HTMLElement, hint?: string): HTMLElement {
  const l = el("label", "settings-row settings-item");
  const text = el("span", "settings-text");
  text.append(el("span", "settings-name", label));
  if (hint) text.append(el("span", "settings-desc", hint));
  l.append(text, input);
  return l;
}

/** A checkbox setting. */
function check(on: boolean, label: string, hint?: string) {
  const box = el("input") as HTMLInputElement;
  box.type = "checkbox";
  box.checked = on;
  const l = el("label", "settings-check settings-item");
  const text = el("span", "settings-text");
  text.append(el("span", "settings-name", label));
  if (hint) text.append(el("span", "settings-desc", hint));
  l.append(box, text);
  return [l, box] as const;
}

/** A checkbox that stands for a menu's checkbox item: shows its state, and clicking
 *  the item on Save applies the change (so the menu's own code keeps the setting). */
function menuCheck(id: string, label: string, hint?: string) {
  const item = document.getElementById(id);
  const [l, box] = check(item?.getAttribute("aria-pressed") === "true", label, hint);
  const save = () => {
    if (item && box.checked !== (item.getAttribute("aria-pressed") === "true")) item.click();
  };
  return [l, save] as const;
}

interface Section {
  /** the group in the tree on the left */
  group: string;
  title: string;
  build(): { root: HTMLElement; save(): void };
}

const modelSection: Section = {
  group: "Assistant",
  title: "Language model",
  build() {
    const s = getSettings();
    const root = el("section", "settings-section");
    root.append(el("p", "", "Used to help write Gython. Choose a provider, or a model running on this computer."));
    const prov = el("select") as HTMLSelectElement;
    for (const p of PROVIDERS) {
      const o = el("option", "", p.label) as HTMLOptionElement;
      o.value = p.id;
      prov.append(o);
    }
    prov.value = s.provider;
    const url = el("input") as HTMLInputElement;
    url.value = s.baseURL;
    url.placeholder = "http://localhost:8080/v1";
    const model = el("input") as HTMLInputElement;
    model.value = s.model;
    model.placeholder = "model name";
    const list = el("datalist");
    list.id = "settings-models";
    model.setAttribute("list", list.id);
    const load = el("button", "", "List");
    load.type = "button";
    load.title = "Ask the provider which models it has";
    const modelBox = el("span", "settings-inline");
    modelBox.append(model, load, list);
    const key = el("input") as HTMLInputElement;
    key.type = "password";
    key.autocomplete = "off";
    key.value = s.apiKey;
    key.placeholder = "API key";
    const [rememberLabel, remember] = check(s.remember, "Remember the key in this browser");
    const status = el("p", "settings-status");
    const test = el("button", "", "Test");
    test.type = "button";
    test.title = "Send a tiny request with these settings";
    const result = el("span", "settings-result");
    const testRow = el("div", "settings-inline");
    testRow.append(test, result);

    const draft = (): LLMSettings => ({ provider: prov.value, baseURL: url.value.trim(), model: model.value.trim(),
                                         apiKey: key.value.trim(), remember: remember.checked });
    const refresh = async () => {
      const p = provider(prov.value);
      key.placeholder = p.needsKey ? "API key" : "API key (if the server needs one)";
      status.textContent = await keyStatus(draft());
    };
    prov.addEventListener("change", () => {
      const p = provider(prov.value);
      url.value = p.baseURL;
      model.value = p.model;
      key.value = "";
      list.replaceChildren();
      result.textContent = "";
      void refresh();
    });
    for (const x of [url, key]) x.addEventListener("input", () => void refresh());
    load.addEventListener("click", async () => {
      load.disabled = true;
      const names = await listModels(draft());
      load.disabled = false;
      list.replaceChildren(...names.map((n) => Object.assign(el("option") as HTMLOptionElement, { value: n })));
      result.textContent = names.length ? `${names.length} models: pick one in the model box` : "the provider didn't list any models";
    });
    test.addEventListener("click", async () => {
      test.disabled = true;
      result.textContent = "asking…";
      try {
        const reply = await chat({ messages: [{ role: "user", content: "Reply with just the word OK." }], maxTokens: 50 }, draft());
        result.textContent = `✓ ${reply.trim().slice(0, 60)}`;
      } catch (e) {
        result.textContent = `✗ ${e instanceof LLMError ? e.message : String(e)}`;
      } finally {
        test.disabled = false;
      }
    });
    root.append(row("Provider", prov), row("Address", url, "The provider's API address."), row("Model", modelBox),
                row("Key", key), rememberLabel, status, testRow);
    void refresh();
    return { root, save: () => setSettings(draft()) };
  },
};

const themeSection: Section = {
  group: "Appearance",
  title: "Theme",
  build() {
    const root = el("section", "settings-section");
    const pick = el("select") as HTMLSelectElement;
    const items = [...document.querySelectorAll<HTMLElement>("[data-theme-choice]")];
    for (const b of items) pick.append(Object.assign(el("option", "", b.textContent ?? "") as HTMLOptionElement, { value: b.dataset.themeChoice! }));
    pick.value = items.find((b) => b.getAttribute("aria-pressed") === "true")?.dataset.themeChoice ?? "dark";
    root.append(row("Colour theme", pick, "Light, dark, or Automatic to follow the system (also View → Theme)."));
    return { root, save: () => items.find((b) => b.dataset.themeChoice === pick.value && b.getAttribute("aria-pressed") !== "true")?.click() };
  },
};

const tetherSection: Section = {
  group: "Appearance",
  title: "Hover lines",
  build() {
    const st = tetherStyle();
    const root = el("section", "settings-section");
    const [onRow, on] = check(tethersOn(), "Show hover lines",
      "Join the names in the console output to their nodes and edges in the graph while you point at either (also View → Hover lines).");
    const [bundleRow, bundle] = check(st.bundle, "Bundle lines", "Lines that share an end run together and fan out near the other ends.");
    const dash = el("select") as HTMLSelectElement;
    for (const d of Object.keys(DASHES)) dash.append(Object.assign(el("option", "", d) as HTMLOptionElement, { value: d }));
    dash.value = st.dash;
    const width = Object.assign(el("input") as HTMLInputElement, { type: "number", min: "0.5", max: "8", step: "any", value: String(st.width) });
    const color = Object.assign(el("input") as HTMLInputElement, { type: "color", value: st.color });
    for (const x of [dash, width, color]) x.classList.add("settings-tether");
    root.append(onRow, bundleRow, row("Line", dash, "Dashed, dotted, solid or dash-dot."), row("Width", width, "In pixels, 0.5 to 8."), row("Colour", color));
    return {
      root,
      save: () => {
        setTetherStyle({ bundle: bundle.checked, dash: dash.value as TetherStyle["dash"], width: Number(width.value), color: color.value });
        setTethersOn(on.checked);
      },
    };
  },
};

const consoleSection: Section = {
  group: "Console",
  title: "Code cell",
  build() {
    const root = el("section", "settings-section");
    const rows = [
      menuCheck("vim-keys", "Vim keys", "Vim key bindings in the code cell."),
      menuCheck("live-values", "Editable values in the last command",
        "Click a number, colour, choice or operator in the last command to change it with a slider, picker or list; the command re-runs in place."),
      menuCheck("show-moves", "Show hidden commands", "Show the cells for node moves and cluster lassos (they are recorded either way)."),
    ];
    root.append(...rows.map(([l]) => l));
    return { root, save: () => rows.forEach(([, save]) => save()) };
  },
};

const SECTIONS: Section[] = [themeSection, tetherSection, consoleSection, modelSection];

/** Open the settings dialog; resolves when it closes (true if saved). */
export function openSettings(): Promise<boolean> {
  return new Promise((resolve) => {
    const dlg = el("dialog", "ask-dialog settings-dialog");
    dlg.setAttribute("aria-label", "Settings");
    const form = el("form");
    form.method = "dialog";
    const head = el("div", "settings-head");
    const search = Object.assign(el("input", "settings-search") as HTMLInputElement, { type: "search", placeholder: "Search settings" });
    search.setAttribute("aria-label", "Search settings");
    head.append(el("h3", "", "Settings"), search);
    const nav = el("nav", "settings-nav");
    nav.setAttribute("aria-label", "Setting groups");
    const main = el("div", "settings-main");
    const body = el("div", "settings-body");
    body.append(nav, main);

    // the tree: each group, its sections under it; clicking scrolls to the section
    const groups = new Map<string, HTMLElement>();
    const links: { a: HTMLButtonElement; box: HTMLElement }[] = [];
    const built = SECTIONS.map((sec, k) => {
      const b = sec.build();
      const box = el("div", "settings-block");
      box.id = `settings-${k}`;
      box.dataset.group = sec.group;
      box.append(el("h4", "settings-title", `${sec.group} › ${sec.title}`), b.root);
      main.append(box);
      let g = groups.get(sec.group);
      if (!g) {
        const det = el("details", "settings-group") as HTMLDetailsElement;
        det.open = true;
        det.append(el("summary", "", sec.group));
        nav.append(det);
        groups.set(sec.group, (g = det));
      }
      const a = el("button", "settings-link", sec.title) as HTMLButtonElement;
      a.type = "button";
      a.addEventListener("click", () => box.scrollIntoView({ block: "start", behavior: "smooth" }));
      g.append(a);
      links.push({ a, box });
      return b;
    });
    // the section in view is the current one in the tree
    const spy = () => {
      const top = main.getBoundingClientRect().top;
      let cur = links.find((l) => !l.box.hidden) ?? null;
      for (const l of links) if (!l.box.hidden && l.box.getBoundingClientRect().top - top < 40) cur = l;
      for (const l of links) l.a.classList.toggle("current", l === cur);
    };
    main.addEventListener("scroll", spy);

    // search: keep the settings whose name or description matches (a section's title keeps all of it)
    const none = el("p", "settings-none", "No settings match.");
    none.hidden = true;
    main.append(none);
    search.addEventListener("input", () => {
      const q = search.value.trim().toLowerCase();
      let any = false;
      for (const { a, box } of links) {
        const whole = !q || (box.querySelector(".settings-title")!.textContent ?? "").toLowerCase().includes(q);
        let n = 0;
        for (const it of box.querySelectorAll<HTMLElement>(".settings-item")) {
          it.hidden = !whole && !(it.textContent ?? "").toLowerCase().includes(q);
          if (!it.hidden) n++;
        }
        for (const x of box.querySelectorAll<HTMLElement>(".settings-section > :not(.settings-item)")) x.hidden = !whole && !n;
        box.hidden = a.hidden = !whole && !n;
        any ||= !box.hidden;
      }
      for (const g of groups.values()) g.hidden = ![...g.querySelectorAll<HTMLElement>(".settings-link")].some((a) => !a.hidden);
      none.hidden = any;
      spy();
    });

    const actions = el("div", "ask-actions");
    const cancel = el("button", "", "Cancel");
    cancel.type = "button";
    const ok = el("button", "primary", "Save");
    ok.type = "submit";
    actions.append(cancel, ok);
    form.append(head, body, actions);
    dlg.append(form);
    document.body.append(dlg);
    let saved = false;
    form.addEventListener("submit", () => {
      for (const b of built) b.save();
      saved = true;
    });
    cancel.addEventListener("click", () => dlg.close());
    dlg.addEventListener("close", () => {
      dlg.remove();
      resolve(saved);
    });
    dlg.showModal();
    spy();
    search.focus();
  });
}
