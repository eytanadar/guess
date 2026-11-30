// Plain nodes and straight edges drawn by the GPU: one instanced quad per node or
// edge, shaded in the fragment shader (signed distance to the shape). Nothing is
// tessellated on the CPU, so a full redraw of 100k nodes costs a buffer upload,
// not seconds of triangulation. Styled elements (pies, images, polygons, curves,
// line styles, arrowheads) stay on Pixi Graphics in renderer.ts.
import { Buffer, BufferUsage, Geometry, GlProgram, Mesh, Shader } from "pixi.js";

const TRANSFORM = `
uniform mat3 uProjectionMatrix;
uniform mat3 uWorldTransformMatrix;
uniform mat3 uTransformMatrix;
uniform highp float uPx;
vec4 place(vec2 p) {
  mat3 m = uProjectionMatrix * uWorldTransformMatrix * uTransformMatrix;
  return vec4((m * vec3(p, 1.0)).xy, 0.0, 1.0);
}`;

const NODE_VERT = `
attribute vec2 aPosition;
attribute vec4 aBox;       // centre x, y; half width, half height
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
float box(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
void main(void) {
  float d;
  if (vShape.x > 0.5 && vShape.x < 1.5) {
    vec2 b = max(vHalf, vec2(1e-4));
    d = (length(vLocal / b) - 1.0) * min(b.x, b.y);           // an ellipse, close enough at node sizes
  } else {
    d = box(vLocal, vHalf, vShape.x > 1.5 ? min(vHalf.x, vHalf.y) * 0.5 : 0.0);
  }
  float bw = vShape.y * 0.5;
  float outer = clamp(0.5 - (d - bw) / uPx, 0.0, 1.0);
  float inner = clamp(0.5 - (d + bw) / uPx, 0.0, 1.0);
  if (outer <= 0.0) discard;
  vec3 rgb = mix(vStroke.rgb, vFill.rgb, bw > 0.0 ? inner / outer : 1.0);
  float a = outer * vFill.a;
  gl_FragColor = vec4(rgb * a, a) * uColor;
}`;

const EDGE_VERT = `
attribute vec2 aPosition;  // x: 0 at the source, 1 at the target; y: -1..1 across
attribute vec4 aEnds;      // source x, y; target x, y
attribute vec2 aWidth;     // width at the source and at the target
attribute vec4 aColor;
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
  vColor = vec4(aColor.rgb, aColor.a * min(1.0, w / (2.0 * hw)));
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

/** One instanced layer: a quad drawn once per item, with `floats` per-item values. */
class Instanced {
  readonly mesh: Mesh<Geometry, Shader>;
  private buf: Buffer;
  private data: Float32Array;
  private count = 0;
  private shader: Shader;
  readonly floats: number;

  constructor(quad: number[], attrs: [string, number][], vertex: string, fragment: string) {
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
    const geometry = new Geometry({ attributes: attributes as never, indexBuffer: [0, 1, 2, 0, 2, 3], instanceCount: 0 });
    this.shader = new Shader({
      glProgram: GlProgram.from({ vertex, fragment, name: "guess-fast", preferredFragmentPrecision: "highp" }),
      resources: { fastUniforms: { uPx: { value: 1, type: "f32" } } },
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
}

export const NODE_FLOATS = 14;
export const EDGE_FLOATS = 10;

export function nodeLayer() {
  return new Instanced([-1, -1, 1, -1, 1, 1, -1, 1],
    [["aBox", 4], ["aFill", 4], ["aStroke", 4], ["aShape", 2]], NODE_VERT, NODE_FRAG);
}

export function edgeLayer() {
  return new Instanced([0, -1, 1, -1, 1, 1, 0, 1],
    [["aEnds", 4], ["aWidth", 2], ["aColor", 4]], EDGE_VERT, EDGE_FRAG);
}

export type FastLayer = ReturnType<typeof nodeLayer>;

/** Node kinds the shader draws: 0 box, 1 ellipse, 2 rounded box; -1 = not drawable here. */
export function fastShape(s: number): number {
  if (s === 2 || s === 5 || s === 9) return 1;
  if (s === 3 || s === 6 || s === 10) return 2;
  if ((s >= 11 && s <= 14) || (s >= 103 && s <= 164)) return -1;   // polygons
  return 0;
}

/** Write an 0xRRGGBB colour and alpha as four floats at k. */
export function putColor(out: Float32Array, k: number, c: number, a: number) {
  out[k] = ((c >> 16) & 255) / 255;
  out[k + 1] = ((c >> 8) & 255) / 255;
  out[k + 2] = (c & 255) / 255;
  out[k + 3] = a;
}
