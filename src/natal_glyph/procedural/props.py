"""3D microglyph props: gift boxes with ribbons/bows/footprints, 3-sphere snowman, illuminated cabin and sleigh with reindeer."""
from __future__ import annotations

import math
from typing import Any
import numpy as np

from ..core.easing import CUE_POP, CUE_STILL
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


def _pack(chunks: list[dict[str, Any]], empty_fn: Any) -> dict[str, Any]:
    if not chunks:
        return empty_fn()
    return {k: np.concatenate([c[k] for c in chunks], axis=0) for k in chunks[0]}


def _rot_y(pts: np.ndarray, yaw: float) -> np.ndarray:
    c, s = math.cos(yaw), math.sin(yaw)
    return np.stack([pts[:, 0] * c - pts[:, 2] * s, pts[:, 1], pts[:, 0] * s + pts[:, 2] * c], axis=1).astype(np.float32)


def _fib_sphere(n: int) -> np.ndarray:
    idx = np.arange(n, dtype=np.float32) + 0.5
    phi = np.arccos(1.0 - 2.0 * idx / n)
    theta = math.pi * (1.0 + 5.0 ** 0.5) * idx
    return np.stack([np.sin(phi) * np.cos(theta), np.cos(phi), np.sin(phi) * np.sin(theta)], axis=1).astype(np.float32)


def _build_gift_box(
    cx: float, cz: float, bx: float, by: float, bz: float, yaw: float,
    box_col: np.ndarray, rib_col: np.ndarray, shadow_col: np.ndarray,
    cue_start: float, g_rng: np.random.Generator, m_rng: np.random.Generator,
) -> dict[str, Any]:
    """Build a yaw-rotated 3D gift box with glyph faces, cross-ribbons, 3D bow and snow footprint."""
    pts_l, nrm_l, rgb_l, chr_l, em_l = [], [], [], [], []
    step = 0.046
    nx_g = max(4, int(round(bx / step)))
    ny_g = max(4, int(round(by / step)))
    nz_g = max(4, int(round(bz / step)))

    xs = np.linspace(-bx * 0.5, bx * 0.5, nx_g, dtype=np.float32)
    ys = np.linspace(0.01, by, ny_g, dtype=np.float32)
    zs = np.linspace(-bz * 0.5, bz * 0.5, nz_g, dtype=np.float32)

    rib_w = min(bx, bz) * 0.16

    # Top face (+Y)
    gx, gz = np.meshgrid(xs, zs, indexing="xy")
    fx, fz = gx.ravel(), gz.ravel()
    fy = np.full_like(fx, by)
    is_rib = (np.abs(fx) <= rib_w) | (np.abs(fz) <= rib_w)
    pts_l.append(np.stack([fx, fy, fz], axis=1))
    nrm_l.append(np.tile(np.array([[0.0, 1.0, 0.0]], dtype=np.float32), (len(fx), 1)))
    rgb_l.append(np.where(is_rib[:, None], rib_col[None, :] * 1.1, box_col[None, :] * 1.08))
    chr_l.append(np.where(is_rib, "+", "#"))
    em_l.append(np.where(is_rib, 0.35, 0.10).astype(np.float32))

    # Front (+Z) and Back (-Z) faces
    gx, gy = np.meshgrid(xs, ys, indexing="xy")
    fx, fy = gx.ravel(), gy.ravel()
    is_rib_x = np.abs(fx) <= rib_w
    for sign, ch in ((1.0, "="), (-1.0, ":")):
        fz = np.full_like(fx, sign * bz * 0.5)
        pts_l.append(np.stack([fx, fy, fz], axis=1))
        nrm_l.append(np.tile(np.array([[0.0, 0.0, sign]], dtype=np.float32), (len(fx), 1)))
        rgb_l.append(np.where(is_rib_x[:, None], rib_col[None, :], box_col[None, :]))
        chr_l.append(np.where(is_rib_x, "|", ch))
        em_l.append(np.where(is_rib_x, 0.32, 0.08).astype(np.float32))

    # Right (+X) and Left (-X) faces
    gz, gy = np.meshgrid(zs, ys, indexing="xy")
    fz, fy = gz.ravel(), gy.ravel()
    is_rib_z = np.abs(fz) <= rib_w
    for sign, ch in ((1.0, "H"), (-1.0, "I")):
        fx = np.full_like(fz, sign * bx * 0.5)
        pts_l.append(np.stack([fx, fy, fz], axis=1))
        nrm_l.append(np.tile(np.array([[sign, 0.0, 0.0]], dtype=np.float32), (len(fz), 1)))
        rgb_l.append(np.where(is_rib_z[:, None], rib_col[None, :], box_col[None, :] * 0.92))
        chr_l.append(np.where(is_rib_z, "|", ch))
        em_l.append(np.where(is_rib_z, 0.32, 0.08).astype(np.float32))

    # 3D 4-loop ribbon bow on top center
    t_loop = np.linspace(0.0, math.pi, 14, dtype=np.float32)
    bow_r = min(bx, bz) * 0.32
    for loop_ang in (0.35, math.pi - 0.35, math.pi * 0.5 + 0.35, -math.pi * 0.5 + 0.35):
        lr = np.sin(t_loop) * bow_r
        ly = by + np.sin(t_loop * 2.0) * 0.045 + 0.035 * np.sin(t_loop)
        lx = np.cos(loop_ang) * lr
        lz = np.sin(loop_ang) * lr
        b_pts = np.stack([lx, ly, lz], axis=1)
        pts_l.append(b_pts)
        nrm_l.append(np.tile(np.array([[math.cos(loop_ang) * 0.5, 0.86, math.sin(loop_ang) * 0.5]], dtype=np.float32), (len(t_loop), 1)))
        rgb_l.append(np.tile((rib_col * 1.15)[None, :], (len(t_loop), 1)))
        chr_l.append(np.full(len(t_loop), "*", dtype="<U1"))
        em_l.append(np.full(len(t_loop), 0.48, dtype=np.float32))

    # Soft contact footprint shadow on the snow around the gift base
    fp_ang = np.linspace(0.0, math.tau, 26, endpoint=False, dtype=np.float32)
    for ring_scale in (1.08, 1.24):
        fpx = np.cos(fp_ang) * (bx * 0.55 * ring_scale)
        fpz = np.sin(fp_ang) * (bz * 0.55 * ring_scale)
        fpy = np.full_like(fp_ang, 0.004)
        pts_l.append(np.stack([fpx, fpy, fpz], axis=1))
        nrm_l.append(np.tile(np.array([[0.0, 1.0, 0.0]], dtype=np.float32), (len(fp_ang), 1)))
        rgb_l.append(np.tile(shadow_col[None, :], (len(fp_ang), 1)))
        chr_l.append(np.full(len(fp_ang), ".", dtype="<U1"))
        em_l.append(np.zeros(len(fp_ang), dtype=np.float32))

    local_pos = np.concatenate(pts_l, axis=0).astype(np.float32)
    local_nrm = np.concatenate(nrm_l, axis=0).astype(np.float32)
    world_pos = _rot_y(local_pos, yaw) + np.array([[cx, 0.0, cz]], dtype=np.float32)
    world_nrm = _rot_y(local_nrm, yaw)
    rgb = np.clip(np.concatenate(rgb_l, axis=0), 0.0, 1.0).astype(np.float32)
    chars = np.concatenate(chr_l, axis=0).astype("<U1")
    emissive = np.concatenate(em_l, axis=0).astype(np.float32)
    n = len(world_pos)

    return {
        "pos": world_pos,
        "norm": world_nrm,
        "rgb": rgb,
        "chars": chars,
        "size_tier": np.ones(n, dtype=np.int8),
        "emissive": emissive,
        "cue_start": np.full(n, cue_start, dtype=np.float32),
        "cue_dur": np.full(n, 0.55, dtype=np.float32),
        "cue_phase": m_rng.uniform(0.0, math.tau, n).astype(np.float32),
        "cue_kind": np.full(n, CUE_POP, dtype=np.int8),
    }


def build_props(cfg: SceneSettings, rng: DualRNG) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate 3D gifts, optional 3-sphere snowman, illuminated cabin and airborne sleigh + reindeer."""
    pal = get_palette(cfg.palette)
    g_rng = rng.geometry
    m_rng = rng.motion

    col_red = np.array(pal["red"], dtype=np.float32) / 255.0
    col_gold = np.array(pal["gold"], dtype=np.float32) / 255.0
    col_silver = np.array(pal["silver"], dtype=np.float32) / 255.0
    col_foliage = np.array(pal["foliage"], dtype=np.float32) / 255.0
    col_snow = np.array(pal["snow"], dtype=np.float32) / 255.0
    col_ground = np.array(pal["ground"], dtype=np.float32) / 255.0
    col_cabin = np.array(pal["cabin"], dtype=np.float32) / 255.0
    col_bulb = np.array(pal["bulb"], dtype=np.float32) / 255.0
    shadow_col = col_ground * 0.42

    g_chunks: list[dict[str, Any]] = []
    h_chunks: list[dict[str, Any]] = []

    # 1. 3D Gift Boxes rotated by yaw with footprints
    if cfg.show_gifts:
        gift_specs = [
            (-0.92, 0.72, 0.44, 0.36, 0.40, 0.38, col_red, col_gold),
            (0.84, 0.68, 0.40, 0.44, 0.36, -0.44, col_gold, col_red),
            (0.05, 1.02, 0.48, 0.30, 0.40, 0.16, col_silver, col_red),
            (1.22, 0.18, 0.34, 0.30, 0.32, 0.65, col_foliage, col_gold),
            (-1.26, 0.14, 0.32, 0.27, 0.30, -0.58, col_silver, col_gold),
            (-0.48, -0.88, 0.38, 0.33, 0.36, 0.85, col_red, col_silver),
        ]
        for idx, (gx, gz, bw, bh, bd, yaw, bcol, rcol) in enumerate(gift_specs):
            c_st = float(cfg.reveal_seconds * 0.86 + idx * 0.10)
            g_chunks.append(_build_gift_box(gx, gz, bw, bh, bd, yaw, bcol, rcol, shadow_col, c_st, g_rng, m_rng))

    # 2. Optional 3D Snowman built from 3 microglyph spheres + scarf, buttons, carrot nose & top hat
    if cfg.show_snowman:
        sx, sz = 1.68, 0.52
        sm_pts, sm_nrm, sm_rgb, sm_chr, sm_em = [], [], [], [], []
        for sy, srad, n_pts in ((0.24, 0.25, 110), (0.60, 0.185, 84), (0.88, 0.135, 64)):
            dirs = _fib_sphere(n_pts)
            sm_pts.append(dirs * srad + np.array([[sx, sy, sz]], dtype=np.float32))
            sm_nrm.append(dirs)
            sm_rgb.append(np.tile((col_snow * 0.98)[None, :], (n_pts, 1)))
            sm_chr.append(np.array(list("o*+.:"), dtype="<U1")[g_rng.integers(0, 5, n_pts)])
            sm_em.append(np.full(n_pts, 0.16, dtype=np.float32))

        # Red scarf around neck + buttons + carrot nose + dark top hat
        sc_ang = np.linspace(0.0, math.tau, 24, endpoint=False, dtype=np.float32)
        sc_pos = np.stack([sx + np.cos(sc_ang) * 0.145, np.full_like(sc_ang, 0.75), sz + np.sin(sc_ang) * 0.145], axis=1)
        sm_pts.append(sc_pos)
        sm_nrm.append(np.stack([np.cos(sc_ang), np.zeros_like(sc_ang), np.sin(sc_ang)], axis=1))
        sm_rgb.append(np.tile(col_red[None, :], (24, 1)))
        sm_chr.append(np.full(24, "=", dtype="<U1"))
        sm_em.append(np.full(24, 0.25, dtype=np.float32))

        # Carrot nose (+Z/-X angled toward viewer) + eyes + buttons + hat
        nose_t = np.linspace(0.0, 0.14, 6, dtype=np.float32)
        nose_pos = np.stack([sx - nose_t * 0.35, np.full_like(nose_t, 0.88), sz + 0.13 + nose_t * 0.92], axis=1)
        sm_pts.append(nose_pos)
        sm_nrm.append(np.tile(np.array([[0.0, 0.2, 1.0]], dtype=np.float32), (6, 1)))
        sm_rgb.append(np.tile(np.array([[0.96, 0.48, 0.14]], dtype=np.float32), (6, 1)))
        sm_chr.append(np.full(6, ">", dtype="<U1"))
        sm_em.append(np.full(6, 0.30, dtype=np.float32))

        hat_ang = np.linspace(0.0, math.tau, 20, endpoint=False, dtype=np.float32)
        for hy, hr in ((1.00, 0.17), (1.05, 0.105), (1.11, 0.105), (1.17, 0.10)):
            hp = np.stack([sx + np.cos(hat_ang) * hr, np.full_like(hat_ang, hy), sz + np.sin(hat_ang) * hr], axis=1)
            sm_pts.append(hp)
            sm_nrm.append(np.stack([np.cos(hat_ang), np.full_like(hat_ang, 0.3), np.sin(hat_ang)], axis=1))
            sm_rgb.append(np.tile(np.array([[0.14, 0.16, 0.22]], dtype=np.float32), (20, 1)))
            sm_chr.append(np.full(20, "#", dtype="<U1"))
            sm_em.append(np.full(20, 0.05, dtype=np.float32))

        all_sm_pos = np.concatenate(sm_pts, axis=0).astype(np.float32)
        n_sm = len(all_sm_pos)
        g_chunks.append({
            "pos": all_sm_pos,
            "norm": np.concatenate(sm_nrm, axis=0).astype(np.float32),
            "rgb": np.clip(np.concatenate(sm_rgb, axis=0), 0.0, 1.0).astype(np.float32),
            "chars": np.concatenate(sm_chr, axis=0).astype("<U1"),
            "size_tier": np.ones(n_sm, dtype=np.int8),
            "emissive": np.concatenate(sm_em, axis=0).astype(np.float32),
            "cue_start": np.full(n_sm, cfg.reveal_seconds * 0.78, dtype=np.float32),
            "cue_dur": np.full(n_sm, 0.60, dtype=np.float32),
            "cue_phase": m_rng.uniform(0.0, math.tau, n_sm).astype(np.float32),
            "cue_kind": np.full(n_sm, CUE_POP, dtype=np.int8),
        })

    # 3. Illuminated 3D Winter Cabin tucked into the background treeline
    if cfg.show_cabin:
        cx, cz = -2.65, -2.35
        cw, ch, cd = 0.92, 0.62, 0.68
        cb_pts, cb_nrm, cb_rgb, cb_chr, cb_em = [], [], [], [], []

        # Log walls
        xs = np.linspace(-cw * 0.5, cw * 0.5, 13, dtype=np.float32)
        ys = np.linspace(0.02, ch, 9, dtype=np.float32)
        zs = np.linspace(-cd * 0.5, cd * 0.5, 10, dtype=np.float32)
        gx, gy = np.meshgrid(xs, ys, indexing="xy")
        fx, fy = gx.ravel(), gy.ravel()
        # Two glowing windows on the front wall (+Z)
        win_mask = ((np.abs(fx - 0.23) < 0.11) | (np.abs(fx + 0.23) < 0.11)) & (fy > 0.20) & (fy < 0.46)
        cb_pts.append(np.stack([cx + fx, fy, np.full_like(fx, cz + cd * 0.5)], axis=1))
        cb_nrm.append(np.tile(np.array([[0.0, 0.0, 1.0]], dtype=np.float32), (len(fx), 1)))
        cb_rgb.append(np.where(win_mask[:, None], col_bulb[None, :] * 1.15, col_cabin[None, :] * 1.15))
        cb_chr.append(np.where(win_mask, "@", "="))
        cb_em.append(np.where(win_mask, 1.05, 0.08).astype(np.float32))

        # Side walls
        gz, gy2 = np.meshgrid(zs, ys, indexing="xy")
        fz, fy2 = gz.ravel(), gy2.ravel()
        for sign in (-1.0, 1.0):
            cb_pts.append(np.stack([np.full_like(fz, cx + sign * cw * 0.5), fy2, cz + fz], axis=1))
            cb_nrm.append(np.tile(np.array([[sign, 0.0, 0.0]], dtype=np.float32), (len(fz), 1)))
            cb_rgb.append(np.tile(col_cabin[None, :], (len(fz), 1)))
            cb_chr.append(np.full(len(fz), "=", dtype="<U1"))
            cb_em.append(np.full(len(fz), 0.06, dtype=np.float32))

        # Snow-laden pitched gable roof
        rx = np.linspace(-cw * 0.58, cw * 0.58, 15, dtype=np.float32)
        rz = np.linspace(-cd * 0.58, cd * 0.58, 11, dtype=np.float32)
        rgx, rgz = np.meshgrid(rx, rz, indexing="xy")
        rfx, rfz = rgx.ravel(), rgz.ravel()
        rfy = ch + (1.0 - np.abs(rfx) / (cw * 0.58)) * 0.40
        cb_pts.append(np.stack([cx + rfx, rfy, cz + rfz], axis=1))
        cb_nrm.append(np.stack([np.sign(rfx) * 0.45, np.full_like(rfx, 0.89), np.zeros_like(rfx)], axis=1))
        cb_rgb.append(np.tile((col_snow * 0.86)[None, :], (len(rfx), 1)))
        cb_chr.append(np.full(len(rfx), "~", dtype="<U1"))
        cb_em.append(np.full(len(rfx), 0.18, dtype=np.float32))

        all_cb = np.concatenate(cb_pts, axis=0).astype(np.float32)
        n_cb = len(all_cb)
        g_chunks.append({
            "pos": all_cb,
            "norm": np.concatenate(cb_nrm, axis=0).astype(np.float32),
            "rgb": np.clip(np.concatenate(cb_rgb, axis=0), 0.0, 1.0).astype(np.float32),
            "chars": np.concatenate(cb_chr, axis=0).astype("<U1"),
            "size_tier": np.zeros(n_cb, dtype=np.int8),
            "emissive": np.concatenate(cb_em, axis=0).astype(np.float32),
            "cue_start": np.zeros(n_cb, dtype=np.float32),
            "cue_dur": np.full(n_cb, 0.4, dtype=np.float32),
            "cue_phase": np.zeros(n_cb, dtype=np.float32),
            "cue_kind": np.full(n_cb, CUE_STILL, dtype=np.int8),
        })
        # Warm window glow halos
        h_chunks.append({
            "pos": np.array([[cx - 0.23, 0.33, cz + cd * 0.52], [cx + 0.23, 0.33, cz + cd * 0.52]], dtype=np.float32),
            "rgb": np.stack([col_bulb, col_bulb], axis=0).astype(np.float32),
            "radius": np.array([0.22, 0.22], dtype=np.float32),
            "intensity": np.array([0.55, 0.55], dtype=np.float32),
            "cue_start": np.zeros(2, dtype=np.float32),
            "cue_dur": np.full(2, 0.4, dtype=np.float32),
            "cue_phase": np.zeros(2, dtype=np.float32),
            "cue_kind": np.full(2, CUE_STILL, dtype=np.int8),
        })

    # 4. Airborne 3D Sleigh with Reindeer in Microglyphs
    if cfg.show_sleigh:
        sl_pts, sl_nrm, sl_rgb, sl_chr, sl_em = [], [], [], [], []
        bx, by, bz = -0.95, float(cfg.tree_height) * 0.84, -2.15

        # Sleigh hull & golden runners
        ux = np.linspace(-0.38, 0.32, 14, dtype=np.float32)
        for z_off in (-0.14, 0.14):
            # Golden curved runner
            ry = by - 0.12 + np.maximum(0.0, ux - 0.12) ** 2 * 2.4
            sl_pts.append(np.stack([bx + ux, ry, np.full_like(ux, bz + z_off)], axis=1))
            sl_nrm.append(np.tile(np.array([[0.0, 0.5, 0.86]], dtype=np.float32), (len(ux), 1)))
            sl_rgb.append(np.tile(col_gold[None, :], (len(ux), 1)))
            sl_chr.append(np.full(len(ux), "_", dtype="<U1"))
            sl_em.append(np.full(len(ux), 0.45, dtype=np.float32))

        hx, hy_g = np.meshgrid(np.linspace(-0.32, 0.26, 11), np.linspace(0.0, 0.18, 5), indexing="xy")
        for z_off in (-0.13, 0.0, 0.13):
            sl_pts.append(np.stack([bx + hx.ravel(), by + hy_g.ravel(), np.full(hx.size, bz + z_off)], axis=1))
            sl_nrm.append(np.tile(np.array([[0.0, 0.3, 0.95]], dtype=np.float32), (hx.size, 1)))
            sl_rgb.append(np.tile(col_red[None, :], (hx.size, 1)))
            sl_chr.append(np.full(hx.size, "#", dtype="<U1"))
            sl_em.append(np.full(hx.size, 0.28, dtype=np.float32))

        # Two reindeer ahead of the sleigh (+X direction)
        deer_col = np.array([0.62, 0.42, 0.26], dtype=np.float32)
        for d_idx in range(2):
            dx0 = bx + 0.68 + d_idx * 0.56
            dy0 = by + 0.03 + d_idx * 0.05
            dirs = _fib_sphere(26)
            body = np.stack([dx0 + dirs[:, 0] * 0.17, dy0 + dirs[:, 1] * 0.09, bz + dirs[:, 2] * 0.08], axis=1)
            sl_pts.append(body)
            sl_nrm.append(dirs)
            sl_rgb.append(np.tile(deer_col[None, :], (26, 1)))
            sl_chr.append(np.full(26, "x", dtype="<U1"))
            sl_em.append(np.full(26, 0.22, dtype=np.float32))

            # Head & golden antlers
            ant = np.array([
                [dx0 + 0.18, dy0 + 0.11, bz],
                [dx0 + 0.22, dy0 + 0.15, bz],
                [dx0 + 0.20, dy0 + 0.24, bz + 0.04],
                [dx0 + 0.20, dy0 + 0.24, bz - 0.04],
                [dx0 + 0.26, dy0 + 0.15, bz],
            ], dtype=np.float32)
            sl_pts.append(ant)
            sl_nrm.append(np.tile(np.array([[0.4, 0.8, 0.4]], dtype=np.float32), (5, 1)))
            c_ant = np.tile(col_gold[None, :], (5, 1))
            if d_idx == 1:
                c_ant[4] = np.array([1.0, 0.22, 0.25], dtype=np.float32)  # Rudolph nose
            sl_rgb.append(c_ant)
            sl_chr.append(np.array(["o", "o", "Y", "Y", "*"], dtype="<U1"))
            sl_em.append(np.array([0.25, 0.25, 0.55, 0.55, 1.1], dtype=np.float32))

        all_sl = np.concatenate(sl_pts, axis=0).astype(np.float32)
        n_sl = len(all_sl)
        g_chunks.append({
            "pos": all_sl,
            "norm": np.concatenate(sl_nrm, axis=0).astype(np.float32),
            "rgb": np.clip(np.concatenate(sl_rgb, axis=0), 0.0, 1.0).astype(np.float32),
            "chars": np.concatenate(sl_chr, axis=0).astype("<U1"),
            "size_tier": np.zeros(n_sl, dtype=np.int8),
            "emissive": np.concatenate(sl_em, axis=0).astype(np.float32),
            "cue_start": np.zeros(n_sl, dtype=np.float32),
            "cue_dur": np.full(n_sl, 0.4, dtype=np.float32),
            "cue_phase": np.zeros(n_sl, dtype=np.float32),
            "cue_kind": np.full(n_sl, CUE_STILL, dtype=np.int8),
        })

    return _pack(g_chunks, _empty_glyphs), _pack(h_chunks, _empty_halos)
