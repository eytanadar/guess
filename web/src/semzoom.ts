// Semantic zoom (docs/archive/SEMANTIC_ZOOM_PLAN.md): what is drawn changes with the zoom, never the graph.
// Zoom here is relative to the whole graph fitted (1: everything in view, 2: twice as close).
import type { EdgeRec, NodeRec, ZoomGroups } from "./protocol";

/** Elements fade over this factor past their limit, instead of popping. */
export const FADE = 1.15;
/** A group opens once its node is this many pixels wide on screen, and closes again below CLOSE_PX. */
export const OPEN_PX = 120;
export const CLOSE_PX = 90;

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

/** How much (0..1) of an element drawn from zoom `from` and up to zoom `upTo` (0: no limit) shows at zoom z. */
export function zoomFade(z: number, from = 0, upTo = 0): number {
  let f = 1;
  if (from > 0) f = Math.min(f, clamp01((z - from / FADE) / (from - from / FADE)));
  if (upTo > 0) f = Math.min(f, clamp01((upTo * FADE - z) / (upTo * FADE - upTo)));
  return f;
}

/** The groups' nesting: for each node, the groups it is in from the coarsest to the finest. */
export class GroupTree {
  readonly depth: number[];
  readonly chain = new Map<number, number[]>();
  /** each group's open state, after the last update() */
  open: boolean[];
  /** groups closing right now: their members are still drawn, moving in, until the animation ends */
  readonly closing = new Set<number>();

  constructor(readonly zg: ZoomGroups) {
    const gs = zg.groups;
    this.depth = gs.map((_g, k) => {
      let d = 0;
      for (let p = gs[k].p, guard = 0; p !== undefined && guard < gs.length; p = gs[p].p, guard++) d++;
      return d;
    });
    gs.forEach((g, k) => {
      for (const id of g.n) {
        const c = this.chain.get(id);
        if (c) c.push(k);
        else this.chain.set(id, [k]);
      }
    });
    for (const c of this.chain.values()) c.sort((a, b) => this.depth[a] - this.depth[b]);
    this.open = gs.map(() => false);
  }

  /** Decide which groups are open. home: the scale at which the whole graph fits; view: the visible
   *  area in graph coordinates; centre/size of each group's node. Returns true if anything changed. */
  update(scale: number, home: number, view: [number, number, number, number], boxes: ([number, number, number] | null)[]): boolean {
    const gs = this.zg.groups, z = scale / (home || 1);
    const want = gs.map((g, k) => {
      const was = this.open[k];
      if (this.zg.at) return z >= (was ? this.zg.at / FADE : this.zg.at);
      const b = boxes[k];
      if (!b) return false;
      const px = b[2] * scale;
      // near the view: within half a screen of it to open, a whole screen to stay open
      const m = (view[2] - view[0]) * (was ? 1 : 0.5);
      const near = b[0] > view[0] - m && b[0] < view[2] + m && b[1] > view[1] - m && b[1] < view[3] + m;
      return near && px >= (was ? CLOSE_PX : OPEN_PX);
    });
    const order = gs.map((_g, k) => k).sort((a, b) => this.depth[a] - this.depth[b]);
    const open = gs.map(() => false);
    for (const k of order) {
      const p = gs[k].p;
      open[k] = want[k] && (p === undefined || open[p]);
    }
    const changed = open.some((o, k) => o !== this.open[k]);
    this.open = open;
    return changed;
  }

  /** The closed group drawn for node id (its coarsest closed one), or -1 if the node is drawn itself. */
  closedFor(id: number): number {
    for (const k of this.chain.get(id) ?? []) if (!this.open[k] && !this.closing.has(k)) return k;
    return -1;
  }

  /** A group's node is drawn when it is closed and every group around it is open. */
  drawn(k: number): boolean {
    const p = this.zg.groups[k].p;
    return !this.open[k] && (p === undefined || this.open[p]);
  }
}

/** The id of a group's stand-in node (negative, so never a graph node's). */
export const groupId = (k: number) => -1 - k;
export const groupOf = (id: number) => -1 - id;

/** Stand-in records for the drawn groups, at their members' centre; with hulls, as big as the
 *  box around the members (the shape is drawn instead, with the name in the middle). */
export function groupNodes(tree: GroupTree, nodes: Map<number, NodeRec>): Map<number, NodeRec> {
  const out = new Map<number, NodeRec>();
  const hull = !!tree.zg.hull;
  tree.zg.groups.forEach((g, k) => {
    let x = 0, y = 0, c = 0, x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const id of g.n) {
      const n = nodes.get(id);
      if (!n || !n.v) continue;
      x += n.x + n.w / 2; y += n.y + n.h / 2; c++;
      x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h);
    }
    if (!c) return;
    const i = groupId(k);
    const box = hull ? { x: x0, y: y0, w: Math.max(x1 - x0, 12), h: Math.max(y1 - y0, 12) }
      : { x: x / c - g.w / 2, y: y / c - g.w / 2, w: g.w, h: g.w };
    out.set(i, {
      i, name: g.name, ...box,
      c: g.c, a: g.a ?? 1, s: hull ? 1 : g.s ?? 3, sc: -1, l: g.name, lv: true, lc: g.lc ?? -1,
      v: tree.drawn(k), img: null, m: 1, ...(g.gl && !hull ? { gl: g.gl } : {}), ...(hull ? { lp: "inside" } : {}),
    });
  });
  return out;
}

/** How far along (0..1, eased) an opening or closing animation is. */
export const OPEN_MS = 400;
export function eased(t: number): number {
  const u = Math.max(0, Math.min(1, t));
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
}

/** Stand-in edges: an edge with an end inside a closed group is drawn to the group; edges between
 *  the same two drawn nodes merge into one, wider the more there are. Edges inside a group are not drawn. */
export function groupEdges(tree: GroupTree, edges: Map<number, EdgeRec>): Map<number, EdgeRec> {
  const merged = new Map<string, { e: EdgeRec; s: number; t: number; count: number }>();
  for (const e of edges.values()) {
    if (!e.v) continue;
    const ks = tree.closedFor(e.s), kt = tree.closedFor(e.t);
    if (ks < 0 && kt < 0) continue;
    const s = ks < 0 ? e.s : groupId(ks), t = kt < 0 ? e.t : groupId(kt);
    if (s === t) continue;
    const key = s < t ? `${s},${t}` : `${t},${s}`;
    const m = merged.get(key);
    if (m) m.count++;
    else merged.set(key, { e, s, t, count: 1 });
  }
  const out = new Map<number, EdgeRec>();
  let k = 0;
  for (const { e, s, t, count } of merged.values()) {
    const i = -1 - k++;
    out.set(i, {
      i, s, t, d: count === 1 && e.d, c: e.c, a: e.a, v: true, l: "", lv: false, lc: -1,
      w: count === 1 ? e.w : Math.min(1.5 + 1.5 * Math.log1p(count), 10),
    });
  }
  return out;
}
