"""Entropy analysis of multivariate network data (Frank & Shafie 2016; R's
netropy), written from the paper and the package's documentation: node
attributes and ties turned into dyad and triad variables, univariate, bivariate
and trivariate entropies (base 2), joint entropies (mutual information),
redundancy, association graphs, prediction power and divergence tests.
"""
import itertools
import math

import numpy as np

from .model import GuessError

IDS = ("u", "v", "w")


def fname(f):
    return str(getattr(f, "name", f))


def codes(values):
    """Each value's category number (in order of first appearance)."""
    seen = {}
    return np.array([seen.setdefault(v, len(seen)) for v in values], np.int64)


def entropy(cols):
    """H of the joint outcome of one or more coded columns, in bits."""
    if not cols:
        return 0.0
    _, n = np.unique(np.stack(cols, 1), axis=0, return_counts=True)
    p = n / n.sum()
    return float(-(p * np.log2(p)).sum())


def outcomes(cols):
    return len(np.unique(np.stack(cols, 1), axis=0)) if cols else 1


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def variables(fields, data):
        """{name: coded column}: node fields over the graph's nodes, or columns of a table
        (by default all but u, v, w)."""
        if data is None:
            if not fields:
                raise GuessError("give the node fields to analyse, or data= a table from dyadVariables/triadVariables")
            gr = session.graph
            out = {}
            for f in ([fields] if isinstance(fields, str) else fields):
                fd = gr.node_schema.get(fname(f))
                if fd is None:
                    raise GuessError(f"no node field {fname(f)!r}")
                out[fd.name] = codes(fd.get(v) for v in gr._nodes_list())
            return out
        rows = getattr(data, "value", data)
        if not isinstance(rows, (list, tuple)) or not rows or not all(isinstance(r, dict) for r in rows):
            raise GuessError("data should be a table (rows of {column: value}), e.g. from dyadVariables")
        names = [fname(f) for f in ([fields] if isinstance(fields, str) else fields)] if fields else \
            [k for k in rows[0] if k not in IDS and not k.startswith("_")]
        bad = [k for k in names if k not in rows[0]]
        if bad:
            raise GuessError(f"data has no column {bad[0]!r} (columns: {', '.join(rows[0])})")
        return {k: codes(r[k] for r in rows) for k in names}

    def relations(ties):
        """{name: (directed, set of (a, b) node pairs)} for each relation."""
        if ties is None or ties is False:
            return {}
        gr = session.graph
        rel = {}
        if ties is True:
            key = None
        else:
            key = fname(ties)
            if key not in gr.edge_schema:
                raise GuessError(f"ties: no edge field {key!r} (give the field naming each edge's relation, or true)")
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            name = "tie" if key is None else str(getattr(e, key))
            d, pairs = rel.get(name, (False, set()))
            pairs.add((e._n1, e._n2))
            if not e._directed:
                pairs.add((e._n2, e._n1))
            rel[name] = (d or e._directed, pairs)
        return rel

    def node_fields(fields):
        gr = session.graph
        out = []
        for f in ([fields] if isinstance(fields, str) else fields or []):
            fd = gr.node_schema.get(fname(f))
            if fd is None:
                raise GuessError(f"no node field {fname(f)!r}")
            out.append(fd)
        return out

    def tie_code(rel, pairs):
        """A tie variable's value for ordered node pairs: an indicator per pair (undirected:
        one per unordered pair), read as a binary number."""
        directed, have = rel
        bits = [(a, b) for a, b in pairs] if directed else [(a, b) for a, b in pairs[::2]]
        return sum((p in have) << k for k, p in enumerate(reversed(bits)))

    @cmd
    def dyadVariables(fields=None, ties=None):
        """Turns node attributes and ties into dyad variables, one row per
        pair of nodes u, v (in node order), for entropy analysis (Frank &
        Shafie 2016; netropy's get_dyad_var). An attribute gives the pair of
        values "x_u,x_v"; a directed relation gives 0 (no tie), 1 (v -> u
        only), 2 (u -> v only) or 3 (both); an undirected one 0 or 1. Feed
        the table to entropies, predictionPower, divergenceTest or
        associationGraph with data=.

        Arguments:
            fields  node fields (attributes with few values)
            ties    an edge field naming each edge's relation (a variable per
                    relation), or true: all edges as one variable, "tie"

        Example: d = dyadVariables([status, gender, office], ties=relation)"""
        return table(build(fields, ties, 2))

    @cmd
    def triadVariables(fields=None, ties=None):
        """Turns node attributes and ties into triad variables, one row per
        three nodes u, v, w (in node order), for entropy analysis (Frank &
        Shafie 2016; netropy's get_triad_var). An attribute gives the three
        values "x_u,x_v,x_w"; a directed relation gives its six possible
        ties u->v, v->u, u->w, w->u, v->w, w->v read as a binary number
        (0..63); an undirected one its three, u-v, u-w, v-w (0..7). The
        number of rows grows as n^3 / 6: up to a few hundred nodes.

        Arguments:
            fields  node fields (attributes with few values)
            ties    an edge field naming each edge's relation (a variable per
                    relation), or true: all edges as one variable, "tie"

        Example: t = triadVariables([gender], ties=true)"""
        return table(build(fields, ties, 3))

    def build(fields, ties, size):
        fs, rel = node_fields(fields), relations(ties)
        if not fs and not rel:
            raise GuessError("give node fields, ties, or both")
        nodes = session.graph._nodes_list()
        if math.comb(len(nodes), size) > 2_000_000:
            raise GuessError(f"{math.comb(len(nodes), size):,} {'pairs' if size == 2 else 'triads'}: too many rows")
        rows = []
        for grp in itertools.combinations(nodes, size):
            row = dict(zip(IDS, grp))
            for fd in fs:
                row[fd.name] = ",".join(str(fd.get(v)) for v in grp)
            ordered = [p for a, b in itertools.combinations(grp, 2) for p in ((a, b), (b, a))]
            for name, r in rel.items():
                row[name] = tie_code(r, ordered)
            rows.append(row)
        return rows

    def matrix(names, cell):
        """Upper-triangular matrix rows: cell(i, j) for j >= i."""
        return [{"variable": a, **{b: (round(cell(i, j), 4) if j >= i else None) for j, b in enumerate(names)}}
                for i, a in enumerate(names)]

    @cmd
    def entropies(fields=None, data=None, measure="bivariate"):
        """Entropies of categorical variables, in bits (Frank & Shafie 2016;
        netropy's entropy_bivar, joint_entropy and entropy_trivar). The
        variables are node fields (one observation per node) or the columns
        of a table from dyadVariables or triadVariables.
          bivariate   H(X, Y) for each pair, H(X) on the diagonal. Prints the
                      redundant pairs: H(X, Y) = H(X) (to 3 decimals), so Y
                      is a function of X and one of them can go
          joint       the joint entropy J(X, Y) = H(X) + H(Y) - H(X, Y), the
                      mutual information: 0 for independent variables
          trivariate  H(X, Y, Z) for each three, a row each
        Returns a table.

        Arguments:
            fields   the variables: node fields, or columns of data (default:
                     all of data's columns)
            data     a table from dyadVariables or triadVariables (default:
                     the nodes)
            measure  "bivariate", "joint" or "trivariate"

        Example: entropies([status, gender, office], measure="joint")"""
        V = variables(fields, data)
        names = list(V)
        if measure == "trivariate":
            return table([{"X": a, "Y": b, "Z": c, "H(X,Y,Z)": round(entropy([V[a], V[b], V[c]]), 4)}
                          for a, b, c in itertools.combinations(names, 3)])
        if measure not in ("bivariate", "joint"):
            raise GuessError('measure should be "bivariate", "joint" or "trivariate"')
        H1 = [entropy([V[a]]) for a in names]
        H2 = {(i, j): entropy([V[a], V[b]]) for i, a in enumerate(names) for j, b in enumerate(names) if j > i}
        if measure == "bivariate":
            red = [f"{names[x]}-{names[y]}" for (i, j), h in H2.items()
                   for x, y in ((i, j), (j, i)) if round(h, 3) == round(H1[x], 3)]
            print("redundant (H(X,Y) = H(X)): " + ", ".join(red) if red else "no redundant variables")
            return table(matrix(names, lambda i, j: H1[i] if i == j else H2[i, j]))
        return table(matrix(names, lambda i, j: H1[i] if i == j else H1[i] + H1[j] - H2[i, j]))

    @cmd
    def predictionPower(target, fields=None, data=None):
        """How well pairs of variables predict a third (Frank & Shafie 2016;
        netropy's prediction_power): the expected conditional entropy
        EH(Z | X, Y) = H(X, Y, Z) - H(X, Y), in bits, for each pair of the
        other variables; the diagonal holds EH(Z | X) = H(X, Z) - H(X). Lower
        is a better prediction (0: Z is a function of X and Y). Returns a
        table.

        Arguments:
            target  the variable to predict (a node field or data's column)
            fields  the variables: node fields, or columns of data (default:
                    all of data's columns)
            data    a table from dyadVariables or triadVariables (default:
                    the nodes)

        Example: predictionPower(status, [gender, office, years, age])"""
        z = fname(target)
        want = None if fields is None else [fname(f) for f in ([fields] if isinstance(fields, str) else fields)]
        V = variables(want if want is None or z in want else want + [z], data)
        if z not in V:
            raise GuessError(f"no variable {z!r}")
        Z = V.pop(z)
        names = list(V)
        return table(matrix(names, lambda i, j: (entropy([V[names[i]], Z]) - entropy([V[names[i]]])) if i == j else
                            entropy([V[names[i]], V[names[j]], Z]) - entropy([V[names[i]], V[names[j]]])))

    @cmd
    def divergenceTest(x, y=None, given=None, data=None, alpha=0.05):
        """Divergence tests for categorical variables (Frank & Shafie 2016;
        netropy's div_gof). With x alone: is x uniform, D = log2 r - H(X)
        (r: its observed outcomes, df = r - 1). With y: are x and y
        independent, D = J(X, Y), df = (r_X - 1)(r_Y - 1). With given (one
        variable or a list): are they independent given those, D = H(X, Z) +
        H(Y, Z) - H(Z) - H(X, Y, Z), df = (r_X - 1)(r_Y - 1) times each
        conditioning variable's r. The
        statistic 2 n D ln 2 is about chi-squared; as netropy, it rejects
        above df + sqrt(8 df) (the critical value at alpha = 0.05) and also
        gives the chi-squared p-value. Returns a table row.

        Arguments:
            x      a variable: a node field, or a column of data
            y      a second variable (default: test x for uniformity)
            given  variables to condition on
            data   a table from dyadVariables or triadVariables (default:
                   the nodes)
            alpha  the level the p-value is judged against

        Example: divergenceTest("friend", "cowork", given="advice", data=d)"""
        from .saom import chi2_p
        zs = [] if given is None else [given] if not isinstance(given, (list, tuple)) else list(given)
        want = [fname(x)] + ([fname(y)] if y is not None else []) + [fname(z) for z in zs]
        V = variables(want, data)
        X = V[fname(x)]
        n = len(X)
        if y is None:
            if zs:
                raise GuessError("given needs y: the test is whether x and y are independent given it")
            r = outcomes([X])
            D, df, what = math.log2(r) - entropy([X]), r - 1, f"{fname(x)} uniform"
        else:
            Y, Z = V[fname(y)], [V[fname(z)] for z in zs]
            D = entropy([X] + Z) + entropy([Y] + Z) - entropy(Z) - entropy([X, Y] + Z)
            df = (outcomes([X]) - 1) * (outcomes([Y]) - 1) * math.prod(outcomes([z]) for z in Z)
            what = f"{fname(x)} independent of {fname(y)}" + (f" given {', '.join(fname(z) for z in zs)}" if zs else "")
        D = max(D, 0.0)
        chi = 2 * n * D * math.log(2)
        crit = df + math.sqrt(8 * df)
        p = chi2_p(chi, df) if df > 0 else 1.0
        return table([{"test": what, "D": round(D, 4), "chi2": round(chi, 3), "df": df, "critical": round(crit, 3),
                       "p": p, "decision": "reject" if chi > crit else "cannot reject",
                       "p < alpha": p < float(alpha)}])

    @cmd
    def associationGraph(fields=None, data=None, cutoff=0):
        """Draws the variables as a graph in a new tab (Frank & Shafie 2016;
        netropy's assoc_graph): a node per variable (its entropy in the node
        field entropy) and an edge between two variables whose joint entropy
        J (mutual information) is above cutoff, with J as its weight and
        width. An isolated variable is independent of the others; a path
        through a variable suggests the ends depend on each other through it.
        entropies(measure="joint") lists the values to pick a cutoff from.

        Arguments:
            fields  the variables: node fields, or columns of data (default:
                    all of data's columns)
            data    a table from dyadVariables or triadVariables (default:
                    the nodes)
            cutoff  the smallest J that gets an edge

        Example: associationGraph([status, gender, office, years, age], cutoff=0.15)"""
        from .builders import _ident
        from .model import DOUBLE
        V = variables(fields, data)
        names = list(V)
        H = {a: entropy([V[a]]) for a in names}
        J = {(a, b): H[a] + H[b] - entropy([V[a], V[b]]) for a, b in itertools.combinations(names, 2)}
        J = {k: j for k, j in J.items() if j > float(cutoff) + 1e-12}
        session.ns["newGraph"]("association graph")
        gr = session.graph
        gr.addNodeField("entropy", DOUBLE, 0.0)
        gr.addEdgeField("weight", DOUBLE, 1.0)
        nd = {}
        for a in names:
            nd[a] = gr.addNode(_ident(a))
            nd[a].label, nd[a].entropy = a, H[a]
        top = max(J.values(), default=1.0)
        for (a, b), j in J.items():
            e = gr.addEdge(nd[a], nd[b], False, weight=j)
            e.width = 1 + 7 * j / top
        session.ns["circleLayout"]()
        session.scene()
        print(f"{len(names)} variables, {len(J)} associations above {float(cutoff):g}")
