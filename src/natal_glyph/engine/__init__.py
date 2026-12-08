"""Volumetric 3D, classic 2.5D and TrueColor ANSI rendering engines."""
from __future__ import annotations

from .atlas import GlyphAtlas, get_glyph_atlas
from .camera import project_points_np
from .lighting import apply_optical_bloom, shade_normals_np
from .hud_reel import draw_hud_and_code_overlay
from .compositor_3d import render_volumetric_frame
from .compositor_25d import prepare_foliage_layer_25d, render_classic_25d_frame
from .terminal_ansi import render_terminal_frame, run_terminal_animation

__all__ = [
    "GlyphAtlas",
    "get_glyph_atlas",
    "project_points_np",
    "shade_normals_np",
    "apply_optical_bloom",
    "draw_hud_and_code_overlay",
    "render_volumetric_frame",
    "prepare_foliage_layer_25d",
    "render_classic_25d_frame",
    "render_terminal_frame",
    "run_terminal_animation",
]
