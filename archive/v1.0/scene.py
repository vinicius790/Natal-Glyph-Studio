"""Deterministic procedural scene generation for Natal Glyph Studio."""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Glyph:
    x: float
    y: float
    z: float
    char: str
    color: tuple[int, int, int]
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
    lights: tuple[Light, ...]
    ornaments: tuple[Ornament, ...]
    snow: tuple[Snowflake, ...]
    stars: tuple[tuple[float, float, float, float], ...]
    forest: tuple[tuple[float, float, float, float, float], ...]


FOLIAGE_CHARS = ".,:;*+x"
ORNAMENT_PALETTE = ((190, 26, 43), (225, 44, 52), (221, 171, 65), (248, 207, 100), (220, 226, 232))


def _mix(a: int, b: int, t: float) -> int:
    return max(0, min(255, round(a + (b - a) * t)))


def create_scene(seed: int = 20261206, foliage_count: int = 7600,
                 light_count: int = 180, ornament_count: int = 34,
                 snow_count: int = 145) -> Scene:
    """Build a reproducible 3D-like Christmas scene in world coordinates."""
    rng = random.Random(seed)
    foliage: list[Glyph] = []

    # Layered, scalloped fir silhouette. Points occupy the visible volume, with
    # more density near the branch tips to preserve the glyph-art appearance.
    tree_height = 4.35
    tiers = 7
    per_tier = max(1, foliage_count // tiers)
    for tier in range(tiers):
        count = per_tier + (1 if tier < foliage_count % tiers else 0)
        y0 = 0.22 + tier * 0.49
        y1 = min(tree_height - 0.03, y0 + 1.05)
        base_radius = 1.54
        phase = tier * 0.63
        for _ in range(count):
            y = rng.uniform(y0, y1)
            local = (y - y0) / max(0.001, y1 - y0)
            taper = max(0.05, 1.0 - (y / tree_height))
            # Distinct outward-pointing branch tips, softened by organic jitter.
            angle = rng.random() * math.tau
            branch_wave = 0.78 + 0.22 * math.cos(angle * 13.0 + phase)
            radial = base_radius * taper * branch_wave * (0.12 + 0.88 * math.sqrt(rng.random()))
            radial *= 0.90 + 0.13 * math.sin(local * math.pi)
            x = math.cos(angle) * radial
            z = math.sin(angle) * radial * 0.78
            shade = rng.random()
            # Slightly warmer highlights on the right/front, deeper greens within.
            depth_light = max(0.0, (z + 1.35) / 2.7) * 0.22 + max(0.0, x) * 0.055
            base = (18, 83, 48) if shade < 0.48 else (33, 125, 65)
            if shade > 0.91:
                base = (69, 157, 82)
            amount = min(0.32, depth_light + rng.random() * 0.05)
            color = tuple(_mix(c, 130 if i == 1 else 112, amount) for i, c in enumerate(base))
            char = rng.choice(FOLIAGE_CHARS)
            foliage.append(Glyph(x, y, z, char, color, tier))

    # An additional fine outer contour of needles breaks up the cone silhouette.
    contour_count = max(220, foliage_count // 8)
    for i in range(contour_count):
        y = rng.uniform(0.25, tree_height - 0.05)
        a = rng.random() * math.tau
        radius = 1.56 * (1.0 - y / tree_height) * (0.96 + 0.11 * math.sin(a * 13 + y * 3))
        foliage.append(Glyph(math.cos(a) * radius, y, math.sin(a) * radius * .8,
                             rng.choice("*+.:"), (73, 166, 88), 8))

    # Helical string lights that wrap around the tree from bottom to top.
    lights: list[Light] = []
    for i in range(light_count):
        p = i / max(1, light_count - 1)
        y = 0.28 + p * 3.95
        theta = p * math.tau * 5.6 - 0.6
        radius = 1.53 * (1 - y / tree_height) * 0.97
        lights.append(Light(math.cos(theta) * radius, y,
                            math.sin(theta) * radius * .82, p,
                            (255, 213 + int(20 * math.sin(p * math.tau)), 122)))

    # Ornaments are arranged on several irregular bands, biased toward the camera.
    ornaments: list[Ornament] = []
    for i in range(ornament_count):
        tier = i % 6
        y = 0.55 + tier * 0.57 + rng.uniform(-0.12, 0.12)
        theta = rng.uniform(-1.28, 1.28)  # front-facing arc, with a little side variation
        radius = 1.48 * (1 - y / tree_height) * rng.uniform(0.82, 1.02)
        ornaments.append(Ornament(math.sin(theta) * radius, y,
                                  math.cos(theta) * radius * .78,
                                  rng.choice(ORNAMENT_PALETTE), rng.uniform(.045, .075)))

    snow = tuple(Snowflake(rng.uniform(-2.7, 2.7), rng.uniform(-0.2, 5.3),
                           rng.uniform(-2.2, 2.2), rng.uniform(.18, .62),
                           rng.uniform(-.18, .18), rng.random() * math.tau,
                           rng.uniform(.6, 1.7)) for _ in range(snow_count))
    stars = tuple((rng.random(), rng.random(), rng.uniform(.4, 1.0), rng.random() * math.tau)
                  for _ in range(105))
    forest = tuple((rng.uniform(-3.8, 3.8), rng.uniform(0.35, 1.15),
                    rng.uniform(.18, .38), rng.uniform(.2, .65), rng.uniform(0, math.tau))
                   for _ in range(28))
    return Scene(tuple(foliage), tuple(lights), tuple(ornaments), snow, stars, forest)
