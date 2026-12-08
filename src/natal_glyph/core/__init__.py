"""Core configuration, palettes, Dual-RNG and easing primitives."""
from .easing import Cue, clamp, ease_out_cubic, elastic_pop, evaluate_cues_np, quintic_smooth, smoothstep, spiral_wipe
from .palette import PALETTES, get_palette
from .rng import DualRNG
from .settings import ASPECTS, PRESET_NAMES, RENDER_MODES, TREE_SHAPES, SceneSettings, preset

__all__ = [
    "ASPECTS",
    "Cue",
    "DualRNG",
    "PALETTES",
    "PRESET_NAMES",
    "RENDER_MODES",
    "SceneSettings",
    "TREE_SHAPES",
    "clamp",
    "ease_out_cubic",
    "elastic_pop",
    "evaluate_cues_np",
    "get_palette",
    "preset",
    "quintic_smooth",
    "smoothstep",
    "spiral_wipe",
]
