"""Project files: a .zip of data files and scripts whose __init__.gy (Gython) is
the main script; that file is what marks a zip as a GUESS project.

    exportProject("work.zip")        the files the open graphs came from, and this
                                     session's commands as __init__.gy
    openProject("work.zip")          unpacks it into a folder named after it and runs
                                     __init__.gy there, after every other file is out

Opening a zip that holds an __init__.gy in the page (File -> Open, or dropping
it) opens it as a project; makeFromFile does too.
"""
import io
import os
import posixpath
import sys
import zipfile

from .ai import redact
from .compiler import as_script
from .model import GuessError, note

MAIN = "__init__.gy"


def _members(z):
    """(name in the zip, path inside the project) for the files, without macOS extras;
    a zip of a folder (proj/__init__.gy, proj/data.csv) drops the folder."""
    names = [n for n in z.namelist() if not n.endswith("/") and not n.startswith("__MACOSX/")
             and posixpath.basename(n) != ".DS_Store"]
    top = {n.split("/", 1)[0] for n in names}
    strip = len(top) == 1 and all("/" in n for n in names)
    return [(n, n.split("/", 1)[1] if strip else n) for n in names]


def is_project(path):
    """True for a zip with an __init__.gy at its top (or at the top of its one folder)."""
    try:
        with zipfile.ZipFile(path) as z:
            return any(rel == MAIN for _, rel in _members(z))
    except (zipfile.BadZipFile, OSError):
        return False


def _safe(rel):
    """A path inside the project, refusing ones that would land outside it."""
    parts = rel.replace("\\", "/").split("/")
    if rel.startswith(("/", "\\")) or ":" in parts[0] or ".." in parts:
        raise GuessError(f"the project holds a file with an unsafe path: {rel!r}")
    return os.path.join(*parts)


def install(session):
    from .webexport import _offer_bytes

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def openProject(filename):
        """Open a project: a zip of data files and Python or Gython scripts
        whose __init__.gy is the main script. Every file is unpacked into a
        folder named after the zip ("work/"), then __init__.gy runs with that
        folder as the working folder, so it reads its files by their names in
        the zip (makeFromGDF("data.gdf"), execfile("helpers.gy"), import
        helpers for .py modules). Other scripts run only if __init__.gy runs
        them. Opening such a zip in the page does this.

        Arguments:
            filename  the project's .zip file

        Example: openProject("work.zip")"""
        path = str(filename)
        if not os.path.exists(path):
            raise GuessError(f"no file named {path!r}")
        try:
            z = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise GuessError(f"{os.path.basename(path)} isn't a zip archive, or is damaged") from None
        with z:
            files = _members(z)
            if not any(rel == MAIN for _, rel in files):
                raise GuessError(f"{os.path.basename(path)} has no {MAIN}, so it isn't a project; "
                                 f"makeFromFile({os.path.basename(path)!r}) opens the graph files in it")
            folder = os.path.splitext(path)[0]
            outs = [(name, os.path.join(folder, _safe(rel))) for name, rel in files]   # check all first
            for name, out in outs:
                os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
                with open(out, "wb") as fh:
                    fh.write(z.read(name))
        print(f"opened project {os.path.basename(path)}: {len(files)} files in {folder}/, running {MAIN}")
        here = os.getcwd()
        os.chdir(folder)
        inside = os.getcwd()
        sys.path.insert(0, inside)                    # import helpers: .py modules in the project
        try:
            session.system["execfile"][0](MAIN)
        finally:
            # shortcut: back to the old folder after __init__.gy, so a function it defines and
            # calls later must use the project folder's path; keep the cwd if that bites
            os.chdir(here)
            if inside in sys.path:
                sys.path.remove(inside)

    @cmd
    def exportProject(filename="project.zip", files=None, script=None):
        """Save a project (openProject reopens it): a zip of data files and
        scripts with __init__.gy as the main script. Files given by a full
        path are stored by their name alone, and the script is changed to
        match. Offered as a download.

        Arguments:
            filename  the .zip file to write
            files     the files to include (data, other scripts), a list or
                      one name (default: the files the open graphs were
                      loaded from)
            script    the main script, as source text or the name of a file
                      (default: every command run this session, as
                      saveHistory writes them)

        Example: exportProject("study.zip", files=["edges.csv", "helpers.py"])"""
        if files is None:
            files = []
            stored = (getattr(session, "workspaces", None) or {}).get("stored", {})
            for src in [session.graph.source, *(d.get("source") for d in stored.values())]:
                p = (src or {}).get("path")
                if p and os.path.isfile(p) and p not in files:
                    files.append(p)
        elif isinstance(files, str):
            files = [files]
        if script is None:
            saves = ("exportProject(", "saveHistory(", "saveSession(", "exportApp(")   # not again on every open
            script = "# GUESS project: each '# %%' line starts a cell\n" + "".join(
                f"\n# %%\n{as_script(redact(src)).rstrip()}\n" for src in session.executed if not src.lstrip().startswith(saves))
        elif os.path.isfile(str(script)):
            with open(str(script), encoding="utf-8-sig") as fh:
                script = fh.read()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            seen = set()
            for f in map(str, files):
                if not os.path.isfile(f):
                    raise GuessError(f"no file named {f!r} to put in the project")
                rel = f.replace("\\", "/")
                if os.path.isabs(f) or ".." in rel.split("/"):
                    rel = os.path.basename(f)
                    script = script.replace(repr(f)[1:-1], rel)
                if rel == MAIN:
                    raise GuessError(f"{f} would replace the main script; give it as script= instead")
                if rel in seen:
                    raise GuessError(f"two files would both be stored as {rel}")
                seen.add(rel)
                z.write(f, rel)
            z.writestr(MAIN, script)
        _offer_bytes(session, str(filename), buf.getvalue())
        note(f"wrote {os.path.basename(str(filename))}: {MAIN} and {len(seen)} other file"
              + ("" if len(seen) == 1 else "s"))
