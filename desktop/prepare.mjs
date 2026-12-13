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

const { version } = JSON.parse(readFileSync(join(web, "package.json"), "utf8"));
const out = join(here, "build");
execFileSync("node", ["scripts/bundle.mjs", "--offline", "--out", out], { cwd: web, stdio: "inherit" });

rmSync(app, { recursive: true, force: true });
cpSync(join(out, `guess-web-${version}-offline`), join(app, "site"), { recursive: true });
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
if (pkg.version !== version) {
  pkg.version = version;
  writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + "\n");
}
console.log(`desktop site ready: ${join(app, "site")} (GUESS ${version})`);
