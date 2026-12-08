/**
 * Natal Glyph Studio 20.0 — Multi-Engine Scene Coordinator & Curated Art Directions.
 * Coordinates:
 *  - `volumetric_3d` (Botanical 3D Float32Array + Z-sorted GlyphAtlas2D + Koch crystals)
 *  - `webgl2_gpu`    (Native WebGL2 instanced billboards + FBO Bloom, auto-fallback to volumetric_3d)
 *  - `classic_25d`   (Classic 2.5D layered postcard renderer)
 */

import { PALETTES, getPalette } from './schema.js';
import { VolumetricEngine } from './engine-volumetric.js';
import { WebGL2GlyphEngine } from './engine-webgl.js';

const PRESETS = {
  classic:{palette:'classic',shape:'full',renderMode:'volumetric_3d',density:100,tiers:9,width:172,ornaments:54,lights:280,glow:105,bloom:105,dof:16,snowAccumulation:32,crystals:18,snow:230,wind:24,forest:46,yaw:-3,pitch:5,orbitSpeed:20,zoom:100,aurora:true,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.1,duration:9.0,title:'MERRY CHRISTMAS',subtitle:'A WINTER GLYPH EXPERIENCE'},
  aurora:{palette:'aurora',shape:'layered',renderMode:'volumetric_3d',density:105,tiers:10,width:172,ornaments:55,lights:310,glow:125,bloom:120,dof:18,snowAccumulation:35,crystals:24,snow:280,wind:26,forest:58,yaw:5,pitch:6,orbitSpeed:22,zoom:100,aurora:true,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.1,duration:9.0,title:'MERRY CHRISTMAS',subtitle:'A WINTER GLYPH EXPERIENCE'},
  candy:{palette:'candy',shape:'full',renderMode:'volumetric_3d',density:100,tiers:9,width:176,ornaments:72,lights:320,glow:115,bloom:118,dof:16,snowAccumulation:28,crystals:20,snow:190,wind:14,forest:36,yaw:-4,pitch:5,orbitSpeed:18,zoom:100,aurora:true,moon:true,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.1,duration:9.0,title:'MERRY CHRISTMAS',subtitle:'FANTASY GLYPH EDITION'},
  ice:{palette:'ice',shape:'slim',renderMode:'volumetric_3d',density:104,tiers:10,width:152,ornaments:58,lights:320,glow:135,bloom:128,dof:20,snowAccumulation:48,crystals:34,snow:340,wind:32,forest:52,yaw:8,pitch:6,orbitSpeed:22,zoom:103,aurora:true,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.1,duration:9.0,title:'MERRY CHRISTMAS',subtitle:'GLACIAL WINTER LIGHT'},
  evergreen:{palette:'evergreen',shape:'classic',renderMode:'volumetric_3d',density:122,tiers:10,width:182,ornaments:54,lights:280,glow:100,bloom:98,dof:14,snowAccumulation:30,crystals:14,snow:220,wind:18,forest:68,yaw:-2,pitch:4,orbitSpeed:16,zoom:102,aurora:false,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:false,hdriLighting:false,reveal:4.1,duration:9.0,title:'MERRY CHRISTMAS',subtitle:'BOTANICAL PINE STUDY'},
  cinematic:{palette:'classic',shape:'full',renderMode:'volumetric_3d',density:112,tiers:10,width:180,ornaments:64,lights:340,glow:132,bloom:125,dof:22,snowAccumulation:38,crystals:26,snow:350,wind:38,forest:64,yaw:4,pitch:6,orbitSpeed:24,zoom:106,aurora:true,moon:true,cabin:true,sleigh:true,showSnowman:true,showCrystals:true,hdriLighting:false,reveal:4.5,duration:12.0,title:'MERRY CHRISTMAS',subtitle:'CINEMATIC WINTER STORY'},
  midnight:{palette:'ice',shape:'slim',renderMode:'volumetric_3d',density:133,tiers:12,width:142,ornaments:28,lights:420,glow:165,bloom:145,dof:22,snowAccumulation:36,crystals:28,snow:270,wind:34,forest:64,yaw:-9,pitch:5,orbitSpeed:24,zoom:105,aurora:true,moon:false,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.2,duration:10.0,title:'MIDNIGHT SOLSTICE',subtitle:'DEEP GLACIAL LUMINESCENCE'},
  nordic:{palette:'evergreen',shape:'classic',renderMode:'volumetric_3d',density:90,tiers:8,width:158,ornaments:24,lights:190,glow:82,bloom:80,dof:10,snowAccumulation:52,crystals:16,snow:460,wind:20,forest:88,yaw:2,pitch:4,orbitSpeed:14,zoom:98,aurora:false,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.0,duration:9.0,title:'GOD JUL',subtitle:'NORDIC MINIMALIST PINE'},
  royal:{palette:'classic',shape:'full',renderMode:'volumetric_3d',density:140,tiers:10,width:205,ornaments:112,lights:380,glow:138,bloom:132,dof:20,snowAccumulation:22,crystals:18,snow:120,wind:10,forest:38,yaw:0,pitch:5,orbitSpeed:18,zoom:105,aurora:false,moon:true,cabin:true,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.2,duration:10.0,title:'A ROYAL CHRISTMAS',subtitle:'GOLD & CRIMSON HERITAGE'},
  ember:{palette:'evergreen',shape:'layered',renderMode:'volumetric_3d',density:122,tiers:12,width:176,ornaments:88,lights:330,glow:172,bloom:150,dof:20,snowAccumulation:20,crystals:12,snow:110,wind:14,forest:50,yaw:-5,pitch:5,orbitSpeed:20,zoom:105,aurora:false,moon:true,cabin:false,sleigh:false,showSnowman:false,showCrystals:false,hdriLighting:false,reveal:4.2,duration:10.0,title:'EMBER & EVERGREEN',subtitle:'WARM AMBER HEARTHGLOW'},
  starlight:{palette:'aurora',shape:'slim',renderMode:'volumetric_3d',density:145,tiers:13,width:148,ornaments:42,lights:520,glow:182,bloom:160,dof:24,snowAccumulation:34,crystals:30,snow:300,wind:22,forest:48,yaw:8,pitch:7,orbitSpeed:26,zoom:102,aurora:true,moon:true,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.4,duration:10.0,title:'A NIGHT OF STARS',subtitle:'CELESTIAL GLYPH CANOPY'},
  winter_market:{palette:'classic',shape:'full',renderMode:'volumetric_3d',density:114,tiers:9,width:194,ornaments:68,lights:300,glow:125,bloom:120,dof:18,snowAccumulation:45,crystals:24,snow:520,wind:32,forest:110,yaw:4,pitch:5,orbitSpeed:20,zoom:104,aurora:true,moon:true,cabin:true,sleigh:true,showSnowman:true,showCrystals:true,hdriLighting:false,reveal:5.0,duration:14.0,title:'WINTER VILLAGE',subtitle:'FESTIVE MARKET SQUARE'},
  codedreams:{palette:'codedreams',shape:'layered',renderMode:'volumetric_3d',density:185,tiers:15,width:192,ornaments:68,lights:460,glow:145,bloom:135,dof:24,snowAccumulation:34,crystals:24,snow:420,wind:24,forest:78,yaw:-4,pitch:6,orbitSpeed:28,zoom:102,aurora:false,moon:false,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:6.2,duration:16.0,title:'MERRY CHRISTMAS',subtitle:'VOLUMETRIC 3D GLYPH COMPOSITION'},
  ascii_pure:{palette:'classic',shape:'classic',renderMode:'volumetric_3d',density:155,tiers:11,width:172,ornaments:48,lights:310,glow:65,bloom:35,dof:0,snowAccumulation:24,crystals:0,snow:180,wind:20,forest:0,yaw:0,pitch:5,orbitSpeed:36,zoom:100,aurora:false,moon:false,cabin:false,sleigh:false,showSnowman:false,showCrystals:false,hdriLighting:false,reveal:4.1,duration:10.0,title:'NOITE DE NATAL',subtitle:'PURE MONOSPACE GLYPH EDITION'},
  studio_hdri:{palette:'studio',shape:'full',renderMode:'volumetric_3d',density:175,tiers:13,width:176,ornaments:92,lights:390,glow:142,bloom:140,dof:32,snowAccumulation:28,crystals:18,snow:160,wind:14,forest:32,yaw:-3,pitch:6,orbitSpeed:22,zoom:103,aurora:false,moon:false,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:true,reveal:4.3,duration:10.0,title:'STUDIO EDITION',subtitle:'4K EXR HDRI ILLUMINATED SCENE'},
  crystal_fractal:{palette:'crystal',shape:'slim',renderMode:'volumetric_3d',density:165,tiers:12,width:154,ornaments:56,lights:410,glow:155,bloom:130,dof:22,snowAccumulation:65,crystals:64,snow:480,wind:30,forest:46,yaw:6,pitch:6,orbitSpeed:24,zoom:102,aurora:true,moon:true,cabin:false,sleigh:false,showSnowman:false,showCrystals:true,hdriLighting:false,reveal:4.4,duration:11.0,title:'KOCH CRYSTAL WINTER',subtitle:'FRACTAL SNOW & GLACIAL GLYPHS'}
};

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = v => { const x = clamp(v, 0, 1); return x * x * (3 - 2 * x); };
const rnd = seed => {
  let x = (seed >>> 0) || 20261206;
  return () => {
    x = (x + 0x6D2B79F5) >>> 0;
    let t = Math.imul(x ^ (x >>> 15), t | 1);
    t = (x ^ (x >>> 15));
    t = Math.imul(t, x | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

class Classic25DEngine {
  constructor(canvas, settings) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: false, desynchronized: true });
    this.settings = { ...settings };
    this.scene = null;
    this.treeLayer = null;
    this.shakeImpulse = 0;
    this.photoPoints = [];
    this.rebuild();
  }

  resize(width, height) {
    this.canvas.width = width;
    this.canvas.height = height;
    this.rebuild();
  }

  update(settings, rebuild = true) {
    this.settings = { ...settings };
    if (rebuild) this.rebuild();
  }

  setPhotoPoints(pts) {
    this.photoPoints = Array.isArray(pts) ? pts : [];
  }

  triggerShake(strength = 1.0) {
    this.shakeImpulse = Math.min(2.0, this.shakeImpulse + strength);
  }

  project(x, y, z, yawRad) {
    const s = this.settings;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const c = Math.cos(yawRad);
    const sn = Math.sin(yawRad);
    const rx = x * c - z * sn;
    const rz = x * sn + z * c;
    const p = 6.9 / Math.max(4.1, 7 - rz);
    const u = Math.min(w / 720, h / 980);
    return {
      x: w * 0.5 + rx * w * 0.238 * p * (s.zoom / 100),
      y: h * 0.805 - y * h * 0.158 * p * (s.zoom / 100) - rz * h * 0.01,
      p,
      u,
    };
  }

  rebuild() {
    const s = this.settings;
    const r = rnd(Number(s.seed) || 20261206);
    const w = this.canvas.width;
    const h = this.canvas.height;
    const quality = s.quality === 'ultra' ? 1.2 : s.quality === 'performance' ? 0.55 : 0.86;
    const count = Math.round(16800 * (s.density / 100) * quality);
    const tiers = Number(s.tiers) || 9;
    const treeH = Number(s.treeHeight) || 4.55;
    const width = (Number(s.width) || 172) / 100;
    const wf = s.shape === 'slim' ? 0.78 : s.shape === 'full' ? 1.12 : s.shape === 'layered' ? 1.02 : 1;
    const chars = '.,:;*+x#%';
    const palette = getPalette(s.palette);
    const foliage = [];
    const branches = [];

    for (let tier = 0; tier < tiers; tier++) {
      const y0 = 0.18 + (tier * (treeH - 0.55)) / tiers;
      const y1 = Math.min(treeH - 0.025, y0 + (treeH / tiers) * 1.75);
      const phase = tier * 1.71;
      const amount = Math.ceil(count / tiers);
      for (let i = 0; i < 14; i++) {
        const a = (i * Math.PI * 2) / 14 + tier * 0.21;
        const rad = width * (1 - y0 / treeH) * (0.9 + 0.1 * Math.cos(a * 7 + phase));
        branches.push({
          x1: Math.cos(a) * 0.1, y1: y0 + 0.07, z1: Math.sin(a) * 0.08,
          x2: Math.cos(a) * rad, y2: y1, z2: Math.sin(a) * rad * 0.78,
        });
      }
      for (let i = 0; i < amount; i++) {
        const y = y0 + r() * (y1 - y0);
        const local = (y - y0) / Math.max(0.01, y1 - y0);
        const a = r() * Math.PI * 2;
        const taper = Math.max(0.035, 1 - y / treeH);
        const wave = 0.76 + 0.24 * Math.cos(a * 15 + phase);
        const shelf = 1 + 0.1 * Math.sin(local * Math.PI) - 0.08 * local;
        const rad = width * wf * taper * wave * shelf * (0.2 + 0.8 * Math.sqrt(r()));
        const n = r();
        let color = n < 0.5 ? palette.leaf[0] : n < 0.92 ? palette.leaf[1] : palette.leaf[2];
        if (s.treeSnow && r() < ((s.snowAccumulation ?? 32) / 100) * 0.22) color = palette.snowLeaf;
        foliage.push({ x: Math.cos(a) * rad, y, z: Math.sin(a) * rad * 0.78, char: chars[Math.floor(r() * chars.length)], color });
      }
    }
    foliage.sort((a, b) => a.z - b.z);

    const yawRad = ((Number(s.yaw) || 0) * Math.PI) / 180;
    this.treeLayer = document.createElement('canvas');
    this.treeLayer.width = w;
    this.treeLayer.height = h;
    const tc = this.treeLayer.getContext('2d');
    tc.textAlign = 'center';
    tc.textBaseline = 'middle';
    for (const b of branches) {
      const a = this.project(b.x1, b.y1, b.z1, yawRad);
      const z = this.project(b.x2, b.y2, b.z2, yawRad);
      tc.strokeStyle = 'rgba(56,75,48,.58)';
      tc.lineWidth = Math.max(1, a.u);
      tc.beginPath();
      tc.moveTo(a.x, a.y);
      tc.lineTo(z.x, z.y);
      tc.stroke();
    }
    tc.font = `${Math.max(6, Math.round(11 * Math.min(w / 720, h / 1280)))}px monospace`;
    for (const g of foliage) {
      const q = this.project(g.x, g.y, g.z, yawRad);
      tc.fillStyle = g.color;
      tc.globalAlpha = 0.94;
      tc.fillText(g.char, q.x, q.y);
    }
    tc.globalAlpha = 1;

    const lampCount = s.lightsOn === false ? 0 : Number(s.lights) || 0;
    const lamps = [];
    for (let i = 0; i < lampCount; i++) {
      const v = i / Math.max(1, lampCount - 1);
      const y = 0.28 + v * (treeH - 0.55);
      const a = v * Math.PI * 2 * 6.4 - 0.8;
      const rad = width * wf * (1 - y / treeH) * 0.985;
      lamps.push({ x: Math.cos(a) * rad, y, z: Math.sin(a) * rad * 0.81, p: v });
    }

    const ornCount = s.ornamentsOn === false ? 0 : Number(s.ornaments) || 0;
    const colors = [palette.red, palette.gold, palette.silver, palette.red];
    const ornaments = [];
    for (let i = 0; i < ornCount; i++) {
      let y = 0.48 + ((i % Math.max(5, tiers - 1)) * (treeH - 0.9)) / Math.max(5, tiers - 1) + (r() - 0.5) * 0.32;
      y = clamp(y, 0.38, treeH - 0.22);
      const a = r() * 2.94 - 1.47;
      const rad = width * wf * (1 - y / treeH) * (0.87 + r() * 0.19);
      ornaments.push({ x: Math.sin(a) * rad, y, z: Math.cos(a) * rad * 0.8, color: colors[i % 4], radius: 0.052 + r() * 0.04 });
    }

    this.scene = {
      foliageCount: foliage.length,
      lamps,
      ornaments,
      snow: Array.from({ length: Number(s.snow) || 0 }, () => ({
        x: r() * 7 - 3.5, y: r() * 6 - 0.3, z: r() * 5.6 - 2.8,
        speed: 0.16 + r() * 0.52, drift: (r() - 0.5) * 0.44, phase: r() * 6.28, radius: 0.55 + r() * 1.25,
      })),
      stars: Array.from({ length: Number(s.stars) || 150 }, () => ({ x: r() * w, y: r() * h * 0.68, a: 0.3 + r() * 0.7, p: r() * 6.28 })),
      forest: Array.from({ length: Number(s.forest) || 0 }, () => ({ x: r() * 8.8 - 4.4, h: 0.35 + r(), width: 0.18 + r() * 0.43, z: 0.15 + r() * 0.6, p: r() * 6.28 })),
    };
  }

  draw(t, dt = 0.016) {
    if (this.shakeImpulse > 0.001) this.shakeImpulse = Math.max(0, this.shakeImpulse - dt * 1.2);
    const c = this.ctx;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const s = this.settings;
    const p = getPalette(s.palette);
    const yawRad = ((Number(s.yaw) || 0) * Math.PI) / 180;
    const treeH = Number(s.treeHeight) || 4.55;

    const g = c.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, p.sky[0]);
    g.addColorStop(0.54, p.sky[1]);
    g.addColorStop(1, p.sky[2]);
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);

    if (s.aurora) {
      c.save();
      c.globalCompositeOperation = 'screen';
      for (let i = 0; i < 4; i++) {
        c.beginPath();
        for (let x = -30; x <= w + 30; x += 24) {
          const y = h * (0.17 + i * 0.028) + Math.sin(x * 0.007 + i * 1.7 + t * 0.22) * h * 0.022;
          if (x === -30) c.moveTo(x, y);
          else c.lineTo(x, y);
        }
        c.strokeStyle = p.aurora;
        c.globalAlpha = 0.08 + i * 0.012;
        c.lineWidth = h * 0.035;
        c.stroke();
      }
      c.restore();
    }

    if (s.moon) {
      const mx = w * 0.805;
      const my = h * 0.185;
      const mr = Math.min(w, h) * 0.046;
      c.fillStyle = p.moon;
      c.beginPath();
      c.arc(mx, my, mr, 0, Math.PI * 2);
      c.fill();
    }

    for (const st of this.scene.stars) {
      c.globalAlpha = st.a * (0.45 + 0.5 * (0.5 + 0.5 * Math.sin(t * 1.4 + st.p)));
      c.fillStyle = '#dce8ff';
      c.fillRect(st.x, st.y, Math.max(1, w / 600), Math.max(1, w / 600));
    }
    c.globalAlpha = 1;

    if (s.forestOn) {
      c.fillStyle = 'rgba(8, 17, 34, 0.72)';
      for (const pine of this.scene.forest) {
        const x = w * 0.5 + pine.x * w * 0.19;
        const base = h * (0.81 - pine.z * 0.04);
        const th = h * (0.09 + pine.h * 0.09);
        const tw = w * (0.014 + pine.width * 0.024);
        c.beginPath();
        c.moveTo(x, base - th);
        c.lineTo(x - tw, base);
        c.lineTo(x + tw, base);
        c.closePath();
        c.fill();
      }
    }

    c.fillStyle = p.ground;
    c.fillRect(0, h * 0.814, w, h * 0.186);

    const build = smooth((t - 0.35) / Math.max(0.5, s.reveal));
    const qTop = this.project(0, treeH * build, 0, yawRad);
    c.save();
    c.beginPath();
    c.rect(0, qTop.y, w, h - qTop.y);
    c.clip();
    c.drawImage(this.treeLayer, 0, 0);
    c.restore();

    const lightsProg = smooth((t - 1.4) / Math.max(0.5, s.reveal * 0.6));
    let halos = 0;
    if (s.garland && this.scene.lamps.length > 1 && lightsProg > 0.01) {
      c.beginPath();
      this.scene.lamps.forEach((l, idx) => {
        if (l.p > lightsProg) return;
        const q = this.project(l.x, l.y, l.z, yawRad);
        if (idx === 0) c.moveTo(q.x, q.y);
        else c.lineTo(q.x, q.y);
      });
      c.strokeStyle = p.gold;
      c.globalAlpha = 0.52;
      c.lineWidth = Math.max(1, w / 780);
      c.stroke();
      c.globalAlpha = 1;
    }

    for (const lamp of this.scene.lamps) {
      if (lamp.p > lightsProg) continue;
      const q = this.project(lamp.x, lamp.y, lamp.z, yawRad);
      const pulse = s.pulse ? 0.75 + 0.25 * Math.sin(t * 3.1 + lamp.p * 18) : 1;
      const r = Math.max(1.3, 2.2 * q.u * pulse);
      c.globalAlpha = 0.34;
      c.fillStyle = p.bulb;
      c.beginPath();
      c.arc(q.x, q.y, r * 3.1, 0, Math.PI * 2);
      c.fill();
      c.globalAlpha = 1;
      c.fillStyle = p.hot;
      c.beginPath();
      c.arc(q.x, q.y, r, 0, Math.PI * 2);
      c.fill();
      halos++;
    }

    const op = smooth((t - 2.3) / Math.max(0.4, s.reveal * 0.4));
    const maxOrn = Math.floor(this.scene.ornaments.length * op);
    for (let i = 0; i < maxOrn; i++) {
      const b = this.scene.ornaments[i];
      const q = this.project(b.x, b.y, b.z, yawRad);
      const r = Math.max(3, b.radius * w * 0.23 * q.p);
      c.fillStyle = b.color;
      c.beginPath();
      c.arc(q.x, q.y, r, 0, Math.PI * 2);
      c.fill();
      halos++;
    }

    const star = smooth((t - s.reveal - 0.1) / 0.8);
    if (star > 0) {
      const q = this.project(0, treeH + 0.1, 0, yawRad);
      const r = w * 0.027 * (0.35 + 0.65 * star);
      c.fillStyle = p.gold;
      c.beginPath();
      for (let i = 0; i < 10; i++) {
        const a = -Math.PI / 2 + (i * Math.PI) / 5;
        const rr = i % 2 ? r * 0.43 : r;
        if (i === 0) c.moveTo(q.x + Math.cos(a) * rr, q.y + Math.sin(a) * rr);
        else c.lineTo(q.x + Math.cos(a) * rr, q.y + Math.sin(a) * rr);
      }
      c.closePath();
      c.fill();
      halos++;
    }

    if (s.snowOn) {
      const windVal = (s.wind || 0) / 100 + this.shakeImpulse;
      c.fillStyle = p.snow;
      for (const f of this.scene.snow) {
        let y = (f.y - t * f.speed * (1.6 + windVal)) % 5.9;
        if (y < 0) y += 5.9;
        const x = f.x + Math.sin(t * 0.55 + f.phase) * f.drift * (1 + windVal);
        const q = this.project(x, y, f.z, yawRad);
        c.globalAlpha = 0.65;
        c.beginPath();
        c.arc(q.x, q.y, Math.max(0.8, f.radius * q.u), 0, Math.PI * 2);
        c.fill();
      }
      c.globalAlpha = 1;
    }

    if (s.showTitle) {
      const a = smooth((t - s.reveal - 0.8) / 0.65);
      if (a > 0) {
        c.save();
        c.globalAlpha = a;
        c.textAlign = 'center';
        c.fillStyle = p.gold;
        c.font = `${Math.round(w * 0.037 * ((s.titleScale || 100) / 100))}px Georgia, serif`;
        c.fillText(s.title, w * 0.5, h * 0.914);
        c.fillStyle = '#c0cee5';
        c.font = `${Math.max(8, Math.round(w * 0.011))}px monospace`;
        c.fillText(s.subtitle, w * 0.5, h * 0.944);
        c.restore();
      }
    }

    return {
      points: this.scene.foliageCount + this.scene.snow.length,
      glyphs: Math.round(this.scene.foliageCount * build),
      halos,
      mode: 'CLASSIC 2.5D',
    };
  }
}

export class SceneEngine {
  constructor(canvas, settings) {
    this.canvas = canvas;
    this.settings = { ...settings };
    this.photoPoints = [];
    this.volumetric = new VolumetricEngine(canvas, this.settings);
    this.webgl = null;
    this.classic = null;
    this.webglFallbackNotified = false;
    this.fps = 60;
    this._fpsFrames = 0;
    this._fpsAccum = 0;
    this.telemetry = { points: 0, glyphs: 0, halos: 0, fps: 60, mode: 'VOLUMETRIC 3D' };
    this._ensureBackend();
  }

  _ensureBackend() {
    const mode = this.settings.renderMode || 'volumetric_3d';
    if (mode === 'webgl2_gpu') {
      if (!this.webgl) {
        this.webgl = new WebGL2GlyphEngine(this.canvas, this.settings);
        if (this.photoPoints.length) this.webgl.setPhotoPoints(this.photoPoints);
      }
      if (!this.webgl.supported) {
        return this.volumetric;
      }
      return this.webgl;
    }
    if (mode === 'classic_25d') {
      if (!this.classic) {
        this.classic = new Classic25DEngine(this.canvas, this.settings);
        if (this.photoPoints.length) this.classic.setPhotoPoints(this.photoPoints);
      }
      return this.classic;
    }
    return this.volumetric;
  }

  isWebGLAvailable() {
    if (!this.webgl) {
      this.webgl = new WebGL2GlyphEngine(this.canvas, this.settings);
    }
    return Boolean(this.webgl.supported);
  }

  resize(width, height) {
    this.canvas.width = width;
    this.canvas.height = height;
    this.volumetric.resize(width, height);
    if (this.webgl) this.webgl.resize(width, height);
    if (this.classic) this.classic.resize(width, height);
  }

  update(settings, rebuild = true) {
    this.settings = { ...settings };
    const active = this._ensureBackend();
    this.volumetric.update(this.settings, rebuild && active === this.volumetric);
    if (this.webgl) this.webgl.update(this.settings, rebuild && active === this.webgl);
    if (this.classic) this.classic.update(this.settings, rebuild && active === this.classic);
  }

  setPhotoPoints(pts) {
    this.photoPoints = Array.isArray(pts) ? pts : [];
    this.volumetric.setPhotoPoints(this.photoPoints);
    if (this.webgl) this.webgl.setPhotoPoints(this.photoPoints);
    if (this.classic) this.classic.setPhotoPoints(this.photoPoints);
  }

  triggerShake(strength = 1.15) {
    const active = this._ensureBackend();
    active.triggerShake(strength);
  }

  draw(t, dt = 0.016) {
    if (dt > 0 && dt < 1) {
      this._fpsFrames++;
      this._fpsAccum += dt;
      if (this._fpsAccum >= 0.35) {
        this.fps = Math.min(144, Math.max(1, Math.round(this._fpsFrames / this._fpsAccum)));
        this._fpsFrames = 0;
        this._fpsAccum = 0;
      }
    }
    const backend = this._ensureBackend();
    const stats = backend.draw(t, dt) || {};
    this.telemetry = {
      points: stats.points || 0,
      glyphs: stats.glyphs || 0,
      halos: stats.halos || 0,
      fps: this.fps,
      mode: stats.mode || 'VOLUMETRIC 3D',
    };
    return this.telemetry;
  }
}

export { PRESETS, PALETTES };
