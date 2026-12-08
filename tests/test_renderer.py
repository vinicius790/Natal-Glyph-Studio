from natal_glyph.renderer import prepare_foliage_layer, render_frame
from natal_glyph.scene import create_scene


def test_render_frame_dimensions_and_mode():
    scene = create_scene(seed=2, foliage_count=120, light_count=20, ornament_count=8, snow_count=10)
    frame = render_frame(6.0, width=360, height=640, duration=7.5, scene=scene)
    assert frame.size == (360, 640)
    assert frame.mode == "RGB"


def test_render_frame_rejects_too_small_dimensions():
    try:
        render_frame(1.0, width=100, height=200)
    except ValueError as exc:
        assert "mínima" in str(exc)
    else:
        raise AssertionError("Expected ValueError for undersized image")


def test_prepared_glyph_layer_matches_frame_contract():
    scene = create_scene(seed=3, foliage_count=100, light_count=10, ornament_count=4, snow_count=5)
    layer = prepare_foliage_layer(scene, 360, 640)
    frame = render_frame(5.5, width=360, height=640, scene=scene, prepared_foliage=layer)
    assert layer.size == (360, 640)
    assert frame.mode == "RGB"
