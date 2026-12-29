"""Where the current graph came from (the command, file or URL, when, and a
checksum), so reports and saved sessions say what data they describe."""
import datetime
import functools
import hashlib
import os
import sys

SPARKS = "▁▂▃▄▅▆▇█"


def _arg_text(args, kwargs):
    parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
    return ", ".join(parts)


def recording(session, name, fn):
    """Wrap a make… command so the graph it builds remembers where it came from."""
    @functools.wraps(fn)
    def make(*args, **kwargs):
        before = getattr(session.graph, "source", None)
        session.graph._from_session = False
        fields = {id(f) for sch in (session.graph.node_schema, session.graph.edge_schema) for f in sch.values()}
        outer = getattr(session, "_loading", False)
        session._loading = True
        try:
            out = fn(*args, **kwargs)
        finally:
            session._loading = outer
        if not outer and not getattr(session.graph, "_from_session", False):   # once, for the outermost make...
            session._settle_loaded(fields)
        g = session.graph
        if getattr(g, "_from_session", False):
            return out                                 # a session file brings its own source
        inner = g.source if g.source is not before else None   # a loader this one called (makeFromURL -> makeFromGDF)
        src: dict = {"command": f"{name}({_arg_text(args, kwargs)})",
               "loaded": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        first = args[0] if args else None
        if isinstance(first, str) and first.startswith(("http://", "https://")):
            src["url"] = first
        if isinstance(first, str) and os.path.isfile(first):
            with open(first, "rb") as fh:
                data = fh.read()
            src.update(file=os.path.basename(first), path=first, bytes=len(data),
                       sha256=hashlib.sha256(data).hexdigest())
        elif inner:
            src.update({k: inner[k] for k in ("file", "path", "bytes", "sha256") if k in inner})
        g.source = src
        return out
    return make


def describe(src):
    """One line: 'makeFromGDF('sample.gdf'): sample.gdf, 27.1 kB, sha256 1a2b3c4d…, loaded 2026-12-03T…'."""
    if not src:
        return "built in the console"
    bits = [src["command"]]
    if "url" in src:
        bits.append(src["url"])
    if "file" in src:
        bits.append(f"{src['file']}, {src['bytes'] / 1000:.1f} kB, sha256 {src['sha256'][:12]}…")
    bits.append(f"loaded {src['loaded']}")
    return "; ".join(bits)


def sparkline(degrees, bins=16):
    """The degree distribution as a row of block characters (count of nodes per degree bin)."""
    if not degrees:
        return ""
    hi = max(degrees)
    width = max(1, -(-(hi + 1) // bins))             # degrees per bin
    counts = [0] * (hi // width + 1)
    for d in degrees:
        counts[d // width] += 1
    top = max(counts)
    return "".join(SPARKS[min(7, int(c / top * 7.999))] if c else " " for c in counts)


def about(session):
    """What a report needs: the source, versions and the graph's size and degrees."""
    from .model import degree_of
    g = session.graph
    degs = [degree_of(n) for n in g._nodes_list()]
    try:
        import pyodide  # pyright: ignore[reportMissingImports] - only in the browser
        runtime = f"Pyodide {pyodide.__version__}, Python {sys.version.split()[0]}"
    except ImportError:
        runtime = f"Python {sys.version.split()[0]}"
    return {"source": describe(g.source), "runtime": runtime, "nodes": len(degs), "edges": len(g._edges),
            "meanDegree": round(2 * len(g._edges) / len(degs), 2) if degs else 0,   # as graphStats
            "maxDegree": max(degs, default=0), "degrees": sparkline(degs)}
