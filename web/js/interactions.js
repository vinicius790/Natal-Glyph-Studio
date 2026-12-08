/**
 * Interactive 3D Viewport & Creative Toybox Controllers for Natal Glyph Studio 20.0:
 * - Pointer drag on viewport to orbit 3D camera (yaw & pitch)
 * - Wheel scroll on viewport to adjust composition zoom
 * - Shake Snowglobe turbulence impulse + gradual snow accumulation boost
 * - Animated Disperse / Assemble toggle & slider sync
 * - Client-side Image / Photo-to-Glyph 3D Medallion & Cloud Converter (100% offline FileReader/Canvas)
 */

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

export function attachViewportInteractions({
  canvas,
  getConfig,
  onCameraChange,
}) {
  let dragging = false;
  let startX = 0;
  let startY = 0;
  let baseYaw = 0;
  let basePitch = 0;

  canvas.addEventListener('pointerdown', e => {
    dragging = true;
    startX = e.clientX;
    startY = e.clientY;
    const cfg = getConfig();
    baseYaw = Number(cfg.yaw) || 0;
    basePitch = Number(cfg.pitch) || 0;
    canvas.setPointerCapture?.(e.pointerId);
    canvas.classList.add('is-dragging');
  });

  canvas.addEventListener('pointermove', e => {
    if (!dragging) return;
    const dx = e.clientX - startX;
    const dy = e.clientY - startY;
    const nextYaw = clamp(Math.round(baseYaw + dx * 0.42), -180, 180);
    const nextPitch = clamp(Math.round(basePitch - dy * 0.22), -28, 37);
    onCameraChange({ yaw: nextYaw, pitch: nextPitch });
  });

  const endDrag = e => {
    if (!dragging) return;
    dragging = false;
    canvas.releasePointerCapture?.(e.pointerId);
    canvas.classList.remove('is-dragging');
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  canvas.addEventListener(
    'wheel',
    e => {
      e.preventDefault();
      const cfg = getConfig();
      const step = e.deltaY > 0 ? -4 : 4;
      const nextZoom = clamp((Number(cfg.zoom) || 100) + step, 72, 145);
      onCameraChange({ zoom: nextZoom });
    },
    { passive: false }
  );
}

/**
 * Smoothly animate Disperse <-> Assemble between 0% and 100%.
 */
export function animateDisperseToggle({ getCurrent, onStep }) {
  const startVal = Number(getCurrent()) || 0;
  const target = startVal > 35 ? 0 : 100;
  const startTime = performance.now();
  const duration = 820;

  function tick(now) {
    const u = clamp((now - startTime) / duration, 0, 1);
    const eased = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    const value = Math.round(startVal + (target - startVal) * eased);
    onStep(value);
    if (u < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return target;
}

/**
 * Convert any user-selected local image file into a 3D volumetric glyph medallion / cloud
 * hanging in front/around the tree canopy — 100% client-side, zero network requests.
 */
export async function imageFileToGlyphCloud(file, options = {}) {
  const maxCols = options.cols || 40;
  const maxRows = options.rows || 40;
  const bitmapUrl = URL.createObjectURL(file);

  try {
    const img = await new Promise((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error('Não foi possível decodificar a imagem selecionada.'));
      el.src = bitmapUrl;
    });

    const aspect = img.width / Math.max(1, img.height);
    const cols = aspect >= 1 ? maxCols : Math.max(16, Math.round(maxCols * aspect));
    const rows = aspect >= 1 ? Math.max(16, Math.round(maxRows / aspect)) : maxRows;

    const off = document.createElement('canvas');
    off.width = cols;
    off.height = rows;
    const ctx = off.getContext('2d');
    ctx.drawImage(img, 0, 0, cols, rows);
    const { data } = ctx.getImageData(0, 0, cols, rows);

    const points = [];
    // Quantize RGB slightly so GlyphAtlas2D caches compact color swatches cleanly
    const quant = v => Math.min(255, Math.round(v / 32) * 32);
    const toHex = (r, g, b) =>
      '#' + [quant(r), quant(g), quant(b)].map(x => x.toString(16).padStart(2, '0')).join('');

    for (let ry = 0; ry < rows; ry++) {
      for (let rx = 0; rx < cols; rx++) {
        const idx = (ry * cols + rx) * 4;
        const a = data[idx + 3];
        if (a < 38) continue;
        const r = data[idx];
        const g = data[idx + 1];
        const b = data[idx + 2];
        const luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
        if (luma < 0.06) continue;

        const nx = (rx / Math.max(1, cols - 1) - 0.5) * 2;
        const ny = (0.5 - ry / Math.max(1, rows - 1)) * 2;
        // Circular/medallion vignette mask + subtle 3D relief depth from luminance
        const radial = Math.hypot(nx, ny);
        if (radial > 1.18) continue;

        const wx = nx * 0.92;
        const wy = 2.28 + ny * 0.92;
        const wz = 1.28 + (luma - 0.5) * 0.36 + (1 - radial * 0.5) * 0.14;
        const glyphIdx = Math.min(11, Math.max(1, Math.floor(luma * 11)));

        points.push({
          x: wx,
          y: wy,
          z: wz,
          hex: toHex(r, g, b),
          glyphIdx,
          size: 0.85 + luma * 0.45,
        });
      }
    }

    // Add a golden medallion rim of glyphs around the converted image
    const rimSteps = 44;
    for (let i = 0; i < rimSteps; i++) {
      const ang = (i / rimSteps) * Math.PI * 2;
      points.push({
        x: Math.cos(ang) * 0.98,
        y: 2.28 + Math.sin(ang) * 0.98,
        z: 1.26,
        hex: '#e0c060',
        glyphIdx: 11,
        size: 0.95,
      });
    }

    return points;
  } finally {
    URL.revokeObjectURL(bitmapUrl);
  }
}
