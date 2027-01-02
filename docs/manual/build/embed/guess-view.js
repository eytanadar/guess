/* guess-view.js: the <guess-graph> element, written by GUESS (exportEmbed / exportHTML). No dependencies. */
const GuessOutlines = (() => {
// Outlines of group shapes (encircle / encircleBy): convex hull, box, ellipse, blob,
// Bubble Set, map region and LineSet. Shared by the display (renderer.ts) and the HTML
// export, which gets this file compiled to plain JS (scripts/outlines-js.mjs).

/** Andrew's monotone chain. */
/** The smallest rectangle around a convex polygon at any angle (rotating
 *  calipers): its angle (radians) and its extent in that frame. */
function minAreaRect(hull                    )                                                                {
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
function groupOutline(points                    , shape        , rotate         )                     {
  const hull = convexHull(points);
  if (shape === "hull" || hull.length < 1) return hull;
  const r = rotate && hull.length >= 3 ? minAreaRect(hull) : (() => {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of hull) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return { a: 0, x0, x1, y0, y1 };
  })();
  const c = Math.cos(r.a), s = Math.sin(r.a);
  const back = (u        , v        )                   => [u * c - v * s, u * s + v * c];
  if (shape === "box") return [back(r.x0, r.y0), back(r.x1, r.y0), back(r.x1, r.y1), back(r.x0, r.y1)];
  if (shape === "roundbox") {
    // corners of radius a fifth of the shorter side (at most 24), each drawn with 8 segments
    const rad = Math.min(24, 0.2 * Math.min(r.x1 - r.x0, r.y1 - r.y0));
    const out                     = [];
    const corners                             = [[r.x1 - rad, r.y1 - rad, 0], [r.x0 + rad, r.y1 - rad, 0.5], [r.x0 + rad, r.y0 + rad, 1], [r.x1 - rad, r.y0 + rad, 1.5]];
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
  const out                     = [];
  const N = 72;
  for (let i = 0; i < N; i++) {
    const t = (2 * Math.PI * i) / N;
    out.push(back(cu + k * a0 * Math.cos(t), cv + k * b0 * Math.sin(t)));
  }
  return out;
}

/** Metaball outline around circles [cx, cy, r]: each circle adds a smooth
 *  bump (1 - d\u00b2/R\u00b2)\u00b2 with R = 2r, and the outline is where the sum reaches
 *  9/16, so a lone node gets a circle of radius r and close nodes melt together.
 *  join bridges the circles along their minimum spanning tree (a bump around
 *  each segment, half the smaller radius thick), so the blob is one piece.
 *  Traced with marching squares; returns closed rings (holes included). */
function blobOutline(circles                            , join = false)                       {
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
 *  empty. The field min(d_other \u2212 d_member, reach \u2212 d_member) is traced where it crosses 0,
 *  which gives straight Voronoi borders and round coasts. */
function mapOutline(members       , all       , pad        )         {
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
  // buckets of side R over the nodes that can matter: a 3 \u00d7 3 block of them covers the reach
  const mine = new Set(members), buckets = new Map                                     ();
  const key = (i        , j        ) => i * 1000003 + j;
  for (const b of all) {
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
    if (cx < x0 - R || cy < y0 - R || cx > x0 + nx * cell + R || cy > y0 + ny * cell + R) continue;
    const k = key(Math.floor((cx - x0) / R), Math.floor((cy - y0) / R));
    (buckets.get(k) ?? buckets.set(k, []).get(k) ).push([cx, cy, mine.has(b)]);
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
 *  spline, and thickened to a band 2\u00b7half wide. */
function lineOutline(pts      , half        )         {
  if (!pts.length) return [];
  half = Math.max(half, 1);
  const n = pts.length, d = (a    , b    ) => Math.hypot(a[0] - b[0], a[1] - b[1]);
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
  const P = route.map((k) => pts[k]), line       = [P[0]];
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

/** The density grid for densityMap: points [x, y, w, \u2026] splatted with the kernel w(1 \u2212 d\u00b2/r\u00b2)\u00b2
 *  onto a grid with a border of zeros (so every contour closes); at most about 260 \u00d7 260 points. */
function densityGrid(pts          , x0        , y0        , x1        , y1        , r        ) {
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

/** Marching squares over a grid of values f (nx \u00d7 ny points, spacing cell,
 *  starting at x0, y0): the closed rings where f crosses T, holes included. */
function contours(f              , nx        , ny        , x0        , y0        , cell        , T        )                       {
  const at = (i        , j        ) => f[j * nx + i];
  // a crossing on a grid edge: horizontal (i,j)-(i+1,j) is 2k, vertical (i,j)-(i,j+1) is 2k+1
  const pts = new Map                          ();
  const cross = (i        , j        , vert         )         => {
    const key = 2 * (j * nx + i) + (vert ? 1 : 0);
    if (!pts.has(key)) {
      const a = at(i, j), b = vert ? at(i, j + 1) : at(i + 1, j), t = (T - a) / (b - a);
      pts.set(key, vert ? [x0 + i * cell, y0 + (j + t) * cell] : [x0 + (i + t) * cell, y0 + j * cell]);
    }
    return key;
  };
  const next = new Map                  ();
  const link = (a        , b        ) => {
    (next.get(a) ?? next.set(a, []).get(a) ).push(b);
    (next.get(b) ?? next.set(b, []).get(b) ).push(a);
  };
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const v0 = at(i, j) >= T, v1 = at(i + 1, j) >= T, v2 = at(i + 1, j + 1) >= T, v3 = at(i, j + 1) >= T;
      const e           = [];   // crossed edges in order bottom, right, top, left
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
  const rings                       = [];
  const done = new Set        ();
  for (const start of next.keys()) {
    if (done.has(start)) continue;
    const ring                     = [];
    let prev = -1, cur = start;
    while (!done.has(cur)) {
      done.add(cur);
      ring.push(pts.get(cur) );
      const nb = next.get(cur) ;
      const nxt = nb[0] !== prev ? nb[0] : nb[1];
      prev = cur; cur = nxt;
    }
    if (ring.length >= 3) rings.push(ring);
  }
  return rings;
}

                                                                 
                                  

/** Bubble Sets (Collins, Penn & Carpendale, IEEE TVCG 2009): an outline
 *  around the members that keeps out the other nodes where it can.
 *  - A backbone of virtual edges joins the members, starting from the one
 *    nearest the centroid; each joins the already-joined member that
 *    minimizes distance \u00d7 (1 + non-members crossed).
 *  - Virtual edges that cross a non-member are bent around a corner of its
 *    box, offset by a buffer that shrinks when the bend still crosses
 *    (a simplified Algorithm 2).
 *  - Energy w(R1 \u2212 d)\u00b2/(R1 \u2212 R0)\u00b2 from members (w = 1), virtual edges (only
 *    the nearest segment of each route) and, where already positive,
 *    non-members (w = \u22120.8); d is the distance to a node's box.
 *  - The outline is the contour at energy 1; until one piece holds every
 *    member the threshold drops, then positive weights grow and negative
 *    ones shrink. */
function bubbleOutline(members       , others       , pad        )         {
  if (!members.length) return [];
  const R0 = Math.max(pad, 2), R1 = R0 * 3.3, eR0 = R0 * 0.66, eR1 = R0 * 1.33;
  const mid = (b     )     => [b.x + b.w / 2, b.y + b.h / 2];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, small = Infinity;
  for (const b of members) {
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h);
    small = Math.min(small, Math.max(b.w, b.h));
  }
  x0 -= R1; y0 -= R1; x1 += R1; y1 += R1;
  // the active region: only non-members inside it can matter
  const obs = others.filter((o) => o.x < x1 && o.x + o.w > x0 && o.y < y1 && o.y + o.h > y0);
  const crossed = (a    , b    , skip      ) => obs.filter((o) => o !== skip && segHitsBox(a, b, o));

  // 1. the backbone: members joined outward from the centroid
  const cs = members.map(mid);
  const cx = cs.reduce((t, p) => t + p[0], 0) / cs.length, cy = cs.reduce((t, p) => t + p[1], 0) / cs.length;
  const order = cs.map((_, i) => i).sort((a, b) => Math.hypot(cs[a][0] - cx, cs[a][1] - cy) - Math.hypot(cs[b][0] - cx, cs[b][1] - cy));
  const routes         = [];
  let splits = 0;
  const route = (a    , b    , depth        )       => {
    const hits = crossed(a, b).filter((o) => boxDist(o, a[0], a[1]) > 0 && boxDist(o, b[0], b[1]) > 0);
    if (!hits.length || depth > 6 || splits > 200) return [a, b];
    const hit = hits.reduce((p, q) => (Math.hypot(...sub(mid(p), a)) <= Math.hypot(...sub(mid(q), a)) ? p : q));
    for (let buf = R1; buf > 0.5; buf /= 2) {
      let best            = null, len = Infinity;
      for (const [sx, sy] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
        const c     = [hit.x + sx * hit.w + (sx ? buf : -buf), hit.y + sy * hit.h + (sy ? buf : -buf)];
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
  const splat = (bx0        , by0        , bx1        , by1        , r1        , fn                                           ) => {
    const i0 = Math.max(0, Math.floor((bx0 - r1 - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((bx1 + r1 - x0) / cell));
    const j0 = Math.max(0, Math.floor((by0 - r1 - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((by1 + r1 - y0) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(j * nx + i, x0 + i * cell, y0 + j * cell);
  };
  const energy = (d        , r0        , r1        ) => (d >= r1 ? 0 : (r1 - d) ** 2 / (r1 - r0) ** 2);
  let rings         = [];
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
function keepMembers(rings        , cs      )         {
  const outer = rings.filter((r) => cs.some((p) => inPolygon(p, r)));
  return rings.filter((r) => outer.includes(r) || outer.some((o) => o !== r && inPolygon(r[0], o)));
}

const sub = (a    , b    )     => [a[0] - b[0], a[1] - b[1]];

function boxDist(b     , x        , y        )         {
  return Math.hypot(Math.max(b.x - x, 0, x - b.x - b.w), Math.max(b.y - y, 0, y - b.y - b.h));
}

/** Does segment ab pass through box o? (Liang\u2013Barsky clipping) */
function segHitsBox(a    , b    , o     )          {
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
function spanningTree(c                            )                     {
  const n = c.length, best = new Float64Array(n).fill(Infinity), from = new Int32Array(n), done = new Uint8Array(n), out                     = [];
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

/** The point a fraction f of the way along a polyline (flat [x0, y0, x1, y1, \u2026]). */
function pointAlong(p          , f        )                   {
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

function inPolygon([x, y]                  , poly                    )          {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function convexHull(points                    )                     {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cross = (o          , a          , b          ) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower                     = [];
  for (const q of p) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], q) <= 0) lower.pop();
    lower.push(q);
  }
  const upper                     = [];
  for (let i = p.length - 1; i >= 0; i--) {
    const q = p[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], q) <= 0) upper.pop();
    upper.push(q);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

/** Distance from (px, py) to the segment a\u2013b. */
function segDist(px        , py        , ax        , ay        , bx        , by        ) {
  const dx = bx - ax, dy = by - ay;
  const l2 = dx * dx + dy * dy || 1;
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}

/** The outline of a hull record as rings (see Renderer.hullOutline): `shown` is every
 *  node on display, each with its id `i`. */
function hullOutline(h                                                                               ,
                            shown                         )         {
  const pad = h.pad ?? 6;
  const byId = new Map(shown.map((n) => [n.i, n]));
  const vis = h.nodes.map((id) => byId.get(id)).filter((n)                           => !!n);
  if (!vis.length) return [];
  if (h.sh === "bubble") {
    const mine = new Set(h.nodes);
    return bubbleOutline(vis, shown.filter((n) => !mine.has(n.i)), pad);
  }
  if (h.sh === "map") return mapOutline(vis, shown, pad);
  if (h.sh === "line") return lineOutline(vis.map((n) => [n.x + n.w / 2, n.y + n.h / 2]), pad);
  if (h.sh === "blob") return blobOutline(vis.map((n) => [n.x + n.w / 2, n.y + n.h / 2, Math.max(n.w, n.h) / 2 + pad]), !!h.join);
  const pts       = [];
  for (const n of vis)
    pts.push([n.x - pad, n.y - pad], [n.x + n.w + pad, n.y - pad],
             [n.x - pad, n.y + n.h + pad], [n.x + n.w + pad, n.y + n.h + pad]);
  return [groupOutline(pts, h.sh ?? "hull", !!h.rot)];
}
return { hullOutline };
})();
(() => {
"use strict";
if (customElements.get("guess-graph")) return;
const CSS = `
:host { --bg: #ffffff; --fg: #1d1d1f; --muted: #6b6b70; --panel: rgba(255,255,255,0.94); --border: #d8d8dc; --hl: #ff1f6b;
  display: block; position: relative; height: 480px; overflow: hidden; background: var(--bg); color: var(--fg);
  font: 14px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; outline: none; }
@media (prefers-color-scheme: dark) {
  :host { --bg: #18181b; --fg: #ececf0; --muted: #a0a0a8; --panel: rgba(32,32,36,0.94); --border: #3a3a40; }
}
:host([fullpage]) { position: fixed; inset: 0; height: auto; }
* { box-sizing: border-box; }
canvas { display: block; width: 100%; height: 100%; touch-action: none; cursor: grab; }
canvas.dragging { cursor: grabbing; }
.bar { position: absolute; top: 12px; left: 12px; right: 12px; display: flex; gap: 8px; align-items: center; pointer-events: none; }
.bar > * { pointer-events: auto; }
h1 { font-size: 15px; margin: 0; padding: 6px 10px; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 40%; }
h1:empty { display: none; }
input[type=search] { font: inherit; color: inherit; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 6px 10px; width: min(260px, 50%); }
button { font: inherit; color: inherit; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 4px 10px; cursor: pointer; }
.tip, .info, .side, .states { position: absolute; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 12.5px; }
.tip { pointer-events: none; max-width: 320px; display: none; z-index: 2; }
.info { right: 12px; top: 60px; width: min(300px, calc(100% - 24px)); max-height: calc(100% - 140px); overflow: auto; display: none; }
.side { left: 12px; bottom: 12px; max-height: 45%; max-width: 45%; overflow: auto; display: none; }
.states { left: 12px; right: 12px; bottom: 12px; display: none; align-items: center; gap: 6px; white-space: nowrap; }
.states input { flex: 1; min-width: 60px; }
.states span { max-width: 40%; overflow: hidden; text-overflow: ellipsis; }
.t { font-weight: 600; margin-bottom: 4px; }
.row { display: flex; gap: 6px; } .row b { font-weight: 500; color: var(--muted); }
.sw { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }
.le { cursor: pointer; user-select: none; } .le.off { opacity: .4; text-decoration: line-through; }
.sl { display: grid; grid-template-columns: auto 1fr auto; gap: 6px; align-items: center; margin-top: 4px; }
.sl b { font-weight: 500; color: var(--muted); white-space: nowrap; } .sl span { min-width: 3em; text-align: right; font-variant-numeric: tabular-nums; }
.legend + .sliders:not(:empty) { margin-top: 8px; }
.info a { color: inherit; cursor: pointer; text-decoration: underline; text-decoration-color: var(--border); }
.info .x { position: absolute; top: 4px; right: 4px; border: 0; background: none; padding: 2px 8px; font-size: 16px; line-height: 1; color: var(--muted); }
.ctl[aria-pressed=true] { opacity: .6; }
.foot { position: absolute; right: 12px; bottom: 10px; font-size: 11px; color: var(--muted); pointer-events: none; }
`;
const hex = (c, a = 1) => `rgba(${(c >> 16) & 255},${(c >> 8) & 255},${c & 255},${a})`;
const lerp = (a, b, t) => a + (b - a) * t;
const mixc = (p, q, t) => { if (p === q) return p; let o = 0; for (const s of [16, 8, 0]) o |= Math.round(lerp((p >> s) & 255, (q >> s) & 255, t)) << s; return o; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const dark = () => matchMedia("(prefers-color-scheme: dark)").matches;

function mount(host, root, D) {
  const $ = s => root.querySelector(s);
  const cv = $("canvas"), ctx = cv.getContext("2d"), tip = $(".tip"), info = $(".info");
  const full = host.hasAttribute("fullpage");
  $("h1").textContent = D.title || "";
  const byId = new Map(D.nodes.map(n => [n.i, n]));
  const adj = new Map(D.nodes.map(n => [n.i, []]));
  for (const e of D.edges) { adj.get(e.s)?.push(e); if (e.t !== e.s) adj.get(e.t)?.push(e); }
  // va: how visible (0..1) a state makes an element; without states everything exported is drawn
  for (const x of [...D.nodes, ...D.edges]) x.va = D.states ? (x.v ? 1 : 0) : 1;
  const imgs = {};
  for (const [k, url] of Object.entries(D.images || {})) { const im = new Image(); im.onload = () => draw(); im.src = url; imgs[k] = im; }
  let view = { x: 0, y: 0, k: 1 }, W = 0, H = 0, dpr = 1;
  let hover = null, focus = null, marked = null;

  // ---- filters: legend entries switched off, slider thresholds
  const off = new Set(), cut = {};
  const keyOf = (k, c) => (k === "e" ? "e" : "n") + c;
  const passes = (x, kind) => {
    if (off.has(keyOf(kind, x.c))) return false;
    for (const s of D.sliders || []) {
      if (s.kind !== kind || cut[s.field] == null || cut[s.field] <= s.min) continue;
      const v = x.f && x.f[s.field];
      if (typeof v !== "number" || v < cut[s.field]) return false;
    }
    return true;
  };
  // semantic zoom: Z is the zoom relative to the whole graph fitted; zf how much of an element shows at it (fading over 15% past minzoom / maxzoom)
  let Z = 1;
  const zf = x => {
    let f = 1;
    if (x.zn) f = Math.min(f, Math.max(0, Math.min(1, (Z - x.zn / 1.15) / (x.zn - x.zn / 1.15))));
    if (x.zx) f = Math.min(f, Math.max(0, Math.min(1, (x.zx * 1.15 - Z) / (x.zx * .15))));
    return f;
  };
  const shown = n => n.va * zf(n) > 0.01 && n.ok !== false;
  const edgeShown = e => { const a = byId.get(e.s), b = byId.get(e.t); return a && b && shown(a) && shown(b) && e.va * zf(e) > 0.01 && e.ok !== false; };
  function filter() {
    for (const n of D.nodes) n.ok = passes(n, "n");
    for (const e of D.edges) e.ok = passes(e, "e");
  }

  function resize() {
    dpr = window.devicePixelRatio || 1; W = host.clientWidth; H = host.clientHeight;
    cv.width = Math.max(1, W * dpr); cv.height = Math.max(1, H * dpr); draw();
  }
  /** The view that shows these nodes (all shown nodes when none are given). */
  function frame(list) {
    const ns = list && list.length ? list : D.nodes.filter(shown);
    if (!ns.length || !W) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of ns) { x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h); }
    // keep clear of the search bar at the top and the state player at the bottom
    const pad = Math.min(40, W / 10, H / 10), top = Math.min(56, H / 6), bot = (D.states || []).length ? Math.min(64, H / 6) : 0;
    const k = Math.min((W - 2 * pad) / Math.max(x1 - x0, 1), (H - 2 * pad - top - bot) / Math.max(y1 - y0, 1), list && list.length < 3 ? 4 : 50);
    return { k, x: W / 2 - k * (x0 + x1) / 2, y: (H + top - bot) / 2 - k * (y0 + y1) / 2 };
  }
  // camera moves glide: the graph point at the center moves in a line while the zoom changes geometrically
  let camAnim = 0;
  function moveTo(target, ms = 0) {
    cancelAnimationFrame(camAnim);
    if (!target) return;
    if (!(ms > 0) || !W) { view = target; draw(); return; }
    const from = { ...view }, t0 = performance.now();
    const c0 = [(W / 2 - from.x) / from.k, (H / 2 - from.y) / from.k], c1 = [(W / 2 - target.x) / target.k, (H / 2 - target.y) / target.k];
    const step = now => {
      const t = Math.min(1, (now - t0) / ms), u = t * t * (3 - 2 * t);
      const k = from.k * Math.pow(target.k / from.k, u), cx = lerp(c0[0], c1[0], u), cy = lerp(c0[1], c1[1], u);
      view = { k, x: W / 2 - k * cx, y: H / 2 - k * cy }; draw();
      if (t < 1) camAnim = requestAnimationFrame(step);
    };
    camAnim = requestAnimationFrame(step);
  }
  const fit = (list, ms = 0) => moveTo(frame(list), ms);
  const sx = x => x * view.k + view.x, sy = y => y * view.k + view.y;
  function poly(n) {
    const { x, y, w, h } = n, cx = x + w / 2, cy = y + h / 2, s = n.s;
    if (s >= 103 && s <= 164) { const k = s - 100, o = []; for (let i = 0; i < k; i++) { const t = -Math.PI / 2 + i * 2 * Math.PI / k; o.push(cx + w / 2 * Math.cos(t), cy + h / 2 * Math.sin(t)); } return o; }
    switch (s) {
      case 11: return [cx, y, x + w, y + h, x, y + h];
      case 12: return [cx, y, x + w, cy, cx, y + h, x, cy];
      case 13: return [x + w * .25, y, x + w * .75, y, x + w, cy, x + w * .75, y + h, x + w * .25, y + h, x, cy];
      case 14: { const kx = w * .29, ky = h * .29; return [x + kx, y, x + w - kx, y, x + w, y + ky, x + w, y + h - ky, x + w - kx, y + h, x + kx, y + h, x, y + h - ky, x, y + ky]; }
    }
    return null;
  }
  function shapePath(n) {
    ctx.beginPath();
    const p = poly(n);
    if (p) { ctx.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) ctx.lineTo(p[i], p[i + 1]); ctx.closePath(); }
    else if (n.s === 2 || n.s === 5 || n.s === 9) ctx.ellipse(n.x + n.w / 2, n.y + n.h / 2, n.w / 2, n.h / 2, 0, 0, Math.PI * 2);
    else if ((n.s === 3 || n.s === 6 || n.s === 10) && ctx.roundRect) ctx.roundRect(n.x, n.y, n.w, n.h, Math.min(n.w, n.h) * .25);
    else ctx.rect(n.x, n.y, n.w, n.h);
  }
  const outline = (n, alpha, px) => { ctx.strokeStyle = n.sc >= 0 ? hex(n.sc, alpha) : `rgba(0,0,0,${.35 * alpha})`; ctx.lineWidth = 1.5 * px; ctx.stroke(); };
  // a pie or a collapsed group's representation: its shape, the marks (grouprep.Glyph), the outline
  function drawGlyph(n, alpha, bg, px) {
    const box = n.gl.s === undefined ? n : { ...n, s: n.gl.s };
    if (!n.gl.b) { shapePath(box); ctx.fillStyle = n.gl.f === 0 ? bg : hex(n.c, alpha); ctx.fill(); }
    const u = Math.min(n.w, n.h), X = x => n.x + x * n.w, Y = y => n.y + y * n.h, cx = n.x + n.w / 2, cy = n.y + n.h / 2;
    for (const m of n.gl.m) {
      ctx.beginPath();
      if (m[0] === "w") {
        const r = u / 2, a0 = m[1] * 2 * Math.PI - Math.PI / 2, a1 = m[2] * 2 * Math.PI - Math.PI / 2;
        if (m[4] > 0) { ctx.arc(cx, cy, r, a0, a1); ctx.arc(cx, cy, r * m[4], a1, a0, true); ctx.closePath(); }
        else { ctx.moveTo(cx, cy); ctx.arc(cx, cy, r, a0, a1); ctx.closePath(); }
        ctx.fillStyle = hex(m[3], alpha); ctx.fill();
      } else if (m[0] === "r") { ctx.rect(X(m[1]), Y(m[2]), m[3] * n.w, m[4] * n.h); ctx.fillStyle = hex(m[5], alpha); ctx.fill(); }
      else if (m[0] === "l") { ctx.moveTo(X(m[1]), Y(m[2])); ctx.lineTo(X(m[3]), Y(m[4])); ctx.strokeStyle = hex(m[5], alpha); ctx.lineWidth = m[6] * u; ctx.stroke(); }
      else if (m[0] === "c") { ctx.arc(X(m[1]), Y(m[2]), m[3] * u, 0, Math.PI * 2); ctx.fillStyle = hex(m[4], alpha); ctx.fill(); }
      else if (m[0] === "p") {
        m[1].forEach((v, k) => { if (k % 2) (k === 1 ? ctx.moveTo : ctx.lineTo).call(ctx, X(m[1][k - 1]), Y(v)); });
        ctx.closePath(); ctx.globalAlpha = alpha; ctx.fillStyle = bg; ctx.fill(); ctx.globalAlpha = 1;   // the canvas first: edges don't show through
        ctx.fillStyle = hex(m[2], alpha * m[3]); ctx.fill();
        ctx.strokeStyle = hex(m[2], Math.min(1, alpha * (m[3] + .4))); ctx.lineWidth = px; ctx.stroke();
      }
    }
    if (!n.gl.b) { shapePath(box); outline(n, alpha, px); }
  }
  // NodeTrix: the grid, a filled cell per edge, the members' names (rows left, columns above)
  function drawMatrix(n, alpha, bg, px) {
    const o = n.mx.o, k = o.length || 1, cw = n.w / k, ch = n.h / k;
    ctx.fillStyle = bg; ctx.fillRect(n.x, n.y, n.w, n.h);
    ctx.beginPath();
    for (let i = 1; i < k; i++) { ctx.moveTo(n.x, n.y + i * ch); ctx.lineTo(n.x + n.w, n.y + i * ch); ctx.moveTo(n.x + i * cw, n.y); ctx.lineTo(n.x + i * cw, n.y + n.h); }
    ctx.strokeStyle = hex(n.c, alpha * .3); ctx.lineWidth = Math.min(cw, ch) * .04; ctx.stroke();
    ctx.fillStyle = hex(n.c, alpha);
    for (let q = 0; q + 1 < n.mx.c.length; q += 2) ctx.fillRect(n.x + n.mx.c[q + 1] * cw, n.y + n.mx.c[q] * ch, cw, ch);
    ctx.beginPath(); ctx.rect(n.x, n.y, n.w, n.h); outline(n, alpha, px);
    ctx.save(); ctx.font = `${Math.min(cw, ch) * .8}px sans-serif`; ctx.fillStyle = getComputedStyle(host).color; ctx.globalAlpha = alpha; ctx.textBaseline = "middle";
    o.forEach((name, i) => {
      ctx.textAlign = "right"; ctx.fillText(name, n.x - 2, n.y + (i + .5) * ch);
      ctx.save(); ctx.translate(n.x + (i + .5) * cw, n.y - 2); ctx.rotate(-Math.PI / 2); ctx.textAlign = "left"; ctx.fillText(name, 0, 0); ctx.restore();
    });
    ctx.restore();
  }
  const center = n => [n.x + n.w / 2, n.y + n.h / 2];
  // NodeTrix: where an edge meets member k's row (left or right) or column (top or bottom), whichever faces (ox, oy); and that side's direction
  function port(n, k, ox, oy) {
    const size = n.mx.o.length || 1, dx = ox - (n.x + n.w / 2), dy = oy - (n.y + n.h / 2);
    if (Math.abs(dx) * n.h >= Math.abs(dy) * n.w) return [dx > 0 ? n.x + n.w : n.x, n.y + (k + .5) * n.h / size, dx > 0 ? 1 : -1, 0];
    return [n.x + (k + .5) * n.w / size, dy > 0 ? n.y + n.h : n.y, 0, dy > 0 ? 1 : -1];
  }
  // a group shape, outlined as on the GUESS display (GuessOutlines: the app's own code); the
  // rings are kept until the shown nodes or their positions change (states, sliders)
  const outlineCache = new Map();
  function drawHull(h, px) {
    const vis = D.nodes.filter(shown);
    let sig = vis.length;
    for (const n of vis) sig = (sig * 31 + n.i * 7 + n.x * 13 + n.y * 17 + n.w + n.h) % 1e12;
    let c = outlineCache.get(h);
    if (!c || c.sig !== sig) outlineCache.set(h, c = { sig, rings: GuessOutlines.hullOutline(h, vis) });
    const rings = c.rings;
    if (!rings.length) return;
    ctx.beginPath();
    for (const r of rings) { r.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath(); }
    ctx.lineJoin = "round"; ctx.fillStyle = hex(h.c, h.a); ctx.fill("evenodd");
    if ((h.sw ?? 1) > 0) {
      ctx.strokeStyle = h.sc != null ? hex(h.sc, h.sa ?? 1) : hex(h.c, Math.min(1, h.a * 2)); ctx.lineWidth = 1.2 * (h.sw ?? 1) * px; ctx.stroke();
    }
    if (h.lb) {
      const top = rings.flat().reduce((a, b) => (b[1] < a[1] ? b : a));
      ctx.fillStyle = h.lc != null ? hex(h.lc) : hex(h.c, 1); ctx.font = `600 ${12 * px}px system-ui, sans-serif`;
      ctx.textAlign = "center"; ctx.fillText(h.lb, top[0], top[1] - 4 * px); ctx.textAlign = "start";
    }
  }
  function lit() {
    const t = focus ?? hover;
    if (t == null) return marked;
    const s = new Set([t]), es = new Set();
    for (const e of adj.get(t) || []) if (edgeShown(e)) { s.add(e.s); s.add(e.t); es.add(e); }
    return { nodes: s, edges: es };
  }
  function draw() {
    if (!W) return;
    filter();
    const home = frame(D.nodes);
    Z = home ? view.k / home.k : 1;
    const bg = D.background != null ? hex(D.background) : getComputedStyle(host).backgroundColor;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    ctx.setTransform(dpr * view.k, 0, 0, dpr * view.k, dpr * view.x, dpr * view.y);
    const L = lit(), px = 1 / view.k;
    for (const h of D.hulls || []) drawHull(h, px);
    for (const e of D.edges) {
      if (!edgeShown(e)) continue;
      const a = byId.get(e.s), b = byId.get(e.t);
      const on = !L || L.edges.has(e), fade = Math.min(a.va * zf(a), b.va * zf(b), e.va * zf(e));
      const [ax, ay] = center(a), [bx, by] = center(b);
      ctx.strokeStyle = on && L ? (dark() ? "#ffd1e0" : "#c2185b") : hex(e.c, e.a * fade * (on ? 1 : .12));
      ctx.lineWidth = Math.max(e.w, .6 * px);
      if (a !== b && ((e.pa !== undefined && a.mx) || (e.pb !== undefined && b.mx))) {
        // as in the app: leave the matrix square to its side, then curve to the other end
        const [x1, y1, u1, v1] = e.pa !== undefined && a.mx ? port(a, e.pa, bx, by) : [ax, ay, 0, 0];
        const [x2, y2, u2, v2] = e.pb !== undefined && b.mx ? port(b, e.pb, ax, ay) : [bx, by, 0, 0];
        const d = Math.hypot(x2 - x1, y2 - y1) * .35;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.bezierCurveTo(x1 + u1 * d, y1 + v1 * d, x2 + u2 * d, y2 + v2 * d, x2, y2); ctx.stroke();
        continue;
      }
      if (e.d && a !== b && D.directed !== "arrow" && !(e.b && e.b.length) && !(D.curvature > 0)) {
        // directed edges as in the app: tapered (wide at the source, a point at the target) or dark to light
        const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len, ny = (bx - ax) / len;
        if (D.directed === "fade") {
          const gr = ctx.createLinearGradient(ax, ay, bx, by);
          gr.addColorStop(0, ctx.strokeStyle); gr.addColorStop(1, dark() ? "rgba(255,255,255,.08)" : "rgba(255,255,255,.9)");
          ctx.strokeStyle = gr; ctx.lineWidth = Math.max(e.w, 1.5); ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        } else {
          const h = Math.max(e.w * 2.4, 3) / 2;
          ctx.fillStyle = ctx.strokeStyle; ctx.beginPath();
          ctx.moveTo(ax + nx * h, ay + ny * h); ctx.lineTo(bx, by); ctx.lineTo(ax - nx * h, ay - ny * h); ctx.fill();
        }
        continue;
      }
      ctx.beginPath(); ctx.moveTo(ax, ay);
      if (e.b && e.b.length) for (let i = 0; i < e.b.length; i += 2) ctx.lineTo(e.b[i], e.b[i + 1]);
      if (a === b) { const r = Math.max(a.w, a.h) * .6; ctx.moveTo(ax + r, a.y - r * .6); ctx.arc(ax, a.y - r * .6, r, 0, Math.PI * 2); }
      else if (e.k && !(e.b && e.b.length)) {
        // a circular-ish arc leaving each end at angle k from the chord (the app's arc field)
        const t = Math.tan(Math.min(Math.abs(e.k), 1.4)) / 2 * (e.k < 0 ? 1 : -1);
        ctx.quadraticCurveTo((ax + bx) / 2 + (by - ay) * t, (ay + by) / 2 - (bx - ax) * t, bx, by);
      } else if (D.curvature > 0 && !(e.b && e.b.length)) {
        const mx = (ax + bx) / 2, my = (ay + by) / 2, dx = bx - ax, dy = by - ay;
        ctx.quadraticCurveTo(mx + dy * D.curvature * .5, my - dx * D.curvature * .5, bx, by);
      } else ctx.lineTo(bx, by);
      ctx.stroke();
      if (e.d && a !== b) {
        const fx = e.b && e.b.length ? e.b[e.b.length - 2] : ax, fy = e.b && e.b.length ? e.b[e.b.length - 1] : ay;
        const len = Math.hypot(bx - fx, by - fy) || 1, ux = (bx - fx) / len, uy = (by - fy) / len;
        const r = Math.min(b.w, b.h) / 2, tx = bx - ux * r, ty = by - uy * r, s = Math.max(6, e.w * 3), hw = s * .45;
        ctx.fillStyle = ctx.strokeStyle; ctx.beginPath();
        ctx.moveTo(tx, ty); ctx.lineTo(tx - ux * s - uy * hw, ty - uy * s + ux * hw); ctx.lineTo(tx - ux * s + uy * hw, ty - uy * s - ux * hw); ctx.fill();
      }
    }
    for (const e of D.marks ? D.edges : []) {
      // edgemark: a glyph at markat along the edge (straight or bent; curves use the chord), clear of the ends
      if (!e.mk || !edgeShown(e) || !D.marks[e.mk]) continue;
      const a = byId.get(e.s), b = byId.get(e.t), [ax, ay] = center(a), [bx, by] = center(b);
      const on = !L || L.edges.has(e), fade = Math.min(a.va * zf(a), b.va * zf(b), e.va * zf(e));
      const h = Math.max(4, e.w * 2) * (e.mz ?? 1), lw = Math.max(1.2, e.w * .9);
      let x, y, ux = 1, uy = 0;
      if (a === b) { const r = Math.max(a.w, a.h) * .6; x = ax; y = a.y - r * 1.6; }
      else {
        const p = [ax, ay, ...(e.b || []), bx, by], seg = [];
        let tot = 0;
        for (let i = 0; i + 3 < p.length; i += 2) { const l = Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]); seg.push(l); tot += l; }
        const s0 = Math.max(a.w, a.h) / 2 + h, s1 = Math.max(b.w, b.h) / 2 + h + (e.d ? Math.max(8, e.w * 4) : 0);
        let want = Math.min(Math.max((e.mt ?? .5) * tot, Math.min(s0, tot / 2)), Math.max(tot - s1, tot / 2)), i = 0;
        while (i < seg.length - 1 && want > seg[i]) want -= seg[i++];
        const dx = p[2 * i + 2] - p[2 * i], dy = p[2 * i + 3] - p[2 * i + 1], f = seg[i] ? Math.min(want / seg[i], 1) : 0;
        x = p[2 * i] + dx * f; y = p[2 * i + 1] + dy * f;
        if (seg[i]) { ux = dx / seg[i]; uy = dy / seg[i]; }
      }
      const col = hex(e.mc ?? e.c, fade * (on ? 1 : .12));
      ctx.save(); ctx.setTransform(dpr * view.k * ux, dpr * view.k * uy, -dpr * view.k * uy, dpr * view.k * ux, dpr * (view.x + view.k * x), dpr * (view.y + view.k * y));
      ctx.lineWidth = lw; ctx.lineCap = ctx.lineJoin = "round";
      for (const [op, arg] of D.marks[e.mk]) {
        ctx.beginPath();
        if (op === "dot" || op === "ring") ctx.arc(0, 0, arg * h, 0, Math.PI * 2);
        else arg.forEach(([px_, py_], k) => k ? ctx.lineTo(px_ * h, py_ * h) : ctx.moveTo(px_ * h, py_ * h));
        if (op !== "line" && op !== "dot" && op !== "ring") ctx.closePath();
        if (op === "dot" || op === "fill") { ctx.fillStyle = col; ctx.fill(); }
        else if (op === "line") { ctx.strokeStyle = col; ctx.stroke(); }
        else { ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = col; ctx.stroke(); }
      }
      ctx.restore();
    }
    // hull groups first: they cover the edges but no node
    for (const n of [...D.nodes.filter(n => n.gl && n.gl.b), ...D.nodes.filter(n => !(n.gl && n.gl.b))]) {
      if (!shown(n)) continue;
      const on = !L || L.nodes.has(n.i);
      const alpha = n.a * n.va * zf(n) * (on ? 1 : .15);
      const im = n.img && n.s === 7 ? imgs[n.img] : null;
      if (im && im.complete && im.naturalWidth) { ctx.globalAlpha = n.va * (on ? 1 : .15); ctx.drawImage(im, n.x, n.y, n.w, n.h); ctx.globalAlpha = 1; continue; }
      if (n.mx) { drawMatrix(n, alpha, bg, px); continue; }
      if (n.gl) { drawGlyph(n, alpha, bg, px); continue; }
      shapePath(n);
      if (n.s === 4 || n.s === 5 || n.s === 6) { ctx.strokeStyle = hex(n.c, alpha); ctx.lineWidth = 1.5 * px; ctx.stroke(); }
      else { ctx.fillStyle = hex(n.c, alpha); ctx.fill(); ctx.strokeStyle = n.sc >= 0 ? hex(n.sc, alpha) : `rgba(0,0,0,${.35 * alpha})`; ctx.lineWidth = .75 * px; ctx.stroke(); }
      if (L && (n.i === (focus ?? hover) || (L === marked && L.nodes.has(n.i)))) { shapePath(n); ctx.strokeStyle = "#ff1f6b"; ctx.lineWidth = 2.5 * px; ctx.stroke(); }
    }
    // labels, at a constant screen size
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.textBaseline = "middle";
    const fg = getComputedStyle(host).color;
    for (const n of D.nodes) {
      if (!shown(n) || n.va * zf(n) < .5 || (n.lz && Z < n.lz)) continue;
      const show = n.lv || (L && L.nodes.has(n.i) && (L.nodes.size <= 40 || n.i === (focus ?? hover)));
      if (!show || !n.l) continue;
      if (L && !L.nodes.has(n.i)) continue;
      const size = 12 * (n.ls || 1);
      ctx.font = `${n.i === (focus ?? hover) ? 600 : 400} ${size}px system-ui, sans-serif`;
      const x = sx(n.x + n.w) + 4, y = sy(n.y + n.h / 2);
      ctx.lineWidth = 3; ctx.strokeStyle = bg; ctx.strokeText(n.l, x, y);
      ctx.fillStyle = n.lc >= 0 ? hex(n.lc) : fg; ctx.fillText(n.l, x, y);
    }
  }
  function hit(mx, my) {
    const x = (mx - view.x) / view.k, y = (my - view.y) / view.k, slop = 3 / view.k;
    for (let i = D.nodes.length - 1; i >= 0; i--) {
      const n = D.nodes[i];
      if (shown(n) && x >= n.x - slop && x <= n.x + n.w + slop && y >= n.y - slop && y <= n.y + n.h + slop) return n;
    }
    return null;
  }
  function fieldRows(f, title) {
    return Object.entries(f || {}).filter(([k, v]) => v !== null && v !== "" && !(k === "name" && String(v) === String(title))).map(([k, v]) =>
      `<div class="row"><b>${esc(k)}</b><span>${esc(typeof v === "number" && !Number.isInteger(v) ? v.toPrecision(4) : v)}</span></div>`).join("");
  }
  function showInfo(n) {
    if (!n) { info.style.display = "none"; return; }
    const nb = [...new Set((adj.get(n.i) || []).filter(edgeShown).map(e => e.s === n.i ? e.t : e.s))].map(i => byId.get(i)).filter(Boolean);
    nb.sort((a, b) => String(a.l).localeCompare(String(b.l)));
    info.innerHTML = `<button class="x" aria-label="Close" title="Close (Esc)">\u00d7</button>` +
      `<div class="t" style="padding-right:20px"><span class="sw" style="background:${hex(n.c)}"></span>${esc(n.l || n.name)}</div>${fieldRows(n.f, n.l || n.name)}` +
      `<div class="t" style="margin-top:8px">${nb.length} neighbor${nb.length === 1 ? "" : "s"}</div>` +
      nb.slice(0, 200).map(m => `<div><a data-i="${m.i}">${esc(m.l || m.name)}</a></div>`).join("") + (nb.length > 200 ? `<div>\u2026 ${nb.length - 200} more</div>` : "");
    info.style.display = "block";
  }
  info.addEventListener("click", ev => {
    if (ev.target.closest(".x")) return select(null);
    const a = ev.target.closest("a[data-i]"); if (a) select(byId.get(Number(a.dataset.i)), true);
  });
  const about = n => n ? { name: n.name, label: n.l, fields: n.f || {} } : null;
  const tell = (type, n) => host.dispatchEvent(new CustomEvent(type, { detail: about(n) }));
  function select(n, zoom) {
    const was = focus;
    focus = n ? n.i : null; showInfo(n);
    if (n && zoom) { const nb = [n, ...(adj.get(n.i) || []).filter(edgeShown).map(e => byId.get(e.s === n.i ? e.t : e.s))]; fit(nb, 500); } else draw();
    if (focus !== was) tell("nodeselect", n);
  }
  // pan, zoom, hover, click (coordinates relative to the element)
  const at = ev => { const r = cv.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  let drag = null, moved = false;
  const pointers = new Map();
  cv.addEventListener("pointerdown", ev => {
    host.focus({ preventScroll: true }); cancelAnimationFrame(camAnim);
    cv.setPointerCapture(ev.pointerId); pointers.set(ev.pointerId, at(ev)); const [x, y] = at(ev);
    drag = { x, y, vx: view.x, vy: view.y }; moved = false;
  });
  cv.addEventListener("pointermove", ev => {
    const [mx, my] = at(ev);
    if (pointers.has(ev.pointerId)) {
      const prev = pointers.get(ev.pointerId);
      pointers.set(ev.pointerId, [mx, my]);
      if (pointers.size === 2) {
        const [p, q] = [...pointers.values()], other = p === pointers.get(ev.pointerId) ? q : p;
        const d0 = Math.hypot(prev[0] - other[0], prev[1] - other[1]), d1 = Math.hypot(mx - other[0], my - other[1]);
        if (d0 > 0) zoomAt((mx + other[0]) / 2, (my + other[1]) / 2, d1 / d0);
        moved = true; return;
      }
    }
    if (drag && pointers.size === 1) {
      const dx = mx - drag.x, dy = my - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) { moved = true; cv.classList.add("dragging"); }
      if (moved) { view.x = drag.vx + dx; view.y = drag.vy + dy; draw(); }
      return;
    }
    const n = hit(mx, my);
    if ((n ? n.i : null) !== hover) { hover = n ? n.i : null; draw(); tell("nodehover", n); }
    if (n) {
      tip.innerHTML = `<div class="t">${esc(n.l || n.name)}</div>${fieldRows(n.f, n.l || n.name)}`;
      tip.style.display = "block";
      const r = tip.getBoundingClientRect();
      tip.style.left = Math.max(4, Math.min(mx + 14, W - r.width - 8)) + "px";
      tip.style.top = (my + 16 + r.height > H ? Math.max(4, my - r.height - 10) : my + 16) + "px";
    } else tip.style.display = "none";
  });
  cv.addEventListener("pointerup", ev => {
    pointers.delete(ev.pointerId); cv.classList.remove("dragging");
    if (!moved && drag) select(hit(...at(ev)), false);
    drag = null;
  });
  cv.addEventListener("pointerleave", () => { if (hover != null) { hover = null; draw(); tell("nodehover", null); } tip.style.display = "none"; });
  function zoomAt(mx, my, f) {
    cancelAnimationFrame(camAnim);
    const k = Math.max(1e-4, Math.min(1e4, view.k * f));
    view.x = mx - (mx - view.x) * k / view.k; view.y = my - (my - view.y) * k / view.k; view.k = k; draw();
  }
  // in a page the wheel scrolls the page until the graph is clicked (or with Ctrl / pinch)
  cv.addEventListener("wheel", ev => {
    if (!full && !ev.ctrlKey && document.activeElement !== host) return;
    ev.preventDefault(); const [mx, my] = at(ev); zoomAt(mx, my, Math.exp(-ev.deltaY * (ev.ctrlKey ? .01 : .0015)));
  }, { passive: false });
  if (!full) $(".foot").textContent = "Drag to pan \u00b7 click, then wheel to zoom \u00b7 click a node";
  cv.addEventListener("dblclick", () => fit(null, 400));
  $(".fit").onclick = () => { select(null); fit(null, 400); };
  // the zoom relative to the whole graph fitted (labelzoom, minzoom and maxzoom use it)
  Object.defineProperty(host, "zoom", { get: () => Z, configurable: true });
  if (host._onkey) host.removeEventListener("keydown", host._onkey);
  host._onkey = ev => { if (ev.key === "Escape") select(null); };
  host.addEventListener("keydown", host._onkey);
  // search
  const names = $("datalist"), q = $("input[type=search]");
  const labelOf = n => String(n.l || n.name);
  if (D.nodes.length <= 5000) names.innerHTML = D.nodes.map(n => `<option value="${esc(labelOf(n))}">`).join("");
  const nodesOf = names => (names == null ? [] : Array.isArray(names) ? names : [names]).map(x => byId.get(x) || find(x)).filter(Boolean);
  const find = t => { t = String(t).trim().toLowerCase(); return t ? D.nodes.find(m => labelOf(m).toLowerCase() === t || String(m.name).toLowerCase() === t) || D.nodes.find(m => labelOf(m).toLowerCase().includes(t)) : null; };
  q.addEventListener("change", () => { const n = find(q.value); if (n) select(n, true); });

  // legend entries switch their color on and off; sliders hide what falls below them
  const side = $(".side"), lg = $(".legend"), sl = $(".sliders");
  const rows = (D.legends || []).flatMap(l => l.entries || []).filter(e => e.t);
  lg.innerHTML = rows.map(e => e.k === "x" ? `<div>${esc(e.t)}</div>` :
    `<div class="le" role="button" tabindex="0" title="Click to hide or show" data-key="${keyOf(e.k, e.c)}"><span class="sw" style="background:${hex(e.c)};${e.k === "e" ? "border-radius:2px;height:3px" : ""}"></span>${esc(e.t)}</div>`).join("");
  const toggle = el => { const k = el.dataset.key; off.has(k) ? off.delete(k) : off.add(k); el.classList.toggle("off", off.has(k)); el.setAttribute("aria-pressed", off.has(k)); draw(); };
  lg.addEventListener("click", ev => { const el = ev.target.closest(".le"); if (el) toggle(el); });
  lg.addEventListener("keydown", ev => { const el = ev.target.closest(".le"); if (el && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); toggle(el); } });
  const fmt = (s, v) => s.int ? String(Math.round(v)) : (+v).toPrecision(3);
  sl.innerHTML = (D.sliders || []).map((s, i) => {
    const step = s.int ? 1 : (s.max - s.min) / 100 || 1;
    return `<label class="sl"><b>${esc(s.field)} \u2265</b><input type="range" data-i="${i}" min="${s.min}" max="${s.max}" step="${step}" value="${s.min}" aria-label="Minimum ${esc(s.field)}"><span>${fmt(s, s.min)}</span></label>`;
  }).join("");
  sl.addEventListener("input", ev => {
    const s = D.sliders[ev.target.dataset.i]; cut[s.field] = +ev.target.value;
    ev.target.nextElementSibling.textContent = fmt(s, ev.target.value); draw();
  });
  const hasSide = rows.length || (D.sliders || []).length;
  if (hasSide) side.style.display = "block";

  // saved states: animate positions, sizes, colors and visibility from one to the next
  const S = D.states || [], st = $(".states");
  let at_ = 0, anim = 0, playing = 0;
  function showState(i, ms = 700) {
    if (!S.length) return;
    at_ = i = Math.max(0, Math.min(S.length - 1, Math.round(i)));
    st.querySelector("input").value = i; st.querySelector("span").textContent = S[i].name;
    const s = S[i];
    const from = D.nodes.map(n => [n.x, n.y, n.w, n.h, n.c, n.a, n.va]), ef = D.edges.map(e => [e.c, e.a, e.w, e.va]);
    const to = D.nodes.map((n, k) => s.n[k] || [n.x, n.y, n.w, n.h, n.c, n.a, 0]);
    const et = D.edges.map((e, k) => s.e[k] || [e.c, e.a, e.w, 0]);
    const t0 = performance.now();
    cancelAnimationFrame(anim);
    const step = now => {
      const t = ms > 0 ? Math.min(1, (now - t0) / ms) : 1, u = t * t * (3 - 2 * t);
      D.nodes.forEach((n, k) => { const a = from[k], b = to[k];
        n.x = lerp(a[0], b[0], u); n.y = lerp(a[1], b[1], u); n.w = lerp(a[2], b[2], u); n.h = lerp(a[3], b[3], u);
        n.c = mixc(a[4], b[4], u); n.a = lerp(a[5], b[5], u); n.va = lerp(a[6], b[6], u); });
      D.edges.forEach((e, k) => { const a = ef[k], b = et[k];
        e.c = mixc(a[0], b[0], u); e.a = lerp(a[1], b[1], u); e.w = lerp(a[2], b[2], u); e.va = lerp(a[3], b[3], u); });
      draw();
      if (t < 1) anim = requestAnimationFrame(step);
    };
    step(t0);
  }
  function stop() {
    clearTimeout(playing); playing = 0; st.querySelector(".play").textContent = "Play";
  }
  if (S.length) {
    st.innerHTML = `<button class="prev" aria-label="Previous state">\u25c0</button><button class="play">Play</button><button class="next" aria-label="Next state">\u25b6</button>` +
      `<input type="range" min="0" max="${S.length - 1}" step="1" value="0" aria-label="State"><span></span>`;
    st.style.display = "flex";
    side.style.bottom = "62px"; $(".foot").style.display = "none";      // the player takes the bottom row
    st.querySelector(".prev").onclick = () => { stop(); showState(at_ - 1); };
    st.querySelector(".next").onclick = () => { stop(); showState(at_ + 1); };
    st.querySelector("input").oninput = ev => { stop(); showState(+ev.target.value, 250); };
    st.querySelector(".play").onclick = () => {
      if (playing) return stop();
      if (at_ >= S.length - 1) showState(0, 0);
      st.querySelector(".play").textContent = "Pause";
      const tick = () => { if (at_ >= S.length - 1) return stop(); showState(at_ + 1); playing = setTimeout(tick, 1100); };
      playing = setTimeout(tick, 400);
    };
    showState(0, 0);
  }

  // the Controls button folds the legend, sliders and player out of the way
  const ctl = $(".ctl");
  function controls(show) {
    ctl.setAttribute("aria-pressed", String(!show));
    if (hasSide) side.style.display = show ? "block" : "none";
    if (S.length) st.style.display = show ? "flex" : "none";
  }
  if (hasSide || S.length) {
    ctl.style.display = "";
    ctl.onclick = () => controls(ctl.getAttribute("aria-pressed") === "true");
    if (host.hasAttribute("collapsed")) controls(false);
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", draw);
  let first = true;
  host._ro?.disconnect();
  host._ro = new ResizeObserver(() => { resize(); if (first && W) { first = false; fit(S.length ? D.nodes : null); } });
  host._ro.observe(host);
  return {
    select: name => { const n = name == null ? null : byId.get(name) || find(name); select(n, !!n); },
    highlight: names => {
      const ns = names == null ? null : (Array.isArray(names) ? names : [names]).map(x => find(x)).filter(Boolean);
      marked = ns && ns.length ? { nodes: new Set(ns.map(n => n.i)), edges: new Set(D.edges.filter(e => ns.some(n => n.i === e.s) && ns.some(n => n.i === e.t))) } : null;
      draw();
    },
    showState: (i, ms) => showState(typeof i === "number" ? i : S.findIndex(s => s.name === String(i)), ms),
    fit: (ms = 600) => fit(null, ms),
    controls: show => controls(show !== false),
    zoomTo: (names, ms = 600) => { const ns = nodesOf(names); if (ns.length) fit(ns, ms); },
    camera: () => { const k = view.k; return { x: (W / 2 - view.x) / k, y: (H / 2 - view.y) / k, zoom: k }; },
    setCamera: (c, ms = 600) => {
      const k = c.zoom ?? view.k, x = c.x ?? (W / 2 - view.x) / view.k, y = c.y ?? (H / 2 - view.y) / view.k;
      moveTo({ k, x: W / 2 - k * x, y: H / 2 - k * y }, ms);
    },
  };
}

const TEMPLATE = `<style>${CSS}</style><canvas part="canvas" role="img" aria-label="Network diagram"></canvas>` +
  `<div class="bar"><h1></h1><input type="search" placeholder="Find a node\u2026" aria-label="Find a node" list="names"><datalist id="names"></datalist><button class="fit" title="Show the whole graph">Fit</button><button class="ctl" title="Hide or show the legend and controls" aria-pressed="false" style="display:none">Controls</button></div>` +
  `<div class="tip" role="tooltip"></div><div class="info" aria-live="polite"></div>` +
  `<div class="side"><div class="legend"></div><div class="sliders"></div></div><div class="states"></div>` +
  `<div class="foot">Drag to pan \u00b7 wheel or pinch to zoom \u00b7 click a node</div>`;

class GuessGraph extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = TEMPLATE;
    if (!this.hasAttribute("tabindex")) this.tabIndex = 0;
    const inline = this.querySelector('script[type="application/json"]'), src = this.getAttribute("src");
    if (this._pending) this.data = this._pending;
    else if (inline) this.data = JSON.parse(inline.textContent);
    else if (src) fetch(src).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(d => { this.data = d; })
      .catch(e => { root.querySelector(".foot").textContent = `Could not load ${src}: ${e.message}`; });
  }
  set data(d) {
    if (!this.shadowRoot) { this._pending = d; return; }
    this._pending = null; this._d = d;
    this.shadowRoot.innerHTML = TEMPLATE;          // a fresh canvas: no listeners left from earlier data
    this._api = mount(this, this.shadowRoot, d);
    this.dispatchEvent(new Event("load"));
  }
  get data() { return this._d; }
  select(name) { this._api?.select(name); }
  highlight(names) { this._api?.highlight(names); }
  showState(i, ms) { this._api?.showState(i, ms); }
  /** Show (true) or fold away (false) the legend, sliders and state player. */
  showControls(show) { this._api?.controls(show); }
  /** Show the whole graph (animated over ms). */
  fit(ms) { this._api?.fit(ms); }
  /** Centre and zoom on one node or several (names or labels). */
  zoomTo(names, ms) { this._api?.zoomTo(names, ms); }
  /** {x, y, zoom}: the graph point at the center and screen pixels per graph unit. */
  get camera() { return this._api?.camera() ?? null; }
  /** Move the camera; any of x, y, zoom left out stays as it is. */
  setCamera(c, ms) { this._api?.setCamera(c || {}, ms); }
}
customElements.define("guess-graph", GuessGraph);
})();
