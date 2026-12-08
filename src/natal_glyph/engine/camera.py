"""Vectorized 3D perspective camera projection with seamless-loop orbit and Depth-of-Field bokeh radii."""
from __future__ import annotations

import math
import numpy as np

from ..core.settings import SceneSettings


def compute_camera_yaw(t: float, cfg: SceneSettings, duration: float | None = None) -> float:
    """Compute instantaneous camera yaw supporting continuous orbit and seamless_loop quantization."""
    speed = float(cfg.camera_orbit_speed)
    if abs(speed) < 1e-7:
        return float(cfg.camera_yaw)
    total = float(duration if duration is not None else cfg.total_seconds)
    if cfg.seamless_loop and total > 0.5:
        # Quantize angular velocity to nearest non-zero integer turn multiple (or smooth pendulum when very slow)
        raw_turns = (speed * total) / math.tau
        if abs(raw_turns) >= 0.45:
            turns = round(raw_turns)
            if turns == 0:
                turns = 1 if speed > 0 else -1
            eff_speed = (turns * math.tau) / total
            return float(cfg.camera_yaw + t * eff_speed)
        # For subtle slow drift (< 0.45 turns), smooth sinusoidal orbit returns seamlessly to start
        phase = (t / total) * math.tau
        return float(cfg.camera_yaw + math.sin(phase) * (speed * total * 0.32))
    return float(cfg.camera_yaw + t * speed)


def project_points_np(
    pos: np.ndarray,
    t: float,
    width: int,
    height: int,
    cfg: SceneSettings,
    duration: float | None = None,
    focal_depth: float = 7.1,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Project (N, 3) world positions to screen (sx, sy, cam_z, perspective, bokeh_radius)."""
    if len(pos) == 0:
        empty = np.zeros((0,), dtype=np.float32)
        return empty, empty, empty, empty, empty

    yaw = compute_camera_yaw(t, cfg, duration)
    pitch = float(cfg.camera_pitch)

    cy, sy_rot = math.cos(yaw), math.sin(yaw)
    cp, sp_rot = math.cos(pitch), math.sin(pitch)

    # Center pivot vertically around mid-tree so pitch tilts cleanly around the composition
    pivot_y = float(cfg.tree_height) * 0.44
    x = pos[:, 0]
    y = pos[:, 1] - pivot_y
    z = pos[:, 2]

    # Yaw around Y axis
    rx = x * cy - z * sy_rot
    rz1 = x * sy_rot + z * cy

    # Pitch around X axis
    ry = y * cp - rz1 * sp_rot
    rz = y * sp_rot + rz1 * cp

    cam_dist = 7.15
    depth = np.maximum(1.35, cam_dist - rz).astype(np.float32)
    persp = (6.95 / depth).astype(np.float32)

    zoom = float(cfg.camera_zoom)
    aspect_scale = min(width * 0.242, height * 0.142)
    sx = (width * 0.5 + rx * aspect_scale * 1.06 * persp * zoom).astype(np.float32)
    # Place tree base comfortably at ~80% of canvas height
    anchor_y = height * 0.805 - pivot_y * (aspect_scale * 1.12 * zoom)
    sy = (anchor_y - ry * (aspect_scale * 1.12) * persp * zoom).astype(np.float32)

    # Depth-of-field circle-of-confusion radius in pixels
    if cfg.dof_strength > 1e-4:
        defocus = np.abs(depth - focal_depth)
        bokeh = np.clip((defocus - 0.55) * cfg.dof_strength * (width / 190.0), 0.0, 7.5).astype(np.float32)
    else:
        bokeh = np.zeros_like(persp, dtype=np.float32)

    return sx, sy, rz.astype(np.float32), persp, bokeh
