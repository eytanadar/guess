/* GUESS's binary ERGM toggle loop in C: the tie / no-tie Metropolis-Hastings sampler of
   py/guess/ergm.py's simulate(), mixed with the shared-partner (triadic) proposal, and the
   change statistics of the terms that have a C version. Written from GUESS's Python sampler
   and the published methods (see ergm.py's docstring), not from statnet's code.

   C99 without libc under WebAssembly (its own RNG, exp and allocator); the CPython build
   links libc's malloc. Python (py/guess/ergmkernel.py) passes every input in kernel memory,
   builds a chain with ergm_new, runs it in chunks with ergm_run (so the time limit,
   interrupt and density guard are checked between chunks) and reads the statistics and ties
   back. Python's sampler is the reference: a model runs here only if every term has a C
   version (ergmkernel.terms decides). */
#include <stdint.h>
#include <stddef.h>

#define EXPORT __attribute__((visibility("default")))
#define TRI_FOCUS 0.25          /* as ergm.py's TRI_FOCUS */

/* ---- memory ---------------------------------------------------------------------- */
#ifdef __wasm__
extern unsigned char __heap_base;
static size_t heap_top = 0;
/* a bump allocator: kmark / krelease free everything allocated after a mark */
EXPORT void *kalloc(size_t bytes) {
    if (!heap_top) heap_top = (size_t)&__heap_base;
    size_t at = (heap_top + 15) & ~(size_t)15, end = at + bytes, have = __builtin_wasm_memory_size(0) * 65536;
    if (end > have && __builtin_wasm_memory_grow(0, (end - have + 65535) / 65536) == (size_t)-1) return 0;
    heap_top = end;
    return (void *)at;
}
EXPORT void kfree(void *p) { (void)p; }
EXPORT size_t kmark(void) { if (!heap_top) heap_top = (size_t)&__heap_base; return heap_top; }
EXPORT void krelease(size_t mark) { heap_top = mark; }
#else
#include <stdlib.h>
EXPORT void *kalloc(size_t bytes) { return malloc(bytes ? bytes : 1); }
EXPORT void kfree(void *p) { free(p); }
EXPORT size_t kmark(void) { return 0; }
EXPORT void krelease(size_t mark) { (void)mark; }
#endif

static void zero(void *p, size_t bytes) { unsigned char *c = p; while (bytes--) *c++ = 0; }

/* exp without libm: x = k ln2 + r, |r| <= ln2/2, then a degree-13 Taylor series (rel. err < 1e-15) */
EXPORT double kexp(double x) {
    if (x != x) return x;
    if (x > 709.0) return 1.0 / 0.0;
    if (x < -745.0) return 0.0;
    double kf = x * 1.4426950408889634;
    int64_t k = (int64_t)(kf < 0 ? kf - 0.5 : kf + 0.5);
    double r = (x - (double)k * 0.6931471803691238) - (double)k * 1.9082149292705877e-10;
    double t = 1.0, s = 1.0;
    for (int i = 1; i <= 13; i++) { t *= r / i; s += t; }
    union { double d; uint64_t u; } p;
    if (k < -1022) { p.u = (uint64_t)(k + 54 + 1023) << 52; return s * p.d * 5.551115123125783e-17; }
    p.u = (uint64_t)(k + 1023) << 52;
    return s * p.d;
}

/* ---- random numbers: xoshiro256** (Blackman & Vigna) ------------------------------ */
typedef struct { uint64_t s[4]; } rng_t;
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t next64(rng_t *r) {
    uint64_t *s = r->s, out = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
    return out;
}
static inline double unif(rng_t *r) { return (double)(next64(r) >> 11) * 0x1.0p-53; }
static inline uint32_t below(rng_t *r, uint32_t m) { return (uint32_t)(((next64(r) >> 32) * (uint64_t)m) >> 32); }

/* ---- a set of dyad keys: a list (for uniform picks) and an open-addressing index ---- */
typedef struct { int32_t *key, *at, *list; uint32_t mask; int sh, cnt, cap; } set_t;

static inline uint32_t slot0(const set_t *s, int32_t k) { return ((uint32_t)k * 2654435761u) >> s->sh; }
static int set_init(set_t *s, int want) {
    int bits = 4;
    while ((1 << bits) < 2 * want) bits++;
    uint32_t size = 1u << bits;
    s->key = kalloc(4 * (size_t)size); s->at = kalloc(4 * (size_t)size); s->list = kalloc(2 * (size_t)size);
    if (!s->key || !s->at || !s->list) return 0;
    for (uint32_t x = 0; x < size; x++) s->key[x] = -1;
    s->mask = size - 1; s->sh = 32 - bits; s->cap = (int)(size / 2); s->cnt = 0;
    return 1;
}
static void set_drop(set_t *s) { kfree(s->key); kfree(s->at); kfree(s->list); }
static inline int32_t set_slot(const set_t *s, int32_t k) {
    for (uint32_t h = slot0(s, k);; h = (h + 1) & s->mask) {
        if (s->key[h] == k) return (int32_t)h;
        if (s->key[h] < 0) return -1;
    }
}
static inline int set_has(const set_t *s, int32_t k) { return set_slot(s, k) >= 0; }
static void set_put(set_t *s, int32_t k, int32_t at) {
    uint32_t h = slot0(s, k);
    while (s->key[h] >= 0) h = (h + 1) & s->mask;
    s->key[h] = k; s->at[h] = at;
}
static int set_add(set_t *s, int32_t k) {
    if (s->cnt == s->cap) {                    /* twice the size, the list order kept */
        set_t t;
        if (!set_init(&t, 2 * s->cap)) return 0;
        for (int x = 0; x < s->cnt; x++) { t.list[x] = s->list[x]; set_put(&t, s->list[x], x); }
        t.cnt = s->cnt;
        set_drop(s);
        *s = t;
    }
    set_put(s, k, s->cnt);
    s->list[s->cnt++] = k;
    return 1;
}
static void set_del(set_t *s, int32_t k) {
    int32_t h = set_slot(s, k), x = s->at[h];
    /* linear probing's backward-shift delete: later keys of the run move into the gap */
    uint32_t i = (uint32_t)h, j = i;
    for (;;) {
        j = (j + 1) & s->mask;
        if (s->key[j] < 0) break;
        uint32_t home = slot0(s, s->key[j]);
        if (i <= j ? (i < home && home <= j) : (i < home || home <= j)) continue;
        s->key[i] = s->key[j]; s->at[i] = s->at[j]; i = j;
    }
    s->key[i] = -1;
    int32_t last = s->list[--s->cnt];
    if (x < s->cnt) { s->list[x] = last; s->at[set_slot(s, last)] = x; }
}

/* ---- terms ------------------------------------------------------------------------ */
/* each term: type, k statistics, two integer parameters, offsets into data and idata */
typedef struct { int32_t type, k, a, b, doff, ioff; } term_t;
enum {
    T_EDGES, T_DYAD,       /* DYAD: table[(row code of i) * b + (column code of j)][k]; a, b: code counts */
    T_MUTUAL, T_ASYM, T_TRIANGLE, T_TTRIPLE, T_CTRIPLE,
    T_TWOPATH,             /* a: -1 m2star, 1 transitive, 0 intransitive */
    T_DEGREE,              /* a: 0 both (out rows), 1 in, 2 out; b: 1 if node weights w[n] follow T[n+1][k] */
    T_SP,                  /* a: the dyad's own weight (1 esp, 0 dsp, -1 nsp); b: 0 OTP 1 ITP 2 OSP 3 ISP;
                              F[n+2][k] then dF[n+1][k] */
    T_NET                  /* N(): the next b terms' statistics times X[network of i][a]; idata: networks */
};

typedef struct {
    int n, W, directed, nt, k;
    uint64_t *out, *inn;             /* bit rows; undirected: inn == out */
    const uint64_t *freeb;           /* free dyads' bit rows, or 0: every dyad is free */
    int32_t *outdeg, *indeg;
    set_t ties, sp;                  /* free ties; free dyads with a two-path (undirected: a shared partner) */
    const int32_t *freekeys; uint32_t nfree; double N;
    const term_t *terms; const int32_t *idata; const double *data; const double *eta;
    double *ch, *tmp, *delta;
    int32_t *hit;
    uint64_t *reach;
    rng_t R;
    int64_t s;
} st_t;

#define ROW(m, a) ((m) + (size_t)(a) * g->W)
static inline int has(const st_t *g, int a, int b) { return (g->out[(size_t)a * g->W + (b >> 6)] >> (b & 63)) & 1; }
static inline int is_free(const st_t *g, int a, int b) {
    return !g->freeb || ((g->freeb[(size_t)a * g->W + (b >> 6)] >> (b & 63)) & 1);
}
static inline void flip(st_t *g, int i, int j, int add) {
    g->out[(size_t)i * g->W + (j >> 6)] ^= 1ull << (j & 63);
    if (g->directed) g->inn[(size_t)j * g->W + (i >> 6)] ^= 1ull << (i & 63);
    else g->out[(size_t)j * g->W + (i >> 6)] ^= 1ull << (i & 63);
    int d = add ? 1 : -1;
    g->outdeg[i] += d;
    if (g->directed) g->indeg[j] += d; else g->outdeg[j] += d;
}
static inline int andcount(const uint64_t *x, const uint64_t *y, int W) {
    int c = 0;
    for (int w = 0; w < W; w++) c += __builtin_popcountll(x[w] & y[w]);
    return c;
}
/* two-paths a->k->b (undirected: shared partners) */
static inline int sp2(const st_t *g, int a, int b) { return andcount(ROW(g->out, a), ROW(g->inn, b), g->W); }
static inline int32_t key(const st_t *g, int a, int b) {
    if (!g->directed && a > b) { int t = a; a = b; b = t; }
    return a * g->n + b;
}
/* each set bit b of (x[w] & MASK), skipping b == skip */
#define EACH_BIT(x, MASK, skip, b, BODY) for (int w_ = 0; w_ < g->W; w_++) { uint64_t m_ = (x)[w_] & (MASK); \
    while (m_) { int b = (w_ << 6) + __builtin_ctzll(m_); m_ &= m_ - 1; if (b == (skip)) continue; BODY } }

static inline int triangle(const st_t *g, int i, int j, int which) {
    const uint64_t *oi = ROW(g->out, i), *oj = ROW(g->out, j), *ni = ROW(g->inn, i), *nj = ROW(g->inn, j);
    if (!g->directed) return andcount(oi, oj, g->W);
    if (which == 2) return andcount(oj, ni, g->W);                                  /* ctriple */
    int t = andcount(oi, oj, g->W) + andcount(ni, nj, g->W) + andcount(oi, nj, g->W);  /* ttriple */
    return which == 1 ? t : t + andcount(oj, ni, g->W);
}

/* partners by kind of the ordered pair (a, b): OTP a->k->b, ITP b->k->a, OSP a->k b->k, ISP k->a k->b */
static inline int spk(const st_t *g, int kind, int a, int b) {
    switch (kind) {
    case 0: return andcount(ROW(g->out, a), ROW(g->inn, b), g->W);
    case 1: return andcount(ROW(g->out, b), ROW(g->inn, a), g->W);
    case 2: return andcount(ROW(g->out, a), ROW(g->out, b), g->W);
    default: return andcount(ROW(g->inn, a), ROW(g->inn, b), g->W);
    }
}

/* the dyads (c, b) (first) or (b, c) whose partners the tie i->j adds to, b in cand less `skip`,
   kept to ties (own 1) or non-ties (own -1): each adds dF[its partners now] */
static void sp_group(const st_t *g, int kind, int own, const uint64_t *cand, int skip, int c, int first,
                     const double *dF, int k, double *ch) {
    const uint64_t *tied = first ? ROW(g->out, c) : ROW(g->inn, c);
    for (int w = 0; w < g->W; w++) {
        uint64_t m = cand[w] & (own == 1 ? tied[w] : own == -1 ? ~tied[w] : ~0ull);
        while (m) {
            int b = (w << 6) + __builtin_ctzll(m);
            m &= m - 1;
            if (b == skip) continue;
            const double *d = dF + (size_t)(first ? spk(g, kind, c, b) : spk(g, kind, b, c)) * k;
            for (int x = 0; x < k; x++) ch[x] += d[x];
        }
    }
}

/* the change of terms[t] (and the terms it wraps) for adding i->j, absent from g; the next term */
static int term_change(st_t *g, int t, int i, int j, double *ch) {
    const term_t *T = g->terms + t;
    const double *D = g->data + T->doff;
    const int32_t *I = g->idata + T->ioff;
    int n = g->n, k = T->k;
    switch (T->type) {
    case T_EDGES: ch[0] = 1.0; break;
    case T_DYAD: {
        const double *row = D + ((size_t)I[i] * T->b + I[n + j]) * k;
        for (int x = 0; x < k; x++) ch[x] = row[x];
        break;
    }
    case T_MUTUAL: ch[0] = has(g, j, i); break;
    case T_ASYM: ch[0] = 1 - 2 * has(g, j, i); break;
    case T_TRIANGLE: ch[0] = triangle(g, i, j, 0); break;
    case T_TTRIPLE: ch[0] = triangle(g, i, j, 1); break;
    case T_CTRIPLE: ch[0] = triangle(g, i, j, 2); break;
    case T_TWOPATH: {
        int m2 = g->outdeg[j] + g->indeg[i] - 2 * has(g, j, i);
        ch[0] = T->a < 0 ? m2 : T->a ? triangle(g, i, j, 1) : m2 - triangle(g, i, j, 1);
        break;
    }
    case T_DEGREE: {
        const double *w = T->b ? D + (size_t)(n + 1) * k : 0;
        for (int x = 0; x < k; x++) ch[x] = 0;
        for (int side = 0; side < 2; side++) {
            int v, d;
            if (T->a == 1) { if (!side) continue; v = j; d = g->indeg[j]; }
            else if (T->a == 2) { if (side) continue; v = i; d = g->outdeg[i]; }
            else { v = side ? j : i; d = g->outdeg[v]; }
            double s = w ? w[v] : 1.0;
            for (int x = 0; x < k; x++) ch[x] += D[(size_t)d * k + x] * s;
        }
        break;
    }
    case T_SP: {
        int kind = g->directed ? T->b : 0, own = T->a;
        const double *F = D, *dF = D + (size_t)(n + 2) * k;
        const double *f = F + (size_t)spk(g, kind, i, j) * k;
        for (int x = 0; x < k; x++) ch[x] = own * f[x];
        /* as SharedPartners.fast's groups */
        if (kind == 0) {
            sp_group(g, 0, own, ROW(g->out, j), i, i, 1, dF, k, ch);
            sp_group(g, 0, own, ROW(g->inn, i), j, j, 0, dF, k, ch);
        } else if (kind == 1) {
            sp_group(g, 1, own, ROW(g->out, j), i, i, 0, dF, k, ch);
            sp_group(g, 1, own, ROW(g->inn, i), j, j, 1, dF, k, ch);
        } else {
            const uint64_t *x = kind == 2 ? ROW(g->inn, j) : ROW(g->out, i);
            int c = kind == 2 ? i : j, skip = kind == 2 ? i : j;
            sp_group(g, kind, own, x, skip, c, 1, dF, k, ch);
            sp_group(g, kind, own, x, skip, c, 0, dF, k, ch);
        }
        break;
    }
    case T_NET: {
        int q = T->a, nb = 0, u = t + 1;
        double *b = g->tmp;
        for (int x = 0; x < T->b; x++) { int kx = g->terms[u].k; u = term_change(g, u, i, j, b + nb); nb += kx; }
        const double *X = D + (size_t)I[i] * q;
        for (int s = 0; s < nb; s++)
            for (int c = 0; c < q; c++) ch[s * q + c] = b[s] * X[c];
        return u;
    }
    }
    return t + 1;
}

static void change(st_t *g, int i, int j) {
    double *ch = g->ch;
    for (int t = 0; t < g->nt;) { int u = term_change(g, t, i, j, ch); ch += g->terms[t].k; t = u; }
}

/* the free dyads whose only two-path the tie i->j would be (g lacks i->j) */
static int hits(const st_t *g, int i, int j) {
    int32_t *hit = g->hit;
    int h = 0;
    if (g->directed) {
        EACH_BIT(ROW(g->out, j), ~0ull, i, b, if (!sp2(g, i, b) && is_free(g, i, b)) hit[h++] = key(g, i, b);)
        EACH_BIT(ROW(g->inn, i), ~0ull, j, b, if (!sp2(g, b, j) && is_free(g, b, j)) hit[h++] = key(g, b, j);)
    } else {
        EACH_BIT(ROW(g->out, j), ~0ull, i, b, if (!sp2(g, i, b) && is_free(g, i, b)) hit[h++] = key(g, i, b);)
        EACH_BIT(ROW(g->out, i), ~0ull, j, b, if (!sp2(g, j, b) && is_free(g, j, b)) hit[h++] = key(g, j, b);)
    }
    return h;
}

static inline double q(const st_t *g, int e, int m, int in_sp, int remove) {
    double N = g->N, tnt = remove ? (0.5 / e + 0.5 / N) : (e > 0 ? 0.5 / N : 1.0 / N);
    return m == 0 ? tnt : (1 - TRI_FOCUS) * tnt + TRI_FOCUS * in_sp / m;
}

/* A chain on n nodes from the ties `edges` (keys a * n + b; undirected a < b). freeb: the free
   dyads' bit rows (n rows of (n + 63) / 64 words; undirected: symmetric), or 0 if every dyad is
   free; freekeys: the nfree free dyads' keys (unused when freeb is 0). terms / idata / data: the
   model (see term_t); eta: the statistics' weights, inf and -inf allowed. The inputs must
   outlive the chain. Returns 0 if memory runs out. */
EXPORT void *ergm_new(int n, int directed, int nedges, const int32_t *edges, const uint64_t *freeb, int nfree,
                      const int32_t *freekeys, int nt, const term_t *terms, const int32_t *idata, const double *data,
                      const double *eta, uint32_t seed_lo, uint32_t seed_hi) {
    st_t *g = kalloc(sizeof(st_t));
    if (!g) return 0;
    zero(g, sizeof(st_t));
    g->n = n; g->directed = directed; g->W = (n + 63) / 64; g->nt = nt;
    g->terms = terms; g->idata = idata; g->data = data; g->eta = eta; g->freeb = freeb; g->freekeys = freekeys;
    int k = 0;
    for (int t = 0; t < nt; t += terms[t].type == T_NET ? 1 + terms[t].b : 1) k += terms[t].k;
    g->k = k;
    size_t rows = (size_t)g->W * n;
    g->out = kalloc(8 * rows * (directed ? 2 : 1));
    g->outdeg = kalloc(4 * (size_t)n * 2);
    g->ch = kalloc(8 * (size_t)(k + 1)); g->tmp = kalloc(8 * (size_t)(k + 1)); g->delta = kalloc(8 * (size_t)(k + 1));
    g->hit = kalloc(4 * (size_t)(2 * n + 2));
    g->reach = kalloc(8 * (size_t)g->W);
    if (!g->out || !g->outdeg || !g->ch || !g->tmp || !g->delta || !g->hit || !g->reach) return 0;
    g->inn = directed ? g->out + rows : g->out;
    g->indeg = g->outdeg + n;
    zero(g->out, 8 * rows * (directed ? 2 : 1));
    zero(g->outdeg, 4 * (size_t)n * 2);
    zero(g->delta, 8 * (size_t)(k + 1));
    g->N = freeb ? (double)nfree : directed ? (double)n * (n - 1) : (double)n * (n - 1) / 2;
    g->nfree = freeb ? (uint32_t)nfree : 0;
    int free_ties = 0;
    for (int e = 0; e < nedges; e++) {
        int a = edges[e] / n, b = edges[e] % n;
        if (!has(g, a, b)) { flip(g, a, b, 1); free_ties += is_free(g, a, b); }
    }
    if (!set_init(&g->ties, free_ties + 8)) return 0;
    for (int e = 0; e < nedges; e++) {
        int a = edges[e] / n, b = edges[e] % n;
        if (is_free(g, a, b) && !set_has(&g->ties, key(g, a, b)) && !set_add(&g->ties, key(g, a, b))) return 0;
    }
    /* the free dyads with a two-path, from each node's two-step reach */
    if (!set_init(&g->sp, 64)) return 0;
    for (int a = 0; a < n; a++) {
        uint64_t *r = g->reach;
        for (int w = 0; w < g->W; w++) r[w] = 0;
        EACH_BIT(ROW(g->out, a), ~0ull, -1, x, for (int w = 0; w < g->W; w++) r[w] |= ROW(g->out, x)[w];)
        EACH_BIT(r, ~0ull, a, b, if ((directed || a < b) && is_free(g, a, b) && !set_add(&g->sp, key(g, a, b))) return 0;)
    }
    uint64_t seed = (uint64_t)seed_hi << 32 | seed_lo;
    g->R = (rng_t){{seed ^ 0x9E3779B97F4A7C15ull, seed * 0xBF58476D1CE4E5B9ull + 1, 0x94D049BB133111EBull,
                    0x2545F4914F6CDD1Dull}};
    for (int x = 0; x < 16; x++) next64(&g->R);
    return g;
}

EXPORT void ergm_free(void *st) {
    st_t *g = st;
    if (!g) return;
    set_drop(&g->ties); set_drop(&g->sp);
    kfree(g->out); kfree(g->outdeg); kfree(g->ch); kfree(g->tmp); kfree(g->delta); kfree(g->hit); kfree(g->reach);
    kfree(g);
}

/* `steps` more toggles; after every `every` steps of the chain (0: never) a row of the
   statistics' change from the start goes to out. Returns the rows written, -1 if the free
   ties pass cap (cap < 0: no cap; the density guard), -2 if memory ran out. */
EXPORT int ergm_run(void *st, int steps, int every, double *out, int cap) {
    st_t *g = st;
    int n = g->n, K = g->k, rows = 0;
    const double *eta = g->eta;
    for (int s = 0; s < steps; s++) {
        int e = g->ties.cnt, m = g->sp.cnt, i, j;
        int32_t kk;
        double r = unif(&g->R);
        if (m) r = (r - TRI_FOCUS) / (1 - TRI_FOCUS);
        if (r < 0) kk = g->sp.list[below(&g->R, (uint32_t)m)];
        else if (r < 0.5 && e) kk = g->ties.list[below(&g->R, (uint32_t)e)];
        else if (g->freeb) kk = g->freekeys[below(&g->R, g->nfree)];
        else {
            i = (int)below(&g->R, (uint32_t)n);
            j = (int)below(&g->R, (uint32_t)(n - 1));
            if (j >= i) j++;
            kk = key(g, i, j);
        }
        i = kk / n; j = kk % n;
        int on = has(g, i, j);
        if (on) flip(g, i, j, 0);
        int h = hits(g, i, j);
        int m2 = on ? m - h : m + h, in_sp = set_has(&g->sp, kk);
        change(g, i, j);
        double sc = 0;
        for (int t = 0; t < K; t++) if (g->ch[t] != 0) sc += eta[t] * g->ch[t];   /* inf * 0 counts as 0 */
        if (sc != sc) sc = -1.0 / 0.0;              /* inf and -inf offsets meet: as ergm._scorer */
        double ratio = on ? q(g, e - 1, m2, in_sp, 0) / q(g, e, m, in_sp, 1) : q(g, e + 1, m2, in_sp, 1) / q(g, e, m, in_sp, 0);
        if (kexp(on ? -sc : sc) * ratio > unif(&g->R)) {
            for (int x = 0; x < h; x++)
                if (on) set_del(&g->sp, g->hit[x]);
                else if (!set_add(&g->sp, g->hit[x])) return -2;
            if (on) {
                for (int t = 0; t < K; t++) g->delta[t] -= g->ch[t];
                set_del(&g->ties, kk);
            } else {
                flip(g, i, j, 1);
                for (int t = 0; t < K; t++) g->delta[t] += g->ch[t];
                if (!set_add(&g->ties, kk)) return -2;
                if (cap >= 0 && g->ties.cnt > cap) return -1;
            }
        } else if (on) flip(g, i, j, 1);
        g->s++;
        if (every && g->s % every == 0) {
            for (int t = 0; t < K; t++) out[(size_t)rows * K + t] = g->delta[t];
            rows++;
        }
    }
    return rows;
}

EXPORT void ergm_delta(void *st, double *out) {
    st_t *g = st;
    for (int t = 0; t < g->k; t++) out[t] = g->delta[t];
}

/* the free ties' keys into out (if not 0); returns their count */
EXPORT int ergm_ties(void *st, int32_t *out) {
    st_t *g = st;
    if (out) for (int x = 0; x < g->ties.cnt; x++) out[x] = g->ties.list[x];
    return g->ties.cnt;
}

/* for tests: the change statistics of adding i->j to the chain's network without it */
EXPORT void ergm_change(void *st, int i, int j, double *out) {
    st_t *g = st;
    int on = has(g, i, j);
    if (on) flip(g, i, j, 0);
    change(g, i, j);
    if (on) flip(g, i, j, 1);
    for (int t = 0; t < g->k; t++) out[t] = g->ch[t];
}
