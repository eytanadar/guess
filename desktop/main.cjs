// GUESS as a desktop app: the offline web build (app/site), served at guess://app/
// with the cross-origin isolation headers Pyodide's worker needs (the web version
// fakes them with coi-serviceworker.js). Pyodide packages that aren't bundled are
// fetched from the Pyodide CDN on first use and kept in the user's data folder.
const { app, BrowserWindow, dialog, net, protocol, shell } = require("electron");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { isNewer, newestVersion } = require("./update.cjs");

const SITE = path.join(__dirname, "app", "site");
const { pyodideCdn } = JSON.parse(fs.readFileSync(path.join(__dirname, "app", "config.json"), "utf8"));
const ORIGIN = "guess://app";
// docs aren't bundled (prepare.mjs): the front page, manual and cookbooks open on the web site
const SITE_URL = "https://www.cond.org/guess/";
const online = (url) => {
  if (!url.startsWith(ORIGIN + "/")) return null;
  const u = new URL(url);
  return /^\/(index\.html)?$|^\/(manuals|landing)\//.test(u.pathname) ? SITE_URL + u.pathname.slice(1) + u.search + u.hash : null;
};

protocol.registerSchemesAsPrivileged([
  { scheme: "guess", privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } },
]);

const TYPES = { ".wasm": "application/wasm", ".mjs": "text/javascript", ".js": "text/javascript", ".json": "application/json" };

/** The file for a guess:// path, inside `root` only (no ../ escapes). */
function inside(root, urlPath) {
  const file = path.resolve(root, "." + path.posix.normalize(decodeURIComponent(urlPath)));
  return file === root || file.startsWith(root + path.sep) ? file : null;
}

async function serve(request) {
  const url = new URL(request.url);
  let file = inside(SITE, url.pathname === "/" ? "/index.html" : url.pathname);
  if (!file) return new Response("Forbidden", { status: 403 });
  if (!fs.existsSync(file) && url.pathname.startsWith("/pyodide/")) file = await pyodidePackage(url.pathname.slice("/pyodide/".length));
  if (!file || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return new Response("Not found", { status: 404 });
  const res = await net.fetch(pathToFileURL(file).toString());
  const headers = new Headers(res.headers);
  const type = TYPES[path.extname(file)];
  if (type) headers.set("Content-Type", type);
  headers.set("Cross-Origin-Opener-Policy", "same-origin");
  headers.set("Cross-Origin-Embedder-Policy", "credentialless");   // isolated, but CDN files and Google Fonts still load
  headers.set("Cross-Origin-Resource-Policy", "same-origin");
  return new Response(res.body, { status: 200, headers });
}

/** A Pyodide package file that isn't bundled: from the cache, or downloaded into it. */
async function pyodidePackage(name) {
  const cache = path.join(app.getPath("userData"), "pyodide");
  const file = inside(cache, "/" + name);
  if (!file) return null;
  if (fs.existsSync(file)) return file;
  const res = await net.fetch(pyodideCdn + name).catch(() => null);
  if (!res?.ok) return null;                       // offline: the import fails with Pyodide's own message
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file + ".part", Buffer.from(await res.arrayBuffer()));
  fs.renameSync(file + ".part", file);             // never a half-written package in the cache
  return file;
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1440,
    height: 900,
    title: "GUESS",
    backgroundColor: "#1c1c1e",
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false },
  });
  // GUESS's own pages (explainers) open in another app window; docs and web links in the browser
  win.webContents.setWindowOpenHandler(({ url }) => {
    const web = online(url);
    if (web) void shell.openExternal(web);
    else if (url.startsWith(ORIGIN + "/")) return { action: "allow" };
    if (/^https?:|^mailto:/.test(url)) void shell.openExternal(url);
    return { action: "deny" };
  });
  win.webContents.on("will-navigate", (ev, url) => {
    const web = online(url);
    if (!web && url.startsWith(ORIGIN + "/")) return;
    ev.preventDefault();
    if (web) void shell.openExternal(web);
    else if (/^https?:|^mailto:/.test(url)) void shell.openExternal(url);
  });
  void win.loadURL(ORIGIN + "/app/index.html");
  return win;
}

// Downloads live on one GitHub release; the installers' names carry the version.
const RELEASE_API = "https://api.github.com/repos/eytanadar/guess/releases/tags/desktop";
const RELEASE_PAGE = "https://github.com/eytanadar/guess/releases/tag/desktop";

/** Once per launch: if the release has a newer version, offer to open its page. Offline or any error: say nothing. */
async function checkForUpdate(win) {
  try {
    const res = await net.fetch(RELEASE_API, { headers: { Accept: "application/vnd.github+json" } });
    if (!res.ok) return;
    const latest = newestVersion(((await res.json()).assets || []).map((a) => a.name));
    if (!latest || !isNewer(latest, app.getVersion()) || win.isDestroyed()) return;
    const { response } = await dialog.showMessageBox(win, {
      type: "info",
      buttons: ["Download", "Later"],
      defaultId: 0,
      cancelId: 1,
      message: "A new version of GUESS is available",
      detail: `Version ${latest} is out; you have ${app.getVersion()}. Download opens the release page, where you can install it over this one.`,
    });
    if (response === 0) void shell.openExternal(RELEASE_PAGE);
  } catch {}
}

app.whenReady().then(() => {
  protocol.handle("guess", serve);
  const win = createWindow();
  win.webContents.once("did-finish-load", () => void checkForUpdate(win));
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
