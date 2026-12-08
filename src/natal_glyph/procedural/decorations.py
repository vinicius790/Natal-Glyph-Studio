"""3D microglyph ornaments (baubles), draped helical garlands with bulbs/sparks, and 10-facet pyramidal star topper."""
from __future__ import annotations

import math
from typing import Any
import numpy as np

from ..core.easing import CUE_POP, CUE_STREAM, CUE_TWINKLE, CUE_WIPE
from ..core.palette import get_palette
from ..core.rng import DualRNG
from ..core.settings import SceneSettings


def _empty_glyphs() -> dict[str, Any]:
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


def _empty_halos() -> dict[str, Any]:
    return {
        "pos": np.zeros((0, 3), dtype=np.float32),
        "rgb": np.zeros((0, 3), dtype=np.float32),
        "radius": np.zeros((0,), dtype=np.float32),
        "intensity": np.zeros((0,), dtype=np.float32),
        "cue_start": np.zeros((0,), dtype=np.float32),
        "cue_dur": np.ones((0,), dtype=np.float32),
        "cue_phase": np.zeros((0,), dtype=np.float32),
        "cue_kind": np.zeros((0,), dtype=np.int8),
    }


def _concat(chunks: list[dict[str, Any]], empty_fn: Any) -> dict[str, Any]:
    if not chunks:
        return empty_fn()
    return {k: np.concatenate([c[k] for c in chunks], axis=0) for k in chunks[0]}


def _norm3(v: np.ndarray) -> np.ndarray:
    return (v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)).astype(np.float32)


def _fibonacci_sphere(n: int) -> np.ndarray:
    idx = np.arange(n, dtype=np.float32) + 0.5
    phi = np.arccos(1.0 - 2.0 * idx / n)
    theta = math.pi * (1.0 + 5.0 ** 0.5) * idx
    return np.stack([np.sin(phi) * np.cos(theta), np.cos(phi), np.sin(phi) * np.sin(theta)], axis=1).astype(np.float32)


def build_decorations(cfg: SceneSettings, rng: DualRNG) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build 3D baubles, draped helical garland + warm bulbs + sparks, and 10-facet pyramidal star topper."""
    pal = get_palette(cfg.palette)
    g_rng = rng.geometry
    m_rng = rng.motion

    height = float(cfg.tree_height)
    width = float(cfg.tree_width)
    reveal = float(cfg.reveal_seconds)
    shape_w = {"classic": 1.00, "slim": 0.76, "full": 1.14, "layered": 1.04}.get(cfg.tree_shape, 1.0)

    g_chunks: list[dict[str, Any]] = []
    h_chunks: list[dict[str, Any]] = []

    col_red = np.array(pal["red"], dtype=np.float32) / 255.0
    col_gold = np.array(pal["gold"], dtype=np.float32) / 255.0
    col_silver = np.array(pal["silver"], dtype=np.float32) / 255.0
    col_bulb = np.array(pal["bulb"], dtype=np.float32) / 255.0
    col_hot = np.array(pal["bulb_hot"], dtype=np.float32) / 255.0

    # ------------------------------------------------------------------
    # 1. 3D Spherical Microglyph Baubles with golden cap ring, engraved band & GLINT halo
    # ------------------------------------------------------------------
    if cfg.show_ornaments and cfg.ornament_count > 0:
        n_orn = int(cfg.ornament_count)
        sphere_dirs = _fibonacci_sphere(34)
        band_mask = np.abs(sphere_dirs[:, 1]) < 0.20

        # Golden crown/ring points on top of each bauble
        ring_ang = np.linspace(0.0, math.tau, 8, endpoint=False, dtype=np.float32)
        cap_pts = np.stack([
            0.26 * np.cos(ring_ang),
            np.full(8, 1.14, dtype=np.float32),
            0.26 * np.sin(ring_ang),
        ], axis=1)
        cap_norms = _norm3(np.stack([np.cos(ring_ang), np.full(8, 0.5, dtype=np.float32), np.sin(ring_ang)], axis=1))

        palette_choices = [col_red, col_gold, col_silver, col_red]
        bauble_vocab = np.array(list("@0Oo*+."), dtype="<U1")
        band_vocab = np.array(list("=#*+:"), dtype="<U1")

        orn_halo_pos = []
        orn_halo_rgb = []
        orn_halo_rad = []
        orn_halo_start = []
        orn_halo_phase = []

        golden_angle = 2.39996323
        for i in range(n_orn):
            u_h = (i + 0.5) / n_orn
            y = 0.42 + u_h * (height - 0.88) + float(g_rng.uniform(-0.10, 0.10))
            y = max(0.34, min(height - 0.30, y))
            theta = i * golden_angle + float(g_rng.uniform(-0.24, 0.24))
            cone_r = width * shape_w * ((1.0 - y / height) ** 0.90) * float(g_rng.uniform(0.84, 0.98))
            cx = math.cos(theta) * cone_r
            cz = math.sin(theta) * cone_r
            rad = float(g_rng.uniform(0.068, 0.105))
            base_col = palette_choices[int(g_rng.integers(0, len(palette_choices)))]
            accent_col = col_gold if base_col is not col_gold else col_silver

            center = np.array([[cx, y, cz]], dtype=np.float32)
            s_pos = center + sphere_dirs * rad
            s_rgb = np.tile(base_col[None, :], (len(sphere_dirs), 1))
            # Engraved equatorial band + specular top glint
            s_rgb[band_mask] = accent_col[None, :] * 1.12
            glint_mask = (sphere_dirs[:, 1] > 0.55) & (sphere_dirs[:, 2] > 0.25)
            s_rgb[glint_mask] = np.clip(s_rgb[glint_mask] * 0.45 + col_hot[None, :] * 0.75, 0.0, 1.0)

            s_chars = bauble_vocab[g_rng.integers(0, len(bauble_vocab), len(sphere_dirs))]
            s_chars[band_mask] = band_vocab[g_rng.integers(0, len(band_vocab), int(band_mask.sum()))]
            s_emissive = np.where(glint_mask, 0.72, np.where(band_mask, 0.38, 0.22)).astype(np.float32)

            # Attach golden hanging loop/ring
            c_pos = center + cap_pts * rad
            c_rgb = np.tile((col_gold * 1.08)[None, :], (len(cap_pts), 1))
            c_chars = np.array(list("o+*:o+*:"), dtype="<U1")
            c_emissive = np.full(len(cap_pts), 0.45, dtype=np.float32)

            all_pos = np.concatenate([s_pos, c_pos], axis=0).astype(np.float32)
            all_norm = np.concatenate([sphere_dirs, cap_norms], axis=0).astype(np.float32)
            all_rgb = np.clip(np.concatenate([s_rgb, c_rgb], axis=0), 0.0, 1.0).astype(np.float32)
            all_chars = np.concatenate([s_chars, c_chars], axis=0)
            all_em = np.concatenate([s_emissive, c_emissive], axis=0)

            c_start = float(reveal * 0.62 + u_h * (reveal * 0.32))
            c_phase = float(m_rng.uniform(0.0, math.tau))
            n_pts = len(all_pos)

            g_chunks.append({
                "pos": all_pos,
                "norm": all_norm,
                "rgb": all_rgb,
                "chars": all_chars,
                "size_tier": np.ones(n_pts, dtype=np.int8),
                "emissive": all_em,
                "cue_start": np.full(n_pts, c_start, dtype=np.float32),
                "cue_dur": np.full(n_pts, 0.52, dtype=np.float32),
                "cue_phase": np.full(n_pts, c_phase, dtype=np.float32),
                "cue_kind": np.full(n_pts, CUE_POP, dtype=np.int8),
            })

            # GLINT halo at specular shoulder of each bauble
            orn_halo_pos.append([cx + rad * 0.24, y + rad * 0.28, cz + rad * 0.32])
            orn_halo_rgb.append(np.clip(base_col * 0.65 + col_hot * 0.35, 0.0, 1.0))
            orn_halo_rad.append(rad * 1.75)
            orn_halo_start.append(c_start + 0.08)
            orn_halo_phase.append(c_phase)

        if orn_halo_pos:
            h_chunks.append({
                "pos": np.array(orn_halo_pos, dtype=np.float32),
                "rgb": np.array(orn_halo_rgb, dtype=np.float32),
                "radius": np.array(orn_halo_rad, dtype=np.float32),
                "intensity": np.full(len(orn_halo_pos), 0.38 * max(0.3, cfg.glow), dtype=np.float32),
                "cue_start": np.array(orn_halo_start, dtype=np.float32),
                "cue_dur": np.full(len(orn_halo_pos), 0.50, dtype=np.float32),
                "cue_phase": np.array(orn_halo_phase, dtype=np.float32),
                "cue_kind": np.full(len(orn_halo_pos), CUE_POP, dtype=np.int8),
            })

    # ------------------------------------------------------------------
    # 2. Helical Garland with Gravitational Catenary Drape, Warm Bulbs, Halos & Sparks (CUE_WIPE)
    # ------------------------------------------------------------------
    turns = max(5.5, cfg.tree_tiers * 0.72)
    swags_per_turn = 7.0
    wipe_base = reveal * 0.40
    wipe_span = max(0.75, reveal * 0.52)

    if cfg.show_garland:
        n_gar = max(650, cfg.light_count * 4)
        p_g = np.linspace(0.0, 1.0, n_gar, dtype=np.float32)
        y_base = 0.30 + p_g * (height - 0.60)
        theta_g = p_g * (math.tau * turns) - 0.6
        # Gravitational catenary drape between anchor branches
        swag_phase = (p_g * turns * swags_per_turn) % 1.0
        drape = 4.0 * swag_phase * (1.0 - swag_phase)  # 0 at branch pins, 1 at catenary belly
        drape_drop = (0.115 * (1.0 - 0.55 * (y_base / height)) * drape).astype(np.float32)
        y_g = y_base - drape_drop
        r_g = (width * shape_w * ((1.0 - y_base / height) ** 0.91) * (0.97 + 0.045 * drape)).astype(np.float32)

        # Twisted golden cord micro-jitter
        twist_ang = p_g * 260.0
        gx = np.cos(theta_g) * r_g + np.cos(twist_ang) * 0.012
        gz = np.sin(theta_g) * r_g + np.sin(twist_ang) * 0.012
        gy = y_g + np.sin(twist_ang) * 0.010
        g_pos = np.stack([gx, gy, gz], axis=1).astype(np.float32)
        g_norm = _norm3(np.stack([np.cos(theta_g), np.full_like(p_g, 0.35), np.sin(theta_g)], axis=1))

        shimmer = (0.78 + 0.28 * np.sin(p_g * 190.0))[:, None]
        g_rgb = np.clip(col_gold[None, :] * shimmer, 0.0, 1.0).astype(np.float32)
        g_chars = np.array(list("~=-+*.:"), dtype="<U1")[g_rng.integers(0, 7, n_gar)]
        g_starts = (wipe_base + p_g * wipe_span).astype(np.float32)

        g_chunks.append({
            "pos": g_pos,
            "norm": g_norm,
            "rgb": g_rgb,
            "chars": g_chars,
            "size_tier": np.zeros(n_gar, dtype=np.int8),
            "emissive": np.full(n_gar, 0.42, dtype=np.float32),
            "cue_start": g_starts,
            "cue_dur": np.full(n_gar, 0.34, dtype=np.float32),
            "cue_phase": m_rng.uniform(0.0, math.tau, n_gar).astype(np.float32),
            "cue_kind": np.full(n_gar, CUE_WIPE, dtype=np.int8),
        })

    if cfg.show_lights and cfg.light_count > 0:
        n_lights = int(cfg.light_count)
        p_l = np.linspace(0.0, 1.0, n_lights, dtype=np.float32)
        y_base = 0.30 + p_l * (height - 0.60)
        theta_l = p_l * (math.tau * turns) - 0.6
        swag_phase = (p_l * turns * swags_per_turn) % 1.0
        drape = 4.0 * swag_phase * (1.0 - swag_phase)
        y_l = y_base - (0.115 * (1.0 - 0.55 * (y_base / height)) * drape)
        r_l = width * shape_w * ((1.0 - y_base / height) ** 0.91) * (0.985 + 0.045 * drape)

        lx = (np.cos(theta_l) * r_l).astype(np.float32)
        lz = (np.sin(theta_l) * r_l).astype(np.float32)
        ly = y_l.astype(np.float32)
        l_pos = np.stack([lx, ly, lz], axis=1)
        l_norm = _norm3(np.stack([np.cos(theta_l), np.full_like(p_l, 0.45), np.sin(theta_l)], axis=1))
        l_starts = (wipe_base + p_l * wipe_span).astype(np.float32)
        l_phases = m_rng.uniform(0.0, math.tau, n_lights).astype(np.float32)

        # Warm glowing bulb core glyphs + surrounding micro-sparks
        b_rgb = np.tile(col_hot[None, :], (n_lights, 1)).astype(np.float32)
        b_chars = np.array(list("@*+#"), dtype="<U1")[g_rng.integers(0, 4, n_lights)]
        g_chunks.append({
            "pos": l_pos,
            "norm": l_norm,
            "rgb": b_rgb,
            "chars": b_chars,
            "size_tier": np.full(n_lights, 2, dtype=np.int8),
            "emissive": np.full(n_lights, 1.15, dtype=np.float32),
            "cue_start": l_starts,
            "cue_dur": np.full(n_lights, 0.36, dtype=np.float32),
            "cue_phase": l_phases,
            "cue_kind": np.full(n_lights, CUE_TWINKLE, dtype=np.int8),
        })

        # Effervescent sparks around every bulb
        n_sparks = n_lights * 2
        sp_parent = np.repeat(np.arange(n_lights), 2)
        sp_offset = g_rng.normal(0.0, 0.032, (n_sparks, 3)).astype(np.float32)
        sp_pos = l_pos[sp_parent] + sp_offset
        sp_rgb = np.tile((col_bulb * 0.75 + col_hot * 0.25)[None, :], (n_sparks, 1)).astype(np.float32)
        sp_chars = np.array(list(".*'+:"), dtype="<U1")[g_rng.integers(0, 5, n_sparks)]
        g_chunks.append({
            "pos": sp_pos,
            "norm": l_norm[sp_parent],
            "rgb": sp_rgb,
            "chars": sp_chars,
            "size_tier": np.zeros(n_sparks, dtype=np.int8),
            "emissive": np.full(n_sparks, 0.92, dtype=np.float32),
            "cue_start": l_starts[sp_parent] + 0.04,
            "cue_dur": np.full(n_sparks, 0.38, dtype=np.float32),
            "cue_phase": l_phases[sp_parent] + 1.3,
            "cue_kind": np.full(n_sparks, CUE_WIPE, dtype=np.int8),
        })

        # Warm volumetric halos for bulbs
        h_chunks.append({
            "pos": l_pos,
            "rgb": np.tile(col_bulb[None, :], (n_lights, 1)).astype(np.float32),
            "radius": np.full(n_lights, 0.135, dtype=np.float32),
            "intensity": np.full(n_lights, 0.58 * max(0.25, cfg.glow), dtype=np.float32),
            "cue_start": l_starts,
            "cue_dur": np.full(n_lights, 0.40, dtype=np.float32),
            "cue_phase": l_phases,
            "cue_kind": np.full(n_lights, CUE_TWINKLE, dtype=np.int8),
        })

    # ------------------------------------------------------------------
    # 3. 3D 10-Facet Pyramidal Star Topper with CUE_STREAM and Double Golden Halo
    # ------------------------------------------------------------------
    star_y = height + 0.15
    outer_r = 0.255
    inner_r = 0.108
    apex_z = 0.082

    # 10 perimeter vertices in XY plane + front/back pyramidal apexes -> 10 front + 10 back facets (10-sector 3D star)
    angles_10 = -math.pi / 2.0 + np.arange(10, dtype=np.float32) * (math.pi / 5.0)
    radii_10 = np.where(np.arange(10) % 2 == 0, outer_r, inner_r).astype(np.float32)
    ring_xy = np.stack([np.cos(angles_10) * radii_10, np.sin(angles_10) * radii_10], axis=1)

    facet_pts = []
    facet_norms = []
    facet_em = []
    # Sample dense microglyphs across all 10 pyramidal facets (front & back = 20 triangles, 10 folded ridge facets)
    pts_per_tri = 18
    for side_sign in (1.0, -1.0):
        apex = np.array([0.0, star_y, side_sign * apex_z], dtype=np.float32)
        for k in range(10):
            k_next = (k + 1) % 10
            v1 = np.array([ring_xy[k, 0], star_y + ring_xy[k, 1], 0.0], dtype=np.float32)
            v2 = np.array([ring_xy[k_next, 0], star_y + ring_xy[k_next, 1], 0.0], dtype=np.float32)
            # Facet normal via cross product
            e1 = v1 - apex
            e2 = v2 - apex
            fn = np.cross(e1, e2) * side_sign
            fn_len = float(np.linalg.norm(fn)) or 1.0
            fn = (fn / fn_len).astype(np.float32)

            u1 = g_rng.random(pts_per_tri).astype(np.float32)
            u2 = g_rng.random(pts_per_tri).astype(np.float32)
            swap = (u1 + u2) > 1.0
            u1 = np.where(swap, 1.0 - u1, u1)
            u2 = np.where(swap, 1.0 - u2, u2)
            u0 = 1.0 - u1 - u2
            tri_p = (u0[:, None] * apex[None, :] + u1[:, None] * v1[None, :] + u2[:, None] * v2[None, :])
            facet_pts.append(tri_p)
            facet_norms.append(np.tile(fn[None, :], (pts_per_tri, 1)))
            # Alternate facet brilliance for crisp 10-facet crystalline bevels
            bevel_boost = 1.15 if (k % 2 == 0) else 0.88
            facet_em.append(np.full(pts_per_tri, 0.85 * bevel_boost, dtype=np.float32))

    st_pos = np.concatenate(facet_pts, axis=0).astype(np.float32)
    st_norm = np.concatenate(facet_norms, axis=0).astype(np.float32)
    st_em = np.concatenate(facet_em, axis=0).astype(np.float32)
    n_st = len(st_pos)
    bevel_mix = np.clip((st_em - 0.7) / 0.4, 0.0, 1.0)[:, None]
    st_rgb = np.clip(col_gold[None, :] * (1.0 - 0.55 * bevel_mix) + col_hot[None, :] * (0.65 * bevel_mix), 0.0, 1.0).astype(np.float32)
    st_chars = np.array(list("*+#@<>^v"), dtype="<U1")[g_rng.integers(0, 8, n_st)]
    topper_start = float(reveal * 0.92)

    g_chunks.append({
        "pos": st_pos,
        "norm": st_norm,
        "rgb": st_rgb,
        "chars": st_chars,
        "size_tier": np.ones(n_st, dtype=np.int8),
        "emissive": st_em,
        "cue_start": np.full(n_st, topper_start, dtype=np.float32),
        "cue_dur": np.full(n_st, 0.68, dtype=np.float32),
        "cue_phase": m_rng.uniform(0.0, math.tau, n_st).astype(np.float32),
        "cue_kind": np.full(n_st, CUE_STREAM, dtype=np.int8),
    })

    # Double golden halo (tight hot core + wide warm gold corona)
    h_chunks.append({
        "pos": np.array([[0.0, star_y, 0.0], [0.0, star_y, 0.0]], dtype=np.float32),
        "rgb": np.stack([col_hot, col_gold], axis=0).astype(np.float32),
        "radius": np.array([0.24, 0.62], dtype=np.float32),
        "intensity": np.array([1.15 * max(0.3, cfg.glow), 0.62 * max(0.3, cfg.glow)], dtype=np.float32),
        "cue_start": np.array([topper_start + 0.1, topper_start + 0.18], dtype=np.float32),
        "cue_dur": np.array([0.65, 0.75], dtype=np.float32),
        "cue_phase": np.array([0.0, 1.2], dtype=np.float32),
        "cue_kind": np.array([CUE_STREAM, CUE_STREAM], dtype=np.int8),
    })

    return _concat(g_chunks, _empty_glyphs), _concat(h_chunks, _empty_halos)
