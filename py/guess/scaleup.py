"""The network scale-up method: estimate how many people belong to a hidden
group from survey answers to "how many people do you know who are X?".

    scaleUp(filename, known, hidden, N)   network size per respondent, and the
                                          size of each hidden group with
                                          bootstrap intervals

Each respondent i answers y_ik for groups k. For groups of known size N_k
(people named Michael, teachers, ...) the answers give i's personal network
size, d_i = N * sum_k y_ik / sum_k N_k, which is also the maximum likelihood
estimate under Killworth's binomial model. A hidden group's size is then
N_h = N * sum_i y_ih / sum_i d_i: Killworth, Johnsen, McCarty, Shelley and
Bernard, "A social network approach to estimating seroprevalence in the United
States" (Social Networks 1998), and Killworth, McCarty, Bernard, Shelley and
Johnsen, "Estimation of seroprevalence, rape, and homelessness in the United
States using a social network approach" (Evaluation Review 1998).

Overdispersion per group (variance over mean of the answers, given each
respondent's network size; 1 = answers as random as Poisson draws) is a
method-of-moments stand-in for the per-group overdispersion of Zheng, Salganik
and Gelman, "How many people do you know in prison?" (JASA 2006); large values
mean that group is clustered (barrier effects, as in Maltiel, Raftery,
McCormick and Baraff, Annals of Applied Statistics 2015).
"""
import csv

import numpy as np

from .model import DOUBLE, INT, STRING, GuessError


def network_sizes(Y, sizes, N):
    """d_i = N * sum_k y_ik / sum_k N_k (NaN where a known answer is missing)."""
    return float(N) * Y.sum(1) / float(np.sum(sizes))


def hidden_size(y, d, N, method="ratio"):
    """Size of a hidden group from its answers y and network sizes d (NaN = skip)."""
    ok = ~(np.isnan(y) | np.isnan(d))
    y, d = y[ok], d[ok]
    if method == "ratio":
        return float(N) * y.sum() / d.sum() if d.sum() > 0 else np.nan
    pos = d > 0
    return float(N) * float(np.mean(y[pos] / d[pos])) if pos.any() else np.nan


def back_estimates(Y, sizes, N):
    """Each known group's size estimated from the others (leave one out)."""
    R, S = Y.sum(1), float(np.sum(sizes))
    out = []
    for k in range(Y.shape[1]):
        rest = R - Y[:, k]
        ok = ~np.isnan(rest)
        out.append(Y[ok, k].sum() * (S - sizes[k]) / rest[ok].sum() if rest[ok].sum() > 0 else np.nan)
    return np.array(out)


def overdispersion(y, mu, share=0.0):
    """Pearson variance-to-mean ratio of answers y around expected counts mu.
    share: the group's part of the known total when mu came from y itself (given
    a respondent's known total, Poisson answers have variance mu * (1 - share))."""
    ok = ~(np.isnan(y) | np.isnan(mu)) & (mu > 0)
    m = int(ok.sum())
    if m < 2 or share >= 1:
        return np.nan
    return float(np.sum((y[ok] - mu[ok]) ** 2 / (mu[ok] * (1 - share))) / (m - 1))


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    def load(filename, id):  # noqa: A002
        from .builders import _ident
        with open(filename, encoding="utf-8-sig", errors="replace", newline="") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            rows = list(csv.DictReader(fh, delimiter="\t" if sample.count("\t") > sample.count(",") else ","))
        if not rows:
            raise GuessError(f"{filename} has no rows")
        cols = list(rows[0])
        idc = id or cols[0]
        if idc not in cols:
            raise GuessError(f"no column {idc!r} (columns: {', '.join(cols)})")
        gr = session.graph
        gr.clear()
        types = {}
        for c in cols:
            if c == idc:
                continue
            vals = [num(r[c]) for r in rows if r[c] not in ("", None)]
            types[c] = (STRING if None in vals else INT if all(v == int(v) for v in vals) else DOUBLE)
            if _ident(c) not in gr.node_schema:
                gr.addNodeField(_ident(c), types[c], None)
        for a, r in enumerate(rows):
            nm = _ident(r[idc]) if _ident(r[idc]) not in gr._nodes else f"{_ident(r[idc])}_{a}"
            node = gr.addNode(nm)
            node.label = str(r[idc])
            for c, t in types.items():
                v = r[c]
                if v in ("", None):
                    continue
                setattr(node, _ident(c), v if t == STRING else int(float(v)) if t == INT else float(v))
        session.ns["randomLayout"]()
        session.scene()

    @cmd
    def scaleUp(filename=None, known=None, hidden=None, N=None, method="ratio", visibility=1.0,
                samples=1000, seed=None, id=None, name="netsize"):  # noqa: A002
        """Estimate hidden population sizes by the network scale-up method,
        from answers to "how many X do you know?". Each row of the table is a
        respondent and becomes a node with its answers as fields. Each
        respondent gets their estimated number of acquaintances:
        N * (their known answers) / (sum of known sizes). Returns a table:
        one row per group, with 95% intervals from resampling respondents;
        known groups are estimated from the others as a check, and
        `overdispersion` near 1 means answers vary as much as chance allows,
        well above 1 that the group is clustered.

        Arguments:
            filename    the survey table to read (default: use the current
                        graph's nodes and fields)
            known       a dict from answer columns to the true size of those
                        groups
            hidden      the answer column for a group of unknown size, or a
                        list of them
            N           the size of the whole population
            method      "ratio" (Killworth's estimate: N * (its answers) /
                        (all netsizes)) or "mean" (the average of each
                        respondent's own ratio)
            visibility  share of a hidden group's members whose membership
                        respondents know of, e.g. 0.7 (a number, or a dict
                        per hidden group)
            samples     how many times to resample respondents for the
                        intervals
            seed        random seed, for repeatable intervals
            id          the column holding respondents' names (default: the
                        first column)
            name        node field for each respondent's estimated number of
                        acquaintances

        Example: scaleUp("cookbooks/data/scaleup-SIMULATED.csv", known={"michael": 4800, "nurses": 9500, "postal_workers": 2200}, hidden="injects_drugs", N=1000000, seed=1)"""
        from .builders import _ident
        if not known or N is None or not hidden:
            raise GuessError("scaleUp needs known={column: size, ...}, hidden=column (or a list) and N=population")
        if method not in ("ratio", "mean"):
            raise GuessError('method is "ratio" or "mean"')
        N = float(N)
        hidden = [hidden] if isinstance(hidden, str) else list(hidden)
        kcols = [_ident(c) for c in known]
        hcols = [_ident(c) for c in hidden]
        sizes = np.array([float(v) for v in known.values()])
        if N <= 0 or (sizes <= 0).any() or (sizes >= N).any():
            raise GuessError("group sizes must be positive and smaller than N")
        if filename is not None:
            load(filename, id)
        gr = session.graph
        missing = [c for c in kcols + hcols if c not in gr.node_schema]
        if missing:
            raise GuessError(f"no node field {', '.join(missing)} (fields: {', '.join(gr.node_schema)})")
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("no respondents")

        def col(c):
            return np.array([np.nan if num(getattr(x, c)) is None else num(getattr(x, c)) for x in nodes])

        K = np.column_stack([col(c) for c in kcols])
        H = np.column_stack([col(c) for c in hcols])
        vis = {h: float(visibility.get(h, 1.0) if isinstance(visibility, dict) else visibility) for h in hidden}
        if any(not 0 < v <= 1 for v in vis.values()):
            raise GuessError("visibility is a fraction between 0 and 1")

        def estimate(Kb, Hb):
            d = network_sizes(Kb, sizes, N)
            hid = [hidden_size(Hb[:, j], d, N, method) / vis[h] for j, h in enumerate(hidden)]
            back = back_estimates(Kb, sizes, N) if len(sizes) > 1 else np.full(len(sizes), np.nan)
            return d, np.array(hid + list(back))

        d, est = estimate(K, H)
        if name not in gr.node_schema:
            gr.addNodeField(name, DOUBLE, None)
        for x, v in zip(nodes, d):
            setattr(x, name, None if np.isnan(v) else round(float(v), 1))
        rng = np.random.default_rng(seed)
        n = len(nodes)
        boot = np.array([estimate(K[i], H[i])[1] for i in (rng.integers(0, n, n) for _ in range(int(samples)))])
        lo, hi = (np.nanpercentile(boot, q, axis=0) for q in (2.5, 97.5)) if len(boot) else (est * np.nan,) * 2
        # expected answers: d_i * (group size / N); hidden groups at their uncorrected estimate
        exp_sizes = [est[j] * vis[h] for j, h in enumerate(hidden)] + list(sizes)
        shares = [0.0] * len(hidden) + list(sizes / sizes.sum())
        Y = np.column_stack([H, K])
        groups = hidden + list(known)
        rows = []
        for j, g in enumerate(groups):
            def r(v, digits=0):
                return None if np.isnan(v) else round(float(v), digits) if digits else int(round(float(v)))
            rows.append({"group": g, "kind": "hidden" if j < len(hidden) else "known",
                         "size": None if j < len(hidden) else r(sizes[j - len(hidden)]),
                         "estimate": r(est[j]), "low": r(lo[j]), "high": r(hi[j]),
                         "overdispersion": r(overdispersion(Y[:, j], d * exp_sizes[j] / N, shares[j]), 2)})
        ok = d[~np.isnan(d)]
        print(f"scale-up: {n} respondents, {len(known)} known groups (together {int(sizes.sum()):,} of N={int(N):,}); "
              f"network size mean {ok.mean():.0f}, median {np.median(ok):.0f}" if len(ok) else "no complete answers")
        if len(ok) < n:
            print(f"  {n - len(ok)} respondents left out of network sizes: a known-group answer is missing")
        for row in rows:
            what = (f"true {row['size']:,}, estimated from the other groups" if row["kind"] == "known"
                    else f"visibility {vis[row['group']]}" if vis[row["group"]] != 1 else "estimated")
            print(f"  {row['group']:<18} {row['estimate'] if row['estimate'] is not None else '-':>10}"
                  f"  (95% {row['low']}-{row['high']})  {what}; overdispersion {row['overdispersion']}")
        return table(rows)
