// Build the site the desktop app serves: web's offline bundle (Pyodide, numpy and
// networkx included), copied to desktop/app/site. `--if-missing` skips it when
// app/site is already there (npm start).
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "../web");
const app = join(here, "app");
if (process.argv.includes("--if-missing") && existsSync(join(app, "site", "app", "index.html"))) process.exit(0);

const out = join(here, "build");
rmSync(out, { recursive: true, force: true });
execFileSync("node", ["scripts/bundle.mjs", "--offline", "--out", out], { cwd: web, stdio: "inherit" });
// the bundle names itself guess-web-<version>-offline (the version carries the build date)
const built = readdirSync(out).find((f) => /^guess-web-.+-offline$/.test(f));
if (!built) throw new Error(`no offline bundle in ${out}`);
const version = built.slice("guess-web-".length, -"-offline".length);

rmSync(app, { recursive: true, force: true });
cpSync(join(out, built), join(app, "site"), { recursive: true });
// docs (manuals, cookbooks, the front page) aren't bundled: main.cjs opens them on the web site
for (const d of ["manuals", "landing", "index.html"]) rmSync(join(app, "site", d), { recursive: true, force: true });

// where Pyodide packages that aren't bundled (scipy, pandas…) come from on first use
const cdn = readFileSync(join(web, "scripts", "bundle.mjs"), "utf8").match(/const PYODIDE = "([^"]+)"/)?.[1];
if (!cdn) throw new Error("no Pyodide CDN address in web/scripts/bundle.mjs");
writeFileSync(join(app, "config.json"), JSON.stringify({ version, pyodideCdn: cdn }, null, 2));

// the app's version follows web's
const pkgPath = join(here, "package.json");
const pkg = JSON.parse(readFileSync(pkgPath, "utf8"));
// Windows keeps four version numbers of at most 65535 each: 2.0.20261213 is 2.0.2026.1213 there
const [maj, min, date] = version.split(".");
const buildVersion = /^\d{8}$/.test(date ?? "") ? `${maj}.${min}.${date.slice(0, 4)}.${Number(date.slice(4))}` : version;
if (pkg.version !== version || pkg.build.buildVersion !== buildVersion || pkg.shortVersionWindows !== buildVersion) {
  pkg.version = version;
  pkg.build.buildVersion = buildVersion;          // the exe's FileVersion
  pkg.shortVersionWindows = buildVersion;         // its ProductVersion (electron-builder reads it from here)
  writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + "\n");
}
console.log(`desktop site ready: ${join(app, "site")} (GUESS ${version})`);
