import { SceneEngine, PRESETS } from './scene-engine.js';
import {
  ASPECTS,
  DEFAULT_UI_CONFIG,
  toPythonSettings,
  fromPythonSettings,
  buildLivePythonCode,
} from './schema.js';
import {
  attachViewportInteractions,
  animateDisperseToggle,
  imageFileToGlyphCloud,
} from './interactions.js';
import {
  CanvasVideoRecorder,
  checkPythonApiStatus,
  exportTrueHiResPng,
  exportPosterViaApiOrFallback,
  export3DAssetViaApi,
  triggerBlobDownload,
} from './recorder.js';

const STORAGE_KEY = 'natal-glyph-studio-v20';
const $ = id => document.getElementById(id);

const state = {
  playing: true,
  elapsed: 0,
  last: 0,
  frameCounter: 0,
  loop: true,
  scrubbing: false,
  toastTimer: null,
  apiOnline: false,
  photoPoints: [],
  lastCodeTick: 0,
};

let config = { ...DEFAULT_UI_CONFIG };
const canvas = $('scene');
const engine = new SceneEngine(canvas, config);
const videoRecorder = new CanvasVideoRecorder(canvas);

function notify(message) {
  const el = $('toast');
  el.textContent = message;
  el.classList.add('visible');
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => el.classList.remove('visible'), 2700);
}

function formatTime(t) {
  return `00:${String(Math.floor(t)).padStart(2, '0')}.${Math.floor((t % 1) * 10)}`;
}

function updateHud(telemetry = engine.telemetry) {
  const show = Boolean(config.showHud);
  $('telemetry-hud').classList.toggle('hidden', !show);
  $('hud-toggle-button').classList.toggle('active', show);
  if (show) {
    $('hud-mode').textContent = telemetry.mode || 'VOLUMETRIC 3D';
    $('hud-fps').textContent = `${telemetry.fps || 60} FPS`;
    $('hud-points').textContent = Number(telemetry.points || 0).toLocaleString('en-US');
    $('hud-glyphs').textContent = Number(telemetry.glyphs || 0).toLocaleString('en-US');
    $('hud-halos').textContent = Number(telemetry.halos || 0).toLocaleString('en-US');
    $('hud-frame').textContent = String(state.frameCounter % 10000).padStart(4, '0');
    $('hud-wind').textContent = (config.wind / 100).toFixed(2);
    $('hud-bloom').textContent = (config.bloom / 100).toFixed(2);
    $('hud-seed').textContent = String(config.seed);
  }

  const showCode = Boolean(config.showCodePanel);
  $('code-drawer').classList.toggle('hidden', !showCode);
  $('code-toggle-button').classList.toggle('active', showCode);
  if (showCode) {
    const now = performance.now();
    if (now - state.lastCodeTick > 160) {
      state.lastCodeTick = now;
      $('live-code-content').textContent = buildLivePythonCode(config, state.elapsed, telemetry);
    }
  }
}

function updateReadouts() {
  const nearestSpeed = [0.5, 0.75, 1, 1.25, 1.5, 2].reduce(
    (a, b) => (Math.abs(b - config.speed) < Math.abs(a - config.speed) ? b : a),
    1
  );
  $('speed').value = String(nearestSpeed);
  $('density-value').textContent = `${config.density}%`;
  $('tiers-value').textContent = String(config.tiers);
  $('tree-width-value').textContent = (config.width / 100).toFixed(2);
  $('snow-accumulation-value').textContent = `${config.snowAccumulation}%`;
  $('ornaments-value').textContent = String(config.ornaments);
  $('lights-value').textContent = String(config.lights);
  $('glow-value').textContent = `${config.glow}%`;
  $('yaw-value').textContent = `${config.yaw < 0 ? '−' : ''}${Math.abs(config.yaw)}°`;
  $('pitch-value').textContent = `${config.pitch < 0 ? '−' : ''}${Math.abs(config.pitch)}°`;
  $('orbit-speed-value').textContent = `${(config.orbitSpeed / 100).toFixed(2)} rad/s`;
  $('zoom-value').textContent = `${config.zoom}%`;
  $('bloom-value').textContent = `${config.bloom}%`;
  $('dof-value').textContent = `${config.dof}%`;
  $('snow-value').textContent = String(config.snow);
  $('crystals-value').textContent = String(config.crystals);
  $('wind-value').textContent = `${config.wind}%`;
  $('forest-value').textContent = String(config.forest);
  $('reveal-value').textContent = `${config.reveal.toFixed(1)} s`;
  $('duration-value').textContent = `${config.duration.toFixed(1)} s`;
  $('speed2-value').textContent = `${config.speed.toFixed(2)}×`;
  $('disperse-value').textContent = `${config.disperse}%`;
  $('title-size-value').textContent = `${config.titleScale}%`;

  $('disperse-button').classList.toggle('active', config.disperse > 5);
  $('timeline').max = String(config.duration);
  state.elapsed = Math.min(state.elapsed, config.duration);
  $('timeline').value = String(state.elapsed);
  $('timeline-readout').textContent = `${state.elapsed.toFixed(1).padStart(4, '0')} / ${config.duration.toFixed(1)} SEC`;
}

function readUI() {
  const duration = Math.max(2, Number($('duration').value) || 9);
  const reveal = Math.min(duration, Math.max(1, (Number($('reveal').value) || 41) / 10));
  $('reveal').value = String(Math.round(reveal * 10));

  return {
    ...config,
    seed: Math.trunc(Number($('seed-input').value) || 20261206),
    palette: $('palette-select').value,
    shape: $('tree-shape').value,
    renderMode: $('render-mode').value,
    density: Number($('density').value),
    tiers: Number($('tiers').value),
    width: Number($('tree-width').value),
    snowAccumulation: Number($('snow-accumulation').value),
    ornaments: Number($('ornaments').value),
    lights: Number($('lights').value),
    glow: Number($('glow').value),
    yaw: Number($('yaw').value),
    pitch: Number($('pitch').value),
    orbitSpeed: Number($('orbit-speed').value),
    zoom: Number($('zoom').value),
    bloom: Number($('bloom').value),
    dof: Number($('dof').value),
    snow: Number($('snow').value),
    crystals: Number($('crystals').value),
    wind: Number($('wind').value),
    forest: Number($('forest').value),
    reveal,
    duration,
    speed: Number($('speed2').value) / 100,
    disperse: Number($('disperse').value),
    quality: $('quality').value,
    aspect: $('aspect').value,
    aurora: $('aurora-toggle').checked,
    cabin: $('cabin-toggle').checked,
    sleigh: $('sleigh-toggle').checked,
    moon: $('moon-toggle').checked,
    forestOn: $('forest-toggle').checked,
    snowOn: $('snow-toggle').checked,
    treeSnow: $('tree-snow-toggle').checked,
    garland: $('garland-toggle').checked,
    gifts: $('gifts-toggle').checked,
    showSnowman: $('snowman-toggle').checked,
    showCrystals: $('crystals-toggle').checked,
    hdriLighting: $('hdri-toggle').checked,
    pulse: $('pulse-toggle').checked,
    seamlessLoop: $('loop-toggle').checked,
    showTitle: $('title-toggle').checked,
    title: $('title-text').value,
    subtitle: $('subtitle-text').value,
    titleScale: Number($('title-size').value),
  };
}

function applyAspect() {
  const [w, h] = ASPECTS[config.aspect] || ASPECTS.vertical;
  let dims =
    config.quality === 'performance'
      ? [Math.round(w * 0.68), Math.round(h * 0.68)]
      : config.quality === 'ultra'
        ? [Math.round(w * 1.25), Math.round(h * 1.25)]
        : [w, h];
  dims = dims.map(n => Math.max(2, Math.round(n / 2) * 2));
  canvas.style.aspectRatio = `${w}/${h}`;
  canvas.style.height =
    config.aspect === 'landscape'
      ? 'min(58vh,620px)'
      : config.aspect === 'square'
        ? 'min(68vh,720px)'
        : 'min(75vh,850px)';
  engine.resize(dims[0], dims[1]);
  $('resolution-label').textContent = `${dims[0]} × ${dims[1]}`;
}

function writeUI(nextConfig, activePresetName = null) {
  config = { ...DEFAULT_UI_CONFIG, ...nextConfig };
  if (activePresetName) config.presetName = activePresetName;

  if (config.renderMode === 'webgl2_gpu' && !engine.isWebGLAvailable()) {
    config.renderMode = 'volumetric_3d';
    notify('WebGL2 indisponível neste dispositivo — usando Volumetric 3D.');
  }

  $('seed-input').value = String(config.seed);
  $('palette-select').value = config.palette;
  $('tree-shape').value = config.shape;
  $('render-mode').value = config.renderMode;
  $('density').value = String(config.density);
  $('tiers').value = String(config.tiers);
  $('tree-width').value = String(config.width);
  $('snow-accumulation').value = String(config.snowAccumulation);
  $('ornaments').value = String(config.ornaments);
  $('lights').value = String(config.lights);
  $('glow').value = String(config.glow);
  $('yaw').value = String(config.yaw);
  $('pitch').value = String(config.pitch);
  $('orbit-speed').value = String(config.orbitSpeed);
  $('zoom').value = String(config.zoom);
  $('bloom').value = String(config.bloom);
  $('dof').value = String(config.dof);
  $('snow').value = String(config.snow);
  $('crystals').value = String(config.crystals);
  $('wind').value = String(config.wind);
  $('forest').value = String(config.forest);
  $('reveal').value = String(Math.round(config.reveal * 10));
  $('duration').value = String(config.duration);
  $('speed2').value = String(Math.round(config.speed * 100));
  $('disperse').value = String(config.disperse);
  $('title-text').value = config.title;
  $('subtitle-text').value = config.subtitle;
  $('title-size').value = String(config.titleScale);
  $('aspect').value = config.aspect;
  $('quality').value = config.quality;

  $('aurora-toggle').checked = Boolean(config.aurora);
  $('cabin-toggle').checked = Boolean(config.cabin);
  $('sleigh-toggle').checked = Boolean(config.sleigh);
  $('moon-toggle').checked = Boolean(config.moon);
  $('forest-toggle').checked = Boolean(config.forestOn);
  $('snow-toggle').checked = Boolean(config.snowOn);
  $('tree-snow-toggle').checked = Boolean(config.treeSnow);
  $('garland-toggle').checked = Boolean(config.garland);
  $('gifts-toggle').checked = Boolean(config.gifts);
  $('snowman-toggle').checked = Boolean(config.showSnowman);
  $('crystals-toggle').checked = Boolean(config.showCrystals);
  $('hdri-toggle').checked = Boolean(config.hdriLighting);
  $('pulse-toggle').checked = Boolean(config.pulse);
  $('loop-toggle').checked = Boolean(config.seamlessLoop);
  $('title-toggle').checked = Boolean(config.showTitle);

  state.loop = Boolean(config.seamlessLoop);
  $('loop-button').classList.toggle('active', state.loop);
  $('loop-button').textContent = state.loop ? '↻ LOOP ON' : '↻ LOOP OFF';

  document.querySelectorAll('.preset-card').forEach(btn => {
    btn.classList.toggle('selected', btn.dataset.preset === config.presetName);
  });

  updateReadouts();
  applyAspect();
  engine.update(config, true);
  const stats = engine.draw(state.elapsed, 0);
  updateHud(stats);
}

let rebuildTimer = null;
function scheduleRebuild() {
  config = readUI();
  updateReadouts();
  clearTimeout(rebuildTimer);
  rebuildTimer = setTimeout(() => {
    engine.update(config, true);
    const stats = engine.draw(state.elapsed, 0);
    updateHud(stats);
  }, 95);
}

function bindRange(id, needsRebuild = false) {
  $(id).addEventListener('input', () => {
    if (needsRebuild) {
      scheduleRebuild();
    } else {
      config = readUI();
      updateReadouts();
      engine.update(config, false);
      if (!state.playing) updateHud(engine.draw(state.elapsed, 0));
    }
  });
}

[
  'density', 'tiers', 'tree-width', 'snow-accumulation',
  'ornaments', 'lights', 'snow', 'crystals', 'forest',
].forEach(id => bindRange(id, true));

[
  'glow', 'yaw', 'pitch', 'orbit-speed', 'zoom', 'bloom',
  'dof', 'wind', 'reveal', 'duration', 'speed2', 'disperse', 'title-size',
].forEach(id => bindRange(id, false));

['palette-select', 'tree-shape', 'render-mode', 'quality', 'aspect'].forEach(id => {
  $(id).addEventListener('change', () => {
    config = readUI();
    if (id === 'render-mode' && config.renderMode === 'webgl2_gpu' && !engine.isWebGLAvailable()) {
      config.renderMode = 'volumetric_3d';
      $('render-mode').value = 'volumetric_3d';
      notify('WebGL2 indisponível — mantendo motor Volumetric 3D.');
    }
    if (id === 'quality' || id === 'aspect') applyAspect();
    engine.update(config, true);
    updateReadouts();
    updateHud(engine.draw(state.elapsed, 0));
  });
});

$('seed-input').addEventListener('change', () => scheduleRebuild());
$('speed').addEventListener('change', () => {
  $('speed2').value = String(Math.round(Number($('speed').value) * 100));
  config = readUI();
  updateReadouts();
});

['title-text', 'subtitle-text'].forEach(id => {
  $(id).addEventListener('input', () => {
    config = readUI();
    engine.update(config, false);
    if (!state.playing) updateHud(engine.draw(state.elapsed, 0));
  });
});

const rebuildToggles = new Set([
  'tree-snow-toggle', 'garland-toggle', 'gifts-toggle', 'snowman-toggle', 'crystals-toggle',
]);
[
  'aurora-toggle', 'cabin-toggle', 'sleigh-toggle', 'moon-toggle',
  'forest-toggle', 'snow-toggle', 'tree-snow-toggle', 'garland-toggle',
  'gifts-toggle', 'snowman-toggle', 'crystals-toggle', 'hdri-toggle',
  'pulse-toggle', 'loop-toggle', 'title-toggle',
].forEach(id => {
  $(id).addEventListener('change', () => {
    config = readUI();
    if (id === 'loop-toggle') {
      state.loop = config.seamlessLoop;
      $('loop-button').classList.toggle('active', state.loop);
      $('loop-button').textContent = state.loop ? '↻ LOOP ON' : '↻ LOOP OFF';
    }
    engine.update(config, rebuildToggles.has(id));
    updateHud(engine.draw(state.elapsed, 0));
  });
});

// Inspector tabs & 16 curated presets
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x === tab));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.dataset.panel === tab.dataset.tab));
  });
});

document.querySelectorAll('.preset-card').forEach(btn => {
  btn.addEventListener('click', () => {
    const name = btn.dataset.preset;
    const chosen = PRESETS[name];
    if (!chosen) return;
    writeUI(
      {
        ...DEFAULT_UI_CONFIG,
        ...chosen,
        renderMode: config.renderMode,
        aspect: config.aspect,
        quality: config.quality,
        showHud: config.showHud,
        showCodePanel: config.showCodePanel,
      },
      name
    );
    notify(`Preset "${name}" aplicado.`);
  });
});

// HUD & Code-Sync Drawer toggles
function toggleHud() {
  config.showHud = !config.showHud;
  updateHud(engine.telemetry);
}

function toggleCodeDrawer() {
  config.showCodePanel = !config.showCodePanel;
  state.lastCodeTick = 0;
  updateHud(engine.telemetry);
}

$('hud-toggle-button').addEventListener('click', toggleHud);
$('code-toggle-button').addEventListener('click', toggleCodeDrawer);
$('close-code-button').addEventListener('click', toggleCodeDrawer);
$('copy-code-button').addEventListener('click', async () => {
  const code = buildLivePythonCode(config, state.elapsed, engine.telemetry);
  try {
    await navigator.clipboard.writeText(code);
    notify('Código Python SceneSettings v20.0 copiado!');
  } catch {
    notify('Copie o código selecionando-o no painel.');
  }
});

// Interactive 3D Viewport Orbit, Shake Snowglobe, Disperse & Photo-to-Glyph
attachViewportInteractions({
  canvas,
  getConfig: () => config,
  onCameraChange: patch => {
    if (patch.yaw !== undefined) {
      config.yaw = patch.yaw;
      $('yaw').value = String(patch.yaw);
    }
    if (patch.pitch !== undefined) {
      config.pitch = patch.pitch;
      $('pitch').value = String(patch.pitch);
    }
    if (patch.zoom !== undefined) {
      config.zoom = patch.zoom;
      $('zoom').value = String(patch.zoom);
    }
    updateReadouts();
    engine.update(config, config.renderMode === 'classic_25d');
    if (!state.playing) updateHud(engine.draw(state.elapsed, 0));
  },
});

function triggerSnowglobeShake() {
  engine.triggerShake(1.3);
  const boosted = Math.min(100, (Number(config.snowAccumulation) || 32) + 6);
  if (boosted !== config.snowAccumulation) {
    config.snowAccumulation = boosted;
    $('snow-accumulation').value = String(boosted);
    updateReadouts();
    scheduleRebuild();
  }
  if (!state.playing) updateHud(engine.draw(state.elapsed, 0.016));
  notify('Globo de neve agitado! Turbulência e acúmulo ativados.');
}

$('shake-button').addEventListener('click', triggerSnowglobeShake);
$('disperse-button').addEventListener('click', () => {
  animateDisperseToggle({
    getCurrent: () => config.disperse,
    onStep: val => {
      config.disperse = val;
      $('disperse').value = String(val);
      updateReadouts();
      engine.update(config, false);
      if (!state.playing) updateHud(engine.draw(state.elapsed, 0));
    },
  });
});

const openPhotoPicker = () => $('photo-file').click();
$('photo-glyph-button').addEventListener('click', openPhotoPicker);
$('upload-photo-button').addEventListener('click', openPhotoPicker);
$('clear-photo-button').addEventListener('click', () => {
  state.photoPoints = [];
  engine.setPhotoPoints([]);
  updateHud(engine.draw(state.elapsed, 0));
  notify('Medalhão Photo-to-Glyph removido.');
});

$('photo-file').addEventListener('change', async e => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const pts = await imageFileToGlyphCloud(file, { cols: 42, rows: 42 });
    state.photoPoints = pts;
    engine.setPhotoPoints(pts);
    updateHud(engine.draw(state.elapsed, 0));
    notify(`Photo-to-Glyph injetou ${pts.length.toLocaleString('en-US')} glifos 3D na cena!`);
  } catch (err) {
    notify(err.message || 'Erro ao converter imagem em glifos.');
  }
  e.target.value = '';
});

// Transport & Timeline
function setPlaying(value) {
  state.playing = value;
  $('play-button').textContent = value ? 'Ⅱ' : '▶';
  $('play-button').setAttribute('aria-label', value ? 'Pausar' : 'Continuar');
  $('render-status').textContent = value
    ? 'LIVE RENDER · DRAG TO ORBIT · SCROLL TO ZOOM'
    : 'PAUSED · DRAG TO ORBIT IN 3D';
}

$('play-button').addEventListener('click', () => setPlaying(!state.playing));
$('restart-button').addEventListener('click', () => {
  state.elapsed = 0;
  setPlaying(true);
});
$('step-button').addEventListener('click', () => {
  state.elapsed = Math.min(config.duration, state.elapsed + 1 / 24);
  state.frameCounter++;
  updateHud(engine.draw(state.elapsed, 1 / 24));
  updateReadouts();
});
$('loop-button').addEventListener('click', () => {
  state.loop = !state.loop;
  config.seamlessLoop = state.loop;
  $('loop-toggle').checked = state.loop;
  $('loop-button').classList.toggle('active', state.loop);
  $('loop-button').textContent = state.loop ? '↻ LOOP ON' : '↻ LOOP OFF';
});

$('timeline').addEventListener('pointerdown', () => {
  state.scrubbing = true;
  setPlaying(false);
});
$('timeline').addEventListener('input', e => {
  state.elapsed = Number(e.target.value);
  updateHud(engine.draw(state.elapsed, 0));
  $('timecode').textContent = formatTime(state.elapsed);
  $('timeline-readout').textContent = `${state.elapsed.toFixed(1).padStart(4, '0')} / ${config.duration.toFixed(1)} SEC`;
});
$('timeline').addEventListener('change', () => {
  state.scrubbing = false;
});

function loop(now) {
  if (!state.last) state.last = now;
  const dt = Math.min(0.05, (now - state.last) / 1000);
  state.last = now;
  if (state.playing && !state.scrubbing) {
    state.elapsed += dt * config.speed;
    if (state.elapsed > config.duration) {
      if (state.loop) {
        state.elapsed %= config.duration;
      } else {
        state.elapsed = config.duration;
        setPlaying(false);
      }
    }
    state.frameCounter++;
    const stats = engine.draw(state.elapsed, dt);
    $('timeline').value = String(state.elapsed);
    $('timecode').textContent = formatTime(state.elapsed);
    $('timeline-readout').textContent = `${state.elapsed.toFixed(1).padStart(4, '0')} / ${config.duration.toFixed(1)} SEC`;
    updateHud(stats);
  }
  requestAnimationFrame(loop);
}

// Exports: True Hi-Res PNG (1080p & 4K), WebM Video, JSON v20 & Python Bridge API
async function handleBrowserPngExport(buttonEl, labelText, tier) {
  buttonEl.disabled = true;
  buttonEl.textContent = 'RENDERIZANDO…';
  try {
    const res = await exportTrueHiResPng({
      config: readUI(),
      elapsed: state.elapsed,
      tier,
      photoPoints: state.photoPoints,
    });
    notify(`PNG ${res.width}×${res.height} exportado com geometria real!`);
  } catch (err) {
    notify(err.message || 'Falha ao exportar PNG.');
  } finally {
    buttonEl.disabled = false;
    buttonEl.textContent = labelText;
  }
}

$('export-png').addEventListener('click', () =>
  handleBrowserPngExport($('export-png'), 'PNG 1080P ↗', 'hd')
);
$('export-png-4k').addEventListener('click', () =>
  handleBrowserPngExport($('export-png-4k'), 'PNG 4K UHD ↗', '4k')
);

$('api-poster-button').addEventListener('click', async () => {
  const btn = $('api-poster-button');
  btn.disabled = true;
  $('api-poster-status').textContent = 'RENDERIZANDO 4K…';
  try {
    const res = await exportPosterViaApiOrFallback({
      config: readUI(),
      elapsed: state.elapsed,
      tier: '4k',
      photoPoints: state.photoPoints,
    });
    $('api-poster-status').textContent = res.source === 'python' ? 'MASTER PYTHON SALVO' : '4K BROWSER SALVO';
    notify(
      res.source === 'python'
        ? `Master 4K (${res.width}×${res.height}) renderizado pelo Python!`
        : `Servidor Python offline — PNG 4K (${res.width}×${res.height}) gerado no navegador.`
    );
  } catch (err) {
    $('api-poster-status').textContent = 'ERRO';
    notify(err.message || 'Falha na exportação 4K.');
  } finally {
    btn.disabled = false;
  }
});

async function handleApi3DExport(kind, buttonId) {
  const btn = $(buttonId);
  const original = btn.textContent;
  btn.disabled = true;
  btn.textContent = 'GERANDO…';
  try {
    const out = await export3DAssetViaApi(kind, readUI());
    notify(`Arquivo 3D ${out.filename} exportado via Python Studio API!`);
  } catch {
    notify(`Inicie tools/studio/run_studio.py para exportar .${kind.toUpperCase()} direto pelo navegador.`);
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
}

$('api-glb-button').addEventListener('click', () => handleApi3DExport('glb', 'api-glb-button'));
$('api-ply-button').addEventListener('click', () => handleApi3DExport('ply', 'api-ply-button'));

$('record-button').addEventListener('click', () => {
  if (videoRecorder.recording) {
    videoRecorder.stop();
    return;
  }
  const ok = videoRecorder.start({
    fps: 30,
    onStop: () => {
      $('record-button').textContent = 'INICIAR GRAVAÇÃO ↗';
      $('record-status').textContent = 'WEBM SALVO';
      notify('Vídeo WebM exportado com sucesso.');
    },
    onError: msg => notify(msg),
  });
  if (ok) {
    $('record-button').textContent = 'PARAR E SALVAR ↗';
    $('record-status').textContent = 'GRAVANDO 30 FPS…';
    notify('Gravação WebM iniciada.');
  }
});

// Save & Load 1:1 Python SceneSettings v20 JSON (with full v10/v20 migration)
$('save-config').addEventListener('click', () => {
  config = readUI();
  const payload = toPythonSettings(config);
  const blob = new Blob([JSON.stringify(payload, null, 2) + '\n'], { type: 'application/json' });
  triggerBlobDownload(blob, `natal-glyph-${config.palette}-v20.json`);
  notify('JSON SceneSettings v20.0 salvo (100% compatível com Python CLI).');
});

$('load-config').addEventListener('click', () => $('config-file').click());
$('config-file').addEventListener('change', async e => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const raw = JSON.parse(await file.text());
    const migrated = fromPythonSettings(raw, config);
    writeUI(migrated);
    notify('Configuração JSON migrada e aplicada com sucesso.');
  } catch (err) {
    notify(`JSON inválido: ${err.message}`);
  }
  e.target.value = '';
});

$('reset-button').addEventListener('click', () => {
  state.photoPoints = [];
  engine.setPhotoPoints([]);
  writeUI(DEFAULT_UI_CONFIG, 'classic');
  notify('Composição restaurada ao padrão v20.0.');
});

$('fullscreen-button').addEventListener('click', () => {
  const stage = $('stage-wrap');
  if (!document.fullscreenElement) stage.requestFullscreen?.();
  else document.exitFullscreen?.();
});

$('help-button').addEventListener('click', () => $('help-dialog').showModal());
$('close-help').addEventListener('click', () => $('help-dialog').close());

document.addEventListener('keydown', e => {
  const tag = document.activeElement?.tagName || '';
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag)) return;
  const k = e.key.toLowerCase();
  if (e.code === 'Space') {
    e.preventDefault();
    setPlaying(!state.playing);
  } else if (k === 'r') {
    state.elapsed = 0;
    setPlaying(true);
  } else if (k === 'f') {
    $('fullscreen-button').click();
  } else if (k === 'h') {
    toggleHud();
  } else if (k === 'c') {
    toggleCodeDrawer();
  } else if (k === 's') {
    triggerSnowglobeShake();
  } else if (e.key === 'ArrowRight') {
    state.elapsed = Math.min(config.duration, state.elapsed + 0.1);
    updateHud(engine.draw(state.elapsed, 0));
  } else if (e.key === 'ArrowLeft') {
    state.elapsed = Math.max(0, state.elapsed - 0.1);
    updateHud(engine.draw(state.elapsed, 0));
  }
});

// Persist compact studio state in localStorage
try {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {
    writeUI(fromPythonSettings(JSON.parse(saved), DEFAULT_UI_CONFIG));
  } else {
    writeUI(DEFAULT_UI_CONFIG, 'classic');
  }
} catch {
  writeUI(DEFAULT_UI_CONFIG, 'classic');
}

setInterval(() => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(readUI()));
  } catch {
    // ignore storage quota errors
  }
}, 4500);

// Detect local Python Studio API server (`tools/studio/run_studio.py`)
checkPythonApiStatus().then(info => {
  state.apiOnline = Boolean(info.online);
  $('api-status-badge').classList.toggle('online', state.apiOnline);
  $('api-status-text').textContent = state.apiOnline
    ? `PYTHON API v${info.version || '20.0'}`
    : 'STATIC / OFFLINE';
});

$('loading-indicator').style.display = 'none';
requestAnimationFrame(loop);
