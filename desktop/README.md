# GUESS desktop app

GUESS for the web, packaged with Electron. The app serves the offline web build
(Pyodide, numpy and networkx included) at `guess://app/`, with the cross-origin
isolation headers its Python worker needs. Python packages that aren't bundled
(scipy, pandas, altair…) download from the Pyodide CDN the first time a cell
imports them, and are kept in the app's data folder, so they work offline after that.

```sh
npm install           # once (Electron downloads its binary on first run)
npm start             # build the site if needed, then open the app
npm run dist:mac      # rebuild the site and package dist/GUESS-<version>-<arch>.dmg
npm run dist:win      # …an .exe installer
npm run dist:linux    # …an .AppImage
npm run prepare-site  # just rebuild app/site from ../web
```

The app's version is the bundle's: `web/package.json`'s major.minor and the build
date, 2.0.20261213 (on Windows, whose version numbers stop at 65535, 2.0.2026.1213). Docs aren't bundled: the front page, manual and cookbooks open in the browser at
https://www.cond.org/guess/ (`main.cjs` sends `/`, `manuals/` and `landing/` links
there), so deploy the site for those links to be current. The app is at `guess://app/app/`.

**Signing.** The Mac build is ad-hoc signed (`"identity": "-"` in package.json), so
it runs on Apple silicon but isn't from an identified developer: macOS says the app
"can't be opened" (right-click → Open, once). Windows builds are unsigned, so
SmartScreen warns. An "Apple Development" certificate can't sign for distribution;
to sign and notarize, get a "Developer ID Application" certificate, set
`mac.identity` to it, turn `hardenedRuntime` back on, and see
https://electron.build/code-signing.

**Where things live.** Saved sessions, settings and the package cache are in the
app's data folder (macOS: `~/Library/Application Support/GUESS`).

**Updates.** Installers go on the GitHub release tagged `desktop`
(https://github.com/eytanadar/guess/releases/tag/desktop); replace its files for each
new version. On startup the app reads that release's file names, and if one carries a
newer version than its own (`version` in package.json), it offers to open the release
page. Offline, it says nothing. `npm test` checks the version comparison.
