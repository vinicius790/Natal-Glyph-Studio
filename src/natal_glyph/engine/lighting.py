"""Vectorized 3D normal shading (warm key + cool rim + HDRI studio boost + fog) and multi-scale HDR Optical Bloom."""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageFilter

from ..core.palette import get_palette
from ..core.settings import SceneSettings


def shade_normals_np(
    normals: np.ndarray,
    base_rgb: np.ndarray,
    emissive: np.ndarray,
    cam_z: np.ndarray,
    t: float,
    cfg: SceneSettings,
    duration: float | None = None,
    yaw: float = 0.0,
) -> np.ndarray:
    """Compute HDR linear RGB shading for 3D microglyphs with key/rim lights, studio HDRI boost and depth fog."""
    if len(base_rgb) == 0:
        return np.zeros((0, 3), dtype=np.float32)

    pal = get_palette(cfg.palette)
    fog_rgb = (np.array(pal["sky_low"], dtype=np.float32) / 255.0) * 0.52

    # Rotate world normals into camera space so key & rim lights stay dramatic throughout 360° orbit
    cy, sy = math.cos(yaw), math.sin(yaw)
    nx = normals[:, 0] * cy - normals[:, 2] * sy
    ny = normals[:, 1]
    nz = normals[:, 0] * sy + normals[:, 2] * cy

    # Warm upper-right key light (0.52, 0.62, 0.59)
    ndotl_key = np.clip(nx * 0.52 + ny * 0.62 + nz * 0.59, 0.0, 1.0)
    # Cool moon/sky back-left rim light (-0.64, 0.55, -0.53)
    ndotl_rim = np.clip(-nx * 0.64 + ny * 0.55 - nz * 0.53, 0.0, 1.0)
    # Grazing Fresnel silhouette boost (1 - |nz|)
    fresnel = np.power(1.0 - np.clip(np.abs(nz), 0.0, 1.0), 2.1)

    warm_tint = np.array([1.14, 0.99, 0.84], dtype=np.float32)
    cool_tint = np.array([0.66, 0.84, 1.15], dtype=np.float32)

    ambient = 0.44 if not cfg.hdri_lighting else 0.54
    key_gain = 0.78 if not cfg.hdri_lighting else 1.04
    rim_gain = 0.38 if not cfg.hdri_lighting else 0.52

    light_rgb = (
        ambient
        + (ndotl_key[:, None] * key_gain) * warm_tint[None, :]
        + ((ndotl_rim * 0.65 + fresnel * 0.55)[:, None] * rim_gain) * cool_tint[None, :]
    )

    if cfg.hdri_lighting:
        # Studio 3-point softbox specular lobe + warm floor bounce
        half_y = np.clip(nx * 0.30 + ny * 0.50 + nz * 0.81, 0.0, 1.0)
        spec = np.power(half_y, 12.0)[:, None] * np.array([[0.38, 0.33, 0.26]], dtype=np.float32)
        bounce = np.clip(-ny, 0.0, 1.0)[:, None] * np.array([[0.12, 0.09, 0.07]], dtype=np.float32)
    else:
        spec = 0.0
        bounce = 0.0

    # Emissive self-illumination (bulbs, star topper, sparks, glints) bypasses shadow attenuation
    em = emissive[:, None] * max(0.35, float(cfg.glow))
    lit = base_rgb * (light_rgb + em * 1.45) + spec + bounce + base_rgb * np.maximum(0.0, em - 0.55) * 0.65

    # Atmospheric depth fog for distant forest/background elements (cam_z < -1.8)
    fog_factor = np.clip((-1.8 - cam_z) / 6.8, 0.0, 0.62)[:, None]
    lit = lit * (1.0 - fog_factor) + fog_rgb[None, :] * fog_factor

    return np.maximum(lit, 0.0).astype(np.float32)


def apply_optical_bloom(hdr_canvas: np.ndarray, bloom_strength: float = 1.05) -> Image.Image:
    """Apply fast multi-scale 1/2, 1/4, 1/8 Gaussian HDR Optical Bloom pyramid and smooth filmic tone mapping."""
    h, w, _ = hdr_canvas.shape
    strength = float(bloom_strength)

    if strength > 1e-3:
        # Extract bright emissive highlights above soft knee threshold
        bright = np.maximum(hdr_canvas - 0.42, 0.0)
        # Compress HDR highlights into [0, 255] uint8 with scale factor 2.6 so Pillow C-accelerated resize/blur runs in ~6ms
        peak_scale = 2.6
        b_u8 = np.clip((bright / peak_scale) * 255.0, 0.0, 255.0).astype(np.uint8)
        src_img = Image.fromarray(b_u8, mode="RGB")

        bloom_acc = np.zeros_like(hdr_canvas, dtype=np.float32)
        pyramid_specs = (
            (2, max(2.2, w / 260.0), 0.52),
            (4, max(3.0, w / 160.0), 0.42),
            (8, max(3.6, w / 105.0), 0.34),
        )
        for div, radius, weight in pyramid_specs:
            dw = max(8, w // div)
            dh = max(8, h // div)
            small = src_img.resize((dw, dh), Image.Resampling.BILINEAR)
            blurred = small.filter(ImageFilter.GaussianBlur(radius=radius))
            up = blurred.resize((w, h), Image.Resampling.BILINEAR)
            bloom_acc += (np.asarray(up, dtype=np.float32) * (peak_scale / 255.0)) * weight

        hdr = hdr_canvas + bloom_acc * strength
    else:
        hdr = hdr_canvas

    # Smooth ACES-inspired filmic shoulder tone mapping -> crisp highlights without harsh channel clipping
    x = np.maximum(hdr, 0.0)
    mapped = (x * (2.42 * x + 0.06)) / (x * (2.36 * x + 0.58) + 0.38)
    # Subtle S-curve gamma lift for luminous winter night contrast
    srgb = np.power(np.clip(mapped, 0.0, 1.0), 0.92)
    out_u8 = np.clip(srgb * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out_u8, mode="RGB")
