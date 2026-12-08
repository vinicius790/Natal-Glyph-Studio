"""Vectorized 3D botanical tree generator in the @CODEDREAMSART microglyph aesthetic."""
from __future__ import annotations

import math
from typing import Any
import numpy as np

from ..core.easing import CUE_GROW
from ..core.palette import get_palette
from ..core.rng import DualRNG
from ..core.settings import SceneSettings

TRUNK_CHARS = "|!Il:"
NEEDLE_CHARS = "vyYkfJ71xil/\\|<>+*."
SNOW_CAP_CHARS = "*+.:'"


def _pack_chunks(chunks: list[dict[str, Any]]) -> dict[str, Any]:
    if not chunks:
        return {
            "pos": np.zeros((0, 3), dtype=np.float32),
            "norm": np.zeros((0, 3), dtype=np.float32),
            "rgb": np.zeros((0, 3), dtype=np.float32),
            "chars": np.empty((0,), dtype="<U1"),
            "size_tier": np.zeros((0,), dtype=np.int8),
            "emissive": np.zeros((0,), dtype=np.float32),
            "cue_start": np.zeros((0,), dtype=np.float32),
            "cue_dur": np.ones((0,), dtype=np.float32),
            "cue_phase": np.zeros((0,), dtype=np.float32),
            "cue_kind": np.zeros((0,), dtype=np.int8),
        }
    return {
        key: np.concatenate([c[key] for c in chunks], axis=0)
        for key in chunks[0]
    }


def _normalize_normals(n: np.ndarray) -> np.ndarray:
    lengths = np.linalg.norm(n, axis=1, keepdims=True)
    return (n / np.maximum(lengths, 1e-6)).astype(np.float32)


def build_tree_botany(cfg: SceneSettings, rng: DualRNG) -> dict[str, Any]:
    """Generate striated cylindrical trunk, curved tier spines, paired sprigs and directional needles."""
    pal = get_palette(cfg.palette)
    g_rng = rng.geometry
    m_rng = rng.motion

    height = float(cfg.tree_height)
    width = float(cfg.tree_width)
    tiers = int(cfg.tree_tiers)
    reveal = float(cfg.reveal_seconds)

    shape_factors = {
        "classic": (1.00, 0.00, 0.92),
        "slim": (0.76, 0.03, 0.98),
        "full": (1.14, -0.02, 0.86),
        "layered": (1.04, 0.08, 0.90),
    }
    width_factor, taper_bias, power_exp = shape_factors.get(cfg.tree_shape, (1.0, 0.0, 0.92))

    chunks: list[dict[str, Any]] = []

    # 1. Striated cylindrical 3D trunk ("|!Il:")
    trunk_top = height * 0.90
    n_trunk = max(420, min(2400, cfg.foliage_count // 14))
    ty = g_rng.uniform(0.0, trunk_top, n_trunk).astype(np.float32)
    t_frac = ty / max(0.1, trunk_top)
    t_rad = (0.145 * (1.0 - 0.78 * t_frac) + 0.014 * np.sin(ty * 18.0)).astype(np.float32)
    t_ang = g_rng.uniform(0.0, math.tau, n_trunk).astype(np.float32)
    # Striation clustering around 10 bark ridges
    t_ang = t_ang + 0.045 * np.sin(t_ang * 10.0)
    tx = np.cos(t_ang) * t_rad
    tz = np.sin(t_ang) * t_rad
    t_pos = np.stack([tx, ty, tz], axis=1).astype(np.float32)
    t_norm = _normalize_normals(np.stack([np.cos(t_ang), np.full_like(ty, 0.12), np.sin(t_ang)], axis=1))

    trunk_base = np.array(pal["trunk"], dtype=np.float32) / 255.0
    ridge_shade = (0.72 + 0.36 * (0.5 + 0.5 * np.cos(t_ang * 10.0 + ty * 3.0)))[:, None]
    t_rgb = np.clip(trunk_base[None, :] * ridge_shade, 0.0, 1.0).astype(np.float32)
    trunk_vocab = np.array(list(TRUNK_CHARS), dtype="<U1")
    t_chars = trunk_vocab[g_rng.integers(0, len(trunk_vocab), n_trunk)]

    t_start = (0.12 + 0.48 * reveal * t_frac).astype(np.float32)
    t_dur = np.full(n_trunk, max(0.32, reveal * 0.18), dtype=np.float32)
    t_phase = m_rng.uniform(0.0, math.tau, n_trunk).astype(np.float32)

    chunks.append({
        "pos": t_pos,
        "norm": t_norm,
        "rgb": t_rgb,
        "chars": t_chars,
        "size_tier": np.ones(n_trunk, dtype=np.int8),
        "emissive": np.full(n_trunk, 0.04, dtype=np.float32),
        "cue_start": t_start,
        "cue_dur": t_dur,
        "cue_phase": t_phase,
        "cue_kind": np.full(n_trunk, CUE_GROW, dtype=np.int8),
    })

    # 2. Tiers with curved branch spines, paired sprigs and directional 3D needles
    col_dark = np.array(pal["foliage_dark"], dtype=np.float32) / 255.0
    col_mid = np.array(pal["foliage"], dtype=np.float32) / 255.0
    col_light = np.array(pal["foliage_light"], dtype=np.float32) / 255.0
    col_snow = np.array(pal["foliage_snow"], dtype=np.float32) / 255.0
    needle_vocab = np.array(list(NEEDLE_CHARS), dtype="<U1")
    snow_vocab = np.array(list(SNOW_CAP_CHARS), dtype="<U1")

    # Distribute foliage budget across tiers (lower tiers have larger circumference -> more needles)
    tier_idx = np.arange(tiers, dtype=np.float32)
    tier_y0 = 0.24 + tier_idx * (height - 0.52) / max(1, tiers)
    tier_weights = np.power(np.maximum(0.14, 1.0 - tier_y0 / height), 0.78)
    tier_weights /= tier_weights.sum()
    tier_counts = np.maximum(60, np.round(tier_weights * cfg.foliage_count).astype(int))
    diff = cfg.foliage_count - int(tier_counts.sum())
    if diff != 0:
        tier_counts[0] = max(40, tier_counts[0] + diff)

    base_branches = 14 if cfg.tree_shape == "layered" else (11 if cfg.tree_shape == "slim" else 13)

    for tier in range(tiers):
        y0 = float(tier_y0[tier])
        h_ratio = y0 / height
        n_b = max(5, int(round(base_branches * (1.05 - 0.52 * h_ratio))))
        max_r = width * width_factor * ((1.0 - h_ratio) ** power_exp) * (1.04 + taper_bias)
        max_r = max(0.11, max_r)

        count = int(tier_counts[tier])
        # Assign each needle to a primary branch spine in this tier
        b_id = g_rng.integers(0, n_b, count)
        b_angles = (np.arange(n_b, dtype=np.float32) * (math.tau / n_b)
                    + tier * 0.58
                    + g_rng.uniform(-0.09, 0.09, n_b).astype(np.float32))
        b_len_jitter = g_rng.uniform(0.88, 1.09, n_b).astype(np.float32)
        b_droop = g_rng.uniform(0.13, 0.27, n_b).astype(np.float32) * (1.0 - 0.45 * h_ratio)

        ang = b_angles[b_id]
        br_len = max_r * b_len_jitter[b_id]
        droop = b_droop[b_id]

        # Progress along spine u in [0.06, 1.0], biased toward dense outer plumose sprigs
        u = np.power(g_rng.uniform(0.02, 1.0, count), 0.68).astype(np.float32)

        # Curved botanical spine: droops under weight in the middle, curls gently upward at fresh tip
        spine_r = u * br_len
        spine_y = y0 + 0.08 * (1.0 - h_ratio) - droop * (u ** 1.45) + 0.11 * (u ** 3.2) * br_len
        dir_x = np.cos(ang)
        dir_z = np.sin(ang)
        perp_x = -dir_z
        perp_z = dir_x

        # Sub-branch sprigs: paired left/right lateral shoots (-1, +1) plus central spine core (0)
        role_u = g_rng.random(count)
        sprig_side = np.where(role_u < 0.14, 0.0, np.where(role_u < 0.57, -1.0, 1.0)).astype(np.float32)
        # Sprigs step along the spine in discrete whorls for authentic conifer architecture
        n_whorls = max(4, int(9 * (1.1 - 0.5 * h_ratio)))
        whorl_phase = np.floor(u * n_whorls) / n_whorls
        sprig_t = g_rng.uniform(0.0, 1.0, count).astype(np.float32)
        sprig_span = br_len * (0.26 * (1.0 - 0.55 * u) + 0.045) * (0.35 + 0.65 * sprig_t)

        # Sprigs sweep forward ~38 degrees toward branch tip and fan slightly upward/downward
        fwd_sweep = sprig_span * 0.62 * np.abs(sprig_side)
        lat_offset = sprig_side * sprig_span * 0.78
        needle_rad = g_rng.uniform(0.008, 0.046, count).astype(np.float32) * (1.1 - 0.35 * h_ratio)
        needle_phi = g_rng.uniform(0.0, math.tau, count).astype(np.float32)

        # World coordinates
        r_total = spine_r + fwd_sweep + np.cos(needle_phi) * needle_rad * 0.65
        px = dir_x * r_total + perp_x * (lat_offset + np.cos(needle_phi) * needle_rad)
        pz = dir_z * r_total + perp_z * (lat_offset + np.cos(needle_phi) * needle_rad)
        py = (spine_y
              + np.sin(needle_phi) * needle_rad * 0.82
              + 0.025 * np.sin(whorl_phase * math.pi * 4.0)
              + 0.018 * (sprig_t ** 1.6) * np.abs(sprig_side))
        py = np.clip(py, 0.08, height + 0.04).astype(np.float32)

        pos = np.stack([px, py, pz], axis=1).astype(np.float32)

        # 3D botanical surface normals: outward along shoot + upward needle lift + sprig splay
        nx = dir_x * (0.55 + 0.45 * u) + perp_x * (sprig_side * 0.42 + np.cos(needle_phi) * 0.35)
        ny = 0.42 + 0.48 * np.sin(needle_phi) + 0.24 * (u ** 2)
        nz = dir_z * (0.55 + 0.45 * u) + perp_z * (sprig_side * 0.42 + np.cos(needle_phi) * 0.35)
        norm = _normalize_normals(np.stack([nx, ny, nz], axis=1))

        # Coloration: deep interior shadows -> rich mid pine -> bright fresh spring tips
        tip_freshness = np.clip((u - 0.58) / 0.42, 0.0, 1.0) * (0.55 + 0.45 * sprig_t)
        interior_mix = np.clip(u * 0.82 + 0.18 * (0.5 + 0.5 * np.sin(needle_phi)), 0.0, 1.0)[:, None]
        rgb = col_dark[None, :] * (1.0 - interior_mix) + col_mid[None, :] * interior_mix
        tip_w = (tip_freshness ** 1.35)[:, None]
        rgb = rgb * (1.0 - 0.85 * tip_w) + col_light[None, :] * (0.85 * tip_w)
        # Subtle organic needle-to-needle hue jitter
        jitter = g_rng.uniform(0.88, 1.13, (count, 1)).astype(np.float32)
        rgb = np.clip(rgb * jitter, 0.0, 1.0)

        # Directional character mapping based on 3D normal/shoot orientation
        # Outer upward tips get crisp spark/V glyphs ("vyY+*."), inner woody spines get ("/\|kfJ71xil")
        slope_idx = np.clip(
            ((np.arctan2(norm[:, 0], np.maximum(0.05, np.abs(norm[:, 1]))) + 1.2) / 2.4 * (len(needle_vocab) - 1)),
            0,
            len(needle_vocab) - 1,
        ).astype(int)
        rand_idx = g_rng.integers(0, len(needle_vocab), count)
        choose_dir = g_rng.random(count) < 0.62
        chars = needle_vocab[np.where(choose_dir, slope_idx, rand_idx)]

        emissive = (0.05 + 0.16 * (tip_freshness ** 1.8)).astype(np.float32)
        size_t = np.where(u > 0.82, 0, np.where(u < 0.25, 2, 1)).astype(np.int8)

        # Optional snow settled on upper-facing outer branch shelves
        if cfg.show_snow_on_tree and cfg.snow_accumulation > 0.01:
            snow_prob = (
                cfg.snow_accumulation
                * 0.34
                * np.clip(norm[:, 1], 0.0, 1.0)
                * (0.35 + 0.65 * u)
            )
            is_snow = g_rng.random(count) < snow_prob
            if np.any(is_snow):
                snow_blend = g_rng.uniform(0.68, 0.96, (int(is_snow.sum()), 1)).astype(np.float32)
                rgb[is_snow] = rgb[is_snow] * (1.0 - snow_blend) + col_snow[None, :] * snow_blend
                chars[is_snow] = snow_vocab[g_rng.integers(0, len(snow_vocab), int(is_snow.sum()))]
                norm[is_snow] = _normalize_normals(norm[is_snow] + np.array([[0.0, 0.65, 0.0]], dtype=np.float32))
                emissive[is_snow] = 0.18

        # Botanical growth choreography: trunk-to-tip & bottom-tier-to-crown wave
        cue_start = (
            0.22
            + reveal * (0.54 * h_ratio + 0.26 * u + 0.05 * sprig_t)
        ).astype(np.float32)
        cue_dur = np.full(count, max(0.28, reveal * 0.19), dtype=np.float32)
        cue_phase = m_rng.uniform(0.0, math.tau, count).astype(np.float32)

        chunks.append({
            "pos": pos,
            "norm": norm,
            "rgb": rgb.astype(np.float32),
            "chars": chars,
            "size_tier": size_t,
            "emissive": emissive,
            "cue_start": cue_start,
            "cue_dur": cue_dur,
            "cue_phase": cue_phase,
            "cue_kind": np.full(count, CUE_GROW, dtype=np.int8),
        })

    # 3. Apical crown leader spire at the very top of the tree
    n_leader = max(90, cfg.foliage_count // 160)
    ly = g_rng.uniform(height * 0.88, height + 0.06, n_leader).astype(np.float32)
    l_taper = np.clip(1.0 - (ly - height * 0.88) / max(0.05, height * 0.18), 0.04, 1.0)
    l_rad = g_rng.uniform(0.0, 0.11, n_leader).astype(np.float32) * l_taper
    l_ang = g_rng.uniform(0.0, math.tau, n_leader).astype(np.float32)
    l_pos = np.stack([np.cos(l_ang) * l_rad, ly, np.sin(l_ang) * l_rad], axis=1).astype(np.float32)
    l_norm = _normalize_normals(np.stack([np.cos(l_ang) * 0.6, np.full_like(ly, 0.8), np.sin(l_ang) * 0.6], axis=1))
    l_rgb = np.tile((col_mid * 0.45 + col_light * 0.55)[None, :], (n_leader, 1)).astype(np.float32)
    l_chars = np.array(list("^|!vy+*"), dtype="<U1")[g_rng.integers(0, 7, n_leader)]
    chunks.append({
        "pos": l_pos,
        "norm": l_norm,
        "rgb": l_rgb,
        "chars": l_chars,
        "size_tier": np.zeros(n_leader, dtype=np.int8),
        "emissive": np.full(n_leader, 0.14, dtype=np.float32),
        "cue_start": np.full(n_leader, 0.25 + reveal * 0.78, dtype=np.float32),
        "cue_dur": np.full(n_leader, max(0.25, reveal * 0.15), dtype=np.float32),
        "cue_phase": m_rng.uniform(0.0, math.tau, n_leader).astype(np.float32),
        "cue_kind": np.full(n_leader, CUE_GROW, dtype=np.int8),
    })

    return _pack_chunks(chunks)
