"""GUESS in a Jupyter notebook.

    %load_ext guess.notebook

    %%gython
    makeFromGDF("sample.gdf")
    colorize(dept)
    show()                       # the graph, as an interactive view in this cell's output

The kernel keeps one GUESS session. %%gython cells (and %gython one-liners) run
Gython in it; print() and results print as text. show() draws the graph as the
page exportHTML writes (pan, zoom, search, hover for fields). The last show()
follows the session: after each later %%gython cell that changes the graph, it
redraws in place. show(live=false) keeps a snapshot.

`%%gython G H` copies the notebook's variables G and H into the session first
(fromNetworkX(G)); session() is the session itself, session().ns its variables.
"""
import hashlib
import html
import sys
import uuid

from .session import Session

# live: (display id, height, page hash); out: the notebook's stdout (GUESS redirects print while it runs)
_state: dict = {"session": None, "live": None, "error": None, "out": sys.stdout}


class GythonError(Exception):
    """A failed %%gython cell: shown as GUESS's own error (no magic internals), and it stops "Run all"."""

    def __init__(self, text):
        super().__init__(text.splitlines()[-1] if text else "error")
        self.text = text

    def _render_traceback_(self):   # IPython shows this instead of a Python traceback
        return self.text.splitlines()


def _text(segs):
    out = []
    for s in segs:
        if isinstance(s, str):
            out.append(s)
        elif isinstance(s, dict):
            out.append(_text(s["g"]) if "g" in s else str(s.get("t", s.get("text", ""))))
    return "".join(out)


def _emit(msg):
    t = msg.get("type")
    if t == "out":
        text = _text(msg["segs"])
        if not (text.startswith("<chart ") and text.endswith(">")):   # a chart's placeholder: see "chart"
            _state["out"].write(text + "\n")
    elif t == "text":
        _state["out"].write(msg["text"])
    elif t == "error":
        _state["error"] = msg["text"]
    elif t == "table":
        from IPython.display import HTML, display
        _state["out"].flush()
        display(HTML(_table(msg["kind"], msg["ids"])))
    elif t == "chart":
        _state["out"].write(f"(the chart \"{msg.get('title', '')}\" draws only in the GUESS app)\n")
    # patches, scenes and downloads are for the browser app (files are already written)


def _table(kind, ids, limit=500):
    """table(...) as an HTML table: the data fields, not the drawing ones (as the app's table)."""
    from .ai import _VISUAL
    from .htmlexport import _PLUMBING
    from .styles import table_data
    d = table_data(session().graph, kind, ids[:limit])
    cols = [i for i, f in enumerate(d["fields"]) if f["name"] not in _PLUMBING | _VISUAL]
    esc = lambda v: html.escape("" if v is None else str(v))   # noqa: E731
    head = "".join(f"<th>{esc(d['fields'][i]['name'])}</th>" for i in cols)
    rows = "".join("<tr><td>" + esc(r[1]) + "</td>" + "".join(f"<td>{esc(r[i + 2])}</td>" for i in cols) + "</tr>"
                   for r in d["rows"])
    more = f"<p>… and {len(ids) - limit} more</p>" if len(ids) > limit else ""
    return f"<table><thead><tr><th>name</th>{head}</tr></thead><tbody>{rows}</tbody></table>{more}"


def _page(s):
    from .htmlexport import page_data, render
    g = s.graph
    return render(page_data(s, visible_only=True, fields=True), str(getattr(g, "name", None) or "Graph"))


def _frame(page, height):
    # in a div: IPython warns about bare <iframe> output (it suggests IFrame, which needs a URL)
    return (f'<div><iframe srcdoc="{html.escape(page, quote=True)}" '
            f'style="width:100%;height:{int(height)}px;border:1px solid #ccc;border-radius:4px"></iframe></div>')


def session():
    """The notebook's GUESS session (one per kernel)."""
    if _state["session"] is None:
        s = Session(_emit)
        s.register_command("show", show)
        _state["session"] = s
    return _state["session"]


def show(height=500, live=True):
    """show() draws the graph here as an interactive view (pan, zoom, search,
    hover for fields). The last show() redraws in place after later %%gython
    cells change the graph; show(live=false) keeps a snapshot. height in pixels."""
    from IPython.display import HTML, display
    s = session()
    if not s.graph._nodes:
        print("the graph is empty: nothing to show")
        return
    page = _page(s)
    did = uuid.uuid4().hex
    _state["out"].flush()            # what the cell printed so far comes first
    display(HTML(_frame(page, height)), display_id=did)
    _state["live"] = (did, height, hashlib.sha1(page.encode()).hexdigest()) if live else None


def _refresh():
    live = _state["live"]
    s = _state["session"]
    if not live or s is None or not s.graph._nodes:
        return
    # shortcut: re-renders the whole page to see if anything changed; for very large graphs,
    # track the session's patches instead
    page = _page(s)
    h = hashlib.sha1(page.encode()).hexdigest()
    if h != live[2]:
        from IPython.display import HTML, update_display
        update_display(HTML(_frame(page, live[1])), display_id=live[0])
        _state["live"] = (live[0], live[1], h)


def run(code, user_ns=None, names=()):
    """Run Gython in the notebook's session; raises GythonError if it fails."""
    s = session()
    for n in names:
        if user_ns is None or n not in user_ns:
            raise GythonError(f"%%gython {n}: no notebook variable {n!r}")
        s.ns[n] = user_ns[n]
    _state["error"], _state["out"] = None, sys.stdout
    ok = s.run(code)
    sys.stdout.flush()
    _refresh()
    if not ok:
        raise GythonError(_state["error"] or "error")


def load_ipython_extension(ip):
    from IPython.core.magic import register_line_cell_magic

    @register_line_cell_magic
    def gython(line, cell=None):
        if cell is None:                     # %gython colorize(dept)
            return run(line, ip.user_ns)
        return run(cell, ip.user_ns, line.split())   # %%gython G H: copy G and H in first

    session()
