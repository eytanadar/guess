# GUESS desktop app

GUESS for the web, packaged with Electron. The app serves the offline web build
(Pyodide, numpy, networkx and igraph included) at `guess://app/`, with the cross-origin
isolation headers its Python worker needs. Python runs in Pyodide on every OS, with the
same compiled kernel (`web/public/kernel/ergm_kernel.wasm`), so the app needs no C
compiler or system Python. Python packages that aren't bundled
(scipy, pandas, altair…) download from the Pyodide CDN the first time a cell
imports them, and are kept in the app's data folder, so they work offline after that.

```sh
npm install           # once (Electron downloads its binary on first run)
npm start             # build the site if needed, then open the app
npm run dist:mac      # rebuild the site and package dist/GUESS-<version>-<arch>.dmg
npm run dist:win      # …an NSIS .exe installer, GUESS-Setup-<version>.exe (x64 and arm64)
npm run dist:linux    # …an .AppImage
npm run prepare-site  # just rebuild app/site from ../web
```

The app's version is the bundle's: `web/package.json`'s major.minor and the build
date, 2.0.20261213 (on Windows, whose version numbers stop at 65535, 2.0.2026.1213). Docs aren't bundled: the front page, manual and cookbooks open in the browser at
https://www.cond.org/guess/ (`main.cjs` sends `/`, `manuals/` and `landing/` links
there), so deploy the site for those links to be current. The app is at `guess://app/app/`.

**Signing.** The Mac build is signed with the "Developer ID Application" certificate
in your keychain (found automatically), with the hardened runtime and the entitlements
in `resources/entitlements.mac.plist` (JIT, for V8 and Pyodide's WebAssembly), and is
notarized by Apple. Notarization needs `APPLE_ID`, `APPLE_APP_SPECIFIC_PASSWORD`
(an app-specific password from appleid.apple.com) and `APPLE_TEAM_ID` in the
environment; they're kept in the repo's `.env` (not committed). Build with:

    set -a; eval "$(grep -E '^(APPLE_ID|APPLE_APP_SPECIFIC_PASSWORD|APPLE_TEAM_ID)=' ../.env)"; set +a
    npx electron-builder --mac

The first build asks for your login keychain password so codesign can use the key:
choose Always Allow. Without the certificate the build isn't signed, and without the
variables notarization is skipped (macOS then warns that the app "can't be opened").
Check a build with `spctl -a -vv dist/mac-arm64/GUESS.app` ("source=Notarized
Developer ID").

**Windows.** `npm run dist:win` builds one NSIS installer for x64 and arm64. It can be
built on macOS, but electron-builder (26.x, pinned in package.json) may need Wine for
some Windows steps there, such as setting the .exe's icon and version information;
building on Windows avoids that. The installer is unsigned, so SmartScreen warns
("Windows protected your PC": More info, then Run anyway); see
https://electron.build/code-signing.

**Checking an install.** On a new machine or OS, choose Help > Run self-check (or type
`selfCheck()`). It reads the sample graphs, saves and reopens files with unusual names (in
the app's files and in a folder in your home folder), fits small ERGM, SAOM and latent space
models in the compiled kernel, and checks that seeded generators, a layout and Louvain give
the same results as the Mac the release was built on. It saves `guess-selfcheck-<date>.log`
(platform, versions, each check's result and time, tracebacks, and a checklist to do by hand)
and `guess-selfcheck-images.zip` (SVG, PNG and PDF exports): send both with a bug report.

**Where things live.** Saved sessions, settings and the package cache are in the
app's data folder (macOS: `~/Library/Application Support/GUESS`; Windows:
`%APPDATA%\GUESS`).

**Updates.** Installers go on the GitHub release tagged `desktop`
(https://github.com/eytanadar/guess/releases/tag/desktop); replace its files for each
new version. On startup the app reads that release's file names, and if one carries a
newer version than its own (`version` in package.json), it offers to open the release
page. Offline, it says nothing. `npm test` checks the version comparison.
