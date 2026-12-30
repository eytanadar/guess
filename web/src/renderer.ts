// Graph renderer on PixiJS. Holds only visual state; the model lives in the worker.
import { makeSdf } from "./sdffont";
import { Application, BitmapFont, BitmapText, Cache, Container, Graphics, RendererType, Sprite, Texture, type TextStyleFontWeight } from "pixi.js";
import { CURVE_FLOATS, EDGE_FLOATS, NODE_FLOATS, PIE_FLOATS, PIE_SLICES, Tris, curveLayer, edgeLayer, fastShape, nodeLayer, pieLayer, putColor } from "./fastdraw";
import { activationScales, anneal, type Candidate, type Choice, greedyRepair, type Item, Occupancy, particles, type Rect, rectOf } from "./labelplace";
import type { Columns, DrawingRec, EdgeRec, GlyphMark, HullRec, MessageRec, Morph, NodeRec, Overlay } from "./protocol";
import { GroupTree, OPEN_MS, OPEN_PX, FADE, eased, groupEdges, groupId, groupNodes, groupOf, zoomFade } from "./semzoom";
import { dashes, DIRECTIONAL, gradientPieces, headDepth, headPrims, linePrims, markHalf, markPoint, markPrims, type Prim, trimEnd } from "./edgestyles";

interface Anim {
  t0: number;
  m: Morph;
  nodes: Map<number, { from: NodeRec; to: NodeRec | null; fresh: boolean }>;
  edges: Map<number, { from: EdgeRec; to: EdgeRec | null; fresh: boolean }>;
  /** staged: the share of the time before the moves (removals) and where additions start */
  p0: number; p1: number;
}

const GOING = 0xe5484d, COMING = 0x30a46c;   // staged morph: removed elements redden, added ones start green
const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
/** a node's top-left part way (k) from `from` to `to`: in a straight line, or along an arc about a
 *  center moving from c[0] to c[1] (radius and angle interpolated, the short way round) */
function moveNode(n: NodeRec, from: NodeRec, to: NodeRec, k: number, c?: [[number, number], [number, number]]) {
  n.w = lerp(from.w, to.w, k); n.h = lerp(from.h, to.h, k);
  if (!c) { n.x = lerp(from.x, to.x, k); n.y = lerp(from.y, to.y, k); return; }
  const fx = from.x + from.w / 2 - c[0][0], fy = from.y + from.h / 2 - c[0][1];
  const tx = to.x + to.w / 2 - c[1][0], ty = to.y + to.h / 2 - c[1][1];
  const a0 = Math.atan2(fy, fx), da = ((((Math.atan2(ty, tx) - a0) % (2 * Math.PI)) + 3 * Math.PI) % (2 * Math.PI)) - Math.PI;
  const r = lerp(Math.hypot(fx, fy), Math.hypot(tx, ty), k), ang = a0 + da * k;
  n.x = lerp(c[0][0], c[1][0], k) + r * Math.cos(ang) - n.w / 2;
  n.y = lerp(c[0][1], c[1][1], k) + r * Math.sin(ang) - n.h / 2;
}
const span = (t: number, a: number, b: number) => (b <= a ? (t >= b ? 1 : 0) : Math.min(1, Math.max(0, (t - a) / (b - a))));

export type Hit = { kind: "n" | "e"; id: number } | null;

/** A semantic drag (declarative dragging): where the dragged node goes for a
 *  pointer position, other nodes' preview positions, a target to highlight, and
 *  what to do on drop. Candidate states are computed in the page at drag start;
 *  Python is only called once, on drop. */
export interface DragFrame {
  x: number; y: number;                         // dragged node's top-left
  others?: Map<number, [number, number]>;       // preview positions of other nodes
  ring?: { x: number; y: number; r: number; color?: number };  // highlight circle (world)
  line?: [number, number, number, number];      // rubber band (world)
  arrow?: boolean;                              // the rubber band is a directed edge: an arrowhead at its end
  arrowStart?: number;                          // and one at its start too (bidirected), backed off this far (world)
  hint?: string;
}
export interface DragBehaviour {
  move(wx: number, wy: number): DragFrame;
  drop(last: DragFrame): void;
}

export interface RendererEvents {
  hover(hit: Hit, clientX: number, clientY: number): void;
  context(hit: Hit, clientX: number, clientY: number): void;
  moved(id: number, x: number, y: number): void;
  /** at: where, in graph coordinates */
  /** mod: the modifier held, for graphevents ("alt", "ctrl" for Ctrl or Cmd, "shift" or "") */
  click(hit: Hit, shift: boolean, alt?: boolean, at?: { x: number; y: number }, mod?: string): void;
  /** the selection changed by a box or lasso gesture (add: Cmd/Ctrl held, extending it) */
  selected(ids: number[], add?: boolean): void;
  /** double-click; return true if handled (otherwise it zooms) */
  /** hull: the shape under an empty spot, if any */
  dblclick?(hit: Hit, hull?: number): boolean;
  /** any click on the graph, in graph coordinates */
  clickedAt?(x: number, y: number): void;
  /** pointer down on a node: a semantic drag behavior, or null for a plain move */
  dragBehaviour?(id: number, alt: boolean): DragBehaviour | null;
  /** Edit mode, pointer down on an edge near its end `end`: a drag that moves that end, or null */
  edgeEndDrag?(edge: number, end: number): DragBehaviour | null;
  /** nodes being dragged, as [id, x, y, ...], on every move; done on release */
  held?(pos: number[], done: boolean): void;
  /** hint text while dragging (null when done) */
  dragHint?(text: string | null): void;
  /** a node started moving under the pointer (not on a plain click): hide what hovering showed */
  dragStart?(): void;
  /** a right-click on a shape around a group (or its label) with no node or edge under it */
  hullContext?(id: number, x: number, y: number): void;
  /** a click on a shape (no node or edge under it, Select tool); return true if handled */
  hullClick?(id: number, shift: boolean): boolean;
  /** a shape's label dragged to (dx, dy) from the shape's middle */
  hullLabelMoved?(id: number, dx: number, dy: number): void;
  /** a right-click on a drawing (drawText, drawLine, ...) */
  drawingContext?(id: number, x: number, y: number): void;
  /** a drawing dragged by (dx, dy) graph units */
  drawingMoved?(id: number, dx: number, dy: number): void;
  /** the Note tool: a click (to null) or a drag from one point to another, in graph
   *  coordinates, with the node under each end (or null) */
  note?(from: [number, number], to: [number, number] | null, fromHit: Hit, toHit: Hit): void;
  /** a wheel turn over the graph; return true to take it (no zoom) */
  wheel?(ev: WheelEvent): boolean;
  /** the pointer over a closed group (zoomGroups): its name and size; null when it leaves */
  groupHover?(info: { name: string; members: number } | null, clientX: number, clientY: number): void;
  /** the zoom (relative to the whole graph fitted) changed while semantic zoom is on; null when it goes off */
  zoomed?(z: number | null): void;
}

const HIGHLIGHT = 0xff1f6b;
const SELECT = 0x1d6fe8;
const CURVE_SPACING = 12;   // graph units between parallel edges
const CURVE_SAMPLES = 16;
/** up to this many curved edges, each undirected one picks the side that crosses least (chooseCurveSides) */
const CURVE_CHOOSE_MAX = 150;
const LANE_GAP = 2;         // graph units between multiEdges("lanes") lines, beyond the widest
const MERGE_MAX = 40;       // widest a merged pair is drawn (graph units)
type MultiStyle = NonNullable<Overlay["multi"]>["style"];
/** multiEdges styles that draw (or treat) a pair's edges as one */
const MERGED_STYLES = new Set<MultiStyle>(["merge", "stripes", "badge", "ticks"]);
// Labels are BitmapText rendered at 4x and scaled down, so they stay crisp
// when zoomed in and are cheap to create in the thousands.
const DEFAULT_FONT = "Helvetica, Arial, sans-serif";
// mutable: labelFont() changes the family and weight (see setLabelFont)
const LABEL_STYLE = { fontFamily: DEFAULT_FONT, fontSize: 40, fill: 0xffffff, fontWeight: "normal" as TextStyleFontWeight };
const LABEL_SCALE = 0.25;
/** autoPlaceLabels(): at most this many movable labels, searched this many ms */
const AUTO_LABELS = 300, AUTO_MS = 300;
const THEME_BG = { light: 0xffffff, dark: 0x18181a };
// Node and edge labels draw with fonts installed by name from LABEL_STYLE. The halo is the
// same glyphs with a thick stroke, drawn underneath in the background color (installed by
// name too: a stroked style passed directly would make Pixi build a font per label). Zoomed in
// past where the glyph bitmaps would blur, labels switch to the same fonts as signed distance
// fields (sdffont.ts), sharp at any size; those draw one label at a time, so only then, and
// only the labels on screen (see sharpLabels).
const LABEL_FONT = { fontFamily: "guess-label", fontSize: 40 };
const HALO_STYLE = { fontFamily: "guess-label-halo", fontSize: 40 };
const SDF_RADIUS = 6;
/** on-screen pixels per glyph-bitmap pixel above which labels switch to SDF */
const SHARP_AT = 1.3;
let sdfLabels = false;
function installLabelFonts() {
  for (const [name, style] of [["guess-label", { ...LABEL_STYLE }],
    ["guess-label-halo", { ...LABEL_STYLE, stroke: { color: 0xffffff, width: 12, join: "round" as const } }]] as const) {
    for (const sdf of sdfLabels ? [false, true] : [false]) {
      const id = sdf ? `${name}-sdf` : name;
      BitmapFont.uninstall(id);
      BitmapFont.install({ name: id, style, chars: " ", dynamicFill: true, padding: SDF_RADIUS + 2 });
      if (sdf) makeSdf(Cache.get<BitmapFont>(`${id}-bitmap`), SDF_RADIUS);
    }
  }
}
const DIM_EDGE = 0.08, DIM_NODE = 0.15;
/** edge labels are a little smaller than node labels */
const EDGE_LABEL = 0.85;

/** Where one label is drawn; computed once per redraw (layoutLabels) and
 *  used by the display and by SVG export alike. */
export interface LabelPlacement {
  key: string; text: string;
  x: number; y: number;        // anchor point, world coordinates
  ax: number; ay: number;      // anchor (0..1) within the text block
  scale: number;               // BitmapText scale (LABEL_SCALE x labelsize)
  color: number;
  rot: number;                 // radians (edge labels along their edge)
  pill: boolean;               // a background-colored pill behind (edge labels)
  box?: boolean;               // the background is a box with small corners, not a pill (hull labels)
  frame?: number;              // the background's outline color (hull labels: the shape's color)
  halo: boolean;               // may get the outline halo (not for labels inside nodes)
  haloAlways?: boolean;        // the halo even when labelOutlines() is off (hull labels have their own setting)
  priority: number;
  w: number; h: number;        // size in world units (unrotated)
  leader?: [number, number, number, number];   // a line from the node to a label placed away from it
}

/** Positions around a node for a label of w x h: the 8 classic positions and
 *  positions sliding along each side; pref 0 is the most preferred (right,
 *  then above-right, as cartographers prefer). */
function nodeCandidates(n: { x: number; y: number; w: number; h: number }, w: number, h: number): Candidate[] {
  const gap = 2, cx = n.x + n.w / 2, cy = n.y + n.h / 2;
  const R = n.x + n.w + gap, L = n.x - gap, T = n.y - gap, B = n.y + n.h + gap;
  return [
    { x: R, y: cy, ax: 0, ay: 0.5, pref: 0 },
    { x: n.x + n.w, y: n.y, ax: 0, ay: 1, pref: 0.15 },
    { x: R, y: cy - h * 0.45, ax: 0, ay: 0.5, pref: 0.2 },
    { x: R, y: cy + h * 0.45, ax: 0, ay: 0.5, pref: 0.22 },
    { x: n.x + n.w, y: n.y + n.h, ax: 0, ay: 0, pref: 0.25 },
    { x: L, y: cy, ax: 1, ay: 0.5, pref: 0.3 },
    { x: cx, y: T, ax: 0.5, ay: 1, pref: 0.35 },
    { x: cx, y: B, ax: 0.5, ay: 0, pref: 0.4 },
    { x: L, y: cy - h * 0.45, ax: 1, ay: 0.5, pref: 0.45 },
    { x: L, y: cy + h * 0.45, ax: 1, ay: 0.5, pref: 0.47 },
    { x: cx + w * 0.3, y: T, ax: 0.5, ay: 1, pref: 0.48 },
    { x: cx - w * 0.3, y: T, ax: 0.5, ay: 1, pref: 0.5 },
    { x: cx + w * 0.3, y: B, ax: 0.5, ay: 0, pref: 0.52 },
    { x: cx - w * 0.3, y: B, ax: 0.5, ay: 0, pref: 0.54 },
    { x: n.x, y: n.y, ax: 1, ay: 1, pref: 0.55 },
    { x: n.x, y: n.y + n.h, ax: 1, ay: 0, pref: 0.6 },
  ];
}

/** Positions along an edge's polyline (the middle first), turned along it when asked. */
function edgeCandidates(p: number[], along: boolean): Candidate[] {
  const seg: number[] = [0];
  for (let i = 0; i + 3 < p.length; i += 2) seg.push(seg[seg.length - 1] + Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]));
  const total = seg[seg.length - 1] || 1;
  const at = (t: number) => {
    const d = t * total;
    let k = 1;
    while (k < seg.length - 1 && seg[k] < d) k++;
    const u = (d - seg[k - 1]) / ((seg[k] - seg[k - 1]) || 1);
    const i = (k - 1) * 2;
    const dx = p[i + 2] - p[i], dy = p[i + 3] - p[i + 1];
    let rot = 0;
    if (along) {
      rot = Math.atan2(dy, dx);
      if (rot > Math.PI / 2) rot -= Math.PI;        // keep the text upright
      else if (rot < -Math.PI / 2) rot += Math.PI;
    }
    return { x: p[i] + dx * u, y: p[i + 1] + dy * u, rot };
  };
  return [[0.5, 0], [0.4, 0.1], [0.6, 0.1], [0.3, 0.25], [0.7, 0.25]].map(([t, pref]) => ({ ...at(t), ax: 0.5, ay: 0.5, pref }));
}

/** Polygon outline of the shapes that have one (styles 11-14, and 103-164: a
 *  regular polygon with style - 100 sides, a vertex at the top), [x0, y0, ...]. */
function polyPoints(n: { x: number; y: number; w: number; h: number; s: number }): number[] | null {
  const { x, y, w, h } = n, cx = x + w / 2, cy = y + h / 2;
  if (n.s >= 103 && n.s <= 164) {
    const k = n.s - 100, out: number[] = [];
    for (let i = 0; i < k; i++) {
      const t = -Math.PI / 2 + (i * 2 * Math.PI) / k;
      out.push(cx + (w / 2) * Math.cos(t), cy + (h / 2) * Math.sin(t));
    }
    return out;
  }
  switch (n.s) {
    case 11: return [cx, y, x + w, y + h, x, y + h];                                   // triangle
    case 12: return [cx, y, x + w, cy, cx, y + h, x, cy];                               // diamond
    case 13: return [x + w * 0.25, y, x + w * 0.75, y, x + w, cy, x + w * 0.75, y + h, x + w * 0.25, y + h, x, cy];   // hexagon
    case 14: {                                                                         // octagon
      const kx = w * 0.29, ky = h * 0.29;
      return [x + kx, y, x + w - kx, y, x + w, y + ky, x + w, y + h - ky, x + w - kx, y + h, x + kx, y + h, x, y + h - ky, x, y + ky];
    }
    default: return null;
  }
}

const isRound = (s: number) => s === 2 || s === 5 || s === 9;

/** Whether (x, y) is on node n's shape, or within slop of it. */
function inShape(n: NodeRec, x: number, y: number, slop: number): boolean {
  if (x < n.x - slop || x > n.x + n.w + slop || y < n.y - slop || y > n.y + n.h + slop) return false;
  if (isRound(n.s)) {
    const dx = (x - n.x - n.w / 2) / (n.w / 2 + slop), dy = (y - n.y - n.h / 2) / (n.h / 2 + slop);
    return dx * dx + dy * dy <= 1;
  }
  const poly = polyPoints({ x: n.x - slop, y: n.y - slop, w: n.w + 2 * slop, h: n.h + 2 * slop, s: n.s });
  return !poly || pointInPolygon(x, y, poly);
}

/** The share of a node's width and height a label inside it may use, and
 *  where the text sits vertically (0.5 = middle; a triangle's is lower). */
function insideBox(s: number): [number, number, number] {
  switch (s) {
    case 2: case 5: case 9: return [0.74, 0.72, 0.5];
    case 3: case 6: case 10: return [0.88, 0.85, 0.5];
    case 11: return [0.5, 0.5, 0.64];
    case 12: return [0.56, 0.56, 0.5];
    case 13: return [0.72, 0.86, 0.5];
    case 14: return [0.8, 0.8, 0.5];
    default:
      if (s >= 103 && s <= 164) return s === 103 ? [0.5, 0.5, 0.64] : [0.66, 0.66, 0.52];
      return [0.9, 0.88, 0.5];
  }
}

/** Black or white text, whichever reads better on a fill color. */
function contrastText(fill: number) {
  const r = (fill >> 16) & 255, g = (fill >> 8) & 255, b = fill & 255;
  return 0.299 * r + 0.587 * g + 0.114 * b > 150 ? 0x1a1a1a : 0xffffff;
}

/** record fields that place an element rather than style it */
const NODE_PLACE = new Set(["x", "y"]);
const EDGE_PLACE = new Set(["b", "s", "t"]);

/** A collapse (opening false) or expand in motion; ghosts: copies of the nodes and edges leaving the graph. */
interface GroupMove { t0: number; opening: boolean; fade: boolean; c: [number, number]; members: Set<number>; meta: number; ghosts: number[]; ghostEdges: number[] }

export class Renderer {
  readonly app = new Application();
  private world = new Container();
  private backdrop = new Container();
  private hullG = new Graphics();
  private guideG = new Graphics();
  /** geographic outlines under the graph (geoLayout); redrawn when the map or theme changes */
  private mapG = new Graphics();
  private map: Overlay["map"] = null;
  private mapKey = "";
  /** densityMap(): heat as a stretched image, contours as lines; recomputed when positions change */
  private densityG = new Graphics();
  private densityHeat = Object.assign(new Sprite(), { visible: false });
  private density: Overlay["density"] = null;
  private densityKey = "";
  private densityCanvas: HTMLCanvasElement | null = null;
  private densityBox = { x: 0, y: 0, w: 0, h: 0 };
  private densityRings: { rings: [number, number][][]; c: number }[] = [];
  private fontWanted = "";
  private guideLabels = new Container();
  /** drawLine/drawRect/drawCircle under the graph; drawText above it */
  private drawG = new Graphics();
  private drawTexts = new Container();
  private drawingRecs: DrawingRec[] = [];
  /** a drawing being dragged: shown shifted by (dx, dy) until its move comes back */
  private drawingDrag: { i: number; dx: number; dy: number } | null = null;
  /** a shape's label being dragged: its middle, in graph units */
  private hullLabelDrag: { i: number; x: number; y: number } | null = null;
  /** the Note tool's arrow while it is being drawn */
  private notePreview: number[] | null = null;
  /** The drawings where they are drawn: one pinned to a node or shape (on=) follows it. */
  private get drawings(): DrawingRec[] {
    const out: DrawingRec[] = [];
    for (const d of this.drawingRecs) {
      let ox = 0, oy = 0;
      if (d.on) {
        const c = this.anchorCentre(d.on);
        if (!c) continue;            // its node or shape is hidden or gone
        [ox, oy] = c;
      }
      if (this.drawingDrag?.i === d.i) { ox += this.drawingDrag.dx; oy += this.drawingDrag.dy; }
      out.push(ox || oy ? shiftDrawing(d, ox, oy) : d);
    }
    return out;
  }
  private anchorCentre(on: ["n" | "e" | "h", number]): [number, number] | null {
    // an edge: the middle of its ends (shortcut: of the straight line, not of a curve's arc)
    const e = on[0] === "e" ? this.edges.get(on[1]) : undefined;
    if (on[0] === "e" && (!e || !e.v)) return null;
    const ids = e ? [e.s, e.t] : on[0] === "n" ? [on[1]] : this.hulls.find((h) => h.i === on[1])?.nodes ?? [];
    let x = 0, y = 0, k = 0;
    for (const id of ids) {
      const n = this.nodes.get(id);
      if (n?.v) { x += n.x + n.w / 2; y += n.y + n.h / 2; k++; }
    }
    return k ? [x / k, y / k] : null;
  }
  private guides: NonNullable<Overlay["guides"]> = [];
  private guidesNote = "";
  private imageLayer = new Container();
  /** NodeTrix member names beside each matrix node, kept per node until its members change */
  private matrixTexts = new Container();
  private matrixBoxes = new Map<number, { key: string; box: Container }>();
  private edgeG = new Graphics();
  /** edges drawn as moving dashes ("flow"), redrawn on their own layer each frame */
  private flowG = new Graphics();
  private flowEdges: [EdgeRec, NodeRec, NodeRec, number, number][] = [];
  private flowAt = 0;
  /** messages (sendMessage): dots moving along edges, on their own layer above the nodes */
  private msgG = new Graphics();
  private messages: MessageRec[] = [];
  /** the messages' clock, in seconds: t now, end when the last arrives; at: the frame it last moved */
  readonly msgClock = { t: 0, end: 0, playing: false, speed: 1, loop: false, at: 0 };
  /** told whenever the clock moves or its settings change (the message bar) */
  onMessageClock: (() => void) | null = null;
  private reducedMotion = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  private nodeG = new Graphics();
  /** plain nodes and straight edges, drawn by the GPU (fastdraw.ts); the Graphics layers keep the rest */
  private fastNodes = nodeLayer();
  private fastEdges = edgeLayer();
  private fastCurves = curveLayer();
  private fastPies = pieLayer();
  /** everything else the GPU draws as triangles: styled edges, flow edges, polygon and pie nodes */
  private edgeTris = new Tris();
  private flowTris = new Tris();
  private nodeTris = new Tris();
  private fast = false;
  // a render group each: the overlay redrawn as the view moves doesn't make Pixi re-pack thousands of labels
  private labels = new Container({ isRenderGroup: true });
  private labelPool = new Map<string, BitmapText>();
  private halos = new Container({ isRenderGroup: true });
  private haloPool = new Map<string, BitmapText>();
  private labelPriority = new Map<string, number>();
  private labelOutline = false;
  private labelCull = false;
  /** edge labels turned along their edges (edgeLabelsAlong) */
  private labelAlong = false;
  /** background pills behind edge labels, by label key */
  private pills = new Container();
  private pillPool = new Map<string, Graphics>();
  /** the current label layout (also used by SVG export) */
  private placements: LabelPlacement[] = [];
  /** text -> [width, height] at scale 1 (multi-line aware) */
  private measureCache = new Map<string, [number, number]>();
  /** "candidates" (greedy with repair) or "particles" for outside and edge labels */
  private labelMethod: "candidates" | "particles" = "candidates";
  /** candidate index per label key, from optimizeLabels() */
  private optimized = new Map<string, number>();
  /** autoPlaceLabels(): "right" labels move too, placed by a short optimizeLabels() once things settle */
  private labelAuto = true;
  private autoTimer = 0;
  /** the movable labels' keys, node boxes and sizes: last laid out, and when last optimized */
  private labelSig = "";
  private autoSig = "";
  private movable = new Set<string>();
  private movableItems: Item[] = [];
  private leaderG = new Graphics();
  /** labels keep their size on screen; each appears from its activation scale */
  private constantSize = false;
  /** constantLabelSize(size=): screen label size relative to the normal 10px */
  private constantScale = 1;
  /** how directed edges show direction by default (directedEdges()): Holten & van Wijk (CHI 2009) found a
   * tapered edge, wide at the source and narrow at the target, read best, and arrowheads worst */
  private directedStyle: "taper" | "fade" | "arrow" = "taper";
  /** lombardiEdges(live=true): dragging nodes refits the arcs of their edges (refitArcs) */
  private lombardi = false;
  /** arcs refit since the last takeArcs(): edge id -> k (radians) */
  private arcEdits = new Map<number, number>();
  private activation = new Map<string, number>();
  private sizedFor = 0;
  private probe: BitmapText | null = null;
  private cullScale = 0;
  /** hideOverlappingLabels(by=): node label priority overrides; padding: pixels kept free around labels */
  private cullBy: Map<string, number> | null = null;
  private cullPad = 0;
  private cullKey = "";
  /** selected nodes (box, lasso, shift-click, select()) */
  readonly selection = new Set<number>();
  /** selected edges (Edit mode): kept apart from the node selection, which much of the app reads */
  readonly edgeSelection = new Set<number>();
  /** selected shapes (hulls), in Edit mode */
  readonly hullSelection = new Set<number>();
  /** Edit mode: a box or lasso also selects the edges with both ends inside */
  selectEdges = false;
  /** box / lasso being drawn, in world coordinates */
  private marquee: { mode: "box" | "lasso"; pts: number[] } | null = null;
  /** a tool that selects by dragging (Cluster): a plain drag on the background
   *  draws this instead of panning; hold Space to pan */
  dragSelects: "box" | "lasso" | null = null;
  private spaceDown = false;
  /** display background set from Python (null: the theme's) */
  private userBg: number | null = null;
  private dark = false;
  /** the background (the theme's or the user's) is dark: default hull fills are stronger */
  private bgDark = false;
  private borderWidth = 0.75;
  /** default label color: dark on light backgrounds, light on dark ones */
  private labelColor = 0x222222;
  /** a clicked node whose neighborhood stays bright while the rest dims */
  private focus: { id: number; k: number; nodes: Set<number>; edges: Set<number> } | null = null;
  /** selectionStyle(): the selection's outline, and how much the rest fades (dim 1 = not at all) */
  private selStyle = { color: SELECT, width: 2, dim: 1, hideLabels: false };
  /** hoverStyle(): the highlight's color and outline width (px), the rest's opacity while
   *  something is highlighted, and whether a node's neighbors stay bright with it */
  private hoverStyle = { color: HIGHLIGHT, width: 2.5, dim: 1, neighbors: true };
  /** highlightOnly(): what stays bright, and the opacity of the rest */
  private emph: { nodes: Set<number>; edges: Set<number>; dim: number; v: number } | null = null;
  /** hovering a highlightOnly row: a preview drawn instead of emph until the pointer leaves */
  private emphPreview: { nodes: Set<number>; edges: Set<number>; dim: number } | null = null;
  /** what stays bright while dimming for a highlight (the highlight, plus neighbors) */
  private hlKeep: { nodes: Set<number>; edges: Set<number> } | null = null;
  /** node id → incident edge ids, for the focus BFS; null after the edges change */
  private adj: Map<number, number[]> | null = null;
  private overlay = new Graphics();

  nodes = new Map<number, NodeRec>();
  edges = new Map<number, EdgeRec>();
  private order: number[] = [];          // node draw order (edges: this.edges' insertion order)
  /** raiseChanged(): a node or edge whose appearance changes moves to the top */
  private raiseChanged = true;
  private dirty = true;
  /** render on demand: only frames where something changed are drawn */
  private needsRender = true;
  private labelsDirty = true;
  private hl = { nodes: new Set<number>(), edges: new Set<number>(), hulls: new Set<number>() };
  private tween: { from: number[]; to: number[]; t0: number; ms: number } | null = null;
  /** Changes held back while the camera moves: a morph waits for the move to finish (a layout's
   *  fit, then a morph in the same cell), and what comes after it waits behind it, in order. */
  private held: { morph: boolean; run: () => void }[] = [];
  private draining = false;
  private drainHeld() {
    this.draining = true;
    try {
      while (this.held.length && !(this.held[0].morph && this.tween)) this.held.shift()!.run();
    } finally {
      this.draining = false;
    }
  }
  // the last center() request, so a panel or chart that opens just after it
  // (and shrinks the graph area) doesn't leave the graph cut off
  private fitted: { nodes: number[]; edges: number[]; at: number } | null = null;
  /** nodes under the pointer in a drag: position patches (a running layout) leave them alone */
  private holding = new Set<number>();
  /** Esc: drop the pointer drag in progress, putting back what it moved; false when there was none */
  cancelDrag: () => boolean = () => false;
  private hulls: HullRec[] = [];
  /** semantic zoom (semzoom.ts): zoomGroups() and the stand-in nodes and edges drawn for its closed groups */
  private zgTree: GroupTree | null = null;
  private zn = new Map<number, NodeRec>();
  private ze = new Map<number, EdgeRec>();
  private zgEdgesDirty = true;
  /** groups opening or closing now: their members spread out from (or gather into) the group */
  private zgAnim = new Map<number, { t0: number; opening: boolean }>();
  /** collapse / expand: members gathering into or spreading out of a group node, and copies of what's
   *  leaving the graph (ghosts), drawn until the motion ends */
  private moves: GroupMove[] = [];
  private ghostN = new Map<number, NodeRec>();
  /** each zoom group's members' extent (the longer side of their box), for opening it in time */
  private zgExtent: number[] = [];
  private ghostE = new Map<number, EdgeRec>();
  /** the zoom limits (minzoom, maxzoom) of elements, and whether any label has one (labelzoom) */
  private zoomLimits: number[] = [];
  private hasLabelZoom = false;
  private zoomDrawnAt = 0;
  /** the scale at which the whole graph fits (0: to compute) */
  private homeS = 0;
  private arrowLen: number | null = null;
  private arrowWidth: number | null = null;
  /** Gephi-style curvature for all edges (0 = straight) */
  curvature = 0;
  /** where edge colors come from (Gephi's preview edge color modes) */
  private edgeColorMode: "original" | "source" | "target" | "mixed" = "original";
  private textures = new Map<string, Texture>();
  /** node images by key, for the SVG export */
  private imageUrls = new Map<string, string>();
  private bgKey = "";
  private bgRect: [number, number, number, number] | null = null;
  private anim: Anim | null = null;
  /** perpendicular offset (in multiples of CURVE_SPACING) for parallel edges */
  private curveOffset = new Map<number, number>();
  private curvesDirty = true;
  /** undirected curved edges drawn bowing the other way (chooseCurveSides) */
  private curveFlip = new Map<number, boolean>();
  /** multiEdges() settings (null: the default fan) */
  private multi: Overlay["multi"] = null;
  /** for each edge in a pair with several visible edges: the pair's members, ordered (lanes, stripes, ticks) */
  private pairOf = new Map<number, number[]>();
  /** an edge's place in its pair's ordered members */
  private slot = new Map<number, number>();
  /** members a merged pair's first edge draws for them */
  private mergedAway = new Set<number>();
  /** k-th self-loop on its node (loops nest instead of overlapping) */
  private loopIndex = new Map<number, number>();
  /** merged pairs opened into a fan: by click, and the one under the pointer (expand="hover") */
  private expanded = new Set<string>();
  private hoverOpen: string | null = null;
  private badgeG = new Graphics();
  /** collapsed groups drawn as hulls: over the edges, under every node */
  private groupShapeG = new Graphics();
  private badgeTexts = new Container();
  private badgePool = new Map<number, BitmapText>();
  /** double-click zooms to the element under the pointer (vf.defaultNodeZooming) */
  zoomOnDoubleClick = true;
  /** double-click on an edge zooms to it (vf.defaultEdgeZooming) */
  zoomEdgesOnDoubleClick = true;

  constructor(private host: HTMLElement, private events: RendererEvents) {}

  async init() {
    await this.app.init({
      resizeTo: this.host,
      background: 0xffffff,
      antialias: true,
      autoDensity: true,
      resolution: window.devicePixelRatio || 1,
    });
    this.host.appendChild(this.app.canvas);
    this.fast = this.app.renderer.type === RendererType.WEBGL;     // the shaders are GLSL only
    sdfLabels = this.fast;                                          // the canvas renderer has no SDF shader
    installLabelFonts();
    if (sdfLabels) this.sdfPipe();
    // the host also changes size when the console divider is dragged, not just with the window
    new ResizeObserver(() => {
      this.app.queueResize();
      this.needsRender = true;
      const f = this.fitted;
      if (f && performance.now() - f.at < 2000) {
        requestAnimationFrame(() => {
          if (this.fitted !== f) return;           // the user has moved the camera since
          this.app.resize();
          this.center(f.nodes, f.edges, !!this.tween);
          this.fitted = f;                          // keep the original time window
        });
      }
    }).observe(this.host);
    // draw only when something changed (idle graphs cost nothing)
    this.app.ticker.remove(this.app.render, this.app);
    this.world.addChild(this.backdrop, this.mapG, this.densityHeat, this.densityG, this.guideG, this.guideLabels, this.hullG, this.drawG, this.fastEdges.mesh, this.fastCurves.mesh, ...this.edgeTris.meshes, this.edgeG, ...this.flowTris.meshes, this.flowG, this.badgeG, this.badgeTexts, this.groupShapeG, this.fastNodes.mesh, this.fastPies.mesh, ...this.nodeTris.meshes, this.nodeG, this.matrixTexts, this.msgG, this.imageLayer, this.leaderG, this.pills, this.halos, this.labels, this.drawTexts, this.overlay);
    this.app.stage.addChild(this.world);
    this.app.ticker.add(() => this.frame());
    this.bindInput();
  }

  // ---- model updates ----------------------------------------------------
  // ---- previewing a saved state's layout (hovering a bestLayout row) -------------
  /** where nodes were and the camera, while a preview shows other positions */
  private previewFrom: { pos: Map<number, [number, number]>; view: number[] } | null = null;
  private static readonly PREVIEW: Morph = { duration: 400, nodeAppearAfter: 0, nodeDisappearBy: 0, edgeAppearAfter: 0, edgeDisappearBy: 0 };

  /** Animate nodes to `pos` ([id, x, y, ...]) and fit them, on the display only;
   *  preview(null) animates back to where they were. */
  previewLayout(pos: number[] | null) {
    if (!pos && !this.previewFrom) return;    // nothing previewed: leave a running morph alone
    this.finishAnim();
    if (pos) {
      if (!this.previewFrom) {
        this.previewFrom = { pos: new Map([...this.nodes.values()].map((n) => [n.i, [n.x, n.y]])), view: this.getView() };
      }
      const recs: NodeRec[] = [];
      for (let k = 0; k < pos.length; k += 3) {
        const n = this.nodes.get(pos[k]);
        if (n) recs.push({ ...n, x: pos[k + 1], y: pos[k + 2] });
      }
      this.startAnim(recs, [], [], [], Renderer.PREVIEW);
      this.center();
    } else if (this.previewFrom) {
      const { pos: back } = this.previewFrom;
      this.previewFrom = null;
      const recs: NodeRec[] = [];
      for (const [id, [x, y]] of back) {
        const n = this.nodes.get(id);
        if (n) recs.push({ ...n, x, y });
      }
      this.startAnim(recs, [], [], [], Renderer.PREVIEW);
      this.center();                          // back to the current layout, fitted
    }
  }

  /** Pictures of the graph with the nodes at each of `layouts` ([id, x, y, ...]),
   *  fitted, as the display draws them, at most `width` px wide; the display goes
   *  back to where it was afterward. */
  async snapshots(layouts: number[][], width = 480): Promise<string[]> {
    await this.settled(5000);                  // a camera move still running would be restored half-way
    this.finishAnim();
    const back = new Map([...this.nodes.values()].map((n) => [n.i, [n.x, n.y] as [number, number]]));
    const view = this.getView();
    const place = (at: (id: number) => [number, number] | undefined) => {
      const recs: NodeRec[] = [];
      for (const n of this.nodes.values()) {
        const p = at(n.i);
        if (p) recs.push({ ...n, x: p[0], y: p[1] });
      }
      this.startAnim(recs, [], [], [], Renderer.PREVIEW);
      this.finishAnim();                       // at once: no tween
    };
    const out: string[] = [];
    try {
      for (const pos of layouts) {
        const at = new Map<number, [number, number]>();
        for (let k = 0; k < pos.length; k += 3) at.set(pos[k], [pos[k + 1], pos[k + 2]]);
        place((id) => at.get(id));
        this.center([], [], false);
        await this.settled(3000);
        const url = await this.exportImage("png");
        const img = new Image();
        img.src = url;
        await img.decode();
        const k = Math.min(1, width / img.width);
        const c = document.createElement("canvas");
        c.width = Math.round(img.width * k);
        c.height = Math.round(img.height * k);
        c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
        out.push(c.toDataURL("image/png"));
      }
    } finally {
      place((id) => back.get(id));
      this.setView(view, 0);
    }
    return out;
  }

  /** Keep what the preview shows (the state is being loaded for real). */
  keepPreview() {
    this.previewFrom = null;
  }

  /** Real changes arrived during a preview: put the nodes back first, at once. */
  private dropPreview() {
    if (!this.previewFrom) return;
    this.finishAnim();
    for (const [id, [x, y]] of this.previewFrom.pos) {
      const n = this.nodes.get(id);
      if (n) { n.x = x; n.y = y; }
    }
    this.setView(this.previewFrom.view, 0);
    this.previewFrom = null;
  }

  /** GUESS's classic default colors (pale cyan nodes, pale yellow edges) suit a dark
   *  background; on a light one they are drawn in darker versions, swapped back for a dark one.
   *  shortcut: matches the color, not "is the default", so a node set to exactly that color swaps too */
  private themeDefaults(nodes: Iterable<NodeRec>, edges: Iterable<EdgeRec>) {
    const [nf, nt, ef, et] = this.bgDark ? [0x2b8cbe, 0x9ceefd, 0xb8860b, 0xfcd870] : [0x9ceefd, 0x2b8cbe, 0xfcd870, 0xb8860b];
    for (const n of nodes) if (n.c === nf) n.c = nt;
    for (const e of edges) if (e.c === ef) e.c = et;
  }

  setScene(nodes: NodeRec[], edges: EdgeRec[]) {
    this.held = [];                  // a whole new scene: what was held back no longer applies
    this.themeDefaults(nodes, edges);
    this.previewFrom = null;
    this.optimized.clear();          // a new graph: optimizeLabels() positions no longer apply
    this.anim = null;
    this.nodes = new Map(nodes.map((n) => [n.i, n]));
    this.edges = new Map(edges.map((e) => [e.i, e]));
    this.adj = null;
    this.order = nodes.map((n) => n.i);
    this.hl = { nodes: new Set(), edges: new Set(), hulls: new Set() };
    this.selection.clear();
    this.curvesDirty = true;
    this.zgEdgesDirty = true;
    this.invalidate(true);
  }

  applyPatch(nodes: NodeRec[], edges: EdgeRec[], removedNodes: number[], removedEdges: number[], morph?: Morph, pos?: number[],
             ncols?: Columns, ecols?: Columns) {
    const morphing = !!morph && morph.duration > 0;
    if (!this.draining && (this.held.length || (morphing && this.tween))) {
      this.held.push({ morph: morphing, run: () => this.applyPatch(nodes, edges, removedNodes, removedEdges, morph, pos, ncols, ecols) });
      return;
    }
    this.dropPreview();
    this.previewBends(null);                // real changes: a hovered row's bends and highlight go first
    this.emphPreview = null;
    this.finishAnim();
    this.adj = null;
    this.zgEdgesDirty = true;
    // column changes become whole records (copies of the current ones), so the rest is as before
    if (ncols) nodes = nodes.concat(fromColumns(ncols, this.nodes));
    if (ecols) edges = edges.concat(fromColumns(ecols, this.edges));
    this.themeDefaults(nodes, edges);
    if (pos?.length) {
      if (morph && morph.duration > 0) {
        // fold position-only changes into full records so they animate too
        const extra: NodeRec[] = [];
        for (let k = 0; k < pos.length; k += 3) {
          const n = this.nodes.get(pos[k]);
          if (n) extra.push({ ...n, x: pos[k + 1], y: pos[k + 2] });
        }
        nodes = nodes.concat(extra);
      }
    }
    if (this.raiseChanged) this.raise(nodes, edges);
    if (morph && morph.duration > 0) {
      this.startAnim(nodes, edges, removedNodes, removedEdges, morph);
      return;
    }
    for (const id of removedEdges) this.edges.delete(id);
    // new edges, or edges shown or hidden: parallel-edge curves count only visible edges
    if (removedEdges.length || edges.some((e) => !this.edges.has(e.i) || this.edges.get(e.i)!.v !== e.v)) this.curvesDirty = true;
    if (removedNodes.length) {
      const gone = new Set(removedNodes);
      for (const id of removedNodes) this.nodes.delete(id);
      this.order = this.order.filter((id) => !gone.has(id));
    }
    for (const n of nodes) {
      if (!this.nodes.has(n.i)) this.order.push(n.i);
      this.nodes.set(n.i, n);
    }
    for (const e of edges) this.edges.set(e.i, e);
    // positions last: a node changed in columns (recolored) and moved in the same patch keeps both
    for (let k = 0; k < (pos?.length ?? 0); k += 3) {
      const n = this.nodes.get(pos![k]);
      if (n && !this.holding.has(n.i)) { n.x = pos![k + 1]; n.y = pos![k + 2]; }
    }
    this.invalidate(true);
  }

  /** Move the nodes and edges whose appearance changes in this patch to the top of
   *  the drawing order, keeping their order among themselves (so coloring
   *  everything changes nothing). Moves alone (x, y, bends) don't count. */
  private raise(nodes: NodeRec[], edges: EdgeRec[]) {
    const differs = (a: object, b: object, skip: Set<string>) => {
      const ka = Object.keys(a).filter((k) => !skip.has(k)), kb = Object.keys(b).filter((k) => !skip.has(k));
      if (ka.length !== kb.length) return true;
      return ka.some((k) => JSON.stringify((a as any)[k]) !== JSON.stringify((b as any)[k]));
    };
    const up = new Set<number>();
    for (const n of nodes) {
      const cur = this.nodes.get(n.i);
      if (cur && differs(cur, n, NODE_PLACE)) up.add(n.i);
    }
    if (up.size && up.size < this.order.length) {
      this.order = [...this.order.filter((id) => !up.has(id)), ...this.order.filter((id) => up.has(id))];
      this.dirty = true;
    }
    const upE = edges.filter((e) => {
      const cur = this.edges.get(e.i);
      return cur && differs(cur, e, EDGE_PLACE);
    }).map((e) => e.i);
    if (upE.length && upE.length < this.edges.size) {
      const set = new Set(upE);
      const moved = [...this.edges.values()].filter((e) => set.has(e.i));
      for (const e of moved) {
        this.edges.delete(e.i);
        this.edges.set(e.i, e);
      }
      this.dirty = true;
    }
  }

  // ---- morph animation (ls with tweening) ---------------------------------------
  private startAnim(nodes: NodeRec[], edges: EdgeRec[], removedNodes: number[], removedEdges: number[], m: Morph) {
    const a: Anim = { t0: performance.now(), m, nodes: new Map(), edges: new Map(), p0: 0, p1: 1 };
    for (const id of removedNodes) {
      const cur = this.nodes.get(id);
      if (cur) a.nodes.set(id, { from: { ...cur }, to: null, fresh: false });
    }
    for (const id of removedEdges) {
      const cur = this.edges.get(id);
      if (cur) a.edges.set(id, { from: { ...cur }, to: null, fresh: false });
    }
    for (const n of nodes) {
      const cur = this.nodes.get(n.i);
      if (!cur) {
        this.order.push(n.i);
        this.nodes.set(n.i, { ...n, a: 0 });
      }
      a.nodes.set(n.i, { from: cur ? { ...cur } : { ...n, a: 0 }, to: n, fresh: !cur });
    }
    for (const e of edges) {
      const cur = this.edges.get(e.i);
      if (!cur) this.edges.set(e.i, { ...e, a: 0 });
      a.edges.set(e.i, { from: cur ? { ...cur } : { ...e, a: 0 }, to: e, fresh: !cur });
    }
    if (m.staged) {
      const going = (x: { from: { v: boolean }; to: { v: boolean } | null }) => !x.to || (x.from.v && !x.to.v);
      const coming = (x: { from: { v: boolean }; to: { v: boolean } | null; fresh: boolean }) => !!x.to && (x.fresh || (!x.from.v && x.to.v));
      const all = [...a.nodes.values(), ...a.edges.values()];
      a.p0 = all.some(going) ? 0.25 : 0;
      a.p1 = all.some(coming) ? 0.75 : 1;
    }
    this.anim = a;
  }

  private stepAnim(now: number) {
    const a = this.anim!;
    const t = Math.min(1, (now - a.t0) / a.m.duration);
    if (a.m.staged) return this.stepStaged(a, t);
    const k = ease(t);
    for (const [id, { from, to, fresh }] of a.nodes) {
      const n = this.nodes.get(id);
      if (!n) continue;
      if (!to) {
        n.a = from.a * fade(t, 0, a.m.nodeDisappearBy);
      } else {
        moveNode(n, from, to, k, a.m.polar);
        n.c = a.m.colorStep ? (k < 0.5 ? from.c : to.c) : lerpColor(from.c, to.c, k);
        n.v = from.v || to.v;
        // coming (or shown) late in the animation, going (or hidden) early: a staged transition
        n.a = fresh || (!from.v && to.v) ? to.a * (1 - fade(t, a.m.nodeAppearAfter, 1))
          : from.v && !to.v ? from.a * fade(t, 0, a.m.nodeDisappearBy) : lerp(from.a, to.a, k);
      }
    }
    for (const [id, { from, to, fresh }] of a.edges) {
      const e = this.edges.get(id);
      if (!e) continue;
      if (!to) {
        e.a = from.a * fade(t, 0, a.m.edgeDisappearBy);
      } else {
        e.w = lerp(from.w, to.w, k);
        e.c = lerpColor(from.c, to.c, k);
        e.v = from.v || to.v;
        e.a = fresh || (!from.v && to.v) ? to.a * (1 - fade(t, a.m.edgeAppearAfter, 1))
          : from.v && !to.v ? from.a * fade(t, 0, a.m.edgeDisappearBy) : lerp(from.a, to.a, k);
      }
    }
    this.invalidate(true);
    if (t >= 1) this.finishAnim();
  }

  /** A staged morph: going (0..p0), moving (p0..p1), coming (p1..1). */
  private stepStaged(a: Anim, t: number) {
    const k = ease(span(t, a.p0, a.p1));
    const out = span(t, 0, a.p0), inn = span(t, a.p1, 1);
    const gone = (c: number, alpha: number) => ({ c: lerpColor(c, GOING, Math.min(1, 3 * out)), a: alpha * (1 - out) });
    const come = (c: number, alpha: number) => ({ c: lerpColor(COMING, c, inn * inn), a: alpha * inn });
    for (const [id, { from, to, fresh }] of a.nodes) {
      const n = this.nodes.get(id);
      if (!n) continue;
      if (!to || (from.v && !to.v)) {
        ({ c: n.c, a: n.a } = gone(from.c, from.a));
        if (to) n.v = true;
      } else {
        moveNode(n, from, to, k, a.m.polar);
        n.v = from.v || to.v;
        if (fresh || (!from.v && to.v)) ({ c: n.c, a: n.a } = come(to.c, to.a));
        else { n.c = a.m.colorStep ? (k < 0.5 ? from.c : to.c) : lerpColor(from.c, to.c, k); n.a = lerp(from.a, to.a, k); }
      }
    }
    for (const [id, { from, to, fresh }] of a.edges) {
      const e = this.edges.get(id);
      if (!e) continue;
      if (!to || (from.v && !to.v)) {
        ({ c: e.c, a: e.a } = gone(from.c, from.a));
        if (to) e.v = true;
      } else {
        e.w = lerp(from.w, to.w, k);
        e.v = from.v || to.v;
        if (fresh || (!from.v && to.v)) ({ c: e.c, a: e.a } = come(to.c, to.a));
        else { e.c = lerpColor(from.c, to.c, k); e.a = lerp(from.a, to.a, k); }
      }
    }
    this.invalidate(true);
    if (t >= 1) this.finishAnim();
  }

  private finishAnim() {
    const a = this.anim;
    if (!a) return;
    this.anim = null;
    this.adj = null;
    for (const [id, { to }] of a.nodes) {
      if (to) this.nodes.set(id, to);
      else this.nodes.delete(id);
    }
    for (const [id, { to }] of a.edges) {
      if (to) this.edges.set(id, to);
      else this.edges.delete(id);
    }
    this.order = this.order.filter((id) => this.nodes.has(id));
    this.invalidate(true);
  }

  setOverlay(ov: Overlay) {
    this.userBg = ov.background;
    this.guides = ov.guides ?? [];
    this.guidesNote = ov.guidesNote ?? "";
    this.drawingRecs = ov.drawings ?? [];
    this.drawingDrag = null;
    this.hullLabelDrag = null;
    this.setMessages(ov.messages ?? []);
    this.map = ov.map ?? null;
    const dens = ov.density ?? null;
    if (JSON.stringify(dens) !== JSON.stringify(this.density)) {
      this.density = dens;
      this.densityKey = "";
    }
    this.setLabelFont(ov.labels?.font || DEFAULT_FONT, ov.labels?.weight || "normal");
    this.borderWidth = ov.borderWidth ?? 0.75;
    this.applyBackground();
    const hullsChanged = JSON.stringify(ov.hulls) !== JSON.stringify(this.hulls);
    if (hullsChanged) this.labelsDirty = true;   // their labels move with them
    this.hulls = ov.hulls;
    // shapes made in the same cell as center() arrive after it: fit them (and their labels) too,
    // unless the camera has been moved since
    const f = this.fitted;
    if (hullsChanged && f && !f.nodes.length && !f.edges.length && performance.now() - f.at < 2000) {
      requestAnimationFrame(() => {
        if (this.fitted !== f) return;
        this.center([], [], !!this.tween);
        this.fitted = f;
      });
    }
    this.arrowLen = ov.arrow.length;
    this.arrowWidth = ov.arrow.width;
    this.curvature = ov.curvature ?? 0;
    const multi = ov.multi ?? null;
    if (JSON.stringify(multi) !== JSON.stringify(this.multi)) {
      if ((multi?.style ?? "fan") !== (this.multi?.style ?? "fan")) this.expanded.clear();
      this.multi = multi;
      this.curvesDirty = true;
      this.labelsDirty = true;
    }
    const zg = ov.zoomGroups?.groups.length ? ov.zoomGroups : null;
    if (JSON.stringify(zg) !== JSON.stringify(this.zgTree?.zg ?? null)) {
      this.zgTree = zg ? new GroupTree(zg) : null;
      this.zn.clear();
      this.ze.clear();
      this.zgEdgesDirty = true;
      this.zoomDrawnAt = 0;
      this.labelsDirty = true;
    }
    this.directedStyle = ov.directedStyle ?? "taper";
    this.lombardi = !!ov.lombardi;
    this.edgeColorMode = ov.edgeColor ?? "original";
    this.raiseChanged = ov.raiseChanged ?? true;
    const ss = { color: ov.selStyle?.color ?? SELECT, width: ov.selStyle?.width ?? 2, dim: ov.selStyle?.dim ?? 1,
                 hideLabels: !!ov.selStyle?.hideLabels };
    if (JSON.stringify(ss) !== JSON.stringify(this.selStyle)) {
      this.selStyle = ss;
      this.labelsDirty = true;
    }
    const hs = { color: ov.hoverStyle?.color ?? HIGHLIGHT, width: ov.hoverStyle?.width ?? 2.5,
                 dim: ov.hoverStyle?.dim ?? 1, neighbors: ov.hoverStyle?.neighbors ?? true };
    if (JSON.stringify(hs) !== JSON.stringify(this.hoverStyle)) {
      this.hoverStyle = hs;
      this.updateHlKeep();
    }
    const em = ov.emphasis ?? null;
    if ((em?.v ?? null) !== (this.emph?.v ?? null)) {
      this.emph = em && { nodes: new Set(em.nodes), edges: new Set(em.edges), dim: em.dim, v: em.v };
      this.invalidate();
      this.labelsDirty = true;
    }
    const outline = !!ov.labels?.outline, cull = !!ov.labels?.cull, along = !!ov.labels?.along;
    const auto = ov.labels?.auto ?? true;
    if (auto !== this.labelAuto) {
      this.labelAuto = auto;
      this.labelsDirty = true;
    }
    const by = ov.labels?.by ?? null, pad = ov.labels?.padding ?? 0;
    const ck = `${pad}:${by ? by.join(",") : ""}`;
    if (ck !== this.cullKey) {
      this.cullKey = ck;
      this.cullPad = pad;
      this.cullBy = null;
      if (by) {
        this.cullBy = new Map();
        for (let i = 0; i + 1 < by.length; i += 2) this.cullBy.set(`n${by[i]}`, by[i + 1]);
      }
      this.labelsDirty = true;
    }
    const method = ov.labels?.placement === "particles" ? "particles" : "candidates";
    const constant = !!ov.labels?.screen;
    const cscale = (ov.labels?.screenSize ?? 10) / 10;
    if (cscale !== this.constantScale) {
      this.constantScale = cscale;
      this.labelsDirty = true;
    }
    if (method !== this.labelMethod) this.optimized.clear();      // a new method replaces optimizeLabels()
    if (outline !== this.labelOutline || cull !== this.labelCull || along !== this.labelAlong
        || method !== this.labelMethod || constant !== this.constantSize) {
      this.labelOutline = outline;
      this.labelCull = cull;
      this.labelAlong = along;
      this.labelMethod = method;
      this.constantSize = constant;
      this.labelsDirty = true;
    }
    const key = ov.image ? `${ov.image.url.length}:${ov.image.url.slice(-64)}:${ov.image.x}:${ov.image.y}` : "";
    if (key !== this.bgKey) {
      this.bgKey = key;
      for (const c of this.backdrop.removeChildren()) c.destroy();
      this.bgRect = null;
      if (ov.image) {
        const { url, x, y } = ov.image;
        loadTexture(url).then((tex) => {
          if (this.bgKey !== key) return;
          const sp = new Sprite(tex);
          sp.position.set(x, y);
          this.backdrop.addChild(sp);
          this.bgRect = [x, y, x + tex.width, y + tex.height];
          // the image arrives after a center() that fitted everything: fit again, with it
          const f = this.fitted;
          if (f && !f.nodes.length && !f.edges.length && performance.now() - f.at < 3000) this.center([], [], false);
          this.needsRender = true;
        }).catch((e) => console.warn("background image failed", e));
      }
    }
    this.invalidate();
  }

  /** Register an image (by key) for nodes with style 7. */
  addImage(key: string, url: string) {
    this.imageUrls.set(key, url);
    loadTexture(url).then((tex) => {
      this.textures.set(key, tex);
      this.invalidate();
    }).catch((e) => console.warn("image failed", key, e));
  }

  private invalidate(labels = false) {
    this.dirty = true;
    this.needsRender = true;
    if (labels) this.labelsDirty = true;
  }

  get isDark() {
    return this.dark;
  }

  /** The display background set with setDisplayBackground, as #rrggbb (null: the theme's). */
  get background(): string | null {
    return this.userBg === null ? null : `#${this.userBg.toString(16).padStart(6, "0")}`;
  }

  setTheme(dark: boolean) {
    this.dark = dark;
    this.applyBackground();
  }

  /** The display's background color now (the user's, or the theme's). */
  bgColor(): number {
    return this.userBg ?? (this.dark ? THEME_BG.dark : THEME_BG.light);
  }

  private applyBackground() {
    const bg = this.bgColor();
    this.app.renderer.background.color = bg;
    const lum = 0.2126 * ((bg >> 16) & 255) + 0.7152 * ((bg >> 8) & 255) + 0.0722 * (bg & 255);
    this.labelColor = lum < 128 ? 0xe6e5e1 : 0x222222;
    this.bgDark = lum < 128;
    this.themeDefaults(this.nodes.values(), this.edges.values());
    for (const h of this.haloPool.values()) h.tint = bg;
    this.invalidate(true);
  }

  // ---- messages ---------------------------------------------------------------
  /** New messages start playing from when the first of them leaves (unless already playing
   *  others: then they follow on, as a simulation sending a step at a time expects). */
  private setMessages(list: MessageRec[]) {
    const known = new Set(this.messages.map((m) => m.i));
    const fresh = list.filter((m) => !known.has(m.i));
    this.messages = list;
    const c = this.msgClock;
    c.end = list.reduce((e, m) => Math.max(e, m.t + m.d * m.e.length), 0);
    // a new batch (nothing earlier left, e.g. clearMessages() then send) restarts even while playing
    if (fresh.length && (!c.playing || fresh.length === list.length)) {
      c.t = Math.min(...fresh.map((m) => m.t));
      this.playMessages();
    } else {
      c.t = Math.min(c.t, c.end);
      this.drawMessages();
      this.onMessageClock?.();
    }
  }

  /** Play from where the clock is (from the start once everything has arrived). */
  playMessages(opts: { speed?: number; loop?: boolean; t?: number } = {}) {
    const c = this.msgClock;
    if (opts.speed != null && opts.speed > 0) c.speed = opts.speed;
    if (opts.loop != null) c.loop = opts.loop;
    if (opts.t != null) c.t = Math.max(0, Math.min(opts.t, c.end));
    else if (c.t >= c.end) c.t = 0;
    c.playing = this.messages.length > 0;
    c.at = performance.now();
    this.drawMessages();
    this.needsRender = true;
    this.onMessageClock?.();
  }

  get messageCount(): number {
    return this.messages.length;
  }

  pauseMessages() {
    this.msgClock.playing = false;
    this.onMessageClock?.();
  }

  /** Show the messages as they are at time t (paused). */
  seekMessages(t: number) {
    const c = this.msgClock;
    c.playing = false;
    c.t = Math.max(0, Math.min(t, c.end));
    this.drawMessages();
    this.needsRender = true;
    this.onMessageClock?.();
  }

  setMessageOptions(opts: { speed?: number; loop?: boolean }) {
    if (opts.speed != null && opts.speed > 0) this.msgClock.speed = opts.speed;
    if (opts.loop != null) this.msgClock.loop = opts.loop;
    this.onMessageClock?.();
  }

  private stepMessages(now: number) {
    const c = this.msgClock;
    c.t += ((now - c.at) / 1000) * c.speed;
    c.at = now;
    if (c.t >= c.end) {
      if (c.loop && c.end > 0) c.t %= c.end;
      else { c.t = c.end; c.playing = false; }
    }
    this.drawMessages();
    this.needsRender = true;
    this.onMessageClock?.();
  }

  private drawMessages() {
    const g = this.msgG;
    g.clear();
    const t = this.msgClock.t, px = 1 / this.scale;
    for (const m of this.messages) {
      const k = (t - m.t) / m.d;
      if (k < 0 || k > m.e.length || !m.e.length) continue;      // not left yet, or arrived
      const hop = Math.min(m.e.length - 1, Math.floor(k)), f = k - hop;
      const e = this.edges.get(m.e[hop]), a = this.nodes.get(m.n[hop]), b = this.nodes.get(m.n[hop + 1]);
      const s = e && this.nodes.get(e.s), d = e && this.nodes.get(e.t);
      if (!e || !a || !b || !s || !d || !e.v || !a.v || !b.v) continue;
      let pts = this.edgePoints(e, s, d);
      if (e.s !== a.i) {               // traveling against the edge's own direction
        const back: number[] = [];
        for (let i = pts.length - 2; i >= 0; i -= 2) back.push(pts[i], pts[i + 1]);
        pts = back;
      }
      const r = m.s ?? Math.max(4 * px, Math.min(a.w, a.h, b.w, b.h) * 0.45);
      // the default stands out from nodes and edges of any color: white on dark, near-black on light
      const col = m.c ?? (this.bgDark ? 0xffffff : 0x1a1a1a), alpha = m.a ?? 1;
      for (let j = 4; j >= 1; j--) {   // a short fading trail
        const q = f - j * 0.04;
        if (q < 0) continue;
        const [x, y] = pointAlong(pts, q);
        g.circle(x, y, r * (1 - j * 0.15)).fill({ color: col, alpha: alpha * (0.5 - j * 0.1) });
      }
      const [x, y] = pointAlong(pts, f);
      g.circle(x, y, r).fill({ color: col, alpha }).stroke({ width: 1.5 * px, color: m.c != null ? darken(m.c) : this.bgDark ? 0x000000 : 0xffffff, alpha: 0.8 * alpha });
    }
  }

  /** node id → incident edge ids, built when first needed */
  private adjacency(): Map<number, number[]> {
    if (!this.adj) {
      this.adj = new Map();
      for (const e of this.edges.values())
        for (const n of e.s === e.t ? [e.s] : [e.s, e.t]) {
          const l = this.adj.get(n);
          if (l) l.push(e.i);
          else this.adj.set(n, [e.i]);
        }
    }
    return this.adj;
  }

  /** Bent edges (bundles, routes) at nodes about to move: their bends and both ends' centers as pressed. */
  private bendsAt(saved: Map<number, [number, number]>, out = new Map<number, [number[], number, number, number, number]>()) {
    const adj = this.adjacency();
    const at = (id: number) => {
      const n = this.nodes.get(id)!, p = saved.get(id) ?? [n.x, n.y];
      return [p[0] + n.w / 2, p[1] + n.h / 2];
    };
    for (const v of saved.keys()) for (const id of adj.get(v) ?? []) {
      const e = this.edges.get(id);
      if (!e?.b?.length || out.has(id) || !this.nodes.get(e.s) || !this.nodes.get(e.t)) continue;
      const [sx, sy] = at(e.s), [tx, ty] = at(e.t);
      out.set(id, [e.b.slice(), sx, sy, tx, ty]);
    }
    return out;
  }

  /** While a drag moves nodes, carry their edges' bends along: each bend moves by a blend of its two
   *  ends' moves, more of the nearer end's, so the edge stays attached and keeps its shape. Python
   *  bundles again (or straightens) once the drag ends. */
  private warpBends(bends: Map<number, [number[], number, number, number, number]>) {
    for (const [id, [b, sx, sy, tx, ty]] of bends) {
      const e = this.edges.get(id), s = e && this.nodes.get(e.s), t = e && this.nodes.get(e.t);
      if (!e || !s || !t) continue;
      const dsx = s.x + s.w / 2 - sx, dsy = s.y + s.h / 2 - sy, dtx = t.x + t.w / 2 - tx, dty = t.y + t.h / 2 - ty;
      const K = b.length / 2, nb = new Array<number>(b.length);
      for (let k = 0; k < K; k++) {
        const w = (k + 1) / (K + 1);
        nb[2 * k] = b[2 * k] + dsx * (1 - w) + dtx * w;
        nb[2 * k + 1] = b[2 * k + 1] + dsy * (1 - w) + dty * w;
      }
      e.b = nb;
    }
  }

  /** lombardiEdges(live=true), as nodes are dragged: refit the arcs of the edges at these nodes so
   *  the fans of their ends spread evenly. It is py/guess/mathtools.py lombardiEdges with only these
   *  edges free, run to convergence each frame. It starts from the arcs as drawn, so an arc stays on
   *  its side while that side still works, and only flips when it stops working. */
  private refitArcs(moved: Iterable<number>) {
    const CAP = (70 * Math.PI) / 180, TAU = 2 * Math.PI, ITER = 200;
    const adj = this.adjacency();
    const shown = (e: EdgeRec | undefined): e is EdgeRec =>
      !!e && e.v && e.s !== e.t && !!this.nodes.get(e.s)?.v && !!this.nodes.get(e.t)?.v;
    const theta = new Map<number, number>();     // the free edges, and their arcs as they are fitted
    for (const v of moved) for (const id of adj.get(v) ?? []) if (shown(this.edges.get(id))) theta.set(id, this.edges.get(id)!.k ?? 0);
    if (!theta.size) return;
    // the fans that pull on them: each end of a free edge, as (edge, sign, chord angle) at that node
    const ends = new Set<number>();
    for (const id of theta.keys()) {
      const e = this.edges.get(id)!;
      ends.add(e.s);
      ends.add(e.t);
    }
    const mid = (id: number) => {
      const n = this.nodes.get(id)!;
      return [n.x + n.w / 2, n.y + n.h / 2];
    };
    const fans: [number, number, number][][] = [];
    for (const v of ends) {
      const fan: [number, number, number][] = [];
      for (const id of adj.get(v) ?? []) {
        const e = this.edges.get(id);
        if (!shown(e)) continue;
        const [x1, y1] = mid(e.s), [x2, y2] = mid(e.t), a = Math.atan2(y2 - y1, x2 - x1);
        fan.push(e.s === v ? [id, 1, a] : [id, -1, a + Math.PI]);
      }
      if (fan.length > 1) fans.push(fan);
    }
    const arc = (id: number) => theta.get(id) ?? this.edges.get(id)!.k ?? 0;
    const turn = (a: number) => (((a + Math.PI) % TAU) + TAU) % TAU - Math.PI;
    for (let it = 0; it < ITER; it++) {
      const push = new Map<number, number>();
      for (const fan of fans) {
        const tang = fan.map(([id, sg, c]) => [(((c + sg * arc(id)) % TAU) + TAU) % TAU, id, sg]).sort((p, q) => p[0] - q[0]);
        const d = tang.length, step = TAU / d;
        // the evenly spaced fan nearest the tangents: the ideal template, turned onto them
        let sx = 0, sy = 0;
        for (let i = 0; i < d; i++) {
          sx += Math.cos(tang[i][0] - i * step);
          sy += Math.sin(tang[i][0] - i * step);
        }
        const rot = Math.atan2(sy, sx);
        tang.forEach(([t, id, sg], i) => {
          if (theta.has(id)) push.set(id, (push.get(id) ?? 0) + (sg * turn(rot + i * step - t)) / 2);
        });
      }
      const rate = 0.6 * (1 - it / ITER) + 0.05;
      for (const [id, p] of push) theta.set(id, Math.max(-CAP, Math.min(CAP, theta.get(id)! + rate * p)));
    }
    for (const [id, k] of theta) {
      this.edges.get(id)!.k = k;
      this.arcEdits.set(id, k);
    }
  }

  /** The arcs refit while dragging (edge id, k in radians), once: the drop's cell records them. */
  takeArcs(): [number, number][] {
    const out = [...this.arcEdits];
    this.arcEdits.clear();
    return out;
  }

  /** Dim everything except a node and what is within k hops of it, ignoring direction (null clears). */
  setFocus(id: number | null, k = 1) {
    this.focus = id === null || !this.nodes.has(id) ? null : { id, k, nodes: new Set(), edges: new Set() };
    this.invalidate(true);
  }

  get focused(): number | null {
    return this.focus?.id ?? null;
  }

  private updateFocus() {
    const f = this.focus;
    if (!f) return;
    if (!this.nodes.has(f.id)) {
      this.focus = null;
      return;
    }
    const adj = this.adjacency();
    // breadth-first over visible edges and nodes; the edges walked are the ones kept bright
    f.nodes = new Set([f.id]);
    f.edges = new Set();
    let ring = [f.id];
    for (let d = 0; d < f.k && ring.length; d++) {
      const next: number[] = [];
      for (const id of ring)
        for (const ei of adj.get(id) ?? []) {
          const e = this.edges.get(ei);
          const o = e && (e.s === id ? e.t : e.s);
          if (!e?.v || o === undefined || !this.nodes.get(o)?.v) continue;
          f.edges.add(ei);
          if (!f.nodes.has(o)) { f.nodes.add(o); next.push(o); }
        }
      ring = next;
    }
    // k > 1: also keep the edges among the outermost ring, so the whole neighborhood reads as one piece
    if (f.k > 1)
      for (const id of ring)
        for (const ei of adj.get(id) ?? []) {
          const e = this.edges.get(ei);
          if (e?.v && f.nodes.has(e.s) && f.nodes.has(e.t)) f.edges.add(ei);
        }
  }

  /** Temporary colors (hovering a field in code shows what coloring by it
   *  would look like); null puts the real colors back. Nothing is changed. */
  private preview: { n: Map<number, number>; e: Map<number, number>; field: string } | null = null;
  setPreviewColors(nodes: Map<number, number> | null, edges: Map<number, number> | null = null, field = "color") {
    this.preview = nodes || edges ? { n: nodes ?? new Map(), e: edges ?? new Map(), field } : null;
    this.invalidate(true);      // labels too: their color, or the contrast with a new fill
  }
  /** the previewed value of a color field, if that field is being previewed */
  private pv(kind: "n" | "e", id: number, field = "color") {
    return this.preview?.field === field ? this.preview[kind].get(id) : undefined;
  }

  highlight(nodes: Iterable<number>, edges: Iterable<number>, hulls: Iterable<number> = []) {
    this.hl = { nodes: new Set(nodes), edges: new Set(edges), hulls: new Set(hulls) };
    this.updateHlKeep();
    this.drawOverlay();
  }

  /** the edges' own bends, while previewBends shows others */
  private bendsFrom: Map<number, number[] | null | undefined> | null = null;
  /** Draw edges with these bends ([x, y, ...] by edge id; the rest straight), on the display only; null puts theirs back. */
  previewBends(bends: Map<number, number[]> | null) {
    if (!bends && !this.bendsFrom) return;
    if (!this.bendsFrom) this.bendsFrom = new Map([...this.edges.values()].map((e) => [e.i, e.b]));
    for (const e of this.edges.values()) e.b = bends ? bends.get(e.i) ?? null : this.bendsFrom.get(e.i) ?? null;
    if (!bends) this.bendsFrom = null;
    this.invalidate();
  }

  /** A preview of highlightOnly: these nodes and edges (and the edges' ends) bright, the rest faded; null ends it. */
  previewEmphasis(items: ["n" | "e", number][] | null) {
    if (!items && !this.emphPreview) return;
    if (items) {
      const nodes = new Set<number>(), edges = new Set<number>();
      for (const [k, id] of items) {
        if (k === "n") nodes.add(id);
        else {
          edges.add(id);
          const e = this.edges.get(id);
          if (e) { nodes.add(e.s); nodes.add(e.t); }
        }
      }
      if (!edges.size)
        for (const [i, e] of this.edges) if (nodes.has(e.s) && nodes.has(e.t)) edges.add(i);
      this.emphPreview = { nodes, edges, dim: this.emph?.dim ?? 0.15 };
    } else this.emphPreview = null;
    this.invalidate();
    this.labelsDirty = true;
  }

  /** hoverStyle(dim=): what stays bright while something is highlighted; redraws when that changes */
  private updateHlKeep() {
    const had = this.hlKeep !== null;
    const { dim, neighbors } = this.hoverStyle;
    if (dim >= 1 || (!this.hl.nodes.size && !this.hl.edges.size)) {
      this.hlKeep = null;
    } else {
      const nodes = new Set(this.hl.nodes), edges = new Set(this.hl.edges);
      for (const ei of this.hl.edges) {
        const e = this.edges.get(ei);
        if (e) { nodes.add(e.s); nodes.add(e.t); }
      }
      if (neighbors && this.hl.nodes.size <= 200) {
        const adj = this.adjacency();
        for (const id of this.hl.nodes)
          for (const ei of adj.get(id) ?? []) {
            const e = this.edges.get(ei);
            if (!e) continue;
            edges.add(ei);
            nodes.add(e.s);
            nodes.add(e.t);
          }
      }
      this.hlKeep = { nodes, edges };
    }
    if (had || this.hlKeep) {
      this.invalidate();
      for (const [key, t] of this.labelPool) {
        t.alpha = this.labelFade(key);
        const h = this.haloPool.get(key);
        if (h) h.alpha = t.alpha;
      }
    }
  }

  /** 1, or the fade of a node (an edge with edge=true) outside highlightOnly's set and the hover highlight */
  private hlFade(id: number, edge = false): number {
    const em = this.emphPreview ?? this.emph;
    const f = em && !(edge ? em.edges : em.nodes).has(id) ? em.dim : 1;    // highlightOnly()
    const k = this.hlKeep;
    if (!k) return f;
    return f * ((edge ? k.edges.has(id) : k.nodes.has(id)) ? 1 : this.hoverStyle.dim);
  }

  private labelFade(key: string): number {
    if (key[0] === "h") return 1;                  // a group's name stays while its members fade
    const id = Number(key.slice(1));
    return key[0] === "n" ? this.selFade(id) * this.hlFade(id) : this.hlFade(id, true);
  }

  // ---- camera ---------------------------------------------------------------
  get scale() {
    return this.world.scale.x;
  }

  /** Graph coordinates to canvas pixels (the inverse of toWorld). */
  toScreen(x: number, y: number) {
    return { sx: x * this.scale + this.world.x, sy: y * this.scale + this.world.y };
  }

  /** Changes whenever the camera moves (for overlays that follow it). */
  cameraKey(): string {
    return `${this.world.x.toFixed(2)},${this.world.y.toFixed(2)},${this.scale.toFixed(5)}`;
  }

  toWorld(sx: number, sy: number) {
    return { x: (sx - this.world.x) / this.scale, y: (sy - this.world.y) / this.scale };
  }

  center(nodeIds: number[] = [], edgeIds: number[] = [], animate = true) {
    if (!this.draining && this.held.length) {
      this.held.push({ morph: false, run: () => this.center(nodeIds, edgeIds, animate) });
      return;
    }
    // during a morph, fit where the nodes are going and move the camera while they travel
    const a = this.anim;
    const final = (n: NodeRec | undefined): NodeRec | null => {
      if (!n) return null;
      const step = a?.nodes.get(n.i);
      return step ? step.to : n;
    };
    this.fitted = { nodes: nodeIds, edges: edgeIds, at: performance.now() };
    // a panel may have opened in this same batch: measure the graph area now,
    // not at the next frame's queued resize
    const r = this.host.getBoundingClientRect();
    if (Math.round(r.width) !== Math.round(this.app.screen.width) || Math.round(r.height) !== Math.round(this.app.screen.height)) this.app.resize();
    const ids = new Set(nodeIds);
    for (const eid of edgeIds) {
      const e = this.edges.get(eid);
      if (e) ids.add(e.s).add(e.t);
    }
    const pick = ids.size ? [...ids].map((i) => final(this.nodes.get(i))).filter(Boolean) as NodeRec[]
      : [...this.nodes.values()].map(final).filter((n): n is NodeRec => !!n && n.v);
    if (!pick.length) return;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of pick) {
      x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y);
      x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h);
    }
    // self-loops are drawn as a circle above their node (see edgePrims): include them
    const picked = new Set(pick.map((n) => n.i));
    for (const e of this.edges.values()) {
      if (e.s !== e.t || !e.v || !picked.has(e.s)) continue;
      const n = final(this.nodes.get(e.s));
      if (!n) continue;
      const r = Math.max(n.w, n.h) * 0.6, cx = n.x + n.w / 2;
      x0 = Math.min(x0, cx - r); x1 = Math.max(x1, cx + r);
      y0 = Math.min(y0, n.y - r * 0.6 - r);
    }
    if (!ids.size) {
      // fitting everything: include hive plot axes and their labels
      for (const gd of this.guides) {
        x0 = Math.min(x0, gd.x2 - 70); x1 = Math.max(x1, gd.x2 + 70);
        y0 = Math.min(y0, gd.y2 - 20); y1 = Math.max(y1, gd.y2 + 20);
      }
      if (this.guidesNote && this.guides.length) y1 += 50;
      if (this.bgRect) {
        x0 = Math.min(x0, this.bgRect[0]); y0 = Math.min(y0, this.bgRect[1]);
        x1 = Math.max(x1, this.bgRect[2]); y1 = Math.max(y1, this.bgRect[3]);
      }
      for (const d of this.drawings) {
        const [a, b, c, e] = drawingBox(d);
        x0 = Math.min(x0, a); y0 = Math.min(y0, b); x1 = Math.max(x1, c); y1 = Math.max(y1, e);
      }
      // shapes around groups reach past their nodes, and their labels sit outside them
      for (const h of this.hulls) for (const ring of this.hullOutline(h)) for (const [px, py] of ring) {
        x0 = Math.min(x0, px); y0 = Math.min(y0, py); x1 = Math.max(x1, px); y1 = Math.max(y1, py);
      }
      for (const p of this.hullLabelPlacements()) {
        const lx = p.x - p.ax * p.w, ly = p.y - p.ay * p.h;
        x0 = Math.min(x0, lx); y0 = Math.min(y0, ly); x1 = Math.max(x1, lx + p.w); y1 = Math.max(y1, ly + p.h);
      }
    }
    const W = this.app.screen.width, H = this.app.screen.height;
    const pad = 40;
    // labels to the right of the nodes near the right edge need room too
    let padR = pad;
    const edge = x1 - 0.15 * Math.max(x1 - x0, 1);
    for (const n of pick) {
      if (!n.lv || (n.lp && n.lp !== "right") || n.x + n.w < edge) continue;
      const chars = String(n.l ?? "").length * (n.ls ?? 1);
      if (this.constantSize) padR = Math.max(padR, 12 + chars * 10 * this.constantScale * 0.58);
      else x1 = Math.max(x1, n.x + n.w + 4 + chars * 10 * 0.58);
    }
    padR = Math.min(padR, W / 3);
    const bw = Math.max(x1 - x0, 1), bh = Math.max(y1 - y0, 1);
    let s = Math.min((W - pad - padR) / bw, (H - 2 * pad) / bh);
    s = Math.min(Math.max(s, 0.01), ids.size ? 8 : 4);
    if (ids.size && this.zgTree) {
      for (const id of ids) for (const k of this.zgTree.chain.get(id) ?? []) s = Math.min(Math.max(s, this.openScale(k)), 200);
    }
    const tx = (pad + W - padR) / 2 - ((x0 + x1) / 2) * s;
    const ty = H / 2 - ((y0 + y1) / 2) * s;
    const to = [tx, ty, s];
    if (!animate) {
      this.setCamera(to);
      return;
    }
    const left = a ? a.m.duration - (performance.now() - a.t0) : 0;
    this.tween = { from: [this.world.x, this.world.y, this.scale], to, t0: performance.now(), ms: Math.max(450, left) };
  }

  /** The visible nodes a shape (hull) draws around. */
  hullNodes(id: number): number[] {
    return (this.hulls.find((h) => h.i === id)?.nodes ?? []).filter((n) => this.nodes.get(n)?.v);
  }

  /** The shape (hull) under a screen point: its label first (labels sit outside the
   *  shape), then the shapes themselves, the one drawn last (on top) first. */
  hullAt(sx: number, sy: number): number | null {
    const lb = this.hullLabelAt(sx, sy);
    return lb ? lb.id : this.hullBodyAt(sx, sy);
  }

  /** A shape's label under a screen point: the shape's id and the label's middle (graph units). */
  private hullLabelAt(sx: number, sy: number): { id: number; cx: number; cy: number } | null {
    const w = this.toWorld(sx, sy);
    for (const p of this.placements) {
      if (p.key[0] !== "h") continue;
      const k = this.constantSize ? this.constantScale / (this.scale || 1) : 1;
      const x0 = p.x - p.ax * p.w * k, y0 = p.y - p.ay * p.h * k;
      if (w.x >= x0 && w.x <= x0 + p.w * k && w.y >= y0 && w.y <= y0 + p.h * k) {
        return { id: Number(p.key.slice(1)), cx: x0 + (p.w * k) / 2, cy: y0 + (p.h * k) / 2 };
      }
    }
    return null;
  }

  /** The middle of a shape's outline box (graph units). */
  private hullCentre(id: number): [number, number] {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    const h = this.hulls.find((x) => x.i === id);
    for (const ring of h ? this.hullOutline(h) : []) for (const [x, y] of ring) {
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    return x0 <= x1 ? [(x0 + x1) / 2, (y0 + y1) / 2] : [0, 0];
  }

  /** The drawing under a screen point: text by its box, a line, box or circle by its stroke. */
  drawingAt(sx: number, sy: number): number | null {
    const w = this.toWorld(sx, sy), tol = 5 / (this.scale || 1);
    const ds = this.drawings;
    for (let i = ds.length - 1; i >= 0; i--) {
      const d = ds[i];
      if (d.k === "line") {
        if (segDist(w.x, w.y, d.x1, d.y1, d.x2, d.y2) <= d.w / 2 + tol) return d.i;
        continue;
      }
      const [x0, y0, x1, y1] = drawingBox(d);
      if (w.x < x0 - tol || w.x > x1 + tol || w.y < y0 - tol || w.y > y1 + tol) continue;
      if (d.k === "text") return d.i;
      // a box or circle only by its outline, so a shaded region doesn't swallow panning
      if (d.k === "rect" && !(w.x > x0 + tol && w.x < x1 - tol && w.y > y0 + tol && w.y < y1 - tol)) return d.i;
      if (d.k === "circle" && Math.abs(Math.hypot(w.x - d.x, w.y - d.y) - d.r) <= d.w / 2 + tol) return d.i;
    }
    return null;
  }

  /** Over a shape whose nodes are all selected (dragging it moves them)? Only looks when something is selected. */
  private overSelectedHull(sx: number, sy: number): boolean {
    if (!this.selection.size || !this.hulls.length) return false;
    const id = this.hullBodyAt(sx, sy);
    const ids = id === null ? [] : (this.hulls.find((h) => h.i === id)?.nodes ?? []).filter((n) => this.nodes.get(n)?.v);
    return ids.length > 0 && ids.every((n) => this.selection.has(n));
  }

  private hullBodyAt(sx: number, sy: number): number | null {
    const w = this.toWorld(sx, sy);
    for (let i = this.hulls.length - 1; i >= 0; i--) {
      const h = this.hulls[i];
      if (this.hullOutline(h).some((ring) => inPolygon([w.x, w.y], ring))) return h.i;
    }
    return null;
  }

  /** A shape's label, for the menus. */
  hullLabel(id: number): string | undefined {
    return this.hulls.find((h) => h.i === id)?.lb;
  }

  /** A shape as drawn (for the menus), or undefined. */
  hullRec(id: number): HullRec | undefined {
    return this.hulls.find((h) => h.i === id);
  }

  /** A drawing as recorded (for the menus), or undefined. */
  drawingRec(id: number): DrawingRec | undefined {
    return this.drawingRecs.find((d) => d.i === id);
  }

  /** The camera as [center x, center y, zoom] in graph coordinates. */
  getView(): number[] {
    const W = this.app.screen.width / 2, H = this.app.screen.height / 2;
    return [(W - this.world.x) / this.scale, (H - this.world.y) / this.scale, this.scale];
  }

  setView([cx, cy, s]: number[], ms = 600) {
    this.fitted = null;
    const W = this.app.screen.width / 2, H = this.app.screen.height / 2;
    const to = [W - cx * s, H - cy * s, s];
    if (ms <= 0) this.setCamera(to);
    else this.tween = { from: [this.world.x, this.world.y, this.scale], to, t0: performance.now(), ms };
  }

  private setCamera([x, y, s]: number[]) {
    this.needsRender = true;
    this.world.position.set(x, y);
    this.world.scale.set(s);
    this.drawOverlay();
  }

  // ---- semantic zoom (semzoom.ts) ------------------------------------------------
  /** The zoom relative to the whole graph fitted: 1 shows everything, 2 is twice as close. */
  zoomLevel(): number {
    if (!this.homeS) {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const n of this.nodes.values()) {
        if (!n.v) continue;
        x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h);
      }
      const W = this.app.screen.width, H = this.app.screen.height;
      const s = x0 === Infinity ? 1 : Math.min((W - 80) / Math.max(x1 - x0, 1), (H - 80) / Math.max(y1 - y0, 1));
      this.homeS = Math.min(Math.max(s, 0.01), 4);      // as center() fits everything
    }
    return this.scale / this.homeS;
  }

  /** The node drawn by id: a graph node or a group's stand-in. */
  private node(id: number): NodeRec | undefined {
    return id < 0 ? this.zn.get(id) : this.nodes.get(id) ?? this.ghostN.get(id);
  }

  /** collapse (opening false) or expand: animate the members between the group node and their places. */
  groupMotion(meta: number, members: number[], c: [number, number], opening: boolean, fade = false) {
    if (this.reducedMotion) return;
    const ghosts: number[] = [], ghostEdges: number[] = [];
    const leaving = new Set(opening ? [meta] : members);       // what the patch after this removes
    for (const id of leaving) {
      const n = this.nodes.get(id);
      if (n) { this.ghostN.set(id, { ...n }); ghosts.push(id); }
    }
    for (const e of this.edges.values()) {
      if (leaving.has(e.s) || leaving.has(e.t)) { this.ghostE.set(e.i, { ...e }); ghostEdges.push(e.i); }
    }
    this.moves.push({ t0: performance.now(), opening, fade, c, members: new Set(members), meta, ghosts, ghostEdges });
    this.invalidate(true);
  }

  /** Each frame while members gather or spread: end the finished motions (dropping their ghosts). */
  private stepMoves() {
    if (!this.moves.length) return;
    const now = performance.now();
    const done = this.moves.filter((m) => now - m.t0 >= OPEN_MS);
    for (const m of done) {
      for (const id of m.ghosts) this.ghostN.delete(id);
      for (const id of m.ghostEdges) this.ghostE.delete(id);
    }
    if (done.length) this.moves = this.moves.filter((m) => !done.includes(m));
    this.invalidate(done.length > 0);           // labels wait for the end
  }

  /** The collapse or expand an element moves with: f, how far (0..1) the members are out; member: it's one of them. */
  private moveOf(id: number): { m: GroupMove; f: number; member: boolean } | null {
    for (const m of this.moves) {
      if (!m.members.has(id) && m.meta !== id) continue;
      const e = eased((performance.now() - m.t0) / OPEN_MS);
      return { m, f: m.opening ? e : 1 - e, member: m.members.has(id) };
    }
    return null;
  }

  /** Drawn now: visible, within its zoom limits, and not inside a closed group. */
  private shown(n: NodeRec | undefined | null): n is NodeRec {
    if (!n || !n.v) return false;
    if (n.i < 0) return true;
    if ((n.zn || n.zx) && zoomFade(this.zoomLevel(), n.zn, n.zx) <= 0) return false;
    return !this.zgTree || this.zgTree.closedFor(n.i) < 0;
  }

  private shownEdge(e: EdgeRec, a: NodeRec | undefined, b: NodeRec | undefined): boolean {
    return e.v && (!(e.zn || e.zx) || zoomFade(this.zoomLevel(), e.zn, e.zx) > 0) && this.shown(a) && this.shown(b);
  }

  /** A label (by key) whose labelzoom has not been reached. */
  private belowLabelZoom(key: string): boolean {
    const id = Number(key.slice(1));
    const lz = (key[0] === "n" ? this.node(id) : key[0] === "e" ? this.edges.get(id) : undefined)?.lz;
    return !!lz && this.zoomLevel() < lz;
  }

  /** The fade (0..1) of an element near its zoom limits. */
  private zoomAlpha(r: { zn?: number; zx?: number }): number {
    return r.zn || r.zx ? zoomFade(this.zoomLevel(), r.zn, r.zx) : 1;
  }

  /** What stands for node id on the display: itself, or the closed group it is in (null: neither is drawn). */
  private standIn(n: NodeRec): NodeRec | null {
    const id = n.i;
    if (this.shown(n)) return n;
    const k = this.zgTree?.closedFor(id) ?? -1;
    const g = k >= 0 ? this.zn.get(groupId(k)) : undefined;
    return g?.v ? g : null;
  }

  /** Each frame: open or close groups for the view, and redraw when the zoom passes an element's limit. */
  private semanticZoom() {
    const tree = this.zgTree;
    if (!tree && !this.zoomLimits.length && !this.hasLabelZoom) {
      if (this.zoomDrawnAt) {
        this.zoomDrawnAt = 0;
        this.events.zoomed?.(null);
      }
      return;
    }
    const z = this.zoomLevel(), was = this.zoomDrawnAt;
    if (tree) {
      const a = this.toWorld(0, 0), b = this.toWorld(this.app.screen.width, this.app.screen.height);
      const boxes = tree.zg.groups.map((_g, k): [number, number, number] | null => {
        const n = this.zn.get(groupId(k));
        return n ? [n.x + n.w / 2, n.y + n.h / 2, this.zgSize(k, n)] : null;
      });
      const was = tree.open.slice();
      if (tree.update(this.scale, this.homeS, [a.x, a.y, b.x, b.y], boxes)) {
        const now = performance.now();
        tree.open.forEach((o, k) => {
          if (o === was[k]) return;
          if (o) tree.closing.delete(k);
          if (this.reducedMotion || !this.zn.has(groupId(k))) return;
          this.zgAnim.set(k, { t0: now, opening: o });
          if (!o) tree.closing.add(k);
        });
        this.zgEdgesDirty = true;
        this.invalidate(true);
      }
      if (this.zgAnim.size) {
        const now = performance.now();
        let ended = false;
        for (const [k, an] of this.zgAnim) {
          if (now - an.t0 < OPEN_MS) continue;
          this.zgAnim.delete(k);
          tree.closing.delete(k);
          ended = true;
        }
        if (ended) this.zgEdgesDirty = true;
        this.invalidate(ended);              // labels wait for the end
      }
    }
    if (was && Math.abs(z / was - 1) < 0.005) return;
    const lo = Math.min(z, was || z), hi = Math.max(z, was || z);
    if (!was || this.zoomLimits.some((t) => t * FADE >= lo && t / FADE <= hi)) this.invalidate(true);
    this.zoomDrawnAt = z;
    this.events.zoomed?.(z);
  }

  /** Before drawing: the zoom limits in use, and the groups' stand-ins where their members are now. */
  private refreshZoom() {
    const lim = new Set<number>();
    let lz = false;
    for (const r of [this.nodes.values(), this.edges.values()]) {
      for (const x of r as Iterable<NodeRec | EdgeRec>) {
        if (x.zn) lim.add(x.zn);
        if (x.zx) lim.add(x.zx);
        if (x.lz) lz = true;
      }
    }
    this.zoomLimits = [...lim];
    this.hasLabelZoom = lz;
    const tree = this.zgTree;
    if (!tree) {
      if (this.zn.size || this.ze.size) { this.zn.clear(); this.ze.clear(); }
      return;
    }
    this.zn = groupNodes(tree, this.nodes);
    this.zgExtent = tree.zg.groups.map((g) => {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const id of g.n) {
        const n = this.nodes.get(id);
        if (!n || !n.v) continue;
        x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h);
      }
      return x1 > x0 ? Math.max(x1 - x0, y1 - y0) : 0;
    });
    for (const [k, an] of this.zgAnim) {
      const st = this.zn.get(groupId(k));
      if (st && an.opening) st.v = true;     // the group fades out as its members spread
    }
    if (this.zgEdgesDirty) {
      this.ze = groupEdges(tree, this.edges);
      this.zgEdgesDirty = false;
    }
  }

  /** A group's size for opening it: its node's side; for a hull, the room each member has
   *  (box side / sqrt(members)), so it opens once its members are well apart on screen. */
  private zgSize(k: number, n: NodeRec): number {
    const own = !this.zgTree?.zg.hull ? n.w
      : Math.max(n.w, n.h) / Math.sqrt(Math.max(1, this.zgTree.zg.groups[k].n.length));
    // ... or sooner: once the members' area fills 60% of the screen's shorter side, so they open on screen
    // (but not before 1.2x the whole graph fitted: groups spread across the layout stay closed far away)
    this.zoomLevel();                       // computes homeS
    const fit = Math.min((this.zgExtent[k] ?? 0) * OPEN_PX / (0.6 * Math.min(this.app.screen.width, this.app.screen.height) || 1),
                         OPEN_PX / ((this.homeS || 1) * 1.2));
    return Math.max(own, fit);
  }

  /** The opening or closing an element moves with: group k, and how far (0..1) k's members are
   *  shown; self: the element is k's own stand-in (it fades the other way, and stays put). */
  private zgMotion(n: NodeRec): { k: number; f: number; self: boolean } | null {
    if (!this.zgAnim.size || !this.zgTree) return null;
    const now = performance.now();
    const at = (k: number) => {
      const an = this.zgAnim.get(k);
      if (!an) return null;
      const e = eased((now - an.t0) / OPEN_MS);
      return an.opening ? e : 1 - e;
    };
    const gs = this.zgTree.zg.groups;
    if (n.i < 0) {
      const j = groupOf(n.i), own = at(j);
      if (own !== null) return { k: j, f: own, self: true };
      for (let p = gs[j]?.p, guard = 0; p !== undefined && guard < gs.length; p = gs[p].p, guard++) {
        const f = at(p);
        if (f !== null) return { k: p, f, self: false };
      }
      return null;
    }
    for (const k of this.zgTree.chain.get(n.i) ?? []) {
      const f = at(k);
      if (f !== null) return { k, f, self: false };
    }
    return null;
  }

  /** Where an element is drawn while its group opens or closes: between the group's centre and its place. */
  private zpos(n: NodeRec): NodeRec {
    const mv = this.moves.length ? this.moveOf(n.i) : null;
    if (mv) {
      if (!mv.member || mv.m.fade) return n;             // fade: members stay where they are
      const g = this.node(mv.m.meta);                    // the group node where it is now (tidied after collapsing)
      const [cx, cy] = g ? [g.x + g.w / 2, g.y + g.h / 2] : mv.m.c;
      return { ...n, x: cx + (n.x + n.w / 2 - cx) * mv.f - n.w / 2, y: cy + (n.y + n.h / 2 - cy) * mv.f - n.h / 2 };
    }
    const m = this.zgMotion(n);
    const g = m && !m.self && !this.zgTree?.zg.fade ? this.zn.get(groupId(m.k)) : undefined;
    if (!m || !g) return n;
    const cx = g.x + g.w / 2, cy = g.y + g.h / 2;
    return { ...n, x: cx + (n.x + n.w / 2 - cx) * m.f - n.w / 2, y: cy + (n.y + n.h / 2 - cy) * m.f - n.h / 2 };
  }

  /** An element's opacity while its group opens or closes. */
  private zfade(n: NodeRec): number {
    const mv = this.moves.length ? this.moveOf(n.i) : null;
    if (mv) return mv.member ? mv.f : 1 - mv.f;
    const m = this.zgMotion(n);
    return m ? (m.self ? 1 - m.f : m.f) : 1;
  }

  /** show="hull": the shape of each group drawn now, strong while closed, faint behind open ones. */
  private groupHulls(): HullRec[] {
    const t = this.zgTree;
    if (!t?.zg.hull) return [];
    const out: HullRec[] = [];
    const levelOpen = (k: number) => {
      for (let p = t.zg.groups[k].p, guard = 0; p !== undefined && guard < t.zg.groups.length; p = t.zg.groups[p].p, guard++) if (!t.open[p]) return false;
      return true;
    };
    t.zg.groups.forEach((g, k) => {
      const st = this.zn.get(groupId(k));
      if (!st) return;
      const closed = st.v ? this.zfade(st) : 0;
      if (!st.v && !(t.open[k] && levelOpen(k))) return;
      out.push({ i: groupId(k), nodes: g.n, c: g.c, a: 0.07 + 0.25 * closed, sw: 0.6 + 0.8 * closed, pad: 8, sh: this.zgTree?.zg.hullShape });
    });
    return out;
  }

  /** The closed group whose node is under the screen point, or null. */
  zoomGroupAt(sx: number, sy: number): number | null {
    if (!this.zn.size) return null;
    const { x, y } = this.toWorld(sx, sy);
    for (const n of this.zn.values()) if (n.v && inShape(n, x, y, 3 / this.scale)) return groupOf(n.i);
    return null;
  }

  /** The scale at which group k opens. */
  private openScale(k: number): number {
    const t = this.zgTree!;
    const n = this.zn.get(groupId(k));
    if (!t.zg.at) return OPEN_PX * 1.05 / (n ? this.zgSize(k, n) : t.zg.groups[k].w);
    this.zoomLevel();                       // computes homeS
    return this.homeS * t.zg.at * 1.02;
  }

  /** A click on a closed group: zoom in until it opens; with Shift, select its members instead. */
  private clickGroup(k: number, shift: boolean) {
    const g = this.zgTree?.zg.groups[k], n = this.zn.get(groupId(k));
    if (!g || !n) return;
    if (shift) {
      const ids = g.n.filter((id) => this.nodes.get(id)?.v);
      this.setSelection(ids);
      this.events.selected(ids);
      return;
    }
    this.setView([n.x + n.w / 2, n.y + n.h / 2, Math.min(Math.max(this.scale, this.openScale(k)), 200)]);
  }

  // ---- drawing ----------------------------------------------------------------
  private frame() {
    if (this.tween) {
      const { from, to, t0, ms } = this.tween;
      const t = Math.min(1, (performance.now() - t0) / ms);
      const k = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
      // interpolate scale geometrically so zooming feels even
      const s = from[2] * Math.pow(to[2] / from[2], k);
      const W = this.app.screen.width / 2, H = this.app.screen.height / 2;
      const cxFrom = (W - from[0]) / from[2], cyFrom = (H - from[1]) / from[2];
      const cxTo = (W - to[0]) / to[2], cyTo = (H - to[1]) / to[2];
      const cx = cxFrom + (cxTo - cxFrom) * k, cy = cyFrom + (cyTo - cyFrom) * k;
      this.setCamera([W - cx * s, H - cy * s, s]);
      if (t >= 1) this.tween = null;
    }
    if (this.held.length) this.drainHeld();
    if (this.anim) this.stepAnim(performance.now());
    if (this.msgClock.playing) this.stepMessages(performance.now());
    if (this.flowEdges.length && !this.reducedMotion && !this.dirty) {
      const now = performance.now();
      if (now - this.flowAt > 33) {            // about 30 frames a second, only while flow edges show
        if (this.fast) {
          this.flowAt = now;
          this.flowTris.setTime(now / 1000);    // the shader moves the dashes
        } else this.drawFlow(now);
        this.needsRender = true;
      }
    }
    this.semanticZoom();
    this.stepMoves();
    if (this.dirty) {
      this.dirty = false;
      this.homeS = 0;
      this.refreshZoom();
      this.updateFocus();
      this.drawMap();
      this.drawDensity();
      this.drawGuides();
      this.drawHulls();
      this.drawMessages();
      this.drawDrawings();
      this.drawEdges();
      this.drawNodes();
      if (this.labelsDirty) {
        this.labelsDirty = false;
        this.drawLabels();
        this.cullLabels();
      }
      this.drawOverlay();
    }
    if ((this.constantSize || this.hasLabelZoom) && Math.abs(this.scale / (this.sizedFor || 1) - 1) > 0.01) {
      this.sizeForZoom();
      this.cullLabels();
      this.needsRender = true;
    } else if (this.labelCull && Math.abs(this.scale / (this.cullScale || 1) - 1) > 0.03) this.cullLabels();
    if (this.needsRender || this.app.renderer.width !== this.lastSize[0] || this.app.renderer.height !== this.lastSize[1]) {
      const px = 1 / (this.scale * this.app.renderer.resolution);
      if (sdfLabels) this.sharpLabels();
      this.fastNodes.setPixel(px);
      this.fastPies.setPixel(px);
      this.fastEdges.setPixel(px);
      this.fastCurves.setPixel(px);
      this.edgeTris.setPixel(px);
      this.flowTris.setPixel(px);
      this.needsRender = false;
      this.lastSize = [this.app.renderer.width, this.app.renderer.height];
      this.app.render();
    }
  }

  private lastSize = [0, 0];

  // ---- SDF labels: how sharp the outline is drawn --------------------------
  // Pixi measures a label's scale within its render group, which leaves out the camera zoom,
  // and only when the label changes; the shader then draws the outline as a blur. Here it's
  // the scale on screen, set again whenever the zoom changes.
  private sdfScale = 0;
  private sharp = false;
  private sharpView = "";
  private sdfSharpness: (t: BitmapText) => void = () => {};
  /** Zoomed in past SHARP_AT, labels use the SDF fonts and only those on screen are drawn;
   *  zoomed out, the (batched) bitmap fonts again. Run before each render. */
  private sharpLabels() {
    const res = this.app.renderer.resolution;
    const sharp = this.scale * LABEL_SCALE * res > SHARP_AT;
    if (sharp !== this.sharp) {
      this.sharp = sharp;
      for (const [map, base] of [[this.labelPool, LABEL_FONT.fontFamily], [this.haloPool, HALO_STYLE.fontFamily]] as const) {
        for (const t of map.values()) {
          t.style.fontFamily = sharp ? `${base}-sdf` : base;
          if (!sharp) t.renderable = true;
        }
      }
      this.sdfScale = 0;
      this.sharpView = "";
    }
    if (!sharp) return;
    const view = `${this.world.x}|${this.world.y}|${this.scale}|${this.labelPool.size}`;
    if (view !== this.sharpView) {
      // the labels on screen (with a margin): the rest aren't drawn
      this.sharpView = view;
      const w = this.app.renderer.width / res, h = this.app.renderer.height / res, m = 100;
      for (const map of [this.labelPool, this.haloPool]) {
        for (const t of map.values()) {
          const b = t.getBounds();
          t.renderable = b.maxX > -m && b.minX < w + m && b.maxY > -m && b.minY < h + m;
        }
      }
    }
    if (this.sdfScale !== this.scale) {
      this.sdfScale = this.scale;
      for (const map of [this.labelPool, this.haloPool]) for (const t of map.values()) if (t.visible && t.renderable) this.sdfSharpness(t);
    }
  }
  private sdfPipe() {
    const pipe = (this.app.renderer.renderPipes as unknown as Record<string, unknown>).bitmapText as {
      _getGpuBitmapText(t: BitmapText): { context: { customShader?: { resources: { localUniforms: { uniforms: { uDistance: number } } } } } };
      _updateDistanceField(t: BitmapText): void;
    };
    this.sdfSharpness = (t) => {
      const shader = pipe._getGpuBitmapText(t).context.customShader;
      if (shader) shader.resources.localUniforms.uniforms.uDistance = this.scale * Math.abs(t.scale.x) * this.app.renderer.resolution * 2 * SDF_RADIUS;
    };
    pipe._updateDistanceField = this.sdfSharpness;
  }

  /** Land/borders fill and line colors for the map: given, or from the theme. */
  private mapColors(): [number, number] {
    const bg = this.app.renderer.background.color.toNumber();
    const lum = 0.2126 * ((bg >> 16) & 255) + 0.7152 * ((bg >> 8) & 255) + 0.0722 * (bg & 255);
    const dark = lum < 128;
    return [this.map?.fill ?? (dark ? 0x2b2f36 : 0xeef0f2), this.map?.stroke ?? (dark ? 0x535a66 : 0xb9bfc8)];
  }

  private drawMap() {
    const m = this.map;
    const [fill, stroke] = this.mapColors();
    const key = m ? `${m.rings.length}:${m.rings[0]?.slice(0, 4).join(",")}:${fill}:${stroke}` : "";
    if (key === this.mapKey) return;
    this.mapKey = key;
    const g = this.mapG;
    g.clear();
    if (!m) return;
    for (const r of m.rings) {
      if (r.length < 6) continue;
      g.poly(r, true).fill({ color: fill });
    }
    for (const r of m.rings) {
      if (r.length < 4) continue;
      g.poly(r, true).stroke({ width: 1, color: stroke, pixelLine: true });
    }
  }

  /** The label font set with labelFont (null family: the default). */
  get labelFont(): { family: string | null; weight: string } {
    const [weight, family] = (this.fontWanted || `normal|${DEFAULT_FONT}`).split("|");
    return { family: family === DEFAULT_FONT ? null : family, weight };
  }

  /** labelFont(): load the font (if the page knows it), then rebuild every label in it. */
  private setLabelFont(family: string, weight: string) {
    const want = `${weight}|${family}`;
    if (want === this.fontWanted) return;
    this.fontWanted = want;
    const first = family.split(",")[0].trim();
    const css = `${weight} 40px ${/^["']|^(serif|sans-serif|monospace|cursive|fantasy|system-ui)$/.test(first) ? first : JSON.stringify(first)}`;
    const apply = () => {
      if (this.fontWanted !== want) return;      // a later labelFont() won
      LABEL_STYLE.fontFamily = family;
      LABEL_STYLE.fontWeight = weight as TextStyleFontWeight;
      installLabelFonts();
      for (const map of [this.labelPool, this.haloPool]) {
        for (const t of map.values()) t.destroy();
        map.clear();
      }
      this.probe?.destroy();
      this.probe = null;
      this.measureCache.clear();
      this.labelsDirty = true;
      this.invalidate(true);
    };
    let loading: Promise<unknown> = Promise.resolve();
    try { loading = document.fonts.load(css); } catch { /* an odd family name: draw with what the browser has */ }
    loading.then(apply, apply);
  }

  /** densityMap(): splat each visible node (weighted) with a smooth kernel onto a grid
   *  over the graph, then draw the grid as a colored image and its contour lines. */
  private drawDensity() {
    const d = this.density;
    if (!d) {
      if (this.densityHeat.visible || this.densityRings.length) {
        this.densityG.clear();
        this.densityHeat.visible = false;
        this.densityCanvas = null;
        this.densityRings = [];
      }
      return;
    }
    const pts: number[] = [];
    let sig = 0;
    for (const n of this.nodes.values()) {
      if (!n.v) continue;
      const w = d.w ? d.w[n.i] ?? 0 : 1;
      if (!(w > 0)) continue;
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2;
      pts.push(cx, cy, w);
      sig = (sig * 31 + cx * 7 + cy * 13 + w) % 1e9;
    }
    const key = `${pts.length}|${sig}|${this.bgDark}`;
    if (key === this.densityKey) return;
    this.densityKey = key;
    const g = this.densityG;
    g.clear();
    this.densityRings = [];
    this.densityHeat.visible = false;
    const count = pts.length / 3;
    if (!count) return;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let k = 0; k < pts.length; k += 3) {
      x0 = Math.min(x0, pts[k]); x1 = Math.max(x1, pts[k]);
      y0 = Math.min(y0, pts[k + 1]); y1 = Math.max(y1, pts[k + 1]);
    }
    const span = Math.max(x1 - x0, y1 - y0, 1);
    const r = d.r ?? Math.max((2 * span) / Math.sqrt(count), span / 40, 10);
    const f = densityGrid(pts, x0, y0, x1, y1, r);
    let peak = 0;
    for (const v of f.f) peak = Math.max(peak, v);
    if (!(peak > 0)) return;
    const { nx, ny, gx, gy, cell } = f;
    const ramp = d.colors;
    if (d.heat) {
      const cv = document.createElement("canvas");
      cv.width = nx; cv.height = ny;
      const ctx = cv.getContext("2d")!;
      const img = ctx.createImageData(nx, ny);
      for (let k = 0; k < nx * ny; k++) {
        const t = f.f[k] / peak;
        if (t < 0.01) continue;
        // skip the palette's palest third: faint white-ish heat reads as fog on a dark background
        const c = ramp[Math.min(ramp.length - 1, Math.round((0.3 + 0.7 * t) * (ramp.length - 1)))];
        img.data[4 * k] = (c >> 16) & 255; img.data[4 * k + 1] = (c >> 8) & 255; img.data[4 * k + 2] = c & 255;
        img.data[4 * k + 3] = Math.round(255 * d.a * Math.sqrt(t));   // faint where sparse, d.a at the peak
      }
      ctx.putImageData(img, 0, 0);
      const old = this.densityHeat.texture;
      this.densityHeat.texture = Texture.from(cv, true);
      if (old && old !== Texture.EMPTY) old.destroy(true);
      // each pixel is a grid point: center it on its point
      this.densityBox = { x: gx - cell / 2, y: gy - cell / 2, w: nx * cell, h: ny * cell };
      this.densityHeat.position.set(this.densityBox.x, this.densityBox.y);
      this.densityHeat.scale.set(cell);
      this.densityHeat.visible = true;
      this.densityCanvas = cv;
    } else this.densityCanvas = null;
    if (d.lines) {
      for (const L of d.levels) {
        // lines darker than the heat under them on a light background, lighter on a dark one
        const base = ramp[Math.min(ramp.length - 1, Math.round((0.35 + 0.65 * L) * (ramp.length - 1)))];
        const c = this.bgDark ? base : darken(base);
        const rings = contours(f.f, nx, ny, gx, gy, cell, L * peak);
        this.densityRings.push({ rings, c });
        for (const ring of rings) g.poly(ring.flat(), true).stroke({ width: Math.max(cell * 0.3, 0.75), color: c, alpha: 0.9, join: "round" });
      }
    }
  }

  /** Hive plot axes: a line per axis with its label beyond the outer end. */
  private drawGuides() {
    const g = this.guideG;
    g.clear();
    for (const t of this.guideLabels.removeChildren()) t.destroy();
    if (!this.guides.length) return;
    const ink = this.labelColor;
    for (const gd of this.guides) {
      g.moveTo(gd.x1, gd.y1).lineTo(gd.x2, gd.y2);
      g.stroke({ width: 2.5, color: ink, alpha: 0.35, cap: "round" });
      const dx = gd.x2 - gd.x1, dy = gd.y2 - gd.y1, len = Math.hypot(dx, dy) || 1;
      const t = new BitmapText({ text: gd.label, style: LABEL_STYLE });
      t.scale.set(LABEL_SCALE * 1.6);
      t.tint = ink;
      // centered on the axis direction, just past its end
      t.anchor.set(0.5 - (0.5 * dx) / len, 0.5 - (0.5 * dy) / len);
      t.position.set(gd.x2 + (dx / len) * 8, gd.y2 + (dy / len) * 8);
      this.guideLabels.addChild(t);
    }
    if (this.guidesNote) {
      const xs = this.guides.flatMap((gd) => [gd.x1, gd.x2]), ys = this.guides.flatMap((gd) => [gd.y1, gd.y2]);
      const t = new BitmapText({ text: this.guidesNote, style: LABEL_STYLE });
      t.scale.set(LABEL_SCALE * 1.2);
      t.tint = ink;
      t.alpha = 0.7;
      t.anchor.set(0.5, 0);
      t.position.set((Math.min(...xs) + Math.max(...xs)) / 2, Math.max(...ys) + 40);
      this.guideLabels.addChild(t);
    }
  }

  /** drawLine, drawRect, drawCircle (under the graph) and drawText (above it). */
  private drawDrawings() {
    const g = this.drawG;
    g.clear();
    for (const t of this.drawTexts.removeChildren()) t.destroy();
    const ink = this.labelColor;
    for (const d of this.drawings) {
      const color = d.c ?? ink;
      if (d.k === "text") {
        const t = new BitmapText({ text: d.t, style: LABEL_STYLE });
        t.scale.set((LABEL_SCALE * d.s) / 10);
        t.tint = color;
        t.alpha = d.a;
        t.anchor.set(d.an === "start" ? 0 : d.an === "end" ? 1 : 0.5, 0.5);
        t.position.set(d.x, d.y);
        this.drawTexts.addChild(t);
        continue;
      }
      const stroke = { width: d.w, color, alpha: d.a, cap: "round" as const, join: "round" as const };
      const outline = (pts: number[]) => {
        if (d.w <= 0) return;
        if (d.st === "solid") {
          g.poly(pts, false).stroke(stroke);
          return;
        }
        const [on, off] = d.st === "dashed" ? [d.w * 4, d.w * 3] : [0.01, d.w * 2.5];
        for (const seg of dashes(pts, on, off)) {
          if (seg.length >= 4) g.poly(seg, false).stroke(stroke);
          else if (seg.length === 2) g.circle(seg[0], seg[1], d.w / 2).fill({ color, alpha: d.a });
        }
      };
      if (d.k === "line") {
        let { x2, y2 } = d;
        if (d.ar) {
          const dx = d.x2 - d.x1, dy = d.y2 - d.y1, len = Math.hypot(dx, dy) || 1;
          const hl = Math.max(6, d.w * 4), hw = hl * 0.45, ux = dx / len, uy = dy / len;
          g.poly([d.x2, d.y2, d.x2 - ux * hl - uy * hw, d.y2 - uy * hl + ux * hw, d.x2 - ux * hl + uy * hw, d.y2 - uy * hl - ux * hw])
            .fill({ color, alpha: d.a });
          x2 = d.x2 - ux * hl * 0.8; y2 = d.y2 - uy * hl * 0.8;
        }
        outline([d.x1, d.y1, x2, y2]);
      } else {
        const pts = drawingOutline(d);
        if (d.f != null) g.poly(pts, true).fill({ color: d.f, alpha: d.fa });
        outline([...pts, pts[0], pts[1]]);
      }
    }
  }

  /** The outline of a hull record as rings: its convex hull, box or ellipse
   *  (upright or turned to fit) is one ring; a blob may be several, and rings
   *  inside another are holes. */
  hullOutline(h: HullRec): [number, number][][] {
    const pad = h.pad ?? 6;
    const vis = h.nodes.map((id) => this.nodes.get(id)).filter((n): n is NodeRec => !!n && !!n.v);
    if (!vis.length) return [];
    if (h.sh === "bubble") {
      const mine = new Set(h.nodes);
      const others = [...this.nodes.values()].filter((n) => n.v && !mine.has(n.i));
      return bubbleOutline(vis, others, pad);
    }
    if (h.sh === "blob") return blobOutline(vis.map((n) => [n.x + n.w / 2, n.y + n.h / 2, Math.max(n.w, n.h) / 2 + pad]), !!h.join);
    const pts: [number, number][] = [];
    for (const n of vis)
      pts.push([n.x - pad, n.y - pad], [n.x + n.w + pad, n.y - pad],
               [n.x - pad, n.y + n.h + pad], [n.x + n.w + pad, n.y + n.h + pad]);
    return [groupOutline(pts, h.sh ?? "hull", !!h.rot)];
  }

  /** A hull's fill opacity: its own, or for a default color (auto) one that
   *  reads on the background: faint on light, stronger on dark. */
  private hullAlpha(h: HullRec): number {
    return h.auto && this.bgDark ? Math.max(h.a, 0.42) : h.a;
  }

  private drawHulls() {
    const g = this.hullG;
    g.clear();
    for (const h of [...this.hulls, ...this.groupHulls()]) {
      const rings = this.hullOutline(h);
      const holes = rings.map((r, i) => rings.some((o, j) => j !== i && inPolygon(r[0], o)));
      rings.forEach((r, i) => {
        if (holes[i]) return;
        g.poly(r.flat());
        g.fill({ color: h.c, alpha: this.hullAlpha(h) });
        for (const [j, q] of rings.entries()) if (holes[j] && inPolygon(q[0], r)) g.poly(q.flat()).cut();
      });
      const sw = h.sw ?? 1;
      if (sw > 0) for (const r of rings) {
        g.poly(r.flat());
        g.stroke({ width: sw, color: h.sc ?? darken(h.c), alpha: h.sc != null ? h.sa ?? 1 : Math.min(1, this.hullAlpha(h) + 0.2), join: "round" });
      }
    }
  }

  private drawEdges() {
    const g = this.edgeG;
    g.clear();
    if (this.curvesDirty) this.computeCurves();
    if (this.curvature > 0) this.chooseCurveSides();
    // batch edges sharing color, width and opacity into one stroke (one draw
    // call per style instead of per edge: big graphs draw much faster)
    const batches = new Map<string, { c: number; w: number; a: number; edges: [EdgeRec, NodeRec, NodeRec][] }>();
    const styled: [EdgeRec, NodeRec, NodeRec, number, number][] = [];
    const flow: [EdgeRec, NodeRec, NodeRec, number, number][] = [];
    const fe = this.fastEdges, fd = fe.begin(this.fast ? this.edges.size + this.ze.size + this.ghostE.size : 0);
    let nf = 0, nc = 0;
    const fc = this.fastCurves, cd = fc.begin(this.fast ? this.edges.size + this.ze.size + this.ghostE.size : 0);
    const et = this.edgeTris;
    et.begin();
    const marks: [EdgeRec, NodeRec, NodeRec, number, number][] = [];     // pairs drawn with badges or ticks
    const glyphs: Prim[] = [];                                               // edgemark
    const ghostE = [...this.ghostE.values()].filter((e) => !this.edges.has(e.i));
    for (const e0 of this.ze.size || ghostE.length ? [...this.edges.values(), ...this.ze.values(), ...ghostE] : this.edges.values()) {
      const e = this.drawRec(e0);
      if (!e) continue;
      const a0 = this.node(e.s), b0 = this.node(e.t);
      if (!this.shownEdge(e, a0, b0) || !a0 || !b0) continue;
      const a = this.zpos(a0), b = this.zpos(b0);
      const c = this.edgeColor(e, a, b);
      const alpha = (this.focus && !this.focus.edges.has(e.i) ? e.a * DIM_EDGE : e.a) * this.selFade(e.s, e.t) * this.hlFade(e.i, true)
        * this.zoomAlpha(e) * Math.min(this.zoomAlpha(a), this.zoomAlpha(b)) * Math.min(this.zfade(a0), this.zfade(b0));
      if (e !== e0 && a !== b) marks.push([e, a, b, c, alpha]);
      if (e.mk) glyphs.push(...this.edgeMarkPrims(e, a, b, c, alpha));
      if (this.fast && this.fastEdge(e, a, b)) {
        const k = nf++ * EDGE_FLOATS, w = Math.max(e.w, 0.1);
        if (this.laneShift(e) !== undefined) {
          const p = this.edgePoints(e, a, b);
          fd[k] = p[0]; fd[k + 1] = p[1]; fd[k + 2] = p[2]; fd[k + 3] = p[3];
        } else {
          fd[k] = a.x + a.w / 2; fd[k + 1] = a.y + a.h / 2; fd[k + 2] = b.x + b.w / 2; fd[k + 3] = b.y + b.h / 2;
        }
        this.putLook(fd, k + 4, e, a, b, c, alpha);
        continue;
      }
      const curve = this.fast ? this.fastCurve(e, a, b) : null;
      if (curve) {
        const k = nc++ * CURVE_FLOATS;
        cd[k] = a.x + a.w / 2; cd[k + 1] = a.y + a.h / 2; cd[k + 2] = b.x + b.w / 2; cd[k + 3] = b.y + b.h / 2;
        cd[k + 4] = curve[0]; cd[k + 5] = curve[1]; cd[k + 6] = curve[2]; cd[k + 7] = 0;
        this.putLook(cd, k + 8, e, a, b, c, alpha);
        continue;
      }
      if (this.fast) {
        // everything else on the GPU too, as triangles (flow edges move, so they get a layer of their own)
        if (e.st === "flow") flow.push([e, a, b, c, alpha]);
        else et.prims(this.edgePrims(e, a, b, c, alpha));
        continue;
      }
      if (this.shaped(e, a, b)) {
        // a line style or arrowhead of its own (or a tapered directed edge): drawn edge by edge, after the plain ones
        (e.st === "flow" ? flow : styled).push([e, a, b, c, alpha]);
        continue;
      }
      const w = Math.max(e.w, 0.1);
      const key = `${c}|${w.toFixed(2)}|${alpha.toFixed(3)}`;
      let batch = batches.get(key);
      if (!batch) batches.set(key, (batch = { c, w, a: alpha, edges: [] }));
      batch.edges.push([e, a, b]);
    }
    for (const { c, w, a: alpha, edges } of batches.values()) {
      for (const [e, a, b] of edges) this.edgePath(g, e, a, b);
      g.stroke({ width: w, color: c, alpha, cap: "round", join: "round" });
      let arrows = false;
      for (const [e, a, b] of edges) {
        if (e.d && a !== b) {
          this.arrow(g, e, a, b);
          arrows = true;
        }
      }
      if (arrows) g.fill({ color: c, alpha });
    }
    fe.end(nf);
    fc.end(nc);
    if (this.fast) et.prims(glyphs);
    et.end();
    for (const [e, a, b, c, alpha] of styled) this.drawPrims(g, this.edgePrims(e, a, b, c, alpha));
    this.flowEdges = flow;
    this.drawFlow(performance.now());
    this.drawMarks(g, marks);
    if (!this.fast) this.drawPrims(g, glyphs);
  }

  /** edgemark: the glyph on an edge, at markat along its drawn path, clear of its ends and arrowhead. */
  private edgeMarkPrims(e: EdgeRec, a: NodeRec, b: NodeRec, c: number, alpha: number): Prim[] {
    const h = markHalf(e.w, e.mz ?? 1), col = e.mc ?? c;
    if (a === b) {
      const [cx, cy, r] = this.loopCircle(e, a);
      return markPrims(e.mk!, cx, cy - r, 1, 0, h, e.w, col, alpha, this.bgColor());
    }
    const head = e.d && e.ah !== "none" ? Math.max(8, e.w * 4) : 0;
    const q = markPoint(this.edgePoints(e, a, b), e.mt ?? 0.5, Math.max(a.w, a.h) / 2 + h, Math.max(b.w, b.h) / 2 + h + head);
    return markPrims(e.mk!, q.x, q.y, q.ux, q.uy, h, e.w, col, alpha, this.bgColor());
  }

  /** multiEdges("ticks"): a tick across the line for each member, placed by at= (else evenly);
   *  multiEdges("badge"): the number of edges in a bubble at the middle. */
  private drawMarks(g: Graphics, marks: [EdgeRec, NodeRec, NodeRec, number, number][]) {
    const bg = this.badgeG;
    bg.clear();
    const style = this.multi?.style, used = new Set<number>();
    for (const [e, a, b, c, alpha] of marks) {
      const p = this.edgePoints(e, a, b);
      const x0 = p[0], y0 = p[1], x1 = p[p.length - 2], y1 = p[p.length - 1];
      const len = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / len, uy = (y1 - y0) / len;
      const ids = this.pairOf.get(e.i) ?? [e.i];
      if (style === "ticks") {
        // measured from the source end of the drawn line (its own s), so "earliest" sits there
        ids.forEach((id, k) => {
          const m = this.edges.get(id);
          if (!m) return;
          const t = 0.1 + 0.8 * (this.multi?.at?.[id] ?? k / Math.max(1, ids.length - 1));   // clear of the nodes
          const half = Math.max(4, e.w * 2.5);
          const px = x0 + ux * len * t, py = y0 + uy * len * t;
          g.moveTo(px - uy * half, py + ux * half).lineTo(px + uy * half, py - ux * half);
          g.stroke({ width: Math.max(1.2, m.w * 0.8), color: m.c, alpha: Math.max(alpha, 0.6), cap: "butt" });
        });
      } else if (style === "badge") {
        const r = Math.max(7, e.w * 1.2), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
        bg.circle(mx, my, r).fill({ color: c, alpha: Math.max(alpha, 0.85) });
        bg.circle(mx, my, r).stroke({ width: Math.max(1, r * 0.12), color: this.bgColor(), alpha: 0.9 });
        let t = this.badgePool.get(e.i);
        if (!t) {
          t = new BitmapText({ text: "", style: LABEL_STYLE });
          t.anchor.set(0.5);
          this.badgePool.set(e.i, t);
          this.badgeTexts.addChild(t);
        }
        t.text = String(ids.length);
        t.scale.set((r * (ids.length > 99 ? 0.85 : 1.15)) / 40);
        t.position.set(mx, my);
        t.tint = contrastText(c);
        used.add(e.i);
      }
    }
    for (const [id, t] of this.badgePool) {
      if (used.has(id)) continue;
      t.destroy();
      this.badgePool.delete(id);
    }
  }

  /** Flow edges: dashes moving from source to target (still when the system asks for less motion). */
  private drawFlow(now: number) {
    this.flowAt = now;
    const g = this.flowG, ft = this.flowTris;
    g.clear();
    ft.begin();
    for (const [e, a, b, c, alpha] of this.flowEdges) {
      const speed = Math.max(24, e.w * 10);                 // graph units a second
      if (this.fast) ft.prims(this.edgePrims(e, a, b, c, alpha), this.reducedMotion ? 0 : speed);
      else this.drawPrims(g, this.edgePrims(e, a, b, c, alpha), this.reducedMotion ? 0 : (now / 1000) * speed);
    }
    ft.end();
    ft.setTime(now / 1000);
  }

  /** An edge's widths (at k, k + 1) and colors at its ends (k + 2, k + 6) for the GPU edge and curve
   *  layers: solid, tapered (a directed edge), fading or graded, as linePrims draws them. */
  private putLook(out: Float32Array, k: number, e: EdgeRec, a: NodeRec, b: NodeRec, c: number, alpha: number) {
    const w = Math.max(e.w, 0.1), st = e.st ?? (e.d ? this.directedStyle : "solid");
    if (st === "fade" || st === "gradient") {
      const q = linePrims(st, [], w, c, alpha, a.c, b.c, this.bgColor())[0] as Extract<Prim, { k: "line" }>;
      out[k] = q.w; out[k + 1] = q.w;
      putColor(out, k + 2, q.grad![0], alpha);
      putColor(out, k + 6, q.grad![1], alpha);
      return;
    }
    // a directed edge tapers (as linePrims "taper"): wide at the source, a point at the target
    if (e.d) { out[k] = Math.max(w * 2.4, 3) + 0.4; out[k + 1] = 0.4; } else { out[k] = w; out[k + 1] = w; }
    putColor(out, k + 2, c, alpha);
    putColor(out, k + 6, c, alpha);
  }

  /** A curved edge the GPU curve layer can draw: [control x, y, weight] of the curve edgePoints
   *  samples (circular arcs and parallel-edge fans); null for anything else. */
  private fastCurve(e: EdgeRec, a: NodeRec, b: NodeRec): number[] | null {
    if (a === b || e.ah || (e.b && e.b.length >= 2) || e.pa !== undefined || e.pb !== undefined) return null;
    if (e.st ? (e.st !== "fade" && e.st !== "gradient") || (e.d && this.directedStyle === "arrow")
      : e.d && this.directedStyle !== "taper" && this.directedStyle !== "fade") return null;
    if (this.laneShift(e) !== undefined) return null;
    const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
    if (e.k) {
      const kk = this.lombardiK(e);
      return e.k < 0 ? arcControl(ax, ay, bx, by, kk) : arcControl(bx, by, ax, ay, kk);
    }
    const off = this.curveOffset.get(e.i);
    if (this.curvature > 0) {
      const k = this.arcK(e, off);
      return this.curveFlip.get(e.i) ? arcControl(bx, by, ax, ay, k) : arcControl(ax, ay, bx, by, k);
    }
    return off ? [...this.fanControl(e, ax, ay, bx, by, off), 1] : null;
  }

  /** Lombardi-style arcs (the arc field): leaving each end at angle k from the chord. */
  private lombardiK(e: EdgeRec): number {
    return Math.min(1.99, 2 * Math.sin(Math.min(Math.abs(e.k!), 1.5)));
  }

  /** curvedEdges: the arc's k; parallel edges in the same direction get different ones (Gephi overlaps them). */
  private arcK(e: EdgeRec, off: number | undefined): number {
    return off ? Math.min(1.98, Math.max(0.05, this.curvature * (1 + 0.45 * off * (e.s < e.t ? 1 : -1)))) : this.curvature;
  }

  /** A parallel edge's control point: offset perpendicular to the canonical (low id -> high id)
   *  direction, so a->b and b->a bend to different sides. */
  private fanControl(e: EdgeRec, ax: number, ay: number, bx: number, by: number, off: number): [number, number] {
    const [lo, hi] = e.s < e.t ? [[ax, ay], [bx, by]] : [[bx, by], [ax, ay]];
    const dx = hi[0] - lo[0], dy = hi[1] - lo[1];
    const len = Math.hypot(dx, dy) || 1;
    // the bulge of the k-th curve is half its control point's offset; the outermost stays
    // within maxSpread of the length, so many edges squeeze together instead of fanning wider
    const n = this.pairOf.get(e.i)?.length ?? 2;
    const each = Math.min(Math.max(CURVE_SPACING, len * 0.12) * 2, (2 * (this.multi?.maxSpread ?? 0.4) * len) / Math.max(1, (n - 1) / 2));
    const bend = off * each;
    return [(ax + bx) / 2 - (dy / len) * bend, (ay + by) / 2 + (dx / len) * bend];
  }

  /** Whether the GPU edge layer can draw an edge: a straight line between centers, solid, fading or
   *  graded, or the default taper of a directed edge; no bends, curves, arcs, self-loops, other line
   *  styles or arrowheads (those go to the triangle layers). */
  private fastEdge(e: EdgeRec, a: NodeRec, b: NodeRec): boolean {
    if (a === b || e.ah || (e.b && e.b.length >= 2) || e.k || this.curvature > 0 || this.curveOffset.get(e.i)) return false;
    if (e.pa !== undefined || e.pb !== undefined) return false;           // meets a matrix at a row or column
    if (e.st) return (e.st === "fade" || e.st === "gradient") && !(e.d && this.directedStyle === "arrow");
    return !e.d || this.directedStyle === "taper" || this.directedStyle === "fade";
  }

  /** Whether an edge needs edgePrims (a style, an arrowhead, or a directed edge drawn tapered or faded). */
  private shaped(e: EdgeRec, a: NodeRec, b: NodeRec): boolean {
    return !!(e.st || e.ah || (e.d && a !== b && this.directedStyle !== "arrow"));
  }

  /** An edge's line style and arrowhead as shapes (see edgestyles.ts). */
  edgePrims(e: EdgeRec, a: NodeRec, b: NodeRec, c: number, alpha: number): Prim[] {
    const w = Math.max(e.w, 0.1);
    let p: number[];
    if (a === b) {
      const [cx, cy, r] = this.loopCircle(e, a);
      p = [];
      for (let k = 0; k <= 40; k++) p.push(cx + r * Math.sin((k / 40) * 2 * Math.PI), cy + r * Math.cos((k / 40) * 2 * Math.PI));
    } else p = this.edgePoints(e, a, b);
    if (!(e.d && a !== b)) return linePrims(e.st ?? "solid", p, w, c, alpha, a.c, b.c, this.bgColor());
    // directed, no arrowhead of its own: by default a single cue, the taper (or fade), and no head. A line style
    // that shows direction by itself (taper, fade, gradient, flow) needs no head either; others keep one.
    if (!e.ah && this.directedStyle !== "arrow" && (!e.st || DIRECTIONAL.has(e.st)))
      return linePrims(e.st ?? this.directedStyle, p, w, c, alpha, a.c, b.c, this.bgColor());
    // the line stops where the arrowhead starts, so waves, double lines and the like end cleanly
    const kind = e.ah ?? "triangle";
    const [px, py, ux, uy, size, half] = this.arrowFrame(e, a, b);
    const toTip = Math.hypot(p[p.length - 2] - px, p[p.length - 1] - py);
    const prims = linePrims(e.st ?? "solid", trimEnd(p, toTip + headDepth(kind, size, half, w)), w, c, alpha, a.c, b.c);
    prims.push(...headPrims(kind, px, py, ux, uy, size, half, w, e.st === "gradient" ? b.c : c, alpha));
    return prims;
  }

  private drawPrims(g: Graphics, prims: Prim[], phase = 0) {
    const path = (p: number[]) => {
      g.moveTo(p[0], p[1]);
      for (let k = 2; k < p.length; k += 2) g.lineTo(p[k], p[k + 1]);
    };
    for (const q of prims) {
      if (q.k === "poly") {
        g.poly(q.p);
        g.fill({ color: q.c, alpha: q.a });
      } else if (q.k === "dot") {
        g.circle(q.x, q.y, q.r);
        g.fill({ color: q.c, alpha: q.a });
      } else if (q.grad) {
        for (const [piece, col] of gradientPieces(q.p, q.grad[0], q.grad[1])) {
          path(piece);
          g.stroke({ width: q.w, color: col, alpha: q.a, cap: "butt", join: "round" });
        }
      } else if (q.dash) {
        const parts = dashes(q.p, q.dash[0], q.dash[1], phase);
        if (q.dash[0] === 0) {
          for (const d of parts) g.circle(d[0], d[1], Math.max(q.w * 0.6, 0.6));
          if (parts.length) g.fill({ color: q.c, alpha: q.a });
        } else {
          for (const d of parts) path(d);
          if (parts.length) g.stroke({ width: q.w, color: q.c, alpha: q.a, cap: "butt", join: "round" });
        }
      } else {
        path(q.p);
        g.stroke({ width: q.w, color: q.c, alpha: q.a, cap: "round", join: "round" });
      }
    }
  }

  private edgeColor(e: EdgeRec, a: NodeRec, b: NodeRec): number {
    const pv = this.pv("e", e.i);
    if (pv !== undefined) return pv;
    switch (this.edgeColorMode) {
      case "source": return a.c;
      case "target": return b.c;
      case "mixed": return lerpColor(a.c, b.c, 0.5);
      default: return e.c;
    }
  }

  /** Parallel edges between the same two nodes: grouped by pair (visible ones only), ordered by
   *  multiEdges(order=) then id, and given a fan offset, a lane, or merged into the first. */
  private computeCurves() {
    this.curvesDirty = false;
    const groups = new Map<string, number[]>();
    for (const e of this.edges.values()) {
      if (!e.v) continue;                             // a hidden edge doesn't bend its visible twin
      if (e.pa !== undefined || e.pb !== undefined) continue;   // NodeTrix edges already meet different rows
      const key = this.pairKey(e);
      const list = groups.get(key);
      if (list) list.push(e.i);
      else groups.set(key, [e.i]);
    }
    for (const m of [this.curveOffset, this.pairOf, this.slot, this.loopIndex]) m.clear();
    this.mergedAway.clear();
    const style = this.multi?.style ?? "fan", order = this.multi?.order;
    const rank = (id: number) => order?.[id] ?? Infinity;
    for (const [key, ids] of groups) {
      if (ids.length < 2) continue;
      ids.sort((p, q) => rank(p) - rank(q) || p - q);
      const merged = MERGED_STYLES.has(style) && !this.isOpen(key);
      const first = this.edges.get(ids[0])!;
      ids.forEach((id, k) => {
        this.pairOf.set(id, ids);
        this.slot.set(id, k);
        if (merged && style !== "stripes" && k > 0) this.mergedAway.add(id);
        else if (first.s === first.t) this.loopIndex.set(id, merged && style !== "stripes" ? 0 : k);
        else if (style === "fan" || !merged && style !== "lanes") this.curveOffset.set(id, k - (ids.length - 1) / 2);
      });
    }
  }

  /**
   * Which way each undirected curved edge bows (curvedEdges). Directed edges and parallel
   * groups keep Gephi's rule (left of source->target), which separates a->b from b->a.
   * Up to CURVE_CHOOSE_MAX edges, each undirected edge (longest first) takes the side whose
   * arc crosses fewer of the edges already placed and passes over fewer nodes; on a tie it
   * keeps last frame's side, so curves don't flicker while nodes move. Bigger graphs draw
   * every undirected edge from its left end to its right end, so a hub's edges mirror each
   * other instead of all turning one way.
   */
  private chooseCurveSides() {
    const k = this.curvature;
    const fixed: number[][] = [], free: [EdgeRec, number, number, number, number][] = [];
    for (const e of this.edges.values()) {
      const a = this.nodes.get(e.s), b = this.nodes.get(e.t);
      if (!e.v || !a || !b || !a.v || !b.v || a === b || e.k || (e.b && e.b.length >= 2)) continue;
      const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
      if (e.d || this.curveOffset.get(e.i) || this.laneShift(e) !== undefined) fixed.push(coarseArc(arcPoints(ax, ay, bx, by, k)));
      else free.push([e, ax, ay, bx, by]);
    }
    const prev = this.curveFlip;
    this.curveFlip = new Map();
    const leftToRight = (ax: number, ay: number, bx: number, by: number) => ax > bx || (ax === bx && ay > by);
    if (fixed.length + free.length > CURVE_CHOOSE_MAX) {
      for (const [e, ax, ay, bx, by] of free) this.curveFlip.set(e.i, leftToRight(ax, ay, bx, by));
      return;
    }
    const nodes = [...this.nodes.values()].filter((n) => n.v);
    const cost = (arc: number[], e: EdgeRec) => {
      let c = 0;
      const p = coarseArc(arc);
      for (const q of fixed) c += polylineCrossings(p, q);
      for (const n of nodes) {
        if (n.i === e.s || n.i === e.t) continue;
        const r = Math.max(n.w, n.h) / 2 + 2, cx = n.x + n.w / 2, cy = n.y + n.h / 2;
        for (let i = 8; i < arc.length - 2; i += 8) if (Math.hypot(arc[i] - cx, arc[i + 1] - cy) < r) { c++; break; }
      }
      return c;
    };
    free.sort((p, q) => Math.hypot(q[3] - q[1], q[4] - q[2]) - Math.hypot(p[3] - p[1], p[4] - p[2]));
    for (const [e, ax, ay, bx, by] of free) {
      const fwd = arcPoints(ax, ay, bx, by, k), back = reversedArc(ax, ay, bx, by, k);
      const cf = cost(fwd, e), cb = cost(back, e);
      const flip = cb < cf || (cb === cf && (prev.get(e.i) ?? leftToRight(ax, ay, bx, by)));
      this.curveFlip.set(e.i, flip);
      fixed.push(coarseArc(flip ? back : fwd));
    }
  }

  private pairKey(e: EdgeRec): string {
    return e.s < e.t ? `${e.s}-${e.t}` : `${e.t}-${e.s}`;
  }

  private isOpen(key: string): boolean {
    return this.expanded.has(key) || this.hoverOpen === key;
  }

  /** The edges drawn together with this one (itself included): its pair, when it has company. */
  pairMembers(id: number): number[] {
    if (this.curvesDirty) this.computeCurves();
    return this.pairOf.get(id) ?? [id];
  }

  /** Whether this edge stands for a merged pair just now (a merged multiEdges style, not opened). */
  isMerged(id: number): boolean {
    const e = this.edges.get(id);
    if (!e || !MERGED_STYLES.has(this.multi?.style ?? "fan") || this.pairMembers(id).length < 2) return false;
    return !this.isOpen(this.pairKey(e));
  }

  /** multiEdges(expand="click"): clicking a merged pair opens it into a fan, clicking an edge of an
   *  opened pair folds it back. True when the click was taken. */
  toggleExpand(id: number): boolean {
    const e = this.edges.get(id);
    if (!e || this.multi?.expand !== "click" || !MERGED_STYLES.has(this.multi.style) || this.pairMembers(id).length < 2) return false;
    const key = this.pairKey(e);
    if (this.expanded.has(key)) this.expanded.delete(key);
    else this.expanded.add(key);
    this.curvesDirty = true;
    this.labelsDirty = true;
    this.dirty = true;
    return true;
  }

  /** multiEdges(expand="hover"): the pair under the pointer is open while it stays there. */
  hoverExpand(id: number | null) {
    if (this.multi?.expand !== "hover") return;
    const e = id === null ? undefined : this.edges.get(id);
    const key = e && MERGED_STYLES.has(this.multi.style) && this.pairMembers(e.i).length > 1 ? this.pairKey(e) : null;
    if (key === this.hoverOpen) return;
    this.hoverOpen = key;
    this.curvesDirty = true;
    this.labelsDirty = true;
    this.dirty = true;
  }

  /** Sideways shift (graph units) of a lanes or stripes edge, or undefined. */
  private laneShift(e: EdgeRec): number | undefined {
    const style = this.multi?.style;
    if (style !== "lanes" && style !== "stripes") return undefined;
    const ids = this.pairOf.get(e.i);
    if (!ids || e.s === e.t || (style === "stripes" && this.isOpen(this.pairKey(e)))) return undefined;
    const k = this.slot.get(e.i)!;
    const width = (id: number) => Math.max(this.edges.get(id)?.w ?? 1, 0.1);
    if (style === "lanes") {
      let widest = 0;
      for (const id of ids) widest = Math.max(widest, width(id));
      return (k - (ids.length - 1) / 2) * (widest + LANE_GAP);
    }
    let total = 0, before = 0;
    ids.forEach((id, j) => {
      total += width(id);
      if (j < k) before += width(id);
    });
    return -total / 2 + before + width(e.i) / 2;
  }

  /** What to draw for an edge: null when its merged pair's first edge draws it, the first edge
   *  standing in for its pair (merge, badge, ticks), or the edge itself. */
  private drawRec(e: EdgeRec): EdgeRec | null {
    if (this.mergedAway.has(e.i)) return null;
    const style = this.multi?.style;
    if (style !== "merge" && style !== "badge" && style !== "ticks") return e;
    const ids = this.pairOf.get(e.i);
    if (!ids || this.isOpen(this.pairKey(e))) return e;
    let w = 0, widest = 0, alpha = 0, same = true;
    const colours = new Map<number, number>();
    for (const id of ids) {
      const m = this.edges.get(id);
      if (!m) continue;
      w += Math.max(m.w, 0.1);
      widest = Math.max(widest, m.w);
      alpha = Math.max(alpha, m.a);
      colours.set(m.c, (colours.get(m.c) ?? 0) + 1);
      if (!m.d || m.s !== e.s || m.t !== e.t) same = false;
    }
    let c = e.c, most = 0;
    for (const [col, n] of colours) if (n > most) [c, most] = [col, n];
    // one direction for all: an arrow that way; mixed or undirected: a plain line
    // a merged self-loop keeps the widest member's width: summed, a small loop would fill in
    return { ...e, c, a: alpha, d: same && e.d, w: style === "merge" && e.s !== e.t ? Math.min(w, MERGE_MAX) : widest };
  }

  /** A self-loop: the circle above its node, larger for each further loop on the node. */
  private loopCircle(e: EdgeRec, a: NodeRec): [number, number, number] {
    const r = Math.max(a.w, a.h) * 0.6 * (1 + 0.45 * (this.loopIndex.get(e.i) ?? 0));
    return [a.x + a.w / 2, a.y - r * 0.6, r];
  }

  /** Polyline (center coordinates) for an edge between distinct nodes. */
  edgePoints(e: EdgeRec, a: NodeRec, b: NodeRec): number[] {
    let ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
    let na = [0, 0], nb = [0, 0];
    const [cax, cay, cbx, cby] = [ax, ay, bx, by];
    if (e.pa !== undefined && a.mx) [ax, ay, na[0], na[1]] = matrixPort(a, e.pa, cbx, cby);
    if (e.pb !== undefined && b.mx) [bx, by, nb[0], nb[1]] = matrixPort(b, e.pb, cax, cay);
    if ((na[0] || na[1] || nb[0] || nb[1]) && !(e.b && e.b.length >= 2) && !e.k && !(this.curvature > 0)) {
      // NodeTrix: leave the matrix square to its side, then curve to the other end (a cubic Bezier)
      const d = Math.hypot(bx - ax, by - ay) * 0.35;
      const c1x = ax + na[0] * d, c1y = ay + na[1] * d, c2x = bx + nb[0] * d, c2y = by + nb[1] * d;
      const pts: number[] = [];
      for (let k = 0; k <= CURVE_SAMPLES; k++) {
        const t = k / CURVE_SAMPLES, u = 1 - t;
        pts.push(u * u * u * ax + 3 * u * u * t * c1x + 3 * u * t * t * c2x + t * t * t * bx,
                 u * u * u * ay + 3 * u * u * t * c1y + 3 * u * t * t * c2y + t * t * t * by);
      }
      return pts;
    }
    if (e.b && e.b.length >= 2) return [ax, ay, ...e.b, bx, by];
    if (e.k) {
      // a circular arc leaving each end at angle k from the chord (Lombardi-style edges)
      const kk = this.lombardiK(e);
      return e.k < 0 ? arcPoints(ax, ay, bx, by, kk) : reversedArc(ax, ay, bx, by, kk);
    }
    const shift = this.laneShift(e);
    if (shift !== undefined) {
      // straight, moved sideways from the canonical (low id -> high id) direction
      const [lo, hi] = e.s < e.t ? [[ax, ay], [bx, by]] : [[bx, by], [ax, ay]];
      const len = Math.hypot(hi[0] - lo[0], hi[1] - lo[1]) || 1;
      const nx = -(hi[1] - lo[1]) / len * shift, ny = (hi[0] - lo[0]) / len * shift;
      return [ax + nx, ay + ny, bx + nx, by + ny];
    }
    const off = this.curveOffset.get(e.i);
    if (this.curvature > 0) {
      const k = this.arcK(e, off);
      return this.curveFlip.get(e.i) ? reversedArc(ax, ay, bx, by, k) : arcPoints(ax, ay, bx, by, k);
    }
    if (!off) return [ax, ay, bx, by];
    const [cx, cy] = this.fanControl(e, ax, ay, bx, by, off);
    const pts: number[] = [];
    for (let k = 0; k <= CURVE_SAMPLES; k++) {
      const t = k / CURVE_SAMPLES, u = 1 - t;
      pts.push(u * u * ax + 2 * u * t * cx + t * t * bx, u * u * ay + 2 * u * t * cy + t * t * by);
    }
    return pts;
  }

  private edgePath(g: Graphics, e: EdgeRec, a: NodeRec, b: NodeRec) {
    if (a === b) {
      const [cx, cy, r] = this.loopCircle(e, a);
      g.circle(cx, cy, r);
      return;
    }
    const p = this.edgePoints(e, a, b);
    g.moveTo(p[0], p[1]);
    for (let k = 2; k < p.length; k += 2) g.lineTo(p[k], p[k + 1]);
  }

  /** Arrowhead triangle [tip, left, right] at the target end of an edge. */
  arrowPoints(e: EdgeRec, a: NodeRec, b: NodeRec): number[] {
    const [px, py, ux, uy, size, half] = this.arrowFrame(e, a, b);
    const qx = px - ux * size, qy = py - uy * size;
    return [px, py, qx - uy * half, qy + ux * half, qx + uy * half, qy - ux * half];
  }

  /** Where an arrowhead goes: its tip (on the target's outline), direction, length and half-width. */
  arrowFrame(e: EdgeRec, a: NodeRec, b: NodeRec): [number, number, number, number, number, number] {
    const p = this.edgePoints(e, a, b);
    const bx = p[p.length - 2], by = p[p.length - 1];
    const fx = p[p.length - 4], fy = p[p.length - 3];
    const dx = bx - fx, dy = by - fy;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    const tip = boundaryDistance(b, ux, uy);
    const px = bx - ux * tip, py = by - uy * tip;
    const size = this.arrowLen ?? Math.max(6, e.w * 3);
    const half = this.arrowWidth != null ? this.arrowWidth / 2 : size * 0.45;
    return [px, py, ux, uy, size, half];
  }

  private arrow(g: Graphics, e: EdgeRec, a: NodeRec, b: NodeRec) {
    g.poly(this.arrowPoints(e, a, b));
  }

  private drawNodes() {
    const g = this.nodeG;
    g.clear();
    this.groupShapeG.clear();
    for (const c of this.imageLayer.removeChildren()) c.destroy();
    const fn = this.fastNodes, fd = fn.begin(this.fast ? this.nodes.size + this.zn.size + this.ghostN.size : 0);
    let nf = 0, np = 0;
    const fp = this.fastPies, pd = fp.begin(this.fast ? this.nodes.size + this.zn.size : 0);
    const nt = this.nodeTris;
    nt.begin();
    const extra = [...this.zn.keys(), ...[...this.ghostN.keys()].filter((id) => !this.nodes.has(id))];
    for (const id of extra.length ? this.order.concat(extra) : this.order) {
      const n0 = this.node(id);
      if (!this.shown(n0) || (n0.i < 0 && this.zgTree?.zg.hull)) continue;     // a hull group is its shape (drawHulls)
      const n = this.zpos(n0);
      const alpha = (this.focus && !this.focus.nodes.has(id) ? n.a * DIM_NODE : n.a) * this.selFade(id) * this.hlFade(id) * this.zoomAlpha(n) * this.zfade(n0);
      const tex = n.s === 7 && n.img ? this.textures.get(n.img) : undefined;
      const kind = this.fast && !tex && !n.mx && !n.gl ? fastShape(n.s) : -1;
      if (kind >= 0) {
        // the GPU layer (under the Graphics one, so styled nodes draw above plain ones)
        const k = nf++ * NODE_FLOATS, fill = this.pv("n", id) ?? n.c;
        fd[k] = n.x + n.w / 2; fd[k + 1] = n.y + n.h / 2; fd[k + 2] = n.w / 2; fd[k + 3] = n.h / 2;
        putColor(fd, k + 4, fill, alpha);
        putColor(fd, k + 8, n.sc >= 0 && fill === n.c ? n.sc : darken(fill), alpha);
        fd[k + 12] = kind;
        fd[k + 13] = n.bw ?? (n.m ? Math.max(2.5, this.borderWidth) : this.borderWidth);
        continue;
      }
      if (this.fast && !tex && !n.mx && n.gl && this.putPie(pd, np * PIE_FLOATS, n, alpha)) {
        np++;
        continue;
      }
      if (this.fast && !tex && !n.mx && this.trisNode(n, id, alpha)) continue;
      if (tex) {
        const sp = new Sprite(tex);
        sp.position.set(n.x, n.y);
        sp.width = n.w;
        sp.height = n.h;
        sp.alpha = alpha;
        this.imageLayer.addChild(sp);
        continue;
      }
      const border = n.bw ?? (n.m ? Math.max(2.5, this.borderWidth) : this.borderWidth);
      if (n.mx) {
        this.drawMatrix(g, n, alpha, border);
        continue;
      }
      if (n.gl) {
        // a pie, or a collapsed group's representation: its shape, the marks, the outline
        const box = n.gl.s === undefined ? n : { ...n, s: n.gl.s };
        if (!n.gl.b) {                  // b: marks only (a hull), no shape or outline
          shape(g, box);
          g.fill({ color: n.gl.f === 0 ? this.bgColor() : n.c, alpha });
        }
        for (const m of n.gl.m) glyphMark(n.gl.b ? this.groupShapeG : g, n, m, alpha, this.bgColor());
        if (!n.gl.b) {
          shape(g, box);
          g.stroke({ width: border, color: n.sc >= 0 ? n.sc : darken(n.c), alpha });
        }
        continue;
      }
      shape(g, n);
      const fill = this.pv("n", id) ?? n.c;
      g.fill({ color: fill, alpha });
      // on a dark canvas a near-black node, or a near-black outline set on purpose, is drawn with a light outline
      const sc = n.sc >= 0 && fill === n.c ? n.sc : -1;
      if (this.bgDark && (nearBlack(fill) || (sc >= 0 && nearBlack(sc)))) g.stroke({ width: Math.max(border, 1.5), color: 0xd8d8d8, alpha });
      else g.stroke({ width: border, color: sc >= 0 ? sc : darken(fill), alpha });
    }
    fn.end(nf);
    fp.end(np);
    nt.end();
    for (const [id, m] of this.matrixBoxes) {
      const n = this.nodes.get(id);
      if (!n?.mx || !n.v) {
        m.box.destroy({ children: true });
        this.matrixBoxes.delete(id);
      }
    }
  }

  /** A pie node for the GPU pie layer (fastdraw.ts PIE_FRAG), as drawNodes draws it with Graphics:
   *  up to PIE_SLICES wedges, end to end, of one inner radius, in a box, ellipse or rounded box.
   *  False: leave it to the triangle layer. */
  private putPie(out: Float32Array, k: number, n: NodeRec, alpha: number): boolean {
    const gl = n.gl!, m = gl.m;
    const kind = fastShape(gl.s ?? n.s);
    if (gl.b || kind < 0 || !m.length || m.length > PIE_SLICES) return false;
    for (let i = 0; i < m.length; i++) {
      const w = m[i];
      if (w[0] !== "w" || w[4] !== (m[0] as typeof w)[4] || (i > 0 && Math.abs(w[1] - (m[i - 1] as typeof w)[2]) > 1e-6)) return false;
    }
    const first = m[0] as Extract<GlyphMark, ["w", ...number[]]>;
    out[k] = n.x + n.w / 2; out[k + 1] = n.y + n.h / 2; out[k + 2] = n.w / 2; out[k + 3] = n.h / 2;
    putColor(out, k + 4, gl.f === 0 ? this.bgColor() : n.c, alpha);
    putColor(out, k + 8, n.sc >= 0 ? n.sc : darken(n.c), alpha);
    out[k + 12] = kind;
    out[k + 13] = n.bw ?? (n.m ? Math.max(2.5, this.borderWidth) : this.borderWidth);
    out[k + 14] = first[1]; out[k + 15] = first[4] > 0 ? first[4] : 0; out[k + 16] = m.length; out[k + 17] = 0;
    for (let i = 0; i < PIE_SLICES; i++) {
      const w = m[i] as Extract<GlyphMark, ["w", ...number[]]> | undefined;
      out[k + 18 + i] = w ? Math.min(1, w[2] - first[1]) : 2;
      out[k + 26 + i] = w ? w[3] & 0xffffff : 0;
    }
    return true;
  }

  /** A polygon or pie node as GPU triangles, as drawNodes draws it with Graphics; false: leave it to Graphics. */
  private trisNode(n: NodeRec, id: number, alpha: number): boolean {
    const gl = n.gl;
    if (gl && (gl.b || gl.m.some((m) => m[0] === "p"))) return false;       // hull marks and blobs stay on Graphics
    const t = this.nodeTris, border = n.bw ?? (n.m ? Math.max(2.5, this.borderWidth) : this.borderWidth);
    const outline = shapePoints(gl?.s === undefined ? n : { ...n, s: gl.s });
    if (gl) {
      t.color(gl.f === 0 ? this.bgColor() : n.c, alpha);
      t.fan(outline);
      for (const m of gl.m) trisMark(t, n, m, alpha);
      t.color(n.sc >= 0 ? n.sc : darken(n.c), alpha);
    } else {
      const fill = this.pv("n", id) ?? n.c;
      t.color(fill, alpha);
      t.fan(outline);
      // on a dark canvas a near-black node, or a near-black outline set on purpose, is drawn with a light outline
      const sc = n.sc >= 0 && fill === n.c ? n.sc : -1;
      if (this.bgDark && (nearBlack(fill) || (sc >= 0 && nearBlack(sc)))) {
        t.color(0xd8d8d8, alpha);
        if (border < 1.5) { t.line(outline, 1.5, false, true); return true; }
      } else t.color(sc >= 0 ? sc : darken(fill), alpha);
    }
    if (border > 0) t.line(outline, border, false, true);
    return true;
  }

  /** A matrix node as SVG, as drawMatrix draws it. */
  private matrixSVG(n: NodeRec, border: number, col: (c: number) => string): string {
    const mx = n.mx!, k = mx.o.length || 1, cw = n.w / k, ch = n.h / k, out: string[] = [];
    out.push(`<rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" fill="${col(this.bgColor())}" fill-opacity="${n.a}"/>`);
    if (k > 1) {
      const d: string[] = [];
      for (let i = 1; i < k; i++) d.push(`M${n.x} ${n.y + i * ch}H${n.x + n.w}M${n.x + i * cw} ${n.y}V${n.y + n.h}`);
      out.push(`<path d="${d.join("")}" stroke="${col(n.c)}" stroke-opacity="${n.a * 0.3}" stroke-width="${Math.min(cw, ch) * 0.04}" fill="none"/>`);
    }
    for (let q = 0; q + 1 < mx.c.length; q += 2) out.push(`<rect x="${n.x + mx.c[q + 1] * cw}" y="${n.y + mx.c[q] * ch}" width="${cw}" height="${ch}" fill="${col(n.c)}" fill-opacity="${n.a}"/>`);
    out.push(`<rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" fill="none" stroke="${col(n.sc >= 0 ? n.sc : darken(n.c))}" stroke-width="${border}"/>`);
    const size = LABEL_STYLE.fontSize * Math.min(LABEL_SCALE, (0.8 * Math.min(cw, ch)) / LABEL_STYLE.fontSize);
    const font = `font-family="${svgEsc(LABEL_STYLE.fontFamily)}" font-size="${size}" fill="${col(this.labelColor)}" fill-opacity="${n.a}" dominant-baseline="central"`;
    mx.o.forEach((name, i) => {
      const rx = n.x - 2, ry = n.y + (i + 0.5) * ch, cx = n.x + (i + 0.5) * cw, cy = n.y - 2;
      out.push(`<text x="${rx}" y="${ry}" text-anchor="end" ${font}>${svgEsc(name)}</text>`);
      out.push(`<text x="${cx}" y="${cy}" text-anchor="start" transform="rotate(-90 ${cx} ${cy})" ${font}>${svgEsc(name)}</text>`);
    });
    return out.join("");
  }

  /** NodeTrix: a matrix node's grid, its edges as filled cells, and the members' names (rows left, columns above). */
  private drawMatrix(g: Graphics, n: NodeRec, alpha: number, border: number) {
    const mx = n.mx!, k = mx.o.length || 1, cw = n.w / k, ch = n.h / k;
    g.rect(n.x, n.y, n.w, n.h).fill({ color: this.bgColor(), alpha });
    for (let i = 1; i < k; i++) g.moveTo(n.x, n.y + i * ch).lineTo(n.x + n.w, n.y + i * ch).moveTo(n.x + i * cw, n.y).lineTo(n.x + i * cw, n.y + n.h);
    if (k > 1) g.stroke({ width: Math.min(cw, ch) * 0.04, color: n.c, alpha: alpha * 0.3 });
    for (let q = 0; q + 1 < mx.c.length; q += 2) g.rect(n.x + mx.c[q + 1] * cw, n.y + mx.c[q] * ch, cw, ch);
    if (mx.c.length) g.fill({ color: n.c, alpha });
    g.rect(n.x, n.y, n.w, n.h).stroke({ width: border, color: n.sc >= 0 ? n.sc : darken(n.c), alpha });
    const key = `${mx.o.join("\u0000")}|${n.w}|${n.h}|${this.labelColor}`;
    let m = this.matrixBoxes.get(n.i);
    if (!m || m.key !== key) {
      m?.box.destroy({ children: true });
      const box = new Container();
      const sc = Math.min(LABEL_SCALE, (0.8 * Math.min(cw, ch)) / LABEL_STYLE.fontSize);
      mx.o.forEach((name, i) => {
        for (const col of [false, true]) {
          const t = new BitmapText({ text: name, style: LABEL_STYLE });
          t.scale.set(sc);
          t.tint = this.labelColor;
          if (col) {
            t.rotation = -Math.PI / 2;                   // reads upwards from just above the column
            t.anchor.set(0, 0.5);
            t.position.set((i + 0.5) * cw, -2);
          } else {
            t.anchor.set(1, 0.5);                        // ends just left of the row
            t.position.set(-2, (i + 0.5) * ch);
          }
          box.addChild(t);
        }
      });
      m = { key, box };
      this.matrixBoxes.set(n.i, m);
      this.matrixTexts.addChild(box);
    }
    m.box.position.set(n.x, n.y);
    m.box.alpha = alpha;
  }

  /** [width, height] of a text at scale 1 (BitmapText units; multi-line aware). */
  private measure(text: string): [number, number] {
    let m = this.measureCache.get(text);
    if (m) return m;
    if (!this.probe) this.probe = new BitmapText({ text: "", style: LABEL_FONT });
    this.probe.text = text;
    const b = this.probe.getLocalBounds();
    m = [b.width, b.height || LABEL_STYLE.fontSize * 1.15];
    if (this.measureCache.size > 250000) this.measureCache.clear();     // room for every label of a big graph: measuring is the slow part
    this.measureCache.set(text, m);
    return m;
  }

  /** Fit a label inside a node: wrap at spaces when the node is tall enough,
   *  shrink down to 45% of the size, and finally cut it short with an ellipsis.
   *  Returns null when not even one character fits. */
  private fitInside(text: string, n: NodeRec, scale: number): { text: string; scale: number } | null {
    const [kw, kh] = insideBox(n.s);
    const aw = n.w * kw, ah = n.h * kh;
    const c = Math.abs(Math.cos(n.lr ?? 0)), s = Math.abs(Math.sin(n.lr ?? 0));
    const fits = (t: string, sc: number) => {      // the turned text's box inside the node's
      const [w, h] = this.measure(t);
      return (w * c + h * s) * sc <= aw && (w * s + h * c) * sc <= ah;
    };
    if (fits(text, scale)) return { text, scale };
    // candidate wrappings: 1..6 lines, balanced greedily by width
    const words = text.split(/[ \t]+/).filter(Boolean);
    const options = [text];
    const lineH = this.measure("Ag")[1];
    for (let k = 2; k <= Math.min(words.length, 6); k++) {
      if (k * lineH * scale * 0.45 > ah) break;
      const target = this.measure(text)[0] / k;
      const lines: string[] = [];
      let cur = "";
      for (const wd of words) {
        const next = cur ? `${cur} ${wd}` : wd;
        if (cur && this.measure(next)[0] > target * 1.15 && lines.length < k - 1) {
          lines.push(cur);
          cur = wd;
        } else cur = next;
      }
      lines.push(cur);
      const t = lines.join("\n");
      if (fits(t, scale)) return { text: t, scale };
      options.push(t);
    }
    // shrink: the option that needs the least shrinking, down to 45%
    let best = { text, scale: 0 };
    for (const t of options) {
      const [w, h] = this.measure(t);
      const sc = Math.min(scale, aw / (w || 1), ah / (h || 1));
      if (sc > best.scale) best = { text: t, scale: sc };
    }
    const least = scale * 0.45;
    if (best.scale >= least) return best;
    // cut short on one line at the smallest size
    if (lineH * least > ah) return null;
    let lo = 0, hi = text.length;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (this.measure(text.slice(0, mid).trimEnd() + "\u2026")[0] * least <= aw) lo = mid;
      else hi = mid - 1;
    }
    return lo === 0 ? null : { text: text.slice(0, lo).trimEnd() + "\u2026", scale: least };
  }

  /** Where every visible label goes. Node labels: labelpos right / left /
   *  above / below / inside (also styles 4-6) / outside (the first free side,
   *  bigger nodes first: the hook for smarter placement). Edge labels: at the
   *  middle of the edge, on a pill, optionally turned along it. */
  private layoutLabels(): LabelPlacement[] {
    const out: LabelPlacement[] = [];
    const focus = this.focus;
    let outside: { n: NodeRec; text: string; color: number; scale: number; priority: number; auto: boolean }[] = [];
    // the automatic pass would fight hideOverlappingLabels(), which then decides alone
    const auto = this.labelAuto && !this.labelCull;
    const side = (n: NodeRec, pos: string): [number, number, number, number] => {
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2, gap = 2;
      switch (pos) {
        case "left": return [n.x - gap, cy, 1, 0.5];
        case "above": return [cx, n.y - gap, 0.5, 1];
        case "below": return [cx, n.y + n.h + gap, 0.5, 0];
        case "above-right": return [n.x + n.w, n.y, 0, 1];
        case "below-right": return [n.x + n.w, n.y + n.h, 0, 0];
        case "above-left": return [n.x, n.y, 1, 1];
        case "below-left": return [n.x, n.y + n.h, 1, 0];
        default: return [n.x + n.w + gap, cy, 0, 0.5];
      }
    };
    for (const id of this.zn.size ? this.order.concat([...this.zn.keys()]) : this.order) {
      const n = this.node(id);
      if (!this.shown(n) || this.zgMotion(n) || (this.moves.length && this.moveOf(n.i))) continue;
      const textStyle = n.s >= 4 && n.s <= 6;
      let text: string;
      let priority = n.w * n.h;
      if (focus) {
        // the focused neighborhood is labeled (by name if it has no label); the rest is not
        if (!focus.nodes.has(id)) continue;
        text = n.l || n.name;
        if (!text) continue;
        if (id === focus.id) priority = Infinity;
      } else {
        if (!(n.lv || textStyle) || !n.l) continue;
        if (this.selStyle.hideLabels && this.selFade(id) < 1) continue;
        text = n.l;
      }
      const pos = textStyle ? "inside" : (n.lp || "right");
      const scale = LABEL_SCALE * (n.ls ?? 1);
      if (pos === "inside") {
        const fit = this.fitInside(text, n, scale);
        if (!fit) continue;
        const [, , vy] = insideBox(n.s);
        const lc = this.pv("n", id, "labelcolor") ?? n.lc;
        const color = lc >= 0 ? lc : n.a >= 0.5 && n.s !== 7 ? contrastText(this.pv("n", id) ?? n.c) : this.labelColor;
        const [w, h] = this.measure(fit.text);
        out.push({ key: `n${id}`, text: fit.text, x: n.x + n.w / 2, y: n.y + n.h * vy, ax: 0.5, ay: 0.5,
                   scale: fit.scale, color, rot: n.lr ?? 0, pill: false, halo: false, priority: textStyle ? Math.max(priority, 1e9) : priority,
                   w: w * fit.scale, h: h * fit.scale });
        continue;
      }
      const lc = this.pv("n", id, "labelcolor") ?? n.lc;
      const color = lc >= 0 ? lc : this.labelColor;
      if ((pos === "outside" || (auto && pos === "right")) && !n.lr) {      // a rotated label keeps its side: the free-side search is for level labels
        outside.push({ n, text, color, scale, priority, auto: pos === "right" });
        continue;
      }
      const [w, h] = this.measure(text);
      if (n.lr && (pos === "right" || pos === "outside")) {
        // radiate from the node at the angle, flipped on the left half so the text never reads upside down
        const c = Math.cos(n.lr), s = Math.sin(n.lr), r = Math.max(n.w, n.h) / 2 + 2, flip = c < -1e-9;
        out.push({ key: `n${id}`, text, x: n.x + n.w / 2 + r * c, y: n.y + n.h / 2 + r * s, ax: flip ? 1 : 0, ay: 0.5, scale, color,
                   rot: flip ? n.lr - Math.PI : n.lr, pill: false, halo: true, priority, w: w * scale, h: h * scale });
        continue;
      }
      const [x, y, ax, ay] = side(n, pos);
      out.push({ key: `n${id}`, text, x, y, ax, ay, scale, color, rot: n.lr ?? 0, pill: false, halo: true, priority, w: w * scale, h: h * scale });
    }
    if (auto && outside.length > AUTO_LABELS) {
      // too many for a short search: "right" labels stay right
      for (const o of outside) {
        if (!o.auto) continue;
        const [w, h] = this.measure(o.text);
        const [x, y, ax, ay] = side(o.n, "right");
        out.push({ key: `n${o.n.i}`, text: o.text, x, y, ax, ay, scale: o.scale, color: o.color, rot: 0, pill: false, halo: true,
                   priority: o.priority, w: w * o.scale, h: h * o.scale });
      }
      outside = outside.filter((o) => !o.auto);
    }
    out.push(...this.hullLabelPlacements());
    // movable labels: outside node labels (candidates around the node) and
    // edge labels (sliding along the edge), placed by the chosen method
    const items: Item[] = [];
    const meta = new Map<string, { text: string; color: number; scale: number; pill: boolean; halo: boolean }>();
    for (const o of outside) {
      const [tw, th] = this.measure(o.text);
      const w = tw * o.scale, h = th * o.scale;
      const key = `n${o.n.i}`;
      items.push({ key, owner: o.n.i, priority: o.priority, w, h, cands: nodeCandidates(o.n, w, h), node: [o.n.x, o.n.y, o.n.x + o.n.w, o.n.y + o.n.h] });
      meta.set(key, { text: o.text, color: o.color, scale: o.scale, pill: false, halo: true });
    }
    for (const e of this.edges.values()) {
      const a = this.nodes.get(e.s), b = this.nodes.get(e.t);
      if (!e.lv || !e.l || !a || !b || !this.shownEdge(e, a, b) || this.mergedAway.has(e.i)) continue;
      if (focus && !focus.edges.has(e.i)) continue;
      const p = a === b ? [a.x + a.w / 2, a.y - Math.max(a.w, a.h) * 1.3, a.x + a.w / 2 + 1, a.y - Math.max(a.w, a.h) * 1.3] : this.edgePoints(e, a, b);
      const scale = LABEL_SCALE * EDGE_LABEL * (e.ls ?? 1);
      const [tw, th] = this.measure(e.l);
      const key = `e${e.i}`;
      items.push({ key, owner: -1 - e.i, priority: -1, w: tw * scale, h: th * scale, cands: edgeCandidates(p, this.labelAlong) });
      const lc = this.pv("e", e.i, "labelcolor") ?? e.lc;
      meta.set(key, { text: e.l, color: lc >= 0 ? lc : this.labelColor, scale, pill: true, halo: false });
    }
    this.movable = new Set(items.map((it) => it.key));
    this.movableItems = items;
    this.labelSig = items.map((it) => `${it.key}:${it.node?.map(Math.round)}:${Math.round(it.w)}`).join(";");
    if (auto && outside.some((o) => o.auto) && this.labelSig !== this.autoSig) {
      // debounced: a layout or drag lays labels out every frame; search once it stops
      clearTimeout(this.autoTimer);
      this.autoTimer = window.setTimeout(() => this.optimizeLabels(AUTO_MS), 400);
    }
    if (items.length) {
      const chosen = this.placeItems(items, out);
      for (const it of items) {
        const c = chosen.get(it.key);
        if (!c) continue;
        const m = meta.get(it.key)!;
        out.push({ key: it.key, text: m.text, x: c.cand.x, y: c.cand.y, ax: c.cand.ax, ay: c.cand.ay, scale: m.scale,
                   color: m.color, rot: c.cand.rot ?? 0, pill: m.pill, halo: m.halo, priority: it.priority, w: it.w, h: it.h,
                   leader: c.leader });
      }
    }
    return out;
  }

  /** The obstacles movable labels must avoid: nodes, edges, fixed labels. */
  private obstacles(fixed: LabelPlacement[]): Occupancy {
    let hsum = 0;
    for (const p of fixed) hsum += p.h;
    const occ = new Occupancy(Math.max(16, (fixed.length ? hsum / fixed.length : 10) * 3));
    for (const id of this.zn.size ? this.order.concat([...this.zn.keys()]) : this.order) {
      const n = this.node(id);
      if (this.shown(n)) occ.addRect([n.x, n.y, n.x + n.w, n.y + n.h], n.i, false);
    }
    if (this.edges.size <= 40000) {
      for (const e of this.edges.values()) {
        const a = this.nodes.get(e.s), b = this.nodes.get(e.t);
        if (!a || !b || !this.shownEdge(e, a, b) || a === b || this.mergedAway.has(e.i)) continue;
        occ.addPolyline(this.edgePoints(e, a, b), -1 - e.i, a.i, b.i);
      }
    }
    for (const p of fixed) {
      const r: Rect = [p.x - p.ax * p.w, p.y - p.ay * p.h, p.x + (1 - p.ax) * p.w, p.y + (1 - p.ay) * p.h];
      occ.addRect(r, Number(p.key.slice(1)) * (p.key[0] === "e" ? -1 : 1), true);
    }
    return occ;
  }

  /** Place movable labels: positions kept from optimizeLabels() first, the
   *  rest by the current method (greedy with repair, or particles). */
  private placeItems(items: Item[], fixed: LabelPlacement[]): Map<string, Choice> {
    const occ = this.obstacles(fixed);
    const out = new Map<string, Choice>();
    const rest: Item[] = [];
    for (const it of items) {
      const i = this.optimized.get(it.key);
      if (i !== undefined && i < it.cands.length) {
        const cand = it.cands[i];
        out.set(it.key, { cand, cost: 0 });
        occ.addRect(rectOf(cand, it.w, it.h), it.owner, true);
      } else rest.push(it);
    }
    const placed = this.labelMethod === "particles" ? particles(rest, occ) : greedyRepair(rest, occ);
    for (const [k, v] of placed) out.set(k, v);
    return out;
  }

  /** optimizeLabels(): simulated annealing over the movable labels' candidate
   *  positions for `ms` milliseconds; the result is kept (until the graph is
   *  replaced, the method changes or this is run again). Returns the total
   *  cost before and after. */
  optimizeLabels(ms: number): { before: number; after: number; labels: number } {
    this.optimized.clear();
    const saved = this.labelMethod;
    this.labelMethod = "candidates";
    const all = this.layoutLabels();
    this.labelMethod = saved;
    clearTimeout(this.autoTimer);
    this.autoTimer = 0;
    this.autoSig = this.labelSig;
    const fixed = all.filter((p) => !this.movable.has(p.key));
    const items = this.movableItems;
    const occ = this.obstacles(fixed);
    const total = (choice: Map<string, number>) => {
      const o = occ.clone();
      let c = 0;
      for (const it of [...items].sort((a, b) => b.priority - a.priority)) {
        const i = choice.get(it.key) ?? 0;
        const cand = it.cands[i];
        c += o.cost(rectOf(cand, it.w, it.h), it.owner, it.h);
        o.addRect(rectOf(cand, it.w, it.h), it.owner, true);
      }
      return c;
    };
    const start = new Map<string, number>();
    const byKey = new Map(items.map((it) => [it.key, it]));
    for (const p of all) {
      const it = byKey.get(p.key);
      if (it) start.set(p.key, Math.max(0, it.cands.findIndex((c) => c.x === p.x && c.y === p.y)));
    }
    const before = total(start);
    const best = anneal(items, occ, ms);
    const after = total(best);
    for (const [k, i] of (after <= before ? best : start)) this.optimized.set(k, i);
    this.labelsDirty = true;
    this.invalidate(true);
    return { before, after: Math.min(before, after), labels: items.length };
  }

  /** encircle(..., label=): each shape's label. "auto" (the default) tries spots all
   *  round the shape, just outside it, and takes the emptiest: clear of other shapes,
   *  nodes and the labels placed so far, toward the outer edge of the graph, above
   *  when it's a tie. "top", "bottom", "left" and "right" fix the side (centered over
   *  the shape's own extreme, not its box); "center" sits on the middle of its nodes.
   *  Bigger groups choose first; hull labels go in before node labels, so nothing hides them. */
  private hullLabelPlacements(): LabelPlacement[] {
    const out: LabelPlacement[] = [];
    const shapes = this.hulls.map((h) => ({ h, rings: this.hullOutline(h) }))
      .filter((s) => s.rings.length && s.rings.some((r) => r.length));
    if (!shapes.some((s) => s.h.lb)) return out;
    // the middle of the whole drawing: "outward" points away from it
    let gx = 0, gy = 0, gn = 0;
    for (const n of this.nodes.values()) if (n.v) { gx += n.x + n.w / 2; gy += n.y + n.h / 2; gn++; }
    if (gn) { gx /= gn; gy /= gn; }
    const placed: Rect[] = [];
    const overlaps = (a: Rect, b: Rect) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
    const order = shapes.filter((s) => s.h.lb).sort((a, b) => b.h.nodes.length - a.h.nodes.length);
    for (const { h, rings } of order) {
      const pts = rings.flat();
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (const [x, y] of pts) {
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
      const shaped = !!h.lsh;
      const scale = LABEL_SCALE * 1.6 * (h.lz ?? 1);   // a group's name: a little larger than node labels
      const [tw, th] = this.measure(h.lb!);
      const w = tw * scale, hh = th * scale;
      const gap = (shaped ? 4 : 2.5) * (scale / LABEL_SCALE);
      const rect = (x: number, y: number, ax: number, ay: number): Rect => [x - ax * w, y - ay * hh, x - ax * w + w, y - ay * hh + hh];
      // the middle of the outline's points near one side (a band 12% deep): over the shape's own top, not its box's
      const mean = (keep: (p: [number, number]) => boolean, k: 0 | 1, all: number) => {
        const vs = pts.filter(keep).map((p) => p[k]);
        return vs.length ? vs.reduce((a, b) => a + b, 0) / vs.length : all;
      };
      const bw = (x1 - x0) * 0.12, bh = (y1 - y0) * 0.12;
      let x: number, y: number, ax: number, ay: number;
      const pos = h.lp ?? "auto";
      const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
      const at = this.hullLabelDrag?.i === h.i ? [this.hullLabelDrag.x - mx, this.hullLabelDrag.y - my] : h.la;
      if (at) {
        [x, y, ax, ay] = [mx + at[0], my + at[1], 0.5, 0.5];
      } else if (pos === "auto") {
        const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        const others = shapes.filter((s) => s.h !== h).map((s) => s.rings);
        const near = [...this.nodes.values()].filter((n) => n.v && n.x + n.w > x0 - 4 * w && n.x < x1 + 4 * w
          && n.y + n.h > y0 - 4 * hh && n.y < y1 + 4 * hh);
        const spread = Math.hypot(x1 - x0, y1 - y0) || 1;
        let best: [number, number, number, number] | null = null, bestCost = Infinity;
        for (let k = 0; k < 24; k++) {
          const t = (2 * Math.PI * k) / 24, dx = Math.cos(t), dy = Math.sin(t);
          // the shape's outermost point that way, and the label just beyond it
          let sx = cx, sy = cy, far = -Infinity;
          for (const [px, py] of pts) {
            const d = (px - cx) * dx + (py - cy) * dy;
            if (d > far) { far = d; sx = px; sy = py; }
          }
          const lax = 0.5 - 0.5 * dx, lay = 0.5 - 0.5 * dy;
          const lx = sx + dx * gap, ly = sy + dy * gap;
          const r = rect(lx, ly, lax, lay);
          const samples: [number, number][] = [];
          for (const fx of [0, 0.5, 1]) for (const fy of [0, 0.5, 1]) samples.push([r[0] + fx * (r[2] - r[0]), r[1] + fy * (r[3] - r[1])]);
          let cost = 0;
          for (const p of samples) {
            if (others.some((rs) => rs.some((ring) => inPolygon(p, ring)))) cost += 10;   // on another shape
            if (rings.some((ring) => inPolygon(p, ring))) cost += 4;                      // on its own shape
          }
          for (const n of near) if (overlaps(r, [n.x, n.y, n.x + n.w, n.y + n.h])) cost += 3;   // over a node
          for (const q of placed) if (overlaps(r, q)) cost += 40;                         // over another group's name
          // toward the outer edge of the drawing; above, when it's a tie
          const ox = (lx - gx) / spread, oy = (ly - gy) / spread;
          cost -= 2 * Math.hypot(ox, oy);
          cost += 0.3 * (dy + 1);
          if (cost < bestCost) { bestCost = cost; best = [lx, ly, lax, lay]; }
        }
        [x, y, ax, ay] = best!;
      } else {
        switch (pos) {
          case "bottom": [x, y, ax, ay] = [mean((p) => p[1] >= y1 - bh, 0, (x0 + x1) / 2), y1 + gap, 0.5, 0]; break;
          case "left": [x, y, ax, ay] = [x0 - gap, mean((p) => p[0] <= x0 + bw, 1, (y0 + y1) / 2), 1, 0.5]; break;
          case "right": [x, y, ax, ay] = [x1 + gap, mean((p) => p[0] >= x1 - bw, 1, (y0 + y1) / 2), 0, 0.5]; break;
          case "center": {
            const ns = h.nodes.map((id) => this.nodes.get(id)).filter((n): n is NodeRec => !!n && n.v);
            const cx = ns.length ? ns.reduce((a, n) => a + n.x + n.w / 2, 0) / ns.length : (x0 + x1) / 2;
            const cy = ns.length ? ns.reduce((a, n) => a + n.y + n.h / 2, 0) / ns.length : (y0 + y1) / 2;
            [x, y, ax, ay] = [cx, cy, 0.5, 0.5];
            break;
          }
          default: [x, y, ax, ay] = [mean((p) => p[1] <= y0 + bh, 0, (x0 + x1) / 2), y0 - gap, 0.5, 1];
        }
      }
      placed.push(rect(x, y, ax, ay));
      const ink = h.sc ?? darken(h.c);
      out.push({ key: `h${h.i}`, text: h.lb!, x, y, ax, ay, scale, color: h.lc ?? (this.bgDark ? this.labelColor : ink), rot: 0,
                 pill: shaped, box: h.lsh === "box", frame: shaped ? ink : undefined,
                 halo: h.lo !== false, haloAlways: true, priority: Infinity, w, h: hh });
    }
    return out;
  }

  private drawLabels() {
    const used = new Set<string>();
    const bg = this.app.renderer.background.color.toNumber();
    const pool = (map: Map<string, BitmapText>, layer: Container, style: object, key: string, text: string) => {
      let t = map.get(key);
      if (!t) {
        t = new BitmapText({ text, style });
        map.set(key, t);
        layer.addChild(t);
      } else if (t.text !== text) {
        t.text = text;
      }
      return t;
    };
    this.placements = this.layoutLabels();
    this.sharpView = "";            // labels moved or came: which are on screen, how sharp (sharpLabels)
    this.sdfScale = 0;
    for (const p of this.placements) {
      used.add(p.key);
      this.labelPriority.set(p.key, p.priority);
      const t = pool(this.labelPool, this.labels, this.sharp ? { ...LABEL_FONT, fontFamily: `${LABEL_FONT.fontFamily}-sdf` } : LABEL_FONT, p.key, p.text);
      const align = p.text.includes("\n") ? "center" : "left";
      if (t.style.align !== align) t.style.align = align;
      t.scale.set(p.scale);
      t.tint = p.color;
      t.anchor.set(p.ax, p.ay);
      t.position.set(p.x, p.y);
      t.rotation = p.rot;
      t.alpha = this.labelFade(p.key);
      if ((this.labelOutline || p.haloAlways) && p.halo) {
        const h = pool(this.haloPool, this.halos, this.sharp ? { ...HALO_STYLE, fontFamily: `${HALO_STYLE.fontFamily}-sdf` } : HALO_STYLE, p.key, p.text);
        if (h.style.align !== align) h.style.align = align;
        h.scale.set(p.scale);
        h.tint = bg;
        h.anchor.set(p.ax, p.ay);
        h.position.set(p.x, p.y);
        h.rotation = p.rot;
        h.alpha = t.alpha;
      }
      if (p.pill) {
        let g = this.pillPool.get(p.key);
        if (!g) {
          g = new Graphics();
          this.pillPool.set(p.key, g);
          this.pills.addChild(g);
        }
        const pad = 1.5 * (p.scale / LABEL_SCALE);
        g.clear();
        g.roundRect(-p.ax * p.w - pad, -p.ay * p.h - pad * 0.4, p.w + 2 * pad, p.h + pad * 0.8, p.box ? pad * 0.6 : (p.h + pad) / 2);
        g.fill({ color: bg, alpha: 0.85 });
        if (p.frame !== undefined) g.stroke({ width: 0.25 * (p.scale / LABEL_SCALE), color: p.frame, alpha: 0.9 });
        g.position.set(p.x, p.y);
        g.rotation = p.rot;
      }
    }
    const haloKeys = new Set(this.placements.filter((p) => p.halo && (this.labelOutline || p.haloAlways)).map((p) => p.key));
    for (const map of [this.labelPool, this.haloPool]) {
      for (const [key, t] of map) {
        if (!used.has(key) || (map === this.haloPool && !haloKeys.has(key))) {
          t.destroy();
          map.delete(key);
        }
      }
    }
    for (const [key, g] of this.pillPool) {
      if (!used.has(key)) {
        g.destroy();
        this.pillPool.delete(key);
      }
    }
    for (const key of this.labelPriority.keys()) if (!used.has(key)) this.labelPriority.delete(key);
    // leader lines for labels placed away from their node
    const lg = this.leaderG;
    lg.clear();
    let leaders = 0;
    for (const p of this.placements) {
      if (!p.leader) continue;
      lg.moveTo(p.leader[0], p.leader[1]).lineTo(p.leader[2], p.leader[3]);
      leaders++;
    }
    if (leaders) lg.stroke({ width: 0.6, color: this.labelColor, alpha: 0.55 });
    // constant screen size: each label's activation zoom (Been et al.)
    this.activation.clear();
    if (this.constantSize) {
      const list = this.placements.filter((p) => p.halo || p.pill).map((p) => ({
        key: p.key, priority: p.priority, ax: p.x, ay: p.y,
        box: [-p.ax * p.w * this.constantScale, -p.ay * p.h * this.constantScale,
          (1 - p.ax) * p.w * this.constantScale, (1 - p.ay) * p.h * this.constantScale] as Rect,
      }));
      this.activation = activationScales(list, Math.max(this.scale / 16, 1e-6));
    }
    this.sizeForZoom();
  }

  /** Constant-size labels: scale them against the zoom and show those whose
   *  activation zoom has been reached. Graph-sized labels: all shown. */
  private sizeForZoom() {
    this.sizedFor = this.scale;
    const z = this.scale || 1;
    for (const p of this.placements) {
      const t = this.labelPool.get(p.key);
      if (!t) continue;
      const act = this.activation.get(p.key);
      const k = this.constantSize && act !== undefined ? this.constantScale / z : 1;
      t.scale.set(p.scale * k);
      const h = this.haloPool.get(p.key);
      if (h) h.scale.set(p.scale * k);
      const pill = this.pillPool.get(p.key);
      if (pill) pill.scale.set(k);
      (t as unknown as { zoomHidden: boolean }).zoomHidden = (this.constantSize && act !== undefined && z < act) || this.belowLabelZoom(p.key);
    }
  }

  /** Hide labels that would overlap a higher-priority (bigger node's) label at this zoom. */
  private cullLabels() {
    this.cullScale = this.scale;
    const setVis = (key: string, t: BitmapText, v: boolean) => {
      t.visible = v;
      const h = this.haloPool.get(key);
      if (h) h.visible = v;
      const pill = this.pillPool.get(key);
      if (pill) pill.visible = v;
    };
    const zoomHidden = (t: BitmapText) => !!(t as unknown as { zoomHidden?: boolean }).zoomHidden;
    if (!this.labelCull) {
      for (const [key, t] of this.labelPool) if (t.visible === zoomHidden(t)) setVis(key, t, !zoomHidden(t));
      return;
    }
    const s = this.scale, CELL = 96;
    const grid = new Map<number, number[][]>();
    const by = this.cullBy, pad = this.cullPad;
    // with by=, nodes with a value outrank those without, which outrank edge labels
    const pri = (k: string) => by ? (by.has(k) ? by.get(k)! : k[0] === "n" ? -1e300 : -Infinity) : this.labelPriority.get(k) ?? 0;
    const keys = [...this.labelPool.keys()].sort((p, q) => pri(q) - pri(p));
    for (const key of keys) {
      const t = this.labelPool.get(key)!;
      if (zoomHidden(t)) {
        setVis(key, t, false);
        continue;
      }
      const w = t.width * s, h = t.height * s;
      let x0 = t.x * s - t.anchor.x * w - pad, y0 = t.y * s - t.anchor.y * h - pad, x1 = x0 + w + 2 * pad, y1 = y0 + h + 2 * pad;
      if (t.rotation) {      // a turned label: the box around its turned corners
        const c = Math.cos(t.rotation), si = Math.sin(t.rotation), px = t.x * s, py = t.y * s;
        const xs: number[] = [], ys: number[] = [];
        for (const [u, v] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) {
          xs.push(px + (u - px) * c - (v - py) * si);
          ys.push(py + (u - px) * si + (v - py) * c);
        }
        [x0, y0, x1, y1] = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
      }
      const cx0 = Math.floor(x0 / CELL), cx1 = Math.floor(x1 / CELL), cy0 = Math.floor(y0 / CELL), cy1 = Math.floor(y1 / CELL);
      let clash = false;
      for (let cx = cx0; cx <= cx1 && !clash; cx++) {
        for (let cy = cy0; cy <= cy1 && !clash; cy++) {
          for (const r of grid.get(cx * 1_000_003 + cy) ?? []) {
            if (x0 < r[2] && r[0] < x1 && y0 < r[3] && r[1] < y1) { clash = true; break; }
          }
        }
      }
      setVis(key, t, !clash);
      if (clash) continue;
      const rect = [x0, y0, x1, y1];
      for (let cx = cx0; cx <= cx1; cx++) {
        for (let cy = cy0; cy <= cy1; cy++) {
          const k = cx * 1_000_003 + cy;
          const list = grid.get(k);
          if (list) list.push(rect);
          else grid.set(k, [rect]);
        }
      }
    }
  }

  /** Replace the selection: these nodes, and these edges (none unless given). */
  setSelection(ids: Iterable<number>, edges: Iterable<number> = [], hulls: Iterable<number> = []) {
    this.selection.clear();
    for (const id of ids) if (this.nodes.has(id)) this.selection.add(id);
    this.edgeSelection.clear();
    for (const id of edges) if (this.edges.has(id)) this.edgeSelection.add(id);
    this.hullSelection.clear();
    for (const id of hulls) if (this.hulls.some((h) => h.i === id)) this.hullSelection.add(id);
    this.selChanged();
  }

  /** Add or remove one shape; returns the selected shapes. */
  toggleHullSelected(id: number): number[] {
    if (this.hullSelection.has(id)) this.hullSelection.delete(id);
    else this.hullSelection.add(id);
    this.selChanged();
    return [...this.hullSelection];
  }

  /** Add or remove one edge; returns the selected edges. */
  toggleEdgeSelected(id: number): number[] {
    if (this.edgeSelection.has(id)) this.edgeSelection.delete(id);
    else this.edgeSelection.add(id);
    this.selChanged();
    return [...this.edgeSelection];
  }

  /** selectionStyle(dim=, hideLabels=): 1 for a node (or an edge, by its ends) that keeps
   *  its look, the fade for the rest while something is selected */
  private selFade(a: number, b?: number): number {
    const { dim, hideLabels } = this.selStyle;
    if ((dim >= 1 && !hideLabels) || !this.selection.size) return 1;
    const inside = this.selection.has(a) && (b === undefined || this.selection.has(b));
    return inside ? 1 : Math.min(dim, 0.999);
  }

  private selChanged() {
    if (this.selStyle.dim < 1 || this.selStyle.hideLabels) this.invalidate(true);
    this.drawOverlay();
  }

  /** Add or remove one node; returns the new selection. */
  toggleSelected(id: number): number[] {
    if (this.selection.has(id)) this.selection.delete(id);
    else this.selection.add(id);
    this.selChanged();
    return [...this.selection];
  }

  private drawOverlay() {
    this.needsRender = true;
    const g = this.overlay;
    g.clear();
    const px = 1 / this.scale;
    for (const id of this.selection) {
      const n = this.nodes.get(id);
      if (!n) {
        this.selection.delete(id);
        continue;
      }
      const d = this.standIn(n);
      if (!d) continue;
      const grow = 2.5 * px;
      shape(g, { ...d, x: d.x - grow, y: d.y - grow, w: d.w + 2 * grow, h: d.h + 2 * grow });
    }
    // one stroke for all: this runs every frame the view moves, and a stroke per item is slow for thousands
    if (this.selection.size) g.stroke({ width: this.selStyle.width * px, color: this.selStyle.color, alpha: 1 });
    // selected shapes: their outline in the selection color
    for (const id of this.hullSelection) {
      const h = this.hulls.find((x) => x.i === id);
      if (!h) {
        this.hullSelection.delete(id);
        continue;
      }
      for (const ring of this.hullOutline(h)) {
        g.poly(ring.flat());
        g.stroke({ width: Math.max(3, this.selStyle.width + 1) * px, color: this.selStyle.color, alpha: 0.9 });
      }
    }
    // selected edges: a band in the selection color along the edge (straight, center to center)
    for (const id of this.edgeSelection) {
      const e = this.edges.get(id), a = e && this.nodes.get(e.s), b = e && this.nodes.get(e.t);
      if (!e || !a || !b) {
        this.edgeSelection.delete(id);
        continue;
      }
      if (!this.shownEdge(e, a, b)) continue;
      g.moveTo(a.x + a.w / 2, a.y + a.h / 2).lineTo(b.x + b.w / 2, b.y + b.h / 2);
    }
    if (this.edgeSelection.size) g.stroke({ width: Math.max(5, this.selStyle.width + 3) * px, color: this.selStyle.color, alpha: 0.6, cap: "round" });
    const df = this.dragOverlay;
    if (df?.ring) {
      g.circle(df.ring.x, df.ring.y, df.ring.r);
      g.fill({ color: df.ring.color ?? SELECT, alpha: 0.07 });
      g.stroke({ width: 2 * px, color: df.ring.color ?? SELECT, alpha: 0.85 });
    }
    if (df?.line) {
      const [x1, y1, x2, y2] = df.line;
      g.moveTo(x1, y1).lineTo(x2, y2);
      g.stroke({ width: 2 * px, color: SELECT, alpha: 0.9 });
      const len = Math.hypot(x2 - x1, y2 - y1);
      if (df.arrow && len > 1) {
        // the tip sits on the target's ring when snapped, else at the pointer
        const back = Math.min(df.ring?.r ?? 0, len / 2), ux = (x2 - x1) / len, uy = (y2 - y1) / len;
        const tx = x2 - ux * back, ty = y2 - uy * back, s = 10 * px;
        g.poly([tx, ty, tx - ux * s - uy * s * 0.5, ty - uy * s + ux * s * 0.5, tx - ux * s + uy * s * 0.5, ty - uy * s - ux * s * 0.5]);
        g.fill({ color: SELECT, alpha: 0.9 });
        if (df.arrowStart !== undefined) {
          const b2 = Math.min(df.arrowStart, len / 2), sx = x1 + ux * b2, sy = y1 + uy * b2;
          g.poly([sx, sy, sx + ux * s - uy * s * 0.5, sy + uy * s + ux * s * 0.5, sx + ux * s + uy * s * 0.5, sy + uy * s - ux * s * 0.5]);
          g.fill({ color: SELECT, alpha: 0.9 });
        }
      }
    }
    if (this.notePreview) {
      const [x1, y1, x2, y2] = this.notePreview;
      g.moveTo(x1, y1).lineTo(x2, y2);
      g.stroke({ width: 1.5 * px, color: SELECT, alpha: 0.9 });
      g.circle(x2, y2, 3 * px).fill({ color: SELECT, alpha: 0.9 });
    }
    const m = this.marquee;
    if (m && m.pts.length >= 4) {
      if (m.mode === "box") {
        const [x0, y0, x1, y1] = [m.pts[0], m.pts[1], m.pts[m.pts.length - 2], m.pts[m.pts.length - 1]];
        g.rect(Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0));
      } else {
        g.poly(m.pts);
      }
      g.fill({ color: SELECT, alpha: 0.08 });
      g.stroke({ width: 1.25 * px, color: SELECT, alpha: 0.9 });
    }
    // a hull hovered in the console: its outline, traced in the highlight color
    for (const h of this.hulls) {
      if (!this.hl.hulls.has(h.i)) continue;
      for (const r of this.hullOutline(h)) {
        g.poly(r.flat());
        g.fill({ color: this.hoverStyle.color, alpha: 0.12 });
        g.stroke({ width: 3 * px, color: this.hoverStyle.color, alpha: 1, join: "round" });
      }
    }
    if (!this.hl.nodes.size && !this.hl.edges.size) return;
    // hidden elements hovered elsewhere (console, table, chart): a ghost, dashed, so it's clear they're there
    const dash = 5 * px, gap = 4 * px;
    const ghostNode = (n: NodeRec, grow: number) => {
      // at least 14 screen pixels across, so a tiny hidden node still reads as a dashed shape
      const min = 14 * px, w = Math.max(n.w + 2 * grow, min), h = Math.max(n.h + 2 * grow, min);
      const o = outlinePoints({ s: n.s, x: n.x + n.w / 2 - w / 2, y: n.y + n.h / 2 - h / 2, w, h });
      g.poly(o);
      g.fill({ color: this.hoverStyle.color, alpha: 0.08 });
      let per = 0;
      for (let k = 0; k < o.length; k += 2) per += Math.hypot(o[(k + 2) % o.length] - o[k], o[(k + 3) % o.length] - o[k + 1]);
      const d = Math.min(dash, per / 14);
      dashed(g, o, true, d, d * 0.8);
      g.stroke({ width: 1.75 * px, color: this.hoverStyle.color, alpha: 0.95 });
    };
    for (const id of this.hl.edges) {
      const e = this.edges.get(id);
      const a = e && this.nodes.get(e.s), b = e && this.nodes.get(e.t);
      if (!e || !a || !b || this.shownEdge(e, a, b)) continue;
      const p = a === b ? outlinePoints({ x: a.x, y: a.y - Math.max(a.w, a.h) * 1.2, w: Math.max(a.w, a.h) * 1.2, h: Math.max(a.w, a.h) * 1.2, s: 2 })
        : this.edgePoints(e, a, b);
      dashed(g, p, a === b, dash, gap);
      g.stroke({ width: Math.max(e.w, 2 * px), color: this.hoverStyle.color, alpha: 0.9 });
    }
    for (const id of this.hl.nodes) {
      const n = this.nodes.get(id);
      if (n && !this.shown(n)) ghostNode(n, 0);
    }
    for (const id of this.hl.edges) {
      const e = this.edges.get(id);
      const a = e && this.nodes.get(e.s), b = e && this.nodes.get(e.t);
      if (!e || !a || !b || !this.shownEdge(e, a, b)) continue;
      this.edgePath(g, e, a, b);
      g.stroke({ width: Math.max(e.w + 2 * px, 3 * px), color: this.hoverStyle.color, alpha: 0.9, cap: "round" });
      // its edgemark again, over the highlight (which would hide it), a little larger
      if (e.mk) this.drawPrims(g, this.edgeMarkPrims({ ...e, mc: undefined, mz: (e.mz ?? 1) * 1.25 }, a, b, this.hoverStyle.color, 0.95));
    }
    // a highlighted edge also marks its two endpoints, so it's obvious where it ends
    const ends = new Set<number>();
    for (const id of this.hl.edges) {
      const e = this.edges.get(id);
      if (e && !this.hl.nodes.has(e.s)) ends.add(e.s);
      if (e && !this.hl.nodes.has(e.t)) ends.add(e.t);
    }
    for (const id of ends) {
      const n = this.nodes.get(id);
      if (n && !this.shown(n) && !this.hl.nodes.has(id)) ghostNode(n, 0);
      if (!this.shown(n)) continue;
      // the node's own shape, grown so tiny nodes (under 18 screen pixels) are still easy to spot
      const grow = Math.max(6 * px, (18 * px - Math.min(n.w, n.h)) / 2);
      shape(g, { ...n, x: n.x - grow, y: n.y - grow, w: n.w + 2 * grow, h: n.h + 2 * grow });
      g.fill({ color: this.hoverStyle.color, alpha: 0.22 });
      g.stroke({ width: 3 * px, color: this.hoverStyle.color, alpha: 1 });
    }
    for (const id of this.hl.nodes) {
      const n = this.nodes.get(id);
      if (!this.shown(n)) continue;
      const grow = 3 * px;
      shape(g, { ...n, x: n.x - grow, y: n.y - grow, w: n.w + 2 * grow, h: n.h + 2 * grow });
      g.stroke({ width: this.hoverStyle.width * px, color: this.hoverStyle.color, alpha: 1 });
    }
  }

  // ---- hit testing & input ----------------------------------------------------
  hitTest(sx: number, sy: number): Hit {
    const { x, y } = this.toWorld(sx, sy);
    const slop = 3 / this.scale;
    for (let i = this.order.length - 1; i >= 0; i--) {
      const n = this.nodes.get(this.order[i]);
      if (!this.shown(n) || !inShape(n, x, y, slop)) continue;
      return { kind: "n", id: n.i };
    }
    // tiny nodes: the nearest center within 6 screen px still counts (before the edges that end there)
    let near = -1, nearD = 6 / this.scale;
    for (const n of this.nodes.values()) {
      if (!this.shown(n)) continue;
      const d = Math.hypot(x - n.x - n.w / 2, y - n.y - n.h / 2);
      if (d < nearD) { nearD = d; near = n.i; }
    }
    if (near >= 0) return { kind: "n", id: near };
    let best: Hit = null;
    let bestD = Infinity;
    const tolMin = 4 / this.scale;
    for (const e of this.edges.values()) {
      const a = this.nodes.get(e.s), b = this.nodes.get(e.t);
      if (!a || !b || !this.shownEdge(e, a, b) || a === b || this.mergedAway.has(e.i)) continue;
      const grouped = this.pairOf.has(e.i);
      if (!e.b) {
        // quick reject: a curve bows at most half its length away from the chord
        const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
        const reach = (this.curvature > 0 || grouped || e.k ? Math.hypot(bx - ax, by - ay) * 0.55 : 0) + Math.max(e.w / 2, tolMin);
        if (x < Math.min(ax, bx) - reach || x > Math.max(ax, bx) + reach || y < Math.min(ay, by) - reach || y > Math.max(ay, by) + reach) continue;
        if (!this.curvature && !grouped && !e.k && segDist(x, y, ax, ay, bx, by) > reach) continue;
      }
      const p = this.edgePoints(e, a, b);
      let d = Infinity;
      for (let k = 0; k + 3 < p.length; k += 2) d = Math.min(d, segDist(x, y, p[k], p[k + 1], p[k + 2], p[k + 3]));
      const tol = Math.max((this.drawRec(e)?.w ?? e.w) / 2, 4 / this.scale);
      if (d < tol && d < bestD) {
        bestD = d;
        best = { kind: "e", id: e.i };
      }
    }
    return best;
  }

  /** The cursor for the pointer resting (not dragging) over hit, given the
   *  click tool and the keys held: in Select, the arrow over a node or edge,
   *  the hand over the background (drag pans), + with Shift or Alt (drag
   *  draws a box or lasso). The other tools: + over the background, the
   *  pointing hand over a node they act on. */
  private currentTool(): string {
    return this.app.canvas.closest<HTMLElement>("[data-tool]")?.dataset.tool ?? "select";
  }

  private restCursor(hit: Hit, shift: boolean, alt: boolean): string {
    const tool = this.currentTool();
    if (this.spaceDown) return "grab";
    if (tool === "note") return "crosshair";
    if (this.dragSelects) return "crosshair";              // Cluster: every drag is a lasso
    if (tool === "lens") return "crosshair";
    if (tool === "path" || tool === "heat" || tool === "paint") return hit?.kind === "n" ? "pointer" : "crosshair";
    if (hit && !shift) return "default";
    return shift || alt ? "crosshair" : "grab";
  }

  private bindInput() {
    const el = this.app.canvas;
    const typing = (t: EventTarget | null) => !!(t as HTMLElement | null)?.closest?.(".cm-editor, input, textarea, select, [contenteditable=true], dialog");
    // where the pointer rests, so the cursor can follow Shift / Alt / Space without a move
    let rest: { sx: number; sy: number; hit: Hit } | null = null;
    let dragging = false;
    const setRestCursor = (shift: boolean, alt: boolean) => {
      if (!rest || dragging) return;
      el.style.cursor = this.restCursor(rest.hit, shift, alt);
    };
    window.addEventListener("keydown", (ev) => {
      if (ev.code === "Space" && this.dragSelects && !typing(ev.target)) {
        this.spaceDown = true;
        ev.preventDefault();
      }
      if (ev.key === "Shift" || ev.key === "Alt" || ev.code === "Space") setRestCursor(ev.shiftKey, ev.altKey);
    });
    // the view from the keyboard: +/− zoom, 0 fits, arrows pan, Shift+arrows nudge the selection, Cmd/Ctrl+A selects all
    // (a handler that took the key first, like the Neighborhood tool's +/−, prevents its default)
    window.addEventListener("keydown", (ev) => {
      if (ev.defaultPrevented || ev.altKey || typing(ev.target) || !el.offsetParent   // a hidden view (a closed side-by-side pane) leaves keys to the shown one
        || (ev.target as HTMLElement | null)?.closest?.("[role=menu], [role=menubar], [role=tablist], [role=listbox], [role=dialog]")) return;
      const mod = ev.metaKey || ev.ctrlKey;
      if (mod) {
        if (ev.key.toLowerCase() !== "a" || ev.shiftKey) return;
        ev.preventDefault();
        this.setSelection([...this.nodes.values()].filter((n) => n.v).map((n) => n.i));
        this.events.selected([...this.selection]);
        return;
      }
      const r = el.getBoundingClientRect();
      const arrow = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] } as Record<string, number[]>)[ev.key];
      if (ev.key === "+" || ev.key === "=") zoomAt(r.width / 2, r.height / 2, 1.25);
      else if (ev.key === "-" || ev.key === "_") zoomAt(r.width / 2, r.height / 2, 0.8);
      else if (ev.key === "0") this.center();
      else if (arrow && ev.shiftKey) {
        if (!this.selection.size) return;
        for (const id of this.selection) {
          const n = this.nodes.get(id);
          if (n) this.events.moved(id, n.x + (arrow[0] * 10) / this.scale, n.y + (arrow[1] * 10) / this.scale);
        }
      } else if (arrow) {
        this.tween = null;
        this.fitted = null;
        this.world.position.set(this.world.x - arrow[0] * 60, this.world.y - arrow[1] * 60);
        this.drawOverlay();
      } else return;
      ev.preventDefault();
    });
    window.addEventListener("keyup", (ev) => {
      if (ev.code === "Space" && this.spaceDown) this.spaceDown = false;
      if (ev.key === "Shift" || ev.key === "Alt" || ev.code === "Space") setRestCursor(ev.shiftKey, ev.altKey);
    });
    // a tool change (data-tool on the graph) changes the cursor too
    const graphEl = el.closest<HTMLElement>("[data-tool]") ?? el.parentElement;
    if (graphEl) new MutationObserver(() => setRestCursor(false, false)).observe(graphEl, { attributes: true, attributeFilter: ["data-tool"] });
    let drag: { mode: "pan" | "node" | "box" | "lasso" | "note" | "drawing" | "hlabel"; id?: number; hit: Hit; lx: number; ly: number; moved: boolean; add?: boolean; tool?: boolean;
      beh?: DragBehaviour | null; frame?: DragFrame; saved?: Map<number, [number, number]>; grab?: [number, number];
      /** note: where it started; drawing: the grab point; hlabel: the label's middle less the grab point */
      from?: [number, number];
      /** pressed on this shape: a click selects its nodes */
      hull?: number; still?: boolean;
      /** bundled edges at the dragged nodes: their bends and both ends' centers at the press */
      bends?: Map<number, [number[], number, number, number, number]> } | null = null;
    const local = (ev: PointerEvent | WheelEvent | MouseEvent) => {
      const r = el.getBoundingClientRect();
      return { sx: ev.clientX - r.left, sy: ev.clientY - r.top };
    };
    const zoomAt = (sx: number, sy: number, factor: number) => {
      this.tween = null;
      this.fitted = null;
      const before = this.toWorld(sx, sy);
      const s = Math.min(Math.max(this.scale * factor, 0.005), 200);
      this.world.scale.set(s);
      this.world.position.set(sx - before.x * s, sy - before.y * s);
      this.drawOverlay();
    };
    // the press that started the drag (moved: total distance from it, so slow drags count), and the click count for double-clicks
    const press = { sx: 0, sy: 0, pid: -1, clicks: 0 };
    // pointer events carry no click count (detail is 0); the mouse events that follow them do
    el.addEventListener("mousedown", (ev) => (press.clicks = ev.detail));
    // pointers down (touch): two of them pinch-zoom and pan around their midpoint
    const pointers = new Map<number, { sx: number; sy: number }>();
    let pinch: { d: number; mx: number; my: number } | null = null;
    const pinchAt = () => {
      const [a, b] = [...pointers.values()];
      return { d: Math.hypot(a.sx - b.sx, a.sy - b.sy), mx: (a.sx + b.sx) / 2, my: (a.sy + b.sy) / 2 };
    };
    const ext = (ev: PointerEvent) => ev.shiftKey || ev.metaKey || ev.ctrlKey;
    // the second click of a double-click is the dblclick's: it does not toggle again
    const click = (hit: Hit, ev: PointerEvent) => {
      if (press.clicks < 2) {
        const { sx, sy } = local(ev);
        const grp = hit ? null : this.zoomGroupAt(sx, sy);
        if (grp !== null && this.currentTool() === "select") return this.clickGroup(grp, ext(ev));
        this.events.click(hit, ext(ev), ev.altKey, this.toWorld(sx, sy),
          ev.altKey ? "alt" : ev.metaKey || ev.ctrlKey ? "ctrl" : ev.shiftKey ? "shift" : "");
      }
    };
    const savedPos = (id: number) => {
      const m = new Map<number, [number, number]>();
      for (const i of this.selection.has(id) ? this.selection : [id]) {
        const n = this.nodes.get(i);
        if (n) m.set(i, [n.x, n.y]);
      }
      return m;
    };
    this.cancelDrag = () => {
      if (!drag && !pinch) return false;
      if (drag?.saved && (drag.beh || drag.moved)) {
        this.restoreDrag(drag.saved, drag.bends);
        if (!drag.beh) {
          this.holding.clear();
          this.events.held?.([...drag.saved].flatMap(([i, [x, y]]) => [i, x, y]), true);
        }
      }
      if (drag?.beh) this.events.dragHint?.(null);
      this.dragOverlay = null;
      this.marquee = null;
      this.notePreview = null;
      this.drawingDrag = null;
      this.hullLabelDrag = null;
      this.invalidate(true);
      this.drawOverlay();
      drag = null;
      pinch = null;
      dragging = false;
      return true;
    };
    // touch and pen: a long press (still, half a second) opens the context menu, as a right-click does
    let longPress = 0, longAt = [0, 0], menuAt = 0;
    const stopLong = () => {
      clearTimeout(longPress);
      longPress = 0;
    };
    el.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0) return;
      const { sx, sy } = local(ev);
      stopLong();
      if (ev.pointerType !== "mouse" && ev.isPrimary) {
        longAt = [ev.clientX, ev.clientY];
        longPress = window.setTimeout(() => {
          longPress = 0;
          if (pinch || drag?.moved) return;
          navigator.vibrate?.(10);
          el.dispatchEvent(new MouseEvent("contextmenu", { clientX: longAt[0], clientY: longAt[1], bubbles: true, cancelable: true }));
          menuAt = performance.now();
        }, 500);
      }
      if (ev.isPrimary) {
        pointers.clear();
        pinch = null;
      }
      pointers.set(ev.pointerId, { sx, sy });
      if (pointers.size > 1) {
        // a second finger pinches, unless the first is already moving something other than the view
        if (pointers.size === 2 && (!drag || drag.mode === "pan" || !drag.moved)) {
          this.cancelDrag();
          pinch = pinchAt();
          dragging = true;
          el.setPointerCapture(ev.pointerId);
        }
        return;
      }
      Object.assign(press, { sx, sy, pid: ev.pointerId, clicks: 1 });
      dragging = true;
      const hit = this.hitTest(sx, sy);
      this.tween = null;
      this.fitted = null;
      el.setPointerCapture(ev.pointerId);
      // with a selecting tool on, a drag draws its lasso even when it starts on a node
      const toolDrag = this.dragSelects !== null && !this.spaceDown;
      // Alt-drag from a node that has a drag (connect an edge) does that; elsewhere Shift/Alt draw a box/lasso, on nodes too
      const altBeh = ev.altKey && !ev.shiftKey && hit?.kind === "n" && !toolDrag ? this.events.dragBehaviour?.(hit.id, true) ?? null : null;
      if (toolDrag || (!altBeh && (ev.shiftKey || ev.altKey))) {
        // shift-drag: box, alt-drag: lasso (add Cmd/Ctrl to extend the selection)
        const w = this.toWorld(sx, sy);
        const mode = ev.altKey ? "lasso" : ev.shiftKey ? "box" : this.dragSelects!;
        drag = { mode, hit, lx: sx, ly: sy, moved: false, add: ev.metaKey || ev.ctrlKey, tool: toolDrag };
        this.marquee = { mode, pts: [w.x, w.y] };
        el.style.cursor = "crosshair";
        return;
      }
      const tool = this.currentTool();
      if (tool === "note") {
        const w = this.toWorld(sx, sy);
        drag = { mode: "note", hit, lx: sx, ly: sy, moved: false, from: [w.x, w.y] };
        el.style.cursor = "crosshair";
        return;
      }
      if (!hit && tool === "select") {
        // drawings, then shapes' labels, then the shapes themselves
        const w = this.toWorld(sx, sy);
        const di = this.drawingAt(sx, sy);
        const lb = di === null ? this.hullLabelAt(sx, sy) : null;
        if (di !== null || lb) {
          drag = di !== null ? { mode: "drawing", id: di, hit, lx: sx, ly: sy, moved: false, from: [w.x, w.y] }
            : { mode: "hlabel", id: lb!.id, hit, lx: sx, ly: sy, moved: false, from: [lb!.cx - w.x, lb!.cy - w.y] };
          el.style.cursor = "move";
          return;
        }
        const hu = this.hullBodyAt(sx, sy);
        if (hu !== null) {
          // a shape whose nodes are all selected drags them; otherwise the drag pans and a click selects them
          const members = (this.hulls.find((h) => h.i === hu)?.nodes ?? []).filter((id) => this.nodes.get(id)?.v);
          const owned = members.length > 0 && members.every((id) => this.selection.has(id));
          drag = owned ? { mode: "node", id: members[0], hit, lx: sx, ly: sy, moved: false, hull: hu, saved: savedPos(members[0]) }
            : { mode: "pan", hit, lx: sx, ly: sy, moved: false, hull: hu };
          el.style.cursor = owned ? "move" : "grabbing";
          return;
        }
      }
      // Edit mode: pressing an edge in its outer thirds picks up that end (a drag moves it to another node)
      if (this.selectEdges && hit?.kind === "e") {
        const e = this.edges.get(hit.id), a = e && this.nodes.get(e.s), b = e && this.nodes.get(e.t);
        if (e && a && b) {
          const w = this.toWorld(sx, sy), ax = a.x + a.w / 2, ay = a.y + a.h / 2, dx = b.x + b.w / 2 - ax, dy = b.y + b.h / 2 - ay;
          const t = ((w.x - ax) * dx + (w.y - ay) * dy) / (dx * dx + dy * dy || 1);
          const end = t < 1 / 3 ? a : t > 2 / 3 ? b : null;
          const beh = end ? this.events.edgeEndDrag?.(hit.id, end.i) ?? null : null;
          if (end && beh) {
            drag = { mode: "node", id: end.i, hit, lx: sx, ly: sy, moved: false, beh, grab: [end.w / 2, end.h / 2], saved: new Map([[end.i, [end.x, end.y]]]) };
            el.style.cursor = "crosshair";
            return;
          }
        }
      }
      drag = hit?.kind === "n"
        ? { mode: "node", id: hit.id, hit, lx: sx, ly: sy, moved: false, saved: savedPos(hit.id) }
        : { mode: "pan", hit, lx: sx, ly: sy, moved: false, still: this.selectEdges && hit?.kind === "e" };
      // the Brush paints a shape it clicks (hullClick on release)
      if (!hit && tool === "paint") drag.hull = this.hullBodyAt(sx, sy) ?? undefined;
      if (drag.mode === "node" && (altBeh || !(this.selection.has(hit!.id) && this.selection.size > 1))) {
        const beh = altBeh ?? this.events.dragBehaviour?.(hit!.id, false) ?? null;
        if (beh) {
          const n = this.nodes.get(hit!.id)!;
          const w = this.toWorld(sx, sy);
          drag.beh = beh;
          drag.grab = [w.x - n.x, w.y - n.y];   // keep the grab point under the pointer
          drag.saved = new Map([[n.i, [n.x, n.y]]]);
        }
      }
      // Edit mode: an edge isn't dragged (nor does a drag from it pan), it is only clicked
      el.style.cursor = drag.still ? "" : drag.mode === "pan" ? "grabbing" : "move";
    });
    el.addEventListener("pointermove", (ev) => {
      if (longPress && Math.hypot(ev.clientX - longAt[0], ev.clientY - longAt[1]) > 8) stopLong();
      const { sx, sy } = local(ev);
      const p = pointers.get(ev.pointerId);
      if (p) Object.assign(p, { sx, sy });
      if (pinch) {
        if (pointers.size < 2) return;
        const q = pinchAt();
        this.world.position.set(this.world.x + q.mx - pinch.mx, this.world.y + q.my - pinch.my);
        zoomAt(q.mx, q.my, pinch.d > 0 && q.d > 0 ? q.d / pinch.d : 1);
        pinch = q;
        return;
      }
      if (drag) {
        if (ev.pointerId !== press.pid) return;
        const dx = sx - drag.lx, dy = sy - drag.ly;
        drag.lx = sx; drag.ly = sy;
        const was = drag.moved;
        drag.moved ||= Math.hypot(sx - press.sx, sy - press.sy) > 3;
        if (drag.moved && !was && drag.mode === "node") this.events.dragStart?.();
        if (drag.mode === "box" || drag.mode === "lasso") {
          const w = this.toWorld(sx, sy);
          const pts = this.marquee!.pts;
          if (drag.mode === "box") pts.splice(2, 2, w.x, w.y);
          else pts.push(w.x, w.y);
          this.drawOverlay();
        } else if (drag.mode === "note" || drag.mode === "drawing" || drag.mode === "hlabel") {
          if (!drag.moved) return;
          const w = this.toWorld(sx, sy), [fx, fy] = drag.from!;
          if (drag.mode === "note") {
            this.notePreview = [fx, fy, w.x, w.y];
            this.drawOverlay();
          } else if (drag.mode === "drawing") {
            this.drawingDrag = { i: drag.id!, dx: w.x - fx, dy: w.y - fy };
            this.invalidate();
          } else {
            this.hullLabelDrag = { i: drag.id!, x: w.x + fx, y: w.y + fy };
            this.invalidate(true);
          }
        } else if (drag.mode === "pan") {
          if (drag.still) return;
          this.world.position.set(this.world.x + dx, this.world.y + dy);
          this.needsRender = true;
        } else if (drag.beh) {
          if (!drag.moved) return;
          const w = this.toWorld(sx, sy);
          const f = drag.beh.move(w.x - drag.grab![0], w.y - drag.grab![1]);
          drag.frame = f;
          this.showDragFrame(drag.id!, f, drag.saved!);
          this.warpBends(drag.bends = this.bendsAt(drag.saved!, drag.bends));
          this.events.dragHint?.(f.hint ?? null);
        } else {
          // dragging a selected node moves the whole selection (saved at the press), from where each started
          if (!drag.moved) return;
          const pos: number[] = [];
          for (const [id, [x0, y0]] of drag.saved!) {
            const n = this.nodes.get(id);
            if (!n) continue;
            n.x = x0 + (sx - press.sx) / this.scale;
            n.y = y0 + (sy - press.sy) / this.scale;
            pos.push(n.i, n.x, n.y);
            this.holding.add(n.i);
          }
          if (this.lombardi) this.refitArcs(drag.saved!.keys());
          this.warpBends(drag.bends = this.bendsAt(drag.saved!, drag.bends));
          this.invalidate(true);
          this.events.held?.(pos, false);
        }
        return;
      }
      // hover hit tests: at most one per frame
      const first = !hoverEv;
      hoverEv = ev;
      if (first) requestAnimationFrame(hoverNow);
    });
    let hoverEv: PointerEvent | null = null;
    const hoverNow = () => {
      const ev = hoverEv;
      hoverEv = null;
      if (!ev || drag) return;
      const { sx, sy } = local(ev);
      const hit = this.hitTest(sx, sy);
      rest = { sx, sy, hit };
      el.style.cursor = this.restCursor(hit, ev.shiftKey, ev.altKey);
      // a drawing or a shape's label can be dragged
      if (!hit && !ev.shiftKey && !ev.altKey && this.currentTool() === "select" && !this.dragSelects
        && (this.drawingAt(sx, sy) !== null || this.hullLabelAt(sx, sy) || this.overSelectedHull(sx, sy))) el.style.cursor = "move";
      this.events.hover(hit, ev.clientX, ev.clientY);
      const grp = hit ? null : this.zoomGroupAt(sx, sy);
      const zg = grp === null ? undefined : this.zgTree?.zg.groups[grp];
      if (zg) el.style.cursor = "zoom-in";
      this.events.groupHover?.(zg ? { name: zg.name, members: zg.n.length } : null, ev.clientX, ev.clientY);
    };
    const afterDrag = (ev: PointerEvent) => {
      const { sx, sy } = local(ev);
      const r = el.getBoundingClientRect();
      if (sx < 0 || sy < 0 || sx > r.width || sy > r.height) {
        rest = null;
        el.style.cursor = "";
        return;
      }
      rest = { sx, sy, hit: this.hitTest(sx, sy) };
      el.style.cursor = this.restCursor(rest.hit, ev.shiftKey, ev.altKey);
    };
    const end = (ev: PointerEvent) => {
      pointers.delete(ev.pointerId);
      if (pinch || ev.pointerId !== press.pid) {
        // a pinch ends when a finger lifts; a finger that started nothing ends nothing
        if (pinch && pointers.size < 2) {
          pinch = null;
          dragging = false;
        }
        if (el.hasPointerCapture(ev.pointerId)) el.releasePointerCapture(ev.pointerId);
        return;
      }
      if (drag && (drag.mode === "note" || drag.mode === "drawing" || drag.mode === "hlabel")) {
        const { sx, sy } = local(ev);
        const w = this.toWorld(sx, sy);
        if (drag.mode === "note") {
          this.notePreview = null;
          this.drawOverlay();
          const at = this.hitTest(sx, sy);
          this.events.note?.(drag.from!, drag.moved ? [w.x, w.y] : null,
            drag.hit, drag.moved ? at : null);
        } else if (!drag.moved) {
          click(null, ev);
        } else if (drag.mode === "drawing" && this.drawingDrag) {
          // shown moved until the change comes back (setOverlay clears it)
          this.events.drawingMoved?.(drag.id!, this.drawingDrag.dx, this.drawingDrag.dy);
        } else if (drag.mode === "hlabel" && this.hullLabelDrag) {
          const [cx, cy] = this.hullCentre(drag.id!);
          this.events.hullLabelMoved?.(drag.id!, this.hullLabelDrag.x - cx, this.hullLabelDrag.y - cy);
        }
        drag = null;
        dragging = false;
        afterDrag(ev);
        if (el.hasPointerCapture(ev.pointerId)) el.releasePointerCapture(ev.pointerId);
        return;
      }
      if (drag?.beh) {
        this.dragOverlay = null;
        this.events.dragHint?.(null);
        if (drag.moved && drag.frame) drag.beh.drop(drag.frame);
        else this.restoreDrag(drag.saved!, drag.bends);
        if (!drag.moved) click(drag.hit, ev);
        this.drawOverlay();
        drag = null;
        dragging = false;
        afterDrag(ev);
        if (el.hasPointerCapture(ev.pointerId)) el.releasePointerCapture(ev.pointerId);
        return;
      }
      if (drag?.mode === "node" && drag.moved) {
        const pos: number[] = [];
        for (const id of drag.saved!.keys()) {
          const n = this.nodes.get(id);
          if (n) pos.push(n.i, n.x, n.y);
        }
        this.holding.clear();
        this.events.held?.(pos, true);
        for (let k = 0; k < pos.length; k += 3) this.events.moved(pos[k], pos[k + 1], pos[k + 2]);
      }
      if (drag && (drag.mode === "box" || drag.mode === "lasso")) {
        const m = this.marquee!;
        this.marquee = null;
        if (drag.moved) {
          const inside = this.nodesInside(m.mode, m.pts);
          if (!drag.add) {
            this.selection.clear();
            this.edgeSelection.clear();
          }
          for (const id of inside) this.selection.add(id);
          if (this.selectEdges) {
            const set = new Set(inside);
            for (const e of this.edges.values()) if (e.v && set.has(e.s) && set.has(e.t)) this.edgeSelection.add(e.i);
          }
          this.events.selected([...this.selection], drag.add);
        } else {
          // a click (Shift or Alt held, or a selecting tool): on whatever was under the pointer
          click(drag.hit, ev);
        }
        this.selChanged();
      } else if (drag && !drag.moved) {
        if (press.clicks < 2 && (drag.hull === undefined || !this.events.hullClick?.(drag.hull, ext(ev)))) click(drag.hit, ev);
      }
      drag = null;
      dragging = false;
      afterDrag(ev);
      if (el.hasPointerCapture(ev.pointerId)) el.releasePointerCapture(ev.pointerId);
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
    for (const t of ["pointerup", "pointercancel"]) el.addEventListener(t, stopLong);
    el.addEventListener("pointerleave", () => {
      hoverEv = null;
      if (!drag) rest = null;
      if (!drag) this.events.hover(null, 0, 0);
    });
    el.addEventListener("wheel", (ev) => {
      ev.preventDefault();
      if (this.events.wheel?.(ev)) return;
      // a trackpad's two-finger scroll (sideways, or fractional pixel steps) pans; pinches (ctrlKey) and wheel notches zoom
      if (!ev.ctrlKey && (ev.deltaX !== 0 || (ev.deltaMode === 0 && !Number.isInteger(ev.deltaY)))) {
        this.tween = null;
        this.fitted = null;
        this.world.position.set(this.world.x - ev.deltaX, this.world.y - ev.deltaY);
        this.drawOverlay();
        return;
      }
      const { sx, sy } = local(ev);
      zoomAt(sx, sy, Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0015)));
    }, { passive: false });
    el.addEventListener("dblclick", (ev) => {
      const { sx, sy } = local(ev);
      const hit = this.hitTest(sx, sy), hull = hit ? undefined : this.hullBodyAt(sx, sy) ?? undefined;
      if (!hit && this.zoomGroupAt(sx, sy) !== null) return;          // the click already zoomed in
      const zoom = hit?.kind === "e" ? this.zoomEdgesOnDoubleClick : this.zoomOnDoubleClick;
      if (!zoom) {
        this.events.dblclick?.(hit, hull);
        return;
      }
      if (this.events.dblclick?.(hit, hull)) return;
      if (hit) this.center(hit.kind === "n" ? [hit.id] : [], hit.kind === "e" ? [hit.id] : []);
      else this.center();
    });
    // remember where the user last clicked (lastClick())
    el.addEventListener("click", (ev) => {
      const { sx, sy } = local(ev);
      const w = this.toWorld(sx, sy);
      this.events.clickedAt?.(w.x, w.y);
    });
    el.addEventListener("contextmenu", (ev) => {
      ev.preventDefault();
      if (ev.isTrusted && performance.now() - menuAt < 800) return;   // Android's own long-press menu, after ours
      // no menu mid-drag; a Mac Ctrl+click opens it (on press) and is no click afterward
      if (drag?.moved || pinch) return;
      this.cancelDrag();
      const { sx, sy } = local(ev);
      const hit = this.hitTest(sx, sy);
      const di = hit || !this.events.drawingContext ? null : this.drawingAt(sx, sy);
      if (di !== null) {
        this.events.drawingContext!(di, ev.clientX, ev.clientY);
        return;
      }
      const hull = hit || !this.events.hullContext ? null : this.hullAt(sx, sy);
      if (hull !== null) this.events.hullContext!(hull, ev.clientX, ev.clientY);
      else this.events.context(hit, ev.clientX, ev.clientY);
    });
  }

  /** Semantic drag preview: move the node (and others), draw the hint shapes. */
  private dragOverlay: DragFrame | null = null;
  private showDragFrame(id: number, f: DragFrame, saved: Map<number, [number, number]>) {
    const move = (nid: number, x: number, y: number) => {
      const n = this.nodes.get(nid);
      if (!n) return;
      if (!saved.has(nid)) saved.set(nid, [n.x, n.y]);
      n.x = x;
      n.y = y;
    };
    // put back nodes no longer previewed elsewhere
    for (const [nid, [x, y]] of saved) {
      if (nid !== id && !f.others?.has(nid)) {
        const n = this.nodes.get(nid);
        if (n) { n.x = x; n.y = y; }
      }
    }
    move(id, f.x, f.y);
    for (const [nid, [x, y]] of f.others ?? []) move(nid, x, y);
    this.dragOverlay = f;
    this.invalidate(true);
  }

  private restoreDrag(saved: Map<number, [number, number]>, bends?: Map<number, [number[], number, number, number, number]>) {
    for (const [nid, [x, y]] of saved) {
      const n = this.nodes.get(nid);
      if (n) { n.x = x; n.y = y; }
    }
    if (bends) this.warpBends(bends);
    this.invalidate(true);
  }

  /** Visible nodes whose center lies in the box (corner points) or lasso polygon. */
  private nodesInside(mode: "box" | "lasso", pts: number[]): number[] {
    const out: number[] = [];
    if (pts.length < 4) return out;
    const x0 = Math.min(pts[0], pts[pts.length - 2]), x1 = Math.max(pts[0], pts[pts.length - 2]);
    const y0 = Math.min(pts[1], pts[pts.length - 1]), y1 = Math.max(pts[1], pts[pts.length - 1]);
    for (const n of this.nodes.values()) {
      if (!n.v) continue;
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2;
      if (mode === "box" ? cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1 : pointInPolygon(cx, cy, pts)) out.push(n.i);
    }
    return out;
  }

  /**
   * Resolves once the display has caught up: no camera move or morph running
   * and everything changed has been redrawn (moving flow edges don't count).
   * Gives up after maxMs, so an export never hangs.
   */
  async settled(maxMs = 15000): Promise<void> {
    const t0 = performance.now();
    const nextFrame = () => new Promise<void>((r) => requestAnimationFrame(() => r()));
    await nextFrame();
    while (performance.now() - t0 < maxMs && (this.tween || this.anim || this.held.length || this.dirty)) await nextFrame();
    if (this.autoTimer) this.optimizeLabels(AUTO_MS);     // an export shouldn't miss the pending automatic placement
    await nextFrame();
  }

  /** Raster export of the current view (with the display background). */
  async exportImage(format: "png" | "jpg"): Promise<string> {
    return this.app.renderer.extract.base64({
      target: this.app.stage,
      frame: this.app.screen,
      clearColor: this.app.renderer.background.color.toHex(),
      format: format === "jpg" ? "jpg" : "png",
    } as any);
  }

  /** Vector export of the whole graph. */
  /** SVG for edge shapes; gradients and flow use SVG's own gradient, dashes and animation. */
  /** multiEdges ticks and badges, as SVG (the same geometry as drawMarks). */
  private svgMarks(e: EdgeRec, a: NodeRec, b: NodeRec, c: number, col: (c: number) => string): string[] {
    const style = this.multi?.style, out: string[] = [];
    const p = this.edgePoints(e, a, b);
    const x0 = p[0], y0 = p[1], x1 = p[p.length - 2], y1 = p[p.length - 1];
    const len = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / len, uy = (y1 - y0) / len;
    const ids = this.pairOf.get(e.i) ?? [e.i];
    if (style === "ticks") {
      ids.forEach((id, k) => {
        const m = this.edges.get(id);
        if (!m) return;
        const t = 0.1 + 0.8 * (this.multi?.at?.[id] ?? k / Math.max(1, ids.length - 1)), half = Math.max(4, e.w * 2.5);
        const px = x0 + ux * len * t, py = y0 + uy * len * t;
        out.push(`<line x1="${px - uy * half}" y1="${py + ux * half}" x2="${px + uy * half}" y2="${py - ux * half}" stroke="${col(m.c)}" stroke-width="${Math.max(1.2, m.w * 0.8)}"/>`);
      });
    } else if (style === "badge") {
      const r = Math.max(7, e.w * 1.2), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
      out.push(`<circle cx="${mx}" cy="${my}" r="${r}" fill="${col(c)}" stroke="${col(this.bgColor())}" stroke-width="${Math.max(1, r * 0.12)}"/>`,
        `<text x="${mx}" y="${my}" font-size="${r * 1.15}" font-family="${LABEL_STYLE.fontFamily}" text-anchor="middle" dominant-baseline="central" fill="${col(contrastText(c))}">${ids.length}</text>`);
    }
    return out;
  }

  private svgPrims(prims: Prim[], col: (c: number) => string, id: string): string[] {
    const out: string[] = [];
    const pts = (p: number[]) => p.map((v) => +v.toFixed(2)).join(" ");
    prims.forEach((q, k) => {
      if (q.k === "poly") out.push(`<polygon points="${pts(q.p)}" fill="${col(q.c)}" fill-opacity="${q.a}"/>`);
      else if (q.k === "dot") out.push(`<circle cx="${q.x.toFixed(2)}" cy="${q.y.toFixed(2)}" r="${q.r.toFixed(2)}" fill="${col(q.c)}" fill-opacity="${q.a}"/>`);
      else {
        let paint = col(q.c), extra = "", inner = "";
        if (q.grad) {
          const gid = `${id}-${k}`, n = q.p.length;
          out.push(`<defs><linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${q.p[0]}" y1="${q.p[1]}" x2="${q.p[n - 2]}" y2="${q.p[n - 1]}">` +
            `<stop offset="0" stop-color="${col(q.grad[0])}"/><stop offset="1" stop-color="${col(q.grad[1])}"/></linearGradient></defs>`);
          paint = `url(#${gid})`;
        }
        let w = q.w, cap = "round";
        if (q.dash) {
          const [on, off] = q.dash;
          if (on === 0) w = Math.max(q.w * 1.2, 1.2);        // dots: zero-length dashes with round caps
          else cap = "butt";
          extra = ` stroke-dasharray="${on === 0 ? 0.001 : on} ${on === 0 ? off : off}"`;
          if (q.flow) inner = `<animate attributeName="stroke-dashoffset" from="${on + off}" to="0" dur="${((on + off) / Math.max(24, q.w * 10)).toFixed(2)}s" repeatCount="indefinite"/>`;
        }
        out.push(`<polyline points="${pts(q.p)}" fill="none" stroke="${paint}" stroke-opacity="${q.a}" stroke-width="${w}" ` +
          `stroke-linecap="${cap}" stroke-linejoin="round"${extra}>${inner}</polyline>`);
      }
    });
    return out;
  }

  /** The graph as SVG; with `bg`, labels and marks take the ink for that background
   *  (a figure on black from a light display), without changing the display. */
  exportSVG(bg?: number): string {
    if (bg === undefined) return this.svgNow();
    const keep: [number, boolean] = [this.labelColor, this.bgDark];
    const lum = 0.2126 * ((bg >> 16) & 255) + 0.7152 * ((bg >> 8) & 255) + 0.0722 * (bg & 255);
    this.labelColor = lum < 128 ? 0xe6e5e1 : 0x222222;
    this.bgDark = lum < 128;
    try { return this.svgNow(); } finally { [this.labelColor, this.bgDark] = keep; }
  }

  private svgNow(): string {
    const vis = [...this.nodes.values()].filter((n) => n.v);
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of vis) {
      x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y);
      x1 = Math.max(x1, n.x + n.w + (n.lv ? 8 * n.l.length : 0)); y1 = Math.max(y1, n.y + n.h);
    }
    for (const d of this.drawings) {
      const [a, b, c, e] = drawingBox(d);
      x0 = Math.min(x0, a); y0 = Math.min(y0, b); x1 = Math.max(x1, c); y1 = Math.max(y1, e);
    }
    if (!vis.length && !this.drawings.length) { x0 = y0 = 0; x1 = y1 = 100; }
    const pad = 20;
    const col = (c: number) => "#" + c.toString(16).padStart(6, "0");
    const esc = (t: string) => t.replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[ch]!);
    const out: string[] = [];
    const W = x1 - x0 + 2 * pad, H = y1 - y0 + 2 * pad;
    out.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x0 - pad} ${y0 - pad} ${W} ${H}" width="${W}" height="${H}">`);
    out.push(`<rect x="${x0 - pad}" y="${y0 - pad}" width="${W}" height="${H}" fill="${col(this.app.renderer.background.color.toNumber())}"/>`);
    if (this.map) {
      const [fill, stroke] = this.mapColors();
      for (const r of this.map.rings) {
        if (r.length < 6) continue;
        const d = "M" + Array.from({ length: r.length / 2 }, (_, k) => `${r[2 * k].toFixed(1)},${r[2 * k + 1].toFixed(1)}`).join("L") + "Z";
        out.push(`<path d="${d}" fill="${col(fill)}" stroke="${col(stroke)}" stroke-width="0.6"/>`);
      }
    }
    if (this.density) {
      const b = this.densityBox;
      if (this.densityCanvas) out.push(`<image x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" preserveAspectRatio="none" href="${this.densityCanvas.toDataURL("image/png")}"/>`);
      for (const { rings, c } of this.densityRings) {
        const d = rings.map((r) => "M" + r.map((p) => p.map((v) => v.toFixed(2)).join(",")).join("L") + "Z").join("");
        if (d) out.push(`<path d="${d}" fill="none" stroke="${col(c)}" stroke-width="1" vector-effect="non-scaling-stroke"/>`);
      }
    }
    for (const h of [...this.hulls, ...this.groupHulls()]) {
      const rings = this.hullOutline(h).filter((r) => r.length);
      const d = rings.map((r) => "M" + r.map((p) => p.map((v) => v.toFixed(2)).join(",")).join("L") + "Z").join("");
      const sw = h.sw ?? 1;
      const stroke = sw > 0 ? `stroke="${col(h.sc ?? darken(h.c))}" stroke-opacity="${h.sc != null ? h.sa ?? 1 : Math.min(1, this.hullAlpha(h) + 0.2)}" stroke-width="${sw}"` : `stroke="none"`;
      if (d) out.push(`<path d="${d}" fill-rule="evenodd" fill="${col(h.c)}" fill-opacity="${this.hullAlpha(h)}" ${stroke}/>`);
    }
    const ink = this.labelColor;
    const dash = (d: { st: string; w: number }) =>
      d.st === "dashed" ? ` stroke-dasharray="${d.w * 4} ${d.w * 3}"` : d.st === "dotted" ? ` stroke-dasharray="0.01 ${d.w * 2.5}"` : "";
    for (const d of this.drawings) {
      const c = col(d.c ?? ink);
      if (d.k === "line") {
        out.push(`<line x1="${d.x1}" y1="${d.y1}" x2="${d.x2}" y2="${d.y2}" stroke="${c}" stroke-opacity="${d.a}" stroke-width="${d.w}" stroke-linecap="round"${dash(d)}/>`);
        if (d.ar) {
          const dx = d.x2 - d.x1, dy = d.y2 - d.y1, len = Math.hypot(dx, dy) || 1;
          const hl = Math.max(6, d.w * 4), hw = hl * 0.45, ux = dx / len, uy = dy / len;
          out.push(`<polygon points="${d.x2},${d.y2} ${d.x2 - ux * hl - uy * hw},${d.y2 - uy * hl + ux * hw} ${d.x2 - ux * hl + uy * hw},${d.y2 - uy * hl - ux * hw}" fill="${c}" fill-opacity="${d.a}"/>`);
        }
      } else if (d.k === "rect" || d.k === "circle") {
        const fill = d.f != null ? `fill="${col(d.f)}" fill-opacity="${d.fa}"` : `fill="none"`;
        const stroke = d.w > 0 ? ` stroke="${c}" stroke-opacity="${d.a}" stroke-width="${d.w}"${dash(d)}` : "";
        out.push(d.k === "rect" ? `<rect x="${d.x}" y="${d.y}" width="${d.ww}" height="${d.hh}" ${fill}${stroke}/>`
          : `<circle cx="${d.x}" cy="${d.y}" r="${d.r}" ${fill}${stroke}/>`);
      }
    }
    const svgMarks: string[] = [];
    for (const e0 of this.ze.size ? [...this.edges.values(), ...this.ze.values()] : this.edges.values()) {
      const e = this.drawRec(e0);
      if (!e) continue;
      const a = this.node(e.s), b = this.node(e.t);
      if (!this.shownEdge(e, a, b) || !a || !b) continue;
      const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
      const ec = this.edgeColor(e, a, b);
      if (e !== e0 && a !== b) svgMarks.push(...this.svgMarks(e, a, b, ec, col));
      if (e.mk) svgMarks.push(...this.svgPrims(this.edgeMarkPrims(e, a, b, ec, e.a), col, `em${e.i}`));
      if (this.shaped(e, a, b)) {
        out.push(...this.svgPrims(this.edgePrims(e, a, b, ec, e.a), col, `eg${e.i}`));
        continue;
      }
      const stroke = `stroke="${col(ec)}" stroke-opacity="${e.a}" stroke-width="${e.w}" fill="none" stroke-linecap="round"`;
      if (a === b) {
        const [cx, cy, r] = this.loopCircle(e, a);
        out.push(`<circle cx="${cx}" cy="${cy}" r="${r}" ${stroke}/>`);
        continue;
      }
      const p = this.edgePoints(e, a, b);
      out.push(p.length === 4
        ? `<line x1="${p[0]}" y1="${p[1]}" x2="${p[2]}" y2="${p[3]}" ${stroke}/>`
        : `<polyline points="${p.join(" ")}" stroke-linejoin="round" ${stroke}/>`);
      if (e.d) {
        const q = this.arrowPoints(e, a, b);
        out.push(`<polygon points="${q.join(" ")}" fill="${col(ec)}" fill-opacity="${e.a}"/>`);
      }
    }
    out.push(...svgMarks);
    const svgIds = this.zn.size ? this.order.concat([...this.zn.keys()]) : this.order;
    // hull groups first, so they cover the edges but no node
    for (const id of [...svgIds.filter((i) => this.node(i)?.gl?.b), ...svgIds.filter((i) => !this.node(i)?.gl?.b)]) {
      const n = this.node(id);
      if (!this.shown(n) || (n.i < 0 && this.zgTree?.zg.hull)) continue;
      const border = n.bw ?? (n.m ? Math.max(2.5, this.borderWidth) : this.borderWidth);
      const stroke = `stroke="${col(n.sc >= 0 ? n.sc : darken(n.c))}" stroke-width="${border}"`;
      const svgShape = (m: NodeRec, paint: string) => {
        const poly = polyPoints(m);
        if (poly) return `<polygon points="${poly.join(" ")}" ${paint}/>`;
        if (isRound(m.s)) return `<ellipse cx="${m.x + m.w / 2}" cy="${m.y + m.h / 2}" rx="${m.w / 2}" ry="${m.h / 2}" ${paint}/>`;
        if (m.s === 3 || m.s === 6 || m.s === 10) return `<rect x="${m.x}" y="${m.y}" width="${m.w}" height="${m.h}" rx="${Math.min(m.w, m.h) * 0.25}" ${paint}/>`;
        return `<rect x="${m.x}" y="${m.y}" width="${m.w}" height="${m.h}" ${paint}/>`;
      };
      if (n.mx) {
        out.push(this.matrixSVG(n, border, col));
        continue;
      }
      if (n.gl) {
        // as drawn on screen: the shape, the marks, the outline
        const box = n.gl.s === undefined ? n : { ...n, s: n.gl.s };
        if (!n.gl.b) out.push(svgShape(box, `fill="${col(n.gl.f === 0 ? this.bgColor() : n.c)}" fill-opacity="${n.a}"`));
        for (const m of n.gl.m) out.push(glyphMarkSVG(n, m, col, this.bgColor()));
        if (!n.gl.b) out.push(svgShape(box, `fill="none" ${stroke}`));
        continue;
      }
      const url = n.s === 7 && n.img ? this.imageUrls.get(n.img) : undefined;
      if (url) {
        out.push(`<image x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" opacity="${n.a}" preserveAspectRatio="none" href="${esc(url)}"/>`);
        continue;
      }
      out.push(svgShape(n, `fill="${col(n.c)}" fill-opacity="${n.a}" ${stroke}`));
    }
    // labels: the same placements as on screen (positions, wrapping, sizes, pills, rotation)
    const bgc = col(this.app.renderer.background.color.toNumber());
    const laid = this.layoutLabels().filter((p) => !this.belowLabelZoom(p.key));
    for (const p of laid) {
      if (p.leader) out.push(`<line x1="${p.leader[0]}" y1="${p.leader[1]}" x2="${p.leader[2]}" y2="${p.leader[3]}" stroke="${col(this.labelColor)}" stroke-opacity="0.55" stroke-width="0.6"/>`);
    }
    for (const p of laid) {
      const size = 10 * (p.scale / LABEL_SCALE);
      const lines = p.text.split("\n");
      const lineH = p.h / lines.length;
      const rot = p.rot ? ` transform="rotate(${(p.rot * 180) / Math.PI} ${p.x} ${p.y})"` : "";
      if (p.pill) {
        const pad = 1.5 * (p.scale / LABEL_SCALE);
        const frame = p.frame !== undefined ? ` stroke="${col(p.frame)}" stroke-opacity="0.9" stroke-width="${0.25 * (p.scale / LABEL_SCALE)}"` : "";
        out.push(`<rect x="${p.x - p.ax * p.w - pad}" y="${p.y - p.ay * p.h - pad * 0.4}" width="${p.w + 2 * pad}" height="${p.h + pad * 0.8}" rx="${p.box ? pad * 0.6 : (p.h + pad) / 2}" fill="${bgc}" fill-opacity="0.85"${frame}${rot}/>`);
      }
      const anchor = p.ax === 0 ? "start" : p.ax === 1 ? "end" : "middle";
      const halo = (this.labelOutline || p.haloAlways) && p.halo ? ` stroke="${bgc}" stroke-width="3" stroke-linejoin="round" paint-order="stroke"` : "";
      const top = p.y - p.ay * p.h;
      const tspans = lines.map((ln, i) => `<tspan x="${p.x}" y="${top + (i + 0.5) * lineH}">${esc(ln)}</tspan>`).join("");
      out.push(`<text font-size="${size}" font-family="${esc(LABEL_STYLE.fontFamily)}" font-weight="${LABEL_STYLE.fontWeight}" text-anchor="${anchor}" dominant-baseline="central" fill="${col(p.color)}"${halo}${rot}>${tspans}</text>`);
    }
    for (const d of this.drawings) {
      if (d.k !== "text") continue;
      out.push(`<text x="${d.x}" y="${d.y}" font-family="${esc(LABEL_STYLE.fontFamily)}" font-weight="${LABEL_STYLE.fontWeight}" font-size="${d.s}" fill="${col(d.c ?? this.labelColor)}" fill-opacity="${d.a}" text-anchor="${d.an}" dominant-baseline="central">${esc(d.t)}</text>`);
    }
    out.push("</svg>");
    return out.join("\n");
  }
}

// ---- geometry helpers -------------------------------------------------------

function lerp(a: number, b: number, k: number) {
  return a + (b - a) * k;
}

function lerpColor(a: number, b: number, k: number) {
  const ch = (c: number, s: number) => (c >> s) & 255;
  return (Math.round(lerp(ch(a, 16), ch(b, 16), k)) << 16) |
    (Math.round(lerp(ch(a, 8), ch(b, 8), k)) << 8) | Math.round(lerp(ch(a, 0), ch(b, 0), k));
}

/** 1 before `start`, 0 after `end`, linear in between (time fractions). */
function fade(t: number, start: number, end: number) {
  if (t <= start) return 1;
  if (t >= end) return 0;
  return 1 - (t - start) / Math.max(end - start, 1e-6);
}

async function loadTexture(url: string): Promise<Texture> {
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.src = url;
  await img.decode();
  if (!/^data:image\/svg|\.svg(\?|#|$)/i.test(url)) return Texture.from(img);
  // SVG: drawn at its own size it blurs when zoomed in (or is 0x0 without width/height), so draw it at 512px
  const w = img.naturalWidth || 1, h = img.naturalHeight || 1, k = 512 / Math.max(w, h);
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(w * k));
  c.height = Math.max(1, Math.round(h * k));
  c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
  return Texture.from(c);
}

/** Andrew's monotone chain. */
/** The smallest rectangle around a convex polygon at any angle (rotating
 *  calipers): its angle (radians) and its extent in that frame. */
function minAreaRect(hull: [number, number][]): { a: number; x0: number; x1: number; y0: number; y1: number } {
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

/** Records for the ids in cols: each a copy of the current record with the column values set. */
function fromColumns<T extends { i: number }>(cols: Columns, cur: Map<number, T>): T[] {
  const keys = Object.keys(cols).filter((k) => k !== "i"), out: T[] = [];
  cols.i.forEach((id, j) => {
    const r = cur.get(id);
    if (!r) return;
    const c = { ...r } as Record<string, unknown>;
    for (const k of keys) c[k] = cols[k][j];
    out.push(c as T);
  });
  return out;
}

/** Marching squares over a grid of values f (nx × ny points, spacing cell,
 *  starting at x0, y0): the closed rings where f crosses T, holes included. */
function contours(f: Float32Array, nx: number, ny: number, x0: number, y0: number, cell: number, T: number): [number, number][][] {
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

type Box = { x: number; y: number; w: number; h: number };
type Pt = [number, number];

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
function keepMembers(rings: Pt[][], cs: Pt[]): Pt[][] {
  const outer = rings.filter((r) => cs.some((p) => inPolygon(p, r)));
  return rings.filter((r) => outer.includes(r) || outer.some((o) => o !== r && inPolygon(r[0], o)));
}

const sub = (a: Pt, b: Pt): Pt => [a[0] - b[0], a[1] - b[1]];

function boxDist(b: Box, x: number, y: number): number {
  return Math.hypot(Math.max(b.x - x, 0, x - b.x - b.w), Math.max(b.y - y, 0, y - b.y - b.h));
}

/** Does segment ab pass through box o? (Liang–Barsky clipping) */
function segHitsBox(a: Pt, b: Pt, o: Box): boolean {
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
function spanningTree(c: [number, number, number][]): [number, number][] {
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
function pointAlong(p: number[], f: number): [number, number] {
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

function inPolygon([x, y]: [number, number], poly: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function convexHull(points: [number, number][]): [number, number][] {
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

/** A node shape's outline as a closed polygon (ellipses sampled). */
function outlinePoints(n: { x: number; y: number; w: number; h: number; s: number }): number[] {
  const poly = polyPoints(n);
  if (poly) return poly;
  if (n.s === 2 || n.s === 5 || n.s === 9) {
    const out: number[] = [], cx = n.x + n.w / 2, cy = n.y + n.h / 2;
    for (let i = 0; i < 48; i++) {
      const t = (i / 48) * 2 * Math.PI;
      out.push(cx + (n.w / 2) * Math.cos(t), cy + (n.h / 2) * Math.sin(t));
    }
    return out;
  }
  return [n.x, n.y, n.x + n.w, n.y, n.x + n.w, n.y + n.h, n.x, n.y + n.h];
}

/** Dashes along a polyline (closed: back to the start), as moveTo/lineTo
 *  segments for one stroke; Pixi has no dashed strokes of its own. */
function dashed(g: Graphics, pts: number[], closed: boolean, dash: number, gap: number) {
  const p = closed ? [...pts, pts[0], pts[1]] : pts;
  let on = true, left = dash;
  for (let k = 0; k + 3 < p.length; k += 2) {
    let x = p[k], y = p[k + 1];
    const x1 = p[k + 2], y1 = p[k + 3];
    let len = Math.hypot(x1 - x, y1 - y);
    if (!len) continue;
    const ux = (x1 - x) / len, uy = (y1 - y) / len;
    while (len > 0) {
      const step = Math.min(left, len);
      const nx = x + ux * step, ny = y + uy * step;
      if (on) g.moveTo(x, y).lineTo(nx, ny);
      x = nx; y = ny; len -= step; left -= step;
      if (left <= 1e-9) {
        on = !on;
        left = on ? dash : gap;
      }
    }
  }
}

const svgEsc = (t: string) => t.replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[ch]!);

/** One glyph mark in a node's box (see GlyphMark). */
function glyphMark(g: Graphics, n: NodeRec, m: GlyphMark, alpha: number, bg = 0) {
  const u = Math.min(n.w, n.h), X = (x: number) => n.x + x * n.w, Y = (y: number) => n.y + y * n.h;
  switch (m[0]) {
    case "w": {
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2, r = u / 2, a0 = m[1] * 2 * Math.PI - Math.PI / 2, a1 = m[2] * 2 * Math.PI - Math.PI / 2;
      if (m[4] > 0) g.moveTo(cx + r * Math.cos(a0), cy + r * Math.sin(a0)).arc(cx, cy, r, a0, a1).arc(cx, cy, r * m[4], a1, a0, true).closePath();
      else if (m[2] - m[1] >= 0.9999) g.circle(cx, cy, r);
      else g.moveTo(cx, cy).arc(cx, cy, r, a0, a1).lineTo(cx, cy);
      g.fill({ color: m[3], alpha });
      break;
    }
    case "r": g.rect(X(m[1]), Y(m[2]), m[3] * n.w, m[4] * n.h).fill({ color: m[5], alpha }); break;
    case "l": g.moveTo(X(m[1]), Y(m[2])).lineTo(X(m[3]), Y(m[4])).stroke({ width: m[6] * u, color: m[5], alpha }); break;
    case "c": g.circle(X(m[1]), Y(m[2]), m[3] * u).fill({ color: m[4], alpha }); break;
    case "p": {
      for (const p of markRings(n, m)) {
        g.poly(p).fill({ color: bg, alpha });              // the canvas first, so edges underneath don't show
        g.poly(p).fill({ color: m[2], alpha: alpha * m[3] });
        g.poly(p).stroke({ width: Math.max(1, u * 0.004), color: m[2], alpha: Math.min(1, alpha * (m[3] + 0.4)) });
      }
      break;
    }
  }
}

/** A polygon mark's outline(s) in world units: its points, or a blob around its circles [x, y, r/width]. */
function markRings(n: NodeRec, m: Extract<GlyphMark, ["p", ...unknown[]]>): number[][] {
  const X = (x: number) => n.x + x * n.w, Y = (y: number) => n.y + y * n.h;
  const c = m[4];
  if (!c) return [m[1].map((v, k) => (k % 2 ? Y(v) : X(v)))];
  const circles: [number, number, number][] = [];
  for (let k = 0; k + 2 < c.length; k += 3) circles.push([X(c[k]), Y(c[k + 1]), c[k + 2] * n.w]);
  return blobOutline(circles, true).map((r) => r.flat());
}

/** The same mark as SVG (col: a color as #rrggbb). */
export function glyphMarkSVG(n: NodeRec, m: GlyphMark, col: (c: number) => string, bg = 0): string {
  const u = Math.min(n.w, n.h), X = (x: number) => n.x + x * n.w, Y = (y: number) => n.y + y * n.h, op = `fill-opacity="${n.a}"`;
  switch (m[0]) {
    case "w": {
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2, r = u / 2, ri = r * m[4];
      if (m[2] - m[1] >= 0.9999 && !(m[4] > 0)) return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${col(m[3])}" ${op}/>`;
      const at = (t: number, rr: number) => `${cx + rr * Math.sin(t * 2 * Math.PI)} ${cy - rr * Math.cos(t * 2 * Math.PI)}`;
      const big = m[2] - m[1] > 0.5 ? 1 : 0, end = Math.min(m[2], m[1] + 0.9999);
      const d = m[4] > 0
        ? `M${at(m[1], r)}A${r} ${r} 0 ${big} 1 ${at(end, r)}L${at(end, ri)}A${ri} ${ri} 0 ${big} 0 ${at(m[1], ri)}Z`
        : `M${cx} ${cy}L${at(m[1], r)}A${r} ${r} 0 ${big} 1 ${at(end, r)}Z`;
      return `<path d="${d}" fill="${col(m[3])}" ${op}/>`;
    }
    case "r": return `<rect x="${X(m[1])}" y="${Y(m[2])}" width="${m[3] * n.w}" height="${m[4] * n.h}" fill="${col(m[5])}" ${op}/>`;
    case "l": return `<line x1="${X(m[1])}" y1="${Y(m[2])}" x2="${X(m[3])}" y2="${Y(m[4])}" stroke="${col(m[5])}" stroke-width="${m[6] * u}" stroke-opacity="${n.a}"/>`;
    case "c": return `<circle cx="${X(m[1])}" cy="${Y(m[2])}" r="${m[3] * u}" fill="${col(m[4])}" ${op}/>`;
    case "p": {
      return markRings(n, m).map((r) => r.map((v) => v.toFixed(2)).join(" ")).map((pts) => `<polygon points="${pts}" fill="${col(bg)}" fill-opacity="${n.a}"/><polygon points="${pts}" fill="${col(m[2])}" fill-opacity="${n.a * m[3]}" stroke="${col(m[2])}" stroke-opacity="${Math.min(1, n.a * (m[3] + 0.4))}" stroke-width="1"/>`).join("");
    }
  }
  return "";
}

/** A node's outline as points, as shape() draws it (ellipses and round corners as short chords). */
function shapePoints(n: { x: number; y: number; w: number; h: number; s: number }): number[] {
  const poly = polyPoints(n);
  if (poly) return poly;
  const { x, y, w, h } = n, out: number[] = [];
  switch (n.s) {
    case 2: case 5: case 9: {
      const k = 64;
      for (let i = 0; i < k; i++) {
        const t = (i / k) * 2 * Math.PI;
        out.push(x + w / 2 + (w / 2) * Math.cos(t), y + h / 2 + (h / 2) * Math.sin(t));
      }
      return out;
    }
    case 3: case 6: case 10: {
      const r = Math.min(w, h) * 0.25, k = 8;
      for (const [cx, cy, a0] of [[x + w - r, y + r, -Math.PI / 2], [x + w - r, y + h - r, 0], [x + r, y + h - r, Math.PI / 2], [x + r, y + r, Math.PI]]) {
        for (let i = 0; i <= k; i++) {
          const t = a0 + (i / k) * (Math.PI / 2);
          out.push(cx + r * Math.cos(t), cy + r * Math.sin(t));
        }
      }
      return out;
    }
    default:
      return [x, y, x + w, y, x + w, y + h, x, y + h];
  }
}

/** A pie or glyph mark as triangles, as glyphMark draws it (not "p": that one stays on Graphics). */
function trisMark(t: Tris, n: NodeRec, m: GlyphMark, alpha: number) {
  const u = Math.min(n.w, n.h), X = (x: number) => n.x + x * n.w, Y = (y: number) => n.y + y * n.h;
  switch (m[0]) {
    case "w": {
      const cx = n.x + n.w / 2, cy = n.y + n.h / 2, r = u / 2, a0 = m[1] * 2 * Math.PI - Math.PI / 2, a1 = m[2] * 2 * Math.PI - Math.PI / 2;
      const k = Math.max(2, Math.ceil(64 * (m[2] - m[1])));
      const arc = (rr: number, rev: boolean) => {
        const out: number[] = [];
        for (let i = 0; i <= k; i++) {
          const a = a0 + ((rev ? k - i : i) / k) * (a1 - a0);
          out.push(cx + rr * Math.cos(a), cy + rr * Math.sin(a));
        }
        return out;
      };
      t.color(m[3], alpha);
      if (m[4] > 0) t.strip([...arc(r, false), ...arc(r * m[4], true)]);
      else t.fan([cx, cy, ...arc(r, false)]);
      break;
    }
    case "r": {
      const x = X(m[1]), y = Y(m[2]), w = m[3] * n.w, h = m[4] * n.h;
      t.color(m[5], alpha);
      t.fan([x, y, x + w, y, x + w, y + h, x, y + h]);
      break;
    }
    case "l": t.color(m[5], alpha); t.line([X(m[1]), Y(m[2]), X(m[3]), Y(m[4])], m[6] * u); break;
    case "c": t.color(m[4], alpha); t.dot(X(m[1]), Y(m[2]), m[3] * u); break;
  }
}

function shape(g: Graphics, n: { x: number; y: number; w: number; h: number; s: number }) {
  const poly = polyPoints(n);
  if (poly) {
    g.poly(poly);
    return;
  }
  switch (n.s) {
    case 2: case 5: case 9:
      g.ellipse(n.x + n.w / 2, n.y + n.h / 2, n.w / 2, n.h / 2);
      break;
    case 3: case 6: case 10:
      g.roundRect(n.x, n.y, n.w, n.h, Math.min(n.w, n.h) * 0.25);
      break;
    default:
      g.rect(n.x, n.y, n.w, n.h);
  }
}

/**
 * Gephi's curved edge (PreviewPlugin EdgeRenderer.CurvedEdgeRenderer): a circular
 * arc of radius length / k from source to target, running clockwise on screen
 * (bowing to the left of the source->target direction), so a->b and b->a separate.
 */
export function arcPoints(ax: number, ay: number, bx: number, by: number, k: number): number[] {
  const dx = bx - ax, dy = by - ay;
  const L = Math.hypot(dx, dy);
  if (L < 1e-9) return [ax, ay, bx, by];
  const r = L / k;
  const b = Math.sqrt(Math.max(r * r - (L * L) / 4, 0));
  const cx = (ax + bx) / 2 - (b * dy) / L, cy = (ay + by) / 2 + (b * dx) / L;
  const a1 = Math.atan2(ay - cy, ax - cx);
  let sweep = Math.atan2(by - cy, bx - cx) - a1;
  while (sweep <= -Math.PI) sweep += 2 * Math.PI;
  while (sweep > Math.PI) sweep -= 2 * Math.PI;
  const pts: number[] = [ax, ay];
  for (let i = 1; i < CURVE_SAMPLES; i++) {
    const t = a1 + (sweep * i) / CURVE_SAMPLES;
    pts.push(cx + r * Math.cos(t), cy + r * Math.sin(t));
  }
  pts.push(bx, by);
  return pts;
}

/** NodeTrix: where an edge meets a matrix node: its member's row (left or right side) or column
 *  (top or bottom), on the side facing (ox, oy), the other end's center, so the links between two
 *  groups leave from one side; [x, y, normal x, normal y] (as port_point in groups.py). */
export function matrixPort(n: NodeRec, k: number, ox: number, oy: number): [number, number, number, number] {
  const size = n.mx!.o.length || 1, dx = ox - (n.x + n.w / 2), dy = oy - (n.y + n.h / 2);
  if (Math.abs(dx) * n.h >= Math.abs(dy) * n.w) return [dx > 0 ? n.x + n.w : n.x, n.y + ((k + 0.5) * n.h) / size, dx > 0 ? 1 : -1, 0];
  return [n.x + ((k + 0.5) * n.w) / size, dy > 0 ? n.y + n.h : n.y, 0, dy > 0 ? 1 : -1];
}

/** arcPoints' arc as a rational quadratic Bezier: [control x, y, weight]. The control point is
 *  where the tangents at the ends meet; the weight is the cosine of half the sweep. Null for a
 *  (near) semicircle, whose control point is at infinity. */
export function arcControl(ax: number, ay: number, bx: number, by: number, k: number): number[] | null {
  const dx = bx - ax, dy = by - ay;
  const L = Math.hypot(dx, dy);
  if (L < 1e-9) return null;
  const r = L / k;
  const b = Math.sqrt(Math.max(r * r - (L * L) / 4, 0));
  if (b < r * 0.02) return null;
  const mx = (ax + bx) / 2, my = (ay + by) / 2, cx = mx - (b * dy) / L, cy = my + (b * dx) / L;
  const f = (r * r) / (b * b);                       // |OC| / |OM| = 1 / cos^2(half sweep)
  return [cx + (mx - cx) * f, cy + (my - cy) * f, b / r];
}

/** arcPoints from b to a, listed from a to b: the same arc bowing the other way. */
function reversedArc(ax: number, ay: number, bx: number, by: number, k: number): number[] {
  const back = arcPoints(bx, by, ax, ay, k);
  const out: number[] = [];
  for (let i = back.length - 2; i >= 0; i -= 2) out.push(back[i], back[i + 1]);
  return out;
}

/** An arc as two segments (ends and middle): enough to count crossings cheaply. */
function coarseArc(p: number[]): number[] {
  const m = (p.length / 2 - 1) >> 1;
  return [p[0], p[1], p[2 * m], p[2 * m + 1], p[p.length - 2], p[p.length - 1]];
}

/** Proper crossings between two polylines (shared endpoints don't count). */
export function polylineCrossings(p: number[], q: number[]): number {
  const side = (x1: number, y1: number, x2: number, y2: number, x: number, y: number) => Math.sign((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1));
  let n = 0;
  for (let i = 0; i < p.length - 2; i += 2)
    for (let j = 0; j < q.length - 2; j += 2) {
      const [x1, y1, x2, y2, x3, y3, x4, y4] = [p[i], p[i + 1], p[i + 2], p[i + 3], q[j], q[j + 1], q[j + 2], q[j + 3]];
      if (side(x1, y1, x2, y2, x3, y3) * side(x1, y1, x2, y2, x4, y4) < 0 && side(x3, y3, x4, y4, x1, y1) * side(x3, y3, x4, y4, x2, y2) < 0) n++;
    }
  return n;
}

/** Even-odd rule; pts is [x0, y0, x1, y1, ...] (closed implicitly). */
function pointInPolygon(x: number, y: number, pts: number[]) {
  let inside = false;
  for (let i = 0, j = pts.length - 2; i < pts.length; j = i, i += 2) {
    const xi = pts[i], yi = pts[i + 1], xj = pts[j], yj = pts[j + 1];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function boundaryDistance(n: NodeRec, ux: number, uy: number) {
  const rx = n.w / 2, ry = n.h / 2;
  if (isRound(n.s)) {
    return 1 / Math.sqrt((ux * ux) / (rx * rx || 1) + (uy * uy) / (ry * ry || 1));
  }
  const poly = polyPoints({ x: -rx, y: -ry, w: n.w, h: n.h, s: n.s });
  if (poly) {
    // the ray from the center along (ux, uy) meets the outline: nearest crossing of any side
    let best = Infinity;
    for (let i = 0; i < poly.length; i += 2) {
      const ax = poly[i], ay = poly[i + 1], bx = poly[(i + 2) % poly.length], by = poly[(i + 3) % poly.length];
      const ex = bx - ax, ey = by - ay, den = ux * ey - uy * ex;
      if (Math.abs(den) < 1e-12) continue;
      const t = (ax * ey - ay * ex) / den, u = (ax * uy - ay * ux) / den;
      if (t > 0 && u >= -1e-9 && u <= 1 + 1e-9) best = Math.min(best, t);
    }
    if (Number.isFinite(best)) return best;
  }
  const tx = ux ? rx / Math.abs(ux) : Infinity;
  const ty = uy ? ry / Math.abs(uy) : Infinity;
  return Math.min(tx, ty);
}

function segDist(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const dx = bx - ax, dy = by - ay;
  const l2 = dx * dx + dy * dy || 1;
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}

/** Too dark to see on a dark background: luma under 60 of 255. */
function nearBlack(c: number) {
  return 0.2126 * ((c >> 16) & 255) + 0.7152 * ((c >> 8) & 255) + 0.0722 * (c & 255) < 60;
}

function darken(c: number) {
  const r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
  return ((r * 0.55) << 16) | ((g * 0.55) << 8) | (b * 0.55);
}

/** A drawn rectangle's or circle's outline as flat points. */
function drawingOutline(d: DrawingRec): number[] {
  if (d.k === "rect") return [d.x, d.y, d.x + d.ww, d.y, d.x + d.ww, d.y + d.hh, d.x, d.y + d.hh];
  if (d.k === "circle") {
    const n = Math.max(24, Math.min(160, Math.round(d.r)));
    const pts: number[] = [];
    for (let k = 0; k < n; k++) pts.push(d.x + d.r * Math.cos((2 * Math.PI * k) / n), d.y + d.r * Math.sin((2 * Math.PI * k) / n));
    return pts;
  }
  return [];
}

/** A drawing's bounds [x0, y0, x1, y1] (for fitting the view). */
function shiftDrawing(d: DrawingRec, dx: number, dy: number): DrawingRec {
  return d.k === "line" ? { ...d, x1: d.x1 + dx, y1: d.y1 + dy, x2: d.x2 + dx, y2: d.y2 + dy } : { ...d, x: d.x + dx, y: d.y + dy };
}

function drawingBox(d: DrawingRec): [number, number, number, number] {
  switch (d.k) {
    case "line": return [Math.min(d.x1, d.x2), Math.min(d.y1, d.y2), Math.max(d.x1, d.x2), Math.max(d.y1, d.y2)];
    case "rect": return [d.x, d.y, d.x + d.ww, d.y + d.hh];
    case "circle": return [d.x - d.r, d.y - d.r, d.x + d.r, d.y + d.r];
    case "text": {
      const w = d.t.length * d.s * 0.55;
      const x0 = d.an === "start" ? d.x : d.an === "end" ? d.x - w : d.x - w / 2;
      return [x0, d.y - d.s / 2, x0 + w, d.y + d.s / 2];
    }
  }
}
