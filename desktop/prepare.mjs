// Build the site the desktop app serves: web's offline bundle (Pyodide, numpy and
// networkx included), copied to desktop/app/site. `--if-missing` skips it when
// app/site is already there (npm start).
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "../web");
const app = join(here, "app");
if (process.argv.includes("--if-missing") && existsSync(join(app, "site", "index.html"))) process.exit(0);

const { version } = JSON.parse(readFileSync(join(web, "package.json"), "utf8"));
const out = join(here, "build");
execFileSync("node", ["scripts/bundle.mjs", "--offline", "--out", out], { cwd: web, stdio: "inherit" });

rmSync(app, { recursive: true, force: true });
cpSync(join(out, `guess-web-${version}-offline`), join(app, "site"), { recursive: true });
// where Pyodide packages that aren't bundled (scipy, pandas…) come from on first use
const cdn = readFileSync(join(web, "scripts", "bundle.mjs"), "utf8").match(/const PYODIDE = "([^"]+)"/)?.[1];
if (!cdn) throw new Error("no Pyodide CDN address in web/scripts/bundle.mjs");
writeFileSync(join(app, "config.json"), JSON.stringify({ version, pyodideCdn: cdn }, null, 2));

// the app's version follows web's
const pkgPath = join(here, "package.json");
const pkg = JSON.parse(readFileSync(pkgPath, "utf8"));
if (pkg.version !== version) {
  pkg.version = version;
  writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + "\n");
}
console.log(`desktop site ready: ${join(app, "site")} (GUESS ${version})`);
