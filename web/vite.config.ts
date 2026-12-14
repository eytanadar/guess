import { copyFileSync, createReadStream, existsSync, mkdirSync, readFileSync, renameSync, statSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import { comparisonHtml, comparisonSource } from "./scripts/copy-manuals.mjs";

// The dev server serves the built manual (docs/manual/build) at /manuals/ and
// the cookbooks (cookbooks/build) at /manuals/cookbooks/, as the deployed site
// does (scripts/copy-manuals.mjs), so Help → Manual and Help → Cookbooks work,
// and the comparison page (docs/comparison) at /manuals/comparison/.
const MANUAL_DIR = join(import.meta.dirname, "..", "docs", "manual", "build");
const COOKBOOK_DIR = join(import.meta.dirname, "..", "cookbooks", "build");
const TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8", ".pdf": "application/pdf", ".epub": "application/epub+zip",
  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".tex": "text/plain; charset=utf-8", ".md": "text/markdown; charset=utf-8", ".mmd": "text/plain; charset=utf-8",
};
const manuals = (): Plugin => ({
  name: "guess-manuals",
  configureServer(server) {
    server.middlewares.use("/manuals", (req, res, next) => {
      let path = decodeURIComponent((req.url ?? "/").split("?")[0]);
      let dir = MANUAL_DIR;
      if (path.startsWith("/cookbooks/data/")) {
        const name = path.slice("/cookbooks/data/".length);
        const found = [join(COOKBOOK_DIR, "..", "data"), join(MANUAL_DIR, "..", "..", "..", "gdfs")]
          .map((d) => join(d, name)).find((f) => !name.includes("/") && existsSync(f));
        if (!found) return next();
        res.setHeader("Content-Type", name.endsWith(".md") ? "text/markdown; charset=utf-8" : "text/plain; charset=utf-8");
        createReadStream(found).pipe(res);
        return;
      }
      if (path === "/comparison") {                    // as a folder, so relative links work
        res.statusCode = 301;
        res.setHeader("Location", "/manuals/comparison/");
        res.end();
        return;
      }
      if (path === "/comparison/" || path === "/comparison/index.html") {
        if (!existsSync(comparisonSource)) return next();
        res.setHeader("Content-Type", TYPES[".html"]);
        res.end(comparisonHtml());                       // read on each request: edits show on reload
        return;
      }
      if (path === "/cookbooks" || path.startsWith("/cookbooks/")) {
        dir = COOKBOOK_DIR;
        path = path.slice("/cookbooks".length) || "/";
      }
      const rel = normalize(path.endsWith("/") ? path + "index.html" : path).replace(/^([/\\]|\.\.)+/, "");
      const file = join(dir, rel);
      if (!file.startsWith(dir) || !existsSync(file) || !statSync(file).isFile()) return next();
      res.setHeader("Content-Type", TYPES[extname(file)] ?? "application/octet-stream");
      // the app is cross-origin isolated: pages it frames (a cookbook in Help) must opt in too
      res.setHeader("Cross-Origin-Embedder-Policy", "require-corp");
      res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
      createReadStream(file).pipe(res);
    });
  },
});

// Language models (src/llm.ts): keys in .env (the repository's or web/'s) are
// used by a proxy on the dev server, so they never reach the browser:
// /__guess/llm/env says which providers have one (true/false, never the key),
// /__guess/llm/<provider>/… forwards to the provider with the key added.
// Only requests from this machine are served.
const LLM_ENV: Record<string, { env: string; base: string; auth: (k: string) => Record<string, string> }> = {
  anthropic: { env: "ANTHROPIC_API_KEY", base: "https://api.anthropic.com", auth: (k) => ({ "x-api-key": k }) },
  openai: { env: "OPENAI_API_KEY", base: "https://api.openai.com/v1", auth: (k) => ({ authorization: `Bearer ${k}` }) },
};
function envKey(name: string): string | undefined {
  if (process.env[name]) return process.env[name];
  for (const f of [join(import.meta.dirname, ".env"), join(import.meta.dirname, "..", ".env")]) {
    if (!existsSync(f)) continue;
    for (const line of readFileSync(f, "utf8").split(/\r?\n/)) {
      const m = line.match(/^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
      if (m && m[1] === name) return m[2].replace(/^(["'])(.*)\1$/, "$2") || undefined;
    }
  }
  return undefined;
}
const llmProxy = (): Plugin => ({
  name: "guess-llm-proxy",
  configureServer(server) {
    server.middlewares.use("/__guess/llm", async (req, res, next) => {
      const ip = req.socket.remoteAddress ?? "";
      if (!["127.0.0.1", "::1", "::ffff:127.0.0.1"].includes(ip)) {
        res.statusCode = 403;
        return res.end("only from this machine");
      }
      const url = req.url ?? "/";
      if (url === "/env") {
        res.setHeader("Content-Type", "application/json");
        return res.end(JSON.stringify(Object.fromEntries(Object.entries(LLM_ENV).map(([id, p]) => [id, !!envKey(p.env)]))));
      }
      const m = url.match(/^\/([a-z]+)(\/.*)$/);
      const p = m && LLM_ENV[m[1]];
      const key = p && envKey(p.env);
      if (!p || !key) return next();
      const chunks: Buffer[] = [];
      for await (const c of req) chunks.push(c as Buffer);
      const headers: Record<string, string> = {};
      for (const [k, v] of Object.entries(req.headers))
        if (typeof v === "string" && !["host", "origin", "referer", "x-api-key", "authorization", "content-length", "connection", "cookie"].includes(k)) headers[k] = v;
      try {
        const up = await fetch(p.base + m[2], {
          method: req.method, headers: { ...headers, ...p.auth(key) },
          body: chunks.length ? Buffer.concat(chunks) : undefined,
        });
        res.statusCode = up.status;
        up.headers.forEach((v, k) => { if (!["content-encoding", "content-length", "transfer-encoding"].includes(k)) res.setHeader(k, v); });
        if (up.body) for await (const c of up.body as unknown as AsyncIterable<Uint8Array>) res.write(c);
        res.end();
      } catch (e) {
        res.statusCode = 502;
        res.end(`proxy error: ${(e as Error).message}`);
      }
    });
  },
});

// Cross-origin isolation enables SharedArrayBuffer, which Pyodide uses to
// interrupt long-running Python (the "stop" button / Ctrl-C).
const isolation = {
  "Cross-Origin-Opener-Policy": "same-origin",
  "Cross-Origin-Embedder-Policy": "require-corp",
};

// GUESS 2.<build date>: the date the page was built (or the dev server started)
const now = new Date();
const BUILD = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}`;

// The site's front page is the landing page (landing.html); the app lives at app/.
// The app's page gets <base href="../">, so every relative address in it (assets,
// apps/, examples/, manuals/) still resolves against the site root.
const LANDING = join(import.meta.dirname, "landing.html");
const layout = (): Plugin => {
  let outDir = "dist";
  return {
    name: "guess-layout",
    configResolved(c) { outDir = resolve(c.root, c.build.outDir); },
    transformIndexHtml: (html) => html.replace("<head>", '<head>\n    <base href="../" />'),
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const [path, query = ""] = (req.url ?? "/").split(/\?(.*)/s);
        if (path === "/app") { res.statusCode = 301; res.setHeader("Location", "/app/" + (query && "?" + query)); return res.end(); }
        if (path === "/app/" || path === "/app/index.html") { req.url = "/index.html" + (query && "?" + query); return next(); }
        if (path === "/" || path === "/index.html") {
          res.setHeader("Content-Type", TYPES[".html"]);
          return res.end(readFileSync(LANDING));
        }
        next();
      });
    },
    closeBundle() {
      const dist = outDir;
      if (!existsSync(join(dist, "index.html"))) return;
      mkdirSync(join(dist, "app"), { recursive: true });
      renameSync(join(dist, "index.html"), join(dist, "app", "index.html"));
      copyFileSync(LANDING, join(dist, "index.html"));
    },
  };
};

export default defineConfig({
  define: { __GUESS_BUILD__: JSON.stringify(BUILD) },
  // relative asset paths so the build works from any sub-path (e.g. GitHub Pages)
  base: "./",
  server: { headers: isolation, fs: { allow: [".."] } },
  preview: { headers: isolation },
  worker: { format: "es" },
  plugins: [layout(), manuals(), llmProxy()],
});
