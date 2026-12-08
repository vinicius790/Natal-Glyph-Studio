"""Comprehensive test suite for Natal Glyph Studio 20.0 features and parity."""
from __future__ import annotations

import json
from pathlib import Path
import re

import numpy as np
from PIL import Image

from natal_glyph.cli import main as cli_main
from natal_glyph.core.easing import CUE_GROW, CUE_POP, CUE_WIPE, evaluate_cues_np
from natal_glyph.core.rng import DualRNG
from natal_glyph.core.settings import PALETTES, PRESET_NAMES, SceneSettings, preset
from natal_glyph.engine.terminal_ansi import render_terminal_frame
from natal_glyph.io.gltf import export_scene_glb
from natal_glyph.io.hdri import inspect_exr_header, sample_ibl_environment
from natal_glyph.io.pointcloud import export_scene_ply
from natal_glyph.procedural.image_to_glyph import image_to_glyph_cloud, render_glyphified_image
from natal_glyph.render.renderer import render_frame
from natal_glyph.scene import create_volumetric_scene

ROOT = Path(__file__).resolve().parents[1]


def test_dual_rng_isolates_geometry_from_motion():
    rng_a = DualRNG.from_seed(20261225)
    rng_b = DualRNG.from_seed(20261225)
    g1 = rng_a.geometry.random(16)
    _ = rng_b.motion.random(500)  # Heavy motion draws must never shift geometry draws!
    g2 = rng_b.geometry.random(16)
    assert np.allclose(g1, g2)


def test_vectorized_cues_evaluation():
    starts = np.array([0.0, 1.0, 2.0], dtype=np.float32)
    durations = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    phases = np.array([0.0, 0.5, 1.0], dtype=np.float32)
    kinds = np.array([CUE_GROW, CUE_WIPE, CUE_POP], dtype=np.int32)
    alpha, scale, dy = evaluate_cues_np(1.5, starts, durations, phases, kinds)
    assert alpha.shape == (3,) and scale.shape == (3,) and dy.shape == (3,)
    assert alpha[0] == 1.0 and 0.0 < alpha[1] < 1.0 and alpha[2] == 0.0


def test_legacy_browser_json_migration():
    legacy = {
        "palette": "aurora",
        "shape": "layered",
        "density": 90,
        "tiers": 11,
        "width": 180,
        "ornaments": 60,
        "lights": 300,
        "glow": 125,
        "wind": 30,
        "yaw": 15,
        "zoom": 105,
        "reveal": 4.5,
        "duration": 10.0,
        "aurora": True,
        "sleigh": True,
        "quality": "ultra",
    }
    migrated = SceneSettings.migrate(legacy)
    assert migrated.palette == "aurora"
    assert migrated.tree_shape == "layered"
    assert migrated.tree_tiers == 11
    assert abs(migrated.tree_width - 1.80) < 1e-6
    assert migrated.show_sleigh is True


def test_volumetric_3d_and_classic_25d_render_modes_and_overlays():
    cfg_3d = SceneSettings(
        foliage_count=3600,
        light_count=60,
        ornament_count=16,
        snow_count=40,
        crystal_count=10,
        render_mode="volumetric_3d",
        show_snowman=True,
        show_crystals=True,
        show_hud=True,
        show_code_panel=True,
        hdri_lighting=True,
    )
    vol = create_volumetric_scene(cfg_3d)
    assert len(vol["glyphs"]["pos"]) > 3600
    assert len(vol["crystals"]["pos"]) > 0
    frame_3d = render_frame(6.0, 360, 640, settings=cfg_3d)
    assert frame_3d.size == (360, 640) and frame_3d.mode == "RGB"

    cfg_25d = SceneSettings(
        foliage_count=2400,
        light_count=40,
        ornament_count=12,
        snow_count=30,
        render_mode="classic_25d",
    )
    frame_25d = render_frame(6.0, 360, 640, settings=cfg_25d)
    assert frame_25d.size == (360, 640) and frame_25d.mode == "RGB"
    assert frame_3d.tobytes() != frame_25d.tobytes()


def test_terminal_ansi_renderer_and_cli(capsys):
    cfg = SceneSettings(foliage_count=2400, light_count=40, ornament_count=10, snow_count=25)
    ansi = render_terminal_frame(5.0, cols=64, rows=24, settings=cfg)
    assert "\x1b[38;2;" in ansi
    assert cli_main(["terminal", "--preset", "codedreams", "--cols", "48", "--rows", "20", "--frames", "2"]) == 0
    out = capsys.readouterr().out
    assert "\x1b[38;2;" in out


def test_image_to_glyph_pipeline_and_cli(tmp_path):
    src = tmp_path / "sample.png"
    img = Image.new("RGB", (96, 96), (10, 20, 35))
    for y in range(20, 76):
        for x in range(20, 76):
            img.putpixel((x, y), (240, 190, 70))
    img.save(src)

    cloud = image_to_glyph_cloud(src, max_points=1200)
    assert len(cloud["pos"]) > 100

    out = tmp_path / "sculpt.png"
    render_glyphified_image(src, out, width=320, height=320, max_points=1500)
    assert out.is_file() and out.stat().st_size > 1000
    assert cli_main(["glyphify", str(src), "--output", str(tmp_path / "cli_sculpt.png"), "--width", "320", "--height", "320"]) == 0


def test_hdri_exr_header_and_ibl_sampling(capsys):
    exr_path = ROOT / "assets" / "hdri" / "christmas_photo_studio_01_4k.exr"
    info = inspect_exr_header(exr_path)
    assert info["valid"] is True
    assert info["width"] == 4096 and info["height"] == 2048
    ibl = sample_ibl_environment(exr_path)
    assert len(ibl.key_rgb) == 3 and all(c > 0 for c in ibl.key_rgb)
    assert cli_main(["hdri-info", "--path", str(exr_path)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["header"]["width"] == 4096


def test_binary_and_normals_ply_and_snowman_glb(tmp_path):
    cfg = SceneSettings(
        foliage_count=2000,
        light_count=30,
        ornament_count=10,
        snow_count=20,
        crystal_count=12,
        show_snowman=True,
        show_crystals=True,
    )
    ply_bin = export_scene_ply(tmp_path / "scene_bin.ply", cfg, binary=True, include_normals=True)
    head = ply_bin.read_bytes()[:320].decode("ascii", errors="replace")
    assert "format binary_little_endian 1.0" in head
    assert "property float nx" in head

    glb_path = export_scene_glb(tmp_path / "snowman.glb", cfg)
    assert glb_path.is_file() and glb_path.stat().st_size > 4000


def test_embedded_monospace_font_and_python_web_preset_parity():
    font_path = ROOT / "assets" / "fonts" / "NatalGlyphMono-Regular.ttf"
    assert font_path.is_file() and font_path.stat().st_size > 2000

    scene_js = (ROOT / "web" / "js" / "scene-engine.js").read_text(encoding="utf-8")
    js_presets = set(re.findall(r"^  ([a-z_]+):\{", scene_js, re.M))
    assert js_presets == set(PRESET_NAMES)

    schema_js = (ROOT / "web" / "js" / "schema.js").read_text(encoding="utf-8")
    for pal in PALETTES:
        assert pal in schema_js
