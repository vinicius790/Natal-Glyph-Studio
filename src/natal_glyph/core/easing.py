"""Scalar and vectorized easing curves and temporal cue evaluation."""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

CUE_STILL = 0
CUE_GROW = 1
CUE_WIPE = 2
CUE_POP = 3
CUE_STREAM = 4
CUE_TWINKLE = 5
CUE_DRIFT = 6

CUE_KINDS = {
    "STILL": CUE_STILL,
    "GROW": CUE_GROW,
    "WIPE": CUE_WIPE,
    "POP": CUE_POP,
    "STREAM": CUE_STREAM,
    "TWINKLE": CUE_TWINKLE,
    "DRIFT": CUE_DRIFT,
}


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def smoothstep(value: float) -> float:
    x = clamp(value)
    return x * x * (3.0 - 2.0 * x)


def quintic_smooth(value: float) -> float:
    x = clamp(value)
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def ease_out_cubic(value: float) -> float:
    x = clamp(value)
    inv = 1.0 - x
    return 1.0 - inv * inv * inv


def elastic_pop(value: float) -> float:
    x = clamp(value)
    if x <= 0.0 or x >= 1.0:
        return x
    return 1.0 - math.pow(2.0, -8.5 * x) * math.cos(x * math.pi * 2.6)


def spiral_wipe(progress: float, phase: float, sharpness: float = 14.0) -> float:
    return clamp((progress - phase) * sharpness)


@dataclass(frozen=True, slots=True)
class Cue:
    """Choreography descriptor attached to procedural elements."""

    start: float = 0.0
    duration: float = 0.8
    phase: float = 0.0
    kind: int = CUE_STILL


def evaluate_cues_np(
    t: float,
    starts: np.ndarray,
    durations: np.ndarray,
    phases: np.ndarray,
    kinds: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized evaluation returning (alpha, scale, y_offset) in float32."""
    safe_dur = np.maximum(durations, 1e-4)
    u = np.clip((np.float32(t) - starts) / safe_dur, 0.0, 1.0).astype(np.float32)
    quint = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)

    alpha = np.ones_like(u, dtype=np.float32)
    scale = np.ones_like(u, dtype=np.float32)
    dy = np.zeros_like(u, dtype=np.float32)

    active_mask = kinds != CUE_STILL
    alpha = np.where(active_mask, quint, alpha)

    grow_mask = kinds == CUE_GROW
    if np.any(grow_mask):
        scale = np.where(grow_mask, 0.25 + 0.75 * quint, scale)
        dy = np.where(grow_mask, -(1.0 - quint) * 0.08, dy)

    wipe_mask = kinds == CUE_WIPE
    if np.any(wipe_mask):
        spark_boost = np.exp(-((u - 0.35) ** 2) * 18.0) * np.where((u > 0.0) & (u < 1.0), 0.45, 0.0)
        scale = np.where(wipe_mask, 0.4 + 0.6 * quint + spark_boost, scale)

    pop_mask = kinds == CUE_POP
    if np.any(pop_mask):
        pop_curve = np.where(
            u <= 0.0,
            0.0,
            np.where(u >= 1.0, 1.0, 1.0 - np.power(2.0, -8.0 * u) * np.cos(u * (math.pi * 2.4))),
        )
        scale = np.where(pop_mask, np.clip(pop_curve, 0.0, 1.32), scale)

    stream_mask = kinds == CUE_STREAM
    if np.any(stream_mask):
        dy = np.where(stream_mask, -(1.0 - quint) * 0.55, dy)
        scale = np.where(stream_mask, 0.35 + 0.65 * quint, scale)

    twinkle_mask = kinds == CUE_TWINKLE
    if np.any(twinkle_mask):
        tw = 0.74 + 0.26 * np.sin(np.float32(t) * 3.2 + phases)
        alpha = np.where(twinkle_mask, quint * tw, alpha)

    return alpha.astype(np.float32), scale.astype(np.float32), dy.astype(np.float32)
