/**
 * Unified 1:1 Schema & Palette System for Natal Glyph Studio 20.0.
 * Bridges Web Studio UI state and canonical Python SceneSettings v20.0 JSONs,
 * including backward-compatible migration from v1/v2/v10 configs.
 */

export const PRESET_NAMES = [
  'classic', 'aurora', 'candy', 'ice', 'evergreen', 'cinematic',
  'midnight', 'nordic', 'royal', 'ember', 'starlight', 'winter_market',
  'codedreams', 'ascii_pure', 'studio_hdri', 'crystal_fractal',
];

export const PALETTE_NAMES = [
  'classic', 'aurora', 'candy', 'ice', 'evergreen', 'codedreams', 'studio', 'crystal',
];

export const TREE_SHAPES = ['classic', 'slim', 'full', 'layered'];
export const PYTHON_RENDER_MODES = ['volumetric_3d', 'classic_25d'];
export const WEB_RENDER_MODES = ['volumetric_3d', 'webgl2_gpu', 'classic_25d'];

export const ASPECTS = {
  vertical: [720, 1280],
  square: [900, 900],
  landscape: [1280, 720],
};

const rgbHex = (r, g, b) =>
  '#' + [r, g, b].map(v => Math.max(0, Math.min(255, v | 0)).toString(16).padStart(2, '0')).join('');

const makePalette = raw => ({
  rgb: raw,
  sky: [rgbHex(...raw.sky_top), rgbHex(...raw.sky_mid), rgbHex(...raw.sky_low)],
  leaf: [rgbHex(...raw.foliage_dark), rgbHex(...raw.foliage), rgbHex(...raw.foliage_light)],
  snowLeaf: rgbHex(...raw.foliage_snow),
  bulb: rgbHex(...raw.bulb),
  hot: rgbHex(...raw.bulb_hot),
  red: rgbHex(...raw.red),
  gold: rgbHex(...raw.gold),
  silver: rgbHex(...raw.silver),
  snow: rgbHex(...raw.snow),
  ground: rgbHex(...raw.ground),
  moon: rgbHex(...raw.moon),
  aurora: rgbHex(...raw.aurora),
  cabin: rgbHex(...raw.cabin),
  trunk: rgbHex(...raw.trunk),
});

export const PALETTES = {
  classic: makePalette({
    sky_top: [3, 6, 20], sky_mid: [10, 18, 39], sky_low: [24, 39, 65],
    foliage_dark: [9, 48, 31], foliage: [18, 93, 48], foliage_light: [63, 146, 77],
    foliage_snow: [172, 204, 195], bulb: [255, 215, 129], bulb_hot: [255, 245, 204],
    red: [190, 28, 46], gold: [226, 174, 62], silver: [205, 218, 235],
    snow: [209, 225, 248], ground: [31, 47, 77], moon: [248, 238, 213],
    aurora: [64, 159, 152], cabin: [53, 36, 37], trunk: [92, 58, 36],
  }),
  aurora: makePalette({
    sky_top: [2, 9, 28], sky_mid: [6, 29, 54], sky_low: [16, 48, 75],
    foliage_dark: [7, 45, 45], foliage: [13, 105, 89], foliage_light: [73, 177, 139],
    foliage_snow: [171, 218, 212], bulb: [149, 243, 217], bulb_hot: [230, 255, 240],
    red: [224, 73, 97], gold: [245, 202, 111], silver: [195, 235, 239],
    snow: [201, 232, 248], ground: [20, 50, 76], moon: [222, 244, 244],
    aurora: [65, 220, 176], cabin: [40, 49, 57], trunk: [78, 56, 44],
  }),
  candy: makePalette({
    sky_top: [17, 4, 25], sky_mid: [35, 12, 42], sky_low: [63, 25, 53],
    foliage_dark: [39, 26, 51], foliage: [89, 49, 99], foliage_light: [159, 94, 139],
    foliage_snow: [221, 197, 226], bulb: [255, 169, 197], bulb_hot: [255, 238, 233],
    red: [232, 62, 110], gold: [255, 204, 115], silver: [229, 210, 238],
    snow: [245, 221, 244], ground: [58, 38, 75], moon: [255, 225, 222],
    aurora: [208, 112, 195], cabin: [63, 35, 53], trunk: [94, 54, 68],
  }),
  ice: makePalette({
    sky_top: [3, 9, 25], sky_mid: [10, 28, 58], sky_low: [24, 61, 97],
    foliage_dark: [11, 45, 68], foliage: [27, 91, 132], foliage_light: [93, 165, 196],
    foliage_snow: [210, 237, 249], bulb: [167, 222, 255], bulb_hot: [242, 252, 255],
    red: [178, 54, 78], gold: [205, 225, 241], silver: [210, 233, 249],
    snow: [222, 242, 255], ground: [27, 52, 85], moon: [225, 243, 255],
    aurora: [84, 176, 237], cabin: [39, 49, 68], trunk: [74, 64, 68],
  }),
  evergreen: makePalette({
    sky_top: [5, 9, 19], sky_mid: [12, 24, 31], sky_low: [25, 43, 45],
    foliage_dark: [5, 39, 23], foliage: [12, 76, 38], foliage_light: [44, 123, 62],
    foliage_snow: [145, 183, 157], bulb: [255, 192, 102], bulb_hot: [255, 238, 189],
    red: [160, 29, 35], gold: [187, 136, 45], silver: [177, 195, 185],
    snow: [187, 205, 212], ground: [23, 39, 47], moon: [234, 224, 196],
    aurora: [74, 141, 104], cabin: [42, 35, 25], trunk: [82, 51, 29],
  }),
  codedreams: makePalette({
    sky_top: [6, 9, 22], sky_mid: [14, 22, 46], sky_low: [26, 37, 68],
    foliage_dark: [11, 56, 31], foliage: [28, 116, 58], foliage_light: [88, 188, 104],
    foliage_snow: [186, 220, 208], bulb: [255, 222, 138], bulb_hot: [255, 249, 216],
    red: [208, 34, 48], gold: [242, 188, 72], silver: [218, 228, 242],
    snow: [220, 232, 248], ground: [34, 46, 74], moon: [246, 238, 218],
    aurora: [78, 156, 178], cabin: [52, 38, 38], trunk: [86, 54, 31],
  }),
  studio: makePalette({
    sky_top: [12, 10, 14], sky_mid: [24, 19, 26], sky_low: [42, 33, 38],
    foliage_dark: [8, 46, 26], foliage: [22, 102, 52], foliage_light: [78, 166, 92],
    foliage_snow: [215, 222, 216], bulb: [255, 214, 135], bulb_hot: [255, 248, 224],
    red: [198, 28, 42], gold: [244, 194, 84], silver: [232, 236, 242],
    snow: [240, 238, 236], ground: [38, 34, 40], moon: [255, 241, 216],
    aurora: [196, 146, 88], cabin: [64, 44, 36], trunk: [98, 62, 38],
  }),
  crystal: makePalette({
    sky_top: [2, 6, 18], sky_mid: [7, 20, 46], sky_low: [16, 44, 82],
    foliage_dark: [9, 38, 62], foliage: [22, 82, 126], foliage_light: [106, 188, 228],
    foliage_snow: [228, 246, 255], bulb: [182, 234, 255], bulb_hot: [248, 254, 255],
    red: [152, 84, 198], gold: [196, 228, 255], silver: [232, 246, 255],
    snow: [235, 248, 255], ground: [20, 42, 74], moon: [238, 248, 255],
    aurora: [96, 204, 255], cabin: [34, 46, 68], trunk: [66, 68, 82],
  }),
};

export function getPalette(name) {
  return PALETTES[name] || PALETTES.classic;
}

export const DEFAULT_UI_CONFIG = {
  seed: 20261206,
  presetName: 'classic',
  palette: 'classic',
  shape: 'full',
  renderMode: 'volumetric_3d',
  treeHeight: 4.55,
  width: 172,
  tiers: 9,
  density: 100,
  ornaments: 54,
  lights: 280,
  snow: 230,
  stars: 150,
  forest: 46,
  crystals: 18,
  wind: 24,
  glow: 105,
  bloom: 105,
  dof: 16,
  snowAccumulation: 32,
  yaw: -3,
  pitch: 5,
  orbitSpeed: 20,
  zoom: 100,
  reveal: 4.1,
  duration: 9.0,
  speed: 1.0,
  disperse: 0,
  quality: 'balanced',
  aspect: 'vertical',
  title: 'MERRY CHRISTMAS',
  subtitle: 'A WINTER GLYPH EXPERIENCE',
  titleScale: 100,
  snowOn: true,
  lightsOn: true,
  ornamentsOn: true,
  moon: true,
  forestOn: true,
  aurora: true,
  cabin: true,
  gifts: true,
  sleigh: false,
  showTitle: true,
  treeSnow: true,
  garland: true,
  showSnowman: false,
  showCrystals: true,
  showHud: true,
  showCodePanel: false,
  seamlessLoop: true,
  hdriLighting: false,
  pulse: true,
};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const num = (v, fallback) => {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
};

/**
 * Convert Web Studio UI config into a validated 1:1 Python SceneSettings v20.0 dictionary.
 */
export function toPythonSettings(ui = {}) {
  const c = { ...DEFAULT_UI_CONFIG, ...ui };
  const palette = PALETTE_NAMES.includes(c.palette) ? c.palette : 'classic';
  const shape = TREE_SHAPES.includes(c.shape) ? c.shape : 'full';
  const pyMode = c.renderMode === 'classic_25d' ? 'classic_25d' : 'volumetric_3d';
  const reveal = clamp(num(c.reveal, 4.1), 1.0, 18.0);
  const total = Math.max(reveal, clamp(num(c.duration, 9.0), 2.0, 30.0));
  const foliageCount = Math.round(clamp(num(c.foliageCount ?? (16800 * num(c.density, 100) / 100), 16800), 1800, 250000));
  const lights = Math.round(clamp(num(c.lights, 280), 0, 1800));
  const ornaments = Math.round(clamp(num(c.ornaments, 54), 0, 260));

  return {
    seed: Math.trunc(num(c.seed, 20261206)),
    palette,
    tree_shape: shape,
    render_mode: pyMode,
    tree_height: Number(clamp(num(c.treeHeight, 4.55), 2.8, 6.2).toFixed(3)),
    tree_width: Number(clamp(num(c.width, 172) / 100, 0.9, 2.6).toFixed(3)),
    tree_tiers: Math.round(clamp(num(c.tiers, 9), 4, 18)),
    foliage_count: foliageCount,
    light_count: lights,
    ornament_count: ornaments,
    snow_count: Math.round(clamp(num(c.snow, 230), 0, 2400)),
    star_count: Math.round(clamp(num(c.stars, 150), 0, 1200)),
    forest_count: Math.round(clamp(num(c.forest, 46), 0, 160)),
    crystal_count: Math.round(clamp(num(c.crystals, 18), 0, 160)),
    wind: Number(clamp(num(c.wind, 24) / 100, 0.0, 2.0).toFixed(3)),
    glow: Number(clamp(num(c.glow, 105) / 100, 0.0, 2.5).toFixed(3)),
    bloom_strength: Number(clamp(num(c.bloom, 105) / 100, 0.0, 2.5).toFixed(3)),
    dof_strength: Number(clamp(num(c.dof, 16) / 100, 0.0, 1.0).toFixed(3)),
    snow_accumulation: Number(clamp(num(c.snowAccumulation, 32) / 100, 0.0, 1.0).toFixed(3)),
    camera_yaw: Number(clamp(num(c.yaw, -3) * Math.PI / 180, -3.2, 3.2).toFixed(4)),
    camera_pitch: Number(clamp(num(c.pitch, 5) * Math.PI / 180, -0.5, 0.65).toFixed(4)),
    camera_orbit_speed: Number(clamp(num(c.orbitSpeed, 20) / 100, -2.0, 2.0).toFixed(3)),
    camera_zoom: Number(clamp(num(c.zoom, 100) / 100, 0.72, 1.45).toFixed(3)),
    reveal_seconds: Number(reveal.toFixed(2)),
    total_seconds: Number(total.toFixed(2)),
    title: String(c.title ?? DEFAULT_UI_CONFIG.title).slice(0, 64),
    subtitle: String(c.subtitle ?? DEFAULT_UI_CONFIG.subtitle).slice(0, 64),
    show_snow: Boolean(c.snowOn),
    show_lights: Boolean(c.lightsOn ?? lights > 0),
    show_ornaments: Boolean(c.ornamentsOn ?? ornaments > 0),
    show_moon: Boolean(c.moon),
    show_forest: Boolean(c.forestOn),
    show_aurora: Boolean(c.aurora),
    show_cabin: Boolean(c.cabin),
    show_gifts: Boolean(c.gifts),
    show_sleigh: Boolean(c.sleigh),
    show_title: Boolean(c.showTitle),
    show_snow_on_tree: Boolean(c.treeSnow),
    show_garland: Boolean(c.garland),
    show_snowman: Boolean(c.showSnowman),
    show_crystals: Boolean(c.showCrystals),
    show_hud: Boolean(c.showHud),
    show_code_panel: Boolean(c.showCodePanel),
    seamless_loop: Boolean(c.seamlessLoop),
    hdri_lighting: Boolean(c.hdriLighting),
  };
}

/**
 * Migrate any Python v10 / v20 JSON or legacy browser config into Web Studio UI state.
 */
export function fromPythonSettings(jsonObj = {}, currentUi = {}) {
  if (!jsonObj || typeof jsonObj !== 'object' || Array.isArray(jsonObj)) {
    throw new Error('A configuração JSON precisa ser um objeto válido.');
  }
  const base = { ...DEFAULT_UI_CONFIG, ...currentUi };
  const isPython = 'tree_shape' in jsonObj || 'foliage_count' in jsonObj || 'render_mode' in jsonObj || 'camera_yaw' in jsonObj;

  if (!isPython) {
    const legacy = { ...base, ...jsonObj };
    if (legacy.width <= 3.0) legacy.width = Math.round(legacy.width * 100);
    if (Math.abs(legacy.yaw) <= 3.2 && ('camera_yaw' in jsonObj)) {
      legacy.yaw = Math.round(legacy.yaw * 180 / Math.PI);
    }
    return legacy;
  }

  const foliageCount = num(jsonObj.foliage_count, 16800);
  const density = clamp(Math.round((foliageCount / 16800) * 100), 20, 300);
  const rawWind = num(jsonObj.wind, 0.24);
  const windPct = rawWind > 2.0 ? Math.round(rawWind) : Math.round(rawWind * 100);
  const rawGlow = num(jsonObj.glow, 1.05);
  const glowPct = rawGlow > 2.5 ? Math.round(rawGlow) : Math.round(rawGlow * 100);
  const rawBloom = num(jsonObj.bloom_strength, rawGlow > 2.5 ? rawGlow / 100 : rawGlow);
  const bloomPct = rawBloom > 2.5 ? Math.round(rawBloom) : Math.round(rawBloom * 100);
  const rawYaw = num(jsonObj.camera_yaw, -0.06);
  const yawDeg = Math.abs(rawYaw) > 3.2 ? Math.round(rawYaw) : Math.round(rawYaw * 180 / Math.PI);
  const rawPitch = num(jsonObj.camera_pitch, 0.08);
  const pitchDeg = Math.abs(rawPitch) > 1.2 ? Math.round(rawPitch) : Math.round(rawPitch * 180 / Math.PI);
  const rawZoom = num(jsonObj.camera_zoom, 1.0);
  const zoomPct = rawZoom > 5 ? Math.round(rawZoom) : Math.round(rawZoom * 100);

  return {
    ...base,
    seed: Math.trunc(num(jsonObj.seed, base.seed)),
    palette: PALETTE_NAMES.includes(jsonObj.palette) ? jsonObj.palette : base.palette,
    shape: TREE_SHAPES.includes(jsonObj.tree_shape) ? jsonObj.tree_shape : base.shape,
    renderMode: WEB_RENDER_MODES.includes(jsonObj.render_mode) ? jsonObj.render_mode : base.renderMode,
    treeHeight: clamp(num(jsonObj.tree_height, 4.55), 2.8, 6.2),
    width: Math.round(clamp(num(jsonObj.tree_width, 1.72), 0.9, 2.6) * 100),
    tiers: Math.round(clamp(num(jsonObj.tree_tiers, 9), 4, 18)),
    density,
    ornaments: Math.round(clamp(num(jsonObj.ornament_count, 54), 0, 260)),
    lights: Math.round(clamp(num(jsonObj.light_count, 280), 0, 1800)),
    snow: Math.round(clamp(num(jsonObj.snow_count, 230), 0, 2400)),
    stars: Math.round(clamp(num(jsonObj.star_count, 150), 0, 1200)),
    forest: Math.round(clamp(num(jsonObj.forest_count, 46), 0, 160)),
    crystals: Math.round(clamp(num(jsonObj.crystal_count, 18), 0, 160)),
    wind: clamp(windPct, 0, 200),
    glow: clamp(glowPct, 0, 250),
    bloom: clamp(bloomPct, 0, 250),
    dof: Math.round(clamp(num(jsonObj.dof_strength, 0.16), 0, 1) * 100),
    snowAccumulation: Math.round(clamp(num(jsonObj.snow_accumulation, 0.32), 0, 1) * 100),
    yaw: clamp(yawDeg, -180, 180),
    pitch: clamp(pitchDeg, -28, 37),
    orbitSpeed: Math.round(clamp(num(jsonObj.camera_orbit_speed, 0.20), -2, 2) * 100),
    zoom: clamp(zoomPct, 72, 145),
    reveal: clamp(num(jsonObj.reveal_seconds, 4.1), 1.0, 18.0),
    duration: clamp(num(jsonObj.total_seconds, 9.0), 2.0, 30.0),
    title: String(jsonObj.title ?? base.title).slice(0, 64),
    subtitle: String(jsonObj.subtitle ?? base.subtitle).slice(0, 64),
    snowOn: jsonObj.show_snow ?? base.snowOn,
    lightsOn: jsonObj.show_lights ?? base.lightsOn,
    ornamentsOn: jsonObj.show_ornaments ?? base.ornamentsOn,
    moon: jsonObj.show_moon ?? base.moon,
    forestOn: jsonObj.show_forest ?? base.forestOn,
    aurora: jsonObj.show_aurora ?? base.aurora,
    cabin: jsonObj.show_cabin ?? base.cabin,
    gifts: jsonObj.show_gifts ?? base.gifts,
    sleigh: jsonObj.show_sleigh ?? base.sleigh,
    showTitle: jsonObj.show_title ?? base.showTitle,
    treeSnow: jsonObj.show_snow_on_tree ?? base.treeSnow,
    garland: jsonObj.show_garland ?? base.garland,
    showSnowman: jsonObj.show_snowman ?? base.showSnowman,
    showCrystals: jsonObj.show_crystals ?? base.showCrystals,
    showHud: jsonObj.show_hud ?? base.showHud,
    showCodePanel: jsonObj.show_code_panel ?? base.showCodePanel,
    seamlessLoop: jsonObj.seamless_loop ?? base.seamlessLoop,
    hdriLighting: jsonObj.hdri_lighting ?? base.hdriLighting,
  };
}

/**
 * Format a live Python snippet reflecting the active composition and timeline phase.
 */
export function buildLivePythonCode(ui, elapsed = 0, telemetry = {}) {
  const py = toPythonSettings(ui);
  const phase = elapsed < 0.45
    ? 'ENVIRONMENT_INIT'
    : elapsed < py.reveal_seconds
      ? 'BOTANICAL_GROWTH'
      : elapsed < py.reveal_seconds + 0.9
        ? 'DECOR_AND_STAR'
        : 'ORBIT_HOLD';

  return [
    `# NATAL GLYPH STUDIO v20.0 · LIVE SCENE SYNC`,
    `# PHASE: ${phase} | T=${elapsed.toFixed(2)}s | ENGINE=${String(ui.renderMode || 'volumetric_3d').toUpperCase()}`,
    `from natal_glyph import SceneSettings, create_scene`,
    `from natal_glyph.render.renderer import render_poster`,
    `from natal_glyph.io.gltf import export_scene_glb`,
    ``,
    `cfg = SceneSettings(`,
    `    seed=${py.seed},`,
    `    palette="${py.palette}",`,
    `    tree_shape="${py.tree_shape}",`,
    `    render_mode="${py.render_mode}",`,
    `    tree_height=${py.tree_height}, tree_width=${py.tree_width}, tree_tiers=${py.tree_tiers},`,
    `    foliage_count=${py.foliage_count}, light_count=${py.light_count}, ornament_count=${py.ornament_count},`,
    `    snow_count=${py.snow_count}, crystal_count=${py.crystal_count}, forest_count=${py.forest_count},`,
    `    wind=${py.wind}, glow=${py.glow}, bloom_strength=${py.bloom_strength}, dof_strength=${py.dof_strength},`,
    `    snow_accumulation=${py.snow_accumulation},`,
    `    camera_yaw=${py.camera_yaw}, camera_pitch=${py.camera_pitch},`,
    `    camera_orbit_speed=${py.camera_orbit_speed}, camera_zoom=${py.camera_zoom},`,
    `    show_crystals=${py.show_crystals ? 'True' : 'False'}, show_snowman=${py.show_snowman ? 'True' : 'False'}, hdri_lighting=${py.hdri_lighting ? 'True' : 'False'},`,
    `    title=${JSON.stringify(py.title)},`,
    `    subtitle=${JSON.stringify(py.subtitle)},`,
    `)`,
    ``,
    `scene = create_scene(settings=cfg)  # -> ${telemetry.points || py.foliage_count} 3D entities`,
    `render_poster("build/output/poster-4k.png", width=2160, height=3840, time=${elapsed.toFixed(2)}, settings=cfg)`,
    `export_scene_glb("build/output/natal-glyph-scene.glb", settings=cfg)`,
  ].join('\n');
}
