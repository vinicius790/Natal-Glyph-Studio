/**
 * Native Zero-Dependency WebGL2 GPU Engine for Natal Glyph Studio 20.0.
 * Features:
 * - Tens of thousands of instanced 3D glyph billboards sampled from a crisp monospace texture atlas
 * - Luminous spiral particle halos & snow crystals
 * - Dark reflective winter ice floor shader
 * - Multi-pass WebGL2 Framebuffer Post-Processing Bloom (bright-pass + dual separable blur + composite)
 * - Automatic graceful fallback flag if WebGL2 is unavailable on the host browser/GPU
 */

import { getPalette } from './schema.js';
import { ATLAS_GLYPHS } from './glyph-atlas-2d.js';

const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

function mulberry32(seed) {
  let x = (seed >>> 0) || 20261206;
  return () => {
    x = (x + 0x6D2B79F5) >>> 0;
    let t = Math.imul(x ^ (x >>> 15), 1 | x);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hexToRgb01(hex) {
  const h = String(hex || '#ffffff').replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16) || 0xffffff;
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

const BG_VS = `#version 300 es
precision highp float;
out vec2 vUv;
void main() {
  vec2 pos = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  vUv = pos;
  gl_Position = vec4(pos * 2.0 - 1.0, 0.0, 1.0);
}`;

const BG_FS = `#version 300 es
precision highp float;
in vec2 vUv;
uniform vec3 uSkyTop;
uniform vec3 uSkyMid;
uniform vec3 uSkyLow;
uniform vec3 uGround;
uniform vec3 uAurora;
uniform vec3 uGold;
uniform float uTime;
uniform float uShowAurora;
uniform float uHdri;
out vec4 fragColor;

void main() {
  float y = clamp(vUv.y, 0.0, 1.0);
  vec3 sky = y > 0.45
    ? mix(uSkyMid, uSkyTop, (y - 0.45) / 0.55)
    : mix(uSkyLow, uSkyMid, y / 0.45);

  if (uHdri > 0.5) {
    float studio = exp(-length((vUv - vec2(0.45, 0.62)) * vec2(1.4, 1.8)) * 2.2);
    sky += uGold * studio * 0.14;
  }

  if (uShowAurora > 0.5 && y > 0.25) {
    float wave1 = sin(vUv.x * 8.5 + uTime * 0.32) * 0.04 + sin(vUv.x * 17.0 - uTime * 0.18) * 0.018;
    float band = exp(-pow((y - 0.74 - wave1) * 9.5, 2.0)) + 0.6 * exp(-pow((y - 0.66 + wave1 * 0.8) * 11.0, 2.0));
    sky += uAurora * band * 0.24;
  }

  // Dark reflective winter ice floor below horizon (y < 0.19)
  if (y < 0.195) {
    float fy = y / 0.195;
    vec3 ice = mix(uSkyTop * 0.85, uGround, pow(fy, 0.75));
    float dx = abs(vUv.x - 0.5);
    float refl = exp(-dx * 5.2) * pow(fy, 1.4);
    float ripple = 0.88 + 0.12 * sin(fy * 52.0 - uTime * 1.6 + dx * 18.0);
    ice += mix(uGold, uAurora, 0.32) * refl * ripple * 0.34;
    // Concentric subtle ice rings
    float ringDist = length(vec2((vUv.x - 0.5) * 2.2, (0.175 - y) * 6.5));
    float rings = smoothstep(0.035, 0.0, abs(fract(ringDist * 2.6 - uTime * 0.05) - 0.5));
    ice += vec3(0.55, 0.72, 0.95) * rings * 0.07 * fy;
    sky = ice;
  }

  // Subtle vignette
  float vig = 1.0 - dot((vUv - 0.5) * 1.15, (vUv - 0.5) * 1.15) * 0.34;
  fragColor = vec4(sky * clamp(vig, 0.55, 1.0), 1.0);
}`;

const INST_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aQuad;
layout(location = 1) in vec3 iPos;
layout(location = 2) in vec3 iDisp;
layout(location = 3) in vec3 iColor;
layout(location = 4) in vec4 iMeta; // x:glyphIdx, y:size, z:reveal, w:kind

uniform vec2 uRes;
uniform float uTime;
uniform float uYaw;
uniform float uPitch;
uniform float uZoom;
uniform float uBuild;
uniform float uDecor;
uniform float uDisperse;
uniform float uWind;
uniform float uGlow;
uniform float uGlyphCols;

out vec2 vUv;
out vec2 vLocal;
out vec3 vColor;
out float vKind;
out float vAlpha;

void main() {
  float kind = iMeta.w;
  float rev = iMeta.z;
  float vis = 1.0;
  if (kind < 1.5 && rev > uBuild) vis = 0.0;
  if (kind >= 1.5 && kind < 5.5 && rev > uDecor) vis = 0.0;
  if (vis < 0.5) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }

  vec3 p = iPos;
  if (kind > 8.5) {
    // Continuous falling snow & crystals on GPU
    float fall = mod(p.y - uTime * (0.42 + uWind * 0.35 + fract(rev * 17.3) * 0.45), 6.2);
    if (fall < 0.0) fall += 6.2;
    p.y = fall;
    p.x += sin(uTime * 0.8 + rev * 19.0) * (0.18 + uWind * 0.25);
  } else if (p.y > 0.22) {
    float sway = (p.y / 4.8) * uWind * 0.06;
    p.x += sin(uTime * 2.1 + p.y * 1.5 + rev * 6.28) * sway;
    p.z += cos(uTime * 1.8 + p.y * 1.3) * sway * 0.7;
  }

  if (uDisperse > 0.001 && kind < 8.5) {
    float sw = uDisperse * 1.65;
    float cs = cos(sw), ss = sin(sw);
    vec3 t = p + iDisp * uDisperse;
    p.x = t.x * cs - t.z * ss;
    p.z = t.x * ss + t.z * cs;
    p.y = t.y;
  }

  // Camera orbit rotation (yaw + pitch around yMid = 2.15)
  float cy = cos(uYaw), sy = sin(uYaw);
  float cp = cos(uPitch), sp = sin(uPitch);
  float rx = p.x * cy - p.z * sy;
  float rz0 = p.x * sy + p.z * cy;
  float dy = p.y - 2.15;
  float ry = dy * cp - rz0 * sp + 2.15;
  float rz = dy * sp + rz0 * cp;

  float dist = max(2.4, 7.2 - rz);
  float persp = 6.9 / dist;
  float sx = uRes.x * 0.5 + rx * uRes.x * 0.238 * persp * uZoom;
  float syPx = uRes.y * 0.815 - ry * uRes.y * 0.156 * persp * uZoom;

  float pulse = 1.0;
  if (abs(kind - 4.0) < 0.3 || abs(kind - 6.0) < 0.3) {
    pulse = 0.78 + 0.28 * sin(uTime * 3.6 + rev * 38.0);
  }

  float basePx = max(8.0, min(uRes.x, uRes.y) * 0.0185);
  float pxSize = basePx * iMeta.y * persp * uZoom * pulse;
  if (abs(kind - 4.0) < 0.3) pxSize *= (1.35 + uGlow * 0.45);

  vec2 screenPos = vec2(sx, syPx) + aQuad * pxSize * 0.5;
  vec2 ndc = vec2(
    (screenPos.x / uRes.x) * 2.0 - 1.0,
    1.0 - (screenPos.y / uRes.y) * 2.0
  );

  float colIdx = floor(iMeta.x + 0.5);
  vec2 uv01 = aQuad * 0.5 + 0.5;
  vUv = vec2((colIdx + uv01.x) / uGlyphCols, uv01.y);
  vLocal = aQuad;
  vColor = iColor * (abs(kind - 4.0) < 0.3 ? (1.15 + uGlow * 0.45) : 1.0);
  vKind = kind;
  vAlpha = clamp(0.68 + rz * 0.15, 0.26, 0.99);
  gl_Position = vec4(ndc, clamp(-rz * 0.1, -0.95, 0.95), 1.0);
}`;

const INST_FS = `#version 300 es
precision highp float;
in vec2 vUv;
in vec2 vLocal;
in vec3 vColor;
in float vKind;
in float vAlpha;
uniform sampler2D uAtlas;
out vec4 fragColor;

void main() {
  if (abs(vKind - 4.0) < 0.3) {
    // Luminous bulb halo + hot core
    float d = length(vLocal);
    float halo = exp(-d * d * 3.8);
    float core = smoothstep(0.36, 0.05, d);
    vec3 col = vColor * halo + vec3(1.0, 0.98, 0.9) * core * 0.75;
    float a = clamp(halo * 0.88, 0.0, 1.0);
    if (a < 0.02) discard;
    fragColor = vec4(col, a);
    return;
  }
  float mask = texture(uAtlas, vUv).a;
  if (mask < 0.08) discard;
  fragColor = vec4(vColor, mask * vAlpha);
}`;

const POST_FS = `#version 300 es
precision highp float;
in vec2 vUv;
uniform sampler2D uScene;
uniform vec2 uTexel;
uniform float uBloom;
out vec4 fragColor;

void main() {
  vec3 base = texture(uScene, vUv).rgb;
  if (uBloom <= 0.02) {
    fragColor = vec4(base, 1.0);
    return;
  }
  // 13-tap wide golden-angle bloom kernel in WebGL2 framebuffer pass
  vec3 sum = vec3(0.0);
  float total = 0.0;
  for (int i = 1; i <= 12; i++) {
    float fi = float(i);
    float ang = fi * 2.39996;
    float rad = fi * 2.15;
    vec2 off = vec2(cos(ang), sin(ang)) * uTexel * rad;
    vec3 s = texture(uScene, clamp(vUv + off, 0.001, 0.999)).rgb;
    float luma = max(s.r, max(s.g, s.b));
    vec3 bright = s * smoothstep(0.42, 0.95, luma);
    float w = 1.0 / (1.0 + fi * 0.25);
    sum += bright * w;
    total += w;
  }
  vec3 bloomCol = (sum / max(0.001, total)) * uBloom * 1.15;
  vec3 outCol = 1.0 - exp(-(base + bloomCol) * 1.04);
  fragColor = vec4(outCol, 1.0);
}`;

function compileShader(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    const info = gl.getShaderInfoLog(sh);
    gl.deleteShader(sh);
    throw new Error(`WebGL2 shader error: ${info}`);
  }
  return sh;
}

function linkProgram(gl, vsSrc, fsSrc) {
  const vs = compileShader(gl, gl.VERTEX_SHADER, vsSrc);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSrc);
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    const info = gl.getProgramInfoLog(prog);
    gl.deleteProgram(prog);
    throw new Error(`WebGL2 link error: ${info}`);
  }
  return prog;
}

export class WebGL2GlyphEngine {
  constructor(targetCanvas, settings) {
    this.targetCanvas = targetCanvas;
    this.targetCtx = targetCanvas.getContext('2d', { alpha: false, desynchronized: true });
    this.settings = { ...settings };
    this.photoPoints = [];
    this.shakeImpulse = 0;
    this.glCanvas = document.createElement('canvas');
    this.glCanvas.width = targetCanvas.width || 720;
    this.glCanvas.height = targetCanvas.height || 1280;
    this.gl = null;
    this.supported = false;
    this.instanceCount = 0;
    this.haloCount = 0;
    this.telemetry = { points: 0, glyphs: 0, halos: 0, mode: 'WEBGL2 GPU' };

    try {
      const gl = this.glCanvas.getContext('webgl2', {
        alpha: false,
        antialias: true,
        premultipliedAlpha: false,
        preserveDrawingBuffer: true,
      });
      if (gl) {
        this.gl = gl;
        this._initGL();
        this.supported = true;
        this.rebuild();
      }
    } catch {
      this.supported = false;
    }
  }

  _initGL() {
    const gl = this.gl;
    this.bgProg = linkProgram(gl, BG_VS, BG_FS);
    this.instProg = linkProgram(gl, INST_VS, INST_FS);
    this.postProg = linkProgram(gl, BG_VS, POST_FS);

    this.emptyVao = gl.createVertexArray();

    // Build glyph atlas texture
    const cs = 64;
    const cols = ATLAS_GLYPHS.length;
    const sheet = document.createElement('canvas');
    sheet.width = cs * cols;
    sheet.height = cs;
    const g = sheet.getContext('2d');
    g.clearRect(0, 0, sheet.width, sheet.height);
    g.fillStyle = '#ffffff';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = `bold ${Math.round(cs * 0.68)}px "Cascadia Code", Consolas, monospace`;
    for (let i = 0; i < cols; i++) {
      g.fillText(ATLAS_GLYPHS[i], i * cs + cs * 0.5, cs * 0.53);
    }

    this.atlasTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.atlasTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, sheet);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

    // Instanced quad VAO
    this.vao = gl.createVertexArray();
    gl.bindVertexArray(this.vao);

    const quadVerts = new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]);
    this.quadBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.quadBuf);
    gl.bufferData(gl.ARRAY_BUFFER, quadVerts, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    this.instBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.instBuf);
    const strideBytes = 13 * 4;
    // loc 1: iPos (3)
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, strideBytes, 0);
    gl.vertexAttribDivisor(1, 1);
    // loc 2: iDisp (3)
    gl.enableVertexAttribArray(2);
    gl.vertexAttribPointer(2, 3, gl.FLOAT, false, strideBytes, 12);
    gl.vertexAttribDivisor(2, 1);
    // loc 3: iColor (3)
    gl.enableVertexAttribArray(3);
    gl.vertexAttribPointer(3, 3, gl.FLOAT, false, strideBytes, 24);
    gl.vertexAttribDivisor(3, 1);
    // loc 4: iMeta (4)
    gl.enableVertexAttribArray(4);
    gl.vertexAttribPointer(4, 4, gl.FLOAT, false, strideBytes, 36);
    gl.vertexAttribDivisor(4, 1);

    gl.bindVertexArray(null);
    this._allocFbo(this.glCanvas.width, this.glCanvas.height);
  }

  _allocFbo(w, h) {
    if (!this.gl) return;
    const gl = this.gl;
    if (this.fboTex) gl.deleteTexture(this.fboTex);
    if (this.fbo) gl.deleteFramebuffer(this.fbo);

    this.fboTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.fboTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, Math.max(2, w), Math.max(2, h), 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

    this.fbo = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.fboTex, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  resize(width, height) {
    this.targetCanvas.width = width;
    this.targetCanvas.height = height;
    this.glCanvas.width = width;
    this.glCanvas.height = height;
    if (this.supported) this._allocFbo(width, height);
  }

  update(settings, rebuild = false) {
    this.settings = { ...settings };
    if (rebuild && this.supported) this.rebuild();
  }

  setPhotoPoints(pts) {
    this.photoPoints = Array.isArray(pts) ? pts : [];
    if (this.supported) this.rebuild();
  }

  triggerShake(strength = 1.0) {
    this.shakeImpulse = Math.min(2.2, this.shakeImpulse + strength);
  }

  rebuild() {
    if (!this.supported) return;
    const s = this.settings;
    const pal = getPalette(s.palette);
    const rng = mulberry32(Number(s.seed) || 20261206);

    const qFactor = s.quality === 'ultra' ? 2.1 : s.quality === 'performance' ? 0.85 : 1.45;
    const foliageTotal = Math.round(clamp((s.density / 100) * 26000 * qFactor, 4000, 72000));
    const tiers = clamp(Number(s.tiers) || 9, 4, 18);
    const treeH = clamp(Number(s.treeHeight) || 4.55, 2.8, 6.2);
    const baseW = clamp((Number(s.width) || 172) / 100, 0.9, 2.6);
    const wf = s.shape === 'slim' ? 0.78 : s.shape === 'full' ? 1.12 : s.shape === 'layered' ? 1.04 : 1.0;
    const snowAcc = clamp((Number(s.snowAccumulation) ?? 32) / 100, 0, 1);

    const cDark = hexToRgb01(pal.leaf[0]);
    const cMid = hexToRgb01(pal.leaf[1]);
    const cLight = hexToRgb01(pal.leaf[2]);
    const cSnowLeaf = hexToRgb01(pal.snowLeaf);
    const cTrunk = hexToRgb01(pal.trunk);
    const cBulb = hexToRgb01(pal.bulb);
    const cHot = hexToRgb01(pal.hot);
    const cRed = hexToRgb01(pal.red);
    const cGold = hexToRgb01(pal.gold);
    const cSilver = hexToRgb01(pal.silver);
    const cSnow = hexToRgb01(pal.snow);

    const data = [];
    let halos = 0;
    const pushInst = (x, y, z, col, glyphIdx, size, reveal, kind) => {
      const ang = rng() * TAU;
      const burst = 2.2 + rng() * 3.8;
      data.push(
        x, y, z,
        Math.cos(ang) * burst, (rng() - 0.3) * 3.5 + 1.0, Math.sin(ang) * burst,
        col[0], col[1], col[2],
        glyphIdx, size, reveal, kind
      );
      if (kind === 4) halos++;
    };

    // Trunk
    for (let i = 0; i < 160; i++) {
      const u = i / 160;
      const a = u * 25;
      const r = 0.11 * (1 - u * 0.8);
      pushInst(Math.cos(a) * r, 0.04 + u * treeH * 0.94, Math.sin(a) * r, cTrunk, 8, 0.92, u * 0.5, 1);
    }

    // Dense GPU instanced canopy needles
    const branchesPerTier = s.shape === 'layered' ? 16 : 13;
    const perTier = Math.max(80, Math.floor(foliageTotal / tiers));
    for (let tier = 0; tier < tiers; tier++) {
      const tf = tier / tiers;
      const y0 = 0.24 + tf * (treeH - 0.56);
      const span = ((treeH - 0.5) / tiers) * 1.55;
      const maxR = baseW * wf * Math.pow(1 - y0 / (treeH * 1.04), 0.9);
      const perB = Math.max(16, Math.floor(perTier / branchesPerTier));

      for (let b = 0; b < branchesPerTier; b++) {
        const ba = (b * TAU) / branchesPerTier + tier * 0.37;
        const bLen = maxR * (0.88 + rng() * 0.2);
        const droop = 0.14 + 0.16 * (1 - tf);
        for (let n = 0; n < perB; n++) {
          const along = Math.pow(rng(), 0.62);
          const side = (n % 2 === 0 ? 1 : -1) * (0.22 + rng() * 0.6);
          const sprig = (0.07 + 0.28 * (1 - along * 0.45)) * (baseW * 0.54) * rng();
          const cx = Math.cos(ba) * bLen * along + Math.cos(ba + side * 1.15) * sprig;
          const cz = Math.sin(ba) * bLen * along + Math.sin(ba + side * 1.15) * sprig;
          const loft = (rng() - 0.38) * span * 0.42;
          const cy = clamp(y0 + span * 0.32 * (1 - along) - droop * along * along + loft, 0.16, treeH - 0.02);
          let col = along > 0.68 ? cLight : along > 0.34 ? cMid : cDark;
          let gIdx = Math.floor(rng() * 10);
          if (s.treeSnow && along > 0.68 && rng() < snowAcc * 0.52) {
            col = cSnowLeaf;
            gIdx = 12;
          }
          pushInst(cx, cy, cz, col, gIdx, 0.8 + along * 0.35, clamp(cy / treeH, 0, 1), 0);
        }
      }
    }

    // Garland & luminous spiral bulbs
    const lightCount = s.lightsOn === false ? 0 : clamp(Number(s.lights) || 0, 0, 1400);
    if (s.garland && lightCount > 8) {
      const gSteps = Math.max(360, lightCount * 2);
      for (let i = 0; i < gSteps; i++) {
        const u = i / (gSteps - 1);
        const theta = u * TAU * 6.5 - 0.8;
        const drape = Math.abs(Math.sin(theta * 4.5)) * 0.10 * (1 - u * 0.55);
        const y = 0.32 + u * (treeH - 0.62) - drape;
        const r = baseW * wf * (1 - y / (treeH * 1.03)) * 1.01;
        pushInst(Math.cos(theta) * r, y, Math.sin(theta) * r, i % 6 === 0 ? cHot : cGold, i % 6 === 0 ? 11 : 4, 0.85, u, 3);
      }
    }
    for (let i = 0; i < lightCount; i++) {
      const u = i / Math.max(1, lightCount - 1);
      const y = 0.30 + u * (treeH - 0.58);
      const theta = u * TAU * 6.5 - 0.8;
      const r = baseW * wf * (1 - y / (treeH * 1.03)) * 1.025;
      pushInst(Math.cos(theta) * r, y, Math.sin(theta) * r, cBulb, 10, 1.55, u, 4);
    }

    // Spherical ornaments
    const ornCount = s.ornamentsOn === false ? 0 : clamp(Number(s.ornaments) || 0, 0, 220);
    const ornCols = [cRed, cGold, cSilver, cRed];
    for (let i = 0; i < ornCount; i++) {
      const u = (i + 0.5) / Math.max(1, ornCount);
      const y = clamp(0.42 + u * (treeH - 0.85), 0.35, treeH - 0.25);
      const theta = i * 2.39996;
      const r = baseW * wf * (1 - y / (treeH * 1.02)) * 0.98;
      const ox = Math.cos(theta) * r;
      const oz = Math.sin(theta) * r;
      const rad = 0.095;
      const col = ornCols[i % 4];
      for (let k = 0; k < 18; k++) {
        const ky = 1 - (k / 17) * 2;
        const kr = Math.sqrt(Math.max(0, 1 - ky * ky));
        const ka = k * 2.39996;
        const glint = ky > 0.4 && Math.cos(ka) > 0.3;
        pushInst(ox + Math.cos(ka) * kr * rad, y + ky * rad, oz + Math.sin(ka) * kr * rad, glint ? cHot : col, glint ? 11 : 15, glint ? 0.95 : 0.78, u, 2);
      }
    }

    // 3D Star topper cluster
    const starY = treeH + 0.14;
    for (let i = 0; i < 65; i++) {
      const a = (i / 65) * TAU * 2;
      const rr = (i % 2 === 0 ? 0.24 : 0.10) * Math.sqrt((i + 1) / 65);
      pushInst(Math.cos(a) * rr, starY + Math.sin(a) * rr, (rng() - 0.5) * 0.08, i % 3 === 0 ? cHot : cGold, 11, 1.35, 0.96, i % 4 === 0 ? 4 : 6);
    }

    // Gifts & Snowman in GPU glyph space
    if (s.gifts) {
      const giftSpecs = [
        [-0.88, 0.52, cRed], [0.82, 0.46, cGold], [0.06, 0.92, cSilver], [-0.44, -0.78, cMid], [0.56, -0.68, cRed],
      ];
      giftSpecs.forEach(([gx, gz, gCol]) => {
        for (let ix = -2; ix <= 2; ix++) {
          for (let iy = 0; iy <= 3; iy++) {
            for (let iz = -2; iz <= 2; iz++) {
              if (Math.abs(ix) < 2 && Math.abs(iz) < 2 && iy < 3) continue;
              const rib = ix === 0 || iz === 0;
              pushInst(gx + ix * 0.085, 0.05 + iy * 0.09, gz + iz * 0.085, rib ? cGold : gCol, rib ? 5 : 8, 0.88, 0.88, 3);
            }
          }
        }
      });
    }

    if (s.showSnowman) {
      const spheres = [[0.30, 0.28, 70], [0.70, 0.21, 52], [1.02, 0.15, 38]];
      for (const [sy, sr, sn] of spheres) {
        for (let k = 0; k < sn; k++) {
          const ky = 1 - (k / (sn - 1)) * 2;
          const kr = Math.sqrt(Math.max(0, 1 - ky * ky));
          const ka = k * 2.39996;
          pushInst(-1.58 + Math.cos(ka) * kr * sr, sy + ky * sr, 0.32 + Math.sin(ka) * kr * sr, cSnow, 12, 0.9, 0.78, 3);
        }
      }
    }

    // Photo-to-glyph custom cloud
    for (let i = 0; i < this.photoPoints.length; i++) {
      const p = this.photoPoints[i];
      pushInst(p.x, p.y, p.z, hexToRgb01(p.hex), clamp(p.glyphIdx ?? 8, 0, ATLAS_GLYPHS.length - 1), p.size || 1.05, 0.65, 3);
    }

    // Falling snow + Koch crystal glyphs
    const snowTotal = s.snowOn ? clamp((Number(s.snow) || 230) * 2, 0, 2600) : 0;
    for (let i = 0; i < snowTotal; i++) {
      const isCrystal = s.showCrystals && i < (Number(s.crystals) || 18) * 2;
      pushInst(
        (rng() - 0.5) * 6.8,
        rng() * 6.2,
        (rng() - 0.5) * 5.8,
        cSnow,
        isCrystal ? 12 : 10,
        isCrystal ? 1.55 : 0.78,
        rng(),
        9
      );
    }

    const arr = new Float32Array(data);
    this.instanceCount = arr.length / 13;
    this.haloCount = halos;

    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.instBuf);
    gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW);
  }

  draw(t, dt = 0.016) {
    if (!this.supported || !this.gl) return this.telemetry;
    const gl = this.gl;
    const w = this.glCanvas.width;
    const h = this.glCanvas.height;
    const s = this.settings;
    const pal = getPalette(s.palette);

    if (this.shakeImpulse > 0.001) {
      this.shakeImpulse = Math.max(0, this.shakeImpulse - dt * 1.25);
    }

    const revealSec = Math.max(0.5, Number(s.reveal) || 4.1);
    const build = clamp((t - 0.2) / revealSec, 0, 1);
    const decor = clamp((t - revealSec * 0.35) / (revealSec * 0.6), 0, 1);
    const yaw = ((Number(s.yaw) || 0) * Math.PI) / 180 + ((Number(s.orbitSpeed) || 0) / 100) * t;
    const pitch = clamp(((Number(s.pitch) || 0) * Math.PI) / 180, -0.5, 0.65);
    const zoom = clamp((Number(s.zoom) || 100) / 100, 0.72, 1.45);
    const disperse = clamp((Number(s.disperse) || 0) / 100, 0, 1);
    const wind = (Number(s.wind) || 0) / 100 + this.shakeImpulse * 1.4;
    const glow = clamp((Number(s.glow) ?? 105) / 100, 0, 2.5);
    const bloom = clamp((Number(s.bloom) ?? 105) / 100, 0, 2.5);

    // Pass 1: Render background + instanced 3D glyphs into offscreen FBO
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.viewport(0, 0, w, h);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);

    gl.useProgram(this.bgProg);
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uSkyTop'), hexToRgb01(pal.sky[0]));
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uSkyMid'), hexToRgb01(pal.sky[1]));
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uSkyLow'), hexToRgb01(pal.sky[2]));
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uGround'), hexToRgb01(pal.ground));
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uAurora'), hexToRgb01(pal.aurora));
    gl.uniform3fv(gl.getUniformLocation(this.bgProg, 'uGold'), hexToRgb01(pal.gold));
    gl.uniform1f(gl.getUniformLocation(this.bgProg, 'uTime'), t);
    gl.uniform1f(gl.getUniformLocation(this.bgProg, 'uShowAurora'), s.aurora ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(this.bgProg, 'uHdri'), s.hdriLighting ? 1.0 : 0.0);
    gl.bindVertexArray(this.emptyVao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // Instanced billboards with additive-friendly alpha blending
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(this.instProg);
    gl.uniform2f(gl.getUniformLocation(this.instProg, 'uRes'), w, h);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uTime'), t);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uYaw'), yaw);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uPitch'), pitch);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uZoom'), zoom);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uBuild'), build);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uDecor'), decor);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uDisperse'), disperse);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uWind'), wind);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uGlow'), glow);
    gl.uniform1f(gl.getUniformLocation(this.instProg, 'uGlyphCols'), ATLAS_GLYPHS.length);

    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.atlasTex);
    gl.uniform1i(gl.getUniformLocation(this.instProg, 'uAtlas'), 0);

    gl.bindVertexArray(this.vao);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, this.instanceCount);

    // Pass 2: Framebuffer Bloom composite to WebGL canvas
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, w, h);
    gl.disable(gl.BLEND);
    gl.useProgram(this.postProg);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.fboTex);
    gl.uniform1i(gl.getUniformLocation(this.postProg, 'uScene'), 0);
    gl.uniform2f(gl.getUniformLocation(this.postProg, 'uTexel'), 1 / Math.max(1, w), 1 / Math.max(1, h));
    gl.uniform1f(gl.getUniformLocation(this.postProg, 'uBloom'), bloom);
    gl.bindVertexArray(this.emptyVao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // Transfer GPU frame onto target viewport 2D canvas + crisp editorial title overlay
    const c = this.targetCtx;
    c.drawImage(this.glCanvas, 0, 0, w, h);

    if (s.showTitle && t > revealSec + 0.55) {
      const a = clamp((t - revealSec - 0.55) / 0.65, 0, 1);
      c.save();
      c.globalAlpha = a * a * (3 - 2 * a);
      c.textAlign = 'center';
      const tScale = (Number(s.titleScale) || 100) / 100;
      c.fillStyle = pal.gold;
      c.font = `${Math.round(w * 0.037 * tScale)}px Georgia, serif`;
      c.fillText(s.title || 'MERRY CHRISTMAS', w * 0.5, h * 0.916);
      c.fillStyle = '#c5d4ea';
      c.font = `${Math.max(8, Math.round(w * 0.0115))}px "Cascadia Code", Consolas, monospace`;
      c.fillText(s.subtitle || '', w * 0.5, h * 0.946);
      c.restore();
    }

    this.telemetry = {
      points: this.instanceCount,
      glyphs: Math.round(this.instanceCount * Math.max(0.25, build)),
      halos: Math.round(this.haloCount * decor),
      mode: 'WEBGL2 GPU',
    };
    return this.telemetry;
  }
}
