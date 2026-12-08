from natal_glyph.core.settings import preset
from natal_glyph.render.renderer import render_contact_sheet, render_frame
from natal_glyph.scene import create_scene


def test_new_scene_has_structural_branches_and_extended_world():
    cfg = preset("classic")
    scene = create_scene(settings=cfg)
    assert len(scene.foliage) > 15000
    assert len(scene.branches) > 100
    assert len(scene.aurora) >= 5
    assert len(scene.ground_sparkles) >= 50


def test_preset_render_frame_is_valid_rgb():
    cfg = preset("ice")
    scene = create_scene(settings=cfg)
    frame = render_frame(7.0, 360, 640, scene=scene, settings=cfg)
    assert frame.size == (360, 640)
    assert frame.mode == "RGB"


def test_contact_sheet_is_written(tmp_path):
    cfg = preset("classic")
    path = render_contact_sheet(tmp_path / "sheet.png", frames=3, width=240, height=426, settings=cfg)
    assert path.exists() and path.stat().st_size > 1000
