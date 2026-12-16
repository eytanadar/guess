"""The desktop app's bridge to the computer's own files.

Python here runs in WebAssembly with a file system in memory. In the desktop app
(desktop/main.cjs), paths on the computer (the home folder, /Users, /Volumes,
/home, C:\\ ...) go through the app instead: a file is copied in when it's opened
and copied back after the cell that wrote it (flush(), called by the worker).
Patched: open (and io.open, so pathlib, pandas and numpy use it too), os.stat,
os.lstat, os.listdir, os.scandir, os.mkdir, os.remove/unlink, os.rmdir,
os.rename/replace, os.chdir and os.path.expanduser."""
import builtins
import errno
import io
import json
import os
import re
import stat as _st
from urllib.parse import quote

from .sandbox import plain

MIRROR = "/host"          # where the copies live in memory
_ROOTS = {"Users", "Volumes", "home", "mnt", "media", "private", "opt", "srv", "Applications", "Library", "Network"}
_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
_base = None
_home = None
_orig = {}
_dirty = {}               # host path -> its copy, written since the last flush


def _call(op, p=None, method="GET", body=None, to=None):
    """One request to the app (synchronous: allowed in a worker); the reply's bytes."""
    import js
    from pyodide.ffi import to_js
    url = f"{_base}?op={op}" + (f"&p={quote(p, safe='')}" if p is not None else "") + \
        (f"&to={quote(to, safe='')}" if to is not None else "")
    x = js.XMLHttpRequest.new()
    x.open(method, url, False)
    x.responseType = "arraybuffer"
    x.send(to_js(body) if body is not None else None)
    data = js.Uint8Array.new(x.response).to_bytes() if x.response else b""
    if x.status >= 400:
        try:
            err = json.loads(data)
        except ValueError:
            err = {"code": "EIO", "message": data.decode(errors="replace")}
        code = getattr(errno, err.get("code", ""), errno.EIO)
        raise OSError(code, os.strerror(code), p)      # FileNotFoundError, PermissionError ... by code
    return data


def is_host(p):
    """A path on the computer, not in Python's own files."""
    if isinstance(p, os.PathLike):
        p = os.fspath(p)
    if not isinstance(p, str):
        return False                                   # bytes, file descriptors
    if p == "~" or p.startswith(("~/", "~\\")) or _DRIVE.match(p):
        return True
    if not p.startswith("/"):
        return False
    norm = os.path.normpath(p)
    if norm == "/home/pyodide" or norm.startswith("/home/pyodide/"):
        return False
    return norm.split("/")[1] in _ROOTS


def _host(p):
    p = os.fspath(p)
    return _home + p[1:] if p.startswith("~") else p


def _mirror(h):
    return MIRROR + "/" + h.replace("\\", "/").lstrip("/")


def _stat_result(info):
    mode = (_st.S_IFDIR | 0o755) if info["dir"] else (_st.S_IFREG | 0o644)
    t = info["mtime"]
    return os.stat_result((mode, 0, 0, 1, 0, 0, info["size"], t, t, t))


def _pull(h, m):
    """The computer's copy of h into m (kept if this session wrote it and hasn't saved it yet)."""
    if h in _dirty:
        return
    data = _call("read", h)
    _orig["makedirs"](os.path.dirname(m), exist_ok=True)
    with _orig["open"](m, "wb") as fh:
        fh.write(data)


def _open(file, mode="r", *args, **kwargs):
    if not is_host(file):
        return _orig["open"](file, mode, *args, **kwargs)
    h = _host(file)
    m = _mirror(h)
    if "w" not in mode:                                # r, a, x, + need what's there now
        try:
            _pull(h, m)
        except FileNotFoundError:
            if "r" in mode:
                raise
            if os.path.exists(m) and h not in _dirty:
                _orig["remove"](m)
    if "w" in mode or "a" in mode or "x" in mode:      # the folder must be there on the computer
        parent = os.path.dirname(h.replace("\\", "/")) or "/"
        try:
            folder = _info(parent)["dir"]
        except FileNotFoundError:
            folder = False
        if not folder:
            raise plain(f"There's no folder {parent} on your computer to save {os.path.basename(h)} in", errno.ENOENT)
    _orig["makedirs"](os.path.dirname(m), exist_ok=True)
    fh = _orig["open"](m, mode, *args, **kwargs)
    if any(c in mode for c in "wax+"):
        _dirty[h] = m
    return fh


def _info(h):
    return json.loads(_call("stat", h))


def _stat(path, *args, **kwargs):
    if not is_host(path):
        return _orig["stat"](path, *args, **kwargs)
    h = _host(path)
    if h in _dirty:
        return _orig["stat"](_dirty[h])
    return _stat_result(_info(h))


def _lstat(path, *args, **kwargs):
    return _stat(path) if is_host(path) else _orig["lstat"](path, *args, **kwargs)


def _entries(h):
    items = {e["name"]: e for e in json.loads(_call("list", h))}
    # files this session wrote there and hasn't saved yet
    for d, m in _dirty.items():
        if os.path.dirname(d.replace("\\", "/")) == h.replace("\\", "/").rstrip("/"):
            s = _orig["stat"](m)
            items[os.path.basename(d)] = {"name": os.path.basename(d), "dir": False, "size": s.st_size, "mtime": s.st_mtime}
    return list(items.values())


def _listdir(path="."):
    if not is_host(path):
        return _orig["listdir"](path)
    return [e["name"] for e in _entries(_host(path))]


class _Entry:
    """An os.DirEntry for a file on the computer."""
    def __init__(self, folder, e):
        self.name = e["name"]
        self.path = os.path.join(folder, e["name"])
        self._e = e

    def is_dir(self, *, follow_symlinks=True):
        return self._e["dir"]

    def is_file(self, *, follow_symlinks=True):
        return not self._e["dir"]

    def is_symlink(self):
        return False

    def is_junction(self):
        return False

    def stat(self, *, follow_symlinks=True):
        return _stat_result(self._e)

    def inode(self):
        return 0

    def __fspath__(self):
        return self.path

    def __repr__(self):
        return f"<DirEntry {self.name!r}>"


class _Scan:
    def __init__(self, items):
        self._it = iter(items)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._it)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        pass


def _scandir(path="."):
    if not is_host(path):
        return _orig["scandir"](path)
    folder = os.fspath(path)
    return _Scan([_Entry(folder, e) for e in _entries(_host(path))])


def _mkdir(path, mode=0o777, *args, **kwargs):
    if not is_host(path):
        return _orig["mkdir"](path, mode, *args, **kwargs)
    _call("mkdir", _host(path), "POST")


def _remove(path, *args, **kwargs):
    if not is_host(path):
        return _orig["remove"](path, *args, **kwargs)
    h = _host(path)
    if h in _dirty:                                    # written this cell, maybe never saved
        m = _dirty.pop(h)
        _orig["remove"](m)
        try:
            _call("remove", h, "POST")
        except FileNotFoundError:
            pass
        return
    _call("remove", h, "POST")


def _rmdir(path, *args, **kwargs):
    if not is_host(path):
        return _orig["rmdir"](path, *args, **kwargs)
    _call("rmdir", _host(path), "POST")


def _rename(src, dst, *args, **kwargs):
    a, b = is_host(src), is_host(dst)
    if not a and not b:
        return _orig["rename"](src, dst, *args, **kwargs)
    if a != b:
        raise plain("Can't move a file between your computer and this session's files: "
                    "copy it (shutil.copyfile) and remove the original", errno.EXDEV, os.fspath(src))
    flush()                                            # src may only exist here so far
    _call("rename", _host(src), "POST", to=_host(dst))


def _chdir(path):
    if is_host(path):
        raise plain("The current folder can't be one on your computer here: "
                    "use full paths such as \"~/Downloads/data.csv\" instead", filename=os.fspath(path))
    return _orig["chdir"](path)


def _expanduser(p):
    s = os.fspath(p)
    if isinstance(s, str) and (s == "~" or s.startswith(("~/", "~\\"))):
        return _home + s[1:]
    return _orig["expanduser"](p)


def flush():
    """Save to the computer the files written since the last flush; the paths that failed, with why."""
    failed = []
    for h, m in list(_dirty.items()):
        try:
            with _orig["open"](m, "rb") as fh:
                _call("write", h, "PUT", fh.read())
            del _dirty[h]
        except OSError as e:
            failed.append(f"could not save {h}: {e.strerror or e}")
            del _dirty[h]
    return failed


def install(base):
    """Route the computer's paths through the app at `base` (guess://app/__disk__)."""
    global _base, _home
    if _base:
        return
    _base = base
    _home = json.loads(_call("home"))
    _orig.update(open=builtins.open, stat=os.stat, lstat=os.lstat, listdir=os.listdir, scandir=os.scandir,
                 mkdir=os.mkdir, makedirs=os.makedirs, remove=os.remove, rmdir=os.rmdir, rename=os.rename,
                 chdir=os.chdir, expanduser=os.path.expanduser)
    builtins.open = io.open = _open
    os.stat, os.lstat, os.listdir, os.scandir = _stat, _lstat, _listdir, _scandir
    os.mkdir, os.rmdir, os.chdir = _mkdir, _rmdir, _chdir
    os.remove = os.unlink = _remove
    os.rename = os.replace = _rename
    os.path.expanduser = _expanduser
