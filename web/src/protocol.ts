// Messages exchanged between the UI thread and the Python worker.
import type { RingMsg } from "./progress";
import type { TourStep } from "./tour";

/** One mark of a node's glyph (Glyph in grouprep.py): a wedge [turns from, to, color, inner radius],
 *  a rect [x, y, w, h, color], a line [x1, y1, x2, y2, color, width] or a dot [x, y, r, color]. */
export type GlyphMark =
  | ["w", number, number, number, number]
  | ["r", number, number, number, number, number]
  | ["l", number, number, number, number, number, number]
  | ["c", number, number, number, number]
  /** a polygon [points x0, y0, x1, y1, ..., color, fill opacity], outlined in its color */
  | ["p", number[], number, number, number[]?];

export interface NodeRec {
  i: number; name: string;
  x: number; y: number; w: number; h: number;
  c: number; a: number; s: number; sc: number;
  /** border width (strokewidth; absent: the display's) */
  bw?: number;
  l: string; lv: boolean; lc: number; v: boolean;
  img: string | null;
  /** 1 if this node is a collapsed group (meta-node), 2 if it holds other groups */
  m?: number;
  /** how a collapsed group is drawn (showGroupsAs: "pie", "thumbnail", "hull", …); absent: a plain node, or a matrix (mx) */
  gk?: string;
  /** marks drawn over its shape (a pie, or a collapsed group's representation, py/guess/grouprep.py),
   *  placed in the node's box (0..1 across and down); f: 0 fills the shape with the canvas color; s: a shape to use instead */
  gl?: { m: GlyphMark[]; f?: 0; s?: number; b?: 1 };
  /** NodeTrix (matrixGroup): the members' names in row order and the filled cells [row, column, ...] */
  mx?: { o: string[]; c: number[] };
  /** label position when not "right": left, above, below, inside, outside (GUESS picks a free side) */
  lp?: string;
  /** label size as a scale (absent: 1) */
  ls?: number;
  /** label rotation in radians, clockwise (absent: 0) */
  lr?: number;
  /** line style (absent: solid) and arrowhead (absent: triangle); see edgestyles.ts */
  st?: string;
  ah?: string;
  /** semantic zoom (zoom relative to the whole graph fitted): the label shows from lz in; the node is drawn from zn in, up to zx */
  lz?: number;
  zn?: number;
  zx?: number;
}

/** zoomGroups(): groups drawn as one node from far away, opening into their members as you zoom in.
 *  n: the member node ids; p: the group this one is inside (nested levels); w: the node's side;
 *  at: open every group at this zoom (absent: each when its node is big enough on screen). */
export interface ZoomGroups {
  at?: number;
  /** show="hull": a closed group is the shape around its members, an open one a faint shape behind them */
  hull?: boolean;
  /** the hull's shape (zoomGroups(..., shape=)); absent: the convex hull */
  hullShape?: "box" | "roundbox" | "ellipse" | "blob";
  /** members fade in where they are as a group opens (transition="fade"), instead of moving out of it */
  fade?: boolean;
  groups: { name: string; n: number[]; p?: number; c: number; a?: number; s?: number; w: number; lc?: number; gl?: NodeRec["gl"] }[];
}

export interface EdgeRec {
  i: number; s: number; t: number; d: boolean;
  c: number; a: number; w: number; v: boolean;
  l: string; lv: boolean; lc: number;
  /** bend points [x0, y0, x1, y1, ...] (center coordinates), if routed */
  b?: number[] | null;
  /** label size as a scale (absent: 1) */
  ls?: number;
  /** line style (absent: solid) and arrowhead (absent: triangle); see edgestyles.ts */
  st?: string;
  ah?: string;
  /** arc: the angle (radians) at which a circular-arc edge leaves its ends; positive bends right of source→target */
  k?: number;
  /** edgemark: a glyph on the edge (absent: none), where along it 0..1 (absent: 0.5), its size (absent: 1), its color (absent: the edge's) */
  mk?: string; mt?: number; mz?: number; mc?: number;
  /** NodeTrix: the member row/column the edge meets at a matrix source (pa) or target (pb) */
  pa?: number;
  pb?: number;
  /** semantic zoom, as on NodeRec */
  lz?: number;
  zn?: number;
  zx?: number;
}

/** Interpreter output: text, node, edge, or a (possibly annotated) group. */
export type Seg =
  | string
  | { n: number; t: string }
  /** ends: [id, name] of each end when t is "a-b" / "a->b" (each end links to its node) */
  | { e: number; t: string; ends?: [[number, string], [number, string]] }
  /** c: a list that starts collapsed; l: a label shown inside its brackets ([dept3: v1, …]) */
  /** r: code to run when it's clicked (a command link, e.g. a bestLayout row's layout) */
  /** p: a saved state that hovering the link's table row previews on the display */
  | { g: Seg[]; a?: string; x?: ["n" | "e", number][]; q?: string; c?: number; l?: string; r?: string; p?: string; h?: string; v?: string }   // q: a query naming the members   // x: more members, linked but not shown
  /** a color, shown as a swatch: col is [r, g, b, a], t the text it stands for, nm its name */
  | { col: [number, number, number, number]; t: string; nm?: string }
  /** a table (x >> table): each cell is output, so nodes in it stay linked; c: starts folded */
  | { tbl: { cols: string[]; rows: Seg[][] }; a?: string; x?: ["n" | "e", number][]; c?: number };

/** sh: the shape around the group (absent: convex hull; blob: metaballs; bubble: Bubble Sets; map: GMap-style region; line: LineSets curve); join: a blob in one piece;
 *  auto: a default color, its opacity chosen for the background; sc/sa: outline color and alpha (absent: a darker fill); sw: outline width (absent: 1); rot: turned to fit; pad: room around the nodes */
export interface HullRec { i: number; nodes: number[]; c: number; a: number; sh?: "box" | "roundbox" | "ellipse" | "blob" | "bubble" | "map" | "line"; rot?: boolean; pad?: number; auto?: boolean; join?: boolean; sc?: number; sa?: number; sw?: number;
  /** its label (encircle(..., label=)): text, color, size, position, background shape; lo=false: no halo */
  lb?: string; lc?: number; lz?: number; lp?: "auto" | "top" | "bottom" | "left" | "right" | "center"; lsh?: "pill" | "box"; lo?: boolean;
  /** a label dragged by hand: its middle, from the middle of the shape */
  la?: [number, number] }

/** k: node, edge or hull swatch; "x" a text-only line ("… 32 more") */
export interface LegendEntry {
  k: "n" | "e" | "h" | "x"; c: number; a: number; s?: number; w?: number; t: string;
  /** an edge row's edgemark and its color (absent: the row's) */
  mk?: string; mc?: number;
  /** legendFor(…, encoding="size"): the element's size (edge: width), drawn relative to the legend's largest */
  z?: number;
  /** legendFor rows: the elements the row stands for (ik: "n" nodes, "e" edges)
   *  and a Gython expression for them (the right-click menu acts on it) */
  ids?: number[]; ik?: "n" | "e"; q?: string;
  /** hid: shown only when the legend is expanded; more: the "… N more" row that expands it */
  hid?: boolean; more?: boolean;
}

/** figure(…) / printFigure(…): sizes in points; background "none" is transparent; no background: as on screen. */
export interface FigureOpts {
  width?: number; height?: number; dpi?: number; fontsize?: number; background?: string;
  legends?: "right" | "left" | "top" | "bottom" | "inside";
}

export interface LegendRec {
  i: number;
  entries: LegendEntry[];
  ramp?: { from: number; to: number; min: number; max: number; ticks?: number; stops?: [number, number][]; title?: string };
  /** legendFor / Legend(field): the field it follows */
  auto?: { field: string; kind: string; title?: string | null; enc?: "size" | "shape" };
}

export interface Overlay {
  type: "overlay";
  /** null: follow the light/dark theme */
  background: number | null;
  image: { url: string; x: number; y: number } | null;
  arrow: { length: number | null; width: number | null };
  /** 0 = straight edges; > 0 = every edge curves clockwise (Gephi preview style) */
  curvature: number;
  /** how directed edges show direction: taper (default), fade (dark to light) or arrow (arrowheads) */
  directedStyle?: "taper" | "fade" | "arrow";
  /** lombardiEdges(live=true): dragging a node refits its edges' arcs */
  lombardi?: boolean;
  /** groupLinks(mode): how links to collapsed groups are drawn (null: the defaults) */
  groupLinks?: string | null;
  edgeColor?: "original" | "source" | "target" | "mixed";
  /** names of saved styles (defineStyle) */
  styles?: string[];
  borderWidth?: number;
  /** draw a node or edge on top once its appearance changes (raiseChanged()) */
  raiseChanged?: boolean;
  /** selectionStyle(): outline color and width (px), the rest's opacity (1 = no fading), labels of the rest hidden */
  selStyle?: { color?: number; width?: number; dim?: number; hideLabels?: boolean } | null;
  /** hoverStyle(): highlight color and outline width (px), the rest's opacity (1 = no fading), neighbors kept bright */
  hoverStyle?: { color?: number; width?: number; dim?: number; neighbors?: boolean } | null;
  /** highlightOnly(): drawn at full strength, the rest at dim; v changes whenever it does */
  emphasis?: { nodes: number[]; edges: number[]; dim: number; v: number } | null;
  /** hoverFields(): the fields the tooltip shows at once, by kind (the rest after a moment) */
  hoverFields?: { n: string[]; e: string[] };
  /** labeled lines under the graph (hive plot axes) */
  guides?: { x1: number; y1: number; x2: number; y2: number; label: string }[];
  /** a map drawn under the graph (geoLayout): outlines as flat [x0, y0, x1, y1, …]
   * rings in graph coordinates; fill/stroke null = follow the theme */
  map?: { rings: number[][]; fill: number | null; stroke: number | null } | null;
  guidesNote?: string;
  /** context for semantic dragging (see main.ts dragBehaviour) */
  drag?: DragContext;
  labels?: { outline: boolean; cull: boolean; along?: boolean;
    /** hideOverlappingLabels(by=, padding=): [node id, priority, ...] and pixels kept free */
    by?: number[] | null; padding?: number; placement?: string; screen?: boolean; screenSize?: number;
    /** autoPlaceLabels(): place small graphs' labels automatically (default true) */
    auto?: boolean;
    /** labelFont(): CSS font family (null: Helvetica) and weight */
    font?: string | null; weight?: string | null };
  /** densityMap(): w = weight by node id (null: 1 each); r = spread in graph units (null: from the
   *  node spacing); levels = contour lines as fractions of the peak; colors = the heat ramp, low to high;
   *  a = the heat's strongest opacity */
  density?: { w: Record<string, number> | null; r: number | null; levels: number[]; colors: number[];
    heat: boolean; lines: boolean; a: number } | null;
  /** multiEdges(): how several edges between two nodes are drawn (null: the default fan).
   *  order: lane rank by edge id; at: tick position 0..1 by edge id; maxSpread: a fan's widest
   *  bulge as a share of the edge's length; expand: open a merged pair on click or hover */
  /** zoomGroups(): groups that open as you zoom in (null: none) */
  zoomGroups?: ZoomGroups | null;
  multi?: { style: "fan" | "lanes" | "merge" | "stripes" | "badge" | "ticks"; maxSpread: number;
    expand: "click" | "hover" | null; order?: Record<string, number>; at?: Record<string, number> } | null;
  hulls: HullRec[];
  legends: LegendRec[];
  /** drawLine/drawText/drawRect/drawCircle, in graph coordinates; c null = the theme's ink */
  drawings?: DrawingRec[];
  /** messages traveling along edges (sendMessage), played by the page's own clock */
  messages?: MessageRec[];
}

/** n: the nodes it visits; e: the edges between them; t: when it leaves; d: seconds per edge;
 *  c/a: color and alpha (absent: the theme's); s: radius (absent: from the nodes) */
export interface MessageRec { i: number; n: number[]; e: number[]; t: number; d: number; c?: number; a?: number; s?: number }

/** on: pinned to a node or shape (on=): its coordinates are from that one's middle */
export type DrawingRec = { i: number; c: number | null; a: number; on?: ["n" | "e" | "h", number] } & (
  | { k: "line"; x1: number; y1: number; x2: number; y2: number; w: number; st: "solid" | "dashed" | "dotted"; ar: boolean }
  | { k: "text"; x: number; y: number; t: string; s: number; an: "start" | "middle" | "end" }
  | { k: "rect"; x: number; y: number; ww: number; hh: number; w: number; st: "solid" | "dashed" | "dotted"; f: number | null; fa: number }
  | { k: "circle"; x: number; y: number; r: number; w: number; st: "solid" | "dashed" | "dotted"; f: number | null; fa: number });

/** Columns of record values: i = the element ids, every other key a list aligned with them. */
export type Columns = { i: number[] } & Record<string, unknown[]>;

export interface Morph {
  duration: number;
  nodeAppearAfter: number; nodeDisappearBy: number;
  edgeAppearAfter: number; edgeDisappearBy: number;
  /** colors switch halfway instead of blending (categories, e.g. NetHOPs communities) */
  colorStep?: boolean;
  /** in steps: what goes fades out (turning red), then nodes move, then what comes fades in
   *  (from green); each step is skipped when nothing needs it */
  staged?: boolean;
  /** move along arcs about a center that goes from [0] to [1] (world x, y) instead of in straight lines */
  polar?: [[number, number], [number, number]];
}

/** children: containers (tabs, tab, group, row, column) */
export interface WidgetRec { id: string; kind: string; props: Record<string, unknown>; children?: WidgetRec[] }
/** a menu, toolbar or status bar entry: a widget, a built-in action or a separator */
export type BarItem = WidgetRec | { kind: "action"; name: string; text?: string } | { kind: "sep" };
export interface PanelRec extends WidgetRec { children: WidgetRec[] }

/** The cluster viewer (clusterView, showMotifs(panel=true)): a small drawing per tile.
 *  nodes: [x, y, size, color, ...] in any units (scaled to fit); edges: node index pairs */
export interface TilesMsg {
  type: "tiles"; id: string; title: string;
  /** draw each tile as a picture (PNG) rather than SVG: lighter for many or big clusters */
  images?: boolean;
  /** 1: one tile per row; otherwise as many as fit */
  columns?: number;
  /** where: a grid down the right (default) or one long row under the graph */
  side?: "right" | "bottom";
  /** one scale for every tile (states of one network), not each fitted to itself */
  shared?: boolean;
  /** a picture in the console (saveState, snapshot), not a panel */
  inline?: boolean;
  /** snapshot(view=true): crop the picture to what the graph view shows */
  view?: boolean;
  /** the top-level line of the console cell that made it (as for "out") */
  at?: number;
  /** as for charts: can be made live, is live */
  canLive?: boolean; live?: boolean;
  tiles: { label: string; caption?: string; nodes: number[]; edges: number[]; directed?: boolean;
           ids: ["n" | "e", number][]; q?: string;
           /** lines shown on hover, instead of the caption (which may be cut off) */
           tip?: string[];
           /** the live node behind each drawn node: pointing at one picks it out everywhere */
           nids?: number[];
           /** each edge's color (0xRRGGBB), for a console picture drawn as the graph is */
           ecolors?: number[];
           /** drawn nodes' size, times this (method galleries: small dots) */
           nodeScale?: number;
           /** line width of the edges that matter (not faint), in px (method galleries about edges) */
           edgeWidth?: number;
           /** edges (indices) drawn faint, behind the rest: what a method left out (bestBackbone(gallery=true)) */
           faint?: number[];
           /** closed outlines (x, y pairs, in the nodes' units), drawn stroked with a faint fill behind everything */
           hulls?: { points: number[]; color: number }[];
           /** per edge (as in edges), the x, y points it bends through; empty: a straight line */
           paths?: number[][];
           /** code to run when the tile is clicked (a film strip frame: morph to it) */
           code?: string;
           /** the clickable tile's accessible name ("Load state x"), and the saved state it shows */
           aria?: string; state?: string;
           /** changes since the frame before: new nodes and edges (indices), and where nodes left (x, y, size)* */
           added?: number[]; addedEdges?: number[]; ghosts?: number[] }[];
}

export interface ChartMsg {
  type: "chart"; id: string; kind: "bar" | "pie" | "chord" | "distrib" | "line" | "matrix" | "dendrogram" | "flow";
  /** drawn in the console under its cell (x >> barchart), not in the dock */
  inline?: boolean;
  /** flow (alluvial) charts (plotFlow): a column of groups per state, and the members that go from a
   *  group in one column to a group in the next ([column, group] each) */
  columns?: { label: string; groups: { label: string; size: number; color: number; ids: ["n" | "e", number][] }[] }[];
  flows?: { from: [number, number]; to: [number, number]; size: number; ids: ["n" | "e", number][] }[];
  /** where the panel goes: down the right (default) or under the graph */
  side?: "right" | "bottom";
  /** chord diagrams (plotChord): ribbons between groups a and b (items' indexes); ab is the
   *  flow out of a toward b, ba the flow back; a == b is the flow inside a group */
  chords?: { a: number; b: number; ab: number; ba: number; ids: ["n" | "e", number][] }[];
  /** chord diagrams: directed flows, drawn fading from source to target */
  directed?: boolean;
  /** live: recomputed after every change; canLive: it knows how it was made */
  live?: boolean; canLive?: boolean;
  title: string; xlabel: string; ylabel: string;
  items: { label: string; value: number; color: number; ids: ["n" | "e", number][]; q?: string }[];
  /** line charts: a query for the elements at a point, with {x} for its x value
   *  (spread: "(infected_at >= 0) & (infected_at <= {x})") */
  xq?: string;
  /** line charts: one polyline per series, x and y in data units */
  series?: {
    name: string; color: number; points: [number, number][];
    /** scatter charts: each point's color, elements and label; line: draw this series as a line */
    colors?: number[]; ids?: ["n" | "e", number][][]; labels?: string[]; line?: boolean;
    /** drawn dashed and without dots (a fitted curve) */
    dash?: boolean;
    /** large markers at its points (highlight=) */
    big?: boolean;
    /** line charts: the elements the whole line stands for (plotTrajectory: its node) */
    of?: ["n" | "e", number][];
  }[];
  /** dendrograms (showDendrogram): leaves in drawing order; each merge's position, its two
   *  children's [x, height], and its leaves as the range lo..hi; groups of a cut [lo, hi, color, height] */
  leaves?: { id: number; label: string }[];
  clusters?: { x: number; y: number; a: [number, number]; b: [number, number]; lo: number; hi: number }[];
  dgroups?: [number, number, number, number][];
  /** fixed axis ranges (xrange=/yrange=), in data units */
  xRange?: [number, number]; yRange?: [number, number];
  /** line charts drawn as dots only (plotScatter): each dot links to its elements */
  scatter?: boolean;
  /** log axes (line charts: either; bar and distrib charts: logY) */
  logX?: boolean; logY?: boolean; horizontal?: boolean;
  /** bar charts (plotHistogram(mark=)): a dashed line at a value, at = its place in bins
   *  (bin i spans i..i+1), with its label */
  mark?: { at: number; label: string };
  /** line charts: a dot at each point */
  dots?: boolean;
  /** line charts: no series key (plotSpells: a series per spell, named by its element) */
  nokey?: boolean;
  /** matrix (showMatrix): row/column node names and ids, cells [row, col, value, edge id],
   *  each row's group (order= field) for separators, and whether values are weights */
  labels?: string[]; ids?: number[]; cells?: [number, number, number, number][]; groups?: string[]; weighted?: boolean;
  /** rectangular matrices (rows= and cols=): the columns' names, ids and groups; numbers: write cell values */
  clabels?: string[]; cids?: number[]; cgroups?: string[]; numbers?: boolean;
}

export type UiMsg =
  | { type: "ui"; op: "dock"; panel: PanelRec }
  | { type: "ui"; op: "update"; id: string; props: Record<string, unknown> }
  | { type: "ui"; op: "close"; id: string }
  | { type: "ui"; op: "events"; enabled: string[]; defaults: { highlight: boolean; zoom: boolean; edgeHighlight?: boolean; edgeZoom?: boolean } }
  /** context-menu items added from Python (NodeEditorPopup.addItem); scope n, e or ne */
  | { type: "ui"; op: "menu"; items: { id: string; label: string; scope: "n" | "e" | "ne" }[] }
  | { type: "ui"; op: "timer"; id: string; ms: number; repeat: boolean }
  | { type: "ui"; op: "cancelTimer"; id: string }
  | { type: "ui"; op: "status"; text: string }
  | { type: "ui"; op: "open"; url: string }
  /** apps: the window's regions, menu bar, toolbar, status bar, title and console */
  | { type: "ui"; op: "regions"; sizes: Record<string, number> }
  | { type: "ui"; op: "menubar"; menus: { title: string; items: BarItem[] }[]; keep: string[] }
  | { type: "ui"; op: "toolbar"; items: BarItem[] }
  | { type: "ui"; op: "statusbar"; items: BarItem[] }
  | { type: "ui"; op: "title"; text: string; subtitle: string | null }
  | { type: "ui"; op: "console"; mode: "hidden" | "toggle" | "shown" }
  | { type: "ui"; op: "layoutLoop"; on: boolean; label: string }
  | { type: "ui"; op: "pullComponents"; on: boolean };

/** What a hovered name or query in executed code means now. */
export interface PeekInfo {
  title: string;
  lines: string[];
  items: ["n" | "e", number][];
  /** coloring by a hovered field, shown while hovering: [id, 0xRRGGBB] */
  colors?: { n?: [number, number][]; e?: [number, number][] };
}

export interface Info {
  title: string;
  rows: [string, string][];
  /** which console cells last changed it: [aspect, cell, code] (newest first) */
  prov?: [string, number, string][];
  /** the fields still at their default */
  same?: string[];
}

export type FromWorker =
  | { type: "status"; text: string }
  | { type: "ready"; interruptible: boolean }
  | { type: "scene"; nodes: NodeRec[]; edges: EdgeRec[]; gid?: number; gname?: string }
  | { type: "patch"; nodes: NodeRec[]; edges: EdgeRec[]; removedNodes: number[]; removedEdges: number[]; morph?: Morph; pos?: number[];
      /** elements with only a few simple fields changed: ids, and one list per record key (see Columns) */
      ncols?: Columns; ecols?: Columns }
  /** at: the top-level line of the running console cell that printed it (line labels) */
  | { type: "out"; segs: Seg[]; gid?: number; at?: number }
  | { type: "text"; text: string; at?: number }
  /** the running console cell: how far its command is, which line runs, the graph's size at the start (progress.ts) */
  | RingMsg
  /** summary: one line (with a "did you mean" hint); line: the cell line it happened on */
  /** an Altair (Vega-Lite) chart for the dock; cell: the console cell that made it */
  | { type: "vega"; id: string; title: string; spec: any; cell: number | null; inline?: boolean; fields: { n: string[]; e: string[] };
      live?: boolean; canLive?: boolean }
  /** a chart stopped (or started) being live */
  | { type: "liveState"; id: string; live: boolean }
  /** freshStart(execute=true): Settings → Start fresh, without asking again */
  | { type: "freshStart" }
  /** demo(): the guided tour's steps, starting at `at` */
  | { type: "demo"; steps: TourStep[]; at: number | null }
  /** pauseDisplay(): updates to the view are held until it's resumed */
  | { type: "displayPaused"; on: boolean }
  | { type: "error"; text: string; summary?: string; line?: number; at?: number;
      /** syntax errors: where on the line (0-based columns of the code as typed; end == col: something missing there) */
      col?: number; end?: number;
      /** the summary with the nodes and edges it names linked; gid: the graph they belong to */
      segs?: Seg[]; gid?: number;
      /** a file that wasn't found (FileNotFoundError): the app offers to upload it */
      missing?: string }
  | { type: "help"; topic: string | null }
  | { type: "source"; title: string; parts: { where: string; code: string }[]; note: string }
  | { type: "gallery"; title: string; items: { state: string; caption: string }[] }
  | { type: "split"; right: string | null; left?: string | null }
  | TilesMsg
  | { type: "stateRenamed"; old: string; new: string; code: string }
  | { type: "consoleLog"; name: string; cells: unknown }
  | { type: "timeLimit"; seconds: number }
  | { type: "overviewMap"; on: boolean }
  | { type: "slides"; slides: { note: string }[]; index: number | null }
  /** move the camera: [center x, center y, zoom] in graph coordinates */
  | { type: "camera"; camera: number[]; ms: number }
  /** installPackage(): the page asks the worker to pip-install it */
  | { type: "install"; name: string }
  /** the session's graphs (tabs above the graph when there are several) */
  | { type: "graphs"; names: string[]; current: string }
  /** colorNames(): the names the console shows swatches for changed */
  | { type: "colorNames"; colors: Record<string, string> }
  /** fields: show only these columns (freq >> table(docked=true)) */
  | { type: "table"; kind: "n" | "e"; ids: number[] | null; fields?: string[] }
  | { type: "center"; nodes: number[]; edges: number[] }
  /** collapse (opening false) or expand (true): the members gather into, or spread out of, the group node */
  | { type: "groupMotion"; group: number; members: number[]; c: [number, number]; opening: boolean; fade?: boolean }
  | { type: "messages"; do: "play" | "pause" | "seek"; speed?: number; loop?: boolean; t?: number }
  | { type: "llm"; do: "open" | "key" | "model" | "status"; provider?: string; key?: string; remember?: boolean; model?: string; url?: string }
  /** makeFromMathGenealogy(): the page asks Geneagrapher's backend over a websocket */
  | { type: "genealogy"; url: string; request: unknown }
  /** neo4jLogin(): the page asks for the password */
  | { type: "neo4jLogin"; url: string; user: string }
  | Overlay
  | ChartMsg
  | { type: "movie"; op: "start"; fps: number; name: string }
  | { type: "movie"; op: "stop" }
  /** startImages()/stopImages(): script exports go into one zip instead of separate downloads */
  | { type: "images"; op: "start"; name: string }
  | { type: "images"; op: "stop" }
  | UiMsg
  | { type: "image"; key: string; url: string }
  /** b64: binary content (exportSHP's zip), base64; text is then empty */
  | { type: "download"; name: string; text: string; b64?: string }
  /** loadStatnetData() downloaded a dataset into upload/: the page keeps it, as an upload */
  | { type: "keepFile"; name: string; b64: string }
  /** the installed extensions changed: the page keeps them (py/guess/extensions.py) */
  | { type: "extensions"; list: unknown[] }
  /** connectAssistant(): open (or close) the MCP bridge's WebSocket */
  | { type: "assistant"; op: "connect" | "disconnect"; url?: string }
  /** optimizeLabels(): simulated annealing over label positions in the renderer */
  | { type: "labels"; op: "optimize"; ms: number }
  /** excentricLens(): the lens tool on or off, and its options */
  | { type: "lens"; on: boolean; radius?: number; auto?: boolean; max?: number }
  /** fisheyeLens(): the graphical fisheye on or off; focus is fixed (graph coordinates) or follows the pointer */
  | { type: "fisheye"; on: boolean; distortion?: number; radius?: number; mode?: "polar" | "cartesian"; sizes?: boolean; focus?: [number, number] | null }
  | { type: "select"; nodes: number[]; edges?: number[] }
  /** undo()/redo() reversed or re-applied the command run in console cell `cell` */
  | { type: "undone"; cell: number; undone: boolean }
  | { type: "export"; format: "png" | "jpg" | "svg" | "gif" | "pdf" | "ps" | "eps" | "print"; name: string;
      /** exportPNG(…, legends=…): the legends beside the graph (or inside, over its corner) */
      legends?: "right" | "left" | "top" | "bottom" | "inside";
      /** figure() and printFigure(): the whole graph, sized for print (points) */
      figure?: FigureOpts }
  | { type: "exportChart"; id: string; format: "svg" | "png" | "pdf" | "json"; name: string }
  | { type: "done"; id: number; ok: boolean }
  | { type: "reply"; id: number; value: unknown };

export type ToWorker =
  | { type: "init"; files: Record<string, string>; data: Record<string, string>;
      /** datasets fetched on first read (name -> absolute URL): the cookbooks' data */
      lazy?: Record<string, string>; interrupt?: SharedArrayBuffer;
      /** installed extensions (the browser's; the desktop app reads its folder); safe: load none */
      extensions?: unknown[]; safe?: boolean }
  /** quiet: a watched cell refreshing (not added to history or undo) */
  | { type: "run"; id: number; code: string; echo?: boolean; cell?: number; quiet?: boolean }
  | { type: "complete"; id: number; code: string }
  | { type: "completions"; id: number; text: string }
  | { type: "liveSpots"; id: number; cell: number; code: string }
  | { type: "setArg"; id: number; code: string; at: number; name: string; value: string | null }
  | { type: "replace"; id: number; cell: number; code: string }
  | { type: "docs"; id: number }
  | { type: "colors"; id: number }
  | { type: "scales"; id: number }
  | { type: "snapshot"; id: number; since: number }
  | { type: "event"; id: number; target: string; name: string; value: string }
  | { type: "describe"; id: number; kind: "n" | "e"; ident: number }
  | { type: "cellChanges"; id: number; cell: number }
  | { type: "peek"; id: number; expr: string }
  /** the history scrubber: list the undo steps, a step's elements, move to a position */
  | { type: "historySteps"; id: number }
  | { type: "historyItems"; id: number; step: number }
  | { type: "historyGoto"; id: number; at: number }
  | { type: "forgetCell"; id: number; cell: number }
  | { type: "tourCheck"; id: number; step: number }
  /** filter the data table with a Gython expression (full: run calls too, isolated) */
  | { type: "tableQuery"; id: number; expr: string; kind: "n" | "e"; full: boolean }
  /** the Cluster tool: which nodes are labeled in a field */
  | { type: "clusterInfo"; id: number; field: string }
  /** make a chart live (recomputed after every change) or not */
  | { type: "live"; id: number; chart: string; on: boolean }
  | { type: "assign"; id: number; name: string; items: ["n" | "e", number][] }
  /** nodes dragged on the display, as [id, x, y, id, x, y, ...] (one undo step) */
  | { type: "select"; nodes: number[]; edges?: number[] }
  /** nodes being dragged, as [id, x, y, ...]: a continuous layout holds them there; done = released */
  | { type: "hold"; pos: number[]; done: boolean }
  | { type: "install"; name: string }
  /** the Geneagrapher backend's graph reply (JSON text) for makeFromMathGenealogy */
  | { type: "genealogy"; text: string }
  /** neo4jLogin()'s answer: kept in the worker's memory only (py/guess/connectors.py) */
  | { type: "neo4jAuth"; url: string; user: string; password: string }
  /** the last click on the graph, in graph coordinates */
  | { type: "click"; x: number; y: number }
  | { type: "writeFile"; id: number; name: string; data: Uint8Array }
  /** the files uploaded or written this session (not the bundled datasets), after removing `remove` */
  | { type: "files"; id: number; remove?: string }
  /** help index, field summaries (filters/style panel) or data-table rows */
  /** asking a model for code: the prompt for a request ("ask") or a check of the reply's code ("check") */
  | { type: "ai"; id: number; args: { do: "ask" | "check"; request?: string; code?: string; recent?: string[]; error?: string | null; compact?: boolean } }
  | { type: "query"; id: number; what: "help" | "fields" | "table" | "hulls" | "workspace" | "timeline" | "suggest" | "summary" | "about" | "statePos" | "rowPreview" | "states" | "stateGallery" | "stateScene" | "best" | "fileUses"; kind?: string; ids?: number[] | null };

export interface DragContext {
  /** circleLayout(): nodes slide around the ring and reorder */
  ring?: { cx: number; cy: number; r: number; ids: number[] };
  /** scatterLayout(x, y): dragging edits the two fields */
  axes?: { x: string; y: string; x0: number; sx: number; y0: number; sy: number; h: number;
           xint: boolean; yint: boolean; xedit: boolean; yedit: boolean };
}
