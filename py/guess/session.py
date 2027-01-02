"""An interactive GUESS session: namespace, execution, output and render patches.

The session talks to the front end only through ``emit(message: dict)``.
Message types:

  {"type": "scene", "nodes": [...], "edges": [...]}            full redraw
  {"type": "patch", "nodes": [...], "edges": [...],
                    "removedNodes": [...], "removedEdges": [...]}
  {"type": "out",   "segs": [...]}     structured interpreter output
  {"type": "text",  "text": "..."}     plain stdout
  {"type": "error", "text": "..."}
  {"type": "center", "nodes": [...], "edges": [...]}  (empty lists = everything)

Output segments: a str, or {"n": id, "t": text} (node), {"e": id, "t": text}
(edge), or {"g": [segs...], "a": annotation} (a group).
"""
import inspect
import io
import math
import keyword
import re
import sys
import time
import traceback

from . import colors, compiler, igr, multiedges, runtime, sandbox
from . import colors as colors_mod
from .model import (DEADLINE, EDGE, NODE, DistinctValues, Edge, Field, FieldNamespace, Graph, GSet, GuessError, Journal,
                    Node, TimeLimitReached, _AT, NOTES, QUIET, _Quiet, at_line, check_time,
                    progress_start)
from .visuals import ConvexHull
from .groups import matrix_record
from .messages import Message
from .ai import redact as ai_redact

MAX_ITEMS = 500
_MISSING = object()


class _Writer:
    def __init__(self, session):
        self.session = session

    def write(self, s):
        if s:
            self.session.emit({"type": "text", "text": s})
        return len(s)

    def flush(self):
        pass


# fields a patch can send as columns, and their record keys (as in node_record / edge_record)
_NODE_COLS = {"color": ("c", "a"), "visible": ("v",), "width": ("w",), "height": ("h",), "style": ("s",),
              "labelvisible": ("lv",)}
_EDGE_COLS = {"color": ("c", "a"), "visible": ("v",), "width": ("w",), "labelvisible": ("lv",)}


def _zoom_keys(val):
    """Semantic zoom thresholds for a record: lz (label), zn (from), zx (up to); absent when 0."""
    out = {}
    for key, name in (("lz", "labelzoom"), ("zn", "minzoom"), ("zx", "maxzoom")):
        try:
            z = float(val(name) or 0)
        except (TypeError, ValueError):
            z = 0.0
        if z > 0:
            out[key] = z
    return out


def _columns(elems, fields, schema, keys, default_color):
    """{"i": ids, key: [values], ...} for the record keys of the changed fields."""
    out = {"i": [e._id for e in elems]}
    for f in fields:
        dflt = schema[f].default
        vals = [e._vals.get(f, dflt) for e in elems]
        if f == "color":
            memo = {}
            ca = []
            for v in vals:
                k = v if isinstance(v, (str, int, tuple)) else id(v)
                r = memo.get(k)
                if r is None:
                    r = memo[k] = colors.to_rgba_int(v, default_color)
                ca.append(r)
            out["c"] = [c for c, _ in ca]
            out["a"] = [a for _, a in ca]
        elif f in ("visible", "labelvisible"):
            out[keys[f][0]] = [bool(v) for v in vals]
        else:
            out[keys[f][0]] = vals
    return out


class Session:
    def __init__(self, emit=None):
        self.emit = emit or (lambda msg: None)
        self._rerouting = False
        self.graph = Graph()
        self.graph.listeners.append(self)
        self.ns = {"__name__": "__console__", "__builtins__": __builtins__}
        self.system = {}          # name -> object for protected bindings
        self.choices = {}         # "param" or "func.param" -> values (or a function giving them) for completion
        self.value_ranges = {}    # "param" or "func.param" -> (low, high) for a number's slider in the live cell
        self._live = None         # the last console cell, while it can still be replaced (livecell.py)
        self._shadowed = {}       # system names replaced by the user's own imports
        self.graph_gen = 0        # counts graph loads/switches: output is tagged with it
        self.provenance = {}      # ("n"|"e", id) -> {aspect: cell} : which cell last changed what
        self.cell_code = {}       # cell -> its code (first line), for "color <- [12] colorize(dept)"
        self.cell_items = {}      # cell -> [(kind, id)] it changed
        self.running_cell = None  # the console cell being run (charts made by it are keyed by it)
        self.chart_seq = 0        # charts made so far by the running cell
        # live charts: how each chart was made (command, args), and which recompute after changes
        self.chart_recipes = {}   # chart id -> (fn, args, kwargs)
        self.live_charts = set()
        self.all_live = False     # liveCharts(): every chart is live
        self._recipe = None       # the chart command running now
        self._refreshing = None   # the chart id being recomputed
        self.ns.update(runtime.HELPERS)
        self.ns["__display__"] = self.display
        self.ns["__display_attr__"] = self.display_attr
        self.ns["__gnot__"] = self._gnot
        self.ns["__ginv__"] = self._ginv
        self.ns["__gfstr__"] = fstring
        self.ns["__at__"] = at_line
        self.ns["__quiet__"] = _Quiet
        self.ns["print"] = self._print
        from . import commands
        commands.install(self)
        from . import algorithms, analysis, builders, charts, codegraphs, compat, connectors, ecology, enrichment, epidemic, extras, geo, spatial, glyphs, investigate, groups, gui, gv, elk, colalayout, ciselayout, igr, interop, layouts, persist, ranges, slides, states, structure, styles, patterns, timeline, twomode, visuals, workspaces
        gui.install(self)
        charts.install(self)
        from . import vlcharts
        vlcharts.install(self)
        from . import demo as demo_mod
        demo_mod.install(self)
        persist.install(self)
        from . import sqlquery
        sqlquery.install(self)
        layouts.install(self)
        algorithms.install(self)
        analysis.install(self)
        structure.install(self)
        interop.install(self)
        igr.install(self)
        gv.install(self)
        elk.install(self)
        colalayout.install(self)
        ciselayout.install(self)
        visuals.install(self)
        from . import messages
        messages.install(self)
        from . import inference, egostats, cohesion   # UCINET-style tests, ego composition, cohesion
        inference.install(self)
        from . import statrows                         # fit >> table rows, compareModels([...])
        statrows.install(self)
        egostats.install(self)
        cohesion.install(self)
        from . import snaextra                         # sna: Gil-Schmidt, prestige, flow/load, consensus, bbnam
        snaextra.install(self)
        from . import orastats                         # ORA-style measures, influence, change detection
        orastats.install(self)
        from . import dynamics                         # voter model, general discrete-state simulator
        dynamics.install(self)
        from . import metanet                          # ORA meta-networks: node classes, blocks, composition
        metanet.install(self)
        from . import orgdesign                        # ORA organization-design measures on meta-networks
        orgdesign.install(self)
        from . import varnets                          # psychological networks (GGM), WGCNA co-expression
        varnets.install(self)
        from . import stattests                        # ROC/AUC, p.adjust, local FDR, ranks
        stattests.install(self)
        from . import temporalpaths                    # time-respecting paths, reach and centrality
        temporalpaths.install(self)
        from . import adoption, autoreg, orbits         # observed diffusion, network autocorrelation models, graphlet orbits
        adoption.install(self)
        autoreg.install(self)
        orbits.install(self)
        from . import simrank, dominance, latentspace    # SimRank/BiRank, rankings every index agrees on, latent space models
        simrank.install(self)
        dominance.install(self)
        latentspace.install(self)
        from . import relevents, socialrelations, imputeties, scaleup, netdensity   # batch 5: events, SRM, missing ties, scale-up, street events
        relevents.install(self)
        socialrelations.install(self)
        imputeties.install(self)
        scaleup.install(self)
        netdensity.install(self)
        from . import qualityclusters, project          # significance and surprise communities; project zips
        qualityclusters.install(self)
        project.install(self)
        from . import tsnets                             # graphicalVAR / mlVAR time-series networks
        tsnets.install(self)
        from . import econgames                          # pairwise stability, Myerson value, public goods, diffusion centrality
        econgames.install(self)
        from . import econmodels                         # hybrid growth, greedy routing, financial contagion
        econmodels.install(self)
        from . import ai
        ai.install(self)
        from . import nethops
        nethops.install(self)
        from . import stresslayouts
        stresslayouts.install(self)
        from . import openord
        openord.install(self)
        from . import forceatlasg
        forceatlasg.install(self)
        from . import densitymap
        densitymap.install(self)
        from . import netstats
        netstats.install(self)
        multiedges.install(self)
        from . import shortcuts
        shortcuts.install(self)
        styles.install(self)
        groups.install(self)
        from . import grouprep
        grouprep.install(self)
        from . import zoomgroups
        zoomgroups.install(self)
        workspaces.install(self)
        glyphs.install(self)
        connectors.install(self)
        enrichment.install(self)
        builders.install(self)
        geo.install(self)
        spatial.install(self)
        codegraphs.install(self)
        investigate.install(self)
        ecology.install(self)
        twomode.install(self)
        patterns.install(self)
        extras.install(self)
        epidemic.install(self)
        from . import experiments
        experiments.install(self)
        timeline.install(self)
        slides.install(self)
        from . import assistant, attacks, best, clustercompare, communication, bigangle, bioformats, cyformats, htmlexport, layoutquality, mathtools, measures, metrics, moreclusters, morelayouts, motiflayout, roles, ergm, netops, blockmodel, snapcommunity, rolx, snapgen, snaptime, snapmodels, snapgenerators, snapmisc, snapmotif, snapcasc, bigclam, walks, tuliplayouts, hierlayouts, graphtests, tulipmetrics, tulipimports, streaming, webexport, choices, clusterview
        assistant.install(self)
        cyformats.install(self)
        from . import moreexports
        moreexports.install(self)
        bioformats.install(self)
        motiflayout.install(self)
        htmlexport.install(self)
        streaming.install(self)
        measures.install(self)
        best.install(self)
        attacks.install(self)
        from . import bestcharts, bestmore, bestviews
        bestmore.install(self)
        bestviews.install(self)
        bestcharts.install(self)
        communication.install(self)
        moreclusters.install(self)
        clustercompare.install(self)
        morelayouts.install(self)
        webexport.install(self)
        mathtools.install(self)
        from . import sequences                        # event logs: flow centrality, pass motifs
        sequences.install(self)
        from . import exchangeable                     # Hollywood model, graphons (Crane 2018)
        exchangeable.install(self)
        layoutquality.install(self)
        bigangle.install(self)
        roles.install(self)
        ergm.install(self)
        from . import ergmego                          # egocentric ERGMs (ergm.ego)
        ergmego.install(self)
        from . import bergm                            # Bayesian ERGMs (Bergm)
        bergm.install(self)
        from . import btergm                           # bootstrapped TERGMs (btergm)
        btergm.install(self)
        from . import ergmm                            # Bayesian latent space models (latentnet)
        ergmm.install(self)
        from . import saom                             # stochastic actor-oriented models (RSiena)
        saom.install(self)
        from . import saomviz                          # saomPath: a simulated period, change by change
        saomviz.install(self)
        netops.install(self)
        blockmodel.install(self)
        snapcommunity.install(self)
        clusterview.install(self)
        rolx.install(self)
        snapgen.install(self)
        snaptime.install(self)
        snapmodels.install(self)
        snapgenerators.install(self)
        snapmisc.install(self)
        from . import signednet                      # signnet: balance scores, signed centralities, blockmodels
        signednet.install(self)
        from . import entropyvars                    # netropy: dyad/triad variables, entropies, divergence tests
        entropyvars.install(self)
        from . import matrices                       # adjacency matrix, complement, graph distances, Euler paths
        matrices.install(self)
        from . import sbminfer                       # nested SBM, posterior sampling (Peixoto)
        sbminfer.install(self)
        snapmotif.install(self)
        from . import motifcounts
        motifcounts.install(self)
        from . import summarize
        summarize.install(self)
        snapcasc.install(self)
        bigclam.install(self)
        walks.install(self)
        tuliplayouts.install(self)
        hierlayouts.install(self)
        graphtests.install(self)
        tulipmetrics.install(self)
        tulipimports.install(self)
        choices.install(self)               # last: modules register their own choices first
        metrics.install(self)
        compat.install(self)
        from . import outformats, scales
        outformats.install(self)
        from . import channels
        channels.install(self)
        from . import extensions as _extensions
        _extensions.install(self)
        scales.install(self)
        states.install(self)
        ranges.install(self)
        self.pending_morph = None
        self.revision = 0         # bumps whenever the display changes (for autosave)
        self.log_lines = None     # list while log() is recording
        self.executed = []        # every console command, in order (history())
        self.executed_cells = []  # the console cell each came from (Delete forgets it)
        self.undo_stack = []
        self.redo_stack = []
        self._run_depth = 0
        self.pictures = 0
        self.current_cell = None  # console cell number of the next run (marks undone cells)
        self.quiet_next = False   # the next run is a watched-cell refresh: no history or undo step
        self._history_op = False

        def undo():
            """undo() reverses the most recent command that changed the graph, its
            fields, states, hulls, legends or display settings (Ctrl/Cmd+Z outside
            the code cell). Repeat to go further back (up to 50 steps); redo()
            re-applies. Variables and downloaded files are not undone."""
            self.undo()

        def redo():
            """redo() re-applies the last command undone with undo()."""
            self.redo()

        def history():
            """history() lists every command run this session, in order."""
            self.history()

        def saveHistory(filename="history.py", bom=False):
            """Download every command run this session as a script. Each cell
            starts with a `# %%` line: opening the file in GUESS runs it as those
            cells again (execfile runs it as one script).

            Arguments:
                filename  name of the script file
                bom       true starts the file with a UTF-8 byte-order mark (Excel needs one
                          to read accented or non-Latin text; default false)

            Example: saveHistory("work.py")"""
            import os
            text = "# GUESS history: each '# %%' line starts a cell\n" + "".join(
                f"\n# %%\n{compiler.as_script(ai_redact(src)).rstrip()}\n" for src in self.executed)
            from .webexport import _offer_text      # a name ending in .zip gets a zip
            _offer_text(self, filename, text, ".py", bom=bom)

        for fn in (undo, redo, history, saveHistory):
            self.register_command(fn.__name__, fn)
        # names present at startup (type names etc.) are not "your" variables
        self._baseline = {k: id(v) for k, v in self.ns.items()}

        def log(filename="session.py"):
            """Start recording every successful command (save with stopLog()).

            Arguments:
                filename  name of the file stopLog() saves the log to"""
            if not isinstance(filename, str):
                raise GuessError("log() records your commands to a file; for a logarithm use math.log(%r)" % (filename,))
            self.log_lines = []
            self._log_file = filename

        def stopLog():
            """Stop recording and save the log (offered as a download); replay with execfile."""
            if self.log_lines is None:
                raise GuessError("not logging; start with log('file.py')")
            lines = [l for l in self.log_lines if not l.lstrip().startswith(("log(", "stopLog"))]
            text = "\n".join(lines) + "\n"
            self.log_lines = None
            from .webexport import _offer_text      # a name ending in .zip gets a zip
            _offer_text(self, self._log_file, text, ".py")

        self.register_command("log", log)
        self.register_command("stopLog", stopLog)
        self._images = {}         # image source -> key already sent to the front end
        for name in colors.COLORS:
            if name.isidentifier() and not keyword.iskeyword(name) and name not in colors.ADDED:
                self._bind(name, colors.Color(name), kind="color")
        self.color_mode, self._added_colors = "default", {}

        colors.install(self)
        if colors.ADDED:                      # another session in this process loaded them
            self.set_color_names("r")
        self._bind("g", self.graph, kind="graph")
        self._bind("Node", FieldNamespace(self.graph, NODE), kind="graph")
        self._bind("Edge", FieldNamespace(self.graph, EDGE), kind="graph")
        for f in self.graph.node_schema.values():
            self.on_field_added(f)
        for f in self.graph.edge_schema.values():
            self.on_field_added(f)

    def set_color_names(self, mode):
        mode = mode.lower() if isinstance(mode, str) else mode
        if mode not in ("default", "r"):
            raise GuessError(f'colorNames takes "r" or "default", not {mode!r}')
        for name, obj in self._added_colors.items():
            self._unbind(name, obj)
        self._added_colors = {}
        for name in colors.set_names(mode):
            obj = colors.Color(name)
            if name not in self.ns and self._bind(name, obj, kind="color"):
                self._added_colors[name] = obj
        changed, self.color_mode = mode != self.color_mode, mode
        _COLOR_NAMES.clear()
        self.emit({"type": "colorNames", "colors": self.color_table()})
        if changed and self.graph._nodes:
            self.scene()                  # values such as "gray" now mean another color

    # ---- namespace ------------------------------------------------------
    _PRIORITY = {"command": 4, "graph": 4, "field": 3, "node": 2, "color": 1}

    def _bind(self, name, obj, kind):
        cur = self.system.get(name)
        if cur is not None and self._PRIORITY[cur[1]] > self._PRIORITY[kind]:
            return False
        if (kind == "field" and cur is None and name in self.ns and not name.startswith("_")
                and getattr(self, "_baseline", {}).get(name, -1) != id(self.ns[name])):
            # a field arriving later (a new graph, a computed field) doesn't replace the
            # user's own variable of that name: the variable keeps it, as an import would
            self._shadowed[name] = (obj, kind)
            self.emit({"type": "text", "text": f"note: {name} is your variable, so the field {name} is "
                                               f"Node.{name} / Edge.{name} (del {name} brings it back)\n"})
            return False
        self.system[name] = (obj, kind)
        self.ns[name] = obj
        return True

    def _unbind(self, name, obj):
        cur = self.system.get(name)
        if cur is not None and cur[0] is obj:
            del self.system[name]
            self.ns.pop(name, None)

    def is_protected(self, name):
        """The kind of system name this is ("command", "color", "field", "node",
        "graph"), or None."""
        cur = self.system.get(name)
        return cur[1] if cur is not None else None

    def _builtin_name(self, name):
        import builtins
        return not name.startswith("_") and hasattr(builtins, name) and name not in self.system

    def _take_over(self, names):
        """`from math import log`: an explicit import replaces a GUESS name for the
        session (del log brings it back)."""
        for name in names:
            cur = self.system.pop(name, None)
            if cur is None:
                continue
            self._shadowed[name] = cur
            what = {"command": f"the command {name}()", "color": f"the color {name}",
                    "field": f"the field {name} (still Node.{name} / Edge.{name})",
                    "node": f"the node {name} (still g.getNodeByName({name!r}))"}.get(cur[1], name)
            self.emit({"type": "text", "text": f"note: {name} is now your import, not {what}; "
                                               f"del {name} brings it back\n"})

    # commands that draw a chart: they record how they were called, so the chart can be live
    CHART_COMMANDS = {"plotHistogram", "plotSizes", "plotSizesPie", "plotChord", "clusterView", "clusterGallery", "plotDistrib", "showChart", "wordCloud",
                      "extinctions", "outbreaks", "offspring", "spread", "robustness",
                      "statsOverTime", "hopPlot", "trackCommunities"}

    def register_command(self, name, fn):
        if name in self.CHART_COMMANDS:
            fn = self._recording(fn)
        if name in self.TIDY_READERS:
            fn = self._tidying(fn)
        if name.startswith("make") and name != "makeFromSession":
            from . import provenance
            fn = provenance.recording(self, name, fn)
        runtime.command(fn)
        self._bind(name, fn, kind="command")

    # file readers whose node names are made console-ready (Richard Alba -> Richard_Alba); not GDF,
    # GUESS's own format, whose names are kept as written
    TIDY_READERS = frozenset(
        "makeFrom" + f for f in ("GT", "VNA", "TLP", "Gephi", "RData", "Pajek", "GML", "GraphML", "DOT", "Mermaid", "DL",
                                 "GEXF", "CSV", "Excel", "EdgeList", "AdjList", "LGL", "DIMACS", "SIF", "NNF",
                                 "CYJS", "CX", "XGMML", "CYS", "BibTeX", "TGF", "JSON", "MITAB", "PSIMI", "SBML",
                                 "KGML", "GPML", "BioPAX", "PDB", "RDF"))

    def _tidying(self, fn):
        import functools

        @functools.wraps(fn)
        def reader(*args, **kwargs):
            g0, c0 = self.graph, getattr(self.graph, "_clears", 0)
            out = fn(*args, **kwargs)
            if self.graph is g0 and getattr(g0, "_clears", 0) == c0:
                return out                       # added to the graph (a node table): its names stay
            k = self.graph.tidy_names()
            if k:
                from .model import note
                note(f"{k} node name{'s' * (k != 1)} changed to work in the console (spaces and punctuation "
                     "became _, as Richard Alba -> Richard_Alba); labels keep the text")
            return out
        return reader

    def _recording(self, fn):
        import functools

        @functools.wraps(fn)
        def chart_command(*args, **kwargs):
            outer = self._recipe
            if outer is None:
                self._recipe = (fn, args, kwargs)
            try:
                return fn(*args, **kwargs)
            finally:
                self._recipe = outer
        return chart_command

    # ---- live charts ------------------------------------------------------------
    MAX_RECIPES = 100

    def chart_out(self, msg):
        """Send a chart (or Altair chart) message, noting how it was made so it
        can be live. Inside a Chart(...) widget's function the message is
        captured for the widget instead."""
        cap = getattr(self, "_chart_capture", None)
        if cap is not None:
            cap.append(msg)
            return
        cid = msg["id"]
        if msg.get("type") in ("chart", "vega"):           # for exportChart: the charts shown, newest last
            shown = self.__dict__.setdefault("shown_charts", {})
            shown.pop(cid, None)
            shown[cid] = msg.get("title") or cid
        if self._recipe is not None and self._refreshing is None:
            self.chart_recipes.pop(cid, None)
            self.chart_recipes[cid] = self._recipe
            while len(self.chart_recipes) > self.MAX_RECIPES:
                old = next(iter(self.chart_recipes))
                del self.chart_recipes[old]
                self.live_charts.discard(old)
            if self.all_live:
                self.live_charts.add(cid)
        msg["canLive"] = cid in self.chart_recipes
        msg["live"] = cid in self.live_charts
        self.emit(msg)

    def set_live(self, cid, on=True):
        """Make a chart live (recomputed after every change) or not. Returns its state."""
        if cid not in self.chart_recipes:
            return False
        if on:
            self.live_charts.add(cid)
            self._refresh_live([cid])
        else:
            self.live_charts.discard(cid)
        return cid in self.live_charts

    def _refresh_live(self, ids=None):
        """Recompute live charts from their recipes. Isolated: whatever a chart
        command changes in the graph (spread colors nodes, say) is put back, and
        only chart messages get out."""
        ids = [c for c in (ids if ids is not None else list(self.live_charts)) if c in self.chart_recipes]
        if not ids or self._refreshing is not None:
            return
        g = self.graph
        before = self._undo_snapshot()
        outer, g.journal = g.journal, Journal(g)
        emit = self.emit
        self.emit = lambda m: emit(m) if m.get("type") in ("chart", "vega", "tiles") else None
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = io.StringIO()
        failed = []
        try:
            for cid in ids:
                fn, args, kwargs = self.chart_recipes[cid]
                self._refreshing = cid
                try:
                    fn(*args, **kwargs)
                except Exception as e:  # noqa: BLE001 - a chart that can't be recomputed stops being live
                    failed.append((cid, e))
                finally:
                    self._refreshing = None
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            self.emit = emit
            j, g.journal = g.journal, outer
            if self.graph is g:
                if j:
                    g.revert(j)
                if self.view.version != before["view_version"]:
                    self.view.restore(before["view"])
                g.states.clear()
                g.states.update(before["states"])
                g.ranges.clear()
                g.ranges.update(before["ranges"])
        for cid, e in failed:
            self.live_charts.discard(cid)
            self.emit({"type": "liveState", "id": cid, "live": False})
            self.emit({"type": "text", "text": f"note: a live chart stopped updating ({type(e).__name__}: {e})\n"})
        if j:
            self.flush()


    # graph listener callbacks
    def on_node_added(self, node):
        name = node._name
        # a node named len or max would hide the Python builtin: reach it with
        # g.getNodeByName('len') instead
        if name.isidentifier() and not keyword.iskeyword(name) and not self._builtin_name(name):
            self._bind(name, node, kind="node")

    def on_node_renamed(self, node, old):
        self._unbind(old, node)
        self.on_node_added(node)

    def on_node_removed(self, node):
        # as in the original, nodes removed with remove()/removeNode() keep their
        # names (so removeNode(vx) … addNode(vx) works); undo, states and loading
        # a graph drop the names of nodes that are gone
        if not self.graph._keep_names:
            self._unbind(node._name, node)

    def on_graph_cleared(self):
        # output printed before this refers to elements of a graph that's gone
        self.graph_gen += 1
        self.provenance.clear()
        self.cell_items.clear()
        view = getattr(self, "view", None)
        if view is not None:
            view.reset_for_new_graph()
        if hasattr(self, "groups"):
            self.groups.clear()
        if "sel" in self.ns:
            self.ns["sel"] = GSet(annotation="selection")

    def _settle_loaded(self, before):
        """After a make... command: fields from the file named like a computed
        field (betweenness, pagerank) keep their values but are computed again
        when the graph changes (or renamed with a trailing _ when they hold
        something else, such as text). `before` holds the ids of the fields that existed before the load."""
        from .model import DOUBLE as _D, INT as _I
        g = self.graph
        kept, renamed = [], []

        def free(name):
            while name in g.node_schema or name in g.edge_schema or self.system.get(name):
                name += "_"
            return name

        for (kind, name) in list(g.lazy_fields):
            f = (g.node_schema if kind == NODE else g.edge_schema).get(name)
            if f is None or f.builtin or f.compute is not None or f.lazy_at is not None or id(f) in before:
                continue
            if f.type in (_I, _D):
                f.lazy_at = g._version
                kept.append(name)
            else:
                renamed.append((name, g._rename_field(f, free(name + "_")).name))
        if renamed:
            self.emit({"type": "text", "text": "note: renamed columns that GUESS uses as names: "
                       + ", ".join(f"{a} -> {b}" for a, b in renamed) + "\n"})
        if kept:
            self.emit({"type": "text", "text": f"note: {', '.join(kept)} came from the file; GUESS computes "
                       f"{'it' if len(kept) == 1 else 'them'} again when the graph changes\n"})

    def on_field_removed(self, field):
        self._unbind(field.name, field)

    def on_field_added(self, field):
        if field.kind == EDGE and field.name in self.graph.node_schema:
            return  # node field wins; use Edge.<name>
        name, ns = field.name, "Node" if field.kind == NODE else "Edge"
        cur = self.system.get(name)
        hidden = ("the command " + name + "()" if cur is not None and cur[1] == "command"
                  else "Python's " + name + "()" if self._builtin_name(name) else None)
        if not field.builtin and inspect.isfunction(getattr(Node if field.kind == NODE else Edge, name, None)):
            # n.set is the method n.set(color=red): a field called set can't be read as n.set
            self.emit({"type": "text", "text": f"note: the field {name} is hidden by the method .{name}(): "
                                               f"read it with {ns}.{name}.get(x), or rename the column\n"})
        if hidden:
            # bare `match` / `round` means the command/builtin, so a data column of that name would be silently out of reach
            self.emit({"type": "text", "text": f"note: the field {name} is hidden by {hidden}: use {ns}.{name} "
                                               f"(or {ns[0].lower()}.{name}, g.{ns.lower()}s.{name}), or rename the column\n"})
        if self._builtin_name(name) or keyword.iskeyword(name):
            return  # a field called type, id or class: use Node.type, n.type, Node.class_
        self._bind(name, field, kind="field")

    def _restore_system(self):
        for name, (obj, _kind) in self.system.items():
            if self.ns.get(name) is not obj:
                self.ns[name] = obj
        # `del log` after `from math import log`: the GUESS name comes back
        for name in [n for n in self._shadowed if n not in self.ns or self.ns[n] is self._shadowed[n][0]]:
            obj, kind = self._shadowed.pop(name)
            self._bind(name, obj, kind)

    # ---- execution --------------------------------------------------------
    def run(self, source, *, interactive=True, filename="<console>"):
        """Compile and run Gython source. Returns True on success. The outermost
        run records an undo entry for whatever the code changed."""
        if self._run_depth:
            return self._run(source, interactive, filename)
        g = self.graph
        cell, self.current_cell = self.current_cell, None
        self.running_cell, self.chart_seq = cell, 0
        quiet, self.quiet_next = self.quiet_next, False
        self.pictures = 12 if cell is not None and not quiet else 0   # saveState pictures this cell may show
        before = self._undo_snapshot()
        fields_before = (set(g.node_schema), set(g.edge_schema), g.source)
        top = self.undo_stack[-1] if self.undo_stack else None
        ns_before = dict(self.ns)
        g.journal = Journal(g)
        self._history_op = False
        self._recorded = self._pin_selection(source) + source if interactive and not quiet and \
            compiler.as_script(source) is source else source
        # history() and saveHistory() only report; they aren't part of the work
        self._recorded_at = None
        if interactive and not quiet and not re.fullmatch(r"\s*(history|saveHistory)\(.*\)\s*;?\s*", source, re.S):
            self.executed.append(self._recorded)
            self.executed_cells.append(cell)
            self._recorded_at = len(self.executed)
        gen = self.graph_gen
        size_before = (len(self.graph._nodes), len(self.graph._edges))
        self._stopped = False
        ui_before = self._ui_snapshot() if cell is not None else None
        opened, emit = [], self.emit
        shown = self.__dict__.setdefault("_charts_shown", set())
        if cell is not None:          # charts the cell opens, to close if it fails
            def watch(m):
                if m.get("type") in ("chart", "vega", "tiles") and not m.get("inline") and m.get("id"):
                    opened.append(m["id"])
                emit(m)
            self.emit = watch
        self._run_depth += 1
        try:
            ok = self._run(source, interactive, filename)
            if not ok and self._recorded_at == len(self.executed):
                self.executed.pop()     # a failed command would stop the script saveHistory() writes
                self.executed_cells.pop()
                self._recorded_at = None
            if ok and cell is not None and self.graph_gen != gen:
                self._lay_out_new_graph()
                self._offer_free_memory(*size_before)
        finally:
            self._run_depth -= 1
            self.pictures = 0
            if self.emit is not emit and cell is not None:
                self.emit = emit
            if ok:
                shown.update(opened)
            j, g.journal = g.journal, None
            # a console cell that fails is undone, as if it never ran (scripts and apps keep what ran
            # before the error); one the user stops keeps what it did
            if not ok and cell is not None and not self._stopped and not self._history_op and self.graph is g:
                self._roll_back(j, before, ns_before)
                # a chart that was already up keeps its pane (shortcut: with what the cell drew in it)
                self._roll_back_ui(ui_before, [c for c in opened if c not in shown])
                j = None
            elif not self._history_op and not quiet:
                self._record_undo(source, j, before, cell)
            self._mark_derived(g, fields_before, source)
            if not quiet:
                new_top = self.undo_stack[-1] if self.undo_stack else None
                self._live = None if cell is None or not ok or self._history_op or self.graph is not g else {
                    "cell": cell, "graph": g, "source": source, "ns": ns_before,
                    "entry": new_top if new_top is not top else None, "top": new_top,
                    "recorded": self._recorded_at is not None and self._recorded_at == len(self.executed)}
            self._edge_colour_hint(j)
            if self.gui.bound or self.gui.bound_charts:
                self.gui.refresh_bound()
            if self.live_charts and (j or self._history_op or self.view.version != before["view_version"]
                                     or self.graph is not g):
                self._refresh_live()
        return ok

    AUTO_LAYOUT_MAX = 1000    # nodes: frLayout takes about 0.3 s natively at this size

    def lay_out_generated(self, n):
        """A generator's new graph: frLayout up to 3000 nodes; bigger, a random layout pulled
        toward neighbors (randomLayout(smooth=3), quick at any size) instead of a scatter."""
        if n <= 3000:
            self.ns["frLayout"]()
        else:
            self.ns["randomLayout"](smooth=3)

    def _lay_out_new_graph(self):
        """A console cell loaded or generated a graph without coordinates: lay it out if it's
        small, else offer to (a link that runs the layout)."""
        from .model import unplaced
        if not unplaced(self.graph):
            return
        from .outformats import run_link
        old, sys.stdout = sys.stdout, _Writer(self)
        try:
            if len(self.graph._nodes) <= self.AUTO_LAYOUT_MAX:
                self._run("frLayout()", False, "<auto layout>")
                self.say("the new graph had no positions: laid out with frLayout()")
            else:
                self._run("randomLayout(smooth=3)", False, "<auto layout>")
                self.say("the new graph had no positions: placed at random, pulled toward neighbors; ",
                         run_link("lay it out", "forceAtlasGLayout()"),
                         " (ForceAtlas G, made for large graphs), or pick one from the Layout menu")
        finally:
            sys.stdout = old

    FREE_OFFER_ELEMENTS = 50_000     # nodes + edges of the graph a load replaced (kept for undo)
    FREE_OFFER_HEAP = 1_500_000_000  # bytes of browser memory Python has taken (tabs get 2-4 GB)

    def _offer_free_memory(self, nodes_before, edges_before):
        """After a load: when undo is keeping a big graph from before it, or Python's memory
        in the browser is large, offer freeMemory() as a link."""
        try:
            import pyodide_js                       # the browser: how big Python's memory has grown
            heap = int(pyodide_js._module.HEAPU8.length)
        except Exception:
            heap = 0
        big = nodes_before + edges_before >= self.FREE_OFFER_ELEMENTS
        if big or (heap >= self.FREE_OFFER_HEAP and (self.undo_stack or self.redo_stack)):
            from .outformats import run_link
            old, sys.stdout = sys.stdout, _Writer(self)
            try:
                what = (f"the graph before this one ({nodes_before:,} nodes, {edges_before:,} edges)" if big
                        else "earlier steps")
                size = f"; Python is using {heap / 1e9:.1f} GB" if heap else ""
                self.say(f"undo is keeping {what}{size}: ", run_link("free it", "freeMemory()"),
                         " (undo starts again from here)")
            finally:
                sys.stdout = old

    def _mark_derived(self, g, fields_before, source):
        """Fields a command made in this run are calculated (tooltips list them after the data).
        Not when the run loaded a graph (its fields are data), nor ones added by name in the code."""
        if self.graph is not g or g.source != fields_before[2]:
            return
        for schema, old in ((g.node_schema, fields_before[0]), (g.edge_schema, fields_before[1])):
            for name in set(schema) - old:
                if not re.search(rf"""add(Node|Edge)Field\(\s*['"]{re.escape(name)}['"]""", source):
                    schema[name].derived = True

    def _run(self, source, interactive, filename):
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = _Writer(self)
        ok, untagged = True, self.emit
        try:
            names, imports = set(), set()
            # the console's ring follows the running line: markers only in a console cell's own code
            ring = self._run_depth <= 1 and interactive and self.running_cell is not None
            code = compiler.compile_gython(source, is_protected=self.is_protected,
                                           interactive=interactive, filename=filename, names=names,
                                           imports=imports, markers=ring)
            self._take_over(imports)
            self._code_names = names          # switching graphs mid-run prepares them again
            self._prepare_fields(names)
            if "alt" not in self.ns and _ALT_USE.search(source):
                from . import vlcharts
                vlcharts.ensure_alt(self)
            if self._run_depth <= 1:         # the outer run sets the clock; nested runs share it
                limit = getattr(self, "time_limit", 0)
                DEADLINE[0] = (time.monotonic() + limit, limit) if limit else None
                QUIET[0] = 0
                NOTES.clear()
            if ring:
                progress_start(self.emit)
                g = self.graph
                self.emit({"type": "cellStart", "n": len(g._nodes), "m": len(g._edges),
                           "igraph": bool(igr.ENABLED[0] and "igraph" in sys.modules)})

                def tagged(m):          # output says which top-level line made it (the console's line labels)
                    if _AT["top"] is not None and (m.get("type") in ("out", "text", "error") or m.get("inline")):
                        m["at"] = _AT["top"]
                    untagged(m)
                self.emit = tagged
            exec(code, self.ns)
            if self.log_lines is not None and interactive:
                self.log_lines.append(compiler.as_script(ai_redact(getattr(self, "_recorded", source))))
        except SyntaxError as e:
            ok = False
            self.emit(self._error_message(e, _format_syntax_error(e), filename, source=source))
        except BaseException as e:  # noqa: BLE001 - includes KeyboardInterrupt from interrupts
            ok = False
            self._stopped = isinstance(e, KeyboardInterrupt)
            self.emit(self._error_message(e, _format_exception(e), filename))
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            self.emit = untagged
            if self._run_depth <= 1:
                DEADLINE[0] = None
                progress_start(None)
            self._restore_system()
            if self._run_depth <= 1:
                try:
                    self.view.refresh_hull_groups() # encircleBy shapes follow their field
                    self.view.refresh_legends()     # legendFor legends follow the colors
                except Exception:   # noqa: BLE001 - a stale legend must never break a command
                    pass
                if any(h._query for h in self.view.hulls.values()):
                    self.view.dirty = True          # live hulls re-run their queries (any field may have changed)
            self.flush()
        return ok

    # ---- the live cell: the last console cell, edited in place ------------------
    def _live_cell(self, cell):
        lv = self._live
        top = self.undo_stack[-1] if self.undo_stack else None
        if not lv or lv["cell"] != cell or self.graph is not lv["graph"] or top is not lv["top"]:
            return None
        return lv

    def live_spots(self, cell, code):
        """The values in console cell `cell` the console can offer widgets for,
        or None when that cell can't be replaced (no longer the last command, or
        re-running it would repeat something undo doesn't reverse)."""
        from . import livecell
        if not self._live_cell(cell) or not livecell.replayable(code):
            return None
        return livecell.spots(self, code)

    def replace_last(self, cell, code):
        """Undo console cell `cell` (the last command) and run `code` in its place,
        as the same cell; nothing is left on the redo list."""
        lv = self._live_cell(cell)
        if not lv:
            self.emit({"type": "error", "text": "That cell is no longer the last command: run the new version as a new cell."})
            return False
        if lv["entry"] is not None:
            self._revert(self.undo_stack.pop())
        old = lv["ns"]
        for k in [k for k in self.ns if k not in old and k not in self.system]:
            del self.ns[k]
        for k, v in old.items():
            if k not in self.system and self.ns.get(k) is not v:
                self.ns[k] = v
        def same(rec, src):   # a recorded command, maybe after its pinned `sel = ...` line
            return rec == src or (rec.startswith(("sel = (", "# warning: sel")) and rec.split("\n", 1)[-1] == src)
        if lv.get("recorded") and self.executed and same(self.executed[-1], lv["source"]):
            self.executed_cells.pop()
            if self.executed.pop() != lv["source"]:
                self._pinned_sel = None       # the pin went with it: the next use pins again
        if self.log_lines and same(self.log_lines[-1], ai_redact(lv["source"])):
            self.log_lines.pop()
        self.current_cell = cell
        ok = self.run(code)
        if not ok and self._live is None and self.graph is lv["graph"] and not self._stopped:
            # the failed version was rolled back: the cell stays replaceable, so it can be fixed in place
            top = self.undo_stack[-1] if self.undo_stack else None
            self._live = {**lv, "source": code, "entry": None, "top": top, "recorded": False}
        return ok

    def live_set_arg(self, code, at, name, value):
        """`code` with keyword `name` of the call opening at `at` set to `value`
        (code text), or removed when value is None (the `…` panel)."""
        from . import livecell
        return livecell.set_arg(self, code, at, name, value)

    # ---- undo / redo --------------------------------------------------------
    UNDO_LIMIT = 50
    UNDO_BUDGET = 3_000_000     # recorded values/ops kept across the whole stack

    def _edge_colour_hint(self, journal):
        """Setting edge colors has no visible effect while edges are drawn in
        their endpoints' colors: say so (once per command)."""
        mode = getattr(self.view, "edge_color", "original")
        if mode == "original" or journal is None:
            return
        if any(name == "color" and isinstance(elem, Edge) for elem, name, _old in journal.values.values()) or \
                any(op[0] == "add" and isinstance(op[1], Edge) and "color" in op[1]._vals for op in journal.ops):
            self.emit({"type": "text", "text": f"note: edges are drawn in their nodes' colors (setEdgeColorMode(\"{mode}\")), "
                                               f"so their own color doesn't show; setEdgeColorMode(\"original\") shows it\n"})

    def _undo_snapshot(self):
        g = self.graph
        return {"view": self.view.capture(), "view_version": self.view.version,
                "states": dict(g.states),
                "ranges": {k: list(v) for k, v in g.ranges.items()}}

    def _record_undo(self, label, journal, before, cell=None):
        g = self.graph
        entry = {"label": label, "journal": journal, "cell": cell}
        if self.view.version != before["view_version"]:
            entry["view"] = before["view"]
        if g.states != before["states"]:
            entry["states"] = before["states"]
        if {k: list(v) for k, v in g.ranges.items()} != before["ranges"]:
            entry["ranges"] = before["ranges"]
        if not journal and len(entry) == 3:
            return                      # nothing changed (a query, print, help, ...)
        self.undo_stack.append(entry)
        self.redo_stack.clear()
        if cell is not None and journal:
            self._note_provenance(cell, label, journal)
        total = sum(e["journal"].size() for e in self.undo_stack)
        while self.undo_stack and (len(self.undo_stack) > self.UNDO_LIMIT or total > self.UNDO_BUDGET):
            total -= self.undo_stack.pop(0)["journal"].size()

    # what each cell changed -------------------------------------------------------
    _ASPECT = {"x": "position", "y": "position", "width": "size", "height": "size", "size": "size",
               "labelvisible": "label", "labelcolor": "label", "labelsize": "label", "labelpos": "label", "labelrotation": "label",
               "strokecolor": "border", "strokewidth": "border", "linestyle": "line style", "arrowhead": "arrowheads", "arc": "edge curves",
               "edgemark": "edge marks", "markat": "edge marks", "marksize": "edge marks", "markcolor": "edge marks"}
    PROVENANCE_CAP = 50000

    def _note_provenance(self, cell, code, journal):
        lines = [ln for ln in ai_redact(str(code)).strip().splitlines() if ln.strip()]
        first = lines[0] if lines else ""
        self.cell_code[cell] = first[:70] + (" …" if len(first) > 70 or len(lines) > 1 else "")
        touched = {}
        for elem, name, _old in journal.values.values():
            if not isinstance(elem, (Node, Edge)):
                continue
            key = ("n" if isinstance(elem, Node) else "e", elem._id)
            aspect = self._ASPECT.get(name, name)
            if isinstance(elem, Edge) and name == "width":
                aspect = "width"
            touched.setdefault(key, set()).add(aspect)
        for op in journal.ops:
            if op[0] == "add" and isinstance(op[1], (Node, Edge)):
                key = ("n" if isinstance(op[1], Node) else "e", op[1]._id)
                touched.setdefault(key, set()).add("added")
        for key, aspects in touched.items():
            if "added" in aspects:
                aspects = {"added"}          # a new element: its fields came with it
            rec = self.provenance.setdefault(key, {})
            for a in aspects:
                rec[a] = cell
        self.cell_items[cell] = list(touched)[:self.PROVENANCE_CAP]

    def cell_changes(self, cell):
        """The elements a console cell changed (hover its number to see them)."""
        return [list(k) for k in self.cell_items.get(cell, [])]

    def _forget_cell(self, cell):
        """After undo: what that cell did is gone."""
        for key in self.cell_items.pop(cell, []):
            rec = self.provenance.get(key)
            if rec:
                for a in [a for a, c in rec.items() if c == cell]:
                    del rec[a]

    def _roll_back(self, journal, before, ns_before):
        """A command failed: put back everything it changed (the graph, the display, saved
        states and ranges, the variables it set), as if it never ran. What it printed stays."""
        g = self.graph
        if journal:
            g.revert(journal)
        if self.view.version != before["view_version"]:
            self.view.restore(before["view"])
        g.states.clear()
        g.states.update(before["states"])
        g.ranges.clear()
        g.ranges.update(before["ranges"])
        for k in [k for k in self.ns if k not in ns_before and k not in self.system]:
            del self.ns[k]
        for k, v in ns_before.items():
            if k not in self.system and self.ns.get(k) is not v:
                self.ns[k] = v
        self.flush()

    def _ui_snapshot(self):
        gui = self.gui
        return {"docked": set(gui.docked), "events": dict(gui.events._handlers), "timers": set(gui.timers),
                "bound": set(gui.bound), "bound_charts": set(gui.bound_charts)}

    def _roll_back_ui(self, before, charts):
        """What a failed cell set up on screen goes too: panels it docked, charts it opened,
        timers it started, live labels it bound and the graph events it set."""
        gui = self.gui
        for pid in [p for p in gui.docked if p not in before["docked"]]:
            gui.docked.discard(pid)
            self.emit({"type": "ui", "op": "close", "id": pid})
        for cid in dict.fromkeys(charts):
            self.chart_recipes.pop(cid, None)
            self.live_charts.discard(cid)
            self.emit({"type": "ui", "op": "close", "id": cid})
        for tid in [t for t in gui.timers if t not in before["timers"]]:
            gui.timers[tid].stop()
        for k in ("bound", "bound_charts"):
            for wid in [w for w in getattr(gui, k) if w not in before[k]]:
                del getattr(gui, k)[wid]
        if gui.events._handlers != before["events"]:
            gui.events._handlers.clear()
            gui.events._handlers.update(before["events"])
            gui.emit_events()
        self.flush()

    def _revert(self, entry):
        g = self.graph
        inv = {"label": entry["label"], "journal": g.revert(entry["journal"]), "cell": entry.get("cell")}
        if entry.get("cell") is not None:
            self._forget_cell(entry["cell"])
        if "view" in entry:
            inv["view"] = self.view.capture()
            self.view.restore(entry["view"])
        if "states" in entry:
            inv["states"] = dict(g.states)
            g.states.clear()
            g.states.update(entry["states"])
        if "ranges" in entry:
            inv["ranges"] = {k: list(v) for k, v in g.ranges.items()}
            g.ranges.clear()
            g.ranges.update(entry["ranges"])
        return inv

    def undo(self):
        """Reverse the most recent command that changed the graph or display."""
        self._history_op = True
        if not self.undo_stack:
            print("nothing to undo")
            return
        print(f"undid: {_first_line(self._step(back=True)['label'])}")

    def redo(self):
        """Re-apply the last command undone with undo()."""
        self._history_op = True
        if not self.redo_stack:
            print("nothing to redo")
            return
        print(f"redid: {_first_line(self._step(back=False)['label'])}")

    def _step(self, back):
        """One undo (back) or redo step; returns the entry it reversed."""
        src, dst = (self.undo_stack, self.redo_stack) if back else (self.redo_stack, self.undo_stack)
        entry = src.pop()
        dst.append(self._revert(entry))
        if entry.get("cell") is not None:
            self.emit({"type": "undone", "cell": entry["cell"], "undone": back})
        return entry

    # ---- the history scrubber ------------------------------------------------
    MAX_STEP_ITEMS = 5000

    @staticmethod
    def _journal_items(journal):
        """The nodes and edges a recorded step touched (changed, added or removed)."""
        seen = {}
        for elem, _name, _old in journal.values.values():
            if isinstance(elem, (Node, Edge)):
                seen[("n" if isinstance(elem, Node) else "e", elem._id)] = None
        for op in journal.ops:
            if op[0] in ("add", "rem") and isinstance(op[1], (Node, Edge)):
                seen[("n" if isinstance(op[1], Node) else "e", op[1]._id)] = None
        return list(seen)

    def history_steps(self):
        """The undo history for the scrubber: every recorded step, oldest first
        (undone ones after `at`), with the elements each touched."""
        def info(entry, done):
            items = self._journal_items(entry["journal"])
            what = []
            if "view" in entry:
                what.append("display")
            if "states" in entry:
                what.append("states")
            return {"label": _first_line(entry["label"])[:90], "cell": entry.get("cell"), "done": done,
                    "count": len(items), "also": what}
        steps = [info(e, True) for e in self.undo_stack] + [info(e, False) for e in reversed(self.redo_stack)]
        return {"steps": steps, "at": len(self.undo_stack), "gid": self.graph_gen}

    def history_items(self, i):
        """The elements step i (as listed by history_steps) touched."""
        steps = self.undo_stack + self.redo_stack[::-1]
        if not 0 <= i < len(steps):
            return []
        return [list(k) for k in self._journal_items(steps[i]["journal"])[:self.MAX_STEP_ITEMS]]

    def history_goto(self, at):
        """Undo or redo until `at` steps are applied (the scrubber); quietly,
        then redraw. Returns the new position."""
        at = max(0, min(int(at), len(self.undo_stack) + len(self.redo_stack)))
        while len(self.undo_stack) > at:
            self._step(back=True)
        while len(self.undo_stack) < at:
            self._step(back=False)
        try:
            self.view.refresh_legends()
        except Exception:   # noqa: BLE001 - a stale legend must never break the scrubber
            pass
        self.flush()
        self._refresh_live()
        return at

    def forget_cell(self, cell):
        """A cell deleted from the console: its commands leave history() and saveHistory()."""
        keep = [i for i, c in enumerate(self.executed_cells) if c != cell]
        self.executed = [self.executed[i] for i in keep]
        self.executed_cells = [self.executed_cells[i] for i in keep]

    def history(self):
        """Every command run in this session, in order (including Run again)."""
        for i, src in enumerate(self.executed, 1):
            lines = ai_redact(src).splitlines() or [""]
            print(f"[{i}] {lines[0]}")
            for line in lines[1:]:
                print(" " * (len(str(i)) + 3) + line)

    def hold_nodes(self, pos, done):
        """Nodes being dragged ([id, x, y, ...]) while a continuous layout runs: it
        treats them as fixed there. On release (done) their final positions are
        written straight away, so the layout doesn't pull them back before the
        drop's own (recorded) cell arrives."""
        held = {int(pos[k]): (float(pos[k + 1]), float(pos[k + 2])) for k in range(0, len(pos) - 2, 3)}
        if not done:
            self.layout_hold = held
            return
        self.layout_hold = {}
        g = self.graph
        for nid, (x, y) in held.items():
            n = g.node_by_id(nid)
            if n is not None:
                n.x, n.y = x, y
        self.flush()

    _SEL_USE = re.compile(r"(?<![\w.])sel\b")

    def _pin_selection(self, source):
        """For saved history and logs: a command that uses `sel` while it holds a selection made on
        the display (which no command records) is preceded once by `sel = (...)`, the items it
        held, so the script does the same when replayed. Items that can't be named get a warning."""
        cur = self.ns.get("sel")
        if cur is None or cur is not getattr(self, "_display_sel", None) or cur is getattr(self, "_pinned_sel", None) \
                or not self._SEL_USE.search(source):
            return ""
        self._pinned_sel = cur
        from .outformats import node_code
        parts = []
        for x in cur:
            if isinstance(x, Node):
                parts.append(node_code(self, x))
            elif isinstance(x, Edge):
                twins = sum(1 for e in x._n1._inc.values() if {e._n1, e._n2} == {x._n1, x._n2})
                if twins > 1:     # parallel edges: (a - b) can't say which
                    return "# warning: sel was a selection made on the display that a script can't repeat; results may differ\n"
                parts.append(f"({node_code(self, x._n1)} {'->' if x._directed else '-'} {node_code(self, x._n2)})")
        return f"sel = ({', '.join(parts)}{',' if len(parts) == 1 else ''})  # the selection on the display\n"

    def set_selection(self, ids, edge_ids=()):
        """The display's selection (box/lasso/shift-click) as the variable `sel`:
        its nodes, then any edges selected in Edit mode."""
        g = self.graph
        items = [n for n in map(g.node_by_id, ids) if n is not None]
        items += [e for e in map(g.edge_by_id, edge_ids) if e is not None]
        self.ns["sel"] = self._display_sel = GSet(items, "selection")
        hook = getattr(self, "select_hook", None)
        if hook is not None:
            hook()                            # onSelect(): put back the last highlight, run the new one
        if self.gui.bound or self.gui.bound_charts:
            self.gui.refresh_bound()          # live labels that show the selection
        return len(self.ns["sel"])

    def _prepare_fields(self, names):
        """Compute fields such as pagerank or closeness that the code names but
        that have not been used yet, so `resize(pagerank, 5, 20)` just works."""
        g = self.graph
        for name in names:
            if name in self.ns or name in g.node_schema or name in g.edge_schema:
                continue
            for kind in (NODE, EDGE):
                if (kind, name) in g.lazy_fields:
                    g._lazy_field(kind, name)
                    break

    # ---- introspection for the console ----------------------------------------------
    def completions(self, text):
        """Tab completion for the identifier (or dotted path) ending `text`.
        Inside a call it also offers the function's keyword names (`palette=`)
        and, after `palette=` or an opening quote, the values in self.choices."""
        call = _call_context(text)
        terms = self._formula_completions(text, call)
        if terms is not None:
            return terms
        from . import channels
        if call and re.search(r">>\s*(?:Node\.|Edge\.)?" + re.escape(call[0]) + r"$", text[:text.rfind(call[0] + "(") + len(call[0])]):
            ch = channels.as_channel(self.ns.get(call[0])) or channels.as_channel(getattr(self.ns.get("Node"), call[0], None))
            if ch is not None and not isinstance(ch, channels._NotChannel):
                return self._channel_completions(ch.name, call[1], text)
        if not call:
            m = re.search(r">>\s*([A-Za-z_]\w*)?$", text)
            if m:           # after >>: the channels and formats first
                part = m.group(1) or ""
                chans = ["color", "size", "shape", "width", "labelsize", "legend"]
                first = [n for n in chans + sorted(getattr(self, "out_formats", {})) if n.startswith(part)]
                rest = [i for i in self._names(text)["items"] if i not in first] if part else []
                return {"prefix": part, "items": first + rest}
        if call:
            fn = self.ns.get(call[0])
            arg = call[1]
            m = re.match(r"\s*(?:([A-Za-z_]\w*)\s*=(?!=)\s*)?((['\"]?)([\w\-]*))$", arg)
            if m and (m.group(1) or m.group(3)):
                param = m.group(1) or _positional_name(fn, call[2])
                vals = self._choices(call[0], param)
                if vals is not None:
                    q = m.group(3) or '"'
                    part = m.group(4)
                    return {"prefix": m.group(2), "items": [f"{q}{v}{q}" for v in vals if str(v).startswith(part)][:200]}
            out = self._names(text)
            m = re.match(r"\s*([A-Za-z_]\w*)$", arg)
            if m and callable(fn):
                given = set(re.findall(r"[(,]\s*([A-Za-z_]\w*)\s*=(?!=)", text[text.rfind(call[0] + "("):]))
                kws = [k + "=" for k in _keywords(fn) if k.startswith(m.group(1)) and k not in given]
                out["items"] = kws + [i for i in out["items"] if i + "=" not in kws]
            return out
        return self._names(text)

    def _formula_completions(self, text, call):
        """Inside a model call (docs/MODEL_DSL_PLAN.md): term names in term position;
        node fields, then the term's options, inside a term's parentheses. None elsewhere."""
        from .formula import FORMULA_COMMANDS, names, term_wrappers
        from .ergm import term_options

        def kind_of(c):          # the formula kind of argument c, or None
            if not c:
                return None
            spec = FORMULA_COMMANDS.get(c[0])
            if spec is None:
                return None
            kw = re.match(r"\s*([A-Za-z_]\w*)\s*=(?!=)", c[1])
            if kw:
                return spec.get(kw.group(1), (None, None))[1]
            return next((k for pos, k in spec.values() if pos == c[2]), None)

        def outer(c):
            return _call_context(text[:c[3]])

        chain, c = [], call
        while c and c[0] not in FORMULA_COMMANDS and len(chain) < 4:
            chain.append(c)
            c = outer(c)
        kind = kind_of(c)
        if kind is None:
            return None
        # every call between the model command and the cursor must be a wrapper (offset, B, Dyads)
        if any(x[0] not in term_wrappers(kind) and x[0] not in term_wrappers("terms") for x in chain[1:]):
            return None
        word = re.search(r"([A-Za-z_]\w*)?$", text).group(1) or ""
        if chain and chain[0][0] in names(kind) and (chain[0][0] not in term_wrappers(kind) or
                                                     (chain[0][0], chain[0][2]) == ("Behaviour", 0)):
            term, arg = chain[0][0], chain[0][1]
            if re.match(r"\s*[A-Za-z_]\w*\s*=(?!=)", arg) or not re.match(r"\s*[A-Za-z_]*$", arg):
                return None                       # after diff= or inside arithmetic: ordinary completion
            g = self.graph
            schemas = [g.node_schema] + ([g.edge_schema] if term in ("edgecov", "dyadcov", "fixallbut") else [])
            fields = sorted(n for sch in schemas for n, f in sch.items() if n.startswith(word) and not f.visual)
            opts = [o + "=" for o in term_options(term, kind) if o.startswith(word)]
            if chain[0][2]:                       # past the first argument: options first
                fields, opts = opts, fields
            rest = [i for i in self._names(text)["items"] if i not in fields]
            return {"prefix": word, "items": list(dict.fromkeys(fields + opts + rest))[:200]}
        if chain and chain[0][0] in term_wrappers(kind):
            kind = "saom" if kind == "saom" else "terms"
        tail = (chain[0] if chain else c)[1]
        if not re.search(r"(?:^|[+\-(~=,])\s*[A-Za-z_]*$", tail):
            return None
        found = [n for n in names(kind) if n.startswith(word)]
        return {"prefix": word, "items": found + [i for i in self._names(text)["items"] if i not in found][:200]}

    def _channel_completions(self, ch, arg, text):
        """Inside size(…), color(…) after >>: that channel's options, and their values."""
        from . import channels
        m = re.match(r"\s*(?:([A-Za-z_]\w*)\s*=(?!=)\s*)?((['\"]?)([\w\-]*))$", arg)
        cmd = channels.COMMANDS.get(ch) or channels.BY_COMMAND.get(ch)
        if m and m.group(1):
            vals = self._choices(cmd, m.group(1))
            if vals is not None:
                q, part = m.group(3) or '"', m.group(4)
                return {"prefix": m.group(2), "items": [f"{q}{v}{q}" for v in vals if str(v).startswith(part)][:200]}
            if m.group(1) == "legend":
                return {"prefix": m.group(2), "items": [v for v in ("true", "false") if v.startswith(m.group(4))]}
        out = self._names(text)
        w = re.match(r"\s*([A-Za-z_]\w*)$", arg)
        if w:
            given = set(re.findall(r"[(,]\s*([A-Za-z_]\w*)\s*=(?!=)", text[text.rfind("("):]))
            opts = channels.OPTIONS.get(ch)
            if opts is None:             # hull, border, ...: one command each, so its own settings (bar the field)
                try:
                    opts = [k for k, v in list(inspect.signature(self.ns[cmd]).parameters.items())[1:]
                            if v.kind not in (v.VAR_POSITIONAL, v.VAR_KEYWORD)]
                except (KeyError, TypeError, ValueError):
                    opts = []
            kws = [k + "=" for k in (*opts, "legend", "title") if k.startswith(w.group(1)) and k not in given]
            out["items"] = kws + [i for i in out["items"] if i + "=" not in kws]
        return out

    def _choices(self, func, param):
        if not param:
            return None
        vals = self.choices.get(f"{func}.{param}", self.choices.get(param))
        if callable(vals):
            vals = vals()
        return list(vals) if vals is not None else None

    def _names(self, text):
        import builtins
        import re
        m = re.search(r"([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*)?\.?$", text)
        token = m.group(0) if m else ""
        if "." in token:
            path, prefix = token.rsplit(".", 1)
            obj = self._resolve_path(path)
            if obj is _MISSING:
                return {"prefix": prefix, "items": []}
            try:
                names = dir(obj)
            except Exception:  # noqa: BLE001
                names = []
            if isinstance(obj, GSet) and obj:
                try:
                    names = sorted(set(names) | set(dir(obj[0])))
                except Exception:  # noqa: BLE001
                    pass
        else:
            prefix = token
            names = set(self.ns) | set(dir(builtins)) | set(keyword.kwlist)
        items = sorted(n for n in names if n.startswith(prefix) and not n.startswith("__")
                       and (prefix.startswith("_") or not n.startswith("_")))
        if len(prefix) >= 3 and "." not in token:
            # then names with it as a later word: "layout" finds frLayout, gemLayout ...; "clusters" every clustering
            low, have = prefix.lower(), set(items)
            items += sorted(n for n in names if n not in have and not n.startswith("_")
                            and any(w.lower().startswith(low) for w in re.findall(r"[A-Z][a-z0-9]*", n[1:])))
        return {"prefix": prefix, "items": items[:200]}

    def _resolve_path(self, path):
        import builtins
        parts = path.split(".")
        obj = self.ns.get(parts[0], getattr(builtins, parts[0], _MISSING))
        for p in parts[1:]:
            if obj is _MISSING:
                break
            # never trigger lazy computations (e.g. betweenness) from completion
            if isinstance(obj, (Node, Edge)):
                return _MISSING
            obj = getattr(obj, p, _MISSING)
        return obj

    def _error_message(self, e, text, filename="<console>", source=None):
        """An error for the console: the full text, a one-line summary (with a
        "did you mean" suggestion when a name is misspelt) and the line of the
        cell it happened on; for a syntax error, also where on that line (col,
        end: 0-based, in the code as typed) and a plain-language explanation."""
        line = None
        col = end = None
        if isinstance(e, SyntaxError):
            line = e.lineno
            col, end, plain = _syntax_where(e, source)
            summary = f"{'Syntax error' if type(e) is SyntaxError else 'Error'}: {plain}"
        elif isinstance(e, TimeLimitReached):
            summary = f"Stopped: {e}"
        elif isinstance(e, KeyboardInterrupt):
            summary = "Interrupted"
        else:
            tb = e.__traceback__
            while tb is not None:
                if tb.tb_frame.f_code.co_filename == filename:
                    line = tb.tb_lineno
                tb = tb.tb_next
            summary = _plain_error(e)
            hint = self._suggest(e)
            if hint and "did you mean" not in summary.lower():
                summary += f" — did you mean {hint}?"
        msg = {"type": "error", "text": text, "summary": summary}
        if isinstance(e, FileNotFoundError) and e.filename and not getattr(e, "plain", False):
            msg["missing"] = str(e.filename)   # the browser app offers to upload it
            msg["summary"] = f"No file named '{e.filename}'"
        if line:
            msg["line"] = line
            if col is not None:
                msg["col"], msg["end"] = col, end
        try:
            segs = self._link_text(summary, e)
        except Exception:   # noqa: BLE001 - linking must never hide the error itself
            segs = None
        if segs:
            msg["segs"], msg["gid"] = segs, self.graph_gen
        return msg

    # a quoted name, an edge written a-b or a->b, or a plain name
    _LINK_TOKEN = re.compile(r"""'([^'\n]{1,80})'|"([^"\n]{1,80})"|\b([A-Za-z_]\w*)(?:(->|-)([A-Za-z_]\w*))?\b""")
    MAX_ERROR_LINKS = 40

    def _link_text(self, text, e=None):
        """The text with the nodes and edges it names made into links (hover
        highlights them; click selects), or None when it names none. A name
        links when it is quoted and is a node's name, when it is a variable
        holding that node (v1), or when the exception carries the element."""
        g = self.graph
        carried = {}
        for a in getattr(e, "args", ()) or ():
            for x in (a if isinstance(a, (list, tuple, set, frozenset, GSet)) else [a]):
                if isinstance(x, Node):
                    carried[x._name] = x
                elif isinstance(x, Edge):
                    carried[repr(x)] = x

        def node(name, quoted):
            el = carried.get(name)
            if isinstance(el, Node):
                return el
            if quoted:
                return g._nodes.get(name)
            v = self.ns.get(name)
            return v if isinstance(v, Node) and v._name == name else None

        def alive(el):
            if isinstance(el, Node):
                return g._nodes.get(el._name) is el
            return el is not None and alive(el._n1) and alive(el._n2) and \
                any(x is el for x in el._n1._inc.values())

        def edge(a, arrow, b):
            el = carried.get(f"{a}{arrow}{b}")
            if isinstance(el, Edge):
                return el
            na, nb = g._nodes.get(a), g._nodes.get(b)
            if na is None or nb is None:
                return None
            for x in na._inc.values():
                if x.opposite(na) is nb and (arrow == "-") != x._directed:
                    if arrow == "-" or x._n1 is na:
                        return x
            return None

        segs, pos, links = [], 0, 0
        for m in self._LINK_TOKEN.finditer(text):
            if links >= self.MAX_ERROR_LINKS:
                break
            quoted = m.group(1) or m.group(2)
            el = None
            if quoted is not None:
                el = node(quoted, True)
                if el is None and quoted in carried:
                    el = carried[quoted]
            elif m.group(4):
                el = edge(m.group(3), m.group(4), m.group(5))
            else:
                el = node(m.group(3), False)
            if el is None or not alive(el):
                continue
            if m.start() > pos:
                segs.append(text[pos:m.start()])
            seg = {"n": el._id, "t": el._name} if isinstance(el, Node) else edge_seg(el)
            if quoted is not None:
                q = text[m.start()]
                segs += [q, seg, q]
            else:
                segs.append(seg)
            pos = m.end()
            links += 1
        if not links:
            return None
        if pos < len(text):
            segs.append(text[pos:])
        return segs

    def _ginv(self, v):
        """``~s``: on a set of nodes (or edges), or a query shown in a format, the others
        (as ``not s``); on anything else, Python's ~."""
        from .outformats import Formatted
        return self._gnot(v) if isinstance(v, (GSet, Formatted)) else ~v

    def _gnot(self, v):
        """``not s`` used as a value: on a set of nodes (or edges), the others."""
        from .outformats import Formatted
        if isinstance(v, Formatted):           # not (q >> summary): the others, in that format
            return Formatted(self._gnot(v.value), v.fmt)
        if not isinstance(v, GSet):
            return not v
        items = list(v)
        g = items[0]._g if items and isinstance(items[0], (Node, Edge)) else self.graph
        every = g._edges_list() if items and isinstance(items[0], Edge) else g._nodes_list()
        keep = set(map(id, items))
        ann = getattr(v, "annotation", None)
        return GSet((x for x in every if id(x) not in keep), annotation=f"not ({ann})" if ann else None)

    def _suggest(self, e):
        import difflib
        name, pool = None, []
        g = self.graph
        if isinstance(e, NameError):
            name = getattr(e, "name", None)
            pool = list(self.ns) + list(g.node_schema) + list(g.edge_schema)
        elif isinstance(e, AttributeError):
            name = getattr(e, "name", None)
            m = None
            if name is None:
                import re
                m = re.search(r"no (?:field|attribute) '(\w+)'", str(e))
                name = m.group(1) if m else None
            obj = getattr(e, "obj", None)
            # a node suggests node fields, an edge edge fields
            on_node = isinstance(obj, Node) or str(e).startswith("node '")
            on_edge = isinstance(obj, Edge) or str(e).startswith("edge ")
            pool = list(g.node_schema) * (not on_edge) + list(g.edge_schema) * (not on_node)
            if obj is not None and not isinstance(obj, (Node, Edge, GSet)):
                try:
                    pool = [n for n in dir(obj) if not n.startswith("_")]
                except Exception:  # noqa: BLE001
                    pool = []
        if not name:
            return None
        if name in _NAME_HINTS:
            return f"'{_NAME_HINTS[name]}'"
        if isinstance(e, AttributeError) and "'NoneType'" in str(e):
            return None                   # the object is missing, not misspelt (e.g. no such node)
        close = difflib.get_close_matches(name, [p for p in pool if not p.startswith("_") and p != name],
                                          n=1, cutoff=0.75)
        if close:
            return f"'{close[0]}'"
        if isinstance(e, NameError) and len(name) >= 4:   # louvain → louvainClusters: a command that starts with it
            low = name.lower()
            starts = sorted((k for k, v in self.ns.items() if callable(v) and not k.startswith("_")
                             and k.lower().startswith(low) and k != name), key=lambda k: (not k.endswith("Clusters"), len(k)))
            if starts:
                return f"'{starts[0]}()'"
        return None

    def help_index(self):
        """Commands (name, signature, doc, group) and curated examples for the
        help browser and the command palette."""
        import inspect
        from . import helpdata
        titles = dict(helpdata.GROUPS)
        cmds = []
        for name, (obj, kind) in self.system.items():
            if kind != "command" or not callable(obj) or name.startswith("_"):
                continue
            try:
                sig = str(inspect.signature(obj))
            except (TypeError, ValueError):
                sig = "(...)"
            key = helpdata.group_of(name, obj)
            cmds.append({"name": name, "sig": f"{name}{sig}", "doc": inspect.getdoc(obj) or "",
                         "group": titles[key]})
        cmds.sort(key=lambda c: c["name"].lower())
        return {"commands": cmds, "groups": [t for _k, t in helpdata.GROUPS],
                "examples": helpdata.examples()}

    def workspace(self):
        """User variables (name, type, short value, linked elements) plus saved
        states and styles, for the Variables panel."""
        import types
        out = []
        hidden = set(runtime.HELPERS) | {"__name__", "__builtins__", "__display__", "__display_attr__", "__gnot__", "__ginv__", "__gfstr__", "__at__", "__quiet__", "_", "print", "__result__"}
        for name, v in self.ns.items():
            if name in hidden or name.startswith("__") or name in self.system:
                continue
            if name != "sel" and self._baseline.get(name) == id(v):
                continue
            if isinstance(v, types.ModuleType):
                continue
            rec = {"name": name, "type": type(v).__name__}
            items = []
            if isinstance(v, (Node, Edge)):
                items = [v]
                rec["value"] = repr(v) if isinstance(v, Edge) else v._name
            elif isinstance(v, (GSet, list, tuple, set)) and _contains_elements(v):
                flat = [x for x in _flatten(v) if isinstance(x, (Node, Edge))]
                items = flat
                nn = sum(isinstance(x, Node) for x in flat)
                parts = [f"{nn} node{'s' * (nn != 1)}" if nn else "", f"{len(flat) - nn} edge{'s' * (len(flat) - nn != 1)}" if len(flat) > nn else ""]
                rec["value"] = ", ".join(p for p in parts if p)
            elif callable(v):
                rec["type"] = "function"
                rec["value"] = ""
            else:
                try:
                    r = repr(v)
                except Exception:  # noqa: BLE001
                    r = "?"
                rec["value"] = r if len(r) <= 80 else r[:77] + "..."
            if items:
                rec["items"] = [["n" if isinstance(x, Node) else "e", x._id] for x in items[:2000]]
            out.append(rec)
        out.sort(key=lambda r: (r["type"] == "function", r["name"].lower()))
        keys = [k for k in self.graph.states if not str(k).startswith("slide:")]
        return {"vars": out, "states": [str(k) for k in keys], "thumbs": [self._state_thumb(k) for k in keys],
                "styles": list(self.view.styles)}

    def _state_thumb(self, key):
        """A small picture of a saved state for the Variables panel (kept on the state: it never changes)."""
        snap = self.graph.states[key]
        tile = getattr(snap, "_thumb", None)
        if tile is None:
            from .clusterview import state_tile
            tile = state_tile(snap, key, edge_colors=True)
            del tile["nids"], tile["code"]
            step = -(-len(tile["edges"]) // 4000)     # at most ~2000 edges in a thumbnail
            tile["edges"] = [v for k in range(0, len(tile["edges"]), 2 * step) for v in tile["edges"][k:k + 2]]
            tile["ecolors"] = tile["ecolors"][::step]
            tile["nodes"] = [round(v, 1) if i % 4 < 3 else v for i, v in enumerate(tile["nodes"])]
            snap._thumb = tile
        return tile

    def panel_data(self, what, kind="n", ids=None):
        """Data for the page's panels: "table" rows, "fields" summaries or "workspace"."""
        from . import styles
        if what == "about":
            from . import provenance
            return provenance.about(self)
        if what == "suggest":
            return self.suggestions()
        if what == "summary":
            from . import assistant
            return assistant.summary(self)
        if what == "workspace":
            return self.workspace()
        if what == "fileUses":                     # a dropped file: what it could be (kind: its path)
            from .fileuses import uses
            return uses(self, kind)
        if what == "rowPreview":                   # hovering a bestX row: what it would show (kind: its key)
            return getattr(self, "row_previews", {}).get(kind)
        if what == "statePos":
            # a saved state's node positions as [id, x, y, ...] (kind: the state's name),
            # for previewing it on the display without loading it
            snap = self._state_named(kind)
            if snap is None:
                return []
            sch = self.graph.node_schema
            dx, dy = sch["x"].default, sch["y"].default
            out = []
            for n, vals in snap.nodes.items():
                out += [n._id, vals.get("x", dx), vals.get("y", dy)]
            return out
        if what == "best":                         # the menu's Pick the best … dialogs (kind: the command)
            from .best import menu_choices
            return menu_choices(self, kind)
        if what == "states":
            return [str(k) for k in getattr(self.graph, "states", {}) if not str(k).startswith("slide:")]
        if what == "stateGallery":                  # the open gallery, redrawn when the states changed since kind
            from .best import state_gallery_tiles
            sig = str([(str(k), id(v)) for k, v in self.graph.states.items()])
            if sig == kind:
                return {"sig": sig}
            return {"sig": sig, "tiles": state_gallery_tiles(self.graph, **getattr(self, "state_gallery", {}))}
        if what == "stateScene":
            # a saved state as scene records (sideBySide draws it beside the live graph)
            snap = self._state_named(kind)
            return None if snap is None else self.state_scene(snap)
        if what == "timeline":
            from . import timeline
            return timeline.info(self.graph, kind or None)
        if what == "table":
            return styles.table_data(self.graph, kind, ids)
        if what == "hulls":                            # Edit mode's Properties, for selected shapes
            from .visuals import hull_table
            return hull_table(self.view, ids)
        return styles.field_info(self.graph, kind)

    def _state_named(self, name):
        """A saved state by the name the display knows it by (always text: state 1999 is "1999")."""
        states = getattr(self.graph, "states", {})
        return states.get(name) or next((v for k, v in states.items() if str(k) == str(name)), None)

    def color_table(self):
        """Every color name GUESS knows (the 2006 names and the CSS ones) as
        "#rrggbb", so the console can show a swatch beside a color in code."""
        return {name: "#%02x%02x%02x" % tuple(c[:3]) for name, c in colors_mod.COLORS.items()}

    def scale_table(self):
        """name -> [kind, up to 9 "#rrggbb" stops] for every color scale, so the
        console can show a palette's colors beside its name."""
        from . import scales
        out = {}
        for name in scales.SCALES:
            h = scales.get(name)._hex
            step = max(1, (len(h) - 1) / 8) if len(h) > 9 else 1
            out[name] = [scales.SCALES[name][0], [h[round(i * step)] for i in range(min(len(h), 9))]]
        return out

    def command_docs(self):
        """name -> 'signature\ndoc' for every system command (for hover help)."""
        import inspect
        out = {}
        commands = [(n, o) for n, (o, kind) in self.system.items() if kind == "command" and callable(o)]
        commands += [(n, o) for n, o in self.ns.items() if hasattr(o, "formula_args") and n not in self.system]
        for name, obj in commands:
            try:
                sig = str(inspect.signature(obj))
            except (TypeError, ValueError):
                sig = "(...)"
            out[name] = f"{name}{sig}\n{inspect.getdoc(obj) or ''}".strip()
        from . import ergm, formula
        for name, doc in ergm.TERM_DOCS.items():      # hover on a term inside a model call (console.ts)
            out[f"ergm.{name}"] = f"{doc.split(':')[0]}\nERGM term: {doc.split(': ', 1)[1]}"
        from .saom import EFFECT_DOCS
        for name, doc in EFFECT_DOCS.items():         # saom.recip: a SAOM effect (help, hover)
            out[f"saom.{name}"] = f"{doc.split(':')[0]}\nSAOM effect: {doc.split(': ', 1)[1]}"
        out["__formula_commands__"] = " ".join(formula.FORMULA_COMMANDS)
        return out

    def dispatch(self, target, name, value=None):
        """Run the Python handler for a front-end event (widget, timer, graph mouse)."""
        from .gui import call_flexibly
        if name == "menuEvent":
            from .compat import menu_handler
            fn, args = menu_handler(self, target, value)
        else:
            fn, args = self.gui.handler_for(target, name, value)
        if fn is None:
            return False
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = _Writer(self)
        gen = self.graph_gen
        try:
            call_flexibly(fn, args)
            if self.graph_gen != gen:
                self._lay_out_new_graph()      # an app's button loaded a graph: lay it out as a cell would
        except BaseException as e:  # noqa: BLE001
            self.emit({"type": "error", "text": _format_exception(e)})
            # a timer whose handler fails is stopped, so errors don't repeat forever
            t = self.gui.timers.get(target)
            if t is not None:
                t.stop()
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            self._restore_system()
            if self.gui.bound or self.gui.bound_charts:
                self.gui.refresh_bound()
            self.flush()
        return True

    def run_script(self, source, filename="<script>"):
        """Execute Gython source non-interactively in the session namespace."""
        code = compiler.compile_gython(source, is_protected=self.is_protected,
                                       interactive=False, filename=filename)
        exec(code, self.ns)

    def save_state_json(self, since=-1):
        """Serialized session for autosave (a JSON string), or None if nothing
        visible has changed since revision `since`. Returns [revision, json]."""
        import json
        from . import persist
        if self.revision == since:
            return None
        return [self.revision, json.dumps(persist.serialize(self))]

    def is_complete(self, source):
        """True if source is a complete statement (used for multi-line entry)."""
        try:
            compiler.transform(source + "\n", is_protected=None)
        except SyntaxError as e:
            msg = str(e.msg or "")
            if "unexpected EOF" in msg or "was never closed" in msg or "expected an indented block" in msg:
                return False
            return True
        lines = source.split("\n")
        if len(lines) > 1:
            return lines[-1].strip() == ""   # a blank line ends a block
        return not lines[0].rstrip().endswith(":")

    # ---- output -----------------------------------------------------------
    def _print(self, *args, sep=" ", end="\n", file=None, flush=False):
        """print(), except that nodes, edges and sets of them come out as linked
        output (hover to highlight, click to select) like displayed values."""
        import builtins
        from .outformats import Formatted, render
        from .runtime import FieldRead
        if file is None:
            args = [_name_links(a, self.graph) for a in args]
        if (file is not None or end != "\n" or not isinstance(sep, str)
                or not any(_linkable(a) or isinstance(a, (Formatted, FieldRead)) for a in args)):
            args = [a.value if isinstance(a, FieldRead) else a for a in args]
            return builtins.print(*args, sep=sep, end=end, file=file, flush=flush)
        segs = []
        for i, a in enumerate(args):
            if i:
                segs.append(sep)
            if isinstance(a, FieldRead):
                segs.append(_value_seg(a.obj, a.name, a.value, text=str(a.value)) or str(a.value))
            elif isinstance(a, LinkedStr) and a.linked:
                segs.extend(a.segs)            # printed text: no quotes
            elif isinstance(a, Formatted):
                segs.append(render(self, a.value, fmt=a.fmt))
            else:
                segs.append(render(self, a) if _linkable(a) else str(a))
        self.emit({"type": "out", "segs": segs, "gid": self.graph_gen})

    def say(self, *parts):
        """Print a line whose nodes and edges are linked (see linked()); for commands."""
        self._print(linked(*parts))

    def say_table(self, cols, rows, ann=None):
        """Print a table for a command. A cell is a value, a node or edge, or (text,
        elements) as in linked(): text that highlights those elements when pointed
        at (a count standing for the edges it counts, say)."""
        from .outformats import _cell, _table
        self.emit({"type": "out", "segs": [_table(list(map(str, cols)), [[_cell(c) for c in r] for r in rows], ann)],
                   "gid": self.graph_gen})

    def display(self, value, origin=None):
        """Show a top-level expression's value (origin: the command it came from),
        in the output format chosen for it (see outformats)."""
        from .outformats import Formatted, Passed, render
        fmt = None
        if isinstance(value, Passed):
            return                         # x >> clusterGallery: the gallery is the output
        if isinstance(value, Formatted):
            value, fmt = value.value, value.fmt
        if value is None:
            return
        if isinstance(value, runtime.EdgeFilter):
            value._dangling()              # v22 - (freq > 100): half an edge filter
        self.ns["_"] = value
        from .vlcharts import is_altair
        if is_altair(value):
            self.system["showChart"][0](value, inline=getattr(fmt, "name", None) == "inline")
            return
        shown = _name_links(value, self.graph) if fmt is None else value
        self.emit({"type": "out", "segs": [render(self, shown, origin=origin, fmt=fmt)], "gid": self.graph_gen})

    def display_attr(self, obj, name):
        """Show obj.name; a node's or edge's field value (v4.dept) is linked to
        every node (edge) with that value, so pointing at it shows them all and
        right-clicking acts on the query dept == 'dept4'."""
        from .runtime import ggetattr
        from .outformats import render
        value = ggetattr(obj, name)
        if not isinstance(obj, (Node, Edge)) or value is None:
            return self.display(value)
        self.ns["_"] = value
        self.emit({"type": "out", "segs": [render(self, value, obj=obj, attr=name)], "gid": self.graph_gen})

    # ---- render state ---------------------------------------------------------
    def node_record(self, n):
        v = n._vals
        d = self.graph.node_schema
        def val(name):
            return v.get(name, d[name].default)
        color, alpha = colors.to_rgba_int(val("color"), (100, 149, 237, 255))
        stroke = val("strokecolor")
        lc = val("labelcolor")
        return {
            "i": n._id, "name": n._name,
            "x": val("x"), "y": val("y"), "w": val("width"), "h": val("height"),
            "c": color, "a": alpha, "s": val("style"),
            "sc": colors.to_rgba_int(stroke)[0] if stroke else -1,
            **({"bw": float(val("strokewidth"))} if val("strokewidth") else {}),
            "l": val("label") if val("label") is not None else n._name,
            "lv": bool(val("labelvisible")),
            "lc": colors.to_rgba_int(lc)[0] if lc else -1,
            "v": bool(val("visible")),
            "img": self._image_key(val("image")),
            **({"lp": val("labelpos")} if val("labelpos") not in (None, "right") else {}),
            **({"ls": float(val("labelsize"))} if val("labelsize") not in (None, 1.0) else {}),
            **({"lr": math.radians(float(val("labelrotation")))} if val("labelrotation") else {}),
            **_zoom_keys(val),
            **(self._group_keys(n) if n._id in getattr(self, "groups", ()) else {}),
            **({"mx": matrix_record(self.groups[n._id])} if getattr(self, "groups", {}).get(n._id, {}).get("matrix") else {}),
            **({"gl": gl} if (gl := self._glyph(n)) else {}),
        }

    def _group_keys(self, n):
        """A collapsed group's m (2: it holds other groups, for Ungroup) and gk (how it's drawn,
        showGroupsAs; absent: a plain node)."""
        from .grouprep import spec_of
        info = self.groups[n._id]
        keys = {"m": 2 if any(x._id in self.groups for x in info["members"]) else 1}
        if not info.get("matrix") and (spec := spec_of(n)) and spec.get("kind"):
            keys["gk"] = spec["kind"]
        return keys

    def _glyph(self, n):
        """What a node is drawn with besides its shape: a collapsed group's
        representation (grouprep), else a pie (pieChart and friends)."""
        from . import grouprep
        gl = grouprep.glyph(self, n)
        if gl is not None or not getattr(self.view, "pie", None) or getattr(self, "groups", {}).get(n._id, {}).get("matrix"):
            return gl
        vals = self._pie(n)
        total = sum(vals)
        if total <= 0:
            return None                          # nothing to slice: the node as usual
        cols, marks, at = self.view.pie["colors"], [], 0.0
        for k, v in enumerate(vals):
            if v > 0:
                marks.append(grouprep.Glyph.wedge(at, at + v / total, cols[k % len(cols)]))
                at += v / total
        return {"m": marks, "s": 2}

    def _pie(self, n):
        pie = self.view.pie
        if pie["mode"] == "members":
            # showOverlaps: one slice per community the node is in (nodes in one
            # or none have all-zero slices and are drawn in their own color)
            out = [0] * len(pie["labels"])
            for k in pie["members"].get(n._name, ()):
                if 0 <= k < len(out):
                    out[k] = 1
            return out
        if pie["mode"] == "list":
            from .glyphs import slice_values
            f = self.graph.node_schema.get(pie["field"])
            vals = slice_values(f.get(n)) if f is not None else []
            k = len(pie["labels"])
            return (vals + [0.0] * k)[:k]
        if pie["mode"] == "fields":
            out = []
            schema = self.graph.node_schema
            for f in pie["fields"]:
                try:
                    v = float(schema[f].get(n) or 0) if f in schema else 0.0
                except (TypeError, ValueError):
                    v = 0.0
                out.append(max(v, 0.0) if v == v else 0.0)
            return out
        field = self.graph.node_schema.get(pie["field"])
        counts = [0] * len(pie["labels"])
        if field is None:
            return counts
        index = {v: i for i, v in enumerate(pie["values"])}
        for e in n._inc.values():
            other = e.opposite(n)
            if other is n:
                continue
            k = index.get(field.get(other), len(pie["labels"]) - 1 if len(pie["labels"]) > len(pie["values"]) else None)
            if k is not None:
                counts[k] += 1
        return counts

    def _image_key(self, source):
        """Register an image with the front end once; node records carry the key."""
        if not source:
            return None
        key = self._images.get(source)
        if key is None:
            from .visuals import image_url
            key = f"img{len(self._images) + 1}"
            self._images[source] = key
            self.emit({"type": "image", "key": key, "url": image_url(source)})
        return key

    def edge_record(self, e):
        v = e._vals
        d = self.graph.edge_schema
        def val(name):
            return v.get(name, d[name].default)
        color, alpha = colors.to_rgba_int(val("color"), (252, 216, 112, 255))
        lc = val("labelcolor")
        return {
            "i": e._id, "s": e._n1._id, "t": e._n2._id, "d": e._directed,
            "c": color, "a": alpha, "w": val("width"), "v": bool(val("visible")),
            "l": val("label") if val("label") is not None else "",
            "lv": bool(val("labelvisible")),
            "lc": colors.to_rgba_int(lc)[0] if lc else -1,
            "b": [c for p in self.graph.bends.get(e, ()) for c in p] or None,
            **({"ls": float(val("labelsize"))} if val("labelsize") not in (None, 1.0) else {}),
            **({"st": val("linestyle")} if val("linestyle") not in (None, "solid") else {}),
            **({"ah": val("arrowhead")} if val("arrowhead") not in (None, "triangle") else {}),
            **({"k": math.radians(float(val("arc")))} if val("arc") not in (None, 0, 0.0) else {}),
            **self._mark(val),
            **_zoom_keys(val),
            **self._ports(e),
        }

    @staticmethod
    def _mark(val):
        """edgemark and its settings, only when there's a mark."""
        mk = val("edgemark")
        if mk in (None, "none"):
            return {}
        out = {"mk": mk}
        if val("markat") not in (None, 0.5):
            out["mt"] = min(max(float(val("markat")), 0.0), 1.0)
        if val("marksize") not in (None, 1.0):
            out["mz"] = max(float(val("marksize")), 0.0)
        if val("markcolor"):
            out["mc"] = colors.to_rgba_int(val("markcolor"))[0]
        return out

    def _ports(self, e):
        """NodeTrix: the row/column an edge attaches to at a matrix end (pa: source, pb: target)."""
        out = {}
        for key, end in (("pa", e._n1), ("pb", e._n2)):
            info = getattr(self, "groups", {}).get(end._id)
            if info and info.get("matrix") and e._id in info["ports"]:
                out[key] = info["ports"][e._id]
        return out

    def state_scene(self, snap):
        """Records for a saved state's nodes and edges, built from its values (the
        same records as scene(); ids are the live ones, so the two can be linked)."""
        def rec(x, vals, build):
            old = x._vals
            object.__setattr__(x, "_vals", vals)          # nodes and edges guard their attributes
            try:
                return build(x)
            finally:
                object.__setattr__(x, "_vals", old)
        nodes = [rec(n, vals, self.node_record) for n, vals in snap.nodes.items()]
        edges = []
        for e, vals in snap.edges.items():
            if e._n1 in snap.nodes and e._n2 in snap.nodes:
                r = rec(e, vals, self.edge_record)
                r["b"] = None                      # bends belong to the live layout
                edges.append(r)
        return {"nodes": nodes, "edges": edges}

    def scene(self):
        if self.display_paused:
            self._scene_pending = True    # a new graph while paused: sent on resume
            return
        g = self.graph
        # a new graph was loaded: computed fields the old one was using are
        # computed again, so code that names them (pagerank, ...) still works
        dropped, g._dropped_lazy = g._dropped_lazy, set()
        for kind, name in sorted(dropped):
            schema = g.node_schema if kind == NODE else g.edge_schema
            if name not in schema:
                try:
                    f = g._lazy_field(kind, name)
                except GuessError:            # too big for this graph (ricci): left to compute on use, with its error then
                    continue
                if f is not None and g.journal is not None:
                    g.journal.ops.append(("field", schema, name, f))   # undo takes it away again
        g.reset_dirty()
        ws = getattr(self, "workspaces", None)
        self.emit({"type": "scene", "gid": self.graph_gen, "gname": ws["current"] if ws else "",
                   "nodes": [self.node_record(n) for n in g._nodes_list()],
                   "edges": [self.edge_record(e) for e in g._edges_list()]})
        self.view.dirty = True
        self._flush_overlay()

    def _flush_overlay(self):
        if self.view.dirty:
            self.revision += 1
            self.view.dirty = False
            self.emit(self.view.record())

    display_paused = False      # pauseDisplay(): no updates go to the page until it's resumed

    def pause_display(self, on=True):
        """pauseDisplay(): stop sending changes to the page (see the command)."""
        on = bool(on)
        if on == self.display_paused:
            return
        self.display_paused = on
        self.emit({"type": "displayPaused", "on": on})
        if not on:
            self._scene_pending = False
            self.scene()                  # everything that changed while paused, in one go
            if getattr(self, "_center_pending", False):
                self._center_pending = False
                self.emit({"type": "center", "nodes": [], "edges": []})    # a layout asked to fit the view

    def tick_due(self):
        """True when tick() would actually send an update now."""
        if self.display_paused:
            return False                 # layouts skip publishing intermediate positions
        return time.monotonic() - getattr(self, "_last_tick", 0.0) >= 1 / 30

    def tick(self, force=False):
        """Send pending visual changes now (at most ~30 times a second).

        Long-running commands (iterative layouts, animations) call this so the
        display updates while they run.
        """
        check_time()                     # setTimeLimit / timeLimit: long loops all tick
        if self.display_paused:
            return
        now = time.monotonic()
        if force or now - getattr(self, "_last_tick", 0.0) >= 1 / 30:
            self._last_tick = now
            self.flush()

    def flush(self):
        if self.display_paused:
            return                       # changes stay pending; resuming sends the whole graph once
        g = self.graph
        from . import zoomgroups
        g.watched = multiedges.watched(self.view.multi) | zoomgroups.watched(self.view.zoom_groups)
        if (g.dirty_edges or g.removed_edges or g.watched_changed) and g.watched:
            self.view.dirty = True          # multiEdges(order=, at=) ranks follow the edges' values
        if g.moved_nodes and self.view.routing and self.view.routing.get("live") and not self._rerouting:
            self._rerouting = True              # routeEdges(live=true): nodes moved, route their edges again
            try:
                (self._live_rebundle if self.view.routing.get("method") == "bundle" else self._live_reroute)()
            except Exception as err:  # noqa: BLE001 - a failed reroute leaves the old routes
                self.emit({"type": "error", "text": f"rerouting edges failed: {err}"})
            finally:
                self._rerouting = False
        if self.view.zoom_groups and (g.dirty_nodes or g.removed_nodes):
            self.view.dirty = True          # zoomGroups: members, colors and representations follow the nodes
        g.watched_changed = False
        if not (g.dirty_nodes or g.dirty_edges or g.removed_nodes or g.removed_edges or g.moved_nodes):
            self._flush_overlay()
            return
        # elements whose only changes are a few simple fields go as columns (ids plus one
        # list per record key), not whole records: recoloring 100k nodes sends ~1 MB, not ~20
        morph = self.pending_morph is not None
        ncol = not morph and g.node_fields <= _NODE_COLS.keys()
        ecol = not morph and g.edge_fields <= _EDGE_COLS.keys()
        full_n = g.full_nodes if ncol else g.dirty_nodes
        full_e = g.full_edges if ecol else g.dirty_edges
        nodes = [self.node_record(g._node_ids[i]) for i in sorted(g.dirty_nodes & full_n) if i in g._node_ids]
        # nodes whose only change is position: a flat [id, x, y, ...] array
        pos = []
        # (a node changed only in columns, e.g. recolored, still needs its new position)
        for i in g.moved_nodes - (g.dirty_nodes & full_n):
            n = g._node_ids.get(i)
            if n is not None:
                pos += [i, n._vals.get("x", 500.0), n._vals.get("y", 500.0)]
        edges = [self.edge_record(g._edges[i]) for i in sorted(g.dirty_edges & full_e) if i in g._edges]
        msg = {"type": "patch", "nodes": nodes, "edges": edges,
               "removedNodes": sorted(g.removed_nodes), "removedEdges": sorted(g.removed_edges)}
        if pos:
            msg["pos"] = pos
        if ncol:
            ids = sorted(i for i in g.dirty_nodes - full_n if i in g._node_ids)
            if ids:
                msg["ncols"] = _columns([g._node_ids[i] for i in ids], g.node_fields, g.node_schema, _NODE_COLS, (100, 149, 237, 255))
        if ecol:
            ids = sorted(i for i in g.dirty_edges - full_e if i in g._edges)
            if ids:
                msg["ecols"] = _columns([g._edges[i] for i in ids], g.edge_fields, g.edge_schema, _EDGE_COLS, (252, 216, 112, 255))
        if self.pending_morph:
            msg["morph"] = self.pending_morph
            self.pending_morph = None
        g.reset_dirty()
        self.revision += 1
        self.emit(msg)
        if msg["removedNodes"]:
            self.view.dirty = True   # hull membership may have changed
        self._flush_overlay()

    # ---- queries from the front end ------------------------------------------
    def describe(self, kind, ident):
        """Tooltip/info text for a node or edge id."""
        g = self.graph
        elem = g.node_by_id(ident) if kind == "n" else g.edge_by_id(ident)
        if elem is None:
            return None
        schema = g.node_schema if kind == "n" else g.edge_schema
        rows, same = [], []
        for name, f in schema.items():
            try:
                v = f.get(elem)
                rows.append([name, _short(v)])
                if v == f.default:
                    same.append(name)
            except Exception as ex:  # noqa: BLE001
                rows.append([name, f"<{type(ex).__name__}>"])
        # degree is totaldegree; an undirected graph's in and out degrees are the degree too: show it once
        if kind == "n":
            drop = {"totaldegree"} if g._n_directed else {"indegree", "outdegree", "totaldegree"}
            rows = [r for r in rows if r[0] not in drop]
            same = [x for x in same if x not in drop]
        # the data first, then what was calculated, then how it is drawn
        def rank(row):
            f = schema.get(row[0])
            if f is None or (f.visual or f.builtin) and f.compute is None:
                return 2
            return 1 if f.compute is not None or f.lazy_at is not None or f.derived else 0
        rows.sort(key=rank)
        prov = sorted(self.provenance.get((kind, ident), {}).items(), key=lambda kv: -kv[1])
        made = [[aspect, cell, self.cell_code.get(cell, "")] for aspect, cell in prov]
        # same: the fields still at their default (the tooltip leaves them out)
        return {"title": repr(elem), "rows": rows, "prov": made, "same": same}

    # ---- hovering code -------------------------------------------------------------
    _PEEK_OK = None

    def keep_preview(self, payload):
        """Keep what hovering a table row previews, for the "rowPreview" query: {"bends": [[edge id,
        [x, y, ...]], ...]}, {"pos": [node id, x, y, ...]} or {"items": [["n" | "e", id], ...]}.
        Returns its key, for a row's "_preview"."""
        store = self.__dict__.setdefault("row_previews", {})
        key = f"p{len(store)}"
        store[key] = payload
        return key

    def peek(self, expr):
        """What a name or a query in executed code means now, for hovering it:
        {title, lines, items, colors?}. Only side-effect-free expressions are
        evaluated (names, constants, comparisons, & | and or not in, tuples;
        no calls), and nothing is recorded."""
        expr = str(expr).strip()
        ok, value = self._plain_eval(expr)
        return self._peek_value(expr, value) if ok else None

    def _plain_eval(self, expr):
        """(True, value) for a side-effect-free expression (as peek allows),
        else (False, None). Prints nothing and records nothing."""
        import ast
        if not expr or len(expr) > 400 or compiler.edits_graph(expr):     # hovering a +> b adds nothing
            return False, None
        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError:
            return False, None
        ok = (ast.Expression, ast.Name, ast.Load, ast.Constant, ast.Compare, ast.BoolOp, ast.And, ast.Or,
              ast.BinOp, ast.BitAnd, ast.BitOr, ast.UnaryOp, ast.Not, ast.USub, ast.Tuple, ast.List,
              ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot,
              ast.Attribute)
        for node in ast.walk(tree):
            if not isinstance(node, ok):
                return False, None
            if isinstance(node, ast.BinOp) and not isinstance(node.op, (ast.BitAnd, ast.BitOr)):
                return False, None
            if isinstance(node, ast.Attribute) and (node.attr.startswith("_") or not isinstance(node.value, ast.Name)):
                return False, None
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        if any(n.startswith("__") for n in names):
            return False, None
        try:
            self._prepare_fields(names)
            code = compiler.compile_gython(f"__peek__ = ({expr})", is_protected=None, interactive=False)
            ns = self.ns
            old_out = sys.stdout
            sys.stdout = io.StringIO()            # a peek prints nothing
            try:
                exec(code, ns)
                value = ns.pop("__peek__", None)
            finally:
                sys.stdout = old_out
        except Exception:  # noqa: BLE001 - a hover must never fail loudly
            return False, None
        return True, value

    def cluster_info(self, field):
        """For the Cluster tool: the nodes labeled in `field` ([[id, value], ...]),
        the field's type, and the next numeric id (one past the largest)."""
        f = self.graph.node_schema.get(str(field))
        if f is None:
            return {"exists": False, "type": None, "labels": [], "next": 1, "total": len(self.graph.nodes)}
        labels, nums = [], []
        for n in self.graph._nodes_list():
            v = n._vals.get(f.name, f.default)
            if v is None or v == "":
                continue
            labels.append([n._id, v])
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                nums.append(v)
        nxt = int(max(nums)) + 1 if nums else 1
        return {"exists": True, "type": f.type, "labels": labels, "next": nxt, "total": len(self.graph.nodes)}

    # display plumbing: never suggested
    _PLUMBING = {"x", "y", "visible", "strokecolor", "strokewidth", "labelcolor", "fixed", "style", "width", "height", "image",
                 "labelvisible", "labelsize", "labelpos", "labelrotation", "labelzoom", "minzoom", "maxzoom", "label", "color", "name", "node1", "node2", "source",
                 "destination", "size", "linestyle", "arrowhead", "arc", "edgemark", "markat", "marksize", "markcolor"}

    def suggestions(self, limit=12):
        """Short commands worth trying on the graph showing now, for the code
        box's rotating hint: they use its own fields (a category to color by,
        a number to rank by) and node names, so each one works as written."""
        import random
        g = self.graph
        if not g._nodes:
            return ['makeFromGDF("sample.gdf")', "demo()", "help()"]
        nodes = g._nodes_list()[:2000]

        def usable(name):
            return name.isidentifier() and not keyword.iskeyword(name) and \
                self.is_protected(name) in (None, "field") and name not in self._PLUMBING

        cats, nums = [], []
        for name, f in g.node_schema.items():
            if not usable(name) or getattr(f, "builtin", False) and name not in ("degree",):
                continue
            vals = [n._vals.get(name, f.default) for n in nodes]
            vals = [v for v in vals if v not in (None, "")]
            if not vals:
                continue
            if f.type == "VARCHAR" or f.type == "BOOLEAN":
                k = len(set(vals))
                if 2 <= k <= 40 and k < len(vals):
                    cats.append(name)
            elif f.type in ("INTEGER", "DOUBLE") and name != "degree" and len(set(vals)) > 2 \
                    and name.lower() not in ("lat", "lon", "lng", "latitude", "longitude", "id", "year"):
                nums.append(name)
        enums = [name for name, f in g.edge_schema.items()
                 if usable(name) and f.type in ("INTEGER", "DOUBLE") and not getattr(f, "builtin", False)]
        named = [n._name for n in nodes if n._name.isidentifier() and not keyword.iskeyword(n._name)
                 and self.ns.get(n._name) is n]
        degs = sorted(n.degree for n in nodes)
        cut = degs[int(len(degs) * 0.9)] if degs else 5

        out = []
        for c in cats[:2]:
            out += [f"colorize({c})", f"groupBy({c})", f"plotSizes({c})", f"interEdges({c}).color = red"]
        for v in nums[:2]:
            out += [f"highest({v}, 5)", f"plotHistogram({v})"]
        for e in enums[:1]:
            out += [f"plotHistogram({e})", f"({e} > {e}.median).color = red"]
        if named:
            a = named[0]
            out += [f"{a}.getNeighbors()", f"center({a})"]
            if len(named) > 1:
                out.append(f"shortestPath({a}, {named[-1]}).color = red")
        out += [f"(degree > {cut}).color = orange", "highest(betweenness, 5)", "louvainClusters()",
                "plotHistogram(degree)", "gemLayout()", "resize(degree, 5, 30, transform='rank')", "demo('advanced')"]
        seen, uniq = set(), []
        for c in out:
            if c not in seen and len(c) <= 40:
                seen.add(c)
                uniq.append(c)
        random.shuffle(uniq)
        return uniq[:limit]

    def table_query(self, expr, kind="n", full=False):
        """Filter the data table with Gython: the ids (of kind "n" or "e") of
        the nodes or edges `expr` gives. Plain queries (names, comparisons,
        & | and or not in) are evaluated as they're typed (full=False); with
        full=True (Enter) any expression runs, calls included, inside a scratch
        copy of the graph with output muted, so it changes nothing.
        Returns {ids, other, title} or {error} (or None: not a query; the
        table then matches the text instead)."""
        import ast
        expr = str(expr).strip()
        if not expr:
            return None
        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            return {"error": f"syntax error: {e.msg}"} if full else None
        body = tree.body
        if isinstance(body, ast.Name):
            v = self.ns.get(body.id)
            if isinstance(v, (Node, Edge)) or v is None:
                return None              # a bare name: v1 matches v1, v10, … as text
        if not full:
            info = self.peek(expr)
            if info is None or not info.get("items") and "empty now" not in info.get("title", ""):
                return None
            value_items = [tuple(x) for x in info["items"]]
            if len(value_items) >= MAX_EXTRA:      # peek caps its items: evaluate fully
                return self.table_query(expr, kind, full=True) if not _has_call(tree) else None
        elif compiler.edits_graph(expr):
            return {"error": "the filter can't add or remove edges (+> /> and the like)"}
        else:
            value_items = self._eval_isolated(expr)
            if isinstance(value_items, str):
                return {"error": value_items}
        ids = [i for k, i in value_items if k == kind]
        other = sum(1 for k, _i in value_items if k != kind)
        return {"ids": ids, "other": other, "title": expr}

    def _eval_isolated(self, expr):
        """Evaluate an expression with output muted and its changes to the graph
        and display reverted (as undo would): its elements as [(kind, id)], or
        an error message."""
        g = self.graph
        before = self._undo_snapshot()
        outer, g.journal = g.journal, Journal(g)
        emit, self.emit = self.emit, (lambda msg: None)
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = io.StringIO()
        try:
            names = set()
            code = compiler.compile_gython(f"__tq__ = ({expr})", is_protected=self.is_protected,
                                           interactive=False, names=names)
            self._prepare_fields(names)
            exec(code, self.ns)
            value = self.ns.pop("__tq__", None)
            if isinstance(value, (Node, Edge)):
                value = [value]
            if not isinstance(value, (GSet, list, tuple, set, frozenset, dict)):
                return f"{expr} isn't a set of nodes or edges"
            return [("n" if isinstance(x, Node) else "e", x._id) for x in _walk_elements(value) if x._g is g]
        except Exception as e:  # noqa: BLE001 - shown in the table, not raised
            return str(e) if isinstance(e, GuessError) else f"{type(e).__name__}: {e}"
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            self.ns.pop("__tq__", None)
            j, g.journal = g.journal, outer
            if self.graph is g:
                if j:
                    g.revert(j)
                if self.view.version != before["view_version"]:
                    self.view.restore(before["view"])
                g.states.clear()
                g.states.update(before["states"])
                g.ranges.clear()
                g.ranges.update(before["ranges"])
            self.emit = emit
            if j:
                self.flush()        # whatever it touched is redrawn as it was

    def _peek_value(self, expr, value):
        item = _item
        if isinstance(value, (Node, Edge)):
            return {"title": f"{expr}: {value!r}", "lines": [], "items": [item(value)]}
        if isinstance(value, Field):
            return self._peek_field(expr, value)
        if isinstance(value, (ConvexHull, Message)) or (isinstance(value, (GSet, list, tuple, set, frozenset, dict))
                                             and _contains_elements(value)):
            els = list(_walk_elements(value))
            hulls = [x for x in els if isinstance(x, ConvexHull)]
            els = [x for x in els if not isinstance(x, ConvexHull)]
            if isinstance(value, ConvexHull):
                return {"title": f"{expr}: {value!r}", "lines": [", ".join(x._name for x in els[:12]) + (" …" if len(els) > 12 else "")],
                        "items": [item(value)] + [item(x) for x in els[:MAX_EXTRA]]}
            nodes = sum(1 for x in els if isinstance(x, Node))
            what = ", ".join(p for p in (f"{nodes} node{'s' * (nodes != 1)}" if nodes else "",
                                         f"{len(els) - nodes} edge{'s' * (len(els) - nodes != 1)}"
                                         if len(els) > nodes else "") if p) or "empty"
            ann = getattr(value, "annotation", None) if isinstance(value, GSet) else None
            names = [x._name if isinstance(x, Node) else repr(x) for x in els[:12]]
            lines = [", ".join(names) + (" …" if len(els) > 12 else "")] if names else []
            import re
            same = ann and re.sub(r"\W", "", ann.replace('"', "'")) == re.sub(r"\W", "", expr.replace('"', "'"))
            return {"title": f"{expr} — {what} now" + (f" ({ann})" if ann and not same else ""),
                    "lines": lines, "items": [item(x) for x in hulls + els[:MAX_EXTRA]]}
        if isinstance(value, GSet):
            return {"title": f"{expr} — empty now", "lines": [], "items": []}
        return {"title": f"{expr} = {_safe_repr(value)[:200]}", "lines": [], "items": []}

    def _peek_field(self, expr, f):
        """A field: what's in it, and the colors coloring by it would give (shown
        while hovering, never applied)."""
        elems = f.elements()
        vals = [(e, f.get(e)) for e in elems]
        nums = [v for _e, v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
        kind = "edge" if f.kind == EDGE else "node"
        lines, colors = [], []
        groups = {}
        for e, v in vals:
            try:
                groups.setdefault(v, []).append(e)
            except TypeError:
                pass
        if nums and len(groups) > 12:
            lo, hi = min(nums), max(nums)
            srt = sorted(nums)
            lines.append(f"min {lo:.4g} · median {srt[len(srt) // 2]:.4g} · max {hi:.4g} ({len(nums)} values)")
            yel, red = (255, 255, 0), (255, 0, 0)
            for e, v in vals:
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    t = (v - lo) / (hi - lo) if hi > lo else 0.5
                    rgb = [round(a + (b - a) * t) for a, b in zip(yel, red)]
                    colors.append([e._id, (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]])
            lines.append("shown: colored by it, yellow (low) to red (high)")
        else:
            order = sorted(groups.items(), key=lambda kv: -len(kv[1]))
            palette = colors_mod.distinctColors(len(order)) if order else []
            for (v, members), c in zip(order, palette):
                cint = colors_mod.to_rgba_int(c)[0]
                for e in members:
                    colors.append([e._id, cint])
            lines += [f"{_safe_repr(v)}: {len(m)}" for v, m in order[:8]]
            if len(order) > 8:
                lines.append(f"… {len(order) - 8} more values")
            lines.append("shown: a color per value")
        return {"title": f"{expr}: {f.type.lower()} {kind} field, {len(groups)} distinct value{'s' * (len(groups) != 1)}",
                "lines": lines, "items": [], "colors": {kind[0]: colors}}

    def assign(self, varname, kind_ids):
        """Bind a user variable to the given elements (context menu "assign to")."""
        if not varname.isidentifier() or keyword.iskeyword(varname):
            raise GuessError(f"invalid variable name: {varname!r}")
        if self.is_protected(varname):
            raise GuessError(f"'{varname}' is a system name")
        g = self.graph
        items = GSet()
        for kind, ident in kind_ids:
            elem = g.node_by_id(ident) if kind == "n" else g.edge_by_id(ident)
            if elem is not None:
                items.append(elem)
        self.ns[varname] = items[0] if len(items) == 1 else items
        return len(items)


def _short(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.4g}"
    return "" if v is None else str(v)


# --------------------------------------------------------------------------
# Structured output
# --------------------------------------------------------------------------

MAX_EXTRA = 20000      # elements beyond MAX_ITEMS still linked (hover, select), just not shown

_PLAIN_REPRS = {list.__repr__, tuple.__repr__, dict.__repr__, set.__repr__, frozenset.__repr__}


def _custom_repr(value):
    """A container subclass that prints a summary of itself (e.g. offspring())."""
    return type(value).__repr__ not in _PLAIN_REPRS and not isinstance(value, GSet)


def _all_items(value, limit=MAX_EXTRA):
    out = []
    for x in _walk_elements(value):
        out.append(_item(x))
        if len(out) >= limit:
            break
    return out


def _item(x):
    """An element's (or a hull's) reference for highlighting in the page."""
    return ["n" if isinstance(x, Node) else "e" if isinstance(x, Edge) else "h", x._id]


def _walk_elements(value, depth=0):
    if isinstance(value, (Node, Edge)):
        yield value
    elif isinstance(value, ConvexHull):
        yield value            # highlighted as a shape, along with its nodes
        yield from value._nodes
    elif isinstance(value, Message):
        yield from value._edges   # its route
        yield from value._nodes
    elif depth < 20 and isinstance(value, dict):
        for k, v in value.items():
            yield from _walk_elements(k, depth + 1)
            yield from _walk_elements(v, depth + 1)
    elif depth < 20 and isinstance(value, (list, tuple, set, frozenset)):
        for x in value:
            yield from _walk_elements(x, depth + 1)


def edge_seg(e, t=None):
    """An edge's output segment. Shown as "a-b" (or "a->b"), it also names its
    ends, so the page links each end to its node and the connector to the edge."""
    t = repr(e) if t is None else t
    seg = {"e": e._id, "t": t}
    if t == repr(e):
        seg["ends"] = [[e._n1._id, e._n1._name], [e._n2._id, e._n2._name]]
    return seg


_RGB_TEXT = re.compile(r"\d{1,3},\s*\d{1,3},\s*\d{1,3}(,\s*\d{1,3})?|#[0-9a-fA-F]{6}")
_COLOR_NAMES = {}


def _color_name(rgba):
    """The color's name, if it has one (255,0,0 -> red)."""
    if not _COLOR_NAMES:
        from .colors import COLORS
        from ._colortable import NAMED
        for name in NAMED:              # the 2006 names first, in the current mode's colors
            _COLOR_NAMES.setdefault(COLORS[name.lower()], name.lower())
        for name, c in COLORS.items():
            _COLOR_NAMES.setdefault(tuple(c), name)
    return _COLOR_NAMES.get(tuple(rgba))


def _color_seg(value, hint=False):
    """A color printed as a swatch: a Color (red, n.color), text like
    "255,0,0" or "#ff0000", or (hint: a color field's value) any color."""
    if not isinstance(value, str) or len(value) > 40:
        return None
    from .colors import Color, parse
    if not (isinstance(value, Color) or hint or _RGB_TEXT.fullmatch(value)):
        return None
    c = parse(value)
    if c is None:
        return None
    out = {"col": list(c), "t": repr(value)}
    name = _color_name(c)
    if name:
        out["nm"] = name
    return out


def _contains_colors(seq, depth=0):
    if depth > 3:
        return False
    if isinstance(seq, dict):
        seq = [x for kv in seq.items() for x in kv]
    for i, x in enumerate(seq):
        if i > 200:
            return False
        if isinstance(x, str):
            if _color_seg(x) is not None:
                return True
        elif isinstance(x, (list, tuple, set, frozenset, dict)) and _contains_colors(x, depth + 1):
            return True
    return False


def segment(value, depth=0, limit=MAX_ITEMS):
    from .scales import ColorScale
    hook = getattr(type(value), "__guess_segment__", None)   # a result that shows itself (linked parts)
    if hook is not None:
        return hook(value)
    if isinstance(value, ColorScale):
        sw = [s for s in (_color_seg(c) for c in value.preview()) if s]
        return {"g": [f"{value.label} ", *sw], "a": f"{value.label}: {value.kind} color scale ({value.source})"}
    if isinstance(value, str) and not isinstance(value, LinkedStr):
        cs = _color_seg(value)
        if cs is not None:
            return cs
    if isinstance(value, Node):
        return {"n": value._id, "t": value._name}
    if isinstance(value, Edge):
        return edge_seg(value)
    if isinstance(value, (ConvexHull, Message)):
        return {"g": [repr(value)], "x": _all_items(value)}
    if isinstance(value, Field):
        return f"{value.name}"
    if isinstance(value, LinkedStr) and value.linked:
        return {"g": ["'", *value.segs, "'"]}
    if isinstance(value, DistinctValues) and value.name and value.source is not None and value:
        groups = value.groups()
        kind = "edges" if value.source and isinstance(value.source[0], Edge) else "nodes"
        parts = ["["]
        for i, v in enumerate(value):
            if i:
                parts.append(", ")
            if i >= MAX_ITEMS:
                parts.append(f"... {len(value) - MAX_ITEMS} more")
                break
            try:
                members = groups.get(v, [])
            except TypeError:
                members = []
            q = f"{value.name} == {v!r}"
            shown = _color_seg(v, hint=value.name.endswith("color")) or _safe_repr(v)
            sub_ = {"g": [shown], "a": q if value.whole else f"{q} (in the set)",
                    "x": [["n" if isinstance(x, Node) else "e", x._id] for x in members[:MAX_EXTRA]]}
            if value.whole:
                sub_["q"] = q
            parts.append(sub_)
        parts.append("]")
        return {"g": parts, "a": f"{len(value)} values of {value.name} ({kind})"}
    linkable = (isinstance(value, (GSet, list, tuple, dict, set, frozenset))
                and depth < 20 and (_contains_elements(value)
                                    or (not _custom_repr(value) and _contains_colors(value))))
    if linkable and depth == 0 and isinstance(value, (GSet, list)) and _many_groups(value):
        return _compact_groups(value)
    if linkable and _custom_repr(value):
        # keep the object's own summary, but link every element it holds
        return {"g": [_safe_repr(value)], "x": _all_items(value)}
    if linkable:
        if isinstance(value, dict):
            open_, close, entries = "{", "}", list(value.items())
        else:
            open_, close = (("(", ")") if isinstance(value, tuple)
                            else ("{", "}") if isinstance(value, (set, frozenset)) else ("[", "]"))
            entries = list(value)
        parts = [open_]
        out = {"g": parts}
        for i, x in enumerate(entries):
            if i:
                parts.append(", ")
            if i >= limit:
                parts.append(f"... {len(entries) - limit} more")
                rest = entries[limit:]
                out["x"] = _all_items(rest)
                break
            if isinstance(value, dict):
                parts.extend([segment(x[0], depth + 1), ": ", segment(x[1], depth + 1)])
            else:
                parts.append(segment(x, depth + 1))
        if isinstance(value, tuple) and len(value) == 1:
            parts.append(",")
        parts.append(close)
        ann = getattr(value, "annotation", None) if isinstance(value, GSet) else None
        if ann:
            out["a"] = ann
        lab = _group_label(value, inner=depth > 0)
        if lab:
            out["l"] = lab
        return out
    if isinstance(value, GSet):
        out = {"g": ["[]"]}
        if value.annotation:
            out["a"] = value.annotation
        return out
    return _safe_repr(value)


def _value_seg(obj, name, value, text=None):
    """The segment for a field value read off one element: the value, linked to
    all the elements of its kind sharing it (None if not a plain field value)."""
    from .model import NODE, EDGE, field_ref
    if not isinstance(obj, (Node, Edge)) or name.startswith("_") or value is None:
        return None
    if isinstance(value, list):
        return _list_value_seg(obj, name, value)
    if not isinstance(value, (str, int, float, bool)):
        return None
    g = obj._g
    kind = NODE if isinstance(obj, Node) else EDGE
    schema = g.node_schema if kind == NODE else g.edge_schema
    f = schema.get(name) or g._lazy_field(kind, name)
    if f is None:
        return None
    try:
        members = [x for x in f.elements() if f.get(x) == value]
    except Exception:  # noqa: BLE001
        return None
    if not members:
        return None
    # the name that reaches the field in a query (an edge field also on nodes: Edge.x)
    qname = field_ref(g, kind, name)
    from .colors import Color
    q = f"{qname} == {str(value)!r}" if isinstance(value, Color) else f"{qname} == {value!r}"
    k = "n" if kind == NODE else "e"
    shown = _color_seg(value, hint=name.endswith("color"))
    if shown is not None and text is not None:
        shown["t"] = text
    shown = shown or (_safe_repr(value) if text is None else text)
    return {"g": [shown], "a": q, "q": q, "x": [[k, x._id] for x in members[:MAX_EXTRA]]}


def _list_value_seg(obj, name, value):
    """A list field's value: each item linked to the elements that have it
    (fruit == 'plum'), the whole list to those with the same items."""
    from .model import NODE, EDGE, LIST, field_ref
    g = obj._g
    kind = NODE if isinstance(obj, Node) else EDGE
    f = (g.node_schema if kind == NODE else g.edge_schema).get(name)
    if f is None or f.type != LIST:
        return None
    qname = field_ref(g, kind, name)
    k = "n" if kind == NODE else "e"

    def link(q, members, parts):
        return {"g": parts, "a": q, "q": q, "x": [[k, x._id] for x in members[:MAX_EXTRA]]}
    parts = ["["]
    for i, item in enumerate(value):
        if i:
            parts.append(", ")
        members = f == item
        parts.append(link(f"{qname} == {item!r}", members, [_safe_repr(item)]) if members else _safe_repr(item))
    parts.append("]")
    q = f"{qname} == {list(value)!r}"
    return link(q, f == list(value), parts)


def _group_label(value, inner=False):
    """The label printed inside a set's brackets: its grouplabel, or, for a
    group within a set of groups (groupBy, louvainClusters), one made from its
    annotation: 'dept3' from dept == 'dept3', 'louvain_class=2' from
    louvain_class == 2, 'community 0' as it is."""
    if not isinstance(value, GSet):
        return None
    lab = value.__dict__.get("grouplabel")
    if lab:
        return str(lab)
    ann = value.__dict__.get("annotation")
    if not inner or not ann or not isinstance(ann, str):
        return None
    import re
    m = re.fullmatch(r"(?:Edge\.)?(\w+) == (.+)", ann)
    if m:
        v = m.group(2)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            return v[1:-1]
        return f"{m.group(1)}={v}"
    ann = re.sub(r" \(\d+\)$", "", ann)          # clique 3 (5) -> clique 3
    return ann if len(ann) <= 32 else None


def _many_groups(value):
    """A set of sets too big to print member by member (louvainClusters(), groupBy)."""
    if not value or not all(isinstance(x, (GSet, list, tuple)) and not isinstance(x, (Node, Edge)) for x in value):
        return False
    return len(value) > 8 or sum(len(x) for x in value) > 150


GROUP_SHOWN = 100   # members of each collapsed group sent to the page (the rest linked, not shown)


def _compact_groups(value):
    """Many groups (louvainClusters() on a big graph): a list of the groups as
    lists of their elements, each shown collapsed ([v3, … +31]) with its
    annotation, which open one by one."""
    out = {"g": ["["]}
    parts = out["g"]
    for i, grp in enumerate(value):
        if i:
            parts.append(", ")
        if i >= MAX_ITEMS:
            parts.append(f"... {len(value) - MAX_ITEMS} more")
            out["x"] = _all_items(value[MAX_ITEMS:])
            break
        sub_ = segment(list(grp), 1, GROUP_SHOWN)
        if not isinstance(sub_, dict):
            sub_ = {"g": [sub_]}
        sub_["c"] = 1          # start collapsed
        ann = getattr(grp, "annotation", None) if isinstance(grp, GSet) else None
        if ann:
            sub_["a"] = ann
        lab = _group_label(grp, inner=True)
        if lab:
            sub_["l"] = lab
        parts.append(sub_)
    parts.append("]")
    ann = getattr(value, "annotation", None) if isinstance(value, GSet) else None
    count = f"{len(value)} groups"
    out["a"] = f"{ann} ({count})" if ann else count
    return out


def _safe_repr(value):
    try:
        text = repr(value)
    except Exception as ex:  # noqa: BLE001
        text = f"<unprintable {type(value).__name__}: {ex}>"
    if len(text) > 20000:
        text = text[:20000] + " ..."
    return text


class LinkedStr(str):
    """The value of an f-string in Gython: an ordinary string, which also
    remembers the nodes and edges written into it, so print() can link them."""

    def __new__(cls, text, segs):
        obj = super().__new__(cls, text)
        obj.segs = segs
        obj.linked = any(isinstance(sg, dict) for sg in segs)
        return obj


def linked(*parts):
    """A line of output whose nodes and edges are linked (hover highlights them,
    click selects), for commands to print. Each part is
      - text,
      - a node or edge (shown by name, or "a-b"),
      - (element, spec): the name formatted with a spec such as ">14", with the
        padding kept outside the link,
      - (text, elements): text standing for a group, e.g. ("12 edges", added),
        so pointing at it highlights them all.
    Print it with session.say(...), or print() from Gython."""
    texts, segs = [], []

    def add(seg, text):
        texts.append(text)
        if isinstance(seg, str) and segs and isinstance(segs[-1], str):
            segs[-1] += seg
        else:
            segs.append(seg)

    for p in parts:
        if isinstance(p, (Node, Edge)):
            sg = segment(p)
            add(sg, sg["t"])
        elif isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], (Node, Edge)) and isinstance(p[1], str):
            el, spec = p
            name = el._name if isinstance(el, Node) else repr(el)
            padded = format(name, p[1])
            i = padded.find(name)
            if i < 0:                                   # truncated by the spec: link the whole thing
                add({"n": el._id, "t": padded} if isinstance(el, Node) else edge_seg(el, padded), padded)
                continue
            if i:
                add(padded[:i], padded[:i])
            add({"n": el._id, "t": name} if isinstance(el, Node) else edge_seg(el), name)
            if padded[i + len(name):]:
                add(padded[i + len(name):], padded[i + len(name):])
        elif isinstance(p, dict) and "g" in p and "r" in p:          # a command link (outformats.run_link)
            add(p, "".join(map(str, p["g"])))
        elif isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str):
            items = _all_items(p[1])
            if items:
                add({"g": [p[0]], "x": items}, p[0])
            else:
                add(p[0], p[0])
        else:
            add(str(p), str(p))
    return LinkedStr("".join(texts), segs)


def fstring(*parts):
    """__gfstr__: build an f-string, keeping the elements in it as segments."""
    texts, segs = [], []
    for p in parts:
        if isinstance(p, str):
            texts.append(p)
            if segs and isinstance(segs[-1], str):
                segs[-1] += p
            else:
                segs.append(p)
            continue
        v, conv, spec = p
        from .runtime import FieldRead
        from .outformats import Formatted
        read = v if isinstance(v, FieldRead) else None
        if read is not None:
            v = read.value
        if isinstance(v, Formatted) and conv == -1:
            # {s >> count}: the text the format shows (linked as print() links it)
            from . import outformats
            seg = outformats.render(outformats._session, v.value, fmt=v.fmt) if outformats._session else None
            t = outformats.seg_text(seg) if seg is not None else str(v)
            t2 = format(t, spec) if spec else t
            texts.append(t2)
            if isinstance(seg, dict) and not spec and "tbl" not in seg:
                segs.append(seg)
            elif segs and isinstance(segs[-1], str):
                segs[-1] += t2
            else:
                segs.append(t2)
            continue
        if conv == 114:
            t = repr(v)
        elif conv == 115:
            t = str(v)
        elif conv == 97:
            t = ascii(v)
        else:
            t = None
        if t is not None:
            t = format(t, spec) if spec else t
        else:
            t = format(v, spec) if spec else format(v)
        texts.append(t)
        plain = conv == -1 and not spec
        core = t.strip()
        fseg = (_value_seg(read.obj, read.name, v, text=core)
                if read is not None and conv in (-1, 115) and core else None)
        if fseg is not None:
            # padding from a format spec ({n.degree:>3}) stays outside the link
            lead, trail = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
            for piece in (lead, fseg, trail):
                if not piece:
                    continue
                if isinstance(piece, str) and segs and isinstance(segs[-1], str):
                    segs[-1] += piece
                else:
                    segs.append(piece)
        elif plain and isinstance(v, (Node, Edge)):
            segs.append({"n": v._id, "t": t} if isinstance(v, Node) else edge_seg(v, t))
        elif plain and isinstance(v, LinkedStr) and v.linked:
            segs.extend(v.segs)
        elif plain and isinstance(v, (GSet, list, tuple, set, frozenset, dict)) and _contains_elements(v):
            segs.append({"g": [t], "x": _all_items(v), **({"a": v.annotation}
                                                         if isinstance(v, GSet) and v.annotation else {})})
        elif segs and isinstance(segs[-1], str):
            segs[-1] += t
        else:
            segs.append(t)
    return LinkedStr("".join(texts), segs)


def _flatten(seq, depth=0):
    for x in seq:
        if isinstance(x, (GSet, list, tuple, set)) and depth < 5:
            yield from _flatten(x, depth + 1)
        else:
            yield x


def _name_links(value, graph, depth=0):
    """value with every plain string that is exactly a node's name made a linked
    string, also inside lists, tuples, sets and dicts, so that printing
    [(a.name, b.name)] links the nodes like printing [(a, b)] does."""
    if type(value) is str:
        n = graph._nodes.get(value) if graph is not None else None
        return LinkedStr(value, [{"n": n._id, "t": value}]) if n is not None else value
    if depth > 4 or not graph._nodes:
        return value
    t = type(value)
    if t in (list, tuple, set, frozenset) and len(value) <= MAX_ITEMS * 10:
        return t(_name_links(x, graph, depth + 1) for x in value)
    if t is dict and len(value) <= MAX_ITEMS * 10:
        return {_name_links(k, graph, depth + 1): _name_links(v, graph, depth + 1) for k, v in value.items()}
    return value


def _contains_elements(seq, depth=0):
    if depth > 20:
        return False
    if isinstance(seq, dict):
        seq = [x for kv in seq.items() for x in kv]
    for x in seq:
        if isinstance(x, (Node, Edge, ConvexHull, Message)):
            return True
        if isinstance(x, LinkedStr) and x.linked:
            return True
        if isinstance(x, (GSet, list, tuple, set, frozenset, dict)) and _contains_elements(x, depth + 1):
            return True
    return False


def _linkable(a):
    from .colors import Color
    return (isinstance(a, (Node, Edge, Color)) or (isinstance(a, LinkedStr) and a.linked)
            or getattr(type(a), "__guess_segment__", None) is not None
            or (isinstance(a, (GSet, list, tuple, set, frozenset, dict)) and _contains_elements(a)))


# --------------------------------------------------------------------------
# Error formatting
# --------------------------------------------------------------------------

_CLOSERS = {"(": ")", "[": "]", "{": "}"}


def _syntax_where(e, source):
    """(col, end, explanation) for a syntax error: the 0-based columns of the
    offending text in the line as the user typed it (the code is rewritten from
    Gython before compiling, so Python's columns are checked against the
    source), or (None, None, msg) when they can't be placed reliably."""
    import re
    msg = str(e.msg or "syntax error")
    typed = None
    if source is not None and e.lineno:
        lines = source.split("\n")
        if 1 <= e.lineno <= len(lines):
            typed = lines[e.lineno - 1]
    col = end = None
    text = (e.text or "").rstrip("\n")
    if typed is not None and e.offset:
        o = e.offset - 1
        e_end = (e.end_offset - 1) if e.end_offset and (e.end_lineno in (None, e.lineno)) and e.end_offset > e.offset else o + 1
        if text == typed:
            col, end = o, e_end
        elif text.strip() == typed.strip() and text.strip():
            shift = (len(typed) - len(typed.lstrip())) - (len(text) - len(text.lstrip()))
            col, end = o + shift, e_end + shift
        elif text[o:].strip() and typed.rstrip().endswith(text[o:].rstrip()):
            # the rewrite changed what comes before the error, not what follows it
            col = len(typed.rstrip()) - len(text[o:].rstrip())
            end = col + (e_end - o)
        elif text[o:e_end].strip() and typed.count(text[o:e_end]) == 1:
            col = typed.index(text[o:e_end])
            end = col + (e_end - o)
        if col is not None:
            col = max(0, min(col, len(typed)))
            end = max(col, min(end, len(typed))) if end is not None else col
    at = typed[col:end] if (typed is not None and col is not None) else ""
    before = typed[:col].rstrip() if (typed is not None and col is not None) else ""
    word = re.search(r"([A-Za-z_][\w.]*)\s*$", before)

    def after_word():
        return f" after {word.group(1)}" if word else ""
    m = re.match(r"'(.)' was never closed", msg)
    if m:
        return col, end, f"this '{m.group(1)}'{after_word()} is never closed: add a '{_CLOSERS.get(m.group(1), '')}'"
    m = re.match(r"unmatched '(.)'", msg)
    if m:
        return col, end, f"this '{m.group(1)}' has no opening partner: remove it, or add the bracket it closes"
    m = re.match(r"closing parenthesis '(.)' does not match opening parenthesis '(.)'", msg)
    if m:
        return col, end, (f"this '{m.group(1)}' closes a '{m.group(2)}': it should be "
                          f"'{_CLOSERS.get(m.group(2), '')}' (or a bracket is missing before it)")
    if msg == "expected ':'":
        if typed is not None:
            col = end = len(typed.rstrip())            # where the ':' belongs
        first = (typed or "").split()[0] if (typed or "").split() else "this"
        art = "an" if first[:1].lower() in "aeiou" else "a"
        return col, end, f"{art} '{first}' line must end with ':': add one at the end of the line"
    if msg.startswith("unterminated string literal") or msg.startswith("unterminated triple-quoted string"):
        return col, end, "this string is never closed: add the matching quote at its end"
    if msg.startswith("expected an indented block"):
        m = re.search(r"on line (\d+)", msg)
        where = f" on line {m.group(1)}" if m else ""
        return col, end, f"the lines after the ':'{where} must be indented (start them with a few spaces)"
    if msg == "unexpected indent":
        if typed is not None:
            col, end = 0, len(typed) - len(typed.lstrip())
        return col, end, "this line starts with spaces but isn't inside a block (for, if, def …): remove them"
    if msg.startswith("unindent does not match"):
        if typed is not None:
            col, end = 0, len(typed) - len(typed.lstrip())
        return col, end, "this line's indent doesn't line up with any line above it"
    if "Maybe you meant '==' or ':=' instead of '='" in msg:
        return col, end, "to compare, use '==' ('=' sets a value)"
    if msg.startswith("invalid syntax"):
        hint = msg.partition(". ")[2]
        hint = {"Perhaps you forgot a comma?": "is a comma missing here?"}.get(hint, hint)
        shown = f"GUESS can't make sense of this, starting at {at.strip()!r}" if at.strip() \
            else "GUESS can't make sense of this line"
        return col, end, shown + (f" ({hint})" if hint else "")
    return col, end, msg


def _format_syntax_error(e):
    if isinstance(e, compiler.GythonSyntaxError) and not e.text:
        loc = f" (line {e.lineno})" if e.lineno else ""
        return f"Error: {e.msg}{loc}"
    return "".join(traceback.format_exception_only(type(e), e)).rstrip()


# names people reach for that GUESS spells differently (the "did you mean" of a NameError)
_NAME_HINTS = {"showLegend": "legendFor", "legend": "legendFor", "addLegend": "legendFor"}

_PLAIN_ERRORS = (AttributeError, TypeError, ValueError, IndexError, ZeroDivisionError)


def _plain_error(e):
    """An exception in plain words for the error's one-line summary (the full
    text, with its type and traceback, stays behind "details")."""
    if isinstance(e, GuessError):
        return str(e)
    plain = sandbox.hint(e)          # what Python in the browser can't do
    if plain:
        return plain
    if type(e) is NameError and getattr(e, "name", None):
        return f"Unknown name '{e.name}'"
    if isinstance(e, KeyError) and e.args:
        return f"No key {e.args[0]!r}"
    if isinstance(e, TypeError):
        # install.<locals>.bestCommunication() missing 1 required positional argument: 'target'
        m = re.match(r"^([\w.]*<locals>\.|\w+\.)?(\w+)\(\) (missing|takes|got) (.*)$", str(e))
        if m:
            what = m.group(4).replace(" positional argument", " argument").replace(" keyword argument", " argument")
            method = m.group(1) and "<locals>" not in m.group(1)      # Field.bin(): help(bin) would be Python's
            return f"{m.group(2)}() {m.group(3)} {what}" + ("" if method else f" (help({m.group(2)}) lists its arguments)")
    if isinstance(e, TypeError) and str(e) == "'Field' object is not callable":
        return "a field is not a command: use it without parentheses (pagerank, not pagerank())"
    if isinstance(e, _PLAIN_ERRORS) and str(e):
        return str(e)
    return f"{type(e).__name__}: {e}" if str(e) else type(e).__name__


def _format_exception(e):
    if isinstance(e, GuessError):
        return f"Error: {e}"
    if isinstance(e, TimeLimitReached):
        return f"Stopped: {e} (setTimeLimit(0) removes the limit)"
    if isinstance(e, KeyboardInterrupt):
        return "Interrupted"
    tb = e.__traceback__
    # drop frames that belong to the session machinery itself
    while tb is not None and tb.tb_frame.f_code.co_filename == __file__:
        tb = tb.tb_next
    # and the helpers compiled Gython calls (attribute broadcast, set operators,
    # comparisons): they're how the language works, not where the problem is
    plumbing = (runtime.__file__,)
    frames = [f for f in traceback.extract_tb(tb) if f.filename not in plumbing]
    lines = (["Traceback (most recent call last):\n"] + traceback.format_list(frames) if frames else []) + \
        traceback.format_exception_only(type(e), e)
    return "".join(lines).rstrip()


_ALT_USE = re.compile(r"(?<![\w.])alt\.")


def _has_call(tree):
    import ast
    return any(isinstance(n, ast.Call) for n in ast.walk(tree))


def _first_line(src):
    lines = src.strip().splitlines() or [""]
    return lines[0] + (" ..." if len(lines) > 1 else "")


def _call_context(text):
    """(function name, current argument's text, its position, where the name starts)
    for the innermost call still open at the end of `text`, or None."""
    stack, q, i = [], None, 0
    while i < len(text):
        c = text[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c in "([{":
            stack.append([i, []])
        elif c in ")]}":
            if stack:
                stack.pop()
        elif c == "," and stack:
            stack[-1][1].append(i)
        elif c == "#":                      # a comment: skip to the end of its line, not of the cell
            nl = text.find("\n", i)
            if nl < 0:
                break
            i = nl
        i += 1
    if not stack or text[stack[-1][0]] != "(":
        return None
    start, commas = stack[-1]
    m = re.search(r"([A-Za-z_]\w*)\s*$", text[:start])
    if not m:
        return None
    arg = text[(commas[-1] if commas else start) + 1:]
    return m.group(1), arg, len(commas), m.start(1)


def _signature(fn):
    import inspect
    try:
        return inspect.signature(fn)
    except (TypeError, ValueError):
        return None


def _keywords(fn):
    import inspect
    sig = _signature(fn)
    ok = (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    return [p.name for p in sig.parameters.values() if p.kind in ok] if sig else []


def _positional_name(fn, k):
    import inspect
    sig = _signature(fn) if callable(fn) else None
    if not sig:
        return None
    ps = list(sig.parameters.values())
    for p in ps[:k + 1]:
        if p.kind == inspect.Parameter.VAR_POSITIONAL:
            return None
    return ps[k].name if k < len(ps) and ps[k].kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD) else None
