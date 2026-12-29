"""Binning a numeric field into ordered classes: field.bin(5, method="jenks").

The usual classification methods of thematic maps and charts:
  quantile   about the same number of elements in each bin (the default)
  equal      bins of equal width
  log        bins of equal width on a log scale (exponential intervals; values > 0)
  jenks      natural breaks: least spread within bins (Fisher's exact optimum)
  stddev     bins one standard deviation wide, centred on the mean
  headtail   head/tail breaks for heavy tails (Jiang 2013): split at the mean,
             then again in the head, while the head stays under 40%
  pretty     round numbers (1, 2 or 5 times a power of ten) about bins apart
A list of numbers gives the cut points themselves.
"""
import bisect
import math

from .model import EDGE, NODE, STRING, GuessError

METHODS = ("quantile", "equal", "log", "jenks", "stddev", "headtail", "pretty")


def breaks(values, bins=5, method="quantile"):
    """The inner cut points (sorted) that split values into bins; a value v goes
    in bin bisect_right(cuts, v), so each bin holds lo <= v < hi."""
    vals = sorted(values)
    if not vals:
        return []
    lo, hi = vals[0], vals[-1]
    if isinstance(bins, (list, tuple)):
        return sorted({float(b) for b in bins if lo < float(b) <= hi})
    if method not in METHODS:
        raise GuessError(f"bin(..., method=...) is one of {', '.join(METHODS)}")
    k = int(bins)
    if k < 1:
        raise GuessError("bin(count): count is 1 or more")
    if lo == hi or k == 1:
        return []
    if method == "quantile":
        cuts = [_quantile(vals, i / k) for i in range(1, k)]
        cuts = [c for c in cuts if c > lo]           # ties at the bottom: no empty first bin
    elif method == "equal":
        cuts = [lo + (hi - lo) * i / k for i in range(1, k)]
    elif method == "log":
        if lo <= 0:
            raise GuessError("method=\"log\" needs values above 0 (bin only the positive ones, or use \"quantile\")")
        cuts = [lo * (hi / lo) ** (i / k) for i in range(1, k)]
    elif method == "jenks":
        cuts = _jenks(vals, k)
    elif method == "stddev":
        mean = sum(vals) / len(vals)
        sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
        cuts = [mean + sd * (j - k / 2) for j in range(1, k)] if sd > 0 else []
    elif method == "headtail":
        cuts, part = [], vals
        while len(cuts) < k - 1 and len(part) > 1:
            mean = sum(part) / len(part)
            head = [v for v in part if v > mean]
            if not head or len(head) / len(part) > 0.4:
                break
            cuts.append(mean)
            part = head
    else:  # pretty
        step = _nice((hi - lo) / k)
        first = math.floor(lo / step) * step
        cuts = [first + step * i for i in range(1, k + 2) if lo < first + step * i < hi]   # the maximum stays in the top bin
    return sorted({c for c in cuts if lo < c <= hi})


def _quantile(vals, q):
    pos = q * (len(vals) - 1)
    i = int(pos)
    return vals[i] if i + 1 >= len(vals) else vals[i] + (vals[i + 1] - vals[i]) * (pos - i)


def _nice(x):
    p = 10 ** math.floor(math.log10(x))
    return next(m * p for m in (1, 2, 5, 10) if m * p >= x)


def _jenks(vals, k):
    """Fisher's optimal partition of the sorted values into k classes (least
    total squared deviation), on the distinct values weighted by their counts."""
    xs, ws = [], []
    for v in vals:
        if xs and xs[-1] == v:
            ws[-1] += 1
        else:
            xs.append(v)
            ws.append(1)
    if len(xs) > 1000:
        # shortcut: quantile-thinned to 1000 points (O(k n^2)); exact Jenks for very many distinct values is slow in the browser
        idx = sorted({round(i * (len(xs) - 1) / 999) for i in range(1000)})
        xs2, ws2, start = [], [], 0
        for j, i in enumerate(idx):
            end = idx[j + 1] if j + 1 < len(idx) else len(xs)
            w = sum(ws[start:end])
            xs2.append(sum(x * c for x, c in zip(xs[start:end], ws[start:end])) / w)
            ws2.append(w)
            start = end
        xs, ws = xs2, ws2
    n = len(xs)
    k = min(k, n)
    if k <= 1:
        return []
    # prefix sums for the weighted sum of squared deviations of xs[i:j]
    W, S, Q = [0.0], [0.0], [0.0]
    for x, w in zip(xs, ws):
        W.append(W[-1] + w)
        S.append(S[-1] + w * x)
        Q.append(Q[-1] + w * x * x)

    def ssd(i, j):
        w = W[j] - W[i]
        s = S[j] - S[i]
        return Q[j] - Q[i] - s * s / w

    inf = float("inf")
    cost = [[inf] * (n + 1) for _ in range(k + 1)]
    back = [[0] * (n + 1) for _ in range(k + 1)]
    cost[0][0] = 0.0
    for c in range(1, k + 1):
        for j in range(c, n + 1):
            best, arg = inf, c - 1
            for i in range(c - 1, j):
                v = cost[c - 1][i] + ssd(i, j)
                if v < best:
                    best, arg = v, i
            cost[c][j], back[c][j] = best, arg
    starts, j = [], n
    for c in range(k, 0, -1):
        i = back[c][j]
        starts.append(i)
        j = i
    return sorted(xs[i] for i in starts if i > 0)


def _fmt(v, digits):
    """v to `digits` significant figures, with thousands separators: 23,100,000; 0.746."""
    if v == 0:
        return "0"
    r = float(f"{v:.{digits}g}")
    decimals = max(0, digits - 1 - math.floor(math.log10(abs(r))))
    out = f"{r:,.{decimals}f}"
    return out.rstrip("0").rstrip(".") if decimals else out


def range_labels(cuts, lo, hi, integer, right=False):
    """One label per bin ("3–9", "10–57"; 0.25–1.5 for decimals), in order;
    right: bins hold their upper cut, not their lower."""
    edges = [lo] + list(cuts) + [hi]
    if integer:
        out = []
        for i in range(len(edges) - 1):
            a = lo if i == 0 else math.floor(edges[i]) + 1 if right else math.ceil(edges[i])
            b = hi if i == len(edges) - 2 else math.floor(edges[i + 1]) if right else math.ceil(edges[i + 1]) - 1
            out.append(f"{a}" if a == b else f"{a}–{b}")
        return out
    for digits in range(3, 12):
        ends = [(_fmt(edges[i], digits), _fmt(edges[i + 1], digits)) for i in range(len(edges) - 1)]
        out = [a if a == b else f"{a}–{b}" for a, b in ends]
        if len(set(out)) == len(out):
            return out
    return out


def bin_field(field, bins=5, method="quantile", name=None, right=False, labels=None):
    """Store the bin of each element's value in a new text field (name: field_bin)
    whose values sort in bin order; returns that field."""
    from .model import DOUBLE, INT
    if field.type not in (INT, DOUBLE):
        raise GuessError(f"{field.name}.bin(): {field.name} isn't numeric (its values are already classes)")
    g = field.graph
    els = field.elements()
    pairs = [(e, field.get(e)) for e in els]
    vals = [v for _, v in pairs if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
    if not vals:
        raise GuessError(f"{field.name} has no numbers to bin")
    cuts = breaks(vals, bins, method)
    lo, hi = min(vals), max(vals)
    integer = all(float(v).is_integer() for v in vals) and all(float(c).is_integer() for c in cuts if c is not None) \
        or field.type == INT
    names = range_labels(cuts, int(lo) if integer else lo, int(hi) if integer else hi, integer, right)
    if labels is not None:
        if isinstance(labels, str) or len(labels) != len(names):
            raise GuessError(f"{field.name}.bin(): labels= needs a list of {len(names)} names, one per bin")
        names = [str(x) for x in labels]
    out = str(name or f"{field.name}_bin")
    add = g.addNodeField if field.kind == NODE else g.addEdgeField
    schema = g.node_schema if field.kind == NODE else g.edge_schema
    f = schema.get(out)
    if f is None or f.builtin:
        if f is not None:
            raise GuessError(f"{out} is a built-in field; give another name=")
        f = add(out, STRING, None)
    counts = [0] * len(names)
    for e, v in pairs:
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            i = (bisect.bisect_left if right else bisect.bisect_right)(cuts, v)
            if i == len(names):          # the maximum sits on the last cut (log/pretty): it belongs to the last bin
                i -= 1
            counts[i] += 1
            f.set(e, names[i])
        else:
            f.set(e, None)
    keep = [n for n, c in zip(names, counts) if c]
    f.categorical = True
    f._order, f.ranked = keep, True      # the bins' order, low to high (colorize, resize, legends use it)
    how = f"cut at {', '.join(_fmt(c, 4) for c in cuts)}" if isinstance(bins, (list, tuple)) else f"by {method}"
    fewer = "" if isinstance(bins, (list, tuple)) or len(keep) >= int(bins) else \
        f" (fewer than {bins}: " + {"quantile": "many equal values", "headtail": "the head stopped getting smaller",
                                     "jenks": "too few distinct values"}.get(method, "the others were empty") + ")"
    print(f"{out}: {len(keep)} bins {how}{fewer}: " + ", ".join(f"{n} ({c})" for n, c in zip(names, counts) if c))
    return f
