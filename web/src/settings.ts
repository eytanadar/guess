// Edit → Settings: groups of sections in a tree on the left, their settings on the
// right, and a search box that filters both. Further sections go in SECTIONS.
import { googleFontFamily } from "./console";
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

type Theme = "auto" | "light" | "dark";

/** What the app gives the settings to work on (main.ts sets it). */
export interface SettingsHost {
  theme(): Theme;
  setTheme(t: Theme): void;
  /** the display background (#rrggbb), or null for the theme's */
  background(): string | null;
  setBackground(c: string | null): void;
  labelFont(): { family: string | null; weight: string };
  /** labelFont(family, weight): null family goes back to the default */
  setLabelFont(family: string | null, weight: string): void;
  console: { vim: boolean; setVim(on: boolean): void; liveValues: boolean; setLiveValues(on: boolean): void;
             hiddenArgs: boolean; setHiddenArgs(on: boolean): void;
             showMoves: boolean; setShowMoves(on: boolean): void;
             ligatures: boolean; setLigatures(on: boolean): void;
             typingHelp: boolean; setTypingHelp(on: boolean): void;
             lineTimes: boolean; setLineTimes(on: boolean): void;
             codeFont: string; setCodeFont(font: string): void;
             codeSize: number; setCodeSize(px: number): void };
  /** R's colors() names loaded at start-up (colorNames("r")) */
  rColorNames(): boolean;
  setRColorNames(on: boolean): void;
  /** the Path and Heat tools' color (#rrggbb) */
  pathColor(): string;
  setPathColor(c: string): void;
  /** forget everything saved in this browser and reload (asks first) */
  startFresh(): void;
}
let host: SettingsHost | null = null;
export function setSettingsHost(h: SettingsHost) {
  host = h;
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
    for (const [v, t] of [["auto", "Automatic (follow the system)"], ["light", "Light"], ["dark", "Dark"]]) {
      pick.append(Object.assign(el("option", "", t) as HTMLOptionElement, { value: v }));
    }
    pick.value = host?.theme() ?? "dark";
    const bg0 = host?.background() ?? null;
    const [ownRow, own] = check(bg0 !== null, "Own background color",
      "Draw the graph on this color instead of the theme's (setDisplayBackground). Only the graph changes: its labels and default colors suit the background; the panels keep the theme.");
    const colour = Object.assign(el("input") as HTMLInputElement, { type: "color", value: bg0 ?? "#1b1b1f" });
    const colourRow = row("Background", colour);
    const sync = () => {
      colour.disabled = !own.checked;
    };
    own.addEventListener("change", sync);
    colour.addEventListener("input", sync);
    sync();
    root.append(row("Color theme", pick, "Light, dark, or Automatic to follow the system."), ownRow, colourRow);
    return {
      root,
      save: () => {
        host?.setTheme(pick.value as Theme);
        const bg = own.checked ? colour.value : null;
        if (bg !== bg0) host?.setBackground(bg);
      },
    };
  },
};

/** Every font family installed here, via the Local Font Access API (Chrome and
 *  Edge; it asks the user's permission once). null where the browser lacks it. */
async function installedFonts(): Promise<string[] | null> {
  const q = (window as unknown as { queryLocalFonts?: () => Promise<{ family: string }[]> }).queryLocalFonts;
  if (!q) return null;
  const fonts = await q();
  return [...new Set(fonts.map((f) => f.family))].sort((a, b) => a.localeCompare(b));
}

const labelSection: Section = {
  group: "Appearance",
  title: "Labels",
  build() {
    const cur = host?.labelFont() ?? { family: null, weight: "normal" };
    const root = el("section", "settings-section");
    const family = Object.assign(el("input") as HTMLInputElement, { value: cur.family ?? "", placeholder: "Helvetica (the default)" });
    const list = el("datalist");
    list.id = "settings-fonts";
    family.setAttribute("list", list.id);
    const find = el("button", "", "List installed fonts") as HTMLButtonElement;
    find.type = "button";
    const canList = "queryLocalFonts" in window;
    find.disabled = !canList;
    find.title = canList ? "Ask the browser for every font on this computer (it asks your permission once)"
                         : "This browser can't list installed fonts (Chrome and Edge can); type a font's name, or run listFonts()";
    const found = el("span", "settings-result");
    const box = el("span", "settings-inline");
    box.append(family, find, list);
    const weight = el("select") as HTMLSelectElement;
    for (const w of ["normal", "bold", "100", "200", "300", "400", "500", "600", "700", "800", "900"]) {
      weight.append(Object.assign(el("option", "", w) as HTMLOptionElement, { value: w }));
    }
    weight.value = cur.weight;
    const preview = el("div", "settings-font-preview", "v128 Valjean · Les Misérables · 0123456789");
    const show = () => {
      preview.style.fontFamily = family.value.trim() ? `"${family.value.trim().split(",")[0].replace(/["']/g, "")}", ${family.value.includes(",") ? family.value.split(",").slice(1).join(",") : "sans-serif"}` : "Helvetica, Arial, sans-serif";
      preview.style.fontWeight = weight.value;
    };
    family.addEventListener("input", show);
    weight.addEventListener("change", show);
    show();
    find.addEventListener("click", async () => {
      find.disabled = true;
      try {
        const names = await installedFonts();
        list.replaceChildren(...(names ?? []).map((n) => Object.assign(el("option") as HTMLOptionElement, { value: n })));
        found.textContent = names ? `${names.length} fonts: type in the font box to pick one` : "";
        family.focus();
      } catch (e) {
        found.textContent = `The browser didn't allow it (${e instanceof Error ? e.name : String(e)}); type a font's name instead.`;
      } finally {
        find.disabled = !canList;
      }
    });
    const fontRow = row("Font", box, "Any font installed on this computer; fallbacks after commas (\"Avenir, Helvetica, sans-serif\"). Empty: the default. (labelFont)");
    fontRow.append(found);
    root.append(fontRow, row("Weight", weight), preview);
    return {
      root,
      save: () => {
        const f = family.value.trim() || null;
        if (f !== cur.family || weight.value !== cur.weight) host?.setLabelFont(f, weight.value);
      },
    };
  },
};

const tetherSection: Section = {
  group: "Appearance",
  title: "Hover lines",
  build() {
    const st = tetherStyle();
    const root = el("section", "settings-section");
    const [onRow, on] = check(tethersOn(), "Show hover lines",
      "Join the names in the console output to their nodes and edges in the graph while you point at either (also View → Hover lines; or hold Shift while pointing).");
    const [bundleRow, bundle] = check(st.bundle, "Bundle lines", "Lines that share an end run together and fan out near the other ends.");
    const dash = el("select") as HTMLSelectElement;
    for (const d of Object.keys(DASHES)) dash.append(Object.assign(el("option", "", d) as HTMLOptionElement, { value: d }));
    dash.value = st.dash;
    const width = Object.assign(el("input") as HTMLInputElement, { type: "number", min: "0.5", max: "8", step: "any", value: String(st.width) });
    const color = Object.assign(el("input") as HTMLInputElement, { type: "color", value: st.color });
    for (const x of [dash, width, color]) x.classList.add("settings-tether");
    root.append(onRow, bundleRow, row("Line", dash, "Dashed, dotted, solid or dash-dot."), row("Width", width, "In pixels, 0.5 to 8."), row("Color", color));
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
    const c = host?.console;
    const [vimRow, vim] = check(!!c?.vim, "Vim keys", "Vim key bindings in the code cell.");
    const [liveRow, live] = check(c?.liveValues ?? true, "Editable values in the last command",
      "Click a number, color, choice or operator in the last command to change it with a slider, picker or list; the command re-runs in place.");
    const [argsRow, args] = check(c?.hiddenArgs ?? true, "Arguments left at their defaults (…)",
      "A … inside each command's parentheses in the last command lists the arguments it didn't set, with their defaults; pick one to add it and change it like any other value.");
    const [movesRow, moves] = check(!!c?.showMoves, "Show hidden commands",
      "Show the cells for node moves and cluster lassos (they are recorded either way).");
    const [helpRow, help] = check(!!c?.typingHelp, "Command help while typing",
      "Shows a command's arguments and a list of completions as you type. Off, Tab still completes and pointing at a name still explains it; quieter for presenting or recording.");
    const [timesRow, times] = check(!!c?.lineTimes, "Time beside each finished line",
      "In a cell of several lines, each line's run time appears beside it as the cell runs, so a slow cell shows where its time went.");
    const [ligRow, lig] = check(!!c?.ligatures, "Code ligatures",
      "Draw -> <- <-> >= <= != == as single symbols, in fonts that have them (JetBrains Mono, Fira Code, Cascadia Code). You still type the plain characters.");
    const [rRow, rNames] = check(!!host?.rColorNames(), "R color names",
      "Load R's 657 colors() names (grey66, firebrick3, steelblue4 …) now and each time GUESS starts, as colorNames(\"r\") does. Names in both (gray, orange, purple …) take R's colors.");
    // a dropdown of fonts (the installed ones added on request), and Other… for any name or a Google Fonts link
    const cur = c?.codeFont ?? "";
    const pick = el("select") as HTMLSelectElement;
    pick.setAttribute("aria-label", "Code font");
    const opt = (value: string, label = value) => Object.assign(el("option", "", label) as HTMLOptionElement, { value });
    const OTHER = "\u0000other";
    const common = ["SF Mono", "Menlo", "Monaco", "Consolas", "Cascadia Code", "Fira Code", "Source Code Pro", "Courier New"];
    const installed = el("optgroup") as HTMLOptGroupElement;
    installed.label = "Installed";
    pick.append(opt("", "JetBrains Mono (built in)"), ...common.map((n) => opt(n)), installed, opt(OTHER, "Other: a font name or Google Fonts link…"));
    const other = Object.assign(el("input") as HTMLInputElement, { placeholder: "Iosevka, or https://fonts.googleapis.com/css2?family=Fira+Code" });
    other.setAttribute("aria-label", "Other code font");
    const known = (v: string) => [...pick.options].some((o) => o.value === v && v !== OTHER);
    pick.value = known(cur) ? cur : OTHER;
    other.value = known(cur) ? "" : cur;
    const chosen = () => (pick.value === OTHER ? other.value.trim() : pick.value);
    const find = el("button", "", "Add installed fonts") as HTMLButtonElement;
    find.type = "button";
    find.disabled = !("queryLocalFonts" in window);
    find.title = find.disabled ? "This browser can't list installed fonts (Chrome and Edge can); pick Other and type a font's name"
                               : "Add every font on this computer to the list (the browser asks your permission once)";
    const found = el("span", "settings-result");
    const preview = el("div", "settings-font-preview cell-code", "(dept == 'dept1') -> v4  # degree >= 3, a <-> b");
    const show = () => {
      other.hidden = pick.value !== OTHER;
      const f = chosen(), g = googleFontFamily(f);
      preview.style.fontFamily = g ? `"${g}", var(--mono)` : f ? `${/[,"']/.test(f) ? f : `"${f}"`}, var(--mono)` : "";
      preview.style.fontVariantLigatures = lig.checked ? "contextual" : "none";
    };
    find.addEventListener("click", async () => {
      try {
        const names = (await installedFonts()) ?? [];
        const keep = pick.value;
        installed.replaceChildren(...names.map((n) => opt(n)));
        pick.value = keep;
        found.textContent = `${names.length} fonts added under Installed (code reads best in a monospace one)`;
        pick.focus();
      } catch (e) {
        found.textContent = `The browser didn't allow it (${e instanceof Error ? e.name : String(e)}); pick Other and type a font's name.`;
      }
    });
    pick.addEventListener("change", () => {
      show();
      if (pick.value === OTHER) other.focus();
    });
    other.addEventListener("input", show);
    lig.addEventListener("change", show);
    show();
    const box = el("span", "settings-inline");
    box.append(pick, find);
    const fontRow = row("Code font", box, "Other takes any font on this computer, or a Google Fonts link (https://fonts.googleapis.com/css2?family=…), which is then loaded from Google.");
    fontRow.append(other, found);
    const size = el("select") as HTMLSelectElement;
    size.append(...[11, 12.5, 14, 16, 18, 20, 24].map((n) => opt(String(n), n === 12.5 ? "12.5 px (default)" : `${n} px`)));
    size.value = String(c?.codeSize ?? 12.5);
    const showSize = () => (preview.style.fontSize = `${size.value}px`);
    size.addEventListener("change", showSize);
    showSize();
    const sizeRow = row("Text size", size, "The size of code and output in the console. Larger is easier to read when presenting or recording.");
    root.append(vimRow, liveRow, argsRow, movesRow, helpRow, timesRow, fontRow, sizeRow, ligRow, preview, rRow);
    return {
      root,
      save: () => {
        if (!c) return;
        if (vim.checked !== c.vim) c.setVim(vim.checked);
        if (live.checked !== c.liveValues) c.setLiveValues(live.checked);
        if (args.checked !== c.hiddenArgs) c.setHiddenArgs(args.checked);
        if (moves.checked !== c.showMoves) c.setShowMoves(moves.checked);
        if (lig.checked !== c.ligatures) c.setLigatures(lig.checked);
        if (help.checked !== c.typingHelp) c.setTypingHelp(help.checked);
        if (times.checked !== c.lineTimes) c.setLineTimes(times.checked);
        if (chosen() !== c.codeFont) c.setCodeFont(chosen());
        if (Number(size.value) !== c.codeSize) c.setCodeSize(Number(size.value));
        if (rNames.checked !== !!host?.rColorNames()) host?.setRColorNames(rNames.checked);
      },
    };
  },
};

// Start fresh: kept here, last, so it is hard to reach by accident
const resetSection: Section = {
  group: "Reset",
  title: "Start fresh",
  build() {
    const root = el("section", "settings-section");
    root.append(el("p", "", "Forget everything GUESS has saved in this browser: the autosaved session (your graph and " +
      "its changes), the command history, every setting on this page and the panel sizes. Files uploaded this session " +
      "are removed; files you have downloaded are not touched. The page then reloads with the sample graph. " +
      "This cannot be undone; save the session first (File → Save session) if you may want it back."));
    const b = el("button", "settings-danger", "Start fresh…") as HTMLButtonElement;
    b.type = "button";
    b.id = "fresh-start";
    b.addEventListener("click", () => host?.startFresh());
    root.append(b);
    return { root, save() {} };
  },
};

const toolSection: Section = {
  group: "Appearance",
  title: "Tools",
  build() {
    const root = el("section", "settings-section");
    const c0 = host?.pathColor() ?? "#ffa500";
    const colour = Object.assign(el("input") as HTMLInputElement, { type: "color", value: c0 });
    root.append(row("Path color", colour, "The color the Path tool (shortestPath) and the Heat map's start node are painted. Orange reads well in the dark and the light theme."));
    return { root, save: () => { if (colour.value !== c0) host?.setPathColor(colour.value); } };
  },
};

const SECTIONS: Section[] = [themeSection, labelSection, toolSection, tetherSection, consoleSection, modelSection, resetSection];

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
    let clicked: HTMLElement | null = null;   // a section near the end can't scroll to the top: it stays current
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
      a.addEventListener("click", () => {
        clicked = box;
        box.scrollIntoView({ block: "start", behavior: "smooth" });
        spy();
      });
      g.append(a);
      links.push({ a, box });
      return b;
    });
    // the section in view is the current one in the tree
    const spy = () => {
      const top = main.getBoundingClientRect().top;
      let cur = links.find((l) => !l.box.hidden) ?? null;
      for (const l of links) if (!l.box.hidden && l.box.getBoundingClientRect().top - top < 40) cur = l;
      const atEnd = main.scrollTop + main.clientHeight >= main.scrollHeight - 2;
      const pick = links.find((l) => l.box === clicked && !l.box.hidden);
      if (pick && (atEnd || links.indexOf(pick) > links.indexOf(cur!))) cur = pick;
      for (const l of links) l.a.classList.toggle("current", l === cur);
    };
    main.addEventListener("scroll", spy);
    main.addEventListener("wheel", () => (clicked = null), { passive: true });   // scrolling by hand: the view decides again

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
