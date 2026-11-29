// Edit → Settings: one dialog, a section per area. For now: the language model
// (provider, address, model, key). Further sections go in SECTIONS.
import { chat, getSettings, keyStatus, listModels, LLMError, PROVIDERS, provider, setSettings, type LLMSettings } from "./llm";

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

function row(label: string, input: HTMLElement, hint?: string): HTMLElement {
  const l = el("label", "ask-label settings-row");
  l.append(el("span", "settings-name", label), input);
  if (hint) l.title = hint;
  return l;
}

interface Section {
  title: string;
  build(): { root: HTMLElement; save(): void };
}

const modelSection: Section = {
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
    const remember = el("input") as HTMLInputElement;
    remember.type = "checkbox";
    remember.checked = s.remember;
    const rememberLabel = el("label", "settings-check");
    rememberLabel.append(remember, " remember the key in this browser");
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
    root.append(row("Provider", prov), row("Address", url, "the provider's API address"), row("Model", modelBox),
                row("Key", key), rememberLabel, status, testRow);
    void refresh();
    return { root, save: () => setSettings(draft()) };
  },
};

const SECTIONS: Section[] = [modelSection];

/** Open the settings dialog; resolves when it closes (true if saved). */
export function openSettings(): Promise<boolean> {
  return new Promise((resolve) => {
    const dlg = el("dialog", "ask-dialog settings-dialog");
    dlg.setAttribute("aria-label", "Settings");
    const form = el("form");
    form.method = "dialog";
    form.append(el("h3", "", "Settings"));
    const built = SECTIONS.map((sec) => {
      const b = sec.build();
      form.append(el("h4", "settings-title", sec.title), b.root);
      return b;
    });
    const actions = el("div", "ask-actions");
    const cancel = el("button", "", "Cancel");
    cancel.type = "button";
    const ok = el("button", "primary", "Save");
    ok.type = "submit";
    actions.append(cancel, ok);
    form.append(actions);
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
  });
}
