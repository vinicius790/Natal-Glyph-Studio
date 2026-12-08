from natal_glyph.scene import create_scene


def test_scene_is_deterministic():
    a = create_scene(seed=123, foliage_count=350, light_count=40, ornament_count=12, snow_count=20)
    b = create_scene(seed=123, foliage_count=350, light_count=40, ornament_count=12, snow_count=20)
    assert a == b


def test_scene_has_expected_components():
    scene = create_scene(seed=7, foliage_count=350, light_count=40, ornament_count=12, snow_count=20)
    assert len(scene.foliage) >= 350
    assert len(scene.lights) == 40
    assert len(scene.ornaments) == 12
    assert len(scene.snow) == 20
    assert len(scene.stars) > 0
    assert len(scene.forest) > 0


def test_tree_points_are_finite_and_bounded():
    scene = create_scene(seed=9, foliage_count=500, light_count=30, ornament_count=12, snow_count=20)
    for point in scene.foliage:
        assert all(abs(v) < 10 for v in (point.x, point.y, point.z))
