"""Stochastic actor-oriented models for panel networks (RSiena's siena07): docs/SAOM_PLAN.md
steps 1-4. Between waves actors get chances to change one tie at a time, or to move their
behaviour one step up or down, and pick the change (or none) with probability proportional
to exp(the change in their objective function); the effects are estimated by the method
of moments with the Robbins-Monro algorithm (Snijders 2001; Snijders, van de Bunt &
Steglich 2010; Steglich, Snijders & Pearson 2010 for behaviour). Effects
follow the definitions in the RSiena manual (Ripley et al.). Written from the papers and
the manual, not RSiena's GPL code; R was used only to compare numbers.

Estimation is unconditional: each period's rate is a parameter, matched to the number of
ties that changed (RSiena's cond=FALSE), and the behaviour's rate to its total change.
As RSiena's targets (and Snijders, Steglich & Schweinberger 2007), network statistics take
the behaviour at the period's start, and behaviour statistics the network at its start, so
selection and influence are told apart."""
import math
import time
from functools import cached_property

import numpy as np

from .formula import Formula, Ref, Term, as_formula, takes_formula, unknown
from . import saomml
from .model import GuessError, note, progress, progress_span
from .statrows import HINT, Row

EFFECT_DOCS = {line.split(":")[0].split("(")[0]: line for line in """\
outdegree: outdegree (density): every tie the actor sends
recip: reciprocity: ties to actors who send one back
transTrip: transitive triplets: ties i -> j with two-paths i -> h -> j, counted per two-path
transTies: transitive ties: ties i -> j with at least one two-path i -> h -> j
cycle3: 3-cycles: ties i -> j closing a cycle j -> h -> i
gwespFF(alpha=69): GWESP I -> K -> J: transitive ties, each extra two-path adding less (alpha in hundredths, RSiena's 69)
inPop: indegree - popularity: ties to actors many others choose (their indegree)
inPopSqrt: indegree - popularity (sqrt): ties weighted by the square root of the receiver's indegree
outPop: outdegree - popularity: ties to actors who send many ties
outPopSqrt: outdegree - popularity (sqrt): ties weighted by the square root of the receiver's outdegree
inAct: indegree - activity: actors chosen by many send more ties
inActSqrt: indegree - activity (sqrt): ties weighted by the square root of the sender's indegree
outAct: outdegree - activity: the square of the actor's outdegree (the rich send more)
outActSqrt: outdegree - activity (sqrt): the actor's outdegree to the power 1.5
egoX(v): v ego: actors with high v (a node field, centered) send more ties
altX(v): v alter: ties go to actors with high v
simX(v): v similarity: ties to actors with similar v (1 - |vi - vj| / range, centered)
sameX(v): same v: ties to actors with the same v
egoXaltX(v): v ego x v alter: ties between actors whose centered v have the same sign
X(w): dyadic covariate w: ties where w is high (an edge field or an n x n matrix, centered)
fix(effect, value): holds an effect at a value instead of estimating it
timeDummy(effect, period): the effect times a dummy for that period (1 for the first), centered over the periods, estimated (RSiena's includeTimeDummy; network effects)
test(effect): holds an effect at 0 and reports a score-type test of adding it, without fitting it (Schweinberger 2012)
creation(effects): the effects count only when a tie is created
maintenance(effects): the effects count only when a tie is kept or dropped (RSiena's endowment)
rate(egoX(v)): actors with high v get more chances to change ties (also rate(outRate), rate(inRate))
outRate: outdegree effect on rate: inside rate(...), actors who send many ties get more chances to change them
inRate: indegree effect on rate: inside rate(...), actors chosen by many get more chances to change ties
Behaviour(z, effects): a behaviour z (an integer node field) that moves a step at a time, with its own effects; continuous=true: a real-valued z that drifts (an SDE)
linear: behaviour linear shape: the drive toward high values (z centered at its mean)
quad: behaviour quadratic shape: z squared (negative: a preferred value in the middle)
avSim: behaviour average similarity: influence; actors move toward those they choose (averaged over them)
totSim: behaviour total similarity: influence summed over the actor's ties
avAlt: behaviour average alter: z times the average z of those the actor chooses
indeg: behaviour indegree: actors chosen by many have higher z
outdeg: behaviour outdegree: actors who choose many have higher z
effFrom(v): behaviour effect from v: actors with high v (a node field, centered, or another behaviour) have higher z
avXAlt(v): behaviour average alter v: z times the average v (centered; a node field or another behaviour) of those the actor chooses
totXAlt(v): behaviour total alter v: z times the summed v (centered; a node field or another behaviour) of those the actor chooses
feedback: continuous behaviour feedback: the pull of z toward its own level (negative: back toward the mean), the drift's coefficient of z
intercept: continuous behaviour intercept: the drift's constant
Network(w, effects): a second network w (a 0/1 edge field, or a value of the edge field relation) co-evolving with the first, with its own rate, rate effects and effects
crprod(w): entrainment by the other network w: a tie i -> j there leads to one here (RSiena's crprod)
crprodRecip(w): reciprocity with w: a tie j -> i in w leads to i -> j here
crprodMutual(w): mutuality with w: a mutual tie i <-> j in w leads to i -> j here
outActIntn(w): outdegree^(1/2) w activity: actors with many ties in w send more here (sqrt degrees, centered)
inPopIntn(w): indegree^(1/2) w popularity: ties here go to actors chosen by many in w (sqrt degrees, centered)
fromW(w): from w agreement: ties i -> j between actors who choose the same others in w (RSiena's from)
to(w): w to agreement: ties i -> j where someone i chooses in w chooses j here (two-paths i -w-> h -> j)
closure(w): closure of w: ties i -> j closing two-paths i -> h -> j in w
cycle4: four-cycles (two-mode networks): actors who share one activity share others (pairs of activities shared, summed over the other actors)""".splitlines()}

WRAPPERS = ("fix", "test", "timeDummy", "creation", "maintenance", "rate", "Behaviour", "Network")
BEHAVIOUR = ("linear", "quad", "avSim", "totSim", "avAlt", "indeg", "outdeg", "effFrom", "feedback", "intercept", "avXAlt",
             "totXAlt")
CONTINUOUS = ("feedback", "intercept", "avAlt", "indeg", "outdeg", "effFrom")    # linear in z_i: a drift
COVARIATE = ("egoX", "altX", "simX", "sameX", "egoXaltX", "X")
TWOMODE = ("outdegree", "outAct", "outActSqrt", "inPop", "inPopSqrt", "cycle4", "egoX", "altX", "egoXaltX", "X")
TWOMODE_BEH = ("linear", "quad", "outdeg", "effFrom", "avXAlt", "totXAlt")    # a behaviour of a two-mode network's actors
CROSS = ("crprod", "crprodRecip", "crprodMutual", "outActIntn", "inPopIntn", "fromW", "to", "closure")
DIAGONALIZE, FIRST_GAIN, N1, SUBPHASES = 0.2, 0.2, 100, 4     # RSiena's defaults (N1: our phase 1 length)


def _wbar(data, name, wk):
    """outActIntn's and inPopIntn's centering: the root of network wk's mean degree over all waves,
    over its rows (outActIntn) or columns (inPopIntn): the actors, or a two-mode network's second mode."""
    W0 = data.Y if wk == 0 else data.nets[wk - 1].Y
    nw = data.n if data.mode1 is None else int(data.mode1.sum() if name == "outActIntn" or not _tm(data, wk)
                                                else (~data.mode1).sum())
    return math.sqrt(np.mean([w.sum() / nw for w in W0]))


def _tm(data, k=0):
    """Network k is two-mode (bipartite=; with several networks, those whose ties join the modes)."""
    return data.mode1 is not None and (data.twomode is None or data.twomode[k])


def _wl(W):
    """Every network, for cross-network effects: a list, or one array, the other of two networks."""
    return W if W is None or isinstance(W, list) else [W, W]


class _Row:
    """What one ministep needs for its deciding actors i (one per run): rows and columns of X."""

    def __init__(self, X, i, ind, outd, z=None, W=None):
        self.X, self.i, self.b, self.W = X, i, np.arange(len(i)), _wl(W)     # W: every network (cross effects), or None
        self.xi, self.xc, self.ind, self.outd = X[self.b, i], X[self.b, :, i], ind, outd
        # Z: each behaviour's centered values (z: a list, one per behaviour, or the one behaviour's)
        self.Z = None if z is None else [np.broadcast_to(v, self.xi.shape) for v in (z if isinstance(z, list) else [z])]
        self.z = None if z is None else self.Z[0]

    @cached_property
    def tp(self):            # two-paths i -> h -> j
        return np.einsum("bh,bhj->bj", self.xi, self.X)

    @cached_property
    def os(self):            # shared out-ties: i -> k <- j
        return np.einsum("bjk,bk->bj", self.X, self.xi)

    @cached_property
    def cyc(self):           # two-paths j -> h -> i
        return np.einsum("bjh,bh->bj", self.X, self.xc)

    @cached_property
    def A(self):             # A[b, j, k] = x_ik x_jk: k's two-path from i through j
        return self.xi[:, None, :] * self.X

    @cached_property
    def tp0(self):           # two-paths i -> k not through j
        return self.tp[:, None, :] - self.xi[:, :, None] * self.X

    def own(self, v):        # a value of the deciding actor, for every alter
        return np.broadcast_to(v[self.b, self.i][:, None] if v.ndim == 2 else v[self.i][:, None], self.xi.shape)


class _Whole:
    def __init__(self, X, z=None, ok=None, W=None):
        self.X, self.ind, self.outd, self.W = X, X.sum(1), X.sum(2), _wl(W)
        self.Z = z if isinstance(z, list) else [z]       # each behaviour's (centered), as _Row's
        self.z = self.Z[0]
        # pairs whose behaviour similarity counts: both observed (RSiena's targets with missing values)
        self.pairs = [1.0 if o is None else o[:, None] * o[None, :] for o in (ok if isinstance(ok, list) else [ok])]
        self.pair = self.pairs[0]

    @cached_property
    def XX(self):
        return self.X @ self.X

    def to(self, v):         # sum of v over the actor's alters
        return np.einsum("bij,bj->bi", self.X, v) if v.ndim == 2 else self.X @ v


def _gw(alpha, n):
    t = np.arange(n + 2)
    return math.exp(alpha) * (1 - (1 - math.exp(-alpha)) ** t)


class Effect:
    """One parameter: row(R) gives the change in the objective from creating each tie i -> j
    (with x_ij = 0 underneath; dropping it is minus that), stat(W) each actor's statistic.
    dyadic: the contribution doesn't depend on the actor's other ties; ego: nor on the alter.
    tie(W): each tie's own weight w_ij, s_i = sum_j x_ij w_ij, where it isn't the contribution
    (non-dyadic effects); egow: w_ij depends on the ego alone."""
    tie, egow, tested, on2, net, bk, ok, wk, on2nd = None, False, False, False, 0, None, False, None, False   # net: its network, bk: its behaviour
    dummy = None                             # timeDummy: (period, periods, the effect's term)
    wmask = staticmethod(lambda S: 1.0)      # creation/maintenance weights: which ties count (missing values: not)

    def __init__(self, key, label, row, stat, dyadic, ego, kind="eval", fixed=None, pair=None, beh=None):
        self.key, self.label, self.row, self.stat = key, label, row, stat
        self.dyadic, self.ego, self.kind, self.fixed, self.pair = dyadic, ego, kind, fixed, pair
        self.beh = beh       # a behaviour effect: beh(xr, xc, z, zi, i), actor i's statistic with its value zi


def _basic(name, args, data, on2=False):
    """(label, row, stat, dyadic, ego) of an effect, from the manual's definitions; on2: an
    effect on the second network (cross-network effects then read the first)."""
    n = data.n
    if _tm(data, on2) and name not in TWOMODE + CROSS:
        raise GuessError(f"{name} isn't for two-mode networks; use {', '.join(TWOMODE)}")
    if name in CROSS:
        names = [data.netname] + [x.name for x in data.nets]
        if len(names) == 1:
            raise GuessError(f"{name} is a cross-network effect: it needs a second network, Network(name, effects)")
        mine, others = names[on2], [k for k in range(len(names)) if k != on2]
        if len(args) > 1 or args and str(args[0]) not in [names[k] for k in others] or not args and len(others) > 1:
            listed = ", ".join(str(names[k]) for k in others)
            raise GuessError(f"{name} takes the other network, {listed}, or nothing (there are two networks)"
                             if len(others) == 1 and names[others[0]] else
                             f"{name} on {mine} takes no argument (the other network has no name)" if len(others) == 1
                             else f"{name} names the other network it reads: one of {listed}"
                             + (" (name the first network with saom(..., net=name))" if not names[0] else ""))
        ok_ = _wk(data, args, on2)
        o = names[ok_] or "the first network"
        tx, tw = _tm(data, on2), _tm(data, ok_)
        fit = CROSS if not (tx or tw) else ("crprod", "outActIntn", "inPopIntn") if tx and tw else (
            ("outActIntn", "to") if tx else ("outActIntn", "fromW"))     # what's defined for these modes (manual 6.5)
        if name not in fit:
            raise GuessError(f"{name} doesn't fit a {'two' if tx else 'one'}-mode network read with a "
                             f"{'two' if tw else 'one'}-mode {o}; use {', '.join(fit)}")
        wb = _wbar(data, name, ok_)
        if name == "outActIntn":
            return (f"outdegree^(1/2) {o} activity", lambda R: R.own(np.sqrt(R.W[ok_].sum(2)) - wb),
                    lambda S: S.outd * (np.sqrt(S.W[ok_].sum(2)) - wb), True, True)
        if name == "inPopIntn":
            return (f"indegree^(1/2) {o} popularity", lambda R: np.sqrt(R.W[ok_].sum(1)) - wb,
                    lambda S: S.to(np.sqrt(S.W[ok_].sum(1)) - wb), True, False)
        Wt = lambda S: S.W[ok_].transpose(0, 2, 1)       # noqa: E731
        return {"crprod": (o, lambda R: R.W[ok_][R.b, R.i], lambda S: (S.X * S.W[ok_]).sum(2)),
                "crprodRecip": (f"reciprocity with {o}", lambda R: R.W[ok_][R.b, :, R.i], lambda S: (S.X * Wt(S)).sum(2)),
                "crprodMutual": (f"mutuality with {o}", lambda R: R.W[ok_][R.b, R.i] * R.W[ok_][R.b, :, R.i],
                                 lambda S: (S.X * S.W[ok_] * Wt(S)).sum(2)),
                "fromW": (f"from {o} agreement", lambda R: np.einsum("bh,bjh->bj", R.W[ok_][R.b, R.i], R.W[ok_]),
                          lambda S: (S.X * (S.W[ok_] @ Wt(S))).sum(2)),
                "to": (f"{o} to agreement", lambda R: np.einsum("bh,bhj->bj", R.W[ok_][R.b, R.i], R.X),
                       lambda S: (S.X * (S.W[ok_] @ S.X)).sum(2)),
                "closure": (f"closure of {o}", lambda R: np.einsum("bh,bhj->bj", R.W[ok_][R.b, R.i], R.W[ok_]),
                            lambda S: (S.X * (S.W[ok_] @ S.W[ok_])).sum(2))}[name] + (True, False)
    if name in COVARIATE:
        if len(args) != 1:
            raise GuessError(f"{name} takes one {'edge field or matrix' if name == 'X' else 'node field'}, e.g. {name}(smoke)")
        if name == "X":
            W = data.dyadic(args[0])
            pairs = ~np.eye(n, dtype=bool)
            if data.mode1 is not None and not _tm(data, on2):    # a one-mode network beside a two-mode one
                pairs = pairs & data.mode1[:, None] & data.mode1[None, :]
            W = W - W[pairs].mean()                          # centered over the ordered pairs
            return str(args[0]), lambda R: W[R.i], lambda S: (S.X * W).sum(2), True, False
        bk = _bk(data, args[0])
        if bk is not None:      # a behaviour: its current values, as they change
            b = data.behs[bk]
            label = b.name
            if _tm(data, on2) and name != "egoX":
                raise GuessError(f"{name}({label}): with a two-mode network the behaviour is the actors'; use egoX({label})")
            return {"egoX": (f"{label} ego", lambda R: R.own(R.Z[bk]), lambda S: S.outd * S.Z[bk], True, True),
                    "altX": (f"{label} alter", lambda R: R.Z[bk], lambda S: S.to(S.Z[bk]), True, False),
                    "simX": (f"{label} similarity", lambda R: b.sim(R.own(R.Z[bk]), R.Z[bk]),
                             lambda S: (S.X * S.pairs[bk] * b.sim(S.Z[bk][..., :, None], S.Z[bk][..., None, :])).sum(2),
                             True, False),
                    "sameX": (f"same {label}", lambda R: (R.own(R.Z[bk]) == R.Z[bk]).astype(float),
                              lambda S: (S.X * S.pairs[bk] * (S.Z[bk][..., :, None] == S.Z[bk][..., None, :])).sum(2),
                              True, False),
                    "egoXaltX": (f"{label} ego x {label} alter", lambda R: R.own(R.Z[bk]) * R.Z[bk],
                                 lambda S: S.Z[bk] * S.to(S.Z[bk]), True, False)}[name]
        ms = data.periods(args[0])       # a changing covariate: per period, picked by _at
        at = lambda vals: _at(data, vals)    # noqa: E731
        if name == "sameX":
            label = str(args[0])
            same = [(np.array(v, object)[:, None] == np.array(v, object)[None, :]).astype(float)
                    for v in (data.covariate(args[0], numeric=False, m=m)[0] for m in ms)]
            return f"same {label}", lambda R: at(same)[R.i], lambda S: (S.X * at(same)).sum(2), True, False
        cs = [data.centered(args[0], alt=name == "altX" and _tm(data, on2), m=m) for m in ms]
        vs, label, rng = [c[0] for c in cs], cs[0][1], cs[0][2]
        oks = [data.observed(args[0], m) for m in ms]    # missing: imputed in the dynamics, out of the statistics
        vos = [v if ok is None else v * ok for v, ok in zip(vs, oks)]
        if name == "simX":
            if rng == 0:
                raise GuessError(f"simX({label}): every actor has the same {label}")
            sims = [1 - np.abs(v[:, None] - v[None, :]) / rng for v in vs]
            pairs = [~np.eye(n, dtype=bool) if ok is None else ok[:, None] & ok[None, :] & ~np.eye(n, dtype=bool)
                     for ok in oks]
            if data.mode1 is not None:               # a one-mode network beside a two-mode one: the actors' pairs
                pairs = [p & data.mode1[:, None] & data.mode1[None, :] for p in pairs]
            sbar = np.concatenate([sm[p] for sm, p in zip(sims, pairs)]).mean()
            data.means[f"{label} similarity"] = sbar
            sims = [sm - sbar for sm in sims]        # centered over the observed pairs (RSiena's targets)
            simo = [sm if ok is None else sm * p for sm, ok, p in zip(sims, oks, pairs)]
            return f"{label} similarity", lambda R: at(sims)[R.i], lambda S: (S.X * at(simo)).sum(2), True, False
        return {"egoX": (f"{label} ego", lambda R: R.own(at(vs)), lambda S: S.outd * at(vos), True, True),
                "altX": (f"{label} alter", lambda R: np.broadcast_to(at(vs), R.xi.shape), lambda S: S.to(at(vos)), True,
                         False),
                "egoXaltX": (f"{label} ego x {label} alter", lambda R: R.own(at(vs)) * at(vs),
                             lambda S: at(vos) * S.to(at(vos)), True, False),
                }[name]
    if name == "gwespFF":
        if len(args) > 1:
            raise GuessError("gwespFF takes one number, RSiena's parameter: gwespFF(69) is alpha = 0.69")
        a = float(args[0]) if args else 69.0
        F = _gw(a / 100, n)

        def row(R):
            t0 = R.tp0.astype(int)
            return F[R.tp.astype(int)] + (R.A * (F[t0 + 1] - F[t0])).sum(2)
        return (f"GWESP I -> K -> J ({a:g})", row, lambda S: (S.X * F[S.XX.astype(int)]).sum(2), False, False,
                lambda S: F[S.XX.astype(int)])
    if args:
        raise GuessError(f"{name} takes no arguments")
    if name == "cycle4":
        if not _tm(data, on2):
            raise GuessError("cycle4 is for two-mode networks: saom(..., bipartite=field)")

        def co(S):           # actors' shared activities, i with h != i
            C = S.X @ S.X.transpose(0, 2, 1)
            return C * (1 - np.eye(C.shape[1]))

        # actor i's four-cycles: pairs of its activities that another actor h shares, summed over h. The
        # manual's formula is half this, as are RSiena's targets, but its ministeps use this (simOnly
        # statistics at fixed parameters agree only so), so estimates are RSiena's and targets twice its
        def row(R):          # sum over h != i of x_hj times the activities i and h share without j
            T = np.einsum("bk,bhk,bhj->bj", R.xi, R.X, R.X)
            return T - R.xi * R.own(R.outd) - R.xi * R.ind + R.xi
        return ("4-cycles", row, lambda S: 0.5 * (co(S) * (co(S) - 1)).sum(2), False, False,
                lambda S: 0.5 * (co(S) @ S.X - S.ind[:, None, :] + S.X))
    sq = np.sqrt
    return {
        "outdegree": ("outdegree (density)", lambda R: np.ones_like(R.xi), lambda S: S.outd, True, True),
        "recip": ("reciprocity", lambda R: R.xc, lambda S: (S.X * S.X.transpose(0, 2, 1)).sum(2), True, False),
        "transTrip": ("transitive triplets", lambda R: R.tp + R.os, lambda S: (S.X * S.XX).sum(2), False, False,
                      lambda S: S.XX),
        "transTies": ("transitive ties", lambda R: (R.tp > 0) + (R.A * (R.tp0 == 0)).sum(2),
                      lambda S: (S.X * (S.XX > 0)).sum(2), False, False, lambda S: S.XX > 0),
        "cycle3": ("3-cycles", lambda R: R.cyc, lambda S: (S.X * S.XX.transpose(0, 2, 1)).sum(2), True, False),
        "inPop": ("indegree - popularity", lambda R: R.ind - R.xi + 1, lambda S: S.to(S.ind), True, False),
        "inPopSqrt": ("indegree - popularity (sqrt)", lambda R: sq(R.ind - R.xi + 1), lambda S: S.to(sq(S.ind)), True, False),
        "outPop": ("outdegree - popularity", lambda R: R.outd, lambda S: S.to(S.outd), True, False),
        "outPopSqrt": ("outdegree - popularity (sqrt)", lambda R: sq(R.outd), lambda S: S.to(sq(S.outd)), True, False),
        "inAct": ("indegree - activity", lambda R: R.own(R.ind), lambda S: S.outd * S.ind, True, True),
        "inActSqrt": ("indegree - activity (sqrt)", lambda R: R.own(sq(R.ind)), lambda S: S.outd * sq(S.ind), True, True),
        "outAct": ("outdegree - activity", lambda R: 2 * (R.own(R.outd) - R.xi) + 1, lambda S: S.outd ** 2, False, False,
                   lambda S: S.outd[..., None]),
        "outActSqrt": ("outdegree - activity (sqrt)", lambda R: (R.own(R.outd) - R.xi + 1) ** 1.5 - (R.own(R.outd) - R.xi) ** 1.5,
                       lambda S: S.outd ** 1.5, False, False, lambda S: sq(S.outd)[..., None]),
    }[name]


def _bk(data, x):
    """The index of the behaviour named x in the model, or None (a covariate)."""
    return next((k for k, b in enumerate(data.behs) if str(x) == b.name), None)


def _wk(data, args, nk):
    """The network a cross-network effect of network nk reads: the one its argument names, else the other one."""
    names = [data.netname] + [x.name for x in data.nets]
    return names.index(str(args[0])) if args else [k for k in range(len(names)) if k != nk][0]


def _at(data, vals):
    """A covariate's entry for the period being simulated (data.m): vals has one per period if
    it's changing, else one for all."""
    return vals[data.m] if len(vals) > 1 else vals[0]


def _ego(Zk, i):
    """The deciding actors' values of a behaviour Zk: (B, n) with i (B,) in a ministep, (B, 1, n) with i = all."""
    return Zk[:, 0, i] if Zk.ndim == 3 else Zk[np.arange(len(Zk)), i]


def _behaviour(name, args, data, bk=0):
    """(label, statistic) of an effect of behaviour bk (the manual's section 13.2): actor i's
    statistic from its ties out (xr) and in (xc), everyone's centered behaviour z and its own
    value zi, and every behaviour's centered values Z (effects of another behaviour, which
    count as covariates: effFrom, avXAlt and totXAlt of it)."""
    b = data.behs[bk]
    if name in ("effFrom", "avXAlt", "totXAlt"):
        if len(args) != 1:
            raise GuessError(f"{name} takes one node field or another behaviour, e.g. {name}(smoke)")
        ok = _bk(data, args[0])
        if ok == bk:
            raise GuessError(f"{name}({b.name}): a behaviour's effect of itself is linear (or avAlt, quad)")
        if ok is not None and name != "effFrom" and _tm(data):
            raise GuessError(f"{name}({args[0]}): a two-mode network's alters are the second mode, which has no behaviour")
        if ok is not None:          # another behaviour: its current values (centered)
            label = data.behs[ok].name
            ego, alt = (lambda Z, i: _ego(Z[ok], i)), (lambda Z: Z[ok])
        else:       # (with a two-mode network, avXAlt and totXAlt read the second mode's values)
            vs = [data.centered(args[0], alt=name != "effFrom" and _tm(data), m=m)[0] for m in data.periods(args[0])]
            label = str(args[0])
            ego, alt = (lambda Z, i: _at(data, vs)[i]), (lambda Z: _at(data, vs))
        if name == "effFrom":
            return f"effect from {label}", lambda xr, xc, z, zi, i, Z=None: zi * ego(Z, i)
        if name == "totXAlt":
            return f"{label} total alter", lambda xr, xc, z, zi, i, Z=None: zi * (xr * alt(Z)).sum(-1)
        return (f"{label} average alter",
                lambda xr, xc, z, zi, i, Z=None: zi * (xr * alt(Z)).sum(-1) / np.maximum(xr.sum(-1), 1))
    if args:
        raise GuessError(f"{name} takes no arguments (the model has one network)")

    def tot(xr, z, zi):
        return (xr * b.sim(zi[..., None], z)).sum(-1)
    return {"linear": ("linear shape", lambda xr, xc, z, zi, i, *_: zi),
            "intercept": ("intercept", lambda xr, xc, z, zi, i, *_: zi),
            "feedback": ("feedback", lambda xr, xc, z, zi, i, *_: zi * 0),    # special-cased in statistics and _sde
            "quad": ("quadratic shape", lambda xr, xc, z, zi, i, *_: zi ** 2),
            "avSim": ("average similarity", lambda xr, xc, z, zi, i, *_: tot(xr, z, zi) / np.maximum(xr.sum(-1), 1)),
            "totSim": ("total similarity", lambda xr, xc, z, zi, i, *_: tot(xr, z, zi)),
            "avAlt": ("average alter", lambda xr, xc, z, zi, i, *_: zi * (xr * z).sum(-1) / np.maximum(xr.sum(-1), 1)),
            "indeg": ("indegree", lambda xr, xc, z, zi, i, *_: zi * xc.sum(-1)),
            "outdeg": ("outdegree", lambda xr, xc, z, zi, i, *_: zi * xr.sum(-1))}[name]


def _one(x, what):
    """The one term of a wrapper's argument (a Term, a formula, or a name from a string)."""
    f = as_formula(x if isinstance(x, (Term, Formula)) else str(x))
    if len(f) != 1:
        raise GuessError(f"{what} takes one effect, e.g. {what}(transTies, 0)")
    return f.terms[0]


def effects(formula, data):
    """The model's rate effects (key, label, values or "out"/"in" for a degree, target: the
    network's index, or -1 - k for behaviour k) and objective-function effects: each network's
    (the first's, then each Network(...)'s), then each behaviour's (Behaviour(z, ...) also sets
    data.behs, and data.beh to the first)."""
    rates = []
    model = as_formula(formula)
    behs = [t for t in model if t.name == "Behaviour"]
    if any(len(t.args) != 2 or set(t.kw) - {"continuous"} for t in behs):
        raise GuessError("Behaviour takes a node field and its effects, e.g. Behaviour(drink, linear + quad + avSim), "
                         "and continuous=true for a continuous one")
    bnames = list(dict.fromkeys(str(t.args[0]) for t in behs))
    cont = {nm: any(bool(t.kw.get("continuous", False)) for t in behs if str(t.args[0]) == nm) for nm in bnames}
    if len(bnames) > 1 and any(cont.values()):
        # shortcut: a continuous behaviour on its own; with others when someone needs it
        raise GuessError("saom: a continuous behaviour goes on its own (no other Behaviour) for now")
    data.behs = [data.behaviour(nm, cont[nm]) for nm in bnames]
    data.beh = data.behs[0] if data.behs else None
    nets = [t for t in model if t.name == "Network"]
    if nets and any(len(t.args) != 2 or t.kw for t in nets):
        raise GuessError("Network takes a network's name and its effects, e.g. Network(advice, outdegree + recip + crprod)")
    names = [data.netname] + [x.name for x in data.nets]
    if nets and not data.nets:
        raise GuessError("Network(...) here needs the saom(...) call to read that network from the waves")
    missing_ = [x for x in names[1:] if x not in {str(t.args[0]) for t in nets}]
    if missing_:
        raise GuessError(f"the waves hold a second network ({missing_[0]}): add Network({missing_[0]}, effects)")
    outs, bouts = [[] for _ in names], [[] for _ in bnames]

    def base(t, bk, nk=0):
        beh = bk is not None
        if t.name in WRAPPERS:
            raise GuessError(f"{t!r}: {t.name}(...) goes around effects, not inside an interaction or another wrapper")
        if t.name not in EFFECT_DOCS:
            raise unknown(t.name, "saom")
        if t.name in ("outRate", "inRate"):
            raise GuessError(f"{t.name} is a rate effect: write rate({t.name})")
        if beh and t.name not in BEHAVIOUR:
            raise GuessError(f"{t.name} is a network effect; inside Behaviour(...) use {', '.join(BEHAVIOUR)}")
        if not beh and t.name in BEHAVIOUR:
            raise GuessError(f"{t.name} is a behaviour effect: write it inside Behaviour(field, ...)")
        if beh and data.behs[bk].cont and t.name not in CONTINUOUS:
            raise GuessError(f"{t.name} isn't for a continuous behaviour; use {', '.join(CONTINUOUS)}")
        if beh and not data.behs[bk].cont and t.name in ("feedback", "intercept"):
            raise GuessError(f"{t.name} is for a continuous behaviour, Behaviour(field, ..., continuous=true); "
                             "an ordinal one has linear and quad")
        if beh and _tm(data) and t.name not in TWOMODE_BEH:
            raise GuessError(f"{t.name} isn't for a behaviour with a two-mode network; use {', '.join(TWOMODE_BEH)}")
        if beh:
            label, f = _behaviour(t.name, t.args, data, bk)
            e = Effect(repr(t), f"{data.behs[bk].name}: {label}", None, None, False, False, beh=f)
            e.ok = t.name not in ("quad", "avSim", "totSim", "feedback")     # zi times what doesn't depend on zi
            e.on2nd = _tm(data) and t.name in ("avXAlt", "totXAlt")         # reads the second mode's values
        else:
            label, row, stat, dy, ego, *tie = _basic(t.name, t.args, data, nk)
            e = Effect(repr(t), label, row, stat, dy, ego)
            e.tie, e.egow = (tie or [None])[0], ego or t.name in ("outAct", "outActSqrt")
            if t.name in COVARIATE and t.name != "X":    # creation/maintenance weights: observed values only
                bx = _bk(data, t.args[0])
                oks = [None] if bx is not None or t.name == "sameX" else [data.observed(t.args[0], m)
                                                                          for m in data.periods(t.args[0])]
                if bx is not None and t.name in ("simX", "sameX"):
                    e.wmask = lambda S, bx=bx: S.pairs[bx]       # pairs observed at the start, as RSiena's targets
                elif any(ok is not None for ok in oks):
                    oks = [np.ones(data.n, bool) if ok is None else ok for ok in oks]
                    ms = [{"egoX": ok[:, None], "altX": ok[None, :]}.get(t.name, ok[:, None] & ok[None, :])
                          for ok in oks]
                    e.wmask = lambda S, ms=ms: _at(data, ms)
            if t.name in CROSS:
                e.wk = _wk(data, t.args, nk)
        e.term, e.bk, e.net = t, bk, nk      # the compiled sampler maps it by name (ergmkernel._SaomSpec)
        return e

    def add(t, kind="eval", fixed=None, bk=None, test=False, nk=0):
        beh = bk is not None
        if t.name in ("Behaviour", "Network"):
            if beh or nk or kind != "eval" or fixed is not None:
                raise GuessError(f"{t!r}: write {t.name}(...) on its own, not inside another wrapper")
            for it in as_formula(t.args[1] if isinstance(t.args[1], (Term, Formula)) else str(t.args[1])):
                if t.name == "Behaviour":
                    add(it, bk=bnames.index(str(t.args[0])))
                else:
                    add(it, nk=names.index(str(t.args[0])))
            return
        if t.name == "fix":
            if len(t.args) != 2:
                raise GuessError("fix takes an effect and its value, e.g. fix(transTies, 0)")
            return add(_one(t.args[0], "fix"), kind, float(t.args[1]), bk, test, nk)
        if t.name == "timeDummy":
            M = len(data.Y) - 1
            if len(t.args) != 2 or t.kw or not str(t.args[1]).isdigit() or not 1 <= int(str(t.args[1])) <= M:
                raise GuessError(f"timeDummy takes a network effect and a period from 1 to {M}, e.g. timeDummy(recip, 2)")
            if bk is not None or kind != "eval" or fixed is not None or test:
                raise GuessError(f"{t!r}: timeDummy goes around a network effect, on its own")
            p = int(str(t.args[1])) - 1
            e = base(_one(t.args[0], "timeDummy"), None, nk)
            # the effect times the period-p dummy centered over the periods (RSiena's varCovar centering);
            # data.m is the period simulated or counted
            row, stat = e.row, e.stat
            e.row = lambda R, row=row: row(R) * ((data.m == p) - 1 / M)
            if stat is not None:
                e.stat = lambda W, stat=stat: stat(W) * ((data.m == p) - 1 / M)
            e.tie, e.kind, e.fixed, e.tested, e.on2 = None, "eval", None, False, nk > 0
            e.dummy = (p, M, e.term)
            e.term, e.key, e.label = t, repr(t), f"{e.label} (period {p + 1} dummy)"
            if nk:
                e.key, e.label = f"{names[nk]}: {e.key}", f"{names[nk]}: {e.label}"
            if any(x.key == e.key for x in sum(outs + bouts, [])):
                raise GuessError(f"{e.key} is in the model twice")
            outs[nk].append(e)
            return
        if t.name == "test":
            if len(t.args) != 1 or t.kw:
                raise GuessError("test takes one effect, e.g. test(cycle3) (held at 0, with a score-type test)")
            return add(_one(t.args[0], "test"), kind, 0.0 if fixed is None else fixed, bk, True, nk)
        if t.name in ("creation", "maintenance"):
            if kind != "eval" or fixed is not None:
                raise GuessError(f"{t!r}: write creation(...) and maintenance(...) on their own (fix inside them)")
            if beh and data.behs[bk].cont:
                raise GuessError(f"{t!r}: a continuous behaviour has no creation or maintenance effects")
            for x in t.args:
                for it in as_formula(x if isinstance(x, (Term, Formula)) else str(x)):
                    add(it, t.name, bk=bk, nk=nk)
            return
        if t.name == "rate":
            at = f"{data.behs[bk].name}: " if beh else f"{names[nk]}: " if nk else ""
            tgt = -1 - bk if beh else nk
            if beh and data.behs[bk].cont:
                raise GuessError(f"{t!r}: a continuous behaviour has no rate effects (its time scale per period)")
            for x in t.args:
                for it in as_formula(x if isinstance(x, (Term, Formula)) else str(x)):
                    if it.name in ("outRate", "inRate", "outdegree") and not it.args:      # the degree at each moment
                        rates.append((f"{at}rate({it!r})", f"{at}{'in' if it.name == 'inRate' else 'out'}degree effect "
                                      "on rate", "in" if it.name == "inRate" else "out", tgt))
                        continue
                    if it.name != "egoX" or len(it.args) != 1 or _bk(data, it.args[0]) is not None:
                        raise GuessError(f"rate({it!r}): rate effects are rate(egoX(field)) of a covariate, "
                                         "rate(outRate) and rate(inRate)")
                    if str(it.args[0]) in data.changing:
                        # shortcut: rate effects read one value per actor; per period when someone needs it
                        raise GuessError(f"rate({it!r}): a rate effect takes a covariate that doesn't change "
                                         "(leave it out of changing=)")
                    v, label, _r = data.centered(it.args[0])
                    rates.append((f"{at}rate({it!r})", f"{at}effect {label} on rate", v, tgt))
            return
        if t.name == ":":
            a, b = (base(_one(x, "an interaction"), bk, nk) for x in t.args)
            if beh:          # the manual's (45): s_a s_b / z_i, a (or b) being z_i times something without z_i
                if not (a.ok or b.ok):
                    raise GuessError(f"{t!r}: a behaviour interaction needs one of its effects to be z times something "
                                     "else (linear, avAlt, indeg, outdeg, effFrom, ...; not quad, avSim or totSim)")
                a, b = (a, b) if a.ok else (b, a)
                e = Effect(repr(t), f"{a.label} x {b.label.split(': ', 1)[1]}", None, None, False, False,
                           beh=lambda xr, xc, z, zi, i, Z: a.beh(xr, xc, z, np.ones_like(zi), i, Z) * b.beh(xr, xc, z, zi, i, Z),
                           pair=(a, b))
                e.ok = b.ok
            else:
                if not (a.dyadic and b.dyadic or a.ego or b.ego):
                    raise GuessError(f"{t!r}: an interaction needs both effects dyadic, or one of them an ego "
                                     "effect (egoX, inAct, outdegree)")
                e = Effect(repr(t), f"{a.label} x {b.label}", lambda R: a.row(R) * b.row(R), None,
                           a.dyadic and b.dyadic, a.ego and b.ego, pair=(a, b))
            e.term, e.bk, e.net = t, bk, nk
        else:
            e = base(t, bk, nk)
        e.kind, e.fixed, e.tested, e.on2 = kind, fixed, test, nk > 0
        if kind != "eval":
            e.key = f"{kind}({e.key})"
        if fixed is not None and not (test and fixed == 0):
            e.key = f"fix({e.key}, {fixed:g})"
        if test:
            e.key = f"test({e.key})"
        if beh or nk:
            e.key = f"{data.behs[bk].name if beh else names[nk]}: {e.key}"
            e.label = e.label if beh else f"{names[nk]}: {e.label}"
        if any(x.key == e.key for x in sum(outs + bouts, [])):
            raise GuessError(f"{e.key} is in the model twice")
        (bouts[bk] if beh else outs[nk]).append(e)

    def add_cont(name):
        e = base(Term(name), 0)
        e.kind, e.fixed, e.tested, e.on2, e.key = "eval", None, False, False, f"{data.beh.name}: {name}"
        return e
    for t in model:
        add(t)
    if not outs[0]:
        raise GuessError("saom needs at least one effect, e.g. saom(outdegree + recip, waves=...)")
    if data.beh is not None and data.beh.cont:       # RSiena's defaults: feedback and intercept are always there
        have = {e.term.name for e in bouts[0]}
        bouts[0] = [add_cont(nm) for nm in ("feedback", "intercept") if nm not in have] + bouts[0]
        if data.mode1 is not None or data.obs is not None:
            # shortcut: one-mode networks with no missing ties; two-mode and missing ties when someone needs them
            raise GuessError("saom: a continuous behaviour goes with one-mode networks with no missing ties, for now")
    if any(not b for b in bouts):
        raise GuessError("Behaviour needs its effects, e.g. Behaviour(drink, linear + quad + avSim)")
    if any(not o for o in outs[1:]):
        raise GuessError("Network needs its effects, e.g. Network(advice, outdegree + recip + crprod)")
    return rates, sum(outs + bouts, [])


def _contrib(e, X, z=None, W=None):
    """Each tie's contribution C[b, i, j] (the change from creating i -> j), from the rows."""
    B, n = X.shape[:2]
    ind, outd = X.sum(1), X.sum(2)
    W = None if W is None else [np.broadcast_to(w, X.shape) for w in _wl(W)]
    return np.stack([e.row(_Row(X, np.full(B, i), ind, outd, z, W)) for i in range(n)], 1)


def _weights(e, X0, X1, z, made, W=None):
    """Each tie's own weight w_ij (s_i = sum_j x_ij w_ij), as RSiena's creation and maintenance
    targets weigh the ties made or dropped: at the period's end for ties made, at its start
    for ties dropped, and at the start for weights of the ego alone (degrees)."""
    if e.pair:
        return _weights(e.pair[0], X0, X1, z, made, W) * _weights(e.pair[1], X0, X1, z, made, W)
    X = X1 if made and not e.egow else X0
    return e.tie(_Whole(X, z)) if e.tie else _contrib(e, X, z, W)


def statistics(effs, X0, X1, z0=None, z1=None, ok0=None, ok=None, W=None, Zo=None):
    """(B, effects) statistics of networks X1 and behaviour z1 (centered) reached from X0 and
    z0: each actor's statistic summed; creation effects sum the weights of the ties created,
    maintenance effects minus those of the ties dropped (_weights). Network effects read the
    behaviour at the start (z0; a list with several behaviours), behaviour effects the network
    at the start (X0). With missing behaviour values (as RSiena's targets): ok0, the actors
    observed at the start (a list as z0), whose similarities count in network effects; ok, those
    observed at both ends, the only egos and alters behaviour effects count (z0, z1 are 0 for
    the others). A behaviour's creation effects sum, over the actors who went up, the statistic
    at the end less that at the start (the manual's (48)); its maintenance (endowment) effects,
    over those who went down, the start's less the end's (49). W: every network at the start
    (a list), for cross-network effects; Zo: every behaviour (centered) at the start, for
    effects of another behaviour."""
    W = None if W is None else [np.broadcast_to(w, X1.shape) for w in _wl(W)]
    Wh, out = _Whole(X1, z0, ok0, W), []
    Zs = None if Zo is None else [np.reshape(z, (-1, 1, np.shape(z)[-1])) for z in Zo]
    for e in effs:
        if e.beh is not None and e.term.name == "feedback":
            out.append((z1 * z0).sum(1))                 # a continuous behaviour's next value times its last
        elif e.beh is not None:
            xa = X0 if ok is None or e.term.name not in ("avSim", "totSim", "avAlt", "avXAlt", "totXAlt") or e.on2nd else X0 * ok
            ar = np.arange(X0.shape[1])
            v = e.beh(xa, X0.swapaxes(1, 2), z1[:, None, :], z1, ar, Zs)
            if e.kind != "eval":         # creation: those who went up, end less start; maintenance: down, start less end
                v0 = e.beh(xa, X0.swapaxes(1, 2), z1[:, None, :], z0, ar, Zs)
                v = (v - v0) * (z1 > z0) if e.kind == "creation" else (v0 - v) * (z1 < z0)
            out.append((v if ok is None else v * ok).sum(1))
        elif e.kind == "eval" and e.stat is not None:
            out.append(e.stat(Wh).sum(1))
        elif e.kind == "eval" and not (e.pair[0].dyadic and e.pair[1].dyadic):
            a, b = e.pair if e.pair[0].ego else e.pair[::-1]
            C = _contrib(a, X1, z0, W)
            n = X1.shape[1]
            out.append((C[:, np.arange(n), (np.arange(n) + 1) % n] * b.stat(Wh)).sum(1))   # ego value x statistic
        elif e.kind == "maintenance":
            out.append(-(X0 * (1 - X1) * _weights(e, X0, X1, z0, False, W) * e.wmask(Wh)).sum((1, 2)))
        elif e.kind == "creation":
            out.append((X1 * (1 - X0) * _weights(e, X0, X1, z0, True, W) * e.wmask(Wh)).sum((1, 2)))
        else:
            out.append((X1 * _contrib(e, X1, z0, W)).sum((1, 2)))
    return np.stack(out, 1)


def _nrates(data):
    """The number of basic rate parameters: one per period for the network, and for the behaviour."""
    if isinstance(data, Groups):
        return data.R
    return (len(data.Y) - 1) * (1 + len(data.nets) + len(data.behs))


def _zrate(data):
    """Where the behaviours' rates start: after the networks' (each behaviour's periods in turn)."""
    return (len(data.Y) - 1) * (1 + len(data.nets))


class Groups:
    """Several groups estimated together (RSiena's sienaGroupCreate): each group's periods run
    on its own, with its own basic rates; the rate effects and objective-function effects are
    shared. parts: [(data, rates, effs)] per group; a group's parameters are its basic rates,
    then the shared ones (cols), and its periods are a span of all the periods."""

    def __init__(self, parts):
        self.parts, Rs = parts, [_nrates(d) for d, _r, _e in parts]
        self.R, shared = sum(Rs), len(parts[0][1]) + len(parts[0][2])
        self.cols, self.spans, at, m = [], [], 0, 0
        for (d, _r, _e), r in zip(parts, Rs):
            self.cols.append(np.r_[at:at + r, self.R:self.R + shared])
            self.spans.append(slice(m, m + len(d.Y) - 1))
            at, m = at + r, m + len(d.Y) - 1
        self.M = m

    def simulate(self, theta, B, rng, keep, score, parts):
        Zp, Jp, ends, zends = np.zeros((B, self.M, len(theta))), np.zeros((B, self.M, len(theta))), [], []
        for (d, r, e), c, sp in zip(self.parts, self.cols, self.spans):
            got = simulate(d, r, e, theta[c], B, rng, keep, score, parts=True)
            Zp[:, sp, c], Jp[:, sp, c] = got[0], got[1]
            if keep:
                ends, zends = ends + got[2], zends + got[3]
        Z, J = (Zp, Jp) if parts else (Zp.sum(1), Jp.sum(1))
        return (Z, J, ends, zends) if keep else (Z, J)


def parts_of(fit):
    """A fit's groups: [(label, data, rates, effs, theta)], one ("", ...) for a single group."""
    data, rates, effs = fit._sim
    if isinstance(data, Groups):
        return [(gl, d, r, e, fit.theta[c]) for gl, (d, r, e), c in zip(fit.groups, data.parts, data.cols)]
    return [("", data, rates, effs, fit.theta)]


def pick_group(fit, group, cmd):
    """parts_of(fit), or the one group named (its label: g1, g2, ... or the group field's value)."""
    parts = parts_of(fit)
    if group is None:
        return parts
    got = [p for p in parts if p[0] == str(group)]
    if len(parts) == 1 or not got:
        raise GuessError(f"{cmd}: group= names one of the fit's groups" +
                         (f" ({', '.join(p[0] for p in parts)})" if len(parts) > 1 else " (this fit has one)"))
    return got


def net_names(data):
    """The networks' names: the first's (None if unnamed), then each Network(...)'s."""
    return [data.netname] + [x.name for x in data.nets]


def which_net(data, network, cmd):
    """The index of the network named (network=: a network's name; None: the first, 0)."""
    if network is None:
        return 0
    names = net_names(data)
    if str(network) in names:
        return names.index(str(network))
    raise GuessError(f"{cmd}: network= names one of the fit's {'two ' if len(names) == 2 else ''}networks "
                     f"({', '.join(str(x) for x in names if x)})"
                     if data.nets else f"{cmd}: network= is for fits with two or more networks")


def add_tie(g, data, i, j, k=0):
    """Adds data's tie i -> j of network k (0 the first) to the graph g, marked as that network's (its
    0/1 edge field or relation); a two-mode network read from undirected edges gets undirected ones."""
    e = g.addEdge(g._nodes[data.names[i]], g._nodes[data.names[j]], not (data.undirected and _tm(data, k)))
    if data.nets:
        names = net_names(data)
        name, on = (names[k], True) if k or data.netname else (names[1], False)
        if name in g.edge_schema:
            setattr(e, name, on)
        elif on:
            e.relation = name
    return e


def combine_p(ps, samples):
    """Fisher's and the inverse normal (Liptak's) combinations of independent Monte Carlo p-values
    from samples simulations each, as the RSiena manual (section 6.15.3) suggests for sienaGOF over
    groups; p = 0 or 1 counts as half a simulation away, to keep both finite."""
    from statistics import NormalDist
    N, h = NormalDist(), 0.5 / samples
    ps = [min(max(p, h), 1 - h) for p in ps]
    fisher = -2 * sum(math.log(p) for p in ps)
    z = sum(N.inv_cdf(1 - p) for p in ps) / math.sqrt(len(ps))
    return chi2_p(fisher, 2 * len(ps)), 1 - N.cdf(z)


def _groups(effs, K, nb):
    """The slices of effs (and of their parameters) of each network, then of each behaviour (effects() orders them so)."""
    out, at = [], 0
    for test in [lambda e, k=k: e.beh is None and e.net == k for k in range(K)] + [lambda e, b=b: e.bk == b for b in range(nb)]:
        c = sum(1 for e in effs if test(e))
        out.append(slice(at, at + c))
        at += c
    return out[:K], out[K:]


def _period(data, effs, theta, P, m, B, rng, J=None, rec=None, tau=0.0, Jt=None):
    """simulate's numpy ministeps of period m, one step for all runs at once, in time order
    (Gillespie). P: the period's rates (_rates_at); theta: the effects' parameters (as effs) and
    J the view of their score functions (B, effects; None: no scores). Returns the networks
    reached (a list: the first, then each Network's), the behaviours (raw values; a list), and
    per network (its opportunities per actor (B, n), each actor's rate integrated over the
    period (B, n), its degree rate effects' score functions (B, len)) and per behaviour (the
    same, then its rate integrated over the period, (B,)). Absent actors (data's composition
    change) get no opportunities and no ties made or dropped. rec, a list (B = 1 only):
    appends each ministep as ("net", i, j) (j = i: no change; "net2", "net3", ... for the
    other networks) or ("beh", i, step), step -1, 0 or 1 ("beh2", ... for the other
    behaviours) (saomviz.saomPath). A behaviour moves within its observed range, and only up
    (or down) in a period where it only rose (fell) (RSiena's upOnly, downOnly). A continuous
    behaviour (the only one) moves by its SDE over each span between events (_sde), on the
    time scale tau; Jt (B,), the view of tau's score."""
    n, bhs = data.n, data.behs
    data.m = m
    nd = [data] + data.nets
    K, nb = len(nd), len(bhs)
    netP, behP = P
    gs, bgs = _groups(effs, K, nb)
    kinds = [np.array([{"eval": 0, "creation": 1, "maintenance": 2}[e.kind] for e in effs[g]])[None, :, None] for g in gs]
    bkind = [np.array([{"eval": 0, "creation": 1, "maintenance": 2}[e.kind] for e in effs[g]]) for g in bgs]
    bb = np.arange(B)
    steps = np.array([-1.0, 0.0, 1.0])
    act0 = data.act0[m] if data.act0 else np.ones(n, bool)
    events = data.events[m] if data.events else []
    ev_t = np.array([e[0] for e in events] + [np.inf])
    ev_a, ev_in = np.array([e[1] for e in events] + [0]), np.array([e[2] for e in events] + [True])
    active = np.repeat(act0[None], B, 0)
    alphas = [np.array([a for a, _k in dr]) for _l, dr in netP]
    zalphas = [np.array([a for a, _k in dr]) for *_x, dr in behP]
    Xs = [np.repeat(d.Y[m][None], B, 0) for d in nd]
    degs = [[Xk.sum(1), Xk.sum(2)] for Xk in Xs]
    zrs = [np.repeat(bh.waves[m][None], B, 0) for bh in bhs]   # raw values: exact, so sameX and the bounds compare exactly
    Cn, Ln, Dn = [np.zeros((B, n)) for _ in nd], [np.zeros((B, n)) for _ in nd], [np.zeros((B, len(a))) for a in alphas]
    Cz, Lz, Dz, Ltz = ([np.zeros((B, n)) for _ in bhs], [np.zeros((B, n)) for _ in bhs],
                       [np.zeros((B, len(a))) for a in zalphas], [np.zeros(B) for _ in bhs])
    t, nev, done = np.zeros(B), np.zeros(B, int), np.zeros(B, bool)

    def tie_step(on, k, lr, zc):
        """A ministep of network k for the runs on: the deciding actor, its alter."""
        Xk, dk, es, g = Xs[k], degs[k], effs[gs[k]], gs[k]
        Jk, be = None if J is None else J[:, g], theta[g]
        c = lr.cumsum(1)
        i = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
        Rw = _Row(Xk, i, dk[0], dk[1], zc, Xs if K > 1 else None)
        d = 1 - 2 * Rw.xi
        d[bb, i] = 0                             # j = i is "no change": every effect changes by 0
        E = np.stack([e.row(Rw) for e in es], 1) * d[:, None, :]
        if kinds[k].any():                       # creation counts when d = +1, maintenance when d = -1
            E = E * np.where(kinds[k] == 0, 1, np.where(kinds[k] == 1, d[:, None] > 0, d[:, None] < 0))
        U = np.einsum("bkn,k->bn", E, be)
        fk = nd[k].fixed[m] if nd[k].fixed else None
        shut = ~active if fk is None else ~active | fk[i]     # ties that can't change now
        if k == 0 and getattr(data, "maxdeg", None) is not None:
            shut = shut | ((Rw.xi == 0) & (dk[1][bb, i] >= data.maxdeg)[:, None])
        shut[bb, i] = False
        U = np.where(shut, -np.inf, U)
        P = np.exp(U - U.max(1, keepdims=True))
        c = P.cumsum(1)
        j = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
        if Jk is not None:
            Jk += on[:, None] * (E[bb, :, j] - np.einsum("bkn,bn->bk", E, P) / c[:, -1:])
        ch = on & (j != i)
        if ch.any():
            b, ii, jj = bb[ch], i[ch], j[ch]
            s = 1 - 2 * Xk[b, ii, jj]
            Xk[b, ii, jj] += s
            dk[1][b, ii] += s
            dk[0][b, jj] += s
        return i, j

    while not done.all():
        lrs, dvs = [], []
        for k in range(K):
            lr, dv = netP[k][0] * active, None
            if netP[k][1]:
                dv = np.stack([degs[k][1] if kd == "out" else degs[k][0] for _a, kd in netP[k][1]], 2)
                lr = lr * np.exp(dv @ alphas[k])
            lrs.append(lr)
            dvs.append(dv)
        zl = []                                  # per behaviour: who has it, rates per actor (None: alike), total, degrees
        for b in range(nb):
            lz, fac, dr = behP[b]
            actz = active if data.mode1 is None else active & data.mode1     # who has the behaviour
            if fac is None and not dr:
                zl.append((actz, None, lz / n * actz.sum(1), None))
                continue
            lzi, dvz = lz / n * actz * (1.0 if fac is None else fac), None
            if dr:
                dvz = np.stack([degs[0][1] if kd == "out" else degs[0][0] for _a, kd in dr], 2)
                lzi = lzi * np.exp(dvz @ zalphas[b])
            zl.append((actz, lzi, lzi.sum(1), dvz))
        tot = lrs[0].sum(1)
        for x in zl:
            tot = tot + x[2]
        for lr in lrs[1:]:
            tot = tot + lr.sum(1)
        with np.errstate(divide="ignore"):
            tn = t + rng.exponential(size=B) / tot
        te = ev_t[nev]
        stop = np.where(done, t, np.minimum(np.minimum(tn, te), 1.0))
        span = stop - t
        if nb and bhs[0].cont:
            zrs[0] = _sde(data, effs[bgs[0]], theta[bgs[0]], Xs[0], zrs[0], tau, span, zl[0][0], rng,
                          None if J is None else J[:, bgs[0]], Jt)
        for k in range(K):
            Ln[k] += lrs[k] * span[:, None]
            if dvs[k] is not None:
                Dn[k] -= np.einsum("bn,bnh->bh", lrs[k], dvs[k]) * span[:, None]
        for b, (actz, lzi, lzr, dvz) in enumerate(zl):
            Ltz[b] += lzr * span
            Lz[b] += (behP[b][0] / n * actz if lzi is None else lzi) * span[:, None]
            if dvz is not None:
                Dz[b] -= np.einsum("bn,bnh->bh", lzi, dvz) * span[:, None]
        hit = ~done & (te < tn) & (te <= 1)                # an actor joins or leaves first
        on = ~done & ~hit & (tn <= 1)
        done |= ~hit & ~on
        t = stop
        if hit.any():
            k = nev[hit]
            active[bb[hit], ev_a[k]] = ev_in[k]
            nev[hit] += 1
        if not on.any():
            continue
        u = rng.random(B) * tot if nb or K > 1 else np.full(B, np.inf)
        taken, c, onz, onk = np.zeros(B, bool), 0.0, [], [None]
        for x in zl:                                 # which kind of ministep: behaviours, other networks, the first
            c = c + x[2]
            onz.append(on & ~taken & (u < c))
            taken |= onz[-1]
        for lr in lrs[1:]:
            c = c + lr.sum(1)
            onk.append(on & ~taken & (u < c))
            taken |= onk[-1]
        onk[0] = on & ~taken
        Zc = [zr - bh.mean for zr, bh in zip(zrs, bhs)]
        zc = None if not nb else Zc[0] if nb == 1 else Zc
        for k in range(K):
            if not onk[k].any():
                continue
            i, j = tie_step(onk[k], k, lrs[k], zc)
            Cn[k][bb[onk[k]], i[onk[k]]] += 1
            if dvs[k] is not None:
                Dn[k] += onk[k][:, None] * dvs[k][bb, i]
            if rec is not None and onk[k][0]:
                rec.append(("net" if k == 0 else f"net{k + 1}", int(i[0]), int(j[0])))
        for b, onb in enumerate(onz):                # a step down, none, or up, within the observed range
            if not onb.any():
                continue
            bh, (actz, lzi, _l, dvz), g = bhs[b], zl[b], bgs[b]
            c = (actz if lzi is None else lzi).cumsum(1)
            i = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
            xr, xc, zi = Xs[0][bb, i], Xs[0][bb, :, i], Zc[b][bb, i]
            S = np.stack([np.stack([e.beh(xr, xc, Zc[b], zi + d, i, Zc) for d in steps], 1) for e in effs[g]], 1)
            E = S - S[:, :, 1:2]
            if bkind[b].any():                       # creation counts going up, maintenance (endowment) going down
                E[:, bkind[b] == 1, 0] = 0
                E[:, bkind[b] == 2, 2] = 0
            U = np.einsum("bkd,k->bd", E, theta[g])
            to = zrs[b][bb, i][:, None] + steps
            U = np.where((to >= bh.lo) & (to <= bh.hi), U, -np.inf)
            if bh.only[m]:
                U[:, 1 - bh.only[m]] = -np.inf
            P = np.exp(U - U.max(1, keepdims=True))
            c = P.cumsum(1)
            j = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), 2)
            if J is not None:
                J[:, g] += onb[:, None] * (E[bb, :, j] - np.einsum("bkd,bd->bk", E, P) / c[:, -1:])
            zrs[b][bb[onb], i[onb]] += steps[j[onb]]
            Cz[b][bb[onb], i[onb]] += 1
            if dvz is not None:
                Dz[b] += onb[:, None] * dvz[bb, i]
            if rec is not None and onb[0]:
                rec.append(("beh" if b == 0 else f"beh{b + 1}", int(i[0]), int(steps[j[0]])))
    return Xs, zrs, list(zip(Cn, Ln, Dn)), list(zip(Cz, Lz, Dz, Ltz))


def _sde(data, bes, gamma, X, zr, tau, span, act, rng, Jz, Jt):
    """A continuous behaviour over spans of time (B,) with the network X fixed (Niezink &
    Snijders 2017): dz_i = tau (a z_i + d_i) dt + sqrt(tau) dW_i, a the feedback and d_i the
    other effects' drift (intercept + sum of beta_k s_ik(X, z), s_ik the effect's statistic per
    unit of z_i, taken at the span's start), z centered; the exact Gaussian step of that linear
    SDE. Adds the steps' log-density scores to Jz (effects) and Jt (tau). Present actors (act) move."""
    bh, n = data.beh, data.n
    zc = zr - bh.mean
    fb = [k for k, e in enumerate(bes) if e.term.name == "feedback"][0]
    others = [k for k in range(len(bes)) if k != fb]
    a = gamma[fb] if abs(gamma[fb]) > 1e-4 else math.copysign(1e-4, gamma[fb])
    ar, one = np.arange(n), np.ones((len(X), n))
    Xt = X.swapaxes(1, 2)
    Sk = np.stack([bes[k].beh(X, Xt, zc[:, None, :], one, ar, None) - bes[k].beh(X, Xt, zc[:, None, :], 0 * one, ar, None)
                   for k in others], 2) if others else np.zeros((len(X), n, 0))
    d = Sk @ gamma[others]
    s = span[:, None]
    c = a * tau * s
    E, F = np.exp(c), np.expm1(c) / a
    v = np.expm1(2 * c) / (2 * a)
    mu = E * zc + F * d
    mv = act & (s > 0)
    vs = np.where(mv, v, 1.0)
    x = np.where(mv, rng.standard_normal(zc.shape) * np.sqrt(vs), 0.0)
    if Jz is not None:
        q1, q2 = x / vs, np.where(mv, x * x / (2 * vs * vs) - 1 / (2 * vs), 0.0)
        Jz[:, fb] += (q1 * (tau * s * E * zc + d * (tau * s * E * a - np.expm1(c)) / a ** 2)
                      + q2 * (E * E * tau * s / a - np.expm1(2 * c) / (2 * a * a))).sum(1)
        if others:
            Jz[:, others] += np.einsum("bn,bnk->bk", q1 * F, Sk)
        Jt += (q1 * E * s * (a * zc + d) + q2 * E * E * s).sum(1)
    return np.where(mv, mu + x + bh.mean, zr)


def _rates_at(data, rates, theta, m):
    """Period m's rates: per network, (its rates apart from degree rate effects (n,), its degree
    rate effects [(parameter, "out" or "in")]); per behaviour, (its rate for all actors, its
    covariate rate effects' factor per actor (n,; None: none), its degree rate effects, on the
    first network's degrees)."""
    M, R = len(data.Y) - 1, _nrates(data)
    cov = lambda tg: [(R + h, v) for h, (_k, _l, v, o) in enumerate(rates) if not isinstance(v, str) and o == tg]  # noqa: E731
    deg = lambda tg: [(theta[R + h], v) for h, (_k, _l, v, o) in enumerate(rates) if isinstance(v, str) and o == tg]  # noqa: E731
    nets = []
    for k in range(1 + len(data.nets)):
        lam = theta[k * M + m] * np.exp(sum((theta[h] * v for h, v in cov(k)), np.zeros(data.n)))
        if data.mode1 is not None:
            lam = lam * data.mode1                   # the second mode's nodes never act
        nets.append((lam, deg(k)))
    behs = [(theta[_zrate(data) + b * M + m] * data.n,
             np.exp(sum(theta[h] * v for h, v in cov(-1 - b))) if cov(-1 - b) else None, deg(-1 - b))
            for b in range(len(data.behs))]
    return nets, behs


def _stats(data, rates, effs, m, X, zr, X2=None):
    """(B, parameters) statistics of period m's ends X and raw behaviours zr: the rate targets
    (ties changed, behaviour steps, rate effects' weighted changes), then statistics(). Tie
    variables missing at either end count as 0, on both sides of the moment equations, and so
    do behaviour values (centered) missing at the start for network effects, or at either end
    for the behaviour's (RSiena's targets). Several networks: X a list of their ends (or X2 the
    second's), each with its ties changed and its effects' statistics (its missing ties left out
    alike); cross-network effects take the other network at the period's start (imputed).
    Several behaviours: zr a list; effects of another behaviour take it at the start."""
    M, R, bhs, nets = len(data.Y) - 1, _nrates(data), data.behs, [data] + data.nets
    data.m = m
    Xs = list(X) if isinstance(X, (list, tuple)) else [X] + ([] if X2 is None else [X2])
    zrs = list(zr) if isinstance(zr, (list, tuple)) else [] if zr is None else [zr]
    k0 = R + len(rates)
    out = np.zeros((len(Xs[0]), k0 + len(effs)))
    ends = []                    # each network's start and end, missing ties left out
    for k, (d, Xk) in enumerate(zip(nets, Xs)):
        A0, A1 = d.Y[m][None], Xk
        if d.obs and d.obs[m] is not None:
            A0, A1 = A0 * d.obs[m], A1 * d.obs[m]
        dif = np.abs(A1 - A0)
        if d.post and d.post[m] is not None:       # RSiena's distance leaves out ties fixed only at the end
            dif = dif * ~d.post[m][0]
        out[:, k * M + m] = dif.sum((1, 2))
        ends.append((A0, A1))
    zs, zks = [], []                 # per behaviour: (z0, z1, ok0, ok) for statistics(); its changes (masked)
    for b, (bh, zb) in enumerate(zip(bhs, zrs)):
        zo, z0k = (bh.obs[m], bh.seen[m]) if bh.obs else (1.0, None)
        dz = (zb - bh.waves[m]) * zo
        out[:, _zrate(data) + b * M + m] = (dz ** 2 if bh.cont else np.abs(dz)).sum(1)    # a continuous one's: squared change
        zs.append(((bh.waves[m] - bh.mean) * (1.0 if z0k is None else z0k), (zb - bh.mean) * zo, z0k,
                   None if z0k is None else zo))
        zks.append(np.abs(dz))
    for h, (_k, _l, v, tg) in enumerate(rates):     # an outRate/inRate weighs changes by the degree at the start
        A0, A1 = ends[max(tg, 0)]
        w = v if not isinstance(v, str) else A0.sum(2 if v == "out" else 1)
        out[:, R + h] = ((np.abs(A1 - A0).sum(2) if tg >= 0 else zks[-1 - tg]) * w).sum(1)
    Z0 = [z[0] for z in zs]
    W = [d.Y[m][None] for d in nets] if len(nets) > 1 else None
    z0, ok0 = (Z0, [z[2] for z in zs]) if len(zs) > 1 else (zs[0][0], zs[0][2]) if zs else (None, None)
    for k in range(len(nets)):
        idx = [h for h, e in enumerate(effs) if e.beh is None and e.net == k]
        out[:, k0 + np.array(idx, int)] = statistics([effs[h] for h in idx], *ends[k], z0, None, ok0, W=W)
    for b, z in enumerate(zs):
        idx = [h for h, e in enumerate(effs) if e.bk == b]
        out[:, k0 + np.array(idx, int)] = statistics([effs[h] for h in idx], *ends[0], *z, Zo=Z0 if len(zs) > 1 else None)
    return out


def simulate(data, rates, effs, theta, B, rng, keep=False, score=True, parts=False):
    """B runs of every period at theta, each from the observed wave: statistics Z and score
    functions J (B, parameters; zero unless score); parts: per period instead (B, periods,
    parameters), summing to them; keep: also the networks (per period X, or a tuple of every
    network's with several) and behaviours (raw values; a tuple with several) reached. theta:
    network rates (each network's periods in turn), behaviour rates (likewise), rate effects,
    network effects (each network's in turn), behaviour effects. The ministeps run in the
    compiled kernel when there is one (under ergm's engine= setting, as ergm.simulate), else in
    numpy (_period)."""
    from . import ergmkernel
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    if isinstance(data, Groups):
        return data.simulate(theta, B, rng, keep, score, parts)
    M, n, q, bhs = len(data.Y) - 1, data.n, len(rates), data.behs
    nd = [data] + data.nets
    R, zat = _nrates(data), _zrate(data)
    k0 = R + q                                   # the effects' parameters: each network's, then each behaviour's
    V = np.array([v if not isinstance(v, str) else np.zeros(n) for _k, _l, v, _o in rates]).T.reshape(n, q)
    tg = np.array([o for *_x, o in rates], int)                   # the rate effects' targets
    Zp, Jp = np.zeros((B, M, len(theta))), np.zeros((B, M, len(theta)))
    ends, zends = [], []
    why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(data, effs)
    cont = bool(bhs) and bhs[0].cont
    for m in range(M):
        P = _rates_at(data, rates, theta, m)
        tau = 0.0
        if cont:                                     # a continuous behaviour: a time scale, no ministeps
            tau, P = P[1][0][0] / n, (P[0], [(0.0, None, [])])
        J = Jp[:, m]
        got = None
        if not why:
            got = ergmkernel.saom_period(data, effs, theta[k0:], P, m, B, score, rng, tau)
        if got is not None:
            ENGINES_RUN.add("kernel")
            Xs, zrs, nets, behs, Jk, tsc = got
            J[:, k0:] += Jk
            if tau:
                J[:, zat + m] = tsc                      # a continuous behaviour: tau's score
        else:
            _python_sampler(why or "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)")
            Xs, zrs, nets, behs = _period(data, effs, theta[k0:], P, m, B, rng, J[:, k0:] if score else None,
                                          tau=tau, Jt=J[:, zat + m] if score else None)
        for k, d in enumerate(nd):
            J[:, k * M + m] = (nets[k][0].sum(1) - nets[k][1].sum(1)) / theta[k * M + m]
            if d.post and d.post[m] is not None:       # ties structurally fixed at the period's end
                at, val = d.post[m]
                Xs[k] = np.where(at, val, Xs[k])
        for b, bh in enumerate(bhs):
            if not bh.cont:
                J[:, zat + b * M + m] = (behs[b][0].sum(1) - behs[b][3]) / theta[zat + b * M + m]
        if q:
            for t in [0] + [t for t in sorted(set(tg) - {0}, key=lambda t: (t < 0, abs(t)))]:
                Ck, Lk, Dk = nets[t][:3] if t >= 0 else behs[-1 - t][:3]
                J[:, R:k0] += (Ck - Lk) @ (V * (tg == t))
                J[:, [R + h for h, (_k, _l, v, o) in enumerate(rates) if isinstance(v, str) and o == t]] += Dk
        Zp[:, m] = _stats(data, rates, effs, m, Xs, zrs)
        if keep:
            ends.append(tuple(Xs) if len(Xs) > 1 else Xs[0])
            zends.append(None if not zrs else zrs[0] if len(zrs) == 1 else tuple(zrs))
    Z, J = (Zp, Jp) if parts else (Zp.sum(1), Jp.sum(1))
    return (Z, J, ends, zends) if keep else (Z, J)


def _runs(data, rates, effs, theta, count, rng):
    """simulate in chunks of 100 runs (memory grows with runs x n x n), per period."""
    parts = []
    for k in range(0, count, 100):
        progress(k, count, "simulations")
        parts.append(simulate(data, rates, effs, theta, min(100, count - k), rng, parts=True))
    return np.concatenate([z for z, _j in parts]), np.concatenate([j for _z, j in parts])


def _fd(data, rates, effs, theta, count, rng, cols):
    """dE[Z]/dtheta_k (p, len(cols)) by central differences with common random numbers: for a
    continuous behaviour's time scales and feedback, which set the SDE's variance: their score
    functions sum over its many short steps and get too noisy (the path pins the diffusion down)."""
    seed, out = int(rng.integers(2 ** 63)), []
    for k in cols:
        h = 0.05 * (1 + abs(theta[k]))
        Z = [_runs(data, rates, effs, theta + sg * h * (np.arange(len(theta)) == k), count,
                   np.random.default_rng(seed))[0].sum(1) for sg in (1, -1)]
        out.append((Z[0] - Z[1]).mean(0) / (2 * h))
    return np.array(out).T


def _cov(A, B):
    return (A - A.mean(0)).T @ (B - B.mean(0)) / len(A)


def _deriv(Zp, Jp):
    """The derivative matrix from per-period statistics and score functions (runs, periods,
    parameters): the sum of each period's covariance. The periods are simulated independently,
    so the cross-period terms are 0 in expectation, and leaving them out (as RSiena's
    derivatives evidently do) removes their noise; with nearly collinear effects (an effect
    and its maintenance()) that noise made the standard errors swing from seed to seed."""
    return sum(_cov(Zp[:, m], Jp[:, m]) for m in range(Zp.shape[1]))


def _se_noise(Zp, Jp, free, eff, k=10):
    """The largest relative standard error (delete-a-group jackknife over k groups of runs) of
    the standard errors of the free effects eff (indices): how much they'd move with another seed."""
    F = np.flatnonzero(free)
    def se(keep):
        Di = np.linalg.inv(_deriv(Zp[keep], Jp[keep])[np.ix_(F, F)])
        S = np.cov(Zp[keep].sum(1).T, bias=True)[np.ix_(F, F)]
        return np.sqrt(np.clip(np.diag(Di @ S @ Di.T), 0, None))
    g = np.arange(len(Zp)) % k
    try:
        full, js = se(g >= 0), np.array([se(g != i) for i in range(k)])
    except np.linalg.LinAlgError:
        return np.inf
    rel = np.sqrt((k - 1) / k * ((js - js.mean(0)) ** 2).sum(0)) / np.where(full > 0, full, 1)
    sel = np.isin(F, eff)
    return float(rel[sel].max()) if sel.any() else 0.0


def estimate(data, rates, effs, theta, free, rng, D=None, n3=1000, phase3=None):
    """Robbins-Monro method of moments (Snijders 2001): phase 1 the derivative matrix (score
    functions), phase 2 the subphases with shrinking gain, phase 3 standard errors and the
    convergence t-ratios. Returns theta, cov, D, t-ratios, the overall maximum ratio and the
    number of simulations; phase3, a dict, gets phase 3's covariance S, deviations dev, and
    per-period statistics and score functions Zp, Jp (saomTest's time test)."""
    z = data.z
    p, M = len(theta), _nrates(data)
    sims = 0
    theta = theta.copy()
    cz = ([int(c[k]) for (d, _r, _e), c in zip(data.parts, data.cols) if d.beh and d.beh.cont        # each group's
           for k in range(_zrate(d), _zrate(d) + len(d.Y) - 1)] if isinstance(data, Groups) else
          [] if not (data.beh and data.beh.cont) else
          list(range(_zrate(data), _zrate(data) + len(data.Y) - 1)))      # a continuous behaviour's time scales
    fd = [k for k in cz + [p - len(effs) + h for h, e in enumerate(effs) if e.beh is not None and e.term.name == "feedback"]
          if free[k]]                    # the parameters of the SDE's variance: their score functions are too noisy

    def deriv(Zp, Jp, count):
        D = _deriv(Zp, Jp)
        if fd:
            D[:, fd] = _fd(data, rates, effs, theta, count, rng, fd)
        return D, (2 * len(fd) * count)
    # the ring: about how many simulations the three phases run
    expected = (N1 if D is None else 0) + sum(math.ceil(2.52 ** (k + 1) * (7 + p)) for k in range(SUBPHASES)) + n3

    def span(n):
        return progress_span(min(1, sims / expected), min(1, (sims + n) / expected))
    if D is None:
        with span(N1):
            Zp, Jp = _runs(data, rates, effs, theta, N1, rng)
        D, extra = deriv(Zp, Jp, N1)
        sims += N1 + extra
        Z = Zp.sum(1)
    Df = D[np.ix_(free, free)]
    Dw = (1 - DIAGONALIZE) * Df + DIAGONALIZE * np.diag(np.diag(Df))
    try:
        Dinv = np.linalg.inv(Dw)
    except np.linalg.LinAlgError:
        raise GuessError("saom: the derivative matrix is singular (an effect may be collinear or "
                         "constant in these data); drop or fix one") from None

    def step(th, dev, gain):
        s = gain * Dinv @ dev[free]
        cap = 1 + 0.5 * np.abs(th[free])                 # truncation: no jump beyond half the value plus one
        old = th[cz]
        th[free] -= np.clip(s, -cap, cap)
        th[:M] = np.maximum(th[:M], 0.05)                # rates stay positive
        th[cz] = np.maximum(th[cz], old / 2)             # time scales at most halve (near 0 the statistics go flat)

    if sims:                                             # phase 1's step
        step(theta, Z.mean(0) - z, FIRST_GAIN)
    gain = FIRST_GAIN
    for k in range(SUBPHASES):
        nmin = math.ceil(2.52 ** (k + 1) * (7 + p))       # RSiena's n2start = 2.52 (p + 7), times 2.52 per subphase
        total, prev, cross = np.zeros(p), None, np.zeros(p)
        for it in range(nmin + 200):
            progress(sims, expected, f"phase 2, subphase {k + 1} of {SUBPHASES}")
            Z, _J = simulate(data, rates, effs, theta, 1, rng, score=False)
            sims += 1
            dev = Z[0] - z
            if prev is not None:
                cross += dev * prev
            prev = dev
            step(theta, dev, gain)
            total += theta
            if it + 1 >= nmin and (cross[free] < 0).all():
                break
        theta[free] = total[free] / (it + 1)
        gain /= 2
    with span(n3):
        Zp, Jp = _runs(data, rates, effs, theta, n3, rng)
    sims += n3
    eff = np.arange(p - len(effs), p)
    for _ in range(0 if fd else 3):     # nearly collinear effects leave the s.e. noisy: up to 4 times the runs
        if _se_noise(Zp, Jp, free, eff) <= 0.15:
            break
        Zm, Jm = _runs(data, rates, effs, theta, n3, rng)
        Zp, Jp, sims = np.concatenate([Zp, Zm]), np.concatenate([Jp, Jm]), sims + n3
    Z = Zp.sum(1)
    sd = Z.std(0)
    dev = Z.mean(0) - z
    t = np.where(sd > 0, dev / np.where(sd > 0, sd, 1), 0.0)
    D, extra = deriv(Zp, Jp, n3)
    sims += extra
    S = np.cov(Z.T, bias=True).reshape(p, p)
    Sf = S[np.ix_(free, free)]
    try:
        Di = np.linalg.inv(D[np.ix_(free, free)])
        cov = np.zeros((p, p))
        cov[np.ix_(free, free)] = Di @ Sf @ Di.T
        overall = float(math.sqrt(max(dev[free] @ np.linalg.solve(Sf, dev[free]), 0.0)))
    except np.linalg.LinAlgError:
        raise GuessError("saom: phase 3's derivative or covariance matrix is singular (an effect may be "
                         "collinear or constant in these data)") from None
    if phase3 is not None:
        phase3.update(S=S, dev=dev, Zp=Zp, Jp=Jp)
    return theta, cov, D, t, overall, sims


def chi2_p(x, df):
    """P(chi-squared with df (a positive integer) degrees of freedom > x), in closed form."""
    h = max(float(x), 0.0) / 2
    if h == 0:
        return 1.0
    lh = math.log(h)                                   # terms in logs: no overflow for large df or x
    if df % 2 == 0:
        return min(1.0, sum(math.exp(i * lh - h - math.lgamma(i + 1)) for i in range(df // 2)))
    return min(1.0, math.erfc(math.sqrt(h)) + sum(math.exp((i - 0.5) * lh - h - math.lgamma(i + 0.5))
                                                  for i in range(1, (df + 1) // 2)))


def wald(theta, cov, idx):
    """Wald test that the parameters idx are all 0: (chi-squared, df, p)."""
    th = theta[idx]
    try:
        chi = float(th @ np.linalg.solve(cov[np.ix_(idx, idx)], th))
    except np.linalg.LinAlgError:
        raise GuessError("saomTest: the covariance of these effects is singular") from None
    return chi, len(idx), chi2_p(chi, len(idx))


def score_test(D, S, dev, free, tested):
    """Generalized score-type test (Schweinberger 2012) that the effects tested (indices, held
    at their values) need no other value, from phase 3 at the estimate: the deviations of their
    statistics from the targets, less the part the free parameters' deviations account for (by
    the derivative matrix D), against the covariance of that difference (S, the statistics'
    covariance). Returns (chi-squared, df, p, z); z, for one effect, is the one-sided normal
    variate: positive when the effect's statistic is above what the model gives (so the
    effect would be positive)."""
    F, T = np.flatnonzero(free), np.asarray(tested)
    B = D[np.ix_(T, F)] @ np.linalg.inv(D[np.ix_(F, F)])
    v = dev[T] - B @ dev[F]
    A, both = np.hstack([-B, np.eye(len(T))]), np.concatenate([F, T])
    V = A @ S[np.ix_(both, both)] @ A.T
    chi = float(v @ np.linalg.solve(V, v))
    z = float(-v[0] / math.sqrt(V[0, 0])) if len(T) == 1 else None
    return chi, len(T), chi2_p(chi, len(T)), z


def t2_p(t, df):
    """P(|T| > t) for Student's t with df (a positive integer) degrees of freedom, in closed form
    (Abramowitz & Stegun 26.7.3-4)."""
    th = math.atan(abs(t) / math.sqrt(df))
    c2, term, tot = math.cos(th) ** 2, 1.0, 1.0
    for k in range(1, (df - 1) // 2 if df % 2 else df // 2):    # up to cos^(df-3) (odd df) or cos^(df-2) (even)
        term *= c2 * (2 * k) / (2 * k + 1) if df % 2 else c2 * (2 * k - 1) / (2 * k)
        tot += term
    a = math.sin(th) * tot if df % 2 == 0 else (2 / math.pi) * (th + (math.sin(th) * math.cos(th) * tot if df > 1 else 0))
    return max(1 - a, 0.0)


def _argmax(f, lo, hi, it=80):
    """The maximum of a unimodal f on [lo, hi] (golden section)."""
    g = (math.sqrt(5) - 1) / 2
    for _ in range(it):
        a, b = hi - g * (hi - lo), lo + g * (hi - lo)
        lo, hi = (a, hi) if f(a) < f(b) else (lo, b)
    return (lo + hi) / 2


def _root(f, lo, hi, it=80):
    """f's sign change in [lo, hi] (bisection; f(lo) and f(hi) of opposite signs)."""
    flo = f(lo) > 0
    for _ in range(it):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if (f(m) > 0) == flo else (lo, m)
    return (lo + hi) / 2


def iwls(est, se, maxit=20, acc=1e-4):
    """siena08's IWLS estimates (Snijders & Baerveldt 2003, iterated): weights 1 / (sd^2 + se^2),
    sd^2 the weighted residual variance less the weighted mean error variance (at least 0), until
    the residuals change by less than acc (relative). Returns the mean, its standard error (the
    residual s.d. over sqrt(N), as RSiena's) and the residual s.d."""
    h = np.full(len(est), 1 / len(est))
    r = est - h @ est
    for _ in range(maxit):
        sd2 = h @ r ** 2 / (1 - h @ h)
        w = 1 / (max(sd2 - h @ se ** 2, 0) + se ** 2)
        h = w / w.sum()
        r2 = est - h @ est
        done = ((r2 - r) ** 2).sum() < acc ** 2 * max((r ** 2).sum(), 1e-20)
        r = r2
        if done:
            break
    sd = math.sqrt(h @ r ** 2 / (1 - h @ h))
    return float(h @ est), sd / math.sqrt(len(est)), sd


def meta(est, se):
    """Snijders & Baerveldt (2003)'s meta-analysis of one effect's estimates est in separate fits
    with standard errors se (arrays), as RSiena's siena08: the maximum likelihood mean and
    standard deviation of the true values (normal, each estimate's error variance se^2), the
    mean's standard error, t and p (Student's t, N - 1 df, as siena08 prints), their 95%
    profile-likelihood intervals, the IWLS estimates (iwls), T^2 (every value 0; chi-squared, N
    df), Q (all values equal; N - 1 df, about the mean weighted by 1 / se^2), and Fisher's
    combinations of the right and left one-sided p-values (2N df). Returns a dict."""
    def L(mu, sd):
        v = sd ** 2 + se ** 2
        return -0.5 * (np.log(v) + (est - mu) ** 2 / v).sum()

    def prof(sd):                                        # the profile log-likelihood of the spread
        w = 1 / (sd ** 2 + se ** 2)
        mu = (w * est).sum() / w.sum()
        return L(mu, sd), mu, w
    grid = np.linspace(0, 3 * est.std() + 1e-9, 401)
    k = int(np.argmax([prof(x)[0] for x in grid]))
    lo, hi = grid[max(k - 1, 0)], grid[min(k + 1, 400)]
    for _ in range(60):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        lo, hi = (a, hi) if prof(a)[0] < prof(b)[0] else (lo, b)
    sd = (lo + hi) / 2
    Lmax, mu, w = prof(sd)
    w0, z, N = 1 / se ** 2, est / se, len(est)
    mu0 = (w0 * est).sum() / w0.sum()
    sem = 1 / math.sqrt(w.sum())
    Phi = [0.5 * math.erfc(-x / math.sqrt(2)) for x in z]
    T2, Q = float((z ** 2).sum()), float((w0 * (est - mu0) ** 2).sum())
    right = -2 * sum(math.log(max(1 - f, 1e-300)) for f in Phi)
    left = -2 * sum(math.log(max(f, 1e-300)) for f in Phi)
    # 95% profile-likelihood intervals: where 2 (max log L - profile log L) reaches chi-squared(1)'s 0.95 point
    cut = Lmax - 0.5 * 1.959963984540054 ** 2
    wide = 10 * (est.max() - est.min() + se.max())
    big = 3 * est.std() + 10 * se.max()
    pmu = lambda m: L(m, _argmax(lambda x: L(m, x), 0, big)) - cut      # noqa: E731
    psd = lambda x: prof(x)[0] - cut                                    # noqa: E731
    imu, isem, isd = iwls(est, se)
    return Row({"estimate": float(mu), "se": sem, "t": float(mu / sem), "p": t2_p(mu / sem, N - 1),
            "lower": _root(pmu, mu - wide, mu), "upper": _root(pmu, mu, mu + wide), "groups": N, "sd": float(sd),
            "sd lo": 0.0 if psd(0) > 0 else _root(psd, 0, sd), "sd hi": _root(psd, sd, big),
            "IWLS mean": imu, "IWLS std.error": isem, "IWLS p": t2_p(imu / isem, N - 1), "IWLS sd": isd,
            "T2": T2, "p T2": chi2_p(T2, N), "Q": Q, "p Q": chi2_p(Q, N - 1) if N > 1 else None,
            "Fisher right": right, "p right": chi2_p(right, 2 * N), "Fisher left": left, "p left": chi2_p(left, 2 * N)})


def meta_scores(z):
    """siena08's combination of score-type tests of one held effect over fits: Fisher's
    combinations of the right and left one-sided p-values of the one-sided normal variates z
    (2N df)."""
    Phi = [0.5 * math.erfc(-x / math.sqrt(2)) for x in z]
    right = -2 * sum(math.log(max(1 - f, 1e-300)) for f in Phi)
    left = -2 * sum(math.log(max(f, 1e-300)) for f in Phi)
    return {"groups": len(z), "score right": right, "p score right": chi2_p(right, 2 * len(z)),
            "score left": left, "p score left": chi2_p(left, 2 * len(z))}


def _square(x, n):
    """Is x an n x n matrix of numbers?"""
    try:
        return np.asarray(x, float).shape == (n, n)
    except (TypeError, ValueError):
        return False


def time_test(Zp, Jp, zp, free, idx):
    """Lospinoso et al. (2011)'s score-type test of time heterogeneity, from phase 3's
    per-period statistics and score functions Zp, Jp (runs, periods, parameters) and targets zp
    (periods, parameters): each effect in idx gets a dummy for every period after the first
    (its statistic and score in that period alone), held at 0 and tested by score_test.
    Returns [(effect index, period or None for all, chi-squared, df, p, z)], then the joint
    test (None, None, ...)."""
    N, M, p = Zp.shape
    dums = [(k, m) for k in idx for m in range(1, M)]
    Za, Ja = np.zeros((N, M, p + len(dums))), np.zeros((N, M, p + len(dums)))
    Za[:, :, :p], Ja[:, :, :p] = Zp, Jp
    target = np.concatenate([zp.sum(0), [zp[m, k] for k, m in dums]])
    for d, (k, m) in enumerate(dums):
        Za[:, m, p + d], Ja[:, m, p + d] = Zp[:, m, k], Jp[:, m, k]
    D, Z = _deriv(Za, Ja), Za.sum(1)
    S, dev, fa = np.cov(Z.T, bias=True), Z.mean(0) - target, np.concatenate([free, np.zeros(len(dums), bool)])
    groups = [(k, m, [p + d]) for d, (k, m) in enumerate(dums)]
    if M > 2:
        groups += [(k, None, [p + d for d, (k2, _m) in enumerate(dums) if k2 == k]) for k in idx]
    out = [(k, m, *score_test(D, S, dev, fa, ts)) for k, m, ts in groups]
    return out + [(None, None, *score_test(D, S, dev, fa, list(range(p, p + len(dums)))))]


class Behaviour:
    """A behaviour's raw values in each wave, its mean (of the waves' means), observed range
    and mean similarity (RSiena's centering, which its target statistics agree with). Missing
    values (NaN) are imputed as RSiena's manual describes: the actor's last observed value,
    else its next one, else the wave's most common value; obs gives, per period, the actors
    observed at both ends (1, else 0; None: all), the only ones the statistics count."""
    cont = False             # continuous (Niezink & Snijders 2017): an SDE between the network's ministeps
    obs = None

    def __init__(self, name, waves, cont=False):
        self.name, self.cont = name, cont
        seen = [~np.isnan(w) for w in waves]
        if not all(s.any() for s in seen):
            raise GuessError(f"Behaviour({name}): a wave has no values")
        self.mean = float(np.mean([np.nanmean(w) for w in waves]))
        self.lo, self.hi = min(np.nanmin(w) for w in waves), max(np.nanmax(w) for w in waves)
        self.r = self.hi - self.lo
        if self.r == 0:
            raise GuessError(f"Behaviour({name}): every actor has the same value in every wave")
        # the mean over the observed pairs of the waves that start a period, as RSiena's avSim/totSim/simX targets show
        sims = np.concatenate([(1 - np.abs(w[:, None] - w[None, :]) / self.r)[~np.eye(len(w), dtype=bool)]
                               for w in waves[:-1]])
        self.sbar = float(np.nanmean(sims))
        # per period: 1 if it only rose, -1 if it only fell (RSiena's upOnly/downOnly: then it can't go the other way)
        dz = [waves[m + 1] - waves[m] for m in range(len(waves) - 1)]
        self.only = [int(np.nansum(d > 0) > 0) if not np.nansum(d < 0) else -int(not np.nansum(d > 0)) for d in dz]
        if all(s.all() for s in seen):
            self.waves = waves
            return
        self.waves = []
        for k, w in enumerate(waves):
            w = w.copy()
            for i in np.flatnonzero(np.isnan(w)):
                later = [v[i] for v in waves[k + 1:] if not np.isnan(v[i])]
                if any(sn[i] for sn in seen[:k]):
                    w[i] = self.waves[-1][i]             # the last observed value, carried forward
                elif later:
                    w[i] = later[0]
            vals, counts = np.unique(waves[k][seen[k]], return_counts=True)
            w[np.isnan(w)] = np.mean(waves[k][seen[k]]) if cont else vals[counts.argmax()]
            self.waves.append(w)
        self.seen = [x.astype(float) for x in seen]
        self.obs = [(seen[m] & seen[m + 1]).astype(float) for m in range(len(waves) - 1)]

    def sim(self, a, b):
        """Centered similarity 1 - |a - b| / range - its mean (a, b centered or raw alike)."""
        return 1 - np.abs(a - b) / self.r - self.sbar


class Net2:
    """A second network co-evolving with the first: its name and its waves (n x n 0/1); obs,
    fixed, post and Yend as Data's (missing ties and structural values)."""
    obs = fixed = post = None

    def __init__(self, name, Y):
        self.name, self.Y, self.Yend = name, Y, Y[1:]


class Data:
    """The waves (n x n 0/1 matrices, actors in a fixed order) and wave 1's values; waves(name)
    gives a node field's values in each wave (for a behaviour). Per period (None: nothing of the
    kind): obs, tie variables observed at both ends (n x n 0/1); fixed, ties structurally fixed
    (bool); post, (where, values) of ties fixed only at the end; act0, actors present at the
    start; events, (time in the period, actor, joins) of actors joining or leaving within it."""
    beh = obs = fixed = post = act0 = events = pool = net2 = netname = mode1 = member = _nets = pres = twomode = None
    undirected = False       # a two-mode network read from undirected edges
    behs = ()                # every behaviour (effects() sets them; beh is the first)
    changing = ()            # saom(changing=): covariates read from each period's first wave (RSiena's varCovar)
    m = 0                    # the period being simulated: a changing covariate's effects read its values

    @property
    def nets(self):
        """The networks after the first (Net2 each); net2 is the first of them."""
        return self._nets if self._nets is not None else [self.net2] if self.net2 is not None else []

    def __init__(self, names, Y, values, edges, labels, waves=None):
        self.names, self.Y, self.n = names, Y, len(names)
        self._values, self._edges, self.labels, self._waves = values, edges, labels, waves
        self.means = {}          # the covariates' means their effects are centered on (the fit prints them)

    def constrain(self, Y, spells=None, codes=None, option=1):
        """Sets the waves from Y (n x n each; NaN: missing) and the per-period constraints, from
        actors' presence ({actor: [(a, b), ...]}, closed intervals in waves from 0, as RSiena's
        sienaCompositionChange; others are always there) and structural codes per wave (n x n,
        RSiena's: 10 a structural zero, 11 a structural one; or None). option: RSiena's
        composition option: 1 absent actors' ties count in the moments, 2 a leaver's ties after
        leaving are missing there, 3 every absent actor's ties are missing, 4 absent actors stay
        in but their ties are structural zeros at the waves they're absent from."""
        n, W = self.n, len(Y)
        Y = [np.array(y, float) for y in Y]
        off = ~np.eye(n, dtype=bool)
        gone = None
        if spells and option == 4:
            pres = np.array([[any(a <= w <= b for a, b in spells.get(i, [(0, W - 1)])) for i in range(n)]
                             for w in range(W)])
            z = [np.where(p[:, None] & p[None, :], np.nan, 10.0) for p in pres]
            codes = [zw if c is None else np.where(np.isnan(zw), c, zw) for zw, c in zip(z, list(codes or [None] * W))]
            spells = None
        if spells:
            ivs = [spells.get(i, [(0, W - 1)]) for i in range(n)]
            pres = np.array([[any(a <= w <= b for a, b in iv) for iv in ivs] for w in range(W)])
            if option in (2, 3):     # missing in the moments: after leaving (2), whenever absent (3)
                out = [~p if option == 3 else ~p & np.array([any(a <= w for a, _b in iv) for iv in ivs])
                       for w, p in enumerate(pres)]
                gone = [(o[:, None] | o[None, :]) & off for o in out]
            for w in range(W):       # Huisman & Snijders: 0 before joining, a leaver's ties carried forward
                both = pres[w][:, None] & pres[w][None, :]
                Y[w] = np.where(both, Y[w], Y[w - 1] if w else 0.0)
            self.act0 = [np.array([any(a <= m < b for a, b in iv) for iv in ivs]) for m in range(W - 1)]
            self.pres = pres         # present at each wave (saomGOF leaves the absent out)
            self.events = [sorted((t - m, i, t == a) for i, iv in enumerate(ivs) for a, b in iv for t in (a, b)
                                  if m < t < m + 1) for m in range(W - 1)]
        st = [None] * W
        for w, c in enumerate(codes or []):
            if c is not None:
                c = np.asarray(c, float)
                st[w] = ((c == 10) | (c == 11)) & off
                Y[w] = np.where(st[w], c - 10, Y[w])
        miss = [np.isnan(y) & off for y in Y]
        for w in range(W):           # RSiena's imputation: the last observed value, else 0
            Y[w] = np.where(off, np.where(miss[w], Y[w - 1] if w else 0.0, Y[w]), 0.0)
        if gone is not None:
            miss = [m | o for m, o in zip(miss, gone)]
        self.Y = Y
        self.Yend = [np.where(st[m], Y[m], Y[m + 1]) if st[m] is not None else Y[m + 1] for m in range(W - 1)]
        if any(x.any() for x in miss):
            self.miss = miss         # per wave (method="ml": ties missing at a period's end are free there)
            self.obs = [(~(miss[m] | miss[m + 1])).astype(float) for m in range(W - 1)]
        if any(x is not None for x in st):
            self.fixed = st[:-1]
            self.post = [None if st[m + 1] is None else
                         (st[m + 1] & ~(st[m] if st[m] is not None else False), Y[m + 1]) for m in range(W - 1)]

    def behaviour(self, x, continuous=False):
        name = str(x)
        if self._waves is None:
            raise GuessError("Behaviour(...) needs waves=[...] as saved states (each holds that wave's values)")
        out = []
        for label, vals in zip(self.labels, self._waves(name)):
            try:
                w = np.array([np.nan if a is None else float(a) for a in vals])
            except (TypeError, ValueError):
                raise GuessError(f"Behaviour({name}) needs a numeric field") from None
            if self.mode1 is not None:       # the actors' behaviour: the second mode's counts as missing, never used
                w[~self.mode1] = np.nan
            if not continuous and (w[~np.isnan(w)] != np.round(w[~np.isnan(w)])).any():
                raise GuessError(f"Behaviour({name}) needs integer values (an ordinal scale such as 1 to 5)")
            out.append(w)
        return Behaviour(name, out, continuous)

    def periods(self, x):
        """The periods whose values of covariate x differ: each one if it's changing, else one."""
        return range(len(self.Y) - 1) if str(x) in self.changing else range(1)

    def _vals(self, name, m):
        return self._waves(name)[m] if name in self.changing else self._values(name)

    def covariate(self, x, numeric=True, m=0):
        """Covariate x's values (period m's if it's changing; a missing one imputed) and its label."""
        name = str(x)
        vals = self._vals(name, m)
        if not numeric:
            return vals, name
        try:
            v = np.array([np.nan if a is None else float(a) for a in vals])
        except (TypeError, ValueError):
            raise GuessError(f"{name} should be a numeric field (sameX takes any field)") from None
        if np.isnan(v).all():
            raise GuessError(f"{name} has no values")
        miss = np.isnan(v)
        if miss.any() and name in self.impute:       # saom(impute=): the values to simulate with (RSiena's imputationValues)
            w = np.array([np.nan if a is None else float(a) for a in self._values(self.impute[name])])
            if np.isnan(w[miss]).any():
                raise GuessError(f"saom: impute= field {self.impute[name]} needs a value wherever {name} is missing")
            v[miss] = w[miss]
        else:
            v[miss] = np.nanmean(v)                  # a missing value counts as the mean (centered: 0)
        return v, name

    impute = {}

    def observed(self, x, m=0):
        """Where the numeric covariate x isn't missing (bool per actor; in period m if it's
        changing), or None if it never is: imputed values drive the simulations but stay out of
        the moment equations (RSiena)."""
        ok = np.array([a is not None for a in self._vals(str(x), m)])
        return None if ok.all() else ok

    def centered(self, x, alt=False, m=0):
        """A numeric covariate centered by its mean, its label and range; in a multi-group model
        (pool: every group's Data) the mean and range of all groups' actors, as sienaGroupCreate;
        in a two-mode network over the actors (mode1), or the second mode's nodes for alt. Means
        and ranges are of the observed values; a changing covariate's (period m's values) over
        all its periods, as RSiena's varCovar. Records the mean in means."""
        v, label = self.covariate(x, m=m)

        def seen(d, k):
            u, ok = d.covariate(x, m=k)[0], d.observed(x, k)
            return (u if d.mode1 is None else u[~d.mode1 if alt else d.mode1]) if ok is None else u[ok]
        a = np.concatenate([seen(d, k) for d in self.pool or [self] for k in d.periods(x)])
        self.means[f"{label} (second mode)" if alt and self.mode1 is not None else label] = a.mean()
        return v - a.mean(), label, a.max() - a.min()

    def dyadic(self, x):
        if isinstance(x, (Ref, str)):
            return self._edges(str(x))
        W = np.asarray(x, float)
        if W.shape != (self.n, self.n):
            raise GuessError(f"X(...) takes an edge field or an {self.n} x {self.n} matrix")
        return W


GOF_STATS = ("indegree", "outdegree", "distance", "triads", "behaviour")


def auxiliary(X, zr, kinds, levels=None, mode1=None):
    """saomGOF's auxiliary statistics of networks X (B, n, n) and raw behaviours zr (B, n), as
    RSiena's sienaGOF functions count them: {kind: (B, k)}: the cumulative degree distributions
    (actors with degree <= 0, ..., 8), ordered pairs at distance <= 1, ..., 5 and unreachable,
    the triad census (16 types), and actors with the behaviour at or below each level. A
    two-mode network (mode1, the actors): outdegrees and behaviour of the actors, indegrees of
    the second mode."""
    from .ergm import distances
    from .structure import census_of_arcs
    out = {}
    for kind in kinds:
        if kind in ("indegree", "outdegree"):
            d = X.sum(1 if kind == "indegree" else 2)
            if mode1 is not None:
                d = d[:, ~mode1 if kind == "indegree" else mode1]
            out[kind] = (d[:, :, None] <= np.arange(9)).sum(1)
        elif kind == "distance":
            c = [list(distances(A)) + [0] * 6 for A in X]       # [unreachable, at 1, at 2, ...]
            out[kind] = np.array([list(np.cumsum(d[1:6])) + [d[0]] for d in c])
        elif kind == "triads":
            out[kind] = np.array([list(census_of_arcs(X.shape[1], np.argwhere(A > 0)).values()) for A in X])
        else:
            out[kind] = ((zr if mode1 is None else zr[:, mode1])[:, :, None] <= levels).sum(1)
    return out


def jaccard(A, B):
    both = (A * B).sum()
    return both / max(both + (A * (1 - B)).sum() + ((1 - A) * B).sum(), 1)


class SaomFit:
    """A SAOM fit: .coef, .se, .tratio (convergence t-ratios), .maxratio (overall maximum
    convergence ratio), .converged, .table; print it for RSiena's summary."""
    method = "mom"

    def __init__(self, title, keys, labels, kinds, theta, cov, fixed, tratio, maxratio, notes, M):
        self.title, self.keys, self.labels, self.kinds, self.notes, self.M = title, keys, labels, kinds, notes, M
        self.theta, self.cov, self.fixed = theta, cov, fixed
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
        self.coef = dict(zip(keys, map(float, theta)))
        self.se = {k: None if f else float(e) for k, e, f in zip(keys, se, fixed)}
        self.tratio = dict(zip(keys, map(float, tratio)))
        self.maxratio, self.converged = maxratio, maxratio <= 0.25

    @property
    def table(self):
        return self.rows()

    def rows(self):
        """A row per parameter: effect, estimate, se, then z and p (Wald, not for the period rates),
        tratio (convergence) and onestep; Bayesian fits: lower and upper (95% credible interval)
        and sd (between-group s.d. of a random effect)."""
        bayes = self.method == "bayes"
        q = np.quantile(self.draws, [0.025, 0.975], axis=0) if bayes else None
        sds, one = getattr(self, "randomSD", None) or {}, getattr(self, "onestep", None)
        out = []
        for c, (k, t, f) in enumerate(zip(self.keys, self.theta, self.fixed)):
            se = self.se[k]
            r = Row(effect=k, estimate=round(float(t), 4), se=None if se is None else round(se, 4))
            if bayes:
                r.update(lower=None if f else round(float(q[0, c]), 4), upper=None if f else round(float(q[1, c]), 4))
                if sds:
                    r["sd"] = round(float(sds[k].mean()), 4) if k in sds else None
            else:
                z = float(t) / se if c >= self.M and se else None
                r.update(z=None if z is None else round(z, 4), p=None if z is None else round(math.erfc(abs(z) / math.sqrt(2)), 4),
                         tratio=round(self.tratio[k], 4))
            if one:
                r["onestep"] = round(one[k], 4)
            out.append(r)
        return out

    def __repr__(self):
        if self.method == "bayes":
            return self._posterior()
        w = max(len(f"{k} {l}") for k, l in zip(self.kinds, self.labels)) + 2
        lines = [self.title, "", "Estimates, standard errors and convergence t-ratios", "",
                 f"{'':{w + 5}}{'Estimate':>10}   {'Standard':>9}   {'Convergence':>11}",
                 f"{'':{w + 5}}{'':>10}   {'Error':>9}   {'t-ratio':>11}", "", "Rate parameters:"]
        for k, (lab, kind, th, f, se, t) in enumerate(zip(self.labels, self.kinds, self.theta, self.fixed,
                                                         self.se.values(), self.tratio.values())):
            if k == self.M:
                lines += ["", "Other parameters:"]
            num = f"0.{k + 1}" if k < self.M else f"{k + 1 - self.M}."
            name = lab if k < self.M else f"{kind} {lab}"
            err = "fixed" if se is None else f"{se:.4f}"
            lines.append(f"{num:>5} {name:{w - 1}}{th:>10.4f}  ({err:>9})" + ("" if k < self.M else f"   {t:>9.4f}"))
        lines += ["", f"Overall maximum convergence ratio: {self.maxratio:.4f}"]
        if not self.converged:
            lines.append("Not converged (the overall maximum convergence ratio is above 0.25): "
                         "run again with saom(..., start=fit)")
        elif high := [f"{kind} {lab}".strip() if k >= self.M else f"rate {lab}"
                      for k, (lab, kind, f, t) in enumerate(zip(self.labels, self.kinds, self.fixed, self.tratio.values()))
                      if not f and abs(t) > 0.1]:   # held test()/fix() effects don't count, as in RSiena
            lines.append(f"A convergence t-ratio is above 0.1 in absolute value ({', '.join(high)}): "
                         "run again with saom(..., start=fit)")
        return "\n".join(lines + ([""] + self.notes if self.notes else []) + ["", HINT])

    def _posterior(self):
        w = max(len(f"{k} {l}") for k, l in zip(self.kinds, self.labels)) + 2
        lines = [self.title, "", "Posterior means and standard deviations", "",
                 f"{'':{w + 5}}{'Mean':>10}   {'s.d.':>9}", "", "Rate parameters:"]
        for k, (lab, kind, th, se) in enumerate(zip(self.labels, self.kinds, self.theta, self.se.values())):
            if k == self.M:
                lines += ["", "Other parameters:"]
            num = f"0.{k + 1}" if k < self.M else f"{k + 1 - self.M}."
            name = lab if k < self.M else f"{kind} {lab}"
            lines.append(f"{num:>5} {name:{w - 1}}{th:>10.4f}  ({'fixed' if se is None else f'{se:.4f}':>9})")
        return "\n".join(lines + ([""] + self.notes if self.notes else []) + ["", HINT])


def install(session):
    from .ergm import engine_used, use_engine
    def read_waves(waves, missing=None, structural=None, only=None, nets=None, bipartite=None, composition=1):
        """The waves' Data; only: the names of the actors to keep (a group's); nets: (the first
        network's name or None, [the others' names]) to read several networks (missing= and
        structural= then may be dicts keyed by network name); bipartite: the node field
        whose first value marks the actors of a two-mode network (the others are its second mode)."""
        g = session.graph
        spells = {}
        if waves is None:
            # makeFromWaves: wave k is the spell [start + k, start + k + 1) of each edge's range
            spans = [iv for e in g._edges_list() for iv in g.ranges.get(e, [])]
            if not spans:
                raise GuessError("saom needs waves=[...] (saved states in time order), or a graph from makeFromWaves")
            nodes = [v for v in g._nodes_list() if only is None or v._name in only]
            t0, t1 = math.floor(min(a for a, _b in spans)), math.ceil(max(b for _a, b in spans))
            names = [v._name for v in nodes]
            for k, v in enumerate(nodes):
                if v in g.ranges:            # a node spell [a, b) is there from a to b - 1 (the start of its last wave)
                    spells[k] = [(a - t0, b - t0 - 1) for a, b in g.ranges[v] if b - 1 >= a]
            lists = [[e for e in g._edges_list() if any(a <= t < b for a, b in g.ranges.get(e, []))]
                     for t in range(t0, t1)]
            vals = {v._name: v._vals for v in nodes}
            labels = [f"wave {k + 1}" for k in range(len(lists))]
            first = [(e, e._vals) for e in lists[0]]
            evals = [{e: e._vals for e in es} for es in lists]
        else:
            if isinstance(waves, str) or len(waves) < 2:
                raise GuessError('saom needs at least two waves, e.g. waves=["w1", "w2", "w3"] (saved states)')
            snaps = [g.state_lookup(w) for w in waves]
            shown = [{v._name: v for v in sn.shown_nodes()} for sn in snaps]
            byname = {nm: v for sh in shown[::-1] for nm, v in sh.items()}
            names = sorted((nm for nm in byname if only is None or nm in only), key=lambda nm: byname[nm]._id)
            for k, nm in enumerate(names):   # an actor missing from some waves: present over each run of waves
                there = [nm in sh for sh in shown]
                if not all(there):
                    runs = [w for w in range(len(waves)) if there[w] and (w == 0 or not there[w - 1])]
                    spells[k] = [(a, next((w - 1 for w in range(a, len(waves)) if not there[w]), len(waves) - 1))
                                 for a in runs]
            lists = [sn.shown_edges() for sn in snaps]
            vals = {nm: next(sn.nodes[sh[nm]] for sn, sh in zip(snaps, shown) if nm in sh) for nm in names}
            labels = [str(w) for w in waves]
            first = [(e, snaps[0].edges[e]) for e in lists[0]]
            evals = [{e: sn.edges[e] for e in es} for sn, es in zip(snaps, lists)]
        if len(names) < 3:
            raise GuessError("saom needs at least 3 actors")
        n = len(names)
        idx = {nm: k for k, nm in enumerate(names)}
        mode1 = None
        if bipartite is not None:
            from .twomode import side_field
            f, sides = side_field(g, bipartite, "saom(..., bipartite=field)")
            mode1 = np.array([vals[nm].get(f.name, f.default) == sides[0] for nm in names])
            if mode1.all() or not mode1.any():
                raise GuessError(f"saom: a two-mode network needs nodes on both sides of {f.name}")
        def member(name):            # a 0/1 edge field, or a value of the edge field relation
            if name in g.edge_schema:
                d = g.edge_schema[name].default
                return lambda vals: bool(vals.get(name, d))
            if "relation" not in g.edge_schema:
                raise GuessError(f"saom: no edge field {name!r} (a network is a 0/1 edge field or a value of relation)")
            d = g.edge_schema["relation"].default
            return lambda vals: str(vals.get("relation", d)) == name
        sels = [member(x) for x in nets[1]] if nets else []
        sel2 = sels[0] if sels else None
        sel = (member(nets[0]) if nets and nets[0] else (lambda vals: not any(f(vals) for f in sels)) if nets
               else (lambda vals: True))
        if nets:                 # missing= and structural= per network: {name: ...}; the first network's name may be omitted
            known = [nets[0]] + list(nets[1])
            for x, what in [(missing, "missing"), (structural, "structural")]:
                bad = [k for k in (x if isinstance(x, dict) else {}) if k not in known and not (k is None and not nets[0])]
                if bad:
                    raise GuessError(f"saom: {what}= names {bad[0]!r}, not one of the networks "
                                     f"({', '.join(str(k) for k in known if k)})")
        def of(x, k):            # network k's missing= or structural= (a dict: by network name)
            if not isinstance(x, dict):
                return x
            if not nets:
                raise GuessError("saom: missing= and structural= take a dict (by network name) only with several networks")
            nm = ([nets[0]] + list(nets[1]))[k]
            return x.get(nm, x.get(None) if k == 0 else None)

        twomode = []             # per network, with bipartite=: two-mode (actor -> second mode) or one-mode among the actors

        def matrices(keep):
            out, ties = [], [(w, e, idx.get(e._n1._name), idx.get(e._n2._name)) for w, (es, ev) in enumerate(zip(lists, evals))
                             for e in es if keep(ev[e])]
            ties = [t for t in ties if t[2] is not None and t[3] is not None]
            two = mode1 is not None and (any(mode1[a] != mode1[b] for _w, _e, a, b in ties) or not ties)
            if mode1 is not None:
                twomode.append(two)
            A = [np.zeros((n, n)) for _ in lists]
            for w, e, a, b in ties:
                if two:
                    if mode1[a] == mode1[b]:
                        raise GuessError(f"saom: a tie joins two nodes with the same {bipartite}: not a two-mode network"
                                         + (" (a network is two-mode, joining the modes, or one-mode among the "
                                            "actors)" if nets else ""))
                    a, b = (a, b) if mode1[a] else (b, a)        # from the actor to the second mode's node
                elif not e._directed:
                    raise GuessError("saom models directed ties (these waves have undirected edges)")
                elif mode1 is not None and not (mode1[a] and mode1[b]):
                    raise GuessError(f"saom: a one-mode network's ties join actors (the first value of {bipartite})")
                if a != b:
                    A[w][a, b] = 1
            return A
        Y = matrices(sel)

        def per_wave(x, what, k=0):
            x = of(x, k)
            if x is None:
                return [None] * len(Y)
            if isinstance(x, (str, Ref)) and str(x) in session.ns:
                x = session.ns[str(x)]
            xs = [x] * len(Y) if what == "structural" and _square(x, n) else list(x)
            if len(xs) != len(Y):
                raise GuessError(f"saom: {what}= takes one entry per wave ({len(Y)})")
            return xs
        def unobserved(Y, k=0):
            for w, m in enumerate(per_wave(missing, "missing", k)):
                if m is None or len(m) == 0:
                    continue
                if _square(m, n):
                    M_ = np.asarray(m, float)
                    Y[w][(M_ != 0) | np.isnan(M_)] = np.nan
                    continue
                for a in m:                      # actors whose ties out are missing (they didn't answer)
                    nm = getattr(a, "_name", a)
                    if nm not in idx:
                        raise GuessError(f"saom: missing= names {nm!r}, which isn't an actor in these waves")
                    Y[w][idx[nm]] = np.nan
            return Y
        unobserved(Y)
        codes = per_wave(structural, "structural")
        if mode1 is not None:
            if structural is not None:
                # shortcut: the two modes' structure only; more structural values when someone needs them
                raise GuessError("saom: structural= doesn't work with bipartite= yet")
            codes = [np.where(mode1[:, None] & ~mode1[None, :], 0.0, 10.0)] * len(Y)    # only actor -> second mode
            if not twomode[0]:
                codes = [np.where(mode1[:, None] & mode1[None, :], 0.0, 10.0)] * len(Y)    # among the actors
        for c in codes:
            if c is not None and np.shape(c) != (n, n):
                raise GuessError(f"saom: structural= takes {n} x {n} matrices (10 a structural zero, 11 a structural one)")

        def values(name):
            f = g.node_schema.get(name)
            if f is None:
                raise GuessError(f"no node field {name!r}")
            return [vals[nm].get(name, f.default) for nm in names]

        def edges(name):
            if name not in g.edge_schema and name in session.ns:      # a matrix variable named in a string formula
                return data.dyadic(session.ns[name])
            if name not in g.edge_schema:
                raise GuessError(f"no edge field {name!r} (X takes an edge field or a matrix)")
            W = np.zeros((n, n))
            for e, ev in first:
                v = ev.get(name)
                if v is not None:
                    W[idx[e._n1._name], idx[e._n2._name]] = float(v)
            return W

        def wave_values(name):               # None where an actor is absent: a missing value
            f = g.node_schema.get(name)
            if f is None:
                raise GuessError(f"no node field {name!r}")
            by = [{v._name: vs for v, vs in sn.nodes.items()} for sn in snaps]
            return [[b[nm].get(name, f.default) if nm in b and nm in sh else None for nm in names]
                    for b, sh in zip(by, shown)]
        data = Data(names, Y, values, edges, labels, None if waves is None else wave_values)
        data.mode1, data.member = mode1, (sel, sel2)
        data.twomode = twomode or None
        data.undirected = mode1 is not None and not any(      # the two-mode ties were drawn undirected
            e._directed for es in lists for e in es
            if e._n1._name in idx and e._n2._name in idx and mode1[idx[e._n1._name]] != mode1[idx[e._n2._name]])
        data.constrain(Y, spells, codes, composition)
        if nets:
            data.netname, data._nets = nets[0], []
            for k, (nm, sk) in enumerate(zip(nets[1], sels), 1):
                d2 = Data(names, None, None, None, labels)
                ck = per_wave(structural, "structural", k)
                Yk = unobserved(matrices(sk), k)
                if mode1 is not None:        # (structural= is refused with bipartite=)
                    pair = mode1[:, None] & (~mode1[None, :] if twomode[k] else mode1[None, :])
                    ck = [np.where(pair, 0.0, 10.0)] * len(Y)
                for c in ck:
                    if c is not None and np.shape(c) != (n, n):
                        raise GuessError(f"saom: structural= takes {n} x {n} matrices (10 a structural zero, 11 a "
                                         "structural one)")
                d2.constrain(Yk, spells, ck, composition)
                x = Net2(nm, d2.Y)
                x.obs, x.fixed, x.post, x.Yend = d2.obs, d2.fixed, d2.post, d2.Yend
                data._nets.append(x)
            data.net2 = data._nets[0]
        return data

    @takes_formula(formula="saom")
    def saom(formula, waves=None, seed=0, start=None, phase3=1000, engine="auto", missing=None, structural=None,
             group=None, net=None, bipartite=None, method="mom", mult=5, prior=10, random=None, composition=1,
             impute=None, changing=None, maxDegree=None):
        """Fits a stochastic actor-oriented model to panel network data, as
        RSiena's siena07: between waves, actors get chances to change one
        tie at a time and pick the change (or none) that raises their
        objective function, whose effects (reciprocity, transitivity,
        popularity, homophily, ...) are estimated by the method of moments
        (Robbins-Monro, three phases). Names inside the formula are RSiena's
        effects (outdegree, recip, transTrip, cycle3, inPop, egoX(v), simX(v),
        ...); outside, write saom.recip. creation(...) and maintenance(...)
        make an effect count only when a tie is made or kept, fix(effect,
        value) holds one, rate(egoX(v)) lets actors' rates depend on v, and
        a:b or a*b add interactions. Behaviour(z, linear + quad + avSim)
        adds a behaviour z (an integer node field, read from each wave) that
        co-evolves with the network: actors move it one step at a time, with
        its own rate and effects (linear, quad, avSim, totSim, avAlt, indeg,
        outdeg, effFrom(v), avXAlt(v), totXAlt(v)); egoX(z), altX(z) and
        simX(z) on the network then follow z as it changes, so selection and
        influence are estimated together (Steglich, Snijders & Pearson 2010).
        Inside Behaviour, creation(...) and maintenance(...) count only steps
        up (down), rate(egoX(v)), rate(outRate) and rate(inRate) set its rate,
        and a:b interacts two of its effects. Several Behaviour(...) terms
        co-evolve, each reading the others through effFrom, avXAlt and
        totXAlt of their names. Prints the rate per
        period, each effect's estimate, standard error and convergence
        t-ratio, the overall maximum convergence ratio (above 0.25: not
        converged; run again with start=) and the covariate means the effects
        are centered on (fit.means). A one-line summary prints too, all that
        shows when the fit is assigned (s = saom(...)). The rate is a parameter
        (unconditional estimation, RSiena's cond=FALSE). rate(outRate) and
        rate(inRate) let actors' rates follow their degrees. Real panels:
        an actor missing from some waves (saved states without it, or
        makeFromWaves node spells) joins or leaves (Huisman & Snijders
        2003): no ties before joining, its ties kept as they were after
        leaving, and while absent it neither acts nor gets ties; missing=
        marks ties nobody reported and structural= ties that can't change.
        Missing ties and behaviour values (None) are imputed and left out
        of the moment equations, as RSiena does. Several groups (say,
        classrooms) are fitted together with waves=[[...], [...]] or
        group=field, as RSiena's sienaGroupCreate: each group gets its own
        rate per period, every other effect is shared (saomMeta combines
        separate fits instead). Network(w, effects) adds a network w
        co-evolving with the first (an edge field of 0/1, or a value of the
        edge field relation), with its own rate and effects, and
        cross-network effects crprod, crprodRecip, crprodMutual,
        outActIntn, inPopIntn, fromW, to and closure on either network,
        and rate effects of its own (rate(...) inside Network(...)); with
        three or more networks a cross effect names the one it reads,
        crprod(advice), and net= names the first. bipartite=field fits a
        two-mode network (people and activities): effects outdegree,
        outAct(Sqrt), inPop(Sqrt), cycle4, egoX of the people and altX of
        the activities; a Behaviour of the people takes linear, quad,
        outdeg, effFrom, and avXAlt/totXAlt of an activities' field, and
        egoX of it on the network. With Network(...) terms too, a network
        whose ties join people to activities is two-mode and one whose
        ties join people one-mode among them (fromW and outActIntn of the
        two-mode one on it; to and outActIntn of it on the two-mode one).
        method="ml" estimates by maximum likelihood instead (RSiena's
        maxlike=TRUE; Snijders, Koskinen & Schweinberger 2010): it samples
        chains of ministeps that lead from each wave to the next
        (Metropolis-Hastings) and solves "expected score = 0"; standard
        errors come from the observed information. Slower than the method
        of moments; takes one network with a behaviour, missing and
        structural values, absent actors, rate(egoX(v)) and groups, not yet
        several networks or behaviours, two-mode networks, a continuous
        behaviour, actors joining or leaving partway through a period,
        rate(outRate) / rate(inRate) or test(). method="bayes" samples the posterior instead (Koskinen &
        Snijders 2007; RSiena's sienaBayes): the same chains of ministeps
        and the parameters in one Markov chain, normal priors on the
        effects and flat ones on the rates; prints posterior means, s.d.
        and 95% intervals (fit.draws holds the draws). Same models as
        "ml". With groups, random=["recip", ...] lets those effects vary
        by group (Koskinen, Caimo & Lomi 2015): each group's value is
        normal around a mean (the estimate printed) with a between-group
        covariance, under RSiena's manual's conjugate prior; the rates
        always vary. The printout adds the between-group s.d.;
        fit.random holds the draws of each group's values.
        Behaviour(z, avAlt + indeg, continuous=true) makes z continuous
        (Niezink & Snijders 2017): between the network's ministeps it
        drifts as the SDE dz = tau (feedback z + intercept + effects) dt
        + sqrt(tau) dW, with a time scale tau per period ("scale z 1",
        ...); feedback and intercept are always in, and the effects are
        avAlt, indeg, outdeg and effFrom(v).

        Arguments:
            formula  the effects joined by +, e.g. outdegree + recip +
                     transTrip + simX(smoke); include outdegree; and
                     Behaviour(z, linear + quad + ...) for a behaviour
                     (continuous=true inside it for a continuous one)
            waves    saved states in time order (directed ties; an actor
                     not in a state is absent then); default: the graph from
                     makeFromWaves, whose node spells [a, b) make an actor
                     present from a to b - 1 in waves from 0 (so [0.5, 3)
                     joins halfway between the first two waves)
            seed     random seed
            start    an earlier fit of the same model: start from its
                     estimates and derivatives (RSiena's prevAns)
            phase3   simulations in phase 3 (standard errors, t-ratios)
            engine   the simulator: "auto" (default) the compiled one when
                     there is one here, else Python's; "python" always
                     Python's; "kernel" the compiled one or an error
            missing  per wave, the actors whose ties out are missing (they
                     didn't answer), or an n x n matrix (true: missing);
                     None for a complete wave. Missing ties are imputed
                     (wave 1: none, then the last observed value). With
                     several networks it holds for all, or give a dict by
                     network name ({"advice": [...]}); with groups, a list
                     with one such entry per group (or None)
            structural  an n x n matrix in the waves' actor order, or one
                     per wave, with RSiena's codes: 10 a tie that can't
                     exist, 11 one that can't end (others free). With
                     several networks it holds for all, or a dict by network
                     name; with groups, one entry per group
            group    a node field: each of its values is a group of actors
                     (ties between groups are left out), fitted together
            net      with Network(w, ...): the first network's name (a 0/1
                     edge field or a value of relation); default: the edges
                     in no other network (needed with three or more)
            bipartite  a node field whose first value marks the actors of a
                     two-mode network (the rest are its second mode); ties
                     go from actors to the second mode, edges may be
                     undirected; other networks among the actors are one-mode
            method   "mom" (default) the method of moments; "ml" maximum
                     likelihood; "bayes" the posterior (phase3= draws kept)
            mult     with method="ml": Metropolis-Hastings proposals per draw
                     of each period's chain, as a multiple of the ties that
                     changed (RSiena's mult); raise it when the fit's note
                     says the scores' autocorrelation is above 0.4
            prior    with method="bayes": the s.d. of the effects' normal
                     prior (mean 0), or a dict {effect: s.d. or [mean, s.d.]}
                     (others 10); for a random effect, the mean of its mean
            random   with method="bayes" and groups: the effects (keys, as
                     printed) whose value varies by group
            composition  how joiners' and leavers' ties count, as RSiena's
                     sienaCompositionChange option: 1 (default) 0 before
                     joining and a leaver's last ties carried forward, both
                     counted in the moments; 2 as 1, but a leaver's ties
                     after leaving are missing; 3 every absent actor's ties
                     are missing; 4 absent actors stay in the network, their
                     ties structural zeros at the waves they're absent from
            impute   {field: other field}: a covariate's missing values (None)
                     are simulated with the other field's values instead of
                     the mean (RSiena's imputationValues); either way they
                     stay out of the moment equations
            changing  node fields whose values change: each period reads
                     the values of the wave it starts from (RSiena's
                     varCovar; centered over those waves); others take each
                     actor's first wave (coCovar)
            maxDegree  the most ties out an actor may have in the (first)
                     network, as RSiena's MaxDegree: at that many, an actor
                     can only drop ties (the waves must keep to it)

        Example: s = saom(outdegree + recip + transTrip + cycle3, waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + rate(outRate), waves=["w1", "w2", "w3"], missing=[None, ["Ann"], None])
                 saom(outdegree + recip + transTrip, waves=[["a1", "a2"], ["b1", "b2", "b3"]])
                 saom(outdegree + recip + crprod + Network(advice, outdegree + recip + crprod + to), waves=["w1", "w2", "w3"])
                 saom(outdegree + cycle4 + egoX(z) + Behaviour(z, linear + outdeg), waves=["w1", "w2", "w3"], bipartite=kind)
                 saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="ml")
                 saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"], method="bayes", phase3=2000)
                 saom(outdegree + recip, waves=[["a1", "a2"], ["b1", "b2"], ["c1", "c2"]], method="bayes", random=["recip"])
                 saom(outdegree + recip + egoX(mood) + Behaviour(mood, avAlt, continuous=true), waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + egoX(smoke) + altX(smoke) + simX(smoke), waves=["w1", "w2", "w3"], changing=["smoke"])"""
        t_start = time.time()
        if method not in ("mom", "ml", "bayes"):
            raise GuessError('saom: method= is "mom" (the method of moments), "ml" (maximum likelihood) or "bayes"')
        if int(phase3) < 10:
            raise GuessError("saom: phase3= needs at least 10 simulations (RSiena uses 1000)")
        model = as_formula(formula)
        nested = isinstance(waves, (list, tuple)) and len(waves) > 0 and all(isinstance(w, (list, tuple)) for w in waves)
        if nested and group is not None:
            raise GuessError("saom: give groups as lists of waves or as group=field, not both")
        two = list(dict.fromkeys(str(t.args[0]) for t in model if t.name == "Network" and t.args))
        nets = (None if net is None else str(net), two) if two else None
        if net is not None and not nets:
            raise GuessError("saom: net= names the first network when there's a second, Network(name, effects)")
        if composition not in (1, 2, 3, 4):
            raise GuessError("saom: composition= is RSiena's option 1, 2, 3 or 4")
        if impute is not None and not (isinstance(impute, dict) and all(isinstance(v, (str, Ref)) for v in impute.values())):
            raise GuessError('saom: impute= takes {field: another node field with the values to impute}, e.g. '
                             'impute={"smoke": "smokeGuess"}')
        changing = [changing] if isinstance(changing, (str, Ref)) else list(changing or [])
        if changing and waves is None:
            raise GuessError("saom: changing= reads each wave's values: give waves=[...] as saved states")

        def rd(w, **kw):
            d = read_waves(w, nets=nets, bipartite=bipartite, composition=composition, **kw)
            d.impute = {str(k): str(v) for k, v in (impute or {}).items()}
            d.changing = {str(x) for x in changing}
            return d
        missing, structural = (session.ns.get(str(x), x) if isinstance(x, (str, Ref)) else x for x in (missing, structural))

        def per_group(k, G):         # missing= and structural= with groups: one entry per group
            for x, nm in [(missing, "missing"), (structural, "structural")]:
                if x is not None and len(x) != G:
                    raise GuessError(f"saom: with {G} groups, {nm}= takes one entry per group (each as for one "
                                     "group, or None)")
            return {"missing": None if missing is None else missing[k],
                    "structural": None if structural is None else structural[k]}
        if nested:
            datas = [rd(w, **per_group(k, len(waves))) for k, w in enumerate(waves)]
            glabels = [f"g{k + 1}" for k in range(len(waves))]
        elif group is not None:
            whole = read_waves(waves)
            vals = [str(v) for v in whole.covariate(group, numeric=False)[0]]
            glabels = sorted(set(vals))
            datas = [rd(waves, only={nm for nm, v in zip(whole.names, vals) if v == gl}, **per_group(k, len(glabels)))
                     for k, gl in enumerate(glabels)]
        else:
            datas, glabels = [rd(waves, missing=missing, structural=structural)], [""]
        if len(datas) > 1:
            for d in datas:
                d.pool = datas
        if maxDegree is not None:
            for d in datas:
                d.maxdeg = int(maxDegree)
                if max(Y.sum(1).max() for Y in d.Y) > d.maxdeg:
                    raise GuessError(f"saom: an actor has more than maxDegree={d.maxdeg} ties out in some wave")
        parts = [(d, *effects(model, d)) for d in datas]
        if both := sorted(datas[0].changing & {b.name for b in datas[0].behs}):
            raise GuessError(f"saom: {both[0]} is a Behaviour, which changes already: leave it out of changing=")
        if len(parts) > 1 and datas[0].beh is not None and datas[0].beh.cont:
            # a continuous behaviour is centered by the mean over all groups (RSiena takes its raw values, as one scale)
            mean = float(np.mean(np.concatenate([w for d in datas for w in d.beh.waves])))
            for d in datas:
                d.beh.mean = mean
        notes = []
        for (data, rates, effs), gl in zip(parts, glabels):
            M, at = len(data.Y) - 1, f"{gl}: " if gl else ""
            for m in range(M):
                for Yk, nm in [(data.Y, "")] + [(x.Y, f" ({x.name})") for x in data.nets]:
                    if not np.abs(Yk[m + 1] - Yk[m]).sum():
                        raise GuessError(f"saom: {at}{data.labels[m]} and {data.labels[m + 1]} are the same network"
                                         f"{nm} (no change to model)")
                    jac = jaccard(Yk[m], Yk[m + 1])
                    if jac < 0.3:
                        notes.append(f"warning: {at}{data.labels[m]} -> {data.labels[m + 1]}{nm} has a low Jaccard index "
                                     f"({jac:.2f}; RSiena asks for 0.3 or more): estimates may be unstable")
                for bh in data.behs:
                    if (bh.waves[m + 1] == bh.waves[m]).all():
                        raise GuessError(f"saom: {at}{bh.name} doesn't change between {data.labels[m]} and "
                                         f"{data.labels[m + 1]}")
            for b, bh in enumerate(data.behs):      # RSiena drops linear then (it and the rate aren't both identified)
                if not bh.cont and all(bh.only) and len(set(bh.only)) == 1 and any(
                        e.bk == b and e.term.name == "linear" and e.fixed is None for e in effs):
                    raise GuessError(f"saom: {at}{bh.name} only {'rises' if bh.only[0] > 0 else 'falls'} in every period, "
                                     "so its linear shape isn't identified: leave it out (or fix it)")
            data.zp = np.array([_stats(data, rates, effs, m, [d.Yend[m][None] for d in [data] + data.nets],
                                       [bh.waves[m + 1][None] for bh in data.behs])[0]
                                for m in range(M)])            # the targets, per period
            data.z = data.zp.sum(0)
        data, rates, effs = parts[0]
        if len(parts) > 1:
            data = Groups(parts)
            p = data.R + len(rates) + len(effs)
            data.zp = np.zeros((data.M, p))
            for (d, _r, _e), c, sp in zip(parts, data.cols, data.spans):
                data.zp[sp, c] = d.zp
            data.z = data.zp.sum(0)
        if method != "mom" and (why := saomml.ml_unsupported(data, rates, effs, method)):
            raise GuessError(f"saom: {why}")
        R = _nrates(data)
        p = R + len(rates) + len(effs)
        fixed = np.array([False] * (R + len(rates)) + [e.fixed is not None for e in effs])
        rng = np.random.default_rng(seed)
        keys, labels = [], []
        for d, gl in zip(datas, glabels):
            M, at = len(d.Y) - 1, f"{gl} " if gl else ""
            for nm in [""] + [f"{x.name} " for x in d.nets + list(d.behs)]:
                what = "scale" if d.beh is not None and d.beh.cont and nm == f"{d.beh.name} " else "rate"
                keys += [f"{what} {nm}{at}{m + 1}" for m in range(M)]
                labels += [f"{at}{nm}{what} period {m + 1}" for m in range(M)]
        keys += [r[0] for r in rates] + [e.key for e in effs]
        labels += [r[1] for r in rates] + [e.label for e in effs]
        D = None
        if start is not None:
            if not isinstance(start, SaomFit) or start.keys != keys:
                raise GuessError("start= takes an earlier saom fit of the same model and waves")
            theta, D = start.theta.copy(), start.D if start.method == method and method != "bayes" else None
        else:
            theta = np.zeros(p)
            at = 0
            for d in datas:
                r = _nrates(d)
                n1 = d.n if d.mode1 is None else d.mode1.sum()
                theta[at:at + r] = [max(d.z[m] / n1, 0.5) for m in range(r)]
                at += r
            dens = np.mean([Y.sum() / (d.n * (d.n - 1) if d.mode1 is None else d.mode1.sum() * (~d.mode1).sum()
                                       if _tm(d) else d.mode1.sum() * (d.mode1.sum() - 1)) for d in datas for Y in d.Y])
            for k, e in enumerate(effs):
                if e.key == "outdegree":
                    theta[R + len(rates) + k] = 0.5 * math.log(dens / (1 - dens))
                if e.beh is not None and e.term.name == "feedback":     # from z's autocorrelation over a period
                    w = datas[0].beh.waves
                    r = np.mean([np.corrcoef(w[m], w[m + 1])[0, 1] for m in range(len(w) - 1)])
                    theta[R + len(rates) + k] = math.log(min(max(r, 0.05), 0.95))
        for k, e in enumerate(effs):
            if e.fixed is not None:
                theta[R + len(rates) + k] = e.fixed
        if random:
            ok = [k for k, f in zip(keys[R + len(rates):], fixed[R + len(rates):]) if not f]
            if method != "bayes" or len(datas) < 2:
                raise GuessError('saom: random= is for method="bayes" with several groups')
            if bad := [k for k in random if k not in ok]:
                raise GuessError(f"saom: random= takes the model's free effects ({', '.join(ok)}), not {', '.join(map(str, bad))}")
        ph3 = {}
        with use_engine(engine):
            if method == "ml":
                theta, cov, D, t, overall, sims, mlnotes = saomml.estimate_ml(data, effs, theta, ~fixed, rng, D,
                                                                               int(phase3), float(mult), rates)
                notes += mlnotes
                ph3 = {"Zp": None, "Jp": None}
            elif method == "bayes":
                theta, cov, draws, mlnotes, rnd = saomml.estimate_bayes(
                    data, effs, theta, ~fixed, rng, int(phase3), float(mult), prior if isinstance(prior, dict) else float(prior),
                    rates, [keys.index(k) for k in random or []])
                notes += mlnotes + [f"  {k}: 95% interval [{lo:.4f}, {hi:.4f}]" for k, lo, hi, f in
                                    zip(keys, *np.quantile(draws, [0.025, 0.975], axis=0), fixed) if not f]
                t, overall, sims, ph3 = np.zeros(p), 0.0, len(draws), {"Zp": None, "Jp": None}
            else:
                theta, cov, D, t, overall, sims = estimate(data, rates, effs, theta, ~fixed, rng, D, int(phase3), ph3)
            used = engine_used()
        tested = [R + len(rates) + k for k, e in enumerate(effs) if e.tested]
        tests, onestep = [], None
        if tested:      # Schweinberger (2012)'s one-step estimates: one Newton step from phase 3, as RSiena's
            try:
                onestep = theta - np.linalg.solve(D, ph3["dev"])
            except np.linalg.LinAlgError:
                pass
        for idx in [[k] for k in tested] + ([tested] if len(tested) > 1 else []):
            try:
                chi, df, pv, z = score_test(D, ph3["S"], ph3["dev"], ~fixed, idx)
            except np.linalg.LinAlgError:
                raise GuessError("saom: the score test's covariance is singular (a tested effect may be "
                                 "collinear with the model's)") from None
            tests.append(Row({"effect": keys[idx[0]] if len(idx) == 1 else "joint", "z": None if z is None else round(z, 4),
                              "p": round(pv, 4), "chi-squared": round(chi, 4), "df": df,
                              "onestep": None if onestep is None or len(idx) > 1 else round(float(onestep[idx[0]]), 4)}))
        if tests:
            notes.append("Score-type tests (Schweinberger 2012) of the effects held at their test value:")
            notes += [f"  {r['effect']}: chi-squared = {r['chi-squared']:.2f}, df = {r['df']}, p = {r['p']:.4f}"
                      + ("" if r["z"] is None else f"; one-sided z = {r['z']:.2f}") for r in tests]
            if onestep is not None:
                notes.append("One-step estimates (all effects, if the tested ones were freed): "
                             + ", ".join(f"{k} {v:.4f}" for k, v in zip(keys, onestep)))
        if method == "mom" and len(ph3["Zp"]) > int(phase3):
            notes.append(f"Phase 3 ran {len(ph3['Zp'])} simulations, not {int(phase3)}: the standard errors were noisy "
                         "(nearly collinear effects, such as an effect and its maintenance)")
        if datas[0].means:
            notes.append("Covariates centered on their means: " + ", ".join(
                f"{k} {v:.4f}{' (changing)' if k in datas[0].changing else ''}" for k, v in datas[0].means.items()))
        notes.append(f"{sims} simulations in {time.time() - t_start:.1f} s")
        kinds = [""] * R + ["rate"] * len(rates) + [{"maintenance": "maint", "creation": "creat"}.get(e.kind, e.kind)
                                                     for e in effs]
        how = {"kernel": ", compiled sampler", "python": ", Python sampler"}.get(used, "")
        if len(datas) > 1:
            who = (f"{len(datas)} groups ({', '.join(f'{gl}: {d.n} actors, {len(d.Y)} waves' for d, gl in zip(datas, glabels))}"
                   "); rates per group, other effects shared")
        else:
            size = (f"{data.n} actors" if data.mode1 is None else
                    f"{int(data.mode1.sum())} actors x {int((~data.mode1).sum())} second-mode nodes")
            who = f"{size}, {len(data.Y)} waves ({', '.join(data.labels)})"
        title = (f"SAOM ({ {'ml': 'maximum likelihood', 'bayes': 'Bayesian'}.get(method, 'method of moments, unconditional')}{how}): "
                 f"{model}\n{who}; seed {seed}")
        fit = SaomFit(title, keys, labels, kinds, theta, cov, fixed, t, overall, notes, R)
        fit.model, fit.D, fit.waves, fit.engine, fit.tests = model, D, waves, used, tests
        fit.onestep = None if onestep is None else dict(zip(keys, map(float, onestep)))
        fit._sim, fit._ph3 = (data, rates, effs), (ph3["Zp"], ph3["Jp"])
        fit.groups, fit.group, fit.method = glabels, group, method
        if method == "bayes":
            fit.draws, fit.D = draws, None
            fit.random = rnd and {k: rnd[1][:, :, a] for a, k in enumerate(random)}
            fit.randomSD = rnd and {k: rnd[0][:, a] for a, k in enumerate(random)}
        fit.means = dict(datas[0].means)
        note(f"saom: {int((~fixed).sum())} parameters, " + (f"{sims} posterior draws" if method == "bayes" else
             f"overall maximum convergence ratio {overall:.2f} ({'converged' if fit.converged else 'not converged'})")
             + f", {time.time() - t_start:.0f} s; print the fit for its table")
        return fit

    def simulateSAOM(fit, seed=0, save=None, engine="auto"):
        """Simulates the changes between waves from a saom(...) fit: each
        period starts from its observed wave and runs the fitted ministeps,
        and the network it reaches is saved as a state (save + the wave's
        number: sim2, sim3, ...) for loadState, morph or ergmStats. The
        graph stays as it is; a Behaviour's field gets its simulated values
        in the saved states too. Prints, per period, how many ties (and
        behaviour steps) changed in the data and in the simulation. Two
        networks: both are saved (each tie marked as its network's, by its
        edge field or relation); a two-mode network: ties from the actors to
        the second mode. Groups from group=field share the saved states;
        groups given as lists of waves get their own (save_g1_2, ...).

        Arguments:
            fit     the result of saom(...)
            seed    random seed
            save    the start of the saved states' names (default "sim")
            engine  "auto", "python" or "kernel", as saom's

        Example: simulateSAOM(s, save="sim")"""
        if not isinstance(fit, SaomFit):
            raise GuessError("simulateSAOM takes a saom(...) fit")
        save = "sim" if save is None else str(save)
        rng = np.random.default_rng(seed)
        runs = []
        with use_engine(engine):
            for gl, data, rates, effs, theta in parts_of(fit):
                _Z, _J, ends, zends = simulate(data, rates, effs, theta, 1, rng, keep=True)
                runs.append((gl, data, ends, zends))
        nested = len(runs) > 1 and fit.group is None          # each group has its own saved waves
        jobs = []          # (wave to load or None, state name, [(group, data, period)])
        for k, (gl, data, _e, _z) in enumerate(runs):
            if k and not nested:
                break
            for m in range(len(data.Y) - 1):
                waves = fit.waves[k] if nested else fit.waves
                jobs.append((None if waves is None else waves[m], f"{save}_{gl}_{m + 2}" if nested else f"{save}{m + 2}",
                             [runs[k]] if nested else runs, m))
        g = session.graph
        save_state, load_state = session.ns["saveState"], session.ns["loadState"]
        names = []
        save_state("_saom_now")
        try:
            for wave, name, group, m in jobs:
                if wave is not None:
                    load_state(wave)
                g.remove([e for e in g._edges_list()])
                for gl, data, ends, zends in group:
                    X, Zs = ends[m], zends[m]
                    nets = ([(x[0], d.Y, nm) for x, d, nm in zip(X, [data] + data.nets, [""] + net_names(data)[1:])]
                            if data.nets else [(X[0], data.Y, "")])
                    for k, (A, _Y, _nm) in enumerate(nets):
                        for a, b in zip(*np.nonzero(A)):
                            if data.names[a] in g._nodes and data.names[b] in g._nodes:     # not an actor absent here
                                add_tie(g, data, a, b, k)
                    said = "".join(f"; {nm}: {int(np.abs(Y[m + 1] - Y[m]).sum())} in the data, "
                                   f"{int(np.abs(A - Y[m]).sum())} in the simulation" for A, Y, nm in nets[1:])
                    for bh, zb in zip(data.behs, Zs if isinstance(Zs, tuple) else [Zs]):
                        integer = g.node_schema[bh.name].type == "INTEGER"
                        act = np.ones(data.n, bool) if data.mode1 is None else data.mode1
                        for nm, z, a in zip(data.names, zb[0], act):
                            if a:
                                setattr(g._nodes[nm], bh.name, int(z) if integer else float(z))
                        said += (f"; {bh.name}: {int((np.abs(bh.waves[m + 1] - bh.waves[m]) * act).sum())} steps in the "
                                 f"data, {int((np.abs(zb[0] - bh.waves[m]) * act).sum())} in the simulation")
                    A, Y, _nm = nets[0]
                    print(f"{gl + ': ' if gl else ''}{data.labels[m]} -> {data.labels[m + 1]}: "
                          f"{int(np.abs(Y[m + 1] - Y[m]).sum())} ties changed in the data, "
                          f"{int(np.abs(A - Y[m]).sum())} in the simulation{said} (saved as {name})")
                names.append(name)
                save_state(name)
        finally:
            load_state("_saom_now")
            g.states.pop("_saom_now", None)
        return names

    def table(rows):
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    def saomInfluence(fit, behaviour=None, levels=None):
        """The influence table of a saom(...) fit with a Behaviour, as
        RSiena's influenceTable: how much an actor's behaviour objective
        function gains from each value of its own behaviour (columns),
        when all its alters have one value (rows: for avAlt and avSim, the
        alters' average; totSim counts one alter). It sums the linear,
        quad, avAlt, avSim and totSim effects. In each row,
        the column with the highest value is where influence pulls an
        actor whose alters are there. Returns a table: alter, then a
        column per ego value.

        Arguments:
            fit        a saom(...) fit with a Behaviour
            behaviour  which Behaviour (its field name; default the first)
            levels     the values to tabulate (default: from the lowest
                       observed value to the highest, in steps of 1)

        Example: saomInfluence(fit)"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomInfluence takes a saom(...) fit")
        _gl, data, _r, effs, theta = parts_of(fit)[0]
        names = [b.name for b in data.behs]
        if not names:
            raise GuessError("saomInfluence: the fit has no Behaviour")
        if behaviour is not None and str(behaviour) not in names:
            raise GuessError(f"saomInfluence: behaviour= is one of {', '.join(names)}")
        bk = names.index(str(behaviour)) if behaviour is not None else 0
        bh, th = data.behs[bk], theta[len(theta) - len(effs):]
        if bh.cont:
            raise GuessError("saomInfluence is for an ordinal behaviour")
        lv = np.arange(bh.lo, bh.hi + 1) if levels is None else np.array([float(v) for v in levels])
        one = np.ones((1, 1))
        rows = []
        for a in lv:
            row = {"alter": float(a)}
            for z in lv:
                zi = np.array([z - bh.mean])
                row[f"ego {z:g}"] = round(float(sum(
                    t * e.beh(one, one, np.array([[a - bh.mean]]), zi, None, None)[0]
                    for e, t in zip(effs, th) if e.bk == bk and e.kind == "eval" and not e.pair
                    and e.term.name in ("linear", "quad", "avAlt", "avSim", "totSim"))), 5)
            rows.append(row)
        return table(rows)

    @takes_formula(effects="saom")
    def saomTest(fit, effects=None, time=False):
        """Tests effects of a saom(...) fit. With effects, a Wald test
        that they are 0, as RSiena's Wald.RSiena and Multipar.RSiena: a
        row per effect (estimate / standard error, squared) and, for
        several, a joint row (chi-squared with as many degrees of freedom,
        from the fit's covariance of the estimates). Without, the
        score-type tests of the effects written test(...) in the model,
        which were held at 0 rather than estimated (Schweinberger 2012):
        a small p says the model needs that effect, and "one-step" is a
        rough guess at its value if it were freed (one Newton step from the
        fit, as RSiena's one-step estimates; the fit's printout lists them
        for every effect). With time=true, the
        score-type test of time heterogeneity (Lospinoso et al. 2011,
        RSiena's sienaTimeTest): whether each estimated effect differs in
        the later periods from the first (a dummy per effect and period,
        held at 0), from the fit's phase 3 without refitting; a small p
        says the effect changed over time. Returns the table.

        Arguments:
            fit      the result of saom(...)
            effects  the effects to test: names as in the fit's table
                     (transTrip + cycle3, or ["transTrip", "drink: avSim"]);
                     default: the fit's test(...) effects
            time     true: the time heterogeneity test (needs 3 or more waves)

        Example: saomTest(s, transTrip + cycle3)
                 saomTest(s, time=true)"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomTest takes a saom(...) fit")
        if time:
            if fit.method == "ml":
                raise GuessError("saomTest(time=true) uses a method-of-moments fit's phase 3; fit without method=\"ml\"")
            if fit._sim[0].beh is not None and getattr(fit._sim[0].beh, "cont", False):
                # shortcut: its derivatives come from score functions, too noisy for a continuous behaviour
                raise GuessError("saomTest(time=true) isn't available with a continuous behaviour yet")
            data = fit._sim[0]
            if len(data.zp) < 2:
                raise GuessError("saomTest(time=true) needs three or more waves (two periods to compare)")
            idx = [k for k in range(len(fit.keys)) if fit.kinds[k] not in ("", "rate") and not fit.fixed[k]]
            try:
                got = time_test(*fit._ph3, data.zp, ~fit.fixed, idx)
            except np.linalg.LinAlgError:
                raise GuessError("saomTest: the time test's covariance is singular") from None
            rows = [Row({"effect": "joint" if k is None else fit.keys[k], "z": None if z is None else round(z, 4),
                         "p": round(pv, 4), "period": None if m is None else m + 1, "chi-squared": round(chi, 4),
                         "df": df}) for k, m, chi, df, pv, z in got]
            print(f"Time heterogeneity (Lospinoso et al. 2011), joint over {rows[-1]['df']} dummies: chi-squared = "
                  f"{rows[-1]['chi-squared']:.2f}, p = {rows[-1]['p']:.4f}")
            return table(rows)
        if effects is None:
            if not fit.tests:
                raise GuessError("this fit has no test(...) effects; for a Wald test name effects, "
                                 "e.g. saomTest(fit, transTrip + cycle3)")
            return table([Row(r) for r in fit.tests])
        keys = []
        for x in effects if isinstance(effects, (list, tuple)) else [effects]:
            keys += [x] if isinstance(x, str) and x in fit.keys else [repr(t) for t in as_formula(x)]
        idx = []
        for k in keys:
            if k not in fit.keys:
                raise GuessError(f"saomTest: {k} isn't in the fit (its effects: {', '.join(fit.keys)})")
            if fit.se[k] is None:
                raise GuessError(f"saomTest: {k} is held fixed, not estimated (write test(...) in the model "
                                 "for a score-type test)")
            idx.append(fit.keys.index(k))
        rows = []
        for k, i in zip(keys, idx):
            chi, df, p = wald(fit.theta, fit.cov, [i])
            rows.append(Row({"effect": k, "estimate": round(float(fit.theta[i]), 4), "se": round(fit.se[k], 4),
                             "p": round(p, 4), "chi-squared": round(chi, 4), "df": df}))
        if len(idx) > 1:
            chi, df, p = wald(fit.theta, fit.cov, idx)
            rows.append(Row({"effect": "joint", "estimate": None, "se": None, "p": round(p, 4),
                             "chi-squared": round(chi, 4), "df": df}))
        print(f"Wald test that {', '.join(keys)} {'is' if len(keys) == 1 else 'are'} 0: chi-squared = "
              f"{rows[-1]['chi-squared']:.2f}, df = {len(idx)}, p = {rows[-1]['p']:.4f}")
        return table(rows)

    def saomGOF(fit, stats=None, samples=1000, seed=0, chart=False, engine="auto", network=None, group=None,
                join=True, twoTailed=False):
        """Checks a saom(...) fit, as RSiena's sienaGOF (Lospinoso &
        Snijders 2019): it simulates every period from its observed wave
        at the estimates and compares the networks reached with the
        observed waves on statistics the model wasn't fitted to, summed
        over the periods: the cumulative indegree and outdegree
        distributions (actors with degree <= 0, ..., 8), geodesic
        distances (ordered pairs at distance <= 1, ..., 5, and
        unreachable), the triad census, and for a Behaviour model the
        behaviour's cumulative distribution. Each row gives the observed
        count, the simulated mean and middle 95% and a p-value; "joint p"
        compares the whole distribution at once, by the Mahalanobis
        distance of the observed statistics from the simulated ones
        against the simulated networks' own distances: small p marks
        where the model misses. Degree and behaviour rows link to the
        actors they count (last wave). Two networks: the statistics are
        of one of them (network=). A two-mode network: the actors'
        outdegrees and the second mode's indegrees. Several groups: as
        the RSiena manual advises, each group is checked on its own (rows
        name the group) and each statistic's joint p-values are combined
        over the groups by Fisher's method ("combined p") and the inverse
        normal method (printed). As sienaGOF, ties missing at the start or
        end of a period count as 0, and behaviour values missing then as
        missing, in the observed and simulated networks alike; so do the
        ties and values of actors absent at either end (joiners and
        leavers). Returns the table.

        Arguments:
            fit      the result of saom(...)
            stats    which statistics: "indegree", "outdegree",
                     "distance", "triads", "behaviour", or a list
                     (default: all; two-mode: the degrees and behaviour)
            samples  how many simulated panels
            seed     random seed
            chart    true also draws the simulated values as boxes and the
                     observed ones as a black line, a panel per statistic
            engine   "auto", "python" or "kernel", as saom's
            network  with two networks, the one to check (its name);
                     default the first
            group    with several groups, check only this one (g1, g2, ...
                     or the group field's value)
            join     true (default): statistics summed over the periods;
                     false: each period on its own (rows get a period)
            twoTailed  true: the joint p counts simulated distances as far
                     out on either side (sienaGOF's twoTailed)

        Example: saomGOF(s, chart=true)
                 saomGOF(s, "indegree", join=false)
                 saomGOF(s2, network=advice)"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomGOF takes a saom(...) fit")
        parts = pick_group(fit, group, "saomGOF")
        d0 = parts[0][1]
        bk = None if network is None else _bk(d0, network)      # network= may name a behaviour (its "behaviour" rows)
        net = 0 if bk is not None else which_net(d0, network, "saomGOF")
        bk = bk or 0
        bh = d0.behs[bk] if d0.behs else None
        known = (["indegree", "outdegree"] if _tm(d0, net) else list(GOF_STATS[:4])) + (["behaviour"] if bh else [])
        kinds = known if stats is None else [stats] if isinstance(stats, str) else list(stats)
        for k in kinds:
            if k not in known:
                raise GuessError(f"saomGOF: no statistic {k!r} (choose from {', '.join(known)})")
        if int(samples) < 10:
            raise GuessError("saomGOF: samples= needs at least 10 simulations")
        if bh and bh.cont:           # a continuous behaviour: its distribution at the observed deciles
            levels = np.quantile(np.concatenate(bh.waves), np.arange(1, 10) / 10)
        elif bh:
            levels = np.arange(min(d.behs[bk].lo for _g, d, *_x in parts), max(d.behs[bk].hi for _g, d, *_x in parts) + 1)
        else:
            levels = None
        from .ergm import TRIAD_TYPES, gof_row
        g = session.graph
        rng = np.random.default_rng(seed)
        rows, joint, M = [], {}, 0
        for gl, data, rates, effs, theta in parts:
            M += len(data.Y) - 1
            dn, bh = ([data] + data.nets)[net], data.behs[bk] if bh else None
            Y = dn.Y
            mode1, z = data.mode1 if _tm(data, net) else None, None if not bh else bh.waves
            sub = data.mode1 if data.mode1 is not None and mode1 is None else None   # a one-mode network: its actors
            tobs = dn.obs or [None] * (len(Y) - 1)
            bobs = bh.obs if bh and bh.obs is not None else [None] * (len(Y) - 1)
            pres = data.pres

            def cut(X, zr, m):
                """sienaGOF's rule: ties missing at either end of the period count as 0 and behaviour
                missing at either end as missing, in observed and simulated alike; so do ties and
                values of actors absent at either end (joiners and leavers)."""
                if pres is not None:
                    both = pres[m] & pres[m + 1]
                    X = X * (both[:, None] & both[None, :])
                    zr = None if zr is None else np.where(both, zr, np.nan)
                if tobs[m] is not None:
                    X = X * tobs[m]
                if zr is not None and bobs[m] is not None:
                    zr = np.where(bobs[m] > 0, zr, np.nan)
                if sub is not None:
                    X, zr = X[..., sub, :][..., sub], None if zr is None else zr[..., sub]
                return X, zr
            obs = [auxiliary(*(lambda X, zr: (X[None], None if zr is None else zr[None]))(
                       *cut(dn.Yend[m], z[m + 1] if bh else None, m)), kinds, levels, mode1)   # fixed at the start: kept
                   for m in range(len(Y) - 1)]
            sims = {k: [] for k in kinds}
            with use_engine(engine):
                for k0 in range(0, int(samples), 100):
                    progress(k0, int(samples), "simulations")
                    _Z, _J, ends, zends = simulate(data, rates, effs, theta, min(100, int(samples) - k0), rng,
                                                   keep=True, score=False)
                    got = [auxiliary(*cut(ends[m][net] if data.nets else ends[m],
                                          zends[m][bk] if isinstance(zends[m], tuple) else zends[m], m), kinds, levels, mode1)
                           for m in range(len(Y) - 1)]
                    for k in kinds:
                        sims[k].append(got)
            side = lambda k: np.ones(len(nms), bool) if mode1 is None else ~mode1 if k == "indegree" else mode1  # noqa: E731
            last = {"indegree": Y[-1].sum(0), "outdegree": Y[-1].sum(1), "behaviour": z[-1] if bh else None}
            nms = data.names
            if sub is not None:
                last = {k: None if v is None else v[sub] for k, v in last.items()}
                nms = [nm for nm, a in zip(data.names, sub) if a]
            for kind, per in [(k, m) for k in kinds for m in ([None] if join else range(len(Y) - 1))]:
                pick = range(len(Y) - 1) if per is None else [per]       # join: summed over the periods
                S = np.concatenate([sum(got[m][kind] for m in pick) for got in sims[kind]]).astype(float)
                o = sum(obs[m][kind] for m in pick)[0].astype(float)
                labels = {"distance": [f"<={d}" for d in range(1, 6)] + ["inf"], "triads": TRIAD_TYPES,
                          "behaviour": [f"<={v:.3g}" for v in levels] if bh else None}.get(kind, [f"<={d}" for d in range(9)])
                P = np.linalg.pinv(np.cov(S.T))                  # pinv: constant columns (a census sums to n choose 3)
                mu = S.mean(0)
                dist = lambda x: np.einsum("...i,ij,...j->...", x - mu, P, x - mu)    # noqa: E731
                pv = float((dist(S) >= dist(o) - 1e-9).mean())
                if twoTailed:            # sienaGOF's twoTailed: as far out on either side of the simulated distances
                    pv = min(1.0, 2 * min(pv, float((dist(S) <= dist(o) + 1e-9).mean())))
                joint.setdefault(kind, []).append(pv)
                panel = bh.name if kind == "behaviour" else kind
                for c, lab in enumerate(labels):
                    for r in gof_row(f"{panel} {lab}", o[c], S[:, c]):
                        r["joint p"] = round(joint[kind][-1], 3)
                        if kind in last and lab.startswith("<=") and per in (None, len(Y) - 2):
                            r["_links"] = {"observed": [g._nodes[nm] for nm, v, s in zip(nms, last[kind], side(kind))
                                                        if s and v <= float(lab[2:]) and nm in g._nodes]}
                        r["_kind"] = kind
                        if per is not None:
                            r = {"period": per + 1, **r}
                        rows.append({"group": gl, **r} if len(parts) > 1 or group is not None else r)
        what = "" if not d0.nets else f" of {net_names(d0)[net] or 'the first network'}"
        name = lambda k: bh.name if k == "behaviour" else k      # noqa: E731
        if len(parts) > 1:
            comb = {k: combine_p(ps, int(samples)) for k, ps in joint.items()}
            for r in rows:
                r["combined p"] = round(comb[r["_kind"]][0], 3)
            print(f"{len(rows)} statistics{what} compared with {samples} simulated panels per group ({len(parts)} "
                  f"groups, {M} periods); joint p per group (Mahalanobis distance), then combined (Fisher; inverse "
                  "normal): " + "; ".join(f"{name(k)} {', '.join(f'{p:.3f}' for p in ps)} -> {comb[k][0]:.3f}; "
                                          f"{comb[k][1]:.3f}" for k, ps in joint.items()))
        else:
            print(f"{len(rows)} statistics{what} compared with {samples} simulated panels ("
                  + (f"summed over {M} period{'s' if M > 1 else ''}" if join else "per period")
                  + f"); joint p (Mahalanobis distance{', two-tailed' if twoTailed else ''}"
                  + ("" if join else ", per period") + "): "
                  + ", ".join(f"{name(k)} {', '.join(f'{p:.3f}' for p in ps)}" for k, ps in joint.items()))
        if chart:
            tag = lambda r: "".join(f"{r[c]}:" for c in ("group", "period") if r.get(c))      # noqa: E731
            session.ergm_helpers["gof_chart"]([{**r, "statistic": tag(r) + r["statistic"]} for r in rows],
                                              "Goodness of fit")
        for r in rows:
            del r["_sims"], r["_kind"]
        return table(rows)

    def saomMeta(fits, bound=10):
        """Meta-analysis of separate saom(...) fits of the same model (say,
        one per classroom), as RSiena's siena08 (Snijders & Baerveldt
        2003): for each effect, the mean ("estimate") and standard
        deviation ("sd") of its true value across the groups (maximum
        likelihood, the values taken as normal) with 95% profile-likelihood
        intervals ("lower", "upper", "sd lo", "sd hi"), the mean's standard
        error ("se") and t test (N - 1 df, as siena08 prints), siena08's
        IWLS estimates (iterated weighted least squares: "IWLS mean", its
        s.e. and p, "IWLS sd"), T^2 (is
        the effect 0 in every group?), Q (is it the same in every group?)
        and Fisher's combinations of one-sided p-values (is it above 0, or
        below 0, in at least one group?). Fits where an effect's standard
        error is above bound, or where it was held fixed, are left out of
        that effect's row. An effect held at its test value with
        test(...) in every fit gets Fisher's combinations of the fits'
        one-sided score-type tests instead ("p score right": does it
        belong in the model, positive, in at least one group?). Returns
        the table.

        Arguments:
            fits   a list of saom(...) fits with the same effects
            bound  the largest standard error a fit may have for an effect
                   to count (siena08's bound, 10)

        Example: saomMeta([fa, fb, fc])"""
        fits = list(fits)
        if len(fits) < 2 or not all(isinstance(f, SaomFit) for f in fits):
            raise GuessError("saomMeta takes a list of two or more saom(...) fits")
        keys = [k for k in fits[0].keys if all(k in f.keys for f in fits)]
        if len(keys) < len(fits[0].keys):
            print(f"saomMeta: left out effects not in every fit: "
                  f"{', '.join(k for k in fits[0].keys if k not in keys)}")
        rows = []
        for k in keys:
            got = [(f.coef[k], f.se[k]) for f in fits if f.se[k] is not None and 0 < f.se[k] <= float(bound)]
            zs = [r["z"] for f in fits for r in f.tests if r["effect"] == k and r["z"] is not None]
            if len(got) >= 2:
                r = meta(np.array([a for a, _s in got]), np.array([b for _a, b in got]))
            elif zs:                       # held at its test value: combine the fits' score-type tests
                r = meta_scores(zs)
            else:
                continue
            rows.append(Row(effect=k, **{c: v if v is None or isinstance(v, int) else round(v, 4) for c, v in r.items()}))
        for r in rows:
            if "estimate" not in r:
                print(f"{r['effect']} (score-type tests): right p = {r['p score right']:.4f}, left p = "
                      f"{r['p score left']:.4f} ({r['groups']} groups)")
                continue
            print(f"{r['effect']}: mean {r['estimate']:.4f} ({r['se']:.4f}), p = {r['p']:.4f}, 95% interval "
                  f"[{r['lower']:.4f}, {r['upper']:.4f}]; sd {r['sd']:.4f}"
                  + ("" if r["p Q"] is None else f", Q p = {r['p Q']:.4f}")
                  + f"; IWLS mean {r['IWLS mean']:.4f} ({r['IWLS std.error']:.4f}) ({r['groups']} groups)")
        return table(rows)

    session.register_command("saom", saom)
    session.register_command("simulateSAOM", simulateSAOM)
    session.register_command("saomTest", saomTest)
    session.register_command("saomInfluence", saomInfluence)
    session.register_command("saomGOF", saomGOF)
    session.register_command("saomMeta", saomMeta)
    for name, doc in EFFECT_DOCS.items():
        t = Term(name)
        t.kind, t.__doc__ = "saom", doc
        setattr(saom, name, t)          # saom.recip, saom.egoX(smoke): effects written anywhere
