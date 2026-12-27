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
from .model import GuessError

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
test(effect): holds an effect at 0 and reports a score-type test of adding it, without fitting it (Schweinberger 2012)
creation(effects): the effects count only when a tie is created
maintenance(effects): the effects count only when a tie is kept or dropped (RSiena's endowment)
rate(egoX(v)): actors with high v get more chances to change ties (also rate(outRate), rate(inRate))
outRate: outdegree effect on rate: inside rate(...), actors who send many ties get more chances to change them
inRate: indegree effect on rate: inside rate(...), actors chosen by many get more chances to change ties
Behaviour(z, effects): a behaviour z (an integer node field) that moves a step at a time, with its own effects
linear: behaviour linear shape: the drive toward high values (z centered at its mean)
quad: behaviour quadratic shape: z squared (negative: a preferred value in the middle)
avSim: behaviour average similarity: influence; actors move toward those they choose (averaged over them)
totSim: behaviour total similarity: influence summed over the actor's ties
avAlt: behaviour average alter: z times the average z of those the actor chooses
indeg: behaviour indegree: actors chosen by many have higher z
outdeg: behaviour outdegree: actors who choose many have higher z
effFrom(v): behaviour effect from v: actors with high v (a node field, centered) have higher z""".splitlines()}

WRAPPERS = ("fix", "test", "creation", "maintenance", "rate", "Behaviour")
BEHAVIOUR = ("linear", "quad", "avSim", "totSim", "avAlt", "indeg", "outdeg", "effFrom")
COVARIATE = ("egoX", "altX", "simX", "sameX", "egoXaltX", "X")
DIAGONALIZE, FIRST_GAIN, N1, SUBPHASES = 0.2, 0.2, 100, 4     # RSiena's defaults (N1: our phase 1 length)


class _Row:
    """What one ministep needs for its deciding actors i (one per run): rows and columns of X."""

    def __init__(self, X, i, ind, outd, z=None):
        self.X, self.i, self.b = X, i, np.arange(len(i))
        self.xi, self.xc, self.ind, self.outd = X[self.b, i], X[self.b, :, i], ind, outd
        self.z = None if z is None else np.broadcast_to(z, self.xi.shape)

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
    def __init__(self, X, z=None, ok=None):
        self.X, self.ind, self.outd, self.z = X, X.sum(1), X.sum(2), z
        # pairs whose behaviour similarity counts: both observed (RSiena's targets with missing values)
        self.pair = 1.0 if ok is None else ok[:, None] * ok[None, :]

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
    tie, egow, tested = None, False, False

    def __init__(self, key, label, row, stat, dyadic, ego, kind="eval", fixed=None, pair=None, beh=None):
        self.key, self.label, self.row, self.stat = key, label, row, stat
        self.dyadic, self.ego, self.kind, self.fixed, self.pair = dyadic, ego, kind, fixed, pair
        self.beh = beh       # a behaviour effect: beh(xr, xc, z, zi, i), actor i's statistic with its value zi


def _basic(name, args, data):
    """(label, row, stat, dyadic, ego) of an effect, from the manual's definitions."""
    n = data.n
    if name in COVARIATE:
        if len(args) != 1:
            raise GuessError(f"{name} takes one {'edge field or matrix' if name == 'X' else 'node field'}, e.g. {name}(smoke)")
        if name == "X":
            W = data.dyadic(args[0])
            W = W - W[~np.eye(n, dtype=bool)].mean()         # centered over the ordered pairs
            return str(args[0]), lambda R: W[R.i], lambda S: (S.X * W).sum(2), True, False
        b = data.beh
        if b is not None and str(args[0]) == b.name:     # the behaviour: its current values, as they change
            label = b.name
            return {"egoX": (f"{label} ego", lambda R: R.own(R.z), lambda S: S.outd * S.z, True, True),
                    "altX": (f"{label} alter", lambda R: R.z, lambda S: S.to(S.z), True, False),
                    "simX": (f"{label} similarity", lambda R: b.sim(R.own(R.z), R.z),
                             lambda S: (S.X * S.pair * b.sim(S.z[..., :, None], S.z[..., None, :])).sum(2), True, False),
                    "sameX": (f"same {label}", lambda R: (R.own(R.z) == R.z).astype(float),
                              lambda S: (S.X * S.pair * (S.z[..., :, None] == S.z[..., None, :])).sum(2), True, False),
                    "egoXaltX": (f"{label} ego x {label} alter", lambda R: R.own(R.z) * R.z,
                                 lambda S: S.z * S.to(S.z), True, False)}[name]
        v, label = data.covariate(args[0], numeric=name != "sameX")
        if name == "sameX":
            same = (np.array(v, object)[:, None] == np.array(v, object)[None, :]).astype(float)
            return f"same {label}", lambda R: same[R.i], lambda S: (S.X * same).sum(2), True, False
        v = v - v.mean()
        if name == "simX":
            rng = v.max() - v.min()
            if rng == 0:
                raise GuessError(f"simX({label}): every actor has the same {label}")
            sim = 1 - np.abs(v[:, None] - v[None, :]) / rng
            sim = sim - sim[~np.eye(n, dtype=bool)].mean()
            return f"{label} similarity", lambda R: sim[R.i], lambda S: (S.X * sim).sum(2), True, False
        return {"egoX": (f"{label} ego", lambda R: R.own(v), lambda S: S.outd * v, True, True),
                "altX": (f"{label} alter", lambda R: np.broadcast_to(v, R.xi.shape), lambda S: S.to(v), True, False),
                "egoXaltX": (f"{label} ego x {label} alter", lambda R: R.own(v) * v, lambda S: v * S.to(v), True, False),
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


def _behaviour(name, args, data):
    """(label, statistic) of a behaviour effect (the manual's section 13.2): actor i's statistic
    from its ties out (xr) and in (xc), everyone's centered behaviour z and its own value zi."""
    b = data.beh
    if name == "effFrom":
        if len(args) != 1:
            raise GuessError("effFrom takes one node field, e.g. effFrom(smoke)")
        v, label = data.covariate(args[0])
        v = v - v.mean()
        return f"effect from {label}", lambda xr, xc, z, zi, i: zi * v[i]
    if args:
        raise GuessError(f"{name} takes no arguments (the model has one network)")

    def tot(xr, z, zi):
        return (xr * b.sim(zi[..., None], z)).sum(-1)
    return {"linear": ("linear shape", lambda xr, xc, z, zi, i: zi),
            "quad": ("quadratic shape", lambda xr, xc, z, zi, i: zi ** 2),
            "avSim": ("average similarity", lambda xr, xc, z, zi, i: tot(xr, z, zi) / np.maximum(xr.sum(-1), 1)),
            "totSim": ("total similarity", lambda xr, xc, z, zi, i: tot(xr, z, zi)),
            "avAlt": ("average alter", lambda xr, xc, z, zi, i: zi * (xr * z).sum(-1) / np.maximum(xr.sum(-1), 1)),
            "indeg": ("indegree", lambda xr, xc, z, zi, i: zi * xc.sum(-1)),
            "outdeg": ("outdegree", lambda xr, xc, z, zi, i: zi * xr.sum(-1))}[name]


def _one(x, what):
    """The one term of a wrapper's argument (a Term, a formula, or a name from a string)."""
    f = as_formula(x if isinstance(x, (Term, Formula)) else str(x))
    if len(f) != 1:
        raise GuessError(f"{what} takes one effect, e.g. {what}(transTies, 0)")
    return f.terms[0]


def effects(formula, data):
    """The model's rate effects (key, label, values) and objective-function effects: the
    network's, then the behaviour's (Behaviour(z, ...) also sets data.beh)."""
    out, rates, bout = [], [], []
    model = as_formula(formula)
    behs = [t for t in model if t.name == "Behaviour"]
    data.beh = None
    if behs:
        if any(len(t.args) != 2 or t.kw for t in behs):
            raise GuessError("Behaviour takes a node field and its effects, e.g. Behaviour(drink, linear + quad + avSim)")
        if len({str(t.args[0]) for t in behs}) > 1:
            # shortcut: one behaviour; several (each with its own rate and objective) when someone needs them
            raise GuessError("saom models one behaviour for now")
        data.beh = data.behaviour(behs[0].args[0])

    def base(t, beh):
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
        if beh:
            label, f = _behaviour(t.name, t.args, data)
            e = Effect(repr(t), f"{data.beh.name}: {label}", None, None, False, False, beh=f)
        else:
            label, row, stat, dy, ego, *tie = _basic(t.name, t.args, data)
            e = Effect(repr(t), label, row, stat, dy, ego)
            e.tie, e.egow = (tie or [None])[0], ego or t.name in ("outAct", "outActSqrt")
        e.term = t           # the compiled sampler maps it by name (ergmkernel._SaomSpec)
        return e

    def add(t, kind="eval", fixed=None, beh=False, test=False):
        if t.name == "Behaviour":
            if beh or kind != "eval" or fixed is not None:
                raise GuessError(f"{t!r}: write Behaviour(...) on its own, not inside another wrapper")
            for it in as_formula(t.args[1] if isinstance(t.args[1], (Term, Formula)) else str(t.args[1])):
                add(it, beh=True)
            return
        if t.name == "fix":
            if len(t.args) != 2:
                raise GuessError("fix takes an effect and its value, e.g. fix(transTies, 0)")
            return add(_one(t.args[0], "fix"), kind, float(t.args[1]), beh, test)
        if t.name == "test":
            if len(t.args) != 1 or t.kw:
                raise GuessError("test takes one effect, e.g. test(cycle3) (held at 0, with a score-type test)")
            return add(_one(t.args[0], "test"), kind, 0.0 if fixed is None else fixed, beh, True)
        if beh and t.name in ("creation", "maintenance", "rate", ":"):
            raise GuessError(f"{t!r}: inside Behaviour(...) only evaluation effects and fix(...) for now")
        if t.name in ("creation", "maintenance"):
            if kind != "eval" or fixed is not None:
                raise GuessError(f"{t!r}: write creation(...) and maintenance(...) on their own (fix inside them)")
            for x in t.args:
                for it in as_formula(x if isinstance(x, (Term, Formula)) else str(x)):
                    add(it, t.name)
            return
        if t.name == "rate":
            for x in t.args:
                for it in as_formula(x if isinstance(x, (Term, Formula)) else str(x)):
                    if it.name in ("outRate", "inRate", "outdegree") and not it.args:
                        # the degree at each moment: the kernel's fixed rates can't follow it (Python's sampler)
                        rates.append((f"rate({it!r})", f"{'in' if it.name == 'inRate' else 'out'}degree effect on rate",
                                      "in" if it.name == "inRate" else "out"))
                        continue
                    if it.name != "egoX" or len(it.args) != 1 or (data.beh and str(it.args[0]) == data.beh.name):
                        raise GuessError(f"rate({it!r}): rate effects are rate(egoX(field)) of a covariate, "
                                         "rate(outRate) and rate(inRate)")
                    v, label = data.covariate(it.args[0])
                    rates.append((f"rate({it!r})", f"effect {label} on rate", v - v.mean()))
            return
        if t.name == ":":
            a, b = (base(_one(x, "an interaction"), False) for x in t.args)
            if not (a.dyadic and b.dyadic or a.ego or b.ego):
                raise GuessError(f"{t!r}: an interaction needs both effects dyadic, or one of them an ego "
                                 "effect (egoX, inAct, outdegree)")
            e = Effect(repr(t), f"{a.label} x {b.label}", lambda R: a.row(R) * b.row(R), None,
                       a.dyadic and b.dyadic, a.ego and b.ego, pair=(a, b))
        else:
            e = base(t, beh)
        e.kind, e.fixed, e.tested = kind, fixed, test
        if kind != "eval":
            e.key = f"{kind}({e.key})"
        if fixed is not None and not (test and fixed == 0):
            e.key = f"fix({e.key}, {fixed:g})"
        if test:
            e.key = f"test({e.key})"
        if beh:
            e.key = f"{data.beh.name}: {e.key}"
        if any(x.key == e.key for x in out + bout):
            raise GuessError(f"{e.key} is in the model twice")
        (bout if beh else out).append(e)
    for t in model:
        add(t)
    if not out:
        raise GuessError("saom needs at least one effect, e.g. saom(outdegree + recip, waves=...)")
    if data.beh is not None and not bout:
        raise GuessError("Behaviour needs its effects, e.g. Behaviour(drink, linear + quad + avSim)")
    data.python_only = ("actors join or leave within a period" if data.events and any(data.events) else
                        "degree rate effects" if any(isinstance(v, str) for _k, _l, v in rates) else
                        "a Behaviour with absent actors" if data.beh and data.act0 and not all(a.all() for a in data.act0)
                        else None)
    return rates, out + bout


def _contrib(e, X, z=None):
    """Each tie's contribution C[b, i, j] (the change from creating i -> j), from the rows."""
    B, n = X.shape[:2]
    ind, outd = X.sum(1), X.sum(2)
    return np.stack([e.row(_Row(X, np.full(B, i), ind, outd, z)) for i in range(n)], 1)


def _weights(e, X0, X1, z, made):
    """Each tie's own weight w_ij (s_i = sum_j x_ij w_ij), as RSiena's creation and maintenance
    targets weigh the ties made or dropped: at the period's end for ties made, at its start
    for ties dropped, and at the start for weights of the ego alone (degrees)."""
    if e.pair:
        return _weights(e.pair[0], X0, X1, z, made) * _weights(e.pair[1], X0, X1, z, made)
    X = X1 if made and not e.egow else X0
    return e.tie(_Whole(X, z)) if e.tie else _contrib(e, X, z)


def statistics(effs, X0, X1, z0=None, z1=None, ok0=None, ok=None):
    """(B, effects) statistics of networks X1 and behaviour z1 (centered) reached from X0 and
    z0: each actor's statistic summed; creation effects sum the weights of the ties created,
    maintenance effects minus those of the ties dropped (_weights). Network effects read the
    behaviour at the start (z0), behaviour effects the network at the start (X0). With missing
    behaviour values (as RSiena's targets): ok0, the actors observed at the start, whose
    similarities count in network effects; ok, those observed at both ends, the only egos and
    alters behaviour effects count (z0, z1 are 0 for the others)."""
    W, out = _Whole(X1, z0, ok0), []
    for e in effs:
        if e.beh is not None:
            xa = X0 if ok is None or e.term.name not in ("avSim", "totSim", "avAlt") else X0 * ok
            v = e.beh(xa, X0.swapaxes(1, 2), z1[:, None, :], z1, np.arange(X0.shape[1]))
            out.append((v if ok is None else v * ok).sum(1))
        elif e.kind == "eval" and e.stat is not None:
            out.append(e.stat(W).sum(1))
        elif e.kind == "eval" and not (e.pair[0].dyadic and e.pair[1].dyadic):
            a, b = e.pair if e.pair[0].ego else e.pair[::-1]
            C = _contrib(a, X1, z0)
            n = X1.shape[1]
            out.append((C[:, np.arange(n), (np.arange(n) + 1) % n] * b.stat(W)).sum(1))   # ego value x statistic
        elif e.kind == "maintenance":
            out.append(-(X0 * (1 - X1) * _weights(e, X0, X1, z0, False)).sum((1, 2)))
        elif e.kind == "creation":
            out.append((X1 * (1 - X0) * _weights(e, X0, X1, z0, True)).sum((1, 2)))
        else:
            out.append((X1 * _contrib(e, X1, z0)).sum((1, 2)))
    return np.stack(out, 1)


def _nrates(data):
    """The number of basic rate parameters: one per period for the network, and for the behaviour."""
    return (len(data.Y) - 1) * (1 if data.beh is None else 2)


def _period(data, effs, beta, gamma, lam, lz, m, B, rng, Jn, Jz, rec=None, drates=()):
    """simulate's numpy ministeps of period m, one step for all runs at once, in time order
    (Gillespie): the networks and behaviours (raw) reached, the counts (B, n + 2: network and
    behaviour opportunities, then network ones per actor), each actor's network rate integrated
    over the period (B, n), the behaviour's (B,), and the degree rate effects' score functions
    (B, len(drates)); adds the effects' score functions to the views Jn, Jz (network and
    behaviour; None: no scores). lam: the network rates apart from the degree rate effects
    drates [(parameter, "out" or "in")], lz the behaviour's (all actors). Absent actors (data's
    composition change) get no opportunities and no ties made or dropped. rec, a list (B = 1
    only): appends each ministep as ("net", i, j), j = i for no change, or ("beh", i, step),
    step -1, 0 or 1 (saomviz.saomPath)."""
    n, bh = data.n, data.beh
    net = [e for e in effs if e.beh is None]
    bes = [e for e in effs if e.beh is not None]
    kinds = np.array([{"eval": 0, "creation": 1, "maintenance": 2}[e.kind] for e in net])[None, :, None]
    bb = np.arange(B)
    steps = np.array([-1.0, 0.0, 1.0])
    fixed = data.fixed[m] if data.fixed else None
    act0 = data.act0[m] if data.act0 else np.ones(n, bool)
    events = data.events[m] if data.events else []
    ev_t = np.array([e[0] for e in events] + [np.inf])
    ev_a, ev_in = np.array([e[1] for e in events] + [0]), np.array([e[2] for e in events] + [True])
    active = np.repeat(act0[None], B, 0)
    alpha = np.array([a for a, _k in drates])
    X = np.repeat(data.Y[m][None], B, 0)
    ind, outd = X.sum(1), X.sum(2)
    zr = np.repeat(bh.waves[m][None], B, 0) if bh else None     # raw values: exact, so sameX and the bounds compare exactly
    C, L, Lz, Dv = np.zeros((B, n + 2)), np.zeros((B, n)), np.zeros(B), np.zeros((B, len(drates)))
    t, nev, done = np.zeros(B), np.zeros(B, int), np.zeros(B, bool)
    while not done.all():
        lr = lam * active
        if drates:
            dv = np.stack([outd if k == "out" else ind for _a, k in drates], 2)
            lr = lr * np.exp(dv @ alpha)
        lzr = lz / n * active.sum(1)
        tot = lr.sum(1) + lzr
        with np.errstate(divide="ignore"):
            tn = t + rng.exponential(size=B) / tot
        te = ev_t[nev]
        stop = np.where(done, t, np.minimum(np.minimum(tn, te), 1.0))
        span = stop - t
        L += lr * span[:, None]
        Lz += lzr * span
        if drates:
            Dv -= np.einsum("bn,bnh->bh", lr, dv) * span[:, None]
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
        isz = on & (rng.random(B) * tot < lzr) if bh else np.zeros(B, bool)
        onn, onz = on & ~isz, isz
        zc = zr - bh.mean if bh else None
        if onn.any():
            c = lr.cumsum(1)
            i = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
            Rw = _Row(X, i, ind, outd, zc)
            d = 1 - 2 * Rw.xi
            d[bb, i] = 0                             # j = i is "no change": every effect changes by 0
            E = np.stack([e.row(Rw) for e in net], 1) * d[:, None, :]
            if kinds.any():                          # creation counts when d = +1, maintenance when d = -1
                E = E * np.where(kinds == 0, 1, np.where(kinds == 1, d[:, None] > 0, d[:, None] < 0))
            U = np.einsum("bkn,k->bn", E, beta)
            shut = ~active if fixed is None else ~active | fixed[i]     # ties that can't change now
            shut[bb, i] = False
            U = np.where(shut, -np.inf, U)
            P = np.exp(U - U.max(1, keepdims=True))
            c = P.cumsum(1)
            j = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
            if Jn is not None:
                Jn += onn[:, None] * (E[bb, :, j] - np.einsum("bkn,bn->bk", E, P) / c[:, -1:])
            C[bb[onn], 2 + i[onn]] += 1
            if drates:
                Dv += onn[:, None] * dv[bb, i]
            if rec is not None and onn[0]:
                rec.append(("net", int(i[0]), int(j[0])))
            ch = onn & (j != i)
            if ch.any():
                b, ii, jj = bb[ch], i[ch], j[ch]
                s = 1 - 2 * X[b, ii, jj]
                X[b, ii, jj] += s
                outd[b, ii] += s
                ind[b, jj] += s
        if onz.any():                                # a step down, none, or up, within the observed range
            c = active.cumsum(1)
            i = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), n - 1)
            xr, xc, zi = X[bb, i], X[bb, :, i], zc[bb, i]
            S = np.stack([np.stack([e.beh(xr, xc, zc, zi + d, i) for d in steps], 1) for e in bes], 1)
            E = S - S[:, :, 1:2]
            U = np.einsum("bkd,k->bd", E, gamma)
            to = zr[bb, i][:, None] + steps
            U = np.where((to >= bh.lo) & (to <= bh.hi), U, -np.inf)
            P = np.exp(U - U.max(1, keepdims=True))
            c = P.cumsum(1)
            j = np.minimum((c < rng.random(B)[:, None] * c[:, -1:]).sum(1), 2)
            if Jz is not None:
                Jz += onz[:, None] * (E[bb, :, j] - np.einsum("bkd,bd->bk", E, P) / c[:, -1:])
            zr[bb[onz], i[onz]] += steps[j[onz]]
            if rec is not None and onz[0]:
                rec.append(("beh", int(i[0]), int(steps[j[0]])))
        C[:, 0] += onn
        C[:, 1] += onz
    return X, zr, C, L, Lz, Dv


def _rates_at(data, rates, theta, m):
    """Period m's network rates apart from degree rate effects (n,), the degree rate effects
    [(parameter, "out" or "in")], and the behaviour's rate (all actors)."""
    M, R = len(data.Y) - 1, _nrates(data)
    cov = [(R + h, v) for h, (_k, _l, v) in enumerate(rates) if not isinstance(v, str)]
    lam = theta[m] * np.exp(sum((theta[k] * v for k, v in cov), np.zeros(data.n)))
    drates = [(theta[R + h], v) for h, (_k, _l, v) in enumerate(rates) if isinstance(v, str)]
    return lam, drates, theta[M + m] * data.n if data.beh else 0.0


def _stats(data, rates, effs, m, X, zr):
    """(B, parameters) statistics of period m's ends X and raw behaviours zr: the rate targets
    (ties changed, behaviour steps, rate effects' weighted changes), then statistics(). Tie
    variables missing at either end count as 0, on both sides of the moment equations, and so
    do behaviour values (centered) missing at the start for network effects, or at either end
    for the behaviour's (RSiena's targets)."""
    M, R, bh = len(data.Y) - 1, _nrates(data), data.beh
    k0 = R + len(rates)
    X0, X1 = data.Y[m][None], X
    if data.obs and data.obs[m] is not None:
        X0, X1 = X0 * data.obs[m], X1 * data.obs[m]
    out = np.zeros((len(X), k0 + len(effs)))
    dX = np.abs(X1 - X0)
    out[:, m] = dX.sum((1, 2))
    zs = ()
    if bh:
        zo, z0k = (bh.obs[m], bh.seen[m]) if bh.obs else (1.0, None)
        out[:, M + m] = (np.abs(zr - bh.waves[m]) * zo).sum(1)
        zs = ((bh.waves[m] - bh.mean) * (1.0 if z0k is None else z0k), (zr - bh.mean) * zo, z0k,
              None if z0k is None else zo)
    for h, (_k, _l, v) in enumerate(rates):          # an outRate/inRate weighs changes by the degree at the start
        w = v if not isinstance(v, str) else X0.sum(2 if v == "out" else 1)
        out[:, R + h] = (dX.sum(2) * w).sum(1)
    out[:, k0:] = statistics(effs, X0, X1, *zs)
    return out


def simulate(data, rates, effs, theta, B, rng, keep=False, score=True, parts=False):
    """B runs of every period at theta, each from the observed wave: statistics Z and score
    functions J (B, parameters; zero unless score); parts: per period instead (B, periods,
    parameters), summing to them; keep: also the networks and behaviours (raw values)
    reached. theta: network rates, behaviour rates, rate effects, network effects, behaviour
    effects. The ministeps run in the compiled kernel when there is one (under ergm's engine=
    setting, as ergm.simulate), else in numpy (_period)."""
    from . import ergmkernel
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    M, n, q, bh = len(data.Y) - 1, data.n, len(rates), data.beh
    net = [e for e in effs if e.beh is None]
    R = _nrates(data)
    k0, k1 = R + q, R + q + len(net)             # network effects' parameters, then the behaviour's
    V = np.array([v if not isinstance(v, str) else np.zeros(n) for _k, _l, v in rates]).T.reshape(n, q)
    Zp, Jp = np.zeros((B, M, len(theta))), np.zeros((B, M, len(theta)))
    ends, zends = [], []
    why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(data, effs)
    for m in range(M):
        lam, drates, lz = _rates_at(data, rates, theta, m)
        J = Jp[:, m]
        got = None
        if not why:
            act = data.act0[m] if data.act0 else None
            fx = data.fixed[m] if data.fixed else None
            if act is not None and not act.all():         # absent all period: no chances, no ties to them
                fx = (fx if fx is not None else False) | ~(act[:, None] & act[None, :])
            got = ergmkernel.saom_period(data, effs, theta[k0:], lam if act is None else lam * act, lz, B, data.Y[m],
                                         bh.waves[m] if bh else None, score, rng, fx)
        if got is not None:
            ENGINES_RUN.add("kernel")
            X, zr, C, Jk = got
            J[:, k0:] += Jk
            L, Lz, Dv = np.broadcast_to(lam if act is None else lam * act, (B, n)), lz, np.zeros((B, 0))
        else:
            _python_sampler(why or "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)")
            X, zr, C, L, Lz, Dv = _period(data, effs, theta[k0:k1], theta[k1:], lam, lz, m, B, rng,
                                          J[:, k0:k1] if score else None, J[:, k1:] if score else None,
                                          drates=drates)
        if data.post and data.post[m] is not None:       # ties structurally fixed at the period's end
            at, val = data.post[m]
            X = np.where(at, val, X)
        Kn, Kz, Kact = C[:, 0], C[:, 1], C[:, 2:]
        J[:, m] = (Kn - L.sum(1)) / theta[m]
        if bh:
            J[:, M + m] = (Kz - Lz) / theta[M + m]
        if q:
            J[:, R:k0] += (Kact - L) @ V
            dk = [R + h for h, (_k, _l, v) in enumerate(rates) if isinstance(v, str)]
            J[:, dk] += Dv
        Zp[:, m] = _stats(data, rates, effs, m, X, zr)
        if keep:
            ends.append(X)
            zends.append(zr if bh else None)
    Z, J = (Zp, Jp) if parts else (Zp.sum(1), Jp.sum(1))
    return (Z, J, ends, zends) if keep else (Z, J)


def _runs(data, rates, effs, theta, count, rng):
    """simulate in chunks of 100 runs (memory grows with runs x n x n), per period."""
    parts = [simulate(data, rates, effs, theta, min(100, count - k), rng, parts=True) for k in range(0, count, 100)]
    return np.concatenate([z for z, _j in parts]), np.concatenate([j for _z, j in parts])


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
    if D is None:
        Zp, Jp = _runs(data, rates, effs, theta, N1, rng)
        sims += N1
        D, Z = _deriv(Zp, Jp), Zp.sum(1)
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
        th[free] -= np.clip(s, -cap, cap)
        th[:M] = np.maximum(th[:M], 0.05)                # rates stay positive

    if sims:                                             # phase 1's step
        step(theta, Z.mean(0) - z, FIRST_GAIN)
    gain = FIRST_GAIN
    for k in range(SUBPHASES):
        nmin = math.ceil(2.52 ** (k + 1) * (7 + p))       # RSiena's n2start = 2.52 (p + 7), times 2.52 per subphase
        total, prev, cross = np.zeros(p), None, np.zeros(p)
        for it in range(nmin + 200):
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
    Zp, Jp = _runs(data, rates, effs, theta, n3, rng)
    sims += n3
    eff = np.arange(p - len(effs), p)
    for _ in range(3):        # nearly collinear effects leave the s.e. noisy: up to 4 times the runs
        if _se_noise(Zp, Jp, free, eff) <= 0.15:
            break
        Zm, Jm = _runs(data, rates, effs, theta, n3, rng)
        Zp, Jp, sims = np.concatenate([Zp, Zm]), np.concatenate([Jp, Jm]), sims + n3
    Z = Zp.sum(1)
    sd = Z.std(0)
    dev = Z.mean(0) - z
    t = np.where(sd > 0, dev / np.where(sd > 0, sd, 1), 0.0)
    D = _deriv(Zp, Jp)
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
    if df % 2 == 0:
        return math.exp(-h) * sum(h ** i / math.factorial(i) for i in range(df // 2))
    return math.erfc(math.sqrt(h)) + math.exp(-h) * sum(h ** (i - 0.5) / math.gamma(i + 0.5)
                                                         for i in range(1, (df + 1) // 2))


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
    obs = None

    def __init__(self, name, waves):
        self.name = name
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
            w[np.isnan(w)] = vals[counts.argmax()]
            self.waves.append(w)
        self.seen = [x.astype(float) for x in seen]
        self.obs = [(seen[m] & seen[m + 1]).astype(float) for m in range(len(waves) - 1)]

    def sim(self, a, b):
        """Centered similarity 1 - |a - b| / range - its mean (a, b centered or raw alike)."""
        return 1 - np.abs(a - b) / self.r - self.sbar


class Data:
    """The waves (n x n 0/1 matrices, actors in a fixed order) and wave 1's values; waves(name)
    gives a node field's values in each wave (for a behaviour). Per period (None: nothing of the
    kind): obs, tie variables observed at both ends (n x n 0/1); fixed, ties structurally fixed
    (bool); post, (where, values) of ties fixed only at the end; act0, actors present at the
    start; events, (time in the period, actor, joins) of actors joining or leaving within it."""
    beh = obs = fixed = post = act0 = events = python_only = None

    def __init__(self, names, Y, values, edges, labels, waves=None):
        self.names, self.Y, self.n = names, Y, len(names)
        self._values, self._edges, self.labels, self._waves = values, edges, labels, waves

    def constrain(self, Y, spells=None, codes=None):
        """Sets the waves from Y (n x n each; NaN: missing) and the per-period constraints, from
        actors' presence ({actor: [(a, b), ...]}, closed intervals in waves from 0, as RSiena's
        sienaCompositionChange; others are always there) and structural codes per wave (n x n,
        RSiena's: 10 a structural zero, 11 a structural one; or None)."""
        n, W = self.n, len(Y)
        Y = [np.array(y, float) for y in Y]
        off = ~np.eye(n, dtype=bool)
        if spells:
            ivs = [spells.get(i, [(0, W - 1)]) for i in range(n)]
            pres = np.array([[any(a <= w <= b for a, b in iv) for iv in ivs] for w in range(W)])
            for w in range(W):       # Huisman & Snijders: 0 before joining, a leaver's ties carried forward
                both = pres[w][:, None] & pres[w][None, :]
                Y[w] = np.where(both, Y[w], Y[w - 1] if w else 0.0)
            self.act0 = [np.array([any(a <= m < b for a, b in iv) for iv in ivs]) for m in range(W - 1)]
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
        self.Y = Y
        self.Yend = [np.where(st[m], Y[m], Y[m + 1]) if st[m] is not None else Y[m + 1] for m in range(W - 1)]
        if any(x.any() for x in miss):
            self.obs = [(~(miss[m] | miss[m + 1])).astype(float) for m in range(W - 1)]
        if any(x is not None for x in st):
            self.fixed = st[:-1]
            self.post = [None if st[m + 1] is None else
                         (st[m + 1] & ~(st[m] if st[m] is not None else False), Y[m + 1]) for m in range(W - 1)]

    def behaviour(self, x):
        name = str(x)
        if self._waves is None:
            raise GuessError("Behaviour(...) needs waves=[...] as saved states (each holds that wave's values)")
        out = []
        for label, vals in zip(self.labels, self._waves(name)):
            try:
                w = np.array([np.nan if a is None else float(a) for a in vals])
            except (TypeError, ValueError):
                raise GuessError(f"Behaviour({name}) needs a numeric field") from None
            if (w[~np.isnan(w)] != np.round(w[~np.isnan(w)])).any():
                raise GuessError(f"Behaviour({name}) needs integer values (an ordinal scale such as 1 to 5)")
            out.append(w)
        return Behaviour(name, out)

    def covariate(self, x, numeric=True):
        name = str(x)
        vals = self._values(name)
        if not numeric:
            return vals, name
        try:
            v = np.array([np.nan if a is None else float(a) for a in vals])
        except (TypeError, ValueError):
            raise GuessError(f"{name} should be a numeric field (sameX takes any field)") from None
        if np.isnan(v).all():
            raise GuessError(f"{name} has no values")
        v[np.isnan(v)] = np.nanmean(v)                   # a missing value counts as the mean (centered: 0)
        return v, name

    def dyadic(self, x):
        if isinstance(x, (Ref, str)):
            return self._edges(str(x))
        W = np.asarray(x, float)
        if W.shape != (self.n, self.n):
            raise GuessError(f"X(...) takes an edge field or an {self.n} x {self.n} matrix")
        return W


GOF_STATS = ("indegree", "outdegree", "distance", "triads", "behaviour")


def auxiliary(X, zr, kinds, levels=None):
    """saomGOF's auxiliary statistics of networks X (B, n, n) and raw behaviours zr (B, n), as
    RSiena's sienaGOF functions count them: {kind: (B, k)}: the cumulative degree distributions
    (actors with degree <= 0, ..., 8), ordered pairs at distance <= 1, ..., 5 and unreachable,
    the triad census (16 types), and actors with the behaviour at or below each level."""
    from .ergm import distances
    from .structure import census_of_arcs
    out = {}
    for kind in kinds:
        if kind in ("indegree", "outdegree"):
            out[kind] = (X.sum(1 if kind == "indegree" else 2)[:, :, None] <= np.arange(9)).sum(1)
        elif kind == "distance":
            c = [list(distances(A)) + [0] * 6 for A in X]       # [unreachable, at 1, at 2, ...]
            out[kind] = np.array([list(np.cumsum(d[1:6])) + [d[0]] for d in c])
        elif kind == "triads":
            out[kind] = np.array([list(census_of_arcs(X.shape[1], np.argwhere(A > 0)).values()) for A in X])
        else:
            out[kind] = (zr[:, :, None] <= levels).sum(1)
    return out


def jaccard(A, B):
    both = (A * B).sum()
    return both / max(both + (A * (1 - B)).sum() + ((1 - A) * B).sum(), 1)


class SaomFit:
    """A SAOM fit: .coef, .se, .tratio (convergence t-ratios), .maxratio (overall maximum
    convergence ratio), .converged, .table; print it for RSiena's summary."""

    def __init__(self, title, keys, labels, kinds, theta, cov, fixed, tratio, maxratio, notes, M):
        self.title, self.keys, self.labels, self.kinds, self.notes, self.M = title, keys, labels, kinds, notes, M
        self.theta, self.cov, self.fixed = theta, cov, fixed
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
        self.coef = dict(zip(keys, map(float, theta)))
        self.se = {k: None if f else float(e) for k, e, f in zip(keys, se, fixed)}
        self.tratio = dict(zip(keys, map(float, tratio)))
        self.maxratio, self.converged = maxratio, maxratio <= 0.25
        self.table = [{"effect": k, "estimate": round(float(t), 4), "std.error": None if f else round(float(e), 4),
                       "t-ratio": round(float(r), 4)} for k, t, e, f, r in zip(keys, theta, se, fixed, tratio)]

    def __repr__(self):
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
        return "\n".join(lines + ([""] + self.notes if self.notes else []))


def install(session):
    from .ergm import engine_used, use_engine
    def read_waves(waves, missing=None, structural=None):
        g = session.graph
        spells = {}
        if waves is None:
            # makeFromWaves: wave k is the spell [start + k, start + k + 1) of each edge's range
            spans = [iv for e in g._edges_list() for iv in g.ranges.get(e, [])]
            if not spans:
                raise GuessError("saom needs waves=[...] (saved states in time order), or a graph from makeFromWaves")
            nodes = g._nodes_list()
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
        else:
            if isinstance(waves, str) or len(waves) < 2:
                raise GuessError('saom needs at least two waves, e.g. waves=["w1", "w2", "w3"] (saved states)')
            snaps = [g.state_lookup(w) for w in waves]
            shown = [{v._name: v for v in sn.shown_nodes()} for sn in snaps]
            byname = {nm: v for sh in shown[::-1] for nm, v in sh.items()}
            names = sorted(byname, key=lambda nm: byname[nm]._id)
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
        if len(names) < 3:
            raise GuessError("saom needs at least 3 actors")
        n = len(names)
        idx = {nm: k for k, nm in enumerate(names)}
        Y = []
        for es in lists:
            A = np.zeros((n, n))
            for e in es:
                if not e._directed:
                    raise GuessError("saom models directed ties (these waves have undirected edges)")
                a, b = idx.get(e._n1._name), idx.get(e._n2._name)
                if a is not None and b is not None and a != b:
                    A[a, b] = 1
            Y.append(A)

        def per_wave(x, what):
            if x is None:
                return [None] * len(Y)
            if isinstance(x, (str, Ref)) and str(x) in session.ns:
                x = session.ns[str(x)]
            xs = [x] * len(Y) if what == "structural" and _square(x, n) else list(x)
            if len(xs) != len(Y):
                raise GuessError(f"saom: {what}= takes one entry per wave ({len(Y)})")
            return xs
        for w, m in enumerate(per_wave(missing, "missing")):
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
        codes = per_wave(structural, "structural")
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
        data.constrain(Y, spells, codes)
        return data

    @takes_formula(formula="saom")
    def saom(formula, waves=None, seed=0, start=None, phase3=1000, engine="auto", missing=None, structural=None):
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
        outdeg, effFrom(v)); egoX(z), altX(z) and simX(z) on the network then
        follow z as it changes, so selection and influence are estimated
        together (Steglich, Snijders & Pearson 2010). Prints the rate per
        period, each effect's estimate, standard error and convergence
        t-ratio, and the overall maximum convergence ratio (above 0.25: not
        converged; run again with start=). The rate is a parameter
        (unconditional estimation, RSiena's cond=FALSE). rate(outRate) and
        rate(inRate) let actors' rates follow their degrees. Real panels:
        an actor missing from some waves (saved states without it, or
        makeFromWaves node spells) joins or leaves (Huisman & Snijders
        2003): no ties before joining, its ties kept as they were after
        leaving, and while absent it neither acts nor gets ties; missing=
        marks ties nobody reported and structural= ties that can't change.
        Missing ties and behaviour values (None) are imputed and left out
        of the moment equations, as RSiena does.

        Arguments:
            formula  the effects joined by +, e.g. outdegree + recip +
                     transTrip + simX(smoke); include outdegree; and
                     Behaviour(z, linear + quad + ...) for a behaviour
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
                     (wave 1: none, then the last observed value)
            structural  an n x n matrix in the waves' actor order, or one
                     per wave, with RSiena's codes: 10 a tie that can't
                     exist, 11 one that can't end (others free)

        Example: s = saom(outdegree + recip + transTrip + cycle3, waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + rate(outRate), waves=["w1", "w2", "w3"], missing=[None, ["Ann"], None])"""
        t_start = time.time()
        if int(phase3) < 10:
            raise GuessError("saom: phase3= needs at least 10 simulations (RSiena uses 1000)")
        model = as_formula(formula)
        data = read_waves(waves, missing, structural)
        rates, effs = effects(model, data)
        M, n, bh = len(data.Y) - 1, data.n, data.beh
        notes = []
        for m in range(M):
            dist = int(np.abs(data.Y[m + 1] - data.Y[m]).sum())
            if dist == 0:
                raise GuessError(f"saom: {data.labels[m]} and {data.labels[m + 1]} are the same network (no change to model)")
            jac = jaccard(data.Y[m], data.Y[m + 1])
            if jac < 0.3:
                notes.append(f"warning: {data.labels[m]} -> {data.labels[m + 1]} has a low Jaccard index "
                             f"({jac:.2f}; RSiena asks for 0.3 or more): estimates may be unstable")
            if bh and (bh.waves[m + 1] == bh.waves[m]).all():
                raise GuessError(f"saom: {bh.name} doesn't change between {data.labels[m]} and {data.labels[m + 1]}")
        R = _nrates(data)
        data.zp = np.array([_stats(data, rates, effs, m, data.Yend[m][None], bh.waves[m + 1][None] if bh else None)[0]
                            for m in range(M)])            # the targets, per period
        data.z = data.zp.sum(0)
        p = R + len(rates) + len(effs)
        fixed = np.array([False] * (R + len(rates)) + [e.fixed is not None for e in effs])
        rng = np.random.default_rng(seed)
        keys = ([f"rate {m + 1}" for m in range(M)] + ([f"rate {bh.name} {m + 1}" for m in range(M)] if bh else [])
                + [k for k, _l, _v in rates] + [e.key for e in effs])
        D = None
        if start is not None:
            if not isinstance(start, SaomFit) or start.keys != keys:
                raise GuessError("start= takes an earlier saom fit of the same model and waves")
            theta, D = start.theta.copy(), start.D
        else:
            theta = np.zeros(p)
            theta[:R] = [max(data.z[m] / n, 0.5) for m in range(R)]
            dens = np.mean([Y.sum() / (n * (n - 1)) for Y in data.Y])
            for k, e in enumerate(effs):
                if e.key == "outdegree":
                    theta[R + len(rates) + k] = 0.5 * math.log(dens / (1 - dens))
        for k, e in enumerate(effs):
            if e.fixed is not None:
                theta[R + len(rates) + k] = e.fixed
        ph3 = {}
        with use_engine(engine):
            theta, cov, D, t, overall, sims = estimate(data, rates, effs, theta, ~fixed, rng, D, int(phase3), ph3)
            used = engine_used()
        tested = [R + len(rates) + k for k, e in enumerate(effs) if e.tested]
        tests = []
        for idx in [[k] for k in tested] + ([tested] if len(tested) > 1 else []):
            try:
                chi, df, pv, z = score_test(D, ph3["S"], ph3["dev"], ~fixed, idx)
            except np.linalg.LinAlgError:
                raise GuessError("saom: the score test's covariance is singular (a tested effect may be "
                                 "collinear with the model's)") from None
            tests.append({"effect": keys[idx[0]] if len(idx) == 1 else "joint", "chi-squared": round(chi, 4),
                          "df": df, "p": round(pv, 4), "z": None if z is None else round(z, 4)})
        if tests:
            notes.append("Score-type tests (Schweinberger 2012) of the effects held at their test value:")
            notes += [f"  {r['effect']}: chi-squared = {r['chi-squared']:.2f}, df = {r['df']}, p = {r['p']:.4f}"
                      + ("" if r["z"] is None else f"; one-sided z = {r['z']:.2f}") for r in tests]
        if len(ph3["Zp"]) > int(phase3):
            notes.append(f"Phase 3 ran {len(ph3['Zp'])} simulations, not {int(phase3)}: the standard errors were noisy "
                         "(nearly collinear effects, such as an effect and its maintenance)")
        notes.append(f"{sims} simulations in {time.time() - t_start:.1f} s")
        labels = ([f"rate period {m + 1}" for m in range(M)] + ([f"{bh.name} rate period {m + 1}" for m in range(M)]
                  if bh else []) + [l for _k, l, _v in rates] + [e.label for e in effs])
        kinds = [""] * R + ["rate"] * len(rates) + [{"maintenance": "maint", "creation": "creat"}.get(e.kind, e.kind)
                                                     for e in effs]
        how = {"kernel": ", compiled sampler", "python": ", Python sampler"}.get(used, "")
        title = (f"SAOM (method of moments, unconditional{how}): {model}\n{n} actors, {M + 1} waves "
                 f"({', '.join(data.labels)}); seed {seed}")
        fit = SaomFit(title, keys, labels, kinds, theta, cov, fixed, t, overall, notes, R)
        fit.model, fit.D, fit.waves, fit.engine, fit.tests = model, D, waves, used, tests
        fit._sim, fit._ph3 = (data, rates, effs), (ph3["Zp"], ph3["Jp"])
        return fit

    def simulateSAOM(fit, seed=0, save=None, engine="auto"):
        """Simulates the changes between waves from a saom(...) fit: each
        period starts from its observed wave and runs the fitted ministeps,
        and the network it reaches is saved as a state (save + the wave's
        number: sim2, sim3, ...) for loadState, morph or ergmStats. The
        graph stays as it is; a Behaviour's field gets its simulated values
        in the saved states too. Prints, per period, how many ties (and
        behaviour steps) changed in the data and in the simulation.

        Arguments:
            fit     the result of saom(...)
            seed    random seed
            save    the start of the saved states' names (default "sim")
            engine  "auto", "python" or "kernel", as saom's

        Example: simulateSAOM(s, save="sim")"""
        if not isinstance(fit, SaomFit):
            raise GuessError("simulateSAOM takes a saom(...) fit")
        save = "sim" if save is None else str(save)
        data, rates, effs = fit._sim
        with use_engine(engine):
            _Z, _J, ends, zends = simulate(data, rates, effs, fit.theta, 1, np.random.default_rng(seed), keep=True)
        bh = data.beh
        g = session.graph
        save_state, load_state = session.ns["saveState"], session.ns["loadState"]
        names = []
        save_state("_saom_now")
        try:
            for m, X in enumerate(ends):
                if fit.waves is not None:
                    load_state(fit.waves[m])
                g.remove([e for e in g._edges_list()])
                for a, b in zip(*np.nonzero(X[0])):
                    if data.names[a] in g._nodes and data.names[b] in g._nodes:     # not an actor absent here
                        g.addEdge(g._nodes[data.names[a]], g._nodes[data.names[b]], True)
                said = ""
                if bh:
                    integer = g.node_schema[bh.name].type == "INTEGER"
                    for nm, z in zip(data.names, zends[m][0]):
                        setattr(g._nodes[nm], bh.name, int(z) if integer else float(z))
                    said = (f"; {bh.name}: {int(np.abs(bh.waves[m + 1] - bh.waves[m]).sum())} steps in the data, "
                            f"{int(np.abs(zends[m][0] - bh.waves[m]).sum())} in the simulation")
                names.append(f"{save}{m + 2}")
                save_state(names[-1])
                print(f"{data.labels[m]} -> {data.labels[m + 1]}: {int(np.abs(data.Y[m + 1] - data.Y[m]).sum())} "
                      f"ties changed in the data, {int(np.abs(X[0] - data.Y[m]).sum())} in the simulation{said} "
                      f"(saved as {names[-1]})")
        finally:
            load_state("_saom_now")
            g.states.pop("_saom_now", None)
        return names

    def table(rows):
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    @takes_formula(effects="saom")
    def saomTest(fit, effects=None, time=False):
        """Tests effects of a saom(...) fit. With effects, a Wald test
        that they are 0, as RSiena's Wald.RSiena and Multipar.RSiena: a
        row per effect (estimate / standard error, squared) and, for
        several, a joint row (chi-squared with as many degrees of freedom,
        from the fit's covariance of the estimates). Without, the
        score-type tests of the effects written test(...) in the model,
        which were held at 0 rather than estimated (Schweinberger 2012):
        a small p says the model needs that effect. With time=true, the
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
            data = fit._sim[0]
            if len(data.Y) < 3:
                raise GuessError("saomTest(time=true) needs three or more waves (two periods to compare)")
            idx = [k for k in range(len(fit.keys)) if fit.kinds[k] not in ("", "rate") and not fit.fixed[k]]
            try:
                got = time_test(*fit._ph3, data.zp, ~fit.fixed, idx)
            except np.linalg.LinAlgError:
                raise GuessError("saomTest: the time test's covariance is singular") from None
            rows = [{"effect": "joint" if k is None else fit.keys[k],
                     "period": None if m is None else m + 1, "chi-squared": round(chi, 4), "df": df,
                     "p": round(pv, 4), "z": None if z is None else round(z, 4)} for k, m, chi, df, pv, z in got]
            print(f"Time heterogeneity (Lospinoso et al. 2011), joint over {rows[-1]['df']} dummies: chi-squared = "
                  f"{rows[-1]['chi-squared']:.2f}, p = {rows[-1]['p']:.4f}")
            return table(rows)
        if effects is None:
            if not fit.tests:
                raise GuessError("this fit has no test(...) effects; for a Wald test name effects, "
                                 "e.g. saomTest(fit, transTrip + cycle3)")
            return table([dict(r) for r in fit.tests])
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
            rows.append({"effect": k, "estimate": round(float(fit.theta[i]), 4), "std.error": round(fit.se[k], 4),
                         "chi-squared": round(chi, 4), "df": df, "p": round(p, 4)})
        if len(idx) > 1:
            chi, df, p = wald(fit.theta, fit.cov, idx)
            rows.append({"effect": "joint", "estimate": None, "std.error": None, "chi-squared": round(chi, 4),
                         "df": df, "p": round(p, 4)})
        print(f"Wald test that {', '.join(keys)} {'is' if len(keys) == 1 else 'are'} 0: chi-squared = "
              f"{rows[-1]['chi-squared']:.2f}, df = {len(idx)}, p = {rows[-1]['p']:.4f}")
        return table(rows)

    def saomGOF(fit, stats=None, samples=1000, seed=0, chart=False, engine="auto"):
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
        actors they count (last wave). Returns the table.

        Arguments:
            fit      the result of saom(...)
            stats    which statistics: "indegree", "outdegree",
                     "distance", "triads", "behaviour", or a list
                     (default: all)
            samples  how many simulated panels
            seed     random seed
            chart    true also draws the simulated values as boxes and the
                     observed ones as a black line, a panel per statistic
            engine   "auto", "python" or "kernel", as saom's

        Example: saomGOF(s, chart=true)"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomGOF takes a saom(...) fit")
        data, rates, effs = fit._sim
        bh, M = data.beh, len(data.Y) - 1
        known = list(GOF_STATS[:4]) + (["behaviour"] if bh else [])
        kinds = known if stats is None else [stats] if isinstance(stats, str) else list(stats)
        for k in kinds:
            if k not in known:
                raise GuessError(f"saomGOF: no statistic {k!r} (choose from {', '.join(known)})")
        if int(samples) < 10:
            raise GuessError("saomGOF: samples= needs at least 10 simulations")
        levels = np.arange(bh.lo, bh.hi + 1) if bh else None
        obs = [auxiliary(data.Y[m + 1][None], bh.waves[m + 1][None] if bh else None, kinds, levels) for m in range(M)]
        obs = {k: sum(o[k] for o in obs)[0] for k in kinds}
        sims = {k: [] for k in kinds}
        rng = np.random.default_rng(seed)
        with use_engine(engine):
            for k0 in range(0, int(samples), 100):
                _Z, _J, ends, zends = simulate(data, rates, effs, fit.theta, min(100, int(samples) - k0), rng,
                                               keep=True, score=False)
                got = [auxiliary(ends[m], zends[m], kinds, levels) for m in range(M)]
                for k in kinds:
                    sims[k].append(sum(a[k] for a in got))
        from .ergm import TRIAD_TYPES, gof_row
        g = session.graph
        last = {"indegree": data.Y[-1].sum(0), "outdegree": data.Y[-1].sum(1), "behaviour": bh.waves[-1] if bh else None}
        rows, joint = [], {}
        for kind in kinds:
            S = np.concatenate(sims[kind]).astype(float)
            o = obs[kind].astype(float)
            labels = {"distance": [f"<={d}" for d in range(1, 6)] + ["inf"], "triads": TRIAD_TYPES,
                      "behaviour": [f"<={v:g}" for v in levels] if bh else None}.get(kind, [f"<={d}" for d in range(9)])
            P = np.linalg.pinv(np.cov(S.T))                  # pinv: constant columns (a census sums to n choose 3)
            mu = S.mean(0)
            dist = lambda x: np.einsum("...i,ij,...j->...", x - mu, P, x - mu)    # noqa: E731
            joint[kind] = float((dist(S) >= dist(o) - 1e-9).mean())
            panel = bh.name if kind == "behaviour" else kind
            for c, lab in enumerate(labels):
                for r in gof_row(f"{panel} {lab}", o[c], S[:, c]):
                    r["joint p"] = round(joint[kind], 3)
                    if kind in last and lab.startswith("<="):
                        r["_links"] = {"observed": [g._nodes[nm] for nm, v in zip(data.names, last[kind])
                                                    if v <= float(lab[2:]) and nm in g._nodes]}
                    rows.append(r)
        print(f"{len(rows)} statistics compared with {samples} simulated panels (summed over {M} "
              f"period{'s' if M > 1 else ''}); joint p (Mahalanobis distance): "
              + ", ".join(f"{bh.name if k == 'behaviour' else k} {p:.3f}" for k, p in joint.items()))
        if chart:
            session.ergm_helpers["gof_chart"](rows, "Goodness of fit")
        for r in rows:
            del r["_sims"]
        return table(rows)

    session.register_command("saom", saom)
    session.register_command("simulateSAOM", simulateSAOM)
    session.register_command("saomTest", saomTest)
    session.register_command("saomGOF", saomGOF)
    for name, doc in EFFECT_DOCS.items():
        t = Term(name)
        t.kind, t.__doc__ = "saom", doc
        setattr(saom, name, t)          # saom.recip, saom.egoX(smoke): effects written anywhere
