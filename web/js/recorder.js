/**
 * True High-Resolution Exporter, WebM Recorder & Local Python Studio API Client.
 * - True offscreen re-render at 1080x1920 or 2160x3840 (4K UHD) without blurry upscaling
 * - Stable MediaRecorder WebM capture
 * - Local Python Bridge (/api/status, /api/render/poster, /api/export/glb, /api/export/ply)
 *   with automatic offline fallback when index.html is opened statically
 */

import { ASPECTS, toPythonSettings } from './schema.js';
import { SceneEngine } from './scene-engine.js';

export function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

/**
 * Compute exact output dimensions for HD (1080p short edge) or 4K (2160p short edge)
 * respecting the active aspect ratio (9:16, 1:1, or 16:9).
 */
export function resolveExportDimensions(aspect = 'vertical', tier = 'hd') {
  const [bw, bh] = ASPECTS[aspect] || ASPECTS.vertical;
  const shortEdge = tier === '4k' ? 2160 : 1080;
  if (bw <= bh) {
    const w = shortEdge;
    const h = Math.round(((w * bh) / bw) / 2) * 2;
    return [w, h];
  }
  const h = shortEdge;
  const w = Math.round(((h * bw) / bh) / 2) * 2;
  return [w, h];
}

/**
 * Re-render the scene from scratch on a dedicated offscreen canvas at true target resolution.
 */
export async function exportTrueHiResPng({
  config,
  elapsed,
  tier = 'hd',
  photoPoints = [],
}) {
  const [w, h] = resolveExportDimensions(config.aspect, tier);
  const offscreen = document.createElement('canvas');
  offscreen.width = w;
  offscreen.height = h;

  const hiConfig = {
    ...config,
    quality: tier === '4k' ? 'ultra' : 'balanced',
  };
  const offEngine = new SceneEngine(offscreen, hiConfig);
  if (photoPoints && photoPoints.length > 0) {
    offEngine.setPhotoPoints(photoPoints);
  }
  offEngine.resize(w, h);
  offEngine.draw(elapsed, 0);

  const blob = await new Promise(resolve => offscreen.toBlob(resolve, 'image/png'));
  if (!blob) throw new Error('Falha ao codificar imagem PNG em alta resolução.');
  const filename = `natal-glyph-${config.aspect}-${w}x${h}.png`;
  triggerBlobDownload(blob, filename);
  return { width: w, height: h, filename };
}

/**
 * Probe local Python Studio API availability (`tools/studio/run_studio.py`).
 */
export async function checkPythonApiStatus() {
  if (typeof window !== 'undefined' && window.location.protocol === 'file:') {
    return { online: false };
  }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 1400);
  try {
    const res = await fetch('/api/status', { signal: ctrl.signal, cache: 'no-store' });
    if (!res.ok) return { online: false };
    const data = await res.json();
    return { online: true, ...data };
  } catch {
    return { online: false };
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Request a 4K or HD Master PNG rendered by the Python Pillow/NumPy backend,
 * falling back seamlessly to true client-side 4K offscreen rendering if offline.
 */
export async function exportPosterViaApiOrFallback({
  config,
  elapsed,
  tier = '4k',
  photoPoints = [],
}) {
  const [width, height] = resolveExportDimensions(config.aspect, tier);
  const pySettings = toPythonSettings(config);

  try {
    const res = await fetch('/api/render/poster', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ settings: pySettings, width, height, time: Number(elapsed.toFixed(3)) }),
    });
    if (res.ok && (res.headers.get('content-type') || '').includes('image/png')) {
      const blob = await res.blob();
      const filename = `natal-glyph-master-${width}x${height}.png`;
      triggerBlobDownload(blob, filename);
      return { source: 'python', width, height, filename };
    }
  } catch {
    // Offline fallback below
  }

  const local = await exportTrueHiResPng({ config, elapsed, tier, photoPoints });
  return { source: 'browser', ...local };
}

/**
 * Export binary .glb or colored .ply scene via local Python Studio API.
 */
export async function export3DAssetViaApi(kind, config) {
  const endpoint = kind === 'ply' ? '/api/export/ply' : '/api/export/glb';
  const ext = kind === 'ply' ? 'ply' : 'glb';
  const pySettings = toPythonSettings(config);

  const res = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ settings: pySettings }),
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errJson = await res.json();
      if (errJson.error) detail = errJson.error;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }

  const blob = await res.blob();
  const filename = `natal-glyph-scene-${config.palette}.${ext}`;
  triggerBlobDownload(blob, filename);
  return { filename, bytes: blob.size };
}

/**
 * Stable Canvas WebM Video Recorder wrapper.
 */
export class CanvasVideoRecorder {
  constructor(canvas) {
    this.canvas = canvas;
    this.recording = false;
    this.recorder = null;
    this.stream = null;
    this.chunks = [];
  }

  start({ fps = 30, bps = 14000000, onStop, onError } = {}) {
    if (this.recording) return false;
    if (!this.canvas.captureStream || typeof window.MediaRecorder === 'undefined') {
      onError?.('Este navegador não oferece gravação MediaRecorder.');
      return false;
    }
    const mime = [
      'video/webm;codecs=vp9',
      'video/webm;codecs=vp8',
      'video/webm',
    ].find(m => MediaRecorder.isTypeSupported(m));
    if (!mime) {
      onError?.('Codec WebM indisponível neste navegador.');
      return false;
    }

    this.chunks = [];
    this.stream = this.canvas.captureStream(fps);
    this.recorder = new MediaRecorder(this.stream, {
      mimeType: mime,
      videoBitsPerSecond: bps,
    });
    this.recorder.ondataavailable = e => {
      if (e.data && e.data.size > 0) this.chunks.push(e.data);
    };
    this.recorder.onstop = () => {
      const blob = new Blob(this.chunks, { type: mime });
      const filename = `natal-glyph-studio-v20-${Date.now()}.webm`;
      triggerBlobDownload(blob, filename);
      this.stream?.getTracks().forEach(t => t.stop());
      this.recording = false;
      onStop?.(filename);
    };
    this.recorder.start(250);
    this.recording = true;
    return true;
  }

  stop() {
    if (this.recording && this.recorder && this.recorder.state !== 'inactive') {
      this.recorder.stop();
    }
  }
}
