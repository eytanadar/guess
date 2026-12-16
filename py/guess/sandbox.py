"""What Python can't do in the browser and the desktop app (Pyodide, WebAssembly),
said plainly when code runs into it: other programs, threads, raw sockets, memory,
packages with compiled code."""
import sys

IN_BROWSER = sys.platform == "emscripten"
_HERE = "GUESS's Python runs inside the browser (WebAssembly)"
NO_PROCESSES = f"{_HERE} and can't start other programs (subprocess, os.system, multiprocessing)"
NO_THREADS = f"{_HERE} and can't start threads: run the work directly, or in steps with after() or everyPaced()"
NO_SOCKETS = (f"{_HERE} and can't open network sockets: read web addresses instead "
              "(makeFromURL, streamFrom, or streamFrom(\"wss://…\") for a WebSocket)")
NO_MEMORY = (f"Out of memory: {_HERE}, which can use at most 4 GB. Try a smaller graph or fewer "
             "fields, or del large variables you no longer need")


def plain(message, code=None, filename=None):
    """An OSError whose message is shown as it is."""
    import errno
    e = OSError(code or errno.ENOTSUP, message, filename)
    e.plain = True
    return e


def install():
    """Calls that would fail quietly (os.system returns -1, a socket "connects"
    to nowhere) raise instead."""
    if not IN_BROWSER:
        return
    import os
    import socket

    def system(command):
        raise plain(NO_PROCESSES)

    def connect(self, address):
        raise plain(NO_SOCKETS)

    os.system = system
    socket.socket.connect = socket.socket.connect_ex = connect


def hint(e):
    """A plain sentence for an error the sandbox causes, or None."""
    if not IN_BROWSER:
        return None
    if isinstance(e, OSError) and getattr(e, "plain", False):     # hostfs.py, install(): already plain
        return e.strerror
    if isinstance(e, OSError) and "support processes" in str(e):
        return NO_PROCESSES
    if isinstance(e, RuntimeError) and "can't start new thread" in str(e):
        return NO_THREADS
    if isinstance(e, MemoryError) or (isinstance(e, OverflowError) and "index-sized" in str(e)):
        return NO_MEMORY
    if isinstance(e, ModuleNotFoundError) and e.name:
        if e.name.startswith("_multiprocessing"):
            return NO_PROCESSES
        top = e.name.split(".")[0]
        return (f"No module named '{e.name}'. installPackage(\"{top}\") adds it if it's pure Python "
                "or one of Pyodide's packages; packages with other compiled code can't run here")
    return None
