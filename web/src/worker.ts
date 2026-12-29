/// <reference lib="webworker" />
// Runs Pyodide and the `guess` Python package. The graph model lives here.
import type { FromWorker, ToWorker } from "./protocol";
import { GuessFA2 } from "./fa2";

// fast layouts implemented in JS, called synchronously from Python (layouts.py)
(self as unknown as { GuessFA2: typeof GuessFA2 }).GuessFA2 = GuessFA2;

// Where Pyodide comes from: jsDelivr by default; `npm run bundle -- --offline` builds
// with VITE_PYODIDE_URL=../pyodide/ (resolved against this worker script) so a
// self-hosted copy is used instead.
const PYODIDE_CDN = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";
const PYODIDE_URL = new URL(import.meta.env.VITE_PYODIDE_URL || PYODIDE_CDN, self.location.href).href;

declare const self: DedicatedWorkerGlobalScope;

type Py = {
  runPython(code: string): unknown;
  loadPackage(names: string[]): Promise<unknown>;
  setInterruptBuffer(buf: Uint8Array): void;
  pyimport(name: string): any;
  globals: { set(name: string, v: unknown): void; get(name: string): any };
  FS: {
    mkdirTree(p: string): void;
    symlink(target: string, path: string): void;
    lstat(p: string): { mode: number };
    isLink(mode: number): boolean;
    writeFile(p: string, data: string | Uint8Array): void;
    createLazyFile(parent: string, name: string, url: string, canRead: boolean, canWrite: boolean): unknown;
    analyzePath(p: string): { exists: boolean };
    unlink(p: string): void;
    readdir(p: string): string[];
    stat(p: string): { size: number; mode: number };
    isFile(mode: number): boolean;
  };
};

let py: Py | null = null;

// The desktop app (served at guess://, desktop/main.cjs) makes web requests itself, so
// servers needn't allow cross-origin requests: send Python's (fetch, XMLHttpRequest) there.
const DESKTOP = self.location.protocol === "guess:";
if (DESKTOP) {
  const viaApp = (u: string) => {
    const url = new URL(u, self.location.href);
    return /^https?:$/.test(url.protocol) ? `${self.location.origin}/__net__?u=${encodeURIComponent(url.href)}` : u;
  };
  const fetch0 = self.fetch.bind(self);
  self.fetch = (input: RequestInfo | URL, init?: RequestInit) =>
    input instanceof Request ? fetch0(new Request(viaApp(input.url), input), init) : fetch0(viaApp(String(input)), init);
  const open0 = XMLHttpRequest.prototype.open as (this: XMLHttpRequest, ...a: unknown[]) => void;
  XMLHttpRequest.prototype.open = function (this: XMLHttpRequest, method: string, url: string | URL, ...rest: unknown[]) {
    open0.call(this, method, viaApp(String(url)), ...rest);
  } as typeof XMLHttpRequest.prototype.open;
}
/** files in /data that come with the app (samples, cookbook datasets), left out of the Files list */
const bundled = new Set<string>(["autosave.guess", "shared.guess"]);
let session: any = null;
const queue: ToWorker[] = [];

function post(msg: FromWorker) {
  self.postMessage(msg);
}

async function init(msg: Extract<ToWorker, { type: "init" }>) {
  post({ type: "status", text: "Loading Python…" });
  const mod = await import(/* @vite-ignore */ PYODIDE_URL + "pyodide.mjs");
  py = (await mod.loadPyodide({ indexURL: PYODIDE_URL })) as Py;
  post({ type: "status", text: "Loading numpy and networkx…" });
  await Promise.all([py.loadPackage(["numpy"]), loadWithoutDeps(py, ["networkx"])]);

  py.FS.mkdirTree("/guess_py/guess");
  for (const [name, text] of Object.entries(msg.files)) {
    py.FS.writeFile(`/guess_py/guess/${name}`, text);
  }
  py.FS.mkdirTree("/data");
  // the desktop app keeps uploads at the top ("foo.net"), the web in upload/ ("upload/foo.net"):
  // on the desktop upload/ is the top too, so code written for the web finds its files
  if (DESKTOP && !py.FS.analyzePath("/data/upload").exists) py.FS.symlink("/data", "/data/upload");
  for (const [name, text] of Object.entries(msg.data)) {
    py.FS.writeFile(`/data/${name}`, text);
    bundled.add(name);
  }
  // the cookbooks' datasets: listed now, downloaded the first time they're read
  for (const [name, url] of Object.entries(msg.lazy ?? {})) {
    if (!py.FS.analyzePath(`/data/${name}`).exists) py.FS.createLazyFile("/data", name, url, true, false);
    bundled.add(name);
  }
  let interruptible = false;
  if (msg.interrupt) {
    py.setInterruptBuffer(new Uint8Array(msg.interrupt));
    interruptible = true;
  }
  py.globals.set("__js_emit", (s: string) => {
    const m = JSON.parse(s);
    if (m.type === "stream") streamControl(m);      // streamFrom(): read here, applied in batches
    else post(m);
  });
  py.runPython(`
import sys, os, json
sys.path.insert(0, "/guess_py")
os.chdir("/data")
from guess import Session
session = Session(lambda m: __js_emit(json.dumps(m)))
from guess import sandbox
sandbox.install()
${DESKTOP ? `from guess import hostfs\nhostfs.install(${JSON.stringify(self.location.origin + "/__disk__")})` : ""}
session.bundled_files = (set(json.loads(${JSON.stringify(JSON.stringify([...bundled]))})), "/data")
`);
  // installed extensions, after GUESS's own commands and before the first cell
  py.globals.set("__ext_list", JSON.stringify(msg.extensions ?? []));
  py.runPython(`from guess import extensions as __x
__x.boot(session, records=json.loads(__ext_list), folder=${DESKTOP ? JSON.stringify("~/.guess/extensions") : "None"}, safe=${msg.safe ? "True" : "False"})`);
  session = py.globals.get("session");
  post({ type: "ready", interruptible });
  // igraph (C core, about 1 MB) in the background: statistics use it once it is
  // here (py/guess/igr.py), and nothing waits for it
  const p = py;
  // the compiled ERGM and SAOM sampler (about 100 KB, built from py/guess/kernel/ergm_kernel.c) first and
  // alongside igraph: py/guess/ergmkernel.py calls its exports, and until it's here ergm uses Python's
  // (much slower) sampler, so a fit started right after start-up shouldn't wait behind igraph's download
  fetch(new URL("../kernel/ergm_kernel.wasm", self.location.href))
    .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then((b) => WebAssembly.instantiate(b))
    .then(({ instance }) => {
      (self as unknown as { guessErgmKernel: unknown }).guessErgmKernel = instance.exports;
    })
    .catch((e: unknown) => console.warn("the ERGM kernel did not load; ergm uses its Python sampler", e));
  p.loadPackage(["igraph"])
    .then(() => p.runPython("import importlib; importlib.invalidate_caches()"))
    .catch((e: unknown) => console.warn("igraph did not load; GUESS uses networkx/numpy instead", e))
    // then Graphviz (WebAssembly, about 0.8 MB): Python calls it synchronously (py/guess/gv.py)
    .then(() => import("@hpcc-js/wasm-graphviz"))
    .then(({ Graphviz }) => Graphviz.load())
    .then((gv) => {
      (self as unknown as { guessGraphvizLayout: unknown }).guessGraphvizLayout =
        (dot: string, engine: string, nop: number) =>
          gv.layout(dot, "json", engine as Parameters<typeof gv.layout>[2], nop ? { nop } : undefined);
    })
    .catch((e: unknown) => console.warn("Graphviz did not load; its layouts are unavailable", e))
    // then ELK (about 1.6 MB of JavaScript): elkLayout() in py/guess/elk.py
    .then(() => import("./elk"))
    .then(({ loadElk }) => loadElk())
    .then((run) => {
      (self as unknown as { guessElkLayout: unknown }).guessElkLayout = run;
    })
    .catch((e: unknown) => console.warn("ELK did not load; elkLayout is unavailable", e));
}

// Pyodide's networkx recipe depends on matplotlib (and numpy, Pillow, ...).
// We only need the pure-Python core, so load the wheel by URL, which skips
// dependency resolution.
let lockPromise: Promise<any> | null = null;
function pyodideLock(): Promise<any> {
  lockPromise ??= fetch(PYODIDE_URL + "pyodide-lock.json").then((r) => r.json());
  return lockPromise;
}

async function loadWithoutDeps(py: Py, names: string[]) {
  const lock = await pyodideLock();
  const urls = names.map((n) => PYODIDE_URL + lock.packages[n].file_name);
  await py.loadPackage(urls);
}

/** Before a cell runs: load the Pyodide packages it imports (altair, pandas,
 *  scipy, …), and Altair when it uses `alt.` without importing it. Packages
 *  GUESS loads itself (networkx, igraph) are left alone. */
const ALT_USE = /(?<![\w.])alt\./;
const SKIP = new Set(["networkx", "igraph"]);
const loaded = new Set<string>();
async function loadImports(code: string) {
  let mods: string[] = [];
  try {
    py!.globals.set("__src", code);
    const found = py!.runPython("from pyodide.code import find_imports as __fi\n__fi(__src)") as any;
    mods = found?.toJs ? found.toJs() : [];
    found?.destroy?.();
  } catch {
    /* a syntax error: the run reports it */
  }
  if (ALT_USE.test(code)) mods.push("altair");
  if (/\.xz\b/.test(code)) mods.push("lzma"); // makeFromFile("net.graphml.xz") unpacks with lzma, not in Pyodide's core
  if (!mods.length) return;
  const lock = await pyodideLock();
  const byImport = new Map<string, string>();
  for (const [name, rec] of Object.entries<any>(lock.packages)) for (const m of rec.imports ?? []) byImport.set(m, name);
  const want = [...new Set(mods.map((m) => byImport.get(m.split(".")[0])).filter((n): n is string => !!n))]
    .filter((n) => !SKIP.has(n) && !loaded.has(n) && !(n in ((py as any).loadedPackages ?? {})));
  if (!want.length) return;
  post({ type: "text", text: `loading ${want.join(", ")} (first use)…\n` });
  await py!.loadPackage(want);
  for (const n of want) loaded.add(n);
  py!.runPython("import importlib; importlib.invalidate_caches()");
}

/** installPackage(): micropip, in the background (between commands). */
async function installPackage(name: string) {
  try {
    await py!.loadPackage(["micropip"]);
    const micropip = py!.pyimport("micropip");
    await micropip.install(name);
    micropip.destroy?.();
    post({ type: "text", text: `installed ${name}; you can import it now\n` });
  } catch (e) {
    post({ type: "error", text: `could not install ${name}: ${String(e).split("\n").filter(Boolean).pop()}` });
  }
}

function call(fn: string, ...args: unknown[]): unknown {
  const result = session[fn](...args);
  if (result && typeof result === "object" && "toJs" in result) {
    const v = (result as any).toJs({ dict_converter: Object.fromEntries });
    (result as any).destroy?.();
    return v;
  }
  return result;
}

// ---- streamFrom(): Gephi streaming events, applied between commands ----------
const streams = new Map<string, { stop(): void }>();
const pending = new Map<string, unknown[]>();
let flushTimer = 0;
let runningCell = false;

function streamControl(m: { op: string; id?: string; url?: string }) {
  if (m.op === "stop") {
    for (const s of streams.values()) s.stop();
    streams.clear();
    pending.clear();
    return;
  }
  if (m.op !== "start" || !m.id || !m.url) return;
  const id = m.id, url = m.url;
  const take = (line: string) => {
    const t = line.trim();
    if (!t) return;
    try {
      const ev = JSON.parse(t);
      const q = pending.get(id) ?? [];
      q.push(ev);
      pending.set(id, q);
      scheduleFlush();
    } catch {
      /* not JSON (a keep-alive, a partial line): skip */
    }
  };
  const ended = (error?: string) => {
    if (!streams.has(id)) return;
    streams.delete(id);
    flushStreams();
    py!.globals.set("__sid", id);
    py!.globals.set("__serr", error);
    py!.runPython("from guess import streaming as __st\n__st.end(session, __sid, __serr)");
  };
  if (/^wss?:/.test(url)) {
    const ws = new WebSocket(url);
    ws.onmessage = (ev) => String(ev.data).split(/\r?\n/).forEach(take);
    ws.onerror = () => ended("could not connect");
    ws.onclose = () => ended();
    streams.set(id, { stop: () => ws.close() });
    return;
  }
  const ctl = new AbortController();
  streams.set(id, { stop: () => ctl.abort() });
  (async () => {
    const res = await fetch(url, { signal: ctl.signal });
    if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const lines = (rest + value).split(/\r?\n/);
      rest = lines.pop() ?? "";
      lines.forEach(take);
    }
    take(rest);
  })().then(() => ended(), (e) => ended(ctl.signal.aborted ? undefined : String(e?.message ?? e)));
}

function scheduleFlush() {
  if (!flushTimer) flushTimer = self.setTimeout(flushStreams, 80) as unknown as number;
}

/** Apply what has arrived, unless a command is running (then try again soon). */
function flushStreams() {
  flushTimer = 0;
  if (!py || !session) return;
  if (runningCell) {
    scheduleFlush();
    return;
  }
  for (const [id, events] of pending) {
    pending.delete(id);
    if (!events.length) continue;
    py.globals.set("__sid", id);
    py.globals.set("__sev", JSON.stringify(events));
    try {
      py.runPython("from guess import streaming as __st\n__st.apply_batch(session, __sid, json.loads(__sev))");
    } catch (e) {
      post({ type: "error", text: `stream: ${String(e).split("\n").filter(Boolean).pop()}` });
    }
  }
}

/** After a cell, in the desktop app: save the files it wrote on the computer (py/guess/hostfs.py). */
function saveToDisk() {
  if (!DESKTOP) return;
  const failed = py!.runPython("from guess import hostfs as __h\njson.dumps(__h.flush())") as string;
  for (const f of JSON.parse(failed) as string[]) post({ type: "error", text: f[0].toUpperCase() + f.slice(1) });
}

function handle(msg: ToWorker) {
  switch (msg.type) {
    case "run": {
      runningCell = true;
      const go = () => {
        session.current_cell = msg.cell;   // undefined becomes None (null would be jsnull, not None)
        session.quiet_next = !!msg.quiet;
        let ok = false;
        try {
          ok = call("run", msg.code) as boolean;
        } finally {
          runningCell = false;
          saveToDisk();
        }
        post({ type: "done", id: msg.id, ok });
      };
      // packages it imports load first (a few seconds, once); then it runs
      loadImports(msg.code).then(go, (e) => {
        post({ type: "error", text: `could not load a package: ${String(e).split("\n").filter(Boolean).pop()} ` +
          "(packages that don't come with GUESS download the first time they're imported: is this computer online?)" });
        go();
      });
      break;
    }
    case "setArg":
      post({ type: "reply", id: msg.id, value: call("live_set_arg", msg.code, msg.at, msg.name, msg.value ?? undefined) });
      break;
    case "liveSpots":
      post({ type: "reply", id: msg.id, value: call("live_spots", msg.cell, msg.code) });
      break;
    case "replace": {
      runningCell = true;
      const go = () => {
        let ok = false;
        try {
          ok = call("replace_last", msg.cell, msg.code) as boolean;
        } finally {
          runningCell = false;
          saveToDisk();
        }
        post({ type: "done", id: msg.id, ok });
      };
      loadImports(msg.code).then(go, () => go());
      break;
    }
    case "complete":
      post({ type: "reply", id: msg.id, value: call("is_complete", msg.code) });
      break;
    case "completions":
      post({ type: "reply", id: msg.id, value: call("completions", msg.text) });
      break;
    case "event":
      py!.globals.set("__ev", JSON.stringify([msg.target, msg.name, msg.value]));
      post({ type: "reply", id: msg.id, value: py!.runPython(
        "__t, __n, __v = json.loads(__ev)\nsession.dispatch(__t, __n, json.loads(__v) if __v else None)") });
      break;
    case "snapshot":
      post({ type: "reply", id: msg.id, value: call("save_state_json", msg.since) });
      break;
    case "docs":
      post({ type: "reply", id: msg.id, value: call("command_docs") });
      break;
    case "colors":
      post({ type: "reply", id: msg.id, value: call("color_table") });
      break;
    case "scales":
      post({ type: "reply", id: msg.id, value: call("scale_table") });
      break;
    case "describe":
      post({ type: "reply", id: msg.id, value: call("describe", msg.kind, msg.ident) });
      break;
    case "peek":
      post({ type: "reply", id: msg.id, value: call("peek", msg.expr) });
      break;
    case "cellChanges":
      post({ type: "reply", id: msg.id, value: call("cell_changes", msg.cell) });
      break;
    case "historySteps":
      post({ type: "reply", id: msg.id, value: call("history_steps") });
      break;
    case "historyItems":
      post({ type: "reply", id: msg.id, value: call("history_items", msg.step) });
      break;
    case "tourCheck":
      post({ type: "reply", id: msg.id, value: call("tour_check", msg.step) });
      break;
    case "forgetCell":
      post({ type: "reply", id: msg.id, value: call("forget_cell", msg.cell) });
      break;
    case "historyGoto":
      post({ type: "reply", id: msg.id, value: call("history_goto", msg.at) });
      break;
    case "live":
      post({ type: "reply", id: msg.id, value: call("set_live", msg.chart, msg.on) });
      break;
    case "clusterInfo":
      post({ type: "reply", id: msg.id, value: call("cluster_info", msg.field) });
      break;
    case "tableQuery":
      post({ type: "reply", id: msg.id, value: call("table_query", msg.expr, msg.kind, msg.full) });
      break;
    case "assign": {
      py!.globals.set("__items", JSON.stringify(msg.items));
      py!.globals.set("__name", msg.name);
      let value: unknown;
      try {
        value = py!.runPython("session.assign(__name, json.loads(__items))");
      } catch (e) {
        value = String(e).split("\n").filter(Boolean).pop();
      }
      post({ type: "reply", id: msg.id, value });
      break;
    }
    case "install":
      void installPackage(msg.name);
      break;
    case "genealogy": {     // makeFromMathGenealogy()'s answer, from the page's websocket: built between commands
      const build = () => {
        if (runningCell) return void setTimeout(build, 200);
        py!.globals.set("__gj", msg.text);
        py!.runPython("from guess import connectors as __c\n__c.genealogy_loaded(session, __gj)\ndel __gj");
        saveToDisk();
      };
      build();
      break;
    }
    case "neo4jAuth":
      py!.globals.set("__auth", JSON.stringify([msg.url, msg.user, msg.password]));
      py!.runPython("from guess import connectors as __c\n__c.remember_login(*json.loads(__auth))\ndel __auth");
      break;
    case "click":
      py!.runPython(`session.last_click = (${Number(msg.x)}, ${Number(msg.y)})`);
      break;
    case "hold":
      py!.globals.set("__hold", JSON.stringify([msg.pos, msg.done]));
      py!.runPython("session.hold_nodes(*json.loads(__hold))");
      break;
    case "select":
      py!.globals.set("__sel", JSON.stringify([msg.nodes, msg.edges ?? []]));
      py!.runPython("session.set_selection(*json.loads(__sel))");
      break;
    case "query": {
      py!.globals.set("__q", JSON.stringify([msg.what, msg.kind ?? "n", msg.ids ?? null]));
      const text = py!.runPython(`
__w, __k, __i = json.loads(__q)
json.dumps(session.help_index() if __w == "help" else session.panel_data(__w, __k, __i))`) as string;
      post({ type: "reply", id: msg.id, value: JSON.parse(text) });
      break;
    }
    case "ai": {
      py!.globals.set("__q", JSON.stringify(msg.args));
      const text = py!.runPython(`
from guess import ai as __ai
json.dumps(__ai.request(session, json.loads(__q)))`) as string;
      post({ type: "reply", id: msg.id, value: JSON.parse(text) });
      break;
    }
    case "writeFile":
      // a dataset not yet downloaded is a lazy, read-only file: replace it
      if (py!.FS.analyzePath(`/data/${msg.name}`).exists) py!.FS.unlink(`/data/${msg.name}`);
      py!.FS.mkdirTree(`/data/${msg.name}`.replace(/\/[^/]*$/, ""));      // upload/foo.net
      py!.FS.writeFile(`/data/${msg.name}`, msg.data);
      // on the web, an upload is also found by its name alone ("foo.net" for upload/foo.net),
      // as on the desktop, unless something already has that name (a bundled dataset)
      if (!DESKTOP && msg.name.startsWith("upload/")) {
        const top = `/data/${msg.name.slice(7)}`;
        if (!py!.FS.analyzePath(top).exists) py!.FS.symlink(`/data/${msg.name}`, top);
      }
      post({ type: "reply", id: msg.id, value: `/data/${msg.name}` });
      break;
    case "files": {
      const fs = py!.FS;
      if (msg.remove && !bundled.has(msg.remove) && fs.analyzePath(`/data/${msg.remove}`).exists) {
        fs.unlink(`/data/${msg.remove}`);
        const top = `/data/${msg.remove.replace(/^upload\//, "")}`;      // its link by name alone (writeFile)
        if (msg.remove.startsWith("upload/") && fs.analyzePath(top).exists && fs.isLink(fs.lstat(top).mode)) fs.unlink(top);
      }
      const list = (dir: string) => fs.analyzePath(`/data/${dir}`).exists
        ? fs.readdir(`/data/${dir}`).map((n) => dir + n)
          .filter((n) => !bundled.has(n) && fs.isFile(fs.lstat(`/data/${n}`).mode))   // lstat: links (upload/) aren't listed twice
          .map((name) => ({ name, size: fs.stat(`/data/${name}`).size }))
        : [];
      const files = [...list(""), ...(DESKTOP ? [] : list("upload/"))];      // desktop: upload/ is the top (init)
      post({ type: "reply", id: msg.id, value: files });
      break;
    }
  }
}

self.onmessage = async (ev: MessageEvent<ToWorker>) => {
  const msg = ev.data;
  if (msg.type === "init") {
    try {
      await init(msg);
    } catch (e) {
      post({ type: "error", text: `Failed to start Python: ${e}` });
      return;
    }
    while (queue.length) handle(queue.shift()!);
    return;
  }
  if (!py) {
    queue.push(msg);
    return;
  }
  try {
    handle(msg);
  } catch (e) {
    post({ type: "error", text: String(e) });
    if (msg.type === "run") post({ type: "done", id: msg.id, ok: false });
  }
};
