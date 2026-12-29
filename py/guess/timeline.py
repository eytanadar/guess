"""Time: show the graph as it was at a moment (Gephi's timeline).

Time comes from existence ranges (addRange(v1, "1990-1995")), from a numeric
field such as year, or from a field of dates ("2021-03-04", "2021-03-04 10:15",
"2021-03-04T10:15:00Z"). The Timeline panel scrubs and plays through it.

    showTime(1994)                      only what exists in 1994 (ranges)
    showTime(1994, year)                nodes/edges with year <= 1994 (cumulative)
    showTime(1994, year, window=5)      ... with 1989 < year <= 1994
    showTime("2021-03-04", date, window=7)   dates: window in days, or "12h", "2w", "3mo", "1y"
    showAll()                           everything again
"""
import math
import re
from datetime import date, datetime, timedelta, timezone

from .model import EDGE, NODE, Edge, Field, GuessError, Node


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


_DATE = re.compile(r"^(?P<y>\d{4})[-/](?P<mo>\d{1,2})(?:[-/](?P<d>\d{1,2}))?"
                   r"(?:[T ](?P<h>\d{1,2}):(?P<mi>\d{2})(?::(?P<s>\d{2})(?P<f>\.\d+)?)?)?"
                   r"\s*(?P<tz>Z|[+-]\d{2}:?\d{2})?$")


def to_time(v):
    """Seconds since 1970 (UTC) for a date: a datetime, a date or text such as
    "2021-03-04", "2021/3/4", "2021-03", "2021-03-04 10:15" or an ISO
    timestamp with Z or an offset. None for anything else (numbers included).
    Times without a zone count as UTC."""
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).timestamp()
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day, tzinfo=timezone.utc).timestamp()
    if not isinstance(v, str):
        return None
    m = _DATE.match(v.strip())
    if not m:
        return None
    tz = timezone.utc
    if m["tz"] and m["tz"] != "Z":
        z = m["tz"].replace(":", "")
        off = timedelta(hours=int(z[1:3]), minutes=int(z[3:5]))
        tz = timezone(off if z[0] == "+" else -off)
    try:
        dt = datetime(int(m["y"]), int(m["mo"]), int(m["d"] or 1), int(m["h"] or 0), int(m["mi"] or 0),
                      int(m["s"] or 0), int(round(float(m["f"] or 0) * 1e6)), tzinfo=tz)
    except ValueError:
        return None
    return dt.timestamp()


def fmt_time(t, with_time=False):
    dt = datetime.fromtimestamp(t, timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d")


def is_dates(values):
    """True when every value (Nones aside, at least one) is a date and none is a number."""
    vals = [v for v in values if v not in (None, "")]
    return bool(vals) and all(_num(v) is None and to_time(v) is not None for v in vals)


_UNITS = {"s": 1, "min": 60, "h": 3600, "d": 86400, "w": 604800, "mo": 2629746, "y": 31556952}


def duration(w):
    """Seconds in a window for dates: a number of days, or "12h", "30min", "2w", "3mo", "1y"."""
    if isinstance(w, str):
        m = re.fullmatch(r"\s*([\d.]+)\s*(s|min|h|d|w|mo|y)\s*", w)
        if not m:
            raise GuessError('window should be a number of days or e.g. "12h", "30min", "2w", "3mo", "1y"')
        return float(m[1]) * _UNITS[m[2]]
    return float(w) * 86400


def shift(t, w, k=1):
    """The time t moved on by k windows of w (as duration); whole "mo" and "y"
    are calendar months and years (31 Jan + 1mo is 28/29 Feb)."""
    m = re.fullmatch(r"\s*(\d+)\s*(mo|y)\s*", w) if isinstance(w, str) else None
    if not m:
        return t + k * duration(w)
    import calendar
    d = datetime.fromtimestamp(t, timezone.utc)
    y, mo = divmod(d.month - 1 + k * int(m[1]) * (12 if m[2] == "y" else 1), 12)
    y += d.year
    return d.replace(year=y, month=mo + 1, day=min(d.day, calendar.monthrange(y, mo + 1)[1])).timestamp()


def _date_steps(lo, hi, whole_days=False):
    """Steps of a whole minute, hour, day or week (at most 400; days at least
    when every value is a plain date), else 120 even ones."""
    for unit in ((86400, 604800) if whole_days else (60, 3600, 86400, 604800)):
        if (hi - lo) / unit <= 400:
            t = math.floor(lo / unit) * unit
            steps = []
            while t < hi:
                steps.append(float(t))
                t += unit
            return steps + [float(t)], unit
    return [lo + (hi - lo) * k / 119 for k in range(120)], None


def _inside(iv, t):
    return any(lo <= t <= hi for lo, hi in iv)


def info(graph, field_name=None, bins=60):
    """Time domain and a count per step, for the panel's slider and sparkline."""
    if field_name:
        f = graph.node_schema.get(field_name) or graph.edge_schema.get(field_name)
        if f is None:
            raise GuessError(f"no field {field_name!r}")
        raw = [f.get(x) for x in f.elements()]
        if is_dates(raw):
            vals = sorted(to_time(v) for v in raw if v not in (None, ""))
            lo, hi = vals[0], vals[-1]
            times = any(t % 86400 for t in vals)
            steps, unit = _date_steps(lo, hi, not times) if hi > lo else ([lo], 86400)
            with_time = times or (unit is not None and unit < 86400)
            import bisect
            return {"source": field_name, "min": lo, "max": hi, "steps": steps,
                    "counts": [bisect.bisect_right(vals, t) for t in steps], "date": True,
                    "labels": [fmt_time(t, with_time) for t in steps], "kind": "node" if f.kind == NODE else "edge"}
        vals = [v for v in (_num(v) for v in raw) if v is not None]
        if not vals:
            raise GuessError(f"field {field_name!r} has no numbers or dates")
        lo, hi = min(vals), max(vals)
        steps = _steps(lo, hi, all(float(v).is_integer() for v in vals), bins)
        svals = sorted(vals)
        import bisect
        counts = [bisect.bisect_right(svals, t) for t in steps]
        return {"source": field_name, "min": lo, "max": hi, "steps": steps, "counts": counts,
                "kind": "node" if f.kind == NODE else "edge"}
    ivs = [iv for e, iv in graph.ranges.items() if graph._alive(e)]
    if not ivs:
        return {"source": None, "min": 0, "max": 0, "steps": [], "counts": []}
    lo = min(a for iv in ivs for a, _b in iv)
    hi = max(b for iv in ivs for _a, b in iv)
    steps = _steps(lo, hi, all(float(x).is_integer() for iv in ivs for p in iv for x in p), bins)
    counts = [sum(1 for iv in ivs if _inside(iv, t)) for t in steps]
    return {"source": "ranges", "min": lo, "max": hi, "steps": steps, "counts": counts, "kind": "both"}


def _steps(lo, hi, integer, bins):
    if hi <= lo:
        return [lo]
    if integer and hi - lo <= 400:
        return [float(t) for t in range(int(lo), int(hi) + 1)]
    return [lo + (hi - lo) * k / (bins - 1) for k in range(bins)]


def install(session):
    g = session.graph

    def showTime(t, field=None, window=None):
        """Show only what exists at a time. Edges are shown only when both ends
        are; with an edge field (when each reply was posted), the nodes shown
        are those with an edge shown.

        Arguments:
            t       the time: a number, or for a date field a date such as
                    "2021-03-04" or "2021-03-04 18:00"
            field   a numeric or date field (or its name): show the elements
                    whose value is <= t. Default: the elements whose ranges
                    contain t (elements without ranges stay visible), with
                    timed fields (addTimed) set to their values at t
            window  with a field, show only values within the last window
                    before t (for dates in days, or "12h", "30min", "2w",
                    "3mo", "1y"; default: everything up to t)

        Example: showTime("2021-03-04", date, window=7) shows the week up to
        4 March"""
        if isinstance(field, str):            # showTime(1995, "year") as well as showTime(1995, year)
            field = session.ns.get(field, field)
        if field is not None and not isinstance(field, Field):
            raise GuessError("showTime(t, field) needs a field, e.g. year")
        dates = field is not None and is_dates(field.get(x) for x in field.elements())
        read = to_time if dates else _num
        if dates:
            t = to_time(t) if isinstance(t, (str, date)) else float(t)
            if t is None:
                raise GuessError('showTime needs a date for a date field, e.g. showTime("2021-03-04", date)')
            w = None if window is None else duration(window)
        else:
            if isinstance(t, str) and to_time(t) is not None:
                raise GuessError("that's a date, but the field holds numbers" if field is not None
                                 else "showTime with a date needs a date field, e.g. showTime(\"2021-03-04\", date)")
            t = float(t)
            w = None if window is None else float(window)

        def ok(v):
            v = read(v)
            return v is not None and v <= t and (w is None or v > t - w)

        if field is not None:
            for n in g._nodes_list():
                n.visible = ok(field.get(n)) if field.kind == NODE else True
            for e in g._edges_list():
                ends = e._n1.visible and e._n2.visible
                e.visible = ends and (ok(field.get(e)) if field.kind == EDGE else True)
            if field.kind == EDGE:            # an edge field: a node shows when one of its edges does
                for n in g._nodes_list():
                    n.visible = any(e.visible for e in n._inc.values())
            return
        for n in g._nodes_list():
            iv = g.ranges.get(n)
            n.visible = True if iv is None else _inside(iv, t)
        for e in g._edges_list():
            iv = g.ranges.get(e)
            e.visible = e._n1.visible and e._n2.visible and (True if iv is None else _inside(iv, t))
        from .ranges import apply_timed
        apply_timed(g, t)

    session.register_command("showTime", showTime)


__all__ = ["install", "info", "to_time", "is_dates", "Node", "Edge"]
