"""Procedural 3D Koch fractal snowflakes and 6-arm dendritic ice crystals."""
from __future__ import annotations

import math
from typing import Any
import numpy as np

from ..core.easing import CUE_TWINKLE
from ..core.palette import get_palette
from ..core.rng import DualRNG
from ..core.settings import SceneSettings


def _koch_snowflake_2d(order: int = 2) -> np.ndarray:
    """Generate 2D vertices along a closed equilateral Koch snowflake fractal curve."""
    angles = [math.pi / 2.0, math.pi / 2.0 + 2.0 * math.pi / 3.0, math.pi / 2.0 + 4.0 * math.pi / 3.0]
    pts = np.array([[math.cos(a), math.sin(a)] for a in angles], dtype=np.float32)

    cos60, sin60 = 0.5, math.sqrt(3.0) / 2.0
    for _ in range(order):
        nxt = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            v = (b - a) / 3.0
            p1 = a + v
            p3 = a + 2.0 * v
            # Outward equilateral peak
            rx = v[0] * cos60 + v[1] * sin60
            ry = -v[0] * sin60 + v[1] * cos60
            p2 = p1 + np.array([rx, ry], dtype=np.float32)
            nxt.extend((a, p1, p2, p3))
        pts = np.array(nxt, dtype=np.float32)
    return pts


def _dendritic_crystal_2d() -> np.ndarray:
    """Generate a 6-arm symmetrical dendritic stellar ice crystal in 2D."""
    arm_pts = []
    # Spine along +Y
    for r in np.linspace(0.08, 1.0, 9):
        arm_pts.append((0.0, float(r)))
    # Secondary side fern branches at 60 degrees
    for r0, blen in ((0.34, 0.34), (0.58, 0.28), (0.78, 0.17)):
        for s in (0.45, 0.95):
            dx = blen * s * (math.sqrt(3.0) / 2.0)
            dy = r0 + blen * s * 0.5
            arm_pts.append((dx, dy))
            arm_pts.append((-dx, dy))
    base = np.array(arm_pts, dtype=np.float32)

    all_arms = [np.array([[0.0, 0.0]], dtype=np.float32)]
    for k in range(6):
        ang = k * (math.pi / 3.0)
        c, s = math.cos(ang), math.sin(ang)
        rot = np.stack([base[:, 0] * c - base[:, 1] * s, base[:, 0] * s + base[:, 1] * c], axis=1)
        all_arms.append(rot)
    return np.concatenate(all_arms, axis=0).astype(np.float32)


_KOCH_TEMPLATE = _koch_snowflake_2d(order=2)
_DENDRITIC_TEMPLATE = _dendritic_crystal_2d()


def build_crystals(cfg: SceneSettings, rng: DualRNG) -> tuple[dict[str, Any], dict[str, Any]]:
    """Place floating 3D Koch fractal flakes and 6-arm dendritic crystals around the scene."""
    if not cfg.show_crystals or cfg.crystal_count <= 0:
        return (
            {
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
                "center_idx": np.zeros((0,), dtype=np.int32),
            },
            {
                "pos": np.zeros((0, 3), dtype=np.float32),
                "rgb": np.zeros((0, 3), dtype=np.float32),
                "radius": np.zeros((0,), dtype=np.float32),
                "intensity": np.zeros((0,), dtype=np.float32),
                "cue_start": np.zeros((0,), dtype=np.float32),
                "cue_dur": np.ones((0,), dtype=np.float32),
                "cue_phase": np.zeros((0,), dtype=np.float32),
                "cue_kind": np.zeros((0,), dtype=np.int8),
            },
        )

    pal = get_palette(cfg.palette)
    g_rng = rng.geometry
    m_rng = rng.motion

    col_snow = np.array(pal["snow"], dtype=np.float32) / 255.0
    col_silver = np.array(pal["silver"], dtype=np.float32) / 255.0
    col_aurora = np.array(pal["aurora"], dtype=np.float32) / 255.0
    vocab = np.array(list("*+x.:'"), dtype="<U1")

    n_cryst = int(cfg.crystal_count)
    pos_list, norm_list, rgb_list, char_list = [], [], [], []
    start_list, dur_list, phase_list, kind_list, cidx_list = [], [], [], [], []
    h_pos, h_rgb, h_rad, h_start, h_phase = [], [], [], [], []

    height = float(cfg.tree_height)
    width = float(cfg.tree_width)

    for i in range(n_cryst):
        is_koch = (i % 2 == 0)
        tmpl = _KOCH_TEMPLATE if is_koch else _DENDRITIC_TEMPLATE
        n_p = len(tmpl)

        # Orbiting crystal halo ring outside the tree silhouette
        ang = (i / n_cryst) * math.tau + float(g_rng.uniform(-0.22, 0.22))
        rad_orbit = width * float(g_rng.uniform(1.08, 2.05))
        cy = float(g_rng.uniform(0.55, height + 0.45))
        cx = math.cos(ang) * rad_orbit
        cz = math.sin(ang) * rad_orbit

        scale = float(g_rng.uniform(0.085, 0.175))
        # 3D tilt rotation matrix (yaw, pitch, roll)
        ry = float(g_rng.uniform(0.0, math.tau))
        rx = float(g_rng.uniform(-0.65, 0.65))
        rz = float(g_rng.uniform(0.0, math.tau))

        cy_r, sy_r = math.cos(ry), math.sin(ry)
        cx_r, sx_r = math.cos(rx), math.sin(rx)
        cz_r, sz_r = math.cos(rz), math.sin(rz)

        # Rotate 2D template into 3D space
        x0 = tmpl[:, 0] * scale
        y0 = tmpl[:, 1] * scale
        x1 = x0 * cz_r - y0 * sz_r
        y1 = x0 * sz_r + y0 * cz_r
        z1 = np.zeros_like(x1)

        y2 = y1 * cx_r - z1 * sx_r
        z2 = y1 * sx_r + z1 * cx_r

        x3 = x1 * cy_r + z2 * sy_r
        z3 = -x1 * sy_r + z2 * cy_r

        pts3 = np.stack([x3 + cx, y2 + cy, z3 + cz], axis=1).astype(np.float32)
        # Normal perpendicular to crystal plane
        nx = sx_r * sy_r
        ny = -sx_r * 0.25 + cx_r * 0.35
        nz = cx_r * cy_r
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n3 = np.tile(np.array([[nx / nl, ny / nl, nz / nl]], dtype=np.float32), (n_p, 1))

        tint = 0.60 * col_snow + 0.25 * col_silver + 0.15 * col_aurora
        c_rgb = np.clip(np.tile(tint[None, :], (n_p, 1)) * g_rng.uniform(0.92, 1.12, (n_p, 1)), 0.0, 1.0).astype(np.float32)
        c_chars = vocab[g_rng.integers(0, len(vocab), n_p)]

        c_st = float(cfg.reveal_seconds * (0.30 + 0.55 * (i / max(1, n_cryst))))
        c_ph = float(m_rng.uniform(0.0, math.tau))

        pos_list.append(pts3)
        norm_list.append(n3)
        rgb_list.append(c_rgb)
        char_list.append(c_chars)
        start_list.append(np.full(n_p, c_st, dtype=np.float32))
        dur_list.append(np.full(n_p, 0.75, dtype=np.float32))
        phase_list.append(np.full(n_p, c_ph, dtype=np.float32))
        kind_list.append(np.full(n_p, CUE_TWINKLE, dtype=np.int8))
        cidx_list.append(np.full(n_p, i, dtype=np.int32))

        h_pos.append([cx, cy, cz])
        h_rgb.append(tint)
        h_rad.append(scale * 1.45)
        h_start.append(c_st)
        h_phase.append(c_ph)

    glyphs = {
        "pos": np.concatenate(pos_list, axis=0),
        "norm": np.concatenate(norm_list, axis=0),
        "rgb": np.concatenate(rgb_list, axis=0),
        "chars": np.concatenate(char_list, axis=0),
        "size_tier": np.zeros(sum(len(p) for p in pos_list), dtype=np.int8),
        "emissive": np.full(sum(len(p) for p in pos_list), 0.78, dtype=np.float32),
        "cue_start": np.concatenate(start_list, axis=0),
        "cue_dur": np.concatenate(dur_list, axis=0),
        "cue_phase": np.concatenate(phase_list, axis=0),
        "cue_kind": np.concatenate(kind_list, axis=0),
        "center_idx": np.concatenate(cidx_list, axis=0),
    }
    halos = {
        "pos": np.array(h_pos, dtype=np.float32),
        "rgb": np.array(h_rgb, dtype=np.float32),
        "radius": np.array(h_rad, dtype=np.float32),
        "intensity": np.full(n_cryst, 0.30 * max(0.25, cfg.glow), dtype=np.float32),
        "cue_start": np.array(h_start, dtype=np.float32),
        "cue_dur": np.full(n_cryst, 0.75, dtype=np.float32),
        "cue_phase": np.array(h_phase, dtype=np.float32),
        "cue_kind": np.full(n_cryst, CUE_TWINKLE, dtype=np.int8),
    }
    return glyphs, halos
