"""Convert any photograph or reference image into a 3D luminous microglyph point cloud."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image

from ..engine.atlas import get_glyph_atlas
from ..engine.lighting import apply_optical_bloom

DENSITY_CHARS = " .':,-~=+*x#%@"
EDGE_CHARS = ("|", "/", "-", "\\")


def _sobel_np(lum: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute horizontal and vertical Sobel gradients in pure NumPy."""
    p = np.pad(lum, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
    )
    return gx.astype(np.float32), gy.astype(np.float32)


def image_to_glyph_cloud(
    image_path: str | Path,
    max_points: int = 18000,
    depth_scale: float = 0.6,
) -> dict[str, Any]:
    """Sample an image into a 3D glyph point cloud using luminance relief and Sobel edge orientation."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Imagem não encontrada: {path}")
    max_points = max(64, int(max_points))

    with Image.open(path) as raw:
        rgb_img = raw.convert("RGB")
        iw, ih = rgb_img.size
        aspect = iw / max(1.0, float(ih))
        # Determine grid dimensions preserving aspect ratio within max_points budget
        gh = max(16, int(math.sqrt(max_points / max(0.2, aspect))))
        gw = max(16, int(round(gh * aspect)))
        while gw * gh > max_points * 1.18 and gh > 16 and gw > 16:
            gh -= 1
            gw = max(16, int(round(gh * aspect)))
        sampled = rgb_img.resize((gw, gh), Image.Resampling.BILINEAR)
        arr = np.asarray(sampled, dtype=np.float32) / 255.0

    lum = (0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]).astype(np.float32)
    gx, gy = _sobel_np(lum)
    mag = np.hypot(gx, gy)
    mag_norm = mag / max(float(mag.max()), 1e-5)

    # Importance mask: keep illuminated regions and structural edges, cap to max_points
    importance = lum * 0.72 + mag_norm * 0.58
    flat_imp = importance.ravel()
    keep_mask = flat_imp > 0.035
    valid_idx = np.flatnonzero(keep_mask)
    if len(valid_idx) == 0:
        valid_idx = np.arange(min(max_points, flat_imp.size))
    elif len(valid_idx) > max_points:
        top_order = np.argpartition(flat_imp[valid_idx], -max_points)[-max_points:]
        valid_idx = np.sort(valid_idx[top_order])

    ys_i, xs_i = np.unravel_index(valid_idx, (gh, gw))
    # Map into centered 3D world space: X in [-aspect, +aspect], Y in [-1, +1] (upward), Z from luminance + edge relief
    scale_x = min(1.8, max(0.8, aspect))
    scale_y = scale_x / max(0.25, aspect)
    wx = ((xs_i.astype(np.float32) / max(1, gw - 1)) * 2.0 - 1.0) * scale_x
    wy = (1.0 - (ys_i.astype(np.float32) / max(1, gh - 1)) * 2.0) * scale_y

    p_lum = lum[ys_i, xs_i]
    p_mag = mag_norm[ys_i, xs_i]
    wz = ((p_lum - 0.45) + 0.22 * p_mag) * float(depth_scale)

    pos = np.stack([wx, wy, wz], axis=1).astype(np.float32)
    nx = -gx[ys_i, xs_i] * float(depth_scale)
    ny = gy[ys_i, xs_i] * float(depth_scale)
    nz = np.ones_like(nx, dtype=np.float32)
    n_len = np.maximum(np.sqrt(nx * nx + ny * ny + nz * nz), 1e-5)
    norm = np.stack([nx / n_len, ny / n_len, nz / n_len], axis=1).astype(np.float32)

    # Boost luminous saturation slightly for crisp glyph readability
    rgb = np.clip(arr[ys_i, xs_i] * (0.85 + 0.45 * p_lum[:, None] + 0.25 * p_mag[:, None]), 0.0, 1.0).astype(np.float32)

    # Character selection: directional strokes on strong Sobel edges, density ramp on smooth areas
    density_vocab = np.array(list(DENSITY_CHARS), dtype="<U1")
    dens_idx = np.clip((p_lum * (len(density_vocab) - 1)).astype(int), 0, len(density_vocab) - 1)
    chars = density_vocab[dens_idx]

    edge_mask = p_mag > 0.30
    if np.any(edge_mask):
        # Tangent direction is perpendicular to gradient; quantize angle mod pi into 4 stroke directions
        ang = (np.arctan2(gy[ys_i[edge_mask], xs_i[edge_mask]], gx[ys_i[edge_mask], xs_i[edge_mask]]) + math.pi) % math.pi
        sector = ((ang / math.pi * 4.0 + 0.5).astype(int)) % 4
        edge_vocab = np.array(EDGE_CHARS, dtype="<U1")
        chars[edge_mask] = edge_vocab[sector]

    return {
        "pos": pos,
        "norm": norm,
        "rgb": rgb,
        "chars": chars,
        "luminance": p_lum.astype(np.float32),
        "edge": p_mag.astype(np.float32),
    }


def render_glyphified_image(
    image_path: str | Path,
    output_path: str | Path,
    width: int = 1080,
    height: int = 1080,
    yaw: float = 0.0,
    max_points: int | None = None,
) -> Path:
    """Render a 3D glyphified image cloud with perspective yaw rotation and HDR optical bloom."""
    budget = max_points if max_points is not None else min(36000, max(6000, (width * height) // 55))
    cloud = image_to_glyph_cloud(image_path, max_points=budget)
    pos = cloud["pos"]
    rgb = cloud["rgb"]
    chars = cloud["chars"]

    c, s = math.cos(yaw), math.sin(yaw)
    rx = pos[:, 0] * c - pos[:, 2] * s
    rz = pos[:, 0] * s + pos[:, 2] * c
    ry = pos[:, 1]

    cam_dist = 3.8
    depth = np.maximum(0.6, cam_dist - rz)
    persp = cam_dist / depth
    span = min(width, height) * 0.44
    sx = np.round(width * 0.5 + rx * span * persp).astype(np.int32)
    sy = np.round(height * 0.5 - ry * span * persp).astype(np.int32)

    base_font_px = max(8, int(round(min(width, height) / 96)))
    atlas = get_glyph_atlas((base_font_px,))
    c_idx = atlas.encode_chars(chars)
    ch_h, ch_w = atlas.cell_h, atlas.cell_w

    in_bounds = (sx >= ch_w) & (sx < width - ch_w) & (sy >= ch_h) & (sy < height - ch_h)
    sx, sy, rz_v, rgb_v, c_v = sx[in_bounds], sy[in_bounds], rz[in_bounds], rgb[in_bounds], c_idx[in_bounds]

    canvas = np.full((height * width, 3), 0.012, dtype=np.float32)
    if len(sx) > 0:
        zbuf = np.zeros(height * width, dtype=np.int64)
        z_min = float(rz_v.min())
        z_ptp = float(np.ptp(rz_v)) + 1e-6
        z_q = ((rz_v - z_min) / z_ptp * 1000000.0).astype(np.int64) + 1
        b_idx = sy * width + sx

        order_c = np.argsort(c_v)
        c_sorted = c_v[order_c]
        n_vocab = len(atlas.charset)
        splits = np.searchsorted(c_sorted, np.arange(n_vocab + 1))

        glyph_masks = atlas.bitmaps[0]
        for ci in range(n_vocab):
            s0, s1 = int(splits[ci]), int(splits[ci + 1])
            if s0 == s1:
                continue
            ys_m, xs_m = np.nonzero(glyph_masks[ci] > 0.08)
            if len(ys_m) == 0:
                continue
            offs = ((ys_m - ch_h // 2) * width + (xs_m - ch_w // 2)).astype(np.int64)
            aus = (glyph_masks[ci, ys_m, xs_m] * 255.0).astype(np.int64)
            pids = order_c[s0:s1]
            bi = b_idx[pids].astype(np.int64)
            zp = (z_q[pids] << 28) | (pids.astype(np.int64) << 8)
            np.maximum.at(zbuf, bi[:, None] + offs[None, :], zp[:, None] | aus[None, :])

        hit = np.flatnonzero(zbuf > 0)
        vals = zbuf[hit]
        p_hit = (vals >> 8) & 0xFFFFF
        a_hit = ((vals & 0xFF).astype(np.float32) / 255.0)[:, None]
        canvas[hit] = canvas[hit] * (1.0 - a_hit) + (rgb_v[p_hit] * 1.25) * a_hit

    hdr = canvas.reshape((height, width, 3))
    out_img = apply_optical_bloom(hdr, bloom_strength=0.85)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=True)
    return out_path
