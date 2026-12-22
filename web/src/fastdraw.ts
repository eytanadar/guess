// Plain nodes and straight edges drawn by the GPU: one instanced quad per node or
// edge, shaded in the fragment shader (signed distance to the shape). Nothing is
// tessellated on the CPU, so a full redraw of 100k nodes costs a buffer upload,
// not seconds of triangulation. Styled elements (polygons, pies, curves, line styles,
// arrowheads) go to a triangle layer (Tris below), cut into triangles in linear time
// and antialiased by the canvas's multisampling, as Pixi Graphics are.
import { Buffer, BufferUsage, Geometry, GlProgram, Mesh, Shader } from "pixi.js";
import { gradientPieces, type Prim } from "./edgestyles";

const TRANSFORM = `
uniform mat3 uProjectionMatrix;
uniform mat3 uWorldTransformMatrix;
uniform mat3 uTransformMatrix;
uniform highp float uPx;
uniform highp float uTime;
vec4 place(vec2 p) {
  mat3 m = uProjectionMatrix * uWorldTransformMatrix * uTransformMatrix;
  return vec4((m * vec3(p, 1.0)).xy, 0.0, 1.0);
}`;

// signed distance to a node's outline: 0 box, 1 ellipse, 2 rounded box
const SHAPE_DIST = `
float box(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
float shapeDist(vec2 p, vec2 hb, float kind) {
  if (kind > 0.5 && kind < 1.5) {
    vec2 b = max(hb, vec2(1e-4));
    return (length(p / b) - 1.0) * min(b.x, b.y);           // an ellipse, close enough at node sizes
  }
  return box(p, hb, kind > 1.5 ? min(hb.x, hb.y) * 0.5 : 0.0);
}`;

const NODE_VERT = `
attribute vec2 aPosition;
attribute vec4 aBox;       // center x, y; half width, half height
attribute vec4 aFill;
attribute vec4 aStroke;
attribute vec2 aShape;     // kind (0 box, 1 ellipse, 2 rounded box), border width
${TRANSFORM}
varying vec2 vLocal;
varying vec2 vHalf;
varying vec4 vFill;
varying vec4 vStroke;
varying vec2 vShape;
void main(void) {
  vec2 h = aBox.zw + aShape.y * 0.5 + uPx * 1.5;     // room for half the border and the antialiasing
  vLocal = aPosition * h;
  gl_Position = place(aBox.xy + vLocal);
  vHalf = aBox.zw;
  vFill = aFill;
  vStroke = aStroke;
  vShape = aShape;
}`;

const NODE_FRAG = `
varying vec2 vLocal;
varying vec2 vHalf;
varying vec4 vFill;
varying vec4 vStroke;
varying vec2 vShape;
uniform highp float uPx;
uniform vec4 uColor;
${SHAPE_DIST}
void main(void) {
  float d = shapeDist(vLocal, vHalf, vShape.x);
  float bw = vShape.y * 0.5;
  float outer = clamp(0.5 - (d - bw) / uPx, 0.0, 1.0);
  float inner = clamp(0.5 - (d + bw) / uPx, 0.0, 1.0);
  if (outer <= 0.0) discard;
  vec3 rgb = mix(vStroke.rgb, vFill.rgb, bw > 0.0 ? inner / outer : 1.0);
  float a = outer * vFill.a;
  gl_FragColor = vec4(rgb * a, a) * uColor;
}`;

// a pie node: its shape and fill, up to 8 slices running clockwise from the top in a circle of
// radius min(half width, half height) (ending at aEnds, colors 0xRRGGBB in aCols), then its outline
const PIE_VERT = `
attribute vec2 aPosition;
attribute vec4 aBox;
attribute vec4 aFill;
attribute vec4 aStroke;
attribute vec2 aShape;
attribute vec4 aPie;       // first slice's start (turns), inner radius (fraction), slice count
attribute vec4 aEnds0;     // slice ends, in turns after the start
attribute vec4 aEnds1;
attribute vec4 aCols0;
attribute vec4 aCols1;
${TRANSFORM}
varying vec2 vLocal;
varying vec2 vHalf;
varying vec4 vFill;
varying vec4 vStroke;
varying vec2 vShape;
varying vec4 vPie;
varying vec4 vEnds0;
varying vec4 vEnds1;
varying vec4 vCols0;
varying vec4 vCols1;
void main(void) {
  vec2 h = aBox.zw + aShape.y * 0.5 + uPx * 1.5;
  vLocal = aPosition * h;
  gl_Position = place(aBox.xy + vLocal);
  vHalf = aBox.zw; vFill = aFill; vStroke = aStroke; vShape = aShape;
  vPie = aPie; vEnds0 = aEnds0; vEnds1 = aEnds1; vCols0 = aCols0; vCols1 = aCols1;
}`;

const PIE_FRAG = `
varying vec2 vLocal;
varying vec2 vHalf;
varying vec4 vFill;
varying vec4 vStroke;
varying vec2 vShape;
varying vec4 vPie;
varying vec4 vEnds0;
varying vec4 vEnds1;
varying vec4 vCols0;
varying vec4 vCols1;
uniform highp float uPx;
uniform vec4 uColor;
${SHAPE_DIST}
// (no indexing by a variable: GLSL ES 1.0 allows only constant or loop indices)
float pick(vec4 a, vec4 b, int i) {
  if (i == 0) return a.x; if (i == 1) return a.y; if (i == 2) return a.z; if (i == 3) return a.w;
  if (i == 4) return b.x; if (i == 5) return b.y; if (i == 6) return b.z; return b.w;
}
float endOf(int i) { return pick(vEnds0, vEnds1, i); }
vec3 colorOf(int i) {
  float c = pick(vCols0, vCols1, i);
  return vec3(floor(c / 65536.0), mod(floor(c / 256.0), 256.0), mod(c, 256.0)) / 255.0;
}
void main(void) {
  float d = shapeDist(vLocal, vHalf, vShape.x);
  float bw = vShape.y * 0.5;
  float outer = clamp(0.5 - (d - bw) / uPx, 0.0, 1.0);
  float inner = clamp(0.5 - (d + bw) / uPx, 0.0, 1.0);
  if (outer <= 0.0) discard;
  vec3 fill = vFill.rgb;
  float r = min(vHalf.x, vHalf.y), rho = length(vLocal);
  float cov = clamp(0.5 - (rho - r) / uPx, 0.0, 1.0);
  if (vPie.y > 0.0) cov *= clamp(0.5 - (r * vPie.y - rho) / uPx, 0.0, 1.0);
  if (cov > 0.0) {
    float turn = fract(atan(vLocal.x, -vLocal.y) / 6.2831853 - vPie.x);   // from the first slice's start, clockwise
    int n = int(vPie.z + 0.5);
    float start = 0.0;
    for (int i = 0; i < 8; i++) {
      if (i >= n) break;
      float end = endOf(i);
      if (turn < end) {
        vec3 c = colorOf(i);
        // blend toward the neighbor within a pixel of a slice border (Graphics gets this from multisampling)
        float px = uPx / max(rho * 6.2831853, 1e-4);
        float toEnd = end - turn, toStart = turn - start;
        if (toEnd < toStart && i + 1 < n && end < 0.9999) c = mix(c, colorOf(i + 1), clamp(0.5 - toEnd / px, 0.0, 0.5));
        else if (toStart <= toEnd && i > 0) c = mix(c, colorOf(i - 1), clamp(0.5 - toStart / px, 0.0, 0.5));
        else if (toStart <= toEnd && end >= 0.9999 && n > 1) c = mix(c, colorOf(0), clamp(0.5 - toStart / px, 0.0, 0.5));
        fill = mix(fill, c, cov);
        break;
      }
      start = end;
    }
  }
  vec3 rgb = mix(vStroke.rgb, fill, bw > 0.0 ? inner / outer : 1.0);
  float a = outer * vFill.a;
  gl_FragColor = vec4(rgb * a, a) * uColor;
}`;

const EDGE_VERT = `
attribute vec2 aPosition;  // x: 0 at the source, 1 at the target; y: -1..1 across
attribute vec4 aEnds;      // source x, y; target x, y
attribute vec2 aWidth;     // width at the source and at the target
attribute vec4 aColor;
attribute vec4 aColor2;    // the color at the target (the same as aColor unless the edge fades)
${TRANSFORM}
varying float vAcross;
varying float vHalf;
varying vec4 vColor;
void main(void) {
  vec2 a = aEnds.xy, b = aEnds.zw, d = b - a;
  float len = length(d);
  vec2 u = len > 0.0 ? d / len : vec2(1.0, 0.0);
  vec2 n = vec2(-u.y, u.x);
  float w = mix(aWidth.x, aWidth.y, aPosition.x);
  // never thinner than a device pixel: thinner lines fade instead of breaking up
  float hw = max(w * 0.5, uPx * 0.5);
  float reach = hw + uPx;
  vAcross = aPosition.y * reach;
  gl_Position = place(mix(a, b, aPosition.x) + n * vAcross);
  vHalf = hw;
  vec4 c = mix(aColor, aColor2, aPosition.x);
  vColor = vec4(c.rgb, c.a * min(1.0, w / (2.0 * hw)));
}`;

const CURVE_SEGMENTS = 24;

// a curved edge: a rational quadratic Bezier from aEnds.xy to aEnds.zw with control point
// aCurve.xy and weight aCurve.z (1: a parabola; cos(half the sweep): a circular arc)
const CURVE_VERT = `
attribute vec2 aPosition;  // x: 0 at the source, 1 at the target; y: -1..1 across
attribute vec4 aEnds;
attribute vec4 aCurve;
attribute vec2 aWidth;
attribute vec4 aColor;
attribute vec4 aColor2;
${TRANSFORM}
varying float vAcross;
varying float vHalf;
varying vec4 vColor;
vec2 at(float t) {
  float u = 1.0 - t, w = aCurve.z;
  vec3 p = vec3(aEnds.xy, 1.0) * u * u + vec3(aCurve.xy * w, w) * 2.0 * u * t + vec3(aEnds.zw, 1.0) * t * t;
  return p.xy / p.z;
}
void main(void) {
  float t = aPosition.x;
  vec2 p = at(t), d = at(min(t + 0.002, 1.0)) - at(max(t - 0.002, 0.0));
  float len = length(d);
  vec2 u = len > 0.0 ? d / len : vec2(1.0, 0.0);
  vec2 n = vec2(-u.y, u.x);
  float w = mix(aWidth.x, aWidth.y, t);
  float hw = max(w * 0.5, uPx * 0.5);
  vAcross = aPosition.y * (hw + uPx);
  gl_Position = place(p + n * vAcross);
  vHalf = hw;
  vec4 c = mix(aColor, aColor2, t);
  vColor = vec4(c.rgb, c.a * min(1.0, w / (2.0 * hw)));
}`;

const EDGE_FRAG = `
varying float vAcross;
varying float vHalf;
varying vec4 vColor;
uniform highp float uPx;
uniform vec4 uColor;
void main(void) {
  float cov = clamp(0.5 - (abs(vAcross) - vHalf) / uPx, 0.0, 1.0);
  if (cov <= 0.0) discard;
  float a = cov * vColor.a;
  gl_FragColor = vec4(vColor.rgb * a, a) * uColor;
}`;

const TRI_VERT = `
attribute vec2 aPosition;  // which corner: (1,0) the first, (0,1) the second, (0,0) the third
attribute vec4 aAB;        // the first two corners
attribute vec2 aC;         // the third
attribute vec4 aColor;
${TRANSFORM}
varying vec4 vColor;
void main(void) {
  gl_Position = place(aAB.xy * aPosition.x + aAB.zw * aPosition.y + aC * (1.0 - aPosition.x - aPosition.y));
  vColor = aColor;
}`;

const TRI_FRAG = `
varying vec4 vColor;
uniform vec4 uColor;
void main(void) {
  gl_FragColor = vec4(vColor.rgb * vColor.a, vColor.a) * uColor;
}`;

const DASH_VERT = `
attribute vec2 aPosition;  // x: 0 at the segment's start, 1 at its end; y: -1..1 across
attribute vec4 aEnds;      // start x, y; end x, y
attribute vec4 aDash;      // distance along the line at the start; line width; dash; gap (dash 0: dots)
attribute vec4 aColor;
attribute vec2 aFlow;      // flow speed (graph units a second), 0 for still dashes
${TRANSFORM}
varying vec2 vAt;          // distance along the whole line; distance across
varying vec2 vRange;       // this segment's span along the line
varying vec4 vDash;        // dash, gap, half width, dot radius
varying float vPhase;
varying vec4 vColor;
void main(void) {
  vec2 a = aEnds.xy, b = aEnds.zw, d = b - a;
  float len = length(d);
  vec2 u = len > 0.0 ? d / len : vec2(1.0, 0.0);
  vec2 n = vec2(-u.y, u.x);
  float hw = max(aDash.y * 0.5, uPx * 0.5), r = max(aDash.y * 0.6, 0.6);
  float reach = (aDash.z <= 0.0 ? max(hw, r) : hw) + uPx;
  float ext = (aDash.z <= 0.0 ? r : 0.0) + uPx;                  // dots near an end still draw whole
  float t = mix(-ext, len + ext, aPosition.x);
  gl_Position = place(a + u * t + n * aPosition.y * reach);
  vAt = vec2(aDash.x + t, aPosition.y * reach);
  vRange = vec2(aDash.x, aDash.x + len);
  vDash = vec4(aDash.z, aDash.w, hw, r);
  vPhase = uTime * aFlow.x;
  vColor = vec4(aColor.rgb, aColor.a * min(1.0, aDash.y / (2.0 * hw)));
}`;

// as dashes() in edgestyles.ts: a dash wherever (s - phase) mod (dash + gap) < dash; dots centered at s = phase mod period
const DASH_FRAG = `
varying vec2 vAt;
varying vec2 vRange;
varying vec4 vDash;
varying float vPhase;
varying vec4 vColor;
uniform highp float uPx;
uniform vec4 uColor;
void main(void) {
  float s = vAt.x, period = vDash.x + vDash.y, cov;
  if (vDash.x <= 0.0) {
    float c = vPhase + floor((s - vPhase) / period + 0.5) * period;    // the nearest dot's center
    if (c < vRange.x || c >= vRange.y) discard;                          // drawn by the segment it sits on
    cov = clamp(0.5 - (length(vec2(s - c, vAt.y)) - vDash.w) / uPx, 0.0, 1.0);
  } else {
    if (s < vRange.x || s > vRange.y) discard;
    float m = mod(s - vPhase, period);
    cov = clamp(min(m, vDash.x - m) / uPx + 0.5, 0.0, 1.0) * clamp(0.5 - (abs(vAt.y) - vDash.z) / uPx, 0.0, 1.0);
  }
  if (cov <= 0.0) discard;
  float a = cov * vColor.a;
  gl_FragColor = vec4(vColor.rgb * a, a) * uColor;
}`;

/** One instanced layer: a quad (or triangle) drawn once per item, with `floats` per-item values. */
class Instanced {
  readonly mesh: Mesh<Geometry, Shader>;
  private buf: Buffer;
  private data: Float32Array;
  private count = 0;
  private shader: Shader;
  readonly floats: number;

  constructor(quad: number[], attrs: [string, number][], vertex: string, fragment: string, index = [0, 1, 2, 0, 2, 3]) {
    const floats = (this.floats = attrs.reduce((k, [, n]) => k + n, 0));
    this.data = new Float32Array(floats * 1024);
    this.buf = new Buffer({ data: this.data, usage: BufferUsage.VERTEX | BufferUsage.COPY_DST });
    const attributes: Record<string, object> = {
      aPosition: { buffer: new Buffer({ data: new Float32Array(quad), usage: BufferUsage.VERTEX }), format: "float32x2" },
    };
    let off = 0;
    for (const [name, n] of attrs) {
      attributes[name] = { buffer: this.buf, format: n === 2 ? "float32x2" : "float32x4", stride: floats * 4, offset: off * 4, instance: true };
      off += n;
    }
    const geometry = new Geometry({ attributes: attributes as never, indexBuffer: index, instanceCount: 0 });
    this.shader = new Shader({
      glProgram: GlProgram.from({ vertex, fragment, name: "guess-fast", preferredFragmentPrecision: "highp" }),
      resources: { fastUniforms: { uPx: { value: 1, type: "f32" }, uTime: { value: 0, type: "f32" } } },
    });
    this.mesh = new Mesh({ geometry, shader: this.shader });
    this.mesh.visible = false;
  }

  /** Room for n items; returns the array to write them into (from index 0). */
  begin(n: number): Float32Array {
    if (n * this.floats > this.data.length) {
      this.data = new Float32Array(Math.max(n, 2 * this.data.length / this.floats) * this.floats);
      this.buf.data = this.data;
    }
    this.count = 0;
    return this.data;
  }

  end(n: number) {
    this.count = n;
    this.buf.update(n * this.floats * 4);
    this.mesh.geometry.instanceCount = n;
    this.mesh.visible = n > 0;
  }

  /** World units per device pixel, for antialiasing and the minimum line width. */
  setPixel(px: number) {
    (this.shader.resources.fastUniforms as { uniforms: { uPx: number } }).uniforms.uPx = px;
  }

  /** Seconds, for flow dashes. */
  setTime(t: number) {
    (this.shader.resources.fastUniforms as { uniforms: { uTime: number } }).uniforms.uTime = t;
  }
}

export const NODE_FLOATS = 14;
export const EDGE_FLOATS = 14;

export function nodeLayer() {
  return new Instanced([-1, -1, 1, -1, 1, 1, -1, 1],
    [["aBox", 4], ["aFill", 4], ["aStroke", 4], ["aShape", 2]], NODE_VERT, NODE_FRAG);
}

export function edgeLayer() {
  return new Instanced([0, -1, 1, -1, 1, 1, 0, 1],
    [["aEnds", 4], ["aWidth", 2], ["aColor", 4], ["aColor2", 4]], EDGE_VERT, EDGE_FRAG);
}

export const PIE_FLOATS = 34;
export const PIE_SLICES = 8;

export function pieLayer() {
  return new Instanced([-1, -1, 1, -1, 1, 1, -1, 1],
    [["aBox", 4], ["aFill", 4], ["aStroke", 4], ["aShape", 2], ["aPie", 4], ["aEnds0", 4], ["aEnds1", 4], ["aCols0", 4], ["aCols1", 4]],
    PIE_VERT, PIE_FRAG);
}

export const CURVE_FLOATS = 18;

/** Curved edges: a strip of CURVE_SEGMENTS quads per edge, placed by the vertex shader. */
export function curveLayer() {
  const strip: number[] = [], index: number[] = [];
  for (let i = 0; i <= CURVE_SEGMENTS; i++) strip.push(i / CURVE_SEGMENTS, -1, i / CURVE_SEGMENTS, 1);
  for (let i = 0; i < CURVE_SEGMENTS; i++) {
    const k = 2 * i;
    index.push(k, k + 2, k + 3, k, k + 3, k + 1);
  }
  return new Instanced(strip, [["aEnds", 4], ["aCurve", 4], ["aWidth", 2], ["aColor", 4], ["aColor2", 4]], CURVE_VERT, EDGE_FRAG, index);
}

export type FastLayer = ReturnType<typeof nodeLayer>;

const TRI_FLOATS = 10;
/** cos and sin of i/k of a half turn, i = 0..k: the points of a round cap */
const halfTurn = (k: number) => Array.from({ length: 2 * (k + 1) }, (_v, j) => (j % 2 ? Math.sin : Math.cos)(((j >> 1) / k) * Math.PI));
const CAP4 = halfTurn(4), CAP10 = halfTurn(10);
const DASH_FLOATS = 14;

/** Dashed and dotted lines, one quad per segment, the dashes cut by the shader (so a long edge costs no more). */
class DashLines {
  readonly layer = new Instanced([0, -1, 1, -1, 1, 1, 0, 1], [["aEnds", 4], ["aDash", 4], ["aColor", 4], ["aFlow", 2]], DASH_VERT, DASH_FRAG);
  private d = new Float32Array(DASH_FLOATS * 1024);
  private n = 0;

  begin() { this.n = 0; }

  end() {
    const out = this.layer.begin(this.n);
    out.set(this.d.subarray(0, this.n * DASH_FLOATS));
    this.layer.end(this.n);
  }

  add(p: number[], w: number, on: number, off: number, speed: number, col: number[]) {
    let along = 0;
    for (let k = 0; k + 3 < p.length; k += 2) {
      const len = Math.hypot(p[k + 2] - p[k], p[k + 3] - p[k + 1]);
      if (len <= 0) continue;
      if (this.n * DASH_FLOATS >= this.d.length) {
        const d = new Float32Array(this.d.length * 2);
        d.set(this.d);
        this.d = d;
      }
      const d = this.d, i = this.n++ * DASH_FLOATS;
      d[i] = p[k]; d[i + 1] = p[k + 1]; d[i + 2] = p[k + 2]; d[i + 3] = p[k + 3];
      d[i + 4] = along; d[i + 5] = w; d[i + 6] = on; d[i + 7] = off;
      d[i + 8] = col[0]; d[i + 9] = col[1]; d[i + 10] = col[2]; d[i + 11] = col[3];
      d[i + 12] = speed; d[i + 13] = 0;
      along += len;
    }
  }
}

/**
 * Triangles for the GPU, built shape by shape in drawing order (so overlaps stack as
 * they would in Graphics) and sent in one upload by end(). Polylines are mitred strips,
 * polygons fans from their first point (every polygon here is star-shaped from it), and
 * a "strip" polygon (one side, then the other side reversed) quads; nothing calls earcut.
 */
export class Tris {
  readonly layer = new Instanced([1, 0, 0, 1, 0, 0], [["aAB", 4], ["aC", 2], ["aColor", 4]], TRI_VERT, TRI_FRAG, [0, 1, 2]);
  private dash = new DashLines();
  /** the triangles, then the dashed lines over them */
  readonly meshes = [this.layer.mesh, this.dash.layer.mesh];
  private d = new Float32Array(TRI_FLOATS * 4096);
  private n = 0;
  private col = [0, 0, 0, 1];

  begin() { this.n = 0; this.dash.begin(); }

  end() {
    const out = this.layer.begin(this.n);
    out.set(this.d.subarray(0, this.n * TRI_FLOATS));
    this.layer.end(this.n);
    this.dash.end();
  }

  setPixel(px: number) { this.dash.layer.setPixel(px); }

  /** Seconds since the flow started (0: still, for reduced motion). */
  setTime(t: number) { this.dash.layer.setTime(t); }

  color(c: number, a: number) {
    this.col = [((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255, a];
  }

  tri(x0: number, y0: number, x1: number, y1: number, x2: number, y2: number) {
    if (this.n * TRI_FLOATS >= this.d.length) {
      const d = new Float32Array(this.d.length * 2);
      d.set(this.d);
      this.d = d;
    }
    const d = this.d, k = this.n++ * TRI_FLOATS, c = this.col;
    d[k] = x0; d[k + 1] = y0; d[k + 2] = x1; d[k + 3] = y1; d[k + 4] = x2; d[k + 5] = y2;
    d[k + 6] = c[0]; d[k + 7] = c[1]; d[k + 8] = c[2]; d[k + 9] = c[3];
  }

  /** A polygon star-shaped from its first point (convex ones, arrowheads, marks). */
  fan(p: number[]) {
    for (let k = 2; k + 3 < p.length; k += 2) this.tri(p[0], p[1], p[k], p[k + 1], p[k + 2], p[k + 3]);
  }

  /** A band given as one side's points, then the other side's in reverse (a taper). */
  strip(p: number[]) {
    const m = p.length >> 2;           // points per side
    for (let i = 0; i + 1 < m; i++) {
      const l0 = 2 * i, l1 = l0 + 2, r0 = p.length - 2 - 2 * i, r1 = r0 - 2;
      this.tri(p[l0], p[l0 + 1], p[l1], p[l1 + 1], p[r1], p[r1 + 1]);
      this.tri(p[l0], p[l0 + 1], p[r1], p[r1 + 1], p[r0], p[r0 + 1]);
    }
  }

  dot(x: number, y: number, r: number) {
    const k = r < 3 ? 10 : r < 12 ? 20 : 40;
    let px = x + r, py = y;
    for (let i = 1; i <= k; i++) {
      const t = (i / k) * 2 * Math.PI, qx = x + r * Math.cos(t), qy = y + r * Math.sin(t);
      this.tri(x, y, px, py, qx, qy);
      px = qx; py = qy;
    }
  }

  /** A polyline w wide with mitred joins; round: half-disc caps at the ends; closed: joins its ends too. */
  line(p0: number[], w: number, round = false, closed = false) {
    const p: number[] = [];
    for (let k = 0; k + 1 < p0.length; k += 2) {
      const m = p.length;
      if (m && Math.abs(p0[k] - p[m - 2]) < 1e-9 && Math.abs(p0[k + 1] - p[m - 1]) < 1e-9) continue;
      p.push(p0[k], p0[k + 1]);
    }
    if (closed && p.length > 4 && Math.abs(p[0] - p[p.length - 2]) < 1e-9 && Math.abs(p[1] - p[p.length - 1]) < 1e-9) p.length -= 2;
    const m = p.length >> 1, hw = w / 2;
    if (m < 2) {
      if (round && m === 1) this.dot(p[0], p[1], hw);
      return;
    }
    if (m === 2 && !closed) {
      // one segment (most edges): a quad, no joins to work out
      const ax = p[0], ay = p[1], bx = p[2], by = p[3], L = Math.hypot(bx - ax, by - ay) || 1;
      const nx = -(by - ay) / L, ny = (bx - ax) / L, ox = nx * hw, oy = ny * hw;
      this.tri(ax + ox, ay + oy, bx + ox, by + oy, bx - ox, by - oy);
      this.tri(ax + ox, ay + oy, bx - ox, by - oy, ax - ox, ay - oy);
      if (round) {
        this.cap(ax, ay, -nx, -ny, hw, 1);
        this.cap(bx, by, nx, ny, hw, -1);
      }
      return;
    }
    // the unit normal of segment i (from point i to i + 1; the last wraps when closed)
    const segs = closed ? m : m - 1, nx = new Float64Array(segs), ny = new Float64Array(segs);
    for (let i = 0; i < segs; i++) {
      const j = (i + 1) % m, dx = p[2 * j] - p[2 * i], dy = p[2 * j + 1] - p[2 * i + 1], L = Math.hypot(dx, dy) || 1;
      nx[i] = -dy / L; ny[i] = dx / L;
    }
    const lx = new Float64Array(m), ly = new Float64Array(m);       // offset to the left side at each point
    for (let i = 0; i < m; i++) {
      const a = closed ? (i + segs - 1) % segs : i - 1, b = closed ? i : Math.min(i, segs - 1);
      if (a < 0) { lx[i] = nx[b] * hw; ly[i] = ny[b] * hw; continue; }
      let mx = nx[a] + nx[b], my = ny[a] + ny[b];
      const ml = Math.hypot(mx, my);
      if (ml < 1e-6) { lx[i] = nx[b] * hw; ly[i] = ny[b] * hw; continue; }
      mx /= ml; my /= ml;
      const len = hw / Math.max(mx * nx[b] + my * ny[b], 0.25);      // miter, at most 4 half-widths
      lx[i] = mx * len; ly[i] = my * len;
    }
    for (let i = 0; i < segs; i++) {
      const j = (i + 1) % m;
      const ax = p[2 * i], ay = p[2 * i + 1], bx = p[2 * j], by = p[2 * j + 1];
      this.tri(ax + lx[i], ay + ly[i], bx + lx[j], by + ly[j], bx - lx[j], by - ly[j]);
      this.tri(ax + lx[i], ay + ly[i], bx - lx[j], by - ly[j], ax - lx[i], ay - ly[i]);
    }
    if (round && !closed) {
      this.cap(p[0], p[1], -nx[0], -ny[0], hw, 1);
      this.cap(p[2 * m - 2], p[2 * m - 1], nx[segs - 1], ny[segs - 1], hw, -1);
    }
  }

  /** A half disc of radius r at (x, y), on the side away from the line (normal n, side s). */
  private cap(x: number, y: number, nx: number, ny: number, r: number, s: number) {
    const turn = r < 3 ? CAP4 : CAP10;                 // the normal turned by i/k of a half turn
    let px = x + nx * r, py = y + ny * r;
    for (let i = 2; i < turn.length; i += 2) {
      const c = turn[i], sn = s * turn[i + 1];
      const qx = x + r * (nx * c - ny * sn), qy = y + r * (nx * sn + ny * c);
      this.tri(x, y, px, py, qx, qy);
      px = qx; py = qy;
    }
  }

  /** Edge shapes (edgestyles.ts), drawn as drawPrims draws them with Graphics; flow dashes move
   *  at speed graph units a second (see setTime). */
  prims(prims: Prim[], speed = 0) {
    for (const q of prims) {
      this.color(q.c, q.a);
      if (q.k === "poly") {
        if (q.strip) this.strip(q.p);
        else this.fan(q.p);
      } else if (q.k === "dot") this.dot(q.x, q.y, q.r);
      else if (q.grad) {
        for (const [piece, col] of gradientPieces(q.p, q.grad[0], q.grad[1])) {
          this.color(col, q.a);
          this.line(piece, q.w);
        }
      } else if (q.dash) this.dash.add(q.p, q.w, q.dash[0], q.dash[1], q.flow ? speed : 0, this.col);
      else this.line(q.p, q.w, true);
    }
  }
}

/** Node kinds the shader draws: 0 box, 1 ellipse, 2 rounded box; -1 = not drawable here. */
export function fastShape(s: number): number {
  if (s === 2 || s === 5 || s === 9) return 1;
  if (s === 3 || s === 6 || s === 10) return 2;
  if ((s >= 11 && s <= 14) || (s >= 103 && s <= 164)) return -1;   // polygons
  return 0;
}

/** Write an 0xRRGGBB color and alpha as four floats at k. */
export function putColor(out: Float32Array, k: number, c: number, a: number) {
  out[k] = ((c >> 16) & 255) / 255;
  out[k + 1] = ((c >> 8) & 255) / 255;
  out[k + 2] = (c & 255) / 255;
  out[k + 3] = a;
}
