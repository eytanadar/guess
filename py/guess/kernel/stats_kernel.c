/* Three numpy loops from the SAND parity work (docs/archive/SAND_PLAN.md), compiled:

   mb_lasso       varnets.mb_path's coordinate descent for Meinshausen & Bühlmann's neighbourhood
                  lasso at one lambda, on a stack of correlation matrices (StARS's subsamples)
   autologistic   autoreg._autologistic_draw's Gibbs sweeps, with the uniforms drawn in Python
                  (numpy's stream), so both routes make the same draws
   sbm_kl_pass    metrics.sbmClusters' Kernighan-Lin pass, each try scored from the pairs it
                  changes (equally good partitions, but ties may break differently from numpy)

   The first two follow their Python code step for step (the same sweeps, active sets and stopping
   rule); only sums run in another order. Linked with ergm_kernel.c into one library (its kalloc /
   kfree / kexp / klog); no persistent state. */
#include <stdint.h>
#include <stddef.h>

#if defined(_MSC_VER) || defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

void *kalloc(size_t bytes);
void kfree(void *p);
double kexp(double x);

/* One coordinate-descent pass over `rows` (all p when rows is NULL) of every regression in the
   stack: row k of B (k's coefficient in each variable's regression) becomes the soft-thresholded
   S[k] - S[k] B + B[k], with B[k][k] = 0. (S[k] B)[j] sums over column j's nonzeros only: their
   rows are listed in col[(s p + j) p ...], cnt[s p + j] of them. nz[s p + m]: row m has a
   nonzero. Returns the largest change. */
static double mb_sweep(int R, int p, const double *S, double *B, int32_t *col, int32_t *cnt, unsigned char *nz,
                       const int32_t *rows, int nrows, double lam) {
    double moved = 0.0;
    for (int s = 0; s < R; s++) {
        const double *Ss = S + (size_t)s * p * p;
        double *Bs = B + (size_t)s * p * p;
        for (int t = 0; t < nrows; t++) {
            int k = rows ? rows[t] : t, any = 0;
            const double *Sk = Ss + (size_t)k * p;
            double *Bk = Bs + (size_t)k * p;
            for (int j = 0; j < p; j++) {
                int32_t *cj = col + ((size_t)s * p + j) * p, *nj = cnt + (size_t)s * p + j;
                double a = 0.0;
                for (int q = 0; q < *nj; q++) a += Sk[cj[q]] * Bs[(size_t)cj[q] * p + j];
                double x = Sk[j] - a + Bk[j];
                double v = j == k ? 0.0 : x > lam ? x - lam : x < -lam ? x + lam : 0.0;
                double d = v > Bk[j] ? v - Bk[j] : Bk[j] - v;
                if (d > moved) moved = d;
                if (Bk[j] == 0.0 && v != 0.0) cj[(*nj)++] = k;
                else if (Bk[j] != 0.0 && v == 0.0)
                    for (int q = 0; q < *nj; q++)
                        if (cj[q] == k) { cj[q] = cj[--*nj]; break; }
                Bk[j] = v;
                any |= v != 0.0;
            }
            nz[(size_t)s * p + k] = (unsigned char)any;
        }
    }
    return moved;
}

/* varnets.mb_path's loop at one lambda: R stacked p x p matrices S, coefficients B (updated in
   place, warm start). Returns 0, or -1 out of memory. */
EXPORT int mb_lasso(int R, int p, const double *S, double *B, double lam, int iters, double tol) {
    size_t rp = (size_t)R * p;
    int32_t *col = kalloc(4 * rp * p), *cnt = kalloc(4 * rp), *act = kalloc(4 * (size_t)p);
    unsigned char *nz = kalloc(rp);
    if (!col || !cnt || !act || !nz) return -1;
    for (size_t sj = 0; sj < rp; sj++) { cnt[sj] = 0; nz[sj] = 0; }
    for (int s = 0; s < R; s++)
        for (int m = 0; m < p; m++)
            for (int j = 0; j < p; j++)
                if (B[((size_t)s * p + m) * p + j] != 0.0) {
                    size_t sj = (size_t)s * p + j;
                    col[sj * p + cnt[sj]++] = m;
                    nz[(size_t)s * p + m] = 1;
                }
    for (int it = 0; it < iters; it++) {
        if (mb_sweep(R, p, S, B, col, cnt, nz, 0, p, lam) < tol) break;     /* a full pass, then only the rows in use */
        int na = 0;
        for (int m = 0; m < p; m++) {
            int any = 0;
            for (int s = 0; s < R; s++) any |= nz[(size_t)s * p + m];
            if (any) act[na++] = m;
        }
        for (int it2 = 0; it2 < iters; it2++)
            if (mb_sweep(R, p, S, B, col, cnt, nz, act, na, lam) < tol) break;
    }
    kfree(nz); kfree(act); kfree(cnt); kfree(col);
    return 0;
}

/* `sweeps` Gibbs sweeps of the autologistic model: in each, node i = order[t] in turn becomes
   u < 1 / (1 + exp(-(base[i] + eta sum_j A_ij y_j))), with u the sweep's uniform for i (U holds
   sweeps rows of n). A is CSR (off, adj, w). order lists the nodes colour by colour, so a turn
   equals autoreg's update of a whole colour at once. y (0.0 / 1.0) is updated in place. */
EXPORT void autologistic(int n, const int32_t *off, const int32_t *adj, const double *w, const double *base,
                         double eta, const int32_t *order, const double *U, int sweeps, double *y) {
    for (int s = 0; s < sweeps; s++) {
        const double *u = U + (size_t)s * n;
        for (int t = 0; t < n; t++) {
            int i = order[t];
            double a = 0.0;
            for (int k = off[i]; k < off[i + 1]; k++) a += w[k] * y[adj[k]];
            y[i] = u[i] < 1.0 / (1.0 + kexp(-(base[i] + eta * a))) ? 1.0 : 0.0;
        }
    }
}

/* ---- sbmClusters' Kernighan-Lin pass (metrics.py, kl_pass) ---------------------------------
   Counts are whole numbers (edges counted from both ends, node counts, degree sums), so x log x
   comes from a table; a move of a node from group r to t changes only rows and columns r and t
   of the group-pair counts, so each try is scored from those 4k - 4 pairs. */
double klog(double x);

typedef struct { const double *xlx, *lg; int64_t size; int bern; } sbm_t;

static double sbm_lg(const sbm_t *q, double x) { int64_t i = (int64_t)x; return i < q->size ? q->lg[i] : klog(x); }
static double sbm_xlx(const sbm_t *q, double x) { int64_t i = (int64_t)x; return i < q->size ? q->xlx[i] : x * klog(x); }

/* the pair (a, b)'s term with m edges, sizes sa, sb (diag: a == b), as metrics._sbm_terms */
static double sbm_term(const sbm_t *q, double m, double sa, double sb, int diag) {
    if (m <= 0 || sa <= 0 || sb <= 0) return 0.0;
    if (!q->bern) return sbm_xlx(q, m) - m * (sbm_lg(q, sa) + sbm_lg(q, sb));
    double den = sa * sb - (diag ? sa : 0);
    if (den <= 0) return 0.0;
    if (m > den) return sbm_xlx(q, m) - m * sbm_lg(q, den);
    return sbm_xlx(q, m) + sbm_xlx(q, den - m) - sbm_xlx(q, den);     /* m log p + (N - m) log(1 - p) */
}

/* One pass from grp (n nodes in k groups; neighbours in CSR off / adj, no self-loops; degrees
   deg): n times, move the unmoved node to the group that gives the highest likelihood (first
   best in node then group order) and lock it. grp becomes the best state seen. dc: degree
   corrected, else Bernoulli. Returns 0, or -1 out of memory. */
EXPORT int sbm_kl_pass(int n, int k, const int32_t *off, const int32_t *adj, const double *deg, int dc,
                       int32_t *grp) {
    size_t kk = (size_t)k * k;
    double tot = 0;
    for (int i = 0; i < n; i++) tot += deg[i];
    int64_t size = (int64_t)(dc ? tot : (double)n * n) + 2;
    if (size > 4000000) size = 4000000;                       /* past it: klog */
    double *M = kalloc(8 * kk), *F = kalloc(8 * kk), *S = kalloc(8 * (size_t)k), *cnt = kalloc(8 * (size_t)n * k);
    double *xlx = kalloc(8 * (size_t)size), *lg = kalloc(8 * (size_t)size);
    int32_t *best = kalloc(4 * (size_t)n);
    unsigned char *moved = kalloc((size_t)n);
    if (!M || !F || !S || !cnt || !xlx || !lg || !best || !moved) return -1;
    xlx[0] = 0; lg[0] = 0;
    for (int64_t x = 1; x < size; x++) { lg[x] = klog((double)x); xlx[x] = x * lg[x]; }
    sbm_t q = {xlx, lg, size, !dc};
    for (size_t a = 0; a < kk; a++) M[a] = 0;
    for (int a = 0; a < k; a++) S[a] = 0;
    for (int i = 0; i < n; i++) {
        double *ci = cnt + (size_t)i * k;
        for (int a = 0; a < k; a++) ci[a] = 0;
        for (int e = off[i]; e < off[i + 1]; e++) { M[(size_t)grp[i] * k + grp[adj[e]]] += 1; ci[grp[adj[e]]] += 1; }
        S[grp[i]] += dc ? deg[i] : 1;
        moved[i] = 0;
        best[i] = grp[i];
    }
    double scale = dc ? 1.0 : 0.5, L = 0, bestL;
    for (int a = 0; a < k; a++)
        for (int b = 0; b < k; b++) L += sbm_term(&q, M[(size_t)a * k + b], S[a], S[b], a == b);
    bestL = L * scale;
    for (int step = 0; step < n; step++) {
        for (int a = 0; a < k; a++)
            for (int b = 0; b < k; b++) F[(size_t)a * k + b] = sbm_term(&q, M[(size_t)a * k + b], S[a], S[b], a == b);
        int bi = -1, bt = -1;
        double bd = 0;
        for (int i = 0; i < n; i++) {
            if (moved[i]) continue;
            int r = grp[i];
            const double *c = cnt + (size_t)i * k, *Mr = M + (size_t)r * k, *Fr = F + (size_t)r * k;
            double D = dc ? deg[i] : 1, sr = S[r] - D;
            double rowr = 0;                                   /* row r's pairs (r, u), u != r: t's own pair is undone below */
            for (int u = 0; u < k; u++)
                if (u != r) rowr += sbm_term(&q, Mr[u] - c[u], sr, S[u], 0) - Fr[u];
            double drr = sbm_term(&q, Mr[r] - 2 * c[r], sr, sr, 1) - Fr[r];
            for (int t = 0; t < k; t++) {
                if (t == r) continue;
                const double *Mt = M + (size_t)t * k, *Ft = F + (size_t)t * k;
                double st = S[t] + D, d = rowr - (sbm_term(&q, Mr[t] - c[t], sr, S[t], 0) - Fr[t]);
                for (int u = 0; u < k; u++)
                    if (u != r && u != t) d += sbm_term(&q, Mt[u] + c[u], st, S[u], 0) - Ft[u];
                d = 2 * d + drr + sbm_term(&q, Mt[t] + 2 * c[t], st, st, 1) - Ft[t]
                    + 2 * (sbm_term(&q, Mr[t] - c[t] + c[r], sr, st, 0) - Fr[t]);
                if (bi < 0 || d > bd) { bi = i; bt = t; bd = d; }
            }
        }
        if (bi < 0) break;
        int r = grp[bi], t = bt;
        const double *c = cnt + (size_t)bi * k;
        for (int u = 0; u < k; u++) {
            double x = c[u];
            if (!x) continue;
            M[(size_t)r * k + u] -= x; M[(size_t)u * k + r] -= x;
            M[(size_t)t * k + u] += x; M[(size_t)u * k + t] += x;
        }
        double D = dc ? deg[bi] : 1;
        S[r] -= D; S[t] += D;
        for (int e = off[bi]; e < off[bi + 1]; e++) { double *cj = cnt + (size_t)adj[e] * k; cj[r] -= 1; cj[t] += 1; }
        grp[bi] = t;
        moved[bi] = 1;
        L = 0;
        for (int a = 0; a < k; a++)
            for (int b = 0; b < k; b++) L += sbm_term(&q, M[(size_t)a * k + b], S[a], S[b], a == b);
        if (L * scale > bestL + 1e-9) {
            bestL = L * scale;
            for (int i = 0; i < n; i++) best[i] = grp[i];
        }
    }
    for (int i = 0; i < n; i++) grp[i] = best[i];
    kfree(moved); kfree(best); kfree(lg); kfree(xlx); kfree(cnt); kfree(S); kfree(F); kfree(M);
    return 0;
}

/* Exact earth mover's distances for Ollivier-Ricci curvature (netstats._w1_batch). Problem k
   moves whole-number supplies sa (ra[k] sources) to demands sb (rb[k] sinks, the same total) at
   costs c (ra x rb, row major, >= 0). Successive shortest paths: Dijkstra with potentials on the
   dense residual graph S -> sources -> sinks -> T (arcs back wherever flow runs). out[k]: the
   least total cost. Returns 0, or -1 out of memory. */
#define OT_INF (INT64_MAX / 4)
EXPORT int ot_batch(int nprob, const int32_t *ra, const int32_t *rb, const int64_t *sa, const int64_t *sb,
                    const int64_t *c, double *out) {
    int amax = 0, bmax = 0;
    for (int k = 0; k < nprob; k++) { if (ra[k] > amax) amax = ra[k]; if (rb[k] > bmax) bmax = rb[k]; }
    size_t V = (size_t)amax + bmax + 2;
    int64_t *f = kalloc(8 * ((size_t)amax * bmax + 1)), *pi = kalloc(8 * V), *dist = kalloc(8 * V);
    int64_t *rs = kalloc(8 * ((size_t)amax + 1)), *rd = kalloc(8 * ((size_t)bmax + 1));
    int32_t *prev = kalloc(4 * V);
    unsigned char *done = kalloc(V);
    if (!f || !pi || !dist || !rs || !rd || !prev || !done) {
        kfree(f); kfree(pi); kfree(dist); kfree(rs); kfree(rd); kfree(prev); kfree(done);
        return -1;
    }
    for (int k = 0; k < nprob; k++) {
        int A = ra[k], B = rb[k], S = A + B, T = A + B + 1, nv = A + B + 2;
        int64_t left = 0;
        for (int i = 0; i < A; i++) { rs[i] = sa[i]; left += sa[i]; }
        for (int j = 0; j < B; j++) rd[j] = sb[j];
        for (int x = 0; x < A * B; x++) f[x] = 0;
        for (int v = 0; v < nv; v++) pi[v] = 0;
        while (left > 0) {
            for (int v = 0; v < nv; v++) { dist[v] = OT_INF; done[v] = 0; prev[v] = -1; }
            dist[S] = 0;
            for (;;) {
                int u = -1;
                for (int v = 0; v < nv; v++) if (!done[v] && dist[v] < OT_INF && (u < 0 || dist[v] < dist[u])) u = v;
                if (u < 0) break;
                done[u] = 1;
                if (u == T) break;
                int64_t du = dist[u] + pi[u];
                if (u == S) {
                    for (int i = 0; i < A; i++) if (rs[i] > 0 && du - pi[i] < dist[i]) { dist[i] = du - pi[i]; prev[i] = S; }
                } else if (u < A) {                              /* a source: every sink, and S back where it was supplied */
                    const int64_t *cu = c + (size_t)u * B;
                    for (int j = 0; j < B; j++) {
                        int64_t nd = du + cu[j] - pi[A + j];
                        if (!done[A + j] && nd < dist[A + j]) { dist[A + j] = nd; prev[A + j] = u; }
                    }
                } else {                                         /* a sink: sources back along flow, and T while it still wants */
                    int j = u - A;
                    for (int i = 0; i < A; i++) {
                        if (f[(size_t)i * B + j] <= 0 || done[i]) continue;
                        int64_t nd = du - c[(size_t)i * B + j] - pi[i];
                        if (nd < dist[i]) { dist[i] = nd; prev[i] = u; }
                    }
                    if (rd[j] > 0 && du - pi[T] < dist[T]) { dist[T] = du - pi[T]; prev[T] = u; }
                }
            }
            if (dist[T] >= OT_INF) break;                        /* unbalanced input: stop */
            int64_t dt = dist[T];
            for (int v = 0; v < nv; v++) pi[v] += dist[v] < dt ? dist[v] : dt;
            /* the path T <- sink <- source (<- sink <- source)* <- S: its bottleneck, then push */
            int last = prev[T];
            int64_t b = rd[last - A];
            int v = last;
            while (1) {
                int i = prev[v];                                 /* source feeding sink v */
                int w = prev[i];
                if (w == S) { if (rs[i] < b) b = rs[i]; break; }
                if (f[(size_t)i * B + (w - A)] < b) b = f[(size_t)i * B + (w - A)];
                v = w;
            }
            v = last;
            while (1) {
                int i = prev[v], w = prev[i];
                f[(size_t)i * B + (v - A)] += b;
                if (w == S) { rs[i] -= b; break; }
                f[(size_t)i * B + (w - A)] -= b;
                v = w;
            }
            rd[last - A] -= b;
            left -= b;
        }
        double tot = 0;
        for (int i = 0; i < A; i++) for (int j = 0; j < B; j++) tot += (double)f[(size_t)i * B + j] * (double)c[(size_t)i * B + j];
        out[k] = tot;
        sa += A; sb += B; c += (size_t)A * B;
    }
    kfree(f); kfree(pi); kfree(dist); kfree(rs); kfree(rd); kfree(prev); kfree(done);
    return 0;
}
