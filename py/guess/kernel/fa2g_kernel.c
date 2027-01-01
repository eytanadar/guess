/* forceAtlasGLayout's force loop (py/guess/forceatlasg.py): ForceAtlas2's forces and adaptive
   speeds as published by Jacomy, Venturini, Heymann & Bastian (PLOS ONE 2014, CC-BY), with
   Barnes-Hut repulsion and an optional pull toward hop distances from a few pivot nodes (sparse
   stress). The multilevel scheme, starting positions and component packing are in Python.

   Repulsion  kr m_i m_j / d        (m = degree + 1, or the summed masses of a coarsened node)
   Attraction w d, or w log(1 + d)  (LinLog)
   Gravity    kg m_i toward the center (or the node's anchor), or kg m_i d (strong)
   Dissuade hubs: each node's attraction divided by its mass (times the mean mass)
   Stress     ks m_i, averaged over the pivots, along (L h_ip - d_ip) / (L h_ip), L the mean edge length
   With node radii (the paper's "adjust sizes"), distances are between node edges, overlapping
   nodes repel 100 kr m_i m_j and nodes move at a tenth of the speed.

   Deterministic: the same numbers in the browser's .wasm and the native library (no fused
   multiply-adds, our own log, random numbers hashed from (seed, iteration, node)).
   Linked with ergm_kernel.c into one library and one .wasm (its kalloc / kfree). */
#pragma STDC FP_CONTRACT OFF
#include <stdint.h>
#include <stddef.h>

#if defined(_MSC_VER) || defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif
#ifdef _MSC_VER
#include <math.h>
#define FSQRT sqrt
#else
#define FSQRT __builtin_sqrt
#endif

/* threads: native builds only (the .wasm has none; Windows' cl has no pthreads). Each node's
   repulsion is summed on its own, so any number of threads gives the same layout. */
#if !defined(__wasm__) && !defined(_WIN32)
#define FG_THREADS 1
#include <pthread.h>
#endif
#define FG_MAX_THREADS 64

void *kalloc(size_t bytes);
void kfree(void *p);
EXPORT void fg_free(void *p);

#define MAXD 40                    /* quadtree depth: deeper bodies share a leaf */

/* parameters, in the order Python sends them */
enum { P_SCALING, P_GRAVITY, P_STRONG, P_LINLOG, P_THETA, P_JITTER, P_ITERS, P_TOL, P_STRESS, P_THREADS, P_DISSUADE, P_COUNT };

typedef struct {
    int n, iters, it, calm, npiv, threads;
    const int32_t *off, *adj;
    const float *w;
    double *x, *y, *m, *fx, *fy, *ox, *oy;
    uint8_t *fixed;
    double *r, rmax;               /* node radii, or null, and the largest */
    double kr, kg, theta2, jitter, tol, ks, speed, efficiency, dissuade;
    int32_t *anchor;               /* the node each node's gravity pulls toward (-1: the center), or null */
    int strong, linlog;
    uint64_t seed;
    const int32_t *piv;            /* pivot nodes, and each one's hops to every node (npiv x n) */
    const float *hops;
    /* the quadtree, rebuilt each iteration */
    int cap, cells;
    double *cx, *cy, *cm, *mx, *my, *size;
    int32_t *kid, *body, *next;
    uint8_t *leaf;
} fg_t;

static inline uint64_t mix(uint64_t z) {
    z += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
static inline double uni(const fg_t *s, int i, int k) {
    uint64_t h = mix(s->seed ^ mix(((uint64_t)(uint32_t)s->it << 34) ^ ((uint64_t)(uint32_t)i << 2) ^ (uint64_t)k));
    return (double)(h >> 11) * (1.0 / 9007199254740992.0);
}

/* log(1 + d) for d >= 0, without libc (the .wasm has none): m 2^e with m in [sqrt(1/2), sqrt(2)),
   then log m = 2 atanh((m - 1) / (m + 1)) by its series */
static double log1p_(double d) {
    union { double f; uint64_t u; } v = {1.0 + d};
    int e = (int)((v.u >> 52) & 0x7ff) - 1023;
    v.u = (v.u & 0x000FFFFFFFFFFFFFull) | 0x3FF0000000000000ull;
    double m = v.f;
    if (m > 1.4142135623730951) { m *= 0.5; e++; }
    double s = (m - 1.0) / (m + 1.0), z = s * s;
    double p = 1.0 / 19;
    p = 1.0 / 17 + z * p; p = 1.0 / 15 + z * p; p = 1.0 / 13 + z * p; p = 1.0 / 11 + z * p;
    p = 1.0 / 9 + z * p; p = 1.0 / 7 + z * p; p = 1.0 / 5 + z * p; p = 1.0 / 3 + z * p; p = 1.0 + z * p;
    return e * 0.6931471805599453 + 2.0 * s * p;
}

static int grow(fg_t *s) {
    int cap = s->cap ? 2 * s->cap : 64;
    double **d[6] = {&s->cx, &s->cy, &s->cm, &s->mx, &s->my, &s->size};
    for (int k = 0; k < 6; k++) {
        double *a = kalloc(8 * (size_t)cap);
        if (!a) return 0;
        for (int c = 0; c < s->cells; c++) a[c] = (*d[k])[c];
        kfree(*d[k]); *d[k] = a;
    }
    int32_t *kid = kalloc(16 * (size_t)cap), *body = kalloc(4 * (size_t)cap);
    uint8_t *leaf = kalloc((size_t)cap);
    if (!kid || !body || !leaf) return 0;
    for (int c = 0; c < s->cells; c++) {
        for (int q = 0; q < 4; q++) kid[4 * c + q] = s->kid[4 * c + q];
        body[c] = s->body[c]; leaf[c] = s->leaf[c];
    }
    kfree(s->kid); kfree(s->body); kfree(s->leaf);
    s->kid = kid; s->body = body; s->leaf = leaf; s->cap = cap;
    return 1;
}

static int cell(fg_t *s, double mx, double my, double size) {
    if (s->cells == s->cap && !grow(s)) return -1;
    int c = s->cells++;
    s->mx[c] = mx; s->my[c] = my; s->size[c] = size;
    s->kid[4 * c] = s->kid[4 * c + 1] = s->kid[4 * c + 2] = s->kid[4 * c + 3] = -1;
    s->body[c] = -1; s->leaf[c] = 1;
    return c;
}

static int child(fg_t *s, int c, int q) {
    int k = s->kid[4 * c + q];
    if (k >= 0) return k;
    double h = s->size[c] / 4;
    k = cell(s, s->mx[c] + (q & 1 ? h : -h), s->my[c] + (q & 2 ? h : -h), s->size[c] / 2);
    if (k >= 0) s->kid[4 * c + q] = k;
    return k;
}

static inline int quad(const fg_t *s, int c, int i) {
    return (s->x[i] >= s->mx[c] ? 1 : 0) + (s->y[i] >= s->my[c] ? 2 : 0);
}

/* bodies in a leaf form a list (next); a leaf holds several only when they share a spot or
   it is MAXD deep. Children always come after their parent, so a backward sweep sums masses. */
static int build(fg_t *s) {
    double x0 = s->x[0], x1 = x0, y0 = s->y[0], y1 = y0;
    for (int i = 1; i < s->n; i++) {
        if (s->x[i] < x0) x0 = s->x[i];
        if (s->x[i] > x1) x1 = s->x[i];
        if (s->y[i] < y0) y0 = s->y[i];
        if (s->y[i] > y1) y1 = s->y[i];
    }
    double size = (x1 - x0 > y1 - y0 ? x1 - x0 : y1 - y0) * 1.01 + 1e-9;
    s->cells = 0;
    if (cell(s, (x0 + x1) / 2, (y0 + y1) / 2, size) < 0) return 0;
    for (int i = 0; i < s->n; i++) {
        int c = 0;
        for (int depth = 0;; depth++) {
            if (s->leaf[c]) {
                int b = s->body[c];
                if (b < 0 || depth >= MAXD || (s->x[b] == s->x[i] && s->y[b] == s->y[i])) {
                    s->next[i] = b; s->body[c] = i;
                    break;
                }
                int k = child(s, c, quad(s, c, b));
                if (k < 0) return 0;
                s->body[k] = b; s->body[c] = -1; s->leaf[c] = 0;
            }
            c = child(s, c, quad(s, c, i));
            if (c < 0) return 0;
        }
    }
    for (int c = s->cells - 1; c >= 0; c--) {
        double m = 0, sx = 0, sy = 0;
        if (s->leaf[c]) {
            for (int b = s->body[c]; b >= 0; b = s->next[b]) { m += s->m[b]; sx += s->m[b] * s->x[b]; sy += s->m[b] * s->y[b]; }
        } else {
            for (int q = 0; q < 4; q++) {
                int k = s->kid[4 * c + q];
                if (k >= 0 && s->cm[k] > 0) { m += s->cm[k]; sx += s->cm[k] * s->cx[k]; sy += s->cm[k] * s->cy[k]; }
            }
        }
        s->cm[c] = m;
        s->cx[c] = m > 0 ? sx / m : s->mx[c];
        s->cy[c] = m > 0 ? sy / m : s->my[c];
    }
    return 1;
}

static void repulse(fg_t *s, int i) {
    int stack[4 * MAXD + 8], top = 0;
    double fx = 0, fy = 0, xi = s->x[i], yi = s->y[i];
    stack[top++] = 0;
    while (top) {
        int c = stack[--top];
        if (s->cm[c] <= 0) continue;
        if (s->leaf[c]) {
            for (int b = s->body[c]; b >= 0; b = s->next[b]) {
                if (b == i) continue;
                double dx = xi - s->x[b], dy = yi - s->y[b], d2 = dx * dx + dy * dy;
                if (d2 <= 0) continue;
                double f;
                if (s->r) {
                    double d = FSQRT(d2), e = d - s->r[i] - s->r[b];
                    f = (e > 0 ? s->m[b] / e : 100 * s->m[b]) / d;
                } else f = s->m[b] / d2;
                fx += dx * f; fy += dy * f;
            }
            continue;
        }
        double dx = xi - s->cx[c], dy = yi - s->cy[c], d2 = dx * dx + dy * dy;
        /* with radii, a cell that might hold a node touching i is never lumped together */
        if (s->size[c] * s->size[c] < s->theta2 * d2
            && (!s->r || d2 > (s->size[c] + s->r[i] + s->rmax) * (s->size[c] + s->r[i] + s->rmax))) {
            double f = s->cm[c] / d2;
            fx += dx * f; fy += dy * f;
            continue;
        }
        for (int q = 0; q < 4; q++) if (s->kid[4 * c + q] >= 0) stack[top++] = s->kid[4 * c + q];
    }
    double k = s->kr * s->m[i];
    s->fx[i] += fx * k; s->fy[i] += fy * k;
}

#ifdef FG_THREADS
typedef struct { fg_t *s; int lo, hi; } span_t;
static void *repulse_span(void *a) {
    span_t *p = a;
    for (int i = p->lo; i < p->hi; i++) repulse(p->s, i);
    return 0;
}
#endif

static void repulse_all(fg_t *s) {
#ifdef FG_THREADS
    int nt = s->threads;
    if (nt > 1 && s->n >= 4096) {
        pthread_t tid[FG_MAX_THREADS];
        span_t sp[FG_MAX_THREADS];
        int started[FG_MAX_THREADS];
        for (int k = 0; k < nt; k++) {
            sp[k].s = s; sp[k].lo = (int)((long long)s->n * k / nt); sp[k].hi = (int)((long long)s->n * (k + 1) / nt);
            started[k] = k > 0 && !pthread_create(&tid[k], 0, repulse_span, &sp[k]);
        }
        repulse_span(&sp[0]);
        for (int k = 1; k < nt; k++) {
            if (started[k]) pthread_join(tid[k], 0);
            else repulse_span(&sp[k]);
        }
        return;
    }
#endif
    for (int i = 0; i < s->n; i++) repulse(s, i);
}

/* Repulsion for the other spring layouts (layouts.py's _repulsion): F_i = sum_j m_j (p_i - p_j) / d^power.
   With no cutoff, Barnes-Hut (a far enough cell, by theta, counts as one body at its centre of
   mass); with one, exact: the tree finds the pairs closer than the cutoff. */
static inline double inv_pow(double d2, int pw) {
    double w = 1;
    for (; pw >= 2; pw -= 2) w /= d2;
    if (pw) w /= FSQRT(d2);
    return w;
}

static void rp_one(fg_t *s, int i, int pw, double cut2) {
    int stack[4 * MAXD + 8], top = 0;
    double fx = 0, fy = 0, xi = s->x[i], yi = s->y[i];
    stack[top++] = 0;
    while (top) {
        int c = stack[--top];
        if (s->cm[c] <= 0) continue;
        if (s->leaf[c]) {
            for (int b = s->body[c]; b >= 0; b = s->next[b]) {
                if (b == i) continue;
                double dx = xi - s->x[b], dy = yi - s->y[b], d2 = dx * dx + dy * dy;
                if (d2 <= 0 || (cut2 > 0 && d2 >= cut2)) continue;
                double f = s->m[b] * inv_pow(d2, pw);
                fx += dx * f; fy += dy * f;
            }
            continue;
        }
        if (cut2 > 0) {                            /* a range search: skip cells whose box is wholly past the cutoff */
            double h = s->size[c] / 2, bx = xi - s->mx[c], by = yi - s->my[c];
            bx = (bx < 0 ? -bx : bx) - h; by = (by < 0 ? -by : by) - h;
            if (bx < 0) bx = 0;
            if (by < 0) by = 0;
            if (bx * bx + by * by >= cut2) continue;
        } else {
            double dx = xi - s->cx[c], dy = yi - s->cy[c], d2 = dx * dx + dy * dy;
            if (d2 > 0 && s->size[c] * s->size[c] < s->theta2 * d2) {
                double f = s->cm[c] * inv_pow(d2, pw);
                fx += dx * f; fy += dy * f;
                continue;
            }
        }
        for (int q = 0; q < 4; q++) if (s->kid[4 * c + q] >= 0) stack[top++] = s->kid[4 * c + q];
    }
    s->fx[i] = fx; s->fy[i] = fy;
}

typedef struct { fg_t *s; int lo, hi, pw; double cut2; } rp_span_t;
static void *rp_span(void *a) {
    rp_span_t *p = a;
    for (int i = p->lo; i < p->hi; i++) rp_one(p->s, i, p->pw, p->cut2);
    return 0;
}

/* xy: n (x, y) pairs; mass: per node, or null for 1; cut <= 0: no cutoff; out: n (fx, fy).
   1, or 0 when out of memory. */
EXPORT int fg_repulsion(int n, const double *xy, const double *mass, int power, double cut,
                        double theta, int threads, double *out) {
    fg_t *s = kalloc(sizeof(fg_t));
    if (!s) return 0;
    char *z = (char *)s;
    for (size_t k = 0; k < sizeof(fg_t); k++) z[k] = 0;
    s->n = n;
    double **a[5] = {&s->x, &s->y, &s->m, &s->fx, &s->fy};
    for (int k = 0; k < 5; k++) {
        *a[k] = kalloc(8 * (size_t)n + 8);
        if (!*a[k]) { fg_free(s); return 0; }
    }
    s->next = kalloc(4 * (size_t)n + 4);
    if (!s->next) { fg_free(s); return 0; }
    for (int i = 0; i < n; i++) { s->x[i] = xy[2 * i]; s->y[i] = xy[2 * i + 1]; s->m[i] = mass ? mass[i] : 1; }
    s->theta2 = theta * theta;
    if (n < 1 || !build(s)) { fg_free(s); return n < 1; }
    rp_span_t sp[FG_MAX_THREADS];
    int nt = threads < 1 ? 1 : threads > FG_MAX_THREADS ? FG_MAX_THREADS : threads;
    if (n < 4096) nt = 1;
    for (int k = 0; k < nt; k++) {
        sp[k].s = s; sp[k].pw = power; sp[k].cut2 = cut > 0 ? cut * cut : 0;
        sp[k].lo = (int)((long long)n * k / nt); sp[k].hi = (int)((long long)n * (k + 1) / nt);
    }
#ifdef FG_THREADS
    pthread_t tid[FG_MAX_THREADS];
    int started[FG_MAX_THREADS];
    for (int k = 1; k < nt; k++) started[k] = !pthread_create(&tid[k], 0, rp_span, &sp[k]);
    rp_span(&sp[0]);
    for (int k = 1; k < nt; k++) {
        if (started[k]) pthread_join(tid[k], 0);
        else rp_span(&sp[k]);
    }
#else
    for (int k = 0; k < nt; k++) rp_span(&sp[k]);
#endif
    for (int i = 0; i < n; i++) { out[2 * i] = s->fx[i]; out[2 * i + 1] = s->fy[i]; }
    fg_free(s);
    return 1;
}

/* one iteration: 1 while there are more, 0 at the cap or once it has settled */
static int step(fg_t *s) {
    int n = s->n;
    /* coincident nodes would feel no repulsion: nudge them apart, the same way in both builds */
    for (int i = 0; i < n; i++) { s->fx[i] = 0; s->fy[i] = 0; }
    if (!build(s)) return -1;
    for (int c = 0; c < s->cells; c++) {
        if (!s->leaf[c] || s->body[c] < 0 || s->next[s->body[c]] < 0) continue;
        for (int b = s->next[s->body[c]]; b >= 0; b = s->next[b])
            if (!(s->fixed && s->fixed[b])) { s->x[b] += uni(s, b, 0) - .5; s->y[b] += uni(s, b, 1) - .5; }
    }
    repulse_all(s);
    double len = 0;
    for (int i = 0; i < n; i++) {
        double fx = 0, fy = 0;
        for (int a = s->off[i]; a < s->off[i + 1]; a++) {
            int j = s->adj[a];
            double dx = s->x[i] - s->x[j], dy = s->y[i] - s->y[j], f = s->w[a];
            double d = FSQRT(dx * dx + dy * dy);
            len += d;
            if (s->r) {
                double e = d - s->r[i] - s->r[j];
                f = e > 0 ? f * (s->linlog ? log1p_(e) : e) / d : 0;
            } else if (s->linlog) f = d > 0 ? f * log1p_(d) / d : 0;
            fx -= dx * f; fy -= dy * f;
        }
        if (s->dissuade > 0) { fx *= s->dissuade / s->m[i]; fy *= s->dissuade / s->m[i]; }
        s->fx[i] += fx; s->fy[i] += fy;
        int c = s->anchor ? s->anchor[i] : -1;
        double gx = c >= 0 ? s->x[i] - s->x[c] : s->x[i], gy = c >= 0 ? s->y[i] - s->y[c] : s->y[i];
        double d = FSQRT(gx * gx + gy * gy);
        if (d > 0) {
            double g = s->strong ? s->kg * s->m[i] : s->kg * s->m[i] / d;
            s->fx[i] -= gx * g; s->fy[i] -= gy * g;
        }
    }
    int arcs = s->off[n];
    len = arcs ? len / arcs : 1;
    if (s->ks > 0 && s->npiv) {
        for (int i = 0; i < n; i++) {
            double fx = 0, fy = 0;
            for (int k = 0; k < s->npiv; k++) {
                int p = s->piv[k];
                double h = s->hops[(size_t)k * n + i];
                if (p == i || h <= 0) continue;
                double dx = s->x[i] - s->x[p], dy = s->y[i] - s->y[p], d = FSQRT(dx * dx + dy * dy);
                if (d <= 0) continue;
                double t = len * h, f = (t - d) / (t * d);
                fx += dx * f; fy += dy * f;
            }
            double k = s->ks * s->m[i] / s->npiv;
            s->fx[i] += fx * k; s->fy[i] += fy * k;
        }
    }
    /* the paper's adaptive global speed: swing (forces changing direction) against traction */
    double swing = 0, traction = 0;
    int movable = 0;
    for (int i = 0; i < n; i++) {
        if (s->fixed && s->fixed[i]) continue;
        double ax = s->fx[i] - s->ox[i], ay = s->fy[i] - s->oy[i], bx = s->fx[i] + s->ox[i], by = s->fy[i] + s->oy[i];
        swing += s->m[i] * FSQRT(ax * ax + ay * ay);
        traction += .5 * s->m[i] * FSQRT(bx * bx + by * by);
        movable++;
    }
    if (traction <= 0) traction = 1e-9;
    double est = .05 * FSQRT((double)n), jt = est * traction / ((double)n * n);
    if (jt > 10) jt = 10;
    if (jt < FSQRT(est)) jt = FSQRT(est);
    jt *= s->jitter;
    if (swing / traction > 2) {
        if (s->efficiency > .05) s->efficiency *= .5;
        if (jt < s->jitter) jt = s->jitter;
    }
    double target = jt * s->efficiency * traction / (swing > 1e-9 ? swing : 1e-9);
    if (swing > jt * traction) { if (s->efficiency > .05) s->efficiency *= .7; }
    else if (s->speed < 1000) s->efficiency *= 1.3;
    double up = .5 * s->speed;
    s->speed += target - s->speed < up ? target - s->speed : up;
    double moved = 0;
    for (int i = 0; i < n; i++) {
        if (s->fixed && s->fixed[i]) { s->ox[i] = s->oy[i] = 0; continue; }
        double ax = s->fx[i] - s->ox[i], ay = s->fy[i] - s->oy[i];
        double sw = s->m[i] * FSQRT(ax * ax + ay * ay);
        double f = (s->r ? .1 : 1) * s->speed / (1 + FSQRT(s->speed * sw));
        double fl = FSQRT(s->fx[i] * s->fx[i] + s->fy[i] * s->fy[i]);
        if (f * fl > 10 * len) f = 10 * len / fl;       /* the paper's cap on one step, in edge lengths */
        s->x[i] += s->fx[i] * f; s->y[i] += s->fy[i] * f;
        moved += f * fl;
        s->ox[i] = s->fx[i]; s->oy[i] = s->fy[i];
    }
    s->it++;
    /* settled: nodes move less than tol edge lengths a step, on average, for 10 steps running (not
       counted while the global speed is still ramping up) */
    s->calm = s->it > 30 && movable && moved / movable < s->tol * len ? s->calm + 1 : 0;
    return s->it < s->iters && s->calm < 10 && movable;
}

/* off / adj / w: arcs both ways (CSR) and their weights; mass per node; xy: x0 y0 x1 y1 ...
   (doubles); fixed: a byte per node or null; params: see P_*; piv / hops: npiv pivots and their
   hop counts to every node (npiv x n floats, 0 where unreachable), or npiv = 0; radius: per node
   (adjust sizes) or null; anchor: per node, the node its gravity pulls toward (-1: the center), or null */
EXPORT void *fg_new(int n, const int32_t *off, const int32_t *adj, const float *w, const double *mass,
                    const double *xy, const uint8_t *fixed, const double *params, uint32_t seed,
                    int npiv, const int32_t *piv, const float *hops, const double *radius,
                    const int32_t *anchor) {
    fg_t *s = kalloc(sizeof(fg_t));
    if (!s) return 0;
    char *z = (char *)s;
    for (size_t k = 0; k < sizeof(fg_t); k++) z[k] = 0;
    s->n = n; s->off = off; s->adj = adj; s->w = w;
    double **a[7] = {&s->x, &s->y, &s->m, &s->fx, &s->fy, &s->ox, &s->oy};
    for (int k = 0; k < 7; k++) {
        *a[k] = kalloc(8 * (size_t)n + 8);
        if (!*a[k]) { fg_free(s); return 0; }
    }
    s->next = kalloc(4 * (size_t)n + 4);
    if (!s->next) { fg_free(s); return 0; }
    for (int i = 0; i < n; i++) {
        s->x[i] = xy[2 * i]; s->y[i] = xy[2 * i + 1]; s->m[i] = mass[i];
        s->ox[i] = s->oy[i] = 0;
    }
    if (fixed) {
        s->fixed = kalloc((size_t)n + 1);
        if (!s->fixed) { fg_free(s); return 0; }
        for (int i = 0; i < n; i++) s->fixed[i] = fixed[i];
    }
    if (radius) {
        s->r = kalloc(8 * (size_t)n + 8);
        if (!s->r) { fg_free(s); return 0; }
        for (int i = 0; i < n; i++) { s->r[i] = radius[i]; if (radius[i] > s->rmax) s->rmax = radius[i]; }
    }
    s->kr = params[P_SCALING]; s->kg = params[P_GRAVITY]; s->strong = params[P_STRONG] != 0;
    s->linlog = params[P_LINLOG] != 0; s->theta2 = params[P_THETA] * params[P_THETA];
    s->jitter = params[P_JITTER]; s->iters = (int)params[P_ITERS]; s->tol = params[P_TOL];
    s->ks = params[P_STRESS];
    s->dissuade = params[P_DISSUADE];
    if (anchor) {
        s->anchor = kalloc(4 * (size_t)n + 4);
        if (!s->anchor) { fg_free(s); return 0; }
        for (int i = 0; i < n; i++) s->anchor[i] = anchor[i];
    }
    s->threads = params[P_THREADS] < 1 ? 1 : params[P_THREADS] > FG_MAX_THREADS ? FG_MAX_THREADS : (int)params[P_THREADS];
    s->npiv = npiv; s->piv = piv; s->hops = hops;
    s->speed = 1; s->efficiency = 1;
    s->seed = mix((uint64_t)seed + 0x5DEECE66Dull);
    return s;
}

/* up to `steps` iterations: 1 while there are more, 0 once done, -1 out of memory */
EXPORT int fg_run(void *p, int steps) {
    fg_t *s = p;
    if (s->n == 0) return 0;
    int more = 1;
    for (int k = 0; k < steps && more == 1; k++) more = step(s);
    return more;
}

EXPORT void fg_get(void *p, double *xy) {
    fg_t *s = p;
    for (int i = 0; i < s->n; i++) { xy[2 * i] = s->x[i]; xy[2 * i + 1] = s->y[i]; }
}

EXPORT void fg_free(void *p) {
    fg_t *s = p;
    if (!s) return;
    kfree(s->x); kfree(s->y); kfree(s->m); kfree(s->fx); kfree(s->fy); kfree(s->ox); kfree(s->oy);
    kfree(s->next); kfree(s->fixed); kfree(s->r); kfree(s->anchor);
    kfree(s->cx); kfree(s->cy); kfree(s->cm); kfree(s->mx); kfree(s->my); kfree(s->size);
    kfree(s->kid); kfree(s->body); kfree(s->leaf);
    kfree(s);
}
