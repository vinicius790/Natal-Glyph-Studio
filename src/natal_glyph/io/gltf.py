"""Native glTF 2.0 / GLB exporter for the procedural Natal Glyph Studio 20.0 scene.

The exporter intentionally uses only the Python standard library plus the
project's own scene model. It writes real indexed triangle meshes with
consistent outward winding, PBR materials with ``KHR_materials_emissive_strength``,
vertex-coloured glyph geometry, rotated gift boxes with ribbon bows, 3D snow
crystals, a 3-sphere snowman with top hat and carrot nose, a perspective camera,
``KHR_lights_punctual`` lights, and an animated star topper.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import random
import struct
from typing import Sequence

from ..core.palette import get_palette
from ..core.settings import SceneSettings
from ..scene import Scene, create_scene

Vec3 = tuple[float, float, float]
Color = tuple[int, int, int]


def _norm(v: Vec3) -> Vec3:
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / length, v[1] / length, v[2] / length)


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _rot_y(p: Vec3, yaw: float, pivot: Vec3 = (0.0, 0.0, 0.0)) -> Vec3:
    if abs(yaw) < 1e-7:
        return p
    c, s = math.cos(yaw), math.sin(yaw)
    dx, dy, dz = p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]
    return (pivot[0] + dx * c + dz * s, pivot[1] + dy, pivot[2] - dx * s + dz * c)


def _rot_y_dir(n: Vec3, yaw: float) -> Vec3:
    if abs(yaw) < 1e-7:
        return n
    c, s = math.cos(yaw), math.sin(yaw)
    return (n[0] * c + n[2] * s, n[1], -n[0] * s + n[2] * c)


def _rgba(color: Color, alpha: int = 255) -> tuple[float, float, float, float]:
    return (color[0] / 255.0, color[1] / 255.0, color[2] / 255.0, alpha / 255.0)


@dataclass(slots=True)
class _Mesh:
    name: str
    material: str
    positions: list[float] = field(default_factory=list)
    normals: list[float] = field(default_factory=list)
    colors: list[float] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)

    def vertex(self, p: Vec3, n: Vec3, color: Color | None = None, alpha: int = 255) -> int:
        self.positions.extend((float(p[0]), float(p[1]), float(p[2])))
        nn = _norm(n)
        self.normals.extend(nn)
        if color is not None:
            self.colors.extend(_rgba(color, alpha))
        return len(self.positions) // 3 - 1

    def tri(self, a: int, b: int, c: int) -> None:
        self.indices.extend((a, b, c))

    def quad(
        self,
        points: Sequence[Vec3],
        color: Color | None = None,
        alpha: int = 255,
        normal: Vec3 | None = None,
    ) -> None:
        if len(points) != 4:
            raise ValueError("quad precisa de quatro vértices")
        n = normal or _norm(_cross(
            (points[1][0] - points[0][0], points[1][1] - points[0][1], points[1][2] - points[0][2]),
            (points[2][0] - points[0][0], points[2][1] - points[0][1], points[2][2] - points[0][2]),
        ))
        ids = [self.vertex(p, n, color, alpha) for p in points]
        self.tri(ids[0], ids[1], ids[2])
        self.tri(ids[0], ids[2], ids[3])

    def add_box(self, center: Vec3, size: Vec3, color: Color, yaw: float = 0.0, pivot: Vec3 | None = None) -> None:
        x, y, z = center
        sx, sy, sz = (v * 0.5 for v in size)
        pv = pivot if pivot is not None else center
        faces: list[tuple[tuple[Vec3, Vec3, Vec3, Vec3], Vec3]] = [
            (((x - sx, y - sy, z + sz), (x + sx, y - sy, z + sz), (x + sx, y + sy, z + sz), (x - sx, y + sy, z + sz)), (0.0, 0.0, 1.0)),
            (((x + sx, y - sy, z - sz), (x - sx, y - sy, z - sz), (x - sx, y + sy, z - sz), (x + sx, y + sy, z - sz)), (0.0, 0.0, -1.0)),
            (((x - sx, y - sy, z - sz), (x - sx, y - sy, z + sz), (x - sx, y + sy, z + sz), (x - sx, y + sy, z - sz)), (-1.0, 0.0, 0.0)),
            (((x + sx, y - sy, z + sz), (x + sx, y - sy, z - sz), (x + sx, y + sy, z - sz), (x + sx, y + sy, z + sz)), (1.0, 0.0, 0.0)),
            (((x - sx, y + sy, z + sz), (x + sx, y + sy, z + sz), (x + sx, y + sy, z - sz), (x - sx, y + sy, z - sz)), (0.0, 1.0, 0.0)),
            (((x - sx, y - sy, z - sz), (x + sx, y - sy, z - sz), (x + sx, y - sy, z + sz), (x - sx, y - sy, z + sz)), (0.0, -1.0, 0.0)),
        ]
        for points, normal in faces:
            if abs(yaw) > 1e-7:
                pts_rot = [_rot_y(pt, yaw, pv) for pt in points]
                norm_rot = _rot_y_dir(normal, yaw)
                self.quad(pts_rot, color, normal=norm_rot)
            else:
                self.quad(points, color, normal=normal)

    def add_sphere(
        self,
        center: Vec3,
        radius: float,
        color: Color,
        segments: int = 9,
        rings: int = 6,
        scale: Vec3 = (1.0, 1.0, 1.0),
    ) -> None:
        cx, cy, cz = center
        top_idx = self.vertex((cx, cy + radius * scale[1], cz), (0.0, 1.0, 0.0), color)
        bot_idx = self.vertex((cx, cy - radius * scale[1], cz), (0.0, -1.0, 0.0), color)
        grid: list[list[int]] = []
        for j in range(1, rings):
            phi = math.pi * j / rings
            row = []
            for i in range(segments):
                theta = math.tau * i / segments
                n = (math.sin(phi) * math.cos(theta), math.cos(phi), math.sin(phi) * math.sin(theta))
                p = (cx + n[0] * radius * scale[0], cy + n[1] * radius * scale[1], cz + n[2] * radius * scale[2])
                normal = _norm((n[0] / scale[0], n[1] / scale[1], n[2] / scale[2]))
                row.append(self.vertex(p, normal, color))
            grid.append(row)
        for i in range(segments):
            ni = (i + 1) % segments
            self.tri(top_idx, grid[0][ni], grid[0][i])
            self.tri(bot_idx, grid[-1][i], grid[-1][ni])
        for j in range(len(grid) - 1):
            for i in range(segments):
                ni = (i + 1) % segments
                a, b = grid[j][i], grid[j][ni]
                c, d = grid[j + 1][ni], grid[j + 1][i]
                self.tri(a, b, d)
                self.tri(b, c, d)

    def add_octahedron(
        self,
        center: Vec3,
        radius: float,
        color: Color,
        alpha: int = 255,
        scale: Vec3 = (1.0, 1.0, 1.0),
        yaw: float = 0.0,
    ) -> None:
        x, y, z = center
        rx, ry, rz = radius * scale[0], radius * scale[1], radius * scale[2]
        raw_points = [
            (x, y + ry, z),
            (x + rx, y, z),
            (x, y, z + rz),
            (x - rx, y, z),
            (x, y, z - rz),
            (x, y - ry, z),
        ]
        points = [_rot_y(pt, yaw, center) for pt in raw_points] if abs(yaw) > 1e-7 else raw_points
        faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
        for a, b, c in faces:
            pa, pb, pc = points[a], points[b], points[c]
            n = _norm(_cross((pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]), (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])))
            ids = [self.vertex(points[k], n, color, alpha) for k in (a, b, c)]
            self.tri(*ids)

    def add_stellated_crystal(self, center: Vec3, radius: float, color: Color, yaw: float = 0.0) -> None:
        """Build a 3D multi-axis stellated snow crystal from intersecting elongated octahedra."""
        self.add_octahedron(center, radius, color, scale=(0.28, 1.35, 0.28), yaw=yaw)
        self.add_octahedron(center, radius, color, scale=(1.28, 0.28, 0.28), yaw=yaw)
        self.add_octahedron(center, radius, color, scale=(0.28, 0.28, 1.28), yaw=yaw)

    def add_cylinder(self, start: Vec3, end: Vec3, radius: float, color: Color, sides: int = 7) -> None:
        axis = (end[0] - start[0], end[1] - start[1], end[2] - start[2])
        length = math.sqrt(sum(v * v for v in axis))
        if length < 1e-6:
            return
        w = _norm(axis)
        helper: Vec3 = (0.0, 0.0, 1.0) if abs(w[2]) < 0.88 else (1.0, 0.0, 0.0)
        u = _norm(_cross(w, helper))
        v = _norm(_cross(w, u))
        ring_a, ring_b = [], []
        for i in range(sides):
            angle = math.tau * i / sides
            radial = (
                u[0] * math.cos(angle) + v[0] * math.sin(angle),
                u[1] * math.cos(angle) + v[1] * math.sin(angle),
                u[2] * math.cos(angle) + v[2] * math.sin(angle),
            )
            pa = (start[0] + radial[0] * radius, start[1] + radial[1] * radius, start[2] + radial[2] * radius)
            pb = (end[0] + radial[0] * radius, end[1] + radial[1] * radius, end[2] + radial[2] * radius)
            ring_a.append(self.vertex(pa, radial, color))
            ring_b.append(self.vertex(pb, radial, color))
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(ring_a[i], ring_b[j], ring_b[i])
            self.tri(ring_a[i], ring_a[j], ring_b[j])
        ca = self.vertex(start, (-w[0], -w[1], -w[2]), color)
        cb = self.vertex(end, w, color)
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(ca, ring_a[j], ring_a[i])
            self.tri(cb, ring_b[i], ring_b[j])

    def add_directed_cone(self, base: Vec3, tip: Vec3, radius: float, color: Color, sides: int = 8) -> None:
        """Watertight cone oriented along arbitrary 3D axis (e.g. snowman carrot nose)."""
        axis = (tip[0] - base[0], tip[1] - base[1], tip[2] - base[2])
        length = math.sqrt(sum(v * v for v in axis))
        if length < 1e-6:
            return
        w = _norm(axis)
        helper: Vec3 = (0.0, 1.0, 0.0) if abs(w[1]) < 0.88 else (1.0, 0.0, 0.0)
        u = _norm(_cross(w, helper))
        v = _norm(_cross(w, u))
        ring: list[int] = []
        slope = radius / length
        for i in range(sides):
            angle = math.tau * i / sides
            radial = (
                u[0] * math.cos(angle) + v[0] * math.sin(angle),
                u[1] * math.cos(angle) + v[1] * math.sin(angle),
                u[2] * math.cos(angle) + v[2] * math.sin(angle),
            )
            pt = (base[0] + radial[0] * radius, base[1] + radial[1] * radius, base[2] + radial[2] * radius)
            n = _norm((radial[0] + w[0] * slope, radial[1] + w[1] * slope, radial[2] + w[2] * slope))
            ring.append(self.vertex(pt, n, color))
        tip_idx = self.vertex(tip, w, color)
        base_idx = self.vertex(base, (-w[0], -w[1], -w[2]), color)
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(ring[i], ring[j], tip_idx)
            self.tri(base_idx, ring[j], ring[i])

    def add_cone(
        self,
        center_x: float,
        base_y: float,
        center_z: float,
        height: float,
        radius_bottom: float,
        radius_top: float,
        color: Color,
        sides: int = 24,
    ) -> None:
        lower, upper = [], []
        y1 = base_y + height
        for i in range(sides):
            a = math.tau * i / sides
            c, s = math.cos(a), math.sin(a)
            n = _norm((c, (radius_bottom - radius_top) / max(0.001, height), s))
            lower.append(self.vertex((center_x + c * radius_bottom, base_y, center_z + s * radius_bottom), n, color))
            upper.append(self.vertex((center_x + c * radius_top, y1, center_z + s * radius_top), n, color))
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(lower[i], upper[i], upper[j])
            self.tri(lower[i], upper[j], lower[j])
        center = self.vertex((center_x, base_y, center_z), (0.0, -1.0, 0.0), color)
        for i in range(sides):
            self.tri(center, lower[i], lower[(i + 1) % sides])
        if radius_top > 0.001:
            top = self.vertex((center_x, y1, center_z), (0.0, 1.0, 0.0), color)
            for i in range(sides):
                self.tri(top, upper[(i + 1) % sides], upper[i])

    def add_glyph(self, center: Vec3, char: str, color: Color, radius: float = 0.015) -> None:
        x, y, z = center
        tall = 1.0 if char in "|!il" else (1.25 if char in "*+x#%@" else 0.78)
        wide = 0.72 if char in ".,:;'" else 1.0
        h = radius * tall
        w = radius * wide
        self.quad(((x - w, y - h, z), (x + w, y - h, z), (x + w * 0.55, y + h, z), (x - w * 0.55, y + h, z)), color, normal=(0.0, 0.0, 1.0))
        self.quad(((x, y - h, z - w), (x, y - h, z + w), (x, y + h, z + w * 0.55), (x, y + h, z - w * 0.55)), color, normal=(1.0, 0.0, 0.0))

    def add_star(self, radius: float, thickness: float, color: Color) -> None:
        outline = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = radius if i % 2 == 0 else radius * 0.43
            outline.append((math.cos(a) * r, math.sin(a) * r))
        front, back = [], []
        for x, y in outline:
            front.append(self.vertex((x, y, thickness * 0.5), (0.0, 0.0, 1.0), color))
            back.append(self.vertex((x, y, -thickness * 0.5), (0.0, 0.0, -1.0), color))
        cf = self.vertex((0.0, 0.0, thickness * 0.5), (0.0, 0.0, 1.0), color)
        cb = self.vertex((0.0, 0.0, -thickness * 0.5), (0.0, 0.0, -1.0), color)
        for i in range(10):
            j = (i + 1) % 10
            self.tri(cf, front[i], front[j])
            self.tri(cb, back[j], back[i])
            self.quad(
                (
                    (outline[i][0], outline[i][1], -thickness * 0.5),
                    (outline[j][0], outline[j][1], -thickness * 0.5),
                    (outline[j][0], outline[j][1], thickness * 0.5),
                    (outline[i][0], outline[i][1], thickness * 0.5),
                ),
                color,
            )


_MATERIALS: dict[str, dict] = {
    "foliage": {"baseColorFactor": [0.16, 0.39, 0.20, 1.0], "metallicFactor": 0.02, "roughnessFactor": 0.88},
    "glyphs": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.78},
    "branch": {"baseColorFactor": [0.20, 0.24, 0.13, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.93},
    "bark": {"baseColorFactor": [0.28, 0.16, 0.085, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.94},
    "bulb": {
        "baseColorFactor": [1.0, 0.76, 0.35, 1.0],
        "metallicFactor": 0.1,
        "roughnessFactor": 0.18,
        "emissiveFactor": [1.0, 0.62, 0.21],
        "emissiveStrength": 4.2,
    },
    "red": {"baseColorFactor": [0.64, 0.05, 0.085, 1.0], "metallicFactor": 0.38, "roughnessFactor": 0.20},
    "gold": {"baseColorFactor": [0.92, 0.66, 0.20, 1.0], "metallicFactor": 0.78, "roughnessFactor": 0.18, "emissiveFactor": [0.18, 0.09, 0.01]},
    "star_gold": {
        "baseColorFactor": [1.0, 0.82, 0.32, 1.0],
        "metallicFactor": 0.85,
        "roughnessFactor": 0.14,
        "emissiveFactor": [1.0, 0.76, 0.24],
        "emissiveStrength": 5.5,
    },
    "silver": {"baseColorFactor": [0.76, 0.84, 0.93, 1.0], "metallicFactor": 0.84, "roughnessFactor": 0.15},
    "crystal": {
        "baseColorFactor": [0.80, 0.94, 1.0, 1.0],
        "metallicFactor": 0.15,
        "roughnessFactor": 0.08,
        "emissiveFactor": [0.24, 0.56, 0.85],
        "emissiveStrength": 1.6,
    },
    "snow": {"baseColorFactor": [0.86, 0.92, 0.99, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.52},
    "charcoal": {"baseColorFactor": [0.09, 0.10, 0.13, 1.0], "metallicFactor": 0.12, "roughnessFactor": 0.65},
    "carrot": {"baseColorFactor": [0.94, 0.41, 0.08, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.55},
    "moon": {
        "baseColorFactor": [0.97, 0.91, 0.72, 1.0],
        "metallicFactor": 0.0,
        "roughnessFactor": 0.9,
        "emissiveFactor": [0.55, 0.48, 0.31],
        "emissiveStrength": 2.0,
    },
    "pine": {"baseColorFactor": [0.025, 0.085, 0.09, 1.0], "metallicFactor": 0.0, "roughnessFactor": 1.0},
    "ground": {"baseColorFactor": [0.08, 0.12, 0.19, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.96},
    "cabin": {"baseColorFactor": [0.22, 0.12, 0.10, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.86},
    "window": {
        "baseColorFactor": [1.0, 0.64, 0.25, 1.0],
        "metallicFactor": 0.0,
        "roughnessFactor": 0.18,
        "emissiveFactor": [1.0, 0.36, 0.06],
        "emissiveStrength": 3.4,
    },
    "aurora": {
        "baseColorFactor": [0.18, 0.82, 0.67, 0.34],
        "metallicFactor": 0.0,
        "roughnessFactor": 0.35,
        "alphaMode": "BLEND",
        "emissiveFactor": [0.08, 0.34, 0.22],
        "emissiveStrength": 1.8,
    },
    "sleigh": {"baseColorFactor": [0.58, 0.035, 0.055, 1.0], "metallicFactor": 0.28, "roughnessFactor": 0.3},
    "deer": {"baseColorFactor": [0.29, 0.16, 0.09, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.9},
}


def _material_doc(name: str, glow: float = 1.0) -> dict:
    source = _MATERIALS[name]
    doc: dict = {
        "name": f"NGS_{name}",
        "pbrMetallicRoughness": {
            "baseColorFactor": source["baseColorFactor"],
            "metallicFactor": source.get("metallicFactor", 0.0),
            "roughnessFactor": source.get("roughnessFactor", 0.8),
        },
    }
    if "emissiveFactor" in source:
        doc["emissiveFactor"] = source["emissiveFactor"]
    if "emissiveStrength" in source:
        strength = round(max(1.0, float(source["emissiveStrength"]) * max(0.35, glow)), 3)
        doc["extensions"] = {
            "KHR_materials_emissive_strength": {
                "emissiveStrength": strength,
            }
        }
    if "alphaMode" in source:
        doc["alphaMode"] = source["alphaMode"]
    if name in {"glyphs", "aurora"}:
        doc["doubleSided"] = True
    return doc


def _add_aurora(mesh: _Mesh, scene: Scene, palette: dict) -> None:
    for idx, (_start, vertical, thick, phase) in enumerate(scene.aurora):
        points = []
        for j in range(25):
            x = (j / 24 - 0.5) * 9.5
            y = 5.1 - vertical * 2.0 + math.sin(j * 0.24 + phase) * thick * 4.5 + math.sin(j * 0.09 + phase * 2) * 0.18
            z = -3.6 - idx * 0.08
            points.append((x, y, z))
        for a, b in zip(points, points[1:]):
            up = (a[0], a[1] + 0.16, a[2])
            down = (a[0], a[1] - 0.16, a[2])
            up2 = (b[0], b[1] + 0.16, b[2])
            down2 = (b[0], b[1] - 0.16, b[2])
            mesh.quad((down, down2, up2, up), palette["aurora"], alpha=50, normal=(0.0, 0.0, 1.0))


def _add_snowman(meshes: dict[str, _Mesh], palette: dict) -> None:
    """Build a 3-sphere 3D snowman with coal buttons/eyes, top hat, scarf, arms and carrot nose."""
    sx, sz = 2.05, -0.58
    yaw = -0.38  # Turned slightly toward the tree & main camera
    snow_col = palette["snow"]
    coal_col = (24, 26, 32)
    carrot_col = (242, 108, 24)

    # Three stacked snow spheres
    meshes["snowman-body"].add_sphere((sx, 0.31, sz), 0.35, snow_col, 14, 10, scale=(1.04, 0.94, 1.04))
    meshes["snowman-body"].add_sphere((sx, 0.78, sz), 0.255, snow_col, 14, 10, scale=(1.02, 0.96, 1.02))
    head_y = 1.15
    meshes["snowman-body"].add_sphere((sx, head_y, sz), 0.185, snow_col, 14, 10)

    # Red festive scarf ring around neck
    meshes["gifts-red"].add_cylinder((sx, 0.96, sz), (sx, 1.015, sz), 0.165, palette["red"], 14)
    tail_a = _rot_y((sx + 0.11, 0.97, sz + 0.12), yaw, (sx, 0.97, sz))
    tail_b = _rot_y((sx + 0.16, 0.74, sz + 0.19), yaw, (sx, 0.97, sz))
    meshes["gifts-red"].add_cylinder(tail_a, tail_b, 0.032, palette["red"], 6)

    # Top hat (brim + crown + red ribbon band)
    meshes["snowman-hat"].add_cylinder((sx, 1.305, sz), (sx, 1.335, sz), 0.215, coal_col, 16)
    meshes["snowman-hat"].add_cylinder((sx, 1.335, sz), (sx, 1.575, sz), 0.135, coal_col, 16)
    meshes["gifts-red"].add_cylinder((sx, 1.336, sz), (sx, 1.375, sz), 0.139, palette["red"], 16)

    # Eyes & coal buttons
    for side in (-0.068, 0.068):
        eye_pos = _rot_y((sx + side, head_y + 0.045, sz + 0.165), yaw, (sx, head_y, sz))
        meshes["snowman-hat"].add_sphere(eye_pos, 0.022, coal_col, 7, 5)
    for by, bz in ((0.86, 0.238), (0.76, 0.252), (0.66, 0.235)):
        btn_pos = _rot_y((sx, by, sz + bz), yaw, (sx, by, sz))
        meshes["snowman-hat"].add_sphere(btn_pos, 0.024, coal_col, 7, 5)

    # Carrot nose pointing outward
    nose_base = _rot_y((sx, head_y + 0.005, sz + 0.172), yaw, (sx, head_y, sz))
    nose_tip = _rot_y((sx, head_y - 0.010, sz + 0.335), yaw, (sx, head_y, sz))
    meshes["snowman-nose"].add_directed_cone(nose_base, nose_tip, 0.034, carrot_col, 10)

    # Wooden twig arms
    for sign in (-1.0, 1.0):
        sh = _rot_y((sx + sign * 0.22, 0.82, sz), yaw, (sx, 0.82, sz))
        el = _rot_y((sx + sign * 0.54, 0.98, sz + 0.05), yaw, (sx, 0.82, sz))
        twig = _rot_y((sx + sign * 0.47, 1.07, sz + 0.07), yaw, (sx, 0.82, sz))
        meshes["branch-skeleton"].add_cylinder(sh, el, 0.018, (92, 58, 36), 6)
        meshes["branch-skeleton"].add_cylinder(
            _rot_y((sx + sign * 0.42, 0.92, sz + 0.03), yaw, (sx, 0.82, sz)),
            twig,
            0.012,
            (92, 58, 36),
            5,
        )


def _scene_meshes(cfg: SceneSettings, scene: Scene) -> tuple[dict[str, _Mesh], dict]:
    p = get_palette(cfg.palette)
    meshes = {
        name: _Mesh(name, material)
        for name, material in (
            ("glyph-canopy", "glyphs"),
            ("canopy-layers", "foliage"),
            ("branch-skeleton", "branch"),
            ("trunk", "bark"),
            ("garland", "gold"),
            ("bulbs", "bulb"),
            ("ornaments-red", "red"),
            ("ornaments-gold", "gold"),
            ("ornaments-silver", "silver"),
            ("star-topper", "star_gold"),
            ("gifts-red", "red"),
            ("gifts-gold", "gold"),
            ("gifts-silver", "silver"),
            ("gift-ribbons", "gold"),
            ("snow-crystals", "crystal"),
            ("snowman-body", "snow"),
            ("snowman-hat", "charcoal"),
            ("snowman-nose", "carrot"),
            ("snowfall", "snow"),
            ("background-stars", "silver"),
            ("moon", "moon"),
            ("forest", "pine"),
            ("ground", "ground"),
            ("cabin", "cabin"),
            ("cabin-windows", "window"),
            ("aurora-ribbons", "aurora"),
            ("sleigh", "sleigh"),
            ("reindeer", "deer"),
        )
    }

    # Snow ground / floor and trunk anchor.
    meshes["ground"].add_box((0.0, -0.13, -0.2), (11.0, 0.22, 8.0), p["ground"])
    meshes["trunk"].add_cylinder((0.0, 0.02, 0.0), (0.0, 0.72, 0.0), 0.17, p["trunk"], 10)

    # Layered branch shelves give the tree its sculpted conifer silhouette.
    tiers = cfg.tree_tiers
    shape_factor = {"classic": 1.0, "slim": 0.78, "full": 1.13, "layered": 1.03}[cfg.tree_shape]
    for tier in range(tiers):
        y0 = 0.18 + tier * (cfg.tree_height - 0.55) / tiers
        h = max(0.25, cfg.tree_height / tiers * 1.9)
        radius = cfg.tree_width * (1.0 - y0 / cfg.tree_height) * shape_factor
        base = tuple(p["foliage"])
        if tier % 3 == 0:
            base = tuple(p["foliage_dark"])
        elif tier % 3 == 2:
            base = tuple(p["foliage_light"])
        meshes["canopy-layers"].add_cone(0.0, y0, 0.0, h, radius, max(0.018, radius * 0.13), base, 22)

    # Fine crossed glyph leaves; vertex colors retain procedural palette variation.
    for leaf in scene.foliage:
        meshes["glyph-canopy"].add_glyph(
            (leaf.x, leaf.y, leaf.z),
            leaf.char,
            leaf.color,
            0.0125 if leaf.char in ".,:;'" else 0.017,
        )

    for branch in scene.branches:
        meshes["branch-skeleton"].add_cylinder(
            (branch.x1, branch.y1, branch.z1),
            (branch.x2, branch.y2, branch.z2),
            max(0.008, branch.width * 0.009),
            branch.color,
            6,
        )

    if cfg.show_garland or cfg.show_lights:
        if cfg.show_garland and len(scene.lights) > 1:
            for a, b in zip(scene.lights, scene.lights[1:]):
                meshes["garland"].add_cylinder((a.x, a.y, a.z), (b.x, b.y, b.z), 0.014, p["gold"], 5)
        if cfg.show_lights:
            for lamp in scene.lights:
                meshes["bulbs"].add_sphere((lamp.x, lamp.y, lamp.z), 0.036, p["bulb"], 7, 5)

    if cfg.show_ornaments:
        by_color = {"ornaments-red": p["red"], "ornaments-gold": p["gold"], "ornaments-silver": p["silver"]}
        for ornament in scene.ornaments:
            key = (
                "ornaments-red"
                if ornament.color == p["red"]
                else "ornaments-gold"
                if ornament.color == p["gold"]
                else "ornaments-silver"
            )
            mesh = meshes[key]
            mesh.add_sphere((ornament.x, ornament.y, ornament.z), ornament.radius, by_color[key], 10, 7)
            mesh.add_cylinder(
                (ornament.x, ornament.y + ornament.radius, ornament.z),
                (ornament.x, ornament.y + ornament.radius * 1.35, ornament.z),
                0.009,
                p["gold"],
                6,
            )

    # Star topper on its own animated node.
    meshes["star-topper"].add_star(0.25, 0.085, p["gold"])

    # Gift boxes with natural organic yaw angles, fitted lids, cross-ribbons and bow loops.
    if cfg.show_gifts:
        specs = [
            (-0.96, -0.95, 0.62, 0.48, 0.52, 0.24, p["red"], "gifts-red"),
            (0.78, -0.92, 0.55, 0.58, 0.46, -0.31, p["gold"], "gifts-gold"),
            (-0.12, -1.12, 0.64, 0.38, 0.54, 0.14, p["silver"], "gifts-silver"),
            (1.27, -0.52, 0.42, 0.37, 0.38, -0.46, p["red"], "gifts-red"),
            (-1.45, -0.47, 0.39, 0.31, 0.35, 0.39, p["silver"], "gifts-silver"),
            (0.38, -1.24, 0.36, 0.27, 0.34, -0.19, p["gold"], "gifts-gold"),
        ]
        for x, z, w, h, d, yaw, color, key in specs:
            pivot = (x, 0.0, z)
            meshes[key].add_box((x, h * 0.5 - 0.015, z), (w, h, d), color, yaw=yaw, pivot=pivot)
            # Subtle overhanging gift box lid
            meshes[key].add_box((x, h - 0.035, z), (w * 1.045, 0.075, d * 1.045), color, yaw=yaw, pivot=pivot)
            # Cross-ribbons rotated coherently with each gift box
            meshes["gift-ribbons"].add_box((x, h * 0.5 - 0.005, z), (w * 0.14, h + 0.036, d * 1.06), p["gold"], yaw=yaw, pivot=pivot)
            meshes["gift-ribbons"].add_box((x, h * 0.5 - 0.005, z), (w * 1.06, h + 0.036, d * 0.14), p["gold"], yaw=yaw, pivot=pivot)
            # Knot and 4-petal ribbon bow on top
            meshes["gift-ribbons"].add_sphere((x, h + 0.035, z), 0.048, p["gold"], 8, 6, scale=(1.0, 0.6, 1.0))
            for bow_angle in (0.35, -0.35, math.pi - 0.35, math.pi + 0.35):
                a = yaw + bow_angle
                tip = (x + math.cos(a) * min(w, d) * 0.30, h + 0.105, z + math.sin(a) * min(w, d) * 0.30)
                base_pt = (x + math.cos(a) * 0.02, h + 0.035, z + math.sin(a) * 0.02)
                meshes["gift-ribbons"].add_cylinder(base_pt, tip, 0.019, p["gold"], 6)

    # 3D stellated/octahedral snow crystals floating around the tree.
    crystal_total = 0
    if cfg.show_crystals and cfg.crystal_count > 0:
        crystal_rng = random.Random(cfg.seed ^ 0x5C8157A1)
        crystal_col = p["foliage_snow"]
        for idx in range(cfg.crystal_count):
            t = (idx + 0.5) / max(1, cfg.crystal_count)
            angle = idx * 2.399963229728653 + crystal_rng.uniform(-0.18, 0.18)
            cy = 0.55 + t * (cfg.tree_height - 0.35)
            orbit_r = cfg.tree_width * (1.08 - 0.52 * t) + crystal_rng.uniform(0.28, 0.85)
            cx = math.cos(angle) * orbit_r
            cz = math.sin(angle) * orbit_r * 0.88
            c_rad = crystal_rng.uniform(0.048, 0.088)
            meshes["snow-crystals"].add_stellated_crystal((cx, cy, cz), c_rad, crystal_col, yaw=angle * 0.7)
            crystal_total += 1

    if cfg.show_snowman:
        _add_snowman(meshes, p)

    if cfg.show_snow:
        for flake in scene.snow:
            meshes["snowfall"].add_octahedron((flake.x, flake.y, flake.z), 0.012 + flake.radius * 0.007, p["snow"])

    for x, y, strength, _phase in scene.stars:
        meshes["background-stars"].add_octahedron(((x - 0.5) * 15.0, (0.7 - y) * 9.0, -4.2), 0.012 + strength * 0.018, (194, 214, 245))

    if cfg.show_moon:
        meshes["moon"].add_sphere((3.15, 5.15, -4.0), 0.53, p["moon"], 20, 14)

    if cfg.show_forest:
        for xw, hf, wf, depth, _phase in scene.forest:
            x = xw * 3.7
            z = -3.1 - depth * 2.1
            height = 0.75 + hf * 0.9
            radius = 0.13 + wf * 0.38
            meshes["forest"].add_cone(x, 0.0, z, height, radius, 0.008, p["foliage_dark"], 9)
            meshes["forest"].add_cylinder((x, 0.02, z), (x, 0.32, z), 0.035, (55, 45, 34), 5)

    if cfg.show_cabin:
        meshes["cabin"].add_box((-3.0, 0.32, -2.2), (1.12, 0.68, 0.72), p["cabin"])
        meshes["cabin"].add_box((-3.0, 0.76, -2.2), (1.28, 0.13, 0.86), (35, 24, 30))
        meshes["cabin-windows"].add_box((-2.7, 0.4, -1.825), (0.14, 0.22, 0.025), (255, 180, 86))
        meshes["cabin-windows"].add_box((-3.22, 0.4, -1.825), (0.14, 0.22, 0.025), (255, 180, 86))

    if cfg.show_aurora:
        _add_aurora(meshes["aurora-ribbons"], scene, p)

    if cfg.show_sleigh:
        meshes["sleigh"].add_box((2.55, 2.7, -0.9), (1.15, 0.22, 0.42), (155, 25, 35))
        meshes["sleigh"].add_box((2.92, 2.98, -0.9), (0.22, 0.52, 0.42), (155, 25, 35))
        meshes["sleigh"].add_cylinder((2.0, 2.55, -1.12), (3.15, 2.55, -1.12), 0.035, p["gold"], 8)
        meshes["sleigh"].add_cylinder((2.0, 2.55, -0.68), (3.15, 2.55, -0.68), 0.035, p["gold"], 8)
        for idx in range(2):
            x = -1.15 - idx * 0.8
            meshes["reindeer"].add_sphere((x, 2.35, -0.9), 0.31, (112, 72, 43), 9, 6, scale=(1.45, 0.72, 0.7))
            meshes["reindeer"].add_cylinder((x + 0.18, 2.47, -0.9), (x + 0.42, 2.88, -0.9), 0.09, (112, 72, 43), 7)
            meshes["reindeer"].add_sphere((x + 0.47, 2.92, -0.9), 0.13, (130, 88, 53), 8, 6)
            for leg_x in (-0.17, 0.2):
                for leg_z in (-0.13, 0.13):
                    meshes["reindeer"].add_cylinder(
                        (x + leg_x, 2.2, -0.9 + leg_z),
                        (x + leg_x - 0.08, 1.83, -0.9 + leg_z),
                        0.035,
                        (82, 54, 36),
                        6,
                    )
            antler = (x + 0.48, 3.02, -0.9)
            meshes["reindeer"].add_cylinder(antler, (x + 0.52, 3.35, -0.9), 0.018, p["gold"], 5)
            meshes["reindeer"].add_cylinder((x + 0.52, 3.2, -0.9), (x + 0.34, 3.33, -0.9), 0.014, p["gold"], 5)
            meshes["reindeer"].add_cylinder((x + 0.52, 3.29, -0.9), (x + 0.70, 3.42, -0.9), 0.014, p["gold"], 5)

    # Remove empty batches while keeping deterministic mesh ordering.
    meshes = {key: value for key, value in meshes.items() if value.indices}
    palette_meta = {
        "palette": cfg.palette,
        "foliage": len(scene.foliage),
        "branches": len(scene.branches),
        "lights": len(scene.lights),
        "ornaments": len(scene.ornaments),
        "snow": len(scene.snow),
        "crystals": crystal_total,
        "snowman": bool(cfg.show_snowman),
    }
    return meshes, palette_meta


def _build_document(cfg: SceneSettings, scene: Scene, binary_uri: str | None) -> tuple[dict, bytes, dict]:
    meshes, meta = _scene_meshes(cfg, scene)
    binary = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    gltf_meshes: list[dict] = []
    nodes: list[dict] = []
    mesh_node_index: dict[str, int] = {}

    def append_blob(data: bytes, target: int | None = None) -> int:
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        binary.extend(data)
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target is not None:
            view["target"] = target
        buffer_views.append(view)
        return len(buffer_views) - 1

    mat_names = list(_MATERIALS)
    for mesh_name, mesh in meshes.items():
        if not mesh.indices or not mesh.positions:
            continue
        pos_bytes = struct.pack(f"<{len(mesh.positions)}f", *mesh.positions)
        norm_bytes = struct.pack(f"<{len(mesh.normals)}f", *mesh.normals)
        idx_bytes = struct.pack(f"<{len(mesh.indices)}I", *mesh.indices)
        pos_view = append_blob(pos_bytes, 34962)
        norm_view = append_blob(norm_bytes, 34962)
        idx_view = append_blob(idx_bytes, 34963)
        coords = list(zip(mesh.positions[0::3], mesh.positions[1::3], mesh.positions[2::3]))
        mins = [min(v[i] for v in coords) for i in range(3)]
        maxs = [max(v[i] for v in coords) for i in range(3)]
        pos_acc = len(accessors)
        accessors.append({"bufferView": pos_view, "componentType": 5126, "count": len(coords), "type": "VEC3", "min": mins, "max": maxs})
        norm_acc = len(accessors)
        accessors.append({"bufferView": norm_view, "componentType": 5126, "count": len(coords), "type": "VEC3"})
        attributes = {"POSITION": pos_acc, "NORMAL": norm_acc}
        if mesh.colors:
            col_bytes = struct.pack(f"<{len(mesh.colors)}f", *mesh.colors)
            col_view = append_blob(col_bytes, 34962)
            col_acc = len(accessors)
            accessors.append({"bufferView": col_view, "componentType": 5126, "count": len(mesh.colors) // 4, "type": "VEC4"})
            attributes["COLOR_0"] = col_acc
        idx_acc = len(accessors)
        accessors.append({"bufferView": idx_view, "componentType": 5125, "count": len(mesh.indices), "type": "SCALAR"})
        gltf_meshes.append({
            "name": mesh_name,
            "primitives": [{"attributes": attributes, "indices": idx_acc, "material": mat_names.index(mesh.material), "mode": 4}],
        })
        node: dict = {"name": mesh_name.replace("-", "_").title(), "mesh": len(gltf_meshes) - 1}
        if mesh_name == "star-topper":
            node["translation"] = [0.0, cfg.tree_height + 0.27, 0.0]
            node["extras"] = {"role": "animated_topper", "animation": "slow_spin_and_pulse"}
            mesh_node_index["star"] = len(nodes)
        nodes.append(node)

    # Camera and photometric punctual lights.
    nodes.append({"name": "Camera_Main", "camera": 0, "translation": [0.0, 3.15, 10.8], "rotation": [-0.055, 0.0, 0.0, 0.9985]})
    nodes.append({"name": "Light_Key_Warm", "translation": [3.2, 7.0, 4.0], "extensions": {"KHR_lights_punctual": {"light": 0}}})
    nodes.append({"name": "Light_Fill_Cool", "translation": [-4.0, 5.0, 1.5], "extensions": {"KHR_lights_punctual": {"light": 1}}})
    nodes.append({"name": "Light_Rim_Back", "translation": [0.0, 5.6, -4.5], "extensions": {"KHR_lights_punctual": {"light": 2}}})

    animations = []
    if "star" in mesh_node_index:
        times = [0.0, 2.0, 4.0, 6.0, 8.0]
        rotations: list[float] = []
        for index in range(5):
            angle = math.tau * index / 4
            rotations.extend((0.0, math.sin(angle / 2), 0.0, math.cos(angle / 2)))
        scales = [1.0, 1.08, 1.0, 1.08, 1.0]
        time_view = append_blob(struct.pack("<5f", *times))
        time_accessor = len(accessors)
        accessors.append({"bufferView": time_view, "componentType": 5126, "count": 5, "type": "SCALAR", "min": [0.0], "max": [8.0]})
        rot_view = append_blob(struct.pack(f"<{len(rotations)}f", *rotations))
        rot_accessor = len(accessors)
        accessors.append({"bufferView": rot_view, "componentType": 5126, "count": 5, "type": "VEC4"})
        scale_values: list[float] = []
        for s in scales:
            scale_values.extend((s, s, s))
        scale_view = append_blob(struct.pack(f"<{len(scale_values)}f", *scale_values))
        scale_accessor = len(accessors)
        accessors.append({"bufferView": scale_view, "componentType": 5126, "count": 5, "type": "VEC3"})
        animations.append({
            "name": "Topper_Spin_And_Twinkle",
            "samplers": [
                {"input": time_accessor, "output": rot_accessor, "interpolation": "LINEAR"},
                {"input": time_accessor, "output": scale_accessor, "interpolation": "LINEAR"},
            ],
            "channels": [
                {"sampler": 0, "target": {"node": mesh_node_index["star"], "path": "rotation"}},
                {"sampler": 1, "target": {"node": mesh_node_index["star"], "path": "scale"}},
            ],
        })

    doc = {
        "asset": {
            "version": "2.0",
            "generator": "Natal Glyph Studio 20.0.0",
            "copyright": "Original procedural scene",
        },
        "scene": 0,
        "scenes": [
            {
                "name": "Natal_Glyph_Winter_World",
                "nodes": list(range(len(nodes))),
                "extras": {
                    "project": "Natal Glyph Studio",
                    "version": "20.0.0",
                    "settings": cfg.to_dict(),
                    "scene_statistics": meta,
                },
            }
        ],
        "nodes": nodes,
        "meshes": gltf_meshes,
        "materials": [_material_doc(n, cfg.glow) for n in _MATERIALS],
        "cameras": [
            {
                "type": "perspective",
                "perspective": {"yfov": 0.72, "znear": 0.05, "zfar": 100.0, "aspectRatio": 9 / 16},
            }
        ],
        "extensionsUsed": [
            "KHR_lights_punctual",
            "KHR_materials_emissive_strength",
        ],
        "extensions": {
            "KHR_lights_punctual": {
                "lights": [
                    {"name": "Warm_Key", "type": "point", "color": [1.0, 0.79, 0.54], "intensity": 850, "range": 15},
                    {"name": "Cool_Fill", "type": "point", "color": [0.48, 0.68, 1.0], "intensity": 520, "range": 13},
                    {"name": "Rim_Highlight", "type": "point", "color": [0.85, 0.92, 1.0], "intensity": 360, "range": 14},
                ]
            }
        },
        "bufferViews": buffer_views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary), **({"uri": binary_uri} if binary_uri else {})}],
    }
    if animations:
        doc["animations"] = animations
    return doc, bytes(binary), meta


def _write_glb(path: Path, doc: dict, blob: bytes) -> None:
    doc_bytes = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(doc_bytes) % 4:
        doc_bytes += b" "
    bin_data = blob
    while len(bin_data) % 4:
        bin_data += b"\0"
    total = 12 + 8 + len(doc_bytes) + 8 + len(bin_data)
    with path.open("wb") as stream:
        stream.write(struct.pack("<4sII", b"glTF", 2, total))
        stream.write(struct.pack("<I4s", len(doc_bytes), b"JSON"))
        stream.write(doc_bytes)
        stream.write(struct.pack("<I4s", len(bin_data), b"BIN\0"))
        stream.write(bin_data)


def export_scene_glb(output: str | Path, settings: SceneSettings | None = None) -> Path:
    """Create a self-contained animated glTF Binary file (.glb)."""
    cfg = (settings or SceneSettings()).validate()
    scene = create_scene(settings=cfg)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc, blob, _ = _build_document(cfg, scene, None)
    _write_glb(path, doc, blob)
    return path


def export_scene_gltf(output: str | Path, settings: SceneSettings | None = None) -> tuple[Path, Path]:
    """Create a glTF JSON file and its external binary buffer (.gltf + .bin)."""
    cfg = (settings or SceneSettings()).validate()
    scene = create_scene(settings=cfg)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    binary_path = path.with_suffix(".bin")
    doc, blob, _ = _build_document(cfg, scene, binary_path.name)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    binary_path.write_bytes(blob)
    return path, binary_path
