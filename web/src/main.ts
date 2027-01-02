import { Minimap } from "./minimap";
import { SETTINGS_EVENT, Tethers } from "./tethers";
import "@fontsource/jetbrains-mono/400.css";
import "./style.css";
import { Console, colorExpr, groupTip, isMarkdown, scriptCells, type Item, type LogCell } from "./console";
import type { FigureOpts, DragContext, EdgeRec, FromWorker, Info, LegendEntry, LegendRec, NodeRec, PeekInfo, TilesMsg, ToWorker } from "./protocol";
import { installCarry } from "./carry";
import { Renderer, type DragBehaviour, type DragFrame, type Hit } from "./renderer";
import { Dock, markdown } from "./dock";
import { HistoryPanel, type HistoryStep } from "./history";
import { ClusterTool, type ClusterInfo } from "./cluster";
import { Tour } from "./tour";
import { AssistantLink } from "./assistant";
import { AppChrome, regionHandles, type AppManifest } from "./app";
import { ask, choose, pickFields, showCode, showGallery, similarDialog } from "./dialog";
import { SplitView } from "./split";
import { BUILD, VERSION } from "./version";
import { icon, iconizeToolbar } from "./icons";
import { fastTips } from "./fasttips";
import { ARROWHEADS, BRUSH_FIELDS, BRUSH_TYPE, PropsPanel, SHAPES, shapeName, type Brush } from "./props";
import { loadStamps, saveStamps, STAMP_FIELDS, type Stamp } from "./stamps";
import { gif, gifIndexes, toGIF, toPDF, toPS } from "./rasterexport";
import { FONT_NOTE_EVENT, svgToPDF } from "./svgpdf";
import { arrange, legendBlock, legendMark, SIZE as LEGEND_TEXT, type LegendSide } from "./legendsvg";
import { isZip, makeZip, uniqueName } from "./zip";
import { HelpPanel, loadRecipes, reflowDoc, type HelpIndex } from "./help";
import { Palette, type PaletteItem } from "./palette";
import { DataTable, type QueryResult, type TableData } from "./table";
import { TimelineBar, type TimelineInfo } from "./timeline";
import { MessageBar } from "./msgbar";
import { openSettings, setSettingsHost } from "./settings";
import { askForCode } from "./aiask";
import { keyStatus, provider as llmProvider, setSettings as setLLMSettings, getSettings as getLLMSettings } from "./llm";
import { ExcentricLens, FisheyeLens } from "./lens";
import { FilterPanel, StylePanel, VarsPanel, pyLit, type FieldInfo, type PanelHost, type Workspace } from "./panels";
import * as store from "./store";
import sampleGdf from "../../gdfs/sample.gdf?raw";
// the cookbooks' datasets (and the other example graphs), deployed beside the app
// and fetched only when a recipe opens one: makeFromGDF("karate.gdf") just works
const datasetUrls = import.meta.glob(
  ["../../cookbooks/data/*.{gdf,csv,txt,md,mitab,gpml,pdb,svg,bib,json}", "../../gdfs/*.gdf", "!../../gdfs/sample.gdf"],
  { query: "?url", import: "default", eager: true },
) as Record<string, string>;

// The Python package, shipped into the worker's virtual filesystem.
const pyFiles = import.meta.glob("../../py/guess/*.py", { query: "?raw", import: "default", eager: true }) as Record<string, string>;

const $ = <T extends HTMLElement>(sel: string) => document.querySelector(sel) as T;
/** term.submit option for commands from the canvas, toolbar and menus: leave focus where it is
 *  (focusing the console would swallow Esc, Delete and L meant for the graph) */
const QUIET = { focus: false };
/** Edit-mode actions run like node drags: hidden cells, still in undo, history() and saved logs
 *  (Settings → Console → Show hidden commands shows them) */
const EDIT = { focus: false, hidden: true };

// ?load=<url> opens a graph or session file; &app=1 hides the console (applet-style deployment)
const params = new URLSearchParams(location.search);
// a shared link carries the session in the hash: #s=<gzip+base64url>[&app=1]
const hashParams = new URLSearchParams(location.hash.slice(1));
const sharedSession = hashParams.get("s");
// ?app=<manifest url> runs an app (see app.ts); ?app=1 is the older viewer mode
const appManifestUrl = params.get("app") && params.get("app") !== "1" ? params.get("app") : null;
const appMode = params.get("app") === "1" || hashParams.get("app") === "1" || !!appManifestUrl;
const loadUrl = params.get("load");
if (appMode && !appManifestUrl) document.body.classList.add("app");
if (appManifestUrl) document.body.classList.add("console-hidden");    // until the manifest says otherwise

// ---- worker plumbing ----------------------------------------------------------
const worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
let nextId = 1;
const pending = new Map<number, (v: any) => void>();
const interruptBuf = typeof SharedArrayBuffer !== "undefined" && crossOriginIsolated ? new SharedArrayBuffer(1) : undefined;

function send(msg: ToWorker) {
  worker.postMessage(msg);
}

function request<T>(build: (id: number) => ToWorker): Promise<T> {
  const id = nextId++;
  return new Promise((resolve) => {
    pending.set(id, resolve);
    send(build(id));
  });
}

// ---- UI --------------------------------------------------------------------------
const pendingMoves: number[] = [];
let themeReady: () => void = () => {};
/** an app's theme (not saved as the viewer's own choice) */
let themeChoice: ((t: "auto" | "light" | "dark") => void) | null = null;
const status = $("#status");
/** A message in the status line, also shown for a moment beside the pointer, where the eye is
 *  (the status line, at the top right, is easy to miss). Screen readers get it once, from the status. */
let pointerAt = { x: 0, y: 0 }, noticeTimer = 0;
document.addEventListener("pointermove", (ev) => (pointerAt = { x: ev.clientX, y: ev.clientY }), { passive: true });
document.addEventListener("pointerdown", (ev) => (pointerAt = { x: ev.clientX, y: ev.clientY }), { passive: true, capture: true });
function notice(text: string) {
  status.textContent = text;
  let note = document.querySelector<HTMLElement>(".pointer-note");
  if (!note) {
    note = document.body.appendChild(document.createElement("div"));
    note.className = "pointer-note";
    note.setAttribute("aria-hidden", "true");
  }
  const shown = note;
  note.textContent = text;
  note.style.left = `${Math.max(8, Math.min(pointerAt.x + 14, innerWidth - note.offsetWidth - 8))}px`;
  note.style.top = `${Math.max(8, Math.min(pointerAt.y + 18, innerHeight - note.offsetHeight - 8))}px`;
  note.classList.add("on");
  clearTimeout(noticeTimer);
  noticeTimer = window.setTimeout(() => shown.classList.remove("on"), 2800);
}
// the status line is often truncated: its title shows it whole
new MutationObserver(() => (status.title = status.textContent ?? "")).observe(status, { childList: true, characterData: true, subtree: true });
// checkable menu items keep their state in aria-pressed (set in many places): mirror it to aria-checked
{
  const CHECKABLE = "[role=menuitemcheckbox], [role=menuitemradio]";
  const mirror = (el: Element) => el.setAttribute("aria-checked", el.getAttribute("aria-pressed") === "true" ? "true" : "false");
  document.querySelectorAll(CHECKABLE).forEach(mirror);
  new MutationObserver((ms) => ms.forEach((m) => (m.target as Element).matches(CHECKABLE) && mirror(m.target as Element)))
    .observe(document.body, { attributes: true, attributeFilter: ["aria-pressed"], subtree: true });
}
const hoverStatus = $("#hover-status");
const zoomStatus = $("#zoom-status");
/** the hover tip shows a closed group (zoomGroups) */
let groupTipShown = false;
const tip = $("#tip");
const menu = $("#menu");

const renderer = new Renderer($("#graph"), {
  hover: (hit, x, y) => {
    onGraphHover(hit, x, y);
    if (sampling && sampling !== "brush") void previewSample(hit);
  },
  context: (hit, x, y) => {
    // right-clicking a selected node or edge acts on the whole selection, nodes and edges
    const inSel = hit && (hit.kind === "n" ? renderer.selection : renderer.edgeSelection).has(hit.id);
    if (inSel && renderer.selection.size + renderer.edgeSelection.size > 1) {
      openMenu(nodeEdgeItems([...renderer.selection], [...renderer.edgeSelection]), x, y);
    } else if (hit) openMenu([[hit.kind, hit.id]], x, y);
    else openCanvasMenu(x, y);
  },
  held: (pos, done) => {
    pos = fisheyeTrue(pos);
    // only while a continuous layout runs; a release only follows a hold, so a
    // plain drag is still one ordinary, undoable cell
    if (done ? !holdActive : !layoutLooping) return;
    holdActive = !done;
    holdLatest = pos;
    if (done) {
      if (holdFrame) cancelAnimationFrame(holdFrame);
      holdFrame = 0;
      send({ type: "hold", pos, done: true });
    } else if (!holdFrame) {
      holdFrame = requestAnimationFrame(() => {
        holdFrame = 0;
        send({ type: "hold", pos: holdLatest, done: false });
      });
    }
  },
  moved: (ident, x, y) => {
    // a group drag reports each node in turn; run them as one cell (one undo step).
    // The cell is hidden unless Settings → Console → Show hidden commands is on, but it is in
    // history(), saveHistory(), log() and exports like any other command.
    if (!pendingMoves.length) queueMicrotask(() => {
      const moves = pendingMoves.splice(0);
      const lines: string[] = [];
      for (let k = 0; k < moves.length; k += 3) {
        const e = nodeExpr(moves[k]);
        lines.push(`${e}.x = ${fmtNum(moves[k + 1], false)}; ${e}.y = ${fmtNum(moves[k + 2], false)}`);
      }
      // lombardiEdges(live=true): the arcs refit during the drag, in the same cell (one undo step)
      // shortcut: an edge is named by its ends, so parallel edges all get the arc; name edges by id if that matters
      for (const [id, k] of renderer.takeArcs()) {
        const e = spellItems([["e", id]]);
        if (e) lines.push(`${e}.arc = ${fmtNum((k * 180) / Math.PI, false)}`);
      }
      void term.submit(lines.join("\n"), { hidden: true });
    });
    pendingMoves.push(...fisheyeTrue([ident, x, y]));
  },
  click: (hit, shift, alt, at, mod) => {
    if (sampling) void takeSample(hit, shift);
    else if (EDIT_TOOLS.includes(tool)) void onEditClick(hit, at);
    else if (hit && tool === "select" && userClick(hit, mod ?? "")) return;
    else if (alt && hit) void insertItems([[hit.kind, hit.id]]);
    else onGraphClick(hit, shift);
  },
  selected: (ids, add) => {
    if (tool === "cluster") return clusterTool.selected(ids, !!add);
    syncSelection(ids);
    // Paint: a box or lasso paints everything it caught (one command, so one undo)
    if (tool === "paint" && ids.length) applyBrush("sel");
  },
  clickedAt: (x, y) => send({ type: "click", x, y }),
  // the snapping drags (rings, axes) work in true positions: plain drags under the fisheye
  dragBehaviour: (id, alt) => (tool === "select" && (alt || !fisheye.isActive()) ? dragBehaviour(id, alt)
    : tool === "addedge" ? dragBehaviour(id, true) : null),
  edgeEndDrag: (edge, end) => (tool === "select" ? edgeEndDrag(edge, end) : null),
  wheel: (ev) => {
    if (tool === "lens") return lens.wheel(ev);
    // Shift+wheel over a node changes k (one step per gesture burst); otherwise it zooms.
    // Shift turns a mouse wheel's deltaY into deltaX on some systems.
    if (tool !== "hood" || renderer.focused === null || !ev.shiftKey) return false;
    if (ev.timeStamp - hoodWheelAt > 150) hoodStep((ev.deltaY || ev.deltaX) < 0 ? 1 : -1);
    hoodWheelAt = ev.timeStamp;
    return true;
  },
  dragStart: () => hideTip(),
  groupHover: (g, x, y) => {
    if (g) {
      showTip(g.name, [`${g.members} node${g.members === 1 ? "" : "s"}`, "Click to zoom in · Shift+click selects them"], x, y);
      groupTipShown = true;
    } else if (groupTipShown) {
      groupTipShown = false;
      hideTip();
    }
  },
  zoomed: (z) => {
    zoomStatus.hidden = z === null;
    if (z !== null) zoomStatus.textContent = `zoom ${z < 10 ? z.toFixed(1) : Math.round(z)}×`;
  },
  hullContext: (id, x, y) => openHullMenu(id, x, y),
  hullClick: (id, shift) => {
    if (sampling) {
      void takeSample({ kind: "h", id }, shift);
      return true;
    }
    if (tool === "paint") {
      paintHull(id);
      return true;
    }
    if (tool !== "select") return false;
    // Edit mode: a click selects the shape itself (its look is in Properties); right-click → Select its nodes
    if (renderer.selectEdges) {
      if (shift) renderer.toggleHullSelected(id);
      else renderer.setSelection([], [], [id]);
      syncSelection([...renderer.selection]);
      return true;
    }
    // clicking a shape whose nodes are already selected is a background click: it clears them
    const ids = (renderer.hullRec(id)?.nodes ?? []).filter((n) => renderer.nodes.get(n)?.v);
    if (!shift && ids.length && ids.every((n) => renderer.selection.has(n))) return false;
    selectHull(id, shift);
    return true;
  },
  hullLabelMoved: (id, dx, dy) => void term.submit(`getConvexHull(${id}).labelat = (${fmtNum(dx, false)}, ${fmtNum(dy, false)})`, QUIET),
  drawingContext: (id, x, y) => openDrawingMenu(id, x, y),
  drawingMoved: (id, dx, dy) => void term.submit(`getDrawing(${id}).move(${fmtNum(dx, false)}, ${fmtNum(dy, false)})`, QUIET),
  note: (from, to, fromHit, toHit) => void writeNote(from, to, fromHit, toHit),
  dragHint: (text) => {
    status.textContent = text ?? "";
  },
  // double-clicking a collapsed group expands it
  dblclick: (hit, hull) => {
    if (hit && tool === "select" && userClick(hit, "double")) return true;
    const editing = editBtn.getAttribute("aria-pressed") === "true";
    // Edit mode: a visible label is edited where it is; a shape's nodes are selected (a click selects the shape)
    if (hit && editing && editLabel(hit.kind, hit.id)) return true;
    if (!hit && editing && hull !== undefined) {
      selectHull(hull, false);
      return true;
    }
    if (hit?.kind !== "n" || !renderer.nodes.get(hit.id)?.m) return false;
    void term.submit(`expand(${nodeExpr(hit.id)})`, QUIET);
    return true;
  },
});

/** graphevents: run the Python handler for this click, if one is set (ctrl falls back to
 *  shiftClick, which Ctrl/Cmd-clicks ran before ctrlClick existed). */
/** makeFromMathGenealogy(): ask Geneagrapher's backend over a websocket (progress in the status
 *  line) and hand its graph reply to Python (py/guess/connectors.py genealogy_loaded). A page can't
 *  set a WebSocket's User-Agent: the browser's own goes, with this page's Origin. */
function genealogy(url: string, request: unknown) {
  const ws = new WebSocket(url);
  let finished = false;
  const finish = (text: string | null, error?: string) => {
    if (finished) return;
    finished = true;
    ws.close();
    status.textContent = "";
    if (text !== null) send({ type: "genealogy", text });
    else term.error(`makeFromMathGenealogy: ${error}`);
  };
  ws.onopen = () => ws.send(JSON.stringify(request));
  ws.onmessage = (ev) => {
    const text = String(ev.data);
    let m: { kind?: string; payload?: { queued?: number; fetching?: number; done?: number } };
    try {
      m = JSON.parse(text);
    } catch {
      return finish(null, "the Geneagrapher server sent something that isn't JSON");
    }
    if (m.kind !== "progress") return finish(text);     // the graph, or an error Python reports
    const p = m.payload ?? {};
    status.textContent = `Mathematics Genealogy Project: ${p.done ?? 0} people fetched, ${(p.queued ?? 0) + (p.fetching ?? 0)} to go`;
  };
  ws.onerror = () => finish(null, "the Geneagrapher server is unavailable (try again later, or load a file saved by geneagrapher -f json)");
  ws.onclose = () => finish(null, "the Geneagrapher server closed the connection before sending the graph");
}

function userClick(hit: NonNullable<Hit>, mod: string): boolean {
  const what = hit.kind === "n" ? "Node" : "Edge";
  const names = mod === "double" ? [`doubleClick${what}`] : mod ? [`${mod}Click${what}`, ...(mod === "ctrl" ? [`shiftClick${what}`] : [])] : [`click${what}`];
  const name = names.find((n) => graphEvents.has(n));
  if (name) uiEvent("graph", name, [hit.kind, hit.id]);
  return !!name;
}

/** Tell Python about a selection made on the display (bound to `sel`). */
function syncSelection(ids: number[]) {
  const edges = [...renderer.edgeSelection];
  term.selectionChanged();
  send({ type: "select", nodes: ids, edges });
  dataTable.setSelection(ids, [...new Set([...edgesAmong(ids), ...edges])]);
  const hulls = renderer.hullSelection.size;
  const what = [ids.length && `${ids.length} node${ids.length === 1 ? "" : "s"}`, edges.length && `${edges.length} edge${edges.length === 1 ? "" : "s"}`,
    hulls && `${hulls} shape${hulls === 1 ? "" : "s"}`].filter(Boolean).join(", ");
  status.textContent = what ? `${edges.length || hulls ? what : ids.length} selected${ids.length || edges.length ? " — sel in the console" : ""}` : "";
  if (side === "props") void propsPanel.show();
}

// ---- click tools (Gephi's toolbar: neighborhood highlight, shortest path, heat map, painter) ----
type Tool = "select" | "path" | "heat" | "paint" | "lens" | "cluster" | "hood" | "note" | "addnode" | "addedge" | "erase";
const EDIT_TOOLS: Tool[] = ["addnode", "addedge", "erase"];
let tool: Tool = "select";
/** the Neighborhood tool's k (hops), 1–4 */
let hoodK = 1;
const HOOD_HELP = "Neighborhood: point at a node to fade all but what is within k hops · +/− or Shift+wheel over a node: k · click selects it · Esc: back to Select";
function hoodShow(id: number | null) {
  renderer.setFocus(id, hoodK);
  status.textContent = id === null ? HOOD_HELP : `${renderer.nodes.get(id)?.name ?? ""}: neighborhood within k = ${hoodK} (+/− or Shift+wheel)`;
}
function hoodStep(d: number) {
  const k = Math.max(1, Math.min(4, hoodK + d));
  if (k === hoodK) return;
  hoodK = k;
  hoodShow(renderer.focused);
}
let hoodWheelAt = 0;
let pathStart: number | null = null;
const PY_KEYWORDS = new Set(["False", "None", "True", "and", "as", "assert", "async", "await", "break", "class", "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield"]);

/** Gython that refers to a node: its name when that is a plain identifier. */
function nodeExpr(id: number): string {
  const name = renderer.nodes.get(id)?.name ?? "";
  return /^[A-Za-z_]\w*$/.test(name) && !PY_KEYWORDS.has(name) ? name : `g.getNodeByName(${JSON.stringify(name)})`;
}

function setTool(t: Tool) {
  if (t === "cluster" && tool !== "cluster") {
    void startClustering();
    return;
  }
  if (tool === "cluster" && t !== "cluster") clusterTool.stop();
  tool = t;
  pathStart = null;
  renderer.setFocus(null);
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.setAttribute("aria-pressed", String(b.dataset.tool === t));
  $("#graph").dataset.tool = t;
  status.textContent = { select: "", path: "Path: click the first node", heat: "Heat map: click a node", paint: "Brush: click nodes or edges (shift-click a node: with neighbors; shift-drag a box or Alt-drag a lasso: all inside) · its fields are in Properties",
    lens: "Lens: point at nodes to list them · wheel resizes · Shift+wheel scrolls · click pins it, then select or filter · L or Esc: back to Select",
    cluster: "Cluster: lasso nodes to label them · Esc or Done: back to Select", hood: HOOD_HELP,
    note: "Note: click to write a note (on a node: pinned to it) · drag to draw an arrow, its note at the start · Esc: back to Select",
    addnode: "Add node: click empty canvas · Esc: back to Select",
    addedge: "Add edge: drag from node to node, or click one then another · Esc: back to Select",
    erase: "Delete: click a node or edge · Delete key removes the selection · Esc: back to Select" }[t];
  lens.setActive(t === "lens");
  // the Brush's settings are in the Properties panel (after the module has loaded: openSide is below)
  queueMicrotask(() => {
    if (t === "paint" && side !== "props") void openSide("props");
    else if (side === "props") void propsPanel.show();
  });
}

// the Cluster tool (src/cluster.ts): label clusters by hand, one lasso per cluster
const clusterTool = new ClusterTool($("#graph"), renderer, {
  info: (field) => request<ClusterInfo>((id) => ({ type: "clusterInfo", id, field })),
  run: (code) => term.submit(code, { hidden: true }),
  submit: (code) => void term.submit(code, QUIET),
  nodeName: (id) => renderer.nodes.get(id)?.name,
  hover: (ids) => highlightItems(ids ? ids.map((i) => ["n", i] as Item) : null),
  center: (ids) => renderer.center(ids),
  askField: (current) => askClusterField(current),
  done: () => setTool("select"),
});

/** A field name not in use yet: cluster, else cluster1, cluster2, … */
async function freeClusterField(base = "cluster"): Promise<string> {
  for (let i = 0; i < 1000; i++) {
    const name = i ? `${base}${i}` : base;
    const info = await request<ClusterInfo>((id) => ({ type: "clusterInfo", id, field: name }));
    if (!info.exists) return name;
  }
  return base;
}

/** Ask for the field to put cluster ids in. A new name suggests itself
 *  (cluster, or cluster1, … when that exists); choosing a field that already
 *  has values asks whether to clear it first. */
async function askClusterField(current?: string): Promise<string | null> {
  const suggestion = current ?? await freeClusterField();
  const f = await ask({ title: "Cluster by hand", label: "Field for the cluster ids (made if it doesn't exist)", value: suggestion });
  const name = f?.trim();
  if (!name) return null;
  if (!/^[A-Za-z_]\w*$/.test(name)) {
    term.note(`"${name}" can't be a field name: use letters, digits and _`);
    return null;
  }
  const info = await request<ClusterInfo>((id) => ({ type: "clusterInfo", id, field: name }));
  if (info.exists && info.labels.length && name !== current) {
    const ids = new Set(info.labels.map((l) => l[1]));
    const how = await choose({
      title: `${name} already has values`,
      note: `${info.labels.length} of ${info.total} nodes have a value in ${name} (${ids.size} different). ` +
        "Clear it and start from 1, or keep the values and add to them?",
      choices: [{ label: "Keep and add", value: "keep" }, { label: `Clear ${name}`, value: "clear" }],
    });
    if (!how) return null;
    if (how === "clear" && !(await term.submit(`g.nodes.${name} = None`))) return null;
  }
  return name;
}

async function startClustering() {
  const field = await askClusterField();
  if (!field) return;
  if (tool !== "select") setTool("select");
  tool = "cluster";
  pathStart = null;
  renderer.setFocus(null);
  lens.setActive(false);
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) b.setAttribute("aria-pressed", String(b.dataset.tool === "cluster"));
  $("#graph").dataset.tool = "cluster";
  status.textContent = "Cluster: lasso nodes to label them · Esc or Done: back to Select";
  if (renderer.selection.size) {
    renderer.setSelection([]);
    syncSelection([]);
  }
  await clusterTool.start(field);
}

// excentric labeling lens (src/lens.ts): a click tool that lists and selects the nodes under it
const lens = new ExcentricLens($("#graph"), renderer, {
  select: (ids, add) => {
    const next = add ? [...new Set([...renderer.selection, ...ids])] : ids;
    renderer.setSelection(next);
    syncSelection([...renderer.selection]);
  },
  toggle: (id) => syncSelection(renderer.toggleSelected(id)),
  zoomTo: (id) => renderer.center([id]),
});
// graphical fisheye (src/lens.ts): display-only distortion around the pointer, with any tool
const fisheye = new FisheyeLens($("#graph"), renderer);
/** Dragged positions [id, x, y, …] as displayed under the fisheye to true ones. */
function fisheyeTrue(pos: number[]): number[] {
  if (!fisheye.isActive()) return pos;
  const out = pos.slice();
  for (let k = 0; k + 2 < out.length; k += 3) [out[k + 1], out[k + 2]] = fisheye.toTrue(out[k], out[k + 1], out[k + 2]);
  return out;
}
// the View menu item and the toolbar toggle both run the command, so it shows in the console
for (const b of document.querySelectorAll("#fisheye, #fisheye-tool"))
  b.addEventListener("click", () => void term.submit(`fisheyeLens(${fisheye.isActive() ? "false" : "true"})`, QUIET));
const lensLoop = () => {
  lens.tick();
  requestAnimationFrame(lensLoop);
};
requestAnimationFrame(lensLoop);

iconizeToolbar();
fastTips();
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-tool]")) {
  // the active Lens or Neighborhood button switches back to Select
  b.addEventListener("click", () => setTool((b.dataset.tool === "lens" || b.dataset.tool === "hood") && tool === b.dataset.tool ? "select" : b.dataset.tool as Tool));
}
// The console collapses to a strip (View → Console, Ctrl+`, the divider's button); Edit mode collapses it
function collapseConsole(on: boolean) {
  document.body.classList.toggle("console-collapsed", on);
  $("#btn-console").setAttribute("aria-pressed", String(!on));
  if (!on) requestAnimationFrame(() => term.focus());
}
const consoleCollapsed = () => document.body.classList.contains("console-collapsed");
$("#console-collapse").addEventListener("pointerdown", (ev) => ev.stopPropagation());   // not a divider drag
$("#console-collapse").addEventListener("click", () => collapseConsole(true));
$("#console-expand").addEventListener("click", () => collapseConsole(false));
$("#btn-console").addEventListener("click", () => collapseConsole(!consoleCollapsed()));
document.addEventListener("keydown", (ev) => {
  if (ev.key === "`" && ev.ctrlKey && !ev.metaKey && !ev.altKey && !appMode) {   // an app's own Ctrl+` shows/hides its console
    ev.preventDefault();
    collapseConsole(!consoleCollapsed());
  }
});
let collapsedBeforeEdit = false;

// Edit: shows the edit tools; off, back to Select. Apps bring their own tools.
const editBtn = $<HTMLButtonElement>("#edit-mode");
editBtn.hidden = appMode;
editBtn.addEventListener("click", () => {
  const on = editBtn.getAttribute("aria-pressed") !== "true";
  editBtn.setAttribute("aria-pressed", String(on));
  $("#edit-tools").hidden = !on;
  renderer.selectEdges = on;
  // the console makes room for editing, and comes back as it was
  if (on) collapsedBeforeEdit = consoleCollapsed();
  collapseConsole(on || collapsedBeforeEdit);
  if (!on && (renderer.edgeSelection.size || renderer.hullSelection.size)) {   // selected edges and shapes belong to Edit mode
    renderer.setSelection([...renderer.selection]);
    syncSelection([...renderer.selection]);
  }
  // a graph whose edges are all directed draws directed edges to start with
  const es = [...renderer.edges.values()];
  if (on) setEdgeKind(es.length > 0 && es.every((e) => e.d) ? "directed" : "undirected");
  else edgeFlyout(false);
  if (!on && (EDIT_TOOLS.includes(tool) || tool === "paint" || tool === "note" || tool === "cluster")) setTool("select");
});
// while editing: V N E D pick a tool, Delete/Backspace removes the selection, Cmd/Ctrl+A selects all
document.addEventListener("keydown", (ev) => {
  if (editBtn.getAttribute("aria-pressed") !== "true" || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select, [contenteditable=true], dialog, #console")) return;
  const k = ev.key.toLowerCase();
  if ((ev.metaKey || ev.ctrlKey) && k === "a") {
    ev.preventDefault();
    void term.submit("select(g.nodes)", EDIT);
    return;
  }
  if ((k === "f2" || k === "enter") && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
    const one: [ "n" | "e", number][] = [...[...renderer.selection].map((i) => ["n", i] as ["n", number]), ...[...renderer.edgeSelection].map((i) => ["e", i] as ["e", number])];
    if (one.length === 1) {
      ev.preventDefault();
      if (!editLabel(...one[0])) status.textContent = "Its label isn't showing: edit it in Properties (P)";
    }
    return;
  }
  if (k === "s" && !ev.metaKey && !ev.ctrlKey && !ev.altKey && !ev.shiftKey) {
    ev.preventDefault();
    void selectSimilar();
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && k === "d") {
    ev.preventDefault();
    void duplicateSelection();
    return;
  }
  if ((ev.metaKey || ev.ctrlKey) && k === "g") {
    ev.preventDefault();
    void newCluster();
    return;
  }
  if (ev.metaKey || ev.ctrlKey) return;
  if (ev.key === "?") {   // every Edit mode key and gesture: the gestures guide's Editing section
    ev.preventDefault();
    void openSide("help", "gestures:editkeys");
    return;
  }
  if (k === "e" && ev.shiftKey) {   // Shift+E: the next kind of edge
    ev.preventDefault();
    setEdgeKind(EDGE_KINDS[(EDGE_KINDS.indexOf(edgeKind) + 1) % EDGE_KINDS.length]);
    setTool("addedge");
    return;
  }
  if (k === "p" && !ev.shiftKey && !ev.altKey) {
    ev.preventDefault();
    void openSide(side === "props" ? null : "props");
    return;
  }
  const pick = ({ v: "select", n: "addnode", e: "addedge", d: "erase", b: "paint", t: "note", c: "cluster" } as Record<string, Tool>)[k];
  if (pick) {
    ev.preventDefault();
    setTool(pick);
  }   // Delete/Backspace: the global handler (deleteSelection) removes nodes and edges
});
// L switches between plain selection and the excentric lens (outside text fields)
document.addEventListener("keydown", (ev) => {
  if (ev.key.toLowerCase() !== "l" || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select, [contenteditable=true], dialog")) return;
  ev.preventDefault();
  setTool(tool === "lens" ? "select" : "lens");
});
// +/− change the Neighborhood tool's k (outside text fields)
document.addEventListener("keydown", (ev) => {
  const d = { "+": 1, "=": 1, "-": -1, "_": -1 }[ev.key];
  if (tool !== "hood" || !d || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select, [contenteditable=true], dialog")) return;
  ev.preventDefault();
  hoodStep(d);
});

// ---- the Edit tools (docs/archive/EDITOR_PLAN.md): every edit is a Gython command, one undo step ----
/** names handed out but maybe not drawn yet (clicks can come faster than the commands run) */
const givenNames = new Set<string>();
/** The next free name n0, n1, … */
function freeNodeName(): string {
  const names = new Set([...renderer.nodes.values()].map((n) => n.name));
  let i = renderer.nodes.size;
  while (names.has(`n${i}`) || givenNames.has(`n${i}`)) i++;
  givenNames.add(`n${i}`);
  return `n${i}`;
}

// ---- stamps (stamps.ts): saved looks, picked in Properties for the selection and for new items ----
let stamps: Stamp[] = loadStamps();
/** the stamp new nodes / edges take (an index into stamps), or null: the last one edited */
const stampFor: { n: number | null; e: number | null } = { n: null, e: null };

async function saveStamp(kind: "n" | "e", id: number) {
  const data = await request<TableData>((rid) => ({ type: "query", id: rid, what: "table", kind, ids: [id] }));
  const row = data.rows[0];
  if (!row) return;
  const look: Stamp["look"] = {};
  for (const f of STAMP_FIELDS[kind]) {
    const i = data.fields.findIndex((x) => x.name === f);
    if (i < 0) continue;
    let v = row[i + 2];
    const rgb = /color$/.test(f) && typeof v === "string" ? /^(\d+),(\d+),(\d+),255$/.exec(v) : null;   // opaque: as #rrggbb
    if (rgb) v = "#" + rgb.slice(1, 4).map((x) => Number(x).toString(16).padStart(2, "0")).join("");
    look[f] = [v, data.fields[i].type];
  }
  stamps.push({ kind, look });
  saveStamps(stamps);
  stampFor[kind] = stamps.length - 1;
  notice(`Saved as a stamp: new ${kind === "n" ? "nodes" : "edges"} take it; Properties → Stamps to pick another`);
  if (side === "props") void propsPanel.show();
}

/** Gython giving expr the stamp's look. */
const stampCode = (expr: string, s: Stamp) => Object.entries(s.look)
  .map(([f, [v, type]]) => `${expr}.${f} = ${v === null || v === undefined ? "None" : fieldLit(f, String(v), type)}`).join("; ");

/** Properties → Stamps: the stamp (or null: last edited) for new items of its kind, and on the selected ones of that kind. */
function useStamp(kind: "n" | "e", i: number | null) {
  stampFor[kind] = i;
  const ids = [...(kind === "n" ? renderer.selection : renderer.edgeSelection)];
  const s = i === null ? null : stamps[i];
  if (s && ids.length) {
    noteEdited(kind === "n" ? ids : [], kind === "e" ? ids : []);
    void term.submit(stampCode(editTarget(ids.map((x) => [kind, x] as Item))!, s), EDIT);
  } else notice(s ? `New ${kind === "n" ? "nodes" : "edges"} take this stamp` : `New ${kind === "n" ? "nodes" : "edges"} take the look of the last one edited`);
  if (side === "props") void propsPanel.show();
}

function removeStamp(i: number) {
  stamps.splice(i, 1);
  saveStamps(stamps);
  for (const k of ["n", "e"] as const) {
    const cur = stampFor[k];
    if (cur === i) stampFor[k] = null;
    else if (cur !== null && cur > i) stampFor[k] = cur - 1;
  }
  if (side === "props") void propsPanel.show();
}

/** addNode for Add node: centered on (x, y) (x, y are the top-left corner), in the chosen stamp's look or the last node edited's. */
function newNodeCode(v: string, x: number, y: number): string {
  const st = stampFor.n !== null ? stamps[stampFor.n] : null;
  const look = st ? `${stampCode(v, st)}; ` : lookNode !== null && renderer.nodes.has(lookNode) ? `styleLike(${v}, ${nodeExpr(lookNode)}); ` : "";
  return `addNode("${v}", x=${fmtNum(x, false)}, y=${fmtNum(y, false)}); ${look}${v}.x -= ${v}.width / 2; ${v}.y -= ${v}.height / 2`;
}

async function onEditClick(hit: Hit, at?: { x: number; y: number }) {
  if (tool === "addnode") {
    if (hit || !at) return;
    const v = freeNodeName();
    await term.submit(`${newNodeCode(v, at.x, at.y)}; select(${v})`, EDIT);
    givenNames.delete(v);
  } else if (tool === "addedge") {
    if (hit?.kind !== "n") return;
    if (pathStart === null || pathStart === hit.id) {
      pathStart = hit.id;
      renderer.setFocus(hit.id);
      status.textContent = `Edge from ${renderer.nodes.get(hit.id)?.name}: click the other end · Esc: cancel`;
      return;
    }
    const from = pathStart;
    pathStart = hit.id;   // the next edge starts here, so a path can be chained
    renderer.setFocus(hit.id);
    status.textContent = `Edge from ${renderer.nodes.get(hit.id)?.name}: click the next node · Esc: stop`;
    await term.submit(edgeCommand(nodeExpr(from), nodeExpr(hit.id)), EDIT);
  } else if (tool === "erase" && hit) {
    await removeItems([[hit.kind, hit.id]]);
  }
}

// Add edge's kinds, chosen in its flyout (hold or right-click the button, → on it) or cycled with Shift+E
type EdgeKind = "undirected" | "directed" | "bidirected";
const EDGE_KINDS: EdgeKind[] = ["undirected", "directed", "bidirected"];
const EDGE_ICON: Record<EdgeKind, string> = { undirected: "addedge", directed: "adddirected", bidirected: "addbidirected" };
const EDGE_LABEL: Record<EdgeKind, string> = { undirected: "Add edge", directed: "Add directed edge", bidirected: "Add bidirected edge" };
let edgeKind: EdgeKind = "undirected";
const edgeBtn = $<HTMLButtonElement>('#edit-tools [data-tool="addedge"]');
const edgeFly = $<HTMLElement>("#edit-tools .tool-flyout");
for (const sp of edgeFly.querySelectorAll<HTMLElement>(".fly-icon")) sp.append(icon(sp.dataset.icon!, 18)!);
function setEdgeKind(k: EdgeKind) {
  edgeKind = k;
  for (const b of edgeFly.querySelectorAll<HTMLButtonElement>("[data-edge-kind]")) b.setAttribute("aria-pressed", String(b.dataset.edgeKind === k));
  edgeBtn.querySelector(".ticon")?.replaceWith(icon(EDGE_ICON[k])!);
  const lbl = edgeBtn.querySelector(".tool-label");
  if (lbl) lbl.textContent = EDGE_LABEL[k];
  edgeBtn.setAttribute("aria-label", EDGE_LABEL[k]);
}
function edgeFlyout(open: boolean) {
  edgeFly.hidden = !open;
  edgeBtn.setAttribute("aria-expanded", String(open));
  if (open) edgeFly.querySelector<HTMLButtonElement>('[aria-pressed="true"]')?.focus();
}
let edgeHold = 0;
edgeBtn.addEventListener("pointerdown", () => (edgeHold = window.setTimeout(() => edgeFlyout(true), 400)));
for (const t of ["pointerup", "pointerleave"]) edgeBtn.addEventListener(t, () => clearTimeout(edgeHold));
edgeBtn.addEventListener("contextmenu", (ev) => { ev.preventDefault(); edgeFlyout(true); });
edgeBtn.addEventListener("keydown", (ev) => { if (ev.key === "ArrowRight") { ev.preventDefault(); edgeFlyout(true); } });
edgeFly.addEventListener("click", (ev) => {
  const b = (ev.target as HTMLElement).closest<HTMLButtonElement>("[data-edge-kind]");
  if (!b) return;
  setEdgeKind(b.dataset.edgeKind as EdgeKind);
  setTool("addedge");
  edgeFlyout(false);
  edgeBtn.focus();
});
edgeFly.addEventListener("keydown", (ev) => {
  const items = [...edgeFly.querySelectorAll<HTMLButtonElement>("[data-edge-kind]")];
  const i = items.indexOf(document.activeElement as HTMLButtonElement);
  if (ev.key === "Escape" || ev.key === "ArrowLeft") { ev.preventDefault(); ev.stopPropagation(); edgeFlyout(false); edgeBtn.focus(); }
  else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); items[(i + (ev.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus(); }
});
document.addEventListener("pointerdown", (ev) => {
  if (!edgeFly.hidden && !edgeFly.contains(ev.target as Node) && ev.target !== edgeBtn && !edgeBtn.contains(ev.target as Node)) edgeFlyout(false);
});
/** the Gython for an edge drawn with Add edge, by its kind; a bidirected edge is a pair of directed ones (one cell, one undo) */
const edgeCommand = (a: string, b: string) => {
  const st = stampFor.e !== null ? stamps[stampFor.e] : null;
  if (st) {   // the chosen stamp: the new edge (or pair) in a variable, then its look
    const add = tool !== "addedge" || edgeKind === "undirected" ? `addEdge(${a}, ${b})`
      : edgeKind === "directed" ? `addDirectedEdge(${a}, ${b})` : `(addDirectedEdge(${a}, ${b}), addDirectedEdge(${b}, ${a}))`;
    return `_stamped = ${add}; ${stampCode("_stamped", st)}`;
  }
  const look = lookEdge !== null && renderer.edges.has(lookEdge) ? edgeExpr(lookEdge) : null;
  const add = tool !== "addedge" || edgeKind === "undirected" ? `addEdge(${a}, ${b})`
    : edgeKind === "directed" ? `addDirectedEdge(${a}, ${b})` : look ? `[addDirectedEdge(${a}, ${b}), addDirectedEdge(${b}, ${a})]`
    : `addDirectedEdge(${a}, ${b}); addDirectedEdge(${b}, ${a})`;
  return look ? `styleLike(${add}, ${look})` : add;
};

/** remove(...) the items, clearing them from the selection. */
async function removeItems(items: Item[]) {
  const expr = editTarget(items);
  if (!expr) return;
  const sel = items.some((i) => i[0] === "n" && renderer.selection.has(i[1]));
  const ok = await term.submit(`remove(${expr})`, EDIT);
  if (ok && sel) {
    renderer.setSelection([]);
    syncSelection([]);
  }
}

function onGraphClick(hit: Hit, shift: boolean) {
  if (tool === "hood") {
    if (hit?.kind === "n") void term.submit(`select(egoNetwork(${nodeExpr(hit.id)}, ${hoodK}))`, QUIET);
    return;
  }
  if (tool === "lens") {
    lens.click();
    return;
  }
  if (tool === "cluster") {
    if (hit?.kind === "n") clusterTool.click(hit.id);
    return;
  }
  if (tool === "paint") {
    if (!hit) return;
    const expr = hit.kind === "e" ? edgeExpr(hit.id) : shift ? `egoNetwork(${nodeExpr(hit.id)}, 1)` : nodeExpr(hit.id);
    if (applyBrush(expr)) noteEdited(hit.kind === "n" ? [hit.id] : [], hit.kind === "e" ? [hit.id] : []);
    return;
  }
  if (tool !== "select") {
    if (hit?.kind !== "n") return;
    const c = pathColor === "#ffa500" ? "orange" : JSON.stringify(pathColor);   // Settings → Tools
    if (tool === "path") {
      if (pathStart === null || pathStart === hit.id) {
        pathStart = hit.id;
        renderer.setFocus(hit.id);
        status.textContent = `Path from ${renderer.nodes.get(hit.id)?.name}: click the target node`;
      } else {
        const from = pathStart;
        pathStart = null;
        renderer.setFocus(null);
        status.textContent = "Path: click the first node";
        term.submit(`shortestPath(${nodeExpr(from)}, ${nodeExpr(hit.id)}).color = ${c}`, QUIET);
      }
    } else if (tool === "heat") {
      term.submit(`heatMap(${nodeExpr(hit.id)})`, QUIET);
    } else {
      term.submit(`paint(${nodeExpr(hit.id)}, ${c}${shift ? ", 1" : ""})`, EDIT);
    }
    return;
  }
  // multiEdges(expand="click"): a merged pair opens into a fan (and folds back)
  if (hit?.kind === "e" && !shift && renderer.toggleExpand(hit.id)) return;
  if (hit) {
    const name = `${shift ? "shiftClick" : "click"}${hit.kind === "n" ? "Node" : "Edge"}`;
    if (graphEvents.has(name)) {
      uiEvent("graph", name, [hit.kind, hit.id]);
      return;
    }
  }
  if (shift && hit?.kind === "n") {
    syncSelection(renderer.toggleSelected(hit.id));
    return;
  }
  // Edit mode: edges are selectable too (shift-click adds or removes one)
  if (renderer.selectEdges && hit?.kind === "e") {
    if (shift) renderer.toggleEdgeSelected(hit.id);
    else renderer.setSelection([], [hit.id]);
    syncSelection([...renderer.selection]);
    return;
  }
  // a plain click on a node selects just it (and focuses it, below)
  if (hit?.kind === "n" && !(renderer.selection.size === 1 && renderer.selection.has(hit.id))) {
    renderer.setSelection([hit.id]);
    syncSelection([hit.id]);
  }
  if (!hit && (renderer.selection.size || renderer.edgeSelection.size || renderer.hullSelection.size)) {
    renderer.setSelection([]);
    syncSelection([]);
  }
  if (!defaultHighlight) return;
  // clicking a node keeps its neighborhood bright and dims the rest; click it again or the background to clear
  if (hit?.kind === "n") renderer.setFocus(renderer.focused === hit.id ? null : hit.id);
  else if (!hit) renderer.setFocus(null);
}

// ---- Python-defined UI: panels, charts, timers, graph events ------------------------
const graphEvents = new Set<string>();
let defaultHighlight = true;
let defaultEdgeHighlight = true;
/** context-menu entries added from Python (NodeEditorPopup.addItem) */
let customMenuItems: { id: string; label: string; scope: "n" | "e" | "ne" }[] = [];
const timers = new Map<string, number>();
const timerBusy = new Set<string>();

async function uiEvent(target: string, name: string, value: unknown): Promise<unknown> {
  const r = await request((id) => ({ type: "event", id, target, name, value: JSON.stringify(value ?? null) }));
  scheduleAutosave();
  return r;
}

/** The state browser (stateGallery) follows the saved states: drawn again when they change. */
let shownStates = "";
async function refreshStateBrowser() {
  // the tiles come only when the states changed (saved again, renamed, deleted, undone) since shownStates
  const r = await request<{ sig: string; tiles?: TilesMsg["tiles"] }>((id) => ({ type: "query", id, what: "stateGallery", kind: shownStates }));
  shownStates = r.sig;
  if (r.tiles) dock.retile("tiles:states", r.tiles);
}

/** A saved session (.guess) carries the console's log, to show again when it's opened (not an app's). */
function withConsoleLog(text: string): string {
  try {
    const d = JSON.parse(text);
    if (d && typeof d === "object" && !d.app) return JSON.stringify({ ...d, console: term.sessionLog() });
  } catch { /* not JSON: leave it */ }
  return text;
}

// ---- autosave (IndexedDB) -------------------------------------------------------------
let logTimer = 0;
// Every window of this browser autosaves to the same slot, so the last to save wins: say so when
// another window is open or has saved since this one, and let this window stop autosaving.
const windowId = Math.random().toString(36).slice(2);
const savedByAtStart = store.get<string>("autosaveBy");   // who wrote the autosave this window may restore
let savedBy: string | undefined | null = null;              // null: not read yet
let autosaveOff = sessionStorage.getItem("guess.autosaveOff") === "1";   // this tab only, kept across reloads
let sharedWarned = false;
let sharedNote: HTMLElement | null = null;   // moved below the restored console once the autosave loads
function warnShared(why: string) {
  if (sharedWarned || autosaveOff || appMode) return;
  sharedWarned = true;
  const d = sharedNote = term.note(`${why} Every GUESS window in this browser autosaves to the same place, so only the last one to save is kept. ` +
                      "Save session (File menu) keeps this window's work in a file. ");
  const b = d.appendChild(document.createElement("button"));
  b.type = "button";
  b.className = "note-action";
  b.textContent = "Stop autosaving in this window";
  b.onclick = () => {
    autosaveOff = true;
    sessionStorage.setItem("guess.autosaveOff", "1");
    clearTimeout(saveTimer);
    clearTimeout(logTimer);
    b.replaceWith("Autosave is off in this window (until it's closed); the other window's autosave is left alone.");
  };
}
const peers = typeof BroadcastChannel === "function" ? new BroadcastChannel("guess-windows") : null;
const others = new Set<string>();   // the other windows open now, by id
if (peers && !appMode) {
  peers.onmessage = (ev) => {
    const { t, id } = ev.data as { t: string; id: string };
    if (t === "bye") {
      others.delete(id);
      // the last other window closed: this window's autosave is the only one again
      if (!others.size && sharedNote && !autosaveOff) {
        sharedNote.remove();
        sharedNote = null;
        sharedWarned = false;
      }
      return;
    }
    others.add(id);
    if (t === "hello") peers.postMessage({ t: "here", id: windowId });
    warnShared("GUESS is open in another window or tab.");
  };
  peers.postMessage({ t: "hello", id: windowId });
  addEventListener("pagehide", () => peers.postMessage({ t: "bye", id: windowId }));
}
/** The console's log, kept beside the autosaved graph (after each run, a moment later). */
function scheduleLogSave() {
  if (appMode || wiping || !started || autosaveOff) return;
  clearTimeout(logTimer);
  logTimer = window.setTimeout(() => void store.set("autosaveLog", term.sessionLog()), 2000);
}
let saveTimer = 0;
let savedRevision = -1;
let wiping = false;
function scheduleAutosave() {
  if (appMode || wiping || autosaveOff) return;
  clearTimeout(saveTimer);
  saveTimer = window.setTimeout(async () => {
    const r = await request<[number, string] | null>((id) => ({ type: "snapshot", id, since: savedRevision }));
    if (!r || autosaveOff) return;
    if (savedBy === null) savedBy = await savedByAtStart;
    const now = await store.get<string>("autosaveBy");
    if (now !== undefined && now !== savedBy) warnShared("Another GUESS window saved its session since this one did.");
    if (autosaveOff) return;
    savedRevision = r[0];
    await store.set("autosave", r[1]);
    await store.set("autosaveBy", windowId);
    await store.set("autosaveVersion", VERSION);
    savedBy = windowId;
  }, 2000);
}

const dock = new Dock($("#dock-bottom"), $("#dock-right"), {
  event: (target, name, value) => void uiEvent(target, name, value),
  mountView: (name, el) => void mountView(name, el),
  hover: (items, title, lines, ev) => {
    if (!items || !ev) {
      highlightItems(null);
      hideTip();
      return;
    }
    // other charts mark the bars that share these elements (the hovered one is marked already)
    highlightItems(items);
    tipToken++;
    showTip(title, lines, ev.clientX, ev.clientY);
  },
  click: (items, ev, expr) => (ev.altKey ? void insertItems(items, expr ? `(${expr})` : null) : selectItems(items, ev.shiftKey)),
  context: (items, ev, expr, title) => {
    highlightItems(null);
    openMenu(items, ev.clientX, ev.clientY, expr ? { expr: `(${expr})`, title } : { title });
  },
  resolve: async (expr) => (await request<PeekInfo | null>((id) => ({ type: "peek", id, expr })))?.items ?? [],
  brush: (expr) => brushFromChart(expr),
  run: (code) => void term.submit(code),
  dark: () => isDark(),
  graphBg: () => renderer.bgColor(),
  live: (chart, on) => request<boolean>((id) => ({ type: "live", id, chart, on })),
  lineAt: (expr, title, lines, ev, click) => void lineAt(expr, title, lines, ev, click),
}, $("#dock-left"));

// ---- apps: the window as an app's script arranges it (app.ts) ------------------------
const appChrome = new AppChrome({
  dock,
  event: (target, name, value) => void uiEvent(target, name, value),
  run: (code) => void term.submit(code),
  wireMenu: (root) => wireMenuRoot(root),
});

/** View(name): move one of the page's own views into a panel or tab. */
async function mountView(name: string, el: HTMLElement) {
  const sideOf: Record<string, Side> = { style: "style", filter: "filter", variables: "vars", help: "help" };
  if (name === "table") {
    el.append($("#table-body"));
    $("#table-pane").hidden = true;
    dataTable.setSelection(renderer.selection, edgesAmong(renderer.selection));
    await dataTable.show("n", null);
  } else if (name in sideOf) {
    const s = sideOf[name];
    const body = $(`#side-${s}`);
    el.append(body);
    body.hidden = false;
    if (s === "help") await helpPanel.show(null);
    else if (s === "style") await stylePanel.show();
    else if (s === "filter") await filterPanel.show();
    else await varsPanel.show();
  } else if (name === "timeline") {
    el.append($("#timeline"));
  } else if (name === "console") {
    el.append($("#console"));
    $("#divider").hidden = true;
  }
}

/** ?app=<manifest url>: fetch the manifest, its data and script, and run it. */
async function loadApp(url: string) {
  const base = new URL(url, document.baseURI);
  if (base.origin !== location.origin && !(await choose({
    title: "Run this app?",
    note: `It comes from ${base.origin} and runs its own code in this page (inside GUESS's sandbox, with your browser's limits).`,
    choices: [{ label: "Run it", value: "yes" }],
  }))) {
    term.note("The app was not run.");
    appChrome.console("shown");
    return;
  }
  let m: AppManifest;
  let manifestText = "";
  try {
    const res = await fetch(base);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    manifestText = await res.text();
    m = JSON.parse(manifestText);
  } catch (e) {
    appChrome.console("shown");
    term.error(`Could not load the app at ${url}: ${e}`);
    return;
  }
  if (m.name) {
    appChrome.title(m.name, null);
  }
  if (m.theme) themeChoice?.(m.theme);
  appChrome.console(m.console ?? "hidden");
  for (const file of m.data ?? []) {
    const src = new URL(file, base);
    try {
      const res = await fetch(src);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const name = decodeURIComponent(src.pathname.split("/").pop() || "data");
      const data = new Uint8Array(await res.arrayBuffer());
      await request((id) => ({ type: "writeFile", id, name, data }));
    } catch (e) {
      term.error(`The app's data file ${file} could not be loaded: ${e}`);
    }
  }
  let code = m.code ?? "";
  const scripts = m.script == null ? [] : Array.isArray(m.script) ? m.script : [m.script];
  const texts: { name: string; text: string }[] = [];
  for (const script of scripts) {
    try {
      const res = await fetch(new URL(script, base));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      texts.push({ name: decodeURIComponent(new URL(script, base).pathname.split("/").slice(-2).join("/")), text: await res.text() });
    } catch (e) {
      appChrome.console("shown");
      term.error(`Could not load the app's script ${script}: ${e}`);
      if (/HTTP 500/.test(String(e)) && /\.py$/i.test(script))
        term.note("The web server may be running .py files as programs instead of sending them. " +
          "Rename the script to .gy (e.g. main.gy) and update \"script\" in the manifest.");
      return;
    }
  }
  if (texts.length) code = texts.map((t) => t.text).join("\n");
  // "Source": the files the app is built from
  const files = texts.length ? (texts.length === 1 ? [{ name: texts[0].name.split("/").pop()!, text: code }] : texts)
    : [{ name: "code.py", text: code }];
  appChrome.setSource([...files, { name: base.pathname.split("/").pop() || "manifest.json", text: manifestText }],
    m.source !== false);
  // the script sets the app up: not an undo step, and not in the history
  const ok = await request<boolean>((id) => ({ type: "run", id, code, quiet: true, cell: undefined }));
  if (!ok) {
    appChrome.console("shown");
    term.note("The app's script stopped with an error (above).");
  }
}

let lineToken = 0;
let lineExpr: string | null = null;
async function lineAt(expr: string | null, title: string, lines: string[], ev: MouseEvent | null, click = false) {
  const token = ++lineToken;
  if (!ev) {
    lineExpr = null;
    highlightItems(null);
    hideTip();
    return;
  }
  const x = ev.clientX, y = ev.clientY;
  if (!expr) {
    tipToken++;
    showTip(title, lines, x, y);
    return;
  }
  if (click && ev.altKey) {
    void insertItems([], `(${expr})`);
    return;
  }
  if (!click && expr === lineExpr && !tip.hidden) {
    showTipPosition(x, y);
    return;
  }
  lineExpr = expr;
  const info = await request<PeekInfo | null>((id) => ({ type: "peek", id, expr }));
  if (token !== lineToken) return;
  const items = info?.items ?? [];
  if (click) {
    if (items.length) selectItems(items, ev.shiftKey);
    return;
  }
  highlightItems(items.length ? items : null);
  tipToken++;
  const n = items.filter((i) => i[0] === "n").length;
  showTip(title, [...lines, `highlighted: ${n} node${n === 1 ? "" : "s"} · click to select`], x, y);
}

/** Highlight elements in the graph, and mark them wherever else they appear:
 *  chart marks, console output, table rows and legend rows. */
function highlightItems(items: Item[] | null, charts = true) {
  const list = items ?? [];
  renderer.highlight(list.filter((i) => i[0] === "n").map((i) => i[1]),
                     list.filter((i) => i[0] === "e").map((i) => i[1]),
                     list.filter((i) => i[0] === "h").map((i) => i[1]));
  if (charts) dock.highlight(items);
  term.highlight(items);
  tethers.draw(items);
  dataTable.highlight(items);
  highlightLegendRows(items);
}

/** The edges whose two ends are both among these nodes (selected edges, for the edge table). */
function edgesAmong(ids: Iterable<number>): number[] {
  const set = new Set(ids);
  if (!set.size) return [];
  const out: number[] = [];
  for (const [id, e] of renderer.edges) if (set.has(e.s) && set.has(e.t)) out.push(id);
  return out;
}

/** Select elements (edges select their endpoints; shift adds) and show them. */
function selectItems(items: Item[], add: boolean) {
  const nodes = new Set<number>(add ? renderer.selection : []);
  for (const [k, id] of items) {
    if (k === "n") nodes.add(id);
    else if (k === "e") {
      const e = renderer.edges.get(id);
      if (e) nodes.add(e.s).add(e.t);
    }
  }
  renderer.setSelection(nodes);
  syncSelection([...renderer.selection]);
  renderer.center(items.filter((i) => i[0] === "n").map((i) => i[1]), items.filter((i) => i[0] === "e").map((i) => i[1]));
}

// legend rows that stand for elements, so hovering those elements elsewhere marks the row
let legendRows: { row: HTMLElement; items: () => Item[]; keys?: Set<string> }[] = [];

function highlightLegendRows(items: Item[] | null) {
  const keys = items && items.length <= 5000 ? items.map(([k, id]) => k + id) : [];
  for (const r of legendRows) {
    let hit = false;
    if (keys.length) {
      r.keys ??= new Set(r.items().map(([k, id]) => k + id));
      hit = keys.some((k) => r.keys!.has(k));
    }
    r.row.classList.toggle("linked", hit);
  }
}

function onUi(m: Extract<FromWorker, { type: "ui" }>) {
  switch (m.op) {
    case "dock": dock.dockPanel(m.panel); break;
    case "update": dock.update(m.id, m.props); break;
    case "close": dock.close(m.id); break;
    case "events":
      graphEvents.clear();
      m.enabled.forEach((e) => graphEvents.add(e));
      defaultHighlight = m.defaults.highlight;
      defaultEdgeHighlight = m.defaults.edgeHighlight ?? true;
      renderer.zoomOnDoubleClick = m.defaults.zoom;
      renderer.zoomEdgesOnDoubleClick = m.defaults.edgeZoom ?? true;
      break;
    case "menu":
      customMenuItems = m.items;
      break;
    case "status": status.textContent = m.text; break;
    case "open": window.open(m.url, "_blank", "noopener"); break;
    case "regions": appChrome.regions(m.sizes); break;
    case "menubar": appChrome.menubar(m.menus, m.keep); break;
    case "toolbar": appChrome.toolbar(m.items); break;
    case "statusbar": appChrome.statusbar(m.items); break;
    case "title": appChrome.title(m.text, m.subtitle); break;
    case "console": appChrome.console(m.mode); break;
    case "pullComponents":
      $("#pull-components").setAttribute("aria-pressed", String(m.on));
      break;
    case "layoutLoop":
      layoutLooping = m.on;
      $("#layout-loop").setAttribute("aria-pressed", String(m.on));
      status.textContent = m.on ? `${m.label} running continuously (Esc stops it)` : "";
      break;
    case "timer": {
      clearTimer(m.id);
      const fire = async () => {
        if (timerBusy.has(m.id)) return; // never queue up behind a slow handler
        timerBusy.add(m.id);
        try { await uiEvent(m.id, "fire", null); } finally { timerBusy.delete(m.id); }
      };
      timers.set(m.id, m.repeat ? window.setInterval(fire, m.ms) : window.setTimeout(fire, m.ms));
      break;
    }
    case "cancelTimer": clearTimer(m.id); break;
  }
}

function clearTimer(id: string) {
  const t = timers.get(id);
  if (t !== undefined) {
    clearInterval(t);
    clearTimeout(t);
    timers.delete(id);
  }
}

/** setTimeLimit(seconds): press Stop for the user when a console run takes longer (0 = no limit) */
let timeLimit = 0;
async function timed(work: () => Promise<boolean>): Promise<boolean> {
  if (interruptBuf) new Uint8Array(interruptBuf)[0] = 0;
  let expired = false;
  const timer = timeLimit && interruptBuf
    ? setTimeout(() => { expired = true; new Uint8Array(interruptBuf)[0] = 2; }, timeLimit * 1000) : 0;
  try {
    return await work();
  } finally {
    clearTimeout(timer);
    if (expired) term.note(`Stopped after ${timeLimit} s (setTimeLimit(${timeLimit}); setTimeLimit(0) removes the limit).`);
  }
}

const term = new Console($("#console"), {
  aiReady: async () => (await keyStatus()) !== "no key set",
  ask: (req, ctx, signal) => askForCode({
    ask: (args) => request((id) => ({ type: "ai", id, args: { do: "ask", ...args } })),
    check: (code) => request((id) => ({ type: "ai", id, args: { do: "check", code } })),
  }, req, ctx, signal),
  run: async (code, cell, quiet) => {
    const ok = await timed(() => request<boolean>((id) => ({ type: "run", id, code, cell, quiet })));
    scheduleAutosave();
    afterRun();
    return ok;
  },
  completions: (text) => request((id) => ({ type: "completions", id, text })),
  nodeNames: () => [...renderer.nodes.values()].map((n) => n.name),
  liveSpots: (code, cell) => request((id) => ({ type: "liveSpots", id, cell, code })),
  setArg: (code, at, name, value) => request<string>((id) => ({ type: "setArg", id, code, at, name, value })),
  replace: async (code, cell) => {
    const ok = await timed(() => request<boolean>((id) => ({ type: "replace", id, code, cell })));
    scheduleAutosave();
    afterRun();
    return ok;
  },
  doc: (name, ev) => {
    if (!name || !ev) {
      if (!lastConsoleEl) hideTip();
      return;
    }
    const [sig, ...rest] = (term.docs[name] || name).split("\n");
    tipToken++;
    showTip(sig, reflowDoc(rest.join("\n"), sig).split("\n").map((l) => l || "\u00a0"), ev.clientX, ev.clientY);
    docTip = true;
    if (tip.scrollHeight > tip.clientHeight + 2) {      // too long for the window: the wheel scrolls it
      const more = document.createElement("span");
      more.className = "tip-more";
      more.textContent = " scroll for more";
      tip.firstElementChild?.append(more);
    }
  },
  interrupt: () => {
    if (interruptBuf) new Uint8Array(interruptBuf)[0] = 2; // SIGINT
    else term.note("Interrupt is unavailable (page is not cross-origin isolated).");
  },
  hover: (items, el, ev) => onConsoleHover(items, el, ev),
  context: (items, ev, expr) => openMenu(items, ev.clientX, ev.clientY, expr ? { expr: `(${expr})`, title: expr } : {}),
  // clicking a node, edge or group in the output selects it (shift: adds) and shows it
  click: (items, ev, expr) => (ev.altKey ? void insertItems(items, expr ? `(${expr})` : null) : selectItems(items, ev.shiftKey)),
  cellHover: (cell) => void cellHover(cell),
  forget: (cell) => void request((id) => ({ type: "forgetCell", id, cell })),
  preview: (state, keep) => void previewState(state, keep),
  previewHighlight: (expr) => void previewHighlight(expr),
  previewKept: (key) => void previewKept(key),
  peek: (expr, ev) => void peekCode(expr, ev),
  pin: (id, title, onClose) => dock.pane(id, title, "right", onClose),
  unpin: (id) => dock.close(id),
  afterRun: () => {
    scheduleLogSave();
    if (dock.has("tiles:states")) void refreshStateBrowser();
    if (document.querySelector("#console .inline-pictures .tile[data-state]"))      // an undo may have taken a state away
      void request<string[]>((id) => ({ type: "query", id, what: "states" })).then((s) => term.prunePictures(s));
    void tour.afterRun();
    void refreshHints();
    void historyPanel.refresh();
    void clusterTool.refresh();
  },
});

/** Show a saved state's layout on the display without loading it (hovering a
 *  bestLayout row); null goes back. Positions are asked for each time: a state
 *  can be saved again under the same name. */
let previewToken = 0;
let highlightToken = 0;
/** Hovering a highlightOnly(expr) row: what expr picks out stays bright, the rest fades, until the pointer leaves;
 *  a colorize(field) row shows that coloring instead. */
async function previewHighlight(expr: string | null) {
  const token = ++highlightToken;
  if (!expr) {
    renderer.previewEmphasis(null);
    return clearPreview();
  }
  const info = await request<PeekInfo | null>((id) => ({ type: "peek", id, expr }));
  if (token !== highlightToken) return;
  const c = info?.colors;
  if (c?.n || c?.e) renderer.setPreviewColors(c?.n ? new Map(c.n) : null, c?.e ? new Map(c.e) : null);   // colorize(field)
  else renderer.previewEmphasis(info?.items ?? null);
}

let keptToken = 0;
/** Hovering a row with a kept preview, shown until the pointer leaves: bends (bestBundling),
 *  positions (bestEmbedding) or elements to highlight (bestSample). */
async function previewKept(key: string | null) {
  const token = ++keptToken;
  if (!key) {
    renderer.previewBends(null);
    renderer.previewEmphasis(null);
    return renderer.previewLayout(null);
  }
  const p = await request<{ bends?: [number, number[]][]; pos?: number[]; items?: ["n" | "e", number][] } | null>(
    (id) => ({ type: "query", id, what: "rowPreview", kind: key }));
  if (token !== keptToken || !p) return;
  if (p.bends) renderer.previewBends(new Map(p.bends));
  if (p.pos) renderer.previewLayout(p.pos);
  if (p.items) renderer.previewEmphasis(p.items);
}

async function previewState(state: string | null, keep = false) {
  const token = ++previewToken;
  if (keep) return renderer.keepPreview();
  if (!state) return renderer.previewLayout(null);
  const pos = await request<number[]>((id) => ({ type: "query", id, what: "statePos", kind: state }));
  if (token === previewToken && pos.length) renderer.previewLayout(pos);
}

// sideBySide(): a saved state drawn beside the live graph, hovering linked both ways
const split = new SplitView($("#graph"), {
  states: () => request<string[]>((id) => ({ type: "query", id, what: "states" })),
  scene: (state) => request<{ nodes: NodeRec[]; edges: EdgeRec[] } | null>((id) => ({ type: "query", id, what: "stateScene", kind: state })),
  liveNodes: () => [...renderer.nodes.values()],
  hover: (hit) => split.mirror(hit, false),
  click: (hit) => onGraphClick(hit, false),
  dark: () => renderer.isDark,
}, { highlight: (hit) => highlightItems(hit ? [[hit.kind, hit.id]] : null) });

/** stateGallery(): a picture of each saved state, drawn by the display itself. */
async function openGallery(title: string, items: { state: string; caption: string }[]) {
  const layouts = await Promise.all(items.map((it) =>
    request<number[]>((id) => ({ type: "query", id, what: "statePos", kind: it.state }))));
  const imgs = await renderer.snapshots(layouts);
  showGallery({
    title,
    items: items.map((it, i) => ({ img: imgs[i], label: it.state, caption: it.caption })),
    pick: (i) => void term.submit(`morph(${JSON.stringify(items[i].state)})\ncenter()`),
  });
}

// a selection drawn on an Altair chart: the graph shows what it covers while it
// changes, and selects it once it settles
let brushTimer = 0;
let brushToken = 0;
async function brushFromChart(expr: string | null) {
  const token = ++brushToken;
  clearTimeout(brushTimer);
  if (!expr) {
    highlightItems(null);
    return;
  }
  const items = (await request<PeekInfo | null>((id) => ({ type: "peek", id, expr })))?.items ?? [];
  if (token !== brushToken) return;
  highlightItems(items.length ? items : null);
  brushTimer = window.setTimeout(async () => {
    const q = await request<QueryResult | null>((id) => ({ type: "tableQuery", id, expr, kind: "n", full: false }));
    if (token !== brushToken) return;
    const ids = q && "ids" in q ? q.ids : items.filter((i) => i[0] === "n").map((i) => i[1]);
    renderer.setSelection(ids);
    syncSelection([...renderer.selection]);
    status.textContent = `${ids.length} selected by the chart's selection: ${expr}`;
  }, 400);
}

function isDark() {
  const t = document.documentElement.dataset.theme;
  return t === "dark" || (t !== "light" && matchMedia("(prefers-color-scheme: dark)").matches);
}

// the code box's rotating hint: commands that work on the graph showing now
// (its own fields and node names), re-read after commands that may add fields
let hintRuns = 0;
async function refreshHints(force = false) {
  if (!force && hintRuns++ % 4 !== 0) return;
  const hints = await request<string[]>((id) => ({ type: "query", id, what: "suggest" }));
  if (Array.isArray(hints)) term.setHints(hints);
}

// ---- the guided tour (demo()) ----------------------------------------------------------
const tour = new Tour(dock, {
  run: (code, hidden) => term.submit(code, { hidden, focus: false }),
  edit: (code) => term.edit(code),
  show: tourShow,
  check: (step) => request<boolean>((id) => ({ type: "tourCheck", id, step })),
  opened: () => ($("#tipcard").hidden = true),
});

/** Point at a part of the page for the tour's *Show me*; false if it isn't there. */
function tourShow(what: string): boolean {
  const last = (sel: string) => [...document.querySelectorAll<HTMLElement>(sel)].pop() ?? null;
  const panel = () => [...document.querySelectorAll<HTMLElement>(".panel")].filter((p) => !p.querySelector(".tour-body")).pop() ?? null;
  const targets: Record<string, () => HTMLElement | null> = {
    graph: () => $("#graph"),
    output: () => last(".console-out .cell:not(.hidden-move) .cell-out"),
    cell: () => last(".console-out .cell:not(.hidden-move) .cell-code"),
    legend: () => last("#legends .legend"),
    chart: panel,
    panel,
    undo: () => $("#tb-undo"),
    path: () => document.querySelector<HTMLElement>('[data-tool="path"]'),
    status: () => $("#status"),
    help: () => (document.querySelector<HTMLElement>("#sidebar:not([hidden])")),
  };
  const el = targets[what]?.();
  if (!el) return false;
  el.scrollIntoView({ block: "nearest" });
  el.classList.remove("tour-flash");
  void el.offsetWidth;   // restart the animation
  el.classList.add("tour-flash");
  setTimeout(() => el.classList.remove("tour-flash"), 2600);
  return true;
}

// ---- AI assistants (connectAssistant; mcp/guess-mcp.mjs) ----------------------------
const assistantStatus = $("#assistant-status");
assistantStatus.addEventListener("click", () => void term.submit("disconnectAssistant()", QUIET));
const assistantLink = new AssistantLink({
  run: (code) => term.submitRead(code, "assistant"),
  summary: () => request<string>((id) => ({ type: "query", id, what: "summary" })),
  help: async (name) => {
    const docs = await request<Record<string, string>>((id) => ({ type: "docs", id }));
    if (name) {
      const want = name.replace(/\(.*$/, "").trim();
      return docs[want] ?? `No command named ${want}. Close matches: ` +
        Object.keys(docs).filter((k) => k.toLowerCase().includes(want.toLowerCase())).slice(0, 12).join(", ");
    }
    return Object.entries(docs).filter(([k]) => !k.startsWith("__")).sort(([a], [b]) => a.localeCompare(b))
      .map(([, d]) => { const [sig, ...rest] = d.split("\n"); return `${sig} — ${(rest.join(" ").trim().split(/(?<=\.)\s/)[0] || "").slice(0, 160)}`; })
      .join("\n");
  },
  screenshot: () => renderer.exportImage("png"),
  status: (text) => {
    assistantStatus.hidden = !text;
    assistantStatus.textContent = text ?? "";
  },
  note: (text) => term.note(text),
});

// ---- the history scrubber (Edit → History…) ------------------------------------------
const historyPanel = new HistoryPanel(dock, {
  steps: () => request<{ steps: HistoryStep[]; at: number }>((id) => ({ type: "historySteps", id })),
  items: (step) => request<Item[]>((id) => ({ type: "historyItems", id, step })),
  goto: async (at) => {
    const reached = await request<number>((id) => ({ type: "historyGoto", id, at }));
    scheduleAutosave();
    return reached;
  },
  hover: (items) => highlightItems(items),
  reveal: (cell) => term.reveal(cell),
  moved: () => {
    void term.refreshWatched();
    void clusterTool.refresh();
  },
  toggled: (open) => $("#btn-history").setAttribute("aria-pressed", String(open)),
});
$("#btn-history").addEventListener("click", () => historyPanel.toggle());

// hovering a name or a query in executed code: its current members in the graph,
// or for a field, a preview of coloring by it (nothing is changed)
let peekToken = 0;
/** Back to the real colors, or to the Cluster tool's labeled/left colors while it is on. */
function clearPreview() {
  if (clusterTool.active) void clusterTool.refresh();
  else renderer.setPreviewColors(null);
}
async function peekCode(expr: string | null, ev: MouseEvent | null) {
  const token = ++peekToken;
  if (!expr || !ev) {
    clearPreview();
    highlightItems(null);
    hideTip();
    return;
  }
  const x = ev.clientX, y = ev.clientY;
  const info = await request<PeekInfo | null>((id) => ({ type: "peek", id, expr }));
  if (token !== peekToken) return;
  if (!info) {
    clearPreview();
    highlightItems(null);
    hideTip();
    return;
  }
  const c = info.colors;
  if (c?.n || c?.e) renderer.setPreviewColors(c?.n ? new Map(c.n) : null, c?.e ? new Map(c.e) : null);
  else clearPreview();
  highlightItems(info.items.length ? info.items : null);
  tipToken++;
  showTip(info.title, info.lines, x, y);
}

let cellHoverToken = 0;
async function cellHover(cell: number | null) {
  const token = ++cellHoverToken;
  if (cell === null) {
    highlightItems(null);
    return;
  }
  const items = await request<Item[]>((id) => ({ type: "cellChanges", id, cell }));
  if (token === cellHoverToken) highlightItems(items?.length ? items : null);
}

// An export from a script waits for the display to catch up before it captures,
// and messages that arrive meanwhile (the script's next changes) wait their turn.
const backlog: FromWorker[] = [];
let holding = false;

worker.onmessage = (ev: MessageEvent<FromWorker>) => {
  if (holding) backlog.push(ev.data);
  else handle(ev.data);
};

async function hold(task: () => Promise<unknown>) {
  holding = true;
  try {
    await task();
  } catch (e) {
    term.error(`Export failed: ${e}`);
  } finally {
    holding = false;
    while (backlog.length && !holding) handle(backlog.shift()!);
  }
}

/** Strike through printed nodes and edges that were deleted (once per frame). */
let anyGone = false;
let goneFrame = 0;
function markGone() {
  if (goneFrame) return;
  goneFrame = requestAnimationFrame(() => {
    goneFrame = 0;
    anyGone = false;
    term.markGone((k, id) => {
      const ok = k === "n" ? renderer.nodes.has(id) : renderer.edges.has(id);
      if (!ok) anyGone = true;
      return ok;
    });
  });
}

/** An empty graph says how to fill it (not in an app or viewer, which have no console or menus). */
function emptyHint() {
  $("#empty-hint").hidden = renderer.nodes.size > 0 || document.body.classList.contains("app");
}
for (const b of document.querySelectorAll<HTMLButtonElement>("#empty-hint [data-click]"))
  b.addEventListener("click", () => $<HTMLButtonElement>(b.dataset.click!).click());
let canStop = false;
function handle(m: FromWorker) {
  switch (m.type) {
    case "status":
      status.textContent = m.text;
      break;
    case "ready":
      status.textContent = "";
      canStop = m.interruptible;
      $("#stop").toggleAttribute("disabled", !(canStop && term.busy));
      onReady();
      break;
    case "scene":
      if (m.gid !== undefined) term.setGraph(m.gid, m.gname ?? "");
      void refreshHints(true);
      if (renderer.selection.size) syncSelection([]);
      renderer.setScene(m.nodes, m.edges);
      requestAnimationFrame(() => renderer.center([], [], false));
      split.close();                                   // another graph: its states aren't these
      markGone();
      emptyHint();
      break;
    case "patch":
      renderer.applyPatch(m.nodes, m.edges, m.removedNodes, m.removedEdges, m.morph, m.pos, m.ncols, m.ecols);
      if (pendingSelect) {
        showSelected(...pendingSelect);
        pendingSelect = null;
      }
      // deleted elements are struck through in the output (and restored by undo)
      if (m.removedNodes.length || m.removedEdges.length || (anyGone && (m.nodes.length || m.edges.length))) markGone();
      if (m.removedNodes.length || m.nodes.length) emptyHint();
      break;
    case "out":
      term.outAt = m.at;
      term.print(m.segs, m.gid);
      break;
    case "text":
      term.outAt = m.at;
      term.text(m.text);
      break;
    case "progress":
    case "at":
    case "cellStart":
      term.ringMsg(m);
      break;
    case "error": {
      term.outAt = m.at;
      const d = term.error(m.text, m.summary, m.line, m.segs, m.gid, m.col, m.end);
      if (m.missing) offerUpload(d, m.missing, term.runningCode);
      break;
    }
    case "help":
      void openSide("help", m.topic);
      break;
    case "source":
      showCode(m);
      break;
    case "split":
      if (m.right) void split.set(m.right, m.left ?? null);
      else split.close();
      break;
    case "gallery":
      void openGallery(m.title, m.items);
      break;
    case "overviewMap":
      minimap.set(m.on);
      $("#btn-minimap").setAttribute("aria-pressed", String(minimap.on));
      break;
    case "timeLimit":
      timeLimit = m.seconds;
      if (m.seconds && !interruptBuf) term.note("A time limit needs interrupts, which this page can't use (it isn't cross-origin isolated).");
      break;
    case "graphs":
      renderGraphTabs(m.names, m.current);
      break;
    case "colorNames":
      term.colors = m.colors;
      break;
    case "slides":
      slideList = m.slides;
      slideIndex = m.index;
      renderSlides();
      break;
    case "camera":
      renderer.setView(m.camera, m.ms);
      break;
    case "install":
      send({ type: "install", name: m.name });
      break;
    case "genealogy":
      genealogy(m.url, m.request);
      break;
    case "neo4jLogin":    // the password goes to the worker's memory, never into the console, history or autosave
      void ask({ title: "Neo4j password", note: `For ${m.user} at ${m.url}. GUESS keeps it until this window closes.`,
                 label: "Password", type: "password", ok: "Log in" }).then((pw) => {
        if (pw === null) return;
        send({ type: "neo4jAuth", url: m.url, user: m.user, password: pw });
        term.note(`Logged in to Neo4j at ${m.url} as ${m.user}.`);
      });
      break;
    case "table":
      void openTable(m.kind, m.ids, m.fields);
      break;
    case "freshStart":    // freshStart(execute=true) in the console: it asked already
      void freshStart(false);
      break;
    case "center":
      renderer.center(m.nodes, m.edges);
      break;
    case "groupMotion":
      renderer.groupMotion(m.group, m.members, m.c, m.opening, !!m.fade);
      break;
    case "displayPaused":
      $("#paused-note").hidden = !m.on;
      $("#graph").classList.toggle("display-paused", m.on);
      $("#pause-display").setAttribute("aria-pressed", String(m.on));
      break;
    case "llm":           // setApiKey / useModel / settings() from Gython: the key stays in the page
      void (async () => {
        if (m.do === "open") {
          await openSettings();
        } else {
          if (m.do === "model") setLLMSettings({ provider: m.provider ?? getLLMSettings().provider, ...(m.model ? { model: m.model } : {}), ...(m.url ? { baseURL: m.url } : {}) });
          if (m.do === "key") setLLMSettings({ ...(m.provider ? { provider: m.provider } : {}), apiKey: m.key ?? "", remember: !!m.remember });
          const s = getLLMSettings();
          term.note(`Language model: ${llmProvider(s.provider).label}${s.model ? `, ${s.model}` : ""} (${await keyStatus()}).`);
        }
      })();
      break;
    case "messages":      // playMessages / pauseMessages / messageTime
      if (m.do === "play") renderer.playMessages({ speed: m.speed, loop: m.loop, t: m.t });
      else if (m.do === "pause") renderer.pauseMessages();
      else if (m.do === "seek") renderer.seekMessages(m.t ?? 0);
      break;
    case "overlay":
      renderer.setOverlay(m);
      renderLegends(m.legends);
      $("#curved").setAttribute("aria-pressed", String(m.curvature > 0));
      $("#lombardi-live").setAttribute("aria-pressed", String(!!m.lombardi));
      for (const b of document.querySelectorAll<HTMLElement>("[data-group-links]")) b.setAttribute("aria-checked", String(b.dataset.groupLinks === (m.groupLinks ?? "")));
      for (const b of document.querySelectorAll<HTMLElement>("[data-direction]")) b.setAttribute("aria-checked", String(b.dataset.direction === (m.directedStyle ?? "taper")));
      $("#label-outlines").setAttribute("aria-pressed", String(!!m.labels?.outline));
      $("#label-cull").setAttribute("aria-pressed", String(!!m.labels?.cull));
      $("#raise-changed").setAttribute("aria-pressed", String(m.raiseChanged ?? true));
      hoverFields = { n: m.hoverFields?.n ?? [], e: m.hoverFields?.e ?? [] };
      savedStyles = m.styles ?? [];
      dragCtx = m.drag ?? {};
      tipsForDragContext(dragCtx);
      stylePanel.refreshSaved();
      stylePanel.setDisplay({ edgeColor: m.edgeColor ?? "original", curved: m.curvature > 0, outline: !!m.labels?.outline,
                              cull: !!m.labels?.cull, along: !!m.labels?.along });
      break;
    case "export":
      void hold(async () => {
        await renderer.settled();
        if (m.format === "print") return printFigure(m.figure ?? {});
        await saveExport(m.name, m.figure ? await renderFigure(m.format as FigureFormat, m.figure) : await renderExport(m.format, m.legends));
      });
      break;
    case "exportChart":
      void hold(async () => {
        const blob = await dock.exportChart(m.id, m.format);
        if (blob) await saveExport(m.name, blob);
        else status.textContent = `exportChart: the chart isn't shown any more (closed?), so ${m.name} wasn't saved`;
      });
      break;
    case "images":
      if (m.op === "start") startImages(m.name);
      else void hold(stopImages);
      break;
    case "ui":
      onUi(m);
      break;
    case "stateRenamed":
      term.renamePictures(m.old, m.new, m.code);
      break;
    case "tiles":
      if (m.inline) {
        term.outAt = m.at;
        const a = renderer.toWorld(0, 0), b = renderer.toWorld(renderer.app.screen.width, renderer.app.screen.height);
        const block = term.pictureBlock(m.tiles[0]?.state);
        dock.tilesInline(m, block, m.view ? [a.x, b.x, a.y, b.y] : undefined);
        for (const f of block.querySelectorAll<HTMLElement>(".tile:not(:has(.tile-remove))")) {
          // a picture is not code: removing it changes nothing a replay would do (a saved state stays)
          const x = document.createElement("button");
          x.className = "tile-remove";
          x.textContent = "×";
          x.title = "Remove this picture (a saved state stays)";
          x.setAttribute("aria-label", "Remove this picture");
          x.addEventListener("click", (ev) => {
            ev.stopPropagation();
            f.remove();
            if (!block.childElementCount) block.remove();
          });
          x.addEventListener("keydown", (ev) => ev.stopPropagation());
          f.append(x);
        }
      } else dock.tiles(m);
      break;
    case "chart":
      if (m.inline) dock.chartInline(m, term.chartBlock(m.id));
      else dock.chart(m);
      break;
    case "vega":
      if (m.inline) dock.vegaInline(m, term.chartBlock(m.id));
      else void dock.vega(m);
      break;
    case "demo":
      tour.start(m.steps, m.at);
      break;
    case "liveState":
      dock.setLive(m.id, m.live);
      break;
    case "movie":
      if (m.op === "start") startMovie(m.fps, m.name);
      else stopMovie();
      break;
    case "image":
      renderer.addImage(m.key, m.url);
      break;
    case "lens":
      lens.configure({ radius: m.radius, auto: m.auto, max: m.max });
      setTool(m.on ? "lens" : "select");
      break;
    case "fisheye":
      fisheye.configure(m);
      fisheye.setActive(m.on);
      for (const b of document.querySelectorAll("#fisheye, #fisheye-tool")) b.setAttribute("aria-pressed", String(m.on));
      break;
    case "labels": {
      // after the current redraw, so the labels being optimized are laid out
      requestAnimationFrame(() => {
        const r = renderer.optimizeLabels(Math.max(100, Math.min(m.ms, 30000)));
        status.textContent = r.labels
          ? `optimizeLabels: ${r.labels} labels, overlap cost ${r.before.toFixed(1)} → ${r.after.toFixed(1)}`
          : "optimizeLabels: no labels to place (labelpos \"outside\" or edge labels)";
      });
      break;
    }
    case "extensions":
      localStorage.setItem(EXT_KEY, JSON.stringify(m.list));
      break;
    case "download":
      download(m.name, m.b64
        ? new Blob([Uint8Array.from(atob(m.b64), (c) => c.charCodeAt(0))], { type: "application/zip" })
        : new Blob([/\.guess$/i.test(m.name) ? withConsoleLog(m.text) : m.text], { type: "text/plain" }));
      break;
    case "consoleLog":
      term.restoreLog(m.cells, `The console from ${m.name}, as it was saved (not run again; the graph, fields and states are restored)`);
      break;
    case "keepFile":
      void store.set(m.name, Uint8Array.from(atob(m.b64), (c) => c.charCodeAt(0)));
      break;
    case "assistant":
      if (m.op === "connect" && m.url) assistantLink.connect(m.url);
      else assistantLink.disconnect();
      break;
    case "undone":
      term.markUndone(m.cell, m.undone);
      break;
    case "select":
      // select(addNode(...)): the new nodes come in the patch after this, so wait for it
      if (m.nodes.some((id) => !renderer.nodes.has(id))) pendingSelect = [m.nodes, m.edges ?? []];
      else showSelected(m.nodes, m.edges ?? []);
      break;
    case "done":
    case "reply": {
      const resolve = pending.get(m.id);
      pending.delete(m.id);
      resolve?.(m.type === "done" ? m.ok : m.value);
      break;
    }
  }
}

// ---- hover / tooltips -----------------------------------------------------------
let tipToken = 0;

/** a command's docs are in the tooltip: the wheel scrolls them while the pointer stays on the name */
let docTip = false;

function showTip(title: string, lines: string[], x: number, y: number) {
  docTip = false;
  tip.scrollTop = 0;
  tip.replaceChildren();
  const h = document.createElement("div");
  h.className = "tip-title";
  h.textContent = title;
  tip.append(h);
  for (const l of lines) {
    const d = document.createElement("div");
    d.textContent = l;
    tip.append(d);
  }
  tip.hidden = false;
  const r = tip.getBoundingClientRect();
  const px = Math.min(x + 14, window.innerWidth - r.width - 8);
  const py = y + 16 + r.height > window.innerHeight ? y - r.height - 10 : y + 16;
  tip.style.transform = `translate(${Math.max(8, px)}px, ${Math.max(8, py)}px)`;
}

function hideTip() {
  tipToken++;
  tip.hidden = true;
  docTip = false;
}

$("#console").addEventListener("wheel", (ev) => {
  if (!docTip || tip.hidden || !(ev.target as HTMLElement).closest(".fn")) return;
  if (tip.scrollHeight <= tip.clientHeight) return;
  ev.preventDefault();                                   // scroll the docs, not the console under them
  tip.scrollTop += ev.deltaY;
}, { passive: false, capture: true });

/** hoverFields(): the fields a node's (edge's) tooltip shows at once; the rest
 *  follow after FULL_TIP_MS of keeping the pointer on it */
let hoverFields: { n: string[]; e: string[] } = { n: [], e: [] };
const FULL_TIP_MS = 650;
let tipAt = { x: 0, y: 0 };

/** "a-b" / "a->b" as typeset in the output: an en dash or an arrow. */
function prettyEdge(t: string) {
  return t.replace(/^(.+?)(<->|->|<-|-)(.+)$/, (_m, a, c, b) =>
    a + ({ "-": "\u2013", "->": "\u2192", "<->": "\u2194", "<-": "\u2190" } as Record<string, string>)[c] + b);
}

/** The instant tooltip's title: the label (or, without one, the name). */
function quickTitle(kind: "n" | "e", ident: number): string | null {
  if (kind === "n") {
    const n = renderer.nodes.get(ident);
    return n ? n.l || n.name : null;
  }
  const e = renderer.edges.get(ident);
  if (!e) return null;
  const title = e.l || edgeName(ident);
  // a merged pair (multiEdges merge, stripes, badge, ticks) stands for several edges
  const n = renderer.isMerged(ident) ? renderer.pairMembers(ident).length : 1;
  return n > 1 ? `${n} edges · ${title}` : title;
}

/** A tooltip in two stages: the label and the hoverFields() fields at once,
 *  every field (and the code that changed it) after a moment. */
async function describeTip(kind: "n" | "e", ident: number, x: number, y: number) {
  const token = ++tipToken;
  tipAt = { x, y };
  const quick = quickTitle(kind, ident);
  if (quick) showTip(quick, [], x, y);
  const info = await request<Info | null>((id) => ({ type: "describe", id, kind, ident }));
  if (token !== tipToken || !info) return;
  const rows = info.rows.filter(([k, v]) => v !== "" && !HIDDEN_ROWS.has(k));
  const byName = new Map(info.rows);
  const quickLines = hoverFields[kind].filter((f) => byName.has(f)).map((f) => `${f}: ${byName.get(f)}`);
  const many = kind === "e" && renderer.isMerged(ident) ? renderer.pairMembers(ident).length : 0;
  const title = kind === "e" ? (many ? `${many} edges · ` : "") + prettyEdge(info.title) : info.title;
  showTip(quick ?? title, quickLines, tipAt.x, tipAt.y);
  await new Promise((r) => setTimeout(r, FULL_TIP_MS));
  if (token !== tipToken) return;
  // the hoverFields() ones stay on top, in their order; the rest follow
  const chosen = new Set(hoverFields[kind]);
  const same = new Set(info.same ?? []);
  const rest = rows.filter(([k]) => !chosen.has(k));
  // the label always (first), then what differs from the defaults
  const changed = rest.filter(([k]) => k === "label" || !same.has(k)).sort(([a], [b]) => Number(b === "label") - Number(a === "label"));
  const lines = [...quickLines, ...tipLines(changed)];
  if (rest.length > changed.length) lines.push(`+${rest.length - changed.length} more at their defaults`);
  // where its look came from: the cells that last changed it (newest first)
  const byCell = new Map<number, { aspects: string[]; code: string }>();
  for (const [aspect, cell, code] of info.prov ?? []) {
    const b = byCell.get(cell) ?? { aspects: [], code };
    b.aspects.push(aspect);
    byCell.set(cell, b);
  }
  if (byCell.size) lines.push("changed by:");
  for (const [cell, b] of [...byCell].slice(0, 6)) lines.push(`${b.aspects.join(", ")} ← [${cell}] ${b.code}`);
  showTip(title, lines, tipAt.x, tipAt.y);
}

/** Tooltip rows as lines: equal width and height as one "size", and the position last, on one
 *  line ("x, y: 10, 20"): rarely what you hover for. */
function tipLines(rows: [string, string][]): string[] {
  const x = rows.find(([k]) => k === "x"), y = rows.find(([k]) => k === "y");
  const w = rows.find(([k]) => k === "width"), h = rows.find(([k]) => k === "height");
  const square = !!w && !!h && w[1] === h[1];      // width = height: one "size" line where width was
  const lines = rows.filter(([k]) => k !== "x" && k !== "y" && !(square && k === "height"))
    .map(([k, v]) => (square && k === "width" ? `size: ${v}` : `${k}: ${v}`));
  if (x && y) lines.push(`x, y: ${x[1]}, ${y[1]}`);
  else if (x || y) lines.push(`${(x ?? y)![0]}: ${(x ?? y)![1]}`);
  return lines;
}

const HIDDEN_ROWS = new Set(["name", "image", "labelcolor", "strokecolor", "node1", "node2", "source", "destination"]);

let lastGraphHit = "";
function onGraphHover(hit: Hit, x: number, y: number) {
  split.mirror(hit, true);
  renderer.hoverExpand(hit?.kind === "e" ? hit.id : null);
  if (tool === "hood") {
    const id = hit?.kind === "n" ? hit.id : null;
    if (id !== renderer.focused) hoodShow(id);
  }
  // the lens shows the labels itself, the Neighborhood tool fades the rest; a hover popup would cover them
  if (tool === "lens" || tool === "hood") {
    hideTip();
    return;
  }
  const key = hit ? `${hit.kind}${hit.id}` : "";
  if (key !== lastGraphHit) graphEnterLeave(lastGraphHit, key);
  if (!hit) {
    if (lastGraphHit) {
      highlightItems(null);
      hideTip();
      hoverStatus.textContent = "";
    }
    lastGraphHit = "";
    return;
  }
  if (key === lastGraphHit) {
    if (!tip.hidden) showTipPosition(x, y);
    return;
  }
  lastGraphHit = key;
  if (hit.kind === "n" ? defaultHighlight : defaultEdgeHighlight) highlightItems([[hit.kind, hit.id]]);
  else {
    // graph highlighting is off for this kind: still mark it in the other views
    const it: Item[] = [[hit.kind, hit.id]];
    dock.highlight(it);
    term.highlight(it);
    dataTable.highlight(it);
    highlightLegendRows(it);
  }
  const name = hit.kind === "n" ? renderer.nodes.get(hit.id)?.name : edgeName(hit.id);
  hoverStatus.textContent = name ?? "";
  describeTip(hit.kind, hit.id, x, y);
}

function graphEnterLeave(prev: string, next: string) {
  const ev = (key: string, verb: string) => {
    const kind = key[0] as "n" | "e";
    const name = `${verb}${kind === "n" ? "Node" : "Edge"}`;
    if (graphEvents.has(name)) uiEvent("graph", name, [kind, Number(key.slice(1))]);
  };
  if (prev) ev(prev, "mouseLeave");
  if (next) ev(next, "mouseEnter");
}

function showTipPosition(x: number, y: number) {
  tipAt = { x, y };
  const r = tip.getBoundingClientRect();
  const px = Math.min(x + 14, window.innerWidth - r.width - 8);
  const py = y + 16 + r.height > window.innerHeight ? y - r.height - 10 : y + 16;
  tip.style.transform = `translate(${Math.max(8, px)}px, ${Math.max(8, py)}px)`;
}

function edgeName(id: number) {
  const e = renderer.edges.get(id);
  if (!e) return "";
  return `${renderer.nodes.get(e.s)?.name}${e.d ? "\u2192" : "\u2013"}${renderer.nodes.get(e.t)?.name}`;
}

let lastConsoleEl: HTMLElement | null = null;
function onConsoleHover(items: Item[] | null, el: HTMLElement | null, ev: MouseEvent | null) {
  if (!items || !el || !ev) {
    lastConsoleEl = null;
    highlightItems(null);
    hideTip();
    return;
  }
  if (el === lastConsoleEl) {
    showTipPosition(ev.clientX, ev.clientY);
    return;
  }
  lastConsoleEl = el;
  highlightItems(items);
  if (el.dataset.k === "g" && !items.length && el.closest("tr.preview-row")) {
    hideTip();                             // a bestX row stands for no elements: its hover previews the method instead
  } else if (el.dataset.k === "g") {
    const t = groupTip(el);
    tipToken++;
    showTip(t.title, t.lines, ev.clientX, ev.clientY);
  } else {
    describeTip(el.dataset.k as "n" | "e", Number(el.dataset.id), ev.clientX, ev.clientY);
  }
}

// ---- context menu -------------------------------------------------------------------
const SWATCHES = ["red", "orange", "yellow", "green", "blue", "purple", "gray", "black", "cornflowerblue", "dandelion"];

let menuExpr: string | null = null;   // the open menu acts on this expression (legend rows), not on ids

/** The elements spelled out as code: a node's name, an edge as (a - b), or a
 *  tuple of them (v4, (v12, v40, v73), ((v1 - v2), v9)), so a cell means the
 *  same thing when it is run again, saved in the history or read later. Long
 *  tuples fold in the console. Null when none of them is left. */
function spellItems(items: Item[]): string | null {
  const one = (it: Item) => {
    if (it[0] === "n") return nodeExpr(it[1]);
    const e = renderer.edges.get(it[1]);
    return e ? `(${nodeExpr(e.s)} ${e.d ? "->" : "-"} ${nodeExpr(e.t)})` : null;
  };
  const parts = items.map(one).filter((x): x is string => !!x);
  if (!parts.length) return null;
  return parts.length === 1 ? parts[0] : `(${parts.join(", ")})`;
}

/** What an edit acts on: `sel` when that is exactly the selection and long (short commands,
 *  history and saved sessions), else the items spelled out, which a replayed script can rely on. */
function editTarget(items: Item[]): string | null {
  const n = items.filter((i) => i[0] === "n"), e = items.filter((i) => i[0] === "e");
  const whole = items.length > 8 && n.length === renderer.selection.size && e.length === renderer.edgeSelection.size
    && n.every((i) => renderer.selection.has(i[1])) && e.every((i) => renderer.edgeSelection.has(i[1]));
  return whole ? "sel" : spellItems(items);
}
const nodeEdgeItems = (nodes: number[], edges: number[]): Item[] => [...nodes.map((i) => ["n", i] as Item), ...edges.map((i) => ["e", i] as Item)];

/** The current selection spelled out (null when nothing is selected). */
function selectionExpr(): string | null {
  return spellItems([...[...renderer.selection].map((id) => ["n", id] as Item), ...[...renderer.edgeSelection].map((id) => ["e", id] as Item)]);
}

/** Gython that names these elements, for "insert as code": the elements
 *  spelled out, or, when there are many, a fresh variable (picked1, picked2,
 *  ...) bound by a console cell of its own. */
let pickedCount = 0;
async function itemsExpr(items: Item[], expr?: string | null): Promise<string | null> {
  if (expr) return expr;
  const code = spellItems(items);
  if (!code || items.length <= 12) return code;
  const name = `picked${++pickedCount}`;
  return (await term.submit(`${name} = ${code}`)) ? name : null;
}

async function insertItems(items: Item[], expr?: string | null) {
  items = items.filter((i) => i[0] !== "h");   // a hull stands for its nodes, listed with it
  const code = await itemsExpr(items, expr);
  if (code) term.insertAtCursor(code);
}

// Cmd/Ctrl-drag a node, edge, shape or the selection (or anything Alt-click inserts) into the console's input
installCarry({
  input: $("#console").querySelector<HTMLElement>(".console-in")!,
  caretAt: (x, y) => term.caretAt(x, y),
  insertText: (text) => term.insertAtCursor(text),
  canvas: $("#graph"),
  cancelCanvasDrag: () => void renderer.cancelDrag(),
  canvasCarry: (ev) => {
    const r = $("#graph").getBoundingClientRect(), sx = ev.clientX - r.left, sy = ev.clientY - r.top;
    const hit = renderer.hitTest(sx, sy), sel = [...renderer.selection].map((id) => ["n", id] as Item);
    let items: Item[];
    if (hit) items = hit.kind === "n" && renderer.selection.has(hit.id) && sel.length > 1 ? sel : [[hit.kind, hit.id]];
    else {
      const h = renderer.hullAt(sx, sy);
      items = h !== null ? renderer.hullNodes(h).map((id) => ["n", id] as Item) : sel;
    }
    if (!items.length) return null;
    const kind = items[0][0] === "n" ? "node" : "edge";
    const label = items.length <= 12 ? spellItems(items) ?? `${items.length} ${kind}s` : `${items.length} ${kind}s`;
    return { label, insert: () => void insertItems(items) };
  },
});

/** The code a menu action acts on: the menu's query (a legend row, a chart
 *  bar) or the elements themselves, spelled out (see spellItems). */
async function targetExpr(items: Item[]): Promise<string> {
  return menuExpr ?? spellItems(items) ?? "()";
}

/** A command in the context menu or one of its submenus. */
function menuButton(to: HTMLElement, label: string, fn: () => unknown, title?: string) {
  const b = document.createElement("button");
  b.textContent = label;
  if (title) b.title = title;
  b.onclick = async () => {
    closeMenu();
    await fn();
  };
  to.append(b);
  return b;
}
/** A line between the context menu's sections (none at the top, none twice). */
function menuSep() {
  const last = menu.lastElementChild;
  if (!last || last.matches(".menu-sep, .menu-head, .swatches")) return;
  const d = document.createElement("div");
  d.className = "menu-sep";
  menu.append(d);
}
/** A submenu of the context menu, opened by pointing at it, clicking it or →; left out when empty. */
function menuSub(label: string, fill: (pop: HTMLElement) => void) {
  const wrap = document.createElement("div");
  wrap.className = "ctx-sub";
  const t = document.createElement("button");
  t.className = "ctx-sub-title";
  t.textContent = label;
  t.setAttribute("aria-haspopup", "menu");
  const pop = document.createElement("div");
  pop.className = "ctx-pop";
  pop.setAttribute("role", "menu");
  fill(pop);
  if (!pop.childElementCount) return;
  t.onclick = () => pop.querySelector("button")?.focus();
  // near the window's bottom, the submenu moves up to fit
  const fit = () => {
    pop.style.top = "";
    pop.style.display = "block";
    const over = pop.getBoundingClientRect().bottom - window.innerHeight + 8;
    pop.style.display = "";
    if (over > 0) pop.style.top = `${-5 - over}px`;
  };
  wrap.addEventListener("pointerenter", fit);
  wrap.addEventListener("focusin", fit);
  wrap.append(t, pop);
  menu.append(wrap);
}
const STRAIGHT = "removeBundles(); straightenEdges()";
const LINE_STYLE_NAMES = ["solid", "dashed", "dotted", "taper", "wave", "double", "fuzzy", "gradient", "flow", "fade"];

/** The right-click menu of nodes and edges (and of legend rows, console output, table rows and
 *  chart marks, with expr: the query naming them). Its sections, in this order: select,
 *  appearance, structure, visibility, navigate, Python's own items, More (the code). */
function openMenu(items: Item[], x: number, y: number, opts: { expr?: string; title?: string } = {}) {
  items = items.filter((i) => i[0] !== "h");
  if (!items.length) return;
  hideTip();
  menuExpr = opts.expr ?? null;
  const nodeIds = items.filter((i) => i[0] === "n").map((i) => i[1]);
  const edgeIds = items.filter((i) => i[0] === "e").map((i) => i[1]);
  const nodes = nodeIds.length, edges = edgeIds.length;
  menu.replaceChildren();
  const head = document.createElement("div");
  head.className = "menu-head";
  const count = [nodes && `${nodes} node${nodes === 1 ? "" : "s"}`, edges && `${edges} edge${edges === 1 ? "" : "s"}`].filter(Boolean).join(", ");
  head.textContent = opts.title ? `${opts.title} (${count})`
    : items.length === 1
    ? (nodes ? renderer.nodes.get(items[0][1])?.name ?? "" : edgeName(items[0][1]))
    : count;
  menu.append(head);

  const act = (label: string, fn: () => unknown, to: HTMLElement = menu) => menuButton(to, label, fn);
  const runOn = (code: (t: string) => string) => async () => term.submit(code(await targetExpr(items)), QUIET);
  const askNumber = (title: string, label: string, value: string, code: (t: string, v: number) => string) => async () => {
    const v = await ask({ title, label, value, type: "number" });
    if (v && !isNaN(Number(v))) await runOn((t) => code(t, Number(v)))();
  };
  // one element itself, not a legend row or chart mark standing for a query
  const one = items.length === 1 && !opts.expr;
  const node = one && nodes ? renderer.nodes.get(nodeIds[0]) : undefined;
  const edge = one && edges ? renderer.edges.get(edgeIds[0]) : undefined;
  const directed = edgeIds.some((id) => renderer.edges.get(id)?.d);

  menuSwatches((c) => runOn((t) => `${t}.color = ${colorExpr(c)}`)());
  // a collapsed group: its own commands first
  if (node?.m) {
    act("Expand", runOn((t) => `expand(${t})`));
    if (node.m === 2) act("Ungroup (all the way down)", runOn((t) => `ungroup(${t})`));
    menuSub("Show as", (pop) => {
      act("Plain node", runOn((t) => `showGroupsAs("node", groups=${t})`), pop);
      act("Pie of a field…", async () => {
        const f = await pickNodeField("Show the group as a pie of");
        if (f) await runOn((t) => `showGroupsAs("pie", groups=${t}, by=${f})`)();
      }, pop);
      act("Thumbnail", runOn((t) => `showGroupsAs("thumbnail", groups=${t})`), pop);
      act("Hull", runOn((t) => `showGroupsAs("hull", groups=${t})`), pop);
      act("Matrix", runOn((t) => `showGroupsAs("matrix", groups=${t})`), pop);
    });
    menuSep();
  }

  // select
  act(items.length === 1 ? "Select" : "Select these", () => selectItems(items, false));
  act("Add to selection (sel)", () => selectItems(items, true));
  if (node) {
    menuSub("Select neighbors", (pop) => {
      for (const k of [1, 2, 3]) act(`Within ${k} step${k === 1 ? "" : "s"}`, runOn((t) => `select(${t}.neighbors(${k === 1 ? "" : `hops=${k}`}))`), pop);
    });
  }
  if (edge) {
    act("Select its two nodes", runOn((t) => `select((${t}.node1, ${t}.node2))`));
    const pair = (e: { s: number; t: number }) => e.s < e.t ? `${e.s},${e.t}` : `${e.t},${e.s}`;
    const same = [...renderer.edges.values()].filter((e) => e.v && pair(e) === pair(edge));
    if (same.length > 1) act(`Select parallel edges (${same.length})`, () => selectItems(same.map((e) => ["e", e.i] as Item), false));
  }
  act("Select similar…", () => void selectSimilar(nodeIds, edgeIds));

  // appearance
  menuSep();
  if (nodes) {
    menuSub(node ? "Label" : "Labels", (pop) => {
      act("Show labels", runOn((t) => `${t}.labelvisible = true`), pop);
      act("Hide labels", runOn((t) => `${t}.labelvisible = false`), pop);
      if (node) {
        act("Edit text…", async () => {
          const v = await ask({ title: "Label", label: "Text", value: node.l ?? node.name, allowEmpty: true });
          if (v !== null && v !== undefined) await runOn((t) => `${t}.label = ${JSON.stringify(v)}`)();
        }, pop);
      }
    });
    act("Size…", askNumber("Node size", "Size", "15", (t, v) => `${t}.size = ${v}`));
    menuSub("Shape", (pop) => {
      for (const [name] of SHAPES) if (name !== "image") act(name, runOn((t) => `${t}.style = "${name}"`), pop);
    });
  }
  if (edges) {
    act("Width…", askNumber("Edge width", "Width", "3", (t, v) => `${t}.width = ${v}`));
    menuSub("Line style", (pop) => {
      for (const s of LINE_STYLE_NAMES) act(s, runOn((t) => `${t}.linestyle = "${s}"`), pop);
    });
    if (directed) {
      menuSub("Arrowhead", (pop) => {
        for (const a of ARROWHEADS) act(a, runOn((t) => `${t}.arrowhead = "${a}"`), pop);
      });
    }
    menuSub("Curve", (pop) => {
      act("Straight", runOn((t) => `${t}.arc = 0`), pop);
      act("Arc to the left", runOn((t) => `${t}.arc = -25`), pop);
      act("Arc to the right", runOn((t) => `${t}.arc = 25`), pop);
    });
  }
  if (nodes) act("Duplicate", () => void duplicateSelection(nodeIds));

  // structure
  menuSep();
  if (node) {
    menuSub("Lay out around it", (pop) => {
      act("Radial", runOn((t) => `radialLayout(${t})`), pop);
      act("Focus rings", runOn((t) => `focusLayout(${t})`), pop);
      act("Tree from here", runOn((t) => `treeLayout(${t})`), pop);
      act("Bubble tree", runOn((t) => `bubbleTreeLayout(${t})`), pop);
    });
    act("Shortest path to…", async () => {
      const v = (await ask({ title: "Shortest path", label: "To the node named", value: "" }))?.trim();
      if (!v) return;
      const to = [...renderer.nodes.values()].find((n) => n.name === v || n.l === v);
      if (!to) return void (status.textContent = `No node named ${v}`);
      await runOn((t) => `select(shortestPath(${t}, ${nodeExpr(to.i)}))`)();
    });
  }
  if (nodes > 1 || (nodes && opts.expr)) {
    menuSub("Group", (pop) => {
      if (!opts.expr) act("New cluster…", () => void newCluster(nodeIds), pop);
      act("Encircle", runOn((t) => `encircle(${t})`), pop);
      act("Collapse into a group", runOn((t) => `collapse(${t})`), pop);
      act("Show as a matrix", runOn((t) => `matrixGroup(${t})`), pop);
    });
    menuSub("Lay out just these", (pop) => {
      act("In place, among their neighbors (ForceAtlas2)", runOn((t) => `layoutOnly(${t})`), pop);
      for (const [lay, label] of [["circleLayout", "Circle"], ["treeLayout", "Tree"], ["fcoseLayout", "fCoSE"],
        ["kkLayout", "Kamada–Kawai"], ["mdsLayout", "MDS"]]) {
        act(label, runOn((t) => `layoutOnly(${t}, ${lay})`), pop);
      }
    });
    menuSub("Align and distribute", (pop) => {
      for (const [side, label] of [["left", "Align left"], ["center", "Align centers"], ["right", "Align right"],
        ["top", "Align top"], ["middle", "Align middles"], ["bottom", "Align bottom"]]) {
        act(label, runOn((t) => `alignNodes("${side}", nodes=${t})`), pop);
      }
      act("Distribute horizontally", runOn((t) => `distributeNodes("x", nodes=${t})`), pop);
      act("Distribute vertically", runOn((t) => `distributeNodes("y", nodes=${t})`), pop);
    });
    act("New graph from these", runOn((t) => `subgraph(${t})`));
  }
  if (edges && directed) act("Reverse direction", runOn((t) => `reverseEdges(${t})`));
  if (edges) {
    if (edgeIds.some((id) => !renderer.edges.get(id)?.d)) act("Make directed", runOn((t) => `setDirected(${t})`));
    if (directed) act("Make undirected", runOn((t) => `setDirected(${t}, false)`));
  }

  // visibility, navigate
  menuSep();
  act("Hide", runOn((t) => `${t}.visible = false`));
  act("Delete", async () => {
    const ok = await runOn((t) => `remove(${t})`)();
    if (ok && items.some((i) => i[0] === "n" && renderer.selection.has(i[1]))) {
      renderer.setSelection([]);
      syncSelection([]);
    }
  });
  act("Center on", runOn((t) => `center(${t})`));

  // entries added from Python: NodeEditorPopup / EdgeEditorPopup / GraphElementPopup
  const scope = nodes && edges ? "ne" : nodes ? "n" : "e";
  const extra = customMenuItems.filter((i) => i.scope === scope);
  if (extra.length) {
    menuSep();
    for (const it of extra) act(it.label, () => uiEvent(it.id, "menuEvent", items));
  }
  const exprHere = menuExpr;
  menuSep();
  menuSub("More", (pop) => {
    if (one) act("Save as stamp", () => void saveStamp(items[0][0] as "n" | "e", items[0][1]), pop);
    act("Insert as code", () => insertItems(items, exprHere), pop);
    if (items.length === 1) {
      act("Show the code that changed it", async () => {
        const info = await request<Info | null>((id) => ({ type: "describe", id, kind: items[0][0] as "n" | "e", ident: items[0][1] }));
        const newest = info?.prov?.[0];
        if (!newest) term.note("No console cell has changed it (it is as loaded).");
        else if (!term.reveal(newest[1])) term.note(`[${newest[1]}] ${newest[2]} (no longer in the console)`);
      }, pop);
    }
    act("Assign to variable…", async () => {
      const name = await ask({ title: "Assign to a variable", note: `${items.length === 1 ? "This item" : `These ${items.length} items`} will be available in the console under this name.`, label: "Name", value: "foo", ok: "Assign" });
      if (!name) return;
      if (!/^[A-Za-z_]\w*$/.test(name.trim()) || PY_KEYWORDS.has(name.trim())) {
        term.error(`invalid variable name: ${name}`);
        return;
      }
      await runOn((t) => `${name.trim()} = ${t}`)();
    }, pop);
  });
  placeMenu(x, y);
}

/** Layout commands run from the Layout menu, the latest first, for the empty canvas's menu. */
const recentLayouts: HTMLButtonElement[] = [];
for (const b of document.querySelectorAll<HTMLButtonElement>(".menubar .menu-root")) {
  if (b.querySelector(".menu-title")?.textContent !== "Layout") continue;
  b.querySelector(".menu-pop")!.addEventListener("click", (ev) => {
    const it = (ev.target as HTMLElement).closest<HTMLButtonElement>("button[data-run], button[data-run-sel], button[data-run-field]");
    if (!it) return;
    recentLayouts.splice(0, recentLayouts.length, it, ...recentLayouts.filter((x) => x !== it).slice(0, 4));
  });
}

/** Right-click on the empty canvas: fit, add a node or a note there, paste, select, lay out, export. */
function openCanvasMenu(x: number, y: number) {
  hideTip();
  menuExpr = null;
  menu.replaceChildren();
  const head = document.createElement("div");
  head.className = "menu-head";
  head.textContent = `graph (${renderer.nodes.size} nodes)`;
  menu.append(head);
  const r = $("#graph").getBoundingClientRect();
  const at = renderer.toWorld(x - r.left, y - r.top);
  const act = (label: string, fn: () => unknown, to: HTMLElement = menu) => menuButton(to, label, fn);
  const click = (sel: string) => () => $<HTMLButtonElement>(sel).click();
  act("Fit graph", click("#center"));
  act("Add a node here", async () => {
    const v = freeNodeName();
    await term.submit(`${newNodeCode(v, at.x, at.y)}; select(${v})`, EDIT);
    givenNames.delete(v);
  });
  act("Add a note here…", () => writeNote([at.x, at.y], null, null, null));
  act("Paste data…", click("#paste-data"));
  menuSep();
  act("Select all nodes", () => term.submit("select(g.nodes)", QUIET));
  if (renderer.selection.size || renderer.edgeSelection.size) act("Clear selection", click("#clear-sel"));
  menuSep();
  menuSub("Layout", (pop) => {
    for (const b of recentLayouts) act(b.textContent ?? "", () => b.click(), pop);
    if (!recentLayouts.length) act("ForceAtlas2", () => term.submit("forceAtlas2Layout()", QUIET), pop);
    act("Choose the best layout…", click("[data-best=bestLayout]"), pop);
  });
  menuSub("Export view", (pop) => {
    act("Image (PNG)", click("#png"), pop);
    act("Vector image (SVG)", click("#svg"), pop);
    act("PDF", () => term.submit(`exportPDF("graph.pdf")`, QUIET), pop);
  });
  placeMenu(x, y);
}

/** Right-click on a shape around a group (encircle): rename its label, or delete it.
 *  Both run as cells, so they show in the history and undo. */
function openHullMenu(id: number, x: number, y: number) {
  hideTip();
  menuExpr = null;
  menu.replaceChildren();
  const rec = renderer.hullRec(id);
  const label = rec?.lb;
  const hull = `getConvexHull(${id})`;
  const head = document.createElement("div");
  head.className = "menu-head";
  head.textContent = `${label ? `shape ${id}: ${label}` : `shape ${id}`} (${rec?.nodes.length ?? 0} nodes)`;
  menu.append(head);
  const run = (code: string) => term.submit(code, QUIET);
  menuSwatches((c) => run(`${hull}.color = ${colorExpr(c)}.alpha(60)`));
  const act = (text: string, fn: () => unknown) => menuButton(menu, text, fn);
  act("Select its nodes", () => selectHull(id, false));
  menuSep();
  act(label ? "Rename…" : "Add a label…", async () => {
    const v = await ask({ title: label ? "Rename shape" : "Label shape", label: "Label", value: label ?? "", allowEmpty: !!label,
      note: label ? "Leave it empty to remove the label." : undefined });
    if (v === null || v === undefined) return;
    const text = v.trim();
    await run(`${hull}.label = ${text ? JSON.stringify(text) : "None"}`);
  });
  menuChips("Shape", ["hull", "ellipse", "box", "roundbox", "blob", "bubble", "map", "line"], rec?.sh ?? "hull", (v) => run(`${hull}.shape = "${v}"`));
  if (label) {
    menuChips("Label", ["auto", "top", "bottom", "left", "right", "center"], rec?.la ? "" : rec?.lp ?? "auto",
      (v) => run(`${hull}.labelpos = "${v}"`));
  }
  menuSep();
  act("Hide", async () => {
    if (await run(`${hull}.visible = false`)) status.textContent = `Shape ${id} hidden: Edit → Show hidden shapes brings it back`;
  });
  act("Delete", () => run(`removeConvexHull(${id})`));
  placeMenu(x, y);
}

let menuReturnFocus: Element | null = null;
/** Show the menu at (x, y), its commands as menuitems, and focus the first command. */
function placeMenu(x: number, y: number) {
  if (menu.hidden) menuReturnFocus = document.activeElement;
  menu.hidden = false;
  const r = menu.getBoundingClientRect();
  menu.style.left = `${Math.min(x, window.innerWidth - r.width - 8)}px`;
  menu.style.top = `${Math.min(y, window.innerHeight - r.height - 8)}px`;
  // submenus open to the left when there's no room on the right
  menu.classList.toggle("flip", r.left + r.width * 2 + 16 > window.innerWidth);
  for (const b of menu.querySelectorAll(":scope > button, .ctx-sub > button, .ctx-pop > button")) b.setAttribute("role", "menuitem");
  menuCommands()[0]?.focus({ preventScroll: true });
}
/** The menu's commands (not its swatches or chips), in order. */
const menuCommands = () => [...menu.querySelectorAll<HTMLButtonElement>(":scope > button, :scope > .ctx-sub > button")];
// ↑ ↓ Home End move between the commands (as in the menubar), → ← into and out of a submenu;
// Esc closes (the document handler below)
menu.addEventListener("keydown", (ev) => {
  const active = document.activeElement as HTMLButtonElement | null;
  const pop = active?.closest<HTMLElement>(".ctx-pop");
  if (ev.key === "ArrowRight" && active?.classList.contains("ctx-sub-title")) {
    ev.preventDefault();
    active.nextElementSibling?.querySelector<HTMLButtonElement>("button")?.focus();
    return;
  }
  if (ev.key === "ArrowLeft" && pop) {
    ev.preventDefault();
    (pop.previousElementSibling as HTMLElement).focus();
    return;
  }
  const list = pop ? [...pop.querySelectorAll<HTMLButtonElement>(":scope > button")] : menuCommands();
  const j = list.indexOf(active as HTMLButtonElement);
  const k = { ArrowDown: j + 1, ArrowUp: (j < 0 ? 0 : j) - 1 + list.length, Home: 0, End: list.length - 1 }[ev.key];
  if (k === undefined || !list.length) return;
  ev.preventDefault();
  list[k % list.length].focus();
});

/** A row of color swatches in the open menu. */
function menuSwatches(pick: (c: string) => unknown) {
  const sw = document.createElement("div");
  sw.className = "swatches";
  for (const c of SWATCHES) {
    const b = document.createElement("button");
    b.title = c;
    b.setAttribute("aria-label", c);
    b.style.background = c === "dandelion" ? "#fcd870" : c === "cornflowerblue" ? "#9ceefd" : c;
    b.onclick = async () => {
      closeMenu();
      await pick(c);
    };
    sw.append(b);
  }
  menu.append(sw);
}

/** A row of choices in the open menu, the current one pressed. */
function menuChips(title: string, options: string[], current: string, pick: (v: string) => unknown) {
  const row = document.createElement("div");
  row.className = "menu-chips";
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", title);
  const t = document.createElement("span");
  t.textContent = title;
  row.append(t);
  for (const v of options) {
    const b = document.createElement("button");
    b.textContent = v;
    b.setAttribute("aria-pressed", String(v === current));
    b.onclick = async () => {
      closeMenu();
      await pick(v);
    };
    row.append(b);
  }
  menu.append(row);
}

/** Click on a shape: select its nodes (shift: add them). Dragging the shape then moves them. */
function selectHull(id: number, add: boolean) {
  const ids = (renderer.hullRec(id)?.nodes ?? []).filter((n) => renderer.nodes.get(n)?.v);
  renderer.setSelection(new Set([...(add ? renderer.selection : []), ...ids]));
  syncSelection([...renderer.selection]);
  status.textContent = `${renderer.selection.size} selected (shape ${id}) — drag the shape to move them; sel in the console`;
}

/** Right-click on a drawing: edit its text, color, size; delete it. */
function openDrawingMenu(id: number, x: number, y: number) {
  const d = renderer.drawingRec(id);
  if (!d) return;
  hideTip();
  menuExpr = null;
  menu.replaceChildren();
  const ref = `getDrawing(${id})`;
  const head = document.createElement("div");
  head.className = "menu-head";
  head.textContent = d.k === "text" ? `note ${id}: ${d.t.length > 24 ? d.t.slice(0, 23) + "…" : d.t}` : `drawing ${id}: ${d.k}`;
  menu.append(head);
  const run = (code: string) => term.submit(code, QUIET);
  menuSwatches((c) => run(`${ref}.color = ${colorExpr(c)}`));
  const act = (text: string, fn: () => unknown) => menuButton(menu, text, fn);
  if (d.k === "text") {
    act("Edit text…", async () => {
      const v = await ask({ title: "Edit note", label: "Text", value: d.t });
      if (v) await run(`${ref}.text = ${JSON.stringify(v)}`);
    });
    menuChips("Size", ["10", "14", "20", "28"], String(d.s), (v) => run(`${ref}.size = ${v}`));
  } else {
    menuChips("Width", ["1", "1.5", "3", "5"], String(d.w), (v) => run(`${ref}.width = ${v}`));
    menuChips("Style", ["solid", "dashed", "dotted"], d.st, (v) => run(`${ref}.style = "${v}"`));
    if (d.k === "line") act(d.ar ? "Remove the arrowhead" : "Add an arrowhead", () => run(`${ref}.arrow = ${d.ar ? "false" : "true"}`));
  }
  menuSep();
  act("Delete", () => run(`removeDrawing(${id})`));
  placeMenu(x, y);
}

/** The Note tool: a click writes a note (pinned to the node under it); a drag draws an
 *  arrow from the note to what it points at (pinned to that node, when it ends on one). */
async function writeNote(from: [number, number], to: [number, number] | null, fromHit: Hit, toHit: Hit) {
  const text = (await ask({ title: to ? "Arrow with a note" : "Note", label: to ? "Note (may be empty)" : "Note", value: "", allowEmpty: !!to }))?.trim();
  if (!to) {
    if (!text) return;
    const t = JSON.stringify(text);
    const on = fromHit ? spellItems([[fromHit.kind, fromHit.id]]) : null;   // on a node or edge: pinned to it
    await term.submit(on ? `drawText(${on}, ${t})` : `drawText(${fmtNum(from[0], false)}, ${fmtNum(from[1], false)}, ${t})`, EDIT);
    return;
  }
  if (text === undefined) return;
  const n = toHit?.kind === "n" ? renderer.nodes.get(toHit.id) : null;
  const e = toHit?.kind === "e" ? renderer.edges.get(toHit.id) : null;
  let [x1, y1] = from, [x2, y2] = to;
  let on = "";
  if (e) {
    // pinned to the edge it points at: measured from the middle of its ends, which it follows
    const a = renderer.nodes.get(e.s), b = renderer.nodes.get(e.t);
    if (a && b) {
      const cx = (a.x + a.w / 2 + b.x + b.w / 2) / 2, cy = (a.y + a.h / 2 + b.y + b.h / 2) / 2;
      [x1, y1, x2, y2] = [x1 - cx, y1 - cy, x2 - cx, y2 - cy];
      on = `, on=${spellItems([["e", toHit!.id]])}`;
    }
  } else if (n) {
    // pinned to the node it points at, stopping at its edge
    const cx = n.x + n.w / 2, cy = n.y + n.h / 2;
    const dx = x1 - cx, dy = y1 - cy, len = Math.hypot(dx, dy) || 1, r = Math.max(n.w, n.h) / 2 + 3;
    [x1, y1, x2, y2] = [dx, dy, (dx / len) * r, (dy / len) * r];
    on = `, on=${nodeExpr(toHit!.id)}`;
  }
  const f = (v: number) => fmtNum(v, false);
  const lines = [`drawLine(${f(x1)}, ${f(y1)}, ${f(x2)}, ${f(y2)}, arrow=true${on})`];
  // the note sits just beyond the arrow's tail
  const len = Math.hypot(x1 - x2, y1 - y2) || 1;
  if (text) lines.push(`drawText(${f(x1 + ((x1 - x2) / len) * 12)}, ${f(y1 + ((y1 - y2) / len) * 12)}, ${JSON.stringify(text)}${on})`);
  await term.submit(lines.join("\n"), EDIT);
}

function closeMenu() {
  if (menu.hidden) return;
  menu.hidden = true;
  // back to where focus was (or the page, so the graph's keys work), unless it already moved on
  if (!document.activeElement || document.activeElement === document.body || menu.contains(document.activeElement)) {
    const back = menuReturnFocus as HTMLElement | null;
    if (back?.isConnected && back !== document.body) back.focus({ preventScroll: true });
    else (document.activeElement as HTMLElement | null)?.blur();
  }
  menuReturnFocus = null;
}

document.addEventListener("pointerdown", (ev) => {
  if (!menu.hidden && !menu.contains(ev.target as Node)) closeMenu();
});
document.addEventListener("keydown", (ev) => {
  if (ev.key !== "Escape") return;
  if (!menu.hidden) {
    closeMenu();
    return;
  }
  if (renderer.cancelDrag()) return;
  if (!$("#console").contains(ev.target as Node)) {
    // each Esc undoes one thing and, in Edit mode, says which (Esc never leaves Edit mode)
    const editing = editBtn.getAttribute("aria-pressed") === "true";
    const say = (text: string) => editing && notice(text);
    if (layoutLooping) { void term.submit("stopLayout()", QUIET); return; }
    if (tool === "lens" && lens.release()) return;
    if (tool === "addedge" && pathStart !== null) {   // drop the pending edge start, stay in the tool
      pathStart = null;
      renderer.setFocus(null);
      setTool("addedge");
      say("Esc: edge start dropped (still adding edges)");
      return;
    }
    if (tool !== "select") {
      setTool("select");
      say("Esc: back to Select");
    } else if (renderer.focused !== null) renderer.setFocus(null);
    else if (renderer.selection.size || renderer.edgeSelection.size || renderer.hullSelection.size) {
      clearSelection();
      say("Esc: selection cleared");
    } else say("Nothing to cancel · the Edit button (top toolbar) leaves Edit mode");
  }
});

// ---- toolbar ------------------------------------------------------------------------
$("#open").addEventListener("click", () => $<HTMLInputElement>("#file").click());
$<HTMLInputElement>("#file").addEventListener("change", async (ev) => {
  const input = ev.target as HTMLInputElement;
  const files = Array.from(input.files ?? []);
  input.value = "";
  for (const file of files) await openFile(file);
});

const LOADERS: [RegExp, string][] = [
  [/\.(py|gy)$/i, "execfile"],
  [/\.guess$/i, "makeFromSession"],
  // every graph format: makeFromFile picks the reader by extension, or by
  // content when the extension doesn't say (.xml, .txt, .json)
  [/\.(gz|bz2|xz|zst|zip|gt|gdf|gephi|bib|tgf|lgl|dimacs|vna|tlp|mat|dat|pdb|cif|net|paj|graphml|xml|gml|dot|gv|mmd|mermaid|dl|gexf|csv|tsv|txt|tab|json|xlsx|xlsm|xpt|rda|rdata|rds|ttl|nt|n3|rdf|owl|sif|nnf|cyjs|cx|cx2|xgmml|cys|mitab|psimitab|mif|psi|sbml|kgml|gpml|biopax)$/i, "makeFromFile"],
];

/** Put a file the user gave into the session. On the web it goes in upload/ and is kept
 *  in this browser (IndexedDB), so a later visit can read "upload/foo.net" again; the
 *  desktop app reads files from disk, so it keeps the name alone. keep=false: not kept. */
async function putFile(file: File, keep = true): Promise<{ name: string; data: Uint8Array }> {
  const base = file.name.replace(/[^\w.\-]/g, "_");
  const name = keep && location.protocol !== "guess:" ? `upload/${base}` : base;
  const data = new Uint8Array(await file.arrayBuffer());
  await request((id) => ({ type: "writeFile", id, name, data }));
  if (name !== base && !(await store.set(name, data)))
    term.note(`${name} is in this session but couldn't be kept in this browser (storage full or blocked): it'll be gone after a reload`);
  return { name, data };
}

/** Files kept by putFile, back into the session (at start-up, before the saved session needs them). */
async function restoreUploads() {
  for (const [name, data] of await store.entries<Uint8Array>("upload/"))
    await request((id) => ({ type: "writeFile", id, name, data }));
}

/** boot: opened by start-up itself (?load=), so its commands don't wait for start-up to finish */
async function openFile(file: File, keep = true, boot = false) {
  const { name, data } = await putFile(file, keep);
  // files that add to this graph (Pajek .clu, .vec, ...) or could mean several things: see fileuses.py
  const uses = await request<[string, string][]>((id) => ({ type: "query", id, what: "fileUses", kind: name }));
  if (uses.length) {
    const code = uses.length === 1 ? uses[0][1] : await choose({
      title: `Open ${name.replace(/^upload\//, "")} as…`,
      note: "This file could be read more than one way.",
      choices: uses.map(([label, code]) => ({ label, value: code })),
    });
    if (code) await term.submit(code, { boot });
    else term.note(`Saved ${name} without opening it; read it by name later`);
    return;
  }
  const loader = LOADERS.find(([re]) => re.test(name));
  const cells = loader?.[1] === "execfile" ? scriptCells(new TextDecoder().decode(data)) : null;
  if (cells) {
    // a script with `# %%` cells (saveHistory() writes them): run it as those cells, stopping at a failure
    for (const c of cells) if (!(await term.submit(c, { boot }))) break;
    return;
  }
  if (loader) await term.submit(`${loader[1]}(${JSON.stringify(name)})`, { ...QUIET, boot });
  else term.note(`Saved ${name} — use it by name, e.g. setBackgroundImage("${name}") or bob.image = "${name}"`
    + (name.startsWith("upload/") ? ". It's kept in this browser for later visits (File → Files… removes it)." : ""));
}

// drag and drop files onto the page
document.addEventListener("dragover", (ev) => ev.preventDefault());
// files dropped while GUESS is still starting wait here; onReady opens them after the saved session
let started = false;
const earlyDrops: File[] = [];
document.addEventListener("drop", async (ev) => {
  ev.preventDefault();
  const files = Array.from(ev.dataTransfer?.files ?? []);
  if (!started) {
    earlyDrops.push(...files);
    status.textContent = `${files.map((f) => f.name).join(", ")} will open once GUESS has started…`;
    return;
  }
  for (const file of files) await openFile(file);
});

// ---- legends ------------------------------------------------------------------------
const hex = (c: number) => "#" + c.toString(16).padStart(6, "0");

/** Numbers on a gradient legend: at most 4 significant digits (23104.45… → 23,100). */
function legendNumber(v: number): string {
  if (!Number.isFinite(v)) return String(v);
  return Number(v.toPrecision(4)).toLocaleString(undefined, { maximumFractionDigits: 4 });
}

/** What a legend row stands for: legendFor rows carry ids; rows added by hand
 *  match the visible elements drawn in their color; "… N more" the rest. */
function legendItems(e: LegendEntry, lg: LegendRec): Item[] {
  if (e.ids) return e.ids.filter((i) => (e.ik === "e" ? renderer.edges : renderer.nodes).has(i)).map((i) => [e.ik ?? "n", i] as Item);
  if (e.k === "n") return [...renderer.nodes.values()].filter((n) => n.v && n.c === e.c).map((n) => ["n", n.i] as Item);
  if (e.k === "e") return [...renderer.edges.values()].filter((x) => x.v && x.c === e.c).map((x) => ["e", x.i] as Item);
  void lg;
  return [];
}

// legends the user expanded ("… N more"), by id; kept across re-renders
const expandedLegends = new Set<number>();
// legends folded to one line, by id
const foldedLegends = new Set<number>();
let lastLegends: LegendRec[] = [];

/** A clip-path for a node style drawn as a regular polygon, corner at the top
 *  (triangle 11, diamond 12, hexagon 13, octagon 14, polygon(k) = 100 + k), else null. */
function shapeClip(s: number): string | null {
  const k = ({ 11: 3, 12: 4, 13: 6, 14: 8 } as Record<number, number>)[s] ?? (s > 102 && s <= 164 ? s - 100 : 0);
  if (!k) return null;
  const pts = Array.from({ length: k }, (_, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / k;
    return `${(50 + 50 * Math.cos(a)).toFixed(1)}% ${(50 + 50 * Math.sin(a)).toFixed(1)}%`;
  });
  return `polygon(${pts.join(", ")})`;
}

function renderLegends(legends: LegendRec[]) {
  legendRows = [];
  lastLegends = legends;
  const host = $("#legends");
  // keep each legend's scroll position across re-renders
  const scrolls = new Map([...host.querySelectorAll<HTMLElement>(".legend")].map((b) => [Number(b.dataset.i), b.scrollTop]));
  host.replaceChildren();
  for (const id of [...expandedLegends]) if (!legends.some((lg) => lg.i === id)) expandedLegends.delete(id);
  for (const id of [...foldedLegends]) if (!legends.some((lg) => lg.i === id)) foldedLegends.delete(id);
  for (const lg of legends) {
    if (!lg.entries.length && !lg.ramp) continue;
    const box = document.createElement("div");
    box.className = "legend";
    box.dataset.i = String(lg.i);
    const expanded = expandedLegends.has(lg.i);
    const close = document.createElement("button");
    close.className = "legend-close";
    close.textContent = "×";
    close.title = `Remove this legend (removeLegend(${lg.i}))`;
    close.setAttribute("aria-label", "Remove legend");
    close.addEventListener("click", () => void term.submit(`removeLegend(${lg.i})`, QUIET));
    // fold to one line (and back), kept across re-renders
    const folded = foldedLegends.has(lg.i);
    const fold = document.createElement("button");
    fold.className = "legend-fold";
    fold.textContent = folded ? "▸" : "▾";
    fold.title = folded ? "Expand this legend" : "Collapse this legend";
    fold.setAttribute("aria-label", fold.title);
    fold.setAttribute("aria-expanded", String(!folded));
    fold.addEventListener("click", () => {
      if (folded) foldedLegends.delete(lg.i);
      else foldedLegends.add(lg.i);
      renderLegends(lastLegends);
    });
    const tools = document.createElement("div");
    tools.className = "legend-tools";
    tools.append(fold, close);
    box.append(tools);
    if (folded) {
      box.classList.add("folded");
      const name = lg.ramp?.title || lg.auto?.title || lg.auto?.field;
      const rows = lg.entries.filter((e) => e.k !== "x").length;
      const t = document.createElement("div");
      t.className = "legend-folded";
      t.textContent = name ? `Legend: ${name}` : `Legend (${rows} entr${rows === 1 ? "y" : "ies"})`;
      t.title = "Expand";
      t.addEventListener("click", () => fold.click());
      box.append(t);
      host.append(box);
      continue;
    }
    if (lg.ramp) {
      const bar = document.createElement("div");
      bar.className = "ramp";
      const stops = lg.ramp.stops?.length ? lg.ramp.stops.map(([at, c]) => `${hex(c)} ${(at * 100).toFixed(1)}%`).join(", ")
        : `${hex(lg.ramp.from)}, ${hex(lg.ramp.to)}`;
      bar.style.background = `linear-gradient(to right, ${stops})`;
      const ends = document.createElement("div");
      ends.className = "ramp-ends";
      ends.innerHTML = "<span></span><span></span>";
      ends.children[0].textContent = legendNumber(lg.ramp.min);
      ends.children[1].textContent = legendNumber(lg.ramp.max);
      if (lg.ramp.title) {
        const t = document.createElement("div");
        t.className = "ramp-title";
        t.textContent = lg.ramp.title;
        box.append(t);
      }
      box.append(bar);
      // GradientLegend(…, lo, hi, ticks): tick marks along the ramp
      const span = lg.ramp.max - lg.ramp.min;
      if (lg.ramp.ticks && span > 0 && span / lg.ramp.ticks <= 50) {
        const ticks = document.createElement("div");
        ticks.className = "ramp-ticks";
        const first = Math.ceil(lg.ramp.min / lg.ramp.ticks) * lg.ramp.ticks;
        for (let v = first; v <= lg.ramp.max + 1e-9; v += lg.ramp.ticks) {
          const t = document.createElement("span");
          t.style.left = `${((v - lg.ramp.min) / span) * 100}%`;
          ticks.append(t);
        }
        box.append(ticks);
      }
      box.append(ends);
    }
    // legendFor(…, encoding=…): a heading says what the swatches show
    if (lg.auto?.enc && !lg.ramp) {
      const t = document.createElement("div");
      t.className = "ramp-title";
      t.textContent = lg.auto.title || `${lg.auto.field} (${lg.auto.enc === "size" ? (lg.auto.kind === "edge" ? "width" : "size") : "shape"})`;
      box.append(t);
    }
    const zmax = Math.max(0, ...lg.entries.map((e) => e.z ?? 0));
    for (const e of lg.entries) {
      if (e.hid && !expanded) continue;
      const row = document.createElement("div");
      row.className = "legend-row";
      const sw = document.createElement("span");
      sw.className = `sw sw-${e.k}` + (e.k === "n" && (e.s === 2 || e.s === 5 || e.s === 9) ? " round" : "");
      sw.style.setProperty("--c", hex(e.c));
      sw.style.opacity = String(e.k === "h" ? Math.max(e.a, 0.35) : e.a);
      if (e.k === "e") sw.style.setProperty("--w", `${Math.min(Math.max(e.w ?? 2, 1), 8)}px`);
      if (e.k === "e" && e.mk) {
        sw.style.position = "relative";
        sw.innerHTML = `<svg width="18" height="14" viewBox="0 0 18 14" aria-hidden="true" style="position:absolute;left:0;top:50%;margin-top:-7px;overflow:visible">${legendMark(e, 9, 7, getComputedStyle(document.body).backgroundColor)}</svg>`;
      }
      if (e.k === "n" && e.s !== undefined) {
        const clip = shapeClip(e.s);
        if (clip) sw.style.clipPath = clip;
        else if (e.s === 3) sw.style.borderRadius = "25%";
      }
      // sizes: proportional to the legend's largest (a node 28px across, an edge 12px wide)
      if (e.z !== undefined && zmax > 0) {
        if (e.k === "e") sw.style.setProperty("--w", `${Math.max(1, (12 * e.z) / zmax)}px`);
        else {
          const px = Math.max(3, (28 * e.z) / zmax);
          sw.style.width = sw.style.height = `${px}px`;
          sw.style.margin = `0 ${(28 - px) / 2}px`;     // centered in a 28px column, so the labels line up
        }
      }
      const t = document.createElement("span");
      t.textContent = e.t;
      if (e.more && expanded) {
        const listed = lg.entries.filter((x) => x.k !== "x").length;
        const unlisted = lg.entries.some((x) => x.k === "x" && x.hid);    // over 300 groups
        t.textContent = unlisted ? `${listed} largest shown` : `all ${listed} shown`;
      }
      row.append(sw, t);
      if (e.more) {
        // "… N more": click to list every group (scrolls when long); again to collapse
        const toggle = document.createElement("button");
        toggle.className = "legend-more";
        toggle.textContent = expanded ? "Show fewer" : "List all";
        toggle.addEventListener("click", () => {
          if (expanded) expandedLegends.delete(lg.i);
          else expandedLegends.add(lg.i);
          renderLegends(lastLegends);
        });
        row.append(toggle);
      }
      // live rows: hover highlights what the row stands for; right-click acts on it
      const items = legendItems(e, lg);
      if (items.length) {
        legendRows.push({ row, items: () => legendItems(e, lg) });
        row.classList.add("live");
        row.title = `${items.length} ${items[0][0] === "n" ? "node" : "edge"}${items.length === 1 ? "" : "s"} · right-click for actions`;
        row.addEventListener("mouseenter", () => highlightItems(legendItems(e, lg)));
        row.addEventListener("mouseleave", () => highlightItems(null));
        row.addEventListener("click", (ev) => {
          if (ev.altKey) void insertItems(legendItems(e, lg), e.q ? `(${e.q})` : null);
        });
        row.addEventListener("contextmenu", (ev) => {
          ev.preventDefault();
          highlightItems(null);
          openMenu(legendItems(e, lg), ev.clientX, ev.clientY, e.q ? { expr: `(${e.q})`, title: e.t } : { title: e.t });
        });
      }
      box.append(row);
    }
    host.append(box);
    box.scrollTop = scrolls.get(lg.i) ?? 0;
    // a legend taller than its share of the graph scrolls, so it must take the wheel
    requestAnimationFrame(() => box.classList.toggle("scrolls", box.scrollHeight > box.clientHeight + 1));
  }
}

$("#sample").addEventListener("click", () => term.submit(`makeFromGDF("sample.gdf")`, QUIET));
$("#save").addEventListener("click", () => term.submit(`saveSession("session.guess")`, QUIET));
// hover lines between the console's text and the graph (View → Hover lines; off by default)
const tethers = new Tethers(renderer, $("#graph"), $("#console"), (items) => dock.tetherSources(items));
const minimap = new Minimap($("#graph"), renderer);
$("#btn-minimap").setAttribute("aria-pressed", String(minimap.on));
$("#btn-minimap").addEventListener("click", () => void term.submit(`overviewMap(${minimap.on ? "false" : "true"})`, EDIT));   // hidden cell, still in history()
$("#btn-tethers").setAttribute("aria-pressed", String(tethers.on));
$("#btn-tethers").addEventListener("click", () => void tethers.toggle());
window.addEventListener(SETTINGS_EVENT, () => $("#btn-tethers").setAttribute("aria-pressed", String(tethers.on)));
$("#curved").addEventListener("click", () => term.submit(`curvedEdges(${renderer.curvature > 0 ? "false" : "true"})`, QUIET));
$("#lombardi-live").addEventListener("click", () =>
  term.submit(`lombardiEdges(live=${$("#lombardi-live").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
// a layout that keeps running between cells (forceAtlas2Layout(continuous=true), ...)
let layoutLooping = false;
let holdFrame = 0;
let holdActive = false;
let holdLatest: number[] = [];
$("#pull-components").addEventListener("click", () =>
  void term.submit(`pullComponents(${$("#pull-components").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
$("#layout-loop").addEventListener("click", () => term.submit(layoutLooping ? "stopLayout()" : "forceAtlas2Layout(continuous=true)", QUIET));
$("#center").addEventListener("click", () => term.submit("center()", QUIET));
// ---- light / dark theme: dark by default; Automatic follows the system (Edit → Settings) -----
{
  type Theme = "auto" | "light" | "dark";
  const KEY = "guess.theme";
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  let theme: Theme = "dark";
  try {
    const t = localStorage.getItem(KEY);
    if (t === "light" || t === "auto") theme = t;
  } catch {
    /* storage unavailable */
  }
  // the theme styles the app; a display background (setDisplayBackground) changes only the
  // graph, whose labels and default colors suit that background's lightness (renderer)
  const apply = () => {
    if (theme === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = theme;
    renderer.setTheme(theme === "dark" || (theme === "auto" && system.matches));
  };
  system.addEventListener("change", apply);
  setSettingsHost({
    startFresh: () => void freshStart(),
    theme: () => theme,
    setTheme: (t) => {
      theme = t;
      try {
        if (theme === "dark") localStorage.removeItem(KEY);
        else localStorage.setItem(KEY, theme);
      } catch {
        /* storage unavailable */
      }
      apply();
    },
    background: () => renderer.background,
    pathColor: () => pathColor,
    setPathColor: (c) => {
      pathColor = c;
      localStorage.setItem("guess.pathColor", c);
    },
    setBackground: (c) => void term.submit(`setDisplayBackground(${c ? `"${c}"` : "None"})`, QUIET),
    labelFont: () => renderer.labelFont,
    setLabelFont: (f, w) => void term.submit(f ? `labelFont(${JSON.stringify(f)}${w !== "normal" ? `, weight=${/^\d+$/.test(w) ? w : JSON.stringify(w)}` : ""})` : "labelFont()", QUIET),
    console: term,
    rColorNames,
    setRColorNames: (on) => {
      try {
        localStorage.setItem("guess.colorNames", on ? "r" : "default");
      } catch { /* storage unavailable: this visit only */ }
      void term.submit(`colorNames("${on ? "r" : "default"}")`, QUIET);
    },
  });
  themeReady = apply;
  themeChoice = (t) => {
    theme = t;
    apply();
  };
}

// ---- menus ---------------------------------------------------------------------------
const DRAWN = new Set(["x", "y", "visible", "color", "strokecolor", "strokewidth", "labelcolor", "fixed", "style",
  "width", "height", "label", "labelvisible", "labelpos", "labelsize", "image"]);
/** Ask for one of the graph's own node fields or degrees, not how nodes are drawn (x, color, width, ...),
 *  numeric ones only if asked; its Gython spelling, or null (none, or cancelled). */
async function pickNodeField(title: string, numeric = false): Promise<string | null> {
  const fields = (await loadFields("n")).filter((f) => !DRAWN.has(f.name) && (!numeric || f.numeric));
  if (!fields.length) {
    status.textContent = `This graph has no ${numeric ? "numeric " : ""}node fields to use here`;
    return null;
  }
  const f = await choose({ title, choices: fields.map((x) => ({ label: x.name, value: x.name })) });
  return f ? (/^[A-Za-z_]\w*$/.test(f) ? f : pyLit(f)) : null;
}
/** Items that act on the selection are marked disabled while it can't serve them, with the
 *  reason as their tooltip (aria-disabled, not disabled: the tooltip shows and keys still reach them). */
function syncMenuState() {
  // Centrality › Betweenness, approximate: offered only where exact betweenness gets slow
  const small = renderer.nodes.size < 20000;
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-large]")) {
    b.disabled = small;
    b.style.display = small ? "none" : "";   // menu buttons are display: block, which beats [hidden]
  }
  // Draw groups as: checked when every collapsed group is drawn that way (none when they differ)
  const kinds = new Set<string>();
  for (const nd of renderer.nodes.values()) if (nd.m && nd.v) kinds.add(nd.mx ? "matrix" : nd.gk ?? "node");
  const kind = kinds.size === 1 ? [...kinds][0] : null;
  for (const b of document.querySelectorAll<HTMLElement>("[data-group-show]")) b.setAttribute("aria-checked", String(b.dataset.groupShow === kind));
  const n = renderer.selection.size, any = n + renderer.edgeSelection.size;
  for (const b of document.querySelectorAll<HTMLButtonElement>(".menubar [data-run-sel]:not([data-run-none]), #delete-sel, #clear-sel")) {
    const code = b.dataset.runSel ?? "";
    const why = code.includes("{second}") && n < 2 ? "Select two nodes first (shift-click the second)"
      : code.includes("{first}") && !n ? "Select a node first"
      : !any ? "Nothing selected: click a node, or shift-drag a box" : "";
    b.dataset.tip ??= b.title;
    b.title = why || b.dataset.tip;
    if (why) b.setAttribute("aria-disabled", "true");
    else b.removeAttribute("aria-disabled");
  }
}
/** Wire a menu (title + pop-up) so it opens, closes and moves like the others
 *  (apps add their own with ui.menubar). */
let wireMenuRoot: (r: HTMLElement) => void = () => {};
{
  const visibleRoots = () => [...document.querySelectorAll<HTMLElement>(".menubar .menu-root")].filter((r) => !r.hidden);
  let openRoot: HTMLElement | null = null;
  const pop = (r: HTMLElement) => r.querySelector<HTMLElement>(".menu-pop")!;
  const title = (r: HTMLElement) => r.querySelector<HTMLElement>(".menu-title")!;
  // items the keyboard can reach: the menu's own, plus those of an open submenu
  const items = (r: HTMLElement) => [...pop(r).querySelectorAll<HTMLButtonElement>("button:not([disabled])")]
    .filter((b) => !b.closest(".menu-sub-pop[hidden]"));
  // close every submenu but `except` and the submenus around it
  const closeSubs = (r: HTMLElement, except?: Element | null) => {
    for (const sp of pop(r).querySelectorAll<HTMLElement>(".menu-sub-pop")) {
      if (except && sp.parentElement?.contains(except)) continue;
      sp.hidden = true;
      sp.parentElement?.querySelector(".menu-sub-title")?.setAttribute("aria-expanded", "false");
    }
  };
  const openSub = (r: HTMLElement, sub: HTMLElement, focusFirst = false) => {
    closeSubs(r, sub);
    const sp = sub.querySelector<HTMLElement>(".menu-sub-pop")!;
    sp.hidden = false;
    sub.querySelector(".menu-sub-title")!.setAttribute("aria-expanded", "true");
    // open to the left when there's no room on the right
    sp.classList.toggle("flip", sub.getBoundingClientRect().right + sp.offsetWidth > window.innerWidth - 8);
    if (focusFirst) sp.querySelector<HTMLButtonElement>("button:not([disabled])")?.focus();
  };
  let returnFocus: Element | null = null;
  const close = () => {
    if (!openRoot) return;
    closeSubs(openRoot);
    const p = pop(openRoot);
    const hadFocus = p.contains(document.activeElement);
    p.hidden = true;
    title(openRoot).setAttribute("aria-expanded", "false");
    openRoot = null;
    // focus was on an item that is now hidden: give it back to where it was
    if (hadFocus) {
      if (returnFocus instanceof HTMLElement && returnFocus.isConnected && returnFocus !== document.body) returnFocus.focus();
      else (document.activeElement as HTMLElement | null)?.blur();
    }
  };
  const open = (r: HTMLElement, focusFirst = false) => {
    syncMenuState();
    if (openRoot !== r) close();
    if (!openRoot) returnFocus = document.activeElement;
    openRoot = r;
    pop(r).hidden = false;
    title(r).setAttribute("aria-expanded", "true");
    if (focusFirst) items(r)[0]?.focus();
  };
  wireMenuRoot = (r: HTMLElement) => {
    if (r.dataset.wired) return;
    r.dataset.wired = "1";
    // Enter/Space (a click with detail 0) opens on the first item, as ↓ does
    title(r).addEventListener("click", (ev) => (openRoot === r ? close() : open(r, ev.detail === 0)));
    // Tab (or anything else) taking focus out of the menu closes it
    r.addEventListener("focusout", (ev) => {
      const to = ev.relatedTarget as Node | null;
      if (openRoot === r && to && !r.contains(to)) close();
    });
    title(r).addEventListener("pointerenter", () => {
      if (openRoot && openRoot !== r) open(r);
    });
    title(r).addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        open(r, true);
      }
    });
    pop(r).addEventListener("click", (ev) => {
      const b = (ev.target as HTMLElement).closest("button");
      if (!b) return;
      if (b.classList.contains("menu-sub-title")) {
        const sub = b.parentElement as HTMLElement;
        const shown = !sub.querySelector<HTMLElement>(".menu-sub-pop")!.hidden;
        if (shown) closeSubs(r);
        else openSub(r, sub);
        return;
      }
      if (b.dataset.showBy) return;   // a setting for the items below it: stay open to pick one
      close();
    });
    // hovering a submenu's title opens it; hovering another item of the menu closes it
    pop(r).addEventListener("pointerover", (ev) => {
      const b = (ev.target as HTMLElement).closest("button");
      if (!b) return;
      if (b.classList.contains("menu-sub-title")) openSub(r, b.parentElement as HTMLElement);
      else closeSubs(r, b.closest(".menu-sub"));
    });
    pop(r).addEventListener("keydown", (ev) => {
      const list = items(r);
      const active = document.activeElement as HTMLButtonElement;
      const inSub = active?.closest(".menu-sub-pop");
      if (ev.key === "ArrowRight" && active?.classList.contains("menu-sub-title")) {
        ev.preventDefault();
        openSub(r, active.parentElement as HTMLElement, true);
        return;
      }
      if (ev.key === "ArrowLeft" && inSub) {
        ev.preventDefault();
        const t = inSub.parentElement!.querySelector<HTMLButtonElement>(".menu-sub-title")!;
        closeSubs(r, inSub.parentElement!.parentElement?.closest(".menu-sub"));
        t.focus();
        return;
      }
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp" || ev.key === "Home" || ev.key === "End") {
        ev.preventDefault();
        // move within the current level (the menu, or the open submenu)
        const level = list.filter((b) => b.closest(".menu-sub-pop") === (inSub ?? null) || (!inSub && !b.closest(".menu-sub-pop")));
        const j = level.indexOf(active);
        if (ev.key === "Home") level[0]?.focus();
        else if (ev.key === "End") level[level.length - 1]?.focus();
        else level[(j + (ev.key === "ArrowDown" ? 1 : level.length - 1)) % level.length]?.focus();
      } else if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
        const roots = visibleRoots();
        const next = roots[(roots.indexOf(r) + (ev.key === "ArrowRight" ? 1 : roots.length - 1)) % roots.length];
        open(next, true);
      } else if (ev.key === "Escape") {
        ev.stopPropagation();
        close();
        title(r).focus();
      } else if (ev.key === "Tab") {
        close();   // and Tab goes on from the menu's title
        title(r).focus();
      }
    });
  };
  for (const r of document.querySelectorAll<HTMLElement>(".menu-root")) wireMenuRoot(r);
  document.addEventListener("pointerdown", (ev) => {
    if (openRoot && !openRoot.contains(ev.target as Node)) close();
  });
  // Help → Example apps: each opens in a new tab
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-app]")) {
    b.addEventListener("click", () => window.open(pageUrl(`?app=${encodeURIComponent(b.dataset.app!)}`), "_blank", "noopener"));
  }
  // menu items that run a Gython command
  // data-insert: put code in the cell to edit before running (a title to change, a search)
  // (their "…" means "more to fill in": the code to edit, which the tooltip says)
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-insert]")) {
    b.title = `${b.title ? b.title + ". " : ""}Puts the code in the console to edit`;
    b.addEventListener("click", () => {
      document.body.classList.remove("console-hidden");
      collapseConsole(false);
      term.insert(b.dataset.insert!, true);
      status.textContent = "Edit the values, then Shift+Enter to run";
    });
  }
  // Analyze › Centrality: {show} is the channel chosen there (size, or color), {showlow} the same
  // reversed, for measures where lower is more central
  let showBy = localStorage.getItem("guess.centralityBy") === "color" ? "color" : "size";
  const shown = (code: string) => code
    .replaceAll("{showlow}", showBy === "size" ? "size(30, 5)" : `color("#d7263d", "#fff3b0")`)
    .replaceAll("{show}", showBy === "size" ? "size" : `color("#fff3b0", "#d7263d")`);
  const radios = document.querySelectorAll<HTMLButtonElement>("[data-show-by]");
  const check = () => radios.forEach((r) => r.setAttribute("aria-checked", String(r.dataset.showBy === showBy)));
  check();
  radios.forEach((r) => r.addEventListener("click", () => {
    showBy = r.dataset.showBy!;
    try {
      localStorage.setItem("guess.centralityBy", showBy);
    } catch { /* no storage: for this session */ }
    check();
  }));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-run]")) {
    b.addEventListener("click", () => void term.submit(shown(b.dataset.run!), QUIET));
  }
  // data-run-sel: a command on the selection, which is spelled out ({sel}: every
  // selected node, {first}: the first) so the cell can be replayed; data-run-none
  // is the command when nothing is selected
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-run-sel]")) {
    b.addEventListener("click", () => {
      const all = selectionExpr();
      if (!all) {
        if (b.dataset.runNone) void term.submit(b.dataset.runNone, QUIET);
        else status.textContent = "Nothing selected: shift-drag a box or Alt-drag a lasso first";
        return;
      }
      const picked = [...renderer.selection];
      const code = b.dataset.runSel!;
      if (code.includes("{second}") && picked.length < 2) {
        status.textContent = "Select two nodes first (shift-click the second)";
        return;
      }
      void term.submit(shown(code).replaceAll("{sel}", all).replaceAll("{first}", nodeExpr(picked[0]))
        .replaceAll("{second}", picked.length > 1 ? nodeExpr(picked[1]) : ""), QUIET);
    });
  }
  // data-run-field: a command by a node field ({field}, and {field2} for a second),
  // picked from the graph's own fields (numeric ones only with data-numeric)
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-run-field]")) {
    b.addEventListener("click", async () => {
      const name = (b.textContent ?? "").replace("…", "");
      const pick = (which: string) => pickNodeField(`${name}: ${which}`, b.dataset.numeric !== undefined);
      let code = b.dataset.runField!;
      const prompts = b.dataset.prompts?.split("|") ?? ["the field across (x)", "the field up and down (y)"];
      const f1 = await pick(code.includes("{field2}") ? prompts[0] : "which field?");
      if (!f1) return;
      code = code.replaceAll("{field}", f1);
      if (code.includes("{field2}")) {
        const f2 = await pick(prompts[1]);
        if (!f2) return;
        code = code.replaceAll("{field2}", f2);
      }
      void term.submit(code, QUIET);
    });
  }
  // data-run-ask: a command with a typed value ({value})
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-run-ask]")) {
    b.addEventListener("click", async () => {
      const v = await ask({ title: (b.textContent ?? "").replace("…", ""), label: b.dataset.askLabel ?? "Value", value: b.dataset.askValue ?? "" });
      if (v?.trim()) void term.submit(b.dataset.runAsk!.replaceAll("{value}", v.trim()), QUIET);
    });
  }
}
$("#select-similar").addEventListener("click", () => void selectSimilar());
// the console's own menu (⋯ at its top right): find in and clear its output, save it as a script
{
  const more = document.createElement("button");
  more.className = "console-more";
  more.textContent = "⋯";
  more.title = "Find in the output, clear it, save the commands";
  more.setAttribute("aria-label", "Console menu");
  more.setAttribute("aria-haspopup", "menu");
  $("#console").append(more);
  more.addEventListener("click", () => {
    hideTip();
    menuExpr = null;
    menu.replaceChildren();
    menuButton(menu, "Find in console output (⇧⌘F)", () => term.openFind());
    menuButton(menu, "Clear console output (⌃L)", () => term.clear(),
      "Remove the cells from the console; history(), saveHistory() and the exports still have them");
    menuButton(menu, "Save commands as script", () => term.submit(`saveHistory("history.py")`, QUIET));
    const r = more.getBoundingClientRect();
    placeMenu(r.right - 220, r.bottom + 2);
  });
}
term.setShowMoves(term.showMoves);
document.addEventListener("keydown", (ev) => {
  if ((ev.metaKey || ev.ctrlKey) && ev.shiftKey && ev.key.toLowerCase() === "f") {
    ev.preventDefault();
    term.openFind();
  }
});
$("#label-outlines").addEventListener("click", () => term.submit(`labelOutlines(${$("#label-outlines").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
// The "Choose the best …" items (data-best="bestLayout"): Python lists the candidates in groups
// (py/guess/best.py menu_choices); the command's own defaults come ticked, and ticking exactly those runs it plainly.
document.querySelectorAll<HTMLElement>("[data-best]").forEach((b) => b.addEventListener("click", async () => {
  const cmd = b.dataset.best!;
  const c = await request<{ title: string; note: string; ok: string; groups: [string, string[]][]; default: string[] }>(
    (id) => ({ type: "query", id, what: "best", kind: cmd }));
  const picked = await pickFields({
    title: c.title, note: c.note, ok: c.ok, noneTitle: "Clear every box",
    groups: c.groups.map(([label, fields]) => ({ key: label, label, fields, checked: c.default })),
  });
  const chosen = picked ? Object.values(picked).flat() : [];
  if (!chosen.length) return;
  const same = chosen.length === c.default.length && c.default.every((x) => chosen.includes(x));
  void term.submit(same ? `${cmd}()` : `${cmd}([${chosen.map((x) => JSON.stringify(x)).join(", ")}])`, QUIET);
}));
$("#pause-display").addEventListener("click", () =>
  void term.submit(`pauseDisplay(${$("#pause-display").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
$("#resume-display").addEventListener("click", () => void term.submit("pauseDisplay(false)", QUIET));
$("#hover-fields").addEventListener("click", async () => {
  const [n, e] = await Promise.all([loadFields("n"), loadFields("e")]);
  const skip = (f: FieldInfo) => HIDDEN_ROWS.has(f.name) || f.name === "label";
  const picked = await pickFields({
    title: "Fields shown on hover",
    note: "The tooltip shows the label and these fields as soon as the pointer is on a node or edge; " +
      "every field follows after a moment.",
    groups: [
      { key: "n", label: "Nodes", fields: n.filter((f) => !skip(f)).map((f) => f.name), checked: hoverFields.n },
      { key: "e", label: "Edges", fields: e.filter((f) => !skip(f)).map((f) => f.name), checked: hoverFields.e },
    ],
  });
  if (!picked) return;
  const list = (xs: string[]) => `[${xs.map((x) => JSON.stringify(x)).join(", ")}]`;
  term.submit(!picked.n.length && !picked.e.length ? "hoverFields()"
    : `hoverFields(nodes=${list(picked.n)}, edges=${list(picked.e)})`, QUIET);
});
$("#raise-changed").addEventListener("click", () => term.submit(`raiseChanged(${$("#raise-changed").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
$("#label-cull").addEventListener("click", () => term.submit(`hideOverlappingLabels(${$("#label-cull").getAttribute("aria-pressed") === "true" ? "false" : "true"})`, QUIET));
document.addEventListener("keydown", (ev) => {
  if (!(ev.metaKey || ev.ctrlKey) || ev.altKey || ev.shiftKey) return;
  const k = ev.key.toLowerCase();
  if (k === "o") {
    ev.preventDefault();
    $("#open").click();
  } else if (k === "s") {
    ev.preventDefault();
    $("#save").click();
  } else if (k === "p") {          // the graph, not the whole page
    ev.preventDefault();
    $("#print").click();
  } else if (k === ",") {
    ev.preventDefault();
    void openSettings();
  }
});
$("#open-settings").addEventListener("click", () => void openSettings());
// Edit → Extensions → Install an extension…: the file is shown (its commands and code) with a link that installs it
const EXT_KEY = "guess.extensions";
$("#install-ext").addEventListener("click", () => {
  const input = Object.assign(document.createElement("input"), { type: "file", accept: ".gy,.py" });
  input.onchange = async () => {
    const file = input.files?.[0];
    if (!file) return;
    const name = file.name.replace(/[^\w.\-]/g, "_");
    const data = new Uint8Array(await file.arrayBuffer());
    await request((id) => ({ type: "writeFile", id, name, data }));
    await term.submit(`installExtension(${JSON.stringify(name)})`, QUIET);
  };
  input.click();
});

// Delete selected nodes: Edit menu, or Delete/Backspace when no text field has focus
async function deleteSelection() {
  if (!renderer.selection.size && !renderer.edgeSelection.size && !renderer.hullSelection.size) {
    status.textContent = "Nothing selected: shift-drag a box or Alt-drag a lasso first";
    return;
  }
  const items = selectionExpr();
  const code = [...[...renderer.hullSelection].map((i) => `removeConvexHull(${i})`), ...(items ? [`remove(${items})`] : [])].join("; ");
  if (await term.submit(code, renderer.selectEdges ? EDIT : QUIET)) {
    renderer.setSelection([]);
    syncSelection([]);
  }
}
$("#delete-sel").addEventListener("click", () => void deleteSelection());
// Edit → Select → Clear selection, like Esc: selecting is not recorded, so neither is clearing
function clearSelection() {
  renderer.setSelection([]);
  syncSelection([]);
}
$("#clear-sel").addEventListener("click", clearSelection);
document.addEventListener("keydown", (ev) => {
  if ((ev.key !== "Delete" && ev.key !== "Backspace") || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select, [contenteditable=true], dialog")) return;
  if (!renderer.selection.size && !renderer.edgeSelection.size && !renderer.hullSelection.size) return;
  ev.preventDefault();
  void deleteSelection();
});
$("#undo").addEventListener("click", () => term.submit("undo()", QUIET));
$("#tb-undo").addEventListener("click", () => term.submit("undo()", QUIET));
$("#tb-redo").addEventListener("click", () => term.submit("redo()", QUIET));
$("#redo").addEventListener("click", () => term.submit("redo()", QUIET));
// Cmd/Ctrl+Z (and Shift+Cmd/Ctrl+Z or Ctrl+Y) undo commands when the code cell isn't focused
document.addEventListener("keydown", (ev) => {
  const mod = ev.metaKey || ev.ctrlKey;
  if (!mod || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select, [contenteditable=true]")) return;
  const k = ev.key.toLowerCase();
  if (k === "z" || k === "y") {
    ev.preventDefault();
    term.submit(k === "y" || ev.shiftKey ? "redo()" : "undo()", QUIET);
  }
});
// Stop is live only while a cell runs (and the browser can interrupt it)
document.addEventListener("guess-busy", (e) => $("#stop").toggleAttribute("disabled", !(canStop && (e as CustomEvent<boolean>).detail)));
$("#stop").addEventListener("click", () => {
  if (interruptBuf) new Uint8Array(interruptBuf)[0] = 2;
});
$("#png").addEventListener("click", () => exportView("png", "guess.png"));
$("#svg").addEventListener("click", () => exportView("svg", "guess.svg"));

type ExportFormat = "png" | "jpg" | "svg" | "gif" | "pdf" | "ps" | "eps";

async function exportView(format: ExportFormat, name: string) {
  download(name, await renderExport(format));
}

/** The display in a file format; `legends`: the legends beside the graph (or inside, over its corner). */
async function renderExport(format: ExportFormat, legends?: LegendSide): Promise<Blob> {
  const fit = (use: (svg: SVGSVGElement) => Blob | Promise<Blob>) => fittedSVG((svg) => {
    if (legends) addLegends(svg, legends);
    return use(svg);
  });
  if (format === "svg") return fit((svg) => new Blob([svg.outerHTML], { type: "image/svg+xml" }));
  if (format === "pdf") return fit((svg) => {
    const vb = svg.viewBox.baseVal;
    return svgToPDF(svg, { x0: vb.x, y0: vb.y, x1: vb.x + vb.width, y1: vb.y + vb.height, k: 1 }, getComputedStyle(svg.querySelector("rect")!).fill);
  });
  const raster = async (f: "png" | "jpg") => {
    const url = await renderer.exportImage(f);
    return legends ? rasterLegends(url, legends, f) : url;
  };
  if (format === "ps" || format === "eps") return toPS(await raster("png"), format === "eps");
  if (format === "gif") return toGIF(await raster("png"));
  return (await fetch(await raster(format))).blob();
}

/** The legends as drawn on screen, laid out for an export with this background (`scale`: their size). */
function exportLegends(side: LegendSide, bg: string, scale = 1) {
  return legendBlock(lastLegends, side, { font: getComputedStyle($("#legends")).fontFamily, bg, num: legendNumber,
                                          expanded: expandedLegends, folded: foldedLegends, scale });
}

/** An SVG export with the legends added: its frame and background grow to hold them. */
function addLegends(svg: SVGSVGElement, side: LegendSide, scale = 1) {
  const back = svg.querySelector(":scope > rect")!;
  const b = exportLegends(side, backFill(back), scale);
  if (!b) return;
  const vb = svg.viewBox.baseVal;
  const a = arrange(side, vb.width, vb.height, b);
  const x0 = vb.x - a.graph[0], y0 = vb.y - a.graph[1];
  svg.setAttribute("viewBox", `${x0} ${y0} ${a.w} ${a.h}`);
  svg.setAttribute("width", String(a.w));
  svg.setAttribute("height", String(a.h));
  for (const [k, v] of [["x", x0], ["y", y0], ["width", a.w], ["height", a.h]] as const) back.setAttribute(k, String(v));
  const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
  g.setAttribute("class", "legends");
  g.setAttribute("transform", `translate(${x0 + a.legends[0]} ${y0 + a.legends[1]})`);
  g.innerHTML = b.svg;
  svg.append(g);
}

/** An export's background color (a transparent one counts as white, for the legends' ink). */
function backFill(back: Element) {
  const f = getComputedStyle(back).fill;
  return !f || f === "none" || f === "transparent" ? "#ffffff" : f;
}

type FigureFormat = "png" | "jpg" | "svg" | "pdf";
const MAX_PIXELS = 16384;           // a canvas side browsers will draw

/** figure(): the whole graph sized for print. Points per drawing unit fit the width and
 *  height asked for; the legends are scaled so their text is `fontsize` points. */
async function figureSVG<T>(o: FigureOpts, transparentOK: boolean, use: (svg: SVGSVGElement, k: number) => T | Promise<T>): Promise<T> {
  return fittedSVG(async (svg) => {
    const back = svg.querySelector(":scope > rect") as SVGRectElement;
    const bg = o.background === "none" && !transparentOK ? "#ffffff" : o.background;
    if (bg) back.style.fill = bg;
    const fit = (w: number, h: number) => Math.min(o.width ? o.width / w : Infinity, o.height ? o.height / h : Infinity);
    const pts = (k: number) => (Number.isFinite(k) ? k : 1);
    const vb0 = svg.viewBox.baseVal, gw = vb0.width, gh = vb0.height;
    let k = pts(fit(gw, gh));
    if (o.legends) {
      // the legends' size changes the figure's, which changes the scale: settle it in a few rounds
      const want = (o.fontsize ?? LEGEND_TEXT) / LEGEND_TEXT;
      let f = want / k;
      for (let i = 0; i < 6; i++) {
        const b = exportLegends(o.legends, backFill(back), f);
        if (!b) break;
        const a = arrange(o.legends, gw, gh, b);
        k = pts(fit(a.w, a.h));
        f = want / k;
      }
      addLegends(svg, o.legends, f);
      const vb = svg.viewBox.baseVal;
      k = pts(fit(vb.width, vb.height));
    }
    if (o.background === "none" && transparentOK) back.remove();
    return use(svg, k);
  }, o.background === "none" ? (transparentOK ? undefined : "#ffffff") : o.background);
}

/** figure("….pdf" / svg / png / jpg, …): a file. */
async function renderFigure(format: FigureFormat, o: FigureOpts): Promise<Blob> {
  return figureSVG(o, format === "png" || format === "svg", async (svg, k) => {
    const vb = svg.viewBox.baseVal;
    const W = vb.width * k, H = vb.height * k;                 // points
    if (format === "pdf") {
      return svgToPDF(svg, { x0: vb.x, y0: vb.y, x1: vb.x + vb.width, y1: vb.y + vb.height, k }, o.background === "none" ? "#ffffff" : backFill(svg.querySelector(":scope > rect") ?? svg));
    }
    svg.setAttribute("width", `${+W.toFixed(2)}pt`);
    svg.setAttribute("height", `${+H.toFixed(2)}pt`);
    if (format === "svg") return new Blob([svg.outerHTML], { type: "image/svg+xml" });
    // PNG/JPEG: the vector figure drawn at dpi dots per inch (within what a canvas can hold)
    let px = ((o.dpi ?? 300) / 72);
    if (Math.max(W, H) * px > MAX_PIXELS) {
      px = MAX_PIXELS / Math.max(W, H);
      status.textContent = `The figure was drawn at ${Math.round(px * 72)} dpi, the most a browser image this size can hold`;
    }
    const c = document.createElement("canvas");
    c.width = Math.round(W * px);
    c.height = Math.round(H * px);
    svg.setAttribute("width", String(c.width));
    svg.setAttribute("height", String(c.height));
    const img = new Image();
    img.src = URL.createObjectURL(new Blob([svg.outerHTML], { type: "image/svg+xml" }));
    try {
      await img.decode();
      const g = c.getContext("2d")!;
      if (format === "jpg") {
        g.fillStyle = "#ffffff";
        g.fillRect(0, 0, c.width, c.height);
      }
      g.drawImage(img, 0, 0, c.width, c.height);
    } finally {
      URL.revokeObjectURL(img.src);
    }
    return new Promise<Blob>((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("the image could not be made"))),
      format === "jpg" ? "image/jpeg" : "image/png", 0.95));
  });
}

/** File → Print… (printFigure()): the whole graph, scaled to the page, in the system's print dialog. */
let lastPrint = "";
async function printFigure(o: FigureOpts) {
  const svg = await figureSVG(o, false, (s) => {
    s.setAttribute("width", "100%");
    s.setAttribute("height", "100%");
    return s.outerHTML;
  });
  lastPrint = svg;
  const frame = document.createElement("iframe");
  frame.className = "print-frame";
  frame.setAttribute("aria-hidden", "true");
  frame.style.cssText = "position:fixed;left:-10000px;top:0;width:800px;height:600px;border:0";
  document.body.append(frame);
  const doc = frame.contentDocument!;
  doc.open();
  doc.write(`<!doctype html><html><head><title>GUESS</title><style>@page { margin: 12mm; } html, body { margin: 0; height: 100%; }
    svg { display: block; width: 100%; height: 100vh; }</style></head><body>${svg}</body></html>`);
  doc.close();
  const win = frame.contentWindow!;
  const done = () => setTimeout(() => frame.remove(), 500);
  win.addEventListener("afterprint", done, { once: true });
  win.focus();
  win.print();                     // blocks until the dialog closes, where the browser does that
  setTimeout(done, 60000);         // and in any case, eventually
}

/** File → Export → Figure…: figure(…)'s settings in a dialog; it runs the command (in the console, to reuse). */
function figureDialog() {
  type Saved = { name: string; format: string; width: string; height: string; units: string; dpi: string; legends: string; fontsize: string; background: string };
  let saved: Partial<Saved> = {};
  try { saved = JSON.parse(localStorage.getItem("guess.figure") ?? "{}"); } catch { /* none */ }
  const v: Saved = { name: "figure", format: "pdf", width: "6.5", height: "", units: "in", dpi: "300",
                     legends: lastLegends.length ? "right" : "", fontsize: "8", background: "", ...saved };
  const dlg = document.createElement("dialog");
  dlg.className = "ask-dialog figure-dialog";
  const opt = (pairs: [string, string][], cur: string) => pairs.map(([val, label]) =>
    `<option value="${val}"${val === cur ? " selected" : ""}>${label}</option>`).join("");
  dlg.innerHTML = `<h3>Export figure</h3>
    <p>The whole graph at a printed size, for a paper or slides. The legends go beside it so they never cover it.</p>
    <form method="dialog" class="figure-form">
      <label>File name <span class="figure-name"><input name="name" required spellcheck="false"><select name="format" aria-label="Format">${opt(
        [["pdf", ".pdf (vector)"], ["svg", ".svg (vector)"], ["png", ".png"], ["jpg", ".jpg"]], v.format)}</select></span></label>
      <label>Width <input name="width" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Height <input name="height" type="number" min="0" step="any" inputmode="decimal" placeholder="to fit"></label>
      <label>Units <select name="units">${opt([["in", "inches"], ["cm", "centimetres"], ["mm", "millimetres"], ["pt", "points"], ["px", "pixels"]], v.units)}</select></label>
      <label>Resolution <span class="figure-unit"><input name="dpi" type="number" min="10" max="2400" step="1"> dpi</span></label>
      <label>Legends <select name="legends">${opt([["", "none"], ["right", "right of the graph"], ["left", "left of the graph"],
        ["top", "above the graph"], ["bottom", "below the graph"], ["inside", "inside, top right (as on screen)"]], v.legends)}</select></label>
      <label>Legend text <span class="figure-unit"><input name="fontsize" type="number" min="1" step="0.5"> pt</span></label>
      <label>Background <select name="background">${opt([["", "as on screen"], ["white", "white"], ["black", "black"], ["none", "transparent (PNG, SVG)"]], v.background)}</select></label>
      <code class="figure-code" aria-live="polite"></code>
      <div class="ask-actions"><button type="button" class="figure-cancel">Cancel</button><button type="submit" class="primary">Export</button></div>
    </form>`;
  const form = dlg.querySelector("form")!;
  const field = (n: string) => form.elements.namedItem(n) as HTMLInputElement | HTMLSelectElement;
  for (const k of ["name", "width", "height", "dpi", "fontsize"] as const) field(k).value = v[k];
  const read = (): Saved => Object.fromEntries(Object.keys(v).map((k) => [k, field(k).value.trim()])) as Saved;
  const code = () => {
    const r = read();
    const args = [JSON.stringify(`${r.name.replace(/\.(pdf|svg|png|jpe?g)$/i, "") || "figure"}.${r.format}`)];
    if (r.width) args.push(`width=${Number(r.width)}`);
    if (r.height) args.push(`height=${Number(r.height)}`);
    if (r.units !== "in") args.push(`units=${JSON.stringify(r.units)}`);
    if ((r.format === "png" || r.format === "jpg") && r.dpi && Number(r.dpi) !== 300) args.push(`dpi=${Number(r.dpi)}`);
    if (r.legends) args.push(`legends=${JSON.stringify(r.legends)}`);
    if (r.legends && r.fontsize && Number(r.fontsize) !== 8) args.push(`fontsize=${Number(r.fontsize)}`);
    if (r.background) args.push(`background=${JSON.stringify(r.background)}`);
    return `figure(${args.join(", ")})`;
  };
  const sync = () => {
    const r = read();
    field("dpi").disabled = r.format !== "png" && r.format !== "jpg";
    field("fontsize").disabled = !r.legends;
    dlg.querySelector(".figure-code")!.textContent = code();
  };
  form.addEventListener("input", sync);
  sync();
  form.addEventListener("submit", () => {
    try { localStorage.setItem("guess.figure", JSON.stringify(read())); } catch { /* storage unavailable */ }
    void term.submit(code(), QUIET);
  });
  dlg.querySelector<HTMLButtonElement>(".figure-cancel")!.onclick = () => dlg.close();
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}
$("#export-figure").addEventListener("click", figureDialog);
$("#print").addEventListener("click", () => void term.submit("printFigure()", QUIET));

/** A PNG/JPEG of the view with the legends added, at the image's own resolution. */
async function rasterLegends(url: string, side: LegendSide, format: "png" | "jpg"): Promise<string> {
  const bg = `#${renderer.bgColor().toString(16).padStart(6, "0")}`;
  const b = exportLegends(side, bg);
  if (!b) return url;
  const img = new Image();
  img.src = url;
  await img.decode();
  const k = img.width / ($("#graph canvas") as HTMLCanvasElement).clientWidth;     // device pixels per CSS pixel
  const a = arrange(side, img.width / k, img.height / k, b);
  const c = document.createElement("canvas");
  c.width = Math.round(a.w * k);
  c.height = Math.round(a.h * k);
  const g = c.getContext("2d")!;
  g.fillStyle = bg;
  g.fillRect(0, 0, c.width, c.height);
  g.drawImage(img, a.graph[0] * k, a.graph[1] * k);
  const leg = new Image();
  leg.src = URL.createObjectURL(new Blob([`<svg xmlns="http://www.w3.org/2000/svg" width="${b.w * k}" height="${b.h * k}" viewBox="0 0 ${b.w} ${b.h}">${b.svg}</svg>`],
    { type: "image/svg+xml" }));
  try {
    await leg.decode();
    g.drawImage(leg, a.legends[0] * k, a.legends[1] * k, b.w * k, b.h * k);
  } finally {
    URL.revokeObjectURL(leg.src);
  }
  return c.toDataURL(format === "jpg" ? "image/jpeg" : "image/png");
}

window.addEventListener(FONT_NOTE_EVENT, (ev) => { status.textContent = (ev as CustomEvent<string>).detail; });

/** The graph's SVG export, laid out offscreen with its frame grown to everything drawn
 *  (hulls, labels, arrows reach past the nodes it was sized from); `use` gets the element. */
async function fittedSVG<T>(use: (svg: SVGSVGElement) => T | Promise<T>, bg?: string): Promise<T> {
  const holder = document.createElement("div");
  holder.style.cssText = "position:fixed;left:-100000px;top:0";
  holder.innerHTML = renderer.exportSVG(bg && /^#[0-9a-f]{6}$/i.test(bg) ? parseInt(bg.slice(1), 16) : undefined);
  document.body.append(holder);
  try {
    const svg = holder.querySelector("svg")!;
    const back = svg.querySelector(":scope > rect")!;  // the background: measure without it
    back.remove();
    const bb = svg.getBBox(), vb = svg.viewBox.baseVal, pad = 20;
    const x0 = Math.min(vb.x, bb.x - pad), y0 = Math.min(vb.y, bb.y - pad);
    const x1 = Math.max(vb.x + vb.width, bb.x + bb.width + pad), y1 = Math.max(vb.y + vb.height, bb.y + bb.height + pad);
    svg.setAttribute("viewBox", `${x0} ${y0} ${x1 - x0} ${y1 - y0}`);
    svg.setAttribute("width", String(x1 - x0));
    svg.setAttribute("height", String(y1 - y0));
    for (const [k, v] of [["x", x0], ["y", y0], ["width", x1 - x0], ["height", y1 - y0]] as const) back.setAttribute(k, String(v));
    svg.prepend(back);
    return await use(svg);
  } finally {
    holder.remove();
  }
}

// ---- startImages()/stopImages(): a script's exports collected into one zip ----------
let collecting: { name: string; files: [string, Blob][]; taken: Set<string> } | null = null;

function startImages(name: string) {
  collecting = { name, files: [], taken: new Set() };
  status.textContent = `Collecting images for ${name}`;
}

async function saveExport(name: string, blob: Blob) {
  if (!collecting) return download(name, blob);
  const n = uniqueName(name, collecting.taken);
  collecting.taken.add(n);
  collecting.files.push([n, blob]);
  status.textContent = `${collecting.files.length} image${collecting.files.length === 1 ? "" : "s"} for ${collecting.name}`;
}

async function stopImages() {
  const c = collecting;
  collecting = null;
  if (!c) return;
  if (!c.files.length) {
    status.textContent = `No images were saved, so ${c.name} wasn't made`;
    return;
  }
  download(c.name, await makeZip(c.files));
  status.textContent = `Saved ${c.files.length} image${c.files.length === 1 ? "" : "s"} in ${c.name}`;
}

// ---- messages (sendMessage): the bar steers the renderer's clock -------------------------
new MessageBar($("#msgbar"), renderer);

// ---- timeline ------------------------------------------------------------------------
const timeline = new TimelineBar($("#timeline"), {
  info: (source) => request<TimelineInfo>((id) => ({ type: "query", id, what: "timeline", kind: source })),
  fields: async () => {
    const [nf, ef] = await Promise.all([loadFields("n"), loadFields("e")]);
    const skip = new Set(["x", "y", "width", "height", "style", "indegree", "outdegree", "totaldegree", "weight"]);
    return [...nf, ...ef].filter((f) => (f.numeric || f.date) && !skip.has(f.name)).map((f) => f.name).filter((v, i, a) => a.indexOf(v) === i);
  },
  quiet: async (code) => {
    if (term.busy) return false;
    return request<boolean>((id) => ({ type: "run", id, code, quiet: true }));
  },
  submit: (code) => void term.submit(code),
});
$("#btn-timeline").addEventListener("click", () => {
  const bar = $("#timeline");
  bar.hidden = !bar.hidden;
  $("#btn-timeline").setAttribute("aria-pressed", String(!bar.hidden));
  if (bar.hidden) timeline.hide();
  else void timeline.show();
});

// ---- declarative dragging (docs/DECLARATIVE_DRAGGING.md) ------------------------------------
// Each drag works out its candidate states when it starts, follows the pointer
// through them (snapping, previewing other nodes), and on drop runs one Gython
// command — visible in the console, undoable, reproducible.
let dragCtx: DragContext = {};
const fmtNum = (v: number, int: boolean) => (int ? String(Math.round(v)) : String(Math.round(v * 1000) / 1000));

/** The visible node within 40 screen pixels of (px, py), nearest first, but not one of skip. */
function snapTarget(px: number, py: number, skip: number[]): number | null {
  let best = 40 / renderer.scale, target: number | null = null;
  for (const m of renderer.nodes.values()) {
    if (skip.includes(m.i) || !m.v) continue;
    const d = Math.hypot(m.x + m.w / 2 - px, m.y + m.h / 2 - py);
    if (d < best) { best = d; target = m.i; }
  }
  return target;
}

/** Edit mode: dragging an edge near one end moves that end to the node it is dropped on (reconnectEdge). */
function edgeEndDrag(edgeId: number, endId: number): DragBehaviour | null {
  const e = renderer.edges.get(edgeId), n = renderer.nodes.get(endId);
  const fixed = e && renderer.nodes.get(e.s === endId ? e.t : e.s);
  if (!e || !n || !fixed) return null;
  const fx = fixed.x + fixed.w / 2, fy = fixed.y + fixed.h / 2;
  let target: number | null = null;
  return {
    move(wx, wy): DragFrame {
      const px = wx + n.w / 2, py = wy + n.h / 2;
      target = snapTarget(px, py, [endId, fixed.i]);
      const t = target !== null ? renderer.nodes.get(target)! : null;
      const [ex, ey] = t ? [t.x + t.w / 2, t.y + t.h / 2] : [px, py];
      return { x: n.x, y: n.y, line: [fx, fy, ex, ey], arrow: e.d && e.t === endId,
               ring: t ? { x: ex, y: ey, r: Math.max(t.w, t.h) * 0.8 } : undefined,
               hint: t ? `release to move this end from ${n.name} to ${t.name}` : `drag this end to another node (Esc: cancel)` };
    },
    drop() {
      if (target !== null) void term.submit(`select(reconnectEdge(${spellItems([["e", edgeId]])}, ${nodeExpr(endId)}, ${nodeExpr(target)}), edges=True)`, EDIT);
    },
  };
}

function dragBehaviour(id: number, alt: boolean): DragBehaviour | null {
  const n = renderer.nodes.get(id);
  if (!n) return null;
  const expr = nodeExpr(id);
  const centre = (m: { x: number; y: number; w: number; h: number }) => [m.x + m.w / 2, m.y + m.h / 2] as const;

  // Alt-drag from a node (or any drag with Add edge): a rubber-band edge that snaps to the nearest node;
  // with Add edge, let go on empty canvas for a new node there, connected
  if (alt) {
    const [ax, ay] = centre(n);
    let target: number | null = null, at = [ax, ay];
    const make = tool === "addedge";
    return {
      move(wx, wy): DragFrame {
        const px = wx + n.w / 2, py = wy + n.h / 2;
        at = [px, py];
        target = snapTarget(px, py, [id]);
        const t = target !== null ? renderer.nodes.get(target)! : null;
        const [ex, ey] = t ? centre(t) : [px, py];
        return { x: n.x, y: n.y, line: [ax, ay, ex, ey], arrow: tool === "addedge" && edgeKind !== "undirected",
                 arrowStart: tool === "addedge" && edgeKind === "bidirected" ? Math.max(n.w, n.h) / 2 : undefined, ring: t ? { x: ex, y: ey, r: Math.max(t.w, t.h) * 0.8 } : undefined,
                 hint: t ? `release to connect ${n.name} — ${t.name}` : make ? "release for a new node here, connected · or drag to a node" : "drag to another node to connect" };
      },
      drop() {
        if (target !== null) void term.submit(edgeCommand(expr, nodeExpr(target)), EDIT);
        else if (make && Math.hypot(at[0] - ax, at[1] - ay) > 20 / renderer.scale) {
          const v = freeNodeName();
          void term.submit(`${newNodeCode(v, at[0], at[1])}; ${edgeCommand(expr, v)}`, EDIT).then(() => givenNames.delete(v));
        }
      },
    };
  }

  // scatterLayout: dragging edits the fields on the axes
  const ax = dragCtx.axes;
  if (ax && (ax.xedit || ax.yedit)) {
    const ox = n.x, oy = n.y;
    const vals = (x: number, y: number) => [ax.x0 + x / ax.sx, ax.y0 + (ax.h - y) / ax.sy];
    return {
      move(wx, wy): DragFrame {
        const x = ax.xedit ? wx : ox, y = ax.yedit ? wy : oy;
        const [vx, vy] = vals(x, y);
        return { x, y, hint: [ax.xedit && `${ax.x} = ${fmtNum(vx, ax.xint)}`, ax.yedit && `${ax.y} = ${fmtNum(vy, ax.yint)}`].filter(Boolean).join(", ") };
      },
      drop(f) {
        const [vx, vy] = vals(f.x, f.y);
        const lines: string[] = [];
        if (ax.xedit) lines.push(`${expr}.${ax.x} = ${fmtNum(vx, ax.xint)}`);
        if (ax.yedit) lines.push(`${expr}.${ax.y} = ${fmtNum(vy, ax.yint)}`);
        lines.push(`${expr}.x = ${fmtNum(f.x, false)}; ${expr}.y = ${fmtNum(f.y, false)}`);
        void term.submit(lines.join("\n"), QUIET);
      },
    };
  }

  // circleLayout: slide around the ring; the others make room
  const ring = dragCtx.ring;
  if (ring && ring.ids.includes(id)) {
    const others = ring.ids.filter((i) => i !== id && renderer.nodes.has(i));
    const total = others.length + 1;
    let slot = ring.ids.indexOf(id);
    return {
      move(wx, wy): DragFrame {
        let t = Math.atan2(wy - ring.cy, wx - ring.cx);
        if (t < 0) t += 2 * Math.PI;
        slot = Math.round((t / (2 * Math.PI)) * total) % total;
        const order = [...others];
        order.splice(slot, 0, id);
        const pos = new Map<number, [number, number]>();
        order.forEach((nid, j) => {
          const a = (2 * Math.PI * j) / total;
          if (nid !== id) pos.set(nid, [ring.cx + ring.r * Math.cos(a), ring.cy + ring.r * Math.sin(a)]);
        });
        return { x: ring.cx + ring.r * Math.cos(t), y: ring.cy + ring.r * Math.sin(t), others: pos,
                 hint: `${n.name}: position ${slot + 1} of ${total}` };
      },
      drop() {
        void term.submit(`ringMove(${expr}, ${slot})`, QUIET);
      },
    };
  }

  return null;
}

// ---- gesture guide and one-time tips -------------------------------------------------
$("#btn-gestures").addEventListener("click", () => void openSide("help", "gestures"));
// the built manual and cookbooks are deployed next to the app (scripts/copy-manuals.mjs; the dev server serves them too);
// Help shows them, with a link to open each in a tab
$("#btn-manual").addEventListener("click", () => void openSide("help", "manual"));
$("#btn-explainers").addEventListener("click", () => window.open(new URL("explainers/networks/index.html", document.baseURI).href, "_blank", "noopener"));
$("#btn-crowds").addEventListener("click", () => window.open(new URL("explainers/crowds/index.html", document.baseURI).href, "_blank", "noopener"));
// Help → About GUESS
$("#btn-about").addEventListener("click", () => {
  const dlg = $<HTMLDialogElement>("#about-dialog");
  const d = BUILD;
  const date = /^\d{8}$/.test(d) ? `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}` : d;
  $("#about-version").textContent = VERSION;
  $("#about-version-2").textContent = VERSION;
  $("#about-date").textContent = date;
  dlg.showModal();
});
$("#about-copy-bib").addEventListener("click", (ev) => {
  const b = ev.currentTarget as HTMLButtonElement;
  void navigator.clipboard?.writeText($("#about-bib").textContent ?? "").then(() => {
    b.textContent = "Copied";
    setTimeout(() => (b.textContent = "Copy BibTeX"), 1200);
  });
});
$("#about-copy").addEventListener("click", (ev) => {
  const b = ev.currentTarget as HTMLButtonElement;
  void navigator.clipboard?.writeText(`GUESS ${VERSION}`).then(() => {
    b.textContent = "Copied";
    setTimeout(() => (b.textContent = "Copy version"), 1200);
  });
});
$("#btn-cookbooks").addEventListener("click", () => void openSide("help", "cookbook"));
$("#btn-github").addEventListener("click", () => window.open("https://github.com/eytanadar/guess", "_blank", "noopener"));
const TIPS: Record<string, string> = {
  ring: "Tip: drag a node around the circle to reorder it; the others make room.",
  scatter: "Tip: drag a node in the scatter plot to edit its two values.",
  box: "Tip: shift-drag to box-select, Alt-drag to lasso, click a node to see its neighbors.",
};
let tipTimer = 0;
function seenTips(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem("guess.tips") || "[]"));
  } catch {
    return new Set();
  }
}
/** Show a tip once per browser, linking to its card in the gestures guide. */
function offerTip(id: string) {
  const seen = seenTips();
  if (seen.has(id) || appMode || dock.has("tour")) return;   // the tour has the floor (the tip waits for later)
  seen.add(id);
  try {
    localStorage.setItem("guess.tips", JSON.stringify([...seen]));
  } catch {
    /* storage unavailable */
  }
  const card = $("#tipcard");
  card.querySelector(".tipcard-text")!.textContent = TIPS[id];
  card.hidden = false;
  (card.querySelector(".tipcard-show") as HTMLButtonElement).onclick = () => {
    card.hidden = true;
    void openSide("help", `gestures:${id}`);
  };
  clearTimeout(tipTimer);
  tipTimer = window.setTimeout(() => (card.hidden = true), 14000);
}
$(".tipcard-close").addEventListener("click", () => ($("#tipcard").hidden = true));
let lastDragKinds = "";
function tipsForDragContext(ctx: DragContext) {
  const kinds = [ctx.ring && "ring", ctx.axes && "scatter"].filter(Boolean).join(",");
  if (kinds === lastDragKinds) return;
  lastDragKinds = kinds;
  if (ctx.axes) offerTip("scatter");
  else if (ctx.ring) offerTip("ring");
}

// ---- presentation (slides) ------------------------------------------------------------
let slideList: { note: string }[] = [];
let slideIndex: number | null = null;
function renderSlides() {
  const n = slideList.length;
  $("#slide-pos").textContent = n ? `${slideIndex === null ? "–" : slideIndex + 1} / ${n}` : "no slides";
  $("#slide-note").textContent = slideIndex !== null ? slideList[slideIndex]?.note ?? "" : n ? "← → to step through" : "Arrange the graph, then Add slide";
  $<HTMLButtonElement>("#slide-prev").disabled = !n || slideIndex === 0;
  $<HTMLButtonElement>("#slide-next").disabled = !n || slideIndex === n - 1;
  $<HTMLButtonElement>("#slide-remove").disabled = slideIndex === null;
}
function gotoSlide(k: number) {
  if (k < 0 || k >= slideList.length) return;
  void term.submit(`showSlide(${k})`, QUIET);
}
const presenting = () => !$("#present").hidden;
function setPresenting(on: boolean) {
  $("#present").hidden = !on;
  $("#btn-present").setAttribute("aria-pressed", String(on));
  renderSlides();
}
$("#btn-present").addEventListener("click", () => setPresenting(!presenting()));
$("#present-close").addEventListener("click", () => setPresenting(false));
$("#slide-prev").addEventListener("click", () => gotoSlide((slideIndex ?? 1) - 1));
$("#slide-next").addEventListener("click", () => gotoSlide(slideIndex === null ? 0 : slideIndex + 1));
$("#slide-add").addEventListener("click", () => {
  const note = $<HTMLInputElement>("#slide-new-note").value.trim();
  const cam = renderer.getView().map((v) => Math.round(v * 1000) / 1000);
  void term.submit(`addSlide(${JSON.stringify(note)}, camera=[${cam.join(", ")}]${slideIndex !== null ? `, at=${slideIndex + 1}` : ""})`, QUIET);
  $<HTMLInputElement>("#slide-new-note").value = "";
});
$("#slide-remove").addEventListener("click", () => {
  if (slideIndex !== null) void term.submit(`removeSlide(${slideIndex})`, QUIET);
});
document.addEventListener("keydown", (ev) => {
  if (!presenting() || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const t = ev.target as HTMLElement | null;
  if (t?.closest(".cm-editor, input, textarea, select")) return;
  if (ev.key === "ArrowRight" || ev.key === "PageDown" || ev.key === " ") {
    ev.preventDefault();
    gotoSlide(slideIndex === null ? 0 : slideIndex + 1);
  } else if (ev.key === "ArrowLeft" || ev.key === "PageUp") {
    ev.preventDefault();
    gotoSlide((slideIndex ?? 1) - 1);
  }
});

// ---- getting data in: URL, pasted tables, NDEx, Wikidata ---------------------------------
$("#open-ndex").addEventListener("click", async () => {
  const id = await ask({ title: "Open from NDEx", note: "The UUID of a public network on www.ndexbio.org (it is in the network's address).", label: "UUID", placeholder: "e.g. 9c38ce6e-…", ok: "Open" });
  if (id) void term.submit(`makeFromNDEx(${JSON.stringify(id.trim())})`, QUIET);
});
$("#paste-data").addEventListener("click", () => {
  const dlg = $<HTMLDialogElement>("#paste-dialog");
  const area = dlg.querySelector("textarea")!;
  area.value = "";
  dlg.showModal();
  navigator.clipboard?.readText?.().then((t) => {
    if (!area.value && t) area.value = t;
  }).catch(() => {});
});
$("#paste-load").addEventListener("click", async () => {
  const dlg = $<HTMLDialogElement>("#paste-dialog");
  const text = dlg.querySelector("textarea")!.value;
  dlg.close();
  if (!text.trim()) return;
  await request((id) => ({ type: "writeFile", id, name: "pasted.csv", data: new TextEncoder().encode(text) }));
  await term.submit(`makeFromCSV("pasted.csv")`, QUIET);
});
$("#paste-cancel").addEventListener("click", () => $<HTMLDialogElement>("#paste-dialog").close());

// ---- graph tabs (several graphs in one session) ------------------------------------------
function renderGraphTabs(names: string[], current: string) {
  const bar = $("#graph-tabs");
  bar.hidden = names.length < 2;
  bar.replaceChildren();
  for (const name of names) {
    const tab = document.createElement("span");
    tab.className = "graph-tab" + (name === current ? " current" : "");
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-selected", String(name === current));
    const b = document.createElement("button");
    b.textContent = name;
    b.title = name === current ? "Current graph (renameGraph(...) to rename)" : `Switch to ${name}`;
    b.onclick = () => {
      if (name !== current) void term.submit(`use(${JSON.stringify(name)})`, EDIT);       // in history, not shown
    };
    tab.append(b);
    if (name !== current) {
      const x = document.createElement("button");
      x.className = "graph-tab-close";
      x.textContent = "✕";
      x.title = `Close ${name}`;
      x.onclick = () => void term.submit(`closeGraph(${JSON.stringify(name)})`, QUIET);
      tab.append(x);
    }
    bar.append(tab);
  }
  if (names.length > 2) {
    const all = document.createElement("button");
    all.className = "graph-tabs-close-all";
    all.textContent = "Close others";
    all.title = `Close every graph but ${current}`;
    all.onclick = async () => {
      const ok = await choose({
        title: `Close ${names.length - 1} graphs?`,
        note: `Every graph but ${current} is discarded.`,
        choices: [{ label: "Close them", value: "yes" }],
      });
      if (ok) void term.submit("for _n in graphNames()[1:]: closeGraph(_n)", QUIET);
    };
    bar.append(all);
  }
}

// ---- share by link, publish a viewer ---------------------------------------------------
const b64url = (bytes: Uint8Array) => {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
async function packSession(text: string): Promise<string> {
  const stream = new Blob([text]).stream().pipeThrough(new CompressionStream("gzip"));
  return b64url(new Uint8Array(await new Response(stream).arrayBuffer()));
}
async function unpackSession(data: string): Promise<string> {
  const bin = atob(data.replace(/-/g, "+").replace(/_/g, "/"));
  const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
}
/** This page's full address with a new query and hash. Built from location.href,
 *  not location.pathname: a path like "//guess/" on its own reads as a host name. */
function pageUrl(search = "", hash = ""): string {
  const u = new URL(location.href);
  u.search = search;
  u.hash = hash;
  return u.href;
}

async function shareLink(app: boolean) {
  const snap = await request<[number, string] | null>((id) => ({ type: "snapshot", id, since: -1 }));
  if (!snap) return;
  const packed = await packSession(snap[1]);
  const url = pageUrl("", `#s=${packed}${app ? "&app=1" : ""}`);
  try {
    await navigator.clipboard.writeText(url);
    term.note(`Link copied (${Math.round(url.length / 1024)} KB)${url.length > 64000 ? " — long links may be cut off by some apps; for big graphs share a saved .guess file instead" : ""}. It opens this graph${app ? " as a read-only viewer" : ""} for anyone with the link.`);
  } catch {
    term.note(`Copy this link: ${url}`);
  }
}
$("#share-link").addEventListener("click", () => void shareLink(false));
$("#share-viewer").addEventListener("click", () => void shareLink(true));

// ---- notebook and report export ---------------------------------------------------------
async function exportNotebook() {
  const png = await renderer.exportImage("png");
  const cells: object[] = [{
    cell_type: "markdown", metadata: {},
    source: [`# GUESS session\n\nExported ${new Date().toLocaleString()}. The code is Gython (GUESS's Python with graph operators); `,
      "run it in GUESS, or adapt it with networkx.\n\n![graph](attachment:graph.png)"],
    attachments: { "graph.png": { "image/png": png.split(",")[1] } },
  }];
  for (const c of term.cellsForExport()) {
    if (c.undone) continue;
    if (isMarkdown(c.code)) {
      cells.push({ cell_type: "markdown", metadata: {}, source: c.code.replace(/^.*\n?/, "") });
      continue;
    }
    cells.push({
      cell_type: "code", execution_count: c.n, metadata: {},
      source: c.code.split("\n").map((l, i, a) => (i < a.length - 1 ? l + "\n" : l)),
      outputs: c.output ? [c.failed
        ? { output_type: "error", ename: "Error", evalue: c.output.split("\n")[0], traceback: c.output.split("\n") }
        : { output_type: "stream", name: "stdout", text: c.output.split("\n").map((l, i, a) => (i < a.length - 1 ? l + "\n" : l)) }] : [],
    });
  }
  const nb = { nbformat: 4, nbformat_minor: 5, metadata: { language_info: { name: "python" }, kernelspec: { name: "python3", display_name: "Python 3", language: "python" } }, cells };
  download("guess.ipynb", new Blob([JSON.stringify(nb, null, 1)], { type: "application/x-ipynb+json" }));
}

/** The report: a self-contained HTML page (light, whatever the app's theme). */
async function reportHtml(): Promise<string> {
  const png = await renderer.exportImage("png");
  const about = await request<{ source: string; runtime: string; nodes: number; edges: number; meanDegree: number; maxDegree: number; degrees: string }>(
    (id) => ({ type: "query", id, what: "about" }));
  const esc = (t: string) => t.replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[ch]!);
  const legendCopy = $("#legends").cloneNode(true) as HTMLElement;
  for (const b of legendCopy.querySelectorAll(".legend-close, .legend-fold")) b.remove();   // no buttons in the report
  const legends = legendCopy.innerHTML;
  const md = (code: string) => {        // a %md cell: its text formatted (markdown() builds elements, never parses HTML)
    const d = document.createElement("div");
    d.append(markdown(code.replace(/^.*\n?/, "")));
    return d.innerHTML;
  };
  const cells = term.cellsForExport().filter((c) => !c.undone && !c.hidden).map((c) => isMarkdown(c.code)
    ? `<section class="cell md"><div class="n"></div><div class="text">${md(c.code)}</div></section>` : `<section class="cell${c.failed ? " failed" : ""}"><div class="n">[${c.n}]${c.secs != null ? `<br>${c.secs}s` : ""}</div><pre class="code">${esc(c.code)}</pre>${c.html ? `<div class="out">${c.html}</div>` : ""}${c.pictures.length ? `<div class="pics">${c.pictures.join("")}</div>` : ""}</section>`).join("\n");
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>GUESS report</title>
<style>:root{--text:#1f1f1d;--bg:#fff;--panel:#f6f6f4;--border:#dddcd7;--muted:#6d6c66;--echo:#3b3a36;--error:#c62828;--legend-bg:rgba(255,255,255,.92);--link-node:#1d4ed8;--link-edge:#7c3aed}
body{font:15px system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:var(--text);background:var(--bg)}
h1{font-size:22px}figure{margin:0;position:relative;border:1px solid var(--border);border-radius:8px;overflow:hidden}figure img{display:block;width:100%}
.legends{position:absolute;top:10px;right:10px;display:flex;flex-direction:column;gap:8px}.legend{background:var(--legend-bg);border:1px solid var(--border);border-radius:6px;padding:6px 9px;font-size:12px}
.legend-row{display:flex;align-items:center;gap:7px}.sw{display:inline-block;width:12px;height:12px;background:var(--c);border:1px solid #0005}.sw.round{border-radius:50%}.sw-e{width:18px;height:var(--w);border:0}.ramp{width:160px;height:10px}.ramp-ends{display:flex;justify-content:space-between;font-size:11px}
.cell{display:grid;grid-template-columns:3.5em 1fr;gap:0 8px;border-top:1px solid var(--border);padding:8px 0}.n{color:var(--muted);font:12px ui-monospace,monospace}
pre{margin:0;font:12.5px/1.45 ui-monospace,Menlo,monospace;white-space:pre-wrap}.about{margin:0 0 16px;font-size:13px;border-collapse:collapse}.about th{text-align:left;color:var(--muted);font-weight:500;padding:2px 14px 2px 0;vertical-align:top}.spark{font-family:ui-monospace,monospace;letter-spacing:-1px}.out{grid-column:2;color:var(--echo);margin-top:4px;font:12.5px/1.45 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.out .error{color:var(--error)}.md .text{font-size:14px;line-height:1.5}.md .text>:first-child{margin-top:0}.md .text>:last-child{margin-bottom:0}.md code{font:12.5px ui-monospace,monospace;background:var(--panel);padding:0 3px;border-radius:3px}.pics{grid-column:2;display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}.tile{margin:0;width:360px;max-width:100%;border:1px solid var(--border);border-radius:6px;padding:3px}.tile-svg{width:100%;display:block}.tile-edge{stroke:var(--muted);stroke-opacity:.55;stroke-width:.7}.tile figcaption{display:flex;flex-wrap:wrap;gap:4px;font-size:10.5px}.tile figcaption span{color:var(--muted)}.md-table{border-collapse:collapse}.md-table th,.md-table td{border:1px solid var(--border);padding:1px 6px}
.out summary{cursor:pointer}.out summary>*{display:inline}.run-note,.grp-label,.result.stale{color:var(--muted)}.error-full{margin-top:4px;padding:4px 6px;border-left:2px solid var(--error)}
.obj.node{color:var(--link-node)}.obj.edge{color:var(--link-edge)}.obj.gone{text-decoration:line-through;opacity:.6}
.swatch{display:inline-block;position:relative;width:.9em;height:.9em;vertical-align:-.12em;margin:0 1px;border:1px solid var(--border);border-radius:2px;background:linear-gradient(var(--swatch),var(--swatch)),repeating-conic-gradient(#ccc 0 25%,#fff 0 50%) 0 0/6px 6px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.swatch-text{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}.swatch.palette-swatch{width:2.6em;background:var(--swatch)}
.out-table{display:block;max-width:100%;white-space:normal}.tbl-box{display:block;overflow-x:auto;border:1px solid var(--border);border-radius:4px;width:max-content;max-width:100%}.tbl-box.long{max-height:24em;overflow:auto}
.out-tbl{border-collapse:collapse;font:inherit}.out-tbl caption{caption-side:top;text-align:left;color:var(--muted);padding:2px 8px;font-family:system-ui,sans-serif;font-size:12px}
.out-tbl th,.out-tbl td{padding:1px 8px;text-align:left;vertical-align:top;border-bottom:1px solid var(--border)}.out-tbl td.num{text-align:right;font-variant-numeric:tabular-nums}.out-tbl td:first-child{white-space:nowrap}
.out-tbl th{position:sticky;top:0;background:var(--panel);font-weight:600;white-space:nowrap}.out-tbl tbody tr:nth-child(even){background:#f7f7f5}
@media print{.tbl-box,.tbl-box.long{max-height:none;overflow:visible}.out-tbl thead{display:table-header-group}.out-tbl tr{break-inside:avoid}.out-tbl th{position:static}.cell{break-inside:auto}}</style></head>
<body><h1>GUESS report</h1><p>${esc(new Date().toLocaleString())}</p>
<table class="about"><tr><th>data</th><td>${esc(about.source)}</td></tr>
<tr><th>graph</th><td>${about.nodes} nodes, ${about.edges} edges, mean degree ${about.meanDegree}</td></tr>
<tr><th>degrees</th><td><span class="spark">${esc(about.degrees)}</span> 0 to ${about.maxDegree}</td></tr>
<tr><th>made with</th><td>GUESS ${esc(VERSION)}, ${esc(about.runtime)}, ${esc(navigator.userAgent)}</td></tr></table><figure><img alt="graph" src="${png}"><div class="legends">${legends}</div></figure><h2>Commands</h2>${cells}</body></html>`;
  return html;
}

async function exportReport() {
  download("guess-report.html", new Blob([await reportHtml()], { type: "text/html" }));
}

async function openReport() {
  const w = window.open("", "_blank");        // opened now, while the click still counts as a user gesture
  const url = URL.createObjectURL(new Blob([await reportHtml()], { type: "text/html" }));
  // not revoked: the tab may be reloaded, and a report is small
  if (w) w.location.href = url;
  else window.open(url, "_blank");
}
$("#export-notebook").addEventListener("click", () => void exportNotebook());
$("#export-report").addEventListener("click", () => void exportReport());
$("#export-report-window").addEventListener("click", () => void openReport());

// ---- movies (startMovie / stopMovie) ---------------------------------------------------
// WebM or MP4 through MediaRecorder; GIF from frames grabbed off the canvas's stream.
let recorder: { stop: (save: boolean) => void } | null = null;

function startMovie(fps: number, name: string) {
  stopMovie(false);
  const canvas = renderer.app.canvas as HTMLCanvasElement;
  if (!canvas.captureStream || typeof MediaRecorder === "undefined") {
    term.error("This browser cannot record video.");
    return;
  }
  const stream = canvas.captureStream(fps);
  if (/\.gif$/i.test(name)) {
    recorder = gifRecorder(stream, fps, name);
  } else {
    const mp4 = /\.mp4$/i.test(name);
    const types = mp4 ? ["video/mp4;codecs=avc1", "video/mp4"] : ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
    let type = types.find((t) => MediaRecorder.isTypeSupported(t));
    if (mp4 && !type) {
      name = name.replace(/\.mp4$/i, ".webm");
      type = ["video/webm;codecs=vp9", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
      term.error(`This browser cannot record MP4; recording ${name} instead.`);
    }
    const rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const chunks: Blob[] = [];
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    rec.start(250);
    recorder = {
      stop: (save) => {
        rec.onstop = () => {
          if (save) download(name, new Blob(chunks, { type: (type ?? "video/webm").split(";")[0] }));
          status.textContent = "";
        };
        rec.stop();
      },
    };
  }
  status.textContent = "● recording";
}

/** Frames of the stream, quantized as they come, written as one looping GIF at the end.
 *  shortcut: frames kept in memory at up to 800 px wide; stream them to a worker if long GIFs are wanted */
function gifRecorder(stream: MediaStream, fps: number, name: string): { stop: (save: boolean) => void } {
  const video = document.createElement("video");
  video.muted = true;
  video.srcObject = stream;
  void video.play();
  const c = document.createElement("canvas");
  const ctx = c.getContext("2d", { willReadFrequently: true })!;
  const frames: Uint8Array[] = [];
  const rate = Math.min(fps, 25);              // GIF players round delays under 2/100 s up
  const timer = setInterval(() => {
    if (!video.videoWidth) return;
    if (!frames.length) {
      const k = Math.min(1, 800 / video.videoWidth);
      c.width = Math.round(video.videoWidth * k);
      c.height = Math.round(video.videoHeight * k);
    }
    ctx.drawImage(video, 0, 0, c.width, c.height);
    frames.push(gifIndexes(ctx.getImageData(0, 0, c.width, c.height).data, c.width * c.height));
  }, 1000 / rate);
  return {
    stop: (save) => {
      clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      if (save && frames.length) download(name, gif(frames, c.width, c.height, Math.round(100 / rate)));
      status.textContent = "";
    },
  };
}

function stopMovie(save = true) {
  const r = recorder;
  if (!r) return;
  recorder = null;
  r.stop(save);
}

const BLOB_EXT: Record<string, string> = { "image/png": ".png", "image/jpeg": ".jpg", "image/svg+xml": ".svg", "image/gif": ".gif",
  "application/pdf": ".pdf", "application/postscript": ".eps", "application/json": ".json", "text/html": ".html", "video/webm": ".webm",
  "video/mp4": ".mp4" };

/** Save blob as `name`; a name ending in .zip gets a zip holding the file
 *  (named without the .zip: "fig.svg.zip" holds fig.svg, "fig.zip" fig.<its type>). */
async function download(name: string, blob: Blob) {
  if (/\.zip$/i.test(name) && !(await isZip(blob))) {
    let inner = name.slice(0, -4) || "data";
    if (!/\.\w+$/.test(inner)) inner += BLOB_EXT[blob.type.split(";")[0]] ?? "";
    blob = await makeZip([[inner, blob]]);
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ---- help, palette, data table, style and filter panels ------------------------------
let savedStyles: string[] = [];
let helpIndex: Promise<HelpIndex> | null = null;
const loadHelp = () => (helpIndex ??= request<HelpIndex>((id) => ({ type: "query", id, what: "help" })));
const loadFields = (kind: "n" | "e") => request<FieldInfo[]>((id) => ({ type: "query", id, what: "fields", kind }));

const panelHost: PanelHost = {
  fields: loadFields,
  submit: (code) => term.submit(code),
  styles: () => savedStyles,
  selectedNode: () => {
    const first = [...renderer.selection][0];
    return first === undefined ? null : renderer.nodes.get(first)?.name ?? null;
  },
};

const helpPanel = new HelpPanel($("#side-help"), {
  insert: (code) => term.insert(code),
  run: (code) => term.submit(code),
}, loadHelp);
const stylePanel = new StylePanel($("#side-style"), panelHost);
const filterPanel = new FilterPanel($("#side-filter"), panelHost);
const varsPanel = new VarsPanel($("#side-vars"), {
  load: () => request<Workspace>((id) => ({ type: "query", id, what: "workspace" })),
  hover: (items) => highlightItems(items),
  select: (items) => {
    const nodes = new Set<number>();
    for (const [k, id] of items) {
      if (k === "n") nodes.add(id);
      else {
        const e = renderer.edges.get(id);
        if (e) nodes.add(e.s).add(e.t);
      }
    }
    renderer.setSelection(nodes);
    syncSelection([...renderer.selection]);
    renderer.center([...nodes]);
  },
  table: (items) => {
    const nodes = items.filter((i) => i[0] === "n").map((i) => i[1]);
    void openTable(nodes.length ? "n" : "e", nodes.length ? nodes : items.map((i) => i[1]));
  },
  insert: (code) => term.insert(code),
  submit: (code) => void term.submit(code),
  picture: (tile) => {
    const d = document.createElement("div");
    dock.tilesInline({ type: "tiles", id: `vars:${tile.label}`, title: "", inline: true, images: true, tiles: [tile] }, d);
    return d.firstElementChild as HTMLElement;
  },
});

type Side = "help" | "style" | "filter" | "vars" | "props";
let side: Side | null = null;
async function openSide(which: Side | null, topic: string | null = null) {
  side = which;
  $("#sidebar").hidden = which === null;
  for (const s of ["help", "style", "filter", "vars", "props"] as Side[]) {
    $(`#side-${s}`).hidden = s !== which;
    $(`#btn-${s}`).setAttribute("aria-pressed", String(s === which));
  }
  $("#edit-props").setAttribute("aria-pressed", String(which === "props"));
  for (const b of document.querySelectorAll<HTMLButtonElement>("[data-side]")) b.setAttribute("aria-selected", String(b.dataset.side === which));
  if (which === "help") await helpPanel.show(topic);
  else if (which === "style") await stylePanel.show();
  else if (which === "filter") await filterPanel.show();
  else if (which === "vars") await varsPanel.show();
  else if (which === "props") await propsPanel.show();
}
$("#edit-props").addEventListener("click", () => void openSide(side === "props" ? null : "props"));
for (const s of ["help", "style", "filter", "vars", "props"] as Side[]) {
  $(`#btn-${s}`).addEventListener("click", () => void openSide(side === s ? null : s));
}
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-side]")) b.addEventListener("click", () => void openSide(b.dataset.side as Side));
$(".sidebar-close").addEventListener("click", () => void openSide(null));

// data table
const edgeExpr = (id: number) => `g.edge_by_id(${id})`;
const dataTable = new DataTable($("#table-body"), {
  load: (kind, ids) => request<TableData>((id) => ({ type: "query", id, what: "table", kind, ids })),
  query: (expr, kind, full) => request<QueryResult | null>((id) => ({ type: "tableQuery", id, expr, kind, full })),
  context: (items, ev, opts) => {
    highlightItems(null);
    openMenu(items, ev.clientX, ev.clientY, opts.expr ? { expr: `(${opts.expr})`, title: opts.title } : { title: opts.title });
  },
  insert: (kind, id) => void insertItems([[kind, id]]),
  select: (kind, ids, add) => {
    const nodes = new Set<number>(add ? renderer.selection : []);
    for (const id of ids) {
      if (kind === "n") {
        if (add && nodes.has(id)) nodes.delete(id);
        else nodes.add(id);
      } else {
        const e = renderer.edges.get(id);
        if (e) nodes.add(e.s).add(e.t);
      }
    }
    renderer.setSelection(nodes);
    syncSelection([...renderer.selection]);
  },
  hover: (kind, id) => highlightItems(id === null ? null : [[kind, id]]),
  center: (kind, id) => renderer.center(kind === "n" ? [id] : [], kind === "e" ? [id] : []),
  edit: (kind, id, field, value, type) => void term.submit(`${kind === "n" ? nodeExpr(id) : edgeExpr(id)}.${field} = ${fieldLit(field, value, type)}`),
});

/** A Gython literal for a value typed into a field of this type (the data table, Properties). */
function fieldLit(field: string, value: string, type: string): string {
  const v = value.trim();
  if (v === "") return "None";
  if (type === "BOOLEAN") return /^(true|1|yes|t)$/i.test(v) ? "true" : "false";
  if ((type === "DOUBLE" || type === "INTEGER") && !isNaN(Number(v))) return String(Number(v));
  if (/color$/.test(field) && (/^#[0-9a-f]{6}$/i.test(v) || v.toLowerCase() in term.colors)) return colorExpr(v);
  return pyLit(value);
}

/** A text box over a node's or edge's label (Edit mode): Enter or clicking away sets it, Esc cancels.
 *  False when the label isn't showing (then it is edited in Properties). */
function editLabel(kind: "n" | "e", id: number): boolean {
  const rec = kind === "n" ? renderer.nodes.get(id) : renderer.edges.get(id);
  if (!rec?.lv || !rec.v) return false;
  document.querySelector(".canvas-label")?.remove();
  const box = document.createElement("input");
  box.className = "canvas-label";
  box.value = rec.l;
  box.setAttribute("aria-label", `Label of ${kind === "n" ? nodeExpr(id) : "the edge"}`);
  const graph = $("#graph"), canvas = graph.querySelector("canvas")!;
  // centered on the node, or the edge's middle; it follows the view while open
  const place = () => {
    if (!box.isConnected) return;
    let wx: number, wy: number, side = "inside";
    if (kind === "n") {
      const n = renderer.nodes.get(id);
      if (!n) return box.remove();
      [wx, wy] = [n.x + n.w / 2, n.y + n.h / 2];
      // where the label is drawn: beside the node (right by default), or on it
      side = n.lp ?? "right";
      if (side === "right") wx = n.x + n.w;
      else if (side === "left") wx = n.x;
      else if (side === "above") wy = n.y;
      else if (side === "below") wy = n.y + n.h;
    } else {
      const e = renderer.edges.get(id), a = e && renderer.nodes.get(e.s), b = e && renderer.nodes.get(e.t);
      if (!a || !b) return box.remove();
      [wx, wy] = [(a.x + a.w / 2 + b.x + b.w / 2) / 2, (a.y + a.h / 2 + b.y + b.h / 2) / 2];
    }
    const { sx, sy } = renderer.toScreen(wx, wy), c = canvas.getBoundingClientRect(), gr = graph.getBoundingClientRect();
    box.style.left = `${c.left - gr.left + sx}px`;
    box.style.top = `${c.top - gr.top + sy}px`;
    box.style.transform = { right: "translate(6px, -50%)", left: "translate(calc(-100% - 6px), -50%)",
      above: "translate(-50%, calc(-100% - 4px))", below: "translate(-50%, 4px)" }[side] ?? "translate(-50%, -50%)";
    requestAnimationFrame(place);
  };
  let done = false;
  const finish = (commit: boolean) => {
    if (done) return;
    done = true;
    box.remove();
    if (!commit || box.value === rec.l) return;
    noteEdited(kind === "n" ? [id] : [], kind === "e" ? [id] : []);
    void term.submit(`${kind === "n" ? nodeExpr(id) : edgeExpr(id)}.label = ${pyLit(box.value)}`, EDIT);
  };
  box.addEventListener("keydown", (ev) => {
    ev.stopPropagation();                      // typing isn't a tool shortcut
    if (ev.key === "Enter") finish(true);
    else if (ev.key === "Escape") finish(false);
  });
  box.addEventListener("blur", () => finish(true));
  graph.append(box);
  place();
  box.focus();
  box.select();
  return true;
}

/** Select similar: a dialog of the fields that tell items apart (not x, y or the name, nor a field
 *  every item shares), then a query for the items that match the given ones on the ticked fields. */
async function selectSimilar(nodes = [...renderer.selection], edges = [...renderer.edgeSelection]) {
  if (!nodes.length && !edges.length) {
    notice("Select similar: select a node or edge first");
    return;
  }
  const kinds = ([["n", nodes], ["e", edges]] as const).filter(([, ids]) => ids.length);
  const groups = await Promise.all(kinds.map(async ([k, ids]) => {
    const [info, data] = await Promise.all([loadFields(k), request<TableData>((id) => ({ type: "query", id, what: "table", kind: k, ids }))]);
    const col = new Map(data.fields.map((f, i) => [f.name, i + 2]));
    const fields = info.filter((f) => !["x", "y", "name", "source", "destination"].includes(f.name) && col.has(f.name)
      && (f.numeric ? f.min !== f.max : (f.distinct ?? 0) > 1)).map((f) => {
      // a shape is stored as a number (circle 2, diamond 12) but is a kind, not a quantity: no tolerance
      const numeric = f.numeric && f.name !== "style";
      const vals = [...new Set(data.rows.map((r) => r[col.get(f.name)!]))].map((v) => (f.name === "style" ? shapeName(v) ?? v : v));
      const nums = vals.filter((v): v is number => typeof v === "number");
      const hint = vals.length === 1 ? String(vals[0]) : numeric && nums.length === vals.length
        ? `${fmtNum(Math.min(...nums), false)} – ${fmtNum(Math.max(...nums), false)}` : `${vals.length} values: ${vals.slice(0, 3).join(", ")}${vals.length > 3 ? ", …" : ""}`;
      return { name: f.name, hint, numeric, checked: f.name === "color" };
    });
    return { key: k, label: k === "n" ? `Nodes like the ${ids.length} selected` : `Edges like the ${ids.length} selected`, fields, data, col, ids };
  }));
  const res = await similarDialog({ title: "Select similar",
    note: "Tick what to match. Fields every item shares aren't listed: matching them would select everything.", groups });
  if (!res) return;
  const parts: string[] = [];
  const before: string[] = [];
  for (const g of groups) {
    const want = res.fields[g.key];
    if (!want.length) continue;
    const spell = (id: number) => (g.key === "n" ? nodeExpr(id) : edgeExpr(id));
    const items = g.data.rows.map((r) => [g.key, r[0] as number] as Item);
    const conds = want.map(({ name, tol }) => {
      const i = g.col.get(name)!;
      const vals = g.data.rows.map((r) => r[i]);
      const nums = vals.filter((v): v is number => typeof v === "number");
      if (tol > 0 && nums.length === vals.length) {
        const lo = Math.min(...nums), hi = Math.max(...nums);
        return `${fmtNum(lo - Math.abs(lo) * tol, false)} <= x.${name} <= ${fmtNum(hi + Math.abs(hi) * tol, false)}`;
      }
      // each distinct value, by an item that has it (so colors and the like need no spelling out)
      const reps = new Map<unknown, number>();
      g.data.rows.forEach((r) => { if (!reps.has(r[i])) reps.set(r[i], r[0] as number); });
      const by = [...reps.values()].map((id) => `${spell(id)}.${name}`);
      if (by.length > 8) {   // many values: gathered once, from the items (sel when that's them), not listed
        const v = `_like_${g.key}_${name}`;
        before.push(`${v} = set(y.${name} for y in ${editTarget(items)})`);
        return `x.${name} in ${v}`;
      }
      return by.length === 1 ? `x.${name} == ${by[0]}` : `x.${name} in (${by.join(", ")})`;
    });
    parts.push(`g.${g.key === "n" ? "nodes" : "edges"}.where(lambda x: ${conds.join(" and ")})`);
  }
  if (!parts.length) {
    notice("Select similar: tick a field to match");
    return;
  }
  if (res.add) parts.unshift("sel");
  await term.submit(`${before.map((b) => b + "; ").join("")}select(${parts.length === 1 ? parts[0] : parts.map((p) => `list(${p})`).join(" + ")}, edges=True)`, EDIT);
}

/** Add a field (Properties): its name and kind, and a value for the selected items. */
async function addFieldTo(nodes: number[], edges: number[]) {
  const name = (await ask({ title: "Add a field", label: "Name", placeholder: "e.g. role",
    note: "A new field on every " + (nodes.length && edges.length ? "node and edge" : nodes.length ? "node" : "edge") + "; the selected ones get the value you give next." }))?.trim();
  if (!name) return;
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)) {
    notice("A field name is letters, digits and _ (not starting with a digit)");
    return;
  }
  const type = await choose({ title: `${name}: what kind of value?`, choices: [{ label: "Text", value: "VARCHAR" }, { label: "Number", value: "DOUBLE" }, { label: "Yes / no", value: "BOOLEAN" }] });
  if (!type) return;
  const value = await ask({ title: `${name} for the selected`, label: "Value (empty: none)", allowEmpty: true, type: type === "DOUBLE" ? "number" : "text" });
  if (value === null) return;
  const code: string[] = [];
  for (const [k, ids] of [["n", nodes], ["e", edges]] as const)
    if (ids.length) code.push(`${k === "n" ? "addNodeField" : "addEdgeField"}(${JSON.stringify(name)}, "${type}", None)`);
  if (value !== "") code.push(`${editTarget(nodeEdgeItems(nodes, edges))}.${name} = ${fieldLit(name, value, type)}`);
  await term.submit(code.join("; "), EDIT);
}

/** Line up or evenly space the selected nodes (alignNodes, distributeNodes), picked in a dialog. */
async function alignSelection(nodes = [...renderer.selection]) {
  if (nodes.length < 2) {
    notice("Align: select two or more nodes first");
    return;
  }
  const how = await choose({ title: `Line up ${nodes.length} nodes`, choices: [
    { label: "Left edges", value: 'alignNodes("left"' }, { label: "Centres, in a column", value: 'alignNodes("center"' },
    { label: "Right edges", value: 'alignNodes("right"' }, { label: "Top edges", value: 'alignNodes("top"' },
    { label: "Middles, in a row", value: 'alignNodes("middle"' }, { label: "Bottom edges", value: 'alignNodes("bottom"' },
    { label: "Spread evenly across", value: 'distributeNodes("x"' }, { label: "Spread evenly down", value: 'distributeNodes("y"' }] });
  if (!how) return;
  noteEdited(nodes, []);
  await term.submit(`${how}, ${editTarget(nodeEdgeItems(nodes, []))})`, EDIT);
}

/** The selected nodes as the next cluster (the Cluster tool's field and numbering), with a live
 *  shape around everyone in it: changing a node's cluster in Properties moves it in or out. */
async function newCluster(nodes = [...renderer.selection]) {
  if (!nodes.length) {
    notice("New cluster: select nodes first");
    return;
  }
  const field = clusterTool.field, info = await request<ClusterInfo>((id) => ({ type: "clusterInfo", id, field }));
  const v = info.type === "VARCHAR" ? JSON.stringify(String(info.next)) : String(info.next);
  const q = JSON.stringify(`${field} == ${v.replace(/"/g, "'")}`);
  await term.submit(`labelCluster(${editTarget(nodeEdgeItems(nodes, []))}, ${v}, ${JSON.stringify(field)}); encircle(${q}, label="Cluster ${info.next}")`, EDIT);
}

/** Shapes around each group of a field (encircleBy), picked from the fields with a few values. */
async function showClusters() {
  // text with 2–24 values, or whole numbers spanning at most 24 (cluster ids); numbers report a range, not a count
  const groups = (f: FieldInfo) => f.numeric ? (f.integer && f.max !== undefined && f.min !== undefined ? f.max - f.min + 1 : 0) : f.distinct ?? 0;
  const fields = (await loadFields("n")).filter((f) => !["x", "y", "name", "label"].includes(f.name) && groups(f) >= 2 && groups(f) <= 24);
  if (!fields.length) {
    notice("Show clusters: no field has a few values to group by; select nodes and press Ctrl/Cmd+G to make a cluster");
    return;
  }
  const field = await choose({ title: "Draw a shape around each group of…", choices: fields.map((f) => ({ label: f.numeric ? `${f.name} (${f.min}–${f.max})` : `${f.name} (${f.distinct} groups)`, value: f.name })) });
  if (field) await term.submit(`encircleBy(${JSON.stringify(field)}, label=True)`, EDIT);
}

/** Copy the selected nodes (and the edges among them) 20 screen pixels down and right; the copies become the selection. */
async function duplicateSelection(nodes = [...renderer.selection]) {
  if (!nodes.length) {
    notice("Duplicate: select nodes first");
    return;
  }
  const d = fmtNum(20 / renderer.getView()[2], false);
  noteEdited(nodes, []);
  await term.submit(`select(duplicate(${editTarget(nodeEdgeItems(nodes, []))}, dx=${d}, dy=${d}))`, EDIT);
}

// new nodes and edges drawn in Edit mode take the look of the last one edited
let lookNode: number | null = null, lookEdge: number | null = null;
function noteEdited(nodes: number[], edges: number[]) {
  if (nodes.length) lookNode = nodes[0];
  if (edges.length) lookEdge = edges[0];
}

// the Brush: the fields it sets (ticked) and their values; a new brush paints just the color
const brushState: Brush = Object.fromEntries(BRUSH_FIELDS.map(([n]) => [n, { on: n === "color", value: ({
  color: "#e8384f", size: "20", style: "circle", strokecolor: "#ffffff", width: "2", labelcolor: "#ffffff",
  labelsize: "1", labelvisible: "true" } as Record<string, string>)[n] }]));
try {
  const kept = JSON.parse(localStorage.getItem("guess.brush") ?? "{}");
  for (const n of Object.keys(brushState)) if (kept[n]) brushState[n] = { on: !!kept[n].on, value: String(kept[n].value) };
} catch { /* storage unavailable */ }
const saveBrush = () => { try { localStorage.setItem("guess.brush", JSON.stringify(brushState)); } catch { /* */ } };
/** setStyle(expr, the ticked fields); false when nothing is ticked */
function applyBrush(expr: string): boolean {
  const args = BRUSH_FIELDS.filter(([n]) => brushState[n].on).map(([n]) => {
    const v = brushState[n].value;
    return `${n}=${n === "style" ? JSON.stringify(v) : fieldLit(n, v, BRUSH_TYPE[n])}`;
  });
  if (!args.length) {
    notice("Brush: tick a field to paint in the Properties panel");
    return false;
  }
  void term.submit(`setStyle(${expr}, ${args.join(", ")})`, EDIT);
  return true;
}

// the sampler: the next node or edge clicked gives fields to the selection, or loads the Brush
let sampling: { fields: string[]; nodes: number[]; edges: number[] } | "brush" | null = null;
function startSampling(s: NonNullable<typeof sampling>) {
  sampling = s;
  $("#graph").dataset.sampling = "";
  notice(s === "brush" ? "Click a node or edge to load the Brush from it (Esc: cancel)"
    : `Click a node or edge to copy its ${s.fields.join(" and ")} (Shift-click: keep sampling · Esc: cancel)`);
}
function stopSampling() {
  sampling = null;
  delete $("#graph").dataset.sampling;
  status.textContent = "";
  void previewSample(null);
}
/** While a field's sampler is on: the hovered item's value shown in that field (put back when off it). */
let previewOf: string | null = null, previewSeq = 0;
async function previewSample(hit: Hit) {
  const key = hit ? `${hit.kind}${hit.id}` : null;
  if (key === previewOf) return;
  previewOf = key;
  const seq = ++previewSeq;
  const s = sampling;
  const input = s && s !== "brush" ? document.querySelector<HTMLInputElement | HTMLSelectElement>(`#side-props [data-field="${s.fields[0]}"]`) : null;
  for (const el of document.querySelectorAll<HTMLInputElement | HTMLSelectElement>("#side-props .pp-previewing")) {
    el.value = el.dataset.was ?? el.value;
    el.classList.remove("pp-previewing");
  }
  if (!hit || !input || input.type === "checkbox" || s === "brush" || !s) return;
  const data = await request<TableData>((id) => ({ type: "query", id, what: "table", kind: hit.kind, ids: [hit.id] }));
  const i = data.fields.findIndex((f) => f.name === s.fields[0]);
  if (seq !== previewSeq || i < 0) return;
  const v = data.rows[0]?.[i + 2];
  input.dataset.was = input.value;
  input.value = s.fields[0] === "style" ? shapeName(v) ?? "" : v === null || v === undefined ? "" : String(v);
  input.classList.add("pp-previewing");
}
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && sampling) {
    ev.stopPropagation();
    stopSampling();
    notice("Esc: sampling canceled");
  }
}, true);
/** The Brush on a shape: the ticked fields a shape has (color, outline color, label color, size, shown). */
function paintHull(id: number) {
  const code = ["color", "strokecolor", "labelcolor", "labelsize", "labelvisible"].filter((n) => brushState[n].on)
    .map((n) => `getConvexHull(${id}).${n} = ${fieldLit(n, brushState[n].value, BRUSH_TYPE[n])}`).join("; ");
  if (code) void term.submit(code, EDIT);
  else notice("Brush: tick color, outline or a label field to paint a shape");
}

async function takeSample(hit: { kind: "n" | "e" | "h"; id: number } | null, shift: boolean) {
  const s = sampling;
  if (!s) return;
  if (!hit) {
    notice("Click a node, edge or shape to sample (Esc: cancel)");
    return;
  }
  const data = await request<TableData>((id) => hit.kind === "h" ? { type: "query", id, what: "hulls", ids: [hit.id] }
    : { type: "query", id, what: "table", kind: hit.kind, ids: [hit.id] });
  const names = data.fields.map((f) => f.name), row = data.rows[0] ?? [];
  const val = (f: string) => (names.includes(f) ? row[names.indexOf(f) + 2] : undefined);
  const what = { n: "node", e: "edge", h: "shape" }[hit.kind];
  if (s === "brush") {
    for (const [n] of BRUSH_FIELDS) {
      const from = n === "size" ? (hit.kind === "n" ? "width" : null) : n === "width" ? (hit.kind === "e" ? "width" : null)
        : n === "style" ? (hit.kind === "n" ? n : null) : n === "strokecolor" && hit.kind === "e" ? null : n;
      const v = from ? val(from) : undefined;
      if (v === undefined || v === null) continue;
      brushState[n] = { on: true, value: n === "style" ? shapeName(v) ?? "circle" : String(v) };
    }
    saveBrush();
    notice(`Brush loaded from the ${what}`);
  } else {
    const missing = s.fields.find((f) => !names.includes(f));
    if (missing) {
      notice(`That ${what} has no ${missing}: click another, or Esc`);
      return;
    }
    const src = hit.kind === "h" ? `getConvexHull(${hit.id})` : spellItems([[hit.kind, hit.id]]);
    const who = editTarget(nodeEdgeItems(s.nodes, s.edges));
    const code = who ? s.fields.map((f) => `${who}.${f} = ${src}.${f}`).join("; ") : "";
    if (code) {
      noteEdited(s.nodes, s.edges);
      await term.submit(code, EDIT);
    }
  }
  if (!shift) {
    sampling = null;
    delete $("#graph").dataset.sampling;
  }
  previewOf = null;
  if (side === "props") void propsPanel.show();
}

const propsPanel = new PropsPanel($("#side-props"), {
  table: (kind, ids) => request<TableData>((id) => ({ type: "query", id, what: "table", kind, ids })),
  selection: () => ({ nodes: [...renderer.selection], edges: [...renderer.edgeSelection], hulls: [...renderer.hullSelection] }),
  hullTable: (ids) => request<TableData>((id) => ({ type: "query", id, what: "hulls", ids })),
  spell: (nodes, edges) => editTarget(nodeEdgeItems(nodes, edges)),
  lit: fieldLit,
  run: (code) => term.submit(code, EDIT),
  colors: () => term.colors,
  edited: noteEdited,
  sample: (fields, nodes, edges) => startSampling({ fields, nodes, edges }),
  brush: () => (tool === "paint" ? brushState : null),
  brushChanged: saveBrush,
  sampleBrush: () => startSampling("brush"),
  duplicate: () => void duplicateSelection(),
  stamps: () => stamps,
  stampFor: (kind) => stampFor[kind],
  useStamp: (kind, i) => useStamp(kind, i),
  removeStamp: (i) => removeStamp(i),
  align: () => void alignSelection(),
  rename: (id, name) => void term.submit(`renameNode(${nodeExpr(id)}, ${JSON.stringify(name)})`, EDIT),
  newCluster: () => void newCluster(),
  showClusters: () => void showClusters(),
  clearShapes: () => void term.submit("removeConvexHulls()", EDIT),
  similar: () => void selectSimilar(),
  addField: (nodes, edges) => void addFieldTo(nodes, edges),
  preview: (hex, nodes, edges, field) => {
    if (!hex) return clearPreview();
    const c = parseInt(hex.slice(1), 16);
    renderer.setPreviewColors(new Map(nodes.map((i) => [i, c])), new Map(edges.map((i) => [i, c])), field);
  },
});
dataTable.root.hidden = false;

async function openTable(kind: "n" | "e" = "n", ids: number[] | null = null, fields?: string[]) {
  $("#table-pane").hidden = false;
  $("#btn-table").setAttribute("aria-pressed", "true");
  dataTable.setSelection(renderer.selection, edgesAmong(renderer.selection));
  await dataTable.show(kind, ids, fields ?? null);
}
function closeTable() {
  $("#table-pane").hidden = true;
  $("#btn-table").setAttribute("aria-pressed", "false");
}
$("#btn-table").addEventListener("click", () => ($("#table-pane").hidden ? void openTable() : closeTable()));
$(".table-close").addEventListener("click", closeTable);
Object.defineProperty(dataTable, "visible", { get: () => !$("#table-pane").hidden });
{
  // drag the table's top edge to resize
  const pane = $("#table-pane");
  const KEY = "guess.tableHeight";
  try {
    const h = Number(localStorage.getItem(KEY));
    if (h > 60) pane.style.height = `${h}px`;
  } catch { /* storage unavailable */ }
  const handle = $(".table-resize");
  handle.addEventListener("pointerdown", (ev) => {
    handle.setPointerCapture(ev.pointerId);
    const y0 = ev.clientY, h0 = pane.getBoundingClientRect().height;
    const move = (e: PointerEvent) => {
      pane.style.height = `${Math.max(80, Math.min(window.innerHeight - 200, h0 - (e.clientY - y0)))}px`;
    };
    const up = () => {
      handle.removeEventListener("pointermove", move);
      handle.removeEventListener("pointerup", up);
      try { localStorage.setItem(KEY, String(Math.round(pane.getBoundingClientRect().height))); } catch { /* ignore */ }
    };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", up);
  });
}

/** a selection made in Python, on the display */
let pendingSelect: [number[], number[]] | null = null;
function showSelected(nodes: number[], edges: number[] = []) {
  renderer.setSelection(nodes, edges);
  dataTable.setSelection(nodes, [...new Set([...edgesAmong(nodes), ...edges])]);
  status.textContent = nodes.length || edges.length ? `${nodes.length + edges.length} selected` : "";
  if (side === "props") void propsPanel.show();
}

/** the Path and Heat tools' color (Settings → Tools); orange reads on dark and light backgrounds alike */
let pathColor = localStorage.getItem("guess.pathColor") ?? "#ffa500";

let refreshTimer = 0;
/** After any command: refresh the open table (coalesced). */
function afterRun() {
  clearTimeout(refreshTimer);
  refreshTimer = window.setTimeout(() => {
    void dataTable.refresh();
    if (side === "vars") void varsPanel.show();
    if (side === "props") void propsPanel.show();
  }, 150);
}

// command palette
const palette = new Palette(async () => {
  const items: PaletteItem[] = [];
  const [idx, cookbooks] = await Promise.all([loadHelp(), loadRecipes()]);
  for (const c of idx.commands) {
    const noArgs = /\(\)$/.test(c.sig);
    items.push({ kind: "command", label: c.name, detail: c.doc.split("\n")[0] || c.sig, run: () => term.insert(noArgs ? `${c.name}()` : `${c.name}(`) });
  }
  for (const e of idx.examples) items.push({ kind: "example", label: e.title, detail: e.code.split("\n")[0] + (e.code.includes("\n") ? " …" : "") + ` ${e.tags}`, run: () => term.insert(e.code) });
  // cookbook recipes open their book at the recipe, in the Help panel
  const books = new Map(cookbooks.books.map((b) => [b.book, b.title]));
  for (const r of cookbooks.recipes) {
    items.push({ kind: "recipe", label: r.title, detail: `${books.get(r.book) ?? r.book} · ${r.chapter}`, run: () => void openSide("help", `cookbook:${r.book}#${r.id}`) });
  }
  for (const code of term.recent()) items.push({ kind: "recent", label: code.split("\n")[0], detail: code.includes("\n") ? "…" : "", run: () => term.insert(code) });
  syncMenuState();
  for (const b of document.querySelectorAll<HTMLButtonElement>(".menu-pop button, [data-tool], #stop")) {
    if (b.id === "btn-palette" || b.disabled || b.classList.contains("menu-sub-title")) continue;
    const label = b.getAttribute("aria-label")
      || [...b.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent).join("").trim();
    if (!label) continue;
    const path: string[] = [];
    for (let s = b.closest(".menu-sub"); s; s = s.parentElement?.closest(".menu-sub") ?? null) {
      path.unshift(s.querySelector(":scope > .menu-sub-title")?.textContent ?? "");
    }
    const root = b.closest(".menu-root")?.querySelector(".menu-title")?.textContent;
    const menu = root ? [root, ...path].join(" › ") : undefined;
    // one that needs a selection is listed with why it can't run yet (choosing it says so too)
    const why = b.getAttribute("aria-disabled") === "true" ? `Not yet: ${b.title}` : "";
    items.push({ kind: "action", label: menu ? `${menu} › ${label}` : `Tool: ${label}`, detail: why || b.title || b.dataset.run || (b.dataset.runSel ?? b.dataset.runField ?? b.dataset.runAsk)?.replace(/\{(sel|first|second|field|field2|value|show|showlow)\}/g, "…") || "", run: () => b.click() });
  }
  for (const n of renderer.nodes.values()) {
    items.push({ kind: "node", label: n.name, detail: n.l && n.l !== n.name ? n.l : "", run: () => {
      renderer.setSelection([n.i]);
      syncSelection([n.i]);
      renderer.center([n.i]);
    } });
  }
  try {
    for (const f of await loadFields("n")) {
      if (f.numeric || !f.values || ["color", "strokecolor", "labelcolor", "label", "image"].includes(f.name)) continue;
      for (const [v, count] of f.values.slice(0, 40)) {
        if (v === null) continue;
        items.push({ kind: "value", label: `${f.name} == ${String(v)}`, detail: `${count} node${count === 1 ? "" : "s"}`, run: () => void term.submit(`select(${f.name} == ${pyLit(v)})`) });
      }
    }
  } catch { /* busy */ }
  return items;
});
$("#search").addEventListener("click", () => void palette.open());
document.addEventListener("keydown", (ev) => {
  if ((ev.metaKey || ev.ctrlKey) && !ev.altKey && ev.key.toLowerCase() === "k") {
    ev.preventDefault();
    if (palette.isOpen) palette.close();
    else void palette.open();
  } else if (ev.key === "F1") {
    ev.preventDefault();
    void openSide(side === "help" ? null : "help");
  }
}, true);

// ---- start --------------------------------------------------------------------------
/** Settings → Console → R color names: colorNames("r") at start-up */
function rColorNames(): boolean {
  try {
    return localStorage.getItem("guess.colorNames") === "r";
  } catch {
    return false;
  }
}
async function onReady() {
  term.docs = await request<Record<string, string>>((id) => ({ type: "docs", id }));
  if (rColorNames()) await request<boolean>((id) => ({ type: "run", id, code: 'colorNames("r")', quiet: true }));
  term.colors = await request<Record<string, string>>((id) => ({ type: "colors", id }));
  term.scales = await request<Record<string, [string, string[]]>>((id) => ({ type: "scales", id }));
  try {
    await restoreUploads();
    if (sharedSession) {
      try {
        const text = await unpackSession(sharedSession);
        await request((id) => ({ type: "writeFile", id, name: "shared.guess", data: new TextEncoder().encode(text) }));
        await term.submit(`makeFromSession("shared.guess")`, { boot: true });
      } catch (e) {
        term.error(`Could not open the shared link: ${e}`);
      }
    } else if (appManifestUrl) {
      await loadApp(appManifestUrl);
    } else if (loadUrl) {
      await openUrl(loadUrl);
    } else if (!params.has("new") && await restoreAutosave()) {
      term.note("Restored your previous session and its console (variables are not restored). Settings → Start fresh forgets it.");
    } else {
      showWelcome(!params.has("blank"));
      if (!params.has("blank")) await term.submit(`makeFromGDF("sample.gdf")`, { boot: true });
    }
  } finally {
    started = true;
    term.started();                    // cells typed or pasted while GUESS was starting
  }
  for (const file of earlyDrops.splice(0)) await openFile(file);
  window.setTimeout(() => offerTip("box"), 2500);
  term.focus();
}

/** examples=false (?blank): the examples use the sample graph's fields, so leave them out */
function showWelcome(examples = true) {
  term.note("GUESS — write Gython (Python for graphs) in the cell below and press Shift+Enter. " +
    "New here? demo() takes you on a tour, help() opens the help." + (examples ? " Or click an example to try it:" : ""));
  if (examples) term.examples([
    "demo()",
    "(freq > 100).color = red",
    "dept >> color",
    "groupBy(dept)",
    "sortBy(degree)[-5:]",
    "gemLayout()",
    "plotSizesPie(dept)",
    'for n in (dept == "dept3"):\n    n.labelvisible = true',
    "help()",
  ]);
}

/** Settings → Start fresh (or ?fresh): forget what GUESS saved in this browser (the
 * autosaved session in IndexedDB, and history, settings and panel sizes in
 * localStorage) and reload with nothing but the sample graph. */
async function freshStart(confirmFirst = true) {
  if (confirmFirst && !window.confirm(
    "Start fresh?\n\nThis clears what GUESS has saved in this browser: the autosaved session, " +
    "your command history, settings (theme, tips, editor mode) and panel sizes. " +
    "Files uploaded this session are removed; files you've downloaded aren't touched. The page reloads with the sample graph.")) return;
  wiping = true;
  clearTimeout(saveTimer);
  await new Promise<void>((resolve) => {
    try {
      const req = indexedDB.deleteDatabase("guess");
      req.onsuccess = req.onerror = req.onblocked = () => resolve();
    } catch {
      resolve();
    }
  });
  try {
    for (const k of Object.keys(localStorage)) if (k.startsWith("guess.")) localStorage.removeItem(k);
  } catch { /* storage unavailable */ }
  location.replace(pageUrl());               // no ?load, #s= or ?fresh: a clean start
}

/** A file the code asked for wasn't found: GUESS can't read the computer's disk,
 *  so offer to upload it and put the cell back with the uploaded name in its place. */
function offerUpload(d: HTMLElement, missing: string, code: string) {
  const p = document.createElement("div");
  p.className = "missing-file";
  const base = missing.split(/[\\/]/).pop() || missing;
  p.append(location.protocol === "guess:"            // the desktop app reads real paths (worker.ts)
    ? `Check the path, or upload a copy of ${base} to this session and use its name alone, e.g. "${base}". `
    : `GUESS can't open files on your computer by their path. Upload ${base}, then read it as "upload/${base}" (kept in this browser for later visits). `);
  const input = document.createElement("input");
  input.type = "file";
  input.hidden = true;
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = `Upload ${base}…`;
  b.onclick = () => input.click();
  input.onchange = async () => {
    const file = input.files?.[0];
    if (!file) return;
    const { name } = await putFile(file);
    b.disabled = true;
    b.textContent = `Uploaded ${name}`;
    // the same cell, reading the uploaded copy: ready to run
    term.edit(code.split(JSON.stringify(missing)).join(JSON.stringify(name)).split(`'${missing}'`).join(`"${name}"`));
  };
  p.append(b, input);
  d.append(p);
}

/** File → Files…: upload documents (see putFile), list them and remove them.
 *  Uploading doesn't open them. */
function filesDialog() {
  const dlg = document.createElement("dialog");
  dlg.className = "ask-dialog files-dialog";
  const eg = location.protocol === "guess:" ? "notes.txt" : "upload/notes.txt";
  dlg.innerHTML = `<h3>Files</h3>
    <p>Files for this session, read by name, e.g. <code>makeFromSentences("${eg}")</code> or
    <code>open("${eg}").read()</code>. Drop files here to add them. ${location.protocol === "guess:"
      ? "They stay in this window only: reopening GUESS removes them."
      : "Files you drop or upload are kept in this browser, in upload/, for later visits, until you remove them here or use Settings → Start fresh. Other files go when you reload."}</p>
    <ul class="files-list"></ul>
    <div class="ask-actions"><input type="file" multiple hidden />
    <button type="button" class="files-upload">Upload…</button><button type="button" class="primary files-close">Close</button></div>`;
  const list = dlg.querySelector<HTMLUListElement>(".files-list")!;
  const input = dlg.querySelector<HTMLInputElement>("input[type=file]")!;
  const show = (files: { name: string; size: number }[]) => {
    list.replaceChildren();
    if (!files.length) {
      const li = document.createElement("li");
      li.className = "files-empty";
      li.textContent = "No files yet.";
      list.append(li);
    }
    for (const f of files.sort((a, b) => a.name.localeCompare(b.name))) {
      const li = document.createElement("li");
      const name = document.createElement("code");
      name.textContent = f.name;
      const size = document.createElement("span");
      size.className = "files-size";
      size.textContent = f.size < 1024 ? `${f.size} B` : f.size < 1048576 ? `${(f.size / 1024).toFixed(1)} kB` : `${(f.size / 1048576).toFixed(1)} MB`;
      const rm = document.createElement("button");
      rm.type = "button";
      rm.textContent = "Remove";
      rm.title = `Delete ${f.name} from this session`;
      rm.onclick = async () => {
        if (f.name.startsWith("upload/")) await store.del(f.name);
        show(await request((id) => ({ type: "files", id, remove: f.name })));
      };
      li.append(name, size, rm);
      list.append(li);
    }
  };
  const refresh = async () => show(await request((id) => ({ type: "files", id })));
  const upload = async (files: File[]) => {
    for (const file of files) await putFile(file);
    await refresh();
  };
  input.onchange = async () => {
    await upload(Array.from(input.files ?? []));
    input.value = "";
  };
  // files dropped on the dialog are uploaded, not opened (stopPropagation keeps the page's drop handler out)
  dlg.addEventListener("dragover", (ev) => { ev.preventDefault(); ev.stopPropagation(); dlg.classList.add("drop-target"); });
  dlg.addEventListener("dragleave", (ev) => { if (!dlg.contains(ev.relatedTarget as Node)) dlg.classList.remove("drop-target"); });
  dlg.addEventListener("drop", (ev) => {
    ev.preventDefault();
    ev.stopPropagation();
    dlg.classList.remove("drop-target");
    void upload(Array.from(ev.dataTransfer?.files ?? []));
  });
  dlg.querySelector<HTMLButtonElement>(".files-upload")!.onclick = () => input.click();
  dlg.querySelector<HTMLButtonElement>(".files-close")!.onclick = () => dlg.close();
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
  void refresh();
}
$("#files").addEventListener("click", filesDialog);

/** File → Sample graphs → More…: every bundled .gdf, click one to open it. */
function samplesDialog() {
  const names = ["sample.gdf", ...Object.keys(datasetUrls).map((p) => p.split("/").pop()!).filter((n) => n.endsWith(".gdf"))]
    .filter((n, i, a) => a.indexOf(n) === i).sort((a, b) => a.localeCompare(b));
  const dlg = document.createElement("dialog");
  dlg.className = "ask-dialog files-dialog";
  dlg.innerHTML = `<h3>Sample graphs</h3>
    <p>Every example graph that comes with GUESS (files ending in -SIMULATED are made up). Click one to open it.</p>
    <ul class="files-list"></ul>
    <div class="ask-actions"><button type="button" class="primary files-close">Close</button></div>`;
  const list = dlg.querySelector<HTMLUListElement>(".files-list")!;
  for (const n of names) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.className = "sample-pick";
    b.textContent = n;
    b.title = `makeFromGDF("${n}")`;
    b.onclick = () => {
      dlg.close();
      void term.submit(`makeFromGDF("${n}")`);
    };
    li.append(b);
    list.append(li);
  }
  dlg.querySelector<HTMLButtonElement>(".files-close")!.onclick = () => dlg.close();
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}
$("#samples-more").addEventListener("click", samplesDialog);
if (params.has("fresh")) void freshStart(false);
// ?cookbook=sna opens that cookbook in Help (&recipe=<anchor>: at a recipe); ?cookbook (empty) lists them
if (params.has("cookbook")) {
  const book = params.get("cookbook") || "list", recipe = params.get("recipe");
  void openSide("help", `cookbook:${book}${recipe ? "#" + recipe : ""}`);
}
// ?manual opens the manual in Help (&at=<anchor>: at that section)
if (params.has("manual")) void openSide("help", params.get("at") ? `manual:${params.get("at")}` : "manual");

async function restoreAutosave(): Promise<boolean> {
  const saved = await store.get<string>("autosave");
  if (!saved) return false;
  await request((id) => ({ type: "writeFile", id, name: "autosave.guess", data: new TextEncoder().encode(saved) }));
  const log = await store.get<LogCell[]>("autosaveLog");
  if (log) term.restoreLog(log, "The console from your last visit (not run again; the graph, fields and states are restored)");
  const ok = await term.submit(`makeFromSession("autosave.guess")`, { boot: true });
  if (sharedNote) term.moveToEnd(sharedNote);
  const by = await store.get<string>("autosaveVersion");   // none: saved before versions were kept
  if (by !== VERSION) {
    // a newer GUESS may read files differently: a restored graph keeps what the old one made of them
    const d = term.note(ok
      ? `This session was saved by ${by ? `GUESS ${by}` : "an earlier GUESS"}; this is ${VERSION}. ` +
        "The graph is restored as that version read it, so a fix since then won't show until you load the file again. "
      : `Your saved session (from ${by ? `GUESS ${by}` : "an earlier GUESS"}) couldn't be restored by GUESS ${VERSION}, ` +
        "so you have the sample graph; the next autosave replaces the old session. ");
    const action = (label: string, run: () => void) => {
      const b = d.appendChild(document.createElement("button"));
      b.type = "button";
      b.className = "note-action";
      b.textContent = label;
      b.onclick = run;
    };
    if (!ok) action("Download the old session", () => void download("autosave.guess", new Blob([saved], { type: "text/plain" })));
    action("Start fresh", () => void freshStart());
    if (ok) await store.set("autosaveVersion", VERSION);   // said once, not on every reload
  }
  return ok;
}

async function openUrl(url: string) {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    const name = (new URL(url, document.baseURI).pathname.split("/").pop() || "graph").replace(/[^\w.\-]/g, "_");
    await openFile(new File([await res.arrayBuffer()], name), false, true);   // a link is fetched again next time
  } catch (e) {
    term.error(`Could not load ${url}: ${e}`);
  }
}

async function main() {
  await renderer.init();
  themeReady();
  const files: Record<string, string> = {};
  for (const [path, text] of Object.entries(pyFiles)) files[path.split("/").pop()!] = text;
  status.textContent = "Starting…";
  const data: Record<string, string> = { "sample.gdf": sampleGdf };
  const lazy: Record<string, string> = {};
  for (const [path, url] of Object.entries(datasetUrls)) {
    const name = path.split("/").pop()!.replace(/^README\.md$/, "datasets-README.md");
    if (url.startsWith("data:")) data[name] = await (await fetch(url)).text(); // tiny files Vite inlined
    else lazy[name] = new URL(url, document.baseURI).href;
  }
  let extensions: unknown[] = [];
  try { extensions = JSON.parse(localStorage.getItem(EXT_KEY) ?? "[]"); } catch { /* unreadable: none */ }
  send({ type: "init", files, data, lazy, interrupt: interruptBuf, extensions,
         safe: new URLSearchParams(location.search).has("safe") });
}

main();

// ---- resizable docks: drag a dock's inner edge (the chart panels' width); remembered here ----
{
  const key = (where: string) => `guess.dock.${where}`;
  for (const where of ["left", "right", "bottom"]) {
    let saved: number | null = null;
    try { saved = Number(localStorage.getItem(key(where))) || null; } catch { /* no storage */ }
    const el = document.getElementById(`dock-${where}`);
    if (!el || !saved) continue;
    if (where === "bottom") {
      el.style.height = `${saved}px`;
      el.classList.add("sized-bottom");
    } else el.style.flex = `0 0 ${Math.max(160, Math.min(window.innerWidth * 0.6, saved))}px`;
  }
  regionHandles((where, size) => {
    try { localStorage.setItem(key(where), String(Math.round(size))); } catch { /* no storage */ }
  });
}

// ---- resizable console (beside the graph; below it on narrow screens) ---------------------
{
  const divider = $("#divider");
  const consoleEl = $("#console");
  const narrow = window.matchMedia("(max-width: 760px)");
  const vertical = () => narrow.matches;
  const KEY = "guess.consoleWidth";
  const applyStored = () => {
    // a dragged size only applies in the orientation it was made in
    consoleEl.style.flex = "";
    if (vertical()) return;
    try {
      const w = Number(localStorage.getItem(KEY));
      if (w > 0) consoleEl.style.flex = `0 0 ${Math.min(w, window.innerWidth - 240)}px`;
    } catch {
      /* storage unavailable */
    }
  };
  applyStored();
  narrow.addEventListener("change", applyStored);
  divider.addEventListener("pointerdown", (ev) => {
    divider.setPointerCapture(ev.pointerId);
    const col = vertical();
    const start = col ? ev.clientY : ev.clientX;
    const rect = consoleEl.getBoundingClientRect();
    const startSize = col ? rect.height : rect.width;
    let size = startSize;
    const move = (e: PointerEvent) => {
      const delta = (col ? e.clientY : e.clientX) - start;
      const limit = (col ? window.innerHeight - 140 : window.innerWidth - 240);
      size = Math.max(col ? 60 : 260, Math.min(limit, startSize - delta));
      consoleEl.style.flex = `0 0 ${size}px`;
    };
    const up = () => {
      divider.removeEventListener("pointermove", move);
      divider.removeEventListener("pointerup", up);
      if (!col) {
        try {
          localStorage.setItem(KEY, String(Math.round(size)));
        } catch {
          /* storage unavailable */
        }
      }
    };
    divider.addEventListener("pointermove", move);
    divider.addEventListener("pointerup", up);
  });
}

// for debugging and tests in the dev server only
if (import.meta.env.DEV) {
  // test and figure scripts: put a file in the app's file space without opening it
  const writeFile = (name: string, text: string) =>
    request((id) => ({ type: "writeFile", id, name, data: new TextEncoder().encode(text) }));
  (window as unknown as { __guess: unknown }).__guess = { renderer, term, writeFile, fisheye, split, lastPrint: () => lastPrint };
}
