"""Pre-rasterized monospace glyph atlas cached in float32 NumPy bitmaps."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEFAULT_CHARSET = (
    " .':,;-~=_!|Iil1/\\<>^vVyYkfJ7x+*#%&@0OoH·"
)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def resolve_font(size: int, mono: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Locate project NatalGlyphMono-Regular.ttf or system monospace/editorial fallback."""
    candidates: list[str | Path] = []
    env_font = os.environ.get("NATAL_GLYPH_FONT", "")
    if env_font:
        candidates.append(env_font)
    if mono:
        candidates.append(_PROJECT_ROOT / "assets" / "fonts" / "NatalGlyphMono-Regular.ttf")
    if os.name == "nt":
        candidates += [
            r"C:\Windows\Fonts\consola.ttf" if mono else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\cascadiamono.ttf" if mono else r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\cour.ttf",
        ]
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        if mono else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
        "/Library/Fonts/Menlo.ttc",
    ]
    px = max(6, int(size))
    for item in candidates:
        p = Path(item)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=px)
            except OSError:
                continue
    return ImageFont.load_default()


@dataclass(frozen=True, slots=True)
class GlyphAtlas:
    """Multi-scale float32 bitmap atlas of shape (n_sizes, n_chars, cell_h, cell_w)."""

    sizes: tuple[int, ...]
    charset: str
    bitmaps: np.ndarray  # float32 (n_sizes, n_chars, cell_h, cell_w)
    cell_h: int
    cell_w: int
    lut: np.ndarray  # int32 lookup table indexed by ord(char) up to 256

    def encode_chars(self, chars: np.ndarray) -> np.ndarray:
        """Vectorized conversion of <U1 character array into atlas indices."""
        if len(chars) == 0:
            return np.zeros((0,), dtype=np.int32)
        codes = chars.view(np.uint32)
        safe = np.where(codes < len(self.lut), codes, ord("*"))
        return self.lut[safe]


@lru_cache(maxsize=16)
def get_glyph_atlas(sizes: tuple[int, ...] = (9, 12, 15), charset: str = DEFAULT_CHARSET) -> GlyphAtlas:
    """Build and cache a float32 monospace glyph atlas for the requested pixel sizes."""
    max_sz = max(sizes)
    cell_w = max(8, int(round(max_sz * 0.85)) + 2)
    cell_h = max(10, int(round(max_sz * 1.25)) + 2)
    if cell_w % 2 == 1:
        cell_w += 1
    if cell_h % 2 == 1:
        cell_h += 1

    n_sizes = len(sizes)
    n_chars = len(charset)
    bitmaps = np.zeros((n_sizes, n_chars, cell_h, cell_w), dtype=np.float32)

    cx, cy = cell_w * 0.5, cell_h * 0.5
    for s_idx, px in enumerate(sizes):
        font = resolve_font(px, mono=True)
        for c_idx, ch in enumerate(charset):
            if ch == " ":
                continue
            tile = Image.new("L", (cell_w, cell_h), 0)
            draw = ImageDraw.Draw(tile)
            try:
                draw.text((cx, cy), ch, font=font, fill=255, anchor="mm")
            except ValueError:
                draw.text((2, 1), ch, font=font, fill=255)
            arr = np.asarray(tile, dtype=np.float32) / 255.0
            peak = float(arr.max())
            if peak > 1e-4:
                arr = np.clip(arr / max(0.75, peak), 0.0, 1.0)
            bitmaps[s_idx, c_idx] = arr

    max_ord = max(256, max(ord(c) for c in charset) + 1)
    default_idx = charset.find("*") if "*" in charset else 0
    lut = np.full(max_ord, default_idx, dtype=np.int32)
    for idx, ch in enumerate(charset):
        lut[ord(ch)] = idx

    return GlyphAtlas(
        sizes=tuple(sizes),
        charset=charset,
        bitmaps=bitmaps,
        cell_h=cell_h,
        cell_w=cell_w,
        lut=lut,
    )
