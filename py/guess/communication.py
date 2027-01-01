"""Network communication: how signals might travel between every pair of nodes, as
communication matrices (Seguin, Sporns and Zalesky, "Brain network communication:
concepts, models and applications", Nature Reviews Neuroscience 24, 2023), and the
brain-network staples around them: module roles (Guimera and Amaral 2005), small-
worldness (Humphries and Gurney 2008), lesions and structure-function coupling.

Measures, reimplemented from the papers (as in the Brain Connectivity Toolbox, BSD):
  routing    "spl" shortest path length, "spe" its efficiency 1/spl, "hops";
             "navigation" greedy routing by distance in space (Seguin et al. 2018)
  diffusion  "mfpt" mean first passage time of a random walk, "diffusion" 1/mfpt
             (Goni et al. 2013), "communicability" (Estrada and Hatano 2008; weighted
             as Crofts and Higham 2009)
  mixed      "search" search information, "transitivity" path transitivity
             (Goni et al. 2014)
Direction is ignored: an edge carries signals both ways.
"""
import math
import re

import numpy as np

from . import igr
from .structure import rewired_graph
from .model import DOUBLE, STRING, Field, GuessError, check_time, progress

MEASURES = ("spe", "spl", "hops", "navigation", "search", "transitivity", "mfpt", "diffusion", "communicability")
HIGHER = {"spe": True, "spl": False, "hops": False, "navigation": False, "search": False, "transitivity": True,
          "mfpt": False, "diffusion": True, "communicability": True}
TITLES = {"spe": "shortest path efficiency", "spl": "shortest path length", "hops": "fewest steps",
          "navigation": "navigation path length", "search": "search information (bits)",
          "transitivity": "path transitivity", "mfpt": "mean first passage time", "diffusion": "diffusion efficiency",
          "communicability": "communicability"}


class NodeMatrix:
    """A value for every ordered pair of nodes (a communication matrix). m.row(v) puts the
    values from v to every node in a node field; m.column(v) those into v; m.at(a, b) one
    value; m.mean() the mean over pairs; m.show() draws it. qapCorrelation and
    qapRegression take it as a relation."""

    def __init__(self, session, nodes, M, label):
        self._session, self.nodes, self.values, self.label = session, list(nodes), np.asarray(M, float), label
        self._index = {v: i for i, v in enumerate(self.nodes)}

    def __repr__(self):
        return f"<{self.label}: {len(self.nodes)} x {len(self.nodes)}, mean {self.mean():.4g}>"

    def _i(self, v):
        if v not in self._index:
            raise GuessError(f"{getattr(v, 'name', v)!r} isn't one of this matrix's nodes")
        return self._index[v]

    def at(self, a, b):
        x = self.values[self._i(a), self._i(b)]
        return float(x) if math.isfinite(x) else None

    def mean(self):
        off = self.values[~np.eye(len(self.nodes), dtype=bool)]
        off = off[np.isfinite(off)]
        return float(off.mean()) if len(off) else float("nan")

    def _field(self, vec, name):
        gr = self._session.graph
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        live = set(gr._nodes_list())
        for v, x in zip(self.nodes, vec):
            if v in live:
                f.set(v, float(x) if math.isfinite(x) else None)
        return f

    def row(self, v, name=None):
        """The values from v to every node, in a node field (name=; default the measure)."""
        i = self._i(v)
        vec = self.values[i].copy()
        vec[i] = np.nan
        return self._field(vec, name or re.sub(r"\W", "_", self.label.split()[0]))

    def column(self, v, name=None):
        """The values from every node to v, in a node field."""
        i = self._i(v)
        vec = self.values[:, i].copy()
        vec[i] = np.nan
        return self._field(vec, name or re.sub(r"\W", "_", self.label.split()[0]))

    def show(self, order=None, title=None):
        """Draws the matrix like showMatrix, a cell per pair."""
        return self._session.ns["showMatrix"](order=order, title=title or self.label, matrix=self)


# ---- the graph as dense matrices ----------------------------------------------------------

def dense(graph, weight="weight", length=None):
    """nodes, W (weights, 0 = no edge), L (lengths, inf = no edge): direction ignored,
    parallel edges merged (weights added, the shortest length kept). length: None for
    1/weight, "log" for -log(weight / max weight) (Goni et al. 2014), or an edge field."""
    nodes = graph._nodes_list()
    n = len(nodes)
    idx = {v: i for i, v in enumerate(nodes)}
    W = np.zeros((n, n))
    L = np.full((n, n), np.inf)
    wname = None if weight is None else str(getattr(weight, "name", weight))
    named = length is not None and not (isinstance(length, str) and length in ("log", "inverse"))
    lname = str(getattr(length, "name", length)) if named else None
    if lname and lname not in graph.edge_schema:
        raise GuessError(f"length= {lname!r} isn't an edge field (or use None for 1/weight, \"log\")")
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a == b:
            continue
        w = 1.0
        if wname is not None:
            try:
                w = float(e._vals.get(wname, 1.0))
            except (TypeError, ValueError):
                w = 1.0
            if not math.isfinite(w) or w <= 0:
                continue
        W[a, b] += w
        W[b, a] += w
        if lname:
            try:
                x = float(e._vals.get(lname))
            except (TypeError, ValueError):
                continue
            if math.isfinite(x) and x > 0:
                L[a, b] = L[b, a] = min(L[a, b], x)
    on = W > 0
    if lname is None:
        if isinstance(length, str) and length == "log":
            mx = W.max() if on.any() else 1.0
            L[on] = -np.log(W[on] / (mx * (1 + 1e-9)))        # the strongest edge gets a tiny length, not 0
        else:
            L[on] = 1 / W[on]
    np.fill_diagonal(L, 0)
    return nodes, W, L


def shortest(L):
    """All shortest path lengths and next hops (Floyd-Warshall in numpy): D, nxt with
    nxt[i, j] the node after i on a shortest path to j (-1: unreachable)."""
    n = len(L)
    D = L.copy()
    nxt = np.where(np.isfinite(L), np.arange(n)[None, :], -1)
    for k in range(n):
        if k % 64 == 0:
            check_time()
            progress(k, n, "nodes")
        via = D[:, k:k + 1] + D[k:k + 1, :]
        better = via < D - 1e-12
        if better.any():
            D = np.where(better, via, D)
            nxt = np.where(better, nxt[:, k:k + 1], nxt)
    return D, nxt


def distances(L):
    """All shortest path lengths over the length matrix L (inf: no edge): igraph's
    Dijkstra when it is loaded (Floyd-Warshall is n^3), else shortest()."""
    if igr.module() is None:
        return shortest(L)[0]
    n = len(L)
    off = np.isfinite(L) & ~np.eye(n, dtype=bool)
    ii, jj = np.nonzero(off)
    H = igr.module().Graph(n=n, edges=list(zip(ii.tolist(), jj.tolist())), directed=True)
    w = L[ii, jj].tolist()
    D = np.empty((n, n))
    for lo in range(0, n, 512):
        check_time()
        progress(lo, n, "nodes")
        D[lo:lo + 512] = np.array(H.distances(source=range(lo, min(n, lo + 512)), weights=w, mode="out"), float)
    return np.minimum(D, np.where(np.eye(n, dtype=bool), np.minimum(np.diag(L), 0), np.inf)) if n else D


def walk_pointers(nxt_to, target, cost, n, m=None):
    """Follow next hops from every node toward target at once, adding cost(u, v) per step:
    (total per source, arrived?). With m instead of cost, adds m[i, v] + m[v, i] for each
    node v after the source i on its path."""
    pos = np.arange(n)
    total = np.zeros(n)
    done = pos == target
    ok = nxt_to >= 0
    for _ in range(n):
        live = ~done & ok[pos]
        if not live.any():
            break
        step = nxt_to[pos[live]]
        src = np.flatnonzero(live)
        total[live] += cost(pos[live], step) if m is None else m[src, step] + m[step, src]
        pos[live] = step
        done = done | (pos == target)
    return total, done


def _walk_sum(nxt_to, target, c, n):
    """Along each node's next hops to target: the sum of c over the path's nodes, the
    number of steps, arrived?"""
    pos = np.arange(n)
    total = c.copy()
    steps = np.zeros(n, np.int64)
    done = pos == target
    ok = nxt_to >= 0
    for _ in range(n):
        live = ~done & ok[pos]
        if not live.any():
            break
        pos[live] = nxt_to[pos[live]]
        total[live] += c[pos[live]]
        steps[live] += 1
        done = done | (pos == target)
    return total, steps, done


def navigation(L, W, coords):
    """Greedy routing: from each node, step to the neighbor nearest the target in space;
    a walk that gets stuck or loops fails (inf). Returns path lengths (summed L)."""
    n = len(L)
    E = np.sqrt(((coords[:, None, :] - coords[None, :, :]) ** 2).sum(-1))
    A = W > 0
    out = np.full((n, n), np.inf)
    for j in range(n):
        if j % 64 == 0:
            check_time()
            progress(j, n, "nodes")
        d = np.where(A, E[None, :, j], np.inf)                 # distance to j of each neighbor
        nxt = np.argmin(d, axis=1)
        nxt[~np.isfinite(d.min(axis=1))] = -1
        nxt[j] = j
        total, done = walk_pointers(nxt, j, lambda u, v: L[u, v], n)
        out[done, j] = total[done]
    np.fill_diagonal(out, 0)
    return out


def mfpt(W):
    """Mean first passage times of a random walk (steps), within each connected piece."""
    n = len(W)
    M = np.full((n, n), np.inf)
    np.fill_diagonal(M, 0)
    seen = np.zeros(n, bool)
    for s in range(n):
        if seen[s]:
            continue
        comp, stack = [s], [s]
        seen[s] = True
        while stack:
            x = stack.pop()
            for y in np.nonzero(W[x])[0]:
                if not seen[y]:
                    seen[y] = True
                    comp.append(y)
                    stack.append(y)
        c = np.array(sorted(comp))
        if len(c) < 2:
            continue
        Wc = W[np.ix_(c, c)]
        s_ = Wc.sum(1)
        P = Wc / s_[:, None]
        pi = s_ / s_.sum()
        Z = np.linalg.inv(np.eye(len(c)) - P + pi[None, :])  # the fundamental matrix
        M[np.ix_(c, c)] = (np.diag(Z)[None, :] - Z) / pi[None, :]
    return M


def communicability(W, s=None):
    """exp(D^-1/2 W D^-1/2), D the strengths (s= fixed ones, e.g. from before a lesion)."""
    s = W.sum(1) if s is None else s
    d = np.where(s > 0, 1 / np.sqrt(np.where(s > 0, s, 1)), 0)
    vals, vecs = np.linalg.eigh(d[:, None] * W * d[None, :])
    return (vecs * np.exp(vals)) @ vecs.T


def search_information(W, D, nxt):
    """-log2 of the chance that a random walk (stepping by weight) follows the shortest path."""
    n = len(W)
    s = W.sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        logP = np.log2(np.where(W > 0, W / np.where(s > 0, s, 1)[:, None], 1))
    out = np.full((n, n), np.inf)
    for j in range(n):
        total, done = walk_pointers(nxt[:, j], j, lambda u, v: -logP[u, v], n)
        out[done, j] = total[done]
    np.fill_diagonal(out, 0)
    return out


TRANSITIVITY_MAX = 2000         # Floyd-Warshall first: about 30 s at 2000


def path_transitivity(W, nxt):
    """Goni et al. 2014: the density of local detours around each shortest path."""
    n = len(W)
    if n > TRANSITIVITY_MAX:
        raise GuessError(f"transitivity: at most {TRANSITIVITY_MAX} nodes (Floyd-Warshall's paths are n^3)")
    A = (W > 0).astype(float)
    s = W.sum(1)
    num = W @ A.T + A @ W.T                                   # sum over k next to both u and v of w_uk + w_vk
    den = s[:, None] - W + s[None, :] - W.T
    with np.errstate(divide="ignore", invalid="ignore"):
        m = np.where(den > 0, num / den, 0.0)
    out = np.full((n, n), np.nan)
    diag = np.diag(m).copy()
    for j in range(n):
        # the paths to j form a tree, so a path's sum of m over its node pairs is the sum, over its
        # nodes a, of c(a) = m[a, a] + m between a and each node after it; two walks give c, then the sums
        if j % 64 == 0:
            check_time()
        c, done = walk_pointers(nxt[:, j], j, None, n, m=m)
        c += diag
        total, steps, done = _walk_sum(nxt[:, j], j, c, n)
        k = steps + 1
        ok = done & (np.arange(n) != j)
        out[ok, j] = total[ok] / (k[ok] * (k[ok] - 1))
    return out


def compute(measure, nodes, W, L, coords=None, strengths=None):
    m = measure
    if m in ("spl", "spe"):
        D = distances(L)
        if m == "spl":
            return D
        with np.errstate(divide="ignore"):
            out = np.where(D > 0, 1 / D, 0.0)
        np.fill_diagonal(out, np.nan)
        return out
    if m in ("search", "transitivity"):
        D, nxt = shortest(L)                  # these follow the paths themselves: keep Floyd-Warshall's choice
        return search_information(W, D, nxt) if m == "search" else path_transitivity(W, nxt)
    if m == "hops":
        return distances(np.where(W > 0, 1.0, np.where(np.eye(len(W)) > 0, 0, np.inf)))
    if m == "navigation":
        return navigation(L, W, coords)
    if m in ("mfpt", "diffusion"):
        M = mfpt(W)
        if m == "mfpt":
            return M
        with np.errstate(divide="ignore"):
            out = np.where(M > 0, 1 / M, 0.0)
        np.fill_diagonal(out, np.nan)
        return out
    if m == "communicability":
        return communicability(W, strengths)
    raise GuessError(f"no measure {measure!r}: {', '.join(MEASURES)}")


def coords_of(graph, nodes, position):
    names = [str(getattr(p, "name", p)) for p in position] if position else None
    if names is None:
        names = ["x", "y", "z"] if "z" in graph.node_schema else ["x", "y"]
    cols = []
    for nm in names:
        if nm not in graph.node_schema:
            raise GuessError(f"navigation: no node field {nm!r} for the position (position=[...])")
        f = graph.node_schema[nm]
        cols.append([float(f.get(v) or 0) for v in nodes])
    return np.array(cols, float).T


def spearman(a, b):
    def ranks(x):
        order = np.argsort(x, kind="mergesort")
        r = np.empty(len(x))
        r[order] = np.arange(len(x))
        # ties share their mean rank
        _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
        sums = np.bincount(inv, r)
        return sums[inv] / cnt[inv]
    ra, rb = ranks(a), ranks(b)
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


# ---- commands -----------------------------------------------------------------------------

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def matrix_of(measure, weight, length, position):
        gr = g()
        nodes, W, L = dense(gr, weight, length)
        if len(nodes) < 2:
            raise GuessError("communication needs at least two nodes")
        m = str(measure).lower()
        coords = coords_of(gr, nodes, position) if m == "navigation" else None
        return nodes, W, L, compute(m, nodes, W, L, coords)

    def finite_mean(M, mask=None):
        off = ~np.eye(len(M), dtype=bool) if mask is None else mask
        x = M[off]
        x = x[np.isfinite(x)]
        return float(x.mean()) if len(x) else float("nan")

    @cmd
    def communication(measure="spe", weight="weight", length=None, position=None, show=True):
        """Computes a communication matrix: for every pair of nodes, how well a
        signal could travel from one to the other under a model of how signals
        move (Seguin, Sporns and Zalesky 2023). Returns a matrix m: m.row(v) puts
        v's values to every node in a node field (colorize it: where would
        stimulating v reach?), m.column(v) those into v, m.at(a, b) one value,
        m.mean() the average, m.show() draws it; qapCorrelation(m, fc) compares
        it with another relation. Direction is ignored.

        Arguments:
            measure   the model, from routing to diffusion:
                      "spe": shortest path efficiency, 1/length (the default);
                      "spl": the length itself; "hops": the fewest steps;
                      "navigation": greedy routing, each node passing the signal
                      to its neighbor nearest the target in space (prints the
                      share of pairs it reaches and how its paths compare with
                      the shortest; failed pairs are None); "search": search
                      information, the bits a random walk would need to follow the
                      shortest path (lower = easier to find); "transitivity": path
                      transitivity, how many local detours surround the shortest
                      path; "mfpt": mean first passage time of a random walk
                      (steps); "diffusion": its inverse; "communicability": all
                      walks, shorter ones counting more
            weight    the edge field of connection strengths (more = stronger;
                      None counts each edge as 1)
            length    the lengths path measures use: 1/weight by default, "log"
                      for -log(weight/max), or an edge field of physical lengths
                      (e.g. fiber_length)
            position  for "navigation": a list of node fields giving the position
                      (default x, y and z if there is a z)
            show      true prints a summary"""
        m = str(measure).lower()
        if m not in MEASURES:
            raise GuessError(f"no measure {measure!r}: {', '.join(MEASURES)}")
        nodes, W, L, M = matrix_of(m, weight, length, position)
        out = NodeMatrix(session, nodes, M, TITLES[m])
        if show:
            if m == "navigation":
                D = distances(L)
                off = ~np.eye(len(nodes), dtype=bool) & np.isfinite(D)
                ok = off & np.isfinite(M)
                ratio = np.where(ok, D / np.where(ok, M, 1), 0)
                print(f"navigation reaches {ok.sum() / max(1, off.sum()):.1%} of pairs; its paths average "
                      f"{ratio[off].mean():.1%} of the shortest's efficiency (failures count 0)")
            else:
                print(f"{TITLES[m]}: mean {out.mean():.4g} over {len(nodes) * (len(nodes) - 1)} ordered pairs")
        return out

    def as_matrix(x, nodes, what):
        if isinstance(x, NodeMatrix):
            idx = [x._index.get(v) for v in nodes]
            if any(i is None for i in idx):
                raise GuessError(f"{what}: the matrix {x.label!r} lacks some of the graph's nodes")
            return x.values[np.ix_(idx, idx)]
        if isinstance(x, str) and x.lower() in MEASURES:
            return None
        raise GuessError(f"{what}: give a matrix (communication(...), readMatrix(...)) or a measure name")

    @cmd
    def readMatrix(filename, label=None):
        """Reads a square table of numbers (comma, tab or space separated), e.g.
        functional connectivity, as a matrix over the graph's nodes. Returns a
        matrix like communication() does (m.row(v), m.show(), qapCorrelation(m,
        ...)).

        Arguments:
            filename  the file to read; rows and columns match the nodes by name
                      when the first row is a header of names, else in the
                      graph's node order
            label     a name for the matrix (default: the file's name without
                      its extension)

        Example: readMatrix("fc.csv")"""
        import csv
        import io
        import os
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(filename, encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
        dialect = "\t" if "\t" in text.split("\n", 1)[0] else ("," if "," in text.split("\n", 1)[0] else None)
        rows = [r for r in (csv.reader(io.StringIO(text), delimiter=dialect) if dialect else
                            (line.split() for line in text.splitlines())) if r and any(c.strip() for c in r)]
        nodes = g()._nodes_list()
        byname = {v.name: v for v in nodes}
        head = rows[0]

        def num(c):
            try:
                return float(c)
            except ValueError:
                return None
        if all(num(c) is None for c in head if c.strip()) or (head[0].strip() == "" and len(head) == len(rows[1])):
            names = [c.strip() for c in head if c.strip()]
            body = rows[1:]
            body = [r[1:] if len(r) == len(names) + 1 else r for r in body]
            missing = [nm for nm in names if nm not in byname]
            if missing:
                raise GuessError(f"readMatrix: no node named {missing[0]!r} ({len(missing)} names don't match)")
            order = [byname[nm] for nm in names]
        else:
            body, order = rows, nodes
        try:
            M = np.array([[float(c) for c in r] for r in body])
        except ValueError:
            raise GuessError("readMatrix: the table should be numbers (with an optional header row of names)") from None
        if M.shape != (len(order), len(order)):
            raise GuessError(f"readMatrix: a {M.shape[0]} x {M.shape[1] if M.ndim == 2 else 0} table for "
                             f"{len(order)} nodes")
        return NodeMatrix(session, order, M, label or str(filename).rsplit("/", 1)[-1].rsplit(".", 1)[0])

    @cmd
    def bestCommunication(target, measures=None, weight="weight", length=None, position=None, pairs="all",
                          weights=None):
        """Asks which model of communication best explains a relation between
        nodes, e.g. functional connectivity read with readMatrix: it computes
        each communication matrix and ranks them by the Spearman correlation with
        the target over pairs of nodes (the sign is flipped for measures where
        less means more, such as path length, so higher is always better). Click
        a measure to compute its matrix as m.

        Arguments:
            target    the matrix to explain, e.g. readMatrix("fc.csv")
            measures  a list of communication measures to try, or one (default:
                      all of them)
            weight    the edge field of connection strengths, as in communication
            length    the lengths path measures use, as in communication
            position  for "navigation": node fields giving the position, as in
                      communication
            pairs     "all" pairs of nodes, or "unconnected": only pairs with no
                      direct edge, where the models differ most (Goni et al. 2014)
            weights   how much each measure counts in the ranking, as in
                      bestLayout (there is one, r)

        Example: bestCommunication(fc)"""
        from .best import rank, table, weights_for
        nodes, W, L = dense(g(), weight, length)
        T = as_matrix(target, nodes, "bestCommunication")
        if T is None:
            raise GuessError("bestCommunication: the target is a matrix, e.g. readMatrix('fc.csv')")
        cands = list(MEASURES) if measures is None else [measures] if isinstance(measures, str) else list(measures)
        mask = ~np.eye(len(nodes), dtype=bool)
        if pairs == "unconnected":
            mask &= W == 0
        elif pairs != "all":
            raise GuessError('pairs= is "all" or "unconnected"')
        rows = []
        crit = {"r": True}
        for m in cands:
            m = str(m).lower()
            try:
                if m == "navigation":
                    coords = coords_of(g(), nodes, position)
                else:
                    coords = None
                M = compute(m, nodes, W, L, coords)
                sym = (M + M.T) / 2 if not np.allclose(np.nan_to_num(M, posinf=0), np.nan_to_num(M.T, posinf=0)) else M
                ok = mask & np.isfinite(sym) & np.isfinite(T)
                r = spearman(sym[ok], T[ok])
                r = r if HIGHER.get(m, True) else -r
                rows.append({"measure": m, "r": round(r, 4), "pairs": int(ok.sum() // 2),
                             "_run": {"measure": f"m = communication({m!r})"}})
            except GuessError as e:
                rows.append({"measure": m, "error": str(e).split("\n")[0]})
        rank(rows, weights_for("bestCommunication", weights, crit), crit)
        print("r: Spearman correlation with the target over " + ("unconnected pairs" if pairs == "unconnected" else "all pairs")
              + "; signs flipped for lengths and times so higher is better")
        return table(session, rows, "measure")

    @cmd
    def lesion(nodes, measure="communicability", weight="weight", length=None, name="lesion_effect"):
        """Asks what losing some nodes would do to communication between the rest
        (Grayson et al. 2016, where removing a monkey's amygdala in silico
        predicted the change in its brain activity): it computes a communication
        matrix with and without them, prints the overall change, and stores each
        surviving node's change in its mean communication with the others (as a
        share: -0.2 = 20% less). For lengths and times the sign is flipped, so
        negative always means worse. The graph isn't changed. Returns the matrix
        of changes.

        Arguments:
            nodes    the nodes to remove
            measure  the communication measure, as in communication (default
                     "communicability")
            weight   the edge field of connection strengths, as in communication
            length   the lengths path measures use, as in communication
            name     the node field for each node's change (default lesion_effect)"""
        gr = g()
        items = [nodes] if hasattr(nodes, "_id") else list(nodes)
        allnodes, W, L = dense(gr, weight, length)
        m = str(measure).lower()
        if m in ("navigation", "mfpt", "diffusion"):
            # a smaller network shortens every random walk, so walk times would "improve" after any lesion
            raise GuessError("lesion: use communicability, spe, spl, hops, search or transitivity")
        idx = {v: i for i, v in enumerate(allnodes)}
        gone = sorted({idx[v] for v in items if v in idx})
        if not gone:
            raise GuessError("lesion: give nodes of the graph")
        keep = np.array([i for i in range(len(allnodes)) if i not in set(gone)])
        if len(keep) < 2:
            raise GuessError("lesion: at least two nodes must remain")
        before = compute(m, allnodes, W, L)[np.ix_(keep, keep)]
        # communicability keeps the strengths from before, so losing neighbors can't raise it
        after = compute(m, allnodes, W[np.ix_(keep, keep)], L[np.ix_(keep, keep)], strengths=W.sum(1)[keep])
        sign = 1 if HIGHER[m] else -1
        if not HIGHER[m]:      # compare efficiencies, so a cut-off pair counts as a total loss
            with np.errstate(divide="ignore"):
                before, after = np.where(before > 0, 1 / before, 0), np.where(after > 0, 1 / after, 0)
            sign = 1
        off = ~np.eye(len(keep), dtype=bool)
        b0 = np.where(off, np.nan_to_num(before, posinf=0), 0)
        a0 = np.where(off, np.nan_to_num(after, posinf=0), 0)
        per = np.where(b0.sum(1) > 0, a0.sum(1) / np.where(b0.sum(1) > 0, b0.sum(1), 1) - 1, 0) * sign
        f = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, None)
        for i, x in zip(keep, per):
            f.set(allnodes[i], float(x))
        total = a0.sum() / b0.sum() - 1 if b0.sum() else 0.0
        worst = allnodes[keep[int(np.argmin(per))]]
        print(f"removing {len(gone)} node{'s' if len(gone) != 1 else ''} changes {TITLES[m]} between the rest by "
              f"{total:+.1%}; hardest hit: {worst.name} ({per.min():+.1%}); colorize({f.name})")
        return NodeMatrix(session, [allnodes[i] for i in keep], (a0 - b0) * sign, f"change in {TITLES[m]}")

    @cmd
    def moduleRoles(modules, weight=None):
        """Gives each node's role in a network of modules (Guimera and Amaral 2005),
        as used to find the hubs of brain networks: module_z, how much more
        connected the node is within its own module than its module-mates (a
        z-score), and module_participation, how evenly its links spread over
        modules (0 = all in its own). The field module_role names the role:
        "provincial hub" (z >= 2.5, most links at home), "connector hub" (z >=
        2.5, links spread over modules), "connector" (not a hub, but P > 0.62)
        or "peripheral".

        Arguments:
            modules  a node field of module labels (from a clustering, e.g.
                     louvainClusters())
            weight   an edge field of link strengths (default: each link counts 1)

        Example: moduleRoles(community)"""
        gr = g()
        fname = str(getattr(modules, "name", modules))
        if fname not in gr.node_schema and (("node", fname) not in gr.lazy_fields):
            raise GuessError(f"moduleRoles: {fname!r} isn't a node field of module labels")
        nodes, W, _L = dense(gr, weight)
        f = gr.node_schema.get(fname) or gr._lazy_field("node", fname)
        lab = [f.get(v) for v in nodes]
        keys = sorted({str(x) for x in lab})
        col = np.array([keys.index(str(x)) for x in lab])
        S = np.zeros((len(nodes), len(keys)))
        for c in range(len(keys)):
            S[:, c] = W[:, col == c].sum(1)
        k = W.sum(1)
        inside = S[np.arange(len(nodes)), col]
        z = np.zeros(len(nodes))
        for c in range(len(keys)):
            sel = col == c
            sd = inside[sel].std()
            z[sel] = (inside[sel] - inside[sel].mean()) / sd if sd > 0 else 0
        P = np.where(k > 0, 1 - ((S / np.where(k > 0, k, 1)[:, None]) ** 2).sum(1), 0)
        zf = gr.addNodeField("module_z", DOUBLE, 0.0)
        pf = gr.addNodeField("module_participation", DOUBLE, 0.0)
        rf = gr.addNodeField("module_role", STRING, "")
        counts = {}
        for v, zi, pi in zip(nodes, z, P):
            role = ("connector hub" if pi > 0.3 else "provincial hub") if zi >= 2.5 else \
                ("connector" if pi > 0.62 else "peripheral")
            zf.set(v, round(float(zi), 4))
            pf.set(v, round(float(pi), 4))
            rf.set(v, role)
            counts[role] = counts.get(role, 0) + 1
        print(", ".join(f"{c} {r}{'s' if c != 1 else ''}" for r, c in sorted(counts.items(), key=lambda x: -x[1]))
              + "; fields module_z, module_participation, module_role")
        return counts

    @cmd
    def smallWorld(trials=10, seed=0):
        """Compares the network with random ones of the same degrees
        (degree-preserving rewiring): its clustering C and characteristic path
        length L against theirs, and the small-world index sigma = (C/C_random)
        / (L/L_random) (Humphries and Gurney 2008); above 1, and clearly so,
        means clustered like a lattice yet as short as a random graph.
        Unweighted; L is measured within the largest connected piece. Returns
        {"C", "L", "C_random", "L_random", "sigma"}.

        Arguments:
            trials  how many random networks to average over (default 10)
            seed    random seed"""
        from .algorithms import _nx
        nx = _nx()
        nodes, W, _L = dense(g(), None)
        G = nx.Graph()
        G.add_nodes_from(range(len(nodes)))
        G.add_edges_from(zip(*np.nonzero(np.triu(W > 0, 1))))
        if G.number_of_edges() < 4:
            raise GuessError("smallWorld needs a few edges")

        def stats(H):
            big = H.subgraph(max(nx.connected_components(H), key=len))
            D = igr.distance_matrix(big)
            return igr.average_clustering(H), float(D[D > 0].mean()) if len(big) > 1 else 0.0
        C, L = stats(G)
        cs, ls = [], []
        for t in range(max(1, int(trials))):
            check_time()
            progress(t, max(1, int(trials)), "trials")
            R = rewired_graph(G, seed=seed + t)
            c, l_ = stats(R)
            cs.append(c)
            ls.append(l_)
        Cr, Lr = float(np.mean(cs)), float(np.mean(ls))
        sigma = (C / Cr) / (L / Lr) if Cr > 0 and Lr > 0 else float("nan")
        print(f"C = {C:.3f} (random {Cr:.3f}); L = {L:.3f} (random {Lr:.3f}); sigma = {sigma:.2f}")
        return {"C": round(C, 4), "L": round(L, 4), "C_random": round(Cr, 4), "L_random": round(Lr, 4),
                "sigma": round(sigma, 3)}

    session._node_matrix = NodeMatrix


__all__ = ["install", "NodeMatrix", "MEASURES", "compute", "dense", "shortest", "spearman", "Field"]
