/* All-sources shortest paths for GUESS's path-based node fields (stress, domain and proximity
   prestige, radiality, integration, wcloseness, groupCentrality's betweenness): one BFS (or
   Dijkstra with weights) per source over a CSR graph, keeping per source only what the fields
   need. Python (py/guess/ergmkernel.py, paths_*) builds the CSR arrays, deduplicated, without
   self-loops, and calls in chunks of sources so interrupts are seen between calls.

   Linked with ergm_kernel.c into one library (its kalloc / kfree). Path counts are doubles:
   exact up to 2^53, then rounded (64-bit integers would overflow on big graphs). */
#include <stdint.h>
#include <stddef.h>

#if defined(_MSC_VER) || defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

void *kalloc(size_t bytes);
void kfree(void *p);

/* BFS from s over the nodes with skip[v] == 0 (skip may be NULL): dist (-1 = unreached), sigma
   (shortest-path counts) and the visit order; returns how many nodes were reached, s included. */
static int bfs(int s, const int32_t *off, const int32_t *adj, const unsigned char *skip,
               int32_t *dist, double *sigma, int32_t *order) {
    int head = 0, tail = 0;
    dist[s] = 0; sigma[s] = 1.0; order[tail++] = s;
    while (head < tail) {
        int v = order[head++];
        for (int k = off[v]; k < off[v + 1]; k++) {
            int w = adj[k];
            if (skip && skip[w]) continue;
            if (dist[w] < 0) { dist[w] = dist[v] + 1; sigma[w] = 0.0; order[tail++] = w; }
            if (dist[w] == dist[v] + 1) sigma[w] += sigma[v];
        }
    }
    return tail;
}

/* binary heap of (key, node) for Dijkstra; lazy deletion */
static void hpush(double *hk, int32_t *hv, int *len, double key, int v) {
    int i = (*len)++;
    while (i > 0) {
        int p = (i - 1) / 2;
        if (hk[p] <= key) break;
        hk[i] = hk[p]; hv[i] = hv[p]; i = p;
    }
    hk[i] = key; hv[i] = v;
}
static void hpop(double *hk, int32_t *hv, int *len) {
    double key = hk[--(*len)];
    int v = hv[*len], i = 0, n = *len;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && hk[c + 1] < hk[c]) c++;
        if (key <= hk[c]) break;
        hk[i] = hk[c]; hv[i] = hv[c]; i = c;
    }
    hk[i] = key; hv[i] = v;
}

/* Sources s0..s1-1. Per source: reach[s] (nodes reached, s excluded), dsum[s] (their summed
   distance), dmax[s] (the largest). wt == NULL: hops; else Dijkstra over arc lengths wt (> 0).
   stress != NULL (hops only): adds, for every node, the number of shortest paths from s to
   other nodes that pass through it (Brandes' accumulation with counts instead of fractions).
   Returns 0, or -1 out of memory. */
EXPORT int paths_sweep(int n, const int32_t *off, const int32_t *adj, const double *wt, int s0, int s1,
                       double *reach, double *dsum, double *dmax, double *stress) {
    int32_t *dist = kalloc(4 * (size_t)n + 4), *order = kalloc(4 * (size_t)n + 4);
    double *sigma = kalloc(8 * (size_t)n + 8), *below = kalloc(8 * (size_t)n + 8), *comp = 0;
    double *hk = 0, *dd = 0;
    int32_t *hv = 0;
    int ok = dist && order && sigma && below;
    if (ok && stress) ok = (comp = kalloc(8 * (size_t)n + 8)) != 0;
    if (ok && wt) {
        size_t m = (size_t)off[n] + 1;
        ok = (hk = kalloc(8 * m)) && (hv = kalloc(4 * m)) && (dd = kalloc(8 * (size_t)n + 8));
    }
    if (!ok) { kfree(dist); kfree(order); kfree(sigma); kfree(below); kfree(comp); kfree(hk); kfree(hv); kfree(dd); return -1; }
    for (int v = 0; v < n; v++) { dist[v] = -1; if (comp) comp[v] = 0.0; }
    for (int s = s0; s < s1; s++) {
        int cnt;
        double sum = 0.0, mx = 0.0;
        if (!wt) {
            cnt = bfs(s, off, adj, 0, dist, sigma, order);
            for (int i = 1; i < cnt; i++) sum += dist[order[i]];
            mx = cnt > 1 ? dist[order[cnt - 1]] : 0.0;
            if (stress) {
                /* below[v]: shortest paths from v to nodes after it on some shortest path from s */
                for (int i = cnt - 1; i > 0; i--) {
                    int v = order[i];
                    double b = 0.0;
                    for (int k = off[v]; k < off[v + 1]; k++) {
                        int w = adj[k];
                        if (dist[w] == dist[v] + 1) b += 1.0 + below[w];
                    }
                    below[v] = b;
                    /* Neumaier-compensated: totals reach 1e15+ on big graphs */
                    double x = sigma[v] * b, t = stress[v] + x;
                    comp[v] += (stress[v] >= x ? (stress[v] - t) + x : (x - t) + stress[v]);
                    stress[v] = t;
                }
            }
        } else {
            int len = 0;
            cnt = 0;
            for (int v = 0; v < n; v++) dd[v] = -1.0;
            dd[s] = 0.0;
            hpush(hk, hv, &len, 0.0, s);
            while (len) {
                double d = hk[0];
                int v = hv[0];
                hpop(hk, hv, &len);
                if (dist[v] >= 0) continue;
                dist[v] = 0;
                order[cnt++] = v;
                sum += d;
                if (d > mx) mx = d;
                for (int k = off[v]; k < off[v + 1]; k++) {
                    int w = adj[k];
                    double nd = d + wt[k];
                    if (dist[w] < 0 && (dd[w] < 0 || nd < dd[w])) { dd[w] = nd; hpush(hk, hv, &len, nd, w); }
                }
            }
        }
        reach[s] = cnt - 1; dsum[s] = sum; dmax[s] = mx;
        for (int i = 0; i < cnt; i++) dist[order[i]] = -1;
    }
    if (stress) for (int v = 0; v < n; v++) stress[v] += comp[v];
    kfree(dist); kfree(order); kfree(sigma); kfree(below); kfree(comp); kfree(hk); kfree(hv); kfree(dd);
    return 0;
}

/* Group betweenness's numerator (Everett & Borgatti 1999; as Brandes 2008's path counts with
   and without the group): for sources s0..s1-1 outside the group, the sum over reachable t
   outside it of the share of shortest s-t paths through a member, 1 - sigma'_st / sigma_st,
   where sigma' counts the paths avoiding the group (0 if those are longer). Adds into *out.
   Returns 0, or -1 out of memory. */
EXPORT int paths_group(int n, const int32_t *off, const int32_t *adj, const unsigned char *grp, int s0, int s1,
                       double *out) {
    int32_t *dist = kalloc(4 * (size_t)n + 4), *order = kalloc(4 * (size_t)n + 4);
    int32_t *dist2 = kalloc(4 * (size_t)n + 4), *order2 = kalloc(4 * (size_t)n + 4);
    double *sigma = kalloc(8 * (size_t)n + 8), *sigma2 = kalloc(8 * (size_t)n + 8);
    if (!(dist && order && dist2 && order2 && sigma && sigma2)) {
        kfree(dist); kfree(order); kfree(dist2); kfree(order2); kfree(sigma); kfree(sigma2);
        return -1;
    }
    double acc = 0.0;
    for (int v = 0; v < n; v++) dist[v] = dist2[v] = -1;
    for (int s = s0; s < s1; s++) {
        if (grp[s]) continue;
        int cnt = bfs(s, off, adj, 0, dist, sigma, order);
        int cnt2 = bfs(s, off, adj, grp, dist2, sigma2, order2);
        for (int i = 1; i < cnt; i++) {
            int t = order[i];
            if (grp[t]) continue;
            acc += dist2[t] == dist[t] ? 1.0 - sigma2[t] / sigma[t] : 1.0;
        }
        for (int i = 0; i < cnt; i++) dist[order[i]] = -1;
        for (int i = 0; i < cnt2; i++) dist2[order2[i]] = -1;
    }
    *out += acc;
    kfree(dist); kfree(order); kfree(dist2); kfree(order2); kfree(sigma); kfree(sigma2);
    return 0;
}
