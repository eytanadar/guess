/* OpenOrd's force-directed layout (layout's graph.cpp and DensityGrid.cpp), ported to C for
   openOrdLayout (py/guess/openord.py): the five-stage schedule (liquid, expansion, cooldown,
   crunch, simmer), the coarse and fine density grids and edge cutting, for one process.
   The multilevel steps (average-link clustering, coarsening, refining) are in Python.

   Ported from OpenOrd 1.0 (S. Martin, W. M. Brown, R. Klavans, K. Boyack), under this license:

   Copyright 2007 Sandia Corporation. Under the terms of Contract DE-AC04-94AL85000 with Sandia
   Corporation, the U.S. Government retains certain rights in this software.

   All rights reserved.

   Redistribution and use in source and binary forms, with or without modification, are permitted
   provided that the following conditions are met:

     * Redistributions of source code must retain the above copyright notice, this list of
       conditions and the following disclaimer.
     * Redistributions in binary form must reproduce the above copyright notice, this list of
       conditions and the following disclaimer in the documentation and/or other materials
       provided with the distribution.
     * Neither the name of Sandia National Laboratories nor the names of its contributors may be
       used to endorse or promote products derived from this software without specific prior
       written permission.

   THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR
   IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND
   FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR
   CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
   DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
   DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
   WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY
   WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

   Differences from OpenOrd: random numbers come from a hash of (seed, pass, node), not rand(), so
   the browser's .wasm and the native library give the same layout and a later threaded version
   could too; a node with no edges left stays where it is (OpenOrd reads an unset variable); grid
   cells are clamped to the grid (OpenOrd stops the program). Arithmetic is in float, with
   OpenOrd's mix of float and double, and no fused multiply-adds, so both builds round alike.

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
#define OSQRTF sqrtf
#else
#define OSQRTF __builtin_sqrtf
#endif

/* threads: native builds only (the .wasm has no threads yet; Windows' cl has no pthreads). A batched
   layout gives the same positions with any number of threads, including one. */
#if !defined(__wasm__) && !defined(_WIN32)
#define OO_THREADS 1
#include <pthread.h>
#include <stdatomic.h>
#endif
#define OO_MAX_THREADS 64

void *kalloc(size_t bytes);
void kfree(void *p);
EXPORT void oo_free(void *p);

#define GRID_SIZE 1000
#define RADIUS 10
#define DIAM (2 * RADIUS + 1)
#define HALF_VIEW 2000
#define VIEW_TO_GRID .25

typedef struct { int iterations; float temperature, attraction, damping_mult; } sched_t;

typedef struct {
    int n;
    const int32_t *off, *adj;
    float *w;                         /* normalized weights, per arc */
    uint8_t *alive;                   /* arc still in its tail's list (edge cutting removes it) */
    int32_t *live;                    /* arcs left per node */
    float *x, *y, *sx, *sy;           /* positions, and where each node was last added to the grid */
    float *density, fall[DIAM * DIAM];
    int32_t *head, *tail, *next;      /* fine grid: a FIFO of points per cell, as OpenOrd's deques */
    float *bx, *by;
    int32_t spare;
    int stage, iterations;
    float temperature, attraction, damping_mult, min_edges;
    float cut_end, cut_length_end, cut_off_length, cut_rate;
    int first_add, fine_first_add, fine;
    sched_t liquid, expansion, cooldown, crunch, simmer;
    uint64_t seed;
    uint32_t pass;
    uint8_t *fixed;                   /* pinned nodes: never moved, still in the density grid */
    int batch, threads;               /* batch > 0: nodes move in batches of that many (see update_batched) */
    float *nx, *ny;                   /* a batch's proposed positions */
#ifdef OO_THREADS
    void *pool;
#endif
} oo_t;

static inline int gridi(float v) { float t = v + HALF_VIEW; return (int)(((double)t + .5) * VIEW_TO_GRID); }
static inline int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

static inline uint64_t mix(uint64_t z) {
    z += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
/* uniform in [0, 1) for node i's k-th draw in this pass: no shared stream, so nodes could be
   updated in any order or in parallel and draw the same numbers */
static inline float uni(const oo_t *s, int i, int k) {
    uint64_t h = mix(s->seed ^ mix(((uint64_t)s->pass << 34) ^ ((uint64_t)(uint32_t)i << 2) ^ (uint64_t)k));
    return (float)(h >> 40) * (1.0f / 16777216.0f);
}

/* ---- the density grid (DensityGrid.cpp) ---- */
static void coarse(oo_t *s, float x, float y, float sign) {
    int gx = clampi(gridi(x), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS;
    int gy = clampi(gridi(y), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS;
    const float *f = s->fall;
    for (int i = 0; i < DIAM; i++) {
        float *d = s->density + (size_t)(gy + i) * GRID_SIZE + gx;
        if (sign > 0) for (int j = 0; j < DIAM; j++) d[j] += *f++;
        else for (int j = 0; j < DIAM; j++) d[j] -= *f++;
    }
}
/* coarse() on grid rows [r0, r1) only: threads, each with its own rows, apply a batch's stamps in
   node order, so every cell gets the same additions in the same order as one thread */
static void coarse_rows(oo_t *s, float x, float y, float sign, int r0, int r1) {
    int gx = clampi(gridi(x), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS;
    int gy = clampi(gridi(y), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS;
    int a = r0 > gy ? r0 - gy : 0, b = r1 < gy + DIAM ? r1 - gy : DIAM;
    for (int i = a; i < b; i++) {
        const float *f = s->fall + i * DIAM;
        float *d = s->density + (size_t)(gy + i) * GRID_SIZE + gx;
        if (sign > 0) for (int j = 0; j < DIAM; j++) d[j] += f[j];
        else for (int j = 0; j < DIAM; j++) d[j] -= f[j];
    }
}
static inline int cell(float x, float y) {
    return clampi(gridi(y), 0, GRID_SIZE - 1) * GRID_SIZE + clampi(gridi(x), 0, GRID_SIZE - 1);
}
/* OpenOrd's fineSubtract pops the front of the cell's deque, whichever node put it there */
static void fine_sub(oo_t *s, int i) {
    int c = cell(s->sx[i], s->sy[i]), e = s->head[c];
    if (e < 0) return;
    s->head[c] = s->next[e];
    if (s->head[c] < 0) s->tail[c] = -1;
    s->next[e] = s->spare; s->spare = e;
}
static void fine_add(oo_t *s, int i) {
    int c = cell(s->x[i], s->y[i]), e = s->spare;
    s->sx[i] = s->x[i]; s->sy[i] = s->y[i];
    if (e < 0) return;
    s->spare = s->next[e];
    s->bx[e] = s->x[i]; s->by[e] = s->y[i]; s->next[e] = -1;
    if (s->tail[c] >= 0) s->next[s->tail[c]] = e; else s->head[c] = e;
    s->tail[c] = e;
}
static void grid_add(oo_t *s, int i) {
    if (s->fine) { fine_add(s, i); return; }
    coarse(s, s->x[i], s->y[i], 1.0f);
    s->sx[i] = s->x[i]; s->sy[i] = s->y[i];
}
static void grid_sub(oo_t *s, int i) {
    if (s->fine && !s->fine_first_add) fine_sub(s, i);
    else if (!s->first_add) coarse(s, s->sx[i], s->sy[i], -1.0f);
}
static float get_density(const oo_t *s, float nx, float ny) {
    int gx = gridi(nx), gy = gridi(ny), edge = 10;
    if (gx > GRID_SIZE - edge || gx < edge) return 10000;
    if (gy > GRID_SIZE - edge || gy < edge) return 10000;
    float density = 0;
    if (s->fine) {
        for (int i = gy - 1; i <= gy + 1; i++)
            for (int j = gx - 1; j <= gx + 1; j++)
                for (int e = s->head[i * GRID_SIZE + j]; e >= 0; e = s->next[e]) {
                    float dx = nx - s->bx[e], dy = ny - s->by[e];
                    float d = dx * dx + dy * dy;
                    density += 1e-4 / (d + 1e-50);
                }
    } else {
        density = s->density[(size_t)gy * GRID_SIZE + gx];
        density *= density;
    }
    return density;
}

/* ---- one node (graph.cpp's Compute_Node_Energy, Solve_Analytic, update_node_pos) ---- */
static float node_energy(const oo_t *s, int i) {
    float af = s->attraction * s->attraction * s->attraction * s->attraction * 2e-2;
    float e = 0, xi = s->x[i], yi = s->y[i];
    for (int k = s->off[i]; k < s->off[i + 1]; k++) {
        if (!s->alive[k]) continue;
        int j = s->adj[k];
        float dx = xi - s->x[j], dy = yi - s->y[j];
        float d = dx * dx + dy * dy;
        if (s->stage < 2) d *= d;
        if (s->stage == 0) d *= d;
        e += s->w[k] * af * d;
    }
    return e + get_density(s, xi, yi);
}

static void solve_analytic(oo_t *s, int i, float *px, float *py) {
    float tw = 0, x = 0, y = 0, xc = 0, yc = 0;
    *px = s->x[i]; *py = s->y[i];
    for (int k = s->off[i]; k < s->off[i + 1]; k++) {
        if (!s->alive[k]) continue;
        float w = s->w[k];
        tw += w; x += w * s->x[s->adj[k]]; y += w * s->y[s->adj[k]];
    }
    if (tw > 0) {
        xc = x / tw; yc = y / tw;
        float damping = 1.0 - s->damping_mult;
        *px = damping * s->x[i] + (1.0 - damping) * xc;
        *py = damping * s->y[i] + (1.0 - damping) * yc;
    }
    if (s->min_edges == 99) return;
    if (s->cut_end >= 39500) return;
    if (s->live[i] < s->min_edges) return;
    float nc = OSQRTF((float)s->live[i]), longest = 0;
    int at = -1;
    for (int k = s->off[i]; k < s->off[i + 1]; k++) {
        if (!s->alive[k]) continue;
        float dx = xc - s->x[s->adj[k]], dy = yc - s->y[s->adj[k]];
        float d = dx * dx + dy * dy;
        d *= nc;
        if (d > longest) { longest = d; at = k; }
    }
    if (at >= 0 && longest > s->cut_off_length) { s->alive[at] = 0; s->live[i]--; }
}

/* The density at (nx, ny) without node i's own share, reading the grids only (threads can share
   them): what get_density gives after grid_sub(i) in propose. */
static float density_without(const oo_t *s, int i, float nx, float ny) {
    int gx = gridi(nx), gy = gridi(ny), edge = 10;
    if (gx > GRID_SIZE - edge || gx < edge) return 10000;
    if (gy > GRID_SIZE - edge || gy < edge) return 10000;
    float density = 0;
    if (s->fine) {
        /* fine_sub drops the first point of node i's cell, whoever put it there (as OpenOrd) */
        int own = s->fine_first_add ? -1 : s->head[cell(s->sx[i], s->sy[i])];
        for (int a = gy - 1; a <= gy + 1; a++)
            for (int b = gx - 1; b <= gx + 1; b++)
                for (int e = s->head[a * GRID_SIZE + b]; e >= 0; e = s->next[e]) {
                    if (e == own) continue;
                    float dx = nx - s->bx[e], dy = ny - s->by[e];
                    float d = dx * dx + dy * dy;
                    density += 1e-4 / (d + 1e-50);
                }
    } else {
        density = s->density[(size_t)gy * GRID_SIZE + gx];
        if (!s->first_add) {          /* node i's stamp, as coarse() put it at (sx, sy) */
            int ox = gx - (clampi(gridi(s->sx[i]), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS);
            int oy = gy - (clampi(gridi(s->sy[i]), RADIUS, GRID_SIZE - 1 - RADIUS) - RADIUS);
            if (ox >= 0 && ox < DIAM && oy >= 0 && oy < DIAM) density -= s->fall[oy * DIAM + ox];
        }
        density *= density;
    }
    return density;
}
static float energy_at(const oo_t *s, int i, float xi, float yi) {
    float af = s->attraction * s->attraction * s->attraction * s->attraction * 2e-2;
    float e = 0;
    for (int k = s->off[i]; k < s->off[i + 1]; k++) {
        if (!s->alive[k]) continue;
        int j = s->adj[k];
        float dx = xi - s->x[j], dy = yi - s->y[j];
        float d = dx * dx + dy * dy;
        if (s->stage < 2) d *= d;
        if (s->stage == 0) d *= d;
        e += s->w[k] * af * d;
    }
    return e + density_without(s, i, xi, yi);
}
/* propose without touching the grids; edge cutting changes only node i's own arcs */
static void propose_pure(oo_t *s, int i, float *nx, float *ny) {
    float px, py, jump = .010 * s->temperature;
    float e0 = energy_at(s, i, s->x[i], s->y[i]);
    solve_analytic(s, i, &px, &py);
    float rx = px + (.5 - uni(s, i, 0)) * jump;
    float ry = py + (.5 - uni(s, i, 1)) * jump;
    float e1 = energy_at(s, i, rx, ry);
    if (e0 < e1) { *nx = px; *ny = py; } else { *nx = rx; *ny = ry; }
}
/* a pinned node: put in the grid once (in each grid), never moved */
static void fixed_pass(oo_t *s, int i) {
    if (s->fine ? s->fine_first_add : s->first_add) grid_add(s, i);
}

/* Node i's move, from the shared state: its density is taken out and put back, and edge cutting
   touches only its own arcs. A parallel version would propose for a batch of nodes, then commit
   them in order (OpenOrd's MPI scheme). */
static void propose(oo_t *s, int i, float *nx, float *ny) {
    float ox = s->x[i], oy = s->y[i], e0, e1, px, py;
    float jump = .010 * s->temperature;
    grid_sub(s, i);
    e0 = node_energy(s, i);
    solve_analytic(s, i, &px, &py);
    float rx = px + (.5 - uni(s, i, 0)) * jump;
    float ry = py + (.5 - uni(s, i, 1)) * jump;
    s->x[i] = rx; s->y[i] = ry;
    e1 = node_energy(s, i);
    s->x[i] = ox; s->y[i] = oy;
    if (!s->fine && !s->first_add) grid_add(s, i);
    else if (!s->fine_first_add) grid_add(s, i);
    if (e0 < e1) { *nx = px; *ny = py; } else { *nx = rx; *ny = ry; }
}

static void commit(oo_t *s, int i, float nx, float ny) {
    grid_sub(s, i);
    s->x[i] = nx; s->y[i] = ny;
    grid_add(s, i);
}

/* a batch's coarse-grid updates, on rows [r0, r1): as commit() (and fixed_pass) per node, in order */
static void stamp_rows(oo_t *s, int j, int K, int r0, int r1) {
    int c = 0;
    for (int i = j; i < s->n; i += K, c++) {
        if (s->fixed && s->fixed[i]) {
            if (s->first_add) coarse_rows(s, s->x[i], s->y[i], 1.0f, r0, r1);
            continue;
        }
        if (!s->first_add) coarse_rows(s, s->sx[i], s->sy[i], -1.0f, r0, r1);
        coarse_rows(s, s->nx[c], s->ny[c], 1.0f, r0, r1);
    }
}

/* batch j is nodes j, j + K, j + 2K, ... (K batches): neighbours, often numbered together, land in
   different batches instead of all moving toward each other's old places at once */
static void stripe(oo_t *s, int j, int K, int k, int nt) {
    int c = 0;
    for (int i = j; i < s->n; i += K, c++)
        if (c % nt == k && !(s->fixed && s->fixed[i])) propose_pure(s, i, s->nx + c, s->ny + c);
}
#ifdef OO_THREADS
typedef struct {
    oo_t *s;
    pthread_t tid[OO_MAX_THREADS];
    int nt, b, e, job;                /* job 0: propose batch b of e; 1: its stamps, by rows */
    atomic_int gen, done, quit;
} pool_t;
typedef struct { pool_t *p; int k; } worker_t;
static worker_t workers[OO_MAX_THREADS];

static void *work(void *arg) {
    worker_t *w = arg;
    pool_t *p = w->p;
    int last = 0;
    for (;;) {
        int g;
        while ((g = atomic_load(&p->gen)) == last) ;
        last = g;
        if (atomic_load(&p->quit)) return 0;
        if (p->job) stamp_rows(p->s, p->b, p->e, GRID_SIZE * w->k / p->nt, GRID_SIZE * (w->k + 1) / p->nt);
        else stripe(p->s, p->b, p->e, w->k, p->nt);
        atomic_fetch_add(&p->done, 1);
    }
}
#endif

/* OpenOrd's parallel scheme: a batch of nodes proposes moves from the same state (in parallel),
   then the moves are made in node order. Any number of threads gives the same layout. */
static void update_batched(oo_t *s) {
    int K = (s->n + s->batch - 1) / s->batch;
    for (int j = 0; j < K; j++) {
        int rows = 0;                 /* coarse stamps applied by rows (in parallel) */
#ifdef OO_THREADS
        pool_t *p = s->pool;
        if (p) {
            p->b = j; p->e = K; p->job = 0;
            atomic_store(&p->done, 0);
            atomic_fetch_add(&p->gen, 1);
            stripe(s, j, K, 0, p->nt);
            while (atomic_load(&p->done) < p->nt - 1) ;
            if (!s->fine) {
                p->job = 1;
                atomic_store(&p->done, 0);
                atomic_fetch_add(&p->gen, 1);
                stamp_rows(s, j, K, 0, GRID_SIZE / p->nt);
                while (atomic_load(&p->done) < p->nt - 1) ;
                rows = 1;
            }
        } else
#endif
        stripe(s, j, K, 0, 1);
        if (!s->fine && !rows) { stamp_rows(s, j, K, 0, GRID_SIZE); rows = 1; }
        int c = 0;
        for (int i = j; i < s->n; i += K, c++) {
            if (rows) {               /* the grid is done: positions only, as grid_add leaves them */
                if (s->fixed && s->fixed[i]) { if (s->first_add) { s->sx[i] = s->x[i]; s->sy[i] = s->y[i]; } }
                else { s->x[i] = s->sx[i] = s->nx[c]; s->y[i] = s->sy[i] = s->ny[c]; }
            } else if (s->fixed && s->fixed[i]) fixed_pass(s, i);
            else commit(s, i, s->nx[c], s->ny[c]);
        }
    }
}

static void update_nodes(oo_t *s) {
    if (s->batch > 0) update_batched(s);
    else for (int i = 0; i < s->n; i++) {
        float nx, ny;
        if (s->fixed && s->fixed[i]) { fixed_pass(s, i); continue; }
        propose(s, i, &nx, &ny);
        commit(s, i, nx, ny);
    }
    s->first_add = 0;
    if (s->fine) s->fine_first_add = 0;
    s->pass++;
}

/* graph::ReCompute's schedule: one pass, then the stage's variables; 0 once done */
static int recompute(oo_t *s) {
    update_nodes(s);
    if (s->stage == 0) {
        if (s->iterations < s->liquid.iterations) {
            s->temperature = s->liquid.temperature;
            s->attraction = s->liquid.attraction;
            s->damping_mult = s->liquid.damping_mult;
            s->iterations++;
        } else {
            s->temperature = s->expansion.temperature;
            s->attraction = s->expansion.attraction;
            s->damping_mult = s->expansion.damping_mult;
            s->iterations = 0;
            s->stage = 1;
        }
    }
    if (s->stage == 1) {
        if (s->iterations < s->expansion.iterations) {
            if (s->attraction > 1) s->attraction -= .05;
            if (s->min_edges > 12) s->min_edges -= .05;
            s->cut_off_length -= s->cut_rate;
            if (s->damping_mult > .1) s->damping_mult -= .005;
            s->iterations++;
        } else {
            s->min_edges = 12;
            s->damping_mult = s->cooldown.damping_mult;
            s->stage = 2;
            s->attraction = s->cooldown.attraction;
            s->temperature = s->cooldown.temperature;
            s->iterations = 0;
        }
    } else if (s->stage == 2) {
        if (s->iterations < s->cooldown.iterations) {
            if (s->temperature > 50) s->temperature -= 10;
            if (s->cut_off_length > s->cut_length_end) s->cut_off_length -= s->cut_rate * 2;
            if (s->min_edges > 1) s->min_edges -= .2;
            s->iterations++;
        } else {
            s->cut_off_length = s->cut_length_end;
            s->temperature = s->crunch.temperature;
            s->damping_mult = s->crunch.damping_mult;
            s->min_edges = 1;
            s->stage = 3;
            s->iterations = 0;
            s->attraction = s->crunch.attraction;
        }
    } else if (s->stage == 3) {
        if (s->iterations < s->crunch.iterations) {
            s->iterations++;
        } else {
            s->iterations = 0;
            s->temperature = s->simmer.temperature;
            s->attraction = s->simmer.attraction;
            s->damping_mult = s->simmer.damping_mult;
            s->min_edges = 99;
            s->fine = 1;
            s->stage = 5;
        }
    } else if (s->stage == 5) {
        if (s->iterations < s->simmer.iterations) {
            if (s->temperature > 50) s->temperature -= 2;
            s->iterations++;
        } else {
            s->stage = 6;
        }
    } else if (s->stage == 6) {
        return 0;
    }
    return 1;
}

/* A layout of n nodes over the arcs off/adj (CSR, both directions, each row sorted, no
   self-loops) with weights w (> 0), starting from xy (x0 y0 x1 y1 ...). parms: OpenOrd's .parms
   file as 24 numbers (initial, liquid, expansion, cooldown, crunch, simmer; each iterations,
   temperature, attraction, damping_mult). fixed: NULL, or 1 for each pinned node. batch: 0 moves
   one node at a time (OpenOrd's single process); more moves that many at once, on `threads`
   threads where there are any. NULL when out of memory. */
EXPORT void *oo_new(int n, const int32_t *off, const int32_t *adj, const float *w, const float *xy,
                    const float *parms, float edge_cut, uint32_t seed, const uint8_t *fixed,
                    int batch, int threads) {
    oo_t *s = kalloc(sizeof(oo_t));
    if (!s) return 0;
    s->fixed = 0; s->nx = s->ny = 0;     /* oo_free may see them before they're set */
    int m = off[n];
    size_t cells = (size_t)GRID_SIZE * GRID_SIZE;
    s->n = n; s->off = off; s->adj = adj;
    s->w = kalloc(4 * (size_t)m + 4); s->alive = kalloc((size_t)m + 1); s->live = kalloc(4 * (size_t)n + 4);
    s->x = kalloc(4 * (size_t)n + 4); s->y = kalloc(4 * (size_t)n + 4);
    s->sx = kalloc(4 * (size_t)n + 4); s->sy = kalloc(4 * (size_t)n + 4);
    s->density = kalloc(4 * cells); s->head = kalloc(4 * cells); s->tail = kalloc(4 * cells);
    s->next = kalloc(4 * (size_t)n + 4); s->bx = kalloc(4 * (size_t)n + 4); s->by = kalloc(4 * (size_t)n + 4);
    if (!s->w || !s->alive || !s->live || !s->x || !s->y || !s->sx || !s->sy || !s->density || !s->head
        || !s->tail || !s->next || !s->bx || !s->by) { oo_free(s); return 0; }
    float top = -1;
    for (int k = 0; k < m; k++) if (w[k] > top) top = w[k];
    for (int k = 0; k < m; k++) { float v = w[k] / top; s->w[k] = v * (v < 0 ? -v : v); s->alive[k] = 1; }
    for (int i = 0; i < n; i++) {
        s->live[i] = off[i + 1] - off[i];
        s->x[i] = s->sx[i] = xy[2 * i]; s->y[i] = s->sy[i] = xy[2 * i + 1];
        s->next[i] = i + 1 < n ? i + 1 : -1;
    }
    s->spare = n ? 0 : -1;
    for (size_t c = 0; c < cells; c++) { s->density[c] = 0; s->head[c] = s->tail[c] = -1; }
    for (int i = -RADIUS; i <= RADIUS; i++)
        for (int j = -RADIUS; j <= RADIUS; j++) {
            float ai = (float)(i < 0 ? -i : i), aj = (float)(j < 0 ? -j : j);
            s->fall[(i + RADIUS) * DIAM + j + RADIUS] = (float)((RADIUS - (double)ai) / RADIUS) * (float)((RADIUS - (double)aj) / RADIUS);
        }
    sched_t *st[5] = {&s->liquid, &s->expansion, &s->cooldown, &s->crunch, &s->simmer};
    s->iterations = (int)parms[0]; s->temperature = parms[1]; s->attraction = parms[2]; s->damping_mult = parms[3];
    for (int k = 0; k < 5; k++) {
        const float *p = parms + 4 * (k + 1);
        st[k]->iterations = (int)p[0]; st[k]->temperature = p[1]; st[k]->attraction = p[2]; st[k]->damping_mult = p[3];
    }
    s->stage = 0; s->min_edges = 20;
    s->first_add = s->fine_first_add = 1; s->fine = 0;
    s->cut_end = s->cut_length_end = 40000.0 * (1.0 - edge_cut);
    if (s->cut_length_end <= 1.0) s->cut_length_end = 1.0;
    float start = 4.0 * s->cut_length_end;
    s->cut_off_length = start;
    s->cut_rate = (start - s->cut_length_end) / 400.0;
    s->seed = mix((uint64_t)seed + 0x5DEECE66Dull);
    s->pass = 0;
    s->batch = batch > 0 ? batch : 0;
    s->threads = threads < 1 ? 1 : threads > OO_MAX_THREADS ? OO_MAX_THREADS : threads;
#ifdef OO_THREADS
    s->pool = 0;
#endif
    if (fixed) {
        s->fixed = kalloc((size_t)n + 1);
        if (!s->fixed) { oo_free(s); return 0; }
        for (int i = 0; i < n; i++) s->fixed[i] = fixed[i];
    }
    if (s->batch) {
        s->nx = kalloc(4 * (size_t)s->batch); s->ny = kalloc(4 * (size_t)s->batch);
        if (!s->nx || !s->ny) { oo_free(s); return 0; }
    }
    return s;
}

/* up to `passes` passes of the schedule: 1 while there are more, 0 once done */
EXPORT int oo_run(void *p, int passes) {
    oo_t *s = p;
    int more = 1;
#ifdef OO_THREADS
    pool_t pool;
    int started = 0;
    if (s->batch && s->threads > 1) {
        pool.s = s; pool.nt = s->threads;
        atomic_init(&pool.gen, 0); atomic_init(&pool.done, 0); atomic_init(&pool.quit, 0);
        for (int k = 1; k < pool.nt; k++) {
            workers[k].p = &pool; workers[k].k = k;
            if (pthread_create(&pool.tid[k], 0, work, &workers[k])) break;
            started = k;
        }
        pool.nt = started + 1;               /* the threads that started, and this one */
        s->pool = pool.nt > 1 ? &pool : 0;
    }
#endif
    for (int k = 0; k < passes && more; k++) more = recompute(s);
#ifdef OO_THREADS
    if (s->pool) {
        atomic_store(&pool.quit, 1);
        atomic_fetch_add(&pool.gen, 1);
        for (int k = 1; k <= started; k++) pthread_join(pool.tid[k], 0);
        s->pool = 0;
    }
#endif
    return more;
}

/* positions (x0 y0 x1 y1 ...) and, per arc, 1 if the edge cutting left it in its tail's list */
EXPORT void oo_get(void *p, float *xy, uint8_t *alive) {
    oo_t *s = p;
    for (int i = 0; i < s->n; i++) { xy[2 * i] = s->x[i]; xy[2 * i + 1] = s->y[i]; }
    for (int k = 0; k < s->off[s->n]; k++) alive[k] = s->alive[k];
}

EXPORT void oo_free(void *p) {
    oo_t *s = p;
    if (!s) return;
    kfree(s->w); kfree(s->alive); kfree(s->live); kfree(s->x); kfree(s->y); kfree(s->sx); kfree(s->sy);
    kfree(s->density); kfree(s->head); kfree(s->tail); kfree(s->next); kfree(s->bx); kfree(s->by);
    kfree(s->fixed); kfree(s->nx); kfree(s->ny);
    kfree(s);
}
