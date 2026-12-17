# Extensions: a design

Status: built, apart from the items under "Not built yet" below. The code is
in `py/guess/extensions.py`, the tests in `py/tests/test_extensions.py` and
`web/e2e/features.spec.ts` (extensions: install…), and the user docs in the
manual, §15.7.

## Built

- The required format: a docstring with `extension:` and `version:`, or the
  file is refused. The optional `guess:` and `requires:` lines are checked.
- `@command`, `@command(replaces=...)` and `export(...)`, with each extension
  in its own namespace and the clash rules described below.
- `installExtension` (shows what the file adds first), `extensions()`,
  `enableExtension`, `disableExtension`, `removeExtension` (asks first),
  `loadExtension` and `reloadExtensions`.
- *Edit → Extensions…* and *Edit → Install Extension…*.
- Storage:
  - browser: `localStorage["guess.extensions"]`
  - desktop: `~/.guess/extensions`, the same path on every OS (on Windows
    `C:\Users\<name>\.guess\extensions`), not the app-data folder this
    design first proposed
- Start-up: an extension that fails is reported and turned off, and the
  others still load. `?safe` skips them all.
- `execfile()` of an extension file, including a dropped one, shows it ready
  to install instead of running it.

## Not built yet

| Item | What it would do | Notes |
|---|---|---|
| `@command(menu="Analysis")` | add a menu item that runs the command | `gui.py` already has `Menu` and `MenuItem(run=...)` |
| Install from a URL | `installExtension("https://…")`, and *Install from URL…* | must show the code before anything runs, as file installs do |
| Saved sessions note their extensions | a `.guess` file lists the extensions it used, and opening it says which are missing | `persist.serialize` / `persist.load` |
| `exportApp()` bundles extensions | an exported app carries the extensions it uses and loads them for that app only | |
| Shift to skip on the desktop | holding Shift while the app opens skips extensions, as `?safe` does on the web | the desktop app has no address bar for `?safe` |
| `requires:` loads packages | load Pyodide packages, or micropip wheels, before the extension runs | today it only checks that they can be imported. Loading is asynchronous in the worker, so it has to happen before start-up, not inside a cell |
| *Show Folder* on the desktop | open `~/.guess/extensions` in Finder or Explorer | needs a small IPC call in `desktop/main.cjs` |
| Data files with an extension | a `.zip` holding the file plus data (in IndexedDB on the web), read through `extension_path()` | |
| A shared gallery | a list of extensions people can browse | |
| `@field` and `@layout` | computed node fields, and layouts added to the Layout menu | |
| Lazy loading | load an extension the first time one of its commands is used | not needed while extensions load in milliseconds |

Not yet tested inside the packaged desktop app: the folder store goes through
the app's file bridge (`hostfs`). It is tested against a local folder only.

## Decisions

- Extensions decide which names the console sees: `@command` and `export`.
- The browser and the desktop app keep separate lists.
- A file must declare itself as an extension. There is no fallback to the
  file name, so nothing is installed by accident.

An extension is a file of Gython or Python that adds commands to GUESS. You
install it once; it loads every time GUESS starts, in the browser and in the
desktop app, and its commands behave like built-in ones: `help()`, tab
completion, the command list, undo, and the AI assistant all see them.

## What GUESS already has, and reuses

| Need | Already there |
|---|---|
| Make a command | `session.register_command(name, fn)` (help, completion and the command list read the command table and docstrings, so they work with no extra code) |
| Run a file of code | `execfile()`, `Session.run_script` |
| Name clashes with the user's own names | `_take_over` / `_shadowed` (`del name` restores the built-in) |
| Menus, panels, buttons | `gui.py`: `Menu`, `MenuItem(run=...)`, `Panel`, `ui.dock`, `ui.menubar` |
| Computed node fields | `g.lazy_fields` |
| Extra Python packages | Pyodide `loadPackage` (`worker.ts`) |
| Files on the desktop | `hostfs.py`, `app.getPath("userData")` in `desktop/main.cjs` |
| Messages when the browser can't do something | `sandbox.py` |

## The extension file

One file, `name.gy` (Gython) or `name.py` (plain Python). It starts with a
docstring that holds its metadata, so the file is also its own manifest:

```python
"""Brokerage roles (Gould & Fernandez 1989) for directed graphs.

name: brokerage
version: 1.2.0
author: A. Person
guess: >=2.0
requires: scipy
"""

@command
def brokerage(group, field="brokerage"):
    """brokerage(dept) counts, for each node, the five Gould-Fernandez roles
    it plays between groups of `dept`, into node fields brokerage_coordinator, ..."""
    ...

@command(menu="Analysis")          # also adds Analysis → Brokerage roles…
def brokerageTable(group):
    """brokerageTable(dept) prints the roles as a table."""
    ...

export(BROKER_ROLES)               # a non-command name made visible in the console
```

- `@command` registers the function through `register_command`. The
  docstring becomes its help, as for built-in commands.
- `export(obj, name=None)` makes any other value visible in the console.
- Everything else (helpers, constants) stays private to the extension.
- `requires:` lists packages. They load (Pyodide `loadPackage`, or micropip
  for pure-Python wheels) before the file runs.
- `guess:` is the GUESS version range. An extension asking for a newer
  GUESS is skipped, with a message saying so.

Later: a `.zip` holding the file plus data files, such as a sample graph or a
lookup table, read through `extension_path("table.csv")`.

## Namespaces

Each extension runs in its own module dictionary, not in the console's.

- **Reading:** names the extension doesn't define (`g`, fields, built-in
  commands, colors) are looked up in the live console namespace. This is
  done by making the module's `__builtins__` a mapping that falls back to
  `session.ns`, then to Python's builtins. A name that changes later, such
  as `g` after loading another graph, is seen as it is at call time.
- **Writing:** only `@command` and `export` put names into the console.
  A helper called `size` doesn't replace the `size` channel.
- **Clashes:**
  - With a built-in command: install refuses, naming the clash, unless the
    command says `@command(replaces="name")`. Then it works like an
    explicit import: a note at load, and `del name` restores the built-in.
  - Between two extensions: the second one isn't enabled until one of them
    is turned off.
  - With the user's own variables: unchanged. The user's assignment wins,
    as for built-in commands today.
- **Where it came from:** `help(brokerage)` ends with "from the extension
  brokerage 1.2.0", and the command list groups extension commands under
  their extension's name.

## Where installed extensions live

| | Browser | Desktop |
|---|---|---|
| Store | `localStorage["guess.extensions"]`: a list of `{name, filename, source, enabled, origin, installed}` | a folder: `~/.guess/extensions`, one file each, plus `extensions.json` (name, filename, enabled, origin, installed) |
| Size | localStorage holds about 5 MB per site, plenty for source files. Data files (the later `.zip` form) would move to IndexedDB | no limit |
| Edit by hand | no: use the dialog | yes: edit the file, then *Extensions → Reload* |
| Open the folder | n/a | *Extensions → Show Folder* |

At start-up the page (or Electron's main process) reads the store and sends
the enabled extensions' source to the worker with the boot message. The
worker loads them after GUESS's own modules and before the first cell, one
at a time, each inside `try`:

- An extension that fails is reported in the console (name, line, error)
  and skipped; the rest still load.
- Its source stays installed, so a fix needs only a reload.

## Installing and managing

Commands (each also has a menu item):

- `installExtension("brokerage.gy")`: from an uploaded or desktop file.
- `installExtension("https://…/brokerage.gy")`: from a web address. Always
  shows the code first (see Safety).
- `extensions()`: a table of name, version, enabled and commands. Each row
  has links to turn it on or off, reload it or remove it.
- `enableExtension("brokerage")`, `disableExtension(...)`,
  `uninstallExtension(...)`, `reloadExtensions()`.

*Extensions* menu:
- *Install from File…*, *Install from URL…*, *Manage…* (the same table as a
  dialog), *Reload*, and *Show Folder* (desktop).
- Any menu items the extensions themselves add.

Commands are available as soon as an extension is installed or reloaded; no
page reload is needed. Reloading replaces the old commands with the new
ones. Output that the old version printed earlier stays in the console.

Developing an extension:
- `loadExtension("draft.gy")` runs a file as an extension for this session
  only, without installing it, so a file can be edited and re-run.
- On the desktop, *Reload* picks up edits to an installed extension's file.

## Saved sessions, apps and sharing

- **Saved sessions:** a `.guess` file records the extensions its code used
  (`[{name, version}]`). Opening it without one of them says which is
  missing ("this session used brokerage 1.2.0, which isn't installed").
  It still opens.
- **Apps:** `exportApp()` bundles the source of the extensions the app uses,
  so the app runs anywhere. The bundled copies are loaded for that app only
  and aren't installed.
- **Cookbooks and explainers:** unaffected. They use only built-in commands.

## Safety

An extension is code that runs with GUESS's own powers, so:

1. **Show before install.** Installing shows the name, origin and full source,
   with the commands it defines and any built-ins it replaces, and asks to
   confirm. A URL install never runs code before that.
2. **No automatic updates.** A newer version is installed the same way, after
   showing what changed.
3. **What it can reach.**
   - In the browser, Python runs in a Web Worker, which has no
     localStorage. An extension can't read the remembered AI key or the
     other extensions, and it reaches the page only through GUESS's
     messages.
   - It can make web requests (`fetch`), so it could send the graph
     somewhere. The install dialog says so.
   - On the desktop, it can read and write the files that the session can
     (`hostfs`).
4. **Safe mode.**
   - Starting with `?safe` in the address (web), or holding Shift while
     opening (desktop), skips all extensions.
   - An extension that fails while GUESS starts is turned off
     automatically for the next start, with a note saying so. A crash loop
     can't lock you out.
5. **Explainers and shared sessions.** Opening a shared session or an
   explainer never installs anything.

## Order of work

1. **Loader.** `py/guess/extensions.py`:
   - parse the docstring metadata
   - the module dictionary with the console fallback
   - `@command` / `export`, and the clash rules
   - `loadExtension()`
   - Tests: a command appears with help and completion; helpers stay
     private; a clash is refused; a failing extension doesn't stop the
     next one.
2. **Browser store.** localStorage, passed to the worker at boot;
   `installExtension` from a file; `extensions()`; the *Extensions* menu;
   the confirm dialog; `?safe`.
3. **Desktop store.** The folder, *Show Folder*, *Reload*, Shift to skip.
4. **Packages:** `requires:`.
5. **Menu items** from `@command(menu=...)`.
6. **Sessions and apps:** saved sessions note the extensions they used;
   `exportApp()` bundles them.
7. **Later:**
   - `.zip` extensions with data files, in IndexedDB
   - a shared list of extensions people can browse
   - `@field` (computed node fields) and `@layout` (into the Layout menu)

## Open questions

Answered: see Decisions above.
