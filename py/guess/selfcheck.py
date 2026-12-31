"""selfCheck(): checks that this install works (files, compiled kernel, igraph, the core) and
gives the same results as the machine the release was built on, in a log to send with a bug
report. Runs in a scratch graph tab; the user's graph and settings are put back after."""
import contextlib
import datetime
import hashlib
import io
import os
import platform
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Recorded on macOS (arm64, CPython 3.12 with igraph) when these outputs last changed. A change to a
# seeded generator, layout, clustering or estimator must update these in the same commit:
# py/tests/test_selfcheck.py runs selfCheck() and fails on any mismatch.
EXPECTED = {
    "counts": [("sample.gdf", "402 nodes, 725 edges"), ("adamic-glance.gdf", "40 nodes, 706 edges"),
               ("karate.gdf", "34 nodes, 78 edges")],
    "ergm": {"edges": -2.201, "mutual": 2.276, "gwesp.OTP.fixed.0.5": 0.219}, "ergm tol": 0.02,
    "saom": {"rate 1": 3.614, "rate 2": 2.622, "outdegree": -1.48, "recip": 1.269, "transTrip": 0.267}, "saom tol": 0.02,
    "ergmm": {"(Intercept)": -0.282, "nodematch.group": 3.115}, "ergmm tol": 0.02,
    # generators and the layout draw differently with igraph (loaded) and networkx (its stand-in)
    "makeSimpleRandom igraph": "5a9541458307", "makeSimpleRandom networkx": "26adf41bbd77",
    "makeGeometricRandom igraph": "f5b4d11f9a3a", "makeGeometricRandom networkx": "f0d1b6c60e93",
    "makeBarabasiAlbertRandom igraph": "f7013c49a823", "makeBarabasiAlbertRandom networkx": "e227b1368f0b",
    "makeRandomRegular igraph": "f4690458e1d7", "makeRandomRegular networkx": "ec24fbfe4b1c",
    "frLayout igraph": "577831595b02", "frLayout networkx": "0510dc25fa1d",
    "louvain": "ebbd9a90c15e",
}
# seconds on that Mac (CPython); a check more than 5x slower is flagged SLOW
MAC_SECONDS = {"bundled sample graphs": 0.02, "sample graph sizes": 0.02, "save and reopen: session, GraphML, GDF, CSV": 0.01,
               "ERGM fit": 0.05, "SAOM fit, Sampson's waves": 0.38, "ergmm fit": 0.17, "stress and prestige vs Python": 0.02,
               "makeSimpleRandom": 0.0, "makeGeometricRandom": 0.0, "makeBarabasiAlbertRandom": 0.0, "makeRandomRegular": 0.0,
               "frLayout": 0.0, "louvainClusters": 0.0, "Louvain: igraph and networkx": 0.0, "queries, states, chart": 0.0}

MANUAL = """Manual checks (tick each box, note anything odd):
[ ] The installer ran; SmartScreen's "More info > Run anyway" worked; the Start menu has GUESS
[ ] Double-clicking a .guess file opens it in GUESS
[ ] Dragging a .gdf or .csv file onto the window opens it
[ ] Every menu opens and its items work (File, Edit, View, Layout, Help...)
[ ] Copy and paste in the console (Ctrl+C / Ctrl+V), and Ctrl+Z / Ctrl+Y undo and redo a change
[ ] File > Export PNG, SVG and PDF save to a folder with spaces and accents, and each opens
[ ] Text and the graph look sharp at 125% / 150% display scaling, and after moving to another monitor
[ ] With no internet, GUESS starts and loads sample.gdf
[ ] The update check on start-up says nothing (or offers a newer version, if there is one)
[ ] Help > Documentation > Networks explainers opens, and one scrolling story plays
"""


class _Skip(Exception):
    pass


def _sha(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def _edges_print(g):
    return _sha(repr(sorted(tuple(sorted((e._n1._name, e._n2._name))) for e in g._edges_list())))


def _data(name):
    for d in ("", ROOT / "gdfs", ROOT / "cookbooks" / "data"):     # the page's /data, then the repo
        if os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    raise FileNotFoundError(name)


def header(session):
    from . import ergmkernel, extensions, igr
    out = [f"GUESS {'.'.join(map(str, extensions.GUESS_VERSION))}, Python code {_code_hash()}",
           f"platform: {sys.platform}, {platform.platform()}, {platform.machine()}",
           f"Python {sys.version.split()[0]}"]
    if sys.platform == "emscripten":
        import js
        import pyodide
        out[-1] += f", Pyodide {pyodide.__version__}"
        out.append(f"browser: {js.navigator.userAgent} ({js.navigator.platform}, "
                   f"{js.navigator.hardwareConcurrency} cores)")
    import networkx
    import numpy
    ig = igr.module()
    out.append(f"numpy {numpy.__version__}, networkx {networkx.__version__}, igraph "
               + (ig.__version__ if ig else "not loaded") + ("" if igr.ENABLED[0] else " (turned off)"))
    b = ergmkernel.backend()
    kind = {"_Wasm": "wasm", "_Native": "native"}.get(type(b).__name__, "not loaded (Python samplers)")
    out.append(f"compiled kernel: {kind}" + (f", sha1 {_kernel_sha(b)}" if b else ""))
    return out


def _code_hash():
    """One hash for GUESS's Python files: two installs with the same hash run the same code."""
    h = hashlib.sha1()
    for p in sorted(Path(__file__).parent.glob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def _kernel_sha(b):
    try:
        if type(b).__name__ == "_Native":
            return hashlib.sha1(Path(b.lib._name).read_bytes()).hexdigest()[:12]
        import js
        from pyodide.ffi import to_js  # noqa: F401 - pyodide present
        x = js.XMLHttpRequest.new()        # the worker's own copy (synchronous: allowed in a worker)
        x.open("GET", js.URL.new("../kernel/ergm_kernel.wasm", js.location.href).href, False)
        x.responseType = "arraybuffer"
        x.send()
        return hashlib.sha1(js.Uint8Array.new(x.response).to_bytes()).hexdigest()[:12]
    except Exception as e:  # noqa: BLE001 - only informative
        return f"unreadable ({e})"


def checks(session, save):
    """[(group, name, fn)]: fn raises on failure, raises _Skip to skip, may return a note."""
    from . import analysis, ergmkernel, igr, measures, persist
    ns, g = session.ns, lambda: session.graph

    def same(name, got):
        want = EXPECTED.get(name)
        if isinstance(got, dict):          # estimates: equal within the tolerance stored with them
            tol = EXPECTED.get(name + " tol", 0)
            bad = want is None or set(want) != set(got) or any(abs(got[k] - want[k]) > tol for k in got)
        else:
            bad = got != want
        if bad:
            raise AssertionError(f"got {got!r}, this Mac gave {want!r}")
        return str(got)

    def load(name):
        ns["makeFromGDF"](_data(name))
        return f"{len(g()._nodes)} nodes, {len(g()._edges)} edges"

    def gdfs():
        return "; ".join(f"{n}: {load(n)}" for n in ("sample.gdf", "adamic-glance.gdf", "karate.gdf", "sampson.gdf"))

    def counts():
        return same("counts", [(n, load(n)) for n in ("sample.gdf", "adamic-glance.gdf", "karate.gdf")])

    odd = "self check é ü 名 a\\b"      # a backslash is a plain character in the page's files

    def roundtrip():
        load("karate.gdf")
        made, emit = [], session.emit
        session.emit = lambda m: m.get("type") == "download" or emit(m)     # no downloads: the files are read here
        try:
            _save_reopen(made)
        finally:
            session.emit = emit
        for name in made:
            os.remove(name)
        return f"{len(made)} files, names with spaces, accents, CJK and a backslash"

    def _save_reopen(made):
        before = _edges_print(g())
        for cmd, ext, reopen in (("saveSession", "guess", "makeFromSession"), ("exportGraphML", "graphml", "makeFromFile"),
                                 ("exportGDF", "gdf", "makeFromGDF"), ("exportCSV", "csv", None)):
            name = f"{odd}.{ext}"
            ns[cmd](name)
            made.append(name)
            if reopen:
                ns[reopen](name)
                assert _edges_print(g()) == before, f"{name} came back different"
            else:
                assert open(name, encoding="utf-8-sig").read().count("\n") > len(g()._edges), f"{name} is short"

    def host():
        from . import hostfs
        if not hostfs._base:
            raise _Skip("not the desktop app")
        win = bool(hostfs._DRIVE.match(hostfs._home))
        folder = hostfs._home + ("\\" if win else "/") + "GUESS self-check é ü"
        os.mkdir(folder)
        try:
            p = folder + ("\\" if win else "/") + "naïve name 名.csv"
            text = "a,b\né,ü\n"
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            failed = hostfs.flush()
            assert not failed, failed
            hostfs._orig["remove"](hostfs._mirror(p))          # read it back from the disk, not the copy
            assert open(p, encoding="utf-8-sig").read() == text
            assert os.listdir(folder) == ["naïve name 名.csv"], os.listdir(folder)
            os.remove(p)
        finally:
            os.rmdir(folder)
        return f"wrote, listed and read back a file in {folder}"

    def images():
        if sys.platform != "emscripten" or not save:
            raise _Skip("drawn by the page" if save else "save=False")
        load("karate.gdf")
        zipname = "guess-selfcheck-images.zip"
        ns["startImages"](zipname)
        for f in ("SVG", "PNG", "PDF"):
            ns[f"export{f}"](f"{odd}.{f.lower()}")
        ns["stopImages"]()
        return f"the page saves {zipname}: attach it with the log"

    def gen(cmd, *args):
        def fn():
            ns[cmd](*args, seed=1)
            key = "igraph" if igr.module() else "networkx"
            return same(f"{cmd} {key}", _edges_print(g()))
        return fn

    def layout():
        ns["makeSimpleRandom"](40, 80, seed=3)
        ns["frLayout"]()
        return same("frLayout " + ("igraph" if igr.module() else "networkx"), _sha(repr(sorted((v._name, round(v.x), round(v.y)) for v in g()._nodes_list()))))

    def louvain():
        load("karate.gdf")
        if igr.module() is None:
            raise _Skip("igraph not loaded")
        ns["louvainClusters"](seed=0)
        return same("louvain", _sha(repr(sorted(sorted(v._name for v in g()._nodes_list() if v.louvain_class == c)
                                                for c in {v.louvain_class for v in g()._nodes_list()}))))

    def waves():
        load("sampson.gdf")
        ns["saveState"]("all")
        for k in (1, 2, 3):
            ns["loadState"]("all")
            ns["remove"]([e for e in g()._edges_list() if not getattr(e, f"like{k}")])
            ns["saveState"](f"w{k}")
        ns["loadState"]("all")

    def est(name, fit):
        return same(name, {k: round(v, 3) for k, v in fit.coef.items()})

    def ergm():
        load("sampson.gdf")
        return est("ergm", ns["ergm"]("edges + mutual + gwesp(0.5, fixed=true)", seed=1))

    def saom():
        waves()
        f = ns["saom"]("outdegree + recip + transTrip", waves=["w1", "w2", "w3"], seed=1, phase3=200)
        return est("saom", f)

    def ergmm():
        load("sampson.gdf")
        f = ns["ergmm"]("euclidean(d=2) + nodematch(group)", samples=500, burnin=3000, interval=2, seed=1)
        return est("ergmm", f) + f", engine {f.engine}"

    def paths():
        if ergmkernel.paths_backend() is None:
            raise _Skip("no compiled kernel")
        load("adamic-glance.gdf")
        fs = (analysis._stress, measures._domain_prestige, measures._proximity_prestige)
        fast = [f(g()) for f in fs]
        old = ergmkernel.paths_backend
        ergmkernel.paths_backend = lambda: None
        try:
            slow = [f(g()) for f in fs]
        finally:
            ergmkernel.paths_backend = old
        for f, a, b in zip(fs, fast, slow):
            assert a == b, f"{f.__name__}: the kernel and Python differ"
        return "stress, domain and proximity prestige: kernel == Python"

    def igraph_loaded():
        ig = igr.module()
        if ig is None:
            raise AssertionError("igraph isn't loaded" + ("" if igr.ENABLED[0] else " (useIgraph(false))"))
        return f"igraph {ig.__version__}"

    def louvain_both():
        load("karate.gdf")
        old, out = igr.ENABLED[0], []
        try:
            for on in (True, False):
                igr.ENABLED[0] = on
                out.append(len(ns["louvainClusters"](seed=0)))
        finally:
            igr.ENABLED[0] = old
        return f"communities: igraph {out[0]}, networkx {out[1]}"

    def core():
        load("karate.gdf")
        order = [v._name for v in g()._nodes_list()]
        hubs = ns["degree"] > 10
        assert 0 < len(hubs) < len(order), len(hubs)
        ns["saveState"]("before")
        ns["remove"](hubs)
        ns["loadState"]("before")
        assert [v._name for v in g()._nodes_list()] == order, "loadState changed the node order"
        ns["plotHistogram"](ns["degree"]).close()   # made, then closed: the check leaves no panels open
        persist.serialize(session)
        return f"query found {len(hubs)} hubs; saveState/loadState kept the order; chart made"

    def undo():
        raise _Skip("needs separate console cells: in the manual checklist")

    return [("Files", "bundled sample graphs", gdfs), ("Files", "sample graph sizes", counts),
            ("Files", "save and reopen: session, GraphML, GDF, CSV", roundtrip),
            ("Files", "the computer's files (desktop)", host), ("Files", "SVG, PNG and PDF export", images),
            ("Compiled code", "ERGM fit", ergm), ("Compiled code", "SAOM fit, Sampson's waves", saom),
            ("Compiled code", "ergmm fit", ergmm), ("Compiled code", "stress and prestige vs Python", paths),
            ("Same results", "makeSimpleRandom", gen("makeSimpleRandom", 60, 150)),
            ("Same results", "makeGeometricRandom", gen("makeGeometricRandom", 60, 0.2)),
            ("Same results", "makeBarabasiAlbertRandom", gen("makeBarabasiAlbertRandom", 3, 2, 57)),
            ("Same results", "makeRandomRegular", gen("makeRandomRegular", 60, 4)),
            ("Same results", "frLayout", layout), ("Same results", "louvainClusters", louvain),
            ("igraph", "igraph loaded", igraph_loaded), ("igraph", "Louvain: igraph and networkx", louvain_both),
            ("Core", "queries, states, chart", core), ("Core", "undo and redo", undo)]


def run_checks(session, save=True):
    """The log's lines and (passed, failed, skipped, failures)."""
    from . import igr
    ws = session.workspaces
    came_from, old_ig, cwd = ws["current"], igr.ENABLED[0], os.getcwd()
    lines = ["GUESS self-check, " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), *header(session), ""]
    tally, failures, start = {"PASS": 0, "FAIL": 0, "SKIP": 0}, [], time.perf_counter()
    session.ns["newGraph"]("selfcheck")
    scratch = ws["current"]
    try:
        group = None
        for grp, name, fn in checks(session, save):
            if grp != group:
                lines.append(f"== {grp}")
                group = grp
            t, buf = time.perf_counter(), io.StringIO()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    note = fn() or ""
                status = "PASS"
            except _Skip as e:
                status, note = "SKIP", str(e)
            except AssertionError as e:         # a check's own finding: its message says it all
                status, note = "FAIL", f"{type(e).__name__}: {e}"
                failures.append(f"{name}: {note}")
            except Exception:  # noqa: BLE001 - every check runs; the log carries the traceback
                status, note = "FAIL", traceback.format_exc().rstrip()
                failures.append(f"{name}: {note.splitlines()[-1]}")
            finally:
                os.chdir(cwd)
            secs = time.perf_counter() - t
            mac = MAC_SECONDS.get(name)
            slow = "  SLOW (over 5x)" if mac is not None and status == "PASS" and secs > 5 * max(mac, 0.05) else ""
            tally[status] += 1
            lines.append(f"{status} {name}  {secs:.2f} s" + (f" (Mac {mac:.2f} s)" if mac is not None else "") + slow)
            if note:
                lines.extend("    " + x for x in note.splitlines())
    finally:
        igr.ENABLED[0] = old_ig
        session.ns["use"](came_from)
        session.ns["closeGraph"](scratch)
    lines += ["", f"{tally['PASS']} passed, {tally['FAIL']} failed, {tally['SKIP']} skipped "
                  f"in {time.perf_counter() - start:.1f} s", "", MANUAL]
    return lines, tally, failures


def install(session):
    def selfCheck(save=True):
        """Checks that this install of GUESS works: reading the sample graphs,
        saving and reopening files with unusual names, the compiled models,
        igraph, and that seeded generators, layouts and model fits give the
        same results as on the machine GUESS was built on. Each check prints
        PASS, FAIL or SKIP. It works in a scratch graph and goes back to yours
        after (your undo history starts afresh). The full log, with platform
        details, tracebacks and a checklist to do by hand, is saved as
        guess-selfcheck-<date>.log (downloaded in the app): send it with a bug
        report.

        Arguments:
            save  false prints the summary without saving the log or images"""
        lines, tally, failures = run_checks(session, save)
        print(f"selfCheck: {tally['PASS']} passed, {tally['FAIL']} failed, {tally['SKIP']} skipped")
        for f in failures:
            print("  FAIL " + f)
        if not save:
            return
        name = datetime.datetime.now().strftime("guess-selfcheck-%Y%m%d-%H%M.log")
        text = "\n".join(lines)
        if sys.platform == "emscripten":
            session.emit({"type": "download", "name": name, "text": text})
            print(f"the full log is downloading as {name}")
        else:
            Path(name).write_text(text, encoding="utf-8")
            print(f"the full log is in {os.path.abspath(name)}")

    session.register_command("selfCheck", selfCheck)
