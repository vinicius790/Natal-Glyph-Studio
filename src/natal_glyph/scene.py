"""Deterministic procedural geometry, classic scene model and compact NumPy 3D volumetric scene."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random
from typing import Any

import numpy as np

from .core.palette import get_palette
from .core.rng import DualRNG
from .core.settings import SceneSettings


@dataclass(frozen=True, slots=True)
class Glyph:
    x: float
    y: float
    z: float
    char: str
    color: tuple[int, int, int]
    tier: int


@dataclass(frozen=True, slots=True)
class Branch:
    x1: float
    y1: float
    z1: float
    x2: float
    y2: float
    z2: float
    color: tuple[int, int, int]
    width: float
    tier: int


@dataclass(frozen=True, slots=True)
class Light:
    x: float
    y: float
    z: float
    phase: float
    color: tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Ornament:
    x: float
    y: float
    z: float
    color: tuple[int, int, int]
    radius: float
    phase: float
    kind: str


@dataclass(frozen=True, slots=True)
class Snowflake:
    x: float
    y: float
    z: float
    speed: float
    drift: float
    phase: float
    radius: float


@dataclass(frozen=True, slots=True)
class Scene:
    foliage: tuple[Glyph, ...]
    branches: tuple[Branch, ...]
    lights: tuple[Light, ...]
    ornaments: tuple[Ornament, ...]
    snow: tuple[Snowflake, ...]
    stars: tuple[tuple[float, float, float, float], ...]
    forest: tuple[tuple[float, float, float, float, float], ...]
    aurora: tuple[tuple[float, float, float, float], ...]
    ground_sparkles: tuple[tuple[float, float, float], ...]


FOLIAGE_CHARS = ".,:;*+x#%"


def _mix(a: int, b: int, t: float) -> int:
    return max(0, min(255, round(a + (b - a) * t)))


def create_scene(
    seed: int = 20261206,
    foliage_count: int | None = None,
    light_count: int | None = None,
    ornament_count: int | None = None,
    snow_count: int | None = None,
    settings: SceneSettings | None = None,
) -> Scene:
    """Create the complete classic scene in world coordinates, 100% reproducibly."""
    cfg = settings or SceneSettings(seed=seed)
    cfg.validate()
    seed = cfg.seed if settings is not None else seed
    foliage_count = foliage_count if foliage_count is not None else cfg.foliage_count
    light_count = light_count if light_count is not None else cfg.light_count
    ornament_count = ornament_count if ornament_count is not None else cfg.ornament_count
    snow_count = snow_count if snow_count is not None else cfg.snow_count
    rng = random.Random(seed)
    palette = get_palette(cfg.palette)
    height, width, tiers = cfg.tree_height, cfg.tree_width, cfg.tree_tiers
    shape_factors = {"classic": (1.0, 0.0), "slim": (0.78, 0.03), "full": (1.12, -0.02), "layered": (1.02, 0.10)}
    width_factor, taper_bias = shape_factors[cfg.tree_shape]
    foliage: list[Glyph] = []
    branches: list[Branch] = []

    per_tier = max(1, foliage_count // tiers)
    branch_tips = 13 if cfg.tree_shape != "layered" else 17
    for tier in range(tiers):
        y0 = 0.18 + tier * (height - 0.55) / tiers
        y1 = min(height - 0.025, y0 + height / tiers * 1.75)
        tier_phase = tier * 1.71
        tier_radius = width * (1.0 - y0 / height) ** 0.92 * (1.04 + taper_bias)
        for b in range(branch_tips):
            angle = b * math.tau / branch_tips + tier * 0.21
            wave = 0.88 + 0.12 * math.cos(angle * 7 + tier_phase)
            r0 = 0.10 + rng.random() * 0.11
            r1 = tier_radius * wave * rng.uniform(0.91, 1.08)
            end_y = min(height - 0.04, y0 + rng.uniform(0.16, 0.48) * (1 - y0 / height + 0.15))
            branches.append(Branch(
                math.cos(angle) * r0, y0 + 0.07, math.sin(angle) * r0 * 0.8,
                math.cos(angle) * r1, end_y, math.sin(angle) * r1 * 0.78,
                (56, 75, 48), rng.uniform(0.7, 1.45), tier,
            ))
            for fork in (-1, 1):
                mid_r = r1 * rng.uniform(0.55, 0.78)
                fork_angle = angle + fork * rng.uniform(0.12, 0.25)
                branches.append(Branch(
                    math.cos(angle) * mid_r, end_y - 0.17, math.sin(angle) * mid_r * 0.78,
                    math.cos(fork_angle) * r1, end_y + rng.uniform(-0.02, 0.10),
                    math.sin(fork_angle) * r1 * 0.78, (65, 91, 54), 0.8, tier,
                ))
        count = per_tier + (1 if tier < foliage_count % tiers else 0)
        for _ in range(count):
            y = rng.uniform(y0, y1)
            local = (y - y0) / max(0.001, y1 - y0)
            taper = max(0.035, 1.0 - y / height)
            angle = rng.random() * math.tau
            wave = 0.76 + 0.24 * math.cos(angle * branch_tips + tier_phase)
            shelf = 1.0 + 0.10 * math.sin(local * math.pi) - 0.08 * local
            radial = width * taper * wave * shelf * (0.20 + 0.80 * math.sqrt(rng.random()))
            radial *= width_factor
            x = math.cos(angle) * radial
            z = math.sin(angle) * radial * 0.78
            shade = rng.random()
            front = max(0.0, (z + width) / (2 * width))
            light = min(0.34, front * 0.22 + max(0.0, x) * 0.045 + rng.random() * 0.07)
            if shade < 0.50:
                base = palette["foliage_dark"]
            elif shade < 0.92:
                base = palette["foliage"]
            else:
                base = palette["foliage_light"]
            color = tuple(_mix(c, (palette["foliage_light"])[i], light) for i, c in enumerate(base))
            if cfg.show_snow_on_tree and rng.random() < 0.065 + 0.025 * local:
                color = tuple(_mix(c, palette["foliage_snow"][i], 0.42) for i, c in enumerate(color))
                char = rng.choice(".,'*")
            else:
                char = rng.choice(FOLIAGE_CHARS)
            foliage.append(Glyph(x, y, z, char, color, tier))

    for _ in range(max(350, foliage_count // 9)):
        y = rng.uniform(0.2, height - 0.04)
        angle = rng.random() * math.tau
        radius = width * (1 - y / height) * (1.0 + 0.12 * math.sin(angle * branch_tips + y * 3)) * width_factor
        foliage.append(Glyph(
            math.cos(angle) * radius, y, math.sin(angle) * radius * 0.79,
            rng.choice("*+.:"), palette["foliage_light"], tiers,
        ))

    lights: list[Light] = []
    for i in range(light_count):
        p = i / max(1, light_count - 1)
        y = 0.28 + p * (height - 0.55)
        theta = p * math.tau * 6.4 - 0.8
        radius = width * (1 - y / height) * 0.985
        lights.append(Light(math.cos(theta) * radius, y, math.sin(theta) * radius * 0.81, p, palette["bulb"]))

    ornaments: list[Ornament] = []
    ornament_colors = (palette["red"], palette["gold"], palette["silver"], palette["red"])
    for i in range(ornament_count):
        y = 0.48 + (i % max(5, tiers - 1)) * (height - 0.9) / max(5, tiers - 1) + rng.uniform(-0.16, 0.16)
        y = max(0.38, min(height - 0.22, y))
        theta = rng.uniform(-1.47, 1.47)
        radius = width * (1 - y / height) * rng.uniform(0.87, 1.06) * width_factor
        ornaments.append(Ornament(
            math.sin(theta) * radius, y, math.cos(theta) * radius * 0.80,
            rng.choice(ornament_colors), rng.uniform(0.044, 0.073),
            rng.random() * math.tau, rng.choice(("sphere", "star", "bell")),
        ))

    snow = tuple(
        Snowflake(
            rng.uniform(-3.5, 3.5), rng.uniform(-0.3, height + 1.1),
            rng.uniform(-2.8, 2.8), rng.uniform(0.16, 0.68),
            rng.uniform(-0.22, 0.22), rng.random() * math.tau,
            rng.uniform(0.55, 1.8),
        )
        for _ in range(snow_count)
    )
    stars = tuple(
        (rng.random(), rng.random(), rng.uniform(0.25, 1.0), rng.random() * math.tau)
        for _ in range(cfg.star_count)
    )
    forest = tuple(
        (rng.uniform(-4.4, 4.4), rng.uniform(0.35, 1.35), rng.uniform(0.18, 0.43), rng.uniform(0.15, 0.75), rng.random() * math.tau)
        for _ in range(cfg.forest_count)
    )
    aurora = tuple(
        (rng.random(), rng.uniform(0.08, 0.43), rng.uniform(0.055, 0.16), rng.random() * math.tau)
        for _ in range(7)
    )
    ground_sparkles = tuple(
        (rng.random(), rng.uniform(0.82, 0.995), rng.uniform(0.5, 1.6))
        for _ in range(120)
    )
    return Scene(
        tuple(foliage), tuple(branches), tuple(lights), tuple(ornaments),
        snow, stars, forest, aurora, ground_sparkles,
    )


def _freeze_dict(d: dict[str, Any]) -> dict[str, Any]:
    for val in d.values():
        if isinstance(val, np.ndarray):
            val.setflags(write=False)
        elif isinstance(val, dict):
            _freeze_dict(val)
    return d


@lru_cache(maxsize=12)
def _cached_volumetric_scene(config_items: tuple[tuple[str, Any], ...]) -> dict[str, Any]:
    from .procedural.crystals import build_crystals
    from .procedural.decorations import build_decorations
    from .procedural.environment import build_environment
    from .procedural.props import build_props
    from .procedural.tree_botany import build_tree_botany

    cfg = SceneSettings.from_dict(dict(config_items))
    dual_rng = DualRNG.from_seed(cfg.seed)

    botany = build_tree_botany(cfg, dual_rng)
    dec_glyphs, dec_halos = build_decorations(cfg, dual_rng)
    cry_glyphs, cry_halos = build_crystals(cfg, dual_rng)
    prop_glyphs, prop_halos = build_props(cfg, dual_rng)
    env = build_environment(cfg, dual_rng)

    # Compute sway weights: tree botany & canopy decorations sway gently with height; props & distant world stay anchored
    h_max = max(0.5, float(cfg.tree_height))
    sway_bot = np.clip(botany["pos"][:, 1] / h_max, 0.0, 1.15).astype(np.float32)
    sway_dec = (np.clip(dec_glyphs["pos"][:, 1] / h_max, 0.0, 1.15) * 0.75).astype(np.float32)
    sway_prop = np.zeros(len(prop_glyphs["pos"]), dtype=np.float32)
    sway_env = np.zeros(len(env["glyphs"]["pos"]), dtype=np.float32)

    glyph_blocks = [env["glyphs"], prop_glyphs, botany, dec_glyphs]
    merged_glyphs = {
        key: np.concatenate([b[key] for b in glyph_blocks], axis=0)
        for key in botany
    }
    merged_glyphs["sway_weight"] = np.concatenate([sway_env, sway_prop, sway_bot, sway_dec], axis=0)

    halo_blocks = [env["halos"], prop_halos, dec_halos, cry_halos]
    merged_halos = {
        key: np.concatenate([b[key] for b in halo_blocks], axis=0)
        for key in dec_halos
    }

    vol_scene = {
        "glyphs": merged_glyphs,
        "halos": merged_halos,
        "crystals": cry_glyphs,
        "aurora": env["aurora"],
        "snow": env["snow"],
        "prelude_swirl": env["prelude_swirl"],
    }
    return _freeze_dict(vol_scene)


def create_volumetric_scene(settings: SceneSettings | None = None) -> dict[str, Any]:
    """Return a cached, read-only compact NumPy 3D volumetric scene ready for compositor_3d."""
    cfg = (settings or SceneSettings()).validate()
    key = tuple(sorted(cfg.to_dict().items()))
    return _cached_volumetric_scene(key)
