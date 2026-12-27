"""One shape for statistical results: fit >> table (or table(fit)) gives a row per
parameter or statistic with the columns effect, estimate, se, t or z, p, lower, upper,
then the method's own; compareModels([m1, m2]) lines up several fits."""
from .model import GuessError

HINT = "rows: fit >> table"

# older column names, still readable: fit.table[0]["std.error"]
ALIASES = {"term": "effect", "std.error": "se", "t-ratio": "tratio", "mean": "estimate", "sd": "se",
           "2.5%": "lower", "97.5%": "upper", "mean lo": "lower", "mean hi": "upper", "one-step": "onestep",
           "coef": "estimate"}


class Row(dict):
    """A result row: a dict whose older column names (ALIASES) still read."""

    def __missing__(self, k):
        if k in ALIASES:
            return self[ALIASES[k]]
        raise KeyError(k)

    def __contains__(self, k):
        return dict.__contains__(self, k) or (k in ALIASES and dict.__contains__(self, ALIASES[k]))

    def get(self, k, default=None):
        try:
            return self[k]
        except KeyError:
            return default


def _coef_row(name, v):
    first = {"effect": name, "estimate": v.get("coef")}
    first.update({c: v[c] for c in ("se", "t", "z", "p") if c in v})
    return Row(first, **{c: x for c, x in v.items() if c not in first and c != "coef"})


def rows_of(x):
    """x's rows in the shared shape, or None when x isn't a statistical result: an object with
    rows() (fits), or a dict with "coefficients" ({term: {coef, se, z, p, ...}}, as
    qapRegression, nodeRegression, networkRegression and relationalEvents return)."""
    if callable(getattr(type(x), "rows", None)):        # on the type: Node and Field read any attribute
        return x.rows()
    if isinstance(x, dict) and isinstance(x.get("coefficients"), dict) \
            and all(isinstance(v, dict) and "coef" in v for v in x["coefficients"].values()):
        return [_coef_row(k, v) for k, v in x["coefficients"].items()] + \
               [_coef_row(k, v) for k, v in x.items() if k != "coefficients" and isinstance(v, dict) and "coef" in v]
    return None


def _model_stats(x):
    """n, log-likelihood, AIC and BIC where the fit has them."""
    get = (lambda k: x.get(k)) if isinstance(x, dict) else (lambda k: getattr(x, k, None))  # noqa: E731
    nodes = get("nodes")
    n = len(nodes) if isinstance(nodes, (list, tuple)) else nodes
    if n is None:
        n = get("events") or get("dyads")
    if n is None and getattr(x, "_sim", None) is not None:          # a saom fit: its actors
        n = getattr(x._sim[0], "n", None)
    ll = get("loglik")
    return {"n": n, "log-likelihood": get("logLik") if ll is None else ll,
            "AIC": get("aic"), "BIC": get("bic")}


def install(session):
    def compareModels(fits, names=None):
        """Lines up several fits (ergm, saom, bergm, qapRegression, ...) in one
        table: a row per effect, with each model's estimate and standard
        error side by side ("m1 estimate", "m1 se", ...; empty where a model
        doesn't have the effect), then rows for n, log-likelihood, AIC and
        BIC where the fits have them. Show it with >> table.

        Arguments:
            fits   a list of fits
            names  a name per fit for the column headers (default m1, m2, ...)

        Example: compareModels([m1, m2], names=["edges", "edges + mutual"]) >> table"""
        from .outformats import Rows, to_format
        fits = list(fits)
        names = [f"m{i + 1}" for i in range(len(fits))] if names is None else [str(n) for n in names]
        if len(names) != len(fits):
            raise GuessError(f"compareModels: {len(fits)} fits but {len(names)} names")
        got = []
        for i, f in enumerate(fits):
            rows = rows_of(f)
            if rows is None:
                raise GuessError(f"compareModels: fit {i + 1} ({type(f).__name__}) isn't a model fit")
            got.append({r["effect"]: r for r in rows})
        effects = list(dict.fromkeys(k for g in got for k in g))
        out = []
        for e in effects:
            row = Row(effect=e)
            for nm, g in zip(names, got):
                r = g.get(e, {})
                row[f"{nm} estimate"], row[f"{nm} se"] = r.get("estimate"), r.get("se")
            out.append(row)
        stats = [_model_stats(f) for f in fits]
        for k in ("n", "log-likelihood", "AIC", "BIC"):
            if any(s[k] is not None for s in stats):
                row = Row(effect=k)
                for nm, s in zip(names, stats):
                    v = s[k]
                    row[f"{nm} estimate"], row[f"{nm} se"] = (round(v, 2) if isinstance(v, float) else v), None
                out.append(row)
        return Rows(out, to_format(session, "table"))

    session.register_command("compareModels", compareModels)
