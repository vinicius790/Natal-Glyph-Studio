"""Flicker-free TrueColor ANSI terminal 3D volumetric glyph renderer."""
from __future__ import annotations

import math
import sys
import time
import numpy as np

from ..core.easing import evaluate_cues_np
from ..core.settings import SceneSettings
from .camera import compute_camera_yaw, project_points_np
from .lighting import shade_normals_np


def render_terminal_frame(
    t: float,
    cols: int = 96,
    rows: int = 42,
    settings: SceneSettings | None = None,
) -> str:
    """Render a 3D rotating volumetric tree + snowfall frame as a TrueColor ANSI string."""
    from ..scene import create_volumetric_scene

    cols = max(24, int(cols))
    rows = max(12, int(rows))
    cfg = (settings or SceneSettings()).validate()
    vol = create_volumetric_scene(cfg)

    g = vol["glyphs"]
    alpha, _, dy = evaluate_cues_np(t, g["cue_start"], g["cue_dur"], g["cue_phase"], g["cue_kind"])
    pos = g["pos"].copy()
    pos[:, 1] += dy

    pos_l = [pos]
    nrm_l = [g["norm"]]
    rgb_l = [g["rgb"]]
    em_l = [g["emissive"]]
    alp_l = [alpha]
    chr_l = [g["chars"]]

    sn = vol["snow"]
    if cfg.show_snow and len(sn["pos"]) > 0:
        sn_pos = sn["pos"].copy()
        span_y = float(cfg.tree_height) + 1.8
        sn_pos[:, 1] = ((sn_pos[:, 1] - t * sn["speed"] * (1.2 + cfg.wind) + 0.25) % span_y) - 0.25
        sn_pos[:, 0] += np.sin(t * 1.1 + sn["phase"]) * sn["drift"]
        n_sn = len(sn_pos)
        pos_l.append(sn_pos)
        nrm_l.append(np.tile(np.array([[0.0, 0.3, 0.95]], dtype=np.float32), (n_sn, 1)))
        rgb_l.append(sn["rgb"])
        em_l.append(np.full(n_sn, 0.65, dtype=np.float32))
        alp_l.append(np.full(n_sn, 0.9, dtype=np.float32))
        chr_l.append(sn["chars"])

    all_pos = np.concatenate(pos_l, axis=0)
    all_nrm = np.concatenate(nrm_l, axis=0)
    all_rgb = np.concatenate(rgb_l, axis=0)
    all_em = np.concatenate(em_l, axis=0)
    all_alp = np.concatenate(alp_l, axis=0)
    all_chr = np.concatenate(chr_l, axis=0)

    # Account for terminal ~1:2 character aspect ratio by doubling virtual horizontal resolution
    virt_w = cols
    virt_h = rows * 2
    sx, sy, cam_z, _, _ = project_points_np(all_pos, t, virt_w, virt_h, cfg, cfg.total_seconds)
    yaw = compute_camera_yaw(t, cfg, cfg.total_seconds)
    lit = shade_normals_np(all_nrm, all_rgb, all_em, cam_z, t, cfg, cfg.total_seconds, yaw=yaw)

    gx = np.round(sx).astype(np.int32)
    gy = np.round(sy * 0.5).astype(np.int32)

    valid = (all_alp > 0.08) & (gx >= 0) & (gx < cols) & (gy >= 0) & (gy < rows)
    char_grid = [[" "] * cols for _ in range(rows)]
    rgb_grid = np.zeros((rows, cols, 3), dtype=np.uint8)

    if np.any(valid):
        gx_v = gx[valid]
        gy_v = gy[valid]
        z_v = cam_z[valid]
        ch_v = all_chr[valid]
        col_v = np.clip(np.power(np.clip(lit[valid] * all_alp[valid, None], 0.0, 1.4) / 1.15, 0.9) * 255.0, 0, 255).astype(np.uint8)

        # Sort back-to-front so frontmost glyphs win cleanly in each terminal cell
        order = np.argsort(z_v)
        for idx in order:
            r = int(gy_v[idx])
            c = int(gx_v[idx])
            ch = str(ch_v[idx])
            char_grid[r][c] = "*" if ch == "·" else ch
            rgb_grid[r, c] = col_v[idx]

    if cfg.show_title and cfg.title:
        title_text = f" {cfg.title} "
        if len(title_text) < cols - 4:
            c0 = (cols - len(title_text)) // 2
            r0 = rows - 1
            for k, ch in enumerate(title_text):
                char_grid[r0][c0 + k] = ch
                rgb_grid[r0, c0 + k] = (255, 232, 182)

    lines: list[str] = []
    for r in range(rows):
        parts: list[str] = []
        last_rgb = (-1, -1, -1)
        row_chars = char_grid[r]
        row_cols = rgb_grid[r]
        for c in range(cols):
            ch = row_chars[c]
            if ch == " ":
                parts.append(" ")
            else:
                cr, cg, cb = int(row_cols[c, 0]), int(row_cols[c, 1]), int(row_cols[c, 2])
                if (cr, cg, cb) != last_rgb:
                    parts.append(f"\x1b[38;2;{cr};{cg};{cb}m")
                    last_rgb = (cr, cg, cb)
                parts.append(ch)
        parts.append("\x1b[0m")
        lines.append("".join(parts))

    return "\n".join(lines)


def run_terminal_animation(
    settings: SceneSettings | None = None,
    duration: float = 8.0,
    fps: int = 15,
    cols: int = 96,
    rows: int = 42,
    max_frames: int | None = None,
) -> int:
    """Stream flicker-free TrueColor ANSI animation to stdout using cursor-home escape codes."""
    cfg = (settings or SceneSettings()).validate()
    fps = max(1, int(fps))
    total_frames = max(1, round(duration * fps))
    if max_frames is not None:
        total_frames = min(total_frames, max(1, int(max_frames)))

    dt = 1.0 / fps
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    rendered = 0
    try:
        for i in range(total_frames):
            t0 = time.perf_counter()
            t_sim = (i * dt) % max(0.5, duration)
            frame_str = render_terminal_frame(t_sim, cols=cols, rows=rows, settings=cfg)
            sys.stdout.write("\x1b[H" + frame_str)
            sys.stdout.flush()
            rendered += 1
            elapsed = time.perf_counter() - t0
            if elapsed < dt:
                time.sleep(dt - elapsed)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()
    return rendered
