// Outlines of group shapes (encircle / encircleBy): convex hull, box, ellipse, blob,
// Bubble Set, map region and LineSet. Shared by the display (renderer.ts) and the HTML
// export, which gets this file compiled to plain JS (scripts/outlines-js.mjs).

/** Andrew's monotone chain. */
/** The smallest rectangle around a convex polygon at any angle (rotating
 *  calipers): its angle (radians) and its extent in that frame. */
export function minAreaRect(hull: [number, number][]): { a: number; x0: number; x1: number; y0: number; y1: number } {
  let best = { a: 0, x0: 0, x1: 0, y0: 0, y1: 0 }, bestArea = Infinity;
  const k = hull.length;
  for (let i = 0; i < Math.max(k, 1); i++) {
    const [ax, ay] = hull[i], [bx, by] = hull[(i + 1) % k];
    const a = k > 1 ? Math.atan2(by - ay, bx - ax) : 0;
    const c = Math.cos(a), s = Math.sin(a);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of hull) {
      const u = x * c + y * s, v = -x * s + y * c;
      x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v);
    }
    const area = (x1 - x0) * (y1 - y0);
    if (area < bestArea - 1e-9) { bestArea = area; best = { a, x0, x1, y0, y1 }; }
  }
  return best;
}

/** Outline of a group: "hull" (convex hull), "box", "roundbox" or "ellipse"; rotate turns
 *  the box or ellipse to the group's smallest enclosing rectangle. The ellipse
 *  is the rectangle's, scaled just enough to contain every point. */
export function groupOutline(points: [number, number][], shape: string, rotate: boolean): [number, number][] {
  const hull = convexHull(points);
  if (shape === "hull" || hull.length < 1) return hull;
  const r = rotate && hull.length >= 3 ? minAreaRect(hull) : (() => {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of hull) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return { a: 0, x0, x1, y0, y1 };
  })();
  const c = Math.cos(r.a), s = Math.sin(r.a);
  const back = (u: number, v: number): [number, number] => [u * c - v * s, u * s + v * c];
  if (shape === "box") return [back(r.x0, r.y0), back(r.x1, r.y0), back(r.x1, r.y1), back(r.x0, r.y1)];
  if (shape === "roundbox") {
    // corners of radius a fifth of the shorter side (at most 24), each drawn with 8 segments
    const rad = Math.min(24, 0.2 * Math.min(r.x1 - r.x0, r.y1 - r.y0));
    const out: [number, number][] = [];
    const corners: [number, number, number][] = [[r.x1 - rad, r.y1 - rad, 0], [r.x0 + rad, r.y1 - rad, 0.5], [r.x0 + rad, r.y0 + rad, 1], [r.x1 - rad, r.y0 + rad, 1.5]];
    for (const [cu, cv, t0] of corners)
      for (let i = 0; i <= 8; i++) {
        const t = Math.PI * (t0 + i / 16);
        out.push(back(cu + rad * Math.cos(t), cv + rad * Math.sin(t)));
      }
    return out;
  }
  // ellipse: centered on the rectangle, its axes in the rectangle's ratio, grown to hold every point
  const cu = (r.x0 + r.x1) / 2, cv = (r.y0 + r.y1) / 2;
  const a0 = Math.max((r.x1 - r.x0) / 2, 1e-6), b0 = Math.max((r.y1 - r.y0) / 2, 1e-6);
  let k = 1;
  for (const [x, y] of hull) {
    const u = x * c + y * s - cu, v = -x * s + y * c - cv;
    k = Math.max(k, Math.hypot(u / a0, v / b0));
  }
  const out: [number, number][] = [];
  const N = 72;
  for (let i = 0; i < N; i++) {
    const t = (2 * Math.PI * i) / N;
    out.push(back(cu + k * a0 * Math.cos(t), cv + k * b0 * Math.sin(t)));
  }
  return out;
}

/** Metaball outline around circles [cx, cy, r]: each circle adds a smooth
 *  bump (1 - d²/R²)² with R = 2r, and the outline is where the sum reaches
 *  9/16, so a lone node gets a circle of radius r and close nodes melt together.
 *  join bridges the circles along their minimum spanning tree (a bump around
 *  each segment, half the smaller radius thick), so the blob is one piece.
 *  Traced with marching squares; returns closed rings (holes included). */
export function blobOutline(circles: [number, number, number][], join = false): [number, number][][] {
  const T = 0.5625;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, rmin = Infinity;
  for (const [x, y, r] of circles) {
    x0 = Math.min(x0, x - 2 * r); x1 = Math.max(x1, x + 2 * r);
    y0 = Math.min(y0, y - 2 * r); y1 = Math.max(y1, y + 2 * r);
    rmin = Math.min(rmin, r);
  }
  const cell = Math.max(rmin / 3, (x1 - x0) / 240, (y1 - y0) / 240, 1e-6);
  x0 -= cell; y0 -= cell;
  const nx = Math.ceil((x1 - x0) / cell) + 2, ny = Math.ceil((y1 - y0) / cell) + 2;   // grid points
  const f = new Float32Array(nx * ny);
  for (const [cx, cy, r] of circles) {
    const R = 2 * r, R2 = R * R;
    const i0 = Math.max(0, Math.floor((cx - R - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((cx + R - x0) / cell));
    const j0 = Math.max(0, Math.floor((cy - R - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((cy + R - y0) / cell));
    for (let j = j0; j <= j1; j++) {
      const dy = y0 + j * cell - cy;
      for (let i = i0; i <= i1; i++) {
        const dx = x0 + i * cell - cx, q = 1 - (dx * dx + dy * dy) / R2;
        if (q > 0) f[j * nx + i] += q * q;
      }
    }
  }
  if (join) for (const [a, b] of spanningTree(circles)) {
    const [ax, ay, ar] = circles[a], [bx, by, br] = circles[b];
    const R = Math.min(ar, br), R2 = R * R, dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-12;
    const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - R - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((Math.max(ax, bx) + R - x0) / cell));
    const j0 = Math.max(0, Math.floor((Math.min(ay, by) - R - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((Math.max(ay, by) + R - y0) / cell));
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const px = x0 + i * cell - ax, py = y0 + j * cell - ay;
        const t = Math.max(0, Math.min(1, (px * dx + py * dy) / L2));
        const ex = px - t * dx, ey = py - t * dy, q = 1 - (ex * ex + ey * ey) / R2;
        if (q > 0) f[j * nx + i] += q * q;
      }
    }
  }
  return contours(f, nx, ny, x0, y0, cell, T);
}

/** A map region (GMap, Gansner, Hu & Kobourov 2010): the part of the plane nearer to a
 *  member than to any other shown node, within a reach of each member (its radius, pad and
 *  the layout's typical spacing), so neighbouring groups share borders and empty space stays
 *  empty. The field min(d_other − d_member, reach − d_member) is traced where it crosses 0,
 *  which gives straight Voronoi borders and round coasts. */
export function mapOutline(members: Box[], all: Box[], pad: number): Pt[][] {
  let ax0 = Infinity, ay0 = Infinity, ax1 = -Infinity, ay1 = -Infinity;
  for (const b of all) { ax0 = Math.min(ax0, b.x); ay0 = Math.min(ay0, b.y); ax1 = Math.max(ax1, b.x + b.w); ay1 = Math.max(ay1, b.y + b.h); }
  const spacing = Math.sqrt(((ax1 - ax0) * (ay1 - ay0)) / Math.max(1, all.length));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, big = 0;
  for (const b of members) {
    x0 = Math.min(x0, b.x + b.w / 2); y0 = Math.min(y0, b.y + b.h / 2);
    x1 = Math.max(x1, b.x + b.w / 2); y1 = Math.max(y1, b.y + b.h / 2);
    big = Math.max(big, b.w, b.h);
  }
  const R = big / 2 + pad + spacing;
  const cell = Math.max((x1 - x0 + 2 * R) / 200, (y1 - y0 + 2 * R) / 200, 1e-6);
  x0 -= R + cell; y0 -= R + cell;
  const nx = Math.ceil((x1 - x0 + R + cell) / cell) + 1, ny = Math.ceil((y1 - y0 + R + cell) / cell) + 1;
  // buckets of side R over the nodes that can matter: a 3 × 3 block of them covers the reach
  const mine = new Set(members), buckets = new Map<number, [number, number, boolean][]>();
  const key = (i: number, j: number) => i * 1000003 + j;
  for (const b of all) {
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
    if (cx < x0 - R || cy < y0 - R || cx > x0 + nx * cell + R || cy > y0 + ny * cell + R) continue;
    const k = key(Math.floor((cx - x0) / R), Math.floor((cy - y0) / R));
    (buckets.get(k) ?? buckets.set(k, []).get(k)!).push([cx, cy, mine.has(b)]);
  }
  const f = new Float32Array(nx * ny);
  for (let j = 0; j < ny; j++) {
    const py = y0 + j * cell, bj = Math.floor((py - y0) / R);
    for (let i = 0; i < nx; i++) {
      const px = x0 + i * cell, bi = Math.floor((px - x0) / R);
      let dm = Infinity, dother = Infinity;
      for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) {
        for (const [cx, cy, m] of buckets.get(key(bi + a, bj + c)) ?? []) {
          const d = Math.hypot(px - cx, py - cy);
          if (m) dm = Math.min(dm, d); else dother = Math.min(dother, d);
        }
      }
      f[j * nx + i] = dm === Infinity ? -R : Math.min(dother - dm, R - dm);
    }
  }
  return contours(f, nx, ny, x0, y0, cell, 0);
}

/** A LineSets curve (Alper, Henry Riche et al. 2011) as an outline: the members joined in a
 *  short route (nearest neighbour from the leftmost, then 2-opt), smoothed as a Catmull-Rom
 *  spline, and thickened to a band 2·half wide. */
export function lineOutline(pts: Pt[], half: number): Pt[][] {
  if (!pts.length) return [];
  half = Math.max(half, 1);
  const n = pts.length, d = (a: Pt, b: Pt) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const left = new Set(pts.keys());
  let cur = pts.reduce((best, p, i) => (p[0] < pts[best][0] ? i : best), 0);
  const route = [cur];
  left.delete(cur);
  while (left.size) {
    let nb = -1, nd = Infinity;
    for (const k of left) { const dd = d(pts[cur], pts[k]); if (dd < nd) { nd = dd; nb = k; } }
    route.push(nb); left.delete(nb); cur = nb;
  }
  // 2-opt on the open path: reverse route[i..j] when that shortens it
  for (let pass = 0, better = n <= 1500; better && pass < 30; pass++) {
    better = false;
    for (let i = 1; i < n - 1; i++) for (let j = i + 1; j < n; j++) {
      const a = pts[route[i - 1]], b = pts[route[i]], c = pts[route[j]], e = j + 1 < n ? pts[route[j + 1]] : null;
      const before = d(a, b) + (e ? d(c, e) : 0), after = d(a, c) + (e ? d(b, e) : 0);
      if (after < before - 1e-9) { route.splice(i, j - i + 1, ...route.slice(i, j + 1).reverse()); better = true; }
    }
  }
  const P = route.map((k) => pts[k]), line: Pt[] = [P[0]];
  for (let k = 0; k + 1 < P.length; k++) {
    const p0 = P[Math.max(0, k - 1)], p1 = P[k], p2 = P[k + 1], p3 = P[Math.min(P.length - 1, k + 2)];
    for (let s = 1; s <= 8; s++) {
      const t = s / 8, t2 = t * t, t3 = t2 * t;
      const w = [-t3 + 2 * t2 - t, 3 * t3 - 5 * t2 + 2, -3 * t3 + 4 * t2 + t, t3 - t2];
      line.push([(w[0] * p0[0] + w[1] * p1[0] + w[2] * p2[0] + w[3] * p3[0]) / 2,
                 (w[0] * p0[1] + w[1] * p1[1] + w[2] * p2[1] + w[3] * p3[1]) / 2]);
    }
  }
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of line) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  const cell = Math.max(half / 2.5, (x1 - x0) / 800, (y1 - y0) / 800);
  x0 -= half + 2 * cell; y0 -= half + 2 * cell;
  const nx = Math.ceil((x1 - x0 + half + 2 * cell) / cell) + 1, ny = Math.ceil((y1 - y0 + half + 2 * cell) / cell) + 1;
  const f = new Float32Array(nx * ny).fill(-half);
  const reach = half + cell;
  for (let k = 0; k < line.length; k++) {
    const [ax, ay] = line[k], [bx, by] = line[Math.min(k + 1, line.length - 1)];
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-12;
    const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - reach - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((Math.max(ax, bx) + reach - x0) / cell));
    const j0 = Math.max(0, Math.floor((Math.min(ay, by) - reach - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((Math.max(ay, by) + reach - y0) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const px = x0 + i * cell - ax, py = y0 + j * cell - ay;
      const t = Math.max(0, Math.min(1, (px * dx + py * dy) / L2));
      const v = half - Math.hypot(px - t * dx, py - t * dy);
      if (v > f[j * nx + i]) f[j * nx + i] = v;
    }
  }
  return contours(f, nx, ny, x0, y0, cell, 0);
}

/** The density grid for densityMap: points [x, y, w, …] splatted with the kernel w(1 − d²/r²)²
 *  onto a grid with a border of zeros (so every contour closes); at most about 260 × 260 points. */
export function densityGrid(pts: number[], x0: number, y0: number, x1: number, y1: number, r: number) {
  const cell = Math.max((Math.max(x1 - x0, y1 - y0) + 2 * r) / 256, r / 8);
  const gx = x0 - r - cell, gy = y0 - r - cell;
  const nx = Math.ceil((x1 - x0 + 2 * r) / cell) + 3, ny = Math.ceil((y1 - y0 + 2 * r) / cell) + 3;
  const f = new Float32Array(nx * ny);
  const R2 = r * r;
  for (let k = 0; k < pts.length; k += 3) {
    const px = pts[k], py = pts[k + 1], w = pts[k + 2];
    const i0 = Math.max(1, Math.ceil((px - r - gx) / cell)), i1 = Math.min(nx - 2, Math.floor((px + r - gx) / cell));
    const j0 = Math.max(1, Math.ceil((py - r - gy) / cell)), j1 = Math.min(ny - 2, Math.floor((py + r - gy) / cell));
    for (let j = j0; j <= j1; j++) {
      const dy = gy + j * cell - py;
      for (let i = i0; i <= i1; i++) {
        const dx = gx + i * cell - px, q = 1 - (dx * dx + dy * dy) / R2;
        if (q > 0) f[j * nx + i] += w * q * q;
      }
    }
  }
  return { f, nx, ny, gx, gy, cell };
}

/** Marching squares over a grid of values f (nx × ny points, spacing cell,
 *  starting at x0, y0): the closed rings where f crosses T, holes included. */
export function contours(f: Float32Array, nx: number, ny: number, x0: number, y0: number, cell: number, T: number): [number, number][][] {
  const at = (i: number, j: number) => f[j * nx + i];
  // a crossing on a grid edge: horizontal (i,j)-(i+1,j) is 2k, vertical (i,j)-(i,j+1) is 2k+1
  const pts = new Map<number, [number, number]>();
  const cross = (i: number, j: number, vert: boolean): number => {
    const key = 2 * (j * nx + i) + (vert ? 1 : 0);
    if (!pts.has(key)) {
      const a = at(i, j), b = vert ? at(i, j + 1) : at(i + 1, j), t = (T - a) / (b - a);
      pts.set(key, vert ? [x0 + i * cell, y0 + (j + t) * cell] : [x0 + (i + t) * cell, y0 + j * cell]);
    }
    return key;
  };
  const next = new Map<number, number[]>();
  const link = (a: number, b: number) => {
    (next.get(a) ?? next.set(a, []).get(a)!).push(b);
    (next.get(b) ?? next.set(b, []).get(b)!).push(a);
  };
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const v0 = at(i, j) >= T, v1 = at(i + 1, j) >= T, v2 = at(i + 1, j + 1) >= T, v3 = at(i, j + 1) >= T;
      const e: number[] = [];   // crossed edges in order bottom, right, top, left
      if (v0 !== v1) e.push(cross(i, j, false));
      if (v1 !== v2) e.push(cross(i + 1, j, true));
      if (v3 !== v2) e.push(cross(i, j + 1, false));
      if (v0 !== v3) e.push(cross(i, j, true));
      if (e.length === 2) link(e[0], e[1]);
      else if (e.length === 4) {   // a saddle: the center decides which corners join
        const centreIn = (at(i, j) + at(i + 1, j) + at(i + 1, j + 1) + at(i, j + 1)) / 4 >= T;
        if (centreIn === v0) { link(e[0], e[1]); link(e[2], e[3]); } else { link(e[3], e[0]); link(e[1], e[2]); }
      }
    }
  }
  const rings: [number, number][][] = [];
  const done = new Set<number>();
  for (const start of next.keys()) {
    if (done.has(start)) continue;
    const ring: [number, number][] = [];
    let prev = -1, cur = start;
    while (!done.has(cur)) {
      done.add(cur);
      ring.push(pts.get(cur)!);
      const nb = next.get(cur)!;
      const nxt = nb[0] !== prev ? nb[0] : nb[1];
      prev = cur; cur = nxt;
    }
    if (ring.length >= 3) rings.push(ring);
  }
  return rings;
}

export type Box = { x: number; y: number; w: number; h: number };
export type Pt = [number, number];

/** Bubble Sets (Collins, Penn & Carpendale, IEEE TVCG 2009): an outline
 *  around the members that keeps out the other nodes where it can.
 *  - A backbone of virtual edges joins the members, starting from the one
 *    nearest the centroid; each joins the already-joined member that
 *    minimizes distance × (1 + non-members crossed).
 *  - Virtual edges that cross a non-member are bent around a corner of its
 *    box, offset by a buffer that shrinks when the bend still crosses
 *    (a simplified Algorithm 2).
 *  - Energy w(R1 − d)²/(R1 − R0)² from members (w = 1), virtual edges (only
 *    the nearest segment of each route) and, where already positive,
 *    non-members (w = −0.8); d is the distance to a node's box.
 *  - The outline is the contour at energy 1; until one piece holds every
 *    member the threshold drops, then positive weights grow and negative
 *    ones shrink. */
export function bubbleOutline(members: Box[], others: Box[], pad: number): Pt[][] {
  if (!members.length) return [];
  const R0 = Math.max(pad, 2), R1 = R0 * 3.3, eR0 = R0 * 0.66, eR1 = R0 * 1.33;
  const mid = (b: Box): Pt => [b.x + b.w / 2, b.y + b.h / 2];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, small = Infinity;
  for (const b of members) {
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h);
    small = Math.min(small, Math.max(b.w, b.h));
  }
  x0 -= R1; y0 -= R1; x1 += R1; y1 += R1;
  // the active region: only non-members inside it can matter
  const obs = others.filter((o) => o.x < x1 && o.x + o.w > x0 && o.y < y1 && o.y + o.h > y0);
  const crossed = (a: Pt, b: Pt, skip?: Box) => obs.filter((o) => o !== skip && segHitsBox(a, b, o));

  // 1. the backbone: members joined outward from the centroid
  const cs = members.map(mid);
  const cx = cs.reduce((t, p) => t + p[0], 0) / cs.length, cy = cs.reduce((t, p) => t + p[1], 0) / cs.length;
  const order = cs.map((_, i) => i).sort((a, b) => Math.hypot(cs[a][0] - cx, cs[a][1] - cy) - Math.hypot(cs[b][0] - cx, cs[b][1] - cy));
  const routes: Pt[][] = [];
  let splits = 0;
  const route = (a: Pt, b: Pt, depth: number): Pt[] => {
    const hits = crossed(a, b).filter((o) => boxDist(o, a[0], a[1]) > 0 && boxDist(o, b[0], b[1]) > 0);
    if (!hits.length || depth > 6 || splits > 200) return [a, b];
    const hit = hits.reduce((p, q) => (Math.hypot(...sub(mid(p), a)) <= Math.hypot(...sub(mid(q), a)) ? p : q));
    for (let buf = R1; buf > 0.5; buf /= 2) {
      let best: Pt | null = null, len = Infinity;
      for (const [sx, sy] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
        const c: Pt = [hit.x + sx * hit.w + (sx ? buf : -buf), hit.y + sy * hit.h + (sy ? buf : -buf)];
        if (segHitsBox(a, c, hit) || segHitsBox(c, b, hit) || obs.some((o) => boxDist(o, c[0], c[1]) === 0)) continue;
        const l = Math.hypot(...sub(c, a)) + Math.hypot(...sub(b, c));
        if (l < len) { len = l; best = c; }
      }
      if (best) {
        splits++;
        return [...route(a, best, depth + 1), ...route(best, b, depth + 1).slice(1)];
      }
    }
    return [a, b];
  };
  for (let k = 1; k < order.length; k++) {
    const i = order[k], p = cs[i];
    // the ten nearest joined members are the candidates (the cost counts crossings, which is slow)
    const near = order.slice(0, k).sort((a, b) => Math.hypot(...sub(cs[a], p)) - Math.hypot(...sub(cs[b], p))).slice(0, 10);
    let j = near[0], cost = Infinity;
    for (const q of near) {
      const c = Math.hypot(...sub(cs[q], p)) * (1 + crossed(p, cs[q], members[q]).length);
      if (c < cost) { cost = c; j = q; }
    }
    routes.push(route(cs[j], p, 0));
  }

  // 2. the energy field, over the members and the bent routes (one empty cell beyond)
  for (const r of routes) for (const [x, y] of r) {
    x0 = Math.min(x0, x - eR1); y0 = Math.min(y0, y - eR1); x1 = Math.max(x1, x + eR1); y1 = Math.max(y1, y + eR1);
  }
  const cell = Math.max(R0 / 2, small / 4, (x1 - x0) / 240, (y1 - y0) / 240, 1e-6);
  x0 -= cell; y0 -= cell;
  const nx = Math.ceil((x1 - x0) / cell) + 3, ny = Math.ceil((y1 - y0) / cell) + 3;
  const f = new Float32Array(nx * ny);
  const splat = (bx0: number, by0: number, bx1: number, by1: number, r1: number, fn: (k: number, x: number, y: number) => void) => {
    const i0 = Math.max(0, Math.floor((bx0 - r1 - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((bx1 + r1 - x0) / cell));
    const j0 = Math.max(0, Math.floor((by0 - r1 - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((by1 + r1 - y0) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(j * nx + i, x0 + i * cell, y0 + j * cell);
  };
  const energy = (d: number, r0: number, r1: number) => (d >= r1 ? 0 : (r1 - d) ** 2 / (r1 - r0) ** 2);
  let rings: Pt[][] = [];
  for (let round = 0, wPos = 1, wNeg = -0.8; round < 5; round++, wPos *= 1.3, wNeg *= 0.6) {
    f.fill(0);
    for (const b of members) splat(b.x, b.y, b.x + b.w, b.y + b.h, R1, (k, x, y) => { f[k] += wPos * energy(boxDist(b, x, y), R0, R1); });
    for (const r of routes) {
      const xs = r.map((p) => p[0]), ys = r.map((p) => p[1]);
      splat(Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys), eR1, (k, x, y) => {
        let d = Infinity;   // only the nearest segment of a route counts (no bulges at its bends)
        for (let s = 1; s < r.length; s++) d = Math.min(d, segDist(x, y, r[s - 1][0], r[s - 1][1], r[s][0], r[s][1]));
        f[k] += wPos * energy(d, eR0, eR1);
      });
    }
    for (const o of obs) splat(o.x, o.y, o.x + o.w, o.y + o.h, R1, (k, x, y) => { if (f[k] > 0) f[k] += wNeg * energy(boxDist(o, x, y), R0, R1); });
    for (let i = 0; i < nx; i++) f[i] = f[(ny - 1) * nx + i] = 0;   // closed contours: nothing on the border
    for (let j = 0; j < ny; j++) f[j * nx] = f[j * nx + nx - 1] = 0;
    // 3. the contour, lowered until it holds every member
    for (let it = 0, T = 1; it < 10; it++, T *= 0.8) {
      rings = contours(f, nx, ny, x0, y0, cell, T);
      if (rings.some((r) => cs.every((p) => inPolygon(p, r)))) return keepMembers(rings, cs);   // one piece holds them all
    }
  }
  return keepMembers(rings, cs);
}

/** The rings that hold a member, and the holes inside those (stray islands go). */
export function keepMembers(rings: Pt[][], cs: Pt[]): Pt[][] {
  const outer = rings.filter((r) => cs.some((p) => inPolygon(p, r)));
  return rings.filter((r) => outer.includes(r) || outer.some((o) => o !== r && inPolygon(r[0], o)));
}

export const sub = (a: Pt, b: Pt): Pt => [a[0] - b[0], a[1] - b[1]];

export function boxDist(b: Box, x: number, y: number): number {
  return Math.hypot(Math.max(b.x - x, 0, x - b.x - b.w), Math.max(b.y - y, 0, y - b.y - b.h));
}

/** Does segment ab pass through box o? (Liang–Barsky clipping) */
export function segHitsBox(a: Pt, b: Pt, o: Box): boolean {
  let t0 = 0, t1 = 1;
  const dx = b[0] - a[0], dy = b[1] - a[1];
  for (const [p, q] of [[-dx, a[0] - o.x], [dx, o.x + o.w - a[0]], [-dy, a[1] - o.y], [dy, o.y + o.h - a[1]]]) {
    if (p === 0) { if (q < 0) return false; continue; }
    const t = q / p;
    if (p < 0) { if (t > t1) return false; t0 = Math.max(t0, t); }
    else { if (t < t0) return false; t1 = Math.min(t1, t); }
  }
  return t0 < t1;
}

/** Prim's minimum spanning tree over circle centers, as index pairs. */
export function spanningTree(c: [number, number, number][]): [number, number][] {
  const n = c.length, best = new Float64Array(n).fill(Infinity), from = new Int32Array(n), done = new Uint8Array(n), out: [number, number][] = [];
  let cur = 0;
  for (let k = 1; k < n; k++) {
    done[cur] = 1;
    let nxt = -1;
    for (let i = 0; i < n; i++) {
      if (done[i]) continue;
      const d = (c[i][0] - c[cur][0]) ** 2 + (c[i][1] - c[cur][1]) ** 2;
      if (d < best[i]) { best[i] = d; from[i] = cur; }
      if (nxt < 0 || best[i] < best[nxt]) nxt = i;
    }
    out.push([from[nxt], nxt]);
    cur = nxt;
  }
  return out;
}

/** The point a fraction f of the way along a polyline (flat [x0, y0, x1, y1, …]). */
export function pointAlong(p: number[], f: number): [number, number] {
  let total = 0;
  for (let i = 2; i < p.length; i += 2) total += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]);
  let left = Math.max(0, Math.min(1, f)) * total;
  for (let i = 2; i < p.length; i += 2) {
    const l = Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]);
    if (left <= l && l > 0) return [p[i - 2] + ((p[i] - p[i - 2]) * left) / l, p[i - 1] + ((p[i + 1] - p[i - 1]) * left) / l];
    left -= l;
  }
  return [p[p.length - 2], p[p.length - 1]];
}

export function inPolygon([x, y]: [number, number], poly: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

export function convexHull(points: [number, number][]): [number, number][] {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cross = (o: number[], a: number[], b: number[]) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: [number, number][] = [];
  for (const q of p) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], q) <= 0) lower.pop();
    lower.push(q);
  }
  const upper: [number, number][] = [];
  for (let i = p.length - 1; i >= 0; i--) {
    const q = p[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], q) <= 0) upper.pop();
    upper.push(q);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

/** Distance from (px, py) to the segment a–b. */
export function segDist(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const dx = bx - ax, dy = by - ay;
  const l2 = dx * dx + dy * dy || 1;
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}

/** The outline of a hull record as rings (see Renderer.hullOutline): `shown` is every
 *  node on display, each with its id `i`. */
export function hullOutline(h: { nodes: number[]; sh?: string; pad?: number; rot?: boolean; join?: boolean },
                            shown: (Box & { i: number })[]): Pt[][] {
  const pad = h.pad ?? 6;
  const byId = new Map(shown.map((n) => [n.i, n]));
  const vis = h.nodes.map((id) => byId.get(id)).filter((n): n is Box & { i: number } => !!n);
  if (!vis.length) return [];
  if (h.sh === "bubble") {
    const mine = new Set(h.nodes);
    return bubbleOutline(vis, shown.filter((n) => !mine.has(n.i)), pad);
  }
  if (h.sh === "map") return mapOutline(vis, shown, pad);
  if (h.sh === "line") return lineOutline(vis.map((n) => [n.x + n.w / 2, n.y + n.h / 2]), pad);
  if (h.sh === "blob") return blobOutline(vis.map((n) => [n.x + n.w / 2, n.y + n.h / 2, Math.max(n.w, n.h) / 2 + pad]), !!h.join);
  const pts: Pt[] = [];
  for (const n of vis)
    pts.push([n.x - pad, n.y - pad], [n.x + n.w + pad, n.y - pad],
             [n.x - pad, n.y + n.h + pad], [n.x + n.w + pad, n.y + n.h + pad]);
  return [groupOutline(pts, h.sh ?? "hull", !!h.rot)];
}
