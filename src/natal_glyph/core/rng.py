"""Deterministic Dual-RNG separating static 3D world geometry from motion choreography."""
from __future__ import annotations

from dataclasses import dataclass
import random
import numpy as np

GOLDEN_GAMMA = 0x9E3779B97F4A7C15
MASK64 = 0xFFFFFFFFFFFFFFFF


def _splitmix64(seed: int) -> int:
    z = (int(seed) + GOLDEN_GAMMA) & MASK64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return (z ^ (z >> 31)) & MASK64


@dataclass(slots=True)
class DualRNG:
    """Pairs an isolated geometry stream with an independent choreography stream.

    Changing timing, cues, camera speed or reveal phases never alters the
    underlying botanical or prop geometry for a given seed.
    """

    seed: int
    geometry: np.random.Generator
    motion: np.random.Generator
    py_geometry: random.Random
    py_motion: random.Random

    @classmethod
    def from_seed(cls, seed: int) -> "DualRNG":
        g_seed = _splitmix64(seed)
        m_seed = _splitmix64(seed ^ 0xD1B54A32D192ED03)
        return cls(
            seed=int(seed),
            geometry=np.random.default_rng(g_seed),
            motion=np.random.default_rng(m_seed),
            py_geometry=random.Random(g_seed),
            py_motion=random.Random(m_seed),
        )
