"""Built-in color scales: ColorBrewer, viridis and friends, turbo, rainbow,
Tableau and d3's categorical schemes (data in _colorscales.py, made by
py/tools/gen_colorscales.mjs from d3-scale-chromatic and Vega).

A scale is named by a string anywhere GUESS takes one: colorBy(degree,
"viridis"), colorize(dept, "Set2"), generateColors("RdBu", 7),
GradientLegend("magma", 0, 10). Names ignore case, spaces, dashes and
underscores; a trailing "_r" reverses the scale ("viridis_r").
"""
import difflib
import re

from . import colors
from ._colorscales import DISCRETE, SCALES
from .model import GuessError, note

# Pajek's partition colors, in Pajek's order (class 0 cyan, 1 yellow, 2 lime green, 3 red, ... 39 Gray70;
# Pajek manual, "Colors in Pajek"). colorize gives whole-number classes the color of their number
SCALES["pajek"] = ("categorical", "Pajek", " ".join([
    "#00ffff", "#ffff00", "#7fff00", "#ff0000", "#0000ff", "#ffd8f2", "#ffffff", "#ff6321",
    "#8c23ff", "#606dc4", "#1ef9a3", "#009900", "#808080", "#000000", "#800000", "#ccffb2",
    "#ffff99", "#ff00ff", "#007091", "#ffb528", "#ff0a9b", "#00e000", "#ff779e", "#d8f2ff",
    "#d8ff4f", "#ff84ff", "#e5ffcc", "#ccccff", "#59ddff", "#ffd9bc", "#db9370", "#ccffff",
    "#d8d8d8", "#666666", "#a5a5a5", "#3f3f3f", "#e5e5e5", "#262626", "#bfbfbf", "#595959"]))

# GUESS's default for numbers: the middle half of plasma (purple, pink, orange).
# Both ends stay visible on a white and on a dark background (about 2:1 or more),
# which the full scale's near-black and near-yellow ends don't
SCALES["plasma_mid"] = ("sequential", "GUESS", " ".join(SCALES["plasma"][2].split()[8:25]))

# other names for the same scales (Vega's long names, matplotlib's)
ALIASES = {
    "bluegreen": "BuGn", "bluepurple": "BuPu", "greenblue": "GnBu", "orangered": "OrRd",
    "purplebluegreen": "PuBuGn", "purpleblue": "PuBu", "purplered": "PuRd", "redpurple": "RdPu",
    "yellowgreenblue": "YlGnBu", "yellowgreen": "YlGn", "yelloworangebrown": "YlOrBr",
    "yelloworangered": "YlOrRd", "brownbluegreen": "BrBG", "purplegreen": "PRGn",
    "pinkyellowgreen": "PiYG", "purpleorange": "PuOr", "redblue": "RdBu", "redgrey": "RdGy",
    "redgray": "RdGy", "redyellowblue": "RdYlBu", "redyellowgreen": "RdYlGn",
    "grays": "Greys", "greys": "Greys", "cubehelixdefault": "cubehelix",
    "tab10": "category10", "tab20": "category20", "d3": "category10",
}


def _key(name):
    return re.sub(r"[\s_\-]", "", str(name)).lower()


_BY_KEY = {_key(n): n for n in SCALES}
_BY_KEY.update({_key(a): n for a, n in ALIASES.items()})


def _rgba(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)


class ColorScale:
    """A color scale: scale.at(0.3) is the color 30% of the way along,
    scale.colors(5) five colors from it (a categorical scheme's first five;
    for ColorBrewer scales, ColorBrewer's own 5-class scheme), and
    scale.reversed() runs the other way."""

    def __init__(self, name, kind, source, hexes, reverse=False):
        self.name, self.kind, self.source = name, kind, source
        self._hex = list(hexes)
        self.reverse = reverse
        self.stops = [_rgba(h) for h in (self._hex[::-1] if reverse else self._hex)]

    @property
    def categorical(self):
        return self.kind == "categorical"

    def at(self, t):
        """The color at fraction t (0..1) along the scale."""
        if self.categorical:
            return colors.Color(_hex_to_text(self.stops[int(t * (len(self.stops) - 1) + 0.5)]))
        c = colors.mix_stops(self.stops, t)
        return colors.Color(c[:-4] if c.endswith(",255") and c.count(",") == 3 else c)

    def colors(self, n=None):
        """n colors from the scale: a categorical scheme's first n (repeating
        if it has fewer); ColorBrewer's n-class scheme when there is one;
        otherwise n evenly spaced along it. colors() with no n: the scale's own
        colors (all of a categorical scheme's, in order)."""
        n = len(self.stops) if n is None else int(n)
        if n <= 0:
            return []
        if self.categorical:
            return [colors.Color(_hex_to_text(self.stops[i % len(self.stops)])) for i in range(n)]
        brewer = DISCRETE.get(self.name, {}).get(n) if self.kind != "cyclical" else None
        if brewer:
            hexes = brewer.split()
            if self.reverse:
                hexes = hexes[::-1]
            return [colors.Color(_hex_to_text(_rgba(h))) for h in hexes]
        if n == 1:
            return [self.at(0.5)]
        if self.kind == "cyclical":           # the ends are the same color: don't use both
            return [self.at(i / n) for i in range(n)]
        return [self.at(i / (n - 1)) for i in range(n)]

    def reversed(self):
        """The same scale, running the other way."""
        return ColorScale(self.name, self.kind, self.source, self._hex, not self.reverse)

    def trim(self, lo=0.25, hi=0.75):
        """Only the part of the scale from fraction lo to hi (0..1), as a scale
        of its own: palette("plasma").trim(0.25, 0.75) drops the near-black and
        near-yellow ends. As a name: "plasma[0.25:0.75]"."""
        lo, hi = float(lo), float(hi)
        if self.categorical:
            raise GuessError(f"{self.label} is a list of separate colors: pick some with .colors(n) instead of trimming it")
        if not 0 <= lo < hi <= 1:
            raise GuessError(f"trim({lo:g}, {hi:g}): give two fractions with 0 <= lo < hi <= 1")
        n = max(2, round((len(self.stops) - 1) * (hi - lo)) + 1)
        hexes = ["#%02x%02x%02x" % colors.parse(self.at(lo + (hi - lo) * i / (n - 1)))[:3] for i in range(n)]
        return ColorScale(f"{self.label}[{lo:g}:{hi:g}]", self.kind, self.source, hexes)

    def __len__(self):
        return len(self.stops)

    def preview(self, n=None):
        """The colors shown when the scale is printed."""
        if self.categorical:
            return self.colors(len(self.stops) if n is None else n)
        return [self.at(i / 10) for i in range(11)] if n is None else self.colors(n)

    def __repr__(self):
        return f"<palette {self.label} ({self.kind})>"

    @property
    def label(self):
        return self.name + ("_r" if self.reverse else "")

    def __eq__(self, other):
        return isinstance(other, ColorScale) and (self.name, self.reverse) == (other.name, other.reverse)

    def __hash__(self):
        return hash((self.name, self.reverse))


def _hex_to_text(c):
    return ",".join(str(v) for v in c[:3])


def _palette(name, cols, kind="categorical"):
    """A ColorScale from a list of GUESS colors (names, "#hex", "r,g,b"), or None if
    any isn't a color (a bare number is not: [255, 0, 0] is one color, not three)."""
    from .colors import parse
    parsed = [None if isinstance(c, (int, float)) else parse(c) for c in cols]
    if not parsed or None in parsed:
        return None
    return ColorScale(name, kind, "yours", ["#%02x%02x%02x" % p[:3] for p in parsed])


def find(name):
    """The ColorScale called name (or made from a list of colors), or None."""
    if isinstance(name, ColorScale):
        return name
    if isinstance(name, (list, tuple)):
        return _palette("your colors", name)
    if not isinstance(name, str):
        return None
    m = re.fullmatch(r"\s*(.+?)\s*\[\s*([\d.]+)\s*:\s*([\d.]+)\s*\]\s*(?:[_\-\s.]r)?\s*", name, re.I)
    if m:                                # "plasma[0.25:0.75]": part of a scale; a trailing _r reverses the part
        base = find(m.group(1))
        if base is None:
            return None
        part = base.trim(m.group(2), m.group(3))
        return part.reversed() if re.search(r"\][_\-\s.]r\s*$", name, re.I) else part
    k = _key(name)
    rev = False
    if k not in _BY_KEY and k.endswith("r") and k[:-1] in _BY_KEY and re.search(r"[_\-\s.]r$", str(name), re.I):
        k, rev = k[:-1], True
    real = _BY_KEY.get(k)
    if real is None:
        return None
    kind, src, hexes = SCALES[real]
    return ColorScale(real, kind, src, hexes.split(), rev)


def get(name, what="palette"):
    """The ColorScale called name; an error with suggestions if there is none."""
    s = find(name)
    if s is not None:
        return s
    near = difflib.get_close_matches(_key(name), list(_BY_KEY), n=3, cutoff=0.6)
    hint = f"; did you mean {', '.join(repr(_BY_KEY[x]) for x in near)}?" if near else ""
    raise GuessError(f"no {what} called {name!r}{hint} (palettes() lists them)")


def is_scale(x):
    return find(x) is not None


KIND_ORDER = ["sequential", "diverging", "cyclical", "categorical"]


def install(session):
    session.choices["palette"] = lambda: sorted(SCALES, key=str.lower)
    for c in ("palettes.kind", "addPalette.kind", "colorScales.kind", "addColorScale.kind"):
        session.choices[c] = KIND_ORDER
    session.choices["colorBy.transform"] = ["linear", "log", "sqrt", "rank"]
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def palette(name):
        """A palette by name: .colors() lists its colors, .at(0.3) is the color
        30% of the way along, .colors(5) five colors from it, .reversed() runs
        the other way. Anywhere a palette is taken, its name works too:
        colorBy(degree, "viridis"), colorize(dept, "Set2"),
        generateColors("RdBu", 7), GradientLegend("magma", 0, 10). Add "_r" to
        a name to reverse it ("viridis_r"), and [lo:hi] to keep part of it
        ("plasma[0.25:0.75]", the same as palette("plasma").trim(0.25, 0.75)).

        Arguments:
            name  the palette's name; palettes() lists them all

        Example: palette("viridis")"""
        return get(name)

    @cmd
    def addPalette(name, colors, kind="categorical"):
        """Add a palette of your own, usable by name anywhere a palette is:
        dept >> color(palette="100distinct"), colorize(dept, "100distinct").
        A list also works directly:
        dept >> color(palette=[red, blue, green]). Palettes you add last until the
        page is reloaded (add them again then, or keep the line in a script).

        Arguments:
            name    the palette's name
            colors  a list of colors (names, "#hex" or "r,g,b")
            kind    "categorical" (each value takes the next color, the
                    largest group first), "sequential" or "diverging"
                    (colors spread over the sorted values)

        Example: addPalette("100distinct", distinctColors(100))"""
        if kind not in KIND_ORDER:
            raise GuessError(f"addPalette(name, colors, kind): kind is one of {', '.join(KIND_ORDER)}")
        sc = _palette(str(name), list(colors), kind)
        if sc is None:
            raise GuessError("addPalette(name, colors): colors is a list of colors, such as distinctColors(100) or [red, blue]")
        old = _BY_KEY.get(_key(name))
        if old is not None and SCALES[old][1] != "yours":
            raise GuessError(f"{old!r} is a built-in palette; call yours something else")
        # shortcut: kept in this module, not in saved sessions; persist them if people rely on reloading
        SCALES[str(name)] = (kind, "yours", " ".join(sc._hex))
        _BY_KEY[_key(name)] = str(name)
        note(f"added palette {name!r} ({len(sc._hex)} {kind} colors)")
        return sc

    @cmd
    def palettes(kind=None):
        """List the built-in palettes with a preview of each: sequential
        (Blues, viridis, magma, turbo, …), diverging (RdBu, Spectral, …),
        cyclical (rainbow, sinebow) and categorical (Set2, tableau10, …).
        From ColorBrewer, d3 and Vega.

        Arguments:
            kind  list only one kind: "sequential", "diverging", "cyclical"
                  or "categorical" (default: all)

        Example: palettes("diverging")"""
        if kind is not None and kind not in KIND_ORDER:
            raise GuessError(f"palettes(kind): kind is one of {', '.join(KIND_ORDER)}")
        from .session import _color_seg
        rows = []
        names = sorted(SCALES, key=lambda n: (KIND_ORDER.index(SCALES[n][0]), SCALES[n][1] != "d3"))
        for n in names:
            k, src, _h = SCALES[n]
            if kind and k != kind:
                continue
            s = find(n)
            prev = []
            for c in s.preview():
                seg = _color_seg(c)
                if seg:
                    prev.append(seg)
            rows.append([n, k, {"g": prev}])
        session.emit({"type": "out", "gid": session.graph_gen,
                      "segs": [{"tbl": {"cols": ["name", "kind", "colours"], "rows": rows},
                                "a": f"{len(rows)} palettes"}]})

    for old, fn in (("colorScale", palette), ("colorScales", palettes), ("addColorScale", addPalette)):
        session.register_command(old, fn)          # the old names, kept for scripts

    session.ns["ColorScale"] = ColorScale
