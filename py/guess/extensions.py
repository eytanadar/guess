"""Extensions: files of Gython (.gy) or Python (.py) that add commands to GUESS.
Installed ones load at start-up: in the browser from localStorage (the page keeps
the list; see web/src/main.ts), in the desktop app from ~/.guess/extensions.

A file is an extension only if it says so, in a docstring at the top:

    \"\"\"Brokerage roles for directed graphs.

    extension: brokerage
    version: 1.0
    guess: >=2.0            (optional)
    requires: scipy         (optional: Python packages that must be importable)
    \"\"\"

    @command
    def brokerage(group):
        \"\"\"brokerage(dept) ...\"\"\"

    export(ROLES)            # a value (not a command) made visible in the console

Each extension runs in its own namespace. It reads the console's names (g,
fields, commands) live, but only @command functions and export()ed values
become visible in the console. Taking over a GUESS command needs
@command(replaces="name"); del name then brings GUESS's back.
See docs/EXTENSIONS_PLAN.md."""
import ast
import builtins
import datetime
import importlib.util
import json
import os
import re

from .model import GuessError

FOLDER = "~/.guess/extensions"          # the desktop app's store
_DOC = re.compile(r'\A\s*(?:#[^\n]*\n\s*)*[rRuU]?("""|\'\'\')(.*?)\1', re.S)
_KEY = re.compile(r"^\s*(extension|version|guess|requires|author)\s*:\s*(.*?)\s*$")
_NAME = re.compile(r"^[A-Za-z][\w-]*$")
GUESS_VERSION = (2, 0)


class ExtensionError(GuessError):
    pass


def parse(source, filename="<extension>"):
    """The metadata in an extension's docstring: {extension, version, description,
    guess, requires, author}. Raises ExtensionError if the file isn't one."""
    m = _DOC.match(source)
    meta, desc = {}, []
    for line in (m.group(2) if m else "").splitlines():
        k = _KEY.match(line)
        if k:
            meta[k.group(1)] = k.group(2)
        elif line.strip() and not meta:
            desc.append(line.strip())
    base = os.path.basename(filename)
    if "extension" not in meta or "version" not in meta:
        raise ExtensionError(
            f"{base} isn't a GUESS extension: an extension starts with a docstring holding "
            "the lines extension: <name> and version: <number> (see help(installExtension))")
    if not _NAME.match(meta["extension"]):
        raise ExtensionError(f"{base}: an extension's name is letters, digits, - and _, "
                             f"starting with a letter (not {meta['extension']!r})")
    meta["description"] = " ".join(desc)
    return meta


def _check_guess(meta):
    want = meta.get("guess", "").replace(" ", "")
    if not want:
        return
    if not want.startswith(">="):
        raise ExtensionError(f"{meta['extension']}: guess: understands >=<version> only (not {want!r})")
    need = tuple(int(p) for p in re.findall(r"\d+", want[2:])[:2])
    if need > GUESS_VERSION:
        raise ExtensionError(f"{meta['extension']} needs GUESS {want[2:]} or later; this is "
                             f"{'.'.join(map(str, GUESS_VERSION))}")


def _check_requires(meta):
    for pkg in re.split(r"[,\s]+", meta.get("requires", "").strip()):
        if pkg and importlib.util.find_spec(pkg) is None:
            raise ExtensionError(f"{meta['extension']} needs the Python package {pkg}, which isn't available here")


class _Console(dict):
    """An extension's __builtins__: names it doesn't define come from the
    console's namespace as it is when they're used, then from Python's builtins."""
    def __init__(self, ns):
        super().__init__()
        self.ns = ns

    def __missing__(self, key):
        if key in self.ns and key != "__builtins__":
            return self.ns[key]
        try:
            return getattr(builtins, key)
        except AttributeError:
            raise KeyError(key) from None


class Extension:
    """One extension: name, version, description, filename, origin, enabled,
    commands (the names it adds), error (why it didn't load, or None)."""

    def __init__(self, rec):
        self.rec = rec
        self.meta = parse(rec["source"], rec["filename"])
        self.name = self.meta["extension"]
        self.version = self.meta["version"]
        self.description = self.meta["description"]
        self.loaded = False
        self.error = None
        self.bound = {}           # name -> the object put in the console
        self.replaced = {}        # name -> GUESS's own (obj, kind), restored on unload

    filename = property(lambda self: self.rec["filename"])
    origin = property(lambda self: self.rec.get("origin", ""))
    enabled = property(lambda self: self.rec.get("enabled", True))
    commands = property(lambda self: sorted(self.bound))

    def __repr__(self):
        state = "on" if self.loaded else ("failed" if self.error else "off")
        return f"<extension {self.name} {self.version} ({state})>"


def _declared(source, filename):
    """The commands a file declares with @command, and which built-ins they
    replace, read without running it: ([names], {name: replaced})."""
    from . import compiler
    try:
        tree = compiler.transform(source, is_protected=None, interactive=False, filename=filename) \
            if filename.endswith(".gy") else ast.parse(source, filename)
    except SyntaxError:
        return [], {}
    names, replaces = [], {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for d in node.decorator_list:
            call = d if isinstance(d, ast.Call) else None
            f = call.func if call else d
            if isinstance(f, ast.Name) and f.id == "command":
                names.append(node.name)
                for kw in (call.keywords if call else []):
                    if kw.arg == "replaces" and isinstance(kw.value, ast.Constant):
                        replaces[node.name] = kw.value.value
    return names, replaces


class Manager:
    def __init__(self, session):
        self.session = session
        self.exts = {}            # name -> Extension, in load order
        self.folder = None        # the desktop store, or None (browser: the page keeps it)
        self.safe = False

    # ---- the store -------------------------------------------------------------
    def records(self):
        return [e.rec for e in self.exts.values() if not e.rec.get("session_only")]

    def save(self):
        recs = self.records()
        if self.folder is None:
            self.session.emit({"type": "extensions", "list": recs})
            return
        os.makedirs(self.folder, exist_ok=True)
        index = []
        for r in recs:
            with open(os.path.join(self.folder, r["filename"]), "w", encoding="utf-8") as fh:
                fh.write(r["source"])
            index.append({k: v for k, v in r.items() if k != "source"})
        with open(os.path.join(self.folder, "extensions.json"), "w", encoding="utf-8") as fh:
            json.dump(index, fh, indent=1)
        from . import hostfs
        if hostfs._base is not None:
            hostfs.flush()

    def read_folder(self):
        path = os.path.join(self.folder, "extensions.json")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8-sig") as fh:
            index = json.load(fh)
        out = []
        for r in index:
            try:
                with open(os.path.join(self.folder, r["filename"]), encoding="utf-8-sig") as fh:
                    out.append({**r, "source": fh.read()})
            except OSError:
                self.say(f"extension {r.get('filename')}: its file is missing from {self.folder}")
        return out

    # ---- loading -----------------------------------------------------------------
    def say(self, *parts):
        self.session.emit({"type": "text", "text": "".join(map(str, parts)) + "\n"})

    def add(self, rec):
        """Load (if enabled) and list one extension record. Raises on a clash or error."""
        ext = Extension(rec)
        old = self.exts.get(ext.name)
        if old is not None:
            self.unload(old)
        self.exts[ext.name] = ext
        if ext.enabled and not self.safe:
            try:
                self.load(ext)
            except ExtensionError as e:
                ext.error = str(e)
                raise
        return ext

    def load(self, ext):
        s = self.session
        _check_guess(ext.meta)
        _check_requires(ext.meta)
        commands, exports = {}, {}

        def command(fn=None, *, replaces=None):
            def mark(f):
                if replaces is not None and replaces != f.__name__:
                    raise ExtensionError(f"@command(replaces={replaces!r}) on {f.__name__}: "
                                         "a command replaces the GUESS command of its own name")
                commands[f.__name__] = (f, bool(replaces))
                return f
            return mark(fn) if fn is not None else mark

        def export(obj, name=None):
            name = name or getattr(obj, "__name__", None)
            if not name:
                raise ExtensionError("export(value, \"name\"): this value needs a name")
            exports[name] = obj
            return obj

        mod = {"__builtins__": _Console(s.ns), "__name__": f"guess_ext_{ext.name}",
               "__file__": ext.filename, "command": command, "export": export}
        from . import compiler
        src = ext.rec["source"]
        try:
            if ext.filename.endswith(".py"):
                code = compile(src, ext.filename, "exec")
            else:
                names = set()
                code = compiler.compile_gython(src, is_protected=None, interactive=False,
                                               filename=ext.filename, names=names)
                s._prepare_fields(names)
            exec(code, mod)
        except ExtensionError:
            raise
        except Exception as e:  # noqa: BLE001 - reported with the extension's name
            raise ExtensionError(f"{ext.name} failed to load: {type(e).__name__}: {e}") from e
        # check every name before binding any, so a clash leaves nothing half-installed
        items = [(n, f, rep) for n, (f, rep) in commands.items()] + [(n, v, False) for n, v in exports.items()]
        for name, _, rep in items:
            owner = self.owner(name)
            if owner is not None and owner is not ext:
                raise ExtensionError(f"{ext.name}: {name} is already a command of the extension {owner.name}")
            cur = s.system.get(name)
            if cur is not None and not rep:
                raise ExtensionError(f"{ext.name}: {name} is already GUESS's {cur[1]} {name}; to take it "
                                     f"over, write @command(replaces=\"{name}\")")
        for name, obj, rep in items:
            cur = s.system.get(name)
            if cur is not None:              # replaces=: like an import of that name
                ext.replaced[name] = s.system.pop(name)
                s._shadowed[name] = ext.replaced[name]
                s.ns[name] = obj
                self.say(f"note: {name} is now the extension {ext.name}'s, not GUESS's; "
                         f"del {name} brings GUESS's back")
            elif name in s.ns and not name.startswith("_"):
                s._shadowed[name] = (obj, "command")   # the user's own variable keeps the name
                self.say(f"note: {name} is your variable, so the extension {ext.name}'s {name} "
                         f"is hidden (del {name} brings it back)")
            elif callable(obj) and name in commands:
                s.register_command(name, obj)
                obj = s.system[name][0]
            else:
                s._bind(name, obj, "command")
            ext.bound[name] = obj
        ext.loaded, ext.error = True, None

    def unload(self, ext):
        s = self.session
        for name, obj in ext.bound.items():
            if s.system.get(name, (None,))[0] is obj:
                s._unbind(name, obj)
            elif s.ns.get(name) is obj:
                s.ns.pop(name)
            if s._shadowed.get(name, (None,))[0] is obj:
                s._shadowed.pop(name)
            if name in ext.replaced:
                s._shadowed.pop(name, None)
                orig, kind = ext.replaced[name]
                s._bind(name, orig, kind)
        ext.bound, ext.replaced, ext.loaded = {}, {}, False

    def owner(self, name):
        for e in self.exts.values():
            if name in e.bound:
                return e
        return None

    def get(self, name):
        if name not in self.exts:
            have = ", ".join(self.exts) or "none installed"
            raise ExtensionError(f"no extension called {name!r} ({have})")
        return self.exts[name]

    def boot(self, records):
        """Load the installed extensions at start-up; one that fails is turned off
        (so it can't break every start) and the rest still load."""
        failed = []
        for rec in records:
            try:
                self.add(rec)
            except ExtensionError as e:
                name = rec.get("name") or rec.get("filename")
                if name in self.exts:
                    self.exts[name].error = str(e)
                    self.exts[name].rec["enabled"] = False
                failed.append(name)
                self.say(f"{e}\nThe extension {name} is turned off: fix it, then enableExtension({name!r}).")
        if self.safe and records:
            self.say(f"safe mode: {len(records)} extension{'s' if len(records) != 1 else ''} not loaded")
        if failed:
            self.save()


class ExtensionList(list):
    """extensions(): a list of Extension, shown as a table with links to turn
    each on or off and to remove it."""

    def __guess_segment__(self):
        from .outformats import _table, run_link
        if not self:
            return "no extensions installed: installExtension(\"file.gy\"), or Edit → Extensions → Install an extension…"
        rows = []
        for e in self:
            state = "on" if e.loaded else ("failed" if e.error else "off")
            toggle = (run_link("turn off", f"disableExtension({e.name!r})") if e.enabled
                      else run_link("turn on", f"enableExtension({e.name!r})"))
            rows.append([e.name, e.version, state, ", ".join(e.commands) or "–", e.description,
                         toggle, run_link("remove", f"removeExtension({e.name!r})")])
        return _table(["extension", "version", "state", "commands", "about", "", ""], rows)


def install(session):
    m = session.extensions = Manager(session)

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def _read(filename):
        with open(filename, encoding="utf-8-sig") as fh:
            return fh.read()

    @cmd
    def installExtension(filename, confirm=False):
        """Shows what an extension would add (its commands, any GUESS commands
        it takes over, its code) and a link that installs it. Installed
        extensions load every time GUESS starts (in the browser they're kept by
        this browser; in the desktop app in ~/.guess/extensions).

        A file is an extension only if it starts with a docstring holding the
        lines `extension: <name>` and `version: <number>` (also, optionally,
        `guess: >=2.0` and `requires: <packages>`). In it, @command makes a
        function a command, @command(replaces="name") takes over GUESS's command
        of that name, and export(value) makes a value visible in the console;
        everything else stays inside the extension. Installing a newer version
        replaces the old one. See extensions(), disableExtension(), removeExtension().

        Arguments:
            filename  the extension's file (.gy or .py)
            confirm   true installs it at once, without showing it first

        Example: installExtension("brokerage.gy")"""
        src = _read(filename)
        meta = parse(src, filename)
        name = meta["extension"]
        old = m.exts.get(name)
        if not confirm:
            from .outformats import run_link
            cmds, reps = _declared(src, filename)
            _check_guess(meta)
            session.say(f"{name} {meta['version']}" + (f": {meta['description']}" if meta["description"] else ""))
            if old is not None:
                session.say(f"  replaces the installed {name} {old.version}")
            session.say("  adds the commands " + (", ".join(cmds) if cmds else "(none found)"))
            if reps:
                session.say("  takes over GUESS's " + ", ".join(sorted(reps)))
            lines = src.splitlines()
            print("  ── its code " + "─" * 40)
            for ln in lines[:200]:
                print("  │ " + ln)
            if len(lines) > 200:
                print(f"  │ … {len(lines) - 200} more lines")
            session.say("An extension runs with GUESS's access (your graph, the web, and files the "
                        "session can reach). ", run_link("Install it", f"installExtension({filename!r}, confirm=true)"))
            return None
        rec = {"name": name, "filename": f"{name}{'.py' if filename.endswith('.py') else '.gy'}",
               "source": src, "enabled": True, "origin": os.path.basename(filename),
               "installed": datetime.date.today().isoformat()}
        try:
            ext = m.add(rec)
        except ExtensionError:
            if old is not None:          # the new version failed: put the old one back
                m.exts[name] = old
                m.load(old)
            else:
                m.exts.pop(name, None)
            raise
        m.save()
        where = "this browser" if m.folder is None else m.folder
        session.say(f"installed {name} {ext.version} (kept by {where}): " + (", ".join(ext.commands) or "no commands"))

    @cmd
    def loadExtension(filename):
        """Loads an extension for this session only, without installing it: for
        trying one out while writing it (run it again after each edit).

        Arguments:
            filename  the extension's file (.gy or .py)

        Example: loadExtension("draft.gy")"""
        rec = {"filename": os.path.basename(filename), "source": _read(filename),
               "enabled": True, "session_only": True}
        ext = m.add(rec)
        session.say(f"loaded {ext.name} {ext.version} for this session: " + (", ".join(ext.commands) or "no commands"))

    @cmd
    def extensions():
        """extensions() lists the installed extensions: name, version, whether
        it's on, its commands, with links to turn each off or on and to remove
        it. It returns a list of extensions with .name, .version, .enabled,
        .loaded, .commands, .description and .error (why it didn't load)."""
        return ExtensionList(m.exts.values())

    @cmd
    def disableExtension(name):
        """Turns an extension off: its commands go away now and it doesn't load
        at start-up, but it stays installed (enableExtension brings it back).

        Arguments:
            name  the extension's name, as extensions() lists it

        Example: disableExtension("brokerage")"""
        ext = m.get(name)
        gone = ext.commands
        m.unload(ext)
        ext.rec["enabled"] = False
        m.save()
        session.say(f"{name} is off" + (f" ({', '.join(gone)} removed)" if gone else ""))

    @cmd
    def enableExtension(name):
        """Turns an extension back on and loads it.

        Arguments:
            name  the extension's name, as extensions() lists it

        Example: enableExtension("brokerage")"""
        ext = m.get(name)
        ext.rec["enabled"] = True
        if not ext.loaded:
            try:
                m.load(ext)
            except ExtensionError as e:
                ext.error = str(e)
                ext.rec["enabled"] = False
                raise
        m.save()
        session.say(f"{name} is on: " + (", ".join(ext.commands) or "no commands"))

    @cmd
    def removeExtension(name, confirm=False):
        """Offers to uninstall an extension (a link that does it). Its commands
        go away and its code is deleted from this browser or folder.

        Arguments:
            name     the extension's name, as extensions() lists it
            confirm  true uninstalls it at once, without asking

        Example: removeExtension("brokerage")"""
        ext = m.get(name)
        if not confirm:
            from .outformats import run_link
            session.say(f"Remove {name} {ext.version}" + (f" and its commands {', '.join(ext.commands)}" if ext.commands else "")
                        + "? ", run_link("Remove it", f"removeExtension({name!r}, confirm=true)"))
            return
        m.unload(ext)
        del m.exts[name]
        if m.folder is not None:
            try:
                os.remove(os.path.join(m.folder, ext.filename))
            except OSError:
                pass
        m.save()
        session.say(f"removed {name}")

    @cmd
    def reloadExtensions():
        """reloadExtensions() loads every installed extension again: in the desktop
        app it reads ~/.guess/extensions anew, so edits to the files there take effect."""
        recs = m.read_folder() if m.folder is not None else m.records()
        for e in list(m.exts.values()):
            m.unload(e)
        m.exts.clear()
        m.boot(recs)
        on = [e.name for e in m.exts.values() if e.loaded]
        session.say(f"reloaded {len(m.exts)} extension{'s' if len(m.exts) != 1 else ''}"
                    + (f" (on: {', '.join(on)})" if on else ""))


def boot(session, records=None, folder=None, safe=False):
    """Start-up (web/src/worker.ts): the page's list (browser) or the folder (desktop)."""
    m = session.extensions
    m.safe = safe
    if folder is not None:
        m.folder = os.path.expanduser(folder)
        records = m.read_folder()
    m.boot(records or [])
