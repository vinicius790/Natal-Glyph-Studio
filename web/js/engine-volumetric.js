/**
 * Volumetric 3D Canvas Engine for Natal Glyph Studio 20.0.
 * Uses packed Float32Array geometry + fast typed-index Z-sorting + pre-rasterized GlyphAtlas2D:
 * - Botanical 3D pine architecture (spine, primary branches, sprigs & glyph needles)
 * - Spherical micro-glyph ornaments with specular glint
 * - Catenary garland with drape & luminous sparks
 * - 10-facet 3D star topper
 * - Rotated 3D wrapped gifts under canopy
 * - Recursive Koch fractal snow crystals (showCrystals)
 * - 3D glyph snowman (showSnowman)
 * - Continuous 3D orbit (orbitSpeed, yaw, pitch), Disperse/Assemble & Snowglobe Shake impulse
 * - Photo-to-Glyph custom 3D medallion / point cloud injection
 */

import { getPalette } from './schema.js';
import { GlyphAtlas2D, ATLAS_GLYPHS } from './glyph-atlas-2d.js';

const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = v => {
  const x = clamp(v, 0, 1);
  return x * x * (3 - 2 * x);
};

function mulberry32(seed) {
  let x = (seed >>> 0) || 20261206;
  return () => {
    x = (x + 0x6D2B79F5) >>> 0;
    let t = Math.imul(x ^ (x >>> 15), 1 | x);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Point stride in Float32Array:
// 0:x, 1:y, 2:z, 3:dx(disperse), 4:dy, 5:dz, 6:glyphIdx, 7:colorRow, 8:size, 9:kind, 10:revealOrder, 11:phase
// kind: 0=needle, 1=spine/sprig, 2=ornament-micro, 3=ornament-core, 4=bulb, 5=garland, 6=star, 7=gift, 8=snowman, 9=photo
const STRIDE = 12;

export class VolumetricEngine {
  constructor(canvas, settings) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: false, desynchronized: true });
    this.atlas = new GlyphAtlas2D();
    this.settings = { ...settings };
    this.photoPoints = [];
    this.shakeImpulse = 0;
    this.shakeTime = -10;
    this.points = new Float32Array(0);
    this.pointCount = 0;
    this.projX = new Float32Array(0);
    this.projY = new Float32Array(0);
    this.projZ = new Float32Array(0);
    this.projS = new Float32Array(0);
    this.order = new Int32Array(0);
    this.snow = [];
    this.stars = [];
    this.forest = [];
    this.crystals = [];
    this.gifts3D = [];
    this.starFacets = [];
    this.bloomCanvas = document.createElement('canvas');
    this.bloomCtx = this.bloomCanvas.getContext('2d');
    this.telemetry = { points: 0, glyphs: 0, halos: 0, mode: 'VOLUMETRIC 3D' };
    this.rebuild();
  }

  resize(width, height) {
    this.canvas.width = width;
    this.canvas.height = height;
    this.bloomCanvas.width = Math.max(64, Math.round(width * 0.25));
    this.bloomCanvas.height = Math.max(64, Math.round(height * 0.25));
  }

  update(settings, rebuild = false) {
    this.settings = { ...settings };
    if (rebuild) this.rebuild();
  }

  setPhotoPoints(pts) {
    this.photoPoints = Array.isArray(pts) ? pts : [];
    this.rebuild();
  }

  triggerShake(strength = 1.0) {
    this.shakeImpulse = Math.min(2.2, this.shakeImpulse + strength);
  }

  _buildKochPolygon(radius, depth = 2) {
    let pts = [];
    for (let i = 0; i < 3; i++) {
      const a = -Math.PI / 2 + (i * TAU) / 3;
      pts.push([Math.cos(a) * radius, Math.sin(a) * radius]);
    }
    for (let d = 0; d < depth; d++) {
      const next = [];
      for (let i = 0; i < pts.length; i++) {
        const p1 = pts[i];
        const p2 = pts[(i + 1) % pts.length];
        const dx = (p2[0] - p1[0]) / 3;
        const dy = (p2[1] - p1[1]) / 3;
        const a = [p1[0] + dx, p1[1] + dy];
        const c = [p1[0] + 2 * dx, p1[1] + 2 * dy];
        const cos60 = 0.5;
        const sin60 = -Math.sqrt(3) / 2;
        const b = [
          a[0] + dx * cos60 - dy * sin60,
          a[1] + dx * sin60 + dy * cos60,
        ];
        next.push(p1, a, b, c);
      }
      pts = next;
    }
    return pts;
  }

  rebuild() {
    const s = this.settings;
    const pal = getPalette(s.palette);
    const rng = mulberry32(Number(s.seed) || 20261206);

    // Build color swatch table for the GlyphAtlas2D
    const swatches = [
      pal.leaf[0],    // 0 dark foliage
      pal.leaf[1],    // 1 mid foliage
      pal.leaf[2],    // 2 bright foliage
      pal.snowLeaf,   // 3 snow needle
      pal.trunk,      // 4 wood spine/branch
      pal.bulb,       // 5 warm bulb
      pal.hot,        // 6 bulb core / glint
      pal.red,        // 7 red ornament/gift
      pal.gold,       // 8 gold ornament/star/garland
      pal.silver,     // 9 silver ornament/snowman
      pal.snow,       // 10 pure snow/crystal
      pal.aurora,     // 11 crystal accent
    ];

    // Extra custom photo swatches (capped to 16 quantized colors for atlas speed)
    const photoColorMap = new Map();
    for (const p of this.photoPoints) {
      if (p.hex && !photoColorMap.has(p.hex) && swatches.length < 28) {
        photoColorMap.set(p.hex, swatches.length);
        swatches.push(p.hex);
      }
    }
    this.atlas.ensurePalette(s.palette, swatches);

    const qFactor = s.quality === 'ultra' ? 1.15 : s.quality === 'performance' ? 0.48 : 0.78;
    const targetFoliage = Math.round(clamp((s.density / 100) * 16800 * qFactor, 1800, 36000));
    const tiers = clamp(Number(s.tiers) || 9, 4, 18);
    const treeH = clamp(Number(s.treeHeight) || 4.55, 2.8, 6.2);
    const baseW = clamp((Number(s.width) || 172) / 100, 0.9, 2.6);
    const wf = s.shape === 'slim' ? 0.78 : s.shape === 'full' ? 1.12 : s.shape === 'layered' ? 1.04 : 1.0;
    const snowAcc = clamp((Number(s.snowAccumulation) ?? 32) / 100, 0, 1);

    const list = [];
    const pushPt = (x, y, z, glyphIdx, colorRow, size, kind, revealOrder, phase) => {
      const ang = rng() * TAU;
      const elev = (rng() - 0.32) * 2.4;
      const burst = 2.1 + rng() * 3.4;
      const dx = Math.cos(ang) * burst;
      const dy = elev * 1.9 + 1.1;
      const dz = Math.sin(ang) * burst;
      list.push(x, y, z, dx, dy, dz, glyphIdx, colorRow, size, kind, revealOrder, phase);
    };

    // 1. Trunk spine in 3D
    const spineSteps = 76;
    for (let i = 0; i < spineSteps; i++) {
      const u = i / spineSteps;
      const y = 0.04 + u * (treeH * 0.94);
      const rad = 0.11 * (1 - u * 0.82);
      for (let k = 0; k < 3; k++) {
        const a = u * 19 + (k * TAU) / 3;
        pushPt(Math.cos(a) * rad, y, Math.sin(a) * rad, 8, 4, 0.92, 1, u * 0.55, a);
      }
    }

    // 2. Botanical tiers: branches, lateral sprigs, and volumetric glyph needles
    const needlesPerTier = Math.max(40, Math.floor(targetFoliage / tiers));
    const branchesPerTier = s.shape === 'layered' ? 15 : 12;

    for (let tier = 0; tier < tiers; tier++) {
      const tierFrac = tier / tiers;
      const y0 = 0.24 + tierFrac * (treeH - 0.58);
      const tierSpan = ((treeH - 0.5) / tiers) * (s.shape === 'layered' ? 1.25 : 1.65);
      const maxR = baseW * wf * Math.pow(1 - y0 / (treeH * 1.04), 0.9) * (1.02 - 0.04 * (tier % 2));
      const perBranch = Math.max(12, Math.floor(needlesPerTier / branchesPerTier));

      for (let b = 0; b < branchesPerTier; b++) {
        const bAngle = (b * TAU) / branchesPerTier + tier * 0.39 + (rng() - 0.5) * 0.14;
        const bLen = maxR * (0.86 + rng() * 0.22);
        const droop = 0.14 + 0.18 * (1 - tierFrac);

        // Structural branch spine
        for (let sStep = 1; sStep <= 7; sStep++) {
          const t = sStep / 7;
          const bx = Math.cos(bAngle) * bLen * t;
          const bz = Math.sin(bAngle) * bLen * t;
          const by = y0 + tierSpan * 0.35 * (1 - t) - droop * t * t;
          pushPt(bx, by, bz, 5, 4, 0.84, 1, clamp(y0 / treeH, 0, 1), bAngle);
        }

        // Lateral sprigs & needles around each branch
        for (let n = 0; n < perBranch; n++) {
          const along = Math.pow(rng(), 0.64);
          const sprigSide = (n % 2 === 0 ? 1 : -1) * (0.25 + rng() * 0.55);
          const sprigLen = (0.08 + 0.28 * (1 - along * 0.45)) * (baseW * 0.55) * rng();
          const cx = Math.cos(bAngle) * bLen * along + Math.cos(bAngle + sprigSide * 1.15) * sprigLen;
          const cz = Math.sin(bAngle) * bLen * along + Math.sin(bAngle + sprigSide * 1.15) * sprigLen;
          const loft = (rng() - 0.38) * tierSpan * 0.42;
          const cy = clamp(y0 + tierSpan * 0.32 * (1 - along) - droop * along * along + loft, 0.16, treeH - 0.03);

          const tipExposure = along * 0.65 + clamp(loft / (tierSpan * 0.45 + 0.01), 0, 0.35);
          let colorRow = tipExposure > 0.66 ? 2 : tipExposure > 0.34 ? 1 : 0;
          let glyphIdx = Math.floor(rng() * 10);
          if (s.treeSnow && (loft > 0.02 || along > 0.72) && rng() < snowAcc * 0.52) {
            colorRow = 3;
            glyphIdx = rng() < 0.35 ? 12 : 4;
          }
          pushPt(cx, cy, cz, glyphIdx, colorRow, 0.85 + tipExposure * 0.38, 0, clamp(cy / treeH, 0, 1), rng() * TAU);
        }
      }
    }

    // 3. Catenary garland with drape & sparks
    const lightCount = s.lightsOn === false ? 0 : clamp(Number(s.lights) || 0, 0, 900);
    if (s.garland && lightCount > 8) {
      const turns = 6.5;
      const gSteps = Math.min(950, Math.max(220, lightCount * 2));
      const scallops = 9;
      for (let i = 0; i < gSteps; i++) {
        const u = i / (gSteps - 1);
        const yBase = 0.32 + u * (treeH - 0.62);
        const theta = u * TAU * turns - 0.8;
        const drape = Math.abs(Math.sin(theta * scallops * 0.5)) * 0.11 * (1 - u * 0.6);
        const y = yBase - drape;
        const r = baseW * wf * (1 - y / (treeH * 1.03)) * 1.01;
        const isSpark = i % 7 === 0;
        pushPt(
          Math.cos(theta) * r,
          y,
          Math.sin(theta) * r,
          isSpark ? 11 : 3,
          isSpark ? 6 : 8,
          isSpark ? 1.05 : 0.78,
          5,
          u,
          theta
        );
      }
    }

    // 4. Spiral warm bulbs
    for (let i = 0; i < lightCount; i++) {
      const u = i / Math.max(1, lightCount - 1);
      const y = 0.30 + u * (treeH - 0.58);
      const theta = u * TAU * 6.5 - 0.8;
      const r = baseW * wf * (1 - y / (treeH * 1.03)) * 1.02;
      pushPt(Math.cos(theta) * r, y, Math.sin(theta) * r, 10, 5, 1.32, 4, u, u * 24);
    }

    // 5. Spherical micro-glyph ornaments with specular glint
    const ornCount = s.ornamentsOn === false ? 0 : clamp(Number(s.ornaments) || 0, 0, 180);
    const ornRows = [7, 8, 9, 7];
    for (let i = 0; i < ornCount; i++) {
      const u = (i + 0.5) / Math.max(1, ornCount);
      const y = clamp(0.42 + u * (treeH - 0.85) + (rng() - 0.5) * 0.22, 0.35, treeH - 0.25);
      const theta = i * 2.39996 + (rng() - 0.5) * 0.28; // golden angle 360 distribution
      const r = baseW * wf * (1 - y / (treeH * 1.02)) * (0.94 + rng() * 0.10);
      const ox = Math.cos(theta) * r;
      const oz = Math.sin(theta) * r;
      const rad = 0.085 + rng() * 0.045;
      const cRow = ornRows[i % 4];

      // Core ornament marker (receives halo & specular glint)
      pushPt(ox, y, oz, 15, cRow, rad * 17, 3, u, rng() * TAU);

      // Fibonacci micro-glyph shell around the sphere
      const shellPts = 14;
      for (let k = 0; k < shellPts; k++) {
        const ky = 1 - (k / (shellPts - 1)) * 2;
        const kr = Math.sqrt(Math.max(0, 1 - ky * ky));
        const ka = k * 2.39996;
        const sx = ox + Math.cos(ka) * kr * rad;
        const sy = y + ky * rad;
        const sz = oz + Math.sin(ka) * kr * rad;
        const isGlint = ky > 0.45 && Math.cos(ka) > 0.35;
        pushPt(sx, sy, sz, isGlint ? 11 : 4, isGlint ? 6 : cRow, isGlint ? 0.92 : 0.72, 2, u, ka);
      }
    }

    // 6. 10-facet 3D Star topper (faceted polygons + volumetric glyph aura)
    this.starFacets = [];
    const starY = treeH + 0.14;
    const outerR = 0.26;
    const innerR = 0.11;
    const apexF = [0, starY, 0.075];
    const apexB = [0, starY, -0.075];
    const ring = [];
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + (i * Math.PI) / 5;
      const rr = i % 2 === 0 ? outerR : innerR;
      ring.push([Math.cos(a) * rr, starY - Math.sin(a) * rr, 0]);
    }
    for (let i = 0; i < 10; i++) {
      const p1 = ring[i];
      const p2 = ring[(i + 1) % 10];
      this.starFacets.push({ pts: [apexF, p1, p2], shade: i % 2 === 0 ? 1.0 : 0.76 });
      this.starFacets.push({ pts: [apexB, p2, p1], shade: i % 2 === 0 ? 0.85 : 0.64 });
      pushPt(p1[0] * 1.08, p1[1], p1[2], 11, i % 2 === 0 ? 6 : 8, 1.15, 6, 0.98, i * 0.6);
    }

    // 7. Rotated 3D Gift boxes under the tree
    this.gifts3D = [];
    if (s.gifts) {
      const specs = [
        { x: -0.88, z: 0.52, w: 0.42, h: 0.34, d: 0.38, rot: 0.35, box: pal.red, rib: pal.gold, row: 7 },
        { x: 0.82, z: 0.46, w: 0.38, h: 0.44, d: 0.36, rot: -0.42, box: pal.gold, rib: pal.red, row: 8 },
        { x: 0.06, z: 0.92, w: 0.46, h: 0.28, d: 0.34, rot: 0.14, box: pal.silver, rib: pal.red, row: 9 },
        { x: -0.44, z: -0.78, w: 0.36, h: 0.32, d: 0.36, rot: 0.78, box: pal.leaf[1], rib: pal.gold, row: 1 },
        { x: 0.56, z: -0.68, w: 0.34, h: 0.30, d: 0.34, rot: -0.65, box: pal.red, rib: pal.silver, row: 7 },
        { x: 1.18, z: -0.05, w: 0.30, h: 0.25, d: 0.30, rot: 0.22, box: pal.gold, rib: pal.silver, row: 8 },
      ];
      this.gifts3D = specs;
      specs.forEach((g, idx) => {
        const cr = Math.cos(g.rot);
        const sr = Math.sin(g.rot);
        for (let k = 0; k < 26; k++) {
          const lx = ((k % 5) / 4 - 0.5) * g.w;
          const lz = (Math.floor(k / 5) / 4 - 0.5) * g.d;
          const isRibbon = Math.abs(lx) < 0.04 || Math.abs(lz) < 0.04;
          const wx = g.x + lx * cr - lz * sr;
          const wz = g.z + lx * sr + lz * cr;
          pushPt(wx, 0.03 + g.h, wz, isRibbon ? 5 : 8, isRibbon ? 8 : g.row, 0.84, 7, 0.85 + idx * 0.02, k);
        }
      });
    }

    // 8. 3D Glyph Snowman (showSnowman)
    if (s.showSnowman) {
      const smX = -1.58;
      const smZ = 0.32;
      const spheres = [
        { y: 0.30, r: 0.28, n: 64 },
        { y: 0.70, r: 0.21, n: 48 },
        { y: 1.02, r: 0.15, n: 36 },
      ];
      for (const sp of spheres) {
        for (let k = 0; k < sp.n; k++) {
          const ky = 1 - (k / (sp.n - 1)) * 2;
          const kr = Math.sqrt(Math.max(0, 1 - ky * ky));
          const ka = k * 2.39996;
          pushPt(
            smX + Math.cos(ka) * kr * sp.r,
            sp.y + ky * sp.r,
            smZ + Math.sin(ka) * kr * sp.r,
            k % 3 === 0 ? 12 : 10,
            10,
            0.88,
            8,
            0.72,
            ka
          );
        }
      }
      // Carrot nose, buttons & top hat
      for (let t = 0; t < 5; t++) {
        pushPt(smX + 0.04 * t, 1.02, smZ + 0.15 + t * 0.035, 13, 7, 0.85, 8, 0.8, t);
      }
      for (let hStep = 0; hStep < 18; hStep++) {
        const a = (hStep * TAU) / 18;
        pushPt(smX + Math.cos(a) * 0.19, 1.16, smZ + Math.sin(a) * 0.19, 8, 7, 0.85, 8, 0.82, a);
        pushPt(smX + Math.cos(a) * 0.12, 1.25, smZ + Math.sin(a) * 0.12, 8, 4, 0.85, 8, 0.84, a);
      }
    }

    // 9. Photo-to-Glyph injected 3D medallion / holographic glyph cloud
    if (this.photoPoints.length > 0) {
      for (let i = 0; i < this.photoPoints.length; i++) {
        const p = this.photoPoints[i];
        const cRow = photoColorMap.get(p.hex) ?? 8;
        const gIdx = clamp(p.glyphIdx ?? 8, 0, ATLAS_GLYPHS.length - 1);
        pushPt(p.x, p.y, p.z, gIdx, cRow, p.size || 1.05, 9, 0.5 + (i / this.photoPoints.length) * 0.45, i * 0.13);
      }
    }

    // Finalize Float32Array buffers
    this.pointCount = list.length / STRIDE;
    this.points = new Float32Array(list);
    this.projX = new Float32Array(this.pointCount);
    this.projY = new Float32Array(this.pointCount);
    this.projZ = new Float32Array(this.pointCount);
    this.projS = new Float32Array(this.pointCount);
    this.order = new Int32Array(this.pointCount);
    for (let i = 0; i < this.pointCount; i++) this.order[i] = i;

    // 10. Recursive Koch fractal snow crystals in 3D space
    const crystalTotal = s.showCrystals ? clamp(Number(s.crystals) ?? 18, 0, 120) : 0;
    const kochUnit = this._buildKochPolygon(1, 2);
    this.crystals = Array.from({ length: crystalTotal }, (_, idx) => ({
      x: (rng() - 0.5) * 4.8,
      y: 0.65 + rng() * (treeH + 0.4),
      z: (rng() - 0.5) * 4.4,
      radius: 0.075 + rng() * 0.11,
      rotSpeed: (rng() - 0.5) * 0.9,
      phase: rng() * TAU + idx,
      poly: kochUnit,
    }));

    // 11. Falling snow, stars, and distant horizon pines
    const snowTotal = clamp(Number(s.snow) || 0, 0, 1400);
    this.snow = Array.from({ length: snowTotal }, () => ({
      x: (rng() - 0.5) * 7.2,
      y: rng() * 6.4,
      z: (rng() - 0.5) * 6.2,
      speed: 0.22 + rng() * 0.62,
      drift: (rng() - 0.5) * 0.55,
      phase: rng() * TAU,
      radius: 0.65 + rng() * 1.55,
    }));

    const starTotal = clamp(Number(s.stars) || 150, 0, 800);
    this.stars = Array.from({ length: starTotal }, () => ({
      x: rng(),
      y: rng() * 0.68,
      a: 0.28 + rng() * 0.72,
      p: rng() * TAU,
    }));

    const forestTotal = clamp(Number(s.forest) || 0, 0, 140);
    this.forest = Array.from({ length: forestTotal }, () => ({
      x: (rng() - 0.5) * 9.2,
      h: 0.36 + rng() * 0.95,
      width: 0.18 + rng() * 0.42,
      z: 0.15 + rng() * 0.65,
      p: rng() * TAU,
    }));
  }

  _cameraParams(t) {
    const s = this.settings;
    const yawBase = ((Number(s.yaw) || 0) * Math.PI) / 180;
    const orbit = ((Number(s.orbitSpeed) || 0) / 100) * t;
    const yaw = yawBase + orbit;
    const pitch = clamp(((Number(s.pitch) || 0) * Math.PI) / 180, -0.5, 0.65);
    return {
      cy: Math.cos(yaw),
      sy: Math.sin(yaw),
      cp: Math.cos(pitch),
      sp: Math.sin(pitch),
      zoom: clamp((Number(s.zoom) || 100) / 100, 0.72, 1.45),
    };
  }

  _project3D(x, y, z, cam, w, h) {
    const yMid = 2.15;
    const rx = x * cam.cy - z * cam.sy;
    const rz0 = x * cam.sy + z * cam.cy;
    const dy = y - yMid;
    const ry = dy * cam.cp - rz0 * cam.sp + yMid;
    const rz = dy * cam.sp + rz0 * cam.cp;
    const dist = Math.max(2.6, 7.2 - rz);
    const p = 6.9 / dist;
    const scale = Math.min(w / 720, h / 1020) * cam.zoom;
    return {
      x: w * 0.5 + rx * w * 0.238 * p * cam.zoom,
      y: h * 0.815 - ry * h * 0.156 * p * cam.zoom,
      z: rz,
      p,
      scale,
    };
  }

  _drawBackdrop(c, w, h, t, cam, pal) {
    const s = this.settings;
    const g = c.createLinearGradient(0, 0, 0, h);
    if (s.hdriLighting) {
      g.addColorStop(0, pal.sky[0]);
      g.addColorStop(0.48, pal.sky[1]);
      g.addColorStop(0.84, pal.sky[2]);
      g.addColorStop(1, '#151218');
    } else {
      g.addColorStop(0, pal.sky[0]);
      g.addColorStop(0.56, pal.sky[1]);
      g.addColorStop(1, pal.sky[2]);
    }
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);

    if (s.hdriLighting) {
      const studioGlow = c.createRadialGradient(w * 0.35, h * 0.3, 10, w * 0.5, h * 0.48, w * 0.85);
      studioGlow.addColorStop(0, 'rgba(255, 224, 172, 0.11)');
      studioGlow.addColorStop(0.55, 'rgba(180, 140, 110, 0.04)');
      studioGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
      c.fillStyle = studioGlow;
      c.fillRect(0, 0, w, h);
    }

    // Stars
    for (let i = 0; i < this.stars.length; i++) {
      const st = this.stars[i];
      const tw = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(t * 1.5 + st.p));
      c.globalAlpha = st.a * tw;
      c.fillStyle = '#e2ecff';
      const sx = ((st.x + cam.sy * 0.04 + 1) % 1) * w;
      const sy = st.y * h;
      const sz = Math.max(1, w / 620);
      c.fillRect(sx, sy, sz, sz);
    }
    c.globalAlpha = 1;

    // Aurora ribbons
    if (s.aurora) {
      c.save();
      c.globalCompositeOperation = 'screen';
      for (let band = 0; band < 4; band++) {
        c.beginPath();
        for (let x = -20; x <= w + 20; x += 24) {
          const y =
            h * (0.15 + band * 0.032) +
            Math.sin(x * 0.006 + band * 1.5 + t * 0.25) * h * 0.024 +
            Math.cos(x * 0.014 - t * 0.14 + band) * h * 0.01;
          if (x === -20) c.moveTo(x, y);
          else c.lineTo(x, y);
        }
        c.strokeStyle = pal.aurora;
        c.globalAlpha = 0.07 + band * 0.015;
        c.lineWidth = h * 0.038;
        c.stroke();
      }
      c.restore();
    }

    // Moon
    if (s.moon) {
      const mx = w * 0.81;
      const my = h * 0.175;
      const mr = Math.min(w, h) * 0.045;
      const halo = c.createRadialGradient(mx, my, mr * 0.3, mx, my, mr * 3.4);
      halo.addColorStop(0, 'rgba(235, 244, 255, 0.25)');
      halo.addColorStop(1, 'rgba(235, 244, 255, 0)');
      c.fillStyle = halo;
      c.beginPath();
      c.arc(mx, my, mr * 3.4, 0, TAU);
      c.fill();
      c.fillStyle = pal.moon;
      c.beginPath();
      c.arc(mx, my, mr, 0, TAU);
      c.fill();
    }

    // Distant forest
    if (s.forestOn && this.forest.length > 0) {
      for (let layer = 0; layer < 2; layer++) {
        const factor = 0.72 + layer * 0.22;
        c.fillStyle = layer === 0 ? 'rgba(6, 13, 27, 0.55)' : 'rgba(10, 20, 38, 0.75)';
        for (let i = 0; i < this.forest.length; i++) {
          if (i % 2 !== layer) continue;
          const pine = this.forest[i];
          const x = w * 0.5 + (pine.x + cam.sy * 0.45) * w * 0.18 * factor;
          const base = h * (0.815 - pine.z * 0.035);
          const th = h * (0.08 + pine.h * 0.085) * factor;
          const tw = w * (0.013 + pine.width * 0.022) * factor;
          c.beginPath();
          c.moveTo(x, base - th);
          c.lineTo(x - tw, base);
          c.lineTo(x + tw, base);
          c.closePath();
          c.fill();
        }
      }
    }

    // Dark reflective winter ice/snow floor
    const horizonY = h * 0.812;
    const floorGrad = c.createLinearGradient(0, horizonY, 0, h);
    floorGrad.addColorStop(0, pal.ground);
    floorGrad.addColorStop(1, pal.sky[0]);
    c.fillStyle = floorGrad;
    c.fillRect(0, horizonY, w, h - horizonY);

    const floorPool = c.createRadialGradient(w * 0.5, h * 0.855, 4, w * 0.5, h * 0.88, w * 0.62);
    floorPool.addColorStop(0, 'rgba(255, 214, 142, 0.18)');
    floorPool.addColorStop(0.45, 'rgba(130, 175, 225, 0.12)');
    floorPool.addColorStop(1, 'rgba(8, 14, 28, 0)');
    c.fillStyle = floorPool;
    c.fillRect(0, horizonY, w, h - horizonY);

    // Cabin on horizon
    if (s.cabin) {
      const cx = w * 0.13;
      const cy = h * 0.785;
      const bw = w * 0.082;
      const bh = h * 0.064;
      c.fillStyle = pal.cabin;
      c.fillRect(cx - bw * 0.5, cy - bh * 0.7, bw, bh * 0.7);
      c.beginPath();
      c.moveTo(cx - bw * 0.62, cy - bh * 0.68);
      c.lineTo(cx, cy - bh * 1.22);
      c.lineTo(cx + bw * 0.62, cy - bh * 0.68);
      c.closePath();
      c.fill();
      c.fillStyle = '#ffd082';
      c.fillRect(cx - bw * 0.28, cy - bh * 0.48, bw * 0.15, bh * 0.2);
      c.fillRect(cx + bw * 0.13, cy - bh * 0.48, bw * 0.15, bh * 0.2);
    }

    // Optional sleigh silhouette
    if (s.sleigh) {
      const prog = (t * 0.1) % 1;
      const sx = (prog * 1.3 - 0.15) * w;
      const sy = h * (0.23 + 0.016 * Math.sin(t * 1.3));
      c.fillStyle = 'rgba(22, 32, 54, 0.86)';
      c.fillRect(sx, sy, w * 0.055, h * 0.013);
      c.beginPath();
      c.arc(sx + w * 0.082, sy + h * 0.004, w * 0.01, 0, TAU);
      c.arc(sx + w * 0.11, sy + h * 0.002, w * 0.009, 0, TAU);
      c.fill();
    }

    // 3D Glyph rings on the snow floor
    c.strokeStyle = 'rgba(210, 232, 255, 0.12)';
    c.lineWidth = 1;
    for (let ring = 1; ring <= 4; ring++) {
      c.beginPath();
      c.ellipse(w * 0.5, h * 0.845 + ring * h * 0.012, w * (0.14 + ring * 0.085) * cam.zoom, h * (0.016 + ring * 0.008), 0, 0, TAU);
      c.stroke();
    }
  }

  _draw3DGiftsSolid(c, w, h, cam, gp) {
    if (!this.settings.gifts || gp <= 0.01) return;
    for (let idx = 0; idx < this.gifts3D.length; idx++) {
      if (gp < (idx + 0.4) / this.gifts3D.length) continue;
      const g = this.gifts3D[idx];
      const hw = g.w * 0.5;
      const hd = g.d * 0.5;
      const cr = Math.cos(g.rot);
      const sr = Math.sin(g.rot);
      const corners = [
        [-hw, -hd],
        [hw, -hd],
        [hw, hd],
        [-hw, hd],
      ].map(([lx, lz]) => [g.x + lx * cr - lz * sr, g.z + lx * sr + lz * cr]);

      const bot = corners.map(([wx, wz]) => this._project3D(wx, 0.03, wz, cam, w, h));
      const top = corners.map(([wx, wz]) => this._project3D(wx, 0.03 + g.h * gp, wz, cam, w, h));

      // Draw front-most two vertical faces + top face
      const faces = [0, 1, 2, 3].map(i => ({
        i,
        z: (bot[i].z + bot[(i + 1) % 4].z) * 0.5,
      })).sort((a, b) => a.z - b.z);

      for (let f = 2; f < 4; f++) {
        const i = faces[f].i;
        const j = (i + 1) % 4;
        c.fillStyle = g.box;
        c.globalAlpha = f === 3 ? 0.92 : 0.74;
        c.beginPath();
        c.moveTo(bot[i].x, bot[i].y);
        c.lineTo(bot[j].x, bot[j].y);
        c.lineTo(top[j].x, top[j].y);
        c.lineTo(top[i].x, top[i].y);
        c.closePath();
        c.fill();

        // Vertical ribbon
        c.strokeStyle = g.rib;
        c.lineWidth = Math.max(1.5, w * 0.004);
        c.beginPath();
        c.moveTo((bot[i].x + bot[j].x) * 0.5, (bot[i].y + bot[j].y) * 0.5);
        c.lineTo((top[i].x + top[j].x) * 0.5, (top[i].y + top[j].y) * 0.5);
        c.stroke();
      }
      c.globalAlpha = 0.96;
      c.fillStyle = g.box;
      c.beginPath();
      top.forEach((pt, k) => (k ? c.lineTo(pt.x, pt.y) : c.moveTo(pt.x, pt.y)));
      c.closePath();
      c.fill();
      c.strokeStyle = g.rib;
      c.beginPath();
      c.moveTo((top[0].x + top[1].x) * 0.5, (top[0].y + top[1].y) * 0.5);
      c.lineTo((top[2].x + top[3].x) * 0.5, (top[2].y + top[3].y) * 0.5);
      c.moveTo((top[1].x + top[2].x) * 0.5, (top[1].y + top[2].y) * 0.5);
      c.lineTo((top[3].x + top[0].x) * 0.5, (top[3].y + top[0].y) * 0.5);
      c.stroke();
    }
    c.globalAlpha = 1;
  }

  _drawStar3D(c, w, h, t, cam, pal, starAlpha) {
    if (starAlpha <= 0.01 || this.starFacets.length === 0) return 0;
    const center = this._project3D(0, (Number(this.settings.treeHeight) || 4.55) + 0.14, 0, cam, w, h);
    const haloR = Math.max(12, w * 0.075 * starAlpha * ((Number(this.settings.glow) || 100) / 100));
    const grad = c.createRadialGradient(center.x, center.y, 1, center.x, center.y, haloR);
    grad.addColorStop(0, 'rgba(255, 248, 212, 0.92)');
    grad.addColorStop(0.32, 'rgba(246, 198, 92, 0.42)');
    grad.addColorStop(1, 'rgba(246, 198, 92, 0)');
    c.save();
    c.globalCompositeOperation = 'lighter';
    c.fillStyle = grad;
    c.beginPath();
    c.arc(center.x, center.y, haloR, 0, TAU);
    c.fill();
    c.restore();

    const spin = t * 0.55;
    const cs = Math.cos(spin);
    const ss = Math.sin(spin);
    const projectedFacets = this.starFacets.map(f => {
      const pts = f.pts.map(([px, py, pz]) => {
        const rx = px * cs - pz * ss;
        const rz = px * ss + pz * cs;
        return this._project3D(rx, py, rz, cam, w, h);
      });
      return {
        pts,
        z: (pts[0].z + pts[1].z + pts[2].z) / 3,
        shade: f.shade,
      };
    }).sort((a, b) => a.z - b.z);

    c.save();
    c.globalAlpha = starAlpha;
    for (const f of projectedFacets) {
      c.fillStyle = f.shade > 0.88 ? pal.hot : f.shade > 0.72 ? pal.gold : pal.bulb;
      c.beginPath();
      c.moveTo(f.pts[0].x, f.pts[0].y);
      c.lineTo(f.pts[1].x, f.pts[1].y);
      c.lineTo(f.pts[2].x, f.pts[2].y);
      c.closePath();
      c.fill();
    }
    c.restore();
    return 1;
  }

  _drawKochCrystals(c, w, h, t, cam, pal) {
    if (!this.settings.showCrystals || this.crystals.length === 0) return;
    c.save();
    c.strokeStyle = pal.snow;
    for (let i = 0; i < this.crystals.length; i++) {
      const cr = this.crystals[i];
      const y = ((cr.y - t * 0.12 + 6.0) % 5.4) + 0.25;
      const x = cr.x + Math.sin(t * 0.4 + cr.phase) * 0.18;
      const q = this._project3D(x, y, cr.z, cam, w, h);
      const radPx = cr.radius * w * 0.19 * q.p * cam.zoom;
      if (radPx < 2.2) continue;
      const rot = t * cr.rotSpeed + cr.phase;
      const ca = Math.cos(rot);
      const sa = Math.sin(rot);
      c.globalAlpha = clamp(0.32 + 0.35 * Math.sin(t * 1.4 + cr.phase), 0.15, 0.78);
      c.lineWidth = Math.max(0.8, radPx * 0.08);
      c.beginPath();
      for (let k = 0; k < cr.poly.length; k++) {
        const [px, py] = cr.poly[k];
        const sx = q.x + (px * ca - py * sa) * radPx;
        const sy = q.y + (px * sa + py * ca) * radPx;
        if (k === 0) c.moveTo(sx, sy);
        else c.lineTo(sx, sy);
      }
      c.closePath();
      c.stroke();
    }
    c.restore();
  }

  _drawSnowAndTitle(c, w, h, t, cam, pal, shakeBoost) {
    const s = this.settings;
    if (s.snowOn && this.snow.length > 0) {
      const windVal = (Number(s.wind) || 0) / 100 + shakeBoost * 1.35;
      c.fillStyle = pal.snow;
      for (let i = 0; i < this.snow.length; i++) {
        const f = this.snow[i];
        let y = (f.y - t * f.speed * (1.35 + windVal * 0.8)) % 6.2;
        if (y < 0) y += 6.2;
        const x = f.x + Math.sin(t * 0.7 + f.phase) * f.drift * (1 + windVal * 1.5);
        const q = this._project3D(x, y, f.z, cam, w, h);
        const r = Math.max(0.8, f.radius * q.scale * q.p * 0.85);
        c.globalAlpha = clamp(0.35 + 0.5 * (0.5 + 0.5 * Math.sin(t * 2.1 + f.phase)), 0.15, 0.92);
        c.beginPath();
        c.arc(q.x, q.y, r, 0, TAU);
        c.fill();
      }
      c.globalAlpha = 1;
    }

    if (s.showTitle) {
      const alpha = smooth((t - (Number(s.reveal) || 4.1) - 0.75) / 0.65);
      if (alpha > 0.01) {
        c.save();
        c.globalAlpha = alpha;
        c.textAlign = 'center';
        const tScale = (Number(s.titleScale) || 100) / 100;
        c.fillStyle = pal.gold;
        c.font = `${Math.round(w * 0.037 * tScale)}px Georgia, serif`;
        c.fillText(s.title || 'MERRY CHRISTMAS', w * 0.5, h * 0.916);
        c.fillStyle = '#c5d4ea';
        c.font = `${Math.max(8, Math.round(w * 0.0115))}px "Cascadia Code", Consolas, monospace`;
        c.fillText(s.subtitle || '', w * 0.5, h * 0.946);
        c.strokeStyle = 'rgba(228, 188, 108, 0.42)';
        c.lineWidth = 1;
        c.beginPath();
        c.moveTo(w * 0.22, h * 0.902);
        c.lineTo(w * 0.38, h * 0.902);
        c.moveTo(w * 0.62, h * 0.902);
        c.lineTo(w * 0.78, h * 0.902);
        c.stroke();
        c.restore();
      }
    }
  }

  _applyBloomPass(c, w, h) {
    const bloom = clamp((Number(this.settings.bloom) ?? 105) / 100, 0, 2.5);
    if (bloom <= 0.04) return;
    const bw = this.bloomCanvas.width;
    const bh = this.bloomCanvas.height;
    const bc = this.bloomCtx;
    bc.clearRect(0, 0, bw, bh);
    bc.filter = `blur(${Math.max(3, Math.round(bw * 0.028))}px)`;
    bc.drawImage(this.canvas, 0, 0, bw, bh);
    bc.filter = 'none';

    c.save();
    c.globalCompositeOperation = 'screen';
    c.globalAlpha = clamp(bloom * 0.26, 0, 0.58);
    c.drawImage(this.bloomCanvas, 0, 0, w, h);
    c.restore();
  }

  draw(t, dt = 0.016) {
    const c = this.ctx;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const s = this.settings;
    const pal = getPalette(s.palette);
    const cam = this._cameraParams(t);

    // Decay snowglobe shake impulse smoothly
    if (this.shakeImpulse > 0.001) {
      this.shakeImpulse = Math.max(0, this.shakeImpulse - dt * 1.25);
    }
    const shake = this.shakeImpulse;

    this._drawBackdrop(c, w, h, t, cam, pal);

    const revealSec = Math.max(0.5, Number(s.reveal) || 4.1);
    const buildProgress = smooth((t - 0.25) / revealSec);
    const decorProgress = smooth((t - revealSec * 0.36) / (revealSec * 0.58));
    const giftProgress = smooth((t - revealSec - 0.15) / 0.65);
    const starProgress = smooth((t - revealSec + 0.05) / 0.7);
    const disperse = clamp((Number(s.disperse) || 0) / 100, 0, 1);
    const windSway = ((Number(s.wind) || 0) / 100) * 0.045 + shake * 0.09;
    const dof = clamp((Number(s.dof) || 0) / 100, 0, 1);
    const glowFactor = clamp((Number(s.glow) ?? 105) / 100, 0, 2.5);

    this._draw3DGiftsSolid(c, w, h, cam, giftProgress * (1 - disperse * 0.8));

    // Project active 3D glyph points
    const pts = this.points;
    const n = this.pointCount;
    let activeCount = 0;

    for (let i = 0; i < n; i++) {
      const base = i * STRIDE;
      const kind = pts[base + 9];
      const rev = pts[base + 10];
      if (kind <= 1 && rev > buildProgress) continue;
      if ((kind >= 2 && kind <= 5) && rev > decorProgress) continue;
      if (kind === 6 && starProgress <= 0.02) continue;
      if (kind === 7 && giftProgress <= 0.05) continue;

      let x = pts[base];
      let y = pts[base + 1];
      let z = pts[base + 2];
      const phase = pts[base + 11];

      // Subtle botanical wind sway + snowglobe turbulence
      if (y > 0.25) {
        const flex = (y / 4.8) * windSway;
        x += Math.sin(t * 2.1 + y * 1.4 + phase * 0.2) * flex;
        z += Math.cos(t * 1.8 + y * 1.2) * flex * 0.7;
      }

      // Disperse / Assemble morph
      if (disperse > 0.001) {
        const swirl = disperse * 1.65;
        const cs = Math.cos(swirl);
        const ss = Math.sin(swirl);
        const tx = x + pts[base + 3] * disperse;
        const tz = z + pts[base + 5] * disperse;
        x = tx * cs - tz * ss;
        z = tx * ss + tz * cs;
        y = y + pts[base + 4] * disperse;
      }

      const q = this._project3D(x, y, z, cam, w, h);
      this.projX[i] = q.x;
      this.projY[i] = q.y;
      this.projZ[i] = q.z;
      this.projS[i] = q.p * q.scale;
      this.order[activeCount++] = i;
    }

    // Fast depth sort back-to-front on active slice
    const activeSlice = this.order.subarray(0, activeCount);
    const pz = this.projZ;
    activeSlice.sort((a, b) => pz[a] - pz[b]);

    const baseGlyphPx = Math.max(7, Math.min(w, h) * 0.0175);
    let drawnGlyphs = 0;
    let drawnHalos = 0;

    for (let k = 0; k < activeCount; k++) {
      const i = activeSlice[k];
      const base = i * STRIDE;
      const sx = this.projX[i];
      const sy = this.projY[i];
      if (sx < -24 || sx > w + 24 || sy < -24 || sy > h + 24) continue;

      const z = pz[i];
      const kind = pts[base + 9];
      const glyphIdx = pts[base + 6] | 0;
      const colorRow = pts[base + 7] | 0;
      const pScale = this.projS[i];
      let size = baseGlyphPx * pts[base + 8] * pScale;

      // Depth-of-field bokeh size expansion & alpha softening
      const defocus = dof * Math.max(0, Math.abs(z) - 0.75) * 0.42;
      let alpha = clamp(0.66 + z * 0.16 - defocus * 0.35, 0.22, 0.98);

      if (kind === 4) {
        // Spiral bulb halo + bright core
        const pulse = s.pulse ? 0.74 + 0.26 * Math.sin(t * 3.4 + pts[base + 11]) : 1.0;
        if (glowFactor > 0.08) {
          const hr = Math.max(4, size * 1.65 * glowFactor * pulse);
          c.globalAlpha = clamp(0.24 * glowFactor * pulse, 0.05, 0.55);
          c.fillStyle = pal.bulb;
          c.beginPath();
          c.arc(sx, sy, hr, 0, TAU);
          c.fill();
          drawnHalos++;
        }
        c.globalAlpha = 0.96;
        this.atlas.blit(c, glyphIdx, 6, sx, sy, size * (0.82 + 0.25 * pulse));
        drawnGlyphs++;
      } else if (kind === 3) {
        // Ornament sphere ambient glow + specular glint dot
        const hr = Math.max(4, size * 0.65);
        c.globalAlpha = 0.28;
        c.fillStyle = this.atlas.swatches[colorRow] || pal.red;
        c.beginPath();
        c.arc(sx, sy, hr, 0, TAU);
        c.fill();
        c.globalAlpha = 0.85;
        c.fillStyle = pal.hot;
        c.beginPath();
        c.arc(sx - hr * 0.28, sy - hr * 0.28, Math.max(1.2, hr * 0.18), 0, TAU);
        c.fill();
        drawnHalos++;
      } else {
        if (defocus > 0.25) size *= 1 + defocus * 0.45;
        c.globalAlpha = alpha;
        this.atlas.blit(c, glyphIdx, colorRow, sx, sy, size);
        drawnGlyphs++;
      }
    }
    c.globalAlpha = 1;

    // 10-facet 3D Star topper
    drawnHalos += this._drawStar3D(c, w, h, t, cam, pal, starProgress * (1 - disperse * 0.5));

    // Koch fractal crystals + snow + title
    this._drawKochCrystals(c, w, h, t, cam, pal);
    this._drawSnowAndTitle(c, w, h, t, cam, pal, shake);

    // Post-processing Bloom pass
    this._applyBloomPass(c, w, h);

    this.telemetry = {
      points: this.pointCount + this.snow.length + this.crystals.length,
      glyphs: drawnGlyphs,
      halos: drawnHalos,
      mode: 'VOLUMETRIC 3D',
    };
    return this.telemetry;
  }
}
