"""Maximum likelihood estimation of SAOMs (RSiena's maxlike=TRUE; Snijders, Koskinen &
Schweinberger 2010): saom(..., method="ml"). Between two waves the unobserved changes are a
chain of ministeps (i, j) (actor i toggles its tie to j; j = i: no change) that leads from one
wave to the next. With the period's length integrated out, the chain's probability is
exp(-n lam) lam^R / R! times the product of the choice probabilities p_ij, so its score is
R / lam - n for the rate and, for the objective function's parameters, the sum over the
ministeps of the chosen change's statistics less their expectation (the method of moments'
score functions). The observed data's score is its expectation over the chains that connect
the waves; Metropolis-Hastings draws such chains, and Robbins-Monro solves "expected score =
0". Standard errors come from the observed information, the mean of the chains' information
less the covariance of their scores (Louis 1982).

The Metropolis-Hastings proposals (ours, after the paper's): insert a no-change ministep (i, i)
anywhere, or delete one; permute a stretch of 2 to lmax ministeps; insert two identical
ministeps (i, j) anywhere (they cancel), or delete such a pair. Each keeps the chain's ends.
With a behaviour the chain mixes network ministeps and behaviour ones (i, n + 1 + d), each kind
with its own rate (exp(-n (lam + lz)) lam^Rx lz^Rz / R!), its no-change steps and its cancelling
pairs (one step up and one down); a step out of the behaviour's range has probability 0. Actors'
rates may differ (rate(egoX(v)): lam_i, so lam^R becomes the product of the movers' lam_i), ties
fixed by structural values have probability 0, and tie variables or behaviour values missing at
a period's end are free there: a tenth of the proposals add one of their steps at the chain's
end or drop it from there. Groups have their own chains. The compiled kernel runs them
(ergmkernel.saom_ml); _mh here is Python's version, for one network without those.
method="bayes" (estimate_bayes) runs the same chains inside a Markov chain over the parameters,
with random effects across groups (Koskinen, Caimo & Lomi 2015)."""
import math

import numpy as np

from .model import GuessError, progress, progress_range, progress_span

# proposal probabilities: insert / delete a no-change step, permute, insert / delete a cancelling pair
MOVES = np.cumsum([0.1, 0.1, 0.4, 0.2, 0.2])
MULT, N1, LMAX = 5, 100, 20          # RSiena's mult; phase 1's draws; first maximum permutation length
BSTEPS = 5                           # method="bayes": random-walk steps of the effects per move of the chains


def ml_unsupported(data, rates, effs, method="ml"):
    """Why method="ml" (or "bayes") can't fit this model (a phrase), or None."""
    from .saom import Groups
    ds = [d for d, _r, _e in data.parts] if isinstance(data, Groups) else [data]
    why = [(any(d.net2 is not None or len(getattr(d, "nets", ())) for d in ds), "several networks"),
           (any(len(getattr(d, "behs", ())) > 1 for d in ds), "several behaviours"),
           (any(d.beh is not None and d.beh.cont for d in ds), "a continuous behaviour"),
           (any(d.mode1 is not None for d in ds), "two-mode networks"),
           (any(any(map(len, d.events or [])) for d in ds), "actors joining or leaving within a period"),
           (any(isinstance(v, str) for _k, _l, v, _o in rates), "degree rate effects"),
           (any(e.tested for e in effs), "test()"),
           (any(d.changing for d in ds), "changing covariates"),
           (any(getattr(d, "maxdeg", None) is not None for d in ds), "maxDegree="),
           (any(e.term.name == "timeDummy" for e in effs), "timeDummy")]
    got = [w for bad, w in why if bad]
    return None if not got else f'method="{method}" doesn\'t handle {", ".join(got)} yet'


def _kinds(effs):
    return np.array([{"eval": 0, "creation": 1, "maintenance": 2}[e.kind] for e in effs])[None, :, None]


def path_eval(effs, beta, X, I, J, info=False):
    """Each ministep (I[r], J[r]) of a stretch starting at network X: its log-probability (L,),
    and with info the sum of its score functions (k,) and of the covariances of the effects'
    changes under its choice probabilities (k, k), the complete data's information."""
    from .saom import _Row
    L, n = len(I), len(X)
    I, J = np.asarray(I, int), np.asarray(J, int)
    T = np.zeros((L, n, n))
    nd = np.flatnonzero(I != J)
    T[nd, I[nd], J[nd]] = 1
    S = (X[None] + np.cumsum(T, 0) - T) % 2           # the network before each step
    b = np.arange(L)
    R = _Row(S, I, S.sum(1), S.sum(2))
    d = 1 - 2 * R.xi
    d[b, I] = 0
    E = np.stack([e.row(R) for e in effs], 1) * d[:, None, :]
    k = _kinds(effs)
    if k.any():
        E = E * np.where(k == 0, 1, np.where(k == 1, d[:, None] > 0, d[:, None] < 0))
    U = np.einsum("bkn,k->bn", E, beta)
    mx = U.max(1, keepdims=True)
    P = np.exp(U - mx)
    lse = mx[:, 0] + np.log(P.sum(1))
    lp = U[b, J] - lse
    if not info:
        return lp
    P /= P.sum(1, keepdims=True)
    m = np.einsum("bkn,bn->bk", E, P)
    H = np.einsum("bkn,bn,bln->kl", E, P, E) - m.T @ m
    return lp, (E[b, :, J] - m).sum(0), H


def _state(X0, I, J, a):
    X = X0.copy()
    nd = I[:a] != J[:a]
    np.add.at(X, (I[:a][nd], J[:a][nd]), 1)
    return X % 2


def _mh(effs, beta, lam, X0, I, J, steps, rng, lmax):
    """Python's Metropolis-Hastings over the chains from X0 (the same proposals as the kernel's):
    the new chain (I, J) and the accepted and tried proposals of each kind (5 + 5)."""
    n = len(X0)
    I, J = list(I), list(J)
    lp = list(path_eval(effs, beta, X0, I, J)) if I else []
    acc, tried = np.zeros(5), np.zeros(5)
    cnt = {}
    for a, b in zip(I, J):
        if a != b:
            cnt[a, b] = cnt.get((a, b), 0) + 1
    for _ in range(steps):
        R, u = len(I), rng.random()
        kind = int(np.searchsorted(MOVES, u, side="right"))
        tried[kind] += 1
        nd = [r for r in range(R) if I[r] != J[r]]
        D, N = R - len(nd), len(nd)
        if kind == 0:                                 # insert a no-change step
            i, a = int(rng.integers(n)), int(rng.integers(R + 1))
            new = path_eval(effs, beta, _state(np.asarray(X0), np.array(I), np.array(J), a), [i], [i])
            if math.log(rng.random()) < math.log(lam * n) + new[0] - math.log(D + 1):
                I.insert(a, i), J.insert(a, i), lp.insert(a, float(new[0]))
                acc[kind] += 1
        elif kind == 1:                               # delete one
            if not D:
                continue
            a = [r for r in range(R) if I[r] == J[r]][int(rng.integers(D))]
            if math.log(rng.random()) < math.log(D) - math.log(lam * n) - lp[a]:
                del I[a], J[a], lp[a]
                acc[kind] += 1
        elif kind == 2:                               # permute a stretch
            if R < 2:
                continue
            L = 2 + int(rng.integers(min(lmax, R) - 1))
            a = int(rng.integers(R - L + 1))
            order = rng.permutation(L)
            nI, nJ = [I[a + o] for o in order], [J[a + o] for o in order]
            new = path_eval(effs, beta, _state(np.asarray(X0), np.array(I), np.array(J), a), nI, nJ)
            if math.log(rng.random()) < new.sum() - sum(lp[a:a + L]):
                I[a:a + L], J[a:a + L], lp[a:a + L] = nI, nJ, list(new)
                acc[kind] += 1
        elif kind == 3:                               # insert a cancelling pair at a < b (of the new chain)
            i = int(rng.integers(n))
            j = int(rng.integers(n - 1))
            j += j >= i
            a, b = sorted(rng.choice(R + 2, 2, replace=False))
            mid = slice(a, b - 1)
            nI, nJ = [i] + I[mid] + [i], [j] + J[mid] + [j]
            new = path_eval(effs, beta, _state(np.asarray(X0), np.array(I), np.array(J), a), nI, nJ)
            c = cnt.get((i, j), 0) + 2
            if math.log(rng.random()) < (2 * math.log(lam) + math.log(n * (n - 1)) + new.sum() - sum(lp[mid])
                                         - math.log(N + 2) - math.log(c - 1)):
                I[mid], J[mid], lp[mid] = nI, nJ, list(new)
                cnt[i, j] = c
                acc[kind] += 1
        else:                                         # delete a cancelling pair
            if not N:
                continue
            r = nd[int(rng.integers(N))]
            c = cnt[I[r], J[r]]
            if c < 2:
                continue
            others = [s for s in nd if s != r and I[s] == I[r] and J[s] == J[r]]
            a, b = sorted((r, others[int(rng.integers(c - 1))]))
            new = path_eval(effs, beta, _state(np.asarray(X0), np.array(I), np.array(J), a), I[a + 1:b], J[a + 1:b]) \
                if b > a + 1 else np.zeros(0)
            if math.log(rng.random()) < (new.sum() - sum(lp[a:b + 1]) + math.log(N) + math.log(c - 1)
                                         - 2 * math.log(lam) - math.log(n * (n - 1))):
                cnt[I[r], J[r]] = c - 2
                I[a:b + 1], J[a:b + 1], lp[a:b + 1] = I[a + 1:b], J[a + 1:b], list(new)
                acc[kind] += 1
    return np.array(I, np.int32), np.array(J, np.int32), acc, tried


def _units(data, rates, effs):
    """[(data, rates, effs, its columns of theta)] per group (one without groups)."""
    from .saom import Groups, _nrates
    if isinstance(data, Groups):
        return [(d, r, e, c) for (d, r, e), c in zip(data.parts, data.cols)]
    return [(data, rates, effs, np.arange(_nrates(data) + len(rates) + len(effs)))]


def _rates(d, rates, th, m):
    """Period m's network rates per actor (n,), behaviour rates per actor (n, or None), the
    behaviour rate's column and the covariate rate effects [(column, values)], in a group's th."""
    from .saom import _nrates, _zrate
    R, act = _nrates(d), d.act0[m] if d.act0 else 1.0
    cov = [(R + h, v) for h, (_k, _l, v, _o) in enumerate(rates)]
    lam = th[m] * np.exp(sum((th[c] * v for c, v in cov), np.zeros(d.n))) * act
    zc = _zrate(d) + m if d.beh is not None else None
    return lam, None if zc is None else th[zc] * np.ones(d.n) * act, zc, cov


class Chains:
    """Each group's and period's chain of ministeps (I, J; J = n + 1 + d: a behaviour step by
    d), kept from draw to draw; it starts as the observed changes in random order. per: (group,
    period, the kernel's extra arguments); steps: proposals per draw (mult times the changes, as
    RSiena's); lmax: the longest permutation, adapted while estimating (2 to 40). Tie variables
    and behaviour values missing at a period's end (or structural there only) are free there;
    ties of actors absent for the period keep their start."""

    def __init__(self, data, rng, mult):
        self.per, self.paths, self.steps = [], [], []
        for u, (d, _r, _e, _c) in enumerate(_units(data, (), ())):
            n, bh = d.n, d.beh
            for m in range(len(d.Y) - 1):
                act = d.act0[m] if d.act0 else None
                diff = d.Y[m] != d.Yend[m]
                if act is not None:
                    diff &= act[:, None] & act[None, :]
                ij = np.argwhere(diff)
                free = np.zeros((n, n), bool)
                if d.obs:
                    free |= d.miss[m + 1]
                if d.post and d.post[m] is not None:
                    free |= d.post[m][0]
                if d.fixed and d.fixed[m] is not None:
                    free &= ~d.fixed[m]
                if act is not None:
                    free &= act[:, None] & act[None, :]
                fr = [tuple(x) for x in np.argwhere(free)]
                if bh is not None:
                    dz = (bh.waves[m + 1] - bh.waves[m]).astype(int) * (1 if act is None else act)
                    zs = [(i, n + 1 + int(np.sign(dz[i]))) for i in range(n) for _ in range(abs(dz[i]))]
                    ij = np.concatenate([ij, np.array(zs, int).reshape(-1, 2)])
                    if bh.obs:
                        fr += [(i, n + 2 * s) for i in np.flatnonzero(1 - bh.seen[m + 1]) for s in (0, 1)
                               if act is None or act[i]]
                ij = ij[rng.permutation(len(ij))]
                self.paths.append((ij[:, 0].astype(np.int32), ij[:, 1].astype(np.int32)))
                self.steps.append(max(int(round(mult * len(ij))), 1))
                self.per.append((u, m, dict(z0=None if bh is None else bh.waves[m],
                                            fixed=d.fixed[m] if d.fixed else None, act=act,
                                            free=np.array(fr, np.int32).reshape(-1, 2))))
        self.lmax = [LMAX] * len(self.paths)
        self.acc, self.tried = np.zeros(5), np.zeros(5)


def draw(data, effs, theta, ch, rng, adapt=False, rates=(), steps=None, gtheta=None, only=None):
    """Moves every chain on by its proposals at theta (rates, then effects): the complete data's
    score (p,) and information (p, p), summed over the groups and periods; ch.ll the chains'
    log-probability of their choices, ch.rll that of their rates (the Poisson counts of each
    actor's ministeps). steps=0: no moves, only the scores of the chains as they are. gtheta
    (groups, p): each group's own theta instead (random effects); only: just that group's chains.
    Per chain c, ch.llp[c] keeps its choices' log-probability and ch.cnt[c] its ministeps per
    actor (network) and behaviour ministeps; ch.hu[group] the effects' information."""
    from . import ergmkernel
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    S, H = np.zeros(len(theta)), np.zeros((len(theta), len(theta)))
    ch.ll = ch.rll = 0.0
    units = _units(data, rates, effs)
    if not hasattr(ch, "llp"):
        ch.llp, ch.cnt = [0.0] * len(ch.per), [None] * len(ch.per)
        ch.hu = [np.zeros((len(e), len(e))) for _d, _r, e, _c in units]
    for u in range(len(units)) if only is None else [only]:
        ch.hu[u][:] = 0
    for c, (u, m, kw) in enumerate(ch.per):
        if only is not None and u != only:
            continue
        d, r, e, cols = units[u]
        th, n = (theta if gtheta is None else gtheta[u])[cols], d.n
        I, J = ch.paths[c]
        lam, lz, zc, cov = _rates(d, r, th, m)
        beta = th[len(th) - len(e):]
        st = ch.steps[c] if steps is None else steps
        why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(d, e)
        got = None if why else ergmkernel.saom_ml(d, e, beta, lam, d.Y[m], I, J, st, rng, ch.lmax[c], lz=lz, **kw)
        if got is not None:
            ENGINES_RUN.add("kernel")
            I, J, s, h, acc, tried, ll = got
        else:
            if lz is not None or cov or len(kw["free"]) or kw["fixed"] is not None or kw["act"] is not None:
                raise GuessError(f"saom(method=\"ml\" or \"bayes\") with a behaviour, rate effects, missing or "
                                 f"structural values or absent actors needs the compiled sampler ({why})")
            _python_sampler(why or "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)")
            I, J, acc, tried = _mh(e, beta, th[m], d.Y[m], I, J, st, rng, ch.lmax[c])
            lp, s, h = path_eval(e, beta, d.Y[m], I, J, info=True)
            ll = float(lp.sum())
        ch.ll += ll
        ch.llp[c] = ll
        ch.hu[u] += h
        ch.paths[c] = (I, J)
        ch.acc += acc
        ch.tried += tried
        if adapt and tried[2]:                        # RSiena's range of permutation lengths
            rt = acc[2] / tried[2]
            ch.lmax[c] = min(ch.lmax[c] + 1, 40) if rt > 0.5 else max(ch.lmax[c] - 1, 2) if rt < 0.2 else ch.lmax[c]
        net = J < n
        Rx = np.bincount(I[net], minlength=n)
        ch.cnt[c] = (Rx, int((~net).sum()))
        S[cols[m]] += (Rx.sum() - lam.sum()) / th[m]
        H[cols[m], cols[m]] += Rx.sum() / th[m] ** 2
        ch.rll += float(Rx @ np.log(np.where(Rx > 0, lam, 1.0)) - lam.sum())
        for a, (ca, va) in enumerate(cov):
            S[cols[ca]] += Rx @ va - lam @ va
            H[cols[m], cols[ca]] = H[cols[ca], cols[m]] = H[cols[m], cols[ca]] + lam @ va / th[m]
            for cb, vb in cov[:a + 1]:
                H[cols[ca], cols[cb]] += lam @ (va * vb)
                if cb != ca:
                    H[cols[cb], cols[ca]] = H[cols[ca], cols[cb]]
        if lz is not None:
            Rz = int((~net).sum())
            S[cols[zc]] += (Rz - lz.sum()) / th[zc]
            H[cols[zc], cols[zc]] += Rz / th[zc] ** 2
            ch.rll += Rz * math.log(th[zc]) - float(lz.sum())
        bc = cols[len(th) - len(e):]
        S[bc] += s
        H[np.ix_(bc, bc)] += h
    return S, H


def estimate_ml(data, effs, theta, free, rng, D=None, n3=1000, mult=MULT, rates=()):
    """Robbins-Monro for the maximum likelihood estimate (Snijders, Koskinen & Schweinberger
    2010): phase 1 the observed information at the start, phase 2 the subphases (each update
    is gain times the information's inverse times one draw's score), phase 3 the standard
    errors (the observed information: the mean complete-data information less the scores'
    covariance) and the convergence t-ratios (the scores' mean over their s.d.). Returns
    theta, cov, the information, t-ratios, the overall maximum ratio, the draws and notes."""
    from .saom import FIRST_GAIN, SUBPHASES, _nrates
    p, M = len(theta), _nrates(data)
    theta = theta.copy()
    F = np.flatnonzero(free)
    ch, notes = Chains(data, rng, mult), []
    sims = 0
    for _ in range(20):                               # burn-in: from the shortest chains to typical ones
        draw(data, effs, theta, ch, rng, adapt=True, rates=rates)

    def info(Ss, Hs):
        I_ = np.mean(Hs, 0) - np.cov(np.asarray(Ss).T, bias=True).reshape(p, p)
        return I_[np.ix_(F, F)]

    if D is None or np.linalg.eigvalsh(D[np.ix_(F, F)]).min() <= 0:     # (start='s may have had no s.e.)
        Ss, Hs = zip(*[draw(data, effs, theta, ch, rng, adapt=True, rates=rates) for _ in range(N1)])
        sims += N1
        # the complete data's information: larger than the observed (smaller steps), but never noisy or
        # nearly singular at a poor start, where the observed one sent fits with a behaviour astray
        Df = np.mean(Hs, 0)[np.ix_(F, F)]
    else:
        Df = D[np.ix_(F, F)]
    expected = sims + sum(math.ceil(2.52 ** (k + 1) * (7 + p)) for k in range(SUBPHASES)) + n3   # for the ring
    try:
        Dinv = np.linalg.inv(Df)
    except np.linalg.LinAlgError:
        raise GuessError('saom(method="ml"): the information matrix is singular (an effect may be collinear '
                         "or constant in these data); drop or fix one") from None

    def step(th, S, gain):
        s = gain * Dinv @ S[F]
        cap = 1 + 0.5 * np.abs(th[F])
        th[F] += np.clip(s, -cap, cap)
        th[:M] = np.maximum(th[:M], 0.05)

    gain = FIRST_GAIN
    for k in range(SUBPHASES):
        nmin = math.ceil(2.52 ** (k + 1) * (7 + p))
        total, prev, cross = np.zeros(p), None, np.zeros(p)
        for it in range(nmin + 200):
            progress(sims, expected, f"phase 2, subphase {k + 1} of {SUBPHASES}")
            S, _H = draw(data, effs, theta, ch, rng, adapt=True, rates=rates)
            sims += 1
            if prev is not None:
                cross += S * prev
            prev = S
            step(theta, S, gain)
            total += theta
            if it + 1 >= nmin and (cross[F] < 0).all():
                break
        theta[F] = total[F] / (it + 1)
        gain /= 2
    ch.acc[:], ch.tried[:] = 0, 0
    with progress_span(min(1, sims / expected), 1):
        Ss, Hs = map(np.array, zip(*[draw(data, effs, theta, ch, rng, rates=rates)
                                     for _ in progress_range(n3, "phase 3 draws")]))
    sims += n3
    for _ in range(3):        # the information is a difference of two noisy matrices: up to 4 times the draws
        if np.linalg.eigvalsh(info(Ss, Hs)).min() > 0:
            break
        S2, H2 = map(np.array, zip(*[draw(data, effs, theta, ch, rng, rates=rates) for _ in range(n3)]))
        Ss, Hs, sims = np.concatenate([Ss, S2]), np.concatenate([Hs, H2]), sims + n3
    dev, sd = Ss.mean(0), Ss.std(0)
    t = np.where(sd > 0, dev / np.where(sd > 0, sd, 1), 0.0)
    I_ = info(Ss, Hs)
    cov, Ifull = np.zeros((p, p)), np.zeros((p, p))
    Ifull[np.ix_(F, F)] = I_
    if np.linalg.eigvalsh(I_).min() > 0:
        cov[np.ix_(F, F)] = np.linalg.inv(I_)
    else:                                             # as RSiena's NA standard errors
        cov[np.ix_(F, F)] = np.nan
        notes.append(f"No standard errors: the observed information wasn't positive definite after {len(Ss)} draws "
                     "(a difference of two noisy matrices); try a larger phase3= or mult=, or start= from this fit")
    try:
        Sf = np.cov(Ss[:, F].T, bias=True).reshape(len(F), len(F))
        overall = float(math.sqrt(max(dev[F] @ np.linalg.solve(Sf, dev[F]), 0.0)))
    except np.linalg.LinAlgError:
        raise GuessError('saom(method="ml"): the scores\' covariance is singular (an effect collinear with others, '
                         "or constant in these data); drop or fix one") from None
    if len(Ss) > n3 and not np.isnan(cov).any():
        notes.append(f"Phase 3 ran {len(Ss)} draws, not {n3}: the observed information wasn't positive definite")
    ac = [float(np.corrcoef(Ss[:-1, k], Ss[1:, k])[0, 1]) for k in F if Ss[:, k].std() > 0]
    notes += [f"Metropolis-Hastings: {mult:g} x the observed changes = "
             f"{', '.join(map(str, ch.steps)) if len(ch.steps) < 7 else f'{min(ch.steps)} to {max(ch.steps)}'} proposals per "
             f"period and draw; acceptance {', '.join(f'{w} {a / max(t_, 1):.2f}' for w, a, t_ in zip(('insert no-change', 'delete no-change', 'permute', 'insert pair', 'delete pair'), ch.acc, ch.tried))}; "
             f"largest autocorrelation of the scores in phase 3 {max(ac, default=0):.2f}"
             + (" (above 0.4: raise mult=)" if max(ac, default=0) > 0.4 else "")]
    return theta, cov, Ifull, t, overall, sims, notes


def _loglik(units, ch, rng, T, only=None, eff=True):
    """Per group (G,): the chains' log-probability of their choices at each group's theta T (G, p)
    (eff=False: ch.llp's, from the last draw) and of their rates (each actor's ministeps Poisson)."""
    from . import ergmkernel
    from .ergm import ENGINE
    out = np.zeros(len(units))
    for c, (u, m, kw) in enumerate(ch.per):
        if only is not None and u != only:
            continue
        d, r, e, cols = units[u]
        th = T[u][cols]
        I, J = ch.paths[c]
        lam, lz, zc, _cov = _rates(d, r, th, m)
        if eff:
            beta = th[len(th) - len(e):]
            why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(d, e)
            got = None if why else ergmkernel.saom_ml(d, e, beta, lam, d.Y[m], I, J, 0, rng, 2, lz=lz, **kw)
            out[u] += got[-1] if got is not None else float(path_eval(e, beta, d.Y[m], I, J).sum()) if len(I) else 0.0
        else:
            out[u] += ch.llp[c]
        Rx, Rz = ch.cnt[c]
        out[u] += float(Rx @ np.log(np.where(Rx > 0, lam, 1.0)) - lam.sum())
        if lz is not None:
            out[u] += Rz * math.log(th[zc]) - float(lz.sum())
    return out


def _wishart(rng, df, scale):
    """A draw from Wishart(df, scale) (integer df: a sum of df outer products)."""
    X = rng.multivariate_normal(np.zeros(len(scale)), scale, int(df))
    return X.T @ X


def estimate_bayes(data, effs, theta, free, rng, n3=1000, mult=MULT, prior=10.0, rates=(), random=(), sigma=0.1,
                   kappa=0.01):
    """Bayesian estimation (Koskinen & Snijders 2007; RSiena's sienaBayes, Koskinen, Caimo & Lomi
    2015): a Markov chain over the parameters and every group's and period's chain of ministeps
    together. Each iteration moves the chains of ministeps (Metropolis-Hastings, as method="ml"),
    draws each period's rates from their posterior given its chain (flat prior: Gamma(ministeps
    + 1, the actors' summed rate factors)), and the shared effects (rate effects too) by random-
    walk Metropolis steps (BSTEPS; normal priors: prior is the s.d., or a dict {key: s.d. or
    [mean, s.d.]} with 10 for the others; proposals from the inverse complete-data information,
    scaled toward a quarter accepted during warm-up). random: positions in theta of effects that
    vary by group (with groups): each group has its own value, normal with mean mu and covariance
    Sigma, which get the conjugate normal-inverse-Wishart prior of RSiena's manual (mu0 the
    prior's means, Sigma / kappa, df r + 2, Lambda0 = df x sigma x I) and are drawn by Gibbs steps;
    the groups' values by random-walk steps as the shared ones. Warm-up of max(200, n3 / 2)
    iterations, then n3 kept. Returns the posterior means, covariance, the draws (n3, p; mu for
    random effects), notes and, with random effects, (Sigma's s.d. draws (n3, r), the groups'
    draws (n3, G, r))."""
    from .saom import _nrates
    units = _units(data, rates, effs)
    G, p, R = len(units), len(theta), _nrates(data)
    theta = theta.copy()
    keys = [e.key for e in effs]
    m0, s0 = np.zeros(p), np.full(p, float(prior) if not isinstance(prior, dict) else 10.0)
    if isinstance(prior, dict):
        for k, v in prior.items():
            if k not in keys:
                raise GuessError(f"saom: prior= names {k!r}, not one of the model's effects ({', '.join(keys)})")
            v = [0.0, v] if not isinstance(v, (list, tuple)) else v
            m0[p - len(effs) + keys.index(k)], s0[p - len(effs) + keys.index(k)] = map(float, v)
    rnd = list(random)
    F = [k for k in range(R, p) if free[k] and k not in rnd]
    r = len(rnd)
    b = np.repeat(theta[None, rnd], G, 0)
    mu, Sig = theta[rnd].copy(), np.eye(r) * sigma
    df0, L0 = r + 2, (r + 2) * sigma * np.eye(r)
    loc = [k - (p - len(effs)) for k in rnd]          # the random effects' places in each group's effects

    def gth(th=None, g=None, bg=None):
        T = np.repeat((theta if th is None else th)[None], G, 0)
        if r:
            T[:, rnd] = b
            if g is not None:
                T[g, rnd] = bg
        return T

    lprior = lambda th: -0.5 * (((th[F] - m0[F]) / s0[F]) ** 2).sum()     # noqa: E731
    ch = Chains(data, rng, mult)
    for _ in range(20):
        draw(data, effs, theta, ch, rng, adapt=True, rates=rates, gtheta=gth())
    warm, keep, sds, bs = max(200, n3 // 2), [], [], []
    scale, acc, tried = 2.38 / math.sqrt(max(len(F), 1)), 0, 0
    rscale, racc, rtried = 2.38 / math.sqrt(max(r, 1)), 0, 0
    L = None
    for it in progress_range(warm + n3, "draws"):
        if it == warm:
            acc = tried = racc = rtried = 0
        _S, H = draw(data, effs, theta, ch, rng, adapt=it < warm, rates=rates, gtheta=gth())
        for c, (u, m, _kw) in enumerate(ch.per):
            d, rt, _e, cols = units[u]
            th = gth()[u][cols]
            lam, lz, zc, _cov = _rates(d, rt, th, m)
            Rx, Rz = ch.cnt[c]
            theta[cols[m]] = rng.gamma(Rx.sum() + 1) / (lam.sum() / th[m])
            if lz is not None:
                theta[cols[zc]] = rng.gamma(Rz + 1) / (lz.sum() / th[zc])
        cur = _loglik(units, ch, rng, gth(), eff=False)
        if F:
            if L is None or (it < warm and it % 50 == 0):
                Hf = H[np.ix_(F, F)] + np.diag(1 / s0[F] ** 2)
                try:
                    L = np.linalg.cholesky(np.linalg.inv(Hf))
                except np.linalg.LinAlgError:
                    L = np.diag(1 / np.sqrt(np.maximum(np.diag(Hf), 1e-6)))
            for _ in range(BSTEPS):     # cheap next to moving the chains: one replay of them each
                new = theta.copy()
                new[F] += scale * L @ rng.standard_normal(len(F))
                ll = _loglik(units, ch, rng, gth(new))
                tried += 1
                if math.log(rng.random()) < ll.sum() - cur.sum() + lprior(new) - lprior(theta):
                    theta, cur, acc = new, ll, acc + 1
                if it < warm and tried == 50:                # toward a quarter accepted
                    scale *= math.exp(acc / tried - 0.25)
                    acc = tried = 0
        if r:
            Si = np.linalg.inv(Sig)
            for g in range(G):
                Hg = ch.hu[g][np.ix_(loc, loc)] + Si
                try:
                    Lg = np.linalg.cholesky(np.linalg.inv(Hg))
                except np.linalg.LinAlgError:
                    Lg = np.diag(1 / np.sqrt(np.maximum(np.diag(Hg), 1e-6)))
                for _ in range(BSTEPS):
                    nb = b[g] + rscale * Lg @ rng.standard_normal(r)
                    ll = _loglik(units, ch, rng, gth(g=g, bg=nb), only=g)[g]
                    rtried += 1
                    q = lambda x: -0.5 * (x - mu) @ Si @ (x - mu)     # noqa: E731
                    if math.log(rng.random()) < ll - cur[g] + q(nb) - q(b[g]):
                        b[g], cur[g], racc = nb, ll, racc + 1
                    if it < warm and rtried == 50:
                        rscale *= math.exp(racc / rtried - 0.25)
                        racc = rtried = 0
            bbar = b.mean(0)                              # normal-inverse-Wishart (Gelman et al. 2014, 3.6)
            kn, dfn = kappa + G, df0 + G
            Ln = L0 + (b - bbar).T @ (b - bbar) + kappa * G / kn * np.outer(bbar - m0[rnd], bbar - m0[rnd])
            Sig = np.linalg.inv(_wishart(rng, dfn, np.linalg.inv(Ln)))
            mu = rng.multivariate_normal((kappa * m0[rnd] + G * bbar) / kn, Sig / kn)
            theta[rnd] = mu
        if it >= warm:
            keep.append(theta.copy())
            if r:
                sds.append(np.sqrt(np.diag(Sig)))
                bs.append(b.copy())
    draws = np.array(keep)
    ac = [float(np.corrcoef(draws[:-1, k], draws[1:, k])[0, 1]) for k in F + rnd if draws[:, k].std() > 0]
    pri = (f"N(0, {prior:g}^2)" if not isinstance(prior, dict) else "normal (prior=)") + " on the shared effects"
    notes = [f"Posterior from {n3} draws after {warm} warm-up iterations; prior {pri}, flat on the rates; "
             f"effects' random-walk acceptance {acc / max(tried, 1):.2f}"
             + (f", the groups' random effects' {racc / max(rtried, 1):.2f}" if r else "")
             + f"; largest autocorrelation of the draws {max(ac, default=0):.2f}"
             + (" (high: run more, phase3=)" if max(ac, default=0) > 0.9 else "")]
    extra = None
    if r:
        sds, bs = np.array(sds), np.array(bs)
        extra = (sds, bs)
        notes.append(f"Random effects over {G} groups (the mean is the estimate above; prior: mu | Sigma normal, Sigma "
                     f"inverse-Wishart, df {df0}, prior variance guess {sigma:g}, kappa {kappa:g}); between-group s.d.:")
        notes += [f"  {keys[k]}: s.d. {sds[:, a].mean():.4f}, 95% interval [{np.quantile(sds[:, a], 0.025):.4f}, "
                  f"{np.quantile(sds[:, a], 0.975):.4f}]" for a, k in enumerate(loc)]
    return draws.mean(0), np.cov(draws.T).reshape(p, p), draws, notes, extra
