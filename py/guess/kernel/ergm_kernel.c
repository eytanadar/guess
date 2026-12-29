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

#ifdef _MSC_VER                 /* Windows' cl.exe: its intrinsics; it rejects 1.0 / 0.0 */
#include <math.h>
#include <intrin.h>
#define EXPORT __declspec(dllexport)
#define POPCOUNT(x) ((int)__popcnt64(x))
static __inline int CTZ(uint64_t x) { unsigned long i; _BitScanForward64(&i, x); return (int)i; }
#define KINF HUGE_VAL
#define KNAN NAN
#define KSQRT sqrt
#else
#ifdef _WIN32                   /* MinGW gcc or clang */
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif
#define POPCOUNT(x) __builtin_popcountll(x)
#define CTZ(x) __builtin_ctzll(x)
#define KINF __builtin_inf()
#define KNAN __builtin_nan("")
#define KSQRT __builtin_sqrt
#endif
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
    if (x > 709.0) return KINF;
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
static inline double unif(rng_t *r) { return (double)(next64(r) >> 11) * (1.0 / 9007199254740992.0); }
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
    T_NET,                 /* N(): the next b entries' statistics times X[network of i][a]; idata: networks */
    T_SUM,                 /* Sum(): W (k x a) times the next b entries' a statistics */
    T_DYADR = 21,          /* as T_DYAD, the table's rows 2k wide: the first k without the tie j->i, then with it */
    T_PSP = 22,            /* undirected dsp over the pairs within a node set (gwb1nsp, gwb2nsp): F, dF as T_SP,
                              then in[n] (0/1) */
    T_BNM = 23             /* b1nodematch / b2nodematch, undirected: F[n+1] of the count; idata mode[n], value code[n]
                              (-1: none) */
};
#define WRAPS(type) ((type) == T_NET || (type) == T_SUM)
enum { P_TNT, P_EDGES, P_DEGREES };    /* proposals: tie / no-tie, tie count kept, degrees kept */

typedef struct {
    int n, W, directed, nt, k;
    uint64_t *out, *inn;             /* bit rows; undirected: inn == out */
    const uint64_t *freeb;           /* free dyads' bit rows, or 0: every dyad is free */
    int32_t *outdeg, *indeg;
    set_t ties, sp;                  /* free ties; free dyads with a two-path (undirected: a shared partner) */
    const int32_t *freekeys; uint32_t nfree; double N;
    const term_t *terms; const int32_t *idata; const double *data; const double *eta;
    double *ch, *tmp, *delta, *acc;
    int32_t *hit, *scr;              /* scr[t]: where wrapper entry t keeps its bases' changes in tmp */
    int prop;
    const double *bd;                /* degree bounds minout[n], maxout[n], minin[n], maxin[n], or 0 */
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
    for (int w = 0; w < W; w++) c += POPCOUNT(x[w] & y[w]);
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
    while (m_) { int b = (w_ << 6) + CTZ(m_); m_ &= m_ - 1; if (b == (skip)) continue; BODY } }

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
            int b = (w << 6) + CTZ(m);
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
    case T_DYAD: case T_DYADR: {
        const double *row = D + ((size_t)I[i] * T->b + I[n + j]) * k;
        if (T->type == T_DYADR) row += ((size_t)I[i] * T->b + I[n + j]) * k + (has(g, j, i) ? k : 0);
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
    case T_PSP: {                  /* as PairSP.one: pairs (i, b), b ~ j, and (j, b), b ~ i, both ends in the set */
        const double *dF = D + (size_t)(n + 2) * k, *in = dF + (size_t)(n + 1) * k;
        for (int x = 0; x < k; x++) ch[x] = 0;
        for (int side = 0; side < 2; side++) {
            int a = side ? j : i, c = side ? i : j;
            if (in[a] == 0) continue;
            EACH_BIT(ROW(g->out, c), ~0ull, a, b, if (in[b] != 0) {
                const double *d = dF + (size_t)spk(g, 0, a, b) * k;
                for (int x = 0; x < k; x++) ch[x] += d[x];
            })
        }
        break;
    }
    case T_BNM: {                  /* as BNodeMatch.one: m the end in the mode, F[c's neighbours with m's value] */
        int m = I[i] ? i : j, c = m == i ? j : i, cm = I[n + m], cnt = 0;
        ch[0] = 0;
        if (!I[m] || I[c]) break;
        if (cm >= 0) EACH_BIT(ROW(g->out, c), ~0ull, m, b, cnt += I[n + b] == cm;)
        ch[0] = D[cnt];
        break;
    }
    case T_NET: case T_SUM: {
        int q = T->a, nb = 0, u = t + 1;
        double *b = g->tmp + g->scr[t];
        while (u < t + 1 + T->b) { int kx = g->terms[u].k; u = term_change(g, u, i, j, b + nb); nb += kx; }
        if (T->type == T_SUM) {
            for (int r = 0; r < k; r++) {
                double s = 0;
                for (int c = 0; c < q; c++) s += D[(size_t)r * q + c] * b[c];
                ch[r] = s;
            }
            return u;
        }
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
    int k = 0, all = 0;
    for (int t = 0; t < nt; t += WRAPS(terms[t].type) ? 1 + terms[t].b : 1) k += terms[t].k;
    g->k = k;
    g->scr = kalloc(4 * (size_t)nt + 4);
    if (!g->scr) return 0;
    for (int t = 0; t < nt; t++) {                  /* room for the statistics of all the entries it wraps */
        g->scr[t] = all;
        if (WRAPS(terms[t].type)) for (int u = t + 1; u <= t + terms[t].b; u++) all += terms[u].k;
    }
    size_t rows = (size_t)g->W * n;
    g->out = kalloc(8 * rows * (directed ? 2 : 1));
    g->outdeg = kalloc(4 * (size_t)n * 2);
    g->ch = kalloc(8 * (size_t)(k + 1)); g->tmp = kalloc(8 * (size_t)(all + 1)); g->delta = kalloc(8 * (size_t)(k + 1));
    g->acc = kalloc(8 * (size_t)(k + 1));
    g->hit = kalloc(4 * (size_t)(2 * n + 2));
    g->reach = kalloc(8 * (size_t)g->W);
    if (!g->out || !g->outdeg || !g->ch || !g->tmp || !g->delta || !g->acc || !g->hit || !g->reach) return 0;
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
    kfree(g->out); kfree(g->outdeg); kfree(g->ch); kfree(g->tmp); kfree(g->delta); kfree(g->acc); kfree(g->scr); kfree(g->hit); kfree(g->reach);
    kfree(g);
}

/* how statnet's constraints restrict the chain: the proposal (P_*) and degree bounds (0: none);
   bounds must outlive the chain, and the starting network must be within them */
EXPORT void ergm_constrain(void *st, int prop, const double *bounds) {
    st_t *g = st;
    g->prop = prop; g->bd = bounds;
}

static double score(const st_t *g, const double *ch) {
    double sc = 0;
    for (int t = 0; t < g->k; t++) if (ch[t] != 0) sc += g->eta[t] * ch[t];   /* inf * 0 counts as 0 */
    return sc != sc ? -KINF : sc;          /* inf and -inf offsets meet: as ergm._scorer */
}

/* degrees as if i->j were toggled by d (1 add, -1 remove) */
static void deg_add(st_t *g, int i, int j, int d) {
    g->outdeg[i] += d;
    if (g->directed) g->indeg[j] += d; else g->outdeg[j] += d;
}
static int bd_bad(const st_t *g, int v) {
    const double *b = g->bd;
    int n = g->n;
    return g->outdeg[v] < b[v] || g->outdeg[v] > b[n + v] ||
           (g->directed && (g->indeg[v] < b[2 * n + v] || g->indeg[v] > b[3 * n + v]));
}
/* whether removing the ties off[] and adding on[] (dyad keys, c of each) keeps every degree in bounds */
static int bd_ok(st_t *g, int c, const int32_t *off, const int32_t *on) {
    if (!g->bd) return 1;
    int n = g->n, bad = 0;
    for (int x = 0; x < c; x++) { deg_add(g, off[x] / n, off[x] % n, -1); deg_add(g, on[x] / n, on[x] % n, 1); }
    for (int x = 0; x < c && !bad; x++)
        bad = bd_bad(g, off[x] / n) || bd_bad(g, off[x] % n) || bd_bad(g, on[x] / n) || bd_bad(g, on[x] % n);
    for (int x = 0; x < c; x++) { deg_add(g, off[x] / n, off[x] % n, 1); deg_add(g, on[x] / n, on[x] % n, -1); }
    return !bad;
}

static inline int32_t any_free(st_t *g) {
    if (g->freeb) return g->freekeys[below(&g->R, g->nfree)];
    int i = (int)below(&g->R, (uint32_t)g->n), j = (int)below(&g->R, (uint32_t)(g->n - 1));
    if (j >= i) j++;
    return key(g, i, j);
}

/* one tie / no-tie step (with the shared-partner share); 0, or -1 past cap, -2 out of memory */
static int tnt_step(st_t *g, int cap) {
    int n = g->n, K = g->k, e = g->ties.cnt, m = g->sp.cnt, i, j;
    int32_t kk;
    double r = unif(&g->R);
    if (m) r = (r - TRI_FOCUS) / (1 - TRI_FOCUS);
    if (r < 0) kk = g->sp.list[below(&g->R, (uint32_t)m)];
    else if (r < 0.5 && e) kk = g->ties.list[below(&g->R, (uint32_t)e)];
    else kk = any_free(g);
    i = kk / n; j = kk % n;
    int on = has(g, i, j);
    if (g->bd) {
        deg_add(g, i, j, on ? -1 : 1);
        int bad = bd_bad(g, i) || bd_bad(g, j);
        deg_add(g, i, j, on ? 1 : -1);
        if (bad) return 0;
    }
    if (on) flip(g, i, j, 0);
    int h = hits(g, i, j);
    int m2 = on ? m - h : m + h, in_sp = set_has(&g->sp, kk);
    change(g, i, j);
    double sc = score(g, g->ch);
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
    return 0;
}

/* one step of a symmetric swap proposal, accepted with min(1, exp(eta . change)), as
   ergm._simulate_swaps: edges, a free tie and a free non-tie trade places; degrees, ties a-b
   and c-d become a-d and c-b (undirected: c-d either way round). 0, or -2 out of memory */
static int swap_step(st_t *g) {
    int n = g->n, K = g->k, e = g->ties.cnt, c = 0;
    int32_t off[2], on[2];
    if (g->prop == P_EDGES) {
        if (e > 0 && e < g->N) {
            off[0] = g->ties.list[below(&g->R, (uint32_t)e)];
            for (int x = 0; x < 50; x++) {            /* a free non-tie, uniformly */
                int32_t kk = any_free(g);
                if (!has(g, kk / n, kk % n)) { on[0] = kk; c = 1; break; }
            }
        }
    } else if (e >= 2) {
        int32_t t1 = g->ties.list[below(&g->R, (uint32_t)e)], t2 = g->ties.list[below(&g->R, (uint32_t)e)];
        int a = t1 / n, b = t1 % n, cc = t2 / n, d = t2 % n;
        if (!g->directed && unif(&g->R) < 0.5) { int t = cc; cc = d; d = t; }
        if (a != b && a != cc && a != d && b != cc && b != d && cc != d && is_free(g, a, d) && is_free(g, cc, b) &&
            !has(g, a, d) && !has(g, cc, b)) {
            off[0] = t1; off[1] = t2; on[0] = key(g, a, d); on[1] = key(g, cc, b); c = 2;
        }
    }
    if (!c || !bd_ok(g, c, off, on)) return 0;
    double *acc = g->acc;
    for (int t = 0; t < K; t++) acc[t] = 0;
    for (int x = 0; x < c; x++) {
        flip(g, off[x] / n, off[x] % n, 0);
        change(g, off[x] / n, off[x] % n);
        for (int t = 0; t < K; t++) acc[t] -= g->ch[t];
    }
    for (int x = 0; x < c; x++) {
        change(g, on[x] / n, on[x] % n);
        for (int t = 0; t < K; t++) acc[t] += g->ch[t];
        flip(g, on[x] / n, on[x] % n, 1);
    }
    if (kexp(score(g, acc)) > unif(&g->R)) {
        for (int t = 0; t < K; t++) g->delta[t] += acc[t];
        for (int x = 0; x < c; x++) { set_del(&g->ties, off[x]); if (!set_add(&g->ties, on[x])) return -2; }
    } else {
        for (int x = 0; x < c; x++) flip(g, on[x] / n, on[x] % n, 0);
        for (int x = 0; x < c; x++) flip(g, off[x] / n, off[x] % n, 1);
    }
    return 0;
}

/* `steps` more steps; after every `every` steps of the chain (0: never) a row of the
   statistics' change from the start goes to out. Returns the rows written, -1 if the free
   ties pass cap (cap < 0: no cap; the density guard), -2 if memory ran out. */
EXPORT int ergm_run(void *st, int steps, int every, double *out, int cap) {
    st_t *g = st;
    int K = g->k, rows = 0;
    for (int s = 0; s < steps; s++) {
        int r = g->prop == P_TNT ? tnt_step(g, cap) : swap_step(g);
        if (r < 0) return r;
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

/* MPLE design: for each dyad keys[x], the change statistics of adding it to the chain's network
   without it, then its tie (0 or 1). The distinct rows (k + 1 doubles: statistics, tie) go to
   rows, how many dyads have each to counts. Returns the number of distinct rows, -2 if memory
   ran out. */
EXPORT int ergm_mple(void *st, int nkeys, const int32_t *keys, double *rows, double *counts) {
    st_t *g = st;
    int K = g->k, R = K + 1, bits = 4, u = 0;
    while ((1 << bits) < 2 * nkeys) bits++;
    uint32_t mask = (1u << bits) - 1;
    int32_t *slot = kalloc(4 * ((size_t)mask + 1));
    if (!slot) return -2;
    for (uint32_t x = 0; x <= mask; x++) slot[x] = -1;
    for (int x = 0; x < nkeys; x++) {
        int i = keys[x] / g->n, j = keys[x] % g->n, on = has(g, i, j);
        if (on) flip(g, i, j, 0);
        change(g, i, j);
        if (on) flip(g, i, j, 1);
        double *r = rows + (size_t)u * R;
        uint64_t h = 1469598103934665603ull;
        for (int t = 0; t < R; t++) {
            r[t] = (t < K ? g->ch[t] : on) + 0.0;          /* + 0.0: -0 and 0 hash alike */
            union { double d; uint64_t u; } b = {r[t]};
            h = (h ^ b.u) * 1099511628211ull;
        }
        uint32_t s = (uint32_t)(h ^ h >> 32) & mask;
        for (;; s = (s + 1) & mask) {
            if (slot[s] < 0) { slot[s] = u; counts[u++] = 1; break; }
            const double *o = rows + (size_t)slot[s] * R;
            int t = 0;
            while (t < R && o[t] == r[t]) t++;
            if (t == R) { counts[slot[s]] += 1; break; }
        }
    }
    kfree(slot);
    return u;
}

/* ==== valued (count) and rank ERGMs: ergm.py's _simulate_valued and ergmrank.simulate_order ==== */
/* term types after T_SUM; data/idata as for the binary terms */
enum {
    T_VDYAD = 12,          /* sum over dyads of f(y_ij) M[i, j]: a f's kind, data f's 4 parameters then M's
                              table as T_DYAD's (b: its column code count, 0 for M = 1); idata codes */
    T_VMUTUAL,             /* a: 0 min, 1 nabsdiff, 2 product, 3 geometric */
    T_VTRANS,              /* a: bit 0 twopath geomean (else min), bit 1 affect geomean, bit 2 combine sum (else
                              max), bit 3 cyclical */
    T_VCOVAR,              /* a: 1 in-values (else out), b: bit 0 center, bit 1 sqrt */
    T_VBIN,                /* B(): statistics a..a+k-1 of the binary terms on the dyads passing the test */
    T_RDEF, T_RNONC,       /* rank terms; RNONC a: 0 all, 1 local1, 2 local2 / localAND, 3 thresholds (data:
                              the cuts, descending), 4 geometric (data: par) */
    T_RINCON,              /* data: W[n][n][n], then x's comparisons Xc[n][n][n] */
    T_RCOV                 /* data: X[n][n]; the change of sum I[a, j, k] (X[a, j] - X[a, k]) */
};
enum { F_POW, F_NONZERO, F_GE, F_LE, F_GT, F_EQ, F_IN, F_LGAMMA };     /* VDYAD's f and B()'s test */
enum { R_POIS, R_BINOM, R_GEOM, R_UNIF, R_ORDER };                     /* references */


/* log without libm: x = m 2^e, m in [sqrt(1/2), sqrt(2)), log m = 2 atanh((m - 1) / (m + 1)) */
double klog(double x) {      /* not static: stats_kernel.c uses it */
    if (!(x > 0)) return x == 0 ? -KINF : KNAN;
    if (x > 1.7976931348623157e308) return x;
    union { double d; uint64_t u; } p = {x};
    int e = (int)((p.u >> 52) & 0x7ff);
    if (!e) { p.d *= 18014398509481984.0; e = (int)((p.u >> 52) & 0x7ff) - 54; }
    e -= 1023;
    p.u = (p.u & 0x000fffffffffffffull) | 0x3ff0000000000000ull;
    double m = p.d;
    if (m > 1.4142135623730951) { m *= 0.5; e++; }
    double s = (m - 1) / (m + 1), s2 = s * s, t = s, sum = 0;
    for (int i = 1; i < 32; i += 2) { sum += t / i; t *= s2; }
    return 2 * sum + e * 0.6931471803691238 + e * 1.9082149292705877e-10;
}
/* y^p as numpy's float power: whole p by multiplying (exact on counts) */
static double kpow(double y, double p) {
    if (p == (double)(int64_t)p && p > -64 && p < 64) {
        double r = 1, b = y;
        for (int64_t q = (int64_t)(p < 0 ? -p : p); q; q >>= 1, b *= b) if (q & 1) r *= b;
        return p < 0 ? 1 / r : r;
    }
    if (y == 0) return p > 0 ? 0 : KINF;
    return y < 0 ? KNAN : kexp(p * klog(y));
}
/* log(y!) for whole y >= 0: summed logs, then Stirling's series (its next term < 1e-16 there) */
static double lg1(double y) {
    if (y < 64) { double s = 0; for (int m = 2; m <= (int)y; m++) s += klog(m); return s; }
    double z = y + 1, z2 = z * z;
    return (z - 0.5) * klog(z) - z + 0.91893853320467274 + (1 / 12.0 - (1 / 360.0 - (1 / 1260.0 - 1 / (1680.0 * z2)) / z2) / z2) / z;
}
static double fval(int kind, const double *p, double y) {
    switch (kind) {
    case F_POW: return p[0] == 1 ? y : kpow(y, p[0]);
    case F_NONZERO: return y != 0;
    case F_GE: return y >= p[0];
    case F_LE: return y <= p[0];
    case F_GT: return y > p[0];
    case F_EQ: return (y > p[0] ? y - p[0] : p[0] - y) <= p[1];
    case F_IN: return (p[2] != 0 ? y > p[0] : y >= p[0]) && (p[3] != 0 ? y < p[1] : y <= p[1]);
    default: return lg1(y);
    }
}

typedef struct {
    int n, directed, nt, k, ref;
    double lo, hi, trials;
    double *Y;                         /* values, row-major n x n (undirected: symmetric) */
    set_t nz;                          /* free dyads with a nonzero value */
    const int32_t *freekeys; uint32_t nfree;
    const term_t *terms; const int32_t *idata; const double *data; const double *eta;
    double *ch, *delta, *state, *bch;  /* state: VCOVAR's running sums; bch: the binary terms' changes */
    int32_t *soff, *pa, *pb;           /* where each term's state starts; VTRANS's pairs */
    st_t *bin; double *beta; int tkind; double tpar[4];   /* B(): the network of dyads passing the test */
    int32_t *egos, *eoff, negos;       /* rank: egos with two or more free alters, their alters' keys */
    unsigned char *cmp; int32_t *S;    /* rank: comparisons C3, and their sums over egos S[x][y] */
    int32_t *px, *py, *pd, np;         /* rank: the comparisons of a swap */
    double *w0;                        /* rank: weights */
    rng_t R;
    int64_t s;
} vt_t;

#define YV(a, b) g->Y[(size_t)(a) * g->n + (b)]
static double logh(const vt_t *g, double v) {
    if (g->ref == R_POIS) return -lg1(v);
    if (g->ref == R_BINOM) return lg1(g->trials) - lg1(v) - lg1(g->trials - v);
    return 0;
}
static inline double tp2(int geo, double a, double b) { return geo ? KSQRT(a * b) : (a < b ? a : b); }
static double mutualf(int form, double a, double b) {
    switch (form) {
    case 0: return a < b ? a : b;
    case 1: return a > b ? b - a : a - b;
    case 2: return a * b;
    default: return KSQRT(a * b);
    }
}
/* VTRANS's c_ab: combine over k of twopath(Z_ak, Z_kb), Z = Y (cyclical: Y transposed) */
static double tcomb(const vt_t *g, int code, int a, int b) {
    int n = g->n, cyc = code >> 3 & 1, sum = code >> 2 & 1, geo = code & 1;
    double c = 0;
    for (int k = 0; k < n; k++) {
        double x = cyc ? YV(k, a) : YV(a, k), y = cyc ? YV(b, k) : YV(k, b);
        if (x == 0 || y == 0) continue;               /* values are at least 0: adds nothing */
        double t = tp2(geo, x, y);
        if (sum) c += t; else if (t > c) c = t;
    }
    return c;
}
static double vtrans(vt_t *g, int code, int i, int j, double v) {
    int n = g->n, np = 1, aff = code >> 1 & 1;
    int32_t *pa = g->pa, *pb = g->pb;
    pa[0] = i; pb[0] = j;               /* the pairs whose c can change, as _TransChain.score's hit set */
    if (!g->directed) {
        for (int x = 0; x < n; x++) {
            if (x != i && YV(j, x) != 0) { pa[np] = i; pb[np++] = x; }
            if (x != j && YV(i, x) != 0) { pa[np] = j; pb[np++] = x; }
        }
    } else if (code >> 3 & 1) {
        for (int x = 0; x < n; x++) {
            if (x != j && YV(x, i) != 0) { pa[np] = j; pb[np++] = x; }
            if (x != i && YV(j, x) != 0) { pa[np] = x; pb[np++] = i; }
        }
    } else {
        for (int x = 0; x < n; x++) {
            if (x != i && YV(j, x) != 0) { pa[np] = i; pb[np++] = x; }
            if (x != j && YV(x, i) != 0) { pa[np] = x; pb[np++] = j; }
        }
    }
    double d = 0, old = YV(i, j);
    for (int p = 0; p < np; p++) d -= tp2(aff, YV(pa[p], pb[p]), tcomb(g, code, pa[p], pb[p]));
    YV(i, j) = v; if (!g->directed) YV(j, i) = v;
    for (int p = 0; p < np; p++) d += tp2(aff, YV(pa[p], pb[p]), tcomb(g, code, pa[p], pb[p]));
    YV(i, j) = old; if (!g->directed) YV(j, i) = old;
    return d;
}
/* VCOVAR, as _CovarChain: R[n] row sums of the (transformed) values, then P, Q, tot, s */
static double covar_stat(const vt_t *g, const term_t *T, double P, double Q, double tot) {
    int n = g->n;
    double m = n - 1, mu = (T->b & 1) ? tot / (n * m) : 0;
    return (P - Q - n * m * (m - 1) * mu * mu) / ((g->directed ? 1 : 2) * (n > 2 ? n - 2 : 1));
}
static void covar_move(const vt_t *g, const term_t *T, double *S, int i, int j, double old, double v, int apply,
                       double *out) {
    int n = g->n, rows[2], nr = 0;
    double a = old, b = v;
    if (T->b & 2) { a = KSQRT(a); b = KSQRT(b); }
    if (T->a) rows[nr++] = j; else { rows[nr++] = i; if (!g->directed) rows[nr++] = j; }
    double ds = b - a, P = S[n], *R = S;
    for (int r = 0; r < nr; r++) P += (R[rows[r]] + ds) * (R[rows[r]] + ds) - R[rows[r]] * R[rows[r]];
    double Q = S[n + 1] + nr * (b * b - a * a), tot = S[n + 2] + nr * ds, s = covar_stat(g, T, P, Q, tot);
    if (!apply) { *out = s - S[n + 3]; return; }
    for (int r = 0; r < nr; r++) R[rows[r]] += ds;
    S[n] = P; S[n + 1] = Q; S[n + 2] = tot; S[n + 3] = s;
}

/* the change statistics of dyad i, j taking value v (Y holds the old one) into g->ch */
static void vchange(vt_t *g, int i, int j, double v) {
    int n = g->n;
    double old = YV(i, j), *ch = g->ch;
    int sign = 0;
    if (g->bin) {
        int was = fval(g->tkind, g->tpar, old) != 0, now = fval(g->tkind, g->tpar, v) != 0;
        if (was != now) {
            sign = now ? 1 : -1;
            if (was) flip(g->bin, i, j, 0);
            change(g->bin, i, j);
            if (was) flip(g->bin, i, j, 1);
        }
    }
    for (int t = 0; t < g->nt; t++) {
        const term_t *T = g->terms + t;
        const double *D = g->data + T->doff;
        const int32_t *I = g->idata + T->ioff;
        int k = T->k;
        switch (T->type) {
        case T_VDYAD: {
            double d = fval(T->a, D, v) - fval(T->a, D, old);
            if (!T->b) { ch[0] = d; break; }
            const double *row = D + 4 + ((size_t)I[i] * T->b + I[n + j]) * k;
            for (int x = 0; x < k; x++) ch[x] = d * row[x];
            break;
        }
        case T_VMUTUAL: ch[0] = mutualf(T->a, v, YV(j, i)) - mutualf(T->a, old, YV(j, i)); break;
        case T_VTRANS: ch[0] = vtrans(g, T->a, i, j, v); break;
        case T_VCOVAR: covar_move(g, T, g->state + g->soff[t], i, j, old, v, 0, ch); break;
        case T_VBIN: for (int x = 0; x < k; x++) ch[x] = sign ? sign * g->bin->ch[T->a + x] : 0; break;
        }
        ch += k;
    }
}
static void vaccept(vt_t *g, int i, int j, double v) {
    double old = YV(i, j);
    for (int t = 0; t < g->nt; t++)
        if (g->terms[t].type == T_VCOVAR) covar_move(g, g->terms + t, g->state + g->soff[t], i, j, old, v, 1, 0);
    if (g->bin) {
        int was = fval(g->tkind, g->tpar, old) != 0, now = fval(g->tkind, g->tpar, v) != 0;
        if (was != now) flip(g->bin, i, j, now);
    }
    YV(i, j) = v;
    if (!g->directed) YV(j, i) = v;
}

/* ---- rank terms: C3(a, x, y) = a ranks x over y, kept as a table. A swap of ego i's alters j
   and k flips the comparisons of i's row listed in g->px/py (pd: the change, +1 or -1). Each
   term's part touching i's row (ergmrank's part()) is linear in that row, but for
   nonconformity's local kinds, which are bilinear: F(R') - F(R) = sum of dR R' + R dR, a sum
   over the flipped pairs of the other factor after (phase 1) or before (phase 0) the flips. ---- */
static inline int C3(const vt_t *g, int a, int x, int y) { return g->cmp[((size_t)a * g->n + x) * g->n + y]; }
/* thresholds / geometric weights of ego a's value for alter l, statistic r (0 for l = a) */
static double rweight(const vt_t *g, const term_t *T, const double *D, int a, int l, int r) {
    if (l == a) return 0;
    double v = YV(a, l);
    if (T->a == 4) {
        int above = 0;
        for (int m = 0; m < g->n; m++) above += m != a && YV(a, m) > v;
        return 2 * kpow(D[0], above);
    }
    return 2.0 * (v >= D[r] && (r == 0 || v < D[r - 1]));
}
static void rterm(vt_t *g, const term_t *T, int i, int j, int k, int phase, double *ch) {
    int n = g->n, np = g->np;
    const double *D = g->data + T->doff;
    const int32_t *px = g->px, *py = g->py, *pd = g->pd;
    if (T->type == T_RNONC && (T->a == 1 || T->a == 2)) {      /* local1; local2 and localAND */
        int l2 = T->a == 2;
        for (int p = 0; p < np; p++) {
            int x = px[p], y = py[p], s = 0;
            if (phase) for (int z = 0; z < n; z++) s += C3(g, i, z, l2 ? x : y) * C3(g, z, y, x);
            else for (int z = 0; z < n; z++)
                s += l2 ? C3(g, i, y, z) * C3(g, x, z, y) + C3(g, z, y, x) * C3(g, z, i, y)
                        : C3(g, i, z, y) * C3(g, x, y, z) + C3(g, z, y, x) * C3(g, z, i, x);
            ch[0] += pd[p] * s;
        }
        return;
    }
    if (T->type == T_RNONC && T->a >= 3) {                     /* thresholds, geometric */
        for (int r = 0; r < T->k; r++) {
            double s = 0;
            if (!phase) {
                double *w = g->w0;
                for (int l = 0; l < n; l++)
                    w[l] = (l == j || l == k ? 0 : rweight(g, T, D, i, l, r)) + rweight(g, T, D, l, i, r);
                for (int p = 0; p < np; p++)
                    for (int l = 0; l < n; l++) s += pd[p] * w[l] * C3(g, l, py[p], px[p]);
            }
            for (int l = j, e = 0; e < 2; e++, l = k) {          /* i's weights for j and k move with the values */
                int m = 0;
                for (int x = 0; x < n; x++) for (int y = 0; y < n; y++) m += C3(g, i, x, y) * C3(g, l, y, x);
                s += (phase ? 1 : -1) * rweight(g, T, D, i, l, r) * m;
            }
            ch[r] += s;
        }
        return;
    }
    if (phase) return;
    double s = 0;
    for (int p = 0; p < np; p++) {
        int x = px[p], y = py[p];
        size_t at = ((size_t)i * n + x) * n + y;
        switch (T->type) {
        case T_RDEF: s += pd[p] * (C3(g, x, y, i) + C3(g, y, i, x)); break;
        case T_RCOV: s += pd[p] * (D[(size_t)i * n + x] - D[(size_t)i * n + y]); break;
        case T_RINCON: s += pd[p] * D[at] * (1 - 2 * D[(size_t)n * n * n + at]); break;
        default: s += pd[p] * 2.0 * (g->S[(size_t)y * n + x] - C3(g, i, y, x));     /* nonconformity "all" */
        }
    }
    ch[0] += s;
}
static inline void rpush(vt_t *g, int x, int y, int d) { g->px[g->np] = x; g->py[g->np] = y; g->pd[g->np++] = d; }
/* swaps ego i's values for j and k with their comparisons (sign 1), or swaps them back (-1) */
static void rflip(vt_t *g, int i, int j, int k, int sign) {
    int n = g->n;
    for (int p = 0; p < g->np; p++) {
        g->cmp[((size_t)i * n + g->px[p]) * n + g->py[p]] ^= 1;
        g->S[(size_t)g->px[p] * n + g->py[p]] += sign * g->pd[p];
    }
    double y = YV(i, j); YV(i, j) = YV(i, k); YV(i, k) = y;
}
/* the change of swapping ego i's values for alters j and k, into g->ch; leaves them swapped */
static void rchange(vt_t *g, int i, int j, int k) {
    int n = g->n, d;
    double vj = YV(i, j), vk = YV(i, k);
    g->np = 0;
    if ((d = (vk > vj) - (vj > vk))) { rpush(g, j, k, d); rpush(g, k, j, -d); }
    for (int m = 0; m < n; m++) {
        if (m == i || m == j || m == k) continue;
        double vm = YV(i, m);
        if ((d = (vk > vm) - (vj > vm))) { rpush(g, j, m, d); rpush(g, k, m, -d); }
        if ((d = (vm > vk) - (vm > vj))) { rpush(g, m, j, d); rpush(g, m, k, -d); }
    }
    for (int x = 0; x < g->k; x++) g->ch[x] = 0;
    for (int phase = 0; phase < 2; phase++) {
        double *ch = g->ch;
        for (int t = 0; t < g->nt; t++) { rterm(g, g->terms + t, i, j, k, phase, ch); ch += g->terms[t].k; }
        if (!phase) rflip(g, i, j, k, 1);
    }
}

/* A valued chain on n nodes from values Y (n x n, copied); freekeys: the nfree free dyads' keys
   (undirected a < b; rank: sorted); terms / idata / data / eta as ergm_new's; ref: the reference
   (R_*), its support lo..hi and Binomial's trials. B(): bnt binary terms bterms / bidata / bdata
   counted on the dyads where test (F_* kind, then 4 parameters) is nonzero. 0 if memory runs out. */
EXPORT void *vergm_new(int n, int directed, const double *Y, int nfree, const int32_t *freekeys, int nt,
                       const term_t *terms, const int32_t *idata, const double *data, const double *eta,
                       int ref, double lo, double hi, double trials, int bnt, const term_t *bterms,
                       const int32_t *bidata, const double *bdata, const double *test, uint32_t seed_lo, uint32_t seed_hi) {
    vt_t *g = kalloc(sizeof(vt_t));
    if (!g) return 0;
    zero(g, sizeof(vt_t));
    g->n = n; g->directed = directed; g->nt = nt; g->terms = terms; g->idata = idata; g->data = data; g->eta = eta;
    g->ref = ref; g->lo = lo; g->hi = hi; g->trials = trials; g->freekeys = freekeys; g->nfree = (uint32_t)nfree;
    int k = 0, sz = 0;
    for (int t = 0; t < nt; t++) k += terms[t].k;
    g->k = k;
    g->soff = kalloc(4 * (size_t)nt + 4);
    if (!g->soff) return 0;
    for (int t = 0; t < nt; t++) {
        g->soff[t] = sz;
        if (terms[t].type == T_VCOVAR) sz += n + 4;
    }
    size_t nn = (size_t)n * n;
    g->Y = kalloc(8 * nn); g->ch = kalloc(8 * (size_t)(k + 1)); g->delta = kalloc(8 * (size_t)(k + 1));
    g->state = kalloc(8 * (size_t)(sz + 1)); g->pa = kalloc(8 * (size_t)(2 * n + 2)); g->pb = g->pa + 2 * n + 2;
    if (!g->Y || !g->ch || !g->delta || !g->state || !g->pa) return 0;
    for (size_t x = 0; x < nn; x++) g->Y[x] = Y[x];
    zero(g->delta, 8 * (size_t)(k + 1));
    for (int t = 0; t < nt; t++) {
        if (terms[t].type != T_VCOVAR) continue;
        double *S = g->state + g->soff[t], P = 0, Q = 0, tot = 0;
        for (int r = 0; r <= n + 3; r++) S[r] = 0;
        for (int a = 0; a < n; a++)
            for (int b = 0; b < n; b++) {
                if (a == b) continue;
                double v = (terms[t].b & 2) ? KSQRT(YV(a, b)) : YV(a, b);
                S[terms[t].a ? b : a] += v; Q += v * v; tot += v;
            }
        for (int r = 0; r < n; r++) P += S[r] * S[r];
        S[n] = P; S[n + 1] = Q; S[n + 2] = tot; S[n + 3] = covar_stat(g, terms + t, P, Q, tot);
    }
    if (ref == R_ORDER) {                         /* each ego's free alters, from the sorted keys */
        g->egos = kalloc(4 * (size_t)(2 * n + 2)); g->eoff = g->egos + n + 1;
        g->cmp = kalloc(nn * n + 1); g->S = kalloc(4 * nn + 4); g->px = kalloc(12 * (size_t)(4 * n + 2));
        g->w0 = kalloc(8 * (size_t)n + 8);
        if (!g->egos || !g->cmp || !g->S || !g->px || !g->w0) return 0;
        g->py = g->px + 4 * n + 2; g->pd = g->py + 4 * n + 2;
        zero(g->S, 4 * nn);
        for (int a = 0; a < n; a++)
            for (int x = 0; x < n; x++)
                for (int y = 0; y < n; y++) {
                    int c = x != a && y != a && YV(a, x) > YV(a, y);
                    g->cmp[((size_t)a * n + x) * n + y] = (unsigned char)c;
                    g->S[(size_t)x * n + y] += c;
                }
        for (int x = 0, a = 0; a < n; a++) {
            int at = x;
            while (x < nfree && freekeys[x] / n == a) x++;
            if (x - at >= 2) { g->egos[g->negos] = a; g->eoff[g->negos++] = at; }
        }
    } else {
        int e = 0;
        for (int x = 0; x < nfree; x++) e += g->Y[freekeys[x]] != 0;
        if (!set_init(&g->nz, e + 8)) return 0;
        for (int x = 0; x < nfree; x++) if (g->Y[freekeys[x]] != 0 && !set_add(&g->nz, freekeys[x])) return 0;
    }
    if (bnt) {
        g->tkind = (int)test[0];
        for (int x = 0; x < 4; x++) g->tpar[x] = test[1 + x];
        int ne = 0, bk = 0;
        for (int t = 0; t < bnt; t += WRAPS(bterms[t].type) ? 1 + bterms[t].b : 1) bk += bterms[t].k;
        int32_t *ties = kalloc(4 * nn + 4);
        g->beta = kalloc(8 * (size_t)(bk + 1));
        if (!ties || !g->beta) return 0;
        zero(g->beta, 8 * (size_t)(bk + 1));
        for (int a = 0; a < n; a++)
            for (int b = directed ? 0 : a + 1; b < n; b++)
                if (a != b && fval(g->tkind, g->tpar, YV(a, b)) != 0) ties[ne++] = a * n + b;
        g->bin = ergm_new(n, directed, ne, ties, 0, 0, 0, bnt, bterms, bidata, bdata, g->beta, 1, 0);
        kfree(ties);
        if (!g->bin) return 0;
    }
    uint64_t seed = (uint64_t)seed_hi << 32 | seed_lo;
    g->R = (rng_t){{seed ^ 0x9E3779B97F4A7C15ull, seed * 0xBF58476D1CE4E5B9ull + 1, 0x94D049BB133111EBull,
                    0x2545F4914F6CDD1Dull}};
    for (int x = 0; x < 16; x++) next64(&g->R);
    return g;
}

static double vscore(const vt_t *g) {
    double sc = 0;
    for (int t = 0; t < g->k; t++) if (g->ch[t] != 0) sc += g->eta[t] * g->ch[t];
    return sc != sc ? -KINF : sc;
}
static inline double pick_p(const vt_t *g, int e, int on) {
    double N = g->nfree;
    return on ? 0.5 / e + 0.5 / N : e ? 0.5 / N : 1 / N;
}
/* one step: a dyad's value moves (as _simulate_valued), or two of an ego's alters swap ranks */
static int vstep(vt_t *g) {
    int n = g->n, K = g->k;
    if (g->ref == R_ORDER) {
        if (!g->negos) return 0;
        int e = (int)below(&g->R, (uint32_t)g->negos), i = g->egos[e], at = g->eoff[e], m = 0;
        while (at + m < (int)g->nfree && g->freekeys[at + m] / n == i) m++;
        int p = (int)below(&g->R, (uint32_t)m), q = (p + 1 + (int)below(&g->R, (uint32_t)(m - 1))) % m;
        int j = g->freekeys[at + p] % n, k = g->freekeys[at + q] % n;
        rchange(g, i, j, k);
        double lr = vscore(g);
        if (lr >= 0 || unif(&g->R) < kexp(lr)) for (int t = 0; t < K; t++) g->delta[t] += g->ch[t];
        else rflip(g, i, j, k, -1);
        return 0;
    }
    int e = g->nz.cnt;
    int32_t kk = unif(&g->R) < 0.5 && e ? g->nz.list[below(&g->R, (uint32_t)e)] : g->freekeys[below(&g->R, g->nfree)];
    int i = kk / n, j = kk % n;
    double old = YV(i, j), v;
    if (g->hi < KINF) {                         /* another value of the support, uniformly */
        v = g->lo + below(&g->R, (uint32_t)(g->hi - g->lo));
        v += v >= old;
    } else {                                         /* a geometric step either way */
        int s = 1;
        while (unif(&g->R) < 0.5) s++;
        v = old + (unif(&g->R) < 0.5 ? -s : s);
    }
    if (v < g->lo || v > g->hi) return 0;
    vchange(g, i, j, v);
    double lr = vscore(g) + logh(g, v) - logh(g, old);
    if (old == 0 || v == 0) lr += klog(pick_p(g, e + (v != 0) - (old != 0), v != 0) / pick_p(g, e, old != 0));
    if (lr >= 0 || unif(&g->R) < kexp(lr)) {
        vaccept(g, i, j, v);
        for (int t = 0; t < K; t++) g->delta[t] += g->ch[t];
        if (old == 0) { if (!set_add(&g->nz, kk)) return -2; }
        else if (v == 0) set_del(&g->nz, kk);
    }
    return 0;
}

/* as ergm_run: `steps` more steps, a row of the statistics' change after every `every` */
EXPORT int vergm_run(void *st, int steps, int every, double *out) {
    vt_t *g = st;
    int K = g->k, rows = 0;
    for (int s = 0; s < steps; s++) {
        if (vstep(g) < 0) return -2;
        g->s++;
        if (every && g->s % every == 0) {
            for (int t = 0; t < K; t++) out[(size_t)rows * K + t] = g->delta[t];
            rows++;
        }
    }
    return rows;
}
EXPORT void vergm_delta(void *st, double *out) { vt_t *g = st; for (int t = 0; t < g->k; t++) out[t] = g->delta[t]; }
EXPORT void vergm_values(void *st, double *out) {
    vt_t *g = st;
    for (size_t x = 0; x < (size_t)g->n * g->n; x++) out[x] = g->Y[x];
}
/* for tests: the change statistics of dyad i, j taking value v (rank: of swapping ego i's alters j and v) */
EXPORT void vergm_change(void *st, int i, int j, double v, double *out) {
    vt_t *g = st;
    if (g->ref == R_ORDER) { rchange(g, i, j, (int)v); rflip(g, i, j, (int)v, -1); } else vchange(g, i, j, v);
    for (int t = 0; t < g->k; t++) out[t] = g->ch[t];
}
EXPORT void vergm_free(void *st) {
    vt_t *g = st;
    if (!g) return;
    ergm_free(g->bin); kfree(g->beta);
    if (g->ref != R_ORDER) set_drop(&g->nz);
    kfree(g->Y); kfree(g->ch); kfree(g->delta); kfree(g->state); kfree(g->pa); kfree(g->w0); kfree(g->soff); kfree(g->egos);
    kfree(g->cmp); kfree(g->S); kfree(g->px);
    kfree(g);
}

/* ==== SAOM ministeps: saom.py's simulate() for one period, run after run ==== */
/* network effects ("slots"): each one's change for the deciding actor i creating i->j (x_ij = 0
   underneath), as saom.py's Effect.row; TABLE: data[i * n + j] (covariates); Z*: of the
   behaviour's current centered values; INTER: slots a's times b's (earlier slots); W*: cross-network
   effects, reading the other network w (crprod, crprodRecip, crprodMutual, outActIntn, inPopIntn with
   data[0] the root of w's mean degree, fromW, to, closure) */
enum { S_OUTDEG, S_RECIP, S_TTRIP, S_TTIES, S_CYC3, S_GWESP, S_INPOP, S_INPOPSQ, S_OUTPOP, S_OUTPOPSQ, S_INACT,
       S_INACTSQ, S_OUTACT, S_OUTACTSQ, S_TABLE, S_ZEGO, S_ZALT, S_ZSIM, S_ZSAME, S_ZEGOALT, S_INTER, S_CYC4,
       S_WPROD, S_WRECIP, S_WMUTUAL, S_WOUTACT, S_WINPOP, S_WFROM, S_WTO, S_WCLOSURE };
/* behaviour effects: actor i's statistic with its centered value zi (saom.py's _behaviour); Z_FROM, Z_XAV and
   Z_XTOT read a table or another behaviour; Z_INTER: the manual's (45), row a at zi = 1 times row b */
enum { Z_LINEAR, Z_QUAD, Z_AVSIM, Z_TOTSIM, Z_AVALT, Z_INDEG, Z_OUTDEG, Z_FROM, Z_FEEDBACK, Z_INTERCEPT, Z_XAV, Z_XTOT,
       Z_INTER };

typedef struct {
    int n, W, ns, kn, kz, K, nb;      /* kz: behaviour rows (parameters first, then interactions' parts) */
    const int32_t *slot, *par, *beh;  /* slots: type, a, b, data offset; parameters: slot, kind (0 eval, 1 creation,
                                         2 maintenance); behaviour rows: type, data offset, behaviour, the behaviour
                                         read (or -1: the table), kind, a, b */
    const int32_t *sb, *pb, *zb;      /* network k's slots sb[k].., parameters pb[k]..; behaviour b's rows zb[b].. */
    const double *data;               /* per behaviour: mean, range, mean similarity, lo, hi; then the tables */
    const double *bmask;              /* n: the actors with the behaviour (nonzero; two-mode: the first mode), or 0: all */
    const uint8_t *fixed;             /* n x n: ties that can't change this period (structural), or 0 */
    int maxdeg;                       /* the first network's most ties out (saom(maxDegree=)), or 0: no limit */
    uint8_t *act;                     /* actors present now (composition change) */
    uint64_t *out, *inn, *bits;       /* the network deciding now (sa_use), and every network's rows */
    int32_t *outdeg, *indeg, *degs;
    double *zr, *zc, *rows, *E, *P, *lr, *lr2;   /* zr, zc: every behaviour's, n each */
    rng_t R;
} sa_t;

static inline int sa_has(const sa_t *g, int a, int b) { return (g->out[(size_t)a * g->W + (b >> 6)] >> (b & 63)) & 1; }
static void sa_toggle(sa_t *g, int i, int j) {
    int d = sa_has(g, i, j) ? -1 : 1;
    g->out[(size_t)i * g->W + (j >> 6)] ^= 1ull << (j & 63);
    g->inn[(size_t)j * g->W + (i >> 6)] ^= 1ull << (i & 63);
    g->outdeg[i] += d; g->indeg[j] += d;
}
static void sa_use(sa_t *g, int k) {              /* network k decides now */
    g->out = g->bits + 2 * (size_t)k * g->n * g->W; g->inn = g->out + (size_t)g->n * g->W;
    g->outdeg = g->degs + 2 * (size_t)k * g->n; g->indeg = g->outdeg + g->n;
}
static double sa_sim(const sa_t *g, int b, double x, double y) {
    return 1 - (x > y ? x - y : y - x) / g->data[5 * b + 1] - g->data[5 * b + 2];
}

/* slots s0..s1-1's change for i creating i->j, j = 0..n-1 (0 at j = i), into rows[slot][j] */
static void sa_rows(sa_t *g, int i, int s0, int s1) {
    int n = g->n, W = g->W;
    const uint64_t *oi = ROW(g->out, i), *ni = ROW(g->inn, i);
    for (int s = s0; s < s1; s++) {
        const int32_t *S = g->slot + 4 * s;
        int zb = S[0] >= S_ZEGO && S[0] <= S_ZEGOALT ? S[1] : 0, wk = S[0] >= S_WPROD ? S[2] : 0;
        const double *D = g->data + S[3], *zc = g->zc + (size_t)zb * n;          /* Z*: behaviour S[1] */
        const uint64_t *wo = g->bits + 2 * (size_t)wk * n * W, *wn = wo + (size_t)n * W, *wi = ROW(wo, i);
        const int32_t *wod = g->degs + 2 * (size_t)wk * n, *wid = wod + n;   /* W*: network S[2] */
        double *r = g->rows + (size_t)s * n;
        for (int j = 0; j < n; j++) {
            int x = sa_has(g, i, j), o = g->outdeg[i] - x;
            double v = 0;
            if (j == i) { r[j] = 0; continue; }
            switch (S[0]) {
            case S_OUTDEG: v = 1; break;
            case S_RECIP: v = sa_has(g, j, i); break;
            case S_TTRIP: v = andcount(oi, ROW(g->inn, j), W) + andcount(oi, ROW(g->out, j), W); break;
            case S_CYC3: v = andcount(ROW(g->out, j), ni, W); break;
            case S_TTIES: case S_GWESP: {     /* i->j's own two-paths, then the ties i->k it adds a two-path to */
                int tp = andcount(oi, ROW(g->inn, j), W), ties = S[0] == S_TTIES;
                const uint64_t *oj = ROW(g->out, j);
                v = ties ? tp > 0 : D[tp];
                for (int w = 0; w < W; w++)
                    for (uint64_t m = oi[w] & oj[w]; m; m &= m - 1) {
                        int k = (w << 6) + CTZ(m), t0 = andcount(oi, ROW(g->inn, k), W) - x;
                        v += ties ? t0 == 0 : D[t0 + 1] - D[t0];
                    }
                break;
            }
            case S_INPOP: v = g->indeg[j] - x + 1; break;
            case S_INPOPSQ: v = KSQRT((double)(g->indeg[j] - x + 1)); break;
            case S_OUTPOP: v = g->outdeg[j]; break;
            case S_OUTPOPSQ: v = KSQRT((double)g->outdeg[j]); break;
            case S_INACT: v = g->indeg[i]; break;
            case S_INACTSQ: v = KSQRT((double)g->indeg[i]); break;
            case S_OUTACT: v = 2 * o + 1; break;
            case S_OUTACTSQ: v = (o + 1) * KSQRT(o + 1.0) - o * KSQRT((double)o); break;
            case S_TABLE: v = D[(size_t)i * n + j]; break;
            case S_ZEGO: v = zc[i]; break;
            case S_ZALT: v = zc[j]; break;
            case S_ZSIM: v = sa_sim(g, S[1], zc[i], zc[j]); break;
            case S_ZSAME: v = zc[i] == zc[j]; break;
            case S_ZEGOALT: v = zc[i] * zc[j]; break;
            case S_INTER: v = g->rows[(size_t)S[1] * n + j] * g->rows[(size_t)S[2] * n + j]; break;
            case S_CYC4:      /* two-mode: the activities i shares with each other h -> j, j aside */
                for (int w = 0; w < W; w++)
                    for (uint64_t m = ROW(g->inn, j)[w]; m; m &= m - 1) {
                        int h = (w << 6) + CTZ(m);
                        if (h != i) v += andcount(oi, ROW(g->out, h), W) - x;
                    }
                break;
            case S_WPROD: v = (wi[j >> 6] >> (j & 63)) & 1; break;
            case S_WRECIP: v = (ROW(wo, j)[i >> 6] >> (i & 63)) & 1; break;
            case S_WMUTUAL: v = ((wi[j >> 6] >> (j & 63)) & (ROW(wo, j)[i >> 6] >> (i & 63))) & 1; break;
            case S_WOUTACT: v = KSQRT((double)wod[i]) - D[0]; break;
            case S_WINPOP: v = KSQRT((double)wid[j]) - D[0]; break;
            case S_WFROM: v = andcount(wi, ROW(wo, j), W); break;
            case S_WTO: v = andcount(wi, ROW(g->inn, j), W); break;
            case S_WCLOSURE: v = andcount(wi, ROW(wn, j), W); break;
            }
            r[j] = v;
        }
    }
}

/* behaviour row r's statistic for actor i (network: the first) at the centered value zi; tot, alt: the
   similarity to i's alters at zi summed, and their values summed (the row's own behaviour) */
static double sa_zval(const sa_t *g, int r, int i, double zi, double tot, double alt) {
    const int32_t *Z = g->beh + 7 * r;
    const double *D = g->data + Z[1], *v = Z[3] >= 0 ? g->zc + (size_t)Z[3] * g->n : D;
    int od = g->outdeg[i];
    switch (Z[0]) {
    case Z_LINEAR: case Z_INTERCEPT: return zi;
    case Z_QUAD: return zi * zi;
    case Z_AVSIM: return tot / (od > 1 ? od : 1);
    case Z_TOTSIM: return tot;
    case Z_AVALT: return zi * alt / (od > 1 ? od : 1);
    case Z_INDEG: return zi * g->indeg[i];
    case Z_OUTDEG: return zi * od;
    case Z_FROM: return zi * v[i];
    case Z_XAV: case Z_XTOT: {
        double s = 0;
        for (int w = 0; w < g->W; w++)
            for (uint64_t m = ROW(g->out, i)[w]; m; m &= m - 1) s += v[(w << 6) + CTZ(m)];
        return zi * s / (Z[0] == Z_XAV && od > 1 ? od : 1);
    }
    case Z_INTER: return sa_zval(g, Z[5], i, 1, tot, alt) * sa_zval(g, Z[6], i, zi, tot, alt);
    }
    return 0;                                     /* Z_FEEDBACK: a continuous behaviour's (sa_sde's a) */
}

/* behaviour b's effect statistics of actor i at its centered values zc_i - 1, zc_i, zc_i + 1 into S[3 * rows] */
static void sa_bstatsb(const sa_t *g, int b, int i, double *S) {
    const double *zc = g->zc + (size_t)b * g->n;
    double tot[3] = {0, 0, 0}, alt = 0;
    for (int w = 0; w < g->W; w++)
        for (uint64_t m = ROW(g->out, i)[w]; m; m &= m - 1) {
            int j = (w << 6) + CTZ(m);
            alt += zc[j];
            for (int d = 0; d < 3; d++) tot[d] += sa_sim(g, b, zc[i] + (d - 1), zc[j]);
        }
    for (int k = g->zb[b]; k < g->zb[b + 1]; k++)
        for (int d = 0; d < 3; d++) S[3 * (k - g->zb[b]) + d] = sa_zval(g, k, i, zc[i] + (d - 1), tot[d], alt);
}
static void sa_bstats(const sa_t *g, int i, double *S) { sa_bstatsb(g, 0, i, S); }    /* the first behaviour's */

/* picks option x of m with probability exp(U[x]) / sum (U[0] = 0 may be the largest; -inf: never);
   P gets exp(U - max), *sum their sum */
static int sa_pick(double *U, int m, double u, double *sum) {
    double mx = U[0], c = 0;
    for (int x = 1; x < m; x++) if (U[x] > mx) mx = U[x];
    for (int x = 0; x < m; x++) { U[x] = kexp(U[x] - mx); c += U[x]; }
    *sum = c;
    double at = u * c, run = 0;
    for (int x = 0; x < m; x++) { run += U[x]; if (run > at) return x; }
    return m - 1;
}

/* actor i's options: the effects' changes E[p][j] and utilities U[j] (-inf: can't change) of parameters
   p0..p1-1 (their slots s0..s1-1), theta their weights; fixed (or 0): ties that can't change */
static void sa_util(sa_t *g, int i, int p0, int p1, int s0, int s1, const double *theta, const uint8_t *fixed) {
    int n = g->n, kn = p1 - p0;
    double *E = g->E, *U = g->P;
    sa_rows(g, i, s0, s1);
    for (int j = 0; j < n; j++) U[j] = 0;
    for (int p = 0; p < kn; p++) {
        const double *r = g->rows + (size_t)g->par[2 * (p0 + p)] * n;
        int kind = g->par[2 * (p0 + p) + 1];
        for (int j = 0; j < n; j++) {
            int d = j == i ? 0 : sa_has(g, i, j) ? -1 : 1;
            double e = (kind == 0 || (kind == 1 && d > 0) || (kind == 2 && d < 0)) ? r[j] * d : 0;
            E[(size_t)p * n + j] = e;
            U[j] += theta[p] * e;
        }
    }
    int full = g->maxdeg && g->out == g->bits && g->outdeg[i] >= g->maxdeg;
    for (int j = 0; j < n; j++)
        if (j != i && (!g->act[j] || (fixed && fixed[(size_t)i * n + j]) || (full && !sa_has(g, i, j)))) U[j] = -KINF;
}
static void sa_net(sa_t *g, int i, int p0, int p1, int s0, int s1, const double *theta, double *J,
                   const uint8_t *fixed) {
    int n = g->n, kn = p1 - p0;
    double *E = g->E, *U = g->P, sum;
    sa_util(g, i, p0, p1, s0, s1, theta, fixed);     /* a network ministep: J (or 0) gets its score functions */
    int j = sa_pick(U, n, unif(&g->R), &sum);
    if (J)
        for (int p = 0; p < kn; p++) {
            const double *e = E + (size_t)p * n;
            double m = 0;
            for (int x = 0; x < n; x++) m += U[x] * e[x];
            J[p] += e[j] - m / sum;
        }
    if (j != i) sa_toggle(g, i, j);
}

/* a ministep of behaviour b by actor i: down, stay or up, within lo..hi (only > 0: not down; < 0: not up);
   gamma, J (or 0): its effects' */
static void sa_beh(sa_t *g, int b, int i, const double *gamma, double *J, int only) {
    int kz = g->zb[b + 1] - g->zb[b], n = g->n;
    double *S = g->E, U[3] = {0, 0, 0}, sum, *zr = g->zr + (size_t)b * n;
    const double *bd = g->data + 5 * b;
    sa_bstatsb(g, b, i, S);
    for (int k = 0; k < kz; k++) {                 /* changes from staying */
        double *s = S + 3 * k;
        s[0] -= s[1]; s[2] -= s[1]; s[1] = 0;
        U[0] += gamma[k] * s[0]; U[2] += gamma[k] * s[2];
    }
    for (int k = 0; k < kz; k++) {                 /* creation counts going up, endowment going down */
        int kind = g->beh[7 * (g->zb[b] + k) + 4];
        if (kind) {
            double *s = S + 3 * k;
            U[kind == 1 ? 0 : 2] -= gamma[k] * s[kind == 1 ? 0 : 2];
            s[kind == 1 ? 0 : 2] = 0;
        }
    }
    for (int d = 0; d < 3; d += 2)
        if (zr[i] + (d - 1) < bd[3] || zr[i] + (d - 1) > bd[4]) U[d] = -KINF;
    if (only) U[only > 0 ? 0 : 2] = -KINF;
    int x = sa_pick(U, 3, unif(&g->R), &sum);
    if (J)
        for (int k = 0; k < kz; k++) J[k] += S[3 * k + x] - (U[0] * S[3 * k] + U[2] * S[3 * k + 2]) / sum;
    zr[i] += x - 1;
    g->zc[(size_t)b * n + i] = zr[i] - bd[0];
}

static double kexpm1(double x) { return x > -1e-5 && x < 1e-5 ? x + x * x / 2 + x * x * x / 6 : kexp(x) - 1; }
static double gauss(rng_t *r) {                   /* Marsaglia's polar method */
    double u, v, q;
    do { u = 2 * unif(r) - 1; v = 2 * unif(r) - 1; q = u * u + v * v; } while (q >= 1 || q == 0);
    return u * KSQRT(-2 * klog(q) / q);
}

/* a continuous behaviour (the first, alone) over a span of time (saom.py's _sde): each present actor with
   the behaviour takes the exact Gaussian step of dz = tau (a z + d) dt + sqrt(tau) dW, a the feedback
   (behaviour effect fb) and d the other effects' drift (their statistics per unit of z_i, at the span's
   start); J (or 0) gets the effects' scores and *Jt tau's; sb: n * kz + n doubles */
static void sa_sde(sa_t *g, const double *gamma, int fb, double tau, double span, double *J, double *Jt, double *sb) {
    int n = g->n, kz = g->kz;
    double a = gamma[fb], *S = g->E, *d = sb + (size_t)n * kz;
    if (a > -1e-4 && a < 1e-4) a = a < 0 ? -1e-4 : 1e-4;
    double ts = tau * span, c = a * ts, E = kexp(c), em1 = kexpm1(c), F = em1 / a, e2m1 = kexpm1(2 * c);
    double v = e2m1 / (2 * a), sv = KSQRT(v);
    for (int i = 0; i < n; i++) {
        d[i] = 0;
        if (!g->act[i] || (g->bmask && g->bmask[i] == 0)) continue;
        sa_bstats(g, i, S);
        for (int k = 0; k < kz; k++) {
            double s = k == fb ? 0 : S[3 * k + 2] - S[3 * k + 1];
            sb[(size_t)i * kz + k] = s;
            d[i] += gamma[k] * s;
        }
    }
    for (int i = 0; i < n; i++) {
        if (!g->act[i] || (g->bmask && g->bmask[i] == 0)) continue;
        double z = g->zc[i], x = gauss(&g->R) * sv;
        g->zr[i] = E * z + F * d[i] + x + g->data[0];
        g->zc[i] = g->zr[i] - g->data[0];
        if (!J) continue;
        double q1 = x / v, q2 = x * x / (2 * v * v) - 1 / (2 * v);
        J[fb] += q1 * (ts * E * z + d[i] * (ts * E * a - em1) / (a * a)) + q2 * (E * E * ts / a - e2m1 / (2 * a * a));
        for (int k = 0; k < kz; k++) if (k != fb) J[k] += q1 * F * sb[(size_t)i * kz + k];
        *Jt += q1 * E * span * (a * z + d[i]) + q2 * E * E * span;
    }
}

/* the first network x0 and the others w0 ((K - 1) n x n, or 0), bytes, and the behaviours z0 (raw, nb x n, or 0) */
static void sa_load(sa_t *g, const uint8_t *x0, const uint8_t *w0, const double *z0) {
    int n = g->n;
    zero(g->bits, 16 * (size_t)n * g->W * g->K); zero(g->degs, 8 * (size_t)n * g->K);
    for (int k = g->K - 1; k >= 0; k--) {
        const uint8_t *x = k ? w0 + (size_t)(k - 1) * n * n : x0;
        sa_use(g, k);
        if (x)
            for (int a = 0; a < n; a++)
                for (int b = 0; b < n; b++) if (a != b && x[(size_t)a * n + b]) sa_toggle(g, a, b);
    }
    for (int b = 0; b < (g->nb ? g->nb : 1); b++)
        for (int a = 0; a < n; a++) {
            size_t at = (size_t)b * n + a;
            g->zr[at] = z0 ? z0[at] : 0; g->zc[at] = g->zr[at] - g->data[5 * b];
        }
}

/* spec: n, slots, parameters, behaviour rows, their int32 rows (see sa_t), then the networks K, their slot
   bounds sb (K + 1) and parameter bounds pb (K + 1), the behaviours nb, their row bounds zb (nb + 1), and
   the offset in data of the behaviours' actor mask (0: every actor) */
static sa_t *sa_new(const int32_t *spec, const double *data, uint32_t seed_lo, uint32_t seed_hi) {
    sa_t *g = kalloc(sizeof(sa_t));
    if (!g) return 0;
    zero(g, sizeof(sa_t));
    int n = g->n = spec[0];
    g->ns = spec[1]; g->kn = spec[2];
    g->slot = spec + 4; g->par = g->slot + 4 * g->ns; g->beh = g->par + 2 * g->kn;
    const int32_t *t = g->beh + 7 * spec[3];
    g->K = t[0]; g->sb = t + 1; g->pb = g->sb + g->K + 1;
    g->nb = g->pb[g->K + 1]; g->zb = g->pb + g->K + 2;
    g->kz = g->zb[g->nb];                         /* the behaviour parameters */
    g->bmask = g->zb[g->nb + 1] ? data + g->zb[g->nb + 1] : 0;
    g->maxdeg = g->zb[g->nb + 2];
    int nz = g->nb ? g->nb : 1;
    g->data = data; g->W = (n + 63) / 64;
    g->bits = kalloc(16 * (size_t)n * g->W * g->K); g->degs = kalloc(8 * (size_t)n * g->K);
    g->zr = kalloc(16 * (size_t)n * nz);
    g->rows = kalloc(8 * ((size_t)g->ns * n + 1));
    g->E = kalloc(8 * ((size_t)g->kn * n + 3 * (size_t)spec[3] + 1)); g->P = kalloc(8 * (size_t)n);
    g->lr = kalloc(16 * (size_t)n); g->act = kalloc((size_t)n);
    if (!g->bits || !g->degs || !g->zr || !g->rows || !g->E || !g->P || !g->lr || !g->act) return 0;
    g->lr2 = g->lr + n; g->zc = g->zr + (size_t)n * nz;
    for (int a = 0; a < n; a++) g->act[a] = 1;
    sa_use(g, 0);
    uint64_t seed = (uint64_t)seed_hi << 32 | seed_lo;
    g->R = (rng_t){{seed ^ 0x9E3779B97F4A7C15ull, seed * 0xBF58476D1CE4E5B9ull + 1, 0x94D049BB133111EBull,
                    0x2545F4914F6CDD1Dull}};
    for (int x = 0; x < 16; x++) next64(&g->R);
    return g;
}
static void sa_free(sa_t *g) {
    if (!g) return;
    kfree(g->bits); kfree(g->degs); kfree(g->zr); kfree(g->rows); kfree(g->E); kfree(g->P); kfree(g->lr);
    kfree(g->act); kfree(g);
}

/* B runs of one period from the networks x0 (K x n x n bytes) and behaviours z0 (nb x n raw values, or 0), in
   time order (Gillespie, as saom.py's _period): present actors get network k's opportunities at rates
   lam[k n + i] * exp(ao_k * its outdegree_i + ai_k * its indegree_i) (degrees as they change; rp[2k], rp[2k + 1])
   and behaviour b's at rates lz[b n + i] * exp(ao * outdegree_i + ai * indegree_i) on the first network
   (rp[2K + 3b], rp[2K + 3b + 1]; those with the behaviour: bmask), only rising (rp[2K + 3b + 2] > 0) or falling
   (< 0) if so, for one unit of time; fixed (K x n x n bytes, or 0): ties that can't change; act0 (n bytes, or
   0: all): actors present at the start; ev (nev triples: time, actor, 1 joins or 0 leaves, in time order):
   composition changes within the period. Absent actors neither act nor get ties made or dropped. theta:
   the networks' parameters' weights in turn, then the behaviours'. Per run: the networks reached (xout,
   K x n x n), behaviours (zout, nb x n), counts and, if score, the score functions J (kn + kz). Counts
   (2n + 7 + (K - 1)(2n + 2) + nb (2n + 4)): the first network's opportunities, the behaviours', the first
   network's per actor, each actor's rate for it integrated over the period, a continuous behaviour's tau
   score, the out- and indegree rate effects' score functions, two unused; then per other network its
   opportunities per actor, each actor's rate integrated, its degree rate effects' score functions; then per
   behaviour the same and its opportunities and its rate integrated (summed over the actors). tau > 0: the
   behaviour is continuous (sa_sde), with that time scale. Returns 0, -1 if the rates aren't finite, -2 out of
   memory. */
EXPORT int saom_period(const int32_t *spec, const double *data, const double *theta, const double *lam,
                       const double *lz, const double *rp, int B, const uint8_t *x0, const double *z0,
                       const uint8_t *fixed, const uint8_t *act0, const double *ev, int nev, int score,
                       uint32_t seed_lo, uint32_t seed_hi, uint8_t *xout, double *zout, double *counts, double *J,
                       double tau) {
    sa_t *g = sa_new(spec, data, seed_lo, seed_hi);
    if (!g) return -2;
    int n = g->n, kn = g->kn, kz = g->kz, K = g->K, nb = g->nb, fb = 0;
    size_t nn = (size_t)n * n, CN = 2 * (size_t)n + 7 + (K - 1) * (2 * (size_t)n + 2) + nb * (2 * (size_t)n + 4);
    double *sb = 0, *lb = kalloc(8 * ((size_t)K + nb) * n + 8 * (size_t)nb);   /* per actor rates of the others */
    if (!lb) { sa_free(g); return -2; }
    double *lzr = lb + (size_t)(K + nb) * n;
    if (tau > 0) {                                    /* a continuous behaviour */
        while (g->beh[7 * fb] != Z_FEEDBACK) fb++;
        if (!(sb = kalloc(8 * ((size_t)n * kz + n)))) { kfree(lb); sa_free(g); return -2; }
    }
    const double *ao = rp, *zp = rp + 2 * K;
    int deg = ao[0] != 0 || ao[1] != 0;
    for (int b = 0; b < B; b++) {
        double *cnt = counts + (size_t)b * CN, *L = cnt + n + 2, *Jb = score ? J + (size_t)b * (kn + kz) : 0;
        zero(cnt, 8 * CN);
        if (Jb) zero(Jb, 8 * (size_t)(kn + kz));
        sa_load(g, x0, K > 1 ? x0 + nn : 0, z0);
        for (int a = 0; a < n; a++) g->act[a] = act0 ? act0[a] : 1;
        int e = 0;
        for (double t = 0;;) {
            double sl = 0, nact = 0, tot, lk[64];     /* lk: each other network's total, then each behaviour's */
            for (int a = 0; a < n; a++) {
                g->lr[a] = g->act[a] ? lam[a] * (deg ? kexp(ao[0] * g->outdeg[a] + ao[1] * g->indeg[a]) : 1) : 0;
                sl += g->lr[a]; nact += g->act[a];
            }
            tot = sl;
            for (int z = 0; z < nb; z++) {            /* behaviours: alike (uniform) unless rate effects */
                const double *lzz = lz + (size_t)z * n, *q = zp + 3 * z;
                double *li = lb + (size_t)(K + z) * n, nz = 0;
                int uni = q[0] == 0 && q[1] == 0;
                for (int a = 1; uni && a < n; a++) if (lzz[a] != lzz[0]) uni = 0;
                lzr[z] = 0;
                for (int a = 0; a < n; a++) {
                    int on = g->act[a] && (!g->bmask || g->bmask[a] != 0);
                    nz += on;
                    if (!uni) lzr[z] += li[a] = on ? lzz[a] * (q[0] != 0 || q[1] != 0 ?
                                                              kexp(q[0] * g->outdeg[a] + q[1] * g->indeg[a]) : 1) : 0;
                }
                if (uni) { lzr[z] = lzz[0] * nz; li[0] = -1; }        /* li[0] < 0 marks it uniform */
                lk[K - 1 + z] = nz;
                tot += lzr[z];
            }
            for (int k = 1; k < K; k++) {             /* the other networks: alike unless rate effects */
                const double *lm = lam + (size_t)k * n;
                double *li = lb + (size_t)k * n, s = 0;
                int dk = ao[2 * k] != 0 || ao[2 * k + 1] != 0, uni = !dk;
                for (int a = 1; uni && a < n; a++) if (lm[a] != lm[0]) uni = 0;
                if (uni) { s = lm[0] * nact; li[0] = -1; }
                else {
                    sa_use(g, k);
                    for (int a = 0; a < n; a++) {
                        li[a] = g->act[a] ? lm[a] * (dk ? kexp(ao[2 * k] * g->outdeg[a] + ao[2 * k + 1] * g->indeg[a]) : 1) : 0;
                        s += li[a];
                    }
                    sa_use(g, 0);
                }
                lk[k - 1] = s;
                tot += s;
            }
            if (!(tot < KINF)) { kfree(sb); kfree(lb); sa_free(g); return -1; }
            double tn = tot > 0 ? t + -klog(1 - unif(&g->R)) / tot : KINF, te = e < nev ? ev[3 * e] : KINF;
            double stop = te < tn ? te : tn;
            if (stop > 1) stop = 1;
            for (int a = 0; a < n; a++) {             /* the rates integrated, and the degree rates' part of the score */
                L[a] += g->lr[a] * (stop - t);
                cnt[2 * n + 3] -= g->lr[a] * g->outdeg[a] * (stop - t);
                cnt[2 * n + 4] -= g->lr[a] * g->indeg[a] * (stop - t);
            }
            for (int z = 0; z < nb; z++) {
                double *bk = cnt + 2 * n + 7 + (K - 1) * (2 * (size_t)n + 2) + z * (2 * (size_t)n + 4);
                const double *li = lb + (size_t)(K + z) * n;
                bk[2 * n + 3] += lzr[z] * (stop - t);
                if (li[0] >= 0)
                    for (int a = 0; a < n; a++) {
                        bk[n + a] += li[a] * (stop - t);
                        bk[2 * n] -= li[a] * g->outdeg[a] * (stop - t);
                        bk[2 * n + 1] -= li[a] * g->indeg[a] * (stop - t);
                    }
            }
            if (tau > 0 && stop > t) sa_sde(g, theta + kn, fb, tau, stop - t, Jb ? Jb + kn : 0, cnt + 2 * n + 2, sb);
            for (int k = 1; k < K; k++) {
                double *bk = cnt + 2 * n + 7 + (k - 1) * (2 * (size_t)n + 2);
                const double *li = lb + (size_t)k * n, *lm = lam + (size_t)k * n;
                const int32_t *od = g->degs + 2 * (size_t)k * n, *id = od + n;
                for (int a = 0; a < n; a++) {
                    double r2 = li[0] < 0 ? (g->act[a] ? lm[0] : 0) : li[a];
                    bk[n + a] += r2 * (stop - t);
                    bk[2 * n] -= r2 * od[a] * (stop - t);
                    bk[2 * n + 1] -= r2 * id[a] * (stop - t);
                }
            }
            t = stop;
            if (te < tn && te <= 1) { g->act[(int)ev[3 * e + 1]] = ev[3 * e + 2] != 0; e++; continue; }
            if (tn > 1) break;
            double r = unif(&g->R) * tot;
            int done = 0;
            for (int z = 0; z < nb && !done; z++) {
                if (r >= lzr[z]) { r -= lzr[z]; continue; }
                double *bk = cnt + 2 * n + 7 + (K - 1) * (2 * (size_t)n + 2) + z * (2 * (size_t)n + 4);
                const double *li = lb + (size_t)(K + z) * n;
                int i = 0, nz = (int)lk[K - 1 + z];
                if (li[0] < 0) {                      /* alike: one of those with it, uniformly */
                    i = (int)below(&g->R, (uint32_t)nz);
                    if (nz < n)
                        for (int a = 0;; a++) if (g->act[a] && (!g->bmask || g->bmask[a] != 0) && i-- == 0) { i = a; break; }
                } else
                    while (i < n - 1 && r >= li[i]) r -= li[i++];
                bk[i]++; bk[2 * n] += g->outdeg[i]; bk[2 * n + 1] += g->indeg[i]; bk[2 * n + 2]++;
                sa_beh(g, z, i, theta + kn + g->zb[z], Jb ? Jb + kn + g->zb[z] : 0, (int)zp[3 * z + 2]);
                cnt[1]++;
                done = 1;
            }
            for (int k = 1; k < K && !done; k++) {    /* the other networks */
                if (r >= lk[k - 1]) { r -= lk[k - 1]; continue; }
                double *bk = cnt + 2 * n + 7 + (k - 1) * (2 * (size_t)n + 2);
                const double *li = lb + (size_t)k * n;
                int i = 0;
                if (li[0] < 0) {                      /* present actors alike */
                    i = (int)below(&g->R, (uint32_t)nact);
                    if (nact < n) for (int a = 0;; a++) if (g->act[a] && i-- == 0) { i = a; break; }
                } else
                    while (i < n - 1 && r >= li[i]) r -= li[i++];
                sa_use(g, k);
                bk[i]++; bk[2 * n] += g->outdeg[i]; bk[2 * n + 1] += g->indeg[i];
                sa_net(g, i, g->pb[k], g->pb[k + 1], g->sb[k], g->sb[k + 1], theta + g->pb[k], Jb ? Jb + g->pb[k] : 0,
                       fixed ? fixed + k * nn : 0);
                sa_use(g, 0);
                done = 1;
            }
            if (done) continue;
            int i = 0;
            while (i < n - 1 && r >= g->lr[i]) r -= g->lr[i++];
            cnt[2 * n + 3] += g->outdeg[i]; cnt[2 * n + 4] += g->indeg[i];
            sa_net(g, i, 0, g->pb[1], 0, g->sb[1], theta, Jb, fixed);
            cnt[0]++; cnt[2 + i]++;
        }
        for (int k = 0; k < K; k++) {
            uint8_t *xo = xout + ((size_t)b * K + k) * nn;
            sa_use(g, k);
            for (int a = 0; a < n; a++) for (int c = 0; c < n; c++) xo[(size_t)a * n + c] = (uint8_t)sa_has(g, a, c);
        }
        sa_use(g, 0);
        for (size_t a = 0; a < (size_t)nb * n; a++) zout[(size_t)b * nb * n + a] = g->zr[a];
    }
    kfree(sb); kfree(lb);
    sa_free(g);
    return 0;
}

/* for tests: at the networks x (K x n x n) and behaviours z (raw, nb x n), every slot's row for actor i (n x ns,
   as rows[slot][j]; network k's slots deciding on network k), then each behaviour parameter's statistics at
   zc_i - 1, zc_i, zc_i + 1 (3 x kz) */
EXPORT int saom_change(const int32_t *spec, const double *data, const uint8_t *x, const double *z, int i, double *out) {
    sa_t *g = sa_new(spec, data, 1, 0);
    if (!g) return -2;
    int n = g->n;
    sa_load(g, x, g->K > 1 ? x + (size_t)n * n : 0, z);
    for (int k = 0; k < g->K; k++) { sa_use(g, k); sa_rows(g, i, g->sb[k], g->sb[k + 1]); }
    sa_use(g, 0);
    for (size_t a = 0; a < (size_t)g->ns * n; a++) out[a] = g->rows[a];
    for (int b = 0; b < g->nb; b++) sa_bstatsb(g, b, i, out + (size_t)g->ns * n + 3 * g->zb[b]);
    sa_free(g);
    return 0;
}

/* ==== SAOM maximum likelihood: Metropolis-Hastings over a period's chain of ministeps (saomml.py) ==== */
/* a chain's ministep (i, j): j < n actor i's network ministep (j = i: no change), j = n + 1 + d its behaviour
   ministep by d = -1, 0, 1 */
static void ml_do(sa_t *g, int i, int j) {      /* applies it; a behaviour's is undone by ml_undo */
    int n = g->n;
    if (j < n) { if (j != i) sa_toggle(g, i, j); }
    else { g->zr[i] += j - n - 1; g->zc[i] = g->zr[i] - g->data[0]; }
}
static void ml_undo(sa_t *g, int i, int j) {
    int n = g->n;
    if (j < n) { if (j != i) sa_toggle(g, i, j); }
    else { g->zr[i] -= j - n - 1; g->zc[i] = g->zr[i] - g->data[0]; }
}

/* the log-probability of ministep (i, j) at the state now (-inf: impossible); J (or 0) gets its score functions
   (kn network effects, then kz behaviour ones) and H (or 0) the covariance of the effects' changes under its
   choice ((kn + kz) squared), with m a kn + kz buffer */
static double ml_step(sa_t *g, int i, int j, const double *theta, double *J, double *H, double *m) {
    int n = g->n, kn = g->kn, k = kn + g->kz, mo, x, p0, np;
    double *E = g->E, Ub[3] = {0, 0, 0}, *U, mx = -KINF, sum = 0;
    if (j < n) {
        sa_util(g, i, 0, kn, 0, g->ns, theta, g->fixed);
        U = g->P; mo = n; x = j; p0 = 0; np = kn;
    } else {                                     /* as sa_beh: E[p * 3 + d] the change from staying */
        sa_bstats(g, i, E);
        U = Ub; mo = 3; x = j - n; p0 = kn; np = g->kz;
        for (int p = 0; p < np; p++) {
            double *s = E + 3 * p;
            s[0] -= s[1]; s[2] -= s[1]; s[1] = 0;
            Ub[0] += theta[kn + p] * s[0]; Ub[2] += theta[kn + p] * s[2];
        }
        for (int d = 0; d < 3; d += 2)
            if (g->zr[i] + (d - 1) < g->data[3] || g->zr[i] + (d - 1) > g->data[4]) Ub[d] = -KINF;
    }
    for (int y = 0; y < mo; y++) if (U[y] > mx) mx = U[y];
    double lp = U[x] - mx;
    for (int y = 0; y < mo; y++) { U[y] = kexp(U[y] - mx); sum += U[y]; }
    lp -= klog(sum);
    if (!J) return lp;
    for (int p = 0; p < np; p++) {
        const double *e = E + (size_t)p * mo;
        double s = 0;
        for (int y = 0; y < mo; y++) s += U[y] * e[y];
        m[p] = s / sum;
        J[p0 + p] += e[x] - m[p];
    }
    for (int p = 0; p < np; p++)
        for (int q = 0; q <= p; q++) {
            const double *a = E + (size_t)p * mo, *b = E + (size_t)q * mo;
            double s = 0;
            for (int y = 0; y < mo; y++) s += U[y] * a[y] * b[y];
            H[(p0 + p) * k + p0 + q] += s / sum - m[p] * m[q];
            if (q < p) H[(p0 + q) * k + p0 + p] = H[(p0 + p) * k + p0 + q];
        }
    return lp;
}

typedef struct { sa_t *g; const int32_t *I, *J; int cur; } ml_t;
static void ml_seek(ml_t *c, int a) {           /* the state before step a */
    while (c->cur < a) { int r = c->cur++; ml_do(c->g, c->I[r], c->J[r]); }
    while (c->cur > a) { int r = --c->cur; ml_undo(c->g, c->I[r], c->J[r]); }
}

/* steps proposals (saomml._mh's, with its probabilities) on one period's chain I, J (*len steps, room for cap)
   from network x0 and behaviour z0 (raw values, or 0), at the effects' weights theta (network, then behaviour)
   and actors' rates lam (network) and lz (behaviour, or 0: none); fixed (n x n bytes, or 0): ties that can't
   change; act (n bytes, or 0: all): actors present (others are never picked as alters); fr (nfr pairs, chain
   ministeps): the tie variables (i, j) and behaviour steps (i, n: down, i, n + 2: up) whose period end is free
   (missing there), so a tenth of the proposals add one of them at the chain's end or drop it from there;
   lmax: the longest permutation. Then out gets the chain's score functions (k = kn + kz), its information
   (k x k: the sum of the steps' covariances), the accepted and tried proposals of each kind (5 + 5) and the
   sum of the steps' log-probabilities. Returns 0, -2 out of memory. */
EXPORT int saom_ml(const int32_t *spec, const double *data, const double *theta, const double *lam, const double *lz,
                   const uint8_t *x0, const double *z0, const uint8_t *fixed, const uint8_t *act, const int32_t *fr,
                   int nfr, int32_t *I, int32_t *J, int32_t *len, int cap, int steps, int lmax, uint32_t seed_lo,
                   uint32_t seed_hi, double *out) {
    sa_t *g = sa_new(spec, data, seed_lo, seed_hi);
    if (!g) return -2;
    int n = g->n, k = g->kn + g->kz, R = *len, D = 0, N = 0, K = lz ? 2 : 1, n3 = n + 3;
    double *lp = kalloc(16 * ((size_t)cap + 1) + 8 * (size_t)k), *tmp = lp + cap + 1, *m = tmp + cap + 1;
    int32_t *cnt = kalloc(4 * (size_t)n * n3 + 8 * ((size_t)cap + 1)), *pi = cnt + (size_t)n * n3, *pj = pi + cap + 1;
    uint8_t *isfr = kalloc((size_t)n * n3);
    if (!lp || !cnt || !isfr) { kfree(lp); kfree(cnt); kfree(isfr); sa_free(g); return -2; }
    zero(cnt, 4 * (size_t)n * n3); zero(isfr, (size_t)n * n3);
    for (int f = 0; f < nfr; f++) isfr[fr[2 * f] * n3 + fr[2 * f + 1]] = 1;
    zero(out, 8 * ((size_t)k + (size_t)k * k + 11));
    double *acc = out + k + k * k, *tried = acc + 5, *ll = tried + 5;
    sa_load(g, x0, 0, z0);
    g->fixed = fixed;
    if (act) for (int a = 0; a < n; a++) g->act[a] = act[a];
#define ML_NULL(i, j) ((j) == (i) || (j) == n + 1)
#define ML_RATE(i, j) ((j) < n ? lam[i] : lz[i])
    ml_t c = {g, I, J, 0};
    for (int r = 0; r < R; r++) {
        lp[r] = ml_step(g, I[r], J[r], theta, 0, 0, 0);
        ml_do(g, I[r], J[r]);
        if (ML_NULL(I[r], J[r])) D++; else { cnt[I[r] * n3 + J[r]]++; N++; }
    }
    c.cur = R;
    double lK = klog(K), lnn = klog(n * (n - 1.0)), l2n = klog(n);
    for (int s = 0; s < steps; s++) {
        if (nfr && unif(&g->R) < 0.1) {              /* the end of a free variable: add or drop the last step */
            if (unif(&g->R) < 0.5) {
                if (R + 1 > cap) continue;
                int f = (int)below(&g->R, nfr), i = fr[2 * f], j = fr[2 * f + 1];
                double r = ML_RATE(i, j);
                if (!(r > 0)) continue;
                ml_seek(&c, R);
                double l = ml_step(g, i, j, theta, 0, 0, 0);
                if (klog(unif(&g->R)) < klog(r) + l + klog(nfr) - klog(R + 1.0)) {
                    I[R] = i; J[R] = j; lp[R] = l; R++; N++; cnt[i * n3 + j]++;
                }
            } else if (R && isfr[I[R - 1] * n3 + J[R - 1]]) {
                int i = I[R - 1], j = J[R - 1];
                if (klog(unif(&g->R)) < klog(R) - klog(ML_RATE(i, j)) - lp[R - 1] - klog(nfr)) {
                    ml_seek(&c, R - 1);
                    R--; N--; cnt[i * n3 + j]--;
                }
            }
            continue;
        }
        double u = unif(&g->R);
        int kind = u < 0.1 ? 0 : u < 0.2 ? 1 : u < 0.6 ? 2 : u < 0.8 ? 3 : 4, ok = 0;
        tried[kind]++;
        if (kind == 0 && R + 1 <= cap) {                     /* insert a no-change step at a */
            int t = K == 2 ? (int)below(&g->R, 2) : 0;
            int i = (int)below(&g->R, n), a = (int)below(&g->R, R + 1), j = t ? n + 1 : i;
            double r = ML_RATE(i, j);
            if (r > 0) {
                ml_seek(&c, a);
                double l = ml_step(g, i, j, theta, 0, 0, 0);
                if (klog(unif(&g->R)) < klog(r * K * n) + l - klog(D + 1.0)) {
                    for (int q = R; q > a; q--) { I[q] = I[q - 1]; J[q] = J[q - 1]; lp[q] = lp[q - 1]; }
                    I[a] = i; J[a] = j; lp[a] = l; R++; D++; ok = 1;
                }
            }
        } else if (kind == 1 && D) {                         /* delete one */
            int q = (int)below(&g->R, D), a = 0;
            for (;; a++) if (ML_NULL(I[a], J[a]) && q-- == 0) break;
            if (klog(unif(&g->R)) < klog(D) - klog(ML_RATE(I[a], J[a]) * K * n) - lp[a]) {
                ml_seek(&c, a);
                for (int r = a; r < R - 1; r++) { I[r] = I[r + 1]; J[r] = J[r + 1]; lp[r] = lp[r + 1]; }
                R--; D--; ok = 1;
            }
        } else if (kind == 2 && R >= 2) {                    /* permute L steps from a */
            int L = 2 + (int)below(&g->R, (lmax < R ? lmax : R) - 1), a = (int)below(&g->R, R - L + 1);
            for (int x = 0; x < L; x++) { pi[x] = I[a + x]; pj[x] = J[a + x]; }
            for (int x = L - 1; x > 0; x--) {
                int y = (int)below(&g->R, x + 1), t = pi[x];
                pi[x] = pi[y]; pi[y] = t; t = pj[x]; pj[x] = pj[y]; pj[y] = t;
            }
            ml_seek(&c, a);
            double nw = 0, old = 0;
            for (int x = 0; x < L; x++) {
                tmp[x] = ml_step(g, pi[x], pj[x], theta, 0, 0, 0);
                nw += tmp[x]; old += lp[a + x];
                ml_do(g, pi[x], pj[x]);
            }
            for (int x = L - 1; x >= 0; x--) ml_undo(g, pi[x], pj[x]);
            if (klog(unif(&g->R)) < nw - old) {
                for (int x = 0; x < L; x++) { I[a + x] = pi[x]; J[a + x] = pj[x]; lp[a + x] = tmp[x]; }
                ok = 1;
            }
        } else if (kind == 3 && R + 2 <= cap) {              /* insert a cancelling pair at a < b (new places) */
            int t = K == 2 ? (int)below(&g->R, 2) : 0, i = (int)below(&g->R, n), j, j2;
            double lw;                                       /* log of: options / 2 x the deletion's weight */
            if (!t) {
                j = (int)below(&g->R, n - 1);
                j += j >= i;
                j2 = j;
                lw = lnn - klog(cnt[i * n3 + j] + 1.0);
            } else {                                         /* a behaviour step up and one down, either order */
                j = below(&g->R, 2) ? n + 2 : n;
                j2 = 2 * n + 2 - j;
                lw = l2n + klog(1.0 / (cnt[i * n3 + n] + 1) + 1.0 / (cnt[i * n3 + n + 2] + 1));
            }
            int a = (int)below(&g->R, R + 2), b = (int)below(&g->R, R + 1);
            if (b >= a) b++; else { int x = a; a = b; b = x; }
            double r = ML_RATE(i, j);
            if (r > 0) {
                ml_seek(&c, a);
                double nw = tmp[0] = ml_step(g, i, j, theta, 0, 0, 0), old = 0;
                ml_do(g, i, j);
                for (int q = a; q < b - 1; q++) {
                    tmp[q - a + 1] = ml_step(g, I[q], J[q], theta, 0, 0, 0);
                    nw += tmp[q - a + 1]; old += lp[q];
                    ml_do(g, I[q], J[q]);
                }
                nw += tmp[b - a] = ml_step(g, i, j2, theta, 0, 0, 0);
                for (int q = b - 2; q >= a; q--) ml_undo(g, I[q], J[q]);
                ml_undo(g, i, j);
                if (klog(unif(&g->R)) < 2 * klog(r) + lK + lw + nw - old - klog(N + 2.0)) {
                    for (int q = R - 1; q >= b - 1; q--) { I[q + 2] = I[q]; J[q + 2] = J[q]; lp[q + 2] = lp[q]; }
                    for (int q = b - 2; q >= a; q--) { I[q + 1] = I[q]; J[q + 1] = J[q]; }
                    I[a] = I[b] = i; J[a] = j; J[b] = j2;
                    for (int q = a; q <= b; q++) lp[q] = tmp[q - a];
                    R += 2; N += 2; cnt[i * n3 + j]++; cnt[i * n3 + j2]++; ok = 1;
                }
            }
        } else if (kind == 4 && N) {                         /* delete a cancelling pair */
            int q = (int)below(&g->R, N), r1 = 0;
            for (;; r1++) if (!ML_NULL(I[r1], J[r1]) && q-- == 0) break;
            int i = I[r1], j = J[r1], j2 = j < n ? j : 2 * n + 2 - j, cc = cnt[i * n3 + j2] - (j2 == j);
            if (cc >= 1) {
                int k2 = (int)below(&g->R, cc), r2 = 0;
                for (;; r2++) if (r2 != r1 && I[r2] == i && J[r2] == j2 && k2-- == 0) break;
                int a = r1 < r2 ? r1 : r2, b = r1 < r2 ? r2 : r1;
                double lw = j < n ? lnn - klog(cc) : l2n + klog(1.0 / cnt[i * n3 + n] + 1.0 / cnt[i * n3 + n + 2]);
                ml_seek(&c, a);
                double nw = 0, old = lp[a] + lp[b];
                for (int x = a + 1; x < b; x++) {
                    tmp[x - a - 1] = ml_step(g, I[x], J[x], theta, 0, 0, 0);
                    nw += tmp[x - a - 1]; old += lp[x];
                    ml_do(g, I[x], J[x]);
                }
                for (int x = b - 1; x > a; x--) ml_undo(g, I[x], J[x]);
                if (klog(unif(&g->R)) < nw - old + klog(N) - lw - 2 * klog(ML_RATE(i, j)) - lK) {
                    for (int x = a + 1; x < b; x++) { I[x - 1] = I[x]; J[x - 1] = J[x]; lp[x - 1] = tmp[x - a - 1]; }
                    for (int x = b + 1; x < R; x++) { I[x - 2] = I[x]; J[x - 2] = J[x]; lp[x - 2] = lp[x]; }
                    R -= 2; N -= 2; cnt[i * n3 + j]--; cnt[i * n3 + j2]--; ok = 1;
                }
            }
        }
        acc[kind] += ok;
    }
#undef ML_NULL
#undef ML_RATE
    ml_seek(&c, 0);
    for (int r = 0; r < R; r++) {
        *ll += ml_step(g, I[r], J[r], theta, out, out + k, m);
        ml_do(g, I[r], J[r]);
    }
    *len = R;
    kfree(lp); kfree(cnt); kfree(isfr); sa_free(g);
    return 0;
}
