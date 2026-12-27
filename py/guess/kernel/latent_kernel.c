/* ergmm's latent space sampler in C: the Metropolis-within-Gibbs iterations of
   py/guess/ergmm.py's sample() (each node's position and random effects, the group move of
   coefficients, scale and random-effect shifts, then the Gibbs steps: the normal family's
   variance, random effect variances, the clusters or the positions' spread). Written from
   GUESS's Python sampler and the papers it cites, not from latentnet's code.

   Linked with ergm_kernel.c into one library (its kalloc / kfree / kexp). No persistent state:
   Python passes the chain's state in, latent_run runs `iters` iterations and writes it back,
   so the pilot tuning, time limit and interrupts stay in Python between calls. The random
   draws are this file's own (xoshiro256**), so a seed gives a different chain than Python's. */
#include <stdint.h>
#include <stddef.h>

#if defined(_MSC_VER)
#include <math.h>
#define EXPORT __declspec(dllexport)
#define LSQRT sqrt
#define LINF HUGE_VAL
#define MINSIZE
#elif defined(_WIN32)
#define EXPORT __declspec(dllexport)
#define LSQRT __builtin_sqrt
#define LINF __builtin_inf()
#else
#define EXPORT __attribute__((visibility("default")))
#define LSQRT __builtin_sqrt
#define LINF __builtin_inf()
#endif
#ifndef MINSIZE                 /* halves the .wasm's share of this file; no slower here */
#define MINSIZE __attribute__((minsize))
#endif

void *kalloc(size_t bytes);
void kfree(void *p);
double kexp(double x);

static const double LOGC[13] = {1.0, 1.0 / 3, 1.0 / 5, 1.0 / 7, 1.0 / 9, 1.0 / 11, 1.0 / 13, 1.0 / 15, 1.0 / 17,
                                1.0 / 19, 1.0 / 21, 1.0 / 23, 1.0 / 25};
/* log without libm: x = m 2^e, m in [sqrt(1/2), sqrt(2)), log m = 2 atanh((m-1)/(m+1)) */
static double llog(double x) {
    if (!(x > 0)) return x == 0 ? -LINF : (x - x) / 0.0;
    if (x == LINF) return x;
    union { double d; uint64_t u; } b = {x};
    int e = 0;
    if (x < 2.2250738585072014e-308) { b.d *= 18014398509481984.0; e = -54; }   /* subnormal: times 2^54 */
    e += (int)((b.u >> 52) & 0x7FF) - 1023;
    b.u = (b.u & 0x000FFFFFFFFFFFFFull) | 0x3FF0000000000000ull;
    double m = b.d;
    if (m > 1.4142135623730951) { m *= 0.5; e++; }
    double f = (m - 1) / (m + 1), s = f * f, t = 0;
    for (int k = 12; k >= 0; k--) t = t * s + LOGC[k];
    return 2 * f * t + e * 0.6931471805599453;
}
static double llog1p(double x) {
    double u = 1 + x;
    return u == 1 ? x : llog(u) * x / (u - 1);
}

typedef struct { uint64_t s[4]; } lrng_t;
static inline uint64_t lrotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t lnext(lrng_t *r) {
    uint64_t *s = r->s, out = lrotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = lrotl(s[3], 45);
    return out;
}
static inline double lunif(lrng_t *r) { return (double)(lnext(r) >> 11) * (1.0 / 9007199254740992.0); }
static double lnorm(lrng_t *r) {                       /* Marsaglia's polar method (one of the pair) */
    double u, v, s;
    do { u = 2 * lunif(r) - 1; v = 2 * lunif(r) - 1; s = u * u + v * v; } while (s >= 1 || s == 0);
    return u * LSQRT(-2 * llog(s) / s);
}
static double lgamma_draw(lrng_t *r, double a) {       /* Marsaglia & Tsang (2000) */
    if (a < 1) {
        double u = lunif(r);
        return lgamma_draw(r, a + 1) * kexp(llog(u > 0 ? u : 1e-300) / a);
    }
    double d = a - 1.0 / 3, c = 1 / LSQRT(9 * d);
    for (;;) {
        double x = lnorm(r), v = 1 + c * x;
        if (v <= 0) continue;
        v = v * v * v;
        double u = lunif(r);
        if (u < 1 - 0.0331 * x * x * x * x) return d * v;
        if (llog(u) < 0.5 * x * x + d * (1 - v + llog(v))) return d * v;
    }
}
/* a variance from its scaled inverse chi-squared posterior, as ergmm.py's _sinvchisq */
static double sinvchisq(lrng_t *r, double df, double scale, double m, double ss) {
    return (df * scale + ss) / (2 * lgamma_draw(r, 0.5 * (df + m)));
}

enum { BERNOULLI, BINOMIAL, POISSON, NORMAL };
enum { SENDER, RECEIVER, SOCIALITY };

typedef struct {
    int n, p, d, G, nre, kind[2], directed, family, gdim;
    const double *Y, *X, *pr;
    double par, lc;                                    /* binomial trials or the normal's variance; 0.5 log(2 pi par) */
} lm_t;

static inline double ll1(const lm_t *m, double eta, double y) {
    switch (m->family) {
    case NORMAL: { double r = y - eta; return -0.5 * r * r / m->par - m->lc; }
    case POISSON: return y * eta - kexp(eta);
    default: {
        double sp = (eta > 0 ? eta : 0) + llog1p(kexp(-(eta > 0 ? eta : -eta)));   /* log(1 + e^eta) */
        return y * eta - (m->family == BINOMIAL ? m->par : 1) * sp;
    }
    }
}

static inline double dist(const double *a, const double *b, int d) {
    double s = 0;
    for (int c = 0; c < d; c++) { double t = a[c] - b[c]; s += t * t; }
    return LSQRT(s);
}

/* eta (n x n, zero diagonal, symmetric when undirected) and each dyad's log-likelihood */
static void eta_ll(const lm_t *m, const double *b, const double *Z, const double *R, double *E, double *L) {
    int n = m->n;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            if (i == j || (!m->directed && j < i)) continue;
            size_t ij = (size_t)i * n + j;
            double e = 0;
            for (int k = 0; k < m->p; k++) e += b[k] * m->X[(size_t)k * n * n + ij];
            e -= dist(Z + (size_t)i * m->d, Z + (size_t)j * m->d, m->d);
            for (int c = 0; c < m->nre; c++) {
                const double *Rc = R + (size_t)c * n;
                e += m->kind[c] == SENDER ? Rc[i] : m->kind[c] == RECEIVER ? Rc[j] : Rc[i] + Rc[j];
            }
            E[ij] = e;
            L[ij] = ll1(m, e, m->Y[ij]);
            if (!m->directed) { E[(size_t)j * n + i] = e; L[(size_t)j * n + i] = L[ij]; }
        }
    for (int i = 0; i < n; i++) E[(size_t)i * n + i] = L[(size_t)i * n + i] = 0;
}

static double ll_sum(const lm_t *m, const double *L) {          /* over the dyads (upper triangle if undirected) */
    double s = 0;
    for (int i = 0; i < m->n; i++)
        for (int j = m->directed ? 0 : i + 1; j < m->n; j++)
            if (i != j) s += L[(size_t)i * m->n + j];
    return s;
}

static double z_prior(const lm_t *m, const double *Z, const int32_t *K, const double *mu, const double *var) {
    double s = 0;
    for (int i = 0; i < m->n; i++) {
        double q = 0;
        for (int c = 0; c < m->d; c++) { double t = Z[i * m->d + c] - mu[K[i] * m->d + c]; q += t * t; }
        s += q / var[K[i]];
    }
    return -0.5 * s;
}

/* spec: n, p, d, G, nre, kind0, kind1, directed, family.
   prior: beta mean (p), beta var (p), Z.var, Z.var.df, Z.mean.var, Z.pK, each effect's var and
   var.df, the normal's dispersion and dispersion.df.
   st (read and written): zd, red, family parameter, node accepts, node tries, group accepts,
   group tries, beta (p), Z (n d), R (nre n), Rv (nre), K (n), mu (Gc d), var (Gc), pK (Gc), and
   the group move's covariance Cholesky factor (gdim x gdim, read only).
   every = 0: hist gets each iteration's (beta, log rms |z|, mean effects); every > 0: draws
   gets beta, Z, K, mu, var, pK, lpY, the family parameter, R and Rv each `every` iterations.
   Returns 0, or -1 out of memory. */
MINSIZE EXPORT int latent_run(const int32_t *spec, const double *prior, const double *Y, const double *X, double *st,
                      int iters, int every, double *hist, double *draws, uint32_t seed_lo, uint32_t seed_hi) {
    lm_t M = {spec[0], spec[1], spec[2], spec[3], spec[4], {spec[5], spec[6]}, spec[7], spec[8], 0, Y, X, prior, st[2]};
    lm_t *m = &M;
    m->lc = 0.5 * llog(6.283185307179586 * m->par);
    int n = m->n, p = m->p, d = m->d, nre = m->nre, Gc = m->G > 1 ? m->G : 1, clusters = d && m->G > 1;
    int gdim = m->gdim = p + (d ? 1 : 0) + nre;
    double *beta = st + 7, *Z = beta + p, *R = Z + (size_t)n * d, *Rv = R + (size_t)nre * n, *Kd = Rv + nre,
           *mu = Kd + n, *var = mu + (size_t)Gc * d, *pK = var + Gc, *Lc = pK + Gc;
    const double *bmean = prior, *bvar = prior + p, *zp = prior + 2 * p, *rp = zp + 4, *dp = rp + 2 * nre;
    size_t nn = (size_t)n * n;
    double *buf = kalloc(sizeof(double) * (4 * nn + 6 * (size_t)n + 2 * (size_t)n * d + 2 * (size_t)nre * n
                                           + 2 * (size_t)gdim + p + d + 2 * (size_t)Gc + 2));
    int32_t *ib = kalloc(sizeof(int32_t) * (2 * (size_t)n + Gc + 1));
    if (!buf || !ib) { kfree(buf); kfree(ib); return -1; }
    double *E = buf, *L = E + nn, *E2 = L + nn, *L2 = E2 + nn, *row = L2 + nn, *col = row + n, *nrow = col + n,
           *ncol = nrow + n, *dn = ncol + n, *dold = dn + n, *Z2 = dold + n, *R2 = Z2 + (size_t)n * d,
           *u = R2 + (size_t)nre * n, *g = u + gdim, *b2 = g + gdim, *zi = b2 + p, *w = zi + d, *alpha = w + Gc;
    int32_t *K = ib, *perm = K + n, *cnt = perm + n;
    for (int i = 0; i < n; i++) K[i] = (int32_t)Kd[i];
    uint64_t seed = (uint64_t)seed_hi << 32 | seed_lo;
    lrng_t rg = {{seed ^ 0x9E3779B97F4A7C15ull, seed * 0xBF58476D1CE4E5B9ull + 1, 0x94D049BB133111EBull,
                  0x2545F4914F6CDD1Dull}}, *r = &rg;
    for (int x = 0; x < 16; x++) lnext(r);
    double zd = st[0], red = st[1], an = st[3], tn = st[4], ag = st[5], tg = st[6];
    eta_ll(m, beta, Z, R, E, L);
    double LLs = ll_sum(m, L);
    int drawn = 0;
    size_t W = (size_t)p + (size_t)n * d + n + (size_t)Gc * d + 2 * (size_t)Gc + 2 + (size_t)nre * n + nre;

    for (int it = 0; it < iters; it++) {
        /* each node's position and random effects, one Metropolis step, in a random order */
        for (int i = 0; i < n; i++) perm[i] = i;
        for (int i = n - 1; i > 0; i--) {
            int j = (int)(lunif(r) * (i + 1)), t = perm[i];
            perm[i] = perm[j]; perm[j] = t;
        }
        for (int q = 0; q < n; q++) {
            int i = perm[q];
            double *Zi = Z + (size_t)i * d, ri[2] = {0, 0}, dr_row = 0, dr_col = 0;
            for (int c = 0; c < d; c++) zi[c] = Zi[c] + zd * lnorm(r);
            for (int c = 0; c < nre; c++) {
                ri[c] = R[(size_t)c * n + i] + red * lnorm(r);
                double dr = ri[c] - R[(size_t)c * n + i];
                if (m->kind[c] != RECEIVER) dr_row += dr;
                if (m->kind[c] != SENDER) dr_col += dr;
            }
            double new_ll = 0, old_ll = 0;
            for (int j = 0; j < n; j++) {
                if (j == i) continue;
                double dd = d ? dist(Z + (size_t)j * d, Zi, d) - dist(Z + (size_t)j * d, zi, d) : 0;
                row[j] = E[(size_t)i * n + j] + dd + dr_row;
                nrow[j] = ll1(m, row[j], Y[(size_t)i * n + j]);
                new_ll += nrow[j];
                old_ll += L[(size_t)i * n + j];
                if (m->directed) {
                    col[j] = E[(size_t)j * n + i] + dd + dr_col;
                    ncol[j] = ll1(m, col[j], Y[(size_t)j * n + i]);
                    new_ll += ncol[j];
                    old_ll += L[(size_t)j * n + i];
                }
            }
            double lp = new_ll - old_ll;
            if (d) {
                int k = K[i];
                double a = 0, b = 0;
                for (int c = 0; c < d; c++) {
                    double s1 = zi[c] - mu[k * d + c], s0 = Zi[c] - mu[k * d + c];
                    a += s1 * s1; b += s0 * s0;
                }
                lp += -0.5 * (a - b) / var[k];
            }
            for (int c = 0; c < nre; c++) {
                double o = R[(size_t)c * n + i];
                lp += -0.5 * (ri[c] * ri[c] - o * o) / Rv[c];
            }
            tn++;
            if (lp >= 0 || llog(lunif(r)) < lp) {
                an++;
                for (int c = 0; c < d; c++) Zi[c] = zi[c];
                for (int c = 0; c < nre; c++) R[(size_t)c * n + i] = ri[c];
                for (int j = 0; j < n; j++) {
                    if (j == i) continue;
                    E[(size_t)i * n + j] = row[j]; L[(size_t)i * n + j] = nrow[j];
                    if (m->directed) { E[(size_t)j * n + i] = col[j]; L[(size_t)j * n + i] = ncol[j]; }
                    else { E[(size_t)j * n + i] = row[j]; L[(size_t)j * n + i] = nrow[j]; }
                }
                LLs += new_ll - old_ll;
            }
        }
        /* the group move: coefficients, the positions' scale and the random effects' shifts together */
        for (int k = 0; k < gdim; k++) g[k] = lnorm(r);
        for (int k = 0; k < gdim; k++) {
            double s = 0;
            for (int l = 0; l <= k; l++) s += Lc[k * gdim + l] * g[l];
            u[k] = s;
        }
        for (int k = 0; k < p; k++) b2[k] = beta[k] + u[k];
        double s = d ? u[p] : 0, es = kexp(s);
        for (size_t k = 0; k < (size_t)n * d; k++) Z2[k] = Z[k] * es;
        for (int c = 0; c < nre; c++)
            for (int i = 0; i < n; i++) R2[(size_t)c * n + i] = R[(size_t)c * n + i] + u[p + (d ? 1 : 0) + c];
        eta_ll(m, b2, Z2, R2, E2, L2);
        double LL2 = ll_sum(m, L2), lp = LL2 - LLs + n * d * s;      /* n d s: the scaling's Jacobian */
        for (int k = 0; k < p; k++) {
            double a = b2[k] - bmean[k], b = beta[k] - bmean[k];
            lp += -0.5 * (a * a - b * b) / bvar[k];
        }
        if (d) lp += z_prior(m, Z2, K, mu, var) - z_prior(m, Z, K, mu, var);
        for (int c = 0; c < nre; c++)
            for (int i = 0; i < n; i++) {
                double a = R2[(size_t)c * n + i], b = R[(size_t)c * n + i];
                lp += -0.5 * (a * a - b * b) / Rv[c];
            }
        tg++;
        if (lp >= 0 || llog(lunif(r)) < lp) {
            ag++;
            for (int k = 0; k < p; k++) beta[k] = b2[k];
            for (size_t k = 0; k < (size_t)n * d; k++) Z[k] = Z2[k];
            for (size_t k = 0; k < (size_t)nre * n; k++) R[k] = R2[k];
            double *t = E; E = E2; E2 = t;
            t = L; L = L2; L2 = t;
            LLs = LL2;
        }
        /* Gibbs steps: the normal's variance, random effect variances, then the clusters (or the positions' spread) */
        if (m->family == NORMAL) {
            double ss = 0;
            for (int i = 0; i < n; i++)
                for (int j = m->directed ? 0 : i + 1; j < n; j++)
                    if (i != j) { double t = Y[(size_t)i * n + j] - E[(size_t)i * n + j]; ss += t * t; }
            double cntM = m->directed ? (double)n * (n - 1) : 0.5 * n * (n - 1);
            m->par = sinvchisq(r, dp[1], dp[0], cntM, ss);
            m->lc = 0.5 * llog(6.283185307179586 * m->par);
            for (int i = 0; i < n; i++)
                for (int j = 0; j < n; j++)
                    if (i != j) L[(size_t)i * n + j] = ll1(m, E[(size_t)i * n + j], Y[(size_t)i * n + j]);
            LLs = ll_sum(m, L);
        }
        for (int c = 0; c < nre; c++) {
            double ss = 0;
            for (int i = 0; i < n; i++) ss += R[(size_t)c * n + i] * R[(size_t)c * n + i];
            Rv[c] = sinvchisq(r, rp[2 * c + 1], rp[2 * c], n, ss);
        }
        if (clusters) {
            int G = m->G;
            for (int k = 0; k < G; k++) cnt[k] = 0;
            for (int i = 0; i < n; i++) {
                double top = -LINF, tot = 0;
                for (int k = 0; k < G; k++) {
                    double sq = 0;
                    for (int c = 0; c < d; c++) { double t = Z[i * d + c] - mu[k * d + c]; sq += t * t; }
                    w[k] = llog(pK[k]) - 0.5 * d * llog(var[k]) - sq / (2 * var[k]);
                    if (w[k] > top) top = w[k];
                }
                for (int k = 0; k < G; k++) { w[k] = kexp(w[k] - top); tot += w[k]; }
                double x = lunif(r) * tot, acc = 0;
                int k = 0;
                for (; k < G - 1; k++) { acc += w[k]; if (x < acc) break; }
                K[i] = k;
                cnt[k]++;
            }
            double tot = 0;
            for (int k = 0; k < G; k++) { alpha[k] = lgamma_draw(r, zp[3] + cnt[k]); tot += alpha[k]; }
            for (int k = 0; k < G; k++) pK[k] = alpha[k] / tot;
            for (int k = 0; k < G; k++) {
                double prec = cnt[k] / var[k] + 1 / zp[2], sd = LSQRT(1 / prec), ss = 0;
                for (int c = 0; c < d; c++) {
                    double sz = 0;
                    for (int i = 0; i < n; i++) if (K[i] == k) sz += Z[i * d + c];
                    mu[k * d + c] = sz / var[k] / prec + sd * lnorm(r);
                }
                for (int i = 0; i < n; i++)
                    if (K[i] == k)
                        for (int c = 0; c < d; c++) { double t = Z[i * d + c] - mu[k * d + c]; ss += t * t; }
                var[k] = sinvchisq(r, zp[1], zp[0], (double)cnt[k] * d, ss);
            }
        } else if (d) {
            double ss = 0;
            for (size_t k = 0; k < (size_t)n * d; k++) ss += Z[k] * Z[k];
            var[0] = sinvchisq(r, zp[1], zp[0], (double)n * d, ss);
        }
        if (!every) {
            double *h = hist + (size_t)it * gdim;
            for (int k = 0; k < p; k++) *h++ = beta[k];
            if (d) {
                double ss = 0;
                for (size_t k = 0; k < (size_t)n * d; k++) ss += Z[k] * Z[k];
                *h++ = 0.5 * llog(ss / n);
            }
            for (int c = 0; c < nre; c++) {
                double sr = 0;
                for (int i = 0; i < n; i++) sr += R[(size_t)c * n + i];
                *h++ = sr / n;
            }
        } else if ((it + 1) % every == 0) {
            double *o = draws + W * drawn++;
            for (int k = 0; k < p; k++) *o++ = beta[k];
            for (size_t k = 0; k < (size_t)n * d; k++) *o++ = Z[k];
            for (int i = 0; i < n; i++) *o++ = K[i];
            for (size_t k = 0; k < (size_t)Gc * d; k++) *o++ = mu[k];
            for (int k = 0; k < Gc; k++) *o++ = var[k];
            for (int k = 0; k < Gc; k++) *o++ = pK[k];
            *o++ = LLs;
            *o++ = m->par;
            for (size_t k = 0; k < (size_t)nre * n; k++) *o++ = R[k];
            for (int c = 0; c < nre; c++) *o++ = Rv[c];
        }
    }
    st[0] = zd; st[1] = red; st[2] = m->par; st[3] = an; st[4] = tn; st[5] = ag; st[6] = tg;
    for (int i = 0; i < n; i++) Kd[i] = K[i];
    kfree(buf);
    kfree(ib);
    return 0;
}
