/**
 * Pre-rasterized Glyph Atlas for ultra-fast 60 FPS blitting in Canvas 2D and WebGL2 textures.
 * Avoids thousands of per-frame fillText() calls by caching crisp monospace glyph cells
 * across color swatches and white masks.
 */

export const ATLAS_GLYPHS = ".,:;*+x#%@•✦❄▲♦○";

export class GlyphAtlas2D {
  constructor() {
    this.cellSize = 28;
    this.cols = ATLAS_GLYPHS.length;
    this.paletteKey = '';
    this.swatches = [];
    this.canvas = document.createElement('canvas');
    this.ctx = this.canvas.getContext('2d');
    this.whiteCanvas = null;
    this._buildWhiteSheet();
  }

  _buildWhiteSheet() {
    const cs = 64;
    const c = document.createElement('canvas');
    c.width = cs * this.cols;
    c.height = cs;
    const g = c.getContext('2d');
    g.clearRect(0, 0, c.width, c.height);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = '#ffffff';
    g.font = `bold ${Math.round(cs * 0.66)}px "Cascadia Code", Consolas, monospace`;
    for (let i = 0; i < this.cols; i++) {
      g.fillText(ATLAS_GLYPHS[i], i * cs + cs * 0.5, cs * 0.53);
    }
    this.whiteCanvas = c;
    this.whiteCellSize = cs;
  }

  /**
   * Ensure color rows exist for the current palette + custom photo colors.
   */
  ensurePalette(paletteName, colors) {
    const key = `${paletteName}:${colors.join('|')}`;
    if (key === this.paletteKey) return;
    this.paletteKey = key;
    this.swatches = colors.slice();

    const cs = this.cellSize;
    this.canvas.width = cs * this.cols;
    this.canvas.height = cs * Math.max(1, colors.length);
    const g = this.ctx;
    g.clearRect(0, 0, this.canvas.width, this.canvas.height);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = `600 ${Math.round(cs * 0.68)}px "Cascadia Code", Consolas, monospace`;

    for (let row = 0; row < colors.length; row++) {
      g.fillStyle = colors[row];
      const cy = row * cs + cs * 0.53;
      for (let col = 0; col < this.cols; col++) {
        g.fillText(ATLAS_GLYPHS[col], col * cs + cs * 0.5, cy);
      }
    }
  }

  /**
   * Fast drawImage blit of a pre-rendered glyph cell centered at (x, y).
   */
  blit(ctx, glyphIndex, colorRow, x, y, size) {
    const cs = this.cellSize;
    const sx = (glyphIndex % this.cols) * cs;
    const sy = colorRow * cs;
    const half = size * 0.5;
    ctx.drawImage(this.canvas, sx, sy, cs, cs, x - half, y - half, size, size);
  }
}
