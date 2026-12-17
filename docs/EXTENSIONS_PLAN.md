# Extensions: a design

Status: proposal, nothing built yet.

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
| Store | `localStorage["guess.extensions"]`: a list of `{id, name, version, source, enabled, origin, installed}` | a folder: `<userData>/extensions/` (e.g. `~/Library/Application Support/GUESS/extensions` on macOS), one file each, plus `extensions.json` for enabled/disabled |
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

- Should a plain `.py` file need the docstring at all? Without one: name from
  the file name, version 0, no requirements.
- Should "as needed" mean loading an extension the first time one of its
  commands is used? The docstring could list its commands so `help()` and
  completion work before it loads, which helps if extensions get large. It
  isn't worth it while they load in milliseconds.
- Should the browser and the desktop share one list (e.g. the desktop app also
  reads extensions installed in the browser)? Proposed: no, they are separate.
