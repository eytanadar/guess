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
The compiled kernel runs them (ergmkernel.saom_ml); _mh here is Python's version.
method="bayes" (estimate_bayes) runs the same chains inside a Markov chain over the parameters."""
import math

import numpy as np

from .model import GuessError

# proposal probabilities: insert / delete a no-change step, permute, insert / delete a cancelling pair
MOVES = np.cumsum([0.1, 0.1, 0.4, 0.2, 0.2])
MULT, N1, LMAX = 5, 100, 20          # RSiena's mult; phase 1's draws; first maximum permutation length
BSTEPS = 5                           # method="bayes": random-walk steps of the effects per move of the chains


def ml_unsupported(data, rates, effs, method="ml"):
    """Why method="ml" (or "bayes") can't fit this model (a phrase), or None."""
    from .saom import Groups
    why = [(isinstance(data, Groups), "several groups"), (data.net2 is not None, "two networks"),
           (data.beh is not None, "a behaviour"), (data.mode1 is not None, "two-mode networks"),
           (data.obs is not None, "missing ties"), (data.fixed is not None or data.post is not None, "structural values"),
           (data.act0 is not None or data.events is not None, "actors joining or leaving"),
           (bool(rates), "rate effects"), (any(e.tested for e in effs), "test()")]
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


class Chains:
    """Each period's chain of ministeps (I, J), kept from draw to draw; it starts as the
    observed changes in random order. steps: proposals per draw (mult times the changes, as
    RSiena's); lmax: the longest permutation, adapted while estimating (2 to 40)."""

    def __init__(self, data, rng, mult):
        self.paths, self.steps = [], []
        for m in range(len(data.Y) - 1):
            ij = np.argwhere(data.Y[m] != data.Yend[m])[rng.permutation(int((data.Y[m] != data.Yend[m]).sum()))]
            self.paths.append((ij[:, 0].astype(np.int32), ij[:, 1].astype(np.int32)))
            self.steps.append(max(int(round(mult * len(ij))), 1))
        self.lmax = [LMAX] * len(self.paths)
        self.acc, self.tried = np.zeros(5), np.zeros(5)


def draw(data, effs, theta, ch, rng, adapt=False):
    """Moves every period's chain on by its proposals at theta (rates, then effects): the
    complete data's score (p,) and information (p, p), summed over the periods."""
    from . import ergmkernel
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    M, n = len(ch.paths), data.n
    beta = theta[M:]
    S, H = np.zeros(len(theta)), np.zeros((len(theta), len(theta)))
    ch.ll = 0.0
    why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(data, effs)
    for m, (I, J) in enumerate(ch.paths):
        lam = theta[m]
        got = None if why else ergmkernel.saom_ml(data, effs, beta, lam, data.Y[m], I, J, ch.steps[m], rng, ch.lmax[m])
        if got is not None:
            ENGINES_RUN.add("kernel")
            I, J, s, h, acc, tried, ll = got
        else:
            _python_sampler(why or "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)")
            I, J, acc, tried = _mh(effs, beta, lam, data.Y[m], I, J, ch.steps[m], rng, ch.lmax[m])
            lp, s, h = path_eval(effs, beta, data.Y[m], I, J, info=True)
            ll = float(lp.sum())
        ch.ll += ll
        ch.paths[m] = (I, J)
        ch.acc += acc
        ch.tried += tried
        if adapt and tried[2]:                        # RSiena's range of permutation lengths
            rate = acc[2] / tried[2]
            ch.lmax[m] = min(ch.lmax[m] + 1, 40) if rate > 0.5 else max(ch.lmax[m] - 1, 2) if rate < 0.2 else ch.lmax[m]
        S[m], H[m, m] = len(I) / lam - n, len(I) / lam ** 2
        S[M:] += s
        H[M:, M:] += h
    return S, H


def estimate_ml(data, effs, theta, free, rng, D=None, n3=1000, mult=MULT):
    """Robbins-Monro for the maximum likelihood estimate (Snijders, Koskinen & Schweinberger
    2010): phase 1 the observed information at the start, phase 2 the subphases (each update
    is gain times the information's inverse times one draw's score), phase 3 the standard
    errors (the observed information: the mean complete-data information less the scores'
    covariance) and the convergence t-ratios (the scores' mean over their s.d.). Returns
    theta, cov, the information, t-ratios, the overall maximum ratio, the draws and notes."""
    from .saom import FIRST_GAIN, SUBPHASES
    p, M = len(theta), len(data.Y) - 1
    theta = theta.copy()
    F = np.flatnonzero(free)
    ch, notes = Chains(data, rng, mult), []
    sims = 0
    for _ in range(20):                               # burn-in: from the shortest chains to typical ones
        draw(data, effs, theta, ch, rng, adapt=True)

    def info(Ss, Hs):
        I_ = np.mean(Hs, 0) - np.cov(np.asarray(Ss).T, bias=True).reshape(p, p)
        return I_[np.ix_(F, F)]

    if D is None:
        Ss, Hs = zip(*[draw(data, effs, theta, ch, rng, adapt=True) for _ in range(N1)])
        sims += N1
        Df = info(Ss, Hs)
        if np.linalg.eigvalsh(Df).min() <= 0:     # too noisy: the complete data's information instead
            Df = np.mean(Hs, 0)[np.ix_(F, F)]
    else:
        Df = D[np.ix_(F, F)]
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
            S, _H = draw(data, effs, theta, ch, rng, adapt=True)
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
    Ss, Hs = map(np.array, zip(*[draw(data, effs, theta, ch, rng) for _ in range(n3)]))
    sims += n3
    for _ in range(3):        # the information is a difference of two noisy matrices: up to 4 times the draws
        if np.linalg.eigvalsh(info(Ss, Hs)).min() > 0:
            break
        S2, H2 = map(np.array, zip(*[draw(data, effs, theta, ch, rng) for _ in range(n3)]))
        Ss, Hs, sims = np.concatenate([Ss, S2]), np.concatenate([Hs, H2]), sims + n3
    dev, sd = Ss.mean(0), Ss.std(0)
    t = np.where(sd > 0, dev / np.where(sd > 0, sd, 1), 0.0)
    I_ = info(Ss, Hs)
    cov, Ifull = np.zeros((p, p)), np.zeros((p, p))
    Ifull[np.ix_(F, F)] = I_
    try:
        if np.linalg.eigvalsh(I_).min() <= 0:
            raise np.linalg.LinAlgError
        cov[np.ix_(F, F)] = np.linalg.inv(I_)
        Sf = np.cov(Ss[:, F].T, bias=True).reshape(len(F), len(F))
        overall = float(math.sqrt(max(dev[F] @ np.linalg.solve(Sf, dev[F]), 0.0)))
    except np.linalg.LinAlgError:
        raise GuessError('saom(method="ml"): the observed information isn\'t positive definite (too few draws, '
                         "or an effect collinear with others); try a larger phase3= or mult=") from None
    if len(Ss) > n3:
        notes.append(f"Phase 3 ran {len(Ss)} draws, not {n3}: the observed information wasn't positive definite")
    ac = [float(np.corrcoef(Ss[:-1, k], Ss[1:, k])[0, 1]) for k in F if Ss[:, k].std() > 0]
    notes += [f"Metropolis-Hastings: {mult:g} x the observed changes = {', '.join(map(str, ch.steps))} proposals per "
             f"period and draw; acceptance {', '.join(f'{w} {a / max(t_, 1):.2f}' for w, a, t_ in zip(('insert no-change', 'delete no-change', 'permute', 'insert pair', 'delete pair'), ch.acc, ch.tried))}; "
             f"largest autocorrelation of the scores in phase 3 {max(ac, default=0):.2f}"
             + (" (above 0.4: raise mult=)" if max(ac, default=0) > 0.4 else "")]
    return theta, cov, Ifull, t, overall, sims, notes


def loglik(data, effs, beta, ch, rng):
    """The chains' log-probability of their choices at the effects' weights beta (the rates aside)."""
    from . import ergmkernel
    from .ergm import ENGINE
    why = 'engine="python"' if ENGINE[0] == "python" else ergmkernel.saom_unsupported(data, effs)
    out = 0.0
    for m, (I, J) in enumerate(ch.paths):
        got = None if why else ergmkernel.saom_ml(data, effs, beta, 1.0, data.Y[m], I, J, 0, rng, 2)
        out += got[-1] if got is not None else float(path_eval(effs, beta, data.Y[m], I, J).sum()) if len(I) else 0.0
    return out


def estimate_bayes(data, effs, theta, free, rng, n3=1000, mult=MULT, prior=10.0):
    """Bayesian estimation (Koskinen & Snijders 2007; RSiena's sienaBayes for one group): a Markov
    chain over the parameters and the periods' chains of ministeps together. Each iteration moves
    the chains of ministeps (Metropolis-Hastings, as method="ml"), draws each period's rate from
    its posterior given its chain (flat prior: Gamma(ministeps + 1, n)), and the effects by a
    random-walk Metropolis steps (BSTEPS; normal prior, mean 0 and s.d. prior; proposals from the inverse
    complete-data information, scaled toward a quarter accepted during warm-up). Warm-up of
    max(200, n3 / 2) iterations, then n3 kept. Returns the posterior means, covariance, the
    draws (n3, p) and notes."""
    M, n, p = len(data.Y) - 1, data.n, len(theta)
    theta = theta.copy()
    ch = Chains(data, rng, mult)
    for _ in range(20):
        draw(data, effs, theta, ch, rng, adapt=True)
    F = [k for k in range(M, p) if free[k]]
    warm, keep, scale, acc, tried = max(200, n3 // 2), [], 2.38 / math.sqrt(max(len(F), 1)), 0, 0
    L = None
    for it in range(warm + n3):
        if it == warm:
            acc = tried = 0
        _S, H = draw(data, effs, theta, ch, rng, adapt=it < warm)
        for m, (I, _J) in enumerate(ch.paths):
            theta[m] = rng.gamma(len(I) + 1) / n
        if F:
            if L is None or (it < warm and it % 50 == 0):
                Hf = H[np.ix_(F, F)] + np.eye(len(F)) / prior ** 2
                try:
                    L = np.linalg.cholesky(np.linalg.inv(Hf))
                except np.linalg.LinAlgError:
                    L = np.diag(1 / np.sqrt(np.maximum(np.diag(Hf), 1e-6)))
            for _ in range(BSTEPS):     # cheap next to moving the chains: one replay of them each
                new = theta.copy()
                new[F] += scale * L @ rng.standard_normal(len(F))
                ll = loglik(data, effs, new[M:], ch, rng)
                tried += 1
                if math.log(rng.random()) < ll - ch.ll - 0.5 * ((new[F] ** 2).sum() - (theta[F] ** 2).sum()) / prior ** 2:
                    theta, ch.ll, acc = new, ll, acc + 1
                if it < warm and tried == 50:                # toward a quarter accepted
                    scale *= math.exp(acc / tried - 0.25)
                    acc = tried = 0
        if it >= warm:
            keep.append(theta.copy())
    draws = np.array(keep)
    ac = [float(np.corrcoef(draws[:-1, k], draws[1:, k])[0, 1]) for k in F if draws[:, k].std() > 0]
    notes = [f"Posterior from {n3} draws after {warm} warm-up iterations; prior N(0, {prior:g}^2) on the effects, flat on "
             f"the rates; effects' random-walk acceptance {acc / max(tried, 1):.2f}; largest autocorrelation of the "
             f"draws {max(ac, default=0):.2f}" + (" (high: run more, phase3=)" if max(ac, default=0) > 0.9 else "")]
    return draws.mean(0), np.cov(draws.T).reshape(p, p), draws, notes
