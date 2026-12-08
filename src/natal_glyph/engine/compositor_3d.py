"""Vectorized NumPy 3D volumetric microglyph compositor with Z-buffer splatting, HDR halos and Optical Bloom."""
from __future__ import annotations

from functools import lru_cache
import math
from typing import Any
import numpy as np
from PIL import Image, ImageDraw

from ..core.easing import evaluate_cues_np, smoothstep
from ..core.palette import get_palette
from ..core.settings import SceneSettings
from .atlas import GlyphAtlas, get_glyph_atlas, resolve_font
from .camera import compute_camera_yaw, project_points_np
from .hud_reel import draw_hud_and_code_overlay
from .lighting import apply_optical_bloom, shade_normals_np


@lru_cache(maxsize=24)
def _sky_backdrop_hdr(width: int, height: int, palette_name: str, hdri_lighting: bool) -> np.ndarray:
    """Cached float32 linear HDR night sky + snow-horizon gradient with subtle radial vignette."""
    p = get_palette(palette_name)
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    s_top = np.array(p["sky_top"], dtype=np.float32) / 255.0
    s_mid = np.array(p["sky_mid"], dtype=np.float32) / 255.0
    s_low = np.array(p["sky_low"], dtype=np.float32) / 255.0
    s_gnd = np.array(p["ground"], dtype=np.float32) / 255.0 * 0.72

    u1 = np.clip(y / 0.52, 0.0, 1.0)
    u2 = np.clip((y - 0.52) / 0.30, 0.0, 1.0)
    u3 = np.clip((y - 0.80) / 0.20, 0.0, 1.0)

    col = np.where(
        y < 0.52,
        s_top * (1.0 - u1) + s_mid * u1,
        np.where(y < 0.82, s_mid * (1.0 - u2) + s_low * u2, s_low * (1.0 - u3) + s_gnd * u3),
    )
    arr = np.repeat(col, width, axis=1)

    yy = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    vignette = np.clip(1.0 - (xx * xx * 0.22 + (yy + 0.08) ** 2 * 0.18), 0.58, 1.0)
    arr = arr * vignette[:, :, None]

    if hdri_lighting:
        # Warm studio cyclorama glow behind center hero tree
        studio_glow = np.exp(-(xx * xx * 2.4 + (yy - 0.12) ** 2 * 2.1))[:, :, None]
        arr = arr + studio_glow * np.array([[[0.07, 0.048, 0.032]]], dtype=np.float32)

    return arr.astype(np.float32)


@lru_cache(maxsize=16)
def _halo_kernel(radius_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Precomputed 2D radial soft falloff offsets and weights for fast additive halo splatting."""
    r = max(2, int(radius_px))
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    d2 = (xx * xx + yy * yy).astype(np.float32) / float(r * r)
    mask = d2 <= 1.0
    xs = xx[mask].astype(np.int64)
    ys = yy[mask].astype(np.int64)
    weights = np.exp(-d2[mask] * 3.4).astype(np.float32)
    return np.stack([ys, xs], axis=1), weights


def _splat_halos_hdr(
    canvas_2d: np.ndarray,
    sx: np.ndarray,
    sy: np.ndarray,
    rgb: np.ndarray,
    rad_px: np.ndarray,
    intensity: np.ndarray,
) -> None:
    """Fast downsampled additive HDR halo splatting onto 1/4-resolution grid, bilinearly added to canvas."""
    if len(sx) == 0:
        return
    h, w, _ = canvas_2d.shape
    div = 4
    gh = max(8, h // div)
    gw = max(8, w // div)
    hx = np.round(sx / div).astype(np.int64)
    hy = np.round(sy / div).astype(np.int64)
    hr = np.clip(np.round(rad_px / div).astype(np.int32), 2, 12)

    valid = (intensity > 1e-3) & (hx >= 13) & (hx < gw - 13) & (hy >= 13) & (hy < gh - 13)
    if not np.any(valid):
        return

    hx, hy, hr = hx[valid], hy[valid], hr[valid]
    h_rgb = (rgb[valid] * intensity[valid, None]).astype(np.float32)

    grid = np.zeros((gh * gw, 3), dtype=np.float32)
    base = hy * gw + hx

    # Group into 3 kernel buckets (small=3, med=6, large=10) for vectorized scatter-add
    for r_lo, r_hi, k_rad in ((0, 4, 3), (5, 7, 6), (8, 99, 10)):
        sel = (hr >= r_lo) & (hr <= r_hi)
        if not np.any(sel):
            continue
        offs_yx, weights = _halo_kernel(k_rad)
        lin_offs = offs_yx[:, 0] * gw + offs_yx[:, 1]
        b_sel = base[sel]
        c_sel = h_rgb[sel]
        idx_mat = (b_sel[:, None] + lin_offs[None, :]).ravel()
        # Normalize energy slightly by kernel size
        norm_w = weights * (0.42 if k_rad == 3 else (0.28 if k_rad == 6 else 0.19))
        for ch in range(3):
            contrib = (c_sel[:, ch : ch + 1] * norm_w[None, :]).ravel()
            np.add.at(grid[:, ch], idx_mat, contrib)

    grid_2d = grid.reshape((gh, gw, 3))
    # Upsample smooth low-freq halo field via Pillow C-bilinear in ~1.5ms
    peak = float(grid_2d.max())
    if peak > 1e-4:
        u8 = np.clip((grid_2d / peak) * 255.0, 0.0, 255.0).astype(np.uint8)
        up = Image.fromarray(u8, mode="RGB").resize((w, h), Image.Resampling.BILINEAR)
        canvas_2d += (np.asarray(up, dtype=np.float32) * (peak / 255.0))


def _splat_glyphs_zbuf(
    canvas_flat: np.ndarray,
    width: int,
    height: int,
    atlas: GlyphAtlas,
    sx: np.ndarray,
    sy: np.ndarray,
    cam_z: np.ndarray,
    rgb: np.ndarray,
    alpha: np.ndarray,
    char_idx: np.ndarray,
    size_tier: np.ndarray,
) -> int:
    """Vectorized 64-bit Z-buffered microglyph splatting grouped by (size_tier, char_idx)."""
    if len(sx) == 0:
        return 0

    ch_h, ch_w = atlas.cell_h, atlas.cell_w
    ix = np.round(sx).astype(np.int64)
    iy = np.round(sy).astype(np.int64)

    valid = (
        (alpha > 0.03)
        & (ix >= ch_w)
        & (ix < width - ch_w)
        & (iy >= ch_h)
        & (iy < height - ch_h)
    )
    if not np.any(valid):
        return 0

    ix = ix[valid]
    iy = iy[valid]
    z_v = cam_z[valid]
    rgb_v = (rgb[valid] * alpha[valid, None]).astype(np.float32)
    a_v = alpha[valid]
    c_v = char_idx[valid]
    sz_v = np.clip(size_tier[valid], 0, len(atlas.sizes) - 1)

    n_vis = len(ix)
    # Packed int64 Z-buffer: [z_quant (24 bits) << 36] | [particle_id (24 bits) << 8] | [mask_alpha_u8 (8 bits)]
    zbuf = np.zeros(height * width, dtype=np.int64)
    z_min = float(z_v.min())
    z_span = float(np.ptp(z_v)) + 1e-5
    z_q = ((z_v - z_min) / z_span * 8000000.0).astype(np.int64) + 2
    base_idx = iy * width + ix

    n_chars = len(atlas.charset)
    n_sizes = len(atlas.sizes)
    combo = sz_v.astype(np.int32) * n_chars + c_v
    order = np.argsort(combo)
    combo_sorted = combo[order]
    n_buckets = n_sizes * n_chars
    splits = np.searchsorted(combo_sorted, np.arange(n_buckets + 1))

    half_h = ch_h // 2
    half_w = ch_w // 2

    for bucket in range(n_buckets):
        s0, s1 = int(splits[bucket]), int(splits[bucket + 1])
        if s0 == s1:
            continue
        s_tier = bucket // n_chars
        ci = bucket % n_chars
        mask = atlas.bitmaps[s_tier, ci]
        ys_m, xs_m = np.nonzero(mask > 0.09)
        if len(ys_m) == 0:
            continue

        offs = ((ys_m - half_h) * width + (xs_m - half_w)).astype(np.int64)
        m_vals = mask[ys_m, xs_m]
        pids = order[s0:s1]
        bi = base_idx[pids]

        # Modulate mask alpha by particle cue alpha; penalize faint outer anti-alias pixels in Z so crisp cores win
        eff_a = np.clip((a_v[pids, None] * m_vals[None, :]) * 255.0, 1.0, 255.0).astype(np.int64)
        z_core = np.where(m_vals[None, :] >= 0.42, z_q[pids, None], np.maximum(1, z_q[pids, None] - 18000))
        packed = (z_core << 32) | (pids.astype(np.int64)[:, None] << 8) | eff_a
        np.maximum.at(zbuf, bi[:, None] + offs[None, :], packed)

    hit = np.flatnonzero(zbuf > 0)
    if len(hit) > 0:
        vals = zbuf[hit]
        p_hit = (vals >> 8) & 0xFFFFFF
        a_hit = ((vals & 0xFF).astype(np.float32) * (1.0 / 255.0))[:, None]
        canvas_flat[hit] = canvas_flat[hit] * (1.0 - a_hit) + rgb_v[p_hit] * a_hit

    return n_vis


def render_volumetric_frame(
    t: float,
    width: int,
    height: int,
    duration: float,
    cfg: SceneSettings,
    vol_scene: dict[str, Any],
) -> Image.Image:
    """Render a full 3D volumetric microglyph frame with camera orbit, normal lighting, halos and Optical Bloom."""
    scale = width / 720.0
    s0 = max(7, int(round(9 * scale)))
    s1 = max(9, int(round(11.5 * scale)))
    s2 = max(11, int(round(14.5 * scale)))
    atlas = get_glyph_atlas((s0, s1, s2))

    # Start with cached linear float32 HDR sky + horizon backdrop
    hdr_canvas = _sky_backdrop_hdr(width, height, cfg.palette, cfg.hdri_lighting).copy()

    # Evaluate temporal loop phase for wind/breath when seamless_loop is active
    if cfg.seamless_loop and duration > 0.5:
        wind_t = (t / duration) * math.tau * max(1, round(duration / 3.0))
    else:
        wind_t = t * 2.1

    yaw = compute_camera_yaw(t, cfg, duration)

    # ------------------------------------------------------------------
    # 1. Static + Choreographed 3D World Glyphs (Tree, Ornaments, Garland, Topper, Props, Forest, Ground, Stars)
    # ------------------------------------------------------------------
    g = vol_scene["glyphs"]
    alpha, cue_scale, dy = evaluate_cues_np(t, g["cue_start"], g["cue_dur"], g["cue_phase"], g["cue_kind"])

    pos = g["pos"].copy()
    # Botanical wind sway proportional to height above ground (affects tree & canopy subtly)
    sway_mask = g["sway_weight"] > 0.01
    if cfg.wind > 1e-3 and np.any(sway_mask):
        w_amp = float(cfg.wind) * 0.042 * g["sway_weight"]
        pos[:, 0] += np.sin(wind_t + pos[:, 1] * 1.7) * w_amp
        pos[:, 2] += np.cos(wind_t * 0.85 + pos[:, 0] * 1.5) * (w_amp * 0.65)

    # Apply cue vertical offset (stream/grow) & subtle scale breathing
    pos[:, 1] += dy

    pos_list = [pos]
    nrm_list = [g["norm"]]
    rgb_list = [g["rgb"]]
    em_list = [g["emissive"] * np.clip(cue_scale, 0.5, 1.35)]
    alp_list = [alpha]
    chr_list = [atlas.encode_chars(g["chars"])]
    szt_list = [g["size_tier"]]

    # ------------------------------------------------------------------
    # 2. Dynamic 3D Aurora Curtains
    # ------------------------------------------------------------------
    au = vol_scene["aurora"]
    if cfg.show_aurora and len(au["pos"]) > 0:
        au_pos = au["pos"].copy()
        au_pos[:, 1] += 0.16 * np.sin(wind_t * 0.7 + au["phase"])
        au_pos[:, 0] += 0.12 * np.cos(wind_t * 0.5 + au["phase"] * 0.7)
        au_pulse = (0.55 + 0.45 * np.sin(wind_t * 0.9 + au["phase"])).astype(np.float32)
        n_au = len(au_pos)
        pos_list.append(au_pos)
        nrm_list.append(np.tile(np.array([[0.0, 0.0, 1.0]], dtype=np.float32), (n_au, 1)))
        rgb_list.append(au["rgb"])
        em_list.append(np.full(n_au, 0.95, dtype=np.float32))
        alp_list.append(au_pulse * 0.78)
        chr_list.append(atlas.encode_chars(au["chars"]))
        szt_list.append(np.zeros(n_au, dtype=np.int8))

    # ------------------------------------------------------------------
    # 3. Dynamic Floating 3D Koch & Dendritic Ice Crystals
    # ------------------------------------------------------------------
    cr = vol_scene["crystals"]
    if cfg.show_crystals and len(cr["pos"]) > 0:
        c_alpha, _, _ = evaluate_cues_np(t, cr["cue_start"], cr["cue_dur"], cr["cue_phase"], cr["cue_kind"])
        cr_pos = cr["pos"].copy()
        cr_pos[:, 1] += 0.07 * np.sin(wind_t * 0.8 + cr["cue_phase"])
        pos_list.append(cr_pos)
        nrm_list.append(cr["norm"])
        rgb_list.append(cr["rgb"])
        em_list.append(cr["emissive"])
        alp_list.append(c_alpha)
        chr_list.append(atlas.encode_chars(cr["chars"]))
        szt_list.append(cr["size_tier"])

    # ------------------------------------------------------------------
    # 4. Dynamic 3D Falling Snowfield
    # ------------------------------------------------------------------
    sn = vol_scene["snow"]
    if cfg.show_snow and len(sn["pos"]) > 0:
        sn_pos = sn["pos"].copy()
        span_y = float(cfg.tree_height) + 1.8
        if cfg.seamless_loop and duration > 0.5:
            # Quantize fall cycles so snowflakes loop seamlessly when seamless_loop is enabled and t wraps
            cycles = np.maximum(1.0, np.round(sn["speed"] * (1.25 + cfg.wind) * duration / span_y))
            fall = (t / duration) * cycles * span_y
        else:
            fall = t * sn["speed"] * (1.25 + cfg.wind)
        sn_pos[:, 1] = ((sn_pos[:, 1] - fall + 0.25) % span_y) - 0.25
        sn_pos[:, 0] += np.sin(wind_t * 0.65 + sn["phase"]) * sn["drift"] * (1.0 + cfg.wind)
        sn_pos[:, 2] += np.cos(wind_t * 0.55 + sn["phase"]) * sn["drift"] * 0.6
        n_sn = len(sn_pos)
        pos_list.append(sn_pos)
        nrm_list.append(np.tile(np.array([[0.0, 0.4, 0.9]], dtype=np.float32), (n_sn, 1)))
        rgb_list.append(sn["rgb"])
        em_list.append(np.full(n_sn, 0.62, dtype=np.float32))
        alp_list.append(np.full(n_sn, 0.88, dtype=np.float32))
        chr_list.append(atlas.encode_chars(sn["chars"]))
        szt_list.append(sn["size_tier"])

    # ------------------------------------------------------------------
    # 5. Prelude Golden Spark Vortex (0.0s - 1.2s)
    # ------------------------------------------------------------------
    sw = vol_scene["prelude_swirl"]
    if t < 1.35 and len(sw["u"]) > 0:
        sw_env = float(math.sin(min(1.0, max(0.0, t / 1.35)) * math.pi))
        if sw_env > 0.03:
            ang = sw["angle0"] + t * 6.8 + sw["u"] * 5.2
            rad = sw["rad0"] * (1.0 - 0.55 * min(1.0, t / 1.25))
            sy_w = 0.04 + sw["u"] * min(float(cfg.tree_height) * 0.62, 0.45 + t * 2.4)
            sw_pos = np.stack([np.cos(ang) * rad, sy_w, np.sin(ang) * rad], axis=1).astype(np.float32)
            n_sw = len(sw_pos)
            pos_list.append(sw_pos)
            nrm_list.append(np.tile(np.array([[0.0, 0.5, 0.86]], dtype=np.float32), (n_sw, 1)))
            rgb_list.append(sw["rgb"])
            em_list.append(np.full(n_sw, 1.35, dtype=np.float32))
            alp_list.append(np.full(n_sw, sw_env, dtype=np.float32))
            chr_list.append(atlas.encode_chars(sw["chars"]))
            szt_list.append(np.ones(n_sw, dtype=np.int8))

    all_pos = np.concatenate(pos_list, axis=0)
    all_nrm = np.concatenate(nrm_list, axis=0)
    all_rgb = np.concatenate(rgb_list, axis=0)
    all_em = np.concatenate(em_list, axis=0)
    all_alp = np.concatenate(alp_list, axis=0)
    all_chr = np.concatenate(chr_list, axis=0)
    all_szt = np.concatenate(szt_list, axis=0)

    # Project all 3D points + compute DOF bokeh radii
    sx, sy, cam_z, persp, bokeh = project_points_np(all_pos, t, width, height, cfg, duration)

    # Shade 3D normals in HDR linear RGB
    shaded_rgb = shade_normals_np(all_nrm, all_rgb, all_em, cam_z, t, cfg, duration, yaw=yaw)

    # DOF soft focus: strongly defocused near/far particles swell to larger glyph tier & soften alpha
    if cfg.dof_strength > 1e-3:
        dof_atten = 1.0 / (1.0 + bokeh * 0.22)
        all_alp = all_alp * dof_atten
        all_szt = np.where(bokeh > 2.2, np.minimum(2, all_szt + 1), all_szt).astype(np.int8)

    # ------------------------------------------------------------------
    # 6. Pre-splat Soft Volumetric Background & Emissive Halos in HDR
    # ------------------------------------------------------------------
    halos = vol_scene["halos"]
    n_halos = len(halos["pos"])
    if n_halos > 0:
        h_alpha, h_scale, h_dy = evaluate_cues_np(
            t, halos["cue_start"], halos["cue_dur"], halos["cue_phase"], halos["cue_kind"]
        )
        h_pos = halos["pos"].copy()
        h_pos[:, 1] += h_dy
        hsx, hsy, _, hpersp, _ = project_points_np(h_pos, t, width, height, cfg, duration)
        hrad_px = halos["radius"] * (width * 0.22) * hpersp * np.clip(h_scale, 0.4, 1.35)
        hint = halos["intensity"] * h_alpha
        # Add subtle background volumetric aura first
        _splat_halos_hdr(hdr_canvas, hsx, hsy, halos["rgb"], hrad_px, hint * 0.55)
    else:
        hsx = hsy = hrad_px = hint = np.zeros((0,), dtype=np.float32)

    # ------------------------------------------------------------------
    # 7. Vectorized Z-Buffered Microglyph Splatting
    # ------------------------------------------------------------------
    vis_glyphs = _splat_glyphs_zbuf(
        hdr_canvas.reshape((-1, 3)),
        width,
        height,
        atlas,
        sx,
        sy,
        cam_z,
        shaded_rgb,
        all_alp,
        all_chr,
        all_szt,
    )

    # Second subtle additive halo veil over glyphs for atmospheric bloom wrap
    if n_halos > 0:
        _splat_halos_hdr(hdr_canvas, hsx, hsy, halos["rgb"], hrad_px * 0.72, hint * 0.42)

    # ------------------------------------------------------------------
    # 8. Multi-Scale HDR Optical Bloom + Filmic Tone Mapping -> RGB PIL Image
    # ------------------------------------------------------------------
    image = apply_optical_bloom(hdr_canvas, bloom_strength=cfg.bloom_strength)

    # ------------------------------------------------------------------
    # 9. Final Editorial Typography & Optional Telemetry HUD / Code Drawer
    # ------------------------------------------------------------------
    if cfg.show_title and (cfg.title or cfg.subtitle):
        title_alpha = int(235 * smoothstep((t - (cfg.reveal_seconds * 0.88)) / 0.75))
        if title_alpha > 4:
            pal = get_palette(cfg.palette)
            txt_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            d = ImageDraw.Draw(txt_layer)
            title_font = resolve_font(max(16, int(width * 0.038)), mono=False)
            sub_font = resolve_font(max(8, int(width * 0.0118)), mono=True)
            rule_y = height * 0.902
            lw = max(1, int(round(scale)))
            d.line((width * 0.22, rule_y, width * 0.38, rule_y), fill=(*pal["gold"], int(title_alpha * 0.46)), width=lw)
            d.line((width * 0.62, rule_y, width * 0.78, rule_y), fill=(*pal["gold"], int(title_alpha * 0.46)), width=lw)
            if cfg.title:
                d.text(
                    (width * 0.5, height * 0.916),
                    cfg.title,
                    font=title_font,
                    fill=(255, 241, 206, title_alpha),
                    anchor="mm",
                    stroke_width=max(1, int(scale)),
                    stroke_fill=(5, 10, 22, int(title_alpha * 0.55)),
                )
            if cfg.subtitle:
                d.text(
                    (width * 0.5, height * 0.946),
                    cfg.subtitle,
                    font=sub_font,
                    fill=(192, 210, 236, int(title_alpha * 0.82)),
                    anchor="mm",
                )
            image = Image.alpha_composite(image.convert("RGBA"), txt_layer).convert("RGB")

    if cfg.show_hud or cfg.show_code_panel:
        image = draw_hud_and_code_overlay(
            image,
            t,
            cfg,
            {
                "points": len(all_pos),
                "glyphs": vis_glyphs,
                "halos": n_halos,
            },
        )

    return image
