"""Color handling, following com/hp/hpl/guess/ui/Colors.java.

GUESS stores colors as strings: a name ("red"), or "r,g,b" / "r,g,b,a".
Names are case-insensitive; the CSS color names work too (the 2006 names win
where both have one). We additionally accept "#rrggbb".
"""
import random as _random

from ._colortable import NAMED
from ._webcolors import WEB

COLORS = {}
for _name, _rgb in NAMED.items():
    COLORS[_name.lower()] = _rgb + (255,)
# the CSS color names too; the 2006 names keep their own colors where both have one
for _name, _hex in WEB.items():
    COLORS.setdefault(_name, ((_hex >> 16) & 255, (_hex >> 8) & 255, _hex & 255, 255))

# names colorNames() added to COLORS (name -> rgba), and GUESS's own colors for the
# names it gave another color (gray, orange ...), put back by colorNames("default").
# shortcut: one set per process, not per session; fine for the one-session browser, per-session if needed
ADDED = {}
_GUESS = {}


def _shared():
    from ._rcolors import R
    return {k for k, h in R.items() if k in COLORS and COLORS[k][:3] != ((h >> 16) & 255, (h >> 8) & 255, h & 255)}


SHARED = _shared()       # names R gives another color: what they mean depends on the mode


def file_value(v):
    """A color for an exported file: a name in SHARED as r,g,b in the current mode."""
    if isinstance(v, str) and v.strip().lower() in SHARED:
        return "%d,%d,%d" % COLORS[v.strip().lower()][:3]
    return v


def set_names(mode):
    """Load ("r": R's colors() names, R's color where a name is in both) or drop
    ("default") them, restoring GUESS's colors. Returns the names added."""
    for name in ADDED:
        COLORS.pop(name, None)
    ADDED.clear()
    COLORS.update(_GUESS)
    _GUESS.clear()
    if mode == "r":
        from ._rcolors import R
        for name, h in R.items():
            c = ((h >> 16) & 255, (h >> 8) & 255, h & 255, 255)
            if name not in COLORS:
                ADDED[name] = COLORS[name] = c
            elif COLORS[name] != c:
                _GUESS[name], COLORS[name] = COLORS[name], c
    return list(ADDED)


class Color(str):
    """A color (``red``, or a value read from n.color). Behaves as a string;
    compares by the color it means, so n.color == red holds whether the field
    says "red", "255,0,0" or "#ff0000"; .alpha(), .lighter() and .darker() make
    variations."""

    __slots__ = ()

    def __repr__(self):
        return str(self)

    def __eq__(self, other):
        if isinstance(other, str):
            a, b = parse(self), parse(other)
            if a is not None and b is not None:
                return a == b
        return str.__eq__(self, other)

    def __ne__(self, other):
        r = self.__eq__(other)
        return r if r is NotImplemented else not r

    __hash__ = str.__hash__

    def _rgba(self):
        c = parse(self)
        if c is None:
            raise ValueError(f"not a color: {str(self)!r}")
        return c

    @staticmethod
    def _make(r, g, b, a):
        return Color(f"{r},{g},{b}" if a == 255 else f"{r},{g},{b},{a}")

    def alpha(self, a):
        """red.alpha(80): the same color, partly transparent (0 clear .. 255 opaque;
        a fraction such as 0.3 also works)."""
        r, g, b, _a = self._rgba()
        a = float(a)
        a = round(a * 255) if 0 < a <= 1 and not float(a).is_integer() else int(a)
        return Color._make(r, g, b, max(0, min(255, a)))

    def lighter(self, amount=0.3):
        """red.lighter(0.3): 30% of the way to white."""
        r, g, b, a = self._rgba()
        t = float(amount)
        return Color._make(*(round(v + (255 - v) * t) for v in (r, g, b)), a)

    def darker(self, amount=0.3):
        """red.darker(0.3): 30% of the way to black."""
        r, g, b, a = self._rgba()
        t = float(amount)
        return Color._make(*(round(v * (1 - t)) for v in (r, g, b)), a)


def parse(value, default=None):
    """Return (r, g, b, a) for a GUESS color value, or ``default`` if invalid."""
    if value is None:
        return default
    if isinstance(value, (tuple, list)) and len(value) in (3, 4):
        parts = [int(v) for v in value]
        return _clamp(parts + [255] * (4 - len(parts)))
    s = str(value).strip().lower()
    if s in COLORS:
        return COLORS[s]
    if s.startswith("#") and len(s) in (7, 9):
        try:
            parts = [int(s[i:i + 2], 16) for i in range(1, len(s), 2)]
        except ValueError:
            return default
        return _clamp(parts + [255] * (4 - len(parts)))
    toks = s.replace(",", " ").split()
    if len(toks) in (3, 4):
        try:
            parts = [int(float(t)) for t in toks]
        except ValueError:
            return default
        return _clamp(parts + [255] * (4 - len(parts)))
    return default


def _clamp(parts):
    return tuple(max(0, min(255, p)) for p in parts)


def is_color(value):
    return parse(value) is not None


def normalize(value):
    """Validate a color for storage; returns the stored string form."""
    if isinstance(value, (tuple, list)):
        return ",".join(str(v) for v in parse(value))
    c = ADDED.get(str(value).strip().lower())
    if c is not None:            # stored as r,g,b, so files and sessions read anywhere
        return "%d,%d,%d" % c[:3]
    if parse(value) is None:
        raise ValueError(f"invalid color: {value!r}")
    return str(value)


def to_rgba_int(value, default=(0, 0, 0, 255)):
    """Pack as 0xRRGGBB and alpha (0..1) for the renderer."""
    r, g, b, a = parse(value, default)
    return (r << 16) | (g << 8) | b, round(a / 255, 3)


def randomColor(alpha=None):
    """A random color as an "r,g,b" string.

    Arguments:
        alpha  opacity from 0 to 255, added as a fourth part "r,g,b,a"
               (default: none, an opaque "r,g,b")"""
    r, g, b = (_random.randrange(255) for _ in range(3))
    if alpha is None:
        return f"{r},{g},{b}"
    return f"{r},{g},{b},{int(alpha)}"


def averageColor(c1, c2):
    """The color halfway between two colors, as an "r,g,b,a" string.

    Arguments:
        c1  first color (a name, "r,g,b", "#rrggbb" and so on)
        c2  second color"""
    a = parse(c1, (0, 0, 0, 255))
    b = parse(c2, (255, 255, 255, 255))
    return ",".join(str(int((x + y) / 2)) for x, y in zip(a, b))


def generateColors(*args, palette=None, count=None):
    """Colors along a gradient, generateColors(start, end, count) or
    generateColors(start, middle, end, count), or colors from a named
    palette, generateColors("viridis", 8) (see palettes).

    Arguments:
        palette  name of a color palette (see palettes), instead of giving
                 it first
        count    how many colors, instead of giving it last

    Example: generateColors(palette="viridis", count=8)"""
    if palette is not None:
        args = (palette,) + args
    if count is not None:
        args = args + (count,)
    if len(args) == 2:
        from . import scales
        return scales.get(args[0]).colors(int(args[1]))
    if len(args) == 3:
        start, end, n = args
        return _gradient(parse(start, (255, 0, 0, 255)), parse(end, (0, 0, 255, 255)), int(n))
    if len(args) == 4:
        start, middle, end, n = args
        n = int(n)
        first = n // 2 + n % 2
        a = _gradient(parse(start, (255, 0, 0, 255)), parse(middle, (0, 255, 0, 255)), first)
        b = _gradient(parse(middle, (0, 255, 0, 255)), parse(end, (0, 0, 255, 255)), n - first + 1)
        return a + b[1:]
    raise TypeError("generateColors(start, [middle,] end, count)")


def _gradient(c1, c2, n):
    if n <= 0:
        return []
    if n == 1:
        return [",".join(str(v) for v in c1)]
    out = []
    for i in range(n):
        p = i / (n - 1)
        out.append(",".join(str(int(max(0, min(255, a + (b - a) * p)))) for a, b in zip(c1, c2)))
    return out


# --------------------------------------------------------------------------
# Distinct categorical palettes: a curated palette first (CURATED), then (after
# Gephi's PaletteGenerator / iWantHue) k-means in CIE Lab over in-gamut colors of
# moderate chroma and lightness, around the curated ones held fixed, ordered so each
# next color is as far as possible from the ones before.
# --------------------------------------------------------------------------

_PALETTE_CACHE = {}


def _lab_candidates():
    import numpy as np
    L, A, B = np.meshgrid(np.arange(35, 81, 2.5), np.arange(-90, 91, 3.0),
                          np.arange(-90, 91, 3.0), indexing="ij")
    L, A, B = L.ravel(), A.ravel(), B.ravel()
    C = np.hypot(A, B)
    keep = (C >= 30) & (C <= 85)
    L, A, B = L[keep], A[keep], B[keep]
    rgb = _lab_to_rgb(L, A, B)
    ok = ((rgb >= 0) & (rgb <= 1)).all(1)
    return np.stack([L[ok], A[ok], B[ok]], 1), rgb[ok]


def _lab_to_rgb(L, A, B):
    import numpy as np
    fy = (L + 16) / 116
    fx = fy + A / 500
    fz = fy - B / 200

    def finv(t):
        t3 = t ** 3
        return np.where(t3 > 0.008856, t3, (t - 16 / 116) / 7.787)

    X, Y, Z = 0.95047 * finv(fx), finv(fy), 1.08883 * finv(fz)
    lin = np.stack([3.2406 * X - 1.5372 * Y - 0.4986 * Z,
                    -0.9689 * X + 1.8758 * Y + 0.0415 * Z,
                    0.0557 * X - 0.2040 * Y + 1.0570 * Z], 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.abs(lin) ** (1 / 2.4) - 0.055)


_DISTINCT_MAX = 256

# The first categorical colors: Tableau 10 (Maureen Stone's 2016 set), chosen by hand for even
# weight and clear names; visible on light and dark grounds
CURATED = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f",
           "#edc948", "#b07aa1", "#ff9da7", "#9c755f", "#bab0ac"]


def _rgb_to_lab(rgb):
    """sRGB rows (0..1) to CIE Lab (D65): the inverse of _lab_to_rgb."""
    import numpy as np
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    X = (0.4124 * lin[:, 0] + 0.3576 * lin[:, 1] + 0.1805 * lin[:, 2]) / 0.95047
    Y = 0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2]
    Z = (0.0193 * lin[:, 0] + 0.1192 * lin[:, 1] + 0.9505 * lin[:, 2]) / 1.08883

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(X), f(Y), f(Z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], 1)


def distinctColors(count, seed=1):
    """Clearly different colors (as "r,g,b" strings): the categorical
    palette colorize(field) uses. The first 10 are Tableau 10, a palette
    chosen by hand; more are picked to stay as different as possible from
    those and from each other.

    Arguments:
        count  how many colors (past 256 the 256 repeat)
        seed   random seed for picking them (the same seed gives the same
               palette)"""
    import numpy as np
    count = int(count)
    if count <= 0:
        return []
    if count > _DISTINCT_MAX:
        # shortcut: past _DISTINCT_MAX colours cycle (more aren't told apart and k-means grows with k)
        base = distinctColors(_DISTINCT_MAX, seed)
        return [base[i % _DISTINCT_MAX] for i in range(count)]
    key = (count, seed)
    if key in _PALETTE_CACHE:
        return list(_PALETTE_CACHE[key])
    first = [",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5)) for h in CURATED]
    if count <= len(first):
        return first[:count]
    if "cand" not in _PALETTE_CACHE:
        _PALETTE_CACHE["cand"] = _lab_candidates()
    lab, rgb = _PALETTE_CACHE["cand"]
    rng = np.random.default_rng(seed)
    f = len(first)
    k = min(count, len(lab))
    # the curated colors are fixed centers; k-means++ seeds the rest away from them, then Lloyd
    # iterations move only the rest
    cent = list(_rgb_to_lab(np.array([[int(v) / 255 for v in c.split(",")] for c in first])))
    d2 = np.min([((lab - c) ** 2).sum(1) for c in cent], 0)
    for _ in range(f, k):
        cent.append(lab[rng.choice(len(lab), p=d2 / d2.sum())] if d2.sum() > 0 else lab[rng.integers(len(lab))])
        d2 = np.minimum(d2, ((lab - cent[-1]) ** 2).sum(1))
    cent = np.array(cent)
    for _ in range(25):
        lab_c = np.concatenate([((lab[i:i + 2048, None, :] - cent[None, :, :]) ** 2).sum(2).argmin(1)
                                for i in range(0, len(lab), 2048)])   # in row blocks: bounded memory
        new = cent.copy()
        for j in range(f, k):
            members = lab[lab_c == j]
            if len(members):
                new[j] = members.mean(0)
        if np.allclose(new, cent):
            break
        cent = new
    # snap each new center to its nearest in-gamut candidate
    idx = np.concatenate([((lab[:, None, :] - cent[None, j:j + 16, :]) ** 2).sum(2).argmin(0)
                          for j in range(f, k, 16)])
    cols, lab_sel = rgb[idx], lab[idx]
    # order: the curated colors as given, then each next one farthest from those before
    dist = np.min([((lab_sel - c) ** 2).sum(1) for c in cent[:f]], 0)
    order = []
    while len(order) < k - f:
        dist[order] = -1
        j = int(dist.argmax())
        order.append(j)
        dist = np.minimum(dist, ((lab_sel - lab_sel[j]) ** 2).sum(1))
    out = first + [",".join(str(int(round(v * 255))) for v in cols[j]) for j in order]
    # more groups than candidates (thousands): cycle
    out = [out[i % len(out)] for i in range(count)]
    _PALETTE_CACHE[key] = out
    return list(out)


def mix_stops(stops, t):
    """Color at fraction t (0..1) along a gradient through the (r,g,b,a) stops."""
    t = min(max(float(t), 0.0), 1.0)
    seg = t * (len(stops) - 1)
    i = min(int(seg), len(stops) - 2)
    k = seg - i
    a, b = stops[i], stops[i + 1]
    return ",".join(str(int(round(x + (y - x) * k))) for x, y in zip(a, b))


def install(session):
    def colorNames(mode="default"):
        """Which color names GUESS knows besides its own: "r" loads R's 657
        colors() names (grey66, firebrick3, steelblue4 ...), "default" drops
        them. A name in both (gray, orange, purple ...) has R's color in R mode
        and GUESS's again after "default"; nodes colored by it follow, and
        exported files write it as r,g,b in the current mode. A
        new name is usable bare (grey66) unless a field, command or variable has
        it, and always quoted ("grey66"); colors set by the new names are stored
        as r,g,b, so exported files read anywhere. Settings → Console → R color
        names runs colorNames("r") at start-up.

        Arguments:
            mode  "r" (R's colors()) or "default" (GUESS's names only)

        Example: colorNames("r")"""
        session.set_color_names(mode)

    session.register_command("colorNames", colorNames)
