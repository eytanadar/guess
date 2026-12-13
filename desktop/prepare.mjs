// Build the site the desktop app serves: web's offline bundle (Pyodide, numpy and
// networkx included), copied to desktop/app/site. `--if-missing` skips it when
// app/site is already there (npm start).
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, posix, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "../web");
const app = join(here, "app");
if (process.argv.includes("--if-missing") && existsSync(join(app, "site", "index.html"))) process.exit(0);

const out = join(here, "build");
rmSync(out, { recursive: true, force: true });
execFileSync("node", ["scripts/bundle.mjs", "--offline", "--out", out], { cwd: web, stdio: "inherit" });
// the bundle names itself guess-web-<version>-offline (the version carries the build date)
const built = readdirSync(out).find((f) => /^guess-web-.+-offline$/.test(f));
if (!built) throw new Error(`no offline bundle in ${out}`);
const version = built.slice("guess-web-".length, -"-offline".length);

rmSync(app, { recursive: true, force: true });
cpSync(join(out, built), join(app, "site"), { recursive: true });
// the PDF and EPUB manuals and cookbooks stay on GitHub (they are committed there):
// drop the local copies and point their links at github.com
const REPO = "https://github.com/eytanadar/guess/blob/main/";
const manuals = join(app, "site", "manuals");
const onGitHub = (rel) => REPO + (rel.startsWith("cookbooks/") ? "cookbooks/build/" + rel.slice(10) : "docs/manual/build/" + rel);
let dropped = 0, relinked = 0;
for (const f of readdirSync(manuals, { recursive: true })) {
  const file = join(manuals, f);
  if (/\.(pdf|epub)$/i.test(f)) {
    rmSync(file);
    dropped++;
  } else if (/\.html$/i.test(f)) {
    const dir = posix.dirname(f.split(sep).join("/"));
    const html = readFileSync(file, "utf8").replace(/href="([^":#?]+\.(?:pdf|epub))"/gi, (_, href) => {
      relinked++;
      return `href="${onGitHub(posix.normalize(posix.join(dir, href)))}"`;
    });
    writeFileSync(file, html);
  }
}
console.log(`manuals: ${dropped} PDF/EPUB files left on GitHub, ${relinked} links pointed there`);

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
