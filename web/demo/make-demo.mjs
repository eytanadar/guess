// Narrated demo video of GUESS, rebuilt from demo/script.json.
//
//   cd web && npm run demo                 # → demo/out/guess-demo.mp4 (+ .srt captions)
//   npm run demo -- --script demo/script.json --out demo/out --voice <elevenlabs voice id>
//   npm run demo -- --dry-run              # no audio: estimates timing from word counts
//
// Pipeline: (1) narration for each scene from ElevenLabs (cached by text+voice
// in demo/.cache), (2) a Playwright session drives the real app while the
// browser records video, each scene's actions paced to its narration,
// (3) ffmpeg lays the clips at the scene start times and muxes an MP4.
// Needs ELEVENLABS_API (or ELEVENLABS_API_KEY) in the repo's .env, and ffmpeg.
import { execFileSync, spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const root = resolve(web, "..");
const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const k = args.indexOf(`--${name}`);
  return k >= 0 ? args[k + 1] : dflt;
};
const dryRun = args.includes("--dry-run");
const scriptPath = resolve(web, opt("script", "demo/script.json"));
const outDir = resolve(web, opt("out", "demo/out"));
const cacheDir = join(here, ".cache");
const PORT = Number(opt("port", "5321"));
const MAX_SECONDS = Number(opt("max-seconds", "300"));

// ---- environment ----------------------------------------------------------------
function loadEnv() {
  const p = join(root, ".env");
  if (!existsSync(p)) return;
  for (const line of readFileSync(p, "utf8").split("\n")) {
    const m = /^\s*([A-Za-z_][\w]*)\s*=\s*(.*)\s*$/.exec(line);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}
loadEnv();
const script = JSON.parse(readFileSync(scriptPath, "utf8"));
// "viewport": [w, h] sets the frame (1600×900 by default)
const [W, H] = script.viewport ?? [1600, 900];
const voice = opt("voice", process.env.ELEVENLABS_VOICE || script.voice || "JBFqnCBsd6RMkjVDRZzb");
const ttsModel = script.ttsModel || "eleven_multilingual_v2";
mkdirSync(outDir, { recursive: true });
mkdirSync(cacheDir, { recursive: true });

// ---- 1. narration ---------------------------------------------------------------------
const seconds = (file) => Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]).toString().trim());

// spoken spellings for words the voice gets wrong ("pronounce" in script.json);
// captions keep the written form
const spoken = (text) => Object.entries(script.pronounce ?? {})
  .reduce((t, [word, say]) => t.replace(new RegExp(`\\b${word}\\b`, "g"), say), text);

const hashOf = (s) => createHash("sha256").update(s).digest("hex").slice(0, 16);
// narration is spoken and cached one sentence at a time, so editing a sentence
// re-sends only that sentence; a scene's audio is its sentences joined with a short gap
const sentences = (text) => text.split(/(?<=[.!?])\s+(?=["'A-Z0-9])/).filter((s) => s.trim());
const GAP = 0.3;

async function speak(text, prev, next, key) {
  // the neighbors are sent as context for natural intonation, but left out of the
  // cache key: a change next door doesn't make this sentence be spoken again
  const file = join(cacheDir, `s-${hashOf(`${voice}|${ttsModel}|${text}`)}.mp3`);
  if (existsSync(file)) return file;
  const res = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${voice}?output_format=mp3_44100_128`, {
    method: "POST",
    headers: { "xi-api-key": key, "Content-Type": "application/json", Accept: "audio/mpeg" },
    body: JSON.stringify({ text, model_id: ttsModel, previous_text: prev || undefined, next_text: next || undefined,
      voice_settings: { stability: 0.45, similarity_boost: 0.8, style: 0.15 } }),
  });
  if (!res.ok) throw new Error(`ElevenLabs ${res.status}: ${await res.text()}`);
  writeFileSync(file, Buffer.from(await res.arrayBuffer()));
  console.log(`  narrated: ${text.slice(0, 60)}…`);
  return file;
}

async function narrate(written) {
  const text = spoken(written);
  if (dryRun) {
    const lens = sentences(text).map((t) => t.split(/\s+/).length / 2.6);
    return { file: null, dur: Math.max(1.5, lens.reduce((a, b) => a + b, 0)), starts: startsOf(lens) };
  }
  const key = process.env.ELEVENLABS_API || process.env.ELEVENLABS_API_KEY;
  if (!key) throw new Error("ELEVENLABS_API is not set (repo .env)");
  const parts = sentences(text);
  const files = [];
  for (let i = 0; i < parts.length; i++) files.push(await speak(parts[i], parts[i - 1], parts[i + 1], key));
  // the joined scene audio is cached too, by the sentence clips it is made of
  const file = join(cacheDir, `scene-${hashOf(files.join("|") + `|${GAP}`)}.wav`);
  if (!existsSync(file)) {
    const pads = files.map((_, i) => `[${i}:a]aresample=44100,aformat=channel_layouts=mono${i < files.length - 1 ? `,apad=pad_dur=${GAP}` : ""}[a${i}]`);
    const filter = `${pads.join(";")};${files.map((_, i) => `[a${i}]`).join("")}concat=n=${files.length}:v=0:a=1[out]`;
    execFileSync("ffmpeg", ["-loglevel", "error", "-y", ...files.flatMap((f) => ["-i", f]), "-filter_complex", filter, "-map", "[out]", file]);
  }
  return { file, dur: seconds(file), starts: startsOf(files.map(seconds)) };
}

// when each sentence begins within the scene audio (clips joined with GAP between them)
const startsOf = (lens) => lens.map((_, i) => lens.slice(0, i).reduce((a, b) => a + b + GAP, 0));

// ---- 2. the app ----------------------------------------------------------------------
async function startServer() {
  // own process group, so the whole server (npx and vite) goes when we exit, even on an error
  const proc = spawn("npx", ["vite", "--port", String(PORT), "--strictPort"], { cwd: web, stdio: "ignore", detached: true });
  const stop = () => { try { process.kill(-proc.pid); } catch { /* already gone */ } };
  process.on("exit", stop);
  for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => process.exit(130));
  for (let i = 0; i < 120; i++) {
    try {
      if ((await fetch(`http://localhost:${PORT}/`)).ok) return proc;
    } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  proc.kill();
  throw new Error("dev server did not start");
}

// a visible cursor (headless recordings have none) and a caption strip
const OVERLAY = `
(() => {
  const add = () => {
    const c = document.createElement("div");
    c.id = "demo-cursor";
    c.style.cssText = "position:fixed;z-index:99999;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:rgba(255,31,107,.25);border:2px solid #ff1f6b;pointer-events:none;transition:transform .12s;left:-50px;top:-50px";
    document.documentElement.append(c);
    addEventListener("mousemove", (e) => { c.style.left = e.clientX + "px"; c.style.top = e.clientY + "px"; }, true);
    addEventListener("mousedown", () => (c.style.transform = "scale(.7)"), true);
    addEventListener("mouseup", () => (c.style.transform = ""), true);
    const cap = document.createElement("div");
    cap.id = "demo-caption";
    cap.style.cssText = "position:fixed;z-index:99998;left:50%;bottom:28px;transform:translateX(-50%);max-width:70%;padding:8px 16px;border-radius:8px;background:rgba(20,20,22,.82);color:#fff;font:600 18px system-ui,sans-serif;opacity:0;transition:opacity .3s;pointer-events:none;text-align:center";
    document.documentElement.append(cap);
    const title = document.createElement("div");
    title.id = "demo-title";
    title.style.cssText = "position:fixed;inset:0;z-index:99997;display:flex;flex-direction:column;align-items:center;justify-content:center;"+(matchMedia("(prefers-color-scheme: dark)").matches?"background:rgba(24,24,26,.95);color:#ecebe6;":"background:rgba(250,250,248,.94);color:#1f1f1d;")+"font:700 54px system-ui,sans-serif;letter-spacing:.04em;opacity:0;transition:opacity .6s;pointer-events:none";
    document.documentElement.append(title);
  };
  if (document.body) add(); else addEventListener("DOMContentLoaded", add);
})();`;

let page;
let mouse = [W / 2, H / 2];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function moveTo(x, y, ms = 450) {
  const steps = Math.max(8, Math.round(ms / 16));
  const [x0, y0] = mouse;
  for (let k = 1; k <= steps; k++) {
    const t = k / steps, e = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
    await page.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e);
    await sleep(ms / steps);
  }
  mouse = [x, y];
}

/** Zoom the page smoothly onto an element (a CSS selector; "output" = the last cell,
 *  "console" = the input), or back out with null. The overlays sit outside <body>,
 *  so the cursor and captions are not scaled. */
let zoomed = false;
// after zooming out, the full view holds at least this long (ms) so it registers; a zoom-in
// asked for sooner is skipped and the action happens at full view (typing included)
const ZOOM_GAP = script.zoomGap ?? 3000;
let outSince = -Infinity;
async function focus(target, max = 1.8) {
  if (!target && !zoomed) return;
  if (target && !zoomed && Date.now() - outSince < ZOOM_GAP) return;
  await page.evaluate(([target, max]) => {
    const b = document.body, W = innerWidth, H = innerHeight;
    const cur = JSON.parse(b.dataset.zoom || "[0,0,1]");
    b.style.transformOrigin = "0 0";
    b.style.transition = "transform .45s cubic-bezier(.4,0,.2,1)";
    if (!target) {
      b.style.transform = "translate(0px, 0px) scale(1)";
      delete b.dataset.zoom;
      // drop the transform once settled: it would make fixed-position popups relative to body
      setTimeout(() => { if (!b.dataset.zoom) b.style.transform = ""; }, 500);
      return;
    }
    const sel = target === "output" ? ".console-out .cell" : target === "console" ? ".console-in" : target;
    const els = document.querySelectorAll(sel);
    let r = els[els.length - 1]?.getBoundingClientRect();
    if (!r) throw new Error(`focus: nothing matches ${sel}`);
    // typing: take in the last result too when it is just above, so the view isn't empty console
    const cells = document.querySelectorAll(".console-out .cell");
    const last = target === "console" && cells[cells.length - 1]?.getBoundingClientRect();
    if (last && last.bottom > r.top - 300 && last.bottom <= r.top) {
      const top = Math.max(last.top, r.top - 300);
      r = new DOMRect(r.left, top, r.width, r.bottom - top);
    }
    // the rect is on screen, so undo the current zoom to get page coordinates
    const [tx0, ty0, s0] = cur;
    const x = (r.left - tx0) / s0, y = (r.top - ty0) / s0, w = r.width / s0, h = r.height / s0;
    const s = Math.max(1, Math.min(max, (0.9 * W) / w, (0.9 * H) / h));
    const clamp = (v, lo) => Math.min(0, Math.max(lo, v));
    const tx = clamp(W / 2 - s * (x + w / 2), W - s * W), ty = clamp(H / 2 - s * (y + h / 2), H - s * H);
    b.dataset.zoom = JSON.stringify([tx, ty, s]);
    b.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
  }, [target, max]);
  zoomed = !!target;
  await sleep(500);
  if (!target) outSince = Date.now();
}

async function moveToEl(locator) {
  // bring console history that has scrolled away back into view first
  if (await locator.evaluate((el) => {
    const r = el.getBoundingClientRect(), box = el.closest(".console-out")?.getBoundingClientRect();
    if (!box || (r.top >= box.top && r.bottom <= box.bottom)) return false;
    el.scrollIntoView({ block: "center", behavior: "smooth" });
    return true;
  }).catch(() => false)) await sleep(700);
  const b = await locator.boundingBox();
  if (!b) throw new Error("element not visible");
  await moveTo(b.x + b.width / 2, b.y + b.height / 2);
}

async function clickEl(locator) {
  await moveToEl(locator);
  await locator.click();
}

/** Screen position of a node's center (dev build exposes window.__guess). */
const nodeXY = (name) => page.evaluate((name) => {
  const r = window.__guess.renderer;
  const n = [...r.nodes.values()].find((m) => m.name === name);
  if (!n) throw new Error(`no node ${name}`);
  const c = r.app.canvas.getBoundingClientRect(), v = r.getView();
  return [c.left + c.width / 2 + (n.x + n.w / 2 - v[0]) * v[2], c.top + c.height / 2 + (n.y + n.h / 2 - v[1]) * v[2]];
}, name);

/** Screen center of the biggest group of nodes colored differently from `name`. */
const otherGroupXY = (name) => page.evaluate((name) => {
  const r = window.__guess.renderer;
  const nodes = [...r.nodes.values()].filter((m) => m.v);
  const me = nodes.find((m) => m.name === name);
  const by = new Map();
  for (const m of nodes) if (m.c !== me.c) (by.get(m.c) ?? by.set(m.c, []).get(m.c)).push(m);
  const grp = [...by.values()].sort((a, b) => b.length - a.length)[0];
  const cx = grp.reduce((s, m) => s + m.x + m.w / 2, 0) / grp.length, cy = grp.reduce((s, m) => s + m.y + m.h / 2, 0) / grp.length;
  const c = r.app.canvas.getBoundingClientRect(), v = r.getView();
  return [c.left + c.width / 2 + (cx - v[0]) * v[2], c.top + c.height / 2 + (cy - v[1]) * v[2]];
}, name);

async function runCode(code, visible = true, quiet = false) {
  const cells = page.locator(".cell");
  const before = await cells.count();
  const editor = page.locator(".console-in .cm-content");
  const typed = visible && !code.includes("\n") && code.length < 90;
  // zoom onto the console while code is typed, then all the way out before it runs, so what it does is seen whole;
  // quiet code (it only prints, e.g. a table) runs zoomed in and the view moves to its output instead
  if (typed && script.zoomTyping !== false) await focus("console");
  await clickEl(editor);
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  if (typed) await page.keyboard.type(code, { delay: 28 });
  else await editor.fill(code);
  await sleep(250);
  if (!quiet) await focus(null);
  await page.keyboard.press("Shift+Enter");
  await cells.nth(before).waitFor();
  await page.waitForFunction((n) => !document.querySelectorAll(".cell")[n]?.classList.contains("running"), before, { timeout: 120000 });
  if (quiet && zoomed) await focus("output");
}

/** Run code off camera, without moving the pointer (replaying earlier scenes before a clip). */
async function runQuick(code) {
  const cells = page.locator(".cell");
  const before = await cells.count();
  await page.locator(".console-in .cm-content").fill(code);
  await page.locator(".console-in .cm-content").press("Shift+Enter");
  await cells.nth(before).waitFor();
  await page.waitForFunction((n) => !document.querySelectorAll(".cell")[n]?.classList.contains("running"), before, { timeout: 120000 });
}

async function drag(from, to, { alt = false, ms = 1100 } = {}) {
  await moveTo(from[0], from[1]);
  if (alt) await page.keyboard.down("Alt");
  await page.mouse.down();
  await moveTo(to[0], to[1], ms);
  await sleep(300);
  await page.mouse.up();
  if (alt) await page.keyboard.up("Alt");
}

/** The action vocabulary script.json uses (see demo/README.md). */
async function act(a) {
  if (a.focus !== undefined) return focus(a.focus, a.scale);
  // everything but waiting and typing happens zoomed out: pointing at output shows what it lights up in the graph
  const keep = ["run", "wait", "caption", "title", "typeKeys", "key", "keyDown", "keyUp"].some((k) => a[k] !== undefined);
  if (!keep) await focus(null);
  if (a.run !== undefined) return runCode(a.run, a.visible !== false, a.quiet ?? />>\s*table/.test(a.run));
  if (a.wait !== undefined) return sleep(a.wait);
  // start from an empty console: drop the welcome and earlier cells (display only; nothing is undone)
  // { css: "..." }: extra page styles for this recording, e.g. hiding hover buttons that cover the code
  if (a.css) return page.addStyleTag({ content: a.css });
  if (a.clearConsole) return page.evaluate(() => document.querySelector(".console-out")?.replaceChildren());
  if (a.caption !== undefined) return page.evaluate((t) => {
    const c = document.getElementById("demo-caption");
    c.textContent = t;
    c.style.opacity = t ? "1" : "0";
  }, a.caption);
  if (a.title !== undefined) return page.evaluate(([t, sub]) => {
    const el = document.getElementById("demo-title");
    el.innerHTML = t ? `<div>${t}</div>${sub ? `<div style="font:400 24px system-ui;margin-top:14px;opacity:.6">${sub}</div>` : ""}` : "";
    el.style.opacity = t ? "1" : "0";
  }, [a.title, a.subtitle ?? ""]);
  if (a.menu) {
    const titleEl = page.locator(".menu-title", { hasText: a.menu[0] });
    if ((await titleEl.getAttribute("aria-expanded")) !== "true") await clickEl(titleEl);
    else await moveToEl(titleEl);
    await sleep(500);
    if ((await titleEl.getAttribute("aria-expanded")) !== "true") {
      await titleEl.click();   // the click closed a menu that was still open: open it again
      await sleep(300);
    }
    const pop = page.locator(".menu-root", { has: page.locator(".menu-title", { hasText: a.menu[0] }) }).locator(".menu-pop").first();
    const item = (a.menu[1].startsWith("#") || a.menu[1].startsWith("[") ? pop.locator(a.menu[1]) : pop.getByRole("menuitem", { name: a.menu[1] })).first();
    // an item inside a submenu (View → Panels → …): open the submenu first
    const sub = await item.evaluate((el) => el.closest(".menu-sub")?.querySelector(".menu-sub-title")?.textContent ?? null);
    if (sub) {
      const st = pop.locator(".menu-sub-title", { hasText: sub }).first();
      const sb = await st.boundingBox();
      if (sb) await moveTo(mouse[0], sb.y + sb.height / 2, 250);
      await moveToEl(st);
      await sleep(400);
    }
    // go straight down into the menu first: crossing other titles would switch menus
    const ib = await item.boundingBox();
    // (in a submenu, go across into it instead: going down would open another submenu)
    if (ib) await (sub ? moveTo(ib.x + 12, mouse[1], 250) : moveTo(mouse[0], ib.y + ib.height / 2, 250));
    if (a.close) {
      await moveToEl(item);
      await sleep(600);
      await page.keyboard.press("Escape");
      return;
    }
    return clickEl(item);
  }
  if (a.click) return clickEl(page.locator(a.click).first());
  if (a.select) return page.locator(a.select[0]).first().selectOption(a.select[1]);
  if (a.fill) {
    await clickEl(page.locator(a.fill[0]).first());
    return page.locator(a.fill[0]).first().pressSequentially(a.fill[1], { delay: 40 });
  }
  if (a.key) return page.keyboard.press(a.key);
  if (a.keyDown) return page.keyboard.down(a.keyDown);   // held until keyUp (or the end): Shift shows hover lines
  if (a.keyUp) return page.keyboard.up(a.keyUp);
  if (a.typeKeys) return page.keyboard.type(a.typeKeys, { delay: 70 });
  if (a.hoverNode) {
    const [x, y] = await nodeXY(a.hoverNode);
    return moveTo(x, y, 600);
  }
  if (a.hoverOutput) return moveToEl(page.locator(".cell .obj, .cell .grp", { hasText: a.hoverOutput }).last());
  if (a.rightClickOutput) {
    await moveToEl(page.locator(".cell .obj, .cell .grp", { hasText: a.rightClickOutput }).last());
    await sleep(300);
    return page.mouse.click(mouse[0], mouse[1], { button: "right" });
  }
  if (a.rightClickNode) {
    const [x, y] = await nodeXY(a.rightClickNode);
    await moveTo(x, y, 600);
    await sleep(300);
    return page.mouse.click(x, y, { button: "right" });
  }
  if (a.slide) {
    // drag a range input's thumb from its current value to a fraction of its track
    const el = page.locator(a.slide[0]).first();
    const b = await el.boundingBox();
    const f0 = await el.evaluate((i) => (Number(i.value) - Number(i.min)) / (Number(i.max) - Number(i.min) || 1));
    const y = b.y + b.height / 2, at = (f) => b.x + 8 + f * (b.width - 16);
    await moveTo(at(f0), y);
    await page.mouse.down();
    await moveTo(at(a.slide[1]), y, a.ms ?? 1600);
    await sleep(200);
    return page.mouse.up();
  }
  // [selector, text, n]: the nth match (from 0); the last one without n
  if (a.hoverText) {
    const all = page.locator(a.hoverText[0], { hasText: a.hoverText[1] });
    return moveToEl(a.hoverText[2] === undefined ? all.last() : all.nth(a.hoverText[2]));
  }
  if (a.dragNode) return drag(await nodeXY(a.dragNode[0]), await nodeXY(a.dragNode[1]), { alt: !!a.alt });
  if (a.dragIntoGroup) return drag(await nodeXY(a.dragIntoGroup), await otherGroupXY(a.dragIntoGroup), { ms: 1600 });
  if (a.zoom) {
    const b = await page.locator("#graph canvas").boundingBox();
    await moveTo(b.x + b.width / 2, b.y + b.height / 2);
    for (let i = 0; i < (a.steps ?? 12); i++) {
      await page.mouse.wheel(0, a.zoom > 0 ? -60 : 60);
      await sleep(40);
    }
    if (a.park) await moveTo(b.x + b.width + 40, b.y + b.height - 40);   // off the graph, so no tooltip covers it
    return;
  }
  throw new Error(`unknown action ${JSON.stringify(a)}`);
}

// ---- 3. record -----------------------------------------------------------------------------
// Each scene is its own clip, recorded in a fresh browser and cached in out/clips by
// what it depends on: the scene, the narration, the global settings and the commands
// of the scenes before it. Before recording, those earlier commands are replayed
// instantly, so the clip starts from the state the scene expects; the clips are then
// joined with a short crossfade. Editing one scene re-records just that scene (and
// the later ones only if its commands changed). --scenes a,b re-records named scenes
// after an app change; --fresh re-records all of them.
const XFADE = script.crossfade ?? 0.5;
const clipDir = join(outDir, "clips");
const only = new Set((opt("scenes", "") || "").split(",").filter(Boolean));
const fresh = args.includes("--fresh");

async function recordScene(browser, sc, prelude) {
  const tmp = join(outDir, "raw", sc.id);
  rmSync(tmp, { recursive: true, force: true });
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1, recordVideo: { dir: tmp, size: { width: W, height: H } }, colorScheme: script.theme === "dark" ? "dark" : "light" });
  await ctx.addInitScript(() => { try { localStorage.setItem("guess.theme", "auto"); } catch {} });
  await ctx.addInitScript(OVERLAY);
  // "storage": app settings to start with, e.g. { "guess.codeSize": "18", "guess.consoleWidth": "500" }
  if (script.storage) await ctx.addInitScript((kv) => { for (const [k, v] of Object.entries(kv)) localStorage.setItem(k, v); }, script.storage);
  page = await ctx.newPage();
  const t0 = Date.now();
  zoomed = false; outSince = -Infinity; mouse = [W / 2, H / 2];
  await page.goto(`http://localhost:${PORT}/app/`);
  await page.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
  try {
    for (const a of script.setup ?? []) await act(a);
    for (const code of prelude) await runQuick(code);
    for (const a of sc.setup ?? []) await act(a);
  } catch (e) {
    throw new Error(`scene ${sc.id}, setup: ${String(e).split("\n")[0]}`);
  }
  await sleep(800);
  console.log(`  scene ${sc.id} (${sc.audio.dur.toFixed(1)}s)`);
  const sceneT0 = Date.now();
  const start = (sceneT0 - t0) / 1000;
  // the crossfade overlaps the next scene by XFADE: keep the pause after the narration whole
  const minEnd = sceneT0 + sc.audio.dur * 1000 + (sc.pause ?? 600) + XFADE * 1000;
  for (const a of sc.actions ?? []) {
    // { at: n }: wait for sentence n (from 1) of the narration, so the screen keeps pace with the voice
    if (a.at !== undefined) {
      const t = sc.audio.starts?.[a.at - 1];
      if (t === undefined) throw new Error(`scene ${sc.id}: no sentence ${a.at}`);
      const left = sceneT0 + t * 1000 - Date.now();
      if (left > 0) await sleep(left);
      continue;
    }
    try {
      await act(a);
    } catch (e) {
      const shot = join(outDir, `failed-${sc.id}.png`);
      await page.screenshot({ path: shot });
      throw new Error(`scene ${sc.id}, action ${JSON.stringify(a)}: ${String(e).split("\n")[0]} (screenshot: ${shot})`);
    }
  }
  const left = minEnd - Date.now();
  if (left > 0) await sleep(left);
  await focus(null);
  const end = (Date.now() - t0) / 1000;
  const video = page.video();
  await ctx.close();
  return { raw: await video.path(), start, dur: end - start };
}

async function record(scenes) {
  mkdirSync(clipDir, { recursive: true });
  const glob = { W, H, theme: script.theme, storage: script.storage, setup: script.setup, zoomTyping: script.zoomTyping, zoomGap: script.zoomGap, XFADE };
  const prelude = [];
  const plan = scenes.map((sc) => {
    const key = hashOf(JSON.stringify({ glob, prelude, sc: { ...sc, audio: undefined }, audio: sc.audio.file ?? `dry:${sc.audio.dur}`, starts: sc.audio.starts }));
    const item = { sc, key, prelude: [...prelude], file: join(clipDir, `${sc.id}.mp4`), meta: join(clipDir, `${sc.id}.json`) };
    for (const a of sc.actions ?? []) if (a.run !== undefined) prelude.push(a.run);
    return item;
  });
  const stale = plan.filter((p) => fresh || only.has(p.sc.id) || !existsSync(p.file) || !existsSync(p.meta)
    || JSON.parse(readFileSync(p.meta, "utf8")).key !== p.key);
  for (const id of only) if (!scenes.some((sc) => sc.id === id)) throw new Error(`--scenes: no scene ${id}`);
  console.log(`clips: ${stale.length} to record, ${plan.length - stale.length} cached`);
  if (stale.length) {
    const server = await startServer();
    const browser = await chromium.launch({ channel: process.env.CI ? undefined : "chrome" });
    // warm up: Vite may reload the page once after pre-bundling dependencies
    const warm = await browser.newPage();
    await warm.goto(`http://localhost:${PORT}/app/`);
    await warm.locator(".console-out").getByText(/loaded 402/).first().waitFor({ timeout: 120000 });
    await warm.close();
    for (const p of stale) {
      const { raw, start, dur } = await recordScene(browser, p.sc, p.prelude);
      execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-ss", String(start), "-i", raw, "-t", String(dur), "-an",
        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "18", p.file]);
      writeFileSync(p.meta, JSON.stringify({ key: p.key, dur }));
    }
    await browser.close();
    server.kill();
  }
  rmSync(join(outDir, "raw"), { recursive: true, force: true });
  // where each scene starts in the finished video: clips overlap by XFADE
  let at = 0;
  return plan.map((p, i) => {
    const { dur } = JSON.parse(readFileSync(p.meta, "utf8"));
    const t = { id: p.sc.id, start: at, end: at + dur, file: p.file };
    at += dur - XFADE;
    return t;
  });
}

// ---- 4. mix and mux ---------------------------------------------------------------------
function srtTime(s) {
  const ms = Math.round(s * 1000);
  const p = (n, w = 2) => String(n).padStart(w, "0");
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`;
}

// Captions: each scene's narration in short cues (at most two lines of ~42
// characters, broken at sentences, then clauses, then words). A cue's time is
// its share of the scene's characters, snapped to the nearest pause that
// ffmpeg hears in the narration, so cues change where the voice breathes.
const LINE = 42, CUE = 2 * LINE;

function splitCues(text) {
  const sentences = text.match(/[^.!?]+[.!?]+["')]*\s*|[^.!?]+$/g) ?? [text];
  const cues = [];
  // a clause too long for one cue: split it in two at the best break, repeatedly
  const pushWords = (part) => {
    if (fits(part)) { cues.push(part); return; }
    const [x, y] = bestBreak(part, Infinity);
    pushWords(x);
    pushWords(y);
  };
  for (const sen of sentences.map((x) => x.trim()).filter(Boolean)) {
    if (fits(sen)) { cues.push(sen); continue; }
    // clauses: after , ; : — keeping the punctuation; merge small ones back up to CUE
    const clauses = sen.split(/(?<=[,;:—])\s+/);
    let cur = "";
    for (const c of clauses) {
      if (cur && !fits(cur + " " + c)) { cues.push(cur); cur = ""; }
      if (!fits(c)) { pushWords(c); continue; }
      cur = cur ? cur + " " + c : c;
    }
    if (cur) cues.push(cur);
  }
  // fold a dangling short cue into its neighbor when they fit together
  for (let i = cues.length - 1; i > 0; i--) {
    if (cues[i].length < 16 && fits(cues[i - 1] + " " + cues[i])) cues.splice(i - 1, 2, cues[i - 1] + " " + cues[i]);
  }
  return cues.map(twoLines);
}

// words a line or cue should not end on ("… with a / frequency")
const WEAK = new Set("a an the of to in on at by for with and or but so that which who over one two its their our we".split(" "));

/** Split text in two at the best word boundary: balanced, after punctuation if
 *  possible, never after a weak word; each half at most `max` long if it can be. */
function bestBreak(text, max) {
  const words = text.split(" ");
  let best = [text, ""], score = Infinity;
  for (let k = 1; k < words.length; k++) {
    const a = words.slice(0, k).join(" "), b = words.slice(k).join(" ");
    const last = words[k - 1].toLowerCase().replace(/[^a-z]/g, "");
    let sc = Math.abs(a.length - b.length);
    if (/[,;:—.]$/.test(a)) sc -= 12;
    if (WEAK.has(last)) sc += 25;
    if (Math.max(a.length, b.length) > max) sc += 100;
    if (sc < score) { score = sc; best = [a, b]; }
  }
  return best;
}

/** Does the text make a good cue: one line, or two lines of at most LINE
 *  characters that don't break after a weak word? */
function fits(text) {
  if (text.length <= LINE) return true;
  if (text.length > CUE) return false;
  const [a, b] = bestBreak(text, LINE);
  return a.length <= LINE && b.length <= LINE && !WEAK.has(a.split(" ").pop().toLowerCase().replace(/[^a-z]/g, ""));
}

/** Break a cue into at most two balanced lines. */
function twoLines(cue) {
  if (cue.length <= LINE) return cue;
  return bestBreak(cue, LINE).join("\n");
}

/** Midpoints of the pauses in an audio file (seconds). */
function pauses(file) {
  if (!file) return [];
  const r = spawnSync("ffmpeg", ["-hide_banner", "-i", file, "-af", "silencedetect=noise=-32dB:d=0.12", "-f", "null", "-"], { encoding: "utf8" });
  const out = [];
  let start = null;
  for (const line of (r.stderr || "").split("\n")) {
    const a = /silence_start: ([\d.]+)/.exec(line), b = /silence_end: ([\d.]+)/.exec(line);
    if (a) start = Number(a[1]);
    if (b && start !== null) { out.push((start + Number(b[1])) / 2); start = null; }
  }
  return out;
}

function sceneCues(sc) {
  const cues = splitCues(sc.narration);
  const dur = sc.audio.dur;
  const total = cues.reduce((s, c) => s + c.length, 0);
  const gaps = pauses(sc.audio.file);
  const bounds = [0];
  let acc = 0;
  for (let i = 0; i < cues.length - 1; i++) {
    acc += cues[i].length;
    let t = (acc / total) * dur;
    const near = gaps.filter((g) => Math.abs(g - t) < 0.9 && g > bounds[bounds.length - 1] + 0.6);
    if (near.length) t = near.reduce((a, b) => (Math.abs(b - t) < Math.abs(a - t) ? b : a));
    bounds.push(Math.max(t, bounds[bounds.length - 1] + 0.6));
  }
  bounds.push(dur);
  return cues.map((text, i) => ({ start: bounds[i], end: bounds[i + 1], text }));
}

function writeCaptions(out, times, scenes, trim) {
  const cues = [];
  scenes.forEach((sc, i) => {
    const t0 = times[i].start - trim;
    const last = Math.min(times[i].end, times[i].start + sc.audio.dur + 0.3) - trim;
    const sc_ = sceneCues(sc);
    sc_.forEach((c, k) => cues.push({ start: t0 + c.start, end: k === sc_.length - 1 ? last : t0 + c.end, text: c.text }));
  });
  const srt = cues.map((c, k) => `${k + 1}\n${srtTime(c.start)} --> ${srtTime(c.end)}\n${c.text}\n`).join("\n");
  writeFileSync(out.replace(/\.mp4$/, ".srt"), srt);
}

function mux(times, scenes) {
  const out = join(outDir, script.output || "guess-demo.mp4");
  const inputs = times.flatMap((t) => ["-i", t.file]);
  const filters = [];
  let v = "[0:v]";
  for (let i = 1; i < times.length; i++) {
    filters.push(`${v}[${i}:v]xfade=transition=fade:duration=${XFADE}:offset=${times[i].start.toFixed(3)}[v${i}]`);
    v = `[v${i}]`;
  }
  // narration: each scene's audio placed at its scene's start
  const audio = [];
  scenes.forEach((sc, i) => {
    if (!sc.audio.file) return;
    inputs.push("-i", sc.audio.file);
    const ms = Math.round(times[i].start * 1000);
    audio.push(`[${inputs.length / 2 - 1}:a]adelay=${ms}|${ms}[a${i}]`);
  });
  const labels = audio.map((f) => f.slice(f.lastIndexOf("[")));
  if (labels.length) filters.push(...audio, `${labels.join("")}amix=inputs=${labels.length}:normalize=0:dropout_transition=0[aout]`);
  const args = ["-loglevel", "error", "-y", ...inputs];
  if (filters.length) args.push("-filter_complex", filters.join(";"));
  args.push("-map", times.length > 1 ? v : "0:v");
  if (labels.length) args.push("-map", "[aout]", "-c:a", "aac", "-b:a", "160k");
  args.push("-t", String(times[times.length - 1].end), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out);
  execFileSync("ffmpeg", args, { stdio: ["ignore", "ignore", "inherit"] });
  writeCaptions(out, times, scenes, 0);
  return out;
}

// ---- main -----------------------------------------------------------------------------
console.log(`script: ${scriptPath} (${script.scenes.length} scenes), voice ${voice}`);
const scenes = [];
for (const sc of script.scenes) scenes.push({ ...sc, audio: await narrate(sc.narration) });
const talk = scenes.reduce((s, sc) => s + sc.audio.dur + (sc.pause ?? 600) / 1000, 0);
console.log(`narration ≈ ${Math.round(talk)} s`);
if (talk > MAX_SECONDS && !args.includes("--force")) {
  throw new Error(`narration is ${Math.round(talk)} s, over the ${MAX_SECONDS} s limit: shorten the script (or --force)`);
}
if (args.includes("--captions")) {
  // rewrite the .srt for the existing video from timing.json (no recording)
  const { times, trim } = JSON.parse(readFileSync(join(outDir, "timing.json"), "utf8"));
  if (times.length !== scenes.length || times.some((t, i) => t.id !== scenes[i].id)) {
    throw new Error("script.json's scenes differ from the last recording (timing.json): run npm run demo");
  }
  const out = join(outDir, script.output || "guess-demo.mp4");
  writeCaptions(out, times, scenes, trim);
  console.log(`wrote ${out.replace(/\.mp4$/, ".srt")}`);
  process.exit(0);
}
const times = await record(scenes);
const total = times[times.length - 1].end;
const out = mux(times, scenes);
writeFileSync(join(outDir, "timing.json"), JSON.stringify({ trim: 0, times: times.map(({ file, ...t }) => t), total }, null, 1));
console.log(`\nwrote ${out} (${Math.round(total)} s) and captions ${out.replace(/\.mp4$/, ".srt")}`);
if (total > MAX_SECONDS) console.warn(`warning: the video is ${Math.round(total)} s, over ${MAX_SECONDS} s`);
