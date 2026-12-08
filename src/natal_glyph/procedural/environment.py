"""3D volumetric background environment: pine forest, starfield, 3D aurora, snowy ground, falling snow and prelude golden swirl."""
from __future__ import annotations

import math
from typing import Any
import numpy as np

from ..core.easing import CUE_STILL, CUE_TWINKLE
from ..core.palette import get_palette
from ..core.rng import DualRNG
from ..core.settings import SceneSettings


def build_environment(cfg: SceneSettings, rng: DualRNG) -> dict[str, Any]:
    """Generate background 3D forest, starfield, 3D aurora curtains, snowfield, falling snow and prelude swirl."""
    pal = get_palette(cfg.palette)
    g_rng = rng.geometry
    m_rng = rng.motion

    col_snow = np.array(pal["snow"], dtype=np.float32) / 255.0
    col_ground = np.array(pal["ground"], dtype=np.float32) / 255.0
    col_fol_dark = np.array(pal["foliage_dark"], dtype=np.float32) / 255.0
    col_aurora = np.array(pal["aurora"], dtype=np.float32) / 255.0
    col_gold = np.array(pal["gold"], dtype=np.float32) / 255.0
    col_hot = np.array(pal["bulb_hot"], dtype=np.float32) / 255.0
    col_moon = np.array(pal["moon"], dtype=np.float32) / 255.0

    g_chunks: list[dict[str, Any]] = []
    h_chunks: list[dict[str, Any]] = []

    # 1. Snow-covered 3D rolling terrain floor scaled by snow_accumulation
    n_ground = int(750 + 1350 * cfg.snow_accumulation)
    gr_r = np.sqrt(g_rng.uniform(0.04, 1.0, n_ground)).astype(np.float32) * 4.4
    gr_a = g_rng.uniform(0.0, math.tau, n_ground).astype(np.float32)
    gr_x = np.cos(gr_a) * gr_r
    gr_z = np.sin(gr_a) * gr_r
    # Gentle snowbank dunes
    gr_y = (-0.02 + 0.055 * cfg.snow_accumulation * (np.sin(gr_x * 1.4) * np.cos(gr_z * 1.3) + 0.6)).astype(np.float32)
    gr_pos = np.stack([gr_x, gr_y, gr_z], axis=1)
    gr_norm = np.tile(np.array([[0.0, 1.0, 0.0]], dtype=np.float32), (n_ground, 1))

    acc_mix = (0.30 + 0.55 * cfg.snow_accumulation) * np.clip(1.0 - gr_r / 5.4, 0.15, 1.0)
    gr_rgb = (col_ground[None, :] * (1.0 - acc_mix[:, None]) + col_snow[None, :] * acc_mix[:, None]).astype(np.float32)
    sparkle_mask = g_rng.random(n_ground) < (0.10 + 0.15 * cfg.snow_accumulation)
    gr_rgb[sparkle_mask] = np.clip(col_snow[None, :] * 1.08, 0.0, 1.0)
    gr_chars = np.where(sparkle_mask, "*", np.array(list(".,~_:'"), dtype="<U1")[g_rng.integers(0, 6, n_ground)])
    gr_em = np.where(sparkle_mask, 0.42, 0.06).astype(np.float32)

    g_chunks.append({
        "pos": gr_pos,
        "norm": gr_norm,
        "rgb": gr_rgb,
        "chars": gr_chars,
        "size_tier": np.zeros(n_ground, dtype=np.int8),
        "emissive": gr_em,
        "cue_start": np.zeros(n_ground, dtype=np.float32),
        "cue_dur": np.full(n_ground, 0.35, dtype=np.float32),
        "cue_phase": m_rng.uniform(0.0, math.tau, n_ground).astype(np.float32),
        "cue_kind": np.where(sparkle_mask, CUE_TWINKLE, CUE_STILL).astype(np.int8),
    })

    # 2. Volumetric 3D Background Pine Forest
    if cfg.show_forest and cfg.forest_count > 0:
        n_trees = int(cfg.forest_count)
        pts_per_pine = 28
        f_pts, f_nrm, f_rgb, f_chr = [], [], [], []
        pine_vocab = np.array(list("^/\\|x*."), dtype="<U1")

        for _ in range(n_trees):
            # Distribute behind and flanking the hero stage in a wide amphitheater arc
            arc = float(g_rng.uniform(math.pi * 0.12, math.pi * 0.88))
            dist = float(g_rng.uniform(3.2, 6.2))
            tx = math.cos(arc) * dist * 1.15
            tz = -abs(math.sin(arc)) * dist - 0.6
            th = float(g_rng.uniform(1.15, 2.65))
            tw = th * float(g_rng.uniform(0.24, 0.36))

            py = g_rng.uniform(0.05, th, pts_per_pine).astype(np.float32)
            pr = tw * (1.0 - py / th) * np.sqrt(g_rng.uniform(0.1, 1.0, pts_per_pine)).astype(np.float32)
            pa = g_rng.uniform(0.0, math.tau, pts_per_pine).astype(np.float32)
            px = tx + np.cos(pa) * pr
            pz = tz + np.sin(pa) * pr

            f_pts.append(np.stack([px, py, pz], axis=1))
            f_nrm.append(np.stack([np.cos(pa) * 0.6, np.full_like(py, 0.8), np.sin(pa) * 0.6], axis=1))
            mist = min(0.55, (dist - 2.8) * 0.11)
            c_tree = col_fol_dark * (1.0 - mist) + col_ground * mist
            if cfg.snow_accumulation > 0.25:
                c_tree = c_tree * 0.82 + col_snow * (0.18 * cfg.snow_accumulation)
            f_rgb.append(np.tile(c_tree[None, :], (pts_per_pine, 1)))
            f_chr.append(pine_vocab[g_rng.integers(0, len(pine_vocab), pts_per_pine)])

        all_fp = np.concatenate(f_pts, axis=0).astype(np.float32)
        n_fp = len(all_fp)
        g_chunks.append({
            "pos": all_fp,
            "norm": np.concatenate(f_nrm, axis=0).astype(np.float32),
            "rgb": np.clip(np.concatenate(f_rgb, axis=0), 0.0, 1.0).astype(np.float32),
            "chars": np.concatenate(f_chr, axis=0).astype("<U1"),
            "size_tier": np.zeros(n_fp, dtype=np.int8),
            "emissive": np.full(n_fp, 0.05, dtype=np.float32),
            "cue_start": np.zeros(n_fp, dtype=np.float32),
            "cue_dur": np.full(n_fp, 0.3, dtype=np.float32),
            "cue_phase": np.zeros(n_fp, dtype=np.float32),
            "cue_kind": np.full(n_fp, CUE_STILL, dtype=np.int8),
        })

    # 3. 3D Starfield Dome & Optional Moon
    if cfg.star_count > 0:
        n_stars = int(cfg.star_count)
        sx = g_rng.uniform(-7.2, 7.2, n_stars).astype(np.float32)
        sy = g_rng.uniform(1.6, 7.6, n_stars).astype(np.float32)
        sz = g_rng.uniform(-8.5, -4.8, n_stars).astype(np.float32)
        strength = g_rng.uniform(0.35, 1.0, n_stars).astype(np.float32)
        s_rgb = (np.array([[0.78, 0.86, 1.0]], dtype=np.float32) * strength[:, None]).astype(np.float32)
        s_chars = np.where(strength > 0.84, "+", np.where(strength > 0.62, "*", "."))
        g_chunks.append({
            "pos": np.stack([sx, sy, sz], axis=1),
            "norm": np.tile(np.array([[0.0, 0.0, 1.0]], dtype=np.float32), (n_stars, 1)),
            "rgb": s_rgb,
            "chars": s_chars.astype("<U1"),
            "size_tier": np.zeros(n_stars, dtype=np.int8),
            "emissive": (0.65 + 0.55 * strength).astype(np.float32),
            "cue_start": np.zeros(n_stars, dtype=np.float32),
            "cue_dur": np.full(n_stars, 0.3, dtype=np.float32),
            "cue_phase": m_rng.uniform(0.0, math.tau, n_stars).astype(np.float32),
            "cue_kind": np.full(n_stars, CUE_TWINKLE, dtype=np.int8),
        })

    if cfg.show_moon:
        mx, my, mz = 2.65, float(cfg.tree_height) + 1.05, -5.8
        n_m = 95
        ma = g_rng.uniform(0.0, math.tau, n_m).astype(np.float32)
        mr = np.sqrt(g_rng.uniform(0.0, 1.0, n_m)).astype(np.float32) * 0.42
        m_pos = np.stack([mx + np.cos(ma) * mr, my + np.sin(ma) * mr, np.full_like(mr, mz)], axis=1)
        g_chunks.append({
            "pos": m_pos,
            "norm": np.tile(np.array([[0.0, 0.0, 1.0]], dtype=np.float32), (n_m, 1)),
            "rgb": np.tile(col_moon[None, :], (n_m, 1)).astype(np.float32),
            "chars": np.array(list("@0Oo*."), dtype="<U1")[g_rng.integers(0, 6, n_m)],
            "size_tier": np.ones(n_m, dtype=np.int8),
            "emissive": np.full(n_m, 1.05, dtype=np.float32),
            "cue_start": np.zeros(n_m, dtype=np.float32),
            "cue_dur": np.full(n_m, 0.3, dtype=np.float32),
            "cue_phase": np.zeros(n_m, dtype=np.float32),
            "cue_kind": np.full(n_m, CUE_STILL, dtype=np.int8),
        })
        h_chunks.append({
            "pos": np.array([[mx, my, mz]], dtype=np.float32),
            "rgb": col_moon[None, :].astype(np.float32),
            "radius": np.array([0.95], dtype=np.float32),
            "intensity": np.array([0.48], dtype=np.float32),
            "cue_start": np.zeros(1, dtype=np.float32),
            "cue_dur": np.full(1, 0.3, dtype=np.float32),
            "cue_phase": np.zeros(1, dtype=np.float32),
            "cue_kind": np.full(1, CUE_STILL, dtype=np.int8),
        })

    # 4. 3D Aurora Borealis Ribbons
    aurora_data: dict[str, Any] = {
        "pos": np.zeros((0, 3), dtype=np.float32),
        "rgb": np.zeros((0, 3), dtype=np.float32),
        "phase": np.zeros((0,), dtype=np.float32),
        "chars": np.empty((0,), dtype="<U1"),
    }
    if cfg.show_aurora:
        au_pts, au_rgb, au_ph = [], [], []
        for band in range(3):
            u_a = np.linspace(-1.0, 1.0, 120, dtype=np.float32)
            ax = u_a * 5.8
            az = -5.4 - band * 0.45 + 0.65 * np.sin(u_a * 3.1 + band)
            for v_step in range(5):
                ay = (float(cfg.tree_height) * 0.85 + 0.9 + band * 0.42
                      + v_step * 0.16 + 0.38 * np.sin(u_a * 4.2 + band * 1.4))
                au_pts.append(np.stack([ax, ay, az], axis=1))
                fade = (1.0 - v_step / 5.5) * (0.42 + 0.25 * (1.0 - np.abs(u_a)))
                au_rgb.append(col_aurora[None, :] * fade[:, None])
                au_ph.append(u_a * 3.5 + band * 1.7 + v_step * 0.3)

        all_au = np.concatenate(au_pts, axis=0).astype(np.float32)
        aurora_data = {
            "pos": all_au,
            "rgb": np.clip(np.concatenate(au_rgb, axis=0), 0.0, 1.0).astype(np.float32),
            "phase": np.concatenate(au_ph, axis=0).astype(np.float32),
            "chars": np.array(list("~:;|!."), dtype="<U1")[g_rng.integers(0, 6, len(all_au))],
        }
        # Soft atmospheric aurora glow anchors
        au_anchors = all_au[::32]
        h_chunks.append({
            "pos": au_anchors,
            "rgb": np.tile(col_aurora[None, :], (len(au_anchors), 1)).astype(np.float32),
            "radius": np.full(len(au_anchors), 0.72, dtype=np.float32),
            "intensity": np.full(len(au_anchors), 0.20, dtype=np.float32),
            "cue_start": np.zeros(len(au_anchors), dtype=np.float32),
            "cue_dur": np.full(len(au_anchors), 0.3, dtype=np.float32),
            "cue_phase": np.arange(len(au_anchors), dtype=np.float32),
            "cue_kind": np.full(len(au_anchors), CUE_TWINKLE, dtype=np.int8),
        })

    # 5. Dynamic 3D Snowfall Particles
    n_snow = int(cfg.snow_count) if cfg.show_snow else 0
    if n_snow > 0:
        snow_data = {
            "pos": np.stack([
                g_rng.uniform(-3.6, 3.6, n_snow),
                g_rng.uniform(-0.2, cfg.tree_height + 1.5, n_snow),
                g_rng.uniform(-3.2, 3.2, n_snow),
            ], axis=1).astype(np.float32),
            "speed": g_rng.uniform(0.24, 0.74, n_snow).astype(np.float32),
            "drift": g_rng.uniform(-0.28, 0.28, n_snow).astype(np.float32),
            "phase": m_rng.uniform(0.0, math.tau, n_snow).astype(np.float32),
            "chars": np.array(list("*+.'·"), dtype="<U1")[g_rng.integers(0, 5, n_snow)],
            "size_tier": np.where(g_rng.random(n_snow) > 0.72, 1, 0).astype(np.int8),
            "rgb": np.tile(col_snow[None, :], (n_snow, 1)).astype(np.float32),
        }
    else:
        snow_data = {
            "pos": np.zeros((0, 3), dtype=np.float32),
            "speed": np.zeros((0,), dtype=np.float32),
            "drift": np.zeros((0,), dtype=np.float32),
            "phase": np.zeros((0,), dtype=np.float32),
            "chars": np.empty((0,), dtype="<U1"),
            "size_tier": np.zeros((0,), dtype=np.int8),
            "rgb": np.zeros((0, 3), dtype=np.float32),
        }

    # 6. Golden Spark Prelude Swirl (0.0s - 1.2s vortex rising from base into trunk ignition)
    n_swirl = 180
    sw_u = np.linspace(0.0, 1.0, n_swirl, dtype=np.float32)
    swirl_data = {
        "u": sw_u,
        "angle0": m_rng.uniform(0.0, math.tau, n_swirl).astype(np.float32),
        "rad0": (0.18 + 1.15 * (1.0 - sw_u) * g_rng.uniform(0.65, 1.25, n_swirl)).astype(np.float32),
        "rgb": (col_gold[None, :] * 0.55 + col_hot[None, :] * 0.45 + np.zeros((n_swirl, 3), dtype=np.float32)).astype(np.float32),
        "chars": np.array(list("*+.'"), dtype="<U1")[g_rng.integers(0, 4, n_swirl)],
    }

    static_glyphs = (
        {k: np.concatenate([c[k] for c in g_chunks], axis=0) for k in g_chunks[0]}
        if g_chunks else {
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
    )
    static_halos = (
        {k: np.concatenate([c[k] for c in h_chunks], axis=0) for k in h_chunks[0]}
        if h_chunks else {
            "pos": np.zeros((0, 3), dtype=np.float32),
            "rgb": np.zeros((0, 3), dtype=np.float32),
            "radius": np.zeros((0,), dtype=np.float32),
            "intensity": np.zeros((0,), dtype=np.float32),
            "cue_start": np.zeros((0,), dtype=np.float32),
            "cue_dur": np.ones((0,), dtype=np.float32),
            "cue_phase": np.zeros((0,), dtype=np.float32),
            "cue_kind": np.zeros((0,), dtype=np.int8),
        }
    )

    return {
        "glyphs": static_glyphs,
        "halos": static_halos,
        "aurora": aurora_data,
        "snow": snow_data,
        "prelude_swirl": swirl_data,
    }
