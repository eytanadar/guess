"""Stochastic actor-oriented models for panel networks (RSiena's siena07): docs/SAOM_PLAN.md
steps 1-3. Between waves actors get chances to change one tie at a time, or to move their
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
rate(egoX(v)): actors with high v get more chances to change ties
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
    def __init__(self, X, z=None):
        self.X, self.ind, self.outd, self.z = X, X.sum(1), X.sum(2), z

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
                             lambda S: (S.X * b.sim(S.z[..., :, None], S.z[..., None, :])).sum(2), True, False),
                    "sameX": (f"same {label}", lambda R: (R.own(R.z) == R.z).astype(float),
                              lambda S: (S.X * (S.z[..., :, None] == S.z[..., None, :])).sum(2), True, False),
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
                    if it.name != "egoX" or len(it.args) != 1 or (data.beh and str(it.args[0]) == data.beh.name):
                        # shortcut: covariate rate effects only; degree-dependent rates come with step 4
                        raise GuessError(f"rate({it!r}): rate effects are rate(egoX(field)) of a covariate for now")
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


def statistics(effs, X0, X1, z0=None, z1=None):
    """(B, effects) statistics of networks X1 and behaviour z1 (centered) reached from X0 and
    z0: each actor's statistic summed; creation effects sum the weights of the ties created,
    maintenance effects minus those of the ties dropped (_weights). Network effects read the
    behaviour at the start (z0), behaviour effects the network at the start (X0)."""
    W, out = _Whole(X1, z0), []
    for e in effs:
        if e.beh is not None:
            out.append(e.beh(X0, X0.swapaxes(1, 2), z1[:, None, :], z1, np.arange(X0.shape[1])).sum(1))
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


def _period(data, effs, beta, gamma, lam, lz, m, B, rng, Jn, Jz, rec=None):
    """simulate's numpy ministeps of period m, one step for all runs at once: the networks and
    behaviours (raw) reached, and the opportunities (all, the behaviour's, the network's per
    actor); adds the score functions to the views Jn, Jz (network and behaviour effects; None:
    no scores). rec, a list (B = 1 only): appends each ministep as ("net", i, j), j = i for no
    change, or ("beh", i, step), step -1, 0 or 1 (saomviz.saomPath)."""
    n, bh = data.n, data.beh
    net = [e for e in effs if e.beh is None]
    bes = [e for e in effs if e.beh is not None]
    kinds = np.array([{"eval": 0, "creation": 1, "maintenance": 2}[e.kind] for e in net])[None, :, None]
    bb = np.arange(B)
    steps = np.array([-1.0, 0.0, 1.0])
    K = rng.poisson(lam.sum() + lz, B)
    T = max(int(K.max()), 1)
    acts, us = rng.choice(n, size=(B, T), p=lam / lam.sum()), rng.random((B, T))
    zr = None
    if bh:                                   # each opportunity is the behaviour's with probability lz / total
        isz, zacts = rng.random((B, T)) < lz / (lam.sum() + lz), rng.integers(n, size=(B, T))
        zr = np.repeat(bh.waves[m][None], B, 0)       # raw values: exact, so sameX and the bounds compare exactly
    X = np.repeat(data.Y[m][None], B, 0)
    ind, outd = X.sum(1), X.sum(2)
    Kact = np.zeros((B, n))
    for t in range(T):
        on = t < K
        onz = on & isz[:, t] if bh else None
        onn = on & ~onz if bh else on
        zc = zr - bh.mean if bh else None
        if onn.any():
            i = acts[:, t]
            Rw = _Row(X, i, ind, outd, zc)
            d = 1 - 2 * Rw.xi
            d[bb, i] = 0                             # j = i is "no change": every effect changes by 0
            E = np.stack([e.row(Rw) for e in net], 1) * d[:, None, :]
            if kinds.any():                          # creation counts when d = +1, maintenance when d = -1
                E = E * np.where(kinds == 0, 1, np.where(kinds == 1, d[:, None] > 0, d[:, None] < 0))
            U = np.einsum("bkn,k->bn", E, beta)
            P = np.exp(U - U.max(1, keepdims=True))
            c = P.cumsum(1)
            j = np.minimum((c < us[:, t, None] * c[:, -1:]).sum(1), n - 1)
            if Jn is not None:
                Jn += onn[:, None] * (E[bb, :, j] - np.einsum("bkn,bn->bk", E, P) / c[:, -1:])
            Kact[bb[onn], i[onn]] += 1
            if rec is not None and onn[0]:
                rec.append(("net", int(i[0]), int(j[0])))
            ch = onn & (j != i)
            if ch.any():
                b, ii, jj = bb[ch], i[ch], j[ch]
                s = 1 - 2 * X[b, ii, jj]
                X[b, ii, jj] += s
                outd[b, ii] += s
                ind[b, jj] += s
        if bh and onz.any():                         # a step down, none, or up, within the observed range
            i = zacts[:, t]
            xr, xc, zi = X[bb, i], X[bb, :, i], zc[bb, i]
            S = np.stack([np.stack([e.beh(xr, xc, zc, zi + d, i) for d in steps], 1) for e in bes], 1)
            E = S - S[:, :, 1:2]
            U = np.einsum("bkd,k->bd", E, gamma)
            to = zr[bb, i][:, None] + steps
            U = np.where((to >= bh.lo) & (to <= bh.hi), U, -np.inf)
            P = np.exp(U - U.max(1, keepdims=True))
            c = P.cumsum(1)
            j = np.minimum((c < us[:, t, None] * c[:, -1:]).sum(1), 2)
            if Jz is not None:
                Jz += onz[:, None] * (E[bb, :, j] - np.einsum("bkd,bd->bk", E, P) / c[:, -1:])
            zr[bb[onz], i[onz]] += steps[j[onz]]
            if rec is not None and onz[0]:
                rec.append(("beh", int(i[0]), int(steps[j[0]])))
    Kz = (isz & (np.arange(T)[None] < K[:, None])).sum(1) if bh else None
    return X, zr, K, Kz, Kact


def simulate(data, rates, effs, theta, B, rng, keep=False, score=True):
    """B runs of every period at theta, each from the observed wave: statistics Z and score
    functions J (B, parameters; zero unless score); keep: also the networks and behaviours
    (raw values) reached. theta: network rates, behaviour rates, rate effects, network
    effects, behaviour effects. The ministeps run in the compiled kernel when there is one
    (under ergm's engine= setting, as ergm.simulate), else in numpy (_period)."""
    from . import ergmkernel
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    M, n, q, bh = len(data.Y) - 1, data.n, len(rates), data.beh
    net = [e for e in effs if e.beh is None]
    R = _nrates(data)
    k0, k1 = R + q, R + q + len(net)             # network effects' parameters, then the behaviour's
    alpha = theta[R:k0]
    V = np.stack([v for _k, _l, v in rates], 1) if q else np.zeros((n, 0))
    Z, J = np.zeros((B, len(theta))), np.zeros((B, len(theta)))
    ends, zends = [], []
    why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(data, effs)
    for m in range(M):
        lam = theta[m] * np.exp(V @ alpha)
        lz = theta[M + m] * n if bh else 0.0
        got = None if why else ergmkernel.saom_period(data, effs, theta[k0:], lam, lz, B, data.Y[m],
                                                       bh.waves[m] if bh else None, score, rng)
        if got is not None:
            ENGINES_RUN.add("kernel")
            X, zr, C, Jk = got
            K, Kz, Kact = C[:, 0] + C[:, 1], C[:, 1], C[:, 2:]
            J[:, k0:] += Jk
        else:
            _python_sampler(why or "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)")
            X, zr, K, Kz, Kact = _period(data, effs, theta[k0:k1], theta[k1:], lam, lz, m, B, rng,
                                         J[:, k0:k1] if score else None, J[:, k1:] if score else None)
        Z[:, m] = np.abs(X - data.Y[m]).sum((1, 2))
        if bh:
            Z[:, M + m] = np.abs(zr - bh.waves[m]).sum(1)
            J[:, m] = (K - Kz - lam.sum()) / theta[m]
            J[:, M + m] = (Kz - lz) / theta[M + m]
        else:
            J[:, m] = (K - lam.sum()) / theta[m]
        if q:
            Z[:, R:k0] += np.abs(X - data.Y[m]).sum(2) @ V
            J[:, R:k0] += (Kact - lam) @ V
        Z[:, k0:] += statistics(effs, data.Y[m][None], X, *((bh.waves[m] - bh.mean, zr - bh.mean) if bh else ()))
        if keep:
            ends.append(X)
            zends.append(zr if bh else None)
    return (Z, J, ends, zends) if keep else (Z, J)


def _runs(data, rates, effs, theta, count, rng):
    """simulate in chunks of 100 runs (memory grows with runs x n x n)."""
    parts = [simulate(data, rates, effs, theta, min(100, count - k), rng) for k in range(0, count, 100)]
    return np.concatenate([z for z, _j in parts]), np.concatenate([j for _z, j in parts])


def _cov(A, B):
    return (A - A.mean(0)).T @ (B - B.mean(0)) / len(A)


def estimate(data, rates, effs, theta, free, rng, D=None, n3=1000, phase3=None):
    """Robbins-Monro method of moments (Snijders 2001): phase 1 the derivative matrix (score
    functions), phase 2 the subphases with shrinking gain, phase 3 standard errors and the
    convergence t-ratios. Returns theta, cov, D, t-ratios, the overall maximum ratio and the
    number of simulations; phase3, a dict, gets phase 3's covariance S and deviations dev."""
    z = data.z
    p, M = len(theta), _nrates(data)
    sims = 0
    theta = theta.copy()
    if D is None:
        Z, J = _runs(data, rates, effs, theta, N1, rng)
        sims += N1
        D = _cov(Z, J)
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
    Z, J = _runs(data, rates, effs, theta, n3, rng)
    sims += n3
    sd = Z.std(0)
    dev = Z.mean(0) - z
    t = np.where(sd > 0, dev / np.where(sd > 0, sd, 1), 0.0)
    D = _cov(Z, J)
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
        phase3.update(S=S, dev=dev)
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


class Behaviour:
    """A behaviour's raw values in each wave, its mean (of the waves' means), observed range
    and mean similarity (RSiena's centering, which its target statistics agree with)."""

    def __init__(self, name, waves):
        self.name, self.waves = name, waves
        self.mean = float(np.mean([w.mean() for w in waves]))
        self.lo, self.hi = min(w.min() for w in waves), max(w.max() for w in waves)
        self.r = self.hi - self.lo
        if self.r == 0:
            raise GuessError(f"Behaviour({name}): every actor has the same value in every wave")
        off = ~np.eye(len(waves[0]), dtype=bool)
        # the mean over the waves that start a period, as RSiena's avSim/totSim/simX targets show
        self.sbar = float(np.mean([(1 - np.abs(w[:, None] - w[None, :]) / self.r)[off].mean() for w in waves[:-1]]))

    def sim(self, a, b):
        """Centered similarity 1 - |a - b| / range - its mean (a, b centered or raw alike)."""
        return 1 - np.abs(a - b) / self.r - self.sbar


class Data:
    """The waves (n x n 0/1 matrices, actors in a fixed order) and wave 1's values; waves(name)
    gives a node field's values in each wave (for a behaviour)."""
    beh = None

    def __init__(self, names, Y, values, edges, labels, waves=None):
        self.names, self.Y, self.n = names, Y, len(names)
        self._values, self._edges, self.labels, self._waves = values, edges, labels, waves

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
            if np.isnan(w).any():
                # shortcut: complete behaviour data; missing values come with step 4 (SAOM_PLAN.md)
                raise GuessError(f"Behaviour({name}): some values are missing in {label}")
            if (w != np.round(w)).any():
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
        elif max(abs(t) for k, t in zip(self.keys, self.tratio.values())) > 0.1:
            lines.append("A convergence t-ratio is above 0.1 in absolute value: run again with saom(..., start=fit)")
        return "\n".join(lines + ([""] + self.notes if self.notes else []))


def install(session):
    from .ergm import engine_used, use_engine
    def read_waves(waves):
        g = session.graph
        if waves is None:
            # makeFromWaves: wave k is the spell [start + k, start + k + 1) of each edge's range
            spans = [iv for e in g._edges_list() for iv in g.ranges.get(e, [])]
            if not spans:
                raise GuessError("saom needs waves=[...] (saved states in time order), or a graph from makeFromWaves")
            nodes = g._nodes_list()
            t0, t1 = math.floor(min(a for a, _b in spans)), math.ceil(max(b for _a, b in spans))
            if any(n in g.ranges and not any(a <= t0 and b >= t1 for a, b in g.ranges[n]) for n in nodes):
                # shortcut: a fixed set of actors; composition change comes with step 4 (SAOM_PLAN.md)
                raise GuessError("saom: some actors are missing from some waves (composition change isn't supported yet)")
            names = [v._name for v in nodes]
            lists = [[e for e in g._edges_list() if any(a <= t < b for a, b in g.ranges.get(e, []))]
                     for t in range(t0, t1)]
            vals = {v._name: v._vals for v in nodes}
            labels = [f"wave {k + 1}" for k in range(len(lists))]
            first = lists[0]
        else:
            if isinstance(waves, str) or len(waves) < 2:
                raise GuessError('saom needs at least two waves, e.g. waves=["w1", "w2", "w3"] (saved states)')
            snaps = [g.state_lookup(w) for w in waves]
            sets = [{v._name for v in sn.shown_nodes()} for sn in snaps]
            if any(s != sets[0] for s in sets[1:]):
                raise GuessError("saom: the waves have different actors (composition change isn't supported yet)")
            names = sorted(sets[0], key=lambda nm: next(v._id for v in snaps[0].shown_nodes() if v._name == nm))
            lists = [sn.shown_edges() for sn in snaps]
            vals = {v._name: snaps[0].nodes[v] for v in snaps[0].shown_nodes()}
            labels = [str(w) for w in waves]
            first = [(e, snaps[0].edges[e]) for e in lists[0]]
        if len(names) < 3:
            raise GuessError("saom needs at least 3 actors")
        idx = {nm: k for k, nm in enumerate(names)}
        Y = []
        for es in lists:
            A = np.zeros((len(names), len(names)))
            for e in es:
                if not e._directed:
                    raise GuessError("saom models directed ties (these waves have undirected edges)")
                a, b = idx.get(e._n1._name), idx.get(e._n2._name)
                if a is not None and b is not None and a != b:
                    A[a, b] = 1
            Y.append(A)
        first = [(e, e._vals) for e in first] if waves is None else first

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
            W = np.zeros((len(names), len(names)))
            for e, ev in first:
                v = ev.get(name)
                if v is not None:
                    W[idx[e._n1._name], idx[e._n2._name]] = float(v)
            return W

        def wave_values(name):
            f = g.node_schema.get(name)
            if f is None:
                raise GuessError(f"no node field {name!r}")
            by = [{v._name: vs for v, vs in sn.nodes.items()} for sn in snaps]
            return [[b[nm].get(name, f.default) for nm in names] for b in by]
        data = Data(names, Y, values, edges, labels, None if waves is None else wave_values)
        return data

    @takes_formula(formula="saom")
    def saom(formula, waves=None, seed=0, start=None, phase3=1000, engine="auto"):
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
        (unconditional estimation, RSiena's cond=FALSE).

        Arguments:
            formula  the effects joined by +, e.g. outdegree + recip +
                     transTrip + simX(smoke); include outdegree; and
                     Behaviour(z, linear + quad + ...) for a behaviour
            waves    saved states in time order (the same actors in each,
                     directed ties); default: the graph from makeFromWaves
            seed     random seed
            start    an earlier fit of the same model: start from its
                     estimates and derivatives (RSiena's prevAns)
            phase3   simulations in phase 3 (standard errors, t-ratios)
            engine   the simulator: "auto" (default) the compiled one when
                     there is one here, else Python's; "python" always
                     Python's; "kernel" the compiled one or an error

        Example: s = saom(outdegree + recip + transTrip + cycle3, waves=["w1", "w2", "w3"])
                 saom(outdegree + recip + simX(drink) + Behaviour(drink, linear + quad + avSim), waves=["w1", "w2", "w3"])"""
        t_start = time.time()
        if int(phase3) < 10:
            raise GuessError("saom: phase3= needs at least 10 simulations (RSiena uses 1000)")
        model = as_formula(formula)
        data = read_waves(waves)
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
        zc = [w - bh.mean for w in bh.waves] if bh else None
        data.z = np.concatenate([[np.abs(data.Y[m + 1] - data.Y[m]).sum() for m in range(M)],
                                 [np.abs(bh.waves[m + 1] - bh.waves[m]).sum() for m in range(M)] if bh else [],
                                 [sum(np.abs(data.Y[m + 1] - data.Y[m]).sum(1) @ v for m in range(M))
                                  for _k, _l, v in rates],
                                 sum(statistics(effs, data.Y[m][None], data.Y[m + 1][None],
                                                *((zc[m], zc[m + 1][None]) if bh else ()))[0] for m in range(M))])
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
        fit._sim = (data, rates, effs)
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
    def saomTest(fit, effects=None):
        """Tests effects of a saom(...) fit. With effects, a Wald test
        that they are 0, as RSiena's Wald.RSiena and Multipar.RSiena: a
        row per effect (estimate / standard error, squared) and, for
        several, a joint row (chi-squared with as many degrees of freedom,
        from the fit's covariance of the estimates). Without, the
        score-type tests of the effects written test(...) in the model,
        which were held at 0 rather than estimated (Schweinberger 2012):
        a small p says the model needs that effect. Returns the table.

        Arguments:
            fit      the result of saom(...)
            effects  the effects to test: names as in the fit's table
                     (transTrip + cycle3, or ["transTrip", "drink: avSim"]);
                     default: the fit's test(...) effects

        Example: saomTest(s, transTrip + cycle3)"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomTest takes a saom(...) fit")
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
