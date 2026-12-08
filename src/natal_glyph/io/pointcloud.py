"""Export the procedural scene as a colored ASCII or Binary PLY point cloud with line edges."""
from __future__ import annotations

import math
from pathlib import Path
import random
import struct

from ..core.palette import get_palette
from ..core.settings import SceneSettings
from ..scene import create_scene

Color = tuple[int, int, int]
Vec3 = tuple[float, float, float]
Vertex = tuple[float, float, float, float, float, float, Color]
Edge = tuple[int, int, Color]


def _norm(nx: float, ny: float, nz: float) -> Vec3:
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length < 1e-8:
        return (0.0, 1.0, 0.0)
    return (nx / length, ny / length, nz / length)


def export_scene_ply(
    output: str | Path,
    settings: SceneSettings | None = None,
    *,
    binary: bool = False,
    include_normals: bool = False,
) -> Path:
    """Write scene points and structural segments to a portable ASCII or Binary PLY file.

    By default (``binary=False``, ``include_normals=False``), writes a portable
    ``format ascii 1.0`` PLY preserving full backward compatibility.
    When ``binary=True``, writes compact ``format binary_little_endian 1.0``.
    When ``include_normals=True``, includes ``float nx, ny, nz`` properties ready
    for Blender Geometry Nodes instancing and oriented point shading.
    """
    cfg = (settings or SceneSettings()).validate()
    scene = create_scene(settings=cfg)
    pal = get_palette(cfg.palette)
    vertices: list[Vertex] = []
    edges: list[Edge] = []

    def vertex(x: float, y: float, z: float, color: Color, normal: Vec3 = (0.0, 1.0, 0.0)) -> int:
        nx, ny, nz = _norm(normal[0], normal[1], normal[2])
        rgb = (
            max(0, min(255, int(color[0]))),
            max(0, min(255, int(color[1]))),
            max(0, min(255, int(color[2]))),
        )
        vertices.append((float(x), float(y), float(z), float(nx), float(ny), float(nz), rgb))
        return len(vertices) - 1

    def edge(a: int, b: int, color: Color) -> None:
        if a != b:
            rgb = (
                max(0, min(255, int(color[0]))),
                max(0, min(255, int(color[1]))),
                max(0, min(255, int(color[2]))),
            )
            edges.append((a, b, rgb))

    # Canopy points preserve individual glyph colors and outward radial normals.
    for leaf in scene.foliage:
        vertex(leaf.x, leaf.y, leaf.z, leaf.color, normal=(leaf.x, 0.38, leaf.z))

    # Structural branches are represented as two endpoint vertices and an edge.
    for branch in scene.branches:
        dx = branch.x2 - branch.x1
        dy = branch.y2 - branch.y1
        dz = branch.z2 - branch.z1
        n_branch = (dx, dy + 0.25, dz)
        a = vertex(branch.x1, branch.y1, branch.z1, branch.color, normal=n_branch)
        b = vertex(branch.x2, branch.y2, branch.z2, branch.color, normal=n_branch)
        edge(a, b, branch.color)

    # Warm spiral lights plus the connecting garland polyline.
    bulb_color = pal["bulb"]
    light_ids: list[int] = []
    if cfg.show_lights:
        for lamp in scene.lights:
            light_ids.append(
                vertex(lamp.x, lamp.y, lamp.z, lamp.color or bulb_color, normal=(lamp.x, 0.25, lamp.z))
            )
    if cfg.show_lights and cfg.show_garland:
        for a, b in zip(light_ids, light_ids[1:]):
            edge(a, b, bulb_color)

    if cfg.show_ornaments:
        for ornament in scene.ornaments:
            vertex(ornament.x, ornament.y, ornament.z, ornament.color, normal=(ornament.x, 0.2, ornament.z))
    if cfg.show_snow:
        for flake in scene.snow:
            vertex(flake.x, flake.y, flake.z, pal["snow"], normal=(0.0, 1.0, 0.0))

    # 3D stellated crystals around the tree.
    if cfg.show_crystals and cfg.crystal_count > 0:
        crystal_rng = random.Random(cfg.seed ^ 0x5C8157A1)
        crystal_col = pal["foliage_snow"]
        for idx in range(cfg.crystal_count):
            t = (idx + 0.5) / max(1, cfg.crystal_count)
            angle = idx * 2.399963229728653 + crystal_rng.uniform(-0.18, 0.18)
            cy = 0.55 + t * (cfg.tree_height - 0.35)
            orbit_r = cfg.tree_width * (1.08 - 0.52 * t) + crystal_rng.uniform(0.28, 0.85)
            cx = math.cos(angle) * orbit_r
            cz = math.sin(angle) * orbit_r * 0.88
            c_rad = crystal_rng.uniform(0.055, 0.095)
            center_id = vertex(cx, cy, cz, crystal_col, normal=(0.0, 0.0, 1.0))
            for ax, ay, az in (
                (c_rad, 0.0, 0.0), (-c_rad, 0.0, 0.0),
                (0.0, c_rad, 0.0), (0.0, -c_rad, 0.0),
                (0.0, 0.0, c_rad), (0.0, 0.0, -c_rad),
            ):
                tip_id = vertex(cx + ax, cy + ay, cz + az, crystal_col, normal=(ax, ay, az))
                edge(center_id, tip_id, crystal_col)

    # 3-sphere snowman with top hat and carrot nose points & structural wireframe rings.
    if cfg.show_snowman:
        sx, sz = 2.05, -0.58
        snow_col = pal["snow"]
        coal_col = (24, 26, 32)
        carrot_col = (242, 108, 24)
        for sy, sr in ((0.31, 0.35), (0.78, 0.255), (1.15, 0.185)):
            for ring_i in range(5):
                phi = math.pi * (ring_i + 0.5) / 5
                ring_ids: list[int] = []
                for seg_i in range(12):
                    theta = math.tau * seg_i / 12
                    nx = math.sin(phi) * math.cos(theta)
                    ny = math.cos(phi)
                    nz = math.sin(phi) * math.sin(theta)
                    ring_ids.append(vertex(sx + nx * sr, sy + ny * sr, sz + nz * sr, snow_col, normal=(nx, ny, nz)))
                for a, b in zip(ring_ids, ring_ids[1:] + ring_ids[:1]):
                    edge(a, b, snow_col)
        # Hat crown & brim ring
        for hy, hr in ((1.31, 0.215), (1.57, 0.135)):
            hat_ring = [
                vertex(
                    sx + math.cos(math.tau * k / 10) * hr,
                    hy,
                    sz + math.sin(math.tau * k / 10) * hr,
                    coal_col,
                    normal=(math.cos(math.tau * k / 10), 0.35, math.sin(math.tau * k / 10)),
                )
                for k in range(10)
            ]
            for a, b in zip(hat_ring, hat_ring[1:] + hat_ring[:1]):
                edge(a, b, coal_col)
        # Carrot nose segment
        n_base = vertex(sx - 0.06, 1.155, sz + 0.16, carrot_col, normal=(-0.36, 0.0, 0.93))
        n_tip = vertex(sx - 0.12, 1.14, sz + 0.31, carrot_col, normal=(-0.36, 0.0, 0.93))
        edge(n_base, n_tip, carrot_col)

    # Background stars are projected into a shallow, distant layer.
    for x, y, strength, _phase in scene.stars:
        c = int(145 + 95 * max(0.0, min(1.0, strength)))
        vertex((x - 0.5) * 17.0, (0.60 - y) * 12.0, -3.3, (c, min(255, c + 8), 255), normal=(0.0, 0.0, 1.0))

    # Tree trunk and the five-point topper outline.
    trunk_a = vertex(0.0, 0.02, 0.0, (87, 54, 34), normal=(0.0, 0.0, 1.0))
    trunk_b = vertex(0.0, 0.62, 0.0, (115, 77, 45), normal=(0.0, 0.0, 1.0))
    edge(trunk_a, trunk_b, (115, 77, 45))
    star_points: list[int] = []
    for i in range(10):
        angle = -1.57079632679 + i * 3.14159265359 / 5
        radius = 0.19 if i % 2 == 0 else 0.082
        star_points.append(
            vertex(
                radius * math.cos(angle),
                cfg.tree_height + 0.12 + radius * math.sin(angle),
                -0.02,
                (255, 218, 118),
                normal=(0.0, 0.0, 1.0),
            )
        )
    for a, b in zip(star_points, star_points[1:] + star_points[:1]):
        edge(a, b, (255, 218, 118))

    # Five gift boxes represented as colored wireframe cuboids and ribbon lines.
    gift_specs = [
        (-0.92, -0.28, 0.56, 0.42, pal["red"]),
        (0.76, -0.22, 0.54, 0.47, pal["gold"]),
        (0.02, -0.04, 0.66, 0.48, pal["silver"]),
        (1.11, -0.36, 0.46, 0.34, pal["foliage"]),
        (-1.25, -0.40, 0.44, 0.32, pal["silver"]),
    ]
    gift_ribbon = pal["gold"]
    if cfg.show_gifts:
        for gx, gz, gw, gh, color in gift_specs:
            y0, y1 = 0.035, 0.035 + gh
            points = [
                vertex(gx - gw / 2, y0, gz - gw * 0.36, color, normal=(-1.0, -1.0, -1.0)),
                vertex(gx + gw / 2, y0, gz - gw * 0.36, color, normal=(1.0, -1.0, -1.0)),
                vertex(gx + gw / 2, y0, gz + gw * 0.36, color, normal=(1.0, -1.0, 1.0)),
                vertex(gx - gw / 2, y0, gz + gw * 0.36, color, normal=(-1.0, -1.0, 1.0)),
                vertex(gx - gw / 2, y1, gz - gw * 0.36, color, normal=(-1.0, 1.0, -1.0)),
                vertex(gx + gw / 2, y1, gz - gw * 0.36, color, normal=(1.0, 1.0, -1.0)),
                vertex(gx + gw / 2, y1, gz + gw * 0.36, color, normal=(1.0, 1.0, 1.0)),
                vertex(gx - gw / 2, y1, gz + gw * 0.36, color, normal=(-1.0, 1.0, 1.0)),
            ]
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
                edge(points[a], points[b], color)
            ribbon_a = vertex(gx, y0, gz - gw * 0.36, gift_ribbon, normal=(0.0, 1.0, 0.0))
            ribbon_b = vertex(gx, y1, gz + gw * 0.36, gift_ribbon, normal=(0.0, 1.0, 0.0))
            edge(ribbon_a, ribbon_b, gift_ribbon)

    # Distant forest silhouettes: stylized wireframe firs in three depths.
    if cfg.show_forest:
        for _index, (xw, hf, wf, depth, _phase) in enumerate(scene.forest):
            x = xw * 3.6
            z = -2.5 - depth * 2.0
            height = 0.48 + hf * 0.75
            radius = 0.10 + wf * 0.32
            base = vertex(x, -0.02, z, (12, 25, 40), normal=(0.0, 0.0, 1.0))
            top = vertex(x, height, z, (21, 44, 58), normal=(0.0, 1.0, 0.0))
            edge(base, top, (21, 44, 58))
            for layer in range(3):
                y = height * (0.28 + layer * 0.28)
                r = radius * (1.0 - layer * 0.23)
                ids = [
                    vertex(x - r, y, z, (16, 31, 45), normal=(-1.0, 0.3, 0.5)),
                    vertex(x, y + height * 0.18, z, (24, 45, 59), normal=(0.0, 1.0, 0.5)),
                    vertex(x + r, y, z, (16, 31, 45), normal=(1.0, 0.3, 0.5)),
                ]
                edge(ids[0], ids[1], (24, 45, 59))
                edge(ids[1], ids[2], (24, 45, 59))

    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = "binary_little_endian 1.0" if binary else "ascii 1.0"
    header_lines = [
        "ply",
        f"format {fmt}",
        "comment Natal Glyph Studio procedural scene point cloud",
        "comment Coordinates are in scene units; edge elements preserve branch and garland lines.",
        f"element vertex {len(vertices)}",
        "property float x",
        "property float y",
        "property float z",
    ]
    if include_normals:
        header_lines.extend([
            "property float nx",
            "property float ny",
            "property float nz",
        ])
    header_lines.extend([
        "property uchar red",
        "property uchar green",
        "property uchar blue",
        f"element edge {len(edges)}",
        "property int vertex1",
        "property int vertex2",
        "property uchar red",
        "property uchar green",
        "property uchar blue",
        "end_header",
    ])
    header_text = "\n".join(header_lines) + "\n"

    if not binary:
        with path.open("w", encoding="ascii", newline="\n") as stream:
            stream.write(header_text)
            if include_normals:
                for x, y, z, nx, ny, nz, color in vertices:
                    stream.write(
                        f"{x:.6f} {y:.6f} {z:.6f} {nx:.5f} {ny:.5f} {nz:.5f} {color[0]} {color[1]} {color[2]}\n"
                    )
            else:
                for x, y, z, _nx, _ny, _nz, color in vertices:
                    stream.write(f"{x:.6f} {y:.6f} {z:.6f} {color[0]} {color[1]} {color[2]}\n")
            for a, b, color in edges:
                stream.write(f"{a} {b} {color[0]} {color[1]} {color[2]}\n")
    else:
        v_packer = struct.Struct("<ffffffBBB" if include_normals else "<fffBBB")
        e_packer = struct.Struct("<iiBBB")
        buf = bytearray(header_text.encode("ascii"))
        if include_normals:
            for x, y, z, nx, ny, nz, color in vertices:
                buf.extend(v_packer.pack(x, y, z, nx, ny, nz, color[0], color[1], color[2]))
        else:
            for x, y, z, _nx, _ny, _nz, color in vertices:
                buf.extend(v_packer.pack(x, y, z, color[0], color[1], color[2]))
        for a, b, color in edges:
            buf.extend(e_packer.pack(a, b, color[0], color[1], color[2]))
        path.write_bytes(bytes(buf))

    return path
